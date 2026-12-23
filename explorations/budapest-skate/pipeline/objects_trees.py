"""All single trees of the core, and the forests as polygons.

A tree comes from one of four sources, in this order of trust:
  osm     mapped one by one in OpenStreetMap (exact place, sometimes species and size)
  avenue  avenues that are known to be planted on both sides, set at regular distances behind the kerb
  row     tree rows of OpenStreetMap (natural=tree_row): crowns seen in the canopy map, gaps filled at regular distances
  canopy  every other crown found in the canopy height map (objects_crowns.py)
Size comes from the canopy map, species from the tags, the street, the park or the habits of the neighbourhood.
"""
import collections
import pickle
import re
import sys
import time

import numpy as np
import rasterio.features
import scipy.ndimage as ndi
import shapely
from rasterio.transform import from_origin
from scipy.spatial import cKDTree

import common as C
import objects_crowns as W
import objects_osm as O
import objects_species as S
import objects_streets as T
from objects_area import COURT_SHARE, PLACES, STREET_REACH, Places

OUT = O.CACHE / "trees.pkl"

SOURCES = {"osm": 0, "avenue": 1, "row": 2, "canopy": 3}
TREE = np.dtype([("e", "f4"), ("n", "f4"), ("h", "f4"), ("r", "f4"), ("species", "u1"), ("source", "u1"), ("place", "u1"),
                 ("pit", "u1"), ("rank", "u1")])

KERB_OFFSET = 1.0         # metres from the kerb to the middle of a street tree
PROMENADE_REACH = 9.0     # a tree this near to the middle of a promenade belongs to its rows
# A tree this near to the kerb is pulled onto the row behind the kerb. Crowns lean and the map of them is coarse.
SNAP_REACH = {"osm": 1.8, "row": 2.2, "canopy": 2.6}
SEEN = 2.5                # metres; the canopy map does not show a tree where it is lower than this
YOUNG = (4.0, 6.5)        # height of mapped trees that the canopy map does not show yet
GAP = 1.6                 # a gap in a row this many spacings long is filled
ROW_SPACING = 8.0
ROW_REACH = 3.6           # crowns this near to a mapped tree row belong to it
AVENUE_REACH = 6.5        # crowns and mapped rows this near to a tree of a known avenue are the same trees
MIN_SPACING = 2.0         # no two trees stand closer
CROWN_BLUR = 0.5          # metres by which the canopy map widens a crown
WIDEST = 0.5              # largest believable crown radius / height; wider crowns are several trees
SPLIT_MAX = 7
FOREST_MIN = 10_000.0     # m2, smaller woods are listed tree by tree
FOREST_CELL = 4.0         # metres, raster for the outline of closed woods
FOREST_RATIO = 0.27       # crown radius / height in a closed wood, where trees stand close
FOREST_OVERLAP = 1.15     # crowns together cover this many times the ground
FIRST_AVENUE_GAP = 7.0    # metres kept free of trees beside a crossing or junction
# The canopy map takes edges of roofs for small crowns. (size of the house in m2, crown radius in metres): at the wall of a house
# from this size on, crowns below this radius are left out. Wider crowns are not more frequent at walls than elsewhere.
ROOF_EDGE = ((90.0, 2.6), (600.0, 3.2))
CHUNK = 100_000           # trees whose species are drawn at once; keeps the memory low
MONUMENT_FREE = 3.0       # metres; a crown of the canopy map this near to a mapped statue is the statue itself

# Avenues that are planted all along: street -> (spacing, sides). "right" suits streets drawn as two one-way lines.
# 691 trees stand on the 3.3 km between Nyugati ter and Boraros ter: 9.5 m on each side.
AVENUES = {
    "Szent István körút": (9.5, "right"), "Teréz körút": (9.5, "right"), "Erzsébet körút": (9.5, "right"),
    "József körút": (9.5, "right"), "Margit körút": (9.5, "right"), "Vámház körút": (8.0, "right"),
    "Múzeum körút": (10.0, "right"), "Bartók Béla út": (9.0, "right"), "Stefánia út": (9.0, "both"),
}
PROMENADE = re.compile("setany|fasor|korzo|allee|promenad")
# How much a tree adds to the picture, by order of PLACES; the least important go first when the game draws fewer.
WEIGHT = np.array([2.2, 1.7, 1.0, 0.9, 1.1, 0.5, 1.0, 0.6, 1.2, 0.6, 1.0])
OKTOGON = (1762.0, 834.0)          # Andrassy ut has hackberries on the side of the city and ash trees beyond this point
ANDRASSY_AXIS = (0.72, 0.69)       # direction of the avenue away from the city

# ------------------------------------------------------------------ the four sources


def mapped_trees():
    """Trees of OpenStreetMap: positions, species codes, tagged height and crown radius (0 = not tagged), leaf type."""
    rows = [(e, n, t) for _, e, n, t in O.load("points") if t.get("natural") == "tree" and t.get("leaf_type") != "leafless"]
    xy = np.array([(e, n) for e, n, _ in rows])
    species = np.array([S.from_tags(t) for *_, t in rows], np.uint8)
    height = np.array([h if (h := T.number(t.get("height"), 0)) and 2 <= h <= 45 else 0 for *_, t in rows])
    crown = np.array([c / 2 if (c := T.number(t.get("diameter_crown"), 0)) and 2 <= c <= 36 else 0 for *_, t in rows])
    leaf = np.array([{"needleleaved": 2, "broadleaved": 1}.get(t.get("leaf_type"), 0) for *_, t in rows], np.uint8)
    return xy, species, height, crown, leaf


def match_crowns(xy, crowns, reach=0.85, least=2.4):
    """For each mapped tree the crown that covers it (-1 when none does)."""
    tree = cKDTree(np.column_stack([crowns["e"], crowns["n"]]))
    limit = np.maximum(crowns["r"] * reach, least)
    out = np.full(len(xy), -1)
    d, j = tree.query(xy, k=6, distance_upper_bound=float(limit.max()))
    ok = np.isfinite(d)
    score = np.full(d.shape, np.inf)
    score[ok] = d[ok] / limit[j[ok]]
    best = score.argmin(1)
    good = score[np.arange(len(xy)), best] <= 1
    out[good] = j[np.arange(len(xy)), best][good]
    return out


def avenue_points(layers):
    """Regular places behind the kerb of the known avenues: (xy, index of the avenue name)."""
    names = list(AVENUES)
    crossings = np.array([(e, n) for _, e, n, t in O.load("points")
                          if t.get("highway") in ("crossing", "traffic_signals") or t.get("railway") == "tram_stop"])
    keep_free = cKDTree(crossings)
    parts, which = [], []
    for _, p, _, t in O.load("lines"):
        name = t.get("name")
        if name not in AVENUES or T.road_class(t) not in ("primary", "secondary", "tertiary", "residential"):
            continue
        spacing, sides = AVENUES[name]
        c, d, _ = T.along(p, 1.0)
        left = np.column_stack([-d[:, 1], d[:, 0]])
        reach = T.kerb_width(t) / 2 + KERB_OFFSET
        for sign in ((-1,) if sides == "right" and t.get("oneway") == "yes" else (1, -1)):
            q = c + sign * left * reach
            dist, foot, normal, _ = layers["road"].nearest(q, 5.0)
            ok = np.isfinite(dist) & ((normal * left * sign).sum(1) > 0.8)  # skips the mouths of side streets
            parts.append((foot + normal * KERB_OFFSET)[ok])
            which.append(np.full(ok.sum(), names.index(name)))
    xy, which = np.concatenate(parts), np.concatenate(which)
    clear = {"house": 1.2, "road": KERB_OFFSET - 0.05, "track": 0.8}
    _, free = settle_mask(layers, xy, clear)
    free &= keep_free.query(xy)[0] > FIRST_AVENUE_GAP
    xy, which = xy[free], which[free]
    # Candidates stand every metre: walk along and take one for each spacing.
    accepted = []
    grid = collections.defaultdict(list)
    for i, (x, y) in enumerate(xy):
        s = AVENUES[names[which[i]]][0]
        gx, gy = int(x // 12), int(y // 12)
        if all((x - a) ** 2 + (y - b) ** 2 >= (0.97 * s) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1)
               for a, b in grid[gx + u, gy + v]):
            grid[gx, gy].append((x, y))
            accepted.append(i)
    return xy[accepted], which[accepted], names


def settle_mask(layers, xy, clearance):
    """Like settle, but the points stay: only tells which of them keep their clearance."""
    free = np.ones(len(xy), bool)
    for name, want in clearance.items():
        d, *_ = layers[name].nearest(xy, want + 0.5)
        free &= d >= want
    return xy, free


def row_points(crowns, mapped, mapped_species):
    """Trees of the mapped tree rows, at regular distances between the trees that are mapped one by one.

    The canopy map often melts neighbours in a row into one crown, so crowns only give the height, not the places.
    Returns xy, species (0 unknown), number of the row, spacing, and which crowns belong to a row.
    """
    cxy = np.column_stack([crowns["e"], crowns["n"]])
    ctree, mtree = cKDTree(cxy), cKDTree(mapped)
    used = np.zeros(len(cxy), bool)
    out = []
    row = 0
    for _, p, _, t in O.load("lines"):
        if t.get("natural") != "tree_row":
            continue
        line = shapely.LineString(p)
        if line.length < 4:
            continue
        species = S.from_tags(t)
        spacing = 3.5 if species in (S.CODE["lombardy"], S.CODE["thuja"]) else ROW_SPACING
        count = T.number(t.get("count", t.get("tree:count")))
        if count and count > 1:
            spacing = float(np.clip(line.length / (count - 1), 2.5, 25))
        box, half = np.array(line.interpolate(0.5, normalized=True).coords[0]), line.length / 2 + ROW_REACH

        def members(tree, pts, reach):
            idx = np.array(tree.query_ball_point(box, half), int)
            return idx[shapely.distance(line, shapely.points(pts[idx])) < reach] if len(idx) else idx
        used[members(ctree, cxy, ROW_REACH)] = True
        m = members(mtree, mapped, ROW_REACH)
        if len(m) and species == 0 and mapped_species[m].any():
            species = int(np.bincount(mapped_species[m][mapped_species[m] > 0]).argmax())
        solid = np.sort(shapely.line_locate_point(line, shapely.points(mapped[m])))
        ends = np.concatenate([[0.0 if line.is_ring else -spacing / 2], solid, [line.length + (0 if line.is_ring else spacing / 2)]])
        for a, b in zip(ends[:-1], ends[1:]):
            if b - a > GAP * spacing:
                k = int(round((b - a) / spacing))
                for x in shapely.line_interpolate_point(line, a + (b - a) * np.arange(1, k) / k):
                    out.append((x.x, x.y, species, row, spacing))
        row += 1
    a = np.array(out)
    return a[:, :2], a[:, 2].astype(np.uint8), a[:, 3].astype(int), a[:, 4], used


def split_wide(xy, h, r, canopy, rng):
    """Crowns that are too wide for one tree of their height become several trees inside the same patch of canopy."""
    r = np.maximum(r - CROWN_BLUR, 0.7 * r)
    limit = WIDEST * h + 0.3
    count = np.clip(np.round((r / limit) ** 2 * 0.9), 1, SPLIT_MAX).astype(int)
    one = count == 1
    parts = [np.column_stack([xy, h, np.minimum(r, 1.15 * limit)])[one]]
    for k in range(2, SPLIT_MAX + 1):
        c = np.flatnonzero(count == k)
        ring = k if k < 5 else k - 1    # from five trees on, one stands in the middle
        angle = rng.random(len(c))[:, None] * 2 * np.pi + np.arange(ring) * 2 * np.pi / ring
        out = (0.52 if k < 5 else 0.66) * r[c][:, None]
        e, n = xy[c, 0][:, None] + out * np.cos(angle), xy[c, 1][:, None] + out * np.sin(angle)
        if k >= 5:
            e, n = np.column_stack([e, xy[c, 0]]), np.column_stack([n, xy[c, 1]])
        hh = canopy.at(e.ravel(), n.ravel(), 0.8)
        rr = np.repeat(r[c] / np.sqrt(k) * 1.12, k)
        seen = hh > np.maximum(SEEN, 0.35 * np.repeat(h[c], k))
        parts.append(np.column_stack([e.ravel(), n.ravel(), hh, rr])[seen])
    a = np.concatenate(parts)
    return a[:, :2], a[:, 2], a[:, 3]


# ------------------------------------------------------------------ forests

FOREST_KIND = {  # leaf type of the wood -> mix in the hills of Buda, mix in the plain of Pest and on the islands
    "broad": (dict(oak=52, hornbeam=17, ash=11, lime=8, beech=5, maple=7), dict(robinia=26, ailanthus=12, poplar=20, ash=12,
                                                                             boxelder=12, elm=8, maple=6, hackberry=4)),
    "mixed": (dict(oak=40, pine=24, hornbeam=12, ash=12, lime=6, maple=6), dict(pine=22, robinia=22, poplar=14, oak=16, ash=10,
                                                                             ailanthus=6, maple=10)),
    "needle": (dict(pine=82, ash=8, oak=10), dict(pine=85, robinia=10, birch=5)),
}
RIVER_WOOD = dict(poplar=44, willow=26, boxelder=12, ash=9, elm=6, alder=3)


def forests(layers, crowns, places):
    """List of dicts with polygon, density, species mix and heights; and the union, to tell which crowns are in it."""
    woods, kinds = [], []
    great = shapely.union_all([g for k, g in places.great.items() if k != "Óbudai-sziget"])
    for _, g, t in O.load("areas"):
        if t.get("landuse") == "forest" or t.get("natural") == "wood":
            woods.append(g)
            kinds.append({"needleleaved": "needle", "mixed": "mixed"}.get(t.get("leaf_type"), "broad"))
    whole = shapely.intersection(shapely.union_all(woods), O.playable()).difference(great)
    parts = [p for p in shapely.get_parts(whole) if p.area >= FOREST_MIN]
    wood_index = shapely.STRtree(woods)
    canopy = W.Canopy()
    canopy_tree = cKDTree(np.column_stack([crowns["e"], crowns["n"]]))
    obstacles = shapely.STRtree(np.concatenate([layers[k].parts for k in ("road", "house", "track", "water")]))
    blocked = np.concatenate([layers[k].parts for k in ("road", "house", "track", "water")])
    river = places.water
    out = []
    cells = collections.defaultdict(list)
    for p in parts:
        e0, n0, e1, n1 = p.bounds
        for i in range(int(e0 // C.TILE), int(e1 // C.TILE) + 1):
            for j in range(int(n0 // C.TILE), int(n1 // C.TILE) + 1):
                box = shapely.box(i * C.TILE, j * C.TILE, (i + 1) * C.TILE, (j + 1) * C.TILE)
                cells[i, j] += [q for q in shapely.get_parts(shapely.intersection(p, box)) if q.geom_type == "Polygon"]
    for (i, j), polys in cells.items():
        x0, y0 = i * C.TILE, j * C.TILE
        img, west, north = canopy.window(x0 - 24, y0 - 24, x0 + C.TILE + 24, y0 + C.TILE + 24)
        step = int(round(FOREST_CELL / W.K.PIXEL))
        h, w = (s // step * step for s in img.shape)
        closed = (img[:h, :w] > 3).reshape(h // step, step, w // step, step).mean((1, 3))
        closed = ndi.uniform_filter(closed, 5) > 0.5
        tr = from_origin(west, north, step * W.K.PIXEL, step * W.K.PIXEL)
        shapes = [shapely.geometry.shape(s) for s, v in rasterio.features.shapes(closed.astype("uint8"), mask=closed, transform=tr)]
        if not shapes:
            continue
        cover = shapely.simplify(shapely.union_all(shapes).buffer(0), 3.5)
        g = shapely.intersection(shapely.union_all(polys), cover)
        near = obstacles.query(g, predicate="intersects")
        if len(near):
            g = g.difference(shapely.union_all(blocked[near]).buffer(1.2, quad_segs=1))
        g = shapely.simplify(g, 0.8)
        for q in shapely.get_parts(g):
            if q.geom_type != "Polygon" or q.area < 400:
                continue
            c = np.array(q.centroid.coords[0])
            idx = np.array(canopy_tree.query_ball_point(c, 200), int)
            idx = idx[shapely.contains_xy(q, crowns["e"][idx], crowns["n"][idx])] if len(idx) else idx
            if len(idx) < 4:
                continue
            hh = crowns["h"][idx]
            inside = wood_index.query(q.representative_point(), predicate="intersects")
            kind = kinds[min(inside, key=lambda k: woods[k].area)] if len(inside) else "broad"
            hills = c[0] < -1500 or (c[0] < 300 and c[1] < 0)
            mix = RIVER_WOOD if shapely.dwithin(q, river, 60) and c[1] > 3000 else FOREST_KIND[kind][0 if hills else 1]
            total = sum(mix.values())
            r_mid = float(FOREST_RATIO * np.median(hh))
            out.append(dict(poly=q, density=float(np.clip(FOREST_OVERLAP * 1e4 / (np.pi * r_mid ** 2), 60, 700)),
                            crowns_seen=float(len(idx) / q.area * 1e4), h_low=float(np.percentile(hh, 10)),
                            h_mid=float(np.median(hh)), h_high=float(np.percentile(hh, 95)), r_mid=r_mid,
                            mix=[(S.CODE[k], round(v / total, 3)) for k, v in mix.items()]))
    union = T.Layer([f["poly"] for f in out])
    print(f"forest: {len(out)} pieces, {sum(f['poly'].area for f in out) / 1e6:.1f} km2, "
          f"{sum(shapely.get_num_coordinates(f['poly']) for f in out)} corners, "
          f"{sum(f['density'] * f['poly'].area / 1e4 for f in out):.0f} trees when filled")
    return out, union


# ------------------------------------------------------------------ species


def choose_species(xy, h, r, place, park, group, group_species, leaf, rng):
    """Species code for every tree.

    group: number of the row or street a tree belongs to (-1 none), group_species: code for each group.
    Neighbouring trees share a part of the random draw, so that species come in clumps as they do in reality.
    """
    n = len(xy)
    logs = np.full((n, S.MAX_CODE + 1), -1e9)
    names = {v: k for k, v in PLACES.items()}
    for code, name in names.items():
        sel = place == code
        if name == "forest":
            logs[sel] = S.table(S.MIX["park"])
        elif sel.any():
            logs[sel] = S.table(S.MIX[name])
    for key in set(park) - {""}:
        logs[park == key] = S.table(S.MIX[key])
    fit = S.log_likelihood(h, r)
    needle = np.concatenate([[False], S.NEEDLE[1:]])
    logs[np.ix_(leaf == 2, ~needle)] = -1e8
    if (leaf == 2).any():  # a mix without conifers must still give one
        logs[np.ix_(leaf == 2, needle)] = np.maximum(logs[np.ix_(leaf == 2, needle)], -6)
    logs[np.ix_(leaf == 1, needle)] = -1e8
    cell = np.floor(xy / 22.0).astype(np.int64)
    seed = (cell[:, 0] * 73856093 ^ cell[:, 1] * 19349663) % 100_003
    clump = np.random.default_rng(5).gumbel(size=(100_003, S.MAX_CODE + 1)).astype(np.float32)
    score = logs + fit + 0.75 * clump[seed] + 0.6 * rng.gumbel(size=logs.shape)
    out = score.argmax(1).astype(np.uint8)
    # Rows: most trees are of the row's species unless their size speaks against it.
    in_row = group >= 0
    want = np.where(in_row, group_species[group], 0)
    ok = in_row & (want > 0)
    ok[ok] &= (fit[ok, want[ok]] > -4.5) & (rng.random(ok.sum()) < 0.88) & (leaf[ok] != np.where(needle[want[ok]], 1, 2))
    out[ok] = want[ok]
    return out


def street_evidence(names, species):
    """Streets where most of the trees with a mapped species are of one kind."""
    seen = collections.defaultdict(collections.Counter)
    for name, s in zip(names, species):
        if name and s:
            seen[name][int(s)] += 1
    out = {}
    for name, c in seen.items():
        code, k = c.most_common(1)[0]
        if k >= 4 and k >= 0.6 * sum(c.values()):
            out[name] = code
    return out


# ------------------------------------------------------------------ putting it together


def thin(xy, priority, spacing):
    """Mask that keeps the trees of highest priority (lowest number) where two stand closer than the spacing."""
    pairs = cKDTree(xy).query_pairs(spacing, output_type="ndarray")
    alive = np.ones(len(xy), bool)
    if len(pairs) == 0:
        return alive
    a, b = pairs.T
    swap = priority[a] > priority[b]
    a, b = np.where(swap, b, a), np.where(swap, a, b)   # a wins over b
    for i, j in zip(*(v[np.argsort(priority[a], kind="stable")] for v in (a, b))):
        if alive[i] and alive[j]:
            alive[j] = False
    return alive


def size_of_mapped(xy, height, crown, crowns, cover, canopy):
    """Height and crown radius of the mapped trees; 0 where neither the tags nor the canopy map say."""
    has = cover >= 0
    shared = np.bincount(cover[has], minlength=len(crowns["e"]))
    h = canopy.at(xy[:, 0], xy[:, 1], 1.6)
    single = has & (shared[np.maximum(cover, 0)] == 1)
    h[single] = crowns["h"][cover[single]]
    r = np.zeros(len(xy))
    k = shared[cover[has]]
    r[has] = np.maximum(crowns["r"][cover[has]] - CROWN_BLUR, 0.8) / np.sqrt(k) * np.where(k > 1, 1.1, 1.0)
    return np.where(height > 0, height, h), np.where(crown > 0, crown, r), shared


def gather(layers, crowns, places, canopy, rng):
    """All candidates from the four sources as a dict of columns, and the forest polygons."""
    mxy, mspecies, mheight, mcrown, mleaf = mapped_trees()
    cover = match_crowns(mxy, crowns)
    mh, mr, shared = size_of_mapped(mxy, mheight, mcrown, crowns, cover, canopy)
    print(f"mapped trees: {len(mxy)}, {np.mean(mh >= SEEN):.0%} are seen in the canopy map", flush=True)

    axy, awhich, anames = avenue_points(layers)
    spacing = np.array([AVENUES[k][0] for k in anames])[awhich]
    keep = cKDTree(mxy).query(axy)[0] > 0.7 * spacing
    axy, awhich = axy[keep], awhich[keep]
    print("avenues, trees added to the mapped ones:", {anames[k]: int(v) for k, v in enumerate(np.bincount(awhich, minlength=len(anames)))}, flush=True)
    rxy, rspecies, rrow, rspacing, used = row_points(crowns, mxy, mspecies)
    avenue = cKDTree(axy)
    keep = avenue.query(rxy)[0] > AVENUE_REACH
    rxy, rspecies, rrow, rspacing = rxy[keep], rspecies[keep], rrow[keep], rspacing[keep]
    print(f"tree rows: {len(np.unique(rrow))} rows, {len(rxy)} trees added to the mapped ones", flush=True)

    # Crowns left over: not covered by a mapped tree, not part of a row or an avenue, not in a closed wood.
    forest, wood = forests(layers, crowns, places)
    cxy = np.column_stack([crowns["e"], crowns["n"]]).astype(float)
    ch, cr = crowns["h"].astype(float), crowns["r"].astype(float)
    free = ~used & (shared == 0) & (ch >= 3.0) & (cr >= 1.0)
    free &= avenue.query(cxy)[0] > AVENUE_REACH
    free &= cKDTree(mxy).query(cxy)[0] > np.maximum(2.0, 0.55 * cr)
    free &= ~wood.inside(cxy)
    # Between town houses the canopy map shows small false crowns along the edges of roofs.
    share, size, _ = places.around.at(cxy)
    d_house, *_ = layers["house"].nearest(cxy, 3.0)
    free &= ~((share >= COURT_SHARE) & (size > 180) & (cr < 2.6) & (d_house < 2.2))
    sxy, sh, sr = split_wide(cxy[free], ch[free], cr[free], canopy, rng)
    print(f"crowns that stand alone: {free.sum()} of {len(cxy)}, split into {len(sxy)} trees", flush=True)

    count = len(mxy), len(axy), len(rxy), len(sxy)
    zero = [np.zeros(k) for k in count]
    data = {
        "xy": np.concatenate([mxy, axy, rxy, sxy]),
        "source": np.repeat(list(SOURCES.values()), count),
        "h": np.concatenate([mh, canopy.at(*axy.T, 2.4), canopy.at(*rxy.T, 2.4), sh]),
        "r": np.concatenate([mr, zero[1], zero[2], sr]),
        "widest": np.concatenate([zero[0] + 99, zero[1] + 6.2, 0.68 * rspacing, zero[3] + 99]),
        "leaf": np.concatenate([mleaf, *zero[1:]]).astype(np.uint8),
        "species": np.concatenate([mspecies, zero[1], rspecies, zero[3]]).astype(np.uint8),
        "row": np.concatenate([zero[0] - 1, zero[1] - 1, rrow, zero[3] - 1]).astype(int),
        "avenue": np.concatenate([zero[0] - 1, awhich, zero[2] - 1, zero[3] - 1]).astype(int),
    }
    return data, forest, anames


def not_trees(xy, r, near):
    """True for crowns of the canopy map that are the edge of a roof or a monument. near: metres to a wall below which a
    trunk cannot stand; such a crown would have to be pushed away from the house."""
    house = np.array(T.houses(), object)
    size = shapely.area(house)
    i, j = shapely.STRtree(house).query(shapely.points(xy), predicate="dwithin", distance=near)
    out = np.zeros(len(xy), bool)
    for least, small in ROOF_EDGE:
        out[i[(size[j] >= least) & (r[i] < small)]] = True
    edges = int(out.sum())
    stone = np.array([(e, n) for _, e, n, t in O.load("points") if t.get("artwork_type") in ("statue", "sculpture")
                      or t.get("memorial") in ("statue", "war_memorial") or t.get("historic") == "monument"])
    out |= cKDTree(stone).query(xy, distance_upper_bound=MONUMENT_FREE)[0] < MONUMENT_FREE
    print(f"left out as no trees: {edges} edges of roofs, {int(out.sum()) - edges} monuments", flush=True)
    return out


def place_clear(layers, d):
    """Pull trees at the kerb onto one line and move all of them clear of houses, carriageways, tracks and water.
    Trees that cannot get free are left out. Changes d["xy"] and returns the mask of the good ones."""
    xy, source, h = d["xy"], d["source"], d["h"]
    d_road, foot, normal, _ = layers["road"].nearest(xy, 8.0)
    for name, reach in SNAP_REACH.items():
        near = (source == SOURCES[name]) & (d_road > KERB_OFFSET) & (d_road < reach)
        xy[near] = foot[near] + normal[near] * KERB_OFFSET
    trunk = np.clip(0.03 * h, 0.15, 0.6)
    before = xy.copy()
    clear = {"house": np.where(source == SOURCES["osm"], 0.5, 0.8) + trunk, "track": 0.7, "water": 0.3, "field": 0.4,
             "path": 0.15 + trunk, "road": KERB_OFFSET}
    seen = np.flatnonzero(source == SOURCES["canopy"])
    wrong = np.zeros(len(xy), bool)
    wrong[seen] = not_trees(xy[seen], d["r"][seen], clear["house"][seen])
    xy, ok = T.settle(layers, xy, clear)
    ok &= ~wrong
    shift = np.hypot(*(xy - before).T)
    ok &= shift < np.where(source == SOURCES["osm"], 4.0, 5.5)
    inside = shapely.contains_xy(O.playable(), xy[:, 0], xy[:, 1])
    print("not placeable, by source:", {k: int(((source == v) & ~ok & inside).sum()) for k, v in SOURCES.items()},
          f"moved by more than 0.5 m: {(shift[ok & inside] > 0.5).mean():.0%}", flush=True)
    d["xy"] = xy
    return ok & inside


def group_species(d, names):
    """Rows and streets have one main species. Returns the group of every tree (-1 none), the species of each group,
    and the streets whose species is known from mapped trees."""
    n_rows = int(d["row"].max()) + 1
    streets = {name: n_rows + k for k, name in enumerate(sorted(set(names) - {""}))}
    evidence = street_evidence(names, d["species"])
    species = np.zeros(n_rows + len(streets), np.uint8)
    for name, k in streets.items():
        species[k] = S.street_species(name, evidence)
    street_of_row = {}
    for row, name, s in zip(d["row"], names, d["species"]):
        if row >= 0:
            if s:
                species[row] = s
            if name:
                street_of_row.setdefault(row, name)
    rng = np.random.default_rng(11)
    codes = [S.CODE[k] for k in S.MIX["park"]]
    share = np.array(list(S.MIX["park"].values()), float)
    for row in np.unique(d["row"][d["row"] >= 0]):
        if row in street_of_row and S.plain(street_of_row[row]) in S.STREET_SPECIES:
            species[row] = species[streets[street_of_row[row]]]
        elif species[row] == 0:
            species[row] = species[streets[street_of_row[row]]] if row in street_of_row else rng.choice(codes, p=share / share.sum())
    group = np.where(d["row"] >= 0, d["row"], np.array([streets.get(v, -1) for v in names]))
    return group, species, evidence


def street_names(places, d, place, anames):
    """Name of the street whose rows a tree belongs to, '' for trees that belong to no street."""
    xy = d["xy"]
    names = places.street(xy)
    promenade = places.street(xy, PROMENADE_REACH)
    walk = np.array([bool(PROMENADE.search(S.plain(v))) or S.plain(v) in S.STREET_SPECIES for v in promenade])
    names[(place != PLACES["street"]) & ~walk] = ""
    in_avenue = d["avenue"] >= 0
    names[in_avenue] = np.array(anames, dtype=object)[d["avenue"][in_avenue]]
    andrassy = names == "Andrássy út"
    beyond = (xy - OKTOGON) @ np.array(ANDRASSY_AXIS) > 0
    names[andrassy & beyond] = "Andrássy út 2"
    names[andrassy & ~beyond] = "Andrássy út 1"
    return names


def ground_paved(layers, xy, places):
    """True where a tree stands in a paved surface and needs a pit."""
    green = np.zeros(len(xy), bool)
    i, j = places.index.query(shapely.points(xy), predicate="intersects")
    soft = np.isin(places.kinds[j], [PLACES[k] for k in ("park", "forest", "cemetery", "farm", "waste")])
    green[i[soft]] = True
    return ~green


def build():
    t0 = time.time()
    rng = np.random.default_rng(20261223)
    layers, road_source = T.load()
    crowns, canopy, places = W.load(), W.Canopy(), Places(layers)
    print(f"inputs ready, {time.time() - t0:.0f} s", flush=True)
    d, forest, anames = gather(layers, crowns, places, canopy, rng)
    ok = place_clear(layers, d)
    keep = np.flatnonzero(ok)
    keep = keep[thin(d["xy"][keep], d["source"][keep] - np.minimum(d["h"][keep], 50) / 100, MIN_SPACING)]
    d = {k: v[keep] for k, v in d.items()}
    print(f"{len(keep)} trees placed, {time.time() - t0:.0f} s", flush=True)

    xy, h, r = d["xy"], d["h"], d["r"]
    d_road, *_ = layers["road"].nearest(xy, 8.0)
    place, park = places.kind(xy, d_road)
    names = street_names(places, d, place, anames)
    group, main_species, evidence = group_species(d, names)
    unseen = h < SEEN
    guess_h = np.where(unseen, 9.0, h)
    guess_r = np.where(r > 0, r, 0.33 * guess_h)
    drawn = np.concatenate([choose_species(xy[c], guess_h[c], guess_r[c], place[c], park[c], group[c], main_species, d["leaf"][c], rng)
                            for c in np.array_split(np.arange(len(xy)), len(xy) // CHUNK + 1)])
    known_row = d["row"] >= 0
    species = np.where((d["species"] > 0) & ~known_row, d["species"], drawn)

    # Sizes that nobody measured: young trees with the usual proportions.
    young = YOUNG[0] + (YOUNG[1] - YOUNG[0]) * rng.random(len(h))
    h = np.where(unseen, np.minimum(young, S.H_HIGH[species]), h)
    typical = S.RATIO[species] * h * rng.uniform(0.85, 1.15, len(h))
    r = np.where(r > 0, np.clip(r, 0.6 * typical, 1.7 * typical), typical)
    r = np.clip(np.minimum(r, d["widest"]), 0.6, 13.0)

    out = np.zeros(len(xy), TREE)
    out["e"], out["n"], out["h"], out["r"] = xy[:, 0], xy[:, 1], h, r
    out["species"], out["source"], out["place"] = species, d["source"], place
    out["pit"] = (d_road < STREET_REACH) & ground_paved(layers, xy, places)
    value = WEIGHT[place] * h * r
    out["rank"] = np.floor(255.99 * (1 - np.argsort(np.argsort(value)) / max(len(value) - 1, 1))).astype(np.uint8)
    out = out[np.lexsort((out["e"], np.floor(out["n"] / C.TILE)))]
    with open(OUT, "wb") as f:
        pickle.dump({"tree": out, "forest": forest, "road_source": road_source, "evidence": evidence}, f, protocol=5)
    print(f"{len(out)} trees written, {time.time() - t0:.0f} s")
    report(out)


def report(a):
    for name, codes in (("source", SOURCES), ("place", PLACES)):
        print(name, {k: int((a[name] == v).sum()) for k, v in codes.items()})
    c = np.bincount(a["species"], minlength=S.MAX_CODE + 1)
    print("species", {S.KEY[k]: int(c[k]) for k in np.argsort(-c) if c[k]})
    print("height percentiles 5 25 50 75 95 99:", np.round(np.percentile(a["h"], [5, 25, 50, 75, 95, 99]), 1),
          "crown radius:", np.round(np.percentile(a["r"], [5, 25, 50, 75, 95, 99]), 1))


if __name__ == "__main__":
    sys.exit(build())
