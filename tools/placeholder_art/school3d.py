"""The school on the walk, drawn in real 3D perspective from many viewpoints.

Run from the repo root:  python tools/placeholder_art/school3d.py
(street.py runs it too.) Writes assets/street/school_3d.png, a grid of frames, and
assets/street/school_3d.json, which tells scripts/rooms/street.gd how to use them.

How it works: the school is a set of flat faces in metres (x right, y up, z away from the
street). Each frame is rendered with a pinhole camera standing a little further along the
street, so the side of the building, the porch, the steps and the flagpole shift the way they
would as you walk up to it. street.gd picks the frame from where the school is on screen.

The camera matches the street scene: the iron fence (behind Claire) is 10 m away, the school's
front wall 20 m away, so it moves at half the speed of the fence (parallax 0.5).

To redraw it by hand you can replace the frames in school_3d.png (keep the grid) or replace
the whole thing with one flat picture (set "frames" to 1 in the JSON).
"""
import json
import math
import os
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "street")

F = 200.0          # focal length in pixels
EYE = 1.5          # camera height in metres
DC = 10.0          # distance to the fence line (parallax 1.0)
DS = 20.0          # distance to the school's front wall
HORIZON = 62       # screen y of the horizon
SX_MIN, SX_MAX, SX_STEP = -80, 280, 4   # where the school's front centre is on screen, relative to the middle
COLS = 10
OUTLINE = np.array([46, 31, 26], float)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def hashf(a, b):
    a = np.asarray(a, np.int64)
    b = np.asarray(b, np.int64)
    n = (a * 374761393 + b * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n & 0xFFFF) / 65535.0


# --------------------------------------------------------------------------- palette (all greys)
CONC = hexc("a9aaa8")      # concrete walls
CONC_D = hexc("979896")
CONC_L = hexc("bcbdba")
BAND = hexc("8a8b8a")      # floor bands
BASE = hexc("6f716f")      # foundation
FRAME = hexc("4a4d52")     # window frames
GLASS = hexc("66808d")
GLASS_L = hexc("9fb7c2")
GLASS_D = hexc("4f6672")
DOOR = hexc("3e4247")
COPING = hexc("c6c7c3")
STEP = hexc("b4b3ad")
STEP_D = hexc("8f8e89")


def rgba(rgb, alpha=None):
    out = np.zeros(rgb.shape[:-1] + (4,))
    out[..., :3] = rgb
    out[..., 3] = 1.0 if alpha is None else alpha
    return out


def pick(cond, a, b):
    return np.where(cond[..., None], a, b)


def window_grid(x, y, xs, y0, y1, w):
    """Windows of width w at left edges xs, from height y0 to y1 (metres). Returns colour or None mask."""
    col = np.zeros(x.shape + (3,))
    hit = np.zeros(x.shape, bool)
    for x0 in xs:
        inside = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y1)
        if not inside.any():
            continue
        lx, ly = x - x0, y - y0
        edge = (lx < 0.13) | (lx > w - 0.13) | (ly < 0.13) | (ly > (y1 - y0) - 0.13)
        mull = (np.abs(lx - w / 2) < 0.06) | (np.abs(ly - (y1 - y0) * 0.68) < 0.06)
        streak = ((lx + (y1 - ly - y0) * 0.6) % 1.6) < 0.35
        g = pick(ly > (y1 - y0) * 0.72, GLASS_L, pick(streak, GLASS_L * 0.6 + GLASS * 0.4, pick(ly < 0.35, GLASS_D, GLASS)))
        c = pick(edge | mull, FRAME, g)
        col = np.where(inside[..., None], c, col)
        hit |= inside
        sill = (x >= x0 - 0.1) & (x < x0 + w + 0.1) & (y >= y0 - 0.14) & (y < y0)
        col = np.where(sill[..., None], COPING, col)
        hit |= sill
    return col, hit


def concrete(x, y, height):
    n = hashf(np.floor(x * 6), np.floor(y * 6))
    c = pick(n > 0.85, CONC_D, pick(n < 0.08, CONC_L, CONC))
    joint = (np.abs(((x + 0.02) % 3.2)) < 0.07)
    c = pick(joint, CONC_D, c)
    c = pick((y > 2.55) & (y < 2.85), BAND, c)                  # band between the floors
    c = pick(y < 0.45, BASE, c)                                 # foundation
    c = pick(y > height - 0.35, COPING, c)                      # parapet coping
    c = pick((y > height - 0.45) & (y <= height - 0.35), BAND * 0.85, c)
    return c


def tex_front(x, y):
    """Front wall of the main block, x 0..16 from the left, y 0..5.6 from the ground."""
    c = concrete(x, y, 5.6)
    xs = [0.5 + i * 2.25 for i in range(7)]
    lower = [x0 for x0 in xs if abs(x0 + 0.75 - 8.0) > 2.0]
    wc, wh = window_grid(x, y, lower, 0.95, 2.3, 1.5)
    c = pick(wh, wc, c)
    wc, wh = window_grid(x, y, xs, 3.35, 4.75, 1.5)
    c = pick(wh, wc, c)
    # double doors behind the porch
    d = (x > 6.7) & (x < 9.3) & (y > 0.45) & (y < 2.6)
    lx, ly = x - 6.7, y - 0.45
    glass = ((lx % 1.3) > 0.3) & ((lx % 1.3) < 1.0) & (ly > 1.1) & (ly < 1.9)
    dc = pick(glass, GLASS, pick((np.abs(lx - 1.3) < 0.06) | (lx < 0.1) | (lx > 2.5) | (ly > 2.05), FRAME, DOOR))
    dc = pick((np.abs(lx - 1.1) < 0.08) & (np.abs(ly - 1.0) < 0.08) | (np.abs(lx - 1.5) < 0.08) & (np.abs(ly - 1.0) < 0.08), hexc("c9c4b0"), dc)
    c = pick(d, dc, c)
    # an empty panel above the door where a sign used to be (no lettering)
    panel = (x > 6.2) & (x < 9.8) & (y > 2.95) & (y < 3.2)
    c = pick(panel, CONC_L, c)
    return rgba(c)


def tex_side(x, y, height, n_windows, start):
    c = concrete(x, y, height)
    xs = [start + i * 2.1 for i in range(n_windows)]
    wc, wh = window_grid(x, y, xs, 0.95, 2.3, 1.5)
    c = pick(wh, wc, c)
    if height > 4:
        wc, wh = window_grid(x, y, xs, 3.35, 4.75, 1.5)
        c = pick(wh, wc, c)
    return rgba(c)


def tex_wing(x, y):
    c = concrete(x, y, 3.2)
    xs = [0.5 + i * 1.7 for i in range(4)]
    wc, wh = window_grid(x, y, xs, 0.95, 2.4, 1.2)
    return rgba(pick(wh, wc, c))


def tex_plain(color, noise=True):
    def f(x, y):
        c = np.broadcast_to(color, x.shape + (3,)).copy()
        if noise:
            n = hashf(np.floor(x * 6), np.floor(y * 6))
            c = pick(n > 0.85, color * 0.92, c)
        return rgba(c)
    return f


def tex_step_top(x, y):
    return rgba(pick(hashf(np.floor(x * 5), np.floor(y * 5)) > 0.9, STEP_D, STEP))


def tex_flag(x, y):
    # 1.4 x 0.9 m: red and white stripes, a blue corner
    stripe = (np.floor(y / (0.9 / 7)) % 2) == 0
    c = pick(stripe, hexc("b23a34"), hexc("efece4"))
    canton = (x < 0.6) & (y > 0.45)
    c = pick(canton, hexc("2f3f6e"), c)
    return rgba(c)


def tex_shrub(x, y):
    """Clipped hedges in front of the school (soft top edge)."""
    top = 0.75 + 0.12 * np.sin(x * 5.0) + 0.06 * np.sin(x * 13.0 + 1)
    inside = y < top
    n = hashf(np.floor(x * 7), np.floor(y * 7))
    c = pick(n > 0.6, hexc("4f7a3c"), pick(n > 0.25, hexc("44693a"), hexc("3a5a33")))
    c = pick(y > top - 0.12, hexc("6a9a4c"), c)
    return rgba(c, inside.astype(float))


# --------------------------------------------------------------------------- geometry
class Face:
    def __init__(self, origin, U, V, tex, shade=1.0, two_sided=False, normal=None):
        self.o = np.array(origin, float)
        self.U = np.array(U, float)
        self.V = np.array(V, float)
        self.n = np.array(normal, float) if normal is not None else np.cross(self.U, self.V)
        self.tex = tex
        self.shade = shade
        self.two = two_sided
        self.lu = np.linalg.norm(self.U)
        self.lv = np.linalg.norm(self.V)

    def corners(self):
        return [self.o, self.o + self.U, self.o + self.U + self.V, self.o + self.V]


def quad_xy(x0, x1, y0, y1, z, tex, shade=1.0, facing=-1, two=False):
    """A wall facing the street (normal -z). Texture coords: x from x0, y up from y0."""
    # origin at bottom-left, U along +x, V up: cross(U, V) = +z, so flip for -z facing
    if facing < 0:
        return Face((x1, y0, z), (-(x1 - x0), 0, 0), (0, y1 - y0, 0), _mirror_u(tex, x1 - x0), shade, two, (0, 0, -1))
    return Face((x0, y0, z), (x1 - x0, 0, 0), (0, y1 - y0, 0), tex, shade, two, (0, 0, 1))


def quad_zy(x, z0, z1, y0, y1, tex, shade=1.0, facing=-1):
    """A side wall at constant x. facing -1 means it faces -x (seen from the left)."""
    if facing < 0:
        # u runs from the back (z1) to the front (z0) so windows read left to right
        return Face((x, y0, z1), (0, 0, -(z1 - z0)), (0, y1 - y0, 0), tex, shade, normal=(-1, 0, 0))
    return Face((x, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), tex, shade, normal=(1, 0, 0))


def quad_xz(x0, x1, z0, z1, y, tex, shade=1.0, facing=1):
    """A horizontal face (top facing +y, or underside facing -y)."""
    if facing > 0:
        return Face((x0, y, z0), (0, 0, z1 - z0), (x1 - x0, 0, 0), _swap_uv(tex), shade)
    return Face((x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), tex, shade)


def _mirror_u(tex, width):
    return lambda u, v: tex(width - u, v)


def _swap_uv(tex):
    return lambda u, v: tex(v, u)


def box_faces(x0, x1, y0, y1, z0, z1, tex, shades=(1.0, 0.8, 0.9, 1.05, 0.62)):
    front, left, right, top, bottom = shades
    return [
        quad_xy(x0, x1, y0, y1, z0, tex, front),
        quad_zy(x0, z0, z1, y0, y1, tex, left, -1),
        quad_zy(x1, z0, z1, y0, y1, tex, right, 1),
        quad_xz(x0, x1, z0, z1, y1, tex, top, 1),
        quad_xz(x0, x1, z0, z1, y0, tex, bottom, -1),
    ]


def school_faces():
    faces = []
    # main block: 16 m wide, two storeys, 10 m deep
    faces.append(quad_xy(-8, 8, 0, 5.6, DS, lambda u, v: tex_front(u, v), 1.0))
    faces.append(quad_zy(-8, DS, DS + 10, 0, 5.6, lambda u, v: tex_side(u, v, 5.6, 4, 1.0), 0.78, -1))
    faces.append(quad_zy(8, DS, DS + 10, 0, 5.6, lambda u, v: tex_side(u, v, 5.6, 4, 1.0), 0.88, 1))
    faces.append(quad_xz(-8, 8, DS, DS + 10, 5.6, tex_plain(hexc("8c8d8b")), 1.0, 1))
    # a lower wing on the left, set back
    wz = DS + 2.5
    faces.append(quad_xy(-15, -8, 0, 3.2, wz, tex_wing, 0.97))
    faces.append(quad_zy(-15, wz, DS + 10, 0, 3.2, lambda u, v: tex_side(u, v, 3.2, 3, 0.8), 0.76, -1))
    faces.append(quad_xz(-15, -8, wz, DS + 10, 3.2, tex_plain(hexc("8c8d8b")), 1.0, 1))
    # boiler chimney on the roof
    faces += box_faces(4.2, 5.2, 5.6, 8.6, DS + 6, DS + 7, tex_plain(hexc("9a9b98")))
    # the porch: a flat concrete canopy on two columns
    faces += box_faces(-2.7, 2.7, 2.85, 3.25, DS - 2.6, DS, tex_plain(hexc("b8b9b5")), shades=(1.0, 0.8, 0.9, 1.05, 0.55))
    for cx in (-2.35, 2.05):
        faces += box_faces(cx, cx + 0.3, 0.5, 2.85, DS - 2.4, DS - 2.1, tex_plain(hexc("c3c3bf"), False))
    # steps
    for i, (dz, h) in enumerate([(2.9, 0.17), (2.5, 0.34), (2.1, 0.5)]):
        faces += box_faces(-3.0 + i * 0.2, 3.0 - i * 0.2, h - 0.17, h, DS - dz, DS, tex_step_top, shades=(0.85, 0.75, 0.8, 1.0, 0.5))
    # hedges along the front
    for (x0, x1) in ((-7.6, -3.3), (3.3, 7.6)):
        faces.append(quad_xy(x0, x1, 0, 0.95, DS - 0.6, tex_shrub, 1.0))
    faces.append(quad_xy(-14.6, -8.4, 0, 0.95, wz - 0.6, tex_shrub, 0.95))
    # flagpole and flag
    fx, fz = 5.6, DS - 4.0
    faces += box_faces(fx, fx + 0.12, 0, 6.4, fz, fz + 0.12, tex_plain(hexc("d0d3d4"), False))
    faces += box_faces(fx - 0.25, fx + 0.37, 0, 0.3, fz - 0.25, fz + 0.37, tex_plain(hexc("8f8e89")))
    faces.append(Face((fx + 0.12, 5.4, fz + 0.06), (1.4, 0, 0), (0, 0.9, 0), tex_flag, 1.0, two_sided=True))
    return faces


# --------------------------------------------------------------------------- renderer
def project(p, camx):
    x, y, z = p
    return F * (x - camx) / z, -F * (y - EYE) / z


def render(faces, camx, w, h, ax, ay, ds=DS):
    """Render with the front-centre-bottom point (0, 0, ds) at canvas (ax, ay)."""
    axr, ayr = -F * camx / ds, F * EYE / ds
    img = np.zeros((h, w, 4))
    depth = np.full((h, w), np.inf)
    cam = np.array([camx, EYE, 0.0])
    for face in faces:
        to_cam = cam - face.o
        facing = np.dot(face.n, to_cam)
        if not face.two and facing <= 0:
            continue
        pts = [project(c, camx) for c in face.corners()]
        xs = [p[0] - axr + ax for p in pts]
        ys = [p[1] - ayr + ay for p in pts]
        x0, x1 = max(0, int(math.floor(min(xs)))), min(w, int(math.ceil(max(xs))) + 1)
        y0, y1 = max(0, int(math.floor(min(ys)))), min(h, int(math.ceil(max(ys))) + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        py, px = np.mgrid[y0:y1, x0:x1].astype(float)
        sx = (px + 0.5 - ax + axr) / F
        sy = (py + 0.5 - ay + ayr) / F
        d = np.stack([sx, -sy, np.ones_like(sx)], -1)
        denom = d @ face.n
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.dot(face.n, face.o - cam) / denom
        hit = cam + d * t[..., None]
        rel = hit - face.o
        u = rel @ face.U / (face.lu ** 2)
        v = rel @ face.V / (face.lv ** 2)
        ok = (t > 0) & (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1) & np.isfinite(t)
        if not ok.any():
            continue
        col = face.tex(u * face.lu, v * face.lv)
        ok &= col[..., 3] > 0.5
        zt = t
        sub_depth = depth[y0:y1, x0:x1]
        ok &= zt < sub_depth
        rgb = np.clip(col[..., :3] * face.shade, 0, 255)
        sub = img[y0:y1, x0:x1]
        sub[ok, :3] = rgb[ok]
        sub[ok, 3] = 255
        sub_depth[ok] = zt[ok]
    # dark outline around the silhouette
    al = img[:, :, 3] > 0
    pad = np.pad(al, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = al & ~inner
    img[edge, :3] = OUTLINE
    # contact shadow on the grass where the building meets the ground
    return img.astype(np.uint8)


def write_sheet(name, faces, ds, sx_min, sx_max, sx_step, path_from, path_to, path_half_width, cols=COLS):
    """Renders the faces from every viewpoint and saves <name>.png (a grid of frames) and
    <name>.json. ds: distance to the front wall (its bottom middle, x = 0, is the anchor);
    sx: where that anchor is on screen, relative to the middle."""
    sxs = list(range(sx_min, sx_max + 1, sx_step))
    # find a canvas big enough for every frame
    lo_x, hi_x, lo_y, hi_y = 1e9, -1e9, 1e9, -1e9
    for sx in sxs:
        camx = -sx * ds / F
        axr, ayr = -F * camx / ds, F * EYE / ds
        for face in faces:
            for c in face.corners():
                px, py = project(c, camx)
                lo_x, hi_x = min(lo_x, px - axr), max(hi_x, px - axr)
                lo_y, hi_y = min(lo_y, py - ayr), max(hi_y, py - ayr)
    ax, ay = int(math.ceil(-lo_x)) + 2, int(math.ceil(-lo_y)) + 2
    w, h = ax + int(math.ceil(hi_x)) + 3, ay + int(math.ceil(hi_y)) + 3
    rows = int(math.ceil(len(sxs) / cols))
    sheet = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, sx in enumerate(sxs):
        img = render(faces, -sx * ds / F, w, h, ax, ay, ds)
        r, c = divmod(i, cols)
        sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = img
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(sheet).save(os.path.join(OUT, name + ".png"))
    meta = {
        "frames": len(sxs), "cols": cols, "rows": rows, "frame_w": w, "frame_h": h,
        "anchor": [ax, ay], "sx_min": sx_min, "sx_step": sx_step,
        "focal": F, "eye": EYE, "fence_distance": DC, "distance": ds, "horizon": HORIZON,
        "path_from": path_from, "path_to": path_to, "path_half_width": path_half_width,
    }
    json.dump(meta, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    print(name + ":", len(sxs), "frames of", w, "x", h)


def main():
    write_sheet("school_3d", school_faces(), DS, SX_MIN, SX_MAX, SX_STEP, DC, DS - 2.9, 1.1)


if __name__ == "__main__":
    main()
