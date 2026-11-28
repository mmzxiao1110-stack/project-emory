"""Pictures shown on screen: Claire's school paintings (day 3), larger and flat.

Run from the repo root:  python tools/placeholder_art/ui_art.py
Writes assets/ui/painting_<subject>.png (96 x 72). Replace them with your own art any time.
"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from rooms import child_painting  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for subject in ("garden", "mom", "house"):
        f = child_painting(subject)
        W, H, S = 96, 72, 6
        img = np.zeros((H, W, 4), np.uint8)
        rng = np.random.default_rng(len(subject))
        for y in range(H):
            for x in range(W):
                # wobble the brush strokes a little so it looks hand painted
                u = x / S + rng.normal(0, 0.08)
                v = y / S + rng.normal(0, 0.08)
                c = f(u, v, (0, 0, 0))
                img[y, x, :3] = np.clip(c, 0, 255)
                img[y, x, 3] = 255
        Image.fromarray(img).save(os.path.join(OUT, f"painting_{subject}.png"))
    print("wrote", OUT)
