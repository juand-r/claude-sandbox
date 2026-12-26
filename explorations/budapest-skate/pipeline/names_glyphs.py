"""Letters for signs: one picture with all glyphs as distance fields, and their measures.

    python names_glyphs.py          writes web/data/names/glyphs.webp and glyphs.bin

The typefaces are free (SIL Open Font License, docs/sources/street.md) and lie in RAW/fonts/names.  Each glyph is drawn large, turned into the signed distance to its edge and
stored small: 128 = edge, 255 = REACH pixels inside.  web/src/world/names.js makes the plain picture for the distance from it.
"""
import functools
import unicodedata

import numpy as np
import scipy.ndimage as nd
import shapely
import shapely.affinity as aff
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

import common
import container

FONTS = common.RAW / "fonts/names"
OUT = common.DATA / "names"
EM, FINE, REACH, PAD = 64, 8, 8, 7                                  # pixels of one em in the picture; how much larger glyphs are drawn first; reach of the distance and margin round a glyph in pixels
WIDTH = 2048
WIDE = {"plate": 0.64}                                               # typefaces that are pressed together sideways, like the letters of the street name plates
# In the order of FONT in web/src/world/names_text.js.  axes: place in a variable font
FACES = [
    ("plain", "Archivo.ttf", {"wght": 640, "wdth": 100}), ("narrow", "Oswald.ttf", {"wght": 560}), ("serif", "PlayfairDisplay.ttf", {"wght": 700}), ("script", "Lobster.ttf", None),
    ("heavy", "ArchivoBlack.ttf", None), ("plate", "Besley.ttf", {"wght": 680}), ("deco", "Limelight.ttf", None), ("icon", "NotoEmoji.ttf", {"wght": 700}),
]
LETTERS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?&%+-–/()'’\"„”*#@_°|=•"
           "áéíóöőúüűÁÉÍÓÖŐÚÜŰàâäãăçèêëìïñńōřßşšžøŠŽČčŞ®")
LETTERS += "".join(sorted({c.upper() for c in LETTERS if len(c.upper()) == 1} - set(LETTERS)))          # signs in capitals
ICONS = {"cup": "☕", "wine": "🍷", "beer": "🍺", "scissors": "✂", "glasses": "👓", "tulip": "🌷", "croissant": "🥐", "book": "📖", "bicycle": "🚲", "tooth": "🦷", "masks": "🎭", "ring": "💍",
         "pizza": "🍕", "fork": "🍴", "paw": "🐾", "clover": "🍀", "flower": "🌸", "shoe": "👞", "cake": "🍰", "key": "🔑"}
DRAWN = ["cross", "arrow", "back", "ornament", "dot"]                      # made below; they stand behind the icons of the typeface
KERN_FROM = 0.012                                                  # em; smaller corrections between two letters are not stored


def cross():
    return shapely.box(0.16, 0.36, 0.84, 0.64).union(shapely.box(0.36, 0.16, 0.64, 0.84))


def arrow():
    """The arrow between the house numbers of a street name plate: pointed head, thin shaft, broad feathers; it points to the right."""
    head = shapely.Polygon([(1.62, 0.36), (1.27, 0.50), (1.33, 0.36), (1.27, 0.22)])
    tail = shapely.Polygon([(0.02, 0.52), (0.40, 0.52), (0.58, 0.385), (0.58, 0.335), (0.40, 0.20), (0.02, 0.20), (0.18, 0.36)])
    return shapely.unary_union([head, tail, shapely.box(0.5, 0.342, 1.4, 0.378)])


def back():
    return aff.scale(arrow(), -1, 1, origin=(0.82, 0.36))


def ornament():
    """Below the name on the plates of the Castle district: two leaves with a lozenge between them."""
    t = np.linspace(0, 1, 30)
    edge = 0.15 * np.sin(np.pi * t ** 1.6)
    leaf = shapely.Polygon(np.concatenate([np.column_stack([0.62 * t, 0.36 + edge]), np.column_stack([0.62 * t, 0.36 - edge])[::-1]])).buffer(0.004)
    hole = aff.translate(aff.scale(leaf, 0.45, 0.42, origin=(0.62, 0.36)), -0.11, 0)
    leaf = leaf.difference(hole).union(shapely.box(0, 0.348, 0.3, 0.372))
    middle = shapely.Polygon([(0.80, 0.30), (0.86, 0.36), (0.80, 0.42), (0.74, 0.36)])
    return shapely.unary_union([leaf, aff.scale(leaf, -1, 1, origin=(0.80, 0.36)), middle, shapely.box(0.6, 0.351, 1.0, 0.369)])


def dot():
    return shapely.Point(0.3, 0.36).buffer(0.2)


SHAPES = {"cross": cross, "arrow": arrow, "back": back, "ornament": ornament, "dot": dot}


@functools.lru_cache(None)
def face(name):
    """The typeface at the size in which its glyphs are drawn first."""
    _, file, axes = next(f for f in FACES if f[0] == name)
    path = FONTS / file
    if axes:
        cut = FONTS / f"{path.stem}_{'_'.join(f'{k}{v}' for k, v in axes.items())}.ttf"
        if not cut.exists():
            instantiateVariableFont(TTFont(path), {**{a.axisTag: a.defaultValue for a in TTFont(path)["fvar"].axes}, **axes}).save(cut)
        path = cut
    return ImageFont.truetype(str(path), EM * FINE, layout_engine=ImageFont.Layout.RAQM)


def field(mask):
    """bool picture, FINE times too large, its sides multiples of FINE -> uint8 distance field"""
    d = nd.distance_transform_edt(mask) - nd.distance_transform_edt(~mask)
    h, w = mask.shape
    d = d.reshape(h // FINE, FINE, w // FINE, FINE).mean((1, 3)) / FINE
    return np.clip(np.round(128 + d * 127 / REACH), 0, 255).astype(np.uint8)


def drawn(name, char):
    """-> (field or None for a space, left, top in em (from the pen, from the base line upwards), advance in em)"""
    if name == "shape":
        p = SHAPES[char]()
        x0, y0, x1, y1 = p.bounds
        w, h = (int(np.ceil(v * EM)) + 2 * PAD for v in (x1 - x0, y1 - y0))
        left, top = x0 * EM - PAD, y1 * EM + PAD
        im = Image.new("L", (w * FINE, h * FINE))
        pen = ImageDraw.Draw(im)
        put = lambda ring: [((x * EM - left) * FINE, (top - y * EM) * FINE) for x, y in ring.coords]
        for q in shapely.get_parts(p):
            pen.polygon(put(q.exterior), fill=255)
            for hole in q.interiors:
                pen.polygon(put(hole), fill=0)
        return field(np.asarray(im) > 127), left / EM, top / EM, x1 + x0
    f, wide = face(name), WIDE.get(name, 1.0)
    advance = f.getlength(char) / (EM * FINE) * wide
    x0, y0, x1, y1 = f.getbbox(char, anchor="ls")
    if x1 <= x0 or y1 <= y0:
        return None, 0, 0, advance
    ink = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(ink).text((-x0, -y0), char, font=f, fill=255, anchor="ls")
    x0, x1 = round(x0 * wide), round(x0 * wide) + max(1, round((x1 - x0) * wide))
    ink = ink.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR)
    left, top = int(np.floor(x0 / FINE)) - PAD, int(np.floor(y0 / FINE)) - PAD
    w, h = int(np.ceil(x1 / FINE)) + PAD - left, int(np.ceil(y1 / FINE)) + PAD - top
    im = Image.new("L", (w * FINE, h * FINE))
    im.paste(ink, (x0 - left * FINE, y0 - top * FINE))
    return field(np.asarray(im) > 127), left / EM, -top / EM, advance


def kerning(name, pairs):
    """Correction in em between two letters, for the pairs that occur in the city."""
    f, out = face(name), {}
    one = functools.lru_cache(None)(lambda c: f.getlength(c))
    for a, b in pairs:
        k = (f.getlength(a + b) - one(a) - one(b)) / (EM * FINE) * WIDE.get(name, 1.0)
        if abs(k) >= KERN_FROM:
            out[a + b] = round(k, 3)
    return out


def known(c):
    return c in LETTERS


def plain(text):
    """The text with letters that we have: accents of other languages fall away where there is no glyph, other writing systems are left out."""
    text = unicodedata.normalize("NFC", text).replace("‘", "’").replace("´", "’").replace("`", "’").replace("—", "–").replace("“", "”")
    out = "".join(c if known(c) else "".join(x for x in unicodedata.normalize("NFD", c) if known(x)) for c in text)
    return " ".join(out.split()).strip(" -–|,")


def main(pairs):
    OUT.mkdir(parents=True, exist_ok=True)
    glyphs = []                                                    # (face, char, field, left, top, advance)
    for i, (name, _, _) in enumerate(FACES):
        cmap = TTFont(FONTS / FACES[i][1]).getBestCmap()
        chars = list(ICONS.values()) if name == "icon" else [c for c in LETTERS]
        missing = [c for c in chars if ord(c) not in cmap]
        if missing:
            raise ValueError(f"{name} has no glyph for {missing}")
        glyphs += [(i, c, *drawn(name, c)) for c in chars]
        if name == "icon":
            glyphs += [(i, c, *drawn("shape", c)) for c in DRAWN]
    # shelves, the tallest glyphs first
    order = sorted((k for k, g in enumerate(glyphs) if g[2] is not None), key=lambda k: (-glyphs[k][2].shape[0], k))
    place, x, y, tall = {}, 0, 0, 0
    for k in order:
        h, w = glyphs[k][2].shape
        if x + w > WIDTH:
            x, y, tall = 0, y + tall, 0
        place[k], x, tall = (x, y), x + w, max(tall, h)
    height = -(-(y + tall) // 64) * 64
    sheet = np.zeros((height, WIDTH), np.uint8)
    rec = np.zeros((len(glyphs), 7), np.int16)                     # x, y, w, h in pixels; left, top, advance in 1/1000 em
    for k, (_, _, f, left, top, advance) in enumerate(glyphs):
        if f is not None:
            (px, py), (h, w) = place[k], f.shape
            sheet[py:py + h, px:px + w] = f
            rec[k, :4] = px, py, w, h
        rec[k, 4:] = np.round(np.array([left, top, advance]) * 1000)
    Image.fromarray(sheet).save(OUT / "glyphs.webp", lossless=True, quality=100, method=6)
    names = {**{v: k for k, v in ICONS.items()}}
    faces = []
    for i, (name, _, _) in enumerate(FACES):
        mine = [k for k, g in enumerate(glyphs) if g[0] == i]
        entry = {"name": name, "first": mine[0], "chars": [names.get(glyphs[k][1], glyphs[k][1]) for k in mine]}
        if name != "icon":
            f = face(name)
            entry["cap"] = round(-f.getbbox("H", anchor="ls")[1] / (EM * FINE), 3)
            entry["x"] = round(-f.getbbox("x", anchor="ls")[1] / (EM * FINE), 3)
            entry["kern"] = kerning(name, pairs)
            entry["chars"] = "".join(entry["chars"])
        faces.append(entry)
    size, _ = container.write(OUT / "glyphs.bin", {"em": EM, "reach": REACH, "pad": PAD, "width": WIDTH, "height": height, "faces": faces}, {"glyph": rec})
    print(f"{len(glyphs)} glyphs, picture {WIDTH} x {height}, {(OUT / 'glyphs.webp').stat().st_size / 1e3:.0f} KB, measures {size / 1e3:.0f} KB")


if __name__ == "__main__":
    import pack_names
    main(pack_names.pairs())
