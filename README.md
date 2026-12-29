# Plutana Client 1.16.5

Plutana is a customized **standalone Minecraft Java 1.16.5 client**. Changes are applied directly to Minecraft source and rebuilt into the client JAR. It is not a Fabric mod and does not require Fabric Loader, Fabric API, or a mods folder.

## Client features

- Compact, draggable ImGui-style panel, opened with Numpad 0 or the pause-menu button.
- Seven in-game tabs: HUD, Waypoints, Blocks, ESP, Combat, Render, and Performance.
- FPS, memory, coordinates, crosshair dot, accent color, block-outline color, and entity-outline options.
- Vanilla graphics and input controls, including smooth camera, view bobbing, break/place particles, shadows, fancy graphics, VSync, subtitles, auto-jump, and inverted mouse.
- Multiplayer is unlocked in the rebuilt vanilla client itself: the main-menu Multiplayer button, server permission check, and online-chat permission are patched into Minecraft source. Realms remains account-gated.
- Brightness and FOV presets.
- Full-screen forest-art loading background with a thin white resource-reload progress bar and no panel, track, logo, or loading text.
- Entity ESP currently exposes the implemented 3D bounding-box mode; unsupported glow and skeleton modes are deliberately not offered in the menu. Experimental block ESP and combat-related options remain subject to in-game verification.

## Build architecture and validation

The standalone-client workflow checks out MCP-Reborn, generates Minecraft 1.16.5 source in a temporary build directory, and applies the scripts in `tools/`. Those Python patchers—not the older Fabric prototype under `src/main/java`—are the source of truth for the standalone client. The generated source is compiled and packaged by the workflow.

Before running the patchers, GitHub Actions compiles every Python script for syntax errors. After patching, `tools/validate_patch_sources.py` checks that the generated menu, persisted settings, ESP hooks, incremental block scanner and loading screen are present before Gradle starts.

The block ESP scanner processes a bounded number of positions per game tick, refreshes its cache periodically, and rebuilds when the player moves or its configuration changes. This reduces large one-frame scan spikes; it does not guarantee zero performance impact on every system.

The Windows Forms launcher uses XInput when available and a WinMM joystick fallback for legacy devices. Legacy device input depends on the axes and buttons exposed by the device driver. Injected input is released when Minecraft loses foreground focus or the controller disconnects.

## Distribution note

The standalone output contains a rebuilt Minecraft client, not just Plutana-owned mod code. Review the applicable Minecraft usage terms and MCP-Reborn licensing/distribution conditions before publishing or redistributing generated client binaries. The build workflow's successful compilation does not itself grant distribution rights.

## Build on Windows

Install a Java 8 JDK, Python 3, and Git for Windows, and make sure all three are on PATH. Double-click `build-client.bat`. It downloads the Minecraft 1.16.5 source build environment, prepares the source, applies Plutana's changes, and rebuilds the client.

The output is `dist/Plutana-1.16.5.jar`, `dist/Plutana-1.16.5.json`, and `dist/Plutana-1.16.5.zip` (the ZIP contains exactly those two files).

## GitHub Actions

Push to `main` or manually run **Build Standalone Plutana Minecraft 1.16.5 Client**. The workflow verifies the rebuilt JAR contains Minecraft's launch class and Plutana's compiled client classes, checks the matching JSON, and uploads the two-file ZIP.

## Install

Extract the ZIP into `.minecraft/versions/Plutana-1.16.5/`. The directory must contain `Plutana-1.16.5.jar` and `Plutana-1.16.5.json`. Select **Plutana-1.16.5** in your launcher. The JSON uses vanilla 1.16.5 metadata with the download section removed so the launcher uses the modified JAR in that folder. A compatible Java runtime is still required.


## Windows launcher

The Windows launcher is a self-contained **Windows Forms EXE** built from `LauncherGUI/`. It uses a dark Plutana-style interface with Home, Versions, Profile, Settings, Controller, and Console pages, a client-file check, launch status, and a live output console.

Keep these three files together in one folder:

- `Plutana-Launcher.exe`
- `Plutana-1.16.5.jar`
- `Plutana-1.16.5.json`

The launcher reads the matching JSON and JAR from its own folder. It does not replace, rename, or move either client file. The embedded launch engine downloads missing Minecraft libraries/assets into the selected game directory and launches the standalone client. The Profile page currently supports an offline player name and remote avatar/skin preview. **It does not yet upload or apply a custom in-game skin.** Java Edition's vanilla offline profile cannot use a custom skin on multiplayer servers; proper skin support needs either Microsoft/Minecraft account authentication and a supported skin upload flow, or a client-side skin implementation. The launcher must not claim that a preview is an applied skin.

The Settings page includes Low-end, Balanced, High-end, and Custom presets, plus individual controls for Java memory, render distance, FPS cap, graphics quality, particles, smooth lighting, VSync, and fullscreen. These graphics settings are written to the Minecraft 1.16.5 `options.txt` file before launch. Game directory, portable Java 8 preference, and custom Java executable path are also supported. Settings are saved in the user's AppData folder.

The controller service stops polling entirely while disabled, reducing unnecessary background work. When enabled, it continues to poll controller input and releases injected controls when Minecraft loses focus or the device disconnects.

Run the **Build Plutana Launcher (Windows Forms EXE)** GitHub Actions workflow to build the self-contained Windows x64 executable. The launcher workflow is independent from the Minecraft client build.
