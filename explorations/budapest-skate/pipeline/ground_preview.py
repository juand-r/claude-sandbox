"""Map-like pictures of the ground partition: BUILD/preview/ground/<name>.png, 0.25 m per pixel.

Usage: ground_preview.py name[:half_size_m[:pixels_per_m]] ...      names are in PLACES, or "lat,lon"
"""
import pickle
import sys

import cv2
import numpy as np
import shapely

from common import BUILD, REGION, to_local
from ground_net import CACHE
from ground_sources import CLASSES

OUT = BUILD / "preview" / "ground"
PLACES = {
    "oktogon": (47.50530, 19.06340), "deak": (47.4975, 19.0545), "castle": (47.5020, 19.0335),
    "szell": (47.5070, 19.0245), "moricz": (47.4775, 19.0470), "rozsadomb": (47.5195, 19.0210),
    "kelenfold": (47.4655, 19.0330), "obuda": (47.5410, 19.0430), "blaha": (47.4966, 19.0702),
    "clark": (47.4983, 19.0405), "hosok": (47.5149, 19.0779), "zuglo": (47.5170, 19.1080),
    "kobanya": (47.4650, 19.1650), "vorosmarty": (47.4966, 19.0503), "szabadsag": (47.5040, 19.0508),
    "kossuth": (47.5065, 19.0470), "nyugati": (47.5103, 19.0560), "gellert": (47.4840, 19.0530),
    "lanchid": (47.4990, 19.0437), "margit_hid": (47.5143, 19.0430), "arpad_hid": (47.5370, 19.0540),
    "florian": (47.5420, 19.0400), "erzsebet_hid": (47.4911, 19.0480),
}
# colours as red, green, blue; close to what the surfaces look like from above
COLOUR = {
    "yard": (178, 196, 140), "grass": (140, 184, 104), "forest": (92, 140, 80), "scrub": (128, 156, 92),
    "water": (120, 160, 196), "road": (112, 112, 118), "sidewalk": (190, 186, 180), "plaza": (222, 208, 180),
    "setts": (156, 140, 126), "path": (214, 196, 150), "ballast": (140, 122, 110), "tram_paved": (140, 134, 150),
    "tram_grass": (110, 170, 90), "dirt": (186, 160, 120), "sand": (236, 220, 160), "pitch": (90, 170, 130),
    "parking": (134, 134, 142), "concrete": (170, 170, 166), "court": (206, 196, 186), "playground": (226, 160, 120),
    "rock": (160, 156, 148), "garden": (190, 120, 140), "cemetery": (150, 176, 140), "bridge_deck": (120, 110, 130),
    "stairs": (200, 120, 190),
}
HOUSE_COLOUR = (92, 80, 76)


class Canvas:
    def __init__(self, e, n, half, ppm):
        self.e0, self.n1, self.ppm, self.half = e - half, n + half, ppm, half
        self.size = int(2 * half * ppm)
        self.box = shapely.box(e - half, n - half, e + half, n + half)
        self.img = np.full((self.size, self.size, 3), 255, np.uint8)

    def px(self, c):
        return np.round(np.column_stack(((c[:, 0] - self.e0) * self.ppm, (self.n1 - c[:, 1]) * self.ppm))
                        * 16).astype(np.int32)

    def poly(self, g, rgb):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon" and not p.is_empty:
                rings = [self.px(shapely.get_coordinates(r)) for r in shapely.get_rings(p)]
                cv2.fillPoly(self.img, rings, rgb[::-1], cv2.LINE_AA, 4)

    def line(self, g, rgb, width_m=0.0):
        w = max(1, int(round(width_m * self.ppm)))
        for p in shapely.get_parts(g):
            c = shapely.get_coordinates(p)
            if len(c) > 1:
                cv2.polylines(self.img, [self.px(c)], False, rgb[::-1], w, cv2.LINE_AA, 4)

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(OUT / f"{name}.png"), self.img)
        print(OUT / f"{name}.png")


def regions_in(box):
    e0, n0, e1, n1 = box.bounds
    return [(rx, rn) for rx in range(int(e0 // REGION), int(e1 // REGION) + 1)
            for rn in range(int(n0 // REGION), int(n1 // REGION) + 1)]


def place(arg):
    name, *rest = arg.split(":")
    lat, lon = PLACES[name] if name in PLACES else map(float, name.split(","))
    half = float(rest[0]) if rest else 160.0
    label = name.replace(",", "_") + (f"_{rest[0]}m" if rest else "")
    return label, *to_local(lon, lat), half, float(rest[1]) if len(rest) > 1 else 4.0


MARK_COLOUR = {"white": (252, 252, 252), "yellow": (250, 205, 40)}
LINE_COLOUR = {"fence": (30, 90, 40), "wall": (120, 60, 30), "railing": (20, 60, 160)}


def draw(c, r, lines=True):
    """Draw one stored region or one bridge (see docs/sources/ground.md for the format) on the canvas."""
    for part in ("poly", "poly_outside"):
        for name, polys in r.get(part, {}).items():
            g = np.array(polys, object)
            for p in g[shapely.intersects(g, c.box)]:
                c.poly(p, COLOUR[name])
    if not lines:
        return
    e0, n0, e1, n1 = c.box.bounds

    def seen(xy):
        return (xy[:, 0].max() > e0) and (xy[:, 0].min() < e1) and (xy[:, 1].max() > n0) and (xy[:, 1].min() < n1)

    for m in r["marking"]:
        if seen(m["poly"]):
            c.poly(shapely.polygons(m["poly"]), MARK_COLOUR[m["color"]])
    for k in r["rail"]:
        if seen(k["line"]):
            c.line(shapely.linestrings(k["line"]), (40, 40, 60), 0.07)
    for k in r["kerb"]:
        if seen(k["line"]):
            for q in range(len(k["h"]) - 1):                     # dark: full height, orange: lowered, pale: no stone
                low = min(k["h"][q], k["h"][q + 1]) < 0.055
                colour = (200, 200, 150) if k["kind"] == "edge" else (240, 130, 40) if low else (50, 50, 54)
                c.line(shapely.linestrings(k["line"][q:q + 2]), colour, 0.12)
    for kind, colour in LINE_COLOUR.items():
        for k in r.get(kind, []):
            if seen(k["line"]):
                c.line(shapely.linestrings(k["line"]), (150, 90, 160) if k["id"] == "guess" else colour, 0.2)


if __name__ == "__main__":
    import ground
    import ground_decks
    for a in sys.argv[1:]:
        name_, e_, n_, half_, ppm_ = place(a)
        c_ = Canvas(e_, n_, half_, ppm_)
        c_.img[:] = HOUSE_COLOUR[::-1]
        found = [ground.region(*r_) for r_ in regions_in(c_.box)]
        for r_ in found:
            draw(c_, r_)
        bridges = ground_decks.load()["deck"]
        near = [bridges[k_] for k_ in np.flatnonzero(shapely.intersects(c_.box, [d_["outline"] for d_ in bridges]))]
        for d_ in sorted(near, key=lambda d_: d_["layer"]):
            c_.line(shapely.boundary(d_["outline"]), (20, 20, 20), 0.9)
            draw(c_, d_)
        c_.save(name_)
