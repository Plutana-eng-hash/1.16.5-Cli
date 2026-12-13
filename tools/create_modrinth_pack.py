#!/usr/bin/env python3
"""Create a Modrinth .mrpack without redistributing third-party mod binaries.

Third-party mod JARs are referenced by their official Modrinth CDN URLs and
verified by hashes. The original Plutana client mod is included as an override.
"""
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile

GAME_VERSION = "1.16.5"
LOADER_VERSION = "0.14.25"
PROJECTS = [
    "fabric-api",
    "sodium",
    "lithium",
    "phosphor",
    "ferrite-core",
    "lazydfu",
    "entityculling",
    "dynamic-fps",
    "krypton",
    "memory-leak-fix",
]
BASE = "https://api.modrinth.com/v2"
HEADERS = {"User-Agent": "PlutanaClient/1.0 (https://github.com/Plutana-eng-hash/1.16.5-Cli)"}


def api(path):
    request = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def compatible_versions(project):
    query = urllib.parse.urlencode({
        "game_versions": json.dumps([GAME_VERSION]),
        "loaders": json.dumps(["fabric"]),
    })
    versions = api("/project/" + urllib.parse.quote(project, safe="") + "/version?" + query)
    for version in versions:
        if version.get("status") != "listed" or version.get("version_type") != "release":
            continue
        if GAME_VERSION not in version.get("game_versions", []):
            continue
        if "fabric" not in version.get("loaders", []):
            continue
        env = version.get("environment") or {}
        if env.get("client") == "unsupported":
            continue
        if version.get("files"):
            return version
    raise RuntimeError("No listed Fabric release for Minecraft 1.16.5: " + project)


def get_file(version):
    files = version["files"]
    return next((item for item in files if item.get("primary")), files[0])


selected = {}
queue = list(PROJECTS)
while queue:
    project = queue.pop(0)
    if project in selected:
        continue
    version = compatible_versions(project)
    selected[project] = version
    for dependency in version.get("dependencies", []):
        if dependency.get("dependency_type") != "required":
            continue
        dep_version_id = dependency.get("version_id")
        dep_project_id = dependency.get("project_id")
        if dep_version_id:
            dep_version = api("/version/" + urllib.parse.quote(dep_version_id, safe=""))
            dep_key = dep_version.get("project_id") or dep_version_id
            if dep_key not in selected:
                selected[dep_key] = dep_version
                for nested in dep_version.get("dependencies", []):
                    if nested.get("dependency_type") == "required" and nested.get("project_id"):
                        queue.append(nested["project_id"])
        elif dep_project_id and dep_project_id not in selected:
            queue.append(dep_project_id)

files = []
for project, version in selected.items():
    item = get_file(version)
    hashes = item.get("hashes", {})
    if not hashes.get("sha1") or not hashes.get("sha512"):
        raise RuntimeError("Modrinth file missing SHA-1/SHA-512: " + item.get("filename", project))
    files.append({
        "path": "mods/" + item["filename"],
        "hashes": {"sha1": hashes["sha1"], "sha512": hashes["sha512"]},
        "env": {"client": "required", "server": "unsupported"},
        "downloads": [item["url"]],
        "fileSize": item["size"],
    })

files.sort(key=lambda entry: entry["path"].lower())
index = {
    "formatVersion": 1,
    "game": "minecraft",
    "versionId": "1.0.0",
    "name": "Plutana Client 1.16.5",
    "summary": "Fabric 1.16.5 client with rendering, tick, lighting, memory, entity-culling, startup and network optimizations.",
    "files": files,
    "dependencies": {
        "minecraft": GAME_VERSION,
        "fabric-loader": LOADER_VERSION,
    },
}

client_jar = "build/client/PlutanaClient-1.16.5.jar"
if not os.path.isfile(client_jar):
    raise RuntimeError("Missing custom client mod JAR: " + client_jar)

os.makedirs("build/distributions", exist_ok=True)
output = "build/distributions/PlutanaClient-1.16.5.mrpack"
with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as pack:
    pack.writestr("modrinth.index.json", json.dumps(index, indent=2) + "\n")
    pack.write(client_jar, "overrides/mods/PlutanaClient-1.16.5.jar")

print("Created " + output)
print("Included Plutana client mod and " + str(len(files)) + " official Modrinth mod downloads:")
for entry in files:
    print(" - " + entry["path"])
