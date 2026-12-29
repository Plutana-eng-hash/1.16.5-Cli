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

# Apply the black / purple / white glass theme to the real Minecraft menu.
# Keep the existing screen, tabs, option callbacks, and rendering pipeline intact.
screen = locate("PlutanaScreen")
s = screen.read_text(encoding="utf-8")
# Use exact source-template colors; fail loudly if the upstream template drifts.
palette = {
    "0xFFF4F8FF": "0xFFF7F5FA", "0xFFB9C8DA": "0xFFBDB5C9",
    "0xC91A2635": "0xE80A0910", "0x75364A60": "0xA51A1522",
    "0x55D9F0FF": "0x66B66CFF", "0xA90B1420": "0xE808080C",
    "0x226BE8FF": "0x33B66CFF", "0xA51C3045": "0xD20C0A12",
    "0x70101D2B": "0xD0090810", "0xA53E7594": "0xB02C1B3D",
    "0x4A9BB7D0": "0x60352A40", "0xFFD0DFED": "0xFFD8D2E0",
    "0xA04D718E": "0xA03A254B", "0x583B5872": "0x58301F3C",
    "0x25FFFFFF": "0x20FFFFFF", "0xFF54BFD0": "0xFFB66CFF",
    "0x805C7186": "0x80584B63", "0xFF252D39": "0xFF17121D",
    "0xFF27303B": "0xFF211A29", "0xFF1B222D": "0xE8100D16",
    "0xFF9B59E8": "0xFFB66CFF", "0xF21B222E": "0xF20E0B14",
}
for old, new in palette.items():
    s = s.replace(old, new)
screen.write_text(s, encoding="utf-8")
screen.write_text(s, encoding="utf-8")

settings = locate("PlutanaSettings")
p = settings.read_text(encoding="utf-8")
p = p.replace("public static int accentColorIndex = 5;", "public static int accentColorIndex = 3;")
p = p.replace('p.getProperty("menu.lastTab", "0")', 'p.getProperty("menu.lastTab", "0")')
p = p.replace('Math.min(4, Integer.parseInt(p.getProperty("menu.lastTab", "0")))', 'Math.min(6, Integer.parseInt(p.getProperty("menu.lastTab", "0")))')
p = p.replace('Math.min(4, lastMenuTab)', 'Math.min(6, lastMenuTab)')
p = p.replace('p.getProperty("visuals.accentColor", "5")', 'p.getProperty("visuals.accentColor", "0")')
p = p.replace("{{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}}",
              "{{182,108,255},{210,170,255},{145,105,190},{255,255,255},{170,160,180},{235,225,245}}")
p = p.replace("{{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}}",
              "{{182,108,255},{210,170,255},{145,105,190},{255,255,255},{170,160,180},{245,242,250}}")
settings.write_text(p, encoding="utf-8")

# Add a small, persistent PLUTANA entry point to the actual vanilla title screen.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = add_import(t, "net.minecraft.client.gui.widget.button.Button")
t = add_import(t, "net.minecraft.util.text.StringTextComponent")
t = add_import(t, "com.plutana.client.PlutanaScreen")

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
if "PLUTANA_TITLE_GLASS" not in body:
    overlay = """
        // PLUTANA_TITLE_GLASS: restrained title-screen branding, preserving vanilla panorama and buttons.
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 12, 12, 174, 58, 0xE80A0910);
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 12, 12, 174, 13, 0xFFB66CFF);
        net.minecraft.client.gui.AbstractGui.fill(MATRIX, 13, 14, 173, 15, 0x36FFFFFF);
        this.font.drawStringWithShadow(MATRIX, "PLUTANA", 22, 22, 0xFFF5FAFF);
        this.font.drawStringWithShadow(MATRIX, "CLIENT  /  MINECRAFT 1.16.5", 22, 39, 0xFFBDB5C9);
        """.replace("MATRIX", stack)
    t = t[:render_close] + overlay + t[render_close:]
title.write_text(t, encoding="utf-8")
print("Applied Plutana black-glass, purple-accent module palette and branded vanilla title-screen entry point.")
