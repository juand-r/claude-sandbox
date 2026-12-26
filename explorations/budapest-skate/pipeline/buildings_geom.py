"""Step 2 of the building model: turn OSM outlines and parts into clean, non-overlapping pieces.

Input: BUILD/buildings_cache/osm.pkl (buildings_osm.py) and extra footprints (buildings_extra.py, optional).
Output: BUILD/buildings_cache/geom.pkl, a list of dicts
  id, poly, zone, tags (own tags over the tags of the outline), own (own tags of a part), parent (id of the outline), piece ('outline', 'part' or 'rest')

The result is a planar partition: no two pieces overlap, stacked parts are cut so that each spot belongs to the
piece that is highest there. Only pieces that really hover (canopies, corridors between houses) keep a min_h.
"""
import collections
import pickle
import re

import numpy as np
import shapely
import shapely.affinity
from scipy.spatial import cKDTree
from shapely import STRtree

import buildings_byhand
import buildings_osm
import common

OUT = buildings_osm.CACHE / "geom.pkl"

GRID = 0.01            # coordinates are rounded to 1 cm
LINE_TOL = 0.05        # a corner closer than this to the line of its neighbours is dropped
SNAP = 0.5             # walls of neighbours closer than this are made to touch
TOUCH = 0.12           # walls closer than this, or overlapping by less, count as touching
CONTACT = 0.02         # rounding leaves neighbours up to this far apart
MIN_AREA = 4.0         # smaller pieces are not drawn
STOP_KINDS = {"roof", "yes", "shelter"}      # what the map calls the shelter of a stop; other kinds are pavilions with walls
STOP_NARROW = 4.5      # m: a narrower "house" over a stop is a row of ready-made shelters, however long
STOP_SHELTER = 70.0    # m2: a larger roof over a stop is a hall, and the ready-made shelter goes (pack_props.py)
MIN_INRADIUS = 0.45    # thinner pieces are slivers
REST_MIN_AREA = 8.0    # the part of an outline that no building:part covers is kept above this area ...
REST_MIN_SHARE = 0.03  # ... and this share of the outline
SAME_HEIGHT = 0.05     # share by which two heights may differ and still be the same
SUPPORT_GAP = 1.0      # a part whose bottom is at most this far above the piece under it stands on it

# Values of building=* that are not drawn as buildings.
RIDES = {"big_wheel", "roller_coaster"}
SKIP = {"no", "demolished", "razed", "removed", "proposed", "ship", "boat", "ruins", "underground", "patio", "balcony", "wall", "collapsed", "foundation"}
HOVERING = {"roof", "carport", "canopy"}
# A tall chimney gets narrower towards the top. It is drawn in steps: share of its radius, share of its height.
CHIMNEY_STEPS = ((1.0, 0.04), (0.74, 0.35), (0.62, 0.70), (0.52, 1.0))
TALL_CHIMNEY = 100.0
MASTS = {"chimney", "water_tower", "storage_tank", "tank", "silo", "gasometer", "tower", "communications_tower", "cooling_tower", "digester"}
NUM = re.compile(r"^\s*([0-9]+(?:[.,][0-9]+)?)")


def number(text):
    """First number in a tag value ('7;9;1' -> 9 is handled by the caller), None if there is none."""
    m = NUM.match(text or "")
    return float(m.group(1).replace(",", ".")) if m else None


def levels(tags):
    """building:levels as a number; a list such as '7;9;1' means its largest value."""
    v = [number(p) for p in (tags.get("building:levels") or "").split(";")]
    v = [x for x in v if x is not None and 0 <= x < 60]
    return max(v) if v else None


def metres(tags, key):
    return number(tags.get(key))


def mast(tags):
    """Kind of a structure without storeys (chimney, tank, tower), None for houses."""
    kind, made = tags.get("building", "yes"), tags.get("man_made")
    if kind in MASTS:
        return kind
    return made if made in MASTS and kind in ("yes", "industrial", "service", "construction") and levels(tags) is None else None


def rough_range(tags):
    """Rough bottom and top (m) of a part, only to order parts that lie over each other."""
    top = metres(tags, "height")
    if top is None:
        lv = levels(tags)
        top = 3.3 * (lv + (number(tags.get("roof:levels")) or 0)) if lv is not None else None
    z0 = metres(tags, "min_height")
    if z0 is None:
        ml = number(tags.get("building:min_level") or tags.get("min_level"))
        z0 = 3.3 * ml if ml else 0.0
    if top is not None and top <= z0:
        top = z0 + 3.0
    return z0, top


def is_real(tags):
    """False for everything that has a building tag but does not stand above the ground today."""
    v = tags.get("building") or tags.get("building:part")
    if v in SKIP and not (v == "ruins" and metres(tags, "height")) or "demolished:building" in tags:
        return False
    if tags.get("historic") in ("ruins", "archaeological_site") and not (levels(tags) or metres(tags, "height")):
        return False                          # Roman walls and the like, knee-high
    if tags.get("location") == "underground" or tags.get("attraction") in RIDES:
        return False
    if (tags.get("layer") or "").startswith("-") and tags.get("location") not in ("surface", "outdoor"):
        return levels(tags) is not None and v not in ("garage", "garages", "parking", "bunker")
    return True


def polygons(g):
    return [p for p in shapely.get_parts(g) if shapely.get_type_id(p) == 3 and p.area > 0]


def _clean_ring(xy):
    """Drop repeated corners and corners that lie within LINE_TOL of the line of their neighbours."""
    p = [tuple(q) for q in xy[:-1]]
    changed = True
    while changed and len(p) > 3:
        changed = False
        i = 0
        while i < len(p) and len(p) > 3:
            ax, ay = p[i - 1]
            bx, by = p[i]
            cx, cy = p[(i + 1) % len(p)]
            dx, dy = cx - ax, cy - ay
            L = np.hypot(dx, dy)
            near = np.hypot(bx - ax, by - ay) < LINE_TOL or np.hypot(cx - bx, cy - by) < LINE_TOL
            if near or L < 1e-9 or abs(dx * (by - ay) - dy * (bx - ax)) / L < LINE_TOL:
                p.pop(i)
                changed = True
            else:
                i += 1
    return p if len(p) >= 3 else None


def clean(poly):
    """Round, repair and simplify one polygon. Returns a list of polygons (usually one)."""
    out = []
    for q in polygons(shapely.make_valid(shapely.set_precision(poly, GRID))):
        ext = _clean_ring(np.asarray(q.exterior.coords))
        if ext is None:
            continue
        holes = [_clean_ring(np.asarray(r.coords)) for r in q.interiors if shapely.Polygon(r).area > 1.0]
        r = shapely.Polygon(ext, [h for h in holes if h])
        if not r.is_valid:
            r = shapely.buffer(r, 0)
        for s in polygons(r):
            if s.area >= MIN_AREA and not shapely.buffer(s, -MIN_INRADIUS).is_empty:
                out.append(shapely.orient_polygons(s))
    return out


# ---------------------------------------------------------------------------------------------- parts

def split_parts(outlines, parts):
    """Cut outlines by their parts. Returns pieces with a planar partition inside each outline."""
    og = np.array([o["geom"] for o in outlines], dtype=object)
    pg = np.array([p["geom"] for p in parts], dtype=object)
    pi, oi = STRtree(og).query(pg, predicate="intersects")
    share = shapely.area(shapely.intersection(pg[pi], og[oi])) / np.maximum(shapely.area(pg[pi]), 1e-6)
    home = {}
    for p, o, s in zip(pi, oi, share):
        if s > home.get(p, (0.3, None))[0]:
            home[p] = (s, o)
    group = collections.defaultdict(list)
    pieces = []
    for p in range(len(parts)):
        if p in home:
            group[home[p][1]].append(p)
        else:   # a part without an outline is a building of its own
            t = dict(parts[p]["tags"])
            t.setdefault("building", t.get("building:part", "yes"))
            pieces.append({"id": parts[p]["id"], "geom": pg[p], "tags": t, "own": t, "parent": parts[p]["id"], "piece": "outline"})
    for o, ob in enumerate(outlines):
        base = dict(ob["tags"])
        if o not in group:
            pieces.append({"id": ob["id"], "geom": og[o], "tags": base, "own": base, "parent": ob["id"], "piece": "outline"})
            continue
        z0b, topb = rough_range(base)
        rows = []
        for p in group[o]:
            z0, top = rough_range(parts[p]["tags"])
            rows.append([z0, top if top is not None else (topb or 9.0), p])
        covered = shapely.union_all(pg[[r[2] for r in rows]])
        rest = shapely.difference(og[o], covered)
        rows.sort(key=lambda r: -r[1])
        taken = shapely.Polygon()
        for k, (z0, top, p) in enumerate(rows):
            g = shapely.difference(pg[p], taken) if not taken.is_empty else pg[p]
            own = dict(parts[p]["tags"])
            if z0 > 0:
                below = [pg[q] for _, t2, q in rows[k + 1:] if t2 >= z0 - SUPPORT_GAP]
                if (topb or 9.0) >= z0 - SUPPORT_GAP and rest.area > 0:
                    below.append(rest)
                # Many towers are mapped with a bottom but without the piece under them: inside the outline they stand on the building.
                stands = below and shapely.area(shapely.intersection(shapely.union_all(below), pg[p])) > 0.3 * pg[p].area
                if stands:
                    for key in ("min_height", "building:min_level", "min_level"):
                        own.pop(key, None)
                    if own.get("height") is None and levels(own) is not None:
                        own["_z0"] = z0
            taken = shapely.union(taken, pg[p])
            if g.is_empty:
                continue
            t = {k2: v for k2, v in base.items() if k2 not in ("height", "building:levels", "min_height", "building:min_level", "roof:levels", "roof:height")}
            t.update(own)
            t.setdefault("_outline_height", base.get("height"))
            t.setdefault("_outline_levels", base.get("building:levels"))
            pieces.append({"id": f"{ob['id']}/{parts[p]['id']}", "geom": g, "tags": t, "own": own, "parent": ob["id"], "piece": "part"})
        if rest.area > max(REST_MIN_AREA, REST_MIN_SHARE * og[o].area):
            pieces.append({"id": f"{ob['id']}/0", "geom": rest, "tags": base, "own": tags_of_rest(base, [parts[p]["tags"] for p in group[o]]), "parent": ob["id"], "piece": "rest"})
    return pieces


def tags_of_rest(base, parts):
    """Tags of the ground that no part covers. When a part is just as high as the outline, the height of the outline may be meant for
    that part only (a tower on a low building). Such a rest is marked with _doubt, and buildings_height.py decides."""
    whole, highest = rough_range(base)[1], max(rough_range(t)[1] or 0 for t in parts)
    doubt = whole and abs(highest / whole - 1) < SAME_HEIGHT
    return {**base, "_doubt": "yes"} if doubt else base


def taper(pieces):
    """Tall chimneys as rings of growing height."""
    out = []
    for p in pieces:
        h = metres(p["tags"], "height") or 0
        if p["tags"].get("man_made") != "chimney" or h < TALL_CHIMNEY:
            out.append(p)
            continue
        scaled = [shapely.affinity.scale(p["geom"], r, r, origin="centroid") for r, _ in CHIMNEY_STEPS]
        for k, (_, share) in enumerate(CHIMNEY_STEPS):
            g = scaled[k].difference(scaled[k + 1]) if k + 1 < len(scaled) else scaled[k]
            height = {"height": f"{share * h:.0f}"}
            out.append({**p, "geom": g, "tags": {**p["tags"], **height}, "own": {**p["own"], **height}})
    return out


def explode(pieces):
    """One clean polygon per piece. Pieces that did not change since the last call are passed through."""
    out = []
    for p in pieces:
        if p.get("clean"):
            out.append(p)
        else:
            out += [{**p, "geom": q, "clean": True} for g in polygons(p["geom"]) for q in clean(g)]
    return out


# ---------------------------------------------------------------------------------------------- overlaps

def _rank(p):
    """Which of two overlapping pieces keeps the common ground: solid before canopy, then the smaller one (it was drawn for a reason)."""
    v = p["tags"].get("building") if p["piece"] != "part" else p["own"].get("building:part")
    return (0 if v in HOVERING else 1, -p["geom"].area)


def resolve_overlaps(pieces):
    """Give common ground to one of two overlapping pieces; overlaps thinner than TOUCH come from rounding and stay."""
    g = np.array([p["geom"] for p in pieces], dtype=object)
    i, j = STRtree(g).query(g, predicate="intersects")
    k = i < j
    i, j = i[k], j[k]
    common_ground = shapely.intersection(g[i], g[j])
    thick = ~shapely.is_empty(shapely.buffer(common_ground, -TOUCH / 2))
    i, j, size = i[thick], j[thick], shapely.area(common_ground[thick])
    dropped, changed, count = set(), set(), collections.Counter()
    for q in np.argsort(-size):
        a, b = int(i[q]), int(j[q])
        if a in dropped or b in dropped:
            continue
        if _rank(pieces[a]) < _rank(pieces[b]):
            a, b = b, a                       # a keeps the ground, b is cut
        small, large = (a, b) if g[a].area < g[b].area else (b, a)
        inter = shapely.intersection(g[a], g[b]).area
        ts = pieces[small]["tags"]
        hover = ts.get("building") in HOVERING
        same_kind = levels(ts) is None and "height" not in ts and ts.get("building") in ("yes", pieces[large]["tags"].get("building"))
        if inter > 0.7 * g[small].area and (hover or same_kind):
            dropped.add(small)                # a duplicate, or a canopy inside a house, tells us nothing new
            count["dropped"] += 1
            continue
        g[b] = shapely.difference(g[b], g[a])
        changed.add(b)
        count["cut"] += 1
    print("overlaps:", dict(count))
    return [{**p, "geom": x, "clean": n not in changed} for n, (p, x) in enumerate(zip(pieces, g)) if n not in dropped and not x.is_empty]


# ---------------------------------------------------------------------------------------------- snapping

def _merge_nodes(xy, tol):
    """Label corners closer than tol with a common node number (connected components)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    pairs = cKDTree(xy).query_pairs(tol, output_type="ndarray")
    m = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(xy), len(xy)))
    return connected_components(m, directed=False)[1]


def snap_walls(pieces, passes=3):
    """Close gaps of up to SNAP between neighbours by moving corners onto the neighbour's wall."""
    polys = [p["geom"] for p in pieces]
    for step in range(passes):
        g = np.array(polys, dtype=object)
        i, j = STRtree(g).query(g, predicate="dwithin", distance=SNAP)
        k = i < j
        i, j = i[k], j[k]
        d = shapely.distance(g[i], g[j])
        k = d > CONTACT
        i, j = i[k], j[k]
        if not len(i):
            break
        # corner list of every polygon with node numbers
        owner, ring_no, xy = [], [], []
        near = np.unique(np.concatenate([i, j]))
        a, b = STRtree(g).query(g[near], predicate="dwithin", distance=0.05)
        involved = np.unique(np.concatenate([near, b]))
        for n in involved:
            for r, ring in enumerate([g[n].exterior, *g[n].interiors]):
                c = np.asarray(ring.coords)[:-1]
                owner += [n] * len(c)
                ring_no += [r] * len(c)
                xy.extend(c)
        owner, ring_no, xy = np.array(owner), np.array(ring_no), np.array(xy)
        node = _merge_nodes(xy, 2 * GRID)
        degree = np.bincount(node)
        moved = {}
        at = collections.defaultdict(list)
        for q, n in enumerate(owner):
            at[n].append(q)
        for a, b in zip(i, j):
            for s, t in ((a, b), (b, a)):
                line = shapely.boundary(g[t])
                corners = shapely.points(np.asarray(shapely.get_coordinates(line)))
                for q in at[s]:
                    if node[q] in moved:
                        continue
                    pt = shapely.Point(xy[q])
                    dist = pt.distance(line)
                    if not CONTACT < dist < SNAP or degree[node[q]] > 1 and step == 0:
                        continue
                    dc = shapely.distance(pt, corners)
                    m = int(np.argmin(dc))
                    target = shapely.get_coordinates(corners[m])[0] if dc[m] < SNAP else shapely.get_coordinates(line.interpolate(line.project(pt)))[0]
                    moved[node[q]] = target
        new = xy.copy()
        for q in range(len(xy)):
            if node[q] in moved:
                new[q] = moved[node[q]]
        changed = kept = 0
        for n in involved:
            idx = at[n]
            if np.allclose(new[idx], xy[idx]):
                continue
            rings = collections.defaultdict(list)
            for q in idx:
                rings[ring_no[q]].append(tuple(new[q]))
            try:
                c = shapely.Polygon(rings[0], [v for r, v in rings.items() if r])
            except ValueError:
                kept += 1
                continue
            if c.is_valid and abs(c.area - g[n].area) < 0.12 * g[n].area + 1.0:
                polys[n] = c
                changed += 1
            else:
                kept += 1
        print(f"snap pass {step + 1}: {len(i)} gaps, {changed} outlines moved, {kept} left as they were")
    return [{**p, "geom": q, "clean": p.get("clean") and q is p["geom"]} for p, q in zip(pieces, polys)]


# ---------------------------------------------------------------------------------------------- main

def finish(pieces):
    """Give every piece its zone and a unique id; further polygons of one OSM object get '#2', '#3' behind a slash, so that the id of the object stays in front of it."""
    core, reach = common.core(), common.core().union(common.outer())
    centre = shapely.point_on_surface(np.array([p["geom"] for p in pieces], dtype=object))
    in_core, in_reach = shapely.contains(core, centre), shapely.contains(reach, centre)
    seen, out = collections.Counter(), []
    for k in np.argsort([-p["geom"].area for p in pieces], kind="stable"):
        if in_reach[k]:
            p = pieces[k]
            seen[p["id"]] += 1
            slash = "" if "/" in p["id"] else "/"
            out.append({"id": p["id"] if seen[p["id"]] == 1 else f"{p['id']}{slash}#{seen[p['id']]}", "poly": p["geom"],
                        "zone": "core" if in_core[k] else "outer",
                        **{x: p[x] for x in ("tags", "own", "parent", "piece")}})
    return out


def build(extra=()):
    data = buildings_osm.load()["buildings"]
    real = [b for b in data if is_real(b["tags"])]
    print(f"{len(data)} OSM objects, {len(data) - len(real)} are not standing buildings")
    pieces = split_parts([b for b in real if b["kind"] == "building"], [b for b in real if b["kind"] == "part"])
    pieces += list(extra)
    pieces = explode(taper(pieces))
    pieces = resolve_overlaps(pieces)
    pieces = explode(pieces)
    pieces = explode(snap_walls(pieces))
    pieces = explode(resolve_overlaps(pieces))
    return finish(pieces)


def load():
    """The pieces, with the corrections by hand in their tags."""
    with open(OUT, "rb") as f:
        return buildings_byhand.patch(pickle.load(f))


def stop_shelters(pieces):
    """Ids of the small buildings that the map draws for the shelter of a stop.  The ready-made shelter with bench and glass stands there already (objects_traffic.py, objects_shelters.py):
    a roof was a second one above the first, and what the map calls a house (building=yes) became a shed with four walls."""
    of = lambda t: t.get("amenity") == "shelter" and t.get("shelter_type") == "public_transport" and (t.get("building:part") or t.get("building")) in STOP_KINDS
    narrow = lambda g: min(np.linalg.norm(np.diff(shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:3], axis=0), axis=1)) < STOP_NARROW
    return {p["id"] for p in pieces if of(p["tags"]) and (p["poly"].area < STOP_SHELTER or p["tags"].get("building") != "roof" and narrow(p["poly"]))}


if __name__ == "__main__":
    import buildings_extra
    result = build(buildings_extra.load())
    ids = collections.Counter(p["id"] for p in result)
    assert max(ids.values()) == 1, [i for i, c in ids.items() if c > 1][:10]
    with open(OUT, "wb") as f:
        pickle.dump(result, f, protocol=5)
    print(len(result), "pieces", collections.Counter((p["zone"], p["piece"]) for p in result))
