"""The walk to school: side-view pixel art for every piece of the street, plus the
layout of each day's walk.

Run from the repo root:  python tools/placeholder_art/street.py
Writes sprites to assets/street/ and the layouts to data/street_layouts.json.
scripts/rooms/street.gd builds the scene from them, so each piece can be redrawn on its own
(keep the file name) and each day's layout can be edited in the JSON.

Layers, nearest first: fence/hedge in front, the sidewalk Claire walks on, the curb and
gutter, the road, the far sidewalk and the houses across the street, distant trees, clouds, sky.
"""
import json
import math
import os
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "street")
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
OUTLINE = (46, 31, 26)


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


# --------------------------------------------------------------------------- sky and far layers
def sky(name, top, mid, bottom):
    cv = Canvas(240, 135)
    t, m, b = hx(top), hx(mid), hx(bottom)
    for y in range(135):
        f = y / 134
        for x in range(240):
            if f < 0.5:
                c = m if (f / 0.5) > B4[y % 4, x % 4] * 0.9 + 0.05 and f > 0.3 else t
                if f < 0.3:
                    c = t
            else:
                c = b if ((f - 0.5) / 0.3) > B4[y % 4, x % 4] else m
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


def far_trees():
    cv = Canvas(480, 46)
    cols = [hx("6f8c7e"), hx("7d9a8a"), hx("8aa797")]
    for x in range(480):
        top = 14 + 8 * math.sin(x * 0.07) + 5 * math.sin(x * 0.19 + 1) + 4 * h2(x // 6, 3)
        for y in range(int(top), 46):
            k = 0 if y > top + 10 else (1 if y > top + 3 else 2)
            if h2(x, y) < 0.08:
                k = max(0, k - 1)
            cv.px(x, y, cols[k])
    cv.save("far_trees")


def utility_pole():
    cv = Canvas(14, 64)
    cv.rect(6, 4, 2, 60, "6b5544")
    cv.rect(7, 4, 1, 60, "7d6652")
    cv.rect(1, 8, 12, 2, "5b4738")
    for x in (2, 6, 10):
        cv.rect(x, 6, 1, 2, "a9b8bd")
    cv.save("utility_pole")


def house(name, siding, trim, roof, door, curtains, seed, w=76):
    h = 62
    cv = Canvas(w, h)
    s, sl = hx(siding), tuple(int(v * 0.88) for v in hx(siding))
    r, rl = hx(roof), tuple(int(v * 0.8) for v in hx(roof))
    base_y = 52
    # lawn
    cv.rect(0, base_y, w, h - base_y, "7aa35a")
    for x in range(0, w, 3):
        cv.px(x, base_y, "8fb86a")
    # walls
    cv.rect(6, 24, w - 12, base_y - 24, s)
    for y in range(26, base_y, 3):
        cv.hline(6, w - 6, y, sl)
    # roof
    for y in range(6, 25):
        inset = (24 - y) * 1.6
        for x in range(int(2 + inset), int(w - 2 - inset)):
            cv.px(x, y, r if (x + y) % 4 else rl)
        cv.px(int(2 + inset), y, rl)
    cv.hline(2, w - 2, 24, trim)
    # chimney
    cv.rect(w - 22, 4, 6, 12, "8f4f3a")
    cv.rect(w - 23, 3, 8, 2, "6f3b2b")
    # windows with curtains and shutters
    for wx in (12, w - 26):
        cv.rect(wx - 2, 30, 2, 12, trim)
        cv.rect(wx + 14, 30, 2, 12, trim)
        cv.rect(wx, 30, 14, 12, "cfe3ea")
        cv.rect(wx, 30, 3, 12, curtains)
        cv.rect(wx + 11, 30, 3, 12, curtains)
        cv.vline(wx + 7, 30, 42, "f2efe6")
        cv.hline(wx, wx + 14, 36, "f2efe6")
        cv.rect(wx - 1, 42, 16, 1, "f2efe6")
    # door and steps
    dx = w // 2 - 5
    cv.rect(dx, 34, 10, base_y - 34, door)
    cv.px(dx + 7, 44, "d8b45c")
    cv.rect(dx - 2, base_y, 14, 2, "b8b2a4")
    cv.rect(dx - 1, 32, 12, 2, trim)
    # bushes
    for bx in (8, w - 16):
        for y in range(46, 53):
            for x in range(bx, bx + 9):
                if ((x - bx - 4) / 4.5) ** 2 + ((y - 50) / 4) ** 2 < 1:
                    cv.px(x, y, "4f7340" if h2(x, y) > 0.3 else "5f8a4b")
    cv.outline()
    cv.save(name)


# --------------------------------------------------------------------------- ground strips (tiles)
def road():
    cv = Canvas(64, 22)
    for y in range(22):
        for x in range(64):
            r = h2(x, y)
            cv.px(x, y, "4d4b4f" if r > 0.12 else ("5a585c" if r > 0.05 else "424044"))
    for x in range(4, 26):
        cv.px(x, 10, "e8dfb8")
        cv.px(x, 11, "d9cfa4")
    for (x, y, l) in [(40, 4, 6), (50, 16, 5)]:
        for i in range(l):
            cv.px(x + i, y + (i % 2), "35333a")
    cv.rect(30, 15, 6, 3, "3d3b40")  # tar patch
    cv.save("road")


def far_sidewalk():
    cv = Canvas(32, 6)
    cv.rect(0, 0, 32, 4, "b8b2a4")
    cv.vline(0, 0, 4, "9a9486")
    cv.hline(0, 32, 4, "8a8478")
    cv.hline(0, 32, 5, "6f6a60")
    cv.save("far_sidewalk")


def curb():
    cv = Canvas(32, 7)
    cv.rect(0, 0, 32, 3, "5a585c")   # gutter
    cv.hline(0, 32, 1, "48464b")
    cv.rect(0, 3, 32, 2, "c9c3b5")   # curb top
    cv.rect(0, 5, 32, 2, "a39d8f")   # curb face
    cv.save("curb")


def sidewalk():
    cv = Canvas(32, 16)
    for y in range(16):
        for x in range(32):
            r = h2(x, y)
            c = "c6c0b2" if r > 0.1 else ("b3ad9f" if r > 0.04 else "d4cec0")
            cv.px(x, y, c)
    cv.vline(0, 0, 16, "9a9486")
    cv.vline(16, 0, 16, "a8a294")
    for i in range(7):  # an old crack
        cv.px(22 + i, 4 + i + (i % 2), "8a8478")
    cv.px(3, 15, "6f8f52")
    cv.px(4, 14, "86a96c")
    cv.px(17, 15, "6f8f52")
    cv.save("sidewalk")


def lawn_fence():
    """Foreground: the front lawn with a white picket fence (tiles along the bottom)."""
    cv = Canvas(36, 22)
    cv.rect(0, 12, 36, 10, "6f9a4f")
    for x in range(36):
        if h2(x, 3) > 0.5:
            cv.px(x, 11, "86ad5e")
    for x in range(0, 36, 6):
        cv.rect(x + 1, 2, 3, 16, "f2efe6")
        cv.px(x + 2, 1, "f2efe6")
        cv.vline(x + 3, 2, 18, "d6d2c6")
    cv.rect(0, 6, 36, 2, "e6e2d4")
    cv.rect(0, 13, 36, 2, "e6e2d4")
    cv.save("lawn_fence")


def lawn_hedge():
    cv = Canvas(40, 22)
    cv.rect(0, 14, 40, 8, "6f9a4f")
    for x in range(40):
        top = 3 + 2 * math.sin(x * 0.5) + h2(x, 1) * 2
        for y in range(int(top), 18):
            cv.px(x, y, "3f5e34" if y > 13 else ("4f7340" if h2(x, y) > 0.3 else "5f8a4b"))
    cv.save("lawn_hedge")


# --------------------------------------------------------------------------- props on the sidewalk
def bench():
    cv = Canvas(30, 18)
    for y in (4, 7):
        cv.rect(1, y, 28, 2, "8a5a3a")
        cv.hline(1, 29, y, "a5704a")
    cv.rect(1, 11, 28, 2, "8a5a3a")
    cv.hline(1, 29, 11, "a5704a")
    for x in (3, 25):
        cv.rect(x, 4, 2, 14, "3a3442")
    cv.outline()
    cv.save("bench")


def lamp_post():
    cv = Canvas(12, 60)
    cv.rect(5, 10, 2, 48, "3a3d48")
    cv.rect(4, 56, 4, 4, "2e3039")
    cv.rect(2, 4, 8, 7, "e9e2c4")
    cv.rect(3, 5, 6, 5, "f6efd0")
    cv.rect(1, 3, 10, 2, "3a3d48")
    cv.rect(4, 1, 4, 2, "3a3d48")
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
    cv = Canvas(16, 44)
    cv.rect(7, 14, 2, 30, "8a8478")
    for y in range(15):
        inset = max(0, 7 - y) if y < 7 else 0
        cv.hline(inset, 16 - inset, y, "e6c33c")
    cv.rect(5, 7, 2, 5, "26222b")  # two little walking figures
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
    cv.rect(1, 2, 8, 12, "8f979b")
    for x in range(2, 9, 2):
        cv.vline(x, 3, 13, "747c80")
    cv.rect(0, 1, 10, 2, "a9b1b5")
    cv.rect(4, 0, 2, 1, "a9b1b5")
    cv.outline()
    cv.save("trash_can")


def sewer():
    cv = Canvas(14, 4)
    cv.rect(0, 0, 14, 4, "2a2a2e")
    for x in range(1, 14, 2):
        cv.vline(x, 0, 4, "4a4a50")
    cv.save("sewer")


def verge_tree(name, leaf_cols):
    cv = Canvas(52, 84)
    for y in range(44, 84):
        tw = 4 + (y - 44) * 0.06
        for x in range(int(26 - tw / 2), int(26 + tw / 2) + 1):
            cv.px(x, y, "4a3229" if x < 26 else "5e4031")
    blobs = [(26, 22, 22, 18), (14, 30, 12, 10), (38, 30, 12, 10), (26, 10, 14, 9), (20, 36, 10, 6), (33, 36, 10, 6)]
    cols = [hx(c) for c in leaf_cols]
    for (cx, cy, rx, ry) in blobs:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1.0 + 0.2 * (h2(x * 3, y * 3) - 0.5):
                    shade = 0.5 - 0.5 * ((x - cx) / rx * -0.6 + (y - cy) / ry * -0.8)
                    k = int(np.clip(shade * len(cols) + (h2(x, y) - 0.5), 0, len(cols) - 1))
                    cv.px(x, y, cols[len(cols) - 1 - k])
    cv.outline()
    cv.save(name)


def school():
    w, h = 190, 96
    cv = Canvas(w, h)
    for y in range(18, h - 6):
        for x in range(4, w - 4):
            brick = (x + (6 if (y // 4) % 2 else 0)) % 12 == 0 or y % 4 == 0
            cv.px(x, y, "9a5a46" if brick else ("b3664f" if h2(x // 12, y // 4) > 0.4 else "a65f4a"))
    cv.rect(0, 12, w, 7, "c9c3b5")
    cv.rect(2, 10, w - 4, 3, "a39d8f")
    text(cv, w // 2 - 22, 13, "ELM SCHOOL", hx("3a3442"))
    for wx in range(14, w - 20, 30):
        if abs(wx - w // 2 + 10) < 22:
            continue
        for wy in (26, 52):
            cv.rect(wx, wy, 18, 16, "f2efe6")
            cv.rect(wx + 1, wy + 1, 16, 14, "9cc0d0")
            cv.vline(wx + 9, wy + 1, wy + 15, "f2efe6")
            cv.hline(wx + 1, wx + 17, wy + 8, "f2efe6")
    dx = w // 2 - 14
    cv.rect(dx - 4, 44, 36, 4, "c9c3b5")
    cv.rect(dx, 48, 28, h - 6 - 48, "5e3f2c")
    cv.vline(dx + 14, 48, h - 6, "40291f")
    cv.rect(dx + 11, 66, 2, 2, "d8b45c")
    cv.rect(dx + 15, 66, 2, 2, "d8b45c")
    for i in range(3):
        cv.rect(dx - 6 - i * 3, h - 6 + i * 2, 40 + i * 6, 2, "b8b2a4" if i % 2 == 0 else "a39d8f")
    cv.rect(w - 14, 0, 2, h - 6, "c9cfd2")  # flagpole
    cv.rect(w - 26, 2, 12, 8, "a5443e")
    cv.rect(w - 26, 2, 5, 4, "33405e")
    cv.outline()
    cv.save("school")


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
    cv.rect(dx - 8, 34, 30, 3, "f2efe6")       # porch roof
    cv.rect(dx - 7, 37, 2, h - 43, "f2efe6")   # porch posts
    cv.rect(dx + 19, 37, 2, h - 43, "f2efe6")
    cv.rect(dx, 42, 14, h - 48, "4f6f9a")
    cv.px(dx + 10, 58, "d8b45c")
    cv.rect(dx - 8, h - 6, 30, 3, "b8b2a4")
    cv.rect(0, h - 4, w, 4, "6f9a4f")
    cv.outline()
    cv.save("home")


# --------------------------------------------------------------------------- moving things
def car(name, body, roof=None, wood=False, pickup=False):
    w, h = 46, 18
    frames = []
    for k in range(2):
        cv = Canvas(w, h)
        b, bl, bh = hx(body), tuple(int(v * 0.8) for v in hx(body)), tuple(min(255, int(v * 1.15)) for v in hx(body))
        cv.rect(2, 8, w - 4, 6, b)          # body
        cv.hline(2, w - 2, 8, bh)
        cv.rect(1, 12, w - 2, 2, "c9cfd2")  # chrome bumper line
        cv.rect(0, 11, 3, 3, "c9cfd2")
        cv.rect(w - 3, 11, 3, 3, "c9cfd2")
        if wood:
            cv.rect(6, 9, w - 14, 3, "8a5a3a")
            cv.hline(6, w - 8, 9, "a5704a")
        if pickup:
            cv.rect(24, 2, 14, 7, roof or body)
            cv.rect(26, 3, 10, 4, "9cc0d0")
            cv.rect(2, 6, 20, 3, bl)        # truck bed
        else:
            rx0, rx1 = (10, 36) if not wood else (8, 40)
            cv.rect(rx0, 2, rx1 - rx0, 7, roof or b)
            cv.rect(rx0 + 2, 3, (rx1 - rx0) // 2 - 3, 4, "9cc0d0")
            cv.rect(rx0 + (rx1 - rx0) // 2 + 1, 3, (rx1 - rx0) // 2 - 3, 4, "9cc0d0")
        cv.rect(w - 4, 9, 2, 2, "f6efd0")  # headlight
        cv.rect(2, 9, 2, 2, "c4342e")      # tail light
        for wx in (9, w - 12):
            cv.ellipse(wx, 14, 3, 3, (30, 30, 34))
            cv.px(wx, 14, (200, 204, 208))
            if k == 0:
                cv.px(wx - 1, 13, (120, 124, 128))
            else:
                cv.px(wx + 1, 15, (120, 124, 128))
        cv.outline()
        frames.append(cv.a)
    sheet = np.concatenate(frames, axis=1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(sheet).save(os.path.join(OUT, name + ".png"))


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
        frames.append(cv.a)
    Image.fromarray(np.concatenate(frames, axis=1)).save(os.path.join(OUT, "bird.png"))


def leaf():
    frames = []
    for c in ("d9893a", "c4523a", "e6c35c", "a5703a"):
        cv = Canvas(3, 3)
        cv.px(0, 1, c)
        cv.px(1, 0, c)
        cv.px(1, 1, c)
        cv.px(2, 1, c)
        cv.px(1, 2, tuple(int(v * 0.8) for v in hx(c)))
        frames.append(cv.a)
    Image.fromarray(np.concatenate(frames, axis=1)).save(os.path.join(OUT, "leaves.png"))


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
        legs = (3, 9) if k == 0 else (4, 8)
        for lx in legs:
            cv.rect(lx, 6, 1, 3, d)
        cv.outline()
        frames.append(cv.a)
    Image.fromarray(np.concatenate(frames, axis=1)).save(os.path.join(OUT, "dog.png"))


# --------------------------------------------------------------------------- layouts
def layouts():
    """Positions are in pixels along each layer. 'near' things stand on Claire's sidewalk,
    'gutter' things sit in the gutter, 'far' things are across the street."""
    houses = ["house_mint", "house_yellow", "house_blue", "house_white", "house_salmon", "house_grey"]
    d1 = dict(
        length=1180, start=60, school_x=1080, sky="sky_morning", leaves=True, clouds_speed=4,
        far=[{"sprite": houses[i % 6], "x": 20 + i * 84} for i in range(11)],
        poles=[40 + i * 110 for i in range(9)],
        near=[
            {"sprite": "mailbox", "x": 170, "id": "mailbox"},
            {"sprite": "verge_tree_a", "x": 230, "id": "tree"},
            {"sprite": "bench", "x": 300, "id": "bench"},
            {"sprite": "lamp_post", "x": 360, "id": "lamp"},
            {"sprite": "sign_elm", "x": 430, "id": "street_sign"},
            {"sprite": "hydrant", "x": 470, "id": "hydrant"},
            {"sprite": "verge_tree_b", "x": 540, "id": "tree"},
            {"sprite": "trash_can", "x": 610, "id": "trash"},
            {"sprite": "lamp_post", "x": 680, "id": "lamp"},
            {"sprite": "sign_stop", "x": 760, "id": "stop_sign"},
            {"sprite": "verge_tree_a", "x": 840, "id": "tree"},
            {"sprite": "sign_school", "x": 920, "id": "school_sign"},
            {"sprite": "lamp_post", "x": 990, "id": "lamp"},
        ],
        gutter=[{"sprite": "sewer", "x": 260, "id": "sewer"}, {"sprite": "sewer", "x": 720, "id": "sewer"}],
        fore=[{"sprite": "lawn_fence", "from": 0, "to": 500}, {"sprite": "lawn_hedge", "from": 500, "to": 860}, {"sprite": "lawn_fence", "from": 860, "to": 1300}],
        people=[{"kind": "dog_walker", "x": 820, "dir": -1}],
        loop=None,
    )
    # Day 2: a longer walk. Nothing is wrong exactly, things are just not quite where they were.
    d2 = dict(
        length=1680, start=60, school_x=1580, sky="sky_morning", leaves=True, clouds_speed=4,
        far=[{"sprite": houses[(i + (1 if i == 3 else 0)) % 6], "x": 20 + i * 84} for i in range(17)],
        poles=[40 + i * 110 for i in range(14)],
        near=[
            {"sprite": "mailbox", "x": 190, "id": "mailbox"},            # was at 170
            {"sprite": "verge_tree_a", "x": 230, "id": "tree"},
            # the bench that was at 300 isn't here
            {"sprite": "lamp_post", "x": 360, "id": "lamp"},
            {"sprite": "sign_elm", "x": 430, "id": "street_sign"},
            {"sprite": "hydrant", "x": 470, "id": "hydrant"},
            {"sprite": "verge_tree_b", "x": 500, "id": "tree"},          # was at 540
            {"sprite": "trash_can", "x": 610, "id": "trash"},
            {"sprite": "lamp_post", "x": 680, "id": "lamp"},
            {"sprite": "verge_tree_a", "x": 760, "id": "tree"},
            {"sprite": "sign_stop", "x": 860, "id": "stop_sign"},
            {"sprite": "bench", "x": 960, "id": "bench"},
            {"sprite": "lamp_post", "x": 1040, "id": "lamp"},
            {"sprite": "verge_tree_b", "x": 1120, "id": "tree"},
            {"sprite": "mailbox", "x": 1200, "id": "mailbox"},
            {"sprite": "trash_can", "x": 1260, "id": "trash"},
            {"sprite": "verge_tree_a", "x": 1340, "id": "tree"},
            {"sprite": "sign_school", "x": 1420, "id": "school_sign"},
            {"sprite": "lamp_post", "x": 1490, "id": "lamp"},
        ],
        gutter=[{"sprite": "sewer", "x": 330, "id": "sewer"}, {"sprite": "sewer", "x": 720, "id": "sewer"}, {"sprite": "sewer", "x": 1180, "id": "sewer"}],
        fore=[{"sprite": "lawn_fence", "from": 0, "to": 560}, {"sprite": "lawn_hedge", "from": 560, "to": 1100}, {"sprite": "lawn_fence", "from": 1100, "to": 1800}],
        people=[],
        loop=None,
    )
    # Day 3: things that a careful player will definitely notice.
    near3 = [dict(n) for n in d2["near"]]
    near3[9] = {"sprite": "sign_stop_blank", "x": 860, "id": "stop_sign_blank"}
    d3 = dict(
        length=1680, start=60, school_x=1580, sky="sky_morning", leaves=True, clouds_speed=-5,   # clouds drift backwards
        far=[{"sprite": "house_yellow" if 5 <= i <= 8 else houses[i % 6], "x": 20 + i * 84} for i in range(17)],  # the same house four times
        poles=[40 + i * 110 for i in range(14)],
        near=near3,
        gutter=[{"sprite": "sewer", "x": 330, "id": "sewer"}, {"sprite": "sewer", "x": 380, "id": "sewer"}, {"sprite": "sewer", "x": 430, "id": "sewer"}],
        fore=d2["fore"],
        people=[{"kind": "emory", "x": 1300, "dir": 0}],
        frozen_birds=True,
        loop={"at": 1000, "back_to": 640},   # walking past 1000 once puts you back at 640
    )
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump({"1": d1, "2": d2, "3": d3}, open(os.path.join(ROOT, "data", "street_layouts.json"), "w"), indent=1)


if __name__ == "__main__":
    sky("sky_morning", "8fbcd4", "b3d3e0", "e8e2cc")
    sky("sky_afternoon", "9fb6c9", "d8c9a8", "edc48f")
    for i, (w, h) in enumerate([(44, 14), (36, 12), (56, 16)]):
        cloud(f"cloud_{i + 1}", w, h, i)
    far_trees()
    utility_pole()
    house("house_mint", "b8d6c2", "f2efe6", "6f6a74", "a5443e", "f2efe6", 1)
    house("house_yellow", "e8d79a", "f2efe6", "7a5a4a", "4f6f9a", "c47f8c", 2)
    house("house_blue", "aac4d6", "f2efe6", "5c5762", "8a5a3a", "e6c35c", 3)
    house("house_white", "ece6d6", "4f6f9a", "6f6a74", "2f4f8a", "f2efe6", 4, w=70)
    house("house_salmon", "e3b5a0", "f2efe6", "6b4a3a", "3f7a52", "f2efe6", 5)
    house("house_grey", "b9b6ae", "a5443e", "4a4650", "a5443e", "d9b45e", 6, w=72)
    road()
    far_sidewalk()
    curb()
    sidewalk()
    lawn_fence()
    lawn_hedge()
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
    verge_tree("verge_tree_a", ["3f5e34", "5f8a4b", "c9a24e", "d9893a", "e6c35c"])
    verge_tree("verge_tree_b", ["4f7340", "5f8a4b", "78a35c", "93bb6e", "c9a24e"])
    school()
    home()
    car("car_sedan", "7fa7c9", roof="f2efe6")
    car("car_wagon", "a5443e", wood=True)
    car("car_pickup", "6f8a5a", pickup=True)
    bird()
    leaf()
    dog()
    layouts()
    print("wrote", OUT)
