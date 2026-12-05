# =============================================================================
# gdrive_sync_engine.py - Differential Google Drive REST API v3 Sync Engine
# Designed and programmed by Mr.T
# =============================================================================

import hashlib
import mimetypes
from pathlib import Path, PurePosixPath
from typing import Callable

import requests

from sync_security import (
    collect_local_files,
    parse_credential_input,
    redact_secrets,
    sanitize_remote_prefix,
)

DRIVE_FILES_API = "https://www.googleapis.com/drive/v3/files"
DRIVE_UPLOAD_API = "https://www.googleapis.com/upload/drive/v3/files"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
FOLDER_MIME = "application/vnd.google-apps.folder"
UPLOAD_CHUNK_BYTES = 2 * 1024 * 1024
REQUEST_TIMEOUT = (15, 90)


def _escape_drive_query(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def compute_md5_hex(file_path: Path) -> str:
    hasher = hashlib.md5()
    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(262144)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def _refresh_google_access_token(creds: dict) -> str:
    refresh_token = creds.get("refresh_token", "")
    client_id = creds.get("client_id", "")
    client_secret = creds.get("client_secret", "")
    if not (refresh_token and client_id and client_secret):
        raise ValueError(
            "Google Drive requires either an 'access_token' or a JSON payload with "
            "'client_id', 'client_secret', and 'refresh_token'."
        )

    resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=REQUEST_TIMEOUT,
    )
    if resp.status_code != 200:
        raise RuntimeError(
            f"Google OAuth token refresh failed (HTTP {resp.status_code}). Check credentials."
        )
    new_token = resp.json().get("access_token", "").strip()
    if not new_token:
        raise RuntimeError("Google OAuth response did not include an access_token.")
    creds["access_token"] = new_token
    return new_token


class _GoogleDriveClient:
    def __init__(self, creds: dict):
        self.creds = creds
        if not self.creds.get("access_token"):
            _refresh_google_access_token(self.creds)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "GitSync-MultiCloud-MrT/1.2.0"})

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.creds['access_token']}"}

    def request(self, method: str, url: str, **kwargs) -> requests.Response:
        headers = dict(kwargs.pop("headers", {}))
        headers.update(self._auth_headers())
        resp = self.session.request(
            method, url, headers=headers, timeout=REQUEST_TIMEOUT, **kwargs
        )
        if (
            resp.status_code == 401
            and self.creds.get("refresh_token")
            and self.creds.get("client_id")
            and self.creds.get("client_secret")
        ):
            _refresh_google_access_token(self.creds)
            headers.update(self._auth_headers())
            resp = self.session.request(
                method, url, headers=headers, timeout=REQUEST_TIMEOUT, **kwargs
            )
        return resp

    def find_or_create_folder(self, name: str, parent_id: str) -> str:
        escaped_name = _escape_drive_query(name)
        escaped_parent = _escape_drive_query(parent_id)
        query = (
            f"name = '{escaped_name}' and '{escaped_parent}' in parents "
            f"and mimeType = '{FOLDER_MIME}' and trashed = false"
        )
        resp = self.request(
            "GET",
            DRIVE_FILES_API,
            params={
                "q": query,
                "fields": "files(id, name)",
                "pageSize": 10,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            },
        )
        if resp.status_code == 401:
            raise RuntimeError("Google Drive authentication failed (401 Unauthorized).")
        resp.raise_for_status()
        matches = resp.json().get("files", [])
        if matches:
            return matches[0]["id"]

        create_resp = self.request(
            "POST",
            DRIVE_FILES_API,
            params={"supportsAllDrives": "true", "fields": "id"},
            json={
                "name": name,
                "mimeType": FOLDER_MIME,
                "parents": [parent_id],
            },
        )
        create_resp.raise_for_status()
        return create_resp.json()["id"]

    def list_folder_children(self, folder_id: str) -> tuple[dict[str, str], dict[str, dict]]:
        escaped_parent = _escape_drive_query(folder_id)
        query = f"'{escaped_parent}' in parents and trashed = false"
        subfolders: dict[str, str] = {}
        files: dict[str, dict] = {}
        page_token: str | None = None

        while True:
            params: dict = {
                "q": query,
                "fields": "nextPageToken, files(id, name, mimeType, md5Checksum)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token

            resp = self.request("GET", DRIVE_FILES_API, params=params)
            resp.raise_for_status()
            body = resp.json()

            for item in body.get("files", []):
                item_name = item.get("name", "")
                if not item_name:
                    continue
                if item.get("mimeType") == FOLDER_MIME:
                    subfolders[item_name] = item["id"]
                else:
                    files[item_name] = {
                        "id": item["id"],
                        "md5Checksum": (item.get("md5Checksum") or "").lower(),
                    }

            page_token = body.get("nextPageToken")
            if not page_token:
                break

        return subfolders, files

    def upload_resumable(
        self,
        local_path: Path,
        filename: str,
        parent_id: str,
        existing_file_id: str | None = None,
    ):
        file_size = local_path.stat().st_size
        mime_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        if existing_file_id:
            init_url = f"{DRIVE_UPLOAD_API}/{existing_file_id}"
            init_method = "PATCH"
            metadata: dict = {"name": filename}
        else:
            init_url = DRIVE_UPLOAD_API
            init_method = "POST"
            metadata = {"name": filename, "parents": [parent_id]}

        init_resp = self.request(
            init_method,
            init_url,
            params={"uploadType": "resumable", "supportsAllDrives": "true"},
            headers={
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Type": mime_type,
                "X-Upload-Content-Length": str(file_size),
            },
            json=metadata,
        )
        init_resp.raise_for_status()
        session_uri = init_resp.headers.get("Location")
        if not session_uri:
            raise RuntimeError("Google Drive did not return a resumable upload Location URI.")

        if file_size == 0:
            put_resp = self.session.put(
                session_uri,
                data=b"",
                headers={"Content-Length": "0", "Content-Type": mime_type},
                timeout=REQUEST_TIMEOUT,
            )
            put_resp.raise_for_status()
            return

        with local_path.open("rb") as fh:
            offset = 0
            while offset < file_size:
                chunk = fh.read(UPLOAD_CHUNK_BYTES)
                if not chunk:
                    break
                end = offset + len(chunk) - 1
                chunk_headers = {
                    "Content-Length": str(len(chunk)),
                    "Content-Type": mime_type,
                    "Content-Range": f"bytes {offset}-{end}/{file_size}",
                }
                chunk_resp = self.session.put(
                    session_uri,
                    data=chunk,
                    headers=chunk_headers,
                    timeout=REQUEST_TIMEOUT,
                )
                if chunk_resp.status_code not in (200, 201, 308):
                    chunk_resp.raise_for_status()
                offset = end + 1


def run_gdrive_upload(
    local_folder: str,
    credential_input: str,
    credential_file: str = "",
    remote_folder_path: str = "",
    on_progress: Callable[[int, int, str], None] | None = None,
    excluded_files: set[Path] | None = None,
) -> dict:
    counts = {"created": 0, "updated": 0, "skipped": 0, "failed": 0}
    logs: list[str] = []
    secrets_to_mask: list[str] = []
    creds: dict = {}

    def emit(current: int, total: int, line: str):
        active_secrets = list(secrets_to_mask)
        if creds.get("access_token"):
            active_secrets.append(creds["access_token"])
        safe_line = redact_secrets(line, active_secrets)
        logs.append(safe_line)
        if callable(on_progress):
            on_progress(current, total, safe_line)

    try:
        creds = parse_credential_input(credential_input, credential_file)
        if not creds:
            raise ValueError("Google Drive token or OAuth JSON file is required.")
        for k in ("access_token", "refresh_token", "client_secret"):
            if creds.get(k):
                secrets_to_mask.append(creds[k])

        extra_exclusions = set(excluded_files or set())
        if credential_file.strip():
            extra_exclusions.add(Path(credential_file.strip().strip('"').strip("'")))

        _root, file_items, sec_logs = collect_local_files(local_folder, extra_exclusions)
        for s_log in sec_logs:
            emit(0, max(len(file_items), 1), s_log)
    except Exception as exc:
        counts["failed"] += 1
        emit(1, 1, f"[ERROR] {exc}")
        return {"counts": counts, "logs": logs}

    total = len(file_items)
    if total == 0:
        emit(0, 0, "[INFO] No eligible files found to sync.")
        return {"counts": counts, "logs": logs}

    try:
        client = _GoogleDriveClient(creds)
        if creds.get("access_token"):
            secrets_to_mask.append(creds["access_token"])

        raw_target = (remote_folder_path or "").strip()
        if raw_target.startswith("id:"):
            base_folder_id = raw_target[3:].strip()
            if not base_folder_id:
                raise ValueError("Drive folder ID after 'id:' cannot be empty.")
        else:
            base_folder_id = "root"
            clean_prefix = sanitize_remote_prefix(raw_target)
            if clean_prefix:
                emit(0, total, f"[INFO] Resolving Google Drive path '{clean_prefix}'...")
                for seg in clean_prefix.split("/"):
                    base_folder_id = client.find_or_create_folder(seg, base_folder_id)
    except Exception as exc:
        counts["failed"] = total
        emit(total, total, f"[ERROR] {exc}")
        return {"counts": counts, "logs": logs}

    folder_id_cache: dict[str, str] = {"": base_folder_id}
    folder_index_cache: dict[str, tuple[dict[str, str], dict[str, dict]]] = {}

    def _get_or_create_rel_dir(rel_dir: str) -> str:
        if rel_dir in folder_id_cache:
            return folder_id_cache[rel_dir]
        parts = rel_dir.split("/")
        cur_path = ""
        cur_id = base_folder_id
        for part in parts:
            next_path = f"{cur_path}/{part}" if cur_path else part
            if next_path in folder_id_cache:
                cur_id = folder_id_cache[next_path]
            else:
                if cur_id not in folder_index_cache:
                    folder_index_cache[cur_id] = client.list_folder_children(cur_id)
                subfolders, _files = folder_index_cache[cur_id]
                if part in subfolders:
                    cur_id = subfolders[part]
                else:
                    cur_id = client.find_or_create_folder(part, cur_id)
                    subfolders[part] = cur_id
                folder_id_cache[next_path] = cur_id
            cur_path = next_path
        return cur_id

    for idx, (abs_path, rel_posix) in enumerate(file_items, start=1):
        p_obj = PurePosixPath(rel_posix)
        rel_dir = "" if str(p_obj.parent) == "." else str(p_obj.parent)
        filename = p_obj.name

        try:
            parent_drive_id = _get_or_create_rel_dir(rel_dir)
            if parent_drive_id not in folder_index_cache:
                folder_index_cache[parent_drive_id] = client.list_folder_children(parent_drive_id)
            _subfolders, remote_files = folder_index_cache[parent_drive_id]

            local_md5 = compute_md5_hex(abs_path)
            existing = remote_files.get(filename)

            if existing and existing.get("md5Checksum") == local_md5:
                counts["skipped"] += 1
                emit(idx, total, f"[SKIP] {rel_posix} (unchanged)")
                continue

            existing_id = existing["id"] if existing else None
            client.upload_resumable(abs_path, filename, parent_drive_id, existing_id)

            if existing_id:
                counts["updated"] += 1
                emit(idx, total, f"[UPDATED] {rel_posix}")
            else:
                counts["created"] += 1
                emit(idx, total, f"[CREATED] {rel_posix}")
        except Exception as exc:
            counts["failed"] += 1
            emit(idx, total, f"[FAILED] {rel_posix} ({exc})")

    return {"counts": counts, "logs": logs}
