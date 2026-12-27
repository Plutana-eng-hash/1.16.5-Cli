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

/** Minimal loading screen: existing forest background and a white progress bar only. */
public final class PlutanaLoadingScreen {
    private PlutanaLoadingScreen() {}

    /** Read the smoothed progress field without depending on its mapped name. */
    public static float progressFromScreen(Object screen) {
        if (screen == null) return 0.0F;
        float value = 0.0F;
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                if (field.getType() != Float.TYPE) continue;
                try {
                    field.setAccessible(true);
                    float candidate = field.getFloat(screen);
                    if (!Float.isNaN(candidate) && !Float.isInfinite(candidate)) {
                        value = Math.max(value, candidate);
                    }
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

        // Preserve the existing forest image as the full-screen background.
        try {
            mc.getTextureManager().bindTexture(new net.minecraft.util.ResourceLocation(
                "plutana_client", "textures/gui/loading_forest.png"));
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 736, 414, 736, 414);
        } catch (Throwable missingTexture) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF050907);
        }

        // Draw only the growing white bar. There is no track, panel, tint, or label.
        int barWidth = Math.min(240, Math.max(120, width - 48));
        int left = (width - barWidth) / 2;
        int top = Math.max(8, height - 28);
        int filled = Math.max(0, Math.min(barWidth, Math.round(barWidth * progress)));
        if (filled > 0) {
            AbstractGui.fill(matrices, left, top, left + filled, top + 3, 0xFFFFFFFF);
        }
    }
}
'''
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed minimal forest loading background and white progress bar")
