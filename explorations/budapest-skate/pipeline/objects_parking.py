"""Parked cars: along the kerbs, on parking lots, in marked bays and at taxi stands.

The ground step paints parking bays. Where it did, cars stand exactly in these bays; elsewhere they are lined up here.

Where the parking tags of a street are mapped (about 400 km of kerb) they decide: in the lane, half on the kerb, on the
pavement, in bays; parallel, at an angle or at a right angle. Elsewhere the width of the carriageway and the kind of
quarter decide. Cars keep away from crossings, junctions, stops, driveways, tracks and from everything that already
stands at the kerb.
"""
import pickle
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_area as A
import objects_furniture as F
import objects_kerbs as K
import objects_lamps as L
import objects_osm as O
import objects_places as P
import objects_streets as T
import objects_traffic

OUT = O.CACHE / "cars.pkl"

# kind: (length, width, height, share along the streets)
TYPES = {"hatchback": (4.1, 1.79, 1.48, 36), "saloon": (4.7, 1.82, 1.46, 14), "estate": (4.65, 1.82, 1.50, 16),
         "suv": (4.5, 1.86, 1.66, 22), "small": (3.6, 1.66, 1.52, 6), "van": (5.2, 1.98, 2.10, 5.5), "oldtimer": (4.05, 1.62, 1.42, 0.5),
         "taxi": (4.7, 1.82, 1.50, 0)}
TYPE_CODE = {k: i for i, k in enumerate(TYPES)}
SIZE = np.array([v[:3] for v in TYPES.values()])
SHARE = np.array([v[3] for v in TYPES.values()], float)
COLORS = ("white", "black", "grey", "silver", "blue", "red", "dark_blue", "green", "beige", "brown", "yellow", "orange")
COLOR_SHARE = np.array([21, 17, 20, 13, 7, 8, 6, 3, 2, 2, 0.4, 0.6])
TAXI_COLOR = COLORS.index("yellow")   # every taxi in Budapest is yellow by law
SOURCES = {"tagged": 0, "guess": 1, "lot": 2, "taxi": 3}
STANDS = {"road": 0, "half_on_kerb": 1, "pavement": 2, "lot": 3}
CAR = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("color", "u1"), ("stands", "u1"), ("source", "u1")])

TAKEN = {"court": 0.88, "estate": 0.74, "villa": 0.36, "house": 0.30}     # share of the places that are taken
TAGGED_BONUS = 0.12
GAP = (0.45, 1.25)        # metres between parallel cars
KERB_GAP = 0.18           # metres between a car in the lane and the kerb
CROSSING_FREE, MOUTH_FREE, STOP_FREE = 5.0, 2.5, 13.0
BAY = {"perpendicular": (2.55, 90.0), "diagonal": (3.3, 52.0)}            # step along the kerb, angle to the kerb
LANE_NEED = {True: 3.0, False: 4.6}                                       # free width for driving: one-way, two-way
WALK_FREE = 1.2           # metres that stay free on the pavement
AISLE_HALF = 2.75
BAY_BOX = {0: (5.8, 2.1), 1: (5.0, 2.5), 2: (5.0, 2.5), 3: (5.0, 2.5)}    # length and width of the painted bays by kind
LOT_TAKEN = {"private": 0.45, "customers": 0.5, "yes": 0.72, "park_ride": 0.9}
OBSTACLE = 0.35           # metres between a car and a trunk or post
DRIVE_HALF = 1.2          # metres to each side of the line of a driveway that cars at the kerb keep free
BESIDE_CARS = ("charger", "info", "hydrant")      # these may be closer
NOT_FOR_CARS = {"no", "private", "delivery", "agricultural", "forestry", "bus", "psv", "emergency", "official"}   # access values
HOME_STREETS = ("residential", "living_street")   # here "private" means that the people who live there may park
CAR_FREE = {"Hősök tere"}                         # open to traffic, but nobody may park there
LARGE_PARK, PARK_INSIDE = 1.0e5, 6.0              # square metres; metres inside the edge: the streets of the big parks are kept free of cars


def pick_type(rng, n):
    return rng.choice(len(SHARE), n, p=SHARE / SHARE.sum())


def pick_color(rng, n):
    return rng.choice(len(COLORS), n, p=COLOR_SHARE / COLOR_SHARE.sum())


class Lot:
    """Collects cars; `add` takes the middle, the heading and what is known about the place."""

    def __init__(self, rng):
        self.rng, self.rows = rng, []

    def add(self, xy, angle, stands, source, kind=None):
        k = int(self.rng.choice(len(SHARE), p=SHARE / SHARE.sum())) if kind is None else kind
        self.rows.append((xy[0], xy[1], angle, k, 0, stands, source))


def widths(kerbs):
    """Measured width of the carriageway for each way (median of its usable samples), nan when unknown."""
    far = np.hypot(*(kerbs["foot"] - kerbs["c"]).T)
    out = np.full((int(kerbs["way"].max()) + 1, 2), np.nan)
    for side, col in ((1, 0), (-1, 1)):
        m = kerbs["ok"] & (kerbs["side"] == side)
        w, f = kerbs["way"][m], far[m]
        order = np.lexsort((f, w))
        w, f = w[order], f[order]
        first = np.flatnonzero(np.r_[True, w[1:] != w[:-1]])
        size = np.diff(np.r_[first, len(w)])
        out[w[first], col] = f[first + size // 2]
    return out


def closed(t):
    """True where strangers may not drive, so that cars are not set out by guess."""
    allowed = next((t[k] for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in t), "yes")
    if allowed == "private" and T.road_class(t) in HOME_STREETS:
        return False
    return allowed in NOT_FOR_CARS or t.get("name") in CAR_FREE


def in_large_parks(ways):
    """Mask of the ways that run through a big park (City Park, People's Park, Margaret Island ...)."""
    parks = [shapely.buffer(g, -PARK_INSIDE) for _, g, t in O.load("areas") if t.get("leisure") == "park" and g.area > LARGE_PARK]
    lines = np.array([shapely.LineString(w[1]) for w in ways], object)
    i, _ = shapely.STRtree(parks).query(shapely.line_interpolate_point(lines, 0.5, normalized=True), predicate="intersects")
    out = np.zeros(len(ways), bool)
    out[i] = True
    return out


def modes(ways, kerbs, places):
    """For every way and side: (mode, orientation, share taken, source) or None."""
    half = widths(kerbs)
    middle = np.array([w[1][len(w[1]) // 2] for w in ways], float)
    place = A.housing(middle, places.around)
    kind = {v: k for k, v in A.PLACES.items()}
    wall = np.full((len(ways), 2), np.inf)
    for side, col in ((1, 0), (-1, 1)):
        m = kerbs["ok"] & (kerbs["side"] == side)
        s = np.bincount(kerbs["way"][m], np.minimum(kerbs["wall"][m], 14), len(ways))
        c = np.bincount(kerbs["way"][m], minlength=len(ways))
        wall[:, col] = np.where(c > 0, s / np.maximum(c, 1), 0)
    out = {}
    park = in_large_parks(ways)
    for i, (wid, _, _, t) in enumerate(ways):
        cls = T.road_class(t)
        taken = TAKEN[kind[place[i]]]
        tagged = [T.parking_side(t, s) for s in ("left", "right")]
        for col, side in ((0, 1), (1, -1)):
            mode, orient = tagged[col]
            if mode not in (None, "no"):
                out[i, side] = (mode, orient, min(taken + TAGGED_BONUS, 0.93), SOURCES["tagged"])
        if any(m is not None for m, _ in tagged) or cls not in ("residential", "living_street", "unclassified", "tertiary") or T.on_deck(t):
            continue
        if park[i] or closed(t):
            continue
        width = np.nansum(half[i])
        if not np.isfinite(half[i]).all():
            continue
        free = width - LANE_NEED[K.is_oneway(t)]
        inner = kind[place[i]] == "court"
        first = 1 if L.steady_share(t.get("name", str(wid)), "park") < 0.35 else -1   # most often the right-hand side
        for side in (first, -first):
            col = 0 if side == 1 else 1
            pavement = wall[i, col]
            if free >= 1.95:
                out[i, side] = ("lane", "parallel", taken, SOURCES["guess"])
                free -= 2.05
            elif (side == first or (inner and free > -0.2)) and pavement > 0.95 + WALK_FREE and free > -1.2 and cls != "tertiary":
                out[i, side] = ("half_on_kerb", "parallel", taken, SOURCES["guess"])
                free -= 0.95
    return out


def along_kerbs(lot, ways, kerbs, where, rng):
    crossing = np.array([(e, n) for _, e, n, t in O.load("points") if t.get("highway") in ("crossing", "traffic_signals")])
    with open(objects_traffic.OUT, "rb") as f:
        stop = pickle.load(f)["stop"]
    stops = np.column_stack([stop["e"], stop["n"]])[stop["kind"] <= 1]
    corner, wide = K.junctions(ways)
    foot = kerbs["foot"].astype(float)
    mouth = K.distance_to_mouth(kerbs)
    d_corner, j = cKDTree(corner).query(foot, distance_upper_bound=25.0)
    half = np.where(np.isfinite(d_corner), wide[np.minimum(j, len(wide) - 1)], 0)
    blocked = cKDTree(crossing).query(foot, distance_upper_bound=12.0)[0] < CROSSING_FREE + 1.5
    # At a crossing the way's middle is mapped, so the distance along the kerb counts and not the straight one.
    across = np.hypot(*(foot - kerbs["c"]).T)
    near = cKDTree(crossing).query(kerbs["c"], distance_upper_bound=12.0)[0] < CROSSING_FREE + 1.5
    use = kerbs["ok"] & ~blocked & ~near & (mouth > MOUTH_FREE) & (d_corner > half + CROSSING_FREE)
    use &= cKDTree(stops).query(foot, distance_upper_bound=STOP_FREE + 1)[0] > STOP_FREE
    first, last = K.runs(kerbs | {"ok": use})
    s_all, d_all, n_all, side_all, way_all = kerbs["s"], kerbs["d"], kerbs["normal"], kerbs["side"], kerbs["way"]
    for a, b in zip(first, last):
        spec = where.get((int(way_all[a]), int(side_all[a])))
        if spec is None or b - a < 3:
            continue
        mode, orient, taken, source = spec
        side = int(side_all[a])
        t = ways[way_all[a]][3]
        s0, s1 = float(s_all[a]) - 0.7, float(s_all[b - 1]) + 0.7
        stands = STANDS["road"] if mode in ("lane", "shoulder") else STANDS["half_on_kerb"] if mode == "half_on_kerb" else STANDS["pavement"]
        inward = -1.0 if stands == STANDS["road"] else 1.0       # to which side of the kerb the car stands
        s = s0 + rng.random() * 1.5
        ss = s_all[a:b]
        # People park next to other cars: the chance follows the street in waves.
        wave = rng.random() * 6.28
        while True:
            k = int(rng.choice(len(SHARE), p=SHARE / SHARE.sum()))
            ln, wd, _ = SIZE[k]
            if orient == "parallel":
                step = ln + rng.uniform(*GAP)
                off = 0.0 if stands == STANDS["half_on_kerb"] else inward * (wd / 2 + KERB_GAP)
            else:
                step, lean = BAY[orient]
                depth = (ln * np.sin(np.radians(lean)) + wd * np.cos(np.radians(lean))) / 2
                off = 0.35 * depth if stands == STANDS["half_on_kerb"] else inward * (depth + 0.1)
            if s + step > s1:
                break
            at = s + step / 2
            chance = taken + 0.12 * np.sin(at / 17 + wave)
            if rng.random() < chance:
                i = a + min(int(np.searchsorted(ss, at)), b - a - 1)
                i0 = max(i - 1, a)
                f = 0.0 if i == i0 else np.clip((at - s_all[i0]) / (s_all[i] - s_all[i0]), 0, 1)
                q = foot[i0] * (1 - f) + foot[i] * f + n_all[i] * off
                d = d_all[i]
                # Cars stand in the direction of traffic on their side; one-way streets have only one direction.
                forward = side == -1 or K.is_oneway(t)
                if t.get("oneway") == "-1":
                    forward = False
                u = d if forward else -d
                angle = np.arctan2(u[1], u[0])
                if orient != "parallel":
                    out = np.arctan2(n_all[i][1], n_all[i][0])      # nose to the pavement
                    turn = np.radians(90 - lean)
                    left_kerb = (-u[1] * n_all[i][0] + u[0] * n_all[i][1]) > 0
                    angle = out + (-turn if left_kerb else turn)
                    if orient == "perpendicular" and rng.random() < 0.25:
                        angle += np.pi
                lot.add(q, angle + rng.normal(0, 0.012), stands, source, k)
            s += step


def bay_boxes(bays, shrink=0.0):
    """Outlines of the bays as polygons."""
    size = np.array([BAY_BOX[int(k)] for k in bays[:, 4]], float).reshape(-1, 2) / 2 - shrink
    u = bays[:, 2:4]
    v = np.column_stack([-u[:, 1], u[:, 0]])
    c = bays[:, :2]
    return shapely.polygons(np.stack([c + u * (x * size[:, 0])[:, None] + v * (y * size[:, 1])[:, None] for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], 1))


def fill_bays(lot, bays, places, rng):
    """Cars in the painted bays. In a street the share of taken bays goes up and down along it, on lots it changes slowly from place to place."""
    kind = {v: k for k, v in A.PLACES.items()}
    share = np.array([TAKEN[kind[p]] for p in A.housing(bays[:, :2], places.around)])
    lots_ = bays[:, 4] == 3
    wave = np.sin(bays[:, 0] / 23.0) * np.sin(bays[:, 1] / 19.0)
    share = np.where(lots_, LOT_TAKEN["yes"] + 0.2 * wave, np.minimum(share + TAGGED_BONUS, 0.93) + 0.1 * wave)
    for b, take in zip(bays, rng.random(len(bays)) < share):
        if not take:
            continue
        half, on_lot = b[5] == 1, b[4] == 3
        turn = np.pi if on_lot and rng.random() < 0.3 or b[4] == 2 and rng.random() < 0.2 else 0.0    # some people back in
        lot.add(b[:2], np.arctan2(b[3], b[2]) + turn + rng.normal(0, 0.012), STANDS["half_on_kerb"] if half else STANDS["lot"] if on_lot else STANDS["road"],
                SOURCES["lot"] if on_lot else SOURCES["tagged"])


def fill_box(lot, g, taken, orientation, rng, limit=None):
    """Bays in a long narrow polygon beside a street."""
    c = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:4]
    s1, s2 = c[1] - c[0], c[2] - c[1]
    l1, l2 = np.hypot(*s1), np.hypot(*s2)
    if min(l1, l2) < 1.5:
        return
    along, ln, across, wd = (s1 / l1, l1, s2 / l2, l2) if l1 >= l2 else (s2 / l2, l2, s1 / l1, l1)
    middle = c.mean(0)
    shapely.prepare(g)
    if orientation is None:
        orientation = "parallel" if wd < 3.4 else "perpendicular"
    rows = [0.0] if wd < 9 or orientation == "parallel" else [-(wd / 2 - 2.6), wd / 2 - 2.6]
    count = 0
    for row in rows:
        x = -ln / 2 + 0.3
        while True:
            k = int(rng.choice(len(SHARE), p=SHARE / SHARE.sum()))
            step = SIZE[k, 0] + 0.8 if orientation == "parallel" else BAY[orientation][0]
            if x + step > ln / 2 + 0.2:
                break
            q = middle + along * (x + step / 2) + across * row
            if shapely.contains_xy(g, *q) and rng.random() < taken and (limit is None or count < limit):
                lean = 0 if orientation == "parallel" else np.radians(BAY[orientation][1])
                a = np.arctan2(along[1], along[0]) + lean + np.pi * (rng.random() < 0.5)
                lot.add(q, a + rng.normal(0, 0.015), STANDS["lot"], SOURCES["lot"], k)
                count += 1
            x += step


def lots(lot, layers, rng):
    skip = ("multi-storey", "underground", "rooftop", "carports", "sheds")
    areas = O.load("areas")
    parking = [(g, t) for _, g, t in areas if t.get("amenity") == "parking" and t.get("parking") not in skip
               and t.get("building", "no") == "no" and T.number(t.get("layer", "0").split(";")[0], 0) >= 0 and t.get("location") != "underground"]
    spaces = [(g, t) for _, g, t in areas if t.get("amenity") == "parking_space" and T.number(t.get("layer", "0").split(";")[0], 0) >= 0
              and t.get("parking") not in skip]
    space_tree = shapely.STRtree([g for g, _ in spaces])
    aisles = [shapely.LineString(p) for _, p, _, t in O.load("lines") if t.get("highway") == "service" and not T.is_underground(t)]
    aisle_tree = shapely.STRtree(aisles)
    for g, t in spaces:
        fill_box(lot, g, 0.72, t.get("orientation") if t.get("orientation") in ("parallel",) else ("parallel" if g.area < 22 else None), rng)
    for g, t in parking:
        if len(space_tree.query(g, predicate="intersects")) >= 3:
            continue
        taken = LOT_TAKEN["park_ride"] if t.get("park_ride", "no") != "no" else LOT_TAKEN.get(t.get("access", "yes"), 0.6)
        capacity = T.number(t.get("capacity"))
        limit = None if capacity is None else int(np.ceil(capacity * taken))
        orient = t.get("orientation") if t.get("orientation") in ("parallel", "diagonal", "perpendicular") else None
        box = shapely.minimum_rotated_rectangle(g)
        c = shapely.get_coordinates(box)
        wide = min(np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1])))
        if t.get("parking") in ("street_side", "lane", "layby") or (wide < 8 and g.area > 0.6 * box.area):
            fill_box(lot, g, taken, orient, rng, limit)
            continue
        yard = shapely.buffer(g, -0.2)
        if yard.is_empty:
            continue
        shapely.prepare(yard)
        inside = [aisles[i].intersection(g) for i in aisle_tree.query(g, predicate="intersects")]
        inside = [q for h in inside for q in shapely.get_parts(h) if q.geom_type == "LineString" and q.length > 6]
        rows = []
        for q in inside:
            p, d, _ = T.along(shapely.get_coordinates(q), 2.6, 1.6)
            n = np.column_stack([-d[:, 1], d[:, 0]])
            for sign in (1, -1):
                rows.append((p + sign * n * (AISLE_HALF + 2.55), np.arctan2(n[:, 1], n[:, 0])))
        if not rows:   # no lane is mapped on the lot: cars stand with their nose to its edge
            ring = np.asarray(shapely.get_coordinates(shapely.simplify(g, 0.5).exterior if g.geom_type == "Polygon" else box.exterior))
            p, d, _ = T.along(ring, 2.65, 2.6)
            n = np.column_stack([-d[:, 1], d[:, 0]])
            if not shapely.is_ccw(shapely.LinearRing(ring)):
                n = -n
            rows.append((p + n * 2.7, np.arctan2(-n[:, 1], -n[:, 0])))
        lane = shapely.STRtree(inside) if inside else None
        count = 0
        for p, a in rows:
            ok = shapely.contains_xy(yard, p[:, 0], p[:, 1])
            if lane is not None and ok.any():   # not on another lane of the same lot
                i, _ = lane.query(shapely.points(p), predicate="dwithin", distance=4.3)
                ok[np.unique(i)] = False
            for q, angle in zip(p[ok], a[ok]):
                if rng.random() < taken and (limit is None or count < limit):
                    lot.add(q, angle + np.pi * (rng.random() < 0.3) + rng.normal(0, 0.015), STANDS["lot"], SOURCES["lot"])
                    count += 1


def taxis(lot, layers, rng):
    for _, e, n, t in O.load("points"):
        if t.get("amenity") != "taxi":
            continue
        q = np.array([[e, n]])
        d, foot, normal, edge = layers["drive"].nearest(q, 15.0)
        if not np.isfinite(d[0]):
            continue
        # The kerb has the pavement on the outside; traffic on this side goes with the pavement on its right.
        u = np.array([-normal[0][1], normal[0][0]])
        for i in range(int(np.clip(T.number(t.get("capacity"), 4), 1, 8))):
            if rng.random() < 0.75:
                p = foot[0] - normal[0] * (0.91 + KERB_GAP) + u * (i * 5.4)
                k = layers["drive"].nearest(p[None], 6.0)
                if k[0][0] < -0.7:
                    lot.add(p, np.arctan2(u[1], u[0]), STANDS["road"], SOURCES["taxi"], TYPE_CODE["taxi"])


def outlines(a, grow=0.0):
    """Rectangles of the cars."""
    ln, wd = SIZE[a["kind"], 0] / 2 + grow, SIZE[a["kind"], 1] / 2 + grow
    u = np.column_stack([np.cos(a["dir"]), np.sin(a["dir"])])
    v = np.column_stack([-u[:, 1], u[:, 0]])
    c = np.column_stack([a["e"], a["n"]]).astype(float)
    corner = [c + u * (x * ln)[:, None] + v * (y * wd)[:, None] for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))]
    return np.stack(corner, 1)


def obstacles():
    """Points that a car must not touch: trunks, posts, cafe tables with their chairs, the corners of kiosks."""
    with open(P.OUT, "rb") as f:
        d = pickle.load(f)
    out = [F.posts(but=BESIDE_CARS)]
    for a, along, across in ((d["table"], 1.2, 1.2), (d["kiosk"], d["kiosk"]["depth"], d["kiosk"]["width"])):
        c = np.column_stack([a["e"], a["n"]]).astype(float)
        u = np.column_stack([np.cos(a["dir"]), np.sin(a["dir"])]) * (np.asarray(along) / 2 * np.ones(len(a)))[:, None]
        v = np.column_stack([-np.sin(a["dir"]), np.cos(a["dir"])]) * (np.asarray(across) / 2 * np.ones(len(a)))[:, None]
        out += [c + i * u + j * v for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return np.concatenate(out)


def clean(a, layers, bays, in_bay):
    """Drops cars that touch houses, tracks, water, posts or each other, or that stand in a lane they should not.

    in_bay: how many of the first cars stand in painted bays. The others must not touch a bay, taken or not.
    """
    ring = outlines(a)
    ok = shapely.contains_xy(O.playable(), a["e"], a["n"])
    if len(bays):
        i, _ = shapely.STRtree(bay_boxes(bays, 0.25)).query(shapely.polygons(ring[in_bay:]), predicate="intersects")
        ok[in_bay + np.unique(i)] = False
        print(f"  {len(np.unique(i))} cars beside the painted bays are dropped, the bays hold {in_bay}")
    for name in ("house", "track", "water"):
        hit = np.zeros(len(a), bool)
        for k in range(4):
            hit |= layers[name].inside(ring[:, k])
        hit |= layers[name].inside(np.column_stack([a["e"], a["n"]]))
        ok &= ~hit
        print(f"  {int(hit.sum())} touch {name}")
    # Cars in the lane stay on the carriageway, cars in bays and on the pavement stay off it.
    in_road = np.stack([layers["drive"].inside(ring[:, k] * 0.96 + 0.04 * ring[:, (k + 2) % 4]) for k in range(4)], 1).sum(1)
    lane = a["stands"] == STANDS["road"]
    ok &= ~lane | (in_road >= 3)
    ok &= ~(a["stands"] == STANDS["pavement"]) | (in_road <= 1)
    # Painted bays on car parks are right as they are. Rows that are guessed here must keep the aisles free.
    row = np.flatnonzero((a["stands"] == STANDS["lot"]) & (np.arange(len(a)) >= in_bay))
    middle = layers["road"].inside(np.column_stack([a["e"], a["n"]])[row])
    corners = np.stack([layers["road"].inside(ring[row, k]) for k in range(4)], 1).sum(1)
    in_aisle = middle | (corners >= 2)
    ok[row[in_aisle]] = False
    print(f"  {int(in_aisle.sum())} on car parks would stand in an aisle")
    # The kerb runs on in front of many driveways, so their lines have to be looked at. Painted bays leave them free already.
    drives = [shapely.LineString(p).buffer(DRIVE_HALF, cap_style="flat") for _, p, _, t in O.load("lines")
              if T.road_class(t) == "service" and t.get("service") != "parking_aisle" and not T.is_underground(t)]
    kerb = in_bay + np.flatnonzero(a["stands"][in_bay:] != STANDS["lot"])
    i, _ = shapely.STRtree(drives).query(shapely.polygons(ring[kerb]), predicate="intersects")
    ok[kerb[np.unique(i)]] = False
    print(f"  {len(np.unique(i))} would block a driveway")
    polys = shapely.polygons(outlines(a, OBSTACLE))
    p = obstacles()
    hit, _ = shapely.STRtree(shapely.points(p)).query(polys, predicate="contains")
    ok[np.unique(hit)] = False
    print(f"  {len(np.unique(hit))} touch a tree, a post or a table")
    body = shapely.polygons(outlines(a, 0.08))
    i, j = shapely.STRtree(body).query(body, predicate="intersects")
    m = i < j
    i, j = i[m], j[m]
    order = np.array([1, 3, 2, 1])[a["source"]]   # tagged streets and taxis before lots before guesses
    order[:in_bay] = 0
    first, second = np.where(order[i] <= order[j], i, j), np.where(order[i] <= order[j], j, i)
    for x, y in zip(first, second):
        if ok[x] and ok[y]:
            ok[y] = False
    print(f"  {len(i)} pairs of cars overlapped")
    return a[ok]


def build():
    t0 = time.time()
    rng = np.random.default_rng(20261225)
    layers, _ = T.load()
    ways, kerbs = K.load()
    places = A.Places(layers)
    where = modes(ways, kerbs, places)
    lot = Lot(rng)
    bays = T.painted_bays()
    fill_bays(lot, bays, places, rng)
    in_bay = len(lot.rows)
    print(f"{in_bay} cars in {len(bays)} painted bays")
    along_kerbs(lot, ways, kerbs, where, rng)
    print(f"{len(lot.rows) - in_bay} cars along kerbs, {time.time() - t0:.0f} s", flush=True)
    k = len(lot.rows)
    lots(lot, layers, rng)
    print(f"{len(lot.rows) - k} cars on lots and in bays, {time.time() - t0:.0f} s", flush=True)
    taxis(lot, layers, rng)
    a = np.array(lot.rows, CAR)
    a = clean(a, layers, bays, in_bay)
    a["color"] = pick_color(rng, len(a))
    a["color"][a["kind"] == TYPE_CODE["taxi"]] = TAXI_COLOR
    with open(OUT, "wb") as f:
        pickle.dump(a, f, protocol=5)
    print(f"{len(a)} parked cars:", {k: int((a["source"] == v).sum()) for k, v in SOURCES.items()},
          {k: int((a["stands"] == v).sum()) for k, v in STANDS.items()}, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
