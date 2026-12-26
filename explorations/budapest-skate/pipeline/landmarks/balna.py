"""Balna ("Whale"), two brick warehouses of 1881 joined by a free-form body of glass and white panels (Kas Oosterhuis, ONL, 2013).

Origin: middle of the outline; the front looks to the river (compass 225.4), so x runs downstream: the glass front between the halls lies at x = -75, the round mouth at x = 75.
z = 0 lies 1.0 m below the floor of the building and the terrace round it. The terrace (104.7 m) is level with the street behind (104.2 to 104.9 m) and stands above the quay.
Dimensions
  outline   OpenStreetMap w1214545019: 149.6 x 48 m; halls 84.1 m long, 17 m wide, 14 m apart; body up to 38 m wide at x = 40
  heights   photograph 04 (across the river, 11 to 12 pixels for a metre): halls 7.3 m to the eaves, 12.6 to the ridge, body 20 m, its highest point near x = 30; the line of the back
            and the lower edge of the scales are read from the same photograph every 10 m
  pattern   about 27 triangles between the halls and the mouth, that is one every 2.6 m; rows 2.3 m high; white panels stand on their base, glass ones on their point
  halls     12 large segment-headed windows on each floor in four groups, with slits between the three of a group (photographs 04, 02)
  quay      stone wall below the promenade, photographs 01 and 04; its foot follows the terrain
Guessed: the landward side (made like the river side), the doors in the glass walls, the inside (dark glass with light at night). The terrain has a hump of up to 7 m under the building
that comes from the measurement; pads= takes it away.

    python landmarks/balna.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview, segmental
from landmarks import shared_group8 as s8
from landmarks import shared_g11 as g
from landmarks.shared_ground import Ground
from landmarks.shared_g11 import layered, quad, relief, stamp

FL = 1.0                                       # floor and terrace
EV, RG = 7.3 + FL, 12.6 + FL                   # eaves and ridge of the halls
X0, X1 = -74.8, 9.3                            # ends of the halls
HY0, HY1 = 7.0, 24.0                           # walls of a hall
MID = (HY0 + HY1) / 2
COLS, ROWS = 56, 22
E, N, FRONT, ZERO = g.ground_of("balna")
ZERO -= 0.2                                    # 103.7: the terrace meets the street behind
GROUND = Ground(E, N, FRONT, ZERO)
CLEAR = 0.055                                  # numbers of windows below this one have no curtain (applyWindow in web/src/world/models.js)

BACK_LINE = np.array([(-76.8, 14.6), (-70, 14.0), (-50, 13.9), (-25, 14.6), (-12, 16.3), (0, 18.2), (10, 19.6), (20, 20.7), (30, 21.1), (45, 21.0), (55, 20.5), (62, 19.6), (68, 18.0), (72, 16.4), (75, 14.0)])
EDGE_LINE = np.array([(9.3, 13.2), (24.5, 11.6), (35.6, 9.8), (43, 7.8), (52, 4.8), (58, 3.0), (64, 1.7), (68.5, FL)])
RIVER = np.array([(-76.8, 7.2), (-74.7, 7.4), (9.3, 15.6), (29.9, 18.1), (39.7, 19.0), (50.4, 18.8), (61.6, 17.5), (71.8, 15.3), (75, 14.0)])
LAND = np.array([(-76.8, 7.2), (-74.7, 7.4), (10.8, 15.1), (33, 18.0), (43.4, 18.9), (52.3, 19.1), (62.3, 18.7), (72.4, 17.0), (75, 15.5)])


def materials(k):
    k.material("panel", "#c2c7ca", rough=0.35, metal=0.15, vary=0.05)
    k.material("skin", "#a9b2b8", rough=0.3, metal=0.1, pattern="diamond", size=(2.7, 4.6), color2="#4b5b66", color3="#b4bbbf", vary=0.03)
    k.material("glass", "#2a363d", rough=0.06, kind="window", color2="#8c979c", lit=1.0)
    k.material("netglass", "#48605a", rough=0.06, kind="window", color2="#3a4442", lit=1.0)
    k.material("net", "#38413f", rough=0.5, metal=0.3, vary=0.04)
    k.material("rim", "#b7bcbe", rough=0.4, metal=0.2, vary=0.04)
    k.material("brick", "#8b5544", pattern="brick", size=(0.27, 0.08), color2="#b09a83", vary=0.12, line=0.011)
    k.material("stripe", "#95634d", pattern="bands", size=(0.32, 0.26), color2="#c6ae82", vary=0.08)
    k.material("band", "#8b5544", pattern="bands", size=(0.66, 0.17), color2="#a88a6e", vary=0.10)
    k.material("quay", "#a0977f", rough=0.92, pattern="ashlar", size=(1.5, 0.5), color2="#7d7564", vary=0.17, line=0.02)
    k.material("cream", "#d3cab0", rough=0.9, pattern="rustic", size=(0.7, 0.36), color2="#a79a7c", vary=0.07, line=0.012)
    k.material("trim", "#d3cab0", rough=0.9, vary=0.10)
    k.material("slate", "#3b3e42", rough=0.6, pattern="scales", size=(0.30, 0.22), vary=0.10)
    k.material("timber", "#4a3429", rough=0.8, pattern="planks", size=(2.4, 0.2), color2="#30221b", vary=0.08, line=0.012)
    k.material("window", "#20262a", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.95), color2="#2e3134", line=0.06, lit=0.6)
    k.material("door", "#23282b", rough=0.3, pattern="panes", size=(1.1, 2.4), color2="#3a3f42", line=0.07, vary=0.03)
    k.material("shade", "#1d2122", rough=0.7, vary=0.03)
    k.material("concrete", "#a5a29a", rough=0.85, pattern="ashlar", size=(2.4, 0.9), color2="#86837c", vary=0.07, line=0.012)
    k.material("corten", "#6f4530", rough=0.85, pattern="planks", size=(1.4, 0.12), color2="#452b1f", vary=0.12, line=0.015)
    k.material("soil", "#5f6b3a", rough=1.0, vary=0.2)
    k.material("glow", "#ffe2b0", kind="light", lit=0.7)
    k.material("banner", "#a2372c", rough=0.8, vary=0.04)


# ---- the skin ----------------------------------------------------------------------------------------------------------------------------

def roof_height(y):
    """Upper side of a hall roof at the distance y from the middle axis."""
    return RG - abs(abs(y) - MID) * (RG - EV) / (HY1 - MID) + 0.12


def skin(x, t):
    """Point of the skin: station x, t from -1 (edge on the river side) over 0 (back) to 1 (edge on the land side)."""
    ye = float(np.interp(x, *(RIVER if t < 0 else LAND).T))
    H = float(np.interp(x, *BACK_LINE.T))
    a = abs(t)
    z_roof = roof_height(ye)                                          # over the halls the skin lies on their roofs
    f = float(np.interp(x, [-76, -35], [1, 0]))                       # the front is a pointed gable with its point near the hall on the land side
    y = ye * a + math.copysign(1, t) * 3.6 * f * (1 - a)
    low = (y, z_roof + (H - z_roof) * (1 - a ** (2.1 - 1.0 * f)))
    ze = float(np.interp(x, *EDGE_LINE.T)) if x > 9.3 else 13.2       # beyond them it is a barrel, cut off at the lower edge
    end = math.acos(min(1.0, max(0.0, (ze / H) ** (1 / 0.88))))
    q = a * end
    free = (ye * (math.sin(q) / max(math.sin(end), 1e-6)) ** 0.93 if a else 0.0, H * math.cos(q) ** 0.88)
    w = np.clip((x + 14) / 34, 0, 1)
    w = w * w * (3 - 2 * w)
    y, z = (low[0] * (1 - w) + free[0] * w, low[1] * (1 - w) + free[1] * w)
    return np.array([x, math.copysign(1, t) * y, z])


def ends(t):
    """First and last station of the line t: the front over the glass wall has a point in the middle, the mouth leans over at the top."""
    c = max(0.0, math.cos(t * math.pi / 2))
    return -72.0 - 4.6 * (1 - abs(t)) ** 1.2, 68.5 + 6.4 * c ** 0.75


def at_skin(s, t):
    a, b = ends(t)
    return skin(a + (b - a) * s, t)


def scales(k):
    """Strips of triangles: white panels lie a little above the glass and leave a gap at the joints."""
    if k.lod == 2:
        rows = [[at_skin(s, t) for s in np.linspace(0, 1, 15)] for t in np.linspace(-1, 1, 9)]
        with k.use("skin"):
            g.patch(k, rows)
        return
    t = np.linspace(-1, 1, ROWS + 1)
    lines = []
    for j in range(ROWS + 1):
        s = np.arange(COLS + 1) / COLS if j % 2 == 0 else np.concatenate([[0], (np.arange(COLS) + 0.5) / COLS, [1]])
        lines.append((s, np.array([at_skin(u, t[j]) for u in s])))
    white, clear, every = [], [], []
    for j in range(ROWS):
        (sa, A), (sb, B) = lines[j], lines[j + 1]
        low_first = t[j] + t[j + 1] < 0                                # which of the two lines lies lower
        i = q = 0
        tm = abs(t[j] + t[j + 1]) / 2
        while i < len(sa) - 1 or q < len(sb) - 1:
            on_a = q == len(sb) - 1 or i < len(sa) - 1 and sa[i + 1] <= sb[q + 1]
            tri = np.array([A[i], A[i + 1], B[q]]) if on_a else np.array([A[i], B[q + 1], B[q]])
            sm = (sa[min(i + (1 if on_a else 0), len(sa) - 1)] + sb[min(q + (0 if on_a else 1), len(sb) - 1)]) / 2
            if on_a:
                i += 1
            else:
                q += 1
            x = tri[:, 0].mean()
            top = tm < 0.24 and not (17 < x < 31 and tm < 0.16)
            crown = sm > 0.972 and tm < 0.62
            is_white = top or crown or on_a == low_first
            (white if is_white else clear).append(tri)
            every.append(tri)
    if k.lod == 1:
        with k.use("panel"):
            g.tris(k, white)
        with k.use("glass"):
            for tri in clear:
                k.mesh(tri, [[0, 1, 2]], aux=CLEAR * k.rng.random())
        return
    with k.use("glass"):
        for tri in clear:
            k.mesh(tri, [[0, 1, 2]], aux=CLEAR * k.rng.random())
    W = np.array(white)
    n = np.cross(W[:, 1] - W[:, 0], W[:, 2] - W[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    with k.use("net"):                                                 # what shows in the joints
        g.tris(k, W)
    with k.use("panel"), k.nocollide():
        g.tris(k, shrink(W, 0.055) + n[:, None] * 0.05)


def shrink(T, d):
    """Triangles [n, 3, 3] with their edges moved inwards by d."""
    e = np.linalg.norm(np.roll(T, -1, 1) - np.roll(T, -2, 1), axis=2)   # length of the edge opposite to each corner
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    r = area / e.sum(1)
    c = (T * e[:, :, None]).sum(1) / e.sum(1)[:, None]
    f = np.clip(1 - d / np.maximum(r, 1e-6), 0.3, 1)
    return c[:, None] + (T - c[:, None]) * f[:, None, None]


def net(k, P, flip=False, bar=0.11, lift=0.07, diagonal=1):
    """Glass wall over a grid of points [rows from the ground up, columns, 3] with a net of dark bars. Looks to the right of the columns' direction (outside), or the other way with flip."""
    P = np.asarray(P, float)
    if k.lod == 2:
        P = P[::max(1, len(P) - 1)][:, ::max(1, (P.shape[1] - 1) // 6)]
    m, n = P.shape[:2]
    for i in range(m - 1):
        for j in range(n - 1):
            a, b, c, d = P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]
            for tri in (([a, b, c], [a, c, d]) if diagonal > 0 else ([a, b, d], [b, c, d])):
                with k.use("netglass"):
                    k.mesh(np.array(tri[::-1] if flip else tri), [[0, 1, 2]], aux=CLEAR * k.rng.random())
    if k.lod:
        return
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = np.cross(du, dv) * (-1 if flip else 1)
    N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[:, :, None]
    e = [((i, j), (i, j + 1)) for i in range(1, m) for j in range(n - 1)] + [((i, j), (i + 1, j)) for i in range(m - 1) for j in range(n)]
    e += [((i, j), (i + 1, j + 1)) if diagonal > 0 else ((i, j + 1), (i + 1, j)) for i in range(m - 1) for j in range(n - 1)]
    q = []
    for a, b in e:
        A, B, na, nb = P[a], P[b], N[a], N[b]
        L = np.linalg.norm(B - A)
        if L < 0.05:
            continue
        s = np.cross((B - A) / L, (na + nb) / 2)
        s *= bar / 2 / max(np.linalg.norm(s), 1e-9)
        o = lift
        q.append([A - s + na * o, A + s + na * o, B + s + nb * o, B - s + nb * o])
    q = np.array(q)
    nn = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
    turn = np.array([nn[i] @ (N[a] + N[b]) for i, (a, b) in enumerate([x for x in e if np.linalg.norm(P[x[1]] - P[x[0]]) >= 0.05])]) < 0
    q[turn] = q[turn][:, ::-1]
    with k.use("net"), k.nocollide():
        g.quads(k, q)


def side_wall(k, sign):
    """Glass wall under the lower edge of the scales, from the hall to the corner of the mouth."""
    n, m = (24, 5) if k.lod == 0 else (12, 2)
    ts = 1.0 * sign
    line = [skin(x, ts) for x in np.linspace(X1 - 1.5, 67.0, n + 1)]
    P = np.zeros((m + 1, n + 1, 3))
    for j, p in enumerate(line):
        foot = np.array([p[0], p[1] - sign * (1.0 + 0.06 * p[2]), FL - 0.6])
        head = p - (0, sign * 0.55, 0.15)
        for i in range(m + 1):
            P[i, j] = foot + (head - foot) * i / m
    net(k, P, flip=sign > 0)
    if k.lod < 2:
        with k.use("rim"):                                             # white edge of the scales
            E = np.array([at_skin(s, ts) for s in np.linspace(0, 1, 60 if k.lod == 0 else 20)])
            k.tube(E, 0.17, 6)
            if k.lod == 0:
                quads = []
                for a, b in zip(line[:-1], line[1:]):                 # underside between the edge and the glass
                    q = [a, b, b - (0, sign * 0.55, 0.15), a - (0, sign * 0.55, 0.15)]
                    quads.append(q if sign < 0 else q[::-1])
                g.quads(k, np.array(quads)[:, ::-1])
        for x in (19.0, 31.5, 44.0, 55.0):                             # doors to the terrace
            y = skin(x, ts)
            with k.at(x, y[1] - sign * 0.55, FL, yaw=0 if sign < 0 else 180):
                doorway(k, 2.6)


def doorway(k, w, h=2.7):
    with k.use("rim"):
        for s in (-1, 1):
            k.box(0.16, 1.3, h, s * (w / 2 + 0.08), 0.35)
        k.box(w + 0.32, 1.3, 0.2, 0, 0.35, h, bottom=True)
    with k.use("door"):
        k.wall(w, h, [], x=-w / 2)


def mouth(k):
    """Glass front below the crown at the downstream end; it leans outwards."""
    n, m = (14, 6) if k.lod == 0 else (7, 3)
    P = np.zeros((m + 1, n + 1, 3))
    for j, t in enumerate(np.linspace(-0.985, 0.985, n + 1)):
        head = skin(ends(t)[1] - 0.25, t)
        u = head[1] / 15.5
        foot = np.array([68.3 + 2.6 * (1 - u * u), head[1] * 0.97, FL - 0.6])
        for i in range(m + 1):
            f = i / m
            P[i, j] = foot + (head - foot) * f + (1.3 * math.sin(math.pi * f) * (1 - u * u), 0, 0)
    net(k, P, diagonal=1)
    if k.lod < 2:
        with k.use("rim"):
            k.tube([skin(ends(t)[1], t) for t in np.linspace(-1, 1, 31 if k.lod == 0 else 13)], 0.24, 6)
    if k.lod == 0:                                                     # white porch
        with k.at(72.6, -1.0, FL, yaw=90):
            with k.use("rim"):
                k.box(9.6, 2.2, 0.25, 0, 0.5, 3.1, bottom=True)
                for x, lean in ((-4.6, -1), (-1.9, 0.7), (1.9, -0.7), (4.6, 1)):
                    k.beam((x - lean * 0.6, 0.2, 0), (x + lean * 0.3, 0.2, 3.15), 0.35, 0.8)
            with k.use("door"):
                with k.at(0, 0.6):
                    k.wall(8.4, 3.1, [], x=-4.2)
            with k.use("concrete"):
                k.box(11.0, 2.6, 0.15, 0, -0.9)
        k.lamp(75.0, 0, FL + 2.6, 14)


def north_front(k):
    """Leaning glass wall between the gables, with its point in the middle."""
    n, m = (8, 7) if k.lod == 0 else (4, 3)
    P = np.zeros((m + 1, n + 1, 3))
    for j, t in enumerate(np.linspace(1, -1, n + 1)):
        head = skin(ends(t)[0], t)
        foot = np.array([-70.6, 7.0 * t, FL - 0.6])
        for i in range(m + 1):
            P[i, j] = foot + (head - foot) * i / m
    net(k, P)
    if k.lod < 2:
        with k.use("net"):
            k.tube([skin(ends(t)[0], t) for t in np.linspace(1, -1, 15)], 0.2, 5)
    if k.lod == 0:
        for y in (-4.6, 4.6):
            with k.at(-71.5, y, FL, yaw=-90):
                doorway(k, 2.4)


# ---- halls -------------------------------------------------------------------------------------------------------------------------------

def big_window(x, z, w=2.7, h=3.0):
    return segmental(x, z, w, h, 0.55, n=5)


def frame(k, op, w=0.42, d=0.07, key=True):
    """Toothed yellow frame of a window."""
    p = op[0]
    x0, z0, x1, z1 = p.bounds
    if k.lod:
        with k.use("trim"):
            relief(k, p.buffer(w, join_style="mitre").difference(p).intersection(sbox(x0 - 1, z0, x1 + 1, z1 + 0.6)), d)
        return
    n = max(3, round((z1 - 0.5 - z0) / 0.36))
    teeth = [sbox(x0 - (w + 0.14 if i % 2 else w - 0.05), z0 + (z1 - 0.4 - z0) * i / n, x1 + (w + 0.14 if i % 2 else w - 0.05), z0 + (z1 - 0.4 - z0) * (i + 1) / n) for i in range(n)]
    shape = shapely.union_all(teeth + [p.buffer(w, join_style="mitre").intersection(sbox(x0 - w, z1 - 0.6, x1 + w, z1 + 2 * w))]).difference(p)
    with k.use("trim"):
        relief(k, shape, d)


def long_side(k):
    """Long side of a hall: four times the group large, slit, large, slit, large (photographs 02 and 04); CLOSE and WIDE are the distances of two large windows without and with a slit
    between them, their relation 1 : 1.72 is measured on photograph 04."""
    CLOSE, WIDE, L = 4.6, 7.9, X1 - X0
    x, large, slits = 0.0, [], []
    for group in range(4):
        for i in range(3):
            large.append(x)
            if i < 2:
                slits.append(x + WIDE / 2)
            x += WIDE if i < 2 else CLOSE
    move = (L - large[-1]) / 2
    ops = [(q + move, True) for q in large] + [(q + move, False) for q in slits]
    ops.sort()
    ends_ = [0.0, *[(p[0] + q[0]) / 2 for p, q in zip(ops[:-1], ops[1:])], L]
    for (x, big), x0, x1 in zip(ops, ends_[:-1], ends_[1:]):
        if big:
            w = [segmental(x, FL + 0.2, 2.95, 3.1, 0.6, n=5), segmental(x, FL + 4.6, 2.9 if k.lod < 2 else 3.2, 2.05 if k.lod < 2 else 2.5, 0.5, n=5)]   # far away layered() leaves out what is smaller than 7 square metres
        else:
            w = [segmental(x, FL + 0.2, 0.95, 2.95, 0.18, n=3), segmental(x, FL + 4.6, 0.95, 1.9, 0.18, n=3)]
        layered(k, [(x0, x1, -1.5, FL + 0.2, "trim"), (x0, x1, FL + 0.2, EV, "stripe")], [(o[0], "window") for o in w], depth=0.3, glass="window", reveal="trim")
        for o in w:
            if k.lod == 0 or big:
                frame(k, o, 0.62 if big else 0.42)


def gable_end(k):
    """End wall of a hall; frame with x = 0 in the middle, 17 m wide."""
    w = HY1 - HY0
    ops = [big_window(0, FL, 2.4, 3.4)] + [segmental(s * 3.9, FL + 0.35, 1.25, 2.9, 0.25, n=3) for s in (-1, 1)] + [segmental(x, FL + 4.75, 1.2, 2.0, 0.22, n=3) for x in (-3.9, 0, 3.9)]
    shape = Polygon([(-w / 2, -1.5), (w / 2, -1.5), (w / 2, EV), (0, RG), (-w / 2, EV)])
    layered(k, [(shape.intersection(sbox(-20, -2, 20, FL + 0.35)), "trim"), (shape.intersection(sbox(-20, FL + 0.35, 20, EV - 0.9)), "band"), (shape.intersection(sbox(-20, EV - 0.9, 20, 20)), "brick")],
            [(o[0], "door" if i == 0 else "window") for i, o in enumerate(ops)], depth=0.35, glass="window", reveal="trim")
    for o in ops:
        frame(k, o, 0.4)
    if k.lod == 0:
        with k.use("band"):                                            # sunk panels of the gable
            for s in (-1, 1):
                relief(k, Polygon([(s * 2.0, EV - 0.2), (s * 6.3, EV - 0.2), (s * 2.0, EV + 2.5)]), 0.05)
            relief(k, Polygon([(-1.6, EV - 0.2), (1.6, EV - 0.2), (1.6, EV + 2.8), (0, EV + 3.7), (-1.6, EV + 2.8)]), 0.05)
        with k.use("trim"):
            relief(k, shapely.Point(0, EV + 1.9).buffer(0.75, 5).difference(shapely.Point(0, EV + 1.9).buffer(0.5, 5)), 0.12)
    if k.lod < 2:
        with k.use("cream"):
            for s in (-1, 1):
                relief(k, sbox(*sorted((s * w / 2, s * (w / 2 - 0.95)))[:1], FL + 0.35, sorted((s * w / 2, s * (w / 2 - 0.95)))[1], EV - 0.3), 0.12)
        g.moulding(k, [(-w / 2, 0), (w / 2, 0)], FL + 4.55, 0.2, 0.35, "trim"); g.moulding(k, [(-w / 2, 0), (w / 2, 0)], EV - 0.55, 0.24, 0.45, "trim")
    if k.lod == 0:                                                     # timber truss before the gable
        with k.use("timber"), k.nocollide():
            k.beam((0, -0.75, RG - 2.6), (0, -0.75, RG + 1.2), 0.16)
            for s in (-1, 1):
                k.beam((0, -0.75, RG - 1.5), (s * 3.3, -0.75, RG - 2.2 + 0.05), 0.14); k.beam((s * 3.3, -0.05, RG - 3.2), (s * 3.3, -0.95, RG - 2.1), 0.14)


def hall(k, sign):
    """One warehouse; sign -1: on the river, 1: on the land side."""
    w = HY1 - HY0
    outer = [(X0, -HY1), (X1, -HY1)]
    with k.at(scale=(1, -sign, 1)):                                    # the river side is the plain case
        with k.along(*outer):
            long_side(k)
        if k.lod < 2:
            with k.along(*outer) as L:
                with k.use("cream"):
                    for a, b in ((0, 0.95), (L - 0.95, L)):
                        relief(k, sbox(a, FL + 0.35, b, EV - 0.3), 0.12)
                g.moulding(k, [(0, 0), (L, 0)], FL + 4.55, 0.2, 0.35, "trim")
                g.moulding(k, [(0, 0), (L, 0)], EV - 0.35, 0.24, 0.4, "trim")
        with k.at(X1, -MID, 0, yaw=90):
            gable_end(k)
        with k.at(X0, -MID, 0, yaw=-90):
            gable_end(k)
        with k.use("band"):                                            # inner side towards the glass body
            quad(k, (X1, -HY0, -1.5), (X0, -HY0, -1.5), (X0, -HY0, EV), (X1, -HY0, EV))
        o, e, tz = 1.1, 1.15, 0.22
        m = (RG - EV) / (w / 2)
        for s in (-1, 1):
            y, z = -MID + s * (w / 2 + o), EV - o * m
            a, b, c, d = (X0 - e, y, z), (X1 + e, y, z), (X1 + e, -MID, RG), (X0 - e, -MID, RG)
            up = lambda p, h: (p[0], p[1], p[2] + h)
            top = [up(p, tz) for p in (a, b, c, d)]
            with k.use("slate"):
                quad(k, *(top if s < 0 else top[::-1]))
            if k.lod < 2:
                with k.use("timber"):
                    quad(k, *((a, b, c, d)[::-1] if s < 0 else (a, b, c, d)))
                    for p, q in ((a, b), (b, c), (d, a)):
                        f = [p, q, up(q, tz), up(p, tz)]
                        quad(k, *(f if s < 0 else f[::-1]))
        with k.use("slate"):
            k.beam((X0 - e, -MID, RG + tz), (X1 + e, -MID, RG + tz), 0.4, 0.16)
        if k.lod == 0:
            with k.use("timber"), k.nocollide():                       # rafters' ends
                n = 42
                x = X0 + (np.arange(n) + 0.5) * (X1 - X0) / n
                for q in x:
                    k.beam((q, -HY1 - 0.02, EV - 0.05), (q, -HY1 - o + 0.1, EV - (o - 0.1) * m - 0.05), 0.12, 0.16)


def terrace(k):
    """Steps, planters and benches along the promenade; the skater's line."""
    if k.lod:
        return
    with k.use("concrete"):
        for i, x in enumerate(np.arange(14.0, 66.0, 13.0)):
            k.box(9.0, 0.6, 0.45, x + 4, -24.2, FL - 0.02)
        k.box(0.6, 26.0, 0.45, 82.0, 0.0, FL - 0.02)
    for x in list(np.arange(-68.0, 8.0, 12.0)) + [16.0, 29.0, 42.0, 55.0]:
        with k.at(x, -25.2 if x < 10 else -22.6, FL - 0.05):
            with k.use("corten"):
                k.box(1.5, 1.5, 1.0, z=-0.05)
            with k.use("soil"):
                k.box(1.3, 1.3, 0.06, 0, 0, 0.93)


def quay(k):
    """Stone wall between the promenade and the bank (photographs 01 and 04): the terrain falls here by 6 m within 4 m, which would be a bare slope. The promenade is led out to its edge."""
    y0, y1, z1, low = -30.0, -34.6, 0.12, -7.6
    x = np.arange(-84.0, 91.0, 25.0 if k.lod else 5.0)
    z = GROUND(x, np.full(len(x), y0)) - 0.02
    for a, b, za, zb in zip(x[:-1], x[1:], z[:-1], z[1:]):
        with k.use("concrete"):
            quad(k, (a, y1, z1), (b, y1, z1), (b, y0, zb), (a, y0, za))
        with k.use("quay"):
            quad(k, (a, y1, low), (b, y1, low), (b, y1, z1 - 0.4), (a, y1, z1 - 0.4), uv=[(a, low), (b, low), (b, z1 - 0.4), (a, z1 - 0.4)])
    with k.use("trim"):                                                # coping
        g.box6(k, x[0], x[-1], y1 - 0.12, y1 + 0.5, z1 - 0.4, z1 + 0.04, bottom=True)
    with k.use("quay"):
        for q, za in ((x[0], z[0]), (x[-1], z[-1])):
            f = [(q, y0, low), (q, y1, low), (q, y1, z1), (q, y0, za)]
            quad(k, *(f if q < 0 else f[::-1]))


def build(k):
    materials(k)
    quay(k)
    hall(k, -1); hall(k, 1)
    scales(k)
    for s in (-1, 1):
        side_wall(k, s)
    mouth(k); north_front(k)
    terrace(k)
    if k.lod == 0:
        with k.use("banner"):
            with k.at(X0, -MID, 0, yaw=-90):
                relief(k, sbox(-5.2, FL + 5.0, 5.2, FL + 6.5), 0.45)
    for x in np.arange(-68, 10, 13):                                    # light along the foot of the halls
        k.flood(x, -27.5, 0.6, 14); k.flood(x, 27.5, 1.5, 10)
    for x in (20, 36, 52, 68):
        k.flood(x, -24.0, 0.8, 24)
    k.flood(84, 0, 1.5, 40)


def main():
    level = [(-79, -25.6), (12, -25.6), (76, -23.0), (86, -21.0), (86, 25.0), (12, 27.5), (-79, 27.5)]
    G = GROUND
    beside = [(86.2, -21.0), (125, -21.0), (125, 27.0), (86.2, 27.0)]   # square before the round mouth; the hump of the terrain reaches into it
    z = G.level([(x, 34.0) for x in range(85, 126, 5)])
    pads = [(level, FL - 0.03), (beside, z)] + G.apron([(12, 27.5), (-79, 27.5), (-79, -25.6)], FL - 0.03, 9) + G.apron([(125, -21.0), (125, 27.0)], z, 12)
    g.export("balna", build, e=E, n=N, front=FRONT, ground=ZERO, replaces=["w1214545019"], solid_level=0, pads=pads, info={"name": "Balna", "year": 2013, "architect": "Kas Oosterhuis"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
