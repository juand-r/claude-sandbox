"""Parts that the landmarks of group 8 share (opera, nyugati_station, kodaly_korond, vigszinhaz, house_of_terror, lehel_market, szent_istvan_park).

The functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall face lies in y = 0
(the frame of k.along and k.wall). All of them look after the levels of detail themselves: small parts disappear at level 1, and level 2 draws nothing but big masses.
"""
import contextlib
import json
import math
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

import container
from kit import kit as _kit
from kit.kit import PATTERNS, _earcut, _parts


# ---- light bake --------------------------------------------------------------------------------------------------------------------------
# Two settings of the kit that these models need, made here because kit.py belongs to everybody:
# 1. Sheets with the pattern "lattice" (glazing bars, railings, openwork) are holes for the most part, but the bake and the preview take them for solid walls. A hall under
#    a glass roof would be black inside. The ray caster therefore does not get these faces. (They stay in the model and in the collision mesh.)
# 2. The kit splits every edge longer than 1 m where the light changes by more than 0.09. On long mouldings under consoles that triples the number of triangles.

REFINE_NEAR = (3.6, 26.0, 0.2, 1)             # shortest edge that may be split, edges that are always split, tolerance, rounds
REFINE_FAR = (10.0, 60.0, 0.25, 1)
CLEAR = set()                                  # names of further materials that let the light through (outer side of glazing that is only a frame from inside)
_write_solid = _kit._write_mesh


def _write_without_lattices(path, v, n, f, m, palette, lights):
    solid = np.array([p["pattern"] != PATTERNS.index("lattice") and p["name"] not in CLEAR for p in palette])[np.asarray(m)]
    _write_solid(path, v, n, np.asarray(f)[solid], np.asarray(m)[solid], palette, lights)


_kit._write_mesh = _write_without_lattices
_kit.REFINE[0], _kit.REFINE[1] = REFINE_NEAR, REFINE_FAR


# ---- ends of mouldings ------------------------------------------------------------------------------------------------------------------
# The ends that k.sweep puts on open paths face inwards and are therefore invisible. They are made here, whichever way round the profile is given.

_sweep_open = _kit.Kit.sweep


def _sweep(self, profile, path, closed=False, z=0, caps=True):
    _sweep_open(self, profile, path, closed, z, caps=False)
    pr, p = np.asarray(profile, float), np.asarray(path, float)[:, :2]
    if closed or not caps or len(pr) < 3 or self.small(np.ptp(pr[:, 0]), np.ptp(pr[:, 1]), 1e3):
        return
    turn = np.sign(np.sum(pr[:, 0] * np.roll(pr[:, 1], -1) - np.roll(pr[:, 0], -1) * pr[:, 1]))
    for at, a, b, s in ((p[0], p[0], p[1], 1), (p[-1], p[-2], p[-1], -1)):
        d = (b - a) / np.linalg.norm(b - a)
        pts = [[at[0] + d[1] * o, at[1] - d[0] * o, z + u] for o, u in pr]
        self.face(pts if s * turn > 0 else pts[::-1])


_kit.Kit.sweep = _sweep


# ---- smaller files -----------------------------------------------------------------------------------------------------------------------
# The kit sorts the vertices by x. Sorted by material, height, normal and x, and with coarser steps where nobody sees them, the same model takes a quarter to a third less.

UV_STEP, LIGHT_STEP = 8, 8                    # centimetres of the texture coordinates of materials without a pattern; steps of the baked light (of 255)
NOISE = 48                                    # corners alike in all but the light share its mean when it differs by no more than this (of 255): mostly noise of the bake


def _squeeze(v, f, palette):
    kind, pattern = (np.array([p[q] for p in palette]) for q in ("kind", "pattern"))
    to = lambda x, s: (x + s // 2) // s * s
    w = v.astype(np.int64)
    u = w & 65535
    mat, sky, flood, lamp = u[:, 6] & 255, u[:, 6] >> 8, u[:, 7] & 255, u[:, 7] >> 8
    plain = (pattern[mat] == 0) & (kind[mat] != 1)
    for c in (4, 5):
        w[:, c] = np.where(plain, to(w[:, c], UV_STEP), w[:, c])
    window = kind[mat] == 1                                                                         # windows keep their number in the place of the lamps
    baked = np.stack([sky, flood, np.where(window, 0, lamp)], 1).astype(float)
    _, same = np.unique(np.column_stack([w[:, :6], mat, np.where(window, lamp, 0)]), axis=0, return_inverse=True)
    same = same.reshape(-1)
    low, high = np.full((same.max() + 1, 3), 255.0), np.zeros((same.max() + 1, 3))
    np.minimum.at(low, same, baked)
    np.maximum.at(high, same, baked)
    mean = np.stack([np.bincount(same, baked[:, c]) for c in range(3)], 1) / np.bincount(same)[:, None]
    baked = np.round(np.where((np.ptp(np.stack([low, high]), axis=0).max(1) <= NOISE)[same, None], mean[same], baked)).astype(np.int64)
    light = lambda x, s: np.minimum(to(x, s), 255)
    w[:, 6] = mat | light(baked[:, 0], LIGHT_STEP) << 8
    w[:, 7] = light(baked[:, 1], 2 * LIGHT_STEP) | np.where(window, lamp, light(baked[:, 2], 2 * LIGHT_STEP)) << 8
    o, inv = np.unique(np.where(w > 32767, w - 65536, w).astype(np.int16), axis=0, return_inverse=True)
    order = np.lexsort((o[:, 2], o[:, 0], o[:, 3], o[:, 1], o[:, 6].astype(np.uint16) & 255))
    back = np.empty(len(order), int)
    back[order] = np.arange(len(order))
    return o[order], _by_first(back[inv.reshape(-1)[f]])


def _by_first(f):
    """Triangles in the order of their smallest corner, which comes first; the direction round the triangle stays."""
    r = f.argmin(1)
    f = np.take_along_axis(f, np.stack([r, (r + 1) % 3, (r + 2) % 3], 1), 1)
    return f[np.lexsort((f[:, 2], f[:, 1], f[:, 0]))]


def _index(f, n):
    """Corner numbers of triangles [m, 3]. Below 65536 corners the delta filter of the container works on them too (the reader knows it from the vertices) and saves more than half."""
    return (f.astype(np.uint16), "delta") if n < 65536 else _kit.index_array(f, n)


def squeeze_file(path):
    """Writes a finished .bin (and its .json) again in the smaller form. -> bytes"""
    path = Path(path)
    meta, a = container.read(path)
    out = {}
    for i, lod in enumerate(meta["lods"]):
        v, f = _squeeze(a[f"v{i}"], a[f"i{i}"].reshape(-1, 3).astype(np.int64), meta["palette"])
        if len(f) != lod["triangles"]:
            raise ValueError(f"{path}: level {i} lost triangles")
        lod["vertices"] = len(v)
        out[f"v{i}"], out[f"i{i}"] = (v, "delta"), _index(f, len(v))
    for v, i in ("cv", "ci"), ("nv", "ni"):
        if v in a:
            out[v], out[i] = (a[v], "delta"), _index(_by_first(a[i].reshape(-1, 3).astype(np.int64)), len(a[v]))
    size, _ = container.write(path, meta, out)
    path.with_suffix(".json").write_text(json.dumps(meta, separators=(",", ":")))
    print(f"{path.name}: {size / 1024:.0f} KB after sorting")
    return size


def export(name, build, smallest=0.4, threads=1, **options):
    """kit.export, then the smaller form. smallest: size in metres of the smallest parts at level 1 (the kit has 0.25)."""
    _kit.MIN_SIZE = (_kit.MIN_SIZE[0], smallest, _kit.MIN_SIZE[2])
    path = _kit.export(name, build, threads=threads, **options)     # where export wrote it: fine_level.py writes into another folder
    squeeze_file(path)                                              # a step of its own, because mend_landmark.py takes squeeze_file away during the export


@contextlib.contextmanager
def coarse(k, size=0.45):
    """Inside the block level 1 leaves out everything smaller than `size` metres instead of 0.25: for the parts of a building that nobody can touch."""
    old = k.min
    if k.lod == 1:
        k.min = size
    try:
        yield
    finally:
        k.min = old


def box_poly(x0, z0, x1, z1):
    return Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])


def smooth(k, v, f):
    """Mesh whose corners are shared by all faces around them: small parts look slightly rounded and need half as many corners."""
    v, f = np.asarray(v, float), np.asarray(f, int)
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], c)
    k.mesh(v, f, n=n)


SOFT = 0.3                                    # reliefs up to this depth get normals that run round their edges


def relief(k, poly, d, y=0.0):
    """A shape in x, z that stands out from the wall by d metres: front and edges, no back. Wall frame."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly)):
        p = orient(p)
        v, f = _earcut(p)                                       # corners in the order of the rings
        m, sides, out, at = len(v), [], np.zeros((len(v), 2)), 0
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)[:-1, :2]
            for i in range(len(c)):
                j = (i + 1) % len(c)
                e = np.array([c[j][1] - c[i][1], c[i][0] - c[j][0]])
                if np.linalg.norm(e) < 1e-6:                    # the same point twice
                    continue
                e /= np.linalg.norm(e)
                out[at + i] += e
                out[at + j] += e
                sides.append((at + i, at + j))
            at += len(c)
        front, back = np.column_stack([v[:, 0], np.full(m, y - d), v[:, 1]]), np.column_stack([v[:, 0], np.full(m, y), v[:, 1]])
        if d > SOFT:
            k.mesh(front, f, uv=v)
            for i, j in sides:
                k.face([back[i], back[j], front[j], front[i]])
            continue
        used = sorted({i for q in sides for i in q})
        new = {i: m + r for r, i in enumerate(used)}
        tri = [*f.tolist(), *(t for i, j in sides for t in ([new[i], new[j], j], [new[i], j, i]))]
        n = np.concatenate([np.tile([0.0, -1.0, 0.0], (m, 1)), np.column_stack([out[used, 0], np.full(len(used), -0.2), out[used, 1]])]) if used else np.tile([0.0, -1.0, 0.0], (m, 1))
        k.mesh(np.concatenate([front, back[used]]) if used else front, tri, uv=np.concatenate([v, v[used] + out[used] * d]) if used else v, n=n)


def block(k, x0, x1, z0, z1, d, y=0.0):
    """Rectangular relief on a wall from x0 to x1 and z0 to z1, d metres thick: five faces."""
    if k.small(x1 - x0, z1 - z0, d) and k.small(max(x1 - x0, z1 - z0), min(x1 - x0, z1 - z0), 0):
        return
    if min(x1 - x0, z1 - z0) < k.min * 0.9 or k.lod and d < 0.1:
        return
    relief(k, box_poly(x0, z0, x1, z1), d, y)


def strip(k, w, x, z, h, d, shape=((0, 0), (0.55, 0.35), (1, 0.6), (1, 1))):
    """Short moulding on a wall from x - w/2 to x + w/2: the profile (out, up) in shares of d and h, with its two ends."""
    pr = [(o * d, z + u * h) for o, u in shape]
    if h < k.min * 0.6 or k.lod == 2:
        return
    a, b = x - w / 2, x + w / 2
    smooth(k, [q for o, u in pr for q in ([a, -o, u], [b, -o, u])], [t for i in range(0, 2 * len(pr) - 2, 2) for t in ([i, i + 1, i + 3], [i, i + 3, i + 2])])
    top = [(0, pr[-1][1])]
    k.face([[a, -pr[-1][0], pr[-1][1]], [b, -pr[-1][0], pr[-1][1]], [b, 0, pr[-1][1]], [a, 0, pr[-1][1]]])
    if k.lod == 0:
        ends = [(0, z)] * (pr[0][0] > 0) + pr + top
        if len(ends) > 2:
            k.face([[b, -o, u] for o, u in ends][::-1])
            k.face([[a, -o, u] for o, u in ends])


# ---- capitals and columns ----------------------------------------------------------------------------------------------------------------

def _leaf(k, w, h, out, base=0.0):
    """One acanthus leaf in front of y = 0: rises, bends outwards and curls over; its tip points down a little."""
    pts = [(w * 0.45, base, 0), (w * 0.48, base + out * 0.3, h * 0.66), (w * 0.14, base + out, h * 0.94)]
    v = [q for w_, o, z in pts for q in ([-w_, -o, z], [0, -o - w * 0.10, z], [w_, -o, z])]
    smooth(k, v, [t for i in range(0, 3 * len(pts) - 3, 3) for j in (i, i + 1) for t in ([j, j + 1, j + 4], [j, j + 4, j + 3])])


def capital(k, r, h, half=None):
    """Corinthian capital that stands on z = 0. r: radius of the shaft. half: half width of a flat pilaster (then only the front and the sides of a wall piece are made)."""
    if k.lod == 2:
        return
    ab = h * 0.13
    if half is None:
        k.lathe([(r * 1.0, 0), (r * 1.08, h * 0.03), (r * 0.98, h * 0.07), (r * 1.02, h * 0.55), (r * 1.32, h - ab)], 8, crease=50)
        k.box(2.7 * r, 2.7 * r, ab, z=h - ab, bottom=True)
        if k.lod == 0:
            for _ in k.ring(8, 0, 22.5):
                with k.at(0, -r * 0.95, h * 0.06):
                    _leaf(k, r * 0.72, h * 0.42, r * 0.36)
            for _ in k.ring(8, 0, 0):
                with k.at(0, -r * 0.95, h * 0.08):
                    _leaf(k, r * 0.66, h * 0.68, r * 0.46)
            for _ in k.ring(4, 0, 45):
                with k.at(0, -r * 1.42, h - ab - h * 0.2):
                    k.box(r * 0.24, r * 0.5, h * 0.2, bottom=True)
    else:
        w = half
        d = r
        k.box(2 * w, d, h * 0.9, 0, -d / 2, 0)
        block(k, -w * 1.28, w * 1.28, h - ab, h, d * 1.55)
        if k.lod == 0:
            n = max(2, round(2 * w / 0.46))
            for i in range(n):
                with k.at(-w + 2 * w * (i + 0.5) / n, -d, h * 0.02):
                    _leaf(k, 2 * w / n, h * 0.45, d * 0.55)
            for i in range(n + 1):
                with k.at(-w + 2 * w * i / n, -d, h * 0.06):
                    _leaf(k, 2 * w / n * 0.9, h * 0.72, d * 0.7)
            for s in (-1, 1):
                k.box(w * 0.22, d * 0.9, h * 0.2, s * w * 1.05, -d * 1.05, h * 0.67, bottom=True)


def column(k, h, r, x=0, y=0, z=0, cap=None, n=14, taper=0.86, base=True, bands=0):
    """Corinthian column with Attic base, swelling shaft and leaf capital; h is the whole height. bands: number of raised drums on the lower part."""
    with k.at(x, y, z):
        cap = cap or 2.3 * r
        if k.lod == 2:
            k.lathe([(r, 0), (r * taper, h)], 5)
            return
        b = r * 0.75 if base else 0
        if base:
            k.box(2.8 * r, 2.8 * r, b * 0.35)
            k.lathe([(1.36 * r, b * 0.35), (1.42 * r, b * 0.5), (1.3 * r, b * 0.62), (1.12 * r, b * 0.7), (1.24 * r, b * 0.84), (1.04 * r, b)], n, crease=60)
        t = np.linspace(0, 1, 4 if k.lod == 0 else 2)
        k.lathe([(r * (1 - (1 - taper) * q ** 1.6), b + (h - cap - b) * q) for q in t], n, crease=60)
        if bands and k.lod == 0:
            for i in range(bands):
                z0 = b + (h - cap - b) * (0.12 + 0.76 * i / max(1, bands - 0.5))
                k.lathe([(r * 0.98, z0), (r * 1.08, z0 + 0.03), (r * 1.08, z0 + 0.4), (r * 0.98, z0 + 0.43)], n, crease=30)
        with k.at(0, 0, h - cap):
            capital(k, r * taper, cap)


def pilaster(k, w, d, h, x=0, z=0, cap=None):
    """Flat pillar with base and leaf capital on a wall. Wall frame."""
    cap = cap or w * 1.15
    if k.lod == 2:
        return
    with k.at(x, 0, z):
        block(k, -w / 2, w / 2, 0, h - cap * 0.98, d)
        block(k, -w * 0.62, w * 0.62, 0, w * 0.22, d * 1.5)
        block(k, -w * 0.57, w * 0.57, w * 0.22, w * 0.4, d * 1.3)
        with k.at(0, 0, h - cap):
            capital(k, d, cap, half=w / 2)


# ---- railings and cornices ---------------------------------------------------------------------------------------------------------------

BALUSTER = {"near": ((0.6, 0.0), (1.0, 0.34), (0.42, 0.74), (0.66, 1.0)), "far": ((0.55, 0.0), (1.0, 0.36), (0.5, 1.0))}


def balusters(k, path, h=1.0, z=0.0, step=0.34, post=4.0, w=0.3, r=0.1, n=6, closed=False, posts=None, ends=True, simple=False, grade="near", lace=None):
    """Stone railing: plinth, turned balusters, handrail, pillars. simple: square bars for places that nobody comes near. grade: "near" (turned, 6 n triangles each) or "far" (4 n).
    lace: name of a material with the pattern "lattice" whose bars stand for the balusters, for railings high above the street (4 triangles between two pillars). posts: positions along each side instead of `post`."""
    P = [np.asarray(p, float) for p in path]
    if closed:
        P.append(P[0])
    if k.small(w * 2, h, 1e3):
        return
    for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
        with k.along(a, b, z) as L:
            if k.lod:
                k.box(L, w * 0.5, h, L / 2)
                continue
            lo, hi = h * 0.17, h * 0.85
            k.box(L, w, lo, L / 2); k.box(L, w * 1.12, h - hi, L / 2, 0, hi, bottom=True)
            at = posts if posts is not None else [L * j / max(1, round(L / post)) for j in range(max(1, round(L / post)) + 1)]
            pw = w * 1.35
            for p in at:
                if ends or 0.05 < p < L - 0.05:
                    k.box(pw, pw, h * 1.03, p)
            stops = sorted([0, *at, L])
            for p, q in zip(stops[:-1], stops[1:]):
                p, q = p + pw / 2, q - pw / 2
                if lace:
                    if q - p > 0.05:
                        uv = [[p, 0], [q, 0], [q, 0.01], [p, 0.01]]                     # level bars of the pattern stay outside
                        with k.use(lace):
                            k.face([[p, -r, lo], [q, -r, lo], [q, -r, hi], [p, -r, hi]], uv=uv)
                            k.face([[q, r, lo], [p, r, lo], [p, r, hi], [q, r, hi]], uv=[uv[i] for i in (1, 0, 3, 2)])
                    continue
                m = int((q - p) / step)
                for j in range(m):
                    x = p + (q - p) * (j + 0.5) / m
                    if simple:
                        s = r * 0.75
                        smooth(k, [[x - s, -s, lo], [x + s, -s, lo], [x + s, s, lo], [x - s, s, lo], [x - s, -s, hi], [x + s, -s, hi], [x + s, s, hi], [x - s, s, hi]],
                               [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
                    else:
                        k.lathe([(r * a_, lo + (hi - lo) * u) for a_, u in BALUSTER[grade]], n, x, 0, 0, crease=80)


def modillions(k, path, step=0.8, w=0.26, d=0.7, h=0.3, z=0.0, closed=False, inset=0.35):
    """Consoles under a cornice along a level path; the outside is right of the path."""
    if k.lod:
        return
    P = [np.asarray(p, float) for p in path]
    if closed:
        P.append(P[0])
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            m = max(1, round((L - 2 * inset) / step))
            for i in range(m + 1):
                x = inset + (L - 2 * inset) * i / m
                x0, x1 = x - w / 2, x + w / 2
                # side view of a console: deep at the top, thin at the wall's foot
                v = [[q, o, u] for o, u in ((0, 0), (-d, h * 0.45), (-d, h), (0, h)) for q in (x0, x1)]
                smooth(k, v, [[2, 3, 5], [2, 5, 4], [0, 1, 3], [0, 3, 2], [0, 2, 4], [0, 4, 6], [1, 7, 5], [1, 5, 3]])


def dentils(k, path, step=0.3, w=0.16, d=0.14, h=0.16, z=0.0, closed=False):
    """Row of teeth under a cornice: a front, two sides and the underside each."""
    if k.lod:
        return
    P = [np.asarray(p, float) for p in path]
    if closed:
        P.append(P[0])
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            m = max(1, int(L / step))
            for i in range(m):
                x = L * (i + 0.5) / m
                block(k, x - w / 2, x + w / 2, 0, h, d)


# ---- windows -----------------------------------------------------------------------------------------------------------------------------

def wall(k, w, h, openings=(), depth=0.25, x=0.0, z=0.0, glass="glass", door="door"):
    """k.wall for fronts with many round-headed windows: the reveals of arches are smooth and share their corners (half as many). Fills: window, door, blind."""
    poly = box_poly(x, z, x + w, z + h)
    ops = [(orient(p.intersection(poly)), fill) for p, fill in openings if p.intersects(poly) and not k.small(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1], 1e3)]
    for part in _parts(poly.difference(shapely.union_all([p for p, _ in ops])) if ops else poly):
        v, f = _earcut(part)
        k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)
    d = depth if depth >= k.min * 0.6 else 0.0
    for p, fill in ops:
        c = np.asarray(p.exterior.coords)[:-1, :2]
        m = len(c)
        if d and m == 4:
            for a, b in zip(c, np.roll(c, -1, 0)):
                k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], d, b[1]], [a[0], d, a[1]]])
        elif d:
            u = np.roll(c, -1, 0) - c
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(u, axis=1))[:-1]])
            inward = np.column_stack([-u[:, 1], u[:, 0]]) / np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]
            low = int(np.lexsort((c[:, 0], c[:, 1]))[0])                                  # the sill is a face of its own, the rest runs smoothly from jamb to jamb
            order = [(low + 1 + i) % m for i in range(m)]
            q = c[order]
            n = np.array([inward[order[0]] if i == 0 else inward[order[-2]] if i == m - 1 else inward[order[i]] + inward[order[i - 1]] for i in range(m)])
            v = np.concatenate([np.column_stack([q[:, 0], np.zeros(m), q[:, 1]]), np.column_stack([q[:, 0], np.full(m, d), q[:, 1]])])
            nn = np.column_stack([n[:, 0], np.zeros(m), n[:, 1]])
            uv = np.column_stack([np.tile(s[order], 2), np.repeat([0, d], m)])
            k.mesh(v, [t for i in range(m - 1) for t in ([i, i + 1, m + i + 1], [i, m + i + 1, m + i])], uv=uv, n=np.concatenate([nn, nn]))
            a, b = c[low], c[(low + 1) % m]
            k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], d, b[1]], [a[0], d, a[1]]])
        mat = {"window": glass, "door": door}.get(fill)
        with k.use(mat) if mat else contextlib.nullcontext():
            v, f = _earcut(p)
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), d), v[:, 1]]), f, uv=v - [p.bounds[0], p.bounds[1]], aux=k.rng.random() if fill == "window" else 0)


HIGH = 9.0                                    # window frames above this height (in the frame of the wall) are flat


def frame(k, op, w=0.2, d=0.1, mat=None):
    """Raised frame around an opening without a sill (cheaper than k.surround). Wall frame."""
    p = op[0]
    if k.lod and w < 0.5 or k.lod == 2:
        return
    x0, z0, x1, z1 = p.bounds
    ring = p.buffer(w, join_style="mitre").difference(p).intersection(shapely.box(x0 - 2 * w, z0, x1 + 2 * w, z1 + 2 * w))
    with k.use(mat) if mat else contextlib.nullcontext():
        if z0 > HIGH and w < 0.35:                              # high above the street: a flat band without edges
            for q in _parts(ring):
                v, f = _earcut(orient(q))
                k.mesh(np.column_stack([v[:, 0], np.full(len(v), -0.04), v[:, 1]]), f, uv=v, n=np.tile([0.0, -1.0, 0.0], (len(v), 1)))
        else:
            relief(k, ring, d)


def sill(k, x, z, w, d=0.22, h=0.14):
    if k.lod < 2:
        block(k, x - w / 2, x + w / 2, z - h, z, d)


def hood(k, x, z, w, kind="flat", d=0.4, h=0.24, rise=None, consoles=0.0):
    """Cornice over a window whose lower edge lies at z: flat, triangle or segment gable. consoles: height of the two brackets that carry it."""
    if k.lod == 2:
        return
    strip(k, w, x, z, h, d)
    if kind != "flat":
        rise = rise or w * 0.2
        zt = z + h
        if kind == "triangle":
            relief(k, [(x - w / 2, zt), (x + w / 2, zt), (x, zt + rise)], d * 0.35)
            if not k.lod:
                L = math.hypot(w / 2, rise)
                for s in (-1, 1):
                    a, b, t = (x + s * (w / 2 + 0.04), zt), (x, zt + rise), h * 0.62
                    p = [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + t), (a[0], a[1] + t * 0.7)]
                    relief(k, p if s < 0 else p[::-1], d)
        else:
            r = (w * w / 4 + rise * rise) / (2 * rise)
            a = math.asin(min(1, w / 2 / r))
            arc = lambda q, m=8: [(x + q * math.sin(t), zt + rise - r + q * math.cos(t)) for t in np.linspace(a, -a, m + 1)]
            relief(k, [(x - w / 2, zt), (x + w / 2, zt), *arc(r)], d * 0.35)
            if not k.lod:
                relief(k, Polygon([*arc(r + h * 0.6), *arc(r)[::-1]]).buffer(0), d)
    if consoles and not k.lod:
        for s in (-1, 1):
            cx = x + s * (w / 2 - 0.16)
            strip(k, 0.2, cx, z - consoles, consoles, d * 0.8, ((0.3, 0), (0.45, 0.3), (0.5, 0.55), (1, 0.85), (1, 1)))


def niche(k, x, z, w, h, mat=None, n=8):
    """Half round niche with a shell head behind a wall whose opening (arched, "open") has the same measures. Wall frame."""
    r = w / 2
    if k.lod == 2:
        return
    m = k.seg(n, 4)
    with k.use(mat) if mat else k.at():
        t = np.linspace(0, math.pi, m + 1)
        zs = z + h - r
        for a, b in zip(t[:-1], t[1:]):
            p, q = (x + r * math.cos(a), r * math.sin(a)), (x + r * math.cos(b), r * math.sin(b))
            k.face([[*q, z], [*p, z], [*p, zs], [*q, zs]])
            rows = 3 if k.lod == 0 else 2
            for i in range(rows):
                e0, e1 = math.pi / 2 * i / rows, math.pi / 2 * (i + 1) / rows
                c = lambda ang, e: [x + r * math.cos(e) * math.cos(ang), r * math.cos(e) * math.sin(ang), zs + r * math.sin(e)]
                pts = [c(b, e0), c(a, e0), c(a, e1), c(b, e1)]
                k.face(pts if i < rows - 1 else pts[:3])
        k.flat([(x + r * math.cos(a), r * math.sin(a)) for a in t], z)


def vault(k, x0, x1, y0, y1, z, rise=None, n=10, ends=False):
    """Barrel vault seen from below: axis along y, springing at height z on x0 and x1."""
    r = (x1 - x0) / 2
    rise = rise or r
    t = np.linspace(0, math.pi, k.seg(n, 4) + 1)
    p = [((x0 + x1) / 2 + r * math.cos(a), z + rise * math.sin(a)) for a in t]
    nrm = [(-math.cos(a) * rise, -math.sin(a) * r) for a in t]
    v, nn, uv, run = [], [], [], 0.0
    for i, ((x, h), (nx, nz)) in enumerate(zip(p, nrm)):
        if i:
            run += math.dist(p[i], p[i - 1])
        L = math.hypot(nx, nz)
        v += [[x, y0, h], [x, y1, h]]; nn += [[nx / L, 0, nz / L]] * 2; uv += [[run, y0], [run, y1]]
    f = [t_ for i in range(len(p) - 1) for t_ in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]
    v = np.array(v, float)
    a, b, c = v[f[0][0]], v[f[0][1]], v[f[0][2]]
    if np.dot(np.cross(b - a, c - a), nn[0]) < 0:
        f = [q[::-1] for q in f]
    k.mesh(v, f, uv, nn)


def groin(k, x0, x1, y0, y1, z, rise, n=6):
    """Cross vault seen from below, open to all four sides: two barrels of the same height that cut each other."""
    n = k.seg(n, 4)
    n += n % 2
    t = np.linspace(0, math.pi, n + 1)
    X, Y = (x0 + x1) / 2 - (x1 - x0) / 2 * np.cos(t), (y0 + y1) / 2 - (y1 - y0) / 2 * np.cos(t)
    h = np.sin(t) * rise
    P = lambda i, j: [X[i], Y[j], z + max(h[i], h[j])]
    for i in range(n):
        for j in range(n):
            q = [P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)]                                                # seen from below
            if (i < n / 2) == (j < n / 2):                                                                          # the edge follows the groin
                k.face([q[0], q[1], q[2]]); k.face([q[0], q[2], q[3]])
            else:
                k.face([q[0], q[1], q[3]]); k.face([q[1], q[2], q[3]])


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------

def _rect(r):
    x0, y0, x1, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def mansard(k, foot, head, z0, z1, rows=6, bulge=1.0, top=False, ribs=None, rib_w=0.35, rib_mat=None):
    """Roof with four convex slopes between two rectangles (x0, y0, x1, y1). bulge: 1 a quarter ellipse, 0 straight. ribs: raised bands on the four hips."""
    rows = {0: rows, 1: max(2, rows // 2), 2: 2 if bulge else 1}[k.lod]
    lv = []
    for i in range(rows + 1):
        t = i / rows
        a = t * math.pi / 2
        s, h = (1 - bulge) * t + bulge * (1 - math.cos(a)), (1 - bulge) * t + bulge * math.sin(a)
        lv.append(([f + (g - f) * s for f, g in zip(foot, head)], z0 + (z1 - z0) * h))
    for (ra, za), (rb, zb) in zip(lv[:-1], lv[1:]):
        A, B = _rect(ra), _rect(rb)
        for i in range(4):
            j = (i + 1) % 4
            q = [[*A[i], za], [*A[j], za], [*B[j], zb], [*B[i], zb]]
            q = [p for m, p in enumerate(q) if m == 0 or math.dist(p, q[m - 1]) > 1e-3]
            if len(q) >= 3 and math.dist(q[0], q[-1]) > 1e-3:
                k.face(q)
    if top:
        k.flat(_rect(head), z1)
    if ribs and not k.small(rib_w, rib_w, 5):
        with k.use(rib_mat) if rib_mat else k.at():
            for i in range(4):
                k.tube([[*_rect(r)[i], z] for r, z in lv], rib_w / 2, 5 if k.lod == 0 else 4, caps=False)


def crest(k, path, h=0.9, z=0.0, closed=True, step=1.05, rings=True):
    """Cast metal roof railing: two rails with a row of oval rings between them (or plain posts); far away a low wall."""
    P = [np.asarray(p, float) for p in path] + ([np.asarray(path[0], float)] if closed else [])
    lo, hi = h * 0.22, h * 0.82
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            if k.lod:
                k.box(L, 0.14, h, L / 2)
                continue
            k.box(L, 0.24, lo, L / 2); k.box(L, 0.24, h - hi, L / 2, 0, hi, bottom=True)
            m = max(1, round(L / (step * (1.45 if rings else 1))))
            w = L / m
            if rings:                                                   # one long plate with six-sided holes, seen from both sides
                pl = box_poly(0, lo, L, hi)
                holes = [Polygon([(w * (i + 0.5) + w * 0.4 * math.cos(t), (lo + hi) / 2 + (hi - lo) * 0.46 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)]) for i in range(m)]
                for q in _parts(pl.difference(shapely.union_all(holes))):
                    v, f = _earcut(orient(q))
                    k.mesh(np.column_stack([v[:, 0], np.full(len(v), -0.05), v[:, 1]]), f, uv=v)
                    k.mesh(np.column_stack([v[:, 0], np.full(len(v), 0.05), v[:, 1]]), f[:, ::-1], uv=v)
            else:
                for i in range(m):
                    k.box(w * 0.5, 0.08, hi - lo, w * (i + 0.5), 0, lo, top=False)
            for x in np.linspace(0, L, max(2, round(L / 5) + 1)):
                k.box(0.34, 0.34, h * 1.08, x)


def urn(k, h=1.9, x=0, y=0, z=0, n=5):
    """Vase-like finial on a square foot."""
    if k.small(h * 0.4, h * 0.4, h) and k.lod == 2:
        return
    with k.at(x, y, z):
        k.box(h * 0.36, h * 0.36, h * 0.16)
        shape = ((0.15, 0.16), (0.06, 0.34), (0.18, 0.55), (0.06, 0.8), (0.0, 1.0)) if k.lod == 0 else ((0.12, 0.16), (0.16, 0.55), (0.0, 1.0))
        k.lathe([(h * p, h * q) for p, q in shape], n if k.lod == 0 else 4, crease=50)


def obelisk(k, h=2.6, x=0, y=0, z=0):
    with k.at(x, y, z):
        a = h * 0.13
        if k.lod < 2:
            k.box(a * 2.5, a * 2.5, h * 0.12, bottom=True); k.box(a * 1.8, a * 1.8, h * 0.2, z=h * 0.12); k.box(a * 2.2, a * 2.2, h * 0.04, z=h * 0.32, bottom=True)
        sq = lambda s: [(-s, -s), (s, -s), (s, s), (-s, s)]
        k.frustum(sq(a * 0.8), h * 0.58, 0.6, z=h * 0.36, top=False)
        k.pyramid(sq(a * 0.48), h * 0.06, z=h * 0.94)


def spike(k, h, x=0, y=0, z=0, r=0.12):
    """Metal point on a roof: ball, disc, needle."""
    if k.lod == 2:
        return
    if k.lod == 1:
        k.lathe([(r * 1.5, 0), (r * 0.5, h * 0.35), (0, h)], 4, x, y, z, crease=50)
        return
    k.lathe([(r * 1.6, 0), (r * 0.8, h * 0.08), (r * 1.7, h * 0.16), (r * 0.7, h * 0.24), (r * 1.2, h * 0.3), (r * 0.35, h * 0.38), (r * 0.16, h * 0.9), (0, h)], 6, x, y, z, crease=50)


# ---- street lamps that belong to a building -----------------------------------------------------------------------------------------------

def candelabrum(k, h=4.2, arms=3, iron="iron", light="lantern", x=0, y=0, z=0, power=9.0, top=True):
    """Cast iron post with lantern(s) on curved arms round a middle one."""
    if k.lod == 2:
        return
    with k.at(x, y, z):
        s = h / 4.2
        with k.use(iron):
            k.lathe([(0.34 * s, 0), (0.2 * s, 0.3 * s), (0.12 * s, 0.55 * s), (0.17 * s, 0.75 * s), (0.08 * s, 0.95 * s), (0.12 * s, 1.35 * s), (0.065 * s, 1.5 * s), (0.06 * s, 2.5 * s), (0.12 * s, 2.62 * s), (0.04 * s, 3.2 * s)], 6, crease=50)
            if k.lod == 0:
                for _ in k.ring(3, 0, 30):
                    k.box(0.16 * s, 0.34 * s, 0.24 * s, 0, -0.32 * s, 0)
        def lantern(q):
            with k.nocollide():
                with k.use(light):
                    k.lathe([(0.1 * q, 0), (0.19 * q, 0.42 * q)], 6, crease=5)
                with k.use(iron):
                    k.lathe([(0.02 * q, -0.14 * q), (0.11 * q, 0)], 6, crease=5)
                    k.lathe([(0.21 * q, 0.42 * q), (0.1 * q, 0.58 * q), (0, 0.78 * q)], 6, crease=5)
        if top:
            with k.at(0, 0, 3.3 * s):
                lantern(s)
        for _ in k.ring(arms, 0, 30):
            if k.lod == 0:
                with k.use(iron), k.nocollide():
                    k.tube([(0, -0.05, 2.45 * s), (0, -0.3 * s, 2.3 * s), (0, -0.56 * s, 2.4 * s), (0, -0.62 * s, 2.72 * s)], 0.035 * s, 5, caps=False)
                    k.tube([(0, -0.05, 2.85 * s), (0, -0.28 * s, 2.86 * s), (0, -0.4 * s, 2.6 * s), (0, -0.25 * s, 2.5 * s)], 0.025 * s, 4, caps=False)
            with k.at(0, -0.62 * s, 2.85 * s):
                lantern(s)
        if power:
            k.lamp(0, 0, 3.4 * s, power)


def lantern_hanging(k, x, y, z, drop=1.4, s=0.8, iron="iron", light="lantern", power=5.0):
    """Lantern on a chain below the point (x, y, z)."""
    if k.lod == 2:
        return
    with k.nocollide(), k.at(x, y, z - drop):
        with k.use(iron):
            k.box(0.03, 0.03, drop - 0.2 * s, 0, 0, 0.2 * s)
            k.lathe([(0, 0), (0.24 * s, 0), (0.1 * s, 0.18 * s), (0, 0.24 * s)], 6, crease=5)
        with k.use(light):
            k.lathe([(0, -0.55 * s), (0.12 * s, -0.55 * s), (0.2 * s, 0)], 6, crease=5)
    if power:
        k.lamp(x, y, z - drop - 0.6 * s, power)


# ---- windows with everything --------------------------------------------------------------------------------------------------------------

def dressed(k, op, trim="trim", w=0.2, d=0.09, top=None, top_w=None, top_d=0.4, top_h=0.24, rise=None, gap=0.12, consoles=0.0, sill_d=0.22, sill_h=0.14):
    """Frame, sill and hood of one opening. top: None, "flat", "triangle" or "segment"."""
    if k.lod == 2:
        return
    x0, z0, x1, z1 = op[0].bounds
    cx = (x0 + x1) / 2
    with k.use(trim):
        frame(k, op, w, d)
        if sill_d:
            sill(k, cx, z0, x1 - x0 + 2 * w + 0.14, sill_d, sill_h)
        if top:
            hood(k, cx, z1 + w + gap, top_w or x1 - x0 + 2 * w + 0.4, top, top_d, top_h, rise, consoles)


# ---- blocks of houses --------------------------------------------------------------------------------------------------------------------

def inset(ring, d):
    """Closed ring (counter-clockwise, without the repeated end) moved inwards by d with mitred corners; the number of corners stays the same."""
    p = np.asarray(ring, float)
    out = []
    for a, b, c in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0)):
        u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        n, m = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        s = 1 + n @ m
        out.append(b + (n + m) / s * d if s > 0.35 else b + (n + m) / 0.35 * d)
    return [tuple(q) for q in out]


def skirt(k, low, z0, high, z1):
    """Sloping faces between two rings with the same number of corners."""
    for i in range(len(low)):
        j = (i + 1) % len(low)
        q = [[*low[i], z0], [*low[j], z0], [*high[j], z1], [*high[i], z1]]
        if math.dist(q[2], q[3]) > 0.02:
            k.face(q[:3]); k.face([q[0], q[2], q[3]])
        else:
            k.face(q[:3])


def towards(x, y, tx=0.0, ty=0.0):
    """Yaw of a frame at (x, y) whose front (-y) looks at the point (tx, ty)."""
    return math.degrees(math.atan2(tx - x, y - ty))


def monument(k, x, y, yaw=0.0, h=2.7, base=3.0, stone="statue_stone", bronze="bronze", z=0.0, pose="standing"):
    """Bronze figure on a stepped pedestal."""
    with k.at(x, y, z, yaw=yaw):
        with k.use(stone):
            k.box(3.0, 3.0, 0.75, z=-0.45)
            k.box(2.3, 2.3, 0.35, z=0.3)
            k.frustum([(-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)], base - 1.0, 0.86, z=0.65, top=False)
            k.box(1.8, 1.8, 0.3, z=base - 0.35, bottom=True)
        with k.use(bronze):
            if k.lod < 2:
                k.box(1.1, 1.1, 0.12, z=base - 0.05)
                k.statue(h, pose, 0, 0, base + 0.07, res=0.07, tris=600)
            else:
                k.box(0.8, 0.6, h, z=base)


def sheet(k, pts, gap=0.012):
    """A thin sheet with two faces, a little apart, so that each side shows its own face."""
    p = np.asarray(pts, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n = n / np.linalg.norm(n) * gap
    k.face((p + n).tolist()); k.face((p - n)[::-1].tolist())


# ---- letters -----------------------------------------------------------------------------------------------------------------------------

def letters(text, height, font="DejaVu Sans", weight="bold", gap=0.19):
    """Outlines of a word as a list of shapely shapes in x, z: capital letters are `height` high, the word is centred on x = 0 and stands on z = 0.
    gap: distance between the letters as a share of the height."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.path import Path
    from matplotlib.textpath import TextPath
    fp = FontProperties(family=font, weight=weight)
    unit = TextPath((0, 0), "H", size=100, prop=fp).get_extents().height
    out, x = [], 0.0
    for c in text:
        if c == " ":
            x += 0.5 * unit
            continue
        t = TextPath((0, 0), c, size=100, prop=fp)
        g = None
        for p in Path(t.vertices, t.codes).to_polygons(closed_only=True):
            q = Polygon(p).buffer(0)
            g = q if g is None else g.symmetric_difference(q)
        x0, _, x1, _ = g.bounds
        out.append(shapely.affinity.translate(g, x - x0, 0))
        x += x1 - x0 + gap * unit
    s = height / unit
    return [shapely.affinity.scale(shapely.affinity.translate(g, -(x - gap * unit) / 2, 0), s, s, origin=(0, 0)).simplify(height * 0.012) for g in out]
