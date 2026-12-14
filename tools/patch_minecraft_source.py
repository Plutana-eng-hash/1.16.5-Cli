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
    public static boolean entityEsp = false, espPlayers = true, espMobs = true;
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
            entityEsp = Boolean.parseBoolean(p.getProperty("entity.esp", "false"));
            espPlayers = Boolean.parseBoolean(p.getProperty("entity.players", "true"));
            espMobs = Boolean.parseBoolean(p.getProperty("entity.mobs", "true"));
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
        p.setProperty("entity.esp", Boolean.toString(entityEsp));
        p.setProperty("entity.players", Boolean.toString(espPlayers));
        p.setProperty("entity.mobs", Boolean.toString(espMobs));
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
        int[] c = ACCENT[Math.floorMod(accentColorIndex, ACCENT.length)];
        return 0xFF000000 | (c[0] << 16) | (c[1] << 8) | c[2];
    }
    public static String outlineName() {
        String[] n = {"Sky blue","Violet","Amber","Mint","White","Rose"};
        return n[Math.floorMod(outlineColorIndex, n.length)];
    }
    public static String accentName() {
        String[] n = {"Sky","Violet","Mint","Amber","Rose"};
        return n[Math.floorMod(accentColorIndex, n.length)];
    }
}
''', encoding="utf-8")

(pkg / "PlutanaScreen.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.util.text.StringTextComponent;
import java.util.*;
public final class PlutanaScreen extends Screen {
 private final Screen parent; private int tab=0,scroll=0,max=0,x,y,w,h,top,bottom,offset,dragX,dragY; private boolean dragging=false,draggingWindow=false;
 private final List<Row> rows=new ArrayList<Row>(); private static final int PURPLE=0xFF9B59E8,WHITE=0xFFF0F2F7,MUTED=0xFF8993A5,CARD=0xFF171D27;
 private static class Row {String n,d;int y;boolean toggle,on;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;}}
 public PlutanaScreen(Screen p){super(new StringTextComponent("Plutana"));parent=p;PlutanaSettings.load();}
 @Override protected void init(){w=Math.min(560,width-20);h=Math.min(360,height-20);x=(width-w)/2;y=(height-h)/2;top=y+96;bottom=y+h-44;build();}
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r));} private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}
 private void build(){rows.clear();if(tab==0){t("Auto jump","Automatically jump at ledges",minecraft.gameSettings.autoJump,()->{minecraft.gameSettings.autoJump=!minecraft.gameSettings.autoJump;});t("Smooth camera","Smooth camera movement",minecraft.gameSettings.smoothCamera,()->{minecraft.gameSettings.smoothCamera=!minecraft.gameSettings.smoothCamera;});t("Subtitles","Show sound direction captions",minecraft.gameSettings.showSubtitles,()->{minecraft.gameSettings.showSubtitles=!minecraft.gameSettings.showSubtitles;});t("View bobbing","Camera movement while walking",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("View bobbing","Camera movement while walking",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("Entity shadows","Toggle entity ground shadows",minecraft.gameSettings.entityShadows,()->minecraft.gameSettings.entityShadows=!minecraft.gameSettings.entityShadows);t("Smooth camera","Smooth camera movement",minecraft.gameSettings.smoothCamera,()->minecraft.gameSettings.smoothCamera=!minecraft.gameSettings.smoothCamera);t("FPS counter","Live frame rate",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);t("Memory meter","JVM memory usage",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);t("HUD background","Dark HUD backing",PlutanaSettings.hudBackground,()->PlutanaSettings.hudBackground=!PlutanaSettings.hudBackground);t("Crosshair dot","Center-screen dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);t("Coordinates","Player XYZ",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);a("Accent: "+PlutanaSettings.accentName(),"Cycle accent color",()->PlutanaSettings.accentColorIndex++);}
 else if(tab==1){t("Break particles","Minecraft block particles (global)",minecraft.gameSettings.particles!=net.minecraft.client.settings.ParticleStatus.MINIMAL,()->{minecraft.gameSettings.particles=minecraft.gameSettings.particles==net.minecraft.client.settings.ParticleStatus.MINIMAL?net.minecraft.client.settings.ParticleStatus.ALL:net.minecraft.client.settings.ParticleStatus.MINIMAL;});t("View bobbing","Camera movement while walking",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("Entity shadows","Toggle entity ground shadows",minecraft.gameSettings.entityShadows,()->minecraft.gameSettings.entityShadows=!minecraft.gameSettings.entityShadows);t("Smooth camera","Smooth camera movement",minecraft.gameSettings.smoothCamera,()->minecraft.gameSettings.smoothCamera=!minecraft.gameSettings.smoothCamera);t("Block outline","Targeted block highlight",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);a("Outline: "+PlutanaSettings.outlineName(),"Cycle outline color",()->PlutanaSettings.outlineColorIndex++);t("Entity ESP","Local glowing entity outlines",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);t("Players","Include other players",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);}
 else if(tab==2){t("Subtitles","Show sound direction captions",minecraft.gameSettings.showSubtitles,()->{minecraft.gameSettings.showSubtitles=!minecraft.gameSettings.showSubtitles;});t("Auto jump","Automatically jump at ledges",minecraft.gameSettings.autoJump,()->{minecraft.gameSettings.autoJump=!minecraft.gameSettings.autoJump;});t("View bobbing","Camera movement while walking",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("Entity shadows","Toggle entity ground shadows",minecraft.gameSettings.entityShadows,()->minecraft.gameSettings.entityShadows=!minecraft.gameSettings.entityShadows);t("FPS counter","Live frame rate",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);t("Memory meter","JVM memory usage",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);t("Coordinates","Player XYZ",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);t("Crosshair dot","Center-screen dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);}
 else if(tab==3){t("Entity shadows","Toggle entity ground shadows",minecraft.gameSettings.entityShadows,()->{minecraft.gameSettings.entityShadows=!minecraft.gameSettings.entityShadows;});t("Entity ESP","Highlight nearby living entities",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);t("Players","Highlight player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);t("Mobs","Highlight living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);}
 else if(tab==4){t("Smooth camera","Smooth camera movement",minecraft.gameSettings.smoothCamera,()->{minecraft.gameSettings.smoothCamera=!minecraft.gameSettings.smoothCamera;});t("View bobbing","Walking camera motion",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("Break/place particles","Block debris and placement particles",minecraft.gameSettings.particles!=net.minecraft.client.settings.ParticleStatus.MINIMAL,()->{minecraft.gameSettings.particles=minecraft.gameSettings.particles==net.minecraft.client.settings.ParticleStatus.MINIMAL?net.minecraft.client.settings.ParticleStatus.ALL:net.minecraft.client.settings.ParticleStatus.MINIMAL;});}
 else{t("Auto jump","Automatically jump at ledges",minecraft.gameSettings.autoJump,()->{minecraft.gameSettings.autoJump=!minecraft.gameSettings.autoJump;});t("Subtitles","Show sound direction captions",minecraft.gameSettings.showSubtitles,()->{minecraft.gameSettings.showSubtitles=!minecraft.gameSettings.showSubtitles;});t("View bobbing","Camera movement while walking",minecraft.gameSettings.viewBobbing,()->{minecraft.gameSettings.viewBobbing=!minecraft.gameSettings.viewBobbing;});t("Subtitles","Show sound direction captions",minecraft.gameSettings.showSubtitles,()->{minecraft.gameSettings.showSubtitles=!minecraft.gameSettings.showSubtitles;});t("Smooth camera","Smooth camera movement",minecraft.gameSettings.smoothCamera,()->minecraft.gameSettings.smoothCamera=!minecraft.gameSettings.smoothCamera);a("Brightness","Cycle world brightness",()->{double g=minecraft.gameSettings.gamma;minecraft.gameSettings.gamma=g<1.0F?1.0F:g<4.0F?4.0F:g<8.0F?8.0F:g<16.0F?16.0F:0.0F;});a("Field of view","Cycle FOV preset",()->{double f=minecraft.gameSettings.fov;minecraft.gameSettings.fov=f<80?80:f<100?100:f<110?110:70;});a("Reset visuals","Restore client HUD defaults",()->PlutanaSettings.resetVisuals());}
 max=Math.max(0,rows.size()*54-(bottom-top));scroll=Math.max(0,Math.min(scroll,max));}
 private void save(){PlutanaSettings.save();build();}
 @Override public void render(MatrixStack m,int mx,int my,float pt){renderBackground(m);AbstractGui.fill(m,0,0,width,height,0x9905070C);AbstractGui.fill(m,x,y,x+w,y+h,0xF00B0E14);AbstractGui.fill(m,x,y,x+w,y+3,PURPLE);AbstractGui.fill(m,x+1,y+4,x+148,y+h-1,0xF0141923);
 font.drawString(m,"PLUTANA",x+20,y+18,WHITE);font.drawString(m,"CLIENT",x+20,y+33,PURPLE);font.drawString(m,"CUSTOMIZATION",x+164,y+17,WHITE);font.drawString(m,"Visual controls / 1.16.5",x+164,y+32,MUTED);
 String[] names={"VISUALS","WORLD","HUD","ENTITY","ANIM","MISC"};for(int i=0;i<6;i++){int tx=x+156+i*65;AbstractGui.fill(m,tx,y+52,tx+61,y+79,tab==i?0xFF332347:0xFF191F2B);if(tab==i)AbstractGui.fill(m,tx,y+52,tx+3,y+79,PURPLE);font.drawString(m,names[i],tx+5,y+62,tab==i?WHITE:MUTED);}
 AbstractGui.fill(m,x+156,y+88,x+w-18,y+89,0xFF303744);AbstractGui.fill(m,x+156,top,x+w-18,bottom,0xB010141C);int ry=top+7-scroll;
 for(Row r:rows){r.y=ry;if(ry+46>=top&&ry<=bottom){AbstractGui.fill(m,x+162,ry,x+w-38,ry+46,mx>=x+162&&mx<=x+w-38&&my>=ry&&my<=ry+46?0xFF242B39:CARD);font.drawString(m,r.n,x+174,ry+10,WHITE);font.drawString(m,r.d,x+174,ry+25,MUTED);int sx=x+w-94;if(r.toggle){AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,r.on?0xFF55317B:0xFF343B48);AbstractGui.fill(m,r.on?sx+23:sx+3,ry+15,r.on?sx+39:sx+19,ry+29,r.on?PURPLE:0xFF8791A1);font.drawString(m,r.on?"ON":"OFF",sx-28,ry+18,r.on?PURPLE:MUTED);}else{AbstractGui.fill(m,sx,ry+12,sx+42,ry+32,0xFF342348);font.drawString(m,">",sx+17,ry+18,PURPLE);}}ry+=54;}
 int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);AbstractGui.fill(m,bx,tt,bx+7,bb,0xFF252C38);AbstractGui.fill(m,bx-2,ty,bx+9,ty+thumb,PURPLE);font.drawString(m,"DRAG BAR OR SCROLL WHEEL  •  AUTO-SAVED",x+166,y+h-25,MUTED);super.render(m,mx,my,pt);}
 @Override public boolean mouseClicked(double mx,double my,int b){if(b==0){if(mx>=x&&mx<=x+w&&my>=y+4&&my<=y+44){draggingWindow=true;dragX=(int)mx-x;dragY=(int)my-y;return true;}for(int i=0;i<6;i++){int tx=x+156+i*65;if(mx>=tx&&mx<=tx+61&&my>=y+52&&my<=y+79){tab=i;scroll=0;build();return true;}}int bx=x+w-28,tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),ty=tt+(max==0?0:(th-thumb)*scroll/max);if(mx>=bx-5&&mx<=bx+12&&my>=tt&&my<=bb){dragging=true;offset=(int)my-ty;return true;}for(Row r:rows)if(my>=r.y&&my<=r.y+46&&mx>=x+162&&mx<=x+w-38){r.run.run();save();return true;}}return super.mouseClicked(mx,my,b);}
 @Override public boolean mouseDragged(double mx,double my,int b,double dx,double dy){if(draggingWindow&&b==0){x=Math.max(4,Math.min(width-w-4,(int)mx-dragX));y=Math.max(4,Math.min(height-h-4,(int)my-dragY));top=y+96;bottom=y+h-44;return true;}if(dragging&&b==0){int tt=top+2,bb=bottom-2,th=bb-tt,thumb=max==0?th:Math.max(25,th*th/(th+max)),travel=Math.max(1,th-thumb),pos=Math.max(0,Math.min(travel,(int)my-offset-tt));scroll=max*pos/travel;return true;}return super.mouseDragged(mx,my,b,dx,dy);}
 @Override public boolean mouseReleased(double x,double y,int b){if(b==0){dragging=false;draggingWindow=false;}return super.mouseReleased(x,y,b);}
 @Override public boolean mouseScrolled(double x,double y,double d){scroll=Math.max(0,Math.min(max,scroll-(int)Math.signum(d)*54));return true;}
 @Override public boolean keyPressed(int k,int s,int m){if(k==256){minecraft.displayGuiScreen(parent);return true;}return super.keyPressed(k,s,m);}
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
        renderProfile(stack, mc);
    }

    /** Compact player identity card using the active Minecraft skin and username. */
    private static void renderProfile(MatrixStack stack, Minecraft mc) {
        String username = mc.player.getName().getString();
        if (username == null || username.trim().isEmpty()) username = "Player";
        int sw = mc.getMainWindow().getScaledWidth();
        int sh = mc.getMainWindow().getScaledHeight();
        int left = 12, bottom = sh - 12;
        int cardW = Math.min(190, Math.max(142, sw - 24));
        int top = bottom - 42;
        AbstractGui.fill(stack, left + 1, top + 1, left + cardW + 1, bottom + 1, 0x55000000);
        AbstractGui.fill(stack, left, top, left + cardW, bottom, 0xE90D1119);
        AbstractGui.fill(stack, left, top, left + 2, bottom, PlutanaSettings.accent());
        // Circular profile medallion behind the player's own Minecraft skin face.
        AbstractGui.fill(stack, left + 7, top + 5, left + 37, top + 35, 0xFF30213F);
        try {
            mc.getTextureManager().bindTexture(mc.player.getLocationSkin());
            AbstractGui.blit(stack, left + 10, top + 8, 8, 8, 24, 24, 64, 64);
            // Mask the four corners so the skin face reads as a circular avatar.
            AbstractGui.fill(stack, left + 10, top + 8, left + 16, top + 14, 0xFF30213F);
            AbstractGui.fill(stack, left + 28, top + 8, left + 34, top + 14, 0xFF30213F);
            AbstractGui.fill(stack, left + 10, top + 26, left + 16, top + 32, 0xFF30213F);
            AbstractGui.fill(stack, left + 28, top + 26, left + 34, top + 32, 0xFF30213F);
        } catch (Throwable ignored) {
            AbstractGui.fill(stack, left + 10, top + 8, left + 34, top + 32, 0xFF6E4A91);
            mc.fontRenderer.drawStringWithShadow(stack, username.substring(0, 1).toUpperCase(java.util.Locale.ROOT), left + 18, top + 16, 0xFFFFFFFF);
        }
        mc.fontRenderer.drawStringWithShadow(stack, username, left + 44, top + 9, 0xFFF3F4F7);
        mc.fontRenderer.drawStringWithShadow(stack, "MINECRAFT 1.16.5", left + 44, top + 23, 0xFF9CA6B5);
        AbstractGui.fill(stack, left + cardW - 13, top + 12, left + cardW - 9, top + 16, 0xFF65C98B);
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

        // Fully opaque, pixel-block dark forest backdrop.
        AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050907);
        AbstractGui.fill(matrices, 0, height / 2, width, height, 0xFF0A1510);
        for (int i = 0; i < 24; i++) {
            int base = (i * 97) % Math.max(1, width);
            int trunk = 9 + (i * 11) % 18;
            int crown = 42 + (i * 19) % Math.max(44, height / 2);
            int ground = height - 10 - (i * 13) % 35;
            int leaf = (i % 3 == 0) ? 0xFF10271A : 0xFF0B1D14;
            AbstractGui.fill(matrices, base, Math.max(0, ground - crown), base + trunk * 3, ground, leaf);
            AbstractGui.fill(matrices, base + trunk, Math.max(0, ground - crown - 18), base + trunk * 2, Math.max(0, ground - crown + 12), 0xFF142C1C);
            AbstractGui.fill(matrices, base + trunk, ground - 12, base + trunk * 2, ground, 0xFF241D15);
        }
        AbstractGui.fill(matrices, 0, height - 22, width, height, 0xFF08120E);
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
                mc.fontRenderer.drawStringWithShadow(matrices, "PLUTANA", left + 34, top + 22, 0xFFFFFFFF);
                mc.fontRenderer.drawStringWithShadow(matrices, "MINECRAFT 1.16.5  /  CLIENT", left + 34, top + 38, 0xFFB7A0D2);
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
