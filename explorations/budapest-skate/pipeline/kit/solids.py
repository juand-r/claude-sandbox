"""The collision mesh of a landmark: a coarse level, mended with the finest one wherever the skater can come.

The coarse level (1 as a rule) leaves out what is thinner than about 0.25 to 0.6 m, and moves walls: a pillar, a railing or a whole terrace is missing there, a glass front stands half a
metre before the one that one sees.  Near the floors that can be reached (kit/reach.py) mend() therefore

  1. leaves out the coarse triangles that stand where nothing can be seen (invisible walls, floors above or below the ones that one sees),
  2. adds the triangles of level 0 that the coarse level does not have: walls, posts, railings, floors.

Higher up the coarse level stays as it is.  To keep the mesh small, a triangle is not added when others that are added already stand in its place, and small round things (balusters,
vases, figures) become upright prisms, rows of thin posts and rails plain upright sheets.  Low things (under 0.45 m, one rolls over them) and small
ornament are not added, so that nobody stumbles over what he cannot see.
What the model draws inside k.nocollide() is never added, but it counts as seen.
"""
import math

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, minimum_spanning_tree
from scipy.spatial import cKDTree

from .reach import CELL, LEVEL, MARGIN, PER, missing, sample, upright

LOW, HIGH = 0.2, 1.75                                              # metres above a floor: what stands there is compared
BODY = (0.45, 1.25)                                                # metres above a floor: where the body of the skater is; lower things he rolls over (game/skate_body.js, BODY.step)
NEAR = 0.3                                                         # metres: a surface of level 0 nearer than this to the mesh is there; a coarse one farther from anything visible is not
PIECE = 0.4                                                        # metres: smaller pieces are ornament
INVISIBLE = (0.12, 0.5)                                            # a coarse triangle goes when more than this share of what was compared of it, or this many square metres, cannot be seen
BESIDE, OTHER = 0.2, 0.8                                           # metres: a coarse floor farther than BESIDE from the nearest one that one sees, but not OTHER, stands for it at a wrong height
SAME = (0.15, 0.25)                                                # metres to the side and up or down within which a floor is the same floor
COVER, BARE = 0.2, 0.03                                            # metres within which one added triangle replaces another; square metres that must stay open without it
WHOLE, SLIM = 14, 1.6                                              # triangles up to which a piece is added whole; metres of its plan up to which a dense one becomes a prism
UPPER_COVER, UPPER_BARE = 0.5, 0.2                                 # the same for what stands higher up, where a coarse wall was left out
POST, LEANING, GAP = 0.3, 0.6, 0.55                                # metres: width of a post at most, upright and leaning; distance of posts between which nobody fits (the body is 0.54 m wide)
RAIL, THIN, BETWEEN = 1.0, 0.2, 0.9                                # metres: length of a rail at least, its thickness at most, height between two rails through which nobody gets
AROUND = 1.2                                                       # metres round a coarse triangle that was left out in which level 0 replaces it at every height
WAY = 0.45                                                         # metres beside the line of a passage that stay free
GROUND, DECK = 2.0, 1.0                                            # metres: lattices of the terrain and of the surface of bridges
ROUGH = 0.5                                                        # metres by which the ground of the city, with its kerbs and the pads of the neighbours, may lie beside this terrain


# ---- the city round the model --------------------------------------------------------------------------------------------------------------
def _lattice(lo, hi, step, inside, height):
    """Triangles over the cells of a lattice whose middle lies inside(x, y), with the height at their corners."""
    x, y = (np.arange(a, b + step, step) for a, b in zip(lo, hi))
    X, Y = np.meshgrid(x, y, indexing="ij")
    ok = inside((X[:-1, :-1] + step / 2).ravel(), (Y[:-1, :-1] + step / 2).ravel())
    i = (np.arange(len(x) - 1)[:, None] * len(y) + np.arange(len(y) - 1)).ravel()[ok]
    used, back = np.unique(np.concatenate([i, i + 1, i + len(y), i + len(y) + 1]), return_inverse=True)
    v = np.column_stack([X.ravel()[used], Y.ravel()[used], height(X.ravel()[used], Y.ravel()[used])])
    a, b, c, d = back.reshape(4, -1)
    return v[np.concatenate([np.column_stack([a, c, d]), np.column_stack([a, d, b])])]


def _along(line, x, y):
    """Height of the nearest point of a line [(x, y, height), ...], and the distance to it."""
    best, z = np.full(len(x), np.inf), np.zeros(len(x))
    for p, q in zip(line[:-1], line[1:]):
        d = q[:2] - p[:2]
        t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        r = np.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1])
        z = np.where(r < best, p[2] + t * (q[2] - p[2]), z)
        best = np.minimum(best, r)
    return z, best


def streets(site, zero, lo, hi, cut=(), pads=(), deck=()):
    """The ground of the city [n, 3, 3] in the frame of the model as the ground step will lay it: terrain with the pads of this model, without its holes and without water, and the bridges
    whose height the model gives (deck).  zero: altitude of z = 0; lo, hi: corners of the model.  cut, pads, deck as in kit.export."""
    from .site import _terrain
    terrain, lo, hi = _terrain(), np.asarray(lo) - MARGIN - GROUND, np.asarray(hi) + MARGIN + GROUND
    holes = shapely.union_all([shapely.make_valid(shapely.Polygon(p)) for p in cut])

    def dry(x, y):
        e, n = site.to_world(x, y)
        water = np.isfinite(terrain._sample(terrain.water, e, n))
        return ~water & ~shapely.contains_xy(holes, x, y)

    def height(x, y):
        z = terrain.height(*site.to_world(x, y)) - zero
        for p, level in pads:
            z = z + (level - z) * np.clip(1 - shapely.distance(shapely.Polygon(p), shapely.points(x, y)) / terrain.SLOPE, 0, 1)
        return z

    out = [_lattice(lo, hi, GROUND, dry, height)]
    if len(deck):
        lines = [np.asarray(line, float) - (0, 0, zero) for line in deck]
        area = shapely.box(*lo, *hi)
        ways = [g for _, _, g in site.decks(float(np.hypot(*np.maximum(np.abs(lo), np.abs(hi))))) if g.intersects(area)]
        surface = shapely.union_all(ways).buffer(0.6).intersection(area)       # railings stand on the edge
        shapely.prepare(surface)

        def over(x, y):
            z, far = zip(*(_along(line, x, y) for line in lines))
            return np.take_along_axis(np.array(z), np.argmin(far, 0)[None], 0)[0], np.min(far, 0)

        out.append(_lattice(lo, hi, DECK, lambda x, y: shapely.contains_xy(surface, x, y) & (over(x, y)[1] < 30), lambda x, y: over(x, y)[0]))
    return np.concatenate(out)


# ---- pieces ---------------------------------------------------------------------------------------------------------------------------------
def pieces(t):
    """Number of the piece of each triangle: triangles that share corners hang together."""
    _, i = np.unique(np.round(t.reshape(-1, 3) / 0.002).astype(np.int64), axis=0, return_inverse=True)
    f = i.reshape(-1, 3)
    n = f.max() + 1
    _, label = connected_components(coo_matrix((np.ones(2 * len(f), bool), (f[:, [0, 1]].ravel(), f[:, [1, 2]].ravel())), (n, n)), directed=False)
    return np.unique(label[f[:, 0]], return_inverse=True)[1].reshape(-1)


def prism(t, p):
    """An upright prism in the place of the triangles t of a small thing: its plan is that of the points p on it at the height of the body."""
    z0, z1 = t[:, :, 2].min(), t[:, :, 2].max()
    plan = shapely.MultiPoint(p[:, :2]).convex_hull
    plan = plan.buffer(0.03, join_style="mitre") if plan.geom_type != "Polygon" else plan
    for tolerance in (0.02, 0.04, 0.08):
        slim = plan.simplify(tolerance)
        if len(slim.exterior.coords) <= 7:
            break
    c = np.asarray(shapely.geometry.polygon.orient(slim).exterior.coords)[:-1]
    d = np.roll(c, -1, 0)
    at = lambda q, z: np.column_stack([q, np.full(len(q), z)])
    top = [[(*c[0], z1), (*c[i], z1), (*c[i + 1], z1)] for i in range(1, len(c) - 1)]
    return np.concatenate([np.stack([at(c, z0), at(d, z0), at(d, z1)], 1), np.stack([at(c, z0), at(d, z1), at(c, z1)], 1), np.array(top)])


def _straight(c, tolerance):
    """Numbers of the points of a line c [n, k] that are enough to follow it (Douglas and Peucker)."""
    if len(c) < 3:
        return [0, len(c) - 1]
    d = c[-1] - c[0]
    t = np.clip((c - c[0]) @ d / max(d @ d, 1e-9), 0, 1)
    off = np.linalg.norm(c - c[0] - t[:, None] * d, axis=1)
    i = int(off.argmax())
    return [0, len(c) - 1] if off[i] <= tolerance or i in (0, len(c) - 1) else _straight(c[:i + 1], tolerance)[:-1] + [i + j for j in _straight(c[i:], tolerance)]


def sheets(lo, hi):
    """Rows of thin posts (boxes from lo to hi [n, 3]) between which nobody fits -> triangles of plain upright sheets from post to post, and which posts stand in such a row."""
    c = np.column_stack([(lo + hi)[:, :2] / 2, lo[:, 2], hi[:, 2]])
    a, b = cKDTree(c[:, :2]).query_pairs(GAP, output_type="ndarray").T if len(c) > 1 else np.zeros((2, 0), int)
    alike = (np.abs(c[a, 2:] - c[b, 2:]) < 0.25).all(1)
    a, b = a[alike], b[alike]
    tree = minimum_spanning_tree(coo_matrix((np.hypot(*(c[a, :2] - c[b, :2]).T) + 1e-6, (a, b)), (len(c), len(c)))).tocoo()
    beside = [[] for _ in c]
    for i, j in zip(tree.row, tree.col):
        beside[i].append(int(j)); beside[j].append(int(i))
    out, used = [], set()
    for i in range(len(c)):
        for j in beside[i] if len(beside[i]) != 2 else []:         # from every end and fork to the next one
            if (i, j) in used:
                continue
            way = [i, j]
            while len(beside[way[-1]]) == 2:
                way.append(next(k for k in beside[way[-1]] if k != way[-2]))
            used |= {(way[0], way[1]), (way[-1], way[-2])}
            q = c[way][_straight(c[way], 0.06)]
            for p, r in zip(q[:-1], q[1:]):
                A, B, C, D = (*p[:2], p[2]), (*r[:2], r[2]), (*r[:2], r[3]), (*p[:2], p[3])
                out += [(A, B, C), (A, C, D)]
    return np.array(out, float).reshape(-1, 3, 3), np.array([len(b) > 0 for b in beside], bool)


def rail(t):
    """The parts of a rail, a thin bar of one or more straight parts that is not upright: [(its two ends, half its thickness), ...]; [] if the piece t is something else."""
    c = np.unique(t.reshape(-1, 3), axis=0)
    axis = np.linalg.eigh((c - c.mean(0)).T @ (c - c.mean(0)))[1][:, 2]
    along = c @ axis
    order = np.argsort(along)
    rings = np.split(c[order], np.flatnonzero(np.diff(along[order]) > THIN) + 1)                             # its corners lie in rings, one at each end of every part
    size = np.array([np.ptp(r, 0) for r in rings])
    if len(rings) < 2 or np.ptp(along) < RAIL or abs(axis[2]) > LEVEL or size.max() > THIN:
        return []
    m = np.array([(r.min(0) + r.max(0)) / 2 for r in rings])
    return [(e[np.lexsort(e[:, 1::-1].round(1).T)], size[:, 2].max() / 2) for e in np.stack([m[:-1], m[1:]], 1)]


def fences(ends, half, lo, hi):
    """Rails (ends [n, 2, 3], half their thickness [n]) and posts (boxes from lo to hi [m, 3]) -> triangles of plain upright sheets, one for each rail or for several that lie one above the
    other so that nobody fits between, down to the feet of the posts that carry them; and which posts these are."""
    n, out, held, at = len(ends), [], np.zeros(len(lo), bool), (lo + hi)[:, :2] / 2
    a, b = cKDTree(ends[:, :, :2].reshape(n, 4)).query_pairs(POST, output_type="ndarray").T if n > 1 else np.zeros((2, 0), int)
    near = np.abs(ends[a, :, 2] - ends[b, :, 2]).max(1) < BETWEEN
    label = connected_components(coo_matrix((np.ones(near.sum(), bool), (a[near], b[near])), (n, n)), directed=False)[1] if n else []
    for i in np.unique(label):
        e, h = ends[label == i], half[label == i].max()
        p, q = e[:, :, :2].mean(0)
        z0, z1 = e[:, :, 2].min(0) - h, e[:, :, 2].max(0) + h
        s = (at - p) @ (q - p) / ((q - p) @ (q - p))
        low, high = (z[0] + s * (z[1] - z[0]) for z in (z0, z1))
        carry = (np.linalg.norm(at - p - s[:, None] * (q - p), axis=1) < THIN + (hi - lo)[:, :2].max(1) / 2) & (s > -0.02) & (s < 1.02) & (hi[:, 2] < high + THIN) & (hi[:, 2] > low - BETWEEN)
        held |= carry
        z0 = z0 - max(0, (low - lo[:, 2])[carry].max(initial=0))
        A, B, C, D = (*p, z0[0]), (*q, z0[1]), (*q, z1[1]), (*p, z1[0])
        out += [(A, B, C), (A, C, D)]
    return np.array(out, float).reshape(-1, 3, 3), held


def _chosen(p, unit, weight, cover, bare):
    """Units (triangles or whole pieces) that together cover the open points p.  unit: number of the unit of each point; weight: triangles of each unit.
    The ones that cover most for a triangle come first; one that adds less than `bare` square metres to those is left out.
    cover: metres within which one stands for another."""
    i = np.argsort(unit, kind="stable")
    first = np.searchsorted(unit[i], np.arange(len(weight) + 1))
    pair = cKDTree(p).query_pairs(cover, output_type="ndarray")
    a, b = np.concatenate([pair, pair[:, ::-1]]).T
    o = np.argsort(a, kind="stable")
    b, start = b[o], np.searchsorted(a[o], np.arange(len(p) + 1))
    covered, out = np.zeros(len(p), bool), np.zeros(len(weight), bool)
    for u in np.argsort(-np.diff(first) / weight, kind="stable"):
        own = i[first[u]:first[u + 1]]
        if np.count_nonzero(~covered[own]) > bare * PER:
            out[u] = covered[own] = True
            for q in own:
                covered[b[start[q]:start[q + 1]]] = True
    return out


# ---- the mesh -------------------------------------------------------------------------------------------------------------------------------
def across(t, ways, rng):
    """Which of the triangles t stand in the way of somebody who goes along one of the lines `ways` [[(x, y, z of the floor), ...], ...]?"""
    s, k = sample(t, rng)
    out = np.zeros(len(t), bool)
    for line in ways:
        for p, q in zip(np.array(line[:-1], float), np.array(line[1:], float)):
            u = np.clip((s[:, :2] - p[:2]) @ (q - p)[:2] / ((q - p)[:2] @ (q - p)[:2]), 0, 1)[:, None]
            off, up = np.linalg.norm(s[:, :2] - p[:2] - u * (q - p)[:2], axis=1), s[:, 2] - p[2] - u[:, 0] * (q - p)[2]
            out[k[(off < WAY) & (up > LOW) & (up < HIGH)]] = True
    return out


def mend(r, ground, solid, coarse, ways=()):
    """r: Reach(ground, level 0 of the model); ground: streets(); solid: which triangles of level 0 stop the skater; coarse: solid triangles of the coarse level.
    ways: lines of passages that stay as free as the coarse level leaves them, whatever level 0 draws across them.
    -> triangles of the collision mesh, and what was done: {"out": coarse triangles left out, "in": triangles added, "sheets", "prisms": how many of these there are}"""
    seen = r.seen
    # 1. coarse surfaces that nobody sees
    q, qk = r.near(coarse)
    far = r.alone(q, r.wall, NEAR, LOW, HIGH)
    far = far[r.tall(q[far], 0.5)]
    unseen, compared = (np.bincount(k, minlength=len(coarse)) for k in (qk[far], qk))
    out = (unseen > INVISIBLE[0] * compared) & (unseen > 0.05 * PER) | (unseen > INVISIBLE[1] * PER)
    away = coarse[out]

    # and coarse floors above or below those that one sees, a ramp half a metre under its stairs: both together would be a floor with spikes
    f, flat = r.floors, np.flatnonzero(upright(coarse) > LEVEL)
    s, sk = sample(coarse[flat], r.rng)
    a, b = f.above(r.grid.cell(s[:, :2]), s[:, 2], -OTHER, OTHER)
    off = np.full(len(s), np.inf)
    np.minimum.at(off, a, np.abs(s[a, 2] - f.z[b]))
    off[a[f.start[b] & (f.z[b] > s[a, 2])]] = np.inf               # under the ground of the city nobody stands
    odd = np.flatnonzero(np.isfinite(off) & (off > BESIDE))
    off[odd[r.carried(s[odd], seen, SAME[0], BESIDE)]] = 0         # the top of a low wall or of a kerb is no floor of its own, but one sees it there
    unseen, compared = (np.bincount(flat[k], minlength=len(coarse)) for k in (sk[np.isfinite(off) & (off > BESIDE)], sk[np.isfinite(off)]))
    out |= (unseen > INVISIBLE[0] * compared) & (unseen > 0.05 * PER)
    rest = q[~out[qk]]

    # 2. upright surfaces of level 0 without a coarse one near by
    ok = solid[r.of]
    p, k = r.wall[ok], r.of[ok]
    gone = r.alone(p, rest, NEAR, LOW, HIGH)
    high = r.tall(p[gone], 0.5)
    high[r.beside(p[gone], *BODY)] = True
    p, k = p[gone[high]], k[gone[high]]

    # 3. floors of level 0 that the coarse level does not have; the ground of the city does not help, it may have a hole under the model
    F, G = r.lying(seen, SAME[1])
    lack = solid[G]
    lack[lack] = ~r.carried(F[lack], coarse[~out], *SAME)
    F, G = F[lack], G[lack]

    # 4. what stood in the place of a coarse wall that is left out, up to its full height; up there large pieces are enough
    U, V = np.zeros((0, 3)), np.zeros(0, int)
    if len(away):
        near = np.flatnonzero(solid & (np.abs(upright(seen)) < LEVEL))
        tree = shapely.STRtree(shapely.box(*(away[:, :, :2].min(1) - AROUND).T, *(away[:, :, :2].max(1) + AROUND).T))
        near = near[np.unique(tree.query(shapely.box(*seen[near][:, :, :2].min(1).T, *seen[near][:, :, :2].max(1).T))[0])]
        s, sk = sample(seen[near], r.rng)
        by = ~missing(s, sample(away, r.rng)[0], AROUND)
        s, sk = s[by], sk[by]
        up = np.ones(len(s), bool)
        up[r.beside(s, -1.0, HIGH)] = False
        s, sk = s[up], sk[up]
        lack = missing(s, sample(coarse[~out], r.rng)[0], UPPER_COVER)
        U, V = s[lack], near[sk[lack]]

    # 5. as few triangles as will do
    if not len(p) + len(U) + len(F):
        return coarse[~out], {"out": int(out.sum()), "sheets": 0, "prisms": 0, "in": 0}
    own = np.flatnonzero(solid)
    piece = np.full(len(seen), -1)
    piece[own] = pieces(seen[own])
    count = np.bincount(piece[own])
    lo, hi = np.full((len(count), 3), np.inf), np.full((len(count), 3), -np.inf)
    for c in range(3):
        np.minimum.at(lo, piece[own], seen[own, c]); np.maximum.at(hi, piece[own], seen[own, c])
    size = hi - lo
    whole = count <= WHOLE
    round_ = ~whole & (size[:, :2].max(1) < SLIM)
    order = np.argsort(piece, kind="stable")
    start = np.searchsorted(piece[order], np.arange(len(count) + 1))
    part = lambda i: seen[order[start[i]:start[i + 1]]]
    rails = {i: b for i in np.unique(piece[k]) if not round_[i] for b in [rail(part(i))] if b}
    whole[list(rails)] = True

    def choose(p, k, cover, bare):                                 # small pieces are taken as a whole, larger ones triangle by triangle
        ok = size.max(1)[piece[k]] >= PIECE
        p, k = p[ok], k[ok]
        if not len(p):
            return np.zeros(0, int)
        names, unit = np.unique(np.where(whole[piece[k]] | round_[piece[k]], len(seen) + piece[k], k), return_inverse=True)
        i = np.maximum(names - len(seen), 0)
        weight = np.where(names < len(seen), 1, np.where(round_[i], 12, count[i]))
        return names[_chosen(p, unit.reshape(-1), weight, cover, bare)]

    take = np.unique(np.concatenate([choose(p, k, COVER, BARE), choose(F, G, 0.001, BARE), choose(U, V, UPPER_COVER, UPPER_BARE)]))       # no floor stands for the one beside it: a stair would lose half a tread
    added, prisms, things = [seen[take[take < len(seen)]]], 0, take[take >= len(seen)] - len(seen)
    slim = lambda width: things[(size[things, :2].max(1) < width) & (size[things, 2] > BODY[0])]
    posts = slim(POST)
    row, inside = sheets(lo[posts], hi[posts])
    things = np.setdiff1d(things, posts[inside])
    lines, posts = np.intersect1d(things, list(rails)), np.setdiff1d(slim(LEANING), list(rails))
    bars = [b for i in lines for b in rails[i]]
    fence, held = fences(np.array([e for e, _ in bars]).reshape(-1, 2, 3), np.array([h for _, h in bars]), lo[posts], hi[posts])
    added += [row, fence]
    for i in np.setdiff1d(things, [*lines, *posts[held]]):
        t = part(i)
        if round_[i]:
            s, _ = sample(t, r.rng)
            band = s[r.beside(s, LOW, HIGH)]
            t = prism(t, band if len(band) > 8 else s)
            prisms += 1
        added.append(t)
    did = {"out": int(out.sum()), "sheets": (len(row) + len(fence)) // 2, "prisms": prisms}
    added = np.concatenate(added)
    added = added[~across(added, ways, r.rng)]
    return np.concatenate([coarse[~out], added]), {**did, "in": len(added)}
