"""Adds up the Pixel Lighter passes (one per lamp) into each room's lamplight pictures.

Run after tools/pixel_lighter/light_rooms.js:  python tools/pixel_lighter/combine.py
Each pass is cut off where that lamp's light can't reach (walls and furniture in the way, worked
out by the room generator: reach_<lamp>_d<day>.png), then they're added together and banded into
a few steps with ordered dithering. The result, assets/rooms/<room>/light_lamps_d<day>.png, is a
light map (light only, no art): the room's Lamplight node (a Godot 2D light) uses it in the evening.
"""
import glob
import os
import re
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
STRENGTH = 1.0


def main():
    for d in sorted(glob.glob(os.path.join(ROOT, "build", "lighting", "*"))):
        room = os.path.basename(d)
        for albedo in sorted(glob.glob(os.path.join(d, "albedo_d*.png"))):
            day = re.search(r"d(\d)", os.path.basename(albedo)).group(1)
            passes = sorted(glob.glob(os.path.join(d, f"pass_*_d{day}.png")))
            if not passes:
                continue
            base = np.array(Image.open(albedo).convert("RGB"), float)
            total = np.zeros_like(base)
            for p in passes:
                i = re.search(r"pass_(\d+)_", os.path.basename(p)).group(1)
                lit = np.array(Image.open(p).convert("RGB"), float)
                reach = np.array(Image.open(os.path.join(d, f"reach_{i}_d{day}.png")).convert("L"), float) / 255.0
                # the light alone: the lit picture divided by the unlit one (no art left in it)
                light = np.clip(lit / np.maximum(base, 24.0), 0, 1.6) * 255.0
                total += light * reach[..., None]
            # band the brightness into steps, dithered between them
            lum = total.max(axis=2) / 255.0
            H, W = lum.shape
            yy, xx = np.mgrid[0:H, 0:W]
            q = np.clip(np.floor(lum * 5 + B4[yy % 4, xx % 4] - 0.5) / 5, 0, 1)
            scale = np.where(lum > 1e-4, q / np.maximum(lum, 1e-4), 0)
            out = np.zeros((H, W, 4))
            out[..., :3] = np.clip(total * scale[..., None] * STRENGTH, 0, 255)
            out[..., 3] = 255
            dst = os.path.join(ROOT, "assets", "rooms", room, f"light_lamps_d{day}.png")
            Image.fromarray(out.astype(np.uint8), "RGBA").save(dst)
            print("wrote", os.path.relpath(dst, ROOT))


if __name__ == "__main__":
    main()
