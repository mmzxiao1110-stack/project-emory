"""Recolours pictures into one of the game's Monet palettes, writing new files next to the
originals (the originals are never changed).

  tools/palette/house.json      36 colours from the cosy room picture (the house, indoors)
  tools/palette/interior.json   20 colours from "Interior, after Dinner" (the old house look)
  tools/palette/parasol.json    16 colours from "Woman with a Parasol" (outside)

  python tools/palette/recolour.py interior sprite.png            -> sprite_in.png
  python tools/palette/recolour.py parasol  sprite.png            -> sprite_out.png
  python tools/palette/recolour.py interior a.png --out b.png
  python tools/palette/recolour.py interior --keep-skin sprite.png   (faces keep their colour)

Each pixel becomes the nearest palette colour as the eye sees it (in OKLab, which compares
brightness and colour the way we perceive them). Transparent pixels stay transparent.
"""
import json
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SUFFIX = {"interior": "_in", "house": "_in", "parasol": "_out", "walk": "_out"}
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def load_palette(name):
    cols = json.load(open(os.path.join(HERE, name + ".json")))["colours"]
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cols], float)


def _lin(c):
    c = c / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def oklab(rgb):
    r, g, b = [_lin(rgb[..., i]) for i in range(3)]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


def recolour(rgba, palette, dither=0.0, fit_light=False, mute=1.0):
    """rgba: (h, w, 4) array 0..255. fit_light: stretch the picture's brightness onto the
    palette's own range first (good for whole scenes). mute: scale colourfulness (1 = as is).
    dither: 0 for flat sprites, ~0.5 to soften steps with an ordered pattern."""
    rgba = np.asarray(rgba, float)
    h, w = rgba.shape[:2]
    a = rgba[..., 3] if rgba.shape[2] == 4 else np.full((h, w), 255.0)
    lab = oklab(rgba[..., :3])
    P = oklab(palette)
    on = a > 0
    if fit_light and on.any():
        L = lab[..., 0]
        lo, hi = np.percentile(L[on], 2), np.percentile(L[on], 99.5)
        lab[..., 0] = P[:, 0].min() + (np.clip(L, lo, hi) - lo) / max(1e-6, hi - lo) * (P[:, 0].max() - P[:, 0].min())
    lab[..., 1:] *= mute
    d = ((lab[:, :, None, :] - P[None, None]) ** 2).sum(-1)
    idx = np.argsort(d, axis=2)
    i1, i2 = idx[..., 0], idx[..., 1]
    if dither > 0:
        d1 = np.take_along_axis(d, i1[..., None], 2)[..., 0] ** 0.5
        d2 = np.take_along_axis(d, i2[..., None], 2)[..., 0] ** 0.5
        yy, xx = np.mgrid[0:h, 0:w]
        i1 = np.where((d1 / np.maximum(d1 + d2, 1e-6) * 2 * dither) > B4[yy % 4, xx % 4], i2, i1)
    out = np.zeros((h, w, 4))
    out[..., :3] = palette[i1]
    out[..., 3] = a
    return out


def skin_colours():
    """The skin colours in tools/palette/skin.json, as a set of (r, g, b)."""
    cols = json.load(open(os.path.join(HERE, "skin.json")))["colours"]
    return {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in cols}


def skin_mask(rgba):
    """True where a pixel is skin, plus the eyes and mouth between skin pixels on a row."""
    rgba = np.asarray(rgba)
    skin = np.zeros(rgba.shape[:2], bool)
    for c in skin_colours():
        skin |= (rgba[..., 0] == c[0]) & (rgba[..., 1] == c[1]) & (rgba[..., 2] == c[2]) & (rgba[..., 3] > 0)
    filled = skin.copy()
    for d in (1, 2, 3):
        left = np.zeros_like(skin)
        right = np.zeros_like(skin)
        left[:, d:] = skin[:, :-d]
        right[:, :-d] = skin[:, d:]
        filled |= left & right & (rgba[..., 3] > 0)
    return filled


def recolour_file(name, src, dst=None, keep_skin=False, **kw):
    dst = dst or src[:-4] + SUFFIX.get(name, "_" + name) + ".png"
    img = np.array(Image.open(src).convert("RGBA"), float)
    out = recolour(img, load_palette(name), **kw)
    if keep_skin:
        m = skin_mask(img.astype(int))
        out[m] = img[m]
    Image.fromarray(out.astype(np.uint8), "RGBA").save(dst)
    return dst


if __name__ == "__main__":
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        args = args[:i] + args[i + 2:]
    keep = "--keep-skin" in args
    args = [a for a in args if a != "--keep-skin"]
    pal = args[0]
    for f in args[1:]:
        print("wrote", recolour_file(pal, f, out, keep_skin=keep))
