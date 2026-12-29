#!/usr/bin/env python3
"""Repair runtime hooks and apply the requested compact black/purple menu."""
# Diagnostic marker: keep generated-menu brace validation visible in build logs.
from pathlib import Path
import re, sys

root=Path(sys.argv[1] if len(sys.argv)>1 else "mcp/src/main/java")

def unique(name):
    found=list(root.rglob(name+".java"))
    if len(found)!=1: raise SystemExit("Expected one "+name+".java; found "+str(len(found)))
    return found[0]

def span(src, match, label):
    op=src.find("{",match.end())
    if op<0: raise SystemExit("Missing body for "+label)
    depth=0; quote=None; esc=False; line=False; block=False; i=op
    while i<len(src):
        c=src[i]; n=src[i+1] if i+1<len(src) else ""
        if line:
            if c=="\n": line=False
        elif block:
            if c=="*" and n=="/": block=False; i+=1
        elif quote:
            if esc: esc=False
            elif c=="\\": esc=True
            elif c==quote: quote=None
        elif c=="/" and n=="/": line=True; i+=1
        elif c=="/" and n=="*": block=True; i+=1
        elif c in ("'",'"'): quote=c
        elif c=="{": depth+=1
        elif c=="}":
            depth-=1
            if depth==0:return op,i
        i+=1
    raise SystemExit("Unclosed "+label)

def bounds(src, match, label):
    return span(src, match, label)

# Freecam owns an independent camera entity. Keep its interpolation history in
# sync before each move, preserve mouse-look, and only swap render-view entities
# when the state actually changes. This prevents stale interpolation coordinates
# from causing rapid camera snaps.
hooks_path=unique("PlutanaHooks")
h=hooks_path.read_text(encoding="utf-8")
if "import org.lwjgl.glfw.GLFW;" not in h:
    pm=re.search(r"^package\s+[^;]+;",h,re.M)
    if not pm: raise SystemExit("PlutanaHooks package declaration missing")
    h=h[:pm.end()]+"\n\nimport org.lwjgl.glfw.GLFW;"+h[pm.end():]
if "private static long freecamLastMoveNs" not in h:
    h=h.replace("private static net.minecraft.entity.Entity freecamCamera=null;",
                "private static net.minecraft.entity.Entity freecamCamera=null; private static long freecamLastMoveNs=0L;")
m=re.search(r"private\s+static\s+void\s+updateFreecam\s*\(\s*Minecraft\s+\w+\s*\)",h)
if not m: raise SystemExit("Could not find updateFreecam(Minecraft)")
op,cl=span(h,m,"updateFreecam")
arg=re.search(r"\(\s*Minecraft\s+(\w+)",m.group(0)).group(1)
replacement="""private static void updateFreecam(Minecraft mc){
  if(mc==null)return;
  if(mc.player==null||mc.world==null){
   freecamCamera=null;
   return;
  }
  if(!PlutanaSettings.renderFreecam){
   if(freecamCamera!=null){
    if(mc.getRenderViewEntity()==freecamCamera)mc.setRenderViewEntity(mc.player);
    freecamCamera=null;
    freecamLastMoveNs=0L;
   }
   return;
  }
  if(freecamCamera==null||freecamCamera.getEntityWorld()!=mc.world){
   if(freecamCamera!=null&&mc.getRenderViewEntity()==freecamCamera)mc.setRenderViewEntity(mc.player);
   freecamCamera=new net.minecraft.entity.item.ArmorStandEntity(net.minecraft.entity.EntityType.ARMOR_STAND,mc.world);
   freecamCamera.setPosition(mc.player.getPosX(),mc.player.getPosY()+mc.player.getEyeHeight()-freecamCamera.getEyeHeight(),mc.player.getPosZ());
   freecamCamera.rotationYaw=mc.player.rotationYaw;
   freecamCamera.rotationPitch=mc.player.rotationPitch;
   freecamCamera.prevRotationYaw=freecamCamera.rotationYaw;
   freecamCamera.prevRotationPitch=freecamCamera.rotationPitch;
   freecamCamera.setNoGravity(true);
   remoteViewTarget=null;
   freecamLastMoveNs=System.nanoTime();
  }
  if(mc.getRenderViewEntity()!=freecamCamera)mc.setRenderViewEntity(freecamCamera);
  long now=System.nanoTime();
  if(mc.currentScreen!=null){freecamLastMoveNs=now;return;}
  double frameSeconds=freecamLastMoveNs==0L?0.016D:Math.max(0.0D,Math.min(0.05D,(now-freecamLastMoveNs)/1000000000.0D));
  freecamLastMoveNs=now;

  // MouseHelper updates the active render-view entity's yaw/pitch. Do not
  // overwrite that rotation with the player rotation every tick.
  double oldX=freecamCamera.getPosX(),oldY=freecamCamera.getPosY(),oldZ=freecamCamera.getPosZ();
  freecamCamera.prevPosX=oldX;freecamCamera.prevPosY=oldY;freecamCamera.prevPosZ=oldZ;
  freecamCamera.lastTickPosX=oldX;freecamCamera.lastTickPosY=oldY;freecamCamera.lastTickPosZ=oldZ;
  freecamCamera.prevRotationYaw=freecamCamera.rotationYaw;
  freecamCamera.prevRotationPitch=freecamCamera.rotationPitch;

  double forward=(mc.gameSettings.keyBindForward.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindBack.isKeyDown()?1.0D:0.0D);
  double strafe=(mc.gameSettings.keyBindRight.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindLeft.isKeyDown()?1.0D:0.0D);
  double vertical=(mc.gameSettings.keyBindJump.isKeyDown()?1.0D:0.0D)-(mc.gameSettings.keyBindSneak.isKeyDown()?1.0D:0.0D);
  double speed=(mc.gameSettings.keyBindSprint.isKeyDown()?0.85D:0.32D)*frameSeconds*20.0D;
  // Move forward along the complete camera look vector (including pitch).
  // Strafing stays horizontal and relative to camera yaw; Space/Shift are world vertical.
  double yaw=Math.toRadians(freecamCamera.rotationYaw);
  double pitch=Math.toRadians(freecamCamera.rotationPitch);
  double cosPitch=Math.cos(pitch);
  double moveX=(-Math.sin(yaw)*cosPitch)*forward+Math.cos(yaw)*strafe;
  double moveY=(-Math.sin(pitch))*forward+vertical;
  double moveZ=(Math.cos(yaw)*cosPitch)*forward+Math.sin(yaw)*strafe;
  double moveLength=Math.sqrt(moveX*moveX+moveY*moveY+moveZ*moveZ);
  if(moveLength>1.0D){moveX/=moveLength;moveY/=moveLength;moveZ/=moveLength;}
  freecamCamera.setPosition(oldX+moveX*speed,oldY+moveY*speed,oldZ+moveZ*speed);
}"""
h=h[:m.start()]+replacement+h[cl+1:]
# Ensure there is no stale camera entity when Freecam is toggled off by a screen
# transition; normal tick cleanup above restores the real player camera.
if "public static void tickFreecam(Minecraft mc)" not in h:
    fm=re.search("private static void updateFreecam",h)
    if not fm: raise SystemExit("Could not locate Freecam update method")
    _,fe=span(h,fm,"updateFreecam")
    hotkey_code = """
 private static final java.util.Map<String,Boolean> PLUTANA_HOTKEY_DOWN=new java.util.HashMap<String,Boolean>();
 private static boolean hotkeyPressed(Minecraft mc,String id,int key){
  if(key<=0||mc==null||mc.getMainWindow()==null){PLUTANA_HOTKEY_DOWN.put(id,false);return false;}
  boolean down=GLFW.glfwGetKey(mc.getMainWindow().getHandle(),key)==GLFW.GLFW_PRESS;
  boolean was=Boolean.TRUE.equals(PLUTANA_HOTKEY_DOWN.get(id));
  PLUTANA_HOTKEY_DOWN.put(id,down);
  return down&&!was;
 }
 private static void updateToggleHotkeys(Minecraft mc){
  if(mc==null||mc.player==null||mc.currentScreen!=null){PLUTANA_HOTKEY_DOWN.clear();return;}
  boolean changed=false;
  if(hotkeyPressed(mc,"playerEsp",PlutanaSettings.hotkeyPlayerEsp)){PlutanaSettings.entityEsp=true;PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers;changed=true;}
  if(hotkeyPressed(mc,"mobEsp",PlutanaSettings.hotkeyMobEsp)){PlutanaSettings.entityEsp=true;PlutanaSettings.espMobs=!PlutanaSettings.espMobs;changed=true;}
  if(hotkeyPressed(mc,"chestEsp",PlutanaSettings.hotkeyChestEsp)){PlutanaSettings.entityEsp=true;PlutanaSettings.espChests=!PlutanaSettings.espChests;changed=true;}
  if(hotkeyPressed(mc,"itemEsp",PlutanaSettings.hotkeyItemEsp)){PlutanaSettings.entityEsp=true;PlutanaSettings.espItems=!PlutanaSettings.espItems;changed=true;}
  if(hotkeyPressed(mc,"trajectoryEsp",PlutanaSettings.hotkeyTrajectoryEsp)){PlutanaSettings.renderTrajectories=!PlutanaSettings.renderTrajectories;changed=true;}
  if(hotkeyPressed(mc,"remoteView",PlutanaSettings.hotkeyRemoteView)){PlutanaSettings.renderRemoteView=!PlutanaSettings.renderRemoteView;changed=true;}
  if(hotkeyPressed(mc,"freecam",PlutanaSettings.hotkeyFreecam)){PlutanaSettings.renderFreecam=!PlutanaSettings.renderFreecam;changed=true;}
  if(hotkeyPressed(mc,"nightVision",PlutanaSettings.hotkeyNightVision)){PlutanaSettings.nightLighting=!PlutanaSettings.nightLighting;changed=true;}
  if(hotkeyPressed(mc,"clearWeather",PlutanaSettings.hotkeyClearWeather)){PlutanaSettings.renderNoWeather=!PlutanaSettings.renderNoWeather;changed=true;}
  if(changed)PlutanaSettings.save();
 }
 public static void tickFreecam(Minecraft mc){updateToggleHotkeys(mc);updateFreecam(mc);}
"""
    h=h[:fe+1]+hotkey_code+h[fe+1:]
hooks_path.write_text(h,encoding="utf-8")

# Freecam movement belongs to Minecraft.runTick, after the frame input path, not the HUD render callback.
minecraft_path=unique("Minecraft")
minecraft_src=minecraft_path.read_text(encoding="utf-8")
if "import com.plutana.client.PlutanaHooks;" not in minecraft_src:
    pm=re.search(r"^package\s+[^;]+;",minecraft_src,re.M)
    if not pm: raise SystemExit("Minecraft package declaration not found")
    minecraft_src=minecraft_src[:pm.end()]+"\n\nimport com.plutana.client.PlutanaHooks;"+minecraft_src[pm.end():]
turn_calls=list(re.finditer(r"(?:this\s*\.\s*)?[A-Za-z_$][\w$]*\s*\.\s*updatePlayerLook\s*\(\s*\)\s*;",minecraft_src))
if len(turn_calls)!=1:
    hints=[str(i+1)+": "+line.strip() for i,line in enumerate(minecraft_src.splitlines()) if "mouse" in line.lower() or "turnplayer" in line.lower()]
    raise SystemExit("Expected one Minecraft MouseHelper.updatePlayerLook() input call; found "+str(len(turn_calls))+"; related lines="+repr(hints[-35:]))
turn_end=turn_calls[0].end()
if "PlutanaHooks.tickFreecam(this);" not in minecraft_src:
    minecraft_src=minecraft_src[:turn_end]+"\n        PlutanaHooks.tickFreecam(this);"+minecraft_src[turn_end:]

# Detached Freecam must never send a stale crosshair target to the server.
# Vanilla clickMouse() normally attacks the objectMouseOver entity directly;
# while the camera is detached, skip that attack input entirely.
attack_guard="PLUTANA_FREECAM_ATTACK_GUARD"
if attack_guard not in minecraft_src:
    attack_candidates=[]
    for attack_method in re.finditer(r"(?:(?:private|protected|public)\\s+)?void\\s+[A-Za-z_$][\\w$]*\\s*\\([^)]*\\)",minecraft_src):
        attack_open,attack_close=span(minecraft_src,attack_method,"Minecraft click attack")
        attack_body=minecraft_src[attack_open+1:attack_close]
        if "attackEntity(" in attack_body and "objectMouseOver" in attack_body:
            attack_candidates.append((attack_open,attack_close))
    if len(attack_candidates)==1:
        attack_open,attack_close=attack_candidates[0]
        minecraft_src=minecraft_src[:attack_open+1]+"\\n        /* "+attack_guard+" */ if (com.plutana.client.PlutanaSettings.renderFreecam) return;\\n"+minecraft_src[attack_open+1:]
    elif len(attack_candidates)==0:
        print("WARNING: could not map the vanilla click attack method; Freecam attack guard skipped rather than failing the client build.")
    else:
        raise SystemExit("Ambiguous Minecraft click attack paths for Freecam guard: "+str(len(attack_candidates)))
minecraft_path.write_text(minecraft_src,encoding="utf-8")





# MouseHelper normally turns mc.player directly. While Freecam owns the render view,
# route mouse deltas to that camera entity so mouse-look changes the detached view
# without rotating the real player. This is the missing link for working freelook.
mouse_path=unique("MouseHelper")
mouse_src=mouse_path.read_text(encoding="utf-8")
if "PLUTANA_FREECAM_MOUSE_LOOK" not in mouse_src:
    method = re.search(r"(?:public|protected|private)\s+void\s+(?:updatePlayerLook|turnPlayer)\s*\(\s*\)", mouse_src)
    method_src = mouse_src
    offset = 0
    if method:
        op, cl = bounds(mouse_src, method, "MouseHelper.turnPlayer")
        method_src = mouse_src[op:cl]
        offset = op
    # MCP decompilers may wrap member access across lines, so allow whitespace
    # around dots and identify the Minecraft receiver from the player.turn chain.
    turn_call = re.search(r"((?:this\s*\.\s*)?[A-Za-z_$][\w$]*(?:\s*\.\s*[A-Za-z_$][\w$]*)*)\s*\.\s*player\s*\.\s*(turn|rotateTowards)\s*\(([^;]+)\)\s*;", method_src, re.S)
    if turn_call:
        client_expr = turn_call.group(1)
        turn_method = turn_call.group(2)
        turn_args = turn_call.group(3)
        redirected = ("/* PLUTANA_FREECAM_MOUSE_LOOK */ if ("+client_expr+".getRenderViewEntity()!=null && "+client_expr+".getRenderViewEntity()!= "+client_expr+".player) "
                      +client_expr+".getRenderViewEntity()."+turn_method+"("+turn_args+"); else "+client_expr+".player."+turn_method+"("+turn_args+");")
        mouse_src = mouse_src[:offset+turn_call.start()]+redirected+mouse_src[offset+turn_call.end():]
        mouse_path.write_text(mouse_src,encoding="utf-8")
    elif "getRenderViewEntity().turn(" in method_src or "getRenderViewEntity().rotateTowards(" in method_src:
        print("MouseHelper already applies mouse-look to the active render-view entity.")
    else:
        print("WARNING: no player turn/rotateTowards call found inside MouseHelper.turnPlayer; leaving vanilla mouse-look unchanged.")

# Hard-verify NoHurtcam against the actual 1.16.5 hurt-camera routine.
# Identify the routine by its damage animation fields, not ordinary view bobbing.
game_path=unique("GameRenderer")
game_src=game_path.read_text(encoding="utf-8")
if "import com.plutana.client.PlutanaSettings;" not in game_src:
    pm=re.search(r"^package\s+[^;]+;",game_src,re.M)
    if not pm: raise SystemExit("GameRenderer.java package declaration not found")
    game_src=game_src[:pm.end()]+"\n\nimport com.plutana.client.PlutanaSettings;"+game_src[pm.end():]
hurt_methods=list(re.finditer(r"(?:(?:private|protected|public)\s+)?void\s+(?:bobHurt|hurtCameraEffect|func_228380_a_|m_228380_a_)\s*\([^)]*\)",game_src))
if not hurt_methods:
    candidates=list(re.finditer(r"(?:(?:private|protected|public)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(\s*MatrixStack\s+([A-Za-z_$][\w$]*)\s*,\s*float\s+([A-Za-z_$][\w$]*)\s*\)",game_src))
    # MCP-Reborn 1.16.5 preserves the SRG bobHurt parameter identifiers
    # p_228380_1_ / p_228380_2_; bobView uses p_228383_* instead.
    mapped=[candidate for candidate in candidates
            if "228380" in candidate.group(1) or "228380" in candidate.group(2)]
    verified=[]
    for candidate in candidates:
        op,cl=span(game_src,candidate,"candidate hurt-camera method")
        body=game_src[op+1:cl]
        if "hurtTime" in body and "attackedAtYaw" in body:
            verified.append(candidate)
    selected=mapped if len(mapped)==1 else verified
    if len(selected)!=1:
        details=[]
        for candidate in candidates:
            op,cl=span(game_src,candidate,"candidate")
            details.append(candidate.group(0).replace("\n"," ")+" :: "+game_src[op+1:cl][:700].replace("\n"," "))
        raise SystemExit("Could not uniquely identify 1.16.5 bobHurt; candidates="+repr(details))
    hurt_methods=selected
for hm in reversed(hurt_methods):
    op,cl=span(game_src,hm,"GameRenderer.bobHurt")
    if "PlutanaSettings.renderNoHurtcam" not in game_src[op+1:cl]:
        game_src=game_src[:op+1]+"\n        if (PlutanaSettings.renderNoHurtcam) return;\n"+game_src[op+1:]
game_path.write_text(game_src,encoding="utf-8")

# Remove the separate Camera No Clip feature entirely; Freecam remains.
settings_path=unique("PlutanaSettings")
s=settings_path.read_text(encoding="utf-8")
s=s.replace("renderCameraNoClip=false,","")
s=re.sub(r"^\s*renderCameraNoClip=Boolean\.parseBoolean\(p\.getProperty\(\"render\.cameraNoClip\",\"false\"\)\);\s*\n","",s,flags=re.M)
s=re.sub(r"^\s*p\.setProperty\(\"render\.cameraNoClip\",Boolean\.toString\(renderCameraNoClip\)\);\s*\n","",s,flags=re.M)
settings_path.write_text(s,encoding="utf-8")

screen_path=unique("PlutanaScreen")
u=screen_path.read_text(encoding="utf-8")
u=re.sub(r"^\s*t\(\"CameraNoClip\"[^\n]*\n","",u,flags=re.M)
screen_path.write_text(u,encoding="utf-8")

camera_path=unique("ActiveRenderInfo")
c=camera_path.read_text(encoding="utf-8")
c=re.sub(r"^\s*if\s*\(PlutanaSettings\.renderCameraNoClip\)\s*return\s+[^;]+;\s*\n","",c,flags=re.M)
camera_path.write_text(c,encoding="utf-8")

# Health tags must force the vanilla label path even when NameTags is off.
renderer=unique("EntityRenderer")
r=renderer.read_text(encoding="utf-8")
sm=re.search(r"protected\s+boolean\s+shouldShowName\s*\(([^)]*)\)",r)
if sm:
    entity_arg=sm.group(1).strip().split()[-1]
    op,cl=span(r,sm,"EntityRenderer.shouldShowName")
    body=r[op+1:cl]
    if "PlutanaSettings.renderHealthTags" not in body:
        r=r[:op+1]+"\n        if ((PlutanaSettings.renderNameTags || PlutanaSettings.renderHealthTags) && "+entity_arg+" instanceof net.minecraft.entity.LivingEntity) return true;\n"+r[op+1:]
else:
    print("WARNING: EntityRenderer.shouldShowName mapping not found; HealthTags visibility hook skipped")
renderer.write_text(r,encoding="utf-8")

# NameProtect changes the local player's display component at its source so
# vanilla name tags and other in-game display-name consumers receive the alias.
entity=unique("Entity")
e=entity.read_text(encoding="utf-8")
# Entity is in net.minecraft.entity and cannot resolve PlutanaSettings without
# an explicit import (unlike classes in the client package).
if "import com.plutana.client.PlutanaSettings;" not in e:
    package_match=re.search(r"^package\s+[^;]+;",e,re.M)
    if not package_match: raise SystemExit("Entity.java package declaration not found")
    e=e[:package_match.end()]+"\n\nimport com.plutana.client.PlutanaSettings;"+e[package_match.end():]
dm=re.search(r"public\s+ITextComponent\s+getDisplayName\s*\(\s*\)",e)
if not dm:
    print("WARNING: Entity.getDisplayName mapping not found; NameProtect display hook skipped")
else:
    op,cl=span(e,dm,"Entity.getDisplayName")
    if "PlutanaSettings.renderNameProtect" not in e[op:cl]:
        e=e[:op+1]+"\n        if (PlutanaSettings.renderNameProtect && this instanceof net.minecraft.entity.player.PlayerEntity && this == net.minecraft.client.Minecraft.getInstance().player) return new net.minecraft.util.text.StringTextComponent(\"You\");\n"+e[op+1:]
    entity.write_text(e,encoding="utf-8")

# PlayerFinder must not treat arbitrary distant sound/effect packets as player
# coordinates. Its HUD radar now reports only actual loaded PlayerEntity objects.
network=unique("ClientPlayNetHandler")
n=network.read_text(encoding="utf-8")
n=re.sub(r"^\s*PlutanaHooks\.recordPlayerFinder\([^;]+;\s*\n","",n,flags=re.M)
n=re.sub(r"^\s*\{\s*net\.minecraft\.util\.math\.BlockPos\s+\w+=\w+\.getPos\(\);\s*PlutanaHooks\.recordPlayerFinder\([^;]+;\s*\}\s*\n","",n,flags=re.M)
network.write_text(n,encoding="utf-8")

# Enforce the exact requested visual palette and remove tab glyphs.
screen_src=screen_path.read_text(encoding="utf-8")
screen_src=screen_src.replace("Mark distant players detected from world events","Show nearby loaded players on the radar")
screen_src=screen_src.replace("PANEL=0xC91A2635,ROW=0x75364A60","PANEL=0xF00A0A0F,ROW=0xFF17151F")
screen_src=screen_src.replace("GLASS_EDGE=0x55D9F0FF,GLASS_DARK=0xA90B1420","GLASS_EDGE=0x557B52B8,GLASS_DARK=0xE009090D")
screen_src=screen_src.replace('String[] marks={"■","●","◆","●","★","◉","▣"};','String[] marks={"","","","","","",""};')
screen_src=screen_src.replace('label(m,marks[i],bx+10,ny+10,selected?WHITE:MUTED);label(m,names[i],bx+31,ny+10,selected?WHITE:0xFFB8C8D8);',
                              'label(m,names[i],bx+10,ny+10,selected?WHITE:0xFFB8B8C2);')
screen_src=screen_src.replace("0xB13B718E","0xB52B1740")
screen_src=screen_src.replace("0xFF9565E8","0xFF9B5DE5")
screen_src=screen_src.replace("0xF008111D","0xF008080C")
screen_src=screen_src.replace("0xD90C1724","0xE00D0B12")
screen_src=screen_src.replace("0xB915293C","0xB5100D18")
screen_src=screen_src.replace("w=Math.max(1,Math.min(760,width-16));h=Math.max(1,Math.min(500,height-16));",
                              "w=Math.max(1,Math.min(720,width-24));h=Math.max(1,Math.min(460,height-24));")
screen_src=screen_src.replace("railW=126","railW=116")
screen_path.write_text(screen_src,encoding="utf-8")

# Last-stage cleanup after all hook mutations.
hooks_path=unique("PlutanaHooks")
hooks_src=hooks_path.read_text(encoding="utf-8")
hooks_src="\n".join(line for line in hooks_src.splitlines() if line.strip()!="ting();")+"\n"
hooks_path.write_text(hooks_src,encoding="utf-8")
print("Applied Freecam interpolation/ownership repair, removed Camera No Clip, removed false PlayerFinder packet guesses, and applied compact black/purple text-only navigation.")
