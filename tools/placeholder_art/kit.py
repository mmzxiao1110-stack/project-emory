"""Materials, wall decorations and furniture for the angled rooms (used with iso.py).

Texture functions take (u, v, p): u and v are distances across the face, p is the world
point (x, y, z). Wall decorations are drawn by checking the world position on the wall.
"""
import math
import numpy as np
from iso import Face, box, solid, same, hexc, h2, next_ident, B4

C = {k: hexc(v) for k, v in {
    # wallpapers
    "wall": "c2b08c", "stripe": "b5a382", "flower": "c98a95", "leaf": "8f9f78",
    "wall_g": "a9b394", "stripe_g": "9aa586", "wall_b": "aab4bd", "stripe_b": "9ba6b0",
    "wall_y": "d2c08e", "stripe_y": "c4b27f", "wall_s": "b8a38f", "stripe_s": "aa9581",
    "base": "6b4a3a", "base_hi": "8a6248", "base_lo": "4a3229",
    # floors
    "carpet": "7a5266", "carpet_lo": "664457", "carpet_hi": "8b6176",
    "oak": "8a6142", "oak_lo": "75513a", "oak_hi": "9b6f4d", "oak_line": "5f4130",
    "tile_a": "d9d3bd", "tile_b": "6f9a86", "tile_c": "e3dcc5", "tile_d": "8aa7b8",
    "lino": "b9ae8c", "lino_lo": "a89d7c", "lino_fleck": "8d836a",
    "grass": "6f9a4f", "grass_lo": "5d8742", "grass_hi": "86ad5e", "dirt": "7a5a3e",
    # wood and fabric
    "wood": "6b4a3a", "wood_lo": "553a2e", "wood_lo2": "40291f", "wood_hi": "845c45", "wood_hi2": "9c7254",
    "pine": "b48a5a", "pine_lo": "9a7449", "pine_hi": "c79d6b",
    "brass": "d8b45c", "chrome": "c9cfd2", "chrome_lo": "8f979b",
    "cream": "ece2cc", "cream_lo": "cfc2a6", "white": "f2efe6", "white_lo": "d6d2c6", "enamel": "eae6da",
    "glass_top": "8fbcd4", "glass_bot": "d7ecee",
    "curtain": "c47f8c", "curtain_lo": "a1616e", "curtain_hi": "d99ba6",
    "curtain_y": "d9b45e", "curtain_y_lo": "b8933f", "curtain_y_hi": "e8c879",
    "gold": "9a7740", "gold_hi": "c39d58", "gold_lo": "6f5530",
    "water": "4f7d87", "water2": "6a9a9a", "pad": "86a96c", "lily": "e6a6b4",
    "quilt": "8ea6c6", "quilt2": "a9bcd8", "quilt3": "7890b2", "quilt_pink": "d6a0aa", "quilt_lo": "62799c",
    "pillow": "f3ebda", "pillow_lo": "d9cdb4", "lamp": "f4e2b0",
    "sofa": "7d8a5a", "sofa_lo": "66724a", "sofa_hi": "92a06b",
    "chair_red": "a5544a", "chair_red_lo": "86423a",
    "rug_red": "8f3f3a", "rug_navy": "33405e", "rug_cream": "d8c7a2", "rug_gold": "c19a4a",
    "black": "17131b", "black_hi": "3a3442", "black_hi2": "5b5466", "ivory": "f4eedc", "ivory_lo": "d8d0bb",
    "felt": "8f2f35", "harp": "c9a24e", "harp_lo": "9b7a34", "string": "e6dcc0",
    "chalk": "2f4a3c", "chalk_lo": "263d31", "chalk_line": "dfe6dc",
    "porcelain": "f1efe8", "porcelain_lo": "cfcbbf", "tub_in": "dcd8cc",
    "fridge": "e9e4d6", "fridge_lo": "cbc5b4", "counter": "d9a95a", "counter_lo": "b88b44",
    "screen": "4d5a52", "screen_hi": "6f7d72", "tv_wood": "5e3f2c",
    "book1": "8f3f3a", "book2": "33405e", "book3": "5d7a4a", "book4": "b58a3c", "book5": "6b4a6a",
    "desk_top": "b9905d", "desk_metal": "5f6b6e", "desk_metal_lo": "4a5457",
    "top": "2b2235",
}.items()}


# The house's materials in the colours of the cosy room picture (tools/palette/house.json):
# warm cream walls, honey wood, slate-blue upholstery, rust and mint accents.
for _k, _v in {"wall": "ecd0ac", "wall_g": "dac6ad", "wall_b": "d2bda0", "wall_y": "ecd0ac", "wall_s": "dac6ad",
               "stripe": "dac6ad", "stripe_g": "c5b59a", "stripe_b": "c3ae8a", "stripe_y": "dac6ad", "stripe_s": "c5b59a",
               "oak": "c29555", "oak_lo": "ab844b", "oak_hi": "dea03e", "oak_line": "7c5c31",
               "wood": "956b39", "wood_lo": "734e25", "wood_lo2": "5c3613", "wood_hi": "aa763a", "wood_hi2": "b68149",
               "pine": "c29555", "pine_lo": "aa763a", "pine_hi": "dea03e",
               "sofa": "666e6a", "sofa_lo": "51534f", "sofa_hi": "7a837d",
               "tile_a": "eadec9", "tile_b": "b0a898", "tile_c": "eadec9", "tile_d": "c5b59a",
               "lino": "dac6ad", "lino_lo": "c5b59a", "lino_fleck": "b0a898",
               "white": "eadec9", "white_lo": "c6d4c4", "cream": "eadec9", "cream_lo": "dac6ad",
               "rug_red": "98551f", "rug_navy": "373d30", "rug_cream": "ecd0ac", "rug_gold": "dea03e",
               "carpet": "b0a898", "carpet_lo": "a3937c", "carpet_hi": "c5b59a",
               "quilt": "5dabb4", "quilt2": "93bd9d", "quilt3": "5dabb4", "quilt_pink": "e0b0c0", "quilt_lo": "7ba27f",
               "chair_red": "98551f", "chair_red_lo": "734e25", "counter": "dea03e", "counter_lo": "c29555",
               "book1": "98551f", "book2": "5dabb4", "book3": "7ba27f", "book4": "dea03e", "book5": "cd4685",
               "curtain": "e0b0c0", "curtain_lo": "cd4685", "curtain_hi": "eadec9",
               "black": "0d0d02", "black_hi": "373d30", "black_hi2": "51534f"}.items():
    C[_k] = hexc(_v)


def pick(c):
    return C[c] if isinstance(c, str) else np.array(c, float)


# --------------------------------------------------------------------------- floors
def carpet(base="carpet", lo="carpet_lo", hi="carpet_hi"):
    b, l, h = pick(base), pick(lo), pick(hi)

    def f(u, v, p):
        r = h2(p[0], p[2])
        return l if r < 0.045 else (h if r < 0.075 else b)
    return f


def wood_floor(base="oak", lo="oak_lo", hi="oak_hi", line="oak_line", plank=6, length=34):
    b, l, h, ln = pick(base), pick(lo), pick(hi), pick(line)

    def f(u, v, p):
        x, z = p[0], p[2]
        row = int(math.floor(z / plank))
        if (z % plank) < 1:
            return ln
        off = (row * 13) % length
        if ((x + off) % length) < 1:
            return ln
        tone = h2(row, math.floor((x + off) / length))
        c = l if tone < 0.3 else (h if tone > 0.8 else b)
        if h2(x * 0.5, row) > 0.93:
            c = c * 0.93
        return c
    return f


def checker(a="tile_a", b="tile_b", size=8, grout=None):
    ca, cb = pick(a), pick(b)
    g = pick(grout) if grout else None

    def f(u, v, p):
        x, z = p[0], p[2]
        if g is not None and ((x % size) < 0.8 or (z % size) < 0.8):
            return g
        return ca if (int(math.floor(x / size)) + int(math.floor(z / size))) % 2 == 0 else cb
    return f


def linoleum():
    def f(u, v, p):
        r = h2(p[0] * 0.7, p[2] * 0.7)
        if r < 0.05:
            return C["lino_fleck"]
        if (p[2] % 16) < 0.7 or (p[0] % 16) < 0.7:
            return C["lino_lo"]
        return C["lino"]
    return f


def grass():
    def f(u, v, p):
        r = h2(p[0], p[2])
        if r < 0.10:
            return C["grass_lo"]
        if r < 0.16:
            return C["grass_hi"]
        if h2(p[0] * 0.3, p[2] * 0.3) < 0.04:
            return C["grass_hi"] * 1.05
        return C["grass"]
    return f


def with_rug(base, rect, kind="persian"):
    """A floor texture with a rug laid on it. rect = (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = rect

    def f(u, v, p):
        x, z = p[0], p[2]
        if not (x0 <= x < x1 and z0 <= z < z1):
            return base(u, v, p)
        dx, dz = min(x - x0, x1 - 1 - x), min(z - z0, z1 - 1 - z)
        d = min(dx, dz)
        if kind == "persian":
            if d < 1:
                return C["rug_cream"]
            if d < 4:
                return C["rug_navy"] if (int(x + z) % 4) < 2 else C["rug_gold"]
            if d < 5:
                return C["rug_cream"]
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            m = abs(x - cx) / ((x1 - x0) / 2) + abs(z - cz) / ((z1 - z0) / 2)
            if m < 0.35:
                return C["rug_navy"] if m < 0.18 else C["rug_gold"]
            if (int(x / 3) + int(z / 3)) % 7 == 0:
                return C["rug_gold"]
            return C["rug_red"]
        if kind == "braided":
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            e = ((x - cx) / ((x1 - x0) / 2)) ** 2 + ((z - cz) / ((z1 - z0) / 2)) ** 2
            if e > 1:
                return base(u, v, p)
            return [hexc("8a5a3a"), hexc("c9a24e"), hexc("6f8a5a"), hexc("b58a3c")][min(3, int(e * 4))]
        if kind == "mat":
            if d < 1:
                return hexc("5a4630")
            return hexc("8f7350") if (int(z) % 2 == 0) else hexc("7d6345")
        return base(u, v, p)
    return f


# --------------------------------------------------------------------------- walls
def wallpaper(H, base="wall", stripe="stripe", flower="flower", leaf="leaf"):
    """A plain painted wall in its base colour (no stripes, flowers or skirting). The other
    arguments are kept so room descriptions don't need to change."""
    b = pick(base)
    skirt, skirt_top = pick("stripe_s") * 0.95, pick("cream")
    return lambda u, v, p: (skirt if p[1] < 2.5 else (skirt_top if p[1] < 3.2 else b))


def wall(H, base_tex, decals, along="x"):
    """A wall texture with decorations. Each decal: (a0, a1, y0, y1, fn(a, y) -> colour or None).
    a is the position along the wall (x for the back wall, z for side walls), y the height."""
    def f(u, v, p):
        a = p[0] if along == "x" else p[2]
        y = p[1]
        for (a0, a1, y0, y1, fn) in decals:
            if a0 <= a < a1 and y0 <= y < y1:
                c = fn(a - a0, y - y0)
                if c is not None:
                    return c
        return base_tex(u, v, p)
    return f


def d_window(a0, w, y0, h, curtains="curtain"):
    """Window with frame, cross bars, sill and curtains."""
    c0, c1, c2 = pick(curtains), pick(curtains + "_lo"), pick(curtains + "_hi")

    def fn(a, y):
        # a: 0..w+16 (7 px curtain each side), y: 0..h+6
        wa, wy = a - 8, y - 3
        if a < 7 or a >= w + 9:
            if wy > h + 1:
                return None
            k = int(a) % 3
            return [c2, c0, c1][k]
        if wy < 0:
            return C["cream"] if wy >= -2 else None  # sill
        if wy >= h + 2:
            return C["wood_lo"] if wy < h + 3.5 else None  # curtain rod
        if wa < 0 or wa >= w or wy >= h or wy < 0:
            return C["cream"] if (wy < h + 2) else None
        if abs(wa - w / 2) < 1 or abs(wy - h / 2) < 1:
            return C["cream"]
        t = 1 - wy / h
        return C["glass_top"] if t < 0.45 else C["glass_bot"]
    return (a0 - 8, a0 + w + 9, y0 - 3, y0 + h + 4, fn)


def d_frame(a0, w, y0, h, art="monet"):
    def fn(a, y):
        if a < 2 or a >= w - 2 or y < 2 or y >= h - 2:
            return C["gold_hi"] if (y > h - 2 or a < 1) else C["gold"]
        ia, iy = a - 2, y - 2
        if art == "monet":
            t = 0.5 + 0.5 * math.sin(a * 0.7 + y * 0.35)
            c = C["water2"] if t > B4[int(y) % 4, int(a) % 4] else C["water"]
            if h2(a, y * 3) > 0.9:
                c = C["pad"]
            if h2(a * 5, y) > 0.97:
                c = C["lily"]
            return c
        if art == "family":  # a portrait: two figures
            bg = hexc("b9a98a")
            for cx in (w * 0.35, w * 0.65):
                if abs(a - cx) < 2 and y > h * 0.55:
                    return hexc("ecd9b8")
                if abs(a - cx) < 3 and y < h * 0.55:
                    return hexc("4a3a3a")
            return bg
        if art == "landscape":
            if y > h * 0.55:
                return hexc("9cc0d0")
            return hexc("6f8f52") if h2(a, y) > 0.3 else hexc("86a96c")
        if art == "flowers":
            if h2(a * 3, y * 3) > 0.8:
                return [hexc("d97a7a"), hexc("e6c35c"), hexc("e6a6b4")][int(h2(a, y) * 3)]
            return hexc("4f6a4a")
        return hexc("8c8c8c")
    return (a0, a0 + w, y0, y0 + h, fn)


def d_clock(a0, y0, r=5, hands=True):
    def fn(a, y):
        dx, dy = a - r, y - r
        d = math.hypot(dx, dy)
        if d > r:
            return None
        if d > r - 1.2:
            return C["wood_lo"]
        if hands and ((abs(dx) < 0.6 and 0 <= dy < r - 1.5) or (abs(dy) < 0.6 and 0 <= dx < r - 2.5)):
            return C["black"]
        return C["cream"]
    return (a0, a0 + 2 * r, y0, y0 + 2 * r, fn)


def d_door(a0, w, h, knob_right=True, color="wood"):
    base, lo, hi = pick(color), pick(color + "_lo"), pick(color + "_hi")

    def fn(a, y):
        if a < 1.5 or a >= w - 1.5 or y >= h - 1.5:
            return C["cream_lo"]  # frame
        ia, iy = a - 1.5, y
        if (abs(ia - (w - 3) * 0.75) < 1 if knob_right else abs(ia - (w - 3) * 0.25) < 1) and abs(iy - h * 0.45) < 1:
            return C["brass"]
        for (py0, py1) in ((h * 0.1, h * 0.42), (h * 0.52, h * 0.88)):
            if py0 <= iy < py1 and 3 <= ia < w - 6:
                if iy < py0 + 1 or ia < 4:
                    return lo
                return hi if ia > w - 8 else base
        return base
    return (a0, a0 + w, 0, h, fn)


def d_chalkboard(a0, w, y0, h, lines=()):
    def fn(a, y):
        if a < 2 or a >= w - 2 or y < 2 or y >= h - 2:
            return C["wood_hi"] if y >= 2 else C["wood_lo"]
        ia, iy = int(a - 2), int(h - 2 - y)  # iy from the top
        for (lx, ly, ln) in lines:
            if ly <= iy < ly + 1 and lx <= ia < lx + ln and (ia - lx) % 3 != 2:
                return C["chalk_line"]
        return C["chalk"] if h2(a, y) > 0.06 else C["chalk_lo"]
    return (a0, a0 + w, y0, y0 + h, fn)


def d_alphabet(a0, w, y0):
    cols = [hexc("d97a7a"), hexc("e6c35c"), hexc("7fa7c9"), hexc("8fb87a")]

    def fn(a, y):
        cell = int(a // 5)
        if (a % 5) < 0.8:
            return C["cream_lo"]
        if 1 <= y < 4 and 1.5 <= (a % 5) < 3.5:
            return hexc("3a3442")
        return cols[cell % 4] if y < 0.8 else C["cream"]
    return (a0, a0 + w, y0, y0 + 5, fn)


def d_flag(a0, y0):
    def fn(a, y):
        if a < 1:
            return C["brass"] if y > 0 else None
        fy = 9 - y
        if a < 6 and fy < 5:
            return hexc("33405e") if h2(a, y) > 0.2 else C["white"]
        return hexc("a5443e") if int(fy) % 2 == 0 else C["white"]
    return (a0, a0 + 16, y0, y0 + 10, fn)


def d_rect(a0, w, y0, h, color, border=None):
    c, b = pick(color), pick(border) if border else None

    def fn(a, y):
        if b is not None and (a < 1 or a >= w - 1 or y < 1 or y >= h - 1):
            return b
        return c
    return (a0, a0 + w, y0, y0 + h, fn)


def d_hooks(a0, w, y0, coats=((2, "c47f8c"), (8, "5b6c8a"), (14, "8a6248"))):
    def fn(a, y):
        if y >= 9 and y < 11:
            return C["wood"]
        for (ax, col) in coats:
            if ax <= a < ax + 5 and y < 9:
                cc = hexc(col)
                return cc * (0.85 if a > ax + 3 else 1.0)
        return None
    return (a0, a0 + w, y0, y0 + 11, fn)


def d_mirror(a0, w, y0, h):
    def fn(a, y):
        if a < 1 or a >= w - 1 or y < 1 or y >= h - 1:
            return C["chrome_lo"]
        return hexc("b8ccd4") if (a + y) % 9 > 1.5 else hexc("dfeaee")
    return (a0, a0 + w, y0, y0 + h, fn)


# --------------------------------------------------------------------------- furniture
def wood_tex(kind, base="wood"):
    b = pick(base)
    lo, hi = b * 0.82, b * 1.15

    def f(u, v, p):
        if kind == "top":
            return hi
        return lo if int(u) % 9 == 0 else b
    return f


def bed(x0, z0, length=52, width=30):
    """Bed with headboard against z0 (back), foot toward +z."""
    x1, z1 = x0 + width, z0 + 3 + length

    def mattress(kind):
        def f(u, v, p):
            x, z = p[0], p[2]
            if kind == "top":
                zz = z - (z0 + 3)
                if zz < 11:
                    return C["pillow"] if 3 < x - x0 < width - 3 and 1 < zz < 10 else C["pillow_lo"]
                if zz < 14:
                    return C["cream"]
                gx, gz = int((x - x0) // 8), int((zz - 14) // 8)
                if int(x - x0) % 8 == 0 or int(zz - 14) % 8 == 0:
                    return C["quilt_lo"]
                return [C["quilt"], C["quilt2"], C["quilt3"], C["quilt2"], C["quilt_pink"], C["quilt"]][(gx + gz * 4) % 6]
            iv = int(v)
            if kind == "front":
                if iv < 3:
                    return C["quilt_lo"]
                return C["wood_hi2"] if iv == 3 else (C["wood_lo"] if iv > 9 else C["wood"])
            return C["quilt_lo"] if iv < 4 else C["wood"]
        return f

    def head(kind):
        def f(u, v, p):
            if kind == "top":
                return C["wood_hi2"]
            return C["wood_lo"] if int(u) % 4 == 0 and kind == "front" else C["wood"]
        return f
    return box(x0, x1, 0, 12, z0 + 3, z1, mattress) + box(x0, x1, 0, 22, z0, z0 + 3, head), (x0, x1, z0, z1)


def wardrobe(x0, z0, w=24, d=11, h=44):
    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                return C["wood_hi"] if int(u) % 7 else C["wood_hi2"]
            iu, iv = int(u), int(v)
            if kind != "front":
                return C["wood_lo2"] if iv > h - 3 else C["wood_lo"]
            if iv < 2:
                return C["wood_hi2"]
            if iv > h - 3:
                return C["wood_lo2"]
            mid = w // 2
            if iu == mid or iu in (1, w - 2) or iv in (3, h - 4):
                return C["wood_lo"]
            if iv in (6, h // 2 - 3, h // 2, h - 8) and 3 < iu % mid < mid - 2:
                return C["wood_lo"]
            if iv == h // 2 - 1 and iu in (mid - 2, mid + 2):
                return C["brass"]
            return C["wood_hi"] if iu > w - 6 else C["wood"]
        return f
    return box(x0, x0 + w, 0, h, z0, z0 + d, tex), (x0, x0 + w, z0, z0 + d)


def drawers(x0, z0, w=20, d=10, h=14, base="wood"):
    b = pick(base)

    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                return b * 1.15
            iu, iv = int(u), int(v)
            if kind == "front":
                if iv in (0, h // 3, 2 * h // 3) or iu in (0, w - 1):
                    return b * 0.8
                if iu == w // 2 and iv in (h // 6, h // 2, 5 * h // 6):
                    return C["brass"]
                return b
            return b * 0.8
        return f
    return box(x0, x0 + w, 0, h, z0, z0 + d, tex), (x0, x0 + w, z0, z0 + d)


def lamp_on(x, z, y):
    return box(x, x + 4, y, y + 6, z, z + 4, lambda k: solid(C["lamp"] * (0.9 if k == "front" else 1)), {"top": 1, "front": 0.9, "right": 0.95}) + \
        box(x + 1.5, x + 2.5, y - 0.1, y, z + 1.5, z + 2.5, same(solid(C["brass"])))


def sofa(x0, z0, w=46, d=18, facing="front"):
    """Three-seat sofa. facing='front' = seat faces +z; 'back' = we see its back."""
    s, lo, hi = C["sofa"], C["sofa_lo"], C["sofa_hi"]
    faces = []
    if facing == "front":
        faces += box(x0, x0 + w, 0, 8, z0 + 6, z0 + d, lambda k: lambda u, v, p: hi if k == "top" and int(u) % 15 == 0 else (s if k == "top" else lo))
        faces += box(x0, x0 + w, 0, 18, z0, z0 + 6, lambda k: lambda u, v, p: s if k != "top" else hi)
    else:
        faces += box(x0, x0 + w, 0, 8, z0, z0 + d - 6, lambda k: lambda u, v, p: hi if k == "top" and int(u) % 15 == 0 else (s if k == "top" else lo))
        faces += box(x0, x0 + w, 0, 17, z0 + d - 6, z0 + d, lambda k: lambda u, v, p: (hi if k == "top" else (lo if int(v) > 14 else s)))
    faces += box(x0 - 4, x0, 0, 13, z0, z0 + d, lambda k: solid(hi if k == "top" else s))
    faces += box(x0 + w, x0 + w + 4, 0, 13, z0, z0 + d, lambda k: solid(hi if k == "top" else s))
    # throw pillows on the seat, against the back
    zp = z0 + 6 if facing == "front" else z0 + d - 10
    for (px, col) in ((x0 + 3, hexc("e0b0c0")), (x0 + w - 10, hexc("93bd9d"))):
        faces += box(px, px + 7, 8, 14, zp, zp + 3, lambda k, c=col: solid(c * (1.08 if k == "top" else 0.92)))
    return faces, (x0 - 4, x0 + w + 4, z0, z0 + d)


def armchair(x0, z0, color="chair_red"):
    s = pick(color)
    lo = s * 0.82
    faces = box(x0, x0 + 18, 0, 8, z0 + 5, z0 + 18, lambda k: solid(s * 1.1 if k == "top" else lo))
    faces += box(x0, x0 + 18, 0, 18, z0, z0 + 5, lambda k: solid(s * 1.1 if k == "top" else s))
    faces += box(x0 - 3, x0, 0, 12, z0, z0 + 18, lambda k: solid(s * 1.1 if k == "top" else s))
    faces += box(x0 + 18, x0 + 21, 0, 12, z0, z0 + 18, lambda k: solid(s * 1.1 if k == "top" else s))
    return faces, (x0 - 3, x0 + 21, z0, z0 + 18)


def tv_console(x0, z0, w=30, d=12, h=24, screen_on=False):
    """1960s wooden console TV with a rounded screen and two knobs, screen facing +z."""
    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                return C["tv_wood"] * 1.2
            if kind != "front":
                return C["tv_wood"] * 0.8
            iu, iv = u, v
            if iv > h - 4:  # legs area
                return C["tv_wood"] * 0.6 if (int(iu) in (2, 3, w - 4, w - 3)) else None
            sx0, sx1, sy0, sy1 = 3, w - 9, 3, h - 7
            if sx0 <= iu < sx1 and sy0 <= iv < sy1:
                corner = min(iu - sx0, sx1 - 1 - iu) + min(iv - sy0, sy1 - 1 - iv)
                if corner < 1.5:
                    return C["tv_wood"]
                if screen_on:
                    return C["screen_hi"] if h2(iu, iv * 3) > 0.4 else C["screen"]
                return C["screen"] if not (iu - sx0 < 4 and iv - sy0 < 3) else C["screen_hi"]
            if w - 7 <= iu < w - 4 and int(iv) in (5, 9):
                return C["brass"]
            if w - 7 <= iu < w - 3 and 12 <= iv < h - 6 and int(iv) % 2 == 0:
                return C["tv_wood"] * 0.7  # speaker grille
            return C["tv_wood"]
        return f
    faces = box(x0, x0 + w, 0, h, z0, z0 + d, tex)
    return faces, (x0, x0 + w, z0, z0 + d)


def table(x0, z0, w, d, h=16, top="pine", legs="pine_lo", thick=2):
    t, l = pick(top), pick(legs)
    faces = box(x0, x0 + w, h - thick, h, z0, z0 + d, lambda k: solid(t if k == "top" else t * 0.85))
    for (lx, lz) in ((x0 + 1, z0 + 1), (x0 + w - 3, z0 + 1), (x0 + 1, z0 + d - 3), (x0 + w - 3, z0 + d - 3)):
        faces += box(lx, lx + 2, 0, h - thick, lz, lz + 2, same(solid(l)))
    return faces, (x0, x0 + w, z0, z0 + d)


def chair(x0, z0, back="back", color="pine"):
    """Small wooden chair; back='back' puts the backrest on the -z side (chair faces +z)."""
    c = pick(color)
    faces = box(x0, x0 + 8, 8, 10, z0, z0 + 8, lambda k: solid(c * (1.1 if k == "top" else 0.85)))
    for (lx, lz) in ((x0, z0), (x0 + 6.5, z0), (x0, z0 + 6.5), (x0 + 6.5, z0 + 6.5)):
        faces += box(lx, lx + 1.5, 0, 8, lz, lz + 1.5, same(solid(c * 0.8)))
    if back == "back":
        faces += box(x0, x0 + 8, 10, 20, z0, z0 + 1.5, lambda k: solid(c * (1.1 if k == "top" else 0.95)))
    elif back == "front":
        faces += box(x0, x0 + 8, 10, 20, z0 + 6.5, z0 + 8, lambda k: solid(c * (1.1 if k == "top" else 0.95)))
    elif back == "left":
        faces += box(x0, x0 + 1.5, 10, 20, z0, z0 + 8, lambda k: solid(c * (1.1 if k == "top" else 0.95)))
    else:
        faces += box(x0 + 6.5, x0 + 8, 10, 20, z0, z0 + 8, lambda k: solid(c * (1.1 if k == "top" else 0.95)))
    return faces, (x0, x0 + 8, z0, z0 + 8)


def bookshelf(x0, z0, w=24, d=8, h=34):
    books = [C["book1"], C["book2"], C["book3"], C["book4"], C["book5"]]

    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                return C["wood_hi"]
            if kind != "front":
                return C["wood_lo"]
            iu, iv = int(u), int(v)
            if iu < 1 or iu >= w - 1 or iv < 1 or iv >= h - 1 or iv % 10 == 0:
                return C["wood"]
            shelf_v = iv % 10
            row = iv // 10
            k = int(h2(iu, row) * 5)
            tall = 5 + int(h2(iu * 7, row + 3) * 4)          # each book its own height
            if h2(iu // 3, row * 5) > 0.82:
                return C["wood_lo2"]                         # a gap on the shelf
            if 10 - shelf_v > tall:
                return C["wood_lo2"]
            if (10 - shelf_v) == tall:
                return books[k] * 1.12                       # the top of the book
            return books[k] * (0.9 if iu % 2 else 1.0)
        return f
    return box(x0, x0 + w, 0, h, z0, z0 + d, tex), (x0, x0 + w, z0, z0 + d)


def counter(x0, z0, w, d=12, h=18, sink=False, stove=False):
    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                if stove and w > 10:
                    lx = u % (w / 2)
                    lz = v
                    if (lx - w / 4) ** 2 + (lz - d / 2) ** 2 < 9 and (int(lx + lz) % 2 == 0):
                        return C["black_hi"]
                    return C["enamel"]
                if sink and abs(u - w / 2) < 7 and 2 < v < d - 2:
                    return C["chrome_lo"] if abs(u - w / 2) > 6 or v < 3 or v > d - 3 else C["chrome"]
                return C["counter"]
            if kind != "front":
                return C["white_lo"] if stove else C["pine_lo"]
            iu, iv = int(u), int(v)
            if iv < 2:
                return C["counter_lo"] if not stove else C["enamel"]
            if stove:
                if 4 <= iv < h - 3 and 2 <= iu < w - 2:
                    return C["black_hi"] if (iv < 6 or iu < 3 or iu >= w - 3) else C["black"]
                if iv == 3 and iu % 4 == 1:
                    return C["black"]
                return C["enamel"]
            if iv >= h - 2:
                return C["pine_lo"] * 0.7
            if iu % 12 == 0:
                return C["pine_lo"]
            if iu % 12 == 9 and iv == 6:
                return C["chrome"]
            return C["pine"]
        return f
    return box(x0, x0 + w, 0, h, z0, z0 + d, tex), (x0, x0 + w, z0, z0 + d)


def fridge(x0, z0, w=16, d=13, h=38):
    """Rounded 1950s/60s refrigerator."""
    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                return C["fridge"] if (2 < u < w - 2 and 2 < v < d - 2) else C["fridge_lo"]
            iu, iv = u, v
            if kind != "front":
                return C["fridge_lo"]
            if iv < 2 and (iu < 2 or iu > w - 2):
                return None
            if int(iv) == 12:
                return C["fridge_lo"]
            if w - 4 <= iu < w - 2 and (5 <= iv < 10 or 15 <= iv < 24):
                return C["chrome"]
            if iv >= h - 3:
                return C["chrome_lo"] if int(iu) % 2 == 0 else C["black_hi"]
            return C["fridge"] if iu > 2 else C["fridge_lo"]
        return f
    return box(x0, x0 + w, 0, h, z0, z0 + d, tex), (x0, x0 + w, z0, z0 + d)


def toilet(x0, z0):
    p, lo = C["porcelain"], C["porcelain_lo"]
    faces = box(x0, x0 + 10, 10, 20, z0, z0 + 5, lambda k: solid(p if k == "top" else lo))  # tank
    faces += box(x0 + 1, x0 + 9, 0, 9, z0 + 5, z0 + 15, lambda k: (lambda u, v, pt: (hexc("a9b8bd") if 2 < u < 6 and 2 < v < 8 else p)) if k == "top" else solid(lo))
    return faces, (x0, x0 + 10, z0, z0 + 15)


def bathtub(x0, z0, w=40, d=18, h=12):
    def tex(kind):
        def f(u, v, p):
            if kind == "top":
                if 2 < u < w - 2 and 2 < v < d - 2:
                    return C["tub_in"] if v > 4 else C["porcelain_lo"]
                return C["porcelain"]
            return C["porcelain"] if int(v) > 1 else C["porcelain_lo"]
        return f
    faces = box(x0, x0 + w, 0, h, z0, z0 + d, tex)
    faces += box(x0 + 2, x0 + 4, h, h + 5, z0 + 7, z0 + 9, same(solid(C["chrome"])))
    return faces, (x0, x0 + w, z0, z0 + d)


def pedestal_sink(x0, z0):
    p, lo = C["porcelain"], C["porcelain_lo"]
    faces = box(x0 + 3, x0 + 7, 0, 14, z0 + 3, z0 + 7, lambda k: solid(lo))
    faces += box(x0, x0 + 10, 14, 18, z0, z0 + 10, lambda k: (lambda u, v, pt: hexc("b8c6cb") if 2 < u < 8 and 2 < v < 8 else p) if k == "top" else solid(lo))
    faces += box(x0 + 4, x0 + 6, 18, 21, z0, z0 + 2, same(solid(C["chrome"])))
    return faces, (x0, x0 + 10, z0, z0 + 10)


def stairs(x0, z_bottom, w=26, steps=8, depth=9, rise=5.5, toward=-1):
    """Steps climbing toward -z (the back) from z_bottom."""
    faces = []
    for i in range(steps):
        z_front = z_bottom - i * depth
        z_back = z_front - depth
        top = (i + 1) * rise

        def tex(kind, i=i):
            def f(u, v, p):
                if kind == "top":
                    return C["oak_hi"] if v < 1.2 else (C["carpet"] if 5 < u < w - 5 else C["oak"])
                if kind == "front":
                    return C["oak_lo"] if int(v) > 3 else C["oak"]
                return C["cream_lo"]
            return f
        faces += box(x0, x0 + w, 0, top, min(z_front, z_back), max(z_front, z_back), tex)
    # banister on the open side
    faces += box(x0 + w, x0 + w + 2, 0, steps * rise + 14, z_bottom - steps * depth, z_bottom - steps * depth + 2, same(solid(C["wood"])))
    faces += box(x0 + w, x0 + w + 2, 0, 16, z_bottom - 2, z_bottom, same(solid(C["wood_hi"])))
    return faces, (x0, x0 + w + 2, z_bottom - steps * depth, z_bottom)


def school_desk(x0, z0):
    faces = box(x0, x0 + 14, 12, 14, z0, z0 + 9, lambda k: lambda u, v, p: (C["desk_top"] * (0.85 if k != "top" else 1.0)) if not (k == "top" and 1 < u < 4 and 1 < v < 3) else C["black_hi"])
    faces += box(x0 + 1, x0 + 13, 8, 12, z0 + 1, z0 + 8, same(solid(C["desk_metal_lo"])))
    for (lx, lz) in ((x0 + 1, z0 + 1), (x0 + 12, z0 + 1), (x0 + 1, z0 + 7), (x0 + 12, z0 + 7)):
        faces += box(lx, lx + 1, 0, 8, lz, lz + 1, same(solid(C["desk_metal"])))
    # chair behind it (toward +z), backrest on the far side from the desk
    faces += box(x0 + 3, x0 + 11, 7, 8.5, z0 + 11, z0 + 18, lambda k: solid(C["desk_top"] * (1 if k == "top" else 0.85)))
    faces += box(x0 + 3, x0 + 11, 8.5, 16, z0 + 17, z0 + 18, lambda k: solid(C["desk_top"] * (1 if k == "top" else 0.9)))
    for (lx, lz) in ((x0 + 3, z0 + 11), (x0 + 10, z0 + 11), (x0 + 3, z0 + 17), (x0 + 10, z0 + 17)):
        faces += box(lx, lx + 1, 0, 7, lz, lz + 1, same(solid(C["desk_metal"])))
    return faces, (x0, x0 + 14, z0, z0 + 9)


# --------------------------------------------------------------------------- the grand piano
def _poly_mask(poly):
    """Point-in-polygon mask for a list of (u, v) points."""
    def inside(u, v):
        n, c = len(poly), False
        j = n - 1
        for i in range(n):
            ui, vi = poly[i]
            uj, vj = poly[j]
            if ((vi > v) != (vj > v)) and (u < (uj - ui) * (v - vi) / (vj - vi + 1e-12) + ui):
                c = not c
            j = i
        return c
    return inside


def grand_piano(xk, zb, open_lid=True):
    """A grand piano seen the way an audience sees it: the keyboard at the left end (x = xk,
    facing -x, where the pianist sits facing right), the tail reaching right, the straight
    side at the back (z = zb) and the curved side toward the viewer. The lid is hinged on the
    straight side and propped open toward the viewer, so the gold frame and strings show."""
    L, W = 60.0, 38.0          # length (keyboard to tail) and width
    y0, y1 = 12.0, 24.0
    # outline in (a = along the length from the keyboard, b = across from the straight side)
    outline = [(0, 0), (0, W), (14, W), (22, W - 2), (30, W - 7), (38, W - 15), (46, W - 19), (54, W - 22), (L, W - 28), (L, 4), (L - 4, 0)]
    mask = _poly_mask(outline)
    black, hi, hi2 = C["black"], C["black_hi"], C["black_hi2"]
    faces = []

    def gloss(u, v, p, base=black):
        s = (p[0] * 0.55 - p[1] * 1.1 + p[2] * 0.35) % 24
        if s < 1.2:
            return hi2
        if s < 3.0:
            return hi
        return base

    def inside_tex(u, v, p):
        a, b = p[0] - xk, p[2] - zb
        if not (mask(a - 2, b) and mask(a + 2, b) and mask(a, b - 2) and mask(a, b + 2)):
            return black  # rim of the case
        if a < 7:
            return C["felt"] if a < 3 else C["wood_lo2"]  # dampers / felt by the keys
        if (a * 0.5 + b) % 17 < 1.6 and a > 12:
            return C["harp_lo"] * 0.75   # struts of the iron frame
        if int(b) % 3 == 0:
            return C["string"] if a > 9 else C["harp_lo"]
        if ((a - 30) / 14) ** 2 + ((b - 16) / 7) ** 2 < 1 and h2(a, b) > 0.55:
            return C["black_hi"]  # holes in the iron frame
        return C["harp"] if h2(a * 0.5, b * 0.5) > 0.15 else C["harp_lo"]

    faces.append(Face((xk, y1 - 0.5, zb), (L, 0, 0), (0, 0, W), inside_tex if open_lid else gloss,
                      1.0, (0, 1, 0), next_ident(), mask=lambda u, v: mask(u, v)))
    for i in range(len(outline)):
        (a0, b0), (a1, b1) = outline[i], outline[(i + 1) % len(outline)]
        ex, ez = a1 - a0, b1 - b0
        if ex * ex + ez * ez < 1e-6:
            continue
        faces.append(Face((xk + a0, y1, zb + b0), (ex, 0, ez), (0, -(y1 - y0), 0),
                          lambda u, v, p: hi if v < 1 else gloss(u, v, p), 0.92, (-ez, 0, ex), next_ident()))
    # keyboard sticking out on the left
    def keys(kind):
        def f(u, v, p):
            if kind == "top":
                kb = p[2] - (zb + 2)
                ka = p[0] - (xk - 7)
                if ka > 6:
                    return black
                o = kb % 14
                if ka < 3.6 and any(lo <= o < lo + 1.0 for lo in (1.5, 3.5, 7.5, 9.5, 11.5)):
                    return C["black"]
                return C["ivory_lo"] if (kb % 2) < 0.5 else C["ivory"]
            return gloss(u, v, p)
        return f
    faces += box(xk - 7, xk, 14, 16.5, zb + 2, zb + W - 2, keys)
    faces += box(xk - 7, xk + 1, 11, 19, zb, zb + 2, lambda k: lambda u, v, p: gloss(u, v, p))          # cheek blocks
    faces += box(xk - 7, xk + 1, 11, 19, zb + W - 2, zb + W, lambda k: lambda u, v, p: gloss(u, v, p))
    faces += box(xk - 1, xk + 1, 16.5, 21, zb + 2, zb + W - 2, lambda k: lambda u, v, p: gloss(u, v, p))  # fallboard
    faces += box(xk - 8, xk - 6, 9, 14, zb + 1, zb + W - 1, lambda k: lambda u, v, p: gloss(u, v, p))   # key bed front rail
    # music stand: a tilted panel above the keys with sheet music on it
    faces.append(Face((xk + 2, 30, zb + 9), (0, 0, W - 18), (-2, -7, 0),
                      lambda u, v, p: (C["cream"] if (2 < u < 9.5 or 10.5 < u < 18) and 1 < v < 6.5 and not (int(v) % 2 == 0 and int(u * 2) % 3 == 0) else black),
                      1.0, (-1, 0.3, 0), next_ident()))
    # legs and pedals
    for (la, lb) in ((2, 2), (2, W - 5), (L - 10, 4)):
        faces += box(xk + la, xk + la + 3, 0, y0, zb + lb, zb + lb + 3, lambda k: lambda u, v, p: hi if v < 1 else black)
    faces += box(xk - 2, xk + 1, 0, 12, zb + W / 2 - 3, zb + W / 2 + 3, same(solid(black)))
    faces += box(xk - 5, xk + 1, 0, 1.5, zb + W / 2 - 4, zb + W / 2 + 4, lambda k: lambda u, v, p: C["brass"] if int(p[2]) % 3 == 0 else black)
    if open_lid:
        # The lid is hinged on the straight (back) side and stands open at ~62 degrees,
        # so we look at its glossy underside, the way an audience does.
        ang = math.radians(62)
        V = (0, W * math.sin(ang), W * math.cos(ang))
        def lid(u, v, p):
            s = (u * 0.7 - v * 1.3) % 30
            if not (mask(u - 1.5, v) and mask(u + 1.5, v) and mask(u, v - 1.5) and mask(u, v + 1.5)):
                return hi  # edge highlight
            if s < 1.5:
                return hi2
            if s < 4:
                return hi
            return black
        faces.append(Face((xk, y1 + 0.5, zb), (L, 0, 0), V, lid, 1.0, (0, -math.cos(ang), math.sin(ang)), next_ident(), mask=lambda u, v: mask(u, v)))
        # prop stick from the case rim up to the lid
        faces += box(xk + 33, xk + 34, y1, y1 + 19, zb + 20, zb + 21, same(solid(C["black_hi"])))
    return faces, (xk - 8, xk + L, zb, zb + W)


def piano_bench(x0, z0, w=20, d=8):
    faces = box(x0, x0 + w, 9, 12, z0, z0 + d, lambda k: lambda u, v, p: C["black_hi"] if k == "top" and (u + v) % 12 < 1.5 else C["black"])
    for (lx, lz) in ((x0 + 1, z0 + 1), (x0 + w - 3, z0 + 1), (x0 + 1, z0 + d - 3), (x0 + w - 3, z0 + d - 3)):
        faces += box(lx, lx + 2, 0, 9, lz, lz + 2, same(solid(C["black"])))
    return faces, (x0, x0 + w, z0, z0 + d)
