"""Cave church in Gellert Hill (1926-31): the rock with the cross above the cave mouth, forecourt with parapet and lamps, round terrace with St Stephen and his horse,
and by the river road the castle-like convent of the Paulines (1934) with its round tower and the small gate house.

From the map: door, line of the cliffs, viewpoint terrace with the cross, retaining wall, round terrace, statue, outlines of the convent and the gate house.
From photographs 01, 02, 06 and 07: the mouth looks to the south-east (30 degrees to the right of the frame), is about 11 m wide and 5.8 m high; top of the rock 19 m
above the door; cross 7 m; convent 16.5 m, tower with cone 24.5 m above the road (compared with a bus of 12 m in photograph 07).
The 14 m of the map fit neither photograph 02 nor 07. Guessed: the form of the rock behind and above, the sides of the convent that nobody sees.

z = 0 is the floor in front of the door, 118.2 m above the sea. The height model is too smooth here: it lies 4 m lower at the terrace and up to 10 m lower on the
rock, so the model brings its own rock and levels the ground with pads. The river road lies at 104.4 m (terrain of 26 December, before 106 to 110 m): the foot of the
rock, the retaining walls, the convent and the gate house take their height from the terrain (G).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import _earcut, export, rect  # noqa: E402
from shared_5 import arched, bent, floor, lamp_post, pieces, rock_sheet, save_weight, sign, wall  # noqa: E402
from shared_ground import Ground  # noqa: E402
import packlib  # noqa: E402

E, N, FRONT, GROUND = 901.95, -1442.51, 170.0, 118.2
G = Ground(E, N, FRONT, GROUND)                         # height of the bare ground of the city in this frame
MOUTH, TURN = (-0.4, -0.4), 30.0                        # middle of the cave mouth and its direction
MW, MH = 11.0, 5.8                                      # width and height of the grille
TOP = 19.0                                              # rock at the cross
CROSS = (2.8, 12.0)
STATUE, TERRACE, R = (4.5, -20.4), -0.95, 4.15          # round terrace, 6 steps below the forecourt
COURT = [(6.0, 2.6), (3.7, -4.0), (3.3, -11.9), (4.3, -14.7), (3.2, -16.4), (-2.6, -23.6), (-7.8, -27.1), (-18.8, -33.5), (-36.0, -42.0), (-38.5, -36.5), (-19.7, -25.5), (-13.4, -18.6), (-10.6, -12.2), (-9.6, -6.0), (-5.0, -3.0)]
# foot of the rock (x, y, z) counter-clockwise, and the edge of its top
FOOT = [(-23.0, -9.0, 0.4), (-15.0, -9.5, -1.4), (-9.6, -6.4, -1.0), (-5.6, -3.6, -0.6), (-0.6, -0.7, -0.6), (4.6, 2.3, -0.6), (6.6, 3.0, -7.6), (9.0, 5.2, -9.6), (11.4, 8.6, -11.4), (13.6, 12.2, -12.6), (14.6, 17.0, -13.0), (13.8, 21.4, -12.8),
        (11.0, 25.5, -11.6), (6.0, 30.0, -8.6), (-2.0, 35.0, -2.4), (-12.0, 39.0, 3.8), (-24.0, 38.0, 9.4), (-33.0, 30.0, 12.0), (-37.0, 16.0, 11.0), (-32.0, 2.0, 7.0)]
FOOT = FOOT[:6] + [(x, y, min(z, round(G(x, y) - 0.6, 2))) for x, y, z in FOOT[6:]]                 # the pavement below the rock lies up to 1.5 m lower than when the rock was measured
EDGE = [(-19.0, -2.5, 8.6), (-13.5, -3.6, 11.2), (-9.2, -1.6, 13.2), (-5.6, 1.4, 14.6), (-1.6, 4.4, 16.4), (2.2, 6.8, 18.0), (4.8, 8.4, 18.6), (6.9, 10.0, 18.8), (8.4, 12.0, 18.8), (9.4, 14.6, 18.3), (9.6, 17.6, 17.6), (8.6, 20.8, 16.8),
        (5.6, 24.0, 16.2), (1.0, 27.2, 15.8), (-6.0, 30.6, 15.0), (-14.0, 33.0, 14.4), (-23.0, 32.0, 13.6), (-29.0, 26.0, 13.4), (-31.0, 15.0, 12.6), (-26.5, 4.0, 10.6)]
ARM, ARM_AT, ARM_LONG, ARM_UP = (-0.832, -0.555), 10.7, 18.5, 1.55      # the way that leads from the court up to Kelenhegyi ut: direction, where it begins to climb (metres from ARM_FROM), length, rise
ARM_FROM = (-13.0, -23.0)
BANK, BANK_FALL = 1.4, 0.9                              # strip beside the court: width, fall
RIDGE, RIDGE_UP = 0.2, 0.22                             # on the hill side it is a kerb that first rises: distance of its top from the paving, height
ROAD = G.level([(3.0, 54.0), (1.0, 60.0), (-3.0, 66.0)])  # Szent Gellert rakpart before the convent
SINK = round(ROAD + 8.3, 2)                             # the convent was drawn for a road at -8.3 (its battlements 16.5 m above it, photograph 07)
CONVENT = [(-5.6, 51.2), (-9.1, 57.3), (-10.2, 56.7), (-17.0, 69.1), (-24.8, 72.1), (-31.6, 68.5), (-18.8, 45.6), (-12.9, 44.8), (-8.8, 47.2)]


def materials(k):
    k.material("rock", "#8f7d62", vary=0.42)
    k.material("cement", "#a2957f", vary=0.24)                                                         # smooth ring round the mouth
    k.material("rubble", "#a59577", pattern="ashlar", size=(0.55, 0.32), line=0.045, color2="#6b5d47", vary=0.34, strength=1.4)
    k.material("asphalt", "#77756f", vary=0.12)
    k.material("grass", "#6f7a48", vary=0.3)
    k.material("trim", "#cbbfa8", vary=0.14)
    k.material("travertine", "#d9ccb4", vary=0.2)
    k.material("statue", "#d8cbb2", vary=0.14)
    k.material("paving", "#d3c8b3", pattern="paving", size=(0.5, 0.5), line=0.01, color2="#aa9d86", vary=0.12)
    k.material("inlay", "#8c5648", vary=0.14)
    k.material("step", "#cfc4b0", pattern="ashlar", size=(1.4, 9.0), line=0.012, color2="#978b76", vary=0.12)
    k.material("glass", "#2a3336", rough=0.12, kind="window", pattern="panes", size=(1.1, 2.4), line=0.05, color2="#1b1e1f", lit=0.9)
    k.material("wall", "#b3a78e", pattern="ashlar", size=(0.6, 0.3), line=0.02, color2="#857a63", vary=0.2)
    k.material("cone", "#a89c86", pattern="scales", size=(0.4, 0.34), line=0.03, color2="#766b57", vary=0.18)
    k.material("window", "#3e3a34", rough=0.2, kind="window", pattern="panes", size=(0.45, 0.6), line=0.05, color2="#c9c2b2")
    k.material("dark", "#201d1a", rough=0.9)
    k.material("concrete", "#a9a69f", vary=0.12)
    k.material("iron", "#1f2122", rough=0.5, metal=0.4)
    k.material("gold", "#cda449", rough=0.3, metal=0.8)
    k.material("glow", "#ffe3b0", kind="light")


def rock(k):
    """The bluff: a skin from the foot line to the edge of the top, rough stone above, and a flat top with grass."""
    n, m = ((112, 11), (48, 6), (24, 4))[k.lod]
    def ring(p):
        p = np.array(p + p[:1], float)
        s = np.linspace(0, len(p) - 1, n + 1)
        return np.column_stack([np.interp(s, range(len(p)), p[:, i]) for i in range(3)])
    lo, hi = ring(FOOT), ring(EDGE)
    g = np.zeros((m + 1, n + 1, 3))
    for i, t in enumerate(np.linspace(0, 1, m + 1)):
        bulge = 1 - (1 - t) ** 2.3                                    # steep below, rounded towards the top
        g[i, :, :2] = lo[:, :2] + (hi[:, :2] - lo[:, :2]) * t ** 1.7
        g[i, :, 2] = lo[:, 2] + (hi[:, 2] - lo[:, 2]) * (0.35 * bulge + 0.65 * t)
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    d = g[..., :2] - np.array(MOUTH)
    along, out, up = d[..., 0] * c + d[..., 1] * s, d[..., 0] * s - d[..., 1] * c, g[..., 2]
    near = np.clip(np.hypot(along / (MW * 0.62), np.maximum(up, 0) / (MH * 1.25)), 0, 2)
    hold = np.clip((near - 0.9) / 0.5, 0, 1)
    g[..., 0] -= s * 1.6 * (1 - hold) * (out > -4)                    # hollow behind the grille
    g[..., 1] += c * 1.6 * (1 - hold) * (out > -4)
    hold = np.minimum(hold, 1.0)
    hold[-1] = 0.15
    hold[:, [0, -1]] = 0
    with k.use("rock"):
        rock_sheet(k, g, 2.3, 4.2, 9, hold=hold)
    v = [tuple(p) for p in hi[:-1]]
    mid = np.mean(hi[:-1], axis=0)
    with k.use("grass"):
        q = [(x, y, z - 0.35) for x, y, z in v]
        inner = [(mid[0] + (x - mid[0]) * 0.55, mid[1] + (y - mid[1]) * 0.55, z * 0.5 + 0.5 * mid[2] + 0.5) for x, y, z in v]
        for i in range(n):
            j = (i + 1) % n
            k.face([q[i], q[j], inner[j], inner[i]])
            k.face([inner[i], inner[j], (mid[0], mid[1], mid[2] + 1.0)])
    if k.lod < 2:                                                     # retaining wall of rough stone along the front edge, with an iron railing
        e = [np.array(p) for p in EDGE[1:8]]
        with k.use("rubble"):
            for a, b in zip(e[:-1], e[1:]):
                k.beam((*a[:2], a[2] - 0.6), (*b[:2], b[2] - 0.6), 0.5, 1.9)
        with k.use("iron"):
            for a, b in zip(e[:-1], e[1:]):
                for h in (0.8, 1.2):
                    k.beam((*a[:2], a[2] + h), (*b[:2], b[2] + h), 0.04, 0.04)
                L = float(np.hypot(*(b - a)[:2]))
                for i in range(int(L / 1.6) + 1):
                    p = a + (b - a) * (i * 1.6 / L)
                    k.beam((*p[:2], p[2] + 0.3), (*p[:2], p[2] + 1.2), 0.05, 0.05)


def cross(k):
    x, y = CROSS
    with k.use("concrete"):
        k.lathe([(2.6, TOP - 2.6), (2.6, TOP + 0.25), (0, TOP + 0.25)], (24, 12, 7)[k.lod], x, y, crease=30)
        with k.at(x, y, TOP, yaw=TURN):
            k.box(1.5, 1.2, 0.9); k.box(0.72, 0.6, 6.2, 0, 0, 0.9); k.box(3.0, 0.6, 0.72, 0, 0, 4.9, bottom=True)
    if k.lod < 2:
        with k.use("iron"):
            n = (40, 14)[k.lod]
            for i in range(n):
                t = 2 * math.pi * i / n
                k.box(0.04, 0.04, 1.15, x + 2.45 * math.cos(t), y + 2.45 * math.sin(t), TOP + 0.25)
            m = (24, 12)[k.lod]
            for z in (0.5, 1.35):
                p = [(x + 2.45 * math.cos(t), y + 2.45 * math.sin(t), TOP + z) for t in np.linspace(0, 2 * math.pi, m + 1)]
                for a, b in zip(p[:-1], p[1:]):
                    k.beam(a, b, 0.05, 0.05)


def mouth(k):
    """Grille with the name below a rough arch of cement, lamps inside."""
    with k.at(*MOUTH, 0, yaw=TURN):
        n = (22, 12, 7)[k.lod]
        t = np.linspace(0, math.pi, n)
        rx = lambda q: MW / 2 + q
        inner = np.column_stack([-rx(0.0) * np.cos(t), np.full(n, 0.2), (MH + 0.1) * np.sin(t) ** 0.8])
        wide = 1.0 + 0.5 * np.sin(t * 3.1 + 1) ** 2
        outer = np.column_stack([-(rx(1.2) + wide * 0.5) * np.cos(t), np.full(n, -1.5) + 0.35 * np.sin(t * 5), (MH + 1.3 + 0.4 * wide) * np.sin(t) ** 0.8])
        back = np.column_stack([-(rx(2.3) + wide) * np.cos(t), np.full(n, 1.6), (MH + 2.9 + wide) * np.sin(t) ** 0.8])
        for p in (inner, outer, back):
            p[[0, -1], 2] = -0.6
        with k.use("cement"):
            g = np.stack([back, outer, (outer * 0.45 + inner * 0.55), inner])
            hold = np.ones(g.shape[:2]); hold[[0, -1]] = 0
            rock_sheet(k, g, 0.3, 1.2, 5, flip=True, hold=hold, facet=False)
        a = Polygon([(p[0], p[2]) for p in inner]).buffer(0)
        with k.use("glass"):
            with k.at(0, 0.55, 0):
                wall(k, 1, 1, outline=a)
        with k.use("iron"):
            step = (0.26, 0.6, 3.0)[k.lod]
            for x in np.arange(-MW / 2 + step, MW / 2, step):
                x = float(x)
                h = (MH + 0.1) * (1 - (x / (MW / 2)) ** 2) ** 0.4
                if abs(x) < 1.1 and k.lod < 2:
                    k.box(0.05, 0.05, max(0.1, h - 3.5), x, 0.3, 3.5)
                else:
                    k.box(0.05, 0.05, h, x, 0.3, 0)
            k.box(MW * 0.88, 0.7, 0.22, 0, 0.1, 3.45, bottom=True)
            for x in (-3.6, -1.25, 1.25, 3.6):
                k.box(0.32, 0.32, 3.5, x, 0.2, 0)
        with k.use("gold"):
            sign(k, "SZIKLATEMPLOM", 0.62, 0.06, 0, 3.95, 0.16)
            if k.lod == 0:
                k.lathe([(0.0, 4.75), (0.26, 4.95), (0.22, 5.15), (0.1, 5.2), (0.12, 5.4), (0, 5.5)], 8, 0, 0.14)
        with k.use("step"):
            k.box(MW + 1.6, 2.6, 0.14, 0, -0.6, 0.0)
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    k.lamp(MOUTH[0] + s * 1.0, MOUTH[1] - c * 1.0, 3.0, 40)


def arm(p0, p1):
    """Part of the court between two places along the way to Kelenhegyi ut (metres from the beginning of the climb)."""
    u, o = np.array(ARM), np.array(ARM_FROM)
    across = np.array([-u[1], u[0]])
    a, b = o + u * (ARM_AT + p0), o + u * (ARM_AT + p1)
    return Polygon(COURT).buffer(0).intersection(Polygon([a - across * 60, b - across * 60, b + across * 60, a + across * 60]))


def climb(x, y):
    """Height of the court: level, then climbing to the street."""
    t = (np.asarray(x) - ARM_FROM[0]) * ARM[0] + (np.asarray(y) - ARM_FROM[1]) * ARM[1] - ARM_AT
    return np.maximum(t, 0) / ARM_LONG * ARM_UP


def bank(k):
    """Strip between the land side of the court and the ground of the city, whose edge ends up to 0.4 m below or 0.2 m above the paving: without it one sees the sky through the gap.
    On the hill side a low kerb closes the gap also below the edge of the ground; it begins under the paving, so that no crack is left where the paving starts to climb.
    At the street the strip only falls, so that one can skate through."""
    side = [np.array(p) for p in COURT[8:]]                           # the street, then along the hill to the rock
    out = []
    for i, p in enumerate(side):
        d = [q / np.hypot(*q) for q in ([p - side[i - 1]] if i else []) + ([side[i + 1] - p] if i + 1 < len(side) else [])]
        m = sum(np.array([-q[1], q[0]]) for q in d)
        m /= np.hypot(*m)
        out.append(p + m * BANK / max(0.5, m @ [-d[0][1], d[0][0]]))
    for i in range(len(side) - 1):
        n = max(1, round(np.hypot(*(side[i + 1] - side[i])) / 3)) if k.lod < 2 else 1
        with k.use("asphalt" if i == 0 else "cement"):
            for j in range(n):
                def place(t, w):                                     # t along the edge, w across the strip (0 at the paving, 1 at the outer edge)
                    q, o = side[i] + (side[i + 1] - side[i]) * t, out[i] + (out[i + 1] - out[i]) * t
                    return q + (o - q) * w, float(climb(*q))
                rows = [(0, 0), (1, -BANK_FALL)] if i == 0 else [(-RIDGE / BANK, -RIDGE_UP), (RIDGE / BANK, RIDGE_UP), (1, -BANK_FALL)]
                for (w0, z0), (w1, z1) in zip(rows, rows[1:]):
                    (a, h0), (b, h1), (c, _), (d, _) = place(j / n, w0), place((j + 1) / n, w0), place((j + 1) / n, w1), place(j / n, w1)
                    k.face([(*a, h0 + z0), (*b, h1 + z0), (*c, h1 + z1)]); k.face([(*a, h0 + z0), (*c, h1 + z1), (*d, h0 + z1)])


def court(k):
    """Forecourt, its rubble parapet with lamps, steps to the round terrace, terrace with inlaid circles and stone slabs as a parapet."""
    x, y = STATUE
    disc = shapely.Point(x, y).buffer(R, quad_segs=(8, 5, 3)[k.lod])
    with k.use("asphalt"):
        floor(k, arm(-99, 0).difference(disc.buffer(0.3)), 0.0)
        for p in pieces(arm(0, 99)):
            v, f = _earcut(p)
            k.mesh(np.column_stack([v, climb(v[:, 0], v[:, 1])]), f, uv=v)
    wall = COURT[1:8]
    with k.use("rubble"):
        gap = shapely.box(-1.2, -21.5, 3.6, -16.8)
        for a, b in zip([(6.6, 3.4)] + wall[:-1], wall):
            seg = LineString([a, b]).difference(gap)
            for p in getattr(seg, "geoms", [seg]):
                if p.is_empty or p.length < 0.3:
                    continue
                q0, q1 = p.coords[0], p.coords[-1]
                low = min(-7.0, *(G(*p.interpolate(t, normalized=True).coords[0]) - 2.0 for t in (0, 0.25, 0.5, 0.75, 1)))
                with k.along(q1, q0) as L:                            # the outside looks to the river
                    k.box(L + 0.2, 0.55, 0.8 - low, L / 2, 0.0, low)
    with k.use("trim"):
        for a, b in zip([(6.6, 3.4)] + wall[:-1], wall):
            seg = LineString([a, b]).difference(gap)
            for p in getattr(seg, "geoms", [seg]):
                if not p.is_empty and p.length > 0.3:
                    with k.along(p.coords[-1], p.coords[0]) as L:
                        k.box(L + 0.3, 0.7, 0.13, L / 2, 0.0, 0.8, bottom=True)
    for q in ((3.75, -3.0), (3.35, -11.0)):
        lamp_post(k, *q, 0.9, 3.0, glow="glow")
        k.lamp(q[0], q[1], 4.0, 16)
    # terrace
    n = (40, 20, 10)[k.lod]
    with k.use("rubble"):
        k.lathe([(R + 0.1, -7.5), (R + 0.1, TERRACE + 0.02)], n, x, y)
    rings = [shapely.Point(x + 2.45 * math.cos(t), y + 2.45 * math.sin(t)).buffer(0.92, quad_segs=5) for t in np.radians(np.arange(0, 360, 60))]
    inlay = shapely.union_all([r.difference(r.buffer(-0.24)) for r in rings] + [shapely.Point(x, y).buffer(3.75, quad_segs=8).difference(shapely.Point(x, y).buffer(3.5, quad_segs=8))])
    with k.use("paving"):
        floor(k, disc.difference(inlay) if k.lod == 0 else disc, TERRACE)
    if k.lod == 0:
        with k.use("inlay"):
            floor(k, inlay, TERRACE)
    a0, a1 = -205, 118                                                # the parapet leaves the steps open (they come from the north-west)
    m = (26, 13, 7)[k.lod]
    da = (a1 - a0) / m
    with k.use("travertine"):
        for i in range(m):
            t = a0 + da * (i + 0.5)
            w = 2 * R * math.sin(math.radians(da / 2)) * 0.985
            with k.at(x + (R - 0.12) * math.cos(math.radians(t)), y + (R - 0.12) * math.sin(math.radians(t)), TERRACE, yaw=t + 90):
                if k.lod == 0:
                    slab = shapely.box(-w / 2, 0, w / 2, 1.02)
                    for q in (-w / 2, w / 2):
                        slab = slab.difference(shapely.Point(q, 0.62).buffer(0.14, quad_segs=1)).difference(shapely.box(q - 0.045, 0.3, q + 0.045, 0.6)).difference(shapely.Point(q, 0.28).buffer(0.1, quad_segs=1))
                    k.plate(slab, 0.24, y=-0.12)
                    k.face([(w / 2, 0.12, 0), (-w / 2, 0.12, 0), (-w / 2, 0.12, 1.02), (w / 2, 0.12, 1.02)])
                else:
                    k.box(w, 0.24, 1.02)
    yaw = math.degrees(math.atan2(-16.4 + 20.4, -1.6 - 4.5)) - 90     # steps climb away from the statue towards the forecourt
    with k.at(x, y, 0, yaw=yaw):
        with k.use("step"):
            with k.at(0, R - 0.25, 0):
                k.stairs(2.9, 6, -TERRACE / 6, 0.34, z=TERRACE)
                k.flat(shapely.box(-1.45, 2.04, 1.45, 3.4), 0.005)
        with k.use("travertine"):
            for s in (-1, 1):
                for i in range(3 if k.lod < 2 else 1):
                    k.box(0.24, 0.95 if k.lod < 2 else 2.9, 1.9, s * 1.6, R + 0.35 + i * 0.98 + (0 if k.lod < 2 else 1), TERRACE - 0.3 + i * 0.32)
    bank(k)
    king(k)


def king(k):
    """St Stephen before his horse, both of one block of stone, on a pedestal of half-round pillars (photograph 08)."""
    with k.at(*STATUE, TERRACE, yaw=-55):
        with k.use("travertine"):
            with k.nocollide():
                for i in range(5):
                    for y in (-0.38, 0.38):
                        k.lathe([(0.3, 0), (0.3, 1.95)], (10, 7, 5)[k.lod], -0.96 + 0.48 * i, y)
            k.box(2.3, 0.9, 1.95)
            k.box(2.75, 1.5, 0.28, 0, 0, 1.95, bottom=True)
        with k.use("dark"):
            sign(k, "SZENT ISTVÁN KIRÁLY", 0.17, 0.02, -0.1, 2.0, -0.755)
        with k.use("statue"), k.at(0, 0, 2.23), k.nocollide():
            k.blobs([("cap", -0.35, 0.18, 1.45, 0.95, 0.18, 1.5, 0.5, 0.52), (0.95, 0.18, 1.0, 0.42, 0.42, 0.95), (-0.35, 0.18, 0.75, 0.55, 0.36, 0.85), (0.35, 0.18, 0.6, 0.75, 0.36, 0.7),     # covered body
                     ("cap", -0.72, 0.15, 1.6, -0.95, 0.12, 2.75, 0.42, 0.26), ("cap", -0.98, 0.05, 2.95, -1.02, -0.02, 2.2, 0.24, 0.15), (-0.95, 0.12, 3.1, 0.17, 0.2, 0.22),                 # neck, head bent down
                     ("cap", -1.03, 0.02, 3.2, -1.03, 0.02, 3.45, 0.07, 0.03), ("cap", -0.85, 0.14, 3.2, -0.85, 0.14, 3.45, 0.07, 0.03),
                     ("cap", -0.8, 0.1, 1.3, -0.85, 0.05, 0.12, 0.24, 0.17), ("cap", 1.25, 0.2, 1.3, 1.4, 0.2, 0.5, 0.2, 0.12),                                                               # legs, tail
                     (0.0, 0.1, 2.15, 0.13, 0.12, 0.28)], 0.075, smooth=0.12, tris=1700)
            k.blobs([("cap", 0.42, -0.42, 0.95, 0.42, -0.42, 1.95, 0.36, 0.3), (0.42, -0.42, 2.42, 0.2, 0.21, 0.27), ("cap", 0.42, -0.42, 2.55, 0.42, -0.42, 2.72, 0.2, 0.22),               # king with crown
                     ("cap", 0.3, -0.45, 0.9, 0.28, -0.48, 0.1, 0.16, 0.13), ("cap", 0.56, -0.45, 0.9, 0.58, -0.48, 0.1, 0.16, 0.13), ("cap", 0.12, -0.45, 1.85, 0.2, -0.72, 1.5, 0.13, 0.1), ("cap", 0.72, -0.45, 1.85, 0.6, -0.72, 1.5, 0.13, 0.1),
                     (0.38, -0.72, 1.65, 0.22, 0.13, 0.17)], 0.055, smooth=0.1, tris=1000)
    k.flood(STATUE[0] - 3.2, STATUE[1] - 1.8, TERRACE + 0.5, 14)


def convent(k):
    """Castle-like house below the cliff: three storeys with an arcade in the middle, round tower with open top storey and a stone cone; gate house by the road."""
    foot, lower, arcade, upper, top = -10.0, -2.2, 1.4, 5.1, 8.2
    ring = CONVENT
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        river = i in (0, 2)
        with k.along(a, b) as L:
            n = max(1, round(L / 2.3))
            g = L / n
            xs = [g * (j + 0.5) for j in range(n)]
            op = [rect(x, lower + 0.8, 0.8, 1.2) for x in xs] + [rect(x, upper + 0.8, 0.8, 1.3) for x in xs] if i != 3 else []
            op += [arched(x, arcade + 0.3, 1.7, 2.7, "blind" if k.lod == 2 else "open") for x in xs] if river else ([rect(x, arcade + 0.9, 0.8, 1.3) for x in xs] if i != 3 else [])
            with k.use("wall"):
                wall(k, L, 1, op, 0.5 if river else 0.3, outline=shapely.box(0, foot, L, top), glass="window", reveal="trim")
            with k.use("trim"):
                k.sweep([(0, 0), (0.16, 0.08), (0.2, 0.3), (0, 0.36)], [(0, 0), (L, 0)], z=top - 0.75)
                k.box(L, 0.2, 0.18, L / 2, -0.1, arcade, bottom=True)
                if river and k.lod == 0:
                    for x in [g * j for j in range(n + 1)]:
                        k.lathe([(0.16, arcade + 0.35), (0.13, arcade + 1.6), (0.24, arcade + 1.85)], 8, min(max(x, 0.2), L - 0.2), 0.12)
            if river:                                                 # arcade: back wall with windows, floor and ceiling
                with k.at(0, 2.0, 0), k.use("wall"):
                    wall(k, L, 3.6, [rect(x, 1.0, 0.8, 1.5) for x in xs[::2]], 0.2, z=arcade, glass="window", reveal="trim")
                with k.use("paving"):
                    k.flat(shapely.box(0, 0.4, L, 2.0), arcade + 0.28); k.flat(shapely.box(0, 0.4, L, 2.0), arcade + 3.2, up=False)
    with k.use("trim"):
        p = Polygon(ring)
        k.flat(p.buffer(-0.35), top - 0.7)
    with k.use("wall"):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            with k.along(b, a) as L:
                with k.at(0, -0.35, 0):
                    wall(k, L, 0.75, z=top - 0.72)
        edge = p.difference(p.buffer(-0.35, join_style="mitre"))
        floor(k, edge, top + 0.03)
    x, y = -20.4, 71.4
    n = (28, 16, 8)[k.lod]
    r = 4.3
    with k.use("wall"):
        k.lathe([(r, foot), (r, top + 1.0)], n, x, y)
    with k.use("trim"):
        k.lathe([(r, top + 1.0), (r + 0.3, top + 1.15), (r + 0.3, top + 1.4), (r - 0.05, top + 1.5)], n, x, y, crease=25)
        k.flat(shapely.Point(x, y).buffer(r, quad_segs=6), top + 1.45)
        m = 9
        for i in range(m):                                            # open storey with arches
            t = 2 * math.pi * i / m
            k.lathe([(0.24, top + 1.45), (0.2, top + 2.6), (0.34, top + 2.85)], (8, 5, 4)[k.lod], x + (r - 0.2) * math.cos(t), y + (r - 0.2) * math.sin(t))
    with k.use("wall"):
        g = 2 * math.pi * r / m
        for j in range(m):
            with bent(k, r, x, y, 360 * j / m, cuts=[g * 0.25, g * 0.5, g * 0.75]):
                wall(k, 1, 1, [arched(g / 2, top + 2.8, g * 0.76, 0.95, "open", n=8)], 0.45, outline=shapely.box(0, top + 2.8, g, top + 4.2))
    with k.use("dark"):
        k.lathe([(r - 1.0, top + 1.45), (r - 1.0, top + 4.0)], 12 if k.lod < 2 else 6, x, y)
    with k.use("trim"):
        k.lathe([(r - 0.1, top + 4.05), (r + 0.4, top + 4.25), (r + 0.4, top + 4.5), (r + 0.1, top + 4.6)], n, x, y, crease=25)
    with k.use("cone"):
        k.lathe([(r + 0.12, top + 4.55), (r * 0.62, top + 6.7), (r * 0.3, top + 8.9), (0.1, top + 11.4)], n, x, y, crease=60)
    with k.use("trim"):
        k.sphere(0.24, x, y, top + 11.5, 6)
        for a in (-60, -10, 40):                                      # windows of the tower
            t = math.radians(a)
            for z in (lower + 0.9, arcade + 0.9, upper + 0.9):
                with k.at(x + (r + 0.02) * math.cos(t), y + (r + 0.02) * math.sin(t), 0, yaw=a + 90):
                    k.box(1.3, 0.14, 1.8, 0, 0, z - 0.2, bottom=True)
                    with k.use("window"):
                        k.box(0.8, 0.04, 1.3, 0, -0.08, z)


def gate_house(k):
    """Neo-Romanesque gate house by the road: small gabled porch and a round turret with a stone cone."""
    z = round(float(packlib.Terrain().height(*G.site.to_world(14.6, 36.6))) - GROUND + 0.12, 2)        # the pavement before its door, on the ramp that Liberty Bridge lays (its pads are in the terrain)
    foot = z - 4
    body = [(15.3, 31.1), (11.6, 38.4), (7.3, 36.2), (10.8, 29.3)]
    with k.use("wall"):
        for i, (a, b) in enumerate(zip(body, body[1:] + body[:1])):
            with k.along(a, b) as L:
                op = [arched(L * 0.62, z, 2.0, 3.4, "door"), rect(L * 0.2, z + 1.2, 0.5, 1.4)] if i == 0 else [arched(L / 2, z + 1.2, 0.9, 2.0)]
                wall(k, L, 1, op, 0.4, outline=Polygon([(0, foot), (L, foot), (L, z + 4.6), (L * 0.95, z + 4.6), (L * 0.62, z + 8.2), (L * 0.29, z + 4.6), (0, z + 4.6)]) if i in (0, 2) else shapely.box(0, foot, L, z + 4.6), glass="window", door="dark", reveal="trim")
    a, b, c, d = (np.array(p) for p in body)
    mid0, mid1 = a + (b - a) * 0.62, d + (c - d) * 0.62
    e0, e1, f0, f1 = a + (b - a) * 0.29, a + (b - a) * 0.95, d + (c - d) * 0.29, d + (c - d) * 0.95
    with k.use("cone"):
        k.face([(*e0, z + 4.6), (*mid0, z + 8.25), (*mid1, z + 8.25), (*f0, z + 4.6)])
        k.face([(*mid0, z + 8.25), (*e1, z + 4.6), (*f1, z + 4.6), (*mid1, z + 8.25)])
        k.flat(Polygon(body), z + 4.55)
    n = (18, 10, 6)[k.lod]
    x, y = 13.4, 30.6
    with k.use("wall"):
        k.lathe([(1.8, foot), (1.8, z + 6.9)], n, x, y)
    with k.use("trim"):
        k.lathe([(1.8, z + 6.6), (2.05, z + 6.8), (2.05, z + 7.1), (1.8, z + 7.2)], n, x, y, crease=25)
        k.sphere(0.2, x, y, z + 12.5, 6)
    with k.use("cone"):
        k.lathe([(1.86, z + 7.15), (1.0, z + 9.6), (0.08, z + 12.4)], n, x, y, crease=60)


def build(k):
    materials(k)
    rock(k)
    cross(k)
    mouth(k)
    court(k)
    with k.at(0, 0, SINK):
        convent(k)
    gate_house(k)
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    k.flood(MOUTH[0] + s * 13 + 1, MOUTH[1] - c * 9, 0.6, 90, aim=(-s, c))


if __name__ == "__main__":
    foot = [(x, y) for x, y, _ in FOOT]
    hill = [(-26.4, 75.0), (-34.5, 69.6), (-20.4, 43.4), (-12.6, 42.2), (-12.9, 45.5), (-18.0, 46.5), (-30.5, 68.0), (-24.8, 71.0)]       # behind the convent the slope is cut away to below its roof
    river = [(-5.2, 51.0), (-2.6, 52.2), (-7.0, 60.5), (-14.6, 70.6), (-17.0, 69.0), (-10.2, 56.9), (-9.1, 57.5)]                          # narrow terrace before it
    save_weight()
    export("cave_church", build, E, N, FRONT, GROUND, replaces=["w463920374", "w463920375"], cut=[COURT, foot, CONVENT],
           pads=[(list(arm(-99, 0).exterior.coords)[:-1], -0.15)] + [(list(arm(t, t + ARM_LONG / 4 + 0.5).exterior.coords)[:-1], ARM_UP * (t / ARM_LONG + 0.125) - 0.15) for t in np.arange(4) * ARM_LONG / 4] + [(hill, 6.0 + SINK), (river, -2.3 + SINK), ([(STATUE[0] + (R + 0.3) * math.cos(t), STATUE[1] + (R + 0.3) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], TERRACE - 0.1)],
           info={"name": "Sziklatemplom", "name_en": "Gellért Hill Cave Church", "year": "1931", "architect": "Kálmán Lux, Károly Weichinger"}, solid_level=0)
