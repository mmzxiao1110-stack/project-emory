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
    """The ground floor, seen exactly like the bedroom: the same camera, a full back wall, a
    full wall on the left of every room, and a low edge at the front. The rooms sit side by
    side, each reaching from the back wall to the front, so no wall ever hides Claire.

        +----------------+------+---------------+-------------+------+------+
        | KITCHEN        | HALL | LIVING ROOM   | PIANO ROOM  | FRONT| BATH |
        | stairs come    |      |               |             | HALL | ROOM |
        | down here      |  (a  |               |             |      |      |
        | back door      | door |               |             |      |      |
        | DINING         | that |               |             |      |      |
        |                | goes |               |             |      |      |
        |                | no-  |               |             |      |      |
        |                | where|               |             |      |      |
        |               door   door           door          door  door      |
        +----------------+------+---------------+-------------+-front+------+
                                                                  door

    It doesn't quite make sense, on purpose: the stairs come down into the kitchen, the front
    door is only reached through the living room and the piano room, the hall has a locked door
    to Daddy's study that doesn't lead anywhere, and the hall just stops.

    A solid wall hides whatever stands just to its left (as it would), so the doorways are at
    the front end of each wall and the things you use stand away from each room's right side.
    """
    W, D, H, T = 500, 150, 46, 5
    r = Room("downstairs", W, D, H=H, yaw=20)
    r.margin = 8
    wood = kit.wood_floor()
    # ---- floors
    r.floor(0, 140, 0, 80, kit.checker("tile_a", "tile_b", 8), "tile")
    r.floor(0, 140, 80, 150, kit.with_rug(wood, (44, 100, 86, 138), "braided"), "wood")
    r.floor(140, 180, 0, 150, kit.with_rug(wood, (148, 172, 10, 132), "persian"), "wood")
    r.floor(180, 300, 0, 150, kit.with_rug(wood, (204, 266, 42, 76), "persian"), "wood")
    r.floor(300, 400, 0, 150, kit.with_rug(wood, (318, 392, 64, 108), "persian"), "wood")
    r.floor(400, 450, 0, 150, kit.with_rug(kit.checker("tile_c", "tile_b", 10), (412, 438, 136, 150), "mat"), "tile")
    r.floor(450, 500, 0, 150, kit.checker("white", "tile_d", 5), "tile")
    for rect in ((44, 100, 86, 138), (148, 172, 10, 132), (204, 266, 42, 76), (318, 392, 64, 108)):
        r.spots.append(dict(kind="surface", name="carpet", rect=rect))

    # ---- wallpapers
    kitchen_p = kit.wallpaper(H, "wall_y", "stripe_y", "flower", "leaf")
    hall_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "leaf")
    living_p = kit.wallpaper(H)
    piano_p = kit.wallpaper(H, "wall_b", "stripe_b", "flower", "wall_b")
    foyer_p = kit.wallpaper(H, "wall_g", "stripe_g", "flower", "leaf")
    bath_p = kit.wallpaper(H, "white", "white_lo", "tile_d", "white")
    clock = lambda hands: (lambda u, v, p: kit.d_clock(0, 0, 5, hands)[4](u, 10 - v))

    # ---- the outside: full walls at the back and on the left, a low edge at the front and right
    r.wall_x(0, -T, 140, kit.wall(H, kitchen_p, [kit.d_window(40, 22, 22, 18)]), thick=(T, 0), interior=False)
    r.wall_x(0, 140, 180, kit.wall(H, hall_p, []), thick=(T, 0), interior=False)
    r.wall_x(0, 180, 300, kit.wall(H, living_p, [kit.d_frame(216, 22, 26, 12, "landscape"), kit.d_window(262, 10, 14, 22)]), thick=(T, 0), interior=False)
    r.wall_x(0, 300, 400, kit.wall(H, piano_p, [kit.d_window(318, 14, 14, 22, "curtain_y"), kit.d_frame(362, 22, 20, 14, "flowers")]), thick=(T, 0), interior=False)
    r.wall_x(0, 400, 450, kit.wall(H, foyer_p, []), thick=(T, 0), interior=False)
    r.wall_x(0, 450, W + T, kit.wall(H, bath_p, [kit.d_mirror(468, 12, 22, 14)]), thick=(T, 0), interior=False)
    r.wall_z(0, 0, D + T, kit.wall(H, kitchen_p, [kit.d_hooks(62, 20, 20), kit.d_door(80, 24, 34, color="pine"),
                                                  kit.d_window(112, 14, 16, 20)], along="z"), thick=(T, 0), interior=False)
    r.wall_x(D, -T, W + T, None, h=r.ledge, gaps=[(410, 440)], thick=(0, T), interior=False)
    r.wall_z(W, -T, D + T, None, h=r.ledge, thick=(0, T), interior=False)

    # ---- inside walls, each with a doorway (and its door standing open against the wall)
    r.wall_z(140, 0, D, kit.wall(H, hall_p, [kit.d_frame(14, 22, 18, 14, "landscape"), kit.d_door(48, 22, 34),
                                             kit.d_mirror(86, 14, 18, 18)], along="z"), gaps=[(124, 148)])
    r.door_leaf("door_kitchen", 140, 100, 122)
    r.wall_z(180, 0, D, kit.wall(H, living_p, [kit.d_frame(60, 20, 18, 14, "family")], along="z"), gaps=[(124, 148)])
    r.door_leaf("door_hall", 180, 100, 122)
    r.wall_z(300, 0, D, kit.wall(H, piano_p, [], along="z"), gaps=[(124, 148)])
    r.door_leaf("door_living", 300, 100, 122)
    r.wall_z(400, 0, D, kit.wall(H, foyer_p, [kit.d_frame(40, 14, 22, 12, "family")], along="z"), gaps=[(124, 148)])
    r.door_leaf("door_piano", 400, 100, 122, color="pine")
    r.wall_z(450, 0, D, kit.wall(H, bath_p, [], along="z"), gaps=[(124, 148)])
    r.door_leaf("door_foyer", 450, 100, 122, color="pine")
    r.windows = [dict(wall="back", a0=46, a1=84, y0=22, y1=46), dict(wall="back", a0=246, a1=272, y0=14, y1=40),
                 dict(wall="back", a0=318, a1=348, y0=14, y1=40), dict(wall="left", a0=112, a1=142, y0=16, y1=40)]
    r.sun = np.array([0.35, -0.6, 0.72])

    # ---- kitchen and dining room: the stairs come down here
    f, fp = kit.stairs(4, 62, w=24, steps=7, depth=8, rise=6.3)
    r.prop("stairs", f, fp, shadow=False)
    f, fp = kit.counter(36, 2, 34, sink=True)
    r.prop("sink", f, fp)
    f, fp = kit.counter(70, 2, 20, stove=True)
    r.prop("stove", f, fp)
    f, fp = kit.fridge(92, 1)
    r.prop("fridge", f, fp)
    f, fp = kit.counter(108, 2, 16)
    r.prop("counter", f + box(112, 118, 18, 24, 4, 9, lambda k: solid(hexc("c4524a") if k != "top" else hexc("d9675f"))), fp)  # bread tin
    f, fp = kit.table(50, 100, 44, 22, h=16)
    r.prop("table", f, fp)
    f, fp = kit.chair(56, 90, "back")
    r.prop("chair_back_left", f, fp)
    f, fp = kit.chair(76, 90, "back")
    r.prop("chair_back_right", f, fp)
    f, fp = kit.chair(56, 124, "front")
    r.prop("chair_front_left", f, fp, days=[1, 3])
    f, fp = kit.chair(76, 124, "front")
    r.prop("chair_front_right", f, fp)
    f, fp = kit.chair(56, 126, "left")
    r.prop("chair_front_left_turned", f, fp, days=[2])   # a chair left at a slightly different angle
    f, fp = kit.drawers(2, 112, w=10, d=28, h=20)
    r.prop("sideboard", f + box(4, 9, 20, 27, 122, 128, lambda k: solid(hexc("e8e2d0") if k == "top" else hexc("c9c2ae"))), fp)
    f, fp = kit.drawers(2, 66, w=8, d=12, h=8, base="pine")
    r.prop("boot_bench", f + box(3, 7, 8, 13, 68, 72, same(solid(hexc("c4342e")))) + box(3, 7, 8, 12, 73, 77, same(solid(hexc("5b3b2a")))), fp)

    # ---- furniture along the right-hand side of each room (a wall hides whatever is just to its
    # left, so these keep Claire where she can be seen)
    f, fp = kit.counter(124, 18, 14, d=96)
    r.prop("kitchen_counter", f, fp)
    f, fp = kit.table(162, 16, 14, 98, h=16, top="wood_hi", legs="wood_lo")
    r.prop("hall_table", f + box(166, 171, 16, 24, 60, 65, same(solid(hexc("6f8a9a")))), fp)   # an empty vase
    f, fp = kit.drawers(284, 22, w=14, d=92, h=14)
    r.prop("living_cabinet", f + box(287, 293, 14, 20, 40, 46, same(solid(hexc("c9a24e")))), fp)
    f, fp = kit.drawers(384, 56, w=14, d=58, h=16)
    r.prop("record_cabinet", f, fp)
    f, fp = kit.drawers(434, 16, w=14, d=98, h=10, base="pine")
    r.prop("foyer_bench", f, fp)

    # ---- the hall
    r.overlay("clock_d1", wall_face(152, 162, 30, 40, tex=clock(True)), days=[1])
    r.overlay("clock_d2", wall_face(156, 166, 30, 40, tex=clock(True)), days=[2])
    r.overlay("clock_d3", wall_face(152, 162, 30, 40, tex=clock(False)), days=[3])

    # ---- living room
    f, fp = kit.tv_console(214, 3)
    r.prop("tv", f, fp)
    f, fp = kit.sofa(208, 84, facing="back")
    r.prop("sofa", f, fp)
    f, fp = kit.table(222, 52, 22, 10, h=9, top="wood_hi", legs="wood_lo")
    r.prop("coffee_table", f, fp)
    f, fp = kit.armchair(256, 40)
    r.prop("armchair", f, fp)
    f, fp = kit.table(262, 84, 10, 10, h=14, top="wood_hi", legs="wood_lo")
    r.prop("side_table", f + box(264, 270, 14, 18, 86, 90, lambda k: solid(hexc("c9a24e") if k == "top" else hexc("9b7a34"))), fp)  # music box
    f, fp = kit.bookshelf(184, 2, w=24)
    r.prop("bookshelf", f + box(188, 192, 34, 36, 4, 7, same(solid(hexc("e8d2b8")))), fp)   # seashell on top
    r.billboard("floor_lamp", bb.floor_lamp(), 252, 10, footprint=(248, 256, 6, 14))
    r.billboard("plant_moved", bb.potted_plant(), 230, 140, footprint=(224, 236, 134, 146), days=[2])
    # day 3: a door in the living room wall that wasn't there
    r.overlay("extra_door_d3", side_face(96, 118, 0, 34, 181.5, lambda u, v, p: kit.d_door(0, 22, 34)[4](118 - p[2], 34 - v)), days=[3])

    # ---- piano room
    f, fp = kit.grand_piano(334, 12)
    r.prop("piano", f, fp)
    f, fp = kit.piano_bench(316, 23, w=8, d=16)
    r.prop("piano_bench", f, fp)
    r.billboard("plant", bb.potted_plant(), 308, 10, footprint=(302, 314, 4, 14), days=[1, 3])

    # ---- front hall, with the front door at the front
    f, fp = kit.table(410, 3, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("phone_table", f + box(413, 419, 16, 19, 5, 10, lambda k: solid(hexc("26222b") if k != "top" else hexc("3a3442"))), fp)
    f, fp = kit.drawers(402, 70, w=8, d=26, h=10, base="pine")
    r.prop("shoe_bench", f, fp)
    r.billboard("coat_rack", bb.coat_rack(), 416, 46, footprint=(412, 420, 42, 50))
    r.billboard("umbrellas", bb.umbrella_stand(), 426, 50, footprint=(423, 429, 47, 53))

    # ---- bathroom
    f, fp = kit.bathtub(453, 2, w=44, d=18)
    r.prop("tub", f, fp)
    f, fp = kit.toilet(456, 60)
    r.prop("toilet", f, fp)
    f, fp = kit.pedestal_sink(478, 60)
    r.prop("bath_sink", f, fp)

    # ---- interactions
    r.interact("stairs", 4, 32, 62, 74)
    r.interact("sink", 36, 70, 14, 24)
    r.interact("stove", 70, 90, 14, 24)
    r.interact("fridge", 92, 108, 14, 24)
    r.interact("counter", 108, 124, 14, 24)
    r.interact("table", 46, 98, 86, 140)
    r.interact("sideboard", 12, 22, 112, 140)
    r.interact("boots", 10, 22, 64, 80)
    r.interact("clock", 144, 166, 2, 12)
    r.interact("hall_picture", 142, 152, 12, 38)
    r.interact("study_door", 142, 152, 46, 72)
    r.interact("hall_mirror", 142, 152, 84, 106)
    r.interact("hall_end", 144, 166, 112, 124)
    r.interact("tv", 210, 246, 14, 30)
    r.interact("sofa", 204, 258, 102, 114)
    r.interact("armchair", 250, 280, 58, 70)
    r.interact("music_box", 256, 276, 94, 106)
    r.interact("bookshelf", 182, 210, 10, 22)
    r.interact("family_photo", 182, 192, 58, 82)
    r.interact("extra_door", 182, 194, 94, 120)
    r.interact("plant_moved", 220, 240, 124, 134)
    r.interact("piano", 312, 398, 6, 60)
    r.interact("plant", 300, 316, 14, 24)
    r.interact("phone", 406, 430, 14, 24)
    r.interact("coats", 408, 432, 50, 60)
    r.interact("shoes", 402, 418, 66, 100)
    r.interact("foyer_photo", 402, 412, 36, 56)
    r.interact("tub", 452, 498, 20, 30)
    r.interact("toilet", 452, 470, 74, 86)
    r.interact("bath_sink", 474, 492, 70, 82)
    r.exit("front_door", 410, 440, 146, 150)
    r.exit("back_door", 0, 6, 80, 104)
    r.exit("stairs_up", 6, 28, 62, 65)
    r.spawn("stairs", 17, 72, "down")
    r.spawn("front_door", 425, 136, "up")
    r.spawn("back_door", 14, 92, "right")
    r.marker("marie_stove", 80, 22)
    r.marker("marie_table", 86, 96)
    r.marker("anna_table", 62, 96)
    r.marker("claire_table", 62, 132)
    r.marker("claire_tv", 235, 40)
    r.marker("marie_piano", 320, 31)
    r.marker("claire_listen", 322, 80)
    r.marker("marie_door", 425, 136)
    r.marker("back_door_in", 10, 92)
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
