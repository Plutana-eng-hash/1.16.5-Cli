#!/usr/bin/env python3
"""Install a reliable atlas-backed animated loading screen with no text panel."""
from pathlib import Path

ROOT = Path("src/main/java")
pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)

java = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.ResourceLocation;

/** Atlas-backed animated loading screen. Uses the normal resource manager (no dynamic GL texture). */
public final class PlutanaLoadingScreen {
    private static final ResourceLocation ATLAS =
        new ResourceLocation("plutana_client", "textures/gui/loading_background_atlas.png");
    private static final ResourceLocation FALLBACK =
        new ResourceLocation("plutana_client", "textures/gui/loading_forest.png");
    private static final int FRAME_WIDTH = 384, FRAME_HEIGHT = 192;
    private static final int COLUMNS = 6, ROWS = 19, FRAME_COUNT = 111;
    private static final int ATLAS_WIDTH = FRAME_WIDTH * COLUMNS;
    private static final int ATLAS_HEIGHT = FRAME_HEIGHT * ROWS;
    private static final long FRAME_NANOS = 30000000L;
    private static long animationStart;

    private PlutanaLoadingScreen() {}

    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        float value = 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                if (field.getType() != Float.TYPE) continue;
                try {
                    field.setAccessible(true);
                    float candidate = field.getFloat(screen);
                    if (!Float.isNaN(candidate) && !Float.isInfinite(candidate))
                        value = Math.max(value, candidate);
                } catch (Throwable ignored) {}
            }
        }
        return Math.max(0.0F, Math.min(1.0F, value));
    }

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();
        boolean drawn = false;
        try {
            // Bind the packaged PNG through Minecraft's resource manager. This avoids
            // the unregistered DynamicTexture path that could leave a black screen.
            mc.getTextureManager().bindTexture(ATLAS);
            if (animationStart == 0L) animationStart = System.nanoTime();
            int frame = (int)(((System.nanoTime() - animationStart) / FRAME_NANOS) % FRAME_COUNT);
            int u = (frame % COLUMNS) * FRAME_WIDTH;
            int v = (frame / COLUMNS) * FRAME_HEIGHT;
            AbstractGui.blit(matrices, 0, 0, width, height, (float)u, (float)v,
                FRAME_WIDTH, FRAME_HEIGHT, ATLAS_WIDTH, ATLAS_HEIGHT);
            drawn = true;
        } catch (Throwable atlasFailure) {
            System.err.println("[Plutana] Loading atlas unavailable: " + atlasFailure);
        }
        if (!drawn) {
            try {
                mc.getTextureManager().bindTexture(FALLBACK);
                AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 512, 288, 512, 288);
            } catch (Throwable fallbackFailure) {
                AbstractGui.fill(matrices, 0, 0, width, height, 0xFF08060D);
            }
        }

        // No text backdrop, panel, progress track, tint, or extra labels.
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * progress)));
        if (filled > 0) AbstractGui.fill(matrices, left, top, left + filled, top + 3, 0xFFFFFFFF);
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed resource-manager animated loading background with safe visible fallback.")
