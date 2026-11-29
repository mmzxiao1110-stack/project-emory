"""Makes faces face the camera in the characters' normal maps.

The Pixel Art Lighter's "Create Normal" shapes a sprite like a rounded body, so an 8-pixel-wide
face gets a left half and a right half. Lit from one side, the other half goes dark and the face
looks broken. This sets every skin pixel (and the eyes and mouth between them) to face straight
at the camera, so faces are lit evenly; hair and clothes keep their shape. The sprite itself is
never changed, only its <name>_n.png.

  python tools/pixel_lighter/flat_faces.py                     every character
  python tools/pixel_lighter/flat_faces.py path/to/spr_x.png    just these

Run it after make_normals.js. Skin colours are listed in tools/palette/skin.json.
"""
import glob
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(HERE, "..", "palette"))
from recolour import skin_mask  # noqa: E402


def flatten(sprite_path):
    normal_path = sprite_path[:-4] + "_n.png"
    if not os.path.exists(normal_path):
        return False
    art = np.array(Image.open(sprite_path).convert("RGBA")).astype(int)
    n = np.array(Image.open(normal_path).convert("RGBA"))
    m = skin_mask(art)
    n[m, 0], n[m, 1], n[m, 2] = 128, 128, 255
    Image.fromarray(n, "RGBA").save(normal_path)
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or [f for f in glob.glob(os.path.join(ROOT, "assets", "sprites", "*", "spr_*.png"))
                             if not f.endswith(("_n.png", "_in.png", "_out.png"))]
    for f in files:
        if flatten(f):
            print("flattened faces in", os.path.relpath(f[:-4] + "_n.png", ROOT))
