"""Chairlift from Zugliget to the Janos hill, 1970: two stations, masts, ropes, and one chair as a model of its own.              run: python landmarks/chairlift.py

Frame of docs/landmarks.md: x along the line uphill (west), z = 0 at 332.0 m above the sea.
Looked up: ends of the line (map), length 1040 m, difference in height 262 m (Wikipedia), outlines of the stations (map). The ground under the line is the terrain model of the city.
From photographs 01 to 10: green masts like a T with two arms, wheels in rows under the rope, two-seat chairs on bent hangers, stations with flat roofs and high white edges, a light tower with two
lamps, a tall light block and a chimney behind the lower station, two storeys with corrugated walls at the upper one.
Guessed: number and places of the masts (17, about 60 m apart, moved where the rope would touch the ground), height of the rope over the ground (6 to 13 m), distance between the ropes (5.2 m).

The ropes are given in the info as "cable": two lines of [east, north, metres above the sea], both from the lower to the upper station; the first is
taken for the side that goes up. The model chairlift_chair has its grip on the rope at its origin and looks to its front (-y), the way it moves. The game (web/src/world/landmarks.js, Ropeway) moves the chairs; this model has none.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import rect  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_14 import place  # noqa: E402

PLACE = place("chairlift")
site = Site(PLACE["e"], PLACE["n"], PLACE["front"])
BASE = PLACE["ground"]
A, B = np.array([-521.3, -44.1]), np.array([521.4, 43.0])              # the two stations, wheels of the rope
LENGTH = float(np.hypot(*(B - A)))
YAW = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
GAUGE = 2.6                                                          # each rope from the middle of the line
MASTS = 17
CLEAR = 6.5                                                          # least height of the rope over the ground
STATION_ROPE = 3.05                                                  # height of the rope over the platform at both ends: the seat of a chair is then 0.6 m above it
PLATFORM = [(-532.5, -56.5), (-507.0, -55.0), (-506.0, -35.0), (-533.0, -33.5)]     # the ground at the lower station is levelled here: the hall stands in the slope
SAG = 0.9


def ground(s, y=0.0):
    """Terrain above z = 0 at s metres along the line, y metres to its left."""
    p = A + (B - A) * (np.asarray(s, float)[..., None] / LENGTH) + np.array([-(B - A)[1], (B - A)[0]]) / LENGTH * y
    return site.altitude() + np.asarray(site.ground(p[..., 0], p[..., 1])) - BASE


def rope():
    """Places of the masts along the line and the heights of the rope there: the rope stays CLEAR metres above the ground and never bends down more than masts can hold."""
    s = np.concatenate([[0.0], np.linspace(22.0, LENGTH - 22.0, MASTS), [LENGTH]])
    g = ground(s)
    h = g + np.concatenate([[STATION_ROPE], np.full(MASTS, 9.0), [STATION_ROPE]])
    h[1], h[-2] = g[1] + 5.4, g[-2] + 5.4
    t = np.linspace(0, LENGTH, 600)
    low = ground(t)
    for _ in range(60):
        short = np.interp(t, s, h) - SAG - low - CLEAR
        short[(t < 45) | (t > LENGTH - 45)] = 1.0
        if short.min() >= 0:
            break
        i = int(short.argmin())
        j = int(np.searchsorted(s, t[i]))
        for q in (j - 1, j):
            if 1 < q < len(s) - 2:
                h[q] += 0.5 * max(0.3, -short[i])
    return s, g, h


def materials(k):
    k.material("green", "#6b8a6d", vary=0.12, rough=0.6)
    k.material("wheel", "#33363a", rough=0.6, metal=0.4)
    k.material("rope", "#3d4043", rough=0.5, metal=0.6)
    k.material("white", "#b9b8b2", pattern="planks", size=(0.5, 3.0), line=0.01, color2="#96958f", vary=0.08, rough=0.85)
    k.material("plaster", "#aeaca4", vary=0.1, rough=0.92)
    k.material("cream", "#b0a47f", vary=0.08, rough=0.92)
    k.material("brick", "#7d7163", pattern="brick", size=(0.29, 0.077), line=0.012, color2="#6a6156", vary=0.3, rough=0.92)
    k.material("cladding", "#83888b", pattern="corrugated", size=(0.3, 1.0), color2="#62686b", vary=0.08, rough=0.6, metal=0.2)
    k.material("roof", "#7a6a67", vary=0.18, rough=0.96)
    k.material("glass", "#262d33", rough=0.1, kind="window", pattern="panes", size=(1.2, 2.4), color2="#4a4e50", line=0.06, lit=0.4)
    k.material("dark", "#2c2e30", rough=0.9)
    k.material("concrete", "#918e86", vary=0.14, rough=0.94)
    k.material("sign", "#2d5a47", rough=0.6)
    k.material("letters", "#c9c9c4", rough=0.7)
    k.material("glow", "#fff0d0", kind="light", lit=1.2)


def mast(k, h, slope):
    """T-shaped mast of height h (rope) with two arms and a row of wheels on each; x runs uphill, slope = rise of the rope."""
    with k.use("concrete"):
        k.box(1.5, 1.5, 1.7, 0, 0, -1.3)
    top = h - 0.55
    if k.lod == 2:                                                     # thick enough for the coarse level, which drops everything below 1.1 m
        with k.use("green"):
            k.box(1.15, 1.15, top + 1.3, 0, 0, -1.3)
            k.box(1.15, 2 * GAUGE, 1.15, 0, 0, top - 0.6, bottom=True)
        return
    with k.use("green"):
        k.frustum([(-0.36, -0.36), (0.36, -0.36), (0.36, 0.36), (-0.36, 0.36)], top - 0.4, 0.62, 0.4)
        for s in (-1, 1):                                             # arms, deeper at the mast
            P = [(0, -0.75), (s * GAUGE, -0.22), (s * GAUGE, 0.0), (0, 0.12)]
            with k.at(0, 0, top, yaw=90), k.at(0, -0.17):
                k.plate(Polygon(P).buffer(0), 0.34)
        if k.lod == 0:
            k.beam((0, 0, top), (0, 0, top + 1.3), 0.07)
            for z in np.arange(1.8, top - 1.0, 0.42):                  # ladder
                with k.nocollide():
                    k.box(0.05, 0.42, 0.04, -0.5, 0, z)
            for y in (-0.21, 0.21):
                k.beam((-0.5, y, 1.6), (-0.42, y, top - 0.6), 0.04)
    n = 4
    for s in (-1, 1):
        with k.use("green"):
            k.beam((-1.15, s * GAUGE, h - 0.42 - 1.15 * slope), (1.15, s * GAUGE, h - 0.42 + 1.15 * slope), 0.12)
        for i in range(n if k.lod == 0 else 0):
            x = (i - (n - 1) / 2) * 0.62
            with k.at(x, s * GAUGE + 0.05, h - 0.24 + x * slope, pitch=90), k.use("wheel"):
                k.cylinder(0.2, 0.1, n=8)
                k.lathe([(0.0, 0.0), (0.2, 0.0)][::-1], 8)
        if k.lod == 0:                                                # catwalk beside the wheels
            with k.use("green"), k.nocollide():
                k.beam((-1.0, s * (GAUGE - 0.45), h - 0.75), (1.0, s * (GAUGE - 0.45), h - 0.75), 0.22, 0.04)


def line(k):
    s, g, h = rope()
    for i in range(1, len(s) - 1):
        slope = (h[i + 1] - h[i - 1]) / (s[i + 1] - s[i - 1])
        with k.at(s[i], 0, g[i]):
            mast(k, h[i] - g[i], slope)
    with k.use("rope"), k.nocollide():
        for y in (-GAUGE, GAUGE):
            for a, b, za, zb in zip(s[:-1], s[1:], h[:-1], h[1:]):
                sag = SAG * ((b - a) / 60.0) ** 2
                k.cable((a, y, za), (b, y, zb), sag, 0.03 if k.lod == 0 else 0.05, n=6, seg=3)


def bullwheel(k, z, inward):
    """Big wheel at the end of the line on its frame."""
    with k.use("green"):
        k.lathe([(GAUGE - 0.28, z - 0.12), (GAUGE, z - 0.08), (GAUGE, z + 0.08), (GAUGE - 0.28, z + 0.12)], (24, 12, 6)[k.lod])
        k.lathe([(GAUGE - 0.28, z + 0.12), (GAUGE - 0.28, z - 0.12)], (24, 12, 6)[k.lod])
        for i in range(6 if k.lod < 2 else 0):
            a = math.pi / 3 * i
            k.beam((0, 0, z), ((GAUGE - 0.2) * math.cos(a), (GAUGE - 0.2) * math.sin(a), z), 0.12)
        k.box(0.7, 0.7, z + 0.9, 0, 0, -0.4)


def ring_wall(k, poly, z0, z1, mat, holes=lambda i, L: [], frame=None):
    p = shapely.geometry.polygon.orient(Polygon(poly))
    c = list(p.exterior.coords)
    for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
        with k.along(a, b) as L, k.use(mat):
            k.wall(L, z1 - z0, holes(i, L), 0.2, z=z0)


def flat_roof(k, poly, z, h, over):
    """Slab with a high white edge."""
    p = shapely.geometry.polygon.orient(Polygon(poly)).buffer(over, join_style="mitre")
    with k.use("white"):
        k.prism(p, z, z + h, top=False, bottom=True)
    inside = p.buffer(-0.2, join_style="mitre")
    with k.use("roof"):
        k.flat(p if k.lod else inside, z + h - (0.0 if k.lod else 0.2))
    if k.lod == 0:
        with k.use("white"):
            k.flat(Polygon(p.exterior, [inside.exterior]), z + h)
            c = list(inside.exterior.coords)[::-1]
            for a, b in zip(c[:-1], c[1:]):
                with k.along(a, b) as L:
                    k.wall(L, 0.22, z=z + h - 0.21)


def stations(k):
    """Both station houses in the frame of the map outlines."""
    lower = [(-517.1, -52.5), (-518.5, -37.1), (-531.5, -32.2), (-550.2, -34.1), (-547.8, -61.1), (-527.5, -59.6), (-527.9, -53.5)]
    upper = [(544.6, 34.7), (543.1, 57.9), (523.5, 56.6), (524.0, 49.9), (515.0, 49.3), (516.1, 32.8)]
    z = float(ground(0.0))
    with k.at(0, 0, z):                                                # lower station: hall with an open front to the line
        hall = [(-517.0, -53.4), (-518.6, -36.0), (-532.0, -35.0), (-530.6, -54.4)]
        c = list(shapely.geometry.polygon.orient(Polygon(hall)).exterior.coords)
        front = int(np.argmax([a[0] + b[0] for a, b in zip(c[:-1], c[1:])]))     # the side towards the line
        rest = Polygon(lower).difference(Polygon(hall).buffer(0.01))
        for p in shapely.get_parts(rest):
            if p.area > 8:
                p = p.simplify(0.2)
                ring_wall(k, p, -1.5, 2.9, "brick", lambda i, L: [rect((j + 0.5) * L / max(1, int(L // 3)), 0.9, 1.7, 1.4) for j in range(int(L // 3))])
                flat_roof(k, p, 2.9, 0.65, 0.5)
        ring_wall(k, hall, -1.5, 4.3, "plaster", lambda i, L: [rect(L / 2, 0.02, L - 1.6, 3.8, "open")] if i == front else [])
        inner = shapely.geometry.polygon.orient(Polygon(hall)).buffer(-0.21, join_style="mitre")
        c = list(inner.exterior.coords)
        for i, (a, b) in enumerate(zip(c[:-1], c[1:])):                 # inside of the open hall
            if (a[0] + b[0]) / 2 < -518.5:
                with k.along(b, a) as L, k.use("plaster"):
                    k.wall(L, 4.3)
        with k.use("concrete"):
            k.flat(hall, 0.04)
        with k.use("white"):
            k.flat(inner, 4.25, up=False)
        flat_roof(k, hall, 4.3, 1.1, 1.6)
        with k.use("cream"):
            k.box(5.4, 6.0, 6.5, -538.5, -46.0, 3.2)
        with k.use("plaster"):
            k.box(1.5, 1.5, 13.0, -545.0, -57.0, -1.0)
        with k.at(-516.1, -44.2, 0, yaw=YAW + 90):                    # name over the opening
            with k.use("sign"):
                k.box(4.4, 0.08, 0.8, 0, 0.0, 4.45, bottom=True)
            with k.use("letters"):
                sign(k, "ZUGLIGET", 0.42, 0.02, 0, 4.63, -0.045)
        k.lamp(-515.5, -44.0, 4.0, 14)
    z = float(ground(LENGTH))
    with k.at(0, 0, z):                                                # upper station: open below, corrugated storey above
        tower = [(516.0, 32.7), (529.0, 33.5), (528.0, 50.1), (514.9, 49.3)]
        rest = Polygon(upper).difference(Polygon(tower).buffer(0.01))
        for p in shapely.get_parts(rest):
            if p.area > 8:
                p = p.simplify(0.2)
                ring_wall(k, p, -2.5, 3.0, "brick", lambda i, L: [rect((j + 0.5) * L / max(1, int(L // 2.6)), 0.5, 1.9, 2.1) for j in range(int(L // 2.6))])
                flat_roof(k, p, 3.0, 0.8, 0.9)
        c = Polygon(tower).centroid
        with k.use("dark"):
            k.prism(box(525.2, 35.5, 527.6, 48.0), -2.5, 3.2, top=False)
        with k.use("plaster"):
            for x, y in tower:                                       # leaning pillars
                d = np.array([c.x - x, c.y - y]) / math.hypot(c.x - x, c.y - y)
                k.beam((x + d[0] * 1.6, y + d[1] * 1.6, -2.0), (x + d[0] * 0.7, y + d[1] * 0.7, 3.2), 0.8, 0.6)
        flat_roof(k, tower, 3.1, 1.0, 1.0)
        ring_wall(k, tower, 4.0, 6.8, "cladding", lambda i, L: [rect(L * 0.5, 4.6, 2.6, 1.7), rect(L * 0.2, 4.6, 1.4, 1.7)])
        flat_roof(k, tower, 6.8, 1.15, 1.5)
        with k.at(514.0, 41.0, 0, yaw=YAW - 90):
            with k.use("sign"):
                k.box(3.6, 0.08, 0.6, 0, 0.0, 3.28, bottom=True)
            with k.use("letters"):
                sign(k, "JÁNOS-HEGY", 0.3, 0.02, 0, 3.42, -0.045)
        k.lamp(513.5, 41.0, 3.0, 12)


def lights(k):
    for s, y in ((26.0, 4.4), (LENGTH - 24.0, 4.4)):
        g = float(ground(s, y))
        with k.use("green"):
            k.lathe([(0.1, g - 0.5), (0.07, g + 7.5)], 6 if k.lod == 0 else 3, s, y)
            k.beam((s, y - 0.8, g + 7.4), (s, y + 0.8, g + 7.4), 0.07)
        with k.use("glow"):
            for d in (-0.8, 0.8):
                k.box(0.4, 0.3, 0.12, s, y + d, g + 7.3, bottom=True)
        k.lamp(s, y, g + 7.0, 26)


def build(k):
    materials(k)
    stations(k)
    with k.at(*A, yaw=YAW):
        line(k)
        lights(k)
        for s, d in ((0.0, 1), (LENGTH, -1)):
            with k.at(s, 0, float(ground(s))):
                bullwheel(k, STATION_ROPE, d)


def chair(k):
    """Two-seat chair on its bent hanger: the grip on the rope is the origin, the seat looks towards -y (the way it moves), 2.6 m below."""
    k.min = 0.0                                                        # the kit would drop everything below 0.8 m at the coarse levels
    materials(k)
    n = 8 if k.lod == 0 else 4
    with k.use("green"):
        k.box(0.14, 0.42, 0.16, 0, 0, -0.1, bottom=True)                 # grip
        hanger = [(0, 0, -0.05), (0.34, 0, -0.12), (0.52, 0, -0.42), (0.5, 0.05, -0.85), (0.16, 0.12, -1.1), (0, 0.16, -1.35)]
        k.tube(hanger if k.lod == 0 else hanger[::2] + hanger[-1:], 0.032 if k.lod < 2 else 0.05, n if k.lod < 2 else 3)
        k.tube([(-0.62, 0.2, -1.36), (0.62, 0.2, -1.36)], 0.026, n if k.lod < 2 else 3)
        for s in (-1, 1):                                             # side frames with arm rests
            side = [(s * 0.62, 0.2, -1.36), (s * 0.63, 0.28, -2.0), (s * 0.63, 0.18, -2.42), (s * 0.63, -0.34, -2.42), (s * 0.63, -0.4, -2.12), (s * 0.63, 0.2, -2.08)]
            k.tube(side if k.lod == 0 else side[:4], 0.022 if k.lod < 2 else 0.04, 6 if k.lod == 0 else 3)
        if k.lod < 2:
            k.tube([(-0.6, -0.42, -2.1), (0.6, -0.42, -2.1)], 0.018, 5)         # bar in front of the lap, foot rest
            for s in (-1, 1):
                k.tube([(s * 0.6, -0.34, -2.42), (s * 0.55, -0.5, -2.85)], 0.016, 4)
            k.tube([(-0.55, -0.5, -2.85), (0.55, -0.5, -2.85)], 0.018, 5)
    with k.use("dark"):                                               # slats of seat and back
        m = {0: 5, 1: 2, 2: 1}[k.lod]
        for i in range(m):
            w = 0.5 / m
            k.box(1.22, w * 0.82, 0.035, 0, -0.3 + (i + 0.5) * w, -2.4, bottom=True)
        for i in range(m):
            w = 0.42 / m
            z = -2.3 + (i + 0.5) * w
            k.box(1.22, 0.035, w * 0.82, 0, 0.245 + 0.02 * math.sin(i), z - w * 0.41, bottom=True)


def cables():
    """Both ropes as [east, north, metres above the sea], from the lower to the upper station, a point about every 8 metres."""
    s, g, h = rope()
    out = []
    for y in (-GAUGE, GAUGE):
        pts = []
        for a, b, za, zb in zip(s[:-1], s[1:], h[:-1], h[1:]):
            n = max(2, round((b - a) / 8))
            for t in np.arange(n) / n:
                pts.append((a + (b - a) * t, y, za + (zb - za) * t - 4 * SAG * ((b - a) / 60.0) ** 2 * t * (1 - t)))
        pts.append((s[-1], y, h[-1]))
        d = (B - A) / LENGTH
        line = []
        for p, q, z in pts:
            x = A + d * p + np.array([-d[1], d[0]]) * q
            e, n_ = site.to_world(*x)
            line.append([round(float(e), 2), round(float(n_), 2), round(float(z + BASE), 2)])
        out.append(line)
    return out


def export_chair():
    """The chair at rest: on the rope that goes up, some 40 m above the lower station, looking uphill."""
    p, q = cables()[0][5:7]
    front = math.degrees(math.atan2(q[0] - p[0], q[1] - p[1])) % 360
    export("chairlift_chair", chair, e=p[0], n=p[1], front=front, ground=p[2], rays=(48, 24, 24), info={"name": "Chair of the Zugliget Chairlift", "part_of": "chairlift"})


if __name__ == "__main__":
    light_weight()
    export("chairlift", build, **PLACE, rays=(24, 16, 16), replaces=["w179310817", "w741762142"], pads=[(PLATFORM, round(float(ground(0.0)) - 0.12, 2))],
           info={"name": "Zugliget Chairlift", "local": "Zugligeti Libegő", "year": 1970, "cable": cables(), "gauge": 2 * GAUGE, "chair": "chairlift_chair", "speed": 1.2, "spacing": 16.0})
    export_chair()
