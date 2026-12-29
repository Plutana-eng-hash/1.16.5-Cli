#!/usr/bin/env python3
"""Add native 1.16.5 ESP/world visual features to the standalone Plutana client."""
# Block ESP range replacement matches the complete lambda statement.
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
s=once(s,"public static boolean entityEsp = false, espPlayers = false, espMobs = false, espItems = false;",
"""public static boolean entityEsp = false, espPlayers = false, espMobs = false, espItems = false;
    public static boolean espChests = false, espSigns = false;
    public static boolean espHolidayChests = true, espTrappedChests = true, espEnderChests = true;
    public static boolean espOtherContainers = false, espChestTracers = false;
    public static boolean espEntityTracers = false, espItemTracers = false, espPlayerTracers = false, espMobTracers = false;
    public static boolean espOres = false, espSpawners = false, espPortals = false;
    public static int espBlockRange = 48, espEntityRange = 96;
    public static boolean noFog = false, noLight = false, noGuiBackground = false, caveViewer = false;
    public static boolean renderAntiBlind=false, renderBaseFinder=false, renderCameraNoClip=false, renderFreecam=false;
    public static boolean renderHealthTags=false, renderNameProtect=false, renderNameTags=false, renderNoHurtcam=false;
    public static boolean renderNoOverlay=false, renderNoWeather=false, renderPlayerFinder=false;
    public static boolean renderProphuntEsp=false, renderRadar=false, renderRemoteView=false, renderSearch=false;
    public static boolean renderTrajectories=false, renderTrueSight=false, autoTool=false;
    public static boolean trajectoryHitPoint=true, espPlayerSkeleton=false, espMobSkeleton=false, espPlayerGlow=false, espMobGlow=false, espItemGlow=false;
    public static int espMobBoxMode=1, espGlowStrength=2;
    public static int trajectoryColor=0, espPlayerBoxMode=1, espPlayerColor=0;
    public static int hotkeyPlayerEsp=0, hotkeyMobEsp=0, hotkeyChestEsp=0, hotkeyItemEsp=0;
    public static int hotkeyTrajectoryEsp=0, hotkeyRemoteView=0, hotkeyFreecam=0;
    public static int hotkeyNightVision=0, hotkeyClearWeather=0;""","ESP settings")
s=once(s,'espItems = Boolean.parseBoolean(p.getProperty("entity.items", "false"));',
"""espItems = Boolean.parseBoolean(p.getProperty("entity.items", "false"));
            espChests = Boolean.parseBoolean(p.getProperty("entity.chests", "false"));
            espSigns = Boolean.parseBoolean(p.getProperty("entity.signs", "false"));
            espHolidayChests = Boolean.parseBoolean(p.getProperty("entity.holidayChests", "true"));
            espTrappedChests = Boolean.parseBoolean(p.getProperty("entity.trappedChests", "true"));
            espEnderChests = Boolean.parseBoolean(p.getProperty("entity.enderChests", "true"));
            espOtherContainers = Boolean.parseBoolean(p.getProperty("entity.otherContainers", "false"));
            espChestTracers = Boolean.parseBoolean(p.getProperty("entity.chestTracers", "false"));
            espBlockRange = Math.max(16, Math.min(64, Integer.parseInt(p.getProperty("entity.blockRange", "48"))));
            espEntityRange = Math.max(16, Math.min(128, Integer.parseInt(p.getProperty("entity.range", "96"))));
            espEntityTracers = Boolean.parseBoolean(p.getProperty("entity.tracers", "false"));
            espItemTracers = Boolean.parseBoolean(p.getProperty("entity.itemTracers", "false"));
            espPlayerTracers = Boolean.parseBoolean(p.getProperty("entity.playerTracers", "false"));
            espMobTracers = Boolean.parseBoolean(p.getProperty("entity.mobTracers", "false"));
            espOres = Boolean.parseBoolean(p.getProperty("entity.ores", "false"));
            espSpawners = Boolean.parseBoolean(p.getProperty("entity.spawners", "false"));
            espPortals = Boolean.parseBoolean(p.getProperty("entity.portals", "false"));
            entityEsp = entityEsp || espPlayers || espMobs || espItems || espChests;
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
            hotkeyPlayerEsp=Integer.parseInt(p.getProperty("hotkey.playerEsp","0"));
            hotkeyMobEsp=Integer.parseInt(p.getProperty("hotkey.mobEsp","0"));
            hotkeyChestEsp=Integer.parseInt(p.getProperty("hotkey.chestEsp","0"));
            hotkeyItemEsp=Integer.parseInt(p.getProperty("hotkey.itemEsp","0"));
            hotkeyTrajectoryEsp=Integer.parseInt(p.getProperty("hotkey.trajectoryEsp","0"));
            hotkeyRemoteView=Integer.parseInt(p.getProperty("hotkey.remoteView","0"));
            hotkeyFreecam=Integer.parseInt(p.getProperty("hotkey.freecam","0"));
            hotkeyNightVision=Integer.parseInt(p.getProperty("hotkey.nightVision","0"));
            hotkeyClearWeather=Integer.parseInt(p.getProperty("hotkey.clearWeather","0"));
            renderSearch=Boolean.parseBoolean(p.getProperty("render.search","false"));
             renderTrajectories=Boolean.parseBoolean(p.getProperty("render.trajectories","false"));
            autoTool=Boolean.parseBoolean(p.getProperty("items.autoTool","false"));
            trajectoryHitPoint=Boolean.parseBoolean(p.getProperty("render.trajectoryHitPoint","true"));
            trajectoryColor=Math.max(0,Math.min(5,Integer.parseInt(p.getProperty("render.trajectoryColor","0"))));
            espPlayerSkeleton=Boolean.parseBoolean(p.getProperty("entity.playerSkeleton","false"));
            espMobSkeleton=Boolean.parseBoolean(p.getProperty("entity.mobSkeleton","false"));
            espPlayerGlow=Boolean.parseBoolean(p.getProperty("entity.playerGlow","false"));
            espMobGlow=Boolean.parseBoolean(p.getProperty("entity.mobGlow","false"));
            espItemGlow=Boolean.parseBoolean(p.getProperty("entity.itemGlow","false"));
            espMobBoxMode=Math.max(0,Math.min(1,Integer.parseInt(p.getProperty("entity.mobBoxMode","1"))));
            espGlowStrength=Math.max(1,Math.min(4,Integer.parseInt(p.getProperty("entity.glowStrength","2"))));
            espPlayerBoxMode=Math.max(0,Math.min(1,Integer.parseInt(p.getProperty("entity.playerBoxMode","1"))));
            espPlayerColor=Math.max(0,Math.min(5,Integer.parseInt(p.getProperty("entity.playerColor","0"))));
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
        p.setProperty("entity.range", Integer.toString(espEntityRange));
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
        p.setProperty("hotkey.playerEsp",Integer.toString(hotkeyPlayerEsp));
        p.setProperty("hotkey.mobEsp",Integer.toString(hotkeyMobEsp));
        p.setProperty("hotkey.chestEsp",Integer.toString(hotkeyChestEsp));
        p.setProperty("hotkey.itemEsp",Integer.toString(hotkeyItemEsp));
        p.setProperty("hotkey.trajectoryEsp",Integer.toString(hotkeyTrajectoryEsp));
        p.setProperty("hotkey.remoteView",Integer.toString(hotkeyRemoteView));
        p.setProperty("hotkey.freecam",Integer.toString(hotkeyFreecam));
        p.setProperty("hotkey.nightVision",Integer.toString(hotkeyNightVision));
        p.setProperty("hotkey.clearWeather",Integer.toString(hotkeyClearWeather));
        p.setProperty("render.search",Boolean.toString(renderSearch));
        p.setProperty("render.trajectories",Boolean.toString(renderTrajectories));
        p.setProperty("items.autoTool",Boolean.toString(autoTool));
        p.setProperty("render.trajectoryHitPoint",Boolean.toString(trajectoryHitPoint));
        p.setProperty("render.trajectoryColor",Integer.toString(trajectoryColor));
        p.setProperty("entity.playerSkeleton",Boolean.toString(espPlayerSkeleton));
        p.setProperty("entity.mobSkeleton",Boolean.toString(espMobSkeleton));
        p.setProperty("entity.playerGlow",Boolean.toString(espPlayerGlow));
        p.setProperty("entity.mobGlow",Boolean.toString(espMobGlow));
        p.setProperty("entity.itemGlow",Boolean.toString(espItemGlow));
        p.setProperty("entity.mobBoxMode",Integer.toString(espMobBoxMode));
        p.setProperty("entity.glowStrength",Integer.toString(espGlowStrength));
        p.setProperty("entity.playerBoxMode",Integer.toString(espPlayerBoxMode));
        p.setProperty("entity.playerColor",Integer.toString(espPlayerColor));
        p.setProperty("render.trueSight",Boolean.toString(renderTrueSight));""","ESP settings save")
s=s.replace("entityEsp=false; espPlayers=true; espMobs=true; save();",
            "entityEsp=false; espPlayers=true; espMobs=true; espChests=false; espSigns=false; espItems=false; noFog=false; noLight=false; noGuiBackground=false; caveViewer=false; save();")
api = """
    public static int getHotkey(String id){
        if("playerEsp".equals(id))return hotkeyPlayerEsp;
        if("mobEsp".equals(id))return hotkeyMobEsp;
        if("chestEsp".equals(id))return hotkeyChestEsp;
        if("itemEsp".equals(id))return hotkeyItemEsp;
        if("trajectoryEsp".equals(id))return hotkeyTrajectoryEsp;
        if("remoteView".equals(id))return hotkeyRemoteView;
        if("freecam".equals(id))return hotkeyFreecam;
        if("nightVision".equals(id))return hotkeyNightVision;
        if("clearWeather".equals(id))return hotkeyClearWeather;
        return 0;
    }
    public static void setHotkey(String id,int key){
        if(key>0){
            if(!"playerEsp".equals(id)&&hotkeyPlayerEsp==key)hotkeyPlayerEsp=0;
            if(!"mobEsp".equals(id)&&hotkeyMobEsp==key)hotkeyMobEsp=0;
            if(!"chestEsp".equals(id)&&hotkeyChestEsp==key)hotkeyChestEsp=0;
            if(!"itemEsp".equals(id)&&hotkeyItemEsp==key)hotkeyItemEsp=0;
            if(!"trajectoryEsp".equals(id)&&hotkeyTrajectoryEsp==key)hotkeyTrajectoryEsp=0;
            if(!"remoteView".equals(id)&&hotkeyRemoteView==key)hotkeyRemoteView=0;
            if(!"freecam".equals(id)&&hotkeyFreecam==key)hotkeyFreecam=0;
            if(!"nightVision".equals(id)&&hotkeyNightVision==key)hotkeyNightVision=0;
            if(!"clearWeather".equals(id)&&hotkeyClearWeather==key)hotkeyClearWeather=0;
        }
        if("playerEsp".equals(id))hotkeyPlayerEsp=key;
        else if("mobEsp".equals(id))hotkeyMobEsp=key;
        else if("chestEsp".equals(id))hotkeyChestEsp=key;
        else if("itemEsp".equals(id))hotkeyItemEsp=key;
        else if("trajectoryEsp".equals(id))hotkeyTrajectoryEsp=key;
        else if("remoteView".equals(id))hotkeyRemoteView=key;
        else if("freecam".equals(id))hotkeyFreecam=key;
        else if("nightVision".equals(id))hotkeyNightVision=key;
        else if("clearWeather".equals(id))hotkeyClearWeather=key;
    }
"""
idx=s.rfind("}")
if idx<0: raise SystemExit("PlutanaSettings class close missing")
s=s[:idx]+api+s[idx:]
settings_path.write_text(s,encoding="utf-8")

# Visible ESP tab: all entity/block/item ESP and rendering options are in this tab.
u=screen_path.read_text(encoding="utf-8")
u=add_import(u,"org.lwjgl.glfw.GLFW")
# Keep the seven tab slots aligned with the seven content pages, including on
# narrow scaled resolutions. Match the existing declaration rather than one
# brittle historical spelling.
tab_matches = list(re.finditer(r'String\[\]\s+names\s*=\s*[^;]+;', u))
if len(tab_matches) != 1:
    raise SystemExit("ESP tab names: expected one tab-name declaration, found " + str(len(tab_matches)))
tab_decl = 'String[] names=w<560?new String[]{"HUD","Marks","Block","ESP","Combat","More"}:new String[]{"HUD","Waypoints","Blocks","ESP","Combat","Performance"};'
u = u[:tab_matches[0].start()] + tab_decl + u[tab_matches[0].end():]
u=u.replace('t("Entity ESP","Enable entity highlighting",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);','')
u = re.sub(r"\n\s*(?=String\[\]\s+marks\s*=)", "\n  ", u, count=1)
u = u.replace("\\n  String[] marks", "\n  String[] marks")
u=once(u,
"""   t("Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   t("Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   t("Dropped items","Highlight dropped item stacks on the ground",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   t("Only current target","Outline only the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);""",
"""   t("Player ESP","Highlight nearby player entities",PlutanaSettings.espPlayers,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers;});
   t("Mob ESP","Highlight nearby living mobs",PlutanaSettings.espMobs,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espMobs=!PlutanaSettings.espMobs;});







   
      ok("Player ESP","Toggle key","Press a key to toggle Player ESP","playerEsp");
   ot("Player ESP","Player Tracers","Draw snap lines to players",PlutanaSettings.espPlayerTracers,()->PlutanaSettings.espPlayerTracers=!PlutanaSettings.espPlayerTracers);
   ot("Player ESP","Player Glow","Apply the vanilla glowing outline to players",PlutanaSettings.espPlayerGlow,()->PlutanaSettings.espPlayerGlow=!PlutanaSettings.espPlayerGlow);
   ot("Player ESP","Skeleton ESP","Draw a player skeleton guide",PlutanaSettings.espPlayerSkeleton,()->PlutanaSettings.espPlayerSkeleton=!PlutanaSettings.espPlayerSkeleton);
   od("Player ESP","Player box","Choose 2D camera-facing or 3D bounds",new String[]{"2D","3D"},PlutanaSettings.espPlayerBoxMode,()->PlutanaSettings.espPlayerBoxMode=(PlutanaSettings.espPlayerBoxMode+1)%2);
   od("Player ESP","Player color","Choose the player ESP color",new String[]{"White","Red","Cyan","Green","Purple","Yellow"},PlutanaSettings.espPlayerColor,()->PlutanaSettings.espPlayerColor=(PlutanaSettings.espPlayerColor+1)%6);
      ok("Mob ESP","Toggle key","Press a key to toggle Mob ESP","mobEsp");
   ot("Mob ESP","Mob Tracers","Draw snap lines to mobs",PlutanaSettings.espMobTracers,()->PlutanaSettings.espMobTracers=!PlutanaSettings.espMobTracers);
      ot("Mob ESP","Mob Glow","Apply the vanilla glowing outline to mobs",PlutanaSettings.espMobGlow,()->PlutanaSettings.espMobGlow=!PlutanaSettings.espMobGlow);
   a("Glow strength: "+new String[]{"Low","Medium","High","Ultra"}[PlutanaSettings.espGlowStrength-1],"Adjust the layered outline intensity used by player and mob glow",()->PlutanaSettings.espGlowStrength=PlutanaSettings.espGlowStrength%4+1);
   ot("Mob ESP","Mob Skeleton","Draw a simple mob skeleton guide",PlutanaSettings.espMobSkeleton,()->PlutanaSettings.espMobSkeleton=!PlutanaSettings.espMobSkeleton);
   od("Mob ESP","Mob box","Choose skeleton or full 3D bounds",new String[]{"Skeleton","3D box"},PlutanaSettings.espMobBoxMode,()->PlutanaSettings.espMobBoxMode=(PlutanaSettings.espMobBoxMode+1)%2);
   ok("Item ESP","Toggle key","Press a key to toggle Item ESP","itemEsp");
   ot("Item ESP","Item Tracers","Draw snap lines to dropped items",PlutanaSettings.espItemTracers,()->PlutanaSettings.espItemTracers=!PlutanaSettings.espItemTracers);
   t("Chest ESP","Highlight storage blocks and containers",PlutanaSettings.espChests,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espChests=!PlutanaSettings.espChests;});
       ok("Chest ESP","Toggle key","Press a key to toggle Chest ESP","chestEsp");
   ot("Chest ESP","Holiday Chests","Detect named seasonal and event chests",PlutanaSettings.espHolidayChests,()->PlutanaSettings.espHolidayChests=!PlutanaSettings.espHolidayChests);
   ot("Chest ESP","Trapped Chests","Include trapped chests",PlutanaSettings.espTrappedChests,()->PlutanaSettings.espTrappedChests=!PlutanaSettings.espTrappedChests);
   ot("Chest ESP","Ender Chests","Include ender chests",PlutanaSettings.espEnderChests,()->PlutanaSettings.espEnderChests=!PlutanaSettings.espEnderChests);
   ot("Chest ESP","Other Containers","Include barrels and shulker boxes",PlutanaSettings.espOtherContainers,()->PlutanaSettings.espOtherContainers=!PlutanaSettings.espOtherContainers);
   ot("Chest ESP","Chest Tracers","Draw snap lines to detected storage",PlutanaSettings.espChestTracers,()->PlutanaSettings.espChestTracers=!PlutanaSettings.espChestTracers);
   t("Ore ESP","Outline nearby ores and ancient debris",PlutanaSettings.espOres,()->PlutanaSettings.espOres=!PlutanaSettings.espOres);
   t("Spawner ESP","Outline monster spawners",PlutanaSettings.espSpawners,()->PlutanaSettings.espSpawners=!PlutanaSettings.espSpawners);
   t("Portal ESP","Outline portal blocks",PlutanaSettings.espPortals,()->PlutanaSettings.espPortals=!PlutanaSettings.espPortals);
   t("Auto Tool","Switch to the fastest suitable hotbar tool while mining",PlutanaSettings.autoTool,()->PlutanaSettings.autoTool=!PlutanaSettings.autoTool);
   a("Block ESP Range: "+PlutanaSettings.espBlockRange+" blocks","Cycle storage, ores, spawners and signs scan range",()->{int[] v={16,24,32,48,64};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=v[(i+1)%v.length];});
    a("Entity ESP Range: "+PlutanaSettings.espEntityRange+" blocks","Cycle player and mob detection distance",()->{int[] v={32,48,64,96,128};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espEntityRange)i++;PlutanaSettings.espEntityRange=v[(i+1)%v.length];});
    a("Block Visual Range: "+PlutanaSettings.worldVisualRange+" blocks","Distance limit for the targeted block outline and X-ray",()->{int[] v={32,48,64,96,128};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.worldVisualRange)i++;PlutanaSettings.worldVisualRange=v[(i+1)%v.length];PlutanaSettings.save();});
   t("Signs","Outline standing and wall signs",PlutanaSettings.espSigns,()->PlutanaSettings.espSigns=!PlutanaSettings.espSigns);
   t("Item ESP","Highlight dropped item entities",PlutanaSettings.espItems,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espItems=!PlutanaSettings.espItems;});
   ot("Item ESP","Item Glow","Use the vanilla entity glow outline for dropped items",PlutanaSettings.espItemGlow,()->PlutanaSettings.espItemGlow=!PlutanaSettings.espItemGlow);
   ot("Player ESP","Only current target","Limit ESP to the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Trajectory ESP","Predict projectile paths to block impact",PlutanaSettings.renderTrajectories,()->PlutanaSettings.renderTrajectories=!PlutanaSettings.renderTrajectories);
      ok("Trajectory ESP","Toggle key","Press a key to toggle Trajectory ESP","trajectoryEsp");
   ot("Trajectory ESP","Hit point","Mark the exact block collision point",PlutanaSettings.trajectoryHitPoint,()->PlutanaSettings.trajectoryHitPoint=!PlutanaSettings.trajectoryHitPoint);
   od("Trajectory ESP","Line color","Choose trajectory line color",new String[]{"Cyan","White","Red","Green","Purple","Yellow"},PlutanaSettings.trajectoryColor,()->PlutanaSettings.trajectoryColor=(PlutanaSettings.trajectoryColor+1)%6);
   t("No Fog","Disable world and distance fog",PlutanaSettings.noFog,()->PlutanaSettings.noFog=!PlutanaSettings.noFog);
   t("No GUI Background","Remove the dark background behind menus",PlutanaSettings.noGuiBackground,()->PlutanaSettings.noGuiBackground=!PlutanaSettings.noGuiBackground);
   t("Night Vision","Apply persistent night vision until disabled",PlutanaSettings.nightLighting,()->PlutanaSettings.nightLighting=!PlutanaSettings.nightLighting);
   ok("Night Vision","Toggle key","Press a key to toggle Night Vision","nightVision");""",
'ESP tab controls')


# Give other main toggles their own expandable option groups as well.
extra=[
('t("Beacon light columns","Show glowing particle beams at visible waypoints",PlutanaSettings.waypointBeacons,()->PlutanaSettings.waypointBeacons=!PlutanaSettings.waypointBeacons);',
 'ot("Waypoint HUD","Beacon light columns","Show glowing particle beams at visible waypoints",PlutanaSettings.waypointBeacons,()->PlutanaSettings.waypointBeacons=!PlutanaSettings.waypointBeacons);'),
('t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});',
 'ot("X-ray","Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});'),
('dropdown("Highlight animation","Choose how the targeted block outline animates",new String[]{"Static","Pulse","Rainbow"},PlutanaSettings.outlineAnimation,()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});',
 'od("Block outline","Highlight animation","Choose how the targeted block outline animates",new String[]{"Static","Pulse","Rainbow"},PlutanaSettings.outlineAnimation,()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});'),
('a("Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});',
 'oa("Block outline","Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});')
]
for old_text,new_text in extra:
    if old_text not in u: raise SystemExit("Expandable menu: missing related option: "+old_text[:70])
    u=u.replace(old_text,new_text)
# The title bar uses compact title-case branding; the version subtitle is omitted.
u=u.replace('label(m,"PLUTANA",x+40,y+12,WHITE);label(m,"CLIENT  •  1.16.5",x+40,y+28,MUTED);',
            'label(m,"Plutana",x+40,y+18,WHITE);')

# Turn the flat ESP list into expandable module rows. Each child remains a real
# setting row, but is only visible while its owning module is expanded.
row_pattern = 'private static class Row {String n,d;int y,value,min,max,type;boolean toggle,on;String[] options;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;type=t?0:1;}}'
row_updated = 'private static class Row {String n,d,parent,hotkey;int y,value,min,max,type;boolean toggle,on;String[] options;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;type=t?0:1;}}'
if u.count(row_pattern) != 1:
    raise SystemExit("Expandable menu: Row declaration anchor mismatch")
u = u.replace(row_pattern, row_updated)
rows_anchor = 'private final List<Row> rows=new ArrayList<Row>();'
if u.count(rows_anchor) != 1:
    raise SystemExit("Expandable menu: rows field anchor mismatch")
u = u.replace(rows_anchor, rows_anchor + ' private String listeningHotkey=null; private boolean navDragging=false; private int navScrollOffset=0; private static final Set<String> expandedRows=new HashSet<String>();')
methods_anchor = 'private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}'
methods_added = methods_anchor + '''
 private void ot(String parent,String n,String d,boolean v,Runnable r){Row q=new Row(n,d,true,v,r);q.parent=parent;rows.add(q);}
 private void oa(String parent,String n,String d,Runnable r){Row q=new Row(n,d,false,false,r);q.parent=parent;rows.add(q);}
 private void od(String parent,String n,String d,String[] options,int value,Runnable r){Row q=new Row(n,d,false,false,r);q.parent=parent;q.type=2;q.options=options;q.value=value;rows.add(q);}
 private void ok(String parent,String n,String d,String id){Row q=new Row(n,d,false,false,()->{});q.parent=parent;q.type=5;q.hotkey=id;q.value=PlutanaSettings.getHotkey(id);rows.add(q);}
 private String keyLabel(int key){if(key==0)return "UNBOUND";String n=GLFW.glfwGetKeyName(key,0);return n==null?"KEY "+key:n.toUpperCase(java.util.Locale.ROOT);}
 private boolean hasChildren(Row row){for(Row q:rows)if(row.n.equals(q.parent))return true;return false;}
 private boolean rowVisible(Row row){String p=row.parent;int guard=0;while(p!=null&&guard++<rows.size()){if(!expandedRows.contains(p))return false;Row owner=null;for(Row q:rows)if(q.n.equals(p)){owner=q;break;}if(owner==null)return false;p=owner.parent;}return true;}
 private void appendVisibleChildren(List<Row> out,String parent,int depth){if(depth>rows.size())return;for(Row child:rows){if(parent.equals(child.parent)){out.add(child);if(expandedRows.contains(child.n))appendVisibleChildren(out,child.n,depth+1);}}}
 private List<Row> visibleRows(){List<Row> out=new ArrayList<Row>();for(Row q:rows){if(q.parent==null){out.add(q);if(expandedRows.contains(q.n))appendVisibleChildren(out,q.n,0);}}return out;}
'''
if u.count(methods_anchor) != 1:
    raise SystemExit("Expandable menu: row helper anchor mismatch")
u = u.replace(methods_anchor, methods_added)
u = u.replace('rows.size()*49-(bottom-top-12)', 'visibleRows().stream().mapToInt(q -> q.type==4?28:42).sum()-(bottom-top-12)')
u = u.replace('for(Row r:rows){r.y=ry;', 'for(Row r:visibleRows()){r.y=ry;')
u = u.replace('for(Row r:rows)if(my>=r.y&&my<=r.y+42){', 'for(Row r:visibleRows())if(my>=r.y&&my<=r.y+42){')
click_old = 'if(r.type==3){sliderMode=rows.indexOf(r);updateMenuSlider(r,mx,contentR);return true;}if(r.type==2){'
click_new = 'if(r.type==5){listeningHotkey=r.hotkey;return true;}if(hasChildren(r)&&mx>=contentR-91&&mx<=contentR-64){if(!expandedRows.add(r.n))expandedRows.remove(r.n);max=Math.max(0,visibleRows().stream().mapToInt(q -> q.type==4?28:42).sum()-(bottom-top-12));scroll=Math.min(scroll,max);tabScroll[tab]=scroll;return true;}if(r.type==3){sliderMode=rows.indexOf(r);updateMenuSlider(r,mx,contentR);return true;}if(r.type==2){'
if u.count(click_old) != 1:
    raise SystemExit("Expandable menu: click handler anchor mismatch")
u = u.replace(click_old, click_new)
toggle_draw = 'if(r.type==0){int sx=contentR-58;AbstractGui.fill(m,sx,ry+11,sx+39,ry+31,r.on?0xFF42B9C8:0xFF34495C);AbstractGui.fill(m,r.on?sx+21:sx+3,ry+13,r.on?sx+35:sx+17,ry+29,0xFFF4FAFF);}'
toggle_draw_new = 'if(r.type==0){if(hasChildren(r))label(m,expandedRows.contains(r.n)?"v":">",contentR-84,ry+16,MUTED);int sx=contentR-58;AbstractGui.fill(m,sx,ry+11,sx+39,ry+31,r.on?0xFF8D55C7:0xFF292431);AbstractGui.fill(m,r.on?sx+21:sx+3,ry+13,r.on?sx+35:sx+17,ry+29,0xFFF4F0FA);}'
if u.count(toggle_draw) != 1:
    raise SystemExit("Expandable menu: toggle renderer anchor mismatch")
u = u.replace(toggle_draw, toggle_draw_new)
u = u.replace('else if(r.type==2){String val=r.options', 'else if(r.type==5){String keyText=listeningHotkey!=null&&listeningHotkey.equals(r.hotkey)?"PRESS A KEY":keyLabel(PlutanaSettings.getHotkey(r.hotkey));int sx=contentR-Math.max(92,font.getStringWidth(keyText)+22)-18;AbstractGui.fill(m,sx,ry+9,contentR-18,ry+33,listeningHotkey!=null&&listeningHotkey.equals(r.hotkey)?0xFF3B718E:0xFF263D52);label(m,keyText,sx+10,ry+17,0xFFBDEBF5);}else if(r.type==2){String val=r.options',1)
u = u.replace('@Override public boolean keyPressed(int k,int s,int m){if(k==256){if(pickerOpen){pickerOpen=false;return true;}minecraft.displayGuiScreen(null);return true;}return super.keyPressed(k,s,m);}',
'@Override public boolean keyPressed(int k,int s,int m){if(listeningHotkey!=null){String id=listeningHotkey;listeningHotkey=null;if(k==256)return true;int current=PlutanaSettings.getHotkey(id);int next=(k==259||k==261||k==current)?0:k;PlutanaSettings.setHotkey(id,next);PlutanaSettings.save();build();return true;}if(k==256){if(pickerOpen){pickerOpen=false;return true;}minecraft.displayGuiScreen(null);return true;}return super.keyPressed(k,s,m);}')
u = u.replace('label(m,fit(r.n,listW-150),contentL+17,ry+7,WHITE);', 'label(m,fit(r.n,listW-150),contentL+(r.parent==null?17:23),ry+7,WHITE);')
u = u.replace('label(m,fit(r.d,listW-150),contentL+17,ry+23,MUTED);', 'label(m,fit(r.d,listW-150),contentL+(r.parent==null?17:27),ry+23,MUTED);')

# Promote module toggles to expandable parents and nest their related settings.
replacements = [
('t("Players","Highlight nearby player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);','t("Player ESP","Highlight nearby player entities",PlutanaSettings.espPlayers,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers;});'),
('t("Mobs","Highlight nearby living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);','t("Mob ESP","Highlight nearby living mobs",PlutanaSettings.espMobs,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espMobs=!PlutanaSettings.espMobs;});'),






('t("Entity Tracers","Draw lines to ESP entities",PlutanaSettings.espEntityTracers,()->PlutanaSettings.espEntityTracers=!PlutanaSettings.espEntityTracers);',''),
('t("Player Tracers","Draw lines to players",PlutanaSettings.espPlayerTracers,()->PlutanaSettings.espPlayerTracers=!PlutanaSettings.espPlayerTracers);','ot("Player ESP","Player Tracers","Draw snap lines to players",PlutanaSettings.espPlayerTracers,()->PlutanaSettings.espPlayerTracers=!PlutanaSettings.espPlayerTracers);'),
('t("Mob Tracers","Draw lines to mobs",PlutanaSettings.espMobTracers,()->PlutanaSettings.espMobTracers=!PlutanaSettings.espMobTracers);','ot("Mob ESP","Mob Tracers","Draw snap lines to mobs",PlutanaSettings.espMobTracers,()->PlutanaSettings.espMobTracers=!PlutanaSettings.espMobTracers);'),
('t("Item Tracers","Draw lines to dropped items",PlutanaSettings.espItemTracers,()->PlutanaSettings.espItemTracers=!PlutanaSettings.espItemTracers);','ot("Item ESP","Item Tracers","Draw snap lines to dropped items",PlutanaSettings.espItemTracers,()->PlutanaSettings.espItemTracers=!PlutanaSettings.espItemTracers);'),
('t("Ore ESP","Outline nearby ores and ancient debris",PlutanaSettings.espOres,()->PlutanaSettings.espOres=!PlutanaSettings.espOres);','t("Ore ESP","Outline nearby ores and ancient debris",PlutanaSettings.espOres,()->PlutanaSettings.espOres=!PlutanaSettings.espOres);'),
('t("Spawner ESP","Outline monster spawners",PlutanaSettings.espSpawners,()->PlutanaSettings.espSpawners=!PlutanaSettings.espSpawners);','t("Spawner ESP","Outline monster spawners",PlutanaSettings.espSpawners,()->PlutanaSettings.espSpawners=!PlutanaSettings.espSpawners);'),
('t("Portal ESP","Outline portal blocks",PlutanaSettings.espPortals,()->PlutanaSettings.espPortals=!PlutanaSettings.espPortals);','t("Portal ESP","Outline portal blocks",PlutanaSettings.espPortals,()->PlutanaSettings.espPortals=!PlutanaSettings.espPortals);'),
('a("Block ESP Range: "+PlutanaSettings.espBlockRange+" blocks","Cycle storage, ores, spawners and signs scan range",()->{int[] v={16,24,32,48,64};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=v[(i+1)%v.length];});','a("Block ESP Range: "+PlutanaSettings.espBlockRange+" blocks","Cycle storage, ores, spawners and signs scan range",()->{int[] v={16,24,32,48,64};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=v[(i+1)%v.length];});'),
('t("Signs","Outline standing and wall signs",PlutanaSettings.espSigns,()->PlutanaSettings.espSigns=!PlutanaSettings.espSigns);','t("Signs","Outline standing and wall signs",PlutanaSettings.espSigns,()->PlutanaSettings.espSigns=!PlutanaSettings.espSigns);'),
('t("Dropped items","Outline dropped item entities",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);','t("Item ESP","Highlight dropped item entities",PlutanaSettings.espItems,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espItems=!PlutanaSettings.espItems;});'),
('t("Only current target","Limit living-entity ESP to the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);','ot("Player ESP","Only current target","Limit ESP to the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);'),
('t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);','t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);')
]
for old_text, new_text in replacements:
    if old_text in u:
        u = u.replace(old_text, new_text, 1)
        continue
    if new_text and new_text in u:
        continue
    field = re.search(r"PlutanaSettings\.([A-Za-z_$][\w$]*)", old_text)
    if field:
        pattern = re.compile(r"(?m)^\s*(?:t|ot|a|oa)\([^;\n]*PlutanaSettings\." + re.escape(field.group(1)) + r"[^;\n]*;")
        matches = list(pattern.finditer(u))
        if len(matches) == 1:
            u = u[:matches[0].start()] + (new_text if new_text else "") + u[matches[0].end():]
            continue
    if new_text == "":
        continue
    raise SystemExit("Expandable ESP: missing menu setting: " + old_text[:72])

# ESP has one expandable group only. All controls beneath Entity ESP are
# direct children; child toggles must never spawn another dropdown level.
# Keep each module as an independent expandable parent.

# Remove the legacy flat trajectory row now that its master toggle owns child options.
u=u.replace('t("Trajectories","Draw projectile flight paths",PlutanaSettings.renderTrajectories,()->PlutanaSettings.renderTrajectories=!PlutanaSettings.renderTrajectories);','')
u=u.replace('if(mx>=contentL&&mx<=contentR&&my>=top&&my<=bottom){for(Row r:visibleRows())','if(mx>=contentL&&mx<=contentR-8&&my>=top&&my<=bottom){for(Row r:visibleRows())')
screen_path.write_text(u,encoding="utf-8")

# Actual runtime behavior: entity, dropped-item and nearby block outlines.
h=hooks_path.read_text(encoding="utf-8")
# The hook class is generated in our own package, so MCP's vanilla imports are
# not inherited. Add every 1.16.5 mapped block/entity type used by the ESP code.
for name in (
    "net.minecraft.tileentity.ChestTileEntity",
    "net.minecraft.block.AbstractChestBlock",
    "net.minecraft.block.TrappedChestBlock",
    "net.minecraft.block.EnderChestBlock",
    "net.minecraft.block.BarrelBlock",
    "net.minecraft.block.ShulkerBoxBlock",
    "net.minecraft.block.AbstractSignBlock",
    "net.minecraft.entity.item.ItemEntity",
):
    h=add_import(h,name)
h=h.replace("net.minecraft.client.renderer.RenderType lines=ESP_LINES;",
            "net.minecraft.client.renderer.RenderType lines=net.minecraft.client.renderer.RenderType.getLines();")

h=once(h,"private static boolean ownsNightVision=false;",
"""private static boolean ownsNightVision=false;
 private static double originalGamma=-1.0D;
 // Ambient-occlusion is controlled by the 1.16.5 options field in GameSettings; avoid touching it here.
 private static long lastBlockEspScan=-1L;
 private static long lastBlockEspCompleteTick=-1L;
 private static int blockScanCursor=0;
 private static boolean blockScanComplete=false;
 private static BlockPos blockScanCenter=null;
 private static Object blockScanWorld=null;
 private static String blockScanConfig="";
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
  private static final java.util.List<BlockPos> ESP_BLOCK_SCAN_CACHE=new java.util.ArrayList<BlockPos>();""","runtime state")
# Night Vision uses the existing nightLighting potion-effect condition.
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
    for(net.minecraft.entity.Entity candidate:mc.world.getAllEntities()){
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
 private static void scanEspBlocks(Minecraft mc){
  if(mc==null||mc.player==null||mc.world==null)return;
  long tick=mc.player.ticksExisted;
  if(lastBlockEspScan==tick)return;
  lastBlockEspScan=tick;
  boolean enabled=PlutanaSettings.espChests||PlutanaSettings.espSigns||PlutanaSettings.espOres||
   PlutanaSettings.espSpawners||PlutanaSettings.espPortals||PlutanaSettings.renderSearch||PlutanaSettings.renderBaseFinder;
  if(!enabled){ESP_BLOCK_CACHE.clear();ESP_BLOCK_SCAN_CACHE.clear();blockScanCursor=0;blockScanComplete=false;blockScanCenter=null;blockScanWorld=null;return;}
  int range=Math.max(16,Math.min(64,PlutanaSettings.espBlockRange));
  String config=range+":"+PlutanaSettings.espChests+":"+PlutanaSettings.espSigns+":"+
   PlutanaSettings.espHolidayChests+":"+PlutanaSettings.espTrappedChests+":"+PlutanaSettings.espEnderChests+":"+
   PlutanaSettings.espOtherContainers+":"+PlutanaSettings.espOres+":"+PlutanaSettings.espSpawners+":"+
   PlutanaSettings.espPortals+":"+PlutanaSettings.renderSearch+":"+PlutanaSettings.renderBaseFinder;
  BlockPos playerPos=mc.player.getPosition();
  int dx=blockScanCenter==null?0:playerPos.getX()-blockScanCenter.getX();
  int dz=blockScanCenter==null?0:playerPos.getZ()-blockScanCenter.getZ();
  boolean worldChanged=blockScanWorld!=mc.world;
  if(worldChanged)ESP_BLOCK_CACHE.clear();
  boolean moved=blockScanComplete&&dx*dx+dz*dz>=64;
  boolean refresh=blockScanComplete&&lastBlockEspCompleteTick>=0L&&tick-lastBlockEspCompleteTick>=100L;
  if(worldChanged||blockScanCenter==null||moved||!config.equals(blockScanConfig)||refresh){
   blockScanWorld=mc.world;blockScanCenter=playerPos.toImmutable();blockScanConfig=config;
   blockScanCursor=0;blockScanComplete=false;ESP_BLOCK_SCAN_CACHE.clear();
  }
  if(blockScanComplete)return;
  int minY=Math.max(0,blockScanCenter.getY()-16);
  int maxY=Math.min(255,blockScanCenter.getY()+16);
  int yCount=maxY-minY+1;
  int width=range*2+1;
  int total=width*width*yCount;
  int end=Math.min(total,blockScanCursor+4096);
  for(int index=blockScanCursor;index<end;index++){
   int xOffset=index/(width*yCount);
   int within=index%(width*yCount);
   int zOffset=within/yCount;
   int y=minY+(within%yCount);
   int x=blockScanCenter.getX()-range+xOffset;
   int z=blockScanCenter.getZ()-range+zOffset;
   BlockPos pos=new BlockPos(x,y,z);
   if(!mc.world.isBlockLoaded(pos))continue;
   net.minecraft.block.Block block=mc.world.getBlockState(pos).getBlock();
   net.minecraft.util.ResourceLocation blockId=net.minecraft.util.registry.Registry.BLOCK.getKey(block);
   String blockName=blockId==null?\"\":blockId.getPath();
   boolean trapped=block instanceof TrappedChestBlock||\"trapped_chest\".equals(blockName);
   boolean chest=block instanceof AbstractChestBlock||trapped||\"chest\".equals(blockName);
   boolean ender=block instanceof EnderChestBlock;
   boolean other=block instanceof BarrelBlock||block instanceof ShulkerBoxBlock;
   boolean holiday=chest&&isHolidayChest(mc,pos);
   boolean storage=PlutanaSettings.espChests&&((chest&&(!trapped||PlutanaSettings.espTrappedChests)&&(!holiday||PlutanaSettings.espHolidayChests))||
     (ender&&PlutanaSettings.espEnderChests)||(other&&PlutanaSettings.espOtherContainers));
   boolean ore=PlutanaSettings.espOres&&(blockName.endsWith("_ore")||blockName.equals("ancient_debris"));
   boolean spawner=PlutanaSettings.espSpawners&&blockName.equals("spawner");
   boolean portal=PlutanaSettings.espPortals&&(blockName.equals("nether_portal")||blockName.equals("end_portal")||blockName.equals("end_gateway"));
   boolean search=PlutanaSettings.renderSearch&&(blockName.endsWith("_ore")||blockName.equals("ancient_debris")||
    blockName.equals("spawner")||blockName.contains("chest")||blockName.equals("barrel"));
   boolean base=PlutanaSettings.renderBaseFinder&&(block instanceof AbstractChestBlock||block instanceof BarrelBlock||
    block instanceof net.minecraft.block.AbstractFurnaceBlock||block instanceof net.minecraft.block.CraftingTableBlock||
    block instanceof AbstractSignBlock||block instanceof net.minecraft.block.DoorBlock||block instanceof net.minecraft.block.BedBlock||
    block instanceof net.minecraft.block.RedstoneWireBlock||block instanceof net.minecraft.block.RepeaterBlock||
    block instanceof net.minecraft.block.ComparatorBlock);
   if(storage||(PlutanaSettings.espSigns&&block instanceof AbstractSignBlock)||ore||spawner||portal||search||base)
    ESP_BLOCK_SCAN_CACHE.add(pos.toImmutable());
  }
  blockScanCursor=end;
  if(blockScanCursor>=total){
   ESP_BLOCK_CACHE.clear();ESP_BLOCK_CACHE.addAll(ESP_BLOCK_SCAN_CACHE);
   blockScanComplete=true;lastBlockEspCompleteTick=tick;
  }
 }
 public static void renderEntityEsp(MatrixStack matrices, net.minecraft.client.renderer.ActiveRenderInfo camera){""","ESP render insertion")
h=once(h,
"""  if(!PlutanaSettings.entityEsp||PlutanaSettings.espMode==0||mc==null||mc.world==null||mc.player==null||camera==null)return;
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();""",
"""  if(mc==null||mc.world==null||mc.player==null||camera==null)return;
  updateNoLight(mc);
  boolean drawLiving=(PlutanaSettings.entityEsp&&(PlutanaSettings.espPlayers||PlutanaSettings.espMobs))||PlutanaSettings.renderProphuntEsp;
  boolean drawObjects=PlutanaSettings.espItems||PlutanaSettings.espChests||PlutanaSettings.espSigns||PlutanaSettings.espOres||PlutanaSettings.espSpawners||PlutanaSettings.espPortals||PlutanaSettings.renderSearch||PlutanaSettings.renderBaseFinder;
  boolean drawTrajectory=PlutanaSettings.renderTrajectories;
  if(!drawLiving&&!drawObjects&&!drawTrajectory)return;
  scanEspBlocks(mc);
  net.minecraft.client.renderer.IRenderTypeBuffer.Impl buffers=mc.getRenderTypeBuffers().getBufferSource();""","ESP render gate")
anchor="  for(Entity e:mc.world.getAllEntities()){"
pos=h.find(anchor, h.find("boolean drawObjects="))
if pos<0: raise SystemExit("dropped item ESP: renderer entity loop not found")
insert="""  if(PlutanaSettings.renderTrajectories){
   net.minecraft.item.ItemStack held=mc.player.getHeldItemMainhand();
   net.minecraft.item.Item item=held.getItem();
   boolean projectile=item instanceof net.minecraft.item.BowItem||item instanceof net.minecraft.item.CrossbowItem||
    item instanceof net.minecraft.item.TridentItem||item instanceof net.minecraft.item.SnowballItem||
    item instanceof net.minecraft.item.EggItem||item instanceof net.minecraft.item.EnderPearlItem||
    item instanceof net.minecraft.item.PotionItem||item instanceof net.minecraft.item.FishingRodItem;
   boolean activelyUsing=mc.player.isHandActive()&&mc.player.getActiveItemStack().getItem()==item;
   boolean readyToLaunch=(item instanceof net.minecraft.item.CrossbowItem)?net.minecraft.item.CrossbowItem.isCharged(held):activelyUsing;
   if(projectile&&readyToLaunch){
    boolean bow=item instanceof net.minecraft.item.BowItem;
    boolean crossbow=item instanceof net.minecraft.item.CrossbowItem;
    int usedTicks=mc.player.isHandActive()&&mc.player.getActiveItemStack().getItem()==item?
     Math.max(0,mc.player.getActiveItemStack().getUseDuration()-mc.player.getItemInUseCount()):0;
    double draw=1.0D;
    if(bow){double t=Math.min(1.0D,usedTicks/20.0D);draw=Math.max(0.0D,Math.min(1.0D,(t*t+2.0D*t)/3.0D));if(usedTicks<=0)draw=0.0D;}
    if(crossbow){double t=Math.min(1.0D,usedTicks/25.0D);draw=net.minecraft.item.CrossbowItem.isCharged(held)?1.0D:t;if(draw<=0.0D)draw=0.001D;}
    double speed=bow?3.0D*draw:(crossbow?3.15D:
     (item instanceof net.minecraft.item.TridentItem?2.5D:(item instanceof net.minecraft.item.FishingRodItem?0.6D:(item instanceof net.minecraft.item.PotionItem?0.5D:1.5D))));

    double gravity=(item instanceof net.minecraft.item.SnowballItem||item instanceof net.minecraft.item.EggItem||item instanceof net.minecraft.item.EnderPearlItem||item instanceof net.minecraft.item.FishingRodItem)?0.03D:0.05D;
    net.minecraft.util.math.vector.Vector3d look=mc.player.getLookVec().normalize();
    net.minecraft.util.math.vector.Vector3d worldPos=mc.player.getPositionVec().add(0.0D,mc.player.getEyeHeight()-0.12D,0.0D).add(look.scale(0.16D));
    net.minecraft.util.math.vector.Vector3d shooterMotion=mc.player.getMotion();
    net.minecraft.util.math.vector.Vector3d velocity=look.scale(speed).add(shooterMotion.x,mc.player.isOnGround()?0.0D:shooterMotion.y,shooterMotion.z);
    float[][] colors={{0.72F,0.42F,0.96F},{0.94F,0.94F,0.98F},{0.55F,0.30F,0.78F},{0.82F,0.72F,0.94F},{0.68F,0.52F,0.86F},{0.98F,0.96F,1.0F}};
    float[] tc=colors[Math.min(5,Math.max(0,PlutanaSettings.trajectoryColor))];
    net.minecraft.util.math.vector.Vector3d previous=worldPos;
    if(speed>0.01D)for(int step=0;step<400;step++){
     double dt=0.1D;
     net.minecraft.util.math.vector.Vector3d next=previous.add(velocity.scale(dt));
     net.minecraft.util.math.BlockRayTraceResult hit=mc.world.rayTraceBlocks(new net.minecraft.util.math.RayTraceContext(previous,next,
      net.minecraft.util.math.RayTraceContext.BlockMode.COLLIDER,net.minecraft.util.math.RayTraceContext.FluidMode.NONE,mc.player));
     net.minecraft.util.math.vector.Vector3d entityPoint=null;
     double entityDistance=Double.MAX_VALUE;
     for(net.minecraft.entity.Entity candidate:mc.world.getEntitiesInAABBexcluding(mc.player,new net.minecraft.util.math.AxisAlignedBB(previous,next).grow(0.35D),e->e!=mc.player&&e.isAlive()&&e.canBeCollidedWith()&&!e.isSpectator())){
      net.minecraft.util.math.AxisAlignedBB candidateBox=candidate.getBoundingBox().grow(0.3D);
      double sx=previous.x,sy=previous.y,sz=previous.z,dx=next.x-sx,dy=next.y-sy,dz=next.z-sz;
      double tMin=0.0D,tMax=1.0D;
      double[] starts={sx,sy,sz},deltas={dx,dy,dz},mins={candidateBox.minX,candidateBox.minY,candidateBox.minZ},maxs={candidateBox.maxX,candidateBox.maxY,candidateBox.maxZ};
      for(int axis=0;axis<3;axis++){if(Math.abs(deltas[axis])<1.0E-9D){if(starts[axis]<mins[axis]||starts[axis]>maxs[axis]){tMin=2.0D;break;}}else{double ta=(mins[axis]-starts[axis])/deltas[axis],tb=(maxs[axis]-starts[axis])/deltas[axis];if(ta>tb){double swap=ta;ta=tb;tb=swap;}tMin=Math.max(tMin,ta);tMax=Math.min(tMax,tb);if(tMin>tMax)break;}}
      if(tMin<=tMax&&tMin<=1.0D){net.minecraft.util.math.vector.Vector3d candidatePoint=previous.add(dx*tMin,dy*tMin,dz*tMin);double distance=previous.squareDistanceTo(candidatePoint);if(distance<entityDistance){entityDistance=distance;entityPoint=candidatePoint;}}
     }
     boolean hitEntity=entityPoint!=null&&(hit.getType()!=net.minecraft.util.math.RayTraceResult.Type.BLOCK||entityDistance<previous.squareDistanceTo(hit.getHitVec()));
     net.minecraft.util.math.vector.Vector3d end=hitEntity?entityPoint:(hit.getType()==net.minecraft.util.math.RayTraceResult.Type.BLOCK?hit.getHitVec():next);
     espLine(matrices,vb,previous.x-view.x,previous.y-view.y,previous.z-view.z,
      end.x-view.x,end.y-view.y,end.z-view.z,tc[0],tc[1],tc[2]);
     if(hitEntity||hit.getType()==net.minecraft.util.math.RayTraceResult.Type.BLOCK){
      if(PlutanaSettings.trajectoryHitPoint){
       net.minecraft.util.math.vector.Vector3d point=hitEntity?entityPoint:hit.getHitVec();
       double radius=0.09D;
       net.minecraft.util.math.AxisAlignedBB marker=new net.minecraft.util.math.AxisAlignedBB(
        point.x-radius-view.x,point.y-radius-view.y,point.z-radius-view.z,
        point.x+radius-view.x,point.y+radius-view.y,point.z+radius-view.z);
       drawBox(matrices,vb,marker,0.82F,0.62F,1.0F);
      }
      break;
     }
     previous=next;
     velocity=velocity.scale(Math.pow(0.99D,dt)).add(0.0D,-gravity*dt,0.0D);
     if(previous.distanceTo(worldPos)>96.0D)break;
    }
   }
  }
  if(PlutanaSettings.entityEsp&&PlutanaSettings.espPlayers&&(PlutanaSettings.espPlayerSkeleton||PlutanaSettings.espPlayerBoxMode>=0)){
   float[][] pc={{1.0F,1.0F,1.0F},{1.0F,0.22F,0.22F},{0.2F,0.85F,1.0F},{0.25F,1.0F,0.35F},{0.75F,0.35F,1.0F},{1.0F,0.85F,0.2F}};
   float[] color=pc[PlutanaSettings.espPlayerColor];
   double yaw=Math.toRadians(camera.getYaw());
   for(Entity target:ESP_RENDER_CACHE){
    if(!(target instanceof net.minecraft.entity.player.PlayerEntity)||target==mc.player||!target.isAlive())continue;
    if(mc.player.getDistanceSq(target)>(double)PlutanaSettings.espEntityRange*PlutanaSettings.espEntityRange)continue;
    if(PlutanaSettings.espOnlyTarget&&(!(mc.objectMouseOver instanceof net.minecraft.util.math.EntityRayTraceResult)||
     ((net.minecraft.util.math.EntityRayTraceResult)mc.objectMouseOver).getEntity()!=target))continue;
    net.minecraft.util.math.AxisAlignedBB bounds=target.getBoundingBox();
    double x0=bounds.minX-view.x,x1=bounds.maxX-view.x,y0=bounds.minY-view.y,y1=bounds.maxY-view.y,z0=bounds.minZ-view.z,z1=bounds.maxZ-view.z;
    if(PlutanaSettings.espPlayerBoxMode==1)drawBox(matrices,vb,new net.minecraft.util.math.AxisAlignedBB(x0,y0,z0,x1,y1,z1),color[0],color[1],color[2]);
     if(PlutanaSettings.espPlayerGlow){for(int layer=0;layer<PlutanaSettings.espGlowStrength;layer++){double ex=0.018D+layer*0.018D;float fade=1.0F-layer*0.12F;drawBox(matrices,vb,new net.minecraft.util.math.AxisAlignedBB(x0-ex,y0-ex,z0-ex,x1+ex,y1+ex,z1+ex),color[0]*fade,color[1]*fade,color[2]*fade);}}
    else{
     double cx=(x0+x1)*0.5D,cz=(z0+z1)*0.5D,half=Math.max(0.18D,(x1-x0)*0.65D);
     double sx=Math.cos(yaw)*half,sz=Math.sin(yaw)*half;
     espLine(matrices,vb,cx-sx,y0,cz-sz,cx+sx,y0,cz+sz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx-sx,y1,cz-sz,cx+sx,y1,cz+sz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx-sx,y0,cz-sz,cx-sx,y1,cz-sz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx+sx,y0,cz+sz,cx+sx,y1,cz+sz,color[0],color[1],color[2]);
    }
    if(PlutanaSettings.espPlayerSkeleton){
     double cx=(x0+x1)*0.5D,cz=(z0+z1)*0.5D,h=y1-y0;
     double head=y0+h*0.91D,neck=y0+h*0.79D,shoulder=y0+h*0.73D,hip=y0+h*0.48D,foot=y0+h*0.05D;
     double side=Math.max(0.12D,(x1-x0)*0.75D);
     espLine(matrices,vb,cx,head,cz,cx,neck,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx,neck,cz,cx,hip,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx-side,shoulder,cz,cx+side,shoulder,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx,shoulder,cz,cx-side*1.2D,hip,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx,shoulder,cz,cx+side*1.2D,hip,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx,hip,cz,cx-side*0.55D,foot,cz,color[0],color[1],color[2]);
     espLine(matrices,vb,cx,hip,cz,cx+side*0.55D,foot,cz,color[0],color[1],color[2]);
    }
    if(PlutanaSettings.espPlayerTracers){
     double tx=(x0+x1)*0.5D,ty=(y0+y1)*0.5D,tz=(z0+z1)*0.5D;
     espLine(matrices,vb,0.0D,0.0D,0.0D,tx,ty,tz,color[0],color[1],color[2]);
    }
   }
  }
  for(Entity e:mc.world.getAllEntities()){
"""
h=h[:pos]+insert+h[pos+len(anchor):]
h=once(h,
"""  buffers.finish(lines);
  RenderSystem.lineWidth(1.0F);RenderSystem.enableDepthTest();RenderSystem.disableBlend();RenderSystem.enableTexture();
 }
 private static void espLine""",
"""  for(BlockPos pos:ESP_BLOCK_CACHE){
   net.minecraft.block.BlockState state=mc.world.getBlockState(pos);
   net.minecraft.util.math.AxisAlignedBB box;
   net.minecraft.util.ResourceLocation blockId=net.minecraft.util.registry.Registry.BLOCK.getKey(state.getBlock());
   String blockName=blockId==null?"":blockId.getPath();
   boolean portal=PlutanaSettings.espPortals&&(blockName.equals("nether_portal")||blockName.equals("end_portal")||blockName.equals("end_gateway"));
   if(portal&&blockName.equals("nether_portal")){
    net.minecraft.util.Direction.Axis axis=state.get(net.minecraft.block.NetherPortalBlock.AXIS);
    net.minecraft.util.math.AxisAlignedBB portalShape=axis==net.minecraft.util.Direction.Axis.X?
     new net.minecraft.util.math.AxisAlignedBB(0.0D,0.0D,0.46875D,1.0D,1.0D,0.53125D):
     new net.minecraft.util.math.AxisAlignedBB(0.46875D,0.0D,0.0D,0.53125D,1.0D,1.0D);
    box=portalShape.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.015D);
   }else if(portal){
    net.minecraft.util.math.AxisAlignedBB portalShape=new net.minecraft.util.math.AxisAlignedBB(0.0D,0.0D,0.0D,1.0D,0.0625D,1.0D);
    box=portalShape.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.015D);
   }else{
    net.minecraft.util.math.shapes.VoxelShape voxel=state.getShape(mc.world,pos);
    if(voxel==null||voxel.isEmpty())continue;
    net.minecraft.util.math.AxisAlignedBB shape=voxel.getBoundingBox();
    box=shape.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.015D);
   }
   boolean trapped=state.getBlock() instanceof TrappedChestBlock||\"trapped_chest\".equals(blockName);
   boolean chest=state.getBlock() instanceof AbstractChestBlock||trapped||\"chest\".equals(blockName);
   boolean holiday=chest&&isHolidayChest(mc,pos);
   boolean ender=state.getBlock() instanceof EnderChestBlock;
   boolean container=state.getBlock() instanceof BarrelBlock||state.getBlock() instanceof ShulkerBoxBlock;
   boolean storage=PlutanaSettings.espChests&&((chest&&(!trapped||PlutanaSettings.espTrappedChests)&&(!holiday||PlutanaSettings.espHolidayChests))||
    (ender&&PlutanaSettings.espEnderChests)||(container&&PlutanaSettings.espOtherContainers));
   boolean sign=PlutanaSettings.espSigns&&state.getBlock() instanceof AbstractSignBlock;
   boolean ore=PlutanaSettings.espOres&&(blockName.endsWith("_ore")||blockName.equals("ancient_debris"));
   boolean spawner=PlutanaSettings.espSpawners&&blockName.equals("spawner");
   boolean search=PlutanaSettings.renderSearch&&(blockName.endsWith("_ore")||blockName.equals("ancient_debris")||blockName.equals("spawner")||blockName.contains("chest")||blockName.equals("barrel"));
   boolean base=PlutanaSettings.renderBaseFinder&&(state.getBlock() instanceof AbstractChestBlock||state.getBlock() instanceof BarrelBlock||
    state.getBlock() instanceof net.minecraft.block.AbstractFurnaceBlock||state.getBlock() instanceof net.minecraft.block.CraftingTableBlock||
    state.getBlock() instanceof AbstractSignBlock||state.getBlock() instanceof net.minecraft.block.DoorBlock||state.getBlock() instanceof net.minecraft.block.BedBlock||
    state.getBlock() instanceof net.minecraft.block.RedstoneWireBlock||state.getBlock() instanceof net.minecraft.block.RepeaterBlock||
    state.getBlock() instanceof net.minecraft.block.ComparatorBlock);
   if(!(storage||sign||ore||spawner||portal||search||base))continue;
   float cr=holiday?1.0F:(trapped?1.0F:(ender?0.55F:(container?0.25F:0.25F)));
   float cg=holiday?0.18F:(trapped?0.28F:(ender?0.25F:(container?0.78F:0.78F)));
   float cb=holiday?0.12F:(trapped?0.12F:(ender?1.0F:(container?1.0F:0.20F)));
   if(ore){cr=0.20F;cg=0.95F;cb=0.35F;}
   if(spawner){cr=0.75F;cg=0.30F;cb=1.0F;}
   if(portal){cr=0.25F;cg=0.55F;cb=1.0F;}
   drawBox(matrices,vb,box,cr,cg,cb);
   if((PlutanaSettings.espChestTracers&& (chest||ender||container))||ore||spawner||portal){
    double tx=(box.minX+box.maxX)*0.5D,ty=(box.minY+box.maxY)*0.5D,tz=(box.minZ+box.maxZ)*0.5D;
    espLine(matrices,vb,0.0D,0.0D,0.0D,tx,ty,tz,cr,cg,cb);
   }
  }
  buffers.finish(lines);
  RenderSystem.lineWidth(1.0F);RenderSystem.enableDepthTest();RenderSystem.disableBlend();RenderSystem.enableTexture();RenderSystem.enableLighting();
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
        "  updateNightLighting(mc);","Night Vision tick hook")
h=h.replace("  updateExtraCombat(mc);\n  long tick=", "  updateExtraCombat(mc);\n  updateRemoteView(mc);\n  long tick=", 1)
render_match=re.search(r"public\s+static\s+void\s+renderEntityEsp\s*\(",h)
if not render_match: raise SystemExit("Could not locate vanilla entity ESP method for player pass routing")
render_open,render_close=method_bounds(h,render_match)
render_body=h[render_open+1:render_close]
entity_loop="for(Entity e:mc.world.getAllEntities()){"
if render_body.count(entity_loop)!=1: raise SystemExit("Could not isolate entity ESP loop for player pass routing")
render_body=render_body.replace(entity_loop,entity_loop+"\n   if(e instanceof PlayerEntity)continue;",1)
# Mob snap lines must be drawn from the camera origin to each live mob.
# This loop is separate from the player pass above, so both categories render.
render_body=render_body.replace(
    entity_loop+"\n   if(e instanceof PlayerEntity)continue;",
    entity_loop+"\n   if(e instanceof PlayerEntity)continue;\n   if(PlutanaSettings.entityEsp&&PlutanaSettings.espMobs&&PlutanaSettings.espMobTracers&&e instanceof LivingEntity&&e.isAlive()&&e!=mc.player&&mc.player.getDistanceSq(e)<=(double)PlutanaSettings.espEntityRange*PlutanaSettings.espEntityRange){ net.minecraft.util.math.AxisAlignedBB mb=e.getBoundingBox(); espLine(matrices,vb,0.0D,0.0D,0.0D,(mb.minX+mb.maxX)*0.5D-view.x,(mb.minY+mb.maxY)*0.5D-view.y,(mb.minZ+mb.maxZ)*0.5D-view.z,0.72F,0.42F,0.96F); }\n   if(PlutanaSettings.entityEsp&&PlutanaSettings.espMobs&&PlutanaSettings.espMobGlow&&e instanceof LivingEntity&&e.isAlive()&&e!=mc.player&&mc.player.getDistanceSq(e)<=(double)PlutanaSettings.espEntityRange*PlutanaSettings.espEntityRange){net.minecraft.util.math.AxisAlignedBB mb=e.getBoundingBox().offset(-view.x,-view.y,-view.z);for(int layer=0;layer<PlutanaSettings.espGlowStrength;layer++){double ex=0.018D+layer*0.018D;float fade=1.0F-layer*0.12F;drawBox(matrices,vb,mb.grow(ex),0.72F*fade,0.42F*fade,0.96F*fade);}}",
    1)
if "for(Entity target:ESP_RENDER_CACHE)" in h:
    h=h.replace("for(Entity target:ESP_RENDER_CACHE)","for(Entity target:mc.world.getAllEntities())",1)

h=h[:render_open+1]+render_body+h[render_close:]

auto_tool_method = r"""
 private static void updateAutoTool(Minecraft mc){
  if(!PlutanaSettings.autoTool||mc==null||mc.player==null||mc.world==null||
   !mc.gameSettings.keyBindAttack.isKeyDown()||!(mc.objectMouseOver instanceof net.minecraft.util.math.BlockRayTraceResult))return;
  net.minecraft.util.math.BlockPos pos=((net.minecraft.util.math.BlockRayTraceResult)mc.objectMouseOver).getPos();
  net.minecraft.block.BlockState state=mc.world.getBlockState(pos);
  if(state.isAir())return;
  int bestSlot=mc.player.inventory.currentItem;
  float bestScore=-1.0F;
  for(int slot=0;slot<9;slot++){
   net.minecraft.item.ItemStack stack=mc.player.inventory.getStackInSlot(slot);
   if(stack==null||stack.isEmpty())continue;
   float score=stack.getDestroySpeed(state)+(stack.canHarvestBlock(state)?100.0F:0.0F);
   if(score>bestScore){bestScore=score;bestSlot=slot;}
  }
  if(bestSlot!=mc.player.inventory.currentItem)mc.player.inventory.currentItem=bestSlot;
 }
"""
if "private static void updateAutoTool(Minecraft mc)" not in h:
    marker=" public static void render(MatrixStack s){"
    if h.count(marker)!=1: raise SystemExit("AutoTool could not locate HUD render method in generated hooks")
    h=h.replace(marker,auto_tool_method+"\n"+marker,1)
h=h.replace("  updateNightLighting(mc);","  updateNightLighting(mc);\n  updateAutoTool(mc);",1)

hooks_path.write_text(h,encoding="utf-8")

# Keep the real player stationary while Freecam reads the same physical key states.
input_path=next(root.rglob("MovementInputFromOptions.java"))
input_src=add_import(input_path.read_text(encoding="utf-8"),"com.plutana.client.PlutanaSettings")
# MCP-Reborn's decompiler can rename the input update method. Identify it
# by the movement fields it actually writes, rather than assuming a mapping.
method_candidates=[]
for candidate in re.finditer(r"(?:(?:public|protected|private)\s+)?(?:final\s+)?void\s+[A-Za-z_$][\w$]*\s*\([^)]*\)",input_src,re.S):
    op,cl=method_bounds(input_src,candidate)
    body=input_src[op+1:cl]
    modern=("forwardImpulse" in body and "leftImpulse" in body)
    legacy=("moveForward" in body and "moveStrafe" in body)
    if modern or legacy:
        method_candidates.append((candidate,op,cl,modern,legacy,body))
if len(method_candidates)!=1:
    signatures=[x[0].group(0).replace("\n"," ") for x in method_candidates]
    raise SystemExit("Could not uniquely identify MovementInputFromOptions movement update method; candidates="+repr(signatures))
candidate,op,cl,modern,legacy,body=method_candidates[0]
if "PlutanaSettings.renderFreecam" not in body:
    if modern:
        neutralize="this.forwardImpulse=0.0F; this.leftImpulse=0.0F;"
    else:
        neutralize="this.moveForward=0.0F; this.moveStrafe=0.0F;"
    if "jumping" in input_src:
        neutralize+=" this.jumping=false;"
    elif "jump" in input_src:
        neutralize+=" this.jump=false;"
    if "shiftKeyDown" in input_src:
        neutralize+=" this.shiftKeyDown=false;"
    elif re.search(r"\bsneaking\b", input_src):
        neutralize+=" this.sneaking=false;"
    elif re.search(r"\bsneak\b", input_src):
        neutralize+=" this.sneak=false;"
    input_src=input_src[:cl]+"\n        if (PlutanaSettings.renderFreecam) { "+neutralize+" }\n    "+input_src[cl:]
    input_path.write_text(input_src,encoding="utf-8")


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
  for(Entity e:mc.world.getAllEntities()){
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

# Night Vision is handled by the persistent potion-effect owner above.
world_renderer=next(root.rglob("WorldRenderer.java"))
wr=world_renderer.read_text(encoding="utf-8")
wr=add_import(wr,"com.plutana.client.PlutanaHooks")
# Invoke the custom ESP renderer during the world pass. Match by the
# stable MatrixStack + ActiveRenderInfo parameter pair; MCP renames methods.
world_candidates=[]
for wm in re.finditer(r"(?:(?:public|protected|private)\s+)?void\s+[A-Za-z_$][\w$]*\s*\(([^)]*)\)",wr,re.S):
    params=wm.group(1)
    if "MatrixStack" not in params or "ActiveRenderInfo" not in params:
        continue
    names=[]
    for part in params.split(","):
        bits=part.strip().split()
        if len(bits)>=2:
            names.append((bits[-2],bits[-1]))
    matrix_name=next((name for typ,name in names if typ.endswith("MatrixStack")),None)
    camera_name=next((name for typ,name in names if typ.endswith("ActiveRenderInfo")),None)
    if matrix_name and camera_name:
        world_candidates.append((wm,matrix_name,camera_name))
if not world_candidates:
    signatures = re.findall(r"[^\n]*\bvoid\s+[A-Za-z_$][\w$]*\s*\([^)]*\)", wr)
    relevant = [sig for sig in signatures if "MatrixStack" in sig or "ActiveRenderInfo" in sig]
    raise SystemExit("Could not identify MCP 1.16.5 WorldRenderer render pass; relevant signatures: " + " | ".join(relevant[:30]))
# Select the main render pass (not helper methods) by the richest signature.
world_candidates.sort(key=lambda item: len(item[0].group(1)),reverse=True)
wm,matrix_name,camera_name=world_candidates[0]
op,cl=method_bounds(wr,wm)
if "PlutanaHooks.renderEntityEsp(" not in wr[op:cl]:
    wr=wr[:cl]+"\n        PlutanaHooks.renderEntityEsp("+matrix_name+", "+camera_name+");\n    "+wr[cl:]
world_renderer.write_text(wr,encoding="utf-8")
print("Installed native Player/Mob, Chest, Sign and Item ESP plus No Fog, Night Vision and No GUI Background.")
