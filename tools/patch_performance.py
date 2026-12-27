#!/usr/bin/env python3
"""Native performance improvements for the standalone Plutana 1.16.5 client."""
from pathlib import Path
import re, sys
root=Path(sys.argv[1] if len(sys.argv)>1 else "mcp/src/main/java")
pkg=root/"com"/"plutana"/"client"
settings_path=pkg/"PlutanaSettings.java"
hooks_path=pkg/"PlutanaHooks.java"
screen_path=pkg/"PlutanaScreen.java"

def bounds(src,m,label):
    op=src.find("{",m.end()); depth=0; quote=None; esc=line=block=False; i=op
    if op<0: raise SystemExit("Missing body: "+label)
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
    raise SystemExit("Unclosed method: "+label)
def method(src,pat,label):
    m=re.search(pat,src,re.S)
    if not m: raise SystemExit("Missing "+label)
    op,cl=bounds(src,m,label)
    return op,cl

settings=settings_path.read_text(encoding="utf-8")
if "performanceProfile" not in settings:
    anchor="public static boolean entityEsp = false, espPlayers = true, espMobs = true, espItems = true;"
    if anchor not in settings: raise SystemExit("Missing settings field anchor")
    settings=settings.replace(anchor,anchor+"\n    public static int performanceProfile = 2; // 0 quality, 1 balanced, 2 performance",1)
if "performance.profile" not in settings:
    load='entityEsp = Boolean.parseBoolean(p.getProperty("entity.esp", "false"));'
    save='p.setProperty("entity.esp", Boolean.toString(entityEsp));'
    if load not in settings or save not in settings: raise SystemExit("Missing settings persistence anchors")
    settings=settings.replace(load,load+'\n            performanceProfile = Math.max(0, Math.min(2, Integer.parseInt(p.getProperty("performance.profile", "2"))));',1)
    settings=settings.replace(save,save+'\n            p.setProperty("performance.profile", Integer.toString(performanceProfile));',1)
settings_path.write_text(settings,encoding="utf-8")

hooks=hooks_path.read_text(encoding="utf-8")
if "PLUTANA_PERFORMANCE_CACHE" not in hooks:
    anchor="private static boolean ownsNightVision=false;"
    if anchor not in hooks: raise SystemExit("Missing hooks cache anchor")
    fields="""// PLUTANA_PERFORMANCE_CACHE
 private static final java.util.List<Entity> ESP_RENDER_CACHE=new java.util.ArrayList<Entity>(128);
 private static Object espCacheWorld=null;
 private static final java.util.List<Entity> RADAR_ENTITY_CACHE=new java.util.ArrayList<Entity>(128);
 private static long radarCacheTick=-1L;
 private static Object radarCacheWorld=null;
"""
    hooks=hooks.replace(anchor,fields+anchor,1)

if "ESP_RENDER_CACHE.clear();" not in hooks:
    op,cl=method(hooks,r"private\s+static\s+void\s+updateEsp\s*\(\s*Minecraft\s+mc\s*\)","updateEsp")
    body=hooks[op+1:cl]
    loop="for(Entity e:mc.world.getAllEntities()){"
    if loop not in body: raise SystemExit("Missing updateEsp entity loop")
    body="ESP_RENDER_CACHE.clear();\n  "+body
    marker="if(!ESP_ORIGINAL.containsKey(e))"
    if marker not in body: raise SystemExit("Missing updateEsp allowed entity anchor")
    body=body.replace(marker,"if(PlutanaSettings.espMode!=0)ESP_RENDER_CACHE.add(e);\n   "+marker,1)
    hooks=hooks[:op+1]+body+hooks[cl:]

# Keep every entity pass in the render hook off the live world iterator.
# The ESP cache is refreshed on the tick path, not once per rendered frame.
op,cl=method(hooks,r"public\s+static\s+void\s+renderEntityEsp\s*\(","renderEntityEsp")
body=hooks[op+1:cl]
loop="for(Entity e:mc.world.getAllEntities()){"
if loop in body:
    body=body.replace(loop,"for(Entity e:ESP_RENDER_CACHE){\\n   if(!e.isAlive())continue;")
if "for(Entity e:ESP_RENDER_CACHE)" not in body:
    raise SystemExit("ESP render hook is not using the entity cache")
if loop in body:
    raise SystemExit("Uncached world entity iteration remains in ESP renderer")
hooks=hooks[:op+1]+body+hooks[cl:]

# Settings.load() reads the properties file. Never perform disk I/O from
# render callbacks: settings are loaded by the client/menu initialization path.
for hot_method, hot_label in [
    (r"public\\s+static\\s+void\\s+renderEntityEsp\\s*\\(", "renderEntityEsp"),
    (r"public\\s+static\\s+void\\s+render\\s*\\(", "HUD render"),
]:
    op,cl=method(hooks,hot_method,hot_label)
    body=hooks[op+1:cl]
    body=body.replace("PlutanaSettings.load();","",1)
    hooks=hooks[:op+1]+body+hooks[cl:]

op,cl=method(hooks,r"public\s+static\s+void\s+renderRadar\s*\\(","renderRadar")
body=hooks[op+1:cl]
loop="for(Entity e:mc.world.getAllEntities()){"
if loop in body:
    radar_replacement="""long radarTick=mc.player.ticksExisted;
  int radarRefresh=PlutanaSettings.performanceProfile==2?10:(PlutanaSettings.performanceProfile==1?5:2);
  if(radarCacheWorld!=mc.world||radarCacheTick<0L||radarTick-radarCacheTick>=radarRefresh){
   RADAR_ENTITY_CACHE.clear();
   for(Entity candidate:mc.world.getAllEntities())if(candidate!=mc.player&&candidate.isAlive())RADAR_ENTITY_CACHE.add(candidate);
   radarCacheWorld=mc.world;radarCacheTick=radarTick;
  }
  for(Entity e:RADAR_ENTITY_CACHE){
   if(!e.isAlive())continue;"""
    body=body.replace(loop,radar_replacement,1)
if "for(Entity e:RADAR_ENTITY_CACHE)" not in body:
    raise SystemExit("Radar renderer is not using the entity cache")
if loop in body:
    raise SystemExit("Uncached world entity iteration remains in radar renderer")
hooks=hooks[:op+1]+body+hooks[cl:]

hooks=hooks.replace("int scanInterval=PlutanaSettings.lowUpdateRate?12:4;","int scanInterval=PlutanaSettings.lowUpdateRate?12:(PlutanaSettings.performanceProfile==2?12:(PlutanaSettings.performanceProfile==1?4:2));",1)
hooks=hooks.replace("long tick=mc.player.ticksExisted;int scanInterval=",
                    "if(espCacheWorld!=mc.world){ESP_RENDER_CACHE.clear();espCacheWorld=mc.world;lastEspTick=-1L;}long tick=mc.player.ticksExisted;int scanInterval=",1)
hooks_path.write_text(hooks,encoding="utf-8")

screen=screen_path.read_text(encoding="utf-8")
needle='  } else if(tab==6){\n    t("Low-update HUD","Refresh overlay data every five ticks",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);'
replacement='''  } else if(tab==6){
    a("Client profile: "+new String[]{"Quality","Balanced","Performance"}[PlutanaSettings.performanceProfile],"Choose the refresh cost of optional client overlays",()->{PlutanaSettings.performanceProfile=(PlutanaSettings.performanceProfile+1)%3;PlutanaSettings.save();});
    t("Low-update HUD","Reduce background overlay refresh frequency",PlutanaSettings.lowUpdateRate,()->PlutanaSettings.lowUpdateRate=!PlutanaSettings.lowUpdateRate);'''
if "Client profile:" not in screen:
    if needle not in screen: raise SystemExit("Missing Performance tab UI anchor")
    screen=screen.replace(needle,replacement,1)
screen_path.write_text(screen,encoding="utf-8")
print("Applied native performance profiles, cached ESP iteration, and throttled radar entity refresh.")
