"""Flat pixel-art sprites that stand on the floor of angled rooms (plants, trees, racks...)."""
import math
import numpy as np
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel_trees as pt  # noqa: E402
from iso import hexc, h2, OUTLINE

rng = np.random.default_rng(7)


def canvas(w, h):
    return np.zeros((h, w, 4), float)


def put(a, x, y, c):
    if 0 <= int(y) < a.shape[0] and 0 <= int(x) < a.shape[1]:
        a[int(y), int(x), :3] = c
        a[int(y), int(x), 3] = 255


def rect(a, x, y, w, h, c):
    for yy in range(int(y), int(y + h)):
        for xx in range(int(x), int(x + w)):
            put(a, xx, yy, c)


def blob(a, cx, cy, rx, ry, cols, light=(-0.6, -0.8), seed=0):
    """Leafy blob shaded from the top-left, with a ragged edge."""
    for y in range(int(cy - ry - 2), int(cy + ry + 3)):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            d = dx * dx + dy * dy
            edge = 1.0 + 0.18 * (h2(x * 3 + seed, y * 3) - 0.5)
            if d > edge:
                continue
            shade = 0.5 + 0.5 * (-(dx * light[0] + dy * light[1]) / 1.2)
            n = h2(x + seed * 7, y)
            k = min(len(cols) - 1, max(0, int((shade + (n - 0.5) * 0.5) * len(cols))))
            put(a, x, y, cols[k])


def outline(a):
    al = a[:, :, 3] > 0
    pad = np.pad(al, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = al & ~inner
    a[edge, :3] = OUTLINE
    return a


LEAF = [hexc("3f5e34"), hexc("4f7340"), hexc("5f8a4b"), hexc("78a35c"), hexc("93bb6e")]
POT = [hexc("8a4f3a"), hexc("a8634a"), hexc("c27a5b")]


def potted_plant(tall=True):
    w, h = (18, 30) if tall else (14, 18)
    a = canvas(w, h)
    leaves = pt.bush(w, h - 8, seed=31) if not tall else pt.clumpy(w, h - 6, "bush", trunk_h=4, seed=31, roots=False)
    lh = leaves.shape[0]
    m = leaves[:, :, 3] > 0
    a[:lh][m] = leaves[m]
    rect(a, w / 2 - 4, h - 8, 8, 8, POT[1])
    rect(a, w / 2 - 5, h - 9, 10, 2, POT[2])
    rect(a, w / 2 + 2, h - 7, 2, 7, POT[0])
    return outline(a)


def floor_lamp():
    a = canvas(12, 36)
    rect(a, 5, 9, 2, 25, hexc("a5853f"))
    rect(a, 3, 33, 6, 2, hexc("6f5530"))
    for y in range(1, 10):
        half = 3 + y * 0.45
        for x in range(int(6 - half), int(6 + half)):
            put(a, x, y, hexc("f4e2b0") if x < 6 + half - 1.5 else hexc("d8bf86"))
    return outline(a)


def coat_rack():
    a = canvas(16, 40)
    rect(a, 7, 4, 2, 34, hexc("553a2e"))
    rect(a, 3, 37, 10, 2, hexc("40291f"))
    rect(a, 2, 6, 5, 13, hexc("8a5a3a"))      # a coat
    rect(a, 9, 7, 5, 9, hexc("5b6c8a"))       # a scarf/coat
    rect(a, 4, 3, 8, 2, hexc("6b4a3a"))       # hat brim
    rect(a, 6, 1, 4, 2, hexc("6b4a3a"))
    return outline(a)


def umbrella_stand():
    a = canvas(8, 18)
    rect(a, 1, 8, 6, 10, hexc("6f8a5a"))
    rect(a, 2, 1, 1, 8, hexc("2e3a5c"))
    rect(a, 4, 2, 1, 7, hexc("8f3f3a"))
    rect(a, 1, 0, 2, 2, hexc("2e3a5c"))
    return outline(a)


def globe():
    a = canvas(12, 18)
    rect(a, 4, 15, 4, 2, hexc("553a2e"))
    rect(a, 5, 12, 2, 3, hexc("a5853f"))
    for y in range(12):
        for x in range(12):
            d = (x - 5.5) ** 2 + (y - 5.5) ** 2
            if d < 25:
                land = h2(x * 2, y * 2) > 0.55
                put(a, x, y, hexc("7fa36a") if land else hexc("6f9fc2"))
    return outline(a)


def tree(h=70):
    """The garden tree (traditional pixel art, see pixel_trees.py)."""
    return pt.clumpy(64, h, "light", trunk_h=30, seed=21)


def bush(w=22, h=14, flowers=None):
    return pt.bush(w, h, seed=w + h, flowers=flowers)


def bird_bath():
    a = canvas(16, 18)
    rect(a, 6, 7, 4, 10, hexc("b8b2a4"))
    rect(a, 4, 16, 8, 2, hexc("9a9486"))
    rect(a, 1, 4, 14, 3, hexc("cfc9ba"))
    rect(a, 3, 4, 10, 1, hexc("8fb3c4"))
    return outline(a)


def clothesline():
    a = canvas(70, 34)
    for px_ in (2, 66):
        rect(a, px_, 2, 2, 32, hexc("8a8478"))
        rect(a, px_ - 2, 2, 6, 1, hexc("8a8478"))
    for x in range(4, 66):
        sag = 3 + 4 * math.sin(math.pi * (x - 4) / 62)
        put(a, x, 3 + sag, hexc("e8e2d4"))
    for (x0, w, col) in [(10, 14, "f2efe6"), (28, 10, "c98a95"), (42, 16, "aab9d6"), (60, 4, "f2efe6")]:
        for x in range(x0, x0 + w):
            sag = 3 + 4 * math.sin(math.pi * (x - 4) / 62)
            for y in range(int(4 + sag), int(4 + sag + 14 - (x - x0) % 3)):
                put(a, x, y, hexc(col) * (0.9 if (x - x0) % 5 == 0 else 1.0))
            put(a, x, 3 + sag, hexc("d8b45c") if x == x0 or x == x0 + w - 1 else hexc(col))
    return outline(a)


def swing_set():
    a = canvas(56, 40)
    pole = hexc("a5443e")
    for (x0, x1) in ((4, 10), (46, 52)):
        for y in range(4, 40):
            t = (y - 4) / 36
            put(a, x0 + (1 - t) * 3, y, pole)
            put(a, x1 - (1 - t) * 3, y, pole)
    rect(a, 6, 3, 44, 2, hexc("c25a50"))
    for sx in (16, 34):
        for y in range(5, 30):
            put(a, sx, y, hexc("8a8478"))
            put(a, sx + 6, y, hexc("8a8478"))
        rect(a, sx - 1, 29, 9, 2, hexc("6b4a3a"))
    return outline(a)


def apple():
    a = canvas(4, 4)
    rect(a, 0, 1, 4, 3, hexc("b8423a"))
    put(a, 2, 0, hexc("4f7340"))
    put(a, 1, 1, hexc("e07a6a"))
    return a
