"""Pits and humps in streets and squares: errors of the measured heights that no wall, stair or bridge explains.  python terrain_level.py  -> BUILD/terrain_level.pkl

A paved place runs off to somewhere.  Closed hollows and closed mounds that touch paved ground are therefore faults of the terrain: houses and trees that were not
taken out of the satellites' heights, ends of streets.  Each one is replaced by the smooth surface that joins the ground around it.  Left as they are: what lies
under a bridge, at a landmark or beside water, what a retaining wall holds, what stairs lead down to or up to, and everything larger than a small square.

The file is a list of (east, north of the first value, float [rows to the north, columns to the east]): what is added to the terrain, every CELL metres; packlib.Terrain reads it.
Runs after terrain_strips.py; everything that asks for heights must be packed again after it.
"""
import functools
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import rasterio.features
import scipy.ndimage as nd
import shapely
from rasterio.transform import from_origin
import scipy.sparse.csgraph
from scipy import sparse
from scipy.sparse.linalg import spsolve
from skimage.morphology import reconstruction

import packlib as P

OUT = P.BUILD / P.LEVEL_FILE
CELL = P.LEVEL_CELL                                                # metres
MARGIN = 50                                                        # cells around a region, so that a hollow on its border is seen as a whole
DEEP, SEEN, RIM = 0.45, 0.30, 0.20                                 # metres: least depth of a fault, depth that counts for its area, depth at which it begins
LEAST = 16.0                                                       # square metres of paved ground in it
LARGEST = {1: 2500.0, -1: 1200.0}                                  # square metres of a hollow, of a mound
NEAR = 12.0                                                        # metres to a bridge or the way under it
STEP = 0.17                                                        # metres that one stair rises
PAVED = ("road", "sidewalk", "plaza", "setts", "tram_paved", "tram_grass", "parking", "concrete", "court")


def hollows(h):
    """How deep each point lies under the level at which water would run off; the edge of the grid is open."""
    top = np.full_like(h, h.max())
    top[0], top[-1], top[:, 0], top[:, -1] = h[0], h[-1], h[:, 0], h[:, -1]
    return reconstruction(top, h, method="erosion") - h


def joined(h, area):
    """The heights with those in `area` replaced by the smooth surface through its rim."""
    j, i = np.nonzero(area)
    number = np.full(h.shape, -1)
    number[j, i] = np.arange(len(j))
    rows, cols, rhs = [], [], np.zeros(len(j))
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        k = number[j + dj, i + di]
        inside = k >= 0
        rows.append(np.flatnonzero(inside)), cols.append(k[inside])
        rhs[~inside] += h[j + dj, i + di][~inside]
    A = sparse.diags(np.full(len(j), 4.0)) - sparse.coo_matrix((np.ones(sum(map(len, rows))), (np.concatenate(rows), np.concatenate(cols))), (len(j), len(j)))
    out = h.copy()
    out[j, i] = spsolve(A.tocsc(), rhs)
    return out


def faults(h, paved):
    """[(True where the fault lies, its depth)] in a grid of heights"""
    out = []
    for sign, largest in LARGEST.items():
        v = hollows(sign * h)
        seen, _ = nd.label(v > SEEN)
        whole, _ = nd.label(v > RIM)
        for k, box in enumerate(nd.find_objects(seen), 1):
            a = seen[box] == k
            on = a & paved[box]
            if on.sum() * CELL ** 2 < LEAST or a.sum() * CELL ** 2 > largest or v[box][on].max() < DEEP:
                continue
            area = nd.binary_dilation(whole == whole[box][a][0], iterations=2)
            area[[0, -1]] = area[:, [0, -1]] = False
            out.append((area, float(v[box][on].max())))
    return out


@functools.lru_cache(maxsize=1)
def world():
    import ground_decks
    terrain = P.Terrain(level=False)
    with open(P.BUILD / "terrain_strips.pkl", "rb") as f:
        under = [shapely.LineString(np.asarray(x["line"])[:, :2]) for x in pickle.load(f) if x["what"] == "under" and len(x["line"]) > 1]
    keep = under + [d["outline"] for d in ground_decks.load()["deck"]] + [p for p, _ in terrain.pads] + P.landmark_ground("cut")
    return terrain, shapely.STRtree(keep)


def explained(place, depth, part, keep):
    """Is there a reason for the hollow or mound at this place?"""
    if len(keep.query(place, predicate="dwithin", distance=NEAR)):
        return True
    if any(shapely.intersects(g, place) for g in part["poly"].get("water", [])):
        return True
    if any(w["kind"] in ("retaining", "city_wall") and len(w["line"]) > 1 and shapely.intersects(shapely.LineString(np.asarray(w["line"])[:, :2]), place) for w in part["wall"]):
        return True
    stairs = [x["count"] or 0 for x in part["steps"] if shapely.intersects(shapely.LineString(np.asarray(x["line"])[:, :2]), place)]
    return max(stairs, default=0) * STEP > 0.6 * depth


def region(r):
    from pack_ground import load_part
    terrain, keep = world()
    (rx, rn), part = r, load_part(*r)
    k = int(P.REGION / CELL) + 2 * MARGIN + 1
    e0, n0 = rx * P.REGION - MARGIN * CELL, rn * P.REGION - MARGIN * CELL
    h = terrain.height(*np.meshgrid(e0 + np.arange(k) * CELL, n0 + np.arange(k) * CELL))
    ground = [g for c in PAVED for g in part["poly"].get(c, [])]
    if not ground:
        return r, []
    paved = rasterio.features.rasterize(((g, 1) for g in ground), out_shape=(k, k), transform=from_origin(e0 - CELL / 2, n0 + (k - 0.5) * CELL, CELL, CELL))[::-1] > 0
    out = []
    for area, depth in faults(h, paved):
        j, i = np.nonzero(area)
        e, n = e0 + i * CELL, n0 + j * CELL
        if (int(e.mean() // P.REGION), int(n.mean() // P.REGION)) != (rx, rn) or explained(shapely.multipoints(np.column_stack([e, n])).convex_hull, depth, part, keep):
            continue
        a, b, c, d = j.min() - 1, j.max() + 2, i.min() - 1, i.max() + 2
        out.append((e0 + c * CELL, n0 + a * CELL, (joined(h, area) - h)[a:b, c:d].astype(np.float32), depth))
    return r, out


def apart(patches):
    """One patch out of those that share a cell of the grid of the terrain, because packlib.Level knows one patch for each cell."""
    cells = lambda x: [int((v - o) // P.Terrain.STEP) + s for v, o, s in ((x[0], P.Terrain.E0, 0), (x[1], P.Terrain.N0, 0), (x[0] + x[2].shape[1] * CELL, P.Terrain.E0, 1), (x[1] + x[2].shape[0] * CELL, P.Terrain.N0, 1))]
    box = shapely.STRtree(shapely.box(*np.array([cells(x) for x in patches], float).T))
    link = sparse.coo_matrix((np.ones(len(box.query(box.geometries)[0])), box.query(box.geometries)), (len(patches),) * 2)
    count, group = sparse.csgraph.connected_components(link)
    out = []
    for k in range(count):
        g = [patches[i] for i in np.flatnonzero(group == k)]
        e0, n0 = min(x[0] for x in g), min(x[1] for x in g)
        a = np.zeros((int(max(x[1] + x[2].shape[0] * CELL for x in g) - n0) // int(CELL), int(max(x[0] + x[2].shape[1] * CELL for x in g) - e0) // int(CELL)), np.float32)
        for e, n, d in g:
            j, i = int((n - n0) / CELL), int((e - e0) / CELL)
            a[j:j + d.shape[0], i:i + d.shape[1]] += d
        out.append((e0, n0, a))
    return out


def main():
    todo = P.regions()
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        found = [x for _, a in sorted(pool.imap_unordered(region, todo)) for x in a]
    with open(OUT, "wb") as f:
        pickle.dump(apart([x[:3] for x in found]), f)
    found.sort(key=lambda x: -x[3])
    print(f"{len(found)} pits and humps, {sum((x[2] != 0).sum() for x in found) * CELL ** 2:.0f} m2; the deepest:",
          ", ".join(f"{x[3]:.1f} m at {x[0] + x[2].shape[1] * CELL / 2:.0f},{-(x[1] + x[2].shape[0] * CELL / 2):.0f}" for x in found[:8]))
    print("regions:", " ".join(f"{a},{b}" for a, b in sorted({(int((x[0] + x[2].shape[1] * CELL / 2) // P.REGION), int((x[1] + x[2].shape[0] * CELL / 2) // P.REGION)) for x in found})))


if __name__ == "__main__":
    main()
