"""Petofi Bridge, 1933-1937, Hubert Kalman Almos, rebuilt 1950-1952.            run: python landmarks/petofi_bridge.py

Frame: x roughly along the bridge to Pest, z = 0 at the water, 96.5 m above the sea. The bridge is built in a frame of its own (s along from the middle of the river, t across): the
mapped blocks of the abutments stand at x = -212.4 and 173.7, their middles give the origin (-19.3, -3.4) and a turn of 0.78 degrees.

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, L = laser points, O = OpenStreetMap):
  spans 112 + 155 + 112 m (D); width 25.6 m, roadway 20.4 m, footways 2.6 m (W); abutment blocks 8 x 4 m on both sides (O); length with approaches 514 to 643 m (W, O).
Altitude of the road: 116 m near the middle, 114.9 m at 100 m from it, 110.3 m at 269 m (L). A parabola 116.0 - 1.1e-4 s2 up to 110 m and then a straight fall of 2.7 percent joins them.
Underside of the girder: 110.84 m in the middle, 109.67 m at 40 m, 107.37 m at 60 m (D); girder and deck are 8.5 m deep over the piers and 5 m in the middle (D).
Measured on photographs 01, 04, 06, 10 percent: panels of 7.05 and 7.0 m with an upright and slanting bars that meet at the foot of every second one, bars 0.45 m wide, railing 1.05 m high.
Guessed: four girders 6.2 m apart, supports of the approaches.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, halved, FOOTWAY, WATER, Road, Turned, bar, bars, battered, crossbeams, deck_outline, drape, edge_of, flight, meet, nose, openings, ramp, rim_walls, scaled, side_ends, slab_fence, steps_near, strips, under_ways, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 1758.68, -2109.46, 145.2
site = Site(E, N, FRONT)
YAW = 0.78
PLACE = Turned(site, YAW, (-19.3, -3.4))
PIER, END = 77.5, 189.5
HALF = 12.8
GIRDERS = (-9.3, -3.1, 3.1, 9.3)
OPEN = (END + 8.5, 262.0)                                          # approaches: open over the quays up to here, solid behind


NAME = "Petőfi híd"                                                # of the deck on the map
EDGE_Y = (-14.0, -9.0, -4.0, 3.0, 9.0, 14.0)
LANDING = {f: float(np.median(edge_of(PLACE, NAME, f, EDGE_Y))) for f in (-1, 1)}           # ends of the mapped deck: -302, 341
LOW = {-1: 107.6, 1: None}                                         # altitude of the road there: in Buda the terrain lies 1.3 m lower and a fan leads down to it, in Pest it fits


def road_line():
    s = np.unique(np.concatenate([np.linspace(-END, END, 29), [-PIER, PIER, 0.0]]))
    alt = lambda q: np.where(np.abs(q) <= 110, 116.0 - 1.1e-4 * np.asarray(q, float) ** 2, 114.67 - 0.027 * (np.abs(q) - 110))
    side = {}
    for f in (-1, 1):
        q = f * np.arange(END + 6, 226, 6.0)
        side[f] = [*zip(q, alt(q)), *ramp(PLACE, float(q[-1]), float(alt(q[-1])), -0.027, LANDING[f], EDGE_Y, alt1=LOW[f])]
    return Road(list(zip(s, alt(s))) + side[-1] + side[1])


road = road_line()
GAPS = under_ways(PLACE)
LINES = [PLACE.line(road)]


def ends():
    out = meet(PLACE, NAME, LINES, -1, -19.4, 19.0, slope=0.055, reach=45.0, side=2.0) + meet(PLACE, NAME, LINES, 1, -17.1, 22.1, slope=0.055, reach=30.0, side=2.0)
    done = shapely.union_all([shapely.Polygon([PLACE.world(LANDING[f] + f * a, y) for a, y in ((-3, -19.6), (6, -19.6), (6, 23), (-3, 23))]) for f in (-1, 1)])
    return out + side_ends(site, NAME, LINES, done, slope=0.075)


PADS = ends()


def under(s):
    """Underside of the girder: road minus a depth that swells towards the piers."""
    u = np.abs(np.asarray(s, float))
    d = np.interp(u, [0, 20, 40, 60, PIER, 95, 115, 135, END], [5.16, 5.3, 6.1, 8.0, 8.9, 7.3, 5.7, 5.0, 4.7])
    return road.z(s) - d


def materials(k):
    k.material("steel", "#b5b3a8", pattern="none", vary=0.13, rough=0.7)
    k.material("plate", "#b0ada2", pattern="panes", size=(3.5, 0.8), line=0.012, color2="#8d7a66", vary=0.15, rough=0.7)
    k.material("web", "#b5b3a8", pattern="lattice", size=(1, 1), line=0.1, rough=0.7)
    k.material("under", "#77756d", pattern="planks", size=(3.5, 1.4), line=0.05, color2="#45443d", vary=0.14, rough=0.85)
    k.material("fence", "#aeb0ab", pattern="lattice", size=(1, 1000), line=0.26, rough=0.65)
    k.material("asphalt", "#84827d", pattern="none", vary=0.09, rough=0.95)
    k.material("stone", "#b9ac94", pattern="ashlar", size=(1.6, 0.62), line=0.02, color2="#71674f", vary=0.2, rough=0.93)
    k.material("trim", "#c9bfab", pattern="none", vary=0.1, rough=0.92)
    k.material("concrete", "#a9a498", pattern="none", vary=0.15, rough=0.93)
    k.material("pole", "#8d9292", pattern="none", rough=0.5, metal=0.4)
    k.material("glass", "#ffe9c4", kind="light", lit=1.5, rough=0.3)


def girders(k):
    P = np.concatenate([np.linspace(-END, -PIER, 17), np.linspace(-PIER, PIER, 23)[1:], np.linspace(PIER, END, 17)[1:]])
    top, low = road.z(P) - 1.35, under(P) + 0.35
    x = P[::k.lod + 1]
    for t in GIRDERS:
        outer = abs(t) > 5
        if k.lod == 2 and not outer:
            continue
        with k.use("plate"):
            bar(k, x, t, under(x), 0.62, 0.75)
        with k.use("steel"):
            bar(k, x, t, road.z(x) - 1.7, 0.55, 0.65)
            if k.lod == 2 or k.lod == 1 and not outer:
                veil(k, np.column_stack([x, 0 * x + t, under(x) + 0.4]), np.column_stack([x, 0 * x + t, road.z(x) - 1.4]), 14.0, "web")
                continue
            i = np.arange(len(P))
            A, B = np.column_stack([P, 0 * P + t, low]), np.column_stack([P, 0 * P + t, top])
            bars(k, A, B, 0.3, 0.3, up=(0, 1, 0), sides=(0, 1, 2, 3) if outer else (0, 2))
            foot = i[:-1][i[:-1] % 2 == 0]                             # slanting bars from the foot of every second upright to both sides
            bars(k, A[foot], B[foot + 1], 0.45, 0.42, up=(0, 1, 0))
            foot = i[2::2]
            bars(k, A[foot], B[foot - 1], 0.45, 0.42, up=(0, 1, 0))
    if k.lod == 2:
        return
    q = P if k.lod == 0 else P[::2]
    crossbeams(k, q, road.z(q) - 0.75, 9.3, 0.35, 1.0, "under"); crossbeams(k, q, under(q) + 0.6, 9.3, 0.3, 0.35, "under")
    if k.lod == 0:
        with k.use("under"):
            L = np.column_stack([P, 0 * P, under(P) + 0.4])
            for a, b in zip(GIRDERS[:-1], GIRDERS[1:]):
                bars(k, L[:-1:2] + [0, a, 0], L[1::2] + [0, b, 0], 0.18, 0.16, sides=(0, 1, 3)); bars(k, L[1:-1:2] + [0, b, 0], L[2::2] + [0, a, 0], 0.18, 0.16, sides=(0, 1, 3))
        with k.use("steel"):
            for f in (-1, 1):                                        # brackets of the footway
                foot = np.column_stack([P, 0 * P + f * 9.6, road.z(P) - 1.5]); tip = np.column_stack([P, 0 * P + f * 12.6, road.z(P) - 0.45])
                bars(k, foot, tip, 0.18, 0.22); bars(k, foot + [0, 0, 1.0], tip + [0, 0, 0.12], 0.18, 0.2, sides=(0, 1, 3))


def deck(k, a, b, depth=0.75):
    x = np.unique(np.concatenate([[a, b], road.x[(road.x > a + 0.5) & (road.x < b - 0.5)]]))
    x = (x, halved(x), np.linspace(a, b, max(2, round((b - a) / 38) + 1)))[k.lod]
    z = road.z(x)
    with k.use("under"):
        bar(k, x, 0, z - depth, 19.6, depth - BELOW, mats=["under", "under", "asphalt", "under"])
        for f in (-1, 1):
            bar(k, x, f * 11.2, z - 0.3, 2.8, 0.34, mats=["under", "steel", "asphalt", "steel"])
    with k.use("steel"):
        for f in (-1, 1):
            bar(k, x, f * (HALF - 0.12), z - 0.42, 0.24, 0.6)
            slab_fence(k, np.column_stack([x, 0 * x + f * (HALF - 0.12), z + 0.18]), 1.05, 2.5, "steel", "fence", 0.15, 0.13)


def block(k, s0, f, inward):
    """Stone block of an abutment with a look-out behind a parapet (photos 04, 08)."""
    z = float(road.z(s0)) + FOOTWAY
    g = PLACE.altitude() + float(PLACE.ground(s0, f * 15)) - WATER - 1.5
    with k.at(s0, 0, 0):
        with k.use("stone"):
            k.box(8.0, 4.4, z - min(g, z - 9), 0, f * 14.9, min(g, z - 9))
        with k.use("trim"):
            k.box(8.5, 4.9, 0.35, 0, f * 14.95, z - 0.75, bottom=True)
            for x, y, w, d in ((0, f * 16.9, 8.0, 0.5), (-3.75, f * 15.0, 0.5, 3.6), (3.75, f * 15.0, 0.5, 3.6)):
                k.box(w, d, 1.0, x, y, z); k.box(w + 0.12, d + 0.12, 0.16, x, y, z + 0.98, bottom=True)


def lamp(k, s, f):
    z = float(road.z(s)) + FOOTWAY
    if k.lod < 2:
        with k.use("pole"):
            k.lathe([(0.12, 0), (0.12, 1.4), (0.07, 9.4)], 6 if k.lod == 0 else 4, s, f * 10.35, z)
            k.beam((s, f * 10.35, z + 9.4), (s, f * 8.4, z + 9.7), 0.09)
    with k.use("glass"):
        k.box(0.3, 0.9, 0.12, s, f * 8.2, z + 9.6, bottom=True)
    k.lamp(s, f * 8.2, z + 9.3, 26)


def build(k):
    materials(k)
    laid = affinity.rotate(affinity.translate(strips(site, 400), -PLACE.o[0], -PLACE.o[1]), -YAW, origin=(0, 0))
    with k.at(*PLACE.o, 0, yaw=YAW):
        girders(k)
        first, last = LANDING[-1], LANDING[1]
        rail = lambda k, P: slab_fence(k, P + [0, 0, 0.02], 1.05, 2.5, "steel", "fence", 0.15, 0.13)
        outline = deck_outline(PLACE, NAME).simplify(0.1)                             # the approaches widen from 32 to 45 m: they follow the map
        deck(k, -END, END)
        for f in (-1, 1):
            a, b = sorted((f * END, f * OPEN[1]))
            part = lambda u, v: max(shapely.get_parts(shapely.make_valid(outline.intersection(shapely.box(min(u, v), -40, max(u, v), 40)))), key=lambda g: g.area)
            rim_walls(k, PLACE, NAME, part(f * END, f * OPEN[1]), road, "under", slab=1.2, fence=rail, skip=lambda p, q: max(f * p[0], f * q[0]) < END + 8.3 or min(f * p[0], f * q[0]) > OPEN[1] - 0.1)
            rim_walls(k, PLACE, NAME, part(f * OPEN[1], f * (abs(LANDING[f]) + 4)), road, "stone", gaps=GAPS, fence=rail,
                      bare=lambda p, q: max(f * p[0], f * q[0]) < OPEN[1] + 0.1 or min(f * p[0], f * q[0]) > abs(LANDING[f]) - 3)
            for s in ((OPEN[0] + 11, OPEN[0] + 27, OPEN[0] + 43) if f > 0 else (OPEN[0] + 14, OPEN[0] + 34)):          # supports of the approach
                z = float(road.z(f * s)) - 1.45
                g = PLACE.altitude() + float(PLACE.ground(f * s, 0)) - WATER - 1.0
                if z - g > 1.5:
                    with k.use("concrete"):
                        for y in (-9, -3, 3, 9):
                            k.box(1.0, 1.0, z - g, f * s, y, g)
                        k.box(1.2, 20.5, 0.9, f * s, 0, z - 0.9, bottom=True)
            for g in (-1, 1):
                block(k, f * (END + 3.9), g, -f)
            # abutment under the deck, body of the ramp
            z = float(road.z(f * END)) - 1.5
            base = PLACE.altitude() + float(PLACE.ground(f * (END + 4), 0)) - WATER - 2.0
            with k.use("stone"):
                k.box(7.0, 25.6, z - base, f * (END + 3.9), 0, base)
        if k.lod < 2:
            with k.use("asphalt"):
                drape(k, shapely.box(-END - 1, -HALF + 0.2, END + 1, HALF - 0.2).difference(laid), road, FOOTWAY - 0.004)
            with k.use("under"):
                for f in (-1, 1):
                    solid = part(f * OPEN[1], f * (abs(LANDING[f]) + 4))
                    drape(k, solid.difference(GAPS), road, -BELOW - 0.02)
                    drape(k, part(f * END, f * OPEN[1]), road, -BELOW - 0.02)
                    openings(k, solid, GAPS, road, PLACE, "stone", "under")
        P = nose(3.1, 11.0, 15.2, "round", (7, 4, 2)[k.lod])
        for s in (-PIER, PIER):
            top = float(under(s))
            with k.at(s, 0):
                with k.use("stone"):
                    battered(k, [(scaled(P, 0.8, 0.8), -4.0), (scaled(P, 0, 0), top - 1.9)], top=False)
                with k.use("trim"):
                    battered(k, [(scaled(P, 0, 0), top - 1.9), (scaled(P, 0.25, 0.25), top - 1.8), (scaled(P, 0.25, 0.25), top - 1.4), (scaled(P, -0.6, -0.6), top - 1.1)] if k.lod < 2 else [(scaled(P, 0, 0), top - 1.9), (scaled(P, 0, 0), top - 1.1)])
                with k.use("steel"):
                    for t in GIRDERS:
                        with k.at(0, t, top - 1.15):
                            k.frustum([(-0.9, -0.5), (0.9, -0.5), (0.9, 0.5), (-0.9, 0.5)], 1.2, 0.6)
        for start, line, half in steps_near(PLACE, NAME, road):                                     # the flights of steps from the pavements down to the quay streets
            flight(k, PLACE, start, line, float(road.z(start[0])) + FOOTWAY, half, "stone", rail)
        for s in np.arange(-252, 253, 36.0):
            for f in (-1, 1):
                lamp(k, s, f)
    calm(k)


if __name__ == "__main__":
    coarse_light(8.0, 26.0)
    export("petofi_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), deck=LINES, pads=PADS,
           info={"name": "Petofi Bridge", "local": "Petőfi híd", "year": 1937, "by": "Hubert Kálmán Álmos"})
