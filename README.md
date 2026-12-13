# Plutana Client — Minecraft Java 1.16.5

The build produces one ZIP package: `PlutanaClient-1.16.5.zip`.

The ZIP contains exactly two files at its root:

- `PlutanaClient-1.16.5.jar` — the official Minecraft Java 1.16.5 client JAR, downloaded from Mojang and SHA-1 verified.
- `1.16.5.json` — official Mojang version metadata, including the main class, library download information, asset index, and launch arguments.

## Download

Download **PlutanaClient-1.16.5.zip** from the [latest GitHub release](https://github.com/Plutana-eng-hash/1.16.5-Cli/releases/tag/plutana-client-1.16.5-latest).

## Use with your client runner

Extract both files and give the JAR and JSON to your existing runner. The JSON describes the libraries, assets and launch arguments required for Minecraft 1.16.5; it does not bundle those libraries or assets themselves.

This package is a vanilla Minecraft client JAR plus its version JSON. It is not a launcher, installer, Fabric mod, or standalone all-in-one runtime.

## Build locally

Requirements: Python 3.

```bash
python tools/build_client.py --output dist/PlutanaClient-1.16.5.jar --metadata-output dist/1.16.5.json
```

Minecraft is © Mojang Studios / Microsoft. This independent project is not affiliated with Mojang or Microsoft.
