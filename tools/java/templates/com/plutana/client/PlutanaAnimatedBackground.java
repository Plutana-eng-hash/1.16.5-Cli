package com.plutana.client;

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
