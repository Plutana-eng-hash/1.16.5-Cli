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
 private final Set<String> expanded=new HashSet<String>();
 private void t(String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,null,null));}
 private void group(String id,String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,id,null));}
 private void child(String parent,String n,String d,boolean v,Runnable r){rows.add(new Row(n,d,true,v,r,null,parent));}
 private void actionChild(String parent,String n,String d,Runnable r){rows.add(new Row(n,d,false,false,r,null,parent));}
 private boolean hasChildren(String id){if(id==null)return false;for(Row r:rows)if(id.equals(r.parent))return true;return false;}
 private List<Row> visibleRows(){List<Row> out=new ArrayList<Row>();for(Row r:rows){if(r.parent==null)out.add(r);else if(expanded.contains(r.parent))out.add(r);}return out;}''',
"row model"
)

# Replace the feature list only; actions continue to write the same existing settings.
a = s.index(" private void build(){")
b = s.index(" private void save(){", a)
build = ''' private void build(){
  rows.clear();
  if(tab==0){
   t("Plutana watermark","Show the Plutana logo in-game",PlutanaSettings.watermark,()->PlutanaSettings.watermark=!PlutanaSettings.watermark);
   t("FPS readout","Display live frames per second",PlutanaSettings.showFps,()->PlutanaSettings.showFps=!PlutanaSettings.showFps);
   t("Memory readout","Display Java memory usage",PlutanaSettings.showMemory,()->PlutanaSettings.showMemory=!PlutanaSettings.showMemory);
   t("Coordinates","Show your current XYZ position",PlutanaSettings.showCoordinates,()->PlutanaSettings.showCoordinates=!PlutanaSettings.showCoordinates);
   t("Keystrokes","Show WASD, jump and sprint keys",PlutanaSettings.keystrokes,()->PlutanaSettings.keystrokes=!PlutanaSettings.keystrokes);
   t("CPS counter","Show left and right clicks per second",PlutanaSettings.cpsCounter,()->PlutanaSettings.cpsCounter=!PlutanaSettings.cpsCounter);
   t("Session timer","Show time in the current session",PlutanaSettings.sessionTimer,()->PlutanaSettings.sessionTimer=!PlutanaSettings.sessionTimer);
   t("Armor durability","Show equipped armor durability",PlutanaSettings.armorDisplay,()->PlutanaSettings.armorDisplay=!PlutanaSettings.armorDisplay);
   t("Target information","Show the entity under your crosshair",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
   t("Compass","Show your current facing direction",PlutanaSettings.compassHud,()->PlutanaSettings.compassHud=!PlutanaSettings.compassHud);
   t("Target block card","Show the block you are looking at",PlutanaSettings.targetBlockInfo,()->PlutanaSettings.targetBlockInfo=!PlutanaSettings.targetBlockInfo);
   t("Center dot","Draw a small custom crosshair dot",PlutanaSettings.crosshairDot,()->PlutanaSettings.crosshairDot=!PlutanaSettings.crosshairDot);
   t("Night lighting","Keep dark areas bright with night vision until disabled",PlutanaSettings.nightLighting,()->PlutanaSettings.nightLighting=!PlutanaSettings.nightLighting);
   a("Re organize screen","Hide this menu and drag your HUD elements into place",()->minecraft.displayGuiScreen(new PlutanaReorganizeScreen(this)));
   t("HUD backgrounds","Add dark backing panels to HUD cards",PlutanaSettings.hudBackground,()->PlutanaSettings.hudBackground=!PlutanaSettings.hudBackground);
   a("Choose accent color","Open the interface accent color wheel",()->{pickerOutline=false;pickerWaypoint=false;pendingAccent=PlutanaSettings.customAccentColor!=0?PlutanaSettings.customAccentColor:(accent()&0xFFFFFF);pickerOpen=true;});
  } else if(tab==1){
   group("waypointHud","Waypoint HUD","Show waypoint names and distance",PlutanaSettings.waypointHud,()->PlutanaSettings.waypointHud=!PlutanaSettings.waypointHud);
   child("waypointHud","Beacon beams","Show particle columns at visible waypoints",PlutanaSettings.waypointBeacons,()->PlutanaSettings.waypointBeacons=!PlutanaSettings.waypointBeacons);
   a("Add waypoint here","Create a named marker at your current position",()->{if(minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.addWaypoint("Waypoint "+(PlutanaSettings.waypoints.size()+1),p.getX(),p.getY(),p.getZ());}});
   a(PlutanaSettings.selected()==null?"No waypoint selected":"Selected: "+PlutanaSettings.selected().name,"Click to cycle through saved waypoint markers",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.selectedWaypoint=(PlutanaSettings.selectedWaypoint+1)%PlutanaSettings.waypoints.size();PlutanaSettings.syncLegacy();}});
   a("Waypoint color","Customize the selected marker color",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null){pickerOutline=false;pickerHeart=false;pickerWaypoint=true;pendingAccent=wp.color&0xFFFFFF;pickerOpen=true;}});
   a("Delete selected waypoint","Remove only the selected marker",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.waypoints.remove(Math.floorMod(PlutanaSettings.selectedWaypoint,PlutanaSettings.waypoints.size()));PlutanaSettings.selectedWaypoint=Math.max(0,PlutanaSettings.selectedWaypoint-1);PlutanaSettings.syncLegacy();}});
  } else if(tab==2){
   group("blockOutline","Block outline","Highlight the block under your crosshair",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   actionChild("blockOutline","Outline animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Choose the outline animation style",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
   actionChild("blockOutline","Outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});
   group("xray","Ore X-ray","Reveal selected ores through terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   child("xray","Include glass","Also reveal glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
  } else if(tab==3){
   group("entityEsp","Entity ESP","Highlight selected entities in the world",PlutanaSettings.entityEsp,()->PlutanaSettings.entityEsp=!PlutanaSettings.entityEsp);
   actionChild("entityEsp","ESP style: "+new String[]{"Glow","3D boxes","Skeleton"}[PlutanaSettings.espMode],"Choose the entity highlight style",()->{PlutanaSettings.espMode=(PlutanaSettings.espMode+1)%3;});
   child("entityEsp","Players","Include player entities",PlutanaSettings.espPlayers,()->PlutanaSettings.espPlayers=!PlutanaSettings.espPlayers);
   child("entityEsp","Mobs","Include living mobs",PlutanaSettings.espMobs,()->PlutanaSettings.espMobs=!PlutanaSettings.espMobs);
   child("entityEsp","Dropped items","Highlight dropped item stacks",PlutanaSettings.espItems,()->PlutanaSettings.espItems=!PlutanaSettings.espItems);
   child("entityEsp","Only current target","Limit ESP to the entity under your crosshair",PlutanaSettings.espOnlyTarget,()->PlutanaSettings.espOnlyTarget=!PlutanaSettings.espOnlyTarget);
   child("entityEsp","Target information","Show target name, health and distance",PlutanaSettings.targetInfo,()->PlutanaSettings.targetInfo=!PlutanaSettings.targetInfo);
  } else if(tab==4){
   t("Low-update HUD","Refresh overlay data every five ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
   a("Lightweight preset","Reduce background scans, particles and optional overlays",()->{PlutanaSettings.lowUpdateRate=true;PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.cpsCounter=false;PlutanaSettings.sessionTimer=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.targetInfo=false;PlutanaSettings.showMemory=false;PlutanaSettings.showFps=false;PlutanaSettings.showCoordinates=false;PlutanaSettings.compassHud=false;PlutanaSettings.targetBlockInfo=false;PlutanaSettings.waypointHud=false;PlutanaSettings.waypointBeacons=false;PlutanaSettings.entityEsp=false;PlutanaSettings.save();});
   a("Restore HUD preset","Restore the custom overlay set",()->{PlutanaSettings.lowUpdateRate=false;PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
  } else if(tab==5){
   t("Rainbow outline","Animate block outline colors",PlutanaSettings.rainbowOutline,()->PlutanaSettings.rainbowOutline=!PlutanaSettings.rainbowOutline);
   t("Rainbow waypoint","Animate waypoint colors",PlutanaSettings.rainbowWaypoint,()->PlutanaSettings.rainbowWaypoint=!PlutanaSettings.rainbowWaypoint);
   t("Rainbow accent","Animate interface accent colors",PlutanaSettings.rainbowAccent,()->PlutanaSettings.rainbowAccent=!PlutanaSettings.rainbowAccent);
   t("Rainbow heart","Animate heart color",PlutanaSettings.rainbowHeart,()->PlutanaSettings.rainbowHeart=!PlutanaSettings.rainbowHeart);
  } else if(tab==6){
   t("Low-update HUD","Reduce overlay refresh work",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);
   a("Lightweight preset","Turn off optional overlays and reduce background work",()->{PlutanaSettings.lowUpdateRate=true;PlutanaSettings.watermark=false;PlutanaSettings.keystrokes=false;PlutanaSettings.cpsCounter=false;PlutanaSettings.sessionTimer=false;PlutanaSettings.armorDisplay=false;PlutanaSettings.targetInfo=false;PlutanaSettings.showMemory=false;PlutanaSettings.showFps=false;PlutanaSettings.showCoordinates=false;PlutanaSettings.compassHud=false;PlutanaSettings.targetBlockInfo=false;PlutanaSettings.waypointHud=false;PlutanaSettings.waypointBeacons=false;PlutanaSettings.entityEsp=false;PlutanaSettings.save();});
   a("Restore HUD preset","Restore the custom overlay set",()->{PlutanaSettings.lowUpdateRate=false;PlutanaSettings.watermark=true;PlutanaSettings.keystrokes=true;PlutanaSettings.cpsCounter=true;PlutanaSettings.sessionTimer=true;PlutanaSettings.armorDisplay=true;PlutanaSettings.targetInfo=true;PlutanaSettings.save();});
  }
  int visible=visibleRows().size();
  max=Math.max(0,visible*32-(bottom-top-12));scroll=Math.max(0,Math.min(scroll,max));
 }
'''
s = s[:a] + build + s[b:]

# Render only expanded rows. Children are directly under their parent with a connector and extra indentation.
old = '''  int ry=top+3-scroll; hoverName="";hoverDescription="";
  for(Row r:rows){r.y=ry;if(ry+28>=top&&ry<=bottom){boolean hot=mx>=left+5&&mx<=left+leftW-8&&my>=ry&&my<=ry+28;AbstractGui.fill(m,left+5,ry,left+leftW-8,ry+28,hot?0xA04D718E:0x583B5872);AbstractGui.fill(m,left+5,ry,left+leftW-8,ry+1,hot?0x70FFFFFF:0x25FFFFFF);int textWidth=leftW-70;label(m,fit(r.n,textWidth),left+12,ry+4,WHITE);label(m,fit(r.d,textWidth),left+12,ry+16,MUTED);if(r.toggle){int sx=left+leftW-55;AbstractGui.fill(m,sx,ry+5,sx+40,ry+23,r.on?0xFF54BFD0:0x805C7186);AbstractGui.fill(m,r.on?sx+23:sx+3,ry+7,r.on?sx+37:sx+17,ry+21,0xFFF7FBFF);}if(mx>=left+11&&mx<left+leftW-(r.toggle?57:8)&&my>=ry&&my<=ry+28){hoverName=r.n;hoverDescription=r.d;hoverX=(int)mx;hoverY=(int)my;}}ry+=32;}'''
new = '''  int ry=top+3-scroll; hoverName="";hoverDescription="";
  for(Row r:visibleRows()){r.y=ry;r.depth=r.parent==null?0:1;if(ry+28>=top&&ry<=bottom){int indent=r.depth*16;int rowLeft=left+5+indent,rowRight=left+leftW-8;boolean hot=mx>=rowLeft&&mx<=rowRight&&my>=ry&&my<=ry+28;int fill=r.depth==0?(hot?0xA04D718E:0x583B5872):(hot?0xC01B1B1B:0xE0101010);AbstractGui.fill(m,rowLeft,ry,rowRight,ry+28,fill);AbstractGui.fill(m,rowLeft,ry,rowRight,ry+1,hot?0x70FFFFFF:0x25FFFFFF);if(r.depth>0){AbstractGui.fill(m,rowLeft-7,ry+2,rowLeft-5,ry+27,accent());}int textWidth=leftW-76-indent;label(m,fit(r.n,textWidth),rowLeft+7,ry+4,WHITE);label(m,fit(r.d,textWidth),rowLeft+7,ry+16,MUTED);if(r.toggle){int sx=rowRight-46;AbstractGui.fill(m,sx,ry+5,sx+38,ry+23,r.on?0xFF6C4A91:0xFF353535);AbstractGui.fill(m,r.on?sx+21:sx+2,ry+7,r.on?sx+35:sx+16,ry+21,0xFFF5F5F5);}if(r.id!=null&&hasChildren(r.id)){String arrow=expanded.contains(r.id)?"v":">";label(m,arrow,rowRight-62,ry+9,accent());}if(mx>=rowLeft+2&&mx<rowRight-48&&my>=ry&&my<=ry+28){hoverName=r.n;hoverDescription=r.d;hoverX=(int)mx;hoverY=(int)my;}}ry+=32;}'''
replace_once(old,new,"menu row renderer")

# Update click behavior: parent label expands/collapses; switch changes the feature; child rows run their own setting.
old_click = '''  if(mx>=left&&mx<=left+leftW&&my>=top&&my<=bottom)for(Row r:rows)if(my>=r.y&&my<=r.y+28&&mx<=left+leftW-9){r.run.run();save();return true;}'''
new_click = '''  if(mx>=left&&mx<=left+leftW&&my>=top&&my<=bottom)for(Row r:visibleRows())if(my>=r.y&&my<=r.y+28){int indent=r.parent==null?0:16;int rowLeft=left+5+indent,rowRight=left+leftW-8;if(mx<rowLeft||mx>rowRight)continue;if(r.parent==null&&r.id!=null&&hasChildren(r.id)&&mx<rowRight-50){if(expanded.contains(r.id))expanded.remove(r.id);else expanded.add(r.id);build();return true;}if(r.run!=null){r.run.run();save();return true;}}'''
replace_once(old_click,new_click,"menu click handler")

# Refresh max after actions and on screen init; the new groups are collapsed by default.
p.write_text(s, encoding="utf-8")
print("Installed nested menu groups: Entity ESP, X-ray, Block Outline, and Waypoint HUD. Child rows render immediately below their parent with indentation and connectors.")
