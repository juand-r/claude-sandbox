"""Step 7 of the ground partition: painted road markings as polygons.

Every street block of ground_roads is a frame: s metres along the centre line, u metres to its left. Lane lines,
centre lines, stop lines, zebra crossings, arrows, cycle and bus lanes and parking bays are laid out in that frame.
Colours follow the Hungarian highway code (KRESZ, 1/1975, section 18): white, but yellow for cycle lanes, for the line
between walkers and cyclists and for bus stops.
"""
import numpy as np
import shapely

import ground_net
from ground_net import number
from ground_roads import GUTTER, MAIN, RANK, highway_class, parking_tag, per_side, strip_layout

LINE = 0.12                      # width of a normal line
WIDE = 0.25                      # width of a bus lane line
STOP = 0.50                      # width of a stop line
DASH = {"town": (3.0, 6.0), "fast": (6.0, 12.0)}      # length of a dash and of the gap after it
SOLID_BEFORE = {"stop": 20.0, "zebra": 30.0}          # length of the unbroken line before a stop line, before a zebra
MIN_MARKED = 5.5                 # narrower two-way roads have no centre line
ZEBRA_STRIPE, ZEBRA_LENGTH = 0.5, 4.0
STOP_BEFORE_ZEBRA = 1.0
LANE_MAX = 3.6
MOUTH = 18.0                     # blocks shorter than this between two junctions or zebras stay unmarked
INSIDE = 60.0                    # a shorter block from a zebra with signals to a node lies inside a large junction
BAY = {"perpendicular": (2.5, 90.0), "diagonal": (2.6, 60.0), "parallel": (5.8, 0.0)}     # width of a bay, angle
BAY_KIND = {"parallel": 0, "diagonal": 1, "perpendicular": 2, "lot": 3}
CAR_BAY = (2.5, 5.0)             # width and depth of a bay in a car park
SYMBOL_EVERY = 60.0


# ---------------------------------------------------------------- the frame of a block

class Frame:
    def __init__(self, b):
        self.p, self.n, self.s, self.length = b["p"], b["n"], b["s"], float(b["s"][-1])
        self.kL, self.kR = b["kL"], b["kR"]
        self.t = np.column_stack((self.n[:, 1], -self.n[:, 0]))

    def middle(self, s):
        """Offset of the middle of the carriageway."""
        return np.interp(s, self.s, (self.kL - self.kR) / 2)

    def xy(self, s, u):
        """Coordinates of points s along and u to the left; beyond the ends the block goes on straight."""
        s, u = np.broadcast_arrays(np.asarray(s, float), np.asarray(u, float))
        q = np.clip(s, 0, self.length)
        c = [np.interp(q, self.s, a) for a in (self.p[:, 0], self.p[:, 1], self.n[:, 0], self.n[:, 1])]
        ln = np.maximum(np.hypot(c[2], c[3]), 1e-6)
        nx, ny = c[2] / ln, c[3] / ln
        d = s - q
        return np.stack((c[0] + nx * u + ny * d, c[1] + ny * u - nx * d), -1)

    def quads(self, s0, s1, u0, u1):
        """Rectangles between s0..s1 and u0..u1 (arrays): array [m, 4, 2]."""
        return np.stack((self.xy(s0, u0), self.xy(s0, u1), self.xy(s1, u1), self.xy(s1, u0)), -2)

    def band(self, s0, s1, u, width):
        """Unbroken line from s0 to s1 at the offset u from the middle of the carriageway."""
        s = np.concatenate(([s0], self.s[(self.s > s0 + 0.2) & (self.s < s1 - 0.2)], [s1]))
        c = u + self.middle(s)
        return np.vstack((self.xy(s, c - width / 2), self.xy(s, c + width / 2)[::-1]))


class Marks:
    """Growing list of painted polygons."""

    def __init__(self):
        self.ring, self.kind, self.color, self.width = [], [], [], []

    def add(self, ring, kind, color="white", width=LINE):
        self.ring.append(np.asarray(ring))
        self.kind.append(kind)
        self.color.append(color)
        self.width.append(width)

    def many(self, rings, *a, **k):
        for r in rings:
            self.add(r, *a, **k)

    def drop(self, gone):
        """Remove the marks with a True in `gone`."""
        for v in (self.ring, self.kind, self.color, self.width):
            v[:] = [x for x, g in zip(v, gone) if not g]


# ---------------------------------------------------------------- symbols, drawn in a box: x to the right, y forward

def _stroke(points, w):
    return shapely.buffer(shapely.linestrings(points), w / 2, cap_style="flat", join_style="mitre")


def _pieces(shapes):
    """Union cut into parts without holes."""
    g = shapely.union_all(shapes)
    out = []
    for p in shapely.get_parts(g):
        if shapely.get_num_interior_rings(p):
            x = shapely.get_coordinates(shapely.centroid(shapely.polygons(shapely.get_interior_ring(p, 0))))[0, 0]
            e0, n0, e1, n1 = p.bounds
            for half in (shapely.box(e0 - 1, n0 - 1, x, n1 + 1), shapely.box(x, n0 - 1, e1 + 1, n1 + 1)):
                out.extend(_pieces([shapely.intersection(p, half)]))
        elif p.geom_type == "Polygon" and p.area > 1e-3:
            out.append(shapely.get_coordinates(shapely.get_exterior_ring(p)))
    return out


def _arrow(turns):
    """Lane arrow, 4 m long, for a set of directions."""
    parts = [_stroke([(0, 0), (0, 2.0)], 0.15)]
    if "through" in turns:
        parts += [_stroke([(0, 1.9), (0, 2.8)], 0.15), shapely.polygons([(-0.28, 2.7), (0.28, 2.7), (0, 4.0)])]
    for name, m in (("right", 1), ("left", -1)):
        if name in turns or f"sharp_{name}" in turns:
            parts += [_stroke([(0, 1.2), (0, 1.9), (0.42 * m, 2.35)], 0.15),
                      shapely.polygons([(0.25 * m, 2.75), (0.55 * m, 1.85), (0.95 * m, 2.75)])]
        elif f"slight_{name}" in turns:
            parts += [_stroke([(0, 1.6), (0, 2.0), (0.3 * m, 2.7)], 0.15),
                      shapely.polygons([(0.02 * m, 2.85), (0.56 * m, 2.55), (0.62 * m, 3.7)])]
    return _pieces(parts)


LETTER = {"B": [[(0, 0), (0, 1), (.8, 1), (.8, .55), (0, .5)], [(0, .5), (.9, .5), (.9, 0), (0, 0)]],
          "U": [[(0, 1), (0, 0), (.9, 0), (.9, 1)]],
          "S": [[(.9, 1), (0, 1), (0, .52), (.9, .48), (.9, 0), (0, 0)]],
          "Z": [[(0, 1), (.9, 1), (0, 0), (.9, 0)]]}


def _word(text, height=2.4, width=0.42, gap=0.16):
    """Word across the lane, readable for the driver."""
    total = len(text) * width + (len(text) - 1) * gap
    out = []
    for i, ch in enumerate(text):
        x0 = -total / 2 + i * (width + gap)
        out += _pieces([_stroke([(x0 + x * width, y * height) for x, y in line], 0.11) for line in LETTER[ch]])
    return out


def _bike():
    ring = [shapely.difference(shapely.buffer(shapely.Point(x, 0.38), 0.32), shapely.buffer(shapely.Point(x, 0.38), 0.24))
            for x in (-0.42, 0.42)]
    frame = [_stroke(c, 0.07) for c in ([(-0.42, 0.38), (-0.15, 0.95), (0.28, 0.95), (0.0, 0.38), (-0.42, 0.38)],
                                        [(0.42, 0.38), (0.24, 1.2), (0.05, 1.2)], [(0.0, 0.38), (-0.2, 1.1)],
                                        [(-0.34, 1.1), (-0.06, 1.1)])]
    return [r * np.array([1.0, 1.25]) for r in _pieces(ring + frame)]


BIKE, BUSZ = _bike(), _word("BUSZ")
CHEVRON = [shapely.get_coordinates(_stroke([(-0.4, y), (0, y + 0.35), (0.4, y)], 0.12))[:-1] for y in (1.75, 2.05)]


def place(f, symbol, s, u, direction):
    """Symbol with its lower edge at s, centred on the offset u, seen by traffic of the given direction (1 or -1)."""
    return [f.xy(s + direction * r[:, 1], u - direction * r[:, 0]) for r in symbol]


# ---------------------------------------------------------------- what happens at the nodes

def turn_sets(t, direction, lanes):
    """List of sets of turns, one for each lane from left to right as the driver sees them."""
    v = t.get("turn:lanes:forward" if direction > 0 else "turn:lanes:backward")
    if v is None and direction > 0:
        v = t.get("turn:lanes")
    if v is None:
        return None
    sets = [set(x.split(";")) - {"", "none"} for x in v.split("|")]
    return sets if len(sets) == lanes else None


class Nodes:
    """Crossings, signals and stop signs, looked up by position."""

    def __init__(self, osm, blocks):
        self.tag = {}
        for _, g, t in osm["node"]:
            if t.get("highway") in ("crossing", "traffic_signals", "stop", "give_way"):
                self.tag[tuple(ground_net.node_key(shapely.get_coordinates(g))[0].tolist())] = t
        self.arms, self.foot = {}, {}
        for i, b in enumerate(blocks):
            if b["kind"] == "street" or b["kind"] == "service":
                for end in (0, 1):
                    self.arms.setdefault(self.key(b["raw"][-end]), []).append((i, end))
            elif b["kind"] in ("foot", "cycle", "walk"):
                raw = b["raw"]
                for q, k in enumerate(ground_net.node_key(raw).tolist()):
                    if tuple(k) in self.tag:
                        d = raw[min(q + 1, len(raw) - 1)] - raw[max(q - 1, 0)]
                        crossing = "crossing" in (b["tags"].get("footway"), b["tags"].get("cycleway"),
                                                  b["tags"].get("path"))
                        if crossing or tuple(k) not in self.foot:
                            self.foot[tuple(k)] = d / max(np.hypot(*d), 1e-6)

    @staticmethod
    def key(c):
        return tuple(ground_net.node_key(c)[0].tolist())

    def zebra(self, key):
        """'signal', 'free' or None when there is no painted crossing."""
        t = self.tag.get(key)
        if t is None:
            return None
        mark, kind = t.get("crossing:markings", ""), t.get("crossing", "")
        is_crossing = t["highway"] == "crossing" or bool(kind)
        if not is_crossing or mark == "no" or kind in ("unmarked", "informal", "no"):
            return None
        if mark and "zebra" not in mark and mark != "yes":
            return None
        if not mark and kind not in ("traffic_signals", "uncontrolled", "marked", "zebra", "controlled"):
            return None
        return "signal" if "signals" in kind or t["highway"] == "traffic_signals" else "free"


# ---------------------------------------------------------------- one street block

def lanes_of(b, f):
    """Strips from left to right with offsets from the middle of the carriageway: list of (what, left, right)."""
    layout, known = strip_layout(b["tags"])
    width = float(np.median(f.kL + f.kR)) - 2 * GUTTER
    w = np.array([x[1] for x in layout])
    drive = np.array([x[0] in ("back", "forward") for x in layout])
    spare = width - w.sum()
    if spare < 0:
        w = w * width / w.sum()
    elif b["how"] == "tag" or spare < 1.6:
        w[drive] = np.minimum(w[drive] + spare / drive.sum(), np.maximum(LANE_MAX, w[drive]))
    left = w.sum() / 2
    out = []
    for (what, _), x in zip(layout, w):
        out.append((what, left, left - x))
        left -= x
    return out, known, spare


def end_gap(blocks, nodes, i, end, direction_of):
    """How far from its end the lines of a block stop, and whether a real junction is there."""
    b = blocks[i]
    arms = [a for a in nodes.arms.get(nodes.key(b["raw"][-end]), []) if a != (i, end)]
    streets = [a for a in arms if blocks[a[0]]["kind"] == "street"]
    if len(streets) < 2:
        return (0.0, False) if streets else (2.0, False)
    d = direction_of(i, end)
    rank = RANK.get(highway_class(b["tags"]), 0)
    gap, crossing_rank, straight = 0.0, 0, False
    for j, e in streets:
        o = blocks[j]
        dj = direction_of(j, e)
        r = RANK.get(highway_class(o["tags"]), 0)
        if d @ dj < -0.85:
            straight = straight or r >= rank
            continue
        crossing_rank = max(crossing_rank, r)
        sin = max(abs(d[0] * dj[1] - d[1] * dj[0]), 0.35)
        gap = max(gap, float(np.median(o["kL"] + o["kR"])) / 2 / sin)
    if straight and crossing_rank < rank and crossing_rank <= 2 and nodes.tag.get(nodes.key(b["raw"][-end])) is None:
        return 0.0, False                    # a side street does not interrupt the lines of the main road
    return min(gap + 1.0, 22.0), True


def cut(intervals, a, b):
    """Remove a..b from a list of intervals."""
    out = []
    for x, y in intervals:
        if b <= x or a >= y:
            out.append((x, y))
            continue
        if a > x:
            out.append((x, a))
        if b < y:
            out.append((b, y))
    return [(x, y) for x, y in out if y - x > 0.8]


def dashes(marks, f, a, b, u, pattern, solid, kind, color="white", width=LINE):
    """Line from a to b: unbroken inside the `solid` intervals, dashed elsewhere."""
    rest = [(a, b)]
    for x, y in solid:
        x, y = max(x, a), min(y, b)
        if y - x > 1.0:
            marks.add(f.band(x, y, u, width), kind, color, width)
            rest = cut(rest, x, y)
    on, off = pattern
    for x, y in rest:
        n = int((y - x + off) // (on + off))
        if n < 1:
            continue
        pad = (y - x - n * on - (n - 1) * off) / 2
        s0 = x + pad + np.arange(n) * (on + off)
        c = u + f.middle(s0 + on / 2)
        marks.many(f.quads(s0, s0 + on, c - width / 2, c + width / 2), kind, color, width)


def zebra(marks, f, s, slope, length):
    """Stripes along the traffic, across the whole carriageway. `slope`: metres along per metre to the left."""
    kl, kr = np.interp(s, f.s, f.kL), np.interp(s, f.s, f.kR)
    n = int((kl + kr - 0.2) // (2 * ZEBRA_STRIPE))
    if n < 2:
        return
    u0 = (kl - kr) / 2 - (n - 0.5) * ZEBRA_STRIPE + np.arange(n) * 2 * ZEBRA_STRIPE
    u1 = u0 + ZEBRA_STRIPE
    a, b = s + slope * u0, s + slope * u1
    h = length / 2
    marks.many(np.stack((f.xy(a - h, u0), f.xy(b - h, u1), f.xy(b + h, u1), f.xy(a + h, u0)), -2), "zebra",
               width=ZEBRA_STRIPE)


def street_marks(marks, blocks, i, nodes, direction_of, bays):
    b = blocks[i]
    t = b["tags"]
    cls = highway_class(t)
    if t.get("surface", "asphalt") not in ("asphalt", "concrete", "paved", "concrete:plates", "chipseal"):
        return
    f = Frame(b)
    strips, known, spare = lanes_of(b, f)
    length = f.length
    keys = [tuple(k) for k in ground_net.node_key(b["raw"]).tolist()]
    pos = shapely.line_locate_point(shapely.linestrings(b["p"]), shapely.points(b["raw"]))
    gap0, junction0 = end_gap(blocks, nodes, i, 0, direction_of)
    gap1, junction1 = end_gap(blocks, nodes, i, 1, direction_of)
    zebras = [(float(s), nodes.zebra(k)) for k, s in zip(keys, pos) if nodes.zebra(k)]
    half = ZEBRA_LENGTH / 2
    short0 = junction0 or any(s < 1 for s, _ in zebras)
    short1 = junction1 or any(s > length - 1 for s, _ in zebras)
    drive = [x for x in strips if x[0] in ("back", "forward")]
    back, forward = [x for x in drive if x[0] == "back"], [x for x in drive if x[0] == "forward"]

    # ---- stop lines: where, for which direction, unbroken or not
    stops, inside = [], set()                    # inside: directions that lead from a zebra into a large junction
    for k, s in zip(keys, pos):
        tag = nodes.tag.get(k)
        if tag is None or tag["highway"] not in ("traffic_signals", "stop", "give_way"):
            continue
        if len(nodes.arms.get(k, [])) > 1 and min(s, length - s) < 1.0:
            ends = "first" if s < 1.0 else "last"            # the line belongs to the block that leads to the node
        else:
            ends = None
        d = tag.get("traffic_signals:direction") or tag.get("direction")
        if d not in ("forward", "backward", "both"):
            if tag["highway"] == "traffic_signals":
                continue
            d = "forward" if s > length / 2 or t.get("oneway") == "yes" else "backward"
        for name, sign in (("forward", 1), ("backward", -1)):
            if d in (name, "both") and ends != ("first" if sign > 0 else "last"):
                stops.append([float(s), sign, tag["highway"]])
    for s, how in zebras:
        for sign, there in ((1, forward), (-1, back)):
            if how != "signal" or not there:
                continue
            room = s if sign > 0 else length - s
            if room < MOUTH and (junction0 if sign > 0 else junction1):
                continue                         # traffic that leaves the junction does not stop here
            if room > 6 and not any(d == sign and -1 < (s - x) * sign < 15 for x, d, _ in stops):
                stops.append([s, sign, "traffic_signals"])
    for end, junction, gap, sign, there in ((0, junction0, gap0, -1, back), (1, junction1, gap1, 1, forward)):
        tag = nodes.tag.get(keys[-end])
        s = length if end else 0.0
        if junction and length < INSIDE and any(how == "signal" and abs(x - (length - s)) < 1 for x, how in zebras) \
                and not any(abs(x - s) < 1 for x, _ in zebras):
            stops = [q for q in stops if q[1] != sign or abs(q[0] - s) > 25]
            inside.add(sign)
        elif junction and there and tag and tag["highway"] == "traffic_signals" and not tag.get("traffic_signals:direction"):
            if not any(d == sign and abs(x - s) < 30 for x, d, _ in stops):
                stops.append([s - sign * gap, sign, "traffic_signals"])
    for q in stops:                              # not on a zebra but before it
        for s, _ in zebras:
            if abs(q[0] - s) < half + STOP_BEFORE_ZEBRA + STOP:
                q[0] = s - q[1] * (half + STOP_BEFORE_ZEBRA + STOP / 2)
    if drive and b["kind"] == "street":
        for s, sign, how in stops:
            there = forward if sign > 0 else back
            if not there or not -1 < s < length + 1 or (cls not in MAIN and how == "traffic_signals" and not zebras
                                                      and b["w"] < 4):
                continue
            c = float(f.middle(s))
            u0, u1 = there[-1][2] + c, there[0][1] + c
            if how == "give_way":
                n = max(int((u1 - u0) // 1.0), 1)
                x = u0 + (u1 - u0 - (n - 0.5)) / 2 + np.arange(n)
                marks.many(f.quads(np.full(n, s - STOP / 2), np.full(n, s + STOP / 2), x, x + 0.5), "give_way",
                           width=STOP)
            else:
                marks.add(f.quads(s - STOP / 2, s + STOP / 2, u0 + LINE / 2, u1 - LINE / 2), "stop", width=STOP)

    # ---- intervals in which there may be lines
    a, z = gap0, length - gap1
    room = [] if (short0 and short1 and length < MOUTH) or z - a < 4 else [(a, z)]
    for s, _ in zebras:
        room = cut(room, s - half - 0.3, s + half + 0.3)
    for s, sign, _ in stops:
        end = length if sign > 0 else 0.0
        if abs(end - s) < 25:
            room = cut(room, *sorted((s - 0.3 * sign, end)))
    solid_f = [(s - SOLID_BEFORE["stop"], s) for s, d, _ in stops if d > 0]
    solid_b = [(s, s + SOLID_BEFORE["stop"]) for s, d, _ in stops if d < 0]
    near_zebra = [(s - SOLID_BEFORE["zebra"], s + SOLID_BEFORE["zebra"]) for s, how in zebras if how == "free"]

    fast = cls in ("motorway", "trunk") or (number(t.get("maxspeed"), 50) >= 70)
    pattern = DASH["fast" if fast else "town"]
    marked = t.get("lane_markings") != "no" and (cls in MAIN or t.get("lane_markings") == "yes"
                                                 or (cls == "unclassified" and known and len(drive) > 2))
    town_width = float(np.median(f.kL + f.kR))
    psv = psv_lanes(t, len(forward))
    for x, y in room:
        for (what0, _, u), (what1, _, _) in zip(strips[:-1], strips[1:]):
            pair = {what0, what1}
            if pair == {"back", "forward"}:
                if marked and town_width >= MIN_MARKED:
                    double = len(drive) >= 4
                    if double:
                        for du in (-LINE, LINE):
                            marks.add(f.band(x, y, u + du, LINE), "centre")
                    else:
                        dashes(marks, f, x, y, u, pattern, solid_f + solid_b + near_zebra, "centre")
            elif pair <= {"back", "forward"}:
                if marked:
                    dashes(marks, f, x, y, u, pattern, (solid_f if what0 == "forward" else solid_b) + near_zebra, "lane")
            elif "cycle" in pair:
                if open_lane(t):
                    dashes(marks, f, x, y, u, (1.0, 1.0), [], "cycle")
                elif pair != {"cycle", "park"}:
                    dashes(marks, f, x, y, u, (1.0, 1.0), [(x + 6, y - 6)], "cycle", "yellow")
        if fast and marked and cls in ("motorway", "trunk", "primary"):
            for u in (strips[0][1], strips[-1][2]):
                marks.add(f.band(x, y, u, 0.15), "edge", width=0.15)
        symbols(marks, f, x, y, strips, t, forward, psv)
    if marked or stops:
        for sign, there in ((1, forward), (-1, back)):
            if sign in inside:
                continue
            arrows(marks, f, t, sign, there, stops, zebras, gap1 if sign > 0 else gap0, junction1 if sign > 0 else junction0)
    side_bays(marks, bays, f, t, strips, a, z, zebras)


def open_lane(t):
    """A cycle lane that cars may use when there is no other way: white, not yellow."""
    return "advisory" in (t.get("cycleway:right:lane"), t.get("cycleway:both:lane"), t.get("cycleway:left:lane"))


def psv_lanes(t, forward):
    """Indices of the lanes along the way (from the left) that belong to buses."""
    v = t.get("psv:lanes:forward") or t.get("psv:lanes") or t.get("bus:lanes")
    if v:
        lanes = [x == "designated" for x in v.split("|")]
        if len(lanes) == forward:
            return [i for i, x in enumerate(lanes) if x]
    if (number(t.get("lanes:psv")) or number(t.get("lanes:psv:forward"))) and forward > 1:
        return [forward - 1]
    return []


def symbols(marks, f, x, y, strips, t, forward, psv):
    """BUSZ and bicycle signs, and the wide line beside a bus lane."""
    n = int((y - x) // SYMBOL_EVERY)
    at = x + (y - x) * (np.arange(n + 1) + 0.5) / (n + 1) if y - x > 14 else []
    for i in psv:
        what, left, right = forward[i]
        if i > 0:
            dashes(marks, f, x, y, left, (3.0, 1.5), [], "bus", width=WIDE)
        for s in at:
            marks.many(place(f, BUSZ, s, (left + right) / 2 + f.middle(s), 1), "text", width=0.0)
    for what, left, right in strips:
        if what == "cycle":
            sign = 1 if (left + right) / 2 < 0 or t.get("oneway") == "yes" else -1
            for s in at:
                marks.many(place(f, BIKE, s, (left + right) / 2 + f.middle(s), sign), "bike",
                           "white" if open_lane(t) else "yellow", 0.0)
    for side, sign in (("right", 1), ("left", -1)):
        v = per_side(t, "cycleway", side) or (t.get("cycleway") if side == "right" else None)
        if v == "shared_lane" and y - x > 14:
            drive = [q for q in strips if q[0] in ("back", "forward")]
            u = drive[-1][2] + 0.9 if side == "right" else drive[0][1] - 0.9
            if side == "left" and t.get("oneway") == "yes" and t.get("oneway:bicycle") != "no":
                sign = -1
            for s in at:
                marks.many(place(f, BIKE + CHEVRON, s, u + f.middle(s), sign), "bike", width=0.0)


def arrows(marks, f, t, sign, there, stops, zebras, gap, junction):
    sets = turn_sets(t, sign, len(there))
    if not sets or f.length < 12:
        return
    end = f.length if sign > 0 else 0.0
    at = [s for s, d, _ in stops if d == sign and abs(end - s) < 30]
    if at:
        base = min(at) if sign > 0 else max(at)
    elif junction or zebras:
        base = end - sign * max(gap, 3.0)
    else:
        return
    lanes = there if sign > 0 else there[::-1]
    for back_by in (7.0, 27.0):
        s = base - sign * back_by
        if not 1.0 < s < f.length - 1.0 or any(abs(s + sign * 2 - z) < 5 for z, _ in zebras):
            continue
        for lane, turns in zip(lanes, sets):
            if turns & {"left", "right", "through", "slight_left", "slight_right", "sharp_left", "sharp_right"}:
                marks.many(place(f, _arrow_cached(frozenset(turns)), s, (lane[1] + lane[2]) / 2 + f.middle(s), sign),
                           "arrow", width=0.0)


_ARROWS = {}


def _arrow_cached(turns):
    if turns not in _ARROWS:
        _ARROWS[turns] = _arrow(turns)
    return _ARROWS[turns]


def side_bays(marks, bays, f, t, strips, a, z, zebras):
    """Parking along the kerb: lines between slanted and upright bays, and a list of places for parked cars."""
    for side, sign, strip in (("left", 1, strips[0]), ("right", -1, strips[-1])):
        if strip[0] != "park":
            continue
        pos, ori = parking_tag(t, side)
        travel = 1 if side == "right" or t.get("oneway") == "yes" else -1
        x, y = max(a, 5.0), min(z, f.length - 5.0)           # no parking within 5 m of a junction or a crossing
        free = [(x, y)] if y - x > 5 else []
        for s, _ in zebras:
            free = cut(free, s - 7, s + 7)
        wide, angle = BAY[ori]
        depth = abs(strip[1] - strip[2])
        pitch = wide / np.sin(np.radians(angle)) if angle else wide
        lean = -travel * depth / np.tan(np.radians(angle)) if 0 < angle < 89 else 0.0   # inner end against the kerb end
        for x, y in free:
            n = int((y - x) // pitch)
            if n < 1:
                continue
            s = x + (y - x - n * pitch) / 2 + np.arange(n + 1) * pitch
            mid = s[:-1] + pitch / 2
            k = f.kL if sign > 0 else f.kR
            at, at_mid = np.interp(s, f.s, k) * sign, np.interp(mid, f.s, k) * sign
            if angle:
                w = LINE / 2 / np.sin(np.radians(angle))
                inner = at - sign * (depth - 0.1)
                marks.many(np.stack((f.xy(s - w, at), f.xy(s + w, at), f.xy(s + w + lean, inner),
                                     f.xy(s - w + lean, inner)), -2), "bay")
                nose, tail = f.xy(mid, at_mid), f.xy(mid + lean, at_mid - sign * depth)
            else:
                u = at_mid - sign * (0.1 if pos == "half_on_kerb" else 1.05)
                nose, tail = f.xy(mid + travel, u), f.xy(mid - travel, u)
            d = (nose - tail) / np.maximum(np.hypot(*(nose - tail).T), 1e-6)[:, None]
            bays.append(np.column_stack(((nose + tail) / 2, d, np.full(n, BAY_KIND[ori]),
                                         np.full(n, float(pos == "half_on_kerb")))))


# ---------------------------------------------------------------- other surfaces

def lot_marks(marks, bays, aisles, spaces, lots):
    """Bays beside the aisles of car parks, and single mapped bays."""
    for g in spaces:
        c = shapely.get_coordinates(shapely.get_exterior_ring(g))
        for p, q in zip(c[:-1], c[1:]):
            d = q - p
            ln = np.hypot(*d)
            if ln > 0.6:
                n = np.array([-d[1], d[0]]) / ln * LINE / 2
                marks.add(np.array([p - n, q - n, q + n, p + n]), "bay")
        a, b, c = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:3]
        long_, short = sorted((b - a, c - b), key=lambda v: -np.hypot(*v))
        if 1.8 < np.hypot(*short) < 3.8 and 4.0 < np.hypot(*long_) < 7.0:
            d = long_ / np.hypot(*long_)
            bays.append(np.array([[*(a + c) / 2, *d, BAY_KIND["lot"], 0.0]]))
    tree = shapely.STRtree(lots)
    taken = shapely.STRtree(spaces) if len(spaces) else None
    wide, deep = CAR_BAY
    stalls, lines_of, frames = [], [], []
    for b in aisles:
        f = Frame(b)
        n = int((f.length - 6) // wide)
        if n < 2:
            continue
        s = (f.length - n * wide) / 2 + np.arange(n + 1) * wide
        for sign, k in ((1, f.kL), (-1, f.kR)):
            u = np.interp(s, f.s, k) * sign
            near, far = f.xy(s, u), f.xy(s, u + sign * deep)
            lines = shapely.linestrings(np.stack((near, far), 1))
            i, _ = tree.query(shapely.line_interpolate_point(lines, 0.9, normalized=True), predicate="intersects")
            ok = np.zeros(n + 1, bool)
            ok[i] = True
            if taken is not None:
                i, _ = taken.query(lines, predicate="intersects")
                ok[i] = False
            # in a bend the bays would open like a fan or run into each other
            gaps = np.stack([np.hypot(*np.diff(c, axis=0).T) for c in (near, far)])
            fits = ok[:-1] & ok[1:] & (gaps.min(0) > 0.85 * wide) & (gaps.max(0) < 1.25 * wide)
            quads = f.quads(s - LINE / 2, s + LINE / 2, u, u + sign * deep)
            for i in np.flatnonzero(fits):
                stalls.append(np.array([near[i], near[i + 1], far[i + 1], far[i]]))
                lines_of.append([(len(frames), i), (len(frames), i + 1)])
            frames.append(quads)
    if not stalls:
        return
    # bays of two aisles that lie across each other: the first one stays
    small = shapely.buffer(shapely.make_valid(shapely.polygons(np.array(stalls))), -0.25)
    i, j = shapely.STRtree(small).query(small, predicate="intersects")
    keep = np.ones(len(stalls), bool)
    for a, b in sorted(zip(i[i < j].tolist(), j[i < j].tolist())):
        if keep[a] and keep[b]:
            keep[b] = False
    painted = sorted({x for k in np.flatnonzero(keep) for x in lines_of[k]})
    marks.many([frames[q][i] for q, i in painted], "bay")
    st = np.array(stalls)[keep]
    tail, nose = st[:, :2].mean(1), st[:, 2:].mean(1)
    d = (nose - tail) / np.hypot(*(nose - tail).T)[:, None]
    bays.append(np.column_stack(((nose + tail) / 2, d, np.full(len(st), BAY_KIND["lot"]), np.zeros(len(st)))))


def hidden_words(marks, reach=4.0):
    """The word BUSZ of a bus lane where the yellow BUSZ of a bus stop stands: True for all its letters."""
    text = np.flatnonzero(np.array(marks.kind) == "text")
    yellow = np.array([marks.color[k] == "yellow" for k in text], bool)
    gone = np.zeros(len(marks.ring), bool)
    if not yellow.any() or yellow.all():
        return gone
    at = np.array([marks.ring[k].mean(0) for k in text])
    white, at_white = text[~yellow], shapely.points(at[~yellow])
    hit = np.zeros(len(white), bool)
    hit[shapely.STRtree(shapely.points(at[yellow])).query(at_white, predicate="dwithin", distance=reach)[0]] = True
    c = shapely.get_coordinates(at_white)
    new = np.concatenate(([True], (np.diff(white) > 1) | (np.hypot(*np.diff(c, axis=0).T) > 3.0)))
    word = np.cumsum(new) - 1                                    # letters painted one after the other, close together
    gone[white[np.bincount(word, hit)[word] > 0]] = True
    return gone


def bus_stop_marks(marks, stops, blocks, tree, index):
    """Yellow frame with the word BUSZ along the kerb at every bus stop."""
    pts = shapely.points(stops)
    j = tree.query_nearest(pts, max_distance=14.0, all_matches=False)
    done = {}
    for a, k in zip(*j):
        b = blocks[index[k]]
        f = Frame(b)
        s = float(shapely.line_locate_point(tree.geometries[k], pts[a]))
        c = f.xy(s, 0.0)
        n = np.array([np.interp(s, f.s, f.n[:, 0]), np.interp(s, f.s, f.n[:, 1])])
        left = float((stops[a] - c) @ n) > 0
        oneway = b["tags"].get("oneway") == "yes"
        sign = 1 if left else -1
        travel = 1 if oneway or not left else -1
        kerb = f.kL if left else f.kR
        # 20 m of road that ends a little after the stop pole
        s1, s0 = s + travel * 3.0, s - travel * 17.0
        lo, hi = max(min(s0, s1), 2.0), min(max(s0, s1), f.length - 2.0)
        if hi - lo < 9 or any(lo < y + 1.0 and x - 1.0 < hi for x, y in done.get((k, left), [])):
            continue                                             # beside each other, not on top of each other
        done.setdefault((k, left), []).append((lo, hi))
        u0 = np.interp((lo, hi), f.s, kerb) * sign
        wide = min(2.7, float(np.median(f.kL + f.kR)) / 2)
        x = np.concatenate(([lo], f.s[(f.s > lo + 0.3) & (f.s < hi - 0.3)], [hi]))
        edge = np.interp(x, f.s, kerb) * sign - sign * wide
        marks.add(np.vstack((f.xy(x, edge), f.xy(x, edge + sign * LINE)[::-1])), "bus_stop", "yellow")
        for q, u in ((lo, u0[0]), (hi, u0[1])):
            marks.add(f.quads(q - LINE / 2, q + LINE / 2, u - sign * wide, u - sign * 0.1), "bus_stop", "yellow")
        mid = (lo + hi) / 2
        um = np.interp(mid, f.s, kerb) * sign - sign * wide / 2
        marks.many(place(f, BUSZ, mid - travel * 1.2, um, travel), "text", "yellow", 0.0)


def path_marks(marks, b):
    """The yellow line between walkers and cyclists."""
    t = b["tags"]
    if b["kind"] == "cycle" and t.get("segregated") == "yes" and b["s"][-1] > 4 \
            and "crossing" not in (t.get("cycleway"), t.get("footway")):
        f = Frame({**b, "kL": np.ones(len(b["p"])), "kR": np.ones(len(b["p"]))})
        marks.add(f.band(0.0, f.length, 0.0, LINE), "divider", "yellow")


def build(osm, blocks, storey):
    """All markings of the blocks of one storey. Returns (Marks, parking places, index of the block of each mark)."""
    nodes = Nodes(osm, blocks)
    direction = {}

    def direction_of(i, end):
        if (i, end) not in direction:
            b = blocks[i]
            p, s = (b["p"][::-1], b["s"][-1] - b["s"][::-1]) if end else (b["p"], b["s"])
            k = min(max(int(np.searchsorted(s, 8.0)), 1), len(p) - 1)
            d = p[k] - p[0]
            direction[i, end] = d / max(np.hypot(*d), 1e-6)
        return direction[i, end]

    marks, bays, of = Marks(), [], []

    def note(i):
        of.extend([i] * (len(marks.ring) - len(of)))

    seen = set()
    for i, b in enumerate(blocks):
        if b["storey"] != storey:
            continue
        if b["kind"] == "street":
            street_marks(marks, blocks, i, nodes, direction_of, bays)
        elif b["kind"] == "cycle":
            path_marks(marks, b)
        if b["kind"] in ("street", "service"):               # a zebra is painted once, whatever number of blocks meet
            f = None
            for k, c in zip(ground_net.node_key(b["raw"]).tolist(), b["raw"]):
                k = tuple(k)
                arms = nodes.arms.get(k, [])
                if k in seen or not nodes.zebra(k) or len([a for a in arms if blocks[a[0]]["kind"] == "street"]) > 2:
                    continue
                f = f or Frame(b)
                s = float(shapely.line_locate_point(shapely.linestrings(b["p"]), shapely.Point(c)))
                j = min(int(np.searchsorted(f.s, s)), len(f.s) - 1)
                d = nodes.foot.get(k)
                slope = 0.0
                if d is not None:
                    along, across = float(d @ f.t[j]), float(d @ f.n[j])
                    slope = float(np.clip(along / across, -0.6, 0.6)) if abs(across) > 0.5 else 0.0
                seen.add(k)
                zebra(marks, f, s, slope, ZEBRA_LENGTH)
        note(i)
    if storey == "ground":
        lots = np.array([g for _, g, t in osm["area"] if t.get("amenity") == "parking"
                         and t.get("parking") not in ("underground", "multi-storey", "rooftop")], object)
        spaces = np.array([p for _, g, t in osm["area"] if t.get("amenity") == "parking_space"
                           and t.get("parking") not in ("underground", "multi-storey")
                           and number(t.get("layer", "0"), 0) >= 0 for p in shapely.get_parts(g)], object)
        lot_marks(marks, bays, [b for b in blocks if b["kind"] == "aisle" and b["storey"] == "ground"], spaces, lots)
        index = [i for i, b in enumerate(blocks) if b["kind"] == "street" and b["storey"] == "ground"]
        tree = shapely.STRtree(np.array([shapely.linestrings(blocks[i]["p"]) for i in index], object))
        stops = np.array([shapely.get_coordinates(g)[0] for _, g, t in osm["node"] if t.get("highway") == "bus_stop"])
        bus_stop_marks(marks, stops, blocks, tree, index)
        note(-1)
        gone = hidden_words(marks)
        marks.drop(gone)
        of = np.array(of)[~gone]
    return marks, (np.vstack(bays) if bays else np.zeros((0, 6))), np.array(of)
