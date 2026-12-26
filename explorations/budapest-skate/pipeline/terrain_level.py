"""Errors of the measured heights in streets and squares.  python terrain_level.py [processes]  -> BUILD/terrain_level.npz

Pits and humps.  A paved place runs off to somewhere.  Closed hollows and closed mounds that touch paved ground are therefore faults of the terrain: houses and trees that
were not taken out of the satellites' heights, ends of streets.  Each one is replaced by the smooth surface that joins the ground around it.  Left as they are: what lies
under a bridge, at a landmark or beside water, what a retaining wall holds, what stairs lead down to or up to, and everything larger than a small square.

The file holds for some cells of the terrain (8 m) what is added at 5 x 5 points; packlib.Terrain reads it.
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
AROUND = 3                                                          # cells around a fault that are laid anew too: on a slope its upper side reaches further than the water in it would
LEAST_ADDED = 0.02                                                 # metres
PAVEMENT, KNOWN = 1, 2                                             # bits: a point on paved ground, a point in a packed region
CREASE = 0.12                                                       # metres in 4 m that the new surface may have; beyond that it must be smoother than the old one
NEAR = 12.0                                                        # metres to a bridge or the way under it
STEP = 0.17                                                        # metres that one stair rises
PAVED = ("road", "sidewalk", "plaza", "setts", "tram_paved", "tram_grass", "parking", "concrete", "court")


def hollows(h):
    """How deep each point lies under the level at which water would run off; the edge of the grid is open."""
    top = np.full_like(h, h.max())
    top[0], top[-1], top[:, 0], top[:, -1] = h[0], h[-1], h[:, 0], h[:, -1]
    return reconstruction(top, h, method="erosion") - h


# The bending of a thin plate: weights of the cells around one, which add up to nothing on every even slope.
PLATE = {(0, 0): 20, **{k: -8 for k in ((0, 1), (0, -1), (1, 0), (-1, 0))}, **{k: 2 for k in ((1, 1), (1, -1), (-1, 1), (-1, -1))}, **{k: 1 for k in ((0, 2), (0, -2), (2, 0), (-2, 0))}}


def joined(h, area):
    """The heights with those in `area` replaced by a thin plate that goes on at its rim in height and in slope: a surface that only met the rim in height left creases."""
    j, i = np.nonzero(area)
    number = np.full(h.shape, -1)
    number[j, i] = np.arange(len(j))
    rows, cols, weights, rhs = [], [], [], np.zeros(len(j))
    for (dj, di), w in PLATE.items():
        k = number[j + dj, i + di]
        inside = k >= 0
        rows.append(np.flatnonzero(inside)), cols.append(k[inside]), weights.append(np.full(inside.sum(), float(w)))
        rhs[~inside] -= w * h[j + dj, i + di][~inside]
    A = sparse.coo_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))), (len(j), len(j)))
    out = h.copy()
    out[j, i] = spsolve(A.tocsc(), rhs)
    return out


def crease(h, area):
    """Largest height of a point in the area over the mean of the points two cells before and behind it."""
    j, i = np.nonzero(area)
    return max(np.abs(h[j, i] - (h[j + 2 * dj, i + 2 * di] + h[j - 2 * dj, i - 2 * di]) / 2).max() for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)))


def faults(h, paved):
    """[(True where the fault lies, its depth, 1 for a hollow or -1 for a mound)] in a grid of heights"""
    out = []
    for sign, largest in LARGEST.items():
        v = hollows(sign * h)
        seen, _ = nd.label(v > SEEN)
        whole, _ = nd.label(v > RIM)
        done = set()                                               # one fault can have several deep places
        for k, box in enumerate(nd.find_objects(seen), 1):
            a = seen[box] == k
            on = a & paved[box]
            if on.sum() * CELL ** 2 < LEAST or a.sum() * CELL ** 2 > largest or v[box][on].max() < DEEP or whole[box][a][0] in done:
                continue
            done.add(whole[box][a][0])
            area = nd.binary_dilation(whole == whole[box][a][0], iterations=AROUND)
            area[[0, 1, -2, -1]] = area[:, [0, 1, -2, -1]] = False
            out.append((area, float(v[box][on].max()), sign))
    return out


def explained(place, depth, sign, part, keep):
    """Is there a reason for the hollow (sign 1) or mound (-1) at this place?  The stairs of a metro station lead down from the street: they explain no mound."""
    if len(keep.query(place, predicate="dwithin", distance=NEAR)):
        return True
    if any(shapely.intersects(g, place) for g in part["poly"].get("water", [])):
        return True
    if any(len(w["line"]) > 1 and shapely.intersects(g, place) for w, g in zip(part["wall"], held(part))):
        return True
    stairs = [x["count"] or 0 for x in part["steps"] if not (sign < 0 and x["under"]) and shapely.intersects(line(x), place)]
    return max(stairs, default=0) * STEP > 0.6 * depth


def line(x):
    return shapely.LineString(np.asarray(x["line"])[:, :2])


def held(part):
    """The walls that hold back the ground, None for the others"""
    return [line(w) if w["kind"] in ("retaining", "city_wall") and len(w["line"]) > 1 else None for w in part["wall"]]


@functools.lru_cache(maxsize=1)
def world():
    import ground_decks
    terrain = P.Terrain(level=False)
    with open(P.BUILD / "terrain_strips.pkl", "rb") as f:
        under = [shapely.LineString(np.asarray(x["line"])[:, :2]) for x in pickle.load(f) if x["what"] == "under" and len(x["line"]) > 1]
    return terrain, shapely.STRtree(under + [d["outline"] for d in ground_decks.load()["deck"]] + [p for p, _ in terrain.pads] + P.landmark_ground("cut"))


# ---- the whole city as one grid of points, CELL apart; its first point is the corner of the region LOW ----
ACROSS = round(P.REGION / CELL)
LOW = np.array(P.regions()).min(0) if P.regions() else None
SIZE = tuple((np.array(P.regions()).max(0) - LOW + 1)[::-1] * ACROSS)
HEIGHTS, CODES = P.BUILD / "terrain_level_h.tmp", P.BUILD / "terrain_level_c.tmp"


def city(path, kind, mode="r+"):
    return np.memmap(path, kind, mode, shape=SIZE)


def look(r):
    """Writes heights and kinds of ground of a region into the grids of the city."""
    from pack_ground import load_part
    terrain, part, (e0, n0) = world()[0], load_part(*r), np.array(r) * P.REGION
    at = np.arange(ACROSS) * CELL
    ground = [(g, PAVEMENT) for c in PAVED for g in part["poly"].get(c, [])] or [(shapely.Point(e0, n0), 0)]
    i, j = (np.array(r) - LOW) * ACROSS
    here = slice(j, j + ACROSS), slice(i, i + ACROSS)
    city(HEIGHTS, np.float32)[here] = terrain.height(*np.meshgrid(e0 + at, n0 + at))
    city(CODES, np.uint8)[here] = KNOWN | rasterio.features.rasterize(ground, out_shape=(ACROSS, ACROSS), transform=from_origin(e0 - CELL / 2, n0 + (ACROSS - 0.5) * CELL, CELL, CELL))[::-1]


def window(r):
    """Heights and kinds of ground of a region with MARGIN points around it"""
    i, j = (np.array(r) - LOW) * ACROSS - MARGIN
    k = ACROSS + 2 * MARGIN + 1
    a, b, c, d = max(j, 0), min(j + k, SIZE[0]), max(i, 0), min(i + k, SIZE[1])
    pad = ((a - j, j + k - b), (c - i, i + k - d))
    h, code = (np.pad(np.asarray(city(p, t)[a:b, c:d]), pad) for p, t in ((HEIGHTS, np.float32), (CODES, np.uint8)))
    e, n = np.array(r)[:, None] * P.REGION + (np.arange(k) - MARGIN) * CELL
    m = np.nonzero(code == 0)                                      # outside of the packed regions only the grid is known
    h[m] = world()[0]._sample(world()[0].h, e[m[1]], n[m[0]])
    return h.astype(float), code, e, n


def pits(r):
    """[(first row, first column, what is to be added, depth, east, north)] in the grid of the city"""
    from pack_ground import load_part
    part, tree = load_part(*r), world()[1]
    h, code, e, n = window(r)
    paved, out = code & PAVEMENT > 0, []
    for area, depth, sign in faults(h, paved):
        j, i = np.nonzero(area)
        place = shapely.multipoints(np.column_stack([e[i], n[j]]))
        if (int(e[i].mean() // P.REGION), int(n[j].mean() // P.REGION)) != tuple(r) or explained(place.convex_hull, depth, sign, part, tree):
            continue
        flat = joined(h, area)
        wide = nd.binary_dilation(area, iterations=2) & paved
        wide[[0, 1, -2, -1]] = wide[:, [0, 1, -2, -1]] = False
        if crease(flat, wide) > max(crease(h, wide), CREASE):              # the ground around it is too uneven: a wide pit is better than a crease
            continue
        a, b, c, d = j.min(), j.max() + 1, i.min(), i.max() + 1
        at = (np.array(r) - LOW) * ACROSS - MARGIN
        out.append((at[1] + a, at[0] + c, (flat - h)[a:b, c:d], depth, e[i].mean(), n[j].mean()))
        h = flat                                                   # two faults side by side share a part of their rims
    return out


def cells(add):
    """Cells of the terrain where something is added: [m, 2] column and row, [m, 5, 5].  add: grid of the city"""
    k, T = round(P.Terrain.STEP / CELL), P.Terrain
    a = np.lib.stride_tricks.sliding_window_view(np.pad(add, (0, 1)), (k + 1, k + 1))[::k, ::k]
    touched = np.add.reduceat(np.add.reduceat(np.pad(np.abs(add) > LEAST_ADDED, (0, 1)), np.arange(0, add.shape[0], k), 0), np.arange(0, add.shape[1], k), 1) > 0
    y, x = np.nonzero(nd.binary_dilation(touched))
    first = round((LOW[0] * P.REGION - T.E0) / T.STEP), round((LOW[1] * P.REGION - T.N0) / T.STEP)
    return np.column_stack([x + first[0], y + first[1]]), a[y, x].astype(np.float32)


def main():
    regions = P.regions()
    for path, kind in ((HEIGHTS, np.float32), (CODES, np.uint8)):
        city(path, kind, "w+")
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 1) as pool:
        pool.map(look, regions, chunksize=4)
        found = [x for l in pool.map(pits, regions, chunksize=4) for x in l]
    HEIGHTS.unlink(), CODES.unlink()
    added = np.zeros(SIZE, np.float32)
    for j, i, a, *_ in found:
        j0, i0 = max(j, 0), max(i, 0)
        part = a[j0 - j:, i0 - i:][:SIZE[0] - j0, :SIZE[1] - i0]
        added[j0:j0 + part.shape[0], i0:i0 + part.shape[1]] += part
    cell, add = cells(added)
    np.savez_compressed(OUT, cell=cell.astype(np.int16), add=add)
    found.sort(key=lambda x: -x[3])
    print(f"{len(found)} pits and humps in {len(cell)} cells of {P.Terrain.STEP:.0f} m; the deepest: " + ", ".join(f"{x[3]:.1f} m at {x[4]:.0f},{-x[5]:.0f}" for x in found[:8]))


if __name__ == "__main__":
    main()
