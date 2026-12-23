"""Kelenfold power station (Kalman Reichl and Virgil Borbiro, 1912-1934), the old boiler houses, switch house and turbine hall on Vizpart utca.

    python landmarks/kelenfold_power_station.py            writes web/data/landmarks/kelenfold_power_station.bin and .json

Frame: -y = the Danube side (compass 103.3 degrees), +x towards the city, z = 0 is the yard.

Sources. Outline: OpenStreetMap w459864181 and w459864182 (174.6 x 155.9 m), four chimneys as nodes, the concrete chimney w510463639.
Heights from photographs 01 and 06 with solved cameras (errors of a few pixels, 0.5 to 1 m): turbine hall eaves 15.8, ridge 22.5; big boiler house gable 21.6, small one 18.9,
low parts 14.2 m; thin chimneys 50 m. Mast: 146 m (written source in docs/landmarks.json); the directions of both photographs give its place 35 m east, 124 m north of the middle.
Concrete chimney: 76 m from the same photographs (OpenStreetMap says 45 m, which does not fit them). Grey steel tower: place and height (35 m) from photographs 06, 08, 11.
Facades: river end 02 and 03, parking lot side 01, 04, 07, turbine hall 01, 05, 06, 08.
Guessed: the river front between the three stair towers (no photograph), the north halls behind the turbine hall, everything on the roofs.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from shared_lipotvaros import panel, poly_face, quads, stamp, sweep  # noqa: E402
from shared_g13 import rail, write  # noqa: E402

HE, HR = 15.8, 22.5                                                   # turbine hall: eaves, ridge
MAST, MAST_H = (35.0, 124.0), 146.0
STACK, STACK_H = (137.5, 39.2), 76.0


def materials(k):
    m = k.material
    m("plaster", "#8f8577", 0.95, pattern="none", vary=0.45)
    m("brick", "#7a4634", 0.9, pattern="brick", size=(0.42, 0.21), color2="#54362b", color3="#8d5a42", vary=0.35, line=0.016)
    m("oldbrick", "#7d6f5e", 0.92, pattern="brick", size=(0.27, 0.08), color2="#5d5348", color3="#8c7a66", vary=0.35, line=0.012)
    m("yellow", "#b6904c", 0.92, vary=0.3)
    m("yellow2", "#a37a37", 0.92, vary=0.35)
    m("orange", "#9a4b30", 0.88, pattern="brick", size=(0.27, 0.08), color2="#6f3a29", vary=0.2, line=0.01)
    m("foot", "#8d7468", 0.95, pattern="ashlar", size=(1.5, 0.75), color2="#6a5850", vary=0.3, line=0.012)
    m("glass", "#38444a", 0.2, pattern="panes", size=(0.5, 0.62), color2="#4b3f35", line=0.05, vary=0.35, kind="window", lit=0.05)
    m("glassy", "#46555b", 0.18, pattern="panes", size=(0.42, 0.42), color2="#7a7f72", line=0.05, vary=0.3, kind="window", lit=0.15)
    m("office", "#2c353b", 0.12, pattern="panes", size=(1.0, 1.7), color2="#c6c8c4", line=0.12, kind="window", lit=0.3)
    m("rust", "#553327", 0.8, 0.2, vary=0.3)
    m("iron", "#2e302f", 0.6, 0.5)
    m("green", "#35493f", 0.6, 0.2, vary=0.2)
    m("roof", "#6d675d", 0.85, pattern="corrugated", size=(0.18, 2.0), color2="#57524a", vary=0.25, line=0.03)
    m("tar", "#4a4845", 0.95, vary=0.3)
    m("tin", "#77797a", 0.6, 0.3, pattern="seams", size=(0.6, 3.0), vary=0.15, line=0.03)
    m("steel", "#a4a9ab", 0.35, 0.8, pattern="bands", size=(1.0, 2.4), color2="#888d90", vary=0.1, line=0.05)
    m("concrete", "#7f807c", 0.95, pattern="bands", size=(1.0, 2.5), color2="#6d6e6a", vary=0.18, line=0.03)
    m("grey", "#77848a", 0.6, 0.3, pattern="bands", size=(1.0, 2.0), color2="#657177", vary=0.15, line=0.05)
    m("red", "#a83a2a", 0.6, vary=0.1)
    m("white", "#bdb9ae", 0.6, vary=0.1)
    m("door", "#3f6a45", 0.7, pattern="planks", size=(0.3, 2.0), color2="#2f5236", vary=0.15, line=0.02)
    m("slab", "#8a867d", 0.9, pattern="paving", size=(2.0, 1.0), color2="#6f6c65", vary=0.2, line=0.015)
    m("lamp", "#ffd9a0", 0.4, kind="light", lit=0.9)
    m("redlamp", "#ff3a22", 0.4, kind="light", lit=1.0)


def slope(k, x0, x1, y0, z0, y1, z1, t=0.25, over=0.5, mat="roof"):
    """One roof plane along x from the eaves (y0, z0) to the ridge (y1, z1) with an edge; `over` beyond both gables."""
    a, b = x0 - over, x1 + over
    s = 1 if y1 > y0 else -1
    d = np.array([y1 - y0, z1 - z0], float)
    d *= over / np.linalg.norm(d)
    e, f = y0 - d[0], z0 - d[1]
    P = lambda x, y, z: (x, y, z)
    with k.use(mat):
        q = [P(a, e, f + t), P(b, e, f + t), P(b, y1, z1 + t), P(a, y1, z1 + t)]
        k.face(q if s > 0 else q[::-1])
        if k.lod < 2:
            q = [P(a, e, f), P(b, e, f), P(b, y1, z1), P(a, y1, z1)]
            k.face(q[::-1] if s > 0 else q)
    if k.lod < 2:
        with k.use("plaster" if mat != "tar" else "tin"):
            edge = [[P(a, e, f), P(b, e, f), P(b, e, f + t), P(a, e, f + t)], [P(b, e, f), P(b, y1, z1), P(b, y1, z1 + t), P(b, e, f + t)], [P(a, y1, z1), P(a, e, f), P(a, e, f + t), P(a, y1, z1 + t)]]
            for q in edge:
                k.face(q if s > 0 else q[::-1])


def ledge(k, path, z, d=0.55, h=0.45, mat="plaster", closed=False):
    """Plain projecting cornice."""
    with k.use(mat):
        sweep(k, [(0, z - h), (d * 0.5, z - h * 0.8), (d, z - h * 0.45), (d, z), (-0.5, z + 0.06)], path, closed)


# ---- turbine hall ---------------------------------------------------------------------------------------------------------------------------------

def hall_bay(k, w, low=4.0, gate=False):
    """Bay of the long side: pair of piers left and right, high window between brick reveals."""
    c, top = w / 2, HE - 2.0
    op = [rect(c, low, 2.9, top - low)]
    with k.use("yellow"):
        panel(k, w, HE + 1, op, 0.75, x=0, z=-1.0, reveal="orange", glass="glassy")
        if k.lod < 2:
            for x in (c - 1.95, c + 1.95):
                k.box(0.62, 0.55, top + 0.9, x, -0.27, -1.0)
        if gate:
            with k.use("door"):
                k.box(3.0, 0.2, 4.4, c, -0.05, 0)
    if k.lod == 0:
        with k.use("green"):
            for z in (low + 3.2, low + 6.4):
                k.box(2.9, 0.12, 0.16, c, 0.66, z, bottom=True)
            for x in (-0.72, 0.72):
                k.box(0.12, 0.1, top - low, c + x, 0.66, low, top=False)
        with k.use("yellow2"):
            k.box(3.1, 0.3, 0.14, c, -0.1, low - 0.14, bottom=True)


def hall(k):
    """Long yellow turbine hall with a raised middle of glass and tin."""
    x0, x1, y0, y1, m = -87.3, 87.3, -15.1, 9.9, -2.6
    zs, zt, half = 18.9, 21.1, 4.9                                    # slope reaches the raised part, its eaves, half its width
    n = 34
    w = (x1 - x0) / n
    if k.lod < 2:
        for i in range(n):
            x = x0 + i * w
            if -28 < x + w / 2 < 2.5:
                continue
            with k.at(x, y0):
                stamp(k, hall_bay, w, 5.0 if i == 1 else 4.0, i == 1)
    else:
        with k.along((x0, y0), (x1, y0)) as L:
            with k.use("yellow"):
                k.wall(L, HE + 1, z=-1)
            with k.use("glassy"):
                quads(k, [[(i * w + 1.0, -0.12, 4), (i * w + w - 1.0, -0.12, 4), (i * w + w - 1.0, -0.12, 13.6), (i * w + 1.0, -0.12, 13.6)] for i in range(0, n)])
        with k.along((-28.0, y0), (2.6, y0)) as L, k.use("yellow"):    # above the switch house
            k.wall(L, HE - 11, z=11)
    with k.along((x1, y1), (x0, y1)) as L, k.use("yellow2"):
        k.wall(L, HE + 1, z=-1)
    ledge(k, [(x0, y0), (x1, y0)], HE, 0.85, 0.7, "yellow")
    g = Polygon([(-12.5, -1), (12.5, -1), (12.5, HE), (half, zs), (half, zt), (0, HR), (-half, zt), (-half, zs), (-12.5, HE)])
    ops = [rect(s * 1.0, z, 1.75, h) for s in (-1, 1) for z, h in ((5.0, 4.2), (9.4, 3.6), (13.2, 3.0), (16.4, 3.4))] + [rect(s * 8.1, z, 2.3, 2.8) for s in (-1, 1) for z in (5.0, 7.95, 10.9)]
    for a, b in (((x0, y1), (x0, y0)), ((x1, y0), (x1, y1))):
        with k.along(a, b) as L, k.at(L / 2):
            with k.use("yellow"):
                panel(k, 25, 23, ops, 0.4, outline=g, glass="glassy")
                if k.lod < 2:
                    for x in (-12.0, -5.1, 5.1, 12.0):
                        k.box(0.9, 0.36, (HE if abs(x) > 6 else zt) + 0.6, x, -0.17, -1)
                    for x in (-5.9, 5.9):
                        k.box(0.12, 0.2, 14, x, -0.1, 2.6)
            with k.use("yellow2"):
                for p in ([(-12.6, HE), (-half - 0.1, zs)], [(-half - 0.35, zt), (0, HR + 0.1), (half + 0.35, zt)], [(half + 0.1, zs), (12.6, HE)]):
                    for (xa, za), (xb, zb) in zip(p, p[1:]):
                        k.beam((xa, 0.05, za + 0.18), (xb, 0.05, zb + 0.18), 0.8, 0.42)
    slope(k, x0, x1, y0, HE, m - half, zs, over=0.3)
    slope(k, x0, x1, y1, HE, m + half, zs, over=0.3)
    slope(k, x0 + 0.5, x1 - 0.5, m - half, zt, m, HR, mat="tar", over=0.4)
    slope(k, x0 + 0.5, x1 - 0.5, m + half, zt, m, HR, mat="tar", over=0.4)
    for a, b in (((x0, m - half), (x1, m - half)), ((x1, m + half), (x0, m + half))):
        with k.along(a, b) as L:
            with k.use("glass"):
                k.wall(L, zt - zs, z=zs)
            if k.lod == 0:
                with k.use("iron"):
                    for x in np.arange(2.5, L, 2.56):
                        k.box(0.14, 0.14, zt - zs, x, -0.07, zs, top=False)
                    k.box(L, 0.12, 0.2, L / 2, -0.06, zs + 0.25)
    if k.lod < 2:                                                      # hot water pipes on brackets (photograph 08)
        with k.use("steel"):
            for z in (6.6, 8.3):
                k.tube([(5, -17.0, z), (82, -17.0, z), (83.4, -17.0, z - 0.6), (84, -17.0, z - 2.0), (84, -17.0, 0.2)], 0.34, 8 if k.lod == 0 else 5)
        with k.use("rust"):
            for x in np.arange(8, 82, 5.135):
                k.box(0.16, 1.9, 0.16, x, -16.2, 6.1, bottom=True); k.box(0.16, 1.9, 0.16, x, -16.2, 7.8, bottom=True); k.box(0.2, 0.2, 9.0, x, -17.5, 0)
        for x, w1, h in ((20, 9, 3.4), (33, 14, 3.0), (55, 18, 3.8)):  # sheds in front of it
            with k.use("yellow2"):
                k.box(w1, 4.2, h, x, -17.4, -0.8)
            with k.use("door"):
                k.box(1.6, 0.1, 2.2, x - w1 / 4, -19.5, 0); k.box(1.6, 0.1, 2.2, x + w1 / 4, -19.5, 0)
    # two-storey yellow annex along the west part (photographs 01, 04, 07)
    with k.along((-66.0, -22.0), (-31.0, -22.0)) as L:
        op = [rect(3.0 + 5.0 * i, 3.9, 2.2 if i < 1 else 1.7, 1.5) for i in range(7)] + [rect(3.0 + 5.0 * i, 1.0, 1.7, 1.3) for i in range(7)]
        with k.use("yellow"):
            panel(k, L, 7.5, op, 0.25, z=-1, glass="office")
    with k.along((-66.0, -15.1), (-66.0, -22.0)) as L, k.use("yellow"):
        panel(k, L, 7.5, [rect(3.4, 3.9, 3.2, 1.5), rect(3.4, 0.0, 2.6, 2.6, "door")], 0.25, z=-1, glass="office")
    with k.along((-31.0, -22.0), (-31.0, -15.1)) as L, k.use("yellow"):
        k.wall(L, 7.5, z=-1)
    ledge(k, [(-66.0, -15.1), (-66.0, -22.0), (-31.0, -22.0), (-31.0, -15.1)], 6.6, 0.4, 0.35, "yellow2")
    with k.use("tar"):
        k.flat(B(-66.2, -22.2, -30.8, -15.0), 6.5)


def boiler_west(k, w, r, zc, floors, ridge, sh, lowdoor=False):
    """Gable to the parking lot, w wide, with a glazed half round stair tower of radius r and height zc in the middle."""
    g = Polygon([(-w / 2, -1), (w / 2, -1), (w / 2, sh), (0, ridge), (-w / 2, sh)])
    e = w / 2 - 1.95                                                  # inner edge of the corner piers
    c = (e + r) / 2 + 0.05
    ww = e - r - 0.35
    ops = [rect(s * c, z, ww, h) for s in (-1, 1) for z, h in floors]
    with k.use("plaster"):
        panel(k, w, ridge, ops, 0.45, outline=g, reveal="brick")
        if k.lod < 2:
            for s in (-1, 1):
                k.box(1.75, 0.4, sh - 1.6, s * (w / 2 - 0.88), -0.2, -1)
            k.box(w, 0.3, 0.35, 0, -0.15, sh - 2.7, bottom=True)
    if k.lod == 0:
        for s in (-1, 1):
            for z, h in floors[1:]:
                with k.use("slab"):
                    k.box(ww + 0.8, 1.0, 0.18, s * c, -0.5, z - 0.75, bottom=True)
                x = s * c - ww / 2 - 0.35
                rail(k, [(x, -0.95, z - 0.57), (x + ww + 0.7, -0.95, z - 0.57)], 1.0, 0.025, 1.2, 1)
    n = 14 if k.lod == 0 else (8 if k.lod == 1 else 4)
    with k.use("glass"):
        k.lathe([(r, -1), (r, zc)], n, 0, 0, 0, a0=180, a1=360)
    with k.use("rust"):
        k.lathe([(0, zc + 0.35), (r + 0.4, zc + 0.35), (r + 0.4, zc), (0, zc)][::-1], n, 0, 0, 0, a0=180, a1=360)
        if k.lod == 0:
            for z in (3.4, 6.8, 10.2, 13.4):
                if z < zc - 1:
                    k.lathe([(r, z), (r + 0.09, z), (r + 0.09, z + 0.2), (r, z + 0.2)], n, a0=180, a1=360, crease=20)
            for i in range(n + 1):
                a = math.pi * (1 + i / n)
                k.beam((r * math.cos(a), r * math.sin(a), 0), (r * math.cos(a), r * math.sin(a), zc), 0.1, caps=False)
    with k.use("foot"):
        k.lathe([(r + 0.25, -1), (r + 0.25, 1.1), (r - 0.1, 1.1)], n, a0=180, a1=360, crease=30)


def link_front(k, w, top, arch_w, arch_h):
    """Passage between the two boiler houses: brick field with a high arch below a row of three windows."""
    a = arched(w / 2, 0, arch_w, arch_h, n=10)
    ops = [(a[0], "open")] + [rect(w / 2 + 1.35 * i, top - 3.9, 1.15, 2.3) for i in (-1, 0, 1)]
    with k.use("brick"):
        panel(k, w, top + 1, ops, 0.35, z=-1, back=3.0)
    with k.use("tar"):
        poly_face(k, a[0], 3.0)
    with k.use("plaster"):
        if k.lod < 2:
            for x in (0.45, w - 0.45):
                k.box(0.9, 0.5, top + 0.6, x, -0.25, -1)
            k.box(w, 0.3, 1.2, w / 2, -0.15, top - 1.2, bottom=True)


def stair_tower(k, w, d, top):
    """Square tower beside the big gable: corner piers in plaster, brick panels and one window in each storey."""
    for p0, p1, front in (((0, -d), (w, -d), True), ((w, -d), (w, 0), False), ((0, 0), (0, -d), False)):
        with k.along(p0, p1) as L:
            if front:
                ops = [rect(L / 2, z, 1.45, h) for z, h in ((2.0, 2.4), (6.2, 2.1), (10.6, 1.9))]
                with k.use("brick"):
                    panel(k, L, top + 1, ops, 0.2, z=-1)
                with k.use("plaster"):
                    for x in (0.55, L - 0.55):
                        k.box(1.1, 0.24, top + 1, x, -0.11, -1, top=False)
                    if k.lod == 0:
                        k.box(L, 0.2, 1.3, L / 2, -0.08, top - 1.3, bottom=True)
            else:
                with k.use("brick" if k.lod < 2 else "plaster"):
                    k.wall(L, top + 1, z=-1)
    with k.use("foot"):
        k.box(w + 0.3, d + 0.15, 1.9, w / 2, -d / 2 - 0.08, -1)
    ledge(k, [(0, 0), (0, -d), (w, -d), (w, 0)], top + 0.45, 0.75, 0.6)
    with k.use("tar"):
        k.flat(B(-0.4, -d - 0.4, w + 0.4, 0.4), top + 0.4)


def boiler_houses(k):
    """The twin gabled halls, their link and the lower front part towards the river."""
    # big hall: x -47.9..28, y -69..-53.4; small hall: x -38.5..28, y -46.9..-35.5
    for x0, x1, y0, y1, sh, ri in ((-47.9, 28.0, -69.0, -53.2, 17.8, 21.6), (-38.5, 28.0, -46.9, -35.4, 16.2, 18.9)):
        c, w = (y0 + y1) / 2, y1 - y0
        for a, b, low in (((x0, y0), (x1, y0), 13), ((x1, y1), (x0, y1), 13 if y0 < -50 else -1)):
            with k.along(a, b) as L, k.use("plaster"):
                ops = [rect(2.4 + 3.4 * i, sh - 2.3, 2.6, 1.5) for i in range(int((L - 2) / 3.4))]
                panel(k, L, sh - low, ops, 0.2, z=low)
        slope(k, x0, x1, y0, sh, c, ri, over=0.45)
        slope(k, x0, x1, y1, sh, c, ri, over=0.45)
        with k.along((x0, y1), (x0, y0)) as L, k.at(L / 2):
            if w > 13:
                stamp(k, boiler_west, w, 2.9, 16.2, ((1.2, 2.6), (5.6, 3.0), (9.6, 2.9)), ri, sh)
            else:
                stamp(k, boiler_west, w, 1.75, 14.8, ((0.6, 3.6), (6.2, 2.3), (10.0, 3.7)), ri, sh)
        if k.lod == 0:                                                 # railings on the verges of both gables
            for x in (x0 + 0.3, x1 - 0.3):
                rail(k, [(x, y0, sh + 0.35), (x, c, ri + 0.35), (x, y1, sh + 0.35)], 0.9, 0.025, 2.0, 1)
    # ends towards the city side (photographs 02, 03)
    with k.along((28, -69.0), (28, -53.2)) as L:
        g = Polygon([(0, -1), (L, -1), (L, 17.8), (L / 2, 21.6), (0, 17.8)])
        fields = [rect(L / 2, 6.6, 6.6, 2.9), rect(L / 2, 2.4, 6.6, 2.6), rect(L / 2, 10.7, 1.4, 2.2)]
        with k.use("oldbrick"):
            panel(k, L, 22, fields, 0.4, outline=g)
        with k.use("plaster"):
            poly_face(k, Polygon([(0.0, 16.6), (L, 16.6), (L, 17.8), (L / 2, 21.6), (0, 17.8)]), -0.07 if k.lod < 2 else -0.15)
        if k.lod < 2:
            with k.use("brick"):
                for x in np.linspace(3.6, L - 3.6, 6):
                    k.box(0.62, 0.24, 6.2, x, -0.12, 10.2)
            with k.use("slab"):
                k.box(L - 8, 1.3, 0.25, L / 2, -0.65, 9.9, bottom=True); k.box(L - 8, 0.8, 0.25, L / 2, -0.4, 5.6, bottom=True)
            if k.lod == 0:
                rail(k, [(4.1, -1.25, 10.15), (L - 4.1, -1.25, 10.15)], 1.0, 0.03, 1.5, 2)
    with k.along((28, -46.9), (28, -35.4)) as L:
        g = Polygon([(0, -1), (L, -1), (L, 16.2), (L / 2, 18.9), (0, 16.2)])
        ops = [rect(x, z, 2.1, h) for x in (3.1, L - 3.1) for z, h in ((2.2, 3.2), (6.6, 2.4), (10.4, 2.4))]
        with k.use("plaster"):
            panel(k, L, 20, ops, 0.4, outline=g, reveal="brick")
        if k.lod < 2:
            with k.use("brick"):
                for s in (0, 1):                                       # bowed balconies
                    for z in (5.7, 9.5, 13.3):
                        x = 1.6 if s == 0 else L - 4.6
                        k.box(3.0, 1.0, 0.9, x + 1.5, -0.5, z - 0.5, bottom=True)
                        if k.lod == 0:
                            rail(k, [(x, -0.96, z + 0.4), (x + 3.0, -0.96, z + 0.4)], 0.8, 0.022, 1.0, 2)
        with k.at(L / 2 + 0.6):                                        # glazed lift tower
            with k.use("glass"):
                k.box(3.3, 3.3, 20.2, 0, -1.65, 4.3, bottom=True)
            with k.use("rust"):
                k.box(3.9, 3.9, 0.3, 0, -1.75, 20.7 + 3.8, bottom=True)
                if k.lod < 2:
                    for x in (-1.65, 1.65):
                        for y in (-3.3, 0):
                            k.box(0.24, 0.24, 24.6, x, y, 0, top=False)
                    for z in (4.2, 8.2, 12.2, 16.2, 20.2):
                        k.box(3.45, 3.45, 0.2, 0, -1.65, z, bottom=True)
                    for x in (-0.8, 0, 0.8):
                        k.box(0.07, 0.07, 20, x, -3.33, 4.3, top=False)
            with k.use("iron"):
                k.box(2.9, 3.0, 4.2, 0, -1.6, 0)
    # link
    with k.along((-47.6, -46.9), (-47.6, -53.2)) as L:
        stamp(k, link_front, round(L, 2), 14.0, 4.2, 7.5)
    with k.along((28, -53.2), (28, -46.9)) as L:
        stamp(k, link_front, round(L, 2), 13.6, 2.6, 8.0)
    with k.along((-38.5, -46.9), (-47.6, -46.9)) as L, k.use("plaster"):
        k.wall(L, 15, z=-1)
    with k.use("tar"):
        k.flat(B(-47.9, -53.4, 28.2, -46.7), 14.05)
    ledge(k, [(-38.5, -46.9), (-47.6, -46.9), (-47.6, -53.2)], 14.3, 0.7, 0.6); ledge(k, [(28, -53.2), (28, -46.9)], 14.0, 0.7, 0.6)
    # square towers
    for y, w in ((-69.0, 4.4), (-56.7, 3.9)):
        with k.at(28, y, yaw=90):
            stamp(k, stair_tower, w, 3.05, 14.5)
    # low front part
    n = 16
    for i in range(n):
        x = -47.9 + 75.9 * i / n
        with k.at(x, -76.0):
            stamp(k, river_bay, round(75.9 / n, 3))
    for x0, w in ((-40.4, 4.8), (-14.2, 4.6), (10.3, 4.5)):
        with k.at(x0, -76.0):
            stamp(k, stair_tower, w, 1.85, 13.6)
    with k.along((-47.9, -69.0), (-47.9, -76.0)) as L, k.use("brick"):
        panel(k, L, 14.4, [arched(L / 2, 0, 1.6, 3.0, n=8, fill="door"), rect(L / 2, 5.4, 1.3, 1.6)], 0.3, z=-1)
        if k.lod < 2:
            with k.use("plaster"):
                for x in (0.5, L - 0.5):
                    k.box(1.0, 0.3, 14.4, x, -0.15, -1, top=False)
    with k.along((28, -76.0), (28, -69.0)) as L, k.use("oldbrick"):
        panel(k, L, 14.4, [rect(L / 2 + 1.3 * i, 9.6, 1.1, 2.2) for i in (-1, 1)] + [rect(L / 2, 5.0, 2.8, 2.2), rect(L / 2, 1.0, 2.8, 2.4)], 0.25, z=-1, reveal="brick")
    ledge(k, [(-47.9, -69.0), (-47.9, -76.0), (28, -76.0), (28, -69.0)], 13.7, 0.8, 0.6)
    with k.use("tar"):
        k.flat(B(-48.2, -76.4, 28.3, -69.0), 13.6)
    # brick part between the small hall and the passage beside the turbine hall
    with k.along((28, -35.4), (28, -31.3)) as L, k.use("brick"):
        a = arched(L / 2, 0, 2.2, 4.3, n=10)
        panel(k, L, 14.2, [(a[0], "open"), rect(L / 2, 6.2, 2.4, 2.4), rect(L / 2, 10.0, 2.4, 2.4)], 0.3, z=-1, back=3.0)
        with k.use("tar"):
            poly_face(k, a[0], 3.0)
        if k.lod < 2:
            with k.use("plaster"):
                for x in (0.4, L - 0.4):
                    k.box(0.8, 0.3, 14.2, x, -0.15, -1, top=False)
    with k.along((28, -31.3), (2.3, -31.3)) as L, k.use("brick"):
        panel(k, L, 14.2, [rect(3.2 + 4.3 * i, z, 2.6, 2.3) for i in range(6) for z in (2.0, 6.2, 10.0)], 0.25, z=-1)
    ledge(k, [(28, -35.4), (28, -31.3), (2.3, -31.3)], 13.4, 0.6, 0.5)
    with k.use("tar"):
        k.flat(B(2.0, -35.6, 28.3, -31.0), 13.2)
    # loading ramp in front of the ends, with steps: a long ledge to ride
    with k.use("slab"):
        k.box(4.6, 15.0, 2.1, 30.4, -43.2, -1)
        for i in range(6):
            k.box(2.6, 0.36, 1.0 + 0.183 * (i + 0.02), 30.0, -52.9 + 0.36 * i, -1)
    with k.use("foot"):
        k.box(77.0, 1.2, 1.7, -9.95, -76.4, -1); k.box(1.0, 7.6, 1.7, 28.4, -72.6, -1)


def river_bay(k, w):
    """Guessed bay of the river front: plaster piers, brick panels, three rows of windows."""
    with k.use("brick"):
        panel(k, w, 14.4, [rect(w / 2, z, w - 1.7, h) for z, h in ((1.6, 2.6), (5.9, 2.4), (9.9, 2.3))], 0.22, z=-1)
    if k.lod < 2:
        with k.use("plaster"):
            k.box(0.9, 0.3, 14.4, 0, -0.14, -1, top=False)
            k.box(w, 0.24, 1.0, w / 2, -0.1, 12.4, bottom=True)


def control(k):
    """Switch house between boiler houses and turbine hall, with the glass lantern over the control room."""
    x0, x1, y0, y1, h = -27.3, 2.3, -35.4, -15.1, 13.4
    with k.along((x0, y1), (x0, y0)) as L:
        gate = B(4.4, 0, 11.6, 4.6)
        a = arched(L - 3.6, 0, 3.4, 4.6, n=8)
        ops = [(gate, "open"), (a[0], "open")] + [rect(8.0 + 1.75 * i, 6.3, 1.0, 1.8) for i in range(-2, 3)] + [rect(8.0 + 3.1 * i, 9.7, 2.7, 1.9) for i in (-1, 0, 1)] + [rect(2.0, 9.7, 2.4, 1.9), rect(L - 3.8, 9.7, 3.0, 1.9)] + [rect(L - 3.8 + 1.1 * i, 6.3, 0.95, 1.8) for i in (-1, 0, 1)]
        with k.use("brick"):
            panel(k, L, h + 1, ops, 0.25, z=-1, glass="office", back=8.0)
        with k.use("tar"):
            poly_face(k, gate, 8.0); poly_face(k, a[0], 8.0)
        if k.lod < 2:
            with k.use("plaster"):
                k.box(8.6, 0.3, 1.2, 8.0, -0.15, 4.7, bottom=True)
                k.box(11.0, 0.35, 0.35, 8.0, -0.17, 8.6, bottom=True)
                k.box(1.3, 0.5, 9.4, 12.6, -0.25, -1); k.box(1.3, 0.5, 9.4, 3.4, -0.25, -1)
    ledge(k, [(x0, y1), (x0, y0)], h, 0.8, 0.8)
    with k.along((x1, -31.3), (x1, y1)) as L, k.use("brick"):
        panel(k, L, h + 1, [rect(2.6 + 3.7 * i, z, 2.4, 2.0) for i in range(4) for z in (1.8, 6.0, 9.7)], 0.25, z=-1, glass="office")
    ledge(k, [(x1, -31.3), (x1, y1)], h, 0.8, 0.8)
    z1, z2 = h + 1.9, h + 4.2
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, 7.6, 4.6
    with k.use("tin"):
        R = [(x0 - 0.3, y0), (x1 + 0.3, y0), (x1 + 0.3, y1 + 0.3), (x0 - 0.3, y1 + 0.3)]
        S = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*R[i], h), (*R[j], h), (*S[j], z1), (*S[i], z1)])
    with k.use("glass"):
        for i in range(4):
            with k.along(S[i], S[(i + 1) % 4]) as L:
                k.wall(L, z2 - z1 + 0.1, z=z1 - 0.05)
                if k.lod == 0:
                    with k.use("rust"):
                        for x in np.linspace(0, L, round(L / 1.5) + 1):
                            k.box(0.14, 0.14, z2 - z1, x, -0.05, z1, top=False)
    with k.use("rust"):
        k.box(2 * a + 0.8, 2 * b + 0.8, 0.3, cx, cy, z2, bottom=True)


def north(k):
    """The later halls behind the turbine hall: brick piers with green steel glazing (photographs 05, 06)."""
    P = Polygon([(-18.6, 73.2), (-30.5, 73.2), (-30.5, 78), (-52.2, 78), (-52.2, 73.3), (-64.3, 73.3), (-64.3, 9.9), (-18.6, 9.9)])
    Q = Polygon([(-18.6, 9.9), (81.8, 9.9), (81.8, 58.6), (39, 58.6), (39, 71.4), (-18.6, 71.4)])
    for poly, h in ((P, 16.6), (Q, 17.6)):
        ring = list(shapely.geometry.polygon.orient(poly).exterior.coords)
        for a, b in zip(ring, ring[1:]):
            if a[1] < 10 and b[1] < 10 or (a[0] == b[0] == -18.6):
                continue
            with k.along(a, b) as L:
                n = max(1, round(L / 8.0))
                if k.lod == 2:
                    with k.use("orange"):
                        k.wall(L, h + 1, z=-1)
                    with k.use("glass"):
                        quads(k, [[(L * i / n + 1.3, -0.12, 1.5), (L * (i + 1) / n - 1.3, -0.12, 1.5), (L * (i + 1) / n - 1.3, -0.12, h - 1.6), (L * i / n + 1.3, -0.12, h - 1.6)] for i in range(n)])
                    continue
                for i in range(n):
                    with k.at(L * i / n):
                        stamp(k, north_bay, round(L / n, 2), h)
        with k.use("green"):
            sweep(k, [(0, h - 0.9), (0.4, h - 0.85), (0.4, h + 0.15), (-0.3, h + 0.2)], ring[:-1], True)
        with k.use("tar"):
            k.flat(poly, h)
        x0, y0, x1, y1 = poly.bounds
        with k.use("glass"):
            for y in np.arange(y0 + 14, y1 - 8, 18.0):
                k.box(min(x1, 60) - x0 - 14, 5.0, 2.0, (min(x1, 60) + x0) / 2, y, h)
        with k.use("roof"):
            for y in np.arange(y0 + 14, y1 - 8, 18.0):
                k.box(min(x1, 60) - x0 - 13, 6.0, 0.35, (min(x1, 60) + x0) / 2, y, h + 2.0, bottom=True)


def north_bay(k, w, h):
    """Brick pier and a high field of green steel glazing."""
    with k.use("orange"):
        panel(k, w, h + 1, [rect(w / 2 + 0.9, 1.4, w - 2.6, h - 3.0)], 0.3, z=-1, reveal="green")
    if k.lod == 0:
        with k.use("green"):
            for z in np.linspace(1.4, h - 1.6, 5):
                k.box(w - 2.6, 0.2, 0.2, w / 2 + 0.9, 0.12, z, bottom=True)
            for i in range(4):
                k.box(0.16, 0.2, h - 3.0, w / 2 + 0.9 + (i - 1.5) * (w - 2.8) / 3, 0.12, 1.4, top=False)


# ---- chimneys -------------------------------------------------------------------------------------------------------------------------------------

def platform(k, r, z, w=0.9, n=12):
    """Ring to stand on around a chimney, with a railing."""
    if k.lod == 2:
        return
    with k.use("iron"), k.nocollide():
        k.lathe([(r, z - 0.05), (r + w, z), (r + w, z + 0.12), (r, z + 0.12)], n, crease=20)
        if k.lod == 0:
            p = [((r + w) * math.cos(2 * math.pi * i / n), (r + w) * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
            k.tube([(x, y, z + 1.15) for x, y in p], 0.04, 4)
            for x, y in p[:-1]:
                k.beam((x, y, z), (x, y, z + 1.15), 0.05, caps=False)


def thin_chimney(k, helix):
    """Steel chimney, 50 m high, with a platform, a rain cap and, on two of them, wind strakes."""
    n = (14, 8, 5)[k.lod]
    with k.use("steel"):
        k.lathe([(1.12, 15), (1.12, 49.0), (1.35, 49.2), (1.35, 50.0), (1.0, 50.0), (1.0, 48.5)], n, crease=30)
        if k.lod == 0 and helix:
            t = np.linspace(0, 2 * math.pi * 3.2, 60)
            for o in (0, math.pi):
                k.tube([(1.2 * math.cos(q + o), 1.2 * math.sin(q + o), 24 + 22 * q / t[-1]) for q in t], 0.09, 4)
    platform(k, 1.12, 45.5); platform(k, 1.12, 27.0)
    if k.lod < 2 and not helix:
        with k.use("iron"):
            k.lathe([(0, 50.6), (1.5, 50.75), (0, 51.3)], n, crease=30)


def mast(k):
    """Guyed lattice mast in red and white bands that carries the steel flues of the gas turbines."""
    s, bands = 3.1, 12
    hb = MAST_H / bands
    corners = [(-s, -s), (s, -s), (s, s), (-s, s)]
    if k.lod < 2:
        with k.use("grey"):
            k.lathe([(1.35, 0), (1.35, MAST_H - 1)], 10 if k.lod == 0 else 6, 0.4, 0.3)
        with k.use("rust"):
            k.lathe([(0.7, 0), (0.7, MAST_H - 4)], 8 if k.lod == 0 else 5, -1.7, -1.4)
    for b in range(bands):
        z0, z1 = b * hb, (b + 1) * hb
        with k.use("red" if b % 2 else "white"), k.nocollide():
            if k.lod == 2:
                k.box(2 * s, 2 * s, hb, 0, 0, z0, top=b == bands - 1)  # far away a closed line is steadier than thin bars
                continue
            for x, y in corners:
                k.beam((x, y, z0), (x, y, z1), 0.42 if k.lod == 0 else 0.55, caps=False)
            m = 2
            for i in range(m):
                a, c = z0 + hb * i / m, z0 + hb * (i + 1) / m
                for j in range(4):
                    p, q = corners[j], corners[(j + 1) % 4]
                    k.beam((*p, a), (*q, a), 0.2, caps=False)
                    k.beam((*p, a), (*q, c), 0.17 if k.lod == 0 else 0.3, caps=False)
                    if k.lod == 0:
                        k.beam((*q, a), (*p, c), 0.17, caps=False)
    with k.use("red"):
        k.lathe([(1.7, MAST_H - 3), (1.9, MAST_H - 2.5), (1.9, MAST_H + 1.0), (1.5, MAST_H + 1.0), (1.5, MAST_H - 2)], 8, 0.4, 0.3, crease=30)
    if k.lod < 2:
        with k.use("iron"), k.nocollide():
            for a in (45, 135, 225, 315):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                for z, r in ((MAST_H * 0.88, 74), (MAST_H * 0.5, 60)):
                    k.cable((s * 1.1 * c, s * 1.1 * d, z), (r * c, r * d, 6.0 if r > 70 else 5.0), 2.0, 0.07 if k.lod == 0 else 0.12, 8, 3)
        with k.use("slab"):
            for a in (45, 135, 225, 315):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                k.box(2.0, 2.0, 6.5, 74 * c, 74 * d, -1)
    with k.use("redlamp"):
        for z in (MAST_H * 0.5, MAST_H + 0.9):
            for x, y in corners:
                k.box(*((0.6, 0.6, 0.7), (1.1, 1.1, 1.1), (2.2, 2.2, 2.2))[k.lod], x * 1.03, y * 1.03, z, bottom=True)


def concrete_chimney(k):
    n = (24, 12, 7)[k.lod]
    r = lambda z: 5.6 - 2.5 * min(1, z / 22) ** 0.75 if z < 22 else 3.1 - 0.25 * (z - 22) / (STACK_H - 22)
    zs = [-1, 0, 5, 10, 16, 22, 40, STACK_H] if k.lod < 2 else [-1, 10, 22, STACK_H]
    with k.use("concrete"):
        k.lathe([(r(max(z, 0)), z) for z in zs] + [(r(STACK_H) - 0.5, STACK_H), (r(STACK_H) - 0.5, STACK_H - 3)], n, crease=30)
    platform(k, 2.9, STACK_H - 1.2, 0.8, 16); platform(k, 3.05, 42, 0.8, 16)
    if k.lod < 2:
        with k.use("rust"):
            k.box(0.7, 0.35, STACK_H - 24, 0, -3.15, 23)
    with k.use("redlamp"):
        for a in (0, 120, 240):
            k.box(0.5, 0.5, 0.6, 3.5 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a)), STACK_H)


def steel_tower(k):
    n = (20, 12, 6)[k.lod]
    with k.use("grey"):
        k.lathe([(3.4, -1), (3.4, 34), (3.7, 34.2), (3.7, 35), (0, 35)], n, crease=30)
    platform(k, 3.6, 34.6, 0.6, 12)


def build(k):
    materials(k)
    hall(k)
    boiler_houses(k)
    control(k)
    north(k)
    for i, y in enumerate((19.6, 32.4, 43.8, 52.7)):
        with k.at(4.1, y):
            stamp(k, thin_chimney, i > 1)
    with k.at(*MAST):
        mast(k)
    with k.at(*STACK):
        concrete_chimney(k)
    with k.at(164.0, 27.0):
        steel_tower(k)
    # work lights
    with k.use("lamp"):
        L = [(-47.6, -50.0, 9.3), (31.4, -50.0, 5.5), (28.6, -33.3, 5.4), (-27.7, -21.0, 5.6), (-87.7, -8, 4.5), (-60, -22.3, 6.0), (-40, -22.3, 6.0)] + [(x, -15.6, 9.6) for x in (15, 35, 55, 75)]
        for x, y, z in L:
            k.box(0.35, 0.35, 0.2, x, y, z, bottom=True)
            k.lamp(x, y, z - 0.3, 16)
    k.flood(-58, -61, 0.5, 90); k.flood(38, -61, 1.4, 90); k.flood(38, -42, 1.4, 60)


if __name__ == "__main__":
    write("kelenfold_power_station", build, info={"name": "Kelenfold power station", "year": 1914, "architect": "Kalman Reichl, Virgil Borbiro"})
