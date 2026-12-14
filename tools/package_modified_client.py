#!/usr/bin/env python3
"""Package Plutana as a real Fabric 1.16.5 launcher version.

Minecraft's vanilla client JAR stays in the version folder. Plutana and Fabric
API are installed as mods in .minecraft/mods; the version JSON launches Fabric.
This is the supported way to ship a client-side Fabric customization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import urllib.request
import zipfile

USER_AGENT = "PlutanaClientBuild/1.0"


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read()


def fetch_json(url: str) -> dict:
    return json.loads(fetch_bytes(url).decode("utf-8"))


def write_bytes(path: pathlib.Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mod-jar", required=True)
    parser.add_argument("--vanilla-jar", required=True)
    parser.add_argument("--metadata", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--fabric-loader-version", default="0.14.25")
    parser.add_argument("--fabric-api-version", default="0.42.0+1.16")
    args = parser.parse_args()

    mod_jar = pathlib.Path(args.mod_jar)
    vanilla_jar = pathlib.Path(args.vanilla_jar)
    metadata_path = pathlib.Path(args.metadata)
    out = pathlib.Path(args.output_dir)
    for path in (mod_jar, vanilla_jar, metadata_path):
        if not path.is_file():
            raise SystemExit("Required build input is missing: " + str(path))

    with zipfile.ZipFile(mod_jar) as mod:
        names = set(mod.namelist())
        required = {
            "fabric.mod.json",
            "com/plutana/client/PlutanaClient.class",
            "com/plutana/client/ClientSettings.class",
            "com/plutana/client/CustomizationScreen.class",\n            "com/plutana/client/FloatingToggle.class",
        }
        missing = sorted(required - names)
        if missing:
            raise SystemExit("Compiled Plutana mod is missing required entries: " + ", ".join(missing))
        if mod.testzip():
            raise SystemExit("Compiled Plutana mod JAR is corrupt.")
        mod_info = json.loads(mod.read("fabric.mod.json").decode("utf-8"))
        if mod_info.get("id") != "plutana_client":
            raise SystemExit("Unexpected mod ID in compiled JAR.")

    base = json.loads(metadata_path.read_text(encoding="utf-8"))
    if base.get("id") != "1.16.5" or not base.get("mainClass"):
        raise SystemExit("The Mojang metadata is not a complete Minecraft 1.16.5 version.")
    with zipfile.ZipFile(vanilla_jar) as client:
        if client.testzip():
            raise SystemExit("Vanilla Minecraft client JAR is corrupt.")
        if base["mainClass"].replace(".", "/") + ".class" not in client.namelist():
            raise SystemExit("Vanilla client JAR is missing its official main class.")

    loader_version = args.fabric_loader_version
    fabric_api_version = args.fabric_api_version
    profile_url = (
        "https://meta.fabricmc.net/v2/versions/loader/1.16.5/"
        + loader_version + "/profile/json"
    )
    print("Fetching Fabric launcher profile...")
    profile = fetch_json(profile_url)
    if profile.get("inheritsFrom") != "1.16.5":
        raise SystemExit("Fabric profile does not inherit Minecraft 1.16.5.")
    if not profile.get("mainClass") or not profile.get("libraries"):
        raise SystemExit("Fabric launcher profile is missing its main class or libraries.")
    profile["id"] = "PlutanaClient-1.16.5"\n    profile["jar"] = "1.16.5"
    profile["type"] = "release"
    profile["time"] = base.get("time", profile.get("time"))
    profile["releaseTime"] = base.get("releaseTime", profile.get("releaseTime"))
    profile["assets"] = base.get("assets", "1.16")
    profile["assetIndex"] = base.get("assetIndex")
    profile["logging"] = base.get("logging")
    profile["javaVersion"] = base.get("javaVersion")

    api_base = (
        "https://maven.fabricmc.net/net/fabricmc/fabric-api/"
        + fabric_api_version + "/fabric-api-" + fabric_api_version + ".jar"
    )
    print("Downloading Fabric API " + fabric_api_version + "...")
    api_bytes = fetch_bytes(api_base)
    expected_sha1 = fetch_bytes(api_base + ".sha1").decode("ascii").strip().split()[0].lower()
    actual_sha1 = hashlib.sha1(api_bytes).hexdigest()
    if actual_sha1 != expected_sha1:
        raise SystemExit("Fabric API SHA-1 mismatch.")
    with zipfile.ZipFile(__import__("io").BytesIO(api_bytes)) as api:
        if api.testzip() or "fabric.mod.json" not in api.namelist():
            raise SystemExit("Downloaded Fabric API JAR is invalid.")

    version_name = "PlutanaClient-1.16.5"
    version_dir = out / "versions" / version_name
    mods_dir = out / "mods"
    version_dir.mkdir(parents=True, exist_ok=True)
    mods_dir.mkdir(parents=True, exist_ok=True)

    client_out = version_dir / (version_name + ".jar")
    json_out = version_dir / (version_name + ".json")
    mod_out = mods_dir / (version_name + ".jar")
    api_out = mods_dir / ("fabric-api-" + fabric_api_version + ".jar")
    write_bytes(client_out, vanilla_jar.read_bytes())
    json_out.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    write_bytes(mod_out, mod_jar.read_bytes())
    write_bytes(api_out, api_bytes)

    install = (
        "Plutana Client 1.16.5 installation\n"
        "===================================\n"
        "Copy the 'versions' and 'mods' folders into your .minecraft directory.\n"
        "Keep the matching JSON and JAR together in versions/PlutanaClient-1.16.5/.\n"
        "The mods folder contains Plutana Client and its required Fabric API dependency.\n"
        "Select 'PlutanaClient-1.16.5' in your launcher.\n"
        "Requires Minecraft Java 1.16.5 and a launcher that supports Fabric version JSONs.\n"
    )
    (out / "INSTALL.txt").write_text(install, encoding="utf-8")

    zip_out = out / (version_name + ".zip")
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path != zip_out:
                archive.write(path, path.relative_to(out).as_posix())

    with zipfile.ZipFile(zip_out) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit("ZIP verification failed at: " + bad)
        required_paths = [
            "versions/" + version_name + "/" + version_name + ".jar",
            "versions/" + version_name + "/" + version_name + ".json",
            "mods/" + version_name + ".jar",
            "mods/fabric-api-" + fabric_api_version + ".jar",
            "INSTALL.txt",
        ]
        absent = [p for p in required_paths if p not in archive.namelist()]
        if absent:
            raise SystemExit("ZIP is missing required files: " + ", ".join(absent))

    print("Verified Minecraft client JAR:", client_out, client_out.stat().st_size, "bytes")
    print("Verified vanilla version JSON:", vanilla_json_out)\n    print("Verified Fabric version JSON:", json_out)
    print("Verified Plutana mod:", mod_out, mod_out.stat().st_size, "bytes")
    print("Verified Fabric API:", api_out, api_out.stat().st_size, "bytes")
    print("Created install-ready ZIP:", zip_out, zip_out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
