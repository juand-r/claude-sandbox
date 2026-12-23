"""Pest Vigado, concert hall of 1865 by Frigyes Feszl.

Dimensions
- Outline: OpenStreetMap w24038230, front 58.4 m wide.
- Heights and axes: photographs 01 and 02 are both square on; their scales follow from the width of the front (14.43 and 18.6 pixels per metre). They agree within 0.5 m: balcony 8.6 m,
  crown of the great windows 18.6 m, frieze 20.3 to 24 m, crowned columns 27.2 m, tips of the end gables 31 m, attic storey 29.6 m, ridge 33.7 m. The 44 m of OpenStreetMap cannot be right.
- Guessed: the depth of the arcade, the fronts to the side streets (from photograph 09), the back.

run: python landmarks/vigado.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, export, rect, round_  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 706.52, -210.90, 241.4
site = Site(E, N, FRONT)
XC, YF = 1.2, -27.88                                               # middle and plane of the front
G = float(site.ground(XC, YF - 2.0))
HALF = 29.2
AX = [4.73 * i for i in (-2, -1, 0, 1, 2)]                         # axes of the great windows
BLOCK = 21.65                                                      # middle of an end block
IN, OUT = 14.9, 28.25                                              # axes of the crowned columns
BALC, SILL, SPRING, CROWN = 7.4, 8.6, 16.87, 18.6
FRIEZE, TOP = 20.3, 24.0
SIDE_R = [(30.42, -27.85), (30.08, -20.34), (32.17, -20.24), (31.44, -4.04), (32.27, -4.01), (31.46, 14.16), (30.94, 14.13), (30.79, 17.5), (17.47, 17.3), (16.36, 29.53)]
SIDE_L = [(-18.41, 27.09), (-17.88, 14.88), (-32.64, 13.9), (-32.06, -2.29), (-30.93, -2.24), (-30.31, -19.36), (-28.32, -19.29), (-28.01, -27.88)]


def materials(k):
    k.material("wall", "#a89d86", pattern="ashlar", size=(1.15, 0.5), line=0.012, vary=0.1, color2="#827862")
    k.material("trim", "#cfc6b0", vary=0.1)
    k.material("trimdark", "#a99f89", vary=0.14)
    k.material("fluted", "#d3cab5", pattern="corrugated", size=(0.3, 1.0), strength=1.0, vary=0.08)
    k.material("relief", "#c0b69f", vary=0.2)
    k.material("attic", "#d6c89d", vary=0.07)
    k.material("glass", "#232a30", rough=0.08, kind="window", pattern="panes", size=(0.86, 1.5), color2="#57231c", line=0.09, lit=0.95)
    k.material("glass2", "#262d33", rough=0.1, kind="window", pattern="panes", size=(0.6, 0.9), color2="#57231c", line=0.07, lit=0.5)
    k.material("frame", "#57231c", rough=0.5, vary=0.06)
    k.material("roof", "#4d5459", rough=0.55, pattern="seams", size=(0.6, 1.0), line=0.03, vary=0.12)
    k.material("flatroof", "#75736e", vary=0.14)
    k.material("floor", "#a39c8e", pattern="paving", size=(0.7, 0.7), line=0.012, vary=0.1)
    k.material("inside", "#b3a68c", vary=0.1)
    k.material("iron", "#1d2022", rough=0.5)
    k.material("dentil", "#b5ab95", pattern="corrugated", size=(0.32, 1.0), strength=1.4, vary=0.06)
    k.material("lampglass", "#ffe2b0", rough=0.3, kind="light", lit=1.0)


def ring(x, z, w, h, t, n=16):
    """Band t wide round the head of an arch w wide, crown at h above z."""
    return arched(x, z, w + 2 * t, h + t, n=n)[0].difference(arched(x, z - 0.01, w, h + 0.01, n=n)[0])


def palmette(k, x, y, z, w, h):
    """Carved leaf that stands on a cornice."""
    if k.lod == 2:
        return
    with k.at(x, y, z), k.use("trim"):
        shape = [(-0.5, 0), (0.5, 0), (0.5, 0.35), (0.38, 0.62), (0.18, 0.82), (0, 1), (-0.18, 0.82), (-0.38, 0.62), (-0.5, 0.35)]
        k.plate([(a * w, b * h) for a, b in shape], 0.28, -0.14)
        if not k.lod:
            k.sphere(0.24 * w, 0, -0.14, 0.42 * h, 6)


def crowned_column(k, x, y, lone=True):
    """Great column at the corners of the end blocks: eight-sided foot, group of figures, white fluted shaft, crown."""
    with k.at(x, y, 0):
        n = k.seg(14, 8)
        with k.use("trimdark"):
            k.lathe([(1.12, -2.0), (1.12, 0.9), (1.0, 1.1), (0.95, 7.3), (1.1, 7.5), (1.1, 8.5), (0.98, 8.7), (0.8, 9.0)], 8, a0=22.5, a1=382.5, crease=30)
        with k.use("fluted"):
            k.lathe([(0.8, 9.0), (0.8, 20.0)], n); k.lathe([(0.8, 20.7), (0.8, 23.3)], n); k.lathe([(0.8, 23.9), (0.8, 25.7)], n)
        with k.use("trim"):
            k.lathe([(0.82, 19.9), (0.92, 20.05), (0.92, 20.65), (0.82, 20.8)], n, crease=30); k.lathe([(0.82, 23.2), (0.92, 23.35), (0.92, 23.85), (0.82, 24.0)], n, crease=30)
            k.lathe([(0.8, 25.5), (0.98, 25.95), (1.0, 26.55), (0.9, 26.56), (0.0, 26.57)], n, crease=30)
            for q in k.ring(8, 0.92, 0):
                if k.lod < 2:
                    k.box(0.5, 0.2, 0.42, 0, 0, 26.5); k.frustum(shapely.box(-0.2, -0.1, 0.2, 0.1), 0.26, 0.2, 26.92)
        if k.lod < 2 and lone:                                     # kneeling figures that seem to carry the shaft
            with k.use("relief"):
                for a in (-60, 0, 60):
                    with k.at(yaw=a):
                        k.statue(2.5, "robe", 0, -0.75, 8.8, tris=180)


def slim_column(k, x, statue=True):
    """Thin column with a carved white head, which carries a saint before the gable of an end block."""
    with k.at(x, -0.32, 0):
        with k.use("trimdark"):
            k.lathe([(0.34, SILL), (0.3, SILL + 0.4), (0.28, 17.4)], k.seg(10, 6)); k.lathe([(0.3, 17.3), (0.5, 17.9), (0.5, 18.3)], 8, crease=30)
        with k.use("trim"):
            k.lathe([(0.56, 18.3), (0.56, 20.1), (0.64, 20.2), (0.64, 20.6), (0.56, 20.7), (0.56, 23.6), (0.72, 24.0), (0.72, 24.3), (0.5, 24.35), (0.42, 25.0), (0, 25.01)], 8, a0=22.5, a1=382.5, crease=25)
            if k.lod < 2 and statue:
                k.statue(3.0, "robe", 0, 0, 25.0, yaw=-12 if x > 0 else 12, tris=280)


def end_block(k):
    """End block of the front, 13.4 m wide between the crowned columns; x = 0 in its middle."""
    a = (OUT - IN) / 2
    door = arched(0, -2.0, 3.7, 8.0, fill="open", n=k.seg(14, 6))
    win = arched(0, 10.6, 3.3, CROWN - 10.6, n=k.seg(14, 6))
    small = [rect(s * 1.0, 8.75, 1.2, 1.5) for s in (-1, 1)]
    with k.use("wall"):
        k.wall(2 * a, BALC + 2.0, [door] if k.lod < 2 else [], 1.0, x=-a, z=-2.0)
        p6.facade(k, 2 * a, FRIEZE - BALC, [win, *small], 0.6, x=-a, z=BALC)
        tip = [(a, 25.3), (0.9, 28.3), (0.9, 29.0), (-0.9, 29.0), (-0.9, 28.3), (-a, 25.3)]
        k.wall(0, 0, [round_(0, 26.5, 0.75, 14)] if k.lod < 2 else [], 0.35, outline=shapely.Polygon([(-a, TOP - 0.2), (a, TOP - 0.2), *tip]), glass="glass2")
    if k.lod < 2:
        lobby(k, 0, 3.7, 6.0)
    with k.use("trim"):
        if k.lod < 2:
            p6.raised(k, ring(0, -1.0, 3.7, 7.0, 0.55, k.seg(14, 6)), 0.18)
            p6.raised(k, shapely.box(-2.75, 10.6, 2.75, 19.6).difference(arched(0, 10.5, 3.3, CROWN - 10.5, n=k.seg(14, 6))[0]), 0.16)
            p6.raised(k, ring(0, 15.0, 3.3, 3.6, 0.35, k.seg(14, 6)), 0.32)
            for s in (-1, 1):
                k.cylinder(0.17, 5.4, s * 1.95, -0.3, 10.6, 7, top=False); k.box(0.55, 0.5, 0.6, s * 1.95, -0.28, 16.0, bottom=True)
        # balcony on carved brackets
        k.box(7.6, 1.5, 0.35, 0, -0.75, BALC, bottom=True)
        if k.lod < 2:
            with k.at(0, -1.3, 0):
                k.box(7.6, 0.24, 0.85, 0, 0, BALC + 0.35); k.box(7.75, 0.34, 0.14, 0, 0, BALC + 1.2, bottom=True)
                if not k.lod:
                    with k.use("relief"):
                        for i in range(10):
                            k.box(0.5, 0.06, 0.5, -3.4 + 0.755 * i, -0.13, BALC + 0.5)
            for s in (-1, 1):
                k.box(0.24, 1.3, 0.85, s * 3.68, -0.65, BALC + 0.35); p6.bracket(k, 0.8, 1.35, 2.4, s * 3.2, BALC - 2.4, 0.25)
                k.box(1.0, 0.6, 5.0 + 2.0, s * 3.2, -0.2, -2.0)
    frieze(k, -a, a, [-a + 1.75, a - 1.75], False)
    if k.lod < 2:
        with k.use("relief"):
            with k.at(0, 0, 0):
                k.box(4.6, 0.1, 1.7, 0, -0.2, 21.3); p6.disc(k, 0.85, 0.3, 0, 22.1, 12, -0.2); k.sphere(0.42, 0, -0.5, 22.3, 8, 1.3)
                for s in (-1, 1):
                    k.sphere(0.45, s * 1.35, -0.2, 22.15, 7, 0.9)
    with k.use("trim"):                                            # raking cornice, crest
        if k.lod < 2:
            band = [(a, 25.1), (0.75, 28.15), (0.75, 29.0), (-0.75, 29.0), (-0.75, 28.15), (-a, 25.1)]
            outer = [(a, 25.65), (1.05, 28.75), (1.05, 29.35), (-1.05, 29.35), (-1.05, 28.75), (-a, 25.65)]
            k.plate([*outer, *band[::-1]], 1.0, -0.5)
            p6.raised(k, shapely.Point(0, 26.5).buffer(1.1, 5).difference(shapely.Point(0, 26.5).buffer(0.75, 5)), 0.16)
            k.box(1.7, 0.5, 0.35, 0, 0, 29.35); p6.disc(k, 0.55, 0.3, 0, 30.15, 10, -0.05)
            palmette(k, 0, 0, 29.7, 1.6, 1.35)
        else:
            k.box(1.6, 0.4, 1.4, 0, 0, 29.0)
    for s in (-1, 1):
        slim_column(k, s * 3.2)
    if not k.lod:
        tracery(k, 0, 0.55, 3.3, CROWN)
    with k.use("roof"):
        for s in k.mirrored("x"):
            e = 0.75                                               # eave over the returns at both sides
            k.face([(a + e, 0.1, 25.4 - e * 3.3 / a), (a + e, 14.1, 25.4 - e * 3.3 / a), (0, 14.1, 28.7), (0, 0.1, 28.7)]); k.face([(a - 0.3, 0.1, 25.5), (a - 0.3, 14.1, 25.5), (a + e, 14.1, 25.38 - e * 3.3 / a), (a + e, 0.1, 25.38 - e * 3.3 / a)])


def tracery(k, x, y, w, crown):
    """Star of wooden bars in the round head of a great window."""
    r = w / 2
    c = (x, y - 0.06, crown - r - 0.05)
    with k.use("frame"), k.nocollide(), k.at(*c):
        for q, m in ((r - 0.06, 14), (0.52 * r, 8), (0.3 * r, 8)):
            t = np.linspace(0, 2 * math.pi, m + 1)
            for a, b in zip(t[:-1], t[1:]):
                p, o = [(q * math.cos(v), 0, q * math.sin(v)) for v in (a, b)], [((q - 0.1) * math.cos(v), 0, (q - 0.1) * math.sin(v)) for v in (a, b)]
                k.face([o[0], o[1], p[1], p[0]][::-1])
        for i in range(8):
            t = math.pi * i / 4 + math.pi / 8
            u, v = math.cos(t), math.sin(t)
            k.face([(0.3 * r * u - 0.05 * v, 0, 0.3 * r * v + 0.05 * u), (0.3 * r * u + 0.05 * v, 0, 0.3 * r * v - 0.05 * u), (r * u + 0.05 * v, 0, r * v - 0.05 * u), (r * u - 0.05 * v, 0, r * v + 0.05 * u)])
        k.box(w, 0.1, 0.16, 0, 0, -r - 0.1)


def frieze(k, x0, x1, xs, crest=True):
    """White band with busts and coats of arms, dentils and cornice."""
    L = x1 - x0
    with k.use("trim"):
        k.box(L, 0.5, TOP - FRIEZE - 0.4, (x0 + x1) / 2, 0.15, FRIEZE, bottom=True)
        with k.use("dentil"):
            k.box(L, 0.62, 0.42, (x0 + x1) / 2, 0.13, FRIEZE - 0.1, bottom=True)
        with p6.kept(k):
            k.sweep([(0, 0), (0.1, 0.05), (0.16, 0.25), (0.55, 0.32), (0.62, 0.62), (-0.3, 0.68)], [(x0, -0.1), (x1, -0.1)], z=TOP - 0.62)
        for i, x in enumerate(xs):
            if k.lod == 2:
                break
            with k.use("relief"):
                k.box(1.75, 0.07, 1.75, x, -0.12, 21.15)
                if not k.lod:
                    if i % 2:
                        k.sphere(0.34, x, -0.32, 22.2, 7, 1.2); k.sphere(0.5, x, -0.12, 21.62, 7, 0.7)
                    else:
                        with k.at(x, -0.14, 22.05, roll=45):
                            k.box(1.15, 0.12, 1.15, 0, 0, -0.575)
                        k.box(0.6, 0.3, 0.75, x, -0.12, 21.7)
                    for u in (-0.92, 0.92):
                        with k.use("trim"):
                            k.box(0.12, 0.12, 2.0, x + u, -0.13, 21.0)


def lobby(k, x, w, h, depth=3.6):
    """Vestibule behind an arch: floor one low step up, side walls, ceiling, glazed door at the back."""
    a = w / 2 + 0.35
    with k.at(x, 1.0, 0):
        with k.use("inside"):
            k.face([(-a, 0, -2.0), (-a, 0, h + 0.4), (-a, depth, h + 0.4), (-a, depth, -2.0)][::-1]); k.face([(a, 0, -2.0), (a, depth, -2.0), (a, depth, h + 0.4), (a, 0, h + 0.4)][::-1])
            k.face([(-a, 0, h + 0.4), (a, 0, h + 0.4), (a, depth, h + 0.4), (-a, depth, h + 0.4)][::-1])
            for s in (-1, 1):                                      # inner side of the front wall
                k.face([(s * a, 0, -2), (s * w / 2, 0, -2), (s * w / 2, 0, h - w / 2), (s * a, 0, h - w / 2)][::s])
            with k.at(0, depth, 0):
                k.wall(2 * a, h + 0.4, [arched(0, 0.05, 2.7, 4.9, n=k.seg(12, 5))], 0.15, x=-a, z=0, glass="glass2", frame="frame", bars=(1, 2), bar=0.12)
        k.lamp(0, depth - 0.6, 4.6, 16)


def middle(k):
    """Five axes: open arcade, balcony with dancers, great windows between half columns, frieze."""
    a = IN
    n = k.seg(18, 7)
    arcade = [arched(x, -2.0, 3.2, 5.8 + 2.0, fill="open", n=n) for x in AX]
    great = [arched(x, SILL, 3.45, CROWN - SILL, n=n) for x in AX]
    with k.use("wall"):
        k.wall(2 * a, BALC + 2.0, arcade if k.lod < 2 else [], 1.0, x=-a, z=-2.0)
        p6.facade(k, 2 * a, FRIEZE - BALC, great, 0.75, x=-a, z=BALC)
    if k.lod < 2:
        for x in AX:
            lobby(k, x, 3.2, 5.8)
        with k.use("trimdark"):
            head = shapely.union_all([arched(x, SILL + 5, 3.45 + 2.6, CROWN - SILL - 5 + 1.15, n=n)[0] for x in AX]).intersection(shapely.box(-a, 16.0, a, 21))
            inner = shapely.union_all([arched(x, SILL, 3.45 + 1.2, CROWN - SILL + 0.6, n=n)[0] for x in AX])
            holes = shapely.union_all([g[0] for g in great])
            p6.raised(k, head.difference(inner), 0.42)
            p6.raised(k, inner.intersection(shapely.box(-a, 16.0, a, 21)).difference(holes), 0.2)
            for x in AX:
                p6.raised(k, ring(x, -1.0, 3.2, 6.8, 0.5, k.seg(16, 6)), 0.16)
    if not k.lod:
        for x in AX:
            tracery(k, x, 0.7, 3.45, CROWN)
    # piers: eight-sided posts below, statues of dancers, half columns with carved heads
    for i in range(6):
        x = AX[0] - 2.365 + 4.73 * i
        with k.use("trim"):
            k.lathe([(0.75, -2.0), (0.75, 0.7), (0.6, 0.9), (0.6, 4.9), (0.78, 5.3), (0.78, 5.9), (0.68, 6.0), (0.68, 7.1), (0.85, 7.4), (0.85, SILL), (0, SILL + 0.01)], 8, x, -0.42, a0=22.5, a1=382.5, crease=25)
            if k.lod < 2:
                k.box(0.8, 0.8, 0.35, x, -0.5, SILL); k.statue(2.75, ("raised", "robe", "standing")[i % 3], x, -0.5, SILL + 0.35, yaw=(-15, 12, 20, -8)[i % 4], tris=360)
        with k.use("trimdark"):
            k.lathe([(0.5, SILL), (0.42, SILL + 0.5), (0.4, 14.9)], k.seg(12, 6), x, 0.05, a0=180, a1=360); k.lathe([(0.42, 14.9), (0.5, 15.1), (0.72, 15.9), (0.8, 16.05), (0.8, 16.3), (0, 16.31)], k.seg(10, 6), x, 0.02, crease=30)
            if not k.lod:
                for t in (-60, 0, 60):
                    k.sphere(0.2, x + 0.6 * math.sin(math.radians(t)), -0.55 * math.cos(math.radians(t)), 15.5, 5)
    with k.use("trim"):                                            # parapet with carved squares
        k.box(2 * a, 0.75, 0.25, 0, -0.37, BALC, bottom=True); k.box(2 * a, 0.28, 0.85, 0, -0.42, BALC + 0.25); k.box(2 * a, 0.42, 0.12, 0, -0.42, BALC + 1.1, bottom=True)
        if not k.lod:
            with k.use("relief"):
                for x in AX:
                    for j in range(6):
                        k.box(0.42, 0.06, 0.5, x - 1.35 + 0.54 * j, -0.57, BALC + 0.42)
    m = 11
    frieze(k, -a, a, [(-a + 1.4) + (2 * a - 2.8) * i / (m - 1) for i in range(m)])
    for i in range(6):
        palmette(k, AX[0] - 2.365 + 4.73 * i, -0.2, TOP + 0.05, 1.1, 1.25)


def attic(k):
    """Set back storey with round windows, and the hipped roof of the hall."""
    w, d, y0, z0, z1 = 14.8, 34.0, 4.0, TOP - 0.3, 29.6
    with k.at(0, y0, 0):
        with k.use("attic"):
            k.wall(2 * w, z1 - z0, [round_(x, 27.0, 0.8, 12) for x in AX] if k.lod < 2 else [], 0.2, x=-w, z=z0, glass="glass2")
            for p, q in (((w, 0), (w, d)), ((w, d), (-w, d)), ((-w, d), (-w, 0))):
                with k.along(p, q) as L:
                    p6.facade(k, L, z1 - z0, [arched(L * (i + 0.5) / 6, 25.0, 1.6, 3.0, n=k.seg(8, 4)) for i in range(6)], 0.2, z=z0, glass="glass2")
            if k.lod < 2:
                for x in AX:
                    p6.raised(k, shapely.box(x - 1.45, 25.6, x + 1.45, 28.4).difference(shapely.Point(x, 27.0).buffer(1.15, 4)), 0.08)
                    with k.use("trim"):
                        p6.raised(k, shapely.Point(x, 27.0).buffer(1.1, 4).difference(shapely.Point(x, 27.0).buffer(0.8, 4)), 0.14)
                        for s in (0, 90):
                            with k.at(x, 0.12, 27.0, roll=s):
                                k.box(0.14, 0.08, 1.6, 0, 0, -0.8)
                for i in range(6):
                    k.box(0.75, 0.22, z1 - z0 - 0.5, AX[0] - 2.365 + 4.73 * i, -0.11, z0, top=False)
        path = [(-w, d), (-w, 0), (w, 0), (w, d)]
        with k.use("attic"), p6.kept(k):
            k.sweep([(0, 0), (0.12, 0.08), (0.18, 0.5), (0.6, 0.62), (0.7, 0.95), (-0.3, 1.02)], path, True, z1 - 0.75)
        with k.use("roof"):
            lo = [(-w - 0.4, -0.4), (w + 0.4, -0.4), (w + 0.4, d + 0.4), (-w - 0.4, d + 0.4)]
            hi = [(-6.8, 7.4), (6.8, 7.4), (6.8, d - 7.4), (-6.8, d - 7.4)]
            for i in range(4):
                j = (i + 1) % 4
                k.face([(*lo[i], z1 + 0.25), (*lo[j], z1 + 0.25), (*hi[j], 33.6), (*hi[i], 33.6)])
            k.face([(6.8, 7.4, 33.6), (6.8, d - 7.4, 33.6), (6.8, d / 2, 34.0)]); k.face([(-6.8, d - 7.4, 33.6), (-6.8, 7.4, 33.6), (-6.8, d / 2, 34.0)])
            k.face([(-6.8, 7.4, 33.6), (6.8, 7.4, 33.6), (6.8, d / 2, 34.0), (-6.8, d / 2, 34.0)]); k.face([(-6.8, d / 2, 34.0), (6.8, d / 2, 34.0), (6.8, d - 7.4, 33.6), (-6.8, d - 7.4, 33.6)])
        for i in range(6):
            palmette(k, AX[0] - 2.365 + 4.73 * i, -0.3, z1 + 0.25, 0.8, 0.95)
        for s in (-1, 1):
            palmette(k, s * 14.2, -0.3, z1 + 0.25, 1.7, 2.0)


def side(k, path, n):
    """Front to a side street along the path (outside on the right): arches below, tall windows with roses above."""
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b) as L:
            if L < 6:
                with k.use("wall"):
                    k.wall(L, TOP + 2.5, [], z=-2.5)
                continue
            m = max(1, round(L / 5.4))
            xs = [L * (i + 0.5) / m for i in range(m)]
            low = [arched(x, 0.4 + 1.6, 1.9, 3.8, n=k.seg(6, 4)) for x in xs]
            high = [arched(x, 9.6, 2.3, 6.0, n=k.seg(7, 4)) for x in xs] + [round_(x, 17.8, 0.85, 8) for x in xs]
            with k.use("wall"):
                p6.facade(k, L, BALC + 2.5, low, 0.35, z=-2.5, glass="glass2"); p6.facade(k, L, TOP - BALC, high, 0.4, z=BALC, glass="glass2")
            with k.use("trim"):
                k.sweep([(0, 0), (0.25, 0.08), (0.3, 0.5), (0, 0.6)], [(0, 0), (L, 0)], z=BALC); k.box(L, 0.2, 0.6, L / 2, -0.08, FRIEZE - 0.3, bottom=True)
                k.sweep([(0, 0), (0.15, 0.1), (0.2, 0.4), (0.7, 0.5), (0.8, 0.9), (-0.3, 1.0)], [(0, 0), (L, 0)], z=TOP - 0.95)
                if k.lod < 2:
                    for x in xs:
                        p6.raised(k, ring(x, 9.6, 2.3, 6.0, 0.35, k.seg(7, 4)), 0.14)
                        p6.raised(k, shapely.Point(x, 17.8).buffer(1.2, 3).difference(shapely.Point(x, 17.8).buffer(0.85, 3)), 0.12)
                    for i in range(m + 1):
                        k.box(0.9, 0.3, TOP - 1.0 - BALC, min(max(L * i / m, 0.45), L - 0.45), -0.1, BALC)
                        k.box(1.0, 0.4, BALC + 2.4, min(max(L * i / m, 0.5), L - 0.5), -0.1, -2.5)


def build(k):
    materials(k)
    with k.at(XC, YF, G):
        with k.at(0, 0.9, 0):
            middle(k)
            attic(k)
        for s in k.mirrored("x"):
            with k.at(BLOCK - 0.08, 0.15, 0):
                end_block(k)
            for x in (IN, OUT):
                crowned_column(k, x, 0.35)
            if k.lod == 2:                                         # the slimmer columns of this level leave the corner open
                with k.use("wall"):
                    k.face([(OUT - 0.1, 0.2, -2.0), (HALF, 0.2, -2.0), (HALF, 0.2, TOP), (OUT - 0.1, 0.2, TOP)])
            with k.use("wall"):                                    # returns of the end blocks
                k.face([(IN - 0.4, 1.0, 0), (IN - 0.4, 0.1, 0), (IN - 0.4, 0.1, 26.0), (IN - 0.4, 1.0, 26.0)])
                k.face([(IN, 1.0, TOP), (IN, 14.0, TOP), (IN, 14.0, 25.4), (IN, 1.0, 25.4)][::-1]); k.face([(OUT + 0.4, 0.2, TOP), (OUT + 0.4, 14.0, TOP), (OUT + 0.4, 14.0, 25.5), (OUT + 0.4, 0.2, 25.5)])
                k.face([(OUT + 0.4, 14.0, TOP), (IN, 14.0, TOP), (IN, 14.0, 25.2), (BLOCK, 14.0, 28.5), (OUT + 0.4, 14.0, 25.0)])
        with k.at(-XC, -YF, 0):
            side(k, SIDE_R, 3); side(k, SIDE_L, 3)
            with k.use("wall"):
                with k.along(SIDE_R[-1], SIDE_L[0]) as L:
                    k.wall(L, TOP + 2.5, [], z=-2.5)
            with k.use("flatroof"):
                k.flat(shapely.Polygon([(-28.0, -26.9), (30.4, -26.9), *SIDE_R[1:], *SIDE_L[:-1]]), TOP - 0.02)
        if k.lod < 2:                                              # paving of the arcade and its two steps
            with k.use("floor"):
                k.box(2 * HALF - 1.6, 5.4, 2.05, 0, 3.0, -2.0); k.box(2 * IN - 1.0, 1.1, 1.9, 0, -0.05, -2.0)
        for x in AX:
            k.flood(x, -8.0, 0.4, 110, (0, 1))
        for s in (-1, 1):
            for x in (17, 21.6, 26.5):
                k.flood(s * x, -8.0, 0.4, 90, (0, 1))
        k.flood(-7, 1.2, 24.6, 30, (0, 1)); k.flood(7, 1.2, 24.6, 30, (0, 1))


if __name__ == "__main__":
    p6.refine(5.0, 40.0, 0.3, 1)
    if sys.argv[1:2] == ["preview"]:
        z = G
        views = [((XC, YF - 62, z + 4), (XC, YF, z + 15.5), 38), ((XC - 45, YF - 40, z + 2), (XC - 6, YF, z + 14), 50), ((XC + 50, YF - 60, z + 55), (XC, YF + 18, z + 12), 45), ((XC - 9, YF - 12, z + 1.7), (XC + 3, YF, z + 10), 70)]
        preview(build, sys.argv[2], views, (640, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        pad = [(-30.5, -27.9), (-30.5, -36.0), (33.0, -36.0), (33.0, -27.9)]
        export("vigado", build, e=E, n=N, front=FRONT, replaces=["w24038230"], pads=[(pad, G)], info={"name": "Pest Vigadó", "local": "Pesti Vigadó", "year": 1865, "architect": "Frigyes Feszl"})
