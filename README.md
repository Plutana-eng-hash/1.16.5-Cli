# Plutana Client JAR — Minecraft Java 1.16.5

This repository builds **one JAR file only**:

`PlutanaClient-1.16.5.jar`

The build downloads the official Minecraft Java 1.16.5 client JAR from Mojang's version metadata, verifies the SHA-1 checksum published by Mojang, validates the actual game entrypoint and copies the original JAR unchanged to the build output.

This is the genuine Minecraft 1.16.5 game client JAR, **not a Fabric mod, not a launcher, and not an installer**. No Microsoft sign-in or launcher UI is added by this build.

## Download

Open the repository's [Releases](https://github.com/Plutana-eng-hash/1.16.5-Cli/releases) page and download `PlutanaClient-1.16.5.jar` from **Plutana Client 1.16.5 (latest build)**.

The same build can be inspected in [GitHub Actions](https://github.com/Plutana-eng-hash/1.16.5-Cli/actions).

## Runtime note

Minecraft's client JAR is not a self-contained Java application. Your client runner must also provide the correct Minecraft 1.16.5 libraries and native libraries, game assets, and the launch arguments/classpath required by that version. This build deliberately does not bundle a launcher or duplicate those runtime files.

## Build locally

Requirements: Python 3.

```bash
python tools/build_client.py --output dist/PlutanaClient-1.16.5.jar
```

The script obtains the official 1.16.5 download URL and expected checksum from Mojang's version manifest. It refuses to produce an output if the downloaded JAR fails checksum or game-entrypoint validation.

## About custom Plutana features

The output is the genuine, unmodified Minecraft 1.16.5 client. It does not pretend that a Fabric mod is a complete game client. Adding custom Plutana gameplay/UI code directly inside the game JAR requires actual game-code patches and compatibility testing against the runner; simply renaming or merging a mod JAR would not make that work.

Minecraft is © Mojang Studios / Microsoft. This is an independent build workflow and is not affiliated with Mojang or Microsoft.
