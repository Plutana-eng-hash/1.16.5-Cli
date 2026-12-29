#!/usr/bin/env python3
"""Create a separate, subtle animated purple launcher background GIF."""
from pathlib import Path
from PIL import Image, ImageEnhance
import math, sys

source = Path("assets/loading_forest.jpg")
target = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/Plutana-Client/assets/launcher_background.gif")
if not source.is_file():
    raise SystemExit("Missing assets/loading_forest.jpg for launcher background")
base = Image.open(source).convert("RGB")
width, height = 640, 360
frames = []
for i in range(24):
    phase = (2.0 * math.pi * i) / 24.0
    scale = 1.04 + 0.025 * (0.5 + 0.5 * math.sin(phase))
    crop_w, crop_h = int(width / scale), int(height / scale)
    cx = base.width / 2 + math.sin(phase) * base.width * 0.012
    cy = base.height / 2 + math.cos(phase) * base.height * 0.008
    left = max(0, min(base.width - crop_w, int(cx - crop_w / 2)))
    top = max(0, min(base.height - crop_h, int(cy - crop_h / 2)))
    frame = base.crop((left, top, left + crop_w, top + crop_h)).resize((width, height), Image.Resampling.LANCZOS)
    purple = Image.new("RGB", frame.size, (46, 16, 78))
    frame = Image.blend(frame, purple, 0.16 + 0.035 * (0.5 + 0.5 * math.sin(phase)))
    frame = ImageEnhance.Brightness(frame).enhance(0.72 + 0.035 * math.cos(phase))
    frames.append(frame)
target.parent.mkdir(parents=True, exist_ok=True)
frames[0].save(target, format="GIF", save_all=True, append_images=frames[1:],
               duration=90, loop=0, optimize=True, disposal=2)
check = Image.open(target)
assert check.n_frames == 24 and check.size == (width, height)
print(f"Created separate animated launcher background: {target} ({check.n_frames} frames, {check.size}).")
