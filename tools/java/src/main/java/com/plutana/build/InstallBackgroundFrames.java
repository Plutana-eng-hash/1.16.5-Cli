package com.plutana.build;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Enumeration;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import javax.imageio.ImageWriter;
import javax.imageio.stream.ImageOutputStream;

/** Extracts and normalizes the existing 111 background frames using only Java SE. */
public final class InstallBackgroundFrames {
    private static final Pattern FRAME = Pattern.compile("frame_(\\d+)\\.(png|gif)$", Pattern.CASE_INSENSITIVE);
    private InstallBackgroundFrames() {}

    private static final class Entry {
        final int index;
        final String name;
        Entry(int index, String name) { this.index = index; this.name = name; }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("Usage: InstallBackgroundFrames <archive.zip> <output-dir>");
        Path archive = Paths.get(args[0]);
        Path output = Paths.get(args[1]);
        if (!Files.isRegularFile(archive) || Files.size(archive) < 1000000L) throw new IOException("Missing/invalid frame archive: " + archive);
        Files.createDirectories(output);
        List<Entry> entries = new ArrayList<Entry>();
        try (ZipFile zip = new ZipFile(archive.toFile())) {
            Enumeration<? extends ZipEntry> all = zip.entries();
            while (all.hasMoreElements()) {
                ZipEntry item = all.nextElement();
                Matcher m = FRAME.matcher(Paths.get(item.getName()).getFileName().toString());
                if (m.find()) entries.add(new Entry(Integer.parseInt(m.group(1)), item.getName()));
            }
            entries.sort(Comparator.comparingInt(e -> e.index));
            if (entries.size() != 111) throw new IOException("Expected 111 frame images, found " + entries.size());
            int width = -1, height = -1;
            for (int i = 0; i < entries.size(); i++) {
                Entry entry = entries.get(i);
                if (entry.index != i) throw new IOException("Frame sequence must be 000 through 110; missing index " + i);
                BufferedImage image;
                try (InputStream in = zip.getInputStream(zip.getEntry(entry.name))) {
                    image = ImageIO.read(in); // GIF readers return the first frame, matching the former installer.
                }
                if (image == null) throw new IOException("Unsupported/corrupt image: " + entry.name);
                if (width < 0) { width = image.getWidth(); height = image.getHeight(); }
                if (image.getWidth() != width || image.getHeight() != height) throw new IOException("Inconsistent dimensions in " + entry.name);
                Path target = output.resolve(String.format(java.util.Locale.ROOT, "frame_%03d.png", i));
                if (!ImageIO.write(image, "png", target.toFile())) throw new IOException("No PNG writer available");
                if (Files.size(target) <= 1000L) throw new IOException("Empty frame: " + target);
            }
        }
        byte[] signature = new byte[] {(byte)137,80,78,71,13,10,26,10};
        for (int i = 0; i < 111; i++) {
            Path frame = output.resolve(String.format(java.util.Locale.ROOT, "frame_%03d.png", i));
            byte[] head = new byte[8];
            try (InputStream in = Files.newInputStream(frame)) {
                if (in.read(head) != 8) throw new IOException("Truncated PNG: " + frame);
            }
            for (int j = 0; j < 8; j++) if (head[j] != signature[j]) throw new IOException("Invalid PNG signature: " + frame);
        }
        System.out.println("Installed 111 PNG frames with Java ImageIO at " + width + "x" + height + ".");
    }
}
