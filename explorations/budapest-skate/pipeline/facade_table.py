"""What the facade shader needs to know about each building: 64 bytes, four texels of RGBA32UI.

    python facade_table.py          writes BUILD/facades.pkl, the fronts of all buildings of the core (after buildings.py, buildings_walls.py, objects.py; about a minute)

The layout is written down once here (FIELDS) and exported to the game with the city index.  Which front a house gets is decided in facade_rules.py from
docs/facades.json, and for single houses in places_own.json; this file packs it into bytes.  pack_buildings.py calls table() for the buildings of one region.
"""
import collections
import functools
import hashlib
import os
import pickle
import time
from pathlib import Path

import numpy as np

import common
import facade_designs
import facade_rules as rules
import packlib as P
import places_own
from facade_rules import seed_of  # noqa: F401  (used by others under this name)

# name -> (byte offset, type).  u8 or u16, little-endian.
FIELDS = {
    "ground": (0, "u16"),        # floor 0 above sea level, cm
    "eave": (2, "u16"),          # top of the wall above floor 0, cm
    "style": (4, "u8"), "levels": (5, "u8"), "roofMat": (6, "u8"), "flags": (7, "u8"),
    "floorH": (8, "u8"),         # storey height, 1/32 m
    "groundH": (9, "u8"),        # ground floor height, 1/32 m
    "bay": (10, "u8"),           # distance between window axes, 1/32 m; 0 = no windows
    "pier": (11, "u8"),          # wall left at each end beside the window axes, 2 cm
    "seed": (12, "u16"),         # by chance, but bit 0: balconies grow from the middle (1) or from the ends (0); bits 3 to 5: place of the gate (layout.js)
    "plinth": (14, "u8"), "cornice": (15, "u8"),                               # cm, cm
    "wall": (16, "rgb"), "dirt": (19, "u8"),
    "trim": (20, "rgb"), "plaster": (23, "u8"),                                # surface of the wall: layer of the texture arrays (packlib.material_number)
    "frame": (24, "rgb"), "glass": (27, "u8"),                                 # glass: 0 clear, k = colour k of colours.glass of the style (docs/facades.json)
    "base": (28, "rgb"), "baseMat": (31, "u8"),                                # ground floor: colour, layer
    "mod1": (32, "u8"), "mod2": (33, "u8"), "modTop": (34, "u8"), "modGround": (35, "u8"),
    "door": (36, "u8"), "shop": (37, "u8"), "balcony": (38, "u8"), "balconyShare": (39, "u8"),
    "corniceKind": (40, "u8"), "courses": (41, "u8"), "quoins": (42, "u8"), "rustic": (43, "u8"),          # numbers as in docs/facades.json, profiles
    "parapet": (44, "u8"), "mod1b": (45, "u8"),
    "shopShare": (46, "u8"),     # share of the ground floor axes at the street that belong to shops, 1/255
    "awning": (47, "u8"),        # 0 none, k = colour k of ground_floor_things.awnings
    "roof": (48, "rgb"),
    "shopB": (51, "u8"),         # piece of the second kind of shop front in this house (pack_shops.py says where), 0 = all are alike
    "roofH": (52, "u16"), "lit": (54, "u8"), "curtain": (55, "u8"),
    "modYard": (56, "u8"),       # piece for the walls of the courtyard
    "use": (57, "u8"), "year": (58, "u16"), "modTopB": (62, "u8"),      # mod1b, modTopB: second piece of the first and of the last upper floor, in turn with mod1 and modTop; 0 = none
    "shut": (60, "u8"),          # piece of a shop that is closed for good, 0 = none
    "wide": (61, "u8"),          # how much wider the windows above the ground floor are than in their pieces, 1/100; 0 = as drawn
    "balconyFloors": (63, "u8"),                                               # bit k: balconies on upper floor k + 1; the last bit stands for all floors from the eighth on
}
SURFACES = ("plaster", "baseMat")                                               # fields that hold a layer of the surface textures
PIECES = ("mod1", "mod1b", "mod2", "modTop", "modTopB", "modGround", "modYard", "door", "shop", "shopB", "shut", "balcony")         # fields that hold the number of a piece
COLOURS = tuple(n for n, (_, t) in FIELDS.items() if t == "rgb")
SCALE = {"ground": 100, "eave": 100, "roofH": 100, "floorH": 32, "groundH": 32, "bay": 32, "pier": 50, "plinth": 100, "cornice": 100, "dirt": 255, "balconyShare": 255, "shopShare": 255,
         "lit": 255, "curtain": 255, "wide": 100}                                            # units of a field in one metre or in a whole; 1 for all others
SIZE = 64
FLAG_SHOPS, FLAG_COURTYARD_GALLERY, FLAG_RUIN, FLAG_LISTED, FLAG_GARAGES, FLAG_PAINTED_FOOT, FLAG_DESIGNED, FLAG_TALL_BASE = 1, 2, 4, 8, 16, 32, 64, 128          # as FLAG in layout.js
USES = ["apartments", "house", "office", "retail", "public", "church", "industrial", "garage", "hotel", "transport", "sport", "other"]
OUT = P.BUILD / "facades.pkl"


def hex_rgb(s):
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return [int(s[i:i + 2], 16) for i in (0, 2, 4)]


class Choice:
    """The numbers of the pieces (modules/*.py): the layer that pack_pieces.py gave each, 0 = plain wall.  Also knows the pieces of docs/facades.json that are not made yet."""

    def __init__(self):
        import pack_pieces
        self.layer = pack_pieces.layers()

    def number(self, name):
        return 0 if name in (None, "blank") else self.layer[name]


def put(row, name, v):
    """Writes a number in the unit of the field, or a colour [r, g, b], into the 64 bytes of a house."""
    at, t = FIELDS[name]
    if t == "rgb":
        row[at:at + 3] = np.clip(np.round(v), 0, 255)
    elif t == "u8":
        row[at] = int(min(255, max(0, round(v))))
    else:
        v = int(min(65535, max(0, round(v))))
        row[at], row[at + 1] = v & 255, v >> 8


def pack(b, f, choice, row):
    """Bytes of the front f (facade_rules.fronts) of building b, all but the height of its ground."""
    f = {"eave": b["eave"], "roofH": b["roof_h"], "roofMat": P.ROOF_MATS.index(b["roof_mat"]), "use": USES.index(b["use"] if b["use"] in USES else "other"), "year": b["year"] or 0, **f}
    f["style"] = P.STYLES.index(f["style"])
    f["flags"] = FLAG_SHOPS * f["shops"] | FLAG_COURTYARD_GALLERY * f["gallery"] | FLAG_LISTED * bool(b["landmark"] or f["known"]) | FLAG_GARAGES * (f["modGround"] in rules.GARAGES)
    f["rustic"] += rules.ABOVE_TOO * (f["jointed"] and not f["plaster"].startswith("brick"))
    own = places_own.look(b["id"])
    if set(own) - set(FIELDS) - {"paintedFoot"}:
        raise ValueError(f"places_own.json, {b['id']}: the table of houses has no {sorted(set(own) - set(FIELDS))}")
    f = {**f, **own, "flags": f["flags"] | FLAG_PAINTED_FOOT * bool({**f, **own}.get("paintedFoot")) | FLAG_DESIGNED * f.get("designed", False) | FLAG_TALL_BASE * bool(f.get("tallBase"))}
    write(row, {n: f.get(n) for n in FIELDS}, choice)
    for name, v in (b.get("look") or {}).items():                   # houses described by hand (tests): numbers in the unit of the field
        put(row, name, v if not isinstance(v, str) else choice.number(v) if name in PIECES else P.material_number(v) if name in SURFACES else hex_rgb(v))


def write(row, f, choice):
    """Writes the fields f (metres, shares, names, colours) into the 64 bytes of a house.  None: no such piece; for the other fields, leave it as it is."""
    for name, v in f.items():
        if name in PIECES:
            v = choice.number(v)
        elif v is None:
            continue
        elif name in COLOURS:
            v = hex_rgb(v)
        elif name in SURFACES:
            v = P.material_number(v)
        elif name in SCALE:
            v *= SCALE[name]
        put(row, name, v)


def side_row(row, look, choice):
    """The 64 bytes for one side of a designed house whose look differs (facade_designs.py)."""
    out, look = row.copy(), dict(look)
    jointed, switches = look.pop("jointed", None), {FLAG_PAINTED_FOOT: look.pop("paintedFoot", None), FLAG_TALL_BASE: look.pop("tallBase", None)}
    write(out, look, choice)
    at = FIELDS["rustic"][0]
    if jointed is not None:
        out[at] = out[at] & 7 | rules.ABOVE_TOO * bool(jointed)
    at = FIELDS["flags"][0]
    for bit, on in switches.items():
        if on is not None:
            out[at] = out[at] & (255 - bit) | bit * bool(on)
    return out


def rows_of(buildings, sites=None):
    """(uint8 [n, 64], fronts)"""
    choice, out = Choice(), np.zeros((len(buildings), SIZE), np.uint8)
    fronts = rules.fronts(buildings, sites)
    for b, f, row in zip(buildings, fronts, out):
        pack(b, f, choice, row)
    return out, fronts


# ---------------------------------------------------------------- the whole city

READS = ("eave", "levels", "style", "year", "color", "roof_mat", "roof_color", "roof_h", "use", "street", "landmark", "mast")          # what the rules read of a building


def mark(b):
    """Tells whether a building has changed since facades.pkl was written."""
    return seed_of(repr([b[k] for k in READS]))


def stamp():
    """Changes with everything besides the buildings that decides about the bytes: the rules, the research, the numbers of pieces and materials."""
    here, h, choice = Path(__file__).resolve().parent, hashlib.sha256(), Choice()
    numbers = [(n, choice.number(n)) for n in rules.rules().pieces] + [(n, P.material_number(n)) for n in rules.MATERIALS]
    for data in (rules.FACADES.read_bytes(), rules.SEEN.read_bytes(), (here / "facade_rules.py").read_bytes(), Path(__file__).read_bytes(), repr(numbers).encode(), places_own.FILE.read_bytes(),
                 (here / "facade_designs.py").read_bytes(), *(f.read_bytes() for f in facade_designs.files())):
        h.update(data)
    return h.hexdigest()


def city():
    """Fronts of all buildings of the core: (buildings, sites, rows, fronts)."""
    walls = P.load("walls.pkl")
    bs, sites = rules.sites(P.load("buildings.pkl"), walls, P.load("objects.pkl")["shop"])
    facade_designs.all_in({b["id"] for b in bs})
    return bs, sites, *rows_of(bs, sites)


def main():
    t = time.time()
    bs, sites, rows, fronts = city()
    tmp = OUT.with_suffix(f".{os.getpid()}")
    with open(tmp, "wb") as f:
        pickle.dump({"stamp": stamp(), "row": {b["id"]: k for k, b in enumerate(bs)}, "mark": np.array([mark(b) for b in bs], np.uint32), "rows": rows}, f, protocol=5)
    os.replace(tmp, OUT)
    wrong = collections.Counter(f["style"] for f in fronts if f["levels"] != f["data_levels"])
    print(f"{OUT}: {len(bs)} buildings in {time.time() - t:.0f} s; storeys corrected for {sum(wrong.values())}: {dict(wrong.most_common())}")


@functools.lru_cache(1)
def _load(path, _time):
    with open(path, "rb") as f:
        d = pickle.load(f)
    if d["stamp"] != stamp():
        raise RuntimeError(f"{path} was written with other rules, pieces or materials: run  python facade_table.py")
    return d


def table(buildings, gref, terrain):
    """uint8 [n, 64] for some buildings, gref: height of the ground at each of them.  Those of the core come from BUILD/facades.pkl; invented ones (h_src "test",
    tools/facade.mjs) and those outside of the core, which are only seen from afar (pack_far.py), are decided here."""
    out = np.zeros((len(buildings), SIZE), np.uint8)
    kind = np.array(["test" if b["h_src"] == "test" else b["zone"] for b in buildings])
    test, far = np.flatnonzero(kind == "test"), np.flatnonzero(kind == "outer")
    if len(test):
        out[test] = rows_of([buildings[k] for k in test])[0]
    if len(far):
        out[far] = rows_of([buildings[k] for k in far], [rules.distant_site(buildings[k]) for k in far])[0]
    if len(test) + len(far) < len(buildings):
        if not OUT.exists():
            raise FileNotFoundError(f"{OUT} is missing: run  python facade_table.py")
        d = _load(OUT, OUT.stat().st_mtime)
        for k in np.flatnonzero((kind != "test") & (kind != "outer")):
            b = buildings[k]
            at = d["row"].get(b["id"])
            if at is None or d["mark"][at] != mark(b):
                raise RuntimeError(f"{OUT} is older than buildings.pkl (building {b['id']}): run  python facade_table.py")
            out[k] = d["rows"][at]
    for row, g in zip(out, gref):
        put(row, "ground", g * SCALE["ground"])
    return out


if __name__ == "__main__":
    main()
