"""Streets as the objects step sees them: carriageways with kerbs, tracks, houses, water, and quick tests against them.

Carriageways and car parks come from BUILD/ground.pkl, houses from BUILD/buildings.pkl. Before these steps have run, a
simple width model and the plain outlines of OpenStreetMap stand in for them. Which source was used is printed and
stored in the result.

Layers: road (carriageway), lot (car parks and bays beside the road), drive (both together, its edge is the kerb),
track, path, house, water, field (pitches).
"""
import pickle
import re
import sys
import time
from functools import cached_property

import numpy as np
import shapely

import common as C
import objects_osm as O

GROUND, BUILDINGS = C.BUILD / "ground.pkl", C.BUILD / "buildings.pkl"
KERB_LEVEL = 0.03         # metres; ground lower than this is driven on, everything higher lies behind a kerb
HOVER = 2.2               # metres; parts of a house that begin higher than this leave room for what stands below
OFF_GROUND = ("underground", "multi-storey", "rooftop", "carports", "sheds")
CACHE_FILE = O.CACHE / "streets.pkl"
BAYS = O.CACHE / "bays.npy"           # painted parking bays of the ground step, see painted_bays()

CAR_CLASSES = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
               "service", "busway", "road")
LINK_OF = {c + "_link": c for c in CAR_CLASSES[:5]}

# Kerb to kerb width in metres: one driving lane, and the whole street when no lane count is known (two-way, one-way).
LANE = {"motorway": 3.75, "trunk": 3.5, "primary": 3.25, "secondary": 3.2, "tertiary": 3.0, "unclassified": 3.0,
        "residential": 2.75, "living_street": 2.75, "service": 2.75, "busway": 3.5, "road": 3.0}
NO_LANES = {"motorway": (15.0, 11.0), "trunk": (14.0, 7.5), "primary": (13.0, 7.0), "secondary": (9.0, 6.5),
            "tertiary": (7.0, 5.0), "unclassified": (6.0, 4.5), "residential": (5.5, 4.0), "living_street": (4.5, 3.8),
            "service": (4.0, 3.2), "busway": (7.0, 3.5), "road": (5.5, 4.0)}
SERVICE_WIDTH = {"driveway": 3.0, "parking_aisle": 5.5, "alley": 3.0, "drive-through": 3.2, "emergency_access": 3.5}
PARK_WIDTH = {"parallel": 2.1, "diagonal": 4.4, "perpendicular": 4.9}
CYCLE_LANE = 1.5
WALK_MIN = 1.3            # metres kept free for walkers beside a house
RAY_STEP = 12.0           # metres between samples along a street
RAY = 40.0                # metres, how far a wall is looked for

TRAM_HALF, RAIL_HALF = 1.45, 1.9   # half width that must stay free beside the middle of a track
PATH_HALF = {"footway": 1.0, "path": 0.7, "cycleway": 1.2, "steps": 1.2, "bridleway": 1.0, "pedestrian": 1.5, "track": 1.4}


def number(s, default=None):
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", s or "")
    return float(m.group(1).replace(",", ".")) if m else default


def road_class(t):
    h = t.get("highway")
    return LINK_OF.get(h, h)


def is_underground(t):
    return t.get("tunnel") in ("yes", "covered", "passage") or number(t.get("layer", "0").split(";")[0], 0) < 0


def on_deck(t):
    return t.get("bridge", "no") != "no"


def parking_side(t, side):
    """(mode, orientation) of the parking lane on one side, mode None when cars may not stand there."""
    mode = t.get(f"parking:{side}", t.get("parking:both"))
    orient = t.get(f"parking:{side}:orientation", t.get("parking:both:orientation"))
    if mode in ("parallel", "diagonal", "perpendicular"):
        mode, orient = "lane", mode
    if mode in (None, "no", "separate", "no_stopping", "no_parking"):
        return (None if mode is None else "no"), None
    restriction = t.get(f"parking:{side}:restriction", t.get("parking:both:restriction"))
    if restriction in ("no_stopping", "no_parking"):
        return "no", None
    if mode in ("yes", "on_street"):
        mode = "lane"
    return mode, orient if orient in PARK_WIDTH else "parallel"


def kerb_width(t):
    """Width of the carriageway from kerb to kerb, metres."""
    cls = road_class(t)
    w = number(t.get("width"))
    if w is not None and 2.2 <= w <= 40:
        return w
    if cls == "service" and t.get("service") in SERVICE_WIDTH:
        return SERVICE_WIDTH[t["service"]]
    oneway = t.get("oneway") in ("yes", "-1") or t.get("highway") == "motorway"
    lanes = number(t.get("lanes"))
    w = lanes * LANE[cls] if lanes else NO_LANES[cls][oneway]
    if lanes == 1 and not oneway:
        w = max(w, 3.5)
    for side in ("left", "right"):
        mode, orient = parking_side(t, side)
        if mode in ("lane", "shoulder"):
            w += PARK_WIDTH[orient]
        elif mode == "half_on_kerb":
            w += PARK_WIDTH[orient] / 2
        if t.get(f"cycleway:{side}", t.get("cycleway:both", t.get("cycleway"))) == "lane":
            w += CYCLE_LANE
    return min(w, 40.0)


def left_normal(p):
    """Unit vectors to the left of a polyline at each vertex."""
    d = np.diff(p, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    t = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]])
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    return np.column_stack([-t[:, 1], t[:, 0]])


def along(p, step, start=0.0):
    """Points every `step` metres along a polyline, with the unit direction there and the distance from its start."""
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    at = np.arange(start, s[-1], step)
    if len(at) == 0:
        at = np.array([s[-1] / 2])
    i = np.clip(np.searchsorted(s, at, side="right") - 1, 0, len(seg) - 1)
    d = (p[i + 1] - p[i]) / np.maximum(seg[i], 1e-9)[:, None]
    return p[i] + d * (at - s[i])[:, None], d, at


def split(poly, limit=160):
    """Cut a polygon into pieces with at most about `limit` corners, so that point tests stay quick."""
    out, todo = [], [poly]
    while todo:
        g = todo.pop()
        for p in shapely.get_parts(g):
            if p.geom_type != "Polygon" or p.is_empty:
                continue
            if shapely.get_num_coordinates(p) <= limit:
                out.append(p)
                continue
            x0, y0, x1, y1 = p.bounds
            if x1 - x0 > y1 - y0:
                m = (x0 + x1) / 2
                boxes = shapely.box(x0, y0, m, y1), shapely.box(m, y0, x1, y1)
            else:
                m = (y0 + y1) / 2
                boxes = shapely.box(x0, y0, x1, m), shapely.box(x0, m, x1, y1)
            todo += [shapely.intersection(p, b) for b in boxes]
    return out


class Layer:
    """Set of polygons with fast point tests. Distances are positive outside and negative inside."""

    def __init__(self, polygons):
        g = shapely.union_all(np.asarray(polygons, dtype=object)) if len(polygons) else shapely.Polygon()
        whole = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 0.05]
        a, b = [np.zeros((0, 2))], [np.zeros((0, 2))]
        for p in whole:
            for ring in (p.exterior, *p.interiors):
                c = shapely.get_coordinates(ring)
                a.append(c[:-1])
                b.append(c[1:])
        a, b = np.concatenate(a), np.concatenate(b)
        keep = np.hypot(*(b - a).T) > 1e-6
        self.setup(np.array([q for p in whole for q in split(p)], dtype=object), a[keep], b[keep])

    def setup(self, parts, a, b):
        self.parts, self.a, self.b = parts, a, b
        return self

    # The search trees need much memory. They are made when they are used for the first time: no step uses all layers.
    @cached_property
    def index(self):
        return shapely.STRtree(self.parts)

    @cached_property
    def edges(self):
        return shapely.STRtree(shapely.linestrings(np.stack([self.a, self.b], 1)))

    def inside(self, xy):
        xy = np.asarray(xy, float).reshape(-1, 2)
        out = np.zeros(len(xy), bool)
        if len(self.parts):
            out[np.unique(self.index.query(shapely.points(xy), predicate="intersects")[0])] = True
        return out

    def nearest(self, xy, reach):
        """Signed distance, nearest boundary point, outward unit normal and direction along the edge.
        Where the boundary is farther than `reach` the distance is inf (outside) or -inf (inside)."""
        xy = np.asarray(xy, float).reshape(-1, 2)
        n = len(xy)
        dist, q, normal, tangent = np.full(n, np.inf), xy.copy(), np.zeros((n, 2)), np.zeros((n, 2))
        if n == 0 or len(self.a) == 0:
            return dist, q, normal, tangent
        inside = self.inside(xy)
        dist[inside] = -np.inf
        i, j = self.edges.query_nearest(shapely.points(xy), max_distance=reach, all_matches=False)
        ab = self.b[j] - self.a[j]
        ln = np.hypot(*ab.T)
        u = ab / ln[:, None]
        t = np.clip(((xy[i] - self.a[j]) * u).sum(1), 0, ln)
        foot = self.a[j] + u * t[:, None]
        away = np.where(inside[i][:, None], foot - xy[i], xy[i] - foot)
        d = np.hypot(*away.T)
        on_edge = d < 1e-3  # no direction to be had from the point itself: take the edge's own normal, tested by a probe
        side = np.column_stack([u[:, 1], -u[:, 0]])
        if on_edge.any():
            wrong = self.inside(foot[on_edge] + 0.02 * side[on_edge])
            side[np.flatnonzero(on_edge)[wrong]] *= -1
        normal[i] = np.where(on_edge[:, None], side, away / np.maximum(d, 1e-9)[:, None])
        q[i], tangent[i] = foot, u
        dist[i] = np.where(inside[i], -d, d)
        return dist, q, normal, tangent


def settle(layers, xy, clearance, reach=6.0, rounds=5):
    """Move points out of the layers until each keeps its clearance.

    clearance: dict layer name -> metres (one number or one per point). Returns the new points and a mask of those that
    are free. Points that cannot get free within `rounds` steps, or lie deeper than `reach`, are marked as not free.
    """
    xy = np.array(xy, float).reshape(-1, 2)
    todo = np.arange(len(xy))
    lost = np.zeros(len(xy), bool)
    need = {k: np.broadcast_to(np.asarray(v, float), len(xy)) for k, v in clearance.items()}
    for _ in range(rounds):
        moved = np.zeros(len(xy), bool)
        for name, want in need.items():
            idx = todo[~lost[todo]]
            d, q, normal, _ = layers[name].nearest(xy[idx], reach)
            lost[idx[np.isneginf(d)]] = True
            bad = (d < want[idx] - 1e-3) & np.isfinite(d)
            k = idx[bad]
            xy[k] = q[bad] + normal[bad] * want[k][:, None]
            moved[k] = True
        todo = np.flatnonzero(moved)
        if len(todo) == 0:
            break
    free = ~lost
    if len(todo):  # still moving in the last round: test them once more
        for name, want in need.items():
            d, *_ = layers[name].nearest(xy[todo], reach)
            free[todo[d < want[todo] - 0.02]] = False
    return xy, free


def step_aside(layers, xy, along, posts, need=0.8, clear=None):
    """Moves points that nearly touch one of the `posts` (a cKDTree, mostly trunks) to and fro along the street.

    along: angle of the street at each point. A point for which there is no free place stays where it is.
    Returns the new points and the number of those that moved.
    """
    clear = clear or {"road": 0.35, "track": 0.45, "house": 0.2}
    xy, along = np.array(xy, float).reshape(-1, 2), np.asarray(along, float)
    todo = np.flatnonzero(posts.query(xy, distance_upper_bound=need)[0] < need)
    count = len(todo)
    for step in (0.9, -0.9, 1.3, -1.3, 1.8, -1.8, 2.4, -2.4):
        q = xy[todo] + step * np.column_stack([np.cos(along[todo]), np.sin(along[todo])])
        good = posts.query(q)[0] >= need
        for name, d in clear.items():
            good &= layers[name].nearest(q, d + 0.5)[0] >= d
        xy[todo[good]] = q[good]
        todo = todo[~good]
    return xy, count - len(todo)


def osm_layers():
    """Carriageways, tracks, houses, water, paths and pitches from OpenStreetMap tags."""
    road, track, path = [], [], []
    for _, p, _, t in O.load("lines"):
        cls = road_class(t)
        rail = t.get("railway")
        if cls in CAR_CLASSES and not is_underground(t) and t.get("tunnel") != "building_passage" and t.get("area") != "yes":
            road.append(shapely.LineString(p).buffer(kerb_width(t) / 2, cap_style="round", quad_segs=4))
        elif cls in PATH_HALF and not is_underground(t):
            half = min(number(t.get("width"), PATH_HALF[cls] * 2), 8.0) / 2
            path.append(shapely.LineString(p).buffer(half, cap_style="flat", quad_segs=2))
        if rail in ("tram", "rail", "light_rail", "narrow_gauge", "funicular") and not is_underground(t):
            half = TRAM_HALF if rail in ("tram", "narrow_gauge") else RAIL_HALF
            track.append(shapely.LineString(p).buffer(half, cap_style="flat", quad_segs=2))
    house, water, field, lot = [], [], [], []
    skip = {"roof", "construction", "no", "proposed", "demolished", "carport", "canopy", "bridge"}
    for _, g, t in O.load("areas"):
        if t.get("building", "no") not in skip and t.get("location") not in ("underground", "roof", "overhead") \
                and number(t.get("layer", "0").split(";")[0], 0) >= 0:
            house.append(g)
        elif t.get("natural") == "water" or t.get("waterway") == "riverbank" or t.get("leisure") == "swimming_pool":
            water.append(g)
        elif t.get("leisure") in ("pitch", "track") or t.get("area:highway") == "service":
            field.append(g)
        if is_open_lot(t):
            lot.append(g)
    return {"road": road, "lot": lot, "track": track, "path": path, "house": house, "water": water, "field": field}


def is_open_lot(t):
    """Car parks and single bays on the ground."""
    return t.get("amenity") in ("parking", "parking_space") and t.get("parking") not in OFF_GROUND and t.get(
        "building", "no") == "no" and t.get("location") != "underground" and number(t.get("layer", "0").split(";")[0], 0) >= 0


def ground_regions():
    """The regions of ground.pkl. They stand there under their numbers (rx, rn), beside lists of all polygons by class."""
    with open(GROUND, "rb") as f:
        ground = pickle.load(f)
    lost = [r for r in C.regions() if r not in ground]
    if lost:
        raise KeyError(f"{GROUND} has no region {lost[:5]}")
    return [ground[r] for r in C.regions()]


def painted_bays():
    """Parking bays painted by the ground step: [n, 6] of e, n, unit vector from the tail to the nose, kind (0 in line, 1 slanted,
    2 upright, 3 on a car park), 1 = half on the kerb. Empty when the layers were made without ground.pkl."""
    return np.load(BAYS)


def ground_layers():
    """Carriageways and car parks of the ground step: every polygon that lies below the kerbs, and the painted bays. Bridges
    are not in that partition, their carriageways come from the tags."""
    out, bays = {"road": [], "lot": []}, [np.zeros((0, 6))]
    for region in ground_regions():
        bays.append(np.asarray(region["bay"], float).reshape(-1, 6))
        for tail in ("", "_outside"):
            for cls, polys in region["poly" + tail].items():
                if cls in ("water", "tram_paved"):
                    continue
                level = np.array([a[1] for a in region["attr" + tail][cls]])
                out["lot" if cls == "parking" else "road"] += [g for g, z in zip(polys, level) if z < KERB_LEVEL]
    out["road"] += [shapely.LineString(p).buffer(kerb_width(t) / 2, cap_style="flat", quad_segs=4) for _, p, _, t in O.load("lines")
                    if road_class(t) in CAR_CLASSES and on_deck(t)]
    return out, np.concatenate(bays)


def houses():
    """Outlines of everything the buildings step draws, without parts that hover."""
    zone = O.playable().buffer(O.MARGIN)
    shapely.prepare(zone)
    with open(BUILDINGS, "rb") as f:
        g = np.array([b["poly"] for b in pickle.load(f) if b["min_h"] < HOVER], dtype=object)
    return list(g[shapely.intersects(zone, g)])


def build():
    t0 = time.time()
    raw = osm_layers()
    source = {"road": "osm tags", "house": "osm outlines"}
    bays = np.zeros((0, 6))
    if GROUND.exists():
        ground, bays = ground_layers()
        raw |= ground
        source["road"] = GROUND.name
    if BUILDINGS.exists():
        raw["house"] = houses()
        source["house"] = BUILDINGS.name
    raw["drive"] = raw["road"] + raw["lot"]
    layers = {k: Layer(v) for k, v in raw.items()}
    print(f"street layers from {source}:", {k: len(v.parts) for k, v in layers.items()}, f"{time.time() - t0:.0f} s")
    keep = {k: (v.parts, v.a, v.b) for k, v in layers.items()}
    np.save(BAYS, bays)
    with open(CACHE_FILE, "wb") as f:
        pickle.dump({"source": source, "layers": keep}, f, protocol=5)


def load():
    """(dict of Layer, dict that names the source of roads and houses). objects.py decides when the layers are made again: if
    every step did it by itself, a file that changes during a run would give steps that do not fit each other."""
    if not CACHE_FILE.exists():
        build()
    newer = [p.name for p in (C.OSM, GROUND, BUILDINGS) if p.exists() and p.stat().st_mtime > CACHE_FILE.stat().st_mtime]
    if newer:
        print(f"NOTE: the street layers are older than {' and '.join(newer)}; objects.py makes them again", flush=True)
    with open(CACHE_FILE, "rb") as f:
        d = pickle.load(f)
    out = {}
    for k, (parts, a, b) in d["layers"].items():
        out[k] = Layer.__new__(Layer).setup(parts, a, b)
    return out, d["source"]


if __name__ == "__main__":
    sys.exit(build())
