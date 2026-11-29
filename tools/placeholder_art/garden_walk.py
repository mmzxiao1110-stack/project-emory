"""The walk to school, close up: a huge forest, a garden park with roses, stone lanterns and a
pavilion, a cream flagstone path, a rose bed and lily pond in front, and passing cars as dark,
out-of-focus shapes nearest the camera. Coloured with tools/palette/walk.json (picked from the
reference garden picture).

  python tools/placeholder_art/garden_walk.py

Writes assets/street/gw_*.png. scripts/rooms/street.gd puts them together. The camera is
zoomed 2x on the walk, so the screen shows 120 x 68 game pixels:

  y   0..40   sky, the far forest, the huge trees (their canopies go off the top)
  y  25..38   the rose hedge behind Claire
  y  36..53   the flagstone path (Claire's feet at y 45)
  y  50..68   the rose bed and the pond, then the cars going past in front

Light (all additive, none of it painted into the art):
  gw_shafts.png   beams of sun slanting through the canopy
  gw_dapple.png   a light texture: sun through leaves (Godot PointLight2D)
  gw_*_glow.png   a soft glow around the brightest leaves and flowers (the "bloom")
  gw_lantern_glow.png
The normal maps (gw_*_n.png) come from the Pixel Art Lighter: tools/pixel_lighter/make_normals.js.
"""
import math
import os
import random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "palette"))
import recolour  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "assets", "street")
PAL = recolour.load_palette("walk")


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# colour ramps, outline/darkest first
LEAF = ["1a2a30", "205d58", "2e6856", "3d785e", "4e976c", "6dad7d", "98c098", "b7d19b", "d3d8b8"]
FAR = ["2f6167", "3a7064", "468165", "548f79", "6dad7d", "8ea39a"]
CYPRESS = ["1a2a30", "205d58", "2e6856", "3a7064", "468165", "60a274"]
BARK = ["1a2a30", "2e4654", "38515e", "546468", "737a7d", "8ea39a"]
STONE = ["546468", "737a7d", "808e8e", "b0ada6", "bfc0b4", "d3d8b8", "ebe7c5", "f0f1f1"]
WATER = ["1a2a30", "205d58", "2f6167", "548f79", "97c2cd", "a9d1d8", "dbe7e6"]
ROSE = ["7a3434", "c9505f", "e07a8c", "f2aab6"]
WHITE = ["bfc0b4", "dbe7e6", "f0f1f1"]
ROOF = ["7a3434", "a8463e", "c9505f"]
SKY = ["97c2cd", "a9d1d8", "cbdbd8", "dbe7e6", "f0f1f1"]
LIGHT = np.array([-0.62, -0.78])


class Canvas:
    """RGBA canvas. wrap=True makes it tile left to right (things drawn off one edge come back
    in on the other)."""

    def __init__(self, w, h, wrap=False):
        self.w, self.h, self.wrap = w, h, wrap
        self.a = np.zeros((h, w, 4), float)

    def px(self, x, y, c, alpha=255):
        x, y = int(math.floor(x)), int(math.floor(y))
        if self.wrap:
            x %= self.w
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = hx(c) if isinstance(c, str) else c
            self.a[y, x, 3] = alpha

    def on(self, x, y):
        x, y = int(x), int(y)
        if self.wrap:
            x %= self.w
        return 0 <= x < self.w and 0 <= y < self.h and self.a[y, x, 3] > 0

    def rect(self, x, y, w, h, c):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                self.px(i, j, c)

    def save(self, name, snap=True):
        a = self.a.copy()
        if snap:
            a = recolour.recolour(a, PAL)
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))
        return a


def outline(cv, colour="1a2a30", only_bottom=False):
    a = cv.a[:, :, 3] > 0
    if cv.wrap:
        l, r = np.roll(a, 1, 1), np.roll(a, -1, 1)
    else:
        p = np.pad(a, ((0, 0), (1, 1)))
        l, r = p[:, :-2], p[:, 2:]
    pv = np.pad(a, ((1, 1), (0, 0)))
    u, d = pv[:-2], pv[2:]
    edge = a & ~(l & r & u & d) if not only_bottom else a & ~d
    cv.a[edge, :3] = hx(colour)


def cluster(cv, cx, cy, r, ramp, shade, ry=None):
    """A clump of leaves lit from the top left. shade 0 (sunlit top) .. 1 (underneath)."""
    ry = ry or r
    n = len(ramp)
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / ry
            d = dx * dx + dy * dy
            if d > 1.0:
                continue
            v = dx * LIGHT[0] + dy * LIGHT[1]
            k = (n - 2.5) - shade * (n - 2.0) + (1.6 if v > 0.5 else (0.6 if v > -0.1 else -1.0))
            if d > 0.72 and v < 0.0:
                k -= 1.0
            cv.px(x, y, ramp[int(np.clip(round(k), 1, n - 1))])


def canopy(cv, cx, cy, rx, ry, ramp, rnd, big=None, top_shade=0.0):
    """A big bumpy canopy made of many clusters, darker underneath."""
    big = big or max(4.0, rx / 5)
    blobs = []
    for _ in range(int(rx * ry / (big * big) * 2.2)):
        ang = rnd.uniform(0, 2 * math.pi)
        rad = math.sqrt(rnd.uniform(0, 1))
        blobs.append((cx + math.cos(ang) * rad * rx * 0.8, cy + math.sin(ang) * rad * ry * 0.8, rnd.uniform(big * 0.75, big * 1.3)))
    n_edge = max(10, int(2 * math.pi * rx / (big * 1.2)))
    for i in range(n_edge):
        ang = 2 * math.pi * (i + rnd.uniform(-0.25, 0.25)) / n_edge
        rr = rnd.uniform(0.82, 0.98)
        blobs.append((cx + math.cos(ang) * rx * rr, cy + math.sin(ang) * ry * rr, rnd.uniform(big * 0.6, big * 1.0)))
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 0.8:
                cv.px(x, y, ramp[1])
    blobs.sort(key=lambda b: b[1])
    for (x, y, r) in blobs:
        shade = np.clip((y - (cy - ry)) / (2 * ry), 0, 1) * 0.95 + top_shade
        cluster(cv, x, y, r, ramp, float(np.clip(shade, 0, 1)))


def trunk(cv, cx, y0, y1, w, rnd, flare=1.0):
    """A trunk from y0 (top) to y1 (ground), with a root flare, lit on the left."""
    for y in range(int(y0), int(y1)):
        f = (y - y0) / max(1, y1 - y0)
        half = w / 2 + (max(0.0, f - 0.75) / 0.25) ** 2 * w * 0.8 * flare
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            k = (x - (cx - half)) / max(1, 2 * half)
            c = BARK[4] if k < 0.22 else (BARK[3] if k < 0.55 else (BARK[2] if k < 0.85 else BARK[1]))
            # long vertical grooves in the bark, broken now and then
            groove = (int(x - cx + 50) * 7) % 5 == 0 and (y * 3 + int(x) * 11) % 17 > 3
            if groove and 0.12 < k < 0.92:
                c = BARK[max(1, BARK.index(c) - 1)]
            cv.px(x, y, c)
    # a couple of limbs reaching up into the canopy
    for side in (-1, 1):
        x, y = cx + side * w * 0.2, y0 + 6
        for i in range(int(w * 1.4)):
            x += side * rnd.uniform(0.5, 1.1)
            y -= 1
            for t in range(max(1, int(w * 0.28 * (1 - i / (w * 1.6))))):
                cv.px(x + t, y, BARK[2] if t else BARK[3])


def gauss_alpha(cv, radius):
    im = Image.fromarray(cv.a[:, :, 3].astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius))
    return np.array(im, float)


# --------------------------------------------------------------------------- sky
def sky():
    cv = Canvas(120, 68)
    for y in range(68):
        t = min(1.0, y / 44)
        k = t * (len(SKY) - 2)
        for x in range(120):
            b = (((x * 7 + y * 3) % 4) / 4.0) * 0.9        # dithered bands
            cv.px(x, y, SKY[int(min(len(SKY) - 2, k + b))])
    cv.save("gw_sky")


def cloud(name, w, h, seed):
    rnd = random.Random(seed)
    cv = Canvas(w, h)
    puffs = [(rnd.uniform(w * 0.15, w * 0.85), rnd.uniform(h * 0.45, h * 0.75), rnd.uniform(h * 0.22, h * 0.42)) for _ in range(9)]
    puffs.sort(key=lambda p: p[1])
    for (cx, cy, r) in puffs:
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r * 1.2), int(cx + r * 1.2) + 1):
                dx, dy = (x + 0.5 - cx) / (r * 1.2), (y + 0.5 - cy) / r
                d = dx * dx + dy * dy
                if d > 1 or y > h * 0.8:
                    continue
                v = -dy * 0.8 - dx * 0.4
                c = WHITE[2] if v > 0.1 else (WHITE[1] if v > -0.45 else SKY[2])
                cv.px(x, y, c)
    cv.save(name)


# --------------------------------------------------------------------------- the forest
def forest_far(w=320, h=56, seed=3):
    """The back wall of the forest: tall dark cypresses and soft round crowns, a little hazy."""
    rnd = random.Random(seed)
    cv = Canvas(w, h, wrap=True)
    x = 0.0
    items = []
    while x < w:
        if rnd.random() < 0.45:
            items.append(("cyp", x, rnd.uniform(34, 52), rnd.uniform(7, 11)))
            x += rnd.uniform(8, 14)
        else:
            items.append(("round", x, rnd.uniform(18, 30), rnd.uniform(12, 18)))
            x += rnd.uniform(14, 22)
    rnd.shuffle(items)
    items.sort(key=lambda t: t[0] == "cyp")
    for kind, cx, tall, wid in items:
        if kind == "round":
            canopy(cv, cx, h - tall * 0.55, wid, tall * 0.55, FAR, rnd, big=4)
        else:
            top = h - tall
            for y in range(int(top), h):
                f = max(0.0, (y - top) / tall)
                half = wid / 2 * (math.sin(min(1.0, f * 1.6) * math.pi / 2) ** 0.8) * (1 - 0.25 * max(0, f - 0.7))
                for xx in range(int(round(cx - half)), int(round(cx + half)) + 1):
                    k = (xx - (cx - half)) / max(1, 2 * half)
                    c = CYPRESS[4] if k < 0.3 else (CYPRESS[3] if k < 0.65 else CYPRESS[2])
                    if (xx * 3 + y * 5) % 9 == 0:
                        c = CYPRESS[2] if k < 0.5 else CYPRESS[1]
                    cv.px(xx, y, c)
    cv.rect(0, h - 10, w, 10, FAR[1])
    for x in range(w):                                     # soft bumps where it meets the lawn
        for y in range(h - 10, h - 10 + int(2 + 2 * math.sin(x * 0.4) + 2 * math.sin(x * 0.13))):
            cv.px(x, y, FAR[2])
    return cv.save("gw_forest_far")


def forest_big(w=480, h=88, seed=5):
    """Huge trees close behind the park: thick trunks and canopies that go off the top of the
    screen, with gaps between them where the far forest and the sky show."""
    rnd = random.Random(seed)
    cv = Canvas(w, h, wrap=True)
    trees = []
    x = 20.0
    while x < w - 10:
        trees.append((x, rnd.uniform(11, 17), rnd.uniform(46, 64), rnd.uniform(26, 36)))
        x += rnd.uniform(95, 140)
    # canopies first (behind), then trunks over the canopy bottoms, then the lawn
    for (cx, tw, rx, ry) in trees:
        canopy(cv, cx + rnd.uniform(-8, 8), h - 40 - ry * 0.35, rx, ry, LEAF, rnd, big=7)
    for (cx, tw, rx, ry) in trees:
        trunk(cv, cx, h - 40, h - 6, tw, rnd)
        # a low hanging bough beside the trunk
        canopy(cv, cx + rnd.choice([-1, 1]) * rx * 0.5, h - 34, rx * 0.32, ry * 0.3, LEAF, rnd, big=5, top_shade=0.1)
    outline(cv, LEAF[0])
    # the lawn at their feet, with rose bushes
    for x in range(w):
        top = h - 8 + int(1.5 * math.sin(x * 0.21) + math.sin(x * 0.07))
        for y in range(top, h):
            c = LEAF[5] if y == top else (LEAF[4] if (x * 7 + y * 3) % 5 else LEAF[3])
            cv.px(x, y, c)
    for i in range(14):
        bx, by = rnd.uniform(0, w), h - rnd.uniform(4, 7)
        canopy(cv, bx, by, rnd.uniform(5, 8), 4, LEAF, rnd, big=2.6)
        for _ in range(5):
            fx, fy = bx + rnd.uniform(-5, 5), by + rnd.uniform(-3, 1)
            col = rnd.choice([ROSE, ROSE, WHITE])
            cv.px(fx, fy, col[-1])
            cv.px(fx + 1, fy, col[-2])
    return cv.save("gw_forest_big")


# --------------------------------------------------------------------------- the park behind the hedge
def pavilion():
    """A garden pavilion with a red tiled roof and turned-up eaves."""
    w, h = 50, 54
    cv = Canvas(w, h)
    cx = w / 2
    # floor and steps
    cv.rect(6, h - 6, w - 12, 3, STONE[5])
    cv.rect(4, h - 3, w - 8, 3, STONE[4])
    cv.rect(4, h - 1, w - 8, 1, STONE[2])
    # dark inside, pillars, railing
    cv.rect(9, 24, w - 18, h - 30, "2e4654")
    for px_ in (9, 19, w - 21, w - 11):
        cv.rect(px_, 22, 3, h - 28, STONE[6])
        cv.rect(px_ + 2, 22, 1, h - 28, STONE[4])
    for x in range(9, w - 9):
        cv.px(x, h - 14, STONE[6])
        if x % 3 == 0:
            for y in range(h - 13, h - 6):
                cv.px(x, y, STONE[5])
    # roof: a swept cone of red tiles, eaves curling up at the ends
    for y in range(4, 25):
        f = (y - 4) / 21
        half = 4 + f ** 1.4 * (w / 2 - 1)
        for x in range(int(cx - half), int(cx + half) + 1):
            k = (x - (cx - half)) / (2 * half)
            c = ROOF[2] if k < 0.35 else (ROOF[1] if k < 0.75 else ROOF[0])
            if (y - 4) % 3 == 2:
                c = ROOF[0] if k > 0.3 else ROOF[1]
            cv.px(x, y, c)
    for s in (-1, 1):                                     # upturned tips
        for i in range(4):
            cv.px(cx + s * (w / 2 - 1 - i * 0.3), 24 - i, ROOF[1])
    cv.rect(int(cx) - 1, 0, 3, 5, STONE[1])                # finial
    cv.px(cx, 0, STONE[5])
    cv.rect(6, 24, w - 12, 2, "1a2a30")                    # shadow under the eaves
    outline(cv)
    cv.save("gw_pavilion")


def stone_lantern(name="gw_lantern", h=20):
    """A stone garden lantern; its window is lit (it glows in the game)."""
    w = 13
    cv = Canvas(w, h)
    cx = w // 2
    cv.rect(cx - 2, h - 3, 5, 3, STONE[2])                 # base
    cv.rect(cx - 3, h - 2, 7, 2, STONE[1])
    cv.rect(cx - 1, h - 9, 3, 6, STONE[3])                 # post
    cv.px(cx + 1, h - 8, STONE[1])
    cv.rect(cx - 3, h - 11, 7, 2, STONE[3])                # light box
    cv.rect(cx - 3, h - 15, 7, 4, STONE[2])
    cv.rect(cx - 1, h - 14, 3, 2, "ffe9a8")                # its light
    for y in range(h - 19, h - 15):                        # cap
        half = 1 + (y - (h - 19)) * 1.4
        for x in range(int(cx - half), int(cx + half) + 1):
            cv.px(x, y, STONE[3] if x < cx else STONE[1])
    cv.px(cx, h - 20, STONE[3])
    outline(cv, "38515e")
    cv.rect(cx - 1, h - 14, 3, 2, "fff6dc")
    cv.save(name)


def lantern_tower():
    """A tall stone tower lantern, like a little lighthouse."""
    w, h = 14, 42
    cv = Canvas(w, h)
    cx = w // 2
    for y in range(8, h):
        half = 4 + (y - 8) / (h - 8) * 2
        for x in range(int(cx - half), int(cx + half) + 1):
            k = (x - (cx - half)) / (2 * half)
            c = STONE[3] if k < 0.3 else (STONE[2] if k < 0.7 else STONE[1])
            if (x * 3 + y * 5) % 13 == 0:
                c = STONE[1]
            cv.px(x, y, c)
    for y in (14, 24, 34):
        cv.rect(cx - 6, y, 13, 1, STONE[4])
        cv.rect(cx - 6, y + 1, 13, 1, STONE[1])
    cv.rect(cx - 2, 10, 4, 3, "ffe9a8")
    cv.rect(cx - 1, 18, 2, 4, "2e4654")
    for y in range(2, 9):
        half = (y - 1) * 0.9
        for x in range(int(cx - half), int(cx + half) + 1):
            cv.px(x, y, STONE[3] if x < cx else STONE[1])
    cv.px(cx, 1, STONE[4])
    outline(cv, "38515e")
    cv.rect(cx - 2, 10, 4, 3, "fff6dc")
    cv.save("gw_lantern_tower")


def fountain():
    """A two-tier stone fountain with water falling from bowl to bowl. 2 frames (the water
    moves)."""
    w, h = 28, 30
    frames = []
    for k in range(2):
        cv = Canvas(w, h)
        cx = w / 2

        def bowl(y, half, depth):
            for yy in range(y, y + depth):
                hh = half - (yy - y) * 1.2
                for x in range(int(cx - hh), int(cx + hh)):
                    kx = (x - (cx - hh)) / (2 * hh)
                    cv.px(x, yy, STONE[4] if yy == y else (STONE[3] if kx < 0.4 else (STONE[2] if kx < 0.8 else STONE[1])))
            for x in range(int(cx - half + 1), int(cx + half - 1)):
                cv.px(x, y, WATER[4] if (x + k) % 4 else WATER[6])

        bowl(h - 6, 13, 6)                                    # the basin
        cv.rect(cx - 2, 12, 4, h - 18, STONE[2])              # the stem
        cv.rect(cx - 2, 12, 1, h - 18, STONE[3])
        bowl(12, 9, 4)                                        # the upper bowl
        cv.rect(cx - 1, 5, 2, 7, STONE[2])
        bowl(5, 3, 2)
        cv.px(cx, 1, WATER[6])
        cv.px(cx - 1, 3 - k, WATER[5])
        for side in (-1, 1):                                  # water falling over the rims
            for y in range(13, h - 6):
                x = cx + side * (8 + (y - 13) * 0.25)
                if (y + k) % 3:
                    cv.px(x, y, WATER[5] if (y + k) % 2 else WATER[6])
            for y in range(6, 12):
                x = cx + side * (3 + (y - 6) * 0.5)
                if (y + k) % 2:
                    cv.px(x, y, WATER[6])
        outline(cv, "38515e")
        frames.append(cv)
    sheet = Canvas(w * 2, h)
    for i, f in enumerate(frames):
        sheet.a[:, i * w:(i + 1) * w] = f.a
    sheet.save("gw_fountain")


def cypress(name="gw_cypress", h=50, seed=4):
    rnd = random.Random(seed)
    w = 14
    cv = Canvas(w, h)
    cx = w / 2
    for y in range(h - 4):
        f = y / (h - 4)
        half = (w / 2 - 1) * (math.sin(min(1.0, f * 1.5) * math.pi / 2) ** 0.7) * (1 - 0.2 * max(0, f - 0.75))
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            k = (x - (cx - half)) / max(1, 2 * half)
            c = CYPRESS[5] if k < 0.2 else (CYPRESS[4] if k < 0.5 else (CYPRESS[3] if k < 0.8 else CYPRESS[2]))
            if rnd.random() < 0.18:
                c = CYPRESS[2]
            cv.px(x, y, c)
    cv.rect(int(cx) - 1, h - 4, 2, 4, BARK[2])
    outline(cv)
    cv.save(name)


def rose_bush(name, w, h, seed, white=False):
    rnd = random.Random(seed)
    cv = Canvas(w, h)
    canopy(cv, w / 2, h * 0.55, w / 2 - 1, h * 0.45, LEAF, rnd, big=max(2.5, w / 7))
    outline(cv)
    for _ in range(int(w * h / 18)):
        x, y = rnd.uniform(2, w - 3), rnd.uniform(1, h * 0.8)
        if not cv.on(x, y):
            continue
        col = WHITE if (white or rnd.random() < 0.25) else ROSE
        cv.px(x, y, col[-1])
        cv.px(x + 1, y, col[-2])
        cv.px(x, y + 1, col[-2])
        cv.px(x + 1, y + 1, col[-3] if len(col) > 2 else col[0])
    cv.save(name)


# --------------------------------------------------------------------------- the path
def hedge(w=96, h=16, seed=8):
    """The low clipped hedge behind the path, full of roses, with a stone post."""
    rnd = random.Random(seed)
    cv = Canvas(w, h, wrap=True)
    for x in range(w):
        top = 3 + int(1.2 * math.sin(x * 0.5) + 0.8 * math.sin(x * 0.19 + 1))
        for y in range(top, h):
            f = (y - top) / (h - top)
            k = 6 if y == top else (5 if f < 0.2 else (4 if f < 0.5 else (3 if f < 0.8 else 2)))
            if (x * 5 + y * 7) % 13 == 0:
                k -= 1
            cv.px(x, y, LEAF[k])
    for i in range(int(w / 3)):
        x, y = rnd.uniform(0, w), rnd.uniform(3, h - 5)
        col = ROSE if rnd.random() < 0.7 else WHITE
        cv.px(x, y, col[-1])
        cv.px(x + 1, y, col[-2])
        cv.px(x, y + 1, col[-2])
    outline(cv, LEAF[0])
    cv.save("gw_hedge")


def paving(w=64, h=17, seed=9):
    """Cream flagstones of different sizes, wider than deep (we see them at an angle)."""
    rnd = random.Random(seed)
    pts = [(rnd.uniform(0, w), rnd.uniform(0, h)) for _ in range(13)]
    tone = [rnd.choice([6, 6, 6, 5, 7, 4]) for _ in pts]
    cv = Canvas(w, h, wrap=True)
    for y in range(h):
        for x in range(w):
            ds = []
            for i, (sx, sy) in enumerate(pts):
                dx = min(abs(x + 0.5 - sx), w - abs(x + 0.5 - sx))
                ds.append(((dx / 1.8) ** 2 + (y + 0.5 - sy) ** 2, i))
            ds.sort()
            gap = math.sqrt(ds[1][0]) - math.sqrt(ds[0][0])
            i = ds[0][1]
            if gap < 0.55:
                c = "98c098" if (x * 3 + y) % 5 == 0 else STONE[3]   # joints, a little moss
            else:
                c = STONE[tone[i]]
                sx, sy = pts[i]
                if gap < 1.3:                                         # bevelled edges
                    c = STONE[7] if y < sy else STONE[4]
            cv.px(x, y, c)
    for x in range(w):                                     # shadow of the hedge, the edge stones
        cv.px(x, 0, STONE[2])
        cv.px(x, 1, STONE[3] if x % 2 else STONE[4])
        cv.px(x, h - 2, STONE[5])
        cv.px(x, h - 1, STONE[1])
    for x in range(0, w, 8):
        cv.px(x, h - 2, STONE[2])
    cv.save("gw_paving")


def puddle(name, w=26, dark=False):
    cv = Canvas(w, 5)
    for y in range(5):
        for x in range(w):
            if ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - 2.5) / 2.5) ** 2 <= 1:
                c = ("2e4654" if y < 2 else "38515e") if dark else (SKY[1] if y < 2 else (SKY[0] if y < 4 else WATER[3]))
                cv.px(x, y, c)
    if not dark:
        cv.rect(int(w / 2) - 4, 1, 5, 1, WHITE[2])
    cv.save(name)


def drain():
    cv = Canvas(14, 5)
    cv.rect(0, 0, 14, 5, STONE[2])
    for x in range(1, 13, 2):
        cv.rect(x, 1, 1, 3, "1a2a30")
    cv.save("gw_drain")


def bench():
    """A stone garden bench."""
    cv = Canvas(26, 12)
    cv.rect(0, 3, 26, 3, STONE[6])
    cv.rect(0, 6, 26, 1, STONE[3])
    for x in (2, 20):
        cv.rect(x, 7, 4, 5, STONE[4])
        cv.rect(x + 3, 7, 1, 5, STONE[2])
    cv.rect(1, 0, 24, 3, STONE[5])
    outline(cv, "546468")
    cv.save("gw_bench")


def lamp_post():
    """A garden lamp post (lit, it glows in the game)."""
    cv = Canvas(9, 34)
    cv.rect(3, 8, 2, 24, "2e4654")
    cv.rect(2, 31, 5, 3, "38515e")
    cv.rect(1, 2, 7, 6, "38515e")
    cv.rect(2, 3, 5, 4, "fff6dc")
    cv.rect(2, 0, 5, 2, "2e4654")
    outline(cv, "1a2a30")
    cv.rect(2, 3, 5, 4, "fff6dc")
    cv.save("gw_lamp_post")


# --------------------------------------------------------------------------- in front of the path
def front(w=320, h=22, seed=11):
    """The rose bed between the path and the road: big roses, ferns and white flowers."""
    rnd = random.Random(seed)
    cv = Canvas(w, h, wrap=True)
    for x in range(w):
        for y in range(5, h):
            cv.px(x, y, LEAF[2] if (x + y) % 4 else LEAF[1])
    bushes = sorted([(rnd.uniform(0, w), rnd.uniform(5, 14), rnd.uniform(6, 11)) for _ in range(46)], key=lambda b: b[1])
    for (bx, by, r) in bushes:
        canopy(cv, bx, by, r, r * 0.7, LEAF, rnd, big=3.2, top_shade=0.05)
    outline(cv, LEAF[0])
    for _ in range(150):
        x, y = rnd.uniform(0, w), rnd.uniform(2, h - 3)
        if not cv.on(x, y):
            continue
        if rnd.random() < 0.65:                            # roses: 3x3 with a darker heart
            col = ROSE if rnd.random() < 0.8 else WHITE
            for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
                cv.px(x + dx, y + dy, col[-1] if dy < 0 or dx < 0 else col[-2])
            cv.px(x, y, col[-3] if len(col) > 2 else col[0])
        else:
            cv.px(x, y, WHITE[2])
            cv.px(x + 1, y + 1, WHITE[1])
    cv.save("gw_front")


def pond(w=92, h=18, seed=12):
    """A lily pond with a stone rim, set into the rose bed."""
    rnd = random.Random(seed)
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            dx, dy = (x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h * 0.55) / (h * 0.5)
            d = dx * dx + dy * dy
            if d > 1:
                continue
            if d > 0.8:
                c = STONE[5] if dy < 0 else STONE[2]
            else:
                k = 2 if y < h * 0.4 else 1
                c = WATER[k + 1] if (x * 3 + y * 7) % 11 else WATER[4]
                if y < h * 0.3 and (x + y) % 5 == 0:
                    c = WATER[5]                            # the sky in it
            cv.px(x, y, c)
    for _ in range(16):                                    # lily pads, a few flowers
        x, y = rnd.uniform(w * 0.15, w * 0.85), rnd.uniform(h * 0.3, h * 0.85)
        if not cv.on(x, y):
            continue
        for dx in range(-2, 3):
            cv.px(x + dx, y, LEAF[5] if dx < 0 else LEAF[4])
        cv.px(x - 1, y - 1, LEAF[6])
        if rnd.random() < 0.3:
            cv.px(x, y - 1, ROSE[3])
    cv.save("gw_pond")


# --------------------------------------------------------------------------- cars, out of focus
def car_silhouette(name, kind):
    """A 1960s car as a dark, blurred shape (the camera isn't focused on it)."""
    W, H = 128, 48
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    base = H - 4
    body = {"sedan": [(6, base - 6), (6, base - 18), (24, base - 21), (38, base - 22), (50, base - 34), (88, base - 34),
                      (100, base - 22), (120, base - 19), (122, base - 6)],
            "wagon": [(5, base - 6), (5, base - 30), (14, base - 33), (84, base - 34), (98, base - 22), (120, base - 19), (122, base - 6)],
            "pickup": [(6, base - 6), (6, base - 22), (60, base - 22), (64, base - 36), (92, base - 36), (100, base - 22),
                       (120, base - 19), (122, base - 6)]}[kind]
    d.polygon(body, fill=235)
    for wx in (28, 100):
        d.ellipse((wx - 11, base - 16, wx + 11, base + 4), fill=255)
    d.line([(4, base - 12), (123, base - 12)], fill=255, width=2)
    a = np.array(img.filter(ImageFilter.GaussianBlur(1.7)), float)
    rgb = np.zeros((H, W, 3))
    rgb[:] = hx("1a2a30")
    # a faint cool sheen along the roof and the windows, so it still reads as a car
    win = Image.new("L", (W, H), 0)
    dw = ImageDraw.Draw(win)
    if kind == "sedan":
        dw.polygon([(54, base - 31), (84, base - 31), (94, base - 23), (44, base - 23)], fill=255)
    elif kind == "wagon":
        dw.polygon([(16, base - 30), (82, base - 31), (92, base - 23), (16, base - 23)], fill=255)
    else:
        dw.polygon([(68, base - 33), (89, base - 33), (95, base - 23), (66, base - 23)], fill=255)
    for wx in (28, 100):
        dw.ellipse((wx - 4, base - 9, wx + 4, base - 1), fill=150)      # hubcaps, faintly
    dw.line([(8, base - 14), (120, base - 14)], fill=110, width=1)     # the chrome strip
    wn = np.array(win.filter(ImageFilter.GaussianBlur(1.4)), float)[..., None] / 255
    rgb = rgb * (1 - wn * 0.75) + hx("546468") * wn * 0.75
    out = np.dstack([rgb, a * 0.94])
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))


# --------------------------------------------------------------------------- light
def shafts(w=240, h=130, seed=13):
    """Beams of sunlight slanting down through the canopy (drawn additively in the game)."""
    rnd = random.Random(seed)
    a = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(7):
        x0 = rnd.uniform(0, w)
        width = rnd.uniform(4, 14)
        slope = 0.42
        strength = rnd.uniform(0.35, 0.8)
        for off in (-w, 0, w):
            cx = x0 + off + yy * slope
            d = np.abs(xx - cx) / width
            a += np.exp(-d * d * 2.2) * strength
    fade = np.clip(yy / 30, 0, 1) * np.clip((h - yy) / 50, 0, 1)
    a = np.clip(a * fade, 0, 1)
    out = np.zeros((h, w, 4))
    out[..., :3] = hx("fff6dc")
    out[..., 3] = (np.round(a * 6) / 6) * 150                # in a few steps, so it stays pixel-ish
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(OUT, "gw_shafts.png"))


def dapple(size=128, seed=14):
    """Sun through the leaves, as a light texture: bright patches on dark. Tiles both ways."""
    rnd = random.Random(seed)
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size))
    for _ in range(46):
        cx, cy = rnd.uniform(0, size), rnd.uniform(0, size)
        rx = rnd.uniform(2.5, 9)
        ry = rx * rnd.uniform(0.45, 0.65)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d = ((xx - cx - ox) / rx) ** 2 + ((yy - cy - oy) / ry) ** 2
                a = np.maximum(a, np.where(d < 1, 1.0, np.where(d < 1.6, 0.55, 0)))
    im = Image.fromarray((a * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8))
    a = np.array(im, float)
    out = np.dstack([a, a, a, np.full_like(a, 255)])
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(OUT, "gw_dapple.png"))


def lantern_glow():
    s = 32
    yy, xx = np.mgrid[0:s, 0:s]
    d = np.hypot(xx + 0.5 - s / 2, yy + 0.5 - s / 2) / (s / 2)
    a = np.clip(1 - d, 0, 1) ** 2
    a = np.round(a * 5) / 5
    out = np.zeros((s, s, 4))
    out[..., :3] = hx("ffe9a8")
    out[..., 3] = a * 255
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(OUT, "gw_lantern_glow.png"))


def glow(name, threshold=0.78, radius=2.5, strength=1.0):
    """The bloom: a soft halo around the brightest pixels of a picture (added on top of it)."""
    src = np.array(Image.open(os.path.join(OUT, name + ".png")).convert("RGBA"), float)
    L = recolour.oklab(src[..., :3])[..., 0]
    bright = (L > threshold) & (src[..., 3] > 0)
    m = Image.fromarray((bright * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius))
    a = np.array(m, float) * strength
    out = np.zeros(src.shape)
    out[..., :3] = hx("fff6dc")
    out[..., 3] = np.clip(a * 1.6, 0, 255)
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(OUT, name + "_glow.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    sky()
    cloud("gw_cloud_1", 44, 18, 1)
    cloud("gw_cloud_2", 60, 22, 2)
    cloud("gw_cloud_3", 34, 14, 3)
    forest_far()
    forest_big()
    pavilion()
    stone_lantern()
    lantern_tower()
    fountain()
    cypress()
    cypress("gw_cypress_small", 36, seed=7)
    rose_bush("gw_roses", 22, 14, 1)
    rose_bush("gw_roses_white", 18, 12, 2, white=True)
    hedge()
    paving()
    puddle("gw_puddle")
    puddle("gw_puddle_dark", dark=True)
    drain()
    bench()
    lamp_post()
    front()
    pond()
    for kind in ("sedan", "wagon", "pickup"):
        car_silhouette("gw_car_" + kind, kind)
    shafts()
    dapple()
    lantern_glow()
    for n in ("gw_forest_big", "gw_front", "gw_roses", "gw_roses_white"):
        glow(n, threshold=0.84)
    for n in ("gw_hedge", "gw_paving", "gw_fountain", "gw_pavilion"):
        p = os.path.join(OUT, n + "_glow.png")
        if os.path.exists(p):
            os.remove(p)
    print("wrote the garden walk to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
