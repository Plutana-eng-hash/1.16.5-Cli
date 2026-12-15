#!/usr/bin/env python3
"""Apply Plutana's client customizations to generated Minecraft 1.16.5 sources."""
from pathlib import Path
import re
from PIL import Image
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
forest_source = Path(__file__).resolve().parents[1] / "assets" / "loading_forest.jpg"
forest_target = ROOT.parent / "resources" / "assets" / "plutana_client" / "textures" / "gui" / "loading_forest.png"
forest_target.parent.mkdir(parents=True, exist_ok=True)
if not forest_source.is_file():
    raise SystemExit("Missing source forest background: " + str(forest_source))
with Image.open(forest_source) as image:
    image.convert("RGB").save(forest_target, format="PNG", optimize=True)
with Image.open(forest_target) as image:
    if image.format != "PNG" or image.width < 2 or image.height < 2:
        raise SystemExit("Converted loading background is not a valid PNG")
(pkg / "PlutanaSettings.java").write_text(r'''package com.plutana.client;
import java.io.*;
import java.nio.file.*;
import java.util.Properties;

public final class PlutanaSettings {
    public static boolean blockOutlineEnabled = true;
    public static int outlineColorIndex = 0;
    public static boolean showCoordinates = true;
    public static boolean showFps = true;
    public static boolean showMemory = false;
    public static boolean crosshairDot = false;
    public static boolean hudBackground = true;
    public static int accentColorIndex = 1;
    public static int customAccentColor = 0;
    public static boolean entityEsp = false, espPlayers = true, espMobs = true;
    public static boolean watermark = true, keystrokes = true, cpsCounter = true;
    public static boolean sessionTimer = true, armorDisplay = true, targetInfo = true;
    public static boolean waypointHud = true, waypointSet = false, lowUpdateRate = false;
    public static int waypointX = 0, waypointY = 0, waypointZ = 0;
    private static boolean loaded = false;
    private static final int[][] OUTLINE = {{80,190,255},{180,110,255},{255,190,70},{100,230,150},{255,255,255},{255,100,130}};
    private static final int[][] ACCENT = {{80,190,255},{180,110,255},{100,220,160},{255,170,80},{245,105,145}};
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
            showCoordinates = Boolean.parseBoolean(p.getProperty("world.coordinates", "true"));
            showFps = Boolean.parseBoolean(p.getProperty("visuals.fps", "true"));
            showMemory = Boolean.parseBoolean(p.getProperty("visuals.memory", "false"));
            crosshairDot = Boolean.parseBoolean(p.getProperty("visuals.crosshairDot", "false"));
            hudBackground = Boolean.parseBoolean(p.getProperty("visuals.hudBackground", "true"));
            accentColorIndex = Integer.parseInt(p.getProperty("visuals.accentColor", "1"));
            customAccentColor = Integer.parseInt(p.getProperty("visuals.customAccent", "0"));
            entityEsp = Boolean.parseBoolean(p.getProperty("entity.esp", "false"));
            espPlayers = Boolean.parseBoolean(p.getProperty("entity.players", "true"));
            espMobs = Boolean.parseBoolean(p.getProperty("entity.mobs", "true"));
            watermark = Boolean.parseBoolean(p.getProperty("hud.watermark", "true"));
            keystrokes = Boolean.parseBoolean(p.getProperty("hud.keystrokes", "true"));
            cpsCounter = Boolean.parseBoolean(p.getProperty("hud.cps", "true"));
            sessionTimer = Boolean.parseBoolean(p.getProperty("hud.sessionTimer", "true"));
            armorDisplay = Boolean.parseBoolean(p.getProperty("hud.armor", "true"));
            targetInfo = Boolean.parseBoolean(p.getProperty("hud.targetInfo", "true"));
            waypointHud = Boolean.parseBoolean(p.getProperty("world.waypointHud", "true"));
            waypointSet = Boolean.parseBoolean(p.getProperty("world.waypointSet", "false"));
            waypointX = Integer.parseInt(p.getProperty("world.waypointX", "0"));
            waypointY = Integer.parseInt(p.getProperty("world.waypointY", "0"));
            waypointZ = Integer.parseInt(p.getProperty("world.waypointZ", "0"));
            lowUpdateRate = Boolean.parseBoolean(p.getProperty("performance.lowUpdateRate", "false"));
        } catch (Exception ignored) {}
    }
    public static void save() {
        Properties p = new Properties();
        p.setProperty("world.blockOutline", Boolean.toString(blockOutlineEnabled));
        p.setProperty("world.outlineColor", Integer.toString(outlineColorIndex));
        p.setProperty("world.coordinates", Boolean.toString(showCoordinates));
        p.setProperty("visuals.fps", Boolean.toString(showFps));
        p.setProperty("visuals.memory", Boolean.toString(showMemory));
        p.setProperty("visuals.crosshairDot", Boolean.toString(crosshairDot));
        p.setProperty("visuals.hudBackground", Boolean.toString(hudBackground));
        p.setProperty("visuals.accentColor", Integer.toString(accentColorIndex));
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
        Path path = Paths.get("config", "plutana-client.properties");
        try { Files.createDirectories(path.getParent()); try (OutputStream out = Files.newOutputStream(path)) { p.store(out, "Plutana Client settings"); } }
        catch (IOException ignored) {}
    }
    public static void resetVisuals() { showFps=true; showMemory=false; hudBackground=true; crosshairDot=false; showCoordinates=true; entityEsp=false; espPlayers=true; espMobs=true; save(); }
    public static int[] outline() { return OUTLINE[Math.floorMod(outlineColorIndex, OUTLINE.length)]; }
    public static float outlineRed() { load(); return outline()[0] / 255.0F; }
    public static float outlineGreen() { load(); return outline()[1] / 255.0F; }
    public static float outlineBlue() { load(); return outline()[2] / 255.0F; }
    public static int accent() {
        if (customAccentColor != 0) return 0xFF000000 | (customAccentColor & 0xFFFFFF);
        int[] c = ACCENT[Math.floorMod(accentColorIndex, ACCENT.length)];
        return 0xFF000000 | (c[0] << 16) | (c[1] << 8) | c[2];
    }
    public static String outlineName() {
        String[] n = {"Sky blue","Violet","Amber","Mint","White","Rose"};
        return n[Math.floorMod(outlineColorIndex, n.length)];
    }
    public static String accentName() {
        if (customAccentColor != 0) return String.format("#%06X", customAccentColor & 0xFFFFFF);
        String[] n = {"Sky","Violet","Mint","Amber","Rose"};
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
 private boolean dragging=false,draggingWindow=false,pickerOpen=false;
 private int pendingAccent=0;
 private final List<Row> rows=new ArrayList<Row>();
 private static int PURPLE=0xFF9B59E8; private static final int WHITE=0xFFF0F2F7,MUTED=0xFF8993A5,CARD=0xFF171D27;
 private static class Row {String n,d;int y;boolean toggle,on;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;}}
 public PlutanaScreen(Screen p){super(new StringTextComponent("Plutana"));parent=p;PlutanaSettings.load();}
 @Override protected void init(){w=Math.min(560,width-20);h=Math.min(360,height-20);x=(width-w)/2;y=(height-h)/2;top=y+96;bottom=y+h-44;tabWidth=Math.max(42,(w-176)/6);build();}
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r));}
 private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}
 private void build(){
  rows.clear();
  if(tab==0){
   t("Plutana watermark","Show the custom client brand tag",PlutanaSettings.watermark,()->PlutanaSettings.watermark=!PlutanaSettings.watermark);
   t("Keystrokes","Show live WASD and jump/sprint indicators",PlutanaSettings.keystrokes,()->PlutanaSettings.keystrokes=!PlutanaSettings.keystrokes);
   t("Click rate","Show live left/right clicks per second",PlutanaSettings.cpsCounter,()->PlutanaSettings.cpsCounter=!PlutanaSettings.cpsCounter);
   t("Session timer","Show time since this game session started",PlutanaSettings.sessionTimer,()->PlutanaSettings.sessionTimer=!PlutanaSettings.sessionTimer);
   t("Armor display","Show equipped armor durability",PlutanaSettings.armorDisplay,()->PlutanaSettings.armorDisplay=!PlutanaSettings.armorDisplay);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   a("Accent color: "+PlutanaSettings.accentName(),"Open the custom color wheel",()->{pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(PlutanaSettings.accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){
   t("Waypoint HUD","Show distance to your saved waypoint",PlutanaSettings.waypointHud,()->PlutanaSettings.waypointHud=!PlutanaSettings.waypointHud);
   a(PlutanaSettings.waypointSet?"Update waypoint here":"Set waypoint here","Save your current position as a Plutana waypoint",()->{if(minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.waypointX=p.getX();PlutanaSettings.waypointY=p.getY();PlutanaSettings.waypointZ=p.getZ();PlutanaSettings.waypointSet=true;}});
   a("Clear waypoint","Remove the saved waypoint",()->PlutanaSettings.waypointSet=false);
  } else if(tab==2){
   t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   a("Outline color: "+PlutanaSettings.outlineName(),"Cycle the Plutana block-outline color",()->PlutanaSettings.outlineColorIndex++);
  } else if(tab==3){
   t("Entity outlines","Enable local Plutana entity outlines",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
   t("Players","Include player entities in outlines",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Include living mobs in outlines",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Target card","Show target information while looking at an entity",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
  } else if(tab==4){
   t("Low-update HUD","Refresh custom HUD data every 5 ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
   a("Lightweight HUD mode","Disable nonessential custom overlays",()->{PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.save();});
   a("Restore custom HUD","Enable all custom Plutana overlays",()->{PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
  } else {
   a("Reset custom HUD","Restore Plutana overlay defaults",()->PlutanaSettings.resetVisuals());
   a("Reset menu accent","Return the menu accent to violet",()->{PlutanaSettings.accentColorIndex=1;PlutanaSettings.customAccentColor=0;});
   a("Reset outline color","Return block outline color to sky blue",()->PlutanaSettings.outlineColorIndex=0);
  }
  max=Math.max(0,rows.size()*54-(bottom-top));scroll=Math.max(0,Math.min(scroll,max));
 }
 private void save(){PlutanaSettings.save();build();}
 @Override public void render(MatrixStack m,int mx,int my,float pt){
  PURPLE=PlutanaSettings.accent();renderBackground(m);AbstractGui.fill(m,0,0,width,height,0x9905070C);AbstractGui.fill(m,x,y,x+w,y+h,0xF00B0E14);AbstractGui.fill(m,x,y,x+w,y+3,PURPLE);AbstractGui.fill(m,x+1,y+4,x+148,y+h-1,0xF0141923);
  font.drawString(m,"PLUTANA",x+20,y+18,WHITE);font.drawString(m,"CLIENT",x+20,y+33,PURPLE);font.drawString(m,"CUSTOMIZATION",x+164,y+17,WHITE);font.drawString(m,"Minecraft 1.16.5",x+164,y+32,MUTED);renderProfile(m);
  String[] names={"HUD","WAYPOINTS","BLOCKS","ENTITY","PERFORMANCE","MISC"};
  for(int i=0;i<6;i++){int tx=x+156+i*tabWidth;int tw=Math.min(tabWidth-3,x+w-20-tx);AbstractGui.fill(m,tx,y+52,tx+tw,y+79,tab==i?0xFF332347:0xFF191F2B);if(tab==i)AbstractGui.fill(m,tx,y+52,tx+3,y+79,PURPLE);font.drawString(m,names[i],tx+5,y+62,tab==i?WHITE:MUTED);}
  AbstractGui.fill(m,x+156,y+88,x+w-18,y+89,0xFF303744);AbstractGui.fill(m,x+156,top,x+w-18,bottom,0xFF10141C);
  int scale=Math.max(1,minecraft.getMainWindow().getWidth()/Math.max(1,minecraft.getMainWindow().getScaledWidth()));int fbH=minecraft.getMainWindow().getHeight();
  RenderSystem.enableScissor((x+156)*scale,(fbH-bottom*scale),(w-174)*scale,(bottom-top)*scale);
  int ry=top+7-scroll;
  for(Row r:rows){r.y=ry;if(ry+46>=top&&ry<=bottom){AbstractGui.fill(m,x+162,ry,x+w-38,ry+46,mx>=x+162&&mx<=x+w-38&&my>=Math.max(ry,top)&&my<=Math.min(ry+46,bottom)?0xFF242B39:CARD);font.drawString(m,r.n,x+174,ry+10,WHITE);font.drawString(m,r.d,x+174,ry+25,MUTED);int sx=x+w-94;if(r.toggle){AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,r.on?0xFF55317B:0xFF343B48);AbstractGui.fill(m,r.on?sx+23:sx+3,ry+15,r.on?sx+39:sx+19,ry+29,r.on?PURPLE:0xFF8791A1);font.drawString(m,r.on?"ON":"OFF",sx-28,ry+18,r.on?PURPLE:MUTED);}else{AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,0xFF342348);font.drawString(m,">",sx+17,ry+18,PURPLE);}}ry+=54;}
  RenderSystem.disableScissor();
  if(pickerOpen) renderColorPicker(m);
  int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);AbstractGui.fill(m,bx,tt,bx+7,bb,0xFF252C38);AbstractGui.fill(m,bx-2,ty,bx+9,ty+thumb,PURPLE);font.drawString(m,"DRAG BAR OR SCROLL WHEEL  •  AUTO-SAVED",x+166,y+h-25,MUTED);super.render(m,mx,my,pt);
 }
 private void renderColorPicker(MatrixStack m){
  int px=(width-218)/2,py=(height-224)/2,cx=px+109,cy=py+103,r=58;
  AbstractGui.fill(m,px-3,py-3,px+221,py+227,0xFF070A10);AbstractGui.fill(m,px,py,px+218,py+224,0xFF171E2A);AbstractGui.fill(m,px,py,px+218,py+3,PlutanaSettings.accent());
  font.drawString(m,"ACCENT COLOR",px+12,py+12,WHITE);AbstractGui.fill(m,px+193,py+8,px+209,py+24,0xFF343B48);font.drawString(m,"X",px+198,py+12,WHITE);
  for(int yy=-r;yy<=r;yy++)for(int xx=-r;xx<=r;xx++){double d=Math.sqrt(xx*xx+yy*yy);if(d<=r){float hue=(float)((Math.atan2(yy,xx)/(Math.PI*2)+1)%1);int color=java.awt.Color.HSBtoRGB(hue,(float)(d/r),1.0F)|0xFF000000;AbstractGui.fill(m,cx+xx,cy+yy,cx+xx+1,cy+yy+1,color);}}
  AbstractGui.fill(m,px+12,py+177,px+206,py+199,0xFF273140);AbstractGui.fill(m,px+14,py+179,px+36,py+197,0xFF000000|pendingAccent);font.drawString(m,String.format("#%06X",pendingAccent&0xFFFFFF),px+45,py+184,WHITE);
  AbstractGui.fill(m,px+138,py+204,px+206,py+221,PlutanaSettings.accent());font.drawString(m,"SAVE",px+160,py+208,WHITE);
 }
 private void chooseColor(double mx,double my){int cx=(width-218)/2+109,cy=(height-224)/2+103;double dx=mx-cx,dy=my-cy,d=Math.sqrt(dx*dx+dy*dy);if(d<=58){float hue=(float)((Math.atan2(dy,dx)/(Math.PI*2)+1)%1);pendingAccent=java.awt.Color.HSBtoRGB(hue,(float)(d/58),1.0F)&0xFFFFFF;}}
 @Override public boolean mouseClicked(double mx,double my,int b){if(b==0){if(pickerOpen){int px=(width-218)/2,py=(height-224)/2;if(mx>=px+192&&mx<=px+211&&my>=py+5&&my<=py+26){pickerOpen=false;return true;}if(mx>=px+136&&mx<=px+208&&my>=py+202&&my<=py+224){PlutanaSettings.customAccentColor=pendingAccent;PlutanaSettings.save();pickerOpen=false;build();return true;}chooseColor(mx,my);return true;}if(mx>=x&&mx<=x+w&&my>=y+4&&my<=y+44){draggingWindow=true;dragX=(int)mx-x;dragY=(int)my-y;return true;}for(int i=0;i<6;i++){int tx=x+156+i*tabWidth;int tw=Math.min(tabWidth-3,x+w-20-tx);if(mx>=tx&&mx<=tx+tw&&my>=y+52&&my<=y+79){tab=i;scroll=0;build();return true;}}int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);if(mx>=bx-5&&mx<=bx+12&&my>=tt&&my<=bb){dragging=true;offset=(int)my-ty;return true;}if(mx>=x+156&&mx<=x+w-18&&my>=top&&my<=bottom)for(Row r:rows)if(my>=r.y&&my<=r.y+46&&r.y+46>top&&r.y<bottom&&mx>=x+162&&mx<=x+w-38){r.run.run();save();return true;}}return super.mouseClicked(mx,my,b);}
 @Override public boolean mouseDragged(double mx,double my,int b,double dx,double dy){if(pickerOpen&&b==0){chooseColor(mx,my);return true;}if(draggingWindow&&b==0){x=Math.max(4,Math.min(width-w-4,(int)mx-dragX));y=Math.max(4,Math.min(height-h-4,(int)my-dragY));top=y+96;bottom=y+h-44;return true;}if(dragging&&b==0){int tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),travel=Math.max(1,th-thumb),pos=Math.max(0,Math.min(travel,(int)my-offset-tt));scroll=max*pos/travel;return true;}return super.mouseDragged(mx,my,b,dx,dy);}
 @Override public boolean mouseReleased(double x,double y,int b){if(b==0){dragging=false;draggingWindow=false;}return super.mouseReleased(x,y,b);}
 @Override public boolean mouseScrolled(double mx,double my,double d){if(mx>=x+156&&mx<=x+w-18&&my>=top&&my<=bottom){scroll=Math.max(0,Math.min(max,scroll-(int)Math.signum(d)*54));return true;}return super.mouseScrolled(mx,my,d);}
 @Override public boolean keyPressed(int k,int s,int m){if(k==256){if(pickerOpen){pickerOpen=false;return true;}minecraft.displayGuiScreen(parent);return true;}return super.keyPressed(k,s,m);}
 private void renderProfile(MatrixStack m){if(minecraft==null||minecraft.player==null)return;String username=minecraft.player.getName().getString();if(username==null||username.trim().isEmpty())username="Player";int px=x+10,py=y+h-61,pw=128,ph=48;AbstractGui.fill(m,px,py,px+pw,py+ph,0xFF202633);AbstractGui.fill(m,px,py,px+pw,py+1,0xFF394252);AbstractGui.fill(m,px,py,px+2,py+ph,PlutanaSettings.accent());int ax=px+7,ay=py+8;AbstractGui.fill(m,ax-2,ay-2,ax+32,ay+32,0xFF49305F);AbstractGui.fill(m,ax-1,ay-1,ax+31,ay+31,0xFF10151E);try{minecraft.getTextureManager().bindTexture(minecraft.player.getLocationSkin());AbstractGui.blit(m,ax,ay,30,30,8.0F,8.0F,8,8,64,64);AbstractGui.blit(m,ax,ay,30,30,40.0F,8.0F,8,8,64,64);}catch(Throwable ignored){AbstractGui.fill(m,ax,ay,ax+30,ay+30,0xFF6E4A91);font.drawString(m,username.substring(0,1).toUpperCase(java.util.Locale.ROOT),ax+11,ay+11,WHITE);}font.drawString(m,"PLAYER",px+45,py+8,MUTED);String shown=username;while(shown.length()>1&&font.getStringWidth(shown)>75)shown=shown.substring(0,shown.length()-1);if(!shown.equals(username))shown=shown.substring(0,Math.max(1,shown.length()-1))+"…";font.drawString(m,shown,px+45,py+20,WHITE);AbstractGui.fill(m,px+45,py+34,px+49,py+38,0xFF65C98B);font.drawString(m,"IN GAME",px+53,py+32,0xFF9CA6B5);}
 @Override public boolean isPauseScreen(){return false;}
}
''', encoding="utf-8")

(pkg / "PlutanaHooks.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.math.BlockPos;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import java.util.Map;
import java.util.WeakHashMap;

public final class PlutanaHooks {
    private PlutanaHooks() {}
    private static final Map<Entity, Boolean> ESP_ORIGINAL = new WeakHashMap<Entity, Boolean>();
    private static void updateEsp(Minecraft mc) {
        if (!PlutanaSettings.entityEsp) { for (Map.Entry<Entity, Boolean> e : ESP_ORIGINAL.entrySet()) { try { e.getKey().setGlowing(e.getValue()); } catch (Exception ignored) {} } ESP_ORIGINAL.clear(); return; }
        for (Entity entity : mc.world.getAllEntities()) {
            if (!(entity instanceof LivingEntity) || entity == mc.player) continue;
            boolean allowed = entity instanceof PlayerEntity ? PlutanaSettings.espPlayers : PlutanaSettings.espMobs;
            if (!allowed) { Boolean old=ESP_ORIGINAL.remove(entity); if(old!=null) entity.setGlowing(old); continue; }
            if (!ESP_ORIGINAL.containsKey(entity)) ESP_ORIGINAL.put(entity,entity.isGlowing());
            entity.setGlowing(true);
        }
    }
    private static String fpsText(Minecraft mc) {
        String[] fields = {"fpsString", "fpsDebugString", "debugFPSString", "debugFPS", "fps"};
        for (String name : fields) {
            try {
                java.lang.reflect.Field f = Minecraft.class.getDeclaredField(name);
                f.setAccessible(true);
                Object value = f.get(java.lang.reflect.Modifier.isStatic(f.getModifiers()) ? null : mc);
                if (value != null) return String.valueOf(value);
            } catch (Exception ignored) {}
        }
        return "n/a";
    }
    public static void render(MatrixStack stack) {
        PlutanaSettings.load();
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.player == null || mc.world == null) return;
        updateEsp(mc);
        if (mc.gameSettings.hideGUI) return;
        int x = 8, y = 8;
        int lines = (PlutanaSettings.showFps ? 1 : 0) + (PlutanaSettings.showMemory ? 1 : 0) + (PlutanaSettings.showCoordinates ? 1 : 0);
        if (lines > 0) {
            if (PlutanaSettings.hudBackground) AbstractGui.fill(stack,x-4,y-4,x+150,y+lines*12+2,0x900B1018);
            if (PlutanaSettings.showFps) {
                mc.fontRenderer.drawStringWithShadow(stack,"FPS  " + fpsText(mc),x,y,PlutanaSettings.accent()); y += 12;
            }
            if (PlutanaSettings.showMemory) {
                Runtime rt = Runtime.getRuntime();
                long used = (rt.totalMemory()-rt.freeMemory())/1048576L, total = rt.maxMemory()/1048576L;
                mc.fontRenderer.drawStringWithShadow(stack,"MEM  " + used + " / " + total + " MB",x,y,0xFFE4EAF2); y += 12;
            }
            if (PlutanaSettings.showCoordinates) {
                BlockPos pos = mc.player.getPosition();
                mc.fontRenderer.drawStringWithShadow(stack,"XYZ  " + pos.getX() + "  " + pos.getY() + "  " + pos.getZ(),x,y,0xFFE4EAF2);
            }
        }
        if (PlutanaSettings.crosshairDot) {
            int cx = mc.getMainWindow().getScaledWidth()/2, cy = mc.getMainWindow().getScaledHeight()/2;
            AbstractGui.fill(stack,cx-1,cy-1,cx+2,cy+2,0xFFFFFFFF);
        }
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
            mc.getTextureManager().bindTexture(new net.minecraft.util.ResourceLocation("plutana_client", "textures/gui/loading_forest.jpg"));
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
