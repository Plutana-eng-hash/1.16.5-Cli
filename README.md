# Plutana Client 1.16.5

Plutana is a modified Minecraft Java 1.16.5 client. Its custom settings screen, HUD options, and block-outline controls are compiled into the Minecraft client source build. This is not a Fabric mod package.

## Build

The GitHub Actions workflow uses the 1.16.5 MCP-Reborn source-generation pipeline to generate Minecraft source, applies the Plutana source patches, compiles the modified client, and packages a launcher-ready JAR plus version JSON.

The workflow verifies that the custom settings classes are inside the final JAR and publishes the JAR, JSON, and ZIP as workflow artifacts and release assets.

## In-game settings

Open the pause menu and select **Plutana Client**. The **Visuals** tab controls the FPS counter, memory meter, HUD background, crosshair dot, and accent color. The **World** tab controls the target block outline, its color, and block coordinates in the HUD. Settings are saved to \`config/plutana-client.properties\`.

These are visual customizations only; they do not add cheats or gameplay advantages.

## Installation

Place \`PlutanaClient-1.16.5.jar\` and \`PlutanaClient-1.16.5.json\` in a folder named \`PlutanaClient-1.16.5\` under the Minecraft \`versions\` directory. Select the matching version in the launcher.
