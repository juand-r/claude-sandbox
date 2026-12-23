"""Inner City Parish Church (Belvarosi plebaniatemplom) on Marcius 15 ter: baroque front with two towers, Gothic choir.

Dimensions
- Plan 31.9 x 49.7 m without the apse, 54.2 m with it: OpenStreetMap w24321885. Towers 8.4 x 8.8 m: its building parts.
- Height of the towers 52 m (56 m in another article): Wikipedia. docs/landmarks.md measures 54.7 m to the tip of the cross; that is used here.
- Storeys of the towers from photograph 02 (22.4 pixels per metre): ledges at 13.5, 22.0 and 29.4 m, foot of the copper helmets 38.6 m; entablature of the front 17.4-20.6 m, gable 27.3-31.0 m.
- Front from photograph 04 (76 pixels per metre): pilasters 1.05 m wide in pairs at 3.3 and 4.9 m from the middle, middle window 1.9 m wide, door 2.3 m.
- Main roof: eaves 16.8 m, ridge 24.6 m; aisles 8.8 and 12.6 m: from photographs 03, 07 and 12. Guessed: the side towards the bridge, the inside of the belfries.

run: python landmarks/inner_city_church.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, export, pointed, rect, segmental  # noqa: E402
from kit.kit import preview  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 913.66, -628.91, 245.5
YF = -26.8                                                         # plane of the front
G = -0.33                                                          # ground before the front
EAVES, RIDGE = 16.8, 24.6
A0, A1 = 8.8, 12.6                                                 # roof of the aisles: eaves, upper edge
TOWER = 11.75                                                      # centre line of the towers


def materials(k):
    k.material("plaster", "#d9cf9c", vary=0.1, rough=0.95)
    k.material("trim", "#cbc9c6", vary=0.09)
    k.material("carved", "#8c8272", vary=0.16)
    k.material("rubble", "#8d8676", pattern="ashlar", size=(0.7, 0.36), line=0.03, color2="#6b6558", color3="#a59c88", vary=0.2, rough=0.95)
    k.material("pier", "#b4ac9b", pattern="ashlar", size=(1.1, 0.42), line=0.015, vary=0.15, color2="#857d6e")
    k.material("tiles", "#7c4735", pattern="tiles", size=(0.18, 0.36), line=0.02, vary=0.18, color2="#6e3525")
    k.material("copper", "#7fae9b", rough=0.6, metal=0.15, pattern="seams", size=(0.7, 1.6), line=0.015, vary=0.16)
    k.material("copperdark", "#55796c", rough=0.6, vary=0.15)
    k.material("shutter", "#2d3a30", pattern="corrugated", size=(0.13, 0.13), vary=0.1, rough=0.7)
    k.material("glass", "#262c2c", kind="window", pattern="panes", size=(0.3, 0.42), color2="#48584c", line=0.035, rough=0.1, lit=0.6)
    k.material("wood", "#5a2f1c", pattern="planks", size=(0.3, 1.1), line=0.02, vary=0.15, rough=0.5)
    k.material("dark", "#1b1916", rough=0.9)
    k.material("gold", "#c9a24a", rough=0.3, metal=0.9, vary=0.05)
    k.material("step", "#a39e92", pattern="ashlar", size=(1.5, 0.16), line=0.01, vary=0.12)
    k.material("iron", "#2c2f2f", rough=0.5, metal=0.5)
    k.material("lampglass", "#ffe9c0", kind="light", lit=1.0, rough=0.3)


def square(a, cut=0.0, x=0.0, y=0.0):
    """Square with half side a, corners cut by `cut`; counter-clockwise."""
    p = [(-a, -a), (a, -a), (a, a), (-a, a)] if not cut else [(-a + cut, -a), (a - cut, -a), (a, -a + cut), (a, a - cut), (a - cut, a), (-a + cut, a), (-a, a - cut), (-a, -a + cut)]
    return [(x + q, y + r) for q, r in p]


def cross(k, h, x=0, y=0, z=0):
    k.box(0.12, 0.1, h, x, y, z)
    k.box(h * 0.52, 0.1, 0.12, x, y, z + h * 0.62, bottom=True)
    if not k.lod:
        for u, v in ((-h * 0.26, h * 0.62 + 0.06), (h * 0.26, h * 0.62 + 0.06), (0, h)):
            k.box(0.24, 0.12, 0.24, x + u, y, z + v - 0.12, bottom=True)


def helmet(k):
    """Copper helmet of a tower, z from 38.6 m: curved skirt, cushion, stepped lantern, small onion, ball and cross."""
    a = 4.75
    prof = [(0.0, 38.55), (-0.62, 39.2), (-1.05, 40.1), (-1.2, 40.9), (-1.05, 41.0), (-1.05, 41.25), (-1.4, 42.3)]
    q = square(a, 0.9)
    with k.use("copper"):
        k.sweep(prof if k.lod < 2 else prof[::3], q, closed=True)
        k.sweep([(0, 42.3), (-0.55, 43.0), (-1.05, 43.35)], square(a - 1.4), closed=True)      # the cut corners have run together here
        k.flat(square(a - 2.4), 43.3)
        if k.lod < 2:
            for r in k.ring(4, 3.35):                              # round windows on the cushion
                with k.at(0, 0, 41.9):
                    p6.disc(k, 0.55, 0.42, 0, 0, 10)
    b = 1.55
    with k.use("copperdark"):
        k.sweep([(0.9, 43.2), (0.9, 43.6), (0.55, 43.75), (0.55, 44.3), (0.2, 44.5), (0, 44.6), (0, 47.0)], square(b, 0.45), closed=True)
        if not k.lod:
            for r in k.ring(4, b):
                k.box(0.28, 0.24, 2.9, -0.95, -0.08, 44.3); k.box(0.28, 0.24, 2.9, 0.95, -0.08, 44.3)
                with k.use("shutter"):
                    k.box(1.15, 0.1, 1.9, 0, -0.03, 44.75)
    with k.use("copper"):
        k.sweep([(0.0, 46.95), (0.75, 47.15), (0.8, 47.35), (0.45, 47.6), (0.1, 48.0), (0.12, 48.5), (-0.05, 49.1), (-0.55, 49.7)] if k.lod < 2 else [(0.0, 46.95), (0.8, 47.35), (-0.05, 49.1), (-0.55, 49.7)], square(b, 0.45), closed=True)
        k.sweep([(0, 49.7), (-0.4, 50.1), (-0.65, 50.7), (-0.75, 51.4)] if k.lod < 2 else [(0, 49.7), (-0.75, 51.4)], square(b - 0.55), closed=True)
    with k.use("gold"):
        k.sphere(0.5, 0, 0, 51.75, 10)
        cross(k, 2.5, 0, 0, 52.2)


def buttress(k, w, d, h, slope=1.5, mat="pier", low=0.0):
    """Buttress on the wall y = 0 with a slanted top, foot at G - 1.5."""
    with k.use(mat):
        a, z0 = w / 2, G - 1.6
        for x, f in ((-a, 1), (a, -1)):
            q = [[x, 0, z0], [x, -d, z0], [x, -d, h - slope], [x, 0, h]]
            k.face(q if f > 0 else q[::-1])
        k.face([[-a, -d, z0], [a, -d, z0], [a, -d, h - slope], [-a, -d, h - slope]])
        with k.use("trim"):
            k.box(w + 0.16, 0.16, 0.16, 0, -d - 0.02, h - slope - 0.12, bottom=True)
            k.face([[-a, -d, h - slope], [a, -d, h - slope], [a, 0, h], [-a, 0, h]])


def hood(k, w, x, z, mat="carved"):
    """Curved ledge over a window."""
    if k.lod == 2:
        return
    t = np.linspace(-1, 1, 7 if not k.lod else 4)
    path = [(x + w / 2 * q, z + 0.32 * (1 - q * q) ** 1.0) for q in t]
    with k.use(mat):
        for (a, b), (c, d) in zip(path[:-1], path[1:]):
            k.face([[a, -0.34, b], [c, -0.34, d], [c, -0.34, d + 0.2], [a, -0.34, b + 0.2]]); k.face([[a, -0.34, b + 0.2], [c, -0.34, d + 0.2], [c, 0, d + 0.26], [a, 0, b + 0.26]]); k.face([[a, 0, b - 0.05], [c, 0, d - 0.05], [c, -0.34, d], [a, -0.34, b]])
        for s, (a, b) in ((-1, path[0]), (1, path[-1])):
            k.face([[a, 0, b - 0.05], [a, -0.34, b], [a, -0.34, b + 0.2], [a, 0, b + 0.26]][::s])


def frame(k, w, h, x, z, mat="carved", key=True, sill=True):
    """Stone frame with curved head round an opening of w x h, sill and keystone."""
    if k.lod == 2:
        return
    with k.use(mat):
        o, i = segmental(x, z, w + 0.44, h + 0.22, rise=w * 0.24 + 0.05)[0], segmental(x, z, w, h, rise=w * 0.24)[0].buffer(0.001)
        s = o.difference(i.union(shapely.box(x - w / 2, z - 1, x + w / 2, z + 0.02)))
        p6.raised(k, s, 0.13)
        if sill:
            k.box(w + 0.8, 0.32, 0.2, x, -0.16, z - 0.2, bottom=True)
        if key and not k.lod:
            k.box(0.3, 0.3, 0.55, x, -0.15, z + h - 0.25, bottom=True)


def tower_face(k, w, front, inner=False):
    """One side of a tower on y = 0, x centred."""
    h = 1.32
    ops = [] if inner else [segmental(0, 15.0, h, 3.3, rise=h * 0.24), segmental(0, 23.4, h, 3.3, rise=h * 0.24)]
    ops.append(segmental(0, 30.9, h + 0.1, 3.9, rise=h * 0.26))
    if front:
        ops.append(arched(0, 6.3, 1.1, 3.9, fill="blind"))
    with k.use("plaster"):
        p6.facade(k, w, 38.0 - (G - 1.5), ops, 0.35, -w / 2, G - 1.5, glass="shutter")
    for x, z, ww, hh in ([] if inner else [(0, 15.0, h, 3.3), (0, 23.4, h, 3.3)]) + [(0, 30.9, h + 0.1, 3.9)]:
        frame(k, ww, hh, x, z, key=False)
    hood(k, 2.5, 0, 35.2)
    if k.lod == 2:
        return
    with k.use("trim"):
        c = w / 2 - 0.55
        for s in (-1, 1):
            for z0, z1 in ((10.8, 13.2), (14.0, 21.7), (22.4, 29.1)):  # corner strips
                k.box(1.1, 0.24, z1 - z0, s * c, -0.12, z0, bottom=not k.lod, top=False)
            k.box(0.86, 0.26, 6.6, s * (w / 2 - 0.5), -0.13, 29.8, top=False)
            k.box(0.86, 0.18, 6.6, s * (w / 2 - 1.42), -0.09, 29.8, top=False)
            with k.use("carved"):
                with k.at(s * (w / 2 - 0.5), 0, 35.6):
                    p6.flat_capital(k, 0.86, 0.26, 0.85)
                if not k.lod:
                    with k.at(s * (w / 2 - 1.42), 0, 35.6):
                        p6.flat_capital(k, 0.86, 0.18, 0.85)


def tower(k):
    w = 8.4
    for i, r in enumerate(k.ring(4, w / 2)):
        tower_face(k, w, i == 0)
    sq = square(w / 2)
    with k.use("trim"):
        for z in (13.2, 21.7, 29.1):
            k.sweep([(0, 0), (0.12, 0.05), (0.34, 0.4), (0.4, 0.5), (0.4, 0.62), (0, 0.72)] if not k.lod else [(0, 0), (0.4, 0.5), (0, 0.7)], sq, closed=True, z=z)
        k.sweep([(0, 0), (0.18, 0.05), (0.18, 0.8), (0.3, 0.9)] if not k.lod else [(0, 0), (0.25, 0.9)], sq, closed=True, z=36.45)
        k.sweep([(0.3, 0), (0.45, 0.25), (0.95, 0.7), (1.02, 0.8), (1.02, 1.02), (0.5, 1.2)] if not k.lod else [(0.3, 0), (1.0, 0.75), (1.0, 1.0), (0.4, 1.2)], sq, closed=True, z=37.35)
        k.sweep([(0, 0), (0.22, 0), (0.22, 1.5), (0, 1.7)], sq, closed=True, z=G)
    with k.use("dark"):
        k.box(w - 1.2, w - 1.2, 5.5, 0, 0, 30.5)
    helmet(k)


def front(k):
    """Middle of the front between the towers, on y = YF."""
    w = 2 * (TOWER - 4.2)
    a = w / 2
    ops = [segmental(0, 9.4, 1.9, 4.15, rise=0.5), arched(0, G + 0.3, 2.3, 4.6, fill="door")]
    for s in (-1, 1):
        ops += [segmental(s * 5.95, 9.4, 1.22, 3.3, rise=0.3), arched(s * 5.95, 4.7, 0.95, 3.4, fill="blind")]
    with k.at(0, YF, 0):
        with k.use("plaster"):
            p6.facade(k, w, 18.6 - (G - 1.5), ops, 0.5, -a, G - 1.5, glass="glass", door="wood")
        for s in (0, -1, 1):
            ww, hh = (1.9, 4.15) if not s else (1.22, 3.3)
            frame(k, ww, hh, s * 5.95, 9.4)
            hood(k, ww + 1.2, s * 5.95, 9.4 + hh + 0.55)
            if s and not k.lod:
                with k.use("carved"):
                    k.box(1.5, 0.3, 0.16, s * 5.95, -0.15, 4.5, bottom=True)
                    p6.raised(k, arched(s * 5.95, 7.4, 1.35, 1.0)[0].difference(arched(s * 5.95, 7.3, 0.95, 0.82)[0]), 0.16)
        pil = [2.75, 4.3] + [a - 0.55]
        for s in (-1, 1):
            for x in pil:
                with k.use("trim"):
                    k.box(1.05, 0.3, 14.6, s * x, -0.15, 1.2, top=False)
                    k.box(1.25, 0.4, 1.7, s * x, -0.2, G - 0.1); k.box(1.2, 0.38, 0.16, s * x, -0.19, G + 1.6)
                with k.use("carved"):
                    if not k.lod:
                        k.box(0.95, 0.26, 0.5, s * x, -0.17, 15.35)
                        for q in (-1, 1):                          # scrolls
                            with k.at(s * x + q * 0.48, -0.42, 16.0, pitch=90):
                                k.cylinder(0.27, 0.36, z=-0.36, n=9)
                        k.box(1.0, 0.42, 0.32, s * x, -0.21, 15.95, bottom=True)
                    k.box(1.25, 0.55, 0.16, s * x, -0.27, 16.26, bottom=True)
        # entablature that steps forward over the pairs of pilasters
        path = []
        for s in (-1, 1):
            pr = [(-a, -0.42), (-a + 1.25, -0.42), (-a + 1.25, -0.08), (-5.05, -0.08), (-5.05, -0.42), (-2.1, -0.42), (-2.1, -0.08)]
            path += pr if s < 0 else [(-x, y) for x, y in pr[::-1]]
        with k.use("trim"):
            pp = [(-a, 0.0), (a, 0.0)] if k.lod == 2 else path
            k.sweep([(-0.4, 0), (0.0, 0.0), (0.05, 0.4), (0.0, 0.45), (0.0, 1.5), (0.22, 1.75)], pp, z=16.42)
            k.sweep([(0.2, 0), (0.45, 0.35), (0.95, 0.75), (1.0, 0.85), (1.0, 1.1), (0.3, 1.45), (-0.5, 1.5)], pp, z=18.15)
        with k.use("copper"):
            k.box(w, 1.5, 0.12, 0, 0.35, 19.6)
        # upper storey between two scrolls
        b = 4.75
        with k.at(0, 0.35, 0):
            with k.use("plaster"):
                p6.facade(k, 2 * b, 27.2 - 19.5, [segmental(0, 21.6, 1.5, 3.5, rise=0.35, fill="blind")], 0.35, -b, 19.5)
                with k.at(0, 0.6, 0, yaw=180):
                    k.wall(2 * b, 27.7 - 19.5, [], x=-b, z=19.5)
                for s in k.mirrored("x"):
                    k.face([(b, 0, 25.0), (b, 0.6, 25.0), (b, 0.6, 27.5), (b, 0, 27.5)])
                for s in (-1, 1):
                    c = [(b, 19.5), (a, 19.5), (a, 21.4), (b + 1.5, 21.6), (b + 0.6, 22.7), (b + 0.25, 24.4), (b, 25.2)]
                    c = shapely.Polygon([(s * x, z) for x, z in c])
                    k.plate(c, 0.5, 0)
                with k.use("trim"):
                    for s in (-1, 1):
                        with k.at(0, -0.12, 0):
                            p6.disc(k, 0.75, 0.2, s * (b + 1.35), 21.9, 14)
                        for x in (2.3, 4.2):
                            k.box(0.8, 0.22, 6.0, s * x, -0.11, 20.2, top=False); k.box(0.95, 0.3, 0.6, s * x, -0.15, 19.55); k.box(0.95, 0.32, 0.3, s * x, -0.16, 26.0, bottom=True)
            frame(k, 1.5, 3.5, 0, 21.6, "trim"); hood(k, 2.6, 0, 25.45, "trim")
            tri = [(-b - 0.1, 0), (b + 0.1, 0), (0, 3.2)]
            with k.use("plaster"):
                with k.at(0, 0, 27.7):
                    k.plate(tri, 0.3, 0.05)
            with k.use("trim"):
                k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.7), (0.5, 0.95), (0.55, 1.1), (0.1, 1.25), (-0.4, 1.25)], [(-b, 0.6), (-b, 0), (b, 0), (b, 0.6)], z=26.6)
                for s in k.mirrored("x"):
                    with k.at(0, 0, 0):
                        d = np.array([b + 0.35, 0, -3.35]); L = np.linalg.norm(d)
                        with k.at(0, -0.1, 31.15, roll=-math.degrees(math.atan2(3.35, b + 0.35))):
                            k.box(L, 0.95, 0.42, L / 2, 0.1, -0.36, bottom=True)
            with k.use("gold"):
                cross(k, 1.8, 0, 0.1, 31.0)
        door_case(k)


def door_case(k):
    """Porch round the door with the Holy Trinity on top."""
    if k.lod == 2:
        return
    z = G
    with k.use("pier"):
        for s in (-1, 1):
            k.box(0.7, 0.55, 0.7, s * 1.72, -0.28, z); k.box(0.5, 0.4, 3.0, s * 1.75, -0.2, z + 0.7, top=False); k.box(0.62, 0.5, 0.45, s * 1.75, -0.25, z + 3.7, bottom=True)
        p6.raised(k, shapely.box(-2.1, z + 4.1, 2.1, z + 5.35).difference(arched(0, z, 2.3, 4.9)[0]), 0.35)
        p6.raised(k, arched(0, z, 2.7, 5.1)[0].difference(arched(0, z - 0.5, 2.3, 5.4)[0]), 0.45)
        k.box(4.9, 0.85, 0.3, 0, -0.42, z + 5.3, bottom=True)
        for s in (-1, 1):                                          # halves of a broken pediment
            with k.at(s * 1.75, -0.35, z + 5.6, roll=-s * 38):
                k.box(1.5, 0.7, 0.3, 0, 0, 0, bottom=True)
        k.box(0.4, 0.55, 0.6, 0, -0.28, z + 4.7, bottom=True)
    if not k.lod:
        with k.use("pier"):
            cloud = ((-0.9, -0.3, 0.35, 0.6, 0.4, 0.4), (0, -0.38, 0.4, 0.7, 0.45, 0.45), (0.9, -0.3, 0.35, 0.6, 0.4, 0.4), (-0.5, -0.3, 0.85, 0.45, 0.35, 0.35), (0.5, -0.3, 0.9, 0.45, 0.35, 0.35))
            k.blobs([(x, y, z + 5.6 + u, a, b, c) for x, y, u, a, b, c in cloud], 0.09, 0.4, 260)
            k.statue(1.9, "seated", -0.55, -0.35, z + 6.3, tris=320); k.statue(1.9, "seated", 0.5, -0.35, z + 6.4, tris=320)
            for s in (-1, 1):
                k.statue(1.6, "wings", s * 1.95, -0.4, z + 5.9, yaw=s * 25, tris=340)
        with k.use("gold"):
            cross(k, 2.0, -0.95, -0.4, z + 6.6)
            for i in range(12):                                    # rays of the Holy Spirit
                t = 2 * math.pi * i / 12
                k.beam((0.0, -0.25, z + 8.75), (0.62 * math.cos(t), -0.25, z + 8.75 + 0.62 * math.sin(t)), 0.05)
    with k.use("step"):
        k.box(4.6, 1.3, 0.8, 0, -0.65, z - 0.65); k.box(5.6, 2.0, 0.8, 0, -1.0, z - 0.8)
    for s in (-1, 1):
        k.lamp(s * 2.5, -0.7, z + 3.4, 7)
        with k.use("iron"):
            k.box(0.08, 0.5, 0.06, s * 2.5, -0.3, z + 3.75, bottom=True)
        with k.use("lampglass"):
            k.box(0.24, 0.24, 0.4, s * 2.5, -0.6, z + 3.3, bottom=True)


def aisle(k, x, y0, y1, ops, piers, mat, side):
    """Low aisle: wall in the plane x with openings, buttresses and roof against the wall of the nave; side -1 left, 1 right."""
    p, q = ((x, y1), (x, y0)) if side < 0 else ((x, y0), (x, y1))
    with k.along(p, q) as L:
        with k.use(mat):
            p6.facade(k, L, A0 - (G - 1.5), [o(L) if callable(o) else o for o in ops], 0.45, 0, G - 1.5, glass="glass", door="wood")
        with k.use("trim"):
            k.sweep([(0, 0), (0.3, 0.2), (0.35, 0.35), (0, 0.4)], [(0, 0), (L, 0)], z=A0 - 0.35)
        for u in piers:
            with k.at(u, 0, 0):
                buttress(k, 0.95, 1.7, 6.4, 1.9)


def body(k):
    """Nave and choir with one roof, aisles, stair turret."""
    x0, x1 = -9.4, 10.2
    apse = [(10.1, 22.9), (4.3, 27.1), (-3.7, 27.1), (-9.4, 22.6)]
    ya = -18.0
    # upper walls: plaster in front, grey stone behind
    with k.along((x0, ya + 14.5), (x0, ya)) as L:
        with k.use("plaster"):
            p6.facade(k, L, EAVES - 9, [segmental(u, 13.2, 1.3, 2.5, rise=0.3) for u in (3.0, 7.0, 11.0)], 0.35, 0, 9.0, glass="glass")
        for u in (1.0, 5.0, 9.0, 13.2):
            with k.at(u, 0, 0), k.use("pier"):
                k.box(1.0, 1.1, 4.9, 0, -0.55, 11.0)
    with k.along((x0, 22.6), (x0, ya + 14.5)) as L:
        with k.use("rubble"):
            p6.facade(k, L, EAVES - 9, [pointed(u, 13.0, 1.5, 2.9) for u in (4.5, 9.5, 14.5)], 0.5, 0, 9.0, glass="glass")
        if not k.lod:
            for u in (2.0, 7.0, 12.0):                             # remains of the tracery of flying buttresses
                with k.at(u, 0, 0), k.use("pier"):
                    k.box(0.7, 0.9, 2.4, 0, -0.45, 12.4); k.pyramid(shapely.box(-0.35, -0.9, 0.35, 0), 1.3, 14.8)
    wall_r = [(x1, 4.0), *apse[:1]]
    with k.along((x1, ya), (x1, 4.0)) as L, k.use("plaster"):
        p6.facade(k, L, EAVES - 9, [segmental(u, 13.2, 1.3, 2.5, rise=0.3) for u in (4.5, 10.0, 15.5)], 0.35, 0, 9.0, glass="glass")
    for a, b, u in ((*wall_r, (3.6, 9.4, 15.2)), (apse[0], apse[1], (3.6,)), (apse[1], apse[2], (4.0,)), (apse[2], apse[3], (3.6,))):
        with k.along(a, b) as L:
            with k.use("rubble"):
                p6.facade(k, L, EAVES - (G - 1.5), [pointed(q, 4.2, 2.0, 9.6) for q in u], 0.6, 0, G - 1.5, glass="glass")
            if not k.lod:
                with k.use("pier"):
                    for q in u:
                        p6.raised(k, pointed(q, 4.2, 2.5, 9.95)[0].difference(pointed(q, 4.1, 2.0, 9.7)[0]), 0.1)
                        with k.at(q, 0.42, 0):                     # tracery: two mullions and a ring
                            for m in (-0.34, 0.34):
                                k.box(0.12, 0.16, 7.3, m, 0, 4.2, top=False)
                            p6.disc(k, 0.55, 0.16, 0, 12.0, 12, 0, 0.36)
                            k.box(2.5, 0.7, 0.2, 0, -0.55, 4.05, bottom=True)
    for i, (a, b) in enumerate(zip([(x1, 4.0), *apse], [*apse, (x0, 22.6)])):
        d = np.array(b) - np.array(a)
        if i < 4:                                                  # stepped buttresses at the corners of the choir
            u = np.array(b, float) if i else np.array(a) + d * 0.99
            c = np.array([0.6, 12.0])
            t = u - c
            with k.at(*u, 0, yaw=math.degrees(math.atan2(t[1], t[0])) + 90):
                buttress(k, 1.1, 2.0, 12.0, 2.4)
    with k.along((x1, 4.0), apse[0]) as L:
        for u in (0.9, 6.5, 12.3):
            with k.at(u, 0, 0):
                buttress(k, 1.0, 1.7, 12.0, 2.4)
    outline = [(x0, ya), (x1, ya), (x1, 22.9), *apse[1:]]
    with k.use("trim"):
        k.sweep([(0, 0), (0.25, 0.1), (0.5, 0.4), (0.55, 0.6), (0, 0.65)] if k.lod < 2 else [(0, 0), (0.55, 0.6)], [(x1, ya), (x1, 22.9), *apse[1:], (x0, ya)], z=EAVES - 0.55)
    # roof: ridge from the front to y = 17, hipped over the apse
    o, m = 0.55, 0.4
    e = [(x0 - o, YF + 1.2), (x1 + o, YF + 1.2), (x1 + o, 23.2), (4.6, 27.7), (-4.0, 27.7), (x0 - o, 22.9)]
    zr = lambda p: [*p, EAVES]
    r0, r1 = [m, YF + 1.2, RIDGE], [m, 17.0, RIDGE]
    with k.use("tiles"):
        k.face([zr(e[1]), zr(e[2]), r1, r0]); k.face([zr(e[2]), zr(e[3]), r1]); k.face([zr(e[3]), zr(e[4]), r1]); k.face([zr(e[4]), zr(e[5]), r1]); k.face([zr(e[5]), zr(e[0]), r0, r1])
    with k.use("dark"):
        k.flat([(p[0], p[1]) for p in e], EAVES, up=False)
        k.face([zr(e[0]), zr(e[1]), r0])
    if k.lod < 2:
        with k.use("tiles"):
            k.beam(r0, r1, 0.3)
        with k.use("gold"):
            cross(k, 1.9, m, 17.0, RIDGE)
    # aisles
    ops = [segmental(u, 5.0, 1.15, 2.6, rise=0.3) for u in (21.0, 25.0, 29.0, 33.0, 37.0)] + [pointed(u, 2.0, 1.4, 3.6) for u in (5.0, 10.0, 15.0)] + [pointed(33.0, 0.42, 1.8, 3.9, fill="door")]
    aisle(k, -15.7, -18.0, 22.1, [o for o in ops if not (o[1] == "window" and abs(o[0].centroid.x - 33) < 0.5)], (2.6, 7.5, 12.5, 17.5, 23.0, 27.0, 31.0, 35.0, 39.0), "pier", -1)
    aisle(k, 14.4, -18.1, 0.0, [segmental(u, 4.6, 1.3, 2.9, rise=0.3) for u in (4.0, 9.0, 14.0)], (1.5, 6.5, 11.5, 17.0), "pier", 1)
    with k.use("tiles"):
        k.face([[-16.2, 22.1, A0], [-16.2, -18.0, A0], [x0, -18.0, A1], [x0, 22.1, A1]])
        k.face([[14.9, -18.1, A0], [14.9, 0.3, A0], [x1, 0.3, A1], [x1, -18.1, A1]])
    with k.use("dark"):                                            # underside of the eaves
        k.face([[-16.2, -18.0, A0 - 0.02], [-16.2, 22.1, A0 - 0.02], [-15.6, 22.1, A0 - 0.02], [-15.6, -18.0, A0 - 0.02]]); k.face([[14.3, -18.1, A0 - 0.02], [14.3, 0.3, A0 - 0.02], [14.9, 0.3, A0 - 0.02], [14.9, -18.1, A0 - 0.02]])
    with k.use("rubble"):
        up = lambda edge, inner: A0 + (A1 - A0) * 0.5 / abs(inner - edge)      # height of the roof over the side wall, half a metre inside its eaves
        k.face([[x0, 22.1, G - 1.5], [-15.7, 22.1, G - 1.5], [-15.7, 22.1, up(-16.2, x0)], [x0, 22.1, A1]])
        k.face([[14.4, 0.0, G - 1.5], [x1, 0.0, G - 1.5], [x1, 0.0, A1], [14.4, 0.0, up(14.9, x1)]])
        t = [(12.4, 0.0), (13.2, 1.7), (12.7, 4.0), (11.2, 4.8), (10.2, 4.8), (10.2, 0.0)]
        k.prism(t, G - 1.5, 13.0)
    with k.use("tiles"):
        k.pyramid(shapely.Polygon(t).buffer(0.25, join_style="mitre"), 2.6, 13.0, (10.4, 2.4)); k.flat(shapely.Polygon(t).buffer(0.25, join_style="mitre"), 13.0, up=False)


def build(k):
    materials(k)
    for s in k.mirrored("x"):
        with k.at(TOWER, YF + 4.2, 0):
            tower(k)
            if k.lod < 2:
                for x in (-3.4, 3.4):
                    with k.at(x, -4.2, 0):
                        buttress(k, 1.5, 1.7, 9.6, 2.6)
                with k.at(4.2, 0, 0, yaw=90):
                    for x in (-3.4, 3.4):
                        with k.at(x, 0, 0):
                            buttress(k, 1.5, 1.7, 9.6, 2.6)
    front(k)
    body(k)
    for x in (-TOWER, -3, 3, TOWER):
        k.flood(x, YF - 13, 0.3, 330, (0, 1))
    k.flood(-28, 0, 0.3, 200, (1, 0)); k.flood(24, 10, 0.3, 200, (-1, 0))


if __name__ == "__main__":
    p6.refine(5.0, 40.0, 0.3, 1)
    if sys.argv[1:2] == ["preview"]:
        views = [((-42, -78, 1.7), (-1, -20, 25), 42), ((0, -52, 1.7), (0, YF, 18), 60), ((40, 62, 8), (0, 0, 16), 48), ((-55, -30, 45), (0, 0, 14), 42), ((3, -34, 1.7), (0, YF, 6), 70)]
        preview(build, sys.argv[2], views, (480, 480), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        export("inner_city_church", build, e=E, n=N, front=FRONT, replaces=["w24321885"], info={"name": "Inner City Parish Church", "local": "Belvárosi plébániatemplom", "year": 1739, "height": 54.7})
