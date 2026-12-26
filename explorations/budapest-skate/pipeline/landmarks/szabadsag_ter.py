"""Szabadsag ter: Stock Exchange Palace (Ignac Alpar, 1902-1905), National Bank (Ignac Alpar, 1905), Soviet war memorial (1945), memorial of the German occupation (2014),
interactive fountain.

    python landmarks/szabadsag_ter.py                    writes web/data/landmarks/szabadsag_ter.bin and .json

Frame: origin in the middle of the Exchange, -y = the square (compass 81.7 degrees), z = 0 is 106.45 m above the sea. The National Bank stands across the square and
shows its front to +y.

Sources. Outlines and courtyards: OpenStreetMap r11832 (144.2 x 71.6 m) and r11844. Laser points: 24.8, 29.1 and 35.9 m above the ground. Heights read from photograph 01 with
the vanishing line of the cornice (cornice = 24.8 m): pediments 28, crest behind them 30.5, turrets of the end pavilions 33.8, stepped towers 44 m. Photograph 02 gives the
Bank: cornice 24, gable 31, turrets 33.3 m. Height of the Soviet memorial 15 m: OpenStreetMap.
Guessed: the middle of the main front of the Exchange below the pediment (hidden by trees in every photograph), the fronts to Nador utca, the backs of the Bank.
"""
import math
import sys
from pathlib import Path

import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, round_, segmental  # noqa: E402
from shared_lipotvaros import balusters, balustrade_path, corbels, hood, panel, plate2, poly_face, quads, rim, stamp, sweep, write  # noqa: E402

E, N, FRONT, GROUND = 676.95, 646.29, 81.7, 106.45

OUT = [(-72.1, -28.7), (-15.8, -28.7), (-15.8, -35.8), (15.8, -35.8), (15.8, -28.7), (72.1, -28.7), (72.1, 33.3), (23.0, 33.3), (23.0, 35.8), (-23.0, 35.8), (-23.0, 33.3), (-72.1, 33.3)]
COURTS = [B(s * 28 - 8.6, y, s * 28 + 8.6, y + 8.2) for s in (-1, 1) for y in (-13.9, 9.5)]
BASE, ORDER, CORNICE, ATTIC = 6.9, 19.6, 24.8, 26.2                  # top of the rough storey, top of the columns, top of the cornice, top of the parapet
PAV = 23.1                                                           # width of an end pavilion
BANK = [(-9.8, -251.9), (-9.8, -173.6), (-74.8, -171.4), (-75.1, -228.6), (-51.1, -250.8)]
BANK_COURT = Polygon([(-31.1, -193.8), (-31.9, -233.0), (-47.6, -232.7), (-46.8, -193.5)])


def materials(k):
    m = k.material
    m("wall", "#c6beab", 0.9, pattern="bands", size=(1.4, 0.46), color2="#a49c88", vary=0.07, line=0.016)
    m("trim", "#cbc4b4", 0.88, vary=0.05)
    m("base", "#b8b09f", 0.93, pattern="rustic", size=(1.7, 0.62), color2="#8d8677", vary=0.1, line=0.05)
    m("grey", "#a5a095", 0.9, pattern="ashlar", size=(1.2, 0.6), color2="#827d73", vary=0.13, line=0.012)
    m("column", "#a9a499", 0.85, vary=0.12)
    m("plinth", "#9a958a", 0.92, pattern="ashlar", size=(1.3, 0.5), color2="#77736a", vary=0.12)
    m("slate", "#5b5d5c", 0.75, pattern="diamond", size=(0.5, 0.5), color2="#4c4e4e", color3="#666866", vary=0.12, line=0.012)
    m("sheet", "#8b9190", 0.5, 0.4, pattern="seams", size=(0.6, 3.0), color2="#747a79", vary=0.1, line=0.03)
    m("glass", "#2b343a", 0.1, pattern="panes", size=(0.72, 1.0), color2="#d9d6ca", line=0.07, kind="window", lit=0.25)
    m("shade", "#38352f", 0.95)
    m("iron", "#24272a", 0.5, 0.5)
    m("grille", "#2a2d30", 0.5, 0.5, pattern="lattice", size=(0.16, 0.5), line=0.025)
    m("door", "#5a3d28", 0.55, pattern="planks", size=(0.5, 1.4), color2="#33200f", vary=0.08, line=0.03)
    m("bronze", "#3e4238", 0.45, 0.6, vary=0.1)
    m("step", "#b3ada0", 0.9, pattern="ashlar", size=(1.6, 0.6), color2="#918b7e", vary=0.1, line=0.01)
    m("bank", "#baa885", 0.9, pattern="ashlar", size=(1.1, 0.5), color2="#95855f", vary=0.13, line=0.012)
    m("banktrim", "#beae8c", 0.88, vary=0.07)
    m("bankbase", "#ae9b77", 0.94, pattern="rustic", size=(1.5, 0.55), color2="#7d6d50", vary=0.14, line=0.05)
    m("copper", "#718e82", 0.7, 0.2, pattern="seams", size=(0.6, 2.6), color2="#59766a", vary=0.16, line=0.03)
    m("white", "#dcd8cc", 0.8, pattern="ashlar", size=(1.4, 0.7), color2="#b8b3a5", vary=0.05, line=0.01)
    m("gold", "#d0a544", 0.3, 0.85)
    m("sand", "#cdbf9f", 0.9, vary=0.1)
    m("paving", "#a9a59b", 0.85, pattern="paving", size=(0.6, 0.6), color2="#87837a", vary=0.1, line=0.01)
    m("lamp", "#ffe2b0", 0.4, kind="light", lit=0.9)


# ---- parts -------------------------------------------------------------------------------------------------------------------------------

def ionic(k, h, r, n=11):
    """Giant Ionic column on z = 0 with its square foot and rolled capital."""
    if k.lod == 2:
        return k.prism([(r * math.cos(a), r * math.sin(a)) for a in (math.pi / 4 + i * math.pi / 2 for i in range(4))], 0, h, top=False)
    if k.lod == 1:
        k.lathe([(r, 0), (r * 0.86, h - 0.7)], 12); k.box(2.7 * r, 2.2 * r, 0.7, 0, 0, h - 0.7, bottom=True)
        return
    k.box(2.8 * r, 2.8 * r, 0.3, bottom=True)
    k.lathe([(1.38 * r, 0.3), (1.42 * r, 0.46), (1.22 * r, 0.62), (1.27 * r, 0.8), (1.04 * r, 0.95), (0.98 * r, h * 0.5), (0.86 * r, h - 0.95), (0.95 * r, h - 0.88), (1.1 * r, h - 0.6)], n, crease=40)
    k.box(2.5 * r, 1.9 * r, 0.26, 0, 0, h - 0.62); k.box(2.55 * r, 2.3 * r, 0.24, 0, 0, h - 0.24, bottom=True)
    for s in (-1, 1):
        with k.at(s * 1.12 * r, 1.05 * r, h - 0.62, pitch=90):
            k.lathe([(0, 0), (0.4 * r, 0), (0.33 * r, 1.05 * r), (0.4 * r, 2.1 * r), (0, 2.1 * r)], 9, crease=30)


ENTAB = [(0, 0), (0, 1.05), (0.14, 1.1), (0.14, 1.28), (0, 1.36), (0, 2.75), (0.18, 2.95), (0.2, 3.3), (0.95, 3.6), (0.95, 3.95), (1.12, 4.1), (1.3, 4.6), (1.3, 4.75), (0, 5.05)]


def entablature(k, path, z, closed=False, mat="trim", scale=1.0):
    """Beam, frieze and cornice on the columns, 5.05 m high, with a row of brackets."""
    p = ENTAB if k.lod == 0 else [(0, 0), (0, 3.2), (1.2, 3.8), (1.3, 4.7), (0, 5.05)]
    with k.use(mat):
        sweep(k, [(a * scale, b * scale) for a, b in p], path, closed, z)
        if k.lod == 0:
            P = list(path) + ([path[0]] if closed else [])
            for a, b in zip(P[:-1], P[1:]):
                with k.along(a, b) as L, k.at(L / 2, 0):
                    corbels(k, L - 0.3, z + 3.05 * scale, 0.42 * scale, 0.38, 0.74 * scale, 1.15)


def rough_storey(k, W, w=1.7, z=1.5, h=3.6, door=False, wall="base"):
    """Ground floor with banded stones, one window with an iron grille; front at y = 0."""
    op = segmental(0, z, w, h, n=6) if not door else rect(0, 0.0, 2.6, 4.9)
    with k.use(wall):
        panel(k, W, BASE - 0.5, [(op[0], "door" if door else "window")], 0.45, x=-W / 2)
    if k.lod == 0 and not door:
        with k.use("grille"), k.nocollide():
            poly_face(k, op[0], 0.1)
        with k.use(wall):                                             # wedge stones over the window
            for i in (-1, 0, 1):
                k.box(0.42, 0.14, 0.85, i * 0.55, -0.07, z + h - 0.02 - abs(i) * 0.1, bottom=True)
        with k.use("plinth"):
            k.box(w + 0.5, 0.3, 0.25, 0, -0.15, z - 0.25, bottom=True)


def ledge(k, path, closed=False, z=BASE, mat="trim"):
    """Heavy ledge above the ground floor."""
    with k.use(mat):
        sweep(k, [(0, -0.55), (0.3, -0.35), (0.45, -0.3), (0.45, 0.0), (0, 0.05)], path, closed, z)


def great_window(k, W, wall="wall", column=True):
    """Axis of the wings of the Exchange above the ground floor: round-arched window, mask, three small windows under the beam. Front of the wall at y = 0, foot z = 0."""
    op = arched(0, 0.6, 3.0, 8.3, n=9)
    up = [rect(0, 9.9, 1.35, 1.75), rect(-1.35, 9.9, 0.68, 1.75), rect(1.35, 9.9, 0.68, 1.75)]
    with k.use(wall):
        panel(k, W, ORDER - BASE, [op] + up, 0.5, x=-W / 2)
    hood(k, op, 0.42, 0.16, "trim", foot=7.0)
    if k.lod == 0:
        with k.use("trim"):
            for s in (-1, 1):
                k.box(0.62, 0.3, 0.35, s * 1.78, -0.15, 6.75, bottom=True); k.box(0.42, 0.14, 6.2, s * 1.72, -0.07, 0.55)
            k.box(3.7, 0.4, 0.2, 0, -0.2, 9.55, bottom=True)
            for x in (-0.85, 0.85):
                k.box(0.26, 0.2, 1.95, x, -0.1, 9.8)
            k.blobs([(0, -0.18, 9.05, 0.26, 0.2, 0.36), (0, -0.1, 9.35, 0.6, 0.18, 0.26), (0, -0.12, 8.6, 0.2, 0.14, 0.3)], 0.09, tris=70)
            k.box(3.0, 0.14, 0.16, 0, 0.42, 5.55, bottom=True)
        with k.at(0, -0.6):                                          # low railing with a curved middle
            with k.use("trim"):
                k.box(1.5, 0.3, 0.95)
            for s in (-1, 1):
                with k.at(s * 0.75 if s > 0 else -W / 2 + 0.35), k.use("trim"):
                    stamp(k, balusters, round(W / 2 - 1.1, 2), 0.85, 0.36, 0.28, 0.0, True)
    elif k.lod == 1:
        with k.use("trim"):
            k.box(W - 0.6, 0.3, 0.85, 0, -0.6)


def flat_window(k, W, wall="wall", pilaster=True, top=True):
    """Axis of the side and back fronts: tall window with a straight lintel below, window above, a flat pillar beside it."""
    op = arched(0, 0.9, 2.2, 6.2, n=8)
    up = rect(0, 9.2, 1.8, 2.3)
    with k.use(wall):
        panel(k, W, ORDER - BASE, [op, up], 0.4, x=-W / 2)
    hood(k, op, 0.3, 0.12, "trim", foot=5.6)
    if k.lod == 0:
        with k.use("trim"):
            k.box(2.9, 0.35, 0.22, 0, -0.17, 0.66, bottom=True); k.box(2.4, 0.3, 0.2, 0, -0.15, 8.98, bottom=True)
    if pilaster and k.lod < 2:
        with k.use("trim"), k.at(-W / 2):
            k.box(0.95, 0.35, ORDER - BASE - 1.0, 0, -0.17)
            k.box(1.25, 0.5, 0.95, 0, -0.25, ORDER - BASE - 1.0, bottom=True)
            if k.lod == 0:
                k.box(1.2, 0.5, 0.7, 0, -0.25)


def turret(k):
    """Small pylon with a cartouche on the end pavilions; foot at z = 0 (cornice), 9 m high."""
    with k.use("grey"):
        k.box(2.7, 2.7, 4.2)
        k.box(3.2, 3.2, 0.35, 0, 0, 4.2, bottom=True)
        k.frustum(B(-1.25, -1.25, 1.25, 1.25), 2.0, 0.66, 4.55)
        k.frustum(B(-0.82, -0.82, 0.82, 0.82), 1.6, 0.8, 6.55)
        if k.lod < 2:
            k.box(1.75, 1.75, 0.25, 0, 0, 8.15, bottom=True)
        k.pyramid(B(-0.8, -0.8, 0.8, 0.8), 0.75, 8.4)
        if k.lod == 0:
            for i in range(4):
                with k.at(yaw=90 * i):
                    plate2(k, Polygon([(-0.55, 6.4), (0.55, 6.4), (0.55, 7.6), (0, 8.1), (-0.55, 7.6)]), -0.98, -0.6)
                    plate2(k, round_(0, 7.05, 0.34, n=10)[0], -1.06, -0.98)
                    k.box(1.7, 0.16, 2.2, 0, -1.4, 1.1, bottom=True)
        if k.lod < 2:
            k.lathe([(0.05, 9.1), (0.2, 9.3), (0.02, 9.55)], 6)


def ball_post(k, h=1.5, r=0.42, mat="grey"):
    """Post with a carved head on the parapet."""
    with k.use(mat):
        k.box(1.1, 1.1, h)
        if k.lod < 2:
            k.box(1.3, 1.3, 0.2, 0, 0, h, bottom=True)
            k.lathe([(0.3, h + 0.2), (r, h + 0.55), (r, h + 0.95), (r * 0.55, h + 1.3), (0, h + 1.45)], 8, crease=60)


def pavilion(k):
    """End pavilion of the main front, 23.1 m wide: portico of four columns in pairs under a pediment, windows at both sides. Foot z = 0 at the street, wall y = 0."""
    W, w = PAV, 14.6
    s0 = (W - w) / 2
    for s in (-1, 1):
        for i in range(2):
            with k.at(s * (w / 2 + s0 * (0.5)), 0):
                if i == 0:
                    stamp(k, rough_storey, round(s0, 2))
        with k.at(s * (w / 2 + s0 / 2), 0, BASE):
            ops = [rect(0, 1.3, 1.5, 3.0), rect(0, 9.6, 1.4, 2.3)]
            with k.use("wall"):
                panel(k, s0, ORDER - BASE, ops, 0.4, x=-s0 / 2)
            for o in ops:
                hood(k, o, 0.2, 0.1, "trim")
            if k.lod == 0:
                with k.use("trim"):
                    plate2(k, round_(0, 7.0, 0.85, n=14)[0].difference(round_(0, 7.0, 0.6, n=14)[0]), -0.16, 0)
                    k.box(2.1, 0.35, 0.2, 0, -0.17, 1.1, bottom=True)
    for x in (-w / 3, 0, w / 3):
        with k.at(x, 0):
            stamp(k, rough_storey, round(w / 3, 3))
    d = 1.9                                                          # depth of the recess behind the columns
    with k.at(0, d, BASE):
        tall = [rect(x, 0.6, 1.5, 6.6) for x in (-2.0, 0, 2.0)]
        high = [rect(x, 9.2, 1.5, 2.4) for x in (-2.0, 0, 2.0)]
        with k.use("wall"):
            panel(k, w, ORDER - BASE, tall + high, 0.35, x=-w / 2)
        if k.lod == 0:
            with k.use("trim"):
                hood(k, segmental(0, 7.1, 6.2, 1.4, rise=1.1, n=8), 0.4, 0.4, foot=7.2)
                k.box(6.6, 0.5, 0.3, 0, -0.25, 7.1, bottom=True)
                k.blobs([(0, -0.35, 7.9, 0.5, 0.3, 0.5), (-1.1, -0.3, 7.7, 0.6, 0.2, 0.3), (1.1, -0.3, 7.7, 0.6, 0.2, 0.3), (0, -0.3, 8.7, 0.35, 0.25, 0.35)], 0.12, tris=120)
    with k.use("wall"):
        for s in (-1, 1):
            q = [(s * w / 2, 0, BASE), (s * w / 2, d, BASE), (s * w / 2, d, ORDER), (s * w / 2, 0, ORDER)]
            k.face(q if s < 0 else q[::-1])
        k.face([(-w / 2, 0, BASE), (w / 2, 0, BASE), (w / 2, d, BASE), (-w / 2, d, BASE)])
        k.face([(-w / 2, d, ORDER), (w / 2, d, ORDER), (w / 2, 0, ORDER), (-w / 2, 0, ORDER)])
    with k.use("column"):
        for x in (-6.0, -4.15, 4.15, 6.0):
            with k.at(x, 0.72, BASE):
                stamp(k, ionic, ORDER - BASE, 0.72)
    ledge(k, [(-W / 2, 0), (W / 2, 0)])


def pediment(k, w, h, z, d=6.0, inner=True, mat="trim"):
    """Triangular gable with a heavy cornice, foot at z; reaches back d."""
    with k.use(mat):
        k.face([(-w / 2, 0, z), (w / 2, 0, z), (0, 0, z + h)])
        k.face([(w / 2 + 1.1, d, z - 0.1), (-w / 2 - 1.1, d, z - 0.1), (0, d, z + h + 0.35)])
        for s in (-1, 1):
            a, b = (s * (w / 2 + 1.1), z - 0.1), (0, z + h + 0.35)
            q = [(a[0], -1.1, a[1]), (a[0], d, a[1]), (0, d, b[1]), (0, -1.1, b[1])]
            k.face(q if s > 0 else q[::-1])
            if k.lod < 2:
                t = 0.62
                q = [(a[0], -1.1, a[1]), (0, -1.1, b[1]), (0, -1.1, b[1] - t), (a[0] - s * t * 1.6, -1.1, a[1])]
                k.face(q if s > 0 else q[::-1])
                q = [(a[0] - s * t * 1.6, -1.1, a[1]), (0, -1.1, b[1] - t), (0, 0, b[1] - t), (a[0] - s * t * 1.6, 0, a[1])]
                k.face(q if s > 0 else q[::-1])
        if inner and k.lod == 0:
            o = segmental(0, z, w * 0.56, h * 0.62, rise=h * 0.6, n=9)
            hood(k, o, 0.3, 0.3, mat, foot=z)
            with k.use("shade"):
                poly_face(k, segmental(0, z + 0.05, w * 0.3, h * 0.3, rise=h * 0.28, n=8)[0], -0.02)


def main_front(k):
    """Main front of the Exchange, half x > 0 (without the middle portico)."""
    x0, x1 = 15.8, 72.1 - PAV
    n, y = 7, -28.7
    W = (x1 - x0) / n
    back = 1.8                                                       # the wall stands behind the columns
    for i in range(n):
        x = x0 + (i + 0.5) * W
        with k.at(x, y):
            stamp(k, rough_storey, round(W, 3))
        with k.at(x, y + back, BASE):
            stamp(k, great_window, round(W, 3))
    with k.use("column"):
        for i in range(1, n):
            with k.at(x0 + i * W, y + 0.78, BASE):
                stamp(k, ionic, ORDER - BASE, 0.74)
        for x in (x0 + 0.35, x1 - 0.35):
            k.box(0.7, 1.4, ORDER - BASE, x, y + 1.1, BASE)
    with k.use("wall"):
        k.face([(x1, y, BASE), (x1, y + back, BASE), (x1, y + back, ORDER), (x1, y, ORDER)][::-1])
    with k.use("trim"):
        k.face([(x0, y, BASE), (x1, y, BASE), (x1, y + back, BASE), (x0, y + back, BASE)])
        k.face([(x0, y + back, ORDER), (x1, y + back, ORDER), (x1, y, ORDER), (x0, y, ORDER)])
    ledge(k, [(x0, y), (x1, y)])
    with k.at(72.1 - PAV / 2, y):
        stamp(k, pavilion)
        with k.at(0, 0, CORNICE):
            pediment(k, 14.6, 3.1, 0.0)
            with k.use("grey"):                                      # crest behind the gable
                k.box(8.0, 2.2, 4.6, 0, 4.6)
                k.box(8.6, 2.6, 0.4, 0, 4.6, 4.6, bottom=True)
                if k.lod == 0:
                    for i in range(7):
                        with k.at((i - 3) * 1.15, 3.5, 5.0):
                            plate2(k, arched(0, 0, 0.95, 0.75, n=6)[0], 0, 0.6, back=True)
            for s in (-1, 1):
                with k.at(s * 5.4, 4.6):
                    stamp(k, turret)
                with k.at(s * (PAV / 2 - 0.9), 0.9):
                    stamp(k, ball_post, 2.2)


def side_front(k):
    """Front to Zoltan utca / Szechenyi utca, 62 m long."""
    L, ends = 62.0, 9.4
    with k.along((72.1, -28.7), (72.1, 33.3)):
        n = 9
        W = (L - 2 * ends) / n
        for a in (ends / 2, L - ends / 2):
            with k.at(a):
                stamp(k, rough_storey, ends)
                with k.at(0, 0, BASE):
                    stamp(k, side_end, ends)
        for i in range(n):
            with k.at(ends + (i + 0.5) * W):
                stamp(k, rough_storey, round(W, 3))
                with k.at(0, 0.6, BASE):
                    stamp(k, flat_window, round(W, 3))
        with k.use("wall"):
            for x, s in ((ends, -1), (L - ends, 1)):
                q = [(x, 0, BASE), (x, 0.6, BASE), (x, 0.6, ORDER), (x, 0, ORDER)]
                k.face(q if s < 0 else q[::-1])
        with k.use("trim"):
            k.face([(ends, 0, BASE), (L - ends, 0, BASE), (L - ends, 0.6, BASE), (ends, 0.6, BASE)]); k.face([(ends, 0.6, ORDER), (L - ends, 0.6, ORDER), (L - ends, 0, ORDER), (ends, 0, ORDER)])
        ledge(k, [(0, 0), (L, 0)])


def side_end(k, W):
    """Nearly blind end of a side front."""
    ops = [rect(0, 1.3, 1.4, 2.8), rect(0, 6.6, 1.4, 2.6), rect(-2.6, 10.2, 1.2, 1.4), rect(2.6, 10.2, 1.2, 1.4)]
    with k.use("wall"):
        panel(k, W, ORDER - BASE, ops, 0.4, x=-W / 2)
    for o in ops:
        hood(k, o, 0.18, 0.1, "trim")


def back_front(k):
    """Front to Nador utca, half x > 0."""
    for (a, b), n, door in ((((72.1, 33.3), (23.0, 33.3)), 10, -1), (((23.0, 35.8), (0, 35.8)), 5, 4)):
        with k.along(a, b) as L:
            W = L / n
            for i in range(n):
                with k.at((i + 0.5) * W):
                    stamp(k, rough_storey, round(W, 3), door=i == door)
                    with k.at(0, 0, BASE):
                        stamp(k, flat_window, round(W, 3))
            ledge(k, [(0, 0), (L, 0)])
    with k.use("wall"):
        k.face([(23.0, 33.3, 0), (23.0, 35.8, 0), (23.0, 35.8, ORDER), (23.0, 33.3, ORDER)])


def middle(k):
    """Projecting middle of the main front with the portico and the two stepped towers."""
    w, yf = 17.2, -35.8
    for s in k.mirrored("x"):
        with k.at((15.8 + w / 2) / 2, yf):                           # corner blocks below the towers
            c = 15.8 - w / 2
            stamp(k, rough_storey, round(c, 2))
            with k.at(0, 0, BASE):
                ops = [rect(0, 1.3, 1.6, 3.2), rect(0, 7.6, 1.6, 2.6)]
                with k.use("wall"):
                    panel(k, c, ORDER - BASE, ops, 0.4, x=-c / 2)
                for o in ops:
                    hood(k, o, 0.22, 0.12, "trim")
        with k.along((15.8, yf), (15.8, -28.7)) as L, k.at(L / 2):   # flank
            stamp(k, rough_storey, round(L, 2))
            with k.at(0, 0, BASE):
                with k.use("wall"):
                    panel(k, L, ORDER - BASE, [rect(0, 7.6, 1.3, 2.4)], 0.4, x=-L / 2)
                    k.wall(1.9, ORDER - BASE, x=L / 2)
        with k.at(11.9, yf + 4.6, CORNICE):
            stamp(k, stepped_tower)
        with k.use("column"):
            for x in (2.95, 7.6):
                with k.at(x, yf + 0.85, 1.5):
                    stamp(k, ionic, ORDER - 1.5, 0.95, 15)
        with k.use("wall"):
            q = [(w / 2, yf, 0), (w / 2, yf + 4, 0), (w / 2, yf + 4, ORDER), (w / 2, yf, ORDER)]
            k.face(q[::-1])
        with k.at(15.0, yf + 0.8, CORNICE):
            stamp(k, ball_post, 1.4)
        k.lamp(5, yf + 2.2, 9, 24)
        ledge(k, [(w / 2, yf), (15.8, yf), (15.8, -28.7)])
    with k.at(0, yf + 4.0):                                          # wall behind the columns: three doors, great windows
        doors = [arched(x, 1.5, 2.6, 5.6, "door", n=8) for x in (-5.2, 0, 5.2)]
        big = [arched(x, 8.6, 3.0, 8.0, n=9) for x in (-5.2, 0, 5.2)]
        with k.use("wall"):
            panel(k, w, ORDER, doors + big, 0.5, x=-w / 2)
        for o in doors + big:
            hood(k, o, 0.35, 0.16, "trim", foot=o[0].bounds[3] - 1.8)
    with k.use("trim"):
        k.face([(-w / 2, yf + 4, ORDER), (w / 2, yf + 4, ORDER), (w / 2, yf, ORDER), (-w / 2, yf, ORDER)])
    with k.use("step"):                                              # platform and steps between wide cheeks
        k.flat(B(-w / 2, yf - 0.9, w / 2, yf + 4), 1.5)
        with k.at(0, yf - 0.9 - 3.4):
            k.stairs(w - 3.0, 10, 0.15, 0.34)
    with k.use("plinth"):
        for s in (-1, 1):
            k.box(1.5, 3.9, 1.5, s * (w / 2 - 0.75), yf - 2.6); k.box(1.7, 4.1, 0.22, s * (w / 2 - 0.75), yf - 2.6, 1.5, bottom=True)
    if k.lod < 2:
        for s in (-1, 1):
            with k.at(s * (w / 2 - 0.75), yf - 3.6, 1.72):
                with k.use("iron"):
                    k.lathe([(0.35, 0), (0.3, 0.3), (0.12, 0.6), (0.09, 2.6), (0.2, 2.75)], 8, crease=30); k.lathe([(0.3, 3.5), (0.05, 3.8)], 6, crease=20)
                with k.use("lamp"):
                    k.lathe([(0.17, 2.75), (0.29, 3.5)], 6, crease=20)
                k.lamp(0, 0, 3.2, 14)
    with k.at(0, yf, CORNICE):
        pediment(k, 15.4, 5.6, 0.6, 9.0)
        with k.use("trim"):
            k.box(15.4, 8, 0.7, 0, 4)


def stepped_tower(k):
    """Tower in several steps like a Babylonian temple, 6.6 m wide, 19.3 m high above the cornice (z = 0)."""
    with k.use("grey"):
        a = 3.95
        k.frustum(B(-a, -a, a, a), 6.6, 0.86, 0.0)
        if k.lod < 2:
            k.box(7.4, 7.4, 0.35, 0, 0, 6.6, bottom=True)
        k.box(6.3, 6.3, 5.2, 0, 0, 6.6)
        k.box(7.0, 7.0, 0.4, 0, 0, 11.5, bottom=True)
        k.box(4.9, 4.9, 2.4, 0, 0, 11.9); k.box(5.3, 5.3, 0.3, 0, 0, 14.0, bottom=True)
        k.frustum(B(-1.95, -1.95, 1.95, 1.95), 1.9, 0.78, 14.3)
        k.box(3.2, 3.2, 0.25, 0, 0, 16.2, bottom=True)
        k.frustum(B(-1.2, -1.2, 1.2, 1.2), 0.9, 0.85, 16.45)
        k.box(2.3, 2.3, 0.22, 0, 0, 17.3, bottom=True)
        k.lathe([(0.85, 17.5), (0.95, 17.75), (0.75, 18.05), (0.85, 18.25), (0.62, 18.6), (0.62, 19.0), (0, 19.3)], 10, crease=30)
        for sx in (-1, 1):                                           # obelisks at the corners
            for sy in (-1, 1):
                k.frustum(B(sx * 2.85 - 0.48, sy * 2.85 - 0.48, sx * 2.85 + 0.48, sy * 2.85 + 0.48), 3.3, 0.62, 11.9)
        if k.lod < 2:
            k.box(0.05, 0.05, 2.6, 0, 0, 19.2)
    for i in range(4):
        with k.at(yaw=90 * i), k.at(0, -3.15):
            if k.lod < 2:
                with k.use("shade"):
                    poly_face(k, rect(0, 7.1, 1.15, 3.1)[0], -0.03 if k.lod == 0 else -0.07)
                    if k.lod == 0:
                        for x in (-0.35, 0.35):
                            poly_face(k, rect(x, 14.75, 0.34, 1.0)[0], 1.3)
            if k.lod == 0:
                with k.use("grey"):
                    hood(k, rect(0, 7.1, 1.15, 3.1), 0.2, 0.18)
                    plate2(k, Polygon([(-1.6, 10.6), (1.6, 10.6), (1.6, 10.85), (0, 12.4), (-1.6, 10.85)]), -0.45, 0)
                    for s in (-1, 1):
                        k.box(0.42, 0.4, 0.8, s * 1.15, -0.2, 9.8, bottom=True)
                        k.blobs([(s * 2.25, -0.15, 9.2, 0.55, 0.3, 0.8), (s * 2.25, -0.2, 8.1, 0.5, 0.25, 0.7), (s * 2.6, -0.3, 9.9, 0.28, 0.3, 0.3)], 0.15, tris=60)
                    corbels(k, 6.3, 11.15, 0.35, 0.3, 0.3, 0.7)
                    k.box(3.6, 1.0, 0.25, 0, -0.5, 6.75, bottom=True)
                    k.box(1.3, 0.5, 2.0, 0, 0.55, 12.0)
                with k.use("iron"), k.nocollide():
                    for x in (-1.7, 1.7):
                        k.box(0.04, 0.04, 0.95, x, -0.95, 7.0)
                    k.box(3.4, 0.05, 0.05, 0, -0.95, 7.95)


def exchange(k):
    out = Polygon(OUT)
    for _ in k.mirrored("x"):
        main_front(k); side_front(k); back_front(k)
    middle(k)
    with k.use("plinth"):
        sweep(k, [(0.25, -1.0), (0.25, 0.75), (0, 0.9)], OUT, True)
    entablature(k, OUT, ORDER, True)
    with k.use("trim"):                                              # parapet with posts
        sweep(k, [(0.1, -0.17), (-0.1, -0.17), (-0.1, 1.15), (0.05, 1.2), (0.05, 1.42), (-0.55, 1.42), (-0.55, 0)], OUT, True, CORNICE)
    if k.lod == 0:
        for L in k.sides(out, CORNICE):
            n = max(1, round(L / 4.8))
            with k.use("grey"):
                for i in range(1, n):
                    k.box(0.9, 0.8, 1.9, L * i / n, 0.25)
    body = out.buffer(-0.5, join_style="mitre").difference(shapely.union_all(COURTS))
    with k.use("sheet"):
        k.flat(body, CORNICE + 0.05)
    # slate roofs: the wings along the outer fronts, a high roof over each great hall
    for _ in k.mirrored("x"):
        with k.use("slate"):
            for x0, x1, y0, y1, h in ((17, 71, -27.5, -15.5, 4.4), (20, 71, 19.5, 32.5, 4.4), (45, 71, -15.5, 19.5, 5.6)):
                k.hip_roof(B(x0, y0, x1, y1), h, CORNICE)
        with k.use("sheet"):
            k.box(8, 4, 2.6, 60, 2, CORNICE + 3.4)
    with k.use("slate"):
        k.hip_roof(B(-15.5, -26.5, 15.5, 34.5), 7.4, CORNICE)
    # courtyards
    for c in COURTS:
        x0, y0, x1, y1 = c.bounds
        P = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        for a, b in zip(P, P[1:] + P[:1]):
            with k.along(a, b) as L:
                with k.use("trim"):
                    k.wall(L, CORNICE + 0.06)
                if k.lod < 2:
                    n = max(1, int(L / 3.4))
                    with k.use("glass"):
                        for i in range(n):
                            for z, h in ((1.4, 2.8), (8.0, 3.6), (14.0, 3.0), (19.4, 2.4)):
                                x = (i + 0.5) * L / n
                                k.mesh([(x - 0.8, -0.05, z), (x + 0.8, -0.05, z), (x + 0.8, -0.05, z + h), (x - 0.8, -0.05, z + h)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (1.6, 0), (1.6, h), (0, h)], aux=k.rng.random())
        with k.use("paving"):
            k.flat(c, 0.1)
    for x in (-60, -44, -33, -22, 22, 33, 44, 60):
        k.flood(x, -36, 0.4, 150, (0, 1))
    for x in (-34, 34):
        k.flood(x, -30.2, 7.3, 26, (0, 1))
    k.flood(-10, -44, 0.4, 190, (0, 1)); k.flood(10, -44, 0.4, 190, (0, 1))
    for s in (-1, 1):
        k.flood(s * 11.9, -37.5, 26.0, 70, (0, 1)); k.flood(s * 5, -31.2, 27, 45, (s, 0))
        k.flood(s * 80, 2, 0.4, 170, (-s, 0))


# ---- National Bank ------------------------------------------------------------------------------------------------------------------------

B_BASE, B_ORDER, B_TOP = 6.6, 18.4, 24.0
BANK_Z = -0.5                                                        # pavement in front of the Bank


def bank_bay(k, W, kind="column", rich=True):
    """Axis of the National Bank. kind: column (giant columns in front of the wall), plain (corner pavilion). rich=False: sides that are seen from afar only."""
    fine = rich and k.lod == 0
    back = 0.9 if kind == "column" else 0.0
    with k.use("bankbase"):
        panel(k, W, B_BASE - 0.4, [rect(0, 1.3, 1.5, 3.4)], 0.5, x=-W / 2)
    if fine:
        with k.use("grille"), k.nocollide():
            poly_face(k, rect(0, 1.3, 1.5, 3.4)[0], 0.12)
        with k.use("bankbase"):
            for i in (-1, 0, 1):
                k.box(0.4, 0.14, 0.8, i * 0.5, -0.07, 4.65 - abs(i) * 0.08, bottom=True)
    low, arch, up = rect(0, 7.3, 1.75, 2.3), arched(0, 10.0, 1.75, 2.6, n=8 if k.lod < 2 else 2), rect(0, 14.2, 1.55, 3.1)
    with k.at(0, back):
        with k.use("bank"):
            panel(k, W, B_ORDER - B_BASE, [low, arch, up], 0.4, x=-W / 2, z=B_BASE)
        if rich:
            hood(k, arch, 0.32, 0.14, "banktrim", foot=11.3)
        hood(k, up, 0.2, 0.1, "banktrim")
        if fine:
            with k.use("banktrim"):
                k.blobs([(0, -0.16, 12.95, 0.24, 0.2, 0.36), (0, -0.1, 13.2, 0.3, 0.14, 0.2)], 0.08, tris=50)
                k.box(2.2, 0.2, 0.3, 0, -0.1, 9.65, bottom=True)
                if kind == "column":
                    k.box(2.3, 0.75, 0.22, 0, -0.37, 13.85, bottom=True)
                    with k.at(-1.05, -0.62, 14.07):
                        stamp(k, balusters, 2.1, 0.85, 0.34, 0.22, 0.0, True)
                    for s in (-1, 1):
                        k.box(0.22, 0.5, 0.6, s * 0.85, -0.25, 13.3, bottom=True)
    if back:
        with k.use("bank"):
            k.face([(-W / 2, 0, B_BASE), (W / 2, 0, B_BASE), (W / 2, back, B_BASE), (-W / 2, back, B_BASE)]); k.face([(-W / 2, back, B_ORDER), (W / 2, back, B_ORDER), (W / 2, 0, B_ORDER), (-W / 2, 0, B_ORDER)])
    top = rect(0, 20.4, 1.45, 1.9)
    with k.use("bank"):
        panel(k, W, B_TOP - 1.4 - 19.6, [top], 0.35, x=-W / 2, z=19.6)
    if fine:
        hood(k, top, 0.18, 0.1, "banktrim")
        with k.use("banktrim"):
            for s in (-1, 1):
                plate2(k, round_(s * (W / 4 + 0.35), 21.35, min(0.62, W / 8), n=10)[0], -0.14, 0)

def bank_column(k):
    with k.use("bank"):
        k.box(1.7, 1.5, 0.9, 0, 0.35, B_BASE)
        with k.at(0, 0.4, B_BASE + 0.9):
            ionic(k, B_ORDER - B_BASE - 0.9, 0.6, 9)


def bank_attic(k, W, h=5.2):
    """Raised block with a small gable and two heads over a corner of the Bank; foot z = 0 on the cornice."""
    with k.use("banktrim"):
        k.box(W, 1.6, h * 0.66, 0, 1.1)
        if k.lod == 2:
            return
        plate2(k, Polygon([(-W * 0.24, h * 0.66), (W * 0.24, h * 0.66), (W * 0.24, h * 0.74), (0, h * 0.98), (-W * 0.24, h * 0.74)]), 0.25, 1.5, back=True)
        for s in (-1, 1):
            with k.at(s * (W / 2 - 0.55), 0.9):
                ball_post(k, h * 0.72, 0.4, "banktrim")


def bank_turret(k):
    """Open square turret of the National Bank, 9.3 m above the cornice."""
    with k.use("bank"):
        k.box(4.3, 4.3, 3.6, 0, 2.0)
        k.box(3.4, 3.4, 1.0, 0, 2.0, 3.6)
    with k.use("banktrim"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box(0.75, 0.75, 2.6, sx * 1.1, 2.0 + sy * 1.1, 4.6)
        k.box(3.7, 3.7, 0.4, 0, 2.0, 7.2, bottom=True); k.box(2.9, 2.9, 1.3, 0, 2.0, 7.6); k.box(3.2, 3.2, 0.35, 0, 2.0, 8.9, bottom=True)
        if k.lod < 2:
            k.box(0.06, 0.06, 4.6, 0, 2.0, 9.2)
            for i in range(4):
                with k.at(0, 2.0, 0, yaw=90 * i):
                    plate2(k, Polygon([(-1.2, 7.55), (1.2, 7.55), (0, 8.4)]), -1.95, -1.4)


def bank(k):
    """National Bank: the west front looks at the Exchange, the others are drawn with the same axes."""
    c = [(-9.8, -173.6), (-74.8, -171.4), (-75.1, -228.6), (-51.1, -250.8), (-10.9, -251.9)]
    for j, (a, b) in enumerate(zip(c, c[1:] + c[:1])):
        with k.along(a, b) as L:
            if j == 0:
                ws = [9.2, 4.45, 4.45, 4.45, 4.2, 4.0, 4.0, 4.0, 4.2, 4.45, 4.45, 4.45, 9.2]
                ws = [w * L / sum(ws) for w in ws]
                kinds = ["plain"] + ["column"] * 11 + ["plain"]
            else:
                n = max(3, round((L - 14) / 4.6))
                ws = [7.0] + [(L - 14) / n] * n + [7.0]
                kinds = ["plain"] + ["column" if j == 1 else "plain"] * n + ["plain"]
            x = 0
            xs = []
            for w, kind in zip(ws, kinds):
                with k.at(x + w / 2):
                    stamp(k, bank_bay, round(w, 2), kind, j < 2)
                x += w
                xs.append(x)
            for i in range(len(ws) - 1):
                if kinds[i] == kinds[i + 1] == "column":
                    with k.at(xs[i]):
                        stamp(k, bank_column)
            with k.use("bank"):
                for i in range(len(ws) - 1):                         # returns of the wall beside the columns
                    if kinds[i] != kinds[i + 1]:
                        q = [(xs[i], 0, B_BASE), (xs[i], 0.9, B_BASE), (xs[i], 0.9, B_ORDER), (xs[i], 0, B_ORDER)]
                        k.face(q if kinds[i] == "plain" else q[::-1])
            with k.at(ws[0] / 2, 0, B_TOP):
                bank_attic(k, ws[0] - 0.8)
            with k.at(L - ws[-1] / 2, 0, B_TOP):
                bank_attic(k, ws[-1] - 0.8)
            with k.use("banktrim"):
                if j:
                    with k.at(ws[0], 0.6, B_TOP):
                        stamp(k, balusters, round(L - ws[0] - ws[-1], 2), 1.3, 0.62, 0.35, 4.5, True) if j == 1 else k.box(L - ws[0] - ws[-1], 0.35, 1.3, (L - ws[0] - ws[-1]) / 2)
            if j == 0:
                m = L / 2
                for s in (-1, 1):
                    with k.at(m + s * 8.2, 0, B_TOP):
                        stamp(k, bank_turret)
                    with k.use("banktrim"), k.at(ws[0] if s < 0 else m + 10.4, 0.6, B_TOP):
                        stamp(k, balusters, round(m - 10.4 - ws[0], 2), 1.3, 0.5, 0.35, 4.5, True)
                with k.at(m, 0.8, B_TOP):                            # gable with two bronze figures
                    with k.use("bank"):
                        plate2(k, Polygon([(-6.0, 0), (6.0, 0), (6.0, 3.0), (0, 6.4), (-6.0, 3.0)]), 0, 1.4, back=True)
                    with k.use("banktrim"):
                        for s in (-1, 1):
                            k.beam((s * 6.2, 0.5, 3.0), (0, 0.5, 6.6), 1.9, 0.5, up=(0, 0, 1))
                            k.box(1.5, 1.0, 1.0, s * 2.4, -0.3)
                        if k.lod == 0:
                            hood(k, segmental(0, 0.6, 5.4, 4.4, rise=1.8, n=8), 0.3, 0.2, foot=0.6)
                    if k.lod < 2:
                        with k.use("bronze"):
                            for s in (-1, 1):
                                k.statue(2.6, "robe", s * 2.4, -0.4, 1.0, tris=350)
                            plate2(k, round_(0, 3.2, 0.7, n=10)[0], -0.12, 0)
                for i in (5, 6, 7):                                  # entrance
                    with k.at((xs[i] + xs[i - 1]) / 2, -0.05), k.use("door"):
                        poly_face(k, rect(0, 0, 1.9, 4.6)[0], -0.05)
                for x in (12, L / 2, L - 12):
                    k.flood(x, -8, 0.4, 210, (0, 1))
    with k.use("banktrim"):                                          # ledge, beam and cornice round the building
        sweep(k, [(0, -0.5), (0.35, -0.3), (0.4, 0.1), (0, 0.25)], c, True, B_BASE)
        sweep(k, [(0, 0), (0, 0.6), (0.15, 0.7), (0.15, 0.95), (0.05, 1.2)], c, True, B_ORDER)
        sweep(k, [(0, 0), (0.12, 0.05), (0.2, 0.35), (0.75, 0.65), (0.75, 0.95), (1.0, 1.4), (0, 1.55)] if k.lod == 0 else [(0, 0), (0.9, 0.7), (1.0, 1.4), (0, 1.55)], c, True, B_TOP - 1.4)
        for a, b in zip(c, c[1:] + c[:1]):
            with k.along(a, b) as L, k.at(L / 2):
                corbels(k, L - 0.2, B_TOP - 1.2, 0.35, 0.32, 0.6, 1.0)
    with k.use("bankbase"):                                          # plinth; the ground at the back lies 0.9 m lower
        sweep(k, [(0, -1.5), (0.14, -1.5), (0.14, 0.55), (0, 0.65)], c, True)
    out = Polygon(c)
    with k.use("sheet"):
        k.flat(out.difference(BANK_COURT), B_TOP + 0.1)
    inner = out.buffer(-2.6, join_style="mitre").difference(BANK_COURT.buffer(1.0, join_style="mitre"))
    copper_roof(k, inner, B_TOP, B_TOP + 3.6, 5.0)
    q = list(shapely.geometry.polygon.orient(BANK_COURT, -1).exterior.coords)
    for a, b in zip(q[:-1], q[1:]):
        with k.along(a, b) as L, k.use("banktrim"):
            k.wall(L, B_TOP + 0.1)
    with k.use("paving"):
        k.flat(BANK_COURT, 0.1)


def copper_roof(k, poly, z0, z1, d):
    """Roof with one slope along every edge and a level top, for any footprint."""
    top = poly.buffer(-d, join_style="mitre")
    ring = shapely.constrained_delaunay_triangles(poly.difference(top))
    with k.use("copper"):
        t = []
        for g in ring.geoms:
            c = list(shapely.geometry.polygon.orient(g).exterior.coords)[:3]
            t.append([(x, y, z1 if top.distance(shapely.Point(x, y)) < 1e-3 else z0) for x, y in c])
        k.mesh([p for q in t for p in q], [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(t))])
        k.flat(top, z1)


# ---- monuments ----------------------------------------------------------------------------------------------------------------------------

def soviet_memorial(k):
    """White obelisk with a gilded star, 15 m high, on a stepped platform with reliefs; behind a low fence."""
    with k.use("step"):
        for i, a in enumerate((5.2, 4.7, 4.2)):
            k.box(2 * a, 2 * a, 0.45 + (0.6 if i == 0 else 0), 0, 0, 0.18 * i - 0.6 * (i == 0) - 0.27 * (i > 0))
    with k.use("white"):
        k.box(4.6, 4.6, 0.5, 0, 0, 0.5); k.box(3.6, 3.6, 2.6, 0, 0, 1.0); k.box(4.0, 4.0, 0.3, 0, 0, 3.6, bottom=True)
        k.box(2.5, 2.5, 0.7, 0, 0, 3.9)
        k.frustum(B(-0.95, -0.95, 0.95, 0.95), 8.6, 0.62, 4.6)
        k.pyramid(B(-0.59, -0.59, 0.59, 0.59), 0.7, 13.2)
        if k.lod < 2:
            for i in range(4):                                       # reliefs with soldiers
                with k.at(yaw=90 * i), k.at(0, -1.8):
                    k.blobs([(x, -0.03, 2.2 + 0.12 * math.sin(3 * x), 0.2, 0.14, 0.62) for x in (-1.1, -0.6, -0.1, 0.45, 0.95)] + [(x, -0.06, 2.95, 0.12, 0.13, 0.14) for x in (-1.1, -0.6, -0.1, 0.45, 0.95)], 0.1, tris=130)
    star = [(math.cos(math.radians(90 + 36 * i)) * (0.75 if i % 2 == 0 else 0.3), 14.35 + math.sin(math.radians(90 + 36 * i)) * (0.75 if i % 2 == 0 else 0.3)) for i in range(10)]
    with k.use("gold"):
        plate2(k, Polygon(star), -0.09, 0.09, back=True)
        if k.lod == 0:
            plate2(k, Polygon([(-0.65, 5.9), (0.65, 5.9), (0.65, 7.0), (0, 7.4), (-0.65, 7.0)]), -0.98, -0.8)
    with k.use("iron"):
        r = 7.6
        if k.lod < 2:
            P = [(-r, -r), (r, -r), (r, r), (-r, r), (-r, -r)]
            for a, b in zip(P[:-1], P[1:]):                           # low iron fence: posts, rail and a pierced surface
                with k.along(a, b) as L:
                    with k.use("grille"):
                        poly_face(k, B(0, 0.05, L, 0.85), 0); poly_face(k, B(0, 0.05, L, 0.85), 0.02, flip=True)
                    k.box(L, 0.05, 0.05, L / 2, 0, 0.85, bottom=True)
                    for i in range(7):
                        k.box(0.07, 0.07, 1.0, L * i / 7, 0)
    k.flood(0, -9, 0.4, 130, (0, 1)); k.flood(0, 9, 0.4, 130, (0, -1))


def occupation_memorial(k):
    """Memorial of the German occupation: row of broken columns, triangular gable, eagle over the archangel Gabriel (Peter Parkanyi Raab)."""
    with k.use("step"):
        k.box(15, 6.5, 0.9, 0, 0, -0.5); k.box(13.4, 5.2, 0.35, 0, 0, 0.4)
    with k.use("sand"):
        for i in range(13):
            x = (i - 6) * 1.02
            h = (3.9, 4.6, 5.0, 4.2, 5.4, 5.6, 5.6, 5.6, 5.4, 4.4, 5.0, 3.6, 2.9)[i]
            if abs(i - 6) < 2:
                continue
            k.lathe([(0.42, 0.75), (0.42, 0.95), (0.33, 1.05), (0.3, 0.75 + h), (0, 0.75 + h - 0.25)], 10, x, 1.6 - 0.05 * abs(i - 6) ** 1.6, 0, crease=40)
        plate2(k, Polygon([(-5.2, 6.1), (5.2, 6.1), (5.2, 6.5), (0, 8.2), (-5.2, 6.5)]), 1.0, 2.1, back=True)
        k.box(10.4, 1.1, 0.5, 0, 1.55, 5.6, bottom=True)
        k.box(1.6, 1.4, 1.0, 0, -0.4, 0.75)
    if k.lod < 2:
        with k.use("bronze"):
            k.statue(2.9, "wings", 0, -0.4, 1.75, tris=600)
            k.eagle(4.6, 0, 1.0, 7.9, tris=600)
    k.flood(0, -7, 0.3, 60, (0, 1))


def fountain(k):
    """Interactive fountain: level paving with a square ring of nozzles; the water walls open when somebody steps in."""
    with k.use("paving"):
        k.box(12, 12, 0.35, 0, 0, -0.27)
    with k.use("iron"):
        for a in (3.6, 4.0):
            P = [(-a, -a), (a, -a), (a, a), (-a, a)]
            for p, q in zip(P, P[1:] + P[:1]):
                with k.along(p, q, 0.081) as L:
                    k.flat(B(0, -0.09, L, 0.09), 0)
    if k.lod == 0:
        with k.use("trim"):
            for i in range(28):
                t = i / 28 * 4
                j, f = int(t), t % 1
                P = [(-3.8, -3.8), (3.8, -3.8), (3.8, 3.8), (-3.8, 3.8), (-3.8, -3.8)]
                k.box(0.12, 0.12, 0.05, P[j][0] + (P[j + 1][0] - P[j][0]) * f, P[j][1] + (P[j + 1][1] - P[j][1]) * f, 0.08)


def build(k):
    materials(k)
    exchange(k)
    with k.at(z=BANK_Z):                                              # the square falls towards the Bank; heights from the terrain
        bank(k)
    with k.at(85, -99.4, yaw=-8):
        soviet_memorial(k)
    with k.at(-78.5, -99.1, -0.36, yaw=180):
        occupation_memorial(k)
    with k.at(-93.6, -101.1, -0.38):
        fountain(k)


VIEWS = {"p01": ((104, -92, 1.6), (38, -22, 17), 46), "front": ((0, -112, 1.7), (0, -30, 19), 60), "bank": ((-42, -86, 1.7), (-42, -172, 13), 48), "col": ((36, -44, 1.7), (24, -28, 15), 70), "air": ((95, -150, 85), (0, -40, 10), 60),
         "memo": ((85, -118, 1.7), (85, -99, 6.5), 55)}


def main(argv):
    write("szabadsag_ter", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11832", "r11844"],
           info={"name": "Stock Exchange Palace and National Bank", "local": "Tőzsdepalota, Magyar Nemzeti Bank", "year": 1905, "by": "Ignác Alpár"})


if __name__ == "__main__":
    main(sys.argv[1:])
