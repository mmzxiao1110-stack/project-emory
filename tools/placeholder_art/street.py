"""The walk to school: side-view pixel art for every piece of the street, plus the
layout of each day's walk.

Run from the repo root:  python tools/placeholder_art/street.py
Writes sprites to assets/street/ and the layouts to data/street_layouts.json, and renders
the 3D school (school3d.py). scripts/rooms/street.gd builds the scene from them, so each piece
can be redrawn on its own (keep the file name) and each day's layout can be edited in the JSON.

What you see, from the top of the screen down:
  sky, clouds
  the park: a wall of forest, then the lake and small trees, bigger trees, the trail with
            benches and lamps, bushes and plants close to the fence (each its own parallax layer)
  the school, set back on its own grounds (rendered in 3D, see school3d.py)
  a black iron fence, right behind Claire
  the sidewalk Claire walks on (things against the fence are behind her, things at the curb
            are in front of her)
  the curb and gutter, then the road with traffic, in front of her
  the near curb and verge at the very bottom
"""
import json
import math
import os
import random
import numpy as np
from PIL import Image

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel_trees as pt  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "street")
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
OUTLINE = (46, 31, 26)

# screen heights (the screen is 240 x 135); street.gd uses the same numbers
HORIZON = 62
FENCE_Y = 92           # bottom of the fence = back edge of the sidewalk
PARK = {               # parallax layers of the park: scroll speed and where things stand
    "far": (0.3, 71),
    "mid": (0.45, 75),
    "trail": (0.6, 80),
    "near": (0.8, 86),
}


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def h2(a, b):
    n = (int(a) * 374761393 + int(b) * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n & 0xFFFF) / 65535.0


class Canvas:
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def px(self, x, y, c, alpha=255):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = c[:3] if isinstance(c, tuple) else hx(c)
            self.a[y, x, 3] = alpha

    def get(self, x, y):
        return self.a[int(y), int(x), 3] > 0 if 0 <= x < self.w and 0 <= y < self.h else False

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.px(xx, yy, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1 - x0, 1, c)

    def vline(self, x, y0, y1, c):
        self.rect(x, y0, 1, y1 - y0, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1:
                    self.px(x, y, c)

    def outline(self, color=OUTLINE):
        al = self.a[:, :, 3] > 0
        pad = np.pad(al, 1)
        inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
        edge = al & ~inner
        self.a[edge, :3] = color
        return self

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        Image.fromarray(self.a).save(os.path.join(OUT, name + ".png"))


def pt_save(name, arr):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))


def save_frames(name, frames):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.concatenate([f.a for f in frames], axis=1)).save(os.path.join(OUT, name + ".png"))


# 3x5 pixel letters for signs
FONT = {
    "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"], "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"], "E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"], "I": ["111", "010", "010", "010", "111"],
    "K": ["101", "110", "100", "110", "101"], "L": ["100", "100", "100", "100", "111"], "M": ["101", "111", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"], "O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
    "R": ["110", "101", "110", "101", "101"], "S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"], "V": ["101", "101", "101", "101", "010"], "W": ["101", "101", "111", "111", "101"],
    "Y": ["101", "101", "010", "010", "010"], " ": ["000", "000", "000", "000", "000"], ".": ["000", "000", "000", "000", "010"],
}


def text(cv, x, y, s, c):
    for i, ch in enumerate(s):
        g = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(g):
            for gx, bit in enumerate(row):
                if bit == "1":
                    cv.px(x + i * 4 + gx, y + gy, c)


# --------------------------------------------------------------------------- sky
def sky(name, top, mid, bottom):
    cv = Canvas(240, 135)
    t, m, b = hx(top), hx(mid), hx(bottom)
    for y in range(135):
        f = y / 70
        for x in range(240):
            if f < 0.45:
                c = t
            elif f < 0.8:
                c = m if ((f - 0.45) / 0.35) > B4[y % 4, x % 4] else t
            else:
                c = b if ((f - 0.8) / 0.2) > B4[y % 4, x % 4] else m
            cv.px(x, y, c)
    cv.save(name)


def cloud(name, w, h, seed):
    cv = Canvas(w, h)
    puffs = [(w * 0.3, h * 0.6, w * 0.22, h * 0.4), (w * 0.55, h * 0.45, w * 0.25, h * 0.48), (w * 0.75, h * 0.62, w * 0.2, h * 0.36), (w * 0.15, h * 0.7, w * 0.13, h * 0.28)]
    for (cx, cy, rx, ry) in puffs:
        for y in range(h):
            for x in range(w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    shade = (y - (cy - ry)) / (2 * ry)
                    cv.px(x, y, "fbfbf6" if shade < 0.55 else ("e6e8ea" if shade < 0.8 else "cfd5dc"))
    cv.save(name)


# --------------------------------------------------------------------------- the park
FAR_GREENS = ["6c9a7a", "79a684", "88b28f", "97bd9a"]
GREENS_3 = ["4c7b55", "5a8a5c", "6d9b66", "82ad74"]
GREENS_4 = ["3d6b47", "4b7b4f", "5e8f58", "75a465", "8cb874"]
GREENS_N = ["2c5235", "386441", "48784b", "5e9156", "7aab65", "97c27a"]


def canopy(cv, blobs, pal, light=(-0.6, -0.8), jitter=0.22, seed=0):
    cols = [hx(c) for c in pal]
    for (cx, cy, rx, ry) in blobs:
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1.0 + jitter * (h2(x * 3 + seed, y * 3) - 0.5):
                    shade = 0.5 - 0.5 * ((x - cx) / rx * light[0] + (y - cy) / ry * light[1])
                    shade += 0.25 * (h2(x // 2 + seed, y // 2) - 0.5)
                    k = int(np.clip(shade * len(cols), 0, len(cols) - 1))
                    cv.px(x, y, cols[k])


def trunk(cv, cx, y0, y1, w0, w1, c1="4a3a2e", c2="5f4a39"):
    for y in range(int(y0), int(y1)):
        f = (y - y0) / max(1, y1 - y0)
        tw = w0 + (w1 - w0) * f
        for x in range(int(cx - tw / 2), int(cx + tw / 2) + 1):
            cv.px(x, y, c1 if x < cx else c2)


def tree_round(name, w, h, pal, trunk_h, seed, outline=True, trunk_cols=("4a3a2e", "5f4a39")):
    cv = Canvas(w, h)
    cx = w // 2
    trunk(cv, cx, h - trunk_h - 4, h, max(2, w * 0.06), max(3, w * 0.1), *trunk_cols)
    rnd = random.Random(seed)
    top = h - trunk_h
    blobs = [(cx, top * 0.52, w * 0.42, top * 0.42)]
    for i in range(6):
        bx = cx + rnd.uniform(-0.3, 0.3) * w
        by = top * rnd.uniform(0.25, 0.75)
        blobs.append((bx, by, w * rnd.uniform(0.16, 0.26), top * rnd.uniform(0.16, 0.26)))
    canopy(cv, blobs, pal, seed=seed)
    if outline:
        cv.outline((34, 52, 38))
    cv.save(name)


def tree_pine(name, w, h, pal, seed, outline=True):
    cv = Canvas(w, h)
    cx = w / 2 - 0.5
    trunk(cv, cx, h - 6, h, 2, 3)
    cols = [hx(c) for c in pal]
    tiers = 5
    for t in range(tiers):
        ty0 = 1 + t * (h - 8) / (tiers + 0.6)
        ty1 = ty0 + (h - 8) / tiers * 1.5
        for y in range(int(ty0), min(int(ty1), h - 5)):
            f = (y - ty0) / (ty1 - ty0)
            half = (w / 2 - 1) * (0.35 + 0.65 * (t + 1) / tiers) * f
            for x in range(int(cx - half), int(cx + half) + 2):
                side = (x - cx) / max(half, 1)
                k = int(np.clip((0.55 - side * 0.35 + 0.3 * f - 0.2 + 0.25 * (h2(x + seed, y) - 0.5)) * len(cols), 0, len(cols) - 1))
                cv.px(x, y, cols[len(cols) - 1 - k])
    if outline:
        cv.outline((30, 48, 36))
    cv.save(name)


def tree_willow(name, w, h, pal, seed):
    cv = Canvas(w, h)
    cx = w // 2
    trunk(cv, cx, h * 0.35, h, 3, 5)
    cols = [hx(c) for c in pal]
    canopy(cv, [(cx, h * 0.3, w * 0.4, h * 0.26), (cx - w * 0.2, h * 0.36, w * 0.2, h * 0.18), (cx + w * 0.2, h * 0.36, w * 0.2, h * 0.18)], pal, seed=seed)
    rnd = random.Random(seed)
    for x in range(int(cx - w * 0.46), int(cx + w * 0.46)):
        if rnd.random() < 0.7:
            y0 = h * 0.3 + rnd.uniform(0, h * 0.15)
            ln = rnd.uniform(h * 0.3, h * 0.6)
            for y in range(int(y0), int(min(h - 2, y0 + ln))):
                cv.px(x, y, cols[min(len(cols) - 1, 1 + (x + y) % 2 + (1 if y < y0 + 3 else 0))])
    cv.outline((30, 48, 36))
    cv.save(name)


def tree_birch(name, w, h, pal, seed):
    cv = Canvas(w, h)
    cx = w // 2
    trunk(cv, cx, h * 0.3, h, 2, 3, "e9e6dc", "d6d2c4")
    for y in range(int(h * 0.35), h, 4):
        cv.px(cx - 1 + (y // 4) % 2, y, "3a3430")
    rnd = random.Random(seed)
    blobs = [(cx, h * 0.3, w * 0.36, h * 0.24)] + [(cx + rnd.uniform(-0.3, 0.3) * w, h * rnd.uniform(0.15, 0.45), w * 0.18, h * 0.12) for _ in range(5)]
    canopy(cv, blobs, pal, seed=seed)
    cv.outline((30, 48, 36))
    cv.save(name)


def bush(name, w, h, pal, seed, outline=True, berries=False):
    cv = Canvas(w, h)
    rnd = random.Random(seed)
    blobs = [(w / 2, h * 0.6, w * 0.46, h * 0.42)]
    for i in range(4):
        blobs.append((w * rnd.uniform(0.25, 0.75), h * rnd.uniform(0.35, 0.7), w * rnd.uniform(0.18, 0.3), h * rnd.uniform(0.25, 0.4)))
    canopy(cv, blobs, pal, seed=seed, jitter=0.3)
    for x in range(w):  # flat bottom
        for y in range(h - 1, h):
            if cv.get(x, y - 1):
                cv.px(x, y, pal[0])
    if outline:
        cv.outline((30, 48, 36))
    cv.save(name)


def fern(name, seed, pal=GREENS_N):
    cv = Canvas(16, 10)
    rnd = random.Random(seed)
    for k in range(7):
        ang = math.pi * (0.12 + 0.76 * k / 6)
        ln = rnd.uniform(6, 9)
        for i in range(int(ln)):
            f = i / ln
            x = 8 + math.cos(ang) * i * 1.1
            y = 9 - math.sin(ang) * i + f * f * 3
            cv.px(x, y, pal[2 + (i % 2)])
            if i % 2 == 0 and i > 1:
                cv.px(x, y - 1, pal[3])
    cv.save(name)


def plant_tall(name, seed, pal=GREENS_N):
    cv = Canvas(12, 16)
    rnd = random.Random(seed)
    for k in range(9):
        x0 = rnd.uniform(3, 9)
        lean = rnd.uniform(-0.35, 0.35)
        ln = rnd.uniform(8, 15)
        for i in range(int(ln)):
            cv.px(x0 + lean * i, 15 - i, pal[1 + (k + i // 4) % 4])
    cv.save(name)


def rock(name):
    cv = Canvas(14, 7)
    cv.ellipse(7, 5, 6.5, 4, "8e9488")
    cv.ellipse(6, 4, 4, 2.5, "a3a99b")
    for x in range(2, 12):
        cv.px(x, 2 + (x % 3 == 0), "6f9a5a")   # moss on top
    cv.rect(0, 6, 14, 1, "4b6a40")
    cv.outline((40, 48, 40))
    cv.save(name)


def forest_wall():
    """The far edge of the park: a wall of trees, tiles horizontally."""
    w, h = 320, 48
    cv = Canvas(w, h)
    cols = [hx(c) for c in FAR_GREENS]
    rnd = random.Random(7)
    crowns = []
    x = -10
    while x < w + 10:
        if rnd.random() < 0.3:
            crowns.append(("pine", x, rnd.uniform(4, 14), rnd.uniform(6, 9)))
        else:
            crowns.append(("round", x, rnd.uniform(8, 18), rnd.uniform(9, 15)))
        x += rnd.uniform(7, 13)
    for kind, cx, top, r in crowns:
        for xx in range(int(cx - r - 1), int(cx + r + 2)):
            if kind == "pine":
                y_top = top + abs(xx - cx) * 2.2
            else:
                d = (xx - cx) / r
                if abs(d) > 1:
                    continue
                y_top = top + r * 0.8 * (1 - math.sqrt(1 - d * d))
            for y in range(int(y_top), h):
                shade = 0.6 - 0.4 * (xx - cx) / (r + 1) * -0.5 + (y - y_top) / 30 + 0.25 * (h2(xx, y) - 0.5)
                k = int(np.clip(shade * 4, 0, 3))
                xw = xx % w
                cv.px(xw, y, cols[3 - k])
    cv.save("park_forest")


def park_ground():
    """The grass of the park, from the trees at the back down to the fence. It stays put on
    screen; the tufts, paths and the lake on top of it move with their layers."""
    cv = Canvas(240, FENCE_Y - 64)
    bands = [("5b8a5a", 0), ("6a9a5e", 3), ("74a462", 8), ("6e9e5b", 14), ("67985a", 20), ("5f9054", 25)]
    for y in range(cv.h):
        c = bands[0][0]
        for col, y0 in bands:
            if y >= y0:
                c = col
        for x in range(240):
            cv.px(x, y, c)
    cv.save("park_ground")


def tufts(name, w, h, pal, density, seed):
    cv = Canvas(w, h)
    rnd = random.Random(seed)
    for x in range(w):
        if rnd.random() < density:
            ln = rnd.randint(1, h - 1)
            for i in range(ln):
                cv.px(x, h - 1 - i, pal[(i + x) % len(pal)])
    cv.save(name)


def trail():
    """A dirt trail through the park (tiles horizontally)."""
    cv = Canvas(48, 5)
    for y in range(5):
        for x in range(48):
            edge = y == 0 or y == 4
            c = "8f8a64" if edge else ("a69d72" if h2(x, y) > 0.2 else "b5ad82")
            if edge and h2(x, 9) > 0.6:
                c = "6d9a5c"
            cv.px(x, y, c)
    cv.px(10, 2, "8a8360")
    cv.px(30, 1, "8a8360")
    cv.save("trail")


def lake():
    """The pond: 2 frames of shimmer."""
    frames = []
    for k in range(2):
        cv = Canvas(200, 11)
        for y in range(11):
            for x in range(200):
                d = ((x - 100) / 100) ** 2 + ((y - 5) / 5.5) ** 2
                if d > 1:
                    continue
                c = "a9d0dc" if y < 3 else ("8fbccd" if y < 7 else "79aabf")
                if d > 0.82:
                    c = "4f7a4a" if y > 5 else "6d9a5c"     # muddy, grassy bank
                cv.px(x, y, c)
        rnd = random.Random(3 + k)
        for i in range(16):
            x = rnd.randint(25, 175)
            y = rnd.randint(2, 8)
            ln = rnd.randint(2, 6)
            if ((x - 100) / 96) ** 2 + ((y - 5) / 5) ** 2 < 0.8:
                cv.hline(x, x + ln, y, "e2f0f2")
        frames.append(cv)
    save_frames("lake", frames)


def reeds():
    cv = Canvas(14, 12)
    rnd = random.Random(5)
    for k in range(10):
        x = rnd.randint(1, 12)
        ln = rnd.randint(6, 11)
        for i in range(ln):
            cv.px(x + (i // 5) * (1 if k % 2 else -1), 11 - i, GREENS_4[1 + (k + i) % 3])
        if k % 3 == 0:
            cv.rect(x, 11 - ln - 1, 1, 3, "6b5040")    # cattail
    cv.save("reeds")


def duck():
    frames = []
    for k in range(2):
        cv = Canvas(7, 5)
        cv.rect(1, 2 + k, 5, 2, "8a7a5a")
        cv.rect(4, 0 + k, 2, 2, "3f6a45")
        cv.px(6, 1 + k, "d8a83c")
        cv.px(2, 2 + k, "6b5c44")
        frames.append(cv)
    save_frames("duck", frames)


def park_bench():
    """A small park bench seen from the street side, by the trail."""
    cv = Canvas(20, 10)
    for y in (1, 3):
        cv.rect(1, y, 18, 1, "3f6a45")
    cv.rect(1, 5, 18, 1, "4b7b4f")
    for x in (2, 16):
        cv.rect(x, 1, 2, 9, "26292b")
    cv.outline((24, 30, 26))
    cv.save("park_bench")


def park_lamp():
    cv = Canvas(7, 30)
    cv.rect(3, 6, 1, 24, "26292b")
    cv.rect(2, 27, 3, 3, "26292b")
    cv.rect(1, 1, 5, 5, "e9e4c8")
    cv.rect(0, 0, 7, 1, "26292b")
    cv.rect(2, 6, 3, 1, "26292b")
    cv.outline((24, 30, 26))
    cv.save("park_lamp")


def trail_puddle():
    cv = Canvas(16, 3)
    cv.ellipse(8, 1, 7.5, 1.4, "9cc6d6")
    cv.hline(5, 9, 1, "d8ecf2")
    cv.save("trail_puddle")


# --------------------------------------------------------------------------- the fence
FENCE_H = 19


def fence():
    """Black wrought-iron fence on a stone footing, right behind the sidewalk (tiles):
    bars ending in sharp spear points, with taller spears on the posts."""
    cv = Canvas(32, FENCE_H)
    iron, iron_l, iron_d = "1c1e21", "41464c", "0f1012"
    foot = FENCE_H - 3
    cv.rect(0, foot, 32, 3, "8f9088")                  # stone footing
    cv.hline(0, 32, foot, "a7a89f")
    cv.hline(0, 32, FENCE_H - 1, "74756e")
    for x in range(1, 30, 3):
        cv.vline(x, 4, foot, iron)
        # spear point: a sharp diamond tip
        cv.px(x, 0, iron_l)
        cv.px(x, 1, iron)
        cv.px(x - 1, 2, iron)
        cv.px(x, 2, iron_l)
        cv.px(x + 1, 2, iron_d)
        cv.px(x, 3, iron)
    for y in (5, foot - 3):                           # two rails
        cv.hline(0, 32, y, iron)
        cv.hline(0, 32, y + 1, iron_d)
    for x in range(1, 30, 6):                          # little loops between the rails
        cv.px(x + 1, foot - 5, iron)
        cv.px(x + 2, foot - 6, iron)
        cv.px(x + 2, foot - 4, iron)
    # a post every tile, taller, with a longer spear
    cv.rect(30, 3, 2, foot - 3, iron)
    cv.vline(31, 3, foot, iron_d)
    cv.px(30, 0, iron_l)
    cv.px(31, 0, iron)
    cv.rect(29, 1, 4, 1, iron)
    cv.rect(30, 2, 2, 1, iron_l)
    cv.save("fence")


def fence_pillar():
    cv = Canvas(10, FENCE_H + 7)
    cv.rect(1, 4, 8, FENCE_H + 3, "8f9088")
    for y in range(6, FENCE_H + 7, 4):
        cv.hline(1, 9, y, "7a7b74")
        cv.vline(1 + (4 if (y // 4) % 2 else 0) + 2, y, y + 4, "7a7b74")
    cv.rect(0, 2, 10, 3, "a7a89f")
    cv.rect(2, 0, 6, 2, "a7a89f")
    cv.outline((40, 40, 40))
    cv.save("fence_pillar")


def gate_open():
    """The school gate, swung open (one leaf, seen edge-on; flipped for the other side)."""
    cv = Canvas(8, FENCE_H)
    iron = "1f2124"
    for i, x in enumerate(range(0, 8, 2)):
        cv.vline(x, 2 + i, FENCE_H - 1, iron)
        cv.px(x, 1 + i, iron)
    for y in (5, FENCE_H - 5):
        for x in range(8):
            cv.px(x, y + x // 2, iron)
    cv.save("gate_open")


def picket_fence():
    """Claire's front yard: a white picket fence (tiles), lower than the park's."""
    cv = Canvas(30, 13)
    for x in range(0, 30, 5):
        cv.rect(x + 1, 2, 3, 11, "f2efe6")
        cv.px(x + 2, 1, "f2efe6")
        cv.vline(x + 3, 2, 13, "d6d2c6")
    cv.rect(0, 4, 30, 2, "e6e2d4")
    cv.rect(0, 9, 30, 2, "e6e2d4")
    cv.hline(0, 30, 12, "b9b2a0")
    cv.save("picket_fence")


def picket_post():
    cv = Canvas(5, 16)
    cv.rect(0, 2, 5, 14, "f2efe6")
    cv.vline(4, 2, 16, "d6d2c6")
    cv.rect(1, 0, 3, 2, "f2efe6")
    cv.outline((120, 112, 100))
    cv.save("picket_post")


# --------------------------------------------------------------------------- ground strips (tiles)
def sidewalk():
    """A wide sidewalk of square slabs (tiles horizontally), 12 px deep."""
    cv = Canvas(32, 12)
    for y in range(12):
        for x in range(32):
            r = h2(x, y)
            c = "c9c3b4" if r > 0.12 else ("b7b1a3" if r > 0.05 else "d6d0c2")
            cv.px(x, y, c)
    cv.hline(0, 32, 0, "a19b8e")      # shadow of the fence footing
    cv.hline(0, 32, 1, "b0aa9c")
    cv.vline(0, 1, 12, "9f9a8c")       # slab joints
    cv.vline(16, 1, 12, "a9a395")
    cv.hline(0, 32, 6, "afa99b")
    for i in range(5):
        cv.px(21 + i, 3 + i // 2 + (i % 2), "8a8478")
    for x in (3, 4, 27):
        cv.px(x, 11, "6f8f52")         # a little grass in the cracks
    cv.save("sidewalk")


def curb():
    """The curb at the edge of the sidewalk: its top and its face (4 px)."""
    cv = Canvas(32, 4)
    cv.rect(0, 0, 32, 2, "d8d2c4")
    cv.rect(0, 2, 32, 2, "a39d8f")
    cv.hline(0, 32, 3, "8a8478")
    cv.save("curb")


def road():
    """A narrow two-lane road (12 px), gutter at the top, dashed line in the middle."""
    cv = Canvas(64, 12)
    for y in range(12):
        for x in range(64):
            r = h2(x, y)
            cv.px(x, y, "4f4d51" if r > 0.12 else ("5c5a5e" if r > 0.05 else "444246"))
    cv.hline(0, 64, 0, "3a383c")      # gutter
    for x in range(4, 26):
        cv.px(x, 6, "e8dfb8")
    for (x, y, l) in [(40, 3, 6), (50, 9, 5)]:
        for i in range(l):
            cv.px(x + i, y + (i % 2 == 0), "3a383d")
    cv.save("road")


def near_curb():
    """The near side of the road: a curb, then a strip of park (grass and flowers), 15 px."""
    cv = Canvas(48, 15)
    cv.rect(0, 0, 48, 1, "3a383c")
    cv.rect(0, 1, 48, 2, "d8d2c4")
    for y in range(3, 15):
        for x in range(48):
            r = h2(x, y)
            cv.px(x, y, "5f9054" if r > 0.3 else ("6d9e5c" if r > 0.1 else "547f4a"))
    for x in range(48):
        if h2(x, 3) > 0.4:
            cv.vline(x, 2, 4, "4b7b4f")
    for (x, y, c) in [(5, 7, "e3d06a"), (13, 10, "f2efe6"), (22, 6, "e3d06a"), (31, 11, "c98aa8"), (39, 8, "f2efe6"), (44, 12, "e3d06a")]:
        cv.px(x, y, c)
        cv.px(x + 1, y, c)
        cv.px(x, y - 1, "4b7b4f")
    cv.save("near_curb")


def sidewalk_puddle(dark=False):
    cv = Canvas(22, 4)
    cv.ellipse(11, 2, 10.5, 1.6, "3a3a40" if dark else "8fb6c6")
    if not dark:
        cv.hline(6, 11, 1, "d8ecf2")
        cv.hline(13, 15, 2, "c4dde6")
    cv.save("puddle_dark" if dark else "puddle")


# --------------------------------------------------------------------------- props on the sidewalk
def bench():
    cv = Canvas(30, 18)
    for y in (4, 7):
        cv.rect(1, y, 28, 2, "3f6a45")
        cv.hline(1, 29, y, "4f7d4e")
    cv.rect(1, 11, 28, 2, "3f6a45")
    cv.hline(1, 29, 11, "4f7d4e")
    for x in (3, 25):
        cv.rect(x, 4, 2, 14, "26292b")
    cv.outline()
    cv.save("bench")


def lamp_post():
    cv = Canvas(12, 60)
    cv.rect(5, 10, 2, 48, "26292b")
    cv.rect(4, 56, 4, 4, "1f2124")
    cv.rect(2, 4, 8, 7, "e9e2c4")
    cv.rect(3, 5, 6, 5, "f6efd0")
    cv.rect(1, 3, 10, 2, "26292b")
    cv.rect(4, 1, 4, 2, "26292b")
    cv.outline()
    cv.save("lamp_post")


def street_sign(name, label):
    w = max(18, len(label) * 4 + 4)
    cv = Canvas(w, 44)
    cv.rect(w // 2 - 1, 8, 2, 36, "8a8478")
    cv.rect(0, 1, w, 8, "3f7a52")
    text(cv, 2, 3, label, hx("f2efe6"))
    cv.outline()
    cv.save(name)


def stop_sign(blank=False):
    cv = Canvas(14, 44)
    cv.rect(6, 12, 2, 32, "8a8478")
    for y in range(13):
        inset = max(0, 3 - y, y - 9)
        cv.hline(inset, 14 - inset, y, "c4342e")
    if not blank:
        text(cv, 0, 4, "STO", hx("f2efe6"))
    cv.outline()
    cv.save("sign_stop_blank" if blank else "sign_stop")


def school_sign():
    """The yellow 'children crossing' sign (no words)."""
    cv = Canvas(16, 44)
    cv.rect(7, 14, 2, 30, "8a8478")
    for y in range(15):
        inset = max(0, 7 - y) if y < 7 else 0
        cv.hline(inset, 16 - inset, y, "e6c33c")
    cv.rect(5, 7, 2, 5, "26222b")
    cv.rect(9, 8, 2, 4, "26222b")
    cv.px(5, 6, "26222b")
    cv.px(9, 7, "26222b")
    cv.outline()
    cv.save("sign_school")


def hydrant():
    cv = Canvas(10, 14)
    cv.rect(2, 3, 6, 10, "c4342e")
    cv.rect(1, 12, 8, 2, "a52a26")
    cv.rect(3, 1, 4, 2, "c4342e")
    cv.rect(0, 6, 10, 2, "a52a26")
    cv.px(3, 4, "e06a5a")
    cv.outline()
    cv.save("hydrant")


def mailbox():
    cv = Canvas(14, 22)
    cv.rect(2, 2, 10, 14, "2f4f8a")
    cv.rect(2, 2, 10, 2, "3b62a8")
    cv.rect(3, 15, 2, 7, "2a2a2e")
    cv.rect(9, 15, 2, 7, "2a2a2e")
    cv.rect(4, 6, 6, 1, "1d2f52")
    text(cv, 3, 8, "US", hx("f2efe6"))
    cv.outline()
    cv.save("mailbox")


def trash_can():
    cv = Canvas(10, 14)
    cv.rect(1, 2, 8, 12, "3f6a45")
    for x in range(2, 9, 2):
        cv.vline(x, 3, 13, "33573a")
    cv.rect(0, 1, 10, 2, "26292b")
    cv.rect(4, 0, 2, 1, "26292b")
    cv.outline()
    cv.save("trash_can")


def sewer():
    """A storm drain in the curb."""
    cv = Canvas(14, 4)
    cv.rect(0, 0, 14, 4, "2a2a2e")
    for x in range(1, 14, 2):
        cv.vline(x, 1, 4, "4a4a50")
    cv.save("sewer")


def home():
    """Claire's house, where every walk starts."""
    w, h = 120, 84
    cv = Canvas(w, h)
    s, sl = hx("ece6d6"), hx("d6cfbd")
    cv.rect(6, 30, w - 12, h - 36, s)
    for y in range(32, h - 6, 3):
        cv.hline(6, w - 6, y, sl)
    for y in range(8, 31):
        inset = (30 - y) * 2.0
        for x in range(int(2 + inset), int(w - 2 - inset)):
            cv.px(x, y, "6f6a74" if (x + y) % 5 else "5c5762")
    cv.hline(2, w - 2, 30, "f2efe6")
    cv.rect(18, 2, 7, 14, "8f4f3a")
    for wx in (14, w - 34):
        cv.rect(wx - 3, 38, 3, 18, "4f6f9a")
        cv.rect(wx + 20, 38, 3, 18, "4f6f9a")
        cv.rect(wx, 38, 20, 18, "cfe3ea")
        cv.rect(wx, 38, 4, 18, "c47f8c")
        cv.rect(wx + 16, 38, 4, 18, "c47f8c")
        cv.vline(wx + 10, 38, 56, "f2efe6")
    dx = w // 2 - 7
    cv.rect(dx - 8, 34, 30, 3, "f2efe6")
    cv.rect(dx - 7, 37, 2, h - 43, "f2efe6")
    cv.rect(dx + 19, 37, 2, h - 43, "f2efe6")
    cv.rect(dx, 42, 14, h - 48, "4f6f9a")
    cv.px(dx + 10, 58, "d8b45c")
    cv.rect(dx - 8, h - 6, 30, 3, "b8b2a4")
    cv.rect(0, h - 4, w, 4, "6f9a4f")
    cv.outline()
    cv.save("home")


# --------------------------------------------------------------------------- moving things
def car(name, body, roof=None, wood=False, pickup=False):
    """A 1960s car seen from the side, 60 x 20. 2 frames (wheels turning). Faces right."""
    w, h = 60, 20
    b = hx(body)
    shade = lambda c, k: tuple(int(max(0, min(255, v * k))) for v in c)
    b_hi, b_lo, b_dk = shade(b, 1.16), shade(b, 0.82), shade(b, 0.64)
    chrome, chrome_d = hx("e4e8ea"), hx("9aa3a8")
    glass_t, glass_b = hx("bdd8e3"), hx("7899aa")
    frames = []
    for k in range(2):
        cv = Canvas(w, h)
        cv.rect(4, h - 1, w - 8, 1, (34, 34, 38))                  # shadow
        for y in range(8, 16):                                     # the body, rounded at the ends
            inset = {8: 3, 9: 1}.get(y, 0) + (1 if y == 15 else 0)
            for x in range(1 + inset, w - 1 - inset):
                cv.px(x, y, b_hi if y < 10 else (b if y < 13 else b_lo))
        cv.hline(2, 9, 7, b)                                       # tail fin
        cv.hline(2, w - 2, 11, chrome)                             # side trim
        cv.rect(0, 13, 3, 2, chrome)
        cv.rect(w - 3, 13, 3, 2, chrome)                            # bumpers
        cv.rect(w - 2, 9, 1, 2, hx("fff3c4"))                       # headlight
        cv.rect(1, 9, 1, 2, hx("c4342e"))                           # tail light
        if wood:
            cv.rect(6, 9, w - 18, 3, hx("8a5a3a"))
            cv.hline(6, w - 12, 9, hx("a5704a"))
        if pickup:
            x0, x1 = 33, 48
            cv.rect(2, 5, 29, 3, b_lo)                              # the bed
            cv.hline(2, 31, 5, b)
        else:
            x0, x1 = (13, 46) if not wood else (8, 50)
        roofc = hx(roof) if roof else b
        for y in range(2, 8):                                      # cabin
            sl = max(0, 3 - (y - 2))
            for x in range(x0 + sl * 2, x1 - sl):
                cv.px(x, y, roofc)
        for y in range(3, 7):                                      # windows
            sl = max(0, 2 - (y - 3))
            for x in range(x0 + 2 + sl * 2, x1 - 2 - sl):
                if abs(x - (x0 + x1) // 2) < 1 and not pickup:
                    continue
                cv.px(x, y, glass_t if y < 5 else glass_b)
        cv.vline((x0 + x1) // 2, 8, 14, b_lo)                       # door line
        for wx in (12, w - 13):                                    # wheels
            cv.ellipse(wx, 15.5, 4.6, 4.2, b_dk)
            cv.ellipse(wx, 16, 3.8, 3.5, (26, 26, 30))
            cv.ellipse(wx, 16, 2.3, 2.1, hx("e9e7df"))
            cv.ellipse(wx, 16, 1.3, 1.2, chrome)
            cv.px(wx + (1 if k else -1), 16 + (1 if k else -1), chrome_d)
        cv.outline((28, 24, 26))
        frames.append(cv)
    save_frames(name, frames)


def bird():
    """4 frames: sitting, pecking, wings up, wings down (8x6 each)."""
    frames = []
    for k in range(4):
        cv = Canvas(8, 6)
        body, wing = hx("4a3f3a"), hx("6b5a50")
        if k < 2:
            cv.rect(2, 3, 4, 2, body)
            cv.px(5, 2 + k, body)
            cv.px(6, 2 + k, hx("d8b45c"))
            cv.px(1, 3, body)
            cv.px(3, 3, wing)
        else:
            cv.rect(3, 3, 3, 1, body)
            cv.px(6, 3, hx("d8b45c"))
            if k == 2:
                cv.px(2, 1, wing)
                cv.px(3, 2, wing)
                cv.px(5, 2, wing)
                cv.px(6, 1, wing)
            else:
                cv.px(2, 4, wing)
                cv.px(5, 4, wing)
        frames.append(cv)
    save_frames("bird", frames)


def leaf():
    """Green leaves drifting down from the park (4 frames, 3x3)."""
    frames = []
    for c in ("5e9156", "7aab65", "48784b", "97c27a"):
        cv = Canvas(3, 3)
        cv.px(0, 1, c)
        cv.px(1, 0, c)
        cv.px(1, 1, c)
        cv.px(2, 1, c)
        cv.px(1, 2, tuple(int(v * 0.8) for v in hx(c)))
        frames.append(cv)
    save_frames("leaves", frames)


def dog():
    frames = []
    for k in range(2):
        cv = Canvas(14, 9)
        c, d = hx("8a6a4a"), hx("6b4f36")
        cv.rect(3, 3, 8, 3, c)
        cv.rect(10, 1, 3, 3, c)
        cv.px(12, 2, (30, 22, 22))
        cv.px(13, 3, (30, 22, 22))
        cv.px(10, 0, d)
        cv.px(2, 2 + k, c)
        for lx in ((3, 9) if k == 0 else (4, 8)):
            cv.rect(lx, 6, 1, 3, d)
        cv.outline()
        frames.append(cv)
    save_frames("dog", frames)


# --------------------------------------------------------------------------- layouts
PARK_PIECES = {
    # layer: [(sprite, weight, width, gap after)]
    "far": [("tree_far_round", 5, 26, 6), ("tree_far_pine", 3, 14, 4), ("bush_far", 3, 16, 3)],
    "mid": [("tree_oak", 5, 42, 8), ("tree_pine", 3, 22, 6), ("tree_birch", 2, 28, 6), ("bush_mid", 3, 20, 4)],
    "trail": [("bush_a", 4, 22, 10), ("fern", 3, 16, 8), ("plant_tall", 2, 12, 8), ("rock", 1, 14, 10)],
    "near": [("bush_b", 4, 30, 14), ("fern", 3, 16, 12), ("plant_tall", 3, 12, 12), ("bush_a", 2, 22, 14), ("tree_big", 1, 70, 30)],
}


def park_layout(length, seed=11):
    """Fills each park layer from left to right. Coordinates are along each layer (which
    scrolls slower than the sidewalk), so a layer at 0.5 covers about half the walk's length."""
    rnd = random.Random(seed)
    park = {}
    for key, (scale, base) in PARK.items():
        items = []
        x = -30.0
        end = (length - 240) * scale + 300
        pieces = PARK_PIECES[key]
        total = sum(p[1] for p in pieces)
        while x < end:
            r = rnd.uniform(0, total)
            for sprite, weight, width, gap in pieces:
                r -= weight
                if r <= 0:
                    break
            items.append({"sprite": sprite, "x": round(x + width / 2)})
            x += width * rnd.uniform(0.55, 1.1) + gap * rnd.uniform(0.5, 2.0)
        park[key] = items
    return park


def add_lake(park, cx, ducks):
    """A pond in the far layer with willows and reeds around it (clears the trees in the way)."""
    far = [i for i in park["far"] if abs(i["x"] - cx) > 118]
    far += [{"sprite": "lake", "x": cx, "z": -1, "anim": True},
            {"sprite": "tree_willow", "x": cx - 108}, {"sprite": "tree_willow", "x": cx + 104},
            {"sprite": "reeds", "x": cx - 86}, {"sprite": "reeds", "x": cx - 74}, {"sprite": "reeds", "x": cx + 80}]
    for i in range(ducks):
        far.append({"sprite": "duck", "x": cx - 40 + i * 31, "y": -5 + (i % 2), "anim": True})
    park["far"] = sorted(far, key=lambda i: i.get("z", 0))


def add_trail_things(park, benches, lamps, puddles):
    trail = park["trail"]
    for kind, xs in (("park_bench", benches), ("park_lamp", lamps), ("trail_puddle", puddles)):
        for x in xs:
            trail[:] = [i for i in trail if abs(i["x"] - x) > 16]
            trail.append({"sprite": kind, "x": x, **({"y": -1} if kind == "trail_puddle" else {})})
    park["trail"] = sorted(trail, key=lambda i: (i["sprite"] != "trail_puddle", i["x"]))


def clear_school(park, length, school_x):
    """Keeps the path to the school and the front of the school clear of bushes and trees in
    front of it, and puts tidy lawns there. At the end of the walk the camera stops with the
    gate in the middle of the screen; a thing in a layer at speed s is then at x - cam_end * s."""
    cam_end = length - 240
    for key in ("trail", "near"):
        scale = PARK[key][0]
        keep = []
        for i in park[key]:
            screen = i["x"] - cam_end * scale
            big = i["sprite"] in ("tree_big", "park_lamp", "bush_b", "bush_a", "park_bench", "plant_tall")
            if abs(screen - 120) < 30 or (big and -40 < screen - 120 < 150 - (40 if key == "near" else 0)):
                continue
            # the near layer moves faster than the school, so a big tree there slides across
            # it on the way up: keep those well away
            if i["sprite"] == "tree_big" and -230 < screen - 120 < 160:
                continue
            keep.append(i)
        park[key] = keep
    # two small trees framing the school grounds
    s = PARK["mid"][0]
    park["mid"] = [i for i in park["mid"] if not (-150 < i["x"] - cam_end * s - 120 < 100)]
    park["mid"] += [{"sprite": "tree_oak", "x": round(cam_end * s + 120 - 175)}, {"sprite": "tree_pine", "x": round(cam_end * s + 120 + 118)}]


def clear_home(park, start):
    """Nothing in front of Claire's house: at the start of the walk the camera is at the
    left end, so a thing in a layer is at its own x on screen."""
    park["near"] = [i for i in park["near"] if not (-40 < i["x"] < start + 170)]
    park["trail"] = [i for i in park["trail"] if not (-20 < i["x"] < start + 150 and i["sprite"] in ("park_lamp", "park_bench", "trail_puddle"))]


def layouts():
    """'near' things stand on Claire's sidewalk: "at": "back" (against the fence, behind her)
    or "curb" (at the edge of the road, in front of her). 'gutter' things sit in the curb.
    'park' holds each park layer's trees, bushes and so on. 'birds' sit on the fence."""
    def walk(length, school_x, near, gutter, birds, ducks, benches, lamps, puddles, seed=11, home=True, lakes=(560,)):
        park = park_layout(length, seed)
        for lk in lakes:
            add_lake(park, round((lk - 120) * PARK["far"][0] + 140), ducks)
        add_trail_things(park, benches, lamps, puddles)
        if school_x is not None:
            clear_school(park, length, school_x)
        if home:
            clear_home(park, 60)
        for k in park:
            park[k].sort(key=lambda i: (i.get("z", 0), i["x"]))
        return dict(length=length, start=60 if home else 30, home=home, school_x=school_x, sky="sky_morning", leaves=True,
                    clouds_speed=4, near=near, gutter=gutter, park=park, birds=birds,
                    flying_birds=[], people=[], loop=None, frozen_birds=False, still_water=False)

    d1 = walk(
        1180, 1060,
        near=[
            {"sprite": "mailbox", "x": 170, "id": "mailbox", "at": "curb"},
            {"sprite": "", "x": 230, "id": "park", "at": "back"},
            {"sprite": "bench", "x": 300, "id": "bench", "at": "back"},
            {"sprite": "lamp_post", "x": 360, "id": "lamp", "at": "curb"},
            {"sprite": "sign_elm", "x": 430, "id": "street_sign", "at": "curb"},
            {"sprite": "hydrant", "x": 470, "id": "hydrant", "at": "curb"},
            {"sprite": "puddle", "x": 540, "id": "puddle", "at": "ground"},
            {"sprite": "trash_can", "x": 610, "id": "trash", "at": "back"},
            {"sprite": "lamp_post", "x": 680, "id": "lamp", "at": "curb"},
            {"sprite": "sign_stop", "x": 760, "id": "stop_sign", "at": "curb"},
            {"sprite": "", "x": 830, "id": "park", "at": "back"},
            {"sprite": "sign_school", "x": 920, "id": "school_sign", "at": "curb"},
            {"sprite": "lamp_post", "x": 990, "id": "lamp", "at": "curb"},
        ],
        gutter=[{"sprite": "sewer", "x": 260, "id": "sewer"}, {"sprite": "sewer", "x": 720, "id": "sewer"}],
        birds=[205, 213, 520, 640, 648, 656, 870],
        ducks=2, benches=[240, 330], lamps=[230, 300, 410], puddles=[260],
    )
    d1["people"] = [{"kind": "dog_walker", "x": 820}]

    # Day 2: a longer walk. Nothing is wrong exactly, things are just not quite where they were.
    d2 = walk(
        1680, 1560,
        near=[
            {"sprite": "mailbox", "x": 190, "id": "mailbox", "at": "curb"},      # was at 170
            {"sprite": "", "x": 230, "id": "park", "at": "back"},
            # the bench that was at 300 isn't here
            {"sprite": "lamp_post", "x": 360, "id": "lamp", "at": "curb"},
            {"sprite": "sign_elm", "x": 430, "id": "street_sign", "at": "curb"},
            {"sprite": "hydrant", "x": 470, "id": "hydrant", "at": "curb"},
            {"sprite": "puddle", "x": 540, "id": "puddle", "at": "ground"},
            {"sprite": "trash_can", "x": 610, "id": "trash", "at": "back"},
            {"sprite": "lamp_post", "x": 680, "id": "lamp", "at": "curb"},
            {"sprite": "", "x": 830, "id": "park", "at": "back"},
            {"sprite": "sign_stop", "x": 860, "id": "stop_sign", "at": "curb"},  # was at 760
            {"sprite": "bench", "x": 960, "id": "bench", "at": "back"},
            {"sprite": "lamp_post", "x": 1040, "id": "lamp", "at": "curb"},
            {"sprite": "mailbox", "x": 1200, "id": "mailbox", "at": "curb"},
            {"sprite": "trash_can", "x": 1260, "id": "trash", "at": "back"},
            {"sprite": "", "x": 1320, "id": "park", "at": "back"},
            {"sprite": "sign_school", "x": 1420, "id": "school_sign", "at": "curb"},
            {"sprite": "lamp_post", "x": 1490, "id": "lamp", "at": "curb"},
        ],
        gutter=[{"sprite": "sewer", "x": 330, "id": "sewer"}, {"sprite": "sewer", "x": 720, "id": "sewer"}, {"sprite": "sewer", "x": 1180, "id": "sewer"}],
        birds=[205, 213, 221, 520, 640, 648, 656, 870, 1100],   # one more bird at the start
        ducks=3, benches=[240, 330, 560], lamps=[230, 300, 410, 600, 760], puddles=[260, 640],
    )
    # one of the oaks in the park has become a pine
    oaks = [i for i in d2["park"]["mid"] if i["sprite"] == "tree_oak"]
    if len(oaks) > 2:
        oaks[2]["sprite"] = "tree_pine"

    # Day 3: the walk is three different stretches of street, one after the other, and things a
    # careful player will definitely notice. Each stretch is its own scene; walking off the right
    # edge leads into the next.
    def day3(d):
        d.update(clouds_speed=-5, frozen_birds=True, still_water=True)   # clouds backwards, nothing moves
        return d

    # 1: from home, past the familiar things, but wrong
    d3a = day3(walk(
        760, None,
        near=[
            {"sprite": "mailbox", "x": 190, "id": "mailbox", "at": "curb"},
            {"sprite": "", "x": 240, "id": "park", "at": "back"},
            {"sprite": "lamp_post", "x": 300, "id": "lamp", "at": "curb"},
            {"sprite": "sign_elm", "x": 470, "id": "street_sign", "at": "curb"},
            {"sprite": "puddle_dark", "x": 540, "id": "puddle", "at": "ground"},   # no sky in it
            {"sprite": "sign_stop_blank", "x": 620, "id": "stop_sign_blank", "at": "curb"},
            {"sprite": "lamp_post", "x": 700, "id": "lamp", "at": "curb"},
        ],
        gutter=[{"sprite": "sewer", "x": 330, "id": "sewer"}, {"sprite": "sewer", "x": 380, "id": "sewer"}, {"sprite": "sewer", "x": 430, "id": "sewer"}],
        birds=[205, 213, 221, 520, 640, 648],
        ducks=2, benches=[240, 330], lamps=[230, 300], puddles=[260], seed=11,
    ))
    d3a["flying_birds"] = [[300, 40], [316, 36]]
    # 2: along the pond, where the park is too quiet
    d3b = day3(walk(
        760, None,
        near=[
            {"sprite": "bench", "x": 160, "id": "bench", "at": "back"},
            {"sprite": "lamp_post", "x": 260, "id": "lamp", "at": "curb"},
            {"sprite": "", "x": 360, "id": "park", "at": "back"},
            {"sprite": "trash_can", "x": 450, "id": "trash", "at": "back"},
            {"sprite": "hydrant", "x": 520, "id": "hydrant", "at": "curb"},
            {"sprite": "lamp_post", "x": 620, "id": "lamp", "at": "curb"},
        ],
        gutter=[{"sprite": "sewer", "x": 400, "id": "sewer"}],
        birds=[180, 188, 196, 204, 212, 220],
        ducks=4, benches=[120, 300, 480], lamps=[200, 400], puddles=[], seed=23, home=False, lakes=(220, 600),
    ))
    mid = d3b["park"]["mid"]
    x0 = round((300 - 120) * PARK["mid"][0] + 120)
    mid[:] = [i for i in mid if not (x0 - 30 < i["x"] < x0 + 4 * 48 + 10)]
    mid += [{"sprite": "tree_oak", "x": x0 + k * 48} for k in range(4)]          # the same oak, four times
    mid.sort(key=lambda i: i["x"])
    d3b["flying_birds"] = [[200, 30], [214, 34], [450, 26], [470, 40]]
    d3b["people"] = [{"kind": "emory", "x": 470}]       # standing in the park, behind the fence
    # 3: the last stretch, up to the school
    d3c = day3(walk(
        700, 580,
        near=[
            {"sprite": "sign_elm", "x": 150, "id": "street_sign", "at": "curb"},     # Elm Street again?
            {"sprite": "mailbox", "x": 230, "id": "mailbox", "at": "curb"},
            {"sprite": "lamp_post", "x": 300, "id": "lamp", "at": "curb"},
            {"sprite": "sign_school", "x": 440, "id": "school_sign", "at": "curb"},
            {"sprite": "lamp_post", "x": 510, "id": "lamp", "at": "curb"},
        ],
        gutter=[{"sprite": "sewer", "x": 260, "id": "sewer"}],
        birds=[160, 168, 360, 368, 376],
        ducks=1, benches=[150], lamps=[220], puddles=[], seed=37, home=False, lakes=(260,),
    ))
    d3c["flying_birds"] = [[330, 28]]
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    # no street signs or mailboxes on the walk (taken out on purpose)
    for d in (d1, d2, d3a, d3b, d3c):
        d["near"] = [n for n in d["near"] if not (n["sprite"].startswith("sign_") or n["sprite"] == "mailbox")]
    json.dump({"1": d1, "2": d2, "3a": d3a, "3b": d3b, "3c": d3c}, open(os.path.join(ROOT, "data", "street_layouts.json"), "w"), indent=1)


def remove_old():
    for name in ("far_trees", "far_sidewalk", "utility_pole", "lawn_fence", "lawn_hedge", "school", "verge_tree_a", "verge_tree_b", "home",
                 "house_mint", "house_yellow", "house_blue", "house_white", "house_salmon", "house_grey"):
        for ext in (".png", ".png.import"):
            p = os.path.join(OUT, name + ext)
            if os.path.exists(p):
                os.remove(p)


if __name__ == "__main__":
    remove_old()
    sky("sky_morning", "8fbcd4", "b3d3e0", "e8e2cc")
    sky("sky_afternoon", "9fb6c9", "d8c9a8", "edc48f")
    for i, (w, h) in enumerate([(44, 14), (36, 12), (56, 16)]):
        cloud(f"cloud_{i + 1}", w, h, i)
    # the park
    pt_save("park_forest", pt.forest_wall())
    park_ground()
    tufts("tufts_far", 64, 3, GREENS_3[1:], 0.25, 1)
    tufts("tufts_mid", 64, 4, GREENS_4[1:], 0.3, 2)
    tufts("tufts_trail", 64, 4, GREENS_4[1:], 0.35, 3)
    tufts("tufts_near", 64, 6, GREENS_N[1:], 0.45, 4)
    trail()
    lake()
    reeds()
    duck()
    # trees, bushes and plants: traditional 2D pixel art (pixel_trees.py)
    pt_save("tree_far_round", pt.clumpy(26, 30, "far", trunk_h=7, seed=1))
    pt_save("tree_far_pine", pt.drooping_pine(14, 34, "far", seed=2))
    pt_save("bush_far", pt.bush(16, 8, "far", seed=3))
    pt_save("tree_willow", pt.willow(40, 36, seed=4))
    pt_save("tree_oak", pt.clumpy(42, 50, "mid", trunk_h=13, seed=5))
    pt_save("tree_pine", pt.drooping_pine(22, 52, seed=6))
    pt_save("tree_birch", pt.birch(28, 48, seed=7))
    pt_save("bush_mid", pt.bush(20, 10, "mid", seed=8))
    pt_save("bush_a", pt.bush(22, 12, seed=9))
    pt_save("bush_b", pt.bush(30, 16, seed=10))
    pt_save("fern", pt.fern(16, 10, seed=11))
    pt_save("plant_tall", pt.grass_clump(12, 16, seed=12))
    rock("rock")
    pt_save("tree_big", pt.clumpy(70, 96, "oak", trunk_h=28, seed=13))
    park_bench()
    park_lamp()
    trail_puddle()
    # the fence and Claire's side of the street
    fence()
    fence_pillar()
    gate_open()
    sidewalk()
    curb()
    road()
    near_curb()
    sidewalk_puddle()
    sidewalk_puddle(dark=True)
    bench()
    lamp_post()
    street_sign("sign_elm", "ELM ST")
    stop_sign()
    stop_sign(blank=True)
    school_sign()
    hydrant()
    mailbox()
    trash_can()
    sewer()
    picket_fence()
    picket_post()
    car("car_sedan", "7fa7c9", roof="f2efe6")
    car("car_wagon", "a5443e", wood=True)
    car("car_pickup", "6f8a5a", pickup=True)
    bird()
    leaf()
    dog()
    layouts()
    import school3d
    import house3d
    school3d.main()
    house3d.main()
    # the Monet look: a copy of every picture in the colours of the garden picture
    # (tools/palette/walk.json; name_out.png, loaded by street.gd when the look is "monet")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "palette"))
    import recolour
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".png") and not f.endswith(("_out.png", "_n.png", "_glow.png")) and not f.startswith("gw_"):
            soft = f.startswith(("sky_", "cloud_", "park_", "lake"))
            recolour.recolour_file("walk", os.path.join(OUT, f), dither=0.5 if soft else 0.0)
    print("wrote", OUT)
