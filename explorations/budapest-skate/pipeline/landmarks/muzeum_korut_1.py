"""Múzeum körút 1/b and 3, the two houses beside the Hotel Astoria: on the right an office house with bands of windows and of blue-green glass mosaic in a frame of pale stone, a terrace with two dark pergolas
on its roof; on the left a house of about 1900 with round-headed windows over a long balcony, a mansard of sheet zinc, a large arched dormer and a zinc pyramid.

Sources: outlines from the map (w241524022, r3257753): together 39.3 m along Múzeum körút, about 25 m deep. The map puts the wall between the two houses 13.1 m beside the hotel; the photograph of September 2024
(Cabeza2000, CC BY-SA 4.0, camera solved against the hotel) says 20 m and the aerial photograph of 2016 (Lechner Knowledge Center, CC BY 4.0) 20 m, so both houses stand in one model here, each about half of the front.
Heights and axes from the same photograph, error about half a metre; details from it, from 12akd (8 April 2023) and from Derbrauni (16 July 2025).
Left out: the advertisement as high as four storeys that hangs before the right half of number 3 and changes every few months; behind it the windows go on as on the left (inferred). Guessed: ground floors,
which trees and buses hide on all photographs, the rear.

Frame: origin in the middle of both fronts, which lie in y = 0 and look to -y (east-north-east). On the right (+x) stands the hotel, on the left Múzeum körút 5.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

IDS, FRONT, E, N = ["w241524022", "r3257753"], 68.9, 1491.04, -453.46
A, B, C, DEEP = -19.64, 0.14, 19.64, 24.8                                                       # left end, wall between the houses, right end, depth
# ---- number 1/b
FIELDS = [(B + 0.42, B + 5.18), (B + 5.70, B + 13.59), (B + 14.12, B + 18.82)]
ROWS = [(4.75, 7.85), (9.2, 12.05), (13.5, 16.05), (17.3, 19.9), (21.45, 24.35)]
BAND, BEAM, TOP, TERRACE = 3.55, 24.4, 27.15, 28.5
# ---- number 3
AXES = [A + 3.0 + 3.42 * i for i in range(5)]
LEDGE, BALCONY, CORNICE, EAVE, BREAK, RIDGE = 6.35, 19.05, 23.3, 24.1, 27.4, 29.9
ARCH = A + 10.6                                                                                  # middle of the large dormer


def materials(k):
    k.material("frame", "#b59f82", rough=0.8, vary=0.1)
    k.material("mosaic", "#547e90", rough=0.3, pattern="brick", size=(0.36, 0.12), line=0.012, color2="#a0afb5", color3="#7e9dae", vary=0.34)
    k.material("glass", "#48545b", rough=0.08, kind="window", pattern="panes", size=(1.03, 1.9), color2="#8d9292", line=0.07, lit=0.45, sash="transom", inside="home")
    k.material("old", "#4a5258", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.95), color2="#e2dfd6", line=0.09, lit=0.5, sash="transom")
    k.material("shop", "#23282b", rough=0.07, kind="window", pattern="panes", size=(1.6, 2.4), color2="#2e3132", line=0.08, lit=1.0, inside="hall")
    k.material("sill", "#4c5353", rough=0.5, metal=0.3)
    k.material("fascia", "#3a403b", rough=0.6, vary=0.05)
    k.material("board", "#cbbfa8", rough=0.7, vary=0.05)
    k.material("white", "#d9d9d4", rough=0.6, vary=0.05)
    k.material("slats", "#3b302a", rough=0.8, pattern="planks", size=(0.22, 9.0), line=0.06, color2="#15110e", vary=0.1)
    k.material("plaster", "#b3a68c", rough=0.9, vary=0.16)
    k.material("trim", "#c0b49b", rough=0.9, vary=0.12)
    k.material("carved", "#a89a7e", rough=0.92, vary=0.14)
    k.material("zinc", "#848b8a", rough=0.5, metal=0.4, pattern="seams", size=(0.55, 30.0), line=0.05, color2="#646b6a", vary=0.1)
    k.material("sheet", "#8b9291", rough=0.5, metal=0.4, vary=0.1)
    k.material("roof", "#5d544b", rough=0.8, pattern="tiles", size=(0.22, 0.3), line=0.02, color2="#453e37", vary=0.18)
    k.material("iron", "#2a2b2c", rough=0.55, metal=0.4)
    k.material("bars", "#2a2b2c", rough=0.55, metal=0.4, pattern="lattice", size=(0.14, 1.0), line=0.025)
    k.material("rear", "#b0a58f", vary=0.14)
    k.material("flat", "#8a8c8b", rough=0.85, vary=0.12)
    k.material("chimney", "#8a6a57", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)


def pane(k, mat, a, b, z0, z1, y):
    with k.use(mat):
        v.plane(k, s8.box_poly(a, z0, b, z1), y, (a, z0), k.rng.random())


def office(k):
    """Number 1/b: a frame of pale stone round three fields of glass and mosaic."""
    deep = 0.24 if not k.lod else -0.05
    with k.use("frame"):
        v.wall(k, 0, 0, [(s8.box_poly(a, BAND, b, BEAM), "open") for a, b in FIELDS] if k.lod < 2 else [], 0.26, outline=s8.box_poly(B, BAND, C, TERRACE))
        s8.block(k, B, C, BEAM, BEAM + 0.62, 0.16)
        s8.block(k, B, C, TOP + 0.05, TERRACE, 0.1)
    if k.lod == 1:
        deep = 0.2
    for a, b in FIELDS:
        low = BAND
        for z0, z1 in ROWS:
            pane(k, "mosaic", a, b, low, z0, deep - 0.07)
            pane(k, "glass", a, b, z0, z1, deep)
            if not k.lod:
                with k.use("sill"):
                    s8.block(k, a, b, z0 - 0.06, z0 + 0.02, 0.3, deep); s8.block(k, a, b, z1 - 0.02, z1 + 0.05, 0.16, deep)
            low = z1
        if low < BEAM:
            pane(k, "sill", a, b, low, BEAM, deep)
        pane(k, "glass", a + 0.1, b - 0.1, BEAM + 0.68, TOP, -0.06 if k.lod else -0.02)
    # ground floor: panes between dark posts under a dark band for the name
    with k.use("fascia"):
        v.plane(k, s8.box_poly(B, 2.45, C, BAND), -0.12)
        v.plane(k, s8.box_poly(B, v.FOOT, C, 0.25)); v.plane(k, s8.box_poly(B, 0.25, C, 2.45), 0.14)
        k.face([(B, -0.12, BAND), (C, -0.12, BAND), (C, 0, BAND), (B, 0, BAND)]); k.face([(B, 0.15, 2.45), (C, 0.15, 2.45), (C, -0.12, 2.45), (B, -0.12, 2.45)])
        if not k.lod:
            for x in (B + 0.2, B + 5.44, B + 13.85, C - 0.2):
                s8.block(k, x - 0.22, x + 0.22, 0.0, 2.45, 0.02)
    for a, b in ((B + 0.4, B + 5.2), (B + 5.66, B + 13.6), (B + 14.1, C - 0.4)):
        pane(k, "shop", a, b, 0.25, 2.45, 0.12 if not k.lod else -0.02)
    with k.use("board"):                                            # carries the letters, which are in the layer of signs
        k.box(9.4, 0.3, 1.86, B + 9.75, -0.22, 27.2, bottom=True)
    # terrace
    with k.use("flat"):
        k.flat([(B, 0.0), (C, 0.0), (C, 12.5), (B, 12.5)], TERRACE)
    v.rail(k, [(B + 0.1, 0.15), (C - 0.1, 0.15)], 1.0, TERRACE, "bars", "iron", 0.05)
    with k.use("white"):
        k.box(C - B - 5.2, 8.0, 3.1, (B + C) / 2 + 0.6, 8.2, TERRACE)
    pane(k, "glass", B + 4.2, C - 2.6, TERRACE + 0.3, TERRACE + 2.5, 4.15)
    if k.lod == 2:
        return
    for a, b in ((B + 1.0, B + 5.9), (B + 14.8, C - 0.15)):
        with k.use("slats"), k.nocollide():
            k.box(b - a, 3.6, 0.2, (a + b) / 2, 1.95, TERRACE + 2.5, bottom=True)
        with k.use("white"):
            for x in (a + 0.1, b - 0.1):
                for y in (0.3, 3.6):
                    k.beam((x, y, TERRACE), (x, y, TERRACE + 2.5), 0.11)


def old_house(k):
    """Number 3."""
    ops = []
    for x in AXES:
        ops += [(rect(x, 4.3, 1.9, 1.5)[0], "old"), (rect(x, 6.95, 1.25, 2.75)[0], "old"), (rect(x, 11.8, 1.25, 2.0)[0], "old"), (rect(x, 15.85, 1.25, 2.15)[0], "old"),
                (v.arch(x, 20.0, 1.3, 2.45, "old", 6)[0] if k.lod < 2 else rect(x, 20.0, 1.3, 2.3)[0], "old")]
    with k.use("plaster"):
        v.wall(k, 0, 0, ops, 0.26, outline=s8.box_poly(A, 3.7, B, EAVE), reveal="trim")
    with k.use("fascia"):
        v.plane(k, s8.box_poly(A, v.FOOT, B, 3.7))
    with k.use("trim"):
        for x in (A + 0.45, B - 0.45):                              # strips of blocks at both ends
            for z in np.arange(3.9, 18.4, 0.62) if not k.lod else ():
                s8.block(k, x - 0.42, x + 0.42, z, z + 0.52, 0.1)
    for x in AXES:
        pane(k, "shop", x - 1.35, x + 1.35, 0.3, 2.9, -0.05)
    path = [(A, 0.0), (B, 0.0)]
    with k.use("trim"):
        v.course(k, path, 3.55, 0.3, 0.18); v.course(k, path, LEDGE, 0.32, 0.26); v.course(k, path, 10.75, 0.3, 0.2); v.course(k, path, 14.75, 0.24, 0.16)
        v.crown(k, path, CORNICE, EAVE - CORNICE, 0.75, 0.9 if not k.lod else 0.0, w=0.28)
    if k.lod < 2:
        with k.use("trim"):
            k.box(B - A - 0.3, 0.85, 0.24, (A + B) / 2, -0.42, BALCONY - 0.24, bottom=True)
            for x in AXES:
                k.box(1.7, 0.34, 0.16, x, -0.17, 10.0, bottom=True)                              # hoods of the first floor
                s8.sill(k, x, 11.8, 1.6, 0.16, 0.12); s8.sill(k, x, 15.85, 1.6, 0.16, 0.12)
        v.rail(k, [(A + 0.25, 0), (A + 0.25, -0.8), (B - 0.2, -0.8), (B - 0.2, 0)], 1.0, BALCONY, "bars", "iron", 0.05)
    if not k.lod:
        for x in AXES:
            with k.use("carved"):
                s8.relief(k, v.rounded(x, 10.45, 0.9, 0.55, 8), 0.2)
                for s in (-1, 1):
                    s8.relief(k, v.rounded(x + s * 0.42, 10.35, 0.3, 0.3, 6), 0.26)
                    for z in (16.1, 16.9, 17.7):                    # round bosses beside the windows of the third floor
                        s8.relief(k, v.rounded(x + s * 1.02, z, 0.46, 0.46, 8), 0.16)
            with k.use("trim"):
                s8.balusters(k, [(x - 0.7, -0.14), (x + 0.7, -0.14)], 0.72, LEDGE + 0.32, step=0.24, post=9, w=0.2, r=0.07, n=5)
                v.plane(k, v.arch(x, 20.0, 1.3, 2.45, n=6)[0].buffer(0.22, join_style="mitre").difference(v.arch(x, 20.0, 1.3, 2.45, n=6)[0]).intersection(s8.box_poly(x - 2, 20.0, x + 2, 24)), -0.05)
    # mansard, upper roof, dormers
    with k.use("zinc"):
        k.face([(A, 0.25, EAVE), (B, 0.25, EAVE), (B, 1.55, BREAK), (A, 1.55, BREAK)])
        k.face([(A, -0.74, EAVE + 0.01), (B, -0.74, EAVE + 0.01), (B, 0.26, EAVE + 0.01), (A, 0.26, EAVE + 0.01)])
    with k.use("roof"):
        k.face([(A, 1.55, BREAK), (B, 1.55, BREAK), (B, 6.6, RIDGE), (A, 6.6, RIDGE)])
        k.face([(B, 12.5, 26.0), (A, 12.5, 26.0), (A, 6.6, RIDGE), (B, 6.6, RIDGE)])
    with k.use("rear"):
        for x, turn in ((A, 1), (B, -1)):                           # gables of the fire walls
            f = [(x, 12.5, v.FOOT if x == A else 20.0), (x, 0.0, v.FOOT if x == A else 20.0), (x, 0.0, EAVE), (x, 0.25, EAVE), (x, 1.55, BREAK), (x, 6.6, RIDGE), (x, 12.5, 26.0)]
            k.face(f[::turn])
    large_dormer(k)
    if k.lod < 2:
        for x in (AXES[0] + 0.3, AXES[4] + 0.1):
            zinc_dormer(k, x)
        with k.use("zinc"):
            x = ARCH + 3.7
            k.pyramid([(x - 1.75, 0.9), (x + 1.75, 0.9), (x + 1.75, 4.6), (x - 1.75, 4.6)], 4.7, 25.5)
        v.chimneys(k, [(AXES[1], 7.4), (AXES[3] + 1.0, 8.0)], 28.8, 2.3, 0.7, 1.6)


def large_dormer(k):
    """Arched dormer of plaster over the middle: a wide window under a segment with a shield."""
    x, w, z0 = ARCH, 1.95, EAVE
    n = 9 if not k.lod else 4
    top = [(x + w * math.cos(t), z0 + 2.5 + 1.45 * math.sin(t)) for t in np.linspace(0, math.pi, n)]
    face = Polygon([(x - w, z0), (x + w, z0), *top])
    with k.use("plaster"):
        if k.lod == 2:
            v.plane(k, face, 0.0)
        else:
            s8.relief(k, face, 2.6, 2.55)
    if k.lod < 2:
        with k.use("trim"):
            s8.relief(k, face.difference(face.buffer(-0.26)).intersection(s8.box_poly(x - 3, z0 + 2.3, x + 3, 40)), 0.14, -0.05)
    pane(k, "old", x - 1.4, x + 1.4, z0 + 0.45, z0 + 2.3, -0.06)
    if not k.lod:
        with k.use("carved"):
            s8.relief(k, v.rounded(x, z0 + 3.05, 0.75, 0.85, 8), 0.16, -0.05)
            for s in (-1, 1):
                s8.relief(k, v.rounded(x + s * 0.62, z0 + 2.85, 0.5, 0.36, 7), 0.12, -0.05)


def zinc_dormer(k, x):
    y, w, z0 = 0.4, 1.3, EAVE
    top = [(x + w / 2 * math.cos(u), z0 + 1.75 + 0.6 * math.sin(u)) for u in np.linspace(0, math.pi, 7 if not k.lod else 3)]
    ring = [(x + w / 2, z0 + 0.2), *top, (x - w / 2, z0 + 0.2)]
    with k.use("sheet"):
        v.plane(k, Polygon(ring), y)
        for (xa, za), (xb, zb) in zip(ring[:-1], ring[1:]):
            ya, yb = 0.55 + (za - z0) * 1.3 / 3.3, 0.55 + (zb - z0) * 1.3 / 3.3
            k.face([(xa, y, za), (xa, ya, za), (xb, yb, zb), (xb, y, zb)])
    pane(k, "old", x - 0.48, x + 0.48, z0 + 0.4, z0 + 1.75, y - 0.04)


def rear(k):
    """Wings behind the street front, seen only from the air: one level roof round a yard."""
    top, yard = 20.0, [(-7.0, 14.5), (4.0, 14.5), (4.0, 21.0), (-7.0, 21.0)]
    with k.use("flat"):
        for q in _rest([(A, 12.5), (C, 12.5), (C, DEEP), (A, DEEP)], yard):
            k.flat(q, top)
    v.yard(k, yard, top, (1.5, 5.0, 8.5, 12.0, 15.5), 3.0, "rear", glass="old")
    for p, q, n in (((C, DEEP), (A, DEEP), 10), ((A, DEEP), (A, 12.5), 3), ((C, 12.5), (C, DEEP), 3)):
        v.plain(k, p, q, top, n, (1.5, 5.0, 8.5, 12.0, 15.5), 1.2, 1.9, mat="rear", glass="old")
    with k.use("rear"):
        k.face([(B, 12.5, top), (A, 12.5, top), (A, 12.5, 26.0), (B, 12.5, 26.0)]); k.face([(C, 12.5, top), (B, 12.5, top), (B, 12.5, TERRACE), (C, 12.5, TERRACE)])
        k.face([(C, 0.0, v.FOOT), (C, 12.5, v.FOOT), (C, 12.5, TERRACE), (C, 0.0, TERRACE)])
        k.face([(B, 12.5, 24.0), (B, 0.0, 24.0), (B, 0.0, TERRACE), (B, 12.5, TERRACE)])


def _rest(ring, hole):
    return v._parts(Polygon(ring, [hole]))


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    office(k)
    old_house(k)
    rear(k)


if __name__ == "__main__":
    v.main("muzeum_korut_1", build, sys.argv, e=E, n=N, front=FRONT, replaces=IDS, info={"name": "Múzeum körút 1/b és 3", "name_en": "Múzeum körút 1/b and 3", "year": 1900, "architect": ""})
