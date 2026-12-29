#!/usr/bin/env python3
"""Wire the existing entity ESP renderer and add configurable combat target assist."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
pkg = root / "com" / "plutana" / "client"

def add_import(src, name):
    if "import " + name + ";" in src:
        return src
    m = re.search(r"^package\s+[^;]+;", src, re.M)
    if not m:
        raise SystemExit("Missing Java package declaration while adding " + name)
    return src[:m.end()] + "\n\nimport " + name + ";" + src[m.end():]

def method_bounds(src, match):
    opening = src.find("{", match.end())
    if opening < 0:
        raise SystemExit("Method has no body")
    depth = 0
    quote = None
    escaped = False
    line_comment = block_comment = False
    i = opening
    while i < len(src):
        c = src[i]
        n = src[i + 1] if i + 1 < len(src) else ""
        if line_comment:
            if c == "\n": line_comment = False
        elif block_comment:
            if c == "*" and n == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped: escaped = False
            elif c == "\\": escaped = True
            elif c == quote: quote = None
        elif c == "/" and n == "/":
            line_comment = True
            i += 1
        elif c == "/" and n == "*":
            block_comment = True
            i += 1
        elif c in ('"', "'"):
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return opening, i
        i += 1
    raise SystemExit("Unclosed Java method")

settings_path = pkg / "PlutanaSettings.java"
settings = settings_path.read_text(encoding="utf-8")
settings = settings.replace(
    "public static int espMode = 0; // 0 glow, 1 boxes, 2 skeleton overlay",
    """public static int espMode = 1; // 0 glow, 1 boxes, 2 skeleton overlay
    public static boolean combatLock = false, combatPlayers = true, combatMobs = true;
    public static int combatActivation = 0, combatRange = 6, combatSmooth = 35, combatFov = 45;
    public static boolean combatAntiKnockback = false, combatTriggerBot = false;"""
)
settings = settings.replace(
    'espOnlyTarget = Boolean.parseBoolean(p.getProperty("entity.onlyTarget", "false"));',
    """espOnlyTarget = Boolean.parseBoolean(p.getProperty("entity.onlyTarget", "false"));
            combatLock = Boolean.parseBoolean(p.getProperty("combat.lock", "false"));
            combatPlayers = Boolean.parseBoolean(p.getProperty("combat.players", "true"));
            combatMobs = Boolean.parseBoolean(p.getProperty("combat.mobs", "true"));
            combatActivation = Math.max(0, Math.min(2, Integer.parseInt(p.getProperty("combat.activation", "0"))));
            combatRange = Math.max(3, Math.min(8, Integer.parseInt(p.getProperty("combat.range", "6"))));
            combatSmooth = Math.max(15, Math.min(75, Integer.parseInt(p.getProperty("combat.smooth", "35"))));
            combatFov = Math.max(15, Math.min(70, Integer.parseInt(p.getProperty("combat.fov", "45"))));
            combatAntiKnockback = Boolean.parseBoolean(p.getProperty("combat.antiKnockback", "false"));
            combatTriggerBot = Boolean.parseBoolean(p.getProperty("combat.triggerBot", "false"));"""
)
settings = settings.replace(
    'p.setProperty("entity.mobs", Boolean.toString(espMobs));',
    """p.setProperty("entity.mobs", Boolean.toString(espMobs));
        p.setProperty("combat.lock", Boolean.toString(combatLock));
        p.setProperty("combat.players", Boolean.toString(combatPlayers));
        p.setProperty("combat.mobs", Boolean.toString(combatMobs));
        p.setProperty("combat.activation", Integer.toString(combatActivation));
        p.setProperty("combat.range", Integer.toString(combatRange));
        p.setProperty("combat.smooth", Integer.toString(combatSmooth));
        p.setProperty("combat.fov", Integer.toString(combatFov));
        p.setProperty("combat.antiKnockback", Boolean.toString(combatAntiKnockback));
        p.setProperty("combat.triggerBot", Boolean.toString(combatTriggerBot));"""
)
# Keep the compact five-page navigation clamp at index 4.
settings_path.write_text(settings, encoding="utf-8")

screen_path = pkg / "PlutanaScreen.java"
screen = screen_path.read_text(encoding="utf-8")
screen = screen.replace("pickerWaypoint=false; private int sliderMode=-1;", "pickerWaypoint=false,combatExpanded=true,renderExpanded=false,performanceExpanded=true; private int sliderMode=-1;")
old_perf = """  } else if(tab==4){
   t("Low-update HUD","Refresh overlay data every five ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);"""
new_combat = """  } else if(tab==4){
    a("COMBAT OPTIONS  "+(combatExpanded?"v":">"),"Expand or collapse combat settings",()->combatExpanded=!combatExpanded);
    if(combatExpanded){
     t("Mouse lock","Hold the activation input to guide your view toward a nearby target",PlutanaSettings.combatLock,()->PlutanaSettings.combatLock=!PlutanaSettings.combatLock);
     t("Target players","Allow player entities",PlutanaSettings.combatPlayers,()->PlutanaSettings.combatPlayers=!PlutanaSettings.combatPlayers);
     t("Target mobs","Allow hostile and passive mobs",PlutanaSettings.combatMobs,()->PlutanaSettings.combatMobs=!PlutanaSettings.combatMobs);
     t("Anti-knockback","Reduce horizontal knockback while taking damage",PlutanaSettings.combatAntiKnockback,()->PlutanaSettings.combatAntiKnockback=!PlutanaSettings.combatAntiKnockback);
     t("TriggerBot","Attack the living entity under your crosshair when the attack cooldown is ready",PlutanaSettings.combatTriggerBot,()->PlutanaSettings.combatTriggerBot=!PlutanaSettings.combatTriggerBot);
     a("Activation: "+new String[]{"R","Left ALT","Right mouse"}[PlutanaSettings.combatActivation],"Choose the hold-to-activate control",()->PlutanaSettings.combatActivation=(PlutanaSettings.combatActivation+1)%3);
     a("Range: "+PlutanaSettings.combatRange+" blocks","Cycle target distance",()->{int[] v={3,4,5,6,7,8};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatRange)i++;PlutanaSettings.combatRange=v[(i+1)%v.length];});
     a("Smoothing: "+PlutanaSettings.combatSmooth,"Higher values make mouse movement gentler",()->{int[] v={15,25,35,50,65,75};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatSmooth)i++;PlutanaSettings.combatSmooth=v[(i+1)%v.length];});
     a("FOV: "+PlutanaSettings.combatFov+" degrees","Cycle the allowed angle from your crosshair",()->{int[] v={15,30,45,60,70};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatFov)i++;PlutanaSettings.combatFov=v[(i+1)%v.length];});
    }
    a("RENDER OPTIONS  "+(renderExpanded?"v":">"),"Expand or collapse visual render settings",()->renderExpanded=!renderExpanded);
    if(renderExpanded){
     t("AntiBlind","Hide blindness and darkness visual effects",PlutanaSettings.renderAntiBlind,()->PlutanaSettings.renderAntiBlind=!PlutanaSettings.renderAntiBlind);
     t("BaseFinder","Find player-built structures and unnatural block clusters",PlutanaSettings.renderBaseFinder,()->PlutanaSettings.renderBaseFinder=!PlutanaSettings.renderBaseFinder);
     t("CameraNoClip","Allow the third-person camera to pass through blocks",PlutanaSettings.renderCameraNoClip,()->PlutanaSettings.renderCameraNoClip=!PlutanaSettings.renderCameraNoClip);
     t("Freecam","Detach camera movement from the player",PlutanaSettings.renderFreecam,()->PlutanaSettings.renderFreecam=!PlutanaSettings.renderFreecam);
     t("HealthTags","Show health values above living entities",PlutanaSettings.renderHealthTags,()->PlutanaSettings.renderHealthTags=!PlutanaSettings.renderHealthTags);
     t("NameProtect","Hide or replace your own displayed username",PlutanaSettings.renderNameProtect,()->PlutanaSettings.renderNameProtect=!PlutanaSettings.renderNameProtect);
     t("NameTags","Enhanced entity name labels",PlutanaSettings.renderNameTags,()->PlutanaSettings.renderNameTags=!PlutanaSettings.renderNameTags);
     t("NoHurtcam","Disable camera shake when taking damage",PlutanaSettings.renderNoHurtcam,()->PlutanaSettings.renderNoHurtcam=!PlutanaSettings.renderNoHurtcam);
     t("NoOverlay","Hide fire, water, pumpkin and portal overlays",PlutanaSettings.renderNoOverlay,()->PlutanaSettings.renderNoOverlay=!PlutanaSettings.renderNoOverlay);
     t("NoWeather","Hide rain and snow rendering",PlutanaSettings.renderNoWeather,()->PlutanaSettings.renderNoWeather=!PlutanaSettings.renderNoWeather);
     t("PlayerFinder","Mark distant players detected from world events",PlutanaSettings.renderPlayerFinder,()->PlutanaSettings.renderPlayerFinder=!PlutanaSettings.renderPlayerFinder);
     t("Prophunt ESP","Highlight disguised/prophunt entities where identifiable",PlutanaSettings.renderProphuntEsp,()->PlutanaSettings.renderProphuntEsp=!PlutanaSettings.renderProphuntEsp);
     t("Radar","Show nearby entities on a compact radar",PlutanaSettings.renderRadar,()->PlutanaSettings.renderRadar=!PlutanaSettings.renderRadar);
     t("RemoteView","View the perspective of a selected remote entity",PlutanaSettings.renderRemoteView,()->PlutanaSettings.renderRemoteView=!PlutanaSettings.renderRemoteView);
     t("Search","Find selected blocks within loaded chunks",PlutanaSettings.renderSearch,()->PlutanaSettings.renderSearch=!PlutanaSettings.renderSearch);
     t("Trajectories","Draw projectile flight paths",PlutanaSettings.renderTrajectories,()->PlutanaSettings.renderTrajectories=!PlutanaSettings.renderTrajectories);
     t("TrueSight","Include invisible entities in entity visuals",PlutanaSettings.renderTrueSight,()->PlutanaSettings.renderTrueSight=!PlutanaSettings.renderTrueSight);
    }
    a("PERFORMANCE  "+(performanceExpanded?"v":">"),"Expand or collapse performance settings",()->performanceExpanded=!performanceExpanded);
    if(performanceExpanded){
     t("Low-update HUD","Refresh overlay data every five ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
     a("Lightweight preset","Reduce background scans and optional overlays",()->{PlutanaSettings.lowUpdateRate=true;PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.cpsCounter=false;PlutanaSettings.sessionTimer=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.targetInfo=false;PlutanaSettings.showMemory=false;PlutanaSettings.showFps=false;PlutanaSettings.showCoordinates=false;PlutanaSettings.compassHud=false;PlutanaSettings.targetBlockInfo=false;PlutanaSettings.waypointHud=false;PlutanaSettings.waypointBeacons=false;PlutanaSettings.entityEsp=false;PlutanaSettings.save();});
     a("Restore HUD preset","Restore the custom overlay set",()->{PlutanaSettings.lowUpdateRate=false;PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
    }"""
if old_perf not in screen:
    raise SystemExit("Could not find existing Performance tab to insert Combat tab")
screen = screen.replace(old_perf, new_combat, 1)
screen = screen.replace(
    'String[] names=w<430?new String[]{"HUD","MARKS","BLOCK","ENTITY","MORE"}:new String[]{"HUD","WAYPOINTS","BLOCKS","ENTITY","PERFORMANCE"};',
    'String[] names=w<560?new String[]{"HUD","MARKS","BLOCK","ESP","COMBAT","MORE"}:new String[]{"HUD","WAYPOINTS","BLOCKS","ENTITY","COMBAT","PERFORMANCE"};'
)
# Keep the five-tab nav and its matching click hitboxes from patch_plutana_interface.py.
screen_path.write_text(screen, encoding="utf-8")

hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")
hooks = add_import(hooks, "com.mojang.blaze3d.systems.RenderSystem")
combat_method = r'''
 private static void updateCombat(Minecraft mc){
  if(!PlutanaSettings.combatLock||mc==null||mc.player==null||mc.world==null)return;
  long win=mc.getMainWindow().getHandle();
  boolean active=PlutanaSettings.combatActivation==2
   ? GLFW.glfwGetMouseButton(win,GLFW.GLFW_MOUSE_BUTTON_RIGHT)==GLFW.GLFW_PRESS
   : GLFW.glfwGetKey(win,PlutanaSettings.combatActivation==1?GLFW.GLFW_KEY_LEFT_ALT:GLFW.GLFW_KEY_R)==GLFW.GLFW_PRESS;
  if(!active)return;
  Entity best=null;double bestAngle=Double.MAX_VALUE;
  net.minecraft.util.math.vector.Vector3d eye=mc.player.getEyePosition(1.0F);
  for(Entity e:mc.world.getAllEntities()){
   if(!(e instanceof LivingEntity)||e==mc.player||!e.isAlive()||e.isSpectator())continue;
   boolean allowed=e instanceof PlayerEntity?PlutanaSettings.combatPlayers:PlutanaSettings.combatMobs;
   if(!allowed)continue;
   double distance=mc.player.getDistance(e);if(distance>PlutanaSettings.combatRange||distance<0.01D)continue;
   net.minecraft.util.math.vector.Vector3d p=((LivingEntity)e).getEyePosition(1.0F);
   double dx=p.x-eye.x,dy=p.y-eye.y,dz=p.z-eye.z;
   float yaw=(float)(Math.toDegrees(Math.atan2(dz,dx))-90.0D);
   float pitch=(float)-Math.toDegrees(Math.atan2(dy,Math.sqrt(dx*dx+dz*dz)));
   double yd=net.minecraft.util.math.MathHelper.wrapDegrees(yaw-mc.player.rotationYaw);
   double pd=net.minecraft.util.math.MathHelper.wrapDegrees(pitch-mc.player.rotationPitch);
   double angle=Math.sqrt(yd*yd+pd*pd);
   if(angle<=PlutanaSettings.combatFov&&angle<bestAngle){best=e;bestAngle=angle;}
  }
  if(best==null)return;
  net.minecraft.util.math.vector.Vector3d p=((LivingEntity)best).getEyePosition(1.0F);
  double dx=p.x-eye.x,dy=p.y-eye.y,dz=p.z-eye.z;
  float yaw=(float)(Math.toDegrees(Math.atan2(dz,dx))-90.0D);
  float pitch=(float)-Math.toDegrees(Math.atan2(dy,Math.sqrt(dx*dx+dz*dz)));
  float step=Math.min(1.0F,10.0F/Math.max(10.0F,(float)PlutanaSettings.combatSmooth));
  mc.player.rotationYaw+=net.minecraft.util.math.MathHelper.wrapDegrees(yaw-mc.player.rotationYaw)*step;
  mc.player.rotationPitch+=net.minecraft.util.math.MathHelper.wrapDegrees(pitch-mc.player.rotationPitch)*step;
  mc.player.rotationPitch=net.minecraft.util.math.MathHelper.clamp(mc.player.rotationPitch,-90.0F,90.0F);
 }
'''
if "private static void updateCombat(" not in hooks:
    marker = " private static void updateNightLighting(Minecraft mc){"
    extra_combat_method = "\n private static void updateExtraCombat(Minecraft mc){\n  if(mc==null||mc.player==null||mc.world==null||mc.currentScreen!=null)return;\n  if(PlutanaSettings.combatAntiKnockback&&mc.player.hurtTime>0){\n   net.minecraft.util.math.vector.Vector3d motion=mc.player.getMotion();\n   mc.player.setMotion(0.0D,motion.y,0.0D);\n  }\n  if(PlutanaSettings.combatTriggerBot&&mc.objectMouseOver instanceof net.minecraft.util.math.EntityRayTraceResult&&mc.player.getCooledAttackStrength(0.0F)>=1.0F){\n   Entity target=((net.minecraft.util.math.EntityRayTraceResult)mc.objectMouseOver).getEntity();\n   if(target instanceof LivingEntity&&target.isAlive()&&!target.isSpectator()){\n    mc.playerController.attackEntity(mc.player,target);\n    mc.player.swingArm(net.minecraft.util.Hand.MAIN_HAND);\n   }\n  }\n }\n"
    if "private static void updateExtraCombat(" not in hooks:
        if marker not in hooks: raise SystemExit("Could not find PlutanaHooks combat insertion point")
        hooks = hooks.replace(marker, extra_combat_method + marker, 1)
    if marker not in hooks: raise SystemExit("Could not find PlutanaHooks updateNightLighting insertion point")
    hooks = hooks.replace(marker, combat_method + marker, 1)
hooks = hooks.replace("  updateNightLighting(mc);\n  long tick=mc.player.ticksExisted;",
                      "  updateNightLighting(mc);\n  updateCombat(mc);\n  updateExtraCombat(mc);\n  long tick=mc.player.ticksExisted;", 1)
hooks = hooks.replace(
    "  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();\n  net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();",
    "  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();\n  RenderSystem.disableTexture();RenderSystem.enableBlend();RenderSystem.defaultBlendFunc();RenderSystem.disableDepthTest();RenderSystem.lineWidth(2.0F);\n  net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();", 1
)
hooks = hooks.replace("  buffers.finish(lines);\n }\n private static void espLine",
                      "  buffers.finish(lines);\n  RenderSystem.lineWidth(1.0F);RenderSystem.enableDepthTest();RenderSystem.disableBlend();RenderSystem.enableTexture();\n }\n private static void espLine", 1)
hooks_path.write_text(hooks, encoding="utf-8")

renderer_path = next(root.rglob("WorldRenderer.java"))
renderer = add_import(renderer_path.read_text(encoding="utf-8"), "com.plutana.client.PlutanaHooks")

# MCP-Reborn's 1.16.5 snapshot uses an obfuscated render method name.
# Identify the real world pass by its stable parameter types, not a guessed
# method name such as render/renderLevel.
methods = []
for candidate in re.finditer(
    r"(?:(?:public|protected|private)\s+)?(?:static\s+)?void\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)",
    renderer, re.S
):
    signature = candidate.group(0)
    parameters = candidate.group(2)
    if "MatrixStack" in parameters and "ActiveRenderInfo" in parameters:
        methods.append(candidate)

if len(methods) != 1:
    diagnostics = [m.group(0).replace("\n", " ")[:700] for m in methods]
    raise SystemExit(
        "Expected exactly one WorldRenderer world-pass method with MatrixStack and ActiveRenderInfo; "
        "found " + str(len(methods)) + ". Candidates: " + " || ".join(diagnostics)
    )

sig = methods[0]
matrix = re.search(r"MatrixStack\s+([A-Za-z_$][\w$]*)", sig.group(2))
camera = re.search(r"ActiveRenderInfo\s+([A-Za-z_$][\w$]*)", sig.group(2))
if not matrix or not camera:
    raise SystemExit("Could not identify MatrixStack/ActiveRenderInfo parameters in WorldRenderer world pass")

op, cl = method_bounds(renderer, sig)
body = renderer[op + 1:cl]
if "PlutanaHooks.renderEntityEsp(" not in body:
    call = "\n        PlutanaHooks.renderEntityEsp(" + matrix.group(1) + ", " + camera.group(1) + ");\n    "
    renderer = renderer[:cl] + call + renderer[cl:]
    renderer_path.write_text(renderer, encoding="utf-8")
    print("Added the live ESP render hook to WorldRenderer." + sig.group(1) + ".")
else:
    print("Live ESP render hook already exists in WorldRenderer." + sig.group(1) + ".")
