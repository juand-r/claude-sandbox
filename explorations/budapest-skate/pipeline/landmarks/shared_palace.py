"""Parts that the landmarks of group 3 share (royal palace, garden bazaar, funicular, riding hall, Sandor palace, monastery).

Everything here is written for a kit `k` whose current frame is a wall line (k.along) or a level place. The nearest level gets real reveals, frames and balusters;
the two far levels get flat windows a hand's breadth in front of the wall, which costs two to six triangles for each window.
"""
import contextlib
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

from kit import arched, rect, segmental  # noqa: F401  (used by the landmarks)


FAR_OVERLAP = 0.8                                                    # at level 2 the ledges are left out, so the walls reach this much higher, up into the roof


def spread(a, b, n):
    """Centres of n equal bays between a and b."""
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


def wall(k, w, h, openings=(), x=0.0, z=0.0, depth=0.3, glass="glass", door="door", outline=None, back=None, reveal=None):
    """Like k.wall, but cheap at the far levels: windows become flat shapes in front of the wall; passages stay open at level 1 and are dark rectangles at level 2."""
    if k.lod == 0:
        return k.wall(w, h, openings, depth=depth, x=x, z=z, outline=outline, glass=glass, door=door, back=back, reveal=reveal)
    if k.lod == 2 and outline is None:
        h += FAR_OVERLAP
    k.wall(w, h, [o for o in openings if o[1] == "open" and k.lod == 1], depth=depth, x=x, z=z, outline=outline, back=back if k.lod == 1 else None)
    for p, fill in openings:
        if fill == "blind" or fill == "open" and k.lod == 1 or k.lod == 2 and p.area < 1.2:
            continue
        x0, z0, x1, z1 = p.bounds
        c = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)] if k.lod == 2 else np.asarray(shapely.geometry.polygon.orient(p.simplify(0.12)).exterior.coords)[:-1]
        with k.use({"window": glass, "door": door, "open": glass}[fill]), k.nocollide():
            n = len(c)
            k.mesh([[a, -0.12, b] for a, b in c], [[0, i, i + 1] for i in range(1, n - 1)], uv=[[a - x0, b - z0] for a, b in c], aux=k.rng.random())


def frame(k, opening, w=0.2, d=0.1, mat=None, sill=0.0, key=False, edge=True):
    """Raised frame around an opening: only its front and its outer edge, about 30 triangles. sill: height of a sill under it. key: keystone at the top.
    edge=False leaves the outer edge away (for windows that nobody sees from near)."""
    if k.lod:
        return
    p = opening[0]
    x0, z0, x1, z1 = p.bounds
    with k.use(mat) if mat else contextlib.nullcontext():
        big = p.buffer(w, join_style="mitre")
        ring = big.difference(p).intersection(shapely.box(x0 - 2 * w, z0, x1 + 2 * w, z1 + 2 * w))
        for q in shapely.get_parts(ring):
            if q.geom_type != "Polygon" or q.area < 1e-4:
                continue
            q = shapely.geometry.polygon.orient(q)
            v, f = _cut(q)
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)
            if not edge:
                continue
            c = np.asarray(q.exterior.coords)
            inside = shapely.contains_xy(p.buffer(0.02), *((c[:-1] + c[1:]) / 2).T)
            for a, b, hid in zip(c[:-1], c[1:], inside):
                if not hid:
                    k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], -d, b[1]], [a[0], -d, a[1]]])
        if key:
            slab(k, (x0 + x1) / 2, z1 - w * 0.3, w * 1.5, d * 1.8, w * 2.2, top=False)
        if sill:
            slab(k, (x0 + x1) / 2, z0 - sill, x1 - x0 + 2 * w + 0.16, d * 2.3, sill, top=z0 < HIGH, ends=z0 < HIGH)


def _cut(q):
    from kit.kit import _earcut
    return _earcut(q)


HIGH = 4.0                                                         # metres: from here on nobody sees the top of a sill or hood, or its ends from near


def slab(k, x, z, w, d, h, top=True, bottom=True, ends=True):
    """Block on a wall: like k.box without its hidden back, 4 to 10 triangles."""
    a, b = x - w / 2, x + w / 2
    v = [[a, 0, z], [a, -d, z], [b, -d, z], [b, 0, z], [a, 0, z + h], [a, -d, z + h], [b, -d, z + h], [b, 0, z + h]]
    f = [[1, 2, 6], [1, 6, 5]] + ([[2, 3, 7], [2, 7, 6], [0, 1, 5], [0, 5, 4]] if ends else []) + ([[4, 5, 6], [4, 6, 7]] if top else []) + ([[0, 3, 2], [0, 2, 1]] if bottom else [])
    k.mesh(v, f)


def hood(k, x, z, w, d=0.3, h=0.22, kind="flat", mat="trim"):
    """Small roof over a window: flat, a triangle or a flat curve. 10 to 25 triangles."""
    if k.lod:
        return
    with k.use(mat):
        slab(k, x, z, w, d, h, top=kind == "flat" and z < 2 * HIGH)
        if kind != "flat":
            t = np.linspace(math.pi, 0, 3 if kind == "gable" else 6)
            rise = w * (0.2 if kind == "gable" else 0.17)
            p = [(x + w / 2 * math.cos(a), z + h + rise * math.sin(a)) for a in t]
            n = len(p)
            k.mesh([[a, -d, b] for a, b in p], [[0, i + 1, i] for i in range(1, n - 1)])
            for a, b in zip(p[:-1], p[1:]):
                quad(k, [a[0], -d, a[1]], [b[0], -d, b[1]], [b[0], 0, b[1]], [a[0], 0, a[1]])


def pilaster(k, x, z, h, w=0.85, d=0.24, mat="trim", cap=True):
    """Flat pillar with capital, 6 to 14 triangles; level 1 keeps only its front."""
    if k.lod == 2:
        return
    with k.use(mat):
        if k.lod == 1:
            e = min(d, 0.1)                                           # close to the wall, or one looks behind it at the corners
            quad(k, [x - w / 2, -e, z], [x + w / 2, -e, z], [x + w / 2, -e, z + h], [x - w / 2, -e, z + h])
            return
        slab(k, x, z, w, d, h, top=False, bottom=False)
        if k.lod == 0 and cap:
            slab(k, x, z + h * 0.915, w * 1.2, d * 1.5, h * 0.085, top=False)


def column(k, h, r, x=0, y=0, z=0, n=8):
    """Column with base and leafy capital like k.column, for 100 instead of 400 triangles (far levels 34 and 8)."""
    with k.at(x, y, z):
        if k.lod == 2:
            k.lathe([(r, 0), (r * 0.88, h)], 4)
            return
        cap, b = 2.1 * r, 0.85 * r
        t = h - cap
        k.box(2.75 * r, 2.75 * r, 0.32 * r, bottom=True)            # it stands out over most pedestals
        k.box(2.75 * r, 2.75 * r, 0.24 * r, z=h - 0.24 * r, bottom=True)
        if k.lod:
            k.lathe([(1.02 * r, 0.32 * r), (0.87 * r, t), (1.3 * r, h - 0.24 * r)], 6)
            return
        k.lathe([(1.38 * r, 0.32 * r), (1.42 * r, 0.55 * r), (1.06 * r, b)], n, crease=60)
        k.lathe([(r, b), (0.86 * r, t)], n, crease=60)
        k.lathe([(0.93 * r, t), (1.1 * r, t + cap * 0.45), (1.42 * r, t + cap * 0.89)], n, crease=25)


def rail(k, path, h=1.05, z=0.0, post=4.3, w=0.34, closed=False, mat="trim", bars="balusters", real=False, posts=True):
    """Stone railing. real: turned balusters (about 55 triangles a metre) for places that a skater reaches; otherwise the balusters are a plane of the lattice pattern."""
    P = [np.asarray(p, float) for p in path]
    if closed:
        P = P + [P[0]]
    if k.lod == 2 and h * k._scale() < 1.3:
        return
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L, k.use(mat):
            if L < 0.05:
                continue
            if k.lod:
                k.mesh([[0, -w / 3, 0], [L, -w / 3, 0], [L, -w / 3, h], [0, -w / 3, h], [L, w / 3, 0], [0, w / 3, 0], [0, w / 3, h], [L, w / 3, h]],
                       [[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7], [3, 2, 7], [3, 7, 6]])
                continue
            k.box(L, w * 0.9, h * 0.17, L / 2); k.box(L, w, h * 0.16, L / 2, 0, h * 0.84, bottom=True)
            m = max(1, round(L / post)) if posts else 1
            if posts:
                for i in range(m + 1):
                    k.box(w * 1.25, w * 1.25, h * 1.05, L * i / m)
            if real:
                n = max(1, int(L / 0.38))
                r = 0.1
                for i in range(n):
                    k.lathe([(r * 0.6, h * 0.17), (r, h * 0.36), (r * 0.5, h * 0.84)], 5, L * (i + 0.5) / n, 0, 0, crease=75)
            else:
                with k.use(bars), k.nocollide():
                    for y, s in ((-w * 0.16, 1), (w * 0.16, -1)):
                        q = [[0, y, h * 0.17], [L, y, h * 0.17], [L, y, h * 0.84], [0, y, h * 0.84]]
                        k.mesh(q, [[0, 1, 2], [0, 2, 3]] if s > 0 else [[2, 1, 0], [3, 2, 0]], uv=[[0, 1], [L, 1], [L, 1.7], [0, 1.7]])


def slope_rail(k, a, b, h=1.0, w=0.34, mat="trim", step=0.42, posts=(True, True)):
    """Stone railing beside a stair or a ramp: a and b are points on the ground (x, y, z). The balusters are square."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.hypot(*(b - a)[:2]))
    if L < 0.1:
        return
    s = (b[2] - a[2]) / L
    with k.along(a[:2], b[:2], a[2]), k.use(mat):
        def bar(z0, z1, half):
            v = [[x, y, z + s * x] for x in (0, L) for y in (-half, half) for z in (z0, z1)]
            k.mesh(v, [[0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [1, 5, 7], [1, 7, 3], [0, 2, 6], [0, 6, 4]])
        if k.lod:
            if k.lod == 1:
                bar(0, h, w / 3)
            return
        bar(-0.2, h * 0.17, w * 0.45); bar(h * 0.84, h, w / 2)        # goes into the steps, or their inner corners stay open
        n = max(1, int(L / step))
        for i in range(n):
            x = L * (i + 0.5) / n
            k.box(0.13, 0.13, h * 0.68 + abs(s) * 0.1, x, 0, h * 0.17 + s * x - abs(s) * 0.05, top=False)
        for x, on in ((0, posts[0]), (L, posts[1])):
            if on:
                k.box(w * 1.3, w * 1.3, h * 1.12 + 0.25, x, 0, s * x - 0.25)


def lattice(k, a, b, z, h, mat="lattice"):
    """Iron railing as a plane of the lattice pattern between the points a and b, one face for each side, 3 cm apart."""
    if k.lod == 2:
        return
    with k.along(a, b, z) as L, k.use(mat), k.nocollide():
        k.mesh([[0, -0.015, 0], [L, -0.015, 0], [L, -0.015, h], [0, -0.015, h]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, h], [0, h]])
        k.mesh([[0, 0.015, 0], [L, 0.015, 0], [L, 0.015, h], [0, 0.015, h]], [[2, 1, 0], [3, 2, 0]], uv=[[0, 0], [L, 0], [L, h], [0, h]])


def quad(k, a, b, c, d, uv=None):
    k.mesh([a, b, c, d], [[0, 1, 2], [0, 2, 3]], uv=uv)


def ribbon(k, left, right, uv_scale=1.0):
    """Floor between two lines of equal length [(x, y, z), ...]; seen along the way the first line is on the right hand. Texture runs along the way."""
    A, B = np.asarray(left, float), np.asarray(right, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((A + B) / 2, axis=0), axis=1))]) * uv_scale
    for i in range(len(A) - 1):
        w0, w1 = np.linalg.norm(A[i] - B[i]) * uv_scale, np.linalg.norm(A[i + 1] - B[i + 1]) * uv_scale
        k.mesh([A[i], A[i + 1], B[i + 1], B[i]], [[0, 1, 2], [0, 2, 3]], uv=[[0, run[i]], [0, run[i + 1]], [w1, run[i + 1]], [w0, run[i]]])


def offset_line(pts, d):
    """The line moved by d metres to its right hand side, corners mitred."""
    P = np.asarray(pts, float)[:, :2]
    t = np.diff(P, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    n = np.column_stack([t[:, 1], -t[:, 0]])
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.maximum(np.hypot(*m.T), 1e-6)[:, None]
    c = np.concatenate([[1], np.clip((m[1:-1] * n[1:]).sum(1), 0.4, 1), [1]])
    return P + m * (d / c)[:, None]


def dense(pts, step):
    """Points of a line at most `step` apart; every column is interpolated."""
    P = np.asarray(pts, float)
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, math.ceil(np.hypot(*(b - a)[:2]) / step))
        out += [a + (b - a) * (i + 1) / n for i in range(n)]
    return np.array(out)


def stone_wall(k, pts, top, foot, thick=1.4, batter=0.0, mat="masonry", cope="coping", cope_h=0.22, step=8.0, low=None, both=True):
    """Fortress wall along a line; the outside is on the right hand. top and foot: number, list for each point, or function of (x, y). batter: how much the outer foot
    stands out for one metre of height. low: altitude of the foot at the inner side (default: foot). The coping stands out 8 cm."""
    P = np.asarray(pts, float)[:, :2]
    if callable(foot) or callable(top):                               # more points on the way; given heights are interpolated between the corners
        given = [None if callable(q) else np.broadcast_to(np.asarray(q, float), len(P)).astype(float) for q in (top, foot)]
        P = dense(np.column_stack([P] + [q for q in given if q is not None]), step * (1, 2, 4)[k.lod])
        if given[0] is not None:
            top = P[:, 2]
        if given[1] is not None:
            foot = P[:, -1]
        P = P[:, :2]
    val = lambda q: np.array([q(x, y) for x, y in P], float) if callable(q) else np.broadcast_to(np.asarray(q, float), len(P)).astype(float)
    zt, zf = val(top), val(foot)
    zl = zf if low is None else val(low)
    zt = np.maximum(zt, zf + 0.05)
    T, B0 = P, offset_line(P, -thick)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    off = np.column_stack([offset_line(P, 1.0) - P])
    with k.use(mat):
        for i in range(len(P) - 1):
            j = i + 1
            f0, f1 = P[i] + off[i] * batter * (zt[i] - zf[i]), P[j] + off[j] * batter * (zt[j] - zf[j])
            k.mesh([[*f0, zf[i]], [*f1, zf[j]], [*T[j], zt[j]], [*T[i], zt[i]]], [[0, 1, 2], [0, 2, 3]], uv=[[run[i], zf[i]], [run[j], zf[j]], [run[j], zt[j]], [run[i], zt[i]]])
            if both and k.lod < 2:
                k.mesh([[*B0[j], zl[j]], [*B0[i], zl[i]], [*B0[i], zt[i]], [*B0[j], zt[j]]], [[0, 1, 2], [0, 2, 3]], uv=[[-run[j], zl[j]], [-run[i], zl[i]], [-run[i], zt[i]], [-run[j], zt[j]]])
        for i, s in ((0, 1), (len(P) - 1, -1)):
            q = [[*(P[i] + off[i] * batter * (zt[i] - zf[i])), zf[i]], [*T[i], zt[i]], [*B0[i], zt[i]], [*B0[i], min(zl[i], zf[i])]]
            k.face(q if s > 0 else q[::-1])
    if cope is None:
        with k.use(mat):
            ribbon(k, np.column_stack([T, zt]), np.column_stack([B0, zt]))
        return
    e = 0.08 if k.lod == 0 else 0
    O, I, h = offset_line(P, e), offset_line(P, -thick - e), cope_h if k.lod < 2 else 0
    with k.use(cope):
        for i in range(len(P) - 1):
            j = i + 1
            u = [[run[i], 0], [run[j], 0], [run[j], h], [run[i], h]]
            if k.lod < 2:
                quad(k, [*O[i], zt[i]], [*O[j], zt[j]], [*O[j], zt[j] + h], [*O[i], zt[i] + h], uv=u)
                quad(k, [*I[j], zt[j]], [*I[i], zt[i]], [*I[i], zt[i] + h], [*I[j], zt[j] + h], uv=u)
            quad(k, [*O[i], zt[i] + h], [*O[j], zt[j] + h], [*I[j], zt[j] + h], [*I[i], zt[i] + h], uv=[[run[i], 0], [run[j], 0], [run[j], thick], [run[i], thick]])
            if e:
                quad(k, [*T[i], zt[i]], [*T[j], zt[j]], [*O[j], zt[j]], [*O[i], zt[i]])
        if k.lod < 2:
            for i, s in ((0, 1), (len(P) - 1, -1)):
                q = [[*O[i], zt[i]], [*O[i], zt[i] + h], [*I[i], zt[i] + h], [*I[i], zt[i]]]
                k.face(q if s > 0 else q[::-1])


def stepped_wall(k, a, b, za, zb, n, foot, thick=1.5, mat="masonry", cope="coping", merlon=0.0):
    """Wall that goes up a hill with level steps on its top, each covered by a sloping stone. foot: function of (x, y). merlon: height of a tooth on every step."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    side = 4.0 * np.array([a[1] - b[1], b[0] - a[0]]) / np.hypot(*(b - a))     # the foot is asked 4 m beside the wall too, where the hill falls away: one looked through below a part of the wall
    n = max(2, n // (1, 1, 4)[k.lod])                                  # the same steps at level 1, from which the collision mesh is made: else he meets a wall half a step above the one he sees
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        z = za + (zb - za) * (i + 1 if zb > za else i) / n
        f = min(foot(*(m + s * side)) for m in (p, (p + q) / 2, q) for s in (-1, 0, 1)) - 1.2
        with k.along(p, q) as L:
            with k.use(mat):
                k.box(L, thick, z - f, L / 2, 0, f, top=k.lod == 2)
                if merlon and k.lod < 2:
                    k.box(L * 0.55, thick, merlon, L * 0.3, 0, z)
            if k.lod < 2:
                with k.use(cope):
                    zc, l, x0 = (z + merlon, L * 0.55, L * 0.3) if merlon else (z, L, L / 2)
                    k.box(l + 0.12, thick + 0.2, 0.2, x0, 0, zc, bottom=k.lod == 0)


def mansard(k, poly, z, h1, inset, h2, slate="slate", copper="copper", ridge=0.62, top=True):
    """Roof with steep lower sides (height h1, going in by `inset`) and a low hipped top of height h2. Footprint: convex, four corners, counter-clockwise."""
    p = Polygon(poly)
    q = p.buffer(-inset, join_style="mitre")
    a, b = np.asarray(p.exterior.coords)[:-1], np.asarray(q.exterior.coords)[:-1]
    b = np.array([min(b, key=lambda t: np.hypot(*(t - s))) for s in a])
    n = len(a)
    with k.use(slate):
        for i in range(n):
            j = (i + 1) % n
            k.face([[*a[i], z], [*a[j], z], [*b[j], z + h1], [*b[i], z + h1]])
    with k.use(copper):
        if k.lod == 0:                                                # at level 1 the kit leaves this edge out, and the top would hang 20 cm above the slates
            k.cornice([tuple(t) for t in b], 0.22, 0.3, z + h1 - 0.12, closed=True, kind="simple")
        if top:
            k.hip_roof(b, h2, z + h1 + (0.2 if k.lod == 0 else 0))
    return b


def dormer(k, x, z, w=1.35, h=1.75, d=1.6, mat="copper", glass="glass", kind="flat"):
    """Window in a steep roof: a box that stands out of the wall frame by up to d metres (its back lies in the roof)."""
    if k.lod == 2:
        return
    with k.at(x, 0, z), k.nocollide():
        with k.use(mat):
            if k.lod:
                k.box(w, d, h, 0, d / 2)
            else:
                for x0, x1, y0, y1 in ((-w / 2, w / 2, 0, 0), (w / 2, w / 2, 0, d), (-w / 2, -w / 2, d, 0)):
                    quad(k, [x0, y0, 0], [x1, y1, 0], [x1, y1, h + 0.14], [x0, y0, h + 0.14])
                slab(k, 0, h, w + 0.3, 0.2, 0.14)
                quad(k, [-w / 2, 0, h + 0.14], [w / 2, 0, h + 0.14], [w / 2, d, h + 0.14], [-w / 2, d, h + 0.14])
                if kind == "curve":
                    k.plate([(-w / 2 - 0.1, h + 0.14), (w / 2 + 0.1, h + 0.14)] + [((w / 2 + 0.1) * math.cos(t), h + 0.14 + 0.35 * math.sin(t)) for t in np.linspace(0, math.pi, 6)[1:-1]], d, -0.05)
        if k.lod < 2:
            with k.use(glass):
                k.mesh([[-w / 2 + 0.2, -0.04 * (1 + k.lod), 0.3], [w / 2 - 0.2, -0.04 * (1 + k.lod), 0.3], [w / 2 - 0.2, -0.04 * (1 + k.lod), h - 0.2], [-w / 2 + 0.2, -0.04 * (1 + k.lod), h - 0.2]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [w, 0], [w, h], [0, h]], aux=k.rng.random())


def urn(k, x, y, z, h=1.2, mat="trim"):
    """Stone vase on a railing post."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        k.lathe([(0.16 * h, 0), (0.09 * h, 0.12 * h), (0.27 * h, 0.44 * h), (0.24 * h, 0.55 * h), (0.12 * h, 0.68 * h), (0, h)], 7, x, y, z, crease=50)


def candelabrum(k, x, y, z=0.0, h=5.2, arms=4, base=1.5, light=9, iron="iron", stone="trim", bulb="bulb"):
    """The lamps of the palace: stone block, iron post with curled arms and round glasses."""
    if k.lod == 2:
        return
    with k.at(x, y, z):
        if base:
            with k.use(stone):
                k.box(1.05, 1.05, 0.25); k.box(0.78, 0.78, base - 0.4, 0, 0, 0.25); k.box(0.95, 0.95, 0.15, 0, 0, base - 0.15, bottom=True)
        with k.use(iron), k.nocollide():
            k.lathe([(0.26, base), (0.2, base + 0.25), (0.08, base + 0.6), (0.11, base + 1.4), (0.05, base + 1.6), (0.045, h - 0.35)], 7)
            for i in range(arms if k.lod == 0 else 0):
                a = 2 * math.pi * i / arms
                c, s = math.cos(a), math.sin(a)
                k.tube([(c * r, s * r, h - 1.35 + q) for r, q in ((0.05, 0), (0.3, 0.28), (0.6, 0.27), (0.72, -0.05))], 0.03, 3, caps=False)
        with k.use(bulb), k.nocollide():
            k.sphere(0.2, 0, 0, h - 0.15, 7)
            for i in range(arms if k.lod == 0 else 0):
                a = 2 * math.pi * i / arms
                k.sphere(0.17, 0.72 * math.cos(a), 0.72 * math.sin(a), h - 1.55, 5)
        if light:
            k.lamp(0, 0, h - 0.6, light)


def lantern_post(k, x, y, z=0.0, h=4.2, light=6, iron="iron", bulb="bulb"):
    """Street lamp of Castle Hill: thin iron post with a six-sided glass lantern."""
    if k.lod == 2:
        return
    with k.at(x, y, z), k.nocollide():
        with k.use(iron):
            k.lathe([(0.17, 0), (0.15, 0.5), (0.07, 0.75), (0.05, 1.2), (0.045, h - 0.75), (0.13, h - 0.68)], 6)
            k.lathe([(0.27, h - 0.05), (0.1, h + 0.17), (0.02, h + 0.36), (0, h + 0.37)], 6)
        with k.use(bulb):
            k.lathe([(0.12, h - 0.68), (0.23, h - 0.05)], 6)
        if light:
            k.lamp(0, 0, h - 0.35, light)


def spot(k, x, y, z, power, target):
    """Floodlight that looks at a target (x, y, ...): the kit wants a direction."""
    k.flood(x, y, z, power, (target[0] - x, target[1] - y))


def common_materials(k):
    """Materials that several landmarks of the group use with the same meaning (iron, light, glass, bronze, floors)."""
    k.material("glass", "#2a3238", rough=0.1, kind="window", pattern="panes", size=(0.85, 1.2), color2="#cfcabc", line=0.09, lit=0.35)
    k.material("door", "#5d4632", rough=0.6, pattern="planks", size=(0.9, 1.1), line=0.03, color2="#2e2219", vary=0.1)
    k.material("iron", "#23292a", rough=0.5, metal=0.5)
    k.material("bulb", "#fff0d0", kind="light", lit=1.0)
    k.material("bronze", "#5b8272", rough=0.62, metal=0.25, vary=0.2)
    k.material("coping", "#c4bba8", rough=0.8, pattern="ashlar", size=(1.1, 0.5), line=0.012, vary=0.1)
    k.material("trim", "#c2b8a3", rough=0.8, pattern="ashlar", size=(1.3, 0.55), line=0.006, vary=0.12)
    k.material("balusters", "#c2b8a3", rough=0.8, pattern="lattice", size=(0.36, 50.0), line=0.19)
    k.material("masonry", "#93897a", rough=0.94, pattern="ashlar", size=(0.62, 0.3), line=0.022, color2="#6f6659", vary=0.26)
    k.material("cobble", "#8b8780", rough=0.85, pattern="paving", size=(0.16, 0.13), line=0.018, color2="#5e5b55", vary=0.16)
    k.material("slabs", "#b7ae9d", rough=0.8, pattern="paving", size=(0.8, 0.5), line=0.012, color2="#8d8577", vary=0.1)
    k.material("grass", "#647a3a", rough=1.0, vary=0.22)
    k.material("water", "#31504d", rough=0.04, kind="glass")


def publish(name, build, e, n, front, refine=(3.5, 24.0, 0.3, 1), rays=(64, 40, 24), **kw):
    """kit.export with a coarser rule for splitting faces where the baked light changes. With the rule of the kit the 47 000 triangles of the garden bazaar became
    188 000; refine = (shortest edge that is split, longest edge that stays, tolerance, rounds) for the nearest level."""
    from kit import kit as K
    K.REFINE[0], K.REFINE[1] = refine, (12.0, 60.0, 0.4, 1)
    return K.export(name, build, e, n, front, rays=rays, **kw)


def eased(place, reach, level, bare, x, y):
    """Height at (x, y) of a ground that has the height `level` inside the polygon `place` and returns to `bare` over `reach` metres."""
    t = min(place.distance(shapely.Point(x, y)) / reach, 1.0)
    return bare + (level - bare) * (1 - t * t * (3 - 2 * t))


def graded(site, zero, inside, level, reach=9.0, tile=3.0, keep=(), least=0.05):
    """Pads for export that lead the ground gently from a place of the model to the bare terrain round it, instead of the bank of 3 m that one pad has.

    Inside the polygon the ground gets the height level(x, y); farther out it returns to the terrain over `reach` metres. The place is covered with small level tiles;
    the ground step joins neighbours over 3 m, so tiles of 3 m give an even slope. zero: altitude of z = 0. keep: polygons that stay as they are (houses, other pads).
    least: tiles that would change the terrain by less are left out."""
    P, near = Polygon(inside), Polygon(inside).buffer(reach)
    keep = shapely.union_all([Polygon(q) for q in keep]) if len(keep) else Polygon()
    x0, y0, x1, y1 = near.bounds
    out = []
    for y in np.arange(y0, y1, tile):
        for x in np.arange(x0, x1, tile):
            cell = shapely.box(x, y, x + tile, y + tile)
            c = cell.centroid
            if not near.contains(c) or keep.contains(c):
                continue
            bare = float(site.ground(c.x, c.y)) + site.altitude() - zero
            z = eased(P, reach, level(c.x, c.y), bare, c.x, c.y)
            if P.contains(c) or abs(z - bare) > least:
                out.append(([(x, y), (x + tile, y), (x + tile, y + tile), (x, y + tile)], round(z, 3)))
    return out


def terrain(k, site, zero, box, cut=(), pads=(), step=2.0, mat="grass"):
    """The ground of the city as the ground step will lay it (with cut and pads), for previews only. zero: altitude of z = 0; box: x0, y0, x1, y1."""
    x0, y0, x1, y1 = box
    X, Y = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step))
    Z = np.asarray(site.ground(X.ravel(), Y.ravel()), float) + site.altitude() - zero
    P = shapely.points(X.ravel(), Y.ravel())
    for poly, z in pads:
        w = np.clip(1 - shapely.distance(P, Polygon(poly)) / 3.0, 0, 1)
        Z += (z - Z) * w
    ny, nx = X.shape
    i = np.arange(nx * ny).reshape(ny, nx)
    f = np.concatenate([np.column_stack([a.ravel() for a in t]) for t in ((i[:-1, :-1], i[:-1, 1:], i[1:, 1:]), (i[:-1, :-1], i[1:, 1:], i[1:, :-1]))])
    if len(cut):
        c = np.column_stack([X.ravel()[f].mean(1), Y.ravel()[f].mean(1)])
        f = f[~shapely.contains_xy(shapely.union_all([Polygon(p) for p in cut]), c[:, 0], c[:, 1])]
    with k.use(mat), k.nocollide():
        k.mesh(np.column_stack([X.ravel(), Y.ravel(), Z]), f)
