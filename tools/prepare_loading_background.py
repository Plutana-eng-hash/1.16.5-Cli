#!/usr/bin/env python3
"""Create a GPU-safe sprite atlas from the user-provided looping Background.gif."""
from pathlib import Path
from PIL import Image
import math

source = Path("../Background.gif")
fallback = Path("../src/main/resources/assets/plutana_client/textures/gui/loading_forest.png")
target = Path("src/main/resources/assets/plutana_client/textures/gui/loading_background_atlas.png")
if not source.is_file():
    if not fallback.is_file():
        raise SystemExit("Missing Background.gif and fallback loading_forest.png")
    source = fallback
    print("Background.gif is not in the checkout; using the repository loading_forest.png fallback.")
im = Image.open(source)
frames = []
for i in range(getattr(im, "n_frames", 1)):
    im.seek(i)
    frames.append(im.convert("RGBA").copy())
width, height = frames[0].size
if width * 6 > 8192 or height * math.ceil(len(frames) / 6) > 8192:
    raise SystemExit(f"Background.gif atlas exceeds common GPU texture limits: {width}x{height}, {len(frames)} frames")
cols = 6
rows = math.ceil(len(frames) / cols)
atlas = Image.new("RGBA", (width * cols, height * rows), (0, 0, 0, 0))
for i, frame in enumerate(frames):
    if frame.size != (width, height):
        raise SystemExit("Background.gif contains inconsistent frame dimensions")
    atlas.alpha_composite(frame, ((i % cols) * width, (i // cols) * height))
target.parent.mkdir(parents=True, exist_ok=True)
atlas.save(target, format="PNG", optimize=True)
print(f"Prepared animated loading atlas: {width}x{height}, {len(frames)} frames, {cols} columns, {rows} rows.")
