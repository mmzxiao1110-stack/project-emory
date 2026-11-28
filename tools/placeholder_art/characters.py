"""Character sprite sheets for Chapter 1, built from Claire's own Aseprite sheet.

Run from the repo root:  python tools/placeholder_art/characters.py

Every character is made by recolouring and reshaping Claire's frames, so they all walk
and breathe the same way and match her style. Each one is written as a PNG + JSON pair in
exactly the format Aseprite's "Export Sprite Sheet" produces (Array, with Tags), so
swapping in a hand-drawn version is just exporting over the same file names.

Children keep Claire's 17 x 20 size; adults are stretched to 17 x 28.
"""
import json
import os
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets", "sprites", "claire", "spr_claire_child")
OUT = os.path.join(ROOT, "assets", "sprites")
FW, FH = 17, 20

HAIR = ["#2b2b2b", "#1b1b1b", "#141414", "#000000"]            # light -> dark
SKIN = {"#fff3d5": 0, "#ffecba": 1, "#dbc58c": 2}               # highlight, base, shadow
CLOTH = ["#43294a", "#3a2440", "#34213a", "#301f35", "#2e1d33", "#2c1c31", "#28192c", "#201424"]


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*cols):
    return [hexc(c) for c in cols]


def load_source():
    img = np.array(Image.open(SRC + ".png").convert("RGBA"))
    meta = json.load(open(SRC + ".json"))
    frames = [img[:, i * FW:(i + 1) * FW].copy() for i in range(len(meta["frames"]))]
    return frames, meta


def classify(frame):
    """Labels each pixel: 'hair', 'eye', 'skin0-2', 'cloth0-7' or None."""
    h, w = frame.shape[:2]
    lab = np.full((h, w), None, object)
    hx = lambda p: "#%02x%02x%02x" % tuple(p[:3])
    for y in range(h):
        for x in range(w):
            p = frame[y, x]
            if p[3] == 0:
                continue
            c = hx(p)
            if c in SKIN:
                lab[y, x] = f"skin{SKIN[c]}"
            elif c in CLOTH:
                lab[y, x] = f"cloth{CLOTH.index(c)}"
            elif c in HAIR:
                lab[y, x] = f"hair{HAIR.index(c)}"
    # eyes: black pixels with skin on both sides (or skin left/right in side views)
    for y in range(h):
        for x in range(1, w - 1):
            if lab[y, x] == "hair3":
                l, r = lab[y, x - 1], lab[y, x + 1]
                u = lab[y - 1, x] if y > 0 else None
                if (l and l.startswith("skin") and r and r.startswith("skin")) or (l and l.startswith("skin") and u == "hair3" and r and r.startswith("skin")):
                    lab[y, x] = "eye"
    # second eye pixel of the two-pixel-tall eyes
    for y in range(1, h):
        for x in range(w):
            if lab[y, x] == "hair3" and lab[y - 1, x] == "eye":
                lab[y, x] = "eye"
    return lab


def paint(labels, palette, frame_shape):
    """palette: dict label-prefix -> list of colours (hair: 4, skin: 3, cloth: 8 or fewer, eye: 1)."""
    h, w = frame_shape
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            l = labels[y, x]
            if l is None:
                continue
            if l == "eye":
                c = palette.get("eye", [(0, 0, 0)])[0]
            else:
                kind, idx = l[:-1], int(l[-1])
                cols = palette[kind]
                c = cols[min(len(cols) - 1, idx * len(cols) // {"hair": 4, "skin": 3, "cloth": 8}[kind])]
            out[y, x, :3] = c
            out[y, x, 3] = 255
    return out


def frame_dir(i):
    return ["down", "up", "left", "right"][(i // 4) if i < 16 else ((i - 16) // 8)]


def stretch_adult(frame, labels):
    """17x20 child frame -> 17x28 adult: same head, longer body."""
    H2 = 28
    rows = list(range(11))
    rows += [11 + int(i * 5 / 9) for i in range(9)]     # torso 11-15 -> 9 rows
    rows += [16 + int(i * 3 / 7) for i in range(7)]     # legs 16-18 -> 7 rows
    rows += [19]                                        # feet
    rows = rows[:H2]
    return frame[rows], labels[rows]


def add_hair(frame, labels, d, style, hair_cols):
    """Reshapes the hair: 'pigtails', 'short', 'bouffant', 'bun', 'bald_top' (old man)."""
    f, lab = frame.copy(), labels.copy()
    h, w = lab.shape

    def set_hair(x, y, k=1):
        if 0 <= x < w and 0 <= y < h and lab[y, x] is None:
            lab[y, x] = f"hair{k}"

    hair_rows = [y for y in range(min(h, 12)) if any(l and l.startswith("hair") for l in lab[y])]
    top = hair_rows[0] if hair_rows else 0
    if style == "pigtails":
        for y in range(top + 6, top + 11):
            row = [x for x in range(w) if lab[y, x] and (lab[y, x].startswith("hair") or lab[y, x].startswith("skin"))]
            if not row:
                continue
            if d in ("down", "up"):
                set_hair(min(row) - 1, y, 1)
                set_hair(max(row) + 1, y, 2)
                if y > top + 7:
                    set_hair(min(row) - 2, y, 2)
                    set_hair(max(row) + 2, y, 3)
            elif d == "left":
                set_hair(max(row) + 1, y, 2)
            else:
                set_hair(min(row) - 1, y, 2)
        lab[top + 6, :] = [("ribbon" if (l is None and False) else l) for l in lab[top + 6, :]]
    elif style == "short":
        for y in range(top + 7, min(h, top + 12)):
            for x in range(w):
                l = lab[y, x]
                if l and l.startswith("hair"):
                    face = any(lab[y, xx] and lab[y, xx].startswith("skin") for xx in range(max(0, x - 2), min(w, x + 3)))
                    if d in ("down", "left", "right") and not face:
                        lab[y, x] = None
                    elif d == "up" and y >= top + 9:
                        lab[y, x] = "skin2"
    elif style == "bouffant":
        for y in range(top, top + 5):
            row = [x for x in range(w) if lab[y, x] and lab[y, x].startswith("hair")]
            if row:
                set_hair(min(row) - 1, y, 0)
                set_hair(max(row) + 1, y, 2)
        if top > 0:
            row = [x for x in range(w) if lab[top, x] and lab[top, x].startswith("hair")]
            for x in row[1:-1]:
                set_hair(x, top - 1, 1)
        for y in range(top + 8, min(h, top + 12)):   # shorter at the neck
            for x in range(w):
                l = lab[y, x]
                if l and l.startswith("hair") and not any(lab[y, xx] and lab[y, xx].startswith("skin") for xx in range(max(0, x - 1), min(w, x + 2))):
                    lab[y, x] = None
    elif style == "bun":
        cx = w // 2 + (2 if d == "left" else (-2 if d == "right" else 0))
        if top > 1:
            for x in range(cx - 2, cx + 2):
                set_hair(x, top - 1, 1)
                set_hair(x, top - 2, 2)
        for y in range(top + 7, min(h, top + 12)):
            for x in range(w):
                l = lab[y, x]
                if l and l.startswith("hair") and not any(lab[y, xx] and lab[y, xx].startswith("skin") for xx in range(max(0, x - 1), min(w, x + 2))):
                    lab[y, x] = None
    elif style == "old_man":
        for y in range(top, min(h, top + 12)):
            for x in range(w):
                l = lab[y, x]
                if l and l.startswith("hair"):
                    face = any(lab[y, xx] and lab[y, xx].startswith("skin") for xx in range(max(0, x - 2), min(w, x + 3)))
                    if y >= top + 7 and not face:
                        lab[y, x] = None
    return lab


def outfit(labels, adult, top_cols, bottom_cols=None, legs_skin=True, apron=None, collar=None, d="down"):
    """Splits the clothes into a top and a bottom (skirt or trousers) by row."""
    h, w = labels.shape
    pal_rows = {}
    split = 19 if adult else 15
    for y in range(h):
        for x in range(w):
            l = labels[y, x]
            if l and l.startswith("cloth"):
                idx = int(l[-1])
                if bottom_cols and y >= split:
                    if adult and legs_skin and y >= 23 and y < h - 1:
                        labels[y, x] = "leg"
                    else:
                        labels[y, x] = f"bottom{idx}"
                if apron and d == "down" and 6 <= x <= 10 and split - 4 <= y <= split + 3:
                    labels[y, x] = "apron"
                if collar and d == "down" and y in (11, 12) and 6 <= x <= 10 and (y == 11 or x in (6, 10)):
                    labels[y, x] = "collar"
    return labels


def render(lab, pal):
    h, w = lab.shape
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            l = lab[y, x]
            if l is None:
                continue
            if l in ("eye", "apron", "collar", "leg", "ribbon"):
                c = pal[l][0] if isinstance(pal[l], list) else pal[l]
            else:
                kind, idx = l[:-1], int(l[-1])
                cols = pal[kind]
                n = {"hair": 4, "skin": 3, "cloth": 8, "bottom": 8}[kind]
                c = cols[min(len(cols) - 1, idx * len(cols) // n)]
            out[y, x, :3] = c
            out[y, x, 3] = 255
    return out


def make(name, folder, pal, adult=False, hair_style=None, bottom=False, apron=False, collar=False, face_shadow=False):
    frames, meta = load_source()
    outs = []
    for i, f in enumerate(frames):
        d = frame_dir(i)
        lab = classify(f)
        if adult:
            f, lab = stretch_adult(f, lab)
        if hair_style:
            lab = add_hair(f, lab, d, hair_style, pal["hair"])
        lab = outfit(lab, adult, pal["cloth"], pal.get("bottom") if bottom else None, legs_skin=adult and "leg" in pal, apron=apron, collar=collar, d=d)
        img = render(lab, pal)
        if face_shadow:
            img = shadow_face(img, lab)
        outs.append(img)
    write_sheet(name, folder, outs, meta)


def shadow_face(img, lab):
    """Emory: the face is lost in shadow except for two small pale eyes."""
    h, w = lab.shape
    out = img.copy()
    for y in range(h):
        for x in range(w):
            l = lab[y, x]
            if l and l.startswith("skin") and y < 12:
                out[y, x, :3] = (40, 36, 44) if (x + y) % 5 else (52, 46, 56)
            if l == "eye":
                out[y, x, :3] = (214, 210, 196)
    return out


def write_sheet(name, folder, frames, meta, durations=None):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    h, w = frames[0].shape[:2]
    sheet = np.zeros((h, w * len(frames), 4), np.uint8)
    out_frames = []
    for i, f in enumerate(frames):
        sheet[:, i * w:(i + 1) * w] = f
        dur = durations[i] if durations else meta["frames"][i]["duration"]
        out_frames.append({"filename": f"{name} {i}.aseprite", "frame": {"x": i * w, "y": 0, "w": w, "h": h}, "rotated": False, "trimmed": False,
                           "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}, "sourceSize": {"w": w, "h": h}, "duration": dur})
    png = os.path.join(OUT, folder, f"spr_{name}.png")
    Image.fromarray(sheet).save(png)
    tags = meta["meta"]["frameTags"] if isinstance(meta, dict) and "meta" in meta else meta
    data = {"frames": out_frames, "meta": {"app": "tools/placeholder_art/characters.py", "image": f"spr_{name}.png", "format": "RGBA8888",
                                           "size": {"w": w * len(frames), "h": h}, "scale": "1", "frameTags": tags}}
    json.dump(data, open(os.path.join(OUT, folder, f"spr_{name}.json"), "w"), indent=1)
    print("wrote", png)


SKIN_LIGHT = ramp("#fff3d5", "#ffecba", "#dbc58c")
SKIN_WARM = ramp("#f7dcc0", "#ebc7a4", "#c99d7a")
SKIN_TAN = ramp("#e6c09a", "#d1a47c", "#a87b58")
SKIN_DEEP = ramp("#b98a64", "#9c6e4b", "#7a5236")
SKIN_PALE = ramp("#d9d6cc", "#c2bfb4", "#9e9b92")


def special_frames():
    """One-off poses: Claire asleep in bed, Marie at the piano (from behind, playing)."""
    frames, meta = load_source()
    # Claire asleep: her head on the pillow (from the idle_down frame), eyes closed, a blanket edge
    head = frames[0][:11].copy()
    lab = classify(frames[0])[:11]
    sleep = []
    for k in range(2):
        img = np.zeros((14, 17, 4), np.uint8)
        img[0:11] = head
        for y in range(11):
            for x in range(17):
                if lab[y, x] == "eye":
                    img[y, x, :3] = (219, 197, 140) if y == 7 else (255, 236, 186)
                    if y == 8:
                        img[y, x, :3] = (40, 30, 30)
        # blanket over the chin, rising and falling with breath
        top = 10 - k
        for y in range(top, 14):
            for x in range(1, 16):
                img[y, x, :3] = (142, 166, 198) if (x + y) % 8 else (120, 144, 178)
                img[y, x, 3] = 255
        for x in range(1, 16):
            img[top, x, :3] = (236, 226, 204)
        sleep.append(img)
    tags = [{"name": "sleep", "from": 0, "to": 1, "direction": "forward", "color": "#000000ff"}]
    write_sheet("claire_sleeping", "claire", sleep, tags, durations=[1400, 1400])

    # Marie at the piano, seen from the side (facing right), arms moving over the keys
    marie = json.load(open(os.path.join(OUT, "marie", "spr_marie.json")))
    sheet = np.array(Image.open(os.path.join(OUT, "marie", "spr_marie.png")).convert("RGBA"))
    base = sheet[:, 12 * 17:13 * 17].copy()  # idle_right frame 0
    playing = []
    for k in range(4):
        f = base.copy()
        f[19:, :] = 0  # sitting: the bench and piano hide the legs
        # forearms reach forward to the keys, moving a pixel up/down
        arm_y = 15 + (k % 2)
        f[arm_y - 1, 9:11, :3] = (60, 120, 112)   # sleeve
        f[arm_y - 1, 9:11, 3] = 255
        f[arm_y, 9:15, :3] = (235, 199, 164)
        f[arm_y, 9:15, 3] = 255
        f[arm_y + 1, 12:14, :3] = (201, 157, 122)
        f[arm_y + 1, 12:14, 3] = 255
        playing.append(f)
    tags = [{"name": "play", "from": 0, "to": 3, "direction": "forward", "color": "#000000ff"}]
    write_sheet("marie_piano", "marie", playing, tags, durations=[220, 260, 200, 300])


def add_sitting(name, folder):
    """Adds four poses to a finished sheet: crouch_up, sit_up (seen from behind, legs hidden by
    the chair), crouch_down, sit_down (facing you, knees bent). Built from the idle frames."""
    png = os.path.join(OUT, folder, f"spr_{name}.png")
    meta = json.load(open(os.path.join(OUT, folder, f"spr_{name}.json")))
    sheet = np.array(Image.open(png).convert("RGBA"))
    fw, fh = meta["frames"][0]["frame"]["w"], meta["frames"][0]["frame"]["h"]
    tags = meta["meta"]["frameTags"]
    first = {t["name"]: t["from"] for t in tags}
    hip = int(fh * 0.72)                # where the legs start
    new = []
    for facing in ("up", "down"):
        src = sheet[:, first["idle_" + facing] * fw:(first["idle_" + facing] + 1) * fw]
        for drop in (2, 4):             # crouching, then seated
            f = np.zeros_like(src)
            f[drop:hip + drop] = src[:hip]
            legs = src[hip:]
            if facing == "down":
                # bent knees: keep the top and bottom rows of the legs, squashed
                keep = max(1, legs.shape[0] - drop)
                idx = np.linspace(0, legs.shape[0] - 1, keep).astype(int)
                f[hip + drop:hip + drop + keep] = legs[idx][: fh - hip - drop]
            else:
                keep = max(0, legs.shape[0] - drop * 2)
                if keep:
                    f[fh - keep:] = legs[:keep]
            new.append((f"{'crouch' if drop == 2 else 'sit'}_{facing}", f))
    n0 = len(meta["frames"])
    sheet = np.concatenate([sheet] + [f for _, f in new], axis=1)
    for i, (tag, f) in enumerate(new):
        k = n0 + i
        meta["frames"].append({"filename": f"{name} {k}.aseprite", "frame": {"x": k * fw, "y": 0, "w": fw, "h": fh}, "rotated": False,
                               "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": fw, "h": fh}, "sourceSize": {"w": fw, "h": fh}, "duration": 1000})
        tags.append({"name": tag, "from": k, "to": k, "direction": "forward", "color": "#000000ff"})
    meta["meta"]["size"] = {"w": sheet.shape[1], "h": fh}
    Image.fromarray(sheet).save(png)
    json.dump(meta, open(os.path.join(OUT, folder, f"spr_{name}.json"), "w"), indent=1)


def silhouette(name, folder):
    """Emory: a solid black figure. Every animation is a single still frame (no idle motion)."""
    png = os.path.join(OUT, folder, f"spr_{name}.png")
    meta = json.load(open(os.path.join(OUT, folder, f"spr_{name}.json")))
    sheet = np.array(Image.open(png).convert("RGBA"))
    sheet[sheet[:, :, 3] > 0, :3] = 0
    Image.fromarray(sheet).save(png)
    for t in meta["meta"]["frameTags"]:
        t["to"] = t["from"]
    json.dump(meta, open(os.path.join(OUT, folder, f"spr_{name}.json"), "w"), indent=1)


if __name__ == "__main__":
    # Claire's school dress: navy blue with a white collar (recoloured from her pyjamas)
    make("claire_dress", "claire", {"hair": ramp(*HAIR), "skin": SKIN_LIGHT, "cloth": ramp("#5a6f9e", "#4d6190", "#435683", "#3b4c76", "#35456c", "#303e63", "#2a3758", "#222d4a"),
                                    "eye": [(0, 0, 0)], "collar": (242, 239, 230)}, collar=True)
    # Anna: blonde pigtails, a pink gingham dress
    make("anna", "anna", {"hair": ramp("#f2d77e", "#dcb95c", "#c49a43", "#8a6a2c"), "skin": SKIN_WARM,
                          "cloth": ramp("#f0b8c4", "#e3a3b2", "#d996a6", "#cf8b9c", "#c98395", "#c07b8d", "#b47083", "#a05f72"), "eye": [(40, 30, 30)]},
         hair_style="pigtails")
    # Marie: brown bouffant, teal dress, white apron
    make("marie", "marie", {"hair": ramp("#8a5a3a", "#6f4630", "#5a3826", "#3a241a"), "skin": SKIN_WARM,
                            "cloth": ramp("#5aa39a", "#4c9189", "#43847c", "#3c7870", "#376f68", "#326861", "#2c5e57", "#244e48"),
                            "bottom": ramp("#5aa39a", "#4c9189", "#43847c", "#3c7870", "#376f68", "#326861", "#2c5e57", "#244e48"),
                            "leg": (225, 190, 160), "apron": (242, 239, 230), "eye": [(40, 30, 30)]},
         adult=True, hair_style="bouffant", bottom=True, apron=True)
    # The teacher: grey bun, maroon cardigan, grey skirt
    make("teacher", "teacher", {"hair": ramp("#c9c5bd", "#aaa69e", "#8f8b83", "#6b6760"), "skin": SKIN_LIGHT,
                                "cloth": ramp("#9a4a52", "#8a4048", "#7f3a42", "#73343b", "#6b3037", "#632c33", "#58262d", "#481f25"),
                                "bottom": ramp("#8a8a8e", "#7c7c80", "#717175", "#68686c", "#606064", "#59595d", "#4f4f53", "#424246"),
                                "leg": (210, 190, 170), "eye": [(40, 30, 30)]},
         adult=True, hair_style="bun", bottom=True)
    # Emory: too tall for a child's desk, a dark suit, a face you can't quite see
    make("emory", "emory", {"hair": ramp("#9a9a96", "#7e7e7a", "#646460", "#46463f"), "skin": SKIN_PALE,
                            "cloth": ramp("#3a3d48", "#33363f", "#2e3039", "#2a2c34", "#272930", "#24262c", "#202227", "#191a1f"),
                            "bottom": ramp("#33363f", "#2e3039", "#2a2c34", "#272930", "#24262c", "#202227", "#1c1d22", "#16171b"),
                            "eye": [(214, 210, 196)]},
         adult=True, hair_style="old_man", bottom=True, face_shadow=True)
    # A neighbour walking her dog on the way to school
    make("neighbor", "neighbor", {"hair": ramp("#eeeae2", "#d6d2c8", "#bdb9ae", "#9a968c"), "skin": SKIN_WARM,
                                  "cloth": ramp("#7f9cc9", "#7090bd", "#6584b0", "#5c7aa4", "#57739b", "#516c92", "#4a6387", "#3d5372"),
                                  "bottom": ramp("#7f9cc9", "#7090bd", "#6584b0", "#5c7aa4", "#57739b", "#516c92", "#4a6387", "#3d5372"),
                                  "leg": (225, 200, 175), "eye": [(40, 30, 30)]},
         adult=True, hair_style="bun", bottom=True)
    # Classmates
    kids = [
        ("kid_tommy", ramp("#8a5a3a", "#6f4630", "#5a3826", "#3a241a"), SKIN_LIGHT, ramp("#7fa7c9", "#6f97b9", "#6489ab", "#5a7d9e", "#557694", "#4f6e8a", "#47647f", "#3a546b"), "short"),
        ("kid_susan", ramp("#c4683a", "#a8562f", "#8f4827", "#6b351c"), SKIN_LIGHT, ramp("#8fb87a", "#80a86c", "#749c60", "#6a9057", "#64884f", "#5d7f48", "#557440", "#466134"), "pigtails"),
        ("kid_robert", ramp("#f2d77e", "#dcb95c", "#c49a43", "#8a6a2c"), SKIN_WARM, ramp("#d9a95a", "#c99a4d", "#bb8d43", "#ae823b", "#a67b36", "#9d7331", "#91692b", "#7a5822"), "short"),
        ("kid_linda", ramp("#3a2a22", "#2e211b", "#241a15", "#140e0b"), SKIN_DEEP, ramp("#e3c06a", "#d4b25c", "#c8a651", "#bc9a48", "#b39242", "#aa8a3c", "#9e7f35", "#86692a"), None),
        ("kid_james", ramp("#2b2b2b", "#1b1b1b", "#141414", "#000000"), SKIN_TAN, ramp("#a5544a", "#954a41", "#894339", "#7d3d33", "#76392f", "#6e352b", "#643026", "#52271f"), "short"),
        ("kid_carol", ramp("#6b4a3a", "#553a2e", "#40291f", "#2a1a12"), SKIN_WARM, ramp("#b9a7c4", "#ab99b8", "#9e8cac", "#9281a1", "#8b7a9a", "#837392", "#796a87", "#665a73"), "bun"),
    ]
    for (name, hair, skin, cloth, style) in kids:
        make(name, "kids", {"hair": hair, "skin": skin, "cloth": cloth, "eye": [(30, 22, 22)]}, hair_style=style)
    special_frames()
    for (name, folder) in [("claire_dress", "claire"), ("anna", "anna"), ("marie", "marie"), ("teacher", "teacher"),
                           ("emory", "emory")] + [(k[0], "kids") for k in kids]:
        if os.path.exists(os.path.join(OUT, folder, f"spr_{name}.json")):
            add_sitting(name, folder)
    silhouette("emory", "emory")
