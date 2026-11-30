"""Placeholder art for the tile-based rooms (classic RPG camera: straight on, looking down).
Everything here is meant to be redrawn by hand in Aseprite; keep the file names and sizes.

  python tools/placeholder_art/tiles.py

Writes:
  assets/tiles/house_tiles.png    the tileset, a grid of 16 x 16 tiles (see TILES below)
  assets/props/<name>.png         one picture per piece of furniture, drawn front-on with a strip
                                  of its top; the bottom-middle of the picture is where it stands
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TILES_DIR = os.path.join(ROOT, "assets", "tiles")
PROPS_DIR = os.path.join(ROOT, "assets", "props")
hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
# colours from tools/palette/house.json (the cosy room picture)
INK, INK2 = hx("0d0d02"), hx("373d30")
WALL, WALL_LIT, WALL_SH, WALL_DK = hx("ecd0ac"), hx("eadec9"), hx("dac6ad"), hx("c3ae8a")
WOOD_L, WOOD, WOOD_M, WOOD_D, WOOD_DD = hx("c29555"), hx("b88d52"), hx("ab844b"), hx("7c5c31"), hx("5c3613")
BROWN, BROWN_D = hx("734e25"), hx("5c3613")
SLATE_L, SLATE, SLATE_D = hx("7a837d"), hx("666e6a"), hx("51534f")
GREY_L, GREY = hx("b0a898"), hx("8e9693")
PINK, PINK_L, TEAL, MINT, LEAF = hx("cd4685"), hx("e0b0c0"), hx("5dabb4"), hx("93bd9d"), hx("7ba27f")
YELLOW, ORANGE, PALE, PALE2 = hx("dea03e"), hx("98551f"), hx("eadec9"), hx("c6d4c4")

# The tileset: (column, row) in the grid -> what it is. The Godot tileset
# (assets/tiles/house_tiles.tres) gives the wall tiles a collision box.
TILES = {
    (0, 0): "floor boards",
    (1, 0): "floor boards (other plank)",
    (2, 0): "wall, upper",
    (3, 0): "wall, lower (with the skirting)",
    (4, 0): "wall top / outline (the thick edge of the room)",
    (5, 0): "doorway threshold",
    (6, 0): "tiles (kitchen, bathroom)",
    (7, 0): "carpet",
}


def tileset():
    T = 16
    im = Image.new("RGBA", (T * 8, T * 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def r(c, rr, x, y, w, h, col):
        d.rectangle((c * T + x, rr * T + y, c * T + x + w - 1, rr * T + y + h - 1), fill=col)
    for c, (a, b) in ((0, (WOOD, WOOD_L)), (1, (WOOD_M, WOOD))):
        for k in range(2):                       # two planks per tile
            y = k * 8
            r(c, 0, 0, y, 16, 8, a if k == 0 else b)
            r(c, 0, 0, y, 16, 1, WOOD_L if k == 0 else hx("c0a276"))
            r(c, 0, 0, y + 7, 16, 1, WOOD_D)
        r(c, 0, 9 if c == 0 else 4, 0, 1, 8, WOOD_D)
        r(c, 0, 3 if c == 0 else 12, 8, 1, 8, WOOD_D)
    r(2, 0, 0, 0, 16, 16, WALL)                  # wall, upper
    r(2, 0, 0, 0, 16, 1, WALL_LIT)
    r(3, 0, 0, 0, 16, 16, WALL)                  # wall, lower with skirting
    r(3, 0, 0, 10, 16, 5, WALL_DK)
    r(3, 0, 0, 10, 16, 1, WALL_LIT)
    r(3, 0, 0, 15, 16, 1, WOOD_DD)
    r(4, 0, 0, 0, 16, 16, WALL_DK)               # the thick edge of the room
    r(4, 0, 0, 0, 16, 2, WALL_LIT)
    r(5, 0, 0, 0, 16, 16, WOOD_M)                # doorway threshold
    r(5, 0, 0, 0, 16, 2, WOOD_DD)
    r(6, 0, 0, 0, 16, 16, PALE)                  # tiles
    r(6, 0, 0, 7, 16, 1, GREY_L); r(6, 0, 7, 0, 1, 16, GREY_L)
    r(7, 0, 0, 0, 16, 16, GREY)                  # carpet
    r(7, 0, 0, 0, 16, 1, GREY_L)
    os.makedirs(TILES_DIR, exist_ok=True)
    im.save(os.path.join(TILES_DIR, "house_tiles.png"))


def furniture(name, w, h, top_h, front, top, side=None, outline=INK2, extra=None):
    """A placeholder piece: front face, a strip of its top, a darker right edge, an outline."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=outline)
    if top_h > 0:
        d.rectangle((1, 1, w - 2, top_h), fill=top)
    d.rectangle((1, top_h + 1, w - 2, h - 2), fill=front)
    if side:
        d.rectangle((w - 3, top_h + 1, w - 2, h - 2), fill=side)
    if extra:
        extra(d, w, h)
    os.makedirs(PROPS_DIR, exist_ok=True)
    im.save(os.path.join(PROPS_DIR, name + ".png"))


def props():
    def wardrobe(d, w, h):
        d.line((w // 2, 5, w // 2, h - 3), fill=INK2)
        for x0 in (3, w // 2 + 2):
            d.rectangle((x0, 8, x0 + w // 2 - 6, h - 6), outline=WALL_DK)
        d.point((w // 2 - 2, h // 2)); d.rectangle((w // 2 - 3, h // 2, w // 2 - 2, h // 2 + 1), fill=YELLOW)
        d.rectangle((w // 2 + 2, h // 2, w // 2 + 3, h // 2 + 1), fill=YELLOW)
    furniture("wardrobe", 28, 44, 3, BROWN, WOOD_L, BROWN_D, extra=wardrobe)

    def cabinet(d, w, h):
        for y in (12, 17):
            d.line((2, y, w - 3, y), fill=BROWN_D)
        for y in (10, 15, 20):
            d.rectangle((w // 2 - 1, y, w // 2, y), fill=YELLOW)
        d.rectangle((4, 0, 11, 5), fill=YELLOW)          # the lamp, sitting on top
    furniture("cabinet", 24, 24, 4, WOOD, WOOD_L, WOOD_M, extra=cabinet)

    def cabinet_d4(d, w, h):                             # day 4: labels on the drawers and a pill box
        cabinet(d, w, h)
        for y in (13, 18):
            d.rectangle((4, y, 9, y + 1), fill=PALE)
        d.rectangle((14, 1, 20, 3), fill=TEAL)
    furniture("cabinet_d4", 24, 24, 4, WOOD, WOOD_L, WOOD_M, extra=cabinet_d4)

    def bed(d, w, h):
        d.rectangle((1, 1, w - 2, 8), fill=BROWN)        # headboard
        d.rectangle((4, 11, w - 5, 18), fill=PALE)       # pillow
        for y in range(22, h - 4, 7):                    # a patchwork quilt
            for x in range(2, w - 2, 8):
                d.rectangle((x, y, x + 7, y + 6), fill=[PINK_L, TEAL, YELLOW, MINT][(x // 8 + y // 7) % 4])
        d.rectangle((1, h - 4, w - 2, h - 2), fill=BROWN_D)
    furniture("bed", 34, 58, 0, PALE2, PALE2, extra=bed)

    def bed_d4(d, w, h):                                 # day 4: a plain cover and a rail, like for an old person
        d.rectangle((1, 1, w - 2, 8), fill=BROWN)
        d.rectangle((4, 11, w - 5, 18), fill=PALE)
        d.rectangle((2, 21, w - 3, h - 5), fill=hx("c6d4c4"))
        d.line((2, 21, w - 3, 21), fill=PALE)
        d.rectangle((1, 22, 2, h - 8), fill=GREY_L)       # the rail
        d.rectangle((1, h - 4, w - 2, h - 2), fill=BROWN_D)
    furniture("bed_d4", 34, 58, 0, PALE2, PALE2, extra=bed_d4)

    def table(d, w, h):
        d.rectangle((2, h - 6, 4, h - 2), fill=BROWN_D); d.rectangle((w - 5, h - 6, w - 3, h - 2), fill=BROWN_D)
    furniture("table", 44, 22, 10, WOOD, WOOD_L, extra=table)
    furniture("chair", 12, 18, 3, BROWN, WOOD_L, BROWN_D)

    def piano(d, w, h):
        d.rectangle((3, 8, w - 4, 11), fill=PALE)
        for x in range(4, w - 4, 3):
            d.line((x, 8, x, 10), fill=INK)
    furniture("piano", 46, 30, 6, INK2, SLATE_D, INK, outline=INK, extra=piano)

    def sofa(d, w, h):
        d.rectangle((3, 10, w // 2 - 1, 15), fill=SLATE_L); d.rectangle((w // 2 + 1, 10, w - 4, 15), fill=SLATE_L)
    furniture("sofa", 44, 20, 8, SLATE, SLATE_L, SLATE_D, extra=sofa)

    def tv(d, w, h):
        d.rectangle((3, 4, w - 9, h - 8), fill=SLATE_D); d.rectangle((4, 5, w - 10, 8), fill=SLATE)
        d.rectangle((w - 7, 6, w - 5, 7), fill=YELLOW)
    furniture("tv", 28, 24, 2, BROWN, WOOD_L, BROWN_D, extra=tv)

    def stove(d, w, h):
        d.rectangle((3, 1, 7, 3), fill=ORANGE); d.rectangle((w - 8, 1, w - 4, 3), fill=ORANGE)
        d.rectangle((3, 9, w - 4, h - 4), fill=SLATE_D)
    furniture("stove", 20, 22, 4, PALE, GREY_L, GREY, extra=stove)

    def fridge(d, w, h):
        d.line((1, 14, w - 2, 14), fill=GREY); d.rectangle((w - 4, 6, w - 4, 10), fill=GREY)
    furniture("fridge", 16, 38, 2, PALE, PALE2, GREY_L, extra=fridge)

    def sink(d, w, h):
        d.rectangle((6, 1, w - 7, 4), fill=GREY); d.rectangle((w // 2, 0, w // 2, 1), fill=GREY)
    furniture("sink", 30, 20, 5, WOOD, PALE2, WOOD_M, extra=sink)

    def bookshelf(d, w, h):
        for row in range(4):
            y = 5 + row * 9
            d.line((1, y + 8, w - 2, y + 8), fill=INK)
            for x in range(2, w - 2):
                if (x + row) % 5:
                    d.line((x, y + 2 + (x * 7 + row) % 3, x, y + 7), fill=[PINK, TEAL, YELLOW, PALE, MINT][(x // 2 + row) % 5])
    furniture("bookshelf", 20, 42, 2, INK2, SLATE_D, INK, outline=INK, extra=bookshelf)

    # things on the wall and on the floor (no collision)
    def window(name="window", w=28, h=22):
        im = Image.new("RGBA", (w, h), PALE)
        d = ImageDraw.Draw(im)
        d.rectangle((2, 2, w - 3, h - 3), fill=SLATE_D)
        d.rectangle((2, 2, w - 3, 7), fill=SLATE)
        d.line((w // 2, 2, w // 2, h - 3), fill=PALE); d.line((2, h // 2, w - 3, h // 2), fill=PALE)
        im.save(os.path.join(PROPS_DIR, name + ".png"))
    window()
    im = Image.new("RGBA", (24, 16), INK2)                 # the Monet: water lilies
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, 21, 13), fill=TEAL)
    for (x, y) in ((4, 5), (10, 8), (16, 4), (14, 10)):
        d.rectangle((x, y, x + 3, y + 1), fill=MINT)
    d.rectangle((17, 5, 18, 5), fill=PINK_L)
    im.save(os.path.join(PROPS_DIR, "monet.png"))
    for subject, colours in (("garden", (MINT, YELLOW)), ("mom", (PINK_L, BROWN)), ("house", (PALE, ORANGE))):
        im = Image.new("RGBA", (14, 12), PALE)              # Claire's painting, taped to the wall
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 13, 11), outline=WALL_DK)
        d.rectangle((3, 3, 10, 8), fill=colours[0]); d.rectangle((5, 5, 8, 8), fill=colours[1])
        im.save(os.path.join(PROPS_DIR, f"kid_painting_{subject}.png"))
    im = Image.new("RGBA", (64, 34), ORANGE)                # a rug
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 33), outline=WOOD_DD)
    d.rectangle((3, 3, 60, 30), outline=WALL)
    for x in range(8, 58, 8):
        d.line((x, 6, x, 27), fill=WALL)
    im.save(os.path.join(PROPS_DIR, "rug.png"))
    im = Image.new("RGBA", (12, 20), (0, 0, 0, 0))          # a potted plant
    d = ImageDraw.Draw(im)
    d.rectangle((3, 13, 8, 19), fill=ORANGE, outline=WOOD_DD)
    for (x, y, w_, h_) in ((0, 4, 5, 4), (6, 2, 5, 4), (3, 0, 5, 5), (1, 8, 4, 4), (7, 7, 4, 4)):
        d.rectangle((x, y, x + w_, y + h_), fill=LEAF, outline=hx("373d30"))
    im.save(os.path.join(PROPS_DIR, "plant.png"))


if __name__ == "__main__":
    tileset()
    props()
    print("wrote", TILES_DIR, "and", PROPS_DIR)
