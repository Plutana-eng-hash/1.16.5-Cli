#!/usr/bin/env python3
"""Enable the Multiplayer button while leaving Realms/account gating unchanged."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
matches = list(root.rglob("MainMenuScreen.java"))
if len(matches) != 1:
    raise SystemExit("Expected exactly one MainMenuScreen.java, found " + str(len(matches)))
path = matches[0]
source = path.read_text(encoding="utf-8")
methods = list(re.finditer(
    r"(?:private|protected|public)\s+void\s+addSingleplayerMultiplayerButtons\s*\([^)]*\)",
    source
))
if len(methods) != 1:
    raise SystemExit("Expected one MainMenuScreen.addSingleplayerMultiplayerButtons() method, found " + str(len(methods)))
match = methods[0]
opening = source.find("{", match.end())
if opening < 0:
    raise SystemExit("Multiplayer button method has no body")
depth = 0
in_string = in_char = escape = line_comment = block_comment = False
i = opening
while i < len(source):
    c = source[i]
    n = source[i + 1] if i + 1 < len(source) else ""
    if line_comment:
        if c == "\n": line_comment = False
    elif block_comment:
        if c == "*" and n == "/":
            block_comment = False
            i += 1
    elif in_string or in_char:
        if escape: escape = False
        elif c == "\\": escape = True
        elif in_string and c == '"': in_string = False
        elif in_char and c == "'": in_char = False
    elif c == "/" and n == "/":
        line_comment = True
        i += 1
    elif c == "/" and n == "*":
        block_comment = True
        i += 1
    elif c == '"': in_string = True
    elif c == "'": in_char = True
    elif c == "{": depth += 1
    elif c == "}":
        depth -= 1
        if depth == 0:
            closing = i
            break
    i += 1
else:
    raise SystemExit("Unclosed multiplayer button method")
body = source[opening:closing + 1]
assignments = list(re.finditer(r"\.active\s*=\s*flag\s*;", body))
if len(assignments) != 2:
    if re.search(r"\.active\s*=\s*true\s*;", body):
        print("Multiplayer button is already explicitly enabled.")
    else:
        raise SystemExit("Expected separate Multiplayer and Realms button gates; found " + str(len(assignments)))
else:
    first = assignments[0]
    body = body[:first.start()] + ".active = true;" + body[first.end():]
    source = source[:opening] + body + source[closing + 1:]
    path.write_text(source, encoding="utf-8")
    print("Enabled the Multiplayer button only; Realms remains account-gated.")
