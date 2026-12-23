"""The street network for things that walk through the city by themselves: centre lines, clear width to the house fronts, names.

Usage: pack_streets.py [output file]      (default: web/data/enemy/streets.bin)

Reads the centre lines that ground_net.py cut at the junctions and measures against the houses of buildings.pkl, that is
against the walls that the game draws.  One file for the whole city; reader: web/src/game/enemy_streets.js.

Arrays (container.py):
  p  i16 [P, 2]  x, z in units of 0.5 m
  w  u8 [2 P]    free width between a point and the next one, in units of 0.5 m, at most REACH: first to the left for all points, then to the right.
                 The openings of side streets (shorter than 2 * GAP) are closed: nobody who walks along the fronts turns aside at each corner
  e  u16 [E, 2]  number of points of the edge + 256 * flags (1: for walkers only), number of the name + 1 (0: no name)
Edges meet where their end points are the same.
meta: names (list), reach (metres).
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely

import common
import container

XZ, WIDTH = 0.5, 0.5                                               # units of the file, metres
STEP = 3.0                                                         # distance between two measurements along a street
REACH = 18.0                                                       # houses farther away than this count as open space
AROUND = 5.0                                                       # the narrowest place within this distance along the street counts
GAP = 13.0                                                         # half the length of an opening that is closed
OFF_WALL = 3.0                                                     # a walker keeps his middle this far from the front ...
BODY = 2.3                                                         # ... and no house may come closer to it than this
LINE = 0.4                                                         # tolerance of the simplified centre line
LOST = 0.25                                                        # share of the width that one narrow place may cost its whole piece ...
LOST_MIN = 2.0                                                     # ... and at least this much, metres
LOW = 2.2                                                          # lower things (a wall, a hut without walls) do not count as houses
HOVER = 5.5                                                        # a part of a building that starts higher than this can be walked under
KINDS = {"street", "walk"}
SKIP = {"motorway", "motorway_link"}


def houses():
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        b = pickle.load(f)
    return shapely.STRtree([x["poly"] for x in b if x["eave"] >= LOW and x["min_h"] < HOVER])


def streets():
    with open(common.BUILD / "ground_cache" / "net.pkl", "rb") as f:
        blocks = pickle.load(f)["blocks"]
    core = common.core()
    shapely.prepare(core)
    mid = np.array([b["raw"].mean(0) for b in blocks])
    inside = shapely.contains_xy(core, mid[:, 0], mid[:, 1])
    out = []
    for b, ok in zip(blocks, inside):
        if ok and b["kind"] in KINDS and b["storey"] == "ground" and b["tags"]["highway"] not in SKIP:
            c = np.round(np.column_stack((b["raw"][:, 0], b["raw"][:, 1])) / XZ) * XZ
            c = c[np.concatenate(([True], np.any(np.diff(c, axis=0) != 0, axis=1)))]
            if len(c) >= 2:
                out.append((c, b["kind"] == "walk", b["tags"].get("name")))
    return out


def sample(c):
    """Points every STEP metres along a line, its corners included, with directions."""
    ln = np.hypot(*np.diff(c, axis=0).T)
    s = np.concatenate(([0.0], np.cumsum(ln)))
    at = np.unique(np.concatenate((s, np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / STEP)) + 1)))))
    at = at[np.concatenate(([True], np.diff(at) > 1e-6))]
    p = np.column_stack((np.interp(at, s, c[:, 0]), np.interp(at, s, c[:, 1])))
    a, b = np.clip(at - 2.0, 0, s[-1]), np.clip(at + 2.0, 0, s[-1])
    t = np.column_stack((np.interp(b, s, c[:, 0]) - np.interp(a, s, c[:, 0]), np.interp(b, s, c[:, 1]) - np.interp(a, s, c[:, 1])))
    return p, t / np.maximum(np.hypot(*t.T), 1e-9)[:, None], at


def first_wall(tree, p, d):
    """Distance along each ray to the first house, at most REACH; 0 inside a house."""
    out = np.full(len(p), REACH)
    for a in range(0, len(p), 100_000):
        rays = shapely.linestrings(np.stack((p[a:a + 100_000], p[a:a + 100_000] + d[a:a + 100_000] * REACH), 1))
        i, j = tree.query(rays, predicate="intersects")
        hit = shapely.distance(shapely.points(p[a + i]), shapely.intersection(rays[i], tree.geometries[j]))
        np.minimum.at(out, a + i, hit)
    return out


def within(best, v, at, first, reach):
    """The smallest (best = np.minimum) or largest value within `reach` metres along the same street."""
    out = v.copy()
    for k in range(1, int(np.ceil(reach / STEP)) + 60):            # corners lie closer together than STEP, hence some more
        i = np.arange(len(v) - k)
        i = i[(first[i] == first[i + k]) & (at[i + k] - at[i] <= reach)]
        if not len(i):
            break
        out[i] = best(out[i], v[i + k])
        out[i + k] = best(out[i + k], v[i])
    return out


def simplify(c, s, l, r):
    """Indices of the points that are enough for the line, so that each piece can have one width: its narrowest."""
    keep, todo = {0, len(c) - 1}, [(0, len(c) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        i = np.arange(a + 1, b)
        f = ((s[i] - s[a]) / (s[b] - s[a]))[:, None]
        off = np.hypot(*(c[a] + (c[b] - c[a]) * f - c[i]).T)
        if off.max() > LINE:
            k = int(i[np.argmax(off)])
        else:
            k = None
            for v in (l[a:b + 1], r[a:b + 1]):
                if v.max() - v.min() > max(LOST_MIN, LOST * v.max()):
                    k = a + 1 + int(np.argmax(np.abs(np.diff(v[:-1])))) if b - a > 2 else a + 1
                    break
        if k is not None:
            k = min(max(k, a + 1), b - 1)
            keep.add(k)
            todo += [(a, k), (k, b)]
    return sorted(keep)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else common.DATA / "enemy" / "streets.bin"
    out.parent.mkdir(parents=True, exist_ok=True)
    tree, net = houses(), streets()
    parts = [sample(c) for c, _, _ in net]
    p, t, at = (np.concatenate([x[k] for x in parts]) for k in range(3))
    n = np.array([len(x[2]) for x in parts])
    first = np.repeat(np.cumsum(n) - n, n)
    print(f"{len(net)} streets, {sum(x[2][-1] for x in parts) / 1000:.0f} km, {len(p)} measurements, {len(tree.geometries)} houses")
    left = np.column_stack((-t[:, 1], t[:, 0]))
    width = []
    for side in (left, -left):
        w = within(np.minimum, first_wall(tree, p, side), at, first, AROUND)
        for _ in range(4):                                         # corners that no ray has met: measure where the walker's middle will be
            lane = np.maximum(w - OFF_WALL, 0)
            _, d = tree.query_nearest(shapely.points(p + side * lane[:, None]), return_distance=True, all_matches=False)
            w = np.where(lane > 0, np.maximum(w - np.maximum(BODY - d, 0) * 1.1, 0), w)
        w = within(np.minimum, w, at, first, AROUND)
        width.append(np.minimum(w, within(np.maximum, within(np.minimum, w, at, first, GAP), at, first, GAP)))
        print("free to one side: median %.1f m, less than 4 m on %.1f percent" % (np.median(width[-1]), 100 * np.mean(width[-1] < 4)))

    names = sorted({x[2] for x in net if x[2]})
    number = {k: i + 1 for i, k in enumerate(names)}
    # neighbours in the file are neighbours in the city: smaller differences, smaller file
    order = sorted(range(len(net)), key=lambda i: (int(net[i][0][0][0] // 512), int(net[i][0][0][1] // 64), net[i][0][0][0]))
    begin = np.cumsum(n) - n
    P, W, E = [], [], []
    for i in order:
        a, b = begin[i], begin[i] + n[i]
        k = a + np.array(simplify(p[a:b], at[a:b], width[0][a:b], width[1][a:b]))
        for q in range(0, len(k) - 1, 254):                        # the number of points must fit into a byte
            m = k[q:q + 255]
            P.append(np.column_stack((p[m, 0] / XZ, -p[m, 1] / XZ)))
            W.append([[np.floor(v[u:o + 1].min() / WIDTH) for v in width] for u, o in zip(m, np.append(m[1:], m[-1]))])
            E.append((len(m) + 256 * int(net[i][1]), number.get(net[i][2], 0)))
    P = np.round(np.concatenate(P)).astype(np.int16)
    W = np.concatenate(W).astype(np.uint8).T.reshape(-1)
    size, raw = container.write(out, {"names": names, "reach": REACH}, {"p": (P, "delta"), "w": W, "e": (np.array(E, np.uint16), "delta")})
    print(f"{out}: {len(E)} edges, {len(P)} points, {len(names)} names, {size / 1000:.0f} kB packed, {raw / 1000:.0f} kB raw")


if __name__ == "__main__":
    main()
