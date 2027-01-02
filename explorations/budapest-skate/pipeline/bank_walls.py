"""Walls between two levels of a quay, where the map has none.

The terrain has no vertical faces.  Where two streets run beside each other at different heights, the road of a quay below its promenade or below a tram, their exact heights (strips.py) leave a bank
of 3 m and more between them: a heap of stone or grass whose foot lies on the lower lane.  On the quays of Budapest there is always a wall at such a place.  The walls of the map stand in the terrain
already (terrain_lines.py, strips.TO_WALL); those of the quays are mostly missing there.

    w = BankWalls(ground_slopes.Quays(terrain, rx, rn), rx, rn)
    w.height(e, n)              heights with the walls: both levels go on up to the wall
    w.lines, w.faces            both edges of each wall, for the triangulation: between them the ground jumps; the strips between them

A bank is what one climbs from its foot to its top within WIDEST metres, HIGH metres or more, on a mean slope of STEEP.
  1. A way runs on both of its levels, one of them a street of a quay (QUAY), or a street or track on each of them and a quay near by: the bank becomes a wall, at the edge of the lower roadway or else
     in the middle of the bank.  Where a way or a flight of stairs climbs the bank it stays as it was.
  2. Any other bank stays, but a roadway or track keeps its level over its whole width: the bank begins beside it.
Everything is taken from the heights and the ways of the whole city, never from the polygons of a region, and only from places less than PAD away, so that both sides of a border find the same walls.
"""
import functools
import pickle

import numpy as np
import scipy.ndimage
import shapely

import common
import ground_slopes
import packlib as P

QUAY = "rakpart"                                                   # ends the name of every street on a quay
CELL, COARSE = 0.5, 2.0                                            # metres between the heights that are looked at, and between those that tell where a bank may be
PAD = 24.0                                                         # metres beyond the region
LEVEL, STEEP = 0.22, 0.30                                          # rise over run: where a bank begins and ends; its mean slope at least
HIGH, NARROW, WIDEST = 0.6, 1.5, 6.5                               # metres: the climb; the way across.  What is narrower is a wall already
BESIDE, NEAR = 10.0, 25.0                                          # metres from the edge of a way to the foot or the top of the bank; to a street of the quay near by
SAME, OFF = 0.6, 2.5                                               # metres by which a place may lie higher or lower than the way it belongs to; where a landmark has its own heights it is more (the ends of bridges)
OPEN = 1.0                                                         # metres beside a way that climbs the bank
HALFWAY = 0.25                                                      # of the climb, around its middle: a way that comes through here climbs the bank
THICK, CLEAR = 0.12, 0.7                                           # metres from the middle of a wall to its edges; to the place where the height of its side is read
JUMP = 0.5                                                         # metres between two neighbouring cells that make a wall
SHORT, ITS = 8.0, 4.0                                              # metres; a shorter wall is none; cells so near to a wall belong to it
AROUND, EVERY = 4, 4                                               # corners of the cells on each side over which the line of a wall is evened out; one corner of so many is kept
GAP = 2                                                              # single cells left between changed ones, up to twice as many in a row, take the level of the nearest
REACH = 2.5                                                         # metres around a place in which heights() looks for a slope
ROOM = 5                                                           # coarse cells around a bank in which the heights are looked at
FOOTWAYS = ("footway", "path", "cycleway", "bridleway", "pedestrian", "steps", "track")
PAVEMENT = 2.0                                                     # metres of pavement in the half width of a street (terrain_roads.half_width)


class Ways:
    """lines: [n, 3] with the exact heights; half: half width of the roadway or track; foot, quay: True for footways, for streets of a quay; tree, quays: of all lines, of those of the quays"""

    def __init__(self, ways):
        """ways: [{"xyz", "tags", "half"}] (terrain_roads.py)"""
        ways = [w for w in ways if len(w["xyz"]) > 1 and w["tags"].get("railway") != "abandoned" and w["tags"].get("highway") not in ("corridor", "platform")]
        self.lines = [np.asarray(w["xyz"], float) for w in ways]
        self.foot, rail = np.array([w["tags"].get("highway") in FOOTWAYS for w in ways]), np.array(["railway" in w["tags"] for w in ways])
        self.quay = np.array([w["tags"].get("name", "").endswith(QUAY) for w in ways])
        self.half = np.array([float(w["half"]) for w in ways])
        self.half -= np.where(~self.foot & ~rail & (self.half > PAVEMENT + 0.5), PAVEMENT, 0.0)
        g = np.array([shapely.LineString(x[:, :2]) for x in self.lines], object)
        self.tree, self.quays = shapely.STRtree(g), shapely.STRtree(g[self.quay])

    def along(self, w, points):
        """Distance of points from way w, and its height beside them"""
        g, x = self.tree.geometries[w], self.lines[w]
        return shapely.distance(g, points), np.interp(shapely.line_locate_point(g, points), self.stations(x), x[:, 2])

    @staticmethod
    def stations(x):
        return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))])


@functools.lru_cache(maxsize=1)
def city():
    with open(common.BUILD / "terrain_cache" / "roads_z.pkl", "rb") as f:
        return Ways(pickle.load(f).values())


@functools.lru_cache(maxsize=1)
def levelled():
    """Places with the heights of a landmark: nothing changes there.  The slopes around them are banks like others"""
    return shapely.STRtree([*P.landmark_ground("cut"), *(g for g, _ in P.landmark_ground("pads"))])


def walk(h, k, sign):
    """Numbers of the cells at which one arrives from the cells k of the banks when one always goes to the highest (sign 1) or lowest (-1) of the eight neighbours until one has left the bank"""
    z, nx = sign * h.ravel(), h.shape[1]
    beside = k[:, None] + np.array([j * nx + i for j in (-1, 0, 1) for i in (-1, 0, 1) if j or i])
    v = np.nan_to_num(z[beside], nan=-np.inf)
    best = v.argmax(1)
    row = np.arange(len(k))
    to = np.arange(h.size, dtype=np.int32)
    to[k] = np.where(v[row, best] > z[k] + 1e-6, beside[row, best], k)
    for _ in range(12):                                            # each round doubles the way
        on = to[to[k]]
        if (on == to[k]).all():
            break
        to[k] = on
    return to[k]


class Banks:
    """The banks in a grid of heights h whose first cell lies at e0, n0.  For each cell k of a bank: top, low (cells above and below), quay (rule 1), roadway (height of the roadway it lies in, NaN beside)"""

    def __init__(self, h, e0, n0, cell, ways):
        self.h, self.e0, self.n0, self.cell, self.ways, self.nx = h, e0, n0, cell, ways, h.shape[1]
        bank = np.hypot(*np.gradient(h, cell)) > LEVEL
        bank[[0, -1]] = bank[:, [0, -1]] = False
        k, z = np.flatnonzero(bank), h.ravel()
        top, low = walk(h, k, 1), walk(h, k, -1)
        rise, across = z[top] - z[low], self.far(k, top) + self.far(k, low)
        more = 2 * (cell - CELL)
        ok = (rise > HIGH) & (across > NARROW - more) & (across < WIDEST + more) & (rise > STEEP * across)
        self.k, self.top, self.low = k[ok], top[ok], low[ok]
        self.quay = self.on_quay()
        self.roadway = self.in_roadway(more / 2)
        self.keep(self.quay | np.isfinite(self.roadway))

    def far(self, a, b):
        return np.hypot(a % self.nx - b % self.nx, a // self.nx - b // self.nx) * self.cell

    def at(self, k):
        return shapely.points(self.e0 + k % self.nx * self.cell, self.n0 + k // self.nx * self.cell)

    def keep(self, ok):
        self.k, self.top, self.low, self.quay, self.roadway = (x[ok] for x in (self.k, self.top, self.low, self.quay, self.roadway))

    def on_quay(self):
        """Rule 1, see above"""
        ways, n, z = self.ways, len(self.k), self.h.ravel()
        ends, back = np.unique(np.concatenate([self.top, self.low]), return_inverse=True)
        climb = np.full(len(ends), np.inf)
        np.minimum.at(climb, back, np.tile(z[self.top] - z[self.low], 2))
        p, z, off = self.at(ends), z[ends], np.clip(climb / 2, SAME, OFF)              # a way belongs to the level to which it lies nearer
        some, road, quay = (np.zeros(len(ends), bool) for _ in range(3))
        i, w = ways.tree.query(p, predicate="dwithin", distance=ways.half.max() + BESIDE)
        for k in np.unique(w):
            m = i[w == k]
            d, zw = ways.along(k, p[m])
            on = m[(d < ways.half[k] + BESIDE) & (np.abs(zw - z[m]) < off[m])]
            some[on] = True
            road[on] |= not ways.foot[k]
            quay[on] |= ways.quay[k]
        a, b, near = back[:n], back[n:], np.zeros(n, bool)
        near[ways.quays.query(self.at(self.k), predicate="dwithin", distance=NEAR)[0]] = True
        return some[a] & some[b] & (quay[a] | quay[b] | road[a] & road[b] & near)

    def in_roadway(self, more):
        """Height of the nearest roadway or track in which a cell lies (more: metres added to its half width), when that is the height of one of the two levels"""
        ways, z, p = self.ways, self.h.ravel(), self.at(self.k)
        out, nearest = np.full(len(p), np.nan), np.full(len(p), np.inf)
        i, w = ways.tree.query(p, predicate="dwithin", distance=ways.half[~ways.foot].max() + more)
        for k in np.unique(w[~ways.foot[w]]):
            m = i[w == k]
            d, zw = ways.along(k, p[m])
            own = (d < ways.half[k] + more) & (d < nearest[m]) & (np.minimum(np.abs(zw - z[self.top[m]]), np.abs(zw - z[self.low[m]])) < SAME)
            nearest[m[own]], out[m[own]] = d[own], zw[own]
        return out

    def climbed(self):
        """Cells beside a way that climbs the bank"""
        ways, out, p = self.ways, np.zeros(len(self.k), bool), self.at(self.k)
        part, of, h = np.full(self.h.size, np.nan), shapely.STRtree(p), self.h.ravel()       # of each cell: how much of the bank lies below it, 0 to 1
        part[self.k] = (h[self.k] - h[self.low]) / (h[self.top] - h[self.low])
        for w in np.unique(ways.tree.query(p, predicate="dwithin", distance=self.cell)[1]):
            x, s = ways.lines[w], ways.stations(ways.lines[w])
            e, n, z = (np.interp(np.arange(0, s[-1], self.cell), s, x[:, a]) for a in range(3))
            i, j = np.round((e - self.e0) / self.cell).astype(int), np.round((n - self.n0) / self.cell).astype(int)
            m = np.flatnonzero((i >= 0) & (i < self.nx) & (j >= 0) & (j < self.h.shape[0]))
            c = j[m] * self.nx + i[m]
            m, c = (x[np.isfinite(part[c]) & (np.abs(z[m] - h[c]) < SAME)] for x in (m, c))
            half = m[np.abs(part[c] - 0.5) < HALFWAY]                 # a way along the rim of a bank does not climb it
            m = m[(np.abs(m[:, None] - half) < WIDEST / self.cell).any(1)]
            out[of.query(shapely.points(e[m], n[m]), predicate="dwithin", distance=ways.half[w] + OPEN)[1]] = True
        return out


class BankWalls:
    def __init__(self, ground, rx, rn, ways=None, fixed=None):
        """ground: heights of the region (ground_slopes.Quays); ways, fixed: those of the city (city(), levelled())"""
        self.ground, self.terrain, self.on = ground, ground.terrain, False
        self.walls, self.lines, self.faces = (np.zeros(0, object) for _ in range(3))
        ways, fixed = ways or city(), levelled() if fixed is None else fixed
        self.e0, self.n0 = rx * P.REGION - PAD, rn * P.REGION - PAD
        k = round((P.REGION + 2 * PAD) / COARSE) + 1
        at = np.arange(k) * COARSE
        first = Banks(ground.height(*np.meshgrid(self.e0 + at, self.n0 + at)), self.e0, self.n0, COARSE, ways)
        if not len(first.k):
            return
        near = np.zeros((k, k), bool)
        near.ravel()[first.k] = True
        near, m = scipy.ndimage.binary_dilation(near, np.ones((3, 3)), iterations=ROOM), round(COARSE / CELL)
        j, i = np.nonzero(np.kron(near, np.ones((m, m), bool))[:(k - 1) * m + 1, :(k - 1) * m + 1])
        h = np.full(((k - 1) * m + 1,) * 2, np.nan)
        h[j, i] = ground.height(self.e0 + i * CELL, self.n0 + j * CELL)
        b = Banks(h, self.e0, self.n0, CELL, ways)
        own = b.climbed() | np.isin(np.arange(len(b.k)), fixed.query(b.at(b.k), predicate="intersects")[0])
        stay = b.k[own]
        b.keep(~own)
        self.on = len(b.k) > 0
        if self.on:
            self.build(b, stay, shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION))

    def build(self, b, stay, box):
        """The heights of the cells, each on one of the two levels (stay: those that keep theirs), and the walls where they jump"""
        z, h = b.h.ravel(), b.h.copy()
        up, low = z[b.top], z[b.low]
        upper = np.where(np.isfinite(b.roadway), np.abs(b.roadway - up) < np.abs(b.roadway - low), z[b.k] - low > up - z[b.k])
        h.ravel()[b.k] = np.where(upper, up, low)
        changed = np.zeros(h.shape, bool)
        changed.ravel()[b.k] = True
        gap = scipy.ndimage.binary_closing(changed, np.ones((3, 3)), iterations=GAP) & ~changed & np.isfinite(h)
        gap.ravel()[stay] = False                                  # single cells that the rules above left between the others stood out of the road as spikes
        near = scipy.ndimage.distance_transform_edt(~changed, return_distances=False, return_indices=True)[:, gap]
        h[gap], changed[gap] = h[tuple(near)], True
        self.walls = np.array([g for g in self.edges(h, changed) if g.length > SHORT], object)
        self.tree = shapely.STRtree(self.walls)
        no = b.k[b.quay & ~np.isin(np.arange(len(b.k)), self.tree.query(b.at(b.k), predicate="dwithin", distance=ITS)[0])]
        h.ravel()[no], changed.ravel()[no] = z[no], False          # where no wall came of it the bank stays
        self.h, self.changed, self.around = h, changed, scipy.ndimage.binary_dilation(changed, np.ones((3, 3)), iterations=2)
        if len(self.walls):
            self.faces = np.array([g for g in shapely.get_parts(shapely.intersection(shapely.buffer(self.walls, THICK, cap_style="flat", join_style="mitre", mitre_limit=2.0), box)) if g.geom_type == "Polygon"], object)
            self.lines = shapely.boundary(self.faces)

    def edges(self, h, changed):
        """Lines along the edges between neighbouring cells of which one has changed and that lie JUMP or more apart.  They are evened out by looking at the nearest corners alone, never at the whole line,
        which the other side of a border sees to another length"""
        parts, r = [], CELL / 2
        for a, b, p, q in ((np.s_[:-1, :], np.s_[1:, :], (-r, r), (r, r)), (np.s_[:, :-1], np.s_[:, 1:], (r, -r), (r, r))):
            with np.errstate(invalid="ignore"):
                j, i = np.nonzero((np.abs(h[a] - h[b]) > JUMP) & (changed[a] | changed[b]))
            x, y = self.e0 + i * CELL, self.n0 + j * CELL
            parts.append(np.stack([np.column_stack([x + p[0], y + p[1]]), np.column_stack([x + q[0], y + q[1]])], 1))
        parts = np.concatenate(parts)
        out = []
        for g in shapely.get_parts(shapely.line_merge(shapely.multilinestrings(shapely.linestrings(parts)))) if len(parts) else ():
            c = shapely.get_coordinates(g)
            k, n = np.arange(len(c)), len(c)
            room = np.minimum(AROUND, np.minimum(k, n - 1 - k))
            total = np.concatenate([np.zeros((1, 2)), np.cumsum(c - c[0], axis=0)])
            even = c[0] + (total[k + room + 1] - total[k - room]) / (2 * room + 1)[:, None]
            kept = np.round(c / CELL - 0.5).astype(int).sum(1) % EVERY == 0
            kept[[0, -1]] = True
            out.append(shapely.LineString(even[kept]))
        return out

    def height(self, e, n):
        h = np.array(self.ground.height(e, n), float)
        if not self.on:
            return h
        e, n = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float))
        m = self.look(self.around, e, n)
        if m.any():
            p = self.aside(np.column_stack([e[m], n[m]]))
            new, out = self.look(self.changed, *p.T), np.zeros(len(p))
            out[new], out[~new] = self.read(p[new]), self.ground.height(*p[~new].T)
            h[m] = out
        return h

    def look(self, cells, e, n):
        """The mark of the cell in which each place lies; beyond the cells: False"""
        i, j = np.round((e - self.e0) / CELL).astype(int), np.round((n - self.n0) / CELL).astype(int)
        m = (i >= 0) & (j >= 0) & (i < cells.shape[1]) & (j < cells.shape[0])
        m[m] = cells[j[m], i[m]]
        return m

    def aside(self, p):
        """Places beside a wall, moved away from it to CLEAR, on their own side"""
        if not len(self.walls):
            return p
        k, w = self.tree.query_nearest(shapely.points(p), max_distance=CLEAR, all_matches=False)
        g, s = self.walls[w], shapely.line_locate_point(self.walls[w], shapely.points(p[k]))
        point = lambda s: shapely.get_coordinates(shapely.line_interpolate_point(g, np.clip(s, 0, shapely.length(g))))
        foot, d = point(s), point(s + 0.05) - point(s - 0.05)
        d /= np.hypot(*d.T)[:, None]
        q = p[k] - foot
        side = np.where(d[:, 0] * q[:, 1] - d[:, 1] * q[:, 0] >= 0, CLEAR, -CLEAR)
        p[k] = foot + np.column_stack([-d[:, 1], d[:, 0]]) * side[:, None]
        return p

    def read(self, p):
        """Mean of those of the four cells around each place that lie on one level with the nearest"""
        x, y = (p[:, 0] - self.e0) / CELL, (p[:, 1] - self.n0) / CELL
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - i, y - j
        nearest = self.h[np.round(y).astype(int), np.round(x).astype(int)]
        total, weight = np.zeros(len(p)), np.zeros(len(p))
        for b, a, w in ((j, i, (1 - fx) * (1 - fy)), (j, i + 1, fx * (1 - fy)), (j + 1, i, (1 - fx) * fy), (j + 1, i + 1, fx * fy)):
            z = self.h[b, a]
            with np.errstate(invalid="ignore"):
                ok = np.abs(z - nearest) < JUMP / 2
            total[ok] += w[ok] * z[ok]
            weight[ok] += w[ok]
        return total / weight                                      # the nearest itself has a quarter of the weight at least


def heights(terrain, e, n):
    """BankWalls.height() for places anywhere in the city.  Only where the ground climbs close by (LEVEL over the way REACH) may a wall stand, so the other places keep the height of the terrain"""
    e, n = np.asarray(e, float), np.asarray(n, float)
    z, steep = np.array(terrain.height(e, n), float), np.zeros(len(e), bool)
    for a, b in ((REACH, 0), (-REACH, 0), (0, REACH), (0, -REACH)):
        steep |= np.abs(terrain.height(e + a, n + b) - z) > LEVEL * REACH
    k = np.flatnonzero(steep)
    region = np.column_stack(P.region_of(e[k], n[k]))
    for rx, rn in np.unique(region, axis=0).tolist():
        m = k[(region == (rx, rn)).all(1)]
        z[m] = BankWalls(ground_slopes.Quays(terrain, rx, rn), rx, rn).height(e[m], n[m])
    return z
