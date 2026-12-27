#!/usr/bin/env python3
"""Fail-fast checks for the generated Minecraft source before Gradle compilation."""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")

def require(path: Path, description: str) -> str:
    if not path.is_file():
        raise SystemExit("Missing " + description + ": " + str(path))
    return path.read_text(encoding="utf-8")

def unique(name: str) -> Path:
    matches = list(ROOT.rglob(name + ".java"))
    if len(matches) != 1:
        raise SystemExit("Expected exactly one " + name + ".java; found " + str(len(matches)))
    return matches[0]

screen = require(unique("PlutanaScreen"), "in-game menu")
settings = require(unique("PlutanaSettings"), "settings implementation")
hooks = require(unique("PlutanaHooks"), "render/gameplay hooks")
loading = require(unique("PlutanaLoadingScreen"), "loading screen")

checks = [
    (screen, "public final class PlutanaScreen", "menu class declaration"),
    (screen, "New layout: compact left navigation rail", "complete menu layout redesign"),
    (screen, "private void dropdown(", "dropdown control implementation"),
    (screen, "private void slider(", "slider control implementation"),
    (screen, "updateMenuSlider", "draggable slider interaction"),
    (screen, "mouseScrolled(double mx,double my,double d)", "menu tab and content scrolling"),
    (settings, "static void load()", "settings loader"),
    (settings, "static void save()", "settings persistence"),
    (hooks, "renderEntityEsp", "entity ESP renderer"),
    (hooks, "scanEspBlocks", "block ESP scanner"),
    (hooks, "blockScanCursor+4096", "bounded incremental block scanning"),
    (hooks, "lastBlockEspCompleteTick", "periodic block ESP cache refresh"),
    (hooks, "ESP_RENDER_CACHE", "cached ESP entity iteration"),
    (hooks, "RADAR_ENTITY_CACHE", "throttled radar entity cache"),
    (hooks, "performanceProfile==2", "performance-profile scan throttling"),
    (settings, "performance.profile", "persisted performance profile"),
    (screen, "Client profile:", "performance profile selector"),
    (loading, 'getDeclaredField("currentProgress")', "exact Minecraft 1.16.5 loading progress field"),
    (loading, "loading_forest.png", "existing forest loading artwork"),
    (loading, "0xFFFFFFFF", "white loading progress fill"),
]
for source, needle, description in checks:
    if needle not in source:
        raise SystemExit("Missing generated " + description)

if "getDeclaredFields()" in loading:
    raise SystemExit("Loading screen must not guess progress by scanning arbitrary float fields")
if "ESP style:" in screen or "Skeleton" in screen:
    raise SystemExit("Menu advertises an ESP rendering style that is not implemented")

print("Patch validation passed: menu, persisted settings, ESP hooks, exact loading progress and white bar.")
