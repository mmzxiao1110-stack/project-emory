"""Trees, bushes and plants drawn the traditional 2D pixel-art way: leaf clumps with flat bands
of colour (highlight, base, shadow), lit from the top left, with a dark outline. No noise.

Every tree, bush and plant in the game comes from here (the street, the garden, the house
plants). Each function returns an RGBA numpy array (h, w, 4) with values 0..255.
"""
import math
import random
import numpy as np

LIGHT = np.array([-0.62, -0.78])


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# palettes: outline, deep shadow, shadow, base, highlight, top highlight
PALETTES = {
    "oak":    ["1f3a24", "2d5233", "3d6b3f", "558a4c", "74a85a", "9cc66e"],
    "light":  ["24432a", "34603a", "467b47", "5f9a54", "80b665", "a6d27e"],
    "far":    ["5e8a6c", "6a977a", "77a386", "86b092", "95bd9f", "a6c9ad"],
    "mid":    ["2a4a32", "3a6142", "4c7a4f", "64945c", "82ad6c", "a2c682"],
    "pine":   ["15301f", "1f4229", "2b5634", "3a6c40", "4f8550", "6a9e62"],
    "willow": ["274a2c", "38623a", "4b7d48", "64985a", "84b26c", "a5ca85"],
    "bush":   ["1d3a22", "2b5030", "3b683c", "52834c", "6e9e5c", "8fba70"],
    "trunk":  ["2a1d16", "3d2a1f", "553b2b", "6e4d36", "86603f", "9c7550"],
    "birch":  ["3a3530", "8f8a80", "c9c4b8", "e2ddd0", "f1ede2", "faf8f0"],
}


class Img:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), float)

    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = c
            self.a[y, x, 3] = 255

    def get(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.a[int(y), int(x), 3] > 0


def clump(img, cx, cy, r, pal, ry=None):
    """One round clump of leaves, banded: highlight top-left, shadow bottom-right."""
    ry = ry or r
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / ry
            d = dx * dx + dy * dy
            if d > 1.0:
                continue
            v = dx * LIGHT[0] + dy * LIGHT[1]        # +1 toward the light
            if v > 0.55 and d > 0.15:
                c = pal[5] if v > 0.8 and d > 0.45 else pal[4]
            elif v > -0.2:
                c = pal[3]
            elif v > -0.65:
                c = pal[2]
            else:
                c = pal[1]
            # the rim facing away from the light is darker still
            if d > 0.78 and v < -0.1:
                c = pal[1]
            img.px(x, y, hx(c))


def outline(img, color):
    a = img.a[:, :, 3] > 0
    pad = np.pad(a, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = a & ~inner
    img.a[edge, :3] = hx(color)
    return img


def trunk(img, cx, y_top, y_bot, w0, w1, pal=PALETTES["trunk"], branches=2, seed=0):
    rnd = random.Random(seed)
    for y in range(int(y_top), int(y_bot)):
        f = (y - y_top) / max(1, y_bot - y_top)
        tw = w0 + (w1 - w0) * f
        x0, x1 = int(round(cx - tw / 2)), int(round(cx + tw / 2))
        for x in range(x0, x1 + 1):
            k = (x - x0) / max(1, x1 - x0)
            c = pal[4] if k < 0.3 else (pal[3] if k < 0.7 else pal[2])
            img.px(x, y, hx(c))
        img.px(x1, y, hx(pal[1]))
    # roots
    for sx in (-1, 1):
        for i in range(3):
            img.px(cx + sx * (w1 / 2 + i), y_bot - 1 - (i // 2), hx(pal[2]))
    # a couple of branches into the crown
    for b in range(branches):
        sx = -1 if b % 2 == 0 else 1
        x, y = cx, y_top + rnd.uniform(0, 4)
        for i in range(int(rnd.uniform(5, 8))):
            x += sx * 0.8
            y -= 1
            img.px(x, y, hx(pal[3]))
            img.px(x + sx, y, hx(pal[2]))


def deciduous(w, h, pal="oak", trunk_h=None, seed=1, crown=1.0, outline_col=None):
    """A round leafy tree: a dome of clumps on a trunk."""
    p = PALETTES[pal]
    img = Img(w, h)
    rnd = random.Random(seed)
    trunk_h = trunk_h or int(h * 0.32)
    crown_h = h - trunk_h + 3
    cx = w / 2
    trunk(img, cx, h - trunk_h - 4, h, max(2, w * 0.07), max(3, w * 0.11), seed=seed)
    R = min(w * 0.46, crown_h * 0.5) * crown
    ccy = crown_h * 0.52
    # clumps: an outer ring and a few in the middle, drawn from the back (top) down
    clumps = []
    n = max(5, int(w / 6))
    for i in range(n):
        ang = math.pi * (1.05 + 0.9 * i / (n - 1)) if n > 1 else math.pi * 1.5
        rr = R * rnd.uniform(0.3, 0.42)
        clumps.append((cx + math.cos(ang) * R * 0.62, ccy + math.sin(ang) * R * 0.55, rr))
    for i in range(n - 1):
        ang = math.pi * (0.1 + 0.8 * i / max(1, n - 2))
        rr = R * rnd.uniform(0.32, 0.44)
        clumps.append((cx + math.cos(ang) * R * 0.6, ccy + math.sin(ang) * R * 0.42, rr))
    for i in range(3):
        clumps.append((cx + rnd.uniform(-0.3, 0.3) * R, ccy + rnd.uniform(-0.25, 0.25) * R, R * rnd.uniform(0.42, 0.52)))
    clumps.sort(key=lambda c: c[1] - c[2] * 0.2)
    # a dark mass behind, so gaps between clumps read as depth, not holes
    clump(img, cx, ccy + 1, R * 0.92, [p[1]] * 6, ry=R * 0.78)
    for (x, y, r) in clumps:
        clump(img, x, y, r, p)
    return outline(img, outline_col or p[0]).a


def pine(w, h, pal="pine", tiers=5, seed=2):
    """A conifer: stacked jagged tiers, shaded light left, dark right."""
    p = PALETTES[pal]
    img = Img(w, h)
    cx = (w - 1) / 2
    trunk(img, cx, h - 7, h, 2, 3, branches=0, seed=seed)
    top, bottom = 1, h - 5
    for t in range(tiers):
        ty0 = top + (bottom - top) * t / (tiers + 0.8)
        ty1 = top + (bottom - top) * (t + 1.6) / (tiers + 0.8)
        half_max = (w / 2 - 1) * (0.42 + 0.58 * (t + 1) / tiers)
        for y in range(int(ty0), int(min(ty1, bottom))):
            f = (y - ty0) / max(1, ty1 - ty0)
            half = half_max * f
            # saw-tooth edge
            half += (1.2 if (y + t) % 3 == 0 else 0) - 0.6
            for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
                side = (x - cx) / max(half, 1)
                if side < -0.45:
                    c = p[4] if f < 0.85 else p[3]
                elif side < 0.2:
                    c = p[3]
                elif side < 0.65:
                    c = p[2]
                else:
                    c = p[1]
                if f > 0.88:
                    c = p[1]                 # shadow under each tier
                img.px(x, y, hx(c))
        img.px(cx, ty0, hx(p[5]))
    return outline(img, p[0]).a


def willow(w, h, pal="willow", seed=3):
    p = PALETTES[pal]
    img = Img(w, h)
    rnd = random.Random(seed)
    cx = w / 2
    trunk(img, cx, h * 0.35, h, 3, 5, seed=seed)
    R = w * 0.42
    clump(img, cx, h * 0.3, R, p, ry=h * 0.24)
    clump(img, cx - R * 0.5, h * 0.36, R * 0.55, p, ry=h * 0.16)
    clump(img, cx + R * 0.5, h * 0.36, R * 0.55, p, ry=h * 0.16)
    # hanging strands
    for x in range(int(cx - R * 1.05), int(cx + R * 1.05), 2):
        y0 = h * 0.38 + rnd.uniform(0, 3)
        ln = rnd.uniform(h * 0.25, h * 0.5)
        side = (x - cx) / R
        for y in range(int(y0), int(min(h - 3, y0 + ln))):
            c = p[4] if side < -0.3 else (p[3] if side < 0.3 else p[2])
            img.px(x, y, hx(c))
    return outline(img, p[0]).a


def birch(w, h, seed=4):
    p = PALETTES["light"]
    img = Img(w, h)
    rnd = random.Random(seed)
    cx = w / 2
    bp = PALETTES["birch"]
    trunk(img, cx, h * 0.3, h, 2, 3, pal=bp, branches=1, seed=seed)
    for y in range(int(h * 0.35), h - 2, 4):
        img.px(cx - 1 + (y // 4) % 2, y, hx(bp[0]))
    R = w * 0.4
    for i in range(6):
        clump(img, cx + rnd.uniform(-0.45, 0.45) * R, h * rnd.uniform(0.14, 0.4), R * rnd.uniform(0.38, 0.5), p)
    return outline(img, p[0]).a


def bush(w, h, pal="bush", seed=5, flowers=None):
    p = PALETTES[pal]
    img = Img(w, h)
    rnd = random.Random(seed)
    n = max(3, w // 7)
    pts = []
    for i in range(n):
        x = w * (0.2 + 0.6 * i / max(1, n - 1)) + rnd.uniform(-1, 1)
        pts.append((x, h * rnd.uniform(0.45, 0.6), min(h * 0.45, w * 0.24) * rnd.uniform(0.85, 1.1)))
    pts.append((w / 2, h * 0.38, min(h * 0.4, w * 0.28)))
    pts.sort(key=lambda c: c[1])
    for (x, y, r) in pts:
        clump(img, x, y, r, p)
    # flat bottom
    for x in range(w):
        for y in range(h - 2, h):
            if img.get(x, y - 2):
                img.px(x, y, hx(p[1]))
    if flowers:
        for i in range(max(3, w // 4)):
            x, y = rnd.randint(2, w - 3), rnd.randint(2, h - 4)
            if img.get(x, y) and img.get(x, y + 1):
                img.px(x, y, hx(flowers))
    return outline(img, p[0]).a


def fern(w=16, h=10, pal="bush", seed=6):
    p = PALETTES[pal]
    img = Img(w, h)
    rnd = random.Random(seed)
    for k in range(7):
        ang = math.pi * (0.14 + 0.72 * k / 6)
        ln = rnd.uniform(h * 0.65, h * 0.95)
        for i in range(int(ln)):
            f = i / ln
            x = w / 2 + math.cos(ang) * i * 1.1
            y = h - 1 - math.sin(ang) * i + f * f * 2.5
            img.px(x, y, hx(p[4] if k < 3 else p[3]))
            if i % 2 == 1:
                img.px(x, y - 1, hx(p[2] if k >= 3 else p[3]))
    return outline(img, p[0]).a


def grass_clump(w=12, h=16, pal="bush", seed=7):
    p = PALETTES[pal]
    img = Img(w, h)
    rnd = random.Random(seed)
    for k in range(9):
        x0 = rnd.uniform(2, w - 3)
        lean = rnd.uniform(-0.35, 0.35)
        ln = rnd.uniform(h * 0.5, h - 1)
        for i in range(int(ln)):
            img.px(x0 + lean * i, h - 1 - i, hx(p[4] if lean < 0 else p[3]))
    return outline(img, p[1]).a


def forest_wall(w=320, h=48, seed=7):
    """The far edge of the park: flat layered silhouettes, lighter with distance."""
    img = Img(w, h)
    rnd = random.Random(seed)
    back, front = PALETTES["far"][4], PALETTES["far"][2]
    for layer, col, top0 in ((0, back, 4), (1, front, 12)):
        x = -12
        while x < w + 12:
            if rnd.random() < 0.35:
                r = rnd.uniform(5, 8)
                top = top0 + rnd.uniform(0, 6)
                for xx in range(int(x - r), int(x + r) + 1):
                    yt = top + abs(xx - x) * 2.0
                    for y in range(int(yt), h):
                        img.px(xx % w, y, hx(col))
            else:
                r = rnd.uniform(8, 14)
                top = top0 + rnd.uniform(2, 10)
                for xx in range(int(x - r), int(x + r) + 1):
                    d = (xx - x) / r
                    yt = top + r * 0.75 * (1 - math.sqrt(max(0.0, 1 - d * d)))
                    for y in range(int(yt), h):
                        img.px(xx % w, y, hx(col))
                    # a lit rim on the left of each crown
                    if layer == 1 and d < -0.3:
                        img.px(xx % w, int(yt), hx(PALETTES["far"][4]))
            x += rnd.uniform(8, 14)
    return img.a
