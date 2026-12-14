# Plutana Client 1.16.5

Plutana is a customized **standalone Minecraft Java 1.16.5 client**. Its changes are applied to Minecraft's own source and rebuilt into the client JAR. It is not a Fabric mod and does not require Fabric Loader, Fabric API, or a `mods` folder.

## Client features

- Plutana loading screen with the real resource-reload progress.
- Custom Visuals and World settings screen, opened from the in-game pause menu.
- Draggable purple floating shortcut.
- FPS, memory, coordinates, HUD background, and crosshair display options.
- Block outline visibility and color customization.
- No cheats or gameplay automation.

## Build on Windows

Install a **Java 8 JDK**, Python 3, and Git for Windows, and make sure all three are on PATH. Double-click `build-client.bat`. It downloads the Minecraft 1.16.5 source build environment, prepares the source, applies Plutana's changes, and rebuilds the client.

The output is:

- `dist/Plutana-1.16.5.jar`
- `dist/Plutana-1.16.5.json`
- `dist/Plutana-1.16.5.zip` — contains exactly those two files.

## GitHub Actions

Push to `main` or manually run **Build Standalone Plutana Minecraft 1.16.5 Client**. The workflow verifies the rebuilt JAR contains Minecraft's launch class and Plutana's compiled client classes, checks the matching JSON, and uploads the two-file ZIP.

## Install

Extract the ZIP into the launcher's `.minecraft/versions/Plutana-1.16.5/` directory. The two files must be named exactly:

```
.minecraft/
└── versions/
    └── Plutana-1.16.5/
        ├── Plutana-1.16.5.jar
        └── Plutana-1.16.5.json
```

Select **Plutana-1.16.5** in the launcher. The JSON is based on Minecraft 1.16.5's launch metadata and has its vanilla download section removed so the launcher uses the modified JAR in that folder. A Java runtime supported by the launcher is still required.
