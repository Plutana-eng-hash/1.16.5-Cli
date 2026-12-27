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


def force_boolean_field_true(path, field_names):
    """Force the launcher's online-chat permission field on.

    In 1.16.5 this permission is represented by a final instance field in
    the actual client source; MCP-Reborn does not expose its getter under a
    stable name across mapping sets.
    """
    source = path.read_text(encoding="utf-8")
    declarations = []
    for field_name in field_names:
        declarations.extend((m, field_name) for m in re.finditer(
            r"\b(?:private|protected|public)\s+(?:(?:static|final|volatile)\s+)*boolean\s+" +
            re.escape(field_name) + r"\s*;",
            source
        ))
    if len(declarations) != 1:
        fields = re.findall(
            r"(?m)^\s*(?:private|protected|public)\s+(?:(?:static|final|volatile)\s+)*boolean\s+([A-Za-z_$][\w$]*)\s*(?:=[^;]*)?;",
            source
        )
        raise SystemExit(
            "Expected exactly one online-chat boolean field from " +
            ", ".join(field_names) + "; found " + str(len(declarations)) +
            ". Boolean fields in Minecraft.java: " + ", ".join(fields)
        )
    _, field_name = declarations[0]
    assignments = list(re.finditer(
        r"\b(?:this\s*\.\s*)?" + re.escape(field_name) + r"\s*=\s*([^;]+);",
        source
    ))
    if len(assignments) != 1:
        raise SystemExit(
            "Expected one constructor assignment for Minecraft." + field_name +
            "; found " + str(len(assignments))
        )
    assignment = assignments[0]
    if assignment.group(1).strip() == "true":
        print("Minecraft." + field_name + " is already enabled.")
        return
    source = source[:assignment.start(1)] + "true" + source[assignment.end(1):]
    path.write_text(source, encoding="utf-8")
    print("Enabled Minecraft." + field_name + " (online chat permission).")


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
force_boolean_field_true(minecraft_path, ("enableChat", "onlineChatEnabled", "allowsChat", "field_25034", "field_238176_af_"))

final_source = minecraft_path.read_text(encoding="utf-8")
field_matches = []
for field_name in ("enableChat", "onlineChatEnabled", "allowsChat", "field_25034", "field_238176_af_"):
    field_matches.extend(re.finditer(
        r"\b(?:private|protected|public)\s+(?:(?:static|final|volatile)\s+)*boolean\s+" +
        re.escape(field_name) + r"\s*;",
        final_source
    ))
if len(field_matches) != 1:
    raise SystemExit("Missing/ambiguous online-chat permission field in final Minecraft source")
field_name = re.search(
    r"\bboolean\s+([A-Za-z_$][\w$]*)\s*;",
    field_matches[0].group(0)
).group(1)
if not re.search(
    r"\b(?:this\s*\.\s*)?" + re.escape(field_name) + r"\s*=\s*true\s*;",
    final_source
):
    raise SystemExit("Online-chat permission field is not initialized to true: " + field_name)



print("Multiplayer button, server access, and online chat are enabled in the standalone client.")
