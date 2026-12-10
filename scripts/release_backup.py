"""Keep seven offline recovery points with a pinned application image and evaluation evidence."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from storage import backup, restore

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def capture(state, destination, image, settings):
    image_id = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}", image], text=True
    ).strip()
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (destination / ".copilot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with tempfile.TemporaryDirectory(dir=destination) as tmp:
            stage = Path(tmp)
            image_file = destination / (image_id.replace(":", "-") + ".tar")
            if not image_file.exists():
                subprocess.run(
                    ["docker", "image", "save", "-o", str(stage / "image.tar"), image],
                    check=True,
                )
                (stage / "image.tar").rename(image_file)
            archive = stage / "archive"
            backup(state / "app.db", state / "checkpoints.db", archive)
            shutil.copytree(ROOT / "docs/evaluation", archive / "evaluation")
            shutil.copy2(ROOT / "compose.yaml", archive / "compose.yaml")
            shutil.copy2(settings, archive / "runtime.json")
            manifest = {
                "format": 1,
                "image": image_id,
                "image_sha256": digest(image_file),
                "files": {
                    str(p.relative_to(archive)): digest(p)
                    for p in archive.rglob("*")
                    if p.is_file()
                },
            }
            (archive / "release.json").write_text(json.dumps(manifest, indent=2))
            final = destination / datetime.now(UTC).strftime("copilot-%Y%m%dT%H%M%S%fZ")
            archive.rename(final)
        owned = sorted(
            p
            for p in destination.iterdir()
            if re.fullmatch(r"copilot-\d{8}T\d{12}Z", p.name)
            and (p / "release.json").is_file()
        )
        for old in owned[:-7]:
            shutil.rmtree(old)
        return final


def recover(archive, target):
    manifest = json.loads((archive / "release.json").read_text())
    image = manifest["image"]
    if manifest["format"] != 1 or not re.fullmatch("sha256:[a-f0-9]{64}", image):
        raise ValueError("Unsupported recovery point")
    for name, expected in manifest["files"].items():
        path = (archive / name).resolve()
        if not path.is_relative_to(archive.resolve()) or digest(path) != expected:
            raise ValueError("Damaged archive member: " + name)
    image_file = archive.parent / (image.replace(":", "-") + ".tar")
    if digest(image_file) != manifest["image_sha256"]:
        raise ValueError("Image archive checksum mismatch")
    subprocess.run(["docker", "load", "-i", str(image_file)], check=True)
    if (
        subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", image], text=True
        ).strip()
        != image
    ):
        raise ValueError("Image ID mismatch")
    restore(archive, target)
    return image


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    save = commands.add_parser(
        "capture", help="capture a stopped app.db/checkpoints.db pair"
    )
    save.add_argument("state", type=Path)
    save.add_argument("destination", type=Path)
    save.add_argument("image")
    save.add_argument("settings", type=Path, help="nonsecret runtime settings JSON")
    load = commands.add_parser("restore")
    load.add_argument("archive", type=Path)
    load.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.command == "capture":
        print(capture(args.state, args.destination, args.image, args.settings))
    else:
        print(recover(args.archive, args.target))
