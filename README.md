# Plutana Client 1.16.5

Plutana is a customized **standalone Minecraft Java 1.16.5 client**. Changes are applied directly to Minecraft source and rebuilt into the client JAR. It is not a Fabric mod and does not require Fabric Loader, Fabric API, or a mods folder.

## Client features

- Compact, draggable black/purple customization window; open with Numpad 0 or from the pause menu.
- Visuals, World, HUD, and Entity tabs with scroll-wheel and draggable-scrollbar navigation.
- Settings auto-save.
- Vanilla graphics/input controls including view bobbing, entity shadows, fancy graphics, auto-jump, smooth camera, VSync, inverted mouse, and subtitles.
- Block-outline visibility and color customization.
- HUD options for FPS, memory, coordinates, background, and crosshair dot.
- Optional player/mob entity outlines.
- Resource reload overlay with live reload progress, Minecraft 1.16.5 title-panorama background, and delayed text until font resources are ready.
- No cheats or gameplay automation.

## Build on Windows

Install a **Java 8 JDK**, Python 3, and Git for Windows, and make sure all three are on PATH. Double-click `build-client.bat`.

The output is:

- `dist/Plutana-1.16.5.jar`
- `dist/Plutana-1.16.5.json`
- `dist/Plutana-1.16.5.zip` — contains exactly those two files.

## GitHub Actions

Push to `main` or manually run **Build Standalone Plutana Minecraft 1.16.5 Client**. The workflow verifies the rebuilt JAR contains Minecraft's launch class and Plutana's compiled client classes, checks the matching JSON, and uploads the two-file ZIP.

## Install

Extract the ZIP into the launcher's `.minecraft/versions/Plutana-1.16.5/` directory. The JAR and JSON must be named exactly `Plutana-1.16.5.jar` and `Plutana-1.16.5.json`. Select **Plutana-1.16.5** in the launcher.
