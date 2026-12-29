#!/usr/bin/env python3
"""Create a separate, subtle animated purple launcher background GIF."""
from pathlib import Path
from PIL import Image, ImageEnhance
import math, sys

candidates = [
    # Prefer the exact artwork supplied by the user when it is committed at repo root.
    Path("Background.gif"),
    Path("assets/loading_forest.jpg"),
    Path("src/main/resources/assets/plutana_client/textures/gui/loading_forest.png"),
]
base = None
for source in candidates:
    if not source.is_file():
        continue
    try:
        with Image.open(source) as image:
            base = image.convert("RGB")
        print(f"Using launcher artwork source: {source}")
        break
    except Exception as exc:
        print(f"Skipping unusable launcher artwork {source}: {exc}")
if base is None:
    raise SystemExit("No readable launcher background image is available.")

target = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/Plutana-Client/assets/launcher_background.gif")
width, height = 640, 360
frames = []
for i in range(36):
    phase = (2.0 * math.pi * i) / 36.0
    scale = 1.045 + 0.028 * (0.5 + 0.5 * math.sin(phase))
    crop_w, crop_h = int(width / scale), int(height / scale)
    cx = base.width / 2 + math.sin(phase) * base.width * 0.014
    cy = base.height / 2 + math.cos(phase) * base.height * 0.010
    left = max(0, min(base.width - crop_w, int(cx - crop_w / 2)))
    top = max(0, min(base.height - crop_h, int(cy - crop_h / 2)))
    frame = base.crop((left, top, left + crop_w, top + crop_h)).resize((width, height), Image.Resampling.LANCZOS)
    purple = Image.new("RGB", frame.size, (39, 13, 66))
    frame = Image.blend(frame, purple, 0.22 + 0.04 * (0.5 + 0.5 * math.sin(phase)))
    frame = ImageEnhance.Brightness(frame).enhance(0.64 + 0.04 * math.cos(phase))
    frames.append(frame)
target.parent.mkdir(parents=True, exist_ok=True)
frames[0].save(target, format="GIF", save_all=True, append_images=frames[1:],
               duration=90, loop=0, optimize=True, disposal=2)
check = Image.open(target)
assert check.n_frames == 36 and check.size == (width, height)
print(f"Created separate animated purple launcher background: {target} ({check.n_frames} frames, {check.size}).")
