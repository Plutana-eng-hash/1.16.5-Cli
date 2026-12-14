# Plutana Client 1.16.5

Plutana is a client-side Fabric customization mod for Minecraft Java 1.16.5. It includes a Visuals/World settings panel, a draggable purple in-game menu toggle, HUD options, and configurable block-outline colors. It does not add cheats.

## Build on Windows

Install a Java 8 JDK and Python 3, then double-click **build-client.bat**. It compiles the Plutana mod, downloads and verifies Mojang's official Minecraft 1.16.5 client files, creates the Fabric launcher profile JSON, and packages everything into:

\`dist/PlutanaClient-1.16.5.zip\`

## GitHub Actions build

Push to \`main\` or run the **Build Plutana Client 1.16.5** workflow manually. A successful run uploads the same ZIP as a workflow artifact and attaches it to the latest Plutana 1.16.5 release.

## Install

Extract the ZIP into your Minecraft game directory (or the equivalent game directory in PojavLauncher). It contains:

- \`versions/1.16.5/1.16.5.jar\` — Mojang's verified Minecraft 1.16.5 client JAR.
- \`versions/1.16.5/1.16.5.json\` — Mojang's matching version metadata.
- \`versions/PlutanaClient-1.16.5/PlutanaClient-1.16.5.json\` — Fabric launcher profile inheriting the vanilla 1.16.5 version.
- \`mods/PlutanaClient-1.16.5.jar\` — compiled Plutana customization mod.
- \`mods/fabric-api-0.42.0+1.16.jar\` — required Fabric API dependency.

Select **PlutanaClient-1.16.5** in a launcher that supports Fabric version profiles. The customizations are a Fabric mod, so the vanilla game JAR remains the official Mojang JAR; the Plutana code is compiled into the mod JAR in \`mods/\`. This is the valid Fabric client layout, not a mod JAR renamed to impersonate the game.

## In-game controls

- Open Plutana from the pause menu or press **Right Shift**.
- **Visuals** controls FPS, memory, HUD background, crosshair dot, and accent color.
- **World** controls the targeted block outline visibility/color and block coordinates.
- Drag the purple on-screen toggle to reposition it; tap it to open the settings and tap again to close.
- Settings are saved to \`config/plutana-client.properties\`.

The package does not bundle Java. Use a Java runtime supported by your launcher for Minecraft 1.16.5.
