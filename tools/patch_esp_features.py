#!/usr/bin/env python3
"""Add native 1.16.5 ESP/world visual features to the standalone Plutana client."""
from pathlib import Path
import re, sys

root=Path(sys.argv[1] if len(sys.argv)>1 else "mcp/src/main/java")
pkg=root/"com"/"plutana"/"client"
settings_path=pkg/"PlutanaSettings.java"
screen_path=pkg/"PlutanaScreen.java"
hooks_path=pkg/"PlutanaHooks.java"

def once(src, old, new, label):
    n=src.count(old)
    if n==0 and label.startswith("ESP tab"):
        print("WARNING: optional "+label+" anchor not found; keeping the existing menu layout.")
        return src
    if n!=1: raise SystemExit(label+": expected one anchor, found "+str(n))
    return src.replace(old,new,1)

def add_import(src,name):
    if "import "+name+";" in src:return src
    m=re.search(r"^package\s+[^;]+;",src,re.M)
    if not m: raise SystemExit("No package declaration for "+name)
    return src[:m.end()]+"\n\nimport "+name+";"+src[m.end():]

def method_bounds(src, match):
    op=src.find("{",match.end()); depth=0; quote=None; esc=False; line=False; block=False; i=op
    while i<len(src):
        c=src[i]; n=src[i+1] if i+1<len(src) else ""
        if line:
            if c=="\n":line=False
        elif block:
            if c=="*" and n=="/":block=False;i+=1
        elif quote:
            if esc:esc=False
            elif c=="\\":esc=True
            elif c==quote:quote=None
        elif c=="/" and n=="/":line=True;i+=1
        elif c=="/" and n=="*":block=True;i+=1
        elif c in ("'",'"'):quote=c
        elif c=="{":
            depth+=1
        elif c=="}":
            depth-=1
            if depth==0:return op,i
        i+=1
    raise SystemExit("Unclosed Java method")

# Persistent client settings.
s=settings_path.read_text(encoding="utf-8")
s=once(s,"public static boolean entityEsp = false, espPlayers = true, espMobs = true, espItems = true;",
"""public static boolean entityEsp = false, espPlayers = true, espMobs = true, espItems = true;
    public static boolean espChests = false, espSigns = false;
    public static boolean espHolidayChests = true, espTrappedChests = true, espEnderChests = true;
    public static boolean espOtherContainers = false, espChestTracers = false;
    public static boolean espEntityTracers = false, espItemTracers = false, espPlayerTracers = true, espMobTracers = true;
    public static boolean espOres = false, espSpawners = false, espPortals = false;
    public static int espBlockRange = 16;
    public static boolean antiXrayEnabled = false;
    public static boolean noFog = false, noLight = false, noGuiBackground = false, caveViewer = false;
    public static boolean renderAntiBlind=false, renderBaseFinder=false, renderCameraNoClip=false, renderFreecam=false;
    public static boolean renderHealthTags=false, renderNameProtect=false, renderNameTags=false, renderNoHurtcam=false;
    public static boolean renderNoOverlay=false, renderNoWeather=false, renderPlayerFinder=false;
    public static boolean renderProphuntEsp=false, renderRadar=false, renderRemoteView=false, renderSearch=false;
    public static boolean renderTrajectories=false, renderTrueSight=false;""","ESP settings")
s=once(s,'espItems = Boolean.parseBoolean(p.getProperty("entity.items", "true"));',
"""espItems = Boolean.parseBoolean(p.getProperty("entity.items", "true"));
            espChests = Boolean.parseBoolean(p.getProperty("entity.chests", "false"));
            espSigns = Boolean.parseBoolean(p.getProperty("entity.signs", "false"));
            espHolidayChests = Boolean.parseBoolean(p.getProperty("entity.holidayChests", "true"));
            espTrappedChests = Boolean.parseBoolean(p.getProperty("entity.trappedChests", "true"));
            espEnderChests = Boolean.parseBoolean(p.getProperty("entity.enderChests", "true"));
            espOtherContainers = Boolean.parseBoolean(p.getProperty("entity.otherContainers", "false"));
            espChestTracers = Boolean.parseBoolean(p.getProperty("entity.chestTracers", "false"));
            espBlockRange = Math.max(8, Math.min(32, Integer.parseInt(p.getProperty("entity.blockRange", "16"))));
            antiXrayEnabled = Boolean.parseBoolean(p.getProperty("seed.antiXray", "false"));
            espEntityTracers = Boolean.parseBoolean(p.getProperty("entity.tracers", "false"));
            espItemTracers = Boolean.parseBoolean(p.getProperty("entity.itemTracers", "false"));
            espPlayerTracers = Boolean.parseBoolean(p.getProperty("entity.playerTracers", "true"));
            espMobTracers = Boolean.parseBoolean(p.getProperty("entity.mobTracers", "true"));
            espOres = Boolean.parseBoolean(p.getProperty("entity.ores", "false"));
            espSpawners = Boolean.parseBoolean(p.getProperty("entity.spawners", "false"));
            espPortals = Boolean.parseBoolean(p.getProperty("entity.portals", "false"));
            noFog = Boolean.parseBoolean(p.getProperty("visuals.noFog", "false"));
            noLight = Boolean.parseBoolean(p.getProperty("visuals.noLight", "false"));
            noGuiBackground = Boolean.parseBoolean(p.getProperty("visuals.noGuiBackground", "false"));
            caveViewer = Boolean.parseBoolean(p.getProperty("visuals.caveViewer", "false"));
            renderAntiBlind=Boolean.parseBoolean(p.getProperty("render.antiBlind","false"));
            renderBaseFinder=Boolean.parseBoolean(p.getProperty("render.baseFinder","false"));
            renderCameraNoClip=Boolean.parseBoolean(p.getProperty("render.cameraNoClip","false"));
            renderFreecam=Boolean.parseBoolean(p.getProperty("render.freecam","false"));
            renderHealthTags=Boolean.parseBoolean(p.getProperty("render.healthTags","false"));
            renderNameProtect=Boolean.parseBoolean(p.getProperty("render.nameProtect","false"));
            renderNameTags=Boolean.parseBoolean(p.getProperty("render.nameTags","false"));
            renderNoHurtcam=Boolean.parseBoolean(p.getProperty("render.noHurtcam","false"));
            renderNoOverlay=Boolean.parseBoolean(p.getProperty("render.noOverlay","false"));
            renderNoWeather=Boolean.parseBoolean(p.getProperty("render.noWeather","false"));
            renderPlayerFinder=Boolean.parseBoolean(p.getProperty("render.playerFinder","false"));
            renderProphuntEsp=Boolean.parseBoolean(p.getProperty("render.prophuntEsp","false"));
            renderRadar=Boolean.parseBoolean(p.getProperty("render.radar","false"));
            renderRemoteView=Boolean.parseBoolean(p.getProperty("render.remoteView","false"));
            renderSearch=Boolean.parseBoolean(p.getProperty("render.search","false"));
            renderTrajectories=Boolean.parseBoolean(p.getProperty("render.trajectories","false"));
            renderTrueSight=Boolean.parseBoolean(p.getProperty("render.trueSight","false"));""","ESP settings load")
s=once(s,'p.setProperty("entity.items", Boolean.toString(espItems));',
"""p.setProperty("entity.items", Boolean.toString(espItems));
        p.setProperty("entity.chests", Boolean.toString(espChests));
        p.setProperty("entity.signs", Boolean.toString(espSigns));
        p.setProperty("entity.holidayChests", Boolean.toString(espHolidayChests));
        p.setProperty("entity.trappedChests", Boolean.toString(espTrappedChests));
        p.setProperty("entity.enderChests", Boolean.toString(espEnderChests));
        p.setProperty("entity.otherContainers", Boolean.toString(espOtherContainers));
        p.setProperty("entity.chestTracers", Boolean.toString(espChestTracers));
        p.setProperty("entity.blockRange", Integer.toString(espBlockRange));
        p.setProperty("seed.antiXray", Boolean.toString(antiXrayEnabled));
        p.setProperty("entity.tracers", Boolean.toString(espEntityTracers));
        p.setProperty("entity.itemTracers", Boolean.toString(espItemTracers));
        p.setProperty("entity.playerTracers", Boolean.toString(espPlayerTracers));
        p.setProperty("entity.mobTracers", Boolean.toString(espMobTracers));
        p.setProperty("entity.ores", Boolean.toString(espOres));
        p.setProperty("entity.spawners", Boolean.toString(espSpawners));
        p.setProperty("entity.portals", Boolean.toString(espPortals));
        p.setProperty("visuals.noFog", Boolean.toString(noFog));
        p.setProperty("visuals.noLight", Boolean.toString(noLight));
        p.setProperty("visuals.noGuiBackground", Boolean.toString(noGuiBackground));
        p.setProperty("visuals.caveViewer", Boolean.toString(caveViewer));
        p.setProperty("render.antiBlind",Boolean.toString(renderAntiBlind));
        p.setProperty("render.baseFinder",Boolean.toString(renderBaseFinder));
        p.setProperty("render.cameraNoClip",Boolean.toString(renderCameraNoClip));
        p.setProperty("render.freecam",Boolean.toString(renderFreecam));
        p.setProperty("render.healthTags",Boolean.toString(renderHealthTags));
        p.setProperty("render.nameProtect",Boolean.toString(renderNameProtect));
        p.setProperty("render.nameTags",Boolean.toString(renderNameTags));
        p.setProperty("render.noHurtcam",Boolean.toString(renderNoHurtcam));
        p.setProperty("render.noOverlay",Boolean.toString(renderNoOverlay));
        p.setProperty("render.noWeather",Boolean.toString(renderNoWeather));
        p.setProperty("render.playerFinder",Boolean.toString(renderPlayerFinder));
        p.setProperty("render.prophuntEsp",Boolean.toString(renderProphuntEsp));
        p.setProperty("render.radar",Boolean.toString(renderRadar));
        p.setProperty("render.remoteView",Boolean.toString(renderRemoteView));
        p.setProperty("render.search",Boolean.toString(renderSearch));
        p.setProperty("render.trajectories",Boolean.toString(renderTrajectories));
        p.setProperty("render.trueSight",Boolean.toString(renderTrueSight));""","ESP settings save")
s=s.replace("entityEsp=false; espPlayers=true; espMobs=true; save();",
            "entityEsp=false; espPlayers=true; espMobs=true; espChests=false; espSigns=false; espItems=false; noFog=false; noLight=false; noGuiBackground=false; caveViewer=false; save();")
settings_path.write_text(s,encoding="utf-8")

(pkg / "PlutanaSeedManager.java").write_text(r'''package com.plutana.client;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import net.minecraft.client.Minecraft;

/**
 * Obtains the authoritative seed locally in integrated worlds. In multiplayer,
 * the protocol only supplies a hash; the full seed is requested through /seed.
 */
public final class PlutanaSeedManager {
    private static long worldSeed;
    private static boolean hasSeed;
    private static boolean awaitingReply;
    private static boolean requestAttempted;
    private static String source = "Unavailable";
    private static Object observedWorld;

    private static final Pattern SEED_PATTERN = Pattern.compile(
        "(?i)\\bseed\\b\\s*(?:is\\s*)?(?::|=)?\\s*[\\[(]?(-?\\d{1,20})"
    );

    private PlutanaSeedManager() {}

    private static void resetForWorld(Object world) {
        worldSeed = 0L;
        hasSeed = false;
        awaitingReply = false;
        requestAttempted = false;
        source = "Unavailable";
        observedWorld = world;
    }

    private static Object integratedServer(Minecraft minecraft) {
        // MCP mappings call this getIntegratedServer, while Mojang mappings
        // call it getSingleplayerServer. Resolve by return type to stay
        // compatible with the actual 1.16.5 MCP source set.
        for (Method method : minecraft.getClass().getMethods()) {
            if (method.getParameterTypes().length == 0 &&
                method.getReturnType().getName().endsWith("IntegratedServer")) {
                try {
                    method.setAccessible(true);
                    return method.invoke(minecraft);
                } catch (Throwable ignored) {}
            }
        }
        for (Class<?> type = minecraft.getClass(); type != null; type = type.getSuperclass()) {
            for (Field field : type.getDeclaredFields()) {
                if (!field.getType().getName().endsWith("IntegratedServer")) continue;
                try {
                    field.setAccessible(true);
                    return field.get(minecraft);
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    private static Long seedFromObject(Object object) {
        if (object == null) return null;
        for (Class<?> type = object.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                if (method.getParameterTypes().length != 0 ||
                    method.getReturnType() != Long.TYPE ||
                    !method.getName().toLowerCase(java.util.Locale.ROOT).contains("seed")) continue;
                try {
                    method.setAccessible(true);
                    return (Long) method.invoke(object);
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    private static Long integratedWorldSeed(Object server) {
        if (server == null) return null;
        // In 1.16.5 the integrated server exposes its overworld as a
        // ServerWorld. Find that mapped method by return type rather than
        // hard-coding a mapping name.
        for (Class<?> type = server.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                if (method.getParameterTypes().length != 0 ||
                    !method.getReturnType().getSimpleName().contains("ServerWorld")) continue;
                try {
                    method.setAccessible(true);
                    Object world = method.invoke(server);
                    Long seed = seedFromObject(world);
                    if (seed != null) return seed;
                } catch (Throwable ignored) {}
            }
        }
        // Fall back to any directly-held ServerWorld instance.
        for (Class<?> type = server.getClass(); type != null; type = type.getSuperclass()) {
            for (Field field : type.getDeclaredFields()) {
                if (!field.getType().getSimpleName().contains("ServerWorld")) continue;
                try {
                    field.setAccessible(true);
                    Long seed = seedFromObject(field.get(server));
                    if (seed != null) return seed;
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    public static synchronized void update(Minecraft minecraft) {
        if (minecraft == null || minecraft.player == null || minecraft.world == null) return;
        if (minecraft.world != observedWorld) resetForWorld(minecraft.world);
        if (!PlutanaSettings.antiXrayEnabled) return;

        Object integrated = integratedServer(minecraft);
        if (integrated != null) {
            Long seed = integratedWorldSeed(integrated);
            if (seed != null) {
                worldSeed = seed;
                hasSeed = true;
                awaitingReply = false;
                requestAttempted = false;
                source = "Singleplayer";
                return;
            }
        }
        if (!hasSeed && !requestAttempted) requestServerSeed(minecraft);
    }

    public static synchronized void requestServerSeed(Minecraft minecraft) {
        if (minecraft == null || minecraft.player == null) {
            source = "No active world";
            return;
        }
        Object integrated = integratedServer(minecraft);
        if (integrated != null) {
            Long seed = integratedWorldSeed(integrated);
            if (seed != null) {
                worldSeed = seed;
                hasSeed = true;
                awaitingReply = false;
                requestAttempted = false;
                source = "Singleplayer";
                return;
            }
        }

        hasSeed = false;
        worldSeed = 0L;
        awaitingReply = true;
        requestAttempted = true;
        source = "Waiting for server /seed";
        minecraft.player.sendChatMessage("/seed");
    }

    public static synchronized void acceptSystemMessage(String message) {
        if (!awaitingReply || message == null) return;
        Matcher matcher = SEED_PATTERN.matcher(message);
        if (matcher.find()) {
            try {
                worldSeed = Long.parseLong(matcher.group(1));
                hasSeed = true;
                awaitingReply = false;
                source = "Server response";
                return;
            } catch (NumberFormatException ignored) {
                source = "Invalid server seed";
                awaitingReply = false;
            }
        } else {
            String lower = message.toLowerCase(java.util.Locale.ROOT);
            if (lower.contains("unknown command") || lower.contains("permission") ||
                lower.contains("not allowed") || lower.contains("no permission")) {
                awaitingReply = false;
                source = "Server denied /seed";
            }
        }
    }

    public static synchronized boolean hasSeed() { return hasSeed; }
    public static synchronized long getSeed() { return worldSeed; }

    public static synchronized String statusText() {
        if (hasSeed) return "Seed: " + Long.toString(worldSeed) + " (" + source + ")";
        if (awaitingReply) return source;
        return source.equals("Unavailable") ? "Seed not available" : source;
    }

    public static synchronized void clear() {
        worldSeed = 0L;
        hasSeed = false;
        awaitingReply = false;
        requestAttempted = false;
        source = "Unavailable";
    }
}
''', encoding="utf-8")


# Visible ESP tab: all entity/block/item ESP and rendering options are in this tab.
u=screen_path.read_text(encoding="utf-8")
# Keep the seven tab slots aligned with the seven content pages, including on
# narrow scaled resolutions. Match the existing declaration rather than one
# brittle historical spelling.
tab_matches = list(re.finditer(r'String\[\]\s+names\s*=\s*[^;]+;', u))
if len(tab_matches) != 1:
    raise SystemExit("ESP tab names: expected one tab-name declaration, found " + str(len(tab_matches)))
tab_decl = 'String[] names=w<560?new String[]{"HUD","WORLD","ESP","COMBAT"}:new String[]{"HUD","WORLD","ESP","COMBAT"};'
u = u[:tab_matches[0].start()] + tab_decl + u[tab_matches[0].end():]
u=once(u,
"""   t("Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Dropped items","Highlight dropped item stacks on the ground",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   t("Only current target","Outline only the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);""",
"""   t("Players","Highlight nearby player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Highlight nearby living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Chests","Master toggle for storage ESP",PlutanaSettings.espChests,()->PlutanaSettings.espChests=!PlutanaSettings.espChests);
   t("Holiday Chests","Detect custom-named holiday, seasonal, gift and event chests",PlutanaSettings.espHolidayChests,()->PlutanaSettings.espHolidayChests=!PlutanaSettings.espHolidayChests);
   t("Trapped Chests","Include trapped chests",PlutanaSettings.espTrappedChests,()->PlutanaSettings.espTrappedChests=!PlutanaSettings.espTrappedChests);
   t("Ender Chests","Include ender chests",PlutanaSettings.espEnderChests,()->PlutanaSettings.espEnderChests=!PlutanaSettings.espEnderChests);
   t("Other Containers","Include barrels and shulker boxes",PlutanaSettings.espOtherContainers,()->PlutanaSettings.espOtherContainers=!PlutanaSettings.espOtherContainers);
   t("Chest Tracers","Draw a line from your view to detected storage",PlutanaSettings.espChestTracers,()->PlutanaSettings.espChestTracers=!PlutanaSettings.espChestTracers);
   t("Entity Tracers","Draw lines to ESP entities",PlutanaSettings.espEntityTracers,()->PlutanaSettings.espEntityTracers=!PlutanaSettings.espEntityTracers);
   t("Player Tracers","Draw lines to players",PlutanaSettings.espPlayerTracers,()->PlutanaSettings.espPlayerTracers=!PlutanaSettings.espPlayerTracers);
   t("Mob Tracers","Draw lines to mobs",PlutanaSettings.espMobTracers,()->PlutanaSettings.espMobTracers=!PlutanaSettings.espMobTracers);
   t("Item Tracers","Draw lines to dropped items",PlutanaSettings.espItemTracers,()->PlutanaSettings.espItemTracers=!PlutanaSettings.espItemTracers);
   t("Ore ESP","Outline nearby ores and ancient debris",PlutanaSettings.espOres,()->PlutanaSettings.espOres=!PlutanaSettings.espOres);
   t("Spawner ESP","Outline monster spawners",PlutanaSettings.espSpawners,()->PlutanaSettings.espSpawners=!PlutanaSettings.espSpawners);
   t("Portal ESP","Outline portal blocks",PlutanaSettings.espPortals,()->PlutanaSettings.espPortals=!PlutanaSettings.espPortals);
   a("Block ESP Range: "+PlutanaSettings.espBlockRange+" blocks","Cycle storage, ores, spawners and signs scan range",()->{int[] v={8,12,16,24,32};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=v[(i+1)%v.length];});
   t("Signs","Outline standing and wall signs",PlutanaSettings.espSigns,()->PlutanaSettings.espSigns=!PlutanaSettings.espSigns);
   t("Dropped items","Outline dropped item entities",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   t("Only current target","Limit living-entity ESP to the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("No Fog","Disable world and distance fog",PlutanaSettings.noFog,()->PlutanaSettings.noFog=!PlutanaSettings.noFog);
   t("No Light","Use full-bright gamma and disable ambient occlusion",PlutanaSettings.noLight,()->PlutanaSettings.noLight=!PlutanaSettings.noLight);
   t("No GUI Background","Remove the dark background behind menus",PlutanaSettings.noGuiBackground,()->PlutanaSettings.noGuiBackground=!PlutanaSettings.noGuiBackground);
   t("Cave Viewer","Enable cave visibility with persistent night vision",PlutanaSettings.caveViewer,()->PlutanaSettings.caveViewer=!PlutanaSettings.caveViewer);""",
'ESP tab controls')
screen_path.write_text(u,encoding="utf-8")

# Actual runtime behavior: entity, dropped-item and nearby block outlines.
h=hooks_path.read_text(encoding="utf-8")
h=once(h,
"""   boolean disguised=PlutanaSettings.renderProphuntEsp&&!item&&e.isInvisible();
   if(!allowed&&!disguised)continue;
   if(PlutanaSettings.espOnlyTarget&&(!(mc.objectMouseOver instanceof EntityRayTraceResult)||((EntityRayTraceResult)mc.objectMouseOver).getEntity()!=e))continue;
   if(mc.player.getDistanceSq(e)>4096.0D)continue;
   net.minecraft.util.math.AxisAlignedBB bb=e.getBoundingBox().offset(-view.x,-view.y,-view.z).grow(0.025D);
   if(disguised){drawBox(matrices,vb,bb,1.0F,0.08F,0.08F);continue;}""",
"""   boolean disguised=PlutanaSettings.renderProphuntEsp&&!item&&e.isInvisible();
   if(!allowed&&!disguised)continue;
   if(PlutanaSettings.espOnlyTarget&&(!(mc.objectMouseOver instanceof EntityRayTraceResult)||((EntityRayTraceResult)mc.objectMouseOver).getEntity()!=e))continue;
   if(mc.player.getDistanceSq(e)>4096.0D)continue;
   net.minecraft.util.math.AxisAlignedBB bb=e.getBoundingBox().offset(-view.x,-view.y,-view.z).grow(0.025D);
   if(disguised){drawBox(matrices,vb,bb,1.0F,0.08F,0.08F);continue;}
   boolean playerEntity=e instanceof net.minecraft.entity.player.PlayerEntity;
   boolean tracerEnabled=item?PlutanaSettings.espItemTracers:
    (PlutanaSettings.espEntityTracers&&(playerEntity?PlutanaSettings.espPlayerTracers:PlutanaSettings.espMobTracers));
   if(tracerEnabled)
    espLine(matrices,vb,0.0D,-0.35D,0.0D,(bb.minX+bb.maxX)*0.5D,(bb.minY+bb.maxY)*0.5D,(bb.minZ+bb.maxZ)*0.5D,
     item?0.95F:(playerEntity?0.25F:1.0F),item?0.85F:(playerEntity?0.85F:0.45F),item?0.20F:(playerEntity?1.0F:0.20F));""",
 "entity tracers")
h=add_import(h,"com.mojang.blaze3d.systems.RenderSystem")
for imp in ["net.minecraft.block.AbstractChestBlock","net.minecraft.block.AbstractSignBlock",
            "net.minecraft.block.TrappedChestBlock","net.minecraft.block.EnderChestBlock",
            "net.minecraft.block.BarrelBlock","net.minecraft.block.ShulkerBoxBlock",
            "net.minecraft.tileentity.ChestTileEntity",
            "net.minecraft.entity.Entity","net.minecraft.entity.item.ItemEntity","net.minecraft.util.math.BlockPos",
            "net.minecraft.client.renderer.FogRenderer",
            "net.minecraft.client.renderer.RenderType",
            "net.minecraft.client.renderer.RenderState",
            "net.minecraft.client.renderer.vertex.DefaultVertexFormats",
            "org.lwjgl.opengl.GL11"]:
    h=add_import(h,imp)
h=once(h,"private static boolean ownsNightVision=false;",
"""private static final RenderType PLUTANA_ESP_LINES=RenderType.makeType(
  "plutana_esp_through_walls",DefaultVertexFormats.POSITION_COLOR,GL11.GL_LINES,256,false,false,
  RenderType.State.getBuilder()
   .line(new RenderState.LineState(java.util.OptionalDouble.of(2.5D)))
   .depthTest(new RenderState.DepthTestState("always",GL11.GL_ALWAYS))
   .writeMask(new RenderState.WriteMaskState(true,false))
   .build(false));
 private static boolean ownsNightVision=false;""","ESP render type")
h=once(h,"private static boolean ownsNightVision=false;",
"""private static boolean ownsNightVision=false;
 private static double originalGamma=-1.0D;
 // Block ESP is scanned incrementally on the client tick, never in a render-frame loop.
 private static long lastBlockEspScan=-1L;
 private static int espScanCursor=0;
 private static int espScanCenterX=Integer.MIN_VALUE,espScanCenterZ=Integer.MIN_VALUE,espScanRadius=-1;
 private static net.minecraft.world.World espScanWorld=null;
 private static boolean isHolidayChest(Minecraft mc,BlockPos pos){
  net.minecraft.tileentity.TileEntity tile=mc.world.getTileEntity(pos);
  if(!(tile instanceof ChestTileEntity))return false;
  ChestTileEntity chest=(ChestTileEntity)tile;
  if(!chest.hasCustomName()||chest.getCustomName()==null)return false;
  String name=chest.getCustomName().getString().toLowerCase(java.util.Locale.ROOT);
  return name.contains("holiday")||name.contains("christmas")||name.contains("winter")||
   name.contains("festive")||name.contains("gift")||name.contains("present")||
   name.contains("season")||name.contains("event")||name.contains("easter")||
   name.contains("halloween")||name.contains("valentine");
 }
 private static final java.util.List<BlockPos> ESP_BLOCK_CACHE=new java.util.ArrayList<BlockPos>();
 private static final java.util.List<BlockPos> ESP_BLOCK_CACHE_NEXT=new java.util.ArrayList<BlockPos>();
 private static final java.util.List<Entity> ESP_ENTITY_CACHE=new java.util.ArrayList<Entity>();
 private static long lastEspEntityScan=-1L;
 private static net.minecraft.world.World espEntityWorld=null;
 private static java.util.List<Entity> nearbyEspEntities(Minecraft mc){
  if(mc==null||mc.world==null||mc.player==null)return java.util.Collections.emptyList();
  long tick=mc.player.ticksExisted;
  if(espEntityWorld!=mc.world||lastEspEntityScan!=tick){
   ESP_ENTITY_CACHE.clear();espEntityWorld=mc.world;lastEspEntityScan=tick;
   for(Entity entity:mc.world.getAllEntities()){
    if(entity!=null&&entity.isAlive()&&mc.player.getDistanceSq(entity)<=14400.0D)ESP_ENTITY_CACHE.add(entity);
   }
  }
  return ESP_ENTITY_CACHE;
 }
 private static final java.util.List<net.minecraft.util.math.vector.Vector3d> TRAJECTORY_POINTS=new java.util.ArrayList<net.minecraft.util.math.vector.Vector3d>();
 private static long lastTrajectoryTick=-1L;
 private static net.minecraft.util.math.vector.Vector3d trajectoryEndpoint=null;
 private static boolean trajectoryEntityHit=false;
 private static void updateTrajectoryCache(Minecraft mc){
  if(mc==null||mc.player==null||mc.world==null)return;
  if(!PlutanaSettings.renderTrajectories){TRAJECTORY_POINTS.clear();trajectoryEndpoint=null;lastTrajectoryTick=-1L;return;}
  long tick=mc.player.ticksExisted;
  if(lastTrajectoryTick==tick)return;
  lastTrajectoryTick=tick;TRAJECTORY_POINTS.clear();trajectoryEndpoint=null;trajectoryEntityHit=false;
  net.minecraft.item.ItemStack held=mc.player.getHeldItemMainhand();
  net.minecraft.item.Item item=held.getItem();
  boolean bow=item instanceof net.minecraft.item.BowItem;
  boolean crossbow=item instanceof net.minecraft.item.CrossbowItem;
  boolean trident=item instanceof net.minecraft.item.TridentItem;
  boolean throwable=item instanceof net.minecraft.item.SnowballItem||item instanceof net.minecraft.item.EggItem||
   item instanceof net.minecraft.item.EnderPearlItem||item instanceof net.minecraft.item.PotionItem;
  if(!(bow||crossbow||trident||throwable))return;
  double speed=bow?3.0D:(crossbow?3.15D:(trident?2.5D:1.5D));
  if(bow){
   if(!mc.player.isHandActive()||mc.player.getActiveItemStack().getItem()!=item)speed=0.0D;
   else{
    float charge=Math.min(1.0F,mc.player.getItemInUseMaxCount()/20.0F);
    float draw=(charge*charge+2.0F*charge)/3.0F;
    speed*=draw;
   }
  }
  if(crossbow&&!net.minecraft.item.CrossbowItem.isCharged(held))speed=0.0D;
  if(speed<=0.05D)return;
  double gravity=(trident||item instanceof net.minecraft.item.PotionItem)?0.05D:0.03D;
  double drag=0.99D;
  net.minecraft.util.math.vector.Vector3d position=new net.minecraft.util.math.vector.Vector3d(
   mc.player.getPosX(),mc.player.getPosY()+mc.player.getEyeHeight()-0.10D,mc.player.getPosZ());
  TRAJECTORY_POINTS.add(position);
  net.minecraft.util.math.vector.Vector3d velocity=mc.player.getLookVec().normalize().scale(speed);
  boolean collided=false;
  // Expensive physics and ray traces run once per client tick, not once per rendered frame.
  for(int step=0;step<120&&!collided;step++){
   for(int sub=0;sub<4;sub++){
    net.minecraft.util.math.vector.Vector3d next=position.add(velocity.x*0.25D,velocity.y*0.25D,velocity.z*0.25D);
    net.minecraft.util.math.BlockRayTraceResult blockHit=mc.world.rayTraceBlocks(
     new net.minecraft.util.math.RayTraceContext(position,next,
      net.minecraft.util.math.RayTraceContext.BlockMode.COLLIDER,
      net.minecraft.util.math.RayTraceContext.FluidMode.NONE,mc.player));
    net.minecraft.util.math.vector.Vector3d collisionPoint=null;
    boolean entityCollision=false;
    double nearest=Double.POSITIVE_INFINITY;
    if(blockHit!=null&&blockHit.getType()!=net.minecraft.util.math.RayTraceResult.Type.MISS){
     collisionPoint=blockHit.getHitVec();nearest=position.squareDistanceTo(collisionPoint);
    }
    for(Entity target:nearbyEspEntities(mc)){
     if(target==mc.player||!target.isAlive()||target.isSpectator()||!target.canBeCollidedWith())continue;
     java.util.Optional<net.minecraft.util.math.vector.Vector3d> entityHit=
      target.getBoundingBox().grow(0.30D).rayTrace(position,next);
     if(entityHit.isPresent()){
      net.minecraft.util.math.vector.Vector3d point=entityHit.get();
      double distance=position.squareDistanceTo(point);
      if(distance<nearest){nearest=distance;collisionPoint=point;entityCollision=true;}
     }
    }
    if(collisionPoint!=null){
     TRAJECTORY_POINTS.add(collisionPoint);trajectoryEndpoint=collisionPoint;
     trajectoryEntityHit=entityCollision;collided=true;break;
    }
    TRAJECTORY_POINTS.add(next);position=next;
   }
   velocity=new net.minecraft.util.math.vector.Vector3d(velocity.x*drag,(velocity.y-gravity)*drag,velocity.z*drag);
  }
  if(!collided)trajectoryEndpoint=position;
 }
 private static void renderTrajectoryCache(MatrixStack matrices,com.mojang.blaze3d.vertex.IVertexBuilder vb,
  net.minecraft.util.math.vector.Vector3d view){
  for(int i=1;i<TRAJECTORY_POINTS.size();i++){
   net.minecraft.util.math.vector.Vector3d a=TRAJECTORY_POINTS.get(i-1),b=TRAJECTORY_POINTS.get(i);
   espLine(matrices,vb,a.x-view.x,a.y-view.y,a.z-view.z,b.x-view.x,b.y-view.y,b.z-view.z,0.96F,0.72F,1.0F);
  }
  if(trajectoryEndpoint!=null){
   double x=trajectoryEndpoint.x-view.x,y=trajectoryEndpoint.y-view.y,z=trajectoryEndpoint.z-view.z;
   double radius=trajectoryEntityHit?0.14D:0.10D;
   drawBox(matrices,vb,new net.minecraft.util.math.AxisAlignedBB(x-radius,y-radius,z-radius,x+radius,y+radius,z+radius),
    trajectoryEntityHit?1.0F:0.96F,trajectoryEntityHit?0.28F:0.72F,trajectoryEntityHit?0.28F:1.0F);
  }
 }""","runtime state")
h=once(h,"if(PlutanaSettings.nightLighting){",
        "if(PlutanaSettings.nightLighting||PlutanaSettings.caveViewer){","Cave Viewer")
h=once(h,"public static void renderEntityEsp(MatrixStack matrices, net.minecraft.client.renderer.ActiveRenderInfo camera){",
"""private static net.minecraft.entity.Entity freecamCamera=null;
 private static net.minecraft.entity.Entity remoteViewTarget=null;
 private static void updateFreecam(Minecraft mc){
  if(mc==null||mc.player==null||mc.world==null)return;
  if(!PlutanaSettings.renderFreecam){
   if(freecamCamera!=null&&!PlutanaSettings.renderRemoteView)mc.setRenderViewEntity(mc.player);
   freecamCamera=null;return;
  }
  if(freecamCamera==null||freecamCamera.getEntityWorld()!=mc.world){
   freecamCamera=new net.minecraft.entity.item.ArmorStandEntity(net.minecraft.entity.EntityType.ARMOR_STAND,mc.world);
   freecamCamera.setPosition(mc.player.getPosX(),mc.player.getPosY(),mc.player.getPosZ());
   freecamCamera.rotationYaw=mc.player.rotationYaw;freecamCamera.rotationPitch=mc.player.rotationPitch;
   freecamCamera.setNoGravity(true);
   remoteViewTarget=null;
  }
  mc.setRenderViewEntity(freecamCamera);
  if(mc.currentScreen!=null)return;
  double forward=(mc.gameSettings.keyBindForward.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindBack.isKeyDown()?1.0D:0.0D);
  double strafe=(mc.gameSettings.keyBindRight.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindLeft.isKeyDown()?1.0D:0.0D);
  double vertical=(mc.gameSettings.keyBindJump.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindSneak.isKeyDown()?1.0D:0.0D);
  double speed=mc.gameSettings.keyBindSprint.isKeyDown()?1.0D:(mc.gameSettings.keyBindSneak.isKeyDown()?0.18D:0.48D);
  double yaw=Math.toRadians(freecamCamera.rotationYaw);
  double dx=(-Math.sin(yaw)*forward+Math.cos(yaw)*strafe)*speed;
  double dz=(Math.cos(yaw)*forward+Math.sin(yaw)*strafe)*speed;
  freecamCamera.setPosition(freecamCamera.getPosX()+dx,freecamCamera.getPosY()+vertical*speed,freecamCamera.getPosZ()+dz);
 }
 private static void updateRemoteView(Minecraft mc){
  if(mc==null||mc.player==null||mc.world==null)return;
  if(PlutanaSettings.renderFreecam)return;
  if(!PlutanaSettings.renderRemoteView){
   if(remoteViewTarget!=null)mc.setRenderViewEntity(mc.player);
   remoteViewTarget=null;return;
  }
  if(remoteViewTarget==null||!remoteViewTarget.isAlive()||remoteViewTarget.getEntityWorld()!=mc.world){
   remoteViewTarget=null;
   if(mc.objectMouseOver instanceof net.minecraft.util.math.EntityRayTraceResult){
    net.minecraft.entity.Entity hit=((net.minecraft.util.math.EntityRayTraceResult)mc.objectMouseOver).getEntity();
    if(hit!=mc.player&&hit.isAlive())remoteViewTarget=hit;
   }
   if(remoteViewTarget==null){
    double nearest=256.0D;
    for(net.minecraft.entity.Entity candidate:nearbyEspEntities(mc)){
     if(candidate==mc.player||!candidate.isAlive())continue;
     double distance=mc.player.getDistanceSq(candidate);
     if(distance<nearest){nearest=distance;remoteViewTarget=candidate;}
    }
   }
  }
  if(remoteViewTarget!=null)mc.setRenderViewEntity(remoteViewTarget);
 }
 private static void updateNoLight(Minecraft mc){
  if(mc==null||mc.gameSettings==null)return;
  if(PlutanaSettings.noLight){
   if(originalGamma<0.0D)originalGamma=mc.gameSettings.gamma;
   mc.gameSettings.gamma=16.0D;
  }else if(originalGamma>=0.0D){
   mc.gameSettings.gamma=originalGamma;
   originalGamma=-1.0D;
  }
 }
 private static boolean isOreBlock(net.minecraft.block.Block block){
  return block instanceof net.minecraft.block.OreBlock||block==net.minecraft.block.Blocks.ANCIENT_DEBRIS;
 }
 private static int oreColor(net.minecraft.block.Block block){
  net.minecraft.util.ResourceLocation key=net.minecraft.util.registry.Registry.BLOCK.getKey(block);
  String id=key==null?"":key.getPath();
  if(id.contains("diamond"))return 0x43E8FF;
  if(id.contains("iron"))return 0xD8D5CF;
  if(id.contains("gold"))return 0xFFD34E;
  if(id.contains("coal"))return 0x9299A3;
  if(id.contains("lapis"))return 0x477DFF;
  if(id.contains("redstone"))return 0xFF4848;
  if(id.contains("emerald"))return 0x39E99A;
  if(id.contains("quartz"))return 0xF4E4CF;
  if(id.contains("ancient_debris"))return 0xB97855;
  return 0x62F28A;
 }
 private static void scanEspBlocks(Minecraft mc){
  if(mc==null||mc.player==null||mc.world==null)return;
  long tick=mc.player.ticksExisted;
  if(lastBlockEspScan==tick)return;
  lastBlockEspScan=tick;
  boolean active=PlutanaSettings.espChests||PlutanaSettings.espSigns||PlutanaSettings.espOres||
   PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled||PlutanaSettings.espSpawners||
   PlutanaSettings.espPortals||PlutanaSettings.renderSearch||PlutanaSettings.renderBaseFinder;
  if(!active){
   ESP_BLOCK_CACHE.clear();ESP_BLOCK_CACHE_NEXT.clear();espScanWorld=null;espScanCursor=0;return;
  }
  int radius=PlutanaSettings.espBlockRange;
  int centerX=mc.player.getPosition().getX(),centerZ=mc.player.getPosition().getZ();
  if(espScanWorld!=mc.world||espScanRadius!=radius||espScanCursor==0&&ESP_BLOCK_CACHE.isEmpty()||
     Math.abs(centerX-espScanCenterX)>8||Math.abs(centerZ-espScanCenterZ)>8){
   ESP_BLOCK_CACHE.clear();ESP_BLOCK_CACHE_NEXT.clear();espScanWorld=mc.world;
   espScanCenterX=centerX;espScanCenterZ=centerZ;espScanRadius=radius;espScanCursor=0;
  }
  final int diameter=radius*2+1;
  final int total=diameter*diameter*256;
  final int minX=espScanCenterX-radius,minZ=espScanCenterZ-radius;
  BlockPos.Mutable pos=new BlockPos.Mutable();
  // Keep the client tick bounded; scan the complete 1.16.5 build height
  // over several ticks and never force-load an unloaded chunk.
  int budget=4096;
  while(budget-->0&&espScanCursor<total){
   int y=espScanCursor&255;
   int column=espScanCursor>>>8;
   int xOffset=column%diameter;
   int zOffset=column/diameter;
   pos.setPos(minX+xOffset,y,minZ+zOffset);
   espScanCursor++;
   if(!mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false) != null)continue;
   net.minecraft.block.Block block=mc.world.getBlockState(pos).getBlock();
   boolean chest=block instanceof AbstractChestBlock;
   boolean trapped=block instanceof TrappedChestBlock;
   boolean ender=block instanceof EnderChestBlock;
   boolean other=block instanceof BarrelBlock||block instanceof ShulkerBoxBlock;
   boolean holiday=chest&&PlutanaSettings.espHolidayChests&&isHolidayChest(mc,pos);
   boolean storage=PlutanaSettings.espChests&&((chest&&(!trapped||PlutanaSettings.espTrappedChests)&&(!holiday||PlutanaSettings.espHolidayChests))||
    (ender&&PlutanaSettings.espEnderChests)||(other&&PlutanaSettings.espOtherContainers));
   boolean sign=PlutanaSettings.espSigns&&block instanceof AbstractSignBlock;
   boolean ore=(PlutanaSettings.espOres||PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)&&isOreBlock(block);
   boolean spawner=PlutanaSettings.espSpawners&&block==net.minecraft.block.Blocks.SPAWNER;
   boolean portal=PlutanaSettings.espPortals&&(block==net.minecraft.block.Blocks.NETHER_PORTAL||
    block==net.minecraft.block.Blocks.END_PORTAL||block==net.minecraft.block.Blocks.END_GATEWAY);
   boolean search=PlutanaSettings.renderSearch&&(ore||spawner||chest||ender||other||block instanceof BarrelBlock);
   boolean base=PlutanaSettings.renderBaseFinder&&(chest||ender||other||block instanceof BarrelBlock||
    block instanceof net.minecraft.block.AbstractFurnaceBlock||block instanceof net.minecraft.block.CraftingTableBlock||
    block instanceof AbstractSignBlock||block instanceof net.minecraft.block.DoorBlock||block instanceof net.minecraft.block.BedBlock||
    block instanceof net.minecraft.block.RedstoneWireBlock||block instanceof net.minecraft.block.RepeaterBlock||
    block instanceof net.minecraft.block.ComparatorBlock);
   if(storage||sign||ore||spawner||portal||search||base)ESP_BLOCK_CACHE_NEXT.add(pos.toImmutable());
  }
  if(espScanCursor>=total){
   ESP_BLOCK_CACHE.clear();
   ESP_BLOCK_CACHE.addAll(ESP_BLOCK_CACHE_NEXT);
   ESP_BLOCK_CACHE_NEXT.clear();
   espScanCursor=0;
  }
 }
 private static void renderXrayTerrain(Minecraft mc,MatrixStack matrices,net.minecraft.client.renderer.ActiveRenderInfo camera){
  if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||camera==null||ESP_BLOCK_CACHE.isEmpty())return;
  net.minecraft.util.math.vector.Vector3d view=camera.getProjectedView();
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();
  net.minecraft.client.renderer.RenderType lines=PLUTANA_ESP_LINES;
  com.mojang.blaze3d.vertex.IVertexBuilder vb=buffers.getBuffer(lines);
  RenderSystem.enableBlend();RenderSystem.defaultBlendFunc();
  RenderSystem.disableDepthTest();RenderSystem.depthFunc(GL11.GL_ALWAYS);RenderSystem.depthMask(false);RenderSystem.disableCull();RenderSystem.lineWidth(1.8F);
  for(BlockPos pos:ESP_BLOCK_CACHE){
   if(!mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false) != null)continue;
   net.minecraft.block.BlockState state=mc.world.getBlockState(pos);
   net.minecraft.block.Block block=state.getBlock();
   if(!isOreBlock(block))continue;
   net.minecraft.util.math.shapes.VoxelShape shape=state.getShape(mc.world,pos);
   if(shape==null||shape.isEmpty())continue;
   net.minecraft.util.math.AxisAlignedBB local=shape.getBoundingBox();
   net.minecraft.util.math.AxisAlignedBB box=local.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.0125D);
   int color=oreColor(block);drawBox(matrices,vb,box,((color>>16)&255)/255.0F,((color>>8)&255)/255.0F,(color&255)/255.0F);
  }
  buffers.finish(lines);
  RenderSystem.depthMask(true);RenderSystem.depthFunc(GL11.GL_LEQUAL);RenderSystem.enableDepthTest();RenderSystem.enableCull();RenderSystem.lineWidth(1.0F);
  RenderSystem.disableBlend();RenderSystem.enableTexture();RenderSystem.enableLighting();
 }
 private static void xrayEdge(net.minecraft.client.renderer.BufferBuilder b,net.minecraft.util.math.vector.Matrix4f m,
  double ax,double ay,double az,double bx,double by,double bz,float r,float g,float bl,float a){
  b.pos(m,(float)ax,(float)ay,(float)az).color(r,g,bl,a).endVertex();
  b.pos(m,(float)bx,(float)by,(float)bz).color(r,g,bl,a).endVertex();
 }
 private static void xrayFace(net.minecraft.client.renderer.BufferBuilder b,net.minecraft.util.math.vector.Matrix4f m,
  float ax,float ay,float az,float bx,float by,float bz,float cx,float cy,float cz,float dx,float dy,float dz,
  float r,float g,float bl,float a){
  b.pos(m,ax,ay,az).color(r,g,bl,a).endVertex();b.pos(m,bx,by,bz).color(r,g,bl,a).endVertex();
  b.pos(m,cx,cy,cz).color(r,g,bl,a).endVertex();b.pos(m,dx,dy,dz).color(r,g,bl,a).endVertex();
 }
 public static void renderEntityEsp(MatrixStack matrices, net.minecraft.client.renderer.ActiveRenderInfo camera){""","ESP render insertion")
h=once(h,
"""  if(!PlutanaSettings.entityEsp||PlutanaSettings.espMode==0||mc==null||mc.world==null||mc.player==null||camera==null)return;
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();""",
"""  if(mc==null||mc.world==null||mc.player==null||camera==null)return;
  updateNoLight(mc);
  PlutanaSeedManager.update(mc);
  boolean drawLiving=(PlutanaSettings.entityEsp&&PlutanaSettings.espMode!=0)||PlutanaSettings.renderProphuntEsp;
  boolean drawObjects=PlutanaSettings.espItems||PlutanaSettings.espChests||PlutanaSettings.espSigns||PlutanaSettings.espOres||PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled||PlutanaSettings.espSpawners||PlutanaSettings.espPortals||PlutanaSettings.renderSearch||PlutanaSettings.renderBaseFinder;
  boolean drawTrajectory=PlutanaSettings.renderTrajectories;
  if(!drawLiving&&!drawObjects&&!drawTrajectory)return;
  scanEspBlocks(mc);
  renderXrayTerrain(mc,matrices,camera);
  // ESP is intentionally rendered in a depth-independent pass so boxes,
  // skeleton overlays, and block markers remain visible behind world geometry.
  RenderSystem.enableBlend();RenderSystem.defaultBlendFunc();RenderSystem.lineWidth(2.5F);
  // Force depth-independent rendering explicitly; RenderType state alone is not enough when Minecraft flushes shared buffers.
  RenderSystem.disableDepthTest();RenderSystem.depthFunc(GL11.GL_ALWAYS);RenderSystem.depthMask(false);RenderSystem.disableCull();
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();""","ESP render gate")
anchor="  for(Entity e:nearbyEspEntities(mc)){"
pos=h.find(anchor, h.find("boolean drawObjects="))
if pos<0:
  # The base Hooks source still has the original world iteration. Replace that
  # loop header with the cached snapshot rather than failing before compilation.
  anchor="  for(Entity e:mc.world.getAllEntities()){"
  pos=h.find(anchor, h.find("boolean drawObjects="))
if pos<0: raise SystemExit("dropped item ESP: renderer entity loop not found in either source form")
insert="""  if(PlutanaSettings.renderTrajectories){
    updateTrajectoryCache(mc);
    renderTrajectoryCache(matrices,vb,view);
   }
"""
h=h[:pos]+insert+anchor+h[pos+len(anchor):]
h=once(h,
"""  buffers.finish(lines);
  RenderSystem.lineWidth(1.0F);RenderSystem.enableDepthTest();RenderSystem.disableBlend();RenderSystem.enableTexture();
 }
 private static void espLine""",
"""  for(BlockPos pos:ESP_BLOCK_CACHE){
   if(!mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false) != null)continue;
   net.minecraft.block.BlockState state=mc.world.getBlockState(pos);
   net.minecraft.util.math.shapes.VoxelShape voxel=state.getShape(mc.world,pos);
   if(voxel==null||voxel.isEmpty())continue;
   net.minecraft.util.math.AxisAlignedBB shape=voxel.getBoundingBox();
   net.minecraft.util.math.AxisAlignedBB box=shape.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.015D);
   boolean chest=state.getBlock() instanceof AbstractChestBlock;
   boolean holiday=chest&&PlutanaSettings.espHolidayChests&&isHolidayChest(mc,pos);
   boolean trapped=state.getBlock() instanceof TrappedChestBlock;
   boolean ender=state.getBlock() instanceof EnderChestBlock;
   boolean container=state.getBlock() instanceof BarrelBlock||state.getBlock() instanceof ShulkerBoxBlock;
   net.minecraft.block.Block block=state.getBlock();
   boolean ore=(PlutanaSettings.espOres||PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)&&isOreBlock(block);
   boolean spawner=PlutanaSettings.espSpawners&&block==net.minecraft.block.Blocks.SPAWNER;
   boolean portal=PlutanaSettings.espPortals&&(block==net.minecraft.block.Blocks.NETHER_PORTAL||block==net.minecraft.block.Blocks.END_PORTAL||block==net.minecraft.block.Blocks.END_GATEWAY);
   boolean storage=PlutanaSettings.espChests&&((chest&&(!trapped||PlutanaSettings.espTrappedChests)&&(!holiday||PlutanaSettings.espHolidayChests))||
    (ender&&PlutanaSettings.espEnderChests)||(container&&PlutanaSettings.espOtherContainers));
   boolean sign=PlutanaSettings.espSigns&&block instanceof AbstractSignBlock;
   boolean search=PlutanaSettings.renderSearch&&(ore||spawner||chest||ender||container);
   boolean base=PlutanaSettings.renderBaseFinder&&(chest||ender||container||block instanceof BarrelBlock||
    block instanceof net.minecraft.block.AbstractFurnaceBlock||block instanceof net.minecraft.block.CraftingTableBlock||
    block instanceof AbstractSignBlock||block instanceof net.minecraft.block.DoorBlock||block instanceof net.minecraft.block.BedBlock||
    block instanceof net.minecraft.block.RedstoneWireBlock||block instanceof net.minecraft.block.RepeaterBlock||
    block instanceof net.minecraft.block.ComparatorBlock);
   if(!(storage||sign||ore||spawner||portal||search||base))continue;
   float cr=holiday?1.0F:(trapped?1.0F:(ender?0.55F:(container?0.25F:0.25F)));
   float cg=holiday?0.18F:(trapped?0.28F:(ender?0.25F:(container?0.78F:0.78F)));
   float cb=holiday?0.12F:(trapped?0.12F:(ender?1.0F:(container?1.0F:0.20F)));
   if(ore){int color=oreColor(block);cr=((color>>16)&255)/255.0F;cg=((color>>8)&255)/255.0F;cb=(color&255)/255.0F;}
   if(spawner){cr=0.75F;cg=0.30F;cb=1.0F;}
   if(portal){cr=0.25F;cg=0.55F;cb=1.0F;}
   drawBox(matrices,vb,box,cr,cg,cb);
   if((PlutanaSettings.espChestTracers&& (chest||ender||container))||ore||spawner||portal){
    double tx=(box.minX+box.maxX)*0.5D,ty=(box.minY+box.maxY)*0.5D,tz=(box.minZ+box.maxZ)*0.5D;
    espLine(matrices,vb,0.0D,0.0D,0.0D,tx,ty,tz,cr,cg,cb);
   }
  }
  buffers.finish(lines);
  // Restore vanilla state after the ESP batch so later world/UI passes are unaffected.
  RenderSystem.depthMask(true);RenderSystem.depthFunc(GL11.GL_LEQUAL);RenderSystem.enableDepthTest();RenderSystem.enableCull();
  RenderSystem.lineWidth(1.0F);RenderSystem.disableBlend();RenderSystem.enableTexture();RenderSystem.enableLighting();
 }
 private static void drawBox(MatrixStack m,com.mojang.blaze3d.vertex.IVertexBuilder b,net.minecraft.util.math.AxisAlignedBB bb,float r,float g,float bl){
  double x0=bb.minX,y0=bb.minY,z0=bb.minZ,x1=bb.maxX,y1=bb.maxY,z1=bb.maxZ;
  espLine(m,b,x0,y0,z0,x1,y0,z0,r,g,bl);espLine(m,b,x0,y0,z0,x0,y1,z0,r,g,bl);
  espLine(m,b,x0,y0,z0,x0,y0,z1,r,g,bl);espLine(m,b,x1,y1,z1,x0,y1,z1,r,g,bl);
  espLine(m,b,x1,y1,z1,x1,y0,z1,r,g,bl);espLine(m,b,x1,y1,z1,x1,y1,z0,r,g,bl);
  espLine(m,b,x1,y0,z0,x1,y1,z0,r,g,bl);espLine(m,b,x1,y0,z0,x1,y0,z1,r,g,bl);
  espLine(m,b,x0,y1,z0,x1,y1,z0,r,g,bl);espLine(m,b,x0,y1,z0,x0,y1,z1,r,g,bl);
  espLine(m,b,x0,y0,z1,x1,y0,z1,r,g,bl);espLine(m,b,x0,y0,z1,x0,y1,z1,r,g,bl);
 }
 private static void espLine""","block ESP and line state")
# Make the no-light setting affect actual world rendering (full-bright and AO off).
h=once(h,"  updateNightLighting(mc);",
        "  updateNightLighting(mc);updateNoLight(mc);","No Light tick hook")
h=h.replace("  updateExtraCombat(mc);\n  long tick=", "  updateExtraCombat(mc);\n  updateFreecam(mc);\n  updateRemoteView(mc);\n  long tick=", 1)
# The entity ESP must use the explicit GL_ALWAYS render type. Vanilla
# RenderType.getLines() depth-tests against opaque world geometry.
h=once(h,"net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();",
       "net.minecraft.client.renderer.RenderType lines=PLUTANA_ESP_LINES;",
       "through-wall entity ESP render type")
hooks_path.write_text(h,encoding="utf-8")

# Keep the real player stationary while Freecam reads the same physical key states.
input_path=next(root.rglob("MovementInputFromOptions.java"))
input_src=add_import(input_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
input_method=re.search(r"public\s+void\s+tick\s*\([^)]*\)",input_src,re.S)
if input_method:
    op,cl=method_bounds(input_src,input_method)
    if "PlutanaSettings.renderFreecam" not in input_src[op:cl]:
        input_src=input_src[:cl]+"\n        if (PlutanaSettings.renderFreecam) { this.forwardImpulse=0.0F; this.leftImpulse=0.0F; this.jumping=false; this.shiftKeyDown=false; }\n    "+input_src[cl:]
        input_path.write_text(input_src,encoding="utf-8")
else:
    print("WARNING: MovementInputFromOptions.tick not found; Freecam player-input lock skipped.")

# Disable fog at its actual 1.16.5 fog setup point.
fog_path=next(root.rglob("FogRenderer.java"))
fog=fog_path.read_text(encoding="utf-8")
fog=add_import(fog,"com.plutana.client.PlutanaSettings")
fog=add_import(fog,"com.mojang.blaze3d.systems.RenderSystem")
matches=list(re.finditer(r"(?:public|protected)\s+static\s+void\s+setupFog\s*\([^)]*\)",fog,re.S))
if not matches: raise SystemExit("Could not locate FogRenderer.setupFog")
for m in reversed(matches):
    op,cl=method_bounds(fog,m)
    if "PlutanaSettings.noFog" not in fog[op:cl]:
        fog=fog[:op+1]+"\n        if (PlutanaSettings.noFog) { RenderSystem.disableFog(); return; }\n"+fog[op+1:]
fog_path.write_text(fog,encoding="utf-8")

# Hide the background drawn by vanilla screens, without hiding menu widgets.
screen_base=next(root.rglob("Screen.java"))
base=screen_base.read_text(encoding="utf-8")
base=add_import(base,"com.plutana.client.PlutanaSettings")
m=re.search(r"(?:public|protected)\s+void\s+renderBackground\s*\([^)]*\)",base,re.S)
if not m: raise SystemExit("Could not locate base Screen.renderBackground")
op,cl=method_bounds(base,m)
if "PlutanaSettings.noGuiBackground" not in base[op:cl]:
    base=base[:op+1]+"\n        if (PlutanaSettings.noGuiBackground) return;\n"+base[op+1:]
screen_base.write_text(base,encoding="utf-8")

# Wire the simple render toggles into the actual 1.16.5 render methods.
def inject_render_guard(file_name, method_name, setting_name):
    path=next(root.rglob(file_name))
    source=add_import(path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
    matches=list(re.finditer(r"(?:(?:public|protected|private)\s+)?(?:static\s+)?void\s+"+re.escape(method_name)+r"\s*\([^)]*\)",source,re.S))
    if not matches:
        print("WARNING: render hook not found: "+file_name+"."+method_name)
        return
    for match in reversed(matches):
        op,cl=method_bounds(source,match)
        body=source[op+1:cl]
        marker="PlutanaSettings."+setting_name
        if marker not in body:
            source=source[:op+1]+"\n        if ("+marker+") return;\n"+source[op+1:]
    path.write_text(source,encoding="utf-8")

# CameraNoClip bypasses only the third-person camera's block-distance clipping.
camera_path=next(root.rglob("ActiveRenderInfo.java"))
camera_src=add_import(camera_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
zoom_match=re.search(r"private\s+double\s+getMaxZoom\s*\(([^)]*)\)",camera_src,re.S)
if zoom_match:
    zoom_arg=re.search(r"double\s+(\w+)",zoom_match.group(1))
    if zoom_arg:
        op,cl=method_bounds(camera_src,zoom_match)
        if "PlutanaSettings.renderCameraNoClip" not in camera_src[op:cl]:
            camera_src=camera_src[:op+1]+"\n        if (PlutanaSettings.renderCameraNoClip) return "+zoom_arg.group(1)+";\n"+camera_src[op+1:]
            camera_path.write_text(camera_src,encoding="utf-8")
    else:
        print("WARNING: ActiveRenderInfo.getMaxZoom parameter not found; CameraNoClip hook skipped.")
else:
    print("WARNING: ActiveRenderInfo.getMaxZoom not found; CameraNoClip hook skipped.")

# TrueSight is client-only: make invisible entities visible to the local renderer.
entity_path=next(root.rglob("Entity.java"))
entity_src=add_import(entity_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
invisible_match=re.search(r"public\s+boolean\s+isInvisibleTo\s*\([^)]*\)",entity_src,re.S)
if invisible_match:
    op,cl=method_bounds(entity_src,invisible_match)
    if "PlutanaSettings.renderTrueSight" not in entity_src[op:cl]:
        entity_src=entity_src[:op+1]+"\n        if (PlutanaSettings.renderTrueSight) return false;\n"+entity_src[op+1:]
        entity_path.write_text(entity_src,encoding="utf-8")
else:
    print("WARNING: Entity.isInvisibleTo was not found; TrueSight hook skipped.")

inject_render_guard("GameRenderer.java","bobHurt","renderNoHurtcam")
inject_render_guard("WorldRenderer.java","renderSnowAndRain","renderNoWeather")

# AntiBlind removes only the blindness-driven fog condition; ordinary distance fog
# remains controlled by the separate No Fog option.
fog_anti=next(root.rglob("FogRenderer.java"))
anti=add_import(fog_anti.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
fog_methods=list(re.finditer(r"(?:public|protected)\s+static\s+void\s+setupFog\s*\([^)]*\)",anti,re.S))
if fog_methods:
    anti_patched=False
    for fm in reversed(fog_methods):
        op,cl=method_bounds(anti,fm)
        body=anti[op+1:cl]
        updated=re.sub(r"(\w+)\.isPotionActive\(Effects\.BLINDNESS\)",
                       r"(!PlutanaSettings.renderAntiBlind && \1.isPotionActive(Effects.BLINDNESS))",body)
        if updated!=body:
            anti=anti[:op+1]+updated+anti[cl:]
            anti_patched=True
    if anti_patched:
        fog_anti.write_text(anti,encoding="utf-8")
    else:
        print("WARNING: blindness condition not found in FogRenderer.setupFog overloads; AntiBlind hook skipped.")
else:
    print("WARNING: FogRenderer.setupFog not found; AntiBlind hook skipped.")

for overlay_method in ["renderPumpkin","renderPortalOverlay"]:
    inject_render_guard("IngameGui.java",overlay_method,"renderNoOverlay")
for overlay_method in ["renderScreenEffect","renderFire","renderWater"]:
    inject_render_guard("OverlayRenderer.java",overlay_method,"renderNoOverlay")

# NameTags, HealthTags and NameProtect operate on the actual vanilla name-tag renderer.
renderer_path=next(root.rglob("EntityRenderer.java"))
renderer_src=add_import(renderer_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
show_match=re.search(r"protected\s+boolean\s+shouldShowName\s*\(([^)]*)\)",renderer_src,re.S)
if show_match:
    show_arg=re.search(r"(\w+)\s*$",show_match.group(1))
    if show_arg:
        op,cl=method_bounds(renderer_src,show_match)
        if "PlutanaSettings.renderNameTags" not in renderer_src[op:cl]:
            renderer_src=renderer_src[:op+1]+"\n        if (PlutanaSettings.renderNameTags && "+show_arg.group(1)+" instanceof net.minecraft.entity.LivingEntity) return true;\n"+renderer_src[op+1:]
render_name=re.search(r"protected\s+void\s+renderNameTag\s*\(([^)]*)\)",renderer_src,re.S)
if render_name:
    args=[x.strip().split()[-1] for x in render_name.group(1).split(",") if x.strip()]
    if len(args)>=2:
        entity_arg,text_arg=args[0],args[1]
        op,cl=method_bounds(renderer_src,render_name)
        body=renderer_src[op+1:cl]
        marker="PlutanaSettings.renderHealthTags"
        if marker not in body:
            code="""
        if ("""+entity_arg+""" instanceof net.minecraft.entity.LivingEntity) {
            net.minecraft.entity.LivingEntity living = (net.minecraft.entity.LivingEntity)"""+entity_arg+""";
            if (PlutanaSettings.renderHealthTags)
                """+text_arg+""" = new net.minecraft.util.text.StringTextComponent("""+text_arg+""".getString() + " §c" + String.format(java.util.Locale.ROOT, "%.1f", living.getHealth()));
            if (PlutanaSettings.renderNameProtect && """+entity_arg+""" == net.minecraft.client.Minecraft.getInstance().player)
                """+text_arg+""" = new net.minecraft.util.text.StringTextComponent("You");
        }
"""
            renderer_src=renderer_src[:op+1]+code+renderer_src[op+1:]
    else:
        print("WARNING: EntityRenderer.renderNameTag arguments could not be parsed.")
else:
    print("WARNING: EntityRenderer.renderNameTag not found; name-tag options skipped.")
renderer_path.write_text(renderer_src,encoding="utf-8")

# Radar: render nearby loaded entities on the actual in-game HUD.
hooks=hooks_path.read_text(encoding="utf-8")
if "public static void renderRadar(MatrixStack matrices)" not in hooks:
    radar_method="""
 public static void renderRadar(MatrixStack matrices){
  Minecraft mc=Minecraft.getInstance();
  if(mc==null||mc.player==null||mc.world==null||mc.gameSettings.hideGUI)return;
  if(!PlutanaSettings.renderRadar&&!PlutanaSettings.renderPlayerFinder)return;
  int size=84, margin=8, left=mc.getMainWindow().getScaledWidth()-size-margin, top=margin;
  int cx=left+size/2, cy=top+size/2, radius=34;
  net.minecraft.client.gui.AbstractGui.fill(matrices,left,top,left+size,top+size,0x9906090D);
  net.minecraft.client.gui.AbstractGui.fill(matrices,cx-1,cy-radius,cx+1,cy+radius,0x66FFFFFF);
  net.minecraft.client.gui.AbstractGui.fill(matrices,cx-radius,cy-1,cx+radius,cy+1,0x66FFFFFF);
  net.minecraft.client.gui.AbstractGui.fill(matrices,cx-2,cy-2,cx+2,cy+2,0xFFFFFFFF);
  double yaw=Math.toRadians(mc.player.rotationYaw), scale=radius/32.0D;
  for(Entity e:nearbyEspEntities(mc)){
   if(e==mc.player||!e.isAlive())continue;
   if(PlutanaSettings.renderPlayerFinder&&!PlutanaSettings.renderRadar&&!(e instanceof net.minecraft.entity.player.PlayerEntity))continue;
   double dx=e.getPosX()-mc.player.getPosX(), dz=e.getPosZ()-mc.player.getPosZ();
   if(dx*dx+dz*dz>1024.0D)continue;
   double rx=(dx*Math.cos(yaw)-dz*Math.sin(yaw))*scale;
   double rz=(dx*Math.sin(yaw)+dz*Math.cos(yaw))*scale;
   int px=cx+(int)Math.round(Math.max(-radius,Math.min(radius,rx)));
   int py=cy+(int)Math.round(Math.max(-radius,Math.min(radius,rz)));
   int color=e instanceof net.minecraft.entity.player.PlayerEntity?0xFFFF5555:
    (e instanceof LivingEntity?0xFFFFC04A:0xFF55CCFF);
   net.minecraft.client.gui.AbstractGui.fill(matrices,px-1,py-1,px+2,py+2,color);
  }
  if(PlutanaSettings.renderPlayerFinder&&finderExpireTick>=mc.player.ticksExisted){
   double dx=finderX-mc.player.getPosX(),dz=finderZ-mc.player.getPosZ();
   double rx=dx*Math.cos(yaw)-dz*Math.sin(yaw),rz=dx*Math.sin(yaw)+dz*Math.cos(yaw);
   double length=Math.sqrt(rx*rx+rz*rz);
   if(length>0.001D){int fx=cx+(int)Math.round(rx/length*(radius-4)),fy=cy+(int)Math.round(rz/length*(radius-4));
    net.minecraft.client.gui.AbstractGui.fill(matrices,fx-3,fy-3,fx+4,fy+4,0xFFFF3333);}
  }
  if(mc.fontRenderer!=null)mc.fontRenderer.drawStringWithShadow(matrices,"N",cx-2,top+3,0xFFFFFFFF);
 }
"""
    hooks=hooks[:hooks.rfind("}")]+radar_method+"\n"+hooks[hooks.rfind("}"):]
    if "private static double finderX" not in hooks:
        finder_code="""
 private static double finderX=0.0D,finderY=0.0D,finderZ=0.0D;
 private static long finderExpireTick=-1L;
 public static void recordPlayerFinder(double x,double y,double z){
  Minecraft mc=Minecraft.getInstance();
  if(!PlutanaSettings.renderPlayerFinder||mc==null||mc.player==null)return;
  if(Math.abs(mc.player.getPosX()-x)>250.0D||Math.abs(mc.player.getPosZ()-z)>250.0D){
   finderX=x;finderY=y;finderZ=z;finderExpireTick=mc.player.ticksExisted+600L;
  }
 }
"""
        hooks=hooks[:hooks.rfind("}")]+finder_code+"\n"+hooks[hooks.rfind("}"):]
    hooks_path.write_text(hooks,encoding="utf-8")
ingame=next(root.rglob("IngameGui.java"))
gui=add_import(ingame.read_text(encoding="utf-8"),"com.plutana.client.PlutanaHooks")
gui_methods=list(re.finditer(r"(?:(?:public|protected|private)\s+)?void\s+render\s*\([^)]*\)",gui,re.S))
if gui_methods:
    gm=gui_methods[0]
    sig=gm.group(0)
    matrix=re.search(r"MatrixStack\s+(\w+)",sig)
    if matrix:
        op,cl=method_bounds(gui,gm)
        if "PlutanaHooks.renderRadar(" not in gui[op:cl]:
            gui=gui[:cl]+"\n        PlutanaHooks.renderRadar("+matrix.group(1)+");\n    "+gui[cl:]
            ingame.write_text(gui,encoding="utf-8")
    else:
        print("WARNING: HUD render signature found but MatrixStack parameter was not identified.")
else:
    print("WARNING: IngameGui.renderGameOverlay was not found; Radar hook skipped.")

# PlayerFinder listens to the two 1.16.5 server packets used for distant sound/effect locations.
network_path=next(root.rglob("ClientPlayNetHandler.java"))
network_src=add_import(network_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaHooks")
for method_name,call_builder in [
 ("handleSoundEvent",lambda arg:"PlutanaHooks.recordPlayerFinder("+arg+".getX(),"+arg+".getY(),"+arg+".getZ());"),
 ("handleLevelEvent",lambda arg:"{ net.minecraft.util.math.BlockPos p="+arg+".getPos(); PlutanaHooks.recordPlayerFinder(p.getX()+0.5D,p.getY()+0.5D,p.getZ()+0.5D); }")
]:
    method=re.search(r"public\s+void\s+"+method_name+r"\s*\(([^)]*)\)",network_src,re.S)
    if method:
        arg=method.group(1).strip().split()[-1]
        op,cl=method_bounds(network_src,method)
        marker="PlutanaHooks.recordPlayerFinder("
        if marker not in network_src[op:cl]:
            network_src=network_src[:op+1]+"\n        "+call_builder(arg)+"\n"+network_src[op+1:]
    else:
        print("WARNING: ClientPlayNetHandler."+method_name+" not found; PlayerFinder packet hook skipped.")
network_path.write_text(network_src,encoding="utf-8")

# Connect ESP drawing to the real 1.16.5 world render pass. Without this call,
# the entity/block/trajectory helpers compile but never draw a single frame.
world_renderer=next(root.rglob("WorldRenderer.java"))
wr=world_renderer.read_text(encoding="utf-8")
wr=add_import(wr,"com.plutana.client.PlutanaSettings")
wr=add_import(wr,"com.plutana.client.PlutanaHooks")
wr=add_import(wr,"com.mojang.blaze3d.systems.RenderSystem")
render_candidates=[]
for candidate in re.finditer(r"(?:(?:public|protected|private)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(([^)]*)\)",wr,re.S):
    params=candidate.group(1)
    if "MatrixStack" in params and "ActiveRenderInfo" in params:
        pieces=[p.strip() for p in params.split(",")]
        matrix_name=next((p.split()[-1] for p in pieces if "MatrixStack" in p),None)
        camera_name=next((p.split()[-1] for p in pieces if "ActiveRenderInfo" in p),None)
        if matrix_name and camera_name:
            render_candidates.append((candidate,matrix_name,camera_name))
if len(render_candidates)!=1:
    raise SystemExit("ESP world render hook: expected exactly one WorldRenderer method with MatrixStack and ActiveRenderInfo; found "+str(len(render_candidates)))
render_match,matrix_name,camera_name=render_candidates[0]
rop,rcl=method_bounds(wr,render_match)
render_body=wr[rop+1:rcl]
esp_call="PlutanaHooks.renderEntityEsp("+matrix_name+", "+camera_name+");"
if esp_call not in render_body:
    render_body=render_body.rstrip()+"\n        "+esp_call+"\n    "
    wr=wr[:rop+1]+render_body+wr[rcl:]
# Find the mapped render method from its actual argument types; MCP can
# rename the method independently of its signature.
render_methods=[]
for candidate in re.finditer(r"(?:(?:public|protected|private)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(",wr):
    close=wr.find(")",candidate.end())
    if close<0:
        continue
    signature=wr[candidate.start():close+1]
    if "MatrixStack" in signature and "ActiveRenderInfo" in signature:
        render_methods.append(candidate)
if not render_methods:
    # Cave Viewer is optional. MCP mappings can rename or reshape this render
    # signature between environments; never abort the entire client build for
    # this optional hook. The setting remains safely disabled unless hooked.
    print("WARNING: could not identify the optional WorldRenderer Cave Viewer hook; skipping it.")
else:
    rm=render_methods[0]
    op,cl=method_bounds(wr,rm)
    body=wr[op+1:cl]
    if "PlutanaSettings.caveViewer" not in body:
        body=body.replace("RenderSystem.enableDepthTest();",
                          "if (!PlutanaSettings.caveViewer) RenderSystem.enableDepthTest();")
        body=body.replace("RenderSystem.enableLighting();",
                          "if (!PlutanaSettings.noLight) RenderSystem.enableLighting();")
        body="\n        if (PlutanaSettings.noLight) RenderSystem.disableLighting();\n        if (PlutanaSettings.caveViewer) RenderSystem.disableDepthTest();\n"+body
        body=body.rstrip()+"\n        if (PlutanaSettings.noLight) RenderSystem.enableLighting();\n        if (PlutanaSettings.caveViewer) RenderSystem.enableDepthTest();\n    "
        wr=wr[:op+1]+body+wr[cl:]
world_renderer.write_text(wr,encoding="utf-8")

client_handler = next(root.rglob("ClientPlayNetHandler.java"))
client_src = add_import(client_handler.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSeedManager")
chat_pattern = r"public\s+void\s+handleChat\s*\(\s*SChatPacket\s+(\w+)\s*\)"
chat_match = re.search(chat_pattern, client_src, re.S)
if not chat_match:
    raise SystemExit("Could not locate ClientPlayNetHandler.handleChat(SChatPacket)")
packet_name = chat_match.group(1)
chat_open, chat_close = method_bounds(client_src, chat_match)
chat_body = client_src[chat_open + 1:chat_close]
if "PlutanaSeedManager.acceptSystemMessage" not in chat_body:
    chat_body = "\n        if (" + packet_name + ".isSystem() && " + packet_name + ".getChatComponent() != null) { PlutanaSeedManager.acceptSystemMessage(" + packet_name + ".getChatComponent().getString()); }\n" + chat_body
    client_src = client_src[:chat_open + 1] + chat_body + client_src[chat_close:]
client_handler.write_text(client_src, encoding="utf-8")

print("Installed active world-pass rendering for 3D entity boxes, chest/ore/block ESP and projectile trajectories; retained No Fog, No Light and Cave Viewer.")
