"""Aquincum: ruins of the Roman town, museum of 1894, long shelter hall and civil amphitheatre.              run: python landmarks/aquincum.py

Frame of docs/landmarks.md: x runs along Szentendrei road, z = 0 at 103.7 m above the sea; the walls stand on the terrain model of the city.
Looked up: every line of a ruined wall (about 420 lines of the map, 7 km), outlines of the museum and the halls, places of the rows of columns. Amphitheatre 86.5 x 75.5 m (Wikipedia).
From photographs 02 to 09: grey rubble walls between knee and chest height, about 0.6 m thick; red and pale gravel in the rooms; white museum with a temple front of four columns, five steps and lower
wings with a colonnade; long low hall with glass between white posts under a brown roof; amphitheatre as low rings of stone with radial walls in a lawn.
Guessed: height of each wall (0.45 to 1.3 m, drawn by chance with a fixed seed), which rooms have red gravel, height of the museum wings (4.4 m); gable 9 m and columns 5 m are rough values of docs/landmarks.md.
"""
import functools
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from kit import export  # noqa: E402
from kit.kit import rect  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import CLASSIC, _earcut, jitter, moulding, place, ruin, scaled, sheet  # noqa: E402

PLACE = place("aquincum")
site = Site(PLACE["e"], PLACE["n"], PLACE["front"])
TOWN, ARENA = box(-245, -105, 245, 115), box(305, 205, 405, 315)        # regions of the walls in the local frame
THICK = 0.62
MUSEUM, HALL = "w253046062", "w253077458"
WRONG = ["msdd4d1bb0-a7f7-4f89-905e-0d762531718e", "msc46f0078-3fe7-42af-8546-1d6035426e68"]          # houses that a machine saw in the gravel of the ruins; the map has none there
LAWN = 0.12                                                          # lawns and pavements of the city lie this much above the bare ground
DIG = 0.5                                                            # walls reach this far into the ground


@functools.lru_cache(maxsize=1)
def terrain():
    x, y = np.arange(-250.0, 412.0, 4.0), np.arange(-110.0, 322.0, 4.0)
    X, Y = np.meshgrid(x, y, indexing="ij")
    z = site.altitude() + np.asarray(site.ground(X.ravel(), Y.ravel())).reshape(X.shape) - PLACE["ground"]
    return RegularGridInterpolator((x, y), z)


def land(x, y):
    return float(terrain()((x, y)))


@functools.lru_cache(maxsize=1)
def walls():
    """(id, line, tags, region) of every ruined wall on the map."""
    with open(common.BUILD / "ground_cache/osm/barrier.pkl", "rb") as f:
        rows = pickle.load(f)
    near = Point(site.to_world(60, 60)).buffer(480)
    out = []
    for oid, g, t in rows:
        if t.get("barrier") == "wall" and near.intersects(g):
            q = site.local(g)
            region = "town" if TOWN.contains(q) else "arena" if ARENA.contains(q) else None
            if region and q.length > 0.6:
                out.append((oid, q, t, region))
    assert len(out) > 300, f"only {len(out)} walls of Aquincum found"
    return out


def materials(k):
    k.material("ruin", "#87837a", pattern="rustic", size=(0.46, 0.17), line=0.024, color2="#69645a", color3="#9a9488", vary=0.4, rough=0.97)
    k.material("crown", "#96928a", pattern="rustic", size=(0.6, 0.5), line=0.03, color2="#706b61", vary=0.35, rough=0.97)
    k.material("red", "#80594b", vary=0.3, rough=1.0)
    k.material("gravel", "#9a9281", vary=0.25, rough=1.0)
    k.material("white", "#c0beb7", vary=0.06, rough=0.88)
    k.material("stone", "#a39e92", vary=0.2, rough=0.93)
    k.material("glass", "#262d33", rough=0.1, kind="window", pattern="panes", size=(0.9, 1.3), color2="#c2c0ba", line=0.07, lit=0.15)
    k.material("roof", "#5a4f48", vary=0.15, rough=0.93)
    k.material("tiles", "#6f665f", pattern="tiles", size=(0.24, 0.34), line=0.02, color2="#494340", vary=0.22, rough=0.92)


def ruins(k):
    for i, (oid, line, t, region) in enumerate(walls()):
        if t.get("name") == "Oszlopsor":
            columns(k, line, i)
            continue
        if line.length < (0, 1.5, 16)[k.lod]:                          # level 1 is also the collision mesh
            continue
        base = 0.45 + 0.85 * float(np.random.default_rng(i).random()) if region == "town" else 1.25
        rough = (0.4, 0.0, 0.0)[k.lod]
        p = line.simplify((0.08, 0.3, 1.5)[k.lod]).buffer(THICK / 2, cap_style="square", join_style="mitre", mitre_limit=2.0)
        for q in shapely.get_parts(p):
            c = q.representative_point()
            low = land(c.x, c.y)
            ruin(k, q, lambda x, y: land(x, y) + base + rough * (jitter(x, y, seed=i) - 0.5), low - DIG - 0.3, step=(10.0, 30.0, 50.0)[k.lod])


def columns(k, line, seed):
    """A row of columns, most of them broken."""
    if k.lod == 2:
        return
    n = max(2, round(line.length / 2.8))
    r = np.random.default_rng(seed + 500)
    for d in np.linspace(0, line.length, n):
        p = line.interpolate(d)
        h = float(r.choice([0.9, 1.6, 2.4, 2.9]))
        z = land(p.x, p.y)
        with k.use("stone"):
            if k.lod == 0:
                k.box(0.62, 0.62, 0.35 + DIG, p.x, p.y, z - DIG)
                k.lathe([(0.27, 0.35), (0.21, 0.5), (0.19, h), (0.0, h)], 6, p.x, p.y, z)
            else:
                k.box(0.85, 0.85, h + DIG, p.x, p.y, z - DIG)


def rooms(k):
    """Gravel in the closed rooms of the houses."""
    if k.lod == 2:
        return
    lines = shapely.union_all([shapely.segmentize(q, 30) for _, q, _, region in walls() if region == "town"])
    for i, p in enumerate(shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.node(lines))))):
        if not (9, 60)[k.lod] < p.area < 260:
            continue
        for q in shapely.get_parts(p.buffer(-0.1).simplify(0.45 if k.lod == 0 else 1.2)):
            if q.geom_type == "Polygon" and q.area > 6:
                c = q.representative_point()
                kind = jitter(c.x, c.y, seed=9)
                if kind > 0.2:
                    with k.use("red" if kind > 0.45 else "gravel"):
                        v, f = _earcut(q)
                        k.mesh(np.column_stack([v, [land(x, y) + LAWN + 0.06 for x, y in v]]), f, uv=v)


def museum(k):
    """White temple front between two lower wings with pillars; the frame has the front at -y."""
    P = shapely.geometry.polygon.orient(site.outline(MUSEUM))
    a, b = np.array([97.0, -13.0]), np.array([83.6, -15.4])                 # front edge of the temple
    m, W = (a + b) / 2, float(np.hypot(*(b - a)))
    yaw = math.degrees(math.atan2(*(b - a)[::-1]))
    z = land(*m) + 0.75
    high = 4.4
    c = list(P.exterior.coords)
    with k.at(0, 0, z):
        for p, q in zip(c[:-1], c[1:]):
            mid = (np.array(p) + q) / 2
            porch = np.hypot(*(mid - m)) < 0.5 or min(np.hypot(*(np.array(u) - v)) for u in (p, q) for v in (a, b)) < 0.3
            if porch or np.hypot(*(np.array(q) - p)) < 0.45:            # the temple front stands there
                continue
            with k.along(p, q) as L:
                n = max(1, round(L / 2.9)) if L > 3 else 0
                w = L / max(n, 1)
                with k.use("white"):
                    k.wall(L, high + 1.6, [rect((i + 0.5) * w, 0.7, 1.35, 2.5) for i in range(n)], 0.25, z=-1.6, frame="white", bars=(1, 2))
                    if k.lod < 2:
                        for i in range(n + 1):
                            k.box(0.42, 0.16, 3.7, min(max(i * w, 0.21), L - 0.21), -0.07, 0.0)
                with k.use("stone"):
                    k.box(L, 0.14, 1.75, L / 2, -0.07, -1.6)
        ring = [tuple(q) for q in c[:-1]]
        with k.use("white"):
            k.cornice(ring, 0.4, 0.55, high - 0.2, closed=True, kind="classic" if k.lod == 0 else "simple")
        with k.use("roof"):
            k.flat(P.buffer(0.45, join_style="mitre"), high + 0.36)
    with k.at(*m, z, yaw=yaw):
        D, col, deep = 13.0, 5.0, 3.0
        slope = 2.35 / (W / 2 + 0.5)
        with k.use("stone"):
            k.box(W + 0.4, deep + 0.3, 1.6, 0, deep / 2, -1.6)
            with k.at(0, -5 * 0.32, -0.75):
                k.stairs(W * 0.62, 5, 0.15, 0.32)
            for s in (-1, 1):
                k.box(W * 0.16, 1.7, 1.45, s * W * 0.4, -0.85, -1.45)
        with k.use("white"):
            for i in range(4):
                x = (i - 1.5) * (W - 1.3) / 3
                k.box(1.15, 1.15, 0.2, x, 0.75, 0.0)
                k.lathe([(0.52, 0.2), (0.53, 0.32), (0.44, 0.4), (0.42, 0.6), (0.36, col - 0.45), (0.42, col - 0.38), (0.5, col - 0.22)], (16, 8, 5)[k.lod], x, 0.75)
                k.box(1.1, 1.1, 0.22, x, 0.75, col - 0.22, bottom=True)
            with k.at(-W / 2, deep):                                    # wall behind the columns
                k.wall(W, col, [rect(W / 2, 0.02, 1.9, 3.5), rect(W / 2 - 4, 0.9, 1.3, 2.4), rect(W / 2 + 4, 0.9, 1.3, 2.4)], 0.2, frame="white", bars=(1, 2))
            k.box(W, 0.95, 0.95, 0, 0.72, col, bottom=True)                # beam and frieze
            for s in (-1, 1):
                with k.along((W / 2, 0.25) if s > 0 else (-W / 2, D), (W / 2, D) if s > 0 else (-W / 2, 0.25)) as L:
                    k.wall(L, 0.95, z=col)
                    with k.at(0 if s < 0 else deep - 0.25, 0):
                        k.wall(L - deep + 0.25, col + 1.6, z=-1.6)
                    moulding(k, [(0, col + 0.6), (L, col + 0.6)], scaled(CLASSIC, 0.45, 0.4))
            with k.along((W / 2, D), (-W / 2, D)) as L:
                k.wall(L, col + 3.35, z=-1.6, outline=[(0, -1.6), (L, -1.6), (L, col + 0.95), (L / 2, col + 3.25), (0, col + 0.95)])
            k.flat(box(-W / 2, 0.25, W / 2, deep), col, up=False)
            top = col + 0.95
            with k.at(0, 0.3):
                sheet(k, [(-W / 2, top), (W / 2, top), (0, top + 2.3)], 0.1)
                moulding(k, [(-W / 2, top - 0.4), (W / 2, top - 0.4)], scaled(CLASSIC, 0.5, 0.42))
                moulding(k, [(-W / 2 - 0.45, top - 0.1), (0, top + 2.2), (W / 2 + 0.45, top - 0.1)], scaled(CLASSIC, 0.45, 0.4))
        with k.use("tiles"):
            for s in (-1, 1):
                q = [(0, -0.2, top + 2.65), (0, D, top + 2.65), (s * (W / 2 + 0.5), D, top + 2.65 - slope * (W / 2 + 0.5)), (s * (W / 2 + 0.5), -0.2, top + 2.65 - slope * (W / 2 + 0.5))]
                q = q if s < 0 else q[::-1]
                k.face(q)
                low = [(x, y, h - 0.12) for x, y, h in q]
                with k.use("white"):                                   # edge and underside of the overhang
                    k.face(low[::-1])
                    for i in range(4):
                        k.face([low[i], low[(i + 1) % 4], q[(i + 1) % 4], q[i]])
        k.lamp(0, 1.8, 4.4, 9)


def hall(k):
    """Long shelter with glass between white posts."""
    P = shapely.geometry.polygon.orient(site.outline(HALL)).simplify(0.3)
    m = P.representative_point()
    z = land(m.x, m.y)
    c = list(P.exterior.coords)
    for p, q in zip(c[:-1], c[1:]):
        with k.at(0, 0, z), k.along(p, q) as L:
            n = max(1, round(L / 3.2))
            with k.use("stone"):
                k.wall(L, 0.5 + 1.0, z=-1.0)
            with k.use("glass"):
                k.wall(L, 2.4, z=0.5)
            if k.lod < 2:
                with k.use("white"):
                    for i in range(n + 1):
                        k.box(0.28, 0.2, 2.45, min(max(i * L / n, 0.14), L - 0.14), -0.08, 0.5)
    roof = P.buffer(0.7, join_style="mitre")
    with k.use("roof"):
        k.prism(roof, z + 2.9, z + 3.35, bottom=True)


def build(k):
    materials(k)
    ruins(k)
    rooms(k)
    museum(k)
    hall(k)


if __name__ == "__main__":
    light_weight(6.0, 40.0)
    export("aquincum", build, **PLACE, rays=(24, 16, 16), replaces=[MUSEUM, HALL, *WRONG],
           info={"name": "Aquincum", "local": "Aquincumi romkert", "year": 100, "barriers": sorted({str(w[0]) for w in walls()})})
