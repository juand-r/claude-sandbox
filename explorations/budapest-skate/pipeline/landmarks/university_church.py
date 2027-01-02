"""University church (Church of the Nativity of the Virgin), Papnövelde utca 5-7 (1725-1742, András Mayerhoffer; towers finished in 1771): front of two storeys in apricot with cream pilasters and cornices of pale stone,
two towers with green helmets of three steps, gable with a gilded sunburst, statues and the emblem of the Paulines (a raven on a palm between two lions), Virgin in the niche of the middle.

Sources: outline from the map (w24711190): front 25.5 m, its block 10.2 m deep, nave 15.7 m wide, choir with seven sides. Heights and widths from two photographs solved together, mostly within 4 pixels of 1700:
Fred Romero, 8 August 2017 (05, from the corner of Károlyi utca) and Globetrotter19, April 2018 (03, from Károlyi garden, 130 m away; the place in its data lies within 14 m of the solution): lower cornice 19.7,
upper cornice 29.9, tip of the gable 33.3, cornice of the towers 38.3, bulb 41.3 to 44.8, lantern to 49.7, balls 57.4, crosses 60.8 m. In the lower storey the two photographs differ by up to 0.8 m; the mean is used.
Helmet from the side: Globetrotter19, 5 May 2019 (02). Front from straight on: József Rozsnyai, 15 June 2007 (08).
Colours: the church was cleaned and painted from May 2019 to September 2020. All pictures from near are older and show it nearly black; Elekes Andor, 17 February 2026 (15, 16, from Károlyi garden, behind trees)
shows the towers and the upper storey as they are now. The lower storey is painted here in the same colours, which no photograph shows.
Aerial photograph of 2016: one roof of tiles from the gable between the towers to the choir, its rise about a third of its width; the wing of the university meets it at the same height. Eave and ridge (20.8, 27.3)
are set so that they agree with the height data (median 25 m, 21.5 m in the European data); they may be two metres off.
Guessed: the portal (bushes hide it), all walls behind the towers.

Frame: origin in the middle of the front; the fronts of the towers lie in y = 0 and look to -y (north), the middle stands half a metre before them; x = -12.76 is the free side towards Egyetem tér.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_14 as s14  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "w24711190"
E, N, FRONT = 1340.947, -774.336, 349
H, D, MX, MY = 12.76, 10.25, 4.25, -0.5                             # half width and depth of the front block; half width and plane of the middle
STRIP = 0.42                                                         # height of the limestone at the ground
P0, CAP1, FR1, K1, C1 = 2.4, 15.6, 16.9, 18.7, 19.73                # plinth, capitals, frieze, cornice of the lower storey
P2, CAP2, FR2, K2, C2 = 21.1, 27.25, 28.55, 29.2, 29.92             # pedestals, capitals, frieze, cornice of the upper storey
TIP, U, T, TY = 33.3, 9.29, 3.57, 3.5                               # gable; middle and half width of the towers
B0, BC, B1 = 31.2, 36.9, 38.3                                       # bell storey: foot, capitals, cornice
NX0, NX1, EAVE, RIDGE, END = -11.0, 4.7, 20.8, 27.3, 40.5           # nave; end of its ridge
IN, BACK = 5.72, 2.0                                                # inner sides of the towers; back of the front wall between them
WX, WY0, WY1 = 9.4, 33.2, 45.95                                     # end of the wing of the university that belongs to the outline
APSE = [(4.7, 45.9), (2.5, 48.5), (-1.1, 49.95), (-5.25, 49.7), (-9.05, 47.9), (-11.45, 44.5)]


def materials(k):
    k.material("ochre", "#dca569", rough=v.PAINT, vary=0.06)
    k.material("grey", "#dad4c9", rough=v.PAINT, vary=0.05)
    k.material("light", "#ddd8ce", rough=v.PAINT, vary=0.05)
    k.material("dark", "#aea28d", rough=v.PAINT, vary=0.12)
    k.material("pale", "#c3b9a5", rough=v.PAINT, vary=0.1)
    k.material("groove", "#aca491", rough=v.PAINT, vary=0.06)
    k.material("flutes", "#b3a791", rough=v.PAINT, pattern="planks", size=(0.17, 40.0), line=0.05, color2="#776c5a", vary=0.08)
    k.material("carving", "#b9ae99", rough=v.PAINT, pattern="carved", motif="scroll", size=(0.95, 0.8), color2="#7c705d", vary=0.08)
    k.material("leafage", "#c8bda8", rough=v.PAINT, pattern="carved", motif="leaves", size=(0.5, 0.9), color2="#857a66", vary=0.06)
    k.material("black", "#2f2b29", rough=0.6, vary=0.14)
    k.material("robe", "#332f2c", rough=0.6, vary=0.12, pattern="corrugated", size=(0.1, 1.0), strength=1.2)
    k.material("cloak", "#c9c4ba", vary=0.1, pattern="corrugated", size=(0.1, 1.0), strength=1.2)
    k.material("sash", "#6b4636", rough=0.6, vary=0.08)
    k.material("foot", "#b9a394", rough=0.7, pattern="ashlar", size=(1.1, 0.6), line=0.012, color2="#8d7a6d", vary=0.14)   # reddish limestone at the ground
    k.material("portal", "#a89b85", rough=v.PAINT, vary=0.14)                          # bare stone, darker than the painted front
    k.material("glass", "#4a4f50", rough=0.16, kind="window", pattern="panes", size=(0.42, 0.5), color2="#54382a", line=0.05, lit=0.3)
    k.material("louvre", "#583a2d", pattern="planks", size=(5.0, 0.2), line=0.06, color2="#241712", vary=0.12)
    k.material("door", "#43291c", rough=0.5, pattern="paving", size=(0.55, 0.9), line=0.06, color2="#2a1911", vary=0.12)
    k.material("green", "#7ba38e", rough=0.6, metal=0.15, pattern="seams", size=(0.55, 0.8), line=0.025, color2="#56786a", vary=0.18)
    k.material("lappets", "#8ab39e", rough=0.6, metal=0.15, pattern="corrugated", size=(0.3, 1.0), strength=1.1, vary=0.16)
    k.material("shade", "#41594e", rough=0.6, metal=0.15, vary=0.2)
    k.material("slats", "#4d6b5e", pattern="planks", size=(5.0, 0.2), line=0.06, color2="#22302a", vary=0.12)
    k.material("tiles", "#8a5340", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#643b2d", color3="#9c6650", vary=0.24)
    k.material("plaster", "#b3a993", vary=0.14)
    k.material("dial", "#d3d0c6", rough=0.4, vary=0.04)
    k.material("iron", "#26272a", rough=0.55, metal=0.4, vary=0.08)
    k.material("gold", "#b48f3e", rough=0.35, metal=0.7, vary=0.08)


def pilaster(k, a, b, z0, cap, top, mat, capmat, foot, footmat):
    """Pilaster from a to b with a sunk field, a high foot and a carved capital."""
    if k.lod == 2:
        with k.use(mat):
            v.plane(k, s8.box_poly(a, z0, b, top), -0.08)
        return
    with k.use(mat):
        s8.block(k, a, b, z0 + foot, cap, 0.3)
    with k.use(footmat):
        s8.block(k, a - 0.12, b + 0.12, z0, z0 + foot, 0.42)
    with k.use(capmat):
        if k.lod:
            s8.block(k, a - 0.1, b + 0.1, cap, top, 0.45)
            return
        m, w = (a + b) / 2, b - a
        s8.block(k, a - 0.05, b + 0.05, cap - 0.05, cap + 0.08, 0.4)
        if mat == "grey":                                           # fluted neck, two rolled volutes, a garland between them, a rosette
            with k.use("flutes"):
                s8.block(k, a, b, cap + 0.08, top - 0.62, 0.36)
            s8.block(k, a - 0.06, b + 0.06, top - 0.62, top - 0.2, 0.42); s8.block(k, a - 0.24, b + 0.24, top - 0.22, top, 0.6)
            for x in (a + 0.06, b - 0.06):
                s8.relief(k, v.rounded(x, top - 0.55, 0.68, 0.66, 11), 0.56); s8.relief(k, v.rounded(x, top - 0.55, 0.44, 0.42, 9).difference(v.rounded(x, top - 0.55, 0.26, 0.24, 7)), 0.63)
            v.festoon(k, m, top - 0.5, w - 0.72, 0.22, 0.56, 0.17, n=6, ribbons=False); s8.relief(k, v.rounded(m, top - 0.2, 0.34, 0.3, 8), 0.68)
        else:
            with k.at(m, 0, cap + 0.08):
                s8.capital(k, 0.36, top - cap - 0.08, half=w / 2 * 0.86)
    with k.use("groove" if mat == "grey" else mat):
        q = s8.box_poly(a + 0.28, z0 + foot + 0.3, b - 0.28, cap - 0.35)
        v.plane(k, q.difference(q.buffer(-0.07, join_style="mitre")), -0.31)


def wave_hood(k, x, z, w, d=0.55, t=0.32, rise=0.6, mat="dark"):
    """Curved hood that rises in the middle and swings out at the ends."""
    if k.lod == 2:
        return
    a, n = w / 2, 10 if not k.lod else 4
    c = [(x + a * q, z + rise * (0.5 + 0.5 * math.cos(math.pi * min(1, abs(q) * 1.25)))) for q in np.linspace(-1, 1, n + 1)]
    with k.use(mat):
        s8.relief(k, Polygon(c + [(p, q + t * 0.7) for p, q in c[::-1]]), d * 0.72)
        s8.relief(k, Polygon([(p, q + t * 0.7) for p, q in c] + [(p, q + t) for p, q in c[::-1]]), d)


def framed(k, x, z0, z1, w, mat, rise=0.35, hood=1.0, apron=0.0):
    """Window with a flat curved head in a black frame with a hood and a carved panel under the sill. Returns the opening; what stands out is drawn by the second call of dress()."""
    return v.seg(x, z0, w, z1 - z0, rise, mat, 5 if not k.lod else 3), (x, z0, z1, w, hood, apron)


def dress(k, op, info):
    x, z0, z1, w, hood, apron = info
    if k.lod == 2:
        return
    with k.use("dark"):
        ring = op[0].buffer(0.42, join_style="mitre").difference(op[0])
        s8.relief(k, ring if not k.lod else ring.simplify(0.1), 0.18)
        s8.block(k, x - w / 2 - 0.62, x + w / 2 + 0.62, z0 - 0.42, z0 - 0.12, 0.42)
        if apron and not k.lod:
            a = w / 2 + 0.3
            low = [(-1.0, 0), (-0.98, 0.35), (-0.82, 0.62), (-0.64, 0.55), (-0.5, 0.78), (-0.28, 0.72), (-0.14, 0.95), (0, 1.02), (0.14, 0.95), (0.28, 0.72), (0.5, 0.78), (0.64, 0.55), (0.82, 0.62), (0.98, 0.35), (1.0, 0)]
            with k.use("carving"):
                s8.relief(k, [(x + a * p, z0 - 0.42 - apron * q) for p, q in low], 0.2)
        if not k.lod:                                               # ears beside the head of the frame, keystone
            for q in (-1, 1):
                s8.block(k, x + q * (w / 2 + 0.5) - 0.14, x + q * (w / 2 + 0.5) + 0.14, z1 - 0.75, z1 + 0.05, 0.17)
            s8.relief(k, [(x - 0.17, z1 - 0.08), (x + 0.17, z1 - 0.08), (x + 0.26, z1 + 0.5), (x - 0.26, z1 + 0.5)], 0.3)
            for q in (-1, 1):
                v.volute(k, x + q * 0.44, z1 + 0.34, 0.2, 0.26)
    if hood:
        wave_hood(k, x, z1 + 0.42, w + 1.5, 0.5, 0.3, hood * 0.55)


def plinth(k, a, b, pil):
    """Plinth from a to b as in the street photographs of 2026: pale plaster with sunk lines, a moulding of stone above, a strip of reddish limestone at the ground."""
    if k.lod == 2:
        with k.use("grey"):
            v.plane(k, s8.box_poly(a, v.FOOT, b, P0), -0.05)
        return
    with k.use("grey"):
        s8.block(k, a, b, STRIP, P0 - 0.34, 0.5)
    with k.use("foot"):
        s8.block(k, a, b, v.FOOT, STRIP, 0.56)
    with k.use("dark"):
        s8.block(k, a, b, P0 - 0.34, P0 - 0.16, 0.58); s8.block(k, a, b, P0 - 0.16, P0, 0.5)
    if k.lod == 0:
        ends = sorted({a, b, *(x for p in pil for x in p)})
        with k.use("groove"):
            for p, q in zip(ends, ends[1:]):
                if q - p > 1.0:
                    f = s8.box_poly(p + 0.22, STRIP + 0.2, q - 0.22, P0 - 0.52)
                    v.plane(k, f.difference(f.buffer(-0.05, join_style="mitre")), -0.51)


def tower_wall(k, L, cx, pil, side=False, near=True):
    """Both storeys of a tower: a window in each of three rows between pilasters. cx: middle of the windows; pil: pilasters (from, to) in the lower storey."""
    m = lambda n: "blind2" if side else n
    a, ai = framed(k, cx, 11.75, 15.5, 1.75, "blind" if side else "glass", 0.4, 0.0, 0.85)
    b, bi = framed(k, cx, 3.65, 8.65, 1.8, "blind" if side else "glass", 0.4, 1.0)
    c, ci = framed(k, cx, 22.1, 26.35, 1.75, "louvre", 0.45, 1.0, 0.5)
    with k.use("ochre"):
        v.wall(k, L, C2 - v.FOOT, [a, b, c] if near else [c], 0.3, 0, v.FOOT)
    if near:
        dress(k, a, ai); dress(k, b, bi)
    dress(k, c, ci)
    for p, q in pil:
        pilaster(k, p, q, P0, CAP1, FR1, "grey", "dark", 0.85, "grey")
        pilaster(k, p + 0.06, q - 0.06, C1, CAP2, FR2, "light", "dark" if q - p > 2 else "pale", P2 - C1, "pale")
    plinth(k, 0, L, pil)
    if k.lod == 2:
        with k.use("dark"):
            v.plane(k, s8.box_poly(0, FR1 + 0.6, L, C1), -0.1); v.plane(k, s8.box_poly(0, FR2 + 0.2, L, C2), -0.1)


def middle(k):
    """The middle of the front: great window, niche with the black Virgin, pilasters, portal, gable."""
    with k.at(0, MY, 0):
        win, wi = framed(k, 0, 10.6, 15.6, 2.4, "glass", 0.6, 0.0, 0.9)
        door = v.seg(0, 0.2, 2.2, 4.0, 0.5, "door", 5)
        nic = v.arch(0, 22.2, 1.6, 4.7, "open" if not k.lod else "dark", 7)
        with k.use("ochre"):
            v.wall(k, 2 * MX, C2 - v.FOOT, [win, door, nic], 0.35, -MX, v.FOOT)
        dress(k, win, wi)
        if not k.lod:
            s8.niche(k, 0, 22.2, 1.6, 4.7, "dark", n=6)
            v.figure(k, 0, 0.0, 22.85, 3.0, "madonna", 0, 1, "black", "robe", "gold", tris=760)
            with k.use("black"):
                k.box(1.1, 0.7, 0.65, 0, 0.1, 22.2)
            with k.use("dark"):
                s8.relief(k, nic[0].buffer(0.42, join_style="mitre").difference(nic[0]), 0.28)
                for q in (-1, 1):
                    s8.block(k, q * 1.32 - 0.16, q * 1.32 + 0.16, 25.6, 26.5, 0.3); v.volute(k, q * 1.3, 25.5, 0.24, 0.34); v.volute(k, q * 0.5, 27.3, 0.24, 0.4)
                s8.relief(k, v.rounded(0, 27.35, 0.56, 0.62, 9), 0.42)
                s8.block(k, -1.35, 1.35, 21.98, 22.2, 0.52)
                with k.use("carving"):
                    s8.relief(k, [(-1.2, 21.98), (-1.05, 21.5), (-0.6, 21.3), (-0.3, 21.0), (0, 20.85), (0.3, 21.0), (0.6, 21.3), (1.05, 21.5), (1.2, 21.98)], 0.42)
            wave_hood(k, 0, 27.15, 3.1, 0.7, 0.34, 0.75)
        for s in (-1, 1):
            p, q = sorted((s * 2.2, s * 4.2))
            pilaster(k, p, q, P0, CAP1, FR1, "grey", "dark", 0.85, "grey"); pilaster(k, p + 0.06, q - 0.06, C1, CAP2, FR2, "light", "pale", P2 - C1, "pale")
        for s in (-1, 1):
            plinth(k, *sorted((s * 1.9, s * MX)), [])
        if k.lod == 2:
            with k.use("dark"):
                v.plane(k, s8.box_poly(-MX, FR1 + 0.6, MX, C1), -0.1); v.plane(k, s8.box_poly(-MX, FR2 + 0.2, MX, C2), -0.1)
        portal(k)
    for s in (-1, 1):                                               # slanting pieces between the middle and the towers
        for mat, z0, z1 in (("foot", v.FOOT, STRIP), ("grey", STRIP, P0), ("ochre", P0, C2)) if k.lod < 2 else (("light", v.FOOT, C2),):
            a = [(s * 4.9, 0, z0), (s * MX, MY, z0), (s * MX, MY, z1), (s * 4.9, 0, z1)]
            with k.use(mat):
                k.face(a if s < 0 else a[::-1])
    gable(k)


def portal(k):
    """Portal of stone with two pairs of columns, a balustrade and three figures (street photographs of March and April 2026 show its colour and outline, not its carving)."""
    if k.lod == 2:
        with k.use("portal"):
            k.box(6.6, 1.2, 1.2, 0, -0.6, 5.0)
        return
    with k.use("portal"):
        for s in (-1, 1):
            k.box(1.9, 1.3, 1.1 - v.FOOT, s * 2.35, -0.65, v.FOOT)
            for x in (1.85, 2.85):
                v.column(k, 3.9, 0.27, s * x, -0.75, 1.1, 0.6, 9 if not k.lod else 5, 0.86)
            k.box(2.1, 1.25, 0.6, s * 2.35, -0.62, 5.0, bottom=True)
        s8.block(k, -3.45, 3.45, 5.5, 5.85, 1.5)
        s8.relief(k, v.seg(0, 0.2, 2.8, 4.45, 0.6, None, 5)[0].difference(v.seg(0, 0.2, 2.2, 4.0, 0.5, None, 5)[0]), 0.35)
        s8.block(k, -1.4, 1.4, 5.0, 5.5, 0.9)
        k.box(3.2, 1.5, 0.25 - v.FOOT, 0, -0.75, v.FOOT)
        if not k.lod:
            for s in (-1, 1):
                k.box(0.7, 0.7, 0.75, s * 2.9, -0.75, 5.85)
                s8.urn(k, 1.2, s * 2.9, -0.75, 6.6)
            s8.relief(k, [(-2.2, 5.85), (2.2, 5.85), (1.9, 6.5), (0.8, 6.6), (0, 7.0), (-0.8, 6.6), (-1.9, 6.5)], 0.7)
            v.figure(k, 0, -0.55, 6.6, 1.6, "madonna", 0, 1, "portal", "portal", "gold", tris=420)


def gable(k):
    """Gable between the towers with a sunburst; statues on it."""
    y, w = MY, 5.0
    with k.at(0, y, 0):
        with k.use("dark"):
            v.field(k, [(-w + 0.3, C2), (w - 0.3, C2), (0, TIP - 0.25)], 0.05) if k.lod < 2 else v.plane(k, [(-w - 0.5, C2), (w + 0.5, C2), (w + 0.5, C2 + 0.3), (0, TIP + 0.12), (-w - 0.5, C2 + 0.3)], 0.0)
            if k.lod < 2:
                s8.relief(k, [(-w - 0.5, C2), (-w - 0.5, C2 + 0.3), (0, TIP + 0.12), (w + 0.5, C2 + 0.3), (w + 0.5, C2), (w - 0.6, C2), (0, TIP - 0.65), (-w + 0.6, C2)], 0.85)
        with k.use("ochre"):
            v.plane(k, [(-w - 0.5, C2), (w + 0.5, C2), (w + 0.5, C2 + 0.3), (0, TIP + 0.12), (-w - 0.5, C2 + 0.3)], 0.9, back=True)
        with k.use("green"):
            for s in (-1, 1):
                f = -0.85 if k.lod < 2 else 0.0
                a = [(s * (w + 0.5), f, C2 + 0.3), (s * (w + 0.5), 0.9, C2 + 0.3), (0, 0.9, TIP + 0.12), (0, f, TIP + 0.12)]
                k.face(a if s > 0 else a[::-1])
        if not k.lod:
            with k.use("gold"):
                c = lambda t, r: (r * math.cos(t), 31.15 + r * 0.95 * math.sin(t))
                for i in range(18):
                    t = math.pi * 2 * i / 18
                    r = 1.25 if i % 2 else 0.95
                    s8.relief(k, [c(t - 0.1, 0.35), c(t, r), c(t + 0.1, 0.35)], 0.1)
                s8.relief(k, v.rounded(0, 31.15, 0.75, 0.72, 10), 0.16)
    if k.lod < 2:
        with k.use("pale"):
            t = 480 if not k.lod else 150
            for s in (-1, 1):
                k.box(0.9, 0.9, 1.15, s * 4.15, 0.0, C2 + 0.3); v.figure(k, s * 4.15, 0.0, C2 + 1.45, 3.0, "woman" if s < 0 else "saint", -10 * s, s, "pale", "cloak", tris=t * 1.7)
            k.box(2.4, 0.9, 0.7, 0.15, 0.0, TIP - 0.2)                 # emblem: raven on a palm between two lions
            for x in (-0.7, 1.0):
                k.lion(1.25, x, 0.0, TIP + 0.5, yaw=-90 if x < 0 else 90, tris=max(160, t // 2))
            k.lathe([(0.17, 0), (0.13, 1.5), (0.68, 1.4), (0.75, 1.65), (0.3, 2.05), (0.05, 2.12)], 8 if not k.lod else 5, 0.15, 0.0, TIP + 0.5)
            with k.use("light"):
                k.eagle(1.5, 0.15, 0.0, TIP + 2.5, tris=max(130, t // 2))
            if not k.lod:
                with k.use("gold"):
                    for s in (-1, 1):
                        for i in range(9):
                            t = math.pi * (i / 8 * 1.3 - 0.15)
                            k.beam((s * 4.15, 0.12, C2 + 4.15), (s * 4.15 + 0.55 * math.cos(t), 0.12, C2 + 4.15 + 0.55 * math.sin(t)), 0.05)


def block(k):
    """Front block with the two storeys of the towers and the entablatures around it."""
    with k.along((-H, 0), (-4.9, 0)) as L:
        tower_wall(k, L, 4.21, [(0.2, 2.35), (5.95, 7.8)])
    with k.along((4.9, 0), (H, 0)) as L:
        tower_wall(k, L, L - 4.21, [(0.06, 1.91), (L - 2.35, L - 0.2)])
    with k.along((-H, D), (-H, 0)) as L:
        tower_wall(k, L, L - 3.9, [(L - 7.6, L - 5.5), (L - 2.35, L - 0.2)], side=True)
    with k.along((H, 0), (H, D)) as L:
        tower_wall(k, L, 3.9, [(0.2, 2.35), (5.5, 7.6)], side=True, near=False)
    middle(k)
    with k.use("plaster"):                                          # the towers from behind and from the roof of the nave
        for a, b, low in (((H, D), (IN, D), v.FOOT), ((-IN, D), (-H, D), v.FOOT), ((IN, D), (IN, BACK), EAVE - 0.1), ((-IN, BACK), (-IN, D), EAVE - 0.1), ((IN, BACK), (-IN, BACK), EAVE - 0.1)):
            with k.along(a, b) as L:
                v.plane(k, s8.box_poly(0, low, L, C2))
        with k.along((IN, D), (NX1, D)) as L:
            v.plane(k, s8.box_poly(0, v.FOOT, L, EAVE))
    with k.use("green"):
        k.flat([(NX1, BACK), (IN, BACK), (IN, D), (NX1, D)], EAVE)
    path = [(-H, D), (-H, 0), (-4.9, 0), (-MX, MY), (MX, MY), (4.9, 0), (H, 0), (H, D)]
    if k.lod == 2:
        with k.use("dark"):
            k.flat([(-H, 0), (-MX, MY), (MX, MY), (H, 0), (H, D), (IN, D), (IN, BACK), (-IN, BACK), (-IN, D), (-H, D)], C2)
        return
    band = lambda d, h: [(0, 0), (d, 0), (d, h), (0, h)]
    for f0, k0, top in ((FR1, K1, C1), (FR2, K2, C2)):
        with k.use("grey"):
            k.sweep(band(0.34, k0 - f0 - 0.3), path, False, f0 + 0.3)
        with k.use("dark"):
            k.sweep(band(0.52, 0.32), path, False, f0)
            k.cornice(path, 1.1, top - k0, k0)
    with k.use("dark"):
        o = 1.05                                                    # sheet on the two cornices
        q = [(-H - o, D), (-H - o, -o), (-4.9 - 0.3, -o), (-MX - 0.3, MY - o), (MX + 0.3, MY - o), (4.9 + 0.3, -o), (H + o, -o), (H + o, D)]
        k.flat(q, C1 - 0.02); k.flat([*q, (IN, D), (IN, BACK), (-IN, BACK), (-IN, D)], C2 - 0.02)


def tower(k, sx):
    """Bell storey with clocks under a cornice that bends over them, helmet with a bulb, a lantern and a cap."""
    square = [(-T, -T), (T, -T), (T, T), (-T, T)]
    with k.at(sx * U, TY, 0):
        for i in range(4):
            near = k.lod == 0 and (i in (0, 3) or i == 1 and sx > 0)
            with k.at(0, 0, 0, yaw=90 * i), k.at(0, -T, 0):
                bell = v.seg(0, B0 + 0.05, 1.5, 4.45, 0.45, "louvre", 5 if not k.lod else 3)
                top = B1 if k.lod == 2 else B1 - 0.1
                outline = Polygon([(-T, C2 - 0.1), (T, C2 - 0.1), (T, top), *[(1.62 * math.cos(t), 37.6 + 1.62 * math.sin(t)) for t in np.linspace(0.45, math.pi - 0.45, 7)], (-T, top)]) if k.lod < 2 else s8.box_poly(-T, C2 - 0.1, T, top)
                with k.use("ochre"):
                    v.wall(k, 0, 0, [bell], 0.35, outline=outline)
                for s in (-1, 1):
                    p, q = sorted((s * 1.75, s * T))
                    with k.use("light"):
                        s8.block(k, p, q, B0, BC, 0.16) if k.lod < 2 else v.plane(k, s8.box_poly(p, B0, q, B1), -0.05)
                    if k.lod < 2:
                        with k.use("pale"):
                            s8.block(k, p - 0.02, q + 0.02, BC, 37.72, 0.24)
                            if near:
                                with k.use("leafage"):
                                    v.plane(k, s8.box_poly(p, BC + 0.02, q, 37.62), -0.27)
                                for x in (p + 0.1, q - 0.1):
                                    s8.relief(k, v.rounded(x, 37.45, 0.42, 0.42, 9), 0.36)
                                s8.relief(k, v.rounded((p + q) / 2, 37.3, 0.5, 0.6, 8), 0.36)
                    if near:
                        with k.use("grey"):
                            r = s8.box_poly(p + 0.32, B0 + 0.4, q - 0.32, BC - 0.3)
                            v.plane(k, r.difference(r.buffer(-0.07, join_style="mitre")), -0.17)
                if k.lod < 2:
                    with k.use("pale"):
                        s8.block(k, -T - 0.12, T + 0.12, C2 - 0.05, B0 + 0.02, 0.3)
                    n = 9 if not k.lod else 5
                    arc = [(1.5 * math.cos(t), 37.6 + 1.5 * math.sin(t)) for t in np.linspace(math.pi - 0.2, 0.2, n)]
                    lo = [(-T - 0.7, 37.75), *arc, (T + 0.7, 37.75)]
                    with k.use("dark"):                             # cornice, bent over the clock
                        s8.relief(k, Polygon(lo + [(x, z + 0.5) for x, z in lo[::-1]]).buffer(0), 0.72)
                        if near:
                            s8.relief(k, bell[0].buffer(0.3, join_style="mitre").difference(bell[0]), 0.14)
                            s8.block(k, -1.1, 1.1, B0 - 0.05, B0 + 0.14, 0.4)
                            with k.at(0, 0.33, 0), k.use("sash"):
                                s8.block(k, -0.05, 0.05, B0 + 0.1, 35.6, 0.06)
                                for z in (B0 + 1.5, B0 + 3.0):
                                    s8.block(k, -0.74, 0.74, z, z + 0.08, 0.06)
                    if near:
                        with k.use("pale"):
                            s8.relief(k, [(-1.2, 35.3), (-0.75, 36.0), (0, 36.15), (0.75, 36.0), (1.2, 35.3), (1.05, 36.2), (0.4, 36.45), (-0.4, 36.45), (-1.05, 36.2)], 0.28)
                            for x in (-1.2, 1.2):
                                v.volute(k, x, 35.55, 0.24, 0.3)
                            s8.relief(k, [(-0.2, 35.55), (0.2, 35.55), (0.3, 36.3), (-0.3, 36.3)], 0.36)
                    s14.clock(k, 0, 37.5, 1.12, -0.02, "dial", "iron", 12.0)
                else:
                    with k.use("dial"):
                        v.plane(k, v.rounded(0, 37.3, 2.1, 2.0, 6), -0.06)
        turn = s14.square_turn
        with k.use("green"):
            low = [(3.55, 38.2, 0.2), (3.5, 38.6, 0.4), (3.3, 39.2, 0.65), (3.05, 40.0, 0.8), (2.62, 40.85, 0.74), (2.57, 41.3, 0.72)]
            bulb = [(3.0, 41.45, 0.85), (3.55, 41.8, 1.0), (3.9, 42.2, 1.1), (3.97, 42.65, 1.12), (3.85, 43.25, 1.08), (3.5, 43.9, 0.98), (2.95, 44.45, 0.82), (2.45, 44.8, 0.68)]
            slab = [(2.4, 44.78, 0.68), (2.66, 44.86, 0.72), (2.66, 45.3, 0.72), (2.3, 45.42, 0.62), (1.7, 45.46, 0.5)]
            cap = [(2.2, 50.0, 0.6), (1.78, 50.6, 0.5), (1.72, 51.05, 0.5)]
            dome = [(1.62, 51.5, 0.48), (1.52, 52.3, 0.44), (1.32, 53.2, 0.38), (1.0, 53.9, 0.3), (0.72, 54.3, 0.22), (0.74, 54.55, 0.22), (0.52, 54.95, 0.16), (0.28, 55.6, 0.08), (0.24, 56.5, 0.07), (0.42, 56.75, 0.12), (0.1, 56.9, 0.03)]
            if k.lod == 0:
                turn(k, low + bulb, crease=30); turn(k, slab, crease=20); turn(k, cap, crease=30); turn(k, dome, crease=34)
            elif k.lod == 1:
                turn(k, [low[0], low[2], low[4], low[5], bulb[1], bulb[3], bulb[5], bulb[7], slab[1], slab[2], slab[4]], crease=40); turn(k, [cap[0], cap[2], dome[1], dome[3], dome[7], dome[8]], crease=40)
            else:
                turn(k, [(T, 38.2, 0.2), (2.6, 41.0, 0.7), (3.95, 42.6, 1.1), (2.5, 44.9, 0.7), (1.85, 45.6, 0.5), (1.85, 49.0, 0.5), (2.3, 49.6, 0.6), (1.6, 51.2, 0.45), (1.2, 53.5, 0.3), (0.2, 56.9, 0.05)], crease=60)
        if k.lod < 2:
            with k.use("shade"):
                turn(k, [(1.82, 45.4, 0.5), (1.82, 48.9, 0.5), (2.1, 49.0, 0.55), (2.42, 49.4, 0.62), (2.42, 49.75, 0.62), (2.15, 50.02, 0.6)] if not k.lod else [(1.82, 45.4, 0.5), (1.82, 48.9, 0.5), (2.42, 49.5, 0.62), (2.15, 50.02, 0.6)], crease=20)
                turn(k, [(1.75, 51.0, 0.5), (1.94, 51.15, 0.52), (1.94, 51.42, 0.52), (1.6, 51.52, 0.48)], crease=20)
            if not k.lod:
                n = 7
                edge = lambda half: [(half * (2 * j / (3 * n) - 1), 42.72 - (0.0, 0.62, 0.62)[j % 3] * (1.0 if (j // 3) % 2 else 0.72) + (0.34 if j % 3 == 0 else 0.0)) for j in range(3 * n + 1)]
                with k.use("lappets"):
                    for i in range(8):                              # long and short lobes of sheet that hang over the hollow under the bulb
                        half, r = (2.86, 3.99) if i % 2 == 0 else (0.8, 3.99 * math.sqrt(2) - 0.8)
                        with k.at(0, 0, 0, yaw=45 * i), k.at(0, -r, 0):
                            lobes = edge(half) if i % 2 == 0 else [(-0.8, 42.3), (-0.6, 41.9), (-0.25, 41.85), (0.0, 42.2), (0.25, 41.85), (0.6, 41.9), (0.8, 42.3)]
                            lobes = Polygon([(-half, 42.9), *lobes, (half, 42.9)]).buffer(0)
                            s8.relief(k, lobes, 0.07); v.plane(k, lobes, back=True)
            for i in range(4):
                with k.at(0, 0, 0, yaw=90 * i + 45), k.at(0, -2.16, 0):
                    if not k.lod:
                        with k.use("green"):                        # consoles at the corners of the lantern
                            k.box(0.42, 0.5, 0.5, 0, 0.1, 48.4, bottom=True); k.box(0.3, 0.3, 1.5, 0, 0.16, 46.2)
                with k.at(0, 0, 0, yaw=90 * i), k.at(0, -1.82, 0):
                    with k.use("slats"):
                        v.plane(k, v.arch(0, 46.2, 1.15, 2.5, None, 5 if not k.lod else 3)[0], -0.05)
                    if not k.lod:
                        with k.use("green"):
                            for s in (-1, 1):                       # scrolls at the foot of the lantern
                                s8.relief(k, v.rounded(s * 1.35, 45.85, 0.85, 0.85, 9), 0.5)
                            s8.relief(k, v.arch(0, 46.2, 1.55, 2.75, None, 5)[0].difference(v.arch(0, 46.2, 1.15, 2.5, None, 5)[0]), 0.12)
                            s8.relief(k, [(-1.5, 49.0), (-0.8, 49.1), (0, 49.45), (0.8, 49.1), (1.5, 49.0), (1.5, 49.25), (0.8, 49.4), (0, 49.8), (-0.8, 49.4), (-1.5, 49.25)], 0.62)
                            s8.relief(k, v.rounded(0, 48.95, 0.5, 0.4, 8), 0.3); s8.relief(k, v.rounded(0, 51.28, 0.6, 0.34, 8), 0.26)
            v.ball_cross(k, 0, 0, 56.8, 4.0, 0.56) if not k.lod else k.at(0, 0, 0)
            if k.lod:
                with k.use("gold"):
                    k.sphere(0.56, 0, 0, 57.35, n=6)
                    with k.nocollide():
                        k.box(0.16, 0.16, 2.9, 0, 0, 57.9); k.box(1.2, 0.16, 0.16, 0, 0, 59.7)


def nave(k):
    """Nave, choir and the low part beside it."""
    ring = [(NX1, D), (NX1, 33.24), *APSE, (NX0, D)]
    wall = lambda a, b, rows: _plain(k, a, b, rows)
    wall((NX1, D), (NX1, 33.24), [4.5, 11.5, 18.5])
    for a, b in zip(APSE[:-1], APSE[1:]):
        wall(a, b, [math.hypot(b[0] - a[0], b[1] - a[1]) / 2])
    wall((NX1, 33.24), APSE[0], [])
    wall(APSE[-1], (NX0, D), [6.0, 13.0, 20.0, 27.0])
    c, o = (NX0 + NX1) / 2, 0.4 if k.lod < 2 else 0.03
    e, ym = EAVE, (WY0 + WY1) / 2
    with k.use("tiles"):
        k.face([(NX1 + o, BACK, e), (NX1 + o, APSE[0][1], e), (c, END, RIDGE), (c, BACK, RIDGE)]); k.face([(APSE[-1][0] - o, APSE[-1][1], e), (NX0 - o, BACK, e), (c, BACK, RIDGE), (c, END, RIDGE)])
        out = [(NX1 + o, APSE[0][1]), *[(c + (x - c) * (1 + o / 8), 42 + (y - 42) * (1 + o / 8)) for x, y in APSE[1:-1]], (APSE[-1][0] - o, APSE[-1][1])]
        for a, b in zip(out[:-1], out[1:]):
            k.face([(*a, e), (*b, e), (c, END, RIDGE)])
        for y, s in ((WY0, 1), (WY1, -1)):                          # wing of the university: its roof runs into the roof of the nave
            a = [(WX, y, e), (WX, ym, RIDGE - 0.3), (c, ym, RIDGE - 0.3), (NX1 - 0.5, y, e)]
            k.face(a if s > 0 else a[::-1])
    with k.use("plaster"):
        for a, b, top in (((NX1, WY0), (WX, WY0), 0), ((WX, WY0), (WX, WY1), 1), ((WX, WY1), (4.5, WY1), 0)):
            with k.along(a, b) as L:
                v.plane(k, [(0, v.FOOT), (L, v.FOOT), (L, e), *([(L / 2, RIDGE - 0.3)] if top else []), (0, e)])


def _plain(k, a, b, xs):
    with k.along(a, b) as L:
        ops = [v.arch(x, 9.6, 1.9, 6.2, "glass", 5 if not k.lod else 3) for x in xs]
        with k.use("plaster"):
            v.wall(k, L, EAVE + 0.02 - v.FOOT, ops, 0.25, 0, v.FOOT)
        if k.lod < 2:
            with k.use("light"):
                k.cornice([(0, 0), (L, 0)], 0.5, 0.7, EAVE - 0.72)


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    block(k)
    for s in (-1, 1):
        tower(k, s)
    nave(k)


if __name__ == "__main__":
    v.main("university_church", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Egyetemi templom (Kisboldogasszony-templom)", "name_en": "University Church", "year": 1742, "architect": "András Mayerhoffer"})
