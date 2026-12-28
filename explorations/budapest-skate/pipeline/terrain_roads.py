"""Smooth heights along every street, path and railway track that lies on the ground.

All ways form one network that shares its heights at crossings. The heights follow the laser points that fall on the way
itself, then the bare-earth surface, and they may bend only as sharply as such a way bends in reality: a railway hardly,
a main road gently, a footpath more. Steps get the rise that their number of treads asks for. Ways that run side by side
(carriageway, pavement, tram) are tied to one level, unless the data clearly show two levels.

Where a bridge crosses a way on the ground there must be room for what passes below. The satellites do not see that: they blur
an embankment and the street beside it into one height. So the upper way must rise or the lower way must sink, until the
clearance is there. Which of them moves is decided by the data: the one whose height is known less well.

The network is used to flatten the terrain across the streets (terrain_grid.py), and it is written out for others.

Needs BUILD/ground_cache/decks.pkl (bridges and what passes below, made by ground_decks.py).

Usage: python terrain_roads.py
Result: terrain_cache/roads_z.pkl: dict id -> {"xyz": array [k,3], "tags": ..., "half": half width in metres}
"""
import pickle
from dataclasses import dataclass

import numpy as np
import shapely
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

from common import core
from ground_decks import CLEARANCE, DECK_DEPTH, DECKS
from terrain import CELL, E0, N0, NX, NY, OUT_CACHE, bilinear
from terrain_base import ERROR_BY_DISTANCE, Prior, hilliness
from terrain_known import level_points
from terrain_lines import CUTS, all_edges, blur_at
from terrain_masks import EXTRA, is_bridge, osm, width

OUT = OUT_CACHE / "roads_z.pkl"
SPACING = 10.0  # m, largest distance between two height points
MARGIN = 500.0  # m around the core, and around the bridges outside it
# Usual radius of a vertical curve in the hills in metres: larger is smoother. In the plain streets are smoother by the
# factor PLAIN. Single sharper bends (ramps, the edge of a terrace) are allowed, see solve().
PLAIN = 5.0
RADIUS = {"motorway": 1500, "trunk": 1000, "primary": 900, "secondary": 700, "tertiary": 500, "unclassified": 400,
          "residential": 400, "living_street": 400, "pedestrian": 400, "service": 150, "track": 100, "cycleway": 200,
          "busway": 500, "construction": 300, "footway": 100, "path": 50, "bridleway": 50, "steps": 25,
          "rail": 3000, "light_rail": 2000, "tram": 500, "narrow_gauge": 800, "funicular": 500, "disused": 2000,
          "abandoned": 1500}
STEP_RISE = 0.155  # m, usual height of one outdoor step
BASE_ERROR = 0.35  # m, trust in the smooth surface at a laser point ...
SAME_ERROR = 3.0  # ... and farther away its expected error, times this, because the error of neighbours is the same
WORST_ERROR = 7.0  # m: but not more, or short ways between walls fly off where no laser point holds them
LASER_ERROR = 0.2
ON_WAY = 4.0  # m, laser points this close to the middle of a way count as lying on it
BESIDE = 13.0  # m, parallel ways this close are one street ...
LEVEL_ERROR = 0.12  # ... and their heights differ by about this much (m)
WALKED = ("footway", "cycleway", "path", "pedestrian")
BESIDE_TRAM, TRAM_ERROR = 7.0, 0.25  # m: a path this close to a tram track, with no wall between them, does not lie lower than the track ...
TRAM_MOST = 3.0  # ... unless the track is higher by more than this: then it runs on a level of its own
LEADS_DOWN = 100.0  # m: a path that reaches a passage or a tunnel within this distance goes down to it on purpose
INSIDE = (E0 + 50, N0 + 50, E0 + CELL * (NX - 1) - 50, N0 + CELL * (NY - 1) - 50)  # the network stays within the grid
RAILWAY = ("rail", "light_rail", "tram", "narrow_gauge", "disused")
# How steeply a bridge itself may climb to its highest point, on top of the slope between its ends. Many footbridges climb
# by stairs, which stand on the same street that the bridge crosses.
CREST = {"rail": 0.01, "light_rail": 0.015, "tram": 0.03, "street": 0.04, "steps": 0.65}
CREST_OTHER = 0.08
CHORD = 1.5  # the two ends of a bridge may differ by this times the height that it can climb
# Slopes that the ways near a bridge may reach to make room. Where a way is steeper already, it may stay so.
RAMP = {"rail": 0.015, "light_rail": 0.03, "disused": 0.015, "narrow_gauge": 0.03, "tram": 0.05, "motorway": 0.05,
        "trunk": 0.06, "primary": 0.06, "secondary": 0.06, "tertiary": 0.07}
RAMP_OTHER = 0.10
ROOM_REACH = 450.0  # m around a bridge that lacks room: the ways that may move
ROOM_ERROR, RAMP_ERROR = 0.05, 0.003  # how exactly the clearance (m) and the slopes are kept
CLEAR_WIDTH = 3.0  # m to each side of the crossing: here the bridge must have its full height
FARTHEST, FARTHEST_ERROR = 10.0, 0.02  # m: no way moves more than this, even if the bridge then stays too low
ROOM_ROUNDS = 14
DAMP = 0.6  # share of each round's change that is taken over, so that a demand that was just met is not forgotten at once
# A way that ends at the middle line of a wider street really begins at its edge, and is level with the street up to there.
EDGE_LEAST = 0.4  # m, difference of the half widths from which a street counts as wider
STRAIGHT_ON, SIDEWAYS = 0.9, 0.8  # cosines: a street goes through a crossing, another one ends at it from the side
EDGE_REACH = 3.0  # half widths: how far from the common corner the edge is looked for, for ways that leave at a small angle
EDGE_ERROR = 0.04  # m
SIDE_ERROR = 0.25  # m, by which the points of side streets usually move for it ...
EDGE_ROOM = 40.0  # ... and how far from the edge
KNOWN_ERROR = 0.1  # m, of the streets whose height is set by hand in terrain_extra.json
ROUNDS = 4  # for the whole network


def kind_of(t):
    return (t.get("highway") or t.get("railway") or "").replace("_link", "")


def on_ground(t):
    """True for ways whose surface is the ground itself: no bridges, tunnels, corridors, upper floors."""
    if kind_of(t) not in RADIUS or is_bridge(t):
        return False
    if t.get("tunnel", "no") not in ("no", "building_passage", "covered"):
        return False
    if t.get("location") in ("underground", "overground", "roof") or t.get("floating") == "yes":
        return False
    if t.get("highway") == "corridor" or t.get("conveying"):
        return False
    if "railway" in t:
        return True  # a track on a higher layer that is no bridge lies on an embankment
    levels = [x for x in t.get("level", "0").replace(",", ";").split(";") if x.strip()]
    if "0" not in [x.strip() for x in levels]:
        return False
    try:
        return float(t.get("layer", "0")) <= 0
    except ValueError:
        return True


def half_width(t):
    """Half of the strip that is level across: the carriageway and a pavement."""
    k = kind_of(t)
    if k in ("rail", "light_rail", "disused", "abandoned", "narrow_gauge", "funicular"):
        return 2.5
    if k == "tram":
        return 2.0
    if k in ("footway", "path", "steps", "bridleway", "cycleway"):
        return 1.5
    if k in ("track", "service"):
        return 2.5
    return width(t) / 2 + 2.0


class Network:
    """Height points (nodes) along ways. Ways that share an OSM node share the height point."""

    def __init__(self, ways):
        self.ways, xy, index = [], [], {}
        for g, t, i in ways:
            c = np.array(g.coords)[:, :2]
            ids = []
            for a, b in zip(c[:-1], c[1:]):
                k = max(1, int(np.ceil(np.hypot(*(b - a)) / SPACING)))
                for s in range(k + 1):
                    if s == 0 and ids:
                        continue
                    p = a + (b - a) * s / k
                    key = (round(p[0], 2), round(p[1], 2)) if s in (0, k) else None
                    if key is None or key not in index:
                        if key is not None:
                            index[key] = len(xy)
                        ids.append(len(xy))
                        xy.append(p)
                    elif not ids or ids[-1] != index[key]:
                        ids.append(index[key])
            if len(ids) > 1:
                self.ways.append((np.array(ids), t, i))
        self.xy = np.array(xy)


def is_street(t):
    """A way with a carriageway, on which others end at its edge."""
    return kind_of(t) != "steps" and "railway" not in t


def through_streets(at):
    """at: the arms of a corner, [(street, direction)]. The streets that go through it nearly straight, with the directions of both arms."""
    out = []
    for x, (a, u) in enumerate(at):
        for b, v in at[x + 1:]:
            if u @ v < -STRAIGHT_ON:
                out.append(((a, b), u))
    return out


def wider_at(ways):
    """For every way: its corners on streets that belong to the crossing more than the way itself: [(corner, [numbers of these streets])].

    These are wider streets, and streets of the same width that go through where the way ends."""
    corner = lambda p: (round(p[0], 2), round(p[1], 2))
    half = [half_width(t) for _, t, _ in ways]
    coords = [np.array(g.coords)[:, :2] for g, _, _ in ways]
    at = {}
    for m, (_, t, _) in enumerate(ways):
        if is_street(t):
            c = coords[m]
            for k in range(len(c)):
                arms = at.setdefault(corner(c[k]), [])
                for j in (k - 1, k + 1):
                    if 0 <= j < len(c):
                        d = c[j] - c[k]
                        arms.append((m, d / max(np.hypot(*d), 1e-6)))
    for i, (_, t, _) in enumerate(ways):
        c, out = coords[i], []
        for k in range(len(c)) if "railway" not in t else ():
            arms = at.get(corner(c[k]), ())
            over = {m for m, _ in arms if half[m] > half[i] + EDGE_LEAST}
            if not over and k in (0, len(c) - 1) and len(arms) > 2:
                d = c[1 if k == 0 else k - 1] - c[k]
                d = d / max(np.hypot(*d), 1e-6)
                for pair, u in through_streets([x for x in arms if x[0] != i]):
                    if min(half[m] for m in pair) > half[i] - EDGE_LEAST and abs(u @ d) < SIDEWAYS:
                        over.update(pair)
            if over:
                out.append((k, sorted(over)))
        yield out


def with_edges(ways):
    """The same ways with a corner more where they cross the edge of a wider street that they meet: there they really begin."""
    out, half = [], [half_width(t) for _, t, _ in ways]
    for (g, t, i), meets in zip(ways, wider_at(ways)):
        c = np.array(g.coords)[:, :2]
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        new = []
        for k, streets in meets:
            for d in (-1, 1):
                q = s[k] + d * np.arange(0.5, EDGE_REACH * max(half[m] for m in streets), 0.5)
                q = q[(q > 0.5) & (q < s[-1] - 0.5)]
                p = shapely.points(np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1]))
                on = np.logical_or.reduce([shapely.distance(p, ways[m][0]) < half[m] for m in streets])
                if len(q) and not on.all():
                    new.append(q[np.argmin(on)])
        new = [q for q in new if np.abs(s - q).min() > 0.5]
        if new:
            q = np.unique(np.concatenate([s, new]))
            g = shapely.LineString(np.column_stack([np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])]))
        out.append((g, t, i))
    return out


def edge_rows(net, ways):
    """Height points of a way that lie on a wider street which it meets: they are level with that street."""
    rows, part, at, value = 0, [], [], []
    lines = [shapely.LineString(net.xy[ids]) for ids, _, _ in net.ways]
    s = [np.concatenate([[0], np.cumsum(np.hypot(*np.diff(net.xy[ids], axis=0).T))]) for ids, _, _ in net.ways]
    for i, meets in enumerate(wider_at(ways)):
        ids = net.ways[i][0]
        for k, streets in meets:
            here = shapely.Point(ways[i][0].coords[k])
            half = np.array([half_width(net.ways[m][1]) for m in streets])
            near = ids[np.hypot(*(net.xy[ids] - [here.x, here.y]).T) < EDGE_REACH * half.max()]
            d = np.array([shapely.distance(shapely.points(net.xy[near]), lines[m]) for m in streets])
            for j, m in zip(near, d.argmin(0)):
                n = net.ways[streets[m]][0]
                if j in n or d[m, near == j][0] > half[m] + 0.6:
                    continue
                q = lines[streets[m]].project(shapely.Point(net.xy[j]))
                b = min(max(np.searchsorted(s[streets[m]], q), 1), len(n) - 1)
                f = (q - s[streets[m]][b - 1]) / (s[streets[m]][b] - s[streets[m]][b - 1])
                part += [rows] * 3
                at += [j, n[b - 1], n[b]]
                value += [1.0, f - 1, -f]
                rows += 1
    return sparse.csr_matrix((value, (part, at)), shape=(rows, len(net.xy)))


def curvature_rows(net):
    """Bend at every inner height point: (left, middle, right, weights, strength)."""
    L, M, R, A, B, S = [], [], [], [], [], []
    for ids, t, _ in net.ways:
        if len(ids) < 3:
            continue
        p = net.xy[ids]
        d = np.maximum(np.hypot(*np.diff(p, axis=0).T), 0.5)
        a, b = d[:-1], d[1:]
        m = (a + b) / 2
        L.append(ids[:-2]); M.append(ids[1:-1]); R.append(ids[2:])
        A.append(1 / (a * m)); B.append(1 / (b * m))
        S.append(RADIUS[kind_of(t)] * np.sqrt(m / SPACING))
    return [np.concatenate(x) for x in (L, M, R, A, B, S)]


def through_rows(net):
    """Bend at the ends of ways: pairs of ways of the same class that meet and go on nearly straight."""
    ends = {}
    for w, (ids, t, _) in enumerate(net.ways):
        if kind_of(t) == "steps":
            continue
        for end, inner in ((ids[0], ids[1]), (ids[-1], ids[-2])):
            ends.setdefault(end, []).append((inner, kind_of(t)))
    rows = []
    for v, arms in ends.items():
        for x in range(len(arms)):
            for y in range(x + 1, len(arms)):
                (u, k1), (w, k2) = arms[x], arms[y]
                p, q = net.xy[v] - net.xy[u], net.xy[w] - net.xy[v]
                a, b = max(np.hypot(*p), 0.5), max(np.hypot(*q), 0.5)
                if u != w and p @ q > 0.8 * a * b:
                    m = (a + b) / 2
                    rows.append((u, v, w, 1 / (a * m), 1 / (b * m), min(RADIUS[k1], RADIUS[k2]) * np.sqrt(m / SPACING)))
    return [np.array(x) for x in zip(*rows)]


def bend_rows(net, plain):
    """Row matrix whose product with the heights is the bend of the ways, against the usual one. plain: as in wishes_of()."""
    u, v, w, a, b, k = [np.concatenate(x) for x in zip(curvature_rows(net), through_rows(net))]
    k = k * (1 + (PLAIN - 1) * plain[v])
    row = np.arange(len(u))
    return sparse.csr_matrix((np.concatenate([a, -(a + b), b]) * np.tile(k, 3), (np.tile(row, 3), np.concatenate([u, v, w]))), shape=(len(u), len(net.xy)))


def laser_rows(net, obs):
    """Laser ground points on the ways: (row matrix, heights, weights)."""
    seg = np.concatenate([np.column_stack([ids[:-1], ids[1:]]) for ids, t, _ in net.ways])
    a, b = net.xy[seg[:, 0]], net.xy[seg[:, 1]]
    good = obs["prob"] > 0.5
    p, z, c = np.column_stack([obs["e"], obs["n"]])[good], obs["z"][good], obs["count"][good]
    tree = cKDTree((a + b) / 2)
    dist, near = tree.query(p, k=6, distance_upper_bound=SPACING + ON_WAY)
    best, bs, bf = np.full(len(p), np.inf), np.zeros(len(p), int), np.zeros(len(p))
    for k in range(near.shape[1]):
        ok = near[:, k] < len(seg)
        s = np.where(ok, near[:, k], 0)
        d = b[s] - a[s]
        f = np.clip(((p - a[s]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-6), 0, 1)
        q = np.where(ok, np.hypot(*(p - a[s] - f[:, None] * d).T), np.inf)
        m = q < best
        best[m], bs[m], bf[m] = q[m], s[m], f[m]
    m = best < ON_WAY
    row = np.arange(m.sum())
    A = sparse.csr_matrix((np.concatenate([1 - bf[m], bf[m]]),
                           (np.tile(row, 2), np.concatenate([seg[bs[m], 0], seg[bs[m], 1]]))),
                          shape=(m.sum(), len(net.xy)))
    return A, z[m], np.minimum(c[m] / 30, 1), p[m]


def side_by_side(net):
    """Pairs of pieces of ways that run side by side with no mapped wall between them: (all pieces [n, 3]: first point, last point, way;
    first piece of each pair, its neighbour, place along the neighbour (0..1) beside the middle of the first, metres between them)"""
    seg = np.concatenate([np.column_stack([ids[:-1], ids[1:], np.full(len(ids) - 1, w)])
                          for w, (ids, t, _) in enumerate(net.ways) if kind_of(t) != "steps"])
    a, b = net.xy[seg[:, 0]], net.xy[seg[:, 1]]
    mid, d = (a + b) / 2, b - a
    length = np.maximum(np.hypot(*d.T), 0.01)
    u = d / length[:, None]
    dist, near = cKDTree(mid).query(mid, k=12, distance_upper_bound=BESIDE + SPACING / 2)
    pairs = []
    for k in range(1, near.shape[1]):
        s = np.flatnonzero(near[:, k] < len(seg))
        t = near[s, k]
        f = ((mid[s] - a[t]) * u[t]).sum(1) / length[t]
        q = np.hypot(*(mid[s] - a[t] - (np.clip(f, 0, 1) * length[t])[:, None] * u[t]).T)
        ok = (seg[s, 2] != seg[t, 2]) & (np.abs((u[s] * u[t]).sum(1)) > 0.94) & (f > -0.1) & (f < 1.1) & (q < BESIDE) & (q > 0.5)
        pairs.append(np.column_stack([s, t, np.clip(f, 0, 1), q])[ok])
    pairs = np.concatenate(pairs)
    s, t, f, q = pairs[:, 0].astype(int), pairs[:, 1].astype(int), pairs[:, 2], pairs[:, 3]
    walls = shapely.STRtree([g for g, k in all_edges()[0] if k in CUTS])
    links = shapely.linestrings(np.stack([mid[s], a[t] + (f * length[t])[:, None] * u[t]], 1))
    ok = np.ones(len(s), bool)
    ok[np.unique(walls.query(links, predicate="intersects")[0])] = False
    return seg, s[ok], t[ok], f[ok], q[ok]


def tie_rows(net, blur):
    """Pairs of ways that run side by side: (row matrix whose product with the heights is their difference, error)."""
    seg, s, t, f, q = side_by_side(net)
    # Beside walls and quays two ways may lie on two levels: there only ways with the same name are tied.
    names = np.array([t_.get("name", str(k)) for k, (_, t_, _) in enumerate(net.ways)])
    ok = (np.maximum(blur[seg[s, 0]], blur[seg[t, 0]]) < 1.0) | (names[seg[s, 2]] == names[seg[t, 2]])
    s, t, f, q = s[ok], t[ok], f[ok], q[ok]
    row, half = np.arange(len(s)), np.full(len(s), 0.5)
    T = sparse.csr_matrix((np.concatenate([half, half, f - 1, -f]),
                           (np.tile(row, 4), np.concatenate([seg[s, 0], seg[s, 1], seg[t, 0], seg[t, 1]]))), shape=(len(s), len(net.xy)))
    return T, LEVEL_ERROR * (1 + q / BESIDE)


def leads_below(net):
    """[points] True where a path or a flight of steps reaches a covered way or a tunnel for people within LEADS_DOWN."""
    walk = (*WALKED, "steps")
    below = {(round(x, 2), round(y, 2)) for g, t, _ in osm()["line"]
             if kind_of(t) in walk and (t.get("covered") == "yes" or t.get("tunnel", "no") not in ("no", "building_passage"))
             for x, y in shapely.get_coordinates(g)}
    seg = np.concatenate([np.empty((0, 2), int), *(np.column_stack([ids[:-1], ids[1:]]) for ids, t, _ in net.ways if kind_of(t) in walk)])
    length = np.hypot(*(net.xy[seg[:, 0]] - net.xy[seg[:, 1]]).T)
    start = [k for k, (x, y) in enumerate(net.xy) if (round(x, 2), round(y, 2)) in below]
    if not start:
        return np.zeros(len(net.xy), bool)
    paths = sparse.csr_matrix((length, (seg[:, 0], seg[:, 1])), shape=(len(net.xy),) * 2)
    return dijkstra(paths, directed=False, indices=start, min_only=True, limit=LEADS_DOWN) < np.inf


def tram_wish(net, z):
    """A path beside a tram track does not lie lower than the track.  z: the heights found without this wish; they stay for the track.
    The promenades on the quays lay up to 2.6 m deep between the track and the road: tie_rows() leaves them alone beside a quay wall, and the smooth surface mixes the quay with the river."""
    seg, s, t, f, q = side_by_side(net)
    kind = np.array([kind_of(tags) for _, tags, _ in net.ways])[seg[:, 2]]
    track = z[seg[t, 0]] * (1 - f) + z[seg[t, 1]] * f
    rise = track - z[seg[s, :2]].mean(1)
    k = np.flatnonzero(np.isin(kind[s], WALKED) & (kind[t] == "tram") & (q < BESIDE_TRAM) & (rise > 0) & (rise < TRAM_MOST) & ~leads_below(net)[seg[s, :2]].any(1))
    row = np.arange(len(k))
    M = sparse.csr_matrix((np.full(2 * len(k), 0.5), (np.tile(row, 2), np.concatenate([seg[s[k], 0], seg[s[k], 1]]))), shape=(len(k), len(net.xy)))
    print(f"paths lower than a tram track beside them at {len(k)} places, by more than 0.3 m at {(rise[k] > 0.3).sum()}", flush=True)
    return Wish(M, track[k], np.full(len(k), TRAM_ERROR), 1.0, 0)


def step_rows(net, base):
    """Rise of the flights of steps whose treads are counted: (first, last, rise, error).

    A flight with a loose end leads to a metro station or into a house. Its rise says nothing about the ground.
    """
    rows, ways_at = [], np.bincount(np.concatenate([np.unique(ids) for ids, _, _ in net.ways]))
    for ids, t, _ in net.ways:
        if kind_of(t) != "steps" or not t.get("step_count", "").isdigit() or ways_at[ids[[0, -1]]].min() < 2:
            continue
        rise = int(t["step_count"]) * STEP_RISE
        fall = base[ids[-1]] - base[ids[0]]
        sign = {"up": 1, "down": -1}.get(t.get("incline"), np.sign(fall) if abs(fall) > 0.3 * rise else 0)
        if sign:
            rows.append((ids[0], ids[-1], sign * rise, 0.2 + 0.08 * rise))
    return [np.array(x) for x in zip(*rows)]


def known_heights(net):
    """Height points of streets whose height is set by hand in terrain_extra.json: [(point, height, error)]."""
    out = {}
    for s in EXTRA["streets"]:
        e0, n0, e1, n1 = s["box"]
        for ids, t, _ in net.ways:
            if t.get("name") == s["name"] and "tunnel" not in t:
                x, y = net.xy[ids].T
                out.update((k, (s["z"], KNOWN_ERROR)) for k in ids[(x > e0) & (x < e1) & (y > n0) & (y < n1)])
    if EXTRA["streets"] and not out:
        raise ValueError("no street of terrain_extra.json is in the network")
    flat = np.unique(np.concatenate([ids for ids, t, _ in net.ways if kind_of(t) not in ("steps", "tram", "funicular")]))  # the trams have a tunnel there
    for level in EXTRA["levels"]:
        if level.get("reach", 0) > 0:
            near, z = level_points(level, net.xy[flat])
            if not near.any():
                raise ValueError(f"no way near the level {level['name']} of terrain_extra.json")
            out.update((k, (v, level["error"])) for k, v in zip(flat[near], z[near]))
    return [(k, z, e) for k, (z, e) in out.items()]


def solve_sparse(H, b):
    """Direct solution of a symmetric positive system. Street networks are nearly planar, so the factors stay sparse."""
    return splu(H.tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True}).solve(b)


@dataclass
class Wish:
    """The wish that M z = target, with a usual error. A wish that is missed by far loses its say: faster with power 2,
    never with power 0."""
    M: sparse.csr_matrix
    target: np.ndarray
    err: np.ndarray
    trust: float | np.ndarray = 1.0
    power: int = 1

    def weight(self, z):
        return self.trust / self.err ** 2 / (1 + ((self.M @ z - self.target) / (3 * self.err)) ** 2) ** self.power

    def within(self, inside, z):
        """The same wish for the heights inside only, with all others held at z."""
        rows = np.flatnonzero(np.diff((abs(self.M[:, inside])).indptr))
        M = self.M[rows]
        pick = lambda v: v[rows] if np.ndim(v) else v
        return type(self)(M[:, inside].tocsr(), pick(self.target) - M[:, ~inside] @ z[~inside], pick(self.err), pick(self.trust), self.power)


class AtLeast(Wish):
    """The demand that M z >= target: counts only where it is not met."""

    def weight(self, z):
        return np.where(self.M @ z < self.target, 1 / self.err ** 2, 0.0)


def fulfil(wishes, z, rounds, damp=1.0):
    """Heights that serve all wishes best. The weights depend on the heights, so it takes a few rounds."""
    for k in range(rounds):
        H, b = 0, 0
        for wish in wishes:
            P = wish.M.T @ sparse.diags(wish.weight(z))
            H, b = H + P @ wish.M, b + P @ wish.target
        new = solve_sparse(H, b)
        z = new if k == rounds - 1 else z + damp * (new - z)
    return z


def wishes_of(net, base, err, slope, plain, obs, blur):
    """All that is known about the heights.

    base, err: height and expected error of the surface at its points; slope: grid; plain: 1 in the plain, 0 in the hills;
    blur: the part of the error that comes from walls nearby.
    """
    n = len(net.xy)
    berr = np.sqrt(BASE_ERROR ** 2 + (4.0 * bilinear(slope, net.xy[:, 0], net.xy[:, 1])) ** 2 + np.minimum(SAME_ERROR * err, WORST_ERROR) ** 2)
    D = bend_rows(net, plain)
    A, zl, trust, pl = laser_rows(net, obs)
    lerr = np.sqrt(LASER_ERROR ** 2 + (4.0 * bilinear(slope, pl[:, 0], pl[:, 1])) ** 2)
    f, l, rise, rerr = step_rows(net, base)
    row = np.arange(len(f))
    C = sparse.csr_matrix((np.concatenate([-np.ones(len(f)), np.ones(len(f))]),
                           (np.tile(row, 2), np.concatenate([f, l]))), shape=(len(f), n))
    T, terr = tie_rows(net, blur)
    known = known_heights(net)
    P = sparse.csr_matrix((np.ones(len(known)), (np.arange(len(known)), [k for k, _, _ in known])), shape=(len(known), n))
    print(f"{n} height points, {len(net.ways)} ways, {len(zl)} laser points on ways, {len(f)} counted flights, {len(terr)} ties", flush=True)
    return {"surface": Wish(sparse.identity(n, format="csr"), base, berr), "bend": Wish(D, np.zeros(D.shape[0]), np.ones(D.shape[0])),
            "laser": Wish(A, zl, lerr, trust), "steps": Wish(C, rise, rerr), "ties": Wish(T, np.zeros(len(terr)), terr, 1.0, 2),
            "known": Wish(P, *np.array([(z, e) for _, z, e in known]).T, 1.0, 0)}


def spans(ways):
    """Every place where a bridge crosses something, with the two places where the bridge reaches the ground on either side.

    A bridge can consist of many ways, so its lines are followed as a graph. Yields (kind of the way below, place, and for each
    side: place on the ground, distance to it, height that the bridge can climb on this distance; then the same height for both
    sides together, up to the middle of the crossing).
    """
    lines = [np.asarray(w["line"]) for w in ways]
    corner, index = np.unique(np.round(np.vstack(lines), 1), axis=0, return_inverse=True)
    index, start = index.ravel(), np.cumsum([0] + [len(l) for l in lines])
    a = np.concatenate([index[i:j - 1] for i, j in zip(start[:-1], start[1:])])
    b = np.concatenate([index[i + 1:j] for i, j in zip(start[:-1], start[1:])])
    length = np.maximum(np.hypot(*(corner[a] - corner[b]).T), 0.01)
    crest = np.concatenate([np.full(len(l) - 1, CREST.get(w["kind"], CREST_OTHER)) for w, l in zip(ways, lines)])
    ground = np.unique([index[k] for w, i, j in zip(ways, start[:-1], start[1:]) for on, k in zip(w["on_ground"], (i, j - 1)) if on])
    if len(ground) < 2:
        return
    for w, line, i in zip(ways, lines, start):
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        own = CREST.get(w["kind"], CREST_OTHER)
        for at, below in w["below"]:
            if below == "water":
                continue
            k = min(np.searchsorted(s, at, side="right") - 1, len(line) - 2)
            one, two = index[i + k], index[i + k + 1]
            here = ((a == one) & (b == two)) | ((a == two) & (b == one))
            d, climb = [dijkstra(sparse.coo_matrix((v[~here], (a[~here], b[~here])), (len(corner),) * 2).tocsr(),
                                 directed=False, indices=[one, two])[:, ground] for v in (length, length * crest)]
            g1, g2 = d.argmin(1)
            if np.isfinite(d[0, g1]) and np.isfinite(d[1, g2]) and g1 != g2:
                before, after = at - s[k], s[k + 1] - at
                narrow = CLEAR_WIDTH * own
                place = line[k] + (line[k + 1] - line[k]) * before / max(before + after, 0.01)
                yield (below, place, corner[ground[g1]], d[0, g1] + before, max(climb[0, g1] + before * own - narrow, 0),
                       corner[ground[g2]], d[1, g2] + after, max(climb[1, g2] + after * own - narrow, 0),
                       climb[0, g1] + climb[1, g2] + (before + after) * own)


def bridge_rows(net):
    """Two sets of rows. For every place where a bridge crosses a way on the ground: (row matrix: bridge minus lower way, room
    needed, place). For every bridge: (row matrix: one end minus the other, largest difference allowed, place); this holds
    also for bridges over streams, which have no way below.

    Between the two places where it reaches the ground the bridge is a straight line with a gentle crest.
    """
    with open(DECKS, "rb") as f:
        decks = pickle.load(f)["deck"]
    seg = np.concatenate([np.column_stack([ids[:-1], ids[1:], np.full(len(ids) - 1, kind_of(t) in RAILWAY)]) for ids, t, _ in net.ways])
    lines = shapely.linestrings(net.xy[seg[:, :2]])
    trees = {rail: (np.flatnonzero(seg[:, 2] == rail), shapely.STRtree(lines[seg[:, 2] == rail])) for rail in (False, True)}
    nodes = cKDTree(net.xy)
    no_bridge = shapely.union_all([shapely.Point(x["at"]).buffer(x["radius"]) for x in EXTRA["no_room"]])
    rows, chords, lost = [], [], 0
    for below, place, one, d1, climb1, two, d2, climb2, both in (x for d in decks for x in spans(d["way"])):
        (off1, off2), (a, b) = nodes.query([one, two])
        p = shapely.Point(place)
        if no_bridge.contains(p):
            continue
        which, tree = trees[below in RAILWAY]
        k = tree.query_nearest(p, max_distance=3.0)
        if max(off1, off2) > 0.6 or not len(k):
            lost += 1  # outside the area, or on ways that this network leaves out
            continue
        c, d = seg[which[k[0]], :2]
        g = lines[which[k[0]]].project(p, normalized=True)
        rows.append((a, b, c, d, d1 / max(d1 + d2, 0.01), g, CLEARANCE.get(below, 3.0) + DECK_DEPTH - min(climb1, climb2), *place))
        chords.append((a, b, CHORD * both, *place))
    for w in (w for d in decks for w in d["way"] if all(w["on_ground"])):
        line = np.asarray(w["line"])
        (off1, off2), (a, b) = nodes.query(line[[0, -1]])
        if max(off1, off2) <= 0.6 and a != b and not no_bridge.contains(shapely.Point(line.mean(0))):
            length = np.hypot(*np.diff(line, axis=0).T).sum()
            chords.append((a, b, CHORD * CREST.get(w["kind"], CREST_OTHER) * length, *line.mean(0)))
    r, c = np.array(rows), np.array(chords)
    f, g, row = r[:, 4], r[:, 5], np.arange(len(r))
    G = sparse.csr_matrix((np.concatenate([1 - f, f, g - 1, -g]), (np.tile(row, 4), r[:, :4].T.ravel().astype(int))), shape=(len(r), len(net.xy)))
    print(f"{len(r)} crossings under bridges, {lost} more lie outside the network")
    E = sparse.csr_matrix((np.repeat([1.0, -1.0], len(c)), (np.tile(np.arange(len(c)), 2), c[:, :2].T.ravel().astype(int))), shape=(len(c), len(net.xy)))
    return (G, r[:, 6], r[:, 7:9]), (E, c[:, 2], c[:, 3:5])


def slope_rows(net, inside, z):
    """Slope of every piece of a way inside: (row matrix, largest slope allowed)."""
    rows = [(a, b, RAMP.get(kind_of(t), RAMP_OTHER)) for ids, t, _ in net.ways if kind_of(t) != "steps"
            for a, b in zip(ids[:-1], ids[1:]) if inside[a] and inside[b]]
    r = np.array(rows)
    a, b = r[:, 0].astype(int), r[:, 1].astype(int)
    d = np.maximum(np.hypot(*(net.xy[a] - net.xy[b]).T), 1.0)
    row = np.arange(len(r))
    S = sparse.csr_matrix((np.concatenate([-1 / d, 1 / d]), (np.tile(row, 2), np.concatenate([a, b]))), shape=(len(r), len(z)))
    return S, np.maximum(r[:, 2], np.abs(S @ z))


def make_room(net, z, wishes):
    """Raise the ends of bridges and lower the ways under them until everything fits."""
    (G, need, place), (E, most, middle) = bridge_rows(net)
    lack = need - G @ z
    short, steep = lack > ROOM_ERROR, np.abs(E @ z) > most + ROOM_ERROR
    inside = np.isfinite(cKDTree(np.vstack([place[short], middle[steep]])).query(net.xy, distance_upper_bound=ROOM_REACH)[0])
    S, limit = slope_rows(net, inside, z)
    error = np.full(len(limit), RAMP_ERROR)
    same, firm = sparse.identity(len(z), format="csr"), np.full(len(z), FARTHEST_ERROR)
    level = np.full(len(most), ROOM_ERROR)
    demands = [AtLeast(G, need, np.full(len(need), ROOM_ERROR)), AtLeast(E, -most, level), AtLeast(-E, -most, level), AtLeast(S, -limit, error), AtLeast(-S, -limit, error),
               AtLeast(same, z - FARTHEST, firm), AtLeast(-same, -z - FARTHEST, firm)]
    new = z.copy()
    new[inside] = fulfil([w.within(inside, z) for w in [*wishes.values(), *demands]], z[inside], ROOM_ROUNDS, DAMP)
    after = need - G @ new
    up, down = (new - z)[inside].max(), (new - z)[inside].min()
    print(f"room under bridges: {short.sum()} of {len(need)} crossings lacked {np.median(lack[short]):.1f} m (median), now "
          f"{(after > 0.3).sum()} lack more than 0.3 m, worst {after.max():.1f} m. "
          f"{steep.sum()} of {len(most)} bridges were too steep, now {(np.abs(E @ new) > most + 0.3).sum()}. {inside.sum()} height points could move: "
          f"{(np.abs(new - z) > 0.5).sum()} by more than 0.5 m, highest rise {up:.1f} m, deepest cut {-down:.1f} m")
    return new


def level_to_edges(ways, net, z):
    """Makes the first metres of every side street level with the main street, up to its edge. Everything else changes as little as possible.

    Returns a new network, which has a point more at each edge, and its heights."""
    more = Network(with_edges(ways))
    old = np.empty(len(more.xy))
    for (ids, _, i), (new, _, j) in zip(net.ways, more.ways, strict=True):
        assert i == j
        s, q = (np.concatenate([[0], np.cumsum(np.hypot(*np.diff(n.xy[k], axis=0).T))]) for n, k in ((net, ids), (more, new)))
        old[new] = np.interp(q * (s[-1] / q[-1]), s, z[ids])
    E, D = edge_rows(more, ways), bend_rows(more, np.zeros(len(old)))
    error = np.full(len(old), SIDE_ERROR)
    error[E.indices[E.data < 0]] = EDGE_ERROR  # the points of the main streets
    # Beside the edges that were not level the ways find a new smooth course, elsewhere they keep their bends.
    uneven = np.unique(E[np.abs(E @ old) > EDGE_ERROR].indices)
    near = cKDTree(more.xy[uneven]).query(more.xy, distance_upper_bound=EDGE_ROOM)[0] < EDGE_ROOM
    bends = np.where(abs(D) @ near > 0, 0, D @ old)
    level = Wish(E, np.zeros(E.shape[0]), np.full(E.shape[0], EDGE_ERROR))
    new = fulfil([Wish(sparse.identity(len(old), format="csr"), old, error), Wish(D, bends, np.ones(D.shape[0])), level], old, ROUNDS)
    print(f"{E.shape[0]} points on wider streets, {(np.abs(E @ old) > 0.1).sum()} were off by more than 0.1 m, now {(np.abs(E @ new) > 0.1).sum()}; "
          f"{(np.abs(new - old) > 0.05).mean():.1%} of all points moved by more than 5 cm, {(np.abs(new - old) > 0.3).mean():.1%} by more than 30 cm")
    return more, new


def within(line, grid):
    """The part of a way that lies on the grid, the longest one if there are several: a main line that leaves the city would otherwise be missing under the bridges at its edge."""
    if grid.contains(line):
        return line
    return max(shapely.get_parts(shapely.intersection(line, grid)), key=shapely.length)


def prepare():
    """(ways, network, wishes, height of the smooth surface at its points)"""
    with np.load(OUT_CACHE / "base_3.npz") as d:
        h, err = d["h"], d["err"]
    with np.load(OUT_CACHE / "ground_obs_3.npz") as d:
        obs = {k: d[k] for k in d.files}
    with open(DECKS, "rb") as f:
        bridges = [d["outline"] for d in pickle.load(f)["deck"]]
    area, grid = shapely.union_all([core().buffer(MARGIN), *shapely.buffer(bridges, MARGIN)]), shapely.box(*INSIDE)
    shapely.prepare([area, grid])
    ways = [(within(g, grid), t, i) for g, t, i in osm()["line"] if on_ground(t) and area.intersects(g) and grid.intersects(g)]
    net = Network(ways)
    e, n = net.xy.T
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(h, 2), CELL))
    blur = blur_at(net.xy)
    base = bilinear(h, e, n)
    far = np.maximum(bilinear(err, e, n) - ERROR_BY_DISTANCE[0], 0)
    return ways, net, wishes_of(net, base, np.hypot(far, blur), slope, 1 - bilinear(hilliness(h, Prior()), e, n), obs, blur), base


def write(net, z):
    out = {i: {"xyz": np.column_stack([net.xy[ids], z[ids]]), "tags": t, "half": half_width(t)}
           for ids, t, i in net.ways}
    with open(OUT, "wb") as f:
        pickle.dump(out, f)
    grades(out)


def main():
    ways, net, wishes, base = prepare()
    z = fulfil(wishes.values(), base, ROUNDS)
    wishes["trams"] = tram_wish(net, z)
    z = fulfil(wishes.values(), z, ROUNDS)
    e = wishes["laser"].M @ z - wishes["laser"].target
    print(f"laser points minus way: median {np.median(-e):.2f}, middle 90 % {np.percentile(-e, 5):.2f} to "
          f"{np.percentile(-e, 95):.2f} m; way minus smooth surface: rms {np.std(z - base):.2f} m", flush=True)
    write(*level_to_edges(ways, net, make_room(net, z, wishes)))


def grades(roads):
    """Print how steep the ways are, by kind."""
    by = {}
    for r in roads.values():
        d = np.diff(r["xyz"], axis=0)
        l = np.hypot(d[:, 0], d[:, 1])
        by.setdefault(kind_of(r["tags"]), []).append(np.column_stack([l, np.abs(d[:, 2])]))
    for k, v in sorted(by.items(), key=lambda x: -sum(len(a) for a in x[1])):
        a = np.concatenate(v)
        a = a[a[:, 0] > 1]
        g = a[:, 1] / a[:, 0] * 100
        o = np.argsort(g)
        c = np.cumsum(a[o, 0]) / a[:, 0].sum()
        q = [g[o][min(np.searchsorted(c, p), len(g) - 1)] for p in (0.5, 0.9, 0.99, 0.999)]
        print(f"  {k:14s} {a[:, 0].sum() / 1000:7.1f} km  grade % median {q[0]:.1f}  90 % {q[1]:.1f}  99 % {q[2]:.1f}  "
              f"99.9 % {q[3]:.1f}  max {g.max():.0f}")


if __name__ == "__main__":
    main()
