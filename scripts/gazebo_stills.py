"""Stills of the Gazebo figure in the report: the last frame of each part of
Mehmet's video, the same crop for all; an evader left outside in the worst
setting is circled.

Example:
    python scripts/gazebo_stills.py     (needs ffmpeg)
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(HERE, "..", "presentation", "gazebo_best_paper_worst_seed0.mp4")
OUT = os.path.join(HERE, "..", "report", "figures")
W, H, BAR = 1280, 720, 58

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VIDEO, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
bar = V[:, :BAR, :, 0].astype(int)              # the title bar changes between parts
jump = np.abs(np.diff(bar, axis=0)).mean(axis=(1, 2))
cut = sorted(int(i) + 1 for i in np.argsort(jump)[-2:])   # three parts, two changes
print("frames", len(V), "parts end at", cut)
assert jump[np.array(cut) - 1].min() > 1
for name, i in zip(("best", "paper", "worst"), (cut[0] - 1, cut[1] - 1, len(V) - 1)):
    im = Image.fromarray(V[i])
    if name == "worst":
        a = V[i].astype(int)
        green = (a[..., 1] - a[..., 0] > 40) & (a[..., 1] - a[..., 2] > 20)
        ys, xs = np.nonzero(green & (np.arange(W) > 660) & (np.arange(H)[:, None] > BAR))
        if len(xs) > 20:                        # an evader was left outside
            x, y = xs.mean(), ys.mean()
            print("lost evader at", x, y, "pixels", len(xs))
            ImageDraw.Draw(im).ellipse([x - 24, y - 24, x + 24, y + 24], outline=(200, 40, 30), width=4)
    im.crop((60, 62, 930, 714)).save(os.path.join(OUT, f"gazebo_{name}.png"))
