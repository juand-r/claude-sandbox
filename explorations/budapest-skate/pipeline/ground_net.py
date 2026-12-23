"""Step 3 of the ground partition: the street network as smooth centre lines, and what stands beside it.

Every vehicle or pedestrian way is cut into blocks at the junctions, its corners are rounded a little, and it is
sampled every few metres. From each sample a ray goes to the left and one to the right. The rays tell how far the
next house, fence, lawn, parking bay, platform, neighbouring street or tram track is.
Result: BUILD/ground_cache/net.pkl, a dict with "blocks" (one entry for each block) and flat sample arrays.
"""
import pickle
import re

import cv2
import numpy as np
import shapely
from scipy import ndimage

import ground_osm
from common import core
from ground_osm import CACHE

NET_CACHE = CACHE / "net.pkl"
DENSITY_CACHE = CACHE / "density.npz"

STEP = 4.0            # sample spacing along a block, metres
RAY = 40.0            # length of the rays to each side
BEND_SHIFT = 0.25     # rounding a corner of a centre line may move it by at most this much
KEY = 1000.0          # node positions are compared on a 1 mm grid

STREET = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
          "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link", "busway"}
SKIP = {"proposed", "construction", "corridor", "elevator", "razed", "abandoned", "platform", "bus_stop", "services",
        "rest_area", "virtual", "ladder", "no", "disused", "emergency_bay", "via_ferrata"}


def number(s, default=None):
    """First number in a tag value ("5.5 m" -> 5.5)."""
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", s or "")
    return float(m.group(1).replace(",", ".")) if m else default


def kind(t):
    """What sort of way this is, or None when it does not touch the ground surface."""
    h = t["highway"]
    if h in SKIP or t.get("indoor", "no") != "no" or t.get("conveying"):
        return None
    if h in STREET:
        return "street"
    if h == "service":
        if t.get("name") and not t.get("service") and t.get("access") not in ("private", "customers"):
            return "street"          # side lanes of avenues, public lanes
        if t.get("psv") in ("yes", "designated") or t.get("bus") in ("yes", "designated"):
            return "street" if t.get("access") in (None, "no", "yes") and not t.get("service") else "service"
        return {"driveway": "driveway", "parking_aisle": "aisle", "parking": "aisle"}.get(t.get("service"), "service")
    if h == "track":
        return "track"
    if h == "raceway":
        return "service"
    if h == "pedestrian":
        return "walk"
    if h == "cycleway":
        return "cycle"
    if h == "steps":
        return "steps"
    if h in ("footway", "path", "bridleway"):
        return "foot"
    raise ValueError(f"unknown highway={h}")


def storey(t):
    """'ground', 'deck' (bridge) or 'under' (tunnel, underpass)."""
    layer = number(t.get("layer", "0").split(";")[0], 0.0)
    level = number(t.get("level", "0").split(";")[0], 0.0)
    tunnel, bridge = t.get("tunnel", "no"), t.get("bridge", "no")
    if bridge != "no":
        return "deck"
    if tunnel in ("yes", "passage", "covered"):
        return "under" if layer < 0 or tunnel == "yes" else "ground"
    if tunnel == "building_passage" and layer >= 0:
        return "ground"
    if layer < 0 and (tunnel != "no" or level < 0 or t.get("covered") == "yes"):
        return "under"
    if level < 0 and t["highway"] in ("footway", "steps", "pedestrian", "corridor") and "-" in t.get("level", ""):
        return "under" if t["highway"] != "steps" else "ground"
    if layer > 0:
        return "deck"
    return "ground"


def round_corners(c, shift=BEND_SHIFT):
    """Replace the corners of a polyline by short arcs that leave the line by at most `shift` metres."""
    if len(c) < 3:
        return c
    d = np.diff(c, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])
    u = d / ln[:, None]
    turn = np.arctan2(u[:-1, 0] * u[1:, 1] - u[:-1, 1] * u[1:, 0], (u[:-1] * u[1:]).sum(1))
    out = [c[:1]]
    for i, a in enumerate(turn, start=1):
        a_abs = abs(a)
        if a_abs < np.radians(1.5) or a_abs > np.radians(150):
            out.append(c[i:i + 1])
            continue
        t = min(0.5 * ln[i - 1], 0.5 * ln[i], shift / np.tan(a_abs / 4))
        n = max(2, int(np.ceil(a_abs / np.radians(6))) + 1)
        p0, p2 = c[i] - u[i - 1] * t, c[i] + u[i] * t
        s = np.linspace(0, 1, n)[:, None]
        out.append((1 - s) ** 2 * p0 + 2 * s * (1 - s) * c[i] + s ** 2 * p2)
    out.append(c[-1:])
    r = np.vstack(out)
    keep = np.ones(len(r), bool)
    keep[1:] = np.hypot(*np.diff(r, axis=0).T) > 0.02
    keep[-1] = True
    if not keep[-2] and len(r) > 2:
        keep[-2] = False
    return r[keep]


def densify(c, step):
    """Insert points so that no gap is longer than `step`; also returns the distance along the line."""
    ln = np.hypot(*np.diff(c, axis=0).T)
    parts = []
    for i, l in enumerate(ln):
        n = max(1, int(np.ceil(l / step - 1e-6)))
        parts.append(c[i] + (c[i + 1] - c[i]) * (np.arange(n) / n)[:, None])
    p = np.vstack(parts + [c[-1:]])
    return p, np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))))


def tangents(p):
    d = np.diff(p, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    t = np.vstack((d[:1], d[:-1] + d[1:], d[-1:]))
    n = np.hypot(t[:, 0], t[:, 1])
    bad = n < 1e-6
    t[bad] = np.vstack((d, d[-1:]))[bad]
    return t / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]


def node_key(c):
    return np.round(np.atleast_2d(c) * KEY).astype(np.int64)


def rail_on_deck(t):
    return t.get("bridge", "no") != "no"


def level_decks(osm):
    """Ids of ways tagged as bridges that cross nothing in the open.

    Below them lies a hall, a tunnel or a passage, so for a skater they are part of the ground.
    """
    decks, below = [], []
    for oid, g, t in osm["highway"]:
        if kind(t) is None:
            continue
        st = storey(t)
        if st == "deck":
            decks.append((oid, g))
        elif st == "ground":
            below.append(g)
    for oid, g, t in osm["rail"]:
        if rail_on_deck(t):
            decks.append((oid, g))
        elif t.get("tunnel", "no") == "no" and number(t.get("layer", "0").split(";")[0], 0) <= 0:
            below.append(g)
    below += [g for _, g, t in osm["line"] if t.get("waterway") in ("river", "stream", "canal", "ditch", "drain")
              and t.get("tunnel", "no") == "no"]
    below += [g for _, g, t in osm["area"] if t.get("natural") == "water" and g.area > 100]
    # bridges that share a node belong together
    parent = list(range(len(decks)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    at = {}
    for i, (_, g) in enumerate(decks):
        for k in map(tuple, node_key(shapely.get_coordinates(g)).tolist()):
            if k in at:
                parent[root(i)] = root(at[k])
            at[k] = i
    lines = np.array([g for _, g in decks], object)
    below = np.array(below, object)
    real = set()
    for i, j in zip(*shapely.STRtree(below).query(lines, predicate="intersects")):
        if below[j].geom_type != "LineString":
            real.add(root(i))
            continue
        shared = {tuple(k) for k in node_key(shapely.get_coordinates(lines[i])).tolist()} & \
                 {tuple(k) for k in node_key(shapely.get_coordinates(below[j])).tolist()}
        hit = shapely.get_coordinates(shapely.intersection(lines[i], below[j]))
        if any(tuple(k) not in shared for k in node_key(hit).tolist()):
            real.add(root(i))
    return {decks[i][0] for i in range(len(decks)) if root(i) not in real}


def make_blocks(highways, level):
    """Cut the ways at the nodes where streets, service ways and pedestrian streets meet."""
    ways = []
    for oid, g, t in highways:
        k = kind(t)
        if k is None or storey(t) == "under":
            continue
        c = shapely.get_coordinates(g)
        c = c[np.concatenate(([True], np.hypot(*np.diff(c, axis=0).T) > 1e-3))]
        if len(c) >= 2:
            ways.append((oid, c, t, k, "ground" if oid in level else storey(t)))
    # number of arms at each node, counted over the ways that have a kerb
    kerbed = ("street", "service", "walk", "driveway", "track", "aisle")
    keys, arms = [], []
    for _, c, _, k, _ in ways:
        if k in kerbed:
            a = np.full(len(c), 2)
            a[[0, -1]] = 1
            keys.append(node_key(c))
            arms.append(a)
    keys = np.vstack(keys)
    arms = np.concatenate(arms)
    uniq, inv = np.unique(keys, axis=0, return_inverse=True)
    count = np.bincount(inv.ravel(), arms)
    degree = {tuple(k): int(v) for k, v in zip(uniq.tolist(), count)}

    blocks = []
    for oid, c, t, k, st in ways:
        cut = [0, len(c) - 1]
        if k in kerbed:
            nk = node_key(c)
            cut = sorted({0, len(c) - 1} | {i for i in range(1, len(c) - 1) if degree[tuple(nk[i].tolist())] > 2})
        for a, b in zip(cut[:-1], cut[1:]):
            blocks.append({"id": oid, "tags": t, "kind": k, "storey": st, "raw": c[a:b + 1]})
    return blocks, degree


def _first_hit(p, d, layer, skip_inside=True):
    """Distance from each point p along direction d to the first object of the layer (inf when none within RAY)."""
    out = np.full(len(p), np.inf, np.float32)
    if len(layer) == 0:
        return out
    tree = shapely.STRtree(layer)
    chunk = 100_000
    for a in range(0, len(p), chunk):
        q = p[a:a + chunk]
        rays = shapely.linestrings(np.stack((q, q + d[a:a + chunk] * RAY), 1))
        i, j = tree.query(rays, predicate="intersects")
        hit = shapely.distance(shapely.points(q[i]), shapely.intersection(rays[i], layer[j]))
        if skip_inside:  # the point lies in the object, which is then a background, not an obstacle
            ok = hit > 0.05
            i, hit = i[ok], hit[ok]
        np.minimum.at(out, a + i, hit.astype(np.float32))
    return out


def solid_building(t):
    """True when the building stands on the ground (not a canopy, a bridge or an underground structure)."""
    if t.get("building", "no") == "no" and t.get("building:part", "no") == "no":
        return False
    if t.get("building") in ("roof", "carport", "canopy", "bridge", "ship", "ruins", "construction") \
            or t.get("building:part") in ("roof", "canopy"):
        return False
    if t.get("location") in ("underground", "roof", "overhead"):
        return False
    if number(t.get("layer", "0"), 0) < 0 and t.get("location") not in ("surface", "partially_underground"):
        return False
    if t.get("building", "no") == "no":
        return False  # parts lie within an outline that is in the list too
    return number(t.get("min_height", "0"), 0) < 2 and number(t.get("building:min_level", "0"), 0) < 1


GREEN = {("landuse", "grass"), ("landuse", "flowerbed"), ("landuse", "meadow"), ("natural", "scrub"),
         ("natural", "grassland"), ("natural", "shrubbery"), ("leisure", "garden"), ("landuse", "village_green"),
         ("landuse", "forest"), ("natural", "wood"), ("leisure", "park"), ("natural", "heath")}


def obstacle_layers(osm):
    """Named arrays of geometries that the rays look for."""
    def arr(gen):
        a = [g for g in gen]
        return np.array(a, dtype=object) if a else np.empty(0, object)

    layers = {
        "bld": arr(g for _, g, t in osm["building"] if solid_building(t)),
        "fence": arr(g for _, g, t in osm["barrier"]
                     if t.get("barrier") in ("fence", "wall", "hedge", "retaining_wall", "city_wall", "gate")),
        "green": arr(shapely.boundary(g) for _, g, t in osm["area"] if any(t.get(k) == v for k, v in GREEN)),
        "park": arr(g for _, g, t in osm["area"] if t.get("amenity") in ("parking", "parking_space")
                    and t.get("parking") not in ("underground", "multi-storey", "rooftop")),
        "plat": arr(g for _, g, t in osm["area"] if "platform" in (t.get("railway"), t.get("public_transport"),
                                                                    t.get("highway"))),
        "side": arr(g for _, g, t in osm["highway"] if t.get("footway") == "sidewalk"
                    or (t["highway"] == "cycleway" and t.get("foot") in ("yes", "designated"))),
        "tram": arr(g for _, g, t in osm["rail"] if t["railway"] in ("tram", "light_rail", "rail")
                    and t.get("tunnel", "no") in ("no", "building_passage")),
        "kerb": arr(g for _, g, t in osm["barrier"] if t.get("barrier") == "kerb"),
    }
    return layers


def build_density(osm):
    """Share of the ground covered by houses, smoothed over about 60 m, on a 10 m grid."""
    e0, n0, e1, n1 = (np.floor(v / 10) * 10 for v in core().buffer(ground_osm.MARGIN).bounds)
    cell = 2.5
    nx, ny = int((e1 - e0) / 10) * 4, int((n1 - n0) / 10) * 4
    img = np.zeros((ny, nx), np.uint8)
    for _, g, t in osm["building"]:
        if solid_building(t):
            for p in shapely.get_parts(g):
                rings = [np.round((shapely.get_coordinates(r) - (e0, n0)) / cell - 0.5).astype(np.int32)
                         for r in shapely.get_rings(p)]
                cv2.fillPoly(img, rings, 1)
    share = img.reshape(ny // 4, 4, nx // 4, 4).mean((1, 3)).astype(np.float32)
    np.savez_compressed(DENSITY_CACHE, density=ndimage.gaussian_filter(share, 5.0), e0=e0, n0=n0)


def density(e, n, _cache={}):
    """Share of built-up ground around the points (e, n): about 0.5 in inner Pest, 0.15 to 0.25 among villas."""
    if not _cache:
        with np.load(DENSITY_CACHE) as z:
            _cache.update({k: z[k] for k in z.files})
    d = _cache["density"]
    i = np.clip(((np.asarray(e) - _cache["e0"]) / 10).astype(int), 0, d.shape[1] - 1)
    j = np.clip(((np.asarray(n) - _cache["n0"]) / 10).astype(int), 0, d.shape[0] - 1)
    return d[j, i]


def build():
    osm = ground_osm.load("highway", "rail", "barrier", "building", "area", "line")
    build_density(osm)
    level = level_decks(osm)
    print(len(level), "bridges over nothing but halls or passages count as ground")
    blocks, degree = make_blocks(osm["highway"], level)
    pts, tan, idx, along = [], [], [], []
    start = 0
    for b in blocks:
        c = round_corners(b["raw"])
        p, s = densify(c, STEP)
        b["first"], b["last"] = start, start + len(p)
        b["length"] = float(s[-1])
        start += len(p)
        pts.append(p)
        tan.append(tangents(p))
        along.append(s)
    pts, tan, along = np.vstack(pts), np.vstack(tan), np.concatenate(along)
    block_of = np.repeat(np.arange(len(blocks)), [b["last"] - b["first"] for b in blocks])
    left = np.column_stack((-tan[:, 1], tan[:, 0]))
    print(f"{len(blocks)} blocks, {len(pts)} samples")

    need = np.isin([b["kind"] for b in blocks], ("street", "service", "walk", "driveway", "aisle", "track"))[block_of]
    walked = np.isin([b["kind"] for b in blocks], ("foot", "cycle"))[block_of]
    layers = obstacle_layers(osm)
    # neighbouring streets: their centre lines, to find dual carriageways
    street_lines = np.array([shapely.linestrings(b["raw"]) for b in blocks if b["kind"] == "street"], dtype=object)
    prof = {}
    for name, geoms in {**layers, "street": street_lines}.items():
        for side, sign in (("L", 1), ("R", -1)):
            v = np.full(len(pts), np.inf, np.float32)
            at = need | walked if name in ("bld", "fence") else need
            v[at] = _first_hit(pts[at], sign * left[at], geoms, skip_inside=name != "green")
            prof[name + side] = v
        print(name, len(geoms), "hits within 15 m: %.2f" % np.mean(prof[name + "L"][need] < 15))
    # a lawn whose far edge is hit from inside is a background, not an obstacle
    green = np.array([g for _, g, t in osm["area"] if any(t.get(k) == v for k, v in GREEN)], dtype=object)
    i, _ = shapely.STRtree(green).query(shapely.points(pts), predicate="within")
    inside = np.zeros(len(pts), bool)
    inside[i] = True
    prof["in_green"] = inside
    with open(NET_CACHE, "wb") as f:
        pickle.dump({"blocks": blocks, "degree": degree, "p": pts, "t": tan, "s": along, "block": block_of,
                     "prof": prof, "level": level}, f, protocol=5)


def load():
    if not NET_CACHE.exists():
        build()
    with open(NET_CACHE, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    build()
