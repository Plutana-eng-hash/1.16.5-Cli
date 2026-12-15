#!/usr/bin/env python3
"""Replace the loading overlay with resource-safe bitmap rendering."""
from pathlib import Path

ROOT = Path("src/main/java")
pkg = ROOT / "com" / "plutana" / "client"
pkg.mkdir(parents=True, exist_ok=True)

glyphs = {
"A":"010101101111101", "B":"110101110101110", "C":"011100100100011",
"D":"110101101101110", "E":"111100110100111", "F":"111100110100100",
"G":"011100101101011", "H":"101101111101101", "I":"111010010010111",
"J":"001001001101010", "K":"101101110101101", "L":"100100100100111",
"M":"101111111101101", "N":"101111111111101", "O":"010101101101010",
"P":"110101110100100", "Q":"010101101111011", "R":"110101110101101",
"S":"011100010001110", "T":"111010010010010", "U":"101101101101111",
"V":"101101101101010", "W":"101101111111101", "X":"101101010101101",
"Y":"101101010010010", "Z":"111001010100111",
"0":"111101101101111", "1":"010110010010111", "2":"110001010100111",
"3":"110001010001110", "4":"101101111001001", "5":"111100110001110",
"6":"011100110101010", "7":"111001010010010", "8":"010101010101010",
"9":"010101011001110", ":":"000010000010000", ".":"000000000000010",
"-":"000000111000000", "/":"001001010100100", "%":"101001010010101",
" ":"000000000000000"
}
cases = "\n".join('            case \'%s\': return "%s";' % (k, v) for k,v in glyphs.items())
java = r'''package com.plutana.client;

import com.mojang.blaze3d.matrix.MatrixStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.AbstractGui;
import net.minecraft.util.ResourceLocation;
import java.io.IOException;
import java.io.InputStream;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.TextureManager;
import net.minecraft.client.renderer.texture.NativeImage;

/** Resource-safe loading overlay. Its text uses a tiny built-in bitmap font,
 * so it remains readable while Minecraft is rebuilding its normal font atlas. */
public final class PlutanaLoadingScreen {
    private static final int PURPLE = 0xFFB56BEE;
    private static final ResourceLocation FOREST =
            new ResourceLocation("plutana_client", "textures/gui/loading_forest.png");
    private static boolean forestAttempted = false;
    private PlutanaLoadingScreen() {}

    public static float progress(Object screen) {
        if (screen == null) return 0.0F;

        // Prefer the live asynchronous reload task. ResourceLoadProgressGui's
        // currentProgress is only a smoothed display value and can remain at
        // zero during early reload frames; IAsyncReloader is the real source.
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                try {
                    field.setAccessible(true);
                    Object value = field.get(screen);
                    if (value == null) continue;
                    for (Class<?> valueType = value.getClass(); valueType != null; valueType = valueType.getSuperclass()) {
                        for (java.lang.reflect.Method method : valueType.getDeclaredMethods()) {
                            if ("getActualProgress".equals(method.getName()) && method.getParameterTypes().length == 0) {
                                method.setAccessible(true);
                                Object result = method.invoke(value);
                                if (result instanceof Number) {
                                    return Math.max(0.0F, Math.min(1.0F, ((Number) result).floatValue()));
                                }
                            }
                        }
                    }
                    for (java.lang.reflect.Method method : value.getClass().getMethods()) {
                        if ("getActualProgress".equals(method.getName()) && method.getParameterTypes().length == 0) {
                            Object result = method.invoke(value);
                            if (result instanceof Number) {
                                return Math.max(0.0F, Math.min(1.0F, ((Number) result).floatValue()));
                            }
                        }
                    }
                } catch (Throwable ignored) {}
            }
        }

        // Fallback to Minecraft's own smoothed progress field only when the
        // asynchronous reload task does not expose its progress.
        for (Class<?> type = screen.getClass(); type != null; type = type.getSuperclass()) {
            try {
                java.lang.reflect.Field field = type.getDeclaredField("currentProgress");
                field.setAccessible(true);
                Object value = field.get(screen);
                if (value instanceof Number) {
                    return Math.max(0.0F, Math.min(1.0F, ((Number) value).floatValue()));
                }
            } catch (Throwable ignored) {}
        }
        return 0.0F;
    }

    private static void ensureForestTexture(Minecraft mc) {
        if (forestAttempted) return;
        forestAttempted = true;
        try (InputStream stream = PlutanaLoadingScreen.class.getResourceAsStream(
                "/assets/plutana_client/textures/gui/loading_forest.png")) {
            if (stream == null) throw new IOException("Bundled loading_forest.png is missing");
            NativeImage image = NativeImage.read(stream);
            mc.getTextureManager().loadTexture(FOREST, new DynamicTexture(image));
        } catch (Throwable ignored) {
            // Rendering below keeps a dark fallback if the bundled image cannot load.
        }
    }

    private static String glyph(char c) {
        switch (Character.toUpperCase(c)) {
__CASES__
            default: return "000000000000000";
        }
    }

    private static void drawText(MatrixStack m, String text, int x, int y, int scale, int color) {
        int cursor = x;
        for (int n = 0; n < text.length(); n++) {
            String bits = glyph(text.charAt(n));
            for (int row = 0; row < 5; row++) {
                for (int col = 0; col < 3; col++) {
                    if (bits.charAt(row * 3 + col) == '1') {
                        AbstractGui.fill(m, cursor + col * scale, y + row * scale,
                                cursor + (col + 1) * scale, y + (row + 1) * scale, color);
                    }
                }
            }
            cursor += 4 * scale;
        }
    }

    public static void render(MatrixStack matrices, float progress) {
        Minecraft mc = Minecraft.getInstance();
        if (mc == null || mc.getMainWindow() == null) return;
        int width = mc.getMainWindow().getScaledWidth();
        int height = mc.getMainWindow().getScaledHeight();
        int panelWidth = Math.min(440, Math.max(240, width - 24));
        int panelHeight = 116;
        int left = (width - panelWidth) / 2;
        int top = (height - panelHeight) / 2;
        int percent = Math.max(0, Math.min(100, Math.round(progress * 100.0F)));

        // Never bind a missing texture: Minecraft's magenta missing-texture
        // sprite was causing the large purple rectangles in the previous screen.
        boolean forestLoaded = false;
        try {
            ensureForestTexture(mc);
            mc.getTextureManager().bindTexture(FOREST);
            // The checked-in PNG is 736 x 414, not 512 x 288.
            AbstractGui.blit(matrices, 0, 0, width, height, 0.0F, 0.0F, 736, 414, 736, 414);
            forestLoaded = true;
        } catch (Throwable ignored) {}
        if (!forestLoaded) {
            AbstractGui.fill(matrices, 0, 0, width, height, 0xFF080D12);
            for (int i = 0; i < 8; i++) {
                int shade = 10 + i * 2;
                int color = 0xFF000000 | (shade << 16) | ((shade + 9) << 8) | (shade + 5);
                int bandTop = height * i / 8;
                AbstractGui.fill(matrices, 0, bandTop, width, height * (i + 1) / 8, color);
            }
        }
        AbstractGui.fill(matrices, 0, 0, width, height, 0x5503080D);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + panelHeight, 0xFF101820);
        AbstractGui.fill(matrices, left, top, left + panelWidth, top + 3, PURPLE);
        AbstractGui.fill(matrices, left + 20, top + 22, left + 24, top + 51, PURPLE);
        drawText(matrices, "PLUTANA CLIENT", left + 36, top + 15, 2, 0xFFFFFFFF);
        drawText(matrices, "MINECRAFT 1.16.5", left + 36, top + 32, 1, 0xFFBFA4D9);
        drawText(matrices, "LOADING RESOURCES", left + 20, top + 53, 1, 0xFFE0E5ED);

        int barLeft = left + 20;
        int barRight = left + panelWidth - 20;
        int barTop = top + 77;
        AbstractGui.fill(matrices, barLeft, barTop, barRight, barTop + 7, 0xFF303744);
        int filled = (barRight - barLeft) * percent / 100;
        if (filled > 0) AbstractGui.fill(matrices, barLeft, barTop, barLeft + filled, barTop + 7, PURPLE);
        drawText(matrices, percent + "%", barRight - 18, top + 94, 1, 0xFFFFFFFF);
    }
}
'''
java = java.replace("__CASES__", cases)
(pkg / "PlutanaLoadingScreen.java").write_text(java, encoding="utf-8")
print("Installed resource-safe bitmap loading overlay")
