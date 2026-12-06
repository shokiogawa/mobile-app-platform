"""Upload approved AI assets to an existing Google Drive asset folder.

Use locally or on a trusted runner. URL and credentials are never logged.
"""
import argparse
import hashlib
import ipaddress
import os
import re
import shutil
import socket
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

MAX_BYTES = 200 * 1024 * 1024
TYPES = {
    "images": {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"},
    "bgm": {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".flac": "audio/flac"},
    "ambient": {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".flac": "audio/flac"},
    "videos": {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"},
}

def validate_name(kind, name):
    if kind not in TYPES or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}\.[a-z0-9]+", name):
        raise ValueError("Invalid asset name or category")
    suffix = Path(name).suffix
    if suffix not in TYPES[kind]:
        raise ValueError("Unsupported asset extension")
    return TYPES[kind][suffix]

def validate_url(url, hosts):
    p = urlsplit(url)
    if p.scheme != "https" or p.username or p.password or p.fragment or p.port not in (None, 443):
        raise ValueError("HTTPS source required")
    host = p.hostname
    if not host or host not in hosts:
        raise ValueError("Source host not explicitly allowed")
    for addr in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(addr[4][0]).is_global:
            raise ValueError("Non-public source address")
    return url

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirects are not allowed")

def copy_bounded(source, target):
    total = 0
    with target.open("wb") as out:
        while chunk := source.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError("Asset exceeds size limit")
            out.write(chunk)
    if not total:
        raise ValueError("Empty asset")

def download(url, hosts, target):
    validate_url(url, hosts)
    # No Authorization header; signed URLs are accepted only in memory.
    with build_opener(NoRedirect()).open(Request(url), timeout=60) as response:
        copy_bounded(response, target)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "md5").hexdigest()

def children(drive, parent):
    token = None
    while True:
        result = drive.files().list(
            q=f"'{parent}' in parents and trashed = false",
            fields="nextPageToken,files(id,name,mimeType,md5Checksum)",
            pageToken=token, pageSize=100,
            supportsAllDrives=True, includeItemsFromAllDrives=True,
        ).execute()
        yield from result.get("files", [])
        token = result.get("nextPageToken")
        if not token:
            break

def upload(drive, root, kind, name, path, mime, media_factory):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", root):
        raise ValueError("Invalid Drive folder ID")
    folders = [x for x in children(drive, root) if x["name"] == kind
               and x["mimeType"] == "application/vnd.google-apps.folder"]
    if len(folders) != 1:
        raise ValueError("Expected exactly one destination category folder")
    parent = folders[0]["id"]
    # Reject different extensions with the same stem: the existing importer
    # would otherwise map both to the same destination.
    matches = [x for x in children(drive, parent)
               if Path(x["name"]).stem == Path(name).stem]
    if matches:
        if (len(matches) == 1 and matches[0]["name"] == name
                and matches[0].get("md5Checksum") == digest(path)):
            return "unchanged"
        raise ValueError("Destination already exists; no overwrite performed")
    drive.files().create(body={"name": name, "parents": [parent]},
                         media_body=media_factory(str(path), mimetype=mime, resumable=True),
                         supportsAllDrives=True, fields="id").execute()
    return "uploaded"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root-folder", required=True)
    parser.add_argument("--kind", required=True, choices=TYPES)
    parser.add_argument("--name", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path)
    source.add_argument("--url-env", metavar="ENV_VAR")
    parser.add_argument("--allow-host", action="append", default=[])
    args = parser.parse_args()
    mime = validate_name(args.kind, args.name)
    import google.auth
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/drive"])
    drive = build("drive", "v3", credentials=creds, cache_discovery=False)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / args.name
        if args.file:
            with args.file.open("rb") as stream:
                copy_bounded(stream, path)
        else:
            download(os.environ[args.url_env], set(args.allow_host), path)
        print(upload(drive, args.root_folder, args.kind, args.name, path, mime, MediaFileUpload))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Do not leak signed URLs or provider responses in logs.
        raise SystemExit("Asset upload failed: " + type(exc).__name__) from None
