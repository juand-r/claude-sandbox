"""Things that belong to traffic: crossings, traffic lights, signs, stops with their shelters.

Hungary drives on the right: lights and signs stand behind the right-hand kerb and face the drivers that come towards
them. `dir` is the direction a face looks to, in radians, counter-clockwise from east.
"""
import collections
import pickle
import sys
import time

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import objects_kerbs as K
import objects_osm as O
import objects_streets as T
import objects_trees

OUT = O.CACHE / "traffic.pkl"

SIGNAL_KINDS = {"vehicle": 0, "vehicle_arm": 1, "pedestrian": 2, "tram": 3}
CROSSING_KINDS = {"zebra": 0, "unmarked": 1, "tram_track": 2}
SIGN_KINDS = {"stop": 0, "give_way": 1, "crossing": 2, "one_way": 3, "no_entry": 4, "zone_30": 5, "living_street": 6,
              "city_limit": 7, "parking": 8}
STOP_KINDS = {"bus": 0, "trolleybus": 1, "tram": 2, "hev": 3, "rail": 4}
SHELTER_KINDS = {"glass": 0, "platform": 1, "old": 2}

SIGNAL = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("arm", "f4"), ("junction", "i4"), ("phase", "u1"),
                   ("source", "u1"), ("deck", "u1")])
CROSSING = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("length", "f4"), ("width", "f4"), ("kind", "u1"),
                     ("signals", "u1"), ("island", "u1"), ("road", "f4"), ("a", "f4", 2), ("b", "f4", 2), ("source", "u1")])
SIGN = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("value", "u1"), ("source", "u1"), ("deck", "u1")])
STOP = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("shelter", "u1"), ("name", "O"), ("source", "u1"),
                 ("deck", "u1")])
SHELTER = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("length", "f4"), ("width", "f4"), ("kind", "u1"),
                    ("source", "u1"), ("deck", "u1")])

PARKING_SIGN = (9.0, 35.0)   # metres behind the junction; shorter streets get none
POST_OFFSET = 0.6         # metres from the kerb to a post
ACROSS = 18.0             # widest half carriageway looked at
KERB_SLACK = 3.5          # metres by which the kerb may be farther away than the tags say
STEPS_BACK = (0.0, 2.0, 4.0, 6.0, 9.0, 12.0)
STOP_LINE = 2.0           # metres between a crossing and the stop line
JUNCTION_LINK = 34.0      # lights nearer than this belong to one junction
SAME_FACE = np.radians(40)
CROSS_WIDTH = {"primary": 5.0, "secondary": 4.5, "tertiary": 4.0}
MARKED = ("uncontrolled", "marked", "zebra", "traffic_signals", "controlled")


def angle(v):
    return float(np.arctan2(v[1], v[0]))


def right_of(u):
    return np.array([u[1], -u[0]])


def angle_between(a, b):
    return abs((a - b + np.pi) % (2 * np.pi) - np.pi)


class Network:
    """Car ways with their nodes: which ways pass through a node and in which direction."""

    def __init__(self, layers):
        self.layers = layers
        self.ways = [w for w in O.load("lines") if T.road_class(w[3]) in T.CAR_CLASSES and not T.is_underground(w[3])
                     and w[3].get("area") != "yes"]
        self.at = collections.defaultdict(list)
        for i, (_, _, ids, _) in enumerate(self.ways):
            for k, node in enumerate(ids):
                self.at[int(node)].append((i, k))
        self.walks = collections.defaultdict(list)
        self.foot = [w for w in O.load("lines") if w[3].get("highway") in ("footway", "path", "cycleway", "pedestrian", "steps")]
        for i, (_, _, ids, _) in enumerate(self.foot):
            for k, node in enumerate(ids):
                self.walks[int(node)].append((i, k))

    @staticmethod
    def tangent(p, k):
        a, b = p[max(k - 1, 0)], p[min(k + 1, len(p) - 1)]
        d = b - a
        return d / max(np.hypot(*d), 1e-9)

    def arms(self, node):
        """Stretches of road that leave a node: (way, vertex, step +1 or -1, outward direction). Service roads count last."""
        out = []
        for i, k in self.at[int(node)]:
            p = self.ways[i][1]
            for step in (1, -1):
                if 0 <= k + step < len(p):
                    d = p[k + step] - p[k]
                    out.append((i, k, step, d / max(np.hypot(*d), 1e-9)))
        return out

    def is_junction(self, node):
        big = [a for a in self.arms(node) if T.road_class(self.ways[a[0]][3]) != "service"]
        return len(big) >= 3

    def walk_from(self, i, k, step, distance):
        """Point and direction (away from the start) `distance` metres along way i from vertex k."""
        p = self.ways[i][1]
        left = distance
        while 0 <= k + step < len(p):
            d = p[k + step] - p[k]
            ln = np.hypot(*d)
            if ln >= left:
                return p[k] + d / max(ln, 1e-9) * left, d / max(ln, 1e-9)
            left -= ln
            k += step
        d = p[k] - p[k - step]
        return p[k].copy(), d / max(np.hypot(*d), 1e-9)

    def flows(self, i):
        """Directions of traffic along the way: (forward, backward)."""
        t = self.ways[i][3]
        if t.get("oneway") == "-1":
            return False, True
        return True, not K.is_oneway(t)


def beside(layers, points, directions, half, offset=POST_OFFSET):
    """Places behind the right-hand kerb for drivers who go in the given directions, distance to that kerb, and a mask.

    half: expected half width of the carriageway. In the open space of a junction there is no kerb at that distance:
    then the place is looked for a few metres before the junction.
    """
    p, u = np.array(points, float).reshape(-1, 2), np.asarray(directions, float).reshape(-1, 2)
    half = np.broadcast_to(np.asarray(half, float), len(p))
    r = np.column_stack([u[:, 1], -u[:, 0]])
    spot, dist, ok = p.copy(), np.full(len(p), np.inf), np.zeros(len(p), bool)
    for back in STEPS_BACK:
        todo = np.flatnonzero(~ok)
        q = p[todo] - u[todo] * back
        d = K.rays(layers["road"], q, r[todo], ACROSS)
        good = (d < half[todo] + KERB_SLACK) & layers["road"].inside(q)
        k = todo[good]
        spot[k], dist[k], ok[k] = q[good] + r[k] * (d[good] + offset)[:, None], d[good], True
    return spot, dist, ok


def settle_posts(layers, xy):
    """Moves posts clear of houses, roads and tracks by at most 3 m."""
    spot, ok = T.settle(layers, xy, {"road": 0.35, "track": 0.45, "house": 0.25, "water": 0.3}, reach=5.0)
    return spot, ok & (np.hypot(*(spot - np.asarray(xy, float).reshape(-1, 2)).T) < 3.0)


# ------------------------------------------------------------------ crossings


def crossings(net):
    layers = net.layers
    rows, nodes = [], []
    p0, v0, meta = [], [], []
    for node, e, n, t in O.load("points"):
        if t.get("highway") != "crossing" and t.get("railway") not in ("tram_crossing", "crossing"):
            continue
        point = np.array([e, n])
        cars = [(i, k) for i, k in net.at[node]]
        foot = [net.tangent(net.foot[i][1], k) for i, k in net.walks[node]]
        if cars:
            i, k = min(cars, key=lambda a: T.CAR_CLASSES.index(T.road_class(net.ways[a[0]][3])))
            u = net.tangent(net.ways[i][1], k)
            across = np.array([-u[1], u[0]])
            # The footway gives the exact direction, unless it runs along the road.
            foot = [v if v @ across > 0 else -v for v in foot]
            v = max(foot, key=lambda v: v @ across, default=across)
            if v @ across < 0.6:
                v = across
            meta.append((node, t, i, u))
        elif t.get("railway") == "tram_crossing" and foot:
            v = foot[0]
            meta.append((node, t, -1, None))
        else:
            continue
        p0.append(point)
        v0.append(v)
    p0, v0 = np.array(p0), np.array(v0)
    on_road = layers["road"].inside(p0)
    da, db = K.rays(layers["road"], p0, -v0, ACROSS + 6), K.rays(layers["road"], p0, v0, ACROSS + 6)
    for (node, t, i, u), p, v, a, b, road in zip(meta, p0, v0, da, db, on_road):
        kind_tag, marks = t.get("crossing", ""), t.get("crossing:markings", "")
        lights = kind_tag.startswith("traffic_signals") or t.get("crossing:signals") == "yes" or kind_tag == "controlled"
        if i < 0:
            a, b, kind, width, axis = 1.7, 1.7, CROSSING_KINDS["tram_track"], 3.0, np.nan
        else:
            if not road or not np.isfinite(a) or not np.isfinite(b):
                half = T.kerb_width(net.ways[i][3]) / 2
                a, b = min(a, half), min(b, half)
            marked = marks not in ("no", "surface") and (marks != "" or kind_tag in MARKED)
            kind = CROSSING_KINDS["zebra" if marked else "unmarked"]
            width = CROSS_WIDTH.get(T.road_class(net.ways[i][3]), 3.0)
            axis = angle(u)
        pa, pb = p - v * a, p + v * b
        rows.append((*((pa + pb) / 2), angle(v), a + b, width, kind, lights, t.get("crossing:island") == "yes", axis, pa, pb, 0))
        nodes.append(node)
    out = np.array(rows, CROSSING)
    inside = shapely.contains_xy(O.playable(), out["e"], out["n"])
    return out[inside], np.array(nodes)[inside], {int(k): (int(i), u) for (k, _, i, u) in meta}


# ------------------------------------------------------------------ traffic lights


def signals(net, cross, cross_nodes, cross_way):
    """Lights for drivers and for walkers, with the junction they belong to and one of two phases."""
    layers = net.layers
    want = []      # (point on the approach, direction of travel, source)
    tram_only = 0
    crossing_at = {int(n): cross[i] for i, n in enumerate(cross_nodes)}
    for node, e, n, t in O.load("points"):
        if t.get("highway") != "traffic_signals":
            continue
        where = net.at.get(node)
        if not where:
            tram_only += 1
            continue
        point = np.array([e, n])
        turn = t.get("traffic_signals:direction", t.get("direction"))
        if turn in ("forward", "backward", "both"):
            i, k = where[0]
            u = net.tangent(net.ways[i][1], k)
            if turn != "backward":
                want.append((point, u, i, 0))
            if turn != "forward":
                want.append((point, -u, i, 0))
            continue
        # The light is mapped in the middle of the junction: put one at the mouth of every arm that leads here.
        arms = net.arms(node)
        for i, k, step, out in arms:
            forward, backward = net.flows(i)
            if not (backward if step == 1 else forward) or T.road_class(net.ways[i][3]) == "service":
                continue  # no traffic towards the node on this arm
            others = [T.kerb_width(net.ways[a[0]][3]) / 2 for a in arms if abs(a[3] @ out) < 0.7]
            back = max(others, default=1.0) + 3.0
            ids = net.ways[i][2]
            c = k + step
            run = 0.0
            while 0 <= c < len(ids) and run < 26:
                run += np.hypot(*(net.ways[i][1][c] - net.ways[i][1][c - step]))
                if int(ids[c]) in crossing_at:
                    back = run + STOP_LINE + float(crossing_at[int(ids[c])]["width"]) / 2
                    break
                c += step
            p, d = net.walk_from(i, k, step, back)
            want.append((p, -d, i, 1))
    # Signalled crossings away from a junction need lights for the drivers too.
    for row, node in zip(cross, cross_nodes):
        if not row["signals"] or cross_way[int(node)][0] < 0:
            continue
        i, u = cross_way[int(node)]
        forward, backward = net.flows(i)
        p = np.array([row["e"], row["n"]])
        k = next(k for w, k in net.at[int(node)] if w == i)
        middle = net.ways[i][1][k]
        for go, d in ((forward, u), (backward, -u)):
            if go:
                want.append((middle - d * (STOP_LINE + row["width"] / 2), d, i, 2))
    p = np.array([w[0] for w in want])
    u = np.array([w[1] for w in want])
    source = np.array([w[3] for w in want])
    half = np.array([T.kerb_width(net.ways[w[2]][3]) / 2 for w in want])
    spot, reach, ok = beside(layers, p, u, half)
    face = np.arctan2(-u[:, 1], -u[:, 0])
    # One light for each approach: mapped ones first, then arms of junctions, then crossings.
    tree = cKDTree(p)
    keep = np.zeros(len(p), bool)
    radius = {0: 6.0, 1: 22.0, 2: 32.0}
    for i in np.argsort(source, kind="stable"):
        if not ok[i]:
            continue
        near = [j for j in tree.query_ball_point(p[i], radius[int(source[i])]) if keep[j]]
        keep[i] = not any(angle_between(face[j], face[i]) < SAME_FACE for j in near)
    p, u, source, spot, reach, face = (v[keep] for v in (p, u, source, spot, reach, face))
    spot, free = settle_posts(layers, spot)
    p, u, source, spot, reach, face = (v[free] for v in (p, u, source, spot, reach, face))
    way = np.array([w[2] for w in want])[keep][free]
    rows = []
    for q, d, i, f, s in zip(spot, reach, way, face, source):
        t = net.ways[i][3]
        lanes = T.number(t.get("lanes:forward", t.get("lanes")), 1) if not K.is_oneway(t) else T.number(t.get("lanes"), 1)
        wide = (lanes >= 2 and K.is_oneway(t)) or lanes >= 3 or T.road_class(t) in ("primary", "trunk")
        arm = float(np.clip(0.62 * d, 2.5, 6.5)) if wide else 0.0
        rows.append((*q, f, SIGNAL_KINDS["vehicle_arm" if wide else "vehicle"], arm, 0, 0, min(int(s), 1), int(T.on_deck(t))))
    axis = [f for f in face]
    # Walkers: one light at each end of the crossing, looking across the road, beside the stripes.
    ends, looks, axes = [], [], []
    for row, node in zip(cross, cross_nodes):
        if not row["signals"] or cross_way[int(node)][0] < 0:
            continue
        a, b = np.array(row["a"], float), np.array(row["b"], float)
        v = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        aside = right_of(v) * (row["width"] / 2 + 0.3)
        ends += [a - v * POST_OFFSET - aside, b + v * POST_OFFSET + aside]
        looks += [angle(v), angle(-v)]
        axes += [float(row["road"])] * 2
    ends, free = settle_posts(layers, np.array(ends))
    apart = K.Spread(5.0)
    for q, f, x, good in zip(ends, looks, axes, free):
        if good and apart.offer(*q, 0.7):
            rows.append((*q, f, SIGNAL_KINDS["pedestrian"], 0, 0, 0, 0, 0))
            axis.append(x + np.pi / 2)  # walkers go when this road waits
    out = np.array(rows, SIGNAL)
    axis = np.array(axis)
    # Lights that stand close together form a junction; its busiest axis is phase 0.
    xy = np.column_stack([out["e"], out["n"]])
    pairs = cKDTree(xy).query_pairs(JUNCTION_LINK, output_type="ndarray")
    link = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(xy),) * 2)
    count, label = connected_components(link, directed=False)
    out["junction"] = label
    for j in range(count):
        m = np.flatnonzero(label == j)
        cars = m[out["kind"][m] != SIGNAL_KINDS["pedestrian"]]
        ref = m if len(cars) == 0 else cars
        z = np.exp(2j * axis[ref])
        lead = np.angle(z[np.argmax([(np.abs(np.angle(z * np.conj(w))) < 0.9).sum() for w in z])]) / 2
        off = np.abs((axis[m] - lead + np.pi / 2) % np.pi - np.pi / 2)
        out["phase"][m] = off > np.pi / 4
    inside = shapely.contains_xy(O.playable(), out["e"], out["n"])
    print(f"signals: {count} junctions, {tram_only} mapped lights that are not on a road (tram or path) left out")
    return out[inside]


# ------------------------------------------------------------------ signs


def signs(net, cross, cross_nodes, cross_way):
    layers = net.layers
    want = []  # (point, direction of travel of those who read it, kind, value, source, way)
    for node, e, n, t in O.load("points"):
        if t.get("highway") in ("stop", "give_way") and node in net.at:
            kind = SIGN_KINDS[t["highway"]]
            i, k = net.at[node][0]
            p = net.ways[i][1]
            u = net.tangent(p, k)
            turn = t.get("direction")
            if turn not in ("forward", "backward", "both"):
                ends = [abs(k - (len(p) - 1)), k]
                turn = "forward" if ends[0] < ends[1] else "backward"
            if turn != "backward":
                want.append((np.array([e, n]), u, kind, 0, 0, i))
            if turn != "forward":
                want.append((np.array([e, n]), -u, kind, 0, 0, i))
        elif t.get("traffic_sign") == "city_limit" and node in net.at:
            i, k = net.at[node][0]
            u = net.tangent(net.ways[i][1], k)
            want += [(np.array([e, n]), d, SIGN_KINDS["city_limit"], 0, 0, i) for d in (u, -u)]
    for row, node in zip(cross, cross_nodes):
        i, u = cross_way[int(node)]
        if i < 0 or row["kind"] != CROSSING_KINDS["zebra"] or row["signals"] or T.road_class(net.ways[i][3]) == "service":
            continue
        forward, backward = net.flows(i)
        k = next(k for w, k in net.at[int(node)] if w == i)
        middle = net.ways[i][1][k]
        for go, d in ((forward, u), (backward, -u)):
            if go:
                want.append((middle - d * (row["width"] / 2 + 0.6), d, SIGN_KINDS["crossing"], 0, 1, i))
    slow = ("residential", "living_street", "unclassified")
    for i, (_, p, ids, t) in enumerate(net.ways):
        cls = T.road_class(t)
        if cls not in slow + ("tertiary",):
            continue
        length = np.hypot(*np.diff(p, axis=0).T).sum()
        if length < 18:
            continue
        forward, backward = net.flows(i)
        speed = T.number(t.get("maxspeed"), 0)
        for k, step in ((0, 1), (len(p) - 1, -1)):
            node = int(ids[k])
            if not net.is_junction(node):
                continue
            others = [net.ways[a[0]][3] for a in net.arms(node) if a[0] != i]
            half = max([T.kerb_width(o) / 2 for o in others if T.road_class(o) != "service"], default=3.0)
            q, d = net.walk_from(i, k, step, min(half + 4.0, 0.45 * length))
            enters = forward if step == 1 else backward     # traffic goes into the street here
            if enters and not (forward and backward):
                want.append((q, d, SIGN_KINDS["one_way"], 0, 1, i))
            if not enters:
                want.append((q, d, SIGN_KINDS["no_entry"], 0, 1, i))
            faster = max([T.number(o.get("maxspeed"), 50) for o in others if T.road_class(o) != "service"], default=0)
            bigger = any(T.road_class(o) in ("primary", "secondary", "tertiary") for o in others)
            if enters and cls == "living_street" and any(T.road_class(o) not in ("living_street", "service") for o in others):
                want.append((q + d * 1.5, d, SIGN_KINDS["living_street"], 0, 1, i))
            elif enters and speed == 30 and cls in slow and faster >= 50 and bigger:
                want.append((q + d * 1.5, d, SIGN_KINDS["zone_30"], 30, 1, i))
            # Drivers have the pavement on their right: that is the left side of the way for those who go against it.
            side = "right" if step == 1 else "left"
            if enters and T.parking_side(t, side)[0] not in (None, "no") and length > PARKING_SIGN[1]:
                want.append((net.walk_from(i, k, step, half + PARKING_SIGN[0])[0], d, SIGN_KINDS["parking"], 0, 1, i))
    p, u = np.array([w[0] for w in want]), np.array([w[1] for w in want])
    half = np.array([T.kerb_width(net.ways[w[5]][3]) / 2 for w in want])
    spot, _, ok = beside(layers, p, u, half, 0.5)
    free = np.zeros(len(spot), bool)
    spot[ok], free[ok] = settle_posts(layers, spot[ok])
    rows, apart = [], K.Spread(6.0)
    for (_, d, kind, value, source, i), q, good in zip(want, spot, free):
        if good and apart.offer(*q, 1.1) and O.playable().contains(shapely.Point(q)):
            rows.append((*q, angle(-d), kind, value, source, int(T.on_deck(net.ways[i][3]))))
    return np.array(rows, SIGN)


# ------------------------------------------------------------------ stops and shelters


def stop_kind(t):
    if t.get("trolleybus") == "yes":
        return "trolleybus"
    if t.get("tram") == "yes" or t.get("railway") == "tram_stop":
        return "tram"
    if t.get("light_rail") == "yes":
        return "hev"
    if t.get("train") == "yes" or t.get("railway") in ("halt", "station", "stop"):
        return "rail"
    return "bus"


def shelter_box(g):
    """Middle, long axis, length and width of the smallest rectangle around a shelter."""
    c = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:4]
    s1, s2 = c[1] - c[0], c[2] - c[1]
    l1, l2 = np.hypot(*s1), np.hypot(*s2)
    long, ln, wd = (s1 / max(l1, 1e-6), l1, l2) if l1 >= l2 else (s2 / max(l2, 1e-6), l2, l1)
    return c.mean(0), long, ln, wd


def track_lines():
    lines = [p for _, p, _, t in O.load("lines") if t.get("railway") in ("tram", "light_rail", "rail", "narrow_gauge")
             and not T.is_underground(t)]
    return shapely.STRtree([shapely.LineString(p) for p in lines]), [shapely.LineString(p) for p in lines]


def towards_traffic(net, tracks, xy, prefer_track):
    """Unit vector from each point to the nearest carriageway or track."""
    layers = net.layers
    d_road, foot, _, _ = layers["road"].nearest(xy, 14.0)
    out = foot - xy
    out = np.where(np.isfinite(d_road)[:, None], out, 0)
    d_road = np.abs(d_road)
    index, lines = tracks
    i, j = index.query_nearest(shapely.points(xy), max_distance=12.0, all_matches=False)
    for a, b in zip(i, j):
        q = lines[b].interpolate(lines[b].project(shapely.Point(xy[a])))
        v = np.array([q.x, q.y]) - xy[a]
        if prefer_track[a] or np.hypot(*v) - 1.4 < d_road[a]:
            out[a] = v
    ln = np.hypot(*out.T)
    out[ln < 1e-6] = (1, 0)
    return out / np.maximum(ln, 1e-6)[:, None]


def stops(net, decks):
    layers = net.layers
    tracks = track_lines()
    posts, seen = [], K.Spread(20.0)
    for _, e, n, t in O.load("points"):
        if t.get("highway") == "bus_stop" or (t.get("public_transport") == "platform" and t.get("railway") not in ("station", "halt")):
            posts.append((e, n, stop_kind(t), t.get("name", ""), t.get("shelter") == "yes", None))
    for g, t in [(g, t) for _, g, t in O.load("areas")] + [(shapely.LineString(p), t) for _, p, _, t in O.load("lines")]:
        if t.get("public_transport") == "platform" and t.get("subway") != "yes" and t.get("train") != "yes":
            c = g.interpolate(0.5, normalized=True) if g.geom_type == "LineString" else g.representative_point()
            posts.append((c.x, c.y, stop_kind(t), t.get("name", ""), t.get("shelter") == "yes", g))
    xy = np.array([(p[0], p[1]) for p in posts])
    kind = np.array([STOP_KINDS[p[2]] for p in posts])
    # Bus stops stand behind the right-hand kerb; a stop that is drawn on the carriageway goes to the nearer side.
    place, ok = T.settle(layers, xy, {"road": 0.6, "track": 0.6, "house": 0.4, "water": 0.3}, reach=7.0)
    ok &= np.hypot(*(place - xy).T) < 7.0
    look = towards_traffic(net, tracks, place, kind >= STOP_KINDS["tram"])
    rows, need = [], []
    decked = decks.inside(place)
    order = np.argsort([p[5] is None for p in posts], kind="stable")  # platforms with an outline first
    for i in order:
        e, n, _, name, shelter, g = posts[i]
        if not ok[i] or not O.playable().contains(shapely.Point(place[i])) or not seen.offer(*place[i], 9.0):
            continue
        # Traffic passes with its right-hand side at the stop: it goes to the left of the look towards the road.
        travel = np.array([-look[i][1], look[i][0]])
        rows.append((*place[i], angle(-travel), kind[i], shelter, name, 0, int(decked[i])))
        if shelter:
            need.append((place[i], look[i], kind[i], g))
    stop = np.array(rows, STOP)

    boxes = []
    for _, g, t in O.load("areas"):
        if t.get("amenity") == "shelter" and t.get("shelter_type") == "public_transport" and g.area < 120:
            c, along, ln, wd = shelter_box(g)
            boxes.append((c, along, max(ln, 2.0), float(np.clip(wd, 1.0, 5.0)), 0))
    outline = len(boxes)
    points = np.array([(e, n) for _, e, n, t in O.load("points") if t.get("amenity") == "shelter"
                       and t.get("shelter_type") == "public_transport"])
    for q in points:
        boxes.append((q, None, 4.0, 1.5, 0))
    known = cKDTree(np.array([b[0] for b in boxes]))
    for q, look_q, k, g in need:
        if known.query(q)[0] > 20:
            if g is not None and g.geom_type != "LineString" and k >= STOP_KINDS["tram"]:
                c, along, ln, wd = shelter_box(g)
                boxes.append((c, along, min(4.6, 0.6 * ln), float(np.clip(0.5 * wd, 1.0, 1.6)), 1))
            else:
                boxes.append((q - look_q * 1.5 + np.array([-look_q[1], look_q[0]]) * 3.2, None, 4.0, 1.5, 1))
    c = np.array([b[0] for b in boxes])
    tram = kind >= STOP_KINDS["tram"]                              # where a tram stops nearer than a bus, the open side looks to the track
    look = towards_traffic(net, tracks, c, cKDTree(place[tram]).query(c)[0] < cKDTree(place[~tram]).query(c)[0])
    rows, seen = [], K.Spread(10.0)
    decked = decks.inside(c)
    for i, (q, along, ln, wd, source) in enumerate(boxes):
        front = look[i]
        if along is not None:  # the open side is the long side that looks to the road
            side = np.array([-along[1], along[0]])
            front = side if side @ look[i] > 0 else -side
        if seen.offer(*q, 2.5) and O.playable().contains(shapely.Point(q)):
            rows.append((*q, angle(front), ln, wd, SHELTER_KINDS["glass"], source, int(decked[i])))
    shelter = np.array(rows, SHELTER)
    shelter = clear_boxes(layers, shelter)
    print(f"stops {len(stop)}, shelters {len(shelter)}: {outline} drawn with an outline, {len(points)} as points in the map")
    return stop, shelter


def clear_boxes(layers, box):
    """Moves shelters back from the road until their front edge is behind the kerb; drops those that stay in the way."""
    front = np.column_stack([np.cos(box["dir"]), np.sin(box["dir"])])
    xy = np.column_stack([box["e"], box["n"]]).astype(float)
    for _ in range(4):
        lip = xy + front * (box["width"] / 2 + 0.3)[:, None]
        d, *_ = layers["road"].nearest(lip, 6.0)
        push = np.where(np.isneginf(d), 6.0, np.where(d < 0, -d + 0.05, 0))
        xy -= front * push[:, None]
    good = ~layers["road"].inside(xy + front * (box["width"] / 2)[:, None]) & ~layers["road"].inside(xy) & ~layers["house"].inside(xy) \
        & ~layers["track"].inside(xy)
    box["e"], box["n"] = xy.T
    return box[good]


def build():
    t0 = time.time()
    layers, _ = T.load()
    net = Network(layers)
    import objects_lamps
    decks = objects_lamps.bridges(O.load("lines"))
    cross, nodes, way = crossings(net)
    print(f"{len(cross)} crossings, {time.time() - t0:.0f} s", flush=True)
    signal = signals(net, cross, nodes, way)
    print(f"{len(signal)} traffic lights:", {k: int((signal["kind"] == v).sum()) for k, v in SIGNAL_KINDS.items()}, flush=True)
    sign = signs(net, cross, nodes, way)
    with open(objects_trees.OUT, "rb") as f:
        tree = pickle.load(f)["tree"]
    trunks = cKDTree(np.column_stack([tree["e"], tree["n"]]))
    for a in (signal, sign):
        # A sign looks along the street, so it steps aside in the direction of its face.
        xy, moved = T.step_aside(layers, np.column_stack([a["e"], a["n"]]), a["dir"], trunks, 0.6)
        a["e"], a["n"] = xy.T
        print(f"{moved} posts stepped aside from a trunk")
    print(f"{len(sign)} signs:", {k: int((sign["kind"] == v).sum()) for k, v in SIGN_KINDS.items()}, flush=True)
    stop, shelter = stops(net, decks)
    with open(OUT, "wb") as f:
        pickle.dump({"crossing": cross, "signal": signal, "sign": sign, "stop": stop, "shelter": shelter}, f, protocol=5)
    print(f"traffic things done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
