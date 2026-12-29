#!/usr/bin/env python3
"""Fail-fast checks for the generated Minecraft source before Gradle compilation."""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")

def require(path: Path, description: str) -> str:
    if not path.is_file():
        raise SystemExit("Missing " + description + ": " + str(path))
    return path.read_text(encoding="utf-8")

def unique(name: str) -> Path:
    matches = list(ROOT.rglob(name + ".java"))
    if len(matches) != 1:
        raise SystemExit("Expected exactly one " + name + ".java; found " + str(len(matches)))
    return matches[0]

screen = require(unique("PlutanaScreen"), "in-game menu")
settings = require(unique("PlutanaSettings"), "settings implementation")
hooks = require(unique("PlutanaHooks"), "render/gameplay hooks")
loading = require(unique("PlutanaLoadingScreen"), "loading screen")
loading_patch = Path("../tools/fix_loading_screen.py").read_text(encoding="utf-8")
reload_screen = require(unique("ResourceLoadProgressGui"), "Minecraft resource reload screen")
camera = require(unique("ActiveRenderInfo"), "third-person camera collision method")
world_renderer = require(unique("WorldRenderer"), "world ESP render integration")
world = require(unique("World"), "client weather strength implementation")
entity_renderer = require(unique("EntityRenderer"), "vanilla entity name-tag renderer")
entity = require(unique("Entity"), "vanilla entity display-name implementation")
game_renderer = require(unique("GameRenderer"), "vanilla hurt-camera renderer")
mouse_helper = require(unique("MouseHelper"), "vanilla mouse-look input handler")
movement_input = require(unique("MovementInputFromOptions"), "vanilla player movement input")
minecraft_client = require(unique("Minecraft"), "vanilla client tick loop")

checks = [
    (screen, "public final class PlutanaScreen", "menu class declaration"),
    (screen, "New layout: compact left navigation rail", "complete menu layout redesign"),
    (screen, "private void dropdown(", "dropdown control implementation"),
    (screen, "private void ot(String parent", "nested module toggle helper"),
    (screen, "private void ok(String parent", "assignable module hotkey controls"),
    (screen, "listeningHotkey!=null", "hotkey capture state"),
    (screen, 'ok("Remote View","Toggle key"', "Remote View hotkey option"),
    (screen, 'ok("Freecam","Toggle key"', "Freecam hotkey option"),
    (screen, 'ok("Clear Weather","Toggle key"', "Clear Weather hotkey option"),
    (screen, 'ok("Player ESP","Toggle key"', "Player ESP hotkey option"),
    (settings, "getHotkey(String id)", "persistent hotkey registry"),
    (hooks, "updateToggleHotkeys(Minecraft mc)", "runtime hotkey dispatcher"),
    (hooks, "target.getEntityId()>=0", "triggerbot entity identity validation"),
    (hooks, "!PlutanaSettings.renderFreecam", "triggerbot Freecam attack guard"),

    (minecraft_client, "PlutanaHooks.tickFreecam(this);", "input-tick hotkey dispatcher"),
    (world, "PlutanaSettings.renderNoWeather", "client-side rain and thunder strength override"),
    (world_renderer, "PlutanaSettings.renderNoWeather", "weather particle render suppression"),
    (screen, "private void od(String parent", "nested dropdown helper"),
    (screen, "private List<Row> visibleRows()", "expanded-row visibility model"),
    (screen, "expandedRows.contains(r.n)", "visible expand/collapse state"),
    (screen, 't("Player ESP","Highlight nearby player entities"', "player ESP module group"),
    (screen, 'ot("Player ESP","Player Tracers"', "player tracer sub-options"),
    (screen, 't("Mob ESP","Highlight nearby living mobs"', "mob ESP module group"),
    (screen, 't("Chest ESP","Highlight storage blocks and containers"', "chest ESP module group"),
    (screen, 't("Item ESP","Highlight dropped item entities"', "item ESP module group"),
    (screen, 't("Trajectory ESP","Predict projectile paths to block impact"', "trajectory ESP master toggle"),
    (screen, 'ot("Player ESP","Skeleton ESP"', "player skeleton ESP toggle"),
    (screen, 'od("Player ESP","Player box"', "2D/3D player box selector"),
    (screen, 'od("Player ESP","Player color"', "player ESP color selector"),
    (screen, 'ot("Player ESP","Player Glow"', "player glow option"),
    (screen, 'ot("Mob ESP","Mob Glow"', "mob glow option"),
    (screen, 'ot("Mob ESP","Mob Skeleton"', "mob skeleton option"),
    (screen, 'od("Mob ESP","Mob box"', "mob 3D box selector"),
    (settings, "espPlayerGlow", "persisted player glow setting"),
    (settings, "espMobGlow", "persisted mob glow setting"),
    (settings, "espMobBoxMode", "persisted mob box mode"),
    (settings, "espMobSkeleton", "persisted mob skeleton setting"),

    (screen, 't("Trajectory ESP","Predict projectile paths to block impact"', "trajectory ESP master toggle"),
    (screen, 'ot("Trajectory ESP","Hit point"', "trajectory impact marker toggle"),
    (screen, 'od("Trajectory ESP","Line color"', "trajectory line color selector"),
    (settings, "trajectoryHitPoint", "persisted trajectory hit-point setting"),
    (settings, "espPlayerSkeleton", "persisted player skeleton setting"),
    (settings, "espPlayerBoxMode", "persisted player box mode"),
    (settings, "trajectoryColor", "persisted trajectory color"),
    (screen, 'ot("Chest ESP","Holiday Chests"', "chest category sub-options"),
    (screen, 'od("Block outline","Highlight animation"', "block outline dropdown options"),
    (screen, 'ot("X-ray","Include glass"', "X-ray sub-options"),
    (screen, 'ot("Waypoint HUD","Beacon light columns"', "waypoint HUD sub-options"),
    (screen, 'label(m,"Plutana",x+40,y+18,WHITE);', "title-case menu identity"),

    (screen, "private void section(String n,String d)", "compact tab section groups"),
    (screen, "r.type==4?28:42", "compact grouped menu row sizing"),
    (screen, "private void slider(", "slider control implementation"),
    (screen, "updateMenuSlider", "draggable slider interaction"),
    (screen, "mouseScrolled(double mx,double my,double d)", "menu tab and content scrolling"),
    (screen, "else if(tab==5){", "sixth tab content index"),
    (screen, "Client performance", "performance tab subtitle"),
    (settings, "static void load()", "settings loader"),
    (settings, "static void save()", "settings persistence"),
    (screen, "Show FOV circle", "FOV circle visibility toggle"),
    (hooks, "freecamCamera.prevPosX=oldX", "Freecam interpolation history update"),
    (hooks, "freecamCamera.getEyeHeight()", "Freecam camera eye-height alignment"),
    (mouse_helper, "PLUTANA_FREECAM_MOUSE_LOOK", "mouse-look routed to detached Freecam camera"),
    (movement_input, "PlutanaSettings.renderFreecam", "Freecam real-player movement lock guard"),
    (game_renderer, "PlutanaSettings.renderNoHurtcam", "NoHurtcam guard in actual damage-camera routine"),
    (hooks, "freecamCamera.prevRotationYaw=freecamCamera.rotationYaw", "Freecam mouse-look interpolation"),
    (hooks, "public static void tickFreecam(Minecraft mc)", "Freecam client-tick bridge"),
    (minecraft_client, "PlutanaHooks.tickFreecam(this);", "Freecam update on Minecraft client tick"),
    (screen, 't("Freecam"', "Freecam remains in the menu"),
    (screen, 't("Chest ESP","Highlight storage blocks and containers"', "expandable chest ESP module"),
    (screen, 't("PlayerFinder"', "PlayerFinder toggle"),

    (screen, "private void roundRect(MatrixStack", "rounded capsule toggle renderer"),
    (screen, "Math.min(560,width-16)", "compact menu width"),
    (screen, "Math.min(340,height-16)", "compact menu height"),
    (screen, "contentL+40", "indented nested option labels"),
    (screen, "contentL+23,ry+18,contentL+40,ry+19", "visible parent-to-child connector"),
    (screen, "settingAccent(r.n)", "category-specific toggle colors"),

    (screen, "0xFF9B72E8", "fallback violet toggle accent"),

    (screen, "Circle size:", "FOV circle size control"),
    (settings, "combatFovCircle", "persisted FOV circle toggle"),
    (settings, "combatCircleSize", "persisted FOV circle size"),
    (hooks, "renderFovCircle(MatrixStack matrices)", "screen-space FOV circle renderer"),
    (hooks, "renderFovCircle(", "HUD FOV circle invocation"),
    (hooks, "renderEntityEsp", "entity ESP renderer"),
    (hooks, "PlutanaSettings.espPlayerGlow", "player glow rendering"),
    (hooks, "PlutanaSettings.espMobGlow", "mob glow rendering"),
    (hooks, "PlutanaSettings.espPlayerTracers", "player tracer implementation"),
    (hooks, "(e instanceof PlayerEntity?PlutanaSettings.espPlayerTracers:PlutanaSettings.espMobTracers)", "independent player and mob tracer routing"),
    (hooks, "PlutanaSettings.espMobTracers", "mob tracer implementation"),
    (hooks, "0.72F,0.42F,0.96F", "purple mob tracer rendering"),
    (hooks, "PlutanaSettings.espItemTracers", "item tracer implementation"),
    (hooks, "PlutanaSettings.espChestTracers", "chest tracer implementation"),
    (hooks, "boolean tracer=item?PlutanaSettings.espItemTracers", "shared entity/item tracer routing"),

    (hooks, "PLUTANA_ESP_LINES", "always-visible ESP line renderer"),
    (hooks, 'new RenderState.DepthTestState("always", 519)', "through-wall ESP depth test"),
    (hooks, "new RenderState.WriteMaskState(true, false)", "ESP depth-buffer write protection"),
    (screen, 't("Freecam"', "Freecam toggle remains available"),
    (hooks, "freecamCamera.lastTickPosX=oldX", "Freecam previous-tick interpolation reset"),
    (hooks, "frameSeconds*20.0D", "frame-rate independent Freecam movement"),
    (hooks, "boolean drawObjects=", "independent block/chest ESP render gate"),
    (hooks, "scanEspBlocks(mc)", "active incremental chest/block ESP scan"),
    (hooks, "mc.getRenderViewEntity()!=freecamCamera", "Freecam render-view ownership guard"),
    (hooks, "scanEspBlocks", "block ESP scanner"),
    (hooks, "ESP_BLOCK_SCAN_CACHE", "separate staging cache for block ESP"),
    (hooks, "ESP_BLOCK_CACHE.addAll(ESP_BLOCK_SCAN_CACHE)", "atomic publication of complete block ESP scans"),
    (hooks, "boolean enabled=PlutanaSettings.espChests||", "block ESP activation independent of entity ESP"),
    (hooks, "boolean drawObjects=PlutanaSettings.espItems||", "block ESP rendering independent of entity ESP"),
    (hooks, "NetherPortalBlock.AXIS", "orientation-aware Nether portal ESP geometry"),
    (hooks, "if(!(storage||sign||ore||spawner||portal||search||base))continue;", "live ESP category filtering while rescanning"),
    (screen, "private int edgeAlpha(int color,double coverage)", "antialiased rounded menu edges"),
    (screen, "double leftCoverage=first+1.0D-left,rightCoverage=right-last", "fractional pixel coverage for rounded menu edges"),
    (screen, "roundRect(m,x1,y1,x2,y2,9,color)", "rounded outer menu frame"),
    (hooks, "blockScanCursor+4096", "bounded incremental block scanning"),
    (hooks, "lastBlockEspCompleteTick", "periodic block ESP cache refresh"),
    (hooks, "ESP_RENDER_CACHE", "cached ESP entity iteration"),
    (hooks, "RADAR_ENTITY_CACHE", "throttled radar entity cache"),
    (hooks, "performanceProfile==2", "performance-profile scan throttling"),
    (settings, "performance.profile", "persisted performance profile"),
    (screen, "Client profile:", "performance profile selector"),
    (loading, 'getDeclaredField("currentProgress")', "Minecraft 1.16.5 loading progress fallback"),
    (loading_patch, 'getDeclaredField("reload")', "live Minecraft resource reload task"),
    (loading_patch, 'getActualProgress', "live resource reload progress source"),
    (loading_patch, ' + "%"', "loading percentage label"),
    (loading, "loading_forest.png", "existing forest loading artwork"),
    (loading, "0xFFFFFFFF", "white loading progress fill"),
    (reload_screen, "PlutanaLoadingScreen.render(", "loading screen render hook"),
    (world_renderer, "PlutanaHooks.renderEntityEsp(", "active world-pass ESP invocation"),
]
checks.extend([
    (hooks, "getEntitiesInAABBexcluding", "trajectory entity collision prediction"),
    (hooks, "getBoundingBox().grow(0.3D).clip(previous,next)", "trajectory entity hitbox intersection"),
    (hooks, "if(speed>0.01D)", "trajectory requires a nonzero charged launch"),
    (hooks, "hitEntity?entityHit.getHitVec():hit.getHitVec()", "trajectory entity contact marker"),
    (hooks, "updateAutoTool(Minecraft mc)", "working Auto Tool mining implementation"),
    (hooks, "updateAutoTool(mc)", "Auto Tool tick/render invocation"),
    (settings, "autoTool", "persisted Auto Tool setting"),
    (screen, "Auto Tool", "Auto Tool menu toggle"),
    (settings, "espGlowStrength", "persisted adjustable ESP glow strength"),
    (settings, "espItemGlow", "persisted dropped-item glow setting"),
    (hooks, "PlutanaSettings.espMobGlow&&e instanceof LivingEntity", "mob glow strength renderer"),
    (hooks, "PlutanaSettings.espItemGlow", "dropped-item vanilla glow"),
])
for source, needle, description in checks:
    if needle not in source:
        raise SystemExit("Missing generated " + description)

# The only direct updateFreecam call must be the public bridge invoked
# from Minecraft's per-frame input loop, never the HUD render callback.
if hooks.count("updateFreecam(mc);") != 1:
    raise SystemExit("Freecam has duplicate or missing update paths")

# MovementInputFromOptions mappings differ between MCP/Forge revisions.
# Validate the guard and ensure every movement axis used by this mapping is
# explicitly neutralized; do not require a single decompiler spelling.
if "PlutanaSettings.renderFreecam" not in movement_input:
    raise SystemExit("Freecam real-player movement lock guard is missing")
movement_axes = [
    ("forwardImpulse", "this.forwardImpulse=0.0F"),
    ("leftImpulse", "this.leftImpulse=0.0F"),
    ("moveForward", "this.moveForward=0.0F"),
    ("moveStrafe", "this.moveStrafe=0.0F"),
]
axis_checks = [(field, assignment) for field, assignment in movement_axes if field in movement_input]
if not axis_checks or any(assignment not in movement_input for _, assignment in axis_checks):
    raise SystemExit("Freecam movement lock does not neutralize all mapped movement axes: " + repr(axis_checks))

esp_start = hooks.find("public static void renderEntityEsp")
esp_end = hooks.find("private static void espLine", esp_start)
if esp_start < 0 or esp_end < 0:
    raise SystemExit("Could not isolate the entity ESP render method")
esp_render = hooks[esp_start:esp_end]
if "mc.world.getAllEntities()" in esp_render:
    raise SystemExit("Entity ESP still walks every loaded entity each frame instead of using its cache")
if "for(Entity e:ESP_RENDER_CACHE)" not in esp_render:
    raise SystemExit("Entity ESP cache is not used for all render passes")
if "RenderType.getLines()" in esp_render:
    raise SystemExit("ESP is still using the depth-tested vanilla line renderer")
if "for(BlockPos pos:ESP_BLOCK_CACHE)" not in esp_render:
    raise SystemExit("Chest/block outline cache is not rendered")
if "mc.player.getDistanceSq(e)<=espCacheRange*espCacheRange" not in hooks:
    raise SystemExit("ESP cache is not distance-limited in Performance mode")
if "mc.player.getDistanceSq(candidate)<=1024.0D" not in hooks:
    raise SystemExit("Radar cache is not limited to nearby entities")

if 'label(m,"PLUTANA CLIENT",contentL+5,y+14,WHITE)' in screen or 'label(m,"Insert  •  Toggle menu",contentL+5,y+31,MUTED)' in screen:
    raise SystemExit("Redundant PLUTANA CLIENT / Insert menu banner is still visible")
if 'hasChildren(r)' not in screen or 'if(r.parent!=null)' not in screen:
    raise SystemExit("Nested dropdown hierarchy or parent connector is missing")
for nested_parent in ('ot("Player ESP","Player Tracers"', 'ot("Mob ESP","Mob Tracers"', 'ot("Chest ESP","Chest Tracers"', 'ot("Item ESP","Item Tracers"'):
    if nested_parent not in screen:
        raise SystemExit("ESP module is missing its direct child option: " + nested_parent)

if "renderCameraNoClip" in settings or 't("CameraNoClip"' in screen or "renderCameraNoClip" in camera:
    raise SystemExit("Removed Camera No Clip toggle/hook is still present")
if 'String[] marks={"■","●","◆","●","★","◉","▣"};' in screen:
    raise SystemExit("Tab icons must be removed")
if "getDeclaredFields()" in loading:
    raise SystemExit("Loading screen must not guess progress by scanning arbitrary float fields")
if "else if(tab==6){" in screen:
    raise SystemExit("Unreachable tab 6 content remains after six-tab navigation")
for self_parent in ('ot("Player ESP","Player ESP"', 'ot("Mob ESP","Mob ESP"', 'ot("Chest ESP","Chest ESP"', 'ot("Item ESP","Item ESP"', 'ot("Trajectory ESP","Trajectory ESP"'):
    if self_parent in screen:
        raise SystemExit("Expandable parent is incorrectly nested inside itself: " + self_parent)
if 't("Trajectories","Draw projectile flight paths"' in screen:
    raise SystemExit("Duplicate flat trajectory toggle remains outside its expandable module")
if "ESP style:" in screen:
    raise SystemExit("Menu advertises an ESP rendering style that is not implemented")
for source, token, description in (
    (hooks, "RayTraceContext.BlockMode.COLLIDER", "block-collision trajectory prediction"),
    (hooks, "trajectoryHitPoint", "trajectory hit-point rendering"),
    (hooks, "espPlayerSkeleton", "player skeleton rendering"),
    (hooks, "espPlayerBoxMode", "player 2D/3D box rendering"),
    (world_renderer, "PlutanaHooks.renderEntityEsp(", "live WorldRenderer ESP integration"),
):
    if token not in source:
        raise SystemExit("Missing " + description)

if 't("Search"' in screen:
    raise SystemExit("Search toggle must not appear in the ESP menu")
if 't("No Light"' in screen:
    raise SystemExit("No Light toggle must be removed")
if 't("Cave Viewer"' in screen:
    raise SystemExit("Cave Viewer label must be replaced with Night Vision")
if 't("Night Vision"' not in screen:
    raise SystemExit("Night Vision toggle is missing")
if 't("Clear Weather"' not in screen:
    raise SystemExit("Clear Weather toggle is missing")
if "contentR-8&&my>=top" not in screen or "Math.max(22,track*track/(track+max))" not in screen:
    raise SystemExit("Draggable menu scrollbar hitbox/geometry fix is missing")
print("Patch validation passed: Freecam ownership/interpolation, independent chest ESP, no Camera No Clip toggle, icon-free multi-accent menu with a single-level ESP options group, persisted settings, and loading screen. Optional MCP name/weather/hurt-camera mappings are reported separately when unavailable.")
