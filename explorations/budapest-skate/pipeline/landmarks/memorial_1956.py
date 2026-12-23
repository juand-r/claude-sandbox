"""Memorial of the 1956 Revolution, 2006; i-ypszilon group.

Plan: OpenStreetMap w272815302, a triangle with sides of 37 to 40 m and an angle of 56 degrees at the tip.
Published: 2006 square steel posts, polished and closed at the tip, rusty and farther and farther apart behind it.  Height 10.4 m at the tip from photograph 03.
Measured in photographs 01 and 02 (perspective of the 37 m long sides): polished steel to 8 m from the tip, dark posts to 12.5 m, rusty posts without gaps to about 23 m, then single posts;
the tops fall in a straight line to about 2 m; the paving in front of the tip is broken into floes that rise by about 1 m, with edges of pale rubble.
Guessed: places of the single posts; behind the first 13.5 m they stand far enough apart to skate between them (OpenStreetMap and the photographs give no positions); outlines of the floes.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402

E, N, FRONT = 3134.35, 1520.91, 232.3
site = Site(E, N, FRONT)
TIP, LEFT, RIGHT = np.array([-14.3, -20.6]), np.array([-19.4, 16.2]), np.array([16.7, 4.7])
HIGH, LENGTH = 10.4, 37.0                                       # height of the tip, length of a side
POLISHED, AGED, CLOSED, FRONT_ROW = 8.0, 12.5, 13.5, 23.0       # along a side: end of the steel, of the dark posts, of the solid block, of the closed front row
A, B = (LEFT - TIP) / np.linalg.norm(LEFT - TIP), (RIGHT - TIP) / np.linalg.norm(RIGHT - TIP)
POST = 0.22


def materials(k):
    k.material("steel", "#9fa4a9", rough=0.28, metal=0.95, pattern="planks", size=(0.22, 12.0), line=0.006, color2="#6d7276", vary=0.16)
    k.material("aged", "#5e5150", rough=0.7, metal=0.4, pattern="planks", size=(0.22, 12.0), line=0.010, color2="#38302f", vary=0.22)
    k.material("rust", "#5c3328", rough=0.9, metal=0.1, pattern="planks", size=(0.22, 12.0), line=0.010, color2="#35201a", vary=0.30)
    k.material("sett", "#8b8c90", rough=0.9, pattern="paving", size=(0.18, 0.12), line=0.014, vary=0.14, color2="#5f6063")
    k.material("broken", "#b3b1ab", rough=0.95, pattern="ashlar", size=(0.3, 0.14), line=0.02, vary=0.15, color2="#7d7b76")


def point(a, b):
    """Place inside the wedge: a and b are the lengths along its two sides."""
    return TIP + A * a + B * b


def turned(a, b):
    return a[0] * b[1] - a[1] * b[0]


def height(d):
    """Tops of the posts at the distance d from the tip, measured along a side."""
    return HIGH - (HIGH - 1.9) * np.clip(d / LENGTH, 0, 1) ** 0.94


def wall(k, side, d0, d1, mat, step, relief=0.0):
    """Closed row of posts along the left (0) or right (1) side with a stepped top; relief: how far single posts stand out of the row."""
    n = max(1, round((d1 - d0) / step)); q = np.random.default_rng(int(d0 * 10) + side); BACK = 0.35
    with k.use(mat):
        for i in range(n):
            a, b = d0 + (d1 - d0) * i / n, d0 + (d1 - d0) * (i + 1) / n; p, r = (point(b, 0), point(a, 0)) if side == 0 else (point(0, a), point(0, b))
            t = (r - p) / np.linalg.norm(r - p); inside = np.array([-t[1], t[0]]); e = -inside * (q.uniform(0, relief) if k.lod == 0 else 0); z = float(height((a + b) / 2)); g = float(min(site.ground(*p), site.ground(*r))) - 0.5
            p0, r0, p1, r1 = p + e, r + e, p + inside * BACK, r + inside * BACK
            corner = i == 0 and d0 == 0
            if corner:                                             # the post at the tip must not come out of the other side: a triangle
                p1, r1 = (p + inside * 0.4 * BACK, r) if side == 0 else (p, r + inside * 0.4 * BACK)
            k.face([[*p0, g], [*r0, g], [*r0, z], [*p0, z]]); k.face([[*v, z] for v in ((p0, r0, p1) if corner and side == 0 else (p0, r0, r1) if corner else (p0, r0, r1, p1))])
            low = g if a >= CLOSED else z - 0.9; k.face([[*r1, low], [*p1, low], [*p1, z], [*r1, z]])
            if k.lod == 0 and not corner:
                k.face([[*r0, g], [*r1, g], [*r1, z], [*r0, z]]); k.face([[*p1, g], [*p0, g], [*p0, z], [*p1, z]])


def closed(k):
    """Tip: closed walls and the stepped field of post tops behind them."""
    step = (0.25, 1.1, 4.6)[k.lod]
    for side in (0, 1):
        wall(k, side, 0, POLISHED, "steel", step * 1.6); wall(k, side, POLISHED, AGED, "aged", step, 0.05); wall(k, side, AGED, FRONT_ROW, "rust", step, 0.09)
    cell = (0.9, 2.25, 6.75)[k.lod]; n = round(CLOSED / cell); q = np.random.default_rng(56); z = {}
    for i in range(n):
        for j in range(n - i):
            z[i, j] = float(height((i + j + 1.0) * cell)) - (q.uniform(0.02, 0.24) if k.lod == 0 else 0.05)
    low = -0.5
    for (i, j), h in z.items():                                    # tops, and the steps between neighbours; the far edge falls to the ground
        half = i + j == n - 1; c = [point(i * cell, j * cell), point(i * cell, (j + 1) * cell), point((i + 1) * cell, (j + 1) * cell), point((i + 1) * cell, j * cell)]
        with k.use("steel" if (i + j) * cell < POLISHED - 1 else "aged" if (i + j) * cell < AGED - 1 else "rust"):
            k.face([[*p, h] for p in ((c[0], c[1], c[3]) if half else c)][::1 if turned(c[1] - c[0], c[2] - c[1]) > 0 else -1])
            if half:
                ends = [(c[1], c[3], low)]
            else:
                ends = [(c[1], c[2], z.get((i, j + 1), low)), (c[2], c[3], z.get((i + 1, j), low))]
            m = np.mean(c[:3] + c[3:], axis=0) if not half else np.mean([c[0], c[1], c[3]], axis=0)
            for a, b, other in ends:
                t = b - a; out = np.array([t[1], -t[0]]); a, b = (a, b) if out @ ((a + b) / 2 - m) > 0 else (b, a)
                lo, hi = min(h, other), max(h, other)
                if h > other:
                    k.face([[*a, lo], [*b, lo], [*b, hi], [*a, hi]])
                elif other > h:
                    k.face([[*b, lo], [*a, lo], [*a, hi], [*b, hi]])


def single(k):
    """Free posts: rows parallel to the closed front, farther and farther apart."""
    q = np.random.default_rng(1956); d = CLOSED + 0.35; row = 0; turn = math.degrees(math.atan2(A[1], A[0])) + 28
    while d < LENGTH - 0.4:
        gap = 0.62 + 1.30 * (d - CLOSED) / (LENGTH - CLOSED); n = max(2, round(0.94 * d / gap))
        for i in range(n + 1):
            if k.lod == 1 and (i + row) % 4 and 0 < i < n or k.lod == 2 or i in (0, n) and d < FRONT_ROW:
                continue
            t = (i + (0.5 if row % 2 else 0) * (0 < i < n)) / n; s = d + (q.uniform(-0.22, 0.22) * gap if 0 < i < n else 0); x, y = point(s * min(t, 1), s * (1 - min(t, 1)))
            h = float(height(s)) * q.uniform(0.86, 1.05); g = float(site.ground(x, y)); w = POST if k.lod == 0 else POST * 1.7
            with k.use("rust" if q.random() > 0.12 else "aged"), k.at(x, y, 0, yaw=turn):
                k.box(w, w, h + 0.3, z=g - 0.3)
        d += gap * 0.92; row += 1
    if k.lod == 2:                                                 # from far: one low field
        with k.use("rust"):
            for d0, d1 in ((CLOSED, 21), (21, 29), (29, LENGTH)):
                p = [point(d0, 0), point(0, d0), point(0, d1), point(d1, 0)]; k.prism([tuple(v) for v in p], -0.5, float(height((d0 + d1) / 2)) * 0.72)


def slabs(k):
    """Broken paving before the tip: floes that rise towards it, each tilted in its own way, with edges of rubble."""
    if k.lod == 2:
        return
    reach, gap = 10.8, 0.05; axis = -(A + B) / np.linalg.norm(A + B); q = np.random.default_rng(11); base = math.atan2(axis[1], axis[0])
    fan = Polygon([tuple(TIP + axis * 0.25)] + [tuple(TIP + reach * f * np.array([math.cos(base + math.radians(a)), math.sin(base + math.radians(a))])) for a, f in zip(range(-132, 133, 22), (0.80, 0.92, 1.0, 0.94, 1.04, 0.96, 1.05, 0.97, 1.03, 0.92, 1.0, 0.94, 0.82))])
    seeds = []
    while len(seeds) < 15:                                         # far enough from each other
        r, a = reach * math.sqrt(q.uniform(0.02, 1)), base + math.radians(q.uniform(-132, 132)); p = TIP + r * np.array([math.cos(a), math.sin(a)])
        if all(np.linalg.norm(p - o) > 2.5 for o in seeds):
            seeds.append(p)
    mound = lambda p: 1.0 * max(0.0, 1 - np.linalg.norm(p - TIP) / (reach * 0.95)) ** 1.1
    for cell in shapely.voronoi_polygons(shapely.MultiPoint([tuple(p) for p in seeds]), extend_to=fan).geoms:
        for part in shapely.get_parts(cell.intersection(fan).buffer(-gap / 2, join_style="mitre")):
            c = np.array(shapely.geometry.polygon.orient(part).exterior.coords)[:-1]; m = c.mean(axis=0); to = (TIP - m) / max(np.linalg.norm(TIP - m), 0.1)
            slope = to * q.uniform(0.04, 0.13) + np.array([-to[1], to[0]]) * q.uniform(-0.045, 0.045); lift = mound(m) + q.uniform(0.0, 0.16)
            z = [max(float(site.ground(*p)) + 0.13, float(site.ground(*p)) + 0.13 + lift + float(slope @ (p - m))) for p in c]
            with k.use("sett"):
                for i in range(1, len(c) - 1):
                    k.face([[*c[0], z[0]], [*c[i], z[i]], [*c[i + 1], z[i + 1]]])
            with k.use("broken"):
                for i in range(len(c)):
                    j = (i + 1) % len(c); k.face([[*c[i], z[i] - 0.75], [*c[j], z[j] - 0.75], [*c[j], z[j]], [*c[i], z[i]]])


def build(k):
    materials(k); closed(k); single(k); slabs(k)
    for side, n in ((A, (-A[1], A[0])), (B, (B[1], -B[0]))):       # floor lights along both sides
        for d in (2.0, 6.0, 10.5, 15.5, 21.0, 27.0):
            p = TIP + side * d + np.array(n) * 1.3; k.flood(float(p[0]), float(p[1]), float(site.ground(*p)) + 0.25, 14, (float(-n[0]), float(-n[1])))


if __name__ == "__main__":
    S.export("memorial_1956", build, e=E, n=N, front=FRONT, solid_level=0, refine=None, info={"name": "Az 1956-os forradalom emlékműve", "year": 2006})
