package com.plutana.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
import net.minecraft.client.gui.screen.GameMenuScreen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.LiteralText;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.options.KeyBinding;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import org.lwjgl.glfw.GLFW;

public final class PlutanaClient implements ClientModInitializer {
    private static KeyBinding toggleHud;
    private static KeyBinding openSettings;
    private static boolean hudEnabled = true;

    @Override
    public void onInitializeClient() {
        ClientSettings.load();

        toggleHud = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.plutana_client.toggle_hud",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_F8,
                "category.plutana_client"
        ));
        openSettings = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.plutana_client.open_settings",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_RIGHT_SHIFT,
                "category.plutana_client"
        ));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (toggleHud.wasPressed()) hudEnabled = !hudEnabled;
            while (openSettings.wasPressed()) {
                if (client.currentScreen == null) client.openScreen(new CustomizationScreen());
                else if (client.currentScreen instanceof CustomizationScreen) client.openScreen(null);
            }
        });

        HudRenderCallback.EVENT.register((matrices, tickDelta) -> {
            MinecraftClient client = MinecraftClient.getInstance();
            if (!hudEnabled || client.player == null || client.options.hudHidden) return;

            Runtime runtime = Runtime.getRuntime();
            long usedMiB = (runtime.totalMemory() - runtime.freeMemory()) / (1024L * 1024L);
            long maxMiB = runtime.maxMemory() / (1024L * 1024L);
            int y = 7;
            if (ClientSettings.showFps) {
                drawHudLine(matrices, client, "Plutana  |  " + client.getCurrentFps() + " FPS", 0xFFFFFFFF, y);
                y += 13;
            }
            if (ClientSettings.showMemory) {
                drawHudLine(matrices, client, "Memory  " + usedMiB + " / " + maxMiB + " MB", 0xFFB8D8FF, y);
                y += 13;
            }
            if (ClientSettings.showCoordinates && client.crosshairTarget instanceof BlockHitResult) {
                BlockHitResult hit = (BlockHitResult) client.crosshairTarget;
                if (hit.getType() == HitResult.Type.BLOCK) {
                    String coords = "Block  " + hit.getBlockPos().getX() + "  " + hit.getBlockPos().getY() + "  " + hit.getBlockPos().getZ();
                    drawHudLine(matrices, client, coords, 0xFFE4EAF2, y);
                }
            }
            if (ClientSettings.crosshairDot) {
                int cx = client.getWindow().getScaledWidth() / 2;
                int cy = client.getWindow().getScaledHeight() / 2;
                fill(matrices, cx - 1, cy - 1, cx + 2, cy + 2, 0xFFFFFFFF);
            }
        });

        ScreenEvents.AFTER_INIT.register((client, screen, scaledWidth, scaledHeight) -> {
            if (screen instanceof GameMenuScreen) {
                int x = scaledWidth / 2 + 104;
                int y = scaledHeight / 4 + 96;
                Screens.getButtons(screen).add(new ButtonWidget(x, y, 96, 20, new LiteralText("Plutana"),
                        button -> client.openScreen(new CustomizationScreen())));
            }
        });

        WorldRenderEvents.LAST.register(context -> {
            MinecraftClient client = MinecraftClient.getInstance();
            if (!ClientSettings.blockOutlineEnabled || client.player == null || client.world == null) return;
            if (!(client.crosshairTarget instanceof BlockHitResult)) return;
            BlockHitResult hit = (BlockHitResult) client.crosshairTarget;
            if (hit.getType() != HitResult.Type.BLOCK || context.matrixStack() == null || context.consumers() == null) return;

            int[] rgb = ClientSettings.outlineRgb();
            Vec3d camera = context.camera().getPos();
            MatrixStack matrices = context.matrixStack();
            matrices.push();
            matrices.translate(-camera.x, -camera.y, -camera.z);
            VertexConsumer lines = context.consumers().getBuffer(RenderLayer.getLines());
            WorldRenderer.drawBox(matrices, lines, new Box(hit.getBlockPos()).expand(0.002D),
                    rgb[0] / 255.0F, rgb[1] / 255.0F, rgb[2] / 255.0F, 1.0F);
            matrices.pop();
        });
    }

    private static void drawHudLine(MatrixStack matrices, MinecraftClient client, String text, int color, int y) {
        if (ClientSettings.hudBackground) {
            fill(matrices, 4, y - 2, 8 + client.textRenderer.getWidth(text), y + 10, 0x990D121A);
        }
        client.textRenderer.drawWithShadow(matrices, text, 6.0F, (float) y, color);
    }

    private static void fill(MatrixStack matrices, int left, int top, int right, int bottom, int color) {
        net.minecraft.client.gui.DrawableHelper.fill(matrices, left, top, right, bottom, color);
    }
}
