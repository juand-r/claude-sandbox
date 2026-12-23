"""Small things of the streets: bins, bollards, blocks, planters, bicycles, pumps, hydrants, machines, cabinets, containers.

    python props/small.py [name ...]                       builds the kinds with these names, without names all of them
    python props/small.py preview out.png name [level]     quick picture without a browser

Frame: metres, z up, origin on the ground in the middle of the foot, the front looks to -y.  Sizes: pipeline/prop_kinds.py.  Photographs used as reference: docs/sources/street.md.

Three levels: 0 up to 13 m x size^0.75, 1 up to 45 m x size^0.75, 2 beyond.  At the end of level 1 a pixel is 2 to 4 cm wide, so thin tubes get thicker there on purpose:
a bar of one pixel does not flicker, a bar of a third of a pixel does.
"""
import contextlib
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import export  # noqa: E402
from kit.kit import preview  # noqa: E402

RAYS = (64, 32, 16)


# ---- shapes that the kit does not have ----------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def keep(k):
    """Nothing in here is left out for being small."""
    old, k.min = k.min, 0.0
    yield
    k.min = old


def _ring(w, d, r, seg):
    """Corners of a rectangle with round corners, counter-clockwise: points and their normals.  seg = 1 is a bevel that is shaded as a round edge, r = 0 a sharp corner."""
    p, n = [], []
    for i, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        c = np.array([sx * (w / 2 - r), sy * (d / 2 - r)])
        for a in np.radians(np.linspace(-90, 0, seg + 1) + 90 * i):
            u = np.array([math.cos(a), math.sin(a)])
            p.append(c + r * u), n.append(u)
    return np.array(p), np.array(n)


def _plain(levels, bevel):
    """The same profile without its rounded edges."""
    out = [levels[0]]
    for i, (a, b) in enumerate(zip(levels[:-1], levels[1:])):
        if a[0] != b[0] and a[1] != b[1] and math.dist(a, b) < bevel:
            if i == len(levels) - 2:
                b = (a[0], b[1])                                    # upper edge: the wall goes on to the top
            elif i == 0:
                out = [(b[0], a[1])]                                # lower edge: the wall begins at the ground
        while len(out) > 1 and out[-1][0] == b[0] == out[-2][0]:
            out.pop()
        out.append(b)
    return out[1:] if len(out) > 1 and out[0] == out[1] else out


def body(k, w, d, levels, r=0.03, seg=1, x=0, y=0, z=0, top=True, bottom=False, bevel=0.09):
    """A box with round edges.  levels: [(inset, height), ...] from bottom to top; sloping steps shorter than `bevel` are shaded as rounded edges."""
    if k.small(w, d, levels[-1][1] - levels[0][1]):
        return
    if k.lod:
        levels, seg, r = _plain(levels, bevel), 1, r if r >= 0.08 and k.lod == 1 else 0
    lv = np.array(levels, float)
    step = np.diff(lv, axis=0)
    flat = np.column_stack([step[:, 1], step[:, 0]]) / np.hypot(*step.T)[:, None]                      # (outwards, upwards): normal of each strip
    soft = [math.hypot(*s) < bevel and abs(s[0]) > 1e-6 and abs(s[1]) > 1e-6 for s in step]
    rings = [_ring(w - 2 * a, d - 2 * a, max(r - a, 0) if r else 0, seg) for a, _ in lv]
    run = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(rings[0][0], -1, 0) - rings[0][0]).T))])
    arc = np.concatenate([[lv[0, 1]], lv[0, 1] + np.cumsum(np.hypot(*step.T))])
    m = len(rings[0][0])
    for i in range(len(step)):
        lo = hi = flat[i]
        if soft[i]:
            lo = flat[i - 1] if i and not soft[i - 1] else flat[i] + (flat[i - 1] if i else 0)
            hi = flat[i + 1] + (flat[i] if soft[i + 1] else 0) if i + 1 < len(step) else np.array([0.0, 1.0]) if top else flat[i]
        (p0, n0), (p1, n1) = rings[i], rings[i + 1]
        v, n, uv, f = [], [], [], []
        for j in range(m):
            q = (j + 1) % m
            if np.hypot(*(p0[q] - p0[j])) < 1e-6 and np.hypot(*(p1[q] - p1[j])) < 1e-6:
                continue
            face = not np.allclose(n0[j], n0[q])                   # part of a round corner
            e = p0[q] - p0[j]
            flat_n = np.array([e[1], -e[0]]) / max(np.hypot(*e), 1e-9)
            a, b = (n0[j], n0[q]) if face else (flat_n, flat_n)
            o = len(v)
            v += [[*p0[j], lv[i, 1]], [*p0[q], lv[i, 1]], [*p1[q], lv[i + 1, 1]], [*p1[j], lv[i + 1, 1]]]
            n += [[*(a * lo[0]), lo[1]], [*(b * lo[0]), lo[1]], [*(b * hi[0]), hi[1]], [*(a * hi[0]), hi[1]]]
            uv += [[run[j], arc[i]], [run[j + 1], arc[i]], [run[j + 1], arc[i + 1]], [run[j], arc[i + 1]]]
            f += [[o, o + 1, o + 2], [o, o + 2, o + 3]]
        n = np.array(n)
        k.mesh(np.array(v) + [x, y, z], f, uv, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None])
    for on, i, up in ((top, -1, True), (bottom, 0, False)):
        if on:
            p = rings[i][0]
            p = p[[j for j in range(m) if np.hypot(*(p[j] - p[j - 1])) > 1e-6]]
            t = np.array([[0, j, j + 1] for j in range(1, len(p) - 1)])
            v = np.column_stack([p, np.full(len(p), lv[i, 1])]) + [x, y, z]
            k.mesh(v, t if up else t[:, ::-1], np.column_stack([v[:, 0], v[:, 1]]), np.tile([0, 0, 1.0 if up else -1.0], (len(v), 1)))


def panel(k, w, h, x=0, z=0, y=0, uv=None):
    """Upright rectangle that looks to -y, z is its lower edge."""
    a, b = x - w / 2, x + w / 2
    k.mesh([[a, y, z], [b, y, z], [b, y, z + h], [a, y, z + h]], [[0, 1, 2], [0, 2, 3]], uv if uv is not None else [[a, z], [b, z], [b, z + h], [a, z + h]])


def leaf(k, points, uv=None):
    """Flat polygon that is seen from both sides."""
    p = np.asarray(points, float)
    f = np.array([[0, i, i + 1] for i in range(1, len(p) - 1)])
    k.mesh(p, f, uv), k.mesh(p, f[:, ::-1], uv)


def rod(k, path, r, n=8, caps=False):
    """Tube of any thinness; n sides at level 0, 5/8 of them at level 1."""
    with keep(k):
        k.tube(path, r, n, caps)


def bar(k, a, b, w, h=None, caps=False, up=(0, 0, 1)):
    """Square bar of any thinness."""
    with keep(k):
        k.beam(a, b, w, h, up, caps)


def strap(k, path, w, t, x=0):
    """Flat bar w wide (along x) and t thick that follows a line [(y, z), ...] in the plane across x: cast iron legs, mudguards."""
    p = np.asarray(path, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    s = np.column_stack([-d[:, 1], d[:, 0]]) * t / 2
    a, b, run = p - s, p + s, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = lambda q, side: [x + side * w / 2, q[0], q[1]]
    for i in range(len(p) - 1):
        u = [[0, run[i]], [w, run[i]], [w, run[i + 1]], [0, run[i + 1]]]
        q = [[0, 1, 2], [0, 2, 3]]
        k.mesh([at(b[i], 1), at(b[i], -1), at(b[i + 1], -1), at(b[i + 1], 1)], q, u)
        k.mesh([at(a[i], -1), at(a[i], 1), at(a[i + 1], 1), at(a[i + 1], -1)], q, u)
        k.mesh([at(a[i], 1), at(b[i], 1), at(b[i + 1], 1), at(a[i + 1], 1)], q, u)
        k.mesh([at(b[i], -1), at(a[i], -1), at(a[i + 1], -1), at(b[i + 1], -1)], q, u)


def disc(k, r, x, y, z, n=12, both=False):
    """Upright disc that looks to -y."""
    a = np.linspace(0, 2 * math.pi, k.seg(n, 6), endpoint=False)
    p = np.column_stack([x + r * np.cos(a), np.full(len(a), y), z + r * np.sin(a)])
    f = np.array([[0, i, i + 1] for i in range(1, len(a) - 1)])
    k.mesh(p, f)
    if both:
        k.mesh(p, f[:, ::-1])


def ring_edges(points, kind, closed=True):
    """Edges to slide on along a line of points."""
    n = len(points)
    return [[list(points[i]), list(points[(i + 1) % n]), kind] for i in range(n if closed else n - 1)]


def top_edges(w, d, z, kind="ledge", x=0, y=0):
    a, b = w / 2, d / 2
    return ring_edges([(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)], kind)


KINDS = {}                                                         # name -> (function, options of export)


def prop(name, **options):
    def add(f):
        KINDS[name] = (f, options)
        return f
    return add


def main(kinds, argv):
    if argv[:1] == ["preview"]:
        out, name, lod = argv[1], argv[2], int(argv[3]) if len(argv) > 3 else 0
        preview(kinds[name][0], out, size=(480, 400), lod=lod)
        return
    for name in argv or kinds:
        f, options = kinds[name]
        export(name, f, group="props", rays=RAYS, **options)


# ---- bins ---------------------------------------------------------------------------------------------------------------------------------

