#!/usr/bin/env python3
"""Add the Plutana glass theme and a branded entry point to Minecraft's title screen."""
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

# Give the existing custom module menu the blue-glass visual language from
# the supplied reference, while retaining all existing tabs and settings.
screen = locate("PlutanaScreen")
s = screen.read_text(encoding="utf-8")
s = s.replace("PANEL=0xF0141922,ROW=0xFF202A36", "PANEL=0xE8243B5B,ROW=0xD832527D")
s = s.replace("private static final int WHITE=0xFFFFFFFF,MUTED=0xFFD0D8E4,PANEL=0xF0141922,ROW=0xFF202A36;",
              "private static final int WHITE=0xFFF5FAFF,MUTED=0xFFD4E5F5,PANEL=0xE8243B5B,ROW=0xD832527D;")
s = s.replace("private static final int WHITE=0xFFFFFFFF,MUTED=0xFFD0D8E4,PANEL=0xF0141922,ROW=0xFF202A36;",
              "private static final int WHITE=0xFFF5FAFF,MUTED=0xFFD4E5F5,PANEL=0xE8243B5B,ROW=0xD832527D;")
screen.write_text(s, encoding="utf-8")

settings = locate("PlutanaSettings")
p = settings.read_text(encoding="utf-8")
p = p.replace("public static int accentColorIndex = 5;", "public static int accentColorIndex = 0;")
p = p.replace('p.getProperty("visuals.accentColor", "5")', 'p.getProperty("visuals.accentColor", "0")')
p = p.replace("{{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}}",
              "{{48,205,232},{80,155,255},{100,230,190},{180,145,255},{255,190,90},{255,120,155}}")
p = p.replace("{{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}}",
              "{{48,205,232},{80,155,255},{100,230,190},{180,145,255},{255,190,90},{245,247,250}}")
settings.write_text(p, encoding="utf-8")

# Keep the vanilla title screen free of a client/menu-toggle button.
# The custom menu is opened only in-world with INSERT; it must not launch
# over MainMenuScreen or replace the normal title-screen flow.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = re.sub(r"(?m)^import com\.plutana\.client\.PlutanaScreen;\s*\n", "", t)
title.write_text(t, encoding="utf-8")
# Remove the legacy "Menu Toggles" entry if an older patch or source revision
# added it. Remove it from both the visible button list and input children.
init_pattern = r"(?:public|protected)\s+void\s+init\s*\(\s*\)"
_, init_open, init_close = method_span(t, init_pattern, "MainMenuScreen.init()")
init_body = t[init_open + 1:init_close]
remove_toggle = """
        java.util.function.Predicate<net.minecraft.client.gui.widget.button.Button> isMenuToggle =
            button -> button.getMessage().getString().trim().equalsIgnoreCase("Menu Toggles");
        this.buttons.removeIf(widget ->
            widget instanceof net.minecraft.client.gui.widget.button.Button &&
            isMenuToggle.test((net.minecraft.client.gui.widget.button.Button) widget));
        this.children.removeIf(widget ->
            widget instanceof net.minecraft.client.gui.widget.button.Button &&
            isMenuToggle.test((net.minecraft.client.gui.widget.button.Button) widget));
"""
if 'equalsIgnoreCase("Menu Toggles")' not in init_body:
    init_body += remove_toggle
    t = t[:init_open + 1] + init_body + t[init_close:]
title.write_text(t, encoding="utf-8")

# Add a compact glass identity panel after vanilla's title-screen rendering.
render_pattern = r"(?:public|protected)\s+void\s+render\s*\(\s*MatrixStack\s+(\w+)\s*,\s*int\s+\w+\s*,\s*int\s+\w+\s*,\s*float\s+\w+\s*\)"
render_match = re.search(render_pattern, t, re.S)
if not render_match:
    raise SystemExit("Could not locate MainMenuScreen MatrixStack render method")
stack = render_match.group(1)
_, render_open, render_close = method_span(t, render_pattern, "MainMenuScreen.render()")
body = t[render_open + 1:render_close]
if "PLUTANA_TITLE_TEXT" not in body:
    overlay = """
        // PLUTANA_TITLE_TEXT: text-only branding; no panel, logo tile, or background overlay.
        MATRIX.push();
        MATRIX.translate(18.0D, 18.0D, 0.0D);
        MATRIX.scale(1.65F, 1.65F, 1.0F);
        this.font.drawStringWithShadow(MATRIX, "Plutana", 0, 0, 0xFFFFFFFF);
        MATRIX.push();
        MATRIX.translate(0.0D, 15.0D, 0.0D);
        MATRIX.scale(0.58F, 0.58F, 1.0F);
        this.font.drawStringWithShadow(MATRIX, "1.16.5  •  CLIENT", 0, 0, 0xFFB8C4D2);
        MATRIX.pop();
        MATRIX.pop();
        """.replace("MATRIX", stack)
    t = t[:render_close] + overlay + t[render_close:]
title.write_text(t, encoding="utf-8")
print("Applied Plutana blue-glass module palette and compact text-only Plutana title with version subtitle; no title background panel is drawn.")
