#!/usr/bin/env python3
"""Install the animated Background.gif loading screen with no text panel or backdrop."""
from pathlib import Path

ROOT = Path("src/main/java")
pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)

java = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.ResourceLocation;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.NativeImage;
import java.io.InputStream;
import java.io.IOException;

/** Full-screen animated Background.gif atlas; only the progress fill is drawn over it. */
public final class PlutanaLoadingScreen {
    private static final ResourceLocation ATLAS =
            new ResourceLocation("plutana_client", "textures/gui/loading_background_atlas.png");
    private static final int FRAME_WIDTH = 384;
    private static final int FRAME_HEIGHT = 192;
    private static final int COLUMNS = 6;
    private static final int FRAME_COUNT = 111;
    private static final long FRAME_NANOS = 30000000L;
    private static DynamicTexture texture;
    private static int atlasWidth, atlasHeight;
    private static long animationStart = 0L;

    private PlutanaLoadingScreen() {}

    private static void ensureAtlas(Minecraft mc) {
        if (texture != null) return;
        try (InputStream stream = PlutanaLoadingScreen.class.getResourceAsStream(
                "/assets/plutana_client/textures/gui/loading_background_atlas.png")) {
            if (stream == null) throw new IOException("Background.gif atlas is missing");
            NativeImage image = NativeImage.read(stream);
            atlasWidth = image.getWidth();
            atlasHeight = image.getHeight();
            if (atlasWidth != FRAME_WIDTH * COLUMNS ||
                atlasHeight != FRAME_HEIGHT * ((FRAME_COUNT + COLUMNS - 1) / COLUMNS)) {
                image.close();
                throw new IOException("Background.gif atlas dimensions do not match its frame layout");
            }
            texture = new DynamicTexture(image);
            mc.getTextureManager().loadTexture(ATLAS, texture);
            animationStart = System.nanoTime();
        } catch (Throwable failure) {
            texture = null;
        }
    }

    private static void renderFallback(Minecraft mc, MatrixStack matrices, int width, int height) {
        try {
            ResourceLocation fallback = new ResourceLocation("plutana_client", "textures/gui/loading_forest.png");
            mc.getTextureManager().bindTexture(fallback);
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 512, 288, 512, 288);
        } catch (Throwable ignored) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF09070E);
        }
    }

    /** Read Minecraft's smoothed progress without depending on mapped field names. */
    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        float value = 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                if (field.getType() != Float.TYPE) continue;
                try {
                    field.setAccessible(true);
                    float candidate = field.getFloat(screen);
                    if (!Float.isNaN(candidate) && !Float.isInfinite(candidate)) value = Math.max(value, candidate);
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
        try {
            ensureAtlas(mc);
            if (texture != null) {
                long elapsed = Math.max(0L, System.nanoTime() - animationStart);
                int frame = (int)((elapsed / FRAME_NANOS) % FRAME_COUNT);
                int u = (frame % COLUMNS) * FRAME_WIDTH;
                int v = (frame / COLUMNS) * FRAME_HEIGHT;
                mc.getTextureManager().bindTexture(ATLAS);
                AbstractGui.blit(matrices, 0, 0, width, height, (float)u, (float)v,
                    FRAME_WIDTH, FRAME_HEIGHT, atlasWidth, atlasHeight);
            } else {
                renderFallback(mc, matrices, width, height);
            }
        } catch (Throwable missingTexture) {
            renderFallback(mc, matrices, width, height);
        }

        // No text backing, panel, progress track, tint, or extra labels.
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * progress)));
        if (filled > 0) AbstractGui.fill(matrices, left, top, left + filled, top + 3, 0xFFFFFFFF);
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed animated Background.gif loading screen with no text background.")
