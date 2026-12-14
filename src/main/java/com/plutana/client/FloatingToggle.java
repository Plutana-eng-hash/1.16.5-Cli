package com.plutana.client;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawableHelper;
import net.minecraft.client.util.math.MatrixStack;
import org.lwjgl.BufferUtils;
import org.lwjgl.glfw.GLFW;

import java.nio.DoubleBuffer;

/** Small purple in-game launcher button. It can be dragged and toggles the menu. */
public final class FloatingToggle {
    private static int x = 12;
    private static int y = 72;
    private static final int SIZE = 22;
    private static boolean wasDown;
    private static boolean dragging;
    private static boolean moved;
    private static int grabX;
    private static int grabY;

    private FloatingToggle() { }

    public static void renderHud(MatrixStack matrices, MinecraftClient client) {
        if (client == null || client.getWindow() == null || client.currentScreen != null) return;
        draw(matrices);
        pollMouse(client);
    }

    public static void render(MatrixStack matrices) {
        draw(matrices);
    }

    private static void draw(MatrixStack matrices) {
        RenderSystem.disableTexture();
        DrawableHelper.fill(matrices, x - 1, y - 1, x + SIZE + 1, y + SIZE + 1, 0xB9000000);
        DrawableHelper.fill(matrices, x, y, x + SIZE, y + SIZE, 0xFF873BCE);
        DrawableHelper.fill(matrices, x + 4, y + 4, x + 18, y + 18, 0xFFB77AF0);
        DrawableHelper.fill(matrices, x + 7, y + 7, x + 15, y + 15, 0xFF7130B4);
        DrawableHelper.fill(matrices, x + 9, y + 5, x + 13, y + 17, 0xFFFFFFFF);
        DrawableHelper.fill(matrices, x + 5, y + 9, x + 17, y + 13, 0xFFFFFFFF);
        RenderSystem.enableTexture();
    }

    private static void pollMouse(MinecraftClient client) {
        long handle = client.getWindow().getHandle();
        boolean down = GLFW.glfwGetMouseButton(handle, GLFW.GLFW_MOUSE_BUTTON_LEFT) == GLFW.GLFW_PRESS;
        DoubleBuffer px = BufferUtils.createDoubleBuffer(1);
        DoubleBuffer py = BufferUtils.createDoubleBuffer(1);
        GLFW.glfwGetCursorPos(handle, px, py);
        int mx = (int) (px.get(0) * client.getWindow().getScaledWidth() / client.getWindow().getWidth());
        int my = (int) (py.get(0) * client.getWindow().getScaledHeight() / client.getWindow().getHeight());

        if (down && !wasDown && inside(mx, my)) {
            dragging = true;
            moved = false;
            grabX = mx - x;
            grabY = my - y;
        }
        if (down && dragging) {
            if (Math.abs((mx - grabX) - x) + Math.abs((my - grabY) - y) > 2) moved = true;
            if (moved) moveTo(mx - grabX, my - grabY, client);
        }
        if (!down && wasDown && dragging) {
            dragging = false;
            if (!moved) client.openScreen(new CustomizationScreen());
        }
        wasDown = down;
    }

    public static boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button != 0 || !inside((int) mouseX, (int) mouseY)) return false;
        dragging = true;
        moved = false;
        grabX = (int) mouseX - x;
        grabY = (int) mouseY - y;
        return true;
    }

    public static boolean mouseDragged(double mouseX, double mouseY, int button, MinecraftClient client) {
        if (!dragging || button != 0) return false;
        if (Math.abs(((int) mouseX - grabX) - x) + Math.abs(((int) mouseY - grabY) - y) > 2) moved = true;
        if (moved) moveTo((int) mouseX - grabX, (int) mouseY - grabY, client);
        return true;
    }

    public static boolean mouseReleased(int button, MinecraftClient client) {
        if (!dragging || button != 0) return false;
        dragging = false;
        if (!moved) client.openScreen(null);
        return true;
    }

    private static boolean inside(int mx, int my) {
        return mx >= x && mx <= x + SIZE && my >= y && my <= y + SIZE;
    }

    private static void moveTo(int nextX, int nextY, MinecraftClient client) {
        x = Math.max(0, Math.min(nextX, client.getWindow().getScaledWidth() - SIZE));
        y = Math.max(0, Math.min(nextY, client.getWindow().getScaledHeight() - SIZE));
    }
}
