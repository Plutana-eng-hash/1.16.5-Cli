#!/usr/bin/env python3
"""Unlock the 1.16.5 multiplayer UI and runtime gates in the standalone client.

Based on APeng215/EnableMultiplayer: force the multiplayer and online-chat
permission checks to true. Realms remains account-gated.
"""
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")


def method_bounds(source, match, label):
    opening = source.find("{", match.end())
    if opening < 0:
        raise SystemExit("No body for " + label)
    depth = 0
    in_string = in_char = escape = line_comment = block_comment = False
    i = opening
    while i < len(source):
        c = source[i]
        n = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if c == "\n":
                line_comment = False
        elif block_comment:
            if c == "*" and n == "/":
                block_comment = False
                i += 1
        elif in_string or in_char:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif in_string and c == '"':
                in_string = False
            elif in_char and c == "'":
                in_char = False
        elif c == "/" and n == "/":
            line_comment = True
            i += 1
        elif c == "/" and n == "*":
            block_comment = True
            i += 1
        elif c == '"':
            in_string = True
        elif c == "'":
            in_char = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return opening, i
        i += 1
    raise SystemExit("Unclosed body for " + label)


def force_true(path, method_names):
    source = path.read_text(encoding="utf-8")
    matches = []
    for method_name in method_names:
        matches.extend((m, method_name) for m in re.finditer(
            r"\b(?:public|protected|private)\s+boolean\s+" +
            re.escape(method_name) + r"\s*\(\s*\)",
            source
        ))
    if len(matches) != 1:
        raise SystemExit(
            "Expected exactly one mapped method in " + path.name + " from " +
            ", ".join(method_names) + "; found " + str(len(matches))
        )
    match, method_name = matches[0]
    opening, closing = method_bounds(source, match, method_name)
    body = source[opening + 1:closing]
    if re.search(r"\breturn\s+true\s*;", body):
        print(path.name + "." + method_name + "() is already enabled.")
        return
    source = source[:opening + 1] + "\n        return true;\n    " + source[closing:]
    path.write_text(source, encoding="utf-8")
    print("Enabled " + path.name + "." + method_name + "()")


menus = list(ROOT.rglob("MainMenuScreen.java"))
if len(menus) != 1:
    raise SystemExit("Expected exactly one MainMenuScreen.java, found " + str(len(menus)))
menu_path = menus[0]
menu_source = menu_path.read_text(encoding="utf-8")
menu_methods = list(re.finditer(
    r"(?:private|protected|public)\s+void\s+addSingleplayerMultiplayerButtons\s*\([^)]*\)",
    menu_source
))
if len(menu_methods) != 1:
    raise SystemExit("Expected one MainMenuScreen.addSingleplayerMultiplayerButtons() method")
opening, closing = method_bounds(menu_source, menu_methods[0], "multiplayer button method")
body = menu_source[opening:closing + 1]
assignments = list(re.finditer(r"\.active\s*=\s*flag\s*;", body))
if len(assignments) == 2:
    first = assignments[0]
    body = body[:first.start()] + ".active = true;" + body[first.end():]
    menu_source = menu_source[:opening] + body + menu_source[closing + 1:]
    menu_path.write_text(menu_source, encoding="utf-8")
    print("Unlocked the Multiplayer button; Realms remains account-gated.")
elif not re.search(r"\.active\s*=\s*true\s*;", body):
    raise SystemExit(
        "Expected separate Multiplayer and Realms button gates; found " +
        str(len(assignments))
    )
else:
    print("Multiplayer button is already enabled.")

# MCP-Reborn uses Mojang's official names for these Yarn methods:
# MinecraftClient.isMultiplayerEnabled -> Minecraft.allowsMultiplayer
# MinecraftClient.isOnlineChatEnabled -> Minecraft.allowsChat
minecraft_files = [p for p in ROOT.rglob("Minecraft.java") if p.parent.name == "client"]
if len(minecraft_files) != 1:
    raise SystemExit("Expected exactly one net.minecraft.client.Minecraft.java, found " + str(len(minecraft_files)))
minecraft_path = minecraft_files[0]
# MCP-Reborn's 1.16.5 source uses SRG names for these methods, while
# Mojang-mapped variants call them allowsMultiplayer/allowsChat.
force_true(minecraft_path, ("allowsMultiplayer", "isMultiplayerEnabled", "func_238216_r_", "method_29043", "s"))
force_true(minecraft_path, ("allowsChat", "isOnlineChatEnabled", "func_238217_s_", "method_29044", "u"))

final_source = minecraft_path.read_text(encoding="utf-8")
for label, aliases in (
    ("multiplayer", ("allowsMultiplayer", "isMultiplayerEnabled", "func_238216_r_", "method_29043", "s")),
    ("chat", ("allowsChat", "isOnlineChatEnabled", "func_238217_s_", "method_29044", "u")),
):
    matches = [m for alias in aliases for m in re.finditer(
        r"\b(?:public|protected|private)\s+boolean\s+" +
        re.escape(alias) + r"\s*\(\s*\)",
        final_source
    )]
    if len(matches) != 1:
        raise SystemExit("Missing/ambiguous final " + label + " permission method")
    op, cl = method_bounds(final_source, matches[0], label)
    if not re.search(r"\breturn\s+true\s*;", final_source[op:cl]):
        raise SystemExit("Permission method was not unlocked: " + label)


print("Multiplayer button, server access, and online chat are enabled in the standalone client.")
