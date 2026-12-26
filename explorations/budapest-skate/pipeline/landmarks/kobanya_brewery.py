"""Old brewery of Kobanya: the brick tower with its copper roof and the block beside it, two factory chimneys, a loading dock with ramps.

The buildings of the map stay (relation r9087984 and its neighbours); this model only adds what they do not show, on ground that is free on the map.
Origin: middle of r9087984; the front looks to Dreher Antal ut (towards -y). z = 0 is the ground at the middle; the yard before the front lies about 0.5 m lower.
Dimensions
  tower      photograph 02, with 9 m for its width as measure (guessed, no plan shows it): eaves 19 m, string courses 8 and 14.3; block beside it 7.1 m wide, 14.3 m high;
             top of the roof 29.4 m: it looks 25.5 m high in the plane of the front, but lies 4.5 m behind it, seen from about 21 m
  chimneys   photograph 08: a red and white one and a lower dark one; heights 46 and 36 m are guessed
Guessed: the places of all parts (no photograph can be tied to the map), the dock and its ramps: they are there for skating and are only typical of the kind of place.

    python landmarks/kobanya_brewery.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_4 as s4
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.shared_ground import Ground

YARD = -0.5
G = Ground(7726.79, -714.13, 17.0, g12.ground("kobanya_brewery"))
TOWER = (-37.0, -53.2)
DOCK = (-26.0, 6.0, -52.6, -47.6)               # x0, x1, y0, y1


def materials(k):
    k.material("brick", "#7d6a55", pattern="brick", size=(0.29, 0.085), color2="#5d5145", vary=0.2, line=0.01)
    k.material("trim", "#66584a", pattern="brick", size=(0.29, 0.085), color2="#4a4138", vary=0.16, line=0.01)
    k.material("plaster", "#aaa08a", rough=0.95, vary=0.2)
    k.material("copper", "#5f7f7c", rough=0.6, metal=0.2, pattern="scales", size=(0.7, 0.55), vary=0.1)
    k.material("glass", "#262b2b", rough=0.2, kind="window", pattern="panes", size=(0.38, 0.45), color2="#4c4a42", line=0.04, lit=0.08)
    k.material("metal", "#4d5351", rough=0.6, metal=0.4, vary=0.1)
    k.material("chimney", "#8a8078", pattern="brick", size=(0.4, 0.12), color2="#6d655e", vary=0.12, line=0.012)
    k.material("red", "#96493c", rough=0.85, vary=0.12)
    k.material("white", "#c3beb3", rough=0.85, vary=0.1)
    k.material("concrete", "#a29d92", rough=0.85, pattern="ashlar", size=(3.0, 1.4), color2="#837e74", vary=0.1, line=0.012)
    k.material("door", "#5b7078", rough=0.6, metal=0.2, pattern="planks", size=(0.3, 3.0), color2="#46565c", vary=0.12, line=0.012)


def segment(x, z, w, h, rise=0.18, n=6):
    """Opening with a flat arch: rise as a share of its width."""
    r = w * rise
    R = (w * w / 4 + r * r) / (2 * r)
    a = math.asin(w / 2 / R)
    return [(x - w / 2, z), (x + w / 2, z), *[(x + R * math.sin(t), z + h - R + R * math.cos(t)) for t in np.linspace(a, -a, n + 1)]]


def blind(k, shape, x, depth=0.22, fill="plaster"):
    """Walled-up window: reveal, plaster, brick arch above. -> hole"""
    with k.use("trim"):
        s4.rim(k, shape, 0, depth)
        if k.lod == 0:                                              # arch of standing bricks
            top = [p for p in shape[2:]]
            c = np.array([x, min(p[1] for p in top) - 0.6])
            out = [tuple(c + (np.array(p) - c) * 1.17) for p in top]
            s8.relief(k, Polygon([*top, *out[::-1]]).buffer(0), 0.1)
    with k.use(fill):
        s4.sheet(k, shape, depth)
    return shape


def face(k, L, levels, rows, pier=1.6):
    """One side of tower or block. levels: heights of the string courses and of the top; rows: lists of openings, one for each storey."""
    holes = [blind(k, o, x) for row in rows for x, o in row] if k.lod < 2 else []
    with k.use("plaster"):
        s4.pierced(k, shapely.box(0, YARD - 0.8, L, levels[-1]), holes)
    with k.use("brick"):
        for x0, x1 in ((0, pier), (L - pier, L)):
            s8.block(k, x0, x1, YARD - 0.8, levels[-1], 0.2)
        s8.block(k, pier, L - pier, YARD - 0.8, 0.9, 0.12)
        for z in levels:
            s8.block(k, pier, L - pier, z - 1.0, z, 0.16)
    if k.lod < 2:
        with k.use("trim"):
            for z in levels:
                s4.string(k, L, z - 0.12, 0.42, 0.3); s4.string(k, L, z - 0.75, 0.28, 0.2)
                if k.lod == 0:
                    for i in range(int(L / 0.5)):
                        s8.block(k, 0.12 + 0.5 * i, 0.36 + 0.5 * i, z - 0.45, z - 0.12, 0.34)


def tower(k):
    w = 9.0
    with k.at(*TOWER, 0):
        for a, b in g12.sides(g12.rect_ring(-w / 2, w / 2, -w / 2, w / 2)):
            with k.along(a, b) as L:
                c = L / 2
                rows = [[(c + d, segment(c + d, 1.4, 1.5, 4.9)) for d in (-1.55, 1.55)],
                        [(c + d, s4.lancet(c + d, 9.0, 1.8, 3.9, 0.5, 5)) for d in (-1.5, 1.5)],
                        [(c + d, s4.lancet(c + d, 14.7, 1.15, 2.2, 0.5, 4)) for d in (-1.75, 0, 1.75)]]
                face(k, L, (8.4, 14.3, 19.0), rows, 1.75)
        with k.use("copper"):
            h = [g12.rect_ring(-q, q, -q, q) for q in (4.95, 0.62)]
            for i in range(4):
                j = (i + 1) % 4
                k.face([[*h[0][i], 19.1], [*h[0][j], 19.1], [*h[1][j], 29.4], [*h[1][i], 29.4]])
            k.flat(h[0], 19.1, up=False)
            k.prism(g12.rect_ring(-0.75, 0.75, -0.75, 0.75), 29.4, 29.7, bottom=True); k.pyramid(g12.rect_ring(-0.7, 0.7, -0.7, 0.7), 0.6, 29.7)
        with k.use("metal"):
            k.lathe([(0.06, 30.1), (0.06, 30.7), (0.22, 30.95), (0.06, 31.2), (0.04, 32.3)], 8)
            if k.lod == 0:                                          # rain pipe
                k.tube([(-2.6, -w / 2 - 0.45, 18.9), (-2.6, -w / 2 - 0.45, YARD)], 0.09, 6)
    # stair tower of sheet metal behind it
    x0, y0 = TOWER[0] + 4.5, TOWER[1] + 0.6
    with k.use("copper"):
        g12.shell(k, x0, x0 + 2.4, y0, y0 + 3.9, 13.0, 24.0)
        k.pyramid(g12.rect_ring(x0 - 0.3, x0 + 2.7, y0 - 0.3, y0 + 4.2), 1.1, 24.0); k.flat(g12.rect_ring(x0 - 0.3, x0 + 2.7, y0 - 0.3, y0 + 4.2), 24.0, up=False)
    if k.lod < 2:
        with k.use("glass"), k.at(x0, y0, 0):
            for z in (15.4, 21.8):
                s4.sheet(k, shapely.box(0.7, z, 1.7, z + 1.2), -0.03)
    # block beside it
    bx0, bx1, by0, by1 = TOWER[0] + 4.5, TOWER[0] + 11.6, TOWER[1] - 3.9, TOWER[1] + 4.7
    for (a, b), n in zip(g12.sides(g12.rect_ring(bx0, bx1, by0, by1)), (2, 2, 2, 0)):
        if n == 0:
            continue
        with k.along(a, b) as L:
            c = L / 2
            rows = [[(c + d, segment(c + d, z, 1.55, h)) for d in (-1.45, 1.45)] for z, h in ((2.6, 3.5), (9.0, 2.9))]
            face(k, L, (8.4, 14.3), rows, 1.0)
    with k.use("metal"):
        k.flat(g12.rect_ring(bx0, bx1, by0, by1), 14.3)
    with k.use("brick"):
        k.box(1.3, 1.3, 1.5, bx1 - 0.65, by0 + 0.65, 14.3)
    with k.use("trim"):
        k.box(1.55, 1.55, 0.25, bx1 - 0.65, by0 + 0.65, 14.9, bottom=True)


def chimney(k, x, y, h, r, bands):
    """Round factory chimney; bands: red and white rings in its upper part. Its foot goes 1.5 m into the ground, which falls to the east."""
    n = 20
    with k.at(x, y, 0):
        with k.use("chimney"):
            k.prism(s4.circle(0, 0, r * 1.55, 8, math.pi / 8), min(-3.6, G(x, y) - 1.5), 4.2)
            z1 = h * 0.52 if bands else h - 1.6
            at = lambda z: r + (0.62 * r - r) * z / h
            k.lathe([(at(4.2), 4.2), (at(z1), z1)], n)
        if bands:
            m = 7
            for i in range(m):
                a, b = z1 + (h - z1) * i / m, z1 + (h - z1) * (i + 1) / m
                with k.use("white" if i % 2 else "red"):
                    k.lathe([(at(a), a), (at(b), b)], n)
        with k.use("metal"):
            t = at(h)
            k.lathe([(at(h - 1.6), h - 1.6), (t + 0.25, h - 1.3), (t + 0.25, h), (t - 0.2, h), (t - 0.2, h - 1.5)], n)
            if k.lod == 0:                                          # iron rings and ladder
                for z in np.arange(8, h - 3, 4.5):
                    k.lathe([(at(z) + 0.05, z), (at(z) + 0.05, z + 0.12)], n)
                for s in (-0.22, 0.22):
                    k.tube([(s, -at(3.0) - 0.7, 3.0), (s, -at(h) - 0.4, h - 1.0)], 0.03, 4)


def dock(k):
    """Loading dock 1.1 m high along the front with a ramp at each end, steel edges, a bank in the middle and three steps."""
    x0, x1, y0, y1 = DOCK
    z, top = YARD, YARD + 1.1
    with k.use("concrete"):
        k.prism(g12.rect_ring(x0, x1, y0, y1), z - 0.8, top)
        for a, b, w0, w1 in ((x0, x0 - 6.6, y0, y1), (x1, x1 + 6.6, y0 + 1.6, y1)):          # ramps, 1 : 6
            f = [[a, w0, top], [b, w0, z], [b, w1, z], [a, w1, top]]
            k.face(f if b > a else f[::-1])
            for w, turn in ((w0, b > a), (w1, b < a)):
                g = [[a, w, z - 0.8], [b, w, z - 0.8], [b, w, z], [a, w, top]]
                k.face(g if turn else g[::-1])
        k.face([[-13.0, y0 - 2.6, z], [-6.0, y0 - 2.6, z], [-6.0, y0, top], [-13.0, y0, top]])                       # bank
        k.face([[-6.0, y0 - 2.6, z], [-6.0, y0, z], [-6.0, y0, top]]); k.face([[-13.0, y0, z], [-13.0, y0 - 2.6, z], [-13.0, y0, top]])
        g12.steps(k, -3.0, 1.0, y0, top, 6, 0.32, sides_too=False)
        k.box(6.0, 0.5, 0.45, -20.0, y0 - 5.0, z)                                                                     # kerb blocks to grind
        k.box(6.0, 0.5, 0.45, -1.0, y0 - 6.0, z)
    with k.use("metal"):
        for a, b in ((x0, -13.0), (-6.0, -3.0), (1.0, x1)):
            k.beam((a, y0, top - 0.04), (b, y0, top - 0.04), 0.1, 0.1)
        for x, y in ((-20.0, y0 - 5.25), (-1.0, y0 - 6.25)):
            k.beam((x - 3, y, z + 0.42), (x + 3, y, z + 0.42), 0.08, 0.08)
        if k.lod < 2:
            for x in (-3.0, 1.0):                                   # rails of the steps
                k.tube([(x, y0 + 0.3, top), (x, y0 + 0.3, top + 0.95), (x, y0 - 1.7, z + 0.95), (x, y0 - 1.7, z)], 0.035, 6)
            for x in (-22.0, -10.0, 3.5):                           # lamps on the wall over the dock
                k.box(0.3, 0.7, 0.18, x, y1 - 0.4, 4.4, bottom=True)
    with k.use("door"):
        for x in (-19.0, -9.5):                                     # sliding doors behind the dock
            k.box(3.4, 0.25, 3.2, x, y1 - 0.12, top)
    with k.use("brick"):                                            # low wall behind the dock that hides the oblique front of the building
        k.box(x1 - x0, 0.6, 4.4, (x0 + x1) / 2, y1 + 0.3, z - 0.8)
    with k.use("concrete"):
        k.box(x1 - x0 + 0.3, 0.9, 0.18, (x0 + x1) / 2, y1 + 0.3, z + 3.6, bottom=True)
    for x in (-22.0, -10.0, 3.5):
        k.lamp(x, y1 - 1.0, 4.1, 30)


def build(k):
    materials(k)
    tower(k)
    chimney(k, -15.0, 36.5, 46.0, 1.9, True)
    chimney(k, 61.5, 18.5, 36.0, 1.6, False)
    dock(k)
    k.lamp(TOWER[0], TOWER[1] - 6.0, 6.0, 40)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("kobanya_brewery", build, smallest=0.4, e=7726.79, n=-714.13, front=17.0, ground=g12.ground("kobanya_brewery"), replaces=[], rays=(48, 24, 16),
                  pads=[([(-44, -60), (16, -60), (16, -47.8), (-44, -47.8)], YARD)],
                  info={"name": "Kőbányai Sörgyár", "name_en": "Kobanya brewery", "year": 1890})
