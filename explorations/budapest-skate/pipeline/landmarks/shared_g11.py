"""Parts shared by the landmarks of group 11 (great_market_hall, balna, corvinus, national_theatre, mupa, athletics_centre, mol_campus, sote_tower).

"Wall frame" means: x along the wall, z up, the outside is -y, the face of the wall lies in y = 0, as in k.along and k.wall. `sheet` parts are thin surfaces that are drawn
from both sides; with a material of the pattern "lattice" one can look through them, and the bake of shared_group8 lets the light through as well.
"""
import contextlib
import math

import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient

from kit import kit as kit_module
from kit.kit import _earcut, _parts
from landmarks import shared_group8 as s8                              # repairs k.sweep and the bake (lattices let the light through) when it is imported
from landmarks.shared_lipotvaros import quads, stamp, tris              # noqa: F401  (stamp and tris are used by the landmarks)


def using(k, mat):
    return k.use(mat) if mat else contextlib.nullcontext()


def brighten_indoors(plan, least):
    """Corners inside the polygon `plan` get at least the share `least` of the open sky. The bake counts one bounce of the light only and the game keeps the exposure of the street,
    so galleries of a large hall would be black at noon; `least` stands for the further bounces and for the eye that gets used to the hall. Call it once, before the export."""
    bake = kit_module.bake
    shapely.prepare(plan)

    def bright(v, n, f, m, palette, lights, rays, threads=2, first=0):
        out = bake(v, n, f, m, palette, lights, rays, threads, first)
        inside = shapely.contains_xy(plan, *np.asarray(v, float)[first:, :2].T)
        out[inside, 0] = least + (1 - least) * out[inside, 0]
        return out

    kit_module.bake = bright


def flat_shape(k, poly, y=0.0, back=False, uv0=(0.0, 0.0), aux=0):
    """A shape in x, z as one surface in the plane y that looks towards -y (or +y)."""
    for p in _parts(poly):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if back else f, uv=v - uv0, aux=aux)


def sheet_shape(k, poly, y=0.0, gap=0.012, uv0=None):
    """The same, seen from both sides."""
    for p in _parts(poly):
        o = uv0 or p.bounds[:2]
        flat_shape(k, p, y - gap / 2, False, o)
        flat_shape(k, p, y + gap / 2, True, o)


def edge(k, poly, y0, y1, outward=False, floor=True):
    """Faces along the rim of a shape in x, z from y0 to y1: the reveal of an opening, or with outward=True the outer edge of a relief. floor=False leaves out the lowest level edge."""
    for p in _parts(poly):
        p = orient(p)
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)[:, :2]
            a, b = c[:-1], c[1:]
            if not floor:
                keep = ~((np.abs(a[:, 1] - b[:, 1]) < 1e-6) & (a[:, 1] < p.bounds[1] + 1e-6))
                a, b = a[keep], b[keep]
            at = lambda s, y: np.column_stack([s[:, 0], np.full(len(s), y), s[:, 1]])
            q = np.stack([at(a, y0), at(b, y0), at(b, y1), at(a, y1)], 1)
            quads(k, q[:, ::-1] if outward else q)


def relief(k, poly, d, y=0.0):
    """A raised panel: front face d before the plane y, with its edges."""
    if k.lod == 2:
        return
    if k.lod == 1:
        d = min(d, 0.06)
        flat_shape(k, poly, y - d)
        return
    flat_shape(k, poly, y - d)
    edge(k, poly, y - d, y, outward=True)


def layered(k, layers, ops=(), outline=None, depth=0.35, glass="glass", reveal=None, through=None):
    """Wall in horizontal layers of different materials. layers: [(x0, x1, z0, z1, material) or (shape in x, z, material)]. ops: [(shape, fill, ...)]; fill:
      "open"    hole that stands on the floor; `through` metres deep (or its third value)
      "window"  pane of the material `glass` (or the third value) at the back of the reveal
      "grid"    see-through grid of bars (material "grid") at the nearest level, a pane beyond
      "hole"    nothing at all (the caller fills it)
      "door"    pane of the material "door"."""
    ops = [(o[0], o[1], o[2] if len(o) > 2 else None) for o in ops]
    cuts = [p for p, fill, _ in ops if k.lod == 0]
    hole = shapely.union_all(cuts) if cuts else None
    for l in layers:
        shape, mat = (sbox(l[0], l[2], l[1], l[3]), l[4]) if len(l) == 5 else l
        if outline is not None:
            shape = shape.intersection(outline)
        if hole is not None:
            shape = shape.difference(hole)
        with k.use(mat):
            flat_shape(k, shape)
    for p, fill, extra in ops:
        if fill == "hole":
            continue
        if fill == "open":
            if k.lod == 0:
                with using(k, reveal):
                    edge(k, p, 0, extra or through or depth, floor=p.bounds[1] > 0.6)
            elif p.area > (0.9 if k.lod == 1 else 7):               # far away the depth behind a gate is only dark
                with k.use("shade"):
                    flat_shape(k, p.simplify(0.15 if k.lod == 1 else 0.5), -0.05)
            continue
        if k.lod == 0:
            with using(k, reveal):
                edge(k, p, 0, depth)
        elif k.lod == 1 and p.area < 0.9 or k.lod == 2 and p.area < 7:
            continue
        y = depth if k.lod == 0 else -0.05
        if fill == "grid" and k.lod == 0:
            with k.use(extra or "grid"):
                sheet_shape(k, p, y - 0.05)
        else:
            q = p if k.lod == 0 else p.simplify(0.15 if k.lod == 1 else 0.5)
            with k.use("door" if fill == "door" else (extra if fill == "window" and extra else glass)):
                flat_shape(k, q, y, uv0=q.bounds[:2], aux=k.rng.random())


def arch_line(x, z0, half, top, spring=None, n=12, sharp=0.0):
    """Line of an arch from the left foot (x - half, z0) over the top to the right foot. spring: height where the curve begins (default: a half circle below the top).
    sharp > 0 lifts the middle to a slight point."""
    spring = top - half if spring is None else spring
    t = np.linspace(math.pi, 0, n + 1)
    rise = (top - spring) / (1 + sharp)
    arc = [(x + half * math.cos(a), spring + rise * math.sin(a) + (top - spring - rise) * (1 - abs(math.cos(a))) ** 1.0 * math.sin(a)) for a in t]
    return np.array(([(x - half, z0)] if spring - z0 > 1e-3 else []) + arc + ([(x + half, z0)] if spring - z0 > 1e-3 else []))


def arch_shape(x, z0, w, top, spring=None, n=12, sharp=0.0):
    return Polygon(arch_line(x, z0, w / 2, top, spring, n, sharp)).buffer(0)


def ring(k, line, width, y=0.0, d=0.05, mat=None, uv_scale=1.0):
    """Ring of voussoirs outside an arch line: u runs across, v along the arch, so that the pattern "bands" makes alternating stones."""
    if k.lod == 2 or k.lod == 1 and width < 0.45:
        return
    L = np.asarray(line, float)
    if k.lod == 1:
        L = L[np.unique(np.linspace(0, len(L) - 1, max(4, len(L) // 2 + 1)).round().astype(int))]
    t = np.diff(L, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nr = np.column_stack([-t[:, 1], t[:, 0]])                          # to the left of the line: outwards for a line that runs clockwise from left to right
    m = np.concatenate([nr[:1], nr[:-1] + nr[1:], nr[-1:]])
    m /= np.linalg.norm(m, axis=1)[:, None]
    m[1:-1] /= np.maximum((m[1:-1] * nr[1:]).sum(1), 0.5)[:, None]
    O = L + m * width
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((L + O) / 2, axis=0), axis=1))]) * uv_scale
    at = lambda p, q: np.column_stack([p[:, 0], np.full(len(p), q), p[:, 1]])
    with using(k, mat):
        v = np.concatenate([at(L, y - d), at(O, y - d)])
        n, i = len(L), np.arange(len(L) - 1)
        uv = np.concatenate([np.column_stack([np.zeros(n), s]), np.column_stack([np.full(n, width), s])])
        k.mesh(v, np.concatenate([np.column_stack([i, i + 1, i + n + 1]), np.column_stack([i, i + n + 1, i + n])]), uv=uv, n=np.tile([0.0, -1.0, 0.0], (2 * n, 1)))
        if k.lod == 0 and d > 0.03:
            for a, b, turn in ((L[:-1], L[1:], False), (O[:-1], O[1:], True)):
                q = np.stack([at(a, y - d), at(a, y), at(b, y), at(b, y - d)], 1)
                quads(k, q[:, ::-1] if turn else q)


def quoins(k, x, z0, z1, side, w0=0.75, w1=1.15, h=0.55, d=0.05, mat="trim"):
    """Toothed corner stones beside the vertical edge x; side = 1: the stones reach to larger x, -1: to smaller x."""
    if k.lod == 2:
        return
    if k.lod == 1:
        w0 = w1 = (w0 + w1) / 2
    pts, n = [(x, z0)], max(1, round((z1 - z0) / h))
    for i in range(n):
        w = w1 if i % 2 else w0
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        pts += [(x + side * w, a), (x + side * w, b)]
    p = Polygon(pts + [(x, z1)]).buffer(0)
    with k.use(mat):
        relief(k, p, d)


def moulding(k, path, z, out, h, mat=None, kind="simple", closed=False):
    """Cornice whose top lies at z."""
    shape = {"simple": [(0, 0), (0.55, 0.3), (0.55, 0.5), (1, 0.6), (1, 1), (0, 1)], "band": [(0, 0), (1, 0.0), (1, 1), (0, 1)], "slope": [(0, 0), (1, 0.45), (1, 0.7), (0, 1)]}[kind]
    if k.lod:
        shape = [(0, 0), (1, 0.4), (1, 1), (0, 1)]
    with using(k, mat):
        k.sweep([(a * out, z - h + b * h) for a, b in shape], path, closed)


def consoles(k, L, z, step=0.55, w=0.2, d=0.42, h=0.34, mat="console", x0=0.0, dark=None, y=0.0):
    """Row of small wooden or clay consoles under a cornice; z is their upper edge. dark: material of the strip behind them. Far away one band of the pattern of `far`."""
    if k.lod:
        return
    n = max(1, int(L / step))
    c = x0 + (np.arange(n) + 0.5) * L / n
    with k.use(mat), k.nocollide():
        a, b = c - w / 2, c + w / 2
        P = lambda X, Y, Z: np.column_stack([X, np.full(n, y + Y), np.full(n, Z)])
        q = [np.stack([P(a, -d, z - h * 0.45), P(b, -d, z - h * 0.45), P(b, -d, z), P(a, -d, z)], 1), np.stack([P(a, 0, z - h), P(b, 0, z - h), P(b, -d, z - h * 0.45), P(a, -d, z - h * 0.45)], 1),
             np.stack([P(a, 0, z - h), P(a, -d, z - h * 0.45), P(a, -d, z), P(a, 0, z)], 1), np.stack([P(b, -d, z - h * 0.45), P(b, 0, z - h), P(b, 0, z), P(b, -d, z)], 1)]
        quads(k, np.concatenate(q))
    if dark:
        with k.use(dark):
            flat_shape(k, sbox(x0, z - h * 1.1, x0 + L, z), y - 0.02)


def slope_strip(k, a, b, w0, w1, y, mat, d=0.05):
    """Strip on a wall parallel to the line a -> b in x, z, from w0 to w1 below it (measured across)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]]) if t[0] > 0 else np.array([-t[1], t[0]])
    p = [a + n * w0, b + n * w0, b + n * w1, a + n * w1]
    L = np.linalg.norm(b - a)
    v = np.array([[q[0], y - d, q[1]] for q in p])
    f = [[0, 3, 2], [0, 2, 1]] if t[0] > 0 else [[0, 1, 2], [0, 2, 3]]
    with k.use(mat):
        k.mesh(v, f, uv=[[0, w1 - w0], [L, w1 - w0], [L, 0], [0, 0]])


def box6(k, x0, x1, y0, y1, z0, z1, bottom=True, top=True):
    """Box from its corners."""
    if k.small(x1 - x0, y1 - y0, z1 - z0):
        return
    k.box(x1 - x0, y1 - y0, z1 - z0, (x0 + x1) / 2, (y0 + y1) / 2, z0, bottom=bottom, top=top)


def quad(k, a, b, c, d, uv=None, both=False):
    k.mesh([a, b, c, d], [[0, 1, 2], [0, 2, 3]], uv=uv)
    if both:
        k.mesh([a, b, c, d], [[2, 1, 0], [3, 2, 0]], uv=uv)


def patch(k, rows, uv=None, smooth=True, closed=False, flip=False, crease=None):
    """Surface over a grid of points [rows, columns, 3] with common corners. uv: grid [rows, columns, 2] or None for lengths along the grid."""
    P = np.asarray(rows, float)
    m, n = P.shape[:2]
    if uv is None:
        su = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
        sv = np.concatenate([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
        uv = np.stack([su, sv], -1)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
    a = (i * n + j).ravel()
    f = np.concatenate([np.column_stack([a, a + 1, a + n + 1]), np.column_stack([a, a + n + 1, a + n])])
    v = P.reshape(-1, 3)
    if flip:
        f = f[:, ::-1]
    if not smooth:
        return k.mesh(v, f, uv=np.asarray(uv).reshape(-1, 2))
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    keep = np.linalg.norm(fn, axis=1) > 1e-9
    f, fn = f[keep], fn[keep]
    nn = np.zeros_like(v)
    for q in range(3):
        np.add.at(nn, f[:, q], fn)
    if closed:
        g = nn.reshape(m, n, 3)
        g[:, 0] = g[:, -1] = g[:, 0] + g[:, -1]
        nn = g.reshape(-1, 3)
    # corners that share a place (poles) get the same normal
    _, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    s = np.zeros((inv.max() + 1, 3))
    np.add.at(s, inv, nn)
    nn = s[inv]
    nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    k.mesh(v, f, uv=np.asarray(uv).reshape(-1, 2), n=nn)


def rail(k, path, z, h=1.05, lace="lace", top="iron", post=2.4, w=0.06):
    """Iron railing that one can grind: a clean hand rail, posts, and one see-through sheet of ornament for each stretch. path: [(x, y)] or [(x, y, z)]."""
    if k.lod == 2:
        return
    P = [tuple(p) if len(p) == 3 else (*p, z) for p in path]
    for a, b in zip(P[:-1], P[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.hypot(*(b - a)[:2]))
        up = np.array([0, 0, 1.0])
        with k.use(top):
            k.beam(a + up * (h - w / 2), b + up * (h - w / 2), w * 1.3, w, caps=False)
            if k.lod == 0:
                n = max(1, round(L / post))
                for i in range(n + 1):
                    p = a + (b - a) * i / n
                    k.box(w, w, h, *p, top=False)
        with k.use(lace):
            quad(k, a + up * 0.06, b + up * 0.06, b + up * (h - w), a + up * (h - w), uv=[[0, 0], [L, 0], [L, h], [0, h]], both=True)


def export(name, build, **options):
    from kit.site import Site  # noqa: F401
    s8.export(name, build, **options)


def ground_of(key):
    """Altitude of z = 0 from docs/landmarks.json, with the place of the model: (e, n, front, ground)."""
    import json
    from pathlib import Path
    d = json.loads((Path(__file__).resolve().parents[2] / "docs" / "landmarks.json").read_text())["landmarks"][key]
    return d["e"], d["n"], d["front"], d["ground"]
