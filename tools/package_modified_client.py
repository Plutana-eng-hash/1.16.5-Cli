#!/usr/bin/env python3
"""Create a verified, installable Fabric profile for Minecraft Java 1.16.5."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import pathlib
import urllib.request
import zipfile

UA = "PlutanaClientBuild/1.0"

def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read()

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
            raise SystemExit("Missing required build input: " + str(path))

    with zipfile.ZipFile(mod_jar) as mod:
        if mod.testzip():
            raise SystemExit("Plutana mod JAR is corrupt.")
        names = set(mod.namelist())
        required = {
            "fabric.mod.json",
            "com/plutana/client/PlutanaClient.class",
            "com/plutana/client/ClientSettings.class",
            "com/plutana/client/CustomizationScreen.class",
            "com/plutana/client/FloatingToggle.class",
        }
        missing = sorted(required - names)
        if missing:
            raise SystemExit("Plutana JAR is missing: " + ", ".join(missing))
        mod_info = json.loads(mod.read("fabric.mod.json").decode("utf-8"))
        if mod_info.get("id") != "plutana_client":
            raise SystemExit("Unexpected Plutana mod ID.")

    base = json.loads(metadata_path.read_text(encoding="utf-8"))
    if base.get("id") != "1.16.5" or not base.get("mainClass"):
        raise SystemExit("Mojang metadata is not Minecraft 1.16.5.")
    with zipfile.ZipFile(vanilla_jar) as client:
        if client.testzip():
            raise SystemExit("Vanilla client JAR is corrupt.")
        main_class = base["mainClass"].replace(".", "/") + ".class"
        if main_class not in client.namelist():
            raise SystemExit("Vanilla client JAR is missing " + main_class)

    loader = args.fabric_loader_version
    fabric_profile_url = (
        "https://meta.fabricmc.net/v2/versions/loader/1.16.5/"
        + loader + "/profile/json"
    )
    profile = json.loads(fetch(fabric_profile_url).decode("utf-8"))
    if profile.get("inheritsFrom") != "1.16.5" or not profile.get("libraries"):
        raise SystemExit("Fabric profile is not a valid Minecraft 1.16.5 profile.")
    profile["id"] = "PlutanaClient-1.16.5"
    profile["jar"] = "1.16.5"
    profile["type"] = "release"
    profile["assets"] = base.get("assets", "1.16")
    for key in ("assetIndex", "logging", "javaVersion", "time", "releaseTime"):
        if key in base:
            profile[key] = base[key]

    api_version = args.fabric_api_version
    api_url = (
        "https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/"
        + api_version + "/fabric-api-" + api_version + ".jar"
    )
    api_bytes = fetch(api_url)
    expected_sha1 = fetch(api_url + ".sha1").decode("ascii").strip().split()[0].lower()
    if hashlib.sha1(api_bytes).hexdigest() != expected_sha1:
        raise SystemExit("Fabric API SHA-1 verification failed.")
    with zipfile.ZipFile(io.BytesIO(api_bytes)) as api:
        if api.testzip() or "fabric.mod.json" not in api.namelist():
            raise SystemExit("Fabric API download is not a valid mod JAR.")

    version_name = "PlutanaClient-1.16.5"
    vanilla_dir = out / "versions" / "1.16.5"
    fabric_dir = out / "versions" / version_name
    mods_dir = out / "mods"
    vanilla_dir.mkdir(parents=True, exist_ok=True)
    fabric_dir.mkdir(parents=True, exist_ok=True)
    mods_dir.mkdir(parents=True, exist_ok=True)

    vanilla_jar_out = vanilla_dir / "1.16.5.jar"
    vanilla_json_out = vanilla_dir / "1.16.5.json"
    fabric_json_out = fabric_dir / (version_name + ".json")
    plutana_mod_out = mods_dir / (version_name + ".jar")
    api_out = mods_dir / ("fabric-api-" + api_version + ".jar")

    vanilla_jar_out.write_bytes(vanilla_jar.read_bytes())
    vanilla_json_out.write_text(json.dumps(base, indent=2) + "\n", encoding="utf-8")
    fabric_json_out.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    plutana_mod_out.write_bytes(mod_jar.read_bytes())
    api_out.write_bytes(api_bytes)

    install = """Plutana Client 1.16.5
=====================
Copy the versions/ and mods/ folders into your Minecraft game directory.
The vanilla Minecraft 1.16.5 client JAR and JSON are in versions/1.16.5/.
The Fabric launcher profile JSON is in versions/PlutanaClient-1.16.5/.
Plutana Client and Fabric API are in mods/.
Select PlutanaClient-1.16.5 in a launcher that supports Fabric version profiles.
Requires Minecraft Java 1.16.5. This package does not include a Java runtime.
"""
    (out / "INSTALL.txt").write_text(install, encoding="utf-8")

    zip_out = out / (version_name + ".zip")
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path != zip_out:
                archive.write(path, path.relative_to(out).as_posix())

    expected = {
        "versions/1.16.5/1.16.5.jar",
        "versions/1.16.5/1.16.5.json",
        "versions/" + version_name + "/" + version_name + ".json",
        "mods/" + version_name + ".jar",
        "mods/fabric-api-" + api_version + ".jar",
        "INSTALL.txt",
    }
    with zipfile.ZipFile(zip_out) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit("ZIP CRC check failed: " + bad)
        absent = expected - set(archive.namelist())
        if absent:
            raise SystemExit("ZIP missing entries: " + ", ".join(sorted(absent)))

    print("Verified vanilla client JAR:", vanilla_jar_out)
    print("Verified vanilla JSON:", vanilla_json_out)
    print("Verified Fabric profile JSON:", fabric_json_out)
    print("Verified Plutana mod:", plutana_mod_out)
    print("Verified Fabric API:", api_out)
    print("Created verified install ZIP:", zip_out)

if __name__ == "__main__":
    main()
