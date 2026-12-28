"""Synagogue in Rumbach Sebestyen utca, number 11-13 (Otto Wagner, 1872, opened again after the restoration in 2021).

Origin: middle axis of the front, in the hall; -y looks to the street (south-west); z = 0 is the terrain at the origin, the pavement lies at -0.14.
Front house of two storeys and a mezzanine with two slender towers; the hall behind it is an octagon with a raised middle and a square block for the ark.
Measured with three cameras fitted together (photographs of 2025): the rings of both towers, the arches and the hoods, errors 0 to 7 pixels of 960. Scale: the street is 14.5 m wide and the photographer
stands in it, eyes at 1.65 m; a man on the pavement; the roofs in the aerial photograph. Heights of the towers from three directions agree within 0.2 m. Everything was then made 5 % larger, because the man
came out as 1.63 m and the aerial photograph asks for it; so heights are good to about 4 %.
The map gives a front of 39.0 m, the photographs 36 m: the windows of the wings stand 0.24 m further apart here and the end piers are 0.7 m wider, so that no gap opens to the neighbours.
Guessed: the walls of the hall and of the courtyards; heights of the hall (outer walls 18.5 m, raised middle 25 m, top 28.5 m) from the lean of the roofs in the aerial photograph.

    python landmarks/rumbach_synagogue.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import LineString, Point, Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect, arched
from kit.kit import preview
import shared_g7 as g7
import shared_group8 as s8
import shared_known_quarter as q

E, N, FRONT = 1410.52, 0.41, 217.06
YW = -30.93                                    # face of the wings
YM, YS = YW - 0.24, YW - 0.23                  # face of the middle part, axes of the shafts
XT, XM = 6.63, 5.95                            # axes of the towers, end of the middle wall inside the shafts
XP, XE = 17.25, 19.5                           # end piers: inner edge, end of the front
WIN = (9.25, 12.55, 15.85)                     # axes of the windows of a wing
BAY, PORCH = 2.87, 2.84                        # distance of the three arches above and of the three arches of the porch
UPPER, LOWER = (8.358, 0.462, 0.194), (0.59, 0.505, 0.225)       # stripes: height where a light band begins, height of a light band, of a brick band
LEDGE, WING_TOP, TOP = 8.74, 19.3, 21.58       # upper edges of the three cornices
FLOOR = 0.86                                   # floor of the porch
F = 0.015                                      # clay fields stand this far before the stripes
BACK = -16.3                                   # back of the front house


def materials(k):
    k.material("upper", "#b9ad9b", pattern="bands", size=UPPER[1:], color2="#a67450", vary=0.08)
    k.material("lower", "#b1a595", pattern="bands", size=LOWER[1:], color2="#a37250", vary=0.09)
    k.material("terra", "#a06f4b", vary=0.09)
    k.material("arab", "#9d6b48", pattern="diamond", size=(0.2, 0.2), color2="#956442", color3="#7a4f34", vary=0.06)
    k.material("stars", "#a26f4b", pattern="diamond", size=(0.36, 0.3), color2="#9b6945", color3="#6c462e", vary=0.06)
    k.material("cream", "#bbb09c", vary=0.07)
    k.material("tablet", "#b0a689", vary=0.06)
    k.material("net", "#bdb3a2", pattern="diamond", size=(0.42, 0.42), color2="#b3a998", color3="#cfc7b8", vary=0.06)
    k.material("plinth", "#a1988c", pattern="ashlar", size=(1.2, 0.5), color2="#877d70", vary=0.09, line=0.008)
    k.material("mix", "#ae8f74", vary=0.09)
    k.material("blue", "#56627a", rough=0.4, vary=0.1)
    k.material("sheet", "#75695e", rough=0.6, vary=0.06)
    k.material("glass", "#2a333d", rough=0.1, kind="window", pattern="panes", size=(0.38, 0.72), color2="#aaa892", line=0.05, lit=0.4)
    k.material("fan", "#20262b", rough=0.15, kind="window", pattern="panes", size=(0.24, 0.24), color2="#3a3028", line=0.03, lit=0.7)
    k.material("door", "#4b352a", rough=0.6, pattern="ashlar", size=(0.62, 0.7), color2="#2f2018", vary=0.06, line=0.03)
    k.material("dark", "#1d1d1c", rough=0.9)
    k.material("inside", "#b3a894", vary=0.07)
    k.material("floor", "#8f867a", pattern="paving", size=(0.6, 0.6), color2="#70685e", vary=0.1, line=0.008)
    k.material("tiles", "#8a5341", pattern="tiles", size=(0.2, 0.33), vary=0.12)
    k.material("metal", "#8a9b94", rough=0.55, metal=0.2, pattern="seams", size=(0.6, 3.0), vary=0.05, line=0.02)
    k.material("plaster", "#b9ab93", vary=0.09)
    k.material("skylight", "#27333b", rough=0.1, kind="glass")
    k.material("iron", "#25282a", rough=0.5, metal=0.3)
    k.material("gate", "#1f2224", rough=0.5, metal=0.3, pattern="lattice", size=(0.22, 0.22), line=0.035)
    k.material("lantern", "#ffe4b4", kind="light", lit=0.8)


# ---- parts -------------------------------------------------------------------------------------------------------------------------------

def striped(k, which, outline, openings=(), depth=0.25, **how):
    """Wall with level stripes that begin at the same height on all faces. Wall frame, heights over the ground."""
    z0 = (UPPER if which == "upper" else LOWER)[0]
    move = lambda p: shapely.affinity.translate(p, 0, -z0)
    with k.at(0, 0, z0), k.use(which):
        k.wall(1, 1, [(move(p), f) for p, f in openings], depth, outline=move(outline), **how)


def corners(r, x, y):
    """Corners of an octagon with the inner radius r; side 1 (from corner 1 to 2) looks to the street."""
    return [(x + r / math.cos(math.pi / 8) * math.cos(a), y + r / math.cos(math.pi / 8) * math.sin(a)) for a in np.radians(np.arange(8) * 45 - 157.5)]


def eight(k, x, y, profile, sides=range(8)):
    """Octagonal body with flat sides. profile: [(inner radius, height), ...] from below."""
    for (r0, z0), (r1, z1) in zip(profile[:-1], profile[1:]):
        a, b = corners(r0, x, y), corners(r1, x, y)
        for i in sides:
            j = (i + 1) % 8
            if r0 < 1e-6 or r1 < 1e-6:
                k.face([(*a[i], z0), (*a[j], z0), (x, y, z1)] if r1 < 1e-6 else [(x, y, z0), (*b[j], z1), (*b[i], z1)])
            else:
                k.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)])


def crosses(k, xs, z0, z1, free=None, share=1.0):
    """Small blue pieces of glazed clay in the brick bands. free: shape on which there are none; share: of the whole width, for the halves at an edge."""
    if k.lod:
        return
    z, a, b = UPPER
    v, f = [], []
    for i in range(1, 25):
        c = z + (a + b) * i - b / 2
        if not z0 < c < z1:
            continue
        for x in xs:
            if free is not None and free.distance(Point(x, c)) < 0.12:
                continue
            for w, h in ((0.15 * share, 0.034), (0.075 * share, b / 2)):
                m = len(v)
                v += [(x - w, -0.012, c - h), (x + w, -0.012, c - h), (x + w, -0.012, c + h), (x - w, -0.012, c + h)]
                f += [(m, m + 1, m + 2), (m, m + 2, m + 3)]
    if f:
        with k.use("blue"), k.nocollide():
            k.mesh(v, f)


def corbels(k, p, r, z, h, d, pitch=0.36):
    """Row of pointed corbels under a cornice along the wall from p to r; their upper edge is z. Far away a slanting band."""
    with k.along(p, r) as L:
        if k.lod == 1:
            return k.face([(0, 0, z - h), (L, 0, z - h), (L, -d, z), (0, -d, z)])
        if k.lod == 2:
            return
        n = max(1, round(L / pitch))
        w, v, f = L / n / 2, [], []
        for i in range(n):
            x, m = (2 * i + 1) * w, len(v)
            v += [(x - w, 0, z), (x, -d, z), (x + w, 0, z), (x - w, 0, z - 0.45 * h), (x, -d, z - 0.45 * h), (x + w, 0, z - 0.45 * h), (x, -0.02, z - h)]
            f += [(m + a, m + b, m + c) for a, b, c in ((3, 4, 1), (3, 1, 0), (4, 5, 2), (4, 2, 1), (3, 6, 4), (4, 6, 5))]
        k.mesh(v, f)


def hood(k, x, r, spring, r_out, z_out, foot, n_ribs, cut=None, wide=0.14, scrolls=(1, 1), rope=True):
    """Striped arch round an opening: ring of brick clay, stones between the outer and the inner circle, rope and scrolls. The outer circle lies higher than the inner one."""
    n = 12 if k.lod == 0 else 7 if k.lod == 1 else 3
    outer, inner = Polygon(q.arch_line(x, foot, z_out, r_out, n)), Polygon(q.arch_line(x, foot - 1, spring, r, n))
    outer = outer.intersection(cut) if cut is not None else outer
    ring = outer.difference(inner)
    if k.lod == 2:
        with k.use("mix"):
            g7.plane(k, ring.simplify(0.02), -0.1)
        return
    if k.lod == 1:
        with k.use("mix"):
            s8.relief(k, ring, 0.06)
        return
    with k.use("terra"):
        s8.relief(k, ring, 0.03)
    low = math.degrees(math.asin(np.clip((foot - spring) / r_out, -1, 0)))
    with k.use("cream"):
        step = (180 - 2 * low) / n_ribs
        inside = outer.difference(Polygon(q.arch_line(x, foot - 1, spring, r + wide, n))).buffer(-0.02)
        for i in range(0, n_ribs, 2):
            m = low + step * (i + 0.5)
            p = Polygon([(x, spring), *q.arc(x, spring, r_out + 1, r_out + 1, m - step * 0.44, m + step * 0.44, 2)]).intersection(inside)
            if p.area > 0.02:
                s8.relief(k, p, 0.055)
    if rope:
        line = q.arch_line(x, foot, z_out, r_out, n)
        if cut is not None:
            line = list(LineString(line).intersection(cut).coords)
        with k.use("terra"):
            rope = [(-0.07, 0.03), (-0.05, 0.11), (0.03, 0.11), (0.05, 0.0)]
            q.moulding(k, line, rope)
            if cut is not None:                                        # close the ends where two arches meet
                for end, s in ((0, -1), (-1, 1)):
                    if line[end][1] > foot + 0.1:
                        x1, z1 = line[end]
                        p = [(x1, -h, z1 + o) for o, h in rope]
                        k.face(p if s < 0 else p[::-1])
            for s, on in zip((-1, 1), scrolls):
                if on:
                    q.oval(k, x + s * (r_out + 0.02), foot, 0.13, 0.13, 0.16, 8)
            q.oval(k, x, z_out + r_out + 0.1, 0.11, 0.11, 0.14, 7)


def colonnette(k, x, z0, z1, r, y=0.0, n=6, cap=0.2):
    """Thin column with a cube on top, for windows. Wall frame."""
    if k.lod:
        return
    k.lathe([(r * 1.6, z0), (r * 1.6, z0 + 0.06), (r, z0 + 0.12), (r, z1 - cap)], n, x, y, crease=40)
    k.lathe([(r, z1 - cap), (r * 1.9, z1 - 0.05)], 4, x, y, crease=5)
    k.box(r * 3.4, r * 3.4, 0.06, x, y, z1 - 0.06, bottom=True)


# ---- wings -------------------------------------------------------------------------------------------------------------------------------

def window(k, x):
    """Tall frame of brick clay on the upper floor of a wing with two windows above each other. -> shape of the frame"""
    n = 9 if k.lod == 0 else 6 if k.lod == 1 else 3
    whole, inner = Polygon(q.arch_line(x, LEDGE, 15.63, 0.77, n)), Polygon(q.arch_line(x, LEDGE, 15.63, 0.6, n))
    panes = [arched(x, 9.27, 0.8, 2.63, n=n), arched(x, 13.3, 0.8, 2.43, n=n)]
    if k.lod == 2:
        with k.use("terra"):
            g7.plane(k, whole, -0.06)
        q.panes(k, [(x, 9.27, 0.8, 2.5), (x, 13.3, 0.8, 2.3)], -0.12)
        return None
    back = 0.15 if k.lod == 0 else 0.0
    with k.use("terra"):
        s8.relief(k, whole.difference(inner), 0.05 if k.lod == 0 else 0.08)
        if back:
            line = q.arch_line(x, LEDGE, 15.63, 0.6, n)
            q.splay(k, line, line, 0.0, back)
        with k.at(0, back), k.use("arab"):
            k.wall(1, 1, panes, 0.26, outline=inner, glass="glass", reveal="terra")
            if k.lod == 0:
                with k.use("stars"):
                    s8.block(k, x - 0.58, x + 0.58, 12.08, 12.69, 0.04)
        if k.lod == 0:
            for z0, z1, w in ((8.76, 11.4, 0.5), (12.8, 15.22, 0.5)):
                for s in (-1, 1):
                    colonnette(k, x + s * w, z0, z1, 0.07, back - 0.09)
            for z in (9.2, 13.22):
                with k.at(0, back):
                    s8.strip(k, 0.86, x, z, 0.07, 0.12)
            with k.at(0, back):
                s8.strip(k, 1.18, x, 12.7, 0.08, 0.14)
    return whole


def ground_floor(k, s):
    """Doors, arches and small windows of a wing between the pavement and the cornice."""
    n = 10 if k.lod == 0 else 6 if k.lod == 1 else 3
    a, b, c = (s * w for w in WIN[::-1])
    shop, gate = arched(a, 0.3, 0.96, 4.15, "window", n=n), arched(b, -1.6, 1.66, 6.58, "open", n=n)
    door, light = rect(c, -1.6, 1.4, 5.02, "open"), arched(c, 3.78, 0.78, 0.72, "window", n=n)
    small = [rect(s * w, 6.39, 1.0, 1.23) for w in WIN]
    x0, x1 = sorted((s * (XT + 0.8), s * XP))
    striped(k, "lower", s8.box_poly(x0, -1.5, x1, LEDGE - 0.5), [shop, gate, door, light, *small] if k.lod < 2 else (), 0.45, reveal="cream")
    if k.lod == 2:
        q.panes(k, [(a, 0.3, 0.96, 3.95), (c, 3.78, 0.7, 0.6), *((s * w, 6.39, 1.0, 1.23) for w in WIN)], -0.08)
        q.panes(k, [(b, -1.5, 1.66, 6.3), (c, -1.5, 1.4, 4.9)], -0.08, "door")
    if k.lod < 2:
        with k.at(0, 0.45), k.use("door"):
            k.wall(1, 1, [(gate[0].intersection(s8.box_poly(-99, 3.5, 99, 9)).buffer(-0.08), "window")], 0.04, outline=gate[0], glass="fan")
            k.wall(1, 1, (), outline=door[0])
        with k.use("plinth"):
            for u, v in ((x0, a - 0.48), (a + 0.48, b - 0.83), (b + 0.83, c - 0.7), (c + 0.7, x1)) if s < 0 else ((x0, c - 0.7), (c + 0.7, b - 0.83), (b + 0.83, a - 0.48), (a + 0.48, x1)):
                if v - u > 0.1:
                    s8.block(k, u, v, -1.5, 0.55, 0.1)
    hood(k, a, 0.48, 3.97, 0.99, 3.88, 3.5, 13)
    hood(k, b, 0.83, 4.15, 1.42, 4.2, 3.55, 17)
    hood(k, c, 0.39, 4.11, 1.11, 3.79, 3.68, 13)
    if k.lod == 0:
        with k.use("terra"):
            s8.strip(k, 2.3, c, 3.44, 0.2, 0.2)
            for x in (a - 0.6, a + 0.6, b - 0.95, b + 0.95):
                s8.strip(k, 0.3, x, 3.36, 0.16, 0.16)
        with k.use("arab"):
            for w in WIN:
                s8.relief(k, s8.box_poly(s * w - 0.71, 6.17, s * w + 0.71, 7.84).difference(s8.box_poly(s * w - 0.5, 6.39, s * w + 0.5, 7.62)), 0.06)
    elif k.lod == 1:
        with k.use("arab"):
            for w in WIN:
                s8.relief(k, s8.box_poly(s * w - 0.71, 6.17, s * w + 0.71, 7.84).difference(s8.box_poly(s * w - 0.5, 6.39, s * w + 0.5, 7.62)), 0.1)


def wing(k, s):
    x0, x1 = sorted((s * (XT + 0.7), s * XP))
    with k.at(0, YW):
        ground_floor(k, s)
        holes = [window(k, s * w) for w in WIN]
        striped(k, "upper", s8.box_poly(x0, LEDGE - 0.3, x1, WING_TOP - 0.3).difference(shapely.union_all([p for p in holes if p])))
        for w in WIN:
            hood(k, s * w, 0.77, 15.63, 1.2, 15.65, 15.14, 13, wide=0.03)
        step = 3.3 / 4
        blocked = shapely.union_all([Polygon(q.arch_line(s * w, 15.0, 15.65, 1.32, 8)).union(s8.box_poly(s * w - 0.79, 8, s * w + 0.79, 16)) for w in WIN])
        crosses(k, [x for x in (s * (WIN[0] - 1.5 * step + step * i) for i in range(12)) if x0 + 0.2 < x < x1 - 0.1], LEDGE, 18.1, blocked)
    out = YW - 0.4                                                     # pier at the end of the front
    path = [(XP, YW), (XP, out), (XE, out), (XE, YW)] if s > 0 else [(-XE, YW), (-XE, out), (-XP, out), (-XP, YW)]
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b) as L:
            striped(k, "lower", s8.box_poly(0, -1.5, L, LEDGE - 0.3))
            striped(k, "upper", s8.box_poly(0, LEDGE - 0.3, L, WING_TOP - 0.3))
            if L > 1:
                crosses(k, [0.15, L / 3, 2 * L / 3, L - 0.15], LEDGE, 18.1)
                if k.lod < 2:
                    with k.use("plinth"):
                        s8.block(k, 0, L, -1.5, 0.55, 0.08)


# ---- middle part -------------------------------------------------------------------------------------------------------------------------

def upper_middle(k):
    """Three tall recesses with two storeys of twin windows between columns."""
    n = 12 if k.lod == 0 else 7 if k.lod == 1 else 3
    xs = (-BAY, 0.0, BAY)
    arch = {x: Polygon(q.arch_line(x, LEDGE, 16.23, 1.2, n)) for x in xs}
    wall = s8.box_poly(-XM, LEDGE - 0.3, XM, TOP - 0.3)
    twins = lambda x: [arched(x + s * 0.5, z, 0.76, h, n=n - 3 if k.lod == 0 else 5) for s in (-1, 1) for z, h in ((9.36, 2.15), (13.38, 2.05))]
    depth = 0.5 if k.lod < 2 else 0.0
    with k.at(0, YM):
        striped(k, "upper", wall, [(p, "open") for p in arch.values()] if k.lod < 2 else (), depth, reveal="cream")
        cuts = {-BAY: s8.box_poly(-9, 0, -BAY / 2, 30), 0.0: s8.box_poly(-BAY / 2, 0, BAY / 2, 30), BAY: s8.box_poly(BAY / 2, 0, 9, 30)}
        for x in xs:
            hood(k, x, 1.2, 16.23, 1.93, 16.92, 15.22, 19, cuts[x], 0.3, (x < 0, x > 0))
        holes = shapely.union_all([Polygon(q.arch_line(x, LEDGE, 16.92, 2.05, 9)) for x in xs])
        crosses(k, [o for s in (-1, 1) for o in (s * 5.72, s * 5.05)] + [o * 0.72 for o in range(-6, 7)], LEDGE, 20.4, holes)
        if k.lod == 2:
            with k.use("terra"):
                for p in arch.values():
                    g7.plane(k, p, -0.06)
            q.panes(k, [(x + o, z, 0.76, 2.0) for x in xs for o in (-0.5, 0.5) for z in (9.36, 13.38)], -0.12)
        with k.at(0, depth):
            for x in xs if k.lod < 2 else ():
                with k.use("arab"):
                    k.wall(1, 1, twins(x), 0.24, outline=arch[x], glass="glass", reveal="terra")
                if k.lod == 0:
                    with k.use("cream"):
                        for z0, z1 in ((8.76, 11.1), (12.86, 15.02)):
                            for o in (-0.98, 0.0, 0.98):
                                colonnette(k, x + o, z0, z1, 0.075, -0.1)
                        for s in (-1, 1):
                            s8.block(k, x + s * 1.14 - 0.06, x + s * 1.14 + 0.06, LEDGE, 16.2, 0.16)
                    with k.use("stars"):
                        s8.block(k, x - 1.08, x + 1.08, 12.0, 12.7, 0.05)
                    with k.use("terra"):
                        for s in (-1, 1):
                            for z in (9.28, 13.3):
                                s8.strip(k, 0.8, x + s * 0.5, z, 0.08, 0.12)
                        with k.use("sheet"):
                            s8.strip(k, 2.16, x, 12.74, 0.1, 0.18)
                        s8.relief(k, Polygon(q.arch_line(x, 15.75, 16.23, 1.2, n)).difference(Polygon(q.arch_line(x, 15.6, 16.23, 1.02, n))), 0.12)
        with k.use("cream"):                                           # columns before the piers and at both ends
            for x in (-1.5 * BAY + 0.1, -0.5 * BAY, 0.5 * BAY, 1.5 * BAY - 0.1):
                if k.lod < 2:
                    k.lathe([(0.24, LEDGE), (0.24, 8.95), (0.16, 9.15), (0.155, 14.7)], 10, x, -0.1, crease=40)
                    k.lathe([(0.16, 14.7), (0.3, 15.22)], 4, x, -0.1, a0=45, a1=405, crease=5)
                    k.box(0.46, 0.46, 0.51, x, -0.1, 15.22, bottom=True)
                else:
                    k.face([(x - 0.2, -0.14, LEDGE), (x + 0.2, -0.14, LEDGE), (x + 0.2, -0.14, 15.7), (x - 0.2, -0.14, 15.7)])
                if k.lod == 0:
                    for z in (10.0, 13.6):
                        k.lathe([(0.155, z), (0.2, z + 0.05), (0.2, z + 0.1), (0.155, z + 0.15)], 8, x, -0.1, crease=30)


def porch(k):
    """Open porch behind three arches on groups of columns; steps lead up between their pedestals."""
    n = 14 if k.lod == 0 else 8 if k.lod == 1 else 4
    xs, spring, r, cap, jamb = (-PORCH, 0.0, PORCH), 5.53, 1.05, 5.19, 4.3
    half = math.sqrt(r * r - (spring - cap) ** 2)
    turn = math.degrees(math.asin((spring - cap) / r))
    circle = {x: Polygon([(x - half, cap - 0.2), (x + half, cap - 0.2), *q.arc(x, spring, r, r, -turn, 180 + turn, n)]) for x in xs}
    deep = 0.85
    if k.lod == 2:                                                     # far away: flat pieces before the wall
        with k.at(0, YM):
            striped(k, "lower", s8.box_poly(-XM, -1.5, XM, LEDGE - 0.5))
            with k.use("dark"):
                g7.plane(k, shapely.union_all([s8.box_poly(-jamb, FLOOR - 0.1, jamb, cap), *circle.values()]).simplify(0.02), -0.05)
            for x in xs:
                hood(k, x, r, spring, 1.95, 5.7, cap - 0.1, 19, s8.box_poly(x - (PORCH / 2 if x > 0.1 or x == 0 else 9), 0, x + (PORCH / 2 if x < 0.1 else 9), 9))
            with k.use("floor"):
                k.face([(-jamb, -0.12, -1.5), (jamb, -0.12, -1.5), (jamb, -0.06, FLOOR), (-jamb, -0.06, FLOOR)])
            with k.use("cream"):
                for x, w in ((-jamb + 0.14, 0.5), (-PORCH / 2, 0.7), (PORCH / 2, 0.7), (jamb - 0.14, 0.5)):
                    k.face([(x - w / 2, -0.18, -1.5), (x + w / 2, -0.18, -1.5), (x + w / 2, -0.12, cap), (x - w / 2, -0.12, cap)])
        return
    with k.at(0, YM):
        striped(k, "lower", s8.box_poly(-XM, -1.5, XM, cap), [(s8.box_poly(-jamb, -1.6, jamb, cap + 0.1), "open")], deep, reveal="cream")
        striped(k, "lower", s8.box_poly(-XM, cap, XM, LEDGE - 0.5), [(p, "open") for p in circle.values()], deep, reveal="terra")
        cuts = {-PORCH: s8.box_poly(-9, 0, -PORCH / 2, 9), 0.0: s8.box_poly(-PORCH / 2, 0, PORCH / 2, 9), PORCH: s8.box_poly(PORCH / 2, 0, 9, 9)}
        for x in xs:
            hood(k, x, r, spring, 1.95, 5.7, cap - 0.1, 19, cuts[x], 0.32, (x < 0, x > 0))
            if k.lod == 0:
                with k.use("terra"):                                   # row of small teeth along the edge of the arch
                    q.ribbed_arch(k, x, spring, r - 0.07, r + 0.03, 0.05, 22, -12, 192, 0.55)
        with k.use("plinth"):
            for s in (-1, 1):
                a, b = sorted((s * jamb, s * XM))
                s8.block(k, a, b, -1.5, FLOOR, 0.1)
        for x, w in ((-jamb + 0.14, 0.7), (-PORCH / 2, 0.96), (PORCH / 2, 0.96), (jamb - 0.14, 0.7)):
            with k.use("plinth"):
                k.box(w + 0.16, deep + 0.3, FLOOR + 1.5, x, deep / 2 - 0.02, -1.5)
            with k.use("cream"):
                k.box(w, deep + 0.12, 0.3, x, deep / 2, cap - 0.3, bottom=True)
                for y in (0.17, deep - 0.17):
                    for o in (-0.2, 0.2) if w > 0.8 else (0.0,):
                        k.lathe([(0.2, FLOOR), (0.2, FLOOR + 0.12), (0.165, FLOOR + 0.24), (0.155, 4.58)], 9, x + o, y, crease=40)
                        k.lathe([(0.15, 4.58), (0.24, 4.9)], 4, x + o, y, a0=45, a1=405, crease=5)
                        if k.lod == 0:
                            for z in (1.95, 3.6):
                                k.lathe([(0.16, z), (0.195, z + 0.05), (0.195, z + 0.1), (0.16, z + 0.15)], 7, x + o, y, crease=30)
        y1, x1 = 4.4, 4.75                                             # room of the porch
        steps = 5
        with k.use("floor"):
            for i in range(steps):
                z = -0.14 + (FLOOR + 0.14) * (i + 1) / steps
                y = -0.14 + 0.33 * i
                k.box(2 * jamb - 0.3, (y1 if i == steps - 1 else y + 0.36) - y, z + 1.5, 0, (y + (y1 if i == steps - 1 else y + 0.36)) / 2, -1.5)
            k.flat(s8.box_poly(-x1, 0.9, x1, y1), FLOOR)
        with k.use("inside"):
            k.face([(-x1, deep, FLOOR), (-x1, y1, FLOOR), (-x1, y1, 7.2), (-x1, deep, 7.2)])
            k.face([(x1, y1, FLOOR), (x1, deep, FLOOR), (x1, deep, 7.2), (x1, y1, 7.2)])
            k.flat(s8.box_poly(-x1, deep, x1, y1), 7.2, up=False)
            with k.at(0, deep):                                        # back of the front wall
                p = s8.box_poly(-x1, FLOOR, x1, 7.2).difference(shapely.union_all([s8.box_poly(-jamb, 0, jamb, cap), *circle.values()]))
                for part in shapely.get_parts(p):
                    v, f = s8._earcut(part)
                    k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f[:, ::-1])
            with k.at(0, y1):
                doors = [arched(x, FLOOR, 1.7, 4.2, "window", n=n - 4) for x in xs]
                k.wall(1, 1, doors, 0.3, outline=s8.box_poly(-x1, FLOOR, x1, 7.2), glass="fan")
                with k.at(0, 0.24), k.use("door"):
                    for x in xs:
                        k.wall(1.7, 3.1, [rect(x + s * 0.42, 1.9, 0.5, 1.5) for s in (-1, 1)] if k.lod == 0 else [], 0.03, x - 0.85, FLOOR, glass="fan")
                if k.lod == 0:
                    for x in xs:
                        s8.relief(k, Polygon(q.arch_line(x, FLOOR, 4.2, 1.02, n)).difference(Polygon(q.arch_line(x, FLOOR - 1, 4.2, 0.86, n))), 0.08)
                    for x in (-PORCH / 2, PORCH / 2):
                        s8.block(k, x - 0.2, x + 0.2, FLOOR, 5.2, 0.18); s8.strip(k, 0.6, x, 5.2, 0.4, 0.34)
        for x in xs:
            s8.lantern_hanging(k, x, 0.55, 6.5, 1.05, 0.85, "iron", "lantern", 7.0)
        with k.use("gate"):                                            # iron gates; the middle one is open
            for x in (-PORCH, PORCH):
                a, b = x - 1.0, x + 1.0
                k.face([(a, deep - 0.05, FLOOR), (b, deep - 0.05, FLOOR), (b, deep - 0.05, 3.35), (a, deep - 0.05, 3.35)])
                k.face([(b, deep - 0.04, FLOOR), (a, deep - 0.04, FLOOR), (a, deep - 0.04, 3.35), (b, deep - 0.04, 3.35)])


def tablets(k):
    """The two tables of the law on the cornice."""
    with k.at(0, YM + 0.3), k.use("tablet"):
        for s in (-1, 1):
            shape = q.round_top(s * 0.43, TOP - 0.2, 0.84, 2.65, 7 if k.lod == 0 else 3 if k.lod == 1 else 2)
            k.plate(shape, 0.3)
            if k.lod == 0:
                s8.relief(k, shape.difference(shape.buffer(-0.07)), 0.05)
                with k.use("sheet"):
                    for i in range(5):
                        k.box(0.56, 0.03, 0.09, s * 0.43, -0.012, TOP + 0.35 + 0.33 * i, bottom=True)


# ---- cornices and towers -----------------------------------------------------------------------------------------------------------------

def slab(k, path, z, h, inner):
    """Upper part of a cornice whose outer edge runs along the path. An end at the neighbours gets a face that closes it. Far away two faces."""
    if k.lod == 2:
        with q.keep(k), k.use("terra"):
            k.sweep([(-min(0.5, inner), -h - 0.65), (0, 0), (-0.9, 0.04)], path, z=z, caps=True)
        return
    for p, s in ((path[0], -1), (path[-1], 1)):
        if abs(p[0]) == XE:
            with k.use("terra"):
                pts = [(p[0], p[1] + o, z + u) for o, u in ((inner + 0.4, 0.05), (inner + 0.4, -h), (0.08, -h), (0.0, -h * 0.4), (0.0, -0.04), (0.03, 0.0))]
                k.face(pts if s < 0 else pts[::-1])
    with k.use("terra"):
        k.sweep([(-inner, -h), (-0.08, -h), (-0.03, -h * 0.45)], path, z=z)
    with k.use("sheet"):
        k.sweep([(-0.03, -h * 0.45), (0, -h * 0.4), (0, -0.04), (-0.03, 0), (-inner - 0.05, 0.05)], path, z=z)


def cornices(k):
    c = lambda s, r: corners(r, s * XT, YS)
    pier = YW - 0.4 - F
    for s in (-1, 1):
        ring = lambda r: c(s, r)[:4]                                   # corners of a shaft that look to the street, from left to right
        if s < 0:
            low = [(-XE, YW - 0.82), (-XP + 0.42, YW - 0.82), (-XP + 0.42, YW - 0.42), (-XT - 1.0, YW - 0.42), *ring(1.0)]
            high = [(-XE, YW - 0.9), (-XP + 0.5, YW - 0.9), (-XP + 0.5, YW - 0.5), (-XT - 0.94, YW - 0.5), *ring(0.94), (-XT + 0.94, YM + 0.02)]
            wall_low = [(-XE, pier), (-XP + F, pier), (-XP + F, YW - F), (-XT - 0.8, YW - F), *ring(0.82 + F)]
            wall_high = [(-XE, pier), (-XP + F, pier), (-XP + F, YW - F), (-XT - 0.7, YW - F)]
        else:
            low = [*ring(1.0), (XT + 1.0, YW - 0.42), (XP - 0.42, YW - 0.42), (XP - 0.42, YW - 0.82), (XE, YW - 0.82)]
            high = [(XT - 0.94, YM + 0.02), *ring(0.94), (XT + 0.94, YW - 0.5), (XP - 0.5, YW - 0.5), (XP - 0.5, YW - 0.9), (XE, YW - 0.9)]
            wall_low = [*ring(0.82 + F), (XT + 0.8, YW - F), (XP - F, YW - F), (XP - F, pier), (XE, pier)]
            wall_high = [(XT + 0.7, YW - F), (XP - F, YW - F), (XP - F, pier), (XE, pier)]
        slab(k, low, LEDGE, 0.26, 0.44)
        slab(k, high, WING_TOP, 0.32, 0.52)
        if k.lod == 2:
            continue
        with k.use("terra"):
            q.walls(k, wall_low, 7.9, LEDGE - 0.24)
            eight(k, s * XT, YS, [(0.82 + F, 7.9), (0.82 + F, LEDGE - 0.24)], (7, 3))
            q.walls(k, wall_high, 18.14, WING_TOP - 0.28)
            for a, b in zip(wall_low[:-1], wall_low[1:]):
                d = 0.15 if math.dist(a, b) < 0.8 else 0.38
                corbels(k, a, b, LEDGE - 0.24, 0.34, d); corbels(k, a, b, LEDGE - 0.5, 0.3, d * 0.55)
            for a, b in zip(wall_high[:-1], wall_high[1:]):
                corbels(k, a, b, WING_TOP - 0.3, 0.45, 0.42); corbels(k, a, b, WING_TOP - 0.66, 0.42, 0.24)
    a, b = c(-1, 1.0)[3], c(1, 1.0)[0]
    slab(k, [a, b], LEDGE, 0.26, 0.44)
    a, b = c(-1, 0.95)[3], c(1, 0.95)[0]
    slab(k, [a, b], TOP, 0.33, 0.42)
    if k.lod == 2:
        return
    with k.use("terra"):
        for z0, z1, rows in ((7.9, LEDGE - 0.24, ((LEDGE - 0.24, 0.34, 0.38), (LEDGE - 0.5, 0.3, 0.2))), (20.5, TOP - 0.3, ((TOP - 0.31, 0.45, 0.34), (TOP - 0.66, 0.42, 0.2)))):
            with k.at(0, YM - F):
                k.wall(2 * XM, z1 - z0, (), 0, -XM, z0)
            for z, h, d in rows:
                corbels(k, (-XM + 0.1, YM - F), (XM - 0.1, YM - F), z, h, d)


def tower(k, s):
    x, near = s * XT, (7, 0, 1, 2, 3)
    for r, which, z0, z1 in ((0.82, "lower", -1.5, LEDGE - 0.6), (0.75, "upper", LEDGE - 0.1, WING_TOP - (0.2 if k.lod < 2 else 0.0))):
        p = corners(r, x, YS)
        for i in near:
            with k.along(p[i], p[(i + 1) % 8]) as L:
                striped(k, which, s8.box_poly(0, z0, L, z1))
                if which == "upper":
                    crosses(k, [0.075, L - 0.075], LEDGE, 18.0, share=0.5)
                    if k.lod == 0:                                     # hanging lace of brick clay under the ring
                        with k.use("arab"):
                            s8.relief(k, s8.box_poly(0, 18.0, L, 19.0).difference(q.gothic(L / 2, 17.9, 18.3, L * 0.33, 0.42, 3)).difference(s8.box_poly(L * 0.2, 17.9, L * 0.8, 18.12)), 0.04)
                    elif k.lod == 1:
                        with k.use("arab"):
                            k.box(L, 0.08, 0.5, L / 2, 0, 18.5, bottom=True)
    if k.lod < 2:
        with k.use("plinth"):
            eight(k, x, YS, [(0.92, -1.5), (0.92, 0.75), (0.82, 0.9)], near)
        with k.use("terra"):                                           # brick clay between the upper stripes and the ring of the lower cornice
            eight(k, x, YS, [(0.76, WING_TOP - 0.4), (0.86, WING_TOP - 0.1)], near)
    with k.use("arab"):
        eight(k, x, YS, [(0.8, WING_TOP - 0.05), (0.8, TOP - 0.3)], range(8) if k.lod < 2 else near)
    with k.use("sheet"):
        if k.lod < 2:
            eight(k, x, YS, [(0.8, TOP - 0.34), (0.92, TOP - 0.28), (0.95, TOP - 0.12), (0.95, TOP - 0.02), (0.78, TOP + 0.08)])
            eight(k, x, YS, [(0.9, WING_TOP + 0.01), (0.8, WING_TOP + 0.08)])
        else:
            eight(k, x, YS, [(0.8, TOP - 0.45), (0.95, TOP + 0.05)], near)
    with k.use("cream"):
        eight(k, x, YS, [(0.78, TOP + 0.05), (0.78, 22.72)])
    if k.lod < 2:
        with k.use("terra"):
            eight(k, x, YS, [(0.785, 22.44), (0.785, 22.6)])
    n = 20 if k.lod == 0 else 12 if k.lod == 1 else 7
    with k.use("net"):                                                 # round balcony on a cup with a net of ribs
        k.lathe([(0.74, 22.6), (0.84, 22.78), (1.0, 23.1), (1.12, 23.45), (1.17, 23.74)] if k.lod < 2 else [(0.76, 22.6), (1.17, 23.74)], n, x, YS, crease=60)
    if k.lod < 2:
        with k.use("cream"):
            k.lathe([(1.17, 23.74), (1.2, 23.78), (1.2, 23.88), (0.6, 23.9)], n, x, YS, crease=30)
    if k.lod == 0:
        with k.use("iron"):
            for z, r in ((24.62, 0.02), (24.0, 0.014), (24.4, 0.012)):
                k.tube([(x + 1.12 * math.cos(a), YS + 1.12 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 19)], r, 3, caps=False)
            for i in range(30):
                a = 2 * math.pi * i / 30
                k.box(0.02, 0.02, 0.78 if i % 5 else 0.95, x + 1.12 * math.cos(a), YS + 1.12 * math.sin(a), 23.88)
    elif k.lod == 1:
        with k.use("gate"):
            k.lathe([(1.12, 23.9), (1.12, 24.62)], 12, x, YS)
    lantern(k, x)


def lantern(k, x):
    """Round top of a tower with four pointed openings, a cornice and a small ribbed dome."""
    with k.at(x, YS):
        if k.lod == 2:
            with k.use("cream"):
                eight(k, 0, 0, [(0.66, 23.5), (0.8, 27.2), (0.0, 28.12)])
            with k.use("dark"):
                for i in range(4):
                    with k.at(0, 0, 0, yaw=90 * i):
                        k.face([(-0.21, -0.76, 24.0), (0.21, -0.76, 24.0), (0.21, -0.8, 25.8), (-0.21, -0.8, 25.8)])
            return
        a, r = math.radians(27), 0.72                                  # wide sides with an opening, narrow sides between them
        p = [(r * math.cos(t), r * math.sin(t)) for i in range(4) for t in (math.radians(90 * i - 90) - a, math.radians(90 * i - 90) + a)]
        for i in range(8):
            with k.along(p[i], p[(i + 1) % 8]) as L, k.use("cream"):
                if i % 2 == 0:
                    k.wall(L, 2.7, [(q.gothic(L / 2, 23.95, 25.6, 0.22, 0.46, 5), "door")], 0.2, 0, 23.88, door="dark")
                    if k.lod == 0:
                        for s in (-1, 1):
                            colonnette(k, L / 2 + s * 0.28, 23.9, 25.65, 0.045, -0.03, 6, 0.12)
                else:
                    k.wall(L, 2.7, (), 0, 0, 23.88)
        with k.use("cream"):
            k.lathe([(0.66, 26.36), (0.75, 26.5), (0.75, 26.9), (0.79, 27.04), (0.85, 27.16), (0.85, 27.3), (0.62, 27.38)], 18 if k.lod == 0 else 10, crease=40)
            lobes = 14
            prof = [(0.66, 27.34), (0.68, 27.48), (0.62, 27.72), (0.48, 27.92), (0.27, 28.06), (0.02, 28.12)]
            m = lobes * 2 if k.lod == 0 else lobes
            t = 2 * math.pi * np.arange(m) / m
            f = 1 - (0.07 * (np.arange(m) % 2) if k.lod == 0 else 0 * t)
            v = np.array([(w * g * math.cos(b), w * g * math.sin(b), z) for w, z in prof for b, g in zip(t, f)])
            s8.smooth(k, v, [u for i in range(len(prof) - 1) for j in range(m) for u in ([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m], [i * m + j, (i + 1) * m + (j + 1) % m, (i + 1) * m + j])])
        if k.lod == 0:
            with k.use("iron"):
                k.tube([(0, 0, 28.03), (0, 0, 29.1)], 0.022, 5)
                k.lathe([(0.0, 28.2), (0.06, 28.27), (0.0, 28.34)], 6)


# ---- what lies behind the front ------------------------------------------------------------------------------------------------------------

def houses(k):
    """Front house behind the cornices: tiled roofs in three parts with their ridges along the street, plain walls to the yards."""
    y0, y1, mid = YW + 0.4, BACK, 7.0
    ym = (y0 + y1) / 2
    left, right = -19.23, 18.65                                        # corners at the back of the house, from the map
    parts = (((-XE, left), (-mid, -mid), WING_TOP - 1.0, 2.4), ((-mid, -mid), (mid, mid), TOP - 1.6, 2.6), ((mid, mid), (XE, right), WING_TOP - 1.0, 2.4))
    rows = [1.0, 5.6, 9.6, 13.6]
    for i, ((a, a1), (b, b1), z, h) in enumerate(parts):
        top, am, bm = TOP if i == 1 else WING_TOP, (a + a1) / 2, (b + b1) / 2
        with k.use("plaster"):                                         # back of the wall that carries the cornice
            k.face([(b, y0, z - 0.3), (a, y0, z - 0.3), (a, y0, top + 0.04), (b, y0, top + 0.04)])
        with k.use("sheet"):
            k.flat(s8.box_poly(a, YW - 0.25, b, y0), top + 0.04)
        with k.use("tiles"):
            q.slope(k, [(a, y0, z), (b, y0, z), (bm, ym, z + h), (am, ym, z + h)])
            q.slope(k, [(b1, y1, z - 0.4), (a1, y1, z - 0.4), (am, ym, z + h), (bm, ym, z + h)])
        low = -1.5 if i != 1 else z - 3.0
        with k.use("plaster"):                                         # gables, at both ends down to the ground
            if i != 2:
                k.face([(a1, y1, low), (a, YW, low), (a, YW, top + 0.04), (a, y0, top + 0.04), (a, y0, z), (am, ym, z + h), (a1, y1, z - 0.4)])
            if i != 0:
                k.face([(b, YW, low), (b1, y1, low), (b1, y1, z - 0.4), (bm, ym, z + h), (b, y0, z), (b, y0, top + 0.04), (b, YW, top + 0.04)])
        q.yard_wall(k, (b1, y1), (a1, y1), -1.5, z - 0.4, rows, 3.3, 1.1, 2.0, "plaster")
        n = 4 if i == 1 else 2
        along = [(b - a) * (j + 0.7) / (n + 0.4) for j in range(n)]
        q.skylights(k, (a, y0, z), (b, y0, z), (a, ym, z + h), [(s, 2.2) for s in along])
        q.skylights(k, (a, y1, z - 0.4), (b, y1, z - 0.4), (a, ym, z + h), [(s, u) for s in along for u in ((1.6, 4.0) if i == 1 else (2.4,))])


def hall(k):
    """Octagonal hall: outer ring with tall windows, raised middle with windows on all sides, block of the ark."""
    ring = [(-13.19, -9.64), (-7.11, BACK + 0.4), (5.9, BACK + 0.4), (12.75, -10.15), (13.63, 1.36), (6.96, 8.09), (-5.38, 8.68), (-13.67, 2.32)]
    cx, cy, r, base, eave, top = 0.0, -3.9, 8.6, 20.4, 24.9, 28.3
    far = k.lod == 2
    drum = [(cx + r / math.cos(math.pi / 8) * math.cos(a), cy + r / math.cos(math.pi / 8) * math.sin(a)) for a in np.radians(np.arange(8) * 45 - 157.5)]
    for i in range(8):
        p, o = ring[i], ring[(i + 1) % 8]
        with k.along(p, o) as L, k.use("plaster"):
            m = 2 if i % 2 else 3
            ops = [arched(L * (j + 0.5) / m, 7.5, 1.3, 7.2, n=6 if k.lod == 0 else 4) for j in range(m)] if i not in (1, 5) and not far else []
            k.wall(L, 20.0, ops, 0.3, 0, -1.5, glass="fan")
    order = [*ring]
    with k.use("metal"):
        for i in range(8):
            p, o = order[i], order[(i + 1) % 8]
            a, b = drum[i], drum[(i + 1) % 8]
            k.face([(*p, 18.5), (*o, 18.5), (*b, base), (*a, base)])
    for i in range(8):
        a, b = drum[i], drum[(i + 1) % 8]
        with k.along(a, b) as L, k.use("plaster"):
            m = 3
            ops = [arched(L / 2 + (j - 1) * 1.9, base + 1.0, 1.4, 2.6, n=6 if k.lod == 0 else 3) for j in range(m)]
            k.wall(L, eave - base, ops if not far else (), 0.25, 0, base, glass="fan")
            if far:
                with k.use("fan"):
                    for j in range(m):
                        c = L / 2 + (j - 1) * 1.9
                        k.face([(c - 0.65, -0.08, base + 1.1), (c + 0.65, -0.08, base + 1.1), (c + 0.65, -0.08, base + 3.5), (c - 0.65, -0.08, base + 3.5)])
    e = 1.045
    rim = [(cx + (x - cx) * e, cy + (y - cy) * e) for x, y in drum]
    small = [(cx + (x - cx) * 0.17, cy + (y - cy) * 0.17) for x, y in drum]
    with k.use("metal"):
        for i in range(8):
            j = (i + 1) % 8
            k.face([(*rim[i], eave), (*rim[j], eave), (*small[j], top), (*small[i], top)])
            if not far:
                k.face([(*rim[i], eave - 0.25), (*rim[j], eave - 0.25), (*rim[j], eave), (*rim[i], eave)])
                k.face([(*drum[i], eave - 0.25), (*drum[j], eave - 0.25), (*rim[j], eave - 0.25), (*rim[i], eave - 0.25)])
        eight(k, cx, cy, [(1.45, top - 0.1), (1.45, top + 0.7), (0.0, top + 1.5)] if not far else [(1.45, top), (0.0, top + 1.5)])
    ark = [(6.96, 8.0), (6.94, 15.75), (-5.02, 16.82), (-5.38, 8.6)]
    with k.use("plaster"):
        for i in range(3):
            with k.along(ark[i], ark[i + 1]) as L:
                m = max(1, round(L / 5.0))
                k.wall(L, 20.0, [arched(L * (j + 0.5) / m, 8.0, 1.2, 6.0, n=5) for j in range(m)] if not far else [], 0.3, 0, -1.5, glass="fan")
    with k.use("metal"):
        a, b, c, d = ((x, y, 18.5) for x, y in ark)
        m0, m1 = ((a[0] + d[0]) / 2, 4.6, base + 0.4), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2, base + 0.4)
        q.slope(k, [a, b, m1, m0]); q.slope(k, [c, d, m0, m1])
    with k.use("plaster"):
        k.face([b, c, m1])
    with k.use("plaster"):                                             # low links between the front house and the hall
        k.prism(s8.box_poly(-7.0, BACK - 0.2, 5.8, BACK + 0.8), -1.5, 14.0, top=False)
    with k.use("metal"):
        k.flat(s8.box_poly(-7.0, BACK - 0.2, 5.8, BACK + 0.8), 14.0)


def build(k):
    materials(k)
    for s in (-1, 1):
        wing(k, s)
        tower(k, s)
    upper_middle(k)
    porch(k)
    cornices(k)
    tablets(k)
    houses(k)
    hall(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("rumbach_synagogue", build, e=E, n=N, front=FRONT, replaces=["w259555819", "w259555837"], rays=(56, 32, 24),
                  info={"name": "Rumbach Sebestyén utcai zsinagóga", "name_en": "Rumbach Street Synagogue", "year": 1872, "architect": "Otto Wagner"})
