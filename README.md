# Plutana Client — Minecraft Java 1.16.5

Plutana is a complete Windows Minecraft Java client project for **Minecraft 1.16.5**. It is built from a pinned, MIT-licensed open-source client and launcher codebase, then patched for Plutana branding, offline profiles, and a stronger 1.16.5 performance preset.

## What the build produces

GitHub Actions builds two separate files:

- **PlutanaClient-1.16.5-Setup.exe** — the actual Windows launcher/client. It installs the official Minecraft 1.16.5 game files, Java runtime, Fabric Loader, libraries, assets and native libraries, then launches the game with the Plutana client.
- **PlutanaClient-1.16.5.jar** — the in-game Fabric client component. This contains the HUD, menu, zoom and client features; it is not the whole Minecraft game by itself.

Minecraft's proprietary game files are downloaded by the launcher from Mojang's official metadata and file servers. They are not copied into this repository or redistributed.

## Client features

The upstream client source provides:

- Custom main menu and in-game client menu (Right Shift).
- HUD modules including FPS, CPS, ping, coordinates, keystrokes, armor, potions, memory and more.
- Zoom (C), crosshair options, cosmetics UI and configurable HUD placement.
- Built-in Modrinth browser for compatible mods, resource packs and shaders.
- Separate game instance data and automatic Java/game dependency installation.
- Offline profiles for singleplayer and offline-mode servers. Microsoft sign-in remains optional; online-mode servers still require a valid Minecraft account.

## 1.16.5 performance preset

The launcher automatically checks and installs compatible Fabric releases for:

- Sodium — rendering and frame-time optimization.
- Lithium — game logic optimization.
- FerriteCore — memory reduction.
- Phosphor — lighting engine optimization.
- LazyDFU — faster startup.
- Dynamic FPS — lower resource use while unfocused.
- Krypton — networking optimizations.
- Fabric API and Mod Menu — required client infrastructure and mod management.

Each mod is resolved for Minecraft 1.16.5 from Modrinth at launch. If a compatible release is unavailable, the launcher logs the issue and continues with the compatible mods it can install. Entity Culling is deliberately not forced into this preset: its 1.16.5 release is marked outdated/unsupported by its current project page.

The 1.16.5 Plutana client build uses Java 17 because its client code requires it. The launcher downloads and manages the runtime; Java does not need to be installed manually.

## Download and install

1. Open [GitHub Actions](https://github.com/Plutana-eng-hash/1.16.5-Cli/actions).
2. Open the latest successful **Build Plutana Minecraft 1.16.5 Client** run.
3. Download the **PlutanaClient-1.16.5-Windows** artifact.
4. Extract the ZIP and run **PlutanaClient-1.16.5-Setup.exe**.
5. Start Plutana Client, choose Minecraft 1.16.5, select or create an account profile, and press Play.
6. The first launch downloads the official game files and Java runtime. Later launches reuse the installed files.

Offline profiles work for singleplayer and servers configured for offline-mode authentication. They do not bypass authentication on online-mode servers.

## Build from source

Requirements: Windows, Git with submodule support, Node.js 22, and JDK 25 for building. The launcher downloads Java 17 for the Minecraft 1.16.5 game runtime.

```powershell
git clone --recurse-submodules https://github.com/Plutana-eng-hash/1.16.5-Cli.git
cd 1.16.5-Cli
node tools/prepare_plutana_client.mjs

cd upstream/ezclient/mod
.\gradlew.bat --no-daemon -Pmc=1.16.5 clean build

cd ..\launcher
npm ci
npm run build
npm run dist
```

The client mod JAR is copied into `upstream/ezclient/launcher/client-mods/1.16.5/`. The Windows installer is created in `upstream/ezclient/launcher/release/`.

## Source and licenses

The client and launcher foundation is pinned as the `upstream/ezclient` Git submodule at commit `eb0eea99894e4edba12d761578ff33d717bdae92`.

- [ezclient source repository](https://github.com/ezclient/ezclient)
- [MIT license](https://github.com/ezclient/ezclient/blob/main/LICENSE)

The build keeps the upstream license with the upstream source. Third-party mods keep their own licenses and are downloaded from their official Modrinth-hosted files. Minecraft is © Mojang Studios / Microsoft; this is an independent, unofficial client.
