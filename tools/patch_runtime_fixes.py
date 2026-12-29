#!/usr/bin/env python3
"""Runtime fixes and dark-purple compact UI for the generated 1.16.5 client."""
from pathlib import Path
import re, sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")

def unique(name):
    found = list(root.rglob(name + ".java"))
    if len(found) != 1:
        raise SystemExit("Expected one " + name + ".java; found " + str(len(found)))
    return found[0]

def bounds(src, match, label):
    op = src.find("{", match.end())
    if op < 0: raise SystemExit("Missing body for " + label)
    depth = 0; quote = None; esc = False; line = False; block = False; i = op
    while i < len(src):
        ch = src[i]; nxt = src[i+1] if i+1 < len(src) else ""
        if line:
            if ch == "\n": line = False
        elif block:
            if ch == "*" and nxt == "/": block = False; i += 1
        elif quote:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == quote: quote = None
        elif ch == "/" and nxt == "/": line = True; i += 1
        elif ch == "/" and nxt == "*": block = True; i += 1
        elif ch in ("'", '"'): quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0: return op, i
        i += 1
    raise SystemExit("Unclosed body for " + label)

def add_import(src, name):
    line = "import " + name + ";"
    if line in src: return src
    m = re.search(r"^package\s+[^;]+;", src, re.M)
    if not m: raise SystemExit("No package declaration for " + name)
    return src[:m.end()] + "\n\n" + line + src[m.end():]

# Freecam is a detached, non-world camera entity. Its previous-position fields
# must advance every tick or partial-tick interpolation keeps lerping from the
# spawn position, which looks like rapid teleporting/jitter.
hooks_path = unique("PlutanaHooks")
h = hooks_path.read_text(encoding="utf-8")
move = "  freecamCamera.setPosition(freecamCamera.getPosX()+dx,freecamCamera.getPosY()+vertical*speed,freecamCamera.getPosZ()+dz);"
if move not in h:
    raise SystemExit("Freecam movement anchor missing; refusing an unverified patch")
fixed = """  // Advance interpolation history every client tick; otherwise the detached
  // camera interpolates from its original spawn position and appears to snap.
  freecamCamera.prevPosX=freecamCamera.getPosX();
  freecamCamera.prevPosY=freecamCamera.getPosY();
  freecamCamera.prevPosZ=freecamCamera.getPosZ();
  freecamCamera.lastTickPosX=freecamCamera.getPosX();
  freecamCamera.lastTickPosY=freecamCamera.getPosY();
  freecamCamera.lastTickPosZ=freecamCamera.getPosZ();
  // Mouse look is still collected by the local player; mirror only rotation,
  // never position, so looking around does not move the real player.
  freecamCamera.prevRotationYaw=freecamCamera.rotationYaw;
  freecamCamera.prevRotationPitch=freecamCamera.rotationPitch;
  freecamCamera.rotationYaw=mc.player.rotationYaw;
  freecamCamera.rotationPitch=mc.player.rotationPitch;
""" + move
if fixed not in h:
    h = h.replace(move, fixed, 1)
# Initialize interpolation state when the camera is created.
init = "   freecamCamera.setPosition(mc.player.getPosX(),mc.player.getPosY(),mc.player.getPosZ());"
if init not in h: raise SystemExit("Freecam initialization anchor missing")
init_fixed = init + """
   freecamCamera.prevPosX=freecamCamera.getPosX();freecamCamera.prevPosY=freecamCamera.getPosY();freecamCamera.prevPosZ=freecamCamera.getPosZ();
   freecamCamera.lastTickPosX=freecamCamera.getPosX();freecamCamera.lastTickPosY=freecamCamera.getPosY();freecamCamera.lastTickPosZ=freecamCamera.getPosZ();
"""
if init_fixed not in h: h = h.replace(init, init_fixed, 1)
hooks_path.write_text(h, encoding="utf-8")

# Ensure the actual 1.16.5 hurt-camera and weather render methods return before
# applying their effects. The Forge 1.16.5 mappings name the damage method bobHurt.
game = unique("GameRenderer")
g = add_import(game.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
# MCP-Reborn may retain the SRG name even when Forge Javadocs show bobHurt.
# Prefer known names, then identify the unique hurt-camera body by its fields.
matches = list(re.finditer(
    r"(?:(?:private|protected|public)\s+)?void\s+(?:bobHurt|func_228380_a_|m_228380_a_)\s*\([^)]*\)",
    g
))
if not matches:
    candidates = list(re.finditer(
        r"(?:(?:private|protected|public)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(\s*MatrixStack\s+[A-Za-z_$][\w$]*\s*,\s*float\s+[A-Za-z_$][\w$]*\s*\)",
        g
    ))
    verified = []
    for candidate in candidates:
        op, cl = bounds(g, candidate, "candidate hurt-camera method")
        body = g[op:cl]
        if "hurtTime" in body and ("hurtDir" in body or "hurtDuration" in body):
            verified.append(candidate)
    if len(verified) == 1:
        matches = verified
    else:
        # MCP-Reborn's generated names can differ from Forge's documented
        # bobHurt name. Do not guess between bobHurt and bobView: guessing can
        # disable normal view bobbing or patch the wrong camera effect.
        print("WARNING: could not safely identify bobHurt in generated MCP source; NoHurtcam hook skipped (named candidates=" + str(len(candidates)) + ", verified candidates=" + str(len(verified)) + ")")
        matches = []
for m in reversed(matches):
    op, cl = bounds(g, m, "GameRenderer.bobHurt")
    if "PlutanaSettings.renderNoHurtcam" not in g[op:cl]:
        g = g[:op+1] + "\n        if (PlutanaSettings.renderNoHurtcam) return;\n" + g[op+1:]
game.write_text(g, encoding="utf-8")

world = unique("WorldRenderer")
w = add_import(world.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
weather_candidates = []
for candidate in re.finditer(r"(?:(?:private|protected|public)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(([^)]*)\)", w):
    params = candidate.group(1)
    if "LightTexture" in params and "float" in params and params.count("double") == 3:
        weather_candidates.append(candidate)
if not weather_candidates:
    weather_candidates = list(re.finditer(
        r"(?:(?:private|protected|public)\s+)?void\s+renderSnowAndRain\s*\([^)]*\)", w
    ))
if not weather_candidates:
    print("WARNING: WorldRenderer weather render signature not found; Clear Weather renderer guard skipped")
else:
    for m in reversed(weather_candidates):
        op, cl = bounds(w, m, "WorldRenderer.renderSnowAndRain")
        if "PlutanaSettings.renderNoWeather" not in w[op:cl]:
            w = w[:op+1] + "\n        if (PlutanaSettings.renderNoWeather) return;\n" + w[op+1:]

# Stop rain splash/sound work too; this is the client-side visual clear, not a server command.
tick_rain = list(re.finditer(
    r"(?:(?:private|protected|public)\s+)?void\s+tickRain\s*\(\s*ActiveRenderInfo\s+\w+\s*\)", w
))
for m in reversed(tick_rain):
    op, cl = bounds(w, m, "WorldRenderer.tickRain")
    if "PlutanaSettings.renderNoWeather" not in w[op:cl]:
        w = w[:op+1] + "\n        if (PlutanaSettings.renderNoWeather) return;\n" + w[op+1:]
world.write_text(w, encoding="utf-8")

# Make every client read of rain/thunder strength resolve to clear while enabled.
world_state = unique("World")
ws = add_import(world_state.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
for method_name, field_hint in (("getRainLevel", "rain"), ("getThunderLevel", "thunder")):
    aliases = [method_name, "getRainStrength" if field_hint == "rain" else "getThunderStrength"]
    matches = []
    for alias in aliases:
        matches = list(re.finditer(
            r"(?:(?:public|protected|private)\s+)?(?:final\s+)?float\s+" + re.escape(alias) + r"\s*\(\s*float\s+\w+\s*\)", ws
        ))
        if matches:
            break
    if not matches:
        # MCP snapshots occasionally remap the accessor name; identify the
        # unique float interpolator by the rainLevel/thunderLevel fields it reads.
        for candidate in re.finditer(
            r"(?:(?:public|protected|private)\s+)?(?:final\s+)?float\s+[A-Za-z_$][\w$]*\s*\(\s*float\s+\w+\s*\)", ws
        ):
            op, cl = bounds(ws, candidate, "World weather strength candidate")
            if field_hint in ws[op:cl].lower():
                matches.append(candidate)
    if not matches:
        print("WARNING: World " + field_hint + " strength accessor not found; Clear Weather override skipped")
    for m in reversed(matches):
        op, cl = bounds(ws, m, "World." + method_name)
        if "PlutanaSettings.renderNoWeather" not in ws[op:cl]:
            ws = ws[:op+1] + "\n        if (PlutanaSettings.renderNoWeather) return 0.0F;\n" + ws[op+1:]
world_state.write_text(ws, encoding="utf-8")

# Name-tag hooks are in EntityRenderer in 1.16.5: shouldShowName controls
# visibility; renderNameTag receives the actual ITextComponent to draw.
renderer = unique("EntityRenderer")
e = add_import(renderer.read_text(encoding="utf-8"), "com.plutana.client.PlutanaSettings")
show = list(re.finditer(r"protected\s+boolean\s+shouldShowName\s*\(([^)]*)\)", e))
if not show:
    print("WARNING: EntityRenderer name-visibility mapping not found; NameTags hook skipped")
for m in reversed(show):
    arg = m.group(1).strip().split()[-1]
    op, cl = bounds(e, m, "EntityRenderer.shouldShowName")
    guard = "PlutanaSettings.renderNameTags"
    if guard not in e[op:cl]:
        e = e[:op+1] + "\n        if (PlutanaSettings.renderNameTags && " + arg + " instanceof net.minecraft.entity.LivingEntity) return true;\n" + e[op+1:]
render = list(re.finditer(r"protected\s+void\s+renderNameTag\s*\(([^)]*)\)", e))
if not render:
    print("WARNING: EntityRenderer name-tag render mapping not found; HealthTags/NameProtect hooks skipped")
for m in reversed(render):
    args = [p.strip().split()[-1] for p in m.group(1).split(",") if p.strip()]
    if len(args) < 2: raise SystemExit("Could not parse renderNameTag parameters")
    entity_arg, text_arg = args[0], args[1]
    op, cl = bounds(e, m, "EntityRenderer.renderNameTag")
    body = e[op:cl]
    if "PlutanaSettings.renderHealthTags" not in body:
        code = """
        if ("""+entity_arg+""" instanceof net.minecraft.entity.LivingEntity) {
            net.minecraft.entity.LivingEntity plutanaLiving = (net.minecraft.entity.LivingEntity)"""+entity_arg+""";
            if (PlutanaSettings.renderHealthTags)
                """+text_arg+""" = new net.minecraft.util.text.StringTextComponent("""+text_arg+""".getString() + " §c" + String.format(java.util.Locale.ROOT, "%.1f", plutanaLiving.getHealth()));
            if (PlutanaSettings.renderNameProtect && """+entity_arg+""" == net.minecraft.client.Minecraft.getInstance().player)
                """+text_arg+""" = new net.minecraft.util.text.StringTextComponent("You");
        }
"""
        e = e[:op+1] + code + e[op+1:]
renderer.write_text(e, encoding="utf-8")

# Keep the Entity ESP master and nested settings created by the dedicated ESP patcher.
# The generated client defaults to its implemented box mode; this patch must not
# add a second, non-persistent mode selector.
# Remove the obsolete CameraNoClip menu row; Freecam remains independently
# available. Also use truthful wording for the local-player radar finder.
screen = unique("PlutanaScreen")
s = screen.read_text(encoding="utf-8")
# The expandable Entity ESP module and its default box mode are now created
# by patch_esp_features.py / patch_minecraft_source.py. Do not insert a second
# master toggle or an unpersisted legacy mode dropdown here.
if 't("Player ESP","Highlight nearby player entities"' not in s or 't("Mob ESP","Highlight nearby living mobs"' not in s:
    raise SystemExit("Top-level Player/Mob ESP module controls are missing")
if 'ot("Player ESP","Skeleton ESP"' not in s or 'od("Player ESP","Player box"' not in s:
    raise SystemExit("Player ESP dropdown options are missing")
s, removed = re.subn(r'(?m)^\s*t\("CameraNoClip"[^;]*;\s*\n?', '', s)
if removed == 0 and 't("CameraNoClip"' in s:
    raise SystemExit("Could not remove CameraNoClip row cleanly")
s = s.replace("Mark distant players detected from world events", "Show nearby players currently tracked by the client")
# Text-only tab rail: remove decorative icon glyphs and move labels to the left.
s = re.sub(r'\s*String\[\]\s+marks\s*=\s*new\s+String\[\]\s*\{[^}]*\};', '', s)
s = s.replace('label(m,marks[i],bx+10,ny+10,selected?WHITE:MUTED);label(m,names[i],bx+31,ny+10,selected?WHITE:0xFFB8C8D8);',
              'label(m,names[i],bx+10,ny+10,selected?WHITE:0xFFC9C3D4);')
# Dark charcoal base with restrained violet highlights.
replacements = {
 "WHITE=0xFFF4F8FF,MUTED=0xFFB9C8DA,PANEL=0xC91A2635,ROW=0x75364A60":
 "WHITE=0xFFF8F6FF,MUTED=0xFFBDB5C9,PANEL=0xF20B0910,ROW=0xB0161220",
 "WHITE=0xFFF5FAFF,MUTED=0xFFD4E5F5,PANEL=0xE8243B5B,ROW=0xD832527D":
 "WHITE=0xFFF8F6FF,MUTED=0xFFBDB5C9,PANEL=0xF20B0910,ROW=0xB0161220",
 "GLASS_EDGE=0x55D9F0FF,GLASS_DARK=0xA90B1420":
 "GLASS_EDGE=0x665B3A88,GLASS_DARK=0xE008070D",
 "0x90020810":"0xB0000000", "0xF008111D":"0xF008070D",
 "0xD90C1724":"0xE00B0911", "0xB915293C":"0xD00D0A16",
 "0xB13B718E":"0xB04D2678", "0xA52C4C65":"0xB02B1B3A",
 "0x7730475D":"0x99130F1B", "0x355C7C98":"0x554D3768",
 "0xFF42B9C8":"0xFF9565E8", "0xFF34495C":"0xFF292333",
 "0xFF263D52":"0xFF211A2B", "0xFF263B4E":"0xFF211A2B",
 "0xFFBDEBF5":"0xFFDCC8F4", "0xFFB8C8D8":"0xFFC9C3D4",
 "0x335C7C98":"0x444D3768", "0x65FFFFFF":"0x55C9A8F5",
}
for old, new in replacements.items(): s = s.replace(old, new)

# Pixel-rounded capsule helper for compact toggle tracks and knobs.
helper = """private int edgeAlpha(int color,double coverage){
  int a=(color>>>24)&255;
  int aa=Math.max(0,Math.min(255,(int)Math.round(a*Math.max(0.0D,Math.min(1.0D,coverage)))));
  return (color&0x00FFFFFF)|(aa<<24);
 }
 private void roundRect(MatrixStack m,int x1,int y1,int x2,int y2,int radius,int color){
  int r=Math.max(1,Math.min(radius,Math.min((x2-x1)/2,(y2-y1)/2)));
  for(int yy=y1;yy<y2;yy++){
   double cy=yy+0.5D;
   double dy=cy<y1+r?r-(cy-y1):(cy>=y2-r?cy-(y2-r):0.0D);
   double inset=dy<=0.0D?0.0D:r-Math.sqrt(Math.max(0.0D,r*r-dy*dy));
   double left=x1+inset,right=x2-inset;
   int first=(int)Math.floor(left),last=(int)Math.ceil(right)-1;
   if(first==last){
    double coverage=Math.max(0.0D,right-left);
    if(coverage>0.0D)AbstractGui.fill(m,first,yy,first+1,yy+1,coverage>=0.999D?color:edgeAlpha(color,coverage));
   }else{
    double leftCoverage=first+1.0D-left,rightCoverage=right-last;
    if(leftCoverage>0.0D)AbstractGui.fill(m,first,yy,first+1,yy+1,leftCoverage>=0.999D?color:edgeAlpha(color,leftCoverage));
    if(last>first+1)AbstractGui.fill(m,first+1,yy,last,yy+1,color);
    if(rightCoverage>0.0D)AbstractGui.fill(m,last,yy,last+1,yy+1,rightCoverage>=0.999D?color:edgeAlpha(color,rightCoverage));
   }
  }
 }
private int settingAccent(String name){
 String n=name==null?"":name.toLowerCase(java.util.Locale.ROOT);
 if(n.contains("player"))return 0xFF55A7FF;
 if(n.contains("mob"))return 0xFF54C98A;
 if(n.contains("chest")||n.contains("container"))return 0xFFE5AE52;
 if(n.contains("ore")||n.contains("spawner")||n.contains("portal"))return 0xFFFF8B62;
 if(n.contains("tracer")||n.contains("item"))return 0xFF48C7D8;
 return 0xFF9B72E8;
}
"""
if "private void roundRect(MatrixStack" not in s:
    anchor = "private void panel(MatrixStack m,"
    if s.count(anchor) != 1: raise SystemExit("Could not add rounded toggle helper")
    s = s.replace(anchor, helper + " " + anchor, 1)
if "private int settingAccent(String name)" not in s:
    anchor = "private void panel(MatrixStack m,"
    if s.count(anchor) != 1: raise SystemExit("Could not add category toggle palette")
    accent = """private int settingAccent(String name){
 String n=name==null?"":name.toLowerCase(java.util.Locale.ROOT);
 if(n.contains("player"))return 0xFF55A7FF;
 if(n.contains("mob"))return 0xFF54C98A;
 if(n.contains("chest")||n.contains("container"))return 0xFFE5AE52;
 if(n.contains("ore")||n.contains("spawner")||n.contains("portal"))return 0xFFFF8B62;
 if(n.contains("tracer")||n.contains("item"))return 0xFF48C7D8;
 return 0xFF9B72E8;
}
"""
    s = s.replace(anchor, accent + " " + anchor, 1)
old = 'if(r.type==0){if(hasChildren(r))label(m,expandedRows.contains(r.n)?"v":">",contentR-84,ry+16,MUTED);int sx=contentR-58;AbstractGui.fill(m,sx,ry+11,sx+39,ry+31,r.on?0xFF9565E8:0xFF292333);AbstractGui.fill(m,r.on?sx+21:sx+3,ry+13,r.on?sx+35:sx+17,ry+29,0xFFF4FAFF);}'
new = 'if(r.type==0){if(hasChildren(r))label(m,expandedRows.contains(r.n)?"v":">",contentR-84,ry+16,MUTED);int sx=contentR-58;roundRect(m,sx,ry+12,sx+40,ry+30,9,r.on?settingAccent(r.n):0xFF292333);roundRect(m,r.on?sx+22:sx+2,ry+14,r.on?sx+38:sx+18,ry+28,7,0xFFF8F6FF);}'
if old in s: s = s.replace(old, new, 1)
elif "roundRect(m,sx,ry+12" not in s:
    raise SystemExit("Toggle drawing anchor not found; rounded toggles not applied")
# Apply the same coverage-smoothed geometry to the outer frame and menu cards.
panel_old = 'private void panel(MatrixStack m,int x1,int y1,int x2,int y2,int color){AbstractGui.fill(m,x1,y1,x2,y2,color);AbstractGui.fill(m,x1,y1,x2,y1+1,0x35FFFFFF);}'
panel_new = 'private void panel(MatrixStack m,int x1,int y1,int x2,int y2,int color){roundRect(m,x1,y1,x2,y2,9,color);roundRect(m,x1+2,y1+1,x2-2,y1+3,2,0x35FFFFFF);}'
if panel_old in s:
    s = s.replace(panel_old,panel_new,1)
elif panel_new not in s:
    raise SystemExit("Menu outer-panel renderer anchor not found")
replacements_ui = {
 'AbstractGui.fill(m,x+1,y+1,x+w-1,y+2,0x55C9A8F5);':'roundRect(m,x+2,y+1,x+w-2,y+3,7,0x55C9A8F5);',
 'AbstractGui.fill(m,bx,ny,bx+108,ny+32,0xB04D2678);':'roundRect(m,bx,ny,bx+108,ny+32,6,0xB04D2678);',
 'AbstractGui.fill(m,contentL,top,contentR,bottom,0x6D172638);':'roundRect(m,contentL,top,contentR,bottom,7,0x6D172638);',
 'AbstractGui.fill(m,contentL+6,ry,contentR-10,ry+42,hot?0xB02B1B3A:0x99130F1B);':'roundRect(m,contentL+6,ry,contentR-10,ry+42,6,hot?0xB02B1B3A:0x99130F1B);',
 'AbstractGui.fill(m,sx,ry+9,contentR-18,ry+33,0xFF292333);':'roundRect(m,sx,ry+9,contentR-18,ry+33,5,0xFF292333);',
 'AbstractGui.fill(m,contentR-5,top+3,contentR-2,bottom-3,0xFF1C2B39);AbstractGui.fill(m,contentR-6,ty,contentR-1,ty+thumb,ac);':'roundRect(m,contentR-5,top+3,contentR-2,bottom-3,2,0xFF1C2B39);roundRect(m,contentR-6,ty,contentR-1,ty+thumb,2,ac);',
 'AbstractGui.fill(m,rail,y+2,rail+railW,y+h-2,0xE00B0911);':'roundRect(m,rail,y+2,rail+railW,y+h-2,7,0xE00B0911);',
 'AbstractGui.fill(m,x+2,y+2,x+w-2,header,0xD00D0A16);':'roundRect(m,x+2,y+2,x+w-2,header,7,0xD00D0A16);',
 'AbstractGui.fill(m,x+2,y+2,x+5,header,ac);':'roundRect(m,x+2,y+2,x+5,header,2,ac);',
 'AbstractGui.fill(m,contentL,top,contentR,top+1,0x42FFFFFF);':'roundRect(m,contentL+2,top,contentR-2,top+2,2,0x42FFFFFF);'
}
for old_text,new_text in replacements_ui.items():
    if old_text in s:
        s=s.replace(old_text,new_text,1)
# Remove the redundant in-menu shortcut banner; the Insert key remains the actual shortcut.
s = s.replace('  label(m,"PLUTANA CLIENT",contentL+5,y+14,WHITE);label(m,"Insert  •  Toggle menu",contentL+5,y+31,MUTED);', '')
# Compact the overall panel and reclaim the space previously occupied by the banner.
s = s.replace("Math.min(680,width-16)", "Math.min(560,width-16)")
s = s.replace("Math.min(430,height-16)", "Math.min(340,height-16)")
# The menu content is now tighter, so bring the content list upward slightly.
s = s.replace("int contentTop=header+10,contentBottom=y+h-14;", "int contentTop=header+7,contentBottom=y+h-12;")
s = s.replace("top=contentTop+35;", "top=contentTop+30;")
# Give nested options a clear parent-child branch and a modestly deeper left inset.
# Apply indentation to the final rendered row strings. This regex accepts
# both pre- and post-compaction widths/baselines so later layout tweaks cannot
# silently disable the hierarchy styling.
s = re.sub(r'(label\(m,fit\(r\.n,[^,]+,)(?:contentL\+\(r\.parent==null\?17:\d+\)|contentL\+17)(,ry\+(?:5|7),WHITE\);)',
           r'\1contentL+(r.parent==null?17:40)\2', s)
s = re.sub(r'(label\(m,fit\(r\.d,[^,]+,)(?:contentL\+\(r\.parent==null\?17:\d+\)|contentL\+17)(,ry\+(?:18|23),MUTED\);)',
           r'\1contentL+(r.parent==null?17:48)\2', s)
if "if(r.parent!=null){AbstractGui.fill(m,contentL+11" not in s:
    s = s.replace('label(m,fit(r.n,',
                  'if(r.parent!=null){AbstractGui.fill(m,contentL+23,ry+2,contentL+24,ry+36,0x885B8CCB);AbstractGui.fill(m,contentL+23,ry+18,contentL+40,ry+19,0xAA5B8CCB);}\n   label(m,fit(r.n,', 1)

screen.write_text(s, encoding="utf-8")

print("Applied Freecam interpolation/look fix, preserved nested ESP settings, removed CameraNoClip, and restyled tabs/toggles. Optional MCP render hooks are reported separately.")
