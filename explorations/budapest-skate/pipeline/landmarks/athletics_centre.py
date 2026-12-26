"""National Athletics Centre, Marcel Ferencz (Napur Architect), 2020 to 2023.

Origin: middle of the outline; the front looks east to the city (compass 90), the Danube lies behind (+y), the long axis runs along x. z = 0 is the square in front (106.4 m).
Dimensions
  outline   OpenStreetMap r17534030: 269.6 x 213.9 m, opening of the roof 197 x 140 m; 48 corners each, taken as the 48 fields of the ring truss
  ring      public running track 15 m above the ground (press texts of the opening)
  heights   photograph 03, from the other bank with 1.35 pixels for a metre along x: upper chord of the truss 32 m, edge of the roof 23 m; photograph 06: the roof starts at two thirds of the height
  field     athletics track with 8 lanes of 1.22 m, inner line 36.5 m radius with straights of 84.39 m (standard measures)
Guessed: the rows of the stands, the four gates through them, the place of the two ramps (they are 4.6 m wide with 10 percent; in reality there are several flights of stairs as well),
the level of the field (3 m below the square, as in the terrain). The upper stands are gone, as since 2024.

    python landmarks/athletics_centre.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_g11 as g
from landmarks.shared_ground import Ground

OUTER = [(-21.3, 106.9), (-37.4, 105.9), (-53.2, 103.6), (-68.3, 99.1), (-83.2, 92.9), (-97.0, 83.9), (-109.0, 72.9), (-118.9, 60.3), (-126.5, 46.2), (-132.0, 31.1), (-134.5, 15.4), (-134.8, -0.7),
         (-132.2, -16.6), (-127.3, -31.7), (-119.9, -45.7), (-110.0, -58.5), (-98.1, -69.8), (-85.1, -79.1), (-71.4, -86.6), (-56.8, -93.0), (-41.5, -98.3), (-25.5, -102.6), (-10.1, -105.2), (5.3, -106.7),
         (21.5, -107.0), (37.6, -106.0), (53.8, -103.3), (68.6, -99.1), (83.5, -92.5), (96.9, -83.8), (108.9, -73.1), (118.7, -60.5), (126.5, -46.4), (131.8, -31.5), (134.6, -15.4), (134.8, 0.6),
         (132.4, 16.5), (127.0, 31.9), (119.9, 45.9), (109.9, 58.7), (98.4, 69.8), (85.5, 79.2), (71.5, 86.9), (56.7, 93.1), (41.5, 98.5), (26.2, 102.4), (10.4, 105.1), (-5.4, 106.8)]
INNER = [(-20.6, 69.8), (-7.7, 69.6), (4.8, 68.4), (17.7, 66.4), (30.8, 63.0), (43.5, 58.5), (54.8, 53.3), (65.3, 47.8), (74.8, 41.0), (81.0, 34.1), (87.9, 25.8), (93.1, 17.1), (96.0, 8.0), (97.7, -2.4),
         (97.6, -12.5), (95.7, -22.2), (92.4, -31.9), (87.6, -40.4), (81.5, -48.3), (73.8, -55.1), (65.4, -60.4), (55.6, -64.7), (44.7, -67.9), (32.6, -69.5), (20.0, -70.3), (7.0, -70.2), (-6.3, -68.8),
         (-19.0, -66.7), (-31.6, -63.4), (-43.9, -58.8), (-56.4, -53.5), (-66.9, -47.7), (-75.2, -41.8), (-83.6, -33.7), (-89.5, -25.0), (-93.7, -16.7), (-96.8, -7.6), (-98.6, 1.7), (-99.0, 12.0),
         (-97.4, 21.3), (-93.9, 32.0), (-89.3, 39.9), (-82.9, 48.0), (-75.8, 54.6), (-66.7, 59.9), (-56.3, 64.4), (-45.6, 67.0), (-34.1, 69.0)]
N = 48
FIELD = -3.0
DECK = 15.0
CHORD = 32.0
TR, TS = 36.5, 84.39 / 2                                                # inner line of the track: radius, half straight
TRACK_OUT = TR + 8 * 1.22 + 0.6


def _by_angle(P):
    P = np.array(P)
    a = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    if a[-1] < a[0]:
        P, a = P[::-1], a[::-1]
    r = np.hypot(*P.T)
    return np.concatenate([a, a + 2 * math.pi, a - 2 * math.pi]), np.tile(r, 3)


_o, _i = _by_angle(OUTER), _by_angle(INNER)
START = math.atan2(OUTER[23][1], OUTER[23][0])


def radius(tab, a):
    a = np.mod(a, 2 * math.pi)
    order = np.argsort(tab[0])
    return np.interp(a, tab[0][order], tab[1][order])


def at(i, t):
    """Points at the fields i (0 to 48, fractions allowed) and t between the opening of the roof (0) and the outline (1)."""
    a = START + np.asarray(i, float) * 2 * math.pi / N
    r = radius(_i, a) * (1 - np.asarray(t, float)) + radius(_o, a) * t
    return np.stack([r * np.cos(a), r * np.sin(a)], -1)


def track_line(i, d):
    """Points of the stadium shape at the distance d outside the inner line, at the same angles as at()."""
    a = START + np.asarray(i, float) * 2 * math.pi / N
    R = TR + d
    out = []
    for c, s in zip(np.atleast_1d(np.cos(a)), np.atleast_1d(np.sin(a))):
        y = R if s > 0 else -R
        x = c / s * y if abs(s) > 1e-9 else 1e9
        if abs(x) > TS:                                                 # on the bend
            m = TS * (1 if c > 0 else -1)
            b = c * m
            k_ = b + math.sqrt(max(b * b - (m * m - R * R), 0))
            x, y = k_ * c, k_ * s
        out.append((x, y))
    return np.array(out)


def materials(k):
    k.material("white", "#c9cccc", rough=0.5, metal=0.05, vary=0.04)
    k.material("roof", "#cfcfca", rough=0.65, pattern="seams", size=(1.6, 8.0), color2="#a9aaa6", vary=0.05, line=0.03)
    k.material("under", "#a9acac", rough=0.8, vary=0.05)
    k.material("concrete", "#a6a39b", rough=0.9, pattern="ashlar", size=(3.6, 1.5), color2="#8a877f", vary=0.07, line=0.015)
    k.material("deck", "#7d6a5f", rough=0.9, pattern="paving", size=(3.0, 1.2), color2="#6d5c52", vary=0.05, line=0.008)
    k.material("screen", "#54483f", rough=0.8, pattern="planks", size=(3.0, 0.30), color2="#2d2724", vary=0.10, line=0.05)
    k.material("seats", "#8d9294", rough=0.7, pattern="planks", size=(0.5, 0.8), color2="#666b6d", vary=0.10, line=0.06)
    k.material("track", "#8c4a3c", rough=0.95, vary=0.05)
    k.material("line", "#d6d3cc", rough=0.9, vary=0.03)
    k.material("grass", "#54703a", rough=1.0, pattern="bands", size=(12.0, 6.0), color2="#4a6433", vary=0.08)
    k.material("glass", "#38454c", rough=0.08, kind="window", pattern="panes", size=(1.6, 3.2), color2="#767d80", line=0.06, vary=0.04, lit=0.7)
    k.material("rail", "#b9bdbd", rough=0.45, metal=0.3, pattern="lattice", size=(0.16, 1.05), line=0.02, vary=0.0)
    k.material("shade", "#2b2826", rough=0.9, vary=0.05)
    k.material("glow", "#eef2f5", kind="light", lit=1.0)


def surface(k, P, Q, mat, up=None, out=None, v0=0.0, both=False):
    """Strip of quads between two lines of points in space. up=True/False or out=True/False says where it looks."""
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    m = len(P)
    n = np.cross(P[1] - P[0], Q[0] - P[0])
    if up is not None:
        good = (n[2] > 0) == up
    else:
        c = (P[0] + Q[0]) / 2
        good = (n[:2] @ c[:2] > 0) == out
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    w = float(np.linalg.norm(Q[0] - P[0]))
    uv = np.concatenate([np.column_stack([s, np.full(m, v0)]), np.column_stack([s, np.full(m, v0 + w)])])
    f = np.array([t for i in range(m - 1) for t in ((i, i + 1, m + i + 1), (i, m + i + 1, m + i))])
    with k.use(mat):
        if good or both:
            k.mesh(np.concatenate([P, Q]), f, uv=uv)
        if not good or both:
            k.mesh(np.concatenate([P, Q]), f[:, ::-1], uv=uv)


def line3(xy, z):
    return np.column_stack([xy, np.broadcast_to(z, len(xy))])


def truss(k):
    """Upper chord, V struts and ties to the roof."""
    n = 5 if k.lod == 0 else 4
    top = line3(at(np.arange(N + 1), 1.0), CHORD)
    with k.use("white"):
        if k.lod == 2:
            a, b = line3(at(np.arange(0, N + 1, 2), 1.0), CHORD - 0.9), line3(at(np.arange(0, N + 1, 2), 1.0), CHORD + 0.9)
            surface(k, a, b, "white", out=True, both=True)
            for i in range(0, N, 2):
                p, q = at(i + 1, 0.6), at(i, 1.0)
                r = at(i + 2, 1.0)
                k.tube([(*p, 0), (*q, CHORD)], 0.6, 3, caps=False); k.tube([(*p, 0), (*r, CHORD)], 0.6, 3, caps=False)
            return
        k.tube(top, 0.75, 8 if k.lod == 0 else 5, caps=False)
        for i in range(N):
            p = at(i + 0.5, 0.6)
            for j in (i, i + 1):
                k.tube([(*p, -0.6), (*at(j, 1.0), CHORD)], 0.42, n + 1, caps=False)
            if k.lod == 0:
                k.tube([(*at(i, 0.86), 23.2), (*at(i, 1.0), CHORD)], 0.2, 4, caps=False)
                k.tube([(*at(i, 0.1), 27.0), (*at(i, 1.0), CHORD)], 0.12, 3, caps=False)
    if k.lod == 0:
        with k.use("concrete"):
            for i in range(N):
                k.cylinder(0.9, 1.0, *at(i + 0.5, 0.6), -0.55, n=8)


def roof(k):
    """Membrane in 48 fields with a fold at each beam."""
    step = 2 if k.lod == 2 else 1
    sub = 2 if k.lod < 2 else 1
    i = np.arange(0, N * sub + 1, step) / sub
    fold = np.where(np.isclose(i % 1, 0), 0.7, -0.5) if sub == 2 else np.zeros(len(i))
    ts, zs = (0.0, 0.35, 0.86), (26.8, 26.2, 22.8)
    if k.lod == 2:
        ts, zs = (0.0, 0.86), (26.8, 22.8)
    L = [line3(at(i, t), z + fold * (0.4 if j == 0 else 1)) for j, (t, z) in enumerate(zip(ts, zs))]
    for a, b in zip(L[:-1], L[1:]):
        surface(k, a, b, "roof", up=True)
        surface(k, a - (0, 0, 0.12), b - (0, 0, 0.12), "under", up=False)
    e = np.arange(0, N + 1, step)
    for t, z, o in ((0.0, 26.8, False), (0.86, 22.8, True)):
        a = line3(at(e, t), z - 1.1)
        surface(k, a, a + (0, 0, 2.0), "white", out=o, both=True)
    if k.lod == 0:
        for j in range(0, N, 4):
            x, y = at(j, 0.05)
            k.flood(x, y, 25.2, 60)


GATES = (6, 18, 30, 42)                                                   # fields with a way through the stands


def bowl(k):
    """Field, stands, gates."""
    sub = 2 if k.lod == 0 else 1
    i = np.arange(0, N * sub + 1, 1 if k.lod < 2 else 2) / sub
    t1 = lambda d: line3(track_line(i, d), FIELD)
    if k.lod < 2:
        with k.use("grass"):
            k.flat(Polygon(track_line(i[:-1], 0)), FIELD)
        surface(k, t1(0), t1(TRACK_OUT - TR), "track", up=True)
        edge = t1(TRACK_OUT - TR)
        surface(k, edge, line3(at(i, -0.18), FIELD), "concrete", up=True)
    else:
        with k.use("grass"):
            k.flat(Polygon(at(i[:-1], -0.18)), FIELD)
    if k.lod == 0:
        for d in [j * 1.22 for j in range(9)]:
            fine = np.arange(0, 2 * N + 1) / 2
            surface(k, line3(track_line(fine, d - 0.03), FIELD + 0.015), line3(track_line(fine, d + 0.03), FIELD + 0.015), "line", up=True)
    rows = {0: 15, 1: 5, 2: 1}[k.lod]
    ta, tb = -0.18, 0.40
    z0, z1 = FIELD + 1.2, 11.5
    for a in range(N):
        gate = a in GATES
        j = np.array([a, a + 0.5, a + 1]) if k.lod == 0 else np.array([a, a + 1])
        if gate and k.lod < 2:
            p = line3(at(j, ta), FIELD)
            q = line3(at(j, 0.02), FIELD + 0.0)
            surface(k, p, q, "concrete", up=True)
            surface(k, q, line3(at(j, 0.45), 0.0), "concrete", up=True)
            for side, s in ((a, 1), (a + 1, -1)):                          # walls of the way
                tt = np.linspace(ta, 0.45, 5)
                P = np.array([at(side, t) for t in tt])
                A, B = np.column_stack([P, np.full(5, FIELD - 0.2)]), np.column_stack([P, np.interp(tt, [ta, tb], [z0 + 0.9, z1 + 0.9])])
                f = [t for m in range(4) for t in ((m, m + 1, 5 + m + 1), (m, 5 + m + 1, 5 + m))]
                with k.use("concrete"):
                    k.mesh(np.concatenate([A, B]), f); k.mesh(np.concatenate([A, B]), [x[::-1] for x in f])
            continue
        surface(k, line3(at(j, ta), FIELD), line3(at(j, ta), z0), "concrete", out=False)
        for r in range(rows):
            u, w = ta + (tb - ta) * r / rows, ta + (tb - ta) * (r + 1) / rows
            zz, zn = z0 + (z1 - z0) * r / max(1, rows - 1) if rows > 1 else z0, z0 + (z1 - z0) * (r + 1) / max(1, rows - 1)
            if rows == 1:
                surface(k, line3(at(j, u), z0), line3(at(j, w), z1), "seats", up=True)
                break
            surface(k, line3(at(j, u), zz), line3(at(j, w), zz), "seats", up=True)
            if r < rows - 1:
                surface(k, line3(at(j, w), zz), line3(at(j, w), zn), "concrete", out=False)
    j = np.arange(0, N + 1, 1 if k.lod < 2 else 2)
    surface(k, line3(at(j, tb), z1), line3(at(j, tb), z1 + 1.0), "concrete", out=False)
    surface(k, line3(at(j, tb), z1 + 1.0), line3(at(j, 0.42), z1 + 1.0), "concrete", up=True)


D0, D1 = 0.42, 0.76                                                        # inner and outer edge of the ring track
RAMPS = (25.3, 1.3)                                                         # field where the ramp meets the bridge to the deck; the ramp comes from smaller fields


def concourse(k):
    """Building under the stands, the public ring on its roof, plaza, ramps."""
    j = np.arange(0, N + 1, 1 if k.lod < 2 else 2)
    o, i = at(j, D1), at(j, D0)
    surface(k, line3(i, DECK), line3(o, DECK), "deck", up=True)
    surface(k, line3(i, DECK - 0.9), line3(o, DECK - 0.9), "under", up=False)
    surface(k, line3(o, DECK - 0.9), line3(o, DECK), "white", out=True)
    surface(k, line3(i, 11.0), line3(i, DECK), "concrete", out=False)
    w = at(j, 0.5)
    if k.lod == 2:
        surface(k, line3(w, 0), line3(w, DECK - 0.9), "screen", out=True)
        surface(k, line3(w, -0.05), line3(at(j, 1.02), -0.05), "concrete", up=True)
        return
    for a in range(N):
        e = np.array([a, a + 1])
        W = at(e, 0.5)
        gate = a in GATES
        if not gate:
            surface(k, line3(W, 0.0), line3(W, 4.0), "glass" if a % 3 else "concrete", out=True)
        surface(k, line3(W, 4.0), line3(W, DECK - 0.9), "screen", out=True, both=gate)
        if gate and k.lod == 0:
            surface(k, line3(W, 4.0), line3(at(e, 0.40), 4.0), "under", up=False)
            surface(k, line3(at(e, 0.40), 4.0), line3(at(e, 0.40), 12.5), "concrete", out=True, both=True)
    fine = np.arange(0, 2 * N + 1) / 2 if k.lod == 0 else j
    surface(k, line3(at(fine, 0.45), 0.0), line3(at(fine, 1.04), 0.0), "concrete", up=True)
    if k.lod:
        return
    with k.use("concrete"):                                               # columns under the edge of the ring
        for a in range(N):
            k.cylinder(0.45, DECK - 0.9, *at(a, 0.7), 0, n=8, top=False)
    for t in (D0 + 0.004, D1 - 0.004):                                     # clean kerb and railing
        for a in range(0, N, 6):
            if t > 0.6 and any(a <= f < a + 6 for f in RAMPS):
                f = [f for f in RAMPS if a <= f < a + 6][0]
                parts = [np.linspace(a, f, 4), np.linspace(f + 0.36, a + 6, 7)]
            else:
                parts = [np.linspace(a, a + 6, 7)]
            for p in parts:
                if p[-1] - p[0] > 0.05:
                    g.rail(k, [tuple(q) for q in at(p, t)], DECK, 1.1, lace="rail", top="white", post=4.0, w=0.09)
    for f in RAMPS:
        ramp(k, f)


def ramp(k, f):
    """Ramp of 4.6 m outside the truss, from the square up to the ring; at its top a bridge goes in between two struts."""
    m = 17
    i = np.linspace(f - 9.2, f + 0.36, m)
    A = at(i, 1.05)
    d = A / np.linalg.norm(A, axis=1)[:, None]
    B = A + d * 4.6
    z = np.concatenate([np.linspace(0.0, DECK, m - 1), [DECK]])
    P, Q = line3(A, z), line3(B, z)
    surface(k, P, Q, "deck", up=True)
    surface(k, P - (0, 0, 0.6), Q - (0, 0, 0.6), "under", up=False)
    surface(k, Q - (0, 0, 0.6), Q + (0, 0, 0.35), "white", out=True)
    surface(k, P - (0, 0, 0.6), P + (0, 0, 0.0), "white", out=False)
    g.rail(k, [tuple(q - (*(v * 0.1), 0)) for q, v in zip(Q, d)], 0.0, 1.05, lace="rail", top="white", post=4.0, w=0.09)
    g.rail(k, [tuple(q + (*(v * 0.1), 0)) for q, v in zip(P[:-1], d)], 0.0, 1.05, lace="rail", top="white", post=4.0, w=0.09)
    e = np.array([f, f + 0.36])
    a, b = at(e, D1 - 0.01), at(e, 1.05)
    surface(k, line3(a, DECK), line3(b, DECK), "deck", up=True)
    surface(k, line3(a, DECK - 0.6), line3(b, DECK - 0.6), "under", up=False)
    for n in range(2):
        g.rail(k, [(*a[n], DECK), (*b[n], DECK)], 0.0, 1.05, lace="rail", top="white", post=3.0, w=0.09)
        with k.use("white"):
            k.beam((*a[n], DECK - 0.3), (*b[n], DECK - 0.3), 0.14, 0.6)
    with k.use("white"):
        for n in range(3, m, 2):
            c = (A[n] + B[n]) / 2
            k.cylinder(0.32, z[n] - 0.6, *c, 0, n=8, top=False)


def build(k):
    materials(k)
    truss(k); roof(k); bowl(k); concourse(k)
    for i in range(0, N, 4):
        x, y = at(i + 0.5, 0.66)
        k.flood(x, y, 0.8, 40)


def main():
    e, n, front, ground = g.ground_of("athletics_centre")
    full = Polygon(at(np.arange(N), 1.0)).buffer(9.0).simplify(0.6)
    cut = [tuple(p) for p in at(np.arange(N), 1.035)]
    edge = shapely.geometry.polygon.orient(full).exterior.coords[:-1]
    pads = [(list(edge), -0.01)] + Ground(e, n, front, ground).apron(edge, -0.01, 27, step=14, closed=True, least=0.4)          # the park falls by up to 5 m towards the Danube
    g.export("athletics_centre", build, e=e, n=n, front=front, ground=ground, replaces=["r17534030"], solid_level=0, rays=(48, 32, 24), cut=[cut], pads=pads,
             info={"name": "National Athletics Centre", "year": 2023, "architect": "Marcel Ferencz"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
