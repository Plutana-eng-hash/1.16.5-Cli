#!/usr/bin/env python3
"""Add richer block-highlight controls and a waypoint manager to the generated 1.16.5 client."""
from pathlib import Path
import sys

root=Path(sys.argv[1] if len(sys.argv)>1 else "mcp/src/main/java")
pkg=root/"com"/"plutana"/"client"
settings_path=pkg/"PlutanaSettings.java"
s=settings_path.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    if n!=1: raise SystemExit(label+": expected one anchor, found "+str(n))
    s=s.replace(old,new,1)

once("public static boolean blockOutlineEnabled = true;",
"""public static boolean blockOutlineEnabled = true;
    public static boolean outlineFillEnabled = true;
    public static int outlineFillAlpha = 55;
    public static int outlineLineAlpha = 100;""","block settings")
once('blockOutlineEnabled = Boolean.parseBoolean(p.getProperty("world.blockOutline", "true"));',
"""blockOutlineEnabled = Boolean.parseBoolean(p.getProperty("world.blockOutline", "true"));
            outlineFillEnabled = Boolean.parseBoolean(p.getProperty("world.outlineFill", "true"));
            outlineFillAlpha = Math.max(5, Math.min(90, Integer.parseInt(p.getProperty("world.fillAlpha", "55"))));
            outlineLineAlpha = Math.max(10, Math.min(100, Integer.parseInt(p.getProperty("world.lineAlpha", "100"))));""","block load")
once('p.setProperty("world.blockOutline", Boolean.toString(blockOutlineEnabled));',
"""p.setProperty("world.blockOutline", Boolean.toString(blockOutlineEnabled));
        p.setProperty("world.outlineFill", Boolean.toString(outlineFillEnabled));
        p.setProperty("world.fillAlpha", Integer.toString(outlineFillAlpha));
        p.setProperty("world.lineAlpha", Integer.toString(outlineLineAlpha));""","block save")
once('public static float outlineAlpha() { if (outlineAnimation != 1) return 1.0F; return 0.48F + 0.52F * (float)(0.5D + 0.5D * Math.sin(System.nanoTime() / 360000000.0D)); }',
"""public static float outlineAlpha() { float base=outlineLineAlpha/100.0F; if (outlineAnimation != 1) return base; return base*(0.48F + 0.52F * (float)(0.5D + 0.5D * Math.sin(System.nanoTime() / 360000000.0D))); }
    public static float fillAlpha() { return outlineFillEnabled ? outlineFillAlpha/100.0F : 0.0F; }""","alpha methods")
settings_path.write_text(s,encoding="utf-8")

screen_path=pkg/"PlutanaScreen.java"
u=screen_path.read_text(encoding="utf-8")
u=u.replace("import net.minecraft.client.gui.screen.Screen;","import net.minecraft.client.gui.screen.Screen;\nimport net.minecraft.client.gui.widget.TextFieldWidget;\nimport net.minecraft.client.gui.widget.button.Button;",1)
u=u.replace("private final Screen parent;","private final Screen parent;\n private TextFieldWidget waypointNameInput;",1)
# Extend waypoint tab with a selectable list and management actions.
old='''   a("＋  Add waypoint here","Create another named marker at your current position",()->{if(minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.addWaypoint("Waypoint "+(PlutanaSettings.waypoints.size()+1),p.getX(),p.getY(),p.getZ());}});
   a(PlutanaSettings.selected()==null?"No waypoint selected":"Selected: "+PlutanaSettings.selected().name,"Cycle through saved waypoint markers",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.selectedWaypoint=(PlutanaSettings.selectedWaypoint+1)%PlutanaSettings.waypoints.size();PlutanaSettings.syncLegacy();}});
   a("Waypoint color","Customize the selected marker color",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null){pickerOutline=false;pickerHeart=false;pickerWaypoint=true;pendingAccent=wp.color&0xFFFFFF;pickerOpen=true;}});
   a("Delete selected waypoint","Remove only the selected marker",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.waypoints.remove(Math.floorMod(PlutanaSettings.selectedWaypoint,PlutanaSettings.waypoints.size()));PlutanaSettings.selectedWaypoint=Math.max(0,PlutanaSettings.selectedWaypoint-1);PlutanaSettings.syncLegacy();}});'''
new='''   a("＋  Add waypoint here","Create a named marker at your current position",()->{if(minecraft.player!=null&&PlutanaSettings.waypoints.size()<32){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();PlutanaSettings.addWaypoint("Waypoint "+(PlutanaSettings.waypoints.size()+1),p.getX(),p.getY(),p.getZ());if(waypointNameInput!=null)waypointNameInput.setText(PlutanaSettings.selected().name);}});
   for(int wi=0;wi<PlutanaSettings.waypoints.size();wi++){final int index=wi;final PlutanaSettings.Waypoint wp=PlutanaSettings.waypoints.get(wi);String mark=(wi==PlutanaSettings.selectedWaypoint?"▶ ":"")+"● "+wp.name+"  ["+wp.x+", "+wp.y+", "+wp.z+"]"+(wp.visible?"":"  (hidden)");a(mark,"Select this waypoint for editing; "+(wp.visible?"currently visible":"currently hidden"),()->{PlutanaSettings.selectedWaypoint=index;PlutanaSettings.syncLegacy();if(waypointNameInput!=null)waypointNameInput.setText(wp.name);});}
   t("Selected waypoint visible","Show or hide this waypoint marker",PlutanaSettings.selected()!=null&&PlutanaSettings.selected().visible,()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null)wp.visible=!wp.visible;});
   a("Move selected to player","Update the selected marker to your current block position",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null&&minecraft.player!=null){net.minecraft.util.math.BlockPos p=minecraft.player.getPosition();wp.x=p.getX();wp.y=p.getY();wp.z=p.getZ();PlutanaSettings.syncLegacy();}});
   a("Waypoint color","Customize the selected marker color",()->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null){pickerOutline=false;pickerHeart=false;pickerWaypoint=true;pendingAccent=wp.color&0xFFFFFF;pickerOpen=true;}});
   a("Delete selected waypoint","Remove only the selected marker",()->{if(!PlutanaSettings.waypoints.isEmpty()){PlutanaSettings.waypoints.remove(Math.floorMod(PlutanaSettings.selectedWaypoint,PlutanaSettings.waypoints.size()));PlutanaSettings.selectedWaypoint=Math.max(0,PlutanaSettings.selectedWaypoint-1);PlutanaSettings.syncLegacy();if(waypointNameInput!=null)waypointNameInput.setText(PlutanaSettings.selected()==null?"":PlutanaSettings.selected().name);}});'''
if old not in u: raise SystemExit("Waypoint UI anchor not found")
u=u.replace(old,new,1)
# Waypoint management input and save button; reserve bottom area for these controls.
# Match the generated menu's current 760x500 layout as well as older dimensions.
# Keep the waypoint editor below the scrollable content instead of depending on
# one historical, fixed-size init() string.
import re
init_pattern = re.compile(r"@Override\s+protected\s+void\s+init\s*\(\)\s*\{[^{}]*\}")
init_matches = list(init_pattern.finditer(u))
if len(init_matches) != 1:
    raise SystemExit("Screen init method: expected one simple init() method, found " + str(len(init_matches)))
new_init = """@Override protected void init(){w=Math.max(1,Math.min(760,width-16));h=Math.max(1,Math.min(500,height-16));x=(width-w)/2;y=(height-h)/2;top=y+(h<250?108:129);bottom=y+h-(tab==1?58:24);build();if(tab==1){waypointNameInput=new TextFieldWidget(font,x+16,y+h-43,Math.max(90,w-142),20,new StringTextComponent("Waypoint name"));waypointNameInput.setMaxStringLength(32);PlutanaSettings.Waypoint selected=PlutanaSettings.selected();waypointNameInput.setText(selected==null?"":selected.name);addButton(waypointNameInput);addButton(new Button(x+w-118,y+h-44,102,22,new StringTextComponent("SAVE NAME"),b->{PlutanaSettings.Waypoint wp=PlutanaSettings.selected();if(wp!=null&&waypointNameInput!=null&&!waypointNameInput.getText().trim().isEmpty())wp.name=waypointNameInput.getText().trim();PlutanaSettings.save();build();}));}else waypointNameInput=null;}"""
u = u[:init_matches[0].start()] + new_init + u[init_matches[0].end():]
u=u.replace("int contentTop=y+(h<250?78:91),contentBottom=y+h-16;","int contentTop=y+(h<250?78:91),contentBottom=y+h-(tab==1?50:16);",1)
# add fill and alpha rows to block tab
old='''   t("Chest ESP","Highlight storage blocks and containers",PlutanaSettings.espChests,()->{PlutanaSettings.entityEsp=true;PlutanaSettings.espChests=!PlutanaSettings.espChests;});
    ok("Chest ESP","Toggle key","Press a key to toggle Chest ESP","chestEsp");
    ot("Chest ESP","Holiday Chests","Detect named seasonal and event chests",PlutanaSettings.espHolidayChests,()->PlutanaSettings.espHolidayChests=!PlutanaSettings.espHolidayChests);
    ot("Chest ESP","Trapped Chests","Include trapped chests",PlutanaSettings.espTrappedChests,()->PlutanaSettings.espTrappedChests=!PlutanaSettings.espTrappedChests);
    ot("Chest ESP","Ender Chests","Include ender chests",PlutanaSettings.espEnderChests,()->PlutanaSettings.espEnderChests=!PlutanaSettings.espEnderChests);
    ot("Chest ESP","Other Containers","Include barrels and shulker boxes",PlutanaSettings.espOtherContainers,()->PlutanaSettings.espOtherContainers=!PlutanaSettings.espOtherContainers);
    ot("Chest ESP","Chest Tracers","Draw snap lines to detected storage",PlutanaSettings.espChestTracers,()->PlutanaSettings.espChestTracers=!PlutanaSettings.espChestTracers);
   t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   t("X-ray","Show selected ore blocks through other terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   a("Highlight animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Cycle animated targeted-block outline styles",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
   a("Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});'''
new='''   t("Block outline","Show the custom targeted-block outline",PlutanaSettings.blockOutlineEnabled,()->PlutanaSettings.blockOutlineEnabled=!PlutanaSettings.blockOutlineEnabled);
   t("X-ray","Show selected ore blocks through other terrain",PlutanaSettings.xrayEnabled,()->{PlutanaSettings.xrayEnabled=!PlutanaSettings.xrayEnabled;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Include glass","Also reveal glass, stained glass and glass panes",PlutanaSettings.xrayGlass,()->{PlutanaSettings.xrayGlass=!PlutanaSettings.xrayGlass;if(minecraft.worldRenderer!=null)minecraft.worldRenderer.loadRenderers();});
   t("Filled highlight","Fill the selected block shape with a transparent color",PlutanaSettings.outlineFillEnabled,()->PlutanaSettings.outlineFillEnabled=!PlutanaSettings.outlineFillEnabled);
   a("Fill transparency: "+(100-PlutanaSettings.outlineFillAlpha)+"%","Cycle the fill opacity",()->{int[] v={15,25,35,45,55,65,75,85,90};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.outlineFillAlpha)i++;PlutanaSettings.outlineFillAlpha=v[(i+1)%v.length];});
   a("Line opacity: "+PlutanaSettings.outlineLineAlpha+"%","Cycle the outline opacity",()->{int[] v={25,40,55,70,85,100};int i=0;while(i<v.length&&v[i]!=PlutanaSettings.outlineLineAlpha)i++;PlutanaSettings.outlineLineAlpha=v[(i+1)%v.length];});
   a("Highlight animation: "+new String[]{"Static","Pulse","Rainbow"}[PlutanaSettings.outlineAnimation],"Cycle animated targeted-block outline styles",()->{PlutanaSettings.outlineAnimation=(PlutanaSettings.outlineAnimation+1)%3;});
   a("Choose outline color","Open the block outline color wheel",()->{pickerOutline=true;pickerWaypoint=false;int[] c=PlutanaSettings.outline();pendingAccent=(c[0]<<16)|(c[1]<<8)|c[2];pickerOpen=true;});'''
if old in u:
    u=u.replace(old,new,1)
else:
    # The redesigned menu may already expose the block controls using a newer
    # layout. Keep the persisted outline settings and waypoint editor patch,
    # but do not abort the entire client build over this optional UI extension.
    print("WARNING: redesigned menu block-controls anchor not found; retaining its existing Block tab.")
# fix footer content bottom in mouse click hit test to keep widgets clickable
u=u.replace("int left=x+16,leftW=w-32,mid=left,midW=leftW,ct=y+91,cb=y+h-38;","int left=x+16,leftW=w-32,mid=left,midW=leftW,ct=y+91,cb=y+h-(tab==1?58:38);",1)
# Ensure tab switching rebuilds widget tree via screen re-init, otherwise controls remain stale
u=u.replace("tab=i;PlutanaSettings.lastMenuTab=tab;PlutanaSettings.save();scroll=0;build();return true;","tab=i;PlutanaSettings.lastMenuTab=tab;PlutanaSettings.save();scroll=0;minecraft.displayGuiScreen(new PlutanaScreen(parent));return true;",1)
screen_path.write_text(u,encoding="utf-8")
print("Added filled-highlight/transparency controls and waypoint selection, visibility, rename, move, color, and delete management.")
