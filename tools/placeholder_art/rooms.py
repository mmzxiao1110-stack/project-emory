"""The angled rooms of Chapter 1: bedroom, downstairs, classroom and garden.

Run from the repo root:  python tools/placeholder_art/rooms.py [room ...]
Each room writes its art to assets/rooms/<room>/ and its scene to scenes/rooms/<room>.tscn.
The scene's logic lives in scripts/rooms/<room>.gd (hand written, not generated).

Days: props and overlays can be limited to some days (days=[2]) to make the small
differences between days. Overlays marked visible=False are shown by the room script
when something happens (like hanging Claire's painting).
"""
import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from iso import Room, Face, box, solid, same, hexc, h2, next_ident, ROOT  # noqa: E402
import kit  # noqa: E402
from kit import C  # noqa: E402
import billboards as bb  # noqa: E402

ART = os.path.join(ROOT, "assets", "rooms")
SCENES = os.path.join(ROOT, "scenes", "rooms")


def build(room, extra=None):
    art = os.path.join(ART, room.name)
    room.build(art, os.path.join(SCENES, f"{room.name}.tscn"), f"res://scripts/rooms/{room.name}.gd", extra=extra)
    print("built", room.name, room.size)


def wall_face(x0, x1, y0, y1, z=0.15, tex=None):
    """A flat picture on the back wall, slightly in front of it, as its own face."""
    return [Face((x0, y1, z), (x1 - x0, 0, 0), (0, -(y1 - y0), 0), tex, 0.97, (0, 0, 1), next_ident())]


def side_face(z0, z1, y0, y1, x, tex, normal=1):
    """A flat picture on a side wall (normal +1 = left wall facing +x, -1 = right wall)."""
    if normal > 0:
        return [Face((x + 0.15, y1, z1), (0, 0, -(z1 - z0)), (0, -(y1 - y0), 0), tex, 0.86, (1, 0, 0), next_ident())]
    return [Face((x - 0.15, y1, z0), (0, 0, z1 - z0), (0, -(y1 - y0), 0), tex, 0.86, (-1, 0, 0), next_ident())]


def child_painting(subject):
    """Claire's painting from school, taped to the wall. Wobbly child brushwork."""
    def f(u, v, p):
        x, y = u, v  # v from the top
        if x < 1 or x > 15 or y < 1 or y > 11:
            return hexc("f2efe6") if not ((x < 2.5 or x > 13.5) and (y < 2.5 or y > 9.5)) else hexc("e3d7a8")  # paper + tape
        if subject == "garden":
            if y < 4:
                return hexc("9cc6e0") if not ((x - 12) ** 2 + (y - 2.5) ** 2 < 3) else hexc("f2c94c")
            if y > 8.5:
                return hexc("6fa34a")
            if int(x) % 4 == 1 and y > 5:
                return [hexc("d9534f"), hexc("f2c94c"), hexc("e58fb0")][int(x) % 3] if y < 7 else hexc("4f8a3a")
            return hexc("6fa34a") if y > 7.5 else hexc("f2efe6")
        if subject == "mom":
            if 3 < x < 13 and 7 < y < 10:
                return hexc("26222b")  # piano
            if 4 < x < 7 and 3 < y < 8:
                return hexc("e58fb0") if y > 5 else hexc("e8c8a0")  # mom
            if 4 < x < 7 and 2 < y <= 3.2:
                return hexc("6b4a3a")
            if (int(x * 2) + int(y)) % 7 == 0 and y < 6 and x > 8:
                return hexc("26222b")  # music notes
            return hexc("f2efe6")
        # house
        if 4 < x < 12 and 5 < y < 10:
            if 7 < x < 9 and y > 7:
                return hexc("8a5a3a")
            return hexc("e3c06a")
        if 3 < x < 13 and 2.5 < y <= 5 and abs(x - 8) < (y - 2) * 1.8:
            return hexc("c4524a")
        return hexc("9cc6e0") if y < 9.5 else hexc("6fa34a")
    return f


# =========================================================================== bedroom
def bedroom():
    r = Room("bedroom", 160, 92, H=46, yaw=20)
    H = r.H
    r.floor(0, 160, 0, 92, kit.with_rug(kit.carpet(), (8, 30, 76, 88), "braided"), "carpet")
    paper = kit.wallpaper(H)
    r.back_tex = kit.wall(H, paper, [kit.d_window(66, 34, 13, 24), kit.d_frame(26, 26, 20, 16, "monet")])
    r.side_tex = paper
    r.front_gaps = [(8, 30)]
    r.windows = [dict(wall="back", a0=66, a1=100, y0=13, y1=37)]
    r.sun = np.array([-0.30, -0.62, 0.72])

    f, fp = kit.wardrobe(0, 2)
    r.prop("closet", f, fp)
    f, fp = kit.drawers(0, 34)
    r.prop("cabinet", f + kit.lamp_on(3, 36, 14) +
           box(13, 18, 14, 20, 38, 39, lambda k: solid(C["gold"])), fp)  # small framed photo
    f, fp = kit.bed(130, 0)
    r.prop("bed", f, fp)
    # Claire's painting, hung on day 3 (one of three, chosen at school)
    for subject in ("garden", "mom", "house"):
        r.overlay(f"kid_painting_{subject}", wall_face(110, 126, 20, 32, tex=child_painting(subject)), visible=False)

    r.interact("closet", 0, 30, 10, 22)
    r.interact("cabinet", 0, 26, 40, 52)
    r.interact("bed", 120, 160, 10, 66)
    r.interact("monet", 22, 56, 0, 8)
    r.interact("window", 62, 104, 0, 10)
    r.interact("wall_spot", 106, 130, 0, 8)
    r.exit("door", 8, 30, 86, 92)
    r.spawn("bed", 124, 34, "down")
    r.spawn("door", 19, 80, "up")
    r.marker("sleep", 145, 12)
    build(r, {"room_id": '"bedroom"', "default_surface": '"carpet"'})


# =========================================================================== downstairs
def downstairs():
    W, D, H = 300, 190, 46
    r = Room("downstairs", W, D, H=H, yaw=-20)
    r.margin = 8
    wood = kit.wood_floor()
    r.floor(0, 70, 0, 100, wood, "wood")
    r.floor(70, 180, 0, 100, kit.with_rug(wood, (88, 162, 26, 62), "persian"), "wood")
    r.floor(180, 300, 0, 100, kit.with_rug(wood, (196, 290, 56, 92), "persian"), "wood")
    r.floor(0, 140, 100, 190, kit.checker("tile_a", "tile_b", 8), "tile")
    r.floor(140, 210, 100, 190, kit.checker("white", "tile_d", 5), "tile")
    r.floor(210, 300, 100, 190, kit.with_rug(wood, (284, 300, 132, 158), "mat"), "wood")
    # rugs are carpet underfoot
    r.spots.append(dict(kind="surface", name="carpet", rect=(88, 162, 26, 62)))
    r.spots.append(dict(kind="surface", name="carpet", rect=(196, 290, 56, 92)))

    paper = kit.wallpaper(H, "wall_g", "stripe_g", "flower", "leaf")
    r.back_tex = kit.wall(H, paper, [
        kit.d_frame(14, 18, 22, 14, "family"),
        kit.d_frame(104, 22, 26, 12, "landscape"),
        kit.d_window(140, 30, 14, 22, "curtain_y"),
        kit.d_window(214, 34, 14, 22),
        kit.d_frame(262, 20, 22, 14, "flowers"),
    ])
    r.side_tex = kit.wall(H, kit.wallpaper(H, "wall_y", "stripe_y", "flower", "leaf"), [
        kit.d_window(28, 26, 14, 20),
        kit.d_door(132, 24, 34),
        kit.d_hooks(162, 20, 20),
        kit.d_rect(126, 3, 18, 5, "cream", "cream_lo"),
    ], along="z")
    r.side_gaps = [(150, 172)]  # back door to the garden, in the cut-away left wall
    r.windows = [dict(wall="back", a0=140, a1=170, y0=14, y1=36), dict(wall="back", a0=214, a1=248, y0=14, y1=36)]
    r.sun = np.array([0.25, -0.6, 0.75])
    r.partition(0, 100, 300, 100, gaps=[(40, 62), (226, 262)])
    r.partition(70, 0, 70, 100, gaps=[(40, 72)])
    r.partition(180, 0, 180, 100, gaps=[(35, 70)])
    r.partition(140, 100, 140, 190)
    r.partition(210, 100, 210, 190, gaps=[(118, 145)])

    # hall + stairs
    f, fp = kit.stairs(8, 92, w=26, steps=9, depth=9, rise=5.0)
    r.prop("stairs", f, fp, shadow=False)
    f, fp = kit.bookshelf(40, 2, w=24)
    r.prop("bookshelf", f + box(44, 48, 34, 36, 4, 7, same(solid(hexc("e8d2b8")))), fp)   # seashell on top
    # living room
    f, fp = kit.tv_console(100, 3)
    r.prop("tv", f, fp)
    f, fp = kit.sofa(92, 70, facing="back")
    r.prop("sofa", f, fp)
    f, fp = kit.table(104, 40, 22, 10, h=9, top="wood_hi", legs="wood_lo")
    r.prop("coffee_table", f, fp)
    f, fp = kit.armchair(150, 30)
    r.prop("armchair", f, fp)
    f, fp = kit.table(142, 66, 10, 10, h=14, top="wood_hi", legs="wood_lo")
    r.prop("side_table", f + box(144, 150, 14, 18, 68, 72, lambda k: solid(hexc("c9a24e") if k == "top" else hexc("9b7a34"))), fp)  # music box
    r.billboard("floor_lamp", bb.floor_lamp(), 82, 8, footprint=(78, 86, 4, 12))
    # piano room
    f, fp = kit.grand_piano(214, 12)
    r.prop("piano", f, fp)
    f, fp = kit.piano_bench(196, 23, w=8, d=16)
    r.prop("piano_bench", f, fp)
    r.billboard("plant", bb.potted_plant(), 290, 10, footprint=(284, 296, 4, 14), days=[1, 3])
    r.billboard("plant_moved", bb.potted_plant(), 172, 10, footprint=(166, 178, 4, 14), days=[2])
    # kitchen
    f, fp = kit.counter(4, 102, 36, sink=True)
    r.prop("sink", f, fp)
    f, fp = kit.counter(64, 102, 20, stove=True)
    r.prop("stove", f, fp)
    f, fp = kit.fridge(88, 101)
    r.prop("fridge", f, fp)
    f, fp = kit.counter(106, 102, 32)
    r.prop("counter", f + box(110, 116, 18, 24, 104, 109, lambda k: solid(hexc("c4524a") if k != "top" else hexc("d9675f"))), fp)  # bread tin
    f, fp = kit.table(40, 140, 40, 22, h=16)
    r.prop("table", f, fp)
    f, fp = kit.chair(46, 130, "back")
    r.prop("chair_back_left", f, fp)
    f, fp = kit.chair(66, 130, "back")
    r.prop("chair_back_right", f, fp)
    f, fp = kit.chair(46, 164, "front")
    r.prop("chair_front_left", f, fp, days=[1, 3])
    f, fp = kit.chair(66, 164, "front")
    r.prop("chair_front_right", f, fp)
    f, fp = kit.chair(46, 166, "left")
    r.prop("chair_front_left_turned", f, fp, days=[2])   # a chair left at a slightly different angle
    # bathroom
    f, fp = kit.toilet(150, 102)
    r.prop("toilet", f, fp)
    f, fp = kit.pedestal_sink(178, 102)
    r.prop("bath_sink", f, fp)
    f, fp = kit.bathtub(146, 168, w=44, d=18)
    r.prop("tub", f, fp)
    # entry
    f, fp = kit.table(218, 104, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("phone_table", f + box(221, 227, 16, 19, 106, 111, lambda k: solid(hexc("26222b") if k != "top" else hexc("3a3442"))), fp)
    f, fp = kit.drawers(268, 176, w=22, d=8, h=10, base="pine")
    r.prop("shoe_bench", f, fp)
    r.billboard("coat_rack", bb.coat_rack(), 292, 112, footprint=(288, 296, 108, 116))
    r.billboard("umbrellas", bb.umbrella_stand(), 290, 124, footprint=(287, 293, 121, 127))

    # day-to-day differences on the walls
    clock = lambda hands: (lambda u, v, p: kit.d_clock(0, 0, 5, hands)[4](u, 10 - v))
    r.overlay("clock_d1", wall_face(50, 60, 30, 40, tex=clock(True)), days=[1])
    r.overlay("clock_d2", wall_face(54, 64, 30, 40, tex=clock(True)), days=[2])
    r.overlay("clock_d3", wall_face(50, 60, 30, 40, tex=clock(False)), days=[3])
    r.overlay("extra_door_d3", wall_face(116, 136, 0, 34, tex=lambda u, v, p: kit.d_door(0, 20, 34)[4](u, 34 - v)), days=[3])

    # interactions
    r.interact("stairs", 8, 36, 88, 100)
    r.interact("bookshelf", 38, 66, 6, 18)
    r.interact("tv", 98, 132, 12, 30)
    r.interact("sofa", 88, 142, 82, 98)
    r.interact("armchair", 146, 174, 46, 60)
    r.interact("music_box", 138, 156, 60, 82)
    r.interact("family_photo", 8, 38, 0, 10)
    r.interact("clock", 44, 70, 0, 8)
    r.interact("extra_door", 112, 140, 0, 8)
    r.interact("piano", 188, 280, 6, 60)
    r.interact("plant", 280, 300, 6, 20)
    r.interact("sink", 4, 40, 112, 124)
    r.interact("stove", 62, 86, 112, 124)
    r.interact("fridge", 86, 106, 112, 124)
    r.interact("counter", 106, 138, 112, 124)
    r.interact("table", 36, 84, 126, 176)
    r.interact("toilet", 146, 164, 114, 128)
    r.interact("bath_sink", 174, 192, 110, 124)
    r.interact("tub", 146, 192, 158, 170)
    r.interact("phone", 214, 236, 112, 124)
    r.interact("coats", 284, 300, 104, 128)
    r.interact("shoes", 264, 292, 166, 178)
    r.exit("front_door", 292, 300, 132, 156)
    r.exit("back_door", 0, 6, 150, 172)
    r.exit("stairs_up", 8, 36, 92, 97)
    r.spawn("stairs", 21, 96, "down")
    r.spawn("front_door", 282, 144, "left")
    r.spawn("back_door", 14, 161, "right")
    r.marker("marie_stove", 74, 120)
    r.marker("marie_table", 76, 136)
    r.marker("anna_table", 52, 136)
    r.marker("claire_table", 52, 172)
    r.marker("claire_tv", 115, 34)
    r.marker("marie_piano", 200, 31)
    r.marker("claire_listen", 194, 70)
    r.marker("marie_door", 270, 140)
    build(r, {"room_id": '"downstairs"', "default_surface": '"wood"'})


# =========================================================================== classroom
def classroom():
    W, D, H = 220, 150, 50
    r = Room("classroom", W, D, H=H, yaw=20)
    r.floor(0, W, 0, D, kit.linoleum(), "tile")
    paper = kit.wallpaper(H, "wall_b", "stripe_b", "wall_b", "wall_b")
    lines = [(4, 4, 30), (4, 8, 22), (4, 12, 26), (40, 4, 14), (40, 8, 20), (60, 14, 18)]
    r.back_tex = kit.wall(H, paper, [
        kit.d_flag(18, 26), kit.d_alphabet(40, 140, 43), kit.d_clock(166, 30, 5),
        kit.d_chalkboard(60, 90, 16, 24, lines), kit.d_rect(160, 12, 14, 10, "cream", "gold_lo"),
    ])
    r.side_tex = kit.wall(H, paper, [kit.d_window(22, 30, 14, 24), kit.d_window(72, 30, 14, 24), kit.d_hooks(112, 30, 20)], along="z")
    r.windows = [dict(wall="left", a0=22, a1=52, y0=14, y1=38), dict(wall="left", a0=72, a1=102, y0=14, y1=38)]
    r.sun = np.array([0.62, -0.62, 0.35])
    r.front_gaps = [(180, 205)]
    f, fp = kit.table(85, 50, 40, 14, h=18, top="desk_top", legs="wood_lo")
    r.prop("teacher_desk", f + box(88, 96, 18, 21, 54, 60, lambda k: solid(hexc("8f3f3a") if k != "top" else hexc("a5544a"))), fp)
    r.billboard("apple", bb.apple(), 112, 56)
    f, fp = kit.bookshelf(186, 2, w=26)
    r.prop("bookshelf", f, fp)
    r.billboard("globe", bb.globe(), 200, 18, footprint=(195, 205, 14, 20))
    f, fp = kit.drawers(2, 112, w=10, d=30, h=16, base="pine")
    r.prop("cubbies", f, fp)
    desks = {}
    for row, z in enumerate((68, 92, 116)):
        for col_, x in enumerate((30, 70, 110, 150)):
            name = f"desk_{row}_{col_}"
            f, fp = kit.school_desk(x, z)
            r.prop(name, f, fp)
            desks[name] = (x, z)
            r.marker(f"seat_{row}_{col_}", x + 7, z + 15)
    # day 3: the chalkboard has been written on in a way that doesn't quite make sense
    scramble = [(4, 4, 8), (16, 4, 6), (26, 4, 12), (4, 9, 30), (8, 14, 4), (20, 14, 26), (52, 6, 14)]
    r.overlay("chalk_d3", wall_face(62, 148, 18, 38, tex=lambda u, v, p: kit.d_chalkboard(0, 86, 0, 20, scramble)[4](u, 20 - v)), days=[3])
    r.overlay("clock_d3", wall_face(166, 176, 30, 40, tex=lambda u, v, p: kit.d_clock(0, 0, 5, False)[4](u, 10 - v)), days=[3])

    r.interact("chalkboard", 58, 152, 0, 10)
    r.interact("teacher", 80, 130, 40, 50)
    r.interact("teacher_desk", 80, 130, 64, 68)
    r.interact("window", 0, 8, 20, 104)
    r.interact("bookshelf", 182, 214, 10, 20)
    r.interact("cubbies", 12, 20, 112, 142)
    r.interact("flag", 14, 38, 0, 8)
    r.interact("clock", 160, 180, 0, 8)
    r.interact("claire_desk", 66, 88, 98, 112)
    r.interact("emory", 146, 168, 122, 136)
    for row, z in enumerate((68, 92, 116)):
        for col_, x in enumerate((30, 70, 110, 150)):
            if (row, col_) not in ((1, 1), (2, 3)):
                r.interact(f"kid_{row}_{col_}", x - 4, x + 18, z + 10, z + 20)
    r.exit("door", 180, 205, 144, 150)
    r.spawn("door", 192, 140, "up")
    r.spawn("desk", 77, 107, "up")
    r.marker("teacher", 105, 44)
    r.marker("front", 104, 62)
    r.marker("emory_seat", 157, 131)
    build(r, {"room_id": '"classroom"', "default_surface": '"tile"'})


# =========================================================================== garden
def siding(H):
    def f(u, v, p):
        if v > H - 4:
            return hexc("8a8478") if v < H - 1 else hexc("6f6a60")  # foundation
        return hexc("dcd3bd") if int(v) % 4 else hexc("bfb59c")
    return f


def picket(Hs):
    def f(u, v, p):
        a = p[2]
        if v > Hs - 3:
            return hexc("d9d3c2")
        if int(a) % 6 in (0, 5):
            return None if v < 3 else hexc("b9b2a0")
        return hexc("f2efe6") if int(a) % 6 in (1, 2) else hexc("e0dccf")
    return f


def flower_bed(base):
    cols = [hexc("d9534f"), hexc("f2c94c"), hexc("e58fb0"), hexc("f2efe6")]

    def f(u, v, p):
        x, z = p[0], p[2]
        if 6 <= z < 16 and (x < 24 or 52 <= x < 196):
            r = h2(x, z)
            if r < 0.22:
                return cols[int(h2(z, x) * 4)]
            if r < 0.55:
                return hexc("4f7340")
            return C["dirt"]
        if 26 <= x < 50 and z < 60:
            return hexc("b8b2a4") if (int(z) % 6) else hexc("9a9486")  # stone path from the back door
        return base(u, v, p)
    return f


def garden():
    W, D, H = 200, 130, 46
    r = Room("garden", W, D, H=H, yaw=20)
    r.side_h = 20
    r.floor(0, W, 0, D, flower_bed(kit.grass()), "grass")
    r.back_tex = kit.wall(H, siding(H), [kit.d_door(28, 22, 34, color="pine"), kit.d_window(80, 30, 16, 20), kit.d_window(150, 26, 16, 20, "curtain_y")])
    r.side_tex = picket(20)
    r.side_gaps = [(52, 76)]   # side gate to the street
    r.sun = np.array([0.3, -0.75, 0.55])
    r.light_strength = 0.0
    r.billboard("tree", bb.tree(), 160, 52, footprint=(156, 164, 48, 56))
    r.billboard("clothesline", bb.clothesline(), 70, 32, footprint=None)
    r.billboard("swing_set", bb.swing_set(), 110, 104, footprint=(86, 134, 100, 106))
    r.billboard("bird_bath", bb.bird_bath(), 40, 96, footprint=(35, 45, 92, 100))
    r.billboard("bush_a", bb.bush(24, 14, "e58fb0"), 14, 120)
    r.billboard("bush_b", bb.bush(20, 12), 186, 22)
    sand = lambda k: (lambda u, v, p: hexc("e3cf98") if (k == "top" and 2 < u < 20 and 2 < v < 16) else hexc("a5763f"))
    r.prop("sandbox", box(150, 172, 0, 4, 96, 114, sand), (150, 172, 96, 114))
    r.interact("back_door", 26, 52, 0, 10)
    r.interact("tree", 150, 170, 44, 62)
    r.interact("swing", 86, 134, 92, 102)
    r.interact("sandbox", 146, 176, 90, 118)
    r.interact("flowers", 52, 196, 14, 22)
    r.interact("bird_bath", 32, 48, 86, 104)
    r.interact("clothes", 40, 110, 26, 40)
    r.exit("back_door_exit", 28, 50, 0, 4)
    r.spawn("back_door", 38, 12, "down")
    r.spawn("gate", 190, 64, "left")
    r.marker("anna", 100, 70)
    r.marker("anna_gate", 180, 70)
    build(r, {"room_id": '"garden"', "default_surface": '"grass"'})


ROOMS = {"bedroom": bedroom, "downstairs": downstairs, "classroom": classroom, "garden": garden}

if __name__ == "__main__":
    for name in (sys.argv[1:] or ROOMS):
        ROOMS[name]()
