"""Parts that the well-known buildings of the inner city share (group "city" of round 6: gerbeaud_house, torok_bank_house, rozsavolgyi_house, servite_church, thonet_house, hotel_astoria,
orthodox_cathedral, university_church, franciscan_church, reformed_kalvin, lutheran_deak, wenckheim_palace).

Most ornament comes from shared_group8 (frames, hoods, columns, balusters) and shared_14 (helmets of towers, clocks). Here is what these buildings need besides: walls whose windows become flat panes
from afar, iron railings and balconies, shop fronts, roofs with a slope towards the streets, yards, and the export with its settings.

Wall frame: x along the wall, z up, the outside is -y, the wall lies in y = 0 (the frame of k.along).
"""
import contextlib
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import kit as _kit  # noqa: E402
from kit.kit import _earcut, _parts, rect  # noqa: E402
from kit.site import Site  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402  (also sets a lighter light bake and closes the ends of mouldings)
from landmarks.shared_14 import compare, iron_cross, square_turn  # noqa: E402, F401
from landmarks.shared_hidden import seen_only  # noqa: E402
from landmarks.shared_lights import lit_windows  # noqa: E402

FOOT = -1.5                                                         # walls go this far into the ground
RAYS = (56, 32, 24)
SMALLEST = 0.4                                                      # metres: smaller parts are left out of level 1, in the export and in the preview. Where such a part covers a joint the walls have to meet behind it
PAINT = 0.68                                                         # roughness of a front that the newest photographs show freshly painted: up to 0.7 the renderer grows no soot and no streaks on it (docs/LANDMARK_KIT.md)


# ---- openings ----------------------------------------------------------------------------------------------------------------------------

def arch(x, z, w, h, fill="window", n=6):
    """Round-headed opening with few corners: each costs eight triangles."""
    return _kit.arched(x, z, w, h, fill, n)


def seg(x, z, w, h, rise=None, fill="window", n=4):
    """Opening with a flat curved head."""
    return _kit.segmental(x, z, w, h, rise, fill, n)


def oval(x, z, w, h, fill="window", n=12):
    return Polygon([(x + w / 2 * math.cos(t), z + h / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]), fill


def spread(a, b, n):
    """The middles of n equal parts between a and b."""
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


# ---- walls -------------------------------------------------------------------------------------------------------------------------------

CELL, EDGE = 2.6, 0.3                                               # metres


def cells(poly):
    """A large wall at the nearest level in squares of about CELL metres. The light is kept at corners only: a wall with corners at its edges alone, behind pilasters and under ledges, gets dark wedges across its
    whole face. A strip of EDGE metres along its lower and upper edge keeps the shadow of the ledges there narrow. All cuts go right through, so that the pieces share their corners."""
    x0, z0, x1, z1 = poly.bounds
    nx, nz = max(1, round((x1 - x0) / CELL)), max(1, round((z1 - z0) / CELL))
    if nx * nz == 1:
        return [poly]
    xs, zs = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1)
    if z1 - z0 > CELL:
        zs = np.sort(np.concatenate([zs, [z0 + EDGE, z1 - EDGE]]))
    return [q for a, b in zip(xs[:-1], xs[1:]) for c, d in zip(zs[:-1], zs[1:]) for q in _parts(poly.intersection(shapely.box(a, c, b, d)))]


def plane(k, poly, y=0.0, uv0=(0.0, 0.0), aux=0, back=False):
    """A shape in x, z as a flat face that looks towards -y (back: towards +y)."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if back else f, uv=v - np.asarray(uv0), aux=aux)


def seen(shapes):
    """Flat shapes painted one over the other, [(material, shape), ...], cut so that only what one sees of each is left: they can lie side by side in one plane."""
    covered, out = Polygon(), []
    for m, p in shapes[::-1]:
        q = p.difference(covered)
        covered = covered.union(p)
        if q.area > 1e-4:
            out.append((m, q))
    return out[::-1]


def inlay(k, parts, at):
    """Draws the result of `seen` on any plane. at: turns an array of (x, z) into points in space, counter-clockwise stays counter-clockwise when one looks at the face."""
    for m, g in parts:
        with k.use(m):
            for p in _parts(g):
                w, f = _earcut(p)
                k.mesh(at(w), f, uv=w)


def field(k, poly, y=0.0, d=0.28):
    """A flat shape that lies between mouldings, such as the field of a gable. Its corners are in the dark under the mouldings, and the light is kept at corners only: a strip of `d` metres round it gives the middle
    corners of its own, so that the whole field does not turn black."""
    p = poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)
    inner_ = p.buffer(-d, join_style="mitre")
    if k.lod or inner_.is_empty:
        plane(k, p, y)
        return
    plane(k, p.difference(inner_), y)
    for q in _parts(inner_):
        for c in cells(q):
            plane(k, c, y)


def _reveal(k, ring, d):
    """The inner sides of an opening from y = 0 to d: the sill flat, the rest smooth, so that the corners of an arch are shared."""
    c = np.asarray(ring.coords)[:-1, :2]
    m = len(c)
    if m == 4:
        for a, b in zip(c, np.roll(c, -1, 0)):
            k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], d, b[1]], [a[0], d, a[1]]])
        return
    u = np.roll(c, -1, 0) - c
    ln = np.maximum(np.linalg.norm(u, axis=1), 1e-9)
    s = np.concatenate([[0], np.cumsum(ln)[:-1]])
    inward = np.column_stack([-u[:, 1], u[:, 0]]) / ln[:, None]
    low = int(np.argmin(np.where(np.abs(u[:, 1]) < 1e-6, (c[:, 1] + np.roll(c, -1, 0)[:, 1]) / 2, 1e9)))        # the lowest level side, if there is one, is the sill
    order = [(low + 1 + i) % m for i in range(m)]
    q = c[order]
    n = np.array([inward[order[0]] if i == 0 else inward[order[-2]] if i == m - 1 else inward[order[i]] + inward[order[i - 1]] for i in range(m)])
    nn = np.column_stack([n[:, 0], np.zeros(m), n[:, 1]])
    v = np.concatenate([np.column_stack([q[:, 0], np.zeros(m), q[:, 1]]), np.column_stack([q[:, 0], np.full(m, d), q[:, 1]])])
    k.mesh(v, [t for i in range(m - 1) for t in ([i, i + 1, m + i + 1], [i, m + i + 1, m + i])], uv=np.column_stack([np.tile(s[order], 2), np.repeat([0, d], m)]), n=np.concatenate([nn, nn]))
    a, b = c[low], c[(low + 1) % m]
    k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], d, b[1]], [a[0], d, a[1]]])


def wall(k, w, h, ops=(), depth=0.25, x=0.0, z=0.0, glass="glass", door="door", outline=None, reveal=None):
    """Wall with openings. Fill of an opening: "window" (material glass), "door" (material door), "blind" (a recess), "open" (a hole), or the name of a material.
    Only level 0 has recesses; farther away the panes are flat shapes on a closed wall, 2 to 8 triangles instead of 40."""
    poly = outline if outline is not None else s8.box_poly(x, z, x + w, z + h)
    ops = [(orient(q), fill) for p, fill in ops for q in _parts(p.intersection(poly))]
    cut = [p for p, fill in ops if not k.lod or fill == "open" and k.lod == 1]
    body = poly.difference(shapely.union_all(cut)) if cut else poly
    for q in [body] if k.lod else [c for p in _parts(body) for c in cells(p)]:
        plane(k, q)
    for p, fill in ops:
        mat = {"window": glass, "door": door, "blind": None, "open": None}.get(fill, fill)
        x0, z0, x1, z1 = p.bounds
        lit = k.rng.random() if mat and k.palette[k.names[mat]]["kind"] == 1 else 0
        if k.lod:
            if mat and (k.lod == 1 or min(x1 - x0, z1 - z0) > 0.85):
                with k.use(mat):
                    plane(k, p.simplify(0.15) if k.lod == 1 else p.envelope, -0.05, (x0, z0), lit)
            continue
        with k.use(reveal) if reveal else contextlib.nullcontext():
            _reveal(k, p.exterior, depth)
        if fill != "open":
            with k.use(mat) if mat else contextlib.nullcontext():
                plane(k, p, depth, (x0, z0), lit)


def plain(k, p, q, z1, n=0, rows=(), w=1.1, h=1.8, z0=FOOT, mat=None, glass="glass"):
    """Back wall or wall of a yard from p to q, seen only from the air or from far away: flat windows, n in each of the rows (heights of the sills)."""
    with k.along(p, q) as L, k.use(mat) if mat else contextlib.nullcontext():
        s8_box = s8.box_poly(0, z0, L, z1)
        plane(k, s8_box)
        if n and k.lod < 2:
            with k.use(glass):
                for zz in rows:
                    for x in spread(0, L, n):
                        plane(k, s8.box_poly(x - w / 2, zz, x + w / 2, zz + h), -0.04, (x - w / 2, zz), k.rng.random())


def dress(k, ops, mat="trim", w=0.2, d=0.09, **kw):
    """Frame, sill and hood (see shared_group8.dressed) for many windows."""
    for o in ops:
        s8.dressed(k, o, mat, w, d, **kw)


def bands(k, ops, w=0.18, d=0.05, mat="trim"):
    """Flat bands around openings, without edges: enough from the first floor upwards (a third of the triangles of dressed)."""
    if k.lod:
        return
    with k.use(mat):
        for p, *_ in ops:
            x0, z0, x1, z1 = p.bounds
            plane(k, p.buffer(w, join_style="mitre").difference(p).intersection(shapely.box(x0 - 2 * w, z0, x1 + 2 * w, z1 + 2 * w)), -d)


def rounded(cx, cz, w, h, n=10):
    return oval(cx, cz, w, h, n=n)[0]


def swag(k, x, z, w, drop=0.35, d=0.12, t=0.16, ends=True, n=5, flat=True):
    """Garland that hangs between two points at height z, w apart, with short ends."""
    if k.lod:
        return
    a = np.linspace(-1, 1, n + 1)
    lo = [(x + w / 2 * q, z - drop * (1 - q * q) - t * (0.55 + 0.45 * (1 - q * q))) for q in a]
    hi = [(x + w / 2 * q, z - drop * (1 - q * q) * 0.75 + t * 0.15) for q in a]
    plane(k, Polygon(lo + hi[::-1]).buffer(0), -d) if flat else s8.relief(k, Polygon(lo + hi[::-1]).buffer(0), d)
    if ends:
        for s in (-1, 1):
            e = x + s * w / 2
            s8.relief(k, [(e - t * 0.55, z + 0.05), (e - t * 0.35, z - drop * 1.25), (e + t * 0.35, z - drop * 1.25), (e + t * 0.55, z + 0.05)][::1], d)


def crown(k, path, z, h, out, step=0.0, closed=False, mat=None, console=None, w=0.2):
    """Main cornice with consoles every `step` metres."""
    with k.use(mat) if mat else contextlib.nullcontext():
        k.cornice(path, out, h, z, closed)
        if step:
            with k.use(console) if console else contextlib.nullcontext(), k.nocollide():
                s8.modillions(k, path, step, w, out * 0.72, h * 0.34, z + h * 0.08, closed, inset=step / 2)


def course(k, path, z, h, d, closed=False, mat=None):
    """String course: a flat band with a sloping top."""
    with k.use(mat) if mat else contextlib.nullcontext():
        if not k.lod or not k.small(h, d, 1e3):
            k.sweep([(0, 0), (d, 0), (d, h * 0.75), (0, h)], path, closed, z)


def carved(k, path, z, h, mat, out=0.02, closed=False, most=1, body=None):
    """Band of carved ornament (material with pattern "carved") along a level path at the height z, h metres high, `out` metres in front of the wall. Each side of the path gets whole pieces, and a side shorter than
    half a piece none. Two triangles a side. most: the coarsest level that has it. body: material of its under and upper side, for a band that stands out far enough to show them."""
    if k.lod > most:
        return
    if body and not k.lod:
        with k.use(body):
            k.sweep([(0, 0), (out, 0)], path, closed, z); k.sweep([(out, h), (0, h)], path, closed, z)
    e = k.palette[k.names[mat]]
    piece = e["size"][0] * h / e["size"][1]                          # a band of another height than the material has its pieces larger or smaller
    c = [*path, path[0]] if closed else list(path)
    way = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(c[:-1], c[1:])]
    turn = [math.remainder(way[i] - way[i - 1], 2 * math.pi) if i or closed else 0.0 for i in range(len(way))] + [0.0]          # at the start of each side; to the left at a corner that stands out
    if closed:
        turn[-1] = turn[0]
    with k.use(mat):
        for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
            with k.along(a, b, z) as L:
                n = round(L / piece)
                if n:
                    u, v = n * e["size"][0], e["size"][1]
                    x0, x1 = (out * math.tan(turn[j] / 2) for j in (i, i + 1))                   # the bands of two sides meet at the corner
                    k.mesh([[-x0, -out, 0], [L + x1, -out, 0], [L + x1, -out, h], [-x0, -out, h]], [[0, 1, 2], [0, 2, 3]], [[0, 0], [u, 0], [u, v], [0, v]])


def bud(k, x, y, z, r):
    """Small round lump of eight triangles."""
    n = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    k.mesh(n * r + [x, y, z], [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], n=n)


def ribbon(k, a, b, w, mat, y=0.0, most=1):
    """Band of carved ornament on a wall from the point a to b (x, z), upright or slanting, w wide to both sides of this line together. mat: material with pattern "carved" whose band is 1.0 high."""
    if k.lod > most:
        return
    (x0, z0), (x1, z1) = a, b
    L = math.hypot(x1 - x0, z1 - z0)
    piece = k.palette[k.names[mat]]["size"][0]
    n = max(1, round(L / w / piece))
    dx, dz = -(z1 - z0) / L * w / 2, (x1 - x0) / L * w / 2
    with k.use(mat):
        k.mesh([(x0 - dx, y, z0 - dz), (x1 - dx, y, z1 - dz), (x1 + dx, y, z1 + dz), (x0 + dx, y, z0 + dz)], [[0, 1, 2], [0, 2, 3]], [[0, 0], [n * piece, 0], [n * piece, 1], [0, 1]])


def bulging_rail(k, path, h, z, out, bars, iron, step=0.0):
    """Wrought iron railing that swells outwards in its lower half: a sheet of the material `bars` (pattern "lattice", its height h) bent along the path, which has the outside at its right hand. step: distance of
    small iron flowers on the handrail."""
    if k.lod == 2:
        return
    q = np.array(path, float)
    d = np.diff(q, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.column_stack([d[:, 1], -d[:, 0]])
    a, b = np.vstack([side[:1], side]), np.vstack([side, side[-1:]])
    n = (a + b) / (1 + (a * b).sum(1))[:, None]                     # so that the sheets of two sides meet at a corner
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    shape = ((0.0, 0.0), (0.18, 0.75), (0.36, 1.0), (0.62, 0.55), (1.0, 0.0)) if not k.lod else ((0.0, 0.0), (1.0, 0.0))
    top = k.palette[k.names[bars]]["size"][1]
    with k.use(bars):
        for (s0, o0), (s1, o1) in zip(shape[:-1], shape[1:]):
            for i in range(len(q) - 1):
                c = [(*(q[j] + n[j] * out * o), z + h * s) for j, s, o in ((i, s0, o0), (i + 1, s0, o0), (i + 1, s1, o1), (i, s1, o1))]
                uv = [(run[i], s0 * top), (run[i + 1], s0 * top), (run[i + 1], s1 * top), (run[i], s1 * top)]
                k.mesh(c, [[0, 1, 2], [0, 2, 3]], uv); k.mesh(c, [[2, 1, 0], [3, 2, 0]], uv)
    if k.lod:
        return
    with k.use(iron), k.nocollide():
        for e in (0.02, 1.0):
            for i in range(len(q) - 1):
                k.beam((*q[i], z + h * e), (*q[i + 1], z + h * e), 0.05, caps=False)
        for i in range(len(q) - 1) if step else ():
            m = max(1, round((run[i + 1] - run[i]) / step))
            for j in range(m):
                x, y = q[i] + (q[i + 1] - q[i]) * (j + 0.5) / m
                bud(k, x, y, z + h + 0.1, 0.07); bud(k, x - 0.05, y, z + h + 0.2, 0.05); bud(k, x + 0.06, y, z + h + 0.22, 0.045)


def column(k, h, r, x, y, z, cap=None, n=12, taper=0.86, back=False):
    """Corinthian column without a base in front of a wall: the capital has leaves only where the street sees them (back: all around)."""
    cap = cap or 2.3 * r
    with k.at(x, y, z):
        if k.lod == 2:
            k.lathe([(r, 0), (r * taper, h)], 5)
            return
        t = np.linspace(0, 1, 4 if k.lod == 0 else 2)
        k.lathe([(r * (1 - (1 - taper) * q ** 1.6), (h - cap) * q) for q in t], n, crease=60)
        a = r * taper
        ab = cap * 0.13
        with k.at(0, 0, h - cap):
            k.lathe([(a, 0), (a * 1.08, cap * 0.05), (a * 1.02, cap * 0.55), (a * 1.32, cap - ab)], 8, crease=50)
            k.box(2.7 * a, 2.7 * a, ab, z=cap - ab, bottom=True)
            if k.lod == 0:
                for turn, w, lh, out, z0 in ((22.5, 0.72, 0.42, 0.36, 0.06), (0, 0.66, 0.68, 0.46, 0.08)):
                    for i in range(8):
                        q = (turn + 45 * i + 180) % 360 - 180
                        if back or abs(q) < 115:
                            with k.at(yaw=q), k.at(0, -a * 0.95, cap * z0):
                                s8._leaf(k, a * w, cap * lh, a * out)


def vase(k, h, x, y, z, n=8, handles=True):
    """Stone vase with a lid and two handles, h high, on a ledge or a pillar."""
    if k.lod == 2:
        return
    r = h * 0.27
    with k.at(x, y, z), k.nocollide():
        if k.lod:
            k.lathe([(r * 0.7, 0), (r * 0.35, h * 0.2), (r, h * 0.55), (r * 0.6, h * 0.75), (0, h)], 5, crease=60)
            return
        k.box(r * 1.5, r * 1.5, h * 0.06)
        k.lathe([(r * 0.62, h * 0.06), (r * 0.3, h * 0.15), (r * 0.42, h * 0.2), (r * 0.9, h * 0.36), (r, h * 0.5), (r * 0.82, h * 0.62), (r * 0.6, h * 0.68), (r * 0.74, h * 0.73),
                 (r * 0.66, h * 0.8), (r * 0.3, h * 0.88), (r * 0.16, h * 0.91), (r * 0.2, h * 0.96), (0, h)], n, crease=50)
        for s in (-1, 1) if handles else ():                          # handles: a bar that swings out from the shoulder to the neck
            p = [(s * r * 0.85, h * 0.42), (s * r * 1.35, h * 0.5), (s * r * 1.3, h * 0.66), (s * r * 0.7, h * 0.7)]
            for (a, b), (c, d) in zip(p[:-1], p[1:]):
                k.beam((a, 0, b), (c, 0, d), r * 0.17, caps=False)


def mask(k, x, z, w, h, d=0.12, y=0.0, drops=(0.5, 0.75, 0.5)):
    """Face in a wreath on a wall, seen from the street as light and shade, with strips that hang below it (their lengths in shares of h)."""
    if k.lod:
        return
    s8.relief(k, rounded(x, z, w, h, 9), d, y)
    s8.relief(k, rounded(x, z - h * 0.03, w * 0.55, h * 0.66, 8), d + 0.07, y)
    for i, q in enumerate(drops):
        a = x + (i - (len(drops) - 1) / 2) * w * 0.36
        s8.relief(k, [(a - w * 0.1, z - h * 0.45), (a - w * 0.06, z - h * (0.5 + q)), (a + w * 0.06, z - h * (0.5 + q)), (a + w * 0.1, z - h * 0.45)], d * 0.7, y)


def figure(k, x, y, z, h, kind="saint", yaw=0.0, s=1, stone="carved", robe="folds", iron="iron", tris=620):
    """Statue in a robe, h high without hat and staff, looking to -y: weight on one leg, a knee that presses through the cloth, a cloak over one shoulder. The folds come from the material `robe` (pattern "corrugated").
    kind: bishop (mitre, one hand raised, staff), monk (hands before the breast, halo), friar (the same without a halo), nun (veil), saint (bearded, hand on the heart, book), madonna (child on her arm),
    angel (wings), woman (one hand raised). s = -1: mirrored."""
    if k.lod == 2:
        return
    cap = lambda *a: ("cap", *a)
    body = [(0.03, 0, 1.33, 0.175, 0.115, 0.19), (0, 0, 1.06, 0.14, 0.105, 0.16), (-0.05, 0, 0.9, 0.16, 0.125, 0.15), cap(-0.05, 0.02, 0.86, 0, 0.03, 0.1, 0.15, 0.2), cap(0.07, -0.07, 0.86, 0.11, -0.2, 0.5, 0.085, 0.075),
            cap(0.11, -0.2, 0.5, 0.13, -0.15, 0.06, 0.075, 0.07), cap(-0.16, 0.03, 1.43, 0.15, -0.1, 0.96, 0.07, 0.08), cap(-0.13, 0.05, 1.0, -0.21, 0.07, 0.14, 0.09, 0.11)]
    right = {"bishop": ((0.3, -0.06, 1.22), (0.27, -0.2, 1.52)), "woman": ((0.33, -0.04, 1.3), (0.38, -0.12, 1.66)), "saint": ((0.3, -0.05, 1.15), (0.08, -0.2, 1.27)), "angel": ((0.3, -0.06, 1.2), (0.16, -0.22, 1.42))}.get(kind, ((0.29, -0.06, 1.14), (0.1, -0.22, 1.2)))
    left = {"bishop": ((-0.31, -0.03, 1.2), (-0.37, -0.17, 1.25)), "madonna": ((-0.28, -0.05, 1.13), (-0.14, -0.24, 1.14)), "woman": ((-0.29, 0.0, 1.14), (-0.24, -0.14, 0.95)), "angel": ((-0.29, -0.04, 1.14), (-0.1, -0.22, 1.1))}.get(kind, ((-0.29, -0.05, 1.13), (-0.12, -0.22, 1.05)))
    for q, (el, hand) in ((1, right), (-1, left)):
        body += [cap(q * 0.19, 0, 1.43, *el, 0.085, 0.075), cap(*el, *hand, 0.072, 0.055)]
        if kind != "woman":
            body.append(cap(*el, el[0] * 0.93, el[1] + 0.02, el[2] - 0.5, 0.07, 0.05))              # the sleeve or cloak hangs down
    if kind in ("bishop", "saint", "madonna"):
        body.append(cap(0, 0.11, 1.42, 0.04, 0.15, 0.2, 0.16, 0.2))                                   # cloak behind
    head = [(0.015, -0.015, 1.66, 0.088, 0.106, 0.13), cap(0.02, 0.0, 1.46, 0.015, 0, 1.58, 0.07, 0.06), (0.015, 0.03, 1.68, 0.1, 0.106, 0.12)] + [(*hand, 0.045, 0.045, 0.055) for _, hand in (right, left)]
    if kind in ("bishop", "saint"):
        head.append((0.015, -0.085, 1.575, 0.052, 0.045, 0.09))
    if kind == "nun":
        head += [cap(0.015, 0.03, 1.71, 0.015, 0.07, 1.36, 0.115, 0.15), cap(0.015, -0.01, 1.53, 0.01, -0.06, 1.4, 0.07, 0.085)]
    if kind == "bishop":
        head += [cap(0.015, 0, 1.78, 0.015, 0, 1.87, 0.1, 0.08), cap(0.015, 0, 1.87, 0.015, 0, 2.02, 0.08, 0.018)]
    if kind == "saint":
        head.append((-0.14, -0.24, 1.1, 0.085, 0.04, 0.11))                                           # book
    if kind == "madonna":
        head += [(-0.17, -0.2, 1.33, 0.07, 0.065, 0.12), (-0.16, -0.22, 1.5, 0.055, 0.06, 0.068), cap(-0.1, -0.22, 1.38, 0.0, -0.25, 1.47, 0.028, 0.022), cap(0.015, 0, 1.8, 0.015, 0, 1.87, 0.075, 0.09)]
    with k.at(x, y, z, yaw=yaw, scale=h / 1.8), k.nocollide():
        if s < 0:
            body, head = ([mirror(q) for q in part] for part in (body, head))
        with k.use(robe):
            k.blobs(body, 0.035, 0.45, tris=tris * 0.68, folds=True)
        if k.lod:
            return
        with k.use(stone):
            k.blobs(head, 0.028, 0.5, tris=tris * 0.32)
            if kind == "angel":
                wing = [(0.05, 1.38), (0.2, 1.62), (0.42, 1.86), (0.58, 1.8), (0.66, 1.5), (0.62, 1.12), (0.5, 0.74), (0.4, 0.7), (0.3, 0.95), (0.14, 1.12)]
                for q in (-1, 1):
                    with k.at(0, 0.13, 0, yaw=-14 * q):
                        w = [(q * a, b) for a, b in wing]
                        plane(k, w, 0.0); plane(k, w, 0.03, back=True)
                        s8.relief(k, [(q * a, b) for a, b in ((0.05, 1.38), (0.2, 1.62), (0.42, 1.86), (0.58, 1.8), (0.4, 1.66), (0.24, 1.42), (0.14, 1.25))], 0.05)
        if kind in ("bishop", "monk") or kind == "madonna":
            with k.use(iron):
                if kind == "bishop":
                    a = s * -0.38
                    k.beam((a, -0.19, 0.0), (a, -0.19, 2.0), 0.03, caps=False)
                    ring_ = rounded(a, 2.1, 0.22, 0.22, 9).difference(rounded(a, 2.1, 0.13, 0.13, 7))
                else:
                    ring_ = rounded(0.015 * s, 1.84, 0.34, 0.3, 11).difference(rounded(0.015 * s, 1.84, 0.29, 0.25, 11))
                q = -0.19 if kind == "bishop" else 0.1
                plane(k, ring_, q); plane(k, ring_, q + 0.01, back=True)


def mirror(q):
    """A soft shape of blobs() on the other side of x = 0."""
    return ("cap", -q[1], q[2], q[3], -q[4], *q[5:]) if q[0] == "cap" else (-q[0], *q[1:])


def wreath(k, x, z, r, d=0.14, n=26, y=0.0, t=0.28):
    """Round wreath of leaves on a wall: a ring with a toothed outer and inner edge. r: outer radius, t: its thickness as a share of r."""
    if k.lod:
        return
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    edge = lambda q, e: Polygon([(x + r * (q + e * (-1) ** i) * math.cos(w), z + r * (q + e * (-1) ** i) * math.sin(w)) for i, w in enumerate(a)])
    s8.relief(k, edge(0.96, 0.04).difference(edge(1 - t, 0.03)), d, y)
    s8.relief(k, rounded(x, z, 2 * r * (1 - t * 0.28), 2 * r * (1 - t * 0.28), n // 2).difference(rounded(x, z, 2 * r * (1 - t * 0.72), 2 * r * (1 - t * 0.72), n // 2)), d + 0.05, y)


def festoon(k, x, z, w, drop, d=0.14, t=0.2, y=0.0, n=9, ribbons=True):
    """Garland of leaves and fruit between two points at the height z, w apart: lumps along a hanging line, thickest in the middle, with ribbons at its ends."""
    if k.lod:
        return
    q = np.linspace(-1, 1, 2 * n + 1)
    mid = [(x + w / 2 * a, z - drop * (1 - a * a)) for a in q]
    half = [t * (0.45 + 0.55 * (1 - a * a)) * (1.0 if i % 2 else 0.72) for i, a in enumerate(q)]
    shape = [(a, b - h) for (a, b), h in zip(mid, half)] + [(a, b + h * 0.8) for (a, b), h in zip(mid[::-1], half[::-1])]
    s8.relief(k, Polygon(shape).buffer(0), d, y)
    for s in (-1, 1) if ribbons else ():
        e = x + s * w / 2
        s8.relief(k, [(e - t * 0.4, z + t * 0.4), (e - t * 0.2, z - drop * 0.9), (e - t * 0.55, z - drop * 1.25), (e + t * 0.45, z - drop * 1.25), (e + t * 0.2, z - drop * 0.9), (e + t * 0.4, z + t * 0.4)], d * 0.8, y)


def scene(k, people, res=0.05, tris=900, mat=None):
    """Relief with figures on a wall: people = [(x, z, height, pose, side)], half sunk into the wall. pose: stand, kneel, rise (on a cloud, arms spread). side: 1 looks to the right, -1 to the left."""
    if k.lod:
        return
    cap = lambda *a: ("cap", *a)
    body = []
    for x, z, h, pose, s in people:
        f = lambda *p: [x + s * p[0] * h, p[1] * h, z + p[2] * h, *([] if len(p) < 4 else [p[3] * h])]
        c = lambda a, b, r0, r1: cap(*f(*a), *f(*b), r0 * h, r1 * h)
        if pose == "kneel":
            body += [c((-0.12, 0, 0.62), (-0.16, 0, 0.3), 0.15, 0.17), c((-0.14, 0, 0.2), (0.2, -0.02, 0.16), 0.17, 0.13), c((-0.2, 0, 0.12), (-0.5, 0, 0.06), 0.13, 0.08), c((-0.06, -0.06, 0.66), (0.22, -0.08, 0.56), 0.065, 0.05),
                     (*f(-0.06, -0.02, 0.88), 0.09 * h, 0.09 * h, 0.11 * h)]
        elif pose == "rise":
            body += [c((0, 0, 0.72), (0, 0, 0.5), 0.11, 0.13), c((0, 0, 0.45), (0.03, 0, 0.1), 0.15, 0.17), c((0.1, -0.02, 0.76), (0.42, -0.05, 0.8), 0.06, 0.045), c((-0.1, -0.02, 0.76), (-0.42, -0.05, 0.84), 0.06, 0.045),
                     (*f(0, -0.02, 0.96), 0.075 * h, 0.075 * h, 0.095 * h), *[(*f(a, 0.02, b), 0.15 * h, 0.1 * h, 0.1 * h) for a, b in ((-0.5, 0.12), (-0.26, 0.0), (0.02, -0.05), (0.3, 0.0), (0.52, 0.14))]]
        else:
            body += [c((0, 0, 0.78), (0, 0, 0.5), 0.1, 0.11), c((0, 0, 0.45), (-0.04, 0, 0.05), 0.12, 0.15), c((0.06, -0.04, 0.78), (0.24, -0.07, 0.66), 0.055, 0.045), (*f(0.03, -0.02, 0.96), 0.07 * h, 0.07 * h, 0.09 * h)]
    with k.nocollide(), k.use(mat) if mat else contextlib.nullcontext():
        k.blobs(body, res, 0.35, tris=tris)


def volute(k, x, z, r, d, s=1, y=0.0, n=14):
    """Ring of a rolled-up frame (a round lobe with a hole) on a wall."""
    if k.lod:
        return
    s8.relief(k, rounded(x, z, 2 * r, 2 * r, n).difference(rounded(x, z, 1.05 * r, 1.05 * r, 8)), d, y)


# ---- iron --------------------------------------------------------------------------------------------------------------------------------

def rail(k, path, h, z=0.0, bars="bars", top="iron", t=0.05, both=True):
    """Iron railing along a level path: bars as a sheet of the material `bars` (pattern "lattice") seen from both sides, with a real handrail at the nearest level."""
    if k.lod == 2 or h < k.min:
        return
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L:
            q = [[0, 0, 0], [L, 0, 0], [L, 0, h], [0, 0, h]]
            uv = [[0, 0], [L, 0], [L, h], [0, h]]
            with k.use(bars):
                k.mesh(q, [[0, 1, 2], [0, 2, 3]], uv)
                if both:
                    k.mesh(q, [[2, 1, 0], [3, 2, 0]], uv)
            if not k.lod and top:
                with k.use(top):
                    k.box(L + t, t, t, L / 2, 0, h - t, bottom=True)


def bars(k, path, h, z=0.0, step=0.15, w=0.032, tip=0.13, rails=(0.18, 0.82), posts=(), mat="iron", sheet="bars"):
    """Fence of upright iron bars with points: thin faces that are seen from both sides at the nearest level, a sheet of the material `sheet` (pattern "lattice") farther away. rails: heights of the level bars as shares
    of h; posts: thicker bars with a ball, as shares of each side of the path."""
    if k.lod:
        rail(k, path, h, z, sheet, top=None)
        return
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L, k.use(mat):
            f = []
            for x in spread(0, L, max(1, round(L / step))):
                f.append([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h - tip), (x + w * 0.9, h - tip * 0.8), (x, h), (x - w * 0.9, h - tip * 0.8), (x - w / 2, h - tip)])
            for p in f:
                plane(k, p, 0.0); plane(k, p, 0.002, back=True)
            for r in rails:
                k.box(L, 0.03, 0.05, L / 2, 0, h * r, bottom=True)
            for t in posts:
                k.box(0.07, 0.07, h * 1.12, L * t, 0, 0); k.lathe([(0.03, h * 1.12), (0.07, h * 1.16), (0, h * 1.24)], 5, L * t, 0, crease=70)


def balcony(k, x, z, w, d=0.9, h=1.0, t=0.22, slab="trim", consoles=0, drop=0.9, cw=0.26, bars="bars", iron="iron"):
    """Balcony on a wall: slab whose upper side lies at z, iron railing on three sides, scrolled consoles under it."""
    if k.lod == 2:
        return
    with k.use(slab):
        k.box(w, d, t, x, -d / 2, z - t, bottom=True)
        if consoles and not k.lod:
            for i in range(consoles):
                cx = x - w / 2 + cw + (w - 2 * cw) * (i / (consoles - 1) if consoles > 1 else 0.5)
                a, b = cx - cw / 2, cx + cw / 2
                side = [(0, z - t - drop), (-d * 0.22, z - t - drop * 0.8), (-d * 0.35, z - t - drop * 0.4), (-d * 0.8, z - t - drop * 0.2), (-d * 0.85, z - t)]
                v = [q for y, u in side for q in ([a, y, u], [b, y, u])]
                s8.smooth(k, v, [f for j in range(0, 2 * len(side) - 2, 2) for f in ([j, j + 1, j + 3], [j, j + 3, j + 2])])
                k.face([[b, y, u] for y, u in side][::1] + [[b, 0, z - t]]); k.face(([[a, y, u] for y, u in side] + [[a, 0, z - t]])[::-1])
    e = 0.05
    rail(k, [(x - w / 2 + e, 0), (x - w / 2 + e, -d + e), (x + w / 2 - e, -d + e), (x + w / 2 - e, 0)], h, z, bars, iron)


def ironwork(k, x0, x1, z0, z1, y, mat="scrolls", both=True):
    """Field of wrought iron (material with pattern "lattice" and scrolls=True) in front of a wall, a door or in a railing."""
    if k.lod == 2:
        return
    with k.use(mat):
        shape = s8.box_poly(x0, z0, x1, z1)
        plane(k, shape, y, (x0, z0))
        if both:
            plane(k, shape, y + 0.004, (x0, z0), back=True)


def pipe(k, x, z0, z1, y=-0.13, r=0.065, mat="zinc", head=True):
    """Rain pipe down a wall, with a box at its upper end."""
    if k.lod == 2:
        return
    with k.use(mat), k.nocollide():
        k.lathe([(r, z0), (r, z1)], 5 if not k.lod else 4, x, y, crease=80)
        if head and not k.lod:
            k.box(0.34, 0.26, 0.28, x, y, z1, bottom=True)


def flag(k, x, z, stripes, length=3.2, lean=48, y=0.0, wide=1.15, drop=1.9, iron="iron"):
    """Pole that leans out of a wall, with a flag that hangs without wind. stripes: materials from the tip of the pole inwards."""
    if k.lod == 2:
        return
    c, s_ = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    at = lambda t: (y - length * c * t, z + length * s_ * t)
    with k.nocollide():
        with k.use(iron):
            (ya, za), (yb, zb) = at(0), at(1)
            k.beam((x, ya, za), (x, yb, zb), 0.055)
        n = len(stripes)
        t = [1 - wide / length * i / n for i in range(n + 1)]
        for i, mat in enumerate(stripes):
            (ya, za), (yb, zb) = at(t[i]), at(t[i + 1])
            fold = (0.0, 0.11, -0.05, 0.08, -0.03)
            pa, pb = fold[i % 5], fold[(i + 1) % 5]
            a0, b0, a1, b1 = (x, ya, za), (x, yb, zb), (x + pa, ya + 0.25 * (yb - ya), za - drop * 0.96), (x + pb, yb, zb - drop)        # the free edge hangs in folds
            with k.use(mat):
                k.face([a0, b0, b1, a1]); k.face([a1, b1, b0, a0])


def awning(k, x, w, z, d=0.8, drop=0.42, valance=0.24, y=0.0, mat="awning"):
    """Sloping cloth over a shop window with a hanging strip, seen from above and from below."""
    if k.lod == 2:
        return
    a, b, zz = x - w / 2, x + w / 2, z - drop
    with k.use(mat), k.nocollide():
        top = [(a, y - d, zz), (b, y - d, zz), (b, y, z), (a, y, z)]
        front = [(a, y - d, zz - valance), (b, y - d, zz - valance), (b, y - d, zz), (a, y - d, zz)]
        for f in (top, front, [(a, y, z), (a, y, zz), (a, y - d, zz)], [(b, y, zz), (b, y, z), (b, y - d, zz)]):
            k.face(f); k.face(f[::-1])


def spots(k, xs, z, y=-0.34, mat="lampblack"):
    """Small floodlights that stand on a ledge."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        for x in xs:
            k.box(0.34, 0.26, 0.2, x, y, z, bottom=True)


# ---- shops -------------------------------------------------------------------------------------------------------------------------------

def shop(k, x0, x1, z0, z1, n=2, transom=None, depth=0.3, glass="shop", frame="gold", bar=0.09, door=None, doormat="door", foot=0.35):
    """What fills the opening of a shop front in the wall frame (the wall itself must leave it out with fill "open"): panes with a frame, n parts, a level bar at height `transom`,
    a low foot; door: number of the part that is a door down to the ground."""
    w = (x1 - x0) / n
    y = depth if not k.lod else -0.05
    for i in range(n):
        a, b = x0 + w * i, x0 + w * (i + 1)
        low = z0 if i == door else z0 + foot
        with k.use(doormat if i == door else glass):
            top = transom if i == door and transom else z1
            plane(k, s8.box_poly(a, low, b, top), y, (a, low), k.rng.random())
        if i == door and transom:
            with k.use(glass):
                plane(k, s8.box_poly(a, transom, b, z1), y, (a, transom), k.rng.random())
        if i != door and not k.lod and foot:
            with k.use(frame):
                k.box(w, 0.12, foot, (a + b) / 2, y - 0.05, z0)
    if k.lod:
        return
    with k.use(frame):
        for i in range(n + 1):
            c = min(max(x0 + w * i, x0 + bar / 2), x1 - bar / 2)
            k.box(bar, 0.1, z1 - z0, c, y - 0.05, z0, top=False)
        for zz in [z1 - bar, *([transom] if transom else [])]:
            k.box(x1 - x0, 0.1, bar, (x0 + x1) / 2, y - 0.05, zz, bottom=True)


def wall_lamp(k, x, z, y=0.0, s=1.0, iron="iron", glow="lantern", power=5.0):
    """Lantern on an iron arm beside a door."""
    if k.lod == 2:
        return
    with k.nocollide(), k.at(x, y - 0.42 * s, z):
        with k.use(iron):
            if not k.lod:
                k.box(0.2 * s, 0.1 * s, 0.6 * s, 0, 0.36 * s, -0.55 * s); k.beam((0, 0.36 * s, -0.3 * s), (0, 0, -0.08 * s), 0.07 * s, caps=False)
            k.lathe([(0.21 * s, 0.5 * s), (0.08 * s, 0.68 * s), (0, 0.8 * s)], 6, crease=5)
        with k.use(glow):
            k.lathe([(0.1 * s, 0), (0.19 * s, 0.5 * s)], 6, crease=5)
    if power:
        k.lamp(x, y - 0.8 * s, z + 0.2, power)


# ---- roofs and yards ---------------------------------------------------------------------------------------------------------------------

def inner(ring, d):
    """Ring moved inwards, side i (from corner i to the next) by d[i] metres; the number of corners stays."""
    p = np.asarray(ring, float)
    n = len(p)
    d = [float(d)] * n if np.isscalar(d) else list(d)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        nu, nv = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        A = np.array([nu, nv])
        if abs(np.linalg.det(A)) < 0.05:                            # the wall goes straight on
            out.append(tuple(b + nu * (d[i - 1] + d[i]) / 2))
        else:
            out.append(tuple(np.linalg.solve(A, [nu @ b + d[i - 1], nv @ b + d[i]])))
    return out


def roof(k, ring, z0, d, z1, yards=(), mat="roof", flat=None):
    """Slopes from the ring at z0 up to the ring moved inwards by d (one number for each side, 0 at a neighbour) at z1, and a level part with holes over the yards."""
    top = inner(ring, d)
    with k.use(mat):
        s8.skirt(k, ring, z0, top, z1)
    with k.use(flat or mat):
        g = Polygon(top).buffer(0)
        for y in yards:
            g = g.difference(Polygon(y))
        for q in _parts(g):
            k.flat(q, z1)
    return top


def yard(k, ring, z1, rows, step=3.0, mat="yard", w=1.1, h=1.8, z0=-0.5, glass="glass"):
    """Walls around a yard, seen from inside."""
    c = [tuple(q) for q in orient(Polygon(ring), -1).exterior.coords]
    for p, q in zip(c[:-1], c[1:]):
        plain(k, p, q, z1, max(1, round(math.dist(p, q) / step)), rows, w, h, z0, mat, glass)


def chimneys(k, spots, z, h=1.6, w=0.7, d=1.4, mat="chimney"):
    if k.lod == 2:
        return
    with k.use(mat):
        for x, y, *a in spots:
            with k.at(x, y, z, yaw=a[0] if a else 0):
                k.box(d, w, h); k.box(d + 0.16, w + 0.16, 0.14, z=h - 0.2, bottom=True)


# ---- churches ----------------------------------------------------------------------------------------------------------------------------

def ball_cross(k, x, y, z, h, r, gold="gold", iron=None):
    """Ball and cross on the tip of a tower."""
    with k.use(gold), k.nocollide():
        if k.lod < 2:
            k.sphere(r, x, y, z + r, n=8)
        t = max(0.07, h * 0.035)
        with k.use(iron or gold):
            k.box(t * (1 + k.lod), t * (1 + k.lod), h, x, y, z + (2 * r if k.lod < 2 else 0))
            k.box(h * 0.5, t * (1 + k.lod), t * (1 + k.lod), x, y, z + 2 * r + h * 0.6, bottom=True)


def gable_roof(k, x0, x1, y0, y1, z, h, over=0.35, hip=0.0, mat="roof", ends=None):
    """Saddle roof with the ridge along y over a rectangle; hip: how far the ridge ends before y1 (sloping end)."""
    c, w = (x0 + x1) / 2, (x1 - x0) / 2
    g = h / w
    e = z - over * g
    with k.use(mat):
        k.face([[x1 + over, y0, e], [x1 + over, y1 + (over if hip else 0), e], [c, y1 - hip, z + h], [c, y0, z + h]])
        k.face([[x0 - over, y1 + (over if hip else 0), e], [x0 - over, y0, e], [c, y0, z + h], [c, y1 - hip, z + h]])
        if hip:
            k.face([[x1 + over, y1 + over, e], [x0 - over, y1 + over, e], [c, y1 - hip, z + h]])
    if ends:
        with k.use(ends):
            k.face([[x0, y0, z], [x1, y0, z], [c, y0, z + h]])
            if not hip:
                k.face([[x1, y1, z], [x0, y1, z], [c, y1, z + h]])


# ---- export ------------------------------------------------------------------------------------------------------------------------------

def place(ident, e, n, front, r=60):
    """The site and the outline of a building of the map in the local frame."""
    s = Site(e, n, front)
    return s, s.outline(ident)


APART = 0.012                                                      # metres


def apart(build):
    """The same model, where no two faces of different materials lie in one plane: they would flicker. Of two that do, the one that was built later moves APART outwards."""
    def moved(k):
        build(k)
        if k.lod == 2:
            return
        v, n, uv, aux, f, m, s = k.arrays()
        t = v[f]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        face = c / np.linalg.norm(c, axis=1)[:, None]
        d = (face * t[:, 0]).sum(1)
        pairs = []
        group = np.unique(np.round(face * 60).astype(int), axis=0, return_inverse=True)[1].ravel()
        order = np.lexsort((d, group))
        for w in np.split(order, np.flatnonzero((np.diff(group[order]) != 0) | (np.diff(d[order]) > 0.004)) + 1):
            if len(np.unique(m[w])) < 2:
                continue
            axis = np.abs(face[w[0]]).argmax()
            flat = shapely.polygons(np.delete(t[w], axis, axis=2))
            a, b = shapely.STRtree(flat).query(flat, predicate="intersects")
            a, b = a[(w[a] < w[b]) & (m[w[a]] != m[w[b]])], b[(w[a] < w[b]) & (m[w[a]] != m[w[b]])]
            big = shapely.area(shapely.intersection(flat[a], flat[b])) > 0.0005
            pairs += zip(w[b[big]], w[a[big]])
        up = np.zeros(len(f), int)
        for later, first in sorted(pairs):
            up[later] = max(up[later], up[first] + 1)
        on = np.flatnonzero(up)
        if len(on):
            q = f[on].ravel()
            f[on] = np.arange(len(q)).reshape(-1, 3) + len(v)
            k.v, k.n, k.uv, k.aux = [v, v[q] + np.repeat(face[on] * (up[on] * APART)[:, None], 3, axis=0)], [n, n[q]], [uv, uv[q]], [aux, aux[q]]
            k.f, k.m, k.solid, k.count = [f], [m], [s], len(v) + len(q)
            print(f"apart: {len(on)} triangles of level {k.lod} moved out of the plane of another material")
    return moved


def publish(name, build, thin=True, **options):
    """Export: windows of level 2 are lit one by one, and what nobody can see is left out of level 0."""
    options.setdefault("rays", RAYS)
    options.setdefault("smallest", SMALLEST)
    b = lit_windows(apart(build))
    s8.export(name, seen_only(b) if thin else b, **options)


def main(name, build, argv, **options):
    """Command line of all scripts of the group:  <script>  exports;  <script> preview out.png  makes six views;
    <script> views out.png eye at fov [eye at fov ...] [lod=n] [size=900x700] [sun=azimuth,height] [night=1]  makes these views (eye and at: x,y,z);
    <script> beside out.png photo eye_x,eye_y,eye_z at_x,at_y,at_z fov [x0,y0,x1,y1] [lod=n]  puts the model beside a photograph, seen from the same place."""
    _kit.MIN_SIZE = (_kit.MIN_SIZE[0], options.get("smallest", SMALLEST), _kit.MIN_SIZE[2])
    if argv[1:2] == ["preview"]:
        lod = int(argv[3]) if len(argv) > 3 else 0
        _kit.preview(apart(build), argv[2], lod=lod)
    elif argv[1:2] == ["views"]:
        num = lambda t: tuple(float(q) for q in t.split(","))
        opt = dict(a.split("=") for a in argv[3:] if "=" in a)
        w = [a for a in argv[3:] if "=" not in a]
        _kit.preview(apart(build), argv[2], views=[(num(w[i]), num(w[i + 1]), float(w[i + 2])) for i in range(0, len(w), 3)], size=tuple(int(q) for q in opt.get("size", "900x700").split("x")),
                     lod=int(opt.get("lod", 0)), sun=num(opt["sun"]) if "sun" in opt else (215, 38), night="night" in opt)
    elif argv[1:2] == ["beside"]:
        num = lambda t: tuple(float(q) for q in t.split(","))
        extra = [a for a in argv[7:] if "=" not in a]
        kw = dict(a.split("=") for a in argv[7:] if "=" in a)
        compare(build, argv[2], argv[3], num(argv[4]), num(argv[5]), float(argv[6]), crop=num(extra[0]) if extra else None, height=int(kw.get("height", 800)), lod=int(kw.get("lod", 0)),
                sun=num(kw["sun"]) if "sun" in kw else (215, 38))
    else:
        publish(name, build, **options)
