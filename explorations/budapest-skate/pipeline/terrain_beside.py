"""Pavements level with their carriageway: used by terrain_strips.py.

A strip made a street level as far as its carriageway goes, and three metres beside it the 8 m grid counted again.  Beside a slope the pavement therefore rose and
fell with the slope.  Two rules change that; both need the surfaces of the ground step (BUILD/ground_cache/part):

    widths()     how far the pavement reaches on both sides of a street.  Where the ground does not follow the street there (faults()), the strip is that much wider,
                 so that the slope begins behind the pavement
    tie()        a pavement that is a way of its own on the map gets the height of the street beside it.  terrain_roads.py does not do so near walls and quays, where two
                 ways may lie on two levels; here the surfaces say whether the ground between them is paved.  Ways that lead away from such a pavement follow over FOLLOW metres
"""
import numpy as np
import rasterio.features
import scipy.ndimage as nd
import shapely
from rasterio.transform import from_origin
from scipy import sparse
from scipy.sparse.linalg import spsolve

import common
from terrain_lines import CUTS, all_edges

NOTHING, CARRIAGEWAY, PAVEMENT, GREEN, OTHER, EDGE = range(6)      # NOTHING: houses, and what lies beyond the packed regions; EDGE: here another level begins
KIND = {**dict.fromkeys(("road", "setts", "tram_paved", "tram_grass", "parking"), CARRIAGEWAY), **dict.fromkeys(("sidewalk", "plaza", "concrete"), PAVEMENT),
        **dict.fromkeys(("grass", "garden", "scrub", "forest", "dirt"), GREEN)}      # everything else is OTHER
CELL = 1.0                                                         # metres between the points at which the surfaces are looked up
STEP, STEPS = 1.0, 6                                               # metres: the ground beside a carriageway is looked at every STEP, so many times
VERGE = 2                                                          # steps of green that may lie between carriageway and pavement
GAP = 3                                                            # samples: a drive through the pavement does not end it
TAPER = 1.0                                                        # metres that the width may change in one metre
NEAR, NEAR_OFF, SLIGHT, FAR_OFF = 2.0, 0.20, 0.10, 0.30            # metres: a pavement is wrong when it is off by NEAR_OFF at NEAR beside the carriageway, or by SLIGHT there and FAR_OFF at its far side
LEVELS, LEVELS_REACH = 3.0, 5                                      # metres: what lies higher or lower than this is no pavement of this street, nor are so many samples before and behind it
ALONG = 0.9                                                        # cosine: a pavement runs along its street
INSIDE = 0.5                                                       # share of the assumed half width of a street: a pavement can lie so near to its middle line, where that line is not in the middle
TIED, TIED_VERGE = 3.0, 1.2                                        # metres between a way and its street that are taken for a fault, if all is paved between them, and if there is green
FOLLOW = 12.0                                                      # metres
NO_STREET = ("footway", "path", "steps", "cycleway", "track", "bridleway", "corridor", "platform", "construction")
FOOT = ("footway", "path", "cycleway")


def is_street(tags):
    return tags.get("highway", "path") not in NO_STREET


def surfaces(e, n, edges):
    """What lies at each place: NOTHING, CARRIAGEWAY, ...  edges: search tree of the lines at which another level begins"""
    from pack_ground import load_part
    out = np.zeros(len(e), np.uint8)
    if not len(e):
        return out
    r = np.floor(np.column_stack([e, n]) / common.REGION).astype(int)
    key = (r[:, 0] + 1000) * 10000 + r[:, 1] + 1000
    order = np.argsort(key, kind="stable")
    side = round(common.REGION / CELL)
    for at in np.split(order, np.flatnonzero(np.diff(key[order])) + 1):
        rx, rn = r[at[0]]
        if not (common.BUILD / "ground_cache" / "part" / f"{rx}_{rn}.pkl").exists():        # beyond the edge of the packed city
            continue
        part = load_part(rx, rn)
        ground = [(g, KIND.get(c, OTHER)) for tail in ("", "_outside") for c, l in part.get("poly" + tail, {}).items() for g in l]
        grid = rasterio.features.rasterize(ground, out_shape=(side, side), transform=from_origin(rx * common.REGION, (rn + 1) * common.REGION, CELL, CELL), fill=NOTHING, dtype=np.uint8)
        near = edges.geometries[edges.query(shapely.box(rx * common.REGION, rn * common.REGION, (rx + 1) * common.REGION, (rn + 1) * common.REGION))]
        if len(near):
            rasterio.features.rasterize(((g, EDGE) for g in near), out=grid, transform=from_origin(rx * common.REGION, (rn + 1) * common.REGION, CELL, CELL), all_touched=True)
        i, j = (((v[at] - k * common.REGION) / CELL).astype(int) for v, k in ((e, rx), (n, rn)))
        out[at] = grid[side - 1 - j, i]
    return out


def reach(kinds):
    """How far the pavement reaches beside a carriageway: carriageway beyond the assumed width, a verge, pavement.  kinds: [n, STEPS] what lies there, going outwards -> metres.
    Nothing if another level begins within the pavement: a level strip that ended there would only dig a furrow beside it."""
    go, seen, green, lane, far = np.ones(len(kinds), bool), *(np.zeros(len(kinds), k) for k in (bool, int, float, float))
    for k in range(kinds.shape[1]):
        c = kinds[:, k]
        walk, road, verge = c == PAVEMENT, (c == CARRIAGEWAY) & ~seen & (green == 0), (c == GREEN) & ~seen & (green < VERGE)
        go = go & (walk | road | verge)
        green += go & verge
        seen |= go & walk
        far[go & walk] = lane[go & road] = (k + 1) * STEP
    far = np.where(seen, far, np.where(go, 0, lane))               # carriageway without an end: the mouth of a side street
    first = np.where((kinds == EDGE).any(1), (kinds == EDGE).argmax(1), np.inf)
    return np.where(first * STEP <= far + STEP / 2, 0, far)


def widths(s, streets, edges):
    """[samples, 2] metres of pavement on the left and on the right.  s: Samples of terrain_strips.py; streets: True for those on streets; edges: from tie()"""
    out = np.zeros((len(s.way), 2))
    k = np.flatnonzero(streets)
    for side, sign in enumerate((1, -1)):
        off = s.half[k][:, None] + (np.arange(STEPS) + 0.5) * STEP
        p = s.mid[k, None, :2] + sign * off[..., None] * s.left[k, None]
        out[k, side] = reach(surfaces(*p.reshape(-1, 2).T, edges).reshape(-1, STEPS))
    return out


def faults(s, wide, ground):
    """[samples, 2] True where the ground does not follow the street on its pavement"""
    out = np.zeros(wide.shape, bool)
    for side, sign in enumerate((1, -1)):
        k = np.flatnonzero(wide[:, side] > 0)
        near, far = (np.abs(ground(*(s.mid[k, :2] + (sign * (s.half[k] + d))[:, None] * s.left[k]).T) - s.mid[k, 2]) for d in (np.minimum(NEAR, wide[k, side]), wide[k, side]))
        out[k, side] = (near > NEAR_OFF) | (near > SLIGHT) & (far > FAR_OFF)
        other = k[near > LEVELS]                                   # another level: so are the places before and behind
        for d in range(-LEVELS_REACH, LEVELS_REACH + 1):
            j = np.clip(other + d, 0, len(out) - 1)
            out[j[s.way[j] == s.way[other]], side] = False
    return out


def tapered(at, wide):
    """The widths along one way without jumps: they change by TAPER and are never larger than the pavement, except over a drive.  at: metres along the way"""
    w = nd.grey_closing(wide, GAP) if len(wide) >= GAP else wide
    for k in (1, -1):
        s = k * TAPER * at[::k]
        w = (np.minimum.accumulate(w[::k] - s) + s)[::k]
    return np.maximum(w, 0)


def tie(ways, spared):
    """Gives pavements that are ways of their own the height of their street: changes "xyz" of the ways.  spared(points): which of them stay as they are
    -> search tree of the lines at which another level begins: walls, and pavements beside a street that are neither level with it nor taken for a fault"""
    street = [r for r in ways.values() if is_street(r["tags"]) and len(r["xyz"]) > 1]
    half = np.concatenate([np.full(len(r["xyz"]) - 1, r["half"]) for r in street])
    a, b = np.concatenate([r["xyz"][:-1] for r in street]), np.concatenate([r["xyz"][1:] for r in street])
    foot = {i: r for i, r in ways.items() if r["tags"].get("highway") in FOOT + ("steps",) and len(r["xyz"]) > 1}
    p = np.concatenate([r["xyz"] for r in foot.values()])
    u = np.concatenate([np.gradient(r["xyz"][:, :2], axis=0) for r in foot.values()])
    u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]
    at = np.flatnonzero(np.concatenate([np.full(len(r["xyz"]), r["tags"]["highway"] != "steps") for r in foot.values()]))

    # every place on a footway with the nearest carriageway that runs along it
    i, k = shapely.STRtree(shapely.linestrings(np.stack([a[:, :2], b[:, :2]], 1))).query(shapely.points(p[at, :2]), predicate="dwithin", distance=half.max() + STEPS * STEP)
    i, d = at[i], (b - a)[k, :2]
    length = np.maximum(np.hypot(*d.T), 1e-6)
    d = d / length[:, None]
    f = ((p[i, :2] - a[k, :2]) * d).sum(1) / length
    on = a[k] + np.clip(f, 0, 1)[:, None] * (b - a)[k]
    q = np.hypot(*(p[i, :2] - on[:, :2]).T)
    ok = (np.abs((d * u[i]).sum(1)) > ALONG) & (f > -0.05) & (f < 1.05) & (q > half[k] * INSIDE) & (q < half[k] + STEPS * STEP)
    i, k, q, on = i[ok], k[ok], q[ok], on[ok]
    order = np.lexsort((q - half[k], i))
    order = order[np.concatenate([[True], np.diff(i[order]) > 0])]
    i, k, q, on = i[order], k[order], q[order], on[order]
    t = np.linspace(0, 1, STEPS + 1)[None, :, None]
    edge = on[:, :2] + (p[i, :2] - on[:, :2]) * np.minimum(half[k] * INSIDE / np.maximum(q, 1e-6), 1)[:, None]
    walls = np.array([g for g, kind in all_edges()[0] if kind in CUTS], object)
    between = surfaces(*(edge[:, None] * (1 - t) + p[i, None, :2] * t).reshape(-1, 2).T, shapely.STRtree(walls)).reshape(len(i), -1)
    rise = on[:, 2] - p[i, 2]
    paved, open_ = np.isin(between, (CARRIAGEWAY, PAVEMENT)).all(1), np.isin(between, (CARRIAGEWAY, PAVEMENT, GREEN)).all(1)
    ok = (between[:, -1] == PAVEMENT) & (paved & (np.abs(rise) < TIED) | open_ & (np.abs(rise) < TIED_VERGE)) & ~spared(p[i])
    last = np.cumsum([len(r["xyz"]) for r in foot.values()]) - 1
    apart = i[~ok & (np.abs(rise) > FAR_OFF)]
    apart = np.unique(np.concatenate([np.setdiff1d(apart, last), np.setdiff1d(apart, np.concatenate([[0], last[:-1] + 1])) - 1]))        # pieces that begin or end there
    edges = shapely.STRtree(np.concatenate([walls, shapely.linestrings(np.stack([p[apart, :2], p[apart + 1, :2]], 1))]))
    i, rise = i[ok], rise[ok]

    # the ways that meet them follow; streets and railways stay
    others = np.concatenate([r["xyz"] for j, r in ways.items() if j not in foot])
    _, node = np.unique(np.round(np.concatenate([p, others])[:, :2], 1), axis=0, return_inverse=True)
    node = node.ravel()
    node, stays, count = node[:len(p)], node[len(p):], node.max() + 1
    add, known = np.zeros(count), np.zeros(count, bool)
    add[node[i]], known[node[i]] = rise, True
    add[stays], known[stays] = 0, True
    j = np.setdiff1d(np.arange(len(p) - 1), last)
    x, y, far = node[j], node[j + 1], np.maximum(np.hypot(*(p[j + 1] - p[j])[:, :2].T), 0.1)
    hold = 1 / far + far / 2 / FOLLOW ** 2
    pull = np.bincount(x, hold, count) + np.bincount(y, hold, count)
    links = sparse.csr_matrix((np.concatenate([1 / far, 1 / far]), (np.concatenate([x, y]), np.concatenate([y, x]))), (count, count))
    free = np.flatnonzero(~known & (pull > 0))
    add[free] = spsolve((sparse.diags(pull[free]) - links[free][:, free]).tocsc(), links[free][:, np.flatnonzero(known)] @ add[known])
    for r, first in zip(foot.values(), np.concatenate([[0], last[:-1] + 1])):
        r["xyz"] = r["xyz"] + np.column_stack([np.zeros((len(r["xyz"]), 2)), add[node[first:first + len(r["xyz"])]]])
    print(f"{len(i)} places on pavements that are ways of their own lie beside a street; moved by more than "
          + ", ".join(f"{m} m: {(np.abs(rise) > m).sum()}" for m in (0.1, 0.5, 1))
          + f"; {len(apart)} pieces of others lie on another level", flush=True)
    return edges
