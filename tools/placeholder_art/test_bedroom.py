"""Generates the placeholder bedroom art (pixel by pixel) for scenes/rooms/test_room.tscn.

Run from the repo root:  python tools/placeholder_art/test_bedroom.py
Writes PNGs into assets/rooms/test_bedroom/. This is stand-in art until the real
Aseprite rooms exist; it also shows the layout and lighting conventions to follow.

Layout (240 x 135, same as the game screen):
  dark wall tops frame the room like a box; back wall with window, curtains and the
  Monet print; carpet floor; closet and cabinet on the left; bed along the right wall;
  doorway gap at the bottom left. Sunlight comes in through the window.
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rooms", "test_bedroom")
W, H = 240, 135

# --- room geometry (also mirrored in test_room.tscn / test_room.gd) ---
X0, X1 = 24, 216        # outer box, exclusive right
Y0, Y1 = 6, 130         # outer box, exclusive bottom
T = 6                   # wall-top thickness
WALL_Y0, WALL_Y1 = Y0 + T, 52        # back wall face rows
FLOOR_Y0, FLOOR_Y1 = 52, Y1 - T      # carpet rows
IN_X0, IN_X1 = X0 + T, X1 - T        # interior columns
DOOR_X0, DOOR_X1 = 34, 54            # doorway gap in the bottom wall


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


P = {
    "void": hexc("0d0a12"),
    "top": hexc("2b2235"), "top_hi": hexc("3e3350"), "top_lo": hexc("1d1726"),
    "wall": hexc("c2b08c"), "wall_lo": hexc("a8977a"), "wall_lo2": hexc("8f8068"), "wall_hi": hexc("d3c29e"),
    "stripe": hexc("b5a382"), "flower": hexc("c98a95"), "leaf": hexc("8f9f78"),
    "base": hexc("6b4a3a"), "base_hi": hexc("8a6248"), "base_lo": hexc("4a3229"),
    "carpet": hexc("7a5266"), "carpet_lo": hexc("664457"), "carpet_lo2": hexc("553849"), "carpet_hi": hexc("8b6176"),
    "wood": hexc("6b4a3a"), "wood_lo": hexc("553a2e"), "wood_lo2": hexc("40291f"), "wood_hi": hexc("845c45"), "wood_hi2": hexc("9c7254"),
    "outline": hexc("2e1f1a"), "brass": hexc("d8b45c"), "brass_lo": hexc("a5853f"),
    "cream": hexc("ece2cc"), "cream_lo": hexc("cfc2a6"), "cream_lo2": hexc("b3a68b"),
    "glass_top": hexc("8fbcd4"), "glass_bot": hexc("d7ecee"), "cloud": hexc("eef6f4"),
    "curtain": hexc("c47f8c"), "curtain_lo": hexc("a1616e"), "curtain_hi": hexc("d99ba6"),
    "gold": hexc("9a7740"), "gold_hi": hexc("c39d58"), "gold_lo": hexc("6f5530"),
    "water": hexc("4f7d87"), "water2": hexc("6a9a9a"), "pad": hexc("86a96c"), "pad2": hexc("a7c482"), "lily": hexc("e6a6b4"),
    "quilt": hexc("8ea6c6"), "quilt2": hexc("a9bcd8"), "quilt3": hexc("7890b2"), "quilt_pink": hexc("d6a0aa"), "quilt_lo": hexc("62799c"),
    "pillow": hexc("f3ebda"), "pillow_lo": hexc("d9cdb4"),
    "lamp": hexc("f4e2b0"), "lamp_lo": hexc("d8bf86"),
}

B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def canvas(w, h, fill=(0, 0, 0, 0)):
    a = np.zeros((h, w, 4), np.uint8)
    a[:, :] = fill
    return a


def rect(a, x, y, w, h, c):
    a[max(y, 0):max(y + h, 0), max(x, 0):max(x + w, 0)] = c


def px(a, x, y, c):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = c


def hline(a, x0, x1, y, c):
    rect(a, x0, y, x1 - x0, 1, c)


def vline(a, x, y0, y1, c):
    rect(a, x, y0, 1, y1 - y0, c)


def dither_rect(a, x, y, w, h, c_from, c_to, t_func):
    """Fill with c_to where t_func(x, y) (0..1) beats the Bayer threshold, else c_from."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            t = t_func(xx, yy)
            a[yy, xx] = c_to if t > B4[yy % 4, xx % 4] else c_from


def darken_where(a, x, y, w, h, amount_func, tint=(34, 22, 48)):
    """Multiply-style shadow with a dithered edge: amount 0..1 per pixel."""
    tint = np.array(tint, float)
    for yy in range(max(y, 0), min(y + h, a.shape[0])):
        for xx in range(max(x, 0), min(x + w, a.shape[1])):
            amt = amount_func(xx, yy)
            if amt <= 0:
                continue
            # posterise into clean bands so shadows stay crisp pixel art
            step = 0.34 if amt > 0.66 else (0.2 if amt > 0.33 else (0.1 if amt > 0.08 else 0))
            if step and a[yy, xx, 3] > 0:
                rgb = a[yy, xx, :3].astype(float)
                a[yy, xx, :3] = (rgb * (1 - step) + tint * step).astype(np.uint8)


def smooth(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ background
def background():
    a = canvas(W, H, P["void"])
    rng = np.random.default_rng(11)

    # Back wall: wallpaper with soft stripes and tiny flowers, darker toward the ceiling
    rect(a, IN_X0, WALL_Y0, IN_X1 - IN_X0, WALL_Y1 - WALL_Y0, P["wall"])
    for x in range(IN_X0 + 2, IN_X1, 6):
        vline(a, x, WALL_Y0, WALL_Y1, P["stripe"])
    for y in range(WALL_Y0 + 5, WALL_Y1 - 6, 8):
        for x in range(IN_X0 + 5 + (4 if (y // 8) % 2 else 0), IN_X1 - 2, 8):
            px(a, x, y, P["flower"])
            px(a, x - 1, y + 1, P["leaf"])
    dither_rect(a, IN_X0, WALL_Y0, IN_X1 - IN_X0, 7, P["wall_lo2"], P["wall_lo"], lambda x, y: (y - WALL_Y0) / 4.0)
    for y in range(WALL_Y0, WALL_Y0 + 7):
        for x in range(IN_X0, IN_X1):
            if (y - WALL_Y0) / 7.0 > B4[y % 4, x % 4]:
                continue

    # Baseboard
    rect(a, IN_X0, WALL_Y1 - 5, IN_X1 - IN_X0, 5, P["base"])
    hline(a, IN_X0, IN_X1, WALL_Y1 - 5, P["base_hi"])
    hline(a, IN_X0, IN_X1, WALL_Y1 - 1, P["base_lo"])

    # Carpet: low-pile speckle
    rect(a, IN_X0, FLOOR_Y0, IN_X1 - IN_X0, FLOOR_Y1 - FLOOR_Y0, P["carpet"])
    for y in range(FLOOR_Y0, FLOOR_Y1):
        for x in range(IN_X0, IN_X1):
            r = rng.random()
            if r < 0.045:
                a[y, x] = P["carpet_lo"]
            elif r < 0.075:
                a[y, x] = P["carpet_hi"]
    # Doorway: carpet runs out through the gap into a dark hall
    rect(a, DOOR_X0, FLOOR_Y1, DOOR_X1 - DOOR_X0, Y1 - FLOOR_Y1, P["carpet"])
    dither_rect(a, DOOR_X0, FLOOR_Y1, DOOR_X1 - DOOR_X0, Y1 - FLOOR_Y1, P["carpet_lo2"], P["void"],
                lambda x, y: (y - FLOOR_Y1 + 1) / (Y1 - FLOOR_Y1))

    # Ambient occlusion where the floor meets the walls
    darken_where(a, IN_X0, FLOOR_Y0, IN_X1 - IN_X0, 8, lambda x, y: 1.0 - (y - FLOOR_Y0) / 6.0)
    darken_where(a, IN_X0, FLOOR_Y0, 7, FLOOR_Y1 - FLOOR_Y0, lambda x, y: 1.0 - (x - IN_X0) / 5.0)
    darken_where(a, IN_X1 - 7, FLOOR_Y0, 7, FLOOR_Y1 - FLOOR_Y0, lambda x, y: 1.0 - (IN_X1 - 1 - x) / 5.0)
    darken_where(a, IN_X0, FLOOR_Y1 - 5, IN_X1 - IN_X0, 5, lambda x, y: (y - (FLOOR_Y1 - 6)) / 5.0)
    # Corners of the back wall are a touch darker than the middle
    darken_where(a, IN_X0, WALL_Y0, IN_X1 - IN_X0, WALL_Y1 - WALL_Y0 - 5,
                 lambda x, y: 0.45 * smooth(60, 96, abs(x - 124)))

    # Wall tops: the dark frame that makes the room read as a box
    rect(a, X0, Y0, X1 - X0, T, P["top"])
    rect(a, X0, Y0, T, Y1 - Y0, P["top"])
    rect(a, X1 - T, Y0, T, Y1 - Y0, P["top"])
    rect(a, X0, Y1 - T, X1 - X0, T, P["top"])
    rect(a, DOOR_X0, Y1 - T, DOOR_X1 - DOOR_X0, T, (0, 0, 0, 0))  # door gap
    # doorway: the carpet fades out into the dark hall in solid steps
    for i, col in enumerate([P["carpet_lo"], P["carpet_lo2"], hexc("3d2836"), hexc("2a1c26"), hexc("1a1219"), P["void"]]):
        hline(a, DOOR_X0, DOOR_X1, FLOOR_Y1 + i, col)
    # small braided rug just inside the door
    rug(a, (DOOR_X0 + DOOR_X1) // 2, FLOOR_Y1 - 6)
    # inner highlight on the wall tops (light edge facing into the room)
    hline(a, X0 + T - 1, X1 - T + 1, Y0 + T - 1, P["top_hi"])
    vline(a, X0 + T - 1, Y0 + T - 1, Y1 - T + 1, P["top_hi"])
    vline(a, X1 - T, Y0 + T - 1, Y1 - T + 1, P["top_hi"])
    hline(a, X0 + T - 1, DOOR_X0, Y1 - T, P["top_hi"])
    hline(a, DOOR_X1, X1 - T + 1, Y1 - T, P["top_hi"])
    # outer dark edge
    hline(a, X0, X1, Y0, P["top_lo"])
    vline(a, X0, Y0, Y1, P["top_lo"])
    vline(a, X1 - 1, Y0, Y1, P["top_lo"])
    hline(a, X0, DOOR_X0, Y1 - 1, P["top_lo"])
    hline(a, DOOR_X1, X1, Y1 - 1, P["top_lo"])
    # door jambs: wood posts at the ends of the gap
    for jx in (DOOR_X0 - 2, DOOR_X1):
        rect(a, jx, Y1 - T, 2, T, P["wood_lo"])
        vline(a, jx + (1 if jx == DOOR_X0 - 2 else 0), Y1 - T, Y1, P["wood"])

    window(a)
    painting(a)
    return a


def rug(a, cx, cy):
    """Oval braided rug, a very 1960s detail."""
    rings = [hexc("b58a3c"), hexc("6f8a5a"), hexc("c9a24e"), hexc("8a5a3a")]
    rx, ry = 10, 4
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            d = ((x - cx) / (rx + 0.5)) ** 2 + ((y - cy) / (ry + 0.5)) ** 2
            if d <= 1:
                band = int(d * len(rings) * 0.999)
                a[y, x] = rings[len(rings) - 1 - band]
    hline(a, cx - rx + 2, cx + rx - 1, cy + ry + 1, hexc("4a2f3d"))  # contact shadow


def window(a):
    wx, wy, ww, wh = 106, 16, 36, 26
    # light spilling onto the wall around the window
    darken_where(a, 0, 0, 0, 0, lambda x, y: 0)
    for y in range(WALL_Y0, WALL_Y1 - 5):
        for x in range(wx - 14, wx + ww + 14):
            d = max(abs(x - (wx + ww / 2)) - ww / 2, abs(y - (wy + wh / 2)) - wh / 2)
            if d < 9 and (9 - d) / 9 * 0.6 > B4[y % 4, x % 4]:
                a[y, x] = P["wall_hi"]
    # curtain rod
    hline(a, wx - 10, wx + ww + 10, wy - 3, P["wood_lo"])
    hline(a, wx - 10, wx + ww + 10, wy - 2, P["wood"])
    for fx in (wx - 11, wx + ww + 10):
        rect(a, fx, wy - 4, 2, 3, P["wood_hi"])
    # frame and glass
    rect(a, wx - 2, wy - 1, ww + 4, wh + 2, P["cream"])
    for y in range(wy + 1, wy + wh - 1):
        t = (y - wy) / wh
        for x in range(wx, wx + ww):
            a[y, x] = P["glass_top"] if t < 0.4 else (P["glass_bot"] if t > 0.6 or (t - 0.4) * 5 > B4[y % 4, x % 4] else P["glass_top"])
    # a soft cloud
    for (cx, cy, r) in [(114, 22, 3), (118, 21, 4), (122, 23, 3)]:
        for y in range(cy - r, cy + r):
            for x in range(cx - r - 1, cx + r + 1):
                if ((x - cx) / (r + 1)) ** 2 + ((y - cy) / r) ** 2 < 1 and y < cy + 1:
                    px(a, x, y, P["cloud"])
    vline(a, wx + ww // 2 - 1, wy, wy + wh, P["cream"])
    vline(a, wx + ww // 2, wy, wy + wh, P["cream_lo"])
    hline(a, wx, wx + ww, wy + wh // 2 - 1, P["cream"])
    hline(a, wx, wx + ww, wy + wh // 2, P["cream_lo"])
    # frame shading: lit top-left, shaded bottom-right
    vline(a, wx + ww + 1, wy - 1, wy + wh + 1, P["cream_lo"])
    hline(a, wx - 2, wx + ww + 2, wy + wh, P["cream_lo"])
    # sill with shadow under it
    rect(a, wx - 4, wy + wh + 1, ww + 8, 2, P["cream"])
    hline(a, wx - 4, wx + ww + 4, wy + wh + 2, P["cream_lo"])
    hline(a, wx - 3, wx + ww + 3, wy + wh + 3, P["wall_lo2"])
    # curtains, gathered with folds
    for side in (0, 1):
        x0 = wx - 9 if side == 0 else wx + ww + 2
        for i in range(7):
            x = x0 + i
            col = [P["curtain_hi"], P["curtain"], P["curtain"], P["curtain_lo"], P["curtain"], P["curtain_hi"], P["curtain_lo"]][i if side == 0 else 6 - i]
            vline(a, x, wy - 1, wy + wh + 4, col)
        # tie-back narrows the curtain at the middle
        ty = wy + 15
        inner = x0 + 6 if side == 0 else x0
        rect(a, x0 + (3 if side == 0 else 0), ty, 4, 1, P["cream"])
        hline(a, x0, x0 + 7, wy + wh + 4, P["curtain_lo"])
        for y in range(ty - 3, ty + 4):
            px(a, inner, y, P["wall"] if side == 0 else P["wall"])


def painting(a):
    fx, fy, fw, fh = 62, 19, 28, 20
    hline(a, fx + 1, fx + fw + 1, fy + fh, P["wall_lo2"])   # drop shadow
    vline(a, fx + fw, fy + 1, fy + fh + 1, P["wall_lo2"])
    rect(a, fx, fy, fw, fh, P["gold"])
    hline(a, fx, fx + fw, fy, P["gold_hi"])
    vline(a, fx, fy, fy + fh, P["gold_hi"])
    hline(a, fx, fx + fw, fy + fh - 1, P["gold_lo"])
    vline(a, fx + fw - 1, fy, fy + fh, P["gold_lo"])
    ix, iy, iw, ih = fx + 2, fy + 2, fw - 4, fh - 4
    for y in range(iy, iy + ih):
        for x in range(ix, ix + iw):
            t = 0.5 + 0.5 * np.sin(x * 0.7 + y * 0.35)
            a[y, x] = P["water2"] if t > B4[y % 4, x % 4] else P["water"]
    pads = [(ix + 2, iy + 3), (ix + 9, iy + 7), (ix + 16, iy + 3), (ix + 5, iy + 11), (ix + 14, iy + 11), (ix + 19, iy + 8)]
    for (x, y) in pads:
        rect(a, x, y, 3, 1, P["pad"])
        rect(a, x + 1, y + 1, 3, 1, P["pad2"])
        px(a, x + 1, y, P["lily"])
    for (x, y) in [(ix + 11, iy + 2), (ix + 3, iy + 7)]:
        px(a, x, y, P["cream"])


# ------------------------------------------------------------------ props
def closet():
    """Wardrobe in the back-left corner. Origin: bottom centre of its front face."""
    w, top, front = 28, 5, 44
    a = canvas(w, top + front)
    # top surface
    rect(a, 0, 0, w, top, P["wood_hi"])
    hline(a, 0, w, 0, P["wood_hi2"])
    hline(a, 0, w, top - 1, P["wood"])
    # front face, lit a little more on the right (toward the window)
    rect(a, 0, top, w, front, P["wood"])
    for y in range(top, top + front):
        for x in range(w):
            if (x / w) * 0.55 > B4[y % 4, x % 4]:
                a[y, x] = P["wood_hi"] if x > w // 2 else a[y, x]
    # crown moulding
    hline(a, 0, w, top, P["wood_hi2"])
    hline(a, 0, w, top + 1, P["wood_lo"])
    # two doors with inset panels
    for dx in (2, w // 2 + 1):
        dw = w // 2 - 3
        rect(a, dx, top + 4, dw, front - 9, P["wood_lo"])
        rect(a, dx + 1, top + 5, dw - 2, front - 11, P["wood"])
        for (py0, ph) in ((top + 7, 14), (top + 24, 13)):
            rect(a, dx + 2, py0, dw - 4, ph, P["wood_lo"])
            rect(a, dx + 3, py0 + 1, dw - 5, ph - 1, P["wood"])
            hline(a, dx + 2, dx + dw - 2, py0 + ph - 1, P["wood_hi"])
    vline(a, w // 2, top + 4, top + front - 5, P["wood_lo2"])
    # brass knobs
    px(a, w // 2 - 2, top + 21, P["brass"])
    px(a, w // 2 + 2, top + 21, P["brass"])
    # base and feet
    rect(a, 0, top + front - 4, w, 2, P["wood_lo"])
    rect(a, 1, top + front - 2, 3, 2, P["wood_lo2"])
    rect(a, w - 4, top + front - 2, 3, 2, P["wood_lo2"])
    outline(a)
    return a


def cabinet():
    """Low cabinet below the closet, with a lamp and a small framed photo on top."""
    w, top, front, extra = 22, 9, 14, 10
    a = canvas(w, extra + top + front)
    y0 = extra
    rect(a, 0, y0, w, top, P["wood_hi"])
    hline(a, 0, w, y0, P["wood_hi2"])
    hline(a, 0, w, y0 + top - 1, P["wood"])
    rect(a, 0, y0 + top, w, front, P["wood"])
    hline(a, 0, w, y0 + top, P["wood_lo"])
    # drawer and door
    rect(a, 2, y0 + top + 2, w - 4, 4, P["wood_lo"])
    rect(a, 3, y0 + top + 3, w - 6, 2, P["wood_hi"])
    px(a, w // 2, y0 + top + 3, P["brass"])
    rect(a, 2, y0 + top + 7, w - 4, front - 9, P["wood_lo"])
    rect(a, 3, y0 + top + 8, w - 6, front - 11, P["wood"])
    px(a, w // 2 + 3, y0 + top + 9, P["brass"])
    rect(a, 1, y0 + top + front - 1, 2, 1, P["wood_lo2"])
    rect(a, w - 3, y0 + top + front - 1, 2, 1, P["wood_lo2"])
    # lamp: base, stem and a warm shade
    rect(a, 4, y0 + 4, 4, 2, P["brass_lo"])
    vline(a, 5, y0 - 2, y0 + 4, P["brass"])
    rect(a, 2, y0 - 8, 8, 6, P["lamp"])
    hline(a, 3, 9, y0 - 9, P["lamp"])
    vline(a, 9, y0 - 8, y0 - 2, P["lamp_lo"])
    hline(a, 2, 10, y0 - 3, P["lamp_lo"])
    # small framed photo (a family picture)
    rect(a, 13, y0 - 2, 6, 7, P["gold"])
    rect(a, 14, y0 - 1, 4, 5, P["cream_lo"])
    px(a, 15, y0, P["wood_lo"])
    px(a, 16, y0 + 1, P["wood_lo"])
    rect(a, 15, y0 + 2, 2, 2, P["wood"])
    outline(a)
    return a


def bed():
    """Bed along the right wall, headboard against the back wall."""
    w, head, length, front = 34, 12, 52, 8
    a = canvas(w, head + length + front)
    # headboard: rounded top with spindles
    rect(a, 0, 3, w, head, P["wood"])
    hline(a, 2, w - 2, 1, P["wood"])
    hline(a, 1, w - 1, 2, P["wood"])
    hline(a, 2, w - 2, 1, P["wood_hi2"])
    for x in range(4, w - 3, 4):
        vline(a, x, 5, head + 1, P["wood_lo"])
        vline(a, x + 1, 5, head + 1, P["wood_hi"])
    hline(a, 0, w, head + 1, P["wood_lo2"])
    y = head + 2
    # sheet and pillow
    rect(a, 1, y, w - 2, 14, P["pillow_lo"])
    rect(a, 4, y + 1, w - 8, 9, P["pillow"])
    hline(a, 5, w - 5, y + 9, P["pillow_lo"])
    px(a, 4, y + 1, P["pillow_lo"]); px(a, w - 5, y + 1, P["pillow_lo"])
    # folded-over sheet
    rect(a, 1, y + 11, w - 2, 3, P["cream"])
    hline(a, 1, w - 1, y + 13, P["cream_lo"])
    # quilt: patchwork squares
    qy = y + 14
    rect(a, 1, qy, w - 2, length - 14, P["quilt"])
    colours = [P["quilt"], P["quilt2"], P["quilt3"], P["quilt2"], P["quilt_pink"], P["quilt"]]
    k = 0
    for by in range(qy, qy + length - 14, 8):
        for bx in range(1, w - 1, 8):
            rect(a, bx, by, min(8, w - 1 - bx), min(8, qy + length - 14 - by), colours[k % len(colours)])
            k += 1
        k += 3
    for by in range(qy, qy + length - 14, 8):
        hline(a, 1, w - 1, by, P["quilt_lo"])
    for bx in range(1, w - 1, 8):
        vline(a, bx, qy, qy + length - 14, P["quilt_lo"])
    # light falls from the window on the left: lit left edge, shaded right
    for yy in range(qy, qy + length - 14):
        for xx in range(1, w - 1):
            if (xx / w) * 0.5 > B4[yy % 4, xx % 4] + 0.25:
                r, g, b, al = a[yy, xx]
                a[yy, xx] = (int(r * 0.82), int(g * 0.82), int(b * 0.9), al)
    # quilt hanging over the front, then the footboard
    fy = head + length
    rect(a, 1, fy - 2, w - 2, 3, P["quilt_lo"])
    rect(a, 0, fy, w, front, P["wood"])
    hline(a, 0, w, fy, P["wood_hi2"])
    hline(a, 0, w, fy + front - 2, P["wood_lo"])
    rect(a, 0, fy + front - 1, 3, 1, P["wood_lo2"])
    rect(a, w - 3, fy + front - 1, 3, 1, P["wood_lo2"])
    # left side of the mattress, seen from the room
    vline(a, 0, head + 2, fy, P["quilt_lo"])
    outline(a)
    return a


def outline(a):
    """Dark 1-px outline around the sprite's silhouette (inside its bounds)."""
    alpha = a[:, :, 3] > 0
    h, w = alpha.shape
    edge = np.zeros_like(alpha)
    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                continue
            if x == 0 or y == 0 or x == w - 1 or y == h - 1 or not (alpha[y - 1, x] and alpha[y + 1, x] and alpha[y, x - 1] and alpha[y, x + 1]):
                edge[y, x] = True
    a[edge] = P["outline"]


# ------------------------------------------------------------------ shadows (baked into the floor)
def furniture_shadows(a):
    # closet: falls down-left, away from the window
    darken_where(a, IN_X0, 58, 34, 14, lambda x, y: (1 - (y - 60) / 11.0) * (1 if x < 58 - (y - 60) * 0.4 else 0) if y >= 60 else 0)
    # cabinet
    darken_where(a, IN_X0, 94, 28, 10, lambda x, y: (1 - (y - 96) / 7.0) * (1 if x < 52 - (y - 96) * 0.4 else 0) if y >= 96 else 0)
    # bed: falls down-right toward the wall
    darken_where(a, 170, 100, 40, 12, lambda x, y: (1 - (y - 108) / 8.0) * (1 if x > 174 + (y - 108) * 0.6 else 0) if y >= 108 else 0)
    # bed's long left side throws a thin shadow onto the carpet
    darken_where(a, 168, 52, 8, 56, lambda x, y: 1 - (175 - x) / 4.0 if x <= 175 else 0)


# ------------------------------------------------------------------ sunlight (additive overlay)
def sunlight():
    a = canvas(W, H)
    warm = np.array([255, 236, 178], float)
    # patch on the carpet: the window's shape, sheared down-left, with the cross of the frame
    top, bot = 70, 104
    for y in range(top, bot):
        t = (y - top) / (bot - top)
        x0 = 104 - 14 * t
        x1 = x0 + 36
        for x in range(int(x0) - 1, int(x1) + 2):
            inside = x0 <= x < x1
            edge = min(x - x0, x1 - x, y - top, bot - 1 - y)
            if not inside:
                continue
            mid_x = x0 + 18
            if abs(x - mid_x) < 1.2 or abs(y - (top + bot) / 2) < 1.2:
                continue  # shadow of the window's cross bars
            strength = 0.27 if edge > 1.5 else (0.27 if 0.5 > B4[y % 4, x % 4] else 0.13)
            a[y, x, :3] = warm.astype(np.uint8)
            a[y, x, 3] = int(255 * strength)
    # faint shaft from the window down to the patch
    for y in range(43, top):
        t = (y - 43) / (top - 43)
        x0 = 106 - 2 * t
        x1 = 142 - 4 * t - 30 * t
        x0 = 106 - (106 - 104) * t
        x1 = 142 - (142 - 140) * t
        for x in range(int(min(x0, 104)), int(max(x1, 140))):
            sx0 = 106 + (104 - 106) * t - 0 * t
            sx0 = 106 - 2 * t - 0
            left = 106 + (104 - 106) * t
            right = 142 + (140 - 142) * t
            if left <= x < right and 0.13 > B4[y % 4, x % 4] * (1.0 - 0.5 * t):
                a[y, x, :3] = warm.astype(np.uint8)
                a[y, x, 3] = 34
    # glass glows
    for y in range(16, 42):
        for x in range(106, 142):
            a[y, x, :3] = (255, 250, 230)
            a[y, x, 3] = 22
    return a


def save(a, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, name))


if __name__ == "__main__":
    bg = background()
    furniture_shadows(bg)
    save(bg, "background.png")
    save(closet(), "closet.png")
    save(cabinet(), "cabinet.png")
    save(bed(), "bed.png")
    save(sunlight(), "sunlight.png")
    print("wrote", os.path.abspath(OUT))
