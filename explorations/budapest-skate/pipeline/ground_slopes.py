"""Steep ground that the map calls paved.

The terrain has no vertical faces: where a street runs above another one, or a quay above the river, it slopes down within a few metres.  The map gives
such a strip the class of what lies beside it, so banks and retaining walls came out as slopes of smooth asphalt.  Nobody paves ground that steep:

    beside the Danube, and wherever it is steeper than WALL    stone: the pitching of the banks, retaining walls
    elsewhere                                                  grass; scrub beside railways

    areas(quays, rx, rn, paved) -> (outlines, True for each one that is stone)

In the inner city the banks of the Danube are walls that rise from the water to the street.  Where the terrain climbs from the edge of the water instead,
the land behind that edge is filled up to the height at which the slope ends; the wall itself comes from pack_ground.py, which joins land and water.

    q = Quays(terrain, rx, rn); q.height(e, n)      altitude of the terrain with these fillings
"""
import functools

import numpy as np
import rasterio.features
import scipy.ndimage
import shapely
from rasterio.transform import from_origin
from skimage import measure

import packlib as P
import terrain_lines

CELL = 2.0                                                         # metres between the heights that are looked at
PAD = 10                                                           # cells beyond the region, so that both sides of its border find the same outlines
STEEP, WALL = 0.45, 0.90                                           # rise over run.  The steepest streets of the city climb by 0.3
SHORE = 30.0                                                       # metres from the river within which a steep bank is paved with stone
LEAST = 10.0                                                       # square metres
SMOOTH = 0.6                                                       # cells
RIM = 0.33                                                         # the outlines run where the slope begins, so that no rim of asphalt is left
PAVED = ("road", "sidewalk", "plaza", "setts", "tram_paved", "tram_grass", "parking", "concrete", "ballast", "court", "pitch", "playground")      # stairs and paths may be steep


def steepness(h):
    """Rise over run within each square of a grid of heights."""
    de = (h[1:, 1:] - h[1:, :-1] + h[:-1, 1:] - h[:-1, :-1]) / (2 * CELL)
    dn = (h[1:, 1:] - h[:-1, 1:] + h[1:, :-1] - h[:-1, :-1]) / (2 * CELL)
    return np.hypot(de, dn)


def on_land(h, wet, axis):
    """Rise over run at each point along one axis, from the neighbours on land alone; none beside it: 0"""
    d = np.diff(np.where(wet, np.nan, h), axis=axis) / CELL
    sides = [np.insert(d, at, np.nan, axis=axis) for at in (0, d.shape[axis])]
    return sum(map(np.nan_to_num, sides)) / np.maximum(sum(map(np.isfinite, sides)), 1)


def outlines(v, level, e0, n0):
    """Polygons in which the grid v (first row in the south, first value at e0, n0) lies above a level."""
    v = np.pad(v, 1)                                               # so that every line closes
    rings = [shapely.Polygon(np.column_stack([e0 + (c[:, 1] - 1) * CELL, n0 + (c[:, 0] - 1) * CELL])) for c in measure.find_contours(v, level) if len(c) >= 4]
    rings = [r for r in shapely.make_valid(np.array(rings, object)) if r.area > LEAST]
    out = shapely.Polygon()
    for r in sorted(rings, key=lambda r: -r.area):                 # rings inside each other are in turn inside and outside
        out = shapely.symmetric_difference(out, r)
    return np.array([g for g in shapely.get_parts(shapely.simplify(out, 0.25)) if g.geom_type == "Polygon" and g.area > LEAST], object)


def areas(quays, rx, rn, paved, level=()):
    """quays: the heights (Quays); paved: polygons of the ground with a class of PAVED; level: pavements that are level up to the foot of a wall (the grid of heights is too coarse to see that)"""
    if not len(paved):
        return np.zeros(0, object), np.zeros(0, bool)
    k = int(P.REGION / CELL) + 2 * PAD
    e0, n0 = rx * P.REGION - PAD * CELL, rn * P.REGION - PAD * CELL
    s = steepness(quays.height(*np.meshgrid(e0 + np.arange(k + 1) * CELL, n0 + np.arange(k + 1) * CELL)))
    on = rasterio.features.rasterize(((g, 1) for g in paved), out_shape=(k, k), transform=from_origin(e0, n0 + k * CELL, CELL, CELL), all_touched=True)[::-1] > 0
    edge = np.ones((k, k), bool)
    edge[PAD:-PAD, PAD:-PAD] = False                               # what lies beyond the region is not known here: take it for paved
    v = np.where(scipy.ndimage.binary_dilation(on | edge, iterations=2), scipy.ndimage.gaussian_filter(s, SMOOTH), 0)
    g = outlines(v, RIM, e0 + CELL / 2, n0 + CELL / 2)
    if not len(g):
        return g, np.zeros(0, bool)
    of = rasterio.features.rasterize(((x, i + 1) for i, x in enumerate(g)), out_shape=(k, k), transform=from_origin(e0, n0 + k * CELL, CELL, CELL), fill=0, dtype=np.int32)[::-1]
    most, mean = (np.nan_to_num(f(v, of, np.arange(len(g)) + 1)) for f in (scipy.ndimage.maximum, scipy.ndimage.mean))
    g, mean = g[most > STEEP], mean[most > STEEP]
    if len(level) and len(g):
        rest, of = shapely.get_parts(shapely.difference(g, shapely.union_all(level)), return_index=True)
        ok = (shapely.get_type_id(rest) == 3) & (shapely.area(rest) > LEAST)
        g, mean = rest[ok], mean[of[ok]]
    c = shapely.get_coordinates(shapely.point_on_surface(g))
    return g, (mean > WALL) | (quays.terrain.river(c[:, 0], c[:, 1]) < SHORE)


WALLS = (-3750.0, 1950.0)                                          # metres north: between Margaret Bridge and Rakoczi Bridge all banks are walls (photographs of Balna, Mupa, National Theatre, Corvinus)
BEHIND = 5.0                                                       # metres from the water: what lies further away may be a real slope behind the quay
ALONG = 10.0                                                       # metres of the edge from which on a piece of ground belongs to the quay
LEVEL = 0.12                                                       # rise over run at which a slope has ended
FILL = 0.25                                                        # metres; less is not worth it


@functools.lru_cache(maxsize=1)
def shore():
    """The river, and its edge where that is a wall."""
    r = terrain_lines.river()
    e0, _, e1, _ = r.bounds
    return r, shapely.intersection(r.boundary, shapely.box(e0, WALLS[0], e1, WALLS[1]))


def on_quay(g):
    """True for a polygon that lies along the edge of a quay"""
    return shapely.intersection(g, shapely.buffer(shapely.intersection(shore()[1], shapely.box(*g.buffer(1).bounds)), 0.3)).area > 0.3 * ALONG


class Quays:
    def __init__(self, terrain, rx, rn):
        self.terrain, self.on = terrain, False
        k = int(P.REGION / CELL) + 2 * PAD + 1
        self.e0, self.n0, self.k = rx * P.REGION - PAD * CELL, rn * P.REGION - PAD * CELL, k
        box = shapely.box(self.e0, self.n0, self.e0 + (k - 1) * CELL, self.n0 + (k - 1) * CELL)
        river, edge = shore()
        edge = shapely.intersection(edge, box.buffer(BEHIND))
        if edge.is_empty:
            return
        e, n = np.meshgrid(self.e0 + np.arange(k) * CELL, self.n0 + np.arange(k) * CELL)
        h = terrain.height(e, n)
        at = from_origin(self.e0 - CELL / 2, self.n0 + (k - 0.5) * CELL, CELL, CELL)
        burn = lambda g, all_: rasterio.features.rasterize([(g, 1)], out_shape=(k, k), transform=at, all_touched=all_)[::-1] > 0
        wet, line = burn(river, False), burn(edge, True)
        far = scipy.ndimage.distance_transform_edt(~line) * CELL
        land = ~wet & (far <= BEHIND)
        slope = np.hypot(on_land(h, wet, 1), on_land(h, wet, 0))
        part, _ = scipy.ndimage.label(land & (slope > LEVEL))
        steep = np.unique(part[land & (slope > STEEP) & (part > 0)])
        fill = np.isin(part, steep[steep > 0]) & (part > 0)
        top = self.climb(h, fill, wet)
        higher = fill & (top - h > FILL)
        up = np.where(higher, top, h)
        # land beside the filling counts with its own height: between two points the terrain is finer than this grid, and what it says there would leave teeth along the edge of the filling
        filled = scipy.ndimage.binary_dilation(higher, np.ones((3, 3))) & ~wet
        # the wall stands on the edge of the water: points of the river beside it take the height of the land next to them
        near = scipy.ndimage.distance_transform_edt(wet, return_distances=False, return_indices=True)
        reach = wet & (far <= 2 * CELL)
        up[reach] = up[tuple(near)][reach]
        self.up, self.w = up, filled.astype(float)
        self.w[reach] = self.w[tuple(near)][reach]
        self.on = bool(self.w.any())
        # The edge of the wall lies up to one point of this grid beyond the last land, and there the terrain falls to the water already.  So along the edge the height of the land counts everywhere,
        # also where nothing had to be filled: else the top of the wall has a dent at each such place
        self.w[scipy.ndimage.binary_dilation(wet, np.ones((3, 3))) & (far <= 2 * CELL)] = 1
        self.on = True

    @staticmethod
    def climb(h, fill, wet):
        """Height at which one arrives from each cell of `fill` when one walks up the slope until it leaves `fill`."""
        out, (ny, nx) = h.copy(), h.shape
        for c in np.argsort(-np.where(fill, h, -np.inf), axis=None)[:fill.sum()]:
            j, i = divmod(int(c), nx)
            if not (0 < j < ny - 1 and 0 < i < nx - 1):
                continue
            best = h[j, i]
            for b in range(j - 1, j + 2):
                for a in range(i - 1, i + 2):
                    if h[b, a] > best and not wet[b, a]:
                        best, out[j, i] = h[b, a], out[b, a]
        return out

    def height(self, e, n):
        h = np.asarray(self.terrain.height(e, n), float)
        if not self.on:
            return h
        x, y = (np.asarray(e, float) - self.e0) / CELL, (np.asarray(n, float) - self.n0) / CELL
        x, y = np.clip(x, 0, self.k - 1.001), np.clip(y, 0, self.k - 1.001)
        i, j = x.astype(int), y.astype(int)
        fx, fy = x - i, y - j
        four = (((1 - fx) * (1 - fy), j, i), (fx * (1 - fy), j, i + 1), ((1 - fx) * fy, j + 1, i), (fx * fy, j + 1, i + 1))
        w = sum(k * self.w[b, a] for k, b, a in four)
        top = sum(k * self.w[b, a] * self.up[b, a] for k, b, a in four) / np.maximum(w, 1e-9)
        return h + (np.maximum(top, h) - h) * w
