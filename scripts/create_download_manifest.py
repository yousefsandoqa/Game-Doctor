"""Create the public website manifest for installers uploaded to object storage."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ASSETS = {
    "windows": "GameDoctor-Windows-Setup.exe",
    "macApple": "GameDoctor-macOS-AppleSilicon.pkg",
    "macIntel": "GameDoctor-macOS-Intel.pkg",
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_manifest(directory, version, base_url):
    directory = Path(directory)
    base_url = base_url.rstrip("/")
    assets = {}
    for key, filename in ASSETS.items():
        path = directory / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing installer: {path}")
        assets[key] = {
            "name": filename,
            "url": f"{base_url}/releases/{version}/{filename}",
            "sha256": sha256(path),
        }
    return {
        "version": version,
        "publishedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "assets": assets,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, help="Folder containing all platform installers")
    parser.add_argument("--version", required=True, help="Release tag, such as v0.1.0")
    parser.add_argument("--base-url", required=True, help="Public HTTPS download origin")
    parser.add_argument("--output", required=True, help="Path to write latest.json")
    args = parser.parse_args()

    manifest = make_manifest(args.directory, args.version, args.base_url)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
