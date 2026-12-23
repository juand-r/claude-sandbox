"""St Anne Church on Batthyany ter, 1740-1761: Italian baroque front with two towers and layered copper helmets.

Sources. Outline from the map: front 22.6 m wide, 44 to 46 m deep, the body widens towards the back. Height of the towers 55 m (Wikipedia), which the photographs only allow
if it is counted to the ball under the cross: photograph 06 (from the opposite bank, almost without perspective) gives the ratios lower storey : upper storey : tower : helmet
= 1.42 : 1 : 0.9 : 1.7, photograph 02 gives storey height : width of the front = 0.51. So: lower cornice 16.0, upper cornice 27.0, eaves of the towers 37.0, ball 55, cross 58.4 m.
All other levels of the front were measured on photograph 02 (31 mm a pixel), the helmets on 02, 03 and 06. The middle bay lies 0.3 m deeper than the tower bays (03).
Guessed: the windows of the long sides behind the towers and the back wall. Left (east) the presbytery is attached, so that side is plain below 9 m.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import arched, export, rect, round_, segmental  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import CLASSIC, PLAIN, STRING, clock, iron_cross, moulding, pilaster, place, relief, scaled, sheet, square_turn, sunburst  # noqa: E402

L1, U1, T1 = 16.0, 27.0, 37.0                                       # top of the lower cornice, upper cornice, tower cornice
ORIGIN = (0.84, -22.56, 0.0, 1.45)                                  # middle of the front and its turn against the site frame
W, D = 11.3, 6.7                                                    # half width of the front, depth of the towers
TX, TY = 7.95, 3.35                                                 # middle of the towers
RIGHT = [(12.12, -22.28), (12.99, 21.87)]                           # long sides from the map
LEFT = [(-12.16, 23.27), (-12.24, 10.8), (-10.71, 10.86), (-10.45, -22.85)]
FOOT = -1.5


def materials(k):
    k.material("plaster", "#d3ccc0", vary=0.16)                     # field of the walls, nearly white
    k.material("lilac", "#b9ada0", vary=0.16)                       # pilasters and entablature, grey-pink
    k.material("stone", "#a59a84", vary=0.24, pattern="ashlar", size=(1.3, 0.6), line=0.008, color2="#7f755f")
    k.material("carved", "#8d8473", vary=0.3)
    k.material("base", "#bfb2a1", vary=0.22)
    k.material("plinth", "#9b9282", vary=0.2, pattern="ashlar", size=(1.4, 0.7), line=0.012, color2="#6f675a")
    k.material("copper", "#75937f", rough=0.65, metal=0.15, pattern="seams", size=(0.62, 1.1), line=0.022, color2="#4c7164", vary=0.34)
    k.material("copper_dark", "#4d7062", rough=0.7, metal=0.15, vary=0.3)
    k.material("tiles", "#5b4a43", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#3f332e", color3="#6d5245", vary=0.3)
    k.material("louvre", "#77603d", pattern="planks", size=(5.0, 0.2), line=0.07, color2="#231c14", vary=0.14)
    k.material("glass", "#2b2d2c", rough=0.12, kind="window", pattern="panes", size=(0.33, 0.42), color2="#7d5d28", line=0.045, lit=0.4)
    k.material("frame", "#8f6b2c", rough=0.6, vary=0.06)
    k.material("door", "#4b2418", rough=0.45, pattern="planks", size=(0.32, 4.0), line=0.012, color2="#2a120c", vary=0.1)
    k.material("gold", "#c9a03c", rough=0.3, metal=0.85, vary=0.05)
    k.material("statue", "#a39c8e", vary=0.24)
    k.material("dial", "#dcdcd6", rough=0.5, vary=0.03)
    k.material("iron", "#2a2723", rough=0.5, metal=0.4)
    k.material("ball", "#6e4a38", rough=0.45, metal=0.5, vary=0.12)
    k.material("sheet", "#6f8f80", rough=0.65, metal=0.15, pattern="seams", size=(0.7, 3.0), line=0.02, color2="#55756a", vary=0.2)


def curve(w, rise, flat=0.0, z=0.0, n=8):
    """Line of a baroque hood from left to right: level ends of length `flat`, an arch between them."""
    a = w / 2 - flat
    t = np.linspace(-1, 1, n + 1)
    mid = [(a * s, z + rise * (1 - s * s) ** 0.75) for s in t]
    return ([(-w / 2, z)] if flat else []) + mid + ([(w / 2, z)] if flat else [])


def window(k, x, z, w, h, hood, kind="low", d=0.16):
    """Frame of a window with its curved hood. -> the opening. hood: height of the hood above the opening."""
    o = {"low": segmental(x, z, w, h, 0.32, n=6), "arch": arched(x, z, w, h, n=8)}[kind]
    if k.lod == 2:
        return o
    with k.use("stone"):
        top = z + h
        if k.lod == 0:
            outer = Polygon([(x - w / 2 - 0.34, z - 0.1), (x + w / 2 + 0.34, z - 0.1), (x + w / 2 + 0.34, top + 0.1), (x + w / 2 + 0.5, top + 0.25)]
                            + [(x + q, r) for q, r in curve(w + 1.0, 0.5, 0.35, top + hood * 0.72)][::-1] + [(x - w / 2 - 0.5, top + 0.25), (x - w / 2 - 0.34, top + 0.1)]).buffer(0)
            relief(k, outer.difference(o[0]), d)
            relief(k, shapely.box(x - 0.22, top - 0.05, x + 0.22, top + hood * 0.9), d + 0.09)
        with k.nocollide():
            moulding(k, [(x + q, r) for q, r in curve(w + 1.35, 0.55, 0.42, top + hood * 0.72, k.seg(8, 4))], scaled(CLASSIC if k.lod == 0 else PLAIN, 0.42, 0.34))
        k.box(w + 1.0, 0.34, 0.2, x, -0.17, z - 0.26, bottom=True)
    return o


def entablature(k, path, z0, z1, out, y=0.0):
    """Architrave, frieze and cornice along a level path (outside on the right)."""
    h = z1 - z0
    if k.lod == 2:
        with k.use("lilac"):
            k.sweep([(0, 0), (0.1, 0), (0.1, h * 0.6), (out, h * 0.72), (out, h), (0, h)], path, z=z0, caps=False)
        return
    with k.use("stone"):
        k.sweep([(0, 0), (0.1, 0), (0.1, h * 0.16), (0.2, h * 0.2), (0.2, h * 0.26), (0, h * 0.28)], path, z=z0, caps=False)
    with k.use("lilac"):
        k.sweep([(0.02, h * 0.27), (0.02, h * 0.62)], path, z=z0, caps=False)
    with k.use("stone"):
        k.sweep([(a * out, b * h * 0.38) for a, b in (CLASSIC if k.lod == 0 else PLAIN)], path, z=z0 + h * 0.62, caps=False)


def outline_path():
    """Line of the entablature in the frame of the front: it breaks forward over the pilasters. From the left side round the front to the right side."""
    half = [(2.75, 0.55), (2.75, 0.22), (4.62, 0.22), (4.62, 0.0), (5.95, 0.0), (5.95, 0.25), (9.9, 0.25), (9.9, 0.0), (W, 0.0), (W, 1.4), (W - 0.25, 1.4), (W - 0.25, D - 1.4), (W, D - 1.4), (W, D)]
    return [(-a, b) for a, b in half[::-1]] + half


def lower_order(k):
    y_mid = 0.55
    # tower bays
    for s in (-1, 1):
        x = s * TX
        with k.at(0, 0.25, 0):
            a, b = sorted((s * 4.6, s * (W - 0.02)))
            o = [window(k, x, 7.0, 2.05, 4.0, 1.45), segmental(x, 0.62, 2.0, 1.95, 0.3, n=5)]
            with k.use("plaster"):
                k.wall(b - a, 13.4 - 3.1, [o[0]], 0.45, a, 3.1, glass="glass", frame="frame", bars=(1, 2), bar=0.09)
            with k.use("base"):
                k.wall(b - a, 3.1 - FOOT, [o[1]], 0.4, a, FOOT, glass="glass", frame="frame", bars=(1, 1), bar=0.08)
            if k.lod == 0:
                with k.use("stone"):
                    relief(k, o[1][0].buffer(0.3, join_style="mitre").difference(o[1][0]).intersection(shapely.box(-20, 0.62, 20, 5)), 0.12)
                    moulding(k, [(x + q, r) for q, r in curve(3.7, 0.42, 0.7, 2.98)], scaled(CLASSIC, 0.34, 0.3))
                    k.box(3.0, 0.3, 0.16, x, -0.15, 0.46, bottom=True)
    # middle bay
    with k.at(0, y_mid, 0):
        o = window(k, 0, 6.8, 2.7, 4.4, 1.3, "arch", 0.2)
        door = arched(0, 0.12, 2.7, 4.2, "door", n=10)
        with k.use("plaster"):
            k.wall(5.5, 13.4 - FOOT, [o, door], 0.6, -2.75, FOOT, glass="glass", frame="frame", bars=(2, 4), bar=0.08, reveal="stone")
        with k.use("base"):
            for s in (-1, 1):
                k.box(1.38, 0.06, 3.1 - FOOT, s * 2.06, -0.03, FOOT)
    # returns between the bays
    for s in (-1, 1):
        with k.use("lilac"):
            for x, y0, y1 in ((2.75, 0.22, 0.55), (4.62, 0.0, 0.25)):
                p = [(s * x, y0, FOOT), (s * x, y1, FOOT), (s * x, y1, 13.4), (s * x, y0, 13.4)]
                if x < 3:
                    k.face(p if s < 0 else p[::-1])
            a, b = sorted((s * 2.75, s * 4.62))
            with k.at(0, 0.22, 0):
                k.wall(b - a, 13.4 - FOOT, (), x=a, z=FOOT)


def portal(k):
    """Door between two columns with curved gable, coat of arms, two sitting figures and St Anne above."""
    with k.at(0, 0.55, 0):
        with k.use("stone"):
            if k.lod < 2:
                ring = Polygon([(-1.75, 0.1), (1.75, 0.1), (1.75, 4.55), (-1.75, 4.55)]).difference(arched(0, 0.1, 2.7, 4.22, n=10)[0])
                relief(k, ring, 0.3)
            for s in (-1, 1):
                k.box(1.15, 0.8, 4.35, s * 2.1, -0.4, FOOT + 1.5)
                k.box(1.2, 1.35, 1.6 + 0.9, s * 2.1, -0.65, FOOT)
                if k.lod == 0:
                    k.lathe([(0.27, 1.0), (0.27, 1.12), (0.2, 1.2), (0.2, 3.5), (0.17, 3.62), (0.27, 3.95), (0.31, 4.1)], 12, s * 2.1, -1.0, 0, crease=40)
                k.box(1.35, 1.45, 0.42, s * 2.1, -0.72, 4.1, bottom=True)
                k.box(1.55, 1.6, 0.16, s * 2.1, -0.8, 4.52, bottom=True)
            if k.lod < 2:
                line = [(q, r) for q, r in curve(3.4, 1.0, 0.0, 4.68, k.seg(10, 5))]
                sheet(k, Polygon([(-1.7, 4.4)] + [(1.7, 4.4)] + line[::-1]), -0.55)
                moulding(k, line, scaled(CLASSIC, 1.25, 0.34))
                for s in (-1, 1):
                    with k.nocollide():
                        k.lathe([(0.12, 0), (0.22, 0.12), (0.14, 0.3), (0.3, 0.62), (0.2, 0.74), (0.02, 0.8)], 8, s * 1.35, -0.45, 5.35, crease=50)
        if k.lod == 0:
            with k.use("carved"), k.nocollide(), k.at(0, -0.68, 4.45):
                k.blobs([(0, 0, 0.45, 0.42, 0.14, 0.42), (-0.45, 0, 0.35, 0.28, 0.1, 0.24), (0.45, 0, 0.35, 0.28, 0.1, 0.24), (0, 0, 0.92, 0.22, 0.1, 0.16), (-0.75, 0, 0.18, 0.2, 0.08, 0.14), (0.75, 0, 0.18, 0.2, 0.08, 0.14)], 0.06, tris=420)
        with k.use("statue"), k.nocollide():
            if k.lod < 2:
                k.statue(1.65, "raised", 0, -0.75, 5.95, tris=900)
                for s in (-1, 1):
                    k.statue(1.35, "seated", s * 2.1, -0.55, 4.66, yaw=s * 25, tris=700)
        with k.use("plinth"):
            k.box(4.9, 1.9, 0.14 - FOOT, 0, -0.95 + 0.3, FOOT)               # threshold


def pilasters(k):
    for lo, hi, cap, foot in ((3.1, 13.4, 1.25, 0.9), (L1, 25.1, 1.25, 1.1)):
        for s in (-1, 1):
            with k.at(0, 0.22, 0):
                pilaster(k, s * 3.52, 1.2, 0.22, lo, hi, cap, foot, "lilac", "carved")
            with k.at(0, 0.25, 0):
                pilaster(k, s * 5.3, 1.3, 0.25, lo, hi, cap, foot, "lilac", "carved")
                pilaster(k, s * 10.6, 1.4, 0.25, lo, hi, cap, foot, "lilac", "carved")
        for s in k.mirrored("x"):
            with k.along((W - 0.25, 0), (W - 0.25, D)):
                for x in (0.72, D - 0.7):
                    pilaster(k, x, 1.42 if x < 1 else 1.4, 0.25, lo, hi, cap, foot, "lilac", "carved")
    with k.use("base"):                                                 # pedestals of the pilasters down to the ground
        for s in (-1, 1):
            k.box(1.3, 0.5, 3.1 - FOOT, s * 3.52, 0.2, FOOT)
            k.box(1.42, 0.5, 3.1 - FOOT, s * 5.3, 0.2, FOOT)
            k.box(1.45, 1.45, 3.1 - FOOT, s * 10.62, 0.68, FOOT)
            k.box(1.45, 1.45, 3.1 - FOOT, s * 10.62, D - 0.7, FOOT)
    with k.use("stone"):
        if k.lod < 2:
            half = [(1.75, 0.55), (2.75, 0.55), (2.75, 0.0), (4.3, 0.0), (4.3, -0.05), (6.0, -0.05), (6.0, 0.25), (TX - 1.85, 0.25)]
            rest = [(TX + 1.85, 0.25), (9.88, 0.25), (9.88, -0.05), (W + 0.05, -0.05), (W + 0.05, D)]
            for part in (half, rest):
                for s in (1, -1):
                    p = [(s * a, b) for a, b in part]
                    k.sweep(scaled(STRING, 0.16, 0.32), p if s > 0 else p[::-1], z=2.88, caps=False)
    with k.use("plinth"):
        if k.lod == 0:
            for s in (-1, 1):
                a, b = sorted((s * 2.8, s * (W + 0.02)))
                k.box(b - a, 0.5, 0.42 - FOOT, (a + b) / 2, 0.13, FOOT)


def upper_order(k):
    """Second storey: tower bays with louvred windows, niche with St Anne and Mary, segment gable with the eye of God."""
    top = 25.1
    for s in (-1, 1):
        a, b = sorted((s * 4.6, s * (W - 0.02)))
        with k.at(0, 0.25, 0), k.use("plaster"):
            o = window(k, s * TX, 18.7, 1.95, 3.9, 1.35, "arch")
            k.wall(b - a, top - L1, [o], 0.35, a, L1, glass="louvre")
        with k.use("lilac"), k.at(0, 0.22, 0):
            a, b = sorted((s * 2.75, s * 4.62))
            k.wall(b - a, top - L1, (), x=a, z=L1)
    with k.use("lilac"):
        for s in (-1, 1):
            p = [(s * 2.75, 0.22, FOOT), (s * 2.75, 0.55, FOOT), (s * 2.75, 0.55, U1), (s * 2.75, 0.22, U1)]
            k.face(p if s < 0 else p[::-1])
    with k.at(0, 0.55, 0):
        niche = arched(0, 16.3, 1.9, 5.1, "open", n=10)
        with k.use("plaster"):
            k.wall(5.5, top - L1, [niche] if k.lod < 2 else [], 0.05, -2.75, L1)
        if k.lod == 2:
            return
        with k.use("stone"):                                            # half-round niche
            m = k.seg(10, 5)
            t = np.linspace(0, math.pi, m + 1)
            ring = [(0.95 * math.cos(a), 0.85 * math.sin(a)) for a in t]
            for p, q in zip(ring[:-1], ring[1:]):
                k.face([(p[0], p[1], 16.3), (p[0], p[1], 20.45), (q[0], q[1], 20.45), (q[0], q[1], 16.3)])
            rows = np.linspace(0, math.pi / 2, k.seg(5, 3))
            for a, b in zip(rows[:-1], rows[1:]):
                for p, q in zip(ring[:-1], ring[1:]):
                    f = lambda c, r: (c[0] * math.cos(r), c[1] * math.cos(r), 20.45 + 0.95 * math.sin(r))
                    pts = [f(p, a), f(q, a), f(q, b), f(p, b)]
                    k.face((pts if b < math.pi / 2 - 1e-6 else pts[:3])[::-1])
            k.face([(p[0], p[1], 16.3) for p in ring])
            for s in (-1, 1):
                pilaster(k, s * 1.62, 0.95, 0.28, 16.0, 21.4, 0.8, 0.8, "stone", "carved")
            k.box(4.3, 0.42, 0.55, 0, -0.21, 21.4)
            k.sweep(scaled(CLASSIC if not k.lod else PLAIN, 0.42, 0.42), [(-2.15, 0), (-2.15, -0.42), (2.15, -0.42), (2.15, 0)], z=21.9, caps=False)
            for s in (-1, 1):                                          # broken gable beside the golden sun
                relief(k, Polygon([(s * 0.95, 22.3), (s * 1.75, 22.3), (s * 1.55, 22.9), (s * 1.6, 23.35), (s * 0.95, 23.35)]), 0.3)
                k.box(1.15, 0.5, 0.16, s * 1.35, -0.25, 23.3, bottom=True)
            k.box(1.75, 1.2, 1.15, 0, -0.05, 16.0)
            k.box(1.45, 1.0, 0.25, 0, -0.05, 17.15)
        with k.use("gold"):
            sunburst(k, 0, 23.35, 1.2, -0.42, 26, 0.72, 0.06)
            sunburst(k, 0, 23.35, 0.5, -0.5, 14, 0.8, 0.04)
        with k.use("statue"), k.nocollide():
            k.statue(3.2, "robe", 0.12, 0.05, 17.4, tris=1700)
            k.statue(1.95, "robe", -0.5, -0.32, 17.4, yaw=-35, tris=800)


def gable(k):
    """Segment gable over the middle bay, with coat of arms, two angels and the triangle in a golden sun."""
    n = k.seg(14, 6)
    half = 4.5
    r = (half ** 2 + 2.0 ** 2) / (2 * 2.0)
    line = [(x, U1 - 0.15 + 2.0 - r + math.sqrt(r * r - x * x)) for x in np.linspace(-half, half, n + 1)]
    with k.at(0, 0.3, 0):
        with k.use("plaster"):
            sheet(k, Polygon([(-half, U1 - 0.3), (half, U1 - 0.3)] + line[::-1]))
        with k.use("stone"):
            moulding(k, line, scaled(CLASSIC if not k.lod else PLAIN, 0.85, 0.62))
        with k.use("sheet"):
            for a, b in zip(line[:-1], line[1:]):
                k.face([(a[0], -0.4, a[1] + 0.68), (b[0], -0.4, b[1] + 0.68), (b[0], 0.9, b[1] + 0.68), (a[0], 0.9, a[1] + 0.68)])
        with k.use("plaster"):
            sheet(k, Polygon([(-half, 21.0), (half, 21.0)] + [(a, b + 0.68) for a, b in line[::-1]]), 0.9, back=True)
        with k.nocollide():
            with k.use("carved"), k.at(0, -0.4, U1 + 0.85):
                k.blobs([(0, 0, 0, 0.85, 0.3, 0.95), (-0.75, 0.05, 0.2, 0.4, 0.2, 0.55), (0.75, 0.05, 0.2, 0.4, 0.2, 0.55), (-0.6, 0, -0.6, 0.4, 0.2, 0.3), (0.6, 0, -0.6, 0.4, 0.2, 0.3), (0, 0, 1.0, 0.45, 0.25, 0.3)], 0.09, tris=500)
                if k.lod == 0:
                    for s in (-1, 1):
                        k.blobs([("cap", s * 1.4, 0.3, 0.25, s * 2.3, 0.3, -0.1, 0.16, 0.12), ("cap", s * 2.3, 0.3, -0.1, s * 3.1, 0.3, -0.45, 0.13, 0.06), (s * 1.8, 0.3, 0.45, 0.2, 0.1, 0.2)], 0.08, tris=160)
            z = U1 + 2.0 + 0.45
            with k.use("stone"):
                k.lathe([(0.5, -0.3), (0.5, 0.25), (0.3, 0.4), (0.26, 0.9), (0.42, 1.15), (0.42, 1.3), (0, 1.3)], 10, 0, 0, z, crease=40)
            with k.use("gold"):
                sunburst(k, 0, z + 2.15, 1.85, 0.0, 22, 0.4, 0.004, both=True)
            with k.use("carved"):
                for back in (False, True):
                    sheet(k, Polygon([(-0.95, z + 1.4), (0.95, z + 1.4), (0, z + 3.0)]), 0.14 if back else -0.14, back)
            with k.use("gold"):
                sheet(k, Polygon([(-0.4, z + 1.7), (0.4, z + 1.7), (0, z + 2.4)]), -0.18)
            with k.use("statue"):
                if k.lod < 2:
                    for s in (-1, 1):                                  # kneeling angels
                        with k.at(s * 2.75, 0.1, line[n // 5][1] + 0.55, yaw=-s * 55, scale=1.15):
                            k.blobs([(0, 0, 1.55, 0.14, 0.16, 0.18), (0, 0.05, 1.05, 0.26, 0.2, 0.34), (0, 0.1, 0.55, 0.32, 0.32, 0.35), ("cap", -0.15, -0.1, 0.4, -0.2, -0.55, 0.3, 0.17, 0.12), ("cap", 0.15, 0, 0.35, 0.2, 0.55, 0.1, 0.17, 0.1),
                                     ("cap", -0.24, 0, 1.25, -0.2, -0.45, 1.35, 0.08, 0.06), ("cap", 0.24, 0, 1.25, 0.2, -0.45, 1.3, 0.08, 0.06), ("cap", -0.15, 0.2, 1.25, -0.55, 0.45, 1.85, 0.1, 0.08), ("cap", -0.55, 0.45, 1.85, -0.6, 0.6, 1.0, 0.13, 0.05),
                                     ("cap", 0.15, 0.2, 1.25, 0.55, 0.45, 1.85, 0.1, 0.08), ("cap", 0.55, 0.45, 1.85, 0.6, 0.6, 1.0, 0.13, 0.05)], 0.055, tris=900)


def tower(k):
    """Belfry above the upper cornice, on its own middle axis; -y is the front."""
    a = 3.32                                                            # half width of the foot
    b = 2.95                                                            # wall between the corner strips
    sq = lambda r: shapely.box(-r, -r, r, r)
    with k.use("lilac"):
        k.prism(sq(a), U1 - 0.6, 29.0)
    with k.use("stone"):
        k.sweep(scaled(STRING, 0.2, 0.3), [(-a, -a), (a, -a), (a, a), (-a, a)], closed=True, z=28.85)
        if k.lod == 0:
            k.frustum(sq(a), 0.1, 0.96, 29.0)
    wavy = lambda half, z: [(-half, z), (-1.6, z), (0.0, z + 0.87), (1.6, z), (half, z)] if k.lod == 2 else [(-half, z), (-1.75, z), (-1.45, z + 0.12)] + [(1.25 * math.cos(t), z + 0.25 + 0.62 * math.sin(t)) for t in np.linspace(math.pi, 0, k.seg(8, 4) + 1)] + [(1.45, z + 0.12), (1.75, z), (half, z)]
    for i in range(4):
        with k.at(yaw=90 * i), k.at(0, -b, 0):
            o = arched(0, 29.35, 1.85, 4.0, n=8)
            with k.use("plaster"):
                k.wall(2 * b, 35.9 - 28.9, [o], 0.3, -b, 28.9, glass="louvre")
            if k.lod == 0:
                with k.use("stone"):
                    relief(k, o[0].buffer(0.3, join_style="mitre").difference(o[0]).intersection(shapely.box(-5, 29.1, 5, 40)), 0.14)
                    relief(k, Polygon([(-0.22, 33.2), (0.22, 33.2), (0.3, 33.95), (-0.3, 33.95)]), 0.24)
                    relief(k, Polygon([(-1.6, 28.9), (1.6, 28.9), (1.25, 28.35), (-1.25, 28.35)]), 0.5)
            for s in (-1, 1):                                          # corner strips
                pilaster(k, s * (b - 0.5), 1.1, 0.18, 28.95, 35.9, 1.05, 0, "lilac", "carved")
            with k.use("lilac"):                                       # frieze with the clock
                top = wavy(b + 0.18, 36.55)
                with k.at(0, -0.18, 0):
                    sheet(k, Polygon([(-b - 0.18, 35.85), (-1.75, 35.85), (-1.3, 35.4), (-0.75, 35.0), (0.75, 35.0), (1.3, 35.4), (1.75, 35.85), (b + 0.18, 35.85)] + top[::-1]).buffer(0))
            with k.use("stone"):
                if k.lod == 0:
                    moulding(k, [(-b - 0.18, 35.82), (-1.75, 35.82), (-1.3, 35.37), (-0.75, 34.97), (0.75, 34.97), (1.3, 35.37), (1.75, 35.82), (b + 0.18, 35.82)], scaled(STRING, 0.14, 0.24), -0.18, ends=False)
            clock(k, 0, 36.05, 0.98, -0.22)
    # cornice that rises over the clocks, one closed line round the tower
    c = b + 0.18
    prof = scaled(CLASSIC if k.lod == 0 else PLAIN, 0.62, 0.62)
    with k.use("stone"):
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -c, 0):
                line = wavy(c, 36.45)
                P = np.asarray(line)
                pt = lambda j, q: (P[j][0] + (prof[q][0] * (-1 if j == 0 else 1) if j in (0, len(P) - 1) else 0), -prof[q][0], P[j][1] + prof[q][1])
                for j in range(len(P) - 1):
                    for q in range(len(prof) - 1):
                        k.face([pt(j, q), pt(j + 1, q), pt(j + 1, q + 1), pt(j, q + 1)])
    # copper apron from the wavy edge up to the neck
    e = c + 0.56
    neck = 1.95
    with k.use("copper"):
        for i in range(4):
            with k.at(yaw=90 * i):
                line = wavy(e, 37.05)
                for (x0, z0), (x1, z1) in zip(line[:-1], line[1:]):
                    def row(x, z):
                        f = x / e
                        return [(x, -e, z), (f * 2.75, -2.75, 37.75 + (z - 37.05) * 0.55), (f * neck, -neck, 38.75)]
                    p, q = row(x0, z0), row(x1, z1)
                    for u in range(2):
                        k.face([p[u], q[u], q[u + 1], p[u + 1]])
    with k.use("copper_dark"):
        square_turn(k, [(2.05, 38.62), (2.05, 38.95), (1.8, 39.15), (1.72, 39.55), (1.72, 39.85), (2.15, 40.1), (2.15, 40.25)] if not k.lod else [(2.0, 38.6), (1.75, 39.5), (2.15, 40.25)], 0.16)
    with k.use("copper"):                                               # the big cushion
        t = np.linspace(-0.62, 0.86, k.seg(9, 4)) * math.pi / 2
        square_turn(k, [(2.1, 40.2, 0.5)] + [(2.02 + 0.98 * math.cos(a), 41.55 + 1.28 * math.sin(a), 0.62) for a in t] + [(2.0, 42.85, 0.5), (1.3, 42.95, 0.3)], 0.22, crease=60)
    lantern(k)
    with k.use("carved"), k.nocollide():
        if k.lod < 2:
            for i in range(4):                                         # vases at the corners
                with k.at(yaw=45 + 90 * i), k.at(0, -(a - 0.35) * math.sqrt(2), 28.95):
                    k.lathe([(0.3, 0), (0.3, 0.3), (0.16, 0.45), (0.36, 0.95), (0.42, 1.3), (0.25, 1.42), (0.4, 1.75), (0.28, 2.1), (0, 2.3)], 8, crease=50)


def lantern(k):
    """Open lantern with four arches and scrolls at its corners, stepped spire, ball and cross."""
    with k.use("copper"):
        if k.lod == 2:
            square_turn(k, [(1.25, 42.9), (1.0, 46.6), (1.35, 46.9), (0.85, 48.2), (0.42, 52.8), (0.14, 53.6), (0.1, 55.0)], 0.1)
        else:
            k.box(2.6, 2.6, 0.3, 0, 0, 42.85)
            r, w = 1.12, 0.42
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k.box(w, w, 3.3, sx * (r - w / 2), sy * (r - w / 2), 43.1)
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -r, 0):
                    k.plate(shapely.box(-r + w * 0.5, 43.1, r - w * 0.5, 46.4).difference(arched(0, 43.15, 1.25, 2.5, n=6)[0]), w)
                    if k.lod == 0:
                        relief(k, Polygon([(-0.18, 45.45), (0.18, 45.45), (0.24, 46.0), (-0.24, 46.0)]), 0.2)
                        line = [(-r - 0.1, 46.35), (-0.75, 46.35)] + [(0.65 * math.cos(t), 46.4 + 0.42 * math.sin(t)) for t in np.linspace(math.pi, 0, 7)] + [(0.75, 46.35), (r + 0.1, 46.35)]
                        moulding(k, line, scaled(CLASSIC, 0.42, 0.36))
                        sheet(k, Polygon([(-r, 46.3), (r, 46.3), (r, 46.7), (0.6, 46.7), (0.4, 46.95), (-0.4, 46.95), (-0.6, 46.7), (-r, 46.7)]), -0.02)
                with k.at(yaw=45 + 90 * i), k.at(0, -r * 1.3, 0):    # scroll that leans on the corner
                    if k.lod == 0:
                        s = [(0.0, 43.1), (0.95, 43.1), (1.02, 43.4), (0.9, 43.75), (0.6, 43.85), (0.42, 44.2), (0.3, 44.9), (0.36, 45.4), (0.55, 45.7), (0.5, 46.2), (0.0, 46.3)]
                        with k.at(-0.16, 0, 0, yaw=-90):
                            k.plate(Polygon(s), 0.32)
                        k.box(0.5, 0.75, 0.32, 0, -0.1, 46.3)
            # inner sides of the piers are closed by the walls; ceiling
            k.flat(shapely.box(-r, -r, r, r), 46.3, up=False)
            square_turn(k, [(1.32, 46.6), (1.5, 46.72), (1.5, 46.85), (1.12, 47.35), (1.05, 47.75), (1.3, 47.95), (1.3, 48.1), (1.0, 48.25), (0.98, 48.4), (0.62, 50.7), (0.68, 50.78), (0.66, 50.92), (0.56, 51.0), (0.32, 52.85), (0.46, 53.05),
                            (0.46, 53.25), (0.24, 53.4), (0.12, 54.3), (0.1, 54.9)] if k.lod == 0 else [(1.45, 46.6), (1.1, 47.5), (1.3, 48.0), (0.62, 50.7), (0.34, 52.9), (0.45, 53.2), (0.1, 54.6)], 0.24, crease=25)
    with k.use("ball"):
        k.lathe([(0.1, 0), (0.36, 0.2), (0.47, 0.5), (0.5, 0.56), (0.47, 0.62), (0.34, 0.95), (0.1, 1.12), (0, 1.12)], 12, 0, 0, 54.6, crease=50)
    iron_cross(k, 2.75, 0, 0, 55.65, 0.1)


def body(k):
    """Nave behind the towers in the site frame: long sides with pilasters and windows, back wall, hipped tile roof."""
    sides = [(*RIGHT, 1), (LEFT[0], LEFT[1], 0), (LEFT[1], LEFT[2], 2), (LEFT[2], LEFT[3], 0), (RIGHT[1], LEFT[0], 3)]
    for p, q, kind in sides:
        with k.along(p, q) as L:
            start = D if kind == 1 else 0.0
            end = L - D if q == LEFT[3] else L
            bays = {1: 5, 0: 3, 2: 0, 3: 3}[kind]
            if L < 15:
                bays = 1 if kind == 0 else 0
            xs = [start + (end - start) * (i + 0.5) / bays for i in range(bays)]
            o = []
            with k.at(0, 0.25, 0):
                for x in xs:
                    if kind == 1:
                        o += [window(k, x, 7.0, 2.05, 4.0, 1.45)]
                    else:
                        o += [segmental(x, 7.6, 2.0, 3.6, 0.3, n=5)]
                if kind == 1:
                    o.append(rect(xs[2], 0.15, 1.7, 3.0, "door"))
                with k.use("plaster"):
                    k.wall(end - start, 13.4 - 3.1, [w for w in o if w[1] == "window"], 0.4, start, 3.1, glass="glass", frame="frame", bars=(1, 2), bar=0.09)
                with k.use("base"):
                    k.wall(end - start, 3.1 - FOOT, [w for w in o if w[1] == "door"], 0.4, start, FOOT)
                if kind in (1, 3) and k.lod < 2:
                    with k.use("stone"):
                        k.sweep(scaled(STRING, 0.14, 0.3), [(start, 0), (xs[2] - 1.0 if kind == 1 else end, 0)], z=2.9, caps=False)
                        if kind == 1:
                            k.sweep(scaled(STRING, 0.14, 0.3), [(xs[2] + 1.0, 0), (end, 0)], z=2.9, caps=False)
                            if k.lod == 0:
                                relief(k, o[-1][0].buffer(0.28, join_style="mitre").difference(o[-1][0]).intersection(shapely.box(0, 0.1, 99, 9)), 0.14)
                                k.box(2.4, 0.5, 0.15 - FOOT, xs[2], -0.2, FOOT)
                if kind in (1, 3):
                    for i in range(bays + 1):
                        x = start + (end - start) * i / bays
                        x = min(max(x, start + 0.65), end - 0.65)
                        pilaster(k, x, 1.15, 0.22, 3.1, 13.4, 1.25, 0.9, "lilac", "carved")
                        with k.use("base"):
                            k.box(1.25, 0.28, 3.1 - FOOT, x, -0.14, FOOT)
    a = np.array(RIGHT[0]) + (np.array(RIGHT[1]) - RIGHT[0]) * (D / 44.2)
    b = np.array(LEFT[2]) + (np.array(LEFT[3]) - LEFT[2]) * ((33.7 - D) / 33.7)
    path = [tuple(a), RIGHT[1], LEFT[0], LEFT[1], LEFT[2], tuple(b)]
    entablature(k, path, 13.4, L1, 0.85)
    # roof: ridge under the upper cornice, hip at the back
    e = 0.8
    r = [(a[0] + e, a[1]), (RIGHT[1][0] + e, RIGHT[1][1] + e), (LEFT[0][0] - e, LEFT[0][1] + e), (b[0] - e, b[1])]
    zr = 26.1
    m0, m1 = (0.75, -22.0), (0.45, 11.5)
    with k.use("tiles"):
        za = L1 - 0.02
        k.face([(*r[0], za), (*r[1], za), (*m1, zr), (0.75, float(a[1]), zr)])
        k.face([(*r[1], za), (*r[2], za), (*m1, zr)])
        k.face([(*r[2], za), (*r[3], za), (0.75, float(b[1]), zr), (*m1, zr)])
        z4 = zr - (zr - za) * 4.7 / 12.1
        k.face([(0.75 + 4.7, float(a[1]), z4), (0.75, float(a[1]), zr), (0.75, -21.5, zr), (0.75 + 4.7, -21.5, z4)])
        k.face([(0.75 - 4.7, float(b[1]), z4), (0.75 - 4.7, -21.5, z4), (0.75, -21.5, zr), (0.75, float(b[1]), zr)])
        if k.lod == 0:
            with k.nocollide():
                k.tube([(0.75, float(a[1]) + 0.2, zr), (*m1, zr)], 0.16, 6)
                for c in (r[1], r[2]):
                    k.tube([(*m1, zr), (*c, za + 0.05)], 0.15, 6)


def build(k):
    materials(k)
    x, y, z, yaw = ORIGIN
    with k.at(x, y, z, yaw=yaw):
        lower_order(k)
        pilasters(k)
        portal(k)
        entablature(k, outline_path(), 13.4, L1, 0.9)
        upper_order(k)
        entablature(k, outline_path(), 25.1, U1, 0.8)
        gable(k)
        with k.use("sheet"):                                            # covering of the two cornices
            for s in (-1, 1):
                lo, hi = sorted((s * 4.6, s * (W + 0.05)))
                k.flat(shapely.box(lo, 0.1, hi, D + 0.05), U1 + 0.02)
        # sides and backs of the towers below the belfry
        for s in k.mirrored("x"):
            with k.along((W - 0.25, 0), (W - 0.25, D)):
                o = window(k, D / 2, 18.7, 1.6, 3.9, 1.35, "arch")
                with k.use("plaster"):
                    k.wall(D, 25.1 - L1, [o], 0.35, 0, L1, glass="louvre")
                o = window(k, D / 2, 7.0, 1.7, 4.0, 1.45)
                with k.use("plaster"):
                    k.wall(D, 13.4 - 3.1, [o], 0.4, 0, 3.1, glass="glass", frame="frame", bars=(1, 2), bar=0.09)
                with k.use("base"):
                    k.wall(D, 3.1 - FOOT, (), z=FOOT)
            with k.use("plaster"):
                k.face([(W, D, L1 - 0.6), (4.6, D, L1 - 0.6), (4.6, D, U1), (W, D, U1)])
                k.face([(4.62, D, 20.0), (4.62, 0.3, 20.0), (4.62, 0.3, U1), (4.62, D, U1)])
        for s in (-1, 1):
            with k.at(s * TX, TY, 0):
                tower(k)
        # floodlights in the square and on the lower cornice
        for q in (-9, 9):
            k.flood(q, -17, 3.5, 620, (-q * 0.03, 1))
        k.flood(0, -14, 1.0, 260, (0, 1))
        for s in (-1, 1):
            k.flood(s * 19, -4, 22, 260, (-s, 0.4))
            k.flood(s * TX, -7, 27.5, 130, (0, 1)); k.flood(s * (TX - 5.5), TY, 28.5, 30, (s, 0)); k.flood(s * TX, TY + 9, 27.5, 110, (0, -1))
            k.flood(s * TX, TY - 4.5, 41, 22, (0, 1))
        k.lamp(0, -1.4, 3.6, 3)
    body(k)


if __name__ == "__main__":
    light_weight(4.5, 30.0)
    export("st_anne_church", build, **place("st_anne_church"), rays=(64, 32, 24), replaces=["w243689215"], info={"name": "St Anne Church", "year": 1761})
