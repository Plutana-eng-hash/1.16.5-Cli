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
    public static int accentColorIndex = 0;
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
            accentColorIndex = Integer.parseInt(p.getProperty("visuals.accentColor", "0"));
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
        Path path = Paths.get("config", "plutana-client.properties");
        try { Files.createDirectories(path.getParent()); try (OutputStream out = Files.newOutputStream(path)) { p.store(out, "Plutana Client settings"); } }
        catch (IOException ignored) {}
    }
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
import net.minecraft.client.gui.widget.button.Button;
import net.minecraft.util.text.StringTextComponent;

public final class PlutanaScreen extends Screen {
    private final Screen parent;
    private final boolean worldTab;
    private int panelX, panelY, panelW, panelH;
    public PlutanaScreen(Screen parent) { this(parent, false); }
    private PlutanaScreen(Screen parent, boolean worldTab) {
        super(new StringTextComponent("Plutana Client"));
        this.parent = parent; this.worldTab = worldTab; PlutanaSettings.load();
    }
    @Override protected void init() {
        panelW = Math.min(560, this.width - 20); panelH = Math.min(350, this.height - 20);
        panelX = (this.width - panelW) / 2; panelY = (this.height - panelH) / 2;
        this.addButton(new Button(panelX + 16, panelY + 55, 110, 20, new StringTextComponent("Visuals"),
                b -> this.minecraft.displayGuiScreen(new PlutanaScreen(parent, false))));
        this.addButton(new Button(panelX + 132, panelY + 55, 110, 20, new StringTextComponent("World"),
                b -> this.minecraft.displayGuiScreen(new PlutanaScreen(parent, true))));
        int x = panelX + 18, y = panelY + 96, w = panelW - 36;
        if (!worldTab) {
            addToggle(x,y,w,"FPS counter",() -> PlutanaSettings.showFps = !PlutanaSettings.showFps,PlutanaSettings.showFps);
            addToggle(x,y+34,w,"Memory meter",() -> PlutanaSettings.showMemory = !PlutanaSettings.showMemory,PlutanaSettings.showMemory);
            addToggle(x,y+68,w,"HUD background",() -> PlutanaSettings.hudBackground = !PlutanaSettings.hudBackground,PlutanaSettings.hudBackground);
            addToggle(x,y+102,w,"Crosshair dot",() -> PlutanaSettings.crosshairDot = !PlutanaSettings.crosshairDot,PlutanaSettings.crosshairDot);
            this.addButton(new Button(x,y+136,w,20,new StringTextComponent("Accent color: " + PlutanaSettings.accentName() + "  >"),
                b -> { PlutanaSettings.accentColorIndex++; PlutanaSettings.save(); this.minecraft.displayGuiScreen(new PlutanaScreen(parent,false)); }));
        } else {
            addToggle(x,y,w,"Block highlight outline",() -> PlutanaSettings.blockOutlineEnabled = !PlutanaSettings.blockOutlineEnabled,PlutanaSettings.blockOutlineEnabled);
            this.addButton(new Button(x,y+34,w,20,new StringTextComponent("Outline color: " + PlutanaSettings.outlineName() + "  >"),
                b -> { PlutanaSettings.outlineColorIndex++; PlutanaSettings.save(); this.minecraft.displayGuiScreen(new PlutanaScreen(parent,true)); }));
            addToggle(x,y+68,w,"Block coordinates in HUD",() -> PlutanaSettings.showCoordinates = !PlutanaSettings.showCoordinates,PlutanaSettings.showCoordinates);
        }
        this.addButton(new Button(panelX + panelW - 116,panelY + panelH - 32,100,20,new StringTextComponent("Done"),
                b -> this.minecraft.displayGuiScreen(parent)));
    }
    private void addToggle(int x,int y,int width,String name,Runnable action,boolean enabled) {
        this.addButton(new Button(x,y,width,20,new StringTextComponent(name + ": " + (enabled ? "ON" : "OFF")),
            b -> { action.run(); PlutanaSettings.save(); this.minecraft.displayGuiScreen(new PlutanaScreen(parent,worldTab)); }));
    }
    @Override public void render(MatrixStack stack,int mouseX,int mouseY,float partialTicks) {
        this.renderBackground(stack);
        AbstractGui.fill(stack,panelX,panelY,panelX+panelW,panelY+panelH,0xF0141820);
        AbstractGui.fill(stack,panelX,panelY,panelX+panelW,panelY+3,PlutanaSettings.accent());
        AbstractGui.fill(stack,panelX+8,panelY+8,panelX+116,panelY+panelH-8,0xF0191F29);
        this.font.drawStringWithShadow(stack,"PLUTANA",panelX+20,panelY+18,0xFFFFFFFF);
        this.font.drawStringWithShadow(stack,"CLIENT SETTINGS",panelX+20,panelY+32,0xFF8795A8);
        this.font.drawStringWithShadow(stack,"CUSTOMIZATION",panelX+138,panelY+18,0xFFFFFFFF);
        this.font.drawStringWithShadow(stack,"Visual options only - no gameplay advantages",panelX+138,panelY+32,0xFF8795A8);
        this.font.drawStringWithShadow(stack,worldTab ? "WORLD CUSTOMIZATION" : "HUD & DISPLAY",panelX+20,panelY+88,PlutanaSettings.accent());
        this.font.drawStringWithShadow(stack,"Settings save automatically",panelX+20,panelY+panelH-22,0xFF7D8A9B);
        super.render(stack,mouseX,mouseY,partialTicks);
    }
    @Override public boolean isPauseScreen() { return false; }
}
''', encoding="utf-8")

(pkg / "PlutanaHooks.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.math.BlockPos;

public final class PlutanaHooks {
    private PlutanaHooks() {}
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
        if (mc == null || mc.player == null || mc.world == null || mc.gameSettings.hideGUI) return;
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
print("Patched IngameMenuScreen, IngameGui, WorldRenderer, and added Plutana client screens/settings plus draggable purple floating button.")


(pkg / "PlutanaFloatingButton.java").write_text(r'''package com.plutana.client;
import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.util.text.StringTextComponent;
import org.lwjgl.glfw.GLFW;
import java.nio.DoubleBuffer;
import org.lwjgl.BufferUtils;

/** Small draggable purple in-game shortcut. */
public final class PlutanaFloatingButton {
    private static int x = 12, y = 72;
    private static boolean dragging;
    private static boolean wasDown;
    private static int grabX, grabY;
    private static boolean moved;
    private static final int SIZE = 22;
    private PlutanaFloatingButton() {}

    public static void render(MatrixStack stack) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        x = Math.max(0, Math.min(x, mc.getMainWindow().getScaledWidth() - SIZE));
        y = Math.max(0, Math.min(y, mc.getMainWindow().getScaledHeight() - SIZE));
        AbstractGui.fill(stack, x - 1, y - 1, x + SIZE + 1, y + SIZE + 1, 0xB9000000);
        AbstractGui.fill(stack, x, y, x + SIZE, y + SIZE, 0xFF873BCE);
        AbstractGui.fill(stack, x + 4, y + 4, x + 18, y + 18, 0xFFB77AF0);
        AbstractGui.fill(stack, x + 7, y + 7, x + 15, y + 15, 0xFF7130B4);
        AbstractGui.fill(stack, x + 9, y + 5, x + 13, y + 17, 0xFFFFFFFF);
        AbstractGui.fill(stack, x + 5, y + 9, x + 17, y + 13, 0xFFFFFFFF);
        poll(mc);
    }
    private static void poll(Minecraft mc) {
        long handle = mc.getMainWindow().getHandle();
        boolean down = GLFW.glfwGetMouseButton(handle, GLFW.GLFW_MOUSE_BUTTON_LEFT) == GLFW.GLFW_PRESS;
        DoubleBuffer px = BufferUtils.createDoubleBuffer(1), py = BufferUtils.createDoubleBuffer(1);
        GLFW.glfwGetCursorPos(handle, px, py);
        int mx = (int)(px.get(0) * mc.getMainWindow().getScaledWidth() / mc.getMainWindow().getWidth());
        int my = (int)(py.get(0) * mc.getMainWindow().getScaledHeight() / mc.getMainWindow().getHeight());
        if (down && !wasDown && mx >= x && mx <= x + SIZE && my >= y && my <= y + SIZE) {
            dragging = true; moved = false; grabX = mx - x; grabY = my - y;
        }
        if (down && dragging) {
            if (Math.abs((mx - grabX) - x) + Math.abs((my - grabY) - y) > 2) moved = true;
            if (moved) { x = mx - grabX; y = my - grabY; }
        }
        if (!down && wasDown && dragging) {
            dragging = false;
            if (!moved && mc.currentScreen == null) mc.displayGuiScreen(new PlutanaScreen(null));
        }
        wasDown = down;
    }
    public static boolean screenClick(double mx, double my, int button, Minecraft mc) {
        if (button != 0 || mx < x || mx > x + SIZE || my < y || my > y + SIZE) return false;
        mc.displayGuiScreen(null);
        return true;
    }
    public static boolean screenDrag(double mx, double my, int button, double dx, double dy) {
        if (button != 0) return false;
        x = (int)mx - SIZE / 2; y = (int)my - SIZE / 2;
        return true;
    }
}
''', encoding="utf-8")

hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")
if "PlutanaFloatingButton.render(" not in hooks:
    hooks = hooks.replace('''        PlutanaSettings.load();
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.player == null || mc.world == null || mc.gameSettings.hideGUI) return;''',
'''        PlutanaSettings.load();
        Minecraft mc = Minecraft.getInstance();
        if (mc == null) return;
        PlutanaFloatingButton.render(stack);
        if (mc.player == null || mc.world == null || mc.gameSettings.hideGUI) return;''')
    hooks_path.write_text(hooks, encoding="utf-8")

screen_path = pkg / "PlutanaScreen.java"
screen = screen_path.read_text(encoding="utf-8")
if "PlutanaFloatingButton.render(stack)" not in screen:
    screen = screen.replace('''        this.renderBackground(stack);
        AbstractGui.fill(stack,panelX''','''        this.renderBackground(stack);
        PlutanaFloatingButton.render(stack);
        AbstractGui.fill(stack,panelX''')
    screen = screen.replace('''    @Override public boolean isPauseScreen() { return false; }''',
'''    @Override public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (PlutanaFloatingButton.screenClick(mouseX, mouseY, button, this.minecraft)) return true;
        return super.mouseClicked(mouseX, mouseY, button);
    }
    @Override public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        if (PlutanaFloatingButton.screenDrag(mouseX, mouseY, button, dragX, dragY)) return true;
        return super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }
    @Override public boolean isPauseScreen() { return false; }''')
    screen_path.write_text(screen, encoding="utf-8")

# Replace the resource-reload overlay with a branded Plutana loading panel.
# The progress value comes from Minecraft's real resource reload task.
loading = locate("ResourceLoadProgressGui")
loading_source = add_import(loading.read_text(encoding="utf-8"), "com.plutana.client.PlutanaLoadingScreen")
loading_pattern = r"(?:public|protected)\\s+void\\s+render\\s*\\(\\s*MatrixStack\\s+(\\w+)[^)]*\\)"
loading_match = re.search(loading_pattern, loading_source, re.S)
if not loading_match:
    raise SystemExit("Could not locate ResourceLoadProgressGui MatrixStack render method")
loading_stack = loading_match.group(1)
_, _, loading_close = method_span(loading_source, loading_pattern, "ResourceLoadProgressGui.render()")
if "PlutanaLoadingScreen.render(" not in loading_source:
    loading_source = loading_source[:loading_close] + "\\n        PlutanaLoadingScreen.render(" + loading_stack + ", this.currentProgress);\\n" + loading_source[loading_close:]
loading.write_text(loading_source, encoding="utf-8")

(pkg / "PlutanaLoadingScreen.java").write_text(r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;

/** Branded resource-loading overlay using Minecraft's real reload progress. */
public final class PlutanaLoadingScreen {
    private static final int PURPLE = 0xFF9B59E8;
    private PlutanaLoadingScreen() {}

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;

        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();
        int panelWidth = Math.min(360, Math.max(220, width - 24));
        int panelHeight = 104;
        int left = (width - panelWidth) / 2;
        int top = (height - panelHeight) / 2;
        int percent = Math.max(0, Math.min(100, Math.round(progress * 100.0F)));

        // Keep the familiar Minecraft loading backdrop, with a restrained dark veil.
        AbstractGui.fill(matrices, 0, 0, width, height, 0x6606090F);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + panelHeight, 0xF0141821);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + 3, PURPLE);
        AbstractGui.fill(matrices, left + 18, top + 21, left + 22, top + 47, PURPLE);

        mc.fontRenderer.drawStringWithShadow(matrices, "PLUTANA", left + 32, top + 20, 0xFFFFFFFF);
        mc.fontRenderer.drawStringWithShadow(matrices, "MINECRAFT 1.16.5  /  CLIENT", left + 32, top + 34, 0xFFB7A0D2);
        mc.fontRenderer.drawStringWithShadow(matrices, "Loading game resources...", left + 18, top + 62, 0xFFE0E5ED);

        int barLeft = left + 18;
        int barRight = left + panelWidth - 18;
        int barTop = top + 80;
        AbstractGui.fill(matrices, barLeft, barTop, barRight, barTop + 6, 0xFF303744);
        int filled = (barRight - barLeft) * percent / 100;
        if (filled > 0) AbstractGui.fill(matrices, barLeft, barTop, barLeft + filled, barTop + 6, PURPLE);
        String value = percent + "%";
        mc.fontRenderer.drawStringWithShadow(matrices, value,
                barRight - mc.fontRenderer.getStringWidth(value), top + 89, 0xFFB7A0D2);
    }
}
''', encoding="utf-8")

