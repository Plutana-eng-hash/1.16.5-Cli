#!/usr/bin/env python3
"""Install the minimal forest-background loading screen with a plain white progress bar."""
from pathlib import Path

ROOT = Path("src/main/java")
pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)

java = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.ResourceLocation;
import java.io.InputStream;
import java.io.IOException;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.NativeImage;

/** Minimal loading screen: existing forest background and a white progress bar only. */
public final class PlutanaLoadingScreen {
    private static final ResourceLocation FOREST =
            new ResourceLocation("plutana_client", "textures/gui/loading_forest.png");
    private static boolean forestAttempted = false;
    private PlutanaLoadingScreen() {}

    /** Load the bundled artwork directly so it remains available during resource reload. */
    private static void ensureForestTexture(Minecraft mc) {
        if (forestAttempted) return;
        forestAttempted = true;
        try (InputStream stream = PlutanaLoadingScreen.class.getResourceAsStream(
                "/assets/plutana_client/textures/gui/loading_forest.png")) {
            if (stream == null) throw new IOException("Bundled loading_forest.png is missing");
            NativeImage image = NativeImage.read(stream);
            mc.getTextureManager().loadTexture(FOREST, new DynamicTexture(image));
        } catch (Throwable ignored) {
            // Keep the fallback if the packaged background cannot be read.
        }
    }

    /** Read Minecraft 1.16.5's actual smoothed reload progress field. */
    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            try {
                java.lang.reflect.Field field = type.getDeclaredField("currentProgress");
                if (field.getType() != Float.TYPE) return 0.0F;
                field.setAccessible(true);
                float progress = field.getFloat(screen);
                if (Float.isNaN(progress) || Float.isInfinite(progress)) return 0.0F;
                return Math.max(0.0F, Math.min(1.0F, progress));
            } catch (NoSuchFieldException ignored) {
                // Check the superclass.
            } catch (Throwable inaccessible) {
                return 0.0F;
            }
        }
        return 0.0F;
    }

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();

        // Preserve the existing forest image as the full-screen background.
        try {
            ensureForestTexture(mc);
            mc.getTextureManager().bindTexture(FOREST);
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 736, 414, 736, 414);
        } catch (Throwable missingTexture) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050907);
        }

        // A restrained dark track and white fill make startup progress immediately legible.
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        // Keep the bar visible from the first loading frame, even while progress is 0%.
        AbstractGui.fill(matrices, left, top, left + barWidth, top + 3, 0x66FFFFFF);
        int filled = Math.max(2, Math.min(barWidth, Math.round(barWidth * progress)));
        AbstractGui.fill(matrices, left, top, left + filled, top + 3, 0xFFFFFFFF);
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed minimal forest loading background and white progress bar")
