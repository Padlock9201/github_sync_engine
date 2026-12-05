import base64
import hashlib
from pathlib import Path
import time
from typing import Callable
import requests

API_BASE = "https://api.github.com"
MAX_FILE_BYTES = 25 * 1024 * 1024  # 25 MB safety cap
IGNORED_NAMES = {".git", "__pycache__", ".DS_Store", "Thumbs.db"}
IGNORED_SUFFIXES = {".tmp", ".temp", ".bak"}
REQUEST_DELAY_SEC = 0.4

ProgressCallback = Callable[[int, int, str], None]


def compute_git_blob_sha(raw_bytes: bytes) -> str:
    """Compute Git's standard blob SHA-1 for raw file bytes."""
    header = f"blob {len(raw_bytes)}\0".encode("utf-8")
    return hashlib.sha1(header + raw_bytes).hexdigest()


def should_skip_entry(entry: Path) -> bool:
    """Skip hidden files/folders and common temporary/system artifacts."""
    if entry.name.startswith(".") or entry.name in IGNORED_NAMES:
        return True
    if entry.is_file() and entry.suffix.lower() in IGNORED_SUFFIXES:
        return True
    return False


def sanitize_relative_path(base_dir: Path, target_file: Path) -> str | None:
    """Ensure target_file stays inside base_dir and return a clean POSIX path."""
    resolved_base = base_dir.resolve()
    resolved_file = target_file.resolve()

    if resolved_file == resolved_base or resolved_base not in resolved_file.parents:
        return None

    rel_posix = resolved_file.relative_to(resolved_base).as_posix().lstrip("/")
    if not rel_posix or ".." in rel_posix.split("/"):
        return None
    return rel_posix


def get_existing_file_sha(
    session: requests.Session,
    owner: str,
    repo: str,
    remote_path: str,
    branch: str,
) -> tuple[str | None, str | None]:
    """Return (sha, error_message). sha is None if file does not exist."""
    url = f"{API_BASE}/repos/{owner}/{repo}/contents/{remote_path}"
    resp = session.get(url, params={"ref": branch}, timeout=20)
    if resp.status_code == 200:
        data = resp.json()
        return data.get("sha"), None
    if resp.status_code == 404:
        return None, None
    return None, f"Lookup failed ({resp.status_code}): {resp.text[:160]}"


def sync_single_file(
    session: requests.Session,
    owner: str,
    repo: str,
    branch: str,
    local_file: Path,
    remote_path: str,
    commit_prefix: str = "Upload via app",
) -> tuple[str, str]:
    """
    Compare local Git blob SHA with remote SHA; skip if unchanged, else upload.
    Returns (status, message) where status is 'created', 'updated', 'skipped', or 'failed'.
    """
    try:
        file_size = local_file.stat().st_size
    except OSError as exc:
        return "failed", f"Cannot read file info for {remote_path}: {exc}"

    if file_size > MAX_FILE_BYTES:
        return "skipped", f"Skipped (>25 MB): {remote_path}"

    try:
        raw_bytes = local_file.read_bytes()
    except OSError as exc:
        return "failed", f"Permission/read error on {remote_path}: {exc}"

    existing_sha, lookup_err = get_existing_file_sha(
        session=session,
        owner=owner,
        repo=repo,
        remote_path=remote_path,
        branch=branch,
    )
    if lookup_err:
        return "failed", f"{remote_path} -> {lookup_err}"

    local_sha = compute_git_blob_sha(raw_bytes)
    if existing_sha and existing_sha == local_sha:
        return "skipped", f"Unchanged (skipped): {remote_path}"

    encoded_content = base64.b64encode(raw_bytes).decode("ascii")
    payload: dict[str, str] = {
        "message": f"{commit_prefix}: {remote_path}",
        "content": encoded_content,
        "branch": branch,
    }
    if existing_sha:
        payload["sha"] = existing_sha

    url = f"{API_BASE}/repos/{owner}/{repo}/contents/{remote_path}"
    resp = session.put(url, json=payload, timeout=30)

    if resp.status_code == 201:
        return "created", f"Created: {remote_path}"
    if resp.status_code == 200:
        return "updated", f"Updated: {remote_path}"
    if resp.status_code in (403, 429):
        retry_after = resp.headers.get("Retry-After", "60")
        return "failed", f"Rate/permission limit ({resp.status_code}, retry ~{retry_after}s) on {remote_path}"

    return "failed", f"Failed ({resp.status_code}) on {remote_path}: {resp.text[:180]}"


def collect_files(base_path: Path) -> list[Path]:
    """Collect non-ignored files recursively."""
    files: list[Path] = []
    for item in base_path.rglob("*"):
        rel_parts = item.parts[len(base_path.parts):]
        if any(part.startswith(".") or part in IGNORED_NAMES for part in rel_parts):
            continue
        if should_skip_entry(item):
            continue
        if item.is_file():
            files.append(item)
    return files


def run_folder_upload(
    local_folder: str,
    owner: str,
    repo: str,
    token: str,
    branch: str = "main",
    remote_prefix: str = "",
    on_progress: ProgressCallback | None = None,
) -> dict[str, object]:
    """Run folder sync/upload and return logs plus counts."""
    logs: list[str] = []
    counts = {"created": 0, "updated": 0, "skipped": 0, "failed": 0}

    cleaned_folder = local_folder.strip().strip('"').strip("'")
    base_path = Path(cleaned_folder)
    if not base_path.exists() or not base_path.is_dir():
        msg = f"Error: Folder not found or inaccessible -> {cleaned_folder}"
        logs.append(msg)
        if on_progress:
            on_progress(0, 0, msg)
        return {"counts": counts, "logs": logs}

    clean_owner = owner.strip()
    clean_repo = repo.strip()
    clean_branch = branch.strip() or "main"
    clean_prefix = remote_prefix.strip().strip("/").strip('"').strip("'")

    if not clean_owner or not clean_repo or not token.strip():
        msg = "Error: Owner, repository, and token are required."
        logs.append(msg)
        if on_progress:
            on_progress(0, 0, msg)
        return {"counts": counts, "logs": logs}

    files_to_upload = collect_files(base_path)
    if not files_to_upload:
        msg = f"No eligible files found inside: {base_path}"
        logs.append(msg)
        if on_progress:
            on_progress(0, 0, msg)
        return {"counts": counts, "logs": logs}

    with requests.Session() as session:
        session.headers.update({
            "Authorization": f"Bearer {token.strip()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

        total = len(files_to_upload)
        for idx, file_path in enumerate(files_to_upload, start=1):
            rel_path = sanitize_relative_path(base_path, file_path)
            if not rel_path:
                counts["skipped"] += 1
                line = f"[{idx}/{total}] Skipped unsafe path: {file_path}"
                logs.append(line)
                if on_progress:
                    on_progress(idx, total, line)
                continue

            remote_path = f"{clean_prefix}/{rel_path}" if clean_prefix else rel_path
            try:
                status, msg = sync_single_file(
                    session=session,
                    owner=clean_owner,
                    repo=clean_repo,
                    branch=clean_branch,
                    local_file=file_path,
                    remote_path=remote_path,
                )
            except requests.RequestException as exc:
                status, msg = "failed", f"Network error on {remote_path}: {exc}"

            if status in counts:
                counts[status] += 1
            line = f"[{idx}/{total}] {msg}"
            logs.append(line)
            if on_progress:
                on_progress(idx, total, line)

            if idx < total:
                time.sleep(REQUEST_DELAY_SEC)

    return {"counts": counts, "logs": logs}

# Designed and programmed by Mr.T
