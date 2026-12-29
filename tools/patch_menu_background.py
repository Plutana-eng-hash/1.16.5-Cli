#!/usr/bin/env python3
"""Replace the vanilla 1.16.5 main-menu panorama with the built-in dirt block texture."""
from pathlib import Path
import re

root = Path("src/main/java")
menus = list(root.rglob("MainMenuScreen.java"))
if len(menus) != 1:
    raise SystemExit(f"Expected exactly one MainMenuScreen.java, found {len(menus)}")
path = menus[0]
source = path.read_text(encoding="utf-8")
# MCP's generated 1.16.5 MainMenuScreen declares buttonResetDemo using Button.
# Some patch paths rewrite the import block, so enforce this dependency here.
button_import = "import net.minecraft.client.gui.widget.button.Button;"
if button_import not in source:
    package = re.search(r"^package\s+[^;]+;", source, re.M)
    if not package:
        raise SystemExit("MainMenuScreen has no package declaration; cannot restore Button import")
    source = source[:package.end()] + "\n\n" + button_import + source[package.end():]
if "plutanaDirtMenuBackground" in source:
    print("Dirt main-menu background is already installed.")
    raise SystemExit(0)

# Find the real menu render method and draw the dirt texture immediately after
# vanilla has drawn its panorama, before Minecraft paints the title and buttons.
pattern = r"(?:public|protected)\s+void\s+render\s*\(\s*MatrixStack\s+(\w+)[^)]*\)"
match = re.search(pattern, source, re.S)
if not match:
    raise SystemExit("Could not find MainMenuScreen.render(MatrixStack, ...)")
name = match.group(1)
start = source.find("{", match.end())
if start < 0:
    raise SystemExit("MainMenuScreen.render has no body")
depth = 0
end = -1
for i in range(start, len(source)):
    if source[i] == "{": depth += 1
    elif source[i] == "}":
        depth -= 1
        if depth == 0:
            end = i
            break
if end < 0:
    raise SystemExit("Could not find end of MainMenuScreen.render")
body = source[start + 1:end]
# Prefer to replace the panorama immediately after its background call. MCP mappings
# differ slightly between 1.16.5 snapshots, so accept common background/panorama names.
bg = re.search(
    r"(?:this\s*\.\s*)?(?:renderBackground|renderPanorama|renderSkybox)\s*\(\s*" +
    re.escape(name) + r"(?:\s*,[^)]*)?\)\s*;",
    body
)
insert = """
        // plutanaDirtMenuBackground: replace the panorama, but keep menu text and buttons.
        net.minecraft.client.Minecraft.getInstance().getTextureManager().bindTexture(
            new net.minecraft.util.ResourceLocation("minecraft", "textures/block/dirt.png"));
        net.minecraft.client.gui.AbstractGui.blit(""" + name + """, 0, 0, this.width, this.height,
            0.0F, 0.0F, 16, 16, 16, 16);
"""
if bg:
    insert_at = bg.end()
else:
    # This snapshot delegates background drawing to the superclass. Draw dirt
    # immediately before super.render so menu widgets remain in front.
    super_render = re.search(r"super\s*\.\s*render\s*\(", body)
    if not super_render:
        raise SystemExit("Could not locate panorama/background or super.render insertion point in MainMenuScreen.render")
    insert_at = super_render.start()
body = body[:insert_at] + insert + body[insert_at:]
source = source[:start + 1] + body + source[end:]
path.write_text(source, encoding="utf-8")
print("Replaced the main-menu panorama with Minecraft's dirt block texture.")
