"""Samples along both kerbs of every street, and the junctions. Lamps, signs, stops and parked cars are set out on them.

Every 2 m along the middle line of a street the kerb is looked up on the left and on the right in the carriageway
polygons of objects_streets.py. Where the kerb does not run along the street (mouths of side streets, driveways) the
sample is marked as not usable. Bays beside the road belong to it: the kerb is their outer edge. Result: BUILD/objects_cache/kerbs.npz.
"""
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_osm as O
import objects_streets as T

CACHE_FILE = O.CACHE / "kerbs.npz"
STEP = 2.0
CHUNK = 80_000            # points looked up at once; keeps the memory of a step low
KERB_REACH = 7.0          # metres from the expected to the real kerb
KERB_FAR = 5.5            # metres; behind an upright bay beside the road
WALL_REACH = 14.0         # houses farther from the kerb are not looked for
MIN_COS = 0.9             # the kerb must run along the street
MEDIAN_PROBES = (2.0, 4.0, 6.5, 9.0, 12.0)


def street_ways():
    """Streets with kerbs: list of (way id, points, node ids, tags). Service roads only with a name or parking tags."""
    out = []
    for w in O.load("lines"):
        t = w[3]
        cls = T.road_class(t)
        if cls not in T.CAR_CLASSES or T.is_underground(t) or t.get("tunnel") == "building_passage" or t.get("area") == "yes":
            continue
        if cls == "service" and not ("name" in t or any(k.startswith("parking:") for k in t)):
            continue
        out.append(w)
    return out


def is_oneway(t):
    return t.get("oneway") in ("yes", "-1") or t.get("junction") == "roundabout" or t.get("highway", "").startswith("motorway")


def build():
    t0 = time.time()
    layers, _ = T.load()
    ways = street_ways()
    rows = {k: [] for k in ("way", "side", "s", "c", "d", "half")}
    for w, (_, p, _, t) in enumerate(ways):
        c, d, s = T.along(p, STEP, STEP / 2)
        for side in (1, -1):
            rows["way"].append(np.full(len(s), w, np.int32))
            rows["side"].append(np.full(len(s), side, np.int8))
            rows["s"].append(s)
            rows["c"].append(c)
            rows["d"].append(d)
            rows["half"].append(np.full(len(s), T.kerb_width(t) / 2))
    a = {k: np.concatenate(v) for k, v in rows.items()}
    n = len(a["s"])
    out = {"foot": np.zeros((n, 2)), "normal": np.zeros((n, 2)), "ok": np.zeros(n, bool), "wall": np.full(n, np.inf)}
    left = np.column_stack([-a["d"][:, 1], a["d"][:, 0]]) * a["side"][:, None]
    for i in range(0, n, CHUNK):
        k = slice(i, min(i + CHUNK, n))
        q = a["c"][k] + left[k] * a["half"][k, None]
        dist, foot, normal, _ = layers["drive"].nearest(q, KERB_REACH)
        out["foot"][k], out["normal"][k] = foot, normal
        far = np.hypot(*(foot - a["c"][k]).T)
        out["ok"][k] = np.isfinite(dist) & ((normal * left[k]).sum(1) > MIN_COS) & (far > 0.4 * a["half"][k]) & (
            far < a["half"][k] + KERB_FAR)
        wall, *_ = layers["house"].nearest(foot, WALL_REACH)
        out["wall"][k] = wall
    # On one-way streets the left kerb may be a median strip: is there another carriageway close behind it?
    oneway = np.array([is_oneway(w[3]) for w in ways])
    median = np.zeros(n, np.float32)
    test = np.flatnonzero(oneway[a["way"]] & (a["side"] == 1) & out["ok"])
    for w in MEDIAN_PROBES[::-1]:
        hit = np.concatenate([layers["drive"].inside(out["foot"][j] + out["normal"][j] * w)
                              for j in np.array_split(test, len(test) // CHUNK + 1)])
        median[test[hit]] = w
    np.savez(CACHE_FILE, way=a["way"], side=a["side"], s=a["s"].astype(np.float32), c=a["c"].astype(np.float32),
             d=a["d"].astype(np.float32), foot=out["foot"].astype(np.float32), normal=out["normal"].astype(np.float32),
             ok=out["ok"], wall=out["wall"].astype(np.float32), median=median)
    print(f"{len(ways)} streets, {n} kerb samples, {out['ok'].mean():.0%} usable, {time.time() - t0:.0f} s")


def load():
    """(ways, dict of arrays). median: 0, or roughly the width of the strip between two carriageways."""
    if not CACHE_FILE.exists() or CACHE_FILE.stat().st_mtime < T.CACHE_FILE.stat().st_mtime:
        build()
    with np.load(CACHE_FILE) as z:
        return street_ways(), {k: z[k] for k in z.files}


def junctions(ways):
    """Nodes where at least three arms of streets meet: positions and half width of the widest arm."""
    arms, wide, at = {}, {}, {}
    for _, p, ids, t in ways:
        if T.road_class(t) == "service":
            continue
        half = T.kerb_width(t) / 2
        for k, node in enumerate(ids):
            arms[node] = arms.get(node, 0) + (1 if k in (0, len(ids) - 1) else 2)
            wide[node] = max(wide.get(node, 0), half)
            at[node] = p[k]
    nodes = [k for k, v in arms.items() if v >= 3]
    return np.array([at[k] for k in nodes]), np.array([wide[k] for k in nodes])


def runs(k):
    """Unbroken stretches of usable samples: arrays (first, last + 1) into the sample arrays."""
    ok = k["ok"]
    new = np.ones(len(ok) + 1, bool)
    new[1:-1] = (k["way"][1:] != k["way"][:-1]) | (k["side"][1:] != k["side"][:-1]) | (ok[1:] != ok[:-1])
    edge = np.flatnonzero(new)
    first, last = edge[:-1], edge[1:]
    good = ok[first]
    return first[good], last[good]


def distance_to_mouth(k):
    """Metres along the kerb to the next place where it is broken by a side street or driveway (inf when the street
    ends first)."""
    out = np.full(len(k["ok"]), np.inf, np.float32)
    n = len(out)
    first, last = runs(k)
    same = lambda i, j: k["way"][i] == k["way"][j] and k["side"][i] == k["side"][j]
    for a, b in zip(first, last):
        s = k["s"][a:b]
        if a > 0 and same(a - 1, a):
            out[a:b] = s - s[0] + STEP / 2
        if b < n and same(b, b - 1):
            out[a:b] = np.minimum(out[a:b], s[-1] - s + STEP / 2)
    return out


def first_hit(a, b, tree, origin, direction, reach):
    """First of the segments a-b that each ray meets: (distance, number of the segment). inf and -1 when there is none."""
    origin, direction = np.asarray(origin, float), np.asarray(direction, float)
    out, which = np.full(len(origin), np.inf), np.full(len(origin), -1)
    for i in range(0, len(origin), CHUNK):
        o, u = origin[i:i + CHUNK], direction[i:i + CHUNK]
        r, j = tree.query(shapely.linestrings(np.stack([o, o + u * reach], 1)), predicate="intersects")
        ab, w = b[j] - a[j], a[j] - o[r]
        cross = u[r, 0] * ab[:, 1] - u[r, 1] * ab[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (w[:, 0] * ab[:, 1] - w[:, 1] * ab[:, 0]) / cross
        ok = np.isfinite(t) & (t >= 0)
        r, j, t = r[ok], j[ok], t[ok]
        order = np.lexsort((t, r))
        first = order[np.flatnonzero(np.r_[True, np.diff(r[order]) > 0])] if len(order) else order
        out[i + r[first]], which[i + r[first]] = t[first], j[first]
    return out, which


def rays(layer, origin, direction, reach):
    """Distance from each origin along its unit direction to the first edge of the layer, inf when there is none."""
    return first_hit(layer.a, layer.b, layer.edges, origin, direction, reach)[0]


class Spread:
    """Keeps points apart: a point is accepted when no accepted point of the same group lies within the distance."""

    def __init__(self, cell=20.0):
        self.cell, self.grid = cell, {}

    def add(self, x, y):
        self.grid.setdefault((int(x // self.cell), int(y // self.cell)), []).append((x, y))

    def free(self, x, y, distance):
        k = int(np.ceil(distance / self.cell))
        i, j, limit = int(x // self.cell), int(y // self.cell), distance * distance
        for a in range(i - k, i + k + 1):
            for b in range(j - k, j + k + 1):
                for px, py in self.grid.get((a, b), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < limit:
                        return False
        return True

    def offer(self, x, y, distance):
        if self.free(x, y, distance):
            self.add(x, y)
            return True
        return False


def nearest_street(ways, xy, reach=40.0, keep=lambda t: True):
    """For each point the index of the nearest street (-1 none), its distance, and the direction of the street there."""
    chosen = [i for i, w in enumerate(ways) if keep(w[3])]
    a = np.concatenate([ways[i][1][:-1] for i in chosen])
    b = np.concatenate([ways[i][1][1:] for i in chosen])
    owner = np.repeat(chosen, [len(ways[i][1]) - 1 for i in chosen])
    xy = np.asarray(xy, float).reshape(-1, 2)
    way, dist, direction = np.full(len(xy), -1), np.full(len(xy), np.inf), np.zeros((len(xy), 2))
    (i, j), d = shapely.STRtree(shapely.linestrings(np.stack([a, b], 1))).query_nearest(
        shapely.points(xy), max_distance=reach, all_matches=False, return_distance=True)
    ab = b[j] - a[j]
    way[i], dist[i], direction[i] = owner[j], d, ab / np.maximum(np.hypot(*ab.T), 1e-9)[:, None]
    return way, dist, direction


if __name__ == "__main__":
    sys.exit(build())
