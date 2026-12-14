#!/usr/bin/env python3
"""Package a rebuilt Minecraft 1.16.5 client as exactly one JAR and one JSON."""
from __future__ import annotations
import argparse
import json
import pathlib
import zipfile

RESOURCE_ENTRIES = ("assets/", "data/", "pack.png", "pack.mcmeta")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--built-jar",required=True)
    p.add_argument("--vanilla-jar",required=True)
    p.add_argument("--metadata",required=True)
    p.add_argument("--output-dir",required=True)
    a=p.parse_args()
    built=pathlib.Path(a.built_jar)
    vanilla=pathlib.Path(a.vanilla_jar)
    metadata=json.loads(pathlib.Path(a.metadata).read_text(encoding="utf-8"))
    if metadata.get("id")!="1.16.5":
        raise SystemExit("Input metadata is not Minecraft 1.16.5")
    main_class=metadata.get("mainClass","net.minecraft.client.main.Main").replace(".","/")+".class"
    if not built.is_file() or not vanilla.is_file():
        raise SystemExit("Missing rebuilt client or official base client JAR")
    out=pathlib.Path(a.output_dir)
    out.mkdir(parents=True,exist_ok=True)
    version="Plutana-1.16.5"
    jar_out=out/(version+".jar")
    json_out=out/(version+".json")
    with zipfile.ZipFile(built) as modded, zipfile.ZipFile(vanilla) as base:
        if modded.testzip() or base.testzip():
            raise SystemExit("Input client archive failed CRC validation")
        files={}
        for name in modded.namelist():
            if name.endswith("/") or name.upper().startswith("META-INF/"):
                continue
            files[name]=modded.read(name)
        for name in base.namelist():
            if name.endswith("/") or name not in ("pack.png","pack.mcmeta") and not name.startswith(("assets/","data/")):
                continue
            files.setdefault(name,base.read(name))
        if main_class not in files:
            raise SystemExit("Rebuilt JAR is not launchable: missing main class "+main_class)
        for required in ("net/minecraft/client/Minecraft.class","net/minecraft/client/gui/screen/Screen.class","com/plutana/client/PlutanaScreen.class","com/plutana/client/PlutanaSettings.class","com/plutana/client/PlutanaHooks.class","com/plutana/client/PlutanaFloatingButton.class","com/plutana/client/PlutanaLoadingScreen.class"):
            if required not in files:
                raise SystemExit("Rebuilt client is missing required class: "+required)
        with zipfile.ZipFile(jar_out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as dest:
            for name,data in sorted(files.items()):
                dest.writestr(name,data)
    custom=dict(metadata)
    custom["id"]=version
    custom["type"]="release"
    custom.pop("downloads",None)
    custom.pop("inheritsFrom",None)
    custom.pop("jar",None)
    json_out.write_text(json.dumps(custom,indent=2)+"\n",encoding="utf-8")
    with zipfile.ZipFile(jar_out) as z:
        if z.testzip():
            raise SystemExit("Final client JAR failed CRC validation")
    # The downloadable archive contains only the two launcher files.
    zip_out=out/(version+".zip")
    with zipfile.ZipFile(zip_out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(jar_out,jar_out.name)
        z.write(json_out,json_out.name)
    with zipfile.ZipFile(zip_out) as z:
        names=set(z.namelist())
        if names!={jar_out.name,json_out.name} or z.testzip():
            raise SystemExit("Final ZIP must contain exactly the client JAR and JSON")
    print("Standalone client:",jar_out)
    print("Matching launcher JSON:",json_out)
    print("Two-file install ZIP:",zip_out)

if __name__=="__main__":
    main()
