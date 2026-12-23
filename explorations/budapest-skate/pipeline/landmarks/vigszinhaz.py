"""Vigszinhaz, the Comedy Theatre on the Grand Boulevard (Fellner and Helmer, 1896; rebuilt 1951 and 1994).

Origin: middle of the building's box; -y looks to Szent Istvan korut; z = 0 is the terrain at the origin.
Dimensions
  outline   OpenStreetMap w24054231: 38.6 x 65.4 m, the middle of the front bowed 5 m forward
  heights   photograph 01 (frontal, no converging verticals): scale 23.5 pixels a metre from the mapped width of the front, horizon at the heads of the passers-by, distance
            40 m from the focal length of a telephone. Landing 0.85, columns 8.1 to 15.1, wings to 15.4, roofs 18.9, tip of the gable 20.3, dome (radius 7.7, centre 11 m behind
            the front) 22.4 to 28.9, crown 31.0, tip 34.7. The reference file gives 25.1 and 28.3 for the dome because it did not allow for its distance.
Guessed: the depth of the dome's centre (from oblique photographs), roofs behind it and the stage house (no picture from above), number of axes of the long sides (13).

    python landmarks/vigszinhaz.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched, segmental
from kit.kit import preview
from landmarks import shared_group8 as s8

E, N, FRONT = 845.29, 1633.60, 206.5
W, FY, BY = 19.2, -27.7, 30.9                  # half width, wall of the wings, back wall
MY, MW = -32.3, 6.3                            # middle part: wall, half width
SX = 10.5                                      # inner end of the wings
PL, GF, EAVE, ROOF = 1.2, 6.6, 14.5, 18.9      # plinth, belt, underside of the cornice, top of the wing roofs
LAND = 0.85                                    # landing before the doors
DY, DR = -21.0, 7.7                            # dome


def materials(k):
    k.material("wall", "#d9cba0", pattern="rustic", size=(1.4, 0.52), color2="#a3946c", vary=0.06, line=0.013)
    k.material("plain", "#dbcea6", vary=0.07)
    k.material("trim", "#d6d1c2", vary=0.08)
    k.material("plinth", "#b8ad97", pattern="ashlar", size=(1.1, 0.5), color2="#857c69", vary=0.08, line=0.012)
    k.material("glass", "#232a30", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.78), color2="#e3dfd3", line=0.08, lit=0.6)
    k.material("door", "#5c3620", rough=0.45, pattern="panes", size=(0.85, 1.3), color2="#3c2213", line=0.09, vary=0.06)
    k.material("dome", "#4a4e4a", rough=0.55, metal=0.25, pattern="seams", size=(0.62, 2.2), vary=0.08, line=0.05)
    k.material("roof", "#70766e", rough=0.6, metal=0.2, pattern="seams", size=(0.62, 2.4), vary=0.07, line=0.04)
    k.material("iron", "#23282a", rough=0.5, metal=0.3, vary=0.05)
    k.material("lace", "#23282a", rough=0.5, pattern="lattice", size=(0.34, 0.34), line=0.07)
    k.material("pane", "#b9c4c6", rough=0.12, kind="glass")
    k.material("gold", "#8a7a55", rough=0.6, vary=0.05)
    k.material("flat", "#7c7d7a", rough=0.9, vary=0.1)
    k.material("green", "#4c5c34", rough=1.0, vary=0.2)
    k.material("lantern", "#ffecc8", kind="light", lit=1.0)


def side_window(k, x, big=False):
    """Window group of the wings: round-headed middle, two narrow lights, gable in the shape of a segment."""
    ops = [arched(x, 7.7, 1.75, 4.3, n=8)] + [rect(x + s * 1.75, 7.7, 1.05, 3.4) for s in (-1, 1)]
    with k.use("trim"):
        for o in ops:
            s8.frame(k, o, 0.17, 0.1)
        for s in (-1, 1):
            s8.block(k, x + s * 1.08 - 0.13, x + s * 1.08 + 0.13, 7.7, 11.5, 0.2)
            s8.block(k, x + s * 2.45 - 0.13, x + s * 2.45 + 0.13, 7.7, 11.5, 0.2)
        s8.block(k, x - 2.75, x + 2.75, 7.35, 7.7, 0.3)
        s8.block(k, x - 2.75, x + 2.75, 11.35, 11.6, 0.26) if k.lod else None
        s8.hood(k, x, 12.55, 3.4, "segment", 0.55, 0.22, 0.75, consoles=0.8)
        s8.relief(k, [(x + 0.55 * math.cos(a), 13.05 + 0.65 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.22) if k.lod == 0 else None
    return ops


def wing_front(k):
    with k.along((SX, FY), (W, FY)) as L:
        c = 4.6
        low = rect(c, 1.5, 1.7, 2.8)
        ops = [low, *side_window(k, c)]
        with k.use("wall"):
            k.wall(L, EAVE + 1.5, ops, 0.3, 0, -1.5)
        with k.use("trim"):
            s8.frame(k, low, 0.24, 0.1); s8.sill(k, c, 1.5, 2.3, 0.22, 0.18)
            for x in (0.45, 1.25, L - 1.95):
                s8.pilaster(k, 0.62, 0.14, EAVE - 7.0, x, 7.0, cap=0.6)
            if k.lod == 0:
                for x in (1.6, 3.6, 5.6, 7.4):
                    s8.strip(k, 0.4, x, EAVE - 0.95, 0.9, 0.35, ((0.25, 0), (0.5, 0.4), (1, 0.9), (1, 1)))


def long_side(k):
    """Side wall with thirteen axes between two end pieces."""
    with k.along((W, FY), (W, BY)) as L:
        n = 13
        xs = [L * (i + 0.5) / n for i in range(n)]
        ops = []
        for i, x in enumerate(xs):
            ops += [rect(x, 1.5, 1.3, 2.7) if i not in (4, 8) else rect(x, 0.1, 1.7, 3.9, "door"), arched(x, 7.6, 1.45, 3.6, n=6), rect(x, 12.3, 1.1, 1.25)]
        with k.use("wall"):
            k.wall(L, GF + 1.5, [o for o in ops if o[0].bounds[3] < GF], 0.3, 0, -1.5)
        with k.use("plain"):
            k.wall(L, EAVE - GF, [o for o in ops if o[0].bounds[1] > GF], 0.3, 0, GF)
        with k.use("trim"):
            for i, x in enumerate(xs):
                a, b, c = ops[3 * i:3 * i + 3]
                s8.frame(k, a, 0.18, 0.08); s8.frame(k, b, 0.22, 0.1); s8.sill(k, x, 7.6, 2.0, 0.22, 0.18); s8.hood(k, x, 11.45, 2.1, "flat", 0.3, 0.18)
                s8.frame(k, c, 0.16, 0.07)
            for i in range(n + 1):
                s8.pilaster(k, 0.7, 0.16, EAVE - 7.0, min(max(L * i / n, 0.4), L - 0.4), 7.0, cap=0.6)


def back(k):
    """Four storeys, a slightly forward middle with a big rounded gable."""
    for a, b, mid in (((W, BY), (8.0, BY), 0), ((8.0, BY + 1.5), (-8.0, BY + 1.5), 1), ((-8.0, BY), (-W, BY), 0)):
        with k.along(a, b) as L:
            n = 5 if mid else 3
            ops = [rect(L * (i + 0.5) / n, z, 1.25, h) for i in range(n) for z, h in ((1.4, 2.2), (4.4, 1.7), (7.6, 2.4), (11.4, 1.8)) if not (mid and i == 2 and z < 6)]
            if mid:
                ops.append(arched(L / 2, 0.0, 3.4, 5.4, "door", n=8))
            with k.use("wall"):
                k.wall(L, GF + 1.5, [o for o in ops if o[0].bounds[3] < GF], 0.25, 0, -1.5)
            with k.use("plain"):
                k.wall(L, EAVE - GF, [o for o in ops if o[0].bounds[1] > GF], 0.25, 0, GF)
            with k.use("trim"):
                for o in ops:
                    s8.frame(k, o, 0.16, 0.07)
                for i in range(n + 1):
                    s8.block(k, min(max(L * i / n, 0.35), L - 0.35) - 0.3, min(max(L * i / n, 0.35), L - 0.35) + 0.3, 7.0, EAVE, 0.12)
            if mid:
                with k.use("plain"):
                    t = np.linspace(0, math.pi, k.seg(12, 5) + 1)
                    p = [(0.6, EAVE)] + [(L - 0.6, EAVE)] + [(L / 2 + (L / 2 - 1.6) * math.cos(a), 15.6 + 4.6 * math.sin(a)) for a in t]
                    k.plate(p, 1.0)
                with k.use("trim"):
                    arc = [(L / 2 + (L / 2 - 1.6) * math.cos(a), 15.6 + 4.6 * math.sin(a)) for a in t]
                    out = [(L / 2 + (L / 2 - 1.1) * math.cos(a), 15.6 + 5.1 * math.sin(a)) for a in t]
                    k.plate(out + arc[::-1], 1.3, -0.25)
    for s, a, b in ((1, (8.0, BY), (8.0, BY + 1.5)), (-1, (-8.0, BY + 1.5), (-8.0, BY))):
        with k.along(a, b) as L, k.use("wall"):
            k.wall(L, EAVE + 1.5, (), 0.2, 0, -1.5)


def middle(k):
    """Bowed middle: three doors, balcony, tall arched window between columns, gable with the name; two set-back side bays."""
    with k.along((-MW, MY), (MW, MY)) as L:
        c = L / 2
        doors = [rect(c + x, LAND, 1.7, 4.1, "door") for x in (-2.45, 0, 2.45)]
        with k.use("wall"):
            k.wall(L, GF + 1.5, doors, 0.5, 0, -1.5)
        big = arched(c, 8.05, 5.0, 7.75, n=k.seg(16, 8))
        with k.use("wall"):
            k.wall(L, 16.4 - GF, [big], 0.55, 0, GF)
        with k.use("trim"):
            for x in (-1.22, 1.22, -3.6, 3.6):
                k.box(0.42, 0.42, 4.1, c + x, -0.12, LAND)
            s8.block(k, c - 3.9, c + 3.9, LAND + 4.15, LAND + 4.6, 0.3)
            s8.frame(k, (big[0].intersection(s8.box_poly(0, 13.3, 99, 99)),), 0.75, 0.16)                         # voussoirs of the arch
            k.face([[-0.75, 0.02, 16.38], [L + 0.75, 0.02, 16.38], [c, 0.02, 20.3]])                                 # behind the slit between the gable field and its cornice
            # small temple front that stands in the big window
            with k.at(0, 0.42):
                for s in (-1, 1):
                    s8.block(k, c + s * 1.15 - 0.3, c + s * 1.15 + 0.3, 8.05, 12.3, 0.3)
                    s8.block(k, c + s * 2.2 - 0.12, c + s * 2.2 + 0.12, 8.05, 13.2, 0.2)
                s8.block(k, c - 2.5, c + 2.5, 12.3, 12.75, 0.3)
                s8.hood(k, c, 12.75, 3.5, "segment", 0.45, 0.2, 0.9)
    with k.at(0, MY):
        # gable
        with k.use("trim"):
            k.pediment(13.4, 3.9, 0.9, 16.4)
            s8.relief(k, [(-0.6, 20.05), (0.6, 20.05), (0.35, 20.62), (0, 20.8), (-0.35, 20.62)], 0.4)                # apex
            if k.lod == 0:
                with k.use("gold"), k.at(0, 0, 17.05):
                    for g in s8.letters("VÍGSZÍNHÁZ", 0.42):
                        s8.relief(k, g, 0.6)
            if k.lod < 2:
                with k.at(0, 0, 0):
                    s8.relief(k, [(-2.5, 16.6), (2.5, 16.6), (2.2, 17.8), (1.0, 18.4), (0.5, 19.2), (-0.5, 19.2), (-1.0, 18.4), (-2.2, 17.8)], 0.5)
                    for s in (-1, 1):                                                                              # children beside the shield
                        with k.at(s * 3.0, -0.35, 16.35, roll=s * 12), k.nocollide():
                            k.statue(1.6, "robe", 0, 0, 0, res=0.07, tris=260)
    ring = [(-SX, FY), (-8.6, -28.6), (-7.1, -30.2), (-MW, MY), (MW, MY), (7.1, -30.2), (8.6, -28.6), (SX, FY)]
    for a, b in (ring[0:2], ring[2:4], ring[4:6], ring[6:8]):                                                   # the side bays are concave: three pieces, the openings in the middle one
        with k.along(a, b) as L, k.use("wall"):
            k.wall(L, 16.4 + 1.5, (), 0.35, 0, -1.5)
    for a, b in (ring[1:3], ring[5:7]):
        with k.along(a, b) as L:
            c = L / 2
            d, w, u = arched(c, 0.75, 1.5, 4.2, "door", n=8), arched(c, 7.7, 1.45, 3.9, n=8), arched(c, 13.0, 0.95, 1.2, n=6)
            with k.use("wall"):
                k.wall(L, 16.4 + 1.5, [d, w, u], 0.35, 0, -1.5)
            with k.use("trim"):
                s8.frame(k, d, 0.3, 0.12); s8.frame(k, w, 0.22, 0.12); s8.frame(k, u, 0.2, 0.1)
                s8.hood(k, c, 11.95, 2.5, "segment", 0.5, 0.2, 0.55, consoles=0.7)
                s8.strip(k, 0.45, c, 4.8, 0.7, 0.35, ((0.4, 0), (1, 0.5), (1, 1)))
                s8.balusters(k, [(c - 1.1, -0.35), (c + 1.1, -0.35)], 0.95, 6.75, step=0.32, post=9, w=0.26, r=0.09, n=5)
    with k.use("plinth"):
        k.sweep([(0, 0), (0.12, 0), (0.12, 2.3), (0, 2.42)], [(-MW, MY)] + [(-4.4, MY)], z=-1.5); k.sweep([(0, 0), (0.12, 0), (0.12, 2.3), (0, 2.42)], [(4.4, MY), (MW, MY)], z=-1.5)
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.05), (0.2, 0.3), (0.55, 0.42), (0.62, 0.62), (0, 0.72)], ring, z=GF - 0.35)
        # balcony of the middle on consoles
        k.box(2 * MW, 1.5, 0.35, 0, MY - 0.75, GF + 0.02, bottom=True)
        for x in (-5.6, -3.9, 3.9, 5.6):
            with k.at(0, MY):
                s8.strip(k, 0.5, x, GF - 1.3, 1.3, 1.1, ((0.2, 0), (0.45, 0.4), (1, 0.85), (1, 1)))
        s8.balusters(k, [(-3.2, MY - 1.3), (3.2, MY - 1.3)], 1.0, GF + 0.37, step=0.33, post=9, w=0.28, r=0.1, n=5)
    # columns: pairs beside the window, single ones where the front curves back
    with k.use("trim"):
        for s in (-1, 1):
            k.box(2.6, 1.3, 1.15, s * 4.45, MY - 0.72, GF + 0.37); k.box(1.3, 1.3, 1.15 + 0.3, s * 5.95, MY - 0.15, GF + 0.07, bottom=True)
            for x, y in ((3.85, MY - 0.7), (4.95, MY - 0.7), (5.95, MY - 0.15)):
                s8.column(k, 7.0, 0.42, s * x, y, 8.1, cap=0.95, n=12)
            k.box(1.1, 1.1, 1.3, s * 9.2, -28.75, GF + 0.2)
            s8.column(k, 7.0, 0.42, s * 9.2, -28.75, 8.1, cap=0.95, n=12)
            # entablature over the pair, breaking forward
            k.box(2.9, 1.5, 1.0, s * 4.7, MY - 0.6, 15.1, bottom=True); k.box(3.3, 1.9, 0.32, s * 4.7, MY - 0.7, 16.1, bottom=True)
        k.sweep([(-0.3, 0), (0.1, 0), (0.1, 0.55), (0.2, 0.6), (0.24, 0.85), (0.8, 1.05), (0.95, 1.35), (-0.3, 1.45)], ring[:4], z=14.95); k.sweep([(-0.3, 0), (0.1, 0), (0.1, 0.55), (0.2, 0.6), (0.24, 0.85), (0.8, 1.05), (0.95, 1.35), (-0.3, 1.45)], ring[4:], z=14.95)
    with k.use("plain"):                                                                                        # low wall behind the cornice, concave like the front
        for part in (ring[:4], ring[4:]):
            k.sweep([(0.0, 0), (0.0, 1.5), (0.18, 1.55), (0.18, 1.75), (-0.5, 1.75), (-0.5, 0)], part, z=16.3)
    with k.use("iron"):
        for s in (-1, 1):
            s8.urn(k, 1.5, s * 10.1, -27.9, 18.0, 6)
            k.lathe([(0.45, 18.0), (0.25, 18.2), (0.45, 18.5), (0.2, 18.75), (0.36, 19.0), (0.0, 19.5)], 6, s * 10.1, -27.9)


def canopy(k):
    """Fan of iron and glass over the doors."""
    y0, z0, z1 = MY - 0.05, 5.55, 6.35
    n = k.seg(12, 6)
    t = np.linspace(0, math.pi, n + 1)
    rim = [(-3.95 * math.cos(a), y0 - 0.6 - 3.2 * math.sin(a) ** 0.75) for a in t]
    with k.use("pane"):
        for a, b in zip(rim[:-1], rim[1:]):
            m = lambda p: (p[0] * 0.55, y0)
            q = [[*m(a), z1], [*a, z0], [*b, z0], [*m(b), z1]]
            k.face(q); k.face([[x, y, z - 0.03] for x, y, z in q][::-1])
    if k.lod == 2:
        return
    with k.use("iron"):
        k.tube([(x, y, z0) for x, y in rim], 0.09, 5, caps=False)
        k.tube([(x, y, z0 + 0.42) for x, y in rim], 0.06, 4, caps=False)
        for x, y in rim[1:-1:1]:
            k.beam((x * 0.55, y0, z1 + 0.02), (x, y, z0 + 0.04), 0.06, 0.08, caps=False)
        for s in (-1, 1):
            k.tube([(s * 3.95, y0, 2.6), (s * 4.05, y0 - 0.25, 4.2), (s * 3.95, y0 - 0.7, 5.5)], 0.05, 5)
            k.tube([(s * 3.95, y0 - 0.05, 3.4), (s * 3.95, y0 - 0.55, 4.0), (s * 3.95, y0 - 0.3, 4.6), (s * 3.95, y0 - 0.05, 4.3)], 0.035, 4)
        if k.lod == 0:                                                                                          # palmettes on the rim
            for i, ((xa, ya), (xb, yb)) in enumerate(zip(rim[:-1], rim[1:])):
                with k.along((xa, ya), (xb, yb), z0) as L:
                    if L > 0.2:
                        s8.relief(k, [(L / 2 + 0.32 * math.cos(a), 0.5 + (0.5 if i % 2 else 0.36) * math.sin(a)) for a in np.linspace(0, math.pi, 6)], 0.05)
    with k.use("lace"):
        for a, b in zip(rim[:-1], rim[1:]):
            s8.sheet(k, [[*a, z0], [*b, z0], [*b, z0 + 0.42], [*a, z0 + 0.42]])
    for x in (-2.4, 0, 2.4):
        s8.lantern_hanging(k, x, y0 - 1.2, 5.7, 0.5, 0.7, power=6)


def steps(k):
    n = 6
    rise = (LAND - 0.13) / n
    for i in range(n):
        with k.use("plinth"):
            d = 0.36 * (n - i)
            k.box(9.0, 1.5 + d, rise * (i + 1) + 1.13, 0, MY - (1.5 + d) / 2, -1.0)
    with k.use("plinth"):
        for s in (-1, 1):
            k.box(1.5, 3.9, 1.0 + 0.75, s * 5.3, MY - 1.95, -1.0); k.box(1.3, 1.3, 0.9, s * 5.3, MY - 3.1, 0.75); k.box(1.45, 1.45, 0.14, s * 5.3, MY - 3.1, 1.6, bottom=True)
            k.box(1.6, 1.6, 4.6, s * 20.4, FY - 1.6, -1.0); k.box(1.1, 1.1, 0.9, s * 20.4, FY - 1.6, 3.6); k.box(1.3, 1.3, 0.14, s * 20.4, FY - 1.6, 4.5, bottom=True)
    for s in (-1, 1):
        s8.candelabrum(k, 4.5, 0, x=s * 5.3, y=MY - 3.1, z=1.74, power=9)
        s8.candelabrum(k, 2.6, 5, x=s * 20.4, y=FY - 1.6, z=4.6, power=10)
        # beds with low bushes on both sides of the steps
        with k.use("plinth"):
            k.prism(s8._rect((min(s * 6.6, s * 13.5), MY - 2.2, max(s * 6.6, s * 13.5), MY + 1.0) if s > 0 else (-13.5, MY - 2.2, -6.6, MY + 1.0)), -0.8, 0.42)
        if k.lod < 2:
            with k.use("green"), k.nocollide():
                for i in range(4):
                    k.sphere(0.75 - 0.1 * (i % 2), s * (7.6 + 1.7 * i), MY - 0.7 - 0.4 * (i % 2), 0.75, 7, 0.85)


def roofs(k):
    path = [(SX, FY), (W, FY), (W, BY), (8.0, BY), (8.0, BY + 1.5), (-8.0, BY + 1.5), (-8.0, BY), (-W, BY), (-W, FY), (-SX, FY)]
    with k.use("trim"):
        k.sweep([(0, 0), (0.1, 0.02), (0.1, 0.3), (0.2, 0.36), (0.55, 0.5), (0.7, 0.85), (0, 0.95)], path, z=EAVE - 0.02)
        s8.modillions(k, path, 1.1, 0.26, 0.42, 0.26, EAVE + 0.16)
        k.sweep([(0, 0), (0.1, 0.05), (0.14, 0.24), (0.36, 0.34), (0, 0.42)], path, z=GF - 0.2)
    with k.use("plinth"):
        k.sweep([(0, 0), (0.12, 0), (0.12, 2.6), (0, 2.72)], path, z=-1.5)
    z = EAVE + 0.9
    with k.use("roof"):
        for s in k.mirrored("x"):
            s8.mansard(k, (SX - 0.4, FY + 0.1, W - 0.1, -8.0), (SX + 2.4, -23.8, W - 3.2, -11.0), z, ROOF, 6, 0.85, top=True, ribs=True, rib_w=0.3, rib_mat="dome")
        s8.mansard(k, (-W + 0.1, -10.0, W - 0.1, BY - 0.1), (-W + 3.4, -6.4, W - 3.4, BY - 3.6), z, 18.2, 5, 0.75)
        k.prism(s8._rect((-SX + 0.2, -28.2, SX - 0.2, -9.0)), 15.6, 18.0, sides=True)
    with k.use("flat"):
        k.flat(s8._rect((-W + 3.4, -6.4, W - 3.4, BY - 3.6)), 18.2); k.flat(s8._rect((-8.0, BY - 0.4, 8.0, BY + 1.5)), EAVE + 0.85)
    with k.use("plain"):                                                                                        # stage house
        k.prism(s8._rect((-11.0, 2.0, 11.0, 20.0)), 17.0, 23.4, top=False)
        a, b, c, d = ((-7.4, -31.4, 18.0), (7.4, -31.4, 18.0), (8.4, -14.0, 20.3), (-8.4, -14.0, 20.3))            # walls under the sloping roof before the dome
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            k.face([[*p[:2], 16.4], [*q[:2], 16.4], q, p])
    with k.use("trim"):
        k.cornice(s8._rect((-11.0, 2.0, 11.0, 20.0)), 0.35, 0.4, z=23.2, closed=True, kind="simple")
    with k.use("flat"):
        k.flat(s8._rect((-11.2, 1.8, 11.2, 20.2)), 23.61)
    with k.use("roof"):
        k.face([[-7.4, -31.4, 18.0], [7.4, -31.4, 18.0], [8.4, -14.0, 20.3], [-8.4, -14.0, 20.3]])
        # saddle roof behind the gable
        for s in (-1, 1):
            p = [[s * 6.9, MY + 0.3, 16.5], [0, MY + 0.3, 20.4], [0, -24, 20.4], [s * 6.9, -24, 16.5]]
            k.face(p if s < 0 else p[::-1])
    # round windows on the long roofs
    if k.lod < 2:
        for s in k.mirrored("x"):
            for y in np.linspace(-4.5, 26, 7):
                with k.at(W - 1.0, float(y), 16.0, yaw=90):
                    with k.use("dome"):
                        k.box(1.2, 1.8, 1.2, 0, 0.9)
                        s8.relief(k, [(0.72 * math.cos(a), 0.7 + 0.8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.12)
                    with k.use("glass"):
                        k.face([[0.42 * math.cos(a), -0.14, 0.7 + 0.42 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 9)[:-1]])


def dome(k):
    with k.at(0, DY):
        with k.use("trim"):
            k.lathe([(DR + 0.25, 17.0), (DR + 0.25, 20.9), (DR + 0.6, 21.1), (DR + 0.65, 21.6), (DR + 0.1, 21.9)], 28, crease=30)
        with k.use("dome"):
            r = [(7.95, 21.8), (7.75, 22.4), (7.8, 24.2), (7.62, 25.6), (7.0, 26.9), (5.9, 28.0), (4.3, 28.8), (3.6, 29.0)]
            k.lathe(r if k.lod < 2 else r[::2] + r[-1:], 32, crease=60)
            k.lathe([(3.5, 28.9), (4.05, 29.3), (4.15, 29.9), (3.75, 30.4), (3.9, 30.8), (3.5, 31.0), (1.4, 31.7), (0.5, 32.3)], 20, crease=40)
        with k.use("iron"):
            k.lathe([(0.55, 32.2), (0.3, 32.5), (0.62, 33.0), (0.7, 33.5), (0.3, 33.8), (0.42, 34.1), (0.0, 34.8)], 8, crease=50)
            if k.lod < 2:
                for a in k.ring(16, 7.75, 0):                                                                    # ribs
                    k.tube([(0, 0.02, 22.4), (0, -0.05, 24.2), (0, 0.13, 25.6), (0, 0.75, 26.9), (0, 1.85, 28.0), (0, 3.45, 28.85)], 0.1, 4, caps=False)
                for a in k.ring(8, 4.1, 22.5):
                    s8.relief(k, [(-0.5, 29.0), (0.5, 29.0), (0.62, 29.8), (0.35, 30.9), (-0.35, 30.9), (-0.62, 29.8)], 0.35)


def build(k):
    materials(k)
    for x in (-17, -9, 9, 17):
        k.flood(x, -41, 0.5, 170)
    k.flood(-4, -40, 1.0, 150); k.flood(4, -40, 1.0, 150)
    for s in k.mirrored("x"):
        wing_front(k)
        long_side(k)
    back(k)
    middle(k)
    canopy(k)
    steps(k)
    roofs(k)
    dome(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("vigszinhaz", build, e=E, n=N, front=FRONT, replaces=["w24054231"], rays=(56, 32, 24), info={"name": "Vígszínház", "name_en": "Comedy Theatre", "year": 1896, "architect": "Fellner and Helmer"})
