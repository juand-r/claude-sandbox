"""The four roofs of Kálvin tér (reconstruction of the square, 2011): a long glass roof on steel ribs over the tram stop, and three round glass shells over the ways down to the underground.

Looked at: "Budapest, the Kálvin tér.jpg", Dguendel, 27 October 2024, CC BY 4.0, for looking only.  The camera was found from the place written in the file, from the Reformed church (its model) and from the
height of the handrail; then sight lines were cut with the middle line of the long roof.  Plans: outlines of the map for the three shells (w409239588, w409239589, w409239592), the state aerial photograph of 2016 for the long roof.
Known: rim of the long roof 4.4 m high at the north end and 3.9 m at the south end, hump 4.9 m near the north end, ribs that grow in pairs out of feet in the middle, glass parapets with a steel rail on a kerb of pale stone.
Guessed: the number of ribs, the height of the round shells (only an edge of one is in the photograph), and everything below the pavement: the game has no underground, so a dark floor with the edges of steps lies in the opening.
Local frame: x east, y north, z = 0 is the pavement of the square (104.45 m).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402

E, N, GROUND = 1618.0, -945.0, 104.45
HEAD, TAIL = np.array([1608.4, -917.4]), np.array([1596.0, -943.9])      # ends of the long roof
HALF, LONG = 2.0, float(math.dist(HEAD, TAIL))                          # half its width; its length
STAIR = (4.2, 14.6)                                                     # the opening of the stairs, metres from the north end
SHELLS = {                                                              # outlines of the map, east and south, without the notch at the way in; the two points beside the notch come last
    "w409239588": [(1628.8, 970.8), (1625.6, 970.5), (1622.6, 968.8), (1620.5, 966.8), (1619.5, 964.0), (1620.1, 960.7), (1622.0, 958.0), (1625.0, 956.8), (1628.3, 956.9), (1630.4, 958.3), (1632.2, 960.3), (1633.3, 963.1), (1633.7, 966.4)],
    "w409239589": [(1609.2, 988.2), (1606.8, 987.8), (1604.6, 986.6), (1602.4, 984.6), (1601.2, 981.5), (1601.3, 978.5), (1602.0, 977.0), (1604.9, 975.1), (1606.3, 975.0), (1608.8, 975.5), (1611.5, 977.4), (1613.3, 980.2), (1613.7, 982.8), (1613.1, 985.4)],
    "w409239592": [(1670.6, 913.1), (1668.4, 913.0), (1666.3, 912.4), (1664.5, 911.3), (1663.0, 909.7), (1662.1, 907.7), (1661.7, 905.6), (1661.8, 903.4), (1663.5, 901.8), (1665.3, 901.7), (1667.1, 901.9), (1668.8, 902.4), (1670.3, 903.3), (1671.6, 904.5), (1672.7, 906.0), (1673.4, 907.6), (1673.8, 909.4)],
}
RIM, CROWN = 3.7, 4.9                                                   # round shells: edge and middle
KERB, RAIL = 0.35, 1.35


def materials(k):
    k.material("steel", "#3f4443", rough=0.5, metal=0.4, vary=0.06)
    k.material("glass", "#4d5a57", rough=0.15, metal=0.2, vary=0.06, lit=0.9)
    k.material("under", "#8e9c97", rough=0.5, vary=0.05)                 # the sky through the glass, seen from below
    k.material("pane", "#9db5ab", rough=0.1, vary=0.04)
    k.material("rail", "#9a9f9e", rough=0.35, metal=0.7)
    k.material("kerb", "#bdb6a6", pattern="ashlar", size=(1.2, 0.5), line=0.008, vary=0.1)
    k.material("deep", "#1d1f1f", rough=0.9)
    k.material("tread", "#77736a", rough=0.8)
    k.material("sign", "#2b5fa8", kind="light", lit=0.7)


def rim_z(t):
    """Height of the edge of the long roof, t metres from its north end."""
    return 4.45 - 0.55 * max(0.0, t - 8) / (LONG - 8) - 0.45 * max(0.0, 1 - t / 3.5) ** 2


def half(t):
    """Half its width: both ends are round."""
    e = min(t, LONG - t)
    return HALF * math.sqrt(max(0.0, 1 - max(0.0, 1 - e / 3.4) ** 2))


def rise(t):
    """How far the middle stands over the edge: a hump at the north end."""
    return 0.3 + 0.32 * math.exp(-((t - 4.5) / 4.0) ** 2)


def long_roof(k):
    n, m = (46, 8) if k.lod == 0 else (20, 4) if k.lod == 1 else (8, 2)
    ts = [LONG * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    grid = np.array([[(u * half(t), t, rim_z(t) + rise(t) * (1 - u * u) * half(t) / HALF) for u in np.linspace(-1, 1, m + 1)] for t in ts])
    for name, dz, up in (("glass", 0.05, True), ("under", -0.03, False)):
        v, f = (grid + [0, 0, dz]).reshape(-1, 3), []
        for i in range(n):
            for j in range(m):
                a, b, c, d = i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j
                f += [(a, b, c), (a, c, d)] if up else [(a, c, b), (a, d, c)]
        with k.use(name):
            k.mesh(v, np.array(f))
    with k.use("steel"):
        edge = [tuple(p) for p in grid[:, 0]] + [tuple(p) for p in grid[::-1, -1]]
        k.tube([*edge[: n + 1], *edge[n + 2: -1], edge[0]], 0.09, n=5 if k.lod == 0 else 3)
        if k.lod < 2:
            step = 0.75 if k.lod == 0 else 2.25
            for i in range(1, int(LONG / step)):
                t = i * step
                if half(t) > 0.6:
                    k.tube([(u * half(t), t, rim_z(t) + rise(t) * (1 - u * u) * half(t) / HALF - 0.1) for u in np.linspace(-0.98, 0.98, 7 if k.lod == 0 else 3)], 0.05, n=4)
        # ribs: pairs out of one foot in the middle line, and beside the stairs one on each side
        feet = [STAIR[0]] + [t for t in np.arange(16.6, LONG - 1.0, 2.6)]
        for t in feet:
            for side in (-1, 1):
                w = half(t) * 0.94
                k.tube([(side * (0.1 + (w - 0.1) * (1 - math.cos(a)) ** 1.0), t, 0.05 + (rim_z(t) - 0.1) * math.sin(a)) for a in np.linspace(0, math.pi / 2, (9, 5, 3)[k.lod])], 0.085, n=(6, 4, 3)[k.lod])
            k.box(0.5, 0.42, 0.3, 0, t, 0)
        for t in np.arange(6.6, 14.4, 2.6):
            for side in (-1, 1):
                w = half(t) * 0.94
                k.tube([(side * (1.6 + (w - 1.6) * a ** 2.2), t + 0.25 * math.sin(a * 2.2), KERB + (rim_z(t) - KERB - 0.05) * a) for a in np.linspace(0, 1, (7, 4, 2)[k.lod])], 0.085, n=(6, 4, 3)[k.lod])
    t0, t1 = STAIR
    opening(k, [(-1.6, t1), (-1.6, t0), (1.6, t0), (1.6, t1)], (0, t1), (0, -1))


def opening(k, path, top, down):
    """A way down: kerb and glass parapet along `path` (open where one goes in), dark floor with the edges of steps, which fall from `top` in the direction `down`."""
    with k.use("kerb"):
        line = LineString(path)
        k.prism(line.buffer(0.17, cap_style="flat", join_style="mitre"), -0.3, KERB)
    with k.use("deep"):
        k.flat(Polygon(path), 0.135)
    if k.lod == 2:
        return
    with k.use("tread"):
        floor, d, a = Polygon(path), np.array(down, float), np.array(top, float)
        side = np.array([-d[1], d[0]])
        for i in range(24):
            o = a + d * (0.15 + 0.34 * i)
            cut = LineString([o - side * 20, o + side * 20]).intersection(floor.buffer(-0.25))
            if cut.is_empty or cut.geom_type != "LineString" or cut.length < 0.6:
                continue
            p, q = (np.array(c) for c in cut.coords)
            w = d * (0.2 - 0.0065 * i)                                   # steps further down look narrower
            k.face([[*p, 0.15], [*q, 0.15], [*(q + w), 0.15], [*(p + w), 0.15]][:: 1 if (q - p)[0] * w[1] - (q - p)[1] * w[0] > 0 else -1])
    with k.use("pane"):
        for p, q in zip(path, path[1:]):
            L = math.dist(p, q)
            for i in range(m := max(1, round(L / 1.3))):
                a, b = (np.array(p) + (np.array(q) - np.array(p)) * (i + g) / m for g in (0.04, 0.96))
                k.beam((*a, KERB + 0.47), (*b, KERB + 0.47), 0.025, 0.72)
    with k.use("rail"):
        k.tube([(*p, RAIL) for p in path], 0.035, n=5 if k.lod == 0 else 3)
        for p, q in zip(path, path[1:]):
            L = math.dist(p, q)
            for i in range((m := max(1, round(L / 1.3))) + 1):
                a = np.array(p) + (np.array(q) - np.array(p)) * i / m
                k.box(0.05, 0.05, RAIL - KERB, *a, KERB)


def shell(k, points):
    P = np.array([(x - E, -z - N) for x, z in points])
    c = Polygon(P).centroid.coords[0]
    c = np.array(c)
    gate = (P[0] + P[-1]) / 2
    out = (gate - c) / np.linalg.norm(gate - c)                          # where one goes in
    if k.lod < 2:                                                        # more points on the rim
        line = LineString(P)
        P = np.array([line.interpolate(g, normalized=True).coords[0] for g in np.linspace(0, 1, 37 if k.lod == 0 else 19)])
    R = c + (P - c) * 0.93
    n, m = len(R), (6, 3, 2)[k.lod]
    z = lambda g: RIM + (CROWN - RIM) * (1 - g * g)
    ring = [[(*(c + (p - c) * g), z(g)) for p in R] for g in np.linspace(1, 0, m + 1)[:-1]]
    for name, dz, up in (("glass", 0.05, True), ("under", -0.03, False)):
        v = np.array([p for r in ring for p in r] + [(*c, CROWN)]) + [0, 0, dz]
        f = []
        for i in range(m):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                if i < m - 1:
                    f += [(a, b, b + n), (a, b + n, a + n)]
                else:
                    f.append((a, b, len(v) - 1))
        f = np.array(f)
        q = v[f[0]]
        if (np.cross(q[1] - q[0], q[2] - q[0])[2] > 0) != up:
            f = f[:, ::-1]
        with k.use(name):
            k.mesh(v, f)
    with k.use("steel"):
        k.tube([*ring[0], ring[0][0]], 0.1, n=5 if k.lod == 0 else 3)
        if k.lod < 2:
            flat = Polygon(R)                                            # bars of the glass: lines parallel to the way in, and across
            for d, step in ((out, 1.15), (np.array([-out[1], out[0]]), 2.6)):
                side = np.array([-d[1], d[0]])
                for i in range(-7, 8):
                    cut = LineString([c + side * i * step - d * 20, c + side * i * step + d * 20]).intersection(flat)
                    if cut.is_empty or cut.geom_type != "LineString" or cut.length < 1.5:
                        continue
                    p, q = (np.array(a) for a in cut.coords)
                    pts = [p + (q - p) * g for g in np.linspace(0, 1, 9 if k.lod == 0 else 4)]
                    reach = lambda a: float(np.linalg.norm(a - c) / max(0.1, LineString([c, c + (a - c) / max(1e-6, np.linalg.norm(a - c)) * 30]).intersection(flat).length))
                    k.tube([(*a, z(min(1.0, reach(a))) - 0.08) for a in pts], 0.045, n=4 if k.lod == 0 else 3)
        count = 11
        for i in range(count):                                           # ribs that lean out to the rim
            p = R[round((n - 1) * i / (count - 1))]
            foot = c + (p - c) * 0.72
            k.tube([(*(foot + (p - foot) * g ** 2.2 * 0.97), 0.05 + (RIM - 0.05) * g) for g in np.linspace(0, 1, (7, 4, 2)[k.lod])], 0.08, n=(6, 4, 3)[k.lod])
    inner = [tuple(c + (p - c) * 0.72) for p in (R if k.lod == 0 else R[::2])]
    opening(k, inner, tuple((np.array(inner[0]) + np.array(inner[-1])) / 2), tuple(-out))
    if k.lod < 2:                                                        # the blue sign of the underground beside the way in
        with k.at(*(P[0] + out * 0.6), 0, yaw=math.degrees(math.atan2(out[1], out[0])) + 90):
            with k.use("steel"):
                k.cylinder(0.05, 2.5, n=8)
            with k.use("sign"):
                k.box(0.62, 0.1, 0.62, 0, 0, 2.5, bottom=True)


def build(k):
    materials(k)
    u = (TAIL - HEAD) / LONG
    with k.at(HEAD[0] - E, HEAD[1] - N, 0, yaw=math.degrees(math.atan2(u[1], u[0])) - 90):      # y along the roof from north to south
        long_roof(k)
    for points in SHELLS.values():
        shell(k, points)


if __name__ == "__main__":
    info = {"name": "Kálvin tér, üvegtetők", "name_en": "Glass roofs of Kalvin ter", "year": 2011}
    if sys.argv[1:2] == ["preview"]:
        from kit import kit
        views = eval(sys.argv[3]) if len(sys.argv) > 3 else None
        kit.preview(build, sys.argv[2], views=views)
    else:
        s.export("kalvin_roofs", build, rays=(64, 40, 24), e=E, n=N, front=180.0, ground=GROUND, replaces=list(SHELLS), info=info)
