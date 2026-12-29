#!/usr/bin/env python3
"""Use the same animated Background.gif atlas for the Minecraft 1.16.5 title screen."""
from pathlib import Path
import re

root = Path("src/main/java")
menus = list(root.rglob("MainMenuScreen.java"))
if len(menus) != 1:
    raise SystemExit(f"Expected exactly one MainMenuScreen.java, found {len(menus)}")
path = menus[0]
source = path.read_text(encoding="utf-8")
button_import = "import net.minecraft.client.gui.widget.button.Button;"
if button_import not in source:
    package = re.search(r"^package\\s+[^;]+;", source, re.M)
    if not package:
        raise SystemExit("MainMenuScreen has no package declaration")
    source = source[:package.end()] + "\\n\\n" + button_import + source[package.end():]
if "plutanaAnimatedMenuBackground" in source:
    print("Animated Background.gif title-screen background is already installed.")
    raise SystemExit(0)

pattern = r"(?:public|protected)\\s+void\\s+render\\s*\\(\\s*MatrixStack\\s+(\\w+)[^)]*\\)"
match = re.search(pattern, source, re.S)
if not match:
    raise SystemExit("Could not find MainMenuScreen.render(MatrixStack, ...)")
matrices = match.group(1)
start = source.find("{", match.end())
if start < 0:
    raise SystemExit("MainMenuScreen.render has no body")
depth = 0
end = -1
for i in range(start, len(source)):
    if source[i] == "{":
        depth += 1
    elif source[i] == "}":
        depth -= 1
        if depth == 0:
            end = i
            break
if end < 0:
    raise SystemExit("Could not find end of MainMenuScreen.render")

body = source[start + 1:end]
bg = re.search(
    r"(?:this\\s*\\.\\s*)?(?:renderBackground|renderPanorama|renderSkybox)\\s*\\(\\s*" +
    re.escape(matrices) + r"(?:\\s*,[^)]*)?\\)\\s*;",
    body
)
super_render = re.search(r"super\\s*\\.\\s*render\\s*\\(", body)
if bg:
    insert_at = bg.end()
elif super_render:
    insert_at = super_render.start()
else:
    raise SystemExit("Could not locate the vanilla background render call")

insert = f"""
        // plutanaAnimatedMenuBackground: animated frames from the user's Background.gif.
        // Draw before vanilla widgets so the title, buttons and splash remain interactive.
        {{
            net.minecraft.client.Minecraft mc = net.minecraft.client.Minecraft.getInstance();
            net.minecraft.util.ResourceLocation atlas = new net.minecraft.util.ResourceLocation(
                "plutana_client", "textures/gui/loading_background_atlas.png");
            int frame = (int)((System.nanoTime() / 30000000L) % 111L);
            int u = (frame % 6) * 384;
            int v = (frame / 6) * 192;
            mc.getTextureManager().bindTexture(atlas);
            net.minecraft.client.gui.AbstractGui.blit({matrices}, 0, 0, this.width, this.height,
                (float)u, (float)v, 384.0F, 192.0F, 2304, 3648);
        }}
"""
body = body[:insert_at] + insert + body[insert_at:]
source = source[:start + 1] + body + source[end:]
path.write_text(source, encoding="utf-8")
print("Installed animated Background.gif atlas behind the vanilla title-screen buttons.")
