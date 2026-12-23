"""Parts that the landmarks of Gellert Hill share (group 5): curved walls, lofted domes, letters, railings, rock.

All of it is built from the primitives of kit.kit; see docs/LANDMARK_KIT.md for the frame and the levels of detail.
"""
import contextlib
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import kit  # noqa: E402
from kit.kit import _earcut  # noqa: E402


# ---- weight ---------------------------------------------------------------------------------------------------------------------------
GRAIN = 6.0                                                        # up to this height above z = 0 plain surfaces keep the fine grain of the shader
LIGHT_STEP = 8 / 255                                               # the baked light is stored in 32 steps
_kit_pack, _kit_collision, _kit_index = kit.pack, kit.collision, kit.index_array


def save_weight(shortest=2.5, always=20.0, tolerance=0.25, rounds=2):
    """Makes the files of this group smaller; to be called before export(). It changes the kit in this process only:
    1. Coarser limits for the splitting of faces while the light is baked. With those of the kit (level 0: 1 m, 9 m, 0.09, 5) the reveals of the many small
       windows and the steps were split again and again: 28 500 triangles of the Citadella became 94 200.
    2. Level 1 leaves out what is smaller than 0.35 m (one and a half pixels at its nearest distance, 220 m).
    3. Light in 32 steps, an order of triangles in which gzip finds more repetition, and the delta filter for the corner numbers (_pack, _index)."""
    kit.REFINE[0] = (shortest, always, tolerance, rounds)
    kit.REFINE[1] = (10.0, 60.0, 0.3, 1)
    kit.MIN_SIZE[1] = 0.35
    kit.pack = _pack
    kit.index_array = _index
    kit.collision = lambda k, unit: _in_patches(*_kit_collision(k, unit))


def _index(f, n):
    """Kit.index_array with the delta filter, which the reader of the game (web/src/core/container.js) undoes for every 16-bit array: half the bytes.
    Small meshes stay a flat list, because pack_landmarks.py reads level 2 (never more than 4000 triangles) as one."""
    return (f.astype(np.uint16), "delta") if n < 65536 and len(f) > 4000 else _kit_index(f, n)


def _patches(f, count):
    """Number of the connected patch in which each of the `count` corners lies."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    return connected_components(coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), (count, count)), directed=False)[1]


def _in_patches(u, f, *keys):
    """The same triangles, one connected patch after the other (sorted by the values `keys` of their first corners, the last one counts most), corners in the
    order of their first use."""
    part = _patches(f, len(u))
    _, first = np.unique(part, return_index=True)
    head = first[part[f[:, 0]]]
    f = f[np.lexsort((np.arange(len(f)), head, *(q[head] for q in keys)))]
    f = f[np.arange(len(f))[:, None], (f.argmin(1)[:, None] + np.arange(3)) % 3]
    used, first, inv = np.unique(f.reshape(-1), return_index=True, return_inverse=True)
    rank = np.empty(len(used), int)
    rank[np.argsort(first)] = np.arange(len(used))
    out = np.empty((len(used), u.shape[1]), u.dtype)
    out[rank] = u[used]
    return out, rank[inv.reshape(-1)].reshape(-1, 3)


def _pack(model, palette, unit, light):
    """Kit.pack with the same result to the eye and about a fifth fewer bytes. In plain materials the place on the surface (uv) only moves the noise of the shader:
    small ornament that nobody can come near gets one value for the whole piece, so that its corners can be shared; larger faces get steps of 8 cm."""
    v, n, uv, aux, f, m, s = model
    lost = ~(np.linalg.norm(n, axis=1) > 1e-6)                        # thin tips of k.blobs() can end without a normal: take that of their triangle
    if lost.any():
        t = f[lost[f].any(1)]
        w = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        fresh = np.zeros_like(n)
        for i in range(3):
            np.add.at(fresh, t[:, i], w)
        size = np.linalg.norm(fresh, axis=1)
        n = np.where(lost[:, None], np.where(size[:, None] > 1e-12, fresh / np.maximum(size, 1e-12)[:, None], [0, 0, 1]), n)
    c = np.sqrt(np.clip(light[:, 1:] / 4, 0, 1))
    light = np.column_stack([np.round(light[:, 0] / LIGHT_STEP) * LIGHT_STEP, 4 * (np.round(c / LIGHT_STEP) * LIGHT_STEP) ** 2])
    part = _patches(f, len(v))
    count = part.max() + 1
    lo, hi = np.full((count, 3), 1e9), np.full((count, 3), -1e9)
    np.minimum.at(lo, part, v)
    np.maximum.at(hi, part, v)
    mat = np.zeros(len(v), int)
    mat[f.reshape(-1)] = np.repeat(m, 3)
    plain = np.array([q["kind"] == 0 and q["pattern"] == 0 for q in palette])[mat]
    small = (((hi - lo).max(1) < 3) & (lo[:, 2] > GRAIN))[part]
    mid = ((lo + hi) / 2)[part]
    uv = np.where((plain & small)[:, None], np.round(np.column_stack([mid[:, 0] + mid[:, 1], mid[:, 2]])), np.where(plain[:, None], np.round(uv / 0.08) * 0.08, uv))
    u, f = _kit_pack((v, n, uv, aux, f, m, s), palette, unit, light)
    return _in_patches(u, f, u[:, 1], u[:, 0], u[:, 2], u[:, 3], u[:, 6] & 255)


def arched(x, z, w, h, fill="window", n=6):
    """The round-headed opening of the kit with fewer corners: every corner costs ten triangles (wall, reveal, pane, frame)."""
    return kit.arched(x, z, w, h, fill, n)


def segmental(x, z, w, h, rise=None, fill="window", n=3):
    """The opening with a flat curved head of the kit with fewer corners."""
    return kit.segmental(x, z, w, h, rise, fill, n)


def wall(k, w, h, openings=(), depth=0.25, x=0, z=0, outline=None, glass="glass", door="door", uv_offset=0, far=False, **near):
    """Kit.wall for the nearest level. Farther away, or with far=True for courtyards that nobody can enter, the panes lie on a closed wall instead of in it:
    two to five triangles for a window instead of thirty, and from 200 m nobody sees how deep a window lies. Passages (fill "open") stay open at level 1."""
    if k.lod == 0 and not far:
        return k.wall(w, h, openings, depth, x, z, outline, glass, door=door, uv_offset=uv_offset, **near)
    poly = outline if outline is not None else shapely.box(x, z, x + w, z + h)
    passages = [(p.simplify(0.16), fill) for p, fill in openings if fill == "open" and k.lod < 2]
    if passages:
        k.wall(w, h, passages, depth, x, z, poly, uv_offset=uv_offset, back=near.get("back"), reveal=near.get("reveal"))
    else:
        for part in pieces(poly):
            v, f = _earcut(part)
            k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v + [uv_offset, 0])
    for p, fill in openings:
        x0, z0, x1, z1 = p.bounds
        if fill == "blind" or passages and fill == "open" or k.lod == 2 and x1 - x0 <= 1.0:
            continue
        with k.use(door if fill == "door" else glass):
            for part in pieces(p.simplify(0.16) if k.lod < 2 else p.envelope):
                v, f = _earcut(part)
                k.mesh(np.column_stack([v[:, 0], np.full(len(v), -0.06), v[:, 1]]), f, uv=v - [x0, z0], aux=k.rng.random())


LOW, HIGH = 4.5, 11.5


def frame(k, opening, w=0.18, d=0.08, sill=True):
    """Raised frame around an opening like Kit.surround. Its narrow inner faces are drawn only for windows that begin less than LOW metres above z = 0,
    the outer ones up to HIGH metres; farther up, where nobody comes near, the front is enough."""
    p = opening[0] if isinstance(opening, tuple) else opening
    x0, z0, x1, z1 = p.bounds
    if k.small(w, d, z1 - z0):
        return
    outer = p.buffer(w, join_style="mitre").intersection(shapely.box(x0 - 2 * w, z0, x1 + 2 * w, z1 + 2 * w))
    for q in pieces(outer.difference(p)):
        v, f = _earcut(q)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)
    if k.lod:                                                         # from afar the front is enough
        return
    if z0 < HIGH:
        c = np.asarray(shapely.geometry.polygon.orient(outer).exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if a[1] > z0 + 1e-6 or b[1] > z0 + 1e-6:                 # not along the foot
                k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -d, b[1]), (a[0], -d, a[1])])
    if z0 < LOW:
        c = np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[::-1]
        for a, b in zip(c[:-1], c[1:]):
            if a[1] > z0 + 1e-6 or b[1] > z0 + 1e-6:
                k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -d, b[1]), (a[0], -d, a[1])])
    if sill:
        ledge(k, x1 - x0 + 2 * w + 0.16, d * 1.8, w * 0.8, (x0 + x1) / 2, z0 - w * 0.8)


def ledge(k, w, d, h, x, z):
    """Slab on a wall that looks towards -y: front, top, underside (a box would also have ends and a hidden back)."""
    a, b = x - w / 2, x + w / 2
    k.face([(a, -d, z), (b, -d, z), (b, -d, z + h), (a, -d, z + h)]); k.face([(a, -d, z + h), (b, -d, z + h), (b, 0, z + h), (a, 0, z + h)]); k.face([(a, 0, z), (b, 0, z), (b, -d, z), (a, -d, z)])


def balustrade(k, path, h=1.0, z=0.0, step=0.42, post=4.0, w=0.28):
    """Stone railing along a level path like Kit.balustrade, with balusters of 20 instead of 36 triangles."""
    if k.lod:
        return k.balustrade(path, h, z, step, post, w)
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L:
            k.box(L, w, h * 0.16, L / 2); k.box(L, w, h * 0.14, L / 2, 0, h * 0.86, bottom=True)
            m = max(1, round(L / post))
            for i in range(m + 1):
                k.box(w * 1.2, w * 1.2, h * 1.04, L * i / m)
            n, r = max(1, int(L / step)), min(step * 0.3, 0.11)
            with k.nocollide():                                       # base and handrail stop the skater
                for i in range(n):
                    k.lathe([(r * 0.65, h * 0.16), (r, h * 0.38), (r * 0.55, h * 0.86)], 5, L * (i + 0.5) / n, 0, 0, crease=80)


def round_wall(k, radius, x, y, start, cuts, z0, z1, holes=(), **how):
    """Wall around a cylinder, made of flat strips between the places `cuts` (metres along the wall, counter-clockwise, first and last = its ends).
    Every opening must lie in one strip. The same as bent() with a wall in it, but the triangles between far windows are not cut at every fold:
    the bastion of the Citadella needs 1 500 instead of 11 000. The normals follow the round wall."""
    place = lambda s: (x + radius * math.cos(math.radians(start) + s / radius), y + radius * math.sin(math.radians(start) + s / radius))
    centre = (k.M @ [x, y, 0, 1])[:2]
    done = 0
    for a, b in zip(cuts[:-1], cuts[1:]):
        first = len(k.v)
        with k.along(place(a), place(b)) as L:
            mine = [(shapely.affinity.translate(p, L / 2 - (a + b) / 2, 0), fill) for p, fill in holes if a < p.centroid.x < b]
            wall(k, L, z1 - z0, mine, z=z0, uv_offset=a, **how)
            out = -k.M[:2, 1]                                         # the strip looks this way
        done += len(mine)
        for i in range(first, len(k.v)):
            d = k.v[i][:, :2] - centre
            r = np.linalg.norm(d, axis=1)
            front = (r > radius * math.cos((b - a) / 2 / radius) - 0.01) & (r < radius + 0.01) & (k.n[i][:, :2] @ out > 0.99)
            k.n[i][front] = np.column_stack([d / r[:, None], np.zeros(len(d))])[front]
    assert done == len(holes), f"round_wall: {len(holes) - done} openings lie on a fold"


# ---- areas from the map: also with several parts --------------------------------------------------------------------------------------
def pieces(g):
    """The polygons of a shapely geometry (the kit takes only single polygons)."""
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-3]


def floor(k, g, z):
    for p in pieces(g):
        k.flat(p, z)


def block(k, g, z0, z1, top=True):
    for p in pieces(g):
        k.prism(p, z0, z1, top=top)


# ---- surfaces -------------------------------------------------------------------------------------------------------------------------
def smooth_normals(v, f, crease=None):
    """Normals per corner of a mesh whose faces share corners."""
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, f[:, i], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def grid_mesh(k, g, closed_u=False, flip=False, uv=None):
    """Smooth surface through a grid of points g [rows, columns, 3]. The outside is to the left when u runs to the right and rows go up
    (counter-clockwise faces from outside); flip turns it around. closed_u: the last column joins the first."""
    g = np.asarray(g, float)
    if closed_u:
        g = np.concatenate([g, g[:, :1]], 1)
    m, n = g.shape[:2]
    v = g.reshape(-1, 3)
    i = np.arange(m * n).reshape(m, n)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    f = np.concatenate([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
    if flip:
        f = f[:, ::-1]
    nn = smooth_normals(v, f)
    if closed_u:                                                   # both ends of a closed ring have the same normal
        q = nn.reshape(m, n, 3)
        s = q[:, 0] + q[:, -1]
        s /= np.maximum(np.linalg.norm(s, axis=1), 1e-12)[:, None]
        q[:, 0] = q[:, -1] = s
    if uv is None:
        du = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(g, axis=1), axis=2), 1)], 1)
        dv = np.concatenate([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2), 0)], 0)
        uv = np.stack([np.broadcast_to(du.max(0), (m, n)), np.broadcast_to(dv.max(1)[:, None], (m, n))], -1)
    k.mesh(v, f, np.asarray(uv).reshape(-1, 2), nn)


def ring_shape(n, r, square=0.0, lobes=0, depth=0.0, phase=0.0):
    """Closed line around the origin: circle (square=0) to rounded square (square=1, r = half width), with lobes like a pumpkin."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    e = 2 + 8 * square
    q = 1 / (np.abs(np.cos(a)) ** e + np.abs(np.sin(a)) ** e) ** (1 / e)
    q = q * (1 - depth * np.abs(np.sin(lobes * a / 2)) ** 6 if lobes else 1)
    return np.column_stack([np.cos(a), np.sin(a)]) * (q * r)[:, None]


def loft(k, rings, x=0.0, y=0.0):
    """Closed rings [(ring [n, 2], z), ...] from bottom to top joined by a smooth skin."""
    g = np.stack([np.column_stack([r + [x, y], np.full(len(r), z)]) for r, z in rings])
    grid_mesh(k, g, closed_u=True)


@contextlib.contextmanager
def bent(k, radius, x=0.0, y=0.0, start=0.0, step=0.7, cuts=None):
    """What is drawn in here as a flat wall (x along the wall, -y outside, z up) is wrapped around a cylinder that stands at (x, y).
    start: direction in degrees (0 = +x, 90 = +y) in which the point x = 0 of the wall lies; x grows counter-clockwise.
    The wall is folded every `step` metres, or at the places `cuts` (then the pieces between, windows for example, stay flat and whole).
    Give long mouldings a point at every fold: a face that crosses n folds falls into about n * n / 2 slivers. For walls with windows see round_wall()."""
    first, frame = len(k.v), k.M
    k.M = np.eye(4)
    yield
    k.M = frame
    step = step * (1, 1.8, 3.2)[k.lod]
    parts = [(k.v[i], k.n[i], k.uv[i], k.aux[i], k.f[i], k.m[i], k.solid[i]) for i in range(first, len(k.v))]
    for q in (k.v, k.n, k.uv, k.aux, k.f, k.m, k.solid):
        del q[first:]
    if not parts:
        return
    k.count = sum(len(v) for v in k.v)
    v, n, uv, aux = (np.concatenate([p[i] for p in parts]) for i in range(4))
    f = np.concatenate([p[4] for p in parts]) - k.count
    m, s = np.concatenate([p[5] for p in parts]), np.concatenate([p[6] for p in parts])
    lo, hi = v[:, 0].min(), v[:, 0].max()
    for c in np.arange(math.ceil(lo / step) * step, hi, step) if cuts is None else cuts:
        v, n, uv, aux, f, m, s = _cut(v, n, uv, aux, f, m, s, c)
    a = math.radians(start) + v[:, 0] / radius
    r = radius - v[:, 1]
    ca, sa = np.cos(a), np.sin(a)
    w = np.column_stack([x + r * ca, y + r * sa, v[:, 2]])
    # the wall's x axis points along (-sin, cos), its -y axis along (cos, sin)
    nn = np.column_stack([-n[:, 0] * sa - n[:, 1] * ca, n[:, 0] * ca - n[:, 1] * sa, n[:, 2]])
    R = frame[:3, :3]
    if np.linalg.det(R) < 0:
        f = f[:, ::-1]
    nn = nn @ np.linalg.inv(R)
    k.v.append(w @ R.T + frame[:3, 3]); k.n.append(nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]); k.uv.append(uv); k.aux.append(aux)
    k.f.append(f + k.count); k.m.append(m); k.solid.append(s)
    k.count += len(w)


def _cut(v, n, uv, aux, f, m, s, c, eps=1e-4):
    """Cuts all triangles at the plane x = c."""
    side = np.where(v[:, 0] > c + eps, 1, np.where(v[:, 0] < c - eps, -1, 0))[f]
    hit = (side.min(1) < 0) & (side.max(1) > 0)
    if not hit.any():
        return v, n, uv, aux, f, m, s
    nv, nn, nu, na, nf, nm, ns = [], [], [], [], [], [], []
    count = len(v)

    def between(i, j):
        nonlocal count
        t = (c - v[i, 0]) / (v[j, 0] - v[i, 0])
        nv.append(v[i] + (v[j] - v[i]) * t); nn.append(n[i] + (n[j] - n[i]) * t); nu.append(uv[i] + (uv[j] - uv[i]) * t); na.append(aux[i])
        count += 1
        return count - 1
    for t in np.flatnonzero(hit):
        low, high = [], []
        for q in range(3):
            i, j, si, sj = f[t, q], f[t, (q + 1) % 3], side[t, q], side[t, (q + 1) % 3]
            if si <= 0:
                low.append(i)
            if si >= 0:
                high.append(i)
            if si * sj < 0:
                e = between(i, j)
                low.append(e); high.append(e)
        for p in (low, high):
            for q in range(1, len(p) - 1):
                nf.append([p[0], p[q], p[q + 1]]); nm.append(m[t]); ns.append(s[t])
    keep = ~hit
    return (np.concatenate([v, nv]), np.concatenate([n, nn]), np.concatenate([uv, nu]), np.concatenate([aux, na]), np.concatenate([f[keep], nf]).astype(int),
            np.concatenate([m[keep], nm]), np.concatenate([s[keep], ns]).astype(bool))


# ---- letters --------------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=64)
def letters(text, height, simplify=0.02):
    """The shapes of a text as one polygon set in x, z: centred on x = 0, foot at z = 0, capital letters `height` metres high."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    path = TextPath((0, 0), text, size=100, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    out = shapely.Polygon()
    for p in path.to_polygons(closed_only=True):
        if len(p) > 3:
            out = out.symmetric_difference(Polygon(p).buffer(0))
    s = height / 72.9
    b = out.bounds
    return shapely.simplify(shapely.transform(out, lambda a: (a - [(b[0] + b[2]) / 2, 0]) * s), simplify * height)


def sign(k, text, height, depth=0.08, x=0.0, z=0.0, y=0.0, squeeze=1.0):
    """Raised letters on a wall that looks towards -y, `squeeze` times as wide as normal. Far away a row of plain blocks."""
    if k.lod == 2 or k.small(height, height * 0.6):
        return
    g = shapely.affinity.scale(letters(text, height, 0.035 if k.lod == 0 else 0.08), squeeze, 1, origin=(0, 0))
    with k.at(x, y - depth, z), k.nocollide():
        for p in shapely.get_parts(g):
            x0, z0, x1, z1 = p.bounds
            if k.lod and height > 0.7:
                k.box(x1 - x0, depth, z1 - z0, (x0 + x1) / 2, depth / 2, z0)
            elif k.lod:
                k.face([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)])
            elif height > 0.7:
                k.plate(p, depth)
            else:                                                     # small letters: the front face only
                with k.at(0, 0, 0, pitch=90):
                    v, f = _earcut(p)
                    k.mesh(np.column_stack([v, np.zeros(len(v))]), f)


# ---- small parts ----------------------------------------------------------------------------------------------------------------------
def rail(k, path, h=1.0, lattice="lattice", solid=None, top=(0.06, 0.05), post=0):
    """Iron railing along a line of points in space (may climb): bars as one surface with the pattern of `lattice`, with a real handrail of
    the material `solid` on top, and posts about every `post` metres."""
    P = np.asarray(path, float)
    if h * k._scale() < k.min:
        return
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
    with k.use(lattice):
        for a, b, r0, r1 in zip(P[:-1], P[1:], run[:-1], run[1:]):
            q = [a, b, b + [0, 0, h], a + [0, 0, h]]
            uv = [[r0, 0], [r1, 0], [r1, h], [r0, h]]
            k.mesh(q, [[0, 1, 2], [0, 2, 3]], uv); k.mesh(q, [[2, 1, 0], [3, 2, 0]], uv)
    if solid and k.lod == 0:
        with k.use(solid):
            for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
                k.beam(a + [0, 0, h], b + [0, 0, h], top[0], top[1], caps=i in (0, len(P) - 2))
            if post:
                for t in np.linspace(0, run[-1], max(2, round(run[-1] / post) + 1)):
                    q = [np.interp(t, run, P[:, i]) for i in range(3)]
                    k.box(0.05, 0.05, h, *q, top=False)


def balcony(k, x, z, w=2.2, d=0.85, h=0.95, stone="trim", iron="lattice", bowl=0.8, n=4):
    """Rounded balcony on a wall that looks towards -y: slab with a bowl under it and a bulging iron railing."""
    if k.lod == 2:
        return
    if k.lod == 1:                                                    # slab with a sloping front, three panels of railing
        a, b = x - w / 2, x + w / 2
        with k.use(stone):
            k.face([(a, -d, z + 0.12), (b, -d, z + 0.12), (b, 0, z + 0.12), (a, 0, z + 0.12)]); k.face([(a, 0, z - bowl), (b, 0, z - bowl), (b, -d, z + 0.12), (a, -d, z + 0.12)])
        with k.use(iron):
            for p, q in (((a, 0), (a, -d)), ((a, -d), (b, -d)), ((b, -d), (b, 0))):
                L = math.hypot(q[0] - p[0], q[1] - p[1])
                k.face([(*p, z + 0.12), (*q, z + 0.12), (*q, z + 0.12 + h), (*p, z + 0.12 + h)], [[0, 0], [L, 0], [L, h], [0, h]])
        return
    n = max(4, k.seg(n))
    a = np.linspace(0, math.pi, n + 1)
    e = np.column_stack([x + w / 2 * np.cos(a), -d * np.sin(a) ** 0.7])
    with k.use(stone):
        top = Polygon(e[::-1])
        k.flat(top, z + 0.12)
        lines = [(1.0, 0.12), (0.8, -bowl * 0.4), (0.1, -bowl)]
        g = np.stack([np.column_stack([x + (e[::-1, 0] - x) * s, e[::-1, 1] * s, np.full(n + 1, z + u)]) for s, u in lines[::-1]])
        grid_mesh(k, g)
    rail(k, np.column_stack([e[::-1] * [1, 0.97], np.full(n + 1, z + 0.12)]), h, iron)


def parapet_bay(k, pts, z0, z1, thick=0.18, cap=0.08):
    """Solid stone parapet along a line in plan (right side outside), with a small coping."""
    P = [np.asarray(p, float) for p in pts]
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z0) as L:
            k.box(L, thick, z1 - z0, L / 2, thick / 2)
            if not k.lod:
                k.box(L + 0.06, thick + 0.12, cap, L / 2, thick / 2, z1 - z0, bottom=True)


def lamp_post(k, x, y, z, h=4.5, iron="iron", glow="lamp", arms=1, r=0.22):
    """Old iron lamp post with one lantern (arms = 1) or two on a cross arm."""
    if k.lod == 2:
        return
    with k.at(x, y, z), k.use(iron):
        k.lathe([(0.2, 0), (0.2, 0.25), (0.11, 0.5), (0.13, 0.62), (0.055, 0.9), (0.045, h - 0.35), (0.09, h - 0.3), (0.03, h - 0.2)], 6)
        for dx in ((0,) if arms == 1 else (-0.45, 0.45)):
            if dx:
                k.beam((0, 0, h - 0.45), (dx, 0, h - 0.3), 0.05)
            with k.use(glow):
                k.lathe([(r * 0.55, h - 0.25), (r, h + 0.2)], 6, dx, 0, crease=20)
            k.lathe([(r * 1.15, h + 0.2), (r * 0.5, h + 0.38), (0.02, h + 0.5)], 6, dx, 0)


# ---- rock -----------------------------------------------------------------------------------------------------------------------------
def noise3(p, seed=0):
    """Smooth noise of points [n, 3] in -1..1, the same on every machine."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    t = p - i
    t = t * t * (3 - 2 * t)

    def h(q):
        a = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791) ^ (seed * 2654435761)
        a = (a ^ (a >> 13)) * 1274126177 & 0x7FFFFFFF
        return ((a ^ (a >> 16)) & 0xFFFF) / 32767.5 - 1
    out = np.zeros(len(p))
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        out += h(i + o) * np.prod(np.where(o, t, 1 - t), axis=1)
    return out


def crag(p, size=6.0, seed=0, octaves=4):
    """Noise with ridges for cliffs: broad steps with sharp edges and finer ones on top."""
    p = np.asarray(p, float) / size
    out, amp = np.zeros(len(p)), 1.0
    for o in range(octaves):
        q = noise3(p * 2 ** o + 17.3 * o, seed + o)
        out += amp * (1 - 2 * np.abs(q))
        amp *= 0.5
    return out / 1.9


def rock_sheet(k, g, amp=1.0, size=5.0, seed=0, flip=False, hold=None, facet=True, along=None):
    """Rock face through a grid of points [rows, columns, 3], pushed in and out by noise. hold [rows, columns]: 0 keeps a point, 1 moves it fully.
    facet: flat faces with hard edges (broken stone) instead of a smooth skin."""
    g = np.asarray(g, float)
    m, n = g.shape[:2]
    du, dv = np.gradient(g, axis=1), np.gradient(g, axis=0)
    nn = np.cross(du, dv)
    nn /= np.maximum(np.linalg.norm(nn, axis=2), 1e-9)[..., None]
    if flip:
        nn = -nn
    if along is not None:
        nn = np.broadcast_to(np.asarray(along, float) / np.linalg.norm(along), nn.shape)
    d = crag(g.reshape(-1, 3), size, seed).reshape(m, n) * amp
    if hold is not None:
        d = d * hold
    g = g + nn * d[..., None]
    if not facet:
        return grid_mesh(k, g, flip=flip)
    v = g.reshape(-1, 3)
    i = np.arange(m * n).reshape(m, n)
    a, b, c, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    odd = (np.add.outer(np.arange(m - 1), np.arange(n - 1)) % 2).ravel().astype(bool)
    f = np.concatenate([np.column_stack([a, b, c])[~odd], np.column_stack([a, c, e])[~odd], np.column_stack([a, b, e])[odd], np.column_stack([b, c, e])[odd]])
    k.mesh(v, f[:, ::-1] if flip else f)
    return g


def inner_only(m, n, rows=True, cols=True):
    """`hold` for rock_sheet: the border of the sheet stays where it is (first and last row, first and last column)."""
    h = np.ones((m, n))
    if rows:
        h[[0, -1]] = 0
    if cols:
        h[:, [0, -1]] = 0
    return h


def boulder(k, x, y, z, rx, ry, rz, seed=0, n=9, amp=0.25):
    """One rough block of stone, flat below z."""
    n = max(5, k.seg(n))
    if k.small(2 * rx, 2 * ry, 2 * rz):
        return
    m = max(3, n // 2)
    t, a = np.linspace(-0.35, math.pi / 2, m + 1), np.linspace(0, 2 * math.pi, n, endpoint=False)
    g = np.stack([np.column_stack([rx * math.cos(q) * np.cos(a), ry * math.cos(q) * np.sin(a), np.full(n, rz * math.sin(q))]) for q in t])
    d = 1 + amp * noise3(g.reshape(-1, 3) / max(rx, ry, rz) * 1.7 + seed * 3.7 + 0.5, seed).reshape(m + 1, n)
    d[-1] = d[-1].mean()
    g = np.concatenate([g, g[:, :1]], 1) * np.concatenate([d, d[:, :1]], 1)[..., None] + [x, y, z]
    v = g.reshape(-1, 3)
    i = np.arange((m + 1) * (n + 1)).reshape(m + 1, n + 1)
    p, q, r, s = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    k.mesh(v, np.concatenate([np.column_stack([p, q, r]), np.column_stack([p, r, s])]))


# ---- roofs ----------------------------------------------------------------------------------------------------------------------------
def inset_roof(k, x0, x1, y0, y1, steps, hips=(True, True)):
    """Roof over a rectangle: steps [(inset, z), ...] from the eaves up; the last inset is half of the shorter side (ridge).
    hips: whether the ends at x0 and x1 (y0 and y1 when the roof is longer along y) slope too; otherwise they are open for a gable or a wall."""
    long_x = x1 - x0 >= y1 - y0
    def ring(s):
        a, b = (s if hips[0] else 0), (s if hips[1] else 0)
        if long_x:
            return [(x0 + a, y0 + s), (x1 - b, y0 + s), (x1 - b, y1 - s), (x0 + a, y1 - s)]
        return [(x0 + s, y0 + a), (x1 - s, y0 + a), (x1 - s, y1 - b), (x0 + s, y1 - b)]
    for (s0, z0), (s1, z1) in zip(steps[:-1], steps[1:]):
        a, b = ring(s0), ring(s1)
        for i in range(4):
            j = (i + 1) % 4
            pts = [(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)]
            keep = [p for q, p in enumerate(pts) if np.linalg.norm(np.subtract(p, pts[q - 1])) > 1e-3]
            if len(keep) >= 3 and np.linalg.norm(np.cross(np.subtract(keep[1], keep[0]), np.subtract(keep[2], keep[0]))) > 1e-6:
                k.face(keep)
