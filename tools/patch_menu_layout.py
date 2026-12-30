#!/usr/bin/env python3
"""Rebuild the Plutana settings list as clear, nested accordion groups."""
from pathlib import Path
import re, sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
files = list(root.rglob("PlutanaScreen.java"))
if len(files) != 1:
    raise SystemExit("Expected exactly one generated PlutanaScreen.java")
p = files[0]
s = p.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global s
    count = s.count(old)
    if count != 1:
        raise SystemExit("Expected one " + label + " block, found " + str(count))
    s = s.replace(old, new, 1)

replace_once(
' private static class Row {String n,d;int y;boolean toggle,on;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r){this.n=n;this.d=d;toggle=t;on=o;run=r;}}',
''' private static class Row {String n,d,id,parent;int y,depth;boolean toggle,on;Runnable run;Row(String n,String d,boolean t,boolean o,Runnable r,String id,String parent){this.n=n;this.d=d;toggle=t;on=o;run=r;this.id=id;this.parent=parent;}}
 private final Set<String> expanded=new HashSet<String>();\n private final List<Row> visibleCache=new ArrayList<Row>(); private boolean visibleDirty=true;
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,null,null));}
 private void group(String id,String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,id,null));}
 private void child(String parent,String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,null,parent));}
 private void actionChild(String parent,String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r,null,parent));}
 private boolean hasChildren(String id){if(id==null)return false;for(Row r:rows)if(id.equals(r.parent))return true;return false;}
 private List<Row> visibleRows(){if(!visibleDirty)return visibleCache;visibleCache.clear();for(Row r:rows){if(r.parent==null)visibleCache.add(r);else if(expanded.contains(r.parent))visibleCache.add(r);}visibleDirty=false;return visibleCache;}''',
"row model"
)

# The original helper methods still exist after source generation; adapt them to the expanded Row constructor.
s = s.replace(' private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r));}', '')
s = s.replace(' private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r));}', ' private void a(String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r,null,null));}')
# Replace the feature list only; actions continue to write the same existing settings.
a = s.index(" private void build(){")
b = s.index(" private void save(){", a)
build = ''' private void build(){
  rows.clear();visibleDirty=true;
  if(tab==0){
   t("Plutana watermark","Show the Plutana logo in-game",PlutanaSettings.watermark,()->PlutanaSettings.watermark=!PlutanaSettings.watermark);
   t("FPS counter","Display live frames per second",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);
   t("Memory usage","Display Java memory usage",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);
   t("Coordinates","Show your current XYZ position",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);
   t("Keystrokes","Show movement and action keys",PlutanaSettings.keystrokes,()->PlutanaSettings.keystrokes=!PlutanaSettings.keystrokes);
   t("CPS counter","Show left and right clicks per second",PlutanaSettings.cpsCounter,()->PlutanaSettings.cpsCounter=!PlutanaSettings.cpsCounter);
   t("Session timer","Show time in the current session",PlutanaSettings.sessionTimer,()->PlutanaSettings.sessionTimer=!PlutanaSettings.sessionTimer);
   t("Armor durability","Show equipped armor durability",PlutanaSettings.armorDisplay,()->PlutanaSettings.armorDisplay=!PlutanaSettings.armorDisplay);
   t("Target information","Show the entity under your crosshair",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Compass","Show your current facing direction",PlutanaSettings.compassHud,()->PlutanaSettings.compassHud=!PlutanaSettings.compassHud);
   t("Target block card","Show the block you are looking at",PlutanaSettings.targetBlockInfo,()->PlutanaSettings.targetBlockInfo=!PlutanaSettings.targetBlockInfo);
   t("Center dot","Draw a small custom crosshair dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);
   t("Night lighting","Keep dark areas bright with night vision",PlutanaSettings.nightLighting,()->PlutanaSettings.nightLighting=!PlutanaSettings.nightLighting);
   t("HUD backgrounds","Add dark backing panels to HUD cards",PlutanaSettings.hudBackground,()->PlutanaSettings.hudBackground=!PlutanaSettings.hudBackground);
   t("Low-update HUD","Refresh optional overlay data less often",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
   a("Reorganize HUD","Hide this menu and drag HUD elements into place",()->minecraft.displayGuiScreen(new PlutanaReorganizeScreen(this)));
   a("Choose accent color","Open the interface accent color wheel",()->{pickerOutline=false;pickerWaypoint=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){
   group("waypointHud","Waypoint HUD","Show waypoint names and distance",PlutanaSettings.waypointHud,()->PlutanaSettings.waypointHud=!PlutanaSettings.waypointHud);
   child("waypointHud","Beacon beams","Show particle columns at visible waypoints",PlutanaSettings.waypointBeacons,()->PlutanaSettings.waypointBeacons=!PlutanaSettings.waypointBeacons);
   actionChild("waypointHud","Add waypoint here","Create a marker at your current position",()->{if(minecraft.player!=null&&PlutanaSettings.waypoints.size()<32){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.addWaypoint("Waypoint "+(PlutanaSettings.waypoints.size()+1),p.getX(),p.getY(),p.getZ());}});
   actionChild("waypointHud",PlutanaSettings.selected()==null?"No waypoint selected":"Selected: "+PlutanaSettings.selected().name,"Cycle through saved waypoint markers",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.selectedWaypoint=(PlutanaSettings.selectedWaypoint+1)%PlutanaSettings.waypoints.size();PlutanaSettings.syncLegacy();}});
   actionChild("waypointHud","Waypoint color","Customize the selected marker color",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null){pickerOutline=false;pickerHeart=false;pickerWaypoint=true;pendingAccent=wp.color&0xFFFFFF;pickerOpen=true;}});
   actionChild("waypointHud","Delete selected waypoint","Remove only the selected marker",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.waypoints.remove(Math.floorMod(PlutanaSettings.selectedWaypoint,PlutanaSettings.waypoints.size()));PlutanaSettings.selectedWaypoint=Math.max(0,PlutanaSettings.selectedWaypoint-1);PlutanaSettings.syncLegacy();}});
   group("blockOutline","Block outline","Highlight the block under your crosshair",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   child("blockOutline","Filled highlight","Fill the selected block shape",PlutanaSettings.outlineFillEnabled,()->PlutanaSettings.outlineFillEnabled=!PlutanaSettings.outlineFillEnabled);
   actionChild("blockOutline","Fill transparency: "+(100-PlutanaSettings.outlineFillAlpha)+"%","Cycle the fill opacity",()->{int[] v={15,25,35,45,55,65,75,85,90};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.outlineFillAlpha)i++;PlutanaSettings.outlineFillAlpha=v[(i+1)%v.length];});
   actionChild("blockOutline","Line opacity: "+PlutanaSettings.outlineLineAlpha+"%","Cycle the outline opacity",()->{int[] v={25,40,55,70,85,100};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.outlineLineAlpha)i++;PlutanaSettings.outlineLineAlpha=v[(i+1)%v.length];});
   actionChild("blockOutline","Outline animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Choose the outline animation style",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
   actionChild("blockOutline","Outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
   group("xray","Ore X-ray","Reveal selected ores through terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   child("xray","Include glass","Also reveal glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});

   group("antiXray","Anti-Xray","Use world seed discovery and full-height ore highlighting",PlutanaSettings.antiXrayEnabled,()->{PlutanaSettings.antiXrayEnabled=!PlutanaSettings.antiXrayEnabled;PlutanaSeedManager.update(minecraft);if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   actionChild("antiXray","Seed status: "+PlutanaSeedManager.statusText(),"Singleplayer seeds are read locally; multiplayer requires a /seed response",()->PlutanaSeedManager.update(minecraft));
   actionChild("antiXray","Predicted ore blocks: "+PlutanaSeedOrePredictor.predictedCount(),"Number of seed-simulated ore positions currently cached in loaded chunks",()->PlutanaSeedManager.update(minecraft));
   actionChild("antiXray","Request seed again","Send /seed to the multiplayer server; permissions may be required",()->PlutanaSeedManager.requestServerSeed(minecraft));
   actionChild("antiXray","Clear seed","Clear the stored seed for this session",()->PlutanaSeedManager.clear());
  } else if(tab==2){
   t("Entity ESP","Master switch for entity highlighting",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
   a("ESP style: "+new String[]{"Glow","3D boxes","Skeleton"}[PlutanaSettings.espMode],"Cycle entity highlight styles",()->{PlutanaSettings.espMode=(PlutanaSettings.espMode+1)%3;});
   group("playerEsp","Player ESP","Highlight player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   child("playerEsp","Player tracers","Draw lines to players",PlutanaSettings.espPlayerTracers,()->PlutanaSettings.espPlayerTracers=!PlutanaSettings.espPlayerTracers);
   child("playerEsp","Player name tags","Show enhanced player name labels",PlutanaSettings.renderNameTags,()->PlutanaSettings.renderNameTags=!PlutanaSettings.renderNameTags);
   child("playerEsp","Player health tags","Show player health above entities",PlutanaSettings.renderHealthTags,()->PlutanaSettings.renderHealthTags=!PlutanaSettings.renderHealthTags);
   child("playerEsp","Player finder","Mark detected players",PlutanaSettings.renderPlayerFinder,()->PlutanaSettings.renderPlayerFinder=!PlutanaSettings.renderPlayerFinder);
   child("playerEsp","Name protect","Hide or replace your displayed username",PlutanaSettings.renderNameProtect,()->PlutanaSettings.renderNameProtect=!PlutanaSettings.renderNameProtect);
   group("mobEsp","Mob ESP","Highlight hostile and passive mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   child("mobEsp","Mob tracers","Draw lines to mobs",PlutanaSettings.espMobTracers,()->PlutanaSettings.espMobTracers=!PlutanaSettings.espMobTracers);
   child("mobEsp","Prophunt ESP","Highlight identifiable disguised entities",PlutanaSettings.renderProphuntEsp,()->PlutanaSettings.renderProphuntEsp=!PlutanaSettings.renderProphuntEsp);
   child("mobEsp","TrueSight","Include invisible entities in visuals",PlutanaSettings.renderTrueSight,()->PlutanaSettings.renderTrueSight=!PlutanaSettings.renderTrueSight);
   group("itemEsp","Dropped item ESP","Highlight dropped item entities",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   child("itemEsp","Item tracers","Draw lines to dropped items",PlutanaSettings.espItemTracers,()->PlutanaSettings.espItemTracers=!PlutanaSettings.espItemTracers);
   group("chestEsp","Chest ESP","Highlight storage blocks",PlutanaSettings.espChests,()->PlutanaSettings.espChests=!PlutanaSettings.espChests);
   child("chestEsp","Holiday chests","Detect custom-named seasonal and event chests",PlutanaSettings.espHolidayChests,()->PlutanaSettings.espHolidayChests=!PlutanaSettings.espHolidayChests);
   child("chestEsp","Trapped chests","Include trapped chests",PlutanaSettings.espTrappedChests,()->PlutanaSettings.espTrappedChests=!PlutanaSettings.espTrappedChests);
   child("chestEsp","Ender chests","Include ender chests",PlutanaSettings.espEnderChests,()->PlutanaSettings.espEnderChests=!PlutanaSettings.espEnderChests);
   child("chestEsp","Other containers","Include barrels and shulker boxes",PlutanaSettings.espOtherContainers,()->PlutanaSettings.espOtherContainers=!PlutanaSettings.espOtherContainers);
   child("chestEsp","Chest tracers","Draw lines to detected storage",PlutanaSettings.espChestTracers,()->PlutanaSettings.espChestTracers=!PlutanaSettings.espChestTracers);
   group("blockEsp","Block ESP","Highlight ores and utility blocks",PlutanaSettings.espOres||PlutanaSettings.espSpawners||PlutanaSettings.espPortals||PlutanaSettings.espSigns,()->{boolean on=!(PlutanaSettings.espOres||PlutanaSettings.espSpawners||PlutanaSettings.espPortals||PlutanaSettings.espSigns);PlutanaSettings.espOres=on;PlutanaSettings.espSpawners=on;PlutanaSettings.espPortals=on;PlutanaSettings.espSigns=on;});
   child("blockEsp","Ore ESP","Outline ores and ancient debris",PlutanaSettings.espOres,()->PlutanaSettings.espOres=!PlutanaSettings.espOres);
   child("blockEsp","Spawner ESP","Outline monster spawners",PlutanaSettings.espSpawners,()->PlutanaSettings.espSpawners=!PlutanaSettings.espSpawners);
   child("blockEsp","Portal ESP","Outline portal blocks",PlutanaSettings.espPortals,()->PlutanaSettings.espPortals=!PlutanaSettings.espPortals);
   child("blockEsp","Signs","Outline standing and wall signs",PlutanaSettings.espSigns,()->PlutanaSettings.espSigns=!PlutanaSettings.espSigns);
   actionChild("blockEsp","Block ESP range: "+PlutanaSettings.espBlockRange+" blocks","Cycle the block scan radius",()->{int[] v={8,12,16,24,32};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.espBlockRange)i++;PlutanaSettings.espBlockRange=v[(i+1)%v.length];});
   t("Entity tracers","Draw lines to ESP entities",PlutanaSettings.espEntityTracers,()->PlutanaSettings.espEntityTracers=!PlutanaSettings.espEntityTracers);
   t("Only current target","Limit living-entity ESP to your crosshair target",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   t("AntiBlind","Hide blindness and darkness effects",PlutanaSettings.renderAntiBlind,()->PlutanaSettings.renderAntiBlind=!PlutanaSettings.renderAntiBlind);
   t("BaseFinder","Find player-built structures and unusual block clusters",PlutanaSettings.renderBaseFinder,()->PlutanaSettings.renderBaseFinder=!PlutanaSettings.renderBaseFinder);
   t("CameraNoClip","Allow the third-person camera to pass through blocks",PlutanaSettings.renderCameraNoClip,()->PlutanaSettings.renderCameraNoClip=!PlutanaSettings.renderCameraNoClip);
   t("Freecam","Detach camera movement from the player",PlutanaSettings.renderFreecam,()->PlutanaSettings.renderFreecam=!PlutanaSettings.renderFreecam);
   t("No Fog","Disable world and distance fog",PlutanaSettings.noFog,()->PlutanaSettings.noFog=!PlutanaSettings.noFog);
   t("No Light","Use full-bright lighting",PlutanaSettings.noLight,()->PlutanaSettings.noLight=!PlutanaSettings.noLight);
   t("No GUI Background","Remove the dark background behind menus",PlutanaSettings.noGuiBackground,()->PlutanaSettings.noGuiBackground=!PlutanaSettings.noGuiBackground);
   t("Cave Viewer","Enable cave visibility",PlutanaSettings.caveViewer,()->PlutanaSettings.caveViewer=!PlutanaSettings.caveViewer);
   t("NoHurtcam","Disable camera shake when taking damage",PlutanaSettings.renderNoHurtcam,()->PlutanaSettings.renderNoHurtcam=!PlutanaSettings.renderNoHurtcam);
   t("NoOverlay","Hide fire, water, pumpkin and portal overlays",PlutanaSettings.renderNoOverlay,()->PlutanaSettings.renderNoOverlay=!PlutanaSettings.renderNoOverlay);
   t("NoWeather","Hide rain and snow rendering",PlutanaSettings.renderNoWeather,()->PlutanaSettings.renderNoWeather=!PlutanaSettings.renderNoWeather);
   t("Radar","Show nearby entities on a compact radar",PlutanaSettings.renderRadar,()->PlutanaSettings.renderRadar=!PlutanaSettings.renderRadar);
   t("RemoteView","View the perspective of a selected remote entity",PlutanaSettings.renderRemoteView,()->PlutanaSettings.renderRemoteView=!PlutanaSettings.renderRemoteView);
   t("Search","Find selected blocks within loaded chunks",PlutanaSettings.renderSearch,()->PlutanaSettings.renderSearch=!PlutanaSettings.renderSearch);
   t("Trajectories","Draw projectile flight paths",PlutanaSettings.renderTrajectories,()->PlutanaSettings.renderTrajectories=!PlutanaSettings.renderTrajectories);
   t("Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
  } else if(tab==3){
   t("Mouse lock","Hold the activation input to guide your view toward a nearby target",PlutanaSettings.combatLock,()->PlutanaSettings.combatLock=!PlutanaSettings.combatLock);
   t("Target players","Allow player entities",PlutanaSettings.combatPlayers,()->PlutanaSettings.combatPlayers=!PlutanaSettings.combatPlayers);
   t("Target mobs","Allow hostile and passive mobs",PlutanaSettings.combatMobs,()->PlutanaSettings.combatMobs=!PlutanaSettings.combatMobs);
   t("Anti-knockback","Reduce horizontal knockback while taking damage",PlutanaSettings.combatAntiKnockback,()->PlutanaSettings.combatAntiKnockback=!PlutanaSettings.combatAntiKnockback);
   t("TriggerBot","Attack the living entity under your crosshair when cooldown is ready",PlutanaSettings.combatTriggerBot,()->PlutanaSettings.combatTriggerBot=!PlutanaSettings.combatTriggerBot);
   a("Activation: "+new String[]{"R","Left ALT","Right mouse"}[PlutanaSettings.combatActivation],"Choose the hold-to-activate control",()->PlutanaSettings.combatActivation=(PlutanaSettings.combatActivation+1)%3);
   a("Range: "+PlutanaSettings.combatRange+" blocks","Cycle target distance",()->{int[] v={3,4,5,6,7,8};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatRange)i++;PlutanaSettings.combatRange=v[(i+1)%v.length];});
   a("Smoothing: "+PlutanaSettings.combatSmooth,"Higher values make mouse movement gentler",()->{int[] v={15,25,35,50,65,75};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatSmooth)i++;PlutanaSettings.combatSmooth=v[(i+1)%v.length];});
   a("FOV: "+PlutanaSettings.combatFov+" degrees","Cycle the allowed angle from your crosshair",()->{int[] v={15,30,45,60,70};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.combatFov)i++;PlutanaSettings.combatFov=v[(i+1)%v.length];});
  }
  int visible=visibleRows().size();
  max=Math.max(0,visible*32-(bottom-top-12));scroll=Math.max(0,Math.min(scroll,max));
 }
'''
s = s[:a] + build + s[b:]

# The original screen advertised seven tabs but only implemented five. Keep only the five real categories.
s = s.replace('String[] names=w<430?new String[]{"HUD","MARKS","BLOCK","ESP","FIGHT","RENDER","MORE"}:new String[]{"HUD","WAYPOINTS","BLOCKS","ESP","COMBAT","RENDER","PERFORMANCE"};', 'String[] names=w<560?new String[]{"HUD","WORLD","ESP","COMBAT"}:new String[]{"HUD","WORLD","ESP","COMBAT"};')
s = s.replace('int navW=(w-32)/7;', 'int navW=(w-32)/4;')
s = s.replace('for(int i=0;i<7;i++){int nx=x+16+i*navW', 'for(int i=0;i<4;i++){int nx=x+16+i*navW')
s = s.replace("Math.min(6,PlutanaSettings.lastMenuTab)", "Math.min(3,PlutanaSettings.lastMenuTab)")
s = s.replace("Math.min(6, PlutanaSettings.lastMenuTab)", "Math.min(3, PlutanaSettings.lastMenuTab)")
settings = list(root.rglob("PlutanaSettings.java"))
if len(settings) != 1:
    raise SystemExit("Expected exactly one generated PlutanaSettings.java")
cfg = settings[0]
cs = cfg.read_text(encoding="utf-8")
cs = cs.replace("Math.min(6, lastMenuTab)", "Math.min(3, lastMenuTab)")
cs = cs.replace("Math.min(6,lastMenuTab)", "Math.min(3,lastMenuTab)")
cs = cs.replace('Math.min(4, Integer.parseInt(p.getProperty("menu.lastTab", "0")))', 'Math.min(3, Integer.parseInt(p.getProperty("menu.lastTab", "0")))')
cfg.write_text(cs, encoding="utf-8")

# Render only expanded rows. Children are directly under their parent with a connector and extra indentation.
old = '''  int ry=top+3-scroll; hoverName="";hoverDescription="";
  for(Row r:rows){r.y=ry;if(ry+28>=top&&ry<=bottom){boolean hot=mx>=left+5&&mx<=left+leftW-8&&my>=ry&&my<=ry+28;AbstractGui.fill(m,left+5,ry,left+leftW-8,ry+28,hot?0xA04D718E:0x583B5872);AbstractGui.fill(m,left+5,ry,left+leftW-8,ry+1,hot?0x70FFFFFF:0x25FFFFFF);int textWidth=leftW-70;label(m,fit(r.n,textWidth),left+12,ry+4,WHITE);label(m,fit(r.d,textWidth),left+12,ry+16,MUTED);if(r.toggle){int sx=left+leftW-55;AbstractGui.fill(m,sx,ry+5,sx+40,ry+23,r.on?0xFF54BFD0:0x805C7186);AbstractGui.fill(m,r.on?sx+23:sx+3,ry+7,r.on?sx+37:sx+17,ry+21,0xFFF7FBFF);}if(mx>=left+11&&mx<left+leftW-(r.toggle?57:8)&&my>=ry&&my<=ry+28){hoverName=r.n;hoverDescription=r.d;hoverX=(int)mx;hoverY=(int)my;}}ry+=32;}'''
new = '''  int ry=top+3-scroll; hoverName="";hoverDescription="";
  for(Row r:visibleRows()){r.y=ry;r.depth=r.parent==null?0:1;if(ry+28>=top&&ry<=bottom){int indent=r.depth*16;int rowLeft=left+5+indent,rowRight=left+leftW-8;boolean hot=mx>=rowLeft&&mx<=rowRight&&my>=ry&&my<=ry+28;int fill=r.depth==0?(hot?0xA04D718E:0x583B5872):(hot?0xC01B1B1B:0xE0101010);AbstractGui.fill(m,rowLeft,ry,rowRight,ry+28,fill);AbstractGui.fill(m,rowLeft,ry,rowRight,ry+1,hot?0x70FFFFFF:0x25FFFFFF);if(r.depth>0){AbstractGui.fill(m,rowLeft-7,ry+2,rowLeft-5,ry+27,accent());}int textWidth=leftW-76-indent;label(m,fit(r.n,textWidth),rowLeft+7,ry+4,WHITE);label(m,fit(r.d,textWidth),rowLeft+7,ry+16,MUTED);if(r.toggle){int sx=rowRight-46;AbstractGui.fill(m,sx,ry+5,sx+38,ry+23,r.on?0xFF6C4A91:0xFF353535);AbstractGui.fill(m,r.on?sx+21:sx+2,ry+7,r.on?sx+35:sx+16,ry+21,0xFFF5F5F5);}if(r.id!=null&&hasChildren(r.id)){String arrow=expanded.contains(r.id)?"v":">";label(m,arrow,rowRight-62,ry+9,accent());}if(mx>=rowLeft+2&&mx<rowRight-48&&my>=ry&&my<=ry+28){hoverName=r.n;hoverDescription=r.d;hoverX=(int)mx;hoverY=(int)my;}}ry+=32;}'''
replace_once(old,new,"menu row renderer")

# Update click behavior: parent label expands/collapses; switch changes the feature; child rows run their own setting.
old_click = '''  if(mx>=left&&mx<=left+leftW&&my>=top&&my<=bottom)for(Row r:rows)if(my>=r.y&&my<=r.y+28&&mx<=left+leftW-9){r.run.run();save();return true;}'''
new_click = '''  if(mx>=left&&mx<=left+leftW&&my>=top&&my<=bottom)for(Row r:visibleRows())if(my>=r.y&&my<=r.y+28){int indent=r.parent==null?0:16;int rowLeft=left+5+indent,rowRight=left+leftW-8;if(mx<rowLeft||mx>rowRight)continue;if(r.parent==null&&r.id!=null&&hasChildren(r.id)&&mx<rowRight-50){if(expanded.contains(r.id))expanded.remove(r.id);else expanded.add(r.id);build();return true;}if(r.run!=null){r.run.run();save();build();return true;}}'''
replace_once(old_click,new_click,"menu click handler")

# Refresh max after actions and on screen init; the new groups are collapsed by default.
p.write_text(s, encoding="utf-8")
print("Installed nested menu groups: Entity ESP, X-ray, Block Outline, and Waypoint HUD. Child rows render immediately below their parent with indentation and connectors.")
