"""Colour lists for facades.json: swatches of the 13 colour classes, and what they give for each style.

The shares of the classes were counted by eye on 749 house fronts (labels.py).  The swatches are pixels of the walls of the same
houses: pictures whose asphalt is neutral, stray light taken away, brightness set so that white window paint reflects 78 %.
Last step: BLUE.  Asphalt (b* about -1 in the pictures, +3 to +5 in reflectance tables) and white window frames (-0.5 against +2) are
both too blue, because much of the light in a street comes from the sky.  All swatches are moved by the same amount.
"""
import json

import numpy as np
from skimage.color import lab2rgb

import colours as K
import commons as C

NAMES = dict(W="white", G="light grey", D="dark, sooty grey", C="cream", B="beige", Y="yellow", O="ochre, orange", T="brown", P="pink, salmon", R="red render", K="red or brown brick", L="yellow brick", N="green", U="blue")
BLUE = 3.0                  # shift in b*
ENOUGH = 15                 # counted fronts from which the count is used instead of the estimate in rules.py
MAX = 5                     # swatches for one class
# walls of rectified or 960 px pictures, chosen by eye, for classes with few usable thumbnails: class -> [(hex, house)]
EXTRA = json.loads((C.HERE / "walls_by_eye.json").read_text()) if (C.HERE / "walls_by_eye.json").exists() else {}
# 18 of 28 blocks on the contact sheet have bare panels; many pictures are ten years old and painting goes on, so 55 % is used
PANEL = [["#a39b90", .21, "bare washed concrete"], ["#8f8981", .17, "bare washed concrete"], ["#b3aa9c", .17, "bare washed concrete"], ["#e2dfd6", .12, "painted white"], ["#ddd2b4", .11, "painted cream"],
         ["#dcc488", .07, "painted yellow"], ["#d3aa8c", .06, "painted salmon"], ["#bccab4", .05, "painted light green"], ["#b4c5d0", .04, "painted light blue"]]
PANEL_ACCENT = [["#c9913f", .18], ["#b5613f", .20], ["#7da48b", .17], ["#7f9db5", .17], ["#8c8f91", .15], ["#d8c06a", .13]]
PANEL_PARAPET = [["#d6d2c8", .30], ["#8f8a82", .20], ["#b4653a", .12], ["#7e9a86", .10], ["#6f8ca3", .10], ["#c8a24e", .08], ["#8c3f38", .05], ["#5c6266", .05]]
NEW_PANEL = [["#c29c68", .30], ["#6e6a66", .20], ["#7b5338", .20], ["#9b675c", .10], ["#8fa06a", .10], ["#b8b3aa", .10]]
WOOD = [["#3f2d22", .38], ["#6a4429", .22], ["#2f4537", .18], ["#6d6c68", .08], ["#5a2a2b", .07], ["#1f2123", .07]]
IRON = [["#26282a", .50], ["#2d3b33", .20], ["#5a5d5f", .18], ["#6b4634", .12]]
SIGN = [["#f0eee8", .20], ["#23262a", .22], ["#a62a2a", .16], ["#234f86", .11], ["#d9a21b", .09], ["#2f6b45", .09], ["#7a2f2a", .07], ["#c9c5bb", .06]]
SHUTTER = [["#e6e4de", .55], ["#c9bfa8", .20], ["#8c8f91", .15], ["#6d4b34", .10]]
CERAMIC = [["#4f7a5c", .30], ["#c08a3a", .25], ["#7a3a34", .20], ["#2f5b86", .15], ["#d8cfb8", .10]]
FRAME = dict(white="#dedcd6", cream="#d9cfb8", brown="#5b4032", oxblood="#5a2f2a", oak="#8a6238", green="#33493c", grey="#6b6d6e", anthracite="#33373a", red="#8c3038", blue="#3f5a75", alu="#9ea2a4")


def calibrated(hexa):
    """Swatch without the blue of the sky light."""
    rgb = lab2rgb((K.lab_of(hexa) + [0, 0, BLUE])[None, None])[0, 0]
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in np.clip(rgb, 0, 1))


def _raw():
    d = json.loads((C.HERE / "palettes_raw.json").read_text())
    return d["counts"], {c: [h for h, *_ in v] for c, v in d["swatches"].items()}


def _groups(hexes, k):
    """k representative colours by k-means in Lab: [hex, share], the darkest first."""
    lab = np.array([K.lab_of(h) for h in hexes])
    k = min(k, len(hexes))
    q = np.linspace(0, len(lab) - 1, k).round().astype(int)
    centre = lab[np.argsort(lab[:, 0])][q]
    for _ in range(25):
        own = np.argmin(np.linalg.norm(lab[:, None] - centre[None], axis=2), 1)
        centre = np.array([lab[own == i].mean(0) if (own == i).any() else centre[i] for i in range(k)])
    out = []
    for i in range(k):
        if (own == i).any():
            best = np.argmin(np.linalg.norm(lab - centre[i], axis=1))
            out.append([hexes[best], round(float((own == i).mean()), 2)])
    return out


_CACHE = {}


def classes():
    if not _CACHE:
        _, sw = _raw()
        for c, name in NAMES.items():
            some = [calibrated(h) for h in sw.get(c, []) + [h for h, _ in EXTRA.get(c, [])]]
            if not some:
                raise ValueError(f"no swatch for class {c}")
            lab = np.array([K.lab_of(h) for h in some])
            _CACHE[c] = dict(name=name, swatches=_groups(some, MAX), n=len(some), lab_mean=lab.mean(0).round(1).tolist(), lab_sd=lab.std(0).round(1).tolist())
    return _CACHE


def of_style(style, d):
    cls, out = classes(), {}
    if "PANEL" in d["wall"]:
        out["wall"] = [[h, w] for h, w, _ in PANEL]
        out["wall_schemes"] = dict(bare=[[h, w] for h, w, s in PANEL if s.startswith("bare")], painted=[[h, w] for h, w, s in PANEL if s.startswith("painted")], accent=PANEL_ACCENT,
                                   note="45 % painted: ground colour plus one accent on stair strips, loggias or top storeys")
    else:
        counted = _raw()[0].get(style, {})
        enough = sum(counted.values()) >= ENOUGH
        share = counted if enough else d["wall"]
        total = sum(share.values())
        out["wall"] = [[h, round(n / total * w, 4)] for c, n in share.items() for h, w in cls[c]["swatches"]]
        out["wall_classes"] = {cls[c]["name"]: round(n / total, 3) for c, n in share.items()}
        out["wall_n"] = total if enough else 0
    out["wall_how"] = "classes counted by eye, swatches measured" if out.get("wall_n") else "classes estimated from the contact sheet of the style, swatches measured"
    out["trim_rule"] = d["trim"]
    out["frame"] = [[FRAME[k], w] for k, w in d["frame"].items()]
    out["frame_names"] = d["frame"]
    out["base_rule"] = d["base"]
    if "glass" in d:
        out["glass"] = d["glass"]
    return out


def of_piece(p):
    mats = {q["mat"] for q in p["parts"]} | ({"frame"} if any(o.get("joinery") for o in p["openings"]) else set()) | ({"wood"} if any(o["fill"] == "door" for o in p["openings"]) else set())
    rule = dict(wall="wall colour of the house", trim="trim colour of the house, see trim_rule of the style", stone="grey limestone #a59c8c, or the base colour of the house", frame="frame colour of the house, see the style",
                glass="dark, #1c2226 with reflection", wood=WOOD, iron=IRON, sign=SIGN)
    out = {m: rule[m] for m in ("wall", "trim", "stone", "frame", "glass", "wood", "iron", "sign") if m in mats}
    pal = {q.get("palette") for q in p["parts"]} - {None}
    if "panel_parapet" in pal:
        out["parapet"] = PANEL_PARAPET
    if "new_panel" in pal:
        out["panel"] = NEW_PANEL
    if any(q.get("colour") == "ceramic" for q in p["parts"]):
        out["ceramic"] = CERAMIC
    return out
