"""House of Music Hungary (Magyar Zene Haza), 2018-2022; architect Sou Fujimoto.

Plan of the roof: OpenStreetMap w759007872 (74 x 77 m, with the bites in its edge where trees stand).
Published: nearly 100 holes in the roof, its greatest depth 7.3 m, thin at the edge; ceiling of about 30 000 leaves of gold and black metal.
From photographs 01 to 06: highest point about 13 m, edge about 8 m, ceiling 7 to 9 m above the floor, glass walls folded in a zigzag, thin dark leaning columns, white bowls with plants on the forecourt.
Guessed: places and sizes of the single holes (none is published), exact waves of the roof, line of the glass wall under it.
The roof is solid at the finest level: it can be ridden, and one falls through the open holes in front of the glass wall; those over the hall are closed with glass.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402

E, N, FRONT = 3279.05, 1692.17, 180.0
site = Site(E, N, FRONT)
OUTLINE = Polygon([(-37.3, -1.0), (-37.0, -6.7), (-35.8, -10.9), (-34.5, -13.5), (-32.2, -15.6), (-30.0, -18.3), (-28.9, -20.3), (-28.0, -22.4), (-26.6, -22.3), (-25.0, -23.0), (-23.6, -24.2), (-22.8, -26.3), (-22.9, -27.8), (-23.3, -28.6), (-23.8, -29.4), (-22.4, -30.6), (-18.6, -33.2), (-15.7, -35.2), (-12.0, -36.8), (-8.8, -38.1), (-7.3, -35.5), (-6.4, -36.6), (-5.3, -36.2), (-5.1, -33.2),
    (-3.9, -30.5), (-1.5, -29.1), (1.0, -28.9), (2.9, -29.7), (4.9, -31.0), (6.3, -33.9), (5.8, -36.7), (5.7, -38.0), (12.0, -35.6), (19.7, -31.8), (25.0, -26.6), (29.5, -22.3), (32.8, -17.6), (35.1, -11.3), (36.7, -2.4), (36.6, 0.8), (35.5, 4.7), (34.4, 10.7), (32.1, 16.3), (31.3, 18.1), (28.8, 22.2), (25.1, 27.9), (19.7, 32.7), (13.1, 36.6), (6.8, 38.6), (1.0, 38.8),
    (-5.7, 38.1), (-8.7, 37.2), (-10.9, 36.6), (-16.5, 33.9), (-20.8, 31.1), (-24.5, 28.2), (-27.1, 25.2), (-26.2, 24.3), (-25.6, 22.6), (-25.6, 20.8), (-26.5, 19.6), (-27.6, 18.8), (-29.2, 18.3), (-30.3, 18.3), (-31.5, 18.5), (-32.1, 17.6), (-34.4, 13.1), (-35.7, 9.3), (-36.9, 3.9)])
HALL = OUTLINE.buffer(-4.2).intersection(Polygon([(-34, 17), (26, -27.5), (60, -27.5), (60, 60), (-34, 60)]))


def top(x, y):
    q = np.clip(1 - (np.asarray(x) ** 2 + np.asarray(y) ** 2) / 39.5 ** 2, 0, 1)
    return 8.2 + 4.1 * q + 0.95 * np.sin(0.125 * np.asarray(x) + 0.075 * np.asarray(y) + 0.6) * np.cos(0.09 * np.asarray(y) - 0.4)


def under(x, y):
    q = np.clip(1 - (np.asarray(x) ** 2 + np.asarray(y) ** 2) / 39.5 ** 2, 0, 1)
    return top(x, y) - 0.32 - 4.9 * q ** 1.15 + 0.35 * q * np.sin(0.31 * np.asarray(x)) * np.sin(0.27 * np.asarray(y))


def drill():
    """Places of the holes: large ones first, none closer than 0.9 m to another."""
    q = np.random.default_rng(12); out = []
    for count, lo, hi in ((11, 2.7, 3.9), (24, 1.6, 2.5), (48, 0.85, 1.45)):
        n = 0
        for _ in range(4000):
            r = q.uniform(lo, hi); x, y = q.uniform(-38, 38, 2)
            if n < count and OUTLINE.contains(Point(x, y).buffer(r + 1.2)) and all(math.hypot(x - a, y - b) > r + c + 0.9 for a, b, c in out) and abs(HALL.exterior.distance(Point(x, y))) > r + 0.4:
                out.append((round(x, 2), round(y, 2), round(r, 2))); n += 1
    return out


HOLES = drill()
HULL = OUTLINE.convex_hull


def materials(k):
    k.material("roof", "#d5d6d3", rough=0.75, pattern="paving", size=(3.0, 1.5), line=0.012, vary=0.05, color2="#aeb0ae")
    k.material("edge", "#c4c5c2", rough=0.6, metal=0.2, vary=0.04)
    k.material("ceiling", "#2b2216", rough=0.5, metal=0.4, pattern="diamond", size=(0.80, 0.62), line=0.03, color2="#c79a4e", color3="#1d1811", vary=0.50)
    k.material("leaf", "#e2bf7c", rough=0.5, metal=0.15, vary=0.22)
    k.material("well", "#dca63f", rough=0.4, metal=0.6, pattern="planks", size=(0.45, 6.0), line=0.01, color2="#b9862c", vary=0.10)
    k.material("skylight", "#a9c4cc", rough=0.08, kind="glass", vary=0.05)
    k.material("glass", "#33454a", rough=0.06, kind="window", pattern="panes", size=(1.35, 3.2), color2="#3a4346", line=0.05, lit=0.85)
    k.material("dark", "#2c2e2f", rough=0.5, metal=0.4)
    k.material("floor", "#d6d1c6", rough=0.7, pattern="paving", size=(1.8, 0.9), line=0.008, vary=0.06, color2="#aaa59a")
    k.material("bed", "#51452f", rough=1.0, vary=0.2)
    k.material("plants", "#4f5d3a", rough=1.0, vary=0.25)
    k.material("bowl", "#eeeeea", rough=0.35, vary=0.03)
    k.material("flag", "#b23a30", rough=0.8, vary=0.1)


def roof(k):
    keep = [h for h in HOLES if h[2] > (0, 1.4, 99)[k.lod]]; n = (18, 8, 6)[k.lod]
    rim = shapely.segmentize(OUTLINE, (2.0, 4.0)[k.lod]) if k.lod < 2 else OUTLINE.simplify(1.5)
    ring = {h: [(h[0] + h[2] * math.cos(t), h[1] + h[2] * math.sin(t)) for t in np.linspace(0, 2 * math.pi, (n if h[2] > 1.5 else max(6, n - 7)) + 1)[:-1]] for h in keep}
    body = rim.difference(shapely.union_all([Polygon(p) for p in ring.values()])) if keep else rim; cell = (4.0, 7.0, 16.0)[k.lod]
    S.paved(k, lambda x, y: top(x, y), body, [], "roof", "roof", cell=cell, skirt=0); S.paved(k, lambda x, y: under(x, y), body, [], "ceiling", "ceiling", cell=cell, skirt=0, up=False)
    c = np.array(shapely.geometry.polygon.orient(rim).exterior.coords)[:-1]; lo, hi = under(c[:, 0], c[:, 1]), top(c[:, 0], c[:, 1]); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))])
    for i in range(len(c)):
        j = (i + 1) % len(c); bite = HULL.exterior.distance(Point((c[i] + c[j]) / 2)) > 0.9
        with k.use("well" if bite else "edge"):                    # the bites in the edge are lined with gold like the holes (photographs 01 and 02)
            k.mesh(np.array([[*c[i], lo[i]], [*c[j], lo[j]], [*c[j], hi[j]], [*c[i], hi[i]]]), [[0, 1, 2], [0, 2, 3]], uv=[[run[i], 0], [run[i + 1], 0], [run[i + 1], hi[j] - lo[j]], [run[i], hi[i] - lo[i]]])
    inside = lambda h: HALL.contains(Point(h[0], h[1]))
    for h, p in ring.items():
        p = np.array(p); lo, hi = under(p[:, 0], p[:, 1]), top(p[:, 0], p[:, 1]); m = len(p)
        v = np.concatenate([np.column_stack([p, lo]), np.column_stack([p, hi])]); d = np.column_stack([h[0] - p[:, 0], h[1] - p[:, 1], np.zeros(m)]) / h[2]; i = np.arange(m); j = (i + 1) % m; a = np.arange(m) * 2 * math.pi * h[2] / m
        with k.use("well"):
            k.mesh(v, np.concatenate([np.column_stack([j, i, i + m]), np.column_stack([j, i + m, j + m])]), n=np.vstack([d, d]), uv=np.column_stack([np.concatenate([a, a]), v[:, 2]]))
        if inside(h):
            with k.use("skylight"):
                k.face([[x, y, z - 0.25] for (x, y), z in zip(p, hi)])


def leaves(k):
    """Single metal leaves under the ceiling of the open porch."""
    if k.lod:
        return
    q = np.random.default_rng(4); free = OUTLINE.buffer(-0.5).difference(HALL.buffer(-0.5)).difference(shapely.union_all([Point(x, y).buffer(r + 0.35) for x, y, r in HOLES])); shapely.prepare(free)
    p = q.uniform(-38, 38, (9500, 2)); p = p[shapely.contains_xy(free, p[:, 0], p[:, 1])][:3600]; a = q.uniform(0, 2 * math.pi, len(p)); s = q.uniform(0.34, 0.60, len(p))
    corners = [p + np.column_stack([np.cos(a + t), np.sin(a + t)]) * (s * f)[:, None] for t, f in ((0, 1.15), (-2.0, 0.85), (2.2, 0.95))]             # clockwise from above: seen from below
    v = np.concatenate([np.column_stack([c, under(c[:, 0], c[:, 1]) - 0.05]) for c in corners]); m = len(p); i = np.arange(m)
    with k.use("leaf"), k.nocollide():
        k.mesh(v, np.column_stack([i, i + m, i + 2 * m]))


def hall(k):
    """Glass wall in a zigzag from the floor up into the roof."""
    line = HALL.exterior if k.lod < 2 else HALL.simplify(2.0).exterior; n = int(line.length / (3.4 if k.lod < 2 else 12)) // 2 * 2; pts = []
    for i in range(n):
        s = line.length * i / n; p, q = line.interpolate(s), line.interpolate(s + 0.05); dx, dy = (q.x - p.x) / 0.05, (q.y - p.y) / 0.05; e = (0.75 if i % 2 else -0.75) if k.lod < 2 else 0; pts.append((p.x + dy * e, p.y - dx * e))
    if not shapely.LinearRing(pts).is_ccw:
        pts = pts[::-1]
    c = np.array(pts); lo = site.ground(c[:, 0], c[:, 1]) - 0.5; hi = under(c[:, 0], c[:, 1]) + 0.25; run = 0.0
    for i in range(n):
        j = (i + 1) % n; L = float(np.hypot(*(c[j] - c[i])))
        with k.use("glass"):
            k.mesh(np.array([[*c[i], lo[i]], [*c[j], lo[j]], [*c[j], hi[j]], [*c[i], hi[i]]]), np.array([[0, 1, 2], [0, 2, 3]]), uv=np.array([[run, 0], [run + L, 0], [run + L, hi[j] - lo[j]], [run, hi[i] - lo[i]]]))
        run += L
        with k.use("dark"):
            k.box(0.12, 0.12, float(hi[i] - lo[i]), *map(float, c[i]), float(lo[i]))


def porch(k):
    """Floor of the open porch and the path to it, columns, planted beds under the open holes."""
    lift = lambda x, y: site.ground(x, y) + 0.16
    area = OUTLINE.buffer(-1.5).difference(HALL.buffer(0.3)).union(Polygon([(-9, -46), (9, -46), (8, -26), (-10, -26)])).buffer(0)
    area = max(shapely.get_parts(area), key=lambda g: g.area); beds = shapely.union_all([Point(x, y).buffer(r * 0.92, 6) for x, y, r in HOLES if r > 1.6 and not HALL.contains(Point(x, y))])
    S.paved(k, lift, area.simplify(0.15), [("bed", beds.intersection(area.buffer(-0.3)))], "floor", "floor", cell=9.0, skirt=0.7)
    q = np.random.default_rng(9); free = OUTLINE.buffer(-2.2).difference(HALL.buffer(1.0)).difference(shapely.union_all([Point(x, y).buffer(r + 0.45) for x, y, r in HOLES])); free = free.difference(LineString([(0, -40), (0, 0)]).buffer(1.6)); out = []
    with k.use("dark"):
        for _ in range(3000):
            x, y = q.uniform(-37, 37, 2)
            if len(out) < 26 and free.contains(Point(x, y)) and all(math.hypot(x - a, y - b) > 5.2 for a, b in out):
                out.append((x, y)); dx, dy = q.uniform(-0.9, 0.9, 2); k.tube([(x, y, float(site.ground(x, y)) - 0.3), (x + dx, y + dy, float(under(x + dx, y + dy)) + 0.2)], 0.17, k.seg(7, 4))
    if k.lod == 0:
        with k.use("plants"), k.nocollide():
            for x, y, r in [h for h in HOLES if h[2] > 1.6 and not HALL.contains(Point(h[0], h[1]))]:
                z = float(lift(x, y)); k.blobs([(x + a, y + b, z + 0.15, c, c, 0.32) for a, b, c in zip(q.uniform(-0.6 * r, 0.6 * r, 6), q.uniform(-0.6 * r, 0.6 * r, 6), q.uniform(0.35, 0.7, 6))], res=0.18, tris=84)


BOWLS = [(-15.5, -45.5, 1.7), (11.5, -44.5, 1.9), (-27.0, -41.0, 1.5), (22.5, -40.5, 1.6), (31.5, -33.5, 1.4), (-1.0, -52.0, 1.5)]


def forecourt(k):
    for x, y, r in BOWLS:
        z = float(site.ground(x, y))
        with k.at(x, y, z):
            with k.use("bowl"):
                k.lathe([(0.55 * r, -0.2), (0.62 * r, 0.02), (0.86 * r, 0.32), (0.98 * r, 0.68), (r, 0.95), (0.95 * r, 0.98), (0.90 * r, 0.80)], k.seg(18, 8))
            with k.use("bed"):
                k.cylinder(0.92 * r, 0.05, z=0.76, n=k.seg(12, 6))
            if k.lod == 0:
                q = np.random.default_rng(int(abs(x) * 10))
                with k.use("plants"), k.nocollide():
                    k.blobs([(q.uniform(-0.6, 0.6) * r, q.uniform(-0.6, 0.6) * r, 0.95, 0.42, 0.42, 0.34) for _ in range(6)], res=0.16, tris=110)
    for i in range(5 if k.lod < 2 else 0):
        x, y = 15.5 + 3.0 * i, -46.0 + 1.6 * i; z = float(site.ground(x, y))
        with k.use("bowl"):
            k.tube([(x, y, z - 0.2), (x, y, z + 8.5)], 0.055, 6)
        with k.use("flag"), k.nocollide():
            k.plate([(x + 0.06, z + 7.2), (x + 1.7, z + 7.1), (x + 1.75, z + 8.2), (x + 0.06, z + 8.4)], 0.03, y)


def build(k):
    materials(k)
    roof(k); leaves(k); hall(k); porch(k); forecourt(k)
    for x, y in ((-26, -8), (-14, -14), (-18, -26), (-4, -20), (8, -26), (-3, -8), (22, -27), (-31, 4)):
        k.lamp(x, y, float(under(x, y)) - 1.2, 16)


if __name__ == "__main__":
    trees = [[round(float(v), 2) for v in site.to_world(x, y)] for x, y, r in HOLES if r > 2.0 and not HALL.contains(Point(x, y))]
    S.export("house_of_music", build, e=E, n=N, front=FRONT, replaces=["w759007872"], solid_level=0, refine=(3.0, 20.0, 0.20, 2), info={"name": "Magyar Zene Háza", "year": 2022, "trees": trees})
