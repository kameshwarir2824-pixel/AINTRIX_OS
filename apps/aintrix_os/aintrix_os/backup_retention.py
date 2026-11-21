"""Verify and preserve local lab recovery points. Never delete or overwrite copies."""
import gzip
import hashlib
import json
import shutil
import tarfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

MANIFEST = "backup-manifest.json"


def _drain(stream):
    while stream.read(1024 * 1024):
        pass


def inventory(root):
    root = Path(root).resolve(strict=True)
    rows = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("Backup trees must not contain symbolic links")
        if not path.is_file() or path.name == MANIFEST:
            continue
        relative = path.relative_to(root).as_posix()
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        kind = "opaque"
        if path.name.endswith("-database.sql.gz"):
            with gzip.open(path, "rb") as stream:
                _drain(stream)  # Read through the footer: validates gzip CRC/length.
            kind = "database-gzip"
        elif path.suffix in (".tar", ".tgz") or path.name.endswith(".tar.gz"):
            with tarfile.open(path, "r:*") as archive:
                for member in archive:
                    parts = PurePosixPath(member.name)
                    if parts.is_absolute() or ".." in parts.parts or not (member.isfile() or member.isdir()):
                        raise ValueError("Unexpected archive member")
                    if member.isfile():
                        with archive.extractfile(member) as stream:
                            _drain(stream)
            kind = "files-tar"
        elif path.name.endswith("-site_config_backup.json"):
            if not isinstance(json.loads(path.read_text()), dict):
                raise ValueError("Invalid configuration backup")
            kind = "private-config-json"
        rows.append({"path": relative, "bytes": path.stat().st_size, "sha256": digest, "kind": kind})
    if not rows:
        raise ValueError("No backup files")
    return rows


def seal(root):
    root = Path(root)
    rows = inventory(root)
    payload = {"format": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
               "policy": "retain-all; no automatic expiration/deletion", "files": rows}
    with (root / MANIFEST).open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
    (root / MANIFEST).chmod(0o600)
    verify(root)
    return payload


def verify(root):
    root = Path(root)
    payload = json.loads((root / MANIFEST).read_text())
    if payload.get("format") != 1 or payload.get("files") != inventory(root):
        raise ValueError("Backup manifest mismatch")
    return payload


def preserve(source, destination):
    source, destination = Path(source).resolve(strict=True), Path(destination).resolve()
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError("Backup copies require separate non-nested directories")
    before = inventory(source)
    destination.mkdir(parents=True, exist_ok=False, mode=0o700)
    for row in before:
        target = destination / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Exclusive creation also protects against collisions and injected links.
        with (source / row["path"]).open("rb") as original, target.open("xb") as copy:
            shutil.copyfileobj(original, copy)
        target.chmod(0o600)
    if before != inventory(source) or before != inventory(destination):
        raise ValueError("Source changed or preserved copy failed verification; retained for inspection")
    return seal(destination)
