# Plutana Client 1.16.5

Plutana is a client-side Fabric customization client for Minecraft Java 1.16.5. It includes a compact Visuals/World settings panel, a draggable purple in-game menu toggle, HUD options, and configurable block-outline colors. It does not add cheats.

## Build

Run the **Build Plutana Client 1.16.5** GitHub Actions workflow (or push to `main`). It:

1. Compiles the Plutana Fabric mod with the repository's Gradle wrapper.
2. Downloads and SHA-1 verifies Mojang's official Minecraft 1.16.5 client JAR and version metadata.
3. Downloads the matching Fabric Loader launcher profile and Fabric API dependency.
4. Packages a launcher-ready ZIP and verifies that its JARs, JSON, mod classes, and ZIP entries are present and readable.

The build artifact is `PlutanaClient-1.16.5.zip`.

## Installation

Extract the ZIP into the Minecraft `.minecraft` directory (or the equivalent game directory in PojavLauncher). Keep the folder structure:

- `versions/PlutanaClient-1.16.5/PlutanaClient-1.16.5.jar`
- `versions/PlutanaClient-1.16.5/PlutanaClient-1.16.5.json`
- `mods/PlutanaClient-1.16.5.jar`
- `mods/fabric-api-0.42.0+1.16.jar`

Select **PlutanaClient-1.16.5** in the launcher. The version JAR is Mojang's official 1.16.5 game JAR; the Plutana customizations are compiled into the Plutana mod JAR in the ZIP's `mods` folder. This is the supported Fabric installation layout—renaming a mod JAR to the Minecraft client JAR would not make a working standalone client.

## In-game controls

- Open **Plutana Client** from the pause menu or press **Right Shift**.
- Use **Visuals** for FPS, memory, HUD background, crosshair dot, and accent color.
- Use **World** for block outline visibility/color and block coordinates.
- Drag the small purple on-screen button to reposition it. Tap it to open the settings; tap it again in the settings screen to close.
- Settings are saved to `config/plutana-client.properties`.

These settings are visual customizations only; they do not change game rules or provide gameplay cheats.
