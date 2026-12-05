# =============================================================================
# onedrive_sync_engine.py - Differential Microsoft OneDrive (Graph API) Sync Engine
# Designed and programmed by Mr.T
# =============================================================================

import base64
import hashlib
from pathlib import Path, PurePosixPath
import struct
from typing import Callable
from urllib.parse import quote

import requests

from sync_security import (
    collect_local_files,
    parse_credential_input,
    redact_secrets,
    sanitize_remote_prefix,
)

GRAPH_DRIVE_ROOT = "https://graph.microsoft.com/v1.0/me/drive"
SIMPLE_UPLOAD_LIMIT = 4 * 1024 * 1024
SESSION_CHUNK_BYTES = 10 * 320 * 1024
REQUEST_TIMEOUT = (15, 90)


def compute_quickxor_and_sha(file_path: Path) -> dict[str, str]:
    data = bytearray(20)
    sha256 = hashlib.sha256()
    sha1 = hashlib.sha1()
    total_len = 0

    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(262144)
            if not chunk:
                break
            sha256.update(chunk)
            sha1.update(chunk)
            for idx_in_chunk, byte_val in enumerate(chunk):
                shift = ((total_len + idx_in_chunk) * 11) % 160
                byte_pos = shift >> 3
                bit_pos = shift & 7
                data[byte_pos] ^= (byte_val << bit_pos) & 0xFF
                if bit_pos > 0:
                    data[(byte_pos + 1) % 20] ^= (byte_val >> (8 - bit_pos)) & 0xFF
            total_len += len(chunk)

    len_bytes = struct.pack("<Q", total_len)
    for i in range(8):
        data[12 + i] ^= len_bytes[i]

    return {
        "quickXorHash": base64.b64encode(bytes(data)).decode("ascii"),
        "sha256Hash": sha256.hexdigest().upper(),
        "sha1Hash": sha1.hexdigest().upper(),
    }


def _encode_graph_path(posix_path: str) -> str:
    return "/".join(quote(seg, safe="") for seg in posix_path.split("/") if seg)


def _refresh_ms_access_token(creds: dict, default_tenant: str = "common") -> str:
    refresh_token = creds.get("refresh_token", "")
    client_id = creds.get("client_id", "")
    client_secret = creds.get("client_secret", "")
    tenant = (creds.get("tenant") or default_tenant or "common").strip()

    if not (refresh_token and client_id):
        raise ValueError(
            "OneDrive requires either an 'access_token' or a JSON payload with "
            "'client_id' and 'refresh_token'."
        )

    token_url = f"https://login.microsoftonline.com/{quote(tenant, safe='')}/oauth2/v2.0/token"
    payload = {
        "client_id": client_id,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
        "scope": "Files.ReadWrite offline_access",
    }
    if client_secret:
        payload["client_secret"] = client_secret

    resp = requests.post(token_url, data=payload, timeout=REQUEST_TIMEOUT)
    if resp.status_code != 200:
        raise RuntimeError(
            f"Microsoft OAuth token refresh failed (HTTP {resp.status_code}). Check credentials."
        )
    new_token = resp.json().get("access_token", "").strip()
    if not new_token:
        raise RuntimeError("Microsoft OAuth response did not include an access_token.")
    creds["access_token"] = new_token
    return new_token


class _OneDriveClient:
    def __init__(self, creds: dict, tenant: str = "common"):
        self.creds = creds
        self.tenant = tenant or "common"
        if not self.creds.get("access_token"):
            _refresh_ms_access_token(self.creds, self.tenant)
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
        ):
            _refresh_ms_access_token(self.creds, self.tenant)
            headers.update(self._auth_headers())
            resp = self.session.request(
                method, url, headers=headers, timeout=REQUEST_TIMEOUT, **kwargs
            )
        return resp

    def list_folder_children(self, remote_dir: str) -> tuple[set[str], dict[str, dict]]:
        if remote_dir:
            enc = _encode_graph_path(remote_dir)
            url: str | None = f"{GRAPH_DRIVE_ROOT}/root:/{enc}:/children"
        else:
            url = f"{GRAPH_DRIVE_ROOT}/root/children"

        params: dict | None = {
            "$select": "id,name,size,file,folder",
            "$top": 999,
        }
        subfolders: set[str] = set()
        files: dict[str, dict] = {}

        while url:
            resp = self.request("GET", url, params=params)
            params = None
            if resp.status_code == 404:
                return set(), {}
            if resp.status_code == 401:
                raise RuntimeError("OneDrive authentication failed (401 Unauthorized).")
            resp.raise_for_status()

            body = resp.json()
            for item in body.get("value", []):
                name = item.get("name", "")
                if not name:
                    continue
                if "folder" in item:
                    subfolders.add(name)
                elif "file" in item:
                    hashes = item.get("file", {}).get("hashes", {})
                    files[name] = {
                        "id": item.get("id", ""),
                        "size": item.get("size", -1),
                        "quickXorHash": hashes.get("quickXorHash", ""),
                        "sha256Hash": (hashes.get("sha256Hash") or "").upper(),
                        "sha1Hash": (hashes.get("sha1Hash") or "").upper(),
                    }

            url = body.get("@odata.nextLink")

        return subfolders, files

    def upload_file(self, local_path: Path, remote_file_path: str):
        file_size = local_path.stat().st_size
        enc_path = _encode_graph_path(remote_file_path)

        if file_size <= SIMPLE_UPLOAD_LIMIT:
            url = f"{GRAPH_DRIVE_ROOT}/root:/{enc_path}:/content"
            resp = self.request(
                "PUT",
                url,
                headers={"Content-Type": "application/octet-stream"},
                data=local_path.read_bytes(),
            )
            resp.raise_for_status()
            return

        session_url = f"{GRAPH_DRIVE_ROOT}/root:/{enc_path}:/createUploadSession"
        sess_resp = self.request(
            "POST",
            session_url,
            json={"item": {"@microsoft.graph.conflictBehavior": "replace"}},
        )
        sess_resp.raise_for_status()
        upload_url = sess_resp.json().get("uploadUrl")
        if not upload_url:
            raise RuntimeError("OneDrive did not return an uploadUrl for large file session.")

        with local_path.open("rb") as fh:
            offset = 0
            while offset < file_size:
                chunk = fh.read(SESSION_CHUNK_BYTES)
                if not chunk:
                    break
                end = offset + len(chunk) - 1
                chunk_resp = self.session.put(
                    upload_url,
                    data=chunk,
                    headers={
                        "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {offset}-{end}/{file_size}",
                    },
                    timeout=REQUEST_TIMEOUT,
                )
                if chunk_resp.status_code not in (200, 201, 202):
                    chunk_resp.raise_for_status()
                offset = end + 1


def _remote_matches_local(remote_meta: dict, local_hashes: dict[str, str], local_size: int) -> bool:
    if remote_meta.get("quickXorHash") and remote_meta["quickXorHash"] == local_hashes["quickXorHash"]:
        return True
    if remote_meta.get("sha256Hash") and remote_meta["sha256Hash"] == local_hashes["sha256Hash"]:
        return True
    if remote_meta.get("sha1Hash") and remote_meta["sha1Hash"] == local_hashes["sha1Hash"]:
        return True
    return False


def run_onedrive_upload(
    local_folder: str,
    credential_input: str,
    credential_file: str = "",
    remote_folder_path: str = "",
    tenant: str = "common",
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
            raise ValueError("OneDrive Graph token or OAuth JSON file is required.")
        for k in ("access_token", "refresh_token", "client_secret"):
            if creds.get(k):
                secrets_to_mask.append(creds[k])

        clean_prefix = sanitize_remote_prefix(remote_folder_path)
        clean_tenant = (tenant or creds.get("tenant") or "common").strip()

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
        client = _OneDriveClient(creds, tenant=clean_tenant)
        if creds.get("access_token"):
            secrets_to_mask.append(creds["access_token"])
    except Exception as exc:
        counts["failed"] = total
        emit(total, total, f"[ERROR] {exc}")
        return {"counts": counts, "logs": logs}

    dir_cache: dict[str, tuple[set[str], dict[str, dict]]] = {}

    for idx, (abs_path, rel_posix) in enumerate(file_items, start=1):
        remote_full = f"{clean_prefix}/{rel_posix}" if clean_prefix else rel_posix
        p_obj = PurePosixPath(remote_full)
        remote_dir = "" if str(p_obj.parent) == "." else str(p_obj.parent)
        filename = p_obj.name

        try:
            if remote_dir not in dir_cache:
                dir_cache[remote_dir] = client.list_folder_children(remote_dir)
            _subfolders, remote_files = dir_cache[remote_dir]

            local_size = abs_path.stat().st_size
            local_hashes = compute_quickxor_and_sha(abs_path)
            existing = remote_files.get(filename)

            if existing and _remote_matches_local(existing, local_hashes, local_size):
                counts["skipped"] += 1
                emit(idx, total, f"[SKIP] {remote_full} (unchanged)")
                continue

            client.upload_file(abs_path, remote_full)
            if existing:
                counts["updated"] += 1
                emit(idx, total, f"[UPDATED] {remote_full}")
            else:
                counts["created"] += 1
                emit(idx, total, f"[CREATED] {remote_full}")
        except Exception as exc:
            counts["failed"] += 1
            emit(idx, total, f"[FAILED] {remote_full} ({exc})")

    return {"counts": counts, "logs": logs}
