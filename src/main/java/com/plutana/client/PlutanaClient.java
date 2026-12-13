package com.plutana.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.options.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

public final class PlutanaClient implements ClientModInitializer {
    private static KeyBinding toggleHud;
    private static boolean hudEnabled = true;

    @Override
    public void onInitializeClient() {
        toggleHud = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.plutana_client.toggle_hud",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_F8,
                "category.plutana_client"
        ));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (toggleHud.wasPressed()) {
                hudEnabled = !hudEnabled;
            }
        });

        HudRenderCallback.EVENT.register((matrices, tickDelta) -> {
            if (!hudEnabled) {
                return;
            }

            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null || client.options.hudHidden) {
                return;
            }

            Runtime runtime = Runtime.getRuntime();
            long usedMiB = (runtime.totalMemory() - runtime.freeMemory()) / (1024L * 1024L);
            long maxMiB = runtime.maxMemory() / (1024L * 1024L);

            String line1 = "Plutana Client  |  " + client.getCurrentFps() + " FPS";
            String line2 = "Memory: " + usedMiB + " / " + maxMiB + " MB";

            client.textRenderer.drawWithShadow(matrices, line1, 6.0F, 6.0F, 0xFFFFFF);
            client.textRenderer.drawWithShadow(matrices, line2, 6.0F, 18.0F, 0xB8D8FF);
        });
    }
}
