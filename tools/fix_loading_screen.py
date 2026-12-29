#!/usr/bin/env python3
"""Install the forest loading screen with live task progress and a compact percentage."""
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

/** Minimal loading screen: existing forest background, live progress bar, and percentage. */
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

    /** Read the live IAsyncReloader task, not a stale UI-side progress copy. */
    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        try {
            Class<?> type = screen.getClass();
            java.lang.reflect.Field reloadField = null;
            while (type != null && reloadField == null) {
                try { reloadField = type.getDeclaredField("reload"); }
                catch (NoSuchFieldException ignored) { type = type.getSuperclass(); }
            }
            if (reloadField == null) return 0.0F;
            reloadField.setAccessible(true);
            Object reload = reloadField.get(screen);
            if (reload == null) return 0.0F;
            java.lang.reflect.Method method = reload.getClass().getMethod("getActualProgress");
            method.setAccessible(true);
            Object value = method.invoke(reload);
            if (!(value instanceof Float)) return 0.0F;
            float progress = ((Float)value).floatValue();
            if (Float.isNaN(progress) || Float.isInfinite(progress)) return 0.0F;
            return Math.max(0.0F, Math.min(1.0F, progress));
        } catch (Throwable unavailable) {
            // Fallback to the smoothed progress value maintained by vanilla.
            for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
                try {
                    java.lang.reflect.Field field = type.getDeclaredField("currentProgress");
                    field.setAccessible(true);
                    float progress = field.getFloat(screen);
                    if (!Float.isNaN(progress) && !Float.isInfinite(progress))
                        return Math.max(0.0F, Math.min(1.0F, progress));
                    return 0.0F;
                } catch (NoSuchFieldException ignored) {
                    // Search superclass.
                } catch (Throwable ignored) { return 0.0F; }
            }
            return 0.0F;
        }
    }

    /** Draw percentage with fixed pixel glyphs, independent of font atlas glyph coverage. */
    private static void drawPercent(MatrixStack matrices, int x, int y, int value) {
        String text = Math.max(0, Math.min(100, value)) + "%";
        int cursor = x;
        for (int i = 0; i < text.length(); i++) {
            char ch = text.charAt(i);
            int[] rows;
            switch (ch) {
                case '0': rows = new int[]{7,5,5,5,7}; break;
                case '1': rows = new int[]{2,6,2,2,7}; break;
                case '2': rows = new int[]{7,1,7,4,7}; break;
                case '3': rows = new int[]{7,1,7,1,7}; break;
                case '4': rows = new int[]{5,5,7,1,1}; break;
                case '5': rows = new int[]{7,4,7,1,7}; break;
                case '6': rows = new int[]{7,4,7,5,7}; break;
                case '7': rows = new int[]{7,1,1,1,1}; break;
                case '8': rows = new int[]{7,5,7,5,7}; break;
                case '9': rows = new int[]{7,5,7,1,7}; break;
                case '%': rows = new int[]{5,1,2,4,5}; break;
                default: rows = new int[]{0,0,0,0,0};
            }
            for (int row = 0; row < 5; row++)
                for (int col = 0; col < 3; col++)
                    if ((rows[row] & (1 << (2 - col))) != 0)
                        AbstractGui.fill(matrices, cursor + col * 2, y + row * 2,
                                cursor + col * 2 + 2, y + row * 2 + 2, 0xFFFFFFFF);
            cursor += 8;
        }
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
        int barWidth = Math.min(240, Math.max(120, width - 64));
        int left = (width - barWidth - 30) / 2;
        int top = Math.max(8, height - 30);
        float safeProgress = Float.isNaN(progress) || Float.isInfinite(progress)
                ? 0.0F : Math.max(0.0F, Math.min(1.0F, progress));
        // Keep a visible track at 0%; use the task's live progress for the fill.
        AbstractGui.fill(matrices, left, top, left + barWidth, top + 4, 0x88000000);
        AbstractGui.fill(matrices, left, top, left + barWidth, top + 1, 0x55FFFFFF);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * safeProgress)));
        if (filled > 0) AbstractGui.fill(matrices, left, top, left + filled, top + 4, 0xFFFFFFFF);
        drawPercent(matrices, left + barWidth + 7, top - 4, Math.round(safeProgress * 100.0F));
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed minimal forest loading background and white progress bar")
