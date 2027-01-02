"""Walks over the packed ground of the whole city by numbers and names the worst places.  It changes nothing.

  steep   paved ground steeper than STEEP, joined to places
  open    steps between neighbouring pieces of ground without a vertical face between them: there one sees through the ground
  high    steps higher than HIGH beside a carriageway: quay walls and platforms, but also faults
  undersides   corners of the undersides of bridges that have two heights: such a sheet is twisted and stands out of the road; a few are right, where two bridges share a corner
  doors   height of the pavement before the doors of houses over the floor behind them

Waves along the streets: terrain_waves.py.  Pits and humps: terrain_level.py finds and levels them.

    python pack_ground_check.py [processes]        reads BUILD/pack/ground of the regions in BUDAPEST_REGIONS, or of all
"""
import sys
from multiprocessing import Pool

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import ground_look
import pack_buildings
import pack_ground
import packlib as P

STEEP = 0.45                                                       # rise over run: the steepest streets of Buda have 0.3
HIGH = 0.6                                                         # m: a railway platform is 0.55 m high
TWIST = 0.15                                                       # m between two heights of one corner of an underside
SMALL = 0.03                                                       # m: lower steps without a face cannot be seen
TOGETHER = 6.0                                                     # m between parts of one place
PAVED = ("road", "sidewalk", "plaza", "setts", "path", "tram_paved", "parking", "concrete", "court")
BANK = ("masonry", "grass", "scrub")                                # looks that ground_slopes.py gives to steep ground
BEFORE = 0.6                                                       # m before a door
PAVEMENT = 0.12                                                    # m over the carriageway, as pack_buildings.ground_level has it
SHOWN = 15


def mesh(rx, rn):
    """-> corners of the triangles [n, 3, (x cm, z cm, y cm)] relative to the region, class, kind, look"""
    with np.load(P.part_dir("ground") / f"r_{rx}_{rn}.npz") as d:
        v, i, tiles = d["gv"].astype(np.int64), d["gi"].astype(np.int64), d["tiles"]
    i += np.repeat(tiles[:, 0], tiles[:, 3])
    f = i.reshape(-1, 3)
    p = np.column_stack([v[:, :2] * round(P.XY_UNIT * 100), v[:, 2] & 0xffff])
    code = v[f[:, 0], 4] & 0xffff
    return p[f], code & 0xff, code >> 8, v[f[:, 0], 5] & 0xff


def steps(tri, code, face):
    """Edges on the map that two surface triangles share at different heights -> [x, z, step in cm, has a face, a carriageway is beside it]"""
    a, b = tri[:, [0, 1, 2]].reshape(-1, 3), tri[:, [1, 2, 0]].reshape(-1, 3)
    turn = (a[:, 0] > b[:, 0]) | (a[:, 0] == b[:, 0]) & (a[:, 1] > b[:, 1])
    a, b = np.where(turn[:, None], b, a), np.where(turn[:, None], a, b)
    key = np.column_stack([a[:, :2], b[:, :2]])
    order = np.lexsort(key.T)
    key, a, b, c = key[order], a[order], b[order], np.repeat(code, 3)[order]
    same = np.flatnonzero((key[1:] == key[:-1]).all(1))
    high = np.maximum(np.abs(a[same, 2] - a[same + 1, 2]), np.abs(b[same, 2] - b[same + 1, 2]))
    k = same[high > SMALL * 100]
    p, q = face[:, [0, 1, 2]].reshape(-1, 3)[:, :2], face[:, [1, 2, 0]].reshape(-1, 3)[:, :2]
    walls = {tuple(x) for x in np.concatenate([np.column_stack([p, q]), np.column_stack([q, p])])}
    road = P.GROUND_CODE["road"]
    return np.column_stack([(key[k, 0] + key[k, 2]) / 2, (key[k, 1] + key[k, 3]) / 2, high[high > SMALL * 100],
                            [tuple(x) in walls for x in key[k]], (c[k] == road) | (c[k + 1] == road)]).reshape(-1, 5)


def undersides(tri, kind):
    """-> [x, z, spread of the heights in cm] of each corner of the undersides of bridges"""
    p = tri[(kind & pack_ground.UNDERSIDE > 0) & (kind & pack_ground.VERTICAL == 0)].reshape(-1, 3)
    p = p[np.lexsort((p[:, 2], p[:, 1], p[:, 0]))]
    first = np.flatnonzero(np.r_[True, (p[1:, :2] != p[:-1, :2]).any(1)][:len(p)])
    return np.column_stack([p[first, :2], p[np.r_[first[1:], len(p)][:len(first)] - 1, 2] - p[first, 2]])


def region(r):
    tri, code, kind, look = mesh(*r)
    top = (kind == 0) & (code != P.GROUND_CODE["water"])
    at = np.array([(r[0] + 0.5) * P.REGION, -(r[1] + 0.5) * P.REGION])
    s = steps(tri[top], code[top], tri[(kind & 3) == 1])
    s[:, :2] = s[:, :2] / 100 + at
    u = undersides(tri, kind).astype(float)
    u[:, :2] = u[:, :2] / 100 + at
    t = tri[top & np.isin(code, [P.GROUND_CODE[k] for k in PAVED]) & ~np.isin(look, [ground_look.NAMES.index(k) for k in BANK])] / 100
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    flat = np.abs(n[:, 2]) / 2
    slope = np.hypot(n[:, 0], n[:, 1]) / np.maximum(np.abs(n[:, 2]), 1e-9)
    steep = slope > STEEP
    return s, np.column_stack([t[steep, :, :2].mean(1) + at, flat[steep], slope[steep]]), flat.sum(), u


def places(p, weight):
    """Joins points [n, 2] that are close together -> [(sum of the weights, x, z)], heaviest first"""
    pair = cKDTree(p).query_pairs(TOGETHER, output_type="ndarray")
    n, label = connected_components(coo_matrix((np.ones(len(pair)), pair.T), (len(p), len(p))), directed=False)
    sums = np.bincount(label, weight, n)
    return [(sums[k], *np.average(p[label == k], axis=0, weights=weight[label == k])) for k in np.argsort(-sums)[:SHOWN]], n


def doors():
    """Pavement before each door minus floor 0 of its house, x, z"""
    d, wall, terrain = P.load("objects.pkl")["door"], P.load("walls.pkl"), P.Terrain()
    house = {b["id"]: b for b in P.load("buildings.pkl")}
    way = np.radians(d["dir"])
    ground = terrain.height(d["e"] + BEFORE * np.sin(way), d["n"] + BEFORE * np.cos(way)) + PAVEMENT
    floor = {k: pack_buildings.ground_level(house[k], wall.get(k, []), terrain) for k in set(d["building"].astype(str))}
    return np.column_stack([ground - np.array([floor[k] for k in d["building"].astype(str)]), d["e"], -d["n"]])


def show(title, rows):
    print(title)
    for value, x, z in rows:
        print(f"    {value:8.2f}  at x {x:7.0f}  z {z:7.0f}")


def main():
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 1) as pool:
        s, steep, area, under = zip(*pool.map(region, P.regions(), chunksize=4))
    s, steep = np.concatenate(s), np.concatenate(steep)
    worst, n = places(steep[:, :2], steep[:, 2])
    show(f"steep: {steep[:, 2].sum():.0f} m2 of {sum(area) / 1e4:.0f} ha of paved ground in {n} places; the largest (m2):", worst)
    gap = s[s[:, 3] == 0]
    show(f"open: {len(gap)} edges of {len(s)} steps have no vertical face; the highest (m):", [(h / 100, x, z) for x, z, h, *_ in gap[np.argsort(-gap[:, 2])][:SHOWN]])
    high = s[(s[:, 2] > HIGH * 100) & (s[:, 4] == 1)]
    show(f"high: {len(high)} edges beside carriageways; the highest (m):", [(h / 100, x, z) for x, z, h, *_ in high[np.argsort(-high[:, 2])][:SHOWN]])
    u = np.concatenate(under)
    bad = u[u[:, 2] > TWIST * 100]
    show(f"undersides: {len(bad)} of {len(u)} corners have two heights more than {TWIST} m apart; the worst (m):", [(h / 100, x, z) for x, z, h in bad[np.argsort(-bad[:, 2])][:SHOWN]])
    d = doors()
    show("doors: " + ", ".join(f"{(np.abs(d[:, 0]) > m).sum()} of {len(d)} more than {m} m off" for m in (0.5, 1, 2)) + "; the worst (m):", d[np.argsort(-np.abs(d[:, 0]))][:SHOWN])


if __name__ == "__main__":
    main()
