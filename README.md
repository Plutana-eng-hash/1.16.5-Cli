# Plutana Client 1.16.5

Plutana is a customized **standalone Minecraft Java 1.16.5 client**. Changes are applied directly to Minecraft source and rebuilt into the client JAR. It is not a Fabric mod and does not require Fabric Loader, Fabric API, or a mods folder.

## Client features

- Compact, draggable ImGui-style panel, opened with Numpad 0 or the pause-menu button.
- Six settings sections: Visuals, World, HUD, Entity, Animations, and Misc.
- FPS, memory, coordinates, crosshair dot, accent color, block-outline color, and entity-outline options.
- Vanilla graphics and input controls, including smooth camera, view bobbing, break/place particles, shadows, fancy graphics, VSync, subtitles, auto-jump, and inverted mouse.
- Brightness and FOV presets.
- Opaque dark block-forest loading backdrop with resource-reload progress; text waits until fonts are ready.
- No gameplay automation or cheat features.

## Build on Windows

Install a Java 8 JDK, Python 3, and Git for Windows, and make sure all three are on PATH. Double-click `build-client.bat`. It downloads the Minecraft 1.16.5 source build environment, prepares the source, applies Plutana's changes, and rebuilds the client.

The output is `dist/Plutana-1.16.5.jar`, `dist/Plutana-1.16.5.json`, and `dist/Plutana-1.16.5.zip` (the ZIP contains exactly those two files).

## GitHub Actions

Push to `main` or manually run **Build Standalone Plutana Minecraft 1.16.5 Client**. The workflow verifies the rebuilt JAR contains Minecraft's launch class and Plutana's compiled client classes, checks the matching JSON, and uploads the two-file ZIP.

## Install

Extract the ZIP into `.minecraft/versions/Plutana-1.16.5/`. The directory must contain `Plutana-1.16.5.jar` and `Plutana-1.16.5.json`. Select **Plutana-1.16.5** in your launcher. The JSON uses vanilla 1.16.5 metadata with the download section removed so the launcher uses the modified JAR in that folder. A compatible Java runtime is still required.


## Windows launcher (separate build)

The Go launcher is in `Launcher/` and is built independently from the Minecraft client. Run the **Build Plutana Launcher (Windows EXE)** GitHub Actions workflow to produce `Plutana-Launcher.exe`.

Keep the launcher executable in the same folder as `Plutana-1.16.5.jar` and `Plutana-1.16.5.json`. The launcher checks that the JAR and JSON match, downloads required Minecraft libraries and assets into a local `.minecraft` folder, and can install a portable Eclipse Temurin Java 8 runtime into `runtime/`. It does not bundle the game JAR, JSON, or Java runtime into the EXE. The launcher-only workflow publishes its own EXE artifact and release without running or changing the client build.
