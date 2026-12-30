package com.plutana.build;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;

/** Installs the unchanged Plutana loading/title animation Java sources into MCP-Reborn. */
public final class InstallLoadingScreenSources {
    private InstallLoadingScreenSources() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            throw new IllegalArgumentException("Usage: InstallLoadingScreenSources <template-root> <mcp-src-main-java>");
        }
        Path templates = Paths.get(args[0]).toAbsolutePath().normalize();
        Path sourceRoot = Paths.get(args[1]).toAbsolutePath().normalize();
        Path target = sourceRoot.resolve("com/plutana/client");
        if (!Files.isDirectory(templates)) throw new IOException("Missing Java template directory: " + templates);
        Files.createDirectories(target);
        copy(templates.resolve("PlutanaAnimatedBackground.java"), target.resolve("PlutanaAnimatedBackground.java"));
        copy(templates.resolve("PlutanaLoadingScreen.java"), target.resolve("PlutanaLoadingScreen.java"));
        System.out.println("Installed title/loading screen Java sources from Java templates (visuals unchanged).");
    }

    private static void copy(Path source, Path destination) throws IOException {
        if (!Files.isRegularFile(source) || Files.size(source) < 100) {
            throw new IOException("Missing or incomplete Java source template: " + source);
        }
        Files.copy(source, destination, StandardCopyOption.REPLACE_EXISTING);
    }
}
