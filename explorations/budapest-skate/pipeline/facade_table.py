"""What the facade shader needs to know about each building: 64 bytes, four texels of RGBA32UI.

The layout is written down once here (FIELDS) and exported to the game with the city index.
Values come from docs/facades.json (research on Budapest's facades), chosen for each building from its style, year and a seed that
depends only on its id, so the city looks the same after every run.
"""
import colorsys
import json
import zlib

import numpy as np

import common
import packlib as P
from modules import base as modules

# name -> (byte offset, type).  u8 or u16, little-endian.
FIELDS = {
    "ground": (0, "u16"),        # floor 0 above sea level, cm
    "eave": (2, "u16"),          # top of the wall above floor 0, cm
    "style": (4, "u8"), "levels": (5, "u8"), "roofMat": (6, "u8"), "flags": (7, "u8"),
    "floorH": (8, "u8"),         # storey height, 1/32 m
    "groundH": (9, "u8"),        # ground floor height, 1/32 m
    "bay": (10, "u8"),           # distance between window axes, 1/32 m
    "pier": (11, "u8"),          # wall left at each end beside the window axes, 2 cm
    "seed": (12, "u16"), "plinth": (14, "u8"), "cornice": (15, "u8"),          # cm, cm
    "wall": (16, "rgb"), "dirt": (19, "u8"),
    "trim": (20, "rgb"), "plaster": (23, "u8"),                                # surface of the wall: layer of the texture arrays (packlib.material_number)
    "frame": (24, "rgb"), "glass": (27, "u8"),
    "base": (28, "rgb"), "baseMat": (31, "u8"),                                # ground floor: colour, layer
    "mod1": (32, "u8"), "mod2": (33, "u8"), "modTop": (34, "u8"), "modGround": (35, "u8"),
    "door": (36, "u8"), "shop": (37, "u8"), "balcony": (38, "u8"), "balconyShare": (39, "u8"),
    "corniceKind": (40, "u8"), "courses": (41, "u8"), "quoins": (42, "u8"), "rustic": (43, "u8"),
    "parapet": (44, "u8"), "mod1b": (45, "u8"), "sign": (46, "u8"), "awning": (47, "u8"),
    "roof": (48, "rgb"), "roofKind": (51, "u8"),
    "roofH": (52, "u16"), "lit": (54, "u8"), "curtain": (55, "u8"),
    "modYard": (56, "u8"),       # piece for the walls of the courtyard
    "use": (57, "u8"), "year": (58, "u16"), "street": (60, "u16"), "modTopB": (62, "u8"),      # mod1b, modTopB: second piece of the first and of the last upper floor, in turn with mod1 and modTop; 0 = none
    "balconyFloors": (63, "u8"),                                               # bit k: balconies on upper floor k + 1; the last bit stands for all floors from the eighth on
}
SURFACES = ("plaster", "baseMat")                                               # fields that hold a layer of the surface textures
PIECES = ("mod1", "mod1b", "mod2", "modTop", "modTopB", "modGround", "modYard", "door", "shop", "balcony")         # fields that hold the number of a piece
SIZE = 64
FLAG_SHOPS, FLAG_COURTYARD_GALLERY, FLAG_RUIN, FLAG_LISTED = 1, 2, 4, 8
USES = ["apartments", "house", "office", "retail", "public", "church", "industrial", "garage", "hotel", "transport", "sport", "other"]


def seed_of(id_):
    return zlib.crc32(str(id_).encode())


def hex_rgb(s):
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return [int(s[i:i + 2], 16) for i in (0, 2, 4)]


# First version, replaced by docs/facades.json when that file exists.
DEFAULT = {
    "wall": ["#d9c49a", "#cdb48a", "#c9b79c", "#b9a88c", "#d6cbb5", "#c7a77b", "#a99f8f", "#bfae95", "#d8b98c", "#b7a58a"],
    "roof": {"tile_red": "#8a4b38", "tile_brown": "#6b4a3c", "tile_grey": "#5f5c5a", "slate": "#4b4e55", "metal_green": "#6f9a88", "metal_grey": "#7d8285",
             "metal_red": "#7c3f38", "bitumen": "#4a4a4c", "gravel": "#7f7b74", "concrete": "#8b8880", "glass": "#8fa3ad", "grass": "#5d6b45"},
}


class Choice:
    """Picks facade pieces (modules/*.py) by role and tags.  Returns the layer number that pack_pieces.py gave the piece, 0 = plain wall.  number(name) also knows pieces
    that are not made yet."""

    def __init__(self):
        import pack_pieces
        self.layer = layer = pack_pieces.layers()
        self.by_role = {}
        for m in modules.load():
            self.by_role.setdefault(m.role, []).append((layer[m.name], set(m.tags)))

    def number(self, name):
        return self.layer[name]

    def __call__(self, role, style, r):
        have = self.by_role.get(role, [])
        fit = [k for k, tags in have if style in tags] or [k for k, _ in have]
        return fit[r.integers(len(fit))] if fit else 0


def table(buildings, gref, terrain):
    """uint8 [n, 64]"""
    choice = Choice()
    n = len(buildings)
    out = np.zeros((n, SIZE), np.uint8)

    def put(i, name, v):
        at, t = FIELDS[name]
        if t == "rgb":
            out[i, at:at + 3] = np.clip(np.round(v), 0, 255)
        elif t == "u8":
            out[i, at] = int(np.clip(round(v), 0, 255))
        else:
            v = int(np.clip(round(v), 0, 65535))
            out[i, at], out[i, at + 1] = v & 255, v >> 8

    for i, b in enumerate(buildings):
        r = np.random.default_rng(seed_of(b["id"]))
        style, levels = b["style"], max(1, int(b["levels"]))
        old = style in ("eclectic", "secession", "baroque", "palace", "villa")
        eave = b["eave"]
        g = min(eave, 4.6 if old and levels > 1 else 3.4)
        fh = (eave - g - (0.9 if old else 0.3)) / max(1, levels - 1) if levels > 1 else eave
        put(i, "ground", gref[i] * 100)
        put(i, "eave", eave * 100)
        put(i, "style", P.STYLES.index(style))
        put(i, "levels", levels)
        put(i, "roofMat", P.ROOF_MATS.index(b["roof_mat"]))
        put(i, "floorH", fh * 32)
        put(i, "groundH", g * 32)
        put(i, "bay", (r.uniform(2.6, 3.4) if old else r.uniform(2.8, 3.8)) * 32)
        put(i, "pier", r.uniform(0.1, 0.5) / 0.02)
        put(i, "seed", seed_of(b["id"]) & 65535)
        put(i, "plinth", 60)
        put(i, "cornice", 70 if old else 20)
        wall = hex_rgb(b["color"]) if b.get("color") else np.array(hex_rgb(DEFAULT["wall"][r.integers(10)])) * r.uniform(0.85, 1.08)
        put(i, "wall", wall)
        put(i, "dirt", r.uniform(20, 160) if old else r.uniform(10, 90))
        put(i, "trim", np.minimum(255, np.array(wall) * 1.12 + 8))
        put(i, "frame", [[235, 232, 225], [92, 62, 42], [60, 66, 60], [120, 84, 58]][r.integers(4)])
        put(i, "base", np.array(wall) * r.uniform(0.7, 0.95))
        roof = hex_rgb(b["roof_color"]) if b.get("roof_color") else np.array(hex_rgb(DEFAULT["roof"][b["roof_mat"]])) * r.uniform(0.85, 1.12)
        put(i, "roof", roof)
        put(i, "roofH", b["roof_h"] * 100)
        put(i, "lit", r.uniform(20, 90))
        put(i, "use", USES.index(b["use"]) if b["use"] in USES else 11)
        put(i, "year", b["year"] or 0)
        put(i, "flags", (FLAG_SHOPS if old and levels > 2 and r.random() < 0.5 else 0) | (FLAG_COURTYARD_GALLERY if old and levels > 1 else 0))
        upper = choice("upper", style, r)
        for name, role in (("mod1", None), ("mod2", None), ("modTop", None), ("modGround", None), ("modYard", None), ("door", "gate"), ("shop", "shop"), ("balcony", "balcony")):
            put(i, name, choice(role, style, r) if role else upper)
        put(i, "balconyShare", r.uniform(0, 160) if levels > 2 else 0)
        put(i, "balconyFloors", 255 if not old else 1 | (r.random() < 0.4) << 1 | (r.random() < 0.12) << 2)
        put(i, "corniceKind", 1 if old else 3)
        put(i, "courses", r.integers(0, 8) if old else 0)
        put(i, "rustic", int(r.random() < 0.6) if old else 0)
        put(i, "curtain", r.uniform(60, 200))
        surface = {"industrial_brick": "brick_red", "panel": "concrete_washed", "industrial_shed": "metal_corrugated", "box": "metal_painted"}.get(style, "plaster_weathered" if old else "plaster_smooth")
        for name in SURFACES:
            put(i, name, P.material_number(surface))
        for name, v in (b.get("look") or {}).items():               # houses described by hand (tests, known houses)
            put(i, name, v if not isinstance(v, str) else choice.number(v) if name in PIECES else P.material_number(v) if name in SURFACES else hex_rgb(v))
    return out
