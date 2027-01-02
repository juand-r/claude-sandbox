"""Step 10 of the building model: the outer walls that can be seen.  python buildings_walls.py   (after buildings.py)

Writes BUILD/walls.pkl for the buildings of the core: id -> list of (e0, n0, e1, n1, z0, z1, kind). Seen from above the outside is on the
right-hand side of the way from the first to the second point. Heights are metres above the ground of the building.
  kind 0  street side: a street or a square lies in front of it, with no building between; or, for a house in a closed block without such a side, the longest wall with open ground before it (a park, a lawn)
       1  courtyard: in a hole of the outline, or the back of a house in a closed block
       2  exposed party wall, no windows: the part of a wall above a lower neighbour, or the side of a house in a row next to a gap
       3  any other open side
The part of a wall that a neighbour covers is left out. A neighbour that a landmark model replaces (pack_buildings.replaced) covers nothing, because
the model may be lower, higher or set back: there the wall is a fire wall down to the ground. So this step has to run again after new landmarks.
"""
import collections
import pickle

import numpy as np
import shapely
from shapely import STRtree

import buildings_osm
import common
import objects_osm
from pack_buildings import replaced

OUT = common.BUILD / "walls.pkl"
TOUCH = 0.16               # m, walls closer than this touch
ANTIPARALLEL = -0.985      # cosine of the angle between the directions of two walls that touch back to back (10 degrees)
MIN_PIECE, MIN_HEIGHT = 0.12, 0.10      # m, shorter or lower pieces of a wall are joined to the next one or left out
STREET_REACH = 32.0        # m, a street further away than this does not make a street side
SQUARE, SQUARE_REACH = 500.0, 15.0      # m2, smallest paved square that counts as a street; m, how far from the wall it may begin
START = 0.25               # m, the view from a wall starts here, outside of what touches it
NOT_STREETS = {"rail", "tram", "light_rail", "service"}
TENEMENTS = {"eclectic", "secession", "baroque", "palace", "modern30", "socreal"}
IN_BLOCK = 0.10            # share of the outline that touches neighbours above which a house belongs to a closed block
FIRE_WALL = 6.0            # m, shortest side wall next to a gap that counts as a fire wall
SAME_WAY = 0.9             # cosine of the angle up to which walls belong to the same front
BESIDE_MODEL = 0.2         # m, such a fire wall begins here; pack_buildings.py takes walls below 0.5 m down into the ground
LOW_ANNEX = 0.45           # a neighbour lower than this share of the wall is an annex: there are windows above it
STREET, YARD, PARTY, OPEN = range(4)


class Edges:
    """All wall lines of a list of polygons as arrays: owner, inner (in a hole), p, q, u (direction), length; first and count for each polygon."""

    def __init__(self, polys):
        rings, owner = shapely.get_rings(polys, return_index=True)
        inner = np.r_[False, owner[1:] == owner[:-1]]
        xy, ring = shapely.get_coordinates(rings, return_index=True)
        k = np.flatnonzero(ring[1:] == ring[:-1])
        self.p, self.q, self.ring = xy[k], xy[k + 1], ring[k]
        self.owner, self.inner = owner[self.ring], inner[self.ring]
        d = self.q - self.p
        self.length = np.hypot(*d.T)
        self.u = d / self.length[:, None]
        self.right = np.column_stack([self.u[:, 1], -self.u[:, 0]])
        self.count = np.bincount(self.owner, minlength=len(polys))
        self.first = np.cumsum(self.count) - self.count


def covers(polys, edges, wanted, chunk=3_000_000):
    """Stretches of the walls of the wanted polygons that touch another one -> edge, from, to (m along the edge), other polygon."""
    i, j = STRtree(polys).query(polys, predicate="dwithin", distance=TOUCH)
    k = (i != j) & wanted[i]
    i, j = i[k], j[k]
    n = edges.count[i] * edges.count[j]
    part = np.cumsum(n) // chunk
    out = []
    for c in range(part[-1] + 1):
        a, b, m = i[part == c], j[part == c], n[part == c]
        pair = np.repeat(np.arange(len(a)), m)
        local = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)
        nb = edges.count[b][pair]
        ea, eb = edges.first[a][pair] + local // nb, edges.first[b][pair] + local % nb
        back = (edges.u[ea] * edges.u[eb]).sum(1) < ANTIPARALLEL
        ea, eb = ea[back], eb[back]
        u, right = edges.u[ea], edges.right[ea]
        s0, s1 = ((edges.p[eb] - edges.p[ea]) * u).sum(1), ((edges.q[eb] - edges.p[ea]) * u).sum(1)      # s0 > s1
        d0, d1 = ((edges.p[eb] - edges.p[ea]) * right).sum(1), ((edges.q[eb] - edges.p[ea]) * right).sum(1)
        lo, hi = np.maximum(s1, 0), np.minimum(s0, edges.length[ea])
        slope = (d0 - d1) / (s0 - s1)
        near = np.maximum(np.abs(d1 + (lo - s1) * slope), np.abs(d1 + (hi - s1) * slope)) < 1.3 * TOUCH
        good = (hi - lo > MIN_PIECE / 2) & near
        out.append(np.column_stack([ea, lo, hi, edges.owner[eb]])[good])
    return np.concatenate(out)


def squares():
    """Squares of the map that houses can look on: outlines, names, and whether each is paved.  A park counts only for the houses that bear its name (Klauzál tér): beside other parks stand fire walls."""
    found = [(g, t.get("name"), t.get("highway") == "pedestrian" or t.get("place") == "square") for _, g, t in objects_osm.load("areas") if not t.get("level", "0").startswith("-")
             and (g.area > SQUARE and (t.get("highway") == "pedestrian" or t.get("place") == "square") or t.get("leisure") == "park" and t.get("name"))]
    return np.array([f[0] for f in found], dtype=object), np.array([f[1] or "" for f in found], dtype=object), np.array([f[2] for f in found], bool)


def in_front(edges, polys, names):
    """For every wall whether a street or a square lies in front of it, and how far the next building is (inf for none within STREET_REACH).  names: street in the address of its house."""
    middle = (edges.p + edges.q) / 2
    a, b = middle + START * edges.right, middle + STREET_REACH * edges.right
    rays, start = shapely.linestrings(np.stack([a, b], 1)), shapely.points(a)
    street = np.array([r["geom"] for r in buildings_osm.load()["roads"] if r["class"] not in NOT_STREETS], dtype=object)
    far = []
    for things in (street, polys):
        d = np.full(len(rays), np.inf)
        for s in range(0, len(rays), 200_000):
            r, t = STRtree(things).query(rays[s:s + 200_000], predicate="intersects")
            hit = shapely.distance(start[s + r], shapely.intersection(rays[s + r], things[t]))
            np.minimum.at(d, s + r, hit)
        far.append(d)
    square, name, paved = squares()                                # houses on a square without a carriageway (Liszt Ferenc tér): without this their fronts were fire walls or had the galleries of a yard
    r, t = STRtree(square).query(rays, predicate="intersects")
    k = paved[t] | (name[t] == names[r])
    hit = shapely.distance(start[r[k]], shapely.intersection(rays[r[k]], square[t[k]]))
    np.minimum.at(far[0], r[k], np.where(hit < SQUARE_REACH, hit, np.inf))
    return far[0] < far[1], far[1]


def sides(edges, buildings, covered, street, free):
    """Kind of every wall without a look at its neighbours above the roof.  free: no building stands within STREET_REACH before it"""
    n = len(buildings)
    contact = np.bincount(edges.owner, covered, n) / np.bincount(edges.owner, edges.length, n)
    tenement = np.array([b["style"] in TENEMENTS for b in buildings])
    block = (contact > IN_BLOCK)[edges.owner]
    kind = np.where(edges.inner, YARD, np.where(street, STREET, np.where(block & tenement[edges.owner], YARD, OPEN)))
    bare = covered < 0.2 * edges.length
    # side of a house in a row, next to a gap: beside a street side, at a right angle to it, and not looking at a street
    index = np.arange(len(kind))
    before, after = index - 1, index + 1
    starts = np.r_[True, edges.ring[1:] != edges.ring[:-1]]
    ends = np.r_[starts[1:], True]
    ring_first = np.maximum.accumulate(np.where(starts, index, 0))
    ring_last = np.minimum.accumulate(np.where(ends, index, len(index))[::-1])[::-1]
    before, after = np.where(starts, ring_last, before), np.where(ends, ring_first, after)
    square = lambda k: (np.abs((edges.u * edges.u[k]).sum(1)) < 0.3) & (kind[k] == STREET)
    gap = block & tenement[edges.owner] & ~edges.inner & (kind != STREET) & (edges.length > FIRE_WALL) & bare
    kind = np.where(gap & (square(before) | square(after)), PARTY, kind)
    kind[fronts_on_squares(edges, kind, free & bare & (edges.length > FIRE_WALL), n)] = STREET          # last: its sides keep their windows
    return kind


def fronts_on_squares(edges, kind, free, n):
    """Numbers of the walls that are the front of a house although no street lies before them: the map draws squares and parks as areas.  Such a house has no street side and no other open side, and free walls;
    its front are the longest of these and those that look the same way."""
    has_front = np.bincount(edges.owner, np.isin(kind, [STREET, OPEN]) & (edges.length > FIRE_WALL), n) > 0
    k = np.flatnonzero(free & (kind == YARD) & ~edges.inner & ~has_front[edges.owner])
    k = k[np.lexsort((edges.length[k], edges.owner[k]))]
    longest = np.zeros(n, int)
    longest[edges.owner[k]] = k                                    # the last one of each house stays, the longest
    return k[(edges.u[k] * edges.u[longest[edges.owner[k]]]).sum(1) > SAME_WAY]


def visible(length, z0, z1, stretches):
    """Pieces (from, to, bottom, top, above a neighbour?) of a wall that the stretches (from, to, bottom, top, blind) leave free."""
    cuts = [0.0]
    for c in sorted([s[0] for s in stretches] + [s[1] for s in stretches]) + [length]:
        if c - cuts[-1] > MIN_PIECE:
            cuts.append(c)
    cuts[-1] = length
    out = []
    for a, b in zip(cuts, cuts[1:]):
        m, bottom, blind = (a + b) / 2, z0, False
        for lo, hi, dark in sorted((s[2], s[3], s[4]) for s in stretches if s[0] < m < s[1]):
            if lo - bottom > MIN_HEIGHT:
                out.append((a, b, bottom, min(lo, z1), blind))
            if hi > bottom:
                bottom, blind = hi, dark
        if z1 - bottom > MIN_HEIGHT:
            out.append((a, b, bottom, z1, blind))
    joined = []
    for w in out:
        if joined and joined[-1][1] == w[0] and joined[-1][2:] == w[2:]:
            joined[-1] = (joined[-1][0], w[1], *w[2:])
        else:
            joined.append(w)
    return joined


def build(buildings, gone=frozenset()):
    """gone: OSM ids that landmark models stand for."""
    polys = np.array([b["poly"] for b in buildings], dtype=object)
    core = np.array([b["zone"] == "core" for b in buildings])
    eave, bottom = np.array([b["eave"] for b in buildings]), np.array([b["min_h"] for b in buildings])
    outline = np.array([b["id"].split("/")[0] for b in buildings])
    model = np.array([b["id"] in gone or o in gone for b, o in zip(buildings, outline)])
    edges = Edges(polys)
    c = covers(polys, edges, core)
    edge, other = c[:, 0].astype(int), c[:, 3].astype(int)
    covered = np.minimum(np.bincount(edge, c[:, 2] - c[:, 1], len(edges.length)), edges.length)
    mine = np.flatnonzero(core[edges.owner])
    street, free = np.zeros((2, len(edges.length)), bool)
    look = Subset(edges, mine)
    names = np.array([b["street"] or "no name" for b in buildings], dtype=object)[edges.owner[mine]]
    street[mine], far = in_front(look, polys, names)
    free[mine] = np.isinf(far)
    kind = sides(edges, buildings, covered, street, free)
    stretches = collections.defaultdict(list)
    for e, a, b, o in zip(edge, c[:, 1], c[:, 2], other):
        i = edges.owner[e]
        if model[o] and not model[i]:
            stretches[e].append((a, b, 0.0, BESIDE_MODEL, True))
            continue
        blind = outline[i] != outline[o] and eave[o] > LOW_ANNEX * eave[i]
        stretches[e].append((a, b, bottom[o], eave[o], blind))
    out = {b["id"]: [] for b in buildings if b["zone"] == "core"}
    p, q, u, length, owner = edges.p, edges.q, edges.u, edges.length, edges.owner
    for e in mine:
        i = owner[e]
        walls = out[buildings[i]["id"]]
        if e not in stretches:
            walls.append((float(p[e, 0]), float(p[e, 1]), float(q[e, 0]), float(q[e, 1]), float(bottom[i]), float(eave[i]), int(kind[e])))
            continue
        for a, b, z0, z1, blind in visible(length[e], bottom[i], eave[i], stretches[e]):
            s, t = p[e] + a * u[e] if a > 0 else p[e], p[e] + b * u[e] if b < length[e] else q[e]
            walls.append((float(s[0]), float(s[1]), float(t[0]), float(t[1]), float(z0), float(z1), PARTY if blind else int(kind[e])))
    return out


class Subset:
    """The wall lines with the given numbers."""

    def __init__(self, edges, k):
        self.p, self.q, self.right = edges.p[k], edges.q[k], edges.right[k]


if __name__ == "__main__":
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        model = pickle.load(f)
    result = build(model, replaced())
    part = OUT.with_suffix(".part")
    with open(part, "wb") as f:
        pickle.dump(result, f, protocol=5)
    part.rename(OUT)
    every = [w for walls in result.values() for w in walls]
    area = collections.Counter()
    for w in every:
        area[w[6]] += np.hypot(w[2] - w[0], w[3] - w[1]) * (w[5] - w[4]) / 1e6
    print(f"{len(result)} buildings, {len(every)} walls, {sum(not w for w in result.values())} without one")
    print("km2 of wall:", {name: round(area[k], 2) for k, name in enumerate(("street", "courtyard", "party", "open"))}, "number:", collections.Counter(w[6] for w in every))
