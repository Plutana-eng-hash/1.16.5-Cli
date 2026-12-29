#!/usr/bin/env python3
"""Build a GPU-safe 1.16.5 loading-screen atlas from Background.gif."""
from pathlib import Path
from PIL import Image
import math

source = Path("../Background.gif")
fallback = Path("../src/main/resources/assets/plutana_client/textures/gui/loading_forest.png")
target = Path("src/main/resources/assets/plutana_client/textures/gui/loading_background_atlas.png")
if not source.is_file():
    if not fallback.is_file():
        raise SystemExit("Neither Background.gif nor loading_forest.png exists")
    source = fallback
    print("Background.gif not committed; using the tracked forest image as a safe fallback.")

im = Image.open(source)
source_count = getattr(im, "n_frames", 1)
frame_width, frame_height = 384, 192
frame_count = 111
columns = 6
rows = math.ceil(frame_count / columns)
atlas_width, atlas_height = frame_width * columns, frame_height * rows
if max(atlas_width, atlas_height) > 4096:
    raise SystemExit(f"Loading atlas exceeds 4096px GPU limit: {atlas_width}x{atlas_height}")

frames = []
for i in range(frame_count):
    source_index = 0 if source_count == 1 else round(i * (source_count - 1) / (frame_count - 1))
    im.seek(source_index)
    frame = im.convert("RGBA").resize((frame_width, frame_height), Image.Resampling.LANCZOS)
    frames.append(frame)

atlas = Image.new("RGBA", (atlas_width, atlas_height), (0, 0, 0, 255))
for i, frame in enumerate(frames):
    atlas.alpha_composite(frame, ((i % columns) * frame_width, (i // columns) * frame_height))
target.parent.mkdir(parents=True, exist_ok=True)
atlas.save(target, format="PNG", optimize=True)
print(f"Prepared {frame_count}-frame loading atlas: {atlas_width}x{atlas_height}, within 4096px GPU limit.")
