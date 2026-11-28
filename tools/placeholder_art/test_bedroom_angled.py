"""Test: the placeholder bedroom turned ~20 degrees, rendered as pixel art.

Run from the repo root:  python tools/placeholder_art/test_bedroom_angled.py

Builds the room out of flat faces in 3D, turns it (yaw), tilts the camera down (pitch),
and renders each face pixel by pixel with an orthographic camera at 240 x 135. The
sunlight patch is traced through the window, and furniture casts shadows on the floor.

Writes:
  assets/rooms/test_bedroom_angled/*.png      background, furniture sprites, sunlight
  scenes/rooms/test_room_angled.tscn          the room scene (props, collision, light)
"""
import math
import os
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
ART = os.path.join(ROOT, "assets", "rooms", "test_bedroom_angled")
SCENE = os.path.join(ROOT, "scenes", "rooms", "test_room_angled.tscn")
SW, SH = 240, 135

YAW = math.radians(20)     # how far the room is turned
PITCH = math.radians(40)   # how far the camera looks down (sets floor squash and wall height)

# Room in world units (about 1 unit = 1 screen pixel). x right, y up, z toward the viewer.
RW, RD, RH = 160, 92, 46   # floor width, floor depth, wall height
T = 5                      # wall thickness
LEDGE = 4                  # right and front walls are cut down to a low ledge (cutaway view)
DOOR = (8, 30)             # doorway gap in the front ledge (x range)

SUN = np.array([-0.30, -0.62, 0.72])
SUN /= np.linalg.norm(SUN)
WINDOW = (66, 100, 13, 37)  # x0, x1, y0, y1 on the back wall


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


C = {k: hexc(v) for k, v in {
    "void": "0d0a12", "top": "2b2235", "top_hi": "3e3350",
    "wall": "c2b08c", "stripe": "b5a382", "flower": "c98a95", "leaf": "8f9f78",
    "base": "6b4a3a", "base_hi": "8a6248", "base_lo": "4a3229",
    "carpet": "7a5266", "carpet_lo": "664457", "carpet_hi": "8b6176",
    "wood": "6b4a3a", "wood_lo": "553a2e", "wood_lo2": "40291f", "wood_hi": "845c45", "wood_hi2": "9c7254",
    "brass": "d8b45c", "cream": "ece2cc", "cream_lo": "cfc2a6",
    "glass_top": "8fbcd4", "glass_bot": "d7ecee",
    "curtain": "c47f8c", "curtain_lo": "a1616e", "curtain_hi": "d99ba6",
    "gold": "9a7740", "gold_hi": "c39d58", "water": "4f7d87", "water2": "6a9a9a", "pad": "86a96c", "lily": "e6a6b4",
    "quilt": "8ea6c6", "quilt2": "a9bcd8", "quilt3": "7890b2", "quilt_pink": "d6a0aa", "quilt_lo": "62799c",
    "pillow": "f3ebda", "pillow_lo": "d9cdb4", "lamp": "f4e2b0",
    "rug1": "8a5a3a", "rug2": "c9a24e", "rug3": "6f8a5a", "rug4": "b58a3c",
}.items()}

B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def h2(a, b):
    """Stable per-cell noise in 0..1."""
    n = (int(a) * 374761393 + int(b) * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n & 0xFFFF) / 65535.0


# ------------------------------------------------------------------ camera
def to_cam(p):
    x, y, z = p
    x1 = x * math.cos(YAW) - z * math.sin(YAW)
    z1 = x * math.sin(YAW) + z * math.cos(YAW)
    sx = x1
    sy = z1 * math.sin(PITCH) - y * math.cos(PITCH)
    depth = z1 * math.cos(PITCH) + y * math.sin(PITCH)  # bigger = closer to the camera
    return sx, sy, depth


def facing_camera(normal):
    return to_cam(normal)[2] - to_cam((0, 0, 0))[2] > 1e-6


# ------------------------------------------------------------------ faces
class Face:
    def __init__(self, origin, U, V, tex, shade, layer="bg", ident=0, sun=True, normal=None):
        self.o = np.array(origin, float)
        self.U = np.array(U, float)
        self.V = np.array(V, float)
        self.lu = np.linalg.norm(self.U)
        self.lv = np.linalg.norm(self.V)
        self.tex = tex
        self.shade = shade
        self.layer = layer
        self.ident = ident
        self.sun = sun
        n = np.array(normal, float) if normal is not None else np.cross(self.U, self.V)
        self.normal = n / np.linalg.norm(n)


def box(x0, x1, y0, y1, z0, z1, tex_for, layer, ident_base, shades=None):
    """Faces of an axis-aligned box that can face the camera: top, front (+z), right side (+x)."""
    shades = shades or {"top": 1.0, "front": 0.74, "side": 0.86}
    faces = []
    # top: u along x, v along z
    faces.append(Face((x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), tex_for("top"), shades["top"], layer, ident_base, normal=(0, 1, 0)))
    # front (+z): u along x, v down from top -> origin at top-left
    faces.append(Face((x0, y1, z1), (x1 - x0, 0, 0), (0, -(y1 - y0), 0), tex_for("front"), shades["front"], layer, ident_base + 1, normal=(0, 0, 1)))
    # +x side: u along z (back to front), v down
    faces.append(Face((x1, y1, z0), (0, 0, z1 - z0), (0, -(y1 - y0), 0), tex_for("side"), shades["side"], layer, ident_base + 2, normal=(1, 0, 0)))
    return [f for f in faces if facing_camera(f.normal)]


# ------------------------------------------------------------------ textures: (u, v, world point) -> colour
def wallpaper(u, v, p):
    if v > RH - 5:
        return C["base_hi"] if int(v) == RH - 5 else (C["base_lo"] if v > RH - 1 else C["base"])
    iu, iv = int(u), int(v)
    col = C["stripe"] if iu % 6 == 2 else C["wall"]
    if iv % 8 == 5 and (iu + (4 if (iv // 8) % 2 else 0)) % 8 == 5:
        col = C["flower"]
    if iv % 8 == 6 and (iu + 1 + (4 if (iv // 8) % 2 else 0)) % 8 == 5:
        col = C["leaf"]
    if v < 4:
        col = col * 0.86
    return col


def back_wall_tex(u, v, p):
    x, y = p[0], p[1]
    wx0, wx1, wy0, wy1 = WINDOW
    # curtains beside the window
    for (cx0, cx1) in ((wx0 - 7, wx0 - 1), (wx1 + 1, wx1 + 7)):
        if cx0 <= x < cx1 and wy0 - 2 <= y < wy1 + 3:
            k = int(x - cx0) % 3
            return [C["curtain_hi"], C["curtain"], C["curtain_lo"]][k]
    if wx0 - 9 <= x < wx1 + 9 and wy1 + 2 <= y < wy1 + 3.5:
        return C["wood_lo"]  # curtain rod (y is measured from the floor, so this is above)
    # window frame and glass (v runs down from the top of the wall)
    if wx0 - 2 <= x < wx1 + 2 and wy0 - 2 <= y < wy1 + 2:
        if wx0 <= x < wx1 and wy0 <= y < wy1:
            mid_x, mid_y = (wx0 + wx1) / 2, (wy0 + wy1) / 2
            if abs(x - mid_x) < 1 or abs(y - mid_y) < 1:
                return C["cream"]
            t = (wy1 - y) / (wy1 - wy0)
            return C["glass_top"] if t < 0.45 else C["glass_bot"]
        return C["cream"] if y > wy0 else C["cream_lo"]
    if wx0 - 4 <= x < wx1 + 4 and wy0 - 4 <= y < wy0 - 2:
        return C["cream"]  # sill
    # painting
    if 26 <= x < 52 and 20 <= y < 36:
        if 28 <= x < 50 and 22 <= y < 34:
            t = 0.5 + 0.5 * math.sin(x * 0.7 + y * 0.35)
            col = C["water2"] if t > B4[int(y) % 4, int(x) % 4] else C["water"]
            if h2(x, y * 3) > 0.9:
                col = C["pad"]
            if h2(x * 5, y) > 0.97:
                col = C["lily"]
            return col
        return C["gold_hi"] if y > 34 or x < 27 else C["gold"]
    return wallpaper(u, v, p)


def left_wall_tex(u, v, p):
    return wallpaper(u, v, p)


def carpet_tex(u, v, p):
    x, z = p[0], p[2]
    # braided rug inside the door
    rcx, rcz, rrx, rrz = (DOOR[0] + DOOR[1]) / 2, RD - 9, 11, 6
    d = ((x - rcx) / rrx) ** 2 + ((z - rcz) / rrz) ** 2
    if d <= 1:
        return [C["rug1"], C["rug2"], C["rug3"], C["rug4"]][min(3, int(d * 4))]
    r = h2(x, z)
    if r < 0.05:
        return C["carpet_lo"]
    if r < 0.08:
        return C["carpet_hi"]
    return C["carpet"]


def wall_top_tex(u, v, p):
    return C["top"]


def solid(c):
    return lambda u, v, p: c


def wood_tex(kind):
    def f(u, v, p):
        if kind == "top":
            return C["wood_hi"]
        iu, iv = int(u), int(v)
        col = C["wood"]
        if iu % 9 == 0:
            col = C["wood_lo"]
        return col
    return f


def closet_tex(kind):
    def f(u, v, p):
        if kind == "top":
            return C["wood_hi"] if int(u) % 7 else C["wood_hi2"]
        if kind == "front":  # faces the viewer: two doors with panels
            iu, iv = int(u), int(v)
            if iv < 2:
                return C["wood_hi2"]
            if iv > 41:
                return C["wood_lo2"]
            mid = 12
            if iu == mid or iu in (1, 22) or iv in (3, 40):
                return C["wood_lo"]
            if iv in (6, 19, 22, 36) and 3 < iu % 12 < 10:
                return C["wood_lo"]
            if (iu % 12 in (3, 10)) and (6 < iv < 19 or 22 < iv < 36):
                return C["wood_lo"]
            if iv == 21 and iu in (mid - 2, mid + 2):
                return C["brass"]
            return C["wood_hi"] if iu > 18 else C["wood"]
        iu, iv = int(u), int(v)  # side facing the room's back: plain
        return C["wood_lo2"] if iv > 41 else C["wood_lo"]
    return f


def cabinet_tex(kind):
    def f(u, v, p):
        if kind == "top":
            return C["wood_hi"]
        iu, iv = int(u), int(v)
        if kind == "front":  # facing the viewer: a drawer and a door
            if iv in (0, 5, 13) or iu in (0, 19):
                return C["wood_lo"]
            if iv == 2 and iu == 10:
                return C["brass"]
            if iv == 8 and iu == 13:
                return C["brass"]
            return C["wood"]
        return C["wood_lo"]
    return f


def bed_tex(kind):
    def f(u, v, p):
        x, z = p[0], p[2]
        if kind == "top":
            if z < 14:
                return C["pillow"] if 3 < u < 27 and 2 < z < 12 else C["pillow_lo"]
            if z < 17:
                return C["cream"]
            gx, gz = int((x - (RW - 30)) // 8), int((z - 17) // 8)
            if int(x - (RW - 30)) % 8 == 0 or int(z - 17) % 8 == 0:
                return C["quilt_lo"]
            return [C["quilt"], C["quilt2"], C["quilt3"], C["quilt2"], C["quilt_pink"], C["quilt"]][(gx + gz * 4) % 6]
        iv = int(v)
        if kind == "front":
            if iv < 3:
                return C["quilt_lo"]
            return C["wood_hi2"] if iv == 3 else (C["wood_lo"] if iv > 9 else C["wood"])
        return C["quilt_lo"] if iv < 4 else C["wood"]
    return f


def headboard_tex(kind):
    def f(u, v, p):
        if kind == "top":
            return C["wood_hi2"]
        return C["wood_lo"] if int(u) % 4 == 0 and kind == "front" else C["wood"]
    return f


def lamp_tex(kind):
    def f(u, v, p):
        return C["lamp"] if kind != "front" else C["lamp"] * 0.9
    return f


# ------------------------------------------------------------------ scene
def build():
    faces = []
    # floor
    faces.append(Face((0, 0, 0), (RW, 0, 0), (0, 0, RD), carpet_tex, 1.0, "bg", 1))
    # back wall (inner face): u along x, v down from the top
    faces.append(Face((0, RH, 0), (RW, 0, 0), (0, -RH, 0), back_wall_tex, 0.97, "bg", 2))
    # left wall (inner face, normal +x): u along z, v down
    faces.append(Face((0, RH, RD), (0, 0, -RD), (0, -RH, 0), left_wall_tex, 0.84, "bg", 3))
    # wall tops
    faces.append(Face((-T, RH, -T), (RW + 2 * T, 0, 0), (0, 0, T), wall_top_tex, 1.0, "bg", 4))
    faces.append(Face((-T, RH, 0), (T, 0, 0), (0, 0, RD + T), wall_top_tex, 1.0, "bg", 5))
    # left wall's outer front edge (the cut end facing the viewer)
    faces.append(Face((-T, RH, RD + T), (T, 0, 0), (0, -RH, 0), solid(C["top"] * 0.8), 1.0, "bg", 6))
    # right and front ledges (cut down so we can see in)
    for (x0, x1, z0, z1, ident) in [(RW, RW + T, -T, RD + T, 7), (-T, DOOR[0], RD, RD + T, 10), (DOOR[1], RW + T, RD, RD + T, 13)]:
        faces += box(x0, x1, 0, LEDGE, z0, z1, lambda k: solid(C["top"] if k == "top" else C["top"] * 0.8), "bg", ident, {"top": 1, "front": 1, "side": 1})

    props = {
        "closet": box(0, 24, 0, 44, 2, 13, closet_tex, "closet", 100),
        "cabinet": box(0, 20, 0, 14, 34, 44, cabinet_tex, "cabinet", 110)
                   + box(3, 7, 14, 20, 36, 40, lamp_tex, "cabinet", 115, {"top": 1, "front": 0.9, "side": 0.95}),
        "bed": box(RW - 30, RW, 0, 12, 3, 58, bed_tex, "bed", 120)
               + box(RW - 30, RW, 0, 22, 0, 3, headboard_tex, "bed", 125),
    }
    boxes_for_shadow = [(0, 24, 0, 44, 2, 13), (0, 20, 0, 14, 34, 44), (RW - 30, RW, 0, 12, 3, 58), (RW - 30, RW, 0, 22, 0, 3)]
    return faces, props, boxes_for_shadow


# ------------------------------------------------------------------ lighting
def ray_hits_box(p, d, b):
    x0, x1, y0, y1, z0, z1 = b
    tmin, tmax = 1e-3, 1e9
    for i, (lo, hi) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
        if abs(d[i]) < 1e-9:
            if p[i] < lo or p[i] > hi:
                return False
            continue
        t1, t2 = (lo - p[i]) / d[i], (hi - p[i]) / d[i]
        tmin, tmax = max(tmin, min(t1, t2)), min(tmax, max(t1, t2))
        if tmin > tmax:
            return False
    return True


def sunlit(p, boxes):
    """Is this point lit by sun coming through the window?"""
    if SUN[2] <= 0:
        return False
    t = p[2] / SUN[2]               # walk back toward the window along the sun ray
    wx = p[0] - t * SUN[0]
    wy = p[1] - t * SUN[1]
    x0, x1, y0, y1 = WINDOW
    if not (x0 <= wx < x1 and y0 <= wy < y1):
        return False
    if abs(wx - (x0 + x1) / 2) < 1 or abs(wy - (y0 + y1) / 2) < 1:
        return False                # the window's cross bars
    back = -SUN
    return not any(ray_hits_box(p, back, b) for b in boxes)


def floor_shade(p, boxes):
    """Ambient occlusion on the floor: darker near walls and furniture. Posterised."""
    x, z = p[0], p[2]
    dist = min(x, z, RW - x)
    for (x0, x1, y0, y1, z0, z1) in boxes:
        dx = max(x0 - x, 0, x - x1)
        dz = max(z0 - z, 0, z - z1)
        dist = min(dist, math.hypot(dx, dz) + (0 if y1 > 10 else 1))
    if dist < 2:
        return 0.72
    if dist < 5:
        return 0.86
    return 1.0


# ------------------------------------------------------------------ rendering
def project_points(points):
    return [to_cam(p) for p in points]


def screen_bounds(faces):
    xs, ys = [], []
    for f in faces:
        for c in (f.o, f.o + f.U, f.o + f.V, f.o + f.U + f.V):
            sx, sy, _ = to_cam(c)
            xs.append(sx)
            ys.append(sy)
    return min(xs), max(xs), min(ys), max(ys)


def render(faces, offset, boxes, with_sun=True):
    col = np.zeros((SH, SW, 4), float)
    depth = np.full((SH, SW), -1e9)
    ident = np.zeros((SH, SW), int)
    sun_layer = np.zeros((SH, SW), bool)
    ox, oy = offset
    for f in faces:
        o = np.array(to_cam(f.o)[:2]) + (ox, oy)
        su = np.array(to_cam(f.o + f.U)[:2]) + (ox, oy) - o
        sv = np.array(to_cam(f.o + f.V)[:2]) + (ox, oy) - o
        M = np.array([[su[0], sv[0]], [su[1], sv[1]]])
        if abs(np.linalg.det(M)) < 1e-6:
            continue
        Minv = np.linalg.inv(M)
        corners = [o, o + su, o + sv, o + su + sv]
        x0 = max(int(math.floor(min(c[0] for c in corners))), 0)
        x1 = min(int(math.ceil(max(c[0] for c in corners))), SW - 1)
        y0 = max(int(math.floor(min(c[1] for c in corners))), 0)
        y1 = min(int(math.ceil(max(c[1] for c in corners))), SH - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                a, b = Minv @ (np.array([x + 0.5, y + 0.5]) - o)
                if not (0 <= a < 1 and 0 <= b < 1):
                    continue
                p = f.o + a * f.U + b * f.V
                d = to_cam(p)[2]
                if d <= depth[y, x]:
                    continue
                c = f.tex(a * f.lu, b * f.lv, p) * f.shade
                lit = False
                if f.ident == 1:  # floor
                    c = c * floor_shade(p, boxes)
                    if with_sun:
                        lit = sunlit(p, boxes)
                        if not lit:
                            # furniture blocks light from the back of the room a little
                            pass
                depth[y, x] = d
                ident[y, x] = f.ident
                col[y, x, :3] = c
                col[y, x, 3] = 255
                sun_layer[y, x] = lit
    return col, ident, sun_layer


def edges(col, ident, strength=0.82):
    """Darken pixels where one face meets another, for crisp pixel-art edges."""
    out = col.copy()
    for y in range(1, SH):
        for x in range(1, SW):
            if col[y, x, 3] == 0:
                continue
            if ident[y, x] != ident[y - 1, x] or ident[y, x] != ident[y, x - 1]:
                out[y, x, :3] *= strength
    return out


def outline_sprite(col):
    a = col[:, :, 3] > 0
    out = col.copy()
    for y in range(SH):
        for x in range(SW):
            if not a[y, x]:
                continue
            if y == 0 or x == 0 or y == SH - 1 or x == SW - 1 or not (a[y - 1, x] and a[y + 1, x] and a[y, x - 1] and a[y, x + 1]):
                out[y, x, :3] = hexc("2e1f1a")
    return out


def crop_sprite(col):
    ys, xs = np.nonzero(col[:, :, 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return col[y0:y1, x0:x1], (x0, y0)


def save(arr, name):
    os.makedirs(ART, exist_ok=True)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(ART, name))


def main():
    faces, props, boxes = build()
    everything = faces + [f for fs in props.values() for f in fs]
    mnx, mxx, mny, mxy = screen_bounds(everything)
    offset = (round((SW - (mxx - mnx)) / 2 - mnx), round((SH - (mxy - mny)) / 2 - mny))

    def scr(p):
        sx, sy, _ = to_cam(p)
        return (sx + offset[0], sy + offset[1])

    # background: room shell, with furniture shadows baked onto the floor
    bg, ident, sun = render(faces, offset, boxes)
    bg = edges(bg, ident, 0.88)
    void = np.zeros_like(bg)
    void[:, :, :3] = C["void"]
    void[:, :, 3] = 255
    mask = bg[:, :, 3] > 0
    void[mask] = bg[mask]
    save(void, "background.png")

    # sunlight layer (additive): the patch on the floor
    light = np.zeros((SH, SW, 4), float)
    warm = np.array([255, 236, 178])
    for y in range(SH):
        for x in range(SW):
            if sun[y, x]:
                light[y, x, :3] = warm
                light[y, x, 3] = 255 * 0.27
    # soften the patch edge with a dithered half-strength rim
    rim = np.zeros_like(sun)
    for y in range(1, SH - 1):
        for x in range(1, SW - 1):
            if not sun[y, x] and (sun[y - 1, x] or sun[y + 1, x] or sun[y, x - 1] or sun[y, x + 1]) and B4[y % 4, x % 4] < 0.5:
                rim[y, x] = True
    light[rim, :3] = warm
    light[rim, 3] = 255 * 0.12
    save(light, "sunlight.png")

    # furniture sprites, each with its anchor at the front-most corner of its footprint
    footprints = {
        "closet": (0, 24, 2, 13),
        "cabinet": (0, 20, 34, 44),
        "bed": (RW - 30, RW, 0, 58),
    }
    nodes = []
    for name, fs in props.items():
        col, ident_p, _ = render(fs, offset, boxes, with_sun=False)
        col = edges(col, ident_p, 0.86)
        col = outline_sprite(col)
        sprite, (sx0, sy0) = crop_sprite(col)
        save(sprite, f"{name}.png")
        x0, x1, z0, z1 = footprints[name]
        corners = [scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
        anchor = max(corners, key=lambda c: c[1])
        anchor = (round(anchor[0]), round(anchor[1]))
        poly = [(c[0] - anchor[0], c[1] - anchor[1]) for c in corners]
        nodes.append((name, anchor, (sx0 - anchor[0], sy0 - anchor[1]), poly))

    # collision: everything outside the floor, built from four strips around its edges
    def strip(a, b, outward):
        pa, pb = scr(a), scr(b)
        pc, pd = scr(tuple(np.add(b, outward))), scr(tuple(np.add(a, outward)))
        return [pa, pb, pc, pd]
    walls = [
        strip((-2, 0, 1), (RW + 2, 0, 1), (0, 0, -40)),            # back
        strip((1, 0, -2), (1, 0, RD + 40), (-40, 0, 0)),           # left
        strip((RW - 1, 0, -2), (RW - 1, 0, RD + 40), (40, 0, 0)),  # right
        strip((-40, 0, RD - 1), (DOOR[0], 0, RD - 1), (0, 0, 40)), # front, left of the door
        strip((DOOR[1], 0, RD - 1), (RW + 40, 0, RD - 1), (0, 0, 40)),  # front, right of the door
        strip((-40, 0, RD + 6), (RW + 40, 0, RD + 6), (0, 0, 40)), # just past the doorway
    ]
    sun_area = (scr((60, 0, 30)), scr((110, 0, 75)))
    write_scene(nodes, walls, offset, scr)
    print("rendered; offset", offset)


def write_scene(nodes, walls, offset, scr):
    def vec_list(points):
        return "PackedVector2Array(" + ", ".join(f"{p[0]:.1f}, {p[1]:.1f}" for p in points) + ")"

    start = scr((RW / 2, 0, RD * 0.7))
    lines = [
        "[gd_scene format=3]",
        "",
        '[ext_resource type="Script" path="res://scripts/test_room.gd" id="1_room"]',
        '[ext_resource type="Texture2D" path="res://assets/rooms/test_bedroom_angled/background.png" id="2_bg"]',
        '[ext_resource type="Texture2D" path="res://assets/rooms/test_bedroom_angled/sunlight.png" id="3_sun"]',
        '[ext_resource type="Script" path="res://scripts/dust_motes.gd" id="4_dust"]',
        '[ext_resource type="PackedScene" path="res://scenes/rooms/bedroom_audio.tscn" id="4_audio"]',
    ]
    for i, (name, *_rest) in enumerate(nodes):
        lines.append(f'[ext_resource type="Texture2D" path="res://assets/rooms/test_bedroom_angled/{name}.png" id="{5 + i}_{name}"]')
    lines += [
        "",
        '[sub_resource type="CanvasItemMaterial" id="CanvasItemMaterial_add"]',
        "blend_mode = 1",
        "",
        "; Generated by tools/placeholder_art/test_bedroom_angled.py",
        '[node name="TestRoomAngled" type="Node2D"]',
        "y_sort_enabled = true",
        'script = ExtResource("1_room")',
        f'metadata/start_position = Vector2({start[0]:.0f}, {start[1]:.0f})',
        "",
        '[node name="Background" type="Sprite2D" parent="."]',
        "z_index = -10",
        'texture = ExtResource("2_bg")',
        "centered = false",
        "",
    ]
    for i, (name, anchor, sprite_offset, poly) in enumerate(nodes):
        title = name.capitalize()
        lines += [
            f'[node name="{title}" type="Sprite2D" parent="."]',
            f"position = Vector2({anchor[0]}, {anchor[1]})",
            f'texture = ExtResource("{5 + i}_{name}")',
            "centered = false",
            f"offset = Vector2({sprite_offset[0]}, {sprite_offset[1]})",
            "",
            f'[node name="Footprint" type="StaticBody2D" parent="{title}"]',
            "",
            f'[node name="Shape" type="CollisionPolygon2D" parent="{title}/Footprint"]',
            f"polygon = {vec_list(poly)}",
            "",
        ]
    lines += ['[node name="Walls" type="StaticBody2D" parent="."]', ""]
    for i, w in enumerate(walls):
        lines += [f'[node name="Wall{i}" type="CollisionPolygon2D" parent="Walls"]', f"polygon = {vec_list(w)}", ""]
    lines += [
        '[node name="Sunlight" type="Sprite2D" parent="."]',
        "z_index = 20",
        'material = SubResource("CanvasItemMaterial_add")',
        'texture = ExtResource("3_sun")',
        "centered = false",
        "",
        '[node name="DustMotes" type="Node2D" parent="."]',
        "z_index = 21",
        'script = ExtResource("4_dust")',
        f"area = Rect2({scr((60, 0, 30))[0]:.0f}, {scr((60, 30, 0))[1]:.0f}, 50, 60)",
        "",
        '[node name="BedroomAudio" parent="." instance=ExtResource("4_audio")]',
        "",
    ]
    with open(SCENE, "w") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
