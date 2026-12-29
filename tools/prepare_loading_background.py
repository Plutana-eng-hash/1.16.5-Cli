#!/usr/bin/env python3
"""Build the 111-frame Minecraft loading atlas from Background.gif, with animated fallback."""
from pathlib import Path
from PIL import Image, ImageEnhance
import math

source = Path("../Background.gif")
fallback_gif = Path("../assets/loading_forest.jpg")
fallback_png = Path("../src/main/resources/assets/plutana_client/textures/gui/loading_forest.png")
target = Path("src/main/resources/assets/plutana_client/textures/gui/loading_background_atlas.png")

frame_width, frame_height = 384, 192
frame_count, columns = 111, 6
rows = math.ceil(frame_count / columns)
atlas_width, atlas_height = frame_width * columns, frame_height * rows
if max(atlas_width, atlas_height) > 4096:
    raise SystemExit(f"Loading atlas exceeds 4096px GPU limit: {atlas_width}x{atlas_height}")

frames = []
if source.is_file():
    im = Image.open(source)
    count = getattr(im, "n_frames", 1)
    for i in range(frame_count):
        index = 0 if count <= 1 else round(i * (count - 1) / (frame_count - 1))
        im.seek(index)
        frame = im.convert("RGB").resize((frame_width, frame_height), Image.Resampling.LANCZOS)
        frames.append(frame.convert("RGBA"))
    print(f"Using supplied Background.gif ({count} source frames).")
else:
    base = None
    fallback_used = None
    for fallback in (fallback_gif, fallback_png):
        if not fallback.is_file():
            continue
        try:
            with Image.open(fallback) as image:
                base = image.convert("RGB")
            fallback_used = fallback
            break
        except Exception as exc:
            print(f"Skipping unusable fallback {fallback}: {exc}")
    if base is None:
        raise SystemExit("Neither Background.gif nor a readable tracked loading background exists.")
    for i in range(frame_count):
        phase = 2.0 * math.pi * i / frame_count
        scale = 1.035 + 0.025 * (0.5 + 0.5 * math.sin(phase))
        crop_w, crop_h = int(base.width / scale), int(base.height / scale)
        cx = base.width * (0.5 + 0.012 * math.sin(phase))
        cy = base.height * (0.5 + 0.009 * math.cos(phase))
        left = max(0, min(base.width - crop_w, int(cx - crop_w / 2)))
        top = max(0, min(base.height - crop_h, int(cy - crop_h / 2)))
        frame = base.crop((left, top, left + crop_w, top + crop_h)).resize(
            (frame_width, frame_height), Image.Resampling.LANCZOS)
        purple = Image.new("RGB", frame.size, (35, 12, 58))
        frame = Image.blend(frame, purple, 0.12)
        frames.append(frame.convert("RGBA"))
    print(f"Background.gif missing; generated a moving fallback from {fallback_used}.")

atlas = Image.new("RGBA", (atlas_width, atlas_height), (0, 0, 0, 255))
for i, frame in enumerate(frames):
    atlas.alpha_composite(frame, ((i % columns) * frame_width, (i // columns) * frame_height))
target.parent.mkdir(parents=True, exist_ok=True)
atlas.save(target, format="PNG", optimize=True)
check = Image.open(target)
assert check.size == (atlas_width, atlas_height)
assert check.size[0] <= 4096 and check.size[1] <= 4096
print(f"Prepared {frame_count} animated loading frames: {atlas_width}x{atlas_height}.")
