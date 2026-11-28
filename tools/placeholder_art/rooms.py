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
    """The ground floor. The house doesn't make much sense, on purpose:

        +---------------+------+-----------------+-----------+
        | KITCHEN       | HALL | LIVING ROOM     | PIANO     |
        | stairs come   |      |                 | ROOM      |
        | down here     |      |                 |           |
        +----   ----+   |      +-------+---------+           |
        | DINING        |      | BATH  | STUDY   +---   ----+
        |               |      |       | (no     | FOYER     |
        +--  ---------+ |      |       |  door)  |           |
        | MUDROOM       +------+-------+---------+      front|
        | back       <-> HALLWAY  -> doesn't go  |      door |
        | door            anywhere             | |           |
        +---------------------------------------+-----------+

    To get from the stairs to the front door you go through the hall, the living room and
    the piano room. The study has no door you can open. The second hallway is a dead end.
    """
    W, D, H, T = 400, 260, 46, 5
    r = Room("downstairs", W, D, H=H, yaw=20)
    r.margin = 10
    wood, dark_wood = kit.wood_floor(), kit.wood_floor("wood", "wood_lo", "wood_hi", "wood_lo", plank=5, length=28)
    # ---- floors (and the rooms, for the walls that lower when you're behind them)
    r.floor(0, 140, 0, 95, kit.checker("tile_a", "tile_b", 8), "tile")
    r.floor(0, 140, 95, 170, kit.with_rug(wood, (30, 96, 108, 156), "braided"), "wood")
    r.floor(0, 140, 170, 260, kit.linoleum(), "tile")
    r.floor(140, 180, 0, 200, kit.with_rug(wood, (148, 172, 20, 190), "persian"), "wood")
    r.floor(140, 310, 200, 260, kit.with_rug(wood, (150, 300, 220, 242), "persian"), "wood")
    r.floor(180, 310, 0, 110, kit.with_rug(wood, (206, 268, 30, 64), "persian"), "wood")
    r.floor(180, 250, 110, 200, kit.checker("white", "tile_d", 5), "tile")
    r.floor(250, 310, 110, 200, dark_wood, "wood")
    r.floor(310, 400, 0, 150, kit.with_rug(wood, (318, 392, 64, 108), "persian"), "wood")
    r.floor(310, 400, 150, 260, kit.with_rug(kit.checker("tile_c", "tile_b", 10), (380, 398, 206, 234), "mat"), "tile")
    for rect in ((148, 172, 20, 190), (150, 300, 220, 242), (206, 268, 30, 64), (318, 392, 64, 108), (30, 96, 108, 156)):
        r.spots.append(dict(kind="surface", name="carpet", rect=rect))
    for name, rect in (("kitchen", (0, 140, 0, 95)), ("dining", (0, 140, 95, 170)), ("mudroom", (0, 140, 170, 260)),
                       ("hall", (140, 180, 0, 200)), ("hallway", (140, 310, 200, 260)), ("living", (180, 310, 0, 110)),
                       ("bathroom", (180, 250, 110, 200)), ("study", (250, 310, 110, 200)), ("piano", (310, 400, 0, 150)),
                       ("foyer", (310, 400, 150, 260))):
        r.area(name, *rect)

    # ---- wallpapers
    kitchen_p = kit.wallpaper(H, "wall_y", "stripe_y", "flower", "leaf")
    dining_p = kit.wallpaper(H, "wall_g", "stripe_g", "flower", "leaf")
    hall_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "leaf")
    living_p = kit.wallpaper(H)
    piano_p = kit.wallpaper(H, "wall_b", "stripe_b", "flower", "wall_b")
    bath_p = kit.wallpaper(H, "white", "white_lo", "tile_d", "white")
    study_p = kit.wallpaper(H, "wall_g", "stripe_g", "wall_g", "wall_g")
    mud_p = kit.wallpaper(H, "wall_s", "stripe_s", "stripe_s", "wall_s")
    foyer_p = kit.wallpaper(H, "wall_y", "stripe_y", "wall_y", "leaf")
    clock = lambda hands: (lambda u, v, p: kit.d_clock(0, 0, 5, hands)[4](u, 10 - v))

    # ---- outer walls: full height at the back and on the left, low at the front and right
    r.wall_x(0, -T, 140, kit.wall(H, kitchen_p, [kit.d_window(46, 22, 22, 18)]), thick=(T, 0), interior=False, see_through=False)
    r.wall_x(0, 140, 180, kit.wall(H, hall_p, []), thick=(T, 0), interior=False, see_through=False)
    r.wall_x(0, 180, 310, kit.wall(H, living_p, [kit.d_frame(184, 22, 20, 14, "family"), kit.d_window(252, 14, 14, 22)]),
             thick=(T, 0), interior=False, see_through=False)
    r.wall_x(0, 310, W + T, kit.wall(H, piano_p, [kit.d_window(318, 14, 14, 22, "curtain_y"), kit.d_frame(362, 22, 20, 14, "flowers")]),
             thick=(T, 0), interior=False, see_through=False)
    r.wall_z(0, 0, 95, kit.wall(H, kitchen_p, [kit.d_rect(40, 14, 18, 10, "cream", "cream_lo")], along="z"), thick=(T, 0), interior=False, see_through=False)
    r.wall_z(0, 95, 170, kit.wall(H, dining_p, [kit.d_window(112, 22, 16, 20), kit.d_frame(150, 14, 22, 12, "landscape")], along="z"),
             thick=(T, 0), interior=False, see_through=False)
    r.wall_z(0, 170, D + T, kit.wall(H, mud_p, [kit.d_door(206, 24, 34, color="pine"), kit.d_hooks(182, 20, 20)], along="z"),
             thick=(T, 0), interior=False, see_through=False)
    r.wall_x(D, -T, W + T, None, h=r.ledge, thick=(0, T), interior=False, see_through=False)
    r.wall_z(W, -T, D + T, None, h=r.ledge, gaps=[(205, 235)], thick=(0, T), interior=False, see_through=False)

    # ---- inside walls (full height; each lowers while you're in the room behind it)
    r.wall_x(95, 0, 140, kit.wall(H, dining_p, []), gaps=[(8, 86)])
    r.wall_x(170, 0, 140, kit.wall(H, mud_p, [kit.d_rect(100, 16, 24, 10, "cream", "cream_lo")]), gaps=[(14, 40)])
    r.wall_z(140, 0, 260, kit.wall(H, hall_p, [kit.d_frame(100, 16, 22, 14, "landscape"), kit.d_mirror(150, 14, 18, 18)], along="z"),
             gaps=[(28, 56), (212, 240)])
    r.wall_z(180, 0, 110, kit.wall(H, living_p, [], along="z"), gaps=[(60, 88)])
    r.wall_z(180, 110, 200, kit.wall(H, bath_p, [kit.d_mirror(150, 14, 18, 16)], along="z"))
    r.wall_x(110, 180, 250, kit.wall(H, bath_p, []))
    r.wall_x(110, 250, 310, kit.wall(H, study_p, [kit.d_frame(262, 18, 20, 16, "monet")]))
    r.wall_z(250, 110, 200, kit.wall(H, study_p, [], along="z"))
    r.wall_x(200, 180, 310, kit.wall(H, hall_p, [kit.d_frame(228, 16, 20, 12, "landscape"),
                                                 kit.d_door(272, 22, 34, color="wood")]), gaps=[(196, 218)])
    r.wall_z(310, 0, 150, kit.wall(H, piano_p, [], along="z"), gaps=[(20, 50)])
    r.wall_z(310, 150, 260, kit.wall(H, foyer_p, [kit.d_frame(170, 18, 22, 14, "family")], along="z"))
    r.wall_x(150, 310, 400, kit.wall(H, foyer_p, [kit.d_rect(368, 16, 20, 14, "cream", "gold_lo")]), gaps=[(330, 356)])
    r.windows = [dict(wall="back", a0=46, a1=84, y0=22, y1=46), dict(wall="back", a0=252, a1=282, y0=14, y1=40),
                 dict(wall="back", a0=318, a1=348, y0=14, y1=40), dict(wall="left", a0=112, a1=150, y0=16, y1=40)]
    r.sun = np.array([0.35, -0.6, 0.72])

    # ---- kitchen: the stairs come down here
    f, fp = kit.stairs(4, 62, w=24, steps=7, depth=8, rise=6.3)
    r.prop("stairs", f, fp, shadow=False)
    f, fp = kit.counter(40, 2, 34, sink=True)
    r.prop("sink", f, fp)
    f, fp = kit.counter(74, 2, 20, stove=True)
    r.prop("stove", f, fp)
    f, fp = kit.fridge(96, 1)
    r.prop("fridge", f, fp)
    f, fp = kit.counter(114, 2, 24)
    r.prop("counter", f + box(118, 124, 18, 24, 4, 9, lambda k: solid(hexc("c4524a") if k != "top" else hexc("d9675f"))), fp)  # bread tin

    # ---- dining room
    f, fp = kit.table(40, 120, 44, 22, h=16)
    r.prop("table", f, fp)
    f, fp = kit.chair(46, 110, "back")
    r.prop("chair_back_left", f, fp)
    f, fp = kit.chair(66, 110, "back")
    r.prop("chair_back_right", f, fp)
    f, fp = kit.chair(46, 144, "front")
    r.prop("chair_front_left", f, fp, days=[1, 3])
    f, fp = kit.chair(66, 144, "front")
    r.prop("chair_front_right", f, fp)
    f, fp = kit.chair(46, 146, "left")
    r.prop("chair_front_left_turned", f, fp, days=[2])   # a chair left at a slightly different angle
    f, fp = kit.drawers(108, 98, w=28, d=10, h=20)
    r.prop("sideboard", f + box(114, 120, 20, 27, 100, 105, lambda k: solid(hexc("e8e2d0") if k == "top" else hexc("c9c2ae"))), fp)

    # ---- mudroom, with the back door to the garden
    wm = lambda k: (lambda u, v, p: hexc("3a3d48") if (k == "front" and (u - 7) ** 2 + (v - 8) ** 2 < 16) else (C["white"] if k != "top" else C["enamel"]))
    r.prop("washer", box(104, 120, 0, 16, 174, 188, wm), (104, 120, 174, 188))
    f, fp = kit.drawers(60, 174, w=30, d=8, h=10, base="pine")
    r.prop("boot_bench", f + box(64, 70, 10, 16, 176, 180, same(solid(hexc("5b3b2a")))) + box(74, 80, 10, 15, 176, 180, same(solid(hexc("7a4a32")))), fp)

    # ---- the hall and the dead-end hallway
    f, fp = kit.table(290, 222, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("hall_table", f + box(295, 299, 16, 24, 225, 229, same(solid(hexc("6f8a9a")))), fp)   # a vase with nothing in it

    # ---- living room
    f, fp = kit.tv_console(214, 3)
    r.prop("tv", f, fp)
    f, fp = kit.sofa(208, 72, facing="back")
    r.prop("sofa", f, fp)
    f, fp = kit.table(222, 42, 22, 10, h=9, top="wood_hi", legs="wood_lo")
    r.prop("coffee_table", f, fp)
    f, fp = kit.armchair(272, 30)
    r.prop("armchair", f, fp)
    f, fp = kit.table(262, 70, 10, 10, h=14, top="wood_hi", legs="wood_lo")
    r.prop("side_table", f + box(264, 270, 14, 18, 72, 76, lambda k: solid(hexc("c9a24e") if k == "top" else hexc("9b7a34"))), fp)  # music box
    f, fp = kit.bookshelf(284, 2, w=24)
    r.prop("bookshelf", f + box(288, 292, 34, 36, 4, 7, same(solid(hexc("e8d2b8")))), fp)   # seashell on top
    r.billboard("floor_lamp", bb.floor_lamp(), 194, 10, footprint=(190, 198, 6, 14))
    r.billboard("plant_moved", bb.potted_plant(), 300, 100, footprint=(294, 306, 94, 106), days=[2])
    # day 3: a door in the living room wall that wasn't there
    r.overlay("extra_door_d3", side_face(18, 40, 0, 34, 181.5, lambda u, v, p: kit.d_door(0, 22, 34)[4](40 - p[2], 34 - v)), days=[3])

    # ---- piano room
    f, fp = kit.grand_piano(334, 12)
    r.prop("piano", f, fp)
    f, fp = kit.piano_bench(316, 23, w=8, d=16)
    r.prop("piano_bench", f, fp)
    r.billboard("plant", bb.potted_plant(), 392, 10, footprint=(386, 398, 4, 14), days=[1, 3])

    # ---- bathroom
    f, fp = kit.toilet(188, 112)
    r.prop("toilet", f, fp)
    f, fp = kit.pedestal_sink(214, 112)
    r.prop("bath_sink", f, fp)
    f, fp = kit.bathtub(186, 174, w=44, d=18)
    r.prop("tub", f, fp)

    # ---- the study nobody goes into
    f, fp = kit.table(258, 124, 28, 12, h=16, top="wood_hi", legs="wood_lo")
    r.prop("study_desk", f + box(264, 274, 16, 22, 126, 132, same(solid(hexc("3a3d48")))) + box(278, 284, 16, 17, 127, 133, same(solid(C["white"]))), fp)
    f, fp = kit.chair(266, 140, "front", color="wood")
    r.prop("study_chair", f, fp)
    f, fp = kit.bookshelf(286, 112, w=22)
    r.prop("study_shelf", f, fp)

    # ---- foyer, with the front door
    f, fp = kit.table(362, 153, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("phone_table", f + box(365, 371, 16, 19, 155, 160, lambda k: solid(hexc("26222b") if k != "top" else hexc("3a3442"))), fp)
    f, fp = kit.drawers(356, 244, w=26, d=8, h=10, base="pine")
    r.prop("shoe_bench", f, fp)
    r.billboard("coat_rack", bb.coat_rack(), 392, 170, footprint=(388, 396, 166, 174))
    r.billboard("umbrellas", bb.umbrella_stand(), 392, 188, footprint=(389, 395, 185, 191))

    # day-to-day differences on the walls (the clock in the hall)
    r.overlay("clock_d1", wall_face(152, 162, 30, 40, tex=clock(True)), days=[1])
    r.overlay("clock_d2", wall_face(156, 166, 30, 40, tex=clock(True)), days=[2])
    r.overlay("clock_d3", wall_face(152, 162, 30, 40, tex=clock(False)), days=[3])

    # ---- interactions
    r.interact("stairs", 4, 32, 62, 74)
    r.interact("sink", 40, 74, 14, 24)
    r.interact("stove", 74, 94, 14, 24)
    r.interact("fridge", 96, 112, 14, 24)
    r.interact("counter", 114, 138, 14, 24)
    r.interact("table", 36, 88, 106, 160)
    r.interact("sideboard", 106, 138, 108, 118)
    r.interact("washer", 100, 124, 188, 198)
    r.interact("boots", 58, 92, 182, 192)
    r.interact("hooks", 2, 10, 180, 204)
    r.interact("clock", 144, 176, 2, 12)
    r.interact("hall_mirror", 142, 150, 146, 168)
    r.interact("hall_picture", 142, 150, 96, 122)
    r.interact("study_door", 268, 298, 202, 212)
    r.interact("hallway_picture", 224, 252, 202, 210)
    r.interact("hall_end", 282, 310, 230, 260)
    r.interact("tv", 210, 246, 14, 30)
    r.interact("sofa", 204, 258, 84, 100)
    r.interact("armchair", 268, 296, 46, 60)
    r.interact("music_box", 256, 276, 64, 86)
    r.interact("bookshelf", 282, 310, 10, 20)
    r.interact("family_photo", 182, 206, 2, 10)
    r.interact("extra_door", 182, 194, 16, 42)
    r.interact("plant_moved", 290, 310, 90, 110)
    r.interact("piano", 312, 398, 6, 60)
    r.interact("plant", 384, 400, 8, 22)
    r.interact("toilet", 184, 202, 124, 138)
    r.interact("bath_sink", 210, 228, 120, 134)
    r.interact("tub", 184, 232, 164, 176)
    r.interact("phone", 356, 380, 162, 172)
    r.interact("coats", 382, 400, 160, 196)
    r.interact("shoes", 352, 386, 236, 250)
    r.interact("foyer_photo", 312, 320, 166, 194)
    r.exit("front_door", 394, 400, 205, 235)
    r.exit("back_door", 0, 6, 206, 230)
    r.exit("stairs_up", 6, 28, 62, 65)
    r.spawn("stairs", 17, 72, "down")
    r.spawn("front_door", 384, 220, "left")
    r.spawn("back_door", 14, 218, "right")
    r.marker("marie_stove", 84, 22)
    r.marker("marie_table", 76, 116)
    r.marker("anna_table", 52, 116)
    r.marker("claire_table", 52, 152)
    r.marker("claire_tv", 235, 34)
    r.marker("marie_piano", 320, 31)
    r.marker("claire_listen", 322, 80)
    r.marker("marie_door", 384, 220)
    r.marker("dining_door", 27, 164)
    r.marker("mudroom_middle", 27, 196)
    r.marker("back_door_in", 10, 218)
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
