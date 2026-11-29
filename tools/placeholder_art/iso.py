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
import json
import math
import os
import numpy as np
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "palette"))
from recolour import recolour, load_palette  # noqa: E402
from PIL import Image

B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
OUTLINE = np.array([46, 31, 26], float)


BACKGROUND = None   # set below (dark grey, around the house)
C_EDGE = None       # the floor edge: top line, planks, plank joints, bottom line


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


def kit_door(w, h, color="wood"):
    """A panelled door picture, fn(a, y): a across (0..w), y up from the floor (0..h)."""
    import kit
    fn = kit.d_door(0, w + 3, h + 1.5, color=color)[4]
    return lambda a, y: fn(a + 1.5, y)


def solid(c):
    c = np.array(c, float)
    return lambda u, v, p: c


def same(f):
    """Use one texture function for every side of a box."""
    return lambda kind: f


BACKGROUND = hexc("2b2b2d")
C_EDGE = [hexc("c29555"), hexc("956b39"), hexc("734e25"), hexc("5c3613")]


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
        self.light_strength = 0.8
        self.side_h = H           # height of the visible side wall (lower for a garden fence)
        self.walls = []           # explicit walls (see wall_x / wall_z); empty = the classic box shell
        self.door_h = 34          # height of doorways in full walls (the wall continues above them)
        self.lights = []          # lamps (see light())
        self.palette = "house"    # the palette for this room's look (tools/palette): house or parasol
        self.slab = 12            # how thick the floor is: a wooden edge under the front and side
        self.lamp_strength = 1.0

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

    def wall_x(self, z, x0, x1, tex=None, h=None, gaps=(), thick=(1.5, 1.5), interior=True, open_top=False):
        """A wall running along x at depth z (from x0 to x1), with doorways [(a, b)].
        thick = (toward the back, toward the viewer). tex: texture of its faces (None = dark ledge).
        open_top: the openings go all the way up (no beam over them), like an open-plan arch."""
        self.walls.append(dict(axis="x", at=z, a0=x0, a1=x1, tex=tex, h=h or self.H, gaps=list(gaps), thick=thick, interior=interior,
                               open_top=open_top))

    def wall_z(self, x, z0, z1, tex=None, h=None, gaps=(), thick=(1.5, 1.5), interior=True):
        """A wall running along z (toward the viewer) at x, from z0 to z1, with doorways [(a, b)]."""
        self.walls.append(dict(axis="z", at=x, a0=z0, a1=z1, tex=tex, h=h or self.H, gaps=list(gaps), thick=thick, interior=interior))

    def door_leaf(self, name, wall_at, a0, a1, axis="z", color="wood", days=None):
        """An open door standing flat against the wall beside a doorway (a0..a1 = where it lies)."""
        h = self.door_h
        fn = kit_door(a1 - a0, h, color)
        if axis == "z":
            x0 = wall_at + 1.7
            faces = box(x0, x0 + 1.2, 0, h, a0, a1, lambda k: (lambda u, v, p: fn(p[2] - a0, p[1])),
                        {"top": 1.0, "front": 0.8, "right": 0.95, "left": 0.8})
            self.prop(name, faces, (x0, x0 + 1.2, a0, a1), shadow=False, days=days)
        else:
            z0 = wall_at + 1.7
            faces = box(a0, a1, 0, h, z0, z0 + 1.2, lambda k: (lambda u, v, p: fn(p[0] - a0, p[1])),
                        {"top": 1.0, "front": 0.95, "right": 0.8, "left": 0.8})
            self.prop(name, faces, (a0, a1, z0, z0 + 1.2), shadow=False, days=days)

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
        """The floor (drawn as one background picture). Walls are drawn separately."""
        faces = []
        for (x0, x1, z0, z1, tex, surface) in self.floors:
            faces.append(Face((x0, 0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), tex, 1.0, (0, 1, 0), next_ident(), "floor"))
        if self.slab > 0:
            # the floor's thick wooden edge, like a doll's house standing in the dark
            T, s = self.T, self.slab
            edge = lambda k: (lambda u, v, p: C_EDGE[0] if p[1] > -1.2 else (C_EDGE[3] if p[1] < -s + 1.2 else
                              (C_EDGE[2] if int(p[0] + p[2]) % 14 == 0 else C_EDGE[1])))
            faces += box(-T, self.W + T, -s, 0, -T, self.D + T, edge, sides=("front", "right", "left"),
                         shades={"front": 0.92, "right": 0.8, "left": 0.8})
        return faces + self.wall_faces

    def all_walls(self):
        """The explicit walls, or the classic shell: a full back wall and the side wall that faces
        the camera, low ledges on the other two sides (with doorway gaps), and any partitions."""
        if self.walls:
            return self.walls
        W, D, H, T, L = self.W, self.D, self.H, self.T, self.ledge
        out = [dict(axis="x", at=0, a0=-T, a1=W + T, tex=self.back_tex, h=H, gaps=[], thick=(T, 0), interior=False)]
        if self.visible_side == "left":
            out.append(dict(axis="z", at=0, a0=0, a1=D + T, tex=self.side_tex, h=self.side_h, gaps=[], thick=(T, 0), interior=False))
            out.append(dict(axis="z", at=W, a0=-T, a1=D + T, tex=None, h=L, gaps=self.side_gaps, thick=(0, T), interior=False))
        else:
            out.append(dict(axis="z", at=W, a0=0, a1=D + T, tex=self.side_tex, h=self.side_h, gaps=[], thick=(0, T), interior=False))
            out.append(dict(axis="z", at=0, a0=-T, a1=D + T, tex=None, h=L, gaps=self.side_gaps, thick=(T, 0), interior=False))
        out.append(dict(axis="x", at=D, a0=-T, a1=W + T, tex=None, h=L, gaps=self.front_gaps, thick=(0, T), interior=False))
        for (x0, z0, x1, z1, gaps, height, tex) in self.partitions:
            ptex = tex or (lambda k: solid(hexc("3e3350") if k == "top" else hexc("8f8068")))
            if z0 == z1:
                out.append(dict(axis="x", at=z0, a0=x0, a1=x1, tex=ptex("front"), h=height, gaps=gaps, thick=(1.5, 1.5), interior=True))
            else:
                out.append(dict(axis="z", at=x0, a0=z0, a1=z1, tex=ptex("front"), h=height, gaps=gaps, thick=(1.5, 1.5), interior=True))
        return out

    def wall_runs(self, with_lintels=True):
        """Each wall split at its doorways: dict(wall, box=(x0, x1, z0, z1), a0, a1, y0). In a full
        wall the wall carries on above each doorway (a lintel, y0 = door height)."""
        runs = []
        for w in self.all_walls():
            cuts = [w["a0"]] + [v for g in sorted(w["gaps"]) for v in g] + [w["a1"]]
            lo, hi = w["at"] - w["thick"][0], w["at"] + w["thick"][1]
            for i in range(0, len(cuts), 2):
                a, b = cuts[i], cuts[i + 1]
                if b - a < 0.5:
                    continue
                bx = (a, b, lo, hi) if w["axis"] == "x" else (lo, hi, a, b)
                runs.append(dict(wall=w, box=bx, a0=a, a1=b, y0=0))
            if with_lintels and w["tex"] is not None and w["h"] > self.door_h + 4 and not w.get("open_top"):
                for (a, b) in w["gaps"]:
                    bx = (a, b, lo, hi) if w["axis"] == "x" else (lo, hi, a, b)
                    runs.append(dict(wall=w, box=bx, a0=a, a1=b, y0=self.door_h))
        return runs

    def run_faces(self, run):
        w = run["wall"]
        x0, x1, z0, z1 = run["box"]
        cap = hexc("e8d7bd")       # the cut-away tops of the walls, light like the picture
        if w["tex"] is None:
            tex = lambda k: solid(cap if k == "top" else hexc("c5b59a"))
            shades = {"top": 1, "front": 1, "back": 1, "left": 1, "right": 1}
        else:
            face_tex = self._cased(w)
            long_faces = ("front", "back") if w["axis"] == "x" else ("left", "right")
            tex = lambda k: face_tex if k in long_faces else solid(cap if k == "top" else hexc("dac6ad"))
            shades = {"top": 1.0, "front": 0.97, "back": 0.97, "left": 0.84, "right": 0.84}
            if w["axis"] == "x":
                shades.update(left=1.0, right=1.0)
            else:
                shades.update(front=1.0, back=1.0)
        return box(x0, x1, run.get("y0", 0), w["h"], z0, z1, tex, shades)

    def _cased(self, w):
        """The wall's texture with a painted wooden frame around each doorway."""
        base, gaps, dh = w["tex"], w["gaps"], self.door_h
        if not gaps:
            return base
        trim, trim_lo = hexc("ece2cc"), hexc("cfc2a6")

        def f(u, v, p):
            a = p[0] if w["axis"] == "x" else p[2]
            y = p[1]
            for (g0, g1) in gaps:
                if g0 - 2.5 <= a <= g1 + 2.5 and y < dh + 2.5:
                    if a < g0 - 2.0 or a > g1 + 2.0 or y > dh + 2.0:
                        return trim_lo
                    return trim
            return base(u, v, p)
        return f

    # ---- lighting
    def ceiling_light(self, x, z, y=33, color="ffe2b0", radius=80, strength=0.7):
        """Light from the ceiling. The lamp itself isn't drawn: from this camera angle a lamp hanging
        in the middle of a room looks like it's standing on the floor, and a cord up to the ceiling
        would cross into the rooms behind. (with_cord() and floating_shade() can draw one.)"""
        self.light(x, y, z, color, radius, strength)

    def light(self, x, y, z, color="ffd9a0", radius=90, strength=1.0):
        """A lamp: lights everything around it in the evening (the lamplight picture)."""
        self.lights.append(dict(p=np.array([x, y, z], float), color=hexc(color), r=radius, k=strength))

    def occlusion(self, p):
        """Floors darken a little right next to walls and furniture."""
        x, z = p[0], p[2]
        d = 99.0
        for run in self._floor_runs:
            x0, x1, z0, z1 = run["box"]
            dx = max(x0 - x, 0, x - x1)
            dz = max(z0 - z, 0, z - z1)
            d = min(d, math.hypot(dx, dz))
        for (x0, x1, y0, y1, z0, z1) in self.shadow_boxes:
            dx = max(x0 - x, 0, x - x1)
            dz = max(z0 - z, 0, z - z1)
            d = min(d, math.hypot(dx, dz))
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
                for y in (-self.slab, self.H):
                    pts.append(self.cam((x, y, z)))
        for run in self.wall_runs():
            x0, x1, z0, z1 = run["box"]
            for x in (x0, x1):
                for z in (z0, z1):
                    for y in (0, run["wall"]["h"]):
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

    def view_dir(self):
        """The direction from the room toward the camera, in world units."""
        a, b = self.yaw, self.pitch
        return np.array([math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)])

    def new_buffer(self):
        SW, SH = self.size
        return dict(col=np.zeros((SH, SW, 3)), alpha=np.zeros((SH, SW), bool), depth=np.full((SH, SW), -1e9),
                    ident=np.zeros((SH, SW), int), obj=np.zeros((SH, SW), int), pos=np.zeros((SH, SW, 3)),
                    nrm=np.zeros((SH, SW, 3)), floor=np.zeros((SH, SW), bool))

    def render(self, faces, buf, obj=0):
        """Draws faces into buf with a depth test. Every pixel keeps its colour (with the face's
        shading), depth, world position, normal and which object it belongs to (for outlines)."""
        SW, SH = self.size
        ox, oy = self.offset
        a_, b_ = self.yaw, self.pitch
        ca, sa, cb, sb = math.cos(a_), math.sin(a_), math.cos(b_), math.sin(b_)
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
            js, is_ = np.nonzero(inside)
            if len(js) == 0:
                continue
            A, B = ab[js, is_, 0], ab[js, is_, 1]
            P = f.o[None, :] + A[:, None] * f.U[None, :] + B[:, None] * f.V[None, :]
            D = (P[:, 0] * sa + P[:, 2] * ca) * cb + P[:, 1] * sb
            Y, X = y0 + js, x0 + is_
            win = D > buf["depth"][Y, X]
            for k in np.nonzero(win)[0]:
                a, b = A[k], B[k]
                if f.mask is not None and not f.mask(a * f.lu, b * f.lv):
                    continue
                if D[k] <= buf["depth"][Y[k], X[k]]:
                    continue
                p = P[k]
                c = f.tex(a * f.lu, b * f.lv, p)
                if c is None:
                    continue
                c = np.array(c, float)[:3] * f.shade
                yy, xx = Y[k], X[k]
                if f.kind == "floor":
                    c = c * self.occlusion(p)
                buf["depth"][yy, xx] = D[k]
                buf["ident"][yy, xx] = f.ident
                buf["obj"][yy, xx] = obj
                buf["col"][yy, xx] = c
                buf["alpha"][yy, xx] = True
                buf["pos"][yy, xx] = p
                buf["nrm"][yy, xx] = f.normal
                buf["floor"][yy, xx] = f.kind == "floor"
        return buf

    def render_billboard(self, img, x, z, buf, obj, y=0.0):
        """A flat picture standing upright at (x, z), facing the camera; y lifts it off the floor."""
        h, w = img.shape[:2]
        ax, ay = self.scr((x, y, z))
        ax, ay = round(ax), round(ay)
        d0 = self.cam((x, y, z))[2]
        cb, sb = math.cos(self.pitch), math.sin(self.pitch)
        vd = self.view_dir()
        for j in range(h):
            for i in range(w):
                if img[j, i, 3] < 128:
                    continue
                X, Y = ax - w // 2 + i, ay - h + j
                if not (0 <= X < self.size[0] and 0 <= Y < self.size[1]):
                    continue
                hy = (ay - Y - 0.5) / cb
                d = d0 + hy * sb
                if d <= buf["depth"][Y, X]:
                    continue
                buf["depth"][Y, X] = d
                buf["ident"][Y, X] = 900000 + obj
                buf["obj"][Y, X] = obj
                buf["col"][Y, X] = img[j, i, :3]
                buf["alpha"][Y, X] = True
                buf["pos"][Y, X] = (x + (i - w / 2) * math.cos(self.yaw), y + hy, z - (i - w / 2) * math.sin(self.yaw))
                buf["nrm"][Y, X] = vd
                buf["floor"][Y, X] = False

    # ---- light
    def _boxes_block(self, P, L, boxes, max_t=None):
        """For points P (n x 3) and directions L (n x 3 or 3), which rays hit any box."""
        n = len(P)
        hit = np.zeros(n, bool)
        Lb = np.broadcast_to(L, P.shape)
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = 1.0 / np.where(np.abs(Lb) < 1e-9, 1e-9, Lb)
        for (x0, x1, y0, y1, z0, z1) in boxes:
            lo = np.array([x0, y0, z0])
            hi = np.array([x1, y1, z1])
            t1 = (lo[None, :] - P) * inv
            t2 = (hi[None, :] - P) * inv
            tmin = np.max(np.minimum(t1, t2), axis=1)
            tmax = np.min(np.maximum(t1, t2), axis=1)
            tmin = np.maximum(tmin, 0.6)
            if max_t is not None:
                tmax = np.minimum(tmax, max_t)
            hit |= tmax >= tmin
        return hit

    def sun_layer(self, buf, blockers):
        """Sunlight through the windows, on every surface it reaches, in pixel-art bands."""
        H_, W_ = buf["depth"].shape
        out = np.zeros((H_, W_, 4))
        if not self.windows or self.light_strength <= 0:
            return out
        L = -np.array(self.sun, float)
        L = L / np.linalg.norm(L)
        idx = np.nonzero(buf["alpha"])
        P = buf["pos"][idx]
        N = buf["nrm"][idx]
        ndl = N @ L
        lit = np.zeros(len(P), bool)
        for w in self.windows:
            if w["wall"] == "back":
                if L[2] >= 0:
                    continue
                t = -P[:, 2] / L[2]
                a, y = P[:, 0] + t * L[0], P[:, 1] + t * L[1]
            elif w["wall"] == "left":
                if L[0] >= 0:
                    continue
                t = -P[:, 0] / L[0]
                a, y = P[:, 2] + t * L[2], P[:, 1] + t * L[1]
            else:
                if L[0] <= 0:
                    continue
                t = (self.W - P[:, 0]) / L[0]
                a, y = P[:, 2] + t * L[2], P[:, 1] + t * L[1]
            mid_a, mid_y = (w["a0"] + w["a1"]) / 2, (w["y0"] + w["y1"]) / 2
            inwin = (a >= w["a0"]) & (a < w["a1"]) & (y >= w["y0"]) & (y < w["y1"]) & (t > 0)
            inwin &= ~((np.abs(a - mid_a) < 1.0) | (np.abs(y - mid_y) < 1.0))   # the window's cross bars
            lit |= inwin
        lit &= ndl > 0.05
        cand = np.nonzero(lit)[0]
        if len(cand):
            blocked = self._boxes_block(P[cand], L, blockers)
            lit[cand[blocked]] = False
        # two bands: full where the surface faces the sun, half where it's at a slant
        band = np.where(ndl > 0.45, 1.0, 0.55) * lit
        img = np.zeros((H_, W_))
        img[idx] = band
        # soft edge: a dithered ring of half light around each patch
        on = img > 0
        pad = np.pad(on, 1)
        near = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~on & buf["alpha"]
        yy, xx = np.mgrid[0:H_, 0:W_]
        img[near & (B4[yy % 4, xx % 4] < 0.5)] = 0.4
        warm = np.array([255, 232, 176], float)
        out[..., :3] = np.clip(warm[None, None, :] * img[..., None] * self.light_strength, 0, 255)
        out[..., 3] = 255
        return out

    def normal_map(self, buf):
        """Which way each pixel faces, as seen on screen (red = right, green = up, blue = out)."""
        o = np.array(self.cam((0, 0, 0)))
        R = np.array([np.array(self.cam(e)) - o for e in np.eye(3)])     # rows: world axes on screen
        n = buf["nrm"] @ R
        n[..., 1] *= -1
        out = np.zeros(n.shape[:2] + (4,))
        out[..., :3] = np.clip((n + 1) * 127.5, 0, 255)
        out[..., 3] = np.where(buf["alpha"], 255, 0)
        return out

    def lamp_maps(self, buf, blockers, falloff=1.0):
        """One light map per lamp: how far its light reaches, stopped by walls and furniture,
        in Pixel-Art-Lighter-style dithered bands. Light only (white = full), no art."""
        H_, W_ = buf["depth"].shape
        idx = np.nonzero(buf["alpha"])
        P = buf["pos"][idx]
        yy, xx = np.mgrid[0:H_, 0:W_]
        maps = []
        for lt in self.lights:
            V = lt["p"][None, :] - P
            d = np.linalg.norm(V, axis=1) + 1e-6
            r = lt["r"] * falloff
            fall = np.clip(1 - d / r, 0, 1) ** 1.4
            cand = np.nonzero(fall > 0.01)[0]
            if len(cand):
                boxes = [b for b in blockers if not (b[0] - 1 <= lt["p"][0] <= b[1] + 1 and b[2] - 1 <= lt["p"][1] <= b[3] + 1 and b[4] - 1 <= lt["p"][2] <= b[5] + 1)]
                blocked = self._boxes_block(P[cand], (V / d[:, None])[cand], boxes, max_t=d[cand] - 1.0)
                fall[cand[blocked]] *= 0.12
            img = np.zeros((H_, W_))
            img[idx] = fall
            q = np.clip(np.floor(img * 4 + B4[yy % 4, xx % 4] - 0.5) / 4, 0, 1)
            out = np.zeros((H_, W_, 4))
            out[..., :3] = (q * 255)[..., None]
            out[..., 3] = 255
            maps.append(out)
        return maps

    # ---- output
    def variants(self):
        """The days that look different (furniture or pictures that only appear on some days)."""
        days = set()
        for d in list(self.props.values()) + list(self.billboards.values()) + list(self.overlays.values()):
            if d.get("days"):
                days.update(d["days"])
        return list(range(1, max(max(days), 3) + 1)) if days else [1]

    def compose(self, day):
        """The whole room as seen on a day: floor, walls, furniture and pictures, depth tested."""
        buf = self.new_buffer()
        self.render(self.shell_faces(), buf, obj=0)
        runs = self.wall_runs()
        for i, run in enumerate(runs):
            self.render(self.run_faces(run), buf, obj=1)          # walls count as one thing
        k = 10
        for name, prop in self.props.items():
            k += 1
            if prop["days"] and day not in prop["days"]:
                continue
            self.render(prop["faces"], buf, obj=k)
        for name, ov in self.overlays.items():
            if not ov["visible"] or (ov["days"] and day not in ov["days"]):
                continue
            # pictures sit a hair in front of their wall
            self.render(ov["faces"], buf, obj=1)
        for name, bb in self.billboards.items():
            k += 1
            if bb["days"] and day not in bb["days"]:
                continue
            img = bb["image"]
            if bb.get("cord"):
                bottom = self.scr((bb["x"], bb.get("y", 0.0), bb["z"]))[1]
                ceiling = self.scr((bb["x"], self.H, bb["z"]))[1]
                img = with_cord(img, bottom - ceiling)
            self.render_billboard(img, bb["x"], bb["z"], buf, obj=k, y=bb.get("y", 0.0))
        return buf

    def build(self, art_dir, scene_path, script_path, extra=None, res_dir=None):
        """Renders every picture and writes the scene. extra: dict of exported script values."""
        os.makedirs(art_dir, exist_ok=True)
        for f in os.listdir(art_dir):
            if f.endswith(".png") or f.endswith(".png.import"):
                os.remove(os.path.join(art_dir, f))
        self.layout()
        self._floor_runs = self.wall_runs(with_lintels=False)
        blockers = [b for b in self.shadow_boxes] + [(r["box"][0], r["box"][1], r["y0"], r["wall"]["h"], r["box"][2], r["box"][3])
                                                     for r in self.wall_runs() if r["wall"]["interior"]]
        res_dir = res_dir or "res://" + os.path.relpath(art_dir, ROOT).replace(os.sep, "/")
        days = self.variants()
        for day in days:
            buf = self.compose(day)
            col = np.zeros(buf["col"].shape[:2] + (4,))
            col[..., :3] = buf["col"]
            col[..., 3] = np.where(buf["alpha"], 255, 0)
            col = edges(col, buf["ident"], 0.88)
            col = object_outline(col, buf)
            canvas = np.zeros_like(col)
            canvas[:, :, :3] = BACKGROUND
            canvas[:, :, 3] = 255
            m = col[:, :, 3] > 0
            canvas[m] = col[m]
            save(canvas, os.path.join(art_dir, f"background_d{day}.png"))
            # the same room in only the colours of its palette (the default look): the house in the
            # colours of the cosy room picture, the garden in "Woman with a Parasol" (tools/palette)
            look = recolour(canvas, load_palette(self.palette))
            look[~m] = canvas[~m]                      # the dark grey background stays as it is
            save(look, os.path.join(art_dir, f"background_d{day}_monet.png"))
            save(encode_depth(buf), os.path.join(art_dir, f"depth_d{day}.png"))
            # light maps: only light, never art (Godot's 2D lights use them; see room_picture.gd)
            save(self.sun_layer(buf, blockers), os.path.join(art_dir, f"light_sun_d{day}.png"))
            for k, m in enumerate(self.lamp_maps(buf, blockers, LIGHTING["falloff"])):
                save(m, os.path.join(art_dir, f"light_lamp{k}_d{day}.png"))
            # the room's normal map, next to it (the picture itself stays plain art)
            save(self.normal_map(buf), os.path.join(art_dir, f"background_d{day}_n.png"))

        nodes = []
        for name, prop in self.props.items():
            x0, x1, z0, z1 = prop["footprint"]
            corners = [self.scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            anchor = max(corners, key=lambda c: c[1])
            anchor = (round(anchor[0]), round(anchor[1]))
            poly = [(c[0] - anchor[0], c[1] - anchor[1]) for c in corners]
            nodes.append(dict(name=name, anchor=anchor, poly=poly, days=prop["days"]))
        for name, bb in self.billboards.items():
            if not bb["footprint"]:
                continue
            ax, ay = self.scr((bb["x"], 0, bb["z"]))
            anchor = (round(ax), round(ay))
            x0, x1, z0, z1 = bb["footprint"]
            corners = [self.scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            nodes.append(dict(name=name, anchor=anchor, poly=[(c[0] - anchor[0], c[1] - anchor[1]) for c in corners], days=bb["days"]))
        # pictures that appear during the story (Claire's painting): their own sprites
        pictures = []
        for name, ov in self.overlays.items():
            if ov["visible"]:
                continue
            buf = self.new_buffer()
            self.render(ov["faces"], buf, obj=1)
            col = np.zeros(buf["col"].shape[:2] + (4,))
            col[..., :3] = buf["col"]
            col[..., 3] = np.where(buf["alpha"], 255, 0)
            if col[:, :, 3].max() == 0:
                continue
            col = edges(col, buf["ident"], 0.9)
            sprite, (sx0, sy0) = crop(col)
            save(sprite, os.path.join(art_dir, f"{name}.png"))
            pictures.append(dict(name=name, pos=(sx0, sy0)))
        write_scene(self, nodes, pictures, len(days), scene_path, script_path, res_dir, extra or {})
        return nodes


def with_cord(shade, length):
    """The lampshade with its cord above it, up to the ceiling, ending in a small ceiling cap."""
    h, w = shade.shape[:2]
    n = max(0, int(round(length)) - h)
    img = np.zeros((n + h, w, 4))
    img[n:] = shade
    cx = (w - 1) // 2
    img[:n, cx, :3] = (170, 150, 116)                       # a 2-pixel rope: lit on the left
    img[:n, cx + 1, :3] = (112, 94, 70)                     # ...and in shade on the right
    img[:n, cx:cx + 2, 3] = 255
    if n > 2:
        img[n - 2:n, cx - 1:cx + 3, :3] = (120, 96, 60)      # where the cord meets the shade
        img[n - 2:n, cx - 1:cx + 3, 3] = 255
    if n > 4:
        img[0:2, max(0, cx - 2):cx + 4, :3] = (232, 215, 189)  # the cap on the ceiling
        img[0:2, max(0, cx - 2):cx + 4, 3] = 255
    return img


def floating_shade():
    """A small lampshade with a glowing underside and bulb (for ceiling_light)."""
    w, h = 13, 9
    a = np.zeros((h, w, 4))
    for y in range(6):
        half = 2 + y * 0.75
        for x in range(w):
            if abs(x - (w - 1) / 2) <= half:
                a[y, x, :3] = (232, 214, 160) if x < w / 2 else (205, 184, 130)
                a[y, x, 3] = 255
    a[6, 2:11, :3] = (255, 244, 205)
    a[6, 2:11, 3] = 255
    a[7, 5:8, :3] = (255, 250, 225)
    a[7, 5:8, 3] = 255
    a[0, 5:8, :3] = (120, 96, 60)
    return a


def encode_depth(buf):
    """Depth (how near the camera each pixel is) packed into red and green, 1/16 unit steps.
    Empty pixels are 0, i.e. as far away as possible."""
    d = np.where(buf["alpha"], buf["depth"], -1000.0)
    v = np.clip(np.round((d + 1000.0) * 16.0), 0, 65535).astype(np.int64)
    out = np.zeros(d.shape + (4,))
    out[..., 0] = v >> 8
    out[..., 1] = v & 255
    out[..., 3] = 255
    return out


def object_outline(col, buf):
    """A dark outline around each piece of furniture where it meets something behind it."""
    obj, depth, a = buf["obj"], buf["depth"], buf["alpha"]
    out = col.copy()
    H_, W_ = obj.shape
    edge = np.zeros((H_, W_), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        o2 = np.roll(np.roll(obj, dy, 0), dx, 1)
        d2 = np.roll(np.roll(depth, dy, 0), dx, 1)
        a2 = np.roll(np.roll(a, dy, 0), dx, 1)
        edge |= (obj >= 10) & a & ((o2 != obj) & ((d2 < depth - 1.0) | ~a2))
    out[edge, :3] = OUTLINE
    return out


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# Pixel Art Lighter settings for the lamps (tools/pixel_lighter/settings.json)
LIGHTING = json.load(open(os.path.join(ROOT, "tools", "pixel_lighter", "settings.json")))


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
def write_scene(room, nodes, pictures, variants, scene_path, script_path, res_dir, extra):
    def vecs(points):
        return "PackedVector2Array(" + ", ".join(f"{p[0]:.1f}, {p[1]:.1f}" for p in points) + ")"

    def floor_poly(rect):
        x0, x1, z0, z1 = rect
        return [room.scr((x, 0, z)) for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]

    ext = [
        ("Script", script_path, "1_script"),
        ("Script", "res://scripts/room_picture.gd", "2_picture"),
        ("Script", "res://scripts/interactable.gd", "4_interact"),
        ("Script", "res://scripts/exit_area.gd", "5_exit"),
        ("Script", "res://scripts/surface_area.gd", "6_surface"),
        ("Script", "res://scripts/day_only.gd", "7_days"),
    ]
    for i, pic in enumerate(pictures):
        ext.append(("Texture2D", f"{res_dir}/{pic['name']}.png", f"{10 + i}_{pic['name']}"))
    L = ["[gd_scene format=3]", ""]
    for t, p, i in ext:
        L.append(f'[ext_resource type="{t}" path="{p}" id="{i}"]')
    L.append("")
    L += [f"; Generated by tools/placeholder_art ({room.name}). Edit the generator, not this file.",
          f'[node name="{room.name}" type="Node2D"]', "y_sort_enabled = true", 'script = ExtResource("1_script")',
          f"room_size = Vector2i({room.size[0]}, {room.size[1]})",
          f"room_yaw_degrees = {math.degrees(room.yaw):.1f}", f"depth_scale = {room.depth_scale:.4f}", f"floor_y = {room.offset[1]:.3f}"]
    for k, v in extra.items():
        L.append(f"{k} = {v}")
    # the room picture (floor, walls and furniture in one) and its depth
    L += ["", '[node name="Background" type="Sprite2D" parent="."]', "z_index = -10", "centered = false",
          'script = ExtResource("2_picture")', f'folder = "{res_dir}"', f"variants = {variants}", ""]
    # the lights: Godot 2D lights shaped by the light maps, over the art (which they don't change)
    cx, cy = room.size[0] / 2, room.size[1] / 2
    L += ['[node name="Sunlight" type="PointLight2D" parent="."]', f"position = Vector2({cx}, {cy})", "energy = 1.0",
          f"height = {LIGHTING['sun_height']}", ""]
    # each lamp: a Godot light at the lamp, with Pixel Art Lighter's Brightness and Height, its
    # reach (light_lamp<i>) centred on the room so it lines up
    L += ['[node name="Lamplight" type="Node2D" parent="."]', "visible = false", ""]
    for k, lt in enumerate(room.lights):
        lx, ly = room.scr(lt["p"])
        col = lt["color"] / 255.0
        L += [f'[node name="Lamp{k}" type="PointLight2D" parent="Lamplight"]', f"position = Vector2({lx:.1f}, {ly:.1f})",
              f"offset = Vector2({cx - lx:.1f}, {cy - ly:.1f})", f"color = Color({col[0]:.3f}, {col[1]:.3f}, {col[2]:.3f}, 1)",
              f"energy = {LIGHTING['brightness'] * lt['k']:.2f}", f"height = {LIGHTING['height']}", ""]
    for i, pic in enumerate(pictures):
        L += [f'[node name="{pic["name"]}" type="Sprite2D" parent="."]', "z_index = -8", f"position = Vector2({pic['pos'][0]}, {pic['pos'][1]})",
              f'texture = ExtResource("{10 + i}_{pic["name"]}")', "centered = false", "visible = false", ""]
    # what you bump into: furniture footprints (some only on some days) and walls
    for n in nodes:
        L += [f'[node name="{n["name"]}" type="Node2D" parent="."]', f"position = Vector2({n['anchor'][0]}, {n['anchor'][1]})"]
        if n["days"]:
            L += ['script = ExtResource("7_days")', f"days = Array[int]({list(n['days'])})"]
        L += ["", f'[node name="Footprint" type="StaticBody2D" parent="{n["name"]}"]', "",
              f'[node name="Shape" type="CollisionPolygon2D" parent="{n["name"]}/Footprint"]', f"polygon = {vecs(n['poly'])}", ""]
    L += ['[node name="Walls" type="StaticBody2D" parent="."]', ""]
    for k, run in enumerate(room.wall_runs(with_lintels=False)):
        L += [f'[node name="Wall{k}" type="CollisionPolygon2D" parent="Walls"]', f"polygon = {vecs(floor_poly(run['box']))}", ""]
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
    os.makedirs(os.path.dirname(scene_path), exist_ok=True)
    with open(scene_path, "w") as f:
        f.write("\n".join(L))
