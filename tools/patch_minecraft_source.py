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
        args[-4:] = ["PlutanaSettings.outlineRed()", "PlutanaSettings.outlineGreen()", "PlutanaSettings.outlineBlue()", "0.4F"]
        return body[:pos] + name + "(" + ", ".join(args) + ")" + body[end + 1:]
    raise SystemExit("Could not find the block-outline shape call to recolor")

pause = locate("IngameMenuScreen")
s = pause.read_text(encoding="utf-8")
s = add_import(s, "net.minecraft.client.gui.widget.button.Button")
s = add_import(s, "net.minecraft.util.text.StringTextComponent")
s = add_import(s, "com.plutana.client.PlutanaScreen")
if "new PlutanaScreen(this)" not in s:
    _, _, cl = method_span(s, r"(?:protected|public)\s+void\s+init\s*\(\s*\)", "IngameMenuScreen.init()")
    s = s[:cl] + """
        this.addButton(new Button(this.width / 2 - 100, this.height / 4 + 168, 200, 20,
                new StringTextComponent("Plutana Client"),
                button -> this.minecraft.displayGuiScreen(new PlutanaScreen(this))));
""" + s[cl:]
pause.write_text(s, encoding="utf-8")

pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)
# The build workflow copies the repository's existing PNG resource into the MCP
# source tree before this patch runs. Never convert or regenerate the background here.
forest_target = ROOT.parent / "resources" / "assets" / "plutana_client" / "textures" / "gui" / "loading_forest.png"
if not forest_target.is_file():
    raise SystemExit("Missing checked-in loading background PNG: " + str(forest_target))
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
    public static boolean entityEsp = false, espPlayers = true, espMobs = true;
    public static boolean watermark = false, keystrokes = false, cpsCounter = false;
    public static boolean sessionTimer = false, armorDisplay = false, targetInfo = false;
    public static boolean waypointHud = false, waypointSet = false, lowUpdateRate = false;
    public static boolean compassHud = false, targetBlockInfo = false;
    public static int waypointX = 0, waypointY = 0, waypointZ = 0;
    private static boolean loaded = false;
    private static final int[][] OUTLINE = {{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}};
    private static final int[][] ACCENT = {{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145},{245,247,250}};
    public static boolean rainbowAccent = false, espOnlyTarget = false;
    public static int customOutlineColor = 0;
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
            customOutlineColor = Integer.parseInt(p.getProperty("world.customOutlineColor", "0"));
            espOnlyTarget = Boolean.parseBoolean(p.getProperty("entity.onlyTarget", "false"));
            customAccentColor = Integer.parseInt(p.getProperty("visuals.customAccent", "0"));
            entityEsp = Boolean.parseBoolean(p.getProperty("entity.esp", "false"));
            espPlayers = Boolean.parseBoolean(p.getProperty("entity.players", "true"));
            espMobs = Boolean.parseBoolean(p.getProperty("entity.mobs", "true"));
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
            lowUpdateRate = Boolean.parseBoolean(p.getProperty("performance.lowUpdateRate", "false"));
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
        p.setProperty("world.customOutlineColor", Integer.toString(customOutlineColor));
        p.setProperty("entity.onlyTarget", Boolean.toString(espOnlyTarget));
        p.setProperty("visuals.customAccent", Integer.toString(customAccentColor));
        p.setProperty("entity.esp", Boolean.toString(entityEsp));
        p.setProperty("entity.players", Boolean.toString(espPlayers));
        p.setProperty("entity.mobs", Boolean.toString(espMobs));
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
        p.setProperty("performance.lowUpdateRate", Boolean.toString(lowUpdateRate));
        p.setProperty("hud.compass", Boolean.toString(compassHud));
        p.setProperty("hud.targetBlock", Boolean.toString(targetBlockInfo));
        Path path = Paths.get("config", "plutana-client.properties");
        try { Files.createDirectories(path.getParent()); try (OutputStream out = Files.newOutputStream(path)) { p.store(out, "Plutana Client settings"); } }
        catch (IOException ignored) {}
    }
    public static void resetVisuals() { showFps=false; showMemory=false; hudBackground=false; crosshairDot=false; showCoordinates=false; watermark=false; keystrokes=false; cpsCounter=false; sessionTimer=false; armorDisplay=false; targetInfo=false; compassHud=false; targetBlockInfo=false; waypointHud=false; entityEsp=false; espPlayers=true; espMobs=true; save(); }
    public static int[] outline() { if (customOutlineColor != 0) return new int[]{(customOutlineColor>>16)&255,(customOutlineColor>>8)&255,customOutlineColor&255}; return OUTLINE[Math.floorMod(outlineColorIndex, OUTLINE.length)]; }
    public static float outlineRed() { load(); return outline()[0] / 255.0F; }
    public static float outlineGreen() { load(); return outline()[1] / 255.0F; }
    public static float outlineBlue() { load(); return outline()[2] / 255.0F; }
    public static int accent() {
        if (rainbowAccent) { float hue=(System.currentTimeMillis()%6000L)/6000.0F; return 0xFF000000 | (java.awt.Color.HSBtoRGB(hue,0.78F,1.0F)&0xFFFFFF); }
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

(pkg / "PlutanaScreen.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.util.text.StringTextComponent;
import java.util.*;
public final class PlutanaScreen extends Screen {
 private final Screen parent;
 private int tab=0,scroll=0,max=0,x,y,w,h,top,bottom,offset,dragX,dragY,tabWidth;
 private boolean dragging=false,draggingWindow=false,pickerOpen=false,pickerOutline=false;
 private int pendingAccent=0;
 private final List<Row> rows=new ArrayList<Row>();
 private static int PURPLE=0xFF9B59E8; private static final int WHITE=0xFFF0F2F7,MUTED=0xFF8993A5,CARD=0x8C202A38;
 private static class Row {String n,d;int y;boolean toggle,on;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;}}
 public PlutanaScreen(Screen p){super(new StringTextComponent("Plutana"));parent=p;PlutanaSettings.load();}
 @Override protected void init(){w=Math.min(720,width-24);h=Math.min(410,height-24);x=(width-w)/2;y=(height-h)/2;top=y+96;bottom=y+h-44;tabWidth=Math.max(58,(w-176)/6);build();}
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r));}
 private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}
 private void build(){
  rows.clear();
  if(tab==0){
   t("Plutana watermark","Show the custom client brand tag",PlutanaSettings.watermark,()->PlutanaSettings.watermark=!PlutanaSettings.watermark);
   t("FPS readout","Show live frame rate in the Plutana status card",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);
   t("Memory readout","Show Java memory use in the Plutana status card",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);
   t("Coordinates readout","Show XYZ position in the status card",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);
   t("Panel backgrounds","Use dark custom backing panels for HUD text",PlutanaSettings.hudBackground,()->PlutanaSettings.hudBackground=!PlutanaSettings.hudBackground);
   t("Center dot","Show a custom center-screen dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);
   t("Keystrokes","Show live WASD and jump/sprint indicators",PlutanaSettings.keystrokes,()->PlutanaSettings.keystrokes=!PlutanaSettings.keystrokes);
   t("Click rate","Show live left/right clicks per second",PlutanaSettings.cpsCounter,()->PlutanaSettings.cpsCounter=!PlutanaSettings.cpsCounter);
   t("Session timer","Show time since this game session started",PlutanaSettings.sessionTimer,()->PlutanaSettings.sessionTimer=!PlutanaSettings.sessionTimer);
   t("Armor display","Show equipped armor durability",PlutanaSettings.armorDisplay,()->PlutanaSettings.armorDisplay=!PlutanaSettings.armorDisplay);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Direction compass","Show your facing direction",PlutanaSettings.compassHud,()->PlutanaSettings.compassHud=!PlutanaSettings.compassHud);
   t("Target block card","Show name and coordinates of the block you are looking at",PlutanaSettings.targetBlockInfo,()->PlutanaSettings.targetBlockInfo=!PlutanaSettings.targetBlockInfo);
   t("Rainbow accent","Animate the full interface through the color spectrum",PlutanaSettings.rainbowAccent,()->PlutanaSettings.rainbowAccent=!PlutanaSettings.rainbowAccent);
   a("Accent color: "+PlutanaSettings.accentName(),"Open the shared color wheel for the entire menu",()->{pickerOutline=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(PlutanaSettings.accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){
   t("Waypoint HUD","Show distance to your saved waypoint",PlutanaSettings.waypointHud,()->PlutanaSettings.waypointHud=!PlutanaSettings.waypointHud);
   a(PlutanaSettings.waypointSet?"Update waypoint here":"Set waypoint here","Save current XYZ here; open menu with NUMPAD 0, then click this row",()->{if(minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.waypointX=p.getX();PlutanaSettings.waypointY=p.getY();PlutanaSettings.waypointZ=p.getZ();PlutanaSettings.waypointSet=true;}});
   a("Clear waypoint","Remove the saved waypoint (no keybind assigned)",()->PlutanaSettings.waypointSet=false);
  } else if(tab==2){
   t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   a("Outline color: "+PlutanaSettings.outlineName(),"Open the same color wheel used for the block outline",()->{pickerOutline=true;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
  } else if(tab==3){
   t("Entity outlines","Enable local Plutana entity outlines",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
   t("Players","Include player entities in outlines",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Include living mobs in outlines",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Only current target","Outline only the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target card","Show target information while looking at an entity",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Target block card","Show block name and coordinates while aiming at a block",PlutanaSettings.targetBlockInfo,()->PlutanaSettings.targetBlockInfo=!PlutanaSettings.targetBlockInfo);
  } else if(tab==4){
   t("Low-update HUD","Refresh custom HUD data every 5 ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
   a("Lightweight HUD mode","Disable nonessential custom overlays",()->{PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.save();});
   a("Restore custom HUD","Enable all custom Plutana overlays",()->{PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
  } else {
   a("Reset custom HUD","Restore Plutana overlay defaults",()->PlutanaSettings.resetVisuals());
   a("Reset menu accent","Return the menu accent to clean monochrome white",()->{PlutanaSettings.accentColorIndex=5;PlutanaSettings.customAccentColor=0;PlutanaSettings.rainbowAccent=false;});
   a("Reset outline color","Return block outline color to sky blue",()->{PlutanaSettings.outlineColorIndex=0;PlutanaSettings.customOutlineColor=0;});
  }
  max=Math.max(0,rows.size()*54-(bottom-top));scroll=Math.max(0,Math.min(scroll,max));
 }
 private void save(){PlutanaSettings.save();build();}
 @Override public void render(MatrixStack m,int mx,int my,float pt){
  PURPLE=PlutanaSettings.accent();renderBackground(m);AbstractGui.fill(m,0,0,width,height,0x7705070C);AbstractGui.fill(m,x,y,x+w,y+h,0xE6090D14);AbstractGui.fill(m,x,y,x+w,y+3,PURPLE);AbstractGui.fill(m,x+1,y+4,x+w-1,y+46,0xF0141923);AbstractGui.fill(m,x+1,y+47,x+w-1,y+h-1,0xC80D121B);
  font.drawString(m,"PLUTANA",x+18,y+17,WHITE);font.drawString(m,"CLIENT",x+91,y+18,PURPLE);font.drawString(m,"MINECRAFT 1.16.5  /  CUSTOMIZATION",x+160,y+18,MUTED);renderProfile(m);
  String[] names={"HUD","WAYPOINTS","BLOCKS","ENTITY","PERFORMANCE","MISC"};
  for(int i=0;i<6;i++){int tx=x+16+i*tabWidth;int tw=Math.min(tabWidth-5,x+w-16-tx);AbstractGui.fill(m,tx,y+54,tx+tw,y+82,tab==i?PURPLE:0xFF1B2330);if(tab==i)AbstractGui.fill(m,tx+7,y+79,tx+tw-7,y+82,WHITE);font.drawString(m,names[i],tx+9,y+64,tab==i?WHITE:MUTED);}
  AbstractGui.fill(m,x+16,y+91,x+w-16,y+92,0xFF303744);AbstractGui.fill(m,x+16,top,x+w-16,bottom,0x9910141C);
  int scale=Math.max(1,minecraft.getMainWindow().getWidth()/Math.max(1,minecraft.getMainWindow().getScaledWidth()));int fbH=minecraft.getMainWindow().getHeight();
  RenderSystem.enableScissor((x+16)*scale,(fbH-bottom*scale),(w-32)*scale,(bottom-top)*scale);
  int ry=top+7-scroll;
  for(Row r:rows){r.y=ry;if(ry+46>=top&&ry<=bottom){AbstractGui.fill(m,x+22,ry,x+w-38,ry+46,mx>=x+162&&mx<=x+w-38&&my>=Math.max(ry,top)&&my<=Math.min(ry+46,bottom)?0xA83A4658:CARD);AbstractGui.fill(m,x+170,ry+45,x+w-46,ry+46,0x33FFFFFF);font.drawString(m,r.n,x+34,ry+10,WHITE);font.drawString(m,r.d,x+34,ry+25,MUTED);int sx=x+w-94;if(r.toggle){AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,r.on?PURPLE:0xFF343B48);AbstractGui.fill(m,r.on?sx+23:sx+3,ry+15,r.on?sx+39:sx+19,ry+29,r.on?PURPLE:0xFF8791A1);font.drawString(m,r.on?"ON":"OFF",sx-28,ry+18,r.on?PURPLE:MUTED);}else{AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,PURPLE);font.drawString(m,">",sx+17,ry+18,PURPLE);}}ry+=54;}
  RenderSystem.disableScissor();
  int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);AbstractGui.fill(m,bx,tt,bx+7,bb,0xFF252C38);AbstractGui.fill(m,bx-2,ty,bx+9,ty+thumb,PURPLE);font.drawString(m,"MENU: NUMPAD 0  •  WAYPOINT: CLICK SET HERE  •  AUTO-SAVED",x+166,y+h-25,MUTED);super.render(m,mx,my,pt);if(pickerOpen)renderColorPicker(m);
 }
 private void renderColorPicker(MatrixStack m){
  int px=(width-218)/2,py=(height-224)/2,cx=px+109,cy=py+103,r=58;
  AbstractGui.fill(m,px-3,py-3,px+221,py+227,0xFF070A10);AbstractGui.fill(m,px,py,px+218,py+224,0xFF171E2A);AbstractGui.fill(m,px,py,px+218,py+3,PlutanaSettings.accent());
  font.drawString(m,pickerOutline?"OUTLINE COLOR":"ACCENT COLOR",px+12,py+12,WHITE);AbstractGui.fill(m,px+193,py+8,px+209,py+24,0xFF343B48);font.drawString(m,"X",px+198,py+12,WHITE);
  for(int yy=-r;yy<=r;yy++)for(int xx=-r;xx<=r;xx++){double d=Math.sqrt(xx*xx+yy*yy);if(d<=r){float hue=(float)((Math.atan2(yy,xx)/(Math.PI*2)+1)%1);int color=java.awt.Color.HSBtoRGB(hue,(float)(d/r),1.0F)|0xFF000000;AbstractGui.fill(m,cx+xx,cy+yy,cx+xx+1,cy+yy+1,color);}}
  AbstractGui.fill(m,px+12,py+177,px+206,py+199,0xFF273140);AbstractGui.fill(m,px+14,py+179,px+36,py+197,0xFF000000|pendingAccent);font.drawString(m,String.format("#%06X",pendingAccent&0xFFFFFF),px+45,py+184,WHITE);
  AbstractGui.fill(m,px+138,py+204,px+206,py+221,PlutanaSettings.accent());font.drawString(m,"SAVE",px+160,py+208,WHITE);
 }
 private void chooseColor(double mx,double my){int cx=(width-218)/2+109,cy=(height-224)/2+103;double dx=mx-cx,dy=my-cy,d=Math.sqrt(dx*dx+dy*dy);if(d<=58){float hue=(float)((Math.atan2(dy,dx)/(Math.PI*2)+1)%1);pendingAccent=java.awt.Color.HSBtoRGB(hue,(float)(d/58),1.0F)&0xFFFFFF;}}
 @Override public boolean mouseClicked(double mx,double my,int b){if(b==0){if(pickerOpen){int px=(width-218)/2,py=(height-224)/2;if(mx>=px+192&&mx<=px+211&&my>=py+5&&my<=py+26){pickerOpen=false;return true;}if(mx>=px+136&&mx<=px+208&&my>=py+202&&my<=py+224){if(pickerOutline)PlutanaSettings.customOutlineColor=pendingAccent;else PlutanaSettings.customAccentColor=pendingAccent;PlutanaSettings.save();pickerOpen=false;build();return true;}chooseColor(mx,my);return true;}if(mx>=x&&mx<=x+w&&my>=y+4&&my<=y+44){draggingWindow=true;dragX=(int)mx-x;dragY=(int)my-y;return true;}for(int i=0;i<6;i++){int tx=x+156+i*tabWidth;int tw=Math.min(tabWidth-3,x+w-20-tx);if(mx>=tx&&mx<=tx+tw&&my>=y+52&&my<=y+79){tab=i;scroll=0;build();return true;}}int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);if(mx>=bx-5&&mx<=bx+12&&my>=tt&&my<=bb){dragging=true;offset=(int)my-ty;return true;}if(mx>=x+16&&mx<=x+w-16&&my>=top&&my<=bottom)for(Row r:rows)if(my>=r.y&&my<=r.y+46&&r.y+46>top&&r.y<bottom&&mx>=x+162&&mx<=x+w-38){r.run.run();save();return true;}}return super.mouseClicked(mx,my,b);}
 @Override public boolean mouseDragged(double mx,double my,int b,double dx,double dy){if(pickerOpen&&b==0){chooseColor(mx,my);return true;}if(draggingWindow&&b==0){x=Math.max(4,Math.min(width-w-4,(int)mx-dragX));y=Math.max(4,Math.min(height-h-4,(int)my-dragY));top=y+96;bottom=y+h-44;return true;}if(dragging&&b==0){int tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),travel=Math.max(1,th-thumb),pos=Math.max(0,Math.min(travel,(int)my-offset-tt));scroll=max*pos/travel;return true;}return super.mouseDragged(mx,my,b,dx,dy);}
 @Override public boolean mouseReleased(double x,double y,int b){if(b==0){dragging=false;draggingWindow=false;}return super.mouseReleased(x,y,b);}
 @Override public boolean mouseScrolled(double mx,double my,double d){if(mx>=x+156&&mx<=x+w-18&&my>=top&&my<=bottom){scroll=Math.max(0,Math.min(max,scroll-(int)Math.signum(d)*54));return true;}return super.mouseScrolled(mx,my,d);}
 @Override public boolean keyPressed(int k,int s,int m){if(k==256){if(pickerOpen){pickerOpen=false;return true;}minecraft.displayGuiScreen(parent);return true;}return super.keyPressed(k,s,m);}
 private void renderProfile(MatrixStack m){if(minecraft==null||minecraft.player==null)return;String username=minecraft.player.getName().getString();if(username==null||username.trim().isEmpty())username="Player";int px=x+w-146,py=y+5,pw=128,ph=38;AbstractGui.fill(m,px,py,px+pw,py+ph,0xFF202633);AbstractGui.fill(m,px,py,px+pw,py+1,0xFF394252);AbstractGui.fill(m,px,py,px+2,py+ph,PlutanaSettings.accent());int ax=px+7,ay=py+8;AbstractGui.fill(m,ax-2,ay-2,ax+32,ay+32,0xFF49305F);AbstractGui.fill(m,ax-1,ay-1,ax+31,ay+31,0xFF10151E);try{minecraft.getTextureManager().bindTexture(minecraft.player.getLocationSkin());AbstractGui.blit(m,ax,ay,30,30,8.0F,8.0F,8,8,64,64);AbstractGui.blit(m,ax,ay,30,30,40.0F,8.0F,8,8,64,64);}catch(Throwable ignored){AbstractGui.fill(m,ax,ay,ax+30,ay+30,0xFF6E4A91);font.drawString(m,username.substring(0,1).toUpperCase(java.util.Locale.ROOT),ax+11,ay+11,WHITE);}font.drawString(m,"PLAYER",px+45,py+8,MUTED);String shown=username;while(shown.length()>1&&font.getStringWidth(shown)>75)shown=shown.substring(0,shown.length()-1);if(!shown.equals(username))shown=shown.substring(0,Math.max(1,shown.length()-1))+"…";font.drawString(m,shown,px+45,py+20,WHITE);AbstractGui.fill(m,px+45,py+34,px+49,py+38,0xFF65C98B);font.drawString(m,"IN GAME",px+53,py+32,0xFF9CA6B5);}
 @Override public boolean isPauseScreen(){return false;}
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
 private static long sessionStart=System.currentTimeMillis(),lastCacheTick=-1L,lastEspTick=-1L,fpsWindowStart=System.currentTimeMillis();
 private static int fpsFrames=0,fpsValue=0;
 private static String cachedTarget="";
 private static final int WHITE=0xFFF1F3F7;
 private static void updateEsp(Minecraft mc){
  if(!PlutanaSettings.entityEsp){for(Map.Entry<Entity,Boolean> e:ESP_ORIGINAL.entrySet()){try{e.getKey().setGlowing(e.getValue());}catch(Throwable ignored){}}ESP_ORIGINAL.clear();return;}
  for(Entity e:mc.world.getAllEntities()){if(!(e instanceof LivingEntity)||e==mc.player)continue;boolean allowed=e instanceof PlayerEntity?PlutanaSettings.espPlayers:PlutanaSettings.espMobs;if(PlutanaSettings.espOnlyTarget && (!(mc.objectMouseOver instanceof EntityRayTraceResult) || ((EntityRayTraceResult)mc.objectMouseOver).getEntity()!=e)){Boolean old=ESP_ORIGINAL.remove(e);if(old!=null)e.setGlowing(old);continue;}if(!allowed){Boolean old=ESP_ORIGINAL.remove(e);if(old!=null)e.setGlowing(old);continue;}if(!ESP_ORIGINAL.containsKey(e))ESP_ORIGINAL.put(e,e.isGlowing());e.setGlowing(true);}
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
 private static void drawKeys(MatrixStack s,Minecraft mc,int x,int y){
  String[] names={"W","A","S","D"};boolean[] down={mc.gameSettings.keyBindForward.isKeyDown(),mc.gameSettings.keyBindLeft.isKeyDown(),mc.gameSettings.keyBindBack.isKeyDown(),mc.gameSettings.keyBindRight.isKeyDown()};int[] xs={22,0,22,44},ys={0,22,22,22};
  for(int i=0;i<4;i++){AbstractGui.fill(s,x+xs[i],y+ys[i],x+xs[i]+20,y+ys[i]+20,down[i]?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,names[i],x+xs[i]+7,y+ys[i]+6,WHITE);}
  boolean jump=mc.gameSettings.keyBindJump.isKeyDown(),sprint=mc.gameSettings.keyBindSprint.isKeyDown();AbstractGui.fill(s,x,y+44,x+42,y+62,jump?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,"JUMP",x+7,y+49,WHITE);AbstractGui.fill(s,x+45,y+44,x+90,y+62,sprint?PlutanaSettings.accent():0xB8202835);mc.fontRenderer.drawStringWithShadow(s,"SPRINT",x+50,y+49,WHITE);
 }
 private static void updateTarget(Minecraft mc){
  cachedTarget="";if(mc.objectMouseOver==null||mc.objectMouseOver.getType()!=RayTraceResult.Type.ENTITY||!(mc.objectMouseOver instanceof EntityRayTraceResult))return;Entity e=((EntityRayTraceResult)mc.objectMouseOver).getEntity();if(e==null)return;
  String n=e.getName().getString();if(e instanceof LivingEntity){LivingEntity le=(LivingEntity)e;n+="  "+String.format(java.util.Locale.ROOT,"%.1f/%.1f HP",le.getHealth(),le.getMaxHealth());}cachedTarget=n+"  "+String.format(java.util.Locale.ROOT,"%.1fm",mc.player.getDistance(e));
 }
 public static void render(MatrixStack s){
  PlutanaSettings.load();Minecraft mc=Minecraft.getInstance();if(mc==null||mc.player==null||mc.world==null)return;
  long tick=mc.player.ticksExisted;int scanInterval=PlutanaSettings.lowUpdateRate?5:1;if(lastEspTick<0||tick-lastEspTick>=scanInterval){updateEsp(mc);lastEspTick=tick;}if(mc.gameSettings.hideGUI)return;
  if(lastCacheTick<0||tick-lastCacheTick>=scanInterval){updateTarget(mc);lastCacheTick=tick;}pollClicks(mc);
  fpsFrames++;long fpsNow=System.currentTimeMillis();if(fpsNow-fpsWindowStart>=1000L){fpsValue=fpsFrames;fpsFrames=0;fpsWindowStart=fpsNow;}
  int sw=mc.getMainWindow().getScaledWidth(),sh=mc.getMainWindow().getScaledHeight();
  if(PlutanaSettings.watermark){String brand="PLUTANA / 1.16.5";AbstractGui.fill(s,3,4,mc.fontRenderer.getStringWidth(brand)+18,24,0xB80A1019);AbstractGui.fill(s,3,4,mc.fontRenderer.getStringWidth(brand)+18,6,PlutanaSettings.accent());mc.fontRenderer.drawStringWithShadow(s,brand,8,10,WHITE);}
  int y=30;java.util.List<String> status=new java.util.ArrayList<String>();if(PlutanaSettings.showFps)status.add("FPS  "+fpsValue);if(PlutanaSettings.showMemory){Runtime rt=Runtime.getRuntime();status.add("MEM  "+((rt.totalMemory()-rt.freeMemory())/1048576L)+" / "+(rt.maxMemory()/1048576L)+" MB");}if(PlutanaSettings.showCoordinates){BlockPos p=mc.player.getPosition();status.add("XYZ  "+p.getX()+" "+p.getY()+" "+p.getZ());}
  if(!status.isEmpty()){if(PlutanaSettings.hudBackground)panel(s,mc,8,y,"STATUS",status.toArray(new String[0]));else for(String line:status){mc.fontRenderer.drawStringWithShadow(s,line,8,y,WHITE);y+=12;}}
  if(PlutanaSettings.keystrokes)drawKeys(s,mc,8,sh-108);
  if(PlutanaSettings.cpsCounter){String cps="LMB "+LEFT_CLICKS.size()+" CPS   RMB "+RIGHT_CLICKS.size()+" CPS";panel(s,mc,sw-mc.fontRenderer.getStringWidth(cps)-34,8,"INPUT",new String[]{cps});}
  if(PlutanaSettings.sessionTimer){long sec=(System.currentTimeMillis()-sessionStart)/1000L;String time=String.format(java.util.Locale.ROOT,"%02d:%02d:%02d",sec/3600,(sec/60)%60,sec%60);panel(s,mc,sw-112,sh-39,"SESSION",new String[]{time});}
  if(PlutanaSettings.armorDisplay){java.util.List<String> a=new java.util.ArrayList<String>();for(ItemStack it:mc.player.inventory.armorInventory){if(it==null||it.isEmpty())a.add("--");else if(it.isDamageable())a.add(String.valueOf(it.getMaxDamage()-it.getDamage()));else a.add("OK");}panel(s,mc,8,sh-42,"ARMOR",new String[]{"H "+a.get(3)+" C "+a.get(2)+" L "+a.get(1)+" B "+a.get(0)});}
  if(PlutanaSettings.targetInfo&&!cachedTarget.isEmpty())panel(s,mc,(sw-190)/2,sh-78,"TARGET",new String[]{cachedTarget});
  if(PlutanaSettings.waypointHud&&PlutanaSettings.waypointSet){double dx=PlutanaSettings.waypointX-mc.player.getPosX(),dy=PlutanaSettings.waypointY-mc.player.getPosY(),dz=PlutanaSettings.waypointZ-mc.player.getPosZ();double dist=Math.sqrt(dx*dx+dy*dy+dz*dz);panel(s,mc,sw-150,38,"WAYPOINT",new String[]{String.format(java.util.Locale.ROOT,"%.1fm",dist),"XYZ "+PlutanaSettings.waypointX+" "+PlutanaSettings.waypointY+" "+PlutanaSettings.waypointZ});}
  if(PlutanaSettings.compassHud){float yaw=mc.player.rotationYaw%360.0F;if(yaw<0)yaw+=360.0F;String[] dirs={"S","SW","W","NW","N","NE","E","SE"};int index=Math.round(yaw/45.0F)%8;panel(s,mc,(sw-78)/2,8,"COMPASS",new String[]{dirs[index]+"  "+Math.round(yaw)+"°"});}
  if(PlutanaSettings.targetBlockInfo&&mc.objectMouseOver instanceof net.minecraft.util.math.BlockRayTraceResult){BlockPos bp=((net.minecraft.util.math.BlockRayTraceResult)mc.objectMouseOver).getPos();String block=mc.world.getBlockState(bp).getBlock().getTranslationKey();panel(s,mc,(sw-190)/2,sh-48,"BLOCK",new String[]{block+"  "+bp.getX()+" "+bp.getY()+" "+bp.getZ()});}
  if(PlutanaSettings.crosshairDot){int cx=sw/2,cy=sh/2;AbstractGui.fill(s,cx-1,cy-1,cx+2,cy+2,0xFFFFFFFF);}
 }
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
if "PlutanaSettings.blockOutlineEnabled" not in body:
    body = "\n        PlutanaSettings.load();\n        if (!PlutanaSettings.blockOutlineEnabled) return;\n" + body
try:
    body = replace_outline_call(body)
except SystemExit:
    print("WORLD_RENDERER_OUTLINE_BODY_BEGIN")
    print(body[:14000])
    print("WORLD_RENDERER_OUTLINE_BODY_END")
    raise
r = r[:op + 1] + body + r[cl:]
renderer.write_text(r, encoding="utf-8")
# Add the Numpad 0 shortcut to Minecraft keyboard input. No floating toggle is created.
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
if "GLFW_KEY_KP_0" not in key_body:
    key_body = "\n        if (" + action_name + " == GLFW.GLFW_PRESS && " + key_name + " == GLFW.GLFW_KEY_KP_0 && Minecraft.getInstance().currentScreen == null) {\n            Minecraft.getInstance().displayGuiScreen(new PlutanaScreen(null));\n        }\n" + key_body
    k = k[:key_open + 1] + key_body + k[key_close:]
keyboard.write_text(k, encoding="utf-8")
print("Patched standalone client: compact draggable menu, expanded visual settings, forest loading background, Numpad 0 shortcut.")


hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")


# Replace the resource-reload overlay with a branded Plutana loading panel.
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
    loading_source = loading_source[:loading_end] + "\n        PlutanaLoadingScreen.render(" + loading_stack + ", PlutanaLoadingScreen.progress(this));\n    " + loading_source[loading_end:]
loading.write_text(loading_source, encoding="utf-8")

(pkg / "PlutanaLoadingScreen.java").write_text(r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;

/** Plutana overlay rendered inside Minecraft 1.16.5 native resource reload. */
public final class PlutanaLoadingScreen {
    private static final int PURPLE = 0xFF9B59E8;
    private PlutanaLoadingScreen() {}

    /** Resolve the reload task without depending on MCP field names. */
    public static float progress(Object screen) {
        if (screen == null) return 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                try {
                    field.setAccessible(true);
                    Object value = field.get(screen);
                    if (value == null) continue;
                    for (java.lang.reflect.Method method : value.getClass().getMethods()) {
                        if ("getActualProgress".equals(method.getName()) && method.getParameterTypes().length == 0) {
                            Object result = method.invoke(value);
                            if (result instanceof Number) return Math.max(0.0F, Math.min(1.0F, ((Number) result).floatValue()));
                        }
                    }
                } catch (Throwable ignored) {}
            }
        }
        return 0.0F;
    }

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();
        int panelWidth = Math.min(420, Math.max(220, width - 24));
        int panelHeight = 112;
        int left = (width - panelWidth) / 2;
        int top = (height - panelHeight) / 2;
        int percent = Math.max(0, Math.min(100, Math.round(progress * 100.0F)));

        // Use the exact forest image supplied for this client, scaled to fill the screen.
        try {
            mc.getTextureManager().bindTexture(new net.minecraft.util.ResourceLocation("plutana_client", "textures/gui/loading_forest.png"));
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 512, 288, 512, 288);
        } catch (Throwable missingTexture) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050907);
        }
        // Opaque dark treatment keeps the centered loading panel legible.
        AbstractGui.fill(matrices, 0, 0, width, height, 0x5503080D);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + panelHeight, 0xFF101820);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + 3, PURPLE);
        AbstractGui.fill(matrices, left + 20, top + 22, left + 24, top + 50, PURPLE);

        int barLeft = left + 20;
        int barRight = left + panelWidth - 20;
        int barTop = top + 76;
        AbstractGui.fill(matrices, barLeft, barTop, barRight, barTop + 7, 0xFF303744);
        int filled = (barRight - barLeft) * percent / 100;
        if (filled > 0) AbstractGui.fill(matrices, barLeft, barTop, barLeft + filled, barTop + 7, PURPLE);

        // Draw the client title and loading status from the very first frame.
        // This overlay is called by Minecraft's own ResourceLoadProgressGui, so
        // textures, sounds, fonts and other assets continue loading in the same
        // vanilla reload task; the overlay never starts a second loader or waits.
        // If the font atlas is being replaced on this exact frame, skip only that
        // frame's text and retry next frame while the opaque background stays up.
        if (mc.fontRenderer != null) {
            try {
                mc.fontRenderer.drawStringWithShadow(matrices, "MOJANG STUDIOS", left + 20, top + 13, 0xFFFFFFFF);
                mc.fontRenderer.drawStringWithShadow(matrices, "PLUTANA", left + 34, top + 29, 0xFFFFFFFF);
                mc.fontRenderer.drawStringWithShadow(matrices, "MINECRAFT 1.16.5  /  CLIENT", left + 34, top + 45, 0xFFB7A0D2);
                mc.fontRenderer.drawStringWithShadow(matrices, "Loading Minecraft resources...", left + 20, top + 59, 0xFFE0E5ED);
                String value = percent + "%";
                mc.fontRenderer.drawStringWithShadow(matrices, value,
                        barRight - mc.fontRenderer.getStringWidth(value), top + 91, 0xFFB7A0D2);
            } catch (Throwable ignored) {
                // Font resources are mid-reload; retry on the next render tick.
            }
        }
    }
}
''', encoding="utf-8")
