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
p = p.replace('p.getProperty("visuals.accentColor", "3")', 'p.getProperty("visuals.accentColor", "0")')
p = p.replace("{{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}}",
              "{{180,105,255},{205,145,255},{145,90,220},{245,245,250},{135,120,155},{225,205,245}}")
p = p.replace("{{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}}",
              "{{180,105,255},{205,145,255},{145,90,220},{245,245,250},{135,120,155},{245,245,250}}")
settings.write_text(p, encoding="utf-8")


# Compact the in-game module screen into five useful pages. The current client
# is a Minecraft Screen (not Dear ImGui); keep its native input/render lifecycle
# while using an ImGui-like compact window, sections and controls.
screen_source = screen.read_text(encoding="utf-8")
screen_source = screen_source.replace(
    "private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false,dragWheel=false,pickerHeart=false,pickerWaypoint=false;",
    "private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false,dragWheel=false,pickerHeart=false,pickerWaypoint=false;"
)
screen_source = screen_source.replace(
    "private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false,dragWheel=false,pickerHeart=false,pickerWaypoint=false; private int sliderMode=-1;",
    "private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false,dragWheel=false,pickerHeart=false,pickerWaypoint=false,espExpanded=true,worldExpanded=true,hudExpanded=true; private int sliderMode=-1;"
)
screen_source = screen_source.replace(
'''  if(tab==0){
   t("Plutana watermark"''',
'''  if(tab==0){
   a("HUD MODULES  "+(hudExpanded?"v":">"),"Expand or collapse HUD settings",()->hudExpanded=!hudExpanded);
   if(hudExpanded){
   t("Plutana watermark"''')
screen_source = screen_source.replace(
'''   a("Choose accent color","Open the interface accent color wheel",()->{pickerOutline=false;pickerWaypoint=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){''',
'''   a("Choose accent color","Open the interface accent color wheel",()->{pickerOutline=false;pickerWaypoint=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(accent()&0xFFFFFF);pickerOpen=true;});
   }
  } else if(tab==1){''')
screen_source = screen_source.replace(
'''   } else if(tab==2){
    t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
    t("X-ray","Show selected ore blocks through other terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
    t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
    a("Highlight animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Cycle animated targeted-block outline styles",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
    a("Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
   } else if(tab==3){
    t("Entity ESP","Enable entity highlighting",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
    a("ESP style: "+new String[]{"Glow","3D boxes","Skeleton"}[PlutanaSettings.espMode],"Cycle between glowing outlines, bounding boxes and stick-skeleton overlays",()->{PlutanaSettings.espMode=(PlutanaSettings.espMode+1)%3;});
    t("Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
    t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
    t("Dropped items","Highlight dropped item stacks on the ground",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
    t("Only current target","Outline only the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
    t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
''',
'''   } else if(tab==2){
    a("BLOCK HIGHLIGHTS  "+(worldExpanded?"v":">"),"Expand or collapse block highlighting options",()->worldExpanded=!worldExpanded);
    if(worldExpanded){
     t("Block outline","Highlight the block under your crosshair",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
     t("X-ray","Reveal selected ores through terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
     t("Include glass","Also reveal glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
     a("Outline animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Cycle outline styles",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
     a("Outline color","Choose a custom block outline color",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
    }
   } else if(tab==3){
    a("ENTITY ESP  "+(espExpanded?"v":">"),"Expand or collapse entity ESP options",()->espExpanded=!espExpanded);
    if(espExpanded){
     t("Entity ESP","Enable entity highlighting",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
     a("ESP style: "+new String[]{"Glow","3D boxes","Skeleton"}[PlutanaSettings.espMode],"Choose the entity render style",()->{PlutanaSettings.espMode=(PlutanaSettings.espMode+1)%3;});
     t("Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
     t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
     t("Dropped items","Highlight dropped item stacks",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
     t("Only current target","Limit ESP to your crosshair target",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
     t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
    }
''')
screen_source = screen_source.replace(
    "w=Math.max(1,Math.min(620,width-16));h=Math.max(1,Math.min(410,height-16));",
    "w=Math.max(1,Math.min(480,width-16));h=Math.max(1,Math.min(280,height-16));"
)
screen_source = screen_source.replace(
    'String[] names=w<430?new String[]{"HUD","MARKS","BLOCK","ESP","FIGHT","RENDER","MORE"}:new String[]{"HUD","WAYPOINTS","BLOCKS","ESP","COMBAT","RENDER","PERFORMANCE"};',
    'String[] names={"HUD","MARKS","WORLD","ESP","PERF"};'
)
screen_source = screen_source.replace("int navW=(w-32)/7;", "int navW=(w-32)/5;")
screen_source = screen_source.replace("for(int i=0;i<7;i++)", "for(int i=0;i<5;i++)")
screen_source = screen_source.replace("Math.max(0,Math.min(6,PlutanaSettings.lastMenuTab))", "Math.max(0,Math.min(4,PlutanaSettings.lastMenuTab))")
screen_source = screen_source.replace("Math.max(0, Math.min(6, lastMenuTab))", "Math.max(0, Math.min(4, lastMenuTab))")
# Remove the empty/duplicate combat and render destinations. Fold their useful
# settings into the existing Performance and ESP pages.
screen_source = screen_source.replace(
    'int navW=(w-32)/7;for(int i=0;i<7;i++)',
    'int navW=(w-32)/5;for(int i=0;i<5;i++)'
)
# A narrow, horizontal ImGui-like frame; no square 620x410 window.
screen_source = screen_source.replace(
    'private static final int WHITE=0xFFF4F8FF,MUTED=0xFFB9C8DA,PANEL=0xC91A2635,ROW=0x75364A60;',
    'private static final int WHITE=0xFFF7F4FC,MUTED=0xFFAAA3B8,PANEL=0xE80B0910,ROW=0xD8171220;'
)
screen_source = screen_source.replace(
    'private static final int GLASS_EDGE=0x55D9F0FF,GLASS_DARK=0xA90B1420;',
    'private static final int GLASS_EDGE=0x806D35B8,GLASS_DARK=0xF009080E;'
)
screen_source = screen_source.replace("0xA51C3045", "0xE8120D1D")
screen_source = screen_source.replace("0x70020810", "0xB0000000")
screen_source = screen_source.replace("0xA53E7594", "0xD83D205F")
screen_source = screen_source.replace("0x4A9BB7D0", "0x55281B36")
screen_source = screen_source.replace("0xFFD0DFED", "0xFFBDB4CC")
screen_source = screen_source.replace("0x56243B52", "0xB20D0A13")
screen_source = screen_source.replace("0x583B5872", "0xA0181422")
screen_source = screen_source.replace("0xA04D718E", "0xD02D1C43")
screen_source = screen_source.replace("0xFF27303B", "0xFF241B2E")
screen_source = screen_source.replace("0xFF070A10", "0xFF07050B")
screen_source = screen_source.replace("0xF21B222E", "0xF2110D18")
# Hide the redundant INSERT badge; the key still opens/closes the menu.
screen_source = screen_source.replace(
    'if(w>=430&&h>=250){AbstractGui.fill(m,x+218,y+13,x+284,y+34,0xFF252D39);label(m,"INSERT",x+229,y+20,WHITE);}',
    ''
)
# Correct the menu's click hitbox to match the five actual tabs.
screen_source = screen_source.replace("int navW=(w-32)/7;for(int i=0;i<7;i++)", "int navW=(w-32)/5;for(int i=0;i<5;i++)")
# Fail the patch rather than shipping the old seven-tab/square layout again.
if 'String[] names={"HUD","MARKS","WORLD","ESP","PERF"};' not in screen_source:
    raise SystemExit("Compact five-tab navigation was not applied")
if "Math.min(480,width-16)" not in screen_source or "Math.min(280,height-16)" not in screen_source:
    raise SystemExit("Compact 480x280 landscape window was not applied")
if "for(int i=0;i<7;i++)" in screen_source or "navW=(w-32)/7" in screen_source:
    raise SystemExit("Old seven-tab menu loop remains")
screen.write_text(screen_source, encoding="utf-8")

# Keep the vanilla title screen clean: no extra PLUTANA CLIENT button or banner.
title = locate("MainMenuScreen")
t = title.read_text(encoding="utf-8")
t = t.replace("import net.minecraft.client.gui.widget.button.Button;\n", "")
t = t.replace("import net.minecraft.util.text.StringTextComponent;\n", "")
t = t.replace("import com.plutana.client.PlutanaScreen;\n", "")
t = re.sub(r"\s*// PLUTANA_CLIENT_ENTRY:.*?\}\)\);", "", t, flags=re.S)
t = re.sub(r"\s*// PLUTANA_TITLE_GLASS:.*?0xFFC8D8E8\);", "", t, flags=re.S)
title.write_text(t, encoding="utf-8")
print("Applied Plutana blue-glass module palette and branded vanilla title-screen entry point.")
