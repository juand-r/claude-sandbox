"""Parts that the well-known buildings of the theatre and synagogue quarter share (operetta_theatre, kazinczy_synagogue, rumbach_synagogue, parizsi_nagyaruhaz, drechsler_palace, urania, terezvaros_church,
mai_mano_house, madach_theatre).

All functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall face lies in y = 0.
Windows, hoods, columns, balusters and the smaller file come from shared_group8.
"""
import contextlib
import math

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

from kit.kit import _earcut, _parts
from landmarks import shared_group8 as s8


def arc(cx, cz, rx, rz, a0, a1, n):
    """Points (x, z) on an ellipse from angle a0 to a1 in degrees, 0 = right, 90 = top."""
    return [(cx + rx * math.cos(t), cz + rz * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]


def arch_line(cx, z0, spring, r, n, rz=None):
    """Outline of a round-headed opening as an open line: up the right side, over the arch, down the left side."""
    return [(cx + r, z0), *arc(cx, spring, r, rz or r, 0, 180, n), (cx - r, z0)]


def splay(k, outer, inner, y0, y1):
    """Slanting reveal between two lines (x, z) with the same number of points, the outer one in the plane y0, the inner one in y1. Lines run counter-clockwise seen from the front."""
    for a, b, c, d in zip(outer[:-1], outer[1:], inner[1:], inner[:-1]):
        k.face([[a[0], y0, a[1]], [b[0], y0, b[1]], [c[0], y1, c[1]], [d[0], y1, d[1]]])


def moulding(k, line, profile):
    """Moulding along a line (x, z) in the plane of the wall. profile: [(distance from the line to its left side, how far it stands out), ...]; the left side is the outside of an arch that runs from
    right to left."""
    p = np.asarray(line, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]])                      # left of the direction of the line
    at = []
    for i in range(len(p)):
        a, b = nrm[max(i - 1, 0)], nrm[min(i, len(nrm) - 1)]
        m = a + b
        at.append(-m / (m @ a) if m @ a > 0.3 else -a)
    at = -np.array(at)
    rows = [np.column_stack([p[:, 0] + at[:, 0] * o, np.full(len(p), -h), p[:, 1] + at[:, 1] * o]) for o, h in profile]
    v = np.concatenate(rows)
    m = len(p)
    f = []
    for r in range(len(rows) - 1):
        for i in range(m - 1):
            a, b, c, e = r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i
            f += [[a, b, c], [a, c, e]]
    f = np.array(f)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if n[:, 1].sum() > 0:                                           # must look towards the viewer (-y)
        f = f[:, ::-1]
    s8.smooth(k, v, f)


def swag(k, x0, x1, z, drop, w=0.16, d=0.1, n=8):
    """Garland that hangs from (x0, z) to (x1, z)."""
    if k.lod:
        return
    t = np.linspace(0, 1, n + 1)
    x = x0 + (x1 - x0) * t
    low = z - 4 * drop * t * (1 - t)
    thick = w * (0.45 + 1.1 * np.sin(math.pi * t))
    s8.relief(k, [*zip(x, low - thick / 2), *zip(x[::-1], (low + thick / 2)[::-1])], d)


def oval(k, x, z, rx, rz, d, n=12, y=0.0):
    s8.relief(k, [(x + rx * math.cos(a), z + rz * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]], d, y)


def oval_ring(k, x, z, rx, rz, w, d, n=14):
    """Oval or round frame, w metres wide."""
    ring = lambda q: Polygon([(x + (rx + q) * math.cos(a), z + (rz + q) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]])
    s8.relief(k, ring(w).difference(ring(0)), d)


def cartouche(k, x, z, w, h, d=0.14, shield=None):
    """Shield with volutes: a wavy plate, an oval boss on it. shield: material of the boss."""
    if k.lod:
        return
    a, b = w / 2, h / 2
    pts = [(0, -b), (a * 0.55, -b * 0.62), (a * 0.8, -b * 0.3), (a, 0.05 * b), (a * 0.78, b * 0.35), (a * 0.95, b * 0.72), (a * 0.45, b * 0.8), (0, b)]
    s8.relief(k, [(x + p, z + q) for p, q in pts] + [(x - p, z + q) for p, q in pts[-2:0:-1]], d)
    with k.use(shield) if shield else k.at():
        oval(k, x, z + 0.05 * h, a * 0.52, b * 0.5, d * 0.6, 10, y=-d)


def scroll_console(k, x, z, w, h, d):
    """Bracket with a rolled top and a thin foot: top at z + h. Wall frame."""
    if k.lod == 2 or k.small(w, h, d):
        return
    if k.lod == 1:
        k.box(w, d * 0.7, h, x, -d * 0.35, z)
        return
    side = [(0, 0), (-0.28, 0.03), (-0.4, 0.22), (-0.34, 0.45), (-0.55, 0.62), (-0.95, 0.72), (-1, 0.9), (-0.92, 1), (0, 1)]
    v = [[q, d * o, z + h * u] for o, u in side for q in (x - w / 2, x + w / 2)]
    m = len(side)
    s8.smooth(k, v, [t for i in range(m - 1) for t in ([2 * i, 2 * i + 3, 2 * i + 2], [2 * i, 2 * i + 1, 2 * i + 3])])
    for q, s in ((x - w / 2, 1), (x + w / 2, -1)):
        pts = [[q, d * o, z + h * u] for o, u in side]
        k.face(pts if s > 0 else pts[::-1])


def cut(poly, *holes):
    """Footprint without the courtyards."""
    g = poly
    for h in holes:
        g = g.difference(h if isinstance(h, shapely.Geometry) else Polygon(h))
    return g


def block(k, poly, z0, z1, wall, roof, bottom=False):
    """Simple part of a building behind the front: walls and a flat roof."""
    with k.use(wall):
        k.prism(poly, z0, z1, top=False, bottom=bottom)
    with k.use(roof):
        k.flat(poly, z1)


def yard_wall(k, p, q, z0, z1, rows, step=3.2, w=1.1, h=1.8, wall="yard", depth=0.2):
    """Plain wall to a courtyard with rows of windows (rows: heights of the sills)."""
    with k.along(p, q) as L, k.use(wall):
        n = max(1, round(L / step))
        ops = [s8_rect(L * (i + 0.5) / n, z, w, h) for i in range(n) for z in rows] if k.lod < 2 and L > 1.6 else []
        s8.wall(k, L, z1 - z0, ops, depth, 0, z0)


def s8_rect(x, z, w, h, fill="window"):
    return Polygon([(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]), fill


@contextlib.contextmanager
def keep(k):
    """Inside this block small parts are drawn on the far levels too (for a cornice made of two faces, for example)."""
    old, k.min = k.min, 0.0
    yield
    k.min = old


def panes(k, places, y, mat="glass"):
    """Plain rectangles before a wall instead of windows, for the far level. places: [(middle, foot, width, height), ...]"""
    with k.use(mat):
        for x, z, w, h in places:
            k.face([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)])


def slope(k, pts):
    """One plane of a roof given by three or more corners, turned so that it looks upwards."""
    p = np.asarray(pts, float)
    n = np.zeros(3)
    for a, b in zip(p, np.roll(p, -1, 0)):
        n += np.cross(a, b)
    k.face(p if n[2] > 0 else p[::-1])


def skylights(k, a, b, c, places, w=0.8, h=1.2, mat="skylight"):
    """Windows that lie in a roof plane. a: corner at the eave, b: along the eave, c: up the slope (unit vectors are made); places: [(along, up), ...] in metres."""
    if k.lod:
        return
    a, u, v = np.asarray(a, float), np.asarray(b, float) - a, np.asarray(c, float) - a
    u /= np.linalg.norm(u)
    v = v - (v @ u) * u
    v /= np.linalg.norm(v)
    n = np.cross(u, v)
    n = n if n[2] > 0 else -n
    with k.use(mat):
        for s, t in places:
            m = a + u * s + v * t + n * 0.06
            q = [m - u * w / 2, m + u * w / 2, m + u * w / 2 + v * h, m - u * w / 2 + v * h]
            k.face(q if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) > 0 else q[::-1])


def gothic(cx, z0, spring, a, rise, n=6):
    """Outline of an opening with a slightly pointed arch: half width a, the arch rises by `rise` above the height `spring`."""
    c = (rise * rise - a * a) / (2 * a)                              # centres of the two arcs lie c behind the middle
    r, top = a + c, math.degrees(math.atan2(rise, c))
    right = [(cx - c + r * math.cos(t), spring + r * math.sin(t)) for t in np.radians(np.linspace(0, top, n + 1))]
    return Polygon([(cx + a, z0), *right, *[(2 * cx - x, z) for x, z in right[-2::-1]], (cx - a, z0)])


def round_top(cx, z0, w, h, n=6):
    """Outline of a shape with a round top."""
    return Polygon([(cx - w / 2, z0), (cx + w / 2, z0), *arc(cx, z0 + h - w / 2, w / 2, w / 2, 0, 180, n)])


def ribbed_arch(k, cx, z, r0, r1, d, n, a0=0, a1=180, share=0.8, mats=None, cut=None):
    """Arch or ring made of single ribs (gadroons). mats: materials that alternate; cut: shape that the ribs must not leave."""
    step = (a1 - a0) / n
    for i in range(n):
        m, h = a0 + step * (i + 0.5), step * share / 2
        p = Polygon([*arc(cx, z, r1, r1, m - h, m + h, 2), *arc(cx, z, r0, r0, m + h, m - h, 1)])
        p = p.intersection(cut) if cut is not None else p
        if p.is_empty or p.area < 0.2 * h * r0 * 0.02:
            continue
        with k.use(mats[i % len(mats)]) if mats else k.at():
            s8.relief(k, p, d)


CLEAR = 0.06                                   # metres from a raised part to the edge of the plain wall beside it


def plane(k, shape, y=0.0):
    """A shape in x, z as one surface in the plane y that looks to the outside."""
    for p in _parts(shape):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v)


def around(shape, more=0.0):
    """Outline of a raised part with the margin that stays free round it. more: further metres, for the piece of wall under it."""
    return shape.buffer(CLEAR + more, join_style=3)


def plain_wall(k, whole, raised, material, pieces=(), margin="stone"):
    """Plain wall of `material` in the shape `whole` between raised parts (outlines `raised`), with every corner in the open; the strip round the raised parts gets the material `margin`.
    The light is baked for each corner: a corner under a frame or behind a moulding sees no sky, and its dark runs across the whole wall in streaks. pieces: walls that exist already."""
    covered = shapely.union_all(raised)
    with k.use(material):
        plane(k, whole.difference(around(covered)))
    with k.use(margin):
        plane(k, around(covered, 0.02).intersection(whole).difference(shapely.union_all(list(pieces))))


def pieced_wall(k, whole, groups, covered, material, depth, **how):
    """Wall with openings in the shape `whole`, divided so that no corner of its plain part lies behind something raised (see plain_wall).
    groups: [(outline of openings together with their raised frame, [openings]), ...]; covered: outlines of further raised parts; how: as for k.wall."""
    pieces = []
    for shape, openings in groups:
        piece = around(shape, 0.02).intersection(whole).difference(shapely.union_all(pieces))
        with k.use(material):
            k.wall(1, 1, openings, depth, outline=piece, **how)
        pieces.append(piece)
    plain_wall(k, whole, [shape for shape, _ in groups] + list(covered), material, pieces, margin=material)


def text_on_wall(k, words, height, x, z, d=0.0, gap=0.19):
    """Letters that belong to the architecture (carved or of ceramic), flat, d metres in front of the wall and centred on x. Hebrew runs from right to left."""
    if k.lod == 2:
        return
    if any("\u0590" < c < "\u05ff" for c in words):
        words = words[::-1]
    for g in s8.letters(words, height, gap=gap):
        g = shapely.affinity.translate(g, x, z)
        if k.lod == 1:
            g = shapely.box(*g.bounds)
        for p in shapely.get_parts(g):
            v, f = s8._earcut(p)
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)


def walls(k, path, z0, z1, openings=(), depth=0.25, **how):
    """Walls along a path of points (x, y), outside on its right. openings: {number of the piece: [openings in the frame of that piece]}"""
    for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
        with k.along(a, b) as L:
            ops = dict(openings).get(i, ()) if openings else ()
            k.wall(L, z1 - z0, ops, depth, 0, z0, **how)


def rounded(a, corner, b, r, n=6):
    """Path a -> corner -> b with a rounded corner: the points of the arc with both ends."""
    a, c, b = (np.asarray(p, float) for p in (a, corner, b))
    u, v = (a - c) / np.linalg.norm(a - c), (b - c) / np.linalg.norm(b - c)
    half = math.acos(np.clip(u @ v, -1, 1)) / 2
    t = r / math.tan(half)
    m = c + (u + v) / np.linalg.norm(u + v) * r / math.sin(half)
    p, q = c + u * t, c + v * t
    a0, a1 = math.atan2(*(p - m)[::-1]), math.atan2(*(q - m)[::-1])
    turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return [tuple(m + r * np.array([math.cos(a0 + turn * i / n), math.sin(a0 + turn * i / n)])) for i in range(n + 1)]
