#!/usr/bin/env python3
"""Install the shared PNG-frame animated background for loading and title screens."""
from pathlib import Path

ROOT = Path("src/main/java")
pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)

animated = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.ResourceLocation;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.NativeImage;
import java.io.InputStream;

/** Shared 111-frame PNG animation used by the title and loading screens. */
public final class PlutanaAnimatedBackground {
    private static final int FRAME_COUNT = 111;
    private static final long FRAME_NANOS = 30000000L;
    private static final ResourceLocation[] FRAMES = new ResourceLocation[FRAME_COUNT];
    private static int TEXTURE_WIDTH = 0;
    private static int TEXTURE_HEIGHT = 0;
    private static boolean attempted = false;
    private PlutanaAnimatedBackground() {}

    private static synchronized void load(Minecraft mc) {
        if (attempted) return;
        attempted = true;
        for (int i = 0; i < FRAME_COUNT; i++) {
            String name = String.format(java.util.Locale.ROOT, "/assets/plutana_client/textures/gui/background_frames/frame_%03d.png", i);
            try (InputStream in = PlutanaAnimatedBackground.class.getResourceAsStream(name)) {
                if (in == null) throw new java.io.IOException("Missing animation frame " + name);
                NativeImage image = NativeImage.read(in);
                if (i == 0) {
                    TEXTURE_WIDTH = image.getWidth();
                    TEXTURE_HEIGHT = image.getHeight();
                } else if (image.getWidth() != TEXTURE_WIDTH || image.getHeight() != TEXTURE_HEIGHT) {
                    image.close();
                    throw new java.io.IOException("Background frame dimensions do not match frame_000.png");
                }
                ResourceLocation id = new ResourceLocation("plutana_client", "textures/gui/background_frames/frame_" + String.format(java.util.Locale.ROOT, "%03d", i));
                mc.getTextureManager().loadTexture(id, new DynamicTexture(image));
                FRAMES[i] = id;
            } catch (Throwable failure) {
                for (int j = 0; j < i; j++) FRAMES[j] = null;
                return;
            }
        }
    }

    public static void render(Minecraft mc, MatrixStack matrices, int width, int height) {
        if (mc == null || mc.getTextureManager() == null) return;
        load(mc);
        int frame = (int)((System.nanoTime() / FRAME_NANOS) % FRAME_COUNT);
        ResourceLocation texture = FRAMES[frame];
        if (texture == null) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050709);
            return;
        }
        // Opaque dark backing prevents transparent pixels in a frame from
        // exposing Minecraft's white framebuffer/title-screen clear color.
        AbstractGui.fill(matrices, 0, 0, width, height, 0xFF080808);
        mc.getTextureManager().bindTexture(texture);
        AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F,
            TEXTURE_WIDTH, TEXTURE_HEIGHT, TEXTURE_WIDTH, TEXTURE_HEIGHT);
    }
}
'''
(pkg / "PlutanaAnimatedBackground.java").write_text(animated, encoding="utf-8")

java = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;

/** Animated PNG loading background with a minimal white progress bar. */
public final class PlutanaLoadingScreen {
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
        PlutanaAnimatedBackground.render(mc, matrices, width, height);
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * progress)));
        if (filled > 0) AbstractGui.fill(matrices, left, top, left + filled, top + 3, 0xFFFFFFFF);
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed minimal forest loading background and white progress bar")
