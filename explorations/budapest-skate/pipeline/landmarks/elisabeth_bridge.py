"""Elisabeth Bridge (Erzsebet hid), 1961-1964, Pal Savoly.            run: python landmarks/elisabeth_bridge.py

Frame: x along the river crossing to Pest, y upstream, z = 0 at the water, 96.5 m above the sea. The bridge is built in a frame of its own (s along, t across) that is
turned by 1.4 degrees: the mapped widenings at the pylons stand at (-206.5, -6.45) and (83, 0.65).

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, L = laser points, O = OpenStreetMap):
  spans 44.3 + 290 + 44.3 m (W, D); width 27.1 m, roadway 18.2 m, footways 4.45 m outside the cables (W); girder 3.1 m deep, sag of the cables 29 m (W); top of the pylons 147 m above
  the sea (L); deck 31.3 m wide over 20 m at the pylons, where the footways pass outside the legs (O, photo 05); hangers about every 18 m (docs).
Altitude of the road: 111.8 m at the Pest pylon and 109.6 m 65 m further on (L). In the middle the underside of the girder is at 110.32 m (D); with 3.1 m of girder and 0.3 m of surface
  the road is at 113.75 m. A parabola through both ends with 2.7 percent at the pylons, then 3.3 percent.
Measured on photograph 05 (608 pixels = 35 m): legs 2.75 m wide, outer edges 24.3 m apart at the deck and 22.7 m at the top; cross beam 4.9 m deep with ten ribs; 07: hinge 5.2 m under the
  edge of the deck, pads of two steps.
Guessed: 3.9 m depth of the legs along the bridge (drawing, 7 pixels), body of the approach at the Pest side.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, halved, beside, FOOTWAY, WATER, Road, Turned, bar, bars, battered, bulbs, crossbeams, deck_outline, drape, edge_of, loft, meet, openings, ramp, flight, rim_walls, slab_fence, steps_near, strips, under_ways, wall_to_ground  # noqa: E402

E, N, FRONT = 728.41, -749.35, 153.6
site = Site(E, N, FRONT)
YAW = math.degrees(math.atan2(7.1, 289.5))
PLACE = Turned(site, YAW, (-61.75, -2.9))
PYLON, SIDE = 145.0, 44.3
ANCHOR = PYLON + SIDE
FAR = 311.0                                                        # end of the mapped bridge on the Pest side
CABLE_T, CABLE_R = 10.25, 0.3
TOP = 147.0 - WATER


def road_line():
    s = np.unique(np.concatenate([np.linspace(-PYLON, PYLON, 25), [-ANCHOR, -167, 167, ANCHOR]]))
    u = np.abs(s)
    alt = np.where(u <= PYLON, 113.75 - 1.95 * (u / PYLON) ** 2, 111.8 - 0.030 * (u - PYLON))
    return Road(list(zip(s, alt)) + [(196.0, 110.15), (208.0, 109.70), (283.0, 106.62)] + ramp(PLACE, 283.0, 106.62, -0.041, CITY[1], (-14.0, -7.0, 0.0, 4.0), straight=6.0))


NAME = "Erzsébet híd"                                              # of the deck on the map
CITY = tuple(float(np.median(edge_of(PLACE, NAME, s, y))) for s, y in ((-1, (-9.0, 0.0, 9.0)), (1, (-14.0, -7.0, 0.0, 4.0))))      # ends of the mapped deck, frame of PLACE: -188.2, 311.4;
road = road_line()                                                 # in Buda the terrain lies 2 m below it, in Pest the road comes down to it
GAPS = under_ways(PLACE)
WALK = [(-249.3, -19.3), (118.5, -10.2), (141.2, -10.4), (160.4, -12.5), (216.4, -19.2), (224.8, -19.8), (250.2, -18.8)]           # the southern footway, a deck of its own on the map (frame of the site)
LINES = [PLACE.line(road), beside(PLACE.line(road), WALK)]
PADS = [*meet(PLACE, NAME, LINES, -1, -13.4, 13.5, slope=0.055, reach=130.0, signs=(-1,), side=2.5), *meet(PLACE, NAME, LINES, 1, -25.4, 5.3, slope=0.055, reach=30.0, side=2.5)]


def half_width(s):
    """Half width of the deck; the footways swing out round the pylons."""
    u = np.abs(np.abs(np.asarray(s, float)) - PYLON)
    return 13.55 + 2.05 * np.clip((11.5 - u) / 3.0, 0, 1)


def cable_z(s):
    """Middle of the main cable: parabola in the river span, straight from the pylon to the anchor."""
    u = np.abs(np.asarray(s, float))
    top = TOP - 1.7
    return np.where(u <= PYLON, top - 29.0 * (1 - (u / PYLON) ** 2), top + (float(road.z(ANCHOR)) + 0.4 - top) * (u - PYLON) / SIDE)


def materials(k):
    k.material("white", "#e9e8e4", pattern="none", vary=0.05, rough=0.5)
    k.material("plate", "#e4e3df", pattern="panes", size=(3.0, 1.5), line=0.012, color2="#a9aaa8", vary=0.05, rough=0.5)
    k.material("cable", "#dcdcd8", pattern="none", vary=0.04, rough=0.45)
    k.material("girder", "#b9bab6", pattern="seams", size=(3.0, 3.0), line=0.05, color2="#858783", vary=0.1, rough=0.6)
    k.material("shade", "#6f7170", pattern="none", vary=0.1, rough=0.8)
    k.material("under", "#8a8c89", pattern="planks", size=(3.0, 1.6), line=0.05, color2="#4e504e", vary=0.12, rough=0.8)
    k.material("asphalt", "#86847f", pattern="none", vary=0.09, rough=0.95)
    k.material("concrete", "#aca79d", pattern="ashlar", size=(2.4, 1.0), line=0.012, color2="#77736a", vary=0.14, rough=0.93)
    k.material("stone", "#c3b9a6", pattern="ashlar", size=(1.4, 0.6), line=0.016, color2="#7f7768", vary=0.16, rough=0.92)
    k.material("fence", "#e4e3df", pattern="lattice", size=(1, 1000), line=0.24, rough=0.5)
    k.material("steel", "#7d8385", pattern="none", rough=0.5, metal=0.4)
    k.material("glass", "#f4f6ff", kind="light", lit=1.5, rough=0.3)
    k.material("bulb", "#eef3ff", kind="light", lit=1.4, rough=0.3)


def pylon(k):
    """One portal, s = 0 in its middle, z = 0 at the water: two fluted legs that lean in, a ribbed cross beam, hinged feet on stepped pads."""
    zd = float(road.z(PYLON)) + FOOTWAY
    hinge = 105.3 - WATER
    t_at = lambda z: 10.78 + (10.0 - 10.78) * (z - zd) / (TOP - zd)
    for q in k.mirrored("y"):
        def ring(z, dx, dy):
            c = [(dx / 2, -dy / 2), (dx / 2, dy / 2), (-dx / 2, dy / 2), (-dx / 2, -dy / 2)]
            return np.array(c) + [0, t_at(z)], z
        with k.use("plate"):
            battered(k, [ring(hinge + 0.55, 1.1, 0.8), ring(zd - 0.4, 3.7, 2.6), ring(zd + 2.0, 3.9, 2.75), ring(TOP - 0.55, 3.4, 2.6)], top=True)
        with k.use("white"):
            battered(k, [ring(TOP - 0.55, 3.0, 2.2), ring(TOP, 3.0, 2.2)])
            if k.lod < 2:                                            # raised strips: the flutes of the legs
                for dx in (-1.25, 0, 1.25):
                    for f in (-1, 1):
                        a, b = np.array([dx, t_at(zd) + f * 1.375, zd + 0.1]), np.array([dx * 0.87, t_at(TOP - 0.6) + f * 1.3, TOP - 0.6])
                        k.beam(a, b, 0.5 if dx else 0.7, 0.16, up=(0, 1, 0), caps=False)
                for dt in (-0.8, 0.8):
                    for f in (-1, 1):
                        k.beam((f * 1.95, t_at(zd) + dt, zd + 0.1), (f * 1.7, t_at(TOP - 0.6) + dt * 0.95, TOP - 0.6), 0.5, 0.16, up=(1, 0, 0), caps=False)
                k.box(1.9, 1.6, 1.1, 0, t_at(TOP), TOP - 2.3, bottom=True)
        with k.use("steel"):
            k.cylinder(0.55, 0.6, 0, t_at(hinge), hinge, n=8 if k.lod < 2 else 4)
        with k.use("concrete"):                                      # pad of two steps on the pier
            oct_ = lambda a, b: np.array([(a, -b * 0.6), (a, b * 0.6), (a * 0.62, b), (-a * 0.62, b), (-a, b * 0.6), (-a, -b * 0.6), (-a * 0.62, -b), (a * 0.62, -b)]) + [0, t_at(hinge) + 0.3]
            battered(k, [(oct_(4.7, 6.0), -4.0), (oct_(4.4, 5.6), hinge - 1.5), (oct_(3.7, 4.9), hinge - 1.48), (oct_(3.5, 4.7), hinge - 0.55), (oct_(1.2, 1.4), hinge)])
    w = t_at(TOP - 3) - 1.25
    with k.use("plate"):
        k.box(2.3, 2 * w, 4.7, 0, 0, TOP - 5.5, bottom=True)
    if k.lod < 2:
        with k.use("white"):
            k.box(2.7, 2 * w, 0.25, 0, 0, TOP - 0.95, bottom=True); k.box(2.7, 2 * w, 0.25, 0, 0, TOP - 5.65, bottom=True)
            for i in range(11):
                k.box(2.62, 0.16, 4.5, 0, -w + 2 * w * i / 10, TOP - 5.4)
    for f in (-1, 1):
        for q in (-1, 1):
            for u in (0.1, 0.48, 0.86):                               # evenly white from the foot to the beam (photos 11, 12)
                k.flood(f * 10.0, q * 11.5, zd + (TOP - zd) * u, 120)


def deck(k):
    s = np.unique(np.concatenate([road.x[np.abs(road.x) <= ANCHOR], *[np.array([-11.5, -8.5, 8.5, 11.5]) + q for q in (-PYLON, PYLON)]]))
    if k.lod == 1:
        s = np.unique(np.concatenate([halved(s), *[np.array([-11.5, -8.5, 8.5, 11.5]) + q for q in (-PYLON, PYLON)]]))
    if k.lod == 2:
        s = np.array([-ANCHOR, -PYLON, -90, -45, 0, 45, 90, PYLON, ANCHOR])
    z, w = road.z(s), half_width(s)
    with k.use("under"):
        bar(k, s, 0, z - 0.75, 2 * w - 0.6, 0.75 - BELOW, mats=["under", "white", "asphalt", "white"])
        for t in (-1, 1):                                            # the two girders under the cables
            bar(k, s, t * 8.3, z - 3.4, 1.9, 2.7, mats=["shade", "girder", "shade", "girder"], caps=True)
            for y in ((-3.0, 3.0) if t > 0 and k.lod == 0 else ()):
                bar(k, s, y, z - 1.7, 0.35, 1.0, caps=False)
    with k.use("white"):
        for t in (-1, 1):                                            # white edge of the footway
            c = [(-0.6, -0.62), (0.0, -0.55), (0.0, 0.1), (0.05, 0.12), (0.05, 0.24), (-0.6, 0.24)]
            rows = np.stack([np.column_stack([s, t * (w + p), z + q]) for p, q in c], 1)
            loft(k, rows if t > 0 else rows[:, ::-1], caps=True)
            slab_fence(k, np.column_stack([s, t * (w - 0.12), z + 0.24]), 1.05, 1.5, "white", "fence", 0.14)
    if k.lod < 2:
        q = np.arange(-ANCHOR + 4.5, ANCHOR, 9.0 if k.lod == 0 else 18.0)
        crossbeams(k, q, road.z(q) - 0.7, 8.0, 0.4, 1.6, "under")
        with k.use("girder"):
            for t in (-1, 1):
                foot = np.column_stack([q, 0 * q + t * 9.3, road.z(q) - 1.5]); tip = np.column_stack([q, t * (half_width(q) - 0.5), road.z(q) - 0.72])
                bars(k, foot, tip, 0.3, 0.45)
        # kerb with crash barrier between road and footway, broken at the legs
        for a, b in ((-ANCHOR, -PYLON - 3), (-PYLON + 3, PYLON - 3), (PYLON + 3, ANCHOR)):
            x = np.unique(np.concatenate([[a, b], s[(s > a) & (s < b)]]))
            for t in (-1, 1):
                with k.use("steel"):
                    bar(k, x, t * 9.45, road.z(x) + 0.62, 0.14, 0.3)
                    q = np.arange(a + 1, b, 4.0 if k.lod == 0 else 8.0)
                    bars(k, np.column_stack([q, 0 * q + t * 9.5, road.z(q)]), np.column_stack([q, 0 * q + t * 9.5, road.z(q) + 0.8]), 0.12)


def cables(k):
    n = (59, 30, 13)[k.lod]
    main = np.linspace(-PYLON, PYLON, n)
    sides = 6 if k.lod < 2 else 4
    for t in (-1, 1):
        y = t * CABLE_T
        for x in (main, np.linspace(PYLON, ANCHOR, 5 if k.lod == 0 else 2), np.linspace(-ANCHOR, -PYLON, 5 if k.lod == 0 else 2)):
            z = cable_z(x)
            a = np.arange(sides) * 2 * math.pi / sides + math.pi / sides
            r = CABLE_R if k.lod < 2 else 0.36
            rows = np.stack([np.column_stack([x, 0 * x + y + r * math.cos(u), z + r * math.sin(u)]) for u in a], 1)
            with k.use("cable"):
                loft(k, rows, caps=True)
        q = np.arange(-7, 8) * 18.0
        with k.use("cable"):
            bars(k, np.column_stack([q, 0 * q + y, road.z(q)]), np.column_stack([q, 0 * q + y, cable_z(q)]), 0.13 if k.lod == 0 else 0.26)
            if k.lod < 2:
                for x in q:
                    g = math.degrees(math.atan(float(cable_z(x + 0.5) - cable_z(x - 0.5))))
                    with k.at(x, y, float(cable_z(x)), pitch=0, roll=0):
                        k.beam((-0.45, 0, -0.45 * math.tan(math.radians(g))), (0.45, 0, 0.45 * math.tan(math.radians(g))), 0.78, 0.78)
        x = np.arange(-ANCHOR + 6, ANCHOR, (6.0, 9.0, 18.0)[k.lod])
        bulbs(k, np.column_stack([x, 0 * x + y, cable_z(x) + CABLE_R + 0.12]), (0.1, 0.15, 0.3)[k.lod], "bulb")
        for x in np.arange(-162, 163, 36.0):
            if abs(abs(x) - PYLON) < 6:
                continue
            z = float(road.z(x)) + FOOTWAY
            if k.lod < 2:
                with k.use("white"):
                    k.lathe([(0.13, 0), (0.07, 8.2)], 6 if k.lod == 0 else 4, x + 4, t * 10.3, z)
                    k.beam((x + 4, t * 10.3, z + 8.2), (x + 4, t * 8.3, z + 8.6), 0.09)
            with k.use("glass"):
                k.box(0.3, 0.9, 0.1, x + 4, t * 8.0, z + 8.56, bottom=True)
            k.lamp(x + 4, t * 8.0, z + 8.2, 22)


def ends(k, laid):
    """Anchor blocks and the approaches."""
    for side in (-1, 1):
        far = CITY[side > 0]
        a, b = side * ANCHOR, far
        body = shapely.geometry.polygon.orient(shapely.box(min(a, b), -13.6, max(a, b), 13.6))
        if side > 0:                                                 # in Pest the approach widens to 31 m and swings to the south: it follows the map
            body = max(shapely.get_parts(deck_outline(PLACE, NAME).intersection(shapely.box(a, -40, b + 3, 40)).simplify(0.1)), key=lambda g: g.area)
        with k.use("asphalt"):
            drape(k, body.difference(laid), road, FOOTWAY - 0.004 if k.lod < 2 else -0.1)
        if k.lod < 2:
            with k.use("under"):
                drape(k, body.difference(GAPS), road, -BELOW - 0.02)
            openings(k, body, GAPS, road, PLACE, "stone", "under")
        if side > 0:
            rim_walls(k, PLACE, NAME, body, road, "stone", gaps=GAPS, skip=lambda p, q: max(p[0], q[0]) < a + 0.1,
                      fence=lambda k, P: slab_fence(k, P + [0, 0, 0.02], 1.05, 1.5, "white", "fence", 0.14))
        c = np.asarray(body.exterior.coords) if side < 0 else np.zeros((1, 2))
        for p, q in zip(c[:-1], c[1:]):
            if abs(p[0] - far) < 0.1 and abs(q[0] - far) < 0.1:
                continue
            m = max(1, round(math.dist(p, q) / 9))
            path = [tuple(p + (q - p) * u) for u in np.linspace(0, 1, m + 1)]
            top = road.z(np.array([v[0] for v in path])) + FOOTWAY
            with k.use("stone"):
                wall_to_ground(k, path, top, PLACE, gaps=GAPS)
            if abs(p[1] - q[1]) < 0.1:
                xs = np.array(sorted(v[0] for v in path))
                y = p[1] - math.copysign(0.2, p[1])
                with k.use("white"):
                    bar(k, xs, p[1], road.z(xs) - 0.4, 0.5, 0.64)
                    slab_fence(k, np.column_stack([xs, 0 * xs + y, road.z(xs) + 0.24]), 1.05, 1.5, "white", "fence", 0.14)
        with k.use("concrete"):                                      # housing where the cables go into the anchor
            for t in (-1, 1):
                x = side * (ANCHOR + 0.5)
                z = float(road.z(x))
                k.box(5.0, 1.5, 1.5, x, t * CABLE_T, z)


def build(k):
    materials(k)
    laid = affinity.rotate(affinity.translate(strips(site, 330), -PLACE.o[0], -PLACE.o[1]), -YAW, origin=(0, 0))
    with k.at(*PLACE.o, 0, yaw=YAW):
        for q in (-1, 1):
            with k.at(q * PYLON, 0):
                pylon(k)
        deck(k)
        cables(k)
        ends(k, laid)
        for start, line, half in steps_near(PLACE, NAME, road):      # the flights of steps from the pavements down to Március 15. tér
            flight(k, PLACE, start, line, float(road.z(start[0])) + FOOTWAY, half, "stone", lambda k, P: slab_fence(k, P + [0, 0, 0.02], 1.05, 1.5, "white", "fence", 0.14))
        if k.lod < 2:
            s = np.linspace(-ANCHOR, ANCHOR, 60)
            edge = Polygon([*zip(s, -half_width(s) + 0.3), *zip(s[::-1], half_width(s[::-1]) - 0.3)])
            legs = shapely.union_all([shapely.box(a * PYLON - 1.9, b * 10.78 - 1.35, a * PYLON + 1.9, b * 10.78 + 1.35) for a in (-1, 1) for b in (-1, 1)])
            with k.use("asphalt"):
                drape(k, edge.difference(laid).difference(legs), road, FOOTWAY - 0.004)
    calm(k)


if __name__ == "__main__":
    coarse_light(8.0, 26.0)
    export("elisabeth_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), deck=LINES, pads=PADS,
           info={"name": "Elisabeth Bridge", "local": "Erzsébet híd", "year": 1964, "by": "Pál Sávoly"})
