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
    cabinet = f + kit.lamp_on(3, 36, 14) + box(13, 18, 14, 20, 38, 39, lambda k: solid(C["gold"]))  # small framed photo
    r.prop("cabinet", cabinet, fp, days=[1, 2, 3])
    f, fp = kit.bed(130, 0)
    r.prop("bed", f, fp, days=[1, 2, 3])

    # ---- day 4: someone has tidied the room the way you do for an old person, not a child.
    # The rug is gone (you could trip on it), the bed has a plain cover and a rail, the
    # drawers have labels (one says EMORY), and there's a pill box on the cabinet.
    r.overlay("no_rug_d4", [Face((8, 0.05, 76), (22, 0, 0), (0, 0, 12), kit.carpet(), 1.0, (0, 1, 0), next_ident())], days=[4])
    label = lambda k: (lambda u, v, p: hexc("3a3442") if (k == "front" and 0.7 < v < 1.4 and int(u * 2) % 3 != 0) else hexc("f2ead2"))
    labels = []
    for y in (2.0, 6.6, 11.2):
        labels += box(6, 14, y - 1, y + 1, 44, 44.3, label, sides=("front",))
    pills = lambda k: (lambda u, v, p: [hexc("e8e2d0"), hexc("8fb6d9"), hexc("e8e2d0"), hexc("d98f8f")][int(u * 1.3) % 4] if k == "top" else hexc("c9c2ae"))
    r.prop("cabinet_d4", cabinet + labels + box(9, 17, 14, 15.5, 40, 43, pills), fp, days=[4])
    f, fp = kit.bed(130, 0)
    cover = lambda k: (lambda u, v, p: (hexc("f2efe6") if p[2] < 20 else hexc("c9d3d6")) if k == "top" else hexc("aeb9bd"))
    rail = lambda k: solid(hexc("c4c8cc") if k == "top" else hexc("9aa0a6"))
    r.prop("bed_d4", f + box(130, 160, 12, 12.6, 17, 55, cover) + box(128.6, 130, 12, 19, 20, 44, rail) + box(128.6, 130, 0, 19, 21, 22, rail)
           + box(128.6, 130, 0, 19, 42, 43, rail), fp, days=[4])
    r.light(5, 23, 38, "ffd49a", 80)          # the little lamp on the cabinet
    r.billboard("plant", bb.potted_plant(), 150, 80, footprint=(144, 156, 74, 86))
    r.ceiling_light(80, 46)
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
def _downstairs_shared(r, moved):
    """Everything on the left of the house: the kitchen (where the stairs come down), the
    dining room, the mudroom, the hall and the start of the hallway. This part is the same in
    both layouts, so the house can rearrange itself while Claire is at the table without her
    seeing it happen (everything on screen from the table stays exactly the same)."""
    W, D, H, T = r.W, r.D, r.H, 5
    wood = kit.wood_floor()
    # ---- floors
    r.floor(0, 140, 0, 95, kit.checker("tile_a", "tile_b", 8), "tile")
    r.floor(0, 140, 95, 200, kit.with_rug(wood, (30, 102, 104, 150), "braided"), "wood")
    r.floor(0, 140, 200, 260, kit.linoleum(), "tile")
    r.floor(140, 180, 0, 200, kit.with_rug(wood, (148, 172, 16, 192), "persian"), "wood")
    r.floor(140, 310, 200, 260, kit.with_rug(wood, (152, 300, 220, 242), "persian"), "wood")
    for rect in ((148, 172, 16, 192), (152, 300, 220, 242), (30, 102, 104, 150)):
        r.spots.append(dict(kind="surface", name="carpet", rect=rect))
    kitchen_p = kit.wallpaper(H, "wall_y", "stripe_y", "flower", "leaf")
    dining_p = kit.wallpaper(H, "wall_g", "stripe_g", "flower", "leaf")
    hall_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "leaf")
    mud_p = kit.wallpaper(H, "wall_s", "stripe_s", "stripe_s", "wall_s")
    clock = lambda hands: (lambda u, v, p: kit.d_clock(0, 0, 5, hands)[4](u, 10 - v))
    # ---- the outside on the left, the low edges at the front and right
    r.wall_x(0, -T, 140, kit.wall(H, kitchen_p, [kit.d_window(40, 22, 22, 18)]), thick=(T, 0), interior=False)
    r.wall_x(0, 140, 180, kit.wall(H, hall_p, []), thick=(T, 0), interior=False)
    r.wall_z(0, 0, 95, kit.wall(H, kitchen_p, [], along="z"), thick=(T, 0), interior=False)
    r.wall_z(0, 95, 200, kit.wall(H, dining_p, [kit.d_window(118, 22, 16, 20), kit.d_frame(160, 18, 22, 14, "landscape")], along="z"), thick=(T, 0), interior=False)
    r.wall_z(0, 200, D + T, kit.wall(H, mud_p, [kit.d_door(222, 24, 34, color="pine"), kit.d_hooks(204, 16, 20)], along="z"), thick=(T, 0), interior=False)
    r.wall_x(D, -T, W + T, None, h=r.ledge, thick=(0, T), interior=False)
    r.wall_z(W, -T, D + T, None, h=r.ledge, gaps=[(205, 235)], thick=(0, T), interior=False)
    # ---- inside walls on the left
    r.wall_x(95, 0, 140, kit.wall(H, dining_p, []), gaps=[(8, 86)])                       # a wide arch, no door
    r.wall_x(200, 0, 140, kit.wall(H, mud_p, [kit.d_rect(100, 16, 24, 10, "cream", "cream_lo")]), gaps=[(14, 38)])
    r.door_leaf("door_dining", 200, 40, 64, axis="x")
    r.wall_z(140, 0, 260, kit.wall(H, hall_p, [kit.d_frame(100, 16, 22, 14, "landscape"), kit.d_mirror(150, 14, 18, 18)], along="z"),
             gaps=[(28, 52), (216, 240)])
    r.door_leaf("door_kitchen", 140, 54, 78)
    r.door_leaf("door_mudroom", 140, 190, 214, color="pine")

    # ---- kitchen: the stairs come down here, along the left wall
    f, fp = kit.stairs(6, 64, w=24, steps=7, depth=8, rise=6.3)
    r.prop("stairs", f, fp, shadow=False)
    f, fp = kit.counter(36, 2, 34, sink=True)
    r.prop("sink", f, fp)
    f, fp = kit.counter(70, 2, 20, stove=True)
    r.prop("stove", f, fp)
    f, fp = kit.fridge(92, 1)
    r.prop("fridge", f, fp)
    f, fp = kit.counter(108, 2, 30)
    r.prop("counter", f + box(112, 118, 18, 24, 4, 9, lambda k: solid(hexc("c4524a") if k != "top" else hexc("d9675f"))), fp)  # bread tin

    # ---- dining room
    f, fp = kit.table(44, 112, 44, 22, h=16)
    r.prop("table", f, fp)
    f, fp = kit.chair(50, 102, "back")
    r.prop("chair_back_left", f, fp)
    f, fp = kit.chair(70, 102, "back")
    r.prop("chair_back_right", f, fp)
    f, fp = kit.chair(50, 136, "front")
    r.prop("chair_front_left", f, fp, days=None if moved else [1, 3, 4])
    f, fp = kit.chair(70, 136, "front")
    r.prop("chair_front_right", f, fp)
    if not moved:
        f, fp = kit.chair(50, 138, "left")
        r.prop("chair_front_left_turned", f, fp, days=[2])   # a chair left at a slightly different angle
    f, fp = kit.drawers(108, 98, w=28, d=10, h=20)
    r.prop("sideboard", f + box(114, 120, 20, 27, 100, 105, lambda k: solid(hexc("e8e2d0") if k == "top" else hexc("c9c2ae"))), fp)

    r.billboard("plant_dining", bb.potted_plant(), 12, 104, footprint=(6, 18, 98, 110))

    # ---- mudroom
    wm = lambda k: (lambda u, v, p: hexc("3a3d48") if (k == "front" and (u - 7) ** 2 + (v - 8) ** 2 < 16) else (C["white"] if k != "top" else C["enamel"]))
    r.prop("washer", box(104, 120, 0, 16, 202, 216, wm), (104, 120, 202, 216))
    f, fp = kit.drawers(60, 203, w=30, d=8, h=10, base="pine")
    r.prop("boot_bench", f + box(64, 70, 10, 16, 205, 209, same(solid(hexc("c4342e")))) + box(74, 80, 10, 15, 205, 209, same(solid(hexc("5b3b2a")))), fp)

    # ---- the hallway's table (a vase with nothing in it)
    f, fp = kit.table(290, 204, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("hall_table", f + box(295, 299, 16, 24, 207, 211, same(solid(hexc("6f8a9a")))), fp)

    # the hall clock (day-to-day differences)
    if moved:
        r.overlay("clock_d3", wall_face(152, 162, 30, 40, tex=clock(False)))
    else:
        r.overlay("clock_d1", wall_face(152, 162, 30, 40, tex=clock(True)), days=[1])
        r.overlay("clock_d2", wall_face(156, 166, 30, 40, tex=clock(True)), days=[2])
        r.overlay("clock_d3", wall_face(152, 162, 30, 40, tex=clock(False)), days=[3, 4])

    # floating ceiling lights on the left, hanging from above
    for (x, z) in ((66, 120), (80, 44), (160, 60), (160, 160), (70, 232), (225, 232)):
        r.ceiling_light(x, z)

    r.interact("stairs", 6, 34, 64, 76)
    r.interact("sink", 36, 70, 14, 24)
    r.interact("stove", 70, 90, 14, 24)
    r.interact("fridge", 92, 108, 14, 24)
    r.interact("counter", 108, 138, 14, 24)
    r.interact("table", 40, 92, 96, 150)
    r.interact("sideboard", 106, 138, 108, 118)
    r.interact("washer", 100, 124, 216, 226)
    r.interact("boots", 58, 92, 211, 222)
    r.interact("clock", 144, 176, 2, 12)
    r.interact("hall_picture", 142, 150, 96, 122)
    r.interact("hall_mirror", 142, 150, 146, 168)
    r.interact("hall_table", 286, 306, 214, 222)
    r.exit("front_door", 394, 400, 205, 235)
    r.exit("back_door", 0, 6, 222, 246)
    r.exit("stairs_up", 8, 30, 64, 67)
    r.spawn("stairs", 19, 74, "down")
    r.spawn("front_door", 384, 220, "left")
    r.spawn("back_door", 14, 234, "right")
    r.spawn("table", 56, 146, "up")
    r.marker("marie_stove", 80, 22)
    r.marker("marie_table", 80, 108)
    r.marker("anna_table", 56, 108)
    r.marker("claire_table", 56, 144)
    r.marker("dining_door", 26, 192)
    r.marker("mudroom_middle", 26, 214)
    r.marker("back_door_in", 10, 234)


def _downstairs_bathroom(r):
    """The bathroom next to the hall. Part of it is on screen from the breakfast table, so it
    is the same in both layouts."""
    H = r.H
    bath_p = kit.wallpaper(H, "white", "white_lo", "tile_d", "white")
    r.floor(180, 250, 110, 200, kit.checker("white", "tile_d", 5), "tile")
    r.wall_z(180, 110, 200, kit.wall(H, bath_p, [], along="z"))
    r.wall_x(110, 180, 250, kit.wall(H, bath_p, [kit.d_mirror(208, 12, 22, 14), kit.d_window(226, 10, 26, 12)]))
    r.door_leaf("door_bathroom", 200, 220, 242, axis="x", color="pine")
    f, fp = kit.toilet(186, 112)
    r.prop("toilet", f, fp)
    f, fp = kit.pedestal_sink(210, 112)
    r.prop("bath_sink", f, fp)
    f, fp = kit.bathtub(226, 112, w=22, d=40)
    r.prop("tub", f, fp)
    r.ceiling_light(215, 150)
    r.interact("toilet", 182, 200, 126, 136)
    r.interact("bath_sink", 206, 222, 122, 132)
    r.interact("tub", 208, 226, 136, 148)


def downstairs():
    """The ground floor. Same camera as the bedroom; every wall is a full, solid wall that hides
    whatever is behind it, and every doorway has a frame and a door.

        +--------------+------+-----------------+-----------+
        | KITCHEN      | HALL | LIVING ROOM     | PIANO     |
        | stairs come  |      |                 | ROOM      |
        | down here    |      |                 |           |
        +---  arch  ---+      +--------+--------+----door---+
        | DINING ROOM  |      | BATH-  | STUDY  | FRONT     |
        |              |      | ROOM   | (no    | HALL      |
        |              |      |        |  way   |           |
        +-----door-----+      +--door--+  in)   |      front|
        | MUDROOM     door  HALLWAY  ->  stops  |      door |
        | back door    |                        |           |
        +--------------+------------------------+-----------+

    It doesn't quite make sense, on purpose: the stairs come down into the kitchen, the front
    door is only reached through the living room and the piano room, the study has no door
    you can open, and the long hallway stops at a wall.
    """
    W, D, H, T = 400, 260, 46, 5
    r = Room("downstairs", W, D, H=H, yaw=20)
    r.margin = 10
    _downstairs_shared(r, moved=False)
    wood = kit.wood_floor()
    dark_wood = kit.wood_floor("wood", "wood_lo", "wood_hi", "wood_lo", plank=5, length=28)
    r.floor(180, 310, 0, 110, kit.with_rug(wood, (204, 268, 20, 52), "persian"), "wood")
    _downstairs_bathroom(r)
    r.floor(250, 310, 110, 200, dark_wood, "wood")
    r.floor(310, 400, 0, 150, kit.with_rug(wood, (318, 392, 64, 108), "persian"), "wood")
    r.floor(310, 400, 150, 260, kit.with_rug(kit.checker("tile_c", "tile_b", 10), (380, 398, 206, 234), "mat"), "tile")
    for rect in ((204, 268, 20, 52), (318, 392, 64, 108)):
        r.spots.append(dict(kind="surface", name="carpet", rect=rect))
    hall_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "leaf")
    living_p = kit.wallpaper(H)
    piano_p = kit.wallpaper(H, "wall_b", "stripe_b", "flower", "wall_b")
    bath_p = kit.wallpaper(H, "white", "white_lo", "tile_d", "white")
    study_p = kit.wallpaper(H, "wall_g", "stripe_g", "wall_g", "wall_g")
    foyer_p = kit.wallpaper(H, "wall_y", "stripe_y", "wall_y", "leaf")

    r.wall_x(0, 180, 310, kit.wall(H, living_p, [kit.d_frame(186, 22, 20, 14, "family"), kit.d_window(256, 14, 14, 22)]), thick=(T, 0), interior=False)
    r.wall_x(0, 310, W + T, kit.wall(H, piano_p, [kit.d_window(316, 14, 14, 22, "curtain_y"), kit.d_frame(362, 22, 20, 14, "flowers")]), thick=(T, 0), interior=False)
    r.wall_z(180, 0, 110, kit.wall(H, living_p, [], along="z"), gaps=[(60, 84)])
    r.door_leaf("door_living", 180, 86, 108)
    r.wall_x(110, 250, 310, kit.wall(H, study_p, [kit.d_frame(262, 18, 20, 16, "monet")]))
    r.wall_z(250, 110, 200, kit.wall(H, study_p, [], along="z"))
    r.wall_x(200, 180, 310, kit.wall(H, hall_p, [kit.d_frame(250, 16, 20, 12, "landscape"), kit.d_door(272, 22, 34, color="wood")]), gaps=[(196, 218)])
    r.wall_z(310, 0, 150, kit.wall(H, piano_p, [], along="z"), gaps=[(66, 92)])     # below the piano, so it's not in the way
    r.door_leaf("door_piano", 310, 94, 118)
    r.wall_z(310, 150, 260, kit.wall(H, foyer_p, [kit.d_frame(170, 18, 22, 14, "family")], along="z"))
    r.wall_x(150, 310, 400, kit.wall(H, foyer_p, []), gaps=[(330, 354)])
    r.door_leaf("door_foyer", 150, 356, 380, axis="x", color="pine")
    r.windows = [dict(wall="back", a0=40, a1=78, y0=22, y1=46), dict(wall="back", a0=256, a1=286, y0=14, y1=40),
                 dict(wall="back", a0=316, a1=346, y0=14, y1=40), dict(wall="left", a0=118, a1=156, y0=16, y1=40)]
    r.sun = np.array([0.35, -0.6, 0.72])

    # ---- living room
    f, fp = kit.tv_console(214, 3)
    r.prop("tv", f, fp)
    f, fp = kit.table(222, 28, 22, 10, h=9, top="wood_hi", legs="wood_lo")
    r.prop("coffee_table", f, fp)
    f, fp = kit.sofa(208, 46, facing="back")
    r.prop("sofa", f, fp)
    f, fp = kit.armchair(272, 22)
    r.prop("armchair", f, fp)
    f, fp = kit.table(296, 24, 10, 10, h=14, top="wood_hi", legs="wood_lo")
    r.prop("side_table", f + box(298, 304, 14, 18, 26, 30, lambda k: solid(hexc("c9a24e") if k == "top" else hexc("9b7a34"))), fp)  # music box
    f, fp = kit.bookshelf(284, 2, w=24)
    r.prop("bookshelf", f + box(288, 292, 34, 36, 4, 7, same(solid(hexc("e8d2b8")))), fp)   # seashell on top
    r.billboard("floor_lamp", bb.floor_lamp(), 194, 10, footprint=(190, 198, 6, 14))
    r.billboard("plant_moved", bb.potted_plant(), 196, 46, footprint=(190, 202, 40, 52), days=[2])
    r.billboard("plant_living", bb.potted_plant(), 300, 98, footprint=(294, 306, 92, 104))
    r.overlay("extra_door_d3", side_face(18, 40, 0, 34, 181.5, lambda u, v, p: kit.d_door(0, 22, 34)[4](40 - p[2], 34 - v)), days=[3, 4])

    # ---- piano room
    f, fp = kit.grand_piano(334, 12)
    r.prop("piano", f, fp)
    f, fp = kit.piano_bench(316, 23, w=8, d=16)
    r.prop("piano_bench", f, fp)
    r.billboard("plant", bb.potted_plant(), 392, 60, footprint=(386, 398, 54, 66), days=[1, 3, 4])

    # ---- the study nobody goes into
    f, fp = kit.table(258, 114, 28, 12, h=16, top="wood_hi", legs="wood_lo")
    r.prop("study_desk", f + box(264, 274, 16, 22, 116, 122, same(solid(hexc("3a3d48")))) + box(278, 284, 16, 17, 117, 123, same(solid(C["white"]))), fp)
    f, fp = kit.chair(266, 130, "front", color="wood")
    r.prop("study_chair", f, fp)
    f, fp = kit.bookshelf(288, 112, w=20)
    r.prop("study_shelf", f, fp)

    # ---- front hall, with the front door
    f, fp = kit.table(380, 153, 14, 10, h=16, top="wood_hi", legs="wood_lo")
    r.prop("phone_table", f + box(383, 389, 16, 19, 155, 160, lambda k: solid(hexc("26222b") if k != "top" else hexc("3a3442"))), fp)
    f, fp = kit.drawers(314, 196, w=8, d=26, h=10, base="pine")
    r.prop("shoe_bench", f, fp)
    r.billboard("coat_rack", bb.coat_rack(), 392, 186, footprint=(388, 396, 182, 190))
    r.billboard("umbrellas", bb.umbrella_stand(), 392, 244, footprint=(389, 395, 241, 247))

    # ---- lamps
    r.light(194, 40, 12, "ffd9a0", 100)          # living room floor lamp
    for (x, z) in ((245, 60), (360, 80), (356, 205), (280, 155)):
        r.ceiling_light(x, z)

    r.interact("study_door", 268, 298, 202, 212)
    r.interact("hall_end", 280, 310, 216, 250)
    r.interact("tv", 210, 246, 14, 26)
    r.interact("sofa", 204, 258, 64, 74)
    r.interact("armchair", 268, 296, 40, 50)
    r.interact("music_box", 292, 310, 34, 46)
    r.interact("bookshelf", 282, 310, 10, 20)
    r.interact("family_photo", 182, 210, 2, 10)
    r.interact("extra_door", 182, 194, 16, 42)
    r.interact("plant_moved", 188, 206, 52, 62)
    r.interact("piano", 312, 398, 6, 60)
    r.interact("plant", 382, 400, 66, 76)
    r.interact("phone", 376, 398, 162, 172)
    r.interact("coats", 382, 400, 190, 200)
    r.interact("shoes", 312, 330, 192, 224)
    r.interact("foyer_photo", 312, 320, 166, 192)
    r.marker("claire_tv", 232, 22)
    r.marker("marie_piano", 320, 31)
    r.marker("claire_listen", 322, 80)
    r.marker("marie_door", 384, 220)
    build(r, {"room_id": '"downstairs"', "default_surface": '"wood"'})


def downstairs_moved():
    """The ground floor on day 4, after it has rearranged itself while Claire was at breakfast.
    Everything she could see from the table (the kitchen, the dining room, the mudroom, the
    hall, the bathroom and the start of the hallway) is exactly the same. Everything else has
    moved. Only the piano is where it always was.

        +--------------+------+-----------------+-----------+
        | KITCHEN      | HALL | STUDY           | PIANO     |
        |              |      | (the door that  | ROOM      |
        |              |      |  went to the    | (the same)|
        +---  arch  ---+      |  living room)   |           |
        | DINING ROOM  |      +--------+--------+----door---+
        |              |      | BATH-  | BOXES  | LIVING    |
        |              |      | ROOM   |        | ROOM      |
        +-----door-----+      +--door--+--door--+ Mom's     |
        | MUDROOM     door  HALLWAY  ->  ->  door armchair  |
        | back door    |                        |  front door
        +--------------+------------------------+-----------+

    The hallway that used to stop now goes on into the living room, and the front door is in
    the living room, right beside the armchair where Mom falls asleep.
    """
    W, D, H, T = 400, 260, 46, 5
    r = Room("downstairs_moved", W, D, H=H, yaw=20)
    r.margin = 10
    _downstairs_shared(r, moved=True)
    _downstairs_bathroom(r)
    wood = kit.wood_floor()
    dark_wood = kit.wood_floor("wood", "wood_lo", "wood_hi", "wood_lo", plank=5, length=28)
    r.floor(180, 310, 0, 110, dark_wood, "wood")
    r.floor(250, 310, 110, 200, wood, "wood")
    r.floor(310, 400, 0, 150, kit.with_rug(wood, (318, 392, 64, 108), "persian"), "wood")
    r.floor(310, 400, 150, 260, kit.with_rug(wood, (318, 372, 170, 214), "persian"), "wood")
    for rect in ((318, 392, 64, 108), (318, 372, 170, 214)):
        r.spots.append(dict(kind="surface", name="carpet", rect=rect))
    hall_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "leaf")
    living_p = kit.wallpaper(H)
    piano_p = kit.wallpaper(H, "wall_b", "stripe_b", "flower", "wall_b")
    study_p = kit.wallpaper(H, "wall_g", "stripe_g", "wall_g", "wall_g")
    box_p = kit.wallpaper(H, "wall_s", "stripe_s", "wall_s", "wall_s")

    r.wall_x(0, 180, 310, kit.wall(H, study_p, [kit.d_window(256, 14, 14, 22), kit.d_frame(200, 22, 20, 14, "landscape")]), thick=(T, 0), interior=False)
    r.wall_x(0, 310, W + T, kit.wall(H, piano_p, [kit.d_window(316, 14, 14, 22, "curtain_y"), kit.d_frame(362, 22, 20, 14, "flowers")]), thick=(T, 0), interior=False)
    r.wall_z(180, 0, 110, kit.wall(H, study_p, [], along="z"), gaps=[(60, 84)])
    r.door_leaf("door_study", 180, 86, 108)
    r.wall_x(110, 250, 310, kit.wall(H, box_p, []))
    r.wall_z(250, 110, 200, kit.wall(H, box_p, [], along="z"))
    r.wall_x(200, 180, 310, kit.wall(H, hall_p, [kit.d_frame(250, 16, 20, 12, "landscape")]), gaps=[(196, 218), (266, 284)])
    r.door_leaf("door_boxes", 200, 286, 306, axis="x", color="wood")
    r.wall_z(310, 0, 150, kit.wall(H, piano_p, [], along="z"), gaps=[(66, 92)])
    r.door_leaf("door_piano", 310, 94, 118)
    r.wall_z(310, 150, 260, kit.wall(H, living_p, [kit.d_frame(170, 18, 22, 14, "family")], along="z"), gaps=[(216, 240)])
    r.door_leaf("door_living", 310, 242, 258)
    r.wall_x(150, 310, 400, kit.wall(H, living_p, []), gaps=[(330, 354)])
    r.door_leaf("door_foyer", 150, 356, 380, axis="x", color="pine")
    r.windows = [dict(wall="back", a0=40, a1=78, y0=22, y1=46), dict(wall="back", a0=256, a1=286, y0=14, y1=40),
                 dict(wall="back", a0=316, a1=346, y0=14, y1=40), dict(wall="left", a0=118, a1=156, y0=16, y1=40)]
    r.sun = np.array([0.35, -0.6, 0.72])

    # ---- the study: Daddy's, behind the door that used to go to the living room
    f, fp = kit.table(214, 6, 34, 12, h=16, top="wood_hi", legs="wood_lo")
    r.prop("study_desk", f + box(220, 230, 16, 22, 8, 14, same(solid(hexc("3a3d48")))) + box(236, 242, 16, 17, 9, 15, same(solid(C["white"]))), fp)
    f, fp = kit.chair(226, 22, "back", color="wood")
    r.prop("study_chair", f, fp)
    f, fp = kit.bookshelf(282, 2, w=26)
    r.prop("study_shelf", f, fp)
    f, fp = kit.armchair(262, 60)
    r.prop("study_armchair", f, fp)

    # ---- a small room full of boxes, where the study was (someone is packing)
    cardboard = lambda k: (lambda u, v, p: hexc("c9a46e") if k == "top" else (hexc("8f6f42") if int(v) == 4 else hexc("b08a55")))
    r.prop("boxes", box(254, 272, 0, 10, 114, 128, cardboard) + box(256, 270, 10, 18, 116, 126, cardboard)
           + box(280, 306, 0, 12, 114, 132, cardboard) + box(276, 290, 0, 8, 150, 164, cardboard), (254, 306, 114, 164))

    # ---- the piano room: the one thing that never moves
    f, fp = kit.grand_piano(334, 12)
    r.prop("piano", f, fp)
    f, fp = kit.piano_bench(316, 23, w=8, d=16)
    r.prop("piano_bench", f, fp)
    r.billboard("plant", bb.potted_plant(), 392, 60, footprint=(386, 398, 54, 66))

    # ---- the living room, with the front door, where the front hall was
    f, fp = kit.tv_console(330, 153)
    r.prop("tv", f, fp)
    f, fp = kit.sofa(320, 192, facing="back")
    r.prop("sofa", f, fp)
    f, fp = kit.armchair(372, 168)
    r.prop("armchair", f, fp)
    f, fp = kit.table(380, 240, 12, 10, h=14, top="wood_hi", legs="wood_lo")
    r.prop("side_table", f + box(382, 388, 14, 18, 242, 246, lambda k: solid(hexc("c9a24e") if k == "top" else hexc("9b7a34"))), fp)  # music box
    r.billboard("floor_lamp", bb.floor_lamp(), 318, 156, footprint=(314, 322, 152, 160))
    r.billboard("coat_rack", bb.coat_rack(), 392, 250, footprint=(388, 396, 246, 254))
    r.billboard("plant_living", bb.potted_plant(), 392, 158, footprint=(386, 398, 152, 164))
    r.light(318, 40, 158, "ffd9a0", 100)

    for (x, z) in ((245, 55), (280, 155), (360, 80), (356, 205)):
        r.ceiling_light(x, z)

    r.interact("study_desk", 212, 250, 18, 30)
    r.interact("study_shelf", 280, 310, 10, 20)
    r.interact("study_armchair", 258, 290, 76, 86)
    r.interact("boxes", 252, 310, 132, 170)
    r.interact("piano", 330, 398, 6, 60)
    r.interact("piano_bench", 312, 330, 20, 44)
    r.interact("plant", 382, 400, 66, 76)
    r.interact("tv", 326, 362, 164, 172)
    r.interact("sofa", 316, 370, 208, 218)
    r.interact("armchair", 366, 396, 186, 196)
    r.interact("music_box", 374, 396, 230, 240)
    r.interact("family_photo", 312, 320, 160, 186)
    r.interact("coats", 380, 400, 236, 246)
    r.marker("marie_sleep", 384, 188)
    r.marker("claire_bench", 322, 46)
    r.marker("claire_door", 386, 222)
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
    for (lx, lz) in ((60, 50), (150, 50), (60, 110), (150, 110)):
        r.ceiling_light(lx, lz, y=44, color="f6f2e4", strength=0.5)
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
    r.palette = "parasol"     # outdoors: "Woman with a Parasol" colours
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


# The bedroom is now a tile room you edit by hand in Godot (scenes/rooms/bedroom.tscn, see the
# README's "Making your own rooms"); bedroom() above is the old angled version, kept for reference
# and no longer built, so it can't overwrite your edits.
ROOMS = {"downstairs": downstairs, "downstairs_moved": downstairs_moved, "classroom": classroom, "garden": garden}

if __name__ == "__main__":
    for name in (sys.argv[1:] or ROOMS):
        ROOMS[name]()
