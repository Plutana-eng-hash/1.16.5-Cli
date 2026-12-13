#!/usr/bin/env python3
"""Build a verified Minecraft Java 1.16.5 client JAR from Mojang's official files.

The downloaded game JAR is copied byte-for-byte. No game classes are modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import tempfile
import urllib.request
import zipfile

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
VERSION = "1.16.5"
USER_AGENT = "PlutanaClientBuild/1.0"


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def download(url: str, destination: pathlib.Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response, destination.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def validate_client(path: pathlib.Path, main_class: str) -> int:
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        # Mojang's version metadata, not the optional JAR manifest, defines
        # the entry point used by a normal Minecraft client runner.
        main_path = main_class.replace(".", "/") + ".class"
        if main_path not in names:
            raise RuntimeError(f"Mojang main class is missing: {main_path}")
        if not any(name.endswith(".class") for name in names):
            raise RuntimeError("Archive contains no Java class files.")
        return len(names)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output path for the client JAR")
    parser.add_argument("--metadata-output", required=True, help="Output path for the Mojang version JSON")
    args = parser.parse_args()

    manifest = fetch_json(MANIFEST_URL)
    version_entry = next((v for v in manifest["versions"] if v["id"] == VERSION), None)
    if version_entry is None:
        raise RuntimeError(f"Mojang's version manifest does not list Minecraft {VERSION}.")

    metadata = fetch_json(version_entry["url"])
    client = metadata["downloads"]["client"]
    expected_sha1 = client["sha1"].lower()
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata_output = pathlib.Path(args.metadata_output)
    metadata_output.parent.mkdir(parents=True, exist_ok=True)
    if metadata.get("id") != VERSION or "libraries" not in metadata:
        raise RuntimeError("Mojang version metadata is incomplete or is not 1.16.5.")

    with tempfile.TemporaryDirectory(prefix="plutana-client-") as temp_dir:
        downloaded = pathlib.Path(temp_dir) / "minecraft-client.jar"
        print(f"Downloading official Minecraft {VERSION} client...")
        download(client["url"], downloaded)

        digest = hashlib.sha1(downloaded.read_bytes()).hexdigest()
        if digest != expected_sha1:
            raise RuntimeError(
                f"Mojang SHA-1 mismatch: expected {expected_sha1}, received {digest}"
            )

        main_class = metadata["mainClass"]
        entries = validate_client(downloaded, main_class)
        # Copy the verified original bytes; do not strip signatures or rewrite entries.
        output.write_bytes(downloaded.read_bytes())
        metadata_output.write_text(json.dumps(metadata, indent=2) + "\\n", encoding="utf-8")

    print(f"Verified Minecraft {VERSION} client JAR")
    print(f"Mojang mainClass: {main_class}")
    print(f"Archive entries: {entries}")
    print(f"SHA-1: {expected_sha1}")
    print(f"JAR output: {output.resolve()}")
    print(f"Metadata output: {metadata_output.resolve()}")


if __name__ == "__main__":
    main()
