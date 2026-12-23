"""Turns timetable patterns into exact lines to drive on, with every stop as a distance along the line.

Rails: the shape is matched to the smooth rail network, so a path is a list of network edges.
Streets: the shape is matched to the street network, then shifted into the lane of the bus and rounded at the corners.

All distances are for the FRONT of the vehicle. At the first stop the position of the REAR is given instead, because the
vehicle has just turned round there and vehicles of different length on one line stand with their rear at the same place.
"""
import sys
from collections import defaultdict

import numpy as np
import shapely

import transit_gtfs
import transit_net
import transit_osm
import transit_road
import transit_vehicles
from common import OUTER_MARGIN, core
from transit_base import (MODE_BUS, MODE_HEV, RAIL_MODES, arc_length, cached, drop_repeats, follow, point_at, project,
                          resample, simplify_max)
from transit_match import Matcher, shape_distance

N_BUS_DAY = 40          # the most important bus lines by day
N_BUS_NIGHT = 8         # and by night
ALWAYS = {"16A", "216"} # small buses of the Castle: few kilometres, but in the middle of the picture
CENTRE_WEIGHT = 2.0     # a kilometre at the Chain Bridge counts 1 + this many times as much as one far out
CENTRE_SCALE = 3000.0   # metres over which that weight falls off

TOL_RAIL = 0.04         # metres; how far the stored polyline may be from the smooth curve
TOL_ROAD = 0.08
AHEAD = 15.0            # metres of path beyond the last stop
STOP_WINDOW = 90.0      # metres; how far from its expected place along the path a stop is searched
POLE_TO_FRONT = 1.0     # metres; a driver stops with the front this far beyond the stop sign
PLATFORM_END = 0.5      # metres kept free at the front end of a platform
PLATFORM_REACH = 9.0    # metres; largest distance between a platform edge and its track
KERB_GAP = 2.4          # metres from the stop sign to the middle of a bus that stands at the kerb
MAX_BAY = 3.2           # metres; a bus leaves its lane to the right by at most this much to reach a stop
MAX_AWAY = 1.0          # metres; and to the left when the sign would stand in its way
MIN_BAY = 0.4           # metres; smaller differences are ignored
SIGN_TRUST = 20.0       # metres; the OSM sign with the same stop id is used when it is this near to the timetable's
BAY_RAMP = 18.0         # metres over which it does so
OFF_ROUTE = 1.0         # cost per metre on a track that the trains of this line do not use in this direction


def area():
    return core().buffer(OUTER_MARGIN)


def choose_lines(g):
    """Route ids to include, with their rank. All rail and trolleybus lines, and the most important bus lines."""
    region = area()
    shapely.prepare(region)
    middle = core()
    shapely.prepare(middle)
    km = defaultdict(float)
    for p in g["patterns"]:
        shape = resample(drop_repeats(g["shapes"][p["shape"]]), 50.0)
        inside = shapely.contains_xy(middle, shape[:, 0], shape[:, 1])
        weight = 1 + CENTRE_WEIGHT * np.exp(-np.hypot(shape[:, 0], shape[:, 1]) / CENTRE_SCALE)
        km[p["route"]] += float((weight * inside).sum()) * 0.05 * len(p["trips"])
    chosen = {}
    by_mode = defaultdict(list)
    for rid in sorted(km, key=lambda r: -km[r]):
        r = g["routes"][rid]
        key = (r["mode"], transit_gtfs.is_night(r))
        rank = len(by_mode[key])
        limit = {(MODE_BUS, False): N_BUS_DAY, (MODE_BUS, True): N_BUS_NIGHT}.get(key, 10 ** 6)
        if (rank < limit or r["ref"] in ALWAYS) and (km[rid] > 0 or r["mode"] in RAIL_MODES):
            by_mode[key].append(rid)
            chosen[rid] = dict(rank=rank, weighted_km=round(km[rid]), night=key[1])
    return chosen


def stop_signs(g, osm):
    """Timetable stop id -> position of the sign. OSM is a little more exact than the timetable, where it has the sign."""
    signs = {i: (s["e"], s["n"]) for i, s in g["stops"].items()}
    for node in osm["nodes"].values():
        if node["tags"].get("public_transport") == "platform":
            for ref in node["tags"].get("ref:bkk", "").split(";"):
                if ref in signs and np.hypot(node["xy"][0] - signs[ref][0], node["xy"][1] - signs[ref][1]) < SIGN_TRUST:
                    signs[ref] = node["xy"]
    return signs


def clean_shape(shape, stops):
    """The timetable shape visits every stop sign beside the road or track. Remove these side steps."""
    d = np.hypot(shape[:, None, 0] - stops[None, :, 0], shape[:, None, 1] - stops[None, :, 1]).min(1)
    out = drop_repeats(shape[d > 0.5], 0.05)
    if len(out) < 2:
        raise ValueError("nothing left of the shape")
    return out


def stop_distances(shape, dist, stops):
    """Distances of the stops along a shape, from the timetable. Where these are broken: from the positions of the stops.

    On five patterns of the H8 the timetable of December 2026 gives every stop but the first the full length of the line.
    """
    s = arc_length(shape)
    dist = np.array(dist, float)
    if (np.diff(dist) > 0).all():
        return dist * s[-1] / max(dist[-1], 1.0)
    q = np.linspace(0.0, s[-1], int(s[-1] / 10.0) + 2)
    p = point_at(shape, s, q)
    away = np.hypot(p[None, :, 0] - stops[:, None, 0], p[None, :, 1] - stops[:, None, 1])
    cost, choice = away[0], []
    for d in away[1:]:  # the stops keep their order, and the sum of their distances to the shape is as small as possible
        best = np.minimum.accumulate(cost)
        choice.append(np.maximum.accumulate(np.where(cost == best, np.arange(len(q)), 0)))
        cost = d + best
    at = [int(np.argmin(cost))]
    for c in reversed(choice):
        at.append(int(c[at[-1]]))
    return q[at[::-1]]


def cut_double_visit(shape, dist):
    """Some shapes circle the terminus twice. Keep the last round before the second stop: (shape, stop distances)."""
    s = arc_length(shape)
    early = np.flatnonzero(s < dist[1] - 1.0)
    again = [j for j in early if j > 2 and np.hypot(*(shape[j] - shape[1])) < 0.5]
    if again:
        j = again[-1]
        removed = s[j] - s[1]
        shape = np.concatenate((shape[:1], shape[j:]))
        dist = np.concatenate((dist[:1], dist[1:] - removed))
    return shape, dist


def clip(shape, s, region):
    """Longest part of a shape inside the region: (shape part, from, to) in metres along the shape; s = its arc length."""
    q = np.arange(0, s[-1], 20.0)
    inside = shapely.contains_xy(region, *point_at(shape, s, q).T)
    if inside.all():
        return shape, 0.0, s[-1]
    edge = np.flatnonzero(np.diff(np.concatenate(([0], inside.astype(int), [0]))))
    runs = [(b - a, a, b - 1) for a, b in zip(edge[::2], edge[1::2])]
    if not runs:
        return None, 0.0, 0.0
    _, a, b = max(runs)
    s0, s1 = q[a], (s[-1] if b == len(q) - 1 else q[b])  # a line that ends inside keeps its last stop
    if s1 - s0 < 500.0:
        return None, 0.0, 0.0
    mid = s[(s > s0) & (s < s1)]
    return point_at(shape, s, np.concatenate(([s0], mid, [s1]))), s0, s1


# ---------------------------------------------------------------- platforms

class Platforms:
    """OSM platforms, found by the timetable id of the stop or by nearness."""

    def __init__(self, osm):
        self.by_ref = defaultdict(list)
        self.items = [p for p in osm["platforms"] if len(p["xy"]) > 1]
        for p in self.items:
            for ref in p["tags"].get("ref:bkk", "").split(";"):
                if ref:
                    self.by_ref[ref].append(p)
        self.lines = [shapely.LineString(p["xy"]) for p in self.items]
        self.tree = shapely.STRtree(self.lines)

    def extent(self, stop_id, pole, xy, s, at):
        """(rear end, front end, side) of the platform along the path near distance `at`, or None. side: 1 left, -1 right."""
        found = self.by_ref.get(stop_id)
        if not found:
            near = self.tree.query(shapely.Point(pole), predicate="dwithin", distance=4.0)
            found = [self.items[i] for i in near]
        w0, w1 = max(0.0, at - 160.0), min(s[-1], at + 160.0)
        inner = s[(s > w0) & (s < w1)]
        part_s = np.concatenate(([w0], inner, [w1]))
        part = point_at(xy, s, part_s)
        best = None
        for p in found:
            along, off = project(part, part_s - w0, resample(p["xy"], 4.0))
            ok = np.abs(off) < PLATFORM_REACH
            if ok.sum() < 2:
                continue
            a, b = along[ok].min() + w0, along[ok].max() + w0
            if b - a < 12.0 or at < a - 25.0 or at > b + 25.0:
                continue
            if best is None or b - a > best[1] - best[0]:
                best = (a, b, 1 if np.median(off[ok]) > 0 else -1)
        return best


# ---------------------------------------------------------------- stops

def locate_stops(xy, s, poles, expected):
    """Distance along the path and sideways of each stop sign (left positive). expected: rough distances, increasing."""
    along, off = np.empty(len(poles)), np.empty(len(poles))
    low = 0.0
    for i, (p, e) in enumerate(zip(poles, expected)):
        best = None
        for window in (STOP_WINDOW, 3 * STOP_WINDOW):
            q = np.arange(max(low, e - window), min(s[-1], e + window) + 2.0, 2.0)
            q = q[q <= s[-1]]
            if not len(q):
                continue
            pts = point_at(xy, s, q)
            d = np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1])
            k = int(np.argmin(d + 0.03 * np.abs(q - e)))
            if d[k] < 20.0:
                a, b = max(low, q[k] - 4.0), min(s[-1], q[k] + 4.0)
                inner = s[(s > a) & (s < b)]
                ps = np.concatenate(([a], inner, [b]))
                x, o = project(point_at(xy, s, ps), ps - a, p)
                best = (x[0] + a, o[0])
                break
        if best is None:
            raise ValueError(f"stop {i} at ({p[0]:.0f}, {p[1]:.0f}) is not near the path")
        along[i], off[i] = best
        low = best[0]
    return along, off


def place_fronts(poles_s, extents, length, mode, end_s):
    """Where the front of the vehicle stands at each stop, and where the rear stands at the first stop."""
    front = np.empty(len(poles_s))
    for i, (p, ext) in enumerate(zip(poles_s, extents)):
        if mode == MODE_HEV:  # long trains stand in the middle of the platform
            f = (ext[0] + ext[1] + length) / 2 if ext else p + length / 2
            f = min(f, ext[1] - PLATFORM_END) if ext and ext[1] - ext[0] > length else f
        else:
            f = p + POLE_TO_FRONT
            if ext:
                f = min(max(f, ext[0] + length + PLATFORM_END), max(ext[1] - PLATFORM_END, p))
        front[i] = min(f, end_s)
    return front


# ---------------------------------------------------------------- paths

def _contained(short, long):
    """Index at which the list `short` occurs in `long`, or None."""
    n = len(short)
    for i in range(len(long) - n + 1):
        if long[i] == short[0] and long[i:i + n] == short:
            return i
    return None


def _ways_along(net, path):
    """[(from, to, OSM way)] in metres along a path of directed edges."""
    out, at = [], 0.0
    for e, f in path:
        spans = net["edges"][e]["spans"]
        length = spans[-1][2]
        for way, a, b, _ in (spans if f else spans[::-1]):
            out.append((at + (a if f else length - b), at + (b if f else length - a), int(way)))
        at += length
    return out


def _simple_edge(xy, tol):
    q = np.round(xy, 2)
    return q[simplify_max(q, tol)]


def _work(g, osm, chosen, rails):
    """What has to be matched: one dict for each pattern of the lines on rails, or of those on streets."""
    region = area()
    shapely.prepare(region)
    signs = stop_signs(g, osm)
    work, skipped = [], defaultdict(int)
    for p in g["patterns"]:
        r = g["routes"][p["route"]]
        if p["route"] not in chosen or (r["mode"] in RAIL_MODES) != rails:
            continue
        shape = drop_repeats(g["shapes"][p["shape"]])
        poles = np.array([(g["stops"][i]["e"], g["stops"][i]["n"]) for i in p["stops"]])
        shape, reached = cut_double_visit(shape, stop_distances(shape, p["dist"], poles))
        part, s0, s1 = clip(shape, arc_length(shape), region)
        if part is None or not ((reached >= s0 - 1.0) & (reached <= s1 + 1.0)).any():
            skipped[r["ref"], p["head"]] += len(p["trips"])  # outside, or it only touches the drawn area
            continue
        part = clean_shape(part, poles)
        if not rails:
            poles = np.array([signs[i] for i in p["stops"]])
        work.append(dict(pattern=p, route=r, shape=part, poles=poles, stop_dist=reached, clip=(s0, s1)))
    print(f"  trips not drawn because they stay outside: {dict(skipped)}")
    return work


def _rail_half(g, osm, chosen):
    paths, patterns, report = [], [], []
    _rail_paths(_work(g, osm, chosen, True), transit_vehicles.longest_by_line(), paths, patterns, report, Platforms(osm), osm)
    return dict(paths=paths, patterns=patterns, report=report)


def _road_half(g, osm, chosen, force):
    work = _work(g, osm, chosen, False)
    net = cached("road_net", lambda: transit_road.network([w["shape"] for w in work]), force)  # transit_runs.py needs it, too
    paths, patterns, report = [], [], []
    _road_paths(work, net, transit_vehicles.longest_by_line(), paths, patterns, report)
    return dict(paths=paths, patterns=patterns, report=report)


def build(force=False):
    """force: True for everything, "rail" or "road" for one half. The street half takes several minutes."""
    g = transit_gtfs.load()
    osm = transit_osm.rails()
    chosen = choose_lines(g)
    rail = cached("paths_rail", lambda: _rail_half(g, osm, chosen), force in (True, "rail"))
    streets = force in (True, "road")
    road = cached("paths_road", lambda: _road_half(g, osm, chosen, streets), streets)
    n_rail = len(rail["paths"])
    paths = rail["paths"] + road["paths"]
    patterns = rail["patterns"] + [dict(p, path=p["path"] + n_rail) for p in road["patterns"]]
    print(f"  {n_rail} rail paths, {len(paths) - n_rail} street paths, {len(patterns)} patterns")
    known = {**{i: w["tags"] for i, w in osm["ways"].items()}, **{i: w["tags"] for i, w in transit_osm.roads().items()}}
    way_tags = {way: known[way] if way > 0 else transit_road.MISSING_TAGS for pt in paths for _, _, way in pt["ways"]}
    return dict(paths=paths, patterns=patterns, chosen=chosen, report=rail["report"] + road["report"], way_tags=way_tags)


def direction_ways(osm, ref, shape):
    """OSM ways that a HEV line uses in the direction of the shape. The route relations of OSM exist for each direction."""
    out = set()
    for r in osm["routes"]:
        if r["tags"]["route"] != "light_rail" or r["tags"].get("ref") != ref:
            continue
        ways = [i for kind, i, role in r["members"] if kind == "w" and "platform" not in role and i in osm["ways"]]
        if len(ways) > 1:
            first, last = (osm["ways"][i]["xy"].mean(0) for i in (ways[0], ways[-1]))
            if (last - first) @ (shape[-1] - shape[0]) > 0:
                out.update(ways)
    if not out:
        raise ValueError(f"OSM has no route relation for {ref} in this direction")
    return out


def rail_matcher(net, route=None):
    """route: the ways of direction_ways. The timetable draws both directions of a HEV line on one of the two tracks, so the
    shape says little about the track (large sigma) and the route decides."""
    tags = [net["tags"][e["spans"][0][0]] for e in net["edges"]]
    first_sign = [e["spans"][0][3] for e in net["edges"]]

    def extra(i, f):
        """Discourage running against the usual direction and through depots."""
        want = tags[i].get("railway:preferred_direction")
        cost = 0.0
        if want in ("forward", "backward") and ((want == "forward") == (first_sign[i] > 0)) != f:
            cost += 1.0
        if tags[i].get("service") in ("yard", "spur"):
            cost += 0.3
        if route and not any(int(span[0]) in route for span in net["edges"][i]["spans"]):
            cost += OFF_ROUTE
        return cost

    return Matcher(net, lambda i, f: tags[i]["railway"] in ("tram", "light_rail", "rail"), radius=20.0 if route else 12.0,
                   sigma=5.0 if route else 1.0, beta=4.0, extra_cost=extra)


def _rail_paths(work, longest, paths, patterns, report, platforms, osm):
    net = transit_net.rail_network()
    m = rail_matcher(net)
    matchers = {}
    simple = {}
    cores = {}
    for w in work:
        w["matcher"] = m
        if w["route"]["mode"] == MODE_HEV:
            key = w["route"]["ref"], w["pattern"]["dir"]
            if key not in matchers:
                matchers[key] = rail_matcher(net, direction_ways(osm, key[0], w["shape"]))
            w["matcher"] = matchers[key]
        key = w["pattern"]["shape"], w["clip"], w["route"]["ref"], w["pattern"]["dir"]
        if key not in cores:
            cores[key] = w["matcher"].match(w["shape"])
        w["core"], w["a"], w["b"] = cores[key]
    order = sorted(work, key=lambda w: -sum(m.length[e] for e, _ in w["core"]))
    known = []
    for w in order:
        length = longest[(w["route"]["mode"], w["route"]["ref"])]
        need = length + 20.0
        hit = None
        for k in known:
            i = _contained(w["core"], paths[k]["edges"])
            if i is not None:
                before = sum(m.length[e] for e, _ in paths[k]["edges"][:i]) + w["a"]
                if before >= 0.9 * need or i == paths[k]["n_before"]:
                    hit = k
                    break
        if hit is None:
            full, _ = w["matcher"].extend(w["core"], need - w["a"], at_end=False)
            before = len(full) - len(w["core"])
            full, _ = w["matcher"].extend(full, AHEAD - (m.length[w["core"][-1][0]] - w["b"]), at_end=True)
            for e, _f in full:
                if e not in simple:
                    simple[e] = _simple_edge(net["edges"][e]["xy"], TOL_RAIL)
            xy = drop_repeats(np.concatenate([simple[e] if f else simple[e][::-1] for e, f in full]), 1e-4)
            hit = len(paths)
            paths.append(dict(kind="rail", edges=full, xy=xy, s=arc_length(xy), ways=_ways_along(net, full), n_before=before))
            known.append(hit)
        w["path"] = hit
    for w in work:
        pt = paths[w["path"]]
        raw = shape_distance(pt["xy"], w["shape"])
        lengths = np.array([arc_length(simple[e])[-1] for e, _ in pt["edges"]])
        i = _contained(w["core"], pt["edges"])
        start = lengths[:i].sum() + w["a"]
        end = lengths[:i + len(w["core"]) - 1].sum() + w["b"]
        _finish(w, pt, start, end, longest, patterns, platforms)
        report.append(dict(pattern=w["pattern"]["id"], ref=w["route"]["ref"], mode=w["route"]["mode"], dir=w["pattern"]["dir"],
                           length=float(end - start), gtfs_length=float(w["clip"][1] - w["clip"][0]),
                           off_median=float(np.median(raw)), off_p99=float(np.percentile(raw, 99)), off_max=float(raw.max())))


def road_matcher(net, against=2.0):
    """against: cost of a metre in the wrong direction of a one-way street. Small for the lines, because the map may be wrong."""
    tag = [net["tags"][e["spans"][0][0]] for e in net["edges"]]
    sign = [e["spans"][0][3] for e in net["edges"]]

    def extra(i, f):
        """Discourage one-way streets in the wrong direction and streets that are being rebuilt."""
        return against * transit_road.wrong_way(tag[i], (sign[i] > 0) == f) + 0.5 * transit_road.is_construction(tag[i])

    return Matcher(net, lambda i, f: True, radius=15.0, sigma=2.0, beta=5.0, extra_cost=extra)


def _road_paths(work, net, longest, paths, patterns, report):
    m = road_matcher(net)
    cores = {}
    for w in work:
        key = w["pattern"]["shape"], w["clip"]
        if key not in cores:
            cores[key] = m.match(w["shape"])
        w["core"], w["a"], w["b"] = cores[key]

    groups = defaultdict(list)
    for w in work:
        groups[(w["pattern"]["route"], w["pattern"]["dir"])].append(w)
    for (rid, _), group in groups.items():
        group.sort(key=lambda w: -sum(m.length[e] for e, _ in w["core"]))
        own = []
        for w in group:
            hit = next((k for k in own if _contained(w["core"], paths[k]["edges"]) is not None), None)
            if hit is None:
                hit = len(paths)
                paths.append(_drive_line(net, m, w, longest[(w["route"]["mode"], w["route"]["ref"])]))
                own.append(hit)
            w["path"] = hit
    for w in work:
        pt = paths[w["path"]]
        i = _contained(w["core"], pt["edges"])
        before = sum(m.length[e] for e, _ in pt["edges"][:i])
        # Distances on the driven line and on the street middle differ a little: map one to the other by nearness.
        centre = pt["centre"]
        cs = pt["centre_s"]
        start = float(np.interp(before + w["a"], cs, centre))
        end = float(np.interp(before + sum(m.length[e] for e, _ in w["core"][:-1]) + w["b"], cs, centre))
        _finish(w, pt, start, end, longest, patterns, None)
        raw = shape_distance(m.polyline(w["core"]), w["shape"])
        report.append(dict(pattern=w["pattern"]["id"], ref=w["route"]["ref"], mode=w["route"]["mode"], dir=w["pattern"]["dir"],
                           length=float(end - start), gtfs_length=float(w["clip"][1] - w["clip"][0]),
                           off_median=float(np.median(raw)), off_p99=float(np.percentile(raw, 99)), off_max=float(raw.max()),
                           min_radius=pt["min_radius"], wrong_way=pt["wrong_way"]))
    for pt in paths:
        for k in ("centre", "centre_s"):
            pt.pop(k, None)


def _drive_line(net, m, w, length):
    """Lane line for one matched pattern: shifted into the lane, out to the kerb at stops, rounded, cut to what is used."""
    middle = m.polyline(w["core"])
    ms = arc_length(middle)
    lane = transit_road.lane_path(net, w["core"], m)
    # Straight on beyond both ends, so that the whole vehicle is on the path at the first and the last stop.
    lane = _lengthen(lane, length + 10.0, AHEAD)
    s = arc_length(lane)
    grid = np.arange(0.0, s[-1], 2.0)
    along = follow(middle, ms, point_at(lane, s, grid))
    keep = np.concatenate((np.diff(along) > 1e-6, [True]))
    centre_s, centre = along[keep], grid[keep]

    kerb = np.zeros(int(round(s[-1] / transit_road.MIN_BASE)) + 1)
    x = np.linspace(0, s[-1], len(kerb))
    inside = (w["stop_dist"] >= w["clip"][0]) & (w["stop_dist"] <= w["clip"][1])
    rel = (w["stop_dist"] - w["clip"][0]) / max(w["clip"][1] - w["clip"][0], 1.0)
    off0 = float(np.interp(w["a"], centre_s, centre))
    off1 = float(np.interp(ms[-1] - (m.length[w["core"][-1][0]] - w["b"]), centre_s, centre))
    poles = w["poles"][inside]
    where, side = locate_stops(lane, s, poles, off0 + rel[inside] * (off1 - off0))
    for a, o in zip(where, side):
        shift = float(np.clip(-o - KERB_GAP, -MAX_AWAY, MAX_BAY))  # signs are on the right, which is negative
        if abs(shift) > MIN_BAY:
            ramp = np.clip(np.minimum((x - (a - length - BAY_RAMP)) / BAY_RAMP, (a + 2 + BAY_RAMP - x) / BAY_RAMP), 0, 1)
            kerb = np.where(ramp > 0, shift * ramp * ramp * (3 - 2 * ramp), kerb)
    xy = transit_road.round_corners(lane, kerb)
    radius = transit_road.curvature_radius(xy)
    q = np.round(xy, 2)
    q = drop_repeats(q[simplify_max(q, TOL_ROAD)], 1e-4)
    qs = arc_length(q)
    # Distances were taken on the unrounded lane line. Carry them over to the final line.
    rows = follow(q, qs, point_at(lane, s, centre), reach=length + 60.0)
    wrong = sum(m.length[e] for e, f in w["core"] if m.extra[(e, f)] >= 2.0)
    ways = [(float(np.interp(a, centre_s, rows)), float(np.interp(b, centre_s, rows)), way)
            for a, b, way in _ways_along(net, w["core"])]
    return dict(kind="road", edges=w["core"], xy=q, s=qs, ways=ways, centre=rows, centre_s=centre_s,
                min_radius=float(radius.min()), wrong_way=float(wrong))


def _lengthen(xy, before, after):
    def beyond(p, q, metres):
        d = p - q
        return p + d / np.hypot(*d) * metres
    return np.concatenate(([beyond(xy[0], xy[1], before)], xy, [beyond(xy[-1], xy[-2], after)]))


def _finish(w, pt, start, end, longest, patterns, platforms):
    """Stops of one pattern as distances along its path."""
    p, r = w["pattern"], w["route"]
    s0, s1 = w["clip"]
    dist = w["stop_dist"]
    inside = np.flatnonzero((dist >= s0 - 1.0) & (dist <= s1 + 1.0))
    expected = start + (dist[inside] - s0) / max(s1 - s0, 1.0) * (end - start)
    try:
        poles, off = locate_stops(pt["xy"], pt["s"], w["poles"][inside], expected)
    except ValueError as err:
        raise ValueError(f"line {r['ref']} direction {p['dir']} to {p['head']}: {err}") from err
    length = longest[(r["mode"], r["ref"])]
    extents = [platforms.extent(p["stops"][i], w["poles"][i], pt["xy"], pt["s"], a) if platforms else None
               for i, a in zip(inside, poles)]
    front = place_fronts(poles, extents, length, r["mode"], pt["s"][-1])
    side = np.array([(e[2] if e else (1 if o > 0 else -1)) for e, o in zip(extents, off)], np.int8)
    enters = inside[0] > 0        # the line comes in from beyond the drawn area
    leaves = inside[-1] < len(dist) - 1
    patterns.append(dict(
        id=p["id"], route=p["route"], mode=r["mode"], ref=r["ref"], dir=p["dir"], head=p["head"], path=w["path"],
        stops=[p["stops"][i] for i in inside], first=int(inside[0]), pole_s=poles, pole_off=off, front=front, side=side,
        platform=extents, length=length, enters=bool(enters), leaves=bool(leaves), clip_s=(float(start), float(end)),
        dist=dist, clip=w["clip"]))


def load(force=False):
    return cached("paths", lambda: build(force), bool(force))


if __name__ == "__main__":  # python transit_paths.py [rail | road]
    r = load(force=sys.argv[1] if len(sys.argv) > 1 else True)
    for x in r["report"]:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()})
