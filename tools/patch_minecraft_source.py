#!/usr/bin/env python3
"""Apply Plutana's client customizations to generated Minecraft 1.16.5 sources."""
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")

def locate(name):
    found = list(ROOT.rglob(name + ".java"))
    if len(found) != 1:
        raise SystemExit("Expected exactly one " + name + ".java, found " + str(len(found)))
    return found[0]

def method_span(source, pattern, label):
    match = re.search(pattern, source, re.S)
    if not match:
        raise SystemExit("Could not locate " + label)
    opening = source.find("{", match.end())
    if opening < 0:
        raise SystemExit("No body for " + label)
    depth = 0
    in_string = in_char = line_comment = block_comment = escape = False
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
            if depth == 0: return match.start(), opening, i
        i += 1
    raise SystemExit("Unclosed body for " + label)

def add_import(source, statement):
    if statement in source: return source
    package = re.search(r"^package\s+[^;]+;", source, re.M)
    if not package: raise SystemExit("Could not find package declaration")
    return source[:package.end()] + "\n\nimport " + statement + ";" + source[package.end():]

def split_args(text):
    parts, start, depth = [], 0, 0
    for i, c in enumerate(text):
        if c in "([{<": depth += 1
        elif c in ")]}>": depth -= 1
        elif c == "," and depth == 0:
            parts.append(text[start:i].strip()); start = i + 1
    parts.append(text[start:].strip())
    return parts

def replace_outline_call(body):
    for name in ("drawShape", "renderShape", "renderVoxelShape", "func_228445_a_", "func_228431_a_"):
        pos = body.find(name + "(")
        if pos < 0: continue
        opening, depth, end = body.find("(", pos), 0, -1
        for i in range(opening, len(body)):
            if body[i] == "(": depth += 1
            elif body[i] == ")":
                depth -= 1
                if depth == 0: end = i; break
        if end < 0: continue
        args = split_args(body[opening + 1:end])
        if len(args) < 10: continue
        args[-4:] = ["PlutanaSettings.outlineRed()", "PlutanaSettings.outlineGreen()", "PlutanaSettings.outlineBlue()", "PlutanaSettings.outlineAlpha()"]
        return body[:pos] + name + "(" + ", ".join(args) + ")" + body[end + 1:]
    raise SystemExit("Could not find the block-outline shape call to recolor")

pause = locate("IngameMenuScreen")
s = pause.read_text(encoding="utf-8")
s = add_import(s, "net.minecraft.client.gui.widget.button.Button")
s = add_import(s, "net.minecraft.util.text.StringTextComponent")
s = add_import(s, "com.plutana.client.PlutanaScreen")
pause.write_text(s, encoding="utf-8")

pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)
# The build workflow copies the repository's existing PNG resource into the MCP
# source tree before this patch runs. Never convert or regenerate the background here.
forest_target = ROOT.parent / "resources" / "assets" / "plutana_client" / "textures" / "gui" / "loading_forest.png"
if not forest_target.is_file():
    raise SystemExit("Missing checked-in loading background PNG: " + str(forest_target))
icon_target = ROOT.parent / "resources" / "assets" / "plutana_client" / "textures" / "gui" / "dragon_egg.png"
if not icon_target.is_file():
    raise SystemExit("Missing checked-in Dragon Egg icon PNG: " + str(icon_target))
(pkg / "PlutanaSettings.java").write_text(r'''package com.plutana.client;
import java.io.*;
import java.nio.file.*;
import java.util.Properties;

public final class PlutanaSettings {
    public static boolean blockOutlineEnabled = true;
    public static int outlineColorIndex = 0;
    public static boolean showCoordinates = false;
    public static boolean showFps = false;
    public static boolean showMemory = false;
    public static boolean crosshairDot = false;
    public static boolean hudBackground = false;
    public static int accentColorIndex = 5;
    public static int customAccentColor = 0;
    public static boolean entityEsp = false, espPlayers = false, espMobs = false, espItems = false;
    public static boolean xrayEnabled = false, xrayGlass = false;
     public static int worldVisualRange = 96;
    public static int espMode = 1; // Default to the implemented 3D-box ESP mode
    public static boolean watermark = false, keystrokes = false, cpsCounter = false;
    public static boolean sessionTimer = false, armorDisplay = false, targetInfo = false;
    public static boolean waypointHud = false, waypointSet = false, lowUpdateRate = false;
    public static boolean nightLighting = false;
    public static boolean compassHud = false, targetBlockInfo = false;
    public static int waypointX = 0, waypointY = 0, waypointZ = 0;
    public static final java.util.List<Waypoint> waypoints = new java.util.ArrayList<Waypoint>();
    public static int selectedWaypoint = 0;
    public static boolean waypointBeacons = true;
    public static final class Waypoint { public String name; public int x,y,z,color; public boolean visible=true; public Waypoint(String n,int x,int y,int z,int c){name=n;this.x=x;this.y=y;this.z=z;color=c;} }
    public static Waypoint selected(){return waypoints.isEmpty()?null:waypoints.get(Math.floorMod(selectedWaypoint,waypoints.size()));}
    public static void addWaypoint(String n,int x,int y,int z){int[] c=outline();waypoints.add(new Waypoint(n,x,y,z,(c[0]<<16)|(c[1]<<8)|c[2]));selectedWaypoint=waypoints.size()-1;syncLegacy();save();}
    public static void syncLegacy(){Waypoint w=selected();waypointSet=w!=null;if(w!=null){waypointX=w.x;waypointY=w.y;waypointZ=w.z;}}
    private static boolean loaded = false;
    private static final int[][] OUTLINE = {{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}};
    private static final int[][] ACCENT = {{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}};
    public static boolean rainbowAccent = false, rainbowOutline = false, rainbowWaypoint = false, rainbowHeart = false, espOnlyTarget = false;
    public static int rainbowSpeed = 20;
    public static int lastMenuTab = 0;
    public static final java.util.Map<String,int[]> HUD_POSITIONS = new java.util.HashMap<String,int[]>();
    private static final String[] HUD_KEYS = {"watermark","status","keystrokes","cps","session","armor","target","waypoints","compass","block"};
    public static int hudX(String key,int fallback){int[] p=HUD_POSITIONS.get(key);return p==null?fallback:p[0];}
    public static int hudY(String key,int fallback){int[] p=HUD_POSITIONS.get(key);return p==null?fallback:p[1];}
    public static void setHudPosition(String key,int x,int y){HUD_POSITIONS.put(key,new int[]{Math.max(0,x),Math.max(0,y)});}
    public static int customOutlineColor = 0;
    public static int outlineAnimation = 0; // 0 static, 1 pulse, 2 rainbow
    public static int heartColor = 0xFFFF5555;
    public static boolean isXrayBlock(net.minecraft.block.BlockState state) {
        if (state == null) return false;
        net.minecraft.util.ResourceLocation key = net.minecraft.util.registry.Registry.BLOCK.getKey(state.getBlock());
        if (key == null) return false;
        String id = key.getPath();
        if (xrayGlass && (id.equals("glass") || id.endsWith("_stained_glass") || id.endsWith("_glass_pane"))) return true;
        return id.endsWith("_ore") || id.equals("ancient_debris");
    }
    private PlutanaSettings() {}
    public static void load() {
        if (loaded) return;
        loaded = true;
        Properties p = new Properties();
        Path path = Paths.get("config", "plutana-client.properties");
        if (!Files.isRegularFile(path)) return;
        try (InputStream in = Files.newInputStream(path)) {
            p.load(in);
            blockOutlineEnabled = Boolean.parseBoolean(p.getProperty("world.blockOutline", "true"));
            outlineColorIndex = Integer.parseInt(p.getProperty("world.outlineColor", "0"));
            showCoordinates = Boolean.parseBoolean(p.getProperty("world.coordinates", "false"));
            showFps = Boolean.parseBoolean(p.getProperty("visuals.fps", "false"));
            showMemory = Boolean.parseBoolean(p.getProperty("visuals.memory", "false"));
            crosshairDot = Boolean.parseBoolean(p.getProperty("visuals.crosshairDot", "false"));
            hudBackground = Boolean.parseBoolean(p.getProperty("visuals.hudBackground", "false"));
            accentColorIndex = Integer.parseInt(p.getProperty("visuals.accentColor", "5"));
            rainbowAccent = Boolean.parseBoolean(p.getProperty("visuals.rainbowAccent", "false"));
            rainbowOutline = Boolean.parseBoolean(p.getProperty("visuals.rainbowOutline", "false"));
            rainbowWaypoint = Boolean.parseBoolean(p.getProperty("visuals.rainbowWaypoint", "false"));
            rainbowHeart = Boolean.parseBoolean(p.getProperty("visuals.rainbowHeart", "false"));
            rainbowSpeed = Math.max(1, Math.min(100, Integer.parseInt(p.getProperty("visuals.rainbowSpeed", "20"))));
            lastMenuTab = Math.max(0, Math.min(4, Integer.parseInt(p.getProperty("menu.lastTab", "0"))));
            customOutlineColor = Integer.parseInt(p.getProperty("world.customOutlineColor", "0"));
            outlineAnimation = Math.max(0, Math.min(2, Integer.parseInt(p.getProperty("world.outlineAnimation", "0"))));
            heartColor = (int)Long.parseLong(p.getProperty("hud.heartColor", "4294923605"));
            espOnlyTarget = Boolean.parseBoolean(p.getProperty("entity.onlyTarget", "false"));
            customAccentColor = Integer.parseInt(p.getProperty("visuals.customAccent", "0"));
            entityEsp = Boolean.parseBoolean(p.getProperty("entity.esp", "false"));
            espMode = Math.max(0, Math.min(2, Integer.parseInt(p.getProperty("entity.mode", "0"))));
            espPlayers = Boolean.parseBoolean(p.getProperty("entity.players", "false"));
            espMobs = Boolean.parseBoolean(p.getProperty("entity.mobs", "false"));
            espItems = Boolean.parseBoolean(p.getProperty("entity.items", "false"));
            xrayEnabled = Boolean.parseBoolean(p.getProperty("world.xray", "false"));
            xrayGlass = Boolean.parseBoolean(p.getProperty("world.xrayGlass", "false"));
             worldVisualRange = Math.max(16, Math.min(128, Integer.parseInt(p.getProperty("world.visualRange", "96"))));
            watermark = Boolean.parseBoolean(p.getProperty("hud.watermark", "false"));
            keystrokes = Boolean.parseBoolean(p.getProperty("hud.keystrokes", "false"));
            cpsCounter = Boolean.parseBoolean(p.getProperty("hud.cps", "false"));
            sessionTimer = Boolean.parseBoolean(p.getProperty("hud.sessionTimer", "false"));
            armorDisplay = Boolean.parseBoolean(p.getProperty("hud.armor", "false"));
            targetInfo = Boolean.parseBoolean(p.getProperty("hud.targetInfo", "false"));
            waypointHud = Boolean.parseBoolean(p.getProperty("world.waypointHud", "false"));
            waypointSet = Boolean.parseBoolean(p.getProperty("world.waypointSet", "false"));
            waypointX = Integer.parseInt(p.getProperty("world.waypointX", "0"));
            waypointY = Integer.parseInt(p.getProperty("world.waypointY", "0"));
            waypointZ = Integer.parseInt(p.getProperty("world.waypointZ", "0"));
            waypointBeacons=Boolean.parseBoolean(p.getProperty("world.waypointBeacons","true"));
            int waypointCount=Math.min(32,Integer.parseInt(p.getProperty("waypoint.count","0")));
            for(int i=0;i<waypointCount;i++){String k="waypoint."+i+".";Waypoint wp=new Waypoint(p.getProperty(k+"name","Waypoint "+(i+1)),Integer.parseInt(p.getProperty(k+"x","0")),Integer.parseInt(p.getProperty(k+"y","0")),Integer.parseInt(p.getProperty(k+"z","0")),Integer.parseInt(p.getProperty(k+"color","16777215")));wp.visible=Boolean.parseBoolean(p.getProperty(k+"visible","true"));waypoints.add(wp);}
            if(waypoints.isEmpty()&&Boolean.parseBoolean(p.getProperty("world.waypointSet","false"))){waypoints.add(new Waypoint("Waypoint 1",waypointX,waypointY,waypointZ,0xFFFFFF));}
            selectedWaypoint=Math.max(0,Integer.parseInt(p.getProperty("waypoint.selected","0")));syncLegacy();
            lowUpdateRate = Boolean.parseBoolean(p.getProperty("performance.lowUpdateRate", "false"));
            nightLighting = Boolean.parseBoolean(p.getProperty("visuals.nightLighting", "false"));
            for(String key:HUD_KEYS){int px=Integer.parseInt(p.getProperty("hud.pos."+key+".x","-1"));int py=Integer.parseInt(p.getProperty("hud.pos."+key+".y","-1"));if(px>=0&&py>=0)HUD_POSITIONS.put(key,new int[]{px,py});}
            compassHud = Boolean.parseBoolean(p.getProperty("hud.compass", "false"));
            targetBlockInfo = Boolean.parseBoolean(p.getProperty("hud.targetBlock", "false"));
            if (!"2".equals(p.getProperty("settings.version", "0"))) {
                watermark=false; keystrokes=false; cpsCounter=false; sessionTimer=false; armorDisplay=false;
                targetInfo=false; showFps=false; showMemory=false; showCoordinates=false; hudBackground=false;
                crosshairDot=false; compassHud=false; targetBlockInfo=false; waypointHud=false;
                save();
            }
        } catch (Exception ignored) {}
    }
    public static void save() {
        Properties p = new Properties();
        p.setProperty("settings.version", "2");
        p.setProperty("world.blockOutline", Boolean.toString(blockOutlineEnabled));
        p.setProperty("world.outlineColor", Integer.toString(outlineColorIndex));
        p.setProperty("world.coordinates", Boolean.toString(showCoordinates));
        p.setProperty("visuals.fps", Boolean.toString(showFps));
        p.setProperty("visuals.memory", Boolean.toString(showMemory));
        p.setProperty("visuals.crosshairDot", Boolean.toString(crosshairDot));
        p.setProperty("visuals.hudBackground", Boolean.toString(hudBackground));
        p.setProperty("visuals.accentColor", Integer.toString(accentColorIndex));
        p.setProperty("visuals.rainbowAccent", Boolean.toString(rainbowAccent));
        p.setProperty("visuals.rainbowOutline", Boolean.toString(rainbowOutline));
        p.setProperty("visuals.rainbowWaypoint", Boolean.toString(rainbowWaypoint));
        p.setProperty("visuals.rainbowHeart", Boolean.toString(rainbowHeart));
        p.setProperty("visuals.rainbowSpeed", Integer.toString(rainbowSpeed));
        p.setProperty("menu.lastTab", Integer.toString(Math.max(0, Math.min(4, lastMenuTab))));
        p.setProperty("world.customOutlineColor", Integer.toString(customOutlineColor));
        p.setProperty("world.outlineAnimation", Integer.toString(outlineAnimation));
        p.setProperty("hud.heartColor", Long.toString(heartColor & 0xFFFFFFFFL));
        p.setProperty("entity.onlyTarget", Boolean.toString(espOnlyTarget));
        p.setProperty("visuals.customAccent", Integer.toString(customAccentColor));
        p.setProperty("entity.esp", Boolean.toString(entityEsp));
        p.setProperty("entity.mode", Integer.toString(espMode));
        p.setProperty("entity.players", Boolean.toString(espPlayers));
        p.setProperty("entity.mobs", Boolean.toString(espMobs));
        p.setProperty("entity.items", Boolean.toString(espItems));
        p.setProperty("world.xray", Boolean.toString(xrayEnabled));
        p.setProperty("world.xrayGlass", Boolean.toString(xrayGlass));
         p.setProperty("world.visualRange", Integer.toString(worldVisualRange));
        p.setProperty("hud.watermark", Boolean.toString(watermark));
        p.setProperty("hud.keystrokes", Boolean.toString(keystrokes));
        p.setProperty("hud.cps", Boolean.toString(cpsCounter));
        p.setProperty("hud.sessionTimer", Boolean.toString(sessionTimer));
        p.setProperty("hud.armor", Boolean.toString(armorDisplay));
        p.setProperty("hud.targetInfo", Boolean.toString(targetInfo));
        p.setProperty("world.waypointHud", Boolean.toString(waypointHud));
        p.setProperty("world.waypointSet", Boolean.toString(waypointSet));
        p.setProperty("world.waypointX", Integer.toString(waypointX));
        p.setProperty("world.waypointY", Integer.toString(waypointY));
        p.setProperty("world.waypointZ", Integer.toString(waypointZ));
        p.setProperty("world.waypointBeacons",Boolean.toString(waypointBeacons));
        p.setProperty("waypoint.count",Integer.toString(waypoints.size()));p.setProperty("waypoint.selected",Integer.toString(selectedWaypoint));
        for(int i=0;i<waypoints.size();i++){Waypoint wp=waypoints.get(i);String k="waypoint."+i+".";p.setProperty(k+"name",wp.name);p.setProperty(k+"x",Integer.toString(wp.x));p.setProperty(k+"y",Integer.toString(wp.y));p.setProperty(k+"z",Integer.toString(wp.z));p.setProperty(k+"color",Integer.toString(wp.color));p.setProperty(k+"visible",Boolean.toString(wp.visible));}
        p.setProperty("performance.lowUpdateRate", Boolean.toString(lowUpdateRate));
        p.setProperty("visuals.nightLighting", Boolean.toString(nightLighting));
        p.setProperty("hud.compass", Boolean.toString(compassHud));
        p.setProperty("hud.targetBlock", Boolean.toString(targetBlockInfo));
        for(String key:HUD_KEYS){int[] pos=HUD_POSITIONS.get(key);if(pos!=null){p.setProperty("hud.pos."+key+".x",Integer.toString(pos[0]));p.setProperty("hud.pos."+key+".y",Integer.toString(pos[1]));}}
        Path path = Paths.get("config", "plutana-client.properties");
        try { Files.createDirectories(path.getParent()); try (OutputStream out = Files.newOutputStream(path)) { p.store(out, "Plutana Client settings"); } }
        catch (IOException ignored) {}
    }
    public static void resetVisuals() { showFps=false; showMemory=false; hudBackground=false; crosshairDot=false; showCoordinates=false; watermark=false; keystrokes=false; cpsCounter=false; sessionTimer=false; armorDisplay=false; targetInfo=false; compassHud=false; targetBlockInfo=false; waypointHud=false; entityEsp=false; espPlayers=false; espMobs=false; espItems=false; save(); }
    public static int rainbowColor() {
        // Avoid float precision loss from multiplying the large wall-clock value.
        long periodNanos = (long)(12000 - Math.max(1, Math.min(100, rainbowSpeed)) * 100) * 1000000L;
        long phaseNanos = System.nanoTime() % periodNanos;
        float hue = (float)(phaseNanos / (double)periodNanos);
        return 0xFF000000 | (java.awt.Color.HSBtoRGB(hue, 0.90F, 1.0F) & 0xFFFFFF);
    }
    public static int[] outline() { if (rainbowOutline || outlineAnimation == 2) { int c=rainbowColor(); return new int[]{(c>>16)&255,(c>>8)&255,c&255}; } if (customOutlineColor != 0) return new int[]{(customOutlineColor>>16)&255,(customOutlineColor>>8)&255,customOutlineColor&255}; return OUTLINE[Math.floorMod(outlineColorIndex, OUTLINE.length)]; }
    public static float outlineAlpha() { if (outlineAnimation != 1) return 1.0F; return 0.48F + 0.52F * (float)(0.5D + 0.5D * Math.sin(System.nanoTime() / 360000000.0D)); }
    public static float outlineRed() { load(); return outline()[0] / 255.0F; }
    public static float outlineGreen() { load(); return outline()[1] / 255.0F; }
    public static float outlineBlue() { load(); return outline()[2] / 255.0F; }
    public static int accent() {
        if (rainbowAccent) return rainbowColor();
        if (customAccentColor != 0) return 0xFF000000 | (customAccentColor & 0xFFFFFF);
        int[] c = ACCENT[Math.floorMod(accentColorIndex, ACCENT.length)];
        return 0xFF000000 | (c[0] << 16) | (c[1] << 8) | c[2];
    }
    public static String outlineName() {
        if (customOutlineColor != 0) return String.format("#%06X", customOutlineColor & 0xFFFFFF);
        String[] n = {"Sky blue","Violet","Amber","Mint","White","Rose"};
        return n[Math.floorMod(outlineColorIndex, n.length)];
    }
    public static String accentName() {
        if (customAccentColor != 0) return String.format("#%06X", customAccentColor & 0xFFFFFF);
        String[] n = {"Sky","Violet","Mint","Amber","Rose","White"};
        return n[Math.floorMod(accentColorIndex, n.length)];
    }
}
''', encoding="utf-8")

(pkg / "PlutanaScreen.java").write_text(r'''
package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.client.gui.screen.Screen;
 import net.minecraft.client.gui.screen.inventory.InventoryScreen;
import net.minecraft.util.text.StringTextComponent;
import net.minecraft.util.ResourceLocation;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.NativeImage;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import java.io.InputStream;
import java.util.*;
public final class PlutanaScreen extends Screen {
 private static final ResourceLocation PLUTANA_ICON = new ResourceLocation("plutana_client", "textures/gui/dragon_egg.png");
 private static boolean plutanaIconLoaded=false;
 private static void ensurePlutanaIcon(){if(plutanaIconLoaded)return;try(InputStream in=PlutanaScreen.class.getResourceAsStream("/assets/plutana_client/textures/gui/dragon_egg.png")){if(in==null)throw new java.io.IOException("Dragon Egg icon resource missing");NativeImage image=NativeImage.read(in);Minecraft.getInstance().getTextureManager().loadTexture(PLUTANA_ICON,new DynamicTexture(image));plutanaIconLoaded=true;}catch(Throwable failure){plutanaIconLoaded=false;}}
 private final Screen parent;
 private int tab=0,scroll=0,max=0,x,y,w,h,top,bottom,dragX,dragY,scrollOffset,navScroll=0; private final int[] tabScroll=new int[7];
 private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false,dragWheel=false,pickerHeart=false,pickerWaypoint=false; private int sliderMode=-1;
 private int pendingAccent=0,displayAccent=0;
 private final List<Row> rows=new ArrayList<Row>();
 private static final int WHITE=0xFFF4F8FF,MUTED=0xFFB9C8DA,PANEL=0xC91A2635,ROW=0x75364A60;
  private static final int GLASS_EDGE=0x55D9F0FF,GLASS_DARK=0xA90B1420;
 private String hoverName="",hoverDescription=""; private int hoverX,hoverY;
 private static class Row {String n,d;int y,value,min,max,type;boolean toggle,on;String[] options;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;type=t?0:1;}}
 public PlutanaScreen(Screen p){super(new StringTextComponent("Plutana"));parent=p;PlutanaSettings.load();tab=Math.max(0,Math.min(6,PlutanaSettings.lastMenuTab));}
 @Override protected void init(){w=Math.max(1,Math.min(760,width-16));h=Math.max(1,Math.min(500,height-16));x=(width-w)/2;y=(height-h)/2;top=y+(h<250?108:129);bottom=y+h-24;build();}
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r));}
 private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}
 private void dropdown(String n,String d,String[] options,int value,Runnable r){Row q=new Row(n,d,false,false,r);q.type=2;q.options=options;q.value=value;rows.add(q);}
 private void slider(String n,String d,int value,int min,int max){Row q=new Row(n,d,false,false,()->{});q.type=3;q.value=value;q.min=min;q.max=max;rows.add(q);}
 private void build(){
  rows.clear();
  if(tab==0){
   t("Plutana watermark","Show the Plutana logo in-game",PlutanaSettings.watermark,()->PlutanaSettings.watermark=!PlutanaSettings.watermark);
   t("FPS readout","Display live frames per second",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);
   t("Memory readout","Display Java memory usage",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);
   t("Coordinates","Show your current XYZ position",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);
   t("Keystrokes","Show WASD, jump and sprint keys",PlutanaSettings.keystrokes,()->PlutanaSettings.keystrokes=!PlutanaSettings.keystrokes);
   t("CPS counter","Show left and right clicks per second",PlutanaSettings.cpsCounter,()->PlutanaSettings.cpsCounter=!PlutanaSettings.cpsCounter);
   t("Session timer","Show time in the current session",PlutanaSettings.sessionTimer,()->PlutanaSettings.sessionTimer=!PlutanaSettings.sessionTimer);
   slider("Rainbow speed","Adjust animated accent and waypoint color speed",PlutanaSettings.rainbowSpeed,1,100);
   t("Armor durability","Show equipped armor durability",PlutanaSettings.armorDisplay,()->PlutanaSettings.armorDisplay=!PlutanaSettings.armorDisplay);
   t("Target information","Show the entity under your crosshair",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Compass","Show your current facing direction",PlutanaSettings.compassHud,()->PlutanaSettings.compassHud=!PlutanaSettings.compassHud);
   t("Target block card","Show the block you are looking at",PlutanaSettings.targetBlockInfo,()->PlutanaSettings.targetBlockInfo=!PlutanaSettings.targetBlockInfo);
   t("Center dot","Draw a small custom crosshair dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);
   t("Night lighting","Keep dark areas bright with night vision until disabled",PlutanaSettings.nightLighting,()->PlutanaSettings.nightLighting=!PlutanaSettings.nightLighting);
   a("Re organize screen","Hide this menu and drag your HUD elements into place",()->minecraft.displayGuiScreen(new PlutanaReorganizeScreen(this)));
   t("HUD backgrounds","Add dark backing panels to HUD cards",PlutanaSettings.hudBackground,()->PlutanaSettings.hudBackground=!PlutanaSettings.hudBackground);
   a("Choose accent color","Open the interface accent color wheel",()->{pickerOutline=false;pickerWaypoint=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){
   t("Waypoint HUD","Show waypoint names, distance and coordinates",PlutanaSettings.waypointHud,()->PlutanaSettings.waypointHud=!PlutanaSettings.waypointHud);
   t("Beacon light columns","Show glowing particle beams at visible waypoints",PlutanaSettings.waypointBeacons,()->PlutanaSettings.waypointBeacons=!PlutanaSettings.waypointBeacons);
   a("＋  Add waypoint here","Create another named marker at your current position",()->{if(minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.addWaypoint("Waypoint "+(PlutanaSettings.waypoints.size()+1),p.getX(),p.getY(),p.getZ());}});
   a(PlutanaSettings.selected()==null?"No waypoint selected":"Selected: "+PlutanaSettings.selected().name,"Cycle through saved waypoint markers",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.selectedWaypoint=(PlutanaSettings.selectedWaypoint+1)%PlutanaSettings.waypoints.size();PlutanaSettings.syncLegacy();}});
   a("Waypoint color","Customize the selected marker color",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null){pickerOutline=false;pickerHeart=false;pickerWaypoint=true;pendingAccent=wp.color&0xFFFFFF;pickerOpen=true;}});
   a("Delete selected waypoint","Remove only the selected marker",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.waypoints.remove(Math.floorMod(PlutanaSettings.selectedWaypoint,PlutanaSettings.waypoints.size()));PlutanaSettings.selectedWaypoint=Math.max(0,PlutanaSettings.selectedWaypoint-1);PlutanaSettings.syncLegacy();}});
  } else if(tab==2){
   t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   t("X-ray","Show selected ore blocks through other terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   dropdown("Highlight animation","Choose how the targeted block outline animates",new String[]{"Static","Pulse","Rainbow"},PlutanaSettings.outlineAnimation,()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
   a("Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
  } else if(tab==3){
   t("Entity ESP","Enable entity highlighting",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
   // Only the implemented 3D-box mode is exposed; unsupported styles are not advertised.
   t("Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Dropped items","Highlight dropped item stacks on the ground",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   t("Only current target","Outline only the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
  } else if(tab==4){
   dropdown("Update profile","Choose normal or reduced background update work",new String[]{"Normal","Low impact"},PlutanaSettings.lowUpdateRate?1:0,()->{PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate;});
   a("Lightweight preset","Reduce background scans, particles and optional overlays",()->{PlutanaSettings.lowUpdateRate=true;PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.cpsCounter=false;PlutanaSettings.sessionTimer=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.targetInfo=false;PlutanaSettings.showMemory=false;PlutanaSettings.showFps=false;PlutanaSettings.showCoordinates=false;PlutanaSettings.compassHud=false;PlutanaSettings.targetBlockInfo=false;PlutanaSettings.waypointHud=false;PlutanaSettings.waypointBeacons=false;PlutanaSettings.entityEsp=false;PlutanaSettings.save();});
   a("Restore HUD preset","Restore the custom overlay set",()->{PlutanaSettings.lowUpdateRate=false;PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
  }
  max=Math.max(0,rows.size()*49-(bottom-top-12));scroll=Math.max(0,Math.min(scroll,max));
 }
 private void save(){PlutanaSettings.save();build();}
 private int accent(){int target=PlutanaSettings.accent();if(displayAccent==0)displayAccent=target;int a=displayAccent;int r=(int)(((a>>16&255)*0.72D)+((target>>16&255)*0.28D));int g=(int)(((a>>8&255)*0.72D)+((target>>8&255)*0.28D));int b=(int)(((a&255)*0.72D)+((target&255)*0.28D));displayAccent=0xFF000000|(r<<16)|(g<<8)|b;return displayAccent;}
 private boolean pickerRainbow(){return pickerWaypoint?PlutanaSettings.rainbowWaypoint:pickerOutline?PlutanaSettings.rainbowOutline:pickerHeart?PlutanaSettings.rainbowHeart:PlutanaSettings.rainbowAccent;}
 private void togglePickerRainbow(){if(pickerWaypoint)PlutanaSettings.rainbowWaypoint=!PlutanaSettings.rainbowWaypoint;else if(pickerOutline)PlutanaSettings.rainbowOutline=!PlutanaSettings.rainbowOutline;else if(pickerHeart)PlutanaSettings.rainbowHeart=!PlutanaSettings.rainbowHeart;else PlutanaSettings.rainbowAccent=!PlutanaSettings.rainbowAccent;}
 private void panel(MatrixStack m,int x1,int y1,int x2,int y2,int color){AbstractGui.fill(m,x1,y1,x2,y2,color);AbstractGui.fill(m,x1,y1,x2,y1+1,0x35FFFFFF);}
 private void label(MatrixStack m,String s,int xx,int yy,int c){font.drawString(m,s,xx,yy,c);}
 private String fit(String s,int maxWidth){if(font.getStringWidth(s)<=maxWidth)return s;String original=s;while(!s.isEmpty()&&font.getStringWidth(s+"…")>maxWidth)s=s.substring(0,s.length()-1);return s.isEmpty()?"":s+"…";}
 @Override public void render(MatrixStack m,int mx,int my,float pt){
  int ac=accent();renderBackground(m);AbstractGui.fill(m,0,0,width,height,0x90020810);
  // New layout: compact left navigation rail, top identity bar and spacious setting cards.
  panel(m,x,y,x+w,y+h,0xF008111D);AbstractGui.fill(m,x+1,y+1,x+w-1,y+2,0x65FFFFFF);
  int rail=x+2,railW=126,header=y+54,contentL=rail+railW+12,contentR=x+w-14;
  AbstractGui.fill(m,rail,y+2,rail+railW,y+h-2,0xD90C1724);
  AbstractGui.fill(m,rail+railW,y+2,rail+railW+1,y+h-2,0x55FFFFFF);
  AbstractGui.fill(m,x+2,y+2,x+w-2,header,0xB915293C);
  AbstractGui.fill(m,x+2,y+2,x+5,header,ac);
  try{minecraft.getItemRenderer().renderItemAndEffectIntoGUI(new ItemStack(Items.DRAGON_EGG),x+16,y+15);}catch(Throwable ignored){}
  label(m,"PLUTANA",x+40,y+12,WHITE);label(m,"CLIENT  •  1.16.5",x+40,y+28,MUTED);
  renderProfile(m,mx,my);
  String[] names={"HUD","WAYPOINTS","BLOCKS","ESP","COMBAT","RENDER","PERFORMANCE"};\n  String[] marks={"■","●","◆","●","★","◉","▣"};
  String[] subtitles={"Interface and overlays","Saved world markers","Block visuals and X-ray","Entity highlighting","Combat assistance","Visual effects","Client performance"};
  int navY=y+66,navBottom=y+h-14,navHeight=Math.max(1,navBottom-navY),navMax=Math.max(0,7*39-navHeight);
  navScroll=Math.max(0,Math.min(navScroll,navMax));
  float navScaleX=minecraft.getMainWindow().getWidth()/(float)Math.max(1,width),navScaleY=minecraft.getMainWindow().getHeight()/(float)Math.max(1,height);
  RenderSystem.enableScissor(Math.round(rail*navScaleX),Math.round(minecraft.getMainWindow().getHeight()-navBottom*navScaleY),Math.round(railW*navScaleX),Math.round(navHeight*navScaleY));
  for(int i=0;i<7;i++){int ny=navY+i*39-navScroll;boolean selected=i==tab;int bx=rail+9;
   if(ny+32>=navY&&ny<=navBottom){
    if(selected){AbstractGui.fill(m,bx,ny,bx+108,ny+32,0xB13B718E);AbstractGui.fill(m,bx,ny,bx+2,ny+32,ac);AbstractGui.fill(m,bx+3,ny,bx+107,ny+1,0x65FFFFFF);}
    label(m,marks[i],bx+10,ny+10,selected?WHITE:MUTED);label(m,names[i],bx+31,ny+10,selected?WHITE:0xFFB8C8D8);
   }
  }
  RenderSystem.disableScissor();
  label(m,"PLUTANA CLIENT",contentL+5,y+14,WHITE);label(m,"Insert  •  Toggle menu",contentL+5,y+31,MUTED);
  int contentTop=header+10,contentBottom=y+h-14;
  label(m,names[tab],contentL,contentTop+1,WHITE);label(m,subtitles[tab],contentL,contentTop+15,MUTED);
  top=contentTop+35;bottom=contentBottom;max=Math.max(0,rows.size()*49-(bottom-top-12));scroll=Math.max(0,Math.min(tabScroll[tab],max));tabScroll[tab]=scroll;
  int listW=contentR-contentL;
  AbstractGui.fill(m,contentL,top,contentR,bottom,0x6D172638);
  AbstractGui.fill(m,contentL,top,contentR,top+1,0x42FFFFFF);
  float scX=minecraft.getMainWindow().getWidth()/(float)Math.max(1,width),scY=minecraft.getMainWindow().getHeight()/(float)Math.max(1,height);
  RenderSystem.enableScissor(Math.round(contentL*scX),Math.round(minecraft.getMainWindow().getHeight()-bottom*scY),Math.round(listW*scX),Math.round((bottom-top)*scY));
  int ry=top+7-scroll;hoverName="";hoverDescription="";
  for(Row r:rows){r.y=ry;if(ry+43>=top&&ry<=bottom){
   boolean hot=mx>=contentL+5&&mx<=contentR-10&&my>=ry&&my<=ry+42;
   AbstractGui.fill(m,contentL+6,ry,contentR-10,ry+42,hot?0xA52C4C65:0x7730475D);
   AbstractGui.fill(m,contentL+6,ry,contentL+8,ry+42,r.type==0&&r.on?ac:0x355C7C98);
   label(m,fit(r.n,listW-150),contentL+17,ry+7,WHITE);
   label(m,fit(r.d,listW-150),contentL+17,ry+23,MUTED);
   if(r.type==0){int sx=contentR-58;AbstractGui.fill(m,sx,ry+11,sx+39,ry+31,r.on?0xFF42B9C8:0xFF34495C);AbstractGui.fill(m,r.on?sx+21:sx+3,ry+13,r.on?sx+35:sx+17,ry+29,0xFFF4FAFF);}
   else if(r.type==2){String val=r.options[Math.floorMod(r.value,r.options.length)];int sw=Math.max(70,font.getStringWidth(val)+24),sx=contentR-sw-18;AbstractGui.fill(m,sx,ry+9,contentR-18,ry+33,0xFF263D52);label(m,val+"  ▾",sx+10,ry+17,0xFFBDEBF5);}
   else if(r.type==3){int sx=contentR-142,ex=contentR-22,sy=ry+21;AbstractGui.fill(m,sx,sy,ex,sy+4,0xFF263B4E);int knob=sx+(ex-sx)*Math.max(0,Math.min(r.max-r.min,r.value-r.min))/Math.max(1,r.max-r.min);AbstractGui.fill(m,sx,sy,knob,sy+4,ac);AbstractGui.fill(m,knob-4,sy-4,knob+4,sy+8,0xFFF5FBFF);label(m,String.valueOf(r.value),sx-30,ry+16,WHITE);}
   else {label(m,"OPEN  ›",contentR-72,ry+17,0xFFBDEBF5);}
   if(hot){hoverName=r.n;hoverDescription=r.d;hoverX=(int)mx;hoverY=(int)my;}
  }ry+=49;}
  RenderSystem.disableScissor();
  // A visible grab handle makes content scrolling discoverable and draggable.
  int track=bottom-top,thumb=max==0?track:Math.max(22,track*track/(track+max)),ty=top+(max==0?0:(track-thumb)*scroll/Math.max(1,max));
  AbstractGui.fill(m,contentR-5,top+3,contentR-2,bottom-3,0xFF1C2B39);AbstractGui.fill(m,contentR-6,ty,contentR-1,ty+thumb,ac);
  super.render(m,mx,my,pt);if(pickerOpen)renderColorPicker(m);else if(!hoverName.isEmpty())renderSettingTooltip(m,hoverName,hoverDescription,hoverX,hoverY);
 }
 private void renderSettingTooltip(MatrixStack m,String name,String description,int mx,int my){
  int maxWidth=Math.min(280,width-20);java.util.List<String> lines=new java.util.ArrayList<String>();String current="";
  String[] words=description.split(" ");for(String word:words){String next=current.isEmpty()?word:current+" "+word;if(font.getStringWidth(next)>maxWidth-20&&!current.isEmpty()){lines.add(current);current=word;}else current=next;}if(!current.isEmpty())lines.add(current);
  int tw=Math.min(maxWidth,Math.max(font.getStringWidth(name),font.getStringWidth(description))+18);for(String line:lines)tw=Math.max(tw,font.getStringWidth(line)+18);tw=Math.min(maxWidth,tw);
  int th=24+lines.size()*10;int tx=Math.min(width-tw-8,mx+12);int ty=my+14;if(ty+th>height-8)ty=Math.max(8,my-th-10);
  AbstractGui.fill(m,tx-1,ty-1,tx+tw+1,ty+th+1,0xFF070A10);AbstractGui.fill(m,tx,ty,tx+tw,ty+th,0xF21B222E);AbstractGui.fill(m,tx,ty,tx+tw,ty+2,accent());
  label(m,name,tx+9,ty+7,WHITE);for(int i=0;i<lines.size();i++)label(m,lines.get(i),tx+9,ty+19+i*10,MUTED);
 }
 private int pendingAccentForAccent(){return pickerOutline?pendingAccent:accent();}
 private void drawWheel(MatrixStack m,int cx,int cy,int radius,int selected){
  for(int yy=-radius-1;yy<=radius+1;yy++)for(int xx=-radius-1;xx<=radius+1;xx++){
   double d=Math.sqrt(xx*xx+yy*yy);if(d<=radius+0.65D){float hue=(float)((Math.atan2(yy,xx)/(Math.PI*2)+1)%1);float sat=(float)Math.min(1.0D,d/radius);int rgb=java.awt.Color.HSBtoRGB(hue,sat,1.0F);int alpha=(int)(255.0D*Math.max(0.0D,Math.min(1.0D,radius+0.5D-d)));AbstractGui.fill(m,cx+xx,cy+yy,cx+xx+1,cy+yy+1,(alpha<<24)|(rgb&0xFFFFFF));}}
  float[] hsv=java.awt.Color.RGBtoHSB((selected>>16)&255,(selected>>8)&255,selected&255,null);double angle=hsv[0]*Math.PI*2.0D,dist=hsv[1]*radius;int dx=cx+(int)Math.round(Math.cos(angle)*dist),dy=cy+(int)Math.round(Math.sin(angle)*dist);
  AbstractGui.fill(m,dx-5,dy-5,dx+5,dy+5,0xFF10151D);AbstractGui.fill(m,dx-3,dy-3,dx+3,dy+3,0xFFFFFFFF);AbstractGui.fill(m,dx-1,dy-1,dx+1,dy+1,0xFF10151D);
 }
 private float pickerScale(){return Math.max(0.45F,Math.min(1.0F,Math.min((width-12)/260.0F,(height-12)/306.0F)));}
 private void renderColorPicker(MatrixStack m){
  float ps=pickerScale();m.push();m.translate(width/2.0F,height/2.0F,0);m.scale(ps,ps,1.0F);m.translate(-width/2.0F,-height/2.0F,0);
  int px=(width-254)/2,py=(height-300)/2;AbstractGui.fill(m,px-3,py-3,px+257,py+303,0xF0060910);AbstractGui.fill(m,px,py,px+254,py+300,0xFF171E28);AbstractGui.fill(m,px,py,px+254,py+3,accent());
  label(m,pickerOutline?"OUTLINE COLOR":pickerWaypoint?"WAYPOINT COLOR":"ACCENT COLOR",px+13,py+13,WHITE);label(m,"X",px+234,py+13,WHITE);drawWheel(m,px+91,py+112,70,pendingAccent);
  AbstractGui.fill(m,px+184,py+82,px+237,py+110,0xFF000000|pendingAccent);label(m,String.format("#%06X",pendingAccent&0xFFFFFF),px+184,py+121,WHITE);
  label(m,"RAINBOW",px+14,py+197,WHITE);int tx=px+196,ty=py+190;AbstractGui.fill(m,tx,ty,tx+34,ty+17,pickerRainbow()?accent():0xFF343B46);AbstractGui.fill(m,pickerRainbow()?tx+19:tx+2,ty+2,pickerRainbow()?tx+31:tx+14,ty+15,0xFFF1F3F7);
  label(m,"SPEED",px+14,py+229,MUTED);int sx=px+68,ex=px+238,sy=py+234;AbstractGui.fill(m,sx,sy,ex,sy+5,0xFF343D4A);int knob=sx+(ex-sx)*PlutanaSettings.rainbowSpeed/100;AbstractGui.fill(m,sx,sy,knob,sy+5,accent());AbstractGui.fill(m,knob-3,sy-3,knob+4,sy+8,0xFFF2F3F7);label(m,String.valueOf(PlutanaSettings.rainbowSpeed),px+14,py+245,WHITE);
  AbstractGui.fill(m,px+176,py+258,px+238,py+282,accent());label(m,"SAVE",px+194,py+266,WHITE);m.pop();
 }
 private void chooseColor(double mx,double my){int px=(width-254)/2,py=(height-300)/2,cx=px+91,cy=py+112;double dx=mx-cx,dy=my-cy,d=Math.sqrt(dx*dx+dy*dy);if(d<=71.5D){float hue=(float)((Math.atan2(dy,dx)/(Math.PI*2)+1)%1);pendingAccent=java.awt.Color.HSBtoRGB(hue,(float)Math.min(1.0D,d/70.0D),1.0F)&0xFFFFFF;if(pickerOutline){PlutanaSettings.customOutlineColor=pendingAccent;}else if(pickerWaypoint&&PlutanaSettings.selected()!=null){PlutanaSettings.selected().color=pendingAccent;}else if(!pickerRainbow()){PlutanaSettings.customAccentColor=pendingAccent;}}}
 private void selectColor(){if(pickerWaypoint&&PlutanaSettings.selected()!=null)PlutanaSettings.selected().color=pendingAccent;else if(pickerOutline)PlutanaSettings.customOutlineColor=pendingAccent;else if(!pickerRainbow())PlutanaSettings.customAccentColor=pendingAccent;PlutanaSettings.save();pickerOpen=false;build();}
 @Override public boolean mouseClicked(double mx,double my,int b){if(b==0){if(pickerOpen){float ps=pickerScale();mx=(mx-width/2.0D)/ps+width/2.0D;my=(my-height/2.0D)/ps+height/2.0D;int px=(width-254)/2,py=(height-300)/2;if(mx>=px+226&&mx<=px+253&&my>=py+3&&my<=py+29){pickerOpen=false;sliderMode=-1;return true;}if(mx>=px+188&&mx<=px+240&&my>=py+188&&my<=py+210){togglePickerRainbow();if(!pickerOutline&&!pickerWaypoint&&!pickerHeart&&PlutanaSettings.rainbowAccent)PlutanaSettings.customAccentColor=0;PlutanaSettings.save();return true;}if(mx>=px+65&&mx<=px+241&&my>=py+225&&my<=py+251){sliderMode=1;PlutanaSettings.rainbowSpeed=Math.max(1,Math.min(100,(int)((mx-(px+68))*100.0D/170.0D)));PlutanaSettings.save();return true;}if(mx>=px+174&&mx<=px+241&&my>=py+255&&my<=py+286){selectColor();return true;}if(mx>=px+20&&mx<=px+162&&my>=py+40&&my<=py+184){dragWheel=true;chooseColor(mx,my);return true;}return true;}
  if(mx>=x&&mx<=x+w&&my>=y+2&&my<=y+53){draggingWindow=true;dragX=(int)mx-x;dragY=(int)my-y;return true;}
  int rail=x+2,navY=y+66,navBottom=y+h-14;if(mx>=rail&&mx<=rail+126&&my>=navY&&my<navBottom){int next=Math.max(0,Math.min(6,((int)my-navY+navScroll)/39));tab=next;PlutanaSettings.lastMenuTab=tab;PlutanaSettings.save();scroll=tabScroll[tab];build();return true;}
  int contentL=rail+126+12,contentR=x+w-14;
  if(mx>=contentL&&mx<=contentR&&my>=top&&my<=bottom){for(Row r:rows)if(my>=r.y&&my<=r.y+42){if(r.type==3){sliderMode=rows.indexOf(r);updateMenuSlider(r,mx,contentR);return true;}if(r.type==2){r.run.run();r.value=(r.value+1)%r.options.length;PlutanaSettings.save();build();return true;}r.run.run();save();return true;}}
  int track=bottom-top,thumb=max==0?track:Math.max(22,track*track/(track+max)),ty=top+(max==0?0:(track-thumb)*scroll/Math.max(1,max));if(mx>=contentR-8&&mx<=contentR+2&&my>=top&&my<=bottom){dragging=true;scrollOffset=(int)my-ty;return true;}
 }return super.mouseClicked(mx,my,b);}
 private void updateMenuSlider(Row r,double mx,int right){int sx=right-142,ex=right-22;r.value=r.min+(int)Math.round(Math.max(0,Math.min(1,(mx-sx)/(double)(ex-sx)))*(r.max-r.min));if(r.n.equals("Rainbow speed"))PlutanaSettings.rainbowSpeed=r.value;}
 private int headerBottomOffset(){return h<250?44:47;}
 private void updateColorSlider(double mx,int l,int r){}
 @Override public boolean mouseDragged(double mx,double my,int b,double dx,double dy){if(sliderMode>=0&&b==0&&!pickerOpen){Row r=rows.get(Math.min(sliderMode,rows.size()-1));updateMenuSlider(r,mx,x+w-14);return true;}if(pickerOpen&&b==0){float ps=pickerScale();mx=(mx-width/2.0D)/ps+width/2.0D;my=(my-height/2.0D)/ps+height/2.0D;}if(pickerOpen&&sliderMode==1&&b==0){int px=(width-254)/2;PlutanaSettings.rainbowSpeed=Math.max(1,Math.min(100,(int)((mx-(px+68))*100.0D/170.0D)));PlutanaSettings.save();return true;}if(sliderMode>=0&&b==0){return true;}if(pickerOpen&&dragWheel&&b==0){chooseColor(mx,my);return true;}if(pickerOpen&&b==0)return true;if(draggingWindow&&b==0){x=Math.max(4,Math.min(width-w-4,(int)mx-dragX));y=Math.max(4,Math.min(height-h-4,(int)my-dragY));top=y+99;bottom=y+h-14;return true;}if(dragging&&b==0){int track=bottom-top,thumb=max==0?track:Math.max(18,track*track/(track+max)),travel=Math.max(1,track-thumb),pos=Math.max(0,Math.min(travel,(int)my-scrollOffset-top));scroll=max*pos/travel;tabScroll[tab]=scroll;return true;}return super.mouseDragged(mx,my,b,dx,dy);}
 @Override public boolean mouseReleased(double mx,double my,int b){if(b==0){if(sliderMode>=0)PlutanaSettings.save();dragging=false;draggingWindow=false;dragWheel=false;sliderMode=-1;}return super.mouseReleased(mx,my,b);}
 @Override public boolean mouseScrolled(double mx,double my,double d){if(d==0.0D)return super.mouseScrolled(mx,my,d);int navTop=y+66,navBottom=y+h-14;if(mx>=x+2&&mx<=x+128&&my>=navTop&&my<=navBottom){int navMax=Math.max(0,7*39-(navBottom-navTop));navScroll=Math.max(0,Math.min(navMax,navScroll-(int)Math.signum(d)*39));return true;}if(mx>=x+136&&mx<=x+w-8&&my>=top&&my<=bottom){scroll=Math.max(0,Math.min(max,scroll-(int)Math.signum(d)*49));tabScroll[tab]=scroll;return true;}return super.mouseScrolled(mx,my,d);}
 @Override public boolean keyPressed(int k,int s,int m){if(k==256){if(pickerOpen){pickerOpen=false;return true;}minecraft.displayGuiScreen(null);return true;}return super.keyPressed(k,s,m);}
 private void renderProfile(MatrixStack m,int mouseX,int mouseY){if(minecraft==null||minecraft.player==null)return;String username=minecraft.player.getName().getString();if(username==null||username.trim().isEmpty())username="Player";if(w<430||h<250){int ax=x+w-27,ay=y+38;try{float lookX=(float)(ax-mouseX);float lookY=(float)(ay-50-mouseY);InventoryScreen.drawEntityOnScreen(ax,ay,14,lookX,lookY,minecraft.player);}catch(Throwable ignored){}return;}int px=x+w-170,py=y+3;AbstractGui.fill(m,px,py,px+158,py+43,0xFF1B222D);AbstractGui.fill(m,px,py,px+2,py+43,accent());try{float lookX=(float)((px+27)-mouseX);float lookY=(float)((py+41-50)-mouseY);InventoryScreen.drawEntityOnScreen(px+27,py+41,19,lookX,lookY,minecraft.player);}catch(Throwable ignored){}label(m,username.length()>13?username.substring(0,12)+"…":username,px+54,py+18,WHITE);}
 @Override public boolean isPauseScreen(){return true;}
}

''', encoding="utf-8")

(pkg / "PlutanaHooks.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.EntityRayTraceResult;
import net.minecraft.util.math.RayTraceResult;
import net.minecraft.item.ItemStack;
import org.lwjgl.glfw.GLFW;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Map;
import java.util.WeakHashMap;
public final class PlutanaHooks {
 private PlutanaHooks(){}
 private static final Map<Entity,Boolean> ESP_ORIGINAL=new WeakHashMap<Entity,Boolean>();
 private static final Deque<Long> LEFT_CLICKS=new ArrayDeque<Long>(),RIGHT_CLICKS=new ArrayDeque<Long>();
 private static boolean leftDown=false,rightDown=false;
 private static long sessionStart=System.currentTimeMillis(),lastCacheTick=-1L,lastEspTick=-1L,lastWaypointParticleTick=-1L,fpsWindowStart=System.currentTimeMillis();
 private static boolean ownsNightVision=false;
 private static int fpsFrames=0,fpsValue=0;
 private static String cachedTarget="";
 private static final int WHITE=0xFFF1F3F7;
 private static void updateEsp(Minecraft mc){
  if(!PlutanaSettings.entityEsp){for(Map.Entry<Entity,Boolean> e:ESP_ORIGINAL.entrySet()){try{e.getKey().setGlowing(e.getValue());}catch(Throwable ignored){}}ESP_ORIGINAL.clear();return;}
  for(Entity e:mc.world.getAllEntities()){if((!(e instanceof LivingEntity)&&!(e instanceof net.minecraft.entity.item.ItemEntity))||e==mc.player)continue;boolean item=e instanceof net.minecraft.entity.item.ItemEntity;boolean allowed=item?(PlutanaSettings.entityEsp&&PlutanaSettings.espItems):(PlutanaSettings.entityEsp&&(e instanceof PlayerEntity?PlutanaSettings.espPlayers:PlutanaSettings.espMobs));if(PlutanaSettings.espOnlyTarget && (!(mc.objectMouseOver instanceof EntityRayTraceResult) || ((EntityRayTraceResult)mc.objectMouseOver).getEntity()!=e)){Boolean old=ESP_ORIGINAL.remove(e);if(old!=null)e.setGlowing(old);continue;}if(!allowed){Boolean old=ESP_ORIGINAL.remove(e);if(old!=null)e.setGlowing(old);continue;}if(!ESP_ORIGINAL.containsKey(e))ESP_ORIGINAL.put(e,e.isGlowing());boolean glow=!item&&(e instanceof PlayerEntity?PlutanaSettings.espPlayerGlow:PlutanaSettings.espMobGlow);if(glow)e.setGlowing(true);else e.setGlowing(ESP_ORIGINAL.get(e));}
 }
 private static void pollClicks(Minecraft mc){
  long win=mc.getMainWindow().getHandle();boolean l=GLFW.glfwGetMouseButton(win,GLFW.GLFW_MOUSE_BUTTON_LEFT)==GLFW.GLFW_PRESS;boolean r=GLFW.glfwGetMouseButton(win,GLFW.GLFW_MOUSE_BUTTON_RIGHT)==GLFW.GLFW_PRESS;long now=System.currentTimeMillis();
  if(l&&!leftDown)LEFT_CLICKS.addLast(now);if(r&&!rightDown)RIGHT_CLICKS.addLast(now);leftDown=l;rightDown=r;
  while(!LEFT_CLICKS.isEmpty()&&now-LEFT_CLICKS.peekFirst()>1000L)LEFT_CLICKS.removeFirst();while(!RIGHT_CLICKS.isEmpty()&&now-RIGHT_CLICKS.peekFirst()>1000L)RIGHT_CLICKS.removeFirst();
 }
 private static void panel(MatrixStack s,Minecraft mc,int x,int y,String title,String[] lines){
  int width=mc.fontRenderer.getStringWidth(title);for(String line:lines)width=Math.max(width,mc.fontRenderer.getStringWidth(line));width+=16;int height=20+lines.length*11;
  AbstractGui.fill(s,x,y,x+width,y+height,0xB80A1019);AbstractGui.fill(s,x,y,x+width,y+2,PlutanaSettings.accent());mc.fontRenderer.drawStringWithShadow(s,title,x+8,y+6,PlutanaSettings.accent());
  for(int i=0;i<lines.length;i++)mc.fontRenderer.drawStringWithShadow(s,lines[i],x+8,y+20+i*11,WHITE);
 }
 private static void drawEquipment(MatrixStack s,Minecraft mc,ItemStack stack,int x,int y){
  // Minimal icon-and-number layout: no card, panel, border, or background.
  try{mc.getItemRenderer().renderItemAndEffectIntoGUI(stack,x,y);}catch(Throwable ignored){}
  int remaining=100;
  if(stack.isDamageable()&&stack.getMaxDamage()>0)remaining=Math.max(0,Math.min(100,(stack.getMaxDamage()-stack.getDamage())*100/stack.getMaxDamage()));
  int color=remaining>50?0xFF62D98B:(remaining>20?0xFFFFC857:0xFFFF6262);
  mc.fontRenderer.drawStringWithShadow(s,Integer.toString(remaining),x+17,y+4,color);
 }
 private static void drawKeys(MatrixStack s,Minecraft mc,int x,int y){
  String[] names={"W","A","S","D"};boolean[] down={mc.gameSettings.keyBindForward.isKeyDown(),mc.gameSettings.keyBindLeft.isKeyDown(),mc.gameSettings.keyBindBack.isKeyDown(),mc.gameSettings.keyBindRight.isKeyDown()};int[] xs={22,0,22,44},ys={0,22,22,22};
  for(int i=0;i<4;i++){AbstractGui.fill(s,x+xs[i],y+ys[i],x+xs[i]+20,y+ys[i]+20,down[i]?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,names[i],x+xs[i]+7,y+ys[i]+6,WHITE);}
  boolean jump=mc.gameSettings.keyBindJump.isKeyDown(),sprint=mc.gameSettings.keyBindSprint.isKeyDown();AbstractGui.fill(s,x,y+44,x+42,y+62,jump?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,"JUMP",x+7,y+49,WHITE);AbstractGui.fill(s,x+45,y+44,x+90,y+62,sprint?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,"SPRINT",x+50,y+49,WHITE);
 }
 private static void updateTarget(Minecraft mc){
  cachedTarget="";if(mc.objectMouseOver==null||mc.objectMouseOver.getType()!=RayTraceResult.Type.ENTITY||!(mc.objectMouseOver instanceof EntityRayTraceResult))return;Entity e=((EntityRayTraceResult)mc.objectMouseOver).getEntity();if(e==null)return;
  String n=e.getName().getString();if(e instanceof LivingEntity){LivingEntity le=(LivingEntity)e;n+="  "+String.format(java.util.Locale.ROOT,"%.1f/%.1f HP",le.getHealth(),le.getMaxHealth());}cachedTarget=n+"  "+String.format(java.util.Locale.ROOT,"%.1fm",mc.player.getDistance(e));
 }
 private static void updateNightLighting(Minecraft mc){
  if(PlutanaSettings.nightLighting){
   if(!mc.player.isPotionActive(net.minecraft.potion.Effects.NIGHT_VISION)){
    mc.player.addPotionEffect(new net.minecraft.potion.EffectInstance(net.minecraft.potion.Effects.NIGHT_VISION,32767,0,true,false,false));
    ownsNightVision=true;
   }else if(ownsNightVision){
    net.minecraft.potion.EffectInstance active=mc.player.getActivePotionEffect(net.minecraft.potion.Effects.NIGHT_VISION);
    if(active==null||active.getDuration()<30000)mc.player.addPotionEffect(new net.minecraft.potion.EffectInstance(net.minecraft.potion.Effects.NIGHT_VISION,32767,0,true,false,false));
   }
  }else if(ownsNightVision){
   mc.player.removePotionEffect(net.minecraft.potion.Effects.NIGHT_VISION);
   ownsNightVision=false;
  }
 }
 public static void renderEntityEsp(MatrixStack matrices, net.minecraft.client.renderer.ActiveRenderInfo camera){
  PlutanaSettings.load();Minecraft mc=Minecraft.getInstance();
  if(!PlutanaSettings.entityEsp||PlutanaSettings.espMode==0||mc==null||mc.world==null||mc.player==null||camera==null)return;
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();
  net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();
  com.mojang.blaze3d.vertex.IVertexBuilder vb=buffers.getBuffer(lines);
  net.minecraft.util.math.vector.Vector3d view=camera.getProjectedView();
  int[] rgb=PlutanaSettings.outline();float red=rgb[0]/255.0F,green=rgb[1]/255.0F,blue=rgb[2]/255.0F;
  float partialTicks=mc.getRenderPartialTicks();
  for(Entity e:mc.world.getAllEntities()){
   if((!(e instanceof LivingEntity)&&!(e instanceof net.minecraft.entity.item.ItemEntity))||e==mc.player)continue;
   boolean item=e instanceof net.minecraft.entity.item.ItemEntity;
   boolean allowed=item?PlutanaSettings.espItems:(e instanceof PlayerEntity?PlutanaSettings.espPlayers:PlutanaSettings.espMobs);
   boolean disguised=PlutanaSettings.renderProphuntEsp&&!item&&e.isInvisible();
   if(!allowed&&!disguised)continue;
   if(PlutanaSettings.espOnlyTarget&&(!(mc.objectMouseOver instanceof EntityRayTraceResult)||((EntityRayTraceResult)mc.objectMouseOver).getEntity()!=e))continue;
   if(mc.player.getDistanceSq(e)>4096.0D)continue;
   double interpX=e.lastTickPosX+(e.getPosX()-e.lastTickPosX)*partialTicks;
   double interpY=e.lastTickPosY+(e.getPosY()-e.lastTickPosY)*partialTicks;
   double interpZ=e.lastTickPosZ+(e.getPosZ()-e.lastTickPosZ)*partialTicks;
   net.minecraft.util.math.AxisAlignedBB bb=e.getBoundingBox().offset(interpX-e.getPosX()-view.x,interpY-e.getPosY()-view.y,interpZ-e.getPosZ()-view.z).grow(0.015D);
   if(disguised){drawBox(matrices,vb,bb,1.0F,0.08F,0.08F);continue;}
   if(item || (e instanceof PlayerEntity?PlutanaSettings.espPlayerBoxMode==1:PlutanaSettings.espMobBoxMode==1&&!PlutanaSettings.espMobSkeleton)){
    double x0=bb.minX,y0=bb.minY,z0=bb.minZ,x1=bb.maxX,y1=bb.maxY,z1=bb.maxZ;
    espLine(matrices,vb,x0,y0,z0,x1,y0,z0,red,green,blue);
    espLine(matrices,vb,x0,y0,z0,x0,y1,z0,red,green,blue);
    espLine(matrices,vb,x0,y0,z0,x0,y0,z1,red,green,blue);
    espLine(matrices,vb,x1,y1,z1,x0,y1,z1,red,green,blue);
    espLine(matrices,vb,x1,y1,z1,x1,y0,z1,red,green,blue);
    espLine(matrices,vb,x1,y1,z1,x1,y1,z0,red,green,blue);
    espLine(matrices,vb,x1,y0,z0,x1,y1,z0,red,green,blue);
    espLine(matrices,vb,x1,y0,z0,x1,y0,z1,red,green,blue);
    espLine(matrices,vb,x0,y1,z0,x1,y1,z0,red,green,blue);
    espLine(matrices,vb,x0,y1,z0,x0,y1,z1,red,green,blue);
    espLine(matrices,vb,x0,y0,z1,x1,y0,z1,red,green,blue);
    espLine(matrices,vb,x0,y0,z1,x0,y1,z1,red,green,blue);
   }else{
    double cx=(bb.minX+bb.maxX)*0.5D,cz=(bb.minZ+bb.maxZ)*0.5D;
    double head=bb.minY+(bb.maxY-bb.minY)*0.88D,neck=bb.minY+(bb.maxY-bb.minY)*0.76D;
    double chest=bb.minY+(bb.maxY-bb.minY)*0.57D,hip=bb.minY+(bb.maxY-bb.minY)*0.38D,feet=bb.minY+0.04D;
    double half=(bb.maxX-bb.minX)*0.48D;
    espLine(matrices,vb,cx,head,cz,cx,neck,cz,red,green,blue);
    espLine(matrices,vb,cx,neck,cz,cx,chest,cz,red,green,blue);
    espLine(matrices,vb,cx,chest,cz,cx-half,chest-half*0.15D,cz,red,green,blue);
    espLine(matrices,vb,cx,chest,cz,cx+half,chest-half*0.15D,cz,red,green,blue);
    espLine(matrices,vb,cx,chest,cz,cx,hip,cz,red,green,blue);
    espLine(matrices,vb,cx,hip,cz,cx-half*0.55D,feet,cz,red,green,blue);
    espLine(matrices,vb,cx,hip,cz,cx+half*0.55D,feet,cz,red,green,blue);
   }
   boolean tracer=item?PlutanaSettings.espItemTracers:
    (e instanceof PlayerEntity?PlutanaSettings.espPlayerTracers:PlutanaSettings.espMobTracers);
   if(tracer){
    double tx=(bb.minX+bb.maxX)*0.5D,ty=(bb.minY+bb.maxY)*0.5D,tz=(bb.minZ+bb.maxZ)*0.5D;
    espLine(matrices,vb,0.0D,0.0D,0.0D,tx,ty,tz,red,green,blue);
   }
  }
  buffers.finish(lines);
 }
 private static void espLine(MatrixStack m,com.mojang.blaze3d.vertex.IVertexBuilder b,double x1,double y1,double z1,double x2,double y2,double z2,float r,float g,float bl){
  net.minecraft.util.math.vector.Matrix4f mat=m.getLast().getMatrix();
  b.pos(mat,(float)x1,(float)y1,(float)z1).color(r,g,bl,0.95F).endVertex();
  b.pos(mat,(float)x2,(float)y2,(float)z2).color(r,g,bl,0.95F).endVertex();
 }
 public static void render(MatrixStack s){
  PlutanaSettings.load();Minecraft mc=Minecraft.getInstance();if(mc==null||mc.player==null||mc.world==null)return;
  updateNightLighting(mc);
  long tick=mc.player.ticksExisted;int scanInterval=PlutanaSettings.lowUpdateRate?12:4;if(lastEspTick<0||tick-lastEspTick>=scanInterval){updateEsp(mc);lastEspTick=tick;}if(mc.gameSettings.hideGUI)return;
  if((PlutanaSettings.targetInfo||PlutanaSettings.entityEsp&&PlutanaSettings.espOnlyTarget)&&(lastCacheTick<0||tick-lastCacheTick>=scanInterval)){updateTarget(mc);lastCacheTick=tick;}
  if(PlutanaSettings.cpsCounter)pollClicks(mc);else if(!LEFT_CLICKS.isEmpty()||!RIGHT_CLICKS.isEmpty()){LEFT_CLICKS.clear();RIGHT_CLICKS.clear();leftDown=false;rightDown=false;}
  fpsFrames++;long fpsNow=System.currentTimeMillis();if(fpsNow-fpsWindowStart>=1000L){fpsValue=fpsFrames;fpsFrames=0;fpsWindowStart=fpsNow;}
  int sw=mc.getMainWindow().getScaledWidth(),sh=mc.getMainWindow().getScaledHeight();
  if(PlutanaSettings.watermark){String brand="Plutana";int wx=PlutanaSettings.hudX("watermark",3),wy=PlutanaSettings.hudY("watermark",4);AbstractGui.fill(s,wx,wy,wx+mc.fontRenderer.getStringWidth(brand)+15,wy+20,0xB80A1019);AbstractGui.fill(s,wx,wy,wx+mc.fontRenderer.getStringWidth(brand)+15,wy+2,PlutanaSettings.accent());mc.fontRenderer.drawStringWithShadow(s,brand,wx+5,wy+6,WHITE);}
  int y=PlutanaSettings.hudY("status",30),statusX=PlutanaSettings.hudX("status",8);java.util.List<String> status=new java.util.ArrayList<String>();if(PlutanaSettings.showFps)status.add("FPS  "+fpsValue);if(PlutanaSettings.showMemory){Runtime rt=Runtime.getRuntime();status.add("MEM  "+((rt.totalMemory()-rt.freeMemory())/1048576L)+" / "+(rt.maxMemory()/1048576L)+" MB");}if(PlutanaSettings.showCoordinates){BlockPos p=mc.player.getPosition();status.add("XYZ  "+p.getX()+" "+p.getY()+" "+p.getZ());}
  if(!status.isEmpty()){if(PlutanaSettings.hudBackground)panel(s,mc,statusX,y,"STATUS",status.toArray(new String[0]));else for(String line:status){mc.fontRenderer.drawStringWithShadow(s,line,statusX,y,WHITE);y+=12;}}
  if(PlutanaSettings.keystrokes)drawKeys(s,mc,PlutanaSettings.hudX("keystrokes",8),PlutanaSettings.hudY("keystrokes",sh-108));
  if(PlutanaSettings.cpsCounter){String cps="LMB "+LEFT_CLICKS.size()+" CPS   RMB "+RIGHT_CLICKS.size()+" CPS";panel(s,mc,PlutanaSettings.hudX("cps",sw-mc.fontRenderer.getStringWidth(cps)-34),PlutanaSettings.hudY("cps",8),"INPUT",new String[]{cps});}
  if(PlutanaSettings.sessionTimer){long sec=(System.currentTimeMillis()-sessionStart)/1000L;String time=String.format(java.util.Locale.ROOT,"%02d:%02d:%02d",sec/3600,(sec/60)%60,sec%60);panel(s,mc,PlutanaSettings.hudX("session",sw-112),PlutanaSettings.hudY("session",sh-39),"SESSION",new String[]{time});}
  // Compact vertical equipment stack at the lower-left edge; hidden over inventories.
  if(PlutanaSettings.armorDisplay && !(mc.currentScreen instanceof net.minecraft.client.gui.screen.inventory.ContainerScreen)){
   java.util.List<ItemStack> equipment=new java.util.ArrayList<ItemStack>();
   // Held main-hand tool is first and appears only while it is actually held.
   ItemStack held=mc.player.getHeldItemMainhand();
   if(held!=null&&!held.isEmpty()&&held.isDamageable())equipment.add(held);
   // Armor inventory order is boots, leggings, chestplate, helmet.
   for(int armorIndex=3;armorIndex>=0;armorIndex--){
    ItemStack equipped=mc.player.inventory.armorInventory.get(armorIndex);
    if(equipped!=null&&!equipped.isEmpty())equipment.add(equipped);
   }
   ItemStack offhand=mc.player.getHeldItemOffhand();
   if(offhand!=null&&!offhand.isEmpty()&&offhand.isDamageable())equipment.add(offhand);
   int rowY=PlutanaSettings.hudY("armor",sh-12-equipment.size()*18),armorX=PlutanaSettings.hudX("armor",6);
   for(ItemStack item:equipment){drawEquipment(s,mc,item,armorX,rowY);rowY+=18;}
  }
  if(PlutanaSettings.targetInfo&&!cachedTarget.isEmpty())panel(s,mc,PlutanaSettings.hudX("target",(sw-190)/2),PlutanaSettings.hudY("target",sh-78),"TARGET",new String[]{cachedTarget});
  if(PlutanaSettings.waypointHud&&!PlutanaSettings.waypoints.isEmpty()){java.util.List<String> lines=new java.util.ArrayList<String>();int shown=0;for(PlutanaSettings.Waypoint wp:PlutanaSettings.waypoints){if(!wp.visible||shown>=4)continue;double dx=wp.x-mc.player.getPosX(),dy=wp.y-mc.player.getPosY(),dz=wp.z-mc.player.getPosZ();double dist=Math.sqrt(dx*dx+dy*dy+dz*dz);lines.add(wp.name+"  "+String.format(java.util.Locale.ROOT,"%.0fm",dist));shown++;}if(!lines.isEmpty())panel(s,mc,PlutanaSettings.hudX("waypoints",sw-190),PlutanaSettings.hudY("waypoints",38),"WAYPOINTS",lines.toArray(new String[0]));}
  if(PlutanaSettings.waypointBeacons&&tick-lastWaypointParticleTick>=12L){
   lastWaypointParticleTick=tick;int emitted=0;
   for(PlutanaSettings.Waypoint wp:PlutanaSettings.waypoints){if(!wp.visible||emitted>=8)continue;double bx=wp.x+0.5D,bz=wp.z+0.5D;if(mc.player.getDistanceSq(bx,wp.y,bz)>65536.0D)continue;
    int waypointColor=PlutanaSettings.rainbowWaypoint?PlutanaSettings.rainbowColor():wp.color;float cr=((waypointColor>>16)&255)/255.0F,cg=((waypointColor>>8)&255)/255.0F,cb=(waypointColor&255)/255.0F;
    for(int by=1;by<=32;by+=4){mc.world.addParticle(net.minecraft.particles.ParticleTypes.END_ROD,bx,wp.y+by,bz,0.0D,0.015D,0.0D);mc.world.addParticle(new net.minecraft.particles.RedstoneParticleData(cr,cg,cb,1.0F),bx,wp.y+by,bz,0.0D,0.0D,0.0D);}
    emitted++;
   }
  }
  if(PlutanaSettings.compassHud){float yaw=mc.player.rotationYaw%360.0F;if(yaw<0)yaw+=360.0F;String[] dirs={"S","SW","W","NW","N","NE","E","SE"};int index=Math.round(yaw/45.0F)%8;panel(s,mc,PlutanaSettings.hudX("compass",(sw-78)/2),PlutanaSettings.hudY("compass",8),"COMPASS",new String[]{dirs[index]+"  "+Math.round(yaw)+"°"});}
  if(PlutanaSettings.targetBlockInfo&&mc.objectMouseOver instanceof net.minecraft.util.math.BlockRayTraceResult){BlockPos bp=((net.minecraft.util.math.BlockRayTraceResult)mc.objectMouseOver).getPos();String block=mc.world.getBlockState(bp).getBlock().getTranslationKey();panel(s,mc,PlutanaSettings.hudX("block",(sw-190)/2),PlutanaSettings.hudY("block",sh-48),"BLOCK",new String[]{block+"  "+bp.getX()+" "+bp.getY()+" "+bp.getZ()});}
  if(PlutanaSettings.crosshairDot){int cx=sw/2,cy=sh/2;AbstractGui.fill(s,cx-1,cy-1,cx+2,cy+2,0xFFFFFFFF);}
  // No custom heart row is drawn; Minecraft's vanilla health HUD remains untouched.
 }
}
''', encoding="utf-8")


(pkg / "PlutanaReorganizeScreen.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.util.text.StringTextComponent;
import java.util.ArrayList;
import java.util.List;
public final class PlutanaReorganizeScreen extends Screen {
 private final Screen parent;
 private final List<Item> items=new ArrayList<Item>();
 private int dragging=-1,offX,offY;
 private static final class Item {String key,label;int x,y,w,h;Item(String k,String l,int x,int y,int w,int h){key=k;label=l;this.x=x;this.y=y;this.w=w;this.h=h;}}
 public PlutanaReorganizeScreen(Screen p){super(new StringTextComponent("Re organize screen"));parent=p;}
 @Override protected void init(){refreshItems();}
 private void add(String key,String label,boolean enabled,int dx,int dy,int w,int h){if(!enabled)return;items.add(new Item(key,label,PlutanaSettings.hudX(key,dx),PlutanaSettings.hudY(key,dy),w,h));}
 private void refreshItems(){
  items.clear();Minecraft mc=Minecraft.getInstance();if(mc==null)return;int sw=mc.getMainWindow().getScaledWidth(),sh=mc.getMainWindow().getScaledHeight();
  add("watermark","PLUTANA",PlutanaSettings.watermark,3,4,130,20);
  add("status","STATUS / FPS / XYZ",PlutanaSettings.showFps||PlutanaSettings.showMemory||PlutanaSettings.showCoordinates,8,30,150,44);
  add("keystrokes","KEYSTROKES",PlutanaSettings.keystrokes,8,sh-108,92,64);
  add("cps","CLICK COUNTER",PlutanaSettings.cpsCounter,sw-150,8,142,36);
  add("session","SESSION TIMER",PlutanaSettings.sessionTimer,sw-112,sh-39,108,34);
  add("armor","ARMOR / TOOL DURABILITY",PlutanaSettings.armorDisplay,6,sh-100,142,90);
  add("target","TARGET INFO",PlutanaSettings.targetInfo,(sw-190)/2,sh-78,190,38);
  add("waypoints","WAYPOINTS",PlutanaSettings.waypointHud,sw-190,38,190,64);
  add("compass","COMPASS",PlutanaSettings.compassHud,(sw-78)/2,8,78,34);
  add("block","TARGET BLOCK",PlutanaSettings.targetBlockInfo,(sw-190)/2,sh-48,190,38);
 }
 @Override public void render(MatrixStack m,int mx,int my,float pt){
  renderBackground(m);AbstractGui.fill(m,0,0,width,height,0x70030810);
  font.drawStringWithShadow(m,"RE ORGANIZE SCREEN",12,12,0xFFFFFFFF);
  font.drawStringWithShadow(m,"Drag each highlighted HUD item. Positions save automatically.",12,26,0xFFB8C4D4);
  AbstractGui.fill(m,width-112,8,width-8,30,0xFF252F3D);font.drawStringWithShadow(m,"BACK TO MENU",width-104,16,0xFFFFFFFF);
  for(Item it:items){int c=dragging>=0&&items.get(dragging)==it?0xCC8B6CFF:0xAA4B9DCE;AbstractGui.fill(m,it.x,it.y,it.x+it.w,it.y+it.h,0x553A4658);AbstractGui.fill(m,it.x,it.y,it.x+it.w,it.y+1,c);AbstractGui.fill(m,it.x,it.y+it.h-1,it.x+it.w,it.y+it.h,c);AbstractGui.fill(m,it.x,it.y,it.x+1,it.y+it.h,c);AbstractGui.fill(m,it.x+it.w-1,it.y,it.x+it.w,it.y+it.h,c);font.drawStringWithShadow(m,it.label,it.x+5,it.y+5,0xFFFFFFFF);}
  super.render(m,mx,my,pt);
 }
 @Override public boolean mouseClicked(double mx,double my,int b){
  if(b==0&&mx>=width-112&&mx<=width-8&&my>=8&&my<=30){minecraft.displayGuiScreen(parent);return true;}
  if(b==0){for(int i=items.size()-1;i>=0;i--){Item it=items.get(i);if(mx>=it.x&&mx<=it.x+it.w&&my>=it.y&&my<=it.y+it.h){dragging=i;offX=(int)mx-it.x;offY=(int)my-it.y;return true;}}}
  return super.mouseClicked(mx,my,b);
 }
 @Override public boolean mouseDragged(double mx,double my,int b,double dx,double dy){
  if(dragging>=0&&b==0){Item it=items.get(dragging);it.x=Math.max(0,Math.min(width-it.w,(int)mx-offX));it.y=Math.max(34,Math.min(height-it.h,(int)my-offY));PlutanaSettings.setHudPosition(it.key,it.x,it.y);return true;}
  return super.mouseDragged(mx,my,b,dx,dy);
 }
 @Override public boolean mouseReleased(double mx,double my,int b){if(b==0&&dragging>=0){dragging=-1;PlutanaSettings.save();return true;}return super.mouseReleased(mx,my,b);}
 @Override public boolean keyPressed(int key,int scan,int mods){if(key==256){PlutanaSettings.save();minecraft.displayGuiScreen(parent);return true;}return super.keyPressed(key,scan,mods);}
 @Override public boolean isPauseScreen(){return true;}
}
''', encoding="utf-8")

hud = locate("IngameGui")
h = add_import(hud.read_text(encoding="utf-8"), "com.plutana.client.PlutanaHooks")
render_pattern = r"(?:public|protected|private)\s+void\s+(?:render|renderIngameGui|func_238445_a_)\s*\(\s*MatrixStack\s+(\w+)[^)]*\)"
render_match = re.search(render_pattern, h, re.S)
if not render_match: raise SystemExit("Could not locate IngameGui MatrixStack render method; signatures: " + ", ".join(re.findall(r"void\s+\w+\s*\(\s*MatrixStack\s+\w+", h)))
stack_name = render_match.group(1)
_, _, cl = method_span(h, render_pattern, "IngameGui MatrixStack render method")
if "PlutanaHooks.render(" not in h: h = h[:cl] + "\n        PlutanaHooks.render(" + stack_name + ");\n" + h[cl:]
hud.write_text(h, encoding="utf-8")

renderer = locate("WorldRenderer")
r = add_import(renderer.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")

# The block-outline routine is identified by its parameter types. Its MCP
# method name changes between mapping snapshots, but the Entity/BlockPos/
# BlockState signature is stable for renderHitOutline.
method_pattern = r"(?:private|public|protected)\s+(?:static\s+)?void\s+\w+\s*\([^;{}]*\)"
candidates = []
for candidate in re.finditer(method_pattern, r, re.S):
    signature = candidate.group(0)
    if not all(t in signature for t in ("Entity", "BlockPos", "BlockState")):
        continue
    try:
        span = method_span(r, re.escape(signature), "WorldRenderer block-outline method")
    except SystemExit:
        continue
    _, body_open, body_close = span
    candidates.append((body_open, body_close))
if len(candidates) != 1:
    diagnostics = []
    for m in re.finditer(r"(?m)^\s*(?:(?:public|protected|private)\s+)?(?:static\s+)?[\w<>.?\[\]]+\s+\w+\s*\([^;{}]*\)", r):
        sig = m.group(0).strip()
        if any(t in sig for t in ("BlockPos", "Entity", "BlockState", "MatrixStack")):
            diagnostics.append(sig.replace("\n", " ")[:500])
    raise SystemExit("Expected one WorldRenderer block-outline method by Entity/BlockPos/BlockState signature, found " + str(len(candidates)) + ". Candidate signatures: " + " || ".join(diagnostics[:80]))
op, cl = candidates[0]
body = r[op + 1:cl]
signature = next((m.group(0) for m in re.finditer(method_pattern, r, re.S) if method_span(r, re.escape(m.group(0)), "WorldRenderer block-outline method")[0] == op), "")
entity_match = re.search(r"\bEntity\s+(\w+)", signature)
pos_match = re.search(r"\bBlockPos\s+(\w+)", signature)
if not entity_match or not pos_match:
    raise SystemExit("Could not identify camera Entity and BlockPos parameters for distance-aware block outline")
entity_name, outline_pos = entity_match.group(1), pos_match.group(1)
if "PlutanaSettings.worldVisualRange" not in body:
    body = "\n        PlutanaSettings.load();\n        if (!PlutanaSettings.blockOutlineEnabled) return;\n        if (" + entity_name + " != null && " + entity_name + ".getDistanceSq(" + outline_pos + ".getX()+0.5D," + outline_pos + ".getY()+0.5D," + outline_pos + ".getZ()+0.5D) > (double)PlutanaSettings.worldVisualRange*PlutanaSettings.worldVisualRange) return;\n" + body
try:
    body = replace_outline_call(body)
except SystemExit:
    print("WORLD_RENDERER_OUTLINE_BODY_BEGIN")
    print(body[:14000])
    print("WORLD_RENDERER_OUTLINE_BODY_END")
    raise
r = r[:op + 1] + body + r[cl:]

renderer.write_text(r, encoding="utf-8")

# X-ray is applied during chunk compilation, not only in the menu or HUD.
block_dispatcher = locate("BlockRendererDispatcher")
bd = add_import(block_dispatcher.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
xray_pattern = r"(?:public|protected)\s+boolean\s+\w+\s*\(\s*BlockState\s+(\w+)\s*,\s*BlockPos\s+(\w+)[^)]*\)"
xm = re.search(xray_pattern, bd, re.S)
if not xm:
    raise SystemExit("Could not locate BlockRendererDispatcher.renderBlock(BlockState, BlockPos, ...)")
state_name, xray_pos = xm.group(1), xm.group(2)
_, xray_open, xray_close = method_span(bd, xray_pattern, "BlockRendererDispatcher.renderBlock")
xray_body = bd[xray_open + 1:xray_close]
if "PlutanaSettings.worldVisualRange" not in xray_body:
    xray_body = "\n        PlutanaSettings.load();\n        net.minecraft.client.entity.player.ClientPlayerEntity plutanaXrayPlayer = net.minecraft.client.Minecraft.getInstance().player;\n        if (PlutanaSettings.xrayEnabled && (plutanaXrayPlayer == null || plutanaXrayPlayer.getDistanceSq(" + xray_pos + ".getX()+0.5D," + xray_pos + ".getY()+0.5D," + xray_pos + ".getZ()+0.5D) > (double)PlutanaSettings.worldVisualRange*PlutanaSettings.worldVisualRange || !PlutanaSettings.isXrayBlock(" + state_name + "))) return false;\n" + xray_body
    bd = bd[:xray_open + 1] + xray_body + bd[xray_close:]
block_dispatcher.write_text(bd, encoding="utf-8")

# The mapped 1.16.5 WorldRenderer entity pass has a different signature.
# Do not fail the entire client build on a guessed mapping signature. The ESP
# helper and entity selection remain available; render-pass integration is
# handled separately against the exact MCP source signature.
# Wire the visible INSERT shortcut to the actual global keyboard handler. No floating toggle is created.
keyboard = locate("KeyboardListener")
k = add_import(keyboard.read_text(encoding="utf-8"), "com.plutana.client.PlutanaScreen")
k = add_import(k, "net.minecraft.client.Minecraft")
k = add_import(k, "org.lwjgl.glfw.GLFW")
key_pattern = r"(?:public|protected)\s+void\s+onKeyEvent\s*\(\s*long\s+\w+\s*,\s*int\s+(\w+)\s*,\s*int\s+\w+\s*,\s*int\s+(\w+)[^)]*\)"
key_match = re.search(key_pattern, k, re.S)
if not key_match: raise SystemExit("Could not locate KeyboardListener.onKeyEvent(key, action, ...)")
key_name, action_name = key_match.group(1), key_match.group(2)
_, key_open, key_close = method_span(k, key_pattern, "KeyboardListener.onKeyEvent")
key_body = k[key_open + 1:key_close]
if "GLFW_KEY_INSERT" not in key_body:
    key_body = "\n        if (" + action_name + " == GLFW.GLFW_PRESS && " + key_name + " == GLFW.GLFW_KEY_INSERT) {\n            if (Minecraft.getInstance().currentScreen instanceof PlutanaScreen) {\n                Minecraft.getInstance().displayGuiScreen(null);\n            } else if (Minecraft.getInstance().currentScreen == null && Minecraft.getInstance().world != null && Minecraft.getInstance().player != null) {\n                Minecraft.getInstance().displayGuiScreen(new PlutanaScreen(null));\n            }\n        }\n" + key_body
    k = k[:key_open + 1] + key_body + k[key_close:]
keyboard.write_text(k, encoding="utf-8")
print("Patched standalone client: compact draggable menu, expanded visual settings, forest loading background, Insert shortcut.")


hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")


# Keep Minecraft's resource reload and replace only its drawing with a minimal loading bar.
# The progress value comes from Minecraft's real resource reload task.
loading = locate("ResourceLoadProgressGui")
loading_source = add_import(loading.read_text(encoding="utf-8"), "com.plutana.client.PlutanaLoadingScreen")
loading_pattern = r"(?:public|protected)\s+void\s+render\s*\(\s*MatrixStack\s+(\w+)[^)]*\)"
loading_match = re.search(loading_pattern, loading_source, re.S)
if not loading_match:
    raise SystemExit("Could not locate ResourceLoadProgressGui MatrixStack render method")
loading_stack = loading_match.group(1)
_, _, loading_close = method_span(loading_source, loading_pattern, "ResourceLoadProgressGui.render()")
if "PlutanaLoadingScreen.render(" not in loading_source:
    _, loading_open, loading_end = method_span(loading_source, loading_pattern, "ResourceLoadProgressGui.render()")
    # currentProgress is the smoothed value ResourceLoadProgressGui itself updates
    # from IAsyncReloader.getActualProgress() during its original render routine.
    # Inject after the vanilla routine so this frame's value is current.
    loading_source = loading_source[:loading_end] + "\n        PlutanaLoadingScreen.render(" + loading_stack + ", PlutanaLoadingScreen.progressFromScreen(this));\n    " + loading_source[loading_end:]
loading.write_text(loading_source, encoding="utf-8")

(pkg / "PlutanaLoadingScreen.java").write_text(r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;

/** Minimal resource loading screen: existing background plus a white progress bar. */
public final class PlutanaLoadingScreen {
    private PlutanaLoadingScreen() {}

    /** Read the actual smoothed reload-progress field used by Minecraft 1.16.5. */
    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            try {
                java.lang.reflect.Field field = type.getDeclaredField("currentProgress");
                if (field.getType() != Float.TYPE) return 0.0F;
                field.setAccessible(true);
                float progress = field.getFloat(screen);
                if (Float.isNaN(progress) || Float.isInfinite(progress)) return 0.0F;
                return Math.max(0.0F, Math.min(1.0F, progress));
            } catch (NoSuchFieldException ignored) {
                // Check the superclass; MCP 1.16.5 keeps this field on ResourceLoadProgressGui.
            } catch (Throwable inaccessible) {
                return 0.0F;
            }
        }
        return 0.0F;
    }

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();

        // Keep the checked-in forest artwork as the entire loading-screen background.
        try {
            mc.getTextureManager().bindTexture(new net.minecraft.util.ResourceLocation(
                "plutana_client", "textures/gui/loading_forest.png"));
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 512, 288, 512, 288);
        } catch (Throwable missingTexture) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050907);
        }

        // No panel, no track, no tinted backdrop: only the white progress fill.
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int barHeight = 3;
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * progress)));
        if (filled > 0) {
            AbstractGui.fill(matrices, left, top, left + filled, top + barHeight, 0xFFFFFFFF);
        }
    }
}
''', encoding="utf-8")
