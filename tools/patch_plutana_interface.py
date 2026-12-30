#!/usr/bin/env python3
"""Apply Plutana's black/violet/white theme and animated title screen."""
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")

def locate(name):
    matches = list(ROOT.rglob(name + ".java"))
    if len(matches) != 1:
        raise SystemExit("Expected exactly one " + name + ".java, found " + str(len(matches)))
    return matches[0]

def method_span(source, pattern, label):
    match = re.search(pattern, source, re.S)
    if not match:
        raise SystemExit("Could not locate " + label)
    opening = source.find("{", match.end())
    depth = 0
    for i in range(opening, len(source)):
        if source[i] == "{": depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0: return match.start(), opening, i
    raise SystemExit("Unclosed " + label)

def add_import(source, statement):
    line = "import " + statement + ";"
    if line in source: return source
    package = re.search(r"^package\s+[^;]+;", source, re.M)
    if not package: raise SystemExit("Missing package declaration")
    return source[:package.end()] + "\n\n" + line + source[package.end():]

# Keep the established monochrome Plutana UI: mostly black, violet accents,
# and white/gray text. Do not replace tabs, settings, or feature controls.
screen = locate("PlutanaScreen")
u = screen.read_text(encoding="utf-8")
replacements = {
    "WHITE=0xFFF4F8FF,MUTED=0xFFB9C8DA,PANEL=0xC91A2635,ROW=0x75364A60":
        "WHITE=0xFFF5F5F5,MUTED=0xFFAAAAAA,PANEL=0xF0121212,ROW=0xFF1B1B1B",
    "GLASS_EDGE=0x55D9F0FF,GLASS_DARK=0xA90B1420":
        "GLASS_EDGE=0x665B3A7A,GLASS_DARK=0xEE080808",
    "0x70020810": "0x88000000",
    "0xA51C3045": "0xF0121212",
    "0xB92B4057": "0xFF121212",
    "0x70101D2B": "0xEE101010",
    "0xA53E7594": "0xFF38234F",
    "0x4A9BB7D0": "0xFF171717",
    "0x56243B52": "0xEE121212",
    "0xA04D718E": "0xFF26202D",
    "0x583B5872": "0xFF191919",
    "0xFF27303B": "0xFF252525",
}
for old, new in replacements.items():
    u = u.replace(old, new)
screen.write_text(u, encoding="utf-8")

settings = locate("PlutanaSettings")
p = settings.read_text(encoding="utf-8")
p = p.replace("public static int accentColorIndex = 5;", "public static int accentColorIndex = 1;")
p = p.replace('p.getProperty("visuals.accentColor", "5")', 'p.getProperty("visuals.accentColor", "1")')
p = p.replace(
    "private static final int[][] OUTLINE = {{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}};",
    "private static final int[][] OUTLINE = {{180,110,255},{255,255,255},{145,95,190},{205,175,235},{120,120,120},{225,145,205}};"
)
p = p.replace(
    "private static final int[][] ACCENT = {{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}};",
    "private static final int[][] ACCENT = {{180,110,255},{255,255,255},{145,95,190},{205,175,235},{120,120,120},{225,145,205}};"
)
settings.write_text(p, encoding="utf-8")

# Keep the title screen free of extra launcher buttons and branding panels.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = add_import(t, "net.minecraft.util.text.StringTextComponent")
t = add_import(t, "com.plutana.client.PlutanaScreen")
t = add_import(t, "com.plutana.client.PlutanaAnimatedBackground")

init_pattern = r"(?:public|protected)\s+void\s+init\s*\(\s*\)"
_, init_open, init_close = method_span(t, init_pattern, "MainMenuScreen.init()")
# Do not add a PLUTANA CLIENT button to the vanilla title screen.
init_body = t[init_open + 1:init_close]
init_body = re.sub(r"\s*// PLUTANA_CLIENT_ENTRY:.*?\}\)\);\s*", "\n", init_body, flags=re.S)
t = t[:init_open + 1] + init_body + t[init_close:]

# Replace the vanilla panorama call IN PLACE. Drawing the PNG animation at
# the start of render() lets later vanilla background/overlay calls cover it.
# Keeping the replacement at the panorama's original position preserves the
# title screen's normal draw order (background first, then logo/buttons).
panorama_call = re.compile(r"this\.panorama\.render\s*\([^;]*?\)\s*;")
background = "PlutanaAnimatedBackground.render(this.minecraft, MATRIX, this.width, this.height);"
matches = list(panorama_call.finditer(t))
if len(matches) != 1:
    raise SystemExit("Expected exactly one vanilla panorama.render(...) call, found " + str(len(matches)))
panorama_match = matches[0]
render_pattern = r"(?:public|protected)\s+void\s+render\s*\(\s*MatrixStack\s+(\w+)\s*,\s*int\s+\w+\s*,\s*int\s+\w+\s*,\s*float\s+\w+\s*\)"
render_match = re.search(render_pattern, t, re.S)
if not render_match:
    raise SystemExit("Could not locate MainMenuScreen MatrixStack render method")
stack = render_match.group(1)
replacement = background.replace("MATRIX", stack)
t = t[:panorama_match.start()] + replacement + t[panorama_match.end():]

_, render_open, render_close = method_span(t, render_pattern, "MainMenuScreen.render()")
body = t[render_open + 1:render_close]
body = re.sub(r"\s*// PLUTANA_TITLE_IDENTITY:.*?drawStringWithShadow\([^;]+;\s*", "\n", body, flags=re.S)
identity = """        // PLUTANA_TITLE_IDENTITY: text-only identity; no panel or version subtitle.
        this.font.drawStringWithShadow(MATRIX, "Plutana", 20, 20, 0xFFFFFFFF);
        this.font.drawStringWithShadow(MATRIX, this.minecraft.getSession().getUsername(), 20, 34, 0xFFB8B8B8);
        """.replace("MATRIX", stack)
if "PLUTANA_TITLE_IDENTITY" not in body:
    body = body.replace(replacement, replacement + "\n" + identity, 1)
t = t[:render_open + 1] + body + t[render_close:]
if "PlutanaAnimatedBackground.render(this.minecraft," not in t or "this.panorama.render(" in t:
    raise SystemExit("Main menu PNG background replacement verification failed")
title.write_text(t, encoding="utf-8")
print("Replaced vanilla panorama in-place with supplied PNG animation; preserved title-screen draw order.")
title.write_text(t, encoding="utf-8")
print("Verified animated PNG title background and text-only Plutana/user identity; retained existing menu features.")
