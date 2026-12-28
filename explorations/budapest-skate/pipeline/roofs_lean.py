"""From where each part of the aerial photograph of 2016 was taken.  python roofs_lean.py   (after "ortho.py fetch" and buildings.pkl; about 20 minutes, most of them for step 1, which is kept)

The ground of the photograph is in its right place, but whatever is high leans away from the point of the ground above which the aircraft was: a roof h metres above the ground stands at
    p + h * lean,   lean = (p - centre) / FLIGHT.
The picture of the city is put together from some ninety photographs.  So the lean grows evenly inside one of them, with the same steepness in all, and jumps at the seams.  At their edges a roof of 20 m stands 7 m
beside its outline, which is more than half the depth of a wing.  Nobody tells the centres and the seams; they are found from the picture itself:

1  edges()      For every high house: how well does its outline lie on edges of the picture when it is moved by so many pixels to the side?  One small map for each house (cpp/roofs_lean.cpp).
2  centres()    A centre is right if it puts the outlines of thousands of houses on edges at the same time.  The houses of a cell of 256 m vote together for a lean, and so for a centre; the smallest set of centres
                that explains the votes of all cells is taken.
3  seams()      Which photograph shows a house?  The one that puts the houses around it on edges best.

Writes BUILD/roofs_cache/lean.npz, arrays in the order of buildings.pkl: photo (number of the photograph, -1: no picture), lean [n, 2] (m to the east and north for each m of height); and middle [p, 2], the centres.
Found on 28 December 2026: 93 centres; the aircraft flew in strips from east to west, 4.1 km apart, and took a photograph every 1.3 km.  235,762 of 241,129 houses are on the picture.
The single house may still be somewhere else, because its height is guessed or its outline in the map is off: roofs_look.py looks for it.
"""
import ctypes
import os
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as nd
import shapely

import common
import ortho
import packlib as P

CACHE = P.BUILD / "roofs_cache"
OUT, EDGES = CACHE / "lean.npz", CACHE / "edges"
SOURCE, LIBRARY = Path(__file__).with_name("cpp") / "roofs_lean.cpp", P.BUILD / "bin" / "roofs_lean.so"
YEAR, PIXEL = 2016, ortho.FINE
BLOCK, MARGIN = common.REGION, 80.0        # m, the pictures are read in squares of this size with this much around them
STEEPEST = 0.45          # the largest lean that is looked for; the photographs overlap, so their outer parts are not used
STEP, SHORTEST = 0.5, 0.8                  # m between two points of an outline; shorter sides are left out
SOFT, FAINT = 0.7, 6.0                     # pixels, blur before the slope of the brightness is taken; a slope of so many grey values counts half: a strong edge is not worth more than several plain ones
TALLER = (1.35, 3.0)     # a house may be this many times and this many metres higher than buildings.pkl says
CELL, LEAN_STEP = 256.0, 0.02              # m, cells that vote; steps of the lean
LEANS = np.arange(-23, 24) * LEAN_STEP
VOTERS = (5.5, 60.0)     # m, m2: eaves and area of the houses that vote; low ones hardly lean, small ones have few edges
FLIGHT = 5600.0          # m above the ground.  Measured: sum of the votes for the four strongest centres 1.67, 1.73, 1.76, 1.77, 1.76, 1.72 for 4600, 5000, 5400, 5800, 6200, 6600 m
CENTRE_STEP = 100.0      # m
HALF = (1100.0, 2500.0)  # m, how far a photograph is used at most to the east and north of its centre: the aircraft flew from east to west, took one every 1.3 km, and the strips lie 4.1 km apart
APART = (800.0, 1500.0)  # m, two centres are not nearer to each other than this both ways
LEAST_WIN = 25.0         # standard deviations that a further centre must win in all cells together
SEAM_CELL, SEAM_BLUR = 32.0, 70.0          # m
NEARER = 60.0            # votes that a house at the far end of a photograph loses against one in its middle: decides where all houses are low


def library():
    """Compiled again when the source is newer."""
    if not LIBRARY.exists() or LIBRARY.stat().st_mtime < SOURCE.stat().st_mtime:
        LIBRARY.parent.mkdir(parents=True, exist_ok=True)
        part = LIBRARY.with_suffix(f".{os.getpid()}")                # another process may be using the old one
        subprocess.run(["g++", "-O3", "-ffast-math", "-shared", "-fPIC", "-std=c++17", "-o", str(part), str(SOURCE)], check=True)
        part.rename(LIBRARY)
    return ctypes.CDLL(str(LIBRARY))


# ------------------------------------------------------------------------------------------------ 1 edges

def covered():
    """What the sheets of the photograph cover, in our coordinates."""
    out = []
    for _, left, bottom, right, top in ortho.pictures(YEAR):
        lon, lat = ortho._to_eov.transform([left, right, right, left], [bottom, bottom, top, top], direction="INVERSE")
        out.append(shapely.Polygon(np.column_stack(common.to_local(np.array(lon), np.array(lat)))))
    return shapely.union_all(out).buffer(0.5)


def outline_points(polys):
    """Points along the outlines [n, 4]: east, north, direction across the wall; and the number of the first point of each house."""
    points, count = [], []
    for p in polys:
        n = 0
        for ring in (p.exterior, *p.interiors):
            x = np.asarray(ring.coords)[:, :2]
            d = np.diff(x, axis=0)
            length = np.hypot(*d.T)
            ok = length > SHORTEST
            x, d, length = x[:-1][ok], d[ok], length[ok]
            k = np.maximum(1, np.round(length / STEP).astype(int))
            i = np.repeat(np.arange(len(k)), k)
            t = (np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k) + 0.5) / k[i]
            u = d[i] / length[i][:, None]
            points.append(np.column_stack([x[i] + d[i] * t[:, None], u[:, 1], -u[:, 0]]))
            n += len(i)
        count.append(n)
    return np.concatenate(points), np.r_[0, np.cumsum(count)].astype(np.int64)


def slopes(rgb):
    """Slope of the brightness to the right and down, of length 0 to 1."""
    grey = cv2.GaussianBlur(rgb.astype(np.float32) @ np.float32([0.30, 0.55, 0.15]), (0, 0), SOFT)
    x, y = (cv2.Sobel(grey, cv2.CV_32F, *way, ksize=3) / 8 for way in ((1, 0), (0, 1)))
    size = np.hypot(x, y) + FAINT
    return np.ascontiguousarray(x / size), np.ascontiguousarray(y / size)


def reach_of(eave):
    """How far the outline is moved, pixels."""
    far = STEEPEST * (TALLER[0] * eave + TALLER[1]) + 1.6
    return np.minimum(np.ceil(far / PIXEL), int((MARGIN - 8) / PIXEL)).astype(np.int32)


def edges(polys, eave, voters):
    """Maps of the voters, a file for each block.  Blocks that are there already are kept."""
    EDGES.mkdir(parents=True, exist_ok=True)
    cpp, centre = library(), shapely.centroid(polys)
    e, n = shapely.get_x(centre), shapely.get_y(centre)
    be, bn = np.floor(e / BLOCK).astype(int), np.floor(n / BLOCK).astype(int)
    good = voters & shapely.contains(covered(), centre)
    pointer = lambda a: np.ascontiguousarray(a).ctypes.data_as(ctypes.c_void_p)
    for i, j in sorted(set(zip(be[good].tolist(), bn[good].tolist()))):
        path = EDGES / f"{i}_{j}.npz"
        if path.exists():
            continue
        k = np.flatnonzero(good & (be == i) & (bn == j))
        left, top = i * BLOCK - MARGIN, (j + 1) * BLOCK + MARGIN
        gx, gy = slopes(ortho.crop(left, top - BLOCK - 2 * MARGIN, left + BLOCK + 2 * MARGIN, top, PIXEL, YEAR))
        q, first = outline_points(polys[k])
        q = np.column_stack([(q[:, 0] - left) / PIXEL - 0.5, (top - q[:, 1]) / PIXEL - 0.5, q[:, 2], -q[:, 3]]).astype(np.float32)
        reach = reach_of(eave[k])
        size = (2 * reach.astype(np.int64) + 1) ** 2
        at = np.cumsum(size) - size
        out = np.zeros(size.sum(), np.uint8)
        cpp.outlines_on_edges(pointer(gx), pointer(gy), gx.shape[1], gx.shape[0], len(k), pointer(first), pointer(q), pointer(reach), pointer(at), out.ctypes.data_as(ctypes.c_void_p))
        np.savez(path, house=k, reach=reach, at=at, map=out, points=np.diff(first))
        print(f"edges {i},{j}: {len(k)} houses", flush=True)


class Maps:
    """The maps of all houses.  score(k, de, dn): how well house k lies on edges when it is moved by so many metres, in standard deviations of its own map."""

    def __init__(self, n):
        self.of, self.points = np.full(n, None, object), np.zeros(n)
        for f in sorted(EDGES.glob("*.npz")):
            with np.load(f) as z:
                m = z["map"]
                for house, reach, at, points in zip(z["house"], z["reach"], z["at"], z["points"]):
                    side = 2 * reach + 1
                    a = cv2.GaussianBlur(m[at:at + side * side].reshape(side, side).astype(np.float32), (0, 0), 1.0)
                    self.of[house], self.points[house] = (a - a.mean()) / (a.std() + 1e-3), points
        self.have = np.array([x is not None for x in self.of])

    def score(self, k, de, dn):
        a = self.of[k]
        r, last = a.shape[0] // 2, a.shape[0] - 1
        x, y = np.asarray(de) / PIXEL + r, r - np.asarray(dn) / PIXEL
        inside = (x >= 0) & (x <= last) & (y >= 0) & (y <= last)
        i, j = np.clip(x.astype(int), 0, last - 1), np.clip(y.astype(int), 0, last - 1)
        fx, fy = np.clip(x - i, 0, 1), np.clip(y - j, 0, 1)
        v = (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy
        return np.where(inside, v, 0.0)


# ------------------------------------------------------------------------------------------------ 2 centres

def votes(maps, e, n, eave, voters):
    """For each cell the sum of the scores of its houses for every lean in its middle: places [c, 2], sums [c, lean north, lean east], in standard deviations."""
    lean_e, lean_n = np.meshgrid(LEANS, LEANS)
    out = {}
    for k in np.flatnonzero(voters & maps.have):
        cell = (int(e[k] // CELL), int(n[k] // CELL))
        de, dn = (lean_e + (e[k] / CELL - cell[0] - 0.5) * CELL / FLIGHT) * eave[k], (lean_n + (n[k] / CELL - cell[1] - 0.5) * CELL / FLIGHT) * eave[k]
        v = out.setdefault(cell, [np.zeros_like(lean_e), 0.0])
        w = weight(maps, k, eave)
        v[0] += w * maps.score(k, de, dn)
        v[1] += w * w
    return (np.array(list(out)) + 0.5) * CELL, np.stack([v / np.sqrt(w2) for v, w2 in out.values()])


def weight(maps, k, eave):
    """A high house with long walls tells the lean best."""
    return np.sqrt(maps.points[k]) * min(eave[k], 30.0)


def centres(cells, sums):
    """Points of the ground above which the photographs were taken, [p, 2]: the smallest set that explains the votes.  One after the other is added where it wins most over those that are there;
    in between each is taken out and put in again, because a later neighbour may have moved the seam between them."""
    grid = [np.arange(np.floor(cells[:, i].min() / CENTRE_STEP) * CENTRE_STEP - HALF[i], cells[:, i].max() + HALF[i], CENTRE_STEP) for i in (0, 1)]
    cell, spot, value = [], [], []
    for c, place in enumerate(cells):                               # what each cell gives to each centre that may show it
        i, j = (np.flatnonzero(np.abs(g - x) <= h) for g, x, h in zip(grid, place, HALF))
        a, b = (np.clip(np.round(((x - g[m]) / FLIGHT + LEANS[-1]) / LEAN_STEP).astype(int), 0, len(LEANS) - 1) for g, x, m in zip(grid, place, (i, j)))
        value.append(sums[c][np.ix_(b, a)].ravel().astype(np.float32))
        spot.append((j[:, None] * len(grid[0]) + i[None]).ravel())
        cell.append(np.full(value[-1].size, c))
    cell, spot, value = map(np.concatenate, (cell, spot, value))
    at = lambda p: np.array([grid[0][p % len(grid[0])], grid[1][p // len(grid[0])]])
    given = {}

    def of(p):
        if p not in given:
            m = spot == p
            given[p] = np.zeros(len(cells), np.float32)
            given[p][cell[m]] = value[m]
        return given[p]

    def better(chosen):
        """The best further centre and what it wins."""
        best = np.maximum(np.max([of(p) for p in chosen], axis=0), 0) if chosen else np.zeros(len(cells), np.float32)
        win = np.bincount(spot, np.maximum(value - best[cell], 0), len(grid[0]) * len(grid[1]))
        for p in chosen:
            q = at(p)
            win[((np.abs(grid[0][None] - q[0]) < APART[0]) & (np.abs(grid[1][:, None] - q[1]) < APART[1])).ravel()] = 0
        return int(win.argmax()), win.max()

    chosen = []
    while len(chosen) < 300:
        p, win = better(chosen)
        if win < LEAST_WIN:
            break
        chosen.append(p)
        if len(chosen) % 8 == 0:
            chosen = again(chosen, better)
    for _ in range(2):
        chosen = again(chosen, better)
    return np.array([at(p) for p in chosen])


def again(chosen, better):
    for _ in range(len(chosen)):
        p, win = better(chosen[1:])
        chosen = chosen[1:] + ([p] if win >= LEAST_WIN else [])
    return chosen


# ------------------------------------------------------------------------------------------------ 3 seams

def seams(maps, e, n, eave, voters, middle):
    """Number of the photograph that shows each house: the houses around it decide together."""
    e0, n0 = e.min() - 100, n.min() - 100
    shape = (int((n.max() + 100 - n0) / SEAM_CELL) + 1, int((e.max() + 100 - e0) / SEAM_CELL) + 1)
    col, row = ((e - e0) / SEAM_CELL).astype(int), ((n - n0) / SEAM_CELL).astype(int)
    east, north = e0 + (np.arange(shape[1]) + 0.5) * SEAM_CELL, n0 + (np.arange(shape[0])[:, None] + 0.5) * SEAM_CELL
    known = voters & maps.have
    w = np.array([weight(maps, k, eave) if known[k] else 0.0 for k in range(len(e))])
    best, photo = np.full(shape, -np.inf, np.float32), np.full(shape, -1, np.int16)
    for p, (ce, cn) in enumerate(middle):
        far = np.maximum(np.abs(east[None] - ce) / HALF[0], np.abs(north - cn) / HALF[1])
        v = np.zeros(shape, np.float32)
        for k in np.flatnonzero(known & (np.abs(e - ce) < HALF[0] + 200) & (np.abs(n - cn) < HALF[1] + 200)):
            v[row[k], col[k]] += w[k] * maps.score(k, (e[k] - ce) / FLIGHT * eave[k], (n[k] - cn) / FLIGHT * eave[k])
        v = nd.gaussian_filter(v, SEAM_BLUR / SEAM_CELL, mode="constant") - NEARER * far - 1e6 * np.maximum(far - 1, 0)
        m = v > best
        best[m], photo[m] = v[m], p
    return photo[row, col]


def main():
    t = time.time()
    buildings = P.load("buildings.pkl")
    polys = np.array([b["poly"] for b in buildings], object)
    eave, low = np.array([b["eave"] for b in buildings]), np.array([b["min_h"] < 1.5 for b in buildings])
    centre = shapely.centroid(polys)
    e, n = shapely.get_x(centre), shapely.get_y(centre)
    voters = low & (eave > VOTERS[0]) & (shapely.area(polys) > VOTERS[1])
    edges(polys, eave, voters)
    maps = Maps(len(buildings))
    middle = centres(*votes(maps, e, n, eave, voters))
    print(f"{len(middle)} photographs, centres in km:", " ".join(f"{a / 1000:.1f},{b / 1000:.1f}" for a, b in sorted(middle.tolist(), key=lambda c: (round(c[1] / 4000), c[0]))), flush=True)
    photo = np.where(shapely.contains(covered(), centre), seams(maps, e, n, eave, voters, middle), -1)
    lean = np.where((photo >= 0)[:, None], (np.column_stack([e, n]) - middle[photo]) / FLIGHT, np.nan)
    np.savez_compressed(OUT, photo=photo, middle=middle, lean=lean.astype(np.float32))
    print(f"{(photo >= 0).sum()} of {len(buildings)} houses are on the photograph; {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
