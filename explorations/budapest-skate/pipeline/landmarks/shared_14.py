"""Parts that several landmarks of group 14 use: mouldings that follow a curve on a wall, turned bodies on a square plan, pilasters, clocks, sunbursts, crosses."""
import contextlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import _earcut, _parts  # noqa: E402

DOCS = Path(__file__).resolve().parents[2] / "docs" / "landmarks.json"
CLASSIC = [(0, 0), (0.14, 0.05), (0.18, 0.3), (0.4, 0.42), (0.42, 0.5), (0.9, 0.56), (0.9, 0.78), (1.0, 1.0), (0, 1.12)]      # cornice, out and up as shares
PLAIN = [(0, 0), (1, 0.4), (1, 1), (0, 1.1)]
STRING = [(0, 0), (1, 0.25), (1, 0.8), (0, 1)]


def reference(key):
    """The entry of docs/landmarks.json: e, n, front, ground, replaces."""
    return json.loads(DOCS.read_text())["landmarks"][key]


def place(key, front=None):
    r = reference(key)
    return dict(e=r["e"], n=r["n"], front=front if front is not None else r["front"], ground=r["ground"])


def scaled(profile, out, h):
    return [(a * out, b * h) for a, b in profile]


def sheet(k, poly, y=0.0, back=False):
    """A shape in x, z as a flat face in the plane y that looks towards -y (back: towards +y)."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if back else f, uv=v)


def relief(k, poly, d, y=0.0):
    """A shape in x, z that stands d metres out of the wall at y: front and edges, no back."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
        p = shapely.geometry.polygon.orient(p)
        sheet(k, p, y - d)
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                k.face([[a[0], y - d, a[1]], [a[0], y, a[1]], [b[0], y, b[1]], [b[0], y - d, b[1]]])


def moulding(k, path, profile, y=0.0, closed=False, ends=True):
    """Moulding on a wall that looks towards -y: the profile [(out, up), ...] follows a line [(x, z), ...] in the plane of the wall; "up" is to the left of the line."""
    P = np.asarray(path, float)
    pr = np.asarray(profile, float)
    if k.small(np.ptp(pr[:, 0]), np.ptp(pr[:, 1]), 1e3):
        return
    n = len(P)
    d = np.roll(P, -1, 0) - P if closed else np.diff(P, axis=0)
    d = d / np.hypot(*d.T)[:, None]
    left = np.column_stack([-d[:, 1], d[:, 0]])
    off = np.zeros((n, 2))
    for i in range(n):
        a = left[(i - 1) % len(left)] if closed or i > 0 else left[0]
        b = left[i % len(left)] if closed or i < n - 1 else left[-1]
        m = a + b
        m /= np.linalg.norm(m)
        off[i] = m / max(0.4, m @ a)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T))])
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))])
    point = lambda i, q: (P[i][0] + off[i][0] * pr[q][1], y - pr[q][0], P[i][1] + off[i][1] * pr[q][1])
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for q in range(len(pr) - 1):
            k.mesh([point(i, q), point(j, q), point(j, q + 1), point(i, q + 1)], [[0, 1, 2], [0, 2, 3]],
                   uv=[[run[i], arc[q]], [run[i + 1], arc[q]], [run[i + 1], arc[q + 1]], [run[i], arc[q + 1]]])
    if ends and not closed:
        k.face([point(0, q) for q in range(len(pr))])
        k.face([point(n - 1, q) for q in range(len(pr))][::-1])


def rounded_square(r, cut, n=0):
    """Eight corners of a square of half width r whose corners are cut by `cut` metres; counter-clockwise from the right end of the front side (y = -r)."""
    c = max(cut, 1e-3)
    return np.array([(r - c, -r), (r, -r + c), (r, r - c), (r - c, r), (-r + c, r), (-r, r - c), (-r, -r + c), (-r + c, -r)])


def square_turn(k, profile, cut=0.2, x=0.0, y=0.0, z=0.0, crease=30, uv=1.0):
    """Like Kit.lathe, but on a square plan with cut corners: profile [(half width, height), ...] or [(half width, height, cut in metres), ...] from bottom to top.
    Smooth along the profile, sharp at the corners. cut: share of the half width that is cut off."""
    pr = [(p[0], p[1], p[2] if len(p) > 2 else p[0] * cut) for p in profile]
    if k.small(2 * max(p[0] for p in pr), 2 * max(p[0] for p in pr), pr[-1][1] - pr[0][1]):
        return
    rings = np.array([np.column_stack([rounded_square(r, c) + [x, y], np.full(8, z + h)]) for r, h, c in pr])
    d = np.diff(np.array([(p[0], p[1]) for p in pr]), axis=0)
    keep = [i for i in range(len(d)) if np.hypot(*d[i]) > 1e-9]
    nr = {i: np.array([d[i][1], -d[i][0]]) / np.hypot(*d[i]) for i in keep}
    cosc = math.cos(math.radians(crease))
    arc = np.concatenate([[0], np.cumsum(np.hypot(*d.T))]) + z
    side = [(0, -1), (0.7071, -0.7071), (1, 0), (0.7071, 0.7071), (0, 1), (-0.7071, 0.7071), (-1, 0), (-0.7071, -0.7071)]
    for a, i in enumerate(keep):
        na = nb = nr[i]
        if a and nr[keep[a - 1]] @ nr[i] > cosc:
            na = nr[i] + nr[keep[a - 1]]
        if a + 1 < len(keep) and nr[keep[a + 1]] @ nr[i] > cosc:
            nb = nr[i] + nr[keep[a + 1]]
        for s in range(8):
            q0, q1 = (s - 1) % 8, s                                # side s lies between the corners s-1 and s
            v = np.array([rings[i][q0], rings[i][q1], rings[i + 1][q1], rings[i + 1][q0]])
            nn = [np.array([side[s][0] * m[0], side[s][1] * m[0], m[1]]) / np.linalg.norm(m) for m in (na, na, nb, nb)]
            w0, w1 = np.linalg.norm(v[1] - v[0]) / 2, np.linalg.norm(v[2] - v[3]) / 2
            f = [t for t in ([0, 1, 2], [0, 2, 3]) if np.linalg.norm(np.cross(v[t[1]] - v[t[0]], v[t[2]] - v[t[0]])) > 1e-9]
            if f:
                k.mesh(v, f, uv=[[-w0, arc[i]], [w0, arc[i]], [w1, arc[i + 1]], [-w1, arc[i + 1]]], n=nn)


def pilaster(k, x, w, d, z0, z1, cap=1.3, foot=1.0, wall=None, stone=None, order="composite"):
    """Flat pillar on a wall that looks towards -y: foot, shaft, capital with leaves and volutes. d: how far it stands out."""
    with k.use(wall) if wall else contextlib.nullcontext():
        k.box(w, d, z1 - z0 - (cap if cap else 0), x, -d / 2, z0, top=False)
    with k.use(stone) if stone else contextlib.nullcontext():
        if foot and not k.lod:
            k.box(w + 0.16, d + 0.08, foot * 0.82, x, -(d + 0.08) / 2, z0)
            k.box(w + 0.24, d + 0.12, foot * 0.14, x, -(d + 0.12) / 2, z0 + foot * 0.86, bottom=True)
        if not cap:
            return
        a = z1 - cap
        if k.lod:
            if not k.small(w, cap, 1e3):
                k.frustum(shapely.box(x - w / 2, -d, x + w / 2, 0), cap, 1.15, a)
            return
        with k.nocollide():
            k.box(w + 0.1, d + 0.05, 0.1, x, -(d + 0.05) / 2, a, bottom=True)
            with k.at(x, 0, a + 0.1):
                k.frustum(shapely.box(-w / 2, -d, w / 2, 0), cap - 0.28, 1.08, 0, top=False)
                n = max(2, round(w / 0.4))
                for i in range(n):                                  # leaves
                    q = -w / 2 + w * (i + 0.5) / n
                    b = w / n * 0.42
                    k.face([(q - b, -d - 0.02, 0), (q + b, -d - 0.02, 0), (q + b * 0.8, -d - 0.13, cap * 0.42), (q - b * 0.8, -d - 0.13, cap * 0.42)])
                    k.face([(q - b * 0.8, -d - 0.13, cap * 0.42), (q + b * 0.8, -d - 0.13, cap * 0.42), (q + b * 0.5, -d, cap * 0.5), (q - b * 0.5, -d, cap * 0.5)])
                for s in (-1, 1):                                   # volutes
                    r = min(0.24, cap * 0.2)
                    p = [(s * (w / 2 - r * 0.35) + r * math.cos(t), cap * 0.62 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
                    relief(k, Polygon(p), 0.16, -d)
            k.box(w + 0.3, d + 0.2, 0.18, x, -(d + 0.2) / 2, z1 - 0.18, bottom=True)


def ring_xz(x, z, r, n=16, start=0.0):
    return [(x + r * math.cos(start + 2 * math.pi * i / n), z + r * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


def clock(k, x, z, r, y=0.0, dial="dial", hands="iron", hour=10.25):
    """Clock face on a wall that looks towards -y, with 12 marks and two hands."""
    n = k.seg(20, 6)
    if k.small(2 * r, 2 * r, 1e3):
        return
    with k.nocollide():
        with k.use(hands):
            relief(k, Polygon(ring_xz(x, z, r, n)), 0.06, y)
        with k.use(dial):
            sheet(k, Polygon(ring_xz(x, z, r * 0.92, n)), y - 0.07)
        if k.lod:
            return
        with k.use(hands):
            for i in range(12):
                a = math.radians(30 * i)
                c, s = math.cos(a), math.sin(a)
                b = r * (0.055 if i % 3 else 0.085)
                p = lambda u, v: (x + u * c - v * s, y - 0.085, z + u * s + v * c)
                k.face([p(r * 0.62, -b), p(r * 0.86, -b), p(r * 0.86, b), p(r * 0.62, b)])
            for ln, w, t in ((0.5, 0.07, hour / 12), (0.8, 0.045, hour % 1)):
                a = math.pi / 2 - 2 * math.pi * t
                c, s = math.cos(a), math.sin(a)
                p = lambda u, v: (x + u * c - v * s, y - 0.1, z + u * s + v * c)
                k.face([p(-r * 0.12, -r * w), p(r * ln, -r * w * 0.5), p(r * ln, r * w * 0.5), p(-r * 0.12, r * w)])


def sunburst(k, x, z, r, y=0.0, n=20, inner=0.35, thick=0.05, both=False):
    """Gilded star of rays, long and short in turn."""
    m = n if not k.lod else 8
    p = []
    for i in range(2 * m):
        a = math.pi * i / m
        q = r * (inner if i % 2 else (1.0 if i % 4 == 0 else 0.84))
        p.append((x + q * math.cos(a), z + q * math.sin(a)))
    with k.nocollide():
        sheet(k, Polygon(p), y - thick)
        if both:
            sheet(k, Polygon(p), y + thick, back=True)


def iron_cross(k, h, x=0.0, y=0.0, z=0.0, t=0.09, mat="iron", star=True):
    """Baroque double-armed cross with rays on a rod, facing -y."""
    with k.use(mat), k.nocollide():
        k.beam((x, y, z), (x, y, z + h), t)
        a = z + h * 0.68
        k.beam((x - h * 0.27, y, a), (x + h * 0.27, y, a), t)
        if star and not k.lod:
            for s in (-1, 1):
                k.beam((x - h * 0.14, y, a - s * h * 0.14), (x + h * 0.14, y, a + s * h * 0.14), t * 0.7)
                p = [(x + s * h * 0.02, y, z + h * 0.04), (x + s * h * 0.13, y, z + h * 0.1), (x + s * h * 0.11, y, z + h * 0.24), (x + s * h * 0.03, y, z + h * 0.32)]
                for q, w in zip(p[:-1], p[1:]):
                    k.beam(q, w, t * 0.6)


def compare(build, path, photo, eye, at, fov, crop=None, height=900, **kw):
    """Preview from the viewpoint of a photograph beside the photograph itself. crop: (x0, y0, x1, y1) of the photograph in pixels."""
    from PIL import Image

    from kit.kit import preview
    a = Image.open(photo)
    if crop:
        a = a.crop(crop)
    w = round(a.width * height / a.height)
    a = a.resize((w, height))
    preview(build, path, views=[(eye, at, fov)], size=(w, height), **kw)
    b = Image.open(path)
    s = Image.new("RGB", (2 * w + 10, height))
    s.paste(a, (0, 0)); s.paste(b, (w + 10, 0))
    s.save(path)


# ---- round buildings ----------------------------------------------------------------------------------------------------------------------------

def on(r, a):
    """Point of a circle, a in degrees (0 = +x, -90 = front)."""
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def disc(r, n):
    return Polygon([on(r, 360 * i / n) for i in range(n)])


def arcs(k, r, start, sweep, n):
    """n flat pieces of a round wall, counter-clockwise from `start` degrees: gives (number, length) inside the frame of each piece."""
    for i in range(n):
        with k.along(on(r, start + sweep * i / n), on(r, start + sweep * (i + 1) / n)) as L:
            yield i, L


def facing(k, r, a, z=0.0):
    """Frame on a circle: -y looks outwards at the direction a."""
    return k.at(*on(r, a), z, yaw=a + 90)


@contextlib.contextmanager
def leaning(k, deg):
    """Frame whose wall leans back by `deg` degrees, for windows in a steep roof."""
    a, old = math.radians(-deg), k.M
    R = np.eye(4)
    R[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    k.M = old @ R
    yield k
    k.M = old


@contextlib.contextmanager
def mirror(k):
    """Frame seen in a mirror: x runs the other way."""
    old = k.M
    k.M = old @ np.diag([-1.0, 1.0, 1.0, 1.0])
    yield k
    k.M = old


# ---- ruins --------------------------------------------------------------------------------------------------------------------------------------

def jitter(x, y, step=0.12, seed=0):
    """Repeatable number in 0..1 for a place, the same for all corners within a metre: heights of a broken wall."""
    return float(np.random.default_rng([int(round(x / 1.5)) + 9000, int(round(y / 1.5)) + 9000, seed]).random() // step * step)


def ruin(k, poly, top, foot, step=2.4, wall="ruin", crown="crown"):
    """Remains of a wall over the footprint `poly`: upright faces and a broken top. top(x, y) = height of the top at a place, foot = lower edge."""
    from shapely.geometry.polygon import orient
    for p in _parts(poly):
        p = orient(p.simplify((0.05, 0.4, 1.2)[k.lod]))
        if p.is_empty or p.area < 0.05:
            continue
        ring = shapely.segmentize(p, step * (1, 2.0, 50)[k.lod])
        for edge in (ring.exterior, *ring.interiors):
            c = np.asarray(edge.coords)
            z = np.array([top(x, y) for x, y in c])
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
            d = np.diff(c, axis=0) / np.diff(run)[:, None]
            with k.use(wall):
                i = 0
                while i < len(d):                                         # straight stretches share their corners
                    j = i + 1
                    while j < len(d) and d[i] @ d[j] > 0.9995:
                        j += 1
                    m = j - i + 1
                    v = np.concatenate([np.column_stack([c[i:j + 1], np.full(m, foot)]), np.column_stack([c[i:j + 1], z[i:j + 1]])])
                    f = [t for q in range(m - 1) for t in ([q, q + 1, m + q + 1], [q, m + q + 1, m + q])]
                    k.mesh(v, f, uv=np.column_stack([np.tile(run[i:j + 1], 2), v[:, 2]]), n=np.tile([d[i][1], -d[i][0], 0.0], (2 * m, 1)))
                    i = j
        with k.use(crown):
            v, f = _earcut(ring)
            v = np.column_stack([v, [top(x, y) for x, y in v]])
            n = np.zeros_like(v)
            fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            for q in range(3):
                np.add.at(n, f[:, q], fn)
            k.mesh(v, f, uv=v[:, :2], n=n + [0, 0, 1e-6])
