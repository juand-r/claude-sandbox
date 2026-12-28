"""Stage 2: everything that runs along a line of the map, for the near files (web/src/world/lines.js): fences, walls, hedges, railings, handrails, gates, steps, open tracks.

The browser gets lines, not meshes: a line is a row of points on the ground and the number of a panel (lines_panels.py), and lines.js sets the panels between them.

Arrays:  lh  u16 [n, 5]   kind | paint << 8, number of points, height (mm), width (mm, 1000 = as drawn), flags (1: another piece follows, no post at the end; 2: a piece came before)
         lp  i16 [m, 3]   points: x, z (2 cm from the centre of the region), y (cm above the sea)
         lk  u8  [m]      visible share of the sky at each point
         lines (tiles)    16 x [first line, lines, first point, points]
Steps: each segment is one tread at the height of its first point, climbing; the height of the line is the height of a step.

What a fence looks like is not on the map (only 1 % say).  choose() decides it from what lies on both sides and from the nearest house; see docs/LINES.md.

    python pack_lines.py [k/n]
"""
import math
import os
import pickle
import sys
import zlib

import numpy as np
import shapely

import decks
import ground_net
import landing_stages
import lines_panels as LP
import packlib as P
import river_stairs
import wall_heights
from surface import Surface, shared

PIECE = 64.0                                                       # metres after which a line is cut, so that it finds its tile
STEP_GROUND = 4.0                                                  # metres between two looks at the ground
FLAT, UPRIGHT = 0.06, 0.03                                         # metres by which a line may leave its points and the ground
CONTINUES, CAME = 1, 2
RISE, TREAD = 0.155, (0.27, 0.36)                                  # metres: usual step
REAL = {"villa", "house", "modern30", "slab60", "panel", "new_res", "new_office", "eclectic", "secession", "baroque", "palace", "socreal", "church", "industrial_brick", "industrial_shed", "box"}
INNER = {"eclectic", "secession", "baroque", "palace", "church"}
ESTATE = {"slab60", "panel", "socreal"}
WORKS = {"industrial_brick", "industrial_shed", "box"}
SOFT = {"grass", "garden", "scrub", "forest", "sand", "dirt"}
DRIVEN = {"road", "setts", "tram_paved"}
WHOLE = {"fence", "hedge", "chain_link", "concrete", "wood", "brick", "wall"}         # kinds that close a plot: they do not stand across a street or the beginning of a bridge
WALKED = {"path", "sidewalk", "plaza", "road", "setts", "stairs", "tram_paved", "parking", "concrete"}
TRACK = {"ballast", "tram_grass"}
GAUGE = 1.505                                                      # between the middles of two rails


def rnd(*key):
    """Number 0..1 that depends only on the key."""
    return zlib.crc32(repr(key).encode()) / 2 ** 32


def pick(table, r):
    """table: {(kind, tint, height or None): weight}"""
    total, r = sum(table.values()), r * sum(table.values())
    for k, w in table.items():
        r -= w
        if r <= 0:
            return k
    raise ValueError(total)


def paint(r, *choices):
    return choices[min(int(r * len(choices)), len(choices) - 1)]


# ---- looks ----
IRON = ("green", "green", "black", "black", "anthracite", "brown")
FRAME = ("brown", "green", "grey", "black", "rust", "white", "moss")
PLASTER = ("plaster_grey", "plaster_grey", "plaster_yellow", "plaster_white", "plaster_ochre", "plaster_rose")
WOODS = ("wood_brown", "wood_grey", "wood_honey", "wood_dark")

HILL = {"iron_stone": 15, "iron_plaster": 13, "iron_brick": 4, "frame": 15, "wood": 8, "wall_stone": 11, "wall_plaster": 9, "wall_plaster_flat": 5, "hedge+mesh_steel": 11, "slats": 6, "rod": 4, "hedge+frame": 7}
VILLA = {"iron_stone": 7, "iron_plaster": 14, "iron_brick": 9, "frame": 20, "wood": 8, "wall_plaster": 6, "hedge+mesh_steel": 10, "slats": 6, "rod": 5, "hedge+frame": 7, "iron": 10}
HOUSE = {"frame": 26, "mesh": 12, "hedge+mesh": 7, "wood": 13, "slats": 9, "sheet": 7, "wall_plaster_flat": 5, "iron_brick": 6, "iron_plaster": 5, "rod": 7, "slabs": 2, "hedge+frame": 4}
FLATS = {"frame": 25, "rod": 22, "iron_plaster": 13, "slats": 12, "hedge+rod": 14, "iron_free": 8}
YARDS = {"iron": 34, "iron_free": 18, "iron_plaster": 14, "frame": 14, "wall_plaster": 10, "rod": 8}
ESTATES = {"rod": 34, "mesh_steel": 26, "frame": 28, "hedge+mesh_steel": 8}
FACTORY = {"slabs": 30, "mesh": 26, "sheet": 14, "rod": 18, "wall_brick": 8}


def tint_of(kind, r):
    if kind.startswith("iron") or kind.startswith("gate_iron"):
        return paint(r, *IRON)
    if kind in ("frame", "sheet"):
        return paint(r, *FRAME)
    if kind == "wood":
        return paint(r, *WOODS)
    if kind == "slats":
        return paint(r, "anthracite", "wood_honey", "anthracite", "wood_brown", "grey")
    if kind.startswith("wall_plaster"):
        return paint(r, *PLASTER)
    if kind in ("rod", "mesh_steel", "ball"):
        return paint(r, "moss", "green", "moss", "anthracite")
    return None


def of_plot(style, hill, r):
    """Fence of a plot, from the style of its house."""
    t = VILLA if style == "villa" else FLATS if style in ("modern30", "new_res", "new_office") else YARDS if style in INNER else ESTATES if style in ESTATE else FACTORY if style in WORKS else HOUSE
    if hill and style in ("villa", "house", "modern30", "new_res"):
        t = HILL
    return pick(t, r)


def choose(x, left, right, style, dense, hill, wet):
    """-> kind, tint, height (m) or None for the usual one.  x: line of the map; left, right: ground on both sides; style: of the nearest house"""
    kind, h, mat, r, q = x["kind"], x["h"], str(x["material"]), rnd(x["id"], 1), rnd(x["id"], 2)
    sides = {left, right}
    if kind == "fence":
        given = h if abs(h - 1.6) > 0.01 else None
        if mat in ("concrete", "stone"):
            return "slabs" if mat == "concrete" else "wall_stone", None, given
        if mat == "wood":
            return "wood", paint(q, *WOODS), given
        if sides & {"pitch", "court"}:
            return ("ball", paint(q, "moss", "green", "grey"), given or 4.0) if r < 0.7 or given and given > 2 else ("mesh_steel", "green", given)
        if "playground" in sides:
            return ("rail_bars", paint(q, "green", "red", "blue", "brown", "yellow", "green"), given or 1.10) if r < 0.55 else ("rod", paint(q, "moss", "anthracite"), given or 1.2)
        if sides & TRACK:
            return pick({"mesh": 40, "slabs": 26, "rod": 34}, r), "moss" if q < 0.7 else "grey", given or 1.9
        if "cemetery" in sides:
            return pick({"iron_plaster": 30, "slabs": 25, "wall_brick": 25, "frame": 20}, r), "black", given
        if sides <= SOFT | WALKED and not sides <= {"road", "parking", "concrete"}:                                                            # a park or a public garden
            if dense > 0.16:
                return pick({"iron": 38, "iron_free": 34, "rail_bars": 14, "rod": 14}, r), paint(q, "green", "green", "black", "green"), given or 1.15 + 0.35 * q
            return pick({"rod": 34, "mesh_steel": 26, "frame": 24, "wood": 8, "iron_free": 8}, r), None, given
        k = of_plot(style, hill, r)
        return k, None, given
    if kind == "hedge":
        return "hedge", None, h * (0.75 + 0.5 * r)
    if kind == "chain_link":
        return ("ball", "moss", h) if h > 2.6 else (paint(q, "mesh", "mesh_steel"), None, h)
    if kind == "concrete":
        return "slabs", None, h
    if kind == "wood":
        return "wood", paint(q, *WOODS), h
    if kind == "brick":
        return "wall_brick", None, h
    if kind == "wall":
        given = h if abs(h - 1.8) > 0.01 else None
        if sides <= WALKED | SOFT | {"stairs", "rock"} and given is None:                                                                    # between two public places it is a parapet
            given = 0.95 if dense > 0.1 or hill else None
        if mat in ("stone", "basalt"):
            return "wall_stone", None, given
        if mat == "brick":
            return "wall_brick", None, given
        if "concrete" in mat:
            return "wall_concrete", None, given
        if given and given < 1.3:
            return ("retain_ashlar" if dense > 0.2 else "wall_stone"), None, given
        k = pick({"wall_stone": 38, "wall_plaster": 36, "wall_plaster_flat": 26} if hill else {"wall_plaster": 36, "wall_plaster_flat": 34, "wall_brick": 18, "wall_stone": 12}, r)
        return k, None, given
    if kind == "retaining":
        return "retain_concrete" if "concrete" in mat else "wall_brick" if mat == "brick" else "retain_ashlar" if dense > 0.3 and r < 0.6 else "retain_stone", None, h
    if kind == "city_wall":
        return "rampart", None, h
    if kind == "noise_barrier":
        return "noise", None, h
    if kind == "jersey":
        return "jersey", None, h
    if kind == "railing":
        if "stone" in mat or "concrete" in mat:
            return "wall_concrete" if "concrete" in mat else "retain_ashlar", None, h
        if mat == "wood":
            return "wood", "wood_brown", h
        if wet:
            return "rail_cast", paint(q, "green", "grey"), h
        if sides <= {"road", "sidewalk", "setts", "tram_paved", "concrete", "parking"} | TRACK:
            return "tube", paint(q, "galvanised", "grey", "green", "yellow"), h
        return "rail_bars", paint(q, "green", "grey", "black"), h
    if kind == "handrail":
        return "handrail", paint(q, "anthracite", "green", "grey", "black"), h
    if kind == "guard_rail":
        return "guard", None, h
    if kind == "chain":
        return "chain", "black", h
    if kind == "parapet":
        return "rail_bars", paint(q, "green", "grey", "anthracite"), h
    raise ValueError(f"no panel for the line kind {kind}")


# ---- lines on the ground ----
def lengths(c):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]


def cut(c, a, b):
    """The part of a line between a and b metres."""
    s = lengths(c)
    inner = (s > a + 0.02) & (s < b - 0.02)
    at = np.r_[a, s[inner], b]
    return np.column_stack([np.interp(at, s, c[:, k]) for k in range(c.shape[1])])


def normals(c):
    """Left-hand unit vectors at the points, longer in bends so that a line beside keeps its distance.  Two points at one place (the first step of a flight rises there) have the direction of the next piece."""
    d = np.diff(c[:, :2], axis=0)
    length = np.hypot(*d.T)
    real = np.flatnonzero(length > 1e-6)
    if not len(real):
        raise ValueError(f"a line without length at {c[0, :2].round(1).tolist()}")
    d = (d / np.maximum(length, 1e-6)[:, None])[real[np.minimum(np.searchsorted(real, np.arange(len(d))), len(real) - 1)]]
    n = np.column_stack([-d[:, 1], d[:, 0]])
    m = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]])
    return m / np.maximum((m * np.vstack([n[:1], n])).sum(1), 0.4)[:, None]


def thin(p):
    """Leaves out points that lie on the straight line between their neighbours: FLAT in the plane, UPRIGHT in height."""
    q = p * [1 / FLAT, 1 / FLAT, 1 / UPRIGHT]
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    stack = [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]
        t = np.clip(((q[a + 1:b] - q[a]) @ d) / max(d @ d, 1e-9), 0, 1)
        off = np.linalg.norm(q[a + 1:b] - q[a] - t[:, None] * d, axis=1)
        k = int(np.argmax(off))
        if off[k] > 1:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


class Ground(Surface):
    def ground(self, e, n):
        """As in surface.py, but five times as fast: the polygons are prepared, not the points."""
        out, geo = np.full(len(e), -1), self.tree.geometries
        shapely.prepare(geo)
        i, k = self.tree.query(shapely.points(e, n))
        hit = shapely.intersects_xy(geo[k], np.asarray(e)[i], np.asarray(n)[i])
        out[i[hit]] = k[hit]
        return out


class Region:
    def __init__(self, rx, rn, near):
        self.rx, self.rn, self.near, self.s = rx, rn, near, Ground(rx, rn)
        self.rows, self.waiting = [], []
        self.lost = {}
        guards = [shapely.linestrings(np.asarray(x["line"])[:, :2]) for k in ("railing", "fence") for x in self.s.part[k] if len(x["line"]) > 1 and x["kind"] != "handrail"]
        self.fences = shapely.STRtree(guards) if guards else None

    # -- what is where
    def ground(self, e, n):
        """Height of a line on the ground: the higher of the two sides, so that no plinth sinks into a pavement."""
        k = self.s.ground(e, n)
        up = np.where(k >= 0, self.s.lift[k], 0.12)
        return self.s.quays.height(e, n) + np.where(up < 0, 0.12, np.minimum(up, 0.6))

    def classes(self, pts):
        k = self.s.ground(pts[:, 0], pts[:, 1])
        return np.where(k >= 0, self.s.cls[k], "house")

    def sides(self, c, off=0.9):
        """Ground on the left and on the right of the middle of a line."""
        s = lengths(c)
        a, b = cut(c, max(s[-1] / 2 - 0.5, 0), min(s[-1] / 2 + 0.5, s[-1]))[[0, -1]]
        d = (b - a)[:2] / max(np.hypot(*(b - a)[:2]), 1e-6)
        m = ((a + b) / 2)[:2]
        return m, m + off * np.array([-d[1], d[0]]), m - off * np.array([-d[1], d[0]])

    # -- adding
    def line(self, kind, c, tint=None, h=None, w=None, y=None, flags=0, shift=0.0):
        """A line that stands on the ground (y None) or at the given heights of its points."""
        d = LP.KINDS[kind]
        t = LP.TINT[tint or d["tint"] or "none"]
        c = np.asarray(c, float)[:, :2]
        keep = np.r_[True, np.hypot(*np.diff(c, axis=0).T) > 0.03]
        c = c[keep]
        if len(c) < 2:
            return
        if y is None:
            c = shapely.get_coordinates(shapely.segmentize(shapely.simplify(shapely.linestrings(c), FLAT), STEP_GROUND))
        else:
            y = np.asarray(y, float)[keep]
        self.waiting.append((kind, t, h if h is not None else d["h"], w if w is not None else 1.0, c, y, flags, shift))

    def finish(self):
        """Asks for all heights at once, then cuts the lines into pieces."""
        todo = [x for x in self.waiting if x[5] is None]
        if todo:
            c = np.concatenate([x[4] for x in todo])
            y = np.split(self.ground(c[:, 0], c[:, 1]), np.cumsum([len(x[4]) for x in todo])[:-1])
        it = iter(y if todo else ())
        for kind, t, h, w, c, given, flags, shift in self.waiting:
            stepped = LP.KINDS[kind]["stepped"]
            p = np.column_stack([c, (next(it) if given is None else given) + shift])
            if not stepped:
                p = thin(p)
            total = lengths(p)[-1]
            n = 1 if stepped else max(1, math.ceil(total / PIECE - 0.2))
            for i in range(n):
                q = p if n == 1 else cut(p, total * i / n, total * (i + 1) / n)
                self.rows.append((LP.NUMBER[kind], t, h, w, q, flags | (CONTINUES if i < n - 1 else 0) | (CAME if i else 0)))

    def arrays(self):
        mid = np.array([cut(r[4], 0, lengths(r[4])[-1] / 2)[-1, :2] if len(r[4]) > 1 else r[4][0, :2] for r in self.rows]).reshape(-1, 2)
        tile = P.tile_of(mid[:, 0], mid[:, 1], self.rx, self.rn)
        order = np.lexsort(([r[0] for r in self.rows], tile)) if self.rows else np.zeros(0, int)
        rows, tile = [self.rows[i] for i in order], tile[order]
        lh = np.array([[r[0] | r[1] << 8, len(r[4]), round(r[2] * 1000), round(r[3] * 1000), r[5]] for r in rows], int).reshape(-1, 5)
        p = np.concatenate([r[4] for r in rows]) if rows else np.zeros((0, 3))
        with np.load(P.PACK / "sky" / f"r_{self.rx}_{self.rn}.npz") as z:
            sky = z["sky"]
        j = np.clip((((self.rn + 1) * P.REGION - p[:, 1]) / 4).astype(int), 0, 255)
        i = np.clip(((p[:, 0] - self.rx * P.REGION) / 4).astype(int), 0, 255)
        first = np.r_[0, np.cumsum(lh[:, 1])]
        tiles = [[a, n, int(first[a]), int(first[a + n] - first[a])] for a, n in P.ranges(tile).tolist()]
        return dict(lh=P.to_u16(lh, "lines"), lp=np.column_stack([P.to_i16(P.qx(p[:, 0], self.rx), "lines"), P.to_i16(P.qz(p[:, 1], self.rn), "lines"), P.to_u16(P.qy(p[:, 2]), "height of lines").view(np.int16)]),
                    lk=sky[j, i] // 16 * 17, tiles=np.array(tiles, np.int32))


# ---- fences and walls ----
LOW_DECK = 2.2                                                     # metres: below a bridge that lies higher than this over the ground a fence goes on


def on_low_deck(pts):
    """Which points lie where a bridge begins and is still close to the ground?  The ground step knows no bridges: to it the bare end of the street under one is the front of a plot, and it
    puts a fence there, right across the street."""
    s, hit = shared(), np.zeros(len(pts), bool)
    i, k = s["tree"].query(shapely.points(pts), predicate="intersects")
    for d in np.unique(k):
        at = i[k == d]
        hit[at] |= decks.height(s["decks"][d]["lines"], *pts[at].T) - s["terrain"].height(*pts[at].T) < LOW_DECK
    return hit


def off_low_decks(fences):
    """Fences and walls of the ground step without what stands across the beginning of a bridge, for the hedges (pack_trees.py) and the ways of the people (pack_walks.py) too"""
    near = set(shared()["tree"].query(np.array([shapely.linestrings(np.asarray(x["line"], float)[:, :2]) for x in fences], object), predicate="intersects")[0].tolist()) if fences else ()
    return [y for i, x in enumerate(fences) for y in (
        [{**x, "line": c} for c in clear_of(None, [np.asarray(x["line"], float)[:, :2]], (), step=0.5, also=on_low_deck)[0]] if i in near and x["kind"] in WHOLE else [x])]


def clear_of(R, lines, classes, beside=0.0, step=1.0, also=None):
    """The parts of each line that do not lie on ground of these classes.  beside: only where the ground is of these classes this far on both sides as well; also: a function that finds more
    places to leave out"""
    if not lines:
        return []
    at = [np.linspace(0, lengths(c)[-1], max(int(lengths(c)[-1] / step), 1) + 1) for c in lines]
    pts = [np.column_stack([np.interp(a, lengths(c), c[:, k]) for k in (0, 1)]) for a, c in zip(at, lines)]
    on = np.isin(R.classes(np.concatenate(pts)), list(classes)) if classes else np.zeros(sum(map(len, pts)), bool)
    if beside:
        side = np.concatenate([normals(p) for p in pts]) * beside
        for d in (side, -side):
            on &= np.isin(R.classes(np.concatenate(pts) + d), list(classes))
    if also:
        on |= also(np.concatenate(pts))
    out = []
    for c, a, hit in zip(lines, at, np.split(on, np.cumsum([len(a) for a in at])[:-1])):
        edge = np.flatnonzero(np.diff(np.r_[1, hit.astype(int), 1]))                                   # free from edge[0] up to before edge[1], and so on
        out.append([c] if not hit.any() else [cut(c, a[i], a[j - 1]) for i, j in zip(edge[::2], edge[1::2]) if a[j - 1] - a[i] > 1.5])
    return out


def plots(c, seed):
    """Lengths of street front with one owner: -> [(a, b, number)]"""
    total, at, out, i = lengths(c)[-1], 0.0, [], 0
    while at < total:
        w = 13.0 + 11.0 * rnd(seed, "plot", i)
        end = total if total - at < w * 1.45 else at + w
        out.append((at, end, i))
        at, i = end, i + 1
    return out


def barriers(R, part):
    items = []                                                     # (line, entry, seed, front of a whole plot)
    for key in ("fence", "wall", "railing"):
        for x in part[key]:
            if x["kind"] == "handrail":
                continue
            c = np.asarray(x["line"], float)[:, :2]
            if x["id"] == "guess":
                seed = ("guess", int(c[0, 0]), int(c[0, 1]))
                items += [(cut(c, a, b), x, (*seed, i), True) for a, b, i in plots(c, seed)]
            else:
                items.append((c, x, x["id"], False))
    # Plots and streets come from different sources: what stands in the middle of a street or across the beginning of a bridge is left out.
    whole = [i for i, x in enumerate(items) if x[1]["kind"] in WHOLE]
    parts = dict(zip(whole, clear_of(R, [items[i][0] for i in whole], DRIVEN, 0.8, 0.5, on_low_deck)))
    items = [(c, x, seed, guess and c is line) for i, (line, x, seed, guess) in enumerate(items) for q in [parts.get(i, [line])] for c in q]
    if not items:
        return []
    look = [R.sides(c) for c, *_ in items]
    mid, left, right = (np.array([l[k] for l in look]) for k in range(3))
    cl, cr = R.classes(left), R.classes(right)
    far_l, far_r = (R.classes(np.array([(p[0] + (p[k] - p[0]) * 7) for p in look])) for k in (1, 2))
    style = R.near.style(mid)
    dense, height = ground_net.density(mid[:, 0], mid[:, 1]), R.s.terrain.height(mid[:, 0], mid[:, 1])
    hill = (mid[:, 0] < 600) & (height > 118)
    ends = []
    for k, (c, x, seed, guess) in enumerate(items):
        wet = "water" in (far_l[k], far_r[k], cl[k], cr[k]) or "quay" in (cl[k], cr[k])
        if x["id"] == "guess":
            kind, tint, h = of_plot(style[k], bool(hill[k]), rnd(seed, 1)), None, None
            h_of = 0.88 + 0.26 * rnd(seed, 3)
        else:
            kind, tint, h = choose(x, cl[k], cr[k], style[k], dense[k], bool(hill[k]), wet)
            h_of = 0.95 + 0.1 * rnd(seed, 3)
        plant = kind.startswith("hedge+")
        kind = kind.split("+")[-1]
        h = h if h else LP.KINDS[kind]["h"] * h_of
        tint = tint or tint_of(kind, rnd(seed, 4))
        if x["kind"] in wall_heights.BESIDE:
            retaining(R, kind, c, x)
            continue
        if kind == "wall_stone" and hill[k] and rnd(seed, 5) < 0.16:
            ivy(R, c, h, seed)
        R.line(kind, c, tint, h)
        if plant:                                                  # behind the fence, on the side away from the street
            side = 1 if cl[k] in ("yard", "house", "garden") or cl[k] in SOFT and cr[k] in WALKED else -1
            R.line("hedge", c + normals(c) * side * 0.55, None, h * (1.02 + 0.35 * rnd(seed, 6)), 0.8 + 0.25 * rnd(seed, 7))
        if kind in ("frame", "iron", "iron_free", "iron_stone", "iron_brick", "iron_plaster", "sheet", "slats", "wood", "rod", "mesh", "mesh_steel", "slabs", "wall_plaster", "wall_plaster_flat", "wall_stone", "wall_brick"):
            s = lengths(c)
            for end, (a, b) in ((0, (c[0], c[min(1, len(c) - 1)])), (1, (c[-1], c[-2]))):
                ends.append((a, (a - b) / max(np.hypot(*(a - b)), 1e-6), kind, tint, h, guess, style[k]))
    return ends


def ivy(R, c, h, seed):
    total = lengths(c)[-1]
    at = 0.0
    while at < total - 2:
        w = min(3 + 9 * rnd(seed, "ivy", int(at)), total - at)
        if rnd(seed, "ivy?", int(at)) < 0.55 and w > 1.5:
            q = cut(c, at, at + w)
            R.line("ivy", q + normals(q) * 0.06, None, h + 0.12, 0.72)
        at += w + 0.5


def retaining(R, kind, c, x):
    """A wall between a higher and a lower side: its top follows the higher side (wall_heights.py).  The terrain has no step there, it slopes, so both are measured beside the wall."""
    tags = wall_heights.tags().get(x["id"], {})
    if wall_heights.no_wall(shapely.linestrings(c), tags):
        return
    c = shapely.get_coordinates(shapely.segmentize(shapely.simplify(shapely.linestrings(c), FLAT), STEP_GROUND))
    off, nrm = wall_heights.BESIDE[x["kind"]], normals(c)
    y = np.array([R.ground(*(c + nrm * d).T) for d in (-off, -0.3, 0, 0.3, off)])
    low, high = y.min(0), y.max(0)
    top = wall_heights.tops(x["kind"], low, high, tags)
    if len(top) > 2:                                               # smooth: walls are built level or with one slope
        k = np.array([0.25, 0.5, 0.25])
        top = np.maximum(np.convolve(np.pad(top, 1, "edge"), k, "valid"), high + 0.1)
    tall = min(float((top - low).max()), 14.0)
    R.line(kind, c, None, tall, y=top - tall)
    if x["kind"] == "retaining" and np.median(top - low) > 1.1 and np.median(top - high) < 0.5:                  # who walks above it is kept from falling: usual, but on the map only sometimes
        s, m = (1 if y[-1].mean() > y[0].mean() else -1), len(c) // 2
        above = R.classes(c + nrm * s * 1.5)
        mapped = R.fences.query(shapely.linestrings(c[[0, -1]] if len(c) < 3 else c[[0, m, -1]]), predicate="dwithin", distance=1.5) if R.fences else []
        if np.isin(above, list(WALKED)).mean() > 0.6 and not len(mapped):
            quay = "water" in R.classes(np.vstack([c[m] + nrm[m] * d for d in range(-120, 121, 15)]))
            R.line("rail_cast" if quay else "rail_bars", c, paint(rnd(x["id"], 5), "green", "green", "grey") if quay else paint(rnd(x["id"], 5), "black", "green", "grey"), 0.95, y=top - 0.01)


PUBLIC = {"foot", "steps", "walk", "cycle", "street"}              # ways on which everybody may go: their gates stand open by day, and the game has no open ones


def gates(R, part, ends):
    """Gates of the map, and gates in the openings of plot fences that are as wide as a drive."""
    done = []
    lift = [g for g in part["gate"] if g["kind"] in ("lift_gate", "swing_gate") and np.isfinite(g["dir"]).all()]
    for g in lift:
        d = np.asarray(g["dir"], float)
        c, w = np.array([g["e"], g["n"]]), float(np.clip(g["width"], 2.6, 6.0))
        side = np.array([-d[1], d[0]]) * (1 if rnd(int(g["e"]), int(g["n"])) < 0.5 else -1)
        R.line("boom", [c - side * w / 2, c + side * w / 2], paint(rnd(int(g["e"])), "yellow", "white", "grey"))
        done.append(c)
    if not ends:
        return
    pts = shapely.points(np.array([e[0] for e in ends]))
    tree = shapely.STRtree(pts)
    a, b = tree.query(pts, predicate="dwithin", distance=6.4)
    used = set()
    nodes = [(np.array([g["e"], g["n"]]), g["way"]) for g in part["gate"] if g["kind"] not in ("lift_gate", "swing_gate")]
    for i, j in sorted(zip(a.tolist(), b.tolist()), key=lambda q: shapely.distance(pts[q[0]], pts[q[1]])):
        if i >= j or i in used or j in used:
            continue
        p, q = ends[i], ends[j]
        d = q[0] - p[0]
        w = float(np.hypot(*d))
        if w < 0.8 or (p[1] @ d) / w < 0.8 or (q[1] @ -d) / w < 0.8:
            continue
        m = (p[0] + q[0]) / 2
        here = [way for c, way in nodes if np.hypot(*(c - m)) < w / 2 + 1.0]
        node = bool(here)
        if PUBLIC.intersection(here):
            used |= {i, j}
            continue
        if any(np.hypot(*(c - m)) < 3 for c in done) or not node and (w < 3.3 or not (p[5] and q[5]) or p[6] not in ("villa", "house", "modern30", "new_res") or rnd(int(m[0]), int(m[1])) < 0.2):
            continue
        used |= {i, j}
        kind = "gate_sheet" if p[2] in ("sheet", "slats", "wood", "slabs", "wall_plaster_flat") else "gate_iron"
        tint = "brown" if p[3] and p[3].startswith(("wood", "plaster")) or p[3] is None else p[3]
        R.line(kind + ("_wide" if w > 2.2 else ""), [p[0], q[0]], tint, min(max(p[4], 1.4), 2.1))


def platforms(R):
    """The tube barrier on the street side of tram platforms (30 cm high in the ground step), open where people cross.  Not on the map; usual on the big roads."""
    lift = R.s.lift
    low = [k["line"][np.asarray(k["h"]) < 0.10] for k in R.s.part.get("kerb", [])]
    low = shapely.STRtree(shapely.points(np.concatenate(low))) if any(len(x) for x in low) else None
    for i in np.flatnonzero(np.abs(lift - 0.30) < 0.01):
        ring = shapely.get_coordinates(shapely.segmentize(shapely.simplify(shapely.get_exterior_ring(shapely.orient_polygons(R.s.tree.geometries[i])), 0.05), 1.0))
        d = np.diff(ring, axis=0)
        size = np.hypot(*d.T)
        d /= np.maximum(size, 1e-6)[:, None]
        mid, out = (ring[1:] + ring[:-1]) / 2, np.column_stack([d[:, 1], -d[:, 0]])                      # the outside lies on the right
        side = np.isin(R.classes(mid + out * 0.6), ["road", "setts"]) & np.isin(R.classes(mid + out * 2.2), ["road", "setts"])
        if low is not None:
            side[low.query(shapely.points(mid), predicate="dwithin", distance=1.4)[0]] = False
        if side.all() or not side.any():
            continue
        k = int(np.argmin(side))                                   # begin at an open place
        side, start = np.roll(side, -k), np.roll(ring[:-1], -k, 0)
        edge = np.flatnonzero(np.diff(np.r_[0, side.astype(int), 0]))
        pts = np.vstack([start, start[:1]])
        for a, b in zip(edge[::2], edge[1::2]):
            c = pts[a:b + 1]
            if lengths(c)[-1] > 5:
                c = cut(c, 0.4, lengths(c)[-1] - 0.4)
                R.line("tube", c + normals(c) * 0.22, paint(rnd(int(ring[0, 0]), int(ring[0, 1])), "galvanised", "grey", "green"), 1.0)


# ---- steps ----
def split(R, x):
    """A flight that the terrain leads over a hump or through a dip of more than 30 cm becomes two or three."""
    c = np.asarray(x["line"], float)[:, :2]
    if x["storey"] == "deck" or lengths(c)[-1] < 4:
        return [x]
    L = lengths(c)[-1]
    at = np.linspace(0, L, int(L / 0.4) + 1)
    q = np.column_stack([np.interp(at, lengths(c), c[:, k]) for k in (0, 1)])
    g = R.s.quays.height(q[:, 0], q[:, 1])
    ends = [0, len(g) - 1]
    for i in (int(np.argmax(g)), int(np.argmin(g))):
        off = max(g[i] - max(g[0], g[-1]), min(g[0], g[-1]) - g[i])
        if off > 0.3 and min(at[i], L - at[i]) > 1.0:
            ends.append(i)
    ends = sorted(set(ends))
    return [x] if len(ends) == 2 else [dict(x, line=cut(c, at[a], at[b]), count_src="split") for a, b in zip(ends, ends[1:])]


def flight(R, x):
    """Steps that fit the ground at both ends and never lie below it in between.
    -> points at the front edge of each step and the end of the last one (e, n, height of the tread), height of a step, or None where the terrain is level"""
    c = np.asarray(x["line"], float)[:, :2]
    c = c[np.r_[True, np.hypot(*np.diff(c, axis=0).T) > 0.03]]
    if len(c) < 2:
        return None
    L = lengths(c)[-1]
    at = np.linspace(0, L, max(int(L / 0.2), 4) + 1)
    s = lengths(c)
    p = np.column_stack([np.interp(at, s, c[:, 0]), np.interp(at, s, c[:, 1])])
    if x["storey"] == "deck":
        g = R.s.on_deck(p[:, 0], p[:, 1], 0.12)
        g = np.where(np.isfinite(g), g, R.ground(p[:, 0], p[:, 1]))
    else:
        nrm, half = normals(p), x["width"] / 2 - 0.1
        mid = R.ground(p[:, 0], p[:, 1])
        beside = np.maximum(R.ground(*(p + nrm * half).T), R.ground(*(p - nrm * half).T))
        g = np.clip(beside, mid, mid + 0.25)                       # the slope across: the higher side counts
        out = np.array([p[0] + (p[0] - p[1]) / np.hypot(*(p[0] - p[1])) * 0.35, p[-1] + (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2])) * 0.35])
        g[[0, -1]] = np.where(R.classes(out) == "house", mid[[0, -1]], R.ground(out[:, 0], out[:, 1]))                  # what lies in front of the ends counts there
    if g[-1] < g[0]:
        p, g = p[::-1], g[::-1]
    H = g[-1] - g[0]
    if H < 0.10 or L < 0.25:
        return None
    N = x["count"] if x["count_src"] == "osm" and 0.10 <= H / x["count"] <= 0.21 and L / x["count"] >= 0.2 else max(1, round(H / RISE))
    if L / N < 0.24:
        N = max(1, math.ceil(H / 0.19))
    if L / N < 0.15:                                               # steeper than any stairs: the ground there is a bank or a wall
        return None
    r = H / N
    m = np.minimum(np.maximum.accumulate(g), g[-1])
    pos = np.array([at[min(np.searchsorted(m, g[0] + k * r + 0.004, side="right"), len(at) - 1)] for k in range(N)])             # where the ground reaches the tread before: there a step must have risen
    pos = np.maximum(pos - 0.2, 0)
    even = np.arange(N) * L / N
    if L / N <= 0.42 and (even <= pos + 0.03).all():
        s = even
    else:
        room = min(1.2, 0.25 * L)
        for t in (min(L / N, TREAD[1]), 0.31, TREAD[0], 0.24):     # shorter treads only where the ground is steeper than the flight
            t = min(t, L / N)
            s, nxt = np.zeros(N), L
            for k in range(N - 1, -1, -1):
                s[k] = nxt - t
                if s[k] > pos[k]:                                  # a landing, long enough for some regular steps below it
                    s[k] = max(pos[k] - room, k * t) if nxt - pos[k] > 2 * t else pos[k]
                s[k] = max(min(s[k], nxt - t), k * t)
                nxt = s[k]
            if (s <= pos + 0.2).all():
                break
    sp = np.r_[s, L]
    q = np.column_stack([np.interp(sp, at, p[:, 0]), np.interp(sp, at, p[:, 1]), g[0] + r * np.r_[np.arange(1, N + 1), N]])
    return q, r


STONE = {"paving_stones", "sett", "stone", "unhewn_cobblestone", "cobblestone", "tiles", "rock", "pebblestone"}


def steps(R, part, handrails):
    tree = shapely.STRtree([shapely.linestrings(np.asarray(h["line"])[:, :2]) for h in handrails]) if handrails else None
    used = set()
    level = 0
    for x in (y for x in part["steps"] for y in ([x] if x["down"] is not None else split(R, x))):
        c = np.asarray(x["line"], float)[:, :2]
        w = float(x["width"])
        g = shapely.linestrings(c)
        near = tree.query(g, predicate="dwithin", distance=w / 2 + 0.3) if tree else []
        rails = [j for j in near if shapely.hausdorff_distance(shapely.linestrings(np.asarray(handrails[j]["line"])[:, :2]), g) < w / 2 + 1.5 or shapely.within(shapely.linestrings(np.asarray(handrails[j]["line"])[:, :2]), shapely.buffer(g, w / 2 + 0.3))]
        used |= set(rails)
        if x["under"] or x["storey"] == "under":
            continue
        f = flight(R, x) if x["down"] is None else river_stairs.flight(x, x["down"], *river_stairs.levels(R, x["down"]))
        if f is None:
            level += 1
            continue
        q, r = f
        stone = x["surface"] in STONE
        m = q[len(q) // 2]
        old = ground_net.density(m[0], m[1]) > 0.12 and m[0] < 900
        kind = "step_stone" if stone or old and rnd(x["id"], 1) < 0.7 else "step_concrete"
        R.line(kind, q[:, :2], None, r, w, y=q[:, 2])
        if len(q) < 4:
            continue
        # the line of the front edges, for what runs beside the steps
        nose = thin(np.vstack([[*(q[0, :2]), q[0, 2] - r], q[:-1]])) if len(q) > 2 else q
        nose[0, 2] += r * 0.4
        nrm = normals(nose)
        kinds = R.classes(np.vstack([m[:2] + s * normals(q)[len(q) // 2] * (w / 2 + 0.7) for s in (1, -1)]))
        side = {1: False, -1: False}
        base = {}
        n_q = normals(q)[len(q) // 2]
        free = landing_stages.crossed(q) or x["down"] is not None  # the wall of the quay stands beside stairs into the river
        for s, k in ((1, kinds[0]), (-1, kinds[1])):
            wall = not free and x["storey"] != "deck" and len(q) > 6 and w > 1.4 and k not in ("house", "stairs") and rnd(x["id"], 3) < 0.7
            base[s] = (w / 2 + 0.13, 0.30, 0.20) if wall else (w / 2 - 0.09, 0.0, 0.0)
            if wall:
                R.line("cheek", nose[:, :2] + nrm * s * base[s][0], None, 0.45, 1.0, y=nose[:, 2] - 0.18)
        iron = stone and old
        out = None if x["down"] is None else river_stairs.open_side(x["down"])
        if out is not None:                                        # along the quay: a wall below the open side of the steps, down into the water
            s, tall = 1 if n_q @ out > 0 else -1, float(np.ptp(nose[:, 2])) + 1.0
            R.line("retain_ashlar", nose[:, :2] + nrm * s * (w / 2 + 0.25), None, tall, y=nose[:, 2] + 0.05 - tall)
        look = ("handrail_iron", "black") if iron else ("handrail", paint(rnd(x["id"], 2), "anthracite", "green", "grey", "black"))
        middle = False
        for j in rails:                                            # on which side does the map have one?
            h = np.asarray(handrails[j]["line"])[:, :2]
            o = float((shapely.get_coordinates(shapely.line_interpolate_point(shapely.linestrings(h), 0.5, normalized=True))[0] - shapely.get_coordinates(shapely.line_interpolate_point(shapely.linestrings(q[:, :2]), shapely.line_locate_point(shapely.linestrings(q[:, :2]), shapely.line_interpolate_point(shapely.linestrings(h), 0.5, normalized=True))))[0]) @ n_q)
            if abs(o) < 0.3:
                middle = True
            else:
                side[1 if o > 0 else -1] = True
        for s in (1, -1):
            if side[s] and not free:
                off, _, up = base[s]
                R.line(look[0], nose[:, :2] + nrm * s * off, look[1], 0.95 if not up else 0.80, y=nose[:, 2] + (up + 0.05 if up else 0))
        if middle and not free:
            R.line(look[0], nose[:, :2], look[1], 0.95, y=nose[:, 2])
    R.lost["flights on level ground"] = level
    for j, h in enumerate(handrails):                              # handrails of ramps
        c = np.asarray(h["line"], float)[:, :2]
        if j not in used and h["id"] != "guess" and int(c[0, 0] // P.REGION) == R.rx and int(c[0, 1] // P.REGION) == R.rn:
            for q in landing_stages.without_ways(c):
                R.line("handrail", q, "grey", h["h"])


# ---- tracks ----
def tracks(R, part):
    """Rails that do not lie in paving, one line for each, and the sleepers below them."""
    rails = [np.asarray(r["line"], float)[:, :2] for r in part["rail"] if len(r["line"]) > 1 and not r["embedded"]]
    kinds = [r["kind"] for r in part["rail"] if len(r["line"]) > 1 and not r["embedded"]]
    if not rails:
        return
    g = np.array([shapely.linestrings(x) for x in rails], object)
    tree, mid = shapely.STRtree(g), shapely.line_interpolate_point(g, 0.5, normalized=True)
    done = set()
    free = clear_of(R, rails, WALKED)                              # on a street or a path a rail lies level with the paving
    for i, c in enumerate(rails):
        for q in free[i]:
            R.line("rail", q, None, 0.13, shift=0.02)
        for j in tree.query(mid[i], predicate="dwithin", distance=1.62):
            if j == i or (min(i, j), max(i, j)) in done or shapely.distance(mid[i], g[j]) < 0.7:
                continue
            o = shapely.get_coordinates(shapely.line_interpolate_point(g[j], shapely.line_locate_point(g[j], mid[i])))[0] - shapely.get_coordinates(mid[i])[0]
            s = shapely.line_locate_point(g[i], mid[i])
            a, b = shapely.get_coordinates(shapely.line_interpolate_point(g[i], [max(s - 0.5, 0), s + 0.5]))
            side = 1 if (b - a)[0] * o[1] - (b - a)[1] * o[0] > 0 else -1
            done.add((min(i, j), max(i, j)))
            gap = float(np.hypot(*o))
            for q in free[i]:
                R.line("sleepers_wood" if kinds[i] in ("disused", "narrow_gauge") or rnd(int(c[0, 0] / 300), int(c[0, 1] / 300)) < 0.2 else "sleepers", q + normals(q) * side * gap / 2, None, 0.02, gap / GAUGE)
            break


# ---- bridges ----
def bridges(R):
    box = shapely.box(R.rx * P.REGION, R.rn * P.REGION, (R.rx + 1) * P.REGION, (R.rn + 1) * P.REGION)
    for d in shared()["decks"]:
        if d["own"] is not None or not shapely.intersects(d["outline"], box):
            continue
        ways = {w["kind"] for w in d["way"]}
        for x in d["railing"]:
            for part in shapely.get_parts(shapely.intersection(shapely.linestrings(np.asarray(x["line"])[:, :2]), box)):
                if part.geom_type != "LineString" or part.length < 0.5:
                    continue
                c = shapely.get_coordinates(shapely.segmentize(shapely.simplify(part, FLAT), STEP_GROUND))
                y = decks.height(d["lines"], c[:, 0], c[:, 1])
                over = y - R.s.terrain.height(c[:, 0], c[:, 1])
                if over.max() < 0.5:                               # a culvert: the map draws a bridge, there is nothing to fall from
                    continue
                r = rnd(d["id"])
                kind = "tube" if ways <= {"rail", "disused", "light_rail", "narrow_gauge"} else "rail_bars"
                R.line(kind, c, x.get("tint") or paint(r, "green", "grey", "anthracite", "galvanised"), 1.1, y=y + (0.12 if ways - {"rail", "disused", "light_rail", "narrow_gauge", "tram"} else 0.0))


class Houses:
    """Style of the nearest real house.  An extract of buildings.pkl is kept, because reading the whole file takes longer than the lines of a region."""
    def __init__(self):
        source, kept = P.BUILD / "buildings.pkl", P.part_dir("lines") / "houses.pkl"
        if not kept.exists() or kept.stat().st_mtime < source.stat().st_mtime:
            b = [x for x in P.load("buildings.pkl") if x["style"] in REAL and x["poly"].area > 40]
            new = kept.with_suffix(f".{os.getpid()}")
            new.write_bytes(pickle.dumps((np.array([x["style"] for x in b], object), shapely.to_wkb(shapely.simplify(np.array([x["poly"] for x in b], object), 1.0))), protocol=5))
            new.replace(kept)
        self.names, polys = pickle.loads(kept.read_bytes())
        self.tree = shapely.STRtree(shapely.from_wkb(polys))

    def style(self, pts):
        out = np.full(len(pts), "none", object)
        a, b = self.tree.query_nearest(shapely.points(pts), max_distance=60.0, all_matches=False)
        out[a] = self.names[b]
        return out


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    out = P.part_dir("lines")
    near = Houses()
    cuts = P.landmark_ground("cut")
    openings = cuts + list(landing_stages.ways_in().geometries)      # nothing stands across the way to a landing stage
    cut_tree, opening_tree = shapely.STRtree(cuts), shapely.STRtree(openings)
    for rx, rn in todo:
        R = Region(rx, rn, near)
        part = {k: list(v) if isinstance(v, list) else v for k, v in R.s.part.items() if k in ("fence", "wall", "railing", "steps", "gate", "rail")}
        for key in ("fence", "wall", "railing", "steps", "rail"):    # landmarks bring their own floor and what stands on it
            part[key] = [y for x in part[key] for y in (outside(x, cuts, cut_tree) if key in ("steps", "rail") else outside(x, openings, opening_tree))]
        handrails = [x for x in part["railing"] if x["kind"] == "handrail"]
        ends = barriers(R, part)
        gates(R, part, ends)
        platforms(R)
        steps(R, part, handrails)
        tracks(R, part)
        bridges(R)
        R.finish()
        a = R.arrays()
        np.savez_compressed(out / f"r_{rx}_{rn}.npz", **a)
        print(f"{rx},{rn}: {len(a['lh'])} lines, {len(a['lp'])} points, " + ", ".join(f"{v} {k}" for k, v in R.lost.items()), flush=True)


def outside(x, cuts, tree):
    c = np.asarray(x["line"], float)[:, :2]
    if len(c) < 2:
        return []
    g = shapely.linestrings(c)
    hit = tree.query(g, predicate="intersects")
    if not len(hit):
        return [x]
    if "count" in x:                                               # a flight is either whole or left out
        return [] if shapely.intersection(g, shapely.union_all([cuts[i] for i in hit])).length > 0.3 * g.length else [x]
    left = shapely.get_parts(shapely.difference(g, shapely.union_all([cuts[i] for i in hit])))
    return [{**x, "line": shapely.get_coordinates(q)} for q in left if q.geom_type == "LineString" and q.length > 0.5]


if __name__ == "__main__":
    main()
