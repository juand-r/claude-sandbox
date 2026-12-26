"""Rakoczi Bridge (until 2011 Lagymanyosi hid), 1992-1995, Tibor Sigrai.            run: python landmarks/rakoczi_bridge.py

Frame: x along the bridge to Pest, y upstream, z = 0 at the water, 96.5 m above the sea.

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, L = laser points, O = OpenStreetMap):
  length 494.8 m, width 30.6 m (W); spans 49.4 + 4 x 98.52 + 49.4 m (D); five masts between the tram tracks at x = 197.2, 99.3, 0.2, -98.9, -196.1 and y = -3.4 to -2.1 (O);
  masts 35 m high (W), with the mirrors 36 m above the deck; braces leave the mast 12 m above the deck and meet it 23 m to each side; mast 3.2 m, mirror 6 m wide seen from the side (D).
Altitude of the road: 114.2 m near the mast on the Buda side (L); the underside of the girder is level at 110.52 m (D). The road is drawn with a camber of 0.15 m over the river
  and falls by 0.4 m over the end spans; ramps to the terrain follow.
Measured on photographs, 10 percent: mirrors reach 8 m to each side of the mast (05), railing leans outwards by 0.5 m, posts every 2.4 m (06), piers 14 m wide with a flared head (02).
Guessed: section of the box girder (09 shows a dark red box with slanting sides).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, halved, beside, FOOTWAY, WATER, Road, bar, bars, battered, drape, edge_of, loft, meet, nose, scaled, strips, wall_to_ground  # noqa: E402

E, N, FRONT = 2047.96, -3232.38, 181.8
site = Site(E, N, FRONT)
MASTS = [(197.2, -3.4), (99.3, -3.3), (0.2, -3.0), (-98.9, -2.3), (-196.1, -2.1)]
PIERS = (197.05, 98.52, 0.0, -98.52, -197.05)
END = 247.0
SOUTH, NORTH = -15.45, 15.15                                       # edges of the deck
UNDER = 110.52 - WATER


NAME = "Rákóczi híd"                                               # of the deck on the map
CITY = tuple(float(np.median(edge_of(site, NAME, s, np.linspace(-14, 14, 9)))) for s in (-1, 1))      # ends of the mapped deck, 247.4 m from the middle; the terrain lies 1.8 m lower in Buda and 0.7 m higher in Pest


def road_line():
    x = np.linspace(-END, END, 31)
    u = np.abs(x)
    alt = np.where(u <= 197, 114.35 - 0.15 * (u / 197) ** 2, 114.2 - 0.008 * (u - 197))
    return Road(list(zip(x, alt)) + [(f * abs(c), float(alt[0]) - 0.004) for f, c in zip((-1, 1), CITY)])


road = road_line()
# decks of their own on the map beside the middle line: the cycle track, the second track, the second roadway
WALKS = [[(-247.2, 12.2), (-173.3, 11.3), (247.3, 12.6)], [(-247.4, -4.6), (247.5, -6.5)], [(-247.5, -10.6), (247.6, -11.7)]]
CORNERS = {-1: (-15.65, 14.65), 1: (-15.35, 15.65)}                 # y of the corners of the mapped deck
LINES = [road.deck(), *[beside(road.deck(), w) for w in WALKS]]
PADS = [p for s in (-1, 1) for p in meet(site, NAME, LINES, s, *CORNERS[s], x=CITY[s > 0], slope=0.05, keep=shapely.box(-400, SOUTH - 1, 400, NORTH + 1))]


def materials(k):
    k.material("red", "#a8403a", pattern="none", vary=0.07, rough=0.5)
    k.material("box", "#7c3a33", pattern="panes", size=(4.1, 2.0), line=0.03, color2="#54251f", vary=0.12, rough=0.65)
    k.material("rail", "#cfd0cb", pattern="none", vary=0.06, rough=0.55)
    k.material("edge", "#bdbdb6", pattern="seams", size=(2.4, 1.0), line=0.03, color2="#8c8c85", vary=0.09, rough=0.7)
    k.material("asphalt", "#85837e", pattern="none", vary=0.09, rough=0.95)
    k.material("gravel", "#8f877b", pattern="none", vary=0.22, rough=0.98)
    k.material("concrete", "#b5b0a5", pattern="seams", size=(1.2, 3.0), line=0.012, color2="#8a857a", vary=0.13, rough=0.93)
    k.material("mirror", "#e6e8e8", pattern="none", vary=0.03, rough=0.3)
    k.material("frame", "#3b3d3e", pattern="panes", size=(0.95, 0.7), line=0.09, color2="#17181a", vary=0.08, rough=0.6)
    k.material("glass", "#fff6e6", kind="light", lit=1.6, rough=0.3)


def mast(k, x, y):
    """Two legs with a slot between them, slanting braces along the bridge, mirrors on top."""
    z = float(road.z(x)) + 0.05
    H, J = 35.0, 12.2
    with k.at(x, y, z):
        with k.use("red"):
            for f in (-1, 1):
                q = lambda c, w, d, h: (np.array([(c - w / 2, -d / 2), (c + w / 2, -d / 2), (c + w / 2, d / 2), (c - w / 2, d / 2)]), h)
                battered(k, [q(f * 1.0, 1.15, 0.95, -0.4), q(f * 1.0, 1.15, 0.95, J - 1.0), q(f * 1.0, 1.2, 1.25, J + 0.2), q(f * 0.86, 0.95, 0.85, J + 0.9), q(f * 0.62, 0.8, 0.7, H)])
                k.beam((f * 23.0, 0, -0.35), (f * 1.2, 0, J - 0.55), 0.85, 1.05)
                if k.lod < 2:
                    k.box(2.4, 1.5, 0.12, f * 22.6, 0, -0.1); k.beam((0, 0, 6.1), (0, f * 3.3, 6.1), 0.3, 0.35)
            if k.lod < 2:
                for h in (3.0, J - 0.4, 20.0, 27.5, H - 0.9):
                    k.box(1.3, 0.45, 0.8, 0, 0, h, bottom=True)
        # mirrors: two wings of six panels, white below, on struts
        for f in k.mirrored("y"):
            wing = [(-0.35, 1.0), (0.35, 1.0), (2.8, 2.0), (2.8, 7.3), (0, 8.3), (-2.8, 7.3), (-2.8, 2.0)] if k.lod < 2 else [(-2.8, 1.2), (2.8, 1.2), (2.8, 7.6), (-2.8, 7.6)]
            def tilt(p, h):
                return [(a, b, H - 0.15 - 0.09 * b + h) for a, b in p]
            top, low = tilt(wing, 0.35), tilt(wing, 0.0)
            with k.use("mirror"):
                k.face(low[::-1])
            with k.use("frame"):
                k.face(top)
                for i in range(len(wing)):
                    j = (i + 1) % len(wing)
                    k.face([low[i], low[j], top[j], top[i]])
            if k.lod < 2:
                with k.use("rail"):
                    for a in (-1, 1):
                        k.beam((a * 0.3, 0.3, H - 1.6), (a * 2.0, 3.2, H - 0.5), 0.14)
            if k.lod == 0:
                with k.use("frame"):
                    for a in (-1.4, 0, 1.4):
                        for b in (3.0, 4.6, 6.2):
                            k.box(0.75, 0.45, 0.28, a, b, H - 0.5 - 0.09 * b, bottom=True)
        with k.use("glass"):
            for f in (-1, 1):
                k.box(1.4, 0.3, 0.3, 0, f * 0.95, 13.6)
        for f in (-1, 1):
            k.lamp(0, f * 4.5, H - 2.0, 95)
            k.flood(f * 2.4, 0, J + 1.6, 34); k.flood(f * 6.5, 0, 0.8, 24)


def railing(k, x, y, out):
    """Railing with curved posts that lean outwards and five round rails (photo 06)."""
    z = road.z(x) + 0.16
    prof = [(0.0, 0.0), (0.26, 0.5), (0.5, 1.15)]
    with k.use("rail"):
        o = 0.5 * out
        bar(k, x, y + o, z + 1.12, 0.13, 0.09)
        if k.lod == 2:
            bar(k, x, y + 0.25 * out, z + 0.55, 0.05, 0.4)
            return
        for h, u in ((0.28, 0.13), (0.5, 0.24), (0.72, 0.36), (0.93, 0.44)):
            if k.lod == 0:
                bar(k, x, y + u * out, z + h, 0.045, 0.045, caps=False)
        q = np.arange(x[0] + 0.5, x[-1], 2.4 if k.lod == 0 else 7.2)
        zq = road.z(q) + 0.16
        for (a, h0), (b, h1) in zip(prof[:-1], prof[1:]) if k.lod == 0 else [(prof[0], prof[-1])]:
            bars(k, np.column_stack([q, 0 * q + y + a * out, zq + h0]), np.column_stack([q, 0 * q + y + b * out, zq + h1]), 0.06 if k.lod == 0 else 0.1, 0.12 if k.lod == 0 else 0.3)


def deck(k, laid):
    x = road.x[np.abs(road.x) <= END + 0.01]
    x = (x, halved(x), x[::3])[k.lod]
    z = road.z(x)
    mid, w = (SOUTH + NORTH) / 2, NORTH - SOUTH
    # box girder: level underside, slanting sides, thin edge
    c = [(-8.0, None), (8.0, None), (9.6, -1.25), (w / 2, -0.62), (w / 2, FOOTWAY), (w / 2 - 0.35, FOOTWAY), (w / 2 - 0.35, -BELOW), (-w / 2 + 0.35, -BELOW), (-w / 2 + 0.35, FOOTWAY), (-w / 2, FOOTWAY), (-w / 2, -0.62), (-9.6, -1.25)]
    rows = np.stack([np.column_stack([x, 0 * x + mid + p, np.minimum(0 * x + UNDER, z - 1.6) if q is None else z + q]) for p, q in c], 1)
    loft(k, rows, ["box", "box", "box", "edge", "rail", "rail", "asphalt", "rail", "rail", "edge", "box", "box"], caps=True)
    if k.lod == 0:
        q = np.arange(-END + 2, END, 4.1)
        with k.use("box"):
            for t in (-1, 1):
                foot, tip = np.column_stack([q, 0 * q + mid + t * 9.2, 0 * q + UNDER + 0.9]), np.column_stack([q, 0 * q + mid + t * (w / 2 - 0.3), road.z(q) - 0.72])
                bars(k, foot, tip, 0.2, 0.5, sides=(0, 1, 3))
    railing(k, x, NORTH - 0.15, 1); railing(k, x, SOUTH + 0.15, -1)
    if k.lod == 2:
        return
    # rails between footway and road and between road and tram
    for y in (9.35, 0.05, -6.3):
        with k.use("rail"):
            for h in ((0.45, 0.8) if k.lod == 0 else (0.8,)):
                bar(k, x, y, z + h, 0.12, 0.16)
            q = np.arange(-END + 1, END, 4.8 if k.lod == 0 else 9.6)
            bars(k, np.column_stack([q, 0 * q + y, road.z(q)]), np.column_stack([q, 0 * q + y, road.z(q) + 0.85]), 0.1)
    fill = shapely.box(-END, SOUTH + 0.35, END, NORTH - 0.35).difference(laid)
    with k.use("asphalt"):
        drape(k, fill.intersection(shapely.box(-END, 0.2, END, 20)).union(fill.intersection(shapely.box(-END, -20, END, -6.4))), road, FOOTWAY - 0.004)
    with k.use("gravel"):
        drape(k, fill.intersection(shapely.box(-END, -6.4, END, 0.2)), road, 0.02)


def piers(k):
    for x in PIERS:
        P = nose(1.9, 5.6, 7.4, "round", (6, 4, 2)[k.lod])
        with k.at(x, (SOUTH + NORTH) / 2, 0), k.use("concrete"):
            battered(k, [(scaled(P, 0.4, 0.4), -4.0), (scaled(P, 0, 0), 1.0), (scaled(P, 0, 0), UNDER - 4.2), (scaled(P, 0.6, 1.7), UNDER - 0.5), (scaled(P, 0.6, 1.7), UNDER)])


def ends(k, laid):
    for side in (-1, 1):
        far = CITY[side > 0]
        a, b = side * END, far
        body = shapely.geometry.polygon.orient(shapely.box(min(a, b), SOUTH, max(a, b), NORTH))
        if k.lod < 2:
            with k.use("asphalt"):
                drape(k, body.difference(laid), road, 0.0)
        c = np.asarray(body.exterior.coords)
        for p, q in zip(c[:-1], c[1:]):
            if abs(p[0] - far) < 0.1 and abs(q[0] - far) < 0.1:
                continue
            m = max(1, round(math.dist(p, q) / 9))
            path = [tuple(p + (q - p) * u) for u in np.linspace(0, 1, m + 1)]
            with k.use("concrete"):
                wall_to_ground(k, path, road.z(np.array([v[0] for v in path])) + FOOTWAY, site)
            if abs(p[1] - q[1]) < 0.1:
                xs = np.array(sorted(v[0] for v in path))
                railing(k, xs, p[1] - math.copysign(0.15, p[1]), math.copysign(1, p[1]))


def build(k):
    materials(k)
    laid = strips(site, 330)
    for x, y in MASTS:
        mast(k, x, y)
    deck(k, laid)
    piers(k)
    ends(k, laid)
    calm(k)


if __name__ == "__main__":
    coarse_light(8.0, 26.0)
    export("rakoczi_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), replaces=[f"w91101846{i}" for i in (5, 6, 7, 8, 9)], deck=LINES, pads=PADS,
           info={"name": "Rakoczi Bridge", "local": "Rákóczi híd", "year": 1995, "by": "Tibor Sigrai"})
