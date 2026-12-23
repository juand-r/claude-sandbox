"""Hungarian National Museum, Budapest (Mihaly Pollack, 1837-1847), with its great stairs and the Janos Arany monument (Alajos Strobl, 1893).

Looked up: front 109.9 m, depth 87.2 m, portico 37.1 m wide and 15.5 m deep (OpenStreetMap); eight Corinthian columns in front (all sources).
Measured: photograph 06 gives the heights as multiples of the distance between two columns; the outline makes that distance 4.95 m. Column with base and capital 15.2 m (ten times its lower diameter of 1.5 m,
as the order asks for), entablature 3.1 m, gable 3.7 m, floor of the portico 4.1 m above the ground (26 steps). Top of the gable: 26.6 m. The reference file estimates 29.2 m from photograph 03; with
that the columns would be 11.6 diameters high and the front 42 m wide, which does not agree with the map.
Wings: main cornice 18.2 m, basement course 4.4 m, two storeys of windows (photographs 05 and 06).
Guessed: courtyards, back front (plain, with the same storeys), pilasters of the flanks (photograph 08 shows fluted ones over the gate of the south side).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
import shared_g9 as g9  # noqa: E402
from kit import rect  # noqa: E402
from kit.kit import preview  # noqa: E402

E, N, FRONT, GROUND = 1709.49, -747.22, 260.0, 104.6
CX, PITCH = 0.35, 4.95
FLOOR, CAP = 4.1, 19.3                         # floor of the portico, top of the capitals
R = 0.74                                       # lower radius of a column
YC = -42.45                                    # axes of the front columns
YW = -28.1                                     # front wall of the wings and back wall of the portico
EAVE = 18.2                                    # top of the cornice of the wings
OUT = [(-55, YW), (55, YW), (55, 43.6), (-55, 43.6)]
YARDS = [(-36.3, -8.4, -9.4, 25.2), (10.8, -9.1, 37.4, 25.3)]
STEPS, RISE, RUN = 26, FLOOR / 26, 0.36


def materials(k):
    k.material("wall", "#d6cfbd", pattern="none", vary=0.07)
    k.material("ashlar", "#cbc3b2", pattern="ashlar", size=(1.25, 0.62), line=0.012, vary=0.05)
    k.material("trim", "#dcd6c8", vary=0.07)
    k.material("fluted", "#dcd6c8", vary=0.06)
    k.material("panel", "#c8bda2", vary=0.06)
    k.material("steps", "#a39a8b", pattern="ashlar", size=(1.9, 4.0), line=0.01, vary=0.16)
    k.material("granite", "#b3a995", pattern="ashlar", size=(1.5, 0.62), line=0.014, vary=0.13)
    k.material("floor", "#a8a090", pattern="paving", size=(0.8, 0.8), line=0.01, vary=0.09)
    k.material("glass", "#262d33", rough=0.12, kind="window", pattern="panes", size=(0.62, 0.85), color2="#cfccc2", line=0.07, lit=0.35)
    k.material("door", "#4a2a1c", rough=0.55, pattern="none", vary=0.08)
    k.material("gate", "#2c4a3a", rough=0.6, vary=0.06)
    k.material("roof", "#6f7a76", rough=0.65, metal=0.15, pattern="seams", size=(0.62, 2.2), vary=0.09)
    k.material("bronze", "#46685a", rough=0.6, metal=0.45, vary=0.16)
    k.material("gold", "#b8923c", rough=0.4, metal=0.7)
    k.material("iron", "#25282a", rough=0.6, metal=0.4)
    s.upright_bars(k, "bars")
    k.material("lamp", "#ffe6b8", kind="light", lit=0.8)
    k.material("red", "#9b3a34", rough=0.7)
    k.material("white", "#d9d7cf", rough=0.7)
    k.material("green", "#3e6a4c", rough=0.7)


# ---- portico -----------------------------------------------------------------------------------------------------------------------------

ENT = 3.1                                      # height of the entablature


def entablature(k, path, z, closed=False, out=0.95, near=True):
    """Architrave with two bands, frieze, dentils, blocks and cornice; the path is the face of the architrave, outside on the right."""
    if k.lod == 2:
        with k.use("trim"):
            k.sweep([(0, 0), (0, ENT * 0.8), (out, ENT * 0.86), (out, ENT), (0, ENT)], path, closed=closed, z=z, caps=False)
        return
    with k.use("trim"):
        k.sweep([(0, 0), (0, 0.42), (0.06, 0.44), (0.06, 0.92), (0.16, 0.98), (0.16, 1.08), (0.02, 1.12), (0.02, 2.05), (0.12, 2.1), (0.12, 2.18), (0.14, 2.42), (0.14, 2.62), (out - 0.06, 2.66), (out - 0.06, 2.86), (out, 2.92), (out + 0.04, 3.1), (0, 3.12)],
                path, closed=closed, z=z, caps=False)
        P = [*path, path[0]] if closed else path
        for a, b in zip(P[:-1], P[1:]):
            with k.along(a, b, z) as L:
                if k.lod:
                    continue
                m = round((L + 0.6) / 0.62)
                for i in range(m):                                       # blocks
                    x = -0.3 + (L + 0.6) * (i + 0.5) / m
                    s.ledge(k, x - 0.13, x + 0.13, 2.42, 0.24, out - 0.16, y=-0.14 + 0.0)
                m = round(L / 0.3)
                for i in range(m):                                       # dentils: front and underside
                    x = L * (i + 0.5) / m
                    s.ledge(k, x - 0.08, x + 0.08, 2.18, 0.2, 0.14, y=-0.12, ends=False)


def columns(k):
    xs = [CX + PITCH * (i - 3.5) for i in range(8)]
    h = CAP - FLOOR
    spots = [(x, YC) for x in xs] + [(xs[0], YC + PITCH), (xs[-1], YC + PITCH)]
    for x, y in spots:
        if k.lod == 2:
            with k.use("fluted"):
                k.lathe([(R, FLOOR), (R * 0.85, CAP)], 5, x, y)
        elif k.lod == 1:
            with k.use("fluted"):
                k.lathe([(R * 1.4, FLOOR), (R * 1.4, FLOOR + 0.4), (R, FLOOR + 0.8), (R * 0.86, CAP - 1.7), (R * 1.35, CAP - 0.2), (R * 1.35, CAP)], 12, x, y, crease=40)
        else:
            with k.use("fluted"):
                g9.column(k, h, R, x, y, FLOOR, flutes=20, leaves=8, taper=0.85, fine=False)


def portico(k):
    x0, x1 = CX - PITCH * 3.5 - R * 0.95, CX + PITCH * 3.5 + R * 0.95    # face of the architrave
    y0 = YC - R * 0.95
    columns(k)
    # architrave: outer face with the whole entablature, inner face and coffered ceiling
    entablature(k, [(x0, YW), (x0, y0), (x1, y0), (x1, YW)], CAP)
    if k.lod < 2:
        with k.use("trim"):
            t = 1.35
            inner = [(x0 + t, YW), (x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, YW)]
            for a, b in zip(inner[1:], inner[:-1]):
                with k.along(a, b) as L:
                    s.plane(k, s.box(0, CAP, L, CAP + 1.3), 0)
            ring = Polygon([(x0, YW), (x0, y0), (x1, y0), (x1, YW)]).difference(Polygon([(x0 + t, YW + 1), (x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, YW + 1)]))
            k.flat(ring, CAP, up=False)
        with k.use("panel"):
            k.flat(inner, CAP + 1.3, up=False)
        with k.use("trim"):                                              # beams from the columns to the wall
            for i in range(1, 7):
                x = CX + PITCH * (i - 3.5)
                k.box(1.1, YW - y0 - t, 0.7, x, (YW + y0 + t) / 2, CAP + 0.62, bottom=True, top=False)
    # gable
    zc = CAP + ENT
    half, rise, out = (x1 - x0) / 2 + 0.99, 3.75, 0.99
    with k.at(CX, y0):
        with k.use("roof"):
            for sx in k.mirrored("x"):
                k.face([[0, -out, zc + rise + 0.5], [half, -out, zc + 0.5], [half, 24.0, zc + 0.5], [0, 24.0, zc + rise + 0.5]][::-1])
        with k.use("panel"):
            s.plane(k, Polygon([(-half + 1.2, zc), (half - 1.2, zc), (0, zc + rise * (1 - 1.2 / half))]), 0.0 if k.lod == 2 else 0.35)
        with k.use("trim"):
            for sx in k.mirrored("x"):
                n = np.array([-rise, half]) / math.hypot(rise, half)     # across the slope, in x, z
                prof = [(-0.35, 0.0), (out - 0.32, 0.03), (out - 0.32, 0.18), (out - 0.08, 0.24), (out, 0.5), (out, 0.56)] if k.lod < 2 else [(out, 0.0), (out, 0.56)]
                a, b = np.array([half, zc]), np.array([0, zc + rise])
                for (o0, u0), (o1, u1) in zip(prof[:-1], prof[1:]):
                    pa, pb = a + [0, u0 - (0 if u0 else 0)], b + [0, u0]
                    qa, qb = a + [0, u1], b + [0, u1]
                    k.face([[pb[0], -o0, pb[1]], [pa[0], -o0, pa[1]], [qa[0], -o1, qa[1]], [qb[0], -o1, qb[1]]])
                if k.lod == 0:
                    for i in range(28):
                        t = (i + 0.7) / 28.5
                        x, z = half * (1 - t), zc + rise * t
                        with k.at(x, 0, z):
                            s.ledge(k, -0.12, 0.12, -0.2, 0.24, out - 0.36, y=0.3)
                with k.use("trim"):
                    k.face([[half, -out, zc], [half, 24, zc], [half, 24, zc + 0.56], [half, -out, zc + 0.56]])
        if k.lod < 2:
            gable_group(k, zc + 0.05)
    # floor, back wall with its panels, side walls below the floor
    with k.use("floor"):
        k.flat([(x0 - 0.45, y0 - 0.5), (x1 + 0.45, y0 - 0.5), (x1 + 0.45, YW), (x0 - 0.45, YW)], FLOOR)
    with k.use("granite"):
        for a, b in (((x0 - 0.45, YW), (x0 - 0.45, y0 - 0.5)), ((x1 + 0.45, y0 - 0.5), (x1 + 0.45, YW))):
            with k.along(a, b) as L:
                s.plane(k, s.box(0, -1.5, L, FLOOR), 0)
    with k.at(CX, YW):
        w, top = PITCH * 3.5 + 1.0, CAP + 1.3
        niches = [(x, 6.0, 2.0, 5.4) for x in (-14.4, -10.2, -6.0, 6.0, 10.2, 14.4)]
        ops = [(s.box(x - a / 2, z, x + a / 2, z + h), "blind") for x, z, a, h in niches] + [rect(0, FLOOR, 2.9, 6.9, "door")]
        with k.use("wall"):
            if k.lod == 2:
                s.plane(k, s.box(-w, FLOOR, w, top))
            else:
                k.wall(2 * w, top - FLOOR, ops, depth=0.45, x=-w, z=FLOOR, door="door")
        if k.lod < 2:
            with k.use("trim"):
                s.ledge(k, -w, w, 12.9, 0.22, 0.12)
                s.ledge(k, -w, w, 5.5, 0.2, 0.1)
                s.relief(k, s.box(-2.15, FLOOR, 2.15, 11.8).difference(s.box(-1.45, FLOOR, 1.45, 11.0)), 0.16)
                s.ledge(k, -2.6, 2.6, 11.95, 0.34, 0.55)
                for sx in (-1, 1):
                    s.ledge(k, sx * 2.3 - 0.17, sx * 2.3 + 0.17, 11.0, 0.95, 0.3)
            with k.use("panel"):
                for x, a in ((-12.3, 6.2), (-4.4, 5.6), (4.4, 5.6), (12.3, 6.2)):
                    if k.lod == 0:
                        s.relief(k, s.box(x - a / 2, 14.2, x + a / 2, 17.2), 0.05)
            with k.use("iron"):
                s.plane(k, s.box(-1.45, 9.2, 1.45, 11.0), 0.3)
            with k.use("door"):
                if k.lod == 0:
                    for sx in (-0.72, 0.72):
                        for z, h in ((4.5, 1.3), (6.1, 1.3), (7.7, 1.2)):
                            s.relief(k, s.box(sx - 0.5, z, sx + 0.5, z + h), 0.06, y=0.45)
            for sx in (-1, 1):                                           # fluted pilasters where the row of columns meets the wall
                with k.use("trim"):
                    pilaster(k, sx * PITCH * 3.5, FLOOR, CAP, 1.3, 0.35)
            # allegorical statues in the two niches beside the door (photograph 02)
            for x in (-6.0, 6.0):
                with k.use("panel"):
                    k.box(1.3, 0.5, 0.5, x, 0.1, 6.0)
                    if k.lod == 0:
                        k.statue(3.3, "robe", x, 0.12, 6.5, tris=700)


def pilaster(k, x, z0, z1, w, d):
    """Fluted flat pillar with a leaf capital on a wall."""
    if k.lod == 2:
        return
    s.g8.pilaster(k, w, d, z1 - z0, x, z0, cap=w * 1.25)
    if k.lod == 0:
        for i in range(6):                                               # ridges between the flutes
            q = x - w / 2 + w * (i + 0.5) / 6
            s.relief(k, s.box(q - w / 20, z0 + 0.8, q + w / 20, z1 - w * 1.35), 0.05, y=-d)


def gable_group(k, z):
    """Pannonia on her throne between Science, Art, History and the river gods Danube and Drava (Raffaello Monti, 1846)."""
    if k.lod:
        with k.use("trim"):
            s.plane(k, Polygon([(-9, z), (9, z), (6, z + 1.2), (1.2, z + 2.6), (0, z + 3.0), (-1.2, z + 2.6), (-6, z + 1.2)]), 0.1)
        return
    with k.use("trim"), k.nocollide():
        k.box(19.6, 0.6, 0.22, 0, 0.05, z)
        z += 0.22
        k.box(1.5, 0.4, 1.5, 0, 0.25, z)
        with k.at(0, -0.05, z + 0.35):                                   # Pannonia, arms spread
            k.blobs([(0, 0.05, 2.36, 0.17, 0.19, 0.22), (0, 0.12, 2.42, 0.24, 0.12, 0.3), (0, 0.05, 1.75, 0.32, 0.22, 0.4), (0, 0.0, 1.15, 0.36, 0.28, 0.3), ("cap", -0.18, -0.1, 1.1, -0.22, -0.42, 0.9, 0.2, 0.18), ("cap", 0.18, -0.1, 1.1, 0.22, -0.42, 0.9, 0.2, 0.18),
                     ("cap", -0.22, -0.42, 0.9, -0.24, -0.38, -0.2, 0.2, 0.28), ("cap", 0.22, -0.42, 0.9, 0.24, -0.38, -0.2, 0.2, 0.28), ("cap", -0.3, 0.02, 2.0, -0.85, -0.1, 1.95, 0.11, 0.09), ("cap", -0.85, -0.1, 1.95, -1.35, -0.25, 2.1, 0.09, 0.07),
                     ("cap", 0.3, 0.02, 2.0, 0.85, -0.1, 1.95, 0.11, 0.09), ("cap", 0.85, -0.1, 1.95, 1.35, -0.25, 2.1, 0.09, 0.07), ("cap", -0.4, 0.1, 1.8, -0.6, 0.1, 0.4, 0.14, 0.22), ("cap", 0.4, 0.1, 1.8, 0.6, 0.1, 0.4, 0.14, 0.22)], 0.07, tris=1300)
        def sitting(x, side, k_=1.0, lean=0.0):
            """Half lying figure whose legs point away from the middle (side = -1: to the left)."""
            q = side
            with k.at(x, 0.0, z, scale=k_):
                k.blobs([(0, 0, 1.52, 0.14, 0.16, 0.19), (0.0, 0, 1.0, 0.27, 0.2, 0.36), (q * 0.1, 0, 0.5, 0.33, 0.24, 0.32), ("cap", q * 0.15, -0.12, 0.45, q * 0.85, -0.22, 0.75 - lean, 0.2, 0.15), ("cap", q * 0.85, -0.22, 0.75 - lean, q * 1.45, -0.15, 0.12, 0.15, 0.09),
                         ("cap", q * 0.15, 0.05, 0.35, q * 1.0, 0.0, 0.3, 0.2, 0.15), ("cap", q * 1.0, 0.0, 0.3, q * 1.8, 0.0, 0.12, 0.15, 0.09), ("cap", -q * 0.25, 0, 1.2, -q * 0.55, -0.1, 0.85, 0.09, 0.08), ("cap", -q * 0.55, -0.1, 0.85, -q * 0.6, -0.15, 0.35, 0.08, 0.07),
                         ("cap", q * 0.25, -0.05, 1.2, q * 0.55, -0.2, 1.05, 0.09, 0.08), ("cap", q * 0.55, -0.2, 1.05, q * 0.75, -0.3, 1.45, 0.07, 0.06)], 0.07, tris=750)
        def lying(x, side, k_=1.0):
            q = side
            with k.at(x, 0.0, z, scale=k_):
                k.blobs([(0, 0, 1.02, 0.14, 0.16, 0.18), (0, 0, 1.15, 0.17, 0.17, 0.1), (q * 0.25, 0, 0.62, 0.34, 0.22, 0.27), (q * 0.75, 0, 0.36, 0.34, 0.24, 0.24), ("cap", q * 0.9, -0.08, 0.34, q * 1.6, -0.12, 0.42, 0.2, 0.15), ("cap", q * 1.6, -0.12, 0.42, q * 2.3, -0.08, 0.12, 0.14, 0.09),
                         ("cap", q * 0.9, 0.08, 0.28, q * 2.4, 0.06, 0.14, 0.18, 0.1), ("cap", -q * 0.05, -0.05, 0.75, -q * 0.35, -0.2, 0.4, 0.1, 0.08), ("cap", -q * 0.35, -0.2, 0.4, -q * 0.1, -0.35, 0.15, 0.08, 0.07), ("cap", q * 0.3, -0.1, 0.8, q * 0.8, -0.25, 0.75, 0.09, 0.07)], 0.07, tris=750)
        sitting(-2.55, -1, 1.18); sitting(2.55, 1, 1.18, 0.1)
        sitting(-4.75, -1, 1.12); sitting(4.7, 1, 1.12)
        lying(-7.0, -1, 1.12); lying(7.0, 1, 1.15)
        for x, h in ((-1.55, 1.2), (1.6, 1.1), (-9.6, 0.7), (9.7, 0.65)):
            k.box(0.5, 0.3, h, x, 0.1, z)


# ---- the great stairs --------------------------------------------------------------------------------------------------------------------

def stairs(k):
    """26 steps in two flights over the whole width of the portico between two stone cheeks whose tops are level with the floor (photographs 01, 05, 06)."""
    x0, x1 = CX - PITCH * 3.5 - R * 0.95 - 0.45, CX + PITCH * 3.5 + R * 0.95 + 0.45
    y0 = YC - R * 0.95 - 0.5
    upper, lower, landing = 11, 15, 1.7
    foot = y0 - upper * RUN - landing - (lower - 1) * RUN
    cx, w = (x0 + x1) / 2, x1 - x0
    if k.lod == 2:
        with k.use("steps"):
            k.face([[x0, foot, 0], [x1, foot, 0], [x1, y0, FLOOR], [x0, y0, FLOOR]])
        with k.use("granite"):
            for x in (x0 - 0.9, x1 + 0.9):
                k.box(1.8, y0 - foot, FLOOR + 0.35, x, (y0 + foot) / 2)
        return foot
    with k.use("steps"):
        def flight(n, y, z, ww, first=0):
            for i in range(n):
                a, b, zz = y + i * RUN, y + (i + 1) * RUN, z + i * RISE
                q = ww + (1.6 if first and i < first else 0)             # the lowest steps run past the cheeks
                k.face([[cx - q / 2, a, zz], [cx + q / 2, a, zz], [cx + q / 2, a, zz + RISE], [cx - q / 2, a, zz + RISE]])
                k.face([[cx - q / 2, a, zz + RISE], [cx + q / 2, a, zz + RISE], [cx + q / 2, b, zz + RISE], [cx - q / 2, b, zz + RISE]])
        flight(lower - 1, foot, 0, w)
        ya = foot + (lower - 1) * RUN
        k.face([[x0, ya, (lower - 1) * RISE], [x1, ya, (lower - 1) * RISE], [x1, ya, lower * RISE], [x0, ya, lower * RISE]])
        k.face([[x0, ya, lower * RISE], [x1, ya, lower * RISE], [x1, ya + landing, lower * RISE], [x0, ya + landing, lower * RISE]])
        flight(upper - 1, ya + landing, lower * RISE, w)
        k.face([[x0, y0, FLOOR - RISE], [x1, y0, FLOOR - RISE], [x1, y0, FLOOR], [x0, y0, FLOOR]])
        yb = ya + landing + (upper - 1) * RUN
        if yb < y0 - 1e-3:
            k.face([[x0, yb, FLOOR - RISE], [x1, yb, FLOOR - RISE], [x1, y0, FLOOR - RISE], [x0, y0, FLOOR - RISE]])
        # five short steps beside the piers at the foot (photograph 01, on the right)
        for sx in (-1, 1):
            for i in range(3):
                d = 2.9 + 0.36 * (2 - i)
                k.box(1.85 + 0.36 * (2 - i), d, RISE * (i + 1) + 1.0, (x0 - 0.92 - 0.18 * (2 - i)) if sx < 0 else (x1 + 0.92 + 0.18 * (2 - i)), foot + 0.9 - 0.18 * (2 - i), -1.0)
    for sx, x in ((-1, x0 - 0.8), (1, x1 + 0.8)):
        with k.use("granite"):
            L = y0 - foot - 0.9 + 15.5 * 0
            k.box(1.6, L, FLOOR + 0.02 + 1.5, x, foot + 0.9 + L / 2, -1.5, top=False)
            k.box(1.9, 2.5, FLOOR + 0.3 + 1.5, x, foot + 1.9, -1.5, top=False)
        with k.use("trim"):
            k.box(1.85, L + 0.1, 0.28, x, foot + 0.9 + L / 2, FLOOR + 0.02, bottom=True)
            k.box(2.15, 2.75, 0.3, x, foot + 1.9, FLOOR + 0.3, bottom=True)
        if k.lod == 0:
            with k.use("bronze"):
                s.plane(k, s.box(x - 0.45, 2.2, x + 0.45, 3.0), foot + 0.62)
    return foot


# ---- wings -------------------------------------------------------------------------------------------------------------------------------

def wing_wall(k, L, n, flutes=False, skip=(), detail=True, gate=None):
    """Basement of smooth ashlar with small windows, two storeys of windows with straight cornices, main cornice; x from 0 to L, n axes."""
    if k.lod == 2:
        with k.use("wall"):
            s.plane(k, s.box(0, 4.4, L, EAVE), 0)
        with k.use("ashlar"):
            s.plane(k, s.box(0, -1.5, L, 4.4), 0)
        with k.use("glass"):
            for z0, z1 in ((5.3, 8.1), (10.7, 13.5)):
                for i in range(n):
                    x = L * (i + 0.5) / n
                    s.plane(k, s.box(x - 0.8, z0, x + 0.8, z1), -0.05)
        return
    xs = [L * (i + 0.5) / n for i in range(n) if i not in skip]
    small = [rect(x, 1.35, 1.25, 1.5) for x in xs if gate is None or abs(x - gate) > 1.2]
    with k.use("ashlar"):
        s.wall(k, L, 5.9, small + ([rect(gate, 0.0, 2.9, 3.7, "door")] if gate is not None else []), depth=0.35, z=-1.5, door="gate")
    ops = [rect(x, z, 1.55, 2.85) for x in xs for z in (5.75, 10.9)]
    with k.use("wall"):
        s.wall(k, L, EAVE - 4.4 - 0.8, ops, depth=0.28 if detail else 0.15, z=4.4)
    if not detail:
        return
    with k.use("trim"):
        s.ledge(k, 0, L, 4.3, 0.3, 0.22, ends=False)
        if k.lod == 0:
            s.ledge(k, 0, L, 4.75, 0.16, 0.12, ends=False)
            s.ledge(k, 0, L, 0.6, 0.12, 0.1, ends=False)
        s.ledge(k, 0, L, 9.9, 0.2, 0.12, ends=False)
        for x in xs:
            for z in (5.75, 10.9):
                if k.lod == 0:
                    s.relief(k, s.box(x - 1.0, z, x + 1.0, z + 3.07).difference(s.box(x - 0.775, z, x + 0.775, z + 2.85)), 0.07)
                    s.ledge(k, x - 1.0, x + 1.0, z - 0.16, 0.16, 0.16)
                s.ledge(k, x - 1.15, x + 1.15, z + 3.32, 0.24, 0.32)
        if flutes:
            for i in range(n + 1):
                x = min(max(L * i / n, 0.6), L - 0.6)
                pilaster(k, x, 4.7, EAVE - 1.5, 1.0, 0.22)


def cornice(k, path, closed=False):
    with k.use("trim"):
        if k.lod == 2:
            return k.sweep([(0, 0), (0.6, 0.4), (0.6, 0.8), (0, 0.85)], path, closed=closed, z=EAVE - 0.8, caps=False)
        k.sweep([(0, -0.7), (0.08, -0.68), (0.08, -0.5), (0.02, -0.46), (0.02, 0.0), (0.1, 0.05), (0.12, 0.3), (0.6, 0.36), (0.62, 0.56), (0.72, 0.8), (0, 0.84)], path, closed=closed, z=EAVE - 0.8, caps=False)
        if k.lod == 0:
            P = [*path, path[0]] if closed else path
            for a, b in zip(P[:-1], P[1:]):
                with k.along(a, b, EAVE - 0.8) as L:
                    m = round(L / 0.85)
                    for i in range(m):
                        x = L * (i + 0.5) / m
                        s.ledge(k, x - 0.13, x + 0.13, 0.12, 0.22, 0.44, y=-0.08)


def wings(k):
    x0, x1, y0, y1 = -55.0, 55.0, YW, 43.6
    p0, p1 = CX - PITCH * 3.5 - 1.0, CX + PITCH * 3.5 + 1.0
    with k.along((x0, y0), (p0, y0)) as L:
        wing_wall(k, L, 7)
    with k.along((p1, y0), (x1, y0)) as L:
        wing_wall(k, L, 7)
    with k.use("wall"):                                                  # the block behind the portico stands above the wings
        for a, b in (((p0, y0 + 9.8), (p0, y0)), ((p1, y0), (p1, y0 + 9.8)), ((p1, y0 + 9.8), (p0, y0 + 9.8))):
            with k.along(a, b) as L:
                s.plane(k, s.box(0, EAVE - 0.9, L, CAP + ENT), 0)
    entablature(k, [(p0, y0 + 9.8), (p0, y0)], CAP) if k.lod < 2 else None
    entablature(k, [(p1, y0), (p1, y0 + 9.8)], CAP) if k.lod < 2 else None
    for a, b, n in (((x1, y0), (x1, y1), 15), ((x0, y1), (x0, y0), 15)):
        with k.along(a, b) as L:
            wing_wall(k, L, n, flutes=k.lod < 2, gate=L / 2)
            if k.lod < 2:
                for sx in (-1, 1):                                       # lanterns beside the gate (photograph 08)
                    wall_lamp(k, L / 2 + sx * 2.4, 2.4)
    with k.along((x1, y1), (x0, y1)) as L:
        wing_wall(k, L, 23, flutes=False, gate=L / 2)
    cornice(k, [(p1, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), (p0, y0)])
    # courtyards
    for a, b, c, d in YARDS:
        ring = [(a, b), (a, d), (c, d), (c, b)]                           # clockwise: the outside of the walls looks into the yard
        for p, q in zip(ring, ring[1:] + ring[:1]):
            with k.along(p, q) as L:
                wing_wall(k, L, max(3, round(L / 4.8)), detail=False)
        with k.use("trim"):
            k.sweep([(0, 0), (0.4, 0.3), (0.4, 0.7), (0, 0.8)], ring, closed=True, z=EAVE - 0.8)
        with k.use("floor"):
            k.flat(ring[::-1], 0.03)
    roofs(k)


def roofs(k):
    """Low hipped roofs over the four wings and the middle block; the ridge runs in the middle of each wing."""
    with k.use("roof"):
        x0, x1, y0, y1, z, h = -55.6, 55.6, YW - 0.6, 44.2, EAVE, 3.0
        (a0, b0, a1, b1), (c0, d0, c1, d1) = YARDS
        L0, R0 = (x0 + a0) / 2, (x1 + c1) / 2                             # ridges of the side wings
        F0, B0 = (y0 + b0) / 2, (y1 + b1) / 2                             # front and back
        M = (a1 + c0) / 2
        o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        r = [(L0, F0), (R0, F0), (R0, B0), (L0, B0)]
        for i in range(4):
            j = (i + 1) % 4
            k.face([[*o[i], z], [*o[j], z], [*r[j], z + h], [*r[i], z + h]])
        # inner slopes to the yards
        for (a, b, c, d), left in ((YARDS[0], True), (YARDS[1], False)):
            rl, rr = (L0, M) if left else (M, R0)
            q = [(a, b), (c, b), (c, d), (a, d)]
            t = [(rl, F0), (rr, F0), (rr, B0), (rl, B0)]
            for i in range(4):
                j = (i + 1) % 4
                k.face([[*t[i], z + h], [*t[j], z + h], [*q[j], z], [*q[i], z]])
        if k.lod < 2:
            for x in np.arange(-45, 50, 15.0):                           # chimneys
                with k.use("wall"):
                    k.box(1.2, 0.8, 2.2, float(x), B0 + 1.5, z + h - 1.2)
        # the rotunda behind the portico and the hall over the middle: flat glazed lantern
        k.lathe([(8.2, z), (8.2, z + h + 1.0), (7.6, z + h + 1.2), (4.0, z + h + 2.8), (0, z + h + 3.3)], 28, M, -13.0)


def wall_lamp(k, x, z):
    """Six-sided green lantern on a bracket."""
    with k.use("iron"):
        k.beam((x, 0, z + 0.05), (x, -0.45, z + 0.3), 0.05)
        k.lathe([(0.03, z + 0.3), (0.12, z + 0.42), (0.12, z + 0.44)], 6, x, -0.45)
        k.lathe([(0.24, z + 0.95), (0.1, z + 1.15), (0.0, z + 1.4)], 6, x, -0.45)
    with k.use("lamp"):
        k.lathe([(0.12, z + 0.44), (0.2, z + 0.95)], 6, x, -0.45)
    k.lamp(x, -0.6, z + 0.7, 5)


# ---- square before the museum ------------------------------------------------------------------------------------------------------------

def arany(k, x, y, yaw=0.0):
    """Monument of the poet Janos Arany: bronze figure sitting on a limestone block, Toldi and Piroska at its foot, an eagle on the front."""
    with k.at(x, y, 0, yaw=yaw):
        if k.lod == 2:
            with k.use("granite"):
                k.box(4.2, 3.4, 1.2); k.box(2.4, 2.2, 4.0)
            with k.use("bronze"):
                k.lathe([(0.9, 4.0), (0.9, 5.4), (0, 6.7)], 5)
            return
        with k.use("granite"):
            for w, d, z0, z1 in ((9.4, 8.2, -1.0, 0.16), (8.0, 6.8, 0.16, 0.46)):
                k.box(w, d, z1 - z0, 0, 0, z0)
            k.box(5.8, 3.9, 0.12, 0, 0, 0.46); k.box(5.5, 3.6, 0.62, 0, 0, 0.58); k.box(5.8, 3.9, 0.14, 0, 0, 1.2, bottom=True)
            k.box(3.1, 2.8, 0.85, 0, 0, 1.34); k.box(3.3, 3.0, 0.14, 0, 0, 2.19, bottom=True)
        with k.use("trim"):
            c = [(-1.18, -1.05), (1.18, -1.05), (1.18, 1.05), (-1.18, 1.05)]
            k.frustum(c, 2.3, 0.9, 2.33)
            k.box(2.45, 2.2, 0.16, 0, 0, 4.63, bottom=True); k.box(2.75, 2.5, 0.2, 0, 0, 4.79, bottom=True)
        if k.lod == 0:
            with k.use("gold"), k.nocollide():
                for shp in s.g8.letters("ARANY", 0.3):
                    s.plane(k, shapely.affinity.translate(shp, 0, 3.75), -1.02)
        with k.use("bronze"):
            q = lambda t: max(120, t)
            k.box(0.9, 0.7, 1.0, 0, 0.25, 4.99)
            k.statue(3.1, "seated", 0, 0.05, 5.0, tris=2600)
            k.blobs([("cap", -0.3, 0.1, 6.9, -0.45, 0.25, 5.2, 0.26, 0.36), ("cap", 0.3, 0.1, 6.9, 0.45, 0.25, 5.2, 0.26, 0.36), (0, 0.15, 6.2, 0.5, 0.35, 0.8)], 0.09, tris=600)       # coat
            for sx, pose in ((-1, "seated"), (1, "seated")):
                k.box(0.9, 0.9, 0.95, sx * 1.95, -0.1, 1.34)
                k.statue(2.45, pose, sx * 1.95, -0.25, 1.75, yaw=sx * 38, tris=1500)
            k.blobs([("cap", -1.95, -0.3, 2.3, -2.2, -0.9, 1.4, 0.3, 0.42)], 0.09, tris=300)
            k.eagle(2.5, 0, -1.65, 1.36, tris=1100)


def flag(k, x, y, eu):
    """Flagpole with a slanting spiral of red, white and green, and a flag."""
    with k.at(x, y):
        for i in range(24 if k.lod == 0 else 6):
            n = 24 if k.lod == 0 else 6
            with k.use(("red", "white", "green")[i % 3]):
                k.lathe([(0.075, 0.9 + 7.0 * i / n), (0.075, 0.9 + 7.0 * (i + 1) / n)], 6)
        with k.use("granite"):
            k.box(0.6, 0.6, 1.9, 0, 0, -1.0)
        with k.use("gold"):
            k.sphere(0.12, 0, 0, 8.0, 6)
        for i, m in enumerate(("red", "white", "green")):
            with k.use("iron" if eu else m), k.nocollide():
                z0, z1 = 7.6 - 0.5 * i, 7.1 - 0.5 * i
                for back in (0, 1):
                    p = [[0.08, 0.02 * back, z1], [0.5, 0.1 + 0.02 * back, z1 - 0.25], [0.5, 0.1 + 0.02 * back, z0 - 0.25], [0.08, 0.02 * back, z0]]
                    k.face(p if not back else p[::-1])
                    p = [[0.5, 0.1 + 0.02 * back, z1 - 0.25], [0.8, 0.02 + 0.02 * back, z1 - 0.7], [0.8, 0.02 + 0.02 * back, z0 - 0.7], [0.5, 0.1 + 0.02 * back, z0 - 0.25]]
                    k.face(p if not back else p[::-1])


ARANY = (0.35, -76.0, 0.0)                     # place of the monument: from OpenStreetMap if known


def build(k):
    materials(k)
    wings(k)
    portico(k)
    foot = stairs(k)
    arany(k, *ARANY)
    if k.lod < 2:
        for sx in (-1, 1):
            flag(k, CX + sx * 21.6, foot + 1.2, sx < 0)
    for x in (-15, -5, 5, 15):                                           # the portico is lit from the foot of the columns and from the garden
        k.flood(CX + x, YC + 3.0, FLOOR + 0.4, 55)
        k.flood(CX + x * 1.1, foot - 6, 0.6, 210)
    for x in (-46, -32, 32, 46):
        k.flood(x, YW - 9, 0.5, 60)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        s.export("national_museum", build, rays=(56, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["r12963"],
                 info={"name": "Magyar Nemzeti Múzeum", "name_en": "Hungarian National Museum", "year": 1847, "architect": "Pollack Mihály"})
