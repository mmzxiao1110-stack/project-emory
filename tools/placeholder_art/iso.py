"""Small engine that renders angled (three-quarter) pixel-art rooms and writes Godot scenes.

A room is described in world units (about 1 unit = 1 screen pixel): x runs along the
back wall, z comes toward the viewer, y is up. The room is turned by `yaw` and seen
from above at `pitch`, rendered pixel by pixel with an orthographic camera.

What a room description can have:
  floors       rectangles of floor with a texture and a surface name (for footsteps)
  back wall    full height, textured (windows, pictures, chalkboard... drawn in its texture)
  side wall    the one that faces the camera is full height and textured; the other side
               and the front are cut down to low ledges so you can see in
  partitions   low walls between rooms, with gaps for doorways
  props        boxes/quads rendered as separate sprites (so characters can walk behind them)
  billboards   flat 2D sprites standing on the floor (plants, trees, people)
  decor        props that only appear on some days (for the subtle changes between days)
  windows      sunlight is traced through them onto the floor
  spots        interactables, exits, spawns, NPC markers, floor surfaces

The output is a background PNG, one PNG per prop, a sunlight PNG, and a .tscn with every
node placed (sprites, footprint collisions, walls, areas, markers).
"""
import math
import os
import numpy as np
from PIL import Image

B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
OUTLINE = np.array([46, 31, 26], float)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def h2(a, b):
    n = (int(math.floor(a)) * 374761393 + int(math.floor(b)) * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n & 0xFFFF) / 65535.0


# --------------------------------------------------------------------------- faces
class Face:
    def __init__(self, origin, U, V, tex, shade=1.0, normal=None, ident=0, kind="", sun=False, mask=None):
        self.mask = mask      # optional mask(u, v) -> bool, in face units, for non-rectangular faces
        self.o = np.array(origin, float)
        self.U = np.array(U, float)
        self.V = np.array(V, float)
        self.lu = float(np.linalg.norm(self.U))
        self.lv = float(np.linalg.norm(self.V))
        self.tex = tex
        self.shade = shade
        n = np.array(normal, float) if normal is not None else np.cross(self.U, self.V)
        self.normal = n / (np.linalg.norm(n) + 1e-12)
        self.ident = ident
        self.kind = kind      # "floor" faces get ambient occlusion and sunlight
        self.sun = sun


_ident = [1000]


def next_ident():
    _ident[0] += 1
    return _ident[0]


def box(x0, x1, y0, y1, z0, z1, tex, shades=None, sides=("top", "front", "right", "left", "back")):
    """An axis-aligned box. tex(kind) -> texture function(u, v, p) for 'top','front','right','left','back'."""
    sh = {"top": 1.0, "front": 0.76, "right": 0.86, "left": 0.86, "back": 0.9}
    if shades:
        sh.update(shades)
    out = []
    if "top" in sides:
        out.append(Face((x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), tex("top"), sh["top"], (0, 1, 0), next_ident()))
    if "front" in sides:
        out.append(Face((x0, y1, z1), (x1 - x0, 0, 0), (0, -(y1 - y0), 0), tex("front"), sh["front"], (0, 0, 1), next_ident()))
    if "back" in sides:
        out.append(Face((x1, y1, z0), (-(x1 - x0), 0, 0), (0, -(y1 - y0), 0), tex("back"), sh["back"], (0, 0, -1), next_ident()))
    if "right" in sides:
        out.append(Face((x1, y1, z0), (0, 0, z1 - z0), (0, -(y1 - y0), 0), tex("right"), sh["right"], (1, 0, 0), next_ident()))
    if "left" in sides:
        out.append(Face((x0, y1, z1), (0, 0, -(z1 - z0)), (0, -(y1 - y0), 0), tex("left"), sh["left"], (-1, 0, 0), next_ident()))
    return out


def solid(c):
    c = np.array(c, float)
    return lambda u, v, p: c


def same(f):
    """Use one texture function for every side of a box."""
    return lambda kind: f


# --------------------------------------------------------------------------- room
class Room:
    def __init__(self, name, W, D, H=46, yaw=20.0, pitch=40.0, T=5, ledge=5, margin=6):
        self.name, self.W, self.D, self.H = name, W, D, H
        self.yaw, self.pitch = math.radians(yaw), math.radians(pitch)
        self.T, self.ledge, self.margin = T, ledge, margin
        self.floors = []          # (x0, x1, z0, z1, tex, surface)
        self.back_tex = None
        self.side_tex = None      # texture for whichever side wall faces the camera
        self.front_gaps = []      # x ranges cut out of the front ledge (doorways)
        self.side_gaps = []       # z ranges cut out of the hidden side ledge
        self.partitions = []      # (x0, z0, x1, z1, gaps[(a, b)], height)
        self.props = {}           # name -> dict(faces, footprint, layer)
        self.billboards = {}      # name -> dict(image, x, z, footprint)
        self.overlays = {}        # name -> dict(faces, visible, days)
        self.windows = []         # dict(wall='back'|'left'|'right', a0, a1, y0, y1)
        self.sun = np.array([-0.30, -0.62, 0.72])
        self.spots = []           # dict(kind, name, rect/x,z, extra)
        self.wall_faces = []      # extra faces drawn into the background (rugs, wall cabinets)
        self.shadow_boxes = []    # boxes that block sunlight and darken the floor around them
        self.light_strength = 0.27
        self.side_h = H           # height of the visible side wall (lower for a garden fence)

    # ---- camera
    def cam(self, p):
        x, y, z = p
        a, b = self.yaw, self.pitch
        x1 = x * math.cos(a) - z * math.sin(a)
        z1 = x * math.sin(a) + z * math.cos(a)
        return (x1, z1 * math.sin(b) - y * math.cos(b), z1 * math.cos(b) + y * math.sin(b))

    def facing(self, normal):
        return self.cam(normal)[2] - self.cam((0, 0, 0))[2] > 1e-6

    @property
    def depth_scale(self):
        return math.sin(self.pitch)

    @property
    def visible_side(self):
        return "left" if self.yaw > 0 else "right"

    # ---- building helpers
    def floor(self, x0, x1, z0, z1, tex, surface):
        self.floors.append((x0, x1, z0, z1, tex, surface))
        self.spots.append(dict(kind="surface", name=surface, rect=(x0, x1, z0, z1)))

    def partition(self, x0, z0, x1, z1, gaps=(), height=8, tex=None):
        self.partitions.append((x0, z0, x1, z1, list(gaps), height, tex))

    def prop(self, name, faces, footprint, shadow=True, days=None):
        """footprint = (x0, x1, z0, z1) on the floor; days = list of days it appears on (None = always)."""
        self.props[name] = dict(faces=faces, footprint=footprint, days=days)
        if shadow and footprint:
            x0, x1, z0, z1 = footprint
            self.shadow_boxes.append((x0, x1, 0, 30, z0, z1))

    def overlay(self, name, faces, visible=True, days=None):
        """Flat faces (pictures on a wall, things on a table) as their own sprite, drawn just
        above the background. The room script can show or hide them."""
        self.overlays[name] = dict(faces=faces, visible=visible, days=days)

    def billboard(self, name, image, x, z, footprint=None, days=None):
        self.billboards[name] = dict(image=image, x=x, z=z, footprint=footprint, days=days)

    def interact(self, name, x0, x1, z0, z1):
        self.spots.append(dict(kind="interact", name=name, rect=(x0, x1, z0, z1)))

    def exit(self, name, x0, x1, z0, z1):
        self.spots.append(dict(kind="exit", name=name, rect=(x0, x1, z0, z1)))

    def spawn(self, name, x, z, facing="down"):
        self.spots.append(dict(kind="spawn", name=name, x=x, z=z, facing=facing))

    def marker(self, name, x, z):
        self.spots.append(dict(kind="marker", name=name, x=x, z=z))

    # ---- geometry of the shell
    def shell_faces(self):
        W, D, H, T, L = self.W, self.D, self.H, self.T, self.ledge
        faces = []
        for (x0, x1, z0, z1, tex, surface) in self.floors:
            faces.append(Face((x0, 0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), tex, 1.0, (0, 1, 0), next_ident(), "floor"))
        faces.append(Face((0, H, 0), (W, 0, 0), (0, -H, 0), self.back_tex, 0.97, (0, 0, 1), next_ident(), "wall"))
        top = solid(hexc("2b2235"))
        cut = solid(hexc("2b2235") * 0.8)
        faces.append(Face((-T, H, -T), (W + 2 * T, 0, 0), (0, 0, T), top, 1.0, (0, 1, 0), next_ident()))
        S = self.side_h
        if self.visible_side == "left":
            faces.append(Face((0, S, D), (0, 0, -D), (0, -S, 0), self.side_tex, 0.84, (1, 0, 0), next_ident(), "wall"))
            faces.append(Face((-T, S, 0), (T, 0, 0), (0, 0, D + T), top, 1.0, (0, 1, 0), next_ident()))
            faces.append(Face((-T, S, D + T), (T, 0, 0), (0, -S, 0), cut, 1.0, (0, 0, 1), next_ident()))
            faces += self._ledge_x(W, W + T, -T, D + T, self.side_gaps)
        else:
            faces.append(Face((W, S, 0), (0, 0, D), (0, -S, 0), self.side_tex, 0.84, (-1, 0, 0), next_ident(), "wall"))
            faces.append(Face((W, S, 0), (T, 0, 0), (0, 0, D + T), top, 1.0, (0, 1, 0), next_ident()))
            faces.append(Face((W, S, D + T), (T, 0, 0), (0, -S, 0), cut, 1.0, (0, 0, 1), next_ident()))
            faces += self._ledge_x(-T, 0, -T, D + T, self.side_gaps)
        # front ledge with doorway gaps
        xs = [-T] + [v for g in sorted(self.front_gaps) for v in g] + [W + T]
        for i in range(0, len(xs), 2):
            if xs[i + 1] > xs[i]:
                faces += box(xs[i], xs[i + 1], 0, L, D, D + T, lambda k: solid(hexc("2b2235") if k == "top" else hexc("2b2235") * 0.8),
                             {"top": 1, "front": 1, "right": 1, "left": 1}, sides=("top", "front", "left", "right"))
        # partitions: low walls with doorway gaps
        for (x0, z0, x1, z1, gaps, height, tex) in self.partitions:
            tx = tex or (lambda k: solid(hexc("3e3350") if k == "top" else hexc("8f8068")))
            if z0 == z1:  # runs along x
                cuts = [x0] + [v for g in sorted(gaps) for v in g] + [x1]
                for i in range(0, len(cuts), 2):
                    if cuts[i + 1] > cuts[i]:
                        faces += box(cuts[i], cuts[i + 1], 0, height, z0 - 1.5, z0 + 1.5, tx)
            else:         # runs along z
                cuts = [z0] + [v for g in sorted(gaps) for v in g] + [z1]
                for i in range(0, len(cuts), 2):
                    if cuts[i + 1] > cuts[i]:
                        faces += box(x0 - 1.5, x0 + 1.5, 0, height, cuts[i], cuts[i + 1], tx)
        return faces + self.wall_faces

    def _ledge_x(self, x0, x1, z0, z1, gaps):
        zs = [z0] + [v for g in sorted(gaps) for v in g] + [z1]
        out = []
        for i in range(0, len(zs), 2):
            if zs[i + 1] > zs[i]:
                out += box(x0, x1, 0, self.ledge, zs[i], zs[i + 1], lambda k: solid(hexc("2b2235") if k == "top" else hexc("2b2235") * 0.8),
                           {"top": 1, "front": 1, "right": 1, "left": 1}, sides=("top", "front", "left", "right"))
        return out

    # ---- lighting
    def sunlit(self, p):
        for w in self.windows:
            s = self.sun
            if w["wall"] == "back":
                if s[2] <= 0:
                    continue
                t = p[2] / s[2]
                a, y = p[0] - t * s[0], p[1] - t * s[1]
            elif w["wall"] == "left":
                if s[0] <= 0:
                    continue
                t = p[0] / s[0]
                a, y = p[2] - t * s[2], p[1] - t * s[1]
            else:
                if s[0] >= 0:
                    continue
                t = (p[0] - self.W) / s[0]
                a, y = p[2] - t * s[2], p[1] - t * s[1]
            if w["a0"] <= a < w["a1"] and w["y0"] <= y < w["y1"]:
                mid_a, mid_y = (w["a0"] + w["a1"]) / 2, (w["y0"] + w["y1"]) / 2
                if abs(a - mid_a) < 1 or abs(y - mid_y) < 1:
                    continue
                back = -self.sun
                if not any(_ray_hits_box(p, back, b) for b in self.shadow_boxes):
                    return True
        return False

    def occlusion(self, p):
        x, z = p[0], p[2]
        d = min(x, z, self.W - x) if self.visible_side == "left" else min(self.W - x, z, x)
        for (x0, x1, y0, y1, z0, z1) in self.shadow_boxes:
            dx = max(x0 - x, 0, x - x1)
            dz = max(z0 - z, 0, z - z1)
            d = min(d, math.hypot(dx, dz))
        for (x0, z0, x1, z1, gaps, height, tex) in self.partitions:
            if z0 == z1:
                if x0 <= x <= x1 and not any(g[0] <= x <= g[1] for g in gaps):
                    d = min(d, abs(z - z0) - 1.5)
            else:
                if z0 <= z <= z1 and not any(g[0] <= z <= g[1] for g in gaps):
                    d = min(d, abs(x - x0) - 1.5)
        if d < 2:
            return 0.74
        if d < 5:
            return 0.87
        return 1.0

    # ---- rendering
    def bounds(self):
        pts = []
        T = self.T
        for x in (-T, self.W + T):
            for z in (-T, self.D + T):
                for y in (0, self.H):
                    pts.append(self.cam((x, y, z)))
        for prop in self.props.values():
            for f in prop["faces"]:
                for c in (f.o, f.o + f.U, f.o + f.V, f.o + f.U + f.V):
                    pts.append(self.cam(c))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), max(xs), min(ys), max(ys)

    def layout(self):
        mnx, mxx, mny, mxy = self.bounds()
        m = self.margin
        self.size = (int(math.ceil(mxx - mnx)) + 2 * m, int(math.ceil(mxy - mny)) + 2 * m)
        self.offset = (m - mnx, m - mny)

    def scr(self, p):
        sx, sy, _ = self.cam(p)
        return (sx + self.offset[0], sy + self.offset[1])

    def render(self, faces, floor_light=True):
        SW, SH = self.size
        col = np.zeros((SH, SW, 4), float)
        depth = np.full((SH, SW), -1e9)
        ident = np.zeros((SH, SW), int)
        lit = np.zeros((SH, SW), bool)
        ox, oy = self.offset
        for f in faces:
            if not self.facing(f.normal):
                continue
            o = np.array(self.cam(f.o)[:2]) + (ox, oy)
            su = np.array(self.cam(f.o + f.U)[:2]) + (ox, oy) - o
            sv = np.array(self.cam(f.o + f.V)[:2]) + (ox, oy) - o
            M = np.array([[su[0], sv[0]], [su[1], sv[1]]])
            if abs(np.linalg.det(M)) < 1e-6:
                continue
            Minv = np.linalg.inv(M)
            cs = [o, o + su, o + sv, o + su + sv]
            x0 = max(int(math.floor(min(c[0] for c in cs))), 0)
            x1 = min(int(math.ceil(max(c[0] for c in cs))), SW - 1)
            y0 = max(int(math.floor(min(c[1] for c in cs))), 0)
            y1 = min(int(math.ceil(max(c[1] for c in cs))), SH - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            rel = np.stack([gx - o[0], gy - o[1]], -1)
            ab = rel @ Minv.T
            inside = (ab[..., 0] >= 0) & (ab[..., 0] < 1) & (ab[..., 1] >= 0) & (ab[..., 1] < 1)
            for (j, i) in zip(*np.nonzero(inside)):
                a, b = ab[j, i]
                if f.mask is not None and not f.mask(a * f.lu, b * f.lv):
                    continue
                p = f.o + a * f.U + b * f.V
                d = self.cam(p)[2]
                X, Y = x0 + i, y0 + j
                if d <= depth[Y, X]:
                    continue
                c = f.tex(a * f.lu, b * f.lv, p)
                if c is None:
                    continue
                c = np.array(c, float) * f.shade
                if f.kind == "floor":
                    c = c * self.occlusion(p)
                    lit[Y, X] = floor_light and self.sunlit(p)
                else:
                    lit[Y, X] = False
                depth[Y, X] = d
                ident[Y, X] = f.ident
                col[Y, X, :3] = c
                col[Y, X, 3] = 255
        return col, ident, lit

    # ---- output
    def build(self, art_dir, scene_path, script_path, extra=None, res_dir=None):
        """Renders everything and writes the scene. extra: dict of exported script values."""
        os.makedirs(art_dir, exist_ok=True)
        self.layout()
        res_dir = res_dir or "res://" + os.path.relpath(art_dir, ROOT).replace(os.sep, "/")
        bg, ident, lit = self.render(self.shell_faces())
        bg = edges(bg, ident, 0.88)
        canvas = np.zeros_like(bg)
        canvas[:, :, :3] = hexc("0d0a12")
        canvas[:, :, 3] = 255
        m = bg[:, :, 3] > 0
        canvas[m] = bg[m]
        save(canvas, os.path.join(art_dir, "background.png"))
        save(sunlight_layer(lit, self.light_strength), os.path.join(art_dir, "sunlight.png"))

        nodes = []
        for name, prop in self.props.items():
            col, idp, _ = self.render(prop["faces"], floor_light=False)
            if col[:, :, 3].max() == 0:
                continue
            col = outline(edges(col, idp, 0.86))
            sprite, (sx0, sy0) = crop(col)
            save(sprite, os.path.join(art_dir, f"{name}.png"))
            x0, x1, z0, z1 = prop["footprint"]
            corners = [self.scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            anchor = max(corners, key=lambda c: c[1])
            anchor = (round(anchor[0]), round(anchor[1]))
            poly = [(c[0] - anchor[0], c[1] - anchor[1]) for c in corners]
            nodes.append(dict(name=name, anchor=anchor, offset=(sx0 - anchor[0], sy0 - anchor[1]), poly=poly, days=prop["days"], solid=True))
        for name, ov in self.overlays.items():
            col, idp, _ = self.render(ov["faces"], floor_light=False)
            if col[:, :, 3].max() == 0:
                continue
            col = edges(col, idp, 0.9)
            sprite, (sx0, sy0) = crop(col)
            save(sprite, os.path.join(art_dir, f"{name}.png"))
            nodes.append(dict(name=name, anchor=(sx0, sy0), offset=(0, 0), poly=None, days=ov["days"], solid=False, overlay=True, visible=ov["visible"]))
        for name, bb in self.billboards.items():
            img = bb["image"]
            save(img, os.path.join(art_dir, f"{name}.png"))
            ax, ay = self.scr((bb["x"], 0, bb["z"]))
            anchor = (round(ax), round(ay))
            h, w = img.shape[:2]
            poly = None
            if bb["footprint"]:
                x0, x1, z0, z1 = bb["footprint"]
                corners = [self.scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
                poly = [(c[0] - anchor[0], c[1] - anchor[1]) for c in corners]
            nodes.append(dict(name=name, anchor=anchor, offset=(-(w // 2), -h), poly=poly, days=bb["days"], solid=poly is not None))
        write_scene(self, nodes, scene_path, script_path, res_dir, extra or {})
        return nodes


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _ray_hits_box(p, d, b):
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


def edges(col, ident, strength):
    out = col.copy()
    a = col[:, :, 3] > 0
    diff = np.zeros(ident.shape, bool)
    diff[1:, :] |= ident[1:, :] != ident[:-1, :]
    diff[:, 1:] |= ident[:, 1:] != ident[:, :-1]
    m = diff & a
    out[m, :3] *= strength
    return out


def outline(col):
    a = col[:, :, 3] > 0
    pad = np.pad(a, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = a & ~inner
    out = col.copy()
    out[edge, :3] = OUTLINE
    return out


def crop(col):
    ys, xs = np.nonzero(col[:, :, 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return col[y0:y1, x0:x1], (int(x0), int(y0))


def sunlight_layer(lit, strength):
    H, W = lit.shape
    light = np.zeros((H, W, 4), float)
    warm = np.array([255, 236, 178])
    light[lit, :3] = warm
    light[lit, 3] = 255 * strength
    pad = np.pad(lit, 1)
    near = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~lit
    yy, xx = np.mgrid[0:H, 0:W]
    rim = near & (B4[yy % 4, xx % 4] < 0.5)
    light[rim, :3] = warm
    light[rim, 3] = 255 * strength * 0.45
    return light


def save(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(path)


# --------------------------------------------------------------------------- scene writer
def write_scene(room, nodes, scene_path, script_path, res_dir, extra):
    def vecs(points):
        return "PackedVector2Array(" + ", ".join(f"{p[0]:.1f}, {p[1]:.1f}" for p in points) + ")"

    def floor_poly(rect, grow=0.0):
        x0, x1, z0, z1 = rect
        pts = [room.scr((x, 0, z)) for (x, z) in ((x0 - grow, z0 - grow), (x1 + grow, z0 - grow), (x1 + grow, z1 + grow), (x0 - grow, z1 + grow))]
        return pts

    ext = [
        ("Script", script_path, "1_script"),
        ("Texture2D", f"{res_dir}/background.png", "2_bg"),
        ("Texture2D", f"{res_dir}/sunlight.png", "3_sun"),
        ("Script", "res://scripts/interactable.gd", "4_interact"),
        ("Script", "res://scripts/exit_area.gd", "5_exit"),
        ("Script", "res://scripts/surface_area.gd", "6_surface"),
        ("Script", "res://scripts/day_only.gd", "7_days"),
    ]
    for i, n in enumerate(nodes):
        ext.append(("Texture2D", f"{res_dir}/{n['name']}.png", f"{10 + i}_{n['name']}"))
    L = ["[gd_scene format=3]", ""]
    for t, p, i in ext:
        L.append(f'[ext_resource type="{t}" path="{p}" id="{i}"]')
    L += ["", '[sub_resource type="CanvasItemMaterial" id="add"]', "blend_mode = 1", ""]
    L += [f"; Generated by tools/placeholder_art ({room.name}). Edit the generator, not this file.",
          f'[node name="{room.name}" type="Node2D"]', "y_sort_enabled = true", 'script = ExtResource("1_script")',
          f"room_size = Vector2i({room.size[0]}, {room.size[1]})",
          f"room_yaw_degrees = {math.degrees(room.yaw):.1f}", f"depth_scale = {room.depth_scale:.3f}"]
    for k, v in extra.items():
        L.append(f"{k} = {v}")
    L += ["", '[node name="Background" type="Sprite2D" parent="."]', "z_index = -10", 'texture = ExtResource("2_bg")', "centered = false", ""]
    for i, n in enumerate(nodes):
        L += [f'[node name="{n["name"]}" type="Sprite2D" parent="."]', f"position = Vector2({n['anchor'][0]}, {n['anchor'][1]})",
              f'texture = ExtResource("{10 + i}_{n["name"]}")', "centered = false", f"offset = Vector2({n['offset'][0]}, {n['offset'][1]})"]
        if n.get("overlay"):
            L.append("z_index = -9")
            if not n.get("visible", True):
                L.append("visible = false")
        if n["days"]:
            L += ['script = ExtResource("7_days")', f"days = Array[int]({list(n['days'])})"]
        L.append("")
        if n["poly"]:
            L += [f'[node name="Footprint" type="StaticBody2D" parent="{n["name"]}"]', "",
                  f'[node name="Shape" type="CollisionPolygon2D" parent="{n["name"]}/Footprint"]', f"polygon = {vecs(n['poly'])}", ""]
    # walls: four strips around the floor + partitions
    W, D = room.W, room.D
    L += ['[node name="Walls" type="StaticBody2D" parent="."]', ""]
    strips = [((-2, 1), (W + 2, 1), (0, -40)), ((1, -2), (1, D + 40), (-40, 0)), ((W - 1, -2), (W - 1, D + 40), (40, 0)), ((-40, D - 1), (W + 40, D - 1), (0, 40))]
    k = 0
    for (a, b, out) in strips:
        pa, pb = room.scr((a[0], 0, a[1])), room.scr((b[0], 0, b[1]))
        pc, pd = room.scr((b[0] + out[0], 0, b[1] + out[1])), room.scr((a[0] + out[0], 0, a[1] + out[1]))
        L += [f'[node name="Wall{k}" type="CollisionPolygon2D" parent="Walls"]', f"polygon = {vecs([pa, pb, pc, pd])}", ""]
        k += 1
    for (x0, z0, x1, z1, gaps, height, tex) in room.partitions:
        if z0 == z1:
            cuts = [x0] + [v for g in sorted(gaps) for v in g] + [x1]
            rects = [(cuts[i], cuts[i + 1], z0 - 2, z0 + 2) for i in range(0, len(cuts), 2) if cuts[i + 1] > cuts[i]]
        else:
            cuts = [z0] + [v for g in sorted(gaps) for v in g] + [z1]
            rects = [(x0 - 2, x0 + 2, cuts[i], cuts[i + 1]) for i in range(0, len(cuts), 2) if cuts[i + 1] > cuts[i]]
        for r in rects:
            L += [f'[node name="Wall{k}" type="CollisionPolygon2D" parent="Walls"]', f"polygon = {vecs(floor_poly(r))}", ""]
            k += 1
    # areas and markers
    L += ['[node name="Spots" type="Node2D" parent="."]', ""]
    for s in room.spots:
        kind, name = s["kind"], s["name"]
        if kind in ("interact", "exit", "surface"):
            script = {"interact": "4_interact", "exit": "5_exit", "surface": "6_surface"}[kind]
            node = {"interact": f"Interact_{name}", "exit": f"Exit_{name}", "surface": f"Surface_{name}_{abs(hash(s['rect'])) % 9999}"}[kind]
            L += [f'[node name="{node}" type="Area2D" parent="Spots"]', f'script = ExtResource("{script}")']
            L.append(f'id = "{name}"' if kind != "surface" else f'surface = "{name}"')
            L += ["", f'[node name="Shape" type="CollisionPolygon2D" parent="Spots/{node}"]', f"polygon = {vecs(floor_poly(s['rect']))}", ""]
        else:
            x, y = room.scr((s["x"], 0, s["z"]))
            prefix = "Spawn_" if kind == "spawn" else "Mark_"
            L += [f'[node name="{prefix}{name}" type="Marker2D" parent="Spots"]', f"position = Vector2({x:.0f}, {y:.0f})"]
            if kind == "spawn":
                L.append(f'metadata/facing = "{s["facing"]}"')
            L.append("")
    L += ['[node name="Sunlight" type="Sprite2D" parent="."]', "z_index = 20", 'material = SubResource("add")', 'texture = ExtResource("3_sun")', "centered = false", ""]
    os.makedirs(os.path.dirname(scene_path), exist_ok=True)
    with open(scene_path, "w") as f:
        f.write("\n".join(L))
