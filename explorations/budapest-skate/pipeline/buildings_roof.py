"""Step 7 of the building model: shape, height, material and colour of the roofs.

Tags come first (roof:shape, roof:height, roof:angle, roof:levels, roof:material, roof:colour, building:colour), unless the aerial photograph plainly contradicts them. Where they are missing, the photograph says what
the roof is (roofs_table.py): flat or not, its covering and its colour. How a roof slopes, where the photograph does not say it for sure, is drawn from the shapes that OpenStreetMap records for buildings of the same
style (SHAPES). The height follows from the width of the building and the usual pitch of the style. In the first run there is no photograph yet: then form and covering are drawn from the shares of the style.
"""
import colorsys
import re

import numpy as np
from PIL import ImageColor

import buildings_geom

SHAPE_OF_TAG = {
    "flat": "flat", "gabled": "gabled", "hipped": "hipped", "half-hipped": "half-hipped", "mansard": "mansard", "gambrel": "mansard", "pyramidal": "pyramidal", "cone": "pyramidal",
    "conical": "pyramidal", "skillion": "skillion", "shed": "skillion", "lean_to": "skillion", "monopitched": "skillion", "dome": "dome", "onion": "onion", "round": "round",
    "barrel": "round", "sawtooth": "saw", "saw": "saw", "quadruple_saltbox": "mansard", "double_saltbox": "mansard", "saltbox": "gabled", "side_hipped": "hipped",
    "side_half-hipped": "half-hipped", "hipped-and-gabled": "half-hipped", "crosspitched": "gabled", "bellcast_gable": "gabled", "half_dome": "dome", "spherical": "dome",
    "butterfly": "flat", "pitched": "gabled", "dutch_hipped": "half-hipped", "dutch_gabled": "half-hipped", "gabled_row": "saw", "mono_pitched": "skillion"}

# Share of the shapes among tagged buildings of each style, smoothed by hand; (style, large?) where size matters.
SHAPES = {
    "eclectic": {"gabled": .70, "hipped": .20, "mansard": .06, "half-hipped": .02, "flat": .02}, "secession": {"gabled": .62, "hipped": .24, "mansard": .14},
    "palace": {"hipped": .48, "gabled": .32, "mansard": .16, "flat": .04}, "baroque": {"gabled": .66, "hipped": .30, "mansard": .04},
    "modern30": {"flat": .40, "gabled": .30, "hipped": .26, "mansard": .04}, "socreal": {"gabled": .46, "hipped": .32, "flat": .19, "mansard": .03},
    "slab60": {"flat": .87, "gabled": .08, "hipped": .05}, "panel": {"flat": .985, "gabled": .015}, "new_res": {"flat": .78, "gabled": .10, "hipped": .08, "mansard": .04},
    "new_office": {"flat": .95, "skillion": .03, "gabled": .02}, "villa": {"hipped": .40, "gabled": .22, "flat": .14, "mansard": .11, "half-hipped": .06, "pyramidal": .07},
    "house": {"gabled": .54, "hipped": .24, "flat": .08, "half-hipped": .08, "pyramidal": .03, "mansard": .03}, "shed": {"flat": .50, "gabled": .27, "skillion": .17, "pyramidal": .06},
    "box": {"flat": .80, "gabled": .14, "hipped": .04, "round": .02}, "industrial_shed": {"flat": .46, "gabled": .44, "skillion": .06, "saw": .02, "round": .02},
    "industrial_brick": {"gabled": .66, "flat": .22, "saw": .07, "hipped": .05}, "church": {"gabled": .8, "hipped": .2}, "glasshouse": {"gabled": .8, "round": .2}}
PITCH = {"eclectic": 37, "secession": 40, "palace": 33, "baroque": 41, "modern30": 26, "socreal": 31, "slab60": 24, "panel": 20, "new_res": 27, "new_office": 14, "villa": 38,
         "house": 37, "shed": 20, "box": 10, "industrial_shed": 13, "industrial_brick": 27, "church": 48, "glasshouse": 26}     # degrees
MAX_HEIGHT = {"palace": 8.0, "church": 11.0, "eclectic": 6.5, "secession": 7.0}          # m, of pitched roofs; others:
MAX_HEIGHT_OTHER = 5.5
FLAT_HEIGHT = 0.0
ATTIC = 2.7              # m per tagged roof storey

# Materials: style -> pitched roofs, flat roofs
MATERIALS = {
    "eclectic": {"tile_brown": .40, "tile_red": .38, "metal_grey": .10, "slate": .05, "tile_grey": .07}, "secession": {"tile_red": .52, "tile_brown": .33, "metal_grey": .06, "slate": .09},
    "palace": {"tile_brown": .30, "tile_red": .25, "slate": .22, "metal_green": .10, "metal_grey": .13}, "baroque": {"tile_red": .70, "tile_brown": .28, "tile_grey": .02},
    "modern30": {"tile_red": .42, "tile_brown": .33, "tile_grey": .15, "metal_grey": .10}, "socreal": {"tile_red": .50, "tile_brown": .38, "tile_grey": .12},
    "slab60": {"tile_brown": .40, "tile_red": .25, "tile_grey": .15, "metal_grey": .20}, "panel": {"tile_brown": .4, "tile_red": .3, "metal_red": .3},
    "new_res": {"tile_brown": .34, "tile_red": .26, "tile_grey": .18, "metal_grey": .22}, "new_office": {"metal_grey": .8, "glass": .2},
    "villa": {"tile_red": .42, "tile_brown": .34, "tile_grey": .10, "slate": .14}, "house": {"tile_red": .38, "tile_brown": .30, "tile_grey": .20, "slate": .06, "metal_red": .03, "metal_grey": .03},
    "shed": {"tile_grey": .25, "tile_red": .20, "metal_grey": .25, "bitumen": .30}, "box": {"metal_grey": .80, "metal_red": .10, "tile_brown": .10},
    "industrial_shed": {"metal_grey": .62, "tile_grey": .23, "metal_red": .08, "bitumen": .07}, "industrial_brick": {"tile_red": .32, "tile_brown": .24, "tile_grey": .22, "metal_grey": .12, "bitumen": .10},
    "church": {"tile_red": .38, "tile_brown": .22, "slate": .20, "metal_green": .12, "metal_grey": .08}, "glasshouse": {"glass": 1}}
FLAT_MATERIALS = {"new_res": {"gravel": .50, "bitumen": .38, "grass": .12}, "new_office": {"gravel": .48, "bitumen": .27, "concrete": .15, "grass": .10}, "panel": {"bitumen": .72, "gravel": .28},
                  "slab60": {"bitumen": .68, "gravel": .32}, "box": {"bitumen": .45, "gravel": .30, "metal_grey": .25}, "industrial_shed": {"bitumen": .60, "metal_grey": .30, "gravel": .10},
                  "glasshouse": {"glass": 1}, "shed": {"bitumen": .70, "metal_grey": .15, "concrete": .15}}
FLAT_OTHER = {"bitumen": .65, "gravel": .25, "concrete": .10}
MATERIAL_OF_TAG = {"tar_paper": "bitumen", "asphalt": "bitumen", "bitumen": "bitumen", "asphalt_shingle": "bitumen", "glass": "glass", "acrylic_glass": "glass", "grass": "grass", "plants": "grass",
                   "eternit": "tile_grey", "slate": "slate", "concrete": "concrete", "stone": "concrete", "gravel": "gravel", "copper": "metal_green", "thatch": "tile_brown", "wood": "tile_brown",
                   "zinc": "metal_grey", "plastic": "metal_grey", "membrane": "metal_grey", "solar_panels": "metal_grey"}
TILES, SHEETS = {"roof_tiles", "tiles", "tile", "brick", "ceramic"}, {"metal", "metal_sheet", "steel", "aluminium", "tin", "iron"}
TILED = ("tile_red", "tile_brown", "tile_grey", "slate")         # these never lie on a flat roof
NEAREST = {"tile_red": (150, 72, 50), "tile_brown": (104, 72, 56), "tile_grey": (100, 98, 96)}
NEAREST_METAL = {"metal_grey": (125, 130, 135), "metal_green": (100, 150, 130), "metal_red": (130, 50, 45)}
# A mapper who writes "yellow" means yellow plaster, not the pure screen colour. Plain names stand for these tones:
WALLS = {"white": "#eeebe2", "yellow": "#e2c47c", "red": "#a65443", "green": "#8da583", "blue": "#7f9bb8", "orange": "#d99b5f", "pink": "#e2b8ac", "brown": "#8a6450", "maroon": "#74403a",
         "black": "#3b3b3d", "grey": "#9b9a96", "beige": "#e0d3b4", "lightyellow": "#eee2b2", "tan": "#cdb48a", "lightgrey": "#c9c8c4", "silver": "#b9bbbd", "purple": "#8d7492", "lime": "#a9bd7a",
         "teal": "#5f8d8b", "aqua": "#93bfc2", "fuchsia": "#b1748f", "olive": "#8f8b5e", "navy": "#46536e", "firebrick": "#934739", "cream": "#f0e6c8", "ochre": "#c9924e", "terracotta": "#b5644a",
         "brick": "#9c5a46", "rose": "#dfb0a6", "yellowish": "#e4d59a", "greenish": "#9fae96", "butter": "#ecdcaa", "darkyellow": "#c9a55a", "whitebrown": "#d8cbb6", "limestone": "#d5cbb4",
         "lightbrown": "#b5926c", "darkred": "#7c3a34", "graphite": "#4a4c50"}
ROOFS = {"red": "#99503d", "brown": "#74503f", "green": "#7da394", "black": "#3f3f42", "white": "#d6d5d0", "grey": "#858482", "maroon": "#6f3c34", "salmon": "#b4705c", "silver": "#a7abae",
         "lightgrey": "#bdbdb9", "blue": "#667c94", "orange": "#b06a48", "yellow": "#c0a56c", "pink": "#b98d80", "navy": "#4a5568", "teal": "#6c9791", "darkred": "#7a3d34", "firebrick": "#8f4a3a",
         "brick": "#96533f", "graphite": "#46484c", "copper": "#7da394", "terracotta": "#a55a42"}
LIMITS = {"wall": (0.50, 0.30, 0.95), "roof": (0.58, 0.30, 0.80)}      # what is believed at most: saturation of red to ochre tones, of all others, brightness
WARM = (340 / 360, 48 / 360)


def colour(text, what="wall"):
    """'#rrggbb' of a colour tag, None if it says nothing usable. Glaring values are toned down."""
    if not text:
        return None
    t = text.split(";")[0].strip().lower().replace(" ", "").replace("_", "").replace("-", "").replace("gray", "grey")
    names = WALLS if what == "wall" else ROOFS
    if t in names:
        return names[t]
    if re.fullmatch(r"[0-9a-f]{6}|[0-9a-f]{3}", t):
        t = "#" + t
    if not (re.fullmatch(r"#[0-9a-f]{3}([0-9a-f]{3})?", t) or t in ImageColor.colormap):
        return None
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in ImageColor.getrgb(t)[:3]))
    warm, other, bright = LIMITS[what]
    s, v = min(s, warm if h > WARM[0] or h < WARM[1] else other), min(v, bright)
    return "#%02x%02x%02x" % tuple(round(255 * x) for x in colorsys.hsv_to_rgb(h, s, v))


def pick(shares, dice):
    """Entry of a dict of shares for a number between 0 and 1."""
    total = 0
    for k, v in shares.items():
        total += v
        if dice < total:
            return k
    return k


MAST_ROOFS = {"water_tower": "pyramidal", "tower": "pyramidal", "gasometer": "dome"}      # all others are flat
MAST_COLOURS = {"concrete": "#b3afa6", "brick": "#96583f", "masonry": "#96583f", "stone": "#b5a88e", "metal": "#a9adb0", "steel": "#a9adb0"}
BRICK_CHIMNEY = MAST_COLOURS["brick"]


def mast_colour(tags):
    """Colour of a chimney, tank or tower after its material. Chimneys without one are of brick."""
    material = tags.get("building:material") or tags.get("material")
    return MAST_COLOURS.get(material, BRICK_CHIMNEY if buildings_geom.mast(tags) == "chimney" else MAST_COLOURS["concrete"])


def shape_of(tags, own, style, kind, k, s, period, dice, seen=None):
    """Roof shape and whether it is from a tag. seen: roofs_table.Seen, None in the first run."""
    t = own.get("roof:shape") or (tags.get("roof:shape") if kind != "part" else None)
    if t in SHAPE_OF_TAG and not (seen and seen.contradicts_shape(k, SHAPE_OF_TAG[t])):
        return SHAPE_OF_TAG[t], True
    mast = buildings_geom.mast(tags)
    if mast:
        return MAST_ROOFS.get(mast, "flat"), False
    if kind == "part" and s["area"][k] < 60 and style in ("church", "palace"):
        return ("pyramidal" if dice < .7 else "flat"), False
    shares = dict(SHAPES[style])
    if seen and seen.knows(k) and style != "glasshouse":
        found = seen.shape(k)
        if found != "pitched":
            return found, False
        shares.pop("flat", None)
    area, width, ratio = s["area"][k], 2 * s["inradius"][k], s["length"][k] / max(s["width"][k], 1)
    simple = s["fill"][k] > 0.88 and s["yard"][k] < 5
    if t == "many":
        shares.pop("flat", None)
    if "flat" in shares and width > 26 and style not in ("box", "industrial_shed", "industrial_brick", "church"):
        shares["flat"] += 3                                         # too deep for a pitched roof
    if "flat" in shares and style in ("house", "villa", "modern30") and period == "N":
        shares["flat"] += .30
    if style == "modern30" and s["contact"][k] < .1 and area < 450:
        shares["hipped"] += .3
    if "pyramidal" in shares and not (simple and ratio < 1.25 and s["contact"][k] < .1):
        shares.pop("pyramidal")
    elif "pyramidal" in shares:
        shares["pyramidal"] += .12
    if s["contact"][k] > .1 and "half-hipped" in shares:             # a house between fire walls has no free ends
        shares["gabled"] = shares.get("gabled", 0) + shares.pop("half-hipped")
    if style == "industrial_shed" and area > 3000 or style == "industrial_brick" and area > 1500:
        shares["saw"] = shares.get("saw", 0) + .10
    if style == "shed" and s["contact"][k] > .15:
        shares["skillion"] += .4
    total = sum(shares.values())
    return pick({a: b / total for a, b in shares.items()}, dice), False


def height_of(tags, own, shape, style, k, s, dice):
    """Height of the roof above the eave."""
    if shape == "flat":
        return FLAT_HEIGHT
    for key in ("roof:height", "building:roof:height"):
        v = buildings_geom.metres(own, key)
        if v and 0.2 < v < 60:
            return v
    r = s["inradius"][k]
    angle = buildings_geom.metres(own, "roof:angle")
    if shape in ("dome", "round", "onion"):
        h = {"dome": 1.0, "round": 0.55, "onion": 2.0}[shape] * r
        return float(np.clip(h, 0.5, 25))
    pitch = angle if angle and 3 <= angle <= 75 else PITCH[style] + 6 * (dice - .5)
    top = MAX_HEIGHT.get(style, MAX_HEIGHT_OTHER)
    if shape == "pyramidal":
        if s["area"][k] < 90 and style in ("church", "palace"):
            return float(np.clip(2.6 * r, 1.5, 14))                 # spire
        return float(np.clip(np.tan(np.radians(pitch)) * r, .5, top))
    if shape == "skillion":
        return float(np.clip(np.tan(np.radians(min(pitch, 15))) * 2 * r, .3, 3.5))
    if shape == "saw":
        return float(np.clip(2.4 + dice, 1.5, 3.4))
    if shape == "mansard":
        h = np.clip(0.75 * r, 2.4, 4.6)
    else:
        h = np.tan(np.radians(pitch)) * r
    lv = buildings_geom.number(own.get("roof:levels") or "")
    if lv and lv >= 1 and not angle:
        h = max(h, min(lv, 3) * ATTIC)
        top = max(top, min(lv, 3) * ATTIC + 1.5)
    return float(np.clip(h, .5, top))


def material_of(tags, own, shape, style, dice, area, seen=None, k=None):
    """Material and colour ('#rrggbb' or None). seen: roofs_table.Seen, None in the first run; k: number of the piece."""
    c, flat = colour(own.get("roof:colour") or tags.get("roof:colour"), "roof"), shape == "flat"
    m = (own.get("roof:material") or tags.get("roof:material") or "").split(";")[0].strip().lower()
    seen = seen if seen and seen.knows(k) and style != "glasshouse" else None
    agrees = seen.believes(k, c) if seen and c else None
    if agrees is False:
        c = None
    there = seen.covering(k, flat) if seen else None
    tone = lambda material: seen.clean(k, material, flat) if seen and (agrees or not c) else c
    rgb = lambda material: np.array(ImageColor.getrgb(tone(material)))
    nearest = lambda table: min(table, key=lambda x: np.sum((rgb(x) - np.array(table[x])) ** 2.0))
    if m in MATERIAL_OF_TAG and not (flat and MATERIAL_OF_TAG[m] in TILED):
        material = MATERIAL_OF_TAG[m]
    elif m in TILES and not flat:
        material = there if there in TILED else nearest(NEAREST) if seen or c else pick({"tile_red": .6, "tile_brown": .4}, dice)
    elif m in SHEETS:
        material = there if there in NEAREST_METAL else nearest(NEAREST_METAL) if seen or c else "metal_grey"
    elif shape in ("dome", "onion") or shape == "pyramidal" and style in ("church", "palace") and area < 90:
        material = nearest(NEAREST_METAL) if seen or c else "metal_green" if dice < .6 else "slate" if dice < .85 else "metal_grey"
    elif seen:
        material = there
    elif flat:
        material = pick(FLAT_MATERIALS.get(style, FLAT_OTHER), dice)
    elif c:
        material = "metal_green" if rgb("any")[1] > rgb("any")[0] + 12 else nearest(NEAREST)
    else:
        material = pick(MATERIALS[style], dice)
    return material, tone(material)
