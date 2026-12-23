"""BUILD/rails.pkl: all rails as smooth centre lines, and the overhead line with its masts, arms and span wires.

Rails come from the smooth network of transit_net.py, so the vehicles of transit.pkl run exactly on them.

Overhead line. OSM has the masts of most main railways, but hardly any along the trams. For trams they are put up by rule:
  1. a mast between the two tracks where there is room for one,
  2. else a cross wire between the two sides of the street, tied to house walls, or to masts where no house is near,
  3. else one mast beside the track with an arm over it.
A mast never stands on a carriageway or on a track. Heights are metres above the rail.
"""
from collections import defaultdict

import numpy as np
import shapely

import transit_net
import transit_osm
import transit_road
from common import BUILD, OUTER_MARGIN, core
from transit_base import arc_length, cached, point_at, project, resample, save_pickle, simplify_max

TOLERANCE = 0.02         # metres between the stored polyline and the smooth curve

# kind: (height of the contact wire, distance between supports, carrying cable above it or None)
WIRE = {"tram": (5.5, 32.0, None), "cog": (5.5, 32.0, None), "hev": (5.5, 48.0, 1.1), "rail": (6.0, 62.0, 1.4),
        "trolley": (5.6, 30.0, None)}
STAGGER = 0.20           # metres; the wire runs in a zigzag so that it does not cut a groove into the collector
WIRE_OFF_TRACK = 0.30    # metres; allowed distance of the straight wire from the middle of the track in curves
MIN_SPACING = 7.0        # metres between supports in the tightest curves
GROUP_GAP = {"tram": 8.2, "cog": 6.0, "hev": 6.5, "rail": 6.5, "trolley": 13.0}  # tracks nearer than this share supports
ROOM_FOR_MAST = {"tram": 3.55, "cog": 4.5, "hev": 4.6, "rail": 7.0, "trolley": 99.0}
CLEARANCE = {"tram": 2.0, "cog": 2.3, "hev": 2.5, "rail": 2.9, "trolley": 2.2}  # track middle to mast middle
REACH = 23.0             # metres; furthest anchor of a cross wire from the outermost track
STEP = 0.5
ARM_MAX = 4.2            # metres; longest arm over one track
KERB_TO_MAST = 0.6       # metres behind the kerb
WALL_MIN = 7.5           # metres; lower houses carry no wire
WALL_ANCHOR = 8.0        # metres; usual height of a wall anchor
MAST_HEIGHT = {"tram": 8.0, "cog": 7.5, "hev": 8.0, "rail": 8.5, "trolley": 8.0}
ANCHOR_RISE = 0.055      # an anchor sits this much higher than the wire for each metre of distance
NODE = 0.2               # metres; ends of tracks nearer than this are joined
STRAIGHT_ON = -0.95      # cosine between two tracks that continue each other at a switch
NO_WIRE_HOUSES = {"garage", "garages", "shed", "hut", "greenhouse", "carport", "part", "bridge", "construction"}

# codes
MAST_MAPPED, MAST_CENTRE, MAST_SIDE, MAST_SPAN, MAST_PORTAL = range(5)
ARM, SPAN_WIRE, BEAM = range(3)
CONTACT, CARRIER = range(2)


def rail_kind(tags):
    r = tags["railway"]
    if r in ("construction", "disused"):
        r = tags.get(r, "rail")
    if r == "light_rail":
        return "cog" if "rack" in tags or tags.get("voltage") == "1500" else "hev"
    return {"subway": "metro"}.get(r, r)


def tracks():
    """Pieces of track with constant properties, inside the core and the outer ring."""
    net = transit_net.rail_network()
    middle = core()
    region = middle.buffer(OUTER_MARGIN)
    shapely.prepare(region)
    shapely.prepare(middle)
    out = []
    for i, e in enumerate(net["edges"]):
        if not region.intersects(shapely.LineString(e["xy"])):
            continue
        s = arc_length(e["xy"])
        runs = []
        for way, a, b, _ in e["spans"]:
            t = net["tags"][way]
            gauge = t.get("gauge", "").split(";")[0]
            p = dict(kind=rail_kind(t), state=t["railway"] if t["railway"] in ("construction", "disused") else "active",
                     gauge=int(gauge) if gauge.isdigit() else 1435, service=t.get("service"),
                     bridge=t.get("bridge", "no") != "no", tunnel=t.get("tunnel") == "yes",
                     covered=t.get("tunnel") == "building_passage" or t.get("covered") == "yes",
                     layer=int(float(t.get("layer", 0))), electrified=t.get("electrified", "unknown"),
                     voltage=int(t["voltage"]) if t.get("voltage", "").isdigit() else None,
                     embedded=t.get("embedded", t.get("surface")))
            if runs and runs[-1][2] == p:
                runs[-1][1] = b
                runs[-1][3].append(way)
            else:
                runs.append([a, b, p, [way]])
        for a, b, p, ways in runs:
            inner = s[(s > a + 1e-6) & (s < b - 1e-6)]
            xy = point_at(e["xy"], s, np.concatenate(([a], inner, [b])))
            if b - a < 0.05:
                continue
            xy = xy[simplify_max(xy, TOLERANCE)]
            m = shapely.Point(point_at(xy, arc_length(xy), [(b - a) / 2])[0])
            if region.contains(m):
                out.append(dict(p, id=len(out), edge=i, xy=xy, length=float(b - a), ways=ways,
                                zone="core" if middle.contains(m) else "outer"))
    return out


# ---------------------------------------------------------------- where a mast or an anchor may stand

class Street:
    """Answers for points: on a carriageway? on a track? inside a house, and how high is it?"""

    def __init__(self, all_tracks):
        roads = [r for r in transit_osm.roads().values()
                 if r["tags"]["highway"] not in ("pedestrian", "construction") and len(r["xy"]) > 1]
        self.road = shapely.STRtree([shapely.buffer(shapely.LineString(r["xy"]), carriageway_half(r["tags"]) + KERB_TO_MAST,
                                                    cap_style="flat") for r in roads])
        used = [t for t in all_tracks if t["state"] != "disused" and not t["tunnel"]]
        self.track = shapely.STRtree([shapely.buffer(shapely.LineString(t["xy"]), 1.85) for t in used])
        houses = [(shapely.Polygon(ring), h) for ring, h, what in transit_osm.walls()
                  if len(ring) > 3 and what not in NO_WIRE_HOUSES]
        houses = [(p, h) for p, h in houses if p.is_valid and p.area > 60]
        self.house = shapely.STRtree([p for p, _ in houses])
        self.house_h = np.array([np.nan if h is None else h for _, h in houses])

    def blocked(self, p):
        pts = shapely.points(p)
        bad = np.zeros(len(p), bool)
        bad[self.road.query(pts, "within")[0]] = True
        bad[self.track.query(pts, "within")[0]] = True
        return bad

    def house_at(self, p):
        """Index of the house that each point lies in, or -1."""
        out = np.full(len(p), -1)
        i, j = self.house.query(shapely.points(p), "within")
        out[i] = j
        return out


def carriageway_half(tags):
    cls = tags["highway"].replace("_link", "")
    lanes = transit_road._int(tags, "lanes") or (1 if tags.get("oneway") == "yes" else 2)
    width = transit_road.LANE_WIDTH.get(cls, transit_road.LANE_WIDTH["service"])
    return (lanes * width + sum(transit_road._side_strip(tags, side) for side in ("left", "right"))) / 2


# ---------------------------------------------------------------- supports

class Overhead:
    """Collects the supports of all lines of one kind of overhead wire."""

    def __init__(self, kind, lines, street):
        self.kind, self.lines, self.street = kind, lines, street
        self.height, self.spacing, _ = WIRE[kind]
        self.s = [arc_length(x) for x in lines]
        self.tree = shapely.STRtree([shapely.LineString(x) for x in lines])
        self.at = [[] for _ in lines]        # per line: (distance along, sideways position of the wire)
        self.masts, self.cross = [], []
        self.count = 0

    def spacing_at(self, i, q):
        """Largest distance between supports around distance q of line i, from the curve radius there."""
        a, b, c = point_at(self.lines[i], self.s[i], np.clip([q - 8, q, q + 8], 0, self.s[i][-1]))
        ab, bc, ca = np.hypot(*(b - a)), np.hypot(*(c - b)), np.hypot(*(a - c))
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        k = 2 * area2 / max(ab * bc * ca, 1e-6)
        return float(np.clip(np.sqrt(8 * WIRE_OFF_TRACK / max(k, 1e-6)), MIN_SPACING, self.spacing))

    def attach(self, i, q, p, normal):
        """Fix the wire of line i near its point p. The zigzag alternates; in curves the wire is pulled outwards."""
        side = STAGGER if self.count % 2 else -STAGGER
        self.at[i].append((q, side))
        return p + normal * side

    def section(self, i, q):
        """Lines cut by a cross-section through line i at distance q: sorted list of (offset, line, distance along)."""
        p0, p1 = point_at(self.lines[i], self.s[i], [max(q - 1.0, 0), min(q + 1.0, self.s[i][-1])])
        t = (p1 - p0) / np.hypot(*(p1 - p0))
        n = np.array([-t[1], t[0]])
        p = point_at(self.lines[i], self.s[i], [q])[0]
        found = {i: (0.0, i, q)}
        cut = shapely.LineString([p - n * 30, p + n * 30])
        for j in self.tree.query(cut, "intersects"):
            if j == i:
                continue
            line = shapely.LineString(self.lines[j])
            x = shapely.intersection(line, cut)
            if x.is_empty or x.geom_type != "Point":
                continue
            r = np.array([x.x, x.y])
            sj = float(shapely.line_locate_point(line, x))
            a, b = point_at(self.lines[j], self.s[j], [max(sj - 1.0, 0), min(sj + 1.0, self.s[j][-1])])
            d = (b - a) / max(np.hypot(*(b - a)), 1e-9)
            if abs(d @ t) > 0.9:
                found[j] = (float((r - p) @ n), int(j), sj)
        row = sorted(found.values())
        k = next(a for a, x in enumerate(row) if x[1] == i)
        lo = hi = k
        while lo > 0 and row[lo][0] - row[lo - 1][0] < GROUP_GAP[self.kind]:
            lo -= 1
        while hi < len(row) - 1 and row[hi + 1][0] - row[hi][0] < GROUP_GAP[self.kind]:
            hi += 1
        return p, n, row[lo:hi + 1]

    def anchor(self, p, n, start, sign):
        """First place for a mast or wall anchor beside a group of tracks: (distance from p, 'wall' or 'mast') or None."""
        d = np.arange(CLEARANCE[self.kind], REACH, STEP)
        pts = p + n * (start + sign * d)[:, None]
        house = self.street.house_at(pts)
        inside = np.flatnonzero(house >= 0)
        end = inside[0] if len(inside) else len(d)
        blocked = self.street.blocked(pts[:end]) if end else np.zeros(0, bool)
        free = np.flatnonzero(~blocked)
        wall = None
        if len(inside):
            h = self.street.house_h[house[end]]
            if not h < WALL_MIN:
                wall = d[end] - STEP / 2
        if len(free) and d[free[0]] <= ARM_MAX:
            return start + sign * d[free[0]], "mast"
        if wall is not None:
            return start + sign * wall, "wall"
        if len(free):
            return start + sign * d[free[0]], "mast"
        if len(inside) and end:
            return start + sign * d[end - 1], "mast"  # at the foot of a low house
        return None

    def mast(self, p, code, direction):
        self.masts.append((p[0], p[1], MAST_HEIGHT[self.kind], np.arctan2(direction[1], direction[0]), code))

    def wire(self, a, za, b, zb, code):
        self.cross.append((a[0], a[1], za, b[0], b[1], zb, code))

    def put(self, i, q):
        """One support site at distance q of line i, for all tracks beside it."""
        p, n, group = self.section(i, q)
        self.count += 1
        z = self.height
        points = [(x, self.attach(j, sj, p + n * x, n)) for x, j, sj in group]

        gaps = [(b[0] - a[0], (a[0] + b[0]) / 2) for a, b in zip(group[:-1], group[1:])]
        room = [g for g in gaps if g[0] >= ROOM_FOR_MAST[self.kind]]
        if room and len(group) == 2:
            m = p + n * room[0][1]
            if not self.street.road.query(shapely.Point(m), "within").size:
                self.mast(m, MAST_CENTRE, n)
                for _, w in points:
                    self.wire(m, z + 0.75, w, z + 0.45, ARM)
                return
        left = self.anchor(p, n, group[-1][0], 1.0)
        right = self.anchor(p, n, group[0][0], -1.0)
        near = [a for a in (left, right) if a and a[1] == "mast" and
                min(abs(a[0] - group[-1][0]), abs(a[0] - group[0][0])) <= ARM_MAX]
        if self.kind in ("hev", "rail") and len(group) > 2 and left and right:
            for a in (left, right):
                self.mast(p + n * a[0], MAST_PORTAL, n)
            self.wire(p + n * left[0], z + 1.9, p + n * right[0], z + 1.9, BEAM)
            for _, w in points:
                self.wire(np.array(w), z + 1.9, w, z + 0.3, ARM)
        elif near and (len(group) == 1 or self.kind in ("hev", "rail", "cog")):
            sides = near if len(group) > 1 else [min(near, key=lambda a: abs(a[0]))]
            for a in sides:
                m = p + n * a[0]
                self.mast(m, MAST_SIDE, n if a[0] < 0 else -n)
                mine = points if len(sides) == 1 else [points[-1] if a is left else points[0]]
                for _, w in mine:
                    self.wire(m, z + 0.95, w, z + 0.45, ARM)
        elif left and right:
            ends = []
            for a, outer in ((right, group[0][0]), (left, group[-1][0])):
                q3 = p + n * a[0]
                rise = z + 0.6 + max(0.4, ANCHOR_RISE * abs(a[0] - outer) * 2)
                if a[1] == "mast":
                    self.mast(q3, MAST_SPAN, n if a[0] < 0 else -n)
                    rise = min(rise, MAST_HEIGHT[self.kind] - 0.2)
                ends.append((q3, max(rise, 6.6) if a[1] == "mast" else max(rise, WALL_ANCHOR - 1.0)))
            chain = [ends[0]] + [(w, z + 0.35) for _, w in points] + [ends[1]]
            for (a, za), (b, zb) in zip(chain[:-1], chain[1:]):
                self.wire(a, za, b, zb, SPAN_WIRE)
        elif left or right:
            a = left or right
            if a[1] == "mast":
                self.mast(p + n * a[0], MAST_SIDE, n if a[0] < 0 else -n)
            far = points[0][1] if a is left else points[-1][1]
            self.wire(p + n * a[0], z + 0.95, far, z + 0.45, ARM if abs(a[0]) < 9 else SPAN_WIRE)
        # else: nothing can stand here; the wire hangs on to the next support

    def fill(self):
        """Put supports wherever the next one is too far away."""
        for i in sorted(range(len(self.lines)), key=lambda k: -self.s[k][-1]):
            end = self.s[i][-1]
            if end < 6.0:
                continue
            q = 0.0
            while True:
                have = sorted(x for x, _ in self.at[i])
                nxt = next((x for x in have if x > q + 0.5), end)
                step = self.spacing_at(i, min(q + self.spacing / 2, end))
                if nxt - q <= step * 1.25:
                    if nxt >= end:
                        break
                    q = nxt
                    continue
                pieces = int(np.ceil((nxt - q) / step))
                q = q + (nxt - q) / pieces
                if q > end - 1.0:
                    break
                self.put(i, q)

    def wires(self):
        """Contact wire of every line: polyline [k, 3] through its supports."""
        out = []
        for i, xy in enumerate(self.lines):
            s = self.s[i]
            pts = {0.0: 0.0, float(s[-1]): 0.0}
            pts.update({float(q): side for q, side in self.at[i] if 0.5 < q < s[-1] - 0.5})
            q = np.array(sorted(pts))
            p = point_at(xy, s, q)
            a, b = point_at(xy, s, np.maximum(q - 0.5, 0)), point_at(xy, s, np.minimum(q + 0.5, s[-1]))
            t = (b - a) / np.maximum(np.hypot(*(b - a).T), 1e-9)[:, None]
            p = p + np.column_stack((-t[:, 1], t[:, 0])) * np.array([pts[x] for x in q])[:, None]
            out.append(np.column_stack((p, np.full(len(p), self.height))))
        return out


def use_mapped(over, masts, portals):
    """Supports of the main railways where OSM has the masts: tie the nearest track on each side to every mast."""
    used = 0
    for beam in portals:
        a, b = beam[0], beam[-1]
        line = shapely.LineString([a, b])
        n = (b - a) / max(np.hypot(*(b - a)), 1e-9)
        hits = 0
        over.count += 1
        for j in over.tree.query(line, "intersects"):
            x = shapely.intersection(shapely.LineString(over.lines[j]), line)
            if x.geom_type != "Point":
                continue
            r = np.array([x.x, x.y])
            w = over.attach(int(j), float(shapely.line_locate_point(shapely.LineString(over.lines[j]), x)), r, n)
            over.wire(w, over.height + 1.9, w, over.height + 0.3, ARM)
            hits += 1
        if hits:
            used += 1
            over.wire(a, over.height + 1.9, b, over.height + 1.9, BEAM)
            for p in (a, b):
                over.mast(p, MAST_PORTAL, n)
    ends = np.array([p for beam in portals for p in (beam[0], beam[-1])]).reshape(-1, 2)
    for m in masts:
        if len(ends) and np.hypot(*(ends - m).T).min() < 3.0:
            continue
        near = []
        for j in over.tree.query(shapely.Point(m), "dwithin", distance=6.0):
            q, off = project(over.lines[j], over.s[j], m)
            if 0.5 < q[0] < over.s[j][-1] - 0.5:
                near.append((abs(off[0]), off[0], int(j), float(q[0])))
        sides = {}
        for d, off, j, q in sorted(near):
            p = point_at(over.lines[j], over.s[j], [q])[0]
            key = 0
            if sides and (p - m) @ (next(iter(sides.values()))[0] - m) < 0:
                key = 1
            sides.setdefault(key, (p, j, q))
        over.count += 1
        first = None
        for p, j, q in sides.values():
            n = (p - m) / max(np.hypot(*(p - m)), 1e-9)
            if any(abs(q - x) < 12.0 for x, _ in over.at[j]):
                continue
            w = over.attach(j, q, p, n)
            over.wire(m, over.height + 1.0, w, over.height + 0.5, ARM)
            first = n if first is None else first
        if sides:
            used += 1
            over.mast(m, MAST_MAPPED, first if first is not None else next(iter(sides.values()))[0] - m)
    return used


def trolley_lines(paths):
    """Lane lines under the trolleybus wires, each street lane once."""
    out, cells = [], defaultdict(list)
    used = {p["path"] for p in paths["patterns"] if p["mode"] == "trolley"}
    for k in sorted(used, key=lambda k: -paths["paths"][k]["s"][-1]):
        pt = paths["paths"][k]
        q = np.arange(0, pt["s"][-1], 4.0)
        xy = point_at(pt["xy"], pt["s"], q)
        t = np.gradient(xy, axis=0)
        t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
        seen = np.zeros(len(xy), bool)
        for i, (p, d) in enumerate(zip(xy, t)):
            c = (int(p[0] // 4), int(p[1] // 4))
            seen[i] = any(np.hypot(*(p - o)) < 2.6 and d @ od > 0.85
                          for dx in (-1, 0, 1) for dy in (-1, 0, 1) for o, od in cells.get((c[0] + dx, c[1] + dy), ()))
        edge = np.flatnonzero(np.diff(np.concatenate(([True], seen, [True]))))
        for a, b in zip(edge[::2], edge[1::2]):
            a, b = max(0, a - 1), min(len(xy) - 1, b)
            if q[b] - q[a] < 12.0:
                continue
            inner = pt["s"][(pt["s"] > q[a]) & (pt["s"] < q[b])]
            out.append(point_at(pt["xy"], pt["s"], np.concatenate(([q[a]], inner, [q[b]]))))
        for p, d in zip(xy, t):
            cells[(int(p[0] // 4), int(p[1] // 4))].append((p, d))
    return out


def runs(lines):
    """Joins pieces of track end to end, straight on at switches, so that supports are spaced along whole tracks."""
    nodes = defaultdict(list)  # place -> [(piece, end, direction into the piece)]
    for i, xy in enumerate(lines):
        s = arc_length(xy)
        for end, q in ((0, [0.0, min(4.0, s[-1])]), (1, [s[-1], max(s[-1] - 4.0, 0.0)])):
            p = point_at(xy, s, q)
            nodes[tuple(np.round(p[0] / NODE).astype(int))].append(((i, end), (p[1] - p[0]) / max(np.hypot(*(p[1] - p[0])), 1e-9)))
    partner = {}
    for ends in nodes.values():
        pairs = sorted((float(a[1] @ b[1]), a[0], b[0]) for k, a in enumerate(ends) for b in ends[k + 1:])
        for cosine, a, b in pairs:
            if cosine < STRAIGHT_ON and a not in partner and b not in partner:
                partner[a], partner[b] = b, a

    out, used = [], set()
    free = [(i, e) for i in range(len(lines)) for e in (0, 1) if (i, e) not in partner]
    for start in free + [(i, 0) for i in range(len(lines))]:  # the second part: closed loops
        if start[0] in used:
            continue
        parts, at = [], start
        while at is not None and at[0] not in used:
            i, e = at
            used.add(i)
            xy = lines[i] if e == 0 else lines[i][::-1]
            parts.append(xy if not parts else xy[1:])
            at = partner.get((i, 1 - e))
        out.append(np.concatenate(parts))
    return out


def wired(all_tracks, kind, street):
    """Lines of all tracks of a kind that have an overhead wire, without tunnels and depot halls."""
    out = []
    for t in all_tracks:
        if (t["kind"] != kind or t["state"] != "active" or t["tunnel"] or t["covered"] or t["electrified"] in ("no", "rail")
                or t["service"] in ("yard", "spur") and kind == "rail"):
            continue
        if t["service"] in ("yard", "spur") and (street.house_at(resample(t["xy"], 5.0)) >= 0).mean() > 0.2:
            continue
        out.append(t["xy"])
    return runs(out)


def overhead(all_tracks, paths):
    """Overhead line of trams, HEV, cogwheel railway, main railways and trolleybuses."""
    street = Street(all_tracks)
    osm = transit_osm.rails()
    masts = np.array([n["xy"] for n in osm["nodes"].values() if n["tags"].get("power") == "catenary_mast"])
    beams = [w["xy"] for w in osm["portals"].values()]
    out = dict(masts=[], cross=[], wires=[])
    for kind in WIRE:
        lines = trolley_lines(paths) if kind == "trolley" else wired(all_tracks, kind, street)
        over = Overhead(kind, lines, street)
        mapped = use_mapped(over, masts, beams) if kind == "rail" else 0
        over.fill()
        first = len(out["wires"])
        for w in over.wires():
            if kind == "trolley":
                d = np.gradient(w[:, :2], axis=0)
                d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
                right = np.column_stack((d[:, 1], -d[:, 0])) * 0.3
                for side in (right, -right):
                    out["wires"].append(dict(kind=kind, what=CONTACT, xyz=np.column_stack((w[:, :2] + side, w[:, 2]))))
                continue
            out["wires"].append(dict(kind=kind, what=CONTACT, xyz=w))
            if WIRE[kind][2]:
                out["wires"].append(dict(kind=kind, what=CARRIER, xyz=_hanging(w, WIRE[kind][2])))
        out["masts"] += [m + (kind,) for m in over.masts]
        out["cross"] += [c + (kind,) for c in over.cross]
        km = sum(s[-1] for s in over.s) / 1000
        print(f"  {kind}: {km:.0f} km under wire, {len(over.masts)} masts ({mapped} from OSM), {len(over.cross)} arms and "
              f"cross wires, {len(out['wires']) - first} wires")
    kinds = list(WIRE)
    out["masts"] = np.array([(*m[:5], kinds.index(m[5])) for m in out["masts"]],
                            [("e", "f8"), ("n", "f8"), ("height", "f4"), ("direction", "f4"), ("what", "u1"), ("kind", "u1")])
    out["cross"] = np.array([(*c[:7], kinds.index(c[7])) for c in out["cross"]],
                            [("e0", "f8"), ("n0", "f8"), ("h0", "f4"), ("e1", "f8"), ("n1", "f8"), ("h1", "f4"), ("what", "u1"),
                             ("kind", "u1")])
    out["kinds"] = kinds
    return out


def _hanging(w, above):
    """Carrying cable over a contact wire: high at the supports, 0.75 m lower in the middle of each span."""
    mid = (w[1:] + w[:-1]) / 2
    out = np.empty((2 * len(w) - 1, 3))
    out[::2] = w + [0, 0, above]
    out[1::2] = mid + [0, 0, above - 0.75]
    return out


def build():
    from transit_paths import load as load_paths
    all_tracks = tracks()
    return dict(tracks=all_tracks, overhead=overhead(all_tracks, load_paths()))


def load(force=False):
    return cached("rails", build, force)


if __name__ == "__main__":
    result = load(force=True)
    save_pickle(BUILD / "rails.pkl", result)
    km = defaultdict(float)
    for t in result["tracks"]:
        km[(t["kind"], t["state"], t["zone"])] += t["length"] / 1000
    print({k: round(v, 1) for k, v in sorted(km.items())})
