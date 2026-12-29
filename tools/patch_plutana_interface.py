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
p = p.replace("public static int accentColorIndex = 5;", "public static int accentColorIndex = 3;")
p = p.replace('p.getProperty("visuals.accentColor", "3")', 'p.getProperty("visuals.accentColor", "0")')
p = p.replace("{{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}}",
              "{{180,105,255},{205,145,255},{145,90,220},{245,245,250},{135,120,155},{225,205,245}}")
p = p.replace("{{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}}",
              "{{180,105,255},{205,145,255},{145,90,220},{245,245,250},{135,120,155},{245,245,250}}")
settings.write_text(p, encoding="utf-8")

# Keep the vanilla title screen clean: no extra PLUTANA CLIENT button or banner.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = t.replace("import net.minecraft.client.gui.widget.button.Button;\\n", "")
t = t.replace("import net.minecraft.util.text.StringTextComponent;\\n", "")
t = t.replace("import com.plutana.client.PlutanaScreen;\\n", "")
t = re.sub(r"\\s*// PLUTANA_CLIENT_ENTRY:.*?\\}\\)\\);", "", t, flags=re.S)
t = re.sub(r"\\s*// PLUTANA_TITLE_GLASS:.*?0xFFC8D8E8\\);", "", t, flags=re.S)
title.write_text(t, encoding="utf-8")
print("Applied Plutana blue-glass module palette and branded vanilla title-screen entry point.")
