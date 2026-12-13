package com.plutana.client;

import net.minecraft.client.MinecraftClient;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

public final class ClientSettings {
    public static boolean blockOutlineEnabled = true;
    public static int outlineColorIndex = 0;
    public static boolean showCoordinates = true;
    public static boolean showFps = true;
    public static boolean showMemory = false;
    public static boolean crosshairDot = false;
    public static boolean hudBackground = true;
    public static int accentColorIndex = 0;

    private static final int[][] OUTLINE_COLORS = {
            {80, 190, 255}, {180, 110, 255}, {255, 190, 70},
            {100, 230, 150}, {255, 255, 255}, {255, 100, 130}
    };
    private static final String[] OUTLINE_NAMES = {
            "Sky blue", "Violet", "Amber", "Mint", "White", "Rose"
    };
    private static final int[][] ACCENT_COLORS = {
            {80, 190, 255}, {180, 110, 255}, {100, 220, 160},
            {255, 170, 80}, {245, 105, 145}
    };

    private ClientSettings() { }

    public static int[] outlineRgb() {
        return OUTLINE_COLORS[Math.floorMod(outlineColorIndex, OUTLINE_COLORS.length)];
    }

    public static String outlineName() {
        return OUTLINE_NAMES[Math.floorMod(outlineColorIndex, OUTLINE_NAMES.length)];
    }

    public static int accentRgb() {
        int[] c = ACCENT_COLORS[Math.floorMod(accentColorIndex, ACCENT_COLORS.length)];
        return (c[0] << 16) | (c[1] << 8) | c[2];
    }

    public static void load() {
        MinecraftClient client = MinecraftClient.getInstance();
        Path file = client.runDirectory.toPath().resolve("config").resolve("plutana-client.properties");
        if (!Files.isRegularFile(file)) return;
        Properties p = new Properties();
        try (InputStream in = Files.newInputStream(file)) {
            p.load(in);
            blockOutlineEnabled = Boolean.parseBoolean(p.getProperty("world.blockOutline", "true"));
            outlineColorIndex = Integer.parseInt(p.getProperty("world.outlineColor", "0"));
            showCoordinates = Boolean.parseBoolean(p.getProperty("world.coordinates", "true"));
            showFps = Boolean.parseBoolean(p.getProperty("visuals.fps", "true"));
            showMemory = Boolean.parseBoolean(p.getProperty("visuals.memory", "false"));
            crosshairDot = Boolean.parseBoolean(p.getProperty("visuals.crosshairDot", "false"));
            hudBackground = Boolean.parseBoolean(p.getProperty("visuals.hudBackground", "true"));
            accentColorIndex = Integer.parseInt(p.getProperty("visuals.accentColor", "0"));
        } catch (Exception ignored) {
            // Keep safe defaults if a hand-edited config is malformed.
        }
    }

    public static void save() {
        MinecraftClient client = MinecraftClient.getInstance();
        Path directory = client.runDirectory.toPath().resolve("config");
        Path file = directory.resolve("plutana-client.properties");
        Properties p = new Properties();
        p.setProperty("world.blockOutline", Boolean.toString(blockOutlineEnabled));
        p.setProperty("world.outlineColor", Integer.toString(outlineColorIndex));
        p.setProperty("world.coordinates", Boolean.toString(showCoordinates));
        p.setProperty("visuals.fps", Boolean.toString(showFps));
        p.setProperty("visuals.memory", Boolean.toString(showMemory));
        p.setProperty("visuals.crosshairDot", Boolean.toString(crosshairDot));
        p.setProperty("visuals.hudBackground", Boolean.toString(hudBackground));
        p.setProperty("visuals.accentColor", Integer.toString(accentColorIndex));
        try {
            Files.createDirectories(directory);
            try (OutputStream out = Files.newOutputStream(file)) {
                p.store(out, "Plutana Client customization settings");
            }
        } catch (IOException ignored) {
            // Settings remain active for this session if disk access is unavailable.
        }
    }
}
