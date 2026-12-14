package com.plutana.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.text.LiteralText;

public final class CustomizationScreen extends Screen {
    private enum Tab { VISUALS, WORLD }
    private Tab tab = Tab.VISUALS;
    private int panelX, panelY, panelW, panelH;

    public CustomizationScreen() {
        super(new LiteralText("Plutana Client"));
    }

    @Override
    public void render(MatrixStack matrices, int mouseX, int mouseY, float delta) {
        this.renderBackground(matrices);
        FloatingToggle.render(matrices);
        panelW = Math.min(590, this.width - 20);
        panelH = Math.min(370, this.height - 20);
        panelX = (this.width - panelW) / 2;
        panelY = (this.height - panelH) / 2;

        fill(matrices, panelX, panelY, panelX + panelW, panelY + panelH, 0xF0141820);
        fill(matrices, panelX, panelY, panelX + panelW, panelY + 3, ClientSettings.accentRgb() | 0xFF000000);
        fill(matrices, panelX, panelY + 3, panelX + 116, panelY + panelH, 0xF0191F29);
        fill(matrices, panelX + 116, panelY + 44, panelX + panelW, panelY + 45, 0xFF303946);

        textRenderer.drawWithShadow(matrices, "PLUTANA", panelX + 17, panelY + 16, 0xFFFFFFFF);
        textRenderer.drawWithShadow(matrices, "CLIENT SETTINGS", panelX + 17, panelY + 29, 0xFF8795A8);
        textRenderer.drawWithShadow(matrices, "CUSTOMIZATION", panelX + 137, panelY + 17, 0xFFFFFFFF);
        textRenderer.drawWithShadow(matrices, "Visual options only - no gameplay advantages", panelX + 137, panelY + 29, 0xFF8795A8);

        drawTab(matrices, Tab.VISUALS, "Visuals", panelY + 66);
        drawTab(matrices, Tab.WORLD, "World", panelY + 101);
        textRenderer.drawWithShadow(matrices, "RIGHT SHIFT", panelX + 17, panelY + panelH - 31, 0xFF7D8A9B);
        textRenderer.drawWithShadow(matrices, "TOGGLE MENU", panelX + 17, panelY + panelH - 19, 0xFF7D8A9B);

        int x = panelX + 137;
        int right = panelX + panelW - 18;
        if (tab == Tab.VISUALS) {
            section(matrices, "HUD & DISPLAY", x, panelY + 63);
            row(matrices, x, right, panelY + 91, "FPS counter", "Show the current frame rate", ClientSettings.showFps ? "ON" : "OFF");
            row(matrices, x, right, panelY + 137, "Memory meter", "Show used and available Java memory", ClientSettings.showMemory ? "ON" : "OFF");
            row(matrices, x, right, panelY + 183, "HUD background", "Add a subtle backing behind status text", ClientSettings.hudBackground ? "ON" : "OFF");
            row(matrices, x, right, panelY + 229, "Crosshair dot", "Add a small center dot to the vanilla crosshair", ClientSettings.crosshairDot ? "ON" : "OFF");
            row(matrices, x, right, panelY + 275, "Accent color", "Change the menu highlight color", accentName() + "  >");
        } else {
            section(matrices, "WORLD CUSTOMIZATION", x, panelY + 63);
            row(matrices, x, right, panelY + 91, "Block highlight", "Custom outline for the block you're looking at", ClientSettings.blockOutlineEnabled ? "ON" : "OFF");
            row(matrices, x, right, panelY + 137, "Outline color", "Choose the targeted block outline color", ClientSettings.outlineName() + "  >");
            row(matrices, x, right, panelY + 183, "Block coordinates", "Show the targeted block position in the HUD", ClientSettings.showCoordinates ? "ON" : "OFF");
            textRenderer.drawWithShadow(matrices, "These options only change how the world is displayed.", x, panelY + 249, 0xFF8E9BAE);
            textRenderer.drawWithShadow(matrices, "They do not reveal hidden blocks or change game rules.", x, panelY + 262, 0xFF8E9BAE);
        }
        super.render(matrices, mouseX, mouseY, delta);
    }

    private void drawTab(MatrixStack matrices, Tab value, String label, int y) {
        boolean selected = tab == value;
        if (selected) {
            fill(matrices, panelX + 8, y - 7, panelX + 108, y + 20, 0xFF2B3543);
            fill(matrices, panelX + 8, y - 7, panelX + 11, y + 20, ClientSettings.accentRgb() | 0xFF000000);
        }
        textRenderer.drawWithShadow(matrices, label, panelX + 22, y + 2, selected ? 0xFFFFFFFF : 0xFF9BA8B8);
    }

    private void section(MatrixStack matrices, String label, int x, int y) {
        textRenderer.drawWithShadow(matrices, label, x, y, ClientSettings.accentRgb() | 0xFF000000);
    }

    private void row(MatrixStack matrices, int x, int right, int y, String title, String subtitle, String value) {
        fill(matrices, x, y - 7, right, y + 35, 0xFF202833);
        textRenderer.drawWithShadow(matrices, title, x + 11, y, 0xFFFFFFFF);
        textRenderer.drawWithShadow(matrices, subtitle, x + 11, y + 14, 0xFF8997A8);
        int buttonW = Math.max(86, textRenderer.getWidth(value) + 22);
        int bx = right - buttonW - 9;
        fill(matrices, bx, y + 1, right - 9, y + 27, 0xFF344252);
        fill(matrices, bx, y + 1, bx + 2, y + 27, ClientSettings.accentRgb() | 0xFF000000);
        int textX = bx + (buttonW - textRenderer.getWidth(value)) / 2;
        textRenderer.drawWithShadow(matrices, value, textX, y + 10, 0xFFFFFFFF);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button != 0) return super.mouseClicked(mouseX, mouseY, button);
        if (FloatingToggle.mouseClicked(mouseX, mouseY, button)) return true;
        if (mouseX >= panelX + 8 && mouseX <= panelX + 108) {
            if (mouseY >= panelY + 58 && mouseY <= panelY + 91) tab = Tab.VISUALS;
            if (mouseY >= panelY + 93 && mouseY <= panelY + 126) tab = Tab.WORLD;
            return true;
        }
        int rowY = (int) mouseY - panelY;
        if (tab == Tab.VISUALS) {
            if (rowY >= 84 && rowY < 126) ClientSettings.showFps = !ClientSettings.showFps;
            else if (rowY >= 130 && rowY < 172) ClientSettings.showMemory = !ClientSettings.showMemory;
            else if (rowY >= 176 && rowY < 218) ClientSettings.hudBackground = !ClientSettings.hudBackground;
            else if (rowY >= 222 && rowY < 264) ClientSettings.crosshairDot = !ClientSettings.crosshairDot;
            else if (rowY >= 268 && rowY < 311) ClientSettings.accentColorIndex++;
            else return super.mouseClicked(mouseX, mouseY, button);
        } else {
            if (rowY >= 84 && rowY < 126) ClientSettings.blockOutlineEnabled = !ClientSettings.blockOutlineEnabled;
            else if (rowY >= 130 && rowY < 172) ClientSettings.outlineColorIndex++;
            else if (rowY >= 176 && rowY < 218) ClientSettings.showCoordinates = !ClientSettings.showCoordinates;
            else return super.mouseClicked(mouseX, mouseY, button);
        }
        ClientSettings.save();
        return true;
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double deltaX, double deltaY) {
        if (FloatingToggle.mouseDragged(mouseX, mouseY, button, MinecraftClient.getInstance())) return true;
        return super.mouseDragged(mouseX, mouseY, button, deltaX, deltaY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        if (FloatingToggle.mouseReleased(button, MinecraftClient.getInstance())) return true;
        return super.mouseReleased(mouseX, mouseY, button);
    }

    private String accentName() {
        String[] names = {"Sky", "Violet", "Mint", "Amber", "Rose"};
        return names[Math.floorMod(ClientSettings.accentColorIndex, names.length)];
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
