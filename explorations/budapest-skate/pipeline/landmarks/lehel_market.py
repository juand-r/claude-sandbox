"""Lehel Csarnok, the market hall at Lehel ter (Laszlo Rajk, 2002).

Origin: middle of the building's box; -y looks to Vaci ut, +x to Lehel ter; z = 0 is the terrain at the origin.
Dimensions
  outline    OpenStreetMap w130102072, 208.9 x 80.8 m
  heights    satellite laser: parking deck 12.8 m, towers 19.8 m, highest point 31.6 m (not found in the photographs: masts here to 21 m, tower to 26 m)
             storeys from photograph 02 with the people beside the columns: underside of the balconies 4.6 and 9.8 m
  places     of the glazed stairs, balcony groups and of the car ramp along Vaci ut: read from photograph 11 by their perspective, a few metres uncertain
Guessed: the north end, the middle of the park side, the roof (no picture from above).

    python landmarks/lehel_market.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shapely.geometry import LineString, Polygon

from kit import rect, segmental
from kit.kit import preview
from landmarks import shared_group8 as s8

E, N, FRONT = 1602.65, 2278.62, 286.4
RING = [(104.5, -40.4), (104.4, -12.5), (100.4, -8.6), (96.1, -5.6), (78.4, 1.1), (61.2, 4.9), (20.3, 16.5), (19.5, 20.7), (5.9, 22.8), (-6.9, 28.0), (-28.7, 32.6), (-46.5, 40.4),
        (-72.2, 28.5), (-74.6, 24.8), (-71.4, 23.3), (-74.4, 16.4), (-80.4, 19.1), (-104.5, -40.4)]
RAMP = (20.5, -56.0)                       # ends of the car ramp along the street
WALL = [(100, -35.9), (100, -10.6), (95.2, -7.5), (77.7, -0.9), (60.7, 2.9), (18.5, 14.9), (17.8, 18.9), (5.3, 20.8), (-7.4, 26.0), (-29.2, 30.6), (-46.5, 38.2), (-71.4, 26.6),
        (-71.4, 23.3), (-74.4, 16.4), (-80.4, 19.1), (-102.6, -35.9), (RAMP[1], -35.9), (RAMP[1], -34.2), (RAMP[0], -34.2), (RAMP[0], -35.9)]
ROOF = [(102.3, -38.3), (102.2, -11.9), *WALL[2:15], (-101.9, -38.3), (RAMP[1], -38.3), (RAMP[1], -34.4), (RAMP[0], -34.4), (RAMP[0], -38.3)]
F1, F2, DECK, PAR = 4.7, 9.9, 12.8, 13.9   # undersides of the two slabs, parking deck, parapet


def materials(k):
    k.material("yellow", "#c9a75e", vary=0.09)
    k.material("rosette", "#b38f48", vary=0.05)
    k.material("white", "#d9d6cc", vary=0.09)
    k.material("red", "#8f2a2e", rough=0.65, vary=0.08)
    k.material("redrail", "#9a2f33", rough=0.6, pattern="lattice", size=(0.78, 0.78), line=0.07)
    k.material("brick", "#93463a", pattern="brick", size=(0.25, 0.075), color2="#6b3a31", vary=0.09, line=0.01)
    k.material("beige", "#b89a7f", rough=0.95, vary=0.1)
    k.material("stone", "#a3967f", pattern="ashlar", size=(0.55, 0.32), color2="#6f6553", vary=0.16, line=0.02)
    k.material("rubble", "#a79a80", pattern="ashlar", size=(0.46, 0.3), color2="#756953", vary=0.24, line=0.035)
    k.material("stripes", "#97503f", pattern="bands", size=(0.7, 0.7), color2="#c6a385", vary=0.08)
    k.material("metal", "#98a0a3", rough=0.5, metal=0.4, pattern="seams", size=(0.6, 3.0), vary=0.06, line=0.03)
    k.material("blue", "#3b687c", rough=0.55, vary=0.06)
    k.material("tube", "#c4ab46", rough=0.6, pattern="lattice", size=(1.05, 1.05), line=0.075)
    k.material("blocks", "#9fb0ae", rough=0.2, kind="glass")
    k.material("glass", "#262d31", rough=0.1, kind="window", pattern="panes", size=(0.97, 1.15), color2="#d0aa3c", line=0.09, lit=0.55)
    k.material("shop", "#2b2f31", rough=0.1, kind="window", pattern="panes", size=(1.45, 1.2), color2="#2f6f9c", line=0.08, lit=0.9)
    k.material("deck", "#6c6b69", rough=0.95, vary=0.12)
    k.material("line", "#d8d6cd", vary=0.08)
    k.material("slab", "#8f8b83", rough=0.95, vary=0.08)
    k.material("green", "#5a6632", rough=1.0, vary=0.25)
    k.material("sign", "#214f9e", rough=0.5, vary=0.03)
    k.material("letter", "#f2f1ea", kind="light", lit=0.35)
    k.material("lamp", "#fff0d2", kind="light", lit=1.0)


def cross(k, pts, turn=math.sqrt(0.5)):
    """Sheet of bars that run diagonally; pts: two lower corners, two upper corners, seen from the front; both sides."""
    p = np.asarray(pts, float)
    along = p[1] - p[0]
    s = np.array([0, np.linalg.norm(along), np.linalg.norm(along), 0])
    z = np.array([0, 0, np.linalg.norm(p[2] - p[1]), np.linalg.norm(p[3] - p[0])])
    uv = np.column_stack([(s + z) * turn, (s - z) * turn])
    n = np.cross(along, p[3] - p[0])
    k.face(p, uv=uv)
    k.face((p - n / np.linalg.norm(n) * 0.012)[::-1], uv=uv[::-1])


def ribbon(k, pts, w, t, top, under):
    """Path with a surface: pts are points on its middle line. -> left edge, right edge"""
    p = np.asarray(pts, float)
    d = np.gradient(p[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.column_stack([-d[:, 1], d[:, 0], np.zeros(len(p))]) * w / 2
    a, b, dn = p + side, p - side, np.array([0, 0, -t])
    for i in range(len(p) - 1):
        j = i + 1
        with k.use(top):
            k.face([b[i], b[j], a[j], a[i]])
        with k.use(under):
            k.face([a[i] + dn, a[j] + dn, b[j] + dn, b[i] + dn])
            k.face([b[i] + dn, b[j] + dn, b[j], b[i]])
            k.face([a[j] + dn, a[i] + dn, a[i], a[j]])
    with k.use(under):
        k.face([a[0] + dn, b[0] + dn, b[0], a[0]])
        k.face([b[-1] + dn, a[-1] + dn, a[-1], b[-1]])
    return a, b


def rail(k, line, h=1.1, back=False):
    """Red railing with crossed bars along a line in space."""
    q = np.asarray(line, float)
    q = q[::-1] if back else q
    up = np.array([0, 0, h])
    with k.use("redrail"):
        for a, b in zip(q[:-1], q[1:]):
            cross(k, [a, b, b + up, a + up])
    if k.lod < 2:
        with k.use("red"):
            for a, b in zip(q[:-1], q[1:]):
                k.beam(a + up, b + up, 0.08, 0.08, caps=False)


def tub(k, x0, x1, y0, y1, z, h=2.75, rosettes=False, plants=True):
    """Yellow balcony: a trough that widens upwards in steps. y0 front, y1 wall."""
    rings = [(0.62, 0), (0.62, 0.55), (0.46, 0.62), (0.46, 0.95), (0.32, 1.08), (0.32, 1.42), (0.16, 1.58), (0.16, 2.0), (0.0, 2.16), (0.0, h)] if k.lod == 0 else [(0.62, 0), (0.62, 0.55), (0, 2.16), (0, h)]
    if k.lod == 2:
        rings = [(0.4, 0), (0, h)]
    at = lambda e, u: ([x0 + e, y1, z + u], [x0 + e, y0 + e, z + u], [x1 - e, y0 + e, z + u], [x1 - e, y1, z + u])
    with k.use("yellow"):
        for (e, u), (f, v) in zip(rings[:-1], rings[1:]):
            p, q = at(e, u), at(f, v)
            for i in range(3):
                k.face([p[i], p[i + 1], q[i + 1], q[i]])
        p = at(rings[0][0], 0)
        k.face([p[0], p[3], p[2], p[1]])
    with k.use("green"):
        k.face([at(0, h - 0.12)[i] for i in (1, 2, 3, 0)])
        if plants and k.lod < 2:
            with k.nocollide():
                n = 3 if k.lod == 0 else 1
                for i in range(n):
                    r = (0.55, 0.8, 0.62)[(i + int(abs(x0))) % 3]
                    k.sphere(r if k.lod == 0 else 0.9, x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2 - 0.2, z + h + 0.15, 6, 0.8)
    if rosettes and k.lod == 0:
        n = int((x1 - x0 - 1.3) / 0.52)
        with k.use("rosette"):
            for i in range(n):
                c = (x0 + x1) / 2 + (i - (n - 1) / 2) * 0.52
                s8.relief(k, [(c + 0.17 * math.cos(a), z + 0.29 + 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]], 0.07, y0 + 0.62)


def tubs(k, p0, p1, spans, z, rosettes=False, deep=2.6):
    """Row of balconies inside the outline, deep and shallow ones in turn. spans: (from, to, number of troughs)."""
    with k.along(p0, p1):
        for a, b, n in spans:
            w = (b - a) / n
            for i in range(n):
                d = 0.0 if i % 2 == 0 else 0.75
                tub(k, a + w * i - (0.25 if i % 2 == 0 else 0), a + w * (i + 1) + (0.25 if i % 2 == 0 else 0), d, deep, z, rosettes=rosettes)


PARK = range(1, 14)                         # numbers of the walls towards the park
SLATS, SLAT = 5, 0.25                       # falling band of white slats


def park_wall(k, p, q):
    """One straight piece of the side towards the park (photographs 07, 08, 09): wavy glazing with red and blue bars, brick up to a falling band of white slats, rubble stone with
    yellow windows above. The heights and the course of the waves are read from photograph 09 and repeated on every piece."""
    with k.along(p, q) as L:
        zb = lambda x: 5.35 - 1.25 * x / L                                                      # underside of the band
        wave = lambda x: min(3.35 + 0.55 * math.sin(x * 0.42 + 0.6), zb(x) - 0.35)
        n = max(1, round(L / 15))
        st, gate = L / n, L > 20
        low, tops = [], []
        for j in range(n):
            a, b = st * j + (1.8 if gate else 0.9), st * (j + 1) - (1.8 if gate else 0.9)
            xs = np.linspace(a, b, k.seg(12, 4) + 1)
            low.append((Polygon([(a, 0.15), (b, 0.15), *((x, wave(x)) for x in xs[::-1])]), "window"))
            tops.append(xs)
        doors = [rect(st * j, 0.1, 2.2, 2.6, "door") for j in range(1, n)] if gate else []
        m = max(1, round(L / 7.7))
        up = [rect(L * (j + 0.5) / m, 7.0, L / m - 2.2, 1.75) for j in range(m)]
        with k.use("brick"):
            k.wall(L, 0, low + doors, 0.3, outline=[(0, -1.5), (L, -1.5), (L, zb(L)), (0, zb(0))], glass="shop", door="shop")
        with k.use("rubble"):
            k.wall(L, 0, up, 0.25, outline=[(0, zb(0)), (L, zb(L)), (L, F2), (0, F2)])
        if k.lod == 2:
            return
        band = SLATS * SLAT
        with k.use("white"):
            for i in range(SLATS if k.lod == 0 else 1):
                h = SLAT - 0.05 if k.lod == 0 else band
                s8.relief(k, [(0, zb(0) + SLAT * i), (L, zb(L) + SLAT * i), (L, zb(L) + SLAT * i + h), (0, zb(0) + SLAT * i + h)], 0.12)
        for mat, a, b in (("beige", 0.30, 0.44), ("brick", 0.62, 0.80)):                         # patches of smooth plaster and brick between the rubble
            with k.use(mat):
                s8.relief(k, [(L * a, zb(L * a) + band + 0.05), (L * b, zb(L * b) + band + 0.05), (L * b - 0.8, 6.95), (L * a + 1.1, 6.95)], 0.05)
        if k.lod == 0:
            for xs in tops:
                with k.use("red"):
                    for share in (0.42, 0.74):
                        k.tube([(x, 0.22, 0.15 + (wave(x) - 0.15) * share + 0.18 * math.sin(x * 0.9)) for x in xs[::2]], 0.045, 4, caps=False)
                with k.use("beige"):                                                            # course of bricks along the wave
                    s8.relief(k, [(x, wave(x)) for x in xs] + [(x, wave(x) + 0.26) for x in xs[::-1]], 0.06)
        for j in range(1, n if gate else 1):
            with k.use("sign"):
                k.box(2.9, 0.22, 0.7, st * j, -0.1, 2.75, bottom=True)
            if k.lod == 0:
                with k.use("letter"), k.at(st * j, -0.22, 2.93), k.nocollide():
                    for g in s8.letters("BEJÁRAT", 0.36):
                        s8.relief(k, g, 0.02)
            k.lamp(st * j, -1.5, 2.9, 10)


def walls(k):
    for i, (p, q) in enumerate(zip(WALL, WALL[1:] + WALL[:1])):
        if i in PARK and math.dist(p, q) > 6:
            park_wall(k, p, q)
            continue
        front = i in (0, 15, 19)
        ramp = i in (16, 17, 18)
        with k.along(p, q) as L:
            n = max(1, round(L / 7.7)) if L > 4 and not ramp else 0
            st = L / n if n else L
            w = st - 1.9
            low = [segmental(st * (j + 0.5), 0.2, w, 3.8, 0.5, n=5) if not front else rect(st * (j + 0.5), 0.1, w, 3.7) for j in range(n)]
            top = [rect(st * (j + 0.5), 6.5, w, 2.3) for j in range(n)]
            with k.use("white" if front else "beige" if ramp else "stone"):
                k.wall(L, F1 + 1.5, low, 0.3, 0, -1.5, glass="shop")
            with k.use("brick"):
                k.wall(L, F2 - F1, top, 0.25, 0, F1)
            if n and not front and k.lod < 2:
                with k.use("white"):                                                          # broad white bands run down along the park side
                    k.box(L, 0.16, 0.5, L / 2, -0.06, F1 - 0.1)
    with k.use("slab"):
        slab = Polygon(ROOF).difference(LineString(WALL[2:15]).buffer(0.4))                       # behind the wall towards the park
        k.prism(max(getattr(slab, "geoms", [slab]), key=lambda g: g.area), F1, F1 + 0.7, bottom=True)
        k.prism(ROOF, F2, F2 + 0.05, bottom=True, top=False)
    with k.use("white"):
        k.sweep([(0, 0), (0, PAR - F2), (-0.35, PAR - F2), (-0.35, DECK - F2)], ROOF, closed=True, z=F2)
    with k.use("deck"):
        k.flat(ROOF, DECK)
    # red railing on the parapet, open where the ramp arrives
    m = len(ROOF)
    for i in range(m):
        if i != m - 4:
            a, b = ROOF[i], ROOF[(i + 1) % m]
            rail(k, [(*a, PAR), (*b, PAR)], 1.15)
    # columns
    with k.use("white"):
        for y in (-38.6, -33.2, -27.8, -22.4, -17.0):
            k.cylinder(0.55, F2 + 1.05, 102.6, y, -1, 12, top=False)
        for x in [*np.arange(95.0, 21, -7.7), *np.arange(-60.0, -103, -7.7)]:
            k.cylinder(0.5, F2 + 1.05, x, -38.6, -1, 10)
        for i in (3, 4, 5, 9, 10):
            with k.along(RING[i], RING[i + 1]) as L:
                n = max(1, round(L / 7.7))
                for j in range(n):
                    k.cylinder(0.5, F2 + 1, L * (j + 0.5) / n, 0.9, -1, 10, top=False)


def balconies(k):
    tubs(k, RING[0], RING[1], [(0.4, 27.4, 6)], F1 - 0.1, True); tubs(k, RING[0], RING[1], [(4.6, 27.4, 5)], F2 - 0.1, True)
    front = lambda *x: [(a + 104.5, b + 104.5, n) for a, b, n in x]
    tubs(k, (-104.5, -40.4), (104.5, -40.4), front((85, 104.3, 4)), F1 - 0.1, True)
    tubs(k, (-104.5, -40.4), (104.5, -40.4), front((82, 96, 3), (52.5, 65, 3), (38, 49, 3), (22.5, 32, 2), (-72, -59, 3), (-101, -86, 3)), F2 - 0.1)
    for i, spans in ((3, [(3, 15.5, 3)]), (4, [(2, 15, 3)]), (5, [(5, 18, 3), (25, 38, 3)]), (9, [(4, 18, 3)]), (10, [(3, 16, 3)]), (11, [(4, 23, 4)]), (16, [(6, 24, 4), (36, 58, 5)])):
        tubs(k, RING[i], RING[i + 1], spans, F2 - 0.1)
    with k.along(RING[16], RING[17]) as L:                                                    # yellow block with French windows towards Bulcsu utca
        with k.at(L * 0.47, 1.6, 0):
            with k.use("yellow"):
                k.wall(13.0, F2 - F1 + 0.2, [rect(1.35 + 2.06 * i, F1 + 0.9, 1.25, 2.9) for i in range(6)], 0.2, 0, F1 - 0.1)
                for s in (0, 13.0):
                    k.box(0.05, 2.4, F2 - F1 + 0.2, s, 1.2, F1 - 0.1)


def glazed_stairs(k):
    """Stairs in glazed frames that swing down to the street, with hoods of sheet metal."""
    y = -41.75
    for pts in ([(101.5, 12.9), (97.5, 12.9), (90, 6.6), (85, 5.6), (80.5, 3.0), (77, 4.5), (73, 8.2), (69.5, 11.4), (66, 12.9)], [(57, 5.6), (53, 4.6), (50, 3.0), (46, 4.8), (41, 8.8), (36.5, 11.8), (32, 12.9), (28, 12.9)]):
        p = [(x, y, z) for x, z in pts]
        a, b = ribbon(k, p, 2.6, 0.4, "slab", "red")
        up = np.array([0, 0, 2.9])
        hood = [i for i, (x, z) in enumerate(pts) if x <= pts[[q[1] for q in pts].index(min(q[1] for q in pts))][0]]
        with k.use("tube"):
            for i in range(len(p) - 1):
                cross(k, [a[i], a[i + 1], a[i + 1] + up, a[i] + up]) if a[i][0] < a[i + 1][0] else cross(k, [a[i + 1], a[i], a[i] + up, a[i + 1] + up])
                cross(k, [b[i + 1], b[i], b[i] + up, b[i + 1] + up])
        q = np.asarray(p) + up
        for i in hood:
            q[i, 2] += 0.9 * math.sin(math.pi * (i - hood[0]) / (len(hood) - 1))
        ribbon(k, q, 3.0, 0.14, "metal", "blue")
        if k.lod < 2:
            with k.use("blue"):
                for i in range(len(p)):
                    for e in (a, b):
                        k.beam(e[i], [*e[i][:2], q[i][2]], 0.13, 0.13, up=(1, 0, 0), caps=False)


def ramp(k):
    x0, x1 = RAMP
    p = [(x0 + 1.5, -37.4, 0.05), (x0 - 6, -37.4, 0.75), (x1 + 8, -37.4, DECK - 0.7), (x1 - 0.5, -37.4, DECK)]
    a, b = ribbon(k, p, 5.6, 0.45, "deck", "slab")
    with k.use("white"):
        for y, turn in ((-40.35, False), (-34.75, True)):                                      # low walls beside the way, and the wall down to the pavement
            low = [(x0 + 1.5, -1), (x0 + 1.5, 0.75), (x0 - 6, 1.45), (x1 + 8, DECK), (x1 - 0.5, DECK + 0.7), (x1 - 0.5, DECK - 0.8), (x1 + 8, DECK - 1.6), (x0 - 6, -0.3), (x0 - 6, -1)]
            k.plate(low[::-1], 0.3, y=y)
    with k.use("stone"):
        k.plate([(x1 + 0.2, -1), (x0 - 6, -1), (x0 - 6, -0.3), (x1 + 8, DECK - 1.6), (x1 + 0.2, DECK - 0.8)][::1], 0.25, y=-40.2)
    line = [(x0 + 1.5, 0.75), (x0 - 6, 1.45), (x1 + 8, DECK), (x1 - 0.5, DECK + 0.7)]
    for y, back in ((-40.2, True), (-34.6, False)):
        rail(k, [(x, y, z) for x, z in line], 1.0, back)
    with k.use("red"):                                                                         # portal: two leaning lattice pylons and a beam
        for y in (-41.2, -33.9):
            s = -1 if y < -37 else 1
            for dx in (-0.45, 0.45):
                k.beam((x0 + 1 + dx, y, -0.5), (x0 + 1 + dx * 0.3, y + s * 1.3, 11.5), 0.16, 0.16)
            for i in range(8):
                z0, z1 = 0.4 + 1.35 * i, 1.75 + 1.35 * i
                f = lambda z: (0.45 * (1 - 0.7 * z / 11.5), y + s * 1.3 * (z + 0.5) / 12)
                (d0, y0), (d1, y1) = f(z0), f(z1)
                k.beam((x0 + 1 - d0, y0, z0), (x0 + 1 + d1, y1, z1), 0.07, 0.07, caps=False) if k.lod == 0 else None
        k.beam((x0 + 1, -41.8, 6.6), (x0 + 1, -33.3, 6.6), 0.35, 0.35)
        k.beam((x0 + 1, -41.8, 7.9), (x0 + 1, -33.3, 7.9), 0.2, 0.2)
    with k.use("sign"):
        k.box(0.12, 3.6, 1.0, x0 + 1.25, -37.5, 6.8, bottom=True)


def corner(k):
    """Red gangway from the parking deck round the corner, with its mast."""
    p = [(97.6, -43.9, 9.0), (102.5, -44.0, 12.0), (105.6, -43.6, 14.1), (106.9, -40.5, 13.9), (106.9, -35.0, 15.0), (106.6, -29.4, 13.2), (103.6, -27.6, 13.2)]
    a, b = ribbon(k, p, 2.2, 0.35, "slab", "red")
    rail(k, a, 1.15, True); rail(k, b, 1.15)
    with k.use("red"):
        k.tube([(105.4, -41.6, -0.5), (105.4, -41.6, 13.0), (105.7, -41.8, 21.4)], 0.26, 8)
        k.beam((103.9, -41.8, 20.7), (107.5, -41.8, 20.7), 0.2, 0.2)
        for q in ((102.5, -43.4, 11.6), (106.6, -36.0, 14.2), (97.8, -43.0, 8.7), (106.4, -30.5, 12.9)):
            k.beam((105.4, -41.6, 6.5), q, 0.22, 0.26)
        k.beam((103.6, -41.6, 9.0), (107.4, -41.6, 9.0), 0.16, 0.2)
    with k.use("yellow"):
        k.beam((105.6, -41.8, 17.6), (102.6, -41.9, 16.2), 0.09, 0.09); k.beam((102.6, -41.9, 16.2), (105.5, -41.7, 16.0), 0.09, 0.09)


def roof(k):
    # stair tower of glass blocks and the red lattice tower
    x, y = 82.0, -31.0
    with k.use("blocks"):
        k.cylinder(2.5, 5.4, x, y, DECK, 20, top=False)
    with k.use("blue"):
        for z in (DECK, DECK + 2.6, DECK + 5.2):
            k.lathe([(2.5, z), (2.62, z), (2.62, z + 0.32), (0 if z > 17 else 2.5, z + 0.32)], 20, x, y)
        for a in k.ring(10, 2.52):
            pass
    if k.lod < 2:
        with k.use("line"):
            for i in range(20):
                a = 2 * math.pi * i / 20
                k.beam((x + 2.53 * math.cos(a), y + 2.53 * math.sin(a), DECK), (x + 2.53 * math.cos(a), y + 2.53 * math.sin(a), DECK + 5.2), 0.05, 0.05, up=(1, 0, 0), caps=False)
    x = 75.5
    foot, head = 1.0, 2.1
    with k.use("red"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.beam((x + sx * foot, y + sy * foot, DECK), (x + sx * head, y + sy * head, 23.2), 0.2, 0.2)
        if k.lod < 2:
            for j in range(5):
                z0, z1 = DECK + 2.08 * j, DECK + 2.08 * (j + 1)
                r = lambda z: foot + (head - foot) * (z - DECK) / (23.2 - DECK)
                for sx, sy, tx, ty in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
                    k.beam((x + sx * r(z0), y + sy * r(z0), z0), (x + tx * r(z1), y + ty * r(z1), z1), 0.09, 0.09, caps=False)
                    k.beam((x + sx * r(z1), y + sy * r(z1), z1), (x + tx * r(z1), y + ty * r(z1), z1), 0.12, 0.12, caps=False)
        k.beam((x - 2.6, y - 2.6, 23.2), (x + 2.6, y - 2.6, 23.2), 0.25, 0.3); k.beam((x + 2.6, y + 2.6, 23.2), (x - 2.6, y + 2.6, 23.2), 0.25, 0.3)
        k.tube([(x + 2.2, y - 2.2, DECK), (x + 2.2, y - 2.2, 26.2)], 0.09, 6)
    with k.at(x - 0.6, y, 16.8, roll=7):
        with k.use("yellow"):
            k.box(4.2, 3.0, 2.2, 0, 0, 2.4)
        with k.use("line"):
            k.box(4.1, 2.9, 1.5, 0, 0, 0.9)
        with k.use("sign"):
            k.box(4.2, 3.0, 0.9, 0, 0, 0, bottom=True)
        with k.use("red"):
            k.box(4.9, 3.6, 0.2, 0, 0, 4.6, bottom=True)
    for (px, py, pz), c in (((x + 2.25, y - 2.2, 25.2), "red"), ((105.8, -41.8, 20.9), "red")):  # flags: red, white, green
        for i, mat in enumerate(("red", "line", "green")):
            with k.use(mat), k.nocollide():
                s8.sheet(k, [(px, py, pz + 0.3 * (2 - i)), (px + 1.6, py - 0.2, pz + 0.3 * (2 - i) - 0.1), (px + 1.6, py - 0.2, pz + 0.3 * (3 - i) - 0.1), (px, py, pz + 0.3 * (3 - i))]) if k.lod < 2 else None
    # glass pyramid towards the park
    with k.at(-61, 17, DECK):
        with k.use("brick"):
            k.box(9.0, 9.0, 2.6, top=False)
        with k.use("red"):
            k.box(11.0, 11.0, 0.25, z=2.6, bottom=True)
        with k.use("metal"):
            k.pyramid(s8._rect((-4.4, -4.4, 4.4, 4.4)), 6.4, 2.85)
        with k.use("blue"):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.beam((sx * 5.1, sy * 5.1, 0), (sx * 5.1, sy * 5.1, 2.6), 0.16, 0.16, up=(1, 0, 0), caps=False)
    # masts along the street with spreaders and cables
    tips = []
    for x in np.arange(95.0, -101, -14.0):
        ry = -38.1 if x > RAMP[0] or x < RAMP[1] else -34.1
        tip = (float(x) + 0.5, ry - 0.5, 20.6)
        tips.append(tip)
        if k.lod < 2:
            with k.use("blue"):
                k.tube([(float(x), ry, DECK), tip], 0.085, 5)
                k.beam((tip[0] - 1.6, tip[1], 20.1), (tip[0] + 1.6, tip[1], 20.3), 0.07, 0.07)
            with k.use("yellow"):
                k.beam((x + 0.2, ry - 0.2, 17.4), (x - 2.4, ry - 0.3, 16.3), 0.07, 0.07); k.beam((x - 2.4, ry - 0.3, 16.3), (x + 0.1, ry - 0.1, 15.9), 0.07, 0.07)
            with k.use("lamp"):
                for s in (-1.6, 1.6):
                    k.box(0.5, 0.2, 0.1, tip[0] + s, tip[1], 20.05, bottom=True)
        k.lamp(tip[0], tip[1] + 1.5, 19.8, 14)
    if k.lod == 0:
        with k.use("blue"), k.nocollide():
            for a, b in zip([(105.7, -41.8, 21.2), *tips[:-1]], tips):
                k.cable(a, b, 0.9, 0.018, 5, 3)
    if k.lod < 2:
        with k.use("line"):                                                                    # bays of the car park
            for y0, x0, x1 in ((-31.5, -48, 70), (-15.5, -88, 94), (-10.2, -88, 88), (6.0, -76, 46)):
                for x in np.arange(x0, x1, 2.5 if k.lod == 0 else 5.0):
                    k.face([[x, y0, DECK + 0.015], [x + 0.12, y0, DECK + 0.015], [x + 0.12, y0 + 5.0, DECK + 0.015], [x, y0 + 5.0, DECK + 0.015]])


def street(k):
    """Sign on the parapet, slanted striped walls over the shops, white wall along the pavement."""
    with k.along(ROOF[0], ROOF[1]) as L:
        with k.use("sign"):
            k.box(9.0, 0.14, 1.5, L * 0.52, -0.1, PAR - 1.5, bottom=True)
        if k.lod == 0:
            with k.use("letter"), k.at(L * 0.52 + 0.5, -0.17, PAR - 1.1), k.nocollide():
                for g in s8.letters("LEHEL CSARNOK", 0.72):
                    s8.relief(k, g, 0.03)
    with k.use("stripes"):
        for x in (24.5, 31.5, 38.5, 60.0, 67.0, 74.0, -61, -68, -75, -82, -89):
            for a, b, y0 in ((0, 5.6, -40.2),):
                q = [[x + a, y0, 4.2], [x + b, y0 + 1.1, 4.2], [x + b, -39.3, 8.6], [x + a, -39.3, 8.6]]
                k.face(q)
                k.face([[x + a, -39.3, 4.2], [x + a, y0, 4.2], [x + a, -39.3, 8.6]])
                k.face([[x + b, -39.3, 4.2], [x + a, -39.3, 4.2], [x + a, y0, 4.2], [x + b, y0 + 1.1, 4.2]][::-1])
    path = [(60, -46.6), (84, -46.9), (100, -46.9), (105.6, -46.0), (109.2, -43.2), (110.8, -38.5), (110.9, -32.0), (110.2, -27.5)]
    with k.use("white"):
        k.sweep([(0, -1), (0, 0.86), (0.05, 0.86), (0.05, 1.02), (-0.5, 1.02), (-0.5, 0.86), (-0.45, 0.86), (-0.45, -1)], path)
    if k.lod < 2:                                                                              # umbrellas and lamps under the balcony
        for x, y in ((108.4, -35.5), (108.6, -31.0)):
            with k.use("line"):
                k.pyramid([(x + 1.5 * math.cos(a), y + 1.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.6, 2.3)
                k.flat([(x + 1.5 * math.cos(a), y + 1.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 2.3, up=False)
                k.tube([(x, y, 0), (x, y, 2.5)], 0.03, 5)
        with k.use("lamp"):
            for y in (-37.2, -31.8, -26.4, -21.0, -15.6):
                k.box(1.2, 0.2, 0.06, 101.2, y, F1 - 0.07, bottom=True)
            for x in np.arange(92, 24, -7.7):
                k.box(1.2, 0.2, 0.06, float(x), -37.4, F1 - 0.07, bottom=True)
    for y in (-37, -27, -17):
        k.lamp(101.5, y, 4.3, 26)
    for x in (92, 77, 61, 46, 31, -64, -80, -95):
        k.lamp(x, -37.6, 4.3, 26)


def build(k):
    materials(k)
    walls(k)
    balconies(k)
    glazed_stairs(k)
    ramp(k)
    corner(k)
    roof(k)
    street(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("lehel_market", build, e=E, n=N, front=FRONT, replaces=["w130102072"], rays=(48, 28, 20),
                  info={"name": "Lehel Csarnok", "name_en": "Lehel Market Hall", "year": 2002, "architect": "Laszlo Rajk"})
