"""Southern Railway Bridge (Osszekoto vasuti hid): three single-track trusses of 2020-2022 on the piers of 1877 and 1913.            run: python landmarks/southern_railway_bridge.py

Frame: x along the bridge to Pest, y upstream, z = 0 at the water, 96.5 m above the sea.

Looked up (docs/landmarks.md): spans 97.80 + 98.52 + 98.52 + 97.80 m between piers at x = -197 to 197 (Danube Commission album; the masts of Rakoczi Bridge beside it stand over the same
  piers); decks at y = -12.1 to -4.8, -4.2 to 3.3 and 4.4 to 11.7 (OpenStreetMap), length 493.6 m; underside 110.52 m above the sea (album); track 112.4 m (laser, Buda side); trusses 8.8 m
  high, triangles 12.4 m wide (album).
Altitude of the line: 112.3 m along the whole bridge, the bed of the track; the underside follows from the album.
Measured on photographs 06 and 08, 10 percent: portal frames 0.9 m broad, bars 0.55 m wide, top bracing of crossed bars.
Guessed: the end spans of 49.7 m on both banks have the same trusses (the map shows one deck without a joint); shape of the pier heads.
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
from shared_group2 import BELOW, calm, coarse_light, WATER, Road, bar, bars, battered, crossbeams, drape, edge_of, meet, nose, scaled, strips, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 2046.17, -3263.12, 182.1
site = Site(E, N, FRONT)
DECKS = [(-12.1, -4.8), (-4.2, 3.3), (4.4, 11.7)]
PIERS = (-197.05, -98.52, 0.0, 98.52, 197.05)
END = 246.4
UNDER, HEIGHT, ALT = 110.52 - WATER, 8.8, 112.3
ZB, ZT = UNDER + 0.55, UNDER + HEIGHT - 0.35                       # axes of the lower and of the upper chord


NAME = "Összekötő vasúti híd"                                      # of the three decks on the map
CITY = tuple(float(np.median(edge_of(site, NAME, s, (-8.0, -0.4, 8.0)))) for s in (-1, 1))          # ends of the mapped decks


def road_line():
    x = np.linspace(-END, END, 21)
    return Road([(q, ALT) for q in x] + [(c, ALT) for c in CITY])


road = road_line()
# The tracks run on along banks of 3 percent: the terrain lies 2.3 m lower in Buda and 0.7 m higher in Pest.
LINES = [[(float(x), y, float(a)) for x, a in zip(road.x, road.alt)] for y in (-8.4, -0.4, 8.0)]
PADS = [p for s in (-1, 1) for p in meet(site, NAME, LINES, s, -12.1, 11.7, x=s * END, slope=0.03, reach=90.0, keep=shapely.box(-400, -16, 400, 16))]


def materials(k):
    k.material("steel", "#c9cac2", pattern="none", vary=0.07, rough=0.55)
    k.material("plate", "#c3c4bc", pattern="panes", size=(6.2, 1.2), line=0.012, color2="#9b9c94", vary=0.08, rough=0.55)
    k.material("web", "#c9cac2", pattern="lattice", size=(1, 1), line=0.09, rough=0.55)
    k.material("brace", "#c9cac2", pattern="lattice", size=(1, 1), line=0.05, rough=0.55)
    k.material("under", "#8f908a", pattern="planks", size=(3.1, 1.4), line=0.05, color2="#55564f", vary=0.12, rough=0.8)
    k.material("grating", "#7d7d78", pattern="corrugated", size=(0.09, 1.0), line=0.03, vary=0.1, rough=0.8)
    k.material("fence", "#b9bab3", pattern="lattice", size=(1, 1000), line=0.12, rough=0.6)
    k.material("stone", "#bfb196", pattern="ashlar", size=(1.8, 0.75), line=0.022, color2="#6f654f", vary=0.2, rough=0.93)
    k.material("concrete", "#aeaaa0", pattern="none", vary=0.15, rough=0.93)


def truss(k, a, b, y0, y1):
    """One through truss between the supports a and b on the deck y0..y1."""
    n = max(2, round((b - a) / 12.4))
    a, b = a + 0.25, b - 0.25
    low = np.linspace(a, b, n + 1)
    mid = (low[:-1] + low[1:]) / 2
    ys = (y0 + 0.38, y1 - 0.38)
    x = np.linspace(a, b, max(2, round((b - a) / 25)) + 1) if k.lod == 0 else np.array([a, b])
    for y in ys:
        with k.use("plate"):
            bar(k, x, y, UNDER, 0.62, 1.1)
        with k.use("steel"):
            bar(k, np.linspace(a, b, len(x)), y, ZT - 0.35, 0.62, 0.7)
            if k.lod == 2:
                veil(k, np.column_stack([low, 0 * low + y, 0 * low + ZB]), np.column_stack([low, 0 * low + y, 0 * low + ZT]), 12.4, "web")
                continue
            A = np.concatenate([np.column_stack([low[:-1], 0 * mid + y, 0 * mid + ZB]), np.column_stack([low[1:], 0 * mid + y, 0 * mid + ZB])])
            B = np.concatenate([np.column_stack([mid, 0 * mid + y, 0 * mid + ZT])] * 2)
            bars(k, A, B, 0.5, 0.42, up=(0, 1, 0), soft=True)
            if k.lod == 0:
                bars(k, np.column_stack([mid, 0 * mid + y, 0 * mid + ZB]), np.column_stack([mid, 0 * mid + y, 0 * mid + ZT]), 0.3, 0.22, up=(0, 1, 0))
            for q in (a + 0.45, b - 0.45):                           # posts of the portals
                k.box(0.9, 0.62, ZT - ZB, q, y, ZB)
    if k.lod == 2:
        with k.use("under"):
            bar(k, [a, b], (y0 + y1) / 2, UNDER + 0.2, y1 - y0 - 1.2, 0.9)
        return
    ym, half = (y0 + y1) / 2, (ys[1] - ys[0]) / 2
    with k.use("steel"):
        for q in (a + 0.45, b - 0.45):
            k.box(0.9, 2 * half, 0.95, q, ym, ZT - 0.6, bottom=True)
        t = np.sort(np.concatenate([low, mid])) if k.lod == 0 else mid
        bars(k, np.column_stack([t, 0 * t + ys[0], 0 * t + ZT + 0.1]), np.column_stack([t, 0 * t + ys[1], 0 * t + ZT + 0.1]), 0.3, 0.3)
        if k.lod == 0:
            P, Q = np.column_stack([t, 0 * t + ys[0], 0 * t + ZT + 0.1]), np.column_stack([t, 0 * t + ys[1], 0 * t + ZT + 0.1])
            veil(k, P, Q, (b - a) / n / 2, "brace")
    with k.use("under"):
        bar(k, x, ym, UNDER + 0.55, 2 * half - 0.5, ALT - WATER - BELOW - UNDER - 0.55, mats=["under", "under", "grating", "under"])
        t = np.linspace(a, b, 4 * n + 1)
        if k.lod == 0:
            crossbeams(k, t, 0 * t + UNDER + 0.6, half, 0.3, 0.5, "under")
    if k.lod == 0:                                                   # inspection walk with railing on the outer side
        for y, s in ((y0 - 0.05, -1), (y1 + 0.05, 1)):
            if (s < 0 and y0 > -12) or (s > 0 and y1 < 11.5):
                continue
            with k.use("steel"):
                bar(k, x, y + s * 0.95, ALT - WATER + 1.0, 0.07, 0.06); bar(k, x, y + s * 0.95, ALT - WATER - 0.1, 0.1, 0.1)
                q = np.arange(a, b, 3.1)
                bars(k, np.column_stack([q, 0 * q + y - s * 0.2, 0 * q + ALT - WATER - 0.7]), np.column_stack([q, 0 * q + y + s * 0.95, 0 * q + ALT - WATER - 0.1]), 0.12)
                bars(k, np.column_stack([q, 0 * q + y + s * 0.95, 0 * q + ALT - WATER]), np.column_stack([q, 0 * q + y + s * 0.95, 0 * q + ALT - WATER + 1.0]), 0.06)
            with k.use("grating"):
                bar(k, x, y + s * 0.45, ALT - WATER - 0.05, 1.0, 0.05)
            veil(k, np.column_stack([x, 0 * x + y + s * 0.95, 0 * x + ALT - WATER]), np.column_stack([x, 0 * x + y + s * 0.95, 0 * x + ALT - WATER + 1.0]), 0.2, "fence", cross=False)


def build(k):
    materials(k)
    marks = (-END, *PIERS, END)
    for y0, y1 in DECKS:
        for a, b in zip(marks[:-1], marks[1:]):
            truss(k, a, b, y0, y1)
    P = nose(2.7, 13.2, 16.4, "round", (6, 4, 2)[k.lod])
    for x in PIERS:
        with k.at(x, -0.2, 0):
            with k.use("stone"):
                battered(k, [(scaled(P, 0.9, 0.9), -4.0), (scaled(P, 0.0, 0.0), UNDER - 2.3)], top=False)
            with k.use("concrete"):
                battered(k, [(scaled(P, 0.0, 0.0), UNDER - 2.3), (scaled(P, 0.3, 0.3), UNDER - 2.2), (scaled(P, 0.3, 0.3), UNDER - 1.7), (scaled(P, -0.4, -0.4), UNDER - 1.6), (scaled(P, -0.4, -0.4), UNDER - 0.7)])
                for y0, y1 in DECKS:
                    for y in (y0 + 0.4, y1 - 0.4):
                        k.box(3.0, 1.0, 0.7, 0, y + 0.2, UNDER - 0.7)
    laid = strips(site, 330)
    for side in (-1, 1):
        far = CITY[side > 0]
        a = side * END
        body = shapely.geometry.polygon.orient(shapely.box(min(a, far), -13.0, max(a, far), 12.6))
        c = np.asarray(body.exterior.coords)
        for p, q in zip(c[:-1], c[1:]):
            m = max(1, round(math.dist(p, q) / 9))
            path = [tuple(p + (q - p) * u) for u in np.linspace(0, 1, m + 1)]
            with k.use("stone"):
                wall_to_ground(k, path, road.z(np.array([v[0] for v in path])) - 0.03, site)
        if k.lod < 2:
            with k.use("concrete"):
                drape(k, body.difference(laid), road, -0.03)
            with k.use("under"):
                drape(k, body, road, -BELOW - 0.02)
    calm(k)


if __name__ == "__main__":
    coarse_light(8.0, 26.0)
    export("southern_railway_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), deck=LINES, pads=PADS,
           info={"name": "Southern Railway Bridge", "local": "Összekötő vasúti híd", "year": 2022})
