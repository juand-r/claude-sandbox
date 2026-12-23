"""Step 6 of the ground partition: one region becomes a gap-free set of polygons.

1. All outlines of the source polygons, houses and the region's edge are cut at their crossings (noding). The result
   is a network of lines whose meshes (faces) cannot overlap and leave nothing out.
2. Every face takes the class of the source with the highest priority that covers it.
3. Faces that nothing covers get a class from what touches them, from the land use around and from the vegetation
   index. Narrow ones join a neighbour.
4. Equal neighbours are merged, thin parts are given away, shared edges are simplified together.
"""
import sys

import numpy as np
import shapely
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components
from skimage import measure

import ground_green
import ground_net
import ground_sources as gs
from common import REGION, core
from ground_roads import DENSE
from ground_sources import CODE, LOW, P_BED, P_ROAD, RAISED

GRID = 0.001              # all corners lie on a 1 mm grid
MARGIN = 20.0             # the region is worked on with this margin, so that neighbours decide alike at the seam
MIN_WIDTH = 0.3           # anything thinner joins a neighbour ...
MIN_AREA = 0.5            # ... and anything smaller than this, in square metres,
MIN_PAVED = 4.0           # or than this when it is a bit of carriageway, pavement or tram bed
POLYGON, MULTIPOLYGON = 3, 6         # type numbers in shapely
QUAY_REACH, QUAY_WIDTH = 25.0, 40.0  # largest distance from the river and largest mean width of a quay, metres
MAX_OVERLAP = 0.01        # square metres in a region that may be covered twice because of rounding
PAVED = {CODE["road"], CODE["sidewalk"], CODE["tram_paved"], CODE["concrete"]}
SHORT_BED = 220.0         # raised tram bed smaller than this between two roadways is level with them
KERB_SMOOTH = 2.5         # notches and bumps of a kerb line narrower than twice this are levelled ...
KERB_PATCH = 5.0          # ... when they are smaller than this, in square metres
TRACK_GAP = 1.4           # strips between tracks narrower than twice this belong to the tram bed
NARROW = 1.3              # an unmapped rest thinner than this is no surface of its own
CENTRE, CENTRE_RADIUS = (1300.0, 300.0), 3500.0      # the inner city is kept finer
SIMPLIFY = (0.20, 0.30)   # square root of the smallest triangle kept by the simplifier: centre, elsewhere.
                          # On a kerb of 6 m radius 0.20 allows 5 cm, 0.30 about 9 cm of deviation.
HOUSE, OUT, NONE = 250, 251, 255
GREEN_OFF = 0.20          # vegetation index in March that separates lawn from paving (see docs/sources/ground.md)

ROADLIKE = {"street", "service", "driveway", "aisle", "corner"}


def segments_of(polys):
    """Directed boundary segments of polygons: start, end, polygon index. Coordinates in whole millimetres."""
    ring, poly_of_ring = shapely.get_rings(polys, return_index=True)
    c, ring_of = shapely.get_coordinates(ring, return_index=True)
    c = np.round(c / GRID).astype(np.int64)
    same = ring_of[:-1] == ring_of[1:]
    return c[:-1][same], c[1:][same], poly_of_ring[ring_of[:-1][same]]


def edge_pairs(polys):
    """Shared edges: arrays (a, b, start, end) where polygon a lies on one side of the segment and b on the other.

    b is -1 where the edge has no neighbour.
    """
    s, e, f = segments_of(polys)
    flip = (s[:, 0] > e[:, 0]) | ((s[:, 0] == e[:, 0]) & (s[:, 1] > e[:, 1]))
    lo, hi = np.where(flip[:, None], e, s), np.where(flip[:, None], s, e)
    order = np.lexsort((hi[:, 1], hi[:, 0], lo[:, 1], lo[:, 0]))
    lo, hi, f, flip = lo[order], hi[order], f[order], flip[order]
    same = np.all(lo[1:] == lo[:-1], 1) & np.all(hi[1:] == hi[:-1], 1)
    first = np.concatenate(([True], ~same))
    idx = np.flatnonzero(first)
    size = np.diff(np.append(idx, len(first)))
    a = f[idx]
    b = np.where(size >= 2, f[np.minimum(idx + 1, len(f) - 1)], -1)
    # keep the direction in which polygon a walks the edge
    st = np.where(flip[idx][:, None], hi[idx], lo[idx])
    en = np.where(flip[idx][:, None], lo[idx], hi[idx])
    return a, b, st, en


class Mesh:
    """Faces of the arrangement with their neighbours."""

    def __init__(self, faces):
        self.f = faces
        self.area = shapely.area(faces)
        self.perim = shapely.length(faces)
        a, b, st, en = edge_pairs(faces)
        ln = np.hypot(*((en - st) * GRID).T)
        ok = b >= 0
        i = np.concatenate((a[ok], b[ok]))
        j = np.concatenate((b[ok], a[ok]))
        w = np.concatenate((ln[ok], ln[ok]))
        key = i.astype(np.int64) * len(faces) + j
        u, inv = np.unique(key, return_inverse=True)
        self.i, self.j = (u // len(faces)).astype(int), (u % len(faces)).astype(int)
        self.w = np.bincount(inv, w)
        self.start = np.searchsorted(self.i, np.arange(len(faces) + 1))

    def near(self, k):
        s = slice(self.start[k], self.start[k + 1])
        return self.j[s], self.w[s]

    @property
    def width(self):
        return 2 * self.area / np.maximum(self.perim, 1e-9)


def bare_ground(ndvi, box):
    """Polygons where the vegetation index shows no plants, with smooth outlines."""
    e0, n0, e1, n1 = box.bounds
    step = 2.5
    x, y = np.arange(e0 - 20, e1 + 20 + step, step), np.arange(n0 - 20, n1 + 20 + step, step)
    v = ground_green.sample(ndvi, "leaf_off", *np.meshgrid(x, y))
    v = ndimage.gaussian_filter(np.nan_to_num(v, nan=0.0), 1.6)
    v[[0, -1]] = 1.0
    v[:, [0, -1]] = 1.0
    rings = []
    for c in measure.find_contours(v, GREEN_OFF):
        if len(c) >= 8:
            r = shapely.polygons(np.column_stack((x[0] + c[:, 1] * step, y[0] + c[:, 0] * step)))
            rings.append(shapely.simplify(r, 0.6))
    if not rings:
        return shapely.Polygon()
    rings = [r for r in shapely.make_valid(np.array(rings, object)) if shapely.area(r) > 250]
    g = shapely.Polygon()
    for r in sorted(rings, key=lambda r: -shapely.area(r)):     # nested rings alternate between bare and green
        g = shapely.symmetric_difference(g, r)
    inside = shapely.point_on_surface(shapely.get_parts(shapely.normalize(g)))
    if len(inside):
        px = shapely.get_coordinates(inside)
        val = ndimage.map_coordinates(v, [(px[:, 1] - y[0]) / step, (px[:, 0] - x[0]) / step], order=1)
        if np.median(val) > GREEN_OFF:
            g = shapely.difference(shapely.box(e0 - 20, n0 - 20, e1 + 20, n1 + 20), g)
    return g


def only_polygons(g):
    """Where two polygons just touch, an overlay leaves lines and points beside the polygons. Such a mixture has no
    outline, so drop all but the polygons."""
    g = np.atleast_1d(g)
    for i in np.flatnonzero(~np.isin(shapely.get_type_id(g), (POLYGON, MULTIPOLYGON))):
        parts = shapely.get_parts(shapely.get_parts(g[i]))
        g[i] = shapely.multipolygons(parts[shapely.get_type_id(parts) == POLYGON])
    return g


def clip(polys, window):
    return only_polygons(shapely.intersection(polys, window))


def arrange(shapes, cuts):
    """Faces of all outlines together."""
    lines = [shapely.boundary(s) for s in shapes if not shapely.is_empty(s)] + list(cuts)
    if any(line is None for line in lines):
        raise RuntimeError("an outline is missing")
    net = shapely.union_all(lines, grid_size=GRID)
    f = shapely.get_parts(shapely.polygonize([net]))
    return f


def small_parts(g, limit):
    parts = shapely.get_parts(g)
    return shapely.union_all(parts[(shapely.area(parts) < limit) & (shapely.area(parts) > 1e-4)])


def smooth_streets(g, t):
    """Level the notches and bumps of the kerbs, and close the narrow gaps between tram tracks."""
    def add(poly, cls, surface, lift, prio, use):
        poly = only_polygons(poly)[0]
        if not shapely.is_empty(poly):
            for k, v in (("cls", CODE[cls]), ("surf", surface), ("lift", lift), ("prio", prio), ("use", use)):
                t[k] = np.append(t[k], v)
            out.append(poly)

    def grow(poly, r):
        return shapely.buffer(poly, r, quad_segs=6)

    out = []
    g = g.copy()
    street = np.isin(t["use"], ["street", "corner"]) & (t["lift"] == LOW)
    bed = t["cls"] == CODE["tram_paved"]
    if street.any():
        all_ = shapely.union_all(g[street])
        notch = small_parts(shapely.difference(grow(grow(all_, KERB_SMOOTH), -KERB_SMOOTH), all_), KERB_PATCH)
        full = shapely.union(all_, notch)
        bump = small_parts(shapely.difference(full, grow(grow(full, -KERB_SMOOTH), KERB_SMOOTH)), KERB_PATCH)
        i, j = shapely.STRtree(shapely.get_parts(bump)).query(g[street], predicate="intersects")        # i ascends
        cut, k = np.unique(i, return_inverse=True)
        cut = np.flatnonzero(street)[cut]
        g[cut] = shapely.difference(g[cut], shapely.multipolygons(shapely.get_parts(bump)[j], indices=k))
        add(shapely.difference(notch, bump), "road", "asphalt", LOW, P_ROAD - 0.5, "fill")
    if bed.any():
        all_ = shapely.union_all(g[bed])
        gap = shapely.difference(grow(grow(all_, TRACK_GAP), -TRACK_GAP), grow(all_, -0.01))
        add(gap, "tram_paved", "asphalt", gs.TRAM_BED, P_BED - 0.5, "bed")
    return (np.append(g, np.array(out, object)) if out else g), t


def layers_of(d, window):
    """Sources merged by equal attributes, cut to the window: fewer lines to cross. (arrange puts all on the grid.)"""
    g = clip(d["g"], window)
    keep = ~shapely.is_empty(g)
    g = g[keep]
    t = {k: d[k][keep] for k in ("cls", "surf", "lift", "prio", "use")}
    g, t = smooth_streets(g, t)
    groups = {}
    for i in range(len(g)):
        groups.setdefault((t["cls"][i], t["surf"][i], t["lift"][i], round(t["prio"][i], 3), t["use"][i]), []).append(i)
    merged = [shapely.union_all(g[v]) if len(v) > 1 else g[v[0]] for v in groups.values()]
    return g, t, merged


def label(faces, d_geoms, t, houses, n_house):
    """Winning source of every face. Returns (index of the source or -1, is house, house index, tram bed below)."""
    pts = shapely.point_on_surface(faces)
    tree = shapely.STRtree(pts)                                  # points in the tree: see owner_of
    j, i = tree.query(d_geoms, predicate="intersects")
    # a crossing needs a surface of its own only on ballast, lawns and islands, not on pavements and paved tracks
    walk = np.zeros(len(faces), bool)
    walk[i[np.isin(t["use"][j], ["pavement", "walk"]) | ((t["cls"][j] == CODE["plaza"]) & (t["use"][j] == "area"))
           | (t["cls"][j] == CODE["tram_paved"])]] = True
    keep = ~((t["use"][j] == "crossing") & walk[i])
    i, j = i[keep], j[keep]
    order = np.lexsort((t["prio"][j], i))
    i, j = i[order], j[order]
    last = np.concatenate((i[1:] != i[:-1], [True])) if len(i) else np.zeros(0, bool)
    win = np.full(len(faces), -1)
    win[i[last]] = j[last]
    bed = np.zeros(len(faces), bool)
    bed[i[t["use"][j] == "bed"]] = True
    house = np.full(len(faces), -1)
    if n_house:
        b, a = tree.query(houses, predicate="intersects")
        house[a] = b
    return pts, win, house, bed


def rest_classes(mesh, cls, surf, lift, use, house, d, pts, ndvi, window):
    """Class for the faces that no source covers."""
    rest = np.flatnonzero(cls == NONE)
    if len(rest) == 0:
        return

    def put(k, name, surface, purpose):
        cls[k], surf[k], lift[k], use[k] = CODE[name], surface, RAISED, purpose

    def take(k, j, w, mask):
        """Same surface as the neighbour of the wanted sort with the longest common edge."""
        ok = mask[j]
        q = j[ok][np.argmax(w[ok])]
        cls[k], surf[k], lift[k], use[k] = cls[q], surf[q], lift[q], use[q]

    # vegetation index of each face: mean over a 5 m grid, else the value at one inner point
    e0, n0, e1, n1 = window.bounds
    gx, gy = np.meshgrid(np.arange(e0 + 2.5, e1, 5.0), np.arange(n0 + 2.5, n1, 5.0))
    gx, gy = gx.ravel(), gy.ravel()
    big = rest[mesh.area[rest] > 60]
    i, j = shapely.STRtree(mesh.f[big]).query(shapely.points(gx, gy), predicate="within")
    px = shapely.get_coordinates(pts)
    green = {}
    for season in ("leaf_off", "leaf_on"):
        v = np.nan_to_num(ground_green.sample(ndvi, season, px[:, 0], px[:, 1]))
        gv = np.nan_to_num(ground_green.sample(ndvi, season, gx[i], gy[i]))
        n = np.bincount(j, minlength=len(big))
        m = np.bincount(j, gv, minlength=len(big)) / np.maximum(n, 1)
        v[big[n > 0]] = m[n > 0]
        green[season] = v
    zone = np.full(len(mesh.f), "", object)
    zones = sorted(d["zone"], key=lambda z: -shapely.area(z[1]))       # smaller zones win
    for name, g in zones:
        shapely.prepare(g)
        zone[rest[shapely.intersects(g, pts[rest])]] = name

    kinds = np.array(d["house_kind"], object)
    harea = shapely.area(d["house"])
    dense = ground_net.density(px[:, 0], px[:, 1])
    low = np.isin(use, ["street", "service", "driveway", "aisle", "corner", "bed"]) & (cls != HOUSE)
    walked = np.isin(use, ["pavement", "walk", "foot", "cycle"]) & (cls != HOUSE)
    walked |= (cls == CODE["plaza"]) & (use == "area")
    mapped = (use == "area") & ~walked
    for k in rest:
        j, w = mesh.near(k)
        per = mesh.perim[k]
        wide = 2 * mesh.area[k] / per
        by_low, by_walk, by_map = (w[m[j]].sum() / per for m in (low, walked, mapped))
        off, on = green["leaf_off"][k], green["leaf_on"][k]
        paved = off < GREEN_OFF
        is_house = house[j] >= 0
        by_house = w[is_house].sum() / per
        if by_low > 0.15 and by_map > 0.15 and by_low + by_map > 0.9 and wide < 2.5:
            take(k, j, w, low)                           # the lawn beside it was drawn up to the kerb: still road
            continue
        if wide < NARROW or mesh.area[k] < 4:
            continue                                     # joined to a neighbour later
        if by_low > 0.85 and mesh.area[k] < 4000:        # traffic island
            green_isle = wide > 2.0 and (off > 0.24 or (off > 0.17 and dense[k] < DENSE))
            put(k, "grass" if green_isle else "sidewalk", "grass" if green_isle else "concrete", "island")
            continue
        if dense[k] > 0.18 and by_walk > 0.2 and (mesh.area[k] < 150 or (wide < 5 and paved)):
            take(k, j, w, walked)                        # recess beside the pavement
            continue
        near = {}
        for h, l in zip(house[j[is_house]], w[is_house]):
            near[kinds[h]] = near.get(kinds[h], 0) + l
        main = max(near, key=near.get) if near else None
        small = bool(is_house.any()) and np.median(harea[house[j[is_house]]]) < 420
        z = zone[k]
        lush = "scrub" if on > 0.68 and off < 0.45 else "grass"
        if z == "square":
            c = "plaza" if paved else "grass"
        elif z == "park":
            c = "plaza" if off < 0.14 else "grass"
        elif z == "industry":
            c = "concrete" if off < 0.24 else lush
        elif z == "railway":
            c = "ballast" if off < 0.22 else lush
        elif z == "bare":
            c = "dirt" if off < 0.28 else lush
        elif z == "field":
            c = "dirt" if off < 0.28 else "grass"
        elif z == "public":
            c = "court" if off < 0.22 else "grass"
        elif by_house > 0.45 and main != "house":
            c = "court" if paved or mesh.area[k] < 120 else "yard"
        elif main == "house" or (main == "flats" and small):
            c = "court" if dense[k] > 0.35 and off < 0.15 else "yard"
        elif main == "industry":
            c = "concrete" if off < 0.24 else "grass"
        elif main == "public":
            c = "court" if off < 0.22 else "grass"
        elif main == "flats":
            c = "sidewalk" if off < 0.18 else "grass"
        elif on > 0.74:
            c = "forest"
        elif off < 0.19 and dense[k] > 0.08:
            if by_walk > 0.03:
                take(k, j, w, walked)
                continue
            c = "sidewalk"
        else:
            c = "dirt" if on < 0.25 else lush
        put(k, c, {"sidewalk": "asphalt", "plaza": "paving_stones"}.get(c, "unknown"), "rest")


def join_small(mesh, cls, surf, lift, use):
    """Faces without a class take the class of the neighbour with the longest common edge.

    Returns number and area of the faces that touch nothing but houses; they count as part of the houses.
    """
    todo = cls == NONE
    for _ in range(12):
        open_ = np.flatnonzero(todo)
        if len(open_) == 0:
            break
        new = {}
        for k in open_:
            j, w = mesh.near(k)
            ok = (cls[j] != NONE) & (cls[j] != HOUSE)
            if ok.any():
                # same class through several faces counts together
                score = {}
                for q, l in zip(j[ok], w[ok]):
                    key = (cls[q], surf[q], lift[q], use[q])
                    score[key] = score.get(key, 0) + l
                new[k] = max(score, key=score.get)
        if not new:
            break
        for k, v in new.items():
            cls[k], surf[k], lift[k], use[k] = v
            todo[k] = False
    yard = todo & (mesh.area > MIN_AREA) & (mesh.width > MIN_WIDTH)     # light wells between houses
    cls[yard], surf[yard], lift[yard], use[yard] = CODE["court"], "unknown", RAISED, "rest"
    todo &= ~yard
    cls[todo] = HOUSE                                   # cracks between houses that touch nothing else
    return int(todo.sum()), float(mesh.area[todo].sum())


def dissolve(faces, keys):
    """Union of faces with equal keys, as single polygons."""
    groups = {}
    for i, k in enumerate(keys):
        if k is not None:
            groups.setdefault(k, []).append(i)
    polys, key = [], []
    for k, v in groups.items():
        g = shapely.get_parts(shapely.coverage_union_all(faces[v]))
        polys.extend(g)
        key.extend([k] * len(g))
    return np.array(polys, object), key


def thin_parts(polys):
    """Parts of polygons that are narrower than MIN_WIDTH, as separate polygons."""
    r = MIN_WIDTH / 2
    wide = shapely.buffer(shapely.buffer(polys, -r, join_style="mitre"), r * 1.05, join_style="mitre")
    wide = shapely.make_valid(wide)                              # a mitred outline crosses itself now and then
    rest = shapely.difference(polys, wide)
    parts, of = shapely.get_parts(rest, return_index=True)
    a = shapely.area(parts)
    long_ = a > 0.05
    return parts[long_], of[long_]


ELSEWHERE, REST, CORE = 0, 1, 2      # outside the region, in the region but outside the core, in the core


def place_of(pts, box):
    shapely.prepare(core())
    return np.where(shapely.contains(box, pts), np.where(shapely.contains(core(), pts), CORE, REST), ELSEWHERE)


def level_beds(mesh, cls, lift):
    """Short pieces of raised tram bed inside a junction are level with the road."""
    bed = (cls == CODE["tram_paved"]) & (lift == gs.TRAM_BED)
    ok = bed[mesh.i] & bed[mesh.j]
    n = len(cls)
    group = connected_components(sparse.coo_matrix((np.ones(ok.sum()), (mesh.i[ok], mesh.j[ok])), (n, n)), False)[1]
    area = np.bincount(group, mesh.area * bed, minlength=n)
    lift[bed & (area[group] < SHORT_BED)] = LOW


def absorb(polys, key, look, box, window):
    """Thin tails and necks and very small polygons go to a neighbour. Only the polygons with an index in `look` are
    examined. Returns polygons, keys, number and area of the bits that have no neighbour, and the indices of the
    polygons that are new."""
    thin, of = thin_parts(polys[look])
    of = look[of]
    limit = np.array([MIN_PAVED if k[0] in PAVED else MIN_AREA for k in key])
    small = np.isin(np.arange(len(polys)), look) & (shapely.area(polys) < limit)
    if len(thin) == 0 and not small.any():
        return polys, key, 0, 0.0, np.zeros(0, int)
    # only the polygons concerned and those that touch them are cut again
    pieces = np.concatenate((clip(thin, window), polys[small]))
    j = shapely.STRtree(polys).query(pieces, predicate="dwithin", distance=0.01)[1]
    part = np.unique(np.concatenate((of, np.flatnonzero(small), j)))
    rest = np.setdiff1d(np.arange(len(polys)), part)
    old, old_key, small = polys[part], [key[i] for i in part], small[part]
    faces = arrange(list(old) + list(pieces), [])
    pts = shapely.point_on_surface(faces)
    owner = owner_of(pts, old)
    faces, pts, owner = (v[owner >= 0] for v in (faces, pts, owner))
    is_thin = small[owner]
    if len(thin):
        is_thin |= owner_of(pts, thin) >= 0
    cls = np.array([old_key[o][0] for o in owner])
    surf = np.array([old_key[o][1] for o in owner], object)
    lift = np.array([old_key[o][2] for o in owner])
    use = np.full(len(faces), "", object)
    place = place_of(pts, box)
    mesh = Mesh(faces)
    cls[is_thin] = NONE
    lost = join_small(mesh, cls, surf, lift, use)
    keys = [None if c == HOUSE else (int(c), s, float(l), int(i)) for c, s, l, i in zip(cls, surf, lift, place)]
    new, new_key = dissolve(faces, keys)
    return np.concatenate((polys[rest], new)), [key[i] for i in rest] + new_key, *lost, len(rest) + np.arange(len(new))


def owner_of(pts, polys):
    """Index of the polygon that holds each point, -1 for none. The points are in the tree, so that every polygon is
    prepared once: much faster for the street network, which is one polygon with thousands of corners."""
    j, i = shapely.STRtree(pts).query(polys, predicate="contains")
    owner = np.full(len(pts), -1)
    owner[i] = j
    return owner


def overlap_area(polys):
    i, j = shapely.STRtree(polys).query(polys, predicate="overlaps")
    m = i < j
    return float(shapely.area(shapely.intersection(polys[i[m]], polys[j[m]])).sum())


def misfits(polys):
    """Indices of the polygons that run beside each other without having the same corners there."""
    a, b, st, en = edge_pairs(polys)
    alone = b < 0                                                # along a house, at the seam, or a misfit
    a, st, en = a[alone], st[alone] * GRID, en[alone] * GRID
    lines = shapely.linestrings(np.stack((st, en), 1))
    i, j = shapely.STRtree(lines).query(shapely.points((st + en) / 2), predicate="dwithin", distance=1.5 * GRID)
    other = a[i] != a[j]
    return np.unique(np.concatenate((a[i[other]], a[j[other]])))


def mend(polys, key):
    """Cutting again rounds some corners to the next millimetre on one side of an edge only: line the edges up."""
    part = misfits(polys)
    if len(part) == 0:
        return polys, key
    rest = np.setdiff1d(np.arange(len(polys)), part)
    old, old_key = polys[part], [key[i] for i in part]
    faces = arrange(list(old), [])
    owner = owner_of(shapely.point_on_surface(faces), old)
    crack = (owner < 0) & (shapely.area(faces) < 0.02)
    faces, owner, crack = (v[(owner >= 0) | crack] for v in (faces, owner, crack))
    if crack.any():
        mesh = Mesh(faces)
        for k in np.flatnonzero(crack):
            near, w = mesh.near(k)
            near, w = near[owner[near] >= 0], w[owner[near] >= 0]
            owner[k] = owner[near[np.argmax(w)]] if len(near) else -1
    new, new_key = dissolve(faces, [old_key[o] if o >= 0 else None for o in owner])
    polys, key = np.concatenate((polys[rest], new)), [key[i] for i in rest] + new_key
    # what may be left are corners less than a millimetre beside a wall; anything more is an error
    part = misfits(polys)
    if len(part) and overlap_area(polys[part]) > MAX_OVERLAP:
        raise RuntimeError(f"the polygons of a region overlap by {overlap_area(polys[part]):.3f} m2")
    return polys, key


def quays(polys, key, d):
    """Bare unmapped strips along the Danube are stone quays, not earth."""
    river = d["g"][(d["cls"] == CODE["water"]) & (d["surf"] == "river")]
    bare = np.array([k[0] == CODE["dirt"] and k[1] == "unknown" for k in key], bool)
    bare &= 2 * shapely.area(polys) / shapely.length(polys) < QUAY_WIDTH
    if len(river) == 0 or not bare.any():
        return key
    i, _ = shapely.STRtree(river).query(polys, predicate="dwithin", distance=QUAY_REACH)
    at_river = np.isin(np.arange(len(polys)), i) & bare
    return [(CODE["setts"], "stone", *k[2:]) if q else k for k, q in zip(key, at_river)]


def partition(rx, rn, ndvi, d):
    """Polygons of one region, their keys (class code, surface, lift, CORE or REST) and numbers for the log.

    d: sources of the region (ground_sources.load_region)."""
    box = shapely.box(rx * REGION, rn * REGION, (rx + 1) * REGION, (rn + 1) * REGION)
    window = shapely.box(*(np.array(box.bounds) + MARGIN * np.array([-1, -1, 1, 1])))
    g, t, merged = layers_of(d, window)
    houses = clip(d["house"], window)
    house_all = shapely.union_all(houses) if len(houses) else shapely.Polygon()
    big_zones = shapely.union_all([z for n, z in d["zone"] if n in ("industry", "railway", "public", "bare", "field")])
    bare = clip(clip(bare_ground(ndvi, window), big_zones), window)[0]
    border = shapely.intersection(shapely.boundary(core()), window)
    faces = arrange(merged + [house_all, bare], [shapely.boundary(window), shapely.boundary(box), border])

    pts, win, house, bed = label(faces, g, t, houses, len(houses))
    n = len(faces)
    place = place_of(pts, box)
    cls = np.full(n, NONE)
    surf, use = np.full(n, "", object), np.full(n, "", object)
    lift = np.full(n, RAISED)
    has = win >= 0
    cls[has], surf[has], lift[has], use[has] = (t[k][win[has]] for k in ("cls", "surf", "lift", "use"))
    over = has & bed & np.isin(use, list(ROADLIKE)) & (lift == LOW)      # tracks in a carriageway
    cls[over], use[over] = CODE["tram_paved"], "bed"
    cls[house >= 0] = HOUSE
    built = shapely.area(faces[house >= 0]).sum()
    if abs(built - house_all.area) > 1 + 0.001 * house_all.area:
        raise RuntimeError(f"houses cover {house_all.area:.0f} m2, but their faces {built:.0f} m2")

    mesh = Mesh(faces)
    for k in np.flatnonzero(use == "fill"):              # smoothed bits of kerb take the surface of their street
        j, w = mesh.near(k)
        ok = np.isin(use[j], ["street", "corner"]) & (cls[j] != HOUSE)
        if ok.any():
            q = j[ok][np.argmax(w[ok])]
            cls[k], surf[k], lift[k], use[k] = cls[q], surf[q], lift[q], use[q]
    # what is left of a pavement between the kerb and a mapped square belongs to the square
    square = (cls == CODE["plaza"]) & (use == "area")
    for k in np.flatnonzero((use == "pavement") & (mesh.width < 1.8)):
        j, w = mesh.near(k)
        if w[square[j]].sum() > 0.3 * mesh.perim[k]:
            q = j[square[j]][np.argmax(w[square[j]])]
            cls[k], surf[k], lift[k], use[k] = cls[q], surf[q], lift[q], use[q]
    rest_area = mesh.area[cls == NONE].sum()
    rest_classes(mesh, cls, surf, lift, use, house, d, pts, ndvi, window)
    lost = join_small(mesh, cls, surf, lift, use)

    level_beds(mesh, cls, lift)
    keys = [None if c == HOUSE else (int(c), s, float(l), int(i)) for c, s, l, i in zip(cls, surf, lift, place)]
    polys, key = dissolve(faces, keys)
    look = np.arange(len(polys))
    for _ in range(3):
        polys, key, n_lost, a_lost, look = absorb(polys, key, look, box, window)
        lost = (lost[0] + n_lost, lost[1] + a_lost)
        if len(look) == 0:
            break
    polys, key = mend(polys, key)

    mine = np.array([k[3] != ELSEWHERE for k in key])           # the margin has done its work
    polys, key = polys[mine], [k for k, m in zip(key, mine) if m]
    key = quays(polys, key, d)
    centre = np.hypot((rx + 0.5) * REGION - CENTRE[0], (rn + 0.5) * REGION - CENTRE[1]) < CENTRE_RADIUS
    polys = simplify(polys, SIMPLIFY[0 if centre else 1])
    return polys, key, {"faces": n, "rest": rest_area, "lost": lost}


def simplify(polys, tolerance):
    """Simplify shared edges together; edges along houses and at the seams stay as they are."""
    out = shapely.coverage_simplify(polys, tolerance, simplify_boundary=False)
    if not shapely.is_valid(out).all():
        raise RuntimeError("simplified polygons are not valid")
    return out


if __name__ == "__main__":
    import time
    ndvi_ = ground_green.load()
    rx_, rn_ = int(sys.argv[1]), int(sys.argv[2])
    t0 = time.time()
    polys_, key_, info = partition(rx_, rn_, ndvi_, gs.load_region(rx_, rn_))
    print("seconds %.1f" % (time.time() - t0), len(polys_), info,
          "vertices", shapely.get_num_coordinates(polys_).sum())
