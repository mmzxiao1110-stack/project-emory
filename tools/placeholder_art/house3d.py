"""Claire's house on the walk to school, drawn in real 3D perspective from many viewpoints
(the same way as the school, see school3d.py).

Run from the repo root:  python tools/placeholder_art/house3d.py   (street.py runs it too)
Writes assets/street/home_3d.png (a grid of frames) and home_3d.json.

A two-storey clapboard house with a gable roof, a chimney, a little porch on two columns
and a proper front door: six panels, a brass knob, kick plate and mail slot, glass panels
either side and a fanlight above. The front wall is 16 m from the camera (the fence line is
10 m), so the house slides by at about two thirds of the sidewalk's speed.
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from school3d import (Face, quad_xy, quad_zy, quad_xz, box_faces, write_sheet, hexc, pick, rgba,  # noqa: E402
                      hashf, tex_plain, tex_shrub, DC)

DH = 16.0                     # distance to the front wall
WALL_H = 5.2                  # two storeys
HW = 4.8                      # half the width of the house
DEPTH = 8.0
RIDGE = 7.4                   # height of the roof ridge
EAVE = 0.45                   # how far the roof overhangs

SIDING = hexc("a3b5b8")
SIDING_D = hexc("8aa0a5")
TRIM = hexc("f7f4ec")
SHUTTER = hexc("2f5e45")
SHUTTER_D = hexc("21473a")
GLASS = hexc("3f6c82")
GLASS_L = hexc("8fbad6")
CURTAIN = hexc("c47f8c")
BRICK = hexc("8f4f3a")
BRICK_D = hexc("74402f")
ROOF = hexc("3f4f4b")
ROOF_D = hexc("2f3d3a")
DOOR = hexc("7a2e2a")
DOOR_D = hexc("62241f")
DOOR_L = hexc("94403a")
BRASS = hexc("d8b45c")


def siding(x, y):
    c = pick((y % 0.3) < 0.06, SIDING_D, SIDING)
    c = pick(y < 0.45, pick(((np.floor(y / 0.15) + np.floor(x / 0.3 + (np.floor(y / 0.15) % 2) * 0.5)) % 7) == 0, BRICK_D, BRICK), c)
    c = pick((y >= 0.45) & (y < 0.55), TRIM, c)
    return c


def window(x, y, c, cx, y0, w, h, curtains=True, shutters=True):
    """A double-hung window centred at cx, from y0 to y0 + h, with shutters and a sill."""
    x0, x1 = cx - w / 2, cx + w / 2
    inside = (x >= x0) & (x < x1) & (y >= y0) & (y < y0 + h)
    lx, ly = x - x0, y - y0
    frame = (lx < 0.1) | (lx > w - 0.1) | (ly < 0.1) | (ly > h - 0.1) | (np.abs(ly - h / 2) < 0.06)
    mull = np.abs(lx - w / 2) < 0.04
    glass = pick(((lx + (h - ly) * 0.7) % 1.4) < 0.25, GLASS_L, GLASS)
    if curtains:
        glass = pick((lx < 0.28) | (lx > w - 0.28), CURTAIN, glass)
    c = pick(inside, pick(frame | mull, TRIM, glass), c)
    if shutters:
        for sx0 in (x0 - 0.5, x1 + 0.08):
            sh = (x >= sx0) & (x < sx0 + 0.42) & (y >= y0) & (y < y0 + h)
            slat = ((y - y0) % 0.16) < 0.05
            c = pick(sh, pick(slat, SHUTTER_D, SHUTTER), c)
    sill = (x >= x0 - 0.12) & (x < x1 + 0.12) & (y >= y0 - 0.12) & (y < y0)
    c = pick(sill, TRIM, c)
    head = (x >= x0 - 0.12) & (x < x1 + 0.12) & (y >= y0 + h) & (y < y0 + h + 0.12)
    return pick(head, TRIM, c)


def front_door(x, y, c):
    """Centred on x = 0: six-panel door, sidelights, fanlight, trim."""
    dw, dh, y0 = 1.0, 1.95, 0.55
    # surround: pilasters and a header
    surround = (np.abs(x) < 1.12) & (y >= y0) & (y < y0 + dh + 0.55)
    c = pick(surround, TRIM, c)
    # sidelights
    for sx in (-0.95, 0.65):
        sl = (x >= sx) & (x < sx + 0.3) & (y >= y0 + 0.35) & (y < y0 + dh - 0.05)
        pane = ((y - y0) % 0.42) < 0.05
        c = pick(sl, pick(pane, TRIM, pick(((x - sx + y) % 0.9) < 0.15, GLASS_L, GLASS)), c)
    # fanlight above the door
    fx, fy = x, y - (y0 + dh + 0.05)
    fan = (fy >= 0) & (fy < 0.38) & ((fx / 0.62) ** 2 + (fy / 0.38) ** 2 < 1)
    spoke = (np.abs(np.arctan2(fy, fx + 1e-6) * 4 / np.pi % 1 - 0.5) < 0.1) | ((fx / 0.62) ** 2 + (fy / 0.38) ** 2 > 0.75)
    c = pick(fan, pick(spoke, TRIM, GLASS), c)
    # the door
    d = (np.abs(x) < dw / 2) & (y >= y0) & (y < y0 + dh)
    lx, ly = x + dw / 2, y - y0
    col = DOOR
    # six raised panels: two small at the top, four tall below
    panels = [(0.1, 0.45, 1.55, 1.95), (0.55, 0.9, 1.55, 1.95), (0.1, 0.45, 0.85, 1.45), (0.55, 0.9, 0.85, 1.45),
              (0.1, 0.45, 0.2, 0.75), (0.55, 0.9, 0.2, 0.75)]
    pc = np.broadcast_to(col, x.shape + (3,)).copy()
    for (a0, a1, b0, b1) in panels:
        inp = (lx >= a0) & (lx < a1) & (ly >= b0) & (ly < b1)
        edge_l = inp & ((lx < a0 + 0.05) | (ly > b1 - 0.05))
        edge_d = inp & ((lx > a1 - 0.05) | (ly < b0 + 0.05))
        pc = pick(edge_l, DOOR_L, pick(edge_d, DOOR_D, pc))
    pc = pick((ly < 0.14), BRASS * 0.85, pc)                                        # kick plate
    pc = pick((np.abs(lx - 0.5) < 0.16) & (np.abs(ly - 1.5) < 0.03), BRASS, pc)        # mail slot
    pc = pick(((lx - 0.85) ** 2 + (ly - 1.0) ** 2) < 0.05 ** 2 * 1.8, BRASS, pc)      # knob
    pc = pick((np.abs(lx - 0.5) < 0.05) & (np.abs(ly - 1.78) < 0.08), BRASS, pc)      # knocker
    c = pick(d, pc, c)
    # porch lantern to the left of the door
    lan = (np.abs(x + 1.4) < 0.1) & (y > 2.05) & (y < 2.35)
    c = pick(lan, hexc("f6efd0"), c)
    c = pick((np.abs(x + 1.4) < 0.12) & (((y > 2.33) & (y < 2.4)) | ((y > 2.0) & (y < 2.06))), hexc("26292b"), c)
    return c


def tex_front(u, v):
    x, y = u - HW, v
    c = siding(x, y)
    # corner boards
    c = pick((u < 0.18) | (u > 2 * HW - 0.18), TRIM, c)
    # band between the floors
    c = pick((y > 2.95) & (y < 3.05), TRIM, c)
    for cx in (-3.2, 3.2):
        c = window(x, y, c, cx, 0.95, 1.4, 1.3)
        box_ = (np.abs(x - cx) < 0.8) & (y > 0.68) & (y < 0.86)     # flower boxes
        c = pick(box_, pick(hashf(np.floor(x * 9), np.floor(y * 9)) > 0.5, hexc("d9534f"), hexc("4f7340")), c)
    for cx in (-3.2, 0.0, 3.2):
        c = window(x, y, c, cx, 3.3, 1.0, 1.25)
    c = front_door(x, y, c)
    return rgba(c)


def tex_side(u, v):
    """Side walls: siding up to the eaves, then the triangular gable end."""
    z, y = u, v
    gable = WALL_H + (RIDGE - WALL_H) * (1 - np.abs(z - DEPTH / 2) / (DEPTH / 2))
    inside = y < gable
    c = siding(z, y)
    c = pick((z < 0.18) | (z > DEPTH - 0.18), TRIM, c)
    c = window(z, y, c, DEPTH / 2, 0.95, 1.1, 1.3, shutters=False)
    c = window(z, y, c, DEPTH / 2, 3.3, 1.0, 1.25, shutters=False)
    vent = (np.abs(z - DEPTH / 2) < 0.3) & (y > 5.7) & (y < 6.4)
    c = pick(vent, pick((y % 0.12) < 0.05, hexc("8f897c"), TRIM), c)
    c = pick(np.abs(y - gable) < 0.12, TRIM, c)
    return rgba(c, inside.astype(float))


def tex_roof(u, v):
    row = np.floor(v / 0.32)
    tab = np.floor(u / 0.45 + (row % 2) * 0.5)
    n = hashf(tab, row)
    c = pick((v % 0.32) < 0.07, ROOF_D, pick(n > 0.8, ROOF * 1.08, pick(n < 0.15, ROOF_D * 1.05, ROOF)))
    c = pick(v < 0.14, TRIM, c)      # gutter along the eave
    return rgba(c)


def tex_brick(u, v):
    row = np.floor(v / 0.12)
    c = pick(((np.floor(u / 0.25 + (row % 2) * 0.5) + row) % 5) == 0, BRICK_D, BRICK)
    return rgba(pick((v % 0.12) < 0.025, hexc("b8a89a"), c))


def tex_pediment(u, v):
    """The triangle over the porch."""
    w = 5.0
    inside = v < 0.9 * (1 - np.abs(u - w / 2) / (w / 2))
    c = pick(v < 0.12, TRIM, pick(np.abs(v - 0.9 * (1 - np.abs(u - w / 2) / (w / 2))) < 0.1, TRIM, SIDING))
    return rgba(c, inside.astype(float))


def house_faces():
    faces = []
    z0, z1 = DH, DH + DEPTH
    faces.append(quad_xy(-HW, HW, 0, WALL_H, z0, lambda u, v: tex_front(u, v), 1.0))
    faces.append(quad_zy(-HW, z0, z1, 0, RIDGE, lambda u, v: tex_side(DEPTH - u, v), 0.8, -1))
    faces.append(quad_zy(HW, z0, z1, 0, RIDGE, lambda u, v: tex_side(u, v), 0.9, 1))
    # the roof: the slope toward the street (and the far one, seen from below at the sides)
    rise, run = RIDGE - WALL_H, DEPTH / 2 + EAVE
    slope_len = np.hypot(rise, run)
    n_front = (0, run / slope_len, -rise / slope_len)
    faces.append(Face((-HW - EAVE, WALL_H - 0.08, z0 - EAVE), (2 * HW + 2 * EAVE, 0, 0), (0, rise, run), tex_roof, 1.0, normal=n_front))
    faces.append(Face((-HW - EAVE, WALL_H - 0.08, z0 - EAVE), (2 * HW + 2 * EAVE, 0, 0), (0, 0, 2 * EAVE * 0 + EAVE), tex_plain(hexc("4a4650")), 0.6,
                      normal=(0, -1, 0)))                                                   # underside of the eave
    for sx, nx in ((-HW - EAVE, -1), (HW + EAVE, 1)):                                    # the roof's gable edges
        faces.append(Face((sx, WALL_H - 0.08, z0 - EAVE), (0, 0, run), (0, rise, 0), lambda u, v: rgba(np.broadcast_to(TRIM, u.shape + (3,)), (np.abs(v - u * rise / run) < 0.22).astype(float)),
                          0.85, normal=(nx, 0, 0)))
    # chimney on the right, poking through the roof
    faces += box_faces(2.9, 3.7, 5.0, 8.0, z0 + 3.6, z0 + 4.4, tex_brick)
    faces += box_faces(2.8, 3.8, 8.0, 8.15, z0 + 3.5, z0 + 4.5, tex_plain(hexc("6f6a64")))
    # porch: floor, steps, two columns, a flat roof with a triangle on the front
    faces += box_faces(-2.3, 2.3, 0, 0.5, z0 - 2.4, z0, tex_plain(hexc("b4b3ad")), shades=(0.8, 0.75, 0.8, 1.0, 0.5))
    faces += box_faces(-1.2, 1.2, 0, 0.33, z0 - 2.8, z0 - 2.4, tex_plain(hexc("a9a8a2")), shades=(0.8, 0.75, 0.8, 1.0, 0.5))
    faces += box_faces(-1.2, 1.2, 0, 0.17, z0 - 3.2, z0 - 2.8, tex_plain(hexc("a9a8a2")), shades=(0.8, 0.75, 0.8, 1.0, 0.5))
    for cx in (-2.15, 1.9):
        faces += box_faces(cx, cx + 0.25, 0.5, 2.95, z0 - 2.3, z0 - 2.05, tex_plain(TRIM, False))
    faces += box_faces(-2.5, 2.5, 2.95, 3.2, z0 - 2.5, z0, tex_plain(TRIM, False), shades=(1.0, 0.85, 0.9, 0.95, 0.55))
    faces.append(quad_xy(-2.5, 2.5, 3.2, 4.1, z0 - 2.5, tex_pediment, 1.0))
    faces.append(Face((-2.5, 3.2, z0 - 2.5), (5.0, 0, 0), (0, 0.9, 2.5), tex_roof, 0.95, normal=(0, 0.94, -0.34)))
    # railings on either side of the porch
    for (a0, a1) in ((-2.3, -1.25), (1.25, 2.3)):
        faces += box_faces(a0, a1, 1.2, 1.32, z0 - 2.3, z0 - 2.2, tex_plain(TRIM, False))
        for k in range(int((a1 - a0) / 0.22)):
            bx = a0 + 0.08 + k * 0.22
            faces += box_faces(bx, bx + 0.06, 0.5, 1.2, z0 - 2.27, z0 - 2.21, tex_plain(TRIM, False))
    # bushes along the front and a low hedge at each side of the lot
    for (a0, a1) in ((-4.6, -2.4), (2.4, 4.6)):
        faces.append(quad_xy(a0, a1, 0, 0.9, z0 - 0.5, tex_shrub, 1.0))
    return faces


def main():
    write_sheet("home_3d", house_faces(), DH, -280, 64, 4, DC, DH - 3.2, 0.62)


if __name__ == "__main__":
    main()
