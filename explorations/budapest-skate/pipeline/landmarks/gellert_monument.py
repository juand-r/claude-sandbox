"""Monument of St Gellert on the slope of Gellert Hill, 1904: bronze bishop with raised cross by Gyula Jankovits on a rock, half circle of columns by Imre
Francsek, below it the artificial grotto, a balustrade bridge, the waterfall down to the river road, two pillars with eagles and the stairs left and right.

Map: ring of the colonnade (centre (0.5, -7), radius 12.1 to 13.9 m), statue, waterfall, basins, retaining walls, stairs with their numbers of steps.
Photographs 02, 03, 05, 06, whose cameras were solved together: statue 6.7 m (7 m in docs/landmarks.md), rock 4.5-5 m, pylons 13.5 m with ball, bridge deck 10.9 m
below the terrace, crown of the lower arch -12.2, crown of the grotto -6.2, foot of the pillars at the road -27.5, their capitals -23. The number of eleven columns (15.3
degrees apart) is from photographs 02, 05 and 07. The 6 m of the map for the height of the colonnade is wrong: wall 2.7, columns 5.9, beam 2.5 m.
Guessed: depth of the grottoes, the shape of the rock faces, the line of the lower stairs.

z = 0 is the terrace of the statue, 135.2 m above the sea, so that the foot of the pillars meets the road at 107.8 m (laser points there: 108.0 to 108.3).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import export  # noqa: E402
from shared_5 import balustrade, block, boulder, inner_only, lamp_post, rail, rock_sheet, save_weight, wall  # noqa: E402
from shared_ground import Ground  # noqa: E402

E, N, FRONT, GROUND = 390.79, -928.73, 64.7, 135.2
G = Ground(E, N, FRONT, GROUND)                         # height of the bare ground of the city in this frame
CX, CY, R0, R1 = 0.5, -7.0, 12.1, 13.9                  # ring of the colonnade
EDGE = -10.6                                            # front edge of the terrace
DECK, BRIDGE = -10.9, -26.0                             # bridge: level, line of its front
BX, HALF = 1.3, 5.1                                     # middle and half length of the bridge
ROAD = -27.4
FACE = (-4.9, -2.6, 5.4, 7.6)                           # x at which the rock face changes: ivy, dry rock, wet rock where the water runs, dry rock, ivy (photograph 03)
PILLARS = (-4.3, 6.9)                                   # x of the two pillars with eagles
FRONTWALL = -43.6                                       # line of the walls at the road


def materials(k):
    k.material("stone", "#cfc6b4", pattern="ashlar", size=(1.15, 0.56), line=0.012, color2="#8d8370", vary=0.16)
    k.material("trim", "#d3cab9", vary=0.14)
    k.material("column", "#d6cebd", vary=0.12)
    k.material("rough", "#a79b86", pattern="ashlar", size=(0.72, 0.38), line=0.04, color2="#6a604f", vary=0.3, strength=1.4)      # rustic retaining walls
    k.material("boulder", "#cfc9bc", vary=0.2)                                                                                    # white rock under the statue
    k.material("figure", "#dcd6ca", vary=0.08)
    k.material("rock", "#7c7364", rough=0.95, vary=0.42)
    k.material("wet", "#4a483b", rough=0.92, vary=0.45)                                                                           # rock with moss behind the fall; smooth, it looked like broken glass
    k.material("bronze", "#4f7f70", rough=0.62, metal=0.4, vary=0.24)
    k.material("darkbronze", "#33413b", rough=0.6, metal=0.45, vary=0.2)
    k.material("gold", "#c6a24a", rough=0.35, metal=0.7)
    k.material("paving", "#b3a997", pattern="paving", size=(0.6, 0.6), line=0.014, color2="#8c8271", vary=0.14)
    k.material("step", "#b9af9d", pattern="ashlar", size=(1.3, 9.0), line=0.012, color2="#8d8371", vary=0.12)
    k.material("water", "#32505a", rough=0.05, kind="glass", vary=0.03)
    k.material("fall", "#a9b4b0", rough=0.45, vary=0.2)
    k.material("iron", "#23282a", rough=0.5, metal=0.4)
    k.material("lattice", "#23282a", rough=0.5, metal=0.4, pattern="lattice", size=(0.42, 0.42), line=0.03)
    k.material("lamp", "#ffe6b8", kind="light")
    k.material("ivy", "#434d2a", rough=1.0, vary=0.5)


def ring(r, a0, a1, n):
    return [(CX + r * math.cos(t), CY + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]


def colonnade(k):
    """Eleven columns on a curved wall between two pylons, with a heavy beam."""
    n = (27, 15, 9)[k.lod]
    a0, a1 = 3.0, 177.0
    with k.use("stone"):
        for r, z0, z1, flip in ((12.2, -0.6, 2.5, True), (13.9, -3.5, 2.5, False)):       # wall under the columns, seen from inside and outside
            p = ring(r, a0, a1, n)
            p = p[::-1] if flip else p
            for a, b in zip(p[:-1], p[1:]):
                with k.along(a, b) as L:
                    wall(k, L, z1 - z0, z=z0)
    with k.use("trim"):
        cap = Polygon(ring(12.05, a0, a1, n) + ring(14.05, a1, a0, n))
        k.prism(cap, 2.45, 2.72, bottom=True)
        k.prism(Polygon(ring(11.95, a0, a1, n) + ring(12.3, a1, a0, n)), -0.4, 0.4)             # bench-like foot
    m = (12, 7, 5)[k.lod]
    for i in range(11):
        t = math.radians(90 + 15.3 * (i - 5))
        with k.at(CX + 13.0 * math.cos(t), CY + 13.0 * math.sin(t), 2.72, yaw=math.degrees(t) + 90), k.use("column"):
            if k.lod == 1:
                k.lathe([(0.56, 0), (0.45, 0.5), (0.385, 5.2), (0.56, 5.62)], m, crease=30)
                k.box(1.16, 1.16, 0.2, z=5.62)
            elif k.lod == 0:
                k.box(1.12, 1.12, 0.16)
                k.lathe([(0.45, 0.5), (0.445, 2.2), (0.385, 5.2)], m, crease=60)
                with k.nocollide():
                    k.lathe([(0.55, 0.16), (0.56, 0.3), (0.47, 0.42), (0.47, 0.5)], m, crease=50)
                    k.lathe([(0.385, 5.2), (0.44, 5.24), (0.44, 5.3), (0.39, 5.34), (0.39, 5.44), (0.56, 5.62)], m, crease=30)
                k.box(1.16, 1.16, 0.2, z=5.62, bottom=True)
            else:
                k.lathe([(0.45, 0), (0.39, 5.8)], 5)
    # beam: architrave, frieze, cornice with blocks, seen from both sides and from below
    prof = [(0, 0), (0, 0.86), (0.13, 0.92), (0.02, 1.0), (0.02, 1.5), (0.2, 1.66), (0.55, 1.72), (0.55, 1.98), (0.68, 2.25), (0.0, 2.46)]
    if k.lod:
        prof = [(0, 0), (0, 1.5), (0.6, 1.72), (0.66, 2.32), (0, 2.46)]
    z = 2.72 + 5.82
    with k.use("trim"), k.nocollide():
        k.sweep(prof, ring(13.55, a0, a1, n), z=z, caps=False)
        k.sweep(prof, ring(12.45, a1, a0, n), z=z, caps=False)
        band = Polygon(ring(12.45, a0, a1, n) + ring(13.55, a1, a0, n))
        k.flat(band, z, up=False); k.flat(band, z + 2.46)
        if k.lod == 0:                                                # blocks under the cornice
            for r, s in ((13.85, 1), (12.15, -1)):
                for t in np.arange(5.5, 175, 3.4):
                    a = math.radians(t)
                    with k.at(CX + r * math.cos(a), CY + r * math.sin(a), 0, yaw=t + 90):
                        k.box(0.3, 0.42, 0.2, 0, 0, z + 1.55, bottom=True, top=False)


def pylon(k, x, y, yaw, side):
    """End pylon with leaning sides, cornice, block and stone ball; wrought-iron lamp on its front."""
    def tier(w0, w1, z0, z1):
        a, b = [(-w0 / 2, -w0 / 2), (w0 / 2, -w0 / 2), (w0 / 2, w0 / 2), (-w0 / 2, w0 / 2)], [(-w1 / 2, -w1 / 2), (w1 / 2, -w1 / 2), (w1 / 2, w1 / 2), (-w1 / 2, w1 / 2)]
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)])
        return b
    with k.at(x, y, 0, yaw=yaw):
        with k.use("stone"):
            tier(2.95, 2.85, -3.5, 2.3); tier(2.85, 2.5, 2.3, 3.0); tier(2.5, 2.08, 3.0, 10.1)
        with k.use("trim"):
            sq = [(-1.04, -1.04), (1.04, -1.04), (1.04, 1.04), (-1.04, 1.04)]
            k.cornice(sq, 0.72, 1.2, z=10.1, closed=True)
            k.flat(shapely.box(-1.04, -1.04, 1.04, 1.04), 11.444)
            tier(1.75, 1.35, 11.44, 12.45); k.flat(shapely.box(-0.68, -0.68, 0.68, 0.68), 12.45)
            k.lathe([(0.5, 12.45), (0.36, 12.6)], (12, 8, 4)[k.lod])
            with k.nocollide():
                k.sphere(0.58, 0, 0, 13.02, (16, 10, 6)[k.lod])
        if k.lod < 2:
            with k.use("iron"):
                with k.at(0, -1.24, 0):
                    k.tube([(0, 0.02, 3.6), (0, -0.25, 3.35), (0, -0.55, 3.5), (0, -0.62, 3.95), (0, -0.55, 4.25)], 0.05, 5)
                    k.tube([(0, 0.05, 4.3), (0, -0.3, 4.05), (0, -0.55, 4.22)], 0.035, 5)
                    with k.use("lamp"):
                        k.lathe([(0.12, 4.3), (0.27, 4.95)], 6, 0, -0.55, crease=20)
                    k.lathe([(0.32, 4.95), (0.12, 5.2), (0.02, 5.36)], 6, 0, -0.55)
        k.lamp(0, -2.1, 4.7, 16)


def statue(k):
    """Bishop with the cross in his raised right hand (left for the viewer), 6.7 m, on a white rock with the kneeling pagan."""
    with k.at(0.7, -9.6, 0):
        with k.use("boulder"):                                        # broken white rock, wider to the right where the pagan kneels
            rows, cols = ((17, 30), (9, 15), (5, 8))[k.lod]
            t = np.linspace(0, 2 * math.pi, cols + 1) + math.pi / 2       # the seam lies at the back
            g = np.zeros((rows + 1, cols + 1, 3))
            for i, h in enumerate(np.linspace(0, 1, rows + 1)):
                rx, ry = np.interp(h, (0, 0.4, 0.62, 0.82, 0.93, 1), (2.75, 2.5, 2.0, 1.75, 1.45, 0.0)), np.interp(h, (0, 0.4, 0.75, 0.93, 1), (2.2, 1.95, 1.5, 1.15, 0.0))
                g[i] = np.column_stack([0.1 + (0.35 - 0.6 * h) + rx * np.cos(t), 0.15 + ry * np.sin(t), np.full(cols + 1, min(h / 0.93, 1) * 6.35 - 1.7)])
            hold = np.ones((rows + 1, cols + 1))
            hold[-2:] = 0.12
            hold[:, [0, -1]] = 0
            rock_sheet(k, g, 0.62, 1.5, 4, hold=hold)
            boulder(k, 2.05, -0.75, -1.7, 1.45, 1.3, 3.5, 21, 11, 0.3); boulder(k, -1.9, -0.9, -1.7, 1.2, 1.1, 3.1, 8, 11, 0.3); boulder(k, 0.4, -1.5, -1.7, 1.3, 0.95, 2.9, 15, 11, 0.3)
        with k.at(0.35, -0.75, 0.05), k.use("figure"), k.nocollide():                # half-naked pagan who kneels at the right and looks up
            k.blobs([(1.75, -0.7, 2.35, 0.5, 0.5, 0.42), ("cap", 1.75, -0.7, 2.6, 1.45, -0.6, 3.55, 0.4, 0.44), (1.3, -0.6, 4.05, 0.24, 0.27, 0.32), ("cap", 1.35, -0.6, 3.7, 1.3, -0.6, 3.95, 0.16, 0.15), ("cap", 1.6, -0.85, 2.3, 2.2, -1.2, 1.55, 0.36, 0.26),
                     ("cap", 2.2, -1.2, 1.55, 1.6, -1.1, 0.9, 0.24, 0.17), ("cap", 1.15, -0.7, 3.5, 0.6, -0.95, 3.1, 0.17, 0.13), ("cap", 0.6, -0.95, 3.1, 0.75, -1.0, 3.7, 0.12, 0.1), ("cap", 1.8, -0.5, 3.5, 2.15, -0.7, 2.8, 0.17, 0.14), (1.9, -0.4, 1.9, 0.7, 0.6, 0.5)], 0.07, tris=1200)
        with k.at(0, 0.3, 4.72), k.use("bronze"), k.nocollide():
            robe = [("cap", 0, 0.05, 3.9, 0.02, 0.12, 0.35, 0.62, 0.86), (0, 0, 4.7, 0.78, 0.5, 0.65), (0, -0.05, 5.55, 0.36, 0.33, 0.3),
                    ("cap", 0, -0.02, 5.2, 0, -0.08, 5.75, 0.24, 0.22), (0, -0.14, 6.15, 0.31, 0.36, 0.42), (0, -0.42, 5.72, 0.22, 0.2, 0.42), (0, 0.02, 6.35, 0.3, 0.33, 0.24),        # head, beard
                    ("cap", -0.55, 0, 5.05, -1.25, -0.12, 5.75, 0.3, 0.26), ("cap", -1.25, -0.12, 5.75, -1.62, -0.35, 6.95, 0.24, 0.13), (-1.66, -0.4, 7.12, 0.15, 0.15, 0.2),       # raised arm
                    ("cap", 0.6, 0, 5.0, 1.05, -0.25, 4.15, 0.32, 0.3), ("cap", 1.05, -0.25, 4.15, 0.3, -0.75, 4.35, 0.24, 0.16),                                                  # hand on the breast
                    ("cap", 0.85, 0.1, 4.6, 1.15, 0.25, 2.3, 0.5, 0.4), ("cap", -0.55, 0.1, 5.0, -1.05, 0.2, 2.6, 0.42, 0.34), ("cap", -1.2, 0.05, 5.5, -1.1, 0.25, 3.6, 0.28, 0.3),      # cope falling from both arms
                    ("cap", 0, 0.5, 5.0, 0.05, 0.85, 0.5, 0.5, 0.66), ("cap", -0.3, -0.55, 3.6, -0.36, -0.72, 0.4, 0.16, 0.2), ("cap", 0.3, -0.55, 3.8, 0.34, -0.74, 0.4, 0.16, 0.2), ("cap", 0.0, -0.6, 3.2, 0.0, -0.85, 0.35, 0.14, 0.2)]
            k.blobs(robe, 0.085, smooth=0.45, tris=3000)
        with k.at(-1.66, -0.12, 4.72 + 7.25), k.use("gold"):          # cross
            if k.lod < 2:
                k.box(0.13, 0.13, 1.35, 0, 0, -0.25); k.box(0.72, 0.13, 0.13, 0, 0, 0.62, bottom=True)
            else:
                k.box(0.2, 0.2, 1.2, 0, 0, 0)


def terrace(k):
    """Floor inside the half circle, its front wall and railing, path that comes in from both sides, floodlights."""
    disc = Polygon(ring(12.2, 0, 180, 24) + [(-11.7, EDGE), (12.7, EDGE)])
    with k.use("paving"):
        k.flat(disc, 0.0)
        for x0, x1 in ((-19.0, -11.7), (12.7, 19.5)):
            k.flat(shapely.box(x0, EDGE, x1, -8.4), 0.0)
    with k.use("rough"):
        with k.along((-19.0, EDGE), (19.5, EDGE)) as L:
            wall(k, L, 8.0, z=-8.0)
        with k.along((-19.0, -8.4), (-19.0, EDGE)) as L:
            wall(k, L, 8.0, z=-8.0)
        with k.along((19.5, EDGE), (19.5, -8.4)) as L:
            wall(k, L, 8.0, z=-8.0)
    with k.use("trim"):
        k.box(38.7, 0.45, 0.22, 0.25, EDGE + 0.1, 0.0)
    if k.lod < 2:
        for a, b in (((-19.0, EDGE + 0.1), (-2.6, EDGE + 0.1)), ((4.2, EDGE + 0.1), (19.5, EDGE + 0.1))):
            rail(k, [(*a, 0.2), (*b, 0.2)], 0.95, solid="iron", post=2.0)
        for x in (-5.6, 8.0):                                         # floodlights on posts
            with k.use("iron"):
                k.lathe([(0.06, 0), (0.05, 2.9)], 6, x, EDGE + 1.0)
                k.box(1.2, 0.08, 0.08, x, EDGE + 1.0, 2.9)
                for dx in (-0.42, 0.42):
                    k.box(0.5, 0.28, 0.42, x + dx, EDGE + 0.9, 3.0, bottom=True)


def voussoirs(k, x, z, w, h, t, y, n, mat="rough"):
    """Ring of rough wedge stones round an arch (ellipse of width w and height h above z)."""
    if k.lod == 2:
        return
    with k.use(mat):
        for i in range(n):
            a, b = math.pi * (i + 0.06) / n, math.pi * (i + 0.94) / n
            q = 0.12 if i % 2 else 0.0
            p = [(x + (w / 2 + r) * math.cos(u), z + (h + r) * math.sin(u)) for r, u in ((0, a), (t + q, a), (t + q, b), (0, b))]
            with k.at(0, y - 0.16 - q * 0.6, 0):
                k.plate(Polygon(p), 0.5)


def cave(k, x, z, w, h, y0, y1, mat):
    """Vault behind an arch, from its front y0 back to y1, closed by rough rock."""
    n, m = (16, 9, 5)[k.lod], (5, 3, 2)[k.lod]
    a = np.linspace(math.pi, 0, n)
    g = np.zeros((m, n, 3))
    for j, t in enumerate(np.linspace(0, 1, m)):
        s = 1 - 0.28 * t ** 1.5
        g[j] = np.column_stack([x + w / 2 * s * np.cos(a), np.full(n, y0 + (y1 - y0) * t), z + h * s * np.sin(a)])
    with k.use(mat):
        rock_sheet(k, g, 0.22, 1.3, 3, flip=True, hold=inner_only(m, n))
        b = np.zeros((m, n, 3))
        top = g[-1]
        for j, t in enumerate(np.linspace(0, 1, m)):
            b[j] = np.column_stack([top[:, 0], np.full(n, y1 + 0.4), z - 1.0 + (top[:, 2] - z + 1.0) * t])
        rock_sheet(k, b, 0.3, 1.1, 5, hold=inner_only(m, n))


def mound(k, top, y0=-21.6, y1=-14.8):
    """Overgrown earth over the upper grotto, from the top line of its wall back to the hillside.  The ground is cut open there for the vault: without it one looked from above through the hole."""
    n, m = (15, 9, 6)[k.lod], (6, 4, 3)[k.lod]
    x = np.linspace(top[0][0] - 2.0, top[-1][0] + 2.0, n)              # beyond the wall the edge lies on the ground
    edge = np.interp(x, *zip(*top), left=-99, right=-99)
    g = np.zeros((m, n, 3))
    for j, t in enumerate(np.linspace(0, 1, m)):
        y = y0 + (y1 - y0) * t
        g[j] = np.column_stack([x, np.full(n, y), G(x, np.full(n, y)) + np.maximum(edge - G(x, np.full(n, y0)), -0.1) * (1 - t) - 0.3 * (t == 1) + (0.08 if j else 0)])
    with k.use("ivy"):
        with k.nocollide():
            rock_sheet(k, g, 0.25, 1.5, 7, hold=inner_only(m, n))
        i = np.arange(n - 1) + n * np.arange(m - 1)[:, None]          # what one stands on is the same surface without the bumps, a little lower: before, one fell through the earth into the grotto
        i = i.reshape(-1)
        k.mesh(g.reshape(-1, 3) - [0, 0, 0.12], np.concatenate([np.column_stack([i, i + 1, i + n + 1]), np.column_stack([i, i + n + 1, i + n])]))


def bridge(k):
    """Grotto with rustic arch, balustrade bridge on a second arch, two lamps."""
    x0, x1 = BX - HALF, BX + HALF
    with k.use("paving"):
        k.flat(shapely.box(x0 - 0.6, BRIDGE - 0.1, x1 + 0.6, -21.4), DECK)
        k.flat(shapely.box(BX - 4.2, -21.4, BX + 4.2, -17.0), DECK)                        # in the upper grotto, where the ground of the city is cut open
        k.flat(shapely.box(x1 + 0.6, BRIDGE - 0.1, x1 + 6.4, BRIDGE + 2.2), DECK)          # way to the stairs on the north side
        k.flat(shapely.box(x0 - 9.6, BRIDGE - 0.1, x0 - 0.6, BRIDGE + 2.0), DECK)
    # upper grotto: rough wall with an arch, the vault goes back under the terrace
    arch = lambda x, z, w, h, n=18: Polygon([(x - w / 2, z - 0.01), (x + w / 2, z - 0.01)] + [(x + w / 2 * math.cos(t), z + h * math.sin(t)) for t in np.linspace(0, math.pi, n)]).buffer(0)
    with k.use("rough"):
        top = [(x1 + 2.2, -8.6), (x1 + 0.2, -6.4), (BX + 2, -4.9), (BX - 2, -4.8), (x0 - 0.4, -6.2), (x0 - 2.3, -8.7)]
        outline = Polygon([(x0 - 2.4, DECK - 0.4), (x1 + 2.4, DECK - 0.4), *top])
        with k.at(0, -21.6, 0):
            wall(k, 1, 1, [(arch(BX, DECK, 7.2, 4.6), "open")], outline=outline, depth=0.9, glass="wet")
    voussoirs(k, BX, DECK, 7.2, 4.6, 0.85, -21.6, 19, "stone")
    cave(k, BX, DECK, 7.2, 4.6, -20.8, -17.6, "rock")
    mound(k, top[::-1])
    # lower arch under the bridge
    spring = -14.9
    with k.use("rough"):
        outline = Polygon([(x0 - 1.2, -19.0), (x1 + 1.2, -19.0), (x1 + 1.2, DECK - 0.45), (x0 - 1.2, DECK - 0.45)])
        with k.at(0, BRIDGE, 0):
            wall(k, 1, 1, [(arch(BX, spring, 8.0, 2.75).union(shapely.box(BX - 4.0, -18.95, BX + 4.0, spring + 0.01)), "open")], outline=outline, depth=0.9, glass="wet")
    voussoirs(k, BX, spring, 8.0, 2.75, 0.75, BRIDGE, 17, "stone")
    cave(k, BX, spring, 8.0, 2.75, BRIDGE + 0.9, -21.6, "wet")
    with k.use("wet"):
        k.flat(shapely.box(BX - 4.2, -22.6, BX + 4.2, -20.9), -14.75)                       # between the top of the fall and the back of the vault
    with k.use("trim"):
        k.box(x1 - x0 + 2.6, 0.6, 0.45, BX, BRIDGE + 0.1, DECK - 0.45, bottom=True)
        balustrade(k, [(x0 + 0.4, BRIDGE + 0.05), (x1 - 0.4, BRIDGE + 0.05)], 1.05, DECK, step=0.34, post=20)
        for x in (x0, x1):
            k.box(0.85, 0.85, 1.4, x, BRIDGE + 0.05, DECK); k.box(1.0, 1.0, 0.16, x, BRIDGE + 0.05, DECK + 1.4, bottom=True)
        balustrade(k, [(x1 + 0.45, BRIDGE + 0.05), (x1 + 6.3, BRIDGE + 0.05)], 1.0, DECK, step=0.42, post=3.0)
        balustrade(k, [(x0 - 9.5, BRIDGE + 0.05), (x0 - 0.45, BRIDGE + 0.05)], 1.0, DECK, step=0.42, post=3.0)
    for x in (x0, x1):
        lamp_post(k, x, BRIDGE + 0.05, DECK + 1.5, 3.1)
        k.lamp(x, BRIDGE - 0.1, DECK + 4.6, 22)
    with k.use("rough"):                                              # walls under the ways left and right of the bridge
        for a, b in ((x0 - 9.6, x0 - 1.2), (x1 + 1.2, x1 + 6.4)):
            with k.along((a, BRIDGE), (b, BRIDGE)) as L:
                wall(k, L, 6.5, z=DECK - 6.5)


def slope(x, y):
    """Height of the hillside beside the fall (z = 0 at the terrace), a little outside of the walls that hold it."""
    return G(x + math.copysign(1.5, x - BX), y)


def waterfall(k):
    """Rock face with the fall, two stone lips, side rocks and the basin at the road."""
    rows, cols = ((22, 26), (13, 15), (6, 7))[k.lod]
    x0, x1 = -7.4, 10.0
    x = np.linspace(x0 - 0.1, x1 + 0.1, cols)                         # its edges lie in the walls beside it
    g = np.zeros((rows, cols, 3))
    line = [(-22.2, -14.6), (-25.4, -16.2), (-29.0, -19.6), (-31.2, -22.2), (-33.4, -22.7), (-34.6, -23.9), (-36.6, -24.3), (-37.6, -27.4), (-40.0, -28.2)]       # (y, z) down the middle
    s = np.linspace(0, len(line) - 1, rows)
    py, pz = np.interp(s, range(len(line)), [p[0] for p in line]), np.interp(s, range(len(line)), [p[1] for p in line])
    for i in range(rows):
        side = np.clip((np.abs(x - 1.3) - 3.6) / 4.2, 0, 1) ** 1.3    # the sides come forward and rise
        g[i] = np.column_stack([x, py[i] - 2.4 * side * (i > 1), pz[i] + side * 3.4 * min(1, i / 4) * (i < rows - 1)])            # the foot goes into the ground: at the sides it hung 2.6 m above it
    cut = [0, *np.searchsorted(x, FACE), cols - 1]
    for i, j, mat in zip(cut[:-1], cut[1:], ("ivy", "rock", "wet", "rock", "ivy")):
        if j > i:                                                      # the coarse level has fewer columns than changes
            with k.use(mat):
                rock_sheet(k, g[::-1, i:j + 1], 0.55, 1.7, 11, hold=inner_only(rows, j + 1 - i))
    with k.use("rough"):                                              # rough stone walls that hold the hillside left and right of the fall
        for s, xa in ((-1, x0), (1, x1)):
            m = (9, 5, 3)[k.lod]
            ys = np.linspace(BRIDGE, -42.6, m)
            for a, b in zip(ys[:-1], ys[1:]):
                za, zb = slope(xa, a) + 2.0, slope(xa, b) + 2.0
                q = [(xa, a, za - 7.5), (xa, b, zb - 7.5), (xa, b, zb), (xa, a, za)]
                k.face(q if s > 0 else q[::-1]); k.face([(p[0] + s * 0.7, *p[1:]) for p in (q[::-1] if s > 0 else q)])
                t = [(xa, a, za), (xa, b, zb), (xa + s * 0.7, b, zb), (xa + s * 0.7, a, za)]
                k.face(t if s > 0 else t[::-1])
    with k.use("rock"):
        for y, z, w, x in ((-31.2, -21.95, 6.0, 1.0), (-34.6, -23.5, 7.4, 1.4)):
            k.box(w, 0.7, 0.32, x, y, z, bottom=True)
    with k.use("trim"):
        edge = [(-3.6, -41.4), (7.0, -41.4)]
        block(k, LineString(edge).buffer(0.32, cap_style="flat"), ROAD - 0.6, ROAD + 1.0)
    with k.use("paving"):
        k.flat(shapely.box(x0, -43.1, x1, -36.4).difference(shapely.box(-3.6, -41.4, 7.0, -36.4)), ROAD + 0.02)                  # round the basin, where the ground of the city is cut open
    with k.use("water"):
        k.flat(shapely.box(-3.6, -41.4, 7.0, -36.4), ROAD + 0.62)
        k.flat(shapely.box(-2.0, -34.4, 4.6, -31.4), -23.35)
    with k.use("fall"), k.nocollide():                                # the water only trickles over the two lips: narrow threads of different width
        for xa, w, y, z0, z1 in ((0.3, 0.14, -31.65, -23.4, -21.75), (0.9, 0.07, -31.65, -23.4, -21.75), (1.7, 0.18, -31.65, -23.4, -21.75), (2.9, 0.09, -31.65, -23.4, -21.75),
                                    (-1.0, 0.08, -35.05, -26.8, -23.3), (0.5, 0.16, -35.05, -26.8, -23.3), (1.3, 0.07, -35.05, -26.8, -23.3), (2.2, 0.2, -35.05, -26.8, -23.3), (3.6, 0.1, -35.05, -26.8, -23.3)):
            n = (5, 3, 2)[k.lod]
            for i in range(n):
                a, b = i / n, (i + 1) / n
                lean = lambda t: y - 0.9 * t ** 0.5
                za, zb = z1 + (z0 - z1) * a, z1 + (z0 - z1) * b
                k.face([(xa, lean(b), zb), (xa + w, lean(b), zb), (xa + w * 0.96, lean(a), za), (xa + w * 0.04, lean(a), za)])


def eagle_pillar(k, x):
    """Pillar at the road with fluted shaft, lamps on arms and an eagle with raised wings."""
    y = FRONTWALL + 0.6
    with k.at(x, y, ROAD):
        with k.use("trim"):
            k.box(1.5, 1.5, 0.5, 0, 0, -0.6); k.box(1.32, 1.32, 1.35, 0, 0, -0.1); k.box(1.5, 1.5, 0.18, 0, 0, 1.25, bottom=True)
            k.lathe([(0.52, 1.43), (0.55, 1.6), (0.42, 1.75), (0.42, 2.0), (0.46, 2.05), (0.4, 2.15), (0.36, 4.0)], (14, 8, 5)[k.lod], crease=40)
            k.lathe([(0.36, 4.0), (0.42, 4.08), (0.4, 4.16), (0.62, 4.42)], (14, 8, 5)[k.lod], crease=30)
            k.box(1.2, 1.2, 0.2, 0, 0, 4.42, bottom=True); k.box(0.8, 0.8, 0.2, 0, 0, 4.62)
        with k.use("darkbronze"), k.nocollide():
            k.eagle(2.1, 0, 0, 4.8, tris=750)
        if k.lod < 2:
            for s in (-1, 1):
                with k.use("iron"):
                    k.tube([(s * 0.36, 0, 2.5), (s * 0.7, 0, 2.35), (s * 0.98, 0, 2.5), (s * 1.0, 0, 2.72)], 0.04, 5)
                    k.lathe([(0.24, 3.2), (0.08, 3.42), (0.02, 3.5)], 6, s * 1.0, 0)
                with k.use("lamp"):
                    k.lathe([(0.11, 2.72), (0.22, 3.2)], 6, s * 1.0, 0, crease=20)
        k.lamp(0, -1.2, 3.1, 18)


def stairs(k):
    """Ten steps between the pillars; long flights along the walls at the road, left (34 + 46 steps) and right (42 steps), with stone balustrades."""
    with k.use("step"):
        with k.at((PILLARS[0] + PILLARS[1]) / 2, FRONTWALL + 0.2, 0):
            k.stairs(PILLARS[1] - PILLARS[0] - 1.4, 5, 0.15, 0.36, z=ROAD)
        k.flat(shapely.box(PILLARS[0] - 0.7, FRONTWALL + 2.0, PILLARS[1] + 0.7, -41.1), ROAD + 0.75)
    rise, run = 0.158, 0.36
    for s, x, n in ((-1, PILLARS[0] - 0.8, 34), (1, PILLARS[1] + 0.8, 42)):
        w, y = 2.6, FRONTWALL + 0.35
        rest = 1.6                                                    # landing in the middle of each flight
        z = ROAD
        with k.at(x, y, 0, yaw=-90 * s):                              # local +y runs along the wall away from the pillar, local x across the flight
            across = s * w / 2
            m = n // 2
            with k.use("step"):
                with k.at(-across, 0, 0):
                    k.stairs(w, m, rise, run, z=z)
                    k.flat(shapely.box(-w / 2, m * run, w / 2, m * run + rest), z + m * rise)
                    with k.at(0, m * run + rest, 0):
                        k.stairs(w, n - m, rise, run, z=z + m * rise)
                        k.flat(shapely.box(-w / 2, (n - m) * run, w / 2, (n - m) * run + 5.0), z + n * rise)
        # front wall under the flight, and the balustrade that climbs with it
        pts = [(0, z), (m * run, z + m * rise), (m * run + rest, z + m * rise), (n * run + rest, z + n * rise), (n * run + rest + 5.0, z + n * rise)]
        poly = Polygon([(p[0], p[1] + 0.25) for p in pts] + [(pts[-1][0], ROAD - 1.5), (0, ROAD - 1.5)])
        with k.use("stone"):
            if s > 0:
                with k.at(x, FRONTWALL, 0):
                    k.plate(poly, 0.45)
            else:
                with k.at(x, FRONTWALL, 0):
                    k.plate(Polygon([(-a, b) for a, b in poly.exterior.coords[:-1]]), 0.45)
        with k.use("trim"):
            for (a, za), (b, zb) in zip(pts[:-1], pts[1:]):
                pa, pb = (x + s * a, FRONTWALL + 0.22, za + 0.25), (x + s * b, FRONTWALL + 0.22, zb + 0.25)
                k.beam((*pa[:2], pa[2] + 0.92), (*pb[:2], pb[2] + 0.92), 0.36, 0.18); k.beam((*pa[:2], pa[2] + 0.06), (*pb[:2], pb[2] + 0.06), 0.36, 0.14)
                k.box(0.5, 0.5, 1.2, pb[0], pb[1], pb[2]) if k.lod < 2 else None
                if k.lod == 2:
                    k.beam((*pa[:2], pa[2] + 0.5), (*pb[:2], pb[2] + 0.5), 0.12, 0.8)
                    continue
                count = max(1, int((b - a) / (0.5 if k.lod == 0 else 1.2)))
                with k.nocollide():                                   # foot and handrail stop the skater
                    for i in range(count):
                        t = (i + 0.5) / count
                        u, v = pa[0] + (pb[0] - pa[0]) * t, pa[2] + (pb[2] - pa[2]) * t
                        if k.lod:
                            k.box(0.2, 0.16, 0.76, u, pa[1], v + 0.1, top=False)
                        else:
                            k.lathe([(0.075, v + 0.08), (0.12, v + 0.35), (0.075, v + 0.86)], 5, u, pa[1], crease=80)
        with k.use("rough"):                                          # wall that holds the hill behind the flight
            back = Polygon([(p[0], p[1] + 2.6 + 0.05 * p[0]) for p in pts] + [(pts[-1][0], ROAD - 1.5), (0, ROAD - 1.5)])
            q = back if s > 0 else Polygon([(-a, b) for a, b in back.exterior.coords[:-1]])
            with k.at(x, FRONTWALL + 0.35 + w, 0):
                k.plate(q, 0.6)


def belvedere(k):
    """Small terrace with an arch below at the end of the left flight (photograph 04)."""
    x1 = PILLARS[0] - 0.8 - 34 * 0.36 - 1.6 - 5.0
    top = ROAD + 34 * 0.158
    with k.use("rough"):
        for a, b in (((x1 - 6.5, FRONTWALL - 0.3), (x1, FRONTWALL - 0.3)), ((x1, FRONTWALL - 0.3), (x1, FRONTWALL + 6)), ((x1 - 6.5, FRONTWALL + 6), (x1 - 6.5, FRONTWALL - 0.3))):
            with k.along(a, b) as L:
                op = [(Polygon([(L / 2 - 1.5, top + 0.02), (L / 2 + 1.5, top + 0.02)] + [(L / 2 + 1.5 * math.cos(t), top + 1.2 + 1.5 * math.sin(t)) for t in np.linspace(0, math.pi, 11)]), "open")]
                wall(k, L, 1, op, 0.6, outline=shapely.box(0, ROAD - 1.5, L, top + 3.6), glass="wet", reveal="stone")
    with k.use("paving"):
        k.flat(shapely.box(x1 - 6.5, FRONTWALL - 0.3, x1, FRONTWALL + 6), top)
        k.flat(shapely.box(x1 - 6.5, FRONTWALL - 0.3, x1, FRONTWALL + 6), top + 3.6)
        k.flat(shapely.box(x1 - 6.4, FRONTWALL - 0.2, x1 - 0.1, FRONTWALL + 6), top + 3.2, up=False)
    with k.use("trim"):
        balustrade(k, [(x1 - 6.4, FRONTWALL + 6), (x1 - 6.4, FRONTWALL - 0.15), (x1 - 0.1, FRONTWALL - 0.15), (x1 - 0.1, FRONTWALL + 6)], 1.0, top + 3.6, step=0.42, post=3.2)


def build(k):
    materials(k)
    belvedere(k)
    colonnade(k)
    pylon(k, CX - 13.0, CY - 0.1, 0, -1)
    pylon(k, CX + 13.0, CY + 0.2, 0, 1)
    statue(k)
    terrace(k)
    bridge(k)
    waterfall(k)
    for x in PILLARS:
        eagle_pillar(k, x)
    stairs(k)
    for x in (-5.6, 8.0):
        k.flood(x, EDGE + 1.6, 3.2, 95, aim=(0.15 if x < 0 else -0.15, 1))
    k.flood(0.7, -16.5, 6.0, 75, aim=(0, 1))
    k.flood(1.3, -38.5, -24.5, 60, aim=(0, 1))


if __name__ == "__main__":
    fall = [(-7.4, BRIDGE), (10.0, BRIDGE), (10.0, -43.0), (-7.4, -43.0)]
    save_weight()
    export("gellert_monument", build, E, N, FRONT, GROUND, replaces=["w722158598"],
           cut=[fall, [(BX - 4.2, BRIDGE), (BX + 4.2, BRIDGE), (BX + 4.2, -17.0), (BX - 4.2, -17.0)]],
           pads=[(ring(14.6, 0, 180, 16) + [(-19.4, -7.0), (-19.4, EDGE + 0.2), (19.8, EDGE + 0.2), (19.8, -7.0)], -0.25), ([(-13.6, BRIDGE), (13.2, BRIDGE), (13.2, -22.2), (-13.6, -22.2)], DECK - 0.25),
                 ([(-30, -48.5), (32, -48.5), (32, FRONTWALL + 0.1), (-30, FRONTWALL + 0.1)], ROAD)]
           + G.apron([(19.8, EDGE + 0.2), (19.8, -6.0)], -0.25, 12) + G.apron([(21.6, -7.0), (17.4, -7.0)], -0.25, 15) + G.apron([(-19.4, -8.0), (-19.4, -13.0)], -0.25, 9)        # the paths that leave the terrace: in the terrain it lies 2 m lower
           + G.apron([(13.2, BRIDGE), (13.2, -22.2)], DECK - 0.25, 9) + G.apron([(-13.6, -22.2), (-13.6, BRIDGE)], DECK - 0.25, 9),          # and the bridge
           info={"name": "Szent Gellért-szobor", "name_en": "Monument of Saint Gerard", "year": "1904", "architect": "Gyula Jankovits, Imre Francsek"}, solid_level=0)
