"""Boats and landing stages of the Danube at Budapest.

    python vehicles/boat_all.py                    all          (from pipeline/)
    python vehicles/boat_all.py boat_hotel         some
    python vehicles/boat_all.py boat_hotel preview <folder>

Frame: bow at y = 0 looking to -y, x across (port, the left side, is x > 0), z = 0 the surface of the water. Dimensions are typical ones for each kind of ship (see docs/VEHICLES.md).
"""
import functools
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import export  # noqa: E402
from kit.kit import preview  # noqa: E402
from vehicles import boat_kit as b  # noqa: E402
from vehicles import rail_common  # noqa: E402
from vehicles import road_parts as parts  # noqa: E402
from vehicles.boat_kit import Hull, House  # noqa: E402
from vehicles.road_pack import squeeze  # noqa: E402

CLOTHS = ("cloth1", "cloth2", "cloth3")


def crowd(k, rng, spots, share=0.5, sits=False):
    if k.lod:
        return
    for x, y, z, yaw in spots:
        if rng.random() < share:
            parts.person(k, x, y, z, yaw=yaw + float(rng.uniform(-20, 20)), sits=sits, cloth=CLOTHS[rng.integers(3)], legs=("cloth1", "cloth3")[rng.integers(2)], h=float(rng.uniform(1.58, 1.85)))


# ---- the sightseeing boat: 36 m, a long glass saloon ----
def tour(k):
    b.materials(k, hull="#ecece8", stripe="#23457c", foot="#1d2833", house="#efefec", deck="#8b7660", seat="#6b2f33")
    rng = np.random.default_rng(3)
    L, B = 36.0, 6.4
    hull = Hull(L, B, bow=0.24, stern=0.07, sheer=(1.75, 1.0, 1.05), flare=0.10)
    hull.build(k, [(DEEP := b.DEEP, "foot"), (0.12, "hull"), (0.62, "stripe"), (0.80, "hull")], bulwark=0.12, cap="white")
    z = 0.9
    # the saloon: glass from knee height into the roof
    s = House(k, 7.6, 21.4, 5.5, z, 2.25, front=1.0, rear=0.15, corner=0.5, bulge=0.35, tumble=0.28, inset=0.7, edge=0.45, roof="roof")
    s.panes(0, 1.1, 21.0, 0.42, 2.08, 1.42, 0.07)
    s.front(2.2, 0.45, 2.0, 3)
    s.back_panes([(-1.9, -0.85), (0.85, 1.9)], 0.75, 1.85)
    s.back_panes([(-0.75, -0.03), (0.03, 0.75)], 0.08, 1.95)         # double door to the stern
    s.build(lining="lining")
    top = z + 2.25
    if k.lod == 0:                                                   # glass strips in the roof, ribs, air conditioning
        with k.use("glassdark"):
            for i in range(12):
                y = 9.6 + i * 1.55
                for x in (-0.98, 0.98):
                    k.box(1.5, 1.25, 0.03, x, y, top)
        for i in range(12):
            for x in (-1.25, 1.25):
                b.table(k, x, 10.0 + 1.5 * i, z, w=0.8, d=0.8)
                k.lamp(x, 10.0 + 1.5 * i, z + 1.9, 2.7) if i % 2 == 0 else None
        with k.use("lamp"), k.nocollide():
            for x in (-2.0, 0, 2.0):
                k.box(0.08, 19.5, 0.03, x, 18.4, z + 2.12 if x == 0 else z + 1.95, bottom=True)
        crowd(k, rng, [(x + sx * 0.62, 10.0 + 1.5 * i, z, -90 * sx) for i in range(12) for x in (-1.25, 1.25) for sx in (-1, 1)], 0.5, sits=True)
    elif k.lod == 1:
        with k.use("glassdark"):
            k.box(3.6, 17.5, 0.04, 0, 18, top)
    # the wheelhouse stands before the saloon, a step higher
    w = House(k, 5.7, 3.4, 3.3, z, 2.75, front=0.45, rear=0.25, corner=0.35, bulge=0.25, tumble=0.15, inset=0.12, edge=0.16)
    w.panes(0, 0.7, 2.3, 1.25, 2.4, 0.8, 0.07)
    w.front(1.72, 1.25, 2.4, 3, 0.07)
    w.build(lining="lining")
    if k.lod == 0:
        parts.person(k, 0.35, 7.6, z + 0.5, cloth="cloth1")
        with k.use("black"):
            k.box(2.2, 0.5, 0.95, 0, 6.9, z)
        with k.use("rail"), k.nocollide():                           # radar, mast, horn
            k.tube([(0, 7.9, z + 2.7), (0, 7.9, z + 4.3)], 0.035, 5)
            k.box(1.5, 0.16, 0.1, 0, 7.6, z + 3.15, bottom=True)
            k.box(0.7, 0.05, 0.05, 0, 7.9, z + 3.9, bottom=True)
        with k.use("white"):
            k.cylinder(0.12, 0.25, 0, 7.6, z + 2.72, n=8)
    # open deck at the stern with benches under an awning
    if k.lod < 2:
        with k.use("white"):
            for x in (-2.4, 2.4):
                for y in (29.6, 32.6):
                    k.box(0.08, 0.08, 2.15, x, y, z)
            k.box(5.2, 3.7, 0.09, 0, 31.1, z + 2.13, bottom=True)
    if k.lod == 0:
        with k.use("deck"):
            for x in (-1.9, 1.9):
                k.box(0.45, 3.2, 0.45, x, 31.2, z)
            k.box(2.6, 0.45, 0.45, 0, 33.6, z)
        crowd(k, rng, [(x, y, z, 90 if x > 0 else -90) for x in (-1.9, 1.9) for y in (29.9, 30.6, 31.3, 32.1)], 0.6, sits=True)
        crowd(k, rng, [(0.3, 30.4, z, 30), (-0.6, 31.0, z, 200), (1.0, 4.4, z + 0.3, 0)], 0.99)
        b.string_lights(k, (-2.5, 29.3, z + 2.12), (-2.5, 32.9, z + 2.12), 0, 0.6)
        b.string_lights(k, (2.5, 29.3, z + 2.12), (2.5, 32.9, z + 2.12), 0, 0.6)
    o = hull.outline(k, 0.12)
    b.railing(k, [(x, y, float(hull.sheer(y / L)) - 0.05) for x, y in o if y < 7.0 and x >= 0][::-1] + [(x, y, float(hull.sheer(y / L)) - 0.05) for x, y in o if y < 7.0 and x < 0][::-1], 0.95, step=1.3)
    b.railing(k, [(x, y, float(hull.sheer(y / L))) for x, y in o if y > 28.5], 0.95, step=1.4)
    if k.lod == 0:
        with k.use("black"):                                         # anchor winch
            k.box(0.9, 0.5, 0.45, 0, 3.0, 1.35)
        with k.use("rubber"):
            for y in (9, 14, 19, 24):
                for sd in (-1, 1):
                    k.box(0.16, 0.5, 0.5, sd * (float(hull.half(y / L)) + 0.06), y, 0.35, bottom=True)
        for sd in (-1, 1):
            b.lifebuoy(k, sd * 2.76, 8.7, z + 0.62, sd)
    b.nav_lights(k, 1.75, 7.0, z + 2.5, (7.9, z + 2.7, z + 4.4))
    b.flagstaff(k, L - 0.5, 1.0)


# ---- the boat of public transport: 27 m, saloon below, open deck above ----
def bkk(k):
    b.materials(k, hull="#eeeeea", stripe="#e8b400", foot="#1f2a36", house="#efefeb", deck="#6f7a78", accent="#e8b400", seat="#33406e")
    rng = np.random.default_rng(5)
    L, B = 27.0, 5.6
    hull = Hull(L, B, bow=0.26, stern=0.05, sheer=(1.55, 0.95, 0.95), flare=0.10)
    hull.build(k, [(b.DEEP, "foot"), (0.1, "hull"), (0.55, "stripe"), (0.85, "hull")], bulwark=0.1, cap="white")
    z, h = 0.85, 2.25
    s = House(k, 6.0, 17.6, 4.7, z, h, front=0.55, rear=0.05, corner=0.45, bulge=0.3, tumble=0.05, inset=0.08, edge=0.10)
    s.sh.paint("accent", s.sh.band(h - 0.42, h - 0.16))
    s.panes(0, 0.9, 4.4, 0.85, 1.75, 1.15)
    s.panes(0, 6.0, 17.0, 0.85, 1.75, 1.2)
    s.front(2.0, 0.85, 1.75, 3)
    for sd in (-1, 1):                                               # doors amidships
        s.sh.paint("accent", s.sh.side(sd, 4.65, 5.85, 0.03, 1.95))
        s.sh.paint(s.see, s.sh.side(sd, 4.8, 5.7, 0.75, 1.82))
    s.back_panes([(-1.75, -0.6), (0.6, 1.75)], 0.85, 1.75)
    s.back_panes([(-0.42, 0.42)], 0.08, 1.9)
    s.build(lining="lining")
    if k.lod == 0:
        for i in range(11):
            y = 8.2 + i * 1.32
            if not 10.4 < y < 12.2:
                for x in (-1.6, 1.6):
                    parts.seat(k, x, y, z, wide=1.0)
        crowd(k, rng, [(x + d, 8.2 + i * 1.32, z, 0) for i in range(11) for x in (-1.6, 1.6) for d in (-0.25, 0.25) if not 10.4 < 8.2 + i * 1.32 < 12.2], 0.35, sits=True)
        for y in np.arange(8.5, 23, 3.0):
            k.lamp(0, float(y), z + 1.9, 7.8)
        with k.use("lampwhite"), k.nocollide():
            k.box(0.12, 15.5, 0.03, 0, 15, z + h - 0.12, bottom=True)
    # upper deck with a roof over its stern half, wheelhouse in front
    u = z + h
    w = House(k, 6.6, 3.0, 3.0, u, 2.1, front=0.3, rear=0.1, corner=0.25, bulge=0.15, tumble=0.1, inset=0.1, edge=0.12)
    w.panes(0, 0.45, 2.7, 0.9, 1.8, 1.1)
    w.front(1.6, 0.9, 1.8, 3)
    w.build(lining="lining")
    with k.use("deck"):
        k.box(4.5, 17.0, 0.03, 0, 14.9, u)
    if k.lod == 0:
        parts.person(k, 0.3, 8.2, u, cloth="cloth1")
        with k.use("black"):
            k.box(1.8, 0.4, 0.95, 0, 7.45, u)
    with k.use("white"):
        k.box(4.7, 8.6, 0.10, 0, 18.6, u + 2.15, bottom=True)
        for y in (14.6, 18.6, 22.6):
            for x in (-2.15, 2.15):
                k.box(0.08, 0.08, 2.15, x, y, u)
    with k.use("accent"):
        k.box(4.74, 8.64, 0.05, 0, 18.6, u + 2.17, bottom=True, top=False)
    b.railing(k, [(1.5, 6.9, u), (2.25, 7.4, u), (2.25, 23.4, u), (-2.25, 23.4, u), (-2.25, 7.4, u), (-1.5, 6.9, u)], 1.05, step=1.5)
    if k.lod == 0:
        for i in range(7):
            for x in (-1.35, 1.35):
                with k.at(x, 11.6 + 1.6 * i, u), k.use("seat"):
                    parts.slab(k, [(-0.2, 0.0), (0.22, 0.0), (0.24, 0.42), (-0.22, 0.45)], -0.55, 0.55)
                    parts.slab(k, [(0.18, 0.42), (0.24, 0.42), (0.33, 0.86), (0.28, 0.87)], -0.55, 0.55)
        crowd(k, rng, [(x, 11.6 + 1.6 * i, u, 0) for i in range(7) for x in (-1.6, -1.1, 1.1, 1.6)], 0.3, sits=True)
        crowd(k, rng, [(1.95, 13.0, u, 90), (-1.9, 16.2, u, -80), (0, 22.6, u, 180)], 0.99)
        with k.use("lampwhite"), k.nocollide():
            for y in (15.5, 18.6, 21.7):
                k.box(1.2, 0.12, 0.05, 0, y, u + 2.08, bottom=True)
        k.lamp(0, 18.6, u + 1.8, 9)
        with k.use("rail"), k.nocollide():
            k.tube([(0, 9.0, u + 2.0), (0, 9.0, u + 3.6)], 0.035, 5)
            k.box(1.3, 0.14, 0.1, 0, 9.0, u + 2.7, bottom=True)
        for sd in (-1, 1):
            b.lifebuoy(k, sd * 2.36, 11.1, z + 1.3, sd)
        with k.use("rubber"):
            for y in (7, 11.2, 16, 21):
                for sd in (-1, 1):
                    k.box(0.16, 0.5, 0.55, sd * (float(hull.half(y / L)) + 0.06), y, 0.25, bottom=True)
        with k.use("black"):
            k.box(0.8, 0.5, 0.4, 0, 2.4, 1.2)
    with k.use("black"):
        k.box(1.7, 0.05, 0.32, 0, 6.62, u + 0.36, bottom=True)
    o = hull.outline(k, 0.1)
    edge = lambda y: float(hull.sheer(y / L)) - 0.03
    b.railing(k, [(x, y, edge(y)) for x, y in o if y < 5.8 and x >= 0][::-1] + [(x, y, edge(y)) for x, y in o if y < 5.8 and x < 0][::-1], 0.95, step=1.2)
    b.railing(k, [(x, y, edge(y)) for x, y in o if y > 23.4], 0.95, step=1.2)
    b.nav_lights(k, 1.6, 7.2, u + 1.85, (9.0, u + 2.0, u + 3.7))
    b.flagstaff(k, L - 0.4, 0.95)


# ---- the hotel ship: 110 x 11.4 m ----
def hotel(k):
    b.materials(k, hull="#f0f0ec", stripe="#2b4a72", foot="#28333f", house="#f1f1ee", deck="#93806a", roof="#cfd2d2", accent="#2b4a72", seat="#6f7f8a")
    rng = np.random.default_rng(7)
    L, B = 110.0, 11.4
    hull = Hull(L, B, bow=0.10, stern=0.03, sheer=(3.1, 2.0, 2.0), flare=0.03, square=0.93, rake=0.03)
    hull.build(k, [(b.DEEP, "foot"), (0.25, "hull"), (0.55, "stripe"), (0.72, "hull")], bulwark=0.15, cap="white")
    if k.lod == 0:                                                   # windows of the lowest cabins, just above the water
        with k.use("glassfar"):
            for i in range(30):
                y = 17 + i * 2.7
                for sd in (-1, 1):
                    x = sd * (float(hull.half(y / L)) + 0.004)
                    q = [(x, y - 0.75, 1.02), (x, y + 0.75, 1.02), (x, y + 0.75, 1.52), (x, y - 0.75, 1.52)]
                    k.face(q if sd > 0 else q[::-1])
    z1, h = 1.85, 2.75
    cabins = lambda i, s: "glassfar" if rng.random() < 0.42 else "glassdark"
    for deck, (y0, y1, wide) in enumerate(((9.0, 104.0, 10.9), (9.6, 104.0, 10.9))):
        z = z1 + deck * h
        s = House(k, y0, y1 - y0, wide, z, h, front=0.5 if deck == 0 else 0.9, rear=0.0, corner=1.6, bulge=1.1, tumble=0.0, inset=0.04, edge=0.05)
        # saloon in front with glass from floor to ceiling, then cabins with French balconies
        s.panes(0, 3.6, 19.0, 0.35, 2.35, 1.9, 0.10, pick=lambda i, sd: "glassfar")
        s.front(4.6, 0.35, 2.35, 7, 0.10, see="glassfar")
        s.panes(0, 21.0, y1 - y0 - 3.0, 0.14, 2.28, 1.35, 0.12, pick=cabins)
        s.back_panes([(-4.0 + 1.6 * i, -2.5 + 1.6 * i) for i in range(5)] if k.lod == 0 else [(-4.0, 4.0)], 0.3, 2.3, "glassfar")   # saloon at the stern
        s.sh.paint("accent", s.sh.band(h - 0.20, h - 0.08))
        s.build()
        if k.lod < 2:                                                # rails of the balconies
            for sd in (-1, 1):
                x = sd * (wide / 2 + 0.05)
                b.railing(k, [(x, y0 + 21.0, z), (x, y1 - 3.0, z)], 1.0, step=2.7, bars=3)
    top = z1 + 2 * h
    with k.use("deck"):
        k.box(10.3, 88.0, 0.03, 0, 58.0, top)
    b.railing(k, [(4.0, 11.2, top), (5.3, 13.4, top), (5.3, 103.6, top), (-5.3, 103.6, top), (-5.3, 13.4, top), (-4.0, 11.2, top)], 1.05, step=2.2, bars=2, closed=True)
    # wheelhouse, awnings, chairs, chimneys on the sun deck
    w = House(k, 24.0, 4.2, 5.2, top, 2.3, front=0.35, rear=0.1, corner=0.5, bulge=0.3, tumble=0.1, inset=0.15, edge=0.2)
    w.panes(0, 0.8, 3.7, 0.9, 1.95, 1.4)
    w.front(2.4, 0.9, 1.95, 4)
    w.build(lining="lining")
    with k.use("white"):
        for y0, y1 in ((36.0, 50.0), (72.0, 82.0)):
            k.box(8.6, y1 - y0, 0.14, 0, (y0 + y1) / 2, top + 2.35, bottom=True)
            if k.lod < 2:
                for y in np.linspace(y0 + 0.4, y1 - 0.4, 4):
                    for x in (-4.0, 4.0):
                        k.box(0.1, 0.1, 2.35, x, float(y), top)
        k.box(2.2, 5.0, 1.5, 0, 94.0, top)
        k.box(1.6, 1.6, 1.9, 0, 88.0, top)
    if k.lod == 0:
        parts.person(k, 0.6, 25.9, top, cloth="cloth1")
        for y0, n in ((37.2, 7), (73.0, 5)):
            for i in range(n):
                for x in (-2.6, 0.0, 2.6):
                    b.table(k, x, y0 + 1.8 * i, top, w=0.7, d=0.7)
        with k.use("seat"), k.nocollide():                           # deck chairs
            for i in range(11):
                for x in (-3.9, -2.9, 2.9, 3.9):
                    with k.at(x, 53.0 + 1.55 * i, top):
                        k.box(0.62, 1.25, 0.09, 0, 0, 0.26, bottom=True)
                        k.beam((0, 0.6, 0.32), (0, 1.0, 0.78), 0.62, 0.07)
        crowd(k, rng, [(float(rng.uniform(-4.6, 4.6)), float(y), top, float(rng.uniform(0, 360))) for y in np.linspace(30, 86, 16)], 0.75)
        with k.use("rail"), k.nocollide():
            k.tube([(0, 31.0, top), (0, 31.0, top + 4.2)], 0.06, 6)
            k.box(2.6, 0.25, 0.16, 0, 27.6, top + 2.65, bottom=True)
        with k.use("lampwhite"), k.nocollide():
            for y0, y1 in ((36.5, 49.5), (72.5, 81.5)):
                for x in (-2.6, 2.6):
                    k.box(0.12, y1 - y0, 0.04, x, (y0 + y1) / 2, top + 2.3, bottom=True)
        for y in (39, 43, 47, 74, 78):
            k.lamp(0, y, top + 2.0, 9)
        with k.use("rubber"):
            for y in np.arange(14, 100, 9.0):
                for sd in (-1, 1):
                    k.box(0.2, 0.9, 0.9, sd * (float(hull.half(y / L)) + 0.08), float(y), 0.4, bottom=True)
        with k.use("black"):
            for x in (-1.2, 1.2):
                k.box(0.8, 0.9, 0.7, x, 4.6, 2.6)
    if k.lod < 2:                                                    # small lamps along the edge of the sun deck
        for sd in (-1, 1):
            b.string_lights(k, (sd * 5.35, 13.5, top + 0.12), (sd * 5.35, 103.5, top + 0.12), 0, 3.0, r=0.05)
    o = hull.outline(k, 0.15)
    edge = lambda y: float(hull.sheer(y / L)) - 0.05
    b.railing(k, [(x, y, edge(y)) for x, y in o if y < 8.8 and x >= 0][::-1] + [(x, y, edge(y)) for x, y in o if y < 8.8 and x < 0][::-1], 1.0, step=1.8)
    b.railing(k, [(x, y, edge(y)) for x, y in o if y > 104.2], 1.0, step=1.8)
    b.nav_lights(k, 2.8, 25.5, top + 1.9, (31.0, top, top + 4.3))
    b.flagstaff(k, L - 0.5, 2.0, 2.6)


# ---- a restaurant ship at its mooring, an old steamer with funnel ----
def restaurant(k):
    b.materials(k, hull="#23292e", stripe="#e8e4d8", foot="#5b2320", house="#ece7da", deck="#7d6148", roof="#b9b5a8", accent="#7b2a26", seat="#5a3a2a")
    rng = np.random.default_rng(9)
    L, B = 58.0, 8.6
    hull = Hull(L, B, bow=0.20, stern=0.12, sheer=(2.3, 1.35, 1.6), flare=0.06, square=0.55, rake=0.02)
    hull.build(k, [(b.DEEP, "foot"), (0.15, "hull"), (1.05, "stripe"), (1.17, "hull")], bulwark=0.12, cap="stripe")
    z, h = 1.25, 2.55
    s = House(k, 10.0, 37.0, 7.4, z, h, front=0.15, rear=0.1, corner=1.0, bulge=0.5, tumble=0.0, inset=0.05, edge=0.08)
    s.panes(0, 1.6, 35.6, 0.75, 2.1, 1.55, 0.35)
    s.front(2.9, 0.75, 2.1, 4, 0.35)
    s.sh.paint("accent", s.sh.band(0.42, 0.50))
    s.build(lining="lining")
    u = z + h
    if k.lod == 0:
        for i in range(14):
            for x in (-2.5, 0.0, 2.5):
                b.table(k, x, 13.0 + 2.35 * i, z)
        crowd(k, rng, [(x + sx * 0.62, 13.0 + 2.35 * i, z, -90 * sx) for i in range(14) for x in (-2.5, 0.0, 2.5) for sx in (-1, 1)], 0.4, sits=True)
        for y in np.arange(13, 46, 4.6):
            k.lamp(0, float(y), z + 2.0, 10.2)
        with k.use("lamp"), k.nocollide():
            for i in range(14):
                for x in (-2.5, 2.5):
                    k.box(0.22, 0.22, 0.16, x, 13.0 + 2.35 * i, z + 1.95, bottom=True)
    with k.use("deck"):                                              # upper deck, wider than the house, with an awning
        k.box(8.2, 40.0, 0.12, 0, 28.6, u - 0.04, bottom=True)
    v = House(k, 24.0, 14.0, 4.6, u + 0.08, 2.35, front=0.1, rear=0.1, corner=0.6, bulge=0.2, tumble=0.0, inset=0.05, edge=0.08)
    v.panes(0, 0.9, 13.2, 0.7, 1.95, 1.45, 0.3)
    v.front(1.9, 0.7, 1.95, 3, 0.3)
    v.build(lining="lining")
    w = House(k, 11.4, 3.0, 3.4, u + 0.08, 2.2, front=0.1, rear=0.05, corner=0.3, bulge=0.15, tumble=0.0, inset=0.05, edge=0.08)
    w.panes(0, 0.5, 2.7, 0.95, 1.8, 1.0, 0.12)
    w.front(1.5, 0.95, 1.8, 3, 0.12)
    w.build(lining="lining")
    b.railing(k, [(3.4, 9.2, u + 0.08), (4.0, 10.2, u + 0.08), (4.0, 48.4, u + 0.08), (-4.0, 48.4, u + 0.08), (-4.0, 10.2, u + 0.08), (-3.4, 9.2, u + 0.08)], 1.05, step=1.9, bars=3, mat="white", closed=True)
    # funnel with a red band, two masts with lamps between them
    n = 18
    with k.use("black"):
        k.lathe([(0.85, 0), (0.85, 5.4), (0.72, 5.4)], n, 0, 21.0, u + 0.08)
    with k.use("accent"):
        k.lathe([(0.88, 3.5), (0.88, 4.4)], n, 0, 21.0, u + 0.08)
    if k.lod < 2:
        with k.use("stripe"), k.nocollide():
            for y in (8.0, 50.0):
                k.tube([(0, y, 1.6), (0, y, 11.4)], [0.12, 0.06], 7)
        with k.use("house"):                                         # awnings at both ends of the upper deck
            for y0, y1 in ((15.6, 19.4), (39.0, 48.0)):
                k.box(7.6, y1 - y0, 0.06, 0, (y0 + y1) / 2, u + 2.5, bottom=True)
                for y in (y0 + 0.2, y1 - 0.2):
                    for x in (-3.7, 3.7):
                        k.box(0.07, 0.07, 2.45, x, y, u + 0.08)
    if k.lod == 0:
        for i in range(4):
            for x in (-2.6, 0, 2.6):
                b.table(k, x, 40.4 + 2.0 * i, u + 0.08)
        crowd(k, rng, [(x + sx * 0.62, 40.4 + 2.0 * i, u + 0.08, -90 * sx) for i in range(4) for x in (-2.6, 0, 2.6) for sx in (-1, 1)], 0.4, sits=True)
        for y in (41.5, 45.5, 17.5):
            k.lamp(0, y, u + 2.2, 9)
    for a, c in (((0, 8.0, 11.2), (0, 21.0, 9.2)), ((0, 21.0, 9.2), (0, 50.0, 11.2)), ((0, 8.0, 11.2), (0, 0.6, 2.6)), ((0, 50.0, 11.2), (0, 57.4, 2.2))):
        if k.lod < 2:
            b.string_lights(k, a, c, 0.7, 0.9, r=0.055)
    for sd in (-1, 1):
        if k.lod < 2:
            b.string_lights(k, (sd * 4.05, 10.2, u + 1.2), (sd * 4.05, 48.4, u + 1.2), 0, 1.5, r=0.045)
    o = hull.outline(k, 0.12)
    edge = lambda y: float(hull.sheer(y / L)) - 0.03
    b.railing(k, [(x, y, edge(y)) for x, y in o if y < 9.8 and x >= 0][::-1] + [(x, y, edge(y)) for x, y in o if y < 9.8 and x < 0][::-1], 1.0, step=1.6, mat="white")
    b.railing(k, [(x, y, edge(y)) for x, y in o if y > 47.2], 1.0, step=1.6, mat="white")
    if k.lod == 0:
        for sd in (-1, 1):
            for y in (12, 24, 36):
                b.lifebuoy(k, sd * 4.06, y, u + 0.6, sd)
    b.flagstaff(k, L - 0.8, 1.6, 2.4)


# ---- freight ----
def barge(k):
    """Lighter of 76.5 x 11 m: hatch covers over the front of the hold, sand and gravel in the open rest."""
    b.materials(k, hull="#25282b", stripe="#c9ccc6", foot="#3a1f1c", house="#949d90", deck="#5c5f60")
    L, B, T = 76.5, 11.0, 1.35
    side = B / 2
    prof = [(0.0, T), (0.6, 0.2), (3.2, b.DEEP), (L - 1.2, b.DEEP), (L, 0.4), (L, T)]
    with k.use("hull"):
        for (y0, z0), (y1, z1) in zip(prof[:-1], prof[1:]):          # raked ends
            if z0 > b.DEEP or z1 > b.DEEP:
                k.face([(-side, y0, z0), (side, y0, z0), (side, y1, z1), (-side, y1, z1)][::-1])
        for sd in (-1, 1):
            q = [(sd * side, y, z) for y, z in prof]
            k.face(q if sd > 0 else q[::-1])
    with k.use("stripe"):
        for sd in (-1, 1):
            k.box(0.06, 5.0, 0.12, sd * (side + 0.02), 7.0, T - 0.5, bottom=True)      # the draught mark at the bow
    hold = Polygon([(-4.4, 6.0), (4.4, 6.0), (4.4, L - 6.0), (-4.4, L - 6.0)])
    with k.use("steel"):
        k.flat(Polygon([(-side, 0), (side, 0), (side, L), (-side, L)]).difference(hold), T)
    with k.use("house"):                                             # coaming
        for y0, y1, x0, x1 in ((6.0, L - 6.0, 4.4, 4.52), (6.0, L - 6.0, -4.52, -4.4)):
            k.box(x1 - x0, y1 - y0, 0.95, (x0 + x1) / 2, (y0 + y1) / 2, T)
        for y in (6.0, L - 6.0):
            k.box(9.04, 0.12, 0.95, 0, y, T)
        if k.lod == 0:
            for y in np.arange(9.0, L - 7, 3.2):
                for sd in (-1, 1):
                    k.box(0.35, 0.1, 0.9, sd * 4.68, float(y), T)
    split = 40.0                                                     # the covers end here
    with k.use("house"):                                             # covers of 4.25 m, every second one lies higher
        for i, y in enumerate(np.linspace(6.0, split, 9)[:-1]):
            w, z, d = 4.62, T + 0.95, 0.16 * (i % 2)
            arc = [(-w, z - 0.1), (-w, z + 0.12 + d), (-w * 0.5, z + 0.36 + d), (w * 0.5, z + 0.36 + d), (w, z + 0.12 + d), (w, z - 0.1)]
            y1 = y + (split - 6.0) / 8 + 0.12
            for (xa, za), (xb, zb) in zip(arc[:-1], arc[1:]):
                k.face([(xa, y, za), (xa, y1, za), (xb, y1, zb), (xb, y, zb)][::-1])
            k.face([(x, y, z) for x, z in arc][::-1]); k.face([(x, y1, z) for x, z in arc])
    # heaps
    rng = np.random.default_rng(4)
    ny, nx = [(30, 11), (11, 5), (4, 3)][k.lod]
    yy, xx = np.linspace(split - 0.5, L - 6.05, ny), np.linspace(-4.38, 4.38, nx)
    X, Y = np.meshgrid(xx, yy)
    c = np.linspace(split + 5, L - 11, 4)
    H = T + 0.15 + np.max([1.75 * np.clip(1 - np.hypot((Y - m) / 6.4, X / 5.6) ** 1.25, 0, 1) for m in c], 0) + (rng.uniform(-0.05, 0.05, X.shape) if k.lod == 0 else 0)
    V = np.stack([X, Y, H], -1)
    dy, dx = np.gradient(H, yy, xx)
    N = np.stack([-dx, -dy, np.ones_like(H)], -1)
    i, j = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
    a = (i * nx + j).reshape(-1)
    with k.use("gravel"):
        k.mesh(V.reshape(-1, 3), np.concatenate([np.column_stack([a, a + 1, a + nx + 1]), np.column_stack([a, a + nx + 1, a + nx])]), None, (N / np.linalg.norm(N, axis=-1, keepdims=True)).reshape(-1, 3))
    if k.lod < 2:
        with k.use("black"):
            for y in (1.6, 4.2, L - 1.6, L - 4.2):
                for x in (-4.4, 4.4):
                    k.cylinder(0.16, 0.5, x, y, T, n=8)
            k.box(1.6, 1.0, 0.8, 0, 3.0, T)
        b.railing(k, [(-5.2, 1.0), (-5.2, 5.4)], 1.0, T); b.railing(k, [(5.2, 1.0), (5.2, 5.4)], 1.0, T)
        with k.use("rail"):
            k.tube([(0, 1.8, T), (0, 1.8, T + 2.6)], 0.05, 5)
        with k.use("lampwhite"):
            k.box(0.2, 0.2, 0.24, 0, 1.8, T + 2.6, bottom=True)


def pusher(k):
    """Push boat of 24 x 9.6 m: a square bow with two knees, the wheelhouse on top."""
    b.materials(k, hull="#a82a22", stripe="#e9e6dc", foot="#3a1f1c", house="#eae7de", deck="#5d6360", roof="#c3c6c4", accent="#a82a22")
    L, B, T = 24.0, 9.6, 1.5
    s = B / 2
    prof = [(0.0, T), (0.0, 0.0), (1.4, b.DEEP), (L - 2.0, b.DEEP), (L, 0.5), (L, T)]
    for (y0, z0), (y1, z1) in zip(prof[:-1], prof[1:]):
        if z0 > b.DEEP or z1 > b.DEEP:
            with k.use("hull"):
                k.face([(-s, y0, z0), (s, y0, z0), (s, y1, z1), (-s, y1, z1)][::-1])
    with k.use("hull"):
        for sd in (-1, 1):
            q = [(sd * s, y, z) for y, z in prof]
            k.face(q if sd > 0 else q[::-1])
    with k.use("stripe"):
        for sd in (-1, 1):
            k.box(0.1, L - 0.1, 0.12, sd * (s + 0.01), L / 2, T - 0.1, bottom=True)
    with k.use("steel"):
        k.flat([(-s, 0), (s, 0), (s, L), (-s, L)], T)
    with k.use("black"):
        for x in (-2.6, 2.6):                                        # knees
            parts.slab(k, [(-0.35, 0.3), (0.9, 0.3), (0.9, T + 1.9), (0.0, T + 1.9), (-0.35, T + 1.4)], x - 0.35, x + 0.35)
    h1 = House(k, 5.2, 14.6, 7.0, T, 2.5, front=0.05, rear=0.05, corner=0.4, bulge=0.05, tumble=0.0, inset=0.05, edge=0.06)
    h1.panes(0, 1.0, 13.6, 1.05, 1.85, 2.1, 1.1)
    h1.front(2.9, 1.05, 1.85, 3, 0.9)
    h1.sh.paint("accent", h1.sh.band(0.0, 0.32))
    if k.lod == 0:
        for sd in (-1, 1):
            h1.sh.paint("accent", h1.sh.side(sd, 6.75, 7.55, 0.05, 2.0))
    h1.build(lining="lining")
    h2 = House(k, 6.4, 8.0, 5.4, T + 2.5, 2.4, front=0.05, rear=0.05, corner=0.35, bulge=0.05, tumble=0.0, inset=0.05, edge=0.06)
    h2.panes(0, 0.9, 7.2, 1.0, 1.8, 2.1, 1.1)
    h2.front(2.1, 1.0, 1.8, 2, 0.9)
    h2.build(lining="lining")
    h3 = House(k, 6.9, 4.4, 4.4, T + 4.9, 2.4, front=-0.25, rear=0.0, corner=0.3, bulge=0.15, tumble=-0.08, inset=0.03, edge=0.05)
    h3.panes(0, 0.4, 4.0, 0.95, 2.05, 1.2)
    h3.front(2.05, 0.95, 2.05, 4)
    h3.back(1.7, 1.0, 1.95)
    h3.build(lining="lining")
    if k.lod == 0:
        parts.person(k, 0.3, 8.6, T + 4.9, cloth="cloth1")
        with k.use("black"):
            k.box(3.2, 0.5, 0.95, 0, 7.6, T + 4.9)
        for z in (T + 2.0, T + 4.4):
            k.lamp(0, 9.0, z, 4.5)
        k.lamp(0, 9.4, T + 6.9, 1.5)
    with k.use("black"):                                             # funnels
        for x in (-2.2, 2.2):
            k.lathe([(0.38, 0), (0.38, 2.6), (0.3, 2.6)], 12, x, 16.4, T + 2.5)
    b.railing(k, [(3.4, 5.4), (3.4, 19.6), (-3.4, 19.6), (-3.4, 5.4)], 1.0, T + 2.5, step=1.6, mat="white", closed=True)
    b.railing(k, [(2.6, 6.6), (2.6, 14.2), (-2.6, 14.2), (-2.6, 6.6)], 1.0, T + 4.9, step=1.6, mat="white", closed=True)
    b.railing(k, [(4.7, 0.4), (4.7, 23.7), (-4.7, 23.7), (-4.7, 0.4)], 1.0, T, step=2.0)
    if k.lod < 2:
        with k.use("rail"), k.nocollide():
            k.tube([(0, 10.6, T + 7.2), (0, 10.6, T + 10.6)], 0.06, 6)
            k.box(2.2, 0.2, 0.14, 0, 10.2, T + 7.9, bottom=True)
        with k.use("lampwhite"), k.nocollide():
            for z in (8.4, 9.4, 10.5):
                k.box(0.16, 0.16, 0.2, 0, 10.6, T + z, bottom=True)
            for x in (-3.6, 3.6):
                k.box(0.2, 0.1, 0.14, x, 5.1, T + 2.3, bottom=True)
    if k.lod == 0:
        with k.use("rubber"):
            for y in np.arange(2.5, 23, 3.2):
                for sd in (-1, 1):
                    with k.at(sd * (s + 0.06), float(y), 0.75, roll=-90 * sd):
                        k.lathe([(0.22, 0), (0.44, 0), (0.48, 0.1), (0.42, 0.2), (0.22, 0.2)], 10)
        with k.use("black"):
            for x in (-3.4, 3.4):
                k.box(0.9, 0.9, 0.8, x, 2.6, T)
                k.box(0.9, 0.9, 0.8, x, 21.6, T)
    b.nav_lights(k, 2.28, 8.5, T + 6.1)
    b.flagstaff(k, L - 0.4, T, 2.2)


# ---- small boats ----
def police(k):
    """Boat of the water police, 11.5 x 3.6 m."""
    b.materials(k, hull="#1f3b6e", stripe="#e9e9e4", foot="#1b2027", house="#eeeeea", deck="#73797b", accent="#1f3b6e", seat="#22262b")
    L, B = 11.5, 3.6
    hull = Hull(L, B, bow=0.42, stern=0.03, sheer=(1.45, 0.95, 0.85), flare=0.16, square=0.95, rake=0.08)
    hull.build(k, [(b.DEEP, "foot"), (0.1, "hull"), (0.62, "stripe"), (0.76, "hull")], bulwark=0.14, cap="rubber", deck="steel")
    z = 0.8
    s = House(k, 3.5, 4.4, 2.6, z, 1.95, front=0.75, rear=0.1, corner=0.35, bulge=0.25, tumble=0.18, inset=0.12, edge=0.14)
    s.panes(0, 0.75, 4.0, 0.85, 1.6, 1.1, 0.08)
    s.front(1.25, 0.8, 1.6, 2, 0.08)
    s.back(0.9, 0.85, 1.6)
    s.sh.paint("accent", s.sh.band(0.42, 0.62))
    s.build(lining="lining")
    top = z + 1.95
    if k.lod == 0:
        parts.person(k, 0.55, 5.3, z, cloth="cloth1")
        parts.person(k, -0.55, 5.5, z, cloth="cloth1")
        parts.person(k, 0.4, 9.2, z, yaw=60, cloth="cloth1")
        with k.use("black"):
            k.box(2.0, 0.5, 0.9, 0, 4.75, z)
        k.lamp(0, 6.0, z + 1.7, 1.5)
    if k.lod < 2:
        with k.use("rail"), k.nocollide():
            for x in (-1.0, 1.0):
                k.tube([(x, 7.2, top - 0.1), (x * 0.8, 7.6, top + 0.9)], 0.035, 5)
            k.tube([(-0.8, 7.6, top + 0.9), (0.8, 7.6, top + 0.9)], 0.035, 5)
            k.box(0.9, 0.12, 0.09, 0, 7.5, top + 1.05)
        with k.use("lampblue"), k.nocollide():
            for x in (-0.6, 0.6):
                k.box(0.5, 0.2, 0.13, x, 5.4, top)
    b.railing(k, [(x, y, float(hull.sheer(y / L)) - 0.02) for x, y in hull.outline(k, 0.1) if y < 3.4 and x >= 0][::-1] + [(x, y, float(hull.sheer(y / L)) - 0.02) for x, y in hull.outline(k, 0.1) if y < 3.4 and x < 0][::-1], 0.65, step=1.0, bars=1)
    if k.lod == 0:
        with k.use("black"):                                         # two outboard engines
            for x in (-0.6, 0.6):
                parts.loft(k, [(0.55, parts.rounded(x - 0.2, x + 0.2, 11.35, 11.95, 0.1, 2)), (1.2, parts.rounded(x - 0.24, x + 0.24, 11.3, 12.05, 0.12, 2)), (1.45, parts.rounded(x - 0.18, x + 0.18, 11.4, 11.95, 0.1, 2))])
                k.box(0.12, 0.3, 1.1, x, 11.7, -0.5)
        with k.use("seat"):
            k.box(2.2, 0.5, 0.42, 0, 10.4, z)
        for sd in (-1, 1):
            b.lifebuoy(k, sd * 1.24, 6.9, z + 1.0, sd)
    b.nav_lights(k, 1.2, 4.6, top - 0.2, (7.6, top + 0.9, top + 1.5))
    b.flagstaff(k, L - 0.3, 0.85, 1.2)


def motor(k):
    """Open motor boat of 6.4 m."""
    b.materials(k, hull="#ecebe6", stripe="#8c2a2a", foot="#30363b", house="#ecebe6", deck="#b9a78c", accent="#8c2a2a", seat="#d9cfb8")
    L, B = 6.4, 2.3
    hull = Hull(L, B, bow=0.55, stern=0.04, sheer=(1.0, 0.72, 0.68), flare=0.2, square=0.93, rake=0.1)
    hull.build(k, [(-0.7, "foot"), (0.05, "hull"), (0.42, "stripe"), (0.54, "hull")], bulwark=0.36 if k.lod < 2 else 0.02, cap="hull")
    if k.lod < 2:
        with k.use("hull"):                                          # foredeck
            u = np.linspace(0.02, 0.42, 6)
            for a, c in zip(u[:-1], u[1:]):
                p, q = float(hull.half(a)) - 0.06, float(hull.half(c)) - 0.06
                za, zc = float(hull.sheer(a)), float(hull.sheer(c))
                k.face([(-p, a * L, za), (p, a * L, za), (q, c * L, zc), (-q, c * L, zc)])
        with k.use("glass" if k.lod == 0 else "glassfar"), k.nocollide():
            for sd in (-1, 1):
                q = [(0, 2.35, 0.8), (sd * 0.92, 2.75, 0.78), (sd * 0.80, 3.05, 1.24), (0, 2.75, 1.28)]
                k.face(q if sd > 0 else q[::-1]); k.face(q[::-1] if sd > 0 else q)
                q = [(sd * 0.92, 2.75, 0.78), (sd * 1.0, 3.6, 0.76), (sd * 0.92, 3.6, 1.02), (sd * 0.80, 3.05, 1.24)]
                k.face(q if sd > 0 else q[::-1]); k.face(q[::-1] if sd > 0 else q)
    if k.lod == 0:
        with k.use("hull"):
            k.box(1.7, 0.35, 0.42, 0, 2.95, 0.34)
        with k.use("seat"):
            for x in (-0.45, 0.45):
                k.box(0.5, 0.5, 0.32, x, 3.75, 0.34)
                k.box(0.5, 0.1, 0.42, x, 3.98, 0.66)
            k.box(1.7, 0.5, 0.36, 0, 5.3, 0.33)
            k.box(1.7, 0.1, 0.35, 0, 5.55, 0.66)
        parts.person(k, 0.45, 3.7, 0.28, sits=True, cloth="cloth3", arm=(0.1, -0.5, 0.45))
        parts.person(k, -0.45, 3.7, 0.28, sits=True, cloth="cloth2")
        with k.use("rail"), k.nocollide():
            for sd in (-1, 1):
                k.tube([(sd * 0.1, 0.35, 1.0), (sd * 0.55, 1.1, 1.12), (sd * 0.78, 1.9, 0.98), (sd * 0.85, 2.3, 0.80)], 0.018, 4)
    if k.lod < 2:
        with k.use("black"):
            parts.loft(k, [(0.45, parts.rounded(-0.18, 0.18, 6.3, 6.8, 0.09, 2)), (0.95, parts.rounded(-0.22, 0.22, 6.25, 6.9, 0.11, 2)), (1.18, parts.rounded(-0.16, 0.16, 6.35, 6.8, 0.09, 2))])
            k.box(0.1, 0.24, 1.0, 0, 6.55, -0.5)
    if k.lod == 0:
        with k.nocollide():
            with k.use("lampred"):
                k.box(0.08, 0.1, 0.07, 0.1, 0.5, 1.0)
            with k.use("lampgreen"):
                k.box(0.08, 0.1, 0.07, -0.1, 0.5, 1.0)
            with k.use("rail"):
                k.tube([(0.85, 5.9, 0.68), (0.85, 5.9, 1.5)], 0.015, 4)
            with k.use("lampwhite"):
                k.box(0.08, 0.08, 0.1, 0.85, 5.9, 1.5, bottom=True)


# ---- landing stages ----
FREEBOARD = 0.95                                                   # the deck above the water
# name -> length, width, opening in the railing on the side of the land, shelter: metres from the bow.  pipeline/landing_stages.py knows sizes and openings too
PONTOONS = {"boat_pontoon": (30.0, 6.0, (6.3, 9.1), (12.0, 19.5)), "boat_pontoon_short": (18.0, 5.0, (3.2, 6.0), (8.3, 13.3))}
GANGWAYS = (9, 12, 15, 18, 22, 27)                                 # metres; the engine stretches them by at most 15 %, so that railings and trusses keep their size
PLATE = (0.8, 0.45)                                                # metres along and down from the deck: at the steepest gangways it still leads 0.16 m down, at level ones it ends in the ground
BAY, RAILING = 1.5, 1.115                                          # metres between the posts of a gangway; height of its railing


def pontoon(k, name="boat_pontoon"):
    """Floating landing stage: float and deck of light grey steel (docs/VEHICLES.md), a shelter, bollards, two steel piles. The boats lie at x > 0, the gangway comes from x < 0 to the opening in the
    railing."""
    b.materials(k, hull="#9a9d9b", stripe="#c9cccb", foot="#2a2320", house="#e6e5df", accent="#1b56a8", seat="#7a5a3c")
    L, B, door, (y0, y1) = PONTOONS[name]
    T, x, middle = FREEBOARD, B / 2, (y0 + y1) / 2
    back, front = -x + 0.3, -x + 2.85                              # of the shelter
    ends, lamps = (2.2, L - 2.2), (door[0] - 0.4, L - 5.0 if L > 20 else L - 2.6)
    with k.use("hull"):
        k.prism([(-x, 0), (x, 0), (x, L), (-x, L)], b.DEEP, T, top=False)
    with k.use("steel"):
        k.flat([(-x, 0), (x, 0), (x, L), (-x, L)], T)
    with k.use("rubber"):
        k.box(0.18, L, 0.3, x + 0.08, L / 2, T - 0.36, bottom=True)
    if k.lod == 0:
        with k.use("rubber"):
            for y in np.arange(1.5, L, 3.0):
                with k.at(x + 0.14, float(y), 0.35, roll=-90):
                    k.lathe([(0.2, 0), (0.42, 0), (0.46, 0.1), (0.4, 0.2), (0.2, 0.2)], 10)
    with k.use("stripe"):                                            # piles that hold it
        for y in ends:
            k.cylinder(0.28, 6.3, -x - 0.42, y, -1.2, n=12)
    if k.lod < 2:
        with k.use("black"):
            for y in ends:
                k.box(0.9, 0.9, 0.3, -x - 0.35, y, T - 0.25, bottom=True)
            for y in np.linspace(3, L - 3, round(L / 8)):
                for d in (-0.22, 0.22):
                    k.cylinder(0.11, 0.42, x - 0.4, y + d, T, n=8)
        b.railing(k, [(-x + 0.08, 0.1), (-x + 0.08, door[0])], 1.05, T, step=1.5)
        b.railing(k, [(-x + 0.08, door[1]), (-x + 0.08, L - 0.1), (x - 0.1, L - 0.1)], 1.05, T, step=1.5)
        b.railing(k, [(-x + 0.08, 0.1), (x - 0.1, 0.1)], 1.05, T, step=1.5)
    # shelter
    with k.use("roof"):
        k.box(3.0, y1 - y0 + 0.5, 0.12, (back + front) / 2 + 0.05, middle, T + 2.45, bottom=True)
    with k.use("house"):
        if k.lod < 2:
            for y in (y0, middle, y1):
                for xx in (back, front):
                    k.box(0.1, 0.1, 2.45, xx, y, T)
    if k.lod < 2:
        with k.use("glass" if k.lod == 0 else "glassfar"):
            q = [(back - 0.02, y0 + 0.05, T + 0.25), (back - 0.02, y1 - 0.05, T + 0.25), (back - 0.02, y1 - 0.05, T + 2.3), (back - 0.02, y0 + 0.05, T + 2.3)]
            k.face(q); k.face(q[::-1])
            for y in (y0, y1):
                q = [(back, y, T + 0.25), (front - 0.05, y, T + 0.25), (front - 0.05, y, T + 2.3), (back, y, T + 2.3)]
                k.face(q); k.face(q[::-1])
        with k.use("seat"):
            k.box(0.45, y1 - y0 - 1.7, 0.08, back + 0.4, middle, T + 0.42, bottom=True)
            for y in (y0 + 1, middle, y1 - 1):
                k.box(0.36, 0.08, 0.42, back + 0.4, y, T)
        with k.use("sign"):
            k.box(0.08, 1.8, 0.5, front + 0.35, middle, T + 2.62)
            k.box(0.07, 0.75, 1.0, x - 1.1, y1 + 2.0, T + 1.25, bottom=True)
        with k.use("rail"):
            k.cylinder(0.04, 2.3, x - 1.1, y1 + 2.0, T, n=6)
            for y in lamps:
                k.cylinder(0.05, 3.6, -x + 0.3, y, T, n=8)
        with k.use("lamp"), k.nocollide():
            for y in lamps:
                k.box(0.3, 0.3, 0.24, -x + 0.3, y, T + 3.6, bottom=True)
            k.box(0.12, y1 - y0 - 1.5, 0.04, (back + front) / 2, middle, T + 2.41, bottom=True)
        for y in lamps:
            k.lamp(-x + 0.4, y, T + 3.3, 7)
        k.lamp((back + front) / 2, middle, T + 2.2, 4)
    if k.lod == 0:
        rng = np.random.default_rng(2)
        crowd(k, rng, [(back + 0.4, y0 + 1.5, T, -90), (back + 0.4, y0 + 3.0, T, -90)], 0.99, sits=True)
        crowd(k, rng, [(x - 2.0, middle, T, 90), (x - 1.8, y0 - 1.4, T, 70)], 0.99)
        b.lifebuoy(k, -x + 0.2, y1 + 2.4, T + 0.75, 1)


def gangway(k, L=15):
    """Bridge from the quay to a landing stage, as two of them look on photographs of 2019 (docs/VEHICLES.md): grey steel, a deck of grating between two beams, railings of four tubes, a plate that
    leads down to the ground. Its end on the stage is at y = 0, z = 0, the end on the quay at y = L: the engine tilts it."""
    b.materials(k, hull="#7d8589")
    k.material("grating", "#666d70", rough=0.75, pattern="planks", size=(1.0, 0.034), line=0.011, color2="#25292b", vary=0.03)
    w = 0.9
    with k.use("grating"):
        k.box(2 * w, L, 0.08, 0, L / 2, -0.08, bottom=True)
    with k.use("hull"):
        k.beam((0, L - 0.05, -0.02), (0, L + PLATE[0], -0.02 - PLATE[1]), 2 * w, 0.03)
    if k.lod == 2:
        with k.use("hull"):
            for sd in (-1, 1):
                k.box(0.06, L, 0.3, sd * w, L / 2, 0.8, bottom=True)
        return
    n, tubes = (round(L / BAY), (0.3, 0.55, 0.8)) if k.lod == 0 else (round(L / BAY / 2), (0.55,))
    for sd in (-1, 1):
        x = sd * (w + 0.05)
        with k.use("rail"):
            k.beam((x, 0, RAILING - 0.035), (x, L, RAILING - 0.035), 0.07, 0.07)
        with k.use("hull"):
            k.box(0.1, L, 0.24, x, L / 2, -0.22, bottom=True)
            for i in range(n + 1):
                k.beam((x, L * i / n, 0), (x, L * i / n, RAILING - 0.07), 0.05, 0.05, caps=False)
            for z in tubes:
                k.beam((x, 0, z), (x, L, z), 0.035, 0.035, caps=False)
    if k.lod == 0:
        with k.use("hull"):
            for y in range(1, L):                                    # joints between the panels of the grating
                k.box(2 * w, 0.05, 0.012, 0, y, 0)


BOARD = dict(apart=4.05, high=4.5, wide=3.4, tall=1.15, low=3.2)        # metres, from the same photographs: between the posts; their height; the board and its lower edge above the ground
WORDS, BLUE = 0.42, "#173f7c"                                           # height of the capital letter; the free typeface of the kit is wider than the real one, so it is a little smaller


def board(k):
    """Sign over the way to a landing stage for ships from abroad: the name of the city on a white board between two posts, to be read from the land (y > 0) and from the river. z = 0 is the ground."""
    b.materials(k)
    k.material("words", BLUE, rough=0.5, vary=0.0)
    with k.use("white"):
        k.box(BOARD["wide"], 0.05, BOARD["tall"], 0, 0, BOARD["low"], bottom=True)
        for sd in (-1, 1):
            x = sd * BOARD["apart"] / 2
            k.cylinder(0.075, BOARD["high"] + 0.6, x, 0, -0.6, n=10)
            for z in (0.14, BOARD["tall"] - 0.14) if k.lod < 2 else ():
                k.beam((x, 0, BOARD["low"] + z), (sd * BOARD["wide"] / 2, 0, BOARD["low"] + z), 0.06, 0.05, caps=False)
    if k.lod < 2:
        shape, wide = rail_common.letters("Budapest", WORDS)
        for turn in (0, 180):
            with k.at(0, 0, BOARD["low"] + 0.36, turn), k.at(0, -0.032, 0, 0, 90), k.use("words"), k.nocollide():
                for q in shapely.get_parts(shapely.affinity.translate(shape, -wide / 2, 0)):
                    k.flat(q, 0)


def edges_of(name):
    """What one can slide along."""
    if name in PONTOONS:
        L, B, door, (y0, y1) = PONTOONS[name]
        x, T = B / 2, FREEBOARD
        return [[[x, 0, T], [x, L, T], "ledge"], [[-x + 0.08, 0.1, T + 1.05], [-x + 0.08, door[0], T + 1.05], "rail"], [[-x + 0.08, door[1], T + 1.05], [-x + 0.08, L - 0.1, T + 1.05], "rail"],
                [[-x + 0.08, L - 0.1, T + 1.05], [x - 0.1, L - 0.1, T + 1.05], "rail"], [[-x + 0.08, 0.1, T + 1.05], [x - 0.1, 0.1, T + 1.05], "rail"], [[-x + 0.925, y0 + 0.9, T + 0.5], [-x + 0.925, y1 - 0.8, T + 0.5], "bench"]]
    if name.startswith("boat_gangway"):
        L = float(name.split("_")[-1])
        return [[[s * 0.95, 0, RAILING], [s * 0.95, L, RAILING], "rail"] for s in (-1, 1)]
    if name == "boat_restaurant":
        return [[[s * 4.0, 10.2, 4.9 + 0.03], [s * 4.0, 48.4, 4.93], "rail"] for s in (-1, 1)]
    if name == "boat_hotel":
        return [[[s * 5.3, 13.4, 8.425], [s * 5.3, 103.6, 8.425], "rail"] for s in (-1, 1)]
    if name == "boat_barge":
        return [[[s * 4.46, 6.0, 2.3], [s * 4.46, 70.5, 2.3], "ledge"] for s in (-1, 1)] + [[[s * 5.5, 0.0, 1.35], [s * 5.5, 76.5, 1.35], "ledge"] for s in (-1, 1)]
    if name == "boat_bkk":
        return [[[s * 2.25, 7.4, 4.17], [s * 2.25, 23.4, 4.17], "rail"] for s in (-1, 1)]
    return []


# name -> builder, length, width, draught as it lies, lights that the engine may let shine on the water: [x, y, z, colour, strength in lux at 1 m]
WARM, COLD = [1.0, 0.74, 0.44], [0.9, 0.95, 1.0]
BOATS = {
    "boat_tour": (tour, 36.0, 6.4, [[s * 2.9, y, 2.2, WARM, 60] for s in (-1, 1) for y in (12, 20, 27)]),
    "boat_bkk": (bkk, 27.0, 5.6, [[s * 2.6, y, 2.0, COLD, 50] for s in (-1, 1) for y in (10, 19)]),
    "boat_hotel": (hotel, 110.0, 11.4, [[s * 5.9, y, 3.6, WARM, 90] for s in (-1, 1) for y in (18, 40, 62, 84)]),
    "boat_restaurant": (restaurant, 58.0, 8.6, [[s * 4.5, y, 3.2, WARM, 90] for s in (-1, 1) for y in (15, 29, 43)]),
    "boat_barge": (barge, 76.5, 11.0, []),
    "boat_pusher": (pusher, 24.0, 9.6, [[0, 4.0, 4.0, COLD, 40]]),
    "boat_police": (police, 11.5, 3.6, [[0, 4.0, 2.6, [0.25, 0.45, 1.0], 25]]),
    "boat_motor": (motor, 6.4, 2.3, []),
    "boat_pontoon": (pontoon, *PONTOONS["boat_pontoon"][:2], [[-2.6, 6, 4.4, WARM, 60], [-2.6, 25, 4.4, WARM, 60]]),
    "boat_pontoon_short": (functools.partial(pontoon, name="boat_pontoon_short"), *PONTOONS["boat_pontoon_short"][:2], [[-2.1, 2.8, 4.4, WARM, 60], [-2.1, 15.4, 4.4, WARM, 60]]),
    **{f"boat_gangway_{n}": (functools.partial(gangway, L=n), float(n), 2.0, []) for n in GANGWAYS},
    "boat_board": (board, 0.2, 4.2, []),
}
TYPES = {"boat_barge": ["boat_barge_a", "boat_barge_b"]}                # the barge comes with its pusher behind it


def main(argv):
    out = argv[argv.index("preview") + 1] if "preview" in argv else None
    want = [a for a in argv if a not in ("preview", out)]
    for name, (build, L, B, lights) in BOATS.items():
        if want and name not in want:
            continue
        if out:
            r = max(L, 8)
            preview(build, f"{out}/{name}.png", [((-r * 0.55, -r * 0.35, r * 0.13 + 1), (0, L * 0.42, 1.5), 50), ((r * 0.5, L + r * 0.3, r * 0.22 + 1), (0, L * 0.6, 1.5), 50), ((-r * 0.75, L / 2, 2.5), (0, L / 2, 2), 62)], size=(640, 330))
            continue
        if name == "boat_pusher":                                    # the second body of the barge
            model = "boat_barge_b"
        else:
            model = name + "_a"
        export(model, build, group="vehicles", rays=(48, 24, 16), solid_level=1, info=dict(length=L, width=B, water_lights=lights, edges=edges_of(name)))
        print(f"    {squeeze(model) / 1024:.0f} KB")
        if name not in ("boat_pusher",):
            (common.DATA / "vehicles" / f"{name}.json").write_text(json.dumps({"bodies": [{"model": m, "turned": False} for m in TYPES.get(name, [model])]}, separators=(",", ":")))


if __name__ == "__main__":
    main(sys.argv[1:])
