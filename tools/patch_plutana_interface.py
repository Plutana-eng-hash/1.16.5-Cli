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

# Add a small, persistent PLUTANA entry point to the actual vanilla title screen.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = add_import(t, "net.minecraft.client.gui.widget.button.Button")
t = add_import(t, "net.minecraft.util.text.StringTextComponent")
t = add_import(t, "com.plutana.client.PlutanaScreen")
t = add_import(t, "com.plutana.client.PlutanaAnimatedBackground")

init_pattern = r"(?:public|protected)\s+void\s+init\s*\(\s*\)"
_, init_open, init_close = method_span(t, init_pattern, "MainMenuScreen.init()")
body = t[init_open + 1:init_close]
if "PLUTANA_CLIENT_ENTRY" not in body:
    button = """
        // PLUTANA_CLIENT_ENTRY: open the same in-game module menu from the title screen.
        this.addButton(new Button(this.width - 112, 10, 102, 22,
            new StringTextComponent("PLUTANA CLIENT"),
            button -> this.minecraft.displayGuiScreen(new PlutanaScreen(this))));
        """
    t = t[:init_close] + button + t[init_close:]

# Add a compact glass identity panel after vanilla's title-screen rendering.
render_pattern = r"(?:public|protected)\s+void\s+render\s*\(\s*MatrixStack\s+(\w+)\s*,\s*int\s+\w+\s*,\s*int\s+\w+\s*,\s*float\s+\w+\s*\)"
render_match = re.search(render_pattern, t, re.S)
if not render_match:
    raise SystemExit("Could not locate MainMenuScreen MatrixStack render method")
stack = render_match.group(1)
_, render_open, render_close = method_span(t, render_pattern, "MainMenuScreen.render()")
body = t[render_open + 1:render_close]
# Minecraft 1.16.5 MainMenuScreen does not call Screen.renderBackground().
# It draws the panorama directly, so replace that actual render call with our
# shared PNG-frame renderer. Keep the title/logo/buttons and vanilla overlay.
panorama_call = re.compile(r"this\\.panorama\\.render\\s*\\([^;]*?\\)\\s*;")
body, replaced = panorama_call.subn(
    "PlutanaAnimatedBackground.render(this.minecraft, " + stack + ", this.width, this.height);",
    body,
    count=1,
)
if replaced != 1:
    raise SystemExit("Could not locate MainMenuScreen panorama.render(...) call for PNG-frame background replacement")
if "PLUTANA_TITLE_GLASS" not in body:
    overlay = """
        // PLUTANA_TITLE_GLASS: restrained title-screen branding, preserving vanilla panorama and buttons.
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 12, 12, 174, 58, 0xA91A3045);
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 12, 12, 174, 13, 0xFF65CBE0);
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 13, 14, 173, 15, 0x36FFFFFF);
        this.font.drawStringWithShadow(MATRIX, "PLUTANA", 22, 22, 0xFFF5FAFF);
        this.font.drawStringWithShadow(MATRIX, "CLIENT  /  MINECRAFT 1.16.5", 22, 39, 0xFFC8D8E8);
        """.replace("MATRIX", stack)
    t = t[:render_close] + overlay + t[render_close:]
title.write_text(t, encoding="utf-8")
print("Applied Plutana blue-glass module palette and branded vanilla title-screen entry point.")
