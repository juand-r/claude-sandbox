"""Street network for buses and trolleybuses, and the line that a bus drives in its lane.

OSM draws a carriageway as one line in its middle and gives the number of lanes. The bus runs in the bus lane if there is
one, else in the right-hand lane that allows its next turn. The corners are then rounded so that a bus can take them.
"""
import re

import numpy as np
import shapely
from scipy.spatial import cKDTree

import transit_net
import transit_osm
from transit_base import arc_length, drop_repeats, point_at, resample

NEAR = 30.0            # metres; streets further than this from every used shape are left out
TERMINUS = 160.0       # metres; around the first and the last stop all streets are kept, for the ways round the block
MISSING_OFF = 6.0      # metres; a timetable shape further than this from every street over ...
MISSING_LENGTH = 15    # ... this many metres shows a street that is missing on the map
MISSING_MERGE = 40     # metres between two such stretches of one missing street
MISSING_TAGS = {"highway": "service", "oneway": "yes"}  # such streets get negative ids
# Widths in metres. They are the same as in ground_roads.py, so that the buses stay on the drawn carriageway.
LANE_WIDTH = {"motorway": 3.75, "trunk": 3.5, "primary": 3.3, "secondary": 3.2, "tertiary": 3.1, "unclassified": 3.0,
              "residential": 2.9, "living_street": 2.6, "busway": 3.5, "service": 3.2}
NARROW_LANE = 2.3      # two-way side street without a lanes tag
PARKING_STRIP = {"parallel": 2.05, "diagonal": 4.6, "perpendicular": 5.0}
HALF_ON_KERB = 1.1
CYCLE_STRIP = 1.5
LEFT_TURN = 40.0       # degrees at a junction from which a bus has to be in a left-hand lane
TURN_LOOKAHEAD = 45.0  # metres before a turn at which the bus is in the lane for it
MITRE_MIN = 12.0       # degrees; below this two pieces of a path are joined by a gentle shift, not by a corner
SMOOTH_LENGTH = 5.8    # metres; larger = wider curves. A right-angle corner gets a radius of 6 m, like the rear axle of a bus
MIN_RADIUS = 5.5       # metres; sharper corners are opened by letting go of the lane line around them
MIN_BASE = 1.0


def network(shapes):
    """Network of the streets near the given shapes: raw OSM geometry, edges between junctions, links for possible turns."""
    roads = transit_osm.roads()
    ids = np.array(list(roads))
    tree = shapely.STRtree([shapely.LineString(roads[i]["xy"]) for i in ids])
    near = np.unique(np.concatenate((
        tree.query([shapely.LineString(s) for s in shapes], predicate="dwithin", distance=NEAR)[1],
        tree.query([shapely.Point(s[k]) for s in shapes for k in (0, -1)], predicate="dwithin", distance=TERMINUS)[1])))
    ways = {int(i): roads[int(i)] for i in ids[near]}
    ways.update(_missing_streets(shapes, tree, ways))
    chains = transit_net._chains(ways, transit_net._half_edges(ways))
    edges = []
    for c in chains:
        s = arc_length(c["xy"])
        spans = []
        for (way, _, sign), a, b in zip(c["spans"], s[:-1], s[1:]):
            if spans and spans[-1][0] == way and spans[-1][3] == sign:
                spans[-1][2] = float(b)
            else:
                spans.append([way, float(a), float(b), sign])
        edges.append(dict(a=int(c["nodes"][0]), b=int(c["nodes"][-1]), xy=c["xy"], spans=[tuple(x) for x in spans]))
    at = transit_net._junctions(chains)
    links = {a: [b for b in ends if b != a] for ends in at.values() for a in ends}
    return dict(edges=edges, links=links, tags={i: w["tags"] for i, w in ways.items()})


def _missing_streets(shapes, tree, ways):
    """Turning loops that the timetable knows and the map does not: extra one-way streets copied from the timetable shape."""
    nodes = np.concatenate([w["nodes"] for w in ways.values()])
    node_tree = cKDTree(np.concatenate([w["xy"] for w in ways.values()]))
    out, seen = {}, set()
    for shape in shapes:
        q = resample(drop_repeats(shape, 0.05), 1.0)
        i, d = tree.query_nearest(shapely.points(q), return_distance=True, all_matches=False)
        off = np.zeros(len(q))
        off[i[0]] = d
        far = np.flatnonzero(off > MISSING_OFF)
        for group in np.split(far, np.flatnonzero(np.diff(far) > MISSING_MERGE) + 1):
            if len(group) < MISSING_LENGTH:
                continue
            dist, k = node_tree.query(q)
            before = np.flatnonzero(dist[:group[0]] < 1.0)
            after = np.flatnonzero(dist[group[-1]:] < 1.0) + group[-1]
            a = before[-1] if len(before) else 0
            b = after[0] if len(after) else len(q) - 1
            key = tuple(np.round(q[(a + b) // 2] / 20).astype(int))
            if key in seen:
                continue
            seen.add(key)
            new = -1 - len(out)
            chain = np.array([new * 10000 - j for j in range(b - a + 1)])
            if len(before):
                chain[0] = nodes[k[a]]
            if len(after):
                chain[-1] = nodes[k[b]]
            out[new] = dict(id=new, tags=MISSING_TAGS, nodes=chain, xy=q[a:b + 1])
            print(f"  street missing on the map: {b - a} m at ({q[group[0]][0]:.0f}, {q[group[0]][1]:.0f}), taken from the timetable")
    return out


def is_construction(tags):
    return tags["highway"] == "construction"


def wrong_way(tags, along):
    """True if a bus may not drive in this direction (along = in the direction of the OSM way)."""
    one = tags.get("oneway", "yes" if tags.get("junction") in ("roundabout", "circular") else "no")
    for key in ("oneway:psv", "oneway:bus"):
        one = tags.get(key, one)
    if one in ("yes", "true", "1"):
        return not along
    return one == "-1" and along


def _int(tags, key):
    v = tags.get(key, "")
    return int(v) if v.isdigit() and int(v) > 0 else None


def _side_strip(tags, side):
    """Width of the parked cars and the cycle lane between the driving lanes and the kerb on one side of the way."""
    where = tags.get(f"parking:{side}", tags.get("parking:both", "no"))
    along = tags.get(f"parking:{side}:orientation", tags.get("parking:both:orientation", "parallel"))
    width = {"lane": PARKING_STRIP.get(along, PARKING_STRIP["parallel"]), "half_on_kerb": HALF_ON_KERB}.get(where, 0.0)
    if tags.get(f"cycleway:{side}", tags.get("cycleway:both", "no")) == "lane":
        width += CYCLE_STRIP
    return width


def lane_offset(tags, along, turn):
    """Metres to the right of the OSM line at which the bus drives. turn: 'left', 'right' or None at the next junction."""
    cls = tags["highway"] if not is_construction(tags) else tags.get("construction", "residential")
    cls = cls.replace("_link", "")
    oneway = tags.get("oneway") in ("yes", "true", "1", "-1") or tags.get("junction") in ("roundabout", "circular")
    total = _int(tags, "lanes")
    width = LANE_WIDTH.get(cls, LANE_WIDTH["service"])
    if total is None:
        total = 1 if oneway else 2
        if not oneway and cls in ("residential", "living_street", "unclassified", "service"):
            width = NARROW_LANE
    suffix = "" if oneway else (":forward" if along else ":backward")
    if oneway or total == 1:
        own, other = total, 0
    else:
        own = _int(tags, "lanes" + suffix)
        other = _int(tags, "lanes" + (":backward" if along else ":forward"))
        if own is None:
            own = total - other if other is not None and other < total else max(1, total // 2)
        other = max(total - own, 1)
    left, right = (_side_strip(tags, side) for side in (("left", "right") if along else ("right", "left")))
    given = re.match(r"^\d+(\.\d+)?$", tags.get("width", ""))
    if given:
        width = float(np.clip((float(given.group()) - left - right) / (own + other), 2.75, 3.6))

    lane = None
    for key in ("psv:lanes", "bus:lanes"):
        marks = tags.get(key + suffix, "").split("|")
        if len(marks) == own and "designated" in marks and turn != "left":
            lane = max(i for i, m in enumerate(marks) if m == "designated")
    if lane is None:
        arrows = tags.get("turn:lanes" + suffix, "").split("|")
        if len(arrows) == own and any(arrows):
            fits = [i for i, a in enumerate(arrows) if _arrow_fits(a, turn)]
            if fits:
                lane = max(fits) if turn != "left" else min(fits)
        if lane is None:
            lane = 0 if turn == "left" else own - 1
    left_edge = -(left + (own + other) * width + right) / 2 + left + other * width
    return left_edge + (lane + 0.5) * width


def _arrow_fits(arrow, turn):
    a = set(arrow.replace("slight_", "").replace("sharp_", "").split(";"))
    if turn is None:
        return bool(a & {"through", "none", "", "merge_to_left", "merge_to_right"})
    return turn in a


def lane_path(net, path, matcher):
    """The line driven along a path of directed edges: raw corners [n, 2], before rounding."""
    turns = []
    for a, b in zip(path[:-1], path[1:]):
        d = (matcher.heading(b, False, 10.0) - matcher.heading(a, True, 10.0) + 180) % 360 - 180
        branching = len(net["links"].get((a[0], 1 if a[1] else 0), ())) > 1
        turns.append((("left" if d > 0 else "right") if abs(d) > LEFT_TURN and branching else None))
    turns.append(None)

    pieces = []  # (polyline, offset)
    for i, (e, f) in enumerate(path):
        edge = net["edges"][e]
        xy = edge["xy"]
        s = arc_length(xy)
        spans = edge["spans"] if f else [(w, s[-1] - b, s[-1] - a, -g) for w, a, b, g in reversed(edge["spans"])]
        if not f:
            xy, s = xy[::-1], (s[-1] - s)[::-1]
        for way, a, b, sign in spans:
            tags = net["tags"][way]
            cut = max(a, s[-1] - TURN_LOOKAHEAD) if turns[i] else b
            for x0, x1, turn in ((a, min(cut, b), None), (min(cut, b), b, turns[i])):
                if x1 - x0 > 1e-6:
                    inner = s[(s > x0 + 1e-6) & (s < x1 - 1e-6)]
                    pieces.append((point_at(xy, s, np.concatenate(([x0], inner, [x1]))), lane_offset(tags, sign > 0, turn)))
    return _offset(pieces)


def _offset(pieces):
    """Shift each piece to the right by its offset and join them: corners are cut or extended to where the lines meet."""
    seg_a, seg_b, off = [], [], []
    for xy, d in pieces:
        for a, b in zip(xy[:-1], xy[1:]):
            if np.hypot(*(b - a)) > 0.05:
                seg_a.append(a)
                seg_b.append(b)
                off.append(d)
    a, b, off = np.array(seg_a), np.array(seg_b), np.array(off)
    t = b - a
    t /= np.hypot(t[:, 0], t[:, 1])[:, None]
    right = np.column_stack((t[:, 1], -t[:, 0]))
    a, b = a + right * off[:, None], b + right * off[:, None]

    keep = list(range(len(a)))
    while True:  # drop the pieces that the shift has turned round, which happens on the inside of tight corners
        pts = [a[keep[0]]]
        for i, j in zip(keep[:-1], keep[1:]):
            pts.append(_meet(a[i], b[i], t[i], a[j], t[j]))
        pts.append(b[keep[-1]])
        pts = np.array(pts)
        ahead = ((pts[1:] - pts[:-1]) * t[keep]).sum(1)
        bad = [k for k in range(len(keep)) if ahead[k] < 0]
        if not bad or len(keep) < 3:
            return drop_repeats(pts, 0.02)
        worst = min(bad, key=lambda k: ahead[k])
        del keep[worst]


def _meet(a1, b1, t1, a2, t2):
    """Joint of two shifted segments."""
    cross = t1[0] * t2[1] - t1[1] * t2[0]
    mid = (b1 + a2) / 2
    if abs(cross) < np.sin(np.radians(MITRE_MIN)):
        return mid
    d = a2 - a1
    p = a1 + t1 * (d[0] * t2[1] - d[1] * t2[0]) / cross
    away = p - mid
    dist = np.hypot(*away)
    return p if dist < 25.0 else mid + away * 25.0 / dist


def round_corners(xy, shift=None, smooth=SMOOTH_LENGTH, attempts=8):
    """Smooth driving line near the corner points xy. shift: metres to the right at equal steps along xy, or None.

    Where the line is too sharp it is let go a little more in each attempt.
    """
    s = arc_length(xy)
    n = max(8, int(round(s[-1] / MIN_BASE)))
    h = s[-1] / n
    target = point_at(xy, s, np.arange(n + 1) * h)
    u = np.arange(n + 1, dtype=float)
    if shift is not None:
        d = np.gradient(target, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
        target = target + np.column_stack((d[:, 1], -d[:, 0])) * np.interp(u, np.linspace(0, n, len(shift)), shift)[:, None]
    weight = np.full(n + 1, h)
    ends = [(target[0], None), (target[-1], None)]
    for attempt in range(attempts):
        p = transit_net._solve(u, target, weight, h, np.full(n - 2, smooth ** 6), *ends)
        tight = np.flatnonzero(curvature_radius(p) < MIN_RADIUS) + 1
        if not len(tight):
            break
        near = np.abs(u[:, None] - tight[None, :]).min(1) * h < 8.0 + 1.5 * attempt
        weight[near] *= 0.4
    return p


def curvature_radius(p):
    """Radius in metres at the inner points of a dense line."""
    a, b, c = p[:-2], p[1:-1], p[2:]
    ab, bc, ca = (np.hypot(*(y - x).T) for x, y in ((a, b), (b, c), (c, a)))
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2
    return ab * bc * ca / np.maximum(4 * area, 1e-9)
