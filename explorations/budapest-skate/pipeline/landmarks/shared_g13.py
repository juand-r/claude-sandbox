"""Parts shared by the landmarks of group 13 (Museum of Applied Arts, Technical University, west Buda): ornaments laid on roofs and domes as real
geometry, hipped roofs of any plan, tree-like ceramic ornament, octagonal roofs, windows in rows, railings, and the writing of the files.

Wall frames as in the kit: x along the wall, z up, -y outside.
"""
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box as B

import kit.kit
from kit.kit import _earcut, _parts
from shared_lipotvaros import plate2, poly_face, quads, stamp, sweep, tris, write as _write

ROOT = Path(__file__).resolve().parents[2]


def place(key):
    """Origin, front, ground and replaced buildings of a landmark from docs/landmarks.json, as keywords for export()."""
    d = json.loads((ROOT / "docs" / "landmarks.json").read_text())
    d = d.get("landmarks", d)[key]
    return dict(e=d["e"], n=d["n"], front=d["front"], ground=d["ground"], replaces=list(d["replaces"]))


def write(name, build, drop=(), also=(), **kw):
    """Writes the files of a landmark at its place: hidden faces are dropped, corners shared, light stored in coarse steps, corner numbers packed with the delta filter."""
    from shared_5 import save_weight
    save_weight()
    p = place(name)
    p["replaces"] = [r for r in p["replaces"] if r not in drop] + list(also)
    p.update(kw)
    _write(name, build, **p)


# ---- ornaments on surfaces ------------------------------------------------------------------------------------------------------------------

class Plane:
    """Coordinates on a sloping face: u level, v up the slope, counted from the lowest corner o. pts: corners in space, counter-clockwise from outside."""

    def __init__(self, pts):
        p = np.asarray(pts, float)
        n = np.zeros(3)
        for a, b in zip(p, np.roll(p, -1, 0)):
            n += np.cross(a, b)
        self.n = n / np.linalg.norm(n)
        u = np.cross([0, 0, 1], self.n)
        self.u = u / np.linalg.norm(u)
        self.v = np.cross(self.n, self.u)
        self.o = p[np.argmin(p @ self.v)]
        self.area = Polygon(np.column_stack([(p - self.o) @ self.u, (p - self.o) @ self.v])).buffer(0)

    def __call__(self, uv, lift):
        uv = np.asarray(uv, float)
        return self.o + uv[:, :1] * self.u + uv[:, 1:] * self.v + self.n * lift


def lay(k, surface, shapes, mat, lift=0.03, area=None):
    """Lays flat shapes (polygons in u, v) on a surface that turns (u, v) and a lift into points in space. area: they are cut off at its edge."""
    corners, faces, count = [], [], 0
    if area is not None:
        shapely.prepare(area)
    for g in shapes:
        if area is not None and not area.contains(g):
            if not area.intersects(g):
                continue
            g = g.intersection(area)
        for q in _parts(g):
            if q.area > 0.003:
                a, f = _earcut(q)
                corners.append(a); faces.append(f + count); count += len(a)
    if count:
        c = np.concatenate(corners)
        with k.use(mat), k.nocollide():
            k.mesh(surface(c, lift), np.concatenate(faces), uv=c)


def lozenge(x, y, w, h, hole=0.0):
    p = Polygon([(x, y - h / 2), (x + w / 2, y), (x, y + h / 2), (x - w / 2, y)])
    return p.difference(Polygon([(x, y - h / 2 * hole), (x + w / 2 * hole, y), (x, y + h / 2 * hole), (x - w / 2 * hole, y)])) if hole else p


def lattice(x0, x1, top, w=2.0, h=2.6, rows=2, hole=0.76, core=0.34, drops=3, center=0.0):
    """The yellow net of the Zsolnay roofs: rows of lozenges that touch each other hang down from the height `top`, with a small lozenge in the middle of each and
    a string of drops under the lowest tips."""
    out = []
    for r in range(rows * 2 - 1):
        y = top - h / 2 - r * h / 2
        s = 0.5 * (r % 2)
        for i in range(math.floor((x0 - center) / w) - 1, math.ceil((x1 - center) / w) + 2):
            x = center + (i + s) * w
            out.append(lozenge(x, y, w, h, hole))
            if core:
                out.append(lozenge(x, y, w * core, h * core))
            if r == rows * 2 - 2:
                for j in range(drops):
                    out.append(lozenge(x, y - h / 2 - 0.22 - 0.42 * j, 0.42 - 0.07 * j, 0.44))
    return out


def flowers(x0, x1, y0, y1, dx=2.0, dy=1.3, r=0.2, center=0.0):
    """Staggered small flowers of three yellow tiles."""
    out, j, y = [], 0, y1
    while y > y0:
        for i in range(math.floor((x0 - center) / dx) - 1, math.ceil((x1 - center) / dx) + 2):
            x = center + (i + 0.5 * (j % 2)) * dx
            out.append(Polygon([(x - r * 0.55, y - r * 1.2), (x + r * 0.55, y - r * 1.2), (x + r * 1.2, y), (x + r * 0.55, y + r * 1.2), (x - r * 0.55, y + r * 1.2), (x - r * 1.2, y)]))
        y -= dy; j += 1
    return out


def crest(k, a, b, step=0.62, h=0.5, w=0.34, mat="ochre", y=0.0, tip=0.0):
    """Row of upright palmettes (flat shapes, seen from both sides) on the line from a to b (points in space)."""
    if k.lod or k.small(w, h, 1e3):
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    n = max(1, int(L / step))
    c = a + d * ((np.arange(n) + 0.5) * L / n)[:, None]
    up = np.array([0, 0, 1.0])
    q = [c - d * w * 0.28, c + d * w * 0.28, c + d * w / 2 + up * h * 0.55, c + up * h, c - d * w / 2 + up * h * 0.55]
    t = np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[4]], 1), np.stack([q[4], q[2], q[3]], 1)])
    with k.use(mat), k.nocollide():
        tris(k, np.concatenate([t, t[:, ::-1]]))


def spike(k, h=2.2, r=0.2, mat="ochre", x=0.0, y=0.0, z=0.0):
    """Turned finial with two knobs and a pointed tip."""
    with k.use(mat), k.nocollide():
        if k.lod == 0:
            k.lathe([(r * 1.3, 0), (r * 0.7, h * 0.12), (r * 0.42, h * 0.34), (r * 0.95, h * 0.42), (r * 1.15, h * 0.5), (r * 0.5, h * 0.58), (r * 0.8, h * 0.68), (r * 0.3, h * 0.78), (r * 0.42, h * 0.84), (0, h)], 6, x, y, z, crease=50)
        elif k.lod == 1:
            k.lathe([(r * 1.2, 0), (r * 0.6, h * 0.35), (r * 1.1, h * 0.5), (0, h)], 5, x, y, z, crease=50)


def hip(k, A, B_, C, D, R0, R1, mat="roof", ornament=None, edge="ochre", skip=(), knobs=0.7, far=None):
    """Hipped roof over a four-cornered plan: eaves corners A B (front) C D (back), counter-clockwise, ridge from R0 (between A and D) to R1. ornament(k, plane) is called for
    every face. skip: faces (0 front, 1 right, 2 back, 3 left) that get no ornament."""
    A, B_, C, D, R0, R1 = (np.asarray(p, float) for p in (A, B_, C, D, R0, R1))
    point = np.linalg.norm(R1 - R0) < 0.05
    faces = [[A, B_, R1, R0], [B_, C, R1], [C, D, R0, R1], [D, A, R0]] if not point else [[A, B_, R0], [B_, C, R0], [C, D, R0], [D, A, R0]]
    for i, f in enumerate(faces):
        if ornament and k.lod == 2 and far:                          # from far away the net is only a lighter upper half
            half = lambda p, q: p + (q - p) * 0.55
            lo, hi = ([f[0], f[1], half(f[1], f[2]), half(f[0], f[-1])], [half(f[0], f[-1]), half(f[1], f[2]), *f[2:]])
            with k.use(mat):
                k.face(lo)
            with k.use(far):
                k.face(hi)
            continue
        with k.use(mat):
            k.face(f)
        if ornament and i not in skip and k.lod < 2:
            ornament(k, Plane(f))
    if edge and k.lod < 2:
        with k.use(edge), k.nocollide():
            for a, b in ((A, R0), (D, R0), (B_, R1), (C, R1)) + (() if point else ((R0, R1),)):
                k.beam(a, b, 0.26, 0.2, caps=False)
                if knobs and k.lod == 0 and not np.allclose(a[2], b[2]):
                    n = int(np.linalg.norm(b - a) / knobs)
                    c = a + (b - a) * ((np.arange(n) + 0.5) / n)[:, None]
                    s = np.cross((b - a) / np.linalg.norm(b - a), [0, 0, 1])
                    s = s / np.linalg.norm(s) * 0.1
                    t = (b - a) / np.linalg.norm(b - a) * 0.13
                    tip = c + np.array([0, 0, 0.34]) + t
                    tris(k, np.concatenate([np.stack([c - t - s, c - t + s, tip], 1), np.stack([c - t + s, c + t + s, tip], 1), np.stack([c + t - s, c - t - s, tip], 1)]))


def oct_corners(w, d, c, x=0.0, y=0.0):
    """Corners of an eight-sided plan, w wide (x), d deep (y), the slanting corners cut off by c; counter-clockwise from the left end of the front."""
    a, b = w / 2, d / 2
    return [(x + p, y + q) for p, q in ((-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c))]


class Shell:
    """One side of a dome with flat sides: rings [(scale, z), ...] of the same plan around the middle m, side between the corners p and q.
    (u, v): metres across at the widest ring and metres along the curve."""

    def __init__(self, p, q, m, rings):
        self.p, self.q, self.m = np.asarray(p, float), np.asarray(q, float), np.asarray(m, float)
        self.s = np.array([r[0] for r in rings]); self.z = np.array([r[1] for r in rings])
        self.width = np.linalg.norm(self.q - self.p)
        a, b = self.q - self.p, self.m - self.p
        ap = abs(a[0] * b[1] - a[1] * b[0]) / self.width
        self.run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(self.s) * ap, np.diff(self.z)))])
        d = (self.q - self.p) / self.width
        self.out = np.array([d[1], -d[0]])
        self.ap = ap

    def __call__(self, uv, lift):
        uv = np.asarray(uv, float)
        s, z = np.interp(uv[:, 1], self.run, self.s), np.interp(uv[:, 1], self.run, self.z)
        i = np.clip(np.searchsorted(self.run, uv[:, 1]) - 1, 0, len(self.s) - 2)
        dr, dz = (self.s[i + 1] - self.s[i]) * self.ap, self.z[i + 1] - self.z[i]
        ln = np.hypot(dr, dz)
        mid = (self.p + self.q) / 2 - self.m
        d = (self.q - self.p) / self.width
        xy = self.m + mid * s[:, None] + d * uv[:, :1] + self.out * (lift * dz / ln)[:, None]
        return np.column_stack([xy, z - lift * dr / ln])

    def area(self, inset=0.12):
        w = np.maximum(self.s * self.width / 2 - inset, 0.01)
        return Polygon(np.concatenate([np.column_stack([-w, self.run]), np.column_stack([w, self.run])[::-1]])).buffer(0)

    def cut(self, shapes):
        """Splits shapes at the bends of the curve, so that they lie on the surface."""
        out = []
        for g in shapes:
            y0, y1 = g.bounds[1], g.bounds[3]
            bends = [y for y in self.run[1:-1] if y0 + 0.02 < y < y1 - 0.02]
            for a, b in zip([y0 - 1] + bends, bends + [y1 + 1]):
                out += _parts(g.intersection(B(-99, a, 99, b)) if bends else g)
        return out


def flat_dome(k, corners, m, rings, mat, rib="ochre", rib_w=0.24, knobs=0.55):
    """Dome with flat sides over a plan with corners (counter-clockwise), rings [(scale, z)]; returns the sides as Shell."""
    c = np.asarray(corners, float)
    m = np.asarray(m, float)
    shells = [Shell(a, b, m, rings) for a, b in zip(c, np.roll(c, -1, 0))]
    with k.use(mat):
        for sh in shells:
            for i in range(len(rings) - 1):
                (s0, z0), (s1, z1) = rings[i], rings[i + 1]
                pt = lambda e, s, z: [*(m + (e - m) * s), z]
                w0, w1 = sh.width * s0 / 2, sh.width * s1 / 2
                k.mesh([pt(sh.p, s0, z0), pt(sh.q, s0, z0), pt(sh.q, s1, z1), pt(sh.p, s1, z1)], [[0, 1, 2], [0, 2, 3]] if s1 > 1e-3 else [[0, 1, 2]],
                       uv=[[-w0, sh.run[i]], [w0, sh.run[i]], [w1, sh.run[i + 1]], [-w1, sh.run[i + 1]]])
    if rib and k.lod < 2:
        with k.use(rib), k.nocollide():
            for e in c:
                path = np.array([[*(m + (e - m) * s), z] for s, z in rings])
                for a, b in zip(path[:-1], path[1:]):
                    k.beam(a, b, rib_w, rib_w, caps=False)
                if k.lod == 0 and knobs:
                    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
                    t = np.arange(knobs / 2, run[-1], knobs)
                    p = np.column_stack([np.interp(t, run, path[:, i]) for i in range(3)])
                    o = np.array([*(e - m), 0.0]); o /= np.linalg.norm(o)
                    s = np.array([-o[1], o[0], 0]) * rib_w * 0.55
                    up = np.array([0, 0, 0.17])
                    tip = p + o * rib_w * 1.35 + up * 1.2
                    tris(k, np.concatenate([np.stack([p - s - up, p + s - up, tip], 1), np.stack([p + s - up, p + s + up, tip], 1), np.stack([p - s + up, p - s - up, tip], 1)]))
    return shells


# ---- ceramic ornament on walls -----------------------------------------------------------------------------------------------------------------

def vines(k, w, h, stems=3, leaves=6, mat="vine", y=-0.03, thick=0.05):
    """Folk ornament of stems and leaves in the field -w/2..w/2, 0..h, mirrored about the middle."""
    if k.lod:
        return
    q, t = [], []
    for s in (-1, 1):
        for i in range(stems):
            f = (i + 0.6) / stems
            p0, p1 = np.array([0.04 * s, h * 0.06 + h * 0.5 * i / stems]), np.array([s * w * 0.46, h * (0.18 + 0.72 * f)])
            c = np.array([s * w * 0.36, p0[1] - h * 0.02])
            T = np.linspace(0, 1, 5)
            P = np.array([(1 - a) ** 2 * p0 + 2 * a * (1 - a) * c + a * a * p1 for a in T])
            d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
            n = np.column_stack([-d[:, 1], d[:, 0]]) * thick / 2
            for a in range(4):
                e = [P[a] - n[a], P[a + 1] - n[a + 1], P[a + 1] + n[a + 1], P[a] + n[a]]
                q.append(e)
            for j in range(leaves):
                a = (j + 1) / leaves
                m = (1 - a) ** 2 * p0 + 2 * a * (1 - a) * c + a * a * p1
                dd = 2 * (1 - a) * (c - p0) + 2 * a * (p1 - c); dd /= np.linalg.norm(dd)
                nn = np.array([-dd[1], dd[0]]) * (1 if j % 2 else -1)
                l = 0.13 * min(w, h) * (1.25 - 0.4 * a)
                tip = m + (dd * 0.6 + nn * 0.8) * l
                q.append([m, m + (dd * 0.7 + nn * 0.1) * l * 0.6, tip, m + (dd * 0.0 + nn * 0.75) * l * 0.6])
    q.append([np.array([-thick / 2, h * 0.04]), np.array([thick / 2, h * 0.04]), np.array([thick / 2, h * 0.9]), np.array([-thick / 2, h * 0.9])])
    for z, r in ((h * 0.9, 0.07 * min(w, h)), (h * 0.55, 0.05 * min(w, h))):
        q.append([np.array([0, z - r]), np.array([r, z]), np.array([0, z + r]), np.array([-r, z])])
    q = np.array([[p for p in e] for e in q])
    area = 0.5 * ((q[:, 0] - q[:, 2])[:, 0] * (q[:, 1] - q[:, 3])[:, 1] - (q[:, 1] - q[:, 3])[:, 0] * (q[:, 0] - q[:, 2])[:, 1])
    q[area < 0] = q[area < 0][:, ::-1]
    with k.use(mat), k.nocollide():
        quads(k, np.stack([q[..., 0], np.full(q.shape[:2], y), q[..., 1]], -1))


def tile_field(k, shape, y=-0.02, border=0.12, mat="ceramic", edge="gold"):
    """Ceramic field with a golden border lying on the wall."""
    if k.lod == 2:
        return
    with k.use(mat):
        poly_face(k, shape, y)
    if k.lod == 0:
        with k.use(edge):
            poly_face(k, shape.difference(shape.buffer(-border, join_style="mitre")), y - 0.012)


# ---- small things ----------------------------------------------------------------------------------------------------------------------------

def rail(k, path, h=1.0, r=0.03, posts=1.6, bars=0, mat="iron"):
    """Railing of round bars along points in space (may slope): hand rail that one can grind, posts, `bars` level bars below."""
    with k.use(mat):
        P = np.asarray(path, float)
        k.tube(P + [0, 0, h], r, 6)
        for i in range(bars):
            with k.nocollide():
                k.tube(P + [0, 0, h * (i + 0.6) / (bars + 0.6)], r * 0.6, 4)
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, round(np.linalg.norm(b - a) / posts))
            for i in range(n + (b is P[-1] or np.allclose(b, P[-1]))):
                p = a + (b - a) * i / n
                k.beam(p, p + [0, 0, h], r * 1.6, caps=False)


def band(k, poly, y0, y1, z):
    """Flat ring between two outlines at the height z (tops of walls)."""
    k.flat(poly, z)


def offset_line(path, d):
    """Level path moved to the right by d."""
    g = LineString(path).offset_curve(-d, join_style="mitre")
    return list(g.coords)
