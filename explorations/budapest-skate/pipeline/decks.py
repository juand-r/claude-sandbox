"""Heights of bridges.  python decks.py  -> BUILD/pack/decks.pkl

OpenStreetMap knows where a bridge is but not how high.  Two sources, in this order:
  1. A landmark model says how high its road is (`deck=` of kit.export, docs/LANDMARK_KIT.md).  The model also brings the body of the bridge ("own": True).
     It can leave some of the ways to the city ("leaves": ids of ways).
  2. solve(): a string pulled tight between the ends on the ground and over everything that passes below, then rounded.  A string cannot
     overshoot: no bridge is higher than its obstacles demand or lower than its ends.
Bridges that lie inside a landmark model, which brings its own floor there, are left out (modelled()), and so are the footbridges to the landing stages in the river: steel gangways stand
for them (landing_stages.py).  "of" is the number of the bridge in ground_decks.py.
A bridge whose ways run over each other becomes several decks (storeys.py), because a deck has one height for each place.
Each deck gets a layer number so that decks of one layer never come near each other: pack_ground.py makes one height grid for each layer.
"""
import json
import pickle

import numpy as np
import shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve

import ground_decks
import ground_slopes
import landing_stages
import packlib as P
import storeys

OUT = P.PACK / "decks.pkl"
APART = 16.0                                                       # metres between two decks of one layer
BEYOND = 14.0                                                      # a deck line is continued by this much where it meets the ground, so that the heights beside it fit up to its end
CROSSED, OTHER = 5.0, 0.5                                          # ... unless it would come within CROSSED metres of another line of the bridge that lies more than OTHER metres higher or lower there
GRID = 2.0                                                         # metres between the points at which pack_ground.py asks for the height of a deck: with 8 m a flyover and the stairs beside it became one slope
MODELLED = 0.85                                                    # share of a bridge that lies where a landmark model has cut the ground open: the model brings its floor, its stairs and its railings


STEP = 4.0                                                         # metres between the points of the string
ROUND = 7.0                                                        # radius over which its corners are rounded
BESIDE = 9.0                                                       # ways of one bridge nearer than this have the same height ...
LEVEL = 1.5                                                        # ... if they would come within LEVEL metres of each other by themselves, or if they touch all the way from the place where they part (together())
RIVER = 9.6                                                        # clear height over the Danube at its normal level
DEPTH = 0.9
PONTOON = 1.0                                                      # metres above the water: a floating end of a larger bridge.  Single footbridges that end in the river are not made here (landing_stages.py)
NEAR_END = 9.0                                                     # nothing passes under a bridge this close to where it stands on the ground: such crossings of the map are drawn too coarsely
TINT = {"arpad_bridge": "white"}                                   # railings of the ramps that a landmark model leaves to the city: as those of the model beside them
FREE_ENDS = {"w1381167466", "w1381167467"}                         # ends that the map calls ground but that lie on a roof: car ramp of WestEnd




def resampled(line):
    """-> points at most STEP apart with all corners kept, distance along the line"""
    s = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))))
    at = np.unique(np.concatenate([s] + [np.linspace(a, b, int(np.ceil((b - a) / STEP)) + 1) for a, b in zip(s[:-1], s[1:]) if b - a > STEP]))
    return np.column_stack([np.interp(at, s, line[:, 0]), np.interp(at, s, line[:, 1])]), at


def together(a, b, near, joined):
    """Two ways that part run on one surface until there is room between them; two that only pass each other (a ramp that begins on the ground beside a flyover) do not.
    a, b: pairs of points of different ways, a < b; near: do their surfaces touch?; joined: are both points one node?  -> True for the pairs that lead back to such a node through touching neighbours."""
    a, b, n = a.astype(np.int64), b.astype(np.int64), int(max(b.max(initial=0), 0)) + 2
    key = a * n + b
    order = np.argsort(key)
    reached = joined.copy()
    while True:
        on = np.zeros(len(a), bool)
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            want = (a + i) * n + b + j
            at = np.minimum(np.searchsorted(key, want, sorter=order), len(key) - 1)
            hit = key[order[at]] == want
            on |= hit & reached[order[at]]
        new = reached | on & near
        if (new == reached).all():
            return reached
        reached = new


def pulled(I, J, C, lo, hard, gr):
    """Heights of the nodes of strings with the stiffness C between the nodes I and J, pulled tight over the supports lo, then rounded.  hard: nodes that lie exactly at lo; gr: the ground."""
    m = len(lo)
    K = sparse.coo_matrix((np.concatenate([C, C, -C, -C]), (np.concatenate([I, J, I, J]), np.concatenate([I, J, J, I]))), (m, m)).tocsr()
    if not hard.any():                                             # it touches the ground nowhere on the map: hold it weakly at the height of a storey
        K = K + sparse.identity(m) * 1e-4
        rhs = np.full(m, 1e-4) * (gr + 5.0)
    else:
        K = K + sparse.identity(m) * 1e-7                          # for parts without any support
        rhs = 1e-7 * (gr + 5.0)

    def held(A, r, at, value):
        free = np.flatnonzero(~at)
        z = np.where(at, value, 0.0)
        if len(free):
            z[free] = spsolve(A[free][:, free].tocsc(), r[free] - A[free][:, np.flatnonzero(at)] @ z[at])
        return z

    on = hard.copy()                                               # nodes where the string rests on something
    for _ in range(60):
        z = held(K, rhs, on, lo)
        pull = K @ z - rhs                                         # positive: the support carries, negative: the string wants to lift off
        new = hard | (on & (pull > 0)) | (z < lo - 1e-4)
        if (new == on).all():
            break
        on = new
    M = sparse.diags(np.maximum(np.bincount(np.concatenate([I, J]), weights=np.concatenate([1 / np.maximum(C, 0.05)] * 2), minlength=m) / 2, 0.5))
    return held((M + ROUND ** 2 * 0.5 * K).tocsr(), M @ z, hard, lo)


def solve(deck, terrain):
    """Heights along the ways of a bridge: list of float [n, 3], one for each entry of deck["way"].  A way can have the altitudes of its two ends in "held" (None: free)."""
    ways = deck["way"]
    pts = [resampled(np.asarray(w["line"], float)) for w in ways]
    first = np.cumsum([0] + [len(p) for p, _ in pts])
    xy = np.vstack([p for p, _ in pts])
    n = len(xy)
    ground, level = terrain.height(xy[:, 0], xy[:, 1]), terrain.water_level(xy[:, 0], xy[:, 1])
    afloat = shapely.contains_xy(ground_slopes.shore()[0], xy[:, 0], xy[:, 1])
    wet = np.isfinite(terrain._sample(terrain.water, xy[:, 0], xy[:, 1])) | afloat                           # the grid of the water ends up to 8 m before the wall of the quay
    low = np.where(wet, level + 1.0, ground + 0.02)
    _, same = np.unique(np.round(xy / 0.02).astype(np.int64), axis=0, return_inverse=True)             # points in the same place are one node
    same = same.reshape(-1)
    m = same.max() + 1
    I, J, C = [], [], []
    fixed = np.full(m, np.nan)
    for k, w in enumerate(ways):
        a, z = first[k], first[k + 1]
        ln = np.maximum(np.diff(pts[k][1]), 0.05)
        I.append(np.arange(a, z - 1)); J.append(np.arange(a + 1, z)); C.append((0.02 if w["kind"] == "steps" else 1.0) / ln)
        ends = [e and str(w["id"]) not in FREE_ENDS for e in w["on_ground"]]
        gangway = False                                            # it leads to a landing stage in the river, and nothing passes below it
        for end, i, held in zip(ends, (a, z - 1), w.get("held", (None, None))):
            if held is not None:
                fixed[same[i]] = held
            elif afloat[i] and w["kind"] in ("foot", "steps", "cycle") and (end or (same == same[i]).sum() == 1):          # a path that goes on over the stage is "ground" on the map
                fixed[same[i]], gangway = level[i] + PONTOON, True
            elif end:
                fixed[same[i]] = ground[i]
        river = wet[a:z].any() and np.ptp(pts[k][1][wet[a:z]]) > 90
        for at, kind in w["below"]:
            if kind == "water" and (river or gangway) or ends[0] and at < NEAR_END or ends[1] and pts[k][1][-1] - at < NEAR_END:
                continue
            i = a + np.flatnonzero(np.abs(pts[k][1] - at) < 3.0)
            i = i if len(i) else [a + int(np.argmin(np.abs(pts[k][1] - at)))]
            base = np.where(np.isfinite(level[i]), level[i], ground[i]) if kind == "water" else ground[i]
            low[i] = np.maximum(low[i], base + ground_decks.CLEARANCE.get(kind, 3.0) + DEPTH)
        if river:                                                  # ships pass under the middle of the river, not at its shores
            s = pts[k][1]
            on = np.flatnonzero(wet[a:z])
            mid = on[(s[on] > s[on[0]] + 45) & (s[on] < s[on[-1]] - 45)]
            low[a + mid] = np.maximum(low[a + mid], level[a + mid] + RIVER + DEPTH)
    lo, gr = np.full(m, -np.inf), np.full(m, np.inf)
    np.maximum.at(lo, same, low)
    np.minimum.at(gr, same, ground)
    hard = np.isfinite(fixed)
    lo[hard] = fixed[hard]
    I, J, C = same[np.concatenate(I)], same[np.concatenate(J)], np.concatenate(C)
    p = shapely.points(xy)
    a, b = shapely.STRtree(p).query(p, predicate="dwithin", distance=BESIDE)
    way = np.repeat(np.arange(len(ways)), np.diff(first))
    layer, steps, half = (np.array([f(w) for w in ways])[way] for f in (lambda w: w["layer"], lambda w: w["kind"] == "steps", lambda w: w["half"]))
    q = (a < b) & (way[a] != way[b]) & (layer[a] == layer[b]) & ~steps[a] & ~steps[b]
    a, b = a[q], b[q]
    if len(a):
        alone, far = pulled(I, J, C, lo, hard, gr), np.hypot(*(xy[a] - xy[b]).T)
        q = (np.abs(alone[same[a]] - alone[same[b]]) < LEVEL) | together(a, b, far < half[a] + half[b], same[a] == same[b])
        I, J, C = np.concatenate([I, same[a[q]]]), np.concatenate([J, same[b[q]]]), np.concatenate([C, 3.0 / (1 + far[q])])
    z = pulled(I, J, C, lo, hard, gr)
    z = np.maximum(z[same], np.where(wet, -np.inf, ground + 0.02))                                          # the rounding cuts through the edge of a quay
    return [np.column_stack([xy[first[k]:first[k + 1]], z[first[k]:first[k + 1]]]) for k in range(len(ways))]


def model_lines():
    """Deck lines of all landmark models: [(name, float [n, 3] east, north, altitude)]"""
    out = []
    for f in sorted((P.common.DATA / "landmarks").glob("*.json")):
        if f.stem != "index":
            out += [(f.stem, np.array(line, float)) for line in json.loads(f.read_text()).get("deck", [])]
    return out


def crossed(p, x, others):
    """Does the piece from p to x pass near a line of `others` at another height?  height() would mix the two and put a step into the road above or below."""
    t = np.linspace(0, 1, 8)[:, None]
    way = p + (x - p) * t
    for l in others:
        g = shapely.LineString(l[:, :2])
        q = shapely.points(way[:, :2])
        near = shapely.distance(g, q) < CROSSED
        if near.any() and (np.abs(height([l], *way[near, :2].T) - way[near, 2]) > OTHER).any():
            return True
    return False


def extended(line, ends, others=()):
    """The line, continued by BEYOND at its ends on the ground.  others: the other lines of the bridge."""
    a = [line]
    for k, open_ in enumerate(ends):
        if open_ and len(line) > 1:
            p, q = (line[0], line[1]) if k == 0 else (line[-1], line[-2])
            d = p - q
            x = p + d / max(np.hypot(*d[:2]), 1e-6) * BEYOND
            if crossed(p, x, others):
                continue
            a = [x[None], *a] if k == 0 else [*a, x[None]]
    return np.concatenate(a)


def height(lines, e, n):
    """Altitude at points beside the lines: mean of the lines weighted by nearness."""
    e, n = np.asarray(e, float).ravel(), np.asarray(n, float).ravel()
    num, den = np.zeros(len(e)), np.zeros(len(e))
    for c in lines:
        best, z = np.full(len(e), np.inf), np.zeros(len(e))
        for p, q in zip(c[:-1], c[1:]):
            d = q[:2] - p[:2]
            t = np.clip(((e - p[0]) * d[0] + (n - p[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
            r = (e - p[0] - t * d[0]) ** 2 + (n - p[1] - t * d[1]) ** 2
            m = r < best
            best[m], z[m] = r[m], (p[2] + t * (q[2] - p[2]))[m]
        w = 1 / (best + 0.3) ** 2
        num += w * z
        den += w
    return num / den


def left_to_city():
    """Landmark model -> ids of the ways of its bridge whose floor and body it leaves to the city (leaves= of kit.export)"""
    return {f.stem: set(json.loads(f.read_text()).get("leaves", [])) for f in (P.common.DATA / "landmarks").glob("*.json") if f.stem != "index"}


def settled(line, end, other):
    """The line with the height of its end kept level under the surface of the way that it joins there (half width `other`); it makes good for that over the next metres.  Where stairs leave
    a bridge the first step lies at the edge of the bridge, not in its middle."""
    a = line if end == 0 else line[::-1]
    s = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(a[:, :2], axis=0).T))))
    other = min(other, s[-1] / 4)
    reach = min(max(3 * other, 6.0), s[-1])
    t = np.unique(np.concatenate([s, [other, reach]]))
    at = np.where(t < other, 0.0, np.where(t < reach, (t - other) * reach / (reach - other), t))
    out = np.column_stack([np.interp(t, s, a[:, 0]), np.interp(t, s, a[:, 1]), np.interp(at, s, a[:, 2])])
    return out if end == 0 else out[::-1]


def joints(way, others):
    """For both ends of a way: half width of the widest of the other ways that has a point there, or None"""
    out = []
    for p in (way["line"][0], way["line"][-1]):
        half = [w["half"] for w in others if np.hypot(*(np.asarray(w["line"], float)[:, :2] - np.asarray(p, float)[:2]).T).min() < 0.05]
        out.append(max(half, default=None))
    return out


def parts(d, terrain, lines, left):
    """The parts of a bridge (storeys.py) with their heights: [(bridge, lines, is it the part of the model?)].  lines: those of the landmark model or []; left: ids of the ways that it leaves to
    the city."""
    ways = d["way"]
    if lines:
        lines = [extended(l, (True, True)) for l in lines]         # as in the scripts of the models
        city = [i for i, w in enumerate(ways) if w["id"] in left]
        if not city:
            return [({**d}, lines, True)]
        own = [i for i in range(len(ways)) if i not in city]
        at = lambda p: float(height(lines, [p[0]], [p[1]])[0])
        z = [np.column_stack([l[:, :2], height(lines, l[:, 0], l[:, 1])]) for l in (np.asarray(w["line"], float) for w in ways)]
        held = [{**ways[i], "held": [at(p) if j else None for p, j in zip((ways[i]["line"][0], ways[i]["line"][-1]), joints(ways[i], [ways[k] for k in own]))]} for i in city]
        for i, a in zip(city, solve({"way": held}, terrain)):
            z[i] = a
        groups = [own] + [[city[i] for i in g] for g in storeys.groups([ways[i] for i in city], [z[i] for i in city])]
    else:
        z = solve(d, terrain)
        groups = storeys.groups(ways, z)
    if not all(np.isfinite(a).all() for a in z):
        raise ValueError(f"bridge {d['name']} {ways[0]['id']}: no heights")
    out = []
    for k, (part, g) in enumerate(zip([d] if len(groups) == 1 else storeys.divided(d, groups, z, 0 if lines else None), groups)):
        if lines and k == 0:
            out.append((part, lines, True))
            continue
        strings, ends = [], []
        for i in g:
            a, side = z[i], joints(ways[i], [ways[j] for h in groups if h is not g for j in h])
            for end, half in enumerate(side):
                a = a if half is None else settled(a, end, half)
            strings.append(a)
            ends.append([on or half is not None for on, half in zip(ways[i]["on_ground"], side)])
        out.append((part, [extended(a, e, strings[:n] + strings[n + 1:]) for n, (a, e) in enumerate(zip(strings, ends))], False))
    return out


def modelled(decks, cuts):
    """True for the bridges of the map that a landmark model has instead of them: over the great stairs of the Fisherman's Bastion ran a paved ramp with railings."""
    whole = shapely.union_all(cuts)
    return np.array([shapely.intersection(d["outline"], whole).area > MODELLED * d["outline"].area for d in decks], bool)


def main():
    terrain = P.Terrain()
    decks = ground_decks.load()["deck"]
    models, left = model_lines(), left_to_city()
    used, out = set(), []
    gone, gangways = modelled(decks, P.landmark_ground("cut")), landing_stages.footbridges()
    afloat = np.array([any(w["id"] in gangways for w in d["way"]) for d in decks])
    for k in np.flatnonzero(~gone & ~afloat):
        d = decks[k]
        lines, own = [], None
        for name, l in models:
            g = shapely.linestrings(l[:, :2])
            inside = shapely.length(shapely.intersection(g, shapely.buffer(d["outline"], 3.0)))
            if inside > 0.5 * max(shapely.length(shapely.LineString(w["line"])) for w in d["way"]):
                lines.append(l)
                own = name
                used.add(name)
        for part, l, model in parts(d, terrain, lines, left.get(own, ())):
            if own and not model:
                part["railing"] = [{**x, "tint": TINT[own]} for x in part["railing"]]
            half = max(w["half"] for w in part["way"])
            out.append({"of": int(k), "id": d["way"][0]["id"], "name": d["name"], "own": own if model else None, **{x: part[x] for x in ("outline", "poly", "attr", "way", "railing")}, "lines": l,
                        "thick": 0.5 if half < 2.6 else 0.9 if half < 6 else 1.2, "layer": 0})
    for name in {n for n, _ in models} - used:
        raise ValueError(f"the deck line of {name} lies on no bridge of the map")
    tree = shapely.STRtree([d["outline"] for d in out])
    a, b = tree.query([d["outline"] for d in out], predicate="dwithin", distance=APART)
    near = [[] for _ in out]
    for i, j in zip(a, b):
        near[i].append(j)
    for i in sorted(range(len(out)), key=lambda i: -out[i]["outline"].area):       # the biggest first
        taken = {out[j]["layer"] for j in near[i] if j != i}
        out[i]["layer"] = next(l for l in range(1, 99) if l not in taken)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump(out, f, protocol=5)
    top = [height(d["lines"], *shapely.get_coordinates(shapely.point_on_surface(d["outline"]))[0]) for d in out]
    print(f"{len(out)} decks of {len(set(d['of'] for d in out))} bridges, {gone.sum()} left to the landmark model that they lie in, {afloat.sum()} are gangways, {sum(d['own'] is not None for d in out)} with a model, {max(d['layer'] for d in out)} layers, altitudes {min(top)[0]:.1f} to {max(top)[0]:.1f} m")


def load():
    with open(OUT, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    main()
