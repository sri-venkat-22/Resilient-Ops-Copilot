"""Offline backup and restore of a matched SQLite pair using SQLite snapshots."""

import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def snapshot(source: Path, target: Path) -> None:
    with (
        closing(
            sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
        ) as src,
        closing(sqlite3.connect(target)) as dest,
    ):
        src.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError(f"Integrity check failed for {source}")


def backup(app: Path, checkpoints: Path, archive: Path) -> None:
    if archive.exists():
        raise FileExistsError(archive)
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as temp:
        root = Path(temp) / "backup"
        root.mkdir(mode=0o700)
        hashes = {}
        for name, src in (("app.db", app), ("checkpoints.db", checkpoints)):
            snapshot(src, root / name)
            with (root / name).open("rb") as stream:
                hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
        (root / "manifest.json").write_text(json.dumps(hashes, indent=2))
        root.rename(archive)


def restore(archive: Path, target: Path) -> None:
    if target.exists():
        raise FileExistsError("Restore into a new directory")
    hashes = json.loads((archive / "manifest.json").read_text())
    for name in ("app.db", "checkpoints.db"):
        with (archive / name).open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != hashes[name]:
                raise ValueError(f"Snapshot checksum mismatch for {name}")
    backup(archive / "app.db", archive / "checkpoints.db", target)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    save = sub.add_parser("backup", help="stop web and worker before copying")
    for field in ("app", "checkpoints", "archive"):
        save.add_argument(field, type=Path)
    load = sub.add_parser("restore")
    load.add_argument("archive", type=Path)
    load.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.command == "backup":
        backup(args.app, args.checkpoints, args.archive)
    else:
        restore(args.archive, args.target)
