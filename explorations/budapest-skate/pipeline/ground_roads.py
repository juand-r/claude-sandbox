"""Step 4 of the ground partition: kerb lines, pavements and plot lines beside every street block.

For each block of ground_net the distances of three lines from the centre line are found on both sides:
  k  kerb (edge of the carriageway)
  p  outer edge of the pavement (house front, fence, or a strip of normal width); NaN when there is none
  q  plot line, where private ground begins; NaN when it is not known
  g  inner edge of the pavement where a strip of grass lies between it and the kerb (ground_sides.py), else None
The width comes from the width tag, else from the tags for lanes, parking and cycle lanes, else from the free
space between the houses or fences. Mapped lawns, parking bays, platforms and kerbs near the computed line pull
the kerb onto them. Corners between two streets get a kerb radius.
Result: BUILD/ground_cache/roads.pkl.
"""
import pickle

import numpy as np
import shapely

import ground_net
import ground_osm
import ground_sides
from common import BUILD
from ground_net import CACHE, number, solid_building

ROADS_CACHE = CACHE / "roads.pkl"

LANE = {"motorway": 3.75, "trunk": 3.5, "primary": 3.3, "secondary": 3.2, "tertiary": 3.1, "unclassified": 3.0,
        "residential": 2.9, "living_street": 2.6, "busway": 3.5, "service": 3.2}
MAIN = {"motorway", "trunk", "primary", "secondary", "tertiary"}
RANK = {"motorway": 7, "trunk": 6, "primary": 5, "secondary": 4, "tertiary": 3, "busway": 2, "unclassified": 2,
        "residential": 2, "living_street": 1}
GUTTER = 0.25                 # free strip between the outer lane line and the kerb
PARKING_LANE = {"parallel": 2.05, "diagonal": 4.6, "perpendicular": 5.0}
HALF_ON_KERB = 1.1            # part of a car that stands on the carriageway
CYCLE_LANE = 1.5
DENSE_REACH = 14.0            # in the dense town a house front this near to the kerb closes the pavement
OPEN_REACH = 4.0              # elsewhere it has to be this near, otherwise there is a front garden
DENSE = 0.25                  # share of built-up ground from which on a place counts as dense town
END_ZONE = 9.0                # samples this near to a junction are not used to measure a street
SIDEWALK_STRIP = {True: 2.2, False: 1.6}   # pavement width without other evidence: main streets, others
VERGE_MAX = 2.0               # widest strip of grass between pavement and a guessed plot line
HOUSE_SETBACK = 3.5           # guessed distance from the plot line to a detached house
MIN_PAVEMENT = 0.9
KERB_RADIUS = {0: 1.5, 1: 4.0, 2: 5.0, 3: 6.0, 4: 8.0, 5: 8.0, 6: 10.0, 7: 10.0}

TRAM_HALF = 1.6                 # half width of the bed of one tram track

RAMP = 0.35                     # rise over run: a footway from one junction to the next that climbs more steeply is a flight of steps
STEEPEST = 0.19, 0.16           # height and depth of the steps where there is no room for usual ones (pack_lines.flight draws nothing below 0.15)
ALONG = 12.0                    # metres: a flight that lies on a carriageway for longer runs along the street
LOOSE = {"ground", "dirt", "earth", "grass", "rock", "gravel", "fine_gravel", "pebblestone", "compacted", "unpaved", "woodchips"}

SERVICE_WIDTH = {"service": 3.6, "driveway": 3.0, "aisle": 5.6, "track": 2.6}


# ---------------------------------------------------------------- reading the tags

def per_side(t, key, side):
    return t.get(f"{key}:{side}") or t.get(f"{key}:both")


def sidewalk_tag(t, side):
    """'yes', 'no', 'separate' or None."""
    v = per_side(t, "sidewalk", side)
    if v:
        return v if v in ("no", "separate") else "yes"
    m = t.get("sidewalk")
    if m in ("both", "yes"):
        return "yes"
    if m in ("left", "right"):
        return "yes" if m == side else "no"
    if m in ("no", "none"):
        return "no"
    return m if m == "separate" else None


def parking_tag(t, side):
    """(position, orientation) of on-street parking; position None when nothing is known."""
    pos = per_side(t, "parking", side)
    ori = per_side(t, f"parking:{side}", "orientation") or t.get(f"parking:{side}:orientation") \
        or t.get("parking:both:orientation") or "parallel"
    old = per_side(t, "parking:lane", side)
    if pos is None and old:
        pos, ori = ("lane", old) if old in PARKING_LANE else ("no", "parallel")
    return pos, ori if ori in PARKING_LANE else "parallel"


def highway_class(t):
    h = t["highway"].removesuffix("_link")
    return h if h in LANE else "service"


def strip_layout(t):
    """Strips of the carriageway from the left kerb to the right kerb: list of (what, width).

    what: 'park', 'cycle', 'back' (lane against the way), 'forward' (lane along the way).
    """
    cls = highway_class(t)
    oneway = t.get("oneway", "no") not in ("no",) or t.get("junction") == "roundabout"
    lanes = number(t.get("lanes"))
    lw = LANE[cls]
    back = number(t.get("lanes:backward"))
    forward = number(t.get("lanes:forward"))
    if lanes is None and back is not None and forward is not None:
        lanes = back + forward
    known = lanes is not None
    if not known:
        lanes = 1 if oneway else 2
    lanes = max(1, int(round(lanes)))
    if oneway:
        back = 0
    elif back is None or back > lanes:
        back = lanes - int(forward) if forward is not None and forward <= lanes else lanes // 2
    back = int(back)
    if lanes == 1:
        w1 = 5.0 if t.get("junction") == "roundabout" else 4.4 if t["highway"].endswith("_link") else lw + 0.6
        core = [("forward", w1 if oneway else max(w1, 3.2))]
    elif not known and cls in ("residential", "living_street", "unclassified", "service"):
        core = [("back", 2.3), ("forward", 2.3)]
    else:
        core = [("back", lw)] * back + [("forward", lw)] * (lanes - back)
    left, right = [], []
    for side, out in (("left", left), ("right", right)):
        pos, ori = parking_tag(t, side)
        if pos in ("lane", "yes", "on_street", "parallel", "shoulder"):
            out.append(("park", PARKING_LANE[ori]))
        elif pos == "half_on_kerb":
            out.append(("park", HALF_ON_KERB))
        cyc = per_side(t, "cycleway", side) or (t.get("cycleway") if side == "right" else None)
        if cyc in ("lane", "opposite_lane"):
            out.append(("cycle", CYCLE_LANE))
    return left + core + right[::-1], known


def parking_known(t):
    return parking_tag(t, "left")[0] is not None or parking_tag(t, "right")[0] is not None


# ---------------------------------------------------------------- measuring a block

def _median(v, reach):
    """Median of the finite values below `reach` and the share of samples that have one."""
    ok = v < reach
    return (float(np.median(v[ok])), float(ok.mean())) if ok.any() else (np.inf, 0.0)


class Net:
    """The network of ground_net with short access to the profiles of one block."""

    def __init__(self):
        d = ground_net.load()
        self.blocks, self.degree, self.prof, self.level = d["blocks"], d["degree"], d["prof"], d["level"]
        self.p, self.t, self.s = d["p"], d["t"], d["s"]
        self.n = np.column_stack((-self.t[:, 1], self.t[:, 0]))

    def view(self, b, name, middle=True):
        a, z = b["first"], b["last"]
        v = self.prof[name][a:z]
        if not middle:
            return v
        s = self.s[a:z]
        m = (s > END_ZONE) & (s < b["length"] - END_ZONE)
        return v[m] if m.sum() >= 2 else v[len(v) // 2:len(v) // 2 + 1]


def tag_width(t, layout_width, drive_width):
    """Width from the width tag when it can be the distance from kerb to kerb, else None."""
    w = number(t.get("width"))
    if w is None or not 2.4 <= w <= 40:
        return None
    parking = layout_width - drive_width
    if w < 0.62 * drive_width:
        return None                      # the width of one lane
    if parking > 1 and w < drive_width + 0.35 * parking:
        return w + parking               # the width between the parked cars
    return w


def block_width(net, b, use_tag=True):
    """Distance from kerb to kerb of a street block, and how it was found."""
    t = b["tags"]
    cls = highway_class(t)
    layout, lanes_known = strip_layout(t)
    drive = sum(w for k, w in layout if k in ("back", "forward")) + 2 * GUTTER
    full = drive + sum(w for k, w in layout if k in ("park", "cycle"))
    if use_tag:
        w = tag_width(t, full, drive)
        if w is not None:
            return w, "tag"
    bl, br = net.view(b, "bldL"), net.view(b, "bldR")
    fl, fr = net.view(b, "fenceL"), net.view(b, "fenceR")
    front = np.minimum(bl, fl) + np.minimum(br, fr)
    canyon, share = _median(front, 26.0)
    fenced = share > 0 and np.median((fl < bl) | (fr < br)) > 0
    if parking_known(t):
        w, how = full, "lanes+parking" if lanes_known else "parking"
    elif share >= 0.4 and not fenced:
        by_front = float(np.clip(0.55 * canyon, 3.4, 8.6))
        if cls in MAIN or (lanes_known and full > by_front):
            w = float(np.clip(0.55 * canyon, full, full + 4.2))   # room for parked cars where the street is wide
        else:
            w = by_front
        how = "fronts"
    elif share >= 0.4 and not lanes_known and cls not in MAIN:
        w, how = float(np.clip(0.47 * canyon, 3.2, 6.0)), "fences"
    else:
        w, how = full, "lanes" if lanes_known else "class"
    if share >= 0.4:
        w = min(w, max(canyon - 2 * MIN_PAVEMENT, 2.6))
    return w, how


def _snap(net, b, side, k0):
    """Shift of the kerb onto mapped objects beside it: parking bays, platforms, kerbs, lawns, the tram bed."""
    best = 0.0
    for name, reach, share in (("kerb", 1.4, 0.3), ("park", 1.4, 0.35), ("plat", 1.3, 0.35), ("green", 1.1, 0.35),
                               ("tram", 1.8, 0.5)):
        v = net.view(b, name + side)
        v = v - TRAM_HALF if name == "tram" else v
        near = np.abs(v - k0) < reach
        if near.mean() >= share and np.median(v[near]) > 1.0:
            best = float(np.median(v[near])) - k0
            break
    return best



def centre_shift(net, b, w):
    """Lateral shift (to the left) that puts the carriageway in the middle between two rows of house fronts."""
    bl, br = net.view(b, "bldL", False), net.view(b, "bldR", False)
    fl, fr = net.view(b, "fenceL", False), net.view(b, "fenceR", False)
    s = net.s[b["first"]:b["last"]]
    ok = (bl < 15) & (br < 15) & (bl < fl) & (br < fr) & (s > 6) & (s < b["length"] - 6)
    if ok.sum() < 3 or ok.mean() < 0.35 or min(net.view(b, "streetL").min(), net.view(b, "streetR").min()) < 15:
        return None
    if min(np.median(net.view(b, "tramL")), np.median(net.view(b, "tramR"))) < 12:
        return None
    d = (bl[ok] - br[ok]) / 2
    x = s[ok] - s[ok].mean()
    use = np.ones(len(d), bool)
    a = c = 0.0
    for _ in range(3):                     # straight line through the shifts, outliers dropped
        c = float(np.median(d[use]))
        a = float((x[use] * (d[use] - c)).sum() / max((x[use] ** 2).sum(), 1.0)) if use.sum() >= 5 else 0.0
        r = np.abs(d - c - a * x)
        use = r < max(0.6, 1.5 * np.median(r))
        if use.sum() < 3:
            return None
    if abs(c) > 1.8:
        return None                        # the street is not symmetric on purpose
    shift = np.clip(c + np.clip(a, -0.02, 0.02) * (s - s[ok].mean()), -1.4, 1.4)
    return shift


def strip_width(t, side, main):
    return number(t.get(f"sidewalk:{'left' if side == 'L' else 'right'}:width")) or SIDEWALK_STRIP[main]


def side_lines(net, b, side, k, sides):
    """Outer pavement edge p, plot line q along one side of a street block (arrays over its samples), its kind, and where a strip of
    grass lies between the pavement and the kerb (ground_sides.py) the inner pavement edge, else None, and the drives through the grass."""
    t = b["tags"]
    n = b["last"] - b["first"]
    p, q = np.full(n, np.nan), np.full(n, np.nan)
    bld, fence = net.view(b, "bld" + side, False), net.view(b, "fence" + side, False)
    k_mid = float(np.median(k))
    main = highway_class(t) in MAIN
    tag = sidewalk_tag(t, "left" if side == "L" else "right")
    mid_b, mid_f = net.view(b, "bld" + side), net.view(b, "fence" + side)
    front, front_share = _median(mid_b, k_mid + DENSE_REACH)
    fence_d, fence_share = _median(np.where(mid_f < mid_b, mid_f, np.inf), k_mid + 9.0)
    walk, walk_share = _median(net.view(b, "side" + side), k_mid + 9.0)
    has_line = walk_share >= 0.4
    # another street or a tram between this one and the houses: the ground there belongs to them
    street = net.view(b, "street" + side, False)
    beside = np.median(np.minimum(net.view(b, "street" + side), net.view(b, "tram" + side)))
    if beside < min(np.median(np.minimum(mid_b, mid_f)), 40.0) and beside < k_mid + 22:
        if tag == "yes" and beside > k_mid + 4.0:
            p[:] = k + strip_width(t, side, main)
        return p, q, "inner", None, []

    dense = np.median(ground_net.density(*net.p[b["first"]:b["last"]].T)) > DENSE
    at_street = front - k_mid < (DENSE_REACH if dense else OPEN_REACH)
    if front_share >= 0.35 and fence_share < 0.35 and at_street and not (tag == "no" and front - k_mid > 6):
        typical = front
        hit = (bld < k_mid + DENSE_REACH) & (bld < typical + 4.5)
        p = np.where(hit, bld + 0.6, typical)          # 0.6 m into the house, whose outline cuts it
        q = np.where(hit, bld, typical)
        p = np.where(street < bld, np.minimum(p, np.maximum(street, k)), p)
        green = sides.split(b, side, k, front, bld < k_mid + DENSE_REACH, walk if has_line else None, SIDEWALK_STRIP[main])
        if green is None:
            return p, q, "front", None, []
        begin, end, gates = green
        return np.where(end < front, np.minimum(p, end), p), q, "front", np.minimum(begin, p), gates

    strip = SIDEWALK_STRIP[main]
    built = np.median(np.minimum(mid_b, mid_f)) < 35
    cls = t["highway"]
    if tag == "yes":
        wanted = True
    elif tag in ("no", "separate") or has_line:
        wanted = False
    else:
        wanted = built and cls not in ("motorway", "trunk", "motorway_link", "trunk_link", "living_street", "service")
    if wanted:
        p[:] = k + strip_width(t, side, main)
    base = p if wanted else (np.full(n, walk + 1.0) if has_line else k + 0.3)
    if fence_share >= 0.35:
        q[:] = fence_d
        local = (np.abs(fence - fence_d) < 1.5) & (fence < bld)
        q[local] = fence[local]
        kind = "fence"
    elif built and np.isfinite(np.median(mid_b)) and np.median(mid_b) < 32:
        limit = np.maximum(base, k + strip)
        q[:] = np.clip(np.median(mid_b) - HOUSE_SETBACK, limit, limit + VERGE_MAX)
        kind = "guess"
    else:
        kind = "open"
    if wanted:
        close = np.isfinite(q) & (q - p < 1.0)         # no strip of grass narrower than a metre
        p = np.where(close, np.maximum(q, k + 0.4), p)
        p = np.where(np.isfinite(q), np.minimum(p, np.maximum(q, k + 0.4)), p)
    return p, q, kind, None, []


def measure(net):
    """Fill k, p, q for all blocks that have a carriageway."""
    todo = [b for b in net.blocks if b["kind"] in ("street", "service", "driveway", "aisle", "track")]
    streets = [b for b in todo if b["kind"] == "street"]
    for b in streets:
        b["w"], b["how"] = block_width(net, b)
    smooth_widths(streets)
    for b in todo:
        n = b["last"] - b["first"]
        if b["kind"] != "street":
            w = number(b["tags"].get("width"))
            w = w if w and 2 <= w <= 15 else SERVICE_WIDTH[b["kind"]]
            if b["kind"] == "service" and number(b["tags"].get("lanes"), 1) >= 2:
                w = 2 * LANE["service"]
            for side in "LR":
                bld = np.minimum(net.view(b, "bld" + side, False), net.view(b, "fence" + side, False))
                b["k" + side] = np.clip(np.minimum(w / 2, bld - 0.15), 0.8, None)
                b["p" + side] = b["q" + side] = np.full(n, np.nan)
            b["w"], b["how"], b["shift"] = w, "class", np.zeros(n)
            b["sideL"] = b["sideR"] = "none"
            continue
        shift = centre_shift(net, b, b["w"])
        b["centred"] = shift is not None
        shift = np.zeros(n) if shift is None else shift
        b["shift"] = shift
        half = b["w"] / 2
        kl, kr = half + shift, half - shift
        if not b["centred"]:
            kl, kr = kl + _snap(net, b, "L", half), kr + _snap(net, b, "R", half)
        # never into the houses
        for side, k in (("L", kl), ("R", kr)):
            v = net.view(b, "bld" + side)
            if (v < 15).mean() > 0.3:
                k[:] = np.minimum(k, max(float(np.percentile(v[v < 15], 15)) - MIN_PAVEMENT, 1.3))
        # two one-way halves of a street that nearly touch share their edge
        for side, k in (("L", kl), ("R", kr)):
            d, share = _median(net.view(b, "street" + side), 9.0)
            if share > 0.6 and d > 2.4:
                gap = d / 2 - float(np.median(k))
                if -0.6 * half < gap < 0.7:
                    k[:] = d / 2
        b["kL"], b["kR"] = kl, kr
    blend_ends(net, streets)
    ends = {}
    for arms in arms_by_node(streets).values():
        for b, end in arms:
            ends.setdefault(id(b), [False, False])[end] = len(arms) > 2
    for b in streets:
        b.update(p=net.p[b["first"]:b["last"]], n=net.n[b["first"]:b["last"]], s=net.s[b["first"]:b["last"]])
    drives = np.concatenate([net.p[b["first"]:b["last"]] for b in net.blocks if b["kind"] in ("service", "driveway", "aisle", "track") and b["storey"] == "ground"])
    sides = ground_sides.Sides(streets, ends, drives)
    for b in streets:
        for side in "LR":
            b["p" + side], b["q" + side], b["side" + side], b["g" + side], b["gates" + side] = side_lines(net, b, side, b["k" + side], sides)
    return todo


def smooth_widths(streets):
    """Neighbouring blocks of one street get the same width when the guesses are close."""
    ends = {}
    for i, b in enumerate(streets):
        for key in (ground_net.node_key(b["raw"][0])[0], ground_net.node_key(b["raw"][-1])[0]):
            ends.setdefault(tuple(key.tolist()), []).append(i)
    links = [set() for _ in streets]
    for group in ends.values():
        for i in group:
            for j in group:
                a, b = streets[i]["tags"], streets[j]["tags"]
                if i != j and a.get("name") and a.get("name") == b.get("name") and a["highway"] == b["highway"] \
                        and a.get("oneway") == b.get("oneway") and a.get("lanes") == b.get("lanes"):
                    links[i].add(j)
    w = np.array([b["w"] for b in streets])
    ln = np.array([b["length"] for b in streets])
    fixed = np.array([b["how"] == "tag" for b in streets])
    for _ in range(6):
        new = w.copy()
        for i, near in enumerate(links):
            if near and not fixed[i]:
                j = np.array([i] + [x for x in near if abs(w[x] - w[i]) < 1.6])
                new[i] = np.average(w[j], weights=np.minimum(ln[j], 120) + 5)
        w = new
    for b, v in zip(streets, w):
        b["w"] = float(v)


def arms_by_node(blocks):
    """node key -> list of (block, end) with end 0 for the first and 1 for the last point."""
    nodes = {}
    for b in blocks:
        for end in (0, 1):
            nodes.setdefault(tuple(ground_net.node_key(b["raw"][-end])[0].tolist()), []).append((b, end))
    return nodes


def arm_direction(net, b, end, reach=8.0):
    """Unit vector that leaves the node along the block."""
    p = net.p[b["first"]:b["last"]]
    s = net.s[b["first"]:b["last"]]
    if end:
        p, s = p[::-1], b["length"] - s[::-1]
    i = min(int(np.searchsorted(s, reach)), len(p) - 1)
    d = p[max(i, 1)] - p[0]
    return d / max(np.hypot(*d), 1e-6)


BLEND = 10.0


def blend_ends(net, streets):
    """Where two blocks continue each other their kerbs meet: ease both into the mean over the last metres."""
    for arms in arms_by_node(streets).values():
        if len(arms) < 2:
            continue
        dirs = [arm_direction(net, b, e) for b, e in arms]
        used = set()
        pairs = sorted(((float(dirs[i] @ dirs[j]), i, j) for i in range(len(arms)) for j in range(i)))
        for dot, i, j in pairs:
            if dot > -0.94 or i in used or j in used:
                continue
            used |= {i, j}
            (a, ea), (b, eb) = arms[i], arms[j]
            for sa in "LR":
                # leaving the node the left side of one arm is the right side of the other
                sb = sa if ea != eb else ("R" if sa == "L" else "L")
                ka, kb = a["k" + sa], b["k" + sb]
                ia, ib = -1 if ea else 0, -1 if eb else 0
                if abs(ka[ia] - kb[ib]) > 3.5:
                    continue
                mean = (ka[ia] + kb[ib]) / 2
                for x, k, e in ((a, ka, ea), (b, kb, eb)):
                    s = net.s[x["first"]:x["last"]]
                    d = x["length"] - s if e else s
                    reach = min(BLEND, x["length"] * 0.8 + 0.1)
                    f = np.clip(1 - d / reach, 0, 1)
                    k += f * (mean - k[-1 if e else 0])


# ---------------------------------------------------------------- shapes

def strip(p, n, a, b):
    """Polygon between the lateral offsets a and b (arrays, metres to the left of the line)."""
    ok = np.isfinite(a) & np.isfinite(b) & (np.abs(b - a) > 1e-3)
    if ok.sum() < 2:
        return None
    lo, hi = p + n * a[:, None], p + n * b[:, None]
    if ok.all():
        ring = np.vstack((lo, hi[::-1]))
        g = shapely.polygons(ring)
        if shapely.is_valid(g):
            return g
    use = ok[:-1] & ok[1:]
    if not use.any():
        return None
    quads = np.stack((lo[:-1], lo[1:], hi[1:], hi[:-1]), 1)[use]
    q = shapely.polygons(quads)
    bad = ~shapely.is_valid(q)
    if bad.any():
        q[bad] = shapely.convex_hull(shapely.multipoints(quads[bad]))
    q = q[shapely.area(q) > 1e-4]
    return shapely.union_all(q) if len(q) else None


def disc(c, r):
    return shapely.buffer(shapely.points(c), r, quad_segs=8)


def kerb_line(net, b, end, side, start):
    """Point and direction of the kerb of an arm just outside the junction, seen from the node.

    `side` is the side when leaving the node; `start` the distance from the node where the kerb begins to count.
    """
    p, n = net.p[b["first"]:b["last"]], net.n[b["first"]:b["last"]]
    s = net.s[b["first"]:b["last"]]
    own = side if not end else ("R" if side == "L" else "L")
    line = p + n * (b["k" + own] if own == "L" else -b["k" + own])[:, None]
    if end:
        line, s = line[::-1], b["length"] - s[::-1]
    s0 = min(start, 0.45 * b["length"])
    s1 = min(s0 + 8.0, b["length"])
    q = np.array([[np.interp(v, s, line[:, 0]), np.interp(v, s, line[:, 1])] for v in (s0, s1)])
    d = q[1] - q[0]
    return q[0], d / max(np.hypot(*d), 1e-6)


def mouth_surface(tags, rank):
    """Surface of the corner between two streets: the paving of the lesser one begins at the edge of the greater one, over the whole width of its mouth."""
    surface = [t.get("surface") for t in tags]
    return surface[min((0, 1), key=lambda j: (rank[j], surface[j] in (None, "asphalt")))]


def fillets(net, blocks, houses):
    """Rounded kerbs in the corners between the arms of a junction. Returns list of (polygon, surface tag)."""
    corners = []
    for arms in arms_by_node(blocks).values():
        if len(arms) < 2:
            continue
        info = []
        for b, e in arms:
            d = arm_direction(net, b, e)
            info.append((np.arctan2(d[1], d[0]), b, e, float(np.median(b["kL"] + b["kR"])) / 2))
        info.sort(key=lambda x: x[0])
        node = net.p[arms[0][0]["last"] - 1 if arms[0][1] else arms[0][0]["first"]]
        m = len(info)
        for i in range(m):
            (aa, a, ea, wa), (ab, b, eb, wb) = info[i], info[(i + 1) % m]
            if not np.radians(20) < (ab - aa) % (2 * np.pi) < np.radians(165):
                continue
            pa, da = kerb_line(net, a, ea, "L", wb + 2.0)     # counter-clockwise from a to b
            pb, db = kerb_line(net, b, eb, "R", wa + 2.0)
            theta = np.arccos(np.clip(da @ db, -1, 1))
            det = da[0] * -db[1] + da[1] * db[0]
            if not np.radians(18) < theta < np.radians(168) or abs(det) < 1e-3:
                continue
            rhs = pb - pa                                     # pa + da*s = pb + db*u
            s = (rhs[0] * -db[1] + rhs[1] * db[0]) / det
            x = pa + da * s
            if np.hypot(*(x - node)) > 22:
                continue
            rank = [RANK.get(highway_class(q["tags"]), 0) if q["kind"] == "street" else 0 for q in (a, b)]
            r = KERB_RADIUS[max(rank)] if min(rank) > 0 else 2.0
            room = 0.8 * min(a["length"], b["length"]) - np.hypot(*(x - node))
            t = min(r / np.tan(theta / 2), 10.0, max(room, 0.5))
            corners.append([node, x, da, db, theta, t, mouth_surface((a["tags"], b["tags"]), rank)])
    # keep a strip of pavement between the corner and the houses
    tree = shapely.STRtree(houses)
    t = np.array([c[5] for c in corners])
    todo = np.arange(len(corners))
    shape = np.empty(len(corners), object)
    for _ in range(5):
        for i in todo:
            node, x, da, db, theta = corners[i][:5]
            ta, tb = x + da * t[i], x + db * t[i]
            middle = (da + db) / max(np.hypot(*(da + db)), 1e-6)
            c = x + middle * t[i] / np.cos(theta / 2)
            r = t[i] * np.tan(theta / 2)
            a0, a1 = np.arctan2(*(ta - c)[::-1]), np.arctan2(*(tb - c)[::-1])
            turn = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
            k = max(2, int(np.ceil(abs(turn) / np.radians(9))))
            ang = a0 + turn * np.linspace(0, 1, k + 1)
            arc = c + r * np.column_stack((np.cos(ang), np.sin(ang)))
            back = 0.4                                        # reach a little under the carriageways
            g = shapely.polygons(np.vstack((node, ta - back * middle, arc, tb - back * middle)))
            shape[i] = g if shapely.is_valid(g) else shapely.convex_hull(g)
        hit = np.unique(tree.query(shape[todo], predicate="dwithin", distance=MIN_PAVEMENT)[0])
        if len(hit) == 0:
            break
        todo = todo[hit]
        t[todo] *= 0.6
    radius = t * np.tan(np.array([c[4] for c in corners]) / 2)
    print(f"{len(corners)} street corners, kerb radius 10/50/90 %: {np.percentile(radius, [10, 50, 90]).round(1)} m")
    return [(g, c[6]) for g, c in zip(shape, corners)]


def rise(block, ways):
    """Height of the last point of a block over its first, from terrain_roads.py"""
    xyz = ways[block["id"]]["xyz"]
    first, last = (xyz[np.argmin(np.hypot(*(xyz[:, :2] - end).T)), 2] for end in block["raw"][[0, -1]])
    return float(last - first)


def name_stairs(blocks, ways):
    """Paved footways that are steeper than a ramp can be are flights of steps which the map does not name, for example at the foot of Verejték utca."""
    found = 0
    for b in blocks:
        t = b["tags"]
        if b["kind"] != "foot" or b["storey"] != "ground" or t["highway"] != "footway" or t.get("footway") in ("sidewalk", "crossing") \
                or t.get("surface") in LOOSE or b["id"] not in ways:
            continue
        if abs(rise(b, ways)) > RAMP * b["length"]:
            b["kind"], found = "steps", found + 1
    print(f"{found} footways are flights of steps, because they are steeper than {RAMP:.0%}")


def stairs_to_the_kerb(blocks, ways):
    """The map leads many flights of steps to the middle line of a street.  They end at its kerb; else they would lie on the carriageway as a slab as high as the pavement.  Only where the way from the
    kerb is too short even for the steepest steps, they stand on the street as far as they need: at the foot of Verejték utca the slope is 4 m high and ends 3 m behind the kerb."""
    streets = [b for b in blocks if b["kind"] in ("street", "service", "driveway", "aisle") and b["storey"] == "ground" and len(b["p"]) > 1]
    roads = shapely.make_valid(np.array([shapely.Polygon(np.vstack((b["p"] + b["n"] * b["kL"][:, None], (b["p"] - b["n"] * b["kR"][:, None])[::-1]))) for b in streets], object))
    tree, count = shapely.STRtree(roads), 0
    for b in blocks:
        if b["kind"] != "steps" or b["storey"] != "ground" or len(b["p"]) < 2:
            continue
        s = b["s"] - b["s"][0]
        at = np.linspace(0, s[-1], max(int(s[-1] / 0.1), 4) + 1)
        here = np.column_stack([np.interp(at, s, b["p"][:, k]) for k in (0, 1)])
        near = tree.query(shapely.LineString(b["p"]), predicate="intersects")
        free = np.flatnonzero(~shapely.intersects_xy(shapely.union_all(roads[near]), here)) if len(near) else []
        if not len(free) or at[free[-1]] - at[free[0]] < 1:        # beside no street, or wholly on one: stairs in the middle of a steep street
            continue
        a, z, up = at[free[0]], at[free[-1]], rise(b, ways) if b["id"] in ways else 0.0
        a, z = a if a < ALONG else 0.0, z if s[-1] - z < ALONG else s[-1]
        short = max(np.ceil(abs(up) / STEEPEST[0]) * STEEPEST[1] - (z - a), 0)
        if a > 0 and (up > 0 or z == s[-1]):                       # at the foot, if that is the end on the street
            a = max(a - short, 0)
        else:
            z = min(z + short, s[-1])
        if a == 0 and z == s[-1]:
            continue
        keep = np.r_[a, s[(s > a + 0.05) & (s < z - 0.05)], z]
        across = np.column_stack([np.interp(keep, s, b["n"][:, k]) for k in (0, 1)])
        b.update(p=np.column_stack([np.interp(keep, s, b["p"][:, k]) for k in (0, 1)]), n=across / np.hypot(*across.T)[:, None], s=keep - a, length=float(z - a),
                 in_green=b["in_green"][np.abs(keep[:, None] - s).argmin(1)])
        count += 1
    print(f"{count} flights of steps end at the kerb of a street, not in its middle")


def build():
    net = Net()
    with open(BUILD / "terrain_cache" / "roads_z.pkl", "rb") as f:
        ways = pickle.load(f)
    name_stairs(net.blocks, ways)
    osm = ground_osm.load("building")
    houses = np.array([g for _, g, tg in osm["building"] if solid_building(tg)], dtype=object)
    todo = measure(net)
    how = {}
    for b in todo:
        if b["kind"] == "street":
            how[b["how"]] = how.get(b["how"], 0) + b["length"] / 1000
    print("street km by source of the width:", {k: round(v) for k, v in how.items()})
    streets = [b for b in todo if b["kind"] in ("street", "service") and b["storey"] == "ground"]
    corner = fillets(net, streets, houses)
    out = []
    for b in net.blocks:
        a, z = b["first"], b["last"]
        b.update(p=net.p[a:z], n=net.n[a:z], s=net.s[a:z],
                 in_green=net.prof["in_green"][a:z])
        for name in {"walk": ("bld", "fence", "green"), "foot": ("bld",), "cycle": ("bld",)}.get(b["kind"], ()):
            for side in "LR":
                b[f"{name}{side}_d"] = net.prof[name + side][a:z].astype(np.float32)
        out.append(b)
    stairs_to_the_kerb(out, ways)
    with open(ROADS_CACHE, "wb") as f:
        pickle.dump({"blocks": out, "corners": corner, "degree": net.degree, "level": net.level}, f, protocol=5)


def load():
    if not ROADS_CACHE.exists():
        build()
    with open(ROADS_CACHE, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    build()
