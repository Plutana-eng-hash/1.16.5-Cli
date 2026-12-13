# Plutana Client — Minecraft 1.16.5

Plutana Client is a Fabric client-side project for Minecraft Java Edition 1.16.5.

## What this repository builds

The build produces **PlutanaClient-1.16.5.jar**, a Fabric client mod JAR. It is not a standalone copy of Minecraft. The official Minecraft game files remain installed by a Minecraft-compatible launcher, which respects Mojang's distribution and account requirements.

The custom mod currently provides:
- An in-game FPS and Java memory HUD.
- F8 toggle for the HUD.
- A lightweight client-only implementation targeting Java 8.

## Performance stack

For substantial game-performance improvements, install compatible Fabric optimization mods alongside Plutana Client. Recommended 1.16.5 projects include:

- **Sodium** — optimized rendering and reduced frame-time stutter.
- **Lithium** — game logic and tick optimizations.
- **Phosphor** — lighting engine optimizations for pre-1.19.
- **FerriteCore** — reduced memory use.
- **LazyDFU** — faster startup.
- **Entity Culling** — skips rendering entities hidden from view.
- **Dynamic FPS** — reduces resource use while the game is unfocused.
- **Krypton** — network optimizations.
- **Memory Leak Fix** — fixes known memory leaks.

Install only files explicitly marked for Fabric and Minecraft 1.16.5. Some mods have their own licensing and distribution restrictions; download them from their official project pages rather than repackaging their JARs here. Sodium's license in particular does not permit redistribution.

## Requirements

- Minecraft Java Edition 1.16.5
- Fabric Loader
- Java 8 to run Minecraft 1.16.5
- JDK 8 to build this legacy project

## Build

Linux/macOS:

```bash
chmod +x ./gradlew
./gradlew clean build copyClientJar
```

Windows:

```bat
gradlew.bat clean build copyClientJar
```

The custom client mod JAR is written to:

```
build/client/PlutanaClient-1.16.5.jar
```

## Install

1. Install Fabric Loader for Minecraft 1.16.5.
2. Put `PlutanaClient-1.16.5.jar` in the instance's `mods` folder.
3. Add the compatible optimization mods listed above to the same `mods` folder.
4. Launch the Fabric 1.16.5 profile.
5. Press **F8** to hide or show the Plutana HUD.

## Automated builds

Every push to `main` runs the GitHub Actions build and verifies that the output contains Fabric metadata and the compiled Plutana client entrypoint. Download the JAR from the successful workflow's Artifacts section.

## Legal note

This repository contains original client mod code and build configuration. It does not redistribute Minecraft's proprietary client JAR, assets, or libraries. Minecraft must be obtained through an authorized launcher. Third-party mods retain their respective licenses and are not included in this repository's JAR.
