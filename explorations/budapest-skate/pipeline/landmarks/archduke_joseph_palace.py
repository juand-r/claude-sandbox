"""Palace of Archduke Joseph, Szent Gyorgy ter: Floris Korb and Kalman Giergl, 1902 to 1905; pulled down in 1968 and built again on the old foundations from 2022. The outside of the main block stood finished in April 2026.

Measured: outline from the map (front 48.7 m, side 48.4 m, long back 73.8 m). Heights and window axes of the front from photograph 02 of 17 April 2026 (known focal length, 3 pixels off): first string
course 5.1, main string course 17.4, small arches to 22.7, waves of the parapet to 25.3, cornice of the towers 28.3 to 29.2, their top 32.6, coat of arms 28.5, flagpole 37.3 m. North-west side with its
thirteen axes, loggias, turrets and the corner building at the back from photograph 03 (heights within half a metre, places along the wall within one).
Guessed: the whole back to the slope, the south-east side and the wing beside it (both still behind scaffolding), all roofs behind the parapets, and that nothing of the scaffolding is left in December.
Left out: the low building with a pergola between the palace and the royal palace; the map does not have it yet.

z = 0 lies 159.17 m above the sea; the square before the front rises from +1.0 to +2.9 m, the slope behind falls to -8 m.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_4 as s4  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import arched, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -263.8, -40.9, 53.4, 159.17
XL, XR, YF, YB, YC, XE = -28.23, 20.42, -26.2, 22.25, 11.25, 45.7   # main block, inner corner and end of the wing
XM = (XL + XR) / 2                                                 # axis of the front
AXES = (0.0, 3.81, 7.9, 11.48, 15.07)                              # windows of the front from the axis
TOWER, TW, TD = 20.38, 6.7, 8.5                                    # window axis of the towers, their width and depth
SIDE = [-15.6, -12.5, -9.4, -6.3, -3.2, -0.2, 2.8, 5.7, 8.5]       # windows of the north-west side; those of the corner building follow
CORNER = [11.7, 14.6, 17.5, 20.4]
FOOT = -9.8
BAND, G0, F1, STR, F2, ARC, PAR = 5.1, 6.23, 11.78, 17.4, 17.55, 22.7, 24.0


def materials(k):
    new = 0.68                                                     # plaster and stone of 2022 to 2026: below 0.7 the game does not make them old (weathered() in models.js)
    k.material("wall", "#bdb3a5", rough=new, pattern="rustic", size=(60.0, 0.42), line=0.018, color2="#857a6d", vary=0.04)
    k.material("taupe", "#a0968b", rough=new, pattern="rustic", size=(60.0, 0.42), line=0.018, color2="#6f665c", vary=0.04)   # front between the towers
    k.material("boss", "#d0c7b7", rough=new, pattern="ashlar", size=(0.55, 0.25), line=0.014, color2="#b9ad9b", color3="#c4baa8", vary=0.12)   # rough hewn blocks
    k.material("base", "#c9c0b0", rough=new, pattern="ashlar", size=(1.5, 0.6), line=0.02, color2="#a59a88", vary=0.07)
    k.material("cellar", "#c9b795", rough=new, pattern="ashlar", size=(0.5, 0.31), line=0.014, color2="#a8966f", color3="#b9a988", vary=0.14)
    k.material("trim", "#dad4c8", rough=new, vary=0.05)
    k.material("panel", "#a0968a", rough=new, vary=0.22)
    k.material("glass", "#3c4650", rough=0.12, kind="window", pattern="panes", size=(0.6, 1.35), line=0.085, color2="#e6e4de", sash="transom", inside="hall", lit=0.2)
    k.material("dark", "#3b3834", rough=0.8)
    k.material("door", "#8f6a3c", rough=0.6, pattern="planks", size=(0.3, 5.0), line=0.02, color2="#5d4426", vary=0.1)
    k.material("zinc", "#6d7678", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 6.0), line=0.03, color2="#535b5d", vary=0.08)
    k.material("iron", "#3a3d3f", rough=0.5, metal=0.5)
    k.material("gold", "#b08a45", rough=0.4, metal=0.6)


def openings(k, ops, outline, glass="glass", depth=0.3, wall="wall"):
    """Wall with windows, of light stone up to the first floor and of striped plaster above; at the farthest level the windows are plates before a closed wall, two triangles each."""
    for z0, z1, mat in ((-99, 11.2, "base"), (11.2, 99, wall)):
        area = outline.intersection(shapely.box(-99, z0, 99, z1))
        here = [o for o in ops if z0 < o[0].bounds[1] < z1]
        if area.is_empty:
            continue
        with k.use(mat):
            if k.lod < 2:
                high = [o for o in here if o[1] == "window" and np.ptp([b[1] for b in o[0].exterior.coords]) > 1.5 and o[0].bounds[1] < 23.5] if glass == "glass" else []   # the arches at the top of the towers are open
                rest = [o for o in here if o not in high]
                k.wall(1, 1, kb.pierced(k, high, depth, glass) + rest, depth, outline=area, glass="dark" if high or z0 < 0 else glass, reveal="trim")
            else:
                s14.sheet(k, area, 0.0)
    for o in ops:
        a, z0, b, z1 = o[0].bounds
        if k.lod == 2 and z1 > 5:                                  # cellar windows are too small to be seen from afar
            kb.glaze(k, o, -0.04, "door" if o[1] == "door" else glass)
        if k.lod == 0 and o[1] == "window" and z1 < 5:             # bars before the cellar windows
            with k.use("iron"):
                for i in range(1, 6):
                    x = a + (b - a) * i / 6
                    k.face([(x - 0.02, 0.12, z0), (x + 0.02, 0.12, z0), (x + 0.02, 0.12, z1), (x - 0.02, 0.12, z1)])


def bay(k, x, rich=False, low=True, cellar=True, carved=False):
    """All windows above each other on one axis, with their stone frames. rich: gables and shields as in the towers and the middle of the front; carved: ornament below the first floor."""
    ops = [rect(x, F1, 1.2, 2.7), rect(x, F2, 1.2, 2.2)] + ([rect(x, G0, 1.35, 2.7)] if low else []) + ([rect(x, 2.95, 1.1, 1.15)] if cellar else [])
    if k.lod == 2:
        return ops
    with k.use("trim"):
        s8.frame(k, ops[0], 0.2, 0.1); s8.frame(k, ops[1], 0.18, 0.09)
        s8.block(k, x - 0.85, x + 0.85, F1 - 0.2, F1, 0.2)
        if rich:
            s8.hood(k, x, 15.0, 2.3, "triangle", 0.36, 0.2, 0.75)
            s8.block(k, x - 0.95, x + 0.95, 19.9, 20.1, 0.22)
            if k.lod == 0:
                kb.shield(k, x, 16.3, 0.42); kb.shield(k, x, 20.75, 0.45)
        else:
            s8.hood(k, x, 15.0, 1.9, "flat", 0.36, 0.3)
            if k.lod == 0:
                for s in (-1, 1):
                    kb.console(k, x + s * 0.68, 14.3, 0.2, 0.7, 0.3, False)
                kb.boss(k, [(x - 0.2, 14.5), (x + 0.2, 14.5), (x + 0.3, 15.0), (x, 15.12), (x - 0.3, 15.0)], 0.22)
                s8.block(k, x - 0.45, x + 0.45, 19.95, 20.25, 0.12)
                for s in (-1, 1):                                  # ears of the upper frames
                    s8.block(k, x + s * 0.85 - 0.07, x + s * 0.85 + 0.07, 19.2, 19.8, 0.12)
        if carved and k.lod == 0:                                  # shield between festoons below the window of the first floor
            kb.boss(k, kb.oval(x, 11.05, 0.24, 0.3, 8), 0.2, -0.14, 0.05)
            for s in (-1, 1):
                kb.stroke(k, [(x + s * 0.22, 11.35), (x + s * 0.5, 11.05), (x + s * 0.85, 11.3), (x + s * 0.88, 10.9)], 0.08, 0.14, -0.1)
                kb.stroke(k, [(x + s * 0.1, 10.72), (x + s * 0.45, 10.68), (x + s * 0.5, 10.92), (x + s * 0.34, 10.9)], 0.07, 0.12, -0.1)
        if low:
            s8.block(k, x - 0.95, x + 0.95, G0 - 0.22, G0, 0.3)
            if k.lod == 0:
                for s in (-1, 1):
                    kb.console(k, x + s * 0.72, G0 - 0.85, 0.26, 0.63, 0.26, False)
                    s8.relief(k, Polygon([(x + s * 0.28, 9.0), (x + s * 0.75, 9.0), (x + s * 1.05, 10.0), (x + s * 0.4, 10.0)]), 0.14)
                s8.relief(k, Polygon([(x - 0.2, 8.95), (x + 0.2, 8.95), (x + 0.3, 10.1), (x - 0.3, 10.1)]), 0.24)
    return ops


def bands(k, L, foot, x0=0.0, boss=True):
    """Level mouldings and bossed ground floor of a side: from x0 to x0 + L."""
    a, b = x0, x0 + L
    with k.use("trim"):
        kb.plate(k, a, b, 4.5, BAND, 0.3 if k.lod < 2 else 0.05)
        if k.lod < 2:
            s8.block(k, a, b, BAND, 5.65, 0.16); s8.block(k, a, b, 9.35, 9.6, 0.12)
            s8.block(k, a, b, 11.0, 11.35, 0.14)
        s8.strip(k, L, (a + b) / 2, STR - 0.75, 0.75, 0.42) if k.lod < 2 else kb.plate(k, a, b, STR - 0.6, STR, 0.05)
        if k.lod == 0:
            n = int(L / 0.95)
            for i in range(n):                                     # small consoles between the storeys
                x = a + L * (i + 0.5) / n
                s8.block(k, x - 0.22, x + 0.22, 10.45, 10.62, 0.16); s8.block(k, x - 0.22, x + 0.22, 10.75, 10.92, 0.16)


def bosses(k, L, axes, half=0.95, x0=0.0):
    """Rough blocks between the windows of the ground floor and of the cellar."""
    if k.lod == 2:
        return
    edges = [x0] + [e for x in sorted(axes) for e in (x - half, x + half)] + [x0 + L]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a < 0.3:
            continue
        with k.use("boss"):
            for i in range(6 if k.lod == 0 else 1):
                z, h = 5.72 + 0.6 * i, 0.55 if k.lod == 0 else 3.5
                s8.block(k, a, b, z, z + h, 0.13)
        with k.use("cellar"):
            for i in range(2 if k.lod == 0 else 1):
                z, h = 3.0 + 0.72 * i, 0.66 if k.lod == 0 else 1.38
                s8.block(k, a, b, z, z + h, 0.2)


def arcade(k, a, b, top=ARC):
    """Row of small arches on consoles below the parapet."""
    with k.use("trim"):
        if k.lod == 2:
            kb.plate(k, a, b, top - 0.5, top, 0.3)
            return
        s8.block(k, a, b, top - 0.35, top, 0.42)
        n = max(2, round((b - a) / 0.9))
        w = (b - a) / n
        if k.lod == 0:
            for i in range(n):
                x = a + w * (i + 0.5)
                arc = [(x + w * 0.36 * math.cos(t), top - 0.95 + w * 0.36 * math.sin(t)) for t in np.linspace(0, math.pi, 5)]
                s8.relief(k, Polygon([(x - w / 2, top - 0.95), (x - w / 2, top - 0.35), (x + w / 2, top - 0.35), (x + w / 2, top - 0.95), *arc]), 0.32)
            for i in range(n + 1):
                x = min(max(a + w * i, a + 0.12), b - 0.12)
                s8.block(k, x - 0.11, x + 0.11, top - 1.3, top - 0.95, 0.26)
        else:
            s8.block(k, a, b, top - 0.75, top - 0.35, 0.28)


def waves(k, peaks, y=0.0, low=PAR, high=25.0):
    """Parapet whose upper edge hangs in curves between small pinnacles at the places `peaks`."""
    n = {0: 6, 1: 3, 2: 2}[k.lod]
    line = []
    for a, b in zip(peaks[:-1], peaks[1:]):
        line += [(a + (b - a) * t, high - (high - low) * (1 - (2 * t - 1) ** 2) ** 0.8) for t in np.linspace(0, 1, n, endpoint=False)]
    line.append((peaks[-1], high))
    wall = Polygon([(peaks[0], ARC - 0.05), (peaks[-1], ARC - 0.05), *line[::-1]])
    with k.use("trim"):
        with k.at(0, y, 0):
            with k.use("panel"):
                s14.sheet(k, wall, 0.0)
            with k.at(0, 0.45, 0, yaw=180):
                s14.sheet(k, shapely.affinity.scale(wall, -1, 1, origin=(0, 0)), 0.0)
            for u, o in ((peaks[0], 1), (peaks[-1], -1)):          # ends
                f = [(u, 0.45, ARC - 0.05), (u, 0, ARC - 0.05), (u, 0, high), (u, 0.45, high)]
                k.face(f if o > 0 else f[::-1])
            f = 0.12 if k.lod < 2 else 0.0
            for p, q in zip(line[:-1], line[1:]):
                k.face([(p[0], -f, p[1]), (q[0], -f, q[1]), (q[0], 0.45, q[1]), (p[0], 0.45, p[1])])
            if k.lod < 2:
                s14.moulding(k, line, [(0, -0.3), (0.1, -0.26), (0.14, -0.14), (0.14, 0.0), (0, 0.0)])
                if k.lod == 0:                                     # second line below it, feet of the posts
                    s14.moulding(k, line, [(0, -0.56), (0.07, -0.53), (0.07, -0.46), (0, -0.43)])
                for p in peaks[1:-1]:
                    s8.block(k, p - 0.2, p + 0.2, ARC, high + 0.2, 0.2)
                    k.lathe([(0.13, high + 0.2), (0.26, high + 0.42), (0.14, high + 0.62), (0.18, high + 0.74), (0.02, high + 1.0)], 6 if k.lod == 0 else 4, p, 0.05)
                    if k.lod == 0:
                        kb.boss(k, [(p - 0.2, ARC + 0.5), (p, ARC + 0.1), (p + 0.2, ARC + 0.5), (p + 0.16, ARC + 1.0), (p - 0.16, ARC + 1.0)], 0.2, -0.2)


def turret(k, x, y):
    """Eight sided turret at the corner of a tower: short foot with scrolls, shaft in the colour of the wall between white ribs, open top with a small dome and a needle."""
    if k.lod == 2:
        with k.use("trim"):
            k.lathe([(0.2, 16.2), (0.75, 17.6), (0.75, 24.8), (0.02, 28.0)], 4, x, y)
        return
    ring = lambda q: [(x + q * math.cos(math.radians(22.5 + 45 * i)), y + q * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    with k.use("trim"):
        k.lathe([(0.1, 16.5), (0.38, 16.8), (0.5, 17.2), (0.8, 17.5), (0.8, 17.8), (0.62, 17.9)], 8, x, y, crease=30)
        k.lathe([(0.64, 22.0), (0.82, 22.3), (0.82, 22.6), (0.64, 22.7), (0.6, 24.25), (0.84, 24.5), (0.84, 24.75), (0.66, 24.9), (0.68, 25.3), (0.52, 25.8), (0.24, 26.1), (0.13, 26.5), (0.09, 27.2), (0.02, 29.3)], 8, x, y, crease=30)
        if k.lod == 0:
            for i in range(8):
                a = math.radians(22.5 + 45 * i)
                with k.at(x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), 17.9, yaw=22.5 + 45 * i):
                    k.box(0.13, 0.13, 4.1, top=False)
                with k.at(x, y, 0, yaw=45 * i), k.at(0, -0.58, 0):           # small gable over each side, dark slit below it
                    kb.boss(k, [(-0.24, 24.7), (0.24, 24.7), (0, 25.2)], 0.2, -0.12)
                    with k.use("dark"):
                        s14.sheet(k, arched(0, 23.0, 0.2, 1.05)[0], -0.025)
    with k.use("wall"):
        k.prism(ring(0.6), 17.9, 22.0, top=False)


def tower(k, s):
    """Corner tower; s = -1 the northern one, whose outer side with the two loggias is the only one seen in photographs."""
    x0, x1 = (XL, XL + TW) if s < 0 else (XR - TW, XR)
    y0, y1 = YF, YF + TD
    xc = XM + s * TOWER
    arch = arched(0, 24.05, 2.6, 3.85)
    top = 28.35
    sides = {"front": ((x0, y0), (x1, y0)), "right": ((x1, y0), (x1, y1)), "back": ((x1, y1), (x0, y1)), "left": ((x0, y1), (x0, y0))}
    outer = "left" if s < 0 else "right"
    for name, (a, b) in sides.items():
        L0 = math.dist(a, b)
        with k.along(a, b) as L:
            if name == "front":
                c = xc - x0
                axis = [c - 1.87, c + 1.87]
                ops = bay(k, c, rich=True, low=False, cellar=False) + [rect(x, G0, 1.35, 2.7) for x in axis] + [rect(x, 2.95, 1.1, 1.15) for x in axis]
                ops.append(kb.round_top(k, c, 24.05, 2.6, 3.85))
                openings(k, ops, shapely.box(0, FOOT, L, top))
                bosses(k, L, axis)
                bands(k, L, FOOT)
                with k.use("trim"):
                    if k.lod < 2:
                        s8.frame(k, ops[-1], 0.32, 0.16)
                        s8.block(k, c - 1.7, c + 1.7, 23.65, 24.05, 0.4)
                        for q in (-0.45, 0.45):
                            s8.block(k, c + q - 0.09, c + q + 0.09, 24.05, 27.6, 0.02)
                        for x in axis:
                            s8.block(k, x - 0.95, x + 0.95, G0 - 0.22, G0, 0.3)
                    if k.lod == 0:                                 # carved field under the open arch: shield with crown, festoons, leaves, two fluted feet
                        kb.cartouche(k, c, 22.35, 0.72, 0.5, True, -0.1, 0.95)
                        s14.moulding(k, [(c - 1.45, 21.25), (c - 0.9, 21.3), (c, 21.55), (c + 0.9, 21.3), (c + 1.45, 21.25)], [(0.1, 0), (0.42, 0.08), (0.45, 0.2), (0, 0.26)])
                        for q in (-1, 1):
                            kb.stroke(k, [(c + q * 1.0, 23.5), (c + q * 1.35, 23.0), (c + q * 1.3, 22.1), (c + q * 1.05, 21.5)], 0.2, 0.3, -0.05)
                            kb.palmette(k, c + q * 1.2, 21.5, 0.7, 0.2, 3, -0.05, 90)
                            kb.console(k, c + q * 1.5, 23.0, 0.3, 0.65, 0.4)
                        kb.boss(k, [(c - 0.28, 27.6), (c + 0.28, 27.6), (c + 0.4, 28.3), (c - 0.4, 28.3)], 0.35, 0, 0.1)
                    balcony(k, L / 2, L - 0.1, 1.4)
            elif name == outer:
                ops = [arched(x, 17.5, 2.65, 4.5) for x in (L / 2 - 1.85, L / 2 + 1.85)]
                openings(k, ops, shapely.box(0, FOOT, L, top), glass="dark", depth=1.0)
                bosses(k, L, [])
                bands(k, L, FOOT)
                if k.lod < 2:
                    with k.use("panel"):
                        s8.block(k, 1.0, L - 1.0, 11.4, 15.9, 0.02)
                    with k.use("trim"):
                        for op in ops:
                            s8.frame(k, op, 0.3, 0.14)
                            x = (op[0].bounds[0] + op[0].bounds[2]) / 2
                            s8.block(k, x - 1.3, x + 1.3, 17.42, 17.95, 0.12)
                            s8.hood(k, x, 22.5, 2.6, "triangle", 0.25, 0.16, 1.3)
                            if k.lod == 0:
                                k.lathe([(0.12, 23.9), (0.2, 24.1), (0.1, 24.4), (0.02, 24.6)], 6, x, -0.1)
            else:                                                  # sides to the roof
                openings(k, [kb.round_top(k, L / 2, 24.6, 1.6, 2.6)], shapely.box(0, ARC - 1.0, L, top))
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    with k.use("trim"):
        kb.eaves(k, ring, 1.0, 0.85, top - 0.02, closed=True)
        if k.lod == 0:
            o = xc - 1.6, xc + 1.6
            s8.modillions(k, [(o[0], y0), (o[1], y0)], step=0.75, w=0.28, d=0.75, h=0.34, z=top + 0.04)   # five brackets over the arch, a whole row on the sides
            for e in ((x0, y1 - 0.9), (x0, y0 + 0.9)), ((x1, y0 + 0.9), (x1, y1 - 0.9)):
                s8.modillions(k, list(e), step=0.6, w=0.24, d=0.75, h=0.3, z=top + 0.08)
            with k.at(0, y0, 0):                                   # carved blocks below the corners of the cornice
                for x in (x0 + 0.5, x1 - 0.5):
                    kb.console(k, x, top - 0.75, 0.55, 0.8, 0.6)
        k.flat([(x0 - 0.94, y0 - 0.94), (x1 + 0.94, y0 - 0.94), (x1 + 0.94, y1 + 0.94), (x0 - 0.94, y1 + 0.94)], top + 0.82)
        i = 0.75
        q = [(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)]
        k.prism(q, top + 0.8, 31.3)
        if k.lod < 2:
            k.prism([(p[0] + (0.15 if p[0] > XM + s * TOWER else -0.15), p[1] + (0.15 if p[1] > y0 + 3 else -0.15)) for p in q], 31.0, 31.35, bottom=True)
            for px, py in q:
                cx, cy = px + (0.5 if px < (x0 + x1) / 2 else -0.5), py + (0.5 if py < (y0 + y1) / 2 else -0.5)
                k.box(1.5, 1.5, 3.1, cx, cy, 29.2); k.box(1.8, 1.8, 0.3, cx, cy, 32.3, bottom=True)
                if k.lod == 0:
                    k.box(1.66, 1.66, 0.25, cx, cy, 31.55, bottom=True)
            if k.lod == 0:                                         # shell between two scrolls on the parapet, over the front and over the outer side
                with k.at(0, y0 + i, 0):
                    kb.palmette(k, xc, 29.35, 1.5, 0.3, 7, 0, 170)
                    for e in (-1, 1):
                        kb.stroke(k, kb.scroll(xc + e * 1.25, 30.0, 0.42, 1.2, 90, -e, (xc + e * 0.5, 31.1), 9), 0.16, 0.3)
    turret(k, x0 if s < 0 else x1, y0)
    if s < 0:
        turret(k, x0, y1)


def balcony(k, c, w, out, z=10.05):
    """Heavy stone balcony: closed parapet with a carved middle and a wavy edge, on large brackets."""
    x0, x1 = c - w / 2, c + w / 2
    if k.lod:
        s8.block(k, x0, x1, z + 0.45, 11.75, out)
        return
    s8.block(k, x0 - 0.06, x1 + 0.06, z + 0.45, z + 0.62, out + 0.08); s8.block(k, x0, x1, z + 0.62, z + 0.8, out)
    s8.block(k, x0 + 0.08, x1 - 0.08, z + 0.8, 11.55, out - 0.1); s8.block(k, x0, x1, 11.55, 11.75, out)
    n = max(2, round(w / 1.9))
    for i in range(n + 1):
        x = x0 + 0.45 + (w - 0.9) * i / n
        kb.console(k, x, z - 1.15, 0.42, 1.6, out - 0.08)
        s8.block(k, x - 0.22, x + 0.22, z + 0.8, 12.0, out - 0.02)
        kb.boss(k, kb.oval(x, 12.05, 0.2, 0.16, 8), 0.16, -out + 0.15, 0.08)
    with k.at(0, -out + 0.1, 0):                                   # shield between scrolls and festoons
        kb.boss(k, kb.oval(c, 11.25, 0.34, 0.38, 10), 0.1, 0, 0.06)
        kb.stroke(k, [*kb.oval(c, 11.25, 0.38, 0.42, 10), (c + 0.38, 11.25)], 0.06, 0.12, 0, (1, 1, 1))
        for s in (-1, 1):
            kb.stroke(k, kb.scroll(c + s * 0.72, 11.2, 0.24, 1.1, 90, -s, (c + s * 0.3, 11.62), 8), 0.07, 0.13)
            kb.swag(k, c + s * (w / 4 + 0.45), 11.45, w / 2 - 1.6, 0.28, 0.07, 0.1, 0.2, 6)
        s8.relief(k, [(c - 0.9, 11.64), (c + 0.9, 11.64), (c + 0.5, 11.95), (c, 12.08), (c - 0.5, 11.95)], 0.12, 0.05)


def arms(k):
    """Coat of arms over the middle of the front: shield with crown between two griffins, scrolls, flagpole."""
    with k.at(XM, YF - 0.3, 0):
        q = [(-3.0, ARC), (3.0, ARC), (2.6, 24.2), (1.9, 24.9), (1.75, 26.3), (1.1, 27.4), (0.45, 27.9), (0, 28.5), (-0.45, 27.9), (-1.1, 27.4), (-1.75, 26.3), (-1.9, 24.9), (-2.6, 24.2)]
        if k.lod == 0:                                             # plate behind the carving, slimmer than the whole
            q = [(-3.0, ARC), (3.0, ARC), (2.7, 23.7), (1.75, 24.2), (1.6, 26.2), (1.25, 27.3), (0.7, 27.95), (-0.7, 27.95), (-1.25, 27.3), (-1.6, 26.2), (-1.75, 24.2), (-2.7, 23.7)]
        with k.use("trim"):
            s8.relief(k, Polygon(q), 0.35 if k.lod else 0.2)
            with k.at(yaw=180):
                s8.relief(k, Polygon(q), 0.5)
            if k.lod == 1:
                s8.relief(k, Polygon([(-0.95, 26.2), (-1.05, 25.2), (-0.6, 23.9), (0, 23.4), (0.6, 23.9), (1.05, 25.2), (0.95, 26.2), (0, 26.5)]), 0.6)
                for s in (-1, 1):
                    s8.relief(k, Polygon(s4.circle(s * 1.75, 24.6, 0.55, 8)), 0.52)
            if k.lod == 0:
                kb.cartouche(k, 0, 24.3, 1.05, 0.5, False, -0.2, 0.95)
                s14.moulding(k, [(-1.72, 26.2), (-1.3, 27.35), (-0.7, 28.0), (0.7, 28.0), (1.3, 27.35), (1.72, 26.2)][::1], [(0.15, -0.05), (0.5, 0.05), (0.52, 0.2), (0, 0.28)])
                s8.block(k, -0.35, 0.35, 28.1, 28.5, 0.4)
                for s in (-1, 1):
                    kb.stroke(k, kb.scroll(s * 2.45, 23.75, 0.62, 1.3, 90, -s, (s * 1.3, 24.5), 11), 0.17, 0.35, -0.1)
                    kb.stroke(k, [(s * 2.2, 23.0), (s * 1.5, 23.35), (s * 0.7, 23.2), (0, 23.45)], 0.2, 0.35, -0.2)
                    kb.palmette(k, s * 2.9, 22.9, 0.9, 0.25, 4, -0.1, 110)
                    with k.nocollide():                            # griffin: haunches, chest, head, wing, paw on the shield
                        k.blobs([("cap", s * 1.75, -0.35, 23.7, s * 1.5, -0.45, 24.9, 0.36, 0.3), ("cap", s * 1.5, -0.45, 24.9, s * 1.42, -0.5, 25.7, 0.28, 0.17), (s * 1.3, -0.58, 25.95, 0.27, 0.2, 0.2), ("cap", s * 1.72, -0.25, 25.0, s * 2.35, -0.15, 26.3, 0.22, 0.08),
                                 ("cap", s * 2.05, -0.2, 25.3, s * 2.55, -0.15, 25.6, 0.2, 0.06), ("cap", s * 1.45, -0.6, 25.1, s * 0.95, -0.66, 25.35, 0.13, 0.09), ("cap", s * 1.6, -0.55, 23.9, s * 1.05, -0.6, 23.75, 0.15, 0.1)], 0.085, 0.3, 480)
                with k.use("gold"):                                # crown: hoop, four arches, ball and cross
                    s8.block(k, -0.6, 0.6, 25.75, 25.98, 0.5)
                    for a in (-0.52, -0.18, 0.18, 0.52):
                        kb.stroke(k, [(a, 25.95), (a * 1.3, 26.35), (a * 0.75, 26.75), (0, 26.9)], 0.09, 0.14, -0.38, (1, 1, 0.8))
                    kb.boss(k, kb.oval(0, 27.02, 0.15, 0.15, 7), 0.16, -0.38, 0.05)
                    s8.block(k, -0.05, 0.05, 27.1, 27.5, 0.46); s8.block(k, -0.15, 0.15, 27.28, 27.37, 0.46)
        with k.use("iron"):
            k.tube([(0.4, 0.4, 24.0), (0.4, 0.4, 37.3)], 0.1 if k.lod < 2 else 0.14, 6 if k.lod == 0 else 3)


def front(k):
    a, b = XL + TW, XR - TW
    with k.at(0, YF, 0):
        for s in (-1, 1):                                          # the wings between towers and middle part
            axes = [XM + s * x for x in AXES[2:]]
            p, q = (a, XM - 5.15) if s < 0 else (XM + 5.15, b)
            ops = [o for x in axes for o in bay(k, x, carved=True)]
            openings(k, ops, shapely.box(p, FOOT, q, ARC), wall="taupe")
            bosses(k, q - p, axes, x0=p)
            bands(k, q - p, FOOT, p)
            arcade(k, p, q)
            if k.lod == 0:                                         # fields of rough plaster between the upper windows, each on a small scroll
                o = sorted(axes)
                for x in [(u + v) / 2 for u, v in zip(o[:-1], o[1:])]:
                    with k.use("panel"):
                        s14.sheet(k, s8.box_poly(x - 0.5, 18.3, x + 0.5, 21.3), -0.03)
                    with k.use("trim"):
                        kb.panel(k, x - 0.6, x + 0.6, 18.2, 21.4, 0.1, 0.09)
                        kb.console(k, x, 17.5, 0.3, 0.7, 0.24)
        with k.at(0, -0.3, 0):                                     # middle part
            axes = [XM + x for x in (-AXES[1], 0, AXES[1])]
            p, q = XM - 5.15, XM + 5.15
            ops = [o for i, x in enumerate(axes) for o in bay(k, x, rich=i != 1)]
            openings(k, ops, shapely.box(p, FOOT, q, ARC), wall="taupe")
            bosses(k, q - p, axes, x0=p)
            bands(k, q - p, FOOT, p)
            arcade(k, p, q)
            with k.use("trim"):
                for u in (p, q - 0.55):
                    kb.plate(k, u, u + 0.55, 11.4, ARC, 0.14)
                balcony(k, XM, 11.0, 1.3)
        with k.use("wall"):
            for x, o in ((XM - 5.15, 1), (XM + 5.15, -1)):         # edges of the middle part
                f = [(x, 0, FOOT), (x, -0.3, FOOT), (x, -0.3, ARC), (x, 0, ARC)]
                k.face(f if o > 0 else f[::-1])
        steps = [XM - 17.65 + 0.7, XM - 13.28, XM - 9.69, XM - 5.9]
        waves(k, [a] + steps[1:] + [XM - 2.6], -0.2); waves(k, [XM + 2.6] + [2 * XM - x for x in steps[1:]][::-1] + [b], -0.2)
    arms(k)


def side(k):
    """North-west side and the corner building at its end."""
    with k.along((XL, YC - 1.3), (XL, YF + TD)) as L:              # runs towards the front: x = 9.95 - y
        at = lambda y: YC - 1.3 - y
        ops = []
        for i, y in enumerate(SIDE):
            ops += bay(k, at(y), low=i != 1, cellar=i != 1)
        ops.append(arched(at(SIDE[1]), 0.7, 1.9, 4.6, "door"))
        openings(k, ops, shapely.box(0, FOOT, L, 23.0))
        bosses(k, L, [at(y) for y in SIDE])
        bands(k, L, FOOT)
        with k.use("trim"):
            kb.eaves(k, [(0, 0), (L, 0)], 0.5, 0.75, 22.85)
            balcony(k, at(SIDE[0]), 3.4, 1.2)
            if k.lod < 2:
                s8.frame(k, ops[-1], 0.35, 0.2)
                for y in (-14.0, 6.9):
                    s8.urn(k, 1.9, at(y), 0.2, 23.6, 6)
    x, y0 = XL - 0.45, YC - 1.3
    with k.along((x, YB), (x, y0)) as L:
        axes = [YB - y for y in CORNER]
        ops = [o for u in axes for o in bay(k, u)]
        openings(k, ops, shapely.box(0, FOOT, L, ARC))
        bosses(k, L, axes); bands(k, L, FOOT); arcade(k, 0, L)
        waves(k, [0.0] + [(p + q) / 2 for p, q in zip(axes[::-1][:-1], axes[::-1][1:])] + [L], -0.15)
    with k.use("wall"):
        k.face([(x, y0, FOOT), (XL, y0, FOOT), (XL, y0, 25.0), (x, y0, 25.0)])


def back(k):
    """Back to the slope, south-east side and wing: the storeys of the other sides, nothing here is seen in a photograph."""
    for a, b, foot in (((XE, YB), (XL - 0.45, YB), FOOT), ((XR, YF + TD), (XR, YC), -1.0), ((XR, YC), (XE, YC), -4.0), ((XE, YC), (XE, YB), -4.5)):
        L0 = math.dist(a, b)
        n = round(L0 / 3.1)
        with k.along(a, b) as L:
            axes = [L * (i + 0.5) / n for i in range(n)]
            ops = [rect(x, z, w, h) for x in axes for z, w, h in ((G0, 1.3, 2.6), (F1, 1.2, 2.6), (F2, 1.2, 2.1)) if k.lod < 2 or L0 > 50 or z > G0]
            if L0 > 50:                                            # cellar storeys above the slope
                ops += [rect(x, z, 1.2, 1.8) for i, x in enumerate(axes) if x > L * 0.3 for z in (-1.0, 2.2)]
            openings(k, ops, shapely.box(0, foot, L, 23.0))
            with k.use("trim"):
                kb.plate(k, 0, L, 4.5, BAND, 0.3)
                kb.plate(k, 0, L, STR - 0.6, STR, 0.3)
                kb.eaves(k, [(0, 0), (L, 0)], 0.5, 0.75, 22.85)
                if k.lod == 0:
                    for op in ops:
                        u0, z0, u1, z1 = op[0].bounds
                        s8.frame(k, op, 0.18, 0.08); s8.block(k, u0 - 0.25, u1 + 0.25, z0 - 0.16, z0, 0.16)
                        if 11 < z0 < 12:
                            s8.hood(k, (u0 + u1) / 2, z1 + 0.4, 1.8, "flat", 0.3, 0.25)


def roofs(k):
    def mansard(x0, y0, x1, y1, z, h, i, sides):
        """Sloping sides i wide and h high round a flat roof; sides: which of front, right, back, left slope."""
        a = [x0 + (i if "l" in sides else 0), y0 + (i if "f" in sides else 0), x1 - (i if "r" in sides else 0), y1 - (i if "b" in sides else 0)]
        o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        u = [(a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])]
        for j in range(4):
            p, q = j, (j + 1) % 4
            if o[p] != u[p] or o[q] != u[q]:
                k.face([(*o[p], z), (*o[q], z), (*u[q], z + h), (*u[p], z + h)])
        k.flat(u, z + h)
    with k.use("zinc"):
        mansard(XL + 0.2, YF + 0.3, XR - 0.2, YB - 0.2, 23.4, 2.7, 3.6, "frbl")
        mansard(XR - 4.0, YC + 0.2, XE - 0.2, YB - 0.2, 23.4, 2.7, 3.6, "frb")
        q = [(XL + 0.3, YC - 0.6), (XL + 12.3, YC - 0.6), (XL + 12.3, YB - 0.4), (XL + 0.3, YB - 0.4)]
        k.frustum(q, 2.4, 0.56, z=23.4, top=False)                  # hollow tent roof over the corner building
        m = (XL + 6.3, (YC + YB) / 2 - 0.5)
        k.frustum([(m[0] + (x - m[0]) * 0.56, m[1] + (y - m[1]) * 0.56) for x, y in q], 3.6, 0.16, z=25.8)
        if k.lod < 2:
            for x in (-0.9, 0.9):
                k.lathe([(0.12, 28.9), (0.2, 29.3), (0.06, 29.6), (0.02, 31.0)], 6 if k.lod == 0 else 4, XL + 6.3 + x, (YC + YB) / 2 - 0.5)


def build(k):
    materials(k)
    kb.calm_walls(k)
    front(k)
    tower(k, -1); tower(k, 1)
    side(k)
    back(k)
    roofs(k)
    for x in (-14.0, 14.0):
        k.lamp(XM + x, YF - 1.0, 5.5, 8)
    k.lamp(XL - 0.9, SIDE[1], 6.0, 6)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(900, 700), views=[
            ((29.9, -48.4, 4.5), (-6, -26, 13), 58), ((-74, -35.2, 1.5), (-28, -8, 13), 50), ((-4, -75, 5), (-4, -26, 16), 48),
            ((-70, 70, 40), (-5, 10, 8), 45), ((70, -60, 60), (5, 0, 10), 45), ((-40, -45, 20), (-26, -24, 21), 45)])
    else:
        s8.export("archduke_joseph_palace", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w1251095752"], rays=(56, 32, 24),
                  info={"name": "József főhercegi palota (Archduke Joseph Palace)", "year": "1905, rebuilt 2022–2026", "architect": "Flóris Korb, Kálmán Giergl"})
