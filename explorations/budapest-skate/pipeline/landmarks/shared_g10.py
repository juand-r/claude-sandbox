"""Parts that the landmarks of group 10 share (vajdahunyad, szechenyi_bath, zoo, geological_institute).

The functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall face lies in y = 0. Importing this file
also brings the corrections of group 8 (ends of mouldings, light through lattices, smaller files) and of group 4 (Gothic windows, friezes, pinnacles).
"""
import contextlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path[:0] = [p for p in (str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])) if p not in sys.path]
import shared_group8 as g8                                          # noqa: E402  (first: it corrects k.sweep)
import shared_4 as g4                                               # noqa: E402
from kit import kit as _kit                                         # noqa: E402
from kit.kit import arched, polygon, rect, round_, segmental        # noqa: E402,F401

_mesh = _kit.Kit.mesh


def _solid_mesh(self, v, f, uv=None, n=None, aux=0):
    """Kit.mesh without triangles of no area: k.statue makes a few at level 1, and their normals become NaN."""
    v, f = np.asarray(v, float), np.asarray(f, int)
    if len(f):
        f = f[np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-9]
    if len(f):
        _mesh(self, v, f, uv=uv, n=n, aux=aux)


_kit.Kit.mesh = _solid_mesh
PLACES = json.loads((Path(__file__).resolve().parents[2] / "docs" / "landmarks.json").read_text())["landmarks"]


def place(key):
    """Entry of docs/landmarks.json for one landmark."""
    return PLACES[key] if isinstance(PLACES, dict) else next(p for p in PLACES if p["key"] == key)


# ---- rings (corners of a plan, counter-clockwise, without the repeated end) ----------------------------------------------------------------
def ngon(n, r, x=0.0, y=0.0, turn=0.0):
    """Regular polygon; turn = 0 puts a side in front (towards -y) when n is even."""
    a = math.radians(turn - 90) + math.pi / n
    return [(x + r * math.cos(a + 2 * math.pi * i / n), y + r * math.sin(a + 2 * math.pi * i / n)) for i in range(n)]


def grown(ring, d):
    """Ring moved outwards by d (inwards when negative) with mitred corners."""
    return g8.inset(ring, -d) if abs(d) > 1e-9 else [tuple(p) for p in ring]


def centre(ring):
    c = Polygon(ring).centroid
    return np.array([c.x, c.y])


def shrunk(ring, s, about=None):
    c = centre(ring) if about is None else np.asarray(about, float)
    return [tuple(c + (np.asarray(p, float) - c) * s) for p in ring]


def ccw(points):
    return list(shapely.geometry.polygon.orient(Polygon(points)).exterior.coords)[:-1]


# ---- walls -------------------------------------------------------------------------------------------------------------------------------
def walls(k, ring, z0, z1, mat=None):
    """Plain walls over a ring."""
    with k.use(mat) if mat else contextlib.nullcontext():
        k.prism(ring, z0, z1, top=False)


def tier(k, L, z0, z1, ops=(), depth=0.3, mat=None, glass="glass", reveal=None, x=0.0):
    """One storey of a wall from z0 to z1 with openings of the kit. Wall frame."""
    with k.use(mat) if mat else contextlib.nullcontext():
        g8.wall(k, L, z1 - z0, list(ops) if k.lod < 2 else [], depth, x, z0, glass=glass)


def wall(k, L, h, ops=(), depth=0.25, x=0.0, z=0.0, glass="glass", door="door"):
    """g8.wall; at level 1 the windows lie in the plane of the wall and their arches have fewer corners. Walls with open or blind arches stay deep."""
    if k.lod == 1:
        ops = [(p.simplify(0.14), f) for p, f in ops]
        depth = depth if any(f not in ("window", "door") for _, f in ops) else 0.0
    g8.wall(k, L, h, ops, depth, x, z, glass=glass, door=door)


def flat_windows(k, ops, glass="glass", y=-0.02):
    """Windows as single panes just before a wall: for courtyards, high walls and the coarse levels. Wall frame."""
    if k.lod == 2:
        return
    with k.use(glass):
        for p, _ in ops:
            x0, z0, x1, z1 = p.bounds
            if not k.small(x1 - x0, z1 - z0, 1e3):
                v, f = _kit._earcut(p)
                k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v - [x0, z0], aux=k.rng.random())


def quoins(k, x, z0, z1, side, w=(0.75, 0.45), h=0.42, d=0.05):
    """Corner stones: long and short in turn. x: corner in the wall frame; side: +1 when the wall lies to the right of the corner."""
    if k.lod:
        return
    n = max(1, round((z1 - z0) / h))
    with k.nocollide():
        for i in range(n):
            a = w[i % 2]
            u, w1 = sorted((x - side * d, x + side * a)); h0, h1 = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n - 0.02
            k.face([(u, -d, h0), (w1, -d, h0), (w1, -d, h1), (u, -d, h1)])       # no edges: they are d thick; the stones of the two walls meet at the corner


def merlons(k, path, z, h=0.9, w=1.0, gap=0.7, t=0.45, closed=False, cap=None):
    """Battlements along a level path (outside is right of it): a low wall up to z + 0.45 h, teeth above."""
    P = list(path) + ([path[0]] if closed else [])
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            if k.lod == 2:
                k.box(L, t, h * 0.8, L / 2, t / 2)
                continue
            k.box(L, t, h * 0.45, L / 2, t / 2)
            n = max(1, round((L + gap) / (w + gap)))
            s = (L + gap) / n
            for i in range(n):
                x = i * s + (s - gap) / 2
                k.box(s - gap, t, h * 0.55, x, t / 2, h * 0.45)
                if cap and k.lod == 0:
                    with k.use(cap), k.nocollide():
                        k.box(s - gap + 0.12, t + 0.12, 0.1, x, t / 2, h, bottom=True)


def corbels(k, ring, z0, z1, out, step=1.6, w=0.7, closed=True, back=None):
    """Machicolation: stone brackets between a shaft (ring) and a wider head that overhangs it by `out`; dark gaps between them."""
    P = list(ring) + ([ring[0]] if closed else [])
    if k.lod == 2:
        return
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b) as L:
            n = max(1, round(L / step))
            s = L / n
            for i in range(n + 1):
                x = i * s
                p, q = max(-out, x - w / 2), min(L + out, x + w / 2)
                m = (z0 + z1) / 2
                side = [(0.0, z0), (-out * 0.45, z0 + (z1 - z0) * 0.25), (-out * 0.6, m), (-out, z0 + (z1 - z0) * 0.72), (-out, z1), (0.0, z1)]
                for (y0, u0), (y1, u1) in zip(side[:-2], side[1:-1]):
                    k.face([(p, y0, u0), (q, y0, u0), (q, y1, u1), (p, y1, u1)])
                if k.lod == 0:
                    k.face([(q, y, u) for y, u in side][::-1]); k.face([(p, y, u) for y, u in side])


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------
def spire(k, ring, z, h, over=0.45, flare=0.16, foot=0.3, mat=None, top=0.0, about=None, soffit=True):
    """Steep roof over any convex ring with a bell-cast foot: the eaves reach `over` metres out, the lowest `flare` of the height is flatter. top: share of the plan left at the
    tip (0 = point). foot: share of the radius that the flat part takes."""
    c = centre(ring) if about is None else np.asarray(about, float)
    eaves = grown(ring, over)
    mid = [tuple(c + (np.asarray(p) - c) * (1 - foot)) for p in ring]
    low = z - over * h * flare / max(1e-6, foot * np.linalg.norm(np.asarray(ring[0]) - c)) * 0.6
    with k.use(mat) if mat else contextlib.nullcontext():
        if k.lod == 2 and flare:
            g8.skirt(k, ring, z - 0.1, [tuple(c + (np.asarray(p) - c) * max(top, 1e-3)) for p in ring], z + h)
            return
        if flare:
            g8.skirt(k, eaves, low, mid, z + h * flare)
        else:
            mid, flare = eaves, 0.0
        g8.skirt(k, mid, z + h * flare, [tuple(c + (np.asarray(p) - c) * max(top, 1e-4)) for p in ring], z + h)
        if soffit and k.lod == 0 and over > 0.05:
            k.face([(*p, low) for p in eaves][::-1])


def hipped(k, ring, z, h, inset, over=0.5, mat=None, soffit=True, cap=None, ridge=None):
    """Hipped roof over a four-cornered ring p0 p1 p2 p3 whose long sides are p0-p1 and p2-p3. inset: distance of the two ends of the ridge from the short sides
    (one number or a pair: at p0/p3 and at p1/p2). 0 makes a gable."""
    a, b = inset if isinstance(inset, (tuple, list)) else (inset, inset)
    e = [np.asarray(p, float) for p in grown(ring, over)]
    p = [np.asarray(q, float) for q in ring]
    m0, m1 = (p[0] + p[3]) / 2, (p[1] + p[2]) / 2
    d = (m1 - m0) / np.linalg.norm(m1 - m0)
    half = np.linalg.norm(p[3] - p[0]) / 2
    low = z - h * over / half
    r0, r1 = m0 + d * (a if a else -over), m1 - d * (b if b else -over)
    E, R0, R1 = [(*q, low) for q in e], (*r0, z + h), (*r1, z + h)
    with k.use(mat) if mat else contextlib.nullcontext():
        k.face([E[0], E[1], R1, R0]); k.face([E[2], E[3], R0, R1])
        if a:
            k.face([E[3], E[0], R0])
        if b:
            k.face([E[1], E[2], R1])
        if soffit and k.lod == 0 and a and b:
            k.face(E[::-1])
    if ridge and k.lod == 0:
        g4.ridge_roll(k, R0, R1, 0.2, ridge)
        for q, r in ((E[0], R0), (E[3], R0)) if a else ():
            g4.ridge_roll(k, q, r, 0.16, ridge)
        for q, r in ((E[1], R1), (E[2], R1)) if b else ():
            g4.ridge_roll(k, q, r, 0.16, ridge)
    return R0, R1


def gable_wall(k, w, z, h, mat=None, ops=(), depth=0.25, glass="glass"):
    """Triangle of a gable over a wall of width w (x from 0 to w). Wall frame."""
    with k.use(mat) if mat else contextlib.nullcontext():
        k.wall(w, h, list(ops) if k.lod < 2 else [], depth, outline=Polygon([(0, z), (w, z), (w / 2, z + h)]), glass=glass)


def stepped_gable(k, w, z, h, steps=5, t=0.6, mat=None, cap=None, x=0.0):
    """Gable that climbs in steps, t metres thick, in front of the end of a roof (its front in y = -0.15)."""
    with k.at(x, -0.15, 0), (k.use(mat) if mat else contextlib.nullcontext()):
        if k.lod == 2:
            k.face([(0, 0, z), (w, 0, z), (w / 2, 0, z + h)]); k.face([(w, t, z), (0, t, z), (w / 2, t, z + h)])
            return
        s = w / 2 / steps
        pts = [(0, z), (w, z)]
        for i in range(steps):
            u = z + h * (i + 1) / steps
            pts += [(w - i * s, u), (w - (i + 1) * s, u)] if i < steps - 1 else [(w - i * s, u)]
        left = [(w - a, u) for a, u in pts[2:]][::-1]
        k.plate(Polygon(pts + left).buffer(0), t)
        if cap and k.lod == 0:
            with k.use(cap), k.nocollide():
                for i in range(steps):
                    u = z + h * (i + 1) / steps
                    for c in ((w - (i + 0.5) * s), (i + 0.5) * s) if i < steps - 1 else (w / 2,):
                        k.box((s if i < steps - 1 else 2 * s) + 0.16, t + 0.2, 0.12, c, t / 2, u, bottom=True)


def dormer(k, w, h, d, mat, glass, side=None, lid=0.35):
    """Small dormer with a slanting lid (a "shed" dormer) that looks towards -y; its front stands in y = 0, d metres deep."""
    if k.lod == 2:
        return
    with k.nocollide():
        with k.use(glass):
            k.face([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)])
        with k.use(side or mat):
            k.face([(w / 2, 0, 0), (w / 2, d, h + lid), (w / 2, 0, h)]); k.face([(-w / 2, 0, h), (-w / 2, d, h + lid), (-w / 2, 0, 0)])
        with k.use(mat):
            a = w / 2 + 0.14
            k.face([(-a, -0.35, h - 0.05), (a, -0.35, h - 0.05), (a, d + 0.3, h + lid + 0.1), (-a, d + 0.3, h + lid + 0.1)])
            if k.lod == 0:
                k.face([(a, -0.35, h - 0.12), (-a, -0.35, h - 0.12), (-a, d + 0.3, h + lid), (a, d + 0.3, h + lid)])
                k.face([(-a, -0.35, h - 0.12), (a, -0.35, h - 0.12), (a, -0.35, h - 0.05), (-a, -0.35, h - 0.05)])


# ---- round things ------------------------------------------------------------------------------------------------------------------------
def drum(k, r, z0, z1, n=24, ops=(), glass="glass", depth=0.25, x=0.0, y=0.0, a0=0.0, a1=360.0, mat=None):
    """Round wall of n flat sides; ops: {number of the side: [openings in the frame of the side]}. The sides of level 0 and 1 are the same."""
    n = n if k.lod < 2 else max(5, n // 3)
    ang = np.radians(np.linspace(a0, a1, n + 1))
    p = np.column_stack([x + r * np.cos(ang), y + r * np.sin(ang)])
    with k.use(mat) if mat else contextlib.nullcontext():
        for i in range(n):
            with k.along(p[i], p[i + 1]) as L:
                g8.wall(k, L, z1 - z0, [f(L) if callable(f) else f for f in ops.get(i, [])] if ops and k.lod < 2 else [], depth, 0, z0, glass=glass)


def arc_path(x, y, r, a0, a1, step=8.0):
    n = max(2, int(abs(a1 - a0) / step))
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]


def export(name, build, **options):
    """kit.export with the entry of docs/landmarks.json, then the smaller file of group 8."""
    p = place(name)
    options.setdefault("replaces", p["replaces"])
    options.setdefault("ground", p["ground"])
    options.setdefault("info", {"name": p["en"], "hu": p["hu"], "year": p.get("year"), "by": p.get("by")})
    options["cut"] = [ccw(q.exterior.coords) if isinstance(q, Polygon) else q for q in options.get("cut", ())]
    g8.export(name, build, e=p["e"], n=p["n"], front=p["front"], rays=(64, 32, 24), **options)
