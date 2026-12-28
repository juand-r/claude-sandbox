"""Parts that the well-known buildings of the theatre and synagogue quarter share (operetta_theatre, kazinczy_synagogue, rumbach_synagogue, parizsi_nagyaruhaz, drechsler_palace, urania, terezvaros_church,
mai_mano_house, madach_theatre).

All functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall face lies in y = 0.
Windows, hoods, columns, balusters and the smaller file come from shared_group8.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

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
