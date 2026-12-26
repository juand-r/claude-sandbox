"""Dohany Street Synagogue, Budapest (Ludwig Foerster, 1854-1859), with the Jewish Museum (1930s, same style), the Heroes' Temple, the arcades of the garden and the tree of life.

Looked up: hall 53.1 x 26.5 m, towers 43.6 m high (Wikipedia); outlines from OpenStreetMap.
Measured in photograph 01 (camera fitted to twenty points of the outline, errors of 1 to 5 pixels): square foot of the towers 5.7 m wide and 23.2 m high, axes 18.0 m apart, wall between them 12.3 m
wide with its crest at 24.5 m, wings 19.8 m, gable of the hall 31.0 m, eaves of the hall 25.1 m; onion domes 5.3 m across, widest at 40 m. That camera puts the crowns at 45 m; we give them 43.6 to 44.2 m.
Guessed: the long sides of the hall behind the wings (rhythm taken from the back gable, photograph 12), the courtyard side of the museum, roofs of the arcades.

Frame: the middle axis of the front is x = 1.35. Stripes: material "brick" with the pattern "bands", which counts from z = 0.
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
import shared_hidden  # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit import arched, gapped, rect  # noqa: E402
from kit.kit import preview, round_  # noqa: E402

E, N, FRONT, GROUND = 1546.75, -208.88, 217.0, 104.2
CX = 1.35                                      # middle axis of the front
TOWER = 5.7                                    # width of the square foot of a tower
YT, YW = -30.4, -29.35                         # front of the towers, front wall between them
HALL = (-10.4, 16.15, -17.8, 38.9)             # x0, x1, y0, y1 of the great hall
WING = 19.75                                   # top of the cornice of the wings
CREST = [(-0.27, 0), (0.27, 0), (0.27, 0.42), (0.17, 0.52), (0.2, 0.7), (0.0, 0.95), (-0.2, 0.7), (-0.17, 0.52), (-0.27, 0.42)]


def materials(k):
    k.material("brick", "#c8b18a", pattern="bands", size=(0.78, 0.27), color2="#a56e57", vary=0.09)
    k.material("star", "#9c5a49", pattern="diamond", size=(0.36, 0.36), color2="#d9c7a4", color3="#9c5a49", vary=0.05, rough=0.6)
    k.material("diaper", "#c8b18a", pattern="diamond", size=(1.0, 0.62), color2="#a56e57", color3="#c8b18a", vary=0.07)
    k.material("stone", "#a89a7e", vary=0.12)
    k.material("lime", "#cbbfa6", pattern="ashlar", size=(0.9, 0.45), line=0.012, vary=0.08)
    k.material("rope", "#6b6257", vary=0.1)
    k.material("crest", "#8f897c", vary=0.15)
    k.material("lead", "#3a3c38", rough=0.55, metal=0.35, pattern="none", vary=0.12)
    k.material("gold", "#c79a35", rough=0.35, metal=0.75, vary=0.06)
    k.material("zinc", "#7e8481", rough=0.6, metal=0.2, pattern="seams", size=(0.6, 2.4), vary=0.08)
    k.material("glass", "#1d2328", rough=0.12, kind="window", pattern="panes", size=(0.22, 0.3), color2="#5d5a52", line=0.02, lit=0.5)
    k.material("sky", "#3b4448", rough=0.12, kind="glass", pattern="none")
    k.material("maroon", "#5d2b2a", rough=0.5)
    k.material("dial", "#d6d4c8", rough=0.4)
    k.material("inside", "#a08a68", pattern="bands", size=(0.78, 0.27), color2="#8c5a45", vary=0.08)
    k.material("floor", "#9a8f80", pattern="paving", size=(0.6, 0.6), line=0.01, vary=0.1)
    k.material("door", "#4a3426", rough=0.6, pattern="planks", size=(0.25, 2.0), line=0.02)
    k.material("travertine", "#cdc5b4", pattern="ashlar", size=(1.4, 0.62), line=0.008, vary=0.07)
    k.material("iron", "#26282a", rough=0.6, metal=0.4)
    s.upright_bars(k, "bars", step=0.14, bar=0.03)
    k.material("steel", "#b9bcbc", rough=0.35, metal=0.8)
    k.material("granite", "#3a2622", rough=0.35, vary=0.1)
    k.material("lamp", "#ffe2b0", kind="light", lit=0.8)
    k.material("grille", "#8c8579", rough=0.9, pattern="lattice", size=(0.42, 0.42), line=0.12)


# ---- ornament ----------------------------------------------------------------------------------------------------------------------------

def triple_band(k, x0, x1, z, clear=None, d=0.07):
    """Two rows of star tiles with a row of brick diamonds between them; 1.3 m high from z."""
    s.band(k, x0, x1, z, z + 0.34, "star", d, clear)
    s.band(k, x0, x1, z + 0.36, z + 0.96, "diaper", 0.02, clear)
    s.band(k, x0, x1, z + 0.98, z + 1.3, "star", d, clear)


def arch_window(k, x, z, w, h, n, star=0.34, sill=True, depth=0.42):
    """Window with tracery, brick reveal, a rope moulding and a border of star tiles. The hole belongs to the wall."""
    s.tracery(k, x, z, w, h, n, depth=depth)
    if k.lod == 2:
        return
    op = arched(x, z, w, h, n=10)
    border = arched(x, z, w + 0.44, h + 0.22, n=10)[0]
    if star:
        outer = arched(x, z, w + 0.44 + 2 * star, h + 0.22 + star, n=10)[0]
        with k.use("star"):
            s.plane(k, outer.difference(border), -0.05)
    with k.use("stone"):
        if k.lod == 0:
            s.relief(k, border.difference(arched(x, z, w + 0.1, h + 0.05, n=10)[0]), 0.13)
        if sill:
            s.ledge(k, x - w / 2 - 0.6, x + w / 2 + 0.6, z - 0.22, 0.24, 0.32)


def clear_of(x, z, w, h, star=0.34, foot=0.0):
    return shapely.box(x - w / 2 - 0.24 - star, z - foot, x + w / 2 + 0.24 + star, z + h + 0.25 + star)


def cornice(k, path, z, closed=False, out=0.42, h=0.42):
    with k.use("rope"):
        k.cornice(path, out, h, z, closed=closed, kind="simple")


def onion(k, r, z, lobes=24):
    """Profile of an onion dome of radius r that begins at z."""
    return [(r * a, z + r * b) for a, b in ((0.56, 0.1), (0.71, 0.39), (0.87, 0.72), (0.97, 1.08), (1.0, 1.44), (0.95, 1.82), (0.8, 2.12), (0.57, 2.32), (0.33, 2.44), (0.14, 2.52), (0.1, 2.6))]


def crown(k, r, z):
    """Little crown on the neck of a dome, with a spike."""
    with k.use("lead"):
        k.lathe([(r * 0.1, z), (r * 0.12, z + r * 0.1), (r * 0.27, z + r * 0.2), (r * 0.29, z + r * 0.34), (r * 0.12, z + r * 0.36)], 12, crease=40)
        if k.lod == 0 and r > 1.5:
            for _ in k.ring(12, r * 0.28):
                k.box(0.07, 0.05, r * 0.14, 0, 0, z + r * 0.32)
        k.lathe([(r * 0.05, z + r * 0.34), (0, z + r * 1.05)], 6)


PALMETTE = [(0, -0.72), (0.12, -0.5), (0.22, -0.46), (0.17, -0.3), (0.31, -0.12), (0.2, 0.0), (0.31, 0.14), (0.17, 0.3), (0.21, 0.46), (0.1, 0.54), (0.0, 0.74)]


def tower_dome(k, z0):
    """The great onion with its ring of golden palmettes; 24 gores."""
    r, lobes = 2.66, 24
    prof = onion(k, r, z0)
    with k.use("lead"):
        s.lobed_dome(k, prof, lobes)
        with k.at():
            crown(k, r, z0 + r * 2.57)
    P = np.array(prof)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    mid = np.interp(z0 + r * 1.5, P[:, 1], run)
    with k.use("gold"), k.nocollide():
        if k.lod:
            z = [np.interp(mid + q, run, P[:, 1]) for q in (-0.5, 0.0, 0.55)]
            k.lathe([(np.interp(q, P[:, 1], P[:, 0]) + 0.05, q) for q in z], 24, crease=80)
            return
        pts = PALMETTE + [(-x, z) for x, z in PALMETTE[-2:0:-1]]
        hole = Polygon([(0, -0.34), (0.09, -0.16), (0, 0.02), (-0.09, -0.16)])
        hole2 = Polygon([(0, 0.1), (0.09, 0.26), (0, 0.44), (-0.09, 0.26)])
        v, f = s._earcut(Polygon(pts).difference(hole).difference(hole2))
        for i in range(lobes):
            a = 2 * math.pi * (i + 0.5) / lobes
            w = mid + v[:, 1]
            rr, z = np.interp(w, run, P[:, 0]) + 0.07, np.interp(w, run, P[:, 1])
            t = a + v[:, 0] / rr
            k.mesh(np.column_stack([rr * np.cos(t), rr * np.sin(t), z]), f, n=np.column_stack([np.cos(t), np.sin(t), (v[:, 1] + 0.3) * 0.45]))


OCT = [(math.cos(math.radians(22.5 + 45 * i)), math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]


def octagon(across, x=0.0, y=0.0):
    r = across / 2 / math.cos(math.pi / 8)
    return [(x + r * a, y + r * b) for a, b in OCT]


def tower_top(k):
    """Eight-sided upper part of a tower, from the cornice of the square foot (23.2 m); its axis is the origin."""
    z0, A = 23.2, 5.5
    side = A * math.tan(math.pi / 8)
    if k.lod == 2:
        with k.use("brick"):
            k.prism(octagon(A), z0, 36.2)
        with k.use("stone"):
            k.prism(octagon(A + 0.8), 35.6, 37.4)
        tower_dome(k, 36.9)
        return
    for i, _ in enumerate(k.ring(8, A / 2, -90)):
        with k.at(-side / 2):
            win = arched(side / 2, 25.9, 1.0, 4.1, "open", n=8)
            with k.use("brick"):
                s.wall(k, side, 32.1 - z0, [win], depth=0.45, z=z0)
            # screen of stone rings
            glass = arched(side / 2, 25.9, 1.0, 4.1, n=8)[0]
            s.pane(k, glass, 0.45 if k.lod == 0 else 0.1)
            if k.lod == 0:
                rings = [s.circle(side / 2, 26.33 + 0.8 * j, 0.33, 8) for j in range(5)]
                with k.use("stone"):
                    s.plane(k, glass.difference(shapely.union_all(rings)), 0.3)
                    s.ledge(k, side / 2 - 0.75, side / 2 + 0.75, 25.72, 0.18, 0.2)
                    s.relief(k, arched(side / 2, 27.6, 1.62, 2.75, n=8)[0].difference(arched(side / 2, 27.5, 1.34, 2.7, n=8)[0]).intersection(s.box(0, 27.6, side, 31)), 0.1)
            s.band(k, 0, side, 32.12, 32.6, "star", 0.06)
            with k.use("lime"):
                c = (side / 2, 33.72)
                panel = s.box(0, 32.5, side, 34.95)
                r = 0.84
                if i % 2:
                    s.plane(k, panel.difference(s.circle(*c, r, 16)), 0)
                    s.ring_window(k, *c, r, (8, 3), 0.09, 0.3, 0.16, trim="lime")
                else:                                                    # the four clocks
                    s.plane(k, panel, 0)
                    if k.lod == 0:
                        s.relief(k, s.circle(*c, 1.0, 16).difference(s.circle(*c, 0.88, 16)), 0.12)
                    with k.use("dial"):
                        s.plane(k, s.circle(*c, 0.88, 16), -0.04)
                    if k.lod == 0:
                        with k.use("iron"), k.nocollide():
                            s.plane(k, s.circle(*c, 0.88, 16).difference(s.circle(*c, 0.83, 16)), -0.07)
                            for h in range(12):
                                t = math.radians(30 * h)
                                s.plane(k, shapely.affinity.rotate(s.box(c[0] - 0.035, c[1] + 0.6, c[0] + 0.035, c[1] + 0.78), math.degrees(t), origin=c), -0.07)
                            s.plane(k, shapely.affinity.rotate(s.box(c[0] - 0.035, c[1] - 0.1, c[0] + 0.035, c[1] + 0.7), 4, origin=c), -0.09)
                            s.plane(k, shapely.affinity.rotate(s.box(c[0] - 0.05, c[1] - 0.1, c[0] + 0.05, c[1] + 0.46), 170, origin=c), -0.1)
            s.band(k, 0, side, 34.84, 35.32, "star", 0.06)
            with k.use("lime"):
                s.corbel_arches(k, side + 0.24, 35.36, 0.92, 5, d=0.3, x=-0.12, dark="maroon")
                s.plane(k, s.box(0, 35.3, side, 36.3), 0.0)
    with k.use("rope"):
        k.cornice(octagon(A), 0.13, 0.16, 32.0, closed=True, kind="string")
    with k.use("lime"):
        k.sweep([(0, 0), (0.34, 0), (0.52, 0.18), (0.52, 0.42), (0, 0.5)], octagon(A), closed=True, z=36.28)
        k.flat(octagon(A), 36.78)
    for _ in k.ring(8, A / 2 + 0.28, -90):
        with k.at(-side / 2 - 0.12), k.use("lead"):
            s.shape_row(k, side + 0.24, 36.72, CREST, 0.5, t=0.12)
    with k.use("lime"):                                                  # small slopes on the corners of the square foot
        for _ in k.ring(4, 0, 45):
            q = A / 2 * math.sqrt(2)
            k.face([[-side / 2 * 1.05, -A / 2, z0], [0, -q, z0], [0, -A / 2 - 0.05, z0 + 1.0]])
            k.face([[0, -q, z0], [side / 2 * 1.05, -A / 2, z0], [0, -A / 2 - 0.05, z0 + 1.0]])
    tower_dome(k, 36.9)


def tower_foot(k):
    """Square foot of a tower, front at y = 0, x from 0 to 5.7; the sides are drawn one metre deep and more where they are seen."""
    W = TOWER
    win, low = (W / 2, 10.95, 1.9, 4.45), (W / 2, 3.1, 1.05, 3.5)
    ops = [arched(*win, "open", n=10), arched(*low, "open", n=8), round_(W / 2, 20.3, 0.68, "open", n=16)]
    with k.use("brick"):
        s.wall(k, W, 22.8, ops, depth=0.42)
    arch_window(k, *win, 2)
    arch_window(k, *low, 1, star=0.0, depth=0.42)
    if k.lod == 0:
        with k.use("stone"):
            s.relief(k, arched(W / 2, 3.1, 2.1, 4.1, n=8)[0].difference(arched(W / 2, 3.0, 1.75, 4.0, n=8)[0]).intersection(s.box(0, 3.1, W, 9)), 0.1)
    s.ring_window(k, W / 2, 20.3, 0.68, (6, 2), 0.09, 0.3, 0.22)
    keep = clear_of(*win)
    triple_band(k, 0, W, 9.32, keep)
    triple_band(k, 0, W, 17.7)
    with k.use("lime"):
        if k.lod == 0:
            s.relief(k, s.box(W / 2 - 1.1, 19.2, W / 2 + 1.1, 21.4).difference(s.circle(W / 2, 20.3, 0.9, 16)), 0.05)
    for a, b in ((0.25, W / 2 - 1.25), (W / 2 + 1.25, W - 0.25)):
        s.band(k, a, b, 19.3, 21.3, "diaper", 0.04)
    s.band(k, 0, W, 21.55, 21.85, "star", 0.07)
    s.band(k, 0, W, 21.87, 22.45, "diaper", 0.02)


def plinth(k, path, h=0.95, out=0.28, closed=False, doors=()):
    with k.use("lime"):
        for part in gapped(path, doors) if doors else [path]:
            k.sweep([(out, -1.5), (out, h * 0.72), (out * 0.5, h * 0.86), (out * 0.5, h), (0, h + 0.05)] + ([(0, -1.5)] if doors else []), part, closed=closed, caps=bool(doors))


# ---- front -------------------------------------------------------------------------------------------------------------------------------

def front(k):
    x0, x1 = CX - 9 - TOWER / 2, CX + 9 + TOWER / 2
    a, b = x0 + TOWER, x1 - TOWER                                        # wall between the towers
    if k.lod == 2:
        with k.use("brick"):
            for c in (CX - 9, CX + 9):
                k.box(TOWER, TOWER, 23.2, c, YT + TOWER / 2)
                with k.at(c, YT + TOWER / 2):
                    tower_top(k)
            k.prism([(a, YW), (b, YW), (b, HALL[2]), (a, HALL[2])], 0, 23.3, top=False)
            k.prism([(x0, -25), (x1, -25), (x1, HALL[2]), (x0, HALL[2])], 0, 23.0)
        with k.use("glass"):
            s.plane(k, s.circle(CX, 14.45, 2.2, 8), YW - 0.05)
            s.plane(k, s.box(CX - 1.8, 0, CX + 1.8, 7.6), YW - 0.05)
        with k.use("star"):
            s.plane(k, s.box(a, 21.6, b, 22.6), YW - 0.04)
        with k.use("zinc"):
            k.pyramid([(a, YW), (b, YW), (b, HALL[2]), (a, HALL[2])], 4.2, 23.0, apex=(CX, HALL[2]))
        return
    for c in (CX - 9, CX + 9):
        with k.at(c, YT + TOWER / 2):
            tower_top(k)
        with k.at(c - TOWER / 2, YT):
            tower_foot(k)
    sq = lambda c: [(c - TOWER / 2, YT), (c + TOWER / 2, YT), (c + TOWER / 2, YT + TOWER), (c - TOWER / 2, YT + TOWER)]
    with k.use("rope"):
        for c in (CX - 9, CX + 9):
            k.cornice(sq(c), 0.3, 0.42, 22.78, closed=True, kind="simple")
            k.flat(sq(c), 23.2)
    with k.use("brick"):
        for c in (CX - 9, CX + 9):                                       # sides and back of the feet above the wings and the porch
            for p, q in zip(sq(c)[1:], sq(c)[2:] + sq(c)[:1]):
                with k.along(p, q) as L:
                    inner = (p[0] == q[0]) and abs(p[0] - CX) < 7
                    s.plane(k, s.box(0, 0, L, 22.8), 0)
                    if inner:                                            # the strip between tower and front wall
                        triple_band(k, 0, L, 9.32); triple_band(k, 0, L, 17.7)
        for sx, xx in ((-1, x0), (1, x1)):                               # sides of the porch behind the towers
            with k.along(*((xx, HALL[2]), (xx, YT + TOWER)) if sx < 0 else ((xx, YT + TOWER), (xx, HALL[2]))) as L:
                s.plane(k, s.box(0, 0, L, 23.0), 0)
    cornice(k, [(x0, HALL[2]), (x0, YT + TOWER)], 22.7, out=0.3)
    cornice(k, [(x1, YT + TOWER), (x1, HALL[2])], 22.7, out=0.3)
    W, mid = b - a, CX - a
    with k.at(a, YW):
        gate = arched(mid, 0.0, 3.6, 8.1, "open", n=14)
        rose = (mid, 14.45, 2.3)
        ops = [gate, round_(*rose, "open", n=28)] + [round_(mid + q, 20.55, 0.66, "open", n=16) for q in (-4.65, -2.15, 0, 2.15, 4.65)]
        with k.use("brick"):
            s.wall(k, W, 21.6, ops, depth=1.0)
            s.plane(k, s.box(0, 21.6, W, 23.0), 0)
        s.ring_window(k, *rose, (12, 5), 0.11, 0.55, 0.0, n=28)
        if k.lod == 0:
            c = shapely.affinity.translate(s.star(1.35, 12, 3, 0.1), *rose[:2])
            with k.use("stone"):
                s.plane(k, c, 0.28)
                s.relief(k, s.circle(*rose[:2], 0.28, 12), 0.05, y=0.28)
                s.relief(k, s.circle(*rose[:2], 2.62, 28).difference(s.circle(*rose[:2], 2.3, 28)), 0.2)
                s.relief(k, s.circle(*rose[:2], 2.32, 28).difference(s.circle(*rose[:2], 2.02, 28)), 0.1, y=0.12)
        with k.use("star"):
            s.plane(k, s.circle(*rose[:2], 3.05, 28).difference(s.circle(*rose[:2], 2.6, 28)), -0.05)
            for q in (0, 90, 180, 270):
                t = math.radians(q)
                s.plane(k, s.circle(mid + 3.15 * math.cos(t), 14.45 + 3.15 * math.sin(t), 0.34, 10), -0.06)
        if k.lod == 0:
            with k.use("rope"):
                s.relief(k, s.circle(*rose[:2], 3.13, 28).difference(s.circle(*rose[:2], 3.03, 28)), 0.09)
        for q in (-4.65, -2.15, 0, 2.15, 4.65):
            s.ring_window(k, mid + q, 20.55, 0.66, (6, 2), 0.09, 0.3, 0.12)
            if k.lod == 0:
                with k.use("lime"):
                    s.relief(k, s.box(mid + q - 0.98, 19.62, mid + q + 0.98, 21.48).difference(s.circle(mid + q, 20.55, 0.78, 16)), 0.05)
        strips = [(0.0, 0.42), (mid - 3.72, mid - 3.26), (mid + 3.26, mid + 3.72), (W - 0.42, W)]
        for p, q in strips:
            s.band(k, p, q, 1.0, 19.5, "star", 0.06)
        cells = [(0.44, mid - 3.74), (mid + 3.74, W - 0.44)]
        for p, q in cells:
            triple_band(k, p, q, 9.4)
        s.band(k, mid - 3.24, mid + 3.24, 10.85, 11.18, "star", 0.06)
        for p, q in [*cells, (mid - 3.24, mid + 3.24)]:
            s.band(k, p, q, 18.55, 19.1, "diaper", 0.02)
            s.band(k, p, q, 19.12, 19.45, "star", 0.06)
        s.band(k, 0, W, 21.52, 21.78, "star", 0.08)
        inscription(k, mid)
        portal(k, mid)
        with k.use("lime"):
            s.corbel_arches(k, W, 21.8, 0.98, 21, d=0.34, dark="maroon")
    cornice(k, [(a, YW), (b, YW)], 22.78, out=0.5, h=0.5)
    with k.use("crest"), k.at(a, YW - 0.3):
        s.shape_row(k, W, 23.28, [(x * 1.0, z * 1.2) for x, z in CREST], 0.64)
    with k.use("zinc"):                                                  # roof of the porch leans on the gable of the hall
        y1 = HALL[2] + 0.3
        k.face([[a, YW, 23.2], [b, YW, 23.2], [CX, y1 - 3, 27.4]])
        k.face([[b, YW, 23.2], [b, y1, 23.2], [CX, y1, 27.4], [CX, y1 - 3, 27.4]])
        k.face([[a, y1, 23.2], [a, YW, 23.2], [CX, y1 - 3, 27.4], [CX, y1, 27.4]])
        for p, q in ((x0, a), (b, x1)):
            k.flat([(p, YT + TOWER), (q, YT + TOWER), (q, y1), (p, y1)], 23.0)
    plinth(k, [(x0, YT), (a, YT), (a, YW), (CX - 3.3, YW)])
    plinth(k, [(CX + 3.3, YW), (b, YW), (b, YT), (x1, YT)])


def inscription(k, mid):
    """Golden Hebrew letters over the portal: "And let them make me a sanctuary, that I may dwell among them" (Exodus 25:8)."""
    with k.use("maroon"):
        s.band(k, mid - 3.24, mid + 3.24, 9.86, 10.82, "maroon", 0.06)
    s.band(k, mid - 3.24, mid + 3.24, 9.5, 9.84, "star", 0.06)
    if k.lod == 0:
        from matplotlib.font_manager import FontProperties
        from matplotlib.textpath import TextPath
        text = "ועשו לי מקדש ושכנתי בתוכם"[::-1]
        polys = [Polygon(p).buffer(0) for p in TextPath((0, 0), text, size=1, prop=FontProperties(family="DejaVu Sans", weight="bold")).to_polygons() if len(p) > 3]
        g = polys[0]
        for p in polys[1:]:
            g = g.symmetric_difference(p)
        x0, z0, x1, z1 = g.bounds
        g = shapely.affinity.scale(shapely.affinity.translate(g, -(x0 + x1) / 2, -z0), 5.7 / (x1 - x0), 0.62 / (z1 - z0), origin=(0, 0)).simplify(0.02)
        with k.use("gold"), k.nocollide():
            s.plane(k, shapely.affinity.translate(g, mid, 10.03), -0.08)


def portal(k, mid):
    """Round arch with a rope moulding, wedge stones with rosettes, and the inner wall with the wheel window over the door."""
    with k.use("stone"):
        frame = s.box(mid - 3.24, 0.9, mid + 3.24, 9.46)
        outer = arched(mid, 0.0, 6.0, 9.3, n=16)[0]
        if k.lod == 0:
            s.relief(k, frame.difference(outer), 0.1)
            for sx in (-1, 1):
                s.relief(k, s.circle(mid + sx * 2.6, 8.8, 0.36, 10).difference(s.circle(mid + sx * 2.6, 8.8, 0.2, 8)), 0.18)
            s.relief(k, outer.difference(arched(mid, 0.0, 5.66, 9.13, n=16)[0]).intersection(s.box(-20, 0.9, 40, 12)), 0.22)
        else:
            s.plane(k, frame.difference(outer), -0.05)
    for i in range(9):                                                   # wedges: stone with a rosette, red brick between them
        t0, t1 = math.pi * i / 9, math.pi * (i + 1) / 9
        c = (mid, 6.3)
        arc = lambda r, a, b, m=3: [(c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for q in np.linspace(a, b, m)]
        g = 0.05
        wedge = Polygon([*arc(1.86, t0 + g, t1 - g), *arc(2.75, t0 + g, t1 - g)[::-1]])
        with k.use("star"):
            s.plane(k, Polygon([*arc(1.84, t0, t1), *arc(2.8, t0, t1)[::-1]]), -0.04)
        if k.lod == 0:
            with k.use("stone"):
                tm = (t0 + t1) / 2
                m = (c[0] + 2.3 * math.cos(tm), c[1] + 2.3 * math.sin(tm))
                s.relief(k, wedge.difference(s.circle(*m, 0.27, 8)), 0.09)
                s.plane(k, shapely.affinity.translate(s.star(0.26, 6, 2, 0.05), *m), -0.07)
    for sx in (-1, 1):                                                   # jambs
        for j in range(3):
            if k.lod == 0:
                with k.use("stone"):
                    x = mid + sx * 2.32
                    s.relief(k, s.box(x - 0.42, 3.1 + j * 1.05, x + 0.42, 3.95 + j * 1.05).difference(s.circle(x, 3.52 + j * 1.05, 0.28, 8)), 0.09)
    # vestibule: side walls, vault, floor, inner wall
    d = 3.4
    gate = arched(mid, 0.0, 3.6, 8.1, n=14)[0]
    c = np.asarray(gate.exterior.coords)
    with k.use("inside"):
        for p, q in zip(c[:-1], c[1:]):
            if max(p[1], q[1]) > 0.01:
                k.face([[p[0], 1.0, p[1]], [q[0], 1.0, q[1]], [q[0], d, q[1]], [p[0], d, p[1]]] if shapely.geometry.polygon.LinearRing(c).is_ccw else [[q[0], 1.0, q[1]], [p[0], 1.0, p[1]], [p[0], d, p[1]], [q[0], d, q[1]]])
        s.plane(k, gate.difference(s.circle(mid, 5.35, 1.15, 16)), d)
    with k.at(0, d):
        s.ring_window(k, mid, 5.35, 1.15, (8, 3), 0.1, 0.25, 0.25)
    with k.use("door"):
        s.plane(k, s.box(mid - 1.1, 0.45, mid + 1.1, 3.55), d - 0.05)
    with k.use("lime"):
        s.relief(k, s.box(mid - 1.35, 0.45, mid + 1.35, 3.85).difference(s.box(mid - 1.1, 0.45, mid + 1.1, 3.55)), 0.16, y=d)
    with k.use("lime"):
        k.box(3.6, d + 0.2, 0.45 + 1.5, mid, d / 2 + 0.1, -1.5)
        for i in range(2):
            k.box(4.4 + 1.2 * (1 - i), 0.42 * (2 - i), 0.15 * (i + 1) + 1.5, mid, -0.21 * (2 - i), -1.5)
    k.lamp(mid, 1.8, 6.6, 9)
    if k.lod == 0:
        with k.use("lamp"), k.nocollide():
            k.lathe([(0, 6.18), (0.12, 6.2), (0.24, 6.35), (0.24, 6.7), (0.06, 6.85)], 6, mid, 1.8)
        with k.use("iron"), k.nocollide():
            k.beam((mid, 1.8, 6.85), (mid, 1.8, 8.0), 0.03)


# ---- wings and museum --------------------------------------------------------------------------------------------------------------------

def turret(k, x, y, faces=8):
    """Eight-sided corner turret with its onion."""
    A = 1.95
    if k.lod == 2:
        with k.use("brick"):
            k.prism(octagon(A, x, y), 0, 20.3)
        with k.use("lead"):
            k.lathe([(0.6, 20.3), (1.0, 21.4), (0.7, 22.3), (0, 23.2)], 8, x, y)
        return
    with k.use("brick"):
        k.prism(octagon(A, x, y), 0, WING - 0.3, top=False)
    for z in (9.32, 10.3):
        with k.use("star"):
            k.prism(octagon(A + 0.16, x, y), z, z + 0.34)
            k.flat(octagon(A + 0.16, x, y), z, up=False)
    with k.use("rope"):
        for z in (9.24, 9.68, 10.22, 10.66):
            if k.lod == 0:
                k.cornice(octagon(A + 0.1, x, y), 0.1, 0.07, z, closed=True, kind="string")
    with k.use("diaper"):
        k.prism(octagon(A + 0.04, x, y), 18.55, 19.4, top=False)
    with k.use("lime"):
        k.sweep([(0.34, -1.5), (0.34, 0.6), (0.24, 0.72), (0.24, 0.95), (0.12, 1.1), (0, 1.15)], octagon(A, x, y), closed=True)
    cornice(k, octagon(A, x, y), WING - 0.42, closed=True, out=0.3)
    side = (A + 0.4) * math.tan(math.pi / 8)
    with k.use("crest"), k.at(x, y):
        k.flat(octagon(A + 0.5), WING + 0.02)
        for _ in k.ring(8, A / 2 + 0.2, -90):
            with k.at(-side / 2):
                s.shape_row(k, side, WING, CREST, 0.48, t=0.12)
    with k.use("lead"), k.at(x, y):
        prof = onion(k, 0.95, WING + 0.1)
        s.lobed_dome(k, prof[::2] + prof[-1:], 16 if k.lod == 0 else 12)
        crown(k, 1.0, prof[-1][1] - 0.05)


def wing_front(k, L, windows, holes=(), x0=0.0, top=True, z=10.0, h=5.5, w=2.9, bands=True, flat=False):
    """Wall of a wing with its great windows, bands and cornice; x from 0 to L. holes: arches of the ground floor (kit openings). flat: courtyards."""
    ops = [arched(x, z, w, h, "open", n=12) for x in windows]
    if k.lod == 2:
        with k.use("brick"):
            s.plane(k, s.box(0, 0, L, WING), 0)
        with k.use("glass"):
            for p, _ in [*holes, *[(s.box(x - w / 2, z, x + w / 2, z + h), 0) for x in windows]]:
                s.plane(k, p.simplify(0.4), -0.05)
        return
    with k.use("brick"):
        s.wall(k, L, WING, [*ops, *holes], depth=0.45)
    keep = [clear_of(x, z, w, h, foot=0.24) for x in windows]
    for x in windows:
        arch_window(k, x, z, w, h, 3, star=0.0 if flat else 0.42)
    c = shapely.union_all(keep) if keep else None
    triple_band(k, 0, L, 9.32, c)
    s.band(k, 0, L, 18.2, 18.5, "star", 0.07)
    s.band(k, 0, L, 18.52, 19.3, "diaper", 0.02)
    for p, fill in holes:
        x0_, z0_, x1_, z1_ = p.bounds
        q = arched((x0_ + x1_) / 2, z0_, x1_ - x0_ + 0.5, z1_ - z0_ + 0.25, n=12)[0]
        with k.use("star"):
            s.plane(k, arched((x0_ + x1_) / 2, z0_, x1_ - x0_ + 1.3, z1_ - z0_ + 0.65, n=12)[0].difference(q).intersection(s.box(0, 1.1, L, 30)), -0.05)
        if k.lod == 0:
            with k.use("lime"):
                s.relief(k, q.difference(p).intersection(s.box(0, 1.1, L, 30)), 0.1)


def crest(k, path):
    """Cornice and crest of the wings along a path (outside on the right)."""
    cornice(k, path, WING - 0.42)
    if k.lod == 2:
        return
    with k.use("crest"):
        for p, q in zip(path[:-1], path[1:]):
            with k.along(p, q) as L, k.at(0, -0.25):
                s.shape_row(k, L, WING + 0.02, CREST, 0.62)


def wings(k):
    # left wing beside the forecourt: x -18.9 to -10.5, y -38.4 to -17.8, with a porch open to the street and to the court
    gate = lambda x, w=3.3, h=6.3: arched(x, 0.0, w, h, "open", n=12)
    L = [(-18.4, -38.4), (-10.5, -38.4), (-10.5, -30.4)]
    with k.along(L[0], L[1]) as n:
        wing_front(k, n, [n / 2 + 0.1], [gate(n / 2 + 0.1)])
    with k.along(L[1], L[2]) as n:
        wing_front(k, n, [n / 2 + 0.2], [gate(n / 2 + 0.2)])
    R = [(13.2, -30.4), (13.2, -38.8), (20.3, -36.1), (19.6, -21.1), (13.2, -21.0)]
    with k.along(R[0], R[1]) as n:
        wing_front(k, n, [n / 2 - 0.2], [gate(n / 2 - 0.2)])
    with k.along(R[1], R[2]) as n:
        wing_front(k, n, [n / 2], [gate(n / 2)])
    with k.along(R[2], R[3]) as n:
        wing_front(k, n, [n * 0.3, n * 0.7], flat=True)
    with k.along(R[3], R[4]) as n:
        wing_front(k, n, [], flat=True)
    if k.lod < 2:
        porch(k, [(-18.0, -37.95), (-10.95, -37.95), (-10.95, -30.8), (-18.0, -30.8)], [(-14.35, -38.4, 3.3), (-10.5, -34.2, 3.3)])
        porch(k, [(13.65, -38.2), (19.8, -35.8), (19.4, -30.8), (13.65, -30.8)], [(16.75, -37.45, 3.3), (13.2, -34.4, 3.3)])
    # museum: x -42.9 to -18.4 with the arcade of seven arches, and its arm along Wesselenyi utca
    Y = -37.4
    M = [(-42.8, -17.9), (-42.8, Y), (-18.4, Y)]
    with k.along(M[1], M[2]) as n:
        arches = [arched(-40.0 + 3.2 * i + 42.8, 0.3, 2.6, 6.9, "open", n=10) for i in range(7)]
        if k.lod == 2:
            wing_front(k, n, [4.7, 12.4, 20.3], arches)
        else:
            museum_front(k, n, arches)
    with k.along(M[0], M[1]) as n:
        wing_front(k, n, [n * 0.3, n * 0.7], [arched(n * 0.3, 1.6, 2.2, 5.0, "window", n=10), arched(n * 0.7, 1.6, 2.2, 5.0, "window", n=10)])
    for p, q in (((-18.6, -30.6), (-34.8, -30.6)), ((-34.8, -30.6), (-34.8, -17.9)), ((-34.8, -17.9), (-42.8, -17.9)), ((-10.5, -17.8), (-18.5, -17.8)), ((-18.5, -17.8), (-18.5, -30.6))):
        with k.along(p, q) as n:                                         # garden side
            wing_front(k, n, [n * (i + 0.5) / max(1, round(n / 6.5)) for i in range(max(1, round(n / 6.5)))], [arched(n * (i + 0.5) / max(1, round(n / 6.5)), 1.4, 2.0, 5.0, "window", n=8) for i in range(max(1, round(n / 6.5)))], flat=True)
    crest(k, [L[0], L[1], L[2]])
    crest(k, [*R[:5]])
    crest(k, [M[0], M[1], M[2]])
    crest(k, [(-10.5, -17.8), (-18.5, -17.8), (-18.5, -30.6), (-34.8, -30.6), (-34.8, -17.9), (-42.8, -17.9)])
    plinth(k, [(-42.8, -17.9), (-42.8, Y), (-41.5, Y)])
    plinth(k, [R[2], R[3], R[4]])
    for x, y in ((-42.4, Y + 0.4), (-18.4, -38.0), (-10.9, -38.0), (13.6, -38.3), (19.9, -35.9), (-42.4, -18.3)):
        turret(k, x, y)
    # roofs
    with k.use("zinc"):
        for p in ([(-42.8, Y), (-18.4, Y), (-18.4, -30.6), (-34.8, -30.6), (-34.8, -17.9), (-42.8, -17.9)], [(-18.5, -38.4), (-10.5, -38.4), (-10.5, -17.8), (-18.5, -17.8)]):
            k.flat(p, WING + 0.05)
        c, z = (16.6, -28.5), WING
        ring = [(13.5, -38.2), (19.9, -35.8), (19.3, -21.4), (13.5, -21.3)]
        a, b = (16.7, -31.5), (16.5, -25.0)
        k.face([[*ring[0], z], [*ring[1], z], [*a, z + 3.6]]); k.face([[*ring[1], z], [*ring[2], z], [*b, z + 3.6], [*a, z + 3.6]])
        k.face([[*ring[2], z], [*ring[3], z], [*b, z + 3.6]]); k.face([[*ring[3], z], [*ring[0], z], [*a, z + 3.6], [*b, z + 3.6]])
    for x0, y0, x1, y1 in ((-31, -35.4, -21, -33.6), (-41, -28, -38.5, -21), (-16.5, -36, -13, -33.5), (-16.5, -28, -13, -21)):
        with k.use("zinc"):                                              # glazed roof lights
            k.box(x1 - x0, y1 - y0, 0.35, (x0 + x1) / 2, (y0 + y1) / 2, WING + 0.05)
        with k.use("sky"):
            m = (y0 + y1) / 2
            for (p, q) in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
                k.face([[*p, WING + 0.41], [*q, WING + 0.41], [q[0], m, WING + 0.95], [p[0], m, WING + 0.95]])
        with k.use("zinc"):
            k.face([[x1, y0, WING + 0.4], [x1, y1, WING + 0.4], [x1, (y0 + y1) / 2, WING + 0.95]]); k.face([[x0, y1, WING + 0.4], [x0, y0, WING + 0.4], [x0, (y0 + y1) / 2, WING + 0.95]])


def porch(k, room, gates):
    """Inside of an open porch: walls seen from within with the arches of the street side and the court side, floor and ceiling. gates: middle (x, y) and width of the arches."""
    c = np.asarray(shapely.geometry.polygon.orient(Polygon(room)).exterior.coords)
    with k.use("inside"):
        for p, q in zip(c[1:], c[:-1]):
            with k.along(p, q) as L:
                holes = []
                d = (q - p) / L
                for x, y, w in gates:
                    along, off = (np.array([x, y]) - p) @ d, abs((x - p[0]) * d[1] - (y - p[1]) * d[0])
                    if off < 1.0:
                        holes.append(arched(along, 0.0, w, 6.3, n=12)[0])
                s.plane(k, s.box(0, 0, L, 7.2).difference(shapely.union_all(holes)) if holes else s.box(0, 0, L, 7.2))
        k.flat(room, 7.2, up=False)
    with k.use("floor"):
        k.prism(room, -1.0, 0.12)
    m = Polygon(room).centroid
    k.lamp(m.x, m.y, 5.6, 12)


def museum_front(k, n, arches):
    """Front of the museum: arcade with stone pillars, a hall behind it, three great windows above."""
    ops = [arched(x, 10.0, 2.9, 5.5, "open", n=12) for x in (4.7, 12.4, 20.3)]
    with k.use("brick"):
        s.wall(k, n, WING - 1.1, [*ops, *arches], depth=0.6, z=1.1)
    with k.use("lime"):
        whole = shapely.union_all([p for p, _ in arches])
        s.wall(k, n, 1.1 + 1.5, [(g, "open") for g in shapely.get_parts(whole.intersection(s.box(-9, -2, 99, 1.1)))], depth=0.6, z=-1.5)
        for p, _ in arches:
            x0, z0, x1, z1 = p.bounds
            q = arched((x0 + x1) / 2, z0, x1 - x0 + 0.5, z1 - z0 + 0.25, n=10)[0]
            s.relief(k, q.difference(p), 0.12) if k.lod == 0 else s.plane(k, q.difference(p), -0.05)
            if k.lod == 0:                                               # foot of the pillar on the right
                s.relief(k, s.box(x1 - 0.02, 0, x1 + 0.62, 0.95), 0.2)
                s.relief(k, s.box(x1 - 0.02, 5.35, x1 + 0.62, 5.6), 0.17)
    with k.use("star"):
        out = shapely.union_all([arched((p.bounds[0] + p.bounds[2]) / 2, 5.6, 3.95, 2.35, n=10)[0] for p, _ in arches])
        inn = shapely.union_all([arched((p.bounds[0] + p.bounds[2]) / 2, 5.5, 3.12, 2.0, n=10)[0] for p, _ in arches])
        s.plane(k, out.difference(inn).intersection(s.box(0.6, 5.6, n, 9)), -0.05)
    for x in (4.7, 12.4, 20.3):
        arch_window(k, x, 10.0, 2.9, 5.5, 3, star=0.42)
    c = shapely.union_all([clear_of(x, 10.0, 2.9, 5.5, foot=0.24) for x in (4.7, 12.4, 20.3)])
    triple_band(k, 0, n, 9.32, c)
    s.band(k, 0, n, 18.2, 18.5, "star", 0.07)
    s.band(k, 0, n, 18.52, 19.3, "diaper", 0.02)
    # loggia: 4.2 m deep
    x0, x1, d, z = 1.3, 23.6, 4.8, 0.3
    with k.use("inside"):
        with k.at(0, d):
            s.wall(k, x1 - x0, 7.4, [arched(x0 + 1.5 + 3.2 * i, z, 1.7, 5.2, "door" if i in (1, 5) else "window", n=8) for i in range(7)], depth=0.3, x=x0, z=z)
        k.face([[x0, 0.6, z], [x0, d, z], [x0, d, 7.7], [x0, 0.6, 7.7]]); k.face([[x1, d, z], [x1, 0.6, z], [x1, 0.6, 7.7], [x1, d, 7.7]])
        k.face([[x0, d, 7.7], [x1, d, 7.7], [x1, 0.6, 7.7], [x0, 0.6, 7.7]])
        q = shapely.union_all([p for p, _ in arches])
        s.plane(k, s.box(x0, z, x1, 7.7).difference(q), 0.6, back=True)
    with k.use("floor"):
        k.box(x1 - x0, d, z + 1.5, (x0 + x1) / 2, d / 2, -1.5)
    with k.use("lime"):
        for i in range(2):                                               # two steps along the whole arcade
            k.box(x1 - x0 + 0.4, 0.4 * (2 - i), 0.15 * i + 0.15 + 1.5, (x0 + x1) / 2, -0.2 * (2 - i), -1.5)
    for i in range(3):
        k.lamp(4.5 + 7.8 * i, 2.8, 6.0, 9)


# ---- great hall --------------------------------------------------------------------------------------------------------------------------

def hall(k):
    x0, x1, y0, y1 = HALL
    cx, half, eave, top = (x0 + x1) / 2, (x1 - x0) / 2, 25.1, 31.0
    gable = lambda x: eave + (top - eave) * (1 - abs(x - half) / half)
    if k.lod == 2:
        with k.use("brick"):
            k.box(x1 - x0, y1 - y0, eave, cx, (y0 + y1) / 2, top=False)
        with k.at(cx, (y0 + y1) / 2), k.use("zinc"):
            k.gable_roof(x1 - x0, y1 - y0, top - eave, eave, 0.2, end_mat="brick")
        return
    # gables: the back one stands free (photograph 12), of the front one only the upper part is seen
    for back in (True, False):
        with k.along(*((x1, y1), (x0, y1)) if back else ((x0, y0), (x1, y0))) as L:
            outline = Polygon([(0, 0 if back else 18), (L, 0 if back else 18), (L, eave), (half, top), (0, eave)])
            ops = []
            if back:
                ops = [round_(half, 15.4, 1.5, "open", n=20)]
                for sx in (-1, 1):
                    for z in (6.6, 11.4, 16.2, 21.0):
                        ops.append(arched(half + sx * 9.0, z, 0.95, 2.6, "window", n=6))
                ops += [arched(half + q, 23.0 - abs(q) * 0.36, 0.9, 2.3, "window", n=6) for q in (-4.0, -2.4, -0.8, 0.8, 2.4, 4.0)]
                ops += [arched(half + q, 0.3, 1.6, 3.4, "door", n=6) for q in (-9.0, 9.0)]
            with k.use("brick"):
                k.wall(L, 0, ops, depth=0.35, outline=outline)
                if back:
                    s.ring_window(k, half, 15.4, 1.5, (12, 5), 0.09, 0.4, 0.35, trim="lime", n=20)
                    with k.use("star"):
                        s.plane(k, s.circle(half, 15.4, 2.5, 20).difference(s.circle(half, 15.4, 1.85, 20)), -0.05)
                for c, w in ((0.7, 1.4), (half - 5.6, 1.4), (half + 5.6, 1.4), (L - 0.7, 1.4)):
                    if back:
                        h = gable(min(max(c, w / 2), L - w / 2) + (-w / 2 if c < half else w / 2)) - 1.5
                        s.relief(k, s.box(c - w / 2, 0, c + w / 2, h), 0.25)
            if k.lod == 0:                                               # saw-tooth frieze that climbs with the gable
                with k.use("maroon"):
                    for sx in (-1, 1):
                        for q in np.arange(1.2, half - 0.8, 2.0):
                            s.plane(k, s.circle(half + sx * q, gable(half + q) - 1.35, 0.2, 6), -0.04)
                with k.use("rope"):
                    for sx in (-1, 1):
                        for q in np.arange(0.35, half - 1.6, 0.55):
                            if abs(q - 5.6) > 0.8:
                                xx = half + sx * q
                                zz = gable(half + q) - 2.6
                                s.relief(k, s.box(xx - 0.14, zz, xx + 0.14, zz + 0.42), 0.16)
            with k.use("lime"):
                for sx in (-1, 1):
                    p, q = (half, top + 0.35), (half + sx * (half + 0.35), eave + 0.2)
                    pts = [[p[0], -0.4, p[1]], [q[0], -0.4, q[1]], [q[0], 0.35, q[1]], [p[0], 0.35, p[1]]]
                    k.face(pts if sx > 0 else pts[::-1])
                    lo = [[p[0], -0.4, p[1] - 0.75], [q[0], -0.4, q[1] - 0.75], [q[0], -0.4, q[1]], [p[0], -0.4, p[1]]]
                    k.face(lo if sx > 0 else lo[::-1])
                    hi = [[p[0], 0.35, p[1] - 1.0], [q[0], 0.35, q[1] - 1.0], [q[0], 0.35, q[1]], [p[0], 0.35, p[1]]]
                    k.face(hi[::-1] if sx > 0 else hi)
                    un = [[p[0], 0, p[1] - 0.95], [q[0], 0, q[1] - 0.95], [q[0], -0.4, q[1] - 0.75], [p[0], -0.4, p[1] - 0.75]]
                    k.face(un if sx > 0 else un[::-1])
    # long sides: eight bays between flat piers
    for p, q in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        with k.along(p, q) as L:
            n, ops, rounds = 8, [], []
            for i in range(n):
                c = L * (i + 0.5) / n
                if q[0] == x0 and c > L - 0 or q[0] == x1 and c < 3.4:
                    continue
                ops += [round_(c, 21.3, 1.05, "open", n=14), arched(c - 0.85, 14.4, 1.15, 4.2, "window", n=6), arched(c + 0.85, 14.4, 1.15, 4.2, "window", n=6), arched(c, 6.2, 1.5, 4.4, "window", n=8)]
                rounds.append(c)
            with k.use("brick"):
                k.wall(L, eave, ops, depth=0.35)
                for i in range(n + 1):
                    c = min(max(L * i / n, 0.5), L - 0.5)
                    s.relief(k, s.box(c - 0.5, 0, c + 0.5, 24.0), 0.22)
            for c in rounds:
                s.ring_window(k, c, 21.3, 1.05, (6, 2), 0.1, 0.35, 0.2, trim="lime", n=14)
                with k.use("lime"):
                    if k.lod == 0:
                        s.relief(k, arched(c, 6.2, 1.9, 4.6, n=8)[0].difference(arched(c, 6.2, 1.5, 4.4, n=8)[0]), 0.08)
            s.band(k, 0, L, 12.3, 12.7, "star", 0.24)
            s.band(k, 0, L, 23.7, 24.3, "star", 0.24)
    with k.use("lime"):
        for p, q in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
            k.cornice([p, q], 0.5, 0.6, eave - 0.55, kind="simple")
    plinth(k, [(x1, y0 + 0.2), (x1, y1), (x0, y1), (x0, y0 + 0.2)], h=1.3, doors=[(cx + q, y1, 1.6) for q in (-9.0, 9.0)])
    m = (y0 + y1) / 2
    with k.at(cx, m), k.use("zinc"):
        k.gable_roof(x1 - x0, y1 - y0 - 0.6, top - eave, eave, 0.0, ends=False)
        # glazed ridge that lights the hall, and roof lights on both slopes
        k.box(5.0, 40, 0.9, 0, 1, top - 1.1, top=False)
        k.gable_roof(5.0, 40, 0.9, top - 0.2, 0.1)
    with k.at(cx, m), k.use("sky"):
        g = (top - eave) / half
        for _ in k.mirrored("x"):
            for i in range(5):
                y = -16 + 8 * i + 1
                P = lambda x: top - g * x + 0.12
                k.face([[7.4, y - 1.5, P(7.4)], [7.4, y + 1.5, P(7.4)], [4.4, y + 1.5, P(4.4)], [4.4, y - 1.5, P(4.4)]])


# ---- garden: Heroes' Temple, arcades, fence, tree of life ---------------------------------------------------------------------------------

LOW_STEP = [(-0.4, 0), (0.4, 0), (0.4, 0.42), (0.2, 0.42), (0.2, 0.86), (-0.2, 0.86), (-0.2, 0.42), (-0.4, 0.42)]
STEP = [(-0.5, 0), (0.5, 0), (0.5, 0.4), (0.33, 0.4), (0.33, 0.75), (0.16, 0.75), (0.16, 1.1), (-0.16, 1.1), (-0.16, 0.75), (-0.33, 0.75), (-0.33, 0.4), (-0.5, 0.4)]


def temple(k):
    """Heroes' Temple (Vago and Farago, 1931): travertine cube with three tall windows on the street side and stepped battlements; height estimated in photograph 11."""
    x0, x1, y0, y1, H = -34.95, -17.2, 29.0, 50.75, 12.4
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if k.lod == 2:
        with k.use("travertine"):
            k.prism(P, 0, H + 0.6)
        return
    for i, (p, q) in enumerate(zip(P, P[1:] + P[:1])):
        with k.along(p, q) as L:
            n = 3
            ops = [arched(L / 2 + d, 2.4 if i != 0 else 5.6, 1.8, 6.8 if i != 0 else 3.6, "open", n=8) for d in (-3.2, 0, 3.2)]
            if i == 0:
                ops += [rect(L / 2 + d, 0.3, 1.5, 3.4, "door") for d in (-3.2, 0, 3.2)]
            with k.use("travertine"):
                s.wall(k, L, H + 1.5, ops, depth=0.7, z=-1.5)
            for o in ops[:n]:
                s.pane(k, o[0], 0.68)
                if k.lod == 0:
                    with k.use("grille"):
                        s.plane(k, o[0], 0.5)
            with k.use("travertine"), k.at(0, 0.1):
                s.shape_row(k, L, H + 0.35, STEP, 1.25, t=0.3)
    with k.use("travertine"):
        k.cornice(P, 0.35, 0.45, H - 0.1, closed=True, kind="simple")
    with k.use("zinc"):
        k.flat(P, H + 0.38)
        k.lathe([(6.6, H), (6.6, H + 0.9), (6.2, H + 1.0), (5.2, H + 2.2), (3.2, H + 3.1), (0, H + 3.5)], 28, (x0 + x1) / 2, (y0 + y1) / 2)


def arcades(k):
    """Covered walks round the garden, 5.4 m high, open to the garden; the outer wall along Wesselenyi utca has the same arches with grilles."""
    H = 5.4
    def walk(p, q, n, d, outer_open):
        """p -> q: street side (outside on the right); d: depth of the walk towards the garden"""
        with k.along(p, q) as L:
            if k.lod == 2:
                with k.use("travertine"):
                    k.box(L, d, H + 0.4, L / 2, d / 2)
                return
            w = L / n * 0.68
            ops = [arched(L * (i + 0.5) / n, 0.0, w, 4.5, "open", n=8) for i in range(n)]
            low = s.box(-1, -1, L + 1, 1.0)
            front = [(o[0].difference(low), "open") for o in ops] if outer_open else []
            with k.use("travertine"):
                s.wall(k, L, H + 1.5, front, depth=0.4, z=-1.5)
                s.plane(k, s.box(0, 0, L, H).difference(shapely.union_all([o[0] for o in front])) if front else s.box(0, 0, L, H), 0.4, back=True)
                with k.at(L, d, yaw=180):
                    s.wall(k, L, H + 1.5, ops, depth=0.4, z=-1.5)
                    s.plane(k, s.box(0, 0, L, H).difference(shapely.union_all([o[0] for o in ops])), 0.4, back=True)
                k.flat([(0, 0.4), (L, 0.4), (L, d - 0.4), (0, d - 0.4)], H - 0.3, up=False)
                k.cornice([(0, 0), (L, 0)], 0.25, 0.35, H - 0.1, kind="simple")
                with k.at(0, 0.1):
                    s.shape_row(k, L, H + 0.25, LOW_STEP, 1.0, t=0.25)
                k.box(L, 0.3, 0.45, L / 2, d - 0.15, H)
            if front:
                with k.use("grille"):
                    for o in front:
                        s.plane(k, o[0], 0.2); s.plane(k, o[0], 0.21, back=True)
            with k.use("zinc"):
                k.flat([(0, 0), (L, 0), (L, d), (0, d)], H + 0.29)
            with k.use("floor"):
                k.box(L, d - 0.7, 1.1, L / 2, d / 2, -1.0)
        k.lamp((p[0] + q[0]) / 2 + (1.5 if d > 0 else 0), (p[1] + q[1]) / 2, 4.2, 6)
    walk((-42.8, 26.8), (-42.8, -17.9), 14, 2.95, True)
    walk((-13.4 + 3.0, 34.3), (-13.4 + 3.0, -17.8), 13, 3.0, False)
    # gatehouses beside the temple
    for x0, x1, y0, y1 in ((-42.75, -35.0, 26.8, 33.7), (-17.2, -13.4, 26.4, 34.3)):
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if k.lod == 2:
            with k.use("travertine"):
                k.prism(P, 0, 6.3)
            continue
        for p, q in zip(P, P[1:] + P[:1]):
            with k.along(p, q) as L, k.use("travertine"):
                s.wall(k, L, 7.5, [arched(L / 2, 0, 2.6, 4.6, "door", n=8)] if L > 5 else [], depth=0.6, z=-1.5)
                with k.at(0, 0.1):
                    s.shape_row(k, L, 6.2, LOW_STEP, 1.0, t=0.25)
        with k.use("travertine"):
            k.cornice(P, 0.25, 0.35, 5.9, closed=True, kind="simple")
        with k.use("zinc"):
            k.flat(P, 6.29)


def fence(k):
    """Iron fence of the forecourt between the two wings, 2.6 m high, with two gate pillars and four lamps."""
    if k.lod == 2:
        return
    y = -38.45
    with k.use("lime"):
        k.sweep([(0.18, -1.2), (0.18, 0.32), (-0.18, 0.32), (-0.18, -1.2)], [(-9.9, y), (CX - 2.2, y)])
        k.sweep([(0.18, -1.2), (0.18, 0.32), (-0.18, 0.32), (-0.18, -1.2)], [(CX + 2.2, y), (12.6, y)])
    s.rail_fence(k, [(-9.9, y), (CX - 2.2, y)], 2.3, 0.32, tips=0.22, lattice="bars")
    s.rail_fence(k, [(CX + 2.2, y), (12.6, y)], 2.3, 0.32, tips=0.22, lattice="bars")
    for sx in (-1, 1):                                                   # the gate stands open
        with k.at(CX + sx * 2.2, y):
            with k.use("iron"):
                k.box(0.16, 0.16, 3.0, 0, 0, -0.2)
                k.sphere(0.13, 0, 0, 2.95, 6)
            s.rail_fence(k, [(0, 0), (0.25 * sx, 2.1)] if sx > 0 else [(0.25 * sx, 2.1), (0, 0)], 2.4, 0.1, tips=0.2, lattice="bars", posts=False)
        with k.at(CX + sx * 6.4, -36.4):                                 # lamp posts of the court (photograph 05)
            with k.use("iron"):
                k.lathe([(0.24, 0), (0.24, 0.25), (0.14, 0.4), (0.12, 1.1), (0.16, 1.2), (0.07, 1.4), (0.05, 3.1)], 8)
                if k.lod == 0:
                    a = [(0.36 * math.cos(t), 0, 3.6 + 0.5 * math.sin(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, 13)]
                    k.tube(a, 0.025, 5, caps=False)
            with k.use("lamp"):
                k.lathe([(0, 3.33), (0.12, 3.35), (0.2, 3.65), (0.17, 3.85), (0.05, 3.95)], 8)
            k.lamp(0, 0, 3.6, 6)


def tree_of_life(k, x, y):
    """Memorial to the Hungarian Jewish martyrs (Imre Varga, 1991): weeping willow of steel behind the synagogue, about 5 m high, on a plinth of red-brown granite, with a black double arch."""
    with k.at(x, y):
        with k.use("granite"):
            k.box(8.4, 4.6, 0.95 + 1.0, 0, 0, -1.0)
        if k.lod == 2:
            with k.use("steel"):
                k.lathe([(0.4, 1), (2.6, 2.6), (2.4, 4.4), (0, 5.4)], 7)
            return
        with k.use("iron"):
            for sx in (-0.62, 0.0, 0.62):
                k.box(0.2, 0.7, 5.6, sx + 1.0, 0.6, 0.95)
            k.box(1.44, 0.7, 0.5, 1.0, 0.6, 6.4, bottom=True)
        rng = np.random.default_rng(7)
        with k.use("steel"), k.nocollide():
            heads = []
            for i, (a, r, h) in enumerate([(0, 0.0, 3.6), (40, 1.5, 2.6), (110, 1.4, 3.0), (170, 2.1, 2.5), (225, 1.5, 2.9), (300, 1.7, 2.4), (345, 2.5, 2.0), (200, 3.0, 1.7)]):
                p = np.array([r * math.cos(math.radians(a)) - 0.4, 0.6 * r * math.sin(math.radians(a)), 0.95 + h])
                k.tube([(-0.4, 0, 0.9), (-0.4 + (p[0] + 0.4) * 0.35, p[1] * 0.35, 0.95 + h * 0.5), p], [0.22, 0.14, 0.08], 6, caps=False)
                heads.append(p)
            if k.lod:
                for p in heads:
                    k.lathe([(1.0, p[2] - 1.2), (0.95, p[2] - 0.2), (0.55, p[2] + 0.3), (0, p[2] + 0.45)], 7, p[0], p[1])
                return
            v, f = [], []
            for p in heads:                                              # twigs: flat steel strips that rise and hang down
                for j in range(26):
                    a, reach, drop = 2 * math.pi * (j + rng.random()) / 26, 0.7 + 0.8 * rng.random(), min(p[2] - 1.0, 1.2 + 1.6 * rng.random())
                    d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]) * 0.028
                    line = [p + d * reach * u + [0, 0, w] for u, w in ((0, 0), (0.3, 0.42), (0.65, 0.5), (0.9, 0.12), (1.0, -drop * 0.5), (1.04, -drop))]
                    b = len(v)
                    v += [q for c in line for q in (c - side, c + side)]
                    f += [t for i in range(5) for m in [b + 2 * i] for t in ([m, m + 1, m + 3], [m, m + 3, m + 2])]
            v, f = np.array(v), np.array(f)
            k.mesh(np.concatenate([v, v + [0.012, 0.012, -0.012]]), np.concatenate([f, f[:, ::-1] + len(v)]))


def build(k):
    materials(k)
    hall(k)
    front(k)
    wings(k)
    temple(k)
    arcades(k)
    fence(k)
    tree_of_life(k, -6.9, 54.5)                                       # place from OpenStreetMap
    for x, y, p in ((CX - 3, -45, 170), (CX + 3.5, -45, 170), (-24, -46, 170), (-36, -46, 150), (CX - 5.5, -36, 45), (CX + 5.5, -36, 45), (24, -46, 90)):
        k.flood(x, y, 1.0, p)
    for c in (CX - 9, CX + 9):                                           # the towers have their own lights on the roofs of the wings
        for dx, dy in ((-7, -7), (7, -7), (7, 6), (-7, 6)):
            k.flood(c + dx, YT + 2.85 + dy, 25.0, 60)


REPLACES = ["w223530620", "w223530621", "w223530622", "w223530623", "w223530625", "w223530626", "w385832061"]

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        views = [((-3, -72, 1.7), (-3, -30, 17), 62), ((4.1, -74.8, 35.5), (2.2, -26.2, 24), 60), ((CX, -44, 1.7), (CX, -29, 14), 80), ((-55, -80, 1.7), (-14, -30, 14), 60), ((30, 95, 40), (0, 20, 10), 50), ((CX - 30, -62, 45), (CX - 6, -28, 36), 26)]
        preview(build, sys.argv[2], views, size=(640, 440), lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        s.export("dohany_synagogue", shared_hidden.seen_only(lit_windows(build)), rays=(56, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=REPLACES,
                 info={"name": "Dohány utcai zsinagóga", "name_en": "Dohany Street Synagogue", "year": 1859, "architect": "Ludwig Förster"})
