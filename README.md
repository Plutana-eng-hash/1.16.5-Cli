# Plutana Client — Minecraft 1.16.5

Plutana Client is a Fabric-based client pack for Minecraft Java Edition 1.16.5.

## What gets built

GitHub Actions produces two artifacts:

1. **PlutanaClient-1.16.5.jar** — the original Plutana client-side mod. It adds an FPS/memory HUD, toggled with **F8**.
2. **PlutanaClient-1.16.5.mrpack** — the installable optimized client pack. It contains the Plutana mod and a Modrinth manifest that makes the launcher download compatible performance mods from their official CDN URLs.

The pack resolves current listed Fabric releases that explicitly support Minecraft 1.16.5. It includes Sodium, Lithium, Phosphor, FerriteCore, LazyDFU, Entity Culling, Dynamic FPS, Krypton, Memory Leak Fix, and Fabric API (plus any required dependencies reported by Modrinth).

The pack does **not** rehost third-party mod binaries. It records official download URLs and SHA-1/SHA-512 hashes. Sodium's license does not permit redistribution, so it is fetched by the user's Modrinth-compatible launcher from the official CDN.

## Performance features

- **Sodium:** optimized rendering, chunk building, reduced frame-time stutter.
- **Lithium:** optimized game logic, entity and block ticking.
- **Phosphor:** optimized lighting engine for pre-1.19 versions.
- **FerriteCore:** lower memory use.
- **LazyDFU:** faster startup.
- **Entity Culling:** avoids rendering hidden entities.
- **Dynamic FPS:** reduces resource use when the game is unfocused.
- **Krypton:** network optimizations.
- **Memory Leak Fix:** fixes known memory leaks.
- **Plutana HUD:** live FPS and JVM memory display; press F8 to toggle.

Performance varies by hardware, graphics drivers, world, and server. Sodium does not support some Android OpenGL translation layers.

## Requirements

- Minecraft Java Edition 1.16.5
- Java 8 to run Minecraft 1.16.5
- A Modrinth-compatible launcher (such as Modrinth App or Prism Launcher) to import the `.mrpack`
- JDK 8 to build this legacy project

## Install the optimized client

1. Open the repository's latest successful [GitHub Actions build](https://github.com/Plutana-eng-hash/1.16.5-Cli/actions).
2. Download the **PlutanaClient-1.16.5** artifact ZIP.
3. Extract it and import `PlutanaClient-1.16.5.mrpack` into Modrinth App or Prism Launcher.
4. Let the launcher download Minecraft 1.16.5, Fabric Loader, and the listed performance mods.
5. Launch the created instance. Press **F8** to toggle the Plutana HUD.

## Build locally

Linux/macOS:

```bash
chmod +x ./gradlew
./gradlew --no-daemon clean build copyClientJar
python3 tools/create_modrinth_pack.py
```

Windows:

```bat
gradlew.bat --no-daemon clean build copyClientJar
py tools\create_modrinth_pack.py
```

Outputs:

```
build/client/PlutanaClient-1.16.5.jar
build/distributions/PlutanaClient-1.16.5.mrpack
```

## Important distinction: JAR vs complete Minecraft client

The JAR is a Fabric **client mod**, not a standalone Minecraft game executable. Minecraft's proprietary client JAR, assets, and libraries must be installed by an authorized launcher; this repository does not copy or redistribute them. The `.mrpack` is the complete installable client configuration with the Plutana mod and performance-mod download manifest.

## License

Original Plutana code in this repository is MIT-licensed. Third-party mods retain their own licenses and are downloaded separately from their official sources.
