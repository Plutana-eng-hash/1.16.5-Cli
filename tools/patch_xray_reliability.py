#!/usr/bin/env python3
"""Improve live ore scanning, ore color stability, and seed predictor retries."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "src/main/java")
pkg = root / "com" / "plutana" / "client"
hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")

color_pattern = re.compile(r" private static int oreColor\(net\.minecraft\.block\.Block block\)\{.*?\n \}\n private static void scanEspBlocks", re.S)
color_replacement = """ private static int oreColor(net.minecraft.block.Block block){
  if(block==net.minecraft.block.Blocks.DIAMOND_ORE)return 0x00D9FF;
  if(block==net.minecraft.block.Blocks.IRON_ORE)return 0xFF8A3D;
  if(block==net.minecraft.block.Blocks.GOLD_ORE)return 0xFFD000;
  if(block==net.minecraft.block.Blocks.COAL_ORE)return 0xA8B0BF;
  if(block==net.minecraft.block.Blocks.LAPIS_ORE)return 0x397BFF;
  if(block==net.minecraft.block.Blocks.REDSTONE_ORE)return 0xFF3030;
  if(block==net.minecraft.block.Blocks.EMERALD_ORE)return 0x00E676;
  if(block==net.minecraft.block.Blocks.NETHER_QUARTZ_ORE)return 0xF0A8FF;
  if(block==net.minecraft.block.Blocks.NETHER_GOLD_ORE)return 0xFFAA00;
  if(block==net.minecraft.block.Blocks.ANCIENT_DEBRIS)return 0xC47A42;
  net.minecraft.util.ResourceLocation key=block.getRegistryName();
  if(key==null)key=net.minecraft.util.registry.Registry.BLOCK.getKey(block);
  String id=key==null?block.getTranslationKey():key.getPath();
  id=id.toLowerCase(java.util.Locale.ROOT);
  if(id.contains("diamond"))return 0x00D9FF;
  if(id.contains("iron"))return 0xFF8A3D;
  if(id.contains("gold"))return 0xFFD000;
  if(id.contains("coal"))return 0xA8B0BF;
  if(id.contains("lapis"))return 0x397BFF;
  if(id.contains("redstone"))return 0xFF3030;
  if(id.contains("emerald"))return 0x00E676;
  if(id.contains("quartz"))return 0xF0A8FF;
  if(id.contains("ancient_debris"))return 0xC47A42;
  return 0xB34DFF;
 }
 private static void scanEspBlocks"""
hooks, n = color_pattern.subn(color_replacement, hooks, count=1)
if n != 1:
    raise SystemExit("Could not replace ore color lookup")

old_reset = """  if(espScanWorld!=mc.world||espScanRadius!=radius||espScanCursor==0&&ESP_BLOCK_CACHE.isEmpty()||
     Math.abs(centerX-espScanCenterX)>8||Math.abs(centerZ-espScanCenterZ)>8){
   ESP_BLOCK_CACHE.clear();ESP_BLOCK_CACHE_NEXT.clear();espScanWorld=mc.world;
   espScanCenterX=centerX;espScanCenterZ=centerZ;espScanRadius=radius;espScanCursor=0;
  }"""
new_reset = """  boolean worldChanged=espScanWorld!=mc.world;
  if(worldChanged)ESP_BLOCK_CACHE.clear();
  if(worldChanged||espScanRadius!=radius||espScanCursor==0&&ESP_BLOCK_CACHE.isEmpty()&&ESP_BLOCK_CACHE_NEXT.isEmpty()||
     Math.abs(centerX-espScanCenterX)>8||Math.abs(centerZ-espScanCenterZ)>8){
   // Keep the last complete scan visible while the next area is scanned.
   ESP_BLOCK_CACHE_NEXT.clear();espScanWorld=mc.world;
   espScanCenterX=centerX;espScanCenterZ=centerZ;espScanRadius=radius;espScanCursor=0;
  }"""
if old_reset not in hooks:
    raise SystemExit("Could not find block ESP scan reset logic")
hooks = hooks.replace(old_reset, new_reset, 1)
hooks = hooks.replace("  int budget=4096;", "  int budget=16384;", 1)

old_guard = "if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||camera==null||ESP_BLOCK_CACHE.isEmpty())return;"
seed_guard = "if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||camera==null||(ESP_BLOCK_CACHE.isEmpty()&&PlutanaSeedOrePredictor.predictedCount()==0))return;"
new_guard = "if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||mc.player==null||camera==null||(ESP_BLOCK_CACHE.isEmpty()&&PlutanaSeedOrePredictor.predictedCount()==0))return;"
if old_guard in hooks:
    hooks = hooks.replace(old_guard, new_guard, 1)
elif seed_guard in hooks:
    hooks = hooks.replace(seed_guard, new_guard, 1)
elif new_guard not in hooks:
    raise SystemExit("Could not find X-ray render guard in pre- or post-prediction form")

# Old cached positions outside the current scan radius are not drawn while a
# replacement scan is being built.
actual_loop = """  for(BlockPos pos:ESP_BLOCK_CACHE){
   if(mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false) == null)continue;"""
actual_new = """  for(BlockPos pos:ESP_BLOCK_CACHE){
   if(Math.abs(pos.getX()-mc.player.getPosition().getX())>PlutanaSettings.espBlockRange||
      Math.abs(pos.getZ()-mc.player.getPosition().getZ())>PlutanaSettings.espBlockRange)continue;
   if(mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false) == null)continue;"""
if actual_loop not in hooks:
    raise SystemExit("Could not find actual ore render loop")
hooks = hooks.replace(actual_loop, actual_new, 1)

predicted_loop = """    BlockPos pos=entry.getKey();
    if(mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false)==null)continue;"""
predicted_new = """    BlockPos pos=entry.getKey();
    if(Math.abs(pos.getX()-mc.player.getPosition().getX())>PlutanaSettings.espBlockRange||
       Math.abs(pos.getZ()-mc.player.getPosition().getZ())>PlutanaSettings.espBlockRange)continue;
    if(mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false)==null)continue;"""
if predicted_loop not in hooks:
    raise SystemExit("Could not find predicted ore render loop")
hooks = hooks.replace(predicted_loop, predicted_new, 1)
hooks_path.write_text(hooks, encoding="utf-8")

predictor_path = pkg / "PlutanaSeedOrePredictor.java"
predictor = predictor_path.read_text(encoding="utf-8")

resolver = r'''
    private static Object findIntegratedChunkGenerator(Minecraft mc) {
        try {
            Object server = null;
            for (Method method : mc.getClass().getMethods()) {
                if (method.getName().equals("getIntegratedServer") &&
                    method.getParameterTypes().length == 0) {
                    server = method.invoke(mc);
                    if (server != null) break;
                }
            }
            if (server == null) return null;
            Class<?> worldClass = Class.forName("net.minecraft.world.World");
            Field overworldField = worldClass.getDeclaredField("OVERWORLD");
            overworldField.setAccessible(true);
            Object overworldKey = overworldField.get(null);
            Object serverWorld = null;
            for (Class<?> type = server.getClass(); type != null && serverWorld == null; type = type.getSuperclass()) {
                for (Method method : type.getDeclaredMethods()) {
                    if (method.getParameterTypes().length != 1 ||
                        !method.getParameterTypes()[0].isInstance(overworldKey) ||
                        !method.getReturnType().getSimpleName().equals("ServerWorld")) continue;
                    method.setAccessible(true);
                    serverWorld = method.invoke(server, overworldKey);
                    if (serverWorld != null) break;
                }
            }
            if (serverWorld == null) return null;
            Set<Object> visited = Collections.newSetFromMap(new IdentityHashMap<Object, Boolean>());
            Object provider = invokeNoArg(serverWorld, "getChunkProvider");
            Object found = findChunkGenerator(provider, visited, 0);
            if (found == null) found = findChunkGenerator(serverWorld, visited, 0);
            return found;
        } catch (Throwable ignored) {
            return null;
        }
    }
'''
if "findIntegratedChunkGenerator(Minecraft mc)" not in predictor:
    anchor = "    private static Object getBiome(Minecraft mc, BlockPos pos) throws Exception {"
    if anchor not in predictor:
        raise SystemExit("Could not find predictor biome method anchor")
    predictor = predictor.replace(anchor, resolver + "\n" + anchor, 1)

tick_anchor = """        int chunkX = keyX(next), chunkZ = keyZ(next);
        if (!loaded(mc, chunkX, chunkZ)) return;
        try {"""
tick_new = """        int chunkX = keyX(next), chunkZ = keyZ(next);
        if (!loaded(mc, chunkX, chunkZ)) return;
        if (chunkGenerator == null) {
            Set<Object> visited = Collections.newSetFromMap(new IdentityHashMap<Object, Boolean>());
            chunkGenerator = findChunkGenerator(mc.world, visited, 0);
            if (chunkGenerator == null)
                chunkGenerator = findChunkGenerator(mc.world.getChunkProvider(), visited, 0);
            if (chunkGenerator == null)
                chunkGenerator = findIntegratedChunkGenerator(mc);
            if (chunkGenerator == null) {
                PENDING.addLast(next);
                QUEUED.add(next);
                return;
            }
        }
        try {"""
if tick_anchor not in predictor:
    raise SystemExit("Could not find predictor chunk tick anchor")
predictor = predictor.replace(tick_anchor, tick_new, 1)

filter_line = """            if (!containsOreFeature(configured, Collections.newSetFromMap(new IdentityHashMap<Object, Boolean>())))
                continue;
"""
if filter_line not in predictor:
    raise SystemExit("Could not find feature filter to remove")
predictor = predictor.replace(filter_line, "", 1)

predictor_path.write_text(predictor, encoding="utf-8")
print("Improved X-ray cache continuity, scan throughput, explicit ore colors, and integrated-server seed prediction.")
