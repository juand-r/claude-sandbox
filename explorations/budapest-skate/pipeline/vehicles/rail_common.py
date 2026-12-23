"""Tools shared by the models of everything on rails (rail_<type>.py).

A car body is a skin that is painted flat and then bent into shape (class Body). The flat drawing has two directions:
  u  runs around the body: from the middle of the front (u = body.u0) around the corner and along the side. Along the straight side u is y itself, in metres from the front.
  v  runs up the wall. It is the height above the rail up to the edge of the roof and goes on over the roof to its middle.
The right half (x > 0) is drawn; the left half is its mirror image, unless a layer names one side. What is painted later covers what was painted before.

Frame of all models: x across, front at y = 0 looking to -y, z = 0 on top of the rail, middle of the track at x = 0.

Levels of detail: 0 up to about 60 m, with see-through glass and an interior; 1 up to about 300 m, dark panes that shine at night; 2 a coarse hull, which is also what the skater
collides with, so its roof has the same height as the roof of level 0.
"""
import functools
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
import container  # noqa: E402
import meshcode  # noqa: E402
from kit import Kit, export  # noqa: E402
from kit.kit import _earcut, _parts, preview  # noqa: E402

TOL = [0.005, 0.03, 0.12]                                          # how far a simplified outline may lie from the true one, metres, for each level
WHEEL = 0.33                                                       # radius of a wheel
GAUGE = 1.435


# ---- shapes in the flat drawing -----------------------------------------------------------------------------------------------------------

def rr(u0, v0, u1, v1, r=0.05, n=3):
    """Rectangle with round corners. r: one radius or four (bottom left, bottom right, top right, top left)."""
    r = np.broadcast_to(np.asarray(r, float), 4)
    p = []
    for (cu, cv, a), q in zip(((u0, v0, 180), (u1, v0, 270), (u1, v1, 0), (u0, v1, 90)), r):
        if q < 1e-4:
            p.append((cu, cv))
            continue
        mu, mv = cu + (q if cu == u0 else -q), cv + (q if cv == v0 else -q)
        p += [(mu + q * math.cos(math.radians(t)), mv + q * math.sin(math.radians(t))) for t in np.linspace(a, a + 90, n + 1)]
    return Polygon(p)


def disc(u, v, r, n=12, ry=None):
    return Polygon([(u + r * math.cos(t), v + (ry or r) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def smooth(points, n=4, closed=True):
    """Closed curve through the points (Catmull-Rom), as a polygon."""
    p = np.asarray(points, float)
    out = []
    m = len(p)
    for i in range(m):
        a, b, c, d = p[(i - 1) % m], p[i], p[(i + 1) % m], p[(i + 2) % m]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return Polygon(out).buffer(0)


@functools.lru_cache(maxsize=None)
def letters(text, height, bold=True):
    """Outlines of a text of capital letters, left end at 0, foot at 0. Typeface: DejaVu Sans, free licence (docs/sources/street.md)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    font = TTFont(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf")
    glyphs, cmap, hm = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    s, x, area = height / 1493, 0.0, Polygon()                    # 1493 units: height of its capitals
    for c in text:
        g = cmap[ord(c)]
        pen = DecomposingRecordingPen(glyphs)
        glyphs[g].draw(pen)
        ring, here = [], None
        for op, a in pen.value:
            if op in ("moveTo", "lineTo"):
                ring.append(a[0])
                here = a[0]
            elif op == "qCurveTo":
                pts = list(a)
                for i, q in enumerate(pts[:-1]):
                    e = pts[-1] if i == len(pts) - 2 else ((q[0] + pts[i + 1][0]) / 2, (q[1] + pts[i + 1][1]) / 2)
                    ring += [tuple((1 - t) ** 2 * np.array(here) + 2 * t * (1 - t) * np.array(q) + t * t * np.array(e)) for t in ((0.5, 1) if len(pts) < 4 else (1,))]
                    here = e
            elif op in ("closePath", "endPath"):
                if len(ring) > 2:                                   # outer rings and holes run opposite ways: the symmetric difference sorts them out
                    area = area.symmetric_difference(Polygon(ring).buffer(0))
                ring = []
        area = affinity.translate(area, -hm[g][0] - 60, 0)
        x += hm[g][0] + 60
    return affinity.scale(affinity.translate(area, x, 0), s, s, origin=(0, 0)), x * s


def text(u, v, height, words, center=True):
    p, w = letters(words, height)
    return affinity.translate(p, u - (w / 2 if center else 0), v)


# ---- the skin -----------------------------------------------------------------------------------------------------------------------------

def keep(t, cols, tol):
    """Numbers of the rows that are needed so that straight lines between them stay within tol of all columns."""
    out = [0, len(t) - 1]

    def go(a, b):
        if b - a < 2:
            return
        q = ((t[a + 1:b] - t[a]) / (t[b] - t[a]))[:, None]
        d = np.abs(cols[a + 1:b] - (cols[a] * (1 - q) + cols[b] * q)).max(1)
        i = int(d.argmax())
        if d[i] > tol:
            m = a + 1 + i
            out.append(m)
            go(a, m), go(m, b)
    go(0, len(t) - 1)
    return sorted(out)


class Patch:
    """A piece of the skin: a grid of points over (u, v), with normals that are smooth except at sharp bends."""

    def __init__(self, U, V, P, crease=38):
        self.U, self.V, self.P = np.asarray(U, float), np.asarray(V, float), P                              # P [nv, nu, 3]
        a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]
        n = np.cross(c - a, d - b)
        ln = np.linalg.norm(n, axis=2, keepdims=True)
        N = n / np.maximum(ln, 1e-12)
        nv, nu = N.shape[:2]
        limit = math.cos(math.radians(crease))
        self.N = np.zeros((nv, nu, 2, 2, 3))                        # normal of each cell at its corners (up, along)
        for i in range(nv):
            for j in range(nu):
                for di in (0, 1):
                    for dj in (0, 1):
                        s = np.zeros(3)
                        for y in (i + di - 1, i + di):
                            for x in (j + dj - 1, j + dj):
                                if 0 <= y < nv and 0 <= x < nu and N[y, x] @ N[i, j] > limit:
                                    s += N[y, x]
                        self.N[i, j, di, dj] = s / max(np.linalg.norm(s), 1e-12)
        self.cells = shapely.box(*(q.reshape(-1) for q in (np.broadcast_to(self.U[:-1], (nv, nu)), np.broadcast_to(self.V[:-1, None], (nv, nu)),
                                                          np.broadcast_to(self.U[1:], (nv, nu)), np.broadcast_to(self.V[1:, None], (nv, nu)))))
        self.box = shapely.bounds(self.cells)

    def at(self, uv, i=None, j=None):
        """Points and normals of places in the drawing; i, j: the cell, if known."""
        uv = np.asarray(uv, float).reshape(-1, 2)
        if i is None:
            j = np.clip(np.searchsorted(self.U, uv[:, 0], "right") - 1, 0, len(self.U) - 2)
            i = np.clip(np.searchsorted(self.V, uv[:, 1], "right") - 1, 0, len(self.V) - 2)
        s = ((uv[:, 0] - self.U[j]) / (self.U[j + 1] - self.U[j]))[:, None]
        t = ((uv[:, 1] - self.V[i]) / (self.V[i + 1] - self.V[i]))[:, None]
        w = [(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]
        p = w[0] * self.P[i, j] + w[1] * self.P[i, j + 1] + w[2] * self.P[i + 1, j + 1] + w[3] * self.P[i + 1, j]
        n = w[0] * self.N[i, j, 0, 0] + w[1] * self.N[i, j, 0, 1] + w[2] * self.N[i, j, 1, 1] + w[3] * self.N[i, j, 1, 0]
        return p, n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def lay(self, k, area, depth=0.0, inside=False):
        """Bends an area of the drawing onto the patch, `depth` metres below the skin. inside: seen from the interior."""
        if area.is_empty:
            return
        a, b, c, d = area.bounds
        hit = np.flatnonzero((self.box[:, 0] < c) & (self.box[:, 2] > a) & (self.box[:, 1] < d) & (self.box[:, 3] > b))
        if not len(hit):
            return
        pieces = shapely.intersection(self.cells[hit], area)
        nu = len(self.U) - 1
        vs, fs, ps, ns, count = [], [], [], [], 0
        for c, g in zip(hit, pieces):
            for p in _parts(g):
                v, f = _earcut(p)
                q, n = self.at(v, c // nu, c % nu)
                vs.append(v), fs.append(f + count), ps.append(q - n * depth), ns.append(n)
                count += len(v)
        if not count:
            return
        p, n, f = np.concatenate(ps), np.concatenate(ns), np.concatenate(fs)
        k.mesh(p, f[:, ::-1] if inside else f, np.concatenate(vs), -n if inside else n)

    def rim(self, k, poly, depth):
        """The narrow walls between the skin and an area that lies `depth` below it (above it, if negative)."""
        r = shapely.box(self.U[0], self.V[0], self.U[-1], self.V[-1])
        for ring in [poly.exterior, *poly.interiors]:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                seg = shapely.LineString([a, b]).intersection(r)
                if seg.geom_type != "LineString" or seg.length < 1e-4:
                    continue
                a2, b2 = np.asarray(seg.coords)[[0, -1]]
                if (b2 - a2) @ (b - a) < 0:
                    a2, b2 = b2, a2
                ts = [0.0, 1.0]
                for q, grid in ((0, self.U), (1, self.V)):
                    if abs(b2[q] - a2[q]) > 1e-6:
                        t = (grid - a2[q]) / (b2[q] - a2[q])
                        ts += list(t[(t > 1e-4) & (t < 1 - 1e-4)])
                w = a2 + np.unique(ts)[:, None] * (b2 - a2)
                p, n = self.at(w)
                for i in range(len(w) - 1):
                    e = [p[i], p[i + 1], p[i + 1] - n[i + 1] * depth, p[i] - n[i] * depth]
                    k.face(e if depth > 0 else e[::-1])


class Body:
    """Skin of one car body.
    profile: [(v, z, half width), ...] of the wall and the roof, from the bottom to the middle of the roof. nose, tail: End or None for a flat cut at y0 or y1.
    The ends of a cut body are closed with a dark wall."""

    def __init__(self, k, y0, y1, profile, nose=None, tail=None):
        self.k, self.y0, self.y1, self.nose, self.tail = k, y0, y1, nose, tail
        self.profile = np.asarray(profile, float)
        self.layers, self.panes, self.patches = [], [], []
        self.top = float(self.profile[-1, 0])
        self.bottom = float(self.profile[0, 0])
        tol = TOL[k.lod]
        ya, yb = nose.yc + 0.25 if nose else y0, tail.yc - 0.25 if tail else y1
        pv, pz, pw = self.profile.T
        i = keep(pv, np.column_stack([pz, pw]), tol)
        side = np.zeros((len(i), 2, 3))
        side[:, 0], side[:, 1] = np.column_stack([pw[i], np.full(len(i), ya), pz[i]]), np.column_stack([pw[i], np.full(len(i), yb), pz[i]])
        self.patches.append(Patch([ya, yb], pv[i], side))
        self.side = self.patches[0]
        self.u0, self.u1 = y0, y1
        if nose:
            U, V, P = nose.grid(self.profile, y0, tol, 1)
            self.u0 = U[0]
            self.patches.append(Patch(U, V, P))
        if tail:
            U, V, P = tail.grid(self.profile, y1, tol, -1)
            self.u1 = U[-1]
            self.patches.append(Patch(U, V, P))

    # ---- places in the drawing ----
    def z(self, v):
        return float(np.interp(v, self.profile[:, 0], self.profile[:, 1]))

    def w(self, v):
        return float(np.interp(v, self.profile[:, 0], self.profile[:, 2]))

    def fu(self, x):
        """u of a place on the front, by its distance x from the middle at the widest level."""
        return self.nose.u_of(x)

    def point(self, u, v):
        for p in self.patches[1:]:
            if p.U[0] - 1e-9 <= u <= p.U[-1] + 1e-9:
                return [q[0] for q in p.at([[u, v]])]
        return [q[0] for q in self.side.at([[u, v]])]

    def outline(self, v, inset=0.05):
        """Horizontal section of the body at a level, a little smaller, as a polygon in (x, y)."""
        u = np.unique(np.concatenate([p.U for p in self.patches]))
        c = np.array([self.point(a, v)[0][:2] for a in u])
        return Polygon(np.concatenate([c, c[::-1] * [-1, 1]])).buffer(0).buffer(-inset)

    # ---- painting ----
    def paint(self, mat, poly, depth=0.0, side=0, rim=None, level=2):
        """side: 0 both, 1 right (x > 0), -1 left. level: coarsest level that still shows it. rim: material of the narrow walls of a sunk area."""
        if self.k.lod:
            poly = poly.simplify((0, 0.015, 0.08)[self.k.lod])
        if self.k.lod <= level and not poly.is_empty:
            self.layers.append((mat, poly, depth if self.k.lod == 0 else 0.0, side, rim))

    def all(self):
        return box(self.u0 - 1, self.bottom, self.u1 + 1, self.top)

    def band(self, mat, v0, v1, u0=None, u1=None, **o):
        self.paint(mat, box(self.u0 - 1 if u0 is None else u0, v0, self.u1 + 1 if u1 is None else u1, v1), **o)

    def pane(self, poly, depth=0.012, rim="rubber", side=0, level=1, frame=0.0, frame_mat="rubber"):
        """Glass one can see through at level 0."""
        if frame and self.k.lod == 0:
            self.paint(frame_mat, poly.buffer(frame, join_style="mitre"), side=side)
        self.paint("glass" if self.k.lod == 0 else "pane", poly, depth, side, rim, level)
        self.panes.append((poly, side))

    def door(self, u0, u1, v0, v1, mat, leaves=2, glass=None, depth=0.025, side=0, r=0.03, seal="rubber", gap=0.012):
        """Door with panes. glass: (distance from the edge of the leaf, bottom, top)."""
        if self.k.lod == 0:
            self.paint(seal, box(u0 - gap, v0 - gap, u1 + gap, v1 + gap), depth, side, seal)
        w = (u1 - u0) / leaves
        for i in range(leaves):
            a, b = u0 + i * w + (gap / 2 if i else 0), u0 + (i + 1) * w - (gap / 2 if i < leaves - 1 else 0)
            self.paint(mat, box(a, v0, b, v1), depth, side)
            if glass:
                e, g0, g1 = glass
                self.pane(rr(a + e, g0, b - e, g1, r), depth + 0.012, "rubber", side)

    def write(self, mat, words, u, v, height, side=0, level=0):
        """Lettering with its middle at u. It reads from left to right on both sides."""
        if self.k.lod > level:
            return
        t = text(u, v, height, words)
        for s in (1, -1):
            if side in (0, s):
                self.paint(mat, t if s > 0 else affinity.scale(t, -1, 1, origin=(u, v)), side=s, level=level)

    def write_front(self, mat, words, v, height, level=0):
        """Lettering across the middle of the front."""
        if self.k.lod > level:
            return
        t, w = letters(words, height)
        t = affinity.translate(t, self.u0 - w / 2, v)
        for s in (1, -1):
            self.paint(mat, (t if s > 0 else affinity.scale(t, -1, 1, origin=(self.u0, v))).intersection(box(self.u0, -9, self.u0 + 9, 9)), side=s, level=level)

    def display(self, x, v0, v1, margin=0.1):
        """Flat panel for the destination, as wide as 2 x, in an opening of the front between the levels v0 and v1. Gives its four corners, seen from outside: bottom left, bottom right, top right, top left."""
        k, u = self.k, self.fu(x)
        lo, hi = self.point(u, v0)[0], self.point(u, v1)[0]
        back = np.cross([1, 0, 0], hi - lo)                         # across the panel, away from the viewer
        back = -back / np.linalg.norm(back)
        q = [np.array([s * abs(e[0]), e[1], e[2]]) for s, e in ((-1, lo), (1, lo), (1, hi), (-1, hi))]
        if k.lod < 2:
            self.paint(None, box(self.u0 - 1, v0, u, v1), 0.2, rim="under", level=1)
            up, side = (hi - lo) / np.linalg.norm(hi - lo) * margin, np.array([margin, 0, 0])
            with k.nocollide():
                with k.use("under"):
                    k.face([p + a * side + b * up + back * 0.012 for p, a, b in zip(q, (-1, 1, 1, -1), (-1, -1, 1, 1))])
                with k.use("display"):
                    k.face([p + back * 0.004 for p in q])
        return q

    # ---- lifting into space ----
    def done(self, cap="under"):
        k = self.k
        polys = np.array([q[1] for q in self.layers])               # the last layer lies on top; mat None is a hole
        meets = shapely.STRtree(polys).query(polys, "intersects")
        free = {}
        for s in (1, -1):
            shown = [q[3] in (0, s) for q in self.layers]
            for i, (mat, poly, depth, side, rim) in enumerate(self.layers):
                if not shown[i]:
                    continue
                above = tuple(j for j in meets[1][meets[0] == i] if j > i and shown[j])
                if (i, above) not in free:                          # both sides are nearly always the same
                    free[i, above] = shapely.set_precision(poly.difference(shapely.union_all(polys[list(above)])) if above else poly, 1e-5)
                with k.at(scale=(s, 1, 1)):
                    if rim and depth:
                        with k.use(rim):
                            for q in _parts(poly):
                                for p in self.patches:
                                    p.rim(k, orient(q), depth)
                    if mat is not None:
                        with k.use(mat):
                            for p in self.patches:
                                p.lay(k, free[i, above], depth)
        with k.use(cap):
            v, z, w = self.profile.T
            i = keep(v, np.column_stack([z, w]), TOL[k.lod])
            ring = [(w[j], z[j]) for j in i] + [(-w[j], z[j]) for j in i[::-1] if w[j] > 1e-6]
            if not self.nose:
                k.face([(x, self.y0, h) for x, h in ring])
            if not self.tail:
                k.face([(x, self.y1, h) for x, h in ring[::-1]])
            for p in self.patches:                                  # floor of the body
                b = p.P[0]
                for a, c in zip(b[:-1], b[1:]):
                    k.face([[-a[0], a[1], a[2]], [-c[0], c[1], c[2]], [c[0], c[1], c[2]], [a[0], a[1], a[2]]])
        return self

    def lining(self, y0, y1, bands, depth=0.05):
        """The walls as seen from inside. bands: [(material, v0, v1), ...]. Panes stay open."""
        if self.k.lod:
            return
        for s in (1, -1):
            holes = shapely.union_all([p for p, side in self.panes if side in (0, s)]) if self.panes else Polygon()
            for mat, v0, v1 in bands:
                with self.k.use(mat), self.k.at(scale=(s, 1, 1)):
                    for p in self.patches:
                        p.lay(self.k, box(y0, v0, y1, v1).difference(holes), depth, inside=True)

    def roof_edges(self, v):
        """Lines along both edges of the roof, for sliding."""
        w, z = self.w(v), self.z(v)
        a, b = self.nose.yc if self.nose else self.y0, self.tail.yc if self.tail else self.y1
        return [[[round(s * w, 3), round(a, 3), round(z, 3)], [round(s * w, 3), round(b, 3), round(z, 3)], "ledge"] for s in (1, -1)]


class End:
    """Rounded end of a body. yc: where the straight side begins. slope: [(v, distance of the middle from the end of the vehicle), ...].
    plan: outline seen from above, from the middle to the side: [(share of the half width, share of the way from the middle of the front to yc), ...] or the exponent of a rounded box."""

    def __init__(self, yc, slope, plan=2.6, hw=1.2, n=9):
        self.yc, self.slope, self.hw = yc, np.asarray(slope, float), hw
        if isinstance(plan, (int, float)):
            a = np.linspace(0, math.pi / 2, n + 1)
            plan = np.column_stack([np.sin(a) ** (2 / plan), 1 - np.cos(a) ** (2 / plan)])
        self.plan = np.asarray(plan, float)

    def grid(self, profile, end, tol, sign):
        # sign 1: front (u grows from the middle to the side), -1: rear (u goes on from the side to the middle)
        v = np.unique(np.round(np.concatenate([profile[:, 0], self.slope[:, 0]]), 4))
        v = v[(v >= profile[0, 0]) & (v <= profile[-1, 0])]
        z, w, s = np.interp(v, profile[:, 0], profile[:, 1]), np.interp(v, profile[:, 0], profile[:, 2]), np.interp(v, self.slope[:, 0], self.slope[:, 1])
        if tol > 0.1:                                               # level 2: the shape of the face may be coarser than that of the wall
            tol = 0.22
        i = keep(v, np.column_stack([z, w, s]), tol)
        v, z, w, s = v[i], z[i], w[i], s[i]
        depth = abs(self.yc - end)
        q = self.plan * [self.hw, depth]
        arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        j = keep(arc, q, tol)
        q, arc, plan = q[j], arc[j], self.plan[j]
        self.arc = self.yc - sign * (arc[-1] - arc)
        self.at = q[:, 0]
        U = np.append(self.arc, self.yc + sign * 0.25)
        P = np.zeros((len(v), len(U), 3))
        P[:, :-1, 0], P[:, -1, 0] = w[:, None] * plan[:, 0], w
        P[:, :-1, 1] = end + sign * (s[:, None] + (depth - s[:, None]) * plan[:, 1])
        P[:, -1, 1] = self.yc + sign * 0.25
        P[:, :, 2] = z[:, None]
        return (U, v, P) if sign > 0 else (U[::-1], v, P[:, ::-1])

    def u_of(self, x):
        return float(np.interp(x, self.at, self.arc))


# ---- parts --------------------------------------------------------------------------------------------------------------------------------

def materials(k, body="#e6a512", upper=None, seats="#2b3f86", poles="#c9a21a", inside="#c9c8c2", head=1.6, tail=0.0, extra=()):
    """The materials all types share, always in the same order. head, tail: strength of the lamps at the two kinds of ends."""
    m = k.material
    m("body", body, rough=0.42, vary=0.025)
    m("upper", upper or body, rough=0.42, vary=0.025)
    m("black", "#191b1d", rough=0.25, vary=0.02)
    m("rubber", "#1b1c1d", rough=0.75, vary=0.03)
    m("glass", "#0d1011", rough=0.05, kind="glass", pattern="lattice", size=(0.001, 0.001), line=0.00036, vary=0.0)
    m("pane", "#1d1d1b", rough=0.08, kind="light", lit=7.0, vary=0.1)
    m("roof", "#83878a", rough=0.6, vary=0.08)
    m("grey", "#6d7173", rough=0.55, vary=0.06)
    m("dark", "#2b2d2f", rough=0.7, vary=0.06)
    m("under", "#1a1a1a", rough=0.9, vary=0.1)
    m("steel", "#8d8f90", rough=0.32, metal=0.9, vary=0.05)
    m("bellows", "#7c7f80", rough=0.7, pattern="corrugated", size=(0.09, 1.0), strength=1.3, vary=0.05)
    m("display", "#0b0d0c", rough=0.12, vary=0.0)
    m("headlight", "#eeeae0", rough=0.1, kind="light", lit=head, vary=0.0)
    m("taillight", "#a81a14", rough=0.15, kind="light", lit=tail, vary=0.0)
    m("blinker", "#c96a14", rough=0.2, vary=0.0)
    m("white", "#e4e3de", rough=0.4, vary=0.02)
    m("inside", inside, rough=0.6, vary=0.03)
    m("floor", "#6c6d6b", rough=0.7, vary=0.05)
    m("seat", seats, rough=0.9, vary=0.05)
    m("pole", poles, rough=0.35, vary=0.02)
    m("tube", "#f4f4ea", rough=0.4, kind="light", lit=0.9, vary=0.0)
    m("red", "#a3262a", rough=0.5, vary=0.03)
    m("skin", "#b98c72", rough=0.8, vary=0.0)
    m("cloth1", "#39424f", rough=0.95, vary=0.1)
    m("cloth2", "#7a4c44", rough=0.95, vary=0.1)
    m("cloth3", "#8a8877", rough=0.95, vary=0.1)
    for name, color, rough in extra:
        m(name, color, rough=rough, vary=0.03)


def wheel(k, x, y, r=WHEEL, w=0.12):
    """A wheel seen from outside: tyre, dished disc, hub. x > 0: right side."""
    s = 1 if x > 0 else -1
    n = [12, 8, 6][k.lod]
    a = np.linspace(0, 2 * math.pi, n + 1)
    c, q = np.cos(a), np.sin(a)
    ring = lambda rad, off: np.column_stack([np.full(n + 1, x + s * off), y + rad * c, r + rad * q])
    rows = [(r, -w, "steel"), (r, 0.0, "steel"), (r * 0.82, 0.0, "dark"), (r * 0.8, -0.03, "dark"), (r * 0.3, 0.0, "dark"), (0.0, 0.01, "dark")] if k.lod == 0 else [(r, 0.0, "dark"), (0.0, 0.0, "dark")]
    for (r0, o0, m), (r1, o1, _) in zip(rows[:-1], rows[1:]):
        A, B = ring(r0, o0), ring(r1, o1)
        j = np.arange(n)
        f = np.concatenate([np.column_stack([j, j + 1, j + n + 2]), np.column_stack([j, j + n + 2, j + n + 1])])
        with k.use(m):
            k.mesh(np.concatenate([A, B]), f if s > 0 else f[:, ::-1])


def bogie(k, y, base=1.8, r=WHEEL, out=0.86, frame=True, springs=True):
    """Two axles with frames outside the wheels, drawn as seen from the street."""
    if k.lod == 2:
        return
    with k.nocollide():
        for d in (-base / 2, base / 2):
            for s in (1, -1):
                wheel(k, s * (GAUGE / 2 + 0.05), y + d, r)
            if k.lod == 0:
                with k.use("dark"), k.at(0, y + d, r, roll=90):
                    k.cylinder(0.08, 1.4, z=-0.7, n=8, top=False)
        if frame:
            with k.use("dark"):
                for s in (1, -1):
                    if k.lod == 0:
                        h = base / 2
                        side_plate(k, s, y, out, 0.09, [(-h - 0.28, r - 0.02), (-h + 0.24, r - 0.02), (-h + 0.42, r - 0.12), (h - 0.42, r - 0.12), (h - 0.24, r - 0.02), (h + 0.28, r - 0.02),
                                                        (h + 0.22, r + 0.16), (-h - 0.22, r + 0.16)])
                        for d in (-base / 2, base / 2):
                            k.box(0.12, 0.26, 0.24, s * (out + 0.05), y + d, r - 0.12, bottom=True)
                        if springs:
                            for d in (-0.16, 0.16):
                                k.cylinder(0.075, 0.24, s * (out + 0.06), y + d, r + 0.05, n=8)
                    else:
                        k.box(0.1, base + 0.4, 0.2, s * out, y, r - 0.05)


def side_plate(k, s, y, x, d, poly):
    """A plate of thickness d in the plane x = s * x, given in (y, z)."""
    p = orient(Polygon(poly))
    c = np.asarray(p.exterior.coords)[:-1]
    with k.at(scale=(s, 1, 1)):
        k.face([(x + d / 2, y + a, b) for a, b in c])
        for (a, b), (e, f) in zip(c, np.roll(c, -1, 0)):
            k.face([(x + d / 2, y + e, f), (x + d / 2, y + a, b), (x - d / 2, y + a, b), (x - d / 2, y + e, f)])


def bar(k, a, b, r, n=6):
    """Thin round bar; from level 1 on three flat strips are enough."""
    if k.lod == 2:
        return
    if k.lod == 1:
        k.beam(a, b, max(2 * r, 0.05), caps=False)
    else:
        k.tube([a, b], r, n, caps=False)


def pantograph_z(k, y, z, top=5.48, way=1, arm="red"):
    """Half-scissor pantograph: base at (0, y, z), the lower arm leans back (way = 1: knee behind the base) and the upper arm comes forward again."""
    if k.lod == 2:
        with k.use("dark"), k.nocollide():
            k.beam((0, y + 0.75 * way, z + 0.7), (0, y, top), 0.16, caps=False)
        return
    h = top - z
    knee, head = (0, y + 0.95 * way, z + 0.2 + 0.43 * h), (0, y - 0.05 * way, top - 0.1)
    with k.nocollide():
        with k.use("dark"):
            for s in (1, -1):
                bar(k, (s * 0.42, y - 0.75, z + 0.16), (s * 0.42, y + 0.95, z + 0.16), 0.025)
                for d in (-0.6, 0.8):
                    k.cylinder(0.05, 0.16, s * 0.42, y + d, z, n=6)
            for d in (-0.7, 0.0, 0.9):
                bar(k, (-0.42, y + d, z + 0.16), (0.42, y + d, z + 0.16), 0.022)
        with k.use(arm):
            bar(k, (0, y, z + 0.2), knee, 0.045, 8)
        with k.use("dark"):
            bar(k, (0.1, y + 0.1 * way, z + 0.32), (0.06, knee[1] - 0.05, knee[2] - 0.05), 0.012, 4)
            bar(k, (-0.16, knee[1], knee[2]), (0.16, knee[1], knee[2]), 0.04)
            for s in (1, -1):
                bar(k, (s * 0.1, knee[1], knee[2]), (s * 0.42, head[1], head[2] - 0.02), 0.02)
            for d in (-0.14, 0.14):
                p = [(-0.86, d, -0.2), (-0.72, d, -0.06), (-0.55, d, 0), (0.55, d, 0), (0.72, d, -0.06), (0.86, d, -0.2)]
                q = [(a, head[1] + b, top + c - 0.02) for a, b, c in p]
                for a, b in zip(q[:-1], q[1:]):
                    k.beam(a, b, 0.045 if k.lod == 0 else 0.06, 0.03 if k.lod == 0 else 0.05, caps=False)
            for s in (1, -1):
                bar(k, (s * 0.42, head[1] - 0.14, top - 0.04), (s * 0.42, head[1] + 0.14, top - 0.04), 0.014, 4)


def pantograph_x(k, y, z, top=5.48, half=0.95, arm="red", width=0.62):
    """Diamond pantograph of the older cars: two frames with knees in front and behind."""
    if k.lod == 2:
        with k.use("dark"), k.nocollide():
            for d in (-1, 1):
                k.beam((0, y + d * half * 0.8, z + (top - z) * 0.5), (0, y, top), 0.12, caps=False)
        return
    zk = z + 0.18 + (top - z) * 0.44
    with k.nocollide():
        with k.use("dark"):
            for s in (1, -1):
                bar(k, (s * 0.5, y - 0.8, z + 0.14), (s * 0.5, y + 0.8, z + 0.14), 0.025)
                for d in (-0.65, 0.65):
                    k.cylinder(0.05, 0.14, s * 0.5, y + d, z, n=6)
        for d in (-1, 1):
            foot, knee, hd = y + d * 0.28, y + d * half, y + d * 0.14
            with k.use("dark"):
                bar(k, (-0.5, foot, z + 0.16), (0.5, foot, z + 0.16), 0.03)
                bar(k, (-width, knee, zk), (width, knee, zk), 0.02)
            for s in (1, -1):
                with k.use(arm):
                    bar(k, (s * 0.44, foot, z + 0.16), (s * width, knee, zk), 0.026)
                with k.use("dark"):
                    bar(k, (s * width, knee, zk), (s * 0.5, hd, top - 0.06), 0.016)
            with k.use("dark"):
                bar(k, (-width, knee, zk), (0.5, hd, top - 0.08), 0.01, 4)
                p = [(-0.86, -0.2), (-0.72, -0.05), (-0.55, 0), (0.55, 0), (0.72, -0.05), (0.86, -0.2)]
                for (a, c), (b, e) in zip(p[:-1], p[1:]):
                    k.beam((a, hd, top + c - 0.02), (b, hd, top + e - 0.02), 0.045 if k.lod == 0 else 0.06, 0.03 if k.lod == 0 else 0.05, caps=False)
        with k.use("dark"):
            for s in (1, -1):
                bar(k, (s * 0.5, y - 0.14, top - 0.05), (s * 0.5, y + 0.14, top - 0.05), 0.014, 4)


def bellows(k, y0, y1, profile, inset=0.05, step=0.09, mat="bellows", cap=True):
    """Folded wall between two bodies, from y0 to y1, a little smaller than the body."""
    v, z, w = np.asarray(profile, float).T
    i = keep(v, np.column_stack([z, w]), TOL[k.lod])
    c = np.array([(max(0, w[j] - inset), z[j] - (inset if w[j] < 0.7 * w.max() else 0)) for j in i])
    ring = np.concatenate([c, c[::-1] * [-1, 1]])
    ring = ring[np.concatenate([[True], np.linalg.norm(np.diff(ring, axis=0), axis=1) > 1e-6])]
    n = max(1, round((y1 - y0) / step)) if k.lod == 0 else 0
    ys = np.linspace(y0, y1, 2 * n + 1) if n else np.array([y0, y1])
    off = np.array([0.0 if j % 2 == 0 else 0.035 for j in range(len(ys))])
    mid = np.array([0, z.mean()])
    with k.use(mat), k.nocollide():
        for a in range(len(ys) - 1):
            r0, r1 = (ring - (ring - mid) / np.maximum(np.abs(ring - mid).max(0), 1e-6) * off[b] for b in (a, a + 1))
            for (p, q, s, t) in zip(r0[:-1], r0[1:], r1[:-1], r1[1:]):
                k.face([(p[0], ys[a], p[1]), (t_ := (s[0], ys[a + 1], s[1])), (t[0], ys[a + 1], t[1]), (q[0], ys[a], q[1])]) if np.linalg.norm(p - q) > 1e-6 else None
    if cap:
        with k.use("under"), k.nocollide():
            k.face([(x, y0, h) for x, h in ring]) if y0 < 1 else None
            k.face([(x, y1, h) for x, h in ring[::-1]]) if y0 >= 1 else None


def person(k, x, y, z, yaw=0, seated=True, cloth="cloth1", scale=1.0):
    """A passenger of about 60 triangles, seen through a window."""
    if k.lod:
        return
    with k.nocollide(), k.at(x, y, z, yaw=yaw, scale=scale):
        hip = 0.45 if seated else 0.88
        with k.use(cloth):
            k.lathe([(0.13, hip), (0.17, hip + 0.18), (0.2, hip + 0.42), (0.13, hip + 0.55), (0.06, hip + 0.6)], 6, crease=80)
            if seated:
                k.box(0.32, 0.42, 0.14, 0, -0.2, 0.4)
            else:
                k.lathe([(0.1, 0.0), (0.13, 0.5), (0.14, 0.9)], 5, crease=80)
        with k.use("skin"):
            k.sphere(0.1, 0, -0.02, hip + 0.7, 7, 1.2)
        with k.use("rubber"):
            k.lathe([(0.108, 0), (0.09, 0.06), (0, 0.09)], 6, 0, 0.01, hip + 0.74, crease=80)


def seat(k, x, y, z, yaw=0, h=0.92, two=False):
    """Seat that looks to -y (yaw 0); two: double width."""
    if k.lod:
        return
    w = 0.86 if two else 0.42
    with k.nocollide(), k.at(x, y, z, yaw=yaw):
        with k.use("seat"):
            k.box(w, 0.4, 0.09, 0, 0, 0.38, bottom=True)
            k.beam((0, 0.22, 0.42), (0, 0.32, h), 0.07, w, up=(1, 0, 0))
        with k.use("grey"):
            k.box(w * 0.7, 0.3, 0.38, 0, 0.02, 0)


def pole(k, x, y, z0, z1, mat="pole"):
    if k.lod == 0:
        with k.use(mat), k.nocollide():
            k.tube([(x, y, z0), (x, y, z1)], 0.017, 5, caps=False)


def rail_bar(k, a, b, r=0.016, mat="pole"):
    if k.lod == 0:
        with k.use(mat), k.nocollide():
            k.tube([a, b], r, 5, caps=False)


def room(k, y0, y1, hw, floor, ceil, step=1.6, power=2.6, lights=(0.62,), ceiling="inside"):
    """Floor, ceiling with light strips, and the lamps that light the interior (always on, as in service)."""
    if k.lod:
        return
    with k.nocollide():
        with k.use("floor"):
            k.flat([(-hw, y0), (hw, y0), (hw, y1), (-hw, y1)], floor)
        with k.use(ceiling):
            k.flat([(-hw, y0), (hw, y0), (hw, y1), (-hw, y1)], ceil, up=False)
        with k.use("tube"):
            for x in lights:
                for s in ((1, -1) if x else (1,)):
                    k.flat([(s * x - 0.07, y0 + 0.2), (s * x + 0.07, y0 + 0.2), (s * x + 0.07, y1 - 0.2), (s * x - 0.07, y1 - 0.2)], ceil - 0.02, up=False)
    n = max(1, round((y1 - y0) / step))
    for i in range(n):
        k.lamp(0, y0 + (y1 - y0) * (i + 0.5) / n, ceil - 0.25, power * 0.7)


def folding_door(k, b, u0, u1, v0, v1, lower, upper, line, slits, leaves=4, edge=0.075, sunk=0.03, rail=False, mid=0.02):
    """Folding door of the older cars: narrow leaves, painted like the wall (lower below `line`, upper above it), each with round-headed slits of glass [(v0, v1), ...]."""
    if k.lod == 0:
        b.paint("rubber", box(u0 - 0.018, v0 - 0.01, u1 + 0.018, v1 + 0.018), sunk, rim="rubber")
        b.paint("steel", box(u0, v0 - 0.02, u1, v0 + 0.015))
    w = (u1 - u0) / leaves
    for i in range(leaves):
        gap = [0.005 if 0 < j < leaves and j != leaves / 2 else mid if j == leaves / 2 else 0.0 for j in (i, i + 1)]
        a, c = u0 + i * w + gap[0], u0 + (i + 1) * w - gap[1]
        if k.lod == 0:
            b.paint(lower, box(a, v0 + 0.02, c, line), sunk)
            if v1 > line:
                b.paint(upper, box(a, line, c, v1), sunk)
        for g0, g1 in slits:
            b.pane(rr(a + edge, g0, c - edge, g1, min(0.06, (c - a) / 2 - edge - 0.004), 1) if k.lod == 0 else box(a + edge, g0, c - edge, g1), sunk, None)


def framed(k, b, u0, u1, v0, v1, r=0.07, split=None, mullion=False, bar="grey"):
    """Window in a rubber frame. split: height of the bar below the tilting pane; mullion: post in the middle."""
    b.pane(rr(u0, v0, u1, v1, r, 2 if k.lod == 0 else 1), 0.016, "rubber", frame=0.022)
    if k.lod == 0:
        if mullion:
            b.paint(bar, box((u0 + u1) / 2 - 0.018, v0 + 0.01, (u0 + u1) / 2 + 0.018, v1 - 0.01), 0.006)
        if split:
            b.paint(bar, box(u0 + 0.01, split, u1 - 0.01, split + 0.028), 0.006)


def furnish(k, b, y0, y1, floor, ceil, seats=(), poles=(), hw=1.13, bars=0.5, lift=0.1, bands=None, step=1.6, power=2.6, lights=(0.62,)):
    """Interior of a car. seats: (x, y, direction, double); direction 0 looks to -y. poles: (x, y). lift: height of the seats on their plinths."""
    if k.lod:
        return
    room(k, y0, y1, hw, floor, ceil, step, power, lights)
    b.lining(y0, y1, bands or [("grey", max(b.bottom, floor - 0.05), floor + 0.08), ("inside", floor + 0.08, ceil)])
    for y, s in ((y0, 1), (y1, -1)):                                # the ends of the room, with the dark passage to the next car
        with k.use("inside"), k.nocollide():
            q = [(-hw, y + 0.02 * s, floor), (hw, y + 0.02 * s, floor), (hw, y + 0.02 * s, ceil), (-hw, y + 0.02 * s, ceil)]
            k.face(q if s < 0 else q[::-1])
        with k.use("dark"), k.nocollide():
            q = [(-0.55, y + 0.03 * s, floor), (0.55, y + 0.03 * s, floor), (0.55, y + 0.03 * s, floor + 1.95), (-0.55, y + 0.03 * s, floor + 1.95)]
            k.face(q if s < 0 else q[::-1])
    for x, y, yaw, two in seats:
        seat(k, x, y, floor + (lift if two else 0.0), yaw, two=two)
    for x, y in poles:
        pole(k, x, y, floor, ceil)
    if bars:
        for s in (1, -1):
            rail_bar(k, (s * bars, y0 + 0.2, floor + 1.8), (s * bars, y1 - 0.2, floor + 1.8))


def crowd(k, floor, places, lift=0.1):
    """Passengers: (x, y, direction, seated)."""
    for i, (x, y, yaw, seated) in enumerate(places):
        person(k, x, y, floor + (lift if seated else 0), yaw, seated, f"cloth{i % 3 + 1}", 0.94 + 0.1 * (i * 0.37 % 1))


def partition(k, y, hw, z0, z1, holes=(), mat="grey"):
    """Wall across the car with openings (x0, z0, x1, z1), seen from both sides."""
    if k.lod:
        return
    area = box(-hw, z0, hw, z1).difference(shapely.union_all([box(*h) for h in holes]) if holes else Polygon())
    with k.use(mat), k.nocollide():
        for p in _parts(area):
            v, f = _earcut(p)
            q = np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]])
            k.mesh(q, f)
            k.mesh(q + [0, 0.02, 0], f[:, ::-1])


def side_panels(x, y0, y1, z0, z1):
    """Corners of a display on both sides of a car (as seen from outside: bottom left, bottom right, top right, top left)."""
    return [[(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(-x, y1, z0), (-x, y0, z0), (-x, y0, z1), (-x, y1, z1)]]


def side_display(k, b, y0, y1, z0, z1, x):
    """Display behind an opening in the glass of both sides. Gives the corners for info.display."""
    q = side_panels(x, y0, y1, z0, z1)
    b.paint(None, box(y0, z0, y1, z1), max(b.w((z0 + z1) / 2) - x + 0.02, 0.03), rim="under", level=1)
    if k.lod < 2:
        with k.use("display"), k.nocollide():
            for p in q:
                k.face(p)
    return q


def cab(k, b, y1, floor, ceil, mat="dark"):
    """Walls, floor and ceiling of the driver's cab, from the front to the wall behind him."""
    if k.lod:
        return
    b.lining(b.u0 - 1, y1, [(mat, floor, ceil + 0.35)])
    with k.nocollide(), k.use(mat):
        k.flat(b.outline(floor).intersection(box(-9, -9, 9, y1)), floor)
        k.flat(b.outline(ceil).intersection(box(-9, -9, 9, y1)), ceil, up=False)


def driver(k, x, y, floor, seat_mat="seat"):
    """Driver's seat with the driver, console in front of him."""
    if k.lod:
        return
    with k.nocollide(), k.at(x, y, floor):
        with k.use(seat_mat):
            k.box(0.46, 0.44, 0.12, 0, 0, 0.42, bottom=True)
            k.beam((0, 0.22, 0.5), (0, 0.32, 1.25), 0.09, 0.44, up=(1, 0, 0))
        with k.use("white"):
            k.lathe([(0.15, 0.5), (0.18, 0.7), (0.2, 0.95), (0.13, 1.08), (0.055, 1.13)], 8, y=0.02, crease=80)
            for s in (1, -1):
                k.tube([(s * 0.2, 0.02, 0.98), (s * 0.25, -0.14, 0.78), (s * 0.16, -0.42, 0.8)], 0.05, 5)
        with k.use("skin"):
            k.sphere(0.105, 0, 0, 1.24, 8, 1.2)
        with k.use("rubber"):
            k.lathe([(0.112, 0), (0.095, 0.06), (0, 0.1)], 8, 0, 0.012, 1.27, crease=80)


def coupler(k, z, w=0.62):
    """Coupler of the front, wrapped in canvas with two straps. z: height of its lower edge."""
    if k.lod == 2:
        return
    p = rr(-w / 2, -0.26, w / 2, 0.40, 0.12, 2) if k.lod == 0 else box(-w / 2, -0.26, w / 2, 0.40)
    with k.nocollide(), k.use("canvas"):
        k.frustum(p, 0.30, 0.92, z, top=False)
        k.frustum(affinity.scale(p, 0.92, 0.92), 0.13, 0.55, z + 0.30)
        if k.lod == 0:
            k.flat(p, z, up=False)
            for x in (-0.17, 0.13):
                k.beam((x, -0.275, z + 0.01), (x, -0.255, z + 0.30), 0.045, 0.02, up=(0, -1, 0), caps=False)


def lamp_at(k, body, u, v, r, mat="headlight", side=0):
    """Round lamp in the skin: a glass that lies in a dark ring."""
    body.paint("dark", disc(u, v, r + 0.02, 14), 0.0, side, level=0)
    body.paint(mat, disc(u, v, r, 14 if k.lod == 0 else 6), 0.02, side, "steel", level=1)


def mirror(k, foot, out, w=0.2, h=0.42, d=0.1, mat="black"):
    """Outside mirror on an arm, on both sides. foot, out: ends of the arm for the right side; the housing hangs at `out`."""
    if k.lod == 2:
        return
    for s in (1, -1):
        a, b = np.array(foot) * [s, 1, 1], np.array(out) * [s, 1, 1]
        with k.use(mat), k.nocollide():
            bar(k, a, b, 0.022)
            if k.lod == 0:
                p = rr(-w / 2, -h / 2, w / 2, h / 2, 0.045, 2)
                with k.at(b[0], b[1], b[2] - h * 0.35, yaw=-6 * s):
                    c = np.asarray(orient(p).exterior.coords)[:-1]
                    k.face([(x, -d / 2, z) for x, z in c])
                    k.face([(x, d / 2, z) for x, z in c[::-1]])
                    for (x0, z0), (x1, z1) in zip(c, np.roll(c, -1, 0)):
                        k.face([(x1, -d / 2, z1), (x0, -d / 2, z0), (x0, d / 2, z0), (x1, d / 2, z1)])
            else:
                k.box(w, d, h, b[0], b[1], b[2] - h * 0.85, bottom=True)


def wiper(k, body, foot, tip, blade=0.75, r=0.012, lift=0.03):
    """Wiper that rests on the windscreen: from foot (u, v) to tip (u, v) on the right half; negative u values beyond the middle are not possible, so it is given in x."""
    if k.lod:
        return
    pts = []
    for x, v in (foot, tip):
        p, n = body.point(body.fu(abs(x)), v)
        q = p + n * lift
        pts.append(q * [1 if x >= 0 else -1, 1, 1])
    with k.use("rubber"), k.nocollide():
        k.tube(pts, r, 4)
        m, d = pts[1], pts[1] - pts[0]
        d = d / np.linalg.norm(d)
        k.beam(m - d * blade * 0.55, m + d * blade * 0.45, 0.02, 0.03)


def unit(model, turned=False, lamps=None):
    """Entry of a vehicle's list. lamps: "head", "tail" or "off" for a body with a cab. The files hold the white lamps switched on, the engine makes the other two cases with a palette (docs/VEHICLES.md)."""
    return {"model": model, "turned": turned, **({"lamps": lamps} if lamps else {})}


def finish(name, models, info):
    """Writes web/data/vehicles/<name>.json."""
    d = common.DATA / "vehicles"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps({"bodies": models, **info}, separators=(",", ":")))
    print(f"{name}.json: {len(models)} bodies")


def ship(name, build, edges=(), display=(), lights=None, doors=(), shows=None, rays=(64, 32, 16)):
    """Writes one body into web/data/vehicles/, with the corners in the order that takes the fewest bytes."""
    r = lambda q: [[round(float(c), 3) for c in p] for p in q]
    info = {"edges": list(edges), "display": [r(q) for q in display], "shows": list(shows or ["both"] * len(display)), "lights": lights or {}, "doors": list(doors)}
    if len(info["shows"]) != len(info["display"]):
        raise ValueError(f"{name}: {len(info['display'])} displays, but {len(info['shows'])} words about what they show")
    export(name, build, group="vehicles", rays=rays, solid_level=2, info=info)
    path = common.DATA / "vehicles" / f"{name}.bin"
    meta, a = container.read(path)
    out = {}
    for v, i in (("v0", "i0"), ("v1", "i1"), ("v2", "i2"), ("cv", "ci")):
        c, f, starts = meshcode.order(a[v], a[i].reshape(-1).astype(np.uint32), [[0, len(a[v]), 0, a[i].size]])
        out[v], out[i] = (c, "places" if c.shape[1] > 3 else "steps"), (f.astype(np.uint16) if len(c) < 65536 else f, "walk", starts)
    size, _ = container.write(path, meta, out)
    print(f"{name}: {size / 1024:.0f} KB")


def main(parts, after):
    """Command line of the scripts. `python rail_x.py`: all bodies and the list of the type; `python rail_x.py <body> ...`: only these; `python rail_x.py preview <folder> [body ...]`: pictures without
    a browser. A builder leaves what it knows about itself in k.about (edges, display, lights, doors)."""
    a = sys.argv[1:]
    if a[:1] == ["preview"]:
        for name in a[2:] or parts:
            for lod in (0, 1, 2):
                preview(parts[name], f"{a[1]}/{name}_{lod}.png", lod=lod, size=(560, 380))
        return
    for name in a or parts:
        k = Kit(0)
        parts[name](k)
        ship(name, parts[name], **k.about)
    after()
