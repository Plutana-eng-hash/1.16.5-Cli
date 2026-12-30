#!/usr/bin/env python3
"""Install deterministic 1.16.5 seed-based ore prediction into the standalone client."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "mcp/src/main/java")
pkg = root / "com" / "plutana" / "client"
hooks_path = pkg / "PlutanaHooks.java"
hooks = hooks_path.read_text(encoding="utf-8")

predictor = r'''package com.plutana.client;

import java.lang.reflect.*;
import java.util.*;
import java.util.function.Supplier;
import java.util.stream.Stream;
import net.minecraft.client.Minecraft;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.util.math.BlockPos;

/**
 * Replays the actual 1.16.5 UNDERGROUND_ORES configured features using the
 * world seed and vanilla decorator seed formula. Writes are intercepted by a
 * virtual ISeedReader, so prediction never changes the live client world.
 */
public final class PlutanaSeedOrePredictor {
    private static final Map<BlockPos, BlockState> PREDICTED = new LinkedHashMap<BlockPos, BlockState>();
    private static final Set<Long> PROCESSED = new HashSet<Long>();
    private static final Deque<Long> PENDING = new ArrayDeque<Long>();
    private static final Set<Long> QUEUED = new HashSet<Long>();
    private static Object currentWorld;
    private static long currentSeed = Long.MIN_VALUE;
    private static int centerChunkX = Integer.MIN_VALUE, centerChunkZ = Integer.MIN_VALUE;
    private static long lastTick = Long.MIN_VALUE;
    private static Object chunkGenerator;
    private static Class<?> seedReaderClass;
    private static Class<?> chunkGeneratorClass;
    private static Class<?> oreFeatureClass;
    private static Class<?> decorationClass;
    private static Object oreDecorationStage;

    private PlutanaSeedOrePredictor() {}

    public static synchronized void reset() {
        PREDICTED.clear();
        PROCESSED.clear();
        PENDING.clear();
        QUEUED.clear();
        currentWorld = null;
        currentSeed = Long.MIN_VALUE;
        centerChunkX = centerChunkZ = Integer.MIN_VALUE;
        lastTick = Long.MIN_VALUE;
        chunkGenerator = null;
    }

    public static synchronized int predictedCount() {
        return PREDICTED.size();
    }

    public static synchronized Map<BlockPos, BlockState> predictedBlocks() {
        return PREDICTED;
    }

    private static long chunkKey(int x, int z) {
        return (((long)x) << 32) ^ (z & 0xffffffffL);
    }

    private static int keyX(long key) { return (int)(key >> 32); }
    private static int keyZ(long key) { return (int)key; }

    private static boolean loaded(Minecraft mc, int cx, int cz) {
        try {
            return mc.world.getChunkProvider().getChunk(cx, cz, false) != null;
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static synchronized void tick(Minecraft mc) {
        if (mc == null || mc.player == null || mc.world == null ||
            !PlutanaSettings.antiXrayEnabled || !PlutanaSeedManager.hasSeed()) {
            return;
        }
        long seed = PlutanaSeedManager.getSeed();
        int cx = mc.player.getPosition().getX() >> 4;
        int cz = mc.player.getPosition().getZ() >> 4;
        if (currentWorld != mc.world || currentSeed != seed) {
            reset();
            currentWorld = mc.world;
            currentSeed = seed;
            centerChunkX = cx;
            centerChunkZ = cz;
        }
        long tick = mc.player.ticksExisted;
        if (lastTick == tick || (tick % 2L) != 0L) return;
        lastTick = tick;

        // Refresh the work queue so newly loaded chunks are picked up without
        // ever asking the client chunk provider to generate a missing chunk.
        if (cx != centerChunkX || cz != centerChunkZ) {
            centerChunkX = cx;
            centerChunkZ = cz;
        }
        final int radius = 4;
        for (int ring = 0; ring <= radius; ring++) {
            for (int dx = -ring; dx <= ring; dx++) {
                for (int dz = -ring; dz <= ring; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
                    int x = cx + dx, z = cz + dz;
                    long key = chunkKey(x, z);
                    if (PROCESSED.contains(key) || QUEUED.contains(key) || !loaded(mc, x, z)) continue;
                    PENDING.addLast(key);
                    QUEUED.add(key);
                }
            }
        }

        // At most one chunk is simulated per other client tick. Ore feature
        // placement is deterministic but more expensive than drawing its cache.
        Long next = PENDING.pollFirst();
        if (next == null) return;
        QUEUED.remove(next);
        int chunkX = keyX(next), chunkZ = keyZ(next);
        if (!loaded(mc, chunkX, chunkZ)) return;
        try {
            simulateChunk(mc, seed, chunkX, chunkZ);
        } catch (Throwable failure) {
            // Keep the client usable on custom dimensions or modded biomes
            // whose configured features do not match vanilla 1.16.5.
        } finally {
            PROCESSED.add(next);
        }
        if (PROCESSED.size() > 512) {
            // Bound memory while the player travels continuously.
            PREDICTED.clear();
            PROCESSED.clear();
            PENDING.clear();
            QUEUED.clear();
        }
    }

    private static synchronized void ensureClasses() throws Exception {
        if (seedReaderClass == null)
            seedReaderClass = Class.forName("net.minecraft.world.ISeedReader");
        if (chunkGeneratorClass == null)
            chunkGeneratorClass = Class.forName("net.minecraft.world.gen.chunk.ChunkGenerator");
        if (oreFeatureClass == null)
            oreFeatureClass = Class.forName("net.minecraft.world.gen.feature.OreFeature");
        if (decorationClass == null) {
            decorationClass = Class.forName("net.minecraft.world.gen.GenerationStage$Decoration");
            Object[] values = decorationClass.getEnumConstants();
            for (Object value : values) {
                if (((Enum<?>)value).name().equals("UNDERGROUND_ORES")) {
                    oreDecorationStage = value;
                    break;
                }
            }
            if (oreDecorationStage == null)
                throw new IllegalStateException("UNDERGROUND_ORES stage is unavailable");
        }
    }

    private static Object findNoArgByReturnName(Object target, String simpleName) {
        if (target == null) return null;
        for (Class<?> type = target.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                if (method.getParameterTypes().length != 0 ||
                    !method.getReturnType().getSimpleName().equals(simpleName)) continue;
                try {
                    method.setAccessible(true);
                    Object result = method.invoke(target);
                    if (result != null) return result;
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    private static Object findChunkGenerator(Object root, Set<Object> visited, int depth) {
        if (root == null || depth > 3 || visited.contains(root)) return null;
        visited.add(root);
        if (root.getClass().getName().endsWith(".ChunkGenerator")) return root;
        for (Class<?> type = root.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                if (method.getParameterTypes().length != 0 ||
                    !method.getReturnType().getName().endsWith(".ChunkGenerator")) continue;
                try {
                    method.setAccessible(true);
                    Object value = method.invoke(root);
                    if (value != null) return value;
                } catch (Throwable ignored) {}
            }
            for (Field field : type.getDeclaredFields()) {
                if (Modifier.isStatic(field.getModifiers()) ||
                    !field.getType().getName().endsWith(".ChunkGenerator")) continue;
                try {
                    field.setAccessible(true);
                    Object value = field.get(root);
                    if (value != null) return value;
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    private static Object getBiome(Minecraft mc, BlockPos pos) throws Exception {
        for (Method method : mc.world.getClass().getMethods()) {
            if (!method.getName().equals("getBiome") || method.getParameterTypes().length != 1 ||
                !method.getParameterTypes()[0].isAssignableFrom(BlockPos.class)) continue;
            return method.invoke(mc.world, pos);
        }
        for (Class<?> type = mc.world.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                if (!method.getName().equals("getBiome") || method.getParameterTypes().length != 1 ||
                    !method.getParameterTypes()[0].isAssignableFrom(BlockPos.class)) continue;
                method.setAccessible(true);
                return method.invoke(mc.world, pos);
            }
        }
        throw new NoSuchMethodException("ClientWorld.getBiome(BlockPos)");
    }

    private static Object getGenerationSettings(Object biome) {
        return findNoArgByReturnName(biome, "BiomeGenerationSettings");
    }

    private static Object invokeNoArg(Object target, String... names) {
        if (target == null) return null;
        for (String name : names) {
            for (Class<?> type = target.getClass(); type != null; type = type.getSuperclass()) {
                try {
                    Method method = type.getDeclaredMethod(name);
                    method.setAccessible(true);
                    return method.invoke(target);
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    private static boolean containsOreFeature(Object configured, Set<Object> visited) {
        if (configured == null || visited.contains(configured)) return false;
        visited.add(configured);
        Object feature = invokeNoArg(configured, "feature", "getFeature");
        if (feature != null) {
            if (oreFeatureClass.isInstance(feature)) return true;
            String name = feature.getClass().getName();
            if (name.contains("NoSurfaceOreFeature") || name.contains("NoExposedOreFeature")) return true;
        }
        Object descendants = invokeNoArg(configured, "getFeatures");
        if (descendants instanceof Stream<?>) {
            try (Stream<?> stream = (Stream<?>)descendants) {
                Iterator<?> iterator = stream.iterator();
                while (iterator.hasNext())
                    if (containsOreFeature(iterator.next(), visited)) return true;
            }
        }
        return false;
    }

    private static long populationSeed(long seed, int blockX, int blockZ) {
        Random random = new Random(seed);
        long xMultiplier = random.nextLong() | 1L;
        long zMultiplier = random.nextLong() | 1L;
        return ((long)blockX * xMultiplier + (long)blockZ * zMultiplier) ^ seed;
    }

    private static void simulateChunk(Minecraft mc, long seed, int chunkX, int chunkZ) throws Exception {
        ensureClasses();
        BlockPos origin = new BlockPos(chunkX << 4, 0, chunkZ << 4);
        Object biome = getBiome(mc, new BlockPos((chunkX << 4) + 8, 0, (chunkZ << 4) + 8));
        Object settings = getGenerationSettings(biome);
        if (settings == null) return;

        Method getFeatures = null;
        for (Method method : settings.getClass().getMethods()) {
            if (method.getName().equals("getFeatures") && method.getParameterTypes().length == 1 &&
                method.getParameterTypes()[0].isAssignableFrom(decorationClass)) {
                getFeatures = method;
                break;
            }
        }
        if (getFeatures == null) throw new NoSuchMethodException("BiomeGenerationSettings.getFeatures(stage)");
        Object result = getFeatures.invoke(settings, oreDecorationStage);
        if (!(result instanceof List<?>)) return;
        List<?> features = (List<?>)result;
        if (features.isEmpty()) return;

        if (chunkGenerator == null) {
            Set<Object> visited = Collections.newSetFromMap(new IdentityHashMap<Object, Boolean>());
            chunkGenerator = findChunkGenerator(mc.world, visited, 0);
            if (chunkGenerator == null) chunkGenerator = findChunkGenerator(mc.world.getChunkProvider(), visited, 0);
        }

        Map<BlockPos, BlockState> localOverlay = new HashMap<BlockPos, BlockState>();
        Map<BlockPos, BlockState> localOres = new HashMap<BlockPos, BlockState>();
        Object reader = createVirtualSeedReader(mc, seed, localOverlay, localOres);
        long population = populationSeed(seed, chunkX << 4, chunkZ << 4);
        int step = ((Enum<?>)oreDecorationStage).ordinal();

        for (int index = 0; index < features.size(); index++) {
            Object supplier = features.get(index);
            Object configured = supplier instanceof Supplier<?> ? ((Supplier<?>)supplier).get() : supplier;
            if (!containsOreFeature(configured, Collections.newSetFromMap(new IdentityHashMap<Object, Boolean>())))
                continue;
            Method place = findPlaceMethod(configured);
            if (place == null) continue;
            Random random = new Random(population + (long)index + 10000L * (long)step);
            place.invoke(configured, reader, chunkGenerator, random, origin);
        }
        synchronized (PlutanaSeedOrePredictor.class) {
            PREDICTED.putAll(localOres);
        }
    }

    private static Method findPlaceMethod(Object configured) {
        if (configured == null) return null;
        for (Method method : configured.getClass().getMethods()) {
            Class<?>[] p = method.getParameterTypes();
            if (method.getName().equals("place") && p.length == 4 &&
                p[0].isAssignableFrom(seedReaderClass) &&
                p[2] == Random.class && p[3].isAssignableFrom(BlockPos.class)) return method;
        }
        for (Class<?> type = configured.getClass(); type != null; type = type.getSuperclass()) {
            for (Method method : type.getDeclaredMethods()) {
                Class<?>[] p = method.getParameterTypes();
                if (method.getName().equals("place") && p.length == 4 &&
                    p[0].isAssignableFrom(seedReaderClass) &&
                    p[2] == Random.class && p[3].isAssignableFrom(BlockPos.class)) {
                    method.setAccessible(true);
                    return method;
                }
            }
        }
        return null;
    }

    private static Object createVirtualSeedReader(final Minecraft mc, final long seed,
        final Map<BlockPos, BlockState> overlay, final Map<BlockPos, BlockState> generated) throws Exception {
        return Proxy.newProxyInstance(seedReaderClass.getClassLoader(), new Class<?>[]{seedReaderClass},
            new InvocationHandler() {
                @Override public Object invoke(Object proxy, Method method, Object[] args) throws Throwable {
                    String name = method.getName();
                    if (name.equals("getSeed")) return Long.valueOf(seed);
                    if (name.equals("getBlockState") && args != null && args.length > 0 && args[0] instanceof BlockPos) {
                        BlockPos pos = (BlockPos)args[0];
                        BlockState cached = overlay.get(pos);
                        if (cached != null) return cached;
                        if (!loaded(mc, pos.getX() >> 4, pos.getZ() >> 4)) return Blocks.AIR.getDefaultState();
                        return mc.world.getBlockState(pos);
                    }
                    if ((name.equals("setBlock") || name.equals("setBlockState") ||
                         name.equals("setBlockAndUpdate")) && args != null && args.length >= 2 &&
                        args[0] instanceof BlockPos && args[1] instanceof BlockState) {
                        BlockPos pos = ((BlockPos)args[0]).toImmutable();
                        BlockState state = (BlockState)args[1];
                        overlay.put(pos, state);
                        if (isOreState(state)) generated.put(pos, state);
                        return Boolean.TRUE;
                    }
                    if ((name.equals("hasChunk") || name.equals("hasChunkAt")) && args != null) {
                        if (args[0] instanceof BlockPos) {
                            BlockPos pos = (BlockPos)args[0];
                            return Boolean.valueOf(loaded(mc, pos.getX() >> 4, pos.getZ() >> 4));
                        }
                        if (args.length >= 2 && args[0] instanceof Integer && args[1] instanceof Integer)
                            return Boolean.valueOf(loaded(mc, ((Integer)args[0]).intValue(), ((Integer)args[1]).intValue()));
                    }
                    if (name.equals("isAreaLoaded") && args != null && args.length >= 2 &&
                        args[0] instanceof BlockPos && args[1] instanceof Integer) {
                        BlockPos pos = (BlockPos)args[0];
                        int range = Math.max(0, ((Integer)args[1]).intValue());
                        int minX = (pos.getX() - range) >> 4, maxX = (pos.getX() + range) >> 4;
                        int minZ = (pos.getZ() - range) >> 4, maxZ = (pos.getZ() + range) >> 4;
                        for (int x = minX; x <= maxX; x++)
                            for (int z = minZ; z <= maxZ; z++)
                                if (!loaded(mc, x, z)) return Boolean.FALSE;
                        return Boolean.TRUE;
                    }
                    if (name.equals("getChunk") && args != null) {
                        int x = Integer.MIN_VALUE, z = Integer.MIN_VALUE;
                        if (args.length >= 2 && args[0] instanceof Integer && args[1] instanceof Integer) {
                            x = ((Integer)args[0]).intValue(); z = ((Integer)args[1]).intValue();
                        } else if (args.length >= 1 && args[0] instanceof BlockPos) {
                            BlockPos pos = (BlockPos)args[0]; x = pos.getX() >> 4; z = pos.getZ() >> 4;
                        }
                        if (x != Integer.MIN_VALUE && loaded(mc, x, z))
                            return mc.world.getChunkProvider().getChunk(x, z, false);
                        return null;
                    }
                    if (name.equals("getBiome") && args != null && args.length > 0 && args[0] instanceof BlockPos)
                        return getBiome(mc, (BlockPos)args[0]);
                    if (name.equals("getFluidState") && args != null && args.length > 0 && args[0] instanceof BlockPos)
                        return ((BlockState)invoke(proxy, findMethod(seedReaderClass, "getBlockState", 1), args)).getFluidState();
                    if (name.equals("isEmptyBlock") && args != null && args.length > 0 && args[0] instanceof BlockPos)
                        return Boolean.valueOf(((BlockState)invoke(proxy, findMethod(seedReaderClass, "getBlockState", 1), args)).isAir());
                    if (name.equals("isStateAtPosition") && args != null && args.length >= 2 &&
                        args[0] instanceof BlockPos && args[1] instanceof java.util.function.Predicate<?>) {
                        BlockState state = (BlockState)invoke(proxy, findMethod(seedReaderClass, "getBlockState", 1), new Object[]{args[0]});
                        return Boolean.valueOf(((java.util.function.Predicate<Object>)args[1]).test(state));
                    }
                    if (name.equals("getMinBuildHeight")) return Integer.valueOf(0);
                    if (name.equals("getMaxBuildHeight")) return Integer.valueOf(256);
                    if (name.equals("getSeaLevel")) return Integer.valueOf(63);
                    if (name.equals("isClientSide")) return Boolean.FALSE;
                    if (name.equals("getBlockEntity")) return null;
                    if (name.equals("equals")) return Boolean.valueOf(proxy == args[0]);
                    if (name.equals("hashCode")) return Integer.valueOf(System.identityHashCode(proxy));
                    if (name.equals("toString")) return "PlutanaVirtualSeedReader";

                    Object delegated = invokeWorld(mc.world, method, args);
                    if (delegated != NO_VALUE) return delegated;
                    return defaultValue(method.getReturnType());
                }
            });
    }

    private static final Object NO_VALUE = new Object();

    private static Method findMethod(Class<?> type, String name, int argumentCount) {
        for (Method method : type.getMethods())
            if (method.getName().equals(name) && method.getParameterTypes().length == argumentCount) return method;
        return null;
    }

    private static Object invokeWorld(Object world, Method requested, Object[] args) {
        for (Class<?> type = world.getClass(); type != null; type = type.getSuperclass()) {
            try {
                Method method = type.getDeclaredMethod(requested.getName(), requested.getParameterTypes());
                method.setAccessible(true);
                return method.invoke(world, args);
            } catch (Throwable ignored) {}
        }
        return NO_VALUE;
    }

    private static Object defaultValue(Class<?> type) {
        if (!type.isPrimitive()) {
            if (type == Optional.class) return Optional.empty();
            if (type == Stream.class) return Stream.empty();
            if (type == List.class || type == Collection.class) return Collections.emptyList();
            if (type == Set.class) return Collections.emptySet();
            if (type == Map.class) return Collections.emptyMap();
            return null;
        }
        if (type == Boolean.TYPE) return Boolean.FALSE;
        if (type == Character.TYPE) return Character.valueOf((char)0);
        if (type == Byte.TYPE) return Byte.valueOf((byte)0);
        if (type == Short.TYPE) return Short.valueOf((short)0);
        if (type == Integer.TYPE) return Integer.valueOf(0);
        if (type == Long.TYPE) return Long.valueOf(0L);
        if (type == Float.TYPE) return Float.valueOf(0.0F);
        if (type == Double.TYPE) return Double.valueOf(0.0D);
        return null;
    }

    private static boolean isOreState(BlockState state) {
        if (state == null) return false;
        Block block = state.getBlock();
        try {
            Class<?> ore = Class.forName("net.minecraft.block.OreBlock");
            if (ore.isInstance(block)) return true;
        } catch (Throwable ignored) {}
        Object id = invokeNoArg(block, "getRegistryName");
        Object path = invokeNoArg(id, "getPath");
        if (path != null) {
            String value = path.toString();
            return value.endsWith("_ore") || value.equals("ancient_debris");
        }
        return block == Blocks.ANCIENT_DEBRIS;
    }
}
'''
path = pkg / "PlutanaSeedOrePredictor.java"
path.write_text(predictor, encoding="utf-8")

# 1.16.5 MCP exposes MinecraftServer#getLevel(World.OVERWORLD), not a
# zero-argument ServerWorld getter. Resolve the registry key and invoke that
# exact API reflectively so integrated worlds always use their real seed.
seed_manager_path = pkg / "PlutanaSeedManager.java"
seed_manager = seed_manager_path.read_text(encoding="utf-8")
seed_anchor = "    private static Long integratedWorldSeed(Object server) {\n        if (server == null) return null;\n"
seed_code = """    private static Long integratedWorldSeed(Object server) {
        if (server == null) return null;
        try {
            Class<?> worldClass = Class.forName("net.minecraft.world.World");
            Field overworldField = worldClass.getDeclaredField("OVERWORLD");
            overworldField.setAccessible(true);
            Object overworldKey = overworldField.get(null);
            for (Class<?> type = server.getClass(); type != null; type = type.getSuperclass()) {
                for (Method method : type.getDeclaredMethods()) {
                    if (method.getParameterTypes().length != 1 ||
                        !method.getReturnType().getSimpleName().equals("ServerWorld") ||
                        !method.getParameterTypes()[0].isInstance(overworldKey)) continue;
                    method.setAccessible(true);
                    Object world = method.invoke(server, overworldKey);
                    Long seed = seedFromObject(world);
                    if (seed != null) return seed;
                }
            }
        } catch (Throwable ignored) {}
"""
if seed_anchor not in seed_manager:
    raise SystemExit("IntegratedServer#getLevel seed anchor missing")
seed_manager = seed_manager.replace(seed_anchor, seed_code, 1)
seed_manager_path.write_text(seed_manager, encoding="utf-8")

# Connect predictor execution to the actual render pass, after the seed has
# been acquired but before X-ray draws its cached positions.
marker = "  PlutanaSeedManager.update(mc);"
if marker not in hooks:
    raise SystemExit("Could not find the seed manager render hook")
if "PlutanaSeedOrePredictor.tick(mc);" not in hooks:
    hooks = hooks.replace(marker, marker + "\n  if(PlutanaSettings.antiXrayEnabled && PlutanaSeedManager.hasSeed()) PlutanaSeedOrePredictor.tick(mc);", 1)

# Allow predicted-only results to render even when the actual block scan has
# no visible ores (e.g. a server replaces ore blocks with stone).
old_guard = 'if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||camera==null||ESP_BLOCK_CACHE.isEmpty())return;'
new_guard = 'if(!(PlutanaSettings.xrayEnabled||PlutanaSettings.antiXrayEnabled)||mc==null||mc.world==null||camera==null||(ESP_BLOCK_CACHE.isEmpty()&&PlutanaSeedOrePredictor.predictedCount()==0))return;'
if old_guard not in hooks:
    raise SystemExit("Could not find X-ray render early-return guard")
hooks = hooks.replace(old_guard, new_guard, 1)

finish = '  buffers.finish(lines);\n  RenderSystem.depthMask(true);RenderSystem.depthFunc(GL11.GL_LEQUAL);RenderSystem.enableDepthTest();RenderSystem.enableCull();RenderSystem.lineWidth(1.0F);'
prediction_draw = '''  if(PlutanaSettings.antiXrayEnabled && PlutanaSeedManager.hasSeed()){
   for(java.util.Map.Entry<BlockPos,net.minecraft.block.BlockState> entry:PlutanaSeedOrePredictor.predictedBlocks().entrySet()){
    BlockPos pos=entry.getKey();
    if(mc.world.getChunkProvider().getChunk(pos.getX() >> 4, pos.getZ() >> 4, false)==null)continue;
    net.minecraft.block.BlockState actual=mc.world.getBlockState(pos);
    if(isOreBlock(actual.getBlock()))continue;
    net.minecraft.block.BlockState predicted=entry.getValue();
    net.minecraft.util.math.shapes.VoxelShape shape=predicted.getShape(mc.world,pos);
    if(shape==null||shape.isEmpty())continue;
    net.minecraft.util.math.AxisAlignedBB local=shape.getBoundingBox();
    net.minecraft.util.math.AxisAlignedBB box=local.offset(pos.getX()-view.x,pos.getY()-view.y,pos.getZ()-view.z).grow(0.0125D);
    int color=oreColor(predicted.getBlock());
    drawBox(matrices,vb,box,((color>>16)&255)/255.0F,((color>>8)&255)/255.0F,(color&255)/255.0F);
   }
  }
'''
if "PlutanaSeedOrePredictor.predictedBlocks().entrySet()" not in hooks:
    if finish not in hooks:
        raise SystemExit("Could not find X-ray render batch finish anchor")
    hooks = hooks.replace(finish, prediction_draw + finish, 1)

hooks_path.write_text(hooks, encoding="utf-8")
print("Installed seed-driven configured-feature ore prediction and through-wall predicted-ore rendering.")
