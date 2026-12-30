#!/usr/bin/env python3
"""Install a full terrain-cutaway X-ray with persistent visibility filters."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
pkg = root / "com" / "plutana" / "client"
settings_path = pkg / "PlutanaSettings.java"
screen_path = pkg / "PlutanaScreen.java"

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(count))
    return source.replace(old, new, 1)

def add_import(source, name):
    statement = "import " + name + ";"
    if statement in source:
        return source
    package = re.search(r"^package\s+[^;]+;", source, re.M)
    if not package:
        raise SystemExit("Missing package declaration while adding " + name)
    return source[:package.end()] + "\n\n" + statement + source[package.end():]

def method_span(source, pattern, label):
    match = re.search(pattern, source, re.S)
    if not match:
        raise SystemExit("Could not locate " + label)
    opening = source.find("{", match.end())
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return match, opening, i
        i += 1
    raise SystemExit("Unclosed " + label)

# Add persisted visibility controls. Lava is deliberately not a toggle: it
# remains visible as a hazard cue whenever X-ray is active.
settings = settings_path.read_text(encoding="utf-8")
settings = replace_once(
    settings,
    "public static boolean xrayEnabled = false, xrayGlass = false;",
    """public static boolean xrayEnabled = false, xrayGlass = false;
    public static boolean xrayHideTerrain = true;
    public static boolean xrayShowOres = true;
    public static boolean xrayShowSpawners = false;
    public static boolean xrayShowContainers = false;
    public static boolean xrayShowPortals = false;
    public static boolean xrayShowBedrock = false;
    public static boolean xrayShowWater = false;""",
    "X-ray visibility settings"
)
settings = replace_once(
    settings,
    'xrayGlass = Boolean.parseBoolean(p.getProperty("world.xrayGlass", "false"));',
    """xrayGlass = Boolean.parseBoolean(p.getProperty("world.xrayGlass", "false"));
            xrayHideTerrain = Boolean.parseBoolean(p.getProperty("world.xrayHideTerrain", "true"));
            xrayShowOres = Boolean.parseBoolean(p.getProperty("world.xrayShowOres", "true"));
            xrayShowSpawners = Boolean.parseBoolean(p.getProperty("world.xrayShowSpawners", "false"));
            xrayShowContainers = Boolean.parseBoolean(p.getProperty("world.xrayShowContainers", "false"));
            xrayShowPortals = Boolean.parseBoolean(p.getProperty("world.xrayShowPortals", "false"));
            xrayShowBedrock = Boolean.parseBoolean(p.getProperty("world.xrayShowBedrock", "false"));
            xrayShowWater = Boolean.parseBoolean(p.getProperty("world.xrayShowWater", "false"));""",
    "X-ray visibility settings load"
)
settings = replace_once(
    settings,
    'p.setProperty("world.xrayGlass", Boolean.toString(xrayGlass));',
    """p.setProperty("world.xrayGlass", Boolean.toString(xrayGlass));
        p.setProperty("world.xrayHideTerrain", Boolean.toString(xrayHideTerrain));
        p.setProperty("world.xrayShowOres", Boolean.toString(xrayShowOres));
        p.setProperty("world.xrayShowSpawners", Boolean.toString(xrayShowSpawners));
        p.setProperty("world.xrayShowContainers", Boolean.toString(xrayShowContainers));
        p.setProperty("world.xrayShowPortals", Boolean.toString(xrayShowPortals));
        p.setProperty("world.xrayShowBedrock", Boolean.toString(xrayShowBedrock));
        p.setProperty("world.xrayShowWater", Boolean.toString(xrayShowWater));""",
    "X-ray visibility settings save"
)

settings_pattern = r"public\s+static\s+boolean\s+isXrayBlock\s*\(\s*net\.minecraft\.block\.BlockState\s+\w+\s*\)"
match, opening, closing = method_span(settings, settings_pattern, "PlutanaSettings.isXrayBlock")
state_name = re.search(settings_pattern, settings, re.S).group(0)
state_var = re.search(r"BlockState\s+(\w+)", state_name).group(1)
method = """public static boolean isXrayBlock(net.minecraft.block.BlockState STATE) {
        if (STATE == null) return false;
        net.minecraft.block.Block block = STATE.getBlock();

        // Keep both source and flowing vanilla lava visible for navigation and safety.
        if (block == net.minecraft.block.Blocks.LAVA) return true;

        // Turning this off restores normal terrain models, while fluid visibility
        // remains governed by the dedicated water/lava rule in renderLiquid().
        if (!xrayHideTerrain) return true;

        net.minecraft.util.ResourceLocation key = net.minecraft.util.registry.Registry.BLOCK.getKey(block);
        String id = key == null ? "" : key.getPath().toLowerCase(java.util.Locale.ROOT);
        boolean registeredOre = id.endsWith("_ore") || id.startsWith("ore_") || id.contains("_ore_");
        boolean ore = block instanceof net.minecraft.block.OreBlock ||
            block == net.minecraft.block.Blocks.ANCIENT_DEBRIS || registeredOre;
        if (xrayShowOres && ore) return true;

        if (xrayShowSpawners && block == net.minecraft.block.Blocks.SPAWNER) return true;

        boolean container = block instanceof net.minecraft.block.AbstractChestBlock ||
            block == net.minecraft.block.Blocks.ENDER_CHEST ||
            block == net.minecraft.block.Blocks.BARREL ||
            block instanceof net.minecraft.block.ShulkerBoxBlock;
        if (xrayShowContainers && container) return true;

        boolean portal = block == net.minecraft.block.Blocks.NETHER_PORTAL ||
            block == net.minecraft.block.Blocks.END_PORTAL ||
            block == net.minecraft.block.Blocks.END_GATEWAY ||
            block == net.minecraft.block.Blocks.END_PORTAL_FRAME;
        if (xrayShowPortals && portal) return true;

        if (xrayShowBedrock && block == net.minecraft.block.Blocks.BEDROCK) return true;

        if (xrayGlass && (block == net.minecraft.block.Blocks.GLASS ||
            block == net.minecraft.block.Blocks.GLASS_PANE ||
            block == net.minecraft.block.Blocks.STAINED_GLASS ||
            block == net.minecraft.block.Blocks.STAINED_GLASS_PANE)) return true;

        return false;
    }""".replace("STATE", state_var)
settings = settings[:opening] + "\n        " + method + "\n    " + settings[closing + 1:]
settings_path.write_text(settings, encoding="utf-8")

# The block model and fluid render paths are separate in 1.16.5. Cull all
# fluid surfaces except lava, with an optional water reveal toggle.
dispatcher_matches = list(root.rglob("BlockRendererDispatcher.java"))
if len(dispatcher_matches) != 1:
    raise SystemExit("Expected exactly one BlockRendererDispatcher.java, found " + str(len(dispatcher_matches)))
dispatcher_path = dispatcher_matches[0]
dispatcher = add_import(dispatcher_path.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
fluid_pattern = (
    r"(?:public|protected)\s+boolean\s+\w+\s*\(\s*BlockPos\s+\w+\s*,\s*"
    r"IBlockDisplayReader\s+\w+\s*,\s*IVertexBuilder\s+\w+\s*,\s*"
    r"(?:net\.minecraft\.fluid\.)?FluidState\s+(\w+)[^)]*\)"
)
fluid_match = re.search(fluid_pattern, dispatcher, re.S)
if not fluid_match:
    raise SystemExit("Could not locate BlockRendererDispatcher.renderLiquid(BlockPos, IBlockDisplayReader, IVertexBuilder, FluidState)")
fluid_state = fluid_match.group(1)
_, fluid_open, fluid_close = method_span(dispatcher, fluid_pattern, "BlockRendererDispatcher.renderLiquid")
fluid_body = dispatcher[fluid_open + 1:fluid_close]
if "xrayShowWater" not in fluid_body:
    inject = """
        PlutanaSettings.load();
        if ((PlutanaSettings.xrayEnabled || PlutanaSettings.antiXrayEnabled) &&
            """ + fluid_state + """.getFluid() != net.minecraft.fluid.Fluids.LAVA &&
            !(PlutanaSettings.xrayShowWater &&
              """ + fluid_state + """.getFluid() == net.minecraft.fluid.Fluids.WATER)) return false;
"""
    dispatcher = dispatcher[:fluid_open + 1] + inject + dispatcher[fluid_close:]
dispatcher_path.write_text(dispatcher, encoding="utf-8")

# Add useful, scrollable options to the existing BLOCKS tab. Each visibility
# change rebuilds chunk meshes so the setting takes effect immediately.
screen = screen_path.read_text(encoding="utf-8")
screen = screen.replace(
    't("X-ray","Show selected ore blocks through other terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});',
    't("X-ray","Hide normal terrain and reveal selected blocks; lava stays visible",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});'
)
anchor = '   t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});'
if screen.count(anchor) != 1:
    raise SystemExit("Could not find the existing Include glass control in the BLOCKS tab")
controls = anchor + """
   t("Hide terrain","Remove ordinary block models while X-ray is enabled; lava remains visible",PlutanaSettings.xrayHideTerrain,()->{PlutanaSettings.xrayHideTerrain=!PlutanaSettings.xrayHideTerrain;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show ores","Keep vanilla and registry-named modded ores visible",PlutanaSettings.xrayShowOres,()->{PlutanaSettings.xrayShowOres=!PlutanaSettings.xrayShowOres;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show spawners","Keep mob spawners visible through terrain",PlutanaSettings.xrayShowSpawners,()->{PlutanaSettings.xrayShowSpawners=!PlutanaSettings.xrayShowSpawners;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show containers","Keep chests, ender chests, barrels and shulker boxes visible",PlutanaSettings.xrayShowContainers,()->{PlutanaSettings.xrayShowContainers=!PlutanaSettings.xrayShowContainers;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show portals","Keep Nether and End portal blocks visible",PlutanaSettings.xrayShowPortals,()->{PlutanaSettings.xrayShowPortals=!PlutanaSettings.xrayShowPortals;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show bedrock","Keep bedrock visible through terrain",PlutanaSettings.xrayShowBedrock,()->{PlutanaSettings.xrayShowBedrock=!PlutanaSettings.xrayShowBedrock;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Show water","Also render water while X-ray is enabled (lava is always visible)",PlutanaSettings.xrayShowWater,()->{PlutanaSettings.xrayShowWater=!PlutanaSettings.xrayShowWater;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   a("Ore scan range: "+PlutanaSettings.espBlockRange+" blocks","Set the radius used by ore markers and block ESP scans",()->{int[] ranges={8,12,16,24,32};int i=0;while(i<ranges.length&&ranges[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=ranges[(i+1)%ranges.length];});"""
screen = replace_once(screen, anchor, controls, "BLOCKS tab X-ray controls")
screen_path.write_text(screen, encoding="utf-8")

# Guard against accidentally reverting to the old allow-list/liquid behavior.
final_settings = settings_path.read_text(encoding="utf-8")
final_dispatcher = dispatcher_path.read_text(encoding="utf-8")
final_screen = screen_path.read_text(encoding="utf-8")
for token in ("xrayHideTerrain", "xrayShowOres", "xrayShowSpawners", "xrayShowContainers", "xrayShowWater"):
    if token not in final_settings:
        raise SystemExit("Missing X-ray setting: " + token)
if "Fluids.LAVA" not in final_dispatcher or "Fluids.WATER" not in final_dispatcher:
    raise SystemExit("X-ray fluid filter did not retain lava and filter water")
if 't("Hide terrain"' not in final_screen or 't("Show ores"' not in final_screen:
    raise SystemExit("X-ray controls did not reach the BLOCKS settings tab")
print("Installed full terrain X-ray: terrain hidden by default, lava retained, water filtered, and reveal categories saved in config.")
