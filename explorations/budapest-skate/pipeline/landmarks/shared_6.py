"""Parts that several landmarks of group 6 (Basilica and Pest promenade) use: cornices with brackets, framed windows, capitals, niches, urns, raised letters.

All functions take the kit as first argument and draw in the current frame, usually on a wall in the plane y = 0 that looks towards -y.
"""
import contextlib
import math

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

import container
import kit.kit
from kit import arched, rect
from kit.kit import Kit, _earcut, _parts


TOLERANCE = (0.02, 0.15, 0.4)                    # metres by which mouldings and turned parts may be simplified at each level: less than half a pixel at the distance where it is shown
ABOVE = 6.0                                   # only from this height on, because level 1 is also the mesh for collisions: steps and ledges below stay exact


def _simple(k, profile, z):
    """The profile [(distance, height), ...] without the points that nobody can make out at the current level."""
    pr = np.asarray(profile, float)
    if len(pr) < 3 or (k.M @ [0, 0, z + pr[:, 1].min(), 1])[2] < ABOVE:
        return pr
    return np.asarray(shapely.LineString(pr).simplify(TOLERANCE[k.lod]).coords)


def _lathe(self, profile, n=24, x=0, y=0, z=0, a0=0, a1=360, crease=35, r_uv=None, plain=Kit.lathe):
    plain(self, _simple(self, profile, z), n, x, y, z, a0, a1, crease, r_uv)


Kit.lathe = _lathe


def _sweep(self, profile, path, closed=False, z=0, caps=True, plain=Kit.sweep):
    """Kit.sweep winds the end faces of an open moulding inwards, so that they look like holes; here it leaves them out and they are drawn the right way round."""
    profile = _simple(self, profile, z)
    plain(self, profile, path, closed, z, False)
    pr, P = np.asarray(profile, float), np.asarray(path, float)[:, :2]
    if closed or not caps or len(pr) < 3 or self.small(np.ptp(pr[:, 0]), np.ptp(pr[:, 1]), 1e3):
        return
    turn = 1 if Polygon(pr).exterior.is_ccw else -1
    for p, d, s in ((P[0], P[1] - P[0], 1), (P[-1], P[-1] - P[-2], -1)):
        n = np.array([d[1], -d[0]]) / np.linalg.norm(d)
        self.face([[*(p + n * o), z + u] for o, u in pr][:: s * turn])


Kit.sweep = _sweep


def panes(k, openings, glass="glass", door="door"):
    """Windows and doors as flat panes just before the wall, two triangles each."""
    for p, fill in openings:
        x0, z0, x1, z1 = p.bounds
        if fill in ("window", "door") and (x1 - x0) * (z1 - z0) > 1.2:
            with k.use(glass if fill == "window" else door):
                k.mesh([[x0, -0.03, z0], [x1, -0.03, z0], [x1, -0.03, z1], [x0, -0.03, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [x1 - x0, 0], [x1 - x0, z1 - z0], [0, z1 - z0]], aux=k.rng.random())


def _wall(self, w, h, openings=(), depth=0.25, x=0, z=0, plain=Kit.wall, **kw):
    """Kit.wall with two changes: at level 2 windows and doors are flat panes instead of holes with sides (only fill "open" stays a hole); and an opening that reaches the
    edge of the wall gets no side there. The kit draws one, a thin sheet across the opening, for example where a door goes through the plinth and the wall above it."""
    outline = kw.get("outline")
    rim = (outline if isinstance(outline, shapely.Geometry) else Polygon(outline) if outline is not None else shapely.box(x, z, x + w, z + h)).boundary
    face = self.face

    def side(q, *a, **b):
        if rim.distance(shapely.Point((q[0][0] + q[1][0]) / 2, (q[0][2] + q[1][2]) / 2)) > 1e-6:
            face(q, *a, **b)
    self.face = side
    try:
        plain(self, w, h, openings if self.lod < 2 else [o for o in openings if o[1] == "open"], depth, x, z, **kw)
    finally:
        del self.face
    if self.lod == 2:
        panes(self, openings, **{q: v for q, v in kw.items() if q in ("glass", "door")})


Kit.wall = _wall


# ---- smaller files ------------------------------------------------------------------------------------------------------------------------------
# The kit stores the corners sorted by x. Sorted by material, height, normal and x, and with the delta filter on the triangles too, the same mesh takes a third less.
# (Group 8 found this at the same time, see _squeeze in shared_group8.py; it belongs into the kit.)
LIGHT_STEPS = 63                              # steps of the stored light, instead of 255
_pack, _coded, _write = kit.kit.pack, kit.kit._coded, container.write


def _by_first(f):
    """Triangles in the order of their smallest corner, which comes first; the direction round each triangle stays."""
    r = f.argmin(1)
    f = np.take_along_axis(f, np.stack([r, (r + 1) % 3, (r + 2) % 3], 1), 1)
    return f[np.lexsort((f[:, 2], f[:, 1], f[:, 0]))]


def _packed(model, palette, unit, light):
    model[1][np.abs(model[1]).sum(1) < 1e-6] = 0, 0, 1             # corners of small statues whose faces cancel out; the light bake takes them as looking up too
    v, f = _pack(model, palette, unit, light)
    order = np.lexsort((v[:, 2], v[:, 0], v[:, 3], v[:, 1], v[:, 6].astype(np.uint16) & 255))
    back = np.empty(len(order), int)
    back[order] = np.arange(len(order))
    return v[order], _by_first(back[f])


def _write_small(path, meta, arrays, level=9):
    """The triangles of level 2 stay without the filter, because pack_landmarks.py joins them as flat lists."""
    for name in ("i0", "i1", "ci"):
        if name in arrays and arrays[name].dtype == np.uint16:         # the filter works on 16-bit numbers only
            arrays[name] = (_by_first(arrays[name].reshape(-1, 3)), "delta")
    return _write(path, meta, arrays, level)


kit.kit.pack = _packed
kit.kit._coded = lambda light: np.round(_coded(light) * LIGHT_STEPS) / LIGHT_STEPS
container.write = _write_small


def raised(k, shape, d, edge=0.15):
    """A flat shape in x, z that stands d metres out of the wall: front and, from a depth of `edge` metres on, its edges; no back. Thinner ones lie closer to the wall."""
    for p in _parts(shape if isinstance(shape, shapely.Geometry) else Polygon(shape)):
        p = orient(p)
        if k.lod == 1 and 2 * p.area / p.length < 0.5:                 # narrow frames are not seen from more than 220 m
            continue
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d if d >= edge else -d * 0.4), v[:, 1]]), f, uv=v)
        if k.lod == 2 or d < edge:
            continue
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], -d, b[1]], [a[0], -d, a[1]]])


def bracket(k, w, d, h, x, z, taper=0.55):
    """Block under a cornice: front, bottom and two sides; d deep at the top, less at the foot."""
    if k.lod:
        return
    a, b, e = w / 2, d, d * taper
    v = np.array([[-a, 0, 0], [a, 0, 0], [a, -e, 0], [-a, -e, 0], [-a, 0, h], [a, 0, h], [a, -b, h], [-a, -b, h]], float) + [x, 0, z]
    k.mesh(v, [[3, 2, 6], [3, 6, 7], [0, 1, 2], [0, 2, 3], [2, 1, 5], [2, 5, 6], [0, 3, 7], [0, 7, 4]])


def brackets(k, path, z, d, h, w=0.3, step=1.0, closed=False, inset=0.35):
    """A row of blocks along a level path (outside on the right), for cornices."""
    if k.lod:
        return
    P = [*path, path[0]] if closed else path
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            if L < 2 * inset + w:
                continue
            n = max(1, round((L - 2 * inset) / step))
            for i in range(n + 1):
                bracket(k, w, d, h, inset + (L - 2 * inset) * i / n, 0)


def big_cornice(k, path, z, h, out, step=1.05, closed=False, dentil="dentil", w=0.34):
    """Main cornice of a palace: row of dentils, blocks, overhanging slab. z: foot, h: whole height."""
    if dentil and k.lod < 2:
        with k.use(dentil):
            k.sweep([(0, 0), (0.12 * out + 0.06, 0), (0.12 * out + 0.06, 0.2 * h), (0, 0.2 * h)], path, closed, z)
    k.sweep([(0, 0.2 * h), (0.2 * out, 0.24 * h), (0.2 * out, 0.55 * h), (0.86 * out, 0.57 * h), (0.88 * out, 0.76 * h), (out, 0.94 * h), (out, h), (0, 1.06 * h)] if k.lod == 0 else
            [(0, 0.1 * h), (0.2 * out, 0.55 * h), (0.93 * out, 0.57 * h), (out, h), (0, 1.06 * h)], path, closed, z)
    if step:
        brackets(k, _shift(path, 0.2 * out, closed), z + 0.28 * h, 0.55 * out, 0.27 * h, w, step, closed)


def _shift(path, d, closed):
    """The path moved to its right by d with mitred corners."""
    P = np.asarray(path, float)
    n = len(P)
    out = []
    for i in range(n):
        dirs = []
        if i > 0 or closed:
            dirs.append(P[i] - P[i - 1])
        if i < n - 1 or closed:
            dirs.append(P[(i + 1) % n] - P[i])
        nn = [np.array([q[1], -q[0]]) / np.hypot(*q) for q in dirs]
        m = sum(nn)
        m = m / np.linalg.norm(m)
        out.append(tuple(P[i] + m * d / max(0.35, m @ nn[0])))
    return out


def concave(k, x, z, w, h, n=10, y=0.0):
    """Half-round niche with a quarter sphere on top behind an opening w wide and h high (round head), centre x, foot z."""
    r, m = w / 2, k.seg(n, 4)
    spring = z + h - r
    t = np.linspace(0, math.pi, m + 1)
    rings = [(r, z), (r, spring)] + [(r * math.cos(s), spring + r * math.sin(s)) for s in np.linspace(0, math.pi / 2, max(2, m // 2) + 1)[1:]]
    v = np.concatenate([np.column_stack([x + q * np.cos(t), y + q * np.sin(t), np.full(m + 1, zz)]) for q, zz in rings])
    nn = np.concatenate([np.column_stack([-np.cos(t), -np.sin(t), np.zeros(m + 1)])] * 2 + [np.column_stack([-math.cos(s) * np.cos(t), -math.cos(s) * np.sin(t), np.full(m + 1, -math.sin(s))])
                        for s in np.linspace(0, math.pi / 2, max(2, m // 2) + 1)[1:]])
    uv = np.concatenate([np.column_stack([-t * r, np.full(m + 1, zz)]) for q, zz in rings])
    f = [[o + i + 1, o + i, o + i + m + 1] for o in range(0, (len(rings) - 1) * (m + 1), m + 1) for i in range(m)] + [[o + i + 1, o + i + m + 1, o + i + m + 2] for o in range(0, (len(rings) - 1) * (m + 1), m + 1) for i in range(m)]
    k.mesh(v, f, uv, nn)
    k.face([[x - r, y, z], [x + r, y, z], *[[x + r * math.cos(a), y + r * math.sin(a), z] for a in t[1:-1]]])


def small_gable(k, w, h, d, z=0, t=0.2, mat=None, back=False):
    """Low triangular gable over a window: sloping slabs, level slab. The wall closes it at the back; back=True where it rises above the wall."""
    a = w / 2
    with k.use(mat) if mat else contextlib.nullcontext():
        if k.lod == 2:
            return k.face([[-a, -d, z], [a, -d, z], [0, -d, z + h + t]])
        k.box(w, d, t, 0, -d / 2, z, bottom=True)
        inner = 0.45 * d
        k.face([[-a, -inner, z + t], [a, -inner, z + t], [0, -inner, z + t + h]])
        L = math.hypot(a, h)
        if back:
            k.face([[a, 0, z + t], [-a, 0, z + t], [-a, 0, z + 1.9 * t], [0, 0, z + t + h + t * L / a], [a, 0, z + 1.9 * t]])
        for s in (1, -1):
            p = [(s * a, z + t), (0, z + t + h), (0, z + t + h + t * L / a), (s * a, z + t + t * 0.9)]
            q = [[u, -d, v] for u, v in p]
            b = [[u, 0, v] for u, v in p]
            if s > 0:
                k.face([q[0], q[3], q[2], q[1]])
                k.face([q[3], b[3], b[2], q[2]]); k.face([q[1], b[1], b[0], q[0]]); k.face([q[0], b[0], b[3], q[3]])
            else:
                k.face([q[0], q[1], q[2], q[3]])
                k.face([q[3], q[2], b[2], b[3]]); k.face([q[1], q[0], b[0], b[1]]); k.face([q[0], q[3], b[3], b[0]])


def framed_window(k, x, z, w, h, side=0.62, gable=1.1, sill=True, consoles=True, d=0.28, trim="trim", dark="trimdark", keystone=False, flat_top=False):
    """Frame of a round-headed opening (w wide, h high, foot z): moulded frame, strips with brackets that carry a small cornice, gable or flat slab, sill on two consoles."""
    if k.small(w, h, 1):
        return
    W, top = w + 2 * side, h + 0.42
    with k.at(x, 0, z), k.use(trim):
        ring = shapely.box(-w / 2 - 0.3, 0, w / 2 + 0.3, h + 0.3).difference(arched(0, -0.01, w, h + 0.01, n=k.seg(10, 4))[0])
        raised(k, ring, 0.1)
        if not k.lod:
            for s in (-1, 1):
                k.box(side - 0.34, 0.16, top, s * (w / 2 + side / 2 + 0.17), -0.08, 0)
                bracket(k, 0.3, d * 1.5, 0.8, s * (w / 2 + side - 0.16), top - 0.5, 0.35)
        k.box(W + 0.1, 0.2, 0.42, 0, -0.1, top, bottom=True)
        t = top + 0.42
        with k.use(dark):
            if flat_top or not gable:
                k.sweep([(0, 0), (0.12, 0.08), (0.2, 0.2), (d * 2.2, 0.26), (d * 2.4, 0.44), (0, 0.5)], [(-W / 2 - 0.05, -0.0), (W / 2 + 0.05, -0.0)], z=t)
            else:
                small_gable(k, W + 0.9, gable, d * 2.4, t, 0.2)
        if sill:
            with k.use(dark):
                k.box(W + 0.6, d * 2, 0.28, 0, -d, -0.3, bottom=True)
            if consoles:
                for s in (-1, 1):
                    bracket(k, 0.42, d * 1.5, 0.5, s * (W / 2 - 0.1), -0.8, 0.5)
        if keystone and not k.lod:
            k.box(0.3, 0.3, 0.55, 0, -0.15, h - 0.15, bottom=True)


def twin_window(k, x, z, w, h, gap=0.34):
    """Openings of a pair of small round-headed windows; w: width of one."""
    return [arched(x + s * (w + gap) / 2, z, w, h, n=k.seg(8, 4)) for s in (-1, 1)]


def twin_frame(k, x, z, w, h, gap=0.34, cap=True, console=True, trim="trim", dark="trimdark", r=0.1):
    """Frame of a twin window: colonnette, side strips, cornice, sill with a carved bracket under it."""
    if k.lod == 2:
        return
    W = 2 * w + gap
    with k.at(x, 0, z), k.use(trim):
        hole = shapely.union_all([p for p, _ in twin_window(k, 0, 0, w, h, gap)])
        raised(k, shapely.box(-W / 2 - 0.38, 0, W / 2 + 0.38, h + 0.42).difference(hole.buffer(0.001)), 0.1)
        if not k.lod:
            k.cylinder(r, h - w / 2, 0, -0.14, 0, 6, top=False); k.box(r * 3, r * 3, 0.14, 0, -0.14, h - w / 2 - 0.05, bottom=True)
        if cap:
            with k.use(dark):
                k.sweep([(0, 0), (0.1, 0.06), (0.14, 0.2), (0.46, 0.26), (0.5, 0.42), (0, 0.48)], [(-W / 2 - 0.42, 0), (W / 2 + 0.42, 0)], z=h + 0.62)
        k.box(W + 1.0, 0.44, 0.22, 0, -0.22, -0.24, bottom=True)
        if console and not k.lod:
            raised(k, [(-W / 2 - 0.2, -0.24), (-W / 2 - 0.05, -0.62), (-0.3, -0.75), (0, -1.1), (0.3, -0.75), (W / 2 + 0.05, -0.62), (W / 2 + 0.2, -0.24)], 0.22)


def flat_capital(k, w, d, h, leaves=3):
    """Corinthian capital of a pilaster on the wall y = 0; w, d: of the shaft, h: height. Foot at z = 0."""
    k.frustum(shapely.box(-w / 2, -d, w / 2, 0), h * 0.88, 1.12, 0, top=False) if not k.lod else k.frustum(shapely.box(-w / 2, -d, w / 2, 0), h * 0.9, 1.25, 0)
    k.box(w * 1.3, d + 0.3, h * 0.12, 0, -(d + 0.3) / 2, h * 0.88, bottom=True)
    if k.lod:
        return
    s = w / leaves
    for row, z, lh, out in ((leaves, 0.06, 0.4, 0.12), (leaves + 1, 0.36, 0.4, 0.17)):
        for i in range(row):
            x, a, o = (i - (row - 1) / 2) * s, s * 0.44, out * h
            k.face([[x - a, -d - 0.02, z * h], [x + a, -d - 0.02, z * h], [x + a, -d - o * 0.5, (z + 0.7 * lh) * h], [x - a, -d - o * 0.5, (z + 0.7 * lh) * h]])
            k.face([[x - a, -d - o * 0.5, (z + 0.7 * lh) * h], [x + a, -d - o * 0.5, (z + 0.7 * lh) * h], [x, -d - o * 1.15, (z + lh) * h]])
    for sx in (-1, 1):
        with k.at(sx * w * 0.56, -d - 0.08, h * 0.62, yaw=sx * 45):
            k.box(h * 0.12, h * 0.16, h * 0.24, bottom=True)


def giant_pilaster(k, x, z0, z1, w, d, shaft="fluted", trim="trim", cap=2.4):
    """Pilaster with moulded foot and Corinthian capital between z0 and z1 (top of the capital)."""
    with k.at(x, 0, 0), k.use(trim):
        if not k.lod:
            k.box(w * 1.2, d + 0.14, 0.3, 0, -(d + 0.14) / 2, z0); k.box(w * 1.12, d + 0.08, 0.22, 0, -(d + 0.08) / 2, z0 + 0.3)
        with k.use(shaft):
            k.box(w, d, z1 - cap - z0, 0, -d / 2, z0, top=False)
        with k.at(z=z1 - cap):
            flat_capital(k, w, d, cap)


def urn(k, h, x=0, y=0, z=0, n=6):
    """Stone vase with a flame or pine cone on top."""
    p = [(0.18, 0), (0.06, 0.14), (0.27, 0.46), (0.13, 0.66), (0.0, 1.0)]
    k.lathe([(r * h, t * h) for r, t in (p if not k.lod else p[::2])], n if not k.lod else 5, x, y, z, crease=50)


def obelisk(k, h, w, x=0, y=0, z=0):
    k.box(w * 1.3, w * 1.3, h * 0.08, x, y, z)
    k.frustum(shapely.box(x - w / 2, y - w / 2, x + w / 2, y + w / 2), h * 0.72, 0.45, z + h * 0.08)
    k.pyramid(shapely.box(x - w * 0.225, y - w * 0.225, x + w * 0.225, y + w * 0.225), h * 0.1, z + h * 0.8)
    if not k.lod:
        k.sphere(w * 0.16, x, y, z + h * 0.94, 6)


def rail(k, path, h, z=0, step=0.5, w=0.26, post=3.6, closed=False, n=5, posts=True, real=False, mat="balusters"):
    """Balustrade. Where nobody comes near, the balusters are two veils of the material `mat` (pattern "lattice" with upright bars, see BALUSTERS); real=True: turned ones."""
    P = [*path, path[0]] if closed else path
    if k.small(w * 2, h, 1e3):
        return
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            if k.lod:
                k.box(L, w * 0.7, h, L / 2)
                continue
            k.box(L, w, h * 0.18, L / 2); k.box(L, w * 1.1, h * 0.15, L / 2, 0, h * 0.85, bottom=True)
            if posts:
                m = max(1, round(L / post))
                for i in range(m + 1):
                    k.box(w * 1.3, w * 1.3, h * 1.04, L * i / m)
            c = max(1, int(L / step))
            if real:
                for i in range(c):
                    k.lathe([(0.055, h * 0.18), (0.105, h * 0.38), (0.05, h * 0.66), (0.08, h * 0.85)], n, L * (i + 0.5) / c, 0, 0, crease=80)
            else:
                u, t = BALUSTERS["size"][0], w * 0.3
                with k.use(mat):
                    for y, o in ((-t, (0, 1, 2, 3)), (t, (1, 0, 3, 2))):
                        v = [[0, y, h * 0.18], [L, y, h * 0.18], [L, y, h * 0.85], [0, y, h * 0.85]]
                        k.mesh([v[i] for i in o], [[0, 1, 2], [0, 2, 3]], uv=[[(0 if i in (0, 3) else c * u), 0.1 if i < 2 else 1.0] for i in o])


BALUSTERS = {"pattern": "lattice", "size": (0.42, 4.0), "line": 0.2}  # k.material("balusters", colour, **p6.BALUSTERS)


def col(k, h, r, x=0, y=0, z=0, n=8, leafy=False):
    """Column for places high above the street in one profile: foot, swelling shaft, bell-shaped capital, slab. About 90 triangles."""
    c = (2.2 if leafy else 1.1) * r
    if k.small(2 * r, 2 * r, h):
        return
    k.lathe([(1.3 * r, 0), (r, 0.55 * r), (0.84 * r, h - c - 0.2 * r), (1.3 * r, h - 0.35 * r)] if not k.lod else [(1.1 * r, 0), (0.88 * r, h - c), (1.3 * r, h - 0.35 * r)], k.seg(n, 5), x, y, z, crease=50)
    k.box(2.7 * r, 2.7 * r, 0.35 * r, x, y, z + h - 0.35 * r, bottom=True)


@contextlib.contextmanager
def thin(k):
    """Keeps long thin parts such as spokes and cables, which the kit leaves out at the far levels."""
    old, k.min = k.min, 0.0
    yield
    k.min = old


def kept(k):
    """For cornices and piers that close a gap between wall and roof: they stay at level 2, where the kit would leave them out for their size."""
    return thin(k) if k.lod == 2 else contextlib.nullcontext()


def refine(shortest=2.0, always=14.0, tolerance=0.15, rounds=3, far=1.1):
    """Coarser splitting of faces for the baked light at level 0 than the kit's own (1.0, 9.0, 0.09, 5), which would more than double the size of these models."""
    if shortest is None:                                           # nothing is split
        kit.kit.REFINE[:] = [None] * 3
        return
    kit.kit.REFINE[0] = (shortest, always, tolerance, rounds)
    kit.kit.REFINE[1] = None
    kit.kit.MIN_SIZE[1:] = [0.8, far]                              # level 1 is seen from more than 220 m: three pixels


def bars(k, path, r, n=5):
    """Handrail with sharp corners: one straight tube per piece (k.tube twists where a path that starts upright bends in its own plane)."""
    for a, b in zip(path[:-1], path[1:]):
        k.tube([a, b], r, n, caps=False)


def back_of(k, w, h, openings, z, y):
    """Inner side of a wall with holes that are symmetric about x = 0, so that one does not look through its back."""
    with k.at(0, y, 0, yaw=180):
        k.wall(w, h, openings, 0.0, x=-w / 2, z=z)


def veil(k, L, z0, z1, t=0.012):
    """Railing or lace of iron along x from 0 to L as two faces with a "lattice" material, a finger apart so that they do not fight for the same depth."""
    k.face([[0, -t, z0], [L, -t, z0], [L, -t, z1], [0, -t, z1]]); k.face([[L, t, z0], [0, t, z0], [0, t, z1], [L, t, z1]])


def lace(k, L, z0, z1, t=0.16, cell=0.3, mat="lace"):
    """Pierced stone panel along x from 0 to L: two veils of the pattern "lattice" laid diagonally, t metres apart."""
    c = 1 / math.sqrt(2)
    with k.use(mat):
        for y, flip in ((-t / 2, 1), (t / 2, -1)):
            v = [[0, y, z0], [L, y, z0], [L, y, z1], [0, y, z1]]
            m = max(1, round(L / (cell / c)))
            u = [[(p[0] / L * m * cell / c - p[2] + z0) * c + 0.5 * cell, (p[0] / L * m * cell / c + p[2] - z0) * c + 0.5 * cell] for p in v]
            k.mesh(v, [[0, 1, 2], [0, 2, 3]] if flip > 0 else [[2, 1, 0], [3, 2, 0]], uv=u)


def arc(cx, cy, r, a0, a1, step=5.0):
    """Points on a circle from angle a0 to a1 (degrees, counter-clockwise)."""
    n = max(1, round(abs(a1 - a0) / step))
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n + 1)]


def letters(k, text, x, z, h, d=0.04, width=None, font="DejaVu Serif"):
    """Raised capital letters on the wall, centred on x, foot at z, height h; width: stretched to this width."""
    if k.lod:
        return
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    path = TextPath((0, 0), text, size=100, prop=FontProperties(family=font, weight="bold"))
    rings = [np.asarray(p)[:-1] if np.allclose(p[0], p[-1]) else np.asarray(p) for p in path.to_polygons(closed_only=True)]
    g = None
    for r in sorted((Polygon(r).buffer(0) for r in rings if len(r) > 3), key=lambda p: -p.area):
        g = r if g is None else g.difference(r) if g.contains(r.representative_point()) else g.union(r)
    x0, y0, x1, y1 = g.bounds
    sx = (width / (x1 - x0)) if width else h / (y1 - y0)
    g = shapely.transform(g.simplify(1.2), lambda p: np.column_stack([(p[:, 0] - (x0 + x1) / 2) * sx + x, (p[:, 1] - y0) * h / (y1 - y0) + z]))
    for p in _parts(g):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)


def street_lamp(k, h=4.2, x=0, y=0, z=0, iron="iron", glass="lampglass", power=14):
    """Cast iron lamp with a six-sided lantern, as on the terrace of the Basilica. h: from foot to tip."""
    with k.at(x, y, z), k.use(iron), k.nocollide():
        s = h / 4.2
        k.lathe([(0.42 * s, 0), (0.4 * s, 0.14 * s), (0.2 * s, 0.5 * s), (0.12 * s, 0.75 * s), (0.17 * s, 1.0 * s), (0.075 * s, 1.15 * s), (0.065 * s, 2.6 * s), (0.2 * s, 2.92 * s)], 6, crease=50)
        with k.use(glass):
            k.lathe([(0.19 * s, 2.92 * s), (0.27 * s, 3.5 * s)], 6)
        k.lathe([(0.33 * s, 3.5 * s), (0.33 * s, 3.56 * s), (0.14 * s, 3.78 * s), (0.06 * s, 3.92 * s), (0.02 * s, 4.2 * s)], 6)
        k.lamp(0, 0, 3.25 * s, power)


def facade(k, w, h, openings, depth=0.25, x=0, z=0, glass="glass", flat=False, **kw):
    """k.wall; with flat=True the windows are flat panes on the wall at every level (for back sides)."""
    if not flat:
        return k.wall(w, h, openings, depth, x, z, glass=glass, **kw)
    k.wall(w, h, [], x=x, z=z, **{q: v for q, v in kw.items() if q == "outline"})
    panes(k, openings, glass, kw.get("door", "door"))


def disc(k, r, d, x, z, n=12, y=0.0, hollow=0.0):
    """Round boss, scroll or medallion on the wall y = 0: radius r, d deep; hollow: radius of a dent in its middle."""
    n = k.seg(n, 6)
    with k.at(x, y, z, pitch=90):
        k.lathe([(r, 0), (r * 0.94, d)] + ([(hollow, d), (hollow * 0.9, d * 0.5), (0, d * 0.5)] if hollow and not k.lod else [(0, d * 1.02)]), n, crease=40)


def ledge(k, w, d, h, x, z, back=0.0):
    """Sill or lintel on the wall y = 0 without back and ends: front, top and underside, 6 triangles. back: y of the face behind it, if that is not the wall."""
    if k.small(w, h, 1e3):
        return
    a, b = x - w / 2, x + w / 2
    k.face([(a, -d, z), (b, -d, z), (b, -d, z + h), (a, -d, z + h)]); k.face([(a, -d, z + h), (b, -d, z + h), (b, back, z + h), (a, back, z + h)]); k.face([(a, back, z), (b, back, z), (b, -d, z), (a, -d, z)])


def block(k, w, d, h, x, y, z, top=True, bottom=False):
    """k.box before a wall, without the back that nobody sees; from level 1 on only its front if it is less than 0.3 m deep. y: the middle of its depth, as for k.box."""
    if k.small(w, d, h):
        return
    a, b, c, e = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    k.face([(a, c, z), (b, c, z), (b, c, z + h), (a, c, z + h)])
    if k.lod and d < 0.3:
        return
    k.face([(b, c, z), (b, e, z), (b, e, z + h), (b, c, z + h)]); k.face([(a, e, z), (a, c, z), (a, c, z + h), (a, e, z + h)])
    if top:
        k.face([(a, c, z + h), (b, c, z + h), (b, e, z + h), (a, e, z + h)])
    if bottom and not k.lod:
        k.face([(a, e, z), (b, e, z), (b, c, z), (a, c, z)])


def band(k, w, h, x, z, t=0.22, d=0.03, sill=0.0):
    """Flat frame left, right and above an opening w x h (foot at z), 6 triangles; sill: height of a projecting sill under it."""
    if k.lod:
        return
    a, y = w / 2, -d
    for q in ([(x - a - t, z), (x - a, z), (x - a, z + h), (x - a - t, z + h)], [(x + a, z), (x + a + t, z), (x + a + t, z + h), (x + a, z + h)], [(x - a - t, z + h), (x + a + t, z + h), (x + a + t, z + h + t), (x - a - t, z + h + t)]):
        k.face([(u, y, v) for u, v in q])
    if sill and not k.lod:
        ledge(k, w + 2 * t + 0.15, 0.24, sill, x, z - sill)
