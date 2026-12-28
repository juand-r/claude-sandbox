"""House fronts: which walls look out on a street, and helpers to fix things to a wall.

Every 3 m along the outer walls a ray goes straight out from the wall. The wall belongs to the street when the ray meets
a street, square or path before it meets another house. Result: BUILD/objects_cache/fronts.npz.

Which wall a shop belongs to (Fronts.wall_for): the point of the map says how far each wall is, the street of its address says
which wall is meant where two are about equally near. A house on a corner has two streets, and the point often lies nearer to the
wrong one; but where it lies right behind a wall, the mapper stood there, and the address is only that of the house.
"""
import functools
import pickle
import sys
import time

import numpy as np
import shapely

import objects_kerbs as K
import objects_osm as O
import objects_streets as T

CACHE_FILE = O.CACHE / "fronts.npz"
STEP = 3.0
PROBE = 0.5              # metres in front of the wall where the ray starts
SIGHT = 45.0             # metres; a street farther away does not belong to the wall
WALK_PENALTY = 12.0      # a nameless path in front of a wall counts like a street that is this much farther away
OTHER_STREET = 30.0      # metres; a wall on the wrong street counts as this much farther away
ADDRESS_SIGHT, FACING = 60.0, 0.5    # metres from a wall to the middle of the street of its address; cosine of the angle at which the wall looks at it
OTHER_ADDRESS = 7.0      # metres; for a shop a wall on another street than that of its address counts as this much farther away
NO_STREET = 22.0         # the same for a wall that sees no street at all (courtyards)
ONLY_PATH = 1.5          # the same for a wall that sees only a path or a drive without a name
CORNER, NO_WINDOW = 3.0, 4.0      # on a wall shorter than this (metres; cut and rounded corners) no window fits (axes() in web/src/world/facade/layout.js): for a shop it counts as this much farther away than the walls beside it
MIN_WALL = 1.2
MIN_HOUSE = 6.0          # square metres


def houses():
    """(ids, polygons, uses) of the buildings of the core that stand on the ground, in the order of buildings.pkl."""
    with open(T.BUILDINGS, "rb") as f:
        b = [x for x in pickle.load(f) if x["zone"] == "core" and x["min_h"] < T.HOVER and x["poly"].area >= MIN_HOUSE]
    return (np.array([x["id"] for x in b], dtype=object), np.array([x["poly"] for x in b], dtype=object),
            np.array([x["use"] for x in b], dtype=object))


def walls(polys):
    """Edges of the outer rings: building, number of the edge in the ring, start, end, outward normal, length."""
    ring = shapely.get_exterior_ring(shapely.orient_polygons(polys))
    c, r = shapely.get_coordinates(ring, return_index=True)
    first = np.flatnonzero(np.r_[True, r[1:] != r[:-1]])
    number = np.arange(len(c)) - first[r]
    same = r[1:] == r[:-1]
    a, b = c[:-1][same], c[1:][same]
    ab = b - a
    ln = np.maximum(np.hypot(*ab.T), 1e-9)
    return r[:-1][same], number[:-1][same], a, b, np.column_stack([ab[:, 1], -ab[:, 0]]) / ln[:, None], ln


def way_segments():
    """Middle lines that a wall can look at: start, end, name, and whether it is a street or only a path."""
    a, b, name, street = [], [], [], []
    for _, p, _, t in O.load("lines"):
        h = T.road_class(t)
        if "highway" not in t or T.is_underground(t) or T.on_deck(t):
            continue
        is_street = h in T.CAR_CLASSES and (h != "service" or "name" in t) or h == "pedestrian" or (h in T.PATH_HALF and "name" in t)
        if not is_street and h not in T.PATH_HALF and h != "service":
            continue
        a.append(p[:-1])
        b.append(p[1:])
        name.append(np.full(len(p) - 1, t.get("name", ""), dtype=object))
        street.append(np.full(len(p) - 1, is_street))
    return tuple(np.concatenate(v) for v in (a, b, name, street))


def build():
    t0 = time.time()
    layers, _ = T.load()
    ids, polys, _ = houses()
    who, edge, a, b, normal, ln = walls(polys)
    count = np.where(ln >= MIN_WALL, np.maximum(np.round(ln / STEP), 1), 0).astype(int)
    k = np.repeat(np.arange(len(ln)), count)
    nth = np.arange(len(k)) - np.repeat(np.cumsum(count) - count, count)
    at = (nth + 0.5) / count[k] * ln[k]
    xy = a[k] + (b[k] - a[k]) * (at / ln[k])[:, None]
    origin = xy + normal[k] * PROBE
    open_ = np.concatenate([~layers["house"].inside(q) for q in np.array_split(origin, len(origin) // K.CHUNK + 1)])
    k, at, xy, origin = k[open_], at[open_], xy[open_], origin[open_]
    print(f"{len(polys)} houses, {len(ln)} walls, {len(k)} open samples, {time.time() - t0:.0f} s", flush=True)
    house = K.rays(layers["house"], origin, normal[k], SIGHT)
    sa, sb, name, street = way_segments()
    names, code = np.unique(name.astype(str), return_inverse=True)
    dist, which = np.full(len(k), np.inf), np.full(len(k), -1)
    for kind, penalty in ((True, 0.0), (False, WALK_PENALTY)):
        m = np.flatnonzero(street == kind)
        tree = shapely.STRtree(shapely.linestrings(np.stack([sa[m], sb[m]], 1)))
        d, j = K.first_hit(sa[m], sb[m], tree, origin, normal[k], SIGHT)
        d = np.where(d < house, d + penalty, np.inf)
        better = d < dist
        dist[better], which[better] = d[better], m[j[better]]
    np.savez(CACHE_FILE, house=who[k].astype(np.int32), edge=edge[k].astype(np.int32), at=at.astype(np.float32), xy=xy, normal=normal[k],
             dist=dist.astype(np.float32), street=np.where(which >= 0, code[which], -1).astype(np.int32),
             names=names, ids=ids.astype(str), a=a[k], b=b[k])
    print(f"{np.isfinite(dist).mean():.0%} of the samples look at a street, {time.time() - t0:.0f} s")


def fits(ids):
    """Are the stored samples those of these houses, in this order?  Samples and outlines are paired by their place in the list."""
    if not CACHE_FILE.exists() or CACHE_FILE.stat().st_mtime < T.CACHE_FILE.stat().st_mtime:
        return False
    with np.load(CACHE_FILE) as z:
        return np.array_equal(z["ids"], ids.astype(str))


class Fronts:
    """Samples of all walls, sorted by house."""

    def __init__(self):
        ids, self.polys, self.use = houses()
        if not fits(ids):
            build()
        with np.load(CACHE_FILE) as z:
            for k in z.files:
                setattr(self, k, z[k])
        self.first = np.searchsorted(self.house, np.arange(len(self.ids) + 1))
        self.index = shapely.STRtree(self.polys)

    @functools.cached_property
    def streets(self):
        """name of a street -> its middle lines"""
        a, b, name, _ = way_segments()
        order = np.argsort(name.astype(str), kind="stable")
        names, first = np.unique(name[order].astype(str), return_index=True)
        return {s: shapely.multilinestrings(np.stack([a[k], b[k]], 1)) for s, k in zip(names, np.split(order, first[1:])) if s}

    def looks_at(self, house, street):
        """Samples of a house whose wall looks at the street with this name, with no other house between.  The way that lies straight in front of the wall (self.street) is not enough: on a boulevard that is the pavement,
        which has no name.  It counts too, because the outline of a square is a line of the map as well, and often runs along the walls."""
        k = self.of(house)
        if street not in self.streets or not len(k):
            return k[:0]
        start = shapely.points(self.xy[k] + self.normal[k] * PROBE)
        sight = shapely.shortest_line(start, self.streets[street])
        p = shapely.get_coordinates(sight).reshape(-1, 2, 2)
        d = p[:, 1] - p[:, 0]
        ln = np.hypot(*d.T)
        good = (ln < ADDRESS_SIGHT) & ((d * self.normal[k]).sum(1) > FACING * ln)
        g = np.flatnonzero(good)
        hidden, _ = self.index.query(sight[g], predicate="crosses")
        good[g[np.unique(hidden)]] = False
        return k[good | (self.street[k] >= 0) & (self.names[self.street[k]] == street)]

    def of(self, house):
        """Numbers of the samples of one house."""
        return np.arange(self.first[house], self.first[house + 1])

    def house_at(self, xy, reach):
        """The house that contains each point, else the nearest within reach, else -1; and the distance to it."""
        xy = np.asarray(xy, float).reshape(-1, 2)
        (i, j), d = self.index.query_nearest(shapely.points(xy), max_distance=reach, all_matches=False, return_distance=True)
        out, dist = np.full(len(xy), -1), np.full(len(xy), np.inf)
        out[i], dist[i] = j, d
        return out, dist

    def choose(self, house, q, street=None, far=0.25):
        """Best sample of a house for a thing at point q: near to it, and looking at a street, if possible the named one.
        Returns -1 when no wall of the house is open."""
        k = self.of(house)
        if len(k) == 0:
            return -1
        cost = np.hypot(*(self.xy[k] - q).T) + far * np.minimum(self.dist[k], 80.0)
        if street:
            cost = cost + OTHER_STREET * ((self.street[k] < 0) | (self.names[self.street[k]] != street))
        return int(k[cost.argmin()])

    def reach(self, k, q):
        """Metres from a point to the stretch of wall for which each of these samples stands."""
        d = self.b[k] - self.a[k]
        ln = np.hypot(*d.T)
        u = np.clip(((q - self.a[k]) * d).sum(1) / ln, np.maximum(self.at[k] - STEP / 2, 0), np.minimum(self.at[k] + STEP / 2, ln))
        return np.hypot(*(self.a[k] + d * (u / ln)[:, None] - q).T)

    def wall_cost(self, k, street=None, other=OTHER_ADDRESS):
        """What makes a wall unlikely for a shop, whatever its distance: metres by which each of these samples of one house counts as farther away."""
        cost = np.where(np.isfinite(self.dist[k]), 0.0, NO_STREET) + ONLY_PATH * (self.names[self.street[k]] == "") + NO_WINDOW * (np.hypot(*(self.b[k] - self.a[k]).T) < CORNER)
        if street:
            on = self.looks_at(self.house[k[0]], street)
            if len(on):
                cost = cost + other * ~np.isin(k, on)
        return cost

    def wall_for(self, house, q, street=None, other=OTHER_ADDRESS):
        """Sample of the wall on which a shop at point q with this street in its address has its front, -1 if no wall of the house is open.  other: see OTHER_ADDRESS."""
        k = self.of(house)
        return int(k[(self.reach(k, q) + self.wall_cost(k, street, other)).argmin()]) if len(k) else -1

    def on_wall(self, sample, q, margin=0.0):
        """Foot of q on the wall of a sample: (metres from the start of the wall, length of the wall)."""
        a, b = self.a[sample], self.b[sample]
        ln = float(np.hypot(*(b - a)))
        t = float((q - a) @ (b - a)) / ln
        m = min(margin, ln / 2)
        return float(np.clip(t, m, ln - m)), ln

    def point(self, sample, at):
        a, b = self.a[sample], self.b[sample]
        return a + (b - a) / np.hypot(*(b - a)) * at


if __name__ == "__main__":
    sys.exit(build())
