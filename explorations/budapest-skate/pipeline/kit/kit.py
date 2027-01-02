"""Modelling kit: landmarks, vehicles and street furniture are written as Python functions that call these primitives.

    from kit import Kit, export, rect, arched

    def build(k):
        k.material("stone", "#d8cdb6", pattern="ashlar", size=(1.1, 0.45))
        with k.use("stone"):
            k.box(20, 10, 12)
    export("example", build, e=411, n=1024, front=270)

Local frame: x to the right, y away from the viewer (the main facade looks towards -y), z up, metres. The ground is z = 0.
Every primitive also makes texture coordinates in metres (u horizontal, v upwards), so patterns such as stone courses run around corners.

Levels of detail come from the same function: k.min is the size (metres) below which features are left out, k.seg(n) reduces round
things. Level 0 is seen from the street, level 1 from about 250 m, level 2 from 900 m and is loaded for the whole city, so it must stay below
a few thousand triangles.

See docs/LANDMARK_KIT.md.
"""
import contextlib
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import mapbox_earcut
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
import container  # noqa: E402
from . import windows  # noqa: E402

TOOL = common.BUILD / "bin" / "meshtool"
MIN_SIZE = [0.0, 0.25, 1.1]                                        # smallest feature of each level, metres
SEGMENTS = [1.0, 0.6, 0.35]                                        # share of the segments of round things
TWO_STONES = ("ashlar", "brick", "rustic")                           # patterns whose blocks can have two colours
PATTERNS = ["none", "ashlar", "brick", "tiles", "diamond", "seams", "planks", "panes", "rustic", "paving", "bands", "scales", "lattice", "corrugated", "number", "carved"]
MOTIFS = ["scroll", "leaves", "key", "rosettes", "braid", "garland", "eggs", "teeth", "net"]     # of the pattern "carved", as in carving() of models.js
KINDS = ["solid", "window", "glass", "light"]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [float(v) for v in c]


def linear(c):
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in rgb(c)]


# ---- openings in walls: (polygon in x, z; kind of filling) ----
def polygon(points, fill="window"):
    return Polygon(points), fill


def rect(x, z, w, h, fill="window"):
    """Rectangular opening: centre x, sill z, width, height."""
    return Polygon([(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]), fill


def arched(x, z, w, h, fill="window", n=10):
    """Round-headed opening; h is the height to the top of the arch."""
    a = np.linspace(0, math.pi, n + 1)
    top = [(x + w / 2 * math.cos(t), z + h - w / 2 + w / 2 * math.sin(t)) for t in a]
    return Polygon([(x - w / 2, z), (x + w / 2, z), *top]).buffer(0), fill


def segmental(x, z, w, h, rise=None, fill="window", n=8):
    """Opening with a flat curved head."""
    rise = rise or w * 0.18
    r = (w * w / 4 + rise * rise) / (2 * rise)
    a0 = math.asin(w / 2 / r)
    top = [(x + r * math.sin(t), z + h - r + r * math.cos(t)) for t in np.linspace(a0, -a0, n + 1)]
    return Polygon([(x - w / 2, z), (x + w / 2, z), *top]).buffer(0), fill


def pointed(x, z, w, h, fill="window", n=6):
    """Gothic arch made of two circles with the width as radius."""
    spring = z + h - w * math.sqrt(3) / 2
    a = np.linspace(0, math.pi / 3, n + 1)
    right = [(x - w / 2 + w * math.cos(t), spring + w * math.sin(t)) for t in a]
    left = [(x + w / 2 - w * math.cos(t), spring + w * math.sin(t)) for t in a[::-1]]
    return Polygon([(x - w / 2, z), (x + w / 2, z), *right, *left[1:]]).buffer(0), fill


def round_(x, z, r, fill="window", n=20):
    return Polygon([(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]), fill


def _earcut(poly):
    """Corners [n, 2] and triangles [m, 3], counter-clockwise."""
    poly = orient(poly)
    rings = [np.asarray(poly.exterior.coords)[:-1]] + [np.asarray(q.coords)[:-1] for q in poly.interiors]
    v = np.concatenate(rings)[:, :2]
    f = mapbox_earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    flip = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]) < 0
    f[flip] = f[flip][:, ::-1]
    return v, f


def _parts(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-6]


def as_poly(p):
    return p if isinstance(p, Polygon) else Polygon(p)


def gapped(path, gaps, closed=False):
    """Pieces of a path [(x, y), ...] without what lies around the gaps [(x, y, width), ...]: a plinth stops at the doors of its wall."""
    line = shapely.LineString([*path, path[0]] if closed else path)
    left = shapely.line_merge(line.difference(shapely.union_all([shapely.Point(x, y).buffer(w / 2) for x, y, w in gaps])))
    return [[tuple(c) for c in q.coords] for q in shapely.get_parts(left)]


class Kit:
    def __init__(self, lod=0, seed=1):
        self.lod, self.min, self.rng = lod, MIN_SIZE[lod], np.random.default_rng(seed)
        self.M = np.eye(4)
        self.palette, self.names = [], {}
        self.mat = None
        self.v, self.n, self.uv, self.f, self.m, self.aux, self.solid = [], [], [], [], [], [], []
        self.count = 0
        self.lights = []
        self.collide = True

    # ---- materials ----
    def material(self, name, color, rough=0.85, metal=0.0, pattern="none", size=(1.0, 1.0), strength=1.0, color2=None, color3=None, vary=0.08, line=0.012,
                 kind="solid", tex=None, tex_scale=2.0, tint=False, lit=0.5, cold=False, sash=None, inside=None, scrolls=False, motif=None):
        """Defines a material. size: of the pattern in metres (block or pane width, height). color2: joints, mortar, window frames, second roof colour.
        line: width of joints or bars in metres. vary: difference between blocks. tex: name of a surface texture for fine grain. tint: colour is multiplied by the
        colour of the instance (vehicles). lit: share of windows with light in the evening, for kind "window"; strength of the light for kind "light".
        cold: the floodlight on it is cold white instead of warm.
        color3 on stone and brick (patterns ashlar, brick, rustic): about a quarter of the stones have this colour. scrolls: a lattice of wrought iron, one ornament of rings in each field of the size of the pattern,
        so its height is the height of the railing.
        motif, for the pattern "carved": relief in stone, stucco, wood or zinc without a triangle. size: length of one piece and height of the band, whose lower edge has to lie at v = 0 of the texture coordinates
        (shared_known_city.carved() does it); strength: depth, 1 is an eighth of the height; color2: the ground, darker by itself.
        For kind "window" with the pattern "panes" (kit/windows.py): color2 is the frame, line the width of the bars (the outer frame is a third wider), color3, if given, the colour of the blinds;
        sash: "grid" (parts of the size of the pattern) or "transom" (casements as wide as the pattern under a light of their own); inside: "home" (curtains, blinds), "hall" (shops, halls), "plain"
        (small panes, dark churches); without it the name and the size of the panes decide."""
        if pattern not in PATTERNS:
            raise ValueError(f"unknown pattern {pattern}")
        if sash not in (None, *windows.SASH) or inside not in (None, *windows.INSIDE):
            raise ValueError(f"{name}: sash is one of {windows.SASH}, inside one of {windows.INSIDE}")
        c2 = rgb(color2) if color2 is not None else [v * 0.55 for v in rgb(color)]
        c3 = rgb(color3) if color3 is not None else c2
        e = dict(name=name, color=rgb(color), rough=rough, metal=metal, pattern=PATTERNS.index(pattern), size=[float(s) for s in size], strength=strength, color2=c2, color3=c3,
                 vary=vary, line=line, kind=KINDS.index(kind), tex=tex, texScale=tex_scale, tint=tint, lit=lit)
        if cold:                                                     # only where it is so: the palettes of the finished files do not have the word
            e["cold"] = True
        if kind == "window":
            e.update({k: v for k, v in (("sash", sash), ("inside", inside), ("blind", color3 is not None)) if v})
        if scrolls and pattern != "lattice":
            raise ValueError(f"{name}: scrolls belong to the pattern lattice")
        if (pattern == "carved") != (motif is not None) or motif not in (None, *MOTIFS):
            raise ValueError(f"{name}: the pattern carved needs a motif, one of {MOTIFS}, and no other pattern has one")
        if motif:
            e["texScale"] = MOTIFS.index(motif)
        if scrolls or pattern in TWO_STONES and color3 is not None:
            e["second"] = True                                       # the second form of the pattern (models.js)
        if name in self.names:
            self.palette[self.names[name]] = e
        else:
            self.names[name] = len(self.palette)
            self.palette.append(e)
        if self.mat is None:
            self.mat = self.names[name]

    @contextlib.contextmanager
    def use(self, name):
        old, self.mat = self.mat, self.names[name]
        yield self
        self.mat = old

    # ---- frames ----
    @contextlib.contextmanager
    def at(self, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, scale=1):
        """Moves the local frame. Angles in degrees: yaw turns counter-clockwise seen from above, pitch lifts the +y end, roll lifts the +x end."""
        old = self.M
        a, b, c = np.radians([yaw, pitch, roll])
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        Ry = np.array([[math.cos(c), 0, -math.sin(c)], [0, 1, 0], [math.sin(c), 0, math.cos(c)]])
        T = np.eye(4)
        T[:3, :3] = Rz @ Rx @ Ry @ np.diag(np.broadcast_to(np.asarray(scale, float), 3))
        T[:3, 3] = (x, y, z)
        self.M = old @ T
        yield self
        self.M = old

    @contextlib.contextmanager
    def along(self, p0, p1, z=0):
        """Frame on a wall line: x runs from p0 to p1, the outside is -y (p0 -> p1 counter-clockwise around the building). Gives the length."""
        d = np.subtract(p1, p0)
        with self.at(p0[0], p0[1], z, yaw=math.degrees(math.atan2(d[1], d[0]))):
            yield float(np.hypot(*d))

    def sides(self, poly, z=0):
        """Loop over the outer walls of a footprint: for length in k.sides(poly): ... draws in the frame of each wall (x from its start, outside is -y)."""
        c = np.asarray(orient(as_poly(poly)).exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            with self.along(a, b, z) as length:
                yield length

    def mirrored(self, axis="x"):
        """for _ in k.mirrored("x"): ... draws twice, the second time mirrored."""
        old = self.M
        for s in (1, -1):
            T = np.eye(4)
            T["xyz".index(axis), "xyz".index(axis)] = s
            self.M = old @ T
            yield s
        self.M = old

    def ring(self, n, r=0, start=0, sweep=360):
        """for a in k.ring(8, 5): ... n frames on a circle of radius r; -y looks outwards."""
        for i in range(n):
            a = start + sweep * i / (n if sweep == 360 else max(1, n - 1))
            t = math.radians(a)
            with self.at(r * math.cos(t), r * math.sin(t), 0, yaw=a + 90):
                yield a

    def row(self, n, step, axis="x", center=True):
        for i in range(n):
            d = (i - (n - 1) / 2 if center else i) * step
            with self.at(*((d, 0, 0) if axis == "x" else (0, d, 0) if axis == "y" else (0, 0, d))):
                yield i

    @contextlib.contextmanager
    def nocollide(self):
        old, self.collide = self.collide, False
        yield self
        self.collide = old

    # ---- size of features ----
    def seg(self, n, least=3):
        return max(least, int(round(n * SEGMENTS[self.lod])))

    def small(self, *size):
        """True if a feature of this size is left out at the current level: its second largest dimension counts."""
        s = sorted(abs(float(x)) for x in size)
        d = s[-2] if len(s) > 1 else s[0]
        return d * self._scale() < self.min

    def _scale(self):
        return abs(np.linalg.det(self.M[:3, :3])) ** (1 / 3)

    # ---- raw geometry ----
    def mesh(self, v, f, uv=None, n=None, aux=0):
        """Triangles in the local frame. n: normals per corner (smooth) or None for flat faces. uv in metres; made from the position when missing."""
        v, f = np.asarray(v, float).reshape(-1, 3), np.asarray(f, int).reshape(-1, 3)
        if not len(f):
            return
        R = self.M[:3, :3]
        flip = np.linalg.det(R) < 0
        if n is None:                                              # corners are split so that every face is flat
            p = v[f]
            fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            ln = np.linalg.norm(fn, axis=1)
            keep = ln > 1e-10
            f, fn, p = f[keep], fn[keep] / ln[keep][:, None], p[keep]
            if uv is None:
                uvw = self._plane_uv(p.reshape(-1, 3), np.repeat(fn, 3, 0))
            else:
                uvw = np.asarray(uv, float)[f].reshape(-1, 2)
            v, n, uv, f = p.reshape(-1, 3), np.repeat(fn, 3, 0), uvw, np.arange(len(f) * 3).reshape(-1, 3)
        else:
            n = np.asarray(n, float).reshape(-1, 3)
            uv = self._plane_uv(v, n) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        w = v @ R.T + self.M[:3, 3]
        nn = n @ np.linalg.inv(R)
        nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
        if flip:
            f = f[:, ::-1]
        self.v.append(w); self.n.append(nn); self.uv.append(uv); self.f.append(f + self.count)
        self.m.append(np.full(len(f), self.mat)); self.aux.append(np.broadcast_to(np.asarray(aux, float), len(w)).copy()); self.solid.append(np.full(len(f), self.collide))
        self.count += len(w)

    @staticmethod
    def _plane_uv(p, n):
        """u along the horizontal direction of the face, v up the face (for level faces: x, y)."""
        t = np.column_stack([-n[:, 1], n[:, 0], np.zeros(len(n))])
        l = np.linalg.norm(t, axis=1)
        level = l < 0.05
        t[level] = (1, 0, 0)
        t[~level] /= l[~level][:, None]
        b = np.cross(n, t)
        steep = np.abs(n[:, 2]) < 0.05                              # walls: v is the height itself
        return np.column_stack([(p * t).sum(1), np.where(steep, p[:, 2], (p * b).sum(1))])

    def face(self, points, uv=None):
        """One flat polygon in space, counter-clockwise seen from outside."""
        p = np.asarray(points, float)
        if len(p) in (3, 4) and uv is None:
            return self.mesh(p, [[0, 1, 2]] if len(p) == 3 else [[0, 1, 2], [0, 2, 3]])
        n = np.zeros(3)
        for a, b in zip(p, np.roll(p, -1, 0)):
            n += np.cross(a, b)
        n /= np.linalg.norm(n)
        t = np.cross([0, 0, 1], n) if abs(n[2]) < 0.9 else np.cross(n, np.cross([1, 0, 0], n))
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        v, f = _earcut(Polygon(np.column_stack([p @ t, p @ b])))
        o = n * (p @ n).mean()
        self.mesh(v[:, :1] * t + v[:, 1:] * b + o, f, uv)

    # ---- solids ----
    def box(self, w, d, h, x=0, y=0, z=0, bottom=False, top=True):
        """Box standing on z, centred on x, y."""
        if self.small(w, d, h):
            return
        a, b, c = w / 2, d / 2, h
        v = np.array([[-a, -b, 0], [a, -b, 0], [a, b, 0], [-a, b, 0], [-a, -b, c], [a, -b, c], [a, b, c], [-a, b, c]], float) + [x, y, z]
        q = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]] + ([[4, 5, 6, 7]] if top else []) + ([[3, 2, 1, 0]] if bottom else [])
        self.mesh(v, [t for s in q for t in ((s[0], s[1], s[2]), (s[0], s[2], s[3]))])

    def prism(self, poly, z0, z1, top=True, bottom=False, sides=True):
        """Vertical walls over a footprint (points or shapely polygon, holes allowed)."""
        for p in _parts(as_poly(poly)):
            p = orient(p)
            if sides:
                for ring in [p.exterior, *p.interiors]:
                    c = np.asarray(ring.coords)[:, :2]
                    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
                    for i in range(len(c) - 1):
                        a, b = c[i], c[i + 1]
                        self.mesh([[*a, z0], [*b, z0], [*b, z1], [*a, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[run[i], z0], [run[i + 1], z0], [run[i + 1], z1], [run[i], z1]])
            if top:
                self.flat(p, z1)
            if bottom:
                self.flat(p, z0, up=False)

    def flat(self, poly, z, up=True):
        """Level surface."""
        for p in _parts(as_poly(poly)):
            v, f = _earcut(p)
            self.mesh(np.column_stack([v, np.full(len(v), z)]), f if up else f[:, ::-1])

    def lathe(self, profile, n=24, x=0, y=0, z=0, a0=0, a1=360, crease=35, r_uv=None):
        """Turns a profile [(radius, height), ...] (from bottom to top) around the vertical axis. Edges sharper than `crease` degrees stay sharp."""
        pr = np.asarray(profile, float)
        if self.small(2 * pr[:, 0].max(), 2 * pr[:, 0].max(), np.ptp(pr[:, 1])):
            return
        n = self.seg(n, 4 if a1 - a0 >= 359 else 1)
        d = np.diff(pr, axis=0)
        ln = np.hypot(d[:, 0], d[:, 1])
        d, keep = d[ln > 1e-9], np.flatnonzero(ln > 1e-9)
        nrm = np.column_stack([d[:, 1], -d[:, 0]]) / np.hypot(d[:, 0], d[:, 1])[:, None]                      # outward for a profile that rises
        ang = np.radians(np.linspace(a0, a1, n + 1))
        ca, sa = np.cos(ang), np.sin(ang)
        arc = np.concatenate([[0], np.cumsum(ln)])
        ru = r_uv or pr[:, 0].max()
        cosc = math.cos(math.radians(crease))
        for k, i in enumerate(keep):
            na = nb = nrm[k]
            if k > 0 and nrm[k] @ nrm[k - 1] > cosc:
                na = nrm[k] + nrm[k - 1]
            if k + 1 < len(keep) and nrm[k] @ nrm[k + 1] > cosc:
                nb = nrm[k] + nrm[k + 1]
            na, nb = na / np.linalg.norm(na), nb / np.linalg.norm(nb)
            (r0, z0), (r1, z1) = pr[i], pr[i + 1]
            lo = np.column_stack([r0 * ca, r0 * sa, np.full(n + 1, z0)])
            hi = np.column_stack([r1 * ca, r1 * sa, np.full(n + 1, z1)])
            v = np.concatenate([lo, hi]) + [x, y, z]
            nn = np.concatenate([np.column_stack([na[0] * ca, na[0] * sa, np.full(n + 1, na[1])]), np.column_stack([nb[0] * ca, nb[0] * sa, np.full(n + 1, nb[1])])])
            uv = np.concatenate([np.column_stack([ang * ru, np.full(n + 1, arc[i] + z)]), np.column_stack([ang * ru, np.full(n + 1, arc[i + 1] + z)])])
            j = np.arange(n)
            f = []
            if r0 > 1e-6:
                f.append(np.column_stack([j, j + 1, j + n + 2]))
            if r1 > 1e-6:
                f.append(np.column_stack([j, j + n + 2, j + n + 1]))
            self.mesh(v, np.concatenate(f), uv, nn)

    def cylinder(self, r, h, x=0, y=0, z=0, n=16, top=True, r1=None):
        r1 = r if r1 is None else r1
        self.lathe([(r, 0), (r1, h)] + ([(0, h)] if top and r1 > 0 else []), n, x, y, z)

    def cone(self, r, h, x=0, y=0, z=0, n=16):
        self.lathe([(r, 0), (0, h)], n, x, y, z)

    def sphere(self, r, x=0, y=0, z=0, n=12, squash=1.0):
        m = max(3, self.seg(n) // 2)
        self.lathe([(r * math.cos(t), r * squash * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, m + 1)], n, x, y, z, crease=80)

    def dome(self, r, h=None, x=0, y=0, z=0, n=32, rows=8, r_top=0, ribs=0, rib=(0.35, 0.25), rib_mat=None):
        """Half ellipsoid of height h, optionally open at the top (for a lantern) and with ribs (width, depth)."""
        h = h or r
        t1 = math.acos(min(1, r_top / r))
        prof = [(r * math.cos(t), h * math.sin(t)) for t in np.linspace(0, t1, self.seg(rows, 3) + 1)]
        self.lathe(prof, n, x, y, z, crease=80)
        if ribs and not self.small(rib[0], rib[0], h):
            with self.use(rib_mat) if rib_mat else contextlib.nullcontext():
                pts = np.array(prof)
                for i in range(ribs):
                    a = 2 * math.pi * (i + 0.5) / ribs
                    path = np.column_stack([x + pts[:, 0] * math.cos(a), y + pts[:, 0] * math.sin(a), z + pts[:, 1]])
                    self._strip(path, (-math.sin(a), math.cos(a), 0), rib[0], rib[1], center=(x, y, z))

    def _strip(self, path, side, w, d, center):
        """A raised band along a curve on a dome."""
        s = np.asarray(side, float) * w / 2
        out = path - np.asarray(center, float)
        out = out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None] * d
        for i in range(len(path) - 1):
            a, b, oa, ob = path[i], path[i + 1], out[i], out[i + 1]
            self.face([a - s + oa, a + s + oa, b + s + ob, b - s + ob]); self.face([a + s, b + s, b + s + ob, a + s + oa]); self.face([a - s, a - s + oa, b - s + ob, b - s])

    def sweep(self, profile, path, closed=False, z=0, caps=True):
        """Moulding: the profile [(out, up), ...] (from bottom to top) follows a level path [(x, y), ...]; "out" is to the right of the path, which is the outside when the
        path runs counter-clockwise around a building. Corners are mitred."""
        pr, P = np.asarray(profile, float), np.asarray(path, float)[:, :2]
        if self.small(np.ptp(pr[:, 0]), np.ptp(pr[:, 1]), 1e3):
            return
        if closed and np.allclose(P[0], P[-1]):
            P = P[:-1]
        k = len(P)
        nxt = np.roll(P, -1, 0) - P
        ln = np.hypot(*nxt.T)
        dirs = nxt / np.maximum(ln, 1e-9)[:, None]
        out = np.column_stack([dirs[:, 1], -dirs[:, 0]])
        off = np.zeros((k, 2))
        for i in range(k):
            a, b = out[(i - 1) % k], out[i]
            if not closed and i == 0:
                a = b
            if not closed and i == k - 1:
                b = a
            m = a + b
            m = m / max(np.linalg.norm(m), 1e-6)
            off[i] = m / max(0.35, m @ a)
        run = np.concatenate([[0], np.cumsum(ln)])
        arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))])
        for i in range(k if closed else k - 1):
            j = (i + 1) % k
            for q in range(len(pr) - 1):
                (o0, u0), (o1, u1) = pr[q], pr[q + 1]
                a, b, c, d = P[i] + off[i] * o0, P[j] + off[j] * o0, P[j] + off[j] * o1, P[i] + off[i] * o1
                self.mesh([[*a, z + u0], [*b, z + u0], [*c, z + u1], [*d, z + u1]], [[0, 1, 2], [0, 2, 3]],
                          uv=[[run[i], arc[q] + z], [run[i + 1], arc[q] + z], [run[i + 1], arc[q + 1] + z], [run[i], arc[q + 1] + z]])
        if not closed and caps and len(pr) > 2:
            for i, s in ((0, 1), (k - 1, -1)):
                pts = [[*(P[i] + off[i] * o), z + u] for o, u in pr]
                self.face(pts if s > 0 else pts[::-1])

    def cornice(self, path, out=0.6, h=0.7, z=0, closed=False, kind="classic"):
        """Ready profiles: classic (cavetto, corona, cyma), simple (step), string (thin course)."""
        o = {"classic": [(0, 0), (0.12, 0.05), (0.14, 0.2), (0.3, 0.34), (0.32, 0.4), (0.82, 0.44), (0.82, 0.66), (0.9, 0.74), (0.98, 0.9), (1.0, 1.0), (0, 1.12)],
             "simple": [(0, 0), (0.35, 0.3), (0.35, 0.45), (1, 0.55), (1, 1), (0, 1.1)], "string": [(0, 0), (1, 0.25), (1, 0.75), (0, 1)]}[kind]
        if self.lod:
            o = [(0, 0), (1, 0.45), (1, 1), (0, 1.1)]
        self.sweep([(a * out, b * h) for a, b in o], path, closed, z)

    def beam(self, a, b, w, h=None, up=(0, 0, 1), caps=True):
        """Square bar between two points in space, w across, h along `up`."""
        h = h or w
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        if L < 1e-6 or self.small(w, h, L):
            return
        d = (b - a) / L
        s = np.cross(d, up)
        s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-6 else np.cross(d, (1, 0, 0)) / np.linalg.norm(np.cross(d, (1, 0, 0)))
        t = np.cross(s, d)
        c = [a + s * (sx * w / 2) + t * (sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        e = [p + d * L for p in c]
        v = np.array(c + e)
        for i in range(4):
            j = (i + 1) % 4
            wd = np.linalg.norm(c[j] - c[i])
            self.mesh(v[[i, i + 4, j + 4, j]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, wd], [0, wd]])
        if caps:
            self.mesh(v[:4], [[0, 1, 2], [0, 2, 3]]); self.mesh(v[4:], [[2, 1, 0], [3, 2, 0]])

    def tube(self, path, r, n=6, caps=True):
        """Round bar along a line in space. r: one radius or one for each point."""
        P = np.asarray(path, float)
        R = np.broadcast_to(np.asarray(r, float), len(P))
        if self.small(2 * R.max(), 2 * R.max(), 1e3):
            return
        n = self.seg(n)
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        s = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        a = np.linspace(0, 2 * math.pi, n + 1)
        rings, nr, uv = [], [], []
        for i in range(len(P)):
            s = s - T[i] * (s @ T[i])
            s /= np.linalg.norm(s)
            b = np.cross(T[i], s)
            q = np.cos(a)[:, None] * s + np.sin(a)[:, None] * b
            rings.append(P[i] + q * R[i]); nr.append(q); uv.append(np.column_stack([a * R.max(), np.full(n + 1, run[i])]))
        f = []
        for i in range(len(P) - 1):
            o, j = i * (n + 1), np.arange(n)
            f += [np.column_stack([o + j, o + j + 1, o + j + n + 2]), np.column_stack([o + j, o + j + n + 2, o + j + n + 1])]
        self.mesh(np.concatenate(rings), np.concatenate(f), np.concatenate(uv), np.concatenate(nr))
        if caps and not self.lod:
            for ring, nn, order in ((rings[0], -T[0], -1), (rings[-1], T[-1], 1)):
                v = np.concatenate([ring[:-1], [ring[:-1].mean(0)]])
                j = np.arange(n)
                g = np.column_stack([j, (j + 1) % n, np.full(n, n)])
                self.mesh(v, g[:, ::order], n=np.broadcast_to(nn, (n + 1, 3)))

    def cable(self, a, b, sag, r, n=12, seg=5):
        t = np.linspace(0, 1, self.seg(n) + 1)
        p = np.outer(1 - t, a) + np.outer(t, b)
        p[:, 2] -= 4 * sag * t * (1 - t)
        self.tube(p, r, seg)

    # ---- walls with openings ----
    def wall(self, w, h, openings=(), depth=0.25, x=0, z=0, outline=None, glass="glass", frame=None, bars=(1, 2), bar=0.07, reveal=None, door="door", back=None, uv_offset=0):
        """Wall from x to x + w in the plane y = 0 that looks towards -y, with openings (rect, arched, pointed, round_, segmental).
        depth: how far windows lie behind the face. glass: material of the panes (kind "window"), whose pattern draws the bars; frame: material for real bars
        (bars = vertical, horizontal parts) at the nearest level. fill "open" leaves a hole, "blind" fills it with the wall material, "door" uses the material `door`."""
        poly = as_poly(outline) if outline is not None else shapely.box(x, z, x + w, z + h)
        keep = [(p, fill) for p, fill in openings if not self.small(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1], 1e3) or self.lod < 2 and p.area > 0.4]
        solid = poly.difference(shapely.union_all([p for p, _ in keep])) if keep else poly
        for part in _parts(solid):
            v, f = _earcut(part)
            self.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v + [uv_offset, 0])
        for p, fill in keep:
            for q in _parts(p.intersection(poly)):
                q = orient(q)
                c = np.asarray(q.exterior.coords)
                dp = depth if fill != "open" else max(depth, back or depth)
                if dp * self._scale() >= self.min * 0.6:
                    with self.use(reveal) if reveal else contextlib.nullcontext():
                        for a, b in zip(c[:-1], c[1:]):
                            if p.boundary.distance(shapely.Point((a + b) / 2)) > 1e-6:      # here the wall ends and the opening goes on in the wall above or below: a reveal would be a sheet across it
                                continue
                            self.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], dp, b[1]], [a[0], dp, a[1]]])
                else:
                    dp = 0
                if fill == "open":
                    continue
                mat = {"window": glass, "door": door}.get(fill)
                with self.use(mat) if mat else contextlib.nullcontext():
                    v, f = _earcut(q)
                    x0, z0, x1, z1 = q.bounds
                    self.mesh(np.column_stack([v[:, 0], np.full(len(v), dp), v[:, 1]]), f, uv=v - [x0, z0], aux=self.rng.random() if fill == "window" else 0)
                if frame and fill == "window" and self.lod == 0:
                    with self.use(frame), self.nocollide():
                        x0, z0, x1, z1 = q.bounds
                        for i in range(1, bars[0] + 1):
                            self._bar(q, x0 + (x1 - x0) * i / (bars[0] + 1), None, bar, dp)
                        for i in range(1, bars[1] + 1):
                            self._bar(q, None, z0 + (z1 - z0) * i / (bars[1] + 1), bar, dp)

    def _bar(self, q, x, z, w, y):
        x0, z0, x1, z1 = q.bounds
        strip = shapely.box(x - w / 2, z0, x + w / 2, z1) if x is not None else shapely.box(x0, z - w / 2, x1, z + w / 2)
        for p in _parts(strip.intersection(q)):
            v, f = _earcut(p)
            self.mesh(np.column_stack([v[:, 0], np.full(len(v), y - 0.04), v[:, 1]]), f, uv=v)

    def surround(self, opening, w=0.18, d=0.08, mat=None, sill=True):
        """Raised frame around an opening, with a sill."""
        p = opening[0] if isinstance(opening, tuple) else opening
        x0, z0, x1, z1 = p.bounds
        if self.small(w, d, z1 - z0):
            return
        with self.use(mat) if mat else contextlib.nullcontext():
            ring = p.buffer(w, join_style="mitre").difference(p).intersection(shapely.box(x0 - w * 2, z0, x1 + w * 2, z1 + w * 2))
            for q in _parts(ring):
                q = orient(q)
                v, f = _earcut(q)
                self.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)
                for rg in [q.exterior, *q.interiors]:
                    c = np.asarray(rg.coords)
                    for a, b in zip(c[:-1], c[1:]):
                        self.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], -d, b[1]], [a[0], -d, a[1]]])
            if sill:
                self.box(x1 - x0 + 2 * w + 0.16, d * 2.4, w * 0.8, (x0 + x1) / 2, -d * 0.6, z0 - w * 0.8)

    # ---- classical parts ----
    def column(self, h, r, x=0, y=0, z=0, order="corinthian", n=16, taper=0.85):
        """Round column with base and capital; h is the whole height."""
        if self.small(2 * r, 2 * r, h):
            return
        r1 = r * taper
        cap = {"doric": 0.9, "ionic": 1.0, "corinthian": 2.2, "gothic": 1.2, "plain": 0}[order] * r
        base = 0 if order in ("plain", "doric") else r * 0.9
        with self.at(x, y, z):
            if self.lod == 2:
                self.lathe([(r, 0), (r1, h)], 5)
                return
            if base:
                self.box(2.9 * r, 2.9 * r, base * 0.35)
                self.lathe([(1.4 * r, base * 0.35), (1.45 * r, base * 0.5), (1.32 * r, base * 0.65), (1.1 * r, base * 0.72), (1.22 * r, base * 0.85), (1.05 * r, base)], n, crease=60)
            e = [(r + (r1 - r) * t + 0.03 * r * math.sin(math.pi * t), base + (h - cap - base) * t) for t in (np.linspace(0, 1, 5) if self.lod == 0 else (0, 1))]
            self.lathe(e, n, crease=60)
            t = h - cap
            if order == "corinthian":
                self.lathe([(r1 * 1.05, t), (r1 * 1.1, t + cap * 0.05), (r1 * 1.0, t + cap * 0.1), (r1 * 1.25, t + cap * 0.38), (r1 * 1.1, t + cap * 0.42), (r1 * 1.4, t + cap * 0.7), (r1 * 1.2, t + cap * 0.74), (r1 * 1.55, t + cap * 0.9)], n, crease=20)
                self.box(3.1 * r1, 3.1 * r1, cap * 0.12, z=h - cap * 0.12, bottom=True)
            elif order == "ionic":
                self.lathe([(r1 * 1.05, t), (r1 * 1.25, t + cap * 0.35)], n)
                self.box(2.9 * r1, 2.3 * r1, cap * 0.4, z=t + cap * 0.35, bottom=True)
                self.box(2.7 * r1, 2.7 * r1, cap * 0.25, z=h - cap * 0.25, bottom=True)
            elif order == "doric":
                self.lathe([(r1, t), (r1 * 1.1, t + cap * 0.2), (r1 * 1.35, t + cap * 0.5)], n)
                self.box(2.9 * r1, 2.9 * r1, cap * 0.5, z=h - cap * 0.5, bottom=True)
            elif order == "gothic":
                self.lathe([(r1, t), (r1 * 1.15, t + cap * 0.1), (r1 * 1.05, t + cap * 0.2), (r1 * 1.4, t + cap * 0.8), (r1 * 1.5, h), (0, h)], n, crease=30)

    def pilaster(self, w, d, h, x=0, z=0, cap=True):
        """Flat pillar on a wall that looks towards -y."""
        self.box(w, d, h, x, -d / 2, z)
        if cap and self.lod < 2:
            self.box(w * 1.25, d * 1.5, h * 0.05, x, -d * 0.7, z + h * 0.95, bottom=True); self.box(w * 1.2, d * 1.4, h * 0.05, x, -d * 0.65, z)

    def balustrade(self, path, h=1.0, z=0, step=0.32, post=4.0, w=0.28, closed=False):
        """Stone railing with turned balusters along a level path."""
        P = [np.asarray(p, float) for p in path]
        if closed:
            P = P + [P[0]]
        if self.small(w * 2, h, 1e3):
            return
        for a, b in zip(P[:-1], P[1:]):
            with self.along(a, b, z) as L:
                if self.lod:
                    self.box(L, w * 0.6, h, L / 2)
                    continue
                self.box(L, w, h * 0.16, L / 2); self.box(L, w, h * 0.14, L / 2, 0, h * 0.86, bottom=True)
                m = max(1, round(L / post))
                for i in range(m + 1):
                    self.box(w * 1.2, w * 1.2, h * 1.04, L * i / m)
                k = max(1, int(L / step))
                r = min(step * 0.3, 0.11)
                for i in range(k):
                    self.lathe([(r * 0.7, h * 0.16), (r, h * 0.36), (r * 0.45, h * 0.62), (r * 0.7, h * 0.86)], 6, L * (i + 0.5) / k, 0, 0, crease=70)

    def pediment(self, w, h, d, z=0, tympanum=True, out=0.35, t=0.45):
        """Triangular gable over a portico: centred on x, front at y = 0, reaching back d metres."""
        with self.at(0, 0, z):
            if tympanum:
                self.face([[-w / 2, 0, 0], [w / 2, 0, 0], [0, 0, h]])
            for s in self.mirrored("x"):
                self.face([[0, -out, h + t], [w / 2 + out, -out, t], [w / 2 + out, d, t], [0, d, h + t]])
                if not self.small(t, out, 1e3):
                    L = math.hypot(w / 2 + out, h)
                    with self.at(0, 0, h, roll=-math.degrees(math.atan2(h, w / 2 + out))):
                        self.box(L, out + 0.1, t, L / 2, -out / 2, 0, bottom=True)
            if not self.small(t, out, 1e3):
                self.box(w + 2 * out, out + 0.1, t * 0.8, 0, -out / 2, -t * 0.8, bottom=True)

    def arch(self, w, h, thick, depth, z=0, kind="round", n=14):
        """Ring of stones around an arched opening (centre x = 0): width and height of the opening, thickness of the ring, depth of the reveal towards +y."""
        o = {"round": arched, "pointed": pointed, "segmental": segmental}[kind](0, z, w, h, n=self.seg(n, 4))[0]
        ring = o.buffer(thick, join_style="mitre").difference(o).intersection(shapely.box(-w, z, w, z + h + 2 * thick))
        self.plate(ring, depth)

    def plate(self, poly, depth, y=0):
        """A shape in x, z made solid from y to y + depth, front towards -y."""
        if depth <= 0:
            raise ValueError("plate: the depth must be positive; move the frame with k.at(y=...) to let it stand out of a wall")
        for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly)):
            p = orient(p)
            v, f = _earcut(p)
            self.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v)
            self.mesh(np.column_stack([v[:, 0], np.full(len(v), y + depth), v[:, 1]]), f[:, ::-1], uv=v)
            for ring in [p.exterior, *p.interiors]:
                c = np.asarray(ring.coords)
                for a, b in zip(c[:-1], c[1:]):
                    self.face([[a[0], y, a[1]], [a[0], y + depth, a[1]], [b[0], y + depth, b[1]], [b[0], y, b[1]]])

    # ---- roofs ----
    def hip_roof(self, poly, h, z=0, over=0.0):
        """Pyramid or hipped roof over a convex footprint: ridge along the longer axis of its rectangle."""
        p = orient(as_poly(poly).buffer(over, join_style="mitre") if over else as_poly(poly))
        c = np.asarray(p.exterior.coords)[:-1]
        box = np.asarray(orient(p.minimum_rotated_rectangle).exterior.coords)[:-1]
        e0, e1 = box[1] - box[0], box[2] - box[1]
        if np.hypot(*e0) < np.hypot(*e1):
            e0, e1 = e1, e0
        L, W = np.hypot(*e0), np.hypot(*e1)
        m, d = box.mean(0), e0 / L * max(0, L - W) / 2
        r0, r1 = m - d, m + d
        def ridge(q):
            t = np.clip((q - r0) @ (r1 - r0) / max((r1 - r0) @ (r1 - r0), 1e-9), 0, 1)
            return r0 + (r1 - r0) * t
        for a, b in zip(c, np.roll(c, -1, 0)):
            ra, rb = ridge(a), ridge(b)
            pts = [[*a, z], [*b, z], [*rb, z + h]] + ([[*ra, z + h]] if np.hypot(*(ra - rb)) > 1e-3 else [])
            self.face(pts)

    def gable_roof(self, w, d, h, z=0, over=0.4, ends=True, end_mat=None):
        """Ridge along y, centred on the origin, footprint w x d."""
        a, b = w / 2, d / 2
        k = h / a
        self.face([[a + over, -b - over, z - over * k], [a + over, b + over, z - over * k], [0, b + over, z + h], [0, -b - over, z + h]])
        self.face([[-a - over, b + over, z - over * k], [-a - over, -b - over, z - over * k], [0, -b - over, z + h], [0, b + over, z + h]])
        if ends:
            with self.use(end_mat) if end_mat else contextlib.nullcontext():
                self.face([[-a, -b, z], [a, -b, z], [0, -b, z + h]]); self.face([[a, b, z], [-a, b, z], [0, b, z + h]])

    def pyramid(self, poly, h, z=0, apex=None):
        c = np.asarray(orient(as_poly(poly)).exterior.coords)[:-1]
        m = np.asarray(apex) if apex is not None else c.mean(0)
        for a, b in zip(c, np.roll(c, -1, 0)):
            self.face([[*a, z], [*b, z], [*m, z + h]])

    def frustum(self, poly, h, scale, z=0, top=True):
        """Footprint that shrinks towards its centre (mansard, plinth)."""
        c = np.asarray(orient(as_poly(poly)).exterior.coords)[:-1]
        t = c.mean(0) + (c - c.mean(0)) * scale
        for i in range(len(c)):
            j = (i + 1) % len(c)
            self.face([[*c[i], z], [*c[j], z], [*t[j], z + h], [*t[i], z + h]])
        if top:
            self.flat(Polygon(t), z + h)

    # ---- steel ----
    def truss(self, a, b, h, panels, chord=0.3, web=0.18, kind="warren", up=(0, 0, 1), posts=True):
        """Lattice girder from a to b (lower chord), height h (number or function of 0..1)."""
        a, b, up = np.asarray(a, float), np.asarray(b, float), np.asarray(up, float)
        H = h if callable(h) else (lambda t: h)
        t = np.linspace(0, 1, panels + 1)
        lo = [a + (b - a) * s for s in t]
        hi = [p + up * H(s) for p, s in zip(lo, t)]
        for i in range(panels):
            self.beam(lo[i], lo[i + 1], chord, up=up, caps=False); self.beam(hi[i], hi[i + 1], chord, up=up, caps=False)
            if kind == "x":
                self.beam(lo[i], hi[i + 1], web, web * 0.5, up=up, caps=False); self.beam(hi[i], lo[i + 1], web, web * 0.5, up=up, caps=False)
            elif kind == "pratt":
                self.beam(*((hi[i], lo[i + 1]) if t[i] < 0.5 else (lo[i], hi[i + 1])), web, up=up, caps=False)
            else:
                self.beam(*((lo[i], hi[i + 1]) if i % 2 else (hi[i], lo[i + 1])), web, up=up, caps=False)
        if posts:
            for p, q in zip(lo, hi):
                self.beam(p, q, web, up=np.cross(b - a, up), caps=False)

    def fence(self, path, h=1.1, z=0, step=0.14, bar=0.02, rail=0.045, post=2.0):
        """Iron railing. Far away it becomes a single surface with the "lattice" pattern of its material."""
        for a, b in zip(path[:-1], path[1:]):
            with self.along(a, b, z) as L:
                if self.lod:
                    if h * self._scale() >= self.min:
                        self.face([[0, 0, 0], [L, 0, 0], [L, 0, h], [0, 0, h]]); self.face([[L, 0, 0], [0, 0, 0], [0, 0, h], [L, 0, h]])
                    continue
                self.beam((0, 0, h - rail / 2), (L, 0, h - rail / 2), rail); self.beam((0, 0, 0.12), (L, 0, 0.12), rail * 0.8)
                m = max(1, round(L / post))
                for i in range(m + 1):
                    self.box(rail * 1.3, rail * 1.3, h * 1.02, L * i / m)
                with self.nocollide():
                    k = max(1, int(L / step))
                    for i in range(1, k):
                        self.box(bar, bar, h - 0.14, L * i / k, 0, 0.12, top=False)

    def stairs(self, w, steps, rise=0.15, run=0.33, z=0):
        """Flight that climbs towards +y, starting at y = 0, centred on x."""
        if self.lod == 2:
            return self.face([[-w / 2, 0, z], [w / 2, 0, z], [w / 2, steps * run, z + steps * rise], [-w / 2, steps * run, z + steps * rise]])
        for i in range(steps):
            y, a = i * run, z + i * rise
            self.face([[-w / 2, y, a], [w / 2, y, a], [w / 2, y, a + rise], [-w / 2, y, a + rise]]); self.face([[-w / 2, y, a + rise], [w / 2, y, a + rise], [w / 2, y + run, a + rise], [-w / 2, y + run, a + rise]])
        prof = [(0, z)] + [p for i in range(steps) for p in ((i * run, z + (i + 1) * rise), ((i + 1) * run, z + (i + 1) * rise))] + [(steps * run, z)]
        self.face([[w / 2, y, a] for y, a in prof][::-1]); self.face([[-w / 2, y, a] for y, a in prof])

    # ---- figures ----
    def blobs(self, spec, res=0.05, smooth=0.6, tris=None, folds=False):
        """Organic shape from soft ellipsoids: [(x, y, z, rx, ry, rz[, yaw, pitch, roll]), ...] or capsules ("cap", ax, ay, az, bx, by, bz, r0, r1).
        res: cell size in metres; tris: reduce to about this many triangles. folds: the texture coordinates run round the upright axis and sway with the height, so that a material with the pattern
        "corrugated" makes the folds of a robe (shared_known_city.figure)."""
        size = [max(s[3:6]) if not isinstance(s[0], str) else max(s[7:9]) for s in spec]
        if self.small(max(size) * 2, max(size) * 2, max(size) * 2):
            return
        res = res * (1, 1.8, 4)[self.lod]
        key = hashlib.sha1(json.dumps([[float(q) if not isinstance(q, str) else q for q in s] for s in spec] + [res, smooth, tris], sort_keys=True).encode()).hexdigest()
        cache = common.BUILD / "kit_cache" / f"{key}.npz"
        if cache.exists():
            with np.load(cache) as d:
                v, f, n = d["v"], d["f"], d["n"]
        else:
            v, f, n = _blob_mesh(spec, res, smooth, tris if tris is None else int(tris * (1, 0.35, 0.12)[self.lod]))
            cache.parent.mkdir(exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=cache.parent, suffix=".npz", delete=False) as t:
                np.savez(t, v=v, f=f, n=n)
            os.replace(t.name, cache)
        uv = None
        if folds:
            turn = np.arctan2(v[:, 0], -v[:, 1])                     # 0 in front, the seam is at the back
            uv = np.column_stack([0.3 * turn + 0.035 * np.sin(5 * v[:, 2] + 2 * turn), v[:, 2]])
        self.mesh(v, f, uv=uv, n=n)

    def statue(self, h=2.0, pose="standing", x=0, y=0, z=0, yaw=0, res=None, tris=2500):
        """Human figure of height h (head to foot), looking towards -y. pose: standing, robe, raised (one arm up), seated, wings (angel)."""
        s = h / 1.8
        a = [(0, 0, 1.68, 0.1, 0.12, 0.14), ("cap", 0, 0.01, 1.5, 0, 0, 1.6, 0.06, 0.06), (0, 0, 1.3, 0.2, 0.13, 0.22), (0, 0, 1.02, 0.17, 0.12, 0.17)]
        legs = [("cap", -0.09, 0, 0.95, -0.1, -0.02, 0.5, 0.1, 0.07), ("cap", 0.09, 0, 0.95, 0.12, 0.03, 0.5, 0.1, 0.07), ("cap", -0.1, -0.02, 0.5, -0.1, 0.02, 0.06, 0.07, 0.05), ("cap", 0.12, 0.03, 0.5, 0.13, 0.08, 0.06, 0.07, 0.05),
                (-0.1, -0.05, 0.04, 0.05, 0.12, 0.04), (0.13, 0.02, 0.04, 0.05, 0.12, 0.04)]
        arm = lambda sx, el, hand: [("cap", sx * 0.2, 0, 1.43, *el, 0.06, 0.05), ("cap", *el, *hand, 0.05, 0.04)]
        if pose == "robe":
            a += [("cap", 0, 0.02, 1.05, 0, 0.03, 0.12, 0.19, 0.27)] + arm(-1, (-0.3, -0.05, 1.15), (-0.12, -0.2, 1.2)) + arm(1, (0.3, -0.05, 1.15), (0.14, -0.22, 1.25))
        elif pose == "raised":
            a += legs + arm(-1, (-0.32, 0, 1.18), (-0.28, -0.12, 0.95)) + arm(1, (0.34, -0.02, 1.62), (0.36, -0.08, 1.92)) + [("cap", 0, 0.1, 1.4, 0.02, 0.16, 0.5, 0.16, 0.2)]
        elif pose == "seated":
            a = [(p[0], p[1], p[2] - 0.42, *p[3:]) if not isinstance(p[0], str) else (p[0], p[1], p[2], p[3] - 0.42, p[4], p[5], p[6] - 0.42, *p[7:]) for p in a]
            a += [("cap", -0.1, 0, 0.52, -0.13, -0.42, 0.5, 0.11, 0.09), ("cap", 0.1, 0, 0.52, 0.13, -0.42, 0.5, 0.11, 0.09), ("cap", -0.13, -0.42, 0.5, -0.13, -0.4, 0.05, 0.08, 0.06), ("cap", 0.13, -0.42, 0.5, 0.13, -0.4, 0.05, 0.08, 0.06)]
            a += [("cap", -0.2, 0, 1.0, -0.28, -0.12, 0.72, 0.06, 0.05), ("cap", -0.28, -0.12, 0.72, -0.18, -0.35, 0.62, 0.05, 0.04), ("cap", 0.2, 0, 1.0, 0.28, -0.12, 0.72, 0.06, 0.05), ("cap", 0.28, -0.12, 0.72, 0.18, -0.35, 0.62, 0.05, 0.04)]
        else:
            a += legs + arm(-1, (-0.3, 0.02, 1.15), (-0.3, -0.1, 0.9)) + arm(1, (0.31, -0.02, 1.15), (0.2, -0.22, 1.12))
        if pose == "wings":
            for sx in (-1, 1):
                a += [("cap", sx * 0.1, 0.12, 1.4, sx * 0.45, 0.25, 1.75, 0.07, 0.09), ("cap", sx * 0.45, 0.25, 1.75, sx * 0.62, 0.28, 0.9, 0.1, 0.04), ("cap", sx * 0.35, 0.2, 1.6, sx * 0.4, 0.25, 0.8, 0.09, 0.04)]
        with self.at(x, y, z, yaw=yaw, scale=s):
            self.blobs(a, res or 0.035, tris=tris)

    def horse_rider(self, h=4.0, x=0, y=0, z=0, yaw=0, rider=True, tris=5000):
        """Horse walking towards -y; h is the height of the rider's head (or of the horse's ears without rider, times 0.72)."""
        s = h / 2.75
        c = [(0, 0.1, 1.25, 0.3, 0.62, 0.33), (0, -0.45, 1.35, 0.27, 0.34, 0.36), (0, 0.68, 1.32, 0.29, 0.36, 0.34), ("cap", 0, -0.62, 1.5, 0, -1.0, 2.02, 0.23, 0.14), ("cap", 0, -1.0, 2.05, 0, -1.42, 1.78, 0.14, 0.085),
             ("cap", -0.05, -0.95, 2.12, -0.06, -0.93, 2.25, 0.04, 0.02), ("cap", 0.05, -0.95, 2.12, 0.06, -0.93, 2.25, 0.04, 0.02), ("cap", 0, 0.98, 1.4, 0, 1.25, 0.75, 0.09, 0.07),
             ("cap", -0.15, -0.5, 1.15, -0.16, -0.72, 0.72, 0.12, 0.075), ("cap", -0.16, -0.72, 0.72, -0.16, -0.62, 0.32, 0.07, 0.05), ("cap", 0.15, -0.5, 1.15, 0.16, -0.45, 0.65, 0.12, 0.07), ("cap", 0.16, -0.45, 0.65, 0.16, -0.48, 0.05, 0.06, 0.07),
             ("cap", -0.16, 0.75, 1.15, -0.17, 0.68, 0.66, 0.16, 0.08), ("cap", -0.17, 0.68, 0.66, -0.17, 0.85, 0.05, 0.07, 0.07), ("cap", 0.16, 0.75, 1.15, 0.17, 0.82, 0.66, 0.16, 0.08), ("cap", 0.17, 0.82, 0.66, 0.17, 1.0, 0.05, 0.07, 0.07)]
        if rider:
            c += [(0, 0.05, 2.62, 0.1, 0.12, 0.14), (0, 0.08, 2.2, 0.21, 0.15, 0.3), (0, 0.08, 1.85, 0.19, 0.17, 0.16), ("cap", -0.18, 0.05, 1.8, -0.36, -0.22, 1.45, 0.1, 0.08), ("cap", -0.36, -0.22, 1.45, -0.36, -0.1, 0.98, 0.07, 0.06),
                  ("cap", 0.18, 0.05, 1.8, 0.36, -0.22, 1.45, 0.1, 0.08), ("cap", 0.36, -0.22, 1.45, 0.36, -0.1, 0.98, 0.07, 0.06), ("cap", -0.22, 0.05, 2.38, -0.32, -0.12, 2.08, 0.06, 0.05), ("cap", -0.32, -0.12, 2.08, -0.12, -0.38, 2.0, 0.05, 0.04),
                  ("cap", 0.22, 0.05, 2.38, 0.36, -0.1, 2.15, 0.06, 0.05), ("cap", 0.36, -0.1, 2.15, 0.34, -0.35, 2.25, 0.05, 0.04), ("cap", 0, 0.2, 2.3, 0, 0.5, 1.6, 0.17, 0.22)]
        with self.at(x, y, z, yaw=yaw, scale=s):
            self.blobs(c, 0.05, tris=tris)

    def lion(self, length=3.0, x=0, y=0, z=0, yaw=0, tris=4000):
        """Lying lion that looks towards -y, forelegs stretched out."""
        s = length / 2.6
        c = [(0, 0.35, 0.45, 0.32, 0.85, 0.36), (0, -0.45, 0.72, 0.38, 0.42, 0.48), (0, -0.62, 1.12, 0.4, 0.32, 0.42), (0, -0.85, 1.2, 0.22, 0.25, 0.25), (0, -1.08, 1.12, 0.13, 0.14, 0.12), (0, 1.0, 0.42, 0.36, 0.42, 0.4),
             ("cap", -0.26, -0.5, 0.35, -0.28, -1.3, 0.13, 0.17, 0.12), ("cap", 0.26, -0.5, 0.35, 0.28, -1.3, 0.13, 0.17, 0.12), ("cap", -0.38, 1.05, 0.3, -0.46, 0.45, 0.13, 0.2, 0.11), ("cap", 0.38, 1.05, 0.3, 0.46, 0.45, 0.13, 0.2, 0.11),
             ("cap", 0.1, 1.35, 0.3, 0.5, 1.2, 0.1, 0.07, 0.06), ("cap", 0.5, 1.2, 0.1, 0.62, 0.75, 0.1, 0.06, 0.09), (-0.17, -0.7, 1.45, 0.07, 0.05, 0.08), (0.17, -0.7, 1.45, 0.07, 0.05, 0.08)]
        with self.at(x, y, z, yaw=yaw, scale=s):
            self.blobs(c, 0.045, tris=tris)

    def eagle(self, span=4.0, x=0, y=0, z=0, yaw=0, tris=2500):
        """Turul: bird with raised wings, looking towards -y."""
        s = span / 3.0
        c = [(0, 0, 0.75, 0.26, 0.3, 0.5), ("cap", 0, -0.08, 1.15, 0, -0.28, 1.5, 0.2, 0.13), (0, -0.36, 1.53, 0.12, 0.16, 0.12), ("cap", 0, -0.5, 1.52, 0, -0.62, 1.42, 0.05, 0.02), ("cap", 0, 0.2, 0.5, 0, 0.75, 0.12, 0.2, 0.26),
             ("cap", -0.12, -0.05, 0.4, -0.14, -0.1, 0.03, 0.12, 0.08), ("cap", 0.12, -0.05, 0.4, 0.14, -0.1, 0.03, 0.12, 0.08)]
        for sx in (-1, 1):
            c += [("cap", sx * 0.2, 0.05, 1.05, sx * 0.85, 0.12, 1.55, 0.13, 0.12), ("cap", sx * 0.85, 0.12, 1.55, sx * 1.5, 0.2, 1.75, 0.11, 0.05)]
            for i in range(6):
                t = i / 5
                c.append(("cap", sx * (0.4 + 0.95 * t), 0.12, 1.25 + 0.42 * t, sx * (0.55 + 0.98 * t), 0.24, 0.55 + 0.55 * t, 0.09, 0.05))
        with self.at(x, y, z, yaw=yaw, scale=s):
            self.blobs(c, 0.045, tris=tris)

    # ---- light ----
    def flood(self, x, y, z, power=60, aim=None):
        """Floodlight that shines at night on this model (position in the local frame). aim: (dx, dy) horizontal direction or None for all round. Irradiance = power / distance^2; about 1 is well lit."""
        self._light(x, y, z, power, 0, aim)

    def lamp(self, x, y, z, power=10):
        """Lamp that is always on (interiors, arcades)."""
        self._light(x, y, z, power, 1, None)

    def _light(self, x, y, z, power, channel, aim):
        p = (self.M @ [x, y, z, 1])[:3]
        a = (0, 0)
        if aim is not None:
            q = self.M[:3, :3] @ [aim[0], aim[1], 0]
            a = q[:2] / max(np.hypot(*q[:2]), 1e-9)
        self.lights.append([*p, power, channel, *a, 0])

    # ---- result ----
    def arrays(self):
        if not self.f:
            raise ValueError("the model is empty")
        v, n, uv = np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.uv)
        f, m, s = np.concatenate(self.f), np.concatenate(self.m), np.concatenate(self.solid)
        aux = np.concatenate(self.aux)
        p = v[f]
        big = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-7
        return v, n, uv, aux, f[big], m[big], s[big]


def _blob_mesh(spec, res, smooth, tris):
    from skimage import measure
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for s in spec:
        if s[0] == "cap":
            a, b, r = np.array(s[1:4], float), np.array(s[4:7], float), max(s[7], s[8])
            lo, hi = np.minimum(lo, np.minimum(a, b) - r), np.maximum(hi, np.maximum(a, b) + r)
        else:
            c, r = np.array(s[:3], float), max(s[3:6])
            lo, hi = np.minimum(lo, c - r), np.maximum(hi, c + r)
    lo, hi = lo - 3 * res, hi + 3 * res
    dims = np.ceil((hi - lo) / res).astype(int) + 1
    if np.prod(dims) > 2.5e7:
        raise ValueError(f"blobs: grid of {dims} cells is too fine, raise res")
    g = np.stack(np.meshgrid(*[lo[i] + res * np.arange(dims[i]) for i in range(3)], indexing="ij"), -1).astype(np.float32)
    k = smooth * 0.12 * float(np.median([min(s[3:6]) if s[0] != "cap" else s[7] for s in spec])) / 0.12 + 1e-6
    d = None
    for s in spec:
        if s[0] == "cap":
            a, b = np.array(s[1:4], np.float32), np.array(s[4:7], np.float32)
            ab = b - a
            t = np.clip(((g - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
            q = np.linalg.norm(g - a - t[..., None] * ab, axis=-1) - (s[7] + (s[8] - s[7]) * t)
        else:
            c, r = np.array(s[:3], np.float32), np.array(s[3:6], np.float32)
            p = g - c
            if len(s) > 6:
                a, b, cc = np.radians(list(s[6:]) + [0] * (9 - len(s)))
                Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
                Ry = np.array([[math.cos(cc), 0, -math.sin(cc)], [0, 1, 0], [math.sin(cc), 0, math.cos(cc)]])
                p = p @ (Rz @ Rx @ Ry).astype(np.float32)
            l = np.linalg.norm(p / r, axis=-1)
            q = (l - 1) * float(r.min())
        if d is None:
            d = q
        else:                                                       # smooth union of distances
            e = np.clip(0.5 + 0.5 * (d - q) / k, 0, 1)
            d = d * (1 - e) + q * e - k * e * (1 - e)
    v, f, n, _ = measure.marching_cubes(d, 0.0, spacing=(res,) * 3)
    v, f = v + lo, f[:, ::-1]
    p = v[f]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * (p.mean(1) - v.mean(0))).sum() < 0:
        f = f[:, ::-1]
    if tris and len(f) > tris:
        import fast_simplification
        v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=int(tris))
    v = np.asarray(v, float)
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, f[:, i], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    return v, np.asarray(f), n


# ---- baking and export --------------------------------------------------------------------------------------------------------------------

def _write_mesh(path, v, n, f, m, palette, lights):
    pal = np.zeros((len(palette), 8), np.float32)
    for i, p in enumerate(palette):
        c = linear(p["color"])
        if p["pattern"] in (PATTERNS.index("diamond"), PATTERNS.index("bands")):
            c = [(a + b) / 2 for a, b in zip(c, linear(p["color2"]))]
        pal[i] = [*c, p["rough"], p["metal"], p["kind"], *p["size"]]
    li = np.array(lights, np.float32).reshape(-1, 8)
    with open(path, "wb") as fh:
        np.array([len(v), len(f), len(pal), len(li)], np.int32).tofile(fh)
        for a, t in ((v, np.float32), (n, np.float32), (f, np.int32), (m, np.int32), (pal, np.float32), (li, np.float32)):
            np.ascontiguousarray(a, t).tofile(fh)


def _run(build, lod, least=None):
    k = Kit(lod)
    if least is not None:
        k.min = least
    build(k)
    if not k.v:
        raise ValueError(f"level {lod} is empty, everything in it was too small: draw something simple with `if k.lod == {lod}:`")
    if len(k.palette) > 64:
        raise ValueError(f"{len(k.palette)} materials; the limit is 64")
    return k


def oct_bytes(n):
    """Unit vectors in game axes (y up) -> two signed bytes."""
    n = n / np.abs(n).sum(1)[:, None]
    e = n[:, [0, 2]].copy()
    low = n[:, 1] < 0
    s = np.where(e >= 0, 1.0, -1.0)
    e[low] = (1 - np.abs(n[low][:, [2, 0]])) * s[low]
    return np.round(e * 127).astype(np.int8)


def bake(v, n, f, m, palette, lights, rays, threads=2, first=0):
    """-> sky visibility, flood light, lamp light of the corners from number `first` on"""
    with tempfile.TemporaryDirectory() as t:
        _write_mesh(f"{t}/in.mesh", v, n, f, m, palette, lights)
        subprocess.run([str(TOOL), "bake", f"{t}/in.mesh", f"{t}/out.f32", str(rays), str(threads), str(first)], check=True)
        return np.fromfile(f"{t}/out.f32", np.float32).reshape(-1, 3)


def _coded(light):
    """Light as it is stored: sky visibility, and square roots of the lamps' light (4 = brightest)."""
    return np.column_stack([light[:, 0], np.sqrt(np.clip(light[:, 1:] / 4, 0, 1))])


# (shortest edge that may be split, edges that are always split, tolerance, rounds) for each level
REFINE = [(1.0, 9.0, 0.09, 5), (5.0, 30.0, 0.15, 3), None]
LIFT_FROM, LIFT_SHARE, LIFT_MOST = 0.6, 0.25, 0.45


def _lift(size):
    """How far in front of its face the light of a corner is taken, for faces of this size in metres. The corner stands for a large part of the wall then: a hood or a pilaster that just covers the corner itself must
    not darken all of it. Small faces keep the light of their true place."""
    return np.clip(LIFT_SHARE * (size - LIFT_FROM), 0, LIFT_MOST)


def _light_at(k, scene, p, n, size, rays, threads):
    """Light at the points p with the normals n that stand for faces of these sizes: the brighter one of the point itself and of the point lifted from the face."""
    v0, n0, f0, m0 = scene
    both = np.concatenate([p, p + n * _lift(size)[:, None]])
    L = bake(np.concatenate([v0, both]), np.concatenate([n0, n, n]), f0, m0, k.palette, k.lights, rays, threads, len(v0))
    return np.maximum(L[:len(p)], L[len(p):])


def _sizes(v, f):
    """Size of the faces round each corner: the longest edge, the large faces count most."""
    p = v[f]
    longest = np.max([np.linalg.norm(p[:, i] - p[:, i - 1], axis=1) for i in range(3)], axis=0)
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    total = np.bincount(f.ravel(), np.repeat(area, 3), len(v))
    return np.bincount(f.ravel(), np.repeat(area * longest, 3), len(v)) / np.maximum(total, 1e-12)


def lit(k, lod, rays, threads=2):
    """The model with its light. Large faces are split where the light in the middle of an edge differs from the mean of its ends."""
    v, n, uv, aux, f, m, s = k.arrays()
    scene = v, n, f, m                                              # what casts the shadows stays as it was
    L = _light_at(k, scene, v, n, _sizes(v, f), rays, threads)
    if REFINE[lod]:
        shortest, always, tol, rounds = REFINE[lod]
        for _ in range(rounds):
            e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
            u, inv = np.unique(e, axis=0, return_inverse=True)
            inv = inv.reshape(-1)
            ln = np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1)
            test = np.flatnonzero(ln > shortest)
            if not len(test):
                break
            p, q = u[test, 0], u[test, 1]
            mid = (v[p] + v[q]) / 2
            mn = n[p] + n[q]
            mn /= np.maximum(np.linalg.norm(mn, axis=1), 1e-9)[:, None]
            Lm = _light_at(k, scene, mid, mn, ln[test], rays, threads)
            off = np.abs(_coded(Lm) - (_coded(L[p]) + _coded(L[q])) / 2).max(1)
            split = (off > tol) | (ln[test] > always)
            # faces that meet at an edge must agree, or cracks appear
            key = np.round(np.column_stack([mid, ln[test]]) * 200).astype(np.int64)
            _, g = np.unique(key, axis=0, return_inverse=True)
            g = g.reshape(-1)
            split = (np.bincount(g, split) > 0)[g]
            if not split.any():
                break
            new = np.full(len(u), -1)
            chosen = test[split]
            new[chosen] = len(v) + np.arange(len(chosen))
            v, n = np.concatenate([v, mid[split]]), np.concatenate([n, mn[split]])
            uv, aux = np.concatenate([uv, (uv[p[split]] + uv[q[split]]) / 2]), np.concatenate([aux, (aux[p[split]] + aux[q[split]]) / 2])
            L = np.concatenate([L, Lm[split]])
            h = new[inv].reshape(3, -1).T                            # new corner on the edges 01, 12, 20 of every triangle, or -1
            f, m, s = _split(f, h, m, s)
    return (v, n, uv, aux, f, m, s), L


def _split(f, h, m, s):
    out, om, os_ = [], [], []
    def add(sel, *tri):
        for t in tri:
            out.append(np.column_stack(t)); om.append(m[sel]); os_.append(s[sel])
    c = h >= 0
    k = c.sum(1)
    add(k == 0, f[k == 0].T)
    for r in range(3):                                              # one new corner, on edge r
        i, j, l = r, (r + 1) % 3, (r + 2) % 3
        q = (k == 1) & c[:, r]
        a, b, d, e = f[q, i], f[q, j], f[q, l], h[q, r]
        add(q, (a, e, d), (e, b, d))
        q = (k == 2) & ~c[:, r]                                      # two new corners, edge r stays whole
        a, b, d, e, g = f[q, i], f[q, j], f[q, l], h[q, j], h[q, l]
        add(q, (a, b, e), (a, e, g), (g, e, d))
    q = k == 3
    a, b, d, x, y, z = *f[q].T, *h[q].T
    add(q, (a, x, z), (x, b, y), (z, y, d), (x, y, z))
    return np.concatenate(out), np.concatenate(om), np.concatenate(os_)


def pack(model, palette, unit, light):
    """Vertex array [n, 8] of 16-bit words (16 bytes) and corners.
    x, y, z (game axes, units of `unit` metres) | normal (2 signed bytes) | u, v (cm) | material, sky visibility | floodlight, lamp or window number"""
    v, n, uv, aux, f, m, s = model
    g = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
    gn = np.column_stack([n[:, 0], n[:, 2], -n[:, 1]])
    p = np.round(g / unit).astype(np.int64)
    if np.abs(p).max() > 32767:
        raise ValueError("model larger than its unit allows")
    mat = np.zeros(len(v), int)
    mat[f.reshape(-1)] = np.repeat(m, 3)
    window = np.array([q["kind"] == 1 for q in palette])[mat]
    c = np.round(uv * 100).astype(np.int64)
    c = ((c + 32768) % 65536) - 32768                               # long walls wrap around after 655 m
    o = oct_bytes(gn)
    b = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.int64)
    sky, fl, lm = b(_coded(light)).T
    lm = np.where(window, b(aux), lm)
    rec = np.column_stack([p, (o[:, 0].astype(np.int64) & 255) | (o[:, 1].astype(np.int64) & 255) << 8, c, mat | sky << 8, fl | lm << 8])
    rec = np.where(rec > 32767, rec - 65536, rec).astype(np.int16)
    # corners that agree in everything are shared
    used, inv = np.unique(f.reshape(-1), return_inverse=True)
    u, inv2 = np.unique(rec[used], axis=0, return_inverse=True)
    f2 = inv2.reshape(-1)[inv].reshape(-1, 3)
    f2 = f2[(f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])]
    f2 = f2[np.argsort(f2.min(1), kind="stable")]
    return u, f2


def collision(k, unit):
    v, n, uv, aux, f, m, s = k.arrays()
    f = f[s]
    g = np.round(np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) / unit).astype(np.int64)
    u, inv = np.unique(g[f.reshape(-1)], axis=0, return_inverse=True)
    f2 = inv.reshape(-1, 3)
    flat = (np.cross(u[f2[:, 1]] - u[f2[:, 0]], u[f2[:, 2]] - u[f2[:, 0]]) == 0).all(1)                       # corners on one line: they have no surface to run into
    return np.where(u > 32767, u - 65536, u).astype(np.int16), f2[~flat]


class Triangles:
    """Loose triangles [n, 3, 3] in the form that collision() takes."""

    def __init__(self, t):
        self.t = t

    def arrays(self):
        n = len(self.t)
        return self.t.reshape(-1, 3), None, None, None, np.arange(3 * n).reshape(-1, 3), None, np.ones(n, bool)


def solids(kits, solid_level, unit, site=None, zero=0.0, cut=(), pads=(), deck=(), ways=()):
    """The arrays of the file that say what stops the skater: "cv", "ci" the collision mesh; "nv", "ni" what he can come near to in level 0 and goes through on purpose (k.nocollide),
    which only tests/landmark_solids.py reads.  A model with a site gets a mesh that is mended with level 0 where the skater can come (kit/solids.py)."""
    arrays = {}

    def put(k, v, i):
        c, f = collision(k, unit)
        if len(f):
            arrays[v], arrays[i] = (c, "delta"), index_array(f, len(c))

    mesh = kits[solid_level]
    if site:
        from .reach import Reach
        from .solids import ROUGH, SAME, mend, streets
        v, _, _, _, f, _, s = kits[0].arrays()
        ground = streets(site, zero, v[:, :2].min(0), v[:, :2].max(0), cut, pads, deck)
        near = Reach(ground, v[f], ROUGH)
        free = np.union1d(near.of, near.lying(v[f], SAME[1])[1])
        free = free[~s[free]]
        put(Triangles(v[f[free]]), "nv", "ni")
        if solid_level:
            v, _, _, _, f, _, stops = mesh.arrays()
            t, did = mend(near, ground, s, v[f[stops]], ways)
            print(f"collision mesh: {stops.sum()} triangles of level {solid_level}, {did['out']} left out, {did['in']} added from level 0")
            mesh = Triangles(t)
    put(mesh, "cv", "ci")
    return arrays


def index_array(f, n):
    return f.reshape(-1).astype(np.uint16 if n < 65536 else np.uint32)


def export(name, build, e=None, n=None, front=180, ground=None, out=None, rays=(96, 48, 32), group="landmarks", replaces=(), solid_level=1, info=None, threads=2, deck=(), cut=(), pads=(), ways=(), leaves=()):
    """Builds all levels, bakes the light and writes web/data/<group>/<name>.bin and .json.

    e, n: position of the local origin in the city; front: compass direction in which the facade (-y) looks.
    ground: altitude of z = 0, or None for the height of the terrain at the origin. replaces: OSM ids of the buildings that this model stands for.
    solid_level: level of detail used for collisions (0 for things one skates on closely). Level 1 is mended with level 0 where the skater can come (kit/solids.py).
    deck: for bridges, one or more lines along the middle of the way over them, each [(x, y, altitude of the surface in metres above the sea), ...]; the ground step lays the road there.
    cut: polygons [(x, y), ...] where the model brings its own floor or water: the ground of the city is left out there.
    pads: [(polygon, z), ...] where the ground of the city is levelled to the height z of the local frame, with a slope of 3 m around it.
    leaves: for bridges, ids of the ways of the mapped deck that the model does not have: the city makes their floor and their body (pipeline/storeys.py).
    ways: lines [(x, y, z of the floor), ...] through passages that the skater can use although level 0 draws something across them (a plinth that runs through a gate)."""
    first = _run(build, 0)
    span = float(np.ptp(np.concatenate(first.v), 0).max())
    fine = group in ("props", "vehicles")                           # small things: the coarse levels keep more than those of a building
    kits = [first, *(_run(build, i, min(span / (60, 14)[i - 1], (0.05, 0.15)[i - 1]) if fine else None) for i in (1, 2))]
    ext = max(np.abs(np.concatenate(k.v)).max() for k in kits)
    unit = max(0.001, math.ceil(ext / 32700 * 10000) / 10000)
    arrays, lods, palette = {}, [], kits[0].palette
    packed = []
    for i, k in enumerate(kits):
        model, light = lit(k, i, rays[i], threads)
        packed.append(pack(model, k.palette, unit, light))
    if group == "landmarks":                                        # only the shader of the buildings knows the sizes of windows
        corners, palette = windows.measured(packed, palette, name)
        packed = [(v, f) for v, (_, f) in zip(corners, packed)]
    for i, (v, f) in enumerate(packed):
        arrays[f"v{i}"], arrays[f"i{i}"] = (v, "delta"), index_array(f, len(v))
        lods.append({"vertices": len(v), "triangles": len(f)})
    site = None
    if e is not None:
        from kit.site import Site
        site = Site(e, n, front)
        if ground is None:
            ground = site.altitude()
    arrays |= solids(kits, solid_level, unit, site, ground, cut, pads, deck, ways)
    allv = np.concatenate(kits[0].v)
    lo, hi = allv.min(0), allv.max(0)
    meta = {"name": name, "unit": unit, "lods": lods, "palette": palette, "min": [round(float(lo[0]), 2), round(float(lo[2]), 2), round(float(-hi[1]), 2)],
            "max": [round(float(hi[0]), 2), round(float(hi[2]), 2), round(float(-lo[1]), 2)], "info": info or {}}
    for i in (1, 2):
        if [p["name"] for p in kits[i].palette] != [p["name"] for p in kits[0].palette]:
            raise ValueError("every level must define the same materials in the same order")
    if site:
        meta["place"] = {"x": round(e, 3), "y": round(ground, 3), "z": round(-n, 3), "yaw": round((180 - front) % 360, 3), "replaces": list(replaces)}
    if deck or cut or pads:
        world = lambda poly: [[round(float(q), 3) for q in site.to_world(x, y)] for x, y in poly]                             # east, north
        meta["deck"] = [[[*world([(x, y)])[0], round(float(h), 3)] for x, y, h in line] for line in deck]                      # east, north, altitude
        meta["cut"] = [world(p) for p in cut]
        if leaves:
            meta["leaves"] = sorted(leaves)
        meta["pads"] = [[world(p), round(ground + z, 3)] for p, z in pads]                                                    # polygon, altitude
    d = Path(out) if out else common.DATA / group
    d.mkdir(parents=True, exist_ok=True)
    size, _ = container.write(d / f"{name}.bin", meta, arrays)
    (d / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(f"{name}: " + ", ".join(f"level {i}: {l['triangles']} triangles" for i, l in enumerate(lods)) + f", {size / 1024:.0f} KB, unit {unit * 1000:.1f} mm")
    return d / f"{name}.bin"


def preview(build, path, views=None, size=(640, 420), lod=0, sun=(215, 38), night=False, threads=2):
    """Contact sheet without a browser. views: list of (eye, target, field of view in degrees) in the local frame; by default six views from the size of the model.
    Surfaces seen from behind (wrong winding) are magenta."""
    from PIL import Image
    k = _run(build, lod)
    v, n, uv, aux, f, m, s = k.arrays()
    lo, hi = v.min(0), v.max(0)
    c, r = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2
    if views is None:
        q = lambda dx, dy, dz, k2=2.3: ((c[0] + dx * r * k2, c[1] + dy * r * k2, max(1.7, c[2] + dz * r * k2)), tuple(c), 50)
        views = [q(0, -1, 0.05), q(-0.7, -0.7, 0.35), q(1, 0, 0.1), q(0.6, 0.75, 0.6), ((c[0] + r * 0.25, lo[1] - r * 0.7, 1.7), (c[0], c[1], c[2] * 1.1), 70), q(0, 0.02, 1.0)]
    W, H = size
    cols = min(3, len(views))
    sheet = Image.new("RGB", (W * cols, H * -(-len(views) // cols)))
    with tempfile.TemporaryDirectory() as t:
        _write_mesh(f"{t}/in.mesh", v, n, f, m, k.palette, k.lights)
        for i, (eye, at, fov) in enumerate(views):
            subprocess.run([str(TOOL), "render", f"{t}/in.mesh", f"{t}/o.ppm", str(W), str(H), *map(str, eye), *map(str, at), str(fov), str(sun[0]), str(sun[1]), "1" if night else "0", str(threads)], check=True)
            sheet.paste(Image.open(f"{t}/o.ppm"), ((i % cols) * W, i // cols * H))
    sheet.save(path)
    print(f"{path}: {len(f)} triangles, box {np.round(lo, 1).tolist()} .. {np.round(hi, 1).tolist()}")
    return k
