#!/usr/bin/env python3
"""Final camera, through-wall ESP renderer, and compact menu fixes."""
from pathlib import Path
import re, sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
pkg = root / "com" / "plutana" / "client"

def unique(name):
    found = list(root.rglob(name + ".java"))
    if len(found) != 1:
        raise SystemExit("Expected exactly one " + name + ".java; found " + str(len(found)))
    return found[0]

# Vanilla getLines() restores its normal depth test when its buffer is flushed.
# This dedicated line type always passes depth and never writes to the depth buffer.
hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")
for imp in ("net.minecraft.client.renderer.RenderState",
            "net.minecraft.client.renderer.vertex.DefaultVertexFormats",
            "java.util.OptionalDouble"):
    if "import " + imp + ";" not in hooks:
        m = re.search(r"^package\s+[^;]+;", hooks, re.M)
        if not m:
            raise SystemExit("Missing PlutanaHooks package declaration")
        hooks = hooks[:m.end()] + "\n\nimport " + imp + ";" + hooks[m.end():]

type_marker = "PLUTANA_ESP_LINES ="
if type_marker not in hooks:
    anchor = "public final class PlutanaHooks {"
    if hooks.count(anchor) != 1:
        raise SystemExit("Could not locate PlutanaHooks class declaration")
    custom_type = """
 private static final net.minecraft.client.renderer.RenderType PLUTANA_ESP_LINES =
  net.minecraft.client.renderer.RenderType.makeType(
   "plutana_esp_lines", DefaultVertexFormats.POSITION_COLOR, 1, 256,
   net.minecraft.client.renderer.RenderType.State.getBuilder()
    .line(new RenderState.LineState(OptionalDouble.of(1.25D)))
    .depthTest(new RenderState.DepthTestState("always", 519))
    .writeMask(new RenderState.WriteMaskState(true, false))
    .build(false));
"""
    hooks = hooks.replace(anchor, anchor + custom_type, 1)

hooks = hooks.replace(
    "net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();",
    "net.minecraft.client.renderer.RenderType lines=PLUTANA_ESP_LINES;")
hooks = hooks.replace(
    "net.minecraft.client.renderer.RenderType lines=RenderType.getLines();",
    "net.minecraft.client.renderer.RenderType lines=PLUTANA_ESP_LINES;")
if "PLUTANA_ESP_LINES" not in hooks or "getBuffer(lines)" not in hooks:
    raise SystemExit("Could not wire the always-visible ESP line layer")
hooks_path.write_text(hooks, encoding="utf-8")

# Fail the build if the real third-person camera distance method is not hooked.
camera_path = unique("ActiveRenderInfo")
camera = camera_path.read_text(encoding="utf-8")
if "import com.plutana.client.PlutanaSettings;" not in camera:
    m = re.search(r"^package\s+[^;]+;", camera, re.M)
    if not m:
        raise SystemExit("Missing ActiveRenderInfo package declaration")
    camera = camera[:m.end()] + "\n\nimport com.plutana.client.PlutanaSettings;" + camera[m.end():]
method = re.search(r"(?:(?:private|protected|public)\s+)?double\s+(?:calcCameraDistance|getMaxZoom|func_216779_a|method_19318|clipToSpace|a)\s*\(([^)]*)\)", camera, re.S)
if not method:
    candidates = re.findall(r"[^\n]*\b(?:double|float)\s+[A-Za-z_$][\w$]*\s*\([^)]*\)", camera)
    raise SystemExit("CameraNoClip: camera-distance method (calcCameraDistance/getMaxZoom) not found; numeric candidates: " + " | ".join(candidates[:30]))
arg = re.search(r"double\s+([A-Za-z_$][\w$]*)", method.group(1))
if not arg:
    raise SystemExit("CameraNoClip: camera-distance input parameter was not found")
opening = camera.find("{", method.end())
depth, closing = 0, -1
for i in range(opening, len(camera)):
    if camera[i] == "{":
        depth += 1
    elif camera[i] == "}":
        depth -= 1
        if depth == 0:
            closing = i
            break
if opening < 0 or closing < 0:
    raise SystemExit("CameraNoClip: could not isolate getMaxZoom body")
body = camera[opening + 1:closing]
guard = "if (PlutanaSettings.renderCameraNoClip) return " + arg.group(1) + ";"
if "PlutanaSettings.renderCameraNoClip" not in body:
    camera = camera[:opening + 1] + "\n        " + guard + "\n" + camera[opening + 1:]
elif guard not in body:
    raise SystemExit("CameraNoClip: existing hook does not return the requested camera distance")
camera_path.write_text(camera, encoding="utf-8")

# Smaller seven-tab layout, compact setting rows, and clear section dividers.
screen_path = pkg / "PlutanaScreen.java"
screen = screen_path.read_text(encoding="utf-8")
# Render options were merged into ESP; Performance becomes the sixth tab after its UI is generated.
if '  } else if(tab==6){' in screen:
    screen = screen.replace('  } else if(tab==6){','  } else if(tab==5){',1)
# The former Render page has already been folded into ESP. Keep the
# Performance subtitle aligned with its new final tab index.
screen = screen.replace(
    'String[] subtitles={"Interface and overlays","Saved world markers","Block visuals and X-ray","Entity highlighting","Combat assistance","Visual effects","Client performance"};',
    'String[] subtitles={"Interface and overlays","Saved world markers","Block visuals and X-ray","Entity highlighting","Combat assistance","Client performance"};'
)
for old, new in (
    ("Math.min(760,width-16)", "Math.min(680,width-16)"),
    ("Math.min(500,height-16)", "Math.min(430,height-16)"),
    ("railW=126", "railW=104"),
    ("rail+126", "rail+104"),
    ("bx+108", "bx+86"), ("bx+107", "bx+85"),
    ("bx+31", "bx+26"), ("bx+10", "bx+8"),
    ("7*39", "7*34"), ("i*39", "i*34"), ("/39", "/34"),
    ("rows.size()*49", "rows.stream().mapToInt(r -> r.type==4?28:42).sum()"),
    ("scroll-(int)Math.signum(d)*49", "scroll-(int)Math.signum(d)*42"),
    ("ry+=49;", "ry+=r.type==4?28:42;"),
    ("ry+43>=top", "ry+(r.type==4?28:36)>=top"),
    ("ry+42,hot?", "ry+36,hot?"), ("ry+42,r.type", "ry+36,r.type"),
    ("ry+42,0x", "ry+36,0x"), ("ry+7,WHITE", "ry+5,WHITE"),
    ("ry+23,MUTED", "ry+18,MUTED"), ("listW-150", "listW-120"),
    ("my<=r.y+42", "my<=r.y+(r.type==4?28:36)"),
):
    screen = screen.replace(old, new)

helper = "private void section(String n,String d){Row q=new Row(n,d,false,false,()->{});q.type=4;rows.add(q);}\n "
if helper not in screen:
    anchor = "private void t(String n,String d,boolean v,Runnable r)"
    if screen.count(anchor) != 1:
        raise SystemExit("Could not add section helper to PlutanaScreen")
    screen = screen.replace(anchor, helper + anchor, 1)

old_loop = "for(Row r:visibleRows()){r.y=ry;if(ry+(r.type==4?28:36)>=top&&ry<=bottom){"
new_loop = ("for(Row r:visibleRows()){r.y=ry;"
            "if(r.type==4){if(ry+24>=top&&ry<=bottom){"
            "label(m,r.n,contentL+10,ry+3,ac);"
            "label(m,fit(r.d,listW-24),contentL+10,ry+15,MUTED);"
            "AbstractGui.fill(m,contentL+8,ry+25,contentR-12,ry+26,0x335C7C98);"
            "}}else if(ry+36>=top&&ry<=bottom){")
if old_loop not in screen:
    raise SystemExit("Could not locate PlutanaScreen row render loop for compact grouping")
screen = screen.replace(old_loop, new_loop, 1)
screen = screen.replace(
    "for(Row r:visibleRows())if(my>=r.y&&my<=r.y+(r.type==4?28:36)){",
    "for(Row r:visibleRows())if(r.type!=4&&my>=r.y&&my<=r.y+36){")
if "for(Row r:visibleRows())if(r.type!=4&&my>=r.y" not in screen:
    raise SystemExit("Could not make section headers non-interactive")

# Group the ESP and Render options while keeping all original controls/actions.
groups = [
 ('   t("Players","Highlight nearby player entities"',
  '   section("Entities","Player and mob outlines");\n   t("Players","Highlight nearby player entities"'),
 ('   t("Chests","Master toggle for storage ESP"',
  '   section("Storage","Chests and container types");\n   t("Chests","Master toggle for storage ESP"'),
 ('   t("Chest Tracers","Draw a line from your view to detected storage"',
  '   section("Tracers","Choose which targets receive a line");\n   t("Chest Tracers","Draw a line from your view to detected storage"'),
 ('   t("Chest ESP","Highlight storage blocks and containers"',
  '   section("Block highlights","Scan and outline selected blocks");\n   t("Chest ESP","Highlight storage blocks and containers"'),
 ('   t("No Fog","Disable world and distance fog"',
  '   section("World visuals","Lighting and screen effects");\n   t("No Fog","Disable world and distance fog"'),
 ('    t("AntiBlind","Hide blindness and darkness visual effects"',
  '    section("Camera and view","Camera behavior and visual effects");\n    t("AntiBlind","Hide blindness and darkness visual effects"'),
]
for old, new in groups:
    if old in screen:
        screen = screen.replace(old, new, 1)


# Fix content scrollbar hit testing and thumb math. The row hitbox stops
# before the scrollbar, and clicking the track pages the thumb to that point.
screen = screen.replace(
    "if(mx>=contentL&&mx<=contentR&&my>=top&&my<=bottom){for(Row r:visibleRows())",
    "if(mx>=contentL&&mx<=contentR-8&&my>=top&&my<=bottom){for(Row r:visibleRows())"
)
screen = screen.replace(
    "thumb=max==0?track:Math.max(18,track*track/(track+max))",
    "thumb=max==0?track:Math.max(22,track*track/(track+max))"
)
screen = screen.replace(
    "dragging=true;scrollOffset=(int)my-ty;return true;",
    "dragging=true;scrollOffset=(my>=ty&&my<=ty+thumb)?(int)my-ty:thumb/2;if(my<ty||my>ty+thumb){int travel=Math.max(1,track-thumb);int pos=Math.max(0,Math.min(travel,(int)my-top-thumb/2));scroll=max*pos/travel;tabScroll[tab]=scroll;}return true;"
)
screen_path.write_text(screen, encoding="utf-8")
print("Applied always-visible ESP lines, validated CameraNoClip, and compact grouped tabs.")
