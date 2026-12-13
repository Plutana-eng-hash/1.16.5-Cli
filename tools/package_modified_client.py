#!/usr/bin/env python3
"""Package the compiled Plutana Minecraft source build as a launcher-ready standalone client."""
import argparse
import json
from pathlib import Path
import zipfile

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modified-jar", required=True)
    ap.add_argument("--vanilla-jar", required=True)
    ap.add_argument("--metadata", required=True)
    ap.add_argument("--output-dir", required=True)
    a = ap.parse_args()
    modified, vanilla, out = Path(a.modified_jar), Path(a.vanilla_jar), Path(a.output_dir)
    if not modified.is_file():
        raise SystemExit("MCP build output missing: " + str(modified))
    out.mkdir(parents=True, exist_ok=True)
    jar_out = out / "PlutanaClient-1.16.5.jar"
    with zipfile.ZipFile(modified) as src, zipfile.ZipFile(vanilla) as base, zipfile.ZipFile(jar_out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as dst:
        names = set()
        for info in src.infolist():
            if info.filename.startswith("META-INF/") or info.filename == "META-INF":
                continue
            dst.writestr(info, src.read(info.filename))
            names.add(info.filename)
        for info in base.infolist():
            name = info.filename
            if name.startswith("META-INF/") or name == "META-INF" or name.endswith(".class"):
                continue
            if name in ("pack.png", "pack.mcmeta") or name.startswith(("assets/", "data/")):
                if name not in names:
                    dst.writestr(info, base.read(name))
                    names.add(name)
        required = ["net/minecraft/client/main/Main.class","com/plutana/client/PlutanaScreen.class",
                    "com/plutana/client/PlutanaSettings.class","com/plutana/client/PlutanaHooks.class"]
        missing = [n for n in required if n not in names]
        if missing:
            raise SystemExit("Modified client JAR missing compiled classes: " + ", ".join(missing))
        if not any(n.startswith("assets/minecraft/") for n in names):
            raise SystemExit("Minecraft assets were not merged into the client JAR")
    base_meta = json.loads(Path(a.metadata).read_text(encoding="utf-8"))
    if base_meta.get("id") != "1.16.5": raise SystemExit("Unexpected Mojang base metadata")
    custom = {"id":"PlutanaClient-1.16.5","inheritsFrom":"1.16.5","type":"release"}
    json_out = out / "PlutanaClient-1.16.5.json"
    json_out.write_text(json.dumps(custom, indent=2) + "\n", encoding="utf-8")
    zip_out = out / "PlutanaClient-1.16.5.zip"
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(jar_out, jar_out.name); z.write(json_out, json_out.name)
    with zipfile.ZipFile(jar_out) as z:
        bad = z.testzip()
        if bad: raise SystemExit("Corrupt JAR entry: " + bad)
        entries = set(z.namelist())
        for n in ["com/plutana/client/PlutanaScreen.class","com/plutana/client/PlutanaSettings.class","com/plutana/client/PlutanaHooks.class"]:
            if n not in entries: raise SystemExit("Missing final client class: " + n)
        if any(n.startswith("META-INF/") for n in entries):
            raise SystemExit("META-INF signature entries remain in final JAR")
    print("Verified standalone JAR:", jar_out, jar_out.stat().st_size, "bytes")
    print("Version metadata:", json_out)
    print("ZIP:", zip_out, zip_out.stat().st_size, "bytes")

if __name__ == "__main__": main()
