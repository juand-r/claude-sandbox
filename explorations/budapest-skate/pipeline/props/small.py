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
        q = [[0, 2, 1], [0, 3, 2]]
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

@prop("bin")
def bin_(k):
    """Dark grey steel cylinder with a hood, as at Deak Ferenc ter and at the hire stations."""
    k.material("steel", "#3f464a", rough=0.5, metal=0.2, vary=0.05)
    k.material("inside", "#101213", rough=0.9)
    k.material("trim", "#9a9fa1", rough=0.4, metal=0.7)
    if k.lod == 2:
        with keep(k), k.use("steel"):
            k.lathe([(0.21, 0), (0.225, 0.76), (0.235, 0.98), (0, 1.0)], n=14)
        return
    n = 18 if k.lod == 0 else 13
    with keep(k), k.use("steel"):
        k.lathe([(0.17, 0), (0.17, 0.05), (0.225, 0.05), (0.225, 0.74), (0.19, 0.74)], n=n)
        k.lathe([(0.225, 0.87), (0.235, 0.87), (0.235, 0.96), (0.2, 1.0), (0, 1.005)], n=n)
        for _ in k.ring(3, 0, 30):
            k.box(0.05, 0.02, 0.14, 0, -0.205, 0.735)
    with keep(k), k.use("inside"):
        k.lathe([(0.16, 0.73), (0.16, 0.9)], n=n - 6)
        k.lathe([(0.2, 0.744), (0.0, 0.744)], n=n - 6)
    if k.lod == 0:
        with k.use("inside"):
            for s in (-1, 1):                                       # gap of the door
                with k.at(yaw=s * 48):
                    panel(k, 0.006, 0.62, 0, 0.09, -0.2262)
        with k.use("trim"):
            k.lathe([(0.228, 0.70), (0.232, 0.705), (0.232, 0.725), (0.228, 0.73)], n=n)
            with k.at(yaw=48):
                k.box(0.018, 0.008, 0.03, -0.02, -0.229, 0.44)


@prop("bin_plastic")
def bin_plastic(k):
    """The light green plastic bin of the city's waste company, 50 litres, on a steel post: the usual one outside the inner city.  Not in the table of kinds yet."""
    k.material("green", "#5d9047", rough=0.5, vary=0.05)
    k.material("inside", "#1b2a16", rough=0.9)
    k.material("steel", "#8a8f91", rough=0.5, metal=0.6)
    k.material("black", "#1d1f20", rough=0.6)
    with k.use("steel"):
        bar(k, (0, 0.2, 0), (0, 0.2, 1.24), 0.05) if k.lod else rod(k, [(0, 0.2, 0), (0, 0.2, 1.24)], 0.03, 8, True)
    if k.lod == 2:
        with keep(k), k.use("green"):
            k.box(0.40, 0.3, 0.78, 0, 0.01, 0.44)
        return
    with k.use("green"):
        with keep(k):
            body(k, 0.44, 0.34, [(0.075, 0.40), (0.05, 0.43), (0.0, 0.98)], r=0.09, seg=2, top=False, bottom=True)
            body(k, 0.47, 0.37, [(0.015, 0.96), (0.0, 0.965), (0.0, 1.0), (0.015, 1.005)], r=0.1, seg=2, top=False)
            hood = [(0.17, 1.0), (0.165, 1.12), (0.12, 1.2), (0.03, 1.235), (-0.07, 1.225), (-0.13, 1.19)]
            hood = hood if k.lod == 0 else [hood[0], hood[2], hood[4]]
            v = [[s * (0.225 if z < 1.1 else 0.205), y, z] for y, z in hood for s in (-1, 1)]
            f = [t for i in range(len(hood) - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]
            up = np.array([[0, y, z - 1.0 + 0.02] for y, z in hood for _ in (0, 1)])
            up /= np.linalg.norm(up, axis=1)[:, None]
            k.mesh(v, np.array(f)[:, ::-1], None, up), k.mesh(v, f, None, -up)
            for s in (-1, 1):                                       # cheeks
                p = [[s * (0.225 if z < 1.1 else 0.205), y, z] for y, z in hood] + [[s * 0.225, -0.05, 1.0]]
                leaf(k, p)
    with keep(k), k.use("inside"):
        k.box(0.45, 0.35, 0.01, 0, 0, 0.985)
    if k.lod == 0:
        with k.use("black"):
            disc(k, 0.07, 0, -0.163, 0.78, 14)
            k.box(0.11, 0.05, 0.1, 0, -0.165, 0.58, bottom=True)


@prop("bin_dog")
def bin_dog(k):
    """Red cylinder on a post with a white notice and a box of bags at the side."""
    k.material("red", "#86342f", rough=0.4, vary=0.05)
    k.material("steel", "#8a8f91", rough=0.5, metal=0.6)
    k.material("white", "#dcdcd6", rough=0.6)
    k.material("dark", "#24282a", rough=0.7)
    with keep(k):
        with k.use("steel"):
            bar(k, (0, 0.14, 0), (0, 0.14, 1.12), 0.05) if k.lod else rod(k, [(0, 0.14, 0), (0, 0.14, 1.12)], 0.027, 8)
        with k.use("red"), k.at(0, -0.03):
            if k.lod == 2:
                k.cylinder(0.165, 0.55, z=0.55, n=14)
            else:
                k.lathe([(0, 0.55), (0.165, 0.55), (0.165, 1.07), (0.172, 1.07), (0.172, 1.11), (0, 1.125)] if k.lod == 0 else [(0, 0.55), (0.168, 0.55), (0.168, 1.11), (0, 1.12)], n=18)
        if k.lod == 0:
            with k.use("white"), k.at(0, -0.03):
                k.lathe([(0.1662, 0.72), (0.1662, 0.92)], n=4, a0=-125, a1=-55)
            with k.use("dark"), k.at(0, -0.03):
                for z in (0.745, 0.775, 0.805):
                    k.lathe([(0.1674, z), (0.1674, z + 0.012)], n=3, a0=-117, a1=-63)
                k.lathe([(0.1674, 0.84), (0.1674, 0.90)], n=2, a0=-108, a1=-72)
                k.lathe([(0.1662, 0.98), (0.1662, 1.05)], n=3, a0=-122, a1=-58)                                                                          # slot
                k.box(0.07, 0.14, 0.26, -0.21, 0.0, 0.78, bottom=True)


@prop("bin_ash")
def bin_ash(k):
    k.material("steel", "#8d9294", rough=0.35, metal=0.8, vary=0.04)
    k.material("dark", "#141516", rough=0.9)
    with keep(k), k.use("steel"):
        if k.lod == 2:
            k.box(0.09, 0.09, 1.0)
            return
        k.lathe([(0.12, 0), (0.12, 0.012), (0.03, 0.02), (0.03, 0.62), (0.05, 0.62), (0.05, 0.94), (0.03, 0.965), (0, 0.97)], n=14)
    with keep(k), k.use("dark"):
        for _ in k.ring(3, 0, 90):
            panel(k, 0.035, 0.02, 0, 0.885, -0.0505)


# ---- bollards and blocks ------------------------------------------------------------------------------------------------------------------

@prop("bollard")
def bollard(k):
    """The slim dark green post of the inner districts: tube with a cast collar at the foot and a flat cap."""
    k.material("steel", "#1f4035", rough=0.45, metal=0.15, vary=0.06)
    k.material("band", "#c9cbc4", rough=0.45, vary=0.04)
    if k.lod == 2:
        with keep(k), k.use("steel"):
            k.lathe([(0.065, 0), (0.05, 0.2), (0.05, 0.95), (0, 0.95)], n=12)
        return
    with keep(k):
        with k.use("steel"):
            if k.lod == 0:
                k.lathe([(0.075, 0), (0.075, 0.02), (0.06, 0.04), (0.06, 0.13), (0.066, 0.14), (0.066, 0.155), (0.05, 0.175), (0.042, 0.19), (0.042, 0.84)], n=12)
                k.lathe([(0.042, 0.88), (0.042, 0.91), (0.049, 0.915), (0.049, 0.935), (0.035, 0.95), (0, 0.952)], n=12)
            else:
                k.lathe([(0.07, 0), (0.062, 0.15), (0.044, 0.19), (0.044, 0.95), (0, 0.95)], n=10)
        with k.use("band"):
            k.lathe([(0.0425, 0.84), (0.0425, 0.88)] if k.lod == 0 else [(0.047, 0.84), (0.047, 0.885)], n=12 if k.lod == 0 else 10)


@prop("bollard_iron")
def bollard_iron(k):
    """Cast iron post of the old town: base, slightly swelling shaft with rings, ball."""
    k.material("iron", "#26372f", rough=0.5, metal=0.25, vary=0.05)
    if k.lod == 2:
        with keep(k), k.use("iron"):
            k.lathe([(0.095, 0), (0.055, 0.2), (0.05, 0.72), (0.07, 0.8), (0, 0.9)], n=12)
        return
    with keep(k), k.use("iron"):
        if k.lod == 0:
            k.lathe([(0.11, 0), (0.11, 0.05), (0.095, 0.075), (0.095, 0.17), (0.075, 0.2), (0.062, 0.235), (0.058, 0.30), (0.05, 0.66), (0.066, 0.675), (0.07, 0.69), (0.066, 0.705), (0.045, 0.72), (0.034, 0.735), (0.034, 0.77)], n=12)
            for _ in k.ring(8, 0.056):                              # flutes
                k.beam((0, 0, 0.31), (0, 0.008, 0.64), 0.014, 0.012, caps=False)
            k.sphere(0.072, 0, 0, 0.828, n=12)
        else:
            k.lathe([(0.11, 0), (0.095, 0.18), (0.058, 0.24), (0.05, 0.66), (0.07, 0.69), (0.038, 0.74), (0.07, 0.80), (0.06, 0.87), (0, 0.9)], n=10)


@prop("bollard_stone")
def bollard_stone(k):
    k.material("stone", "#b9b2a3", rough=0.9, vary=0.14)
    with keep(k), k.use("stone"):
        if k.lod == 2:
            k.lathe([(0.17, 0), (0.25, 0.25), (0.15, 0.45), (0, 0.5)], n=14)
            return
        a = np.radians(np.linspace(-55, 90, 9 if k.lod == 0 else 6))
        k.lathe([(0.19, 0), (0.19, 0.03), *((0.25 * math.cos(t), 0.25 + 0.25 * math.sin(t)) for t in a)], n=18, crease=50)


@prop("block", info={"edges": top_edges(0.96, 0.46, 0.5)})
def block(k):
    k.material("concrete", "#a9a69d", rough=0.95, vary=0.16)
    k.material("dark", "#4b4a46", rough=1.0)
    if k.lod:
        with keep(k), k.use("concrete"):
            k.box(1.0, 0.5, 0.5)
        return
    with k.use("concrete"):
        body(k, 1.0, 0.5, [(0.012, 0), (0, 0.012), (0, 0.48), (0.02, 0.5)], r=0.02)
    with k.use("dark"), k.nocollide():
        for x in (-0.28, 0.28):                                     # holes of the lifting hooks
            k.flat([(x + 0.03 * math.cos(t), 0.03 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], 0.503)


@prop("jersey", info={"edges": [[[-0.98, 0, 0.8], [0.98, 0, 0.8], "ledge"]]})
def jersey(k):
    k.material("concrete", "#b0ada3", rough=0.95, vary=0.16)
    k.material("dark", "#1b1b1a", rough=1.0)
    k.material("red", "#84382f", rough=0.6)
    half = [(0.29, 0), (0.29, 0.075), (0.15, 0.26), (0.085, 0.785), (0.07, 0.8)] if k.lod == 0 else [(0.29, 0), (0.29, 0.075), (0.15, 0.26), (0.08, 0.8)]
    with keep(k), k.use("concrete"), k.at(yaw=90):
        k.plate(half + [(-a, b) for a, b in reversed(half)], 2.0, -1.0)
    if k.lod == 0:
        for _ in k.ring(2, 0, 90):
            with k.use("dark"):
                for x in (-0.5, 0.5):
                    panel(k, 0.26, 0.05, x, 0.0, -0.292)            # openings for the water and the forks
            with k.use("red"):
                for x in (-0.8, 0.8):
                    k.mesh([[x - 0.09, -0.128, 0.47], [x + 0.09, -0.128, 0.47], [x + 0.09, -0.112, 0.6], [x - 0.09, -0.112, 0.6]], [[0, 1, 2], [0, 2, 3]])



# ---- plants -------------------------------------------------------------------------------------------------------------------------------

def bush(k, blobs, leaf_size, count, greens, core, seed=3, flowers=(), share=0.0):
    """Shrub: a dark core and leaves on its surface.  blobs: [(x, y, z, radius, height), ...], half ellipsoids.  greens, flowers: materials of the leaves."""
    rng = np.random.default_rng(seed)
    with keep(k), k.nocollide():
        with k.use(core):
            for x, y, z, r, h in blobs:
                t = np.linspace(0, math.pi / 2, 4 if k.lod == 0 else 3)
                k.lathe([(r * 0.84 * math.cos(a), z + h * 0.86 * math.sin(a)) for a in t], n=9 if k.lod == 0 else 10 if k.lod == 1 else 12, x=x, y=y, crease=80)
        if k.lod == 2:
            return
        n = count if k.lod == 0 else count // 4
        size = leaf_size if k.lod == 0 else leaf_size * 1.7
        area = np.array([b[3] * (b[3] + b[4]) for b in blobs])
        for i in range(n):
            x, y, z, r, h = blobs[rng.choice(len(blobs), p=area / area.sum())]
            a, t = rng.uniform(0, 2 * math.pi), math.asin(rng.uniform(0.02, 1.0))
            u = np.array([math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t)])
            p = np.array([x, y, z]) + u * [r, r, h] * rng.uniform(0.88, 1.1)
            normal = u * [1, 1, r / h] + rng.normal(0, 0.5, 3) + [0, 0, 0.25]
            normal /= np.linalg.norm(normal)
            s = np.cross(normal, rng.normal(0, 1, 3))
            s /= np.linalg.norm(s)
            q = np.cross(normal, s)
            w = size * rng.uniform(0.7, 1.25)
            flower = rng.random() < share * (0.3 + t)               # flowers sit on top
            name = flowers[rng.integers(len(flowers))] if flower else greens[rng.integers(len(greens))]
            wide = 0.42 if flower else 0.24
            c = [p - s * w * 0.5, p + q * w * wide, p + s * w * 0.6, p - q * w * wide]
            smooth = np.tile((u + 0.5 * normal) / np.linalg.norm(u + 0.5 * normal), (4, 1))
            with k.use(name):
                k.mesh(c, [[0, 2, 1], [0, 3, 2]], np.array([[0, 0], [w, 0], [w, w], [0, w]]), smooth)


GREENS = [("leaf1", "#4f6a35"), ("leaf2", "#637c3f"), ("leaf3", "#3c5630")]


def plant_materials(k):
    k.material("core", "#1c2716", rough=1.0, vary=0.2)
    for n, c in GREENS:
        k.material(n, c, rough=0.75, vary=0.12)
    k.material("earth", "#4a3b2d", rough=1.0, vary=0.2)


def box_edges(w, z):
    return [[[a[0], a[1], z], [b[0], b[1], z], "ledge"] for a, b in zip(*(lambda c: (c, c[1:] + c[:1]))([(-w, -w), (w, -w), (w, w), (-w, w)]))]


@prop("planter", info={"edges": box_edges(0.585, 0.6)})
def planter(k):
    """Box of weathering steel with a folded rim, a low hedge in it."""
    k.material("corten", "#70503f", rough=0.9, vary=0.2)
    k.material("seam", "#4c2d20", rough=1.0)
    plant_materials(k)
    with keep(k):
        with k.use("corten"):
            if k.lod == 0:
                body(k, 1.2, 1.2, [(0.03, 0), (0.03, 0.05)], r=0, top=False)
                body(k, 1.2, 1.2, [(0, 0.05), (0, 0.594), (0.006, 0.6)], r=0.008, top=False, bottom=True)
                ring = [(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)]
                for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):                                                                       # rim, 5 cm wide
                    i = lambda p, q: [p * 0.55 / 0.6, q * 0.55 / 0.6, 0.6]
                    k.face([[a * 0.99, b * 0.99, 0.6], [c * 0.99, d * 0.99, 0.6], i(c, d), i(a, b)]), k.face([i(a, b), i(c, d), [*i(c, d)[:2], 0.5], [*i(a, b)[:2], 0.5]])
            else:
                k.box(1.2, 1.2, 0.6)
        with k.use("earth"):
            if k.lod == 0:
                k.flat([(-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)], 0.55)
        if k.lod == 0:
            with k.use("seam"):
                for _ in k.ring(4):
                    panel(k, 0.004, 0.53, 0.0, 0.06, -0.6015)
    spots = [(-0.26, -0.24, 0.55, 0.32, 0.42), (0.27, -0.22, 0.55, 0.31, 0.36), (-0.24, 0.27, 0.55, 0.3, 0.38), (0.26, 0.26, 0.55, 0.32, 0.46), (0.0, 0.0, 0.55, 0.33, 0.52)]
    bush(k, spots if k.lod < 2 else [(0, 0, 0.55, 0.56, 0.45)], 0.082, 950, ["leaf1", "leaf2", "leaf3"], "core")


@prop("planter_round", info={"edges": ring_edges([(0.42 * math.cos(math.radians(a)), 0.42 * math.sin(math.radians(a)), 0.52) for a in range(0, 360, 45)], "ledge")})
def planter_round(k):
    """Bowl of washed concrete with summer flowers."""
    k.material("concrete", "#a59f92", rough=1.0, vary=0.18)
    plant_materials(k)
    for n, c in (("flower1", "#b03a48"), ("flower2", "#d9d2c6"), ("flower3", "#c98a35")):
        k.material(n, c, rough=0.7)
    with keep(k), k.use("concrete"):
        if k.lod == 0:
            k.lathe([(0.26, 0), (0.26, 0.05), (0.3, 0.06), (0.41, 0.3), (0.44, 0.42), (0.45, 0.44), (0.45, 0.505), (0.435, 0.52), (0.38, 0.52), (0.37, 0.47)], n=24)
        else:
            k.lathe([(0.27, 0), (0.41, 0.3), (0.45, 0.45), (0.45, 0.52), (0, 0.52)][: 5 if k.lod else 4], n=18)
    if k.lod == 0:
        with k.use("earth"):
            k.lathe([(0.375, 0.48), (0, 0.49)], n=16)
    bush(k, [(-0.13, -0.1, 0.48, 0.23, 0.24), (0.14, -0.09, 0.48, 0.22, 0.2), (0.0, 0.13, 0.48, 0.24, 0.27)] if k.lod < 2 else [(0, 0, 0.5, 0.36, 0.24)], 0.062, 560, ["leaf1", "leaf2"], "core", 5, ["flower1", "flower1", "flower2", "flower3"], 0.45)


# ---- bicycles ------------------------------------------------------------------------------------------------------------------------------
# length along y, the front wheel at -y

@prop("bike_hoop", info={"edges": [[[0, -0.27, 0.8], [0, 0.27, 0.8], "rail"]]})
def bike_hoop(k):
    k.material("steel", "#9a9fa2", rough=0.35, metal=0.75, vary=0.04)
    r, c, top = 0.024, 0.13, 0.776
    if k.lod == 2:
        with keep(k), k.use("steel"):
            for s in (-1, 1):
                k.box(0.055, 0.055, 0.8, 0, s * 0.375)
            k.box(0.055, 0.7, 0.055, 0, 0, 0.745, bottom=True)
        return
    n = 4 if k.lod == 0 else 2
    a = np.linspace(0, math.pi / 2, n + 1)
    right = [(0, 0.376 - c + c * math.cos(t), top - c + c * math.sin(t)) for t in a]
    path = [(0, 0.376, 0), *right, *[(0, -y, z) for _, y, z in reversed(right)], (0, -0.376, 0)]
    with k.use("steel"):
        rod(k, path, r if k.lod == 0 else 0.027, 7 if k.lod == 0 else 6)
        if k.lod == 0:
            for s in (-1, 1):
                with k.at(0, s * 0.376), keep(k):
                    k.lathe([(0.05, 0), (0.024, 0.01)], n=8)


@prop("bike_wall_loop")
def bike_wall_loop(k):
    """Two bent rods that hold a front wheel, bolted to the ground."""
    k.material("steel", "#8f9496", rough=0.45, metal=0.7, vary=0.05)
    with keep(k), k.use("steel"):
        for s in (-1, 1):
            if k.lod == 2:
                k.box(0.035, 0.42, 0.035, s * 0.045, 0, 0.32, bottom=True), k.box(0.035, 0.035, 0.34, s * 0.045, 0.2)
                continue
            t = np.linspace(0, math.pi, 8 if k.lod == 0 else 4)
            rod(k, [(s * 0.045, 0.22, 0), *[(s * 0.045, 0.22 * math.cos(a), 0.2 + 0.15 * math.sin(a)) for a in t], (s * 0.045, -0.22, 0)], 0.009 if k.lod == 0 else 0.014, 6 if k.lod == 0 else 5)
        if k.lod < 2:
            for y in (-0.22, 0.22):
                k.box(0.16, 0.04, 0.008, 0, y)


def hoop_band(k, section, n, a0=0.0, a1=360.0):
    """Turns a section [(x, radius), ...] about the axle (the x axis): tyres, rims, mudguards.  The outside is to the left of the section's way."""
    s = np.asarray(section, float)
    a = np.radians(np.linspace(a0, a1, n + 1))
    d = np.diff(s, axis=0)
    nr = np.column_stack([-d[:, 1], d[:, 0]]) / np.hypot(*d.T)[:, None]                                  # (along x, away from the axle)
    for i in range(len(d)):
        na = nr[i] + (nr[i - 1] if i and nr[i] @ nr[i - 1] > 0.3 else 0)
        nb = nr[i] + (nr[i + 1] if i + 1 < len(d) and nr[i] @ nr[i + 1] > 0.3 else 0)
        c = np.array([np.zeros_like(a), np.cos(a), np.sin(a)]).T
        ax = np.array([1.0, 0, 0])
        v = np.concatenate([c * s[i, 1] + ax * s[i, 0], c * s[i + 1, 1] + ax * s[i + 1, 0]])
        n_ = np.concatenate([c * na[1] / np.linalg.norm(na) + ax * na[0] / np.linalg.norm(na), c * nb[1] / np.linalg.norm(nb) + ax * nb[0] / np.linalg.norm(nb)])
        j = np.arange(n)
        f = np.concatenate([np.column_stack([j, j + 1, j + n + 2]), np.column_stack([j, j + n + 2, j + n + 1])])
        uv = np.concatenate([np.column_stack([a * s[i, 1], np.full(n + 1, s[i, 1])]), np.column_stack([a * s[i, 1], np.full(n + 1, s[i + 1, 1])])])
        t = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
        k.mesh(v, f if t @ n_[0] > 0 else f[:, ::-1], uv, n_)


def spokes(k, r0, r1, x0, n, per, twist, cones=(1, -1)):
    """Spokes as a veil: rings of triangles with the pattern "lattice", whose period is 0.12 in u, `per` spokes in each of the n segments."""
    a = np.linspace(0, 2 * math.pi, n + 1)
    for s in cones:
        v, uv, f = [], [], []
        for i in range(n):
            o = len(v)
            for q, r, x, sh in ((a[i], r0, s * x0, s * twist), (a[i + 1], r0, s * x0, s * twist), (a[i + 1], r1, 0, 0), (a[i], r1, 0, 0)):
                v.append([x, r * math.cos(q + sh), r * math.sin(q + sh)])
            uv += [[0.12 * per * i, 0], [0.12 * per * (i + 1), 0], [0.12 * per * (i + 1), 0.3], [0.12 * per * i, 0.3]]
            f += [[o, o + 1, o + 2], [o, o + 2, o + 3]]
        f = np.array(f)
        k.mesh(v, f, uv), k.mesh(v, f[:, ::-1], uv)


def wheel(k, y, r, half=0.018, n=20):
    """Wheel of a bicycle with its axle at height r: tyre "rubber", rim "silver", spokes "spokes"."""
    with keep(k), k.at(0, y, r):
        if k.lod == 2:
            with k.use("rubber"):
                a = np.linspace(0, 2 * math.pi, 9)
                p = lambda q, t: [0, q * math.cos(t), q * math.sin(t)]
                for i in range(8):
                    leaf(k, [p(r, a[i]), p(r, a[i + 1]), p(r - 0.075, a[i + 1]), p(r - 0.075, a[i])])
            return
        if k.lod == 0:
            with k.use("rubber"):
                hoop_band(k, [(-half, r - 0.03), (-half * 0.62, r - 0.003), (half * 0.62, r - 0.003), (half, r - 0.03)], n)
            with k.use("silver"):
                hoop_band(k, [(half * 0.9, r - 0.03), (half * 0.45, r - 0.05), (-half * 0.45, r - 0.05), (-half * 0.9, r - 0.03)], n)
                with k.at(yaw=90):
                    k.tube([(0, -0.045, 0), (0, 0.045, 0)], 0.018, 7)
            with k.use("spokes"):
                spokes(k, 0.018, r - 0.036, 0.03, 12, 1.5, 0.5)
        else:
            with k.use("rubber"):
                hoop_band(k, [(-0.022, r - 0.03), (0, r), (0.022, r - 0.03)], 12)
            with k.use("silver"):                                   # no spokes: they would be a third of a pixel wide, and this level also casts the shadow, in which the veil is a full disc
                hoop_band(k, [(-0.012, r - 0.058), (-0.02, r - 0.03)], 12), hoop_band(k, [(0.02, r - 0.03), (0.012, r - 0.058), (-0.012, r - 0.058)], 12)


def cycle_materials(k):
    k.material("frame", "#ffffff", rough=0.4, tint=True, vary=0.04)
    k.material("rubber", "#1c1c1c", rough=0.9)
    k.material("silver", "#aeb2b4", rough=0.35, metal=0.7)
    k.material("spokes", "#a9adb0", rough=0.4, metal=0.5, pattern="lattice", size=(0.12, 90.0), line=0.0055)
    k.material("black", "#202224", rough=0.7)
    k.material("saddle", "#2a2624", rough=0.65)
    k.material("lamp", "#d8dcd8", rough=0.2)
    k.material("red", "#8e1b1b", rough=0.3)


def saddle(k, y, z, wide=0.075, long=0.26):
    """Saddle: a wedge that is wide at the back and narrow at the front."""
    if k.lod:
        k.box(wide * 1.5, long, 0.05, 0, y, z - 0.05, bottom=k.lod == 1)
        return
    rows = [(-0.55, 0.12, -0.012), (-0.3, 0.22, 0.004), (0.1, 0.55, 0.0), (0.3, 1.0, 0.008), (0.45, 0.8, 0.012)]              # share of the length, of the width, height
    v, f = [], []
    for s, w, h in rows:
        for t, d in ((-1.0, -0.045), (-0.8, -0.006), (0, 0.0), (0.8, -0.006), (1.0, -0.045)):
            v.append([-t * w * wide, y + s * long, z + h + d])
    for i in range(len(rows) - 1):
        for j in range(4):
            a, b = i * 5 + j, i * 5 + j + 5
            f += [[a, b + 1, a + 1], [a, b, b + 1]]
    m = len(rows) * 5
    v += [v[m - 5 + j] for j in range(5)] + [v[j] for j in range(5)]
    f += [[m, m + 2, m + 1], [m, m + 3, m + 2], [m, m + 4, m + 3], [m + 5, m + 6, m + 7], [m + 5, m + 7, m + 8], [m + 5, m + 8, m + 9]]
    v = np.array(v)
    n = np.zeros_like(v)
    f = np.array(f)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], g)
    k.mesh(v, f, None, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None])


def cranks(k, y, z, r=0.09, hub=(0.52, 0.34), black="black"):
    """Chain wheel on the right, chain, cranks and pedals."""
    if k.lod == 2:
        return
    x = -0.045                                                      # the right side of somebody who rides towards -y
    with k.use("silver" if k.lod == 0 else black):
        with k.at(x, y, z, yaw=-90):
            disc(k, r, 0, 0, 0, 14, both=True)
    with k.use(black):
        for s in ((1, -1) if k.lod == 0 else ()):
            bar(k, (x, y, z + s * r * 0.95), (x, hub[0], hub[1] + s * 0.035), 0.008, 0.012)
        for s in (-1, 1):
            a = math.radians(38)
            end = (y + s * 0.17 * math.cos(a), z + s * 0.17 * math.sin(a))
            bar(k, (s * 0.07, y, z), (s * 0.085, *end), 0.014 if k.lod == 0 else 0.022, 0.024)
            if k.lod == 0:
                k.box(0.09, 0.075, 0.022, s * 0.135, end[0], end[1] - 0.011, bottom=True)


def handlebar(k, y, z, half=0.29, back=0.16, rise=0.04, r=0.011, grip="black"):
    n = 6 if k.lod == 0 else 4
    k_ = 1.0 if k.lod == 0 else 1.5
    side = lambda s: [(s * half * 0.45, y - 0.01, z + rise * 0.6), (s * half * 0.78, y + back * 0.45, z + rise), (s * half, y + back, z + rise)]
    if k.lod == 2:
        leaf(k, [(-half, y + back, z + 0.05), (half, y + back, z + 0.05), (half, y + back, z), (-half, y + back, z)])
        return
    path = [*side(-1)[::-1], (0, y, z), *side(1)] if k.lod == 0 else [side(-1)[2], side(-1)[0], side(1)[0], side(1)[2]]
    rod(k, path, r * k_, n)
    with k.use(grip):
        for s in (-1, 1):
            q = side(s)
            rod(k, [tuple(np.add(np.multiply(q[1], 0.5), np.multiply(q[2], 0.5))), q[2]], (r + 0.006) * k_, n, k.lod == 0)


@prop("bike", solid_level=2)
def bike(k):
    """City bicycle with a diamond frame, mudguards, carrier and lamps; its front wheel is turned a little, as it stands at a rack."""
    cycle_materials(k)
    R, F, B = 0.34, -0.52, 0.52
    bb, st, ht, hb = (0, 0.09, 0.29), (0, 0.215, 0.78), (0, -0.335, 0.85), (0, -0.383, 0.71)
    t = 1.0 if k.lod == 0 else 1.45
    n = 6 if k.lod == 0 else 4
    if k.lod == 2:
        with keep(k):
            wheel(k, F, R), wheel(k, B, R)
            with k.use("frame"):
                for a, b in ((ht, (0, 0.2, 0.75)), (hb, bb), (bb, (0, 0.24, 0.93)), (bb, (0, B, R)), ((0, 0.2, 0.74), (0, B, R)), (ht, (0, F, R)), ((0, -0.32, 0.84), (0, -0.37, 0.99))):
                    a, b = np.array(a), np.array(b)
                    d = (b - a) / np.linalg.norm(b - a)
                    s = np.array([0, -d[2], d[1]]) * 0.028
                    leaf(k, [a - s, b - s, b + s, a + s])
            with k.nocollide():
                with k.use("silver"):
                    handlebar(k, -0.37, 0.98)
                with k.use("saddle"):
                    k.box(0.14, 0.26, 0.06, 0, 0.25, 0.92)
        return
    with keep(k):
        wheel(k, B, R)
        with k.use("frame"):
            rod(k, [(0, -0.35, 0.815), (0, 0.205, 0.755)], 0.0145 * t, n)
            rod(k, [(0, -0.375, 0.735), bb], 0.0175 * t, n)
            rod(k, [bb, st], 0.0155 * t, n)
            rod(k, [hb, ht], 0.019 * t, n + 1)
            for s in (-1, 1):
                rod(k, [(s * 0.03, 0.11, 0.29), (s * 0.055, B, R)], 0.0095 * t, n - 1)
                rod(k, [(s * 0.02, 0.2, 0.73), (s * 0.055, B, R)], 0.008 * t, n - 1)
        with k.use("silver"):
            rod(k, [st, (0, 0.245, 0.93)], 0.013 * t, n)
        with k.use("saddle"):
            saddle(k, 0.25, 0.965)
        cranks(k, bb[1], bb[2], hub=(B, R))
        with k.use("black"):
            for s in (-1, 1) if k.lod == 0 else (0,):               # carrier over the rear wheel
                w = 0.012 if k.lod == 0 else 0.1
                bar(k, (s * 0.055, 0.27, 0.735), (s * 0.055, 0.72, 0.725), w, 0.012 if k.lod == 0 else 0.018)
                rod(k, [(s * 0.055, 0.62, 0.725), (s * 0.06, B + 0.01, R)], 0.005 * t * (2 if k.lod else 1), 4)
            if k.lod == 0:
                for y in (0.36, 0.5, 0.64):
                    bar(k, (-0.055, y, 0.733), (0.055, y, 0.733), 0.01)
                bar(k, (0.04, 0.12, 0.29), (0.11, 0.2, 0.03), 0.014)                                                                # stand
        guard = [(-0.026, R + 0.016), (0, R + 0.026), (0.026, R + 0.016)]
        with k.use("black"):
            with k.at(0, B, R):
                hoop_band(k, guard if k.lod == 0 else [(-0.026, R + 0.02), (0.026, R + 0.02)], 9 if k.lod == 0 else 4, -8, 150)
                hoop_band(k, guard[::-1] if k.lod == 0 else [(0.026, R + 0.02), (-0.026, R + 0.02)], 9 if k.lod == 0 else 4, -8, 150)
        with k.use("red"):
            k.box(0.05, 0.02, 0.04, 0, 0.745, 0.67, bottom=True)
        with k.at(0, -0.42, 0, yaw=11), k.at(0, 0.42, 0):           # what turns with the handlebar
            wheel(k, F, R)
            with k.use("frame"):
                for s in (-1, 1):
                    rod(k, [(s * 0.028, -0.39, 0.70), (s * 0.05, F + 0.03, R + 0.12), (s * 0.05, F, R)] if k.lod == 0 else [(s * 0.03, -0.39, 0.70), (s * 0.05, F, R)], 0.0115 * t, n - 1)
                if k.lod == 0:
                    k.box(0.09, 0.035, 0.03, 0, -0.392, 0.695, bottom=True)
            with k.use("black"), k.at(0, F, R):
                hoop_band(k, guard if k.lod == 0 else [(-0.026, R + 0.02), (0.026, R + 0.02)], 7 if k.lod == 0 else 4, -20, 112)
                hoop_band(k, guard[::-1] if k.lod == 0 else [(0.026, R + 0.02), (-0.026, R + 0.02)], 7 if k.lod == 0 else 4, -20, 112)
            with k.use("silver"):
                rod(k, [ht, (0, -0.318, 0.95), (0, -0.365, 0.985)], 0.013 * t, n)
                handlebar(k, -0.37, 0.985)
            with k.use("black"):
                k.box(0.06, 0.05, 0.06, 0, -0.44, 0.75, bottom=True)
            with k.use("lamp"):
                disc(k, 0.028, 0, -0.467, 0.78, 8)


@prop("bubi", solid_level=2)
def bubi(k):
    """Hire bicycle of the city: light green, one thick curved frame tube, large side panels at the rear wheel, a basket in front.  Without the lettering."""
    k.material("frame", "#8fb84a", rough=0.4, vary=0.04)
    k.material("rubber", "#1c1c1c", rough=0.9)
    k.material("silver", "#b4b8ba", rough=0.35, metal=0.7)
    k.material("spokes", "#a9adb0", rough=0.4, metal=0.5, pattern="lattice", size=(0.12, 90.0), line=0.0055)
    k.material("black", "#1d1f20", rough=0.7)
    k.material("panel", "#a5c06e", rough=0.45, vary=0.04)
    k.material("white", "#e6e8e2", rough=0.5)
    k.material("grey", "#8b9092", rough=0.5)
    k.material("red", "#8e1b1b", rough=0.3)
    k.material("basket", "#86ab48", rough=0.6, pattern="lattice", size=(0.035, 0.035), line=0.012)
    R, F, B = 0.33, -0.53, 0.53
    head, bb = (0, -0.335, 0.86), (0, 0.10, 0.27)
    main_ = [(0, -0.345, 0.79), (0, -0.27, 0.60), (0, -0.16, 0.41), (0, -0.02, 0.29), (0, 0.10, 0.27)]
    skirt = [(R + 0.045) * np.array([math.cos(a), math.sin(a)]) for a in np.radians([-12, 15, 40, 65, 90, 112])]
    skirt = [(B + y, R + z) for y, z in skirt] + [(B - 0.27, R + 0.12), (B - 0.24, R - 0.02), (B + 0.05, R - 0.06)]
    if k.lod == 2:
        with keep(k):
            wheel(k, F, R), wheel(k, B, R)
            with k.use("frame"):
                for a, b in (((0, -0.34, 1.03), (0, -0.2, 0.42)), ((0, -0.2, 0.44), (0, 0.12, 0.27)), ((0, -0.34, 0.8), (0, F, R)), ((0, 0.12, 0.27), (0, B, R))):
                    a, b = np.array(a), np.array(b)
                    d = (b - a) / np.linalg.norm(b - a)
                    s = np.array([0, -d[2], d[1]]) * 0.035
                    leaf(k, [a - s, b - s, b + s, a + s])
            with k.use("panel"):
                leaf(k, [[0, *skirt[i]] for i in (0, 2, 4, 6, 7)])
            with k.nocollide():
                with k.use("black"):
                    handlebar(k, -0.34, 1.02), k.box(0.15, 0.26, 0.06, 0, 0.26, 0.92)
                with k.use("silver"):
                    leaf(k, [[0, 0.17, 0.27], [0, 0.22, 0.27], [0, 0.27, 0.92], [0, 0.22, 0.92]])
                with k.use("frame"):
                    k.box(0.34, 0.24, 0.2, 0, -0.55, 0.76)
        return
    t, n = (1.0, 7) if k.lod == 0 else (1.25, 5)
    with keep(k):
        wheel(k, B, R)
        with k.use("frame"):
            rod(k, main_ if k.lod == 0 else [main_[0], main_[2], main_[4]], [0.033 * t] * 5 if k.lod == 0 else [0.036] * 3, n)
            rod(k, [(0, 0.12, 0.27), (0, 0.205, 0.62)], 0.022 * t, n)
            rod(k, [(0, -0.375, 0.70), head], 0.024 * t, n)
            for s in (-1, 1):
                rod(k, [(s * 0.03, 0.12, 0.27), (s * 0.06, B, R)], 0.012 * t, 5)
                if k.lod == 0:
                    rod(k, [(s * 0.02, 0.19, 0.56), (s * 0.06, B, R)], 0.009, 5)
        with k.use("silver"):
            rod(k, [(0, 0.20, 0.60), (0, 0.275, 0.94)], 0.015 * t, n)
        with k.use("black"):
            saddle(k, 0.275, 0.975, 0.085, 0.27)
            for s, x in (((1, -0.052), (-1, -0.062)) if k.lod == 0 else ((-1, -0.062),)):                                                 # chain case
                p = [[x, 0.02, 0.27], [x, 0.10, 0.17], [x, B + 0.04, R - 0.05], [x, B + 0.05, R + 0.03], [x, 0.10, 0.375]]
                k.face(p if s > 0 else p[::-1])
                if k.lod:
                    k.face(p)
        cranks(k, bb[1], bb[2], 0.06, (B, R))
        for s in (-1, 1):                                           # side panels
            p = [[s * 0.045, y, z] for y, z in (skirt if k.lod == 0 else [skirt[i] for i in (0, 2, 4, 6, 7)])]
            with k.use("panel"):
                leaf(k, p)
        if k.lod == 0:
            with k.use("frame"):                                    # edge of the panels: the mudguard
                with k.at(0, B, R):
                    hoop_band(k, [(-0.05, R + 0.035), (0, R + 0.05), (0.05, R + 0.035)], 9, -14, 125), hoop_band(k, [(0.05, R + 0.03), (-0.05, R + 0.03)], 9, -14, 125)
            with k.use("white"):                                    # number plate on the frame tube, stripe on the panels
                for s in (-1, 1):
                    q = [[s * 0.047, B - 0.16, R + 0.20], [s * 0.047, B + 0.20, R + 0.20], [s * 0.047, B + 0.18, R + 0.235], [s * 0.047, B - 0.14, R + 0.235]]
                    k.face(q if s > 0 else q[::-1])
                    q = [[s * 0.036, -0.265, 0.56], [s * 0.036, -0.235, 0.575], [s * 0.036, -0.29, 0.70], [s * 0.036, -0.32, 0.685]]
                    k.face(q if s > 0 else q[::-1])
            with k.use("black"):
                bar(k, (0.04, 0.14, 0.26), (0.12, 0.2, 0.02), 0.016)
        else:
            with k.use("frame"), k.at(0, B, R):
                hoop_band(k, [(-0.05, R + 0.045), (0.05, R + 0.045)], 6, -14, 125), hoop_band(k, [(0.05, R + 0.045), (-0.05, R + 0.045)], 6, -14, 125)
        with k.use("red"):
            k.box(0.07, 0.02, 0.04, 0, B + R + 0.05, 0.40, bottom=True)
        with k.at(0, -0.42, 0, yaw=-8), k.at(0, 0.42, 0):
            wheel(k, F, R)
            with k.use("frame"):
                for s in (-1, 1):
                    rod(k, [(s * 0.03, -0.385, 0.69), (s * 0.055, F + 0.03, R + 0.13), (s * 0.055, F, R)] if k.lod == 0 else [(s * 0.035, -0.385, 0.69), (s * 0.055, F, R)], 0.015 * t, 5)
                k.box(0.10, 0.05, 0.05, 0, -0.39, 0.675, bottom=True)
            with k.use("grey"), k.at(0, F, R):
                a = [(-0.028, R + 0.016), (0, R + 0.028), (0.028, R + 0.016)] if k.lod == 0 else [(-0.028, R + 0.02), (0.028, R + 0.02)]
                hoop_band(k, a, 7 if k.lod == 0 else 4, -25, 115), hoop_band(k, a[::-1], 7 if k.lod == 0 else 4, -25, 115)
            with k.use("silver"):
                rod(k, [head, (0, -0.30, 0.99)], 0.016 * t, n)
            with k.use("black"):
                handlebar(k, -0.33, 1.01, 0.30, 0.17, 0.05, 0.012)
                k.box(0.08, 0.05, 0.06, 0, -0.36, 0.99, bottom=True)
            top, low = [(-0.17, -0.69), (0.17, -0.69), (0.17, -0.42), (-0.17, -0.42)], [(-0.14, -0.63), (0.14, -0.63), (0.14, -0.43), (-0.14, -0.43)]
            with k.use("frame"):
                for (a, b), (c, d) in zip(top, top[1:] + top[:1]):
                    bar(k, (a, b, 0.965), (c, d, 0.965), 0.014 * t)
                leaf(k, [[-0.13, -0.688, 0.76], [0.13, -0.688, 0.76], [0.145, -0.697, 0.95], [-0.145, -0.697, 0.95]])
            with k.use("basket"):
                for i in range(4):
                    j = (i + 1) % 4
                    w = math.dist(top[i], top[j])
                    leaf(k, [[*low[i], 0.76], [*low[j], 0.76], [*top[j], 0.96], [*top[i], 0.96]], [[0, 0], [w, 0], [w, 0.21], [0, 0.21]])
                leaf(k, [[*q, 0.76] for q in low], [[0, 0], [0.28, 0], [0.28, 0.2], [0, 0.2]])
            with k.use("white"):
                if k.lod == 0:
                    disc(k, 0.026, 0, -0.66, 0.72, 8)


@prop("scooter", solid_level=2)
def scooter(k):
    """Electric hire scooter on its stand."""
    k.material("body", "#e3e5e2", rough=0.45, vary=0.04)
    k.material("dark", "#1f2224", rough=0.7)
    k.material("green", "#6fbf3a", rough=0.45)
    k.material("rubber", "#191919", rough=0.95)
    k.material("red", "#8e1b1b", rough=0.3)
    F, B, r = -0.50, 0.42, 0.115
    if k.lod == 2:
        with keep(k):
            with k.use("dark"):
                k.box(0.16, 0.62, 0.06, 0, 0.02, 0.13, bottom=True), k.box(0.05, 0.2, 0.2, 0, F), k.box(0.05, 0.2, 0.2, 0, B)
            with k.use("body"):
                bar(k, (0, F + 0.05, 0.2), (0, -0.33, 1.12), 0.06)
            with k.use("dark"), k.nocollide():
                bar(k, (-0.24, -0.32, 1.12), (0.24, -0.32, 1.12), 0.05)
        return
    n = 14 if k.lod == 0 else 9
    with keep(k):
        for y in (F, B):
            with k.at(0, y, r):
                with k.use("rubber"):
                    hoop_band(k, [(-0.025, r - 0.035), (-0.02, r - 0.004), (0.02, r - 0.004), (0.025, r - 0.035)], n)
                with k.use("dark"):
                    for s in (-1, 1):
                        with k.at(yaw=90 * s):
                            disc(k, r - 0.022, 0, 0, -0.022, 10)
        with k.use("dark"):
            body(k, 0.165, 0.56, [(0.02, 0.10), (0, 0.125), (0, 0.155)], r=0.03, y=0.0, bottom=True)
            bar(k, (0, -0.25, 0.14), (0, -0.40, 0.33), 0.07, 0.05), bar(k, (0, 0.27, 0.135), (0, B, 0.12), 0.09, 0.04)
            rod(k, [(-0.25, -0.30, 1.12), (0.25, -0.30, 1.12)], 0.013 if k.lod == 0 else 0.02, 6, True)
            k.box(0.09, 0.06, 0.05, 0, -0.32, 1.12, bottom=True)
            if k.lod == 0:
                for s in (-1, 1):
                    rod(k, [(s * 0.15, -0.30, 1.12), (s * 0.255, -0.30, 1.12)], 0.018, 7, True), bar(k, (s * 0.15, -0.34, 1.11), (s * 0.21, -0.35, 1.10), 0.01)
                bar(k, (0.06, -0.05, 0.12), (0.13, 0.0, 0.0), 0.012)
        with k.use("body"):
            rod(k, [(0, -0.43, 0.32), (0, -0.315, 1.12)], 0.027 if k.lod == 0 else 0.032, 8)
            bar(k, (0, -0.44, 0.36), (0, F - 0.005, 0.20), 0.075, 0.05, caps=True)
        with k.use("green"):
            rod(k, [(0, -0.418, 0.42), (0, -0.375, 0.72)], 0.031, 8)
            with k.at(0, F, r):
                hoop_band(k, [(-0.032, r + 0.012), (0.032, r + 0.012)], 6 if k.lod == 0 else 4, 5, 150), hoop_band(k, [(0.032, r + 0.012), (-0.032, r + 0.012)], 6 if k.lod == 0 else 4, 5, 150)
            with k.at(0, B, r):
                hoop_band(k, [(-0.032, r + 0.012), (0.032, r + 0.012)], 6 if k.lod == 0 else 4, 0, 130), hoop_band(k, [(0.032, r + 0.012), (-0.032, r + 0.012)], 6 if k.lod == 0 else 4, 0, 130)
        with k.use("red"):
            k.box(0.05, 0.015, 0.03, 0, B + r + 0.01, 0.2, bottom=True)



# ---- water --------------------------------------------------------------------------------------------------------------------------------

@prop("tap")
def tap(k):
    """Blue street pump ("kek kut"): smooth cast column with a flared foot and a domed head, long spout with a drooping mouth, thin lever behind."""
    k.material("blue", "#5b97ad", rough=0.55, vary=0.14)
    k.material("steel", "#9a9fa0", rough=0.4, metal=0.7)
    k.material("iron", "#33383b", rough=0.8, metal=0.4)
    with keep(k):
        n = (16, 12, 10)[k.lod]
        with k.use("blue"):
            if k.lod == 0:
                k.lathe([(0.15, 0), (0.145, 0.03), (0.122, 0.12), (0.106, 0.24), (0.095, 0.42), (0.092, 0.62), (0.095, 0.84), (0.103, 0.90), (0.106, 0.905), (0.106, 1.06), (0.1, 1.085), (0.086, 1.14), (0.062, 1.18), (0.03, 1.198), (0, 1.2)], n=n)
                rod(k, [(0, -0.07, 1.035), (0, -0.2, 1.025), (0, -0.295, 1.015)], [0.05, 0.038, 0.036], 10)
                k.sphere(0.047, 0, -0.31, 1.012, n=10)
                rod(k, [(0, -0.312, 1.0), (0, -0.316, 0.945)], [0.036, 0.029], 10, True)
            elif k.lod == 1:
                k.lathe([(0.15, 0), (0.108, 0.2), (0.093, 0.6), (0.106, 0.91), (0.1, 1.08), (0.06, 1.18), (0, 1.2)], n=n)
                rod(k, [(0, -0.07, 1.035), (0, -0.33, 1.015)], [0.05, 0.042], 6, True), rod(k, [(0, -0.312, 1.0), (0, -0.316, 0.945)], 0.034, 6, True)
            else:
                k.lathe([(0.14, 0), (0.095, 0.4), (0.1, 1.06), (0, 1.2)], n=n)
                bar(k, (0, -0.06, 1.03), (0, -0.35, 1.0), 0.085)
        if k.lod < 2:
            with k.use("steel"):
                rod(k, [(0, 0.08, 1.10), (0, 0.15, 1.125), (0, 0.26, 1.095)], [0.012, 0.01, 0.014] if k.lod == 0 else 0.016, 6, True)
        if k.lod == 0:
            with k.use("iron"):
                disc(k, 0.017, 0, -0.108, 0.96, 8)
            with k.use("iron"), k.nocollide():
                k.box(0.36, 0.36, 0.012, 0, -0.36)
                for i in range(7):
                    k.box(0.3, 0.018, 0.02, 0, -0.51 + 0.05 * i)


@prop("bubbler")
def bubbler(k):
    """Drinking fountain: slim cast column, round bowl, small bow of a tap."""
    k.material("iron", "#2b4238", rough=0.5, metal=0.2, vary=0.06)
    k.material("steel", "#a4a9ab", rough=0.3, metal=0.8)
    with keep(k):
        if k.lod == 2:
            with k.use("iron"):
                k.lathe([(0.14, 0), (0.065, 0.12), (0.06, 0.7), (0.19, 0.86), (0, 0.86)], n=14)
            return
        with k.use("iron"):
            k.lathe([(0.16, 0), (0.16, 0.04), (0.11, 0.08), (0.075, 0.14), (0.06, 0.2), (0.055, 0.62), (0.075, 0.65), (0.085, 0.70), (0.16, 0.78), (0.195, 0.86)] if k.lod == 0 else [(0.16, 0), (0.07, 0.14), (0.055, 0.64), (0.195, 0.86)], n=16)
        with k.use("steel"):
            k.lathe([(0.195, 0.86), (0.18, 0.865), (0.12, 0.815), (0, 0.80)] if k.lod == 0 else [(0.195, 0.86), (0, 0.82)], n=16)
            rod(k, [(0, 0.13, 0.82), (0, 0.13, 0.93), (0, 0.09, 0.96), (0, 0.04, 0.935)], 0.011 if k.lod == 0 else 0.017, 6, True)
            if k.lod == 0:
                k.cylinder(0.02, 0.03, 0.12, 0.05, 0.84, n=8)


@prop("hydrant")
def hydrant(k):
    """Red pillar hydrant: white band under the head, two hose connections that point down to the sides, bonnet with a nut."""
    k.material("red", "#7f3330", rough=0.55, vary=0.12)
    k.material("white", "#d6d2c8", rough=0.6, vary=0.12)
    if k.lod == 2:
        with keep(k):
            with k.use("red"):
                k.lathe([(0.075, 0), (0.07, 0.58)], n=12), k.lathe([(0.075, 0.65), (0.13, 0.72), (0.085, 0.80), (0, 0.9)], n=12)
            with k.use("white"):
                k.lathe([(0.071, 0.57), (0.073, 0.66)], n=12)
        return
    with keep(k):
        n = 12 if k.lod == 0 else 10
        with k.use("red"):
            if k.lod == 0:
                k.lathe([(0.105, 0), (0.105, 0.03), (0.08, 0.05), (0.071, 0.09), (0.07, 0.575)], n=n)
                k.lathe([(0.07, 0.645), (0.072, 0.67), (0.09, 0.70), (0.09, 0.765), (0.108, 0.775), (0.108, 0.795), (0.095, 0.805), (0.09, 0.835), (0.055, 0.86), (0.03, 0.865)], n=n)
                k.box(0.036, 0.036, 0.04, 0, 0, 0.862)
                rod(k, [(0, 0.05, 0.17), (0, 0.10, 0.17)], 0.028, 7, True)                                                               # drain
            else:
                k.lathe([(0.1, 0), (0.071, 0.07), (0.07, 0.575)], n=n), k.lathe([(0.07, 0.645), (0.09, 0.70), (0.1, 0.78), (0.085, 0.84), (0, 0.89)], n=n)
            for s in (-1, 1):
                a = np.array([s * 0.06, -0.02, 0.745])
                d = np.array([s * 0.80, -0.32, -0.50])
                rod(k, [a, a + d * 0.085], 0.042, 8 if k.lod == 0 else 6), rod(k, [a + d * 0.08, a + d * 0.125, a + d * 0.127], [0.055, 0.055, 0.0], 8 if k.lod == 0 else 6)
                if k.lod == 0:
                    rod(k, [a + d * 0.12, a + d * 0.145], 0.02, 5, True)
        with k.use("white"):
            k.lathe([(0.0715, 0.575), (0.0715, 0.645)], n=n)


# ---- machines -----------------------------------------------------------------------------------------------------------------------------

def solar(k, x, y, z0, z1, w, d, tilt, post, mat):
    """Solar panel on a stalk, tilted towards -y."""
    with keep(k):
        with k.use(post):
            bar(k, (x, y, z0), (x, y, z1), 0.045 if k.lod < 2 else 0.05)
        with k.at(x, y, z1, pitch=tilt):
            with k.use(mat):
                k.box(w, d, 0.02, 0, 0, 0.012)
            with k.use(post):
                k.mesh([[-w / 2, -d / 2, 0.012], [w / 2, -d / 2, 0.012], [w / 2, d / 2, 0.012], [-w / 2, d / 2, 0.012]], [[0, 2, 1], [0, 3, 2]])


@prop("meter")
def meter(k):
    """Parking ticket machine: dark blue column with a cream front plate and a white P, solar panel on a stalk."""
    k.material("blue", "#2f374f", rough=0.45, vary=0.05)
    k.material("plate", "#b9b29c", rough=0.45, vary=0.05)
    k.material("white", "#e4e5e0", rough=0.5)
    k.material("dark", "#16181b", rough=0.4)
    k.material("green", "#5f8f45", rough=0.6)
    k.material("steel", "#a6aaac", rough=0.4, metal=0.6)
    k.material("cells", "#1a2134", rough=0.25, pattern="paving", size=(0.1, 0.1), color2="#6d747c", line=0.006)
    k.material("screen", "#a9c3b0", rough=0.2, kind="light", lit=0.12)
    if k.lod == 2:
        with keep(k):
            with k.use("blue"):
                k.box(0.36, 0.28, 1.72)
            with k.use("plate"):
                panel(k, 0.28, 0.6, 0, 0.85, -0.146)
        with k.nocollide():
            solar(k, 0, 0.02, 1.72, 2.36, 0.52, 0.4, 25, "steel", "cells")
        return
    with keep(k):
        with k.use("blue"):
            body(k, 0.36, 0.28, [(0.01, 0.04), (0.0, 0.05), (0.0, 1.70), (0.015, 1.72)], r=0.02)
        with k.use("steel"):
            k.box(0.42, 0.34, 0.04)
        with k.use("plate"):
            panel(k, 0.28, 0.60, 0, 0.85, -0.146)
        with k.use("white"):                                        # P
            panel(k, 0.028, 0.15, -0.035, 1.51, -0.146), panel(k, 0.07, 0.026, 0.012, 1.634, -0.146), panel(k, 0.07, 0.026, 0.012, 1.575, -0.146), panel(k, 0.026, 0.045, 0.042, 1.595, -0.146)
            if k.lod == 0:
                panel(k, 0.1, 0.13, -0.075, 1.16, -0.1485)
        with k.use("dark"):
            panel(k, 0.24, 0.05, 0, 1.39, -0.1485) if k.lod == 0 else None
            panel(k, 0.2, 0.09, 0, 0.88, -0.1485)
        if k.lod == 0:
            with k.use("screen"):
                panel(k, 0.13, 0.075, 0.055, 1.27, -0.1485)
            with k.use("green"):
                panel(k, 0.09, 0.05, 0.075, 1.18, -0.1485), panel(k, 0.1, 0.09, -0.075, 1.03, -0.1485)
            with k.use("steel"):
                for i in range(3):
                    for j in range(3):
                        panel(k, 0.018, 0.018, 0.05 + 0.026 * i, 1.06 + 0.026 * j, -0.149)
                panel(k, 0.05, 0.035, -0.08, 0.985, -0.1485)
            with k.use("dark"):
                panel(k, 0.31, 0.004, 0, 0.8, -0.1425), panel(k, 0.004, 0.68, -0.155, 0.1, -0.1425)
    with k.nocollide():
        solar(k, 0, 0.02, 1.72, 2.36, 0.52, 0.4, 25, "steel", "cells")


@prop("bubi_sign")
def bubi_sign(k):
    """Pillar of a hire station with a solar panel above it."""
    k.material("green", "#8fb84a", rough=0.45, vary=0.05)
    k.material("pale", "#b0c680", rough=0.5)
    k.material("white", "#e6e8e2", rough=0.5)
    k.material("dark", "#1a1d1f", rough=0.35)
    k.material("steel", "#8f9496", rough=0.45, metal=0.6)
    k.material("cells", "#1a2134", rough=0.25, pattern="paving", size=(0.15, 0.15), color2="#6d747c", line=0.008)
    with keep(k):
        with k.use("green"):
            if k.lod == 0:
                body(k, 0.42, 0.16, [(0.0, 0.05), (0.0, 2.02), (0.02, 2.06)], r=0.05, seg=3)
            else:
                k.box(0.42, 0.16, 2.06)
        with k.nocollide():
            solar(k, 0, 0.03, 2.06, 2.78, 0.85, 0.55, 30, "steel", "cells")
        if k.lod == 2:
            return
        with k.use("steel"):
            k.box(0.5, 0.26, 0.05)
        for _ in k.ring(2, 0, 90):
            with k.use("pale"):
                panel(k, 0.32, 0.72, 0, 0.1, -0.0815)
            with k.use("white"):
                panel(k, 0.32, 0.36, 0, 1.0, -0.0815)
                if k.lod == 0:
                    panel(k, 0.24, 0.03, 0, 1.76, -0.0815), panel(k, 0.16, 0.03, -0.04, 1.70, -0.0815)
            if k.lod == 0:
                with k.use("dark"):
                    panel(k, 0.20, 0.13, 0, 1.46, -0.0815)
                    for i in range(4):
                        panel(k, 0.26 - 0.05 * (i % 2), 0.012, -0.02, 1.30 - 0.05 * i, -0.0835)
                with k.use("green"):
                    panel(k, 0.12, 0.09, 0.07, 1.03, -0.0835)


@prop("post_box")
def post_box(k):
    """Letter box of the Hungarian post: red sheet steel under a lid, white label, on a dark cast iron post."""
    k.material("red", "#8c3a31", rough=0.45, vary=0.07)
    k.material("iron", "#272c2b", rough=0.55, metal=0.25, vary=0.05)
    k.material("white", "#dcdad2", rough=0.5)
    k.material("dark", "#171717", rough=0.6)
    if k.lod == 2:
        with keep(k):
            with k.use("red"):
                k.box(0.44, 0.34, 0.6, 0, 0, 0.82)
            with k.use("iron"):
                k.box(0.11, 0.11, 0.82, top=False)
        return
    with keep(k):
        with k.use("red"):
            body(k, 0.42, 0.32, [(0.012, 0.82), (0, 0.832), (0, 1.36)], r=0.012, top=False, bottom=True)
            body(k, 0.47, 0.37, [(0.0, 1.345), (0.0, 1.375), (0.06, 1.43), (0.10, 1.44)], r=0.012, bottom=True)
        with k.use("iron"):
            if k.lod == 0:
                k.lathe([(0.17, 0), (0.17, 0.03), (0.12, 0.07), (0.1, 0.16), (0.075, 0.2), (0.06, 0.26), (0.05, 0.58), (0.065, 0.6), (0.065, 0.63), (0.05, 0.65), (0.06, 0.76), (0.13, 0.82)], n=12)
            else:
                k.lathe([(0.16, 0), (0.07, 0.2), (0.05, 0.6), (0.06, 0.76), (0.13, 0.82)], n=10)
        with k.use("dark"):
            panel(k, 0.27, 0.03, 0, 1.24, -0.1625)
        with k.use("white"):
            panel(k, 0.11, 0.13, -0.09, 1.05, -0.1625)
        if k.lod == 0:
            with k.use("red"):
                k.box(0.31, 0.03, 0.018, 0, -0.172, 1.275, bottom=True)                                                                 # flap over the slot
            with k.use("dark"):
                panel(k, 0.36, 0.004, 0, 0.99, -0.1625), panel(k, 0.004, 0.13, -0.18, 0.86, -0.1625), panel(k, 0.004, 0.13, 0.18, 0.86, -0.1625), panel(k, 0.02, 0.03, 0.13, 0.94, -0.1625)
                for i in range(5):
                    panel(k, 0.08, 0.006, -0.09, 1.07 + 0.02 * i, -0.1645)


@prop("ticket_machine", info={"edges": [[[-0.43, -0.34, 1.9], [0.43, -0.34, 1.9], "ledge"], [[-0.43, 0.34, 1.9], [0.43, 0.34, 1.9], "ledge"]]})
def ticket_machine(k):
    """Ticket machine of the transport company: dark grey foot and head, purple sides, pale front with a blue band for the screen and a purple one for the slots."""
    k.material("purple", "#543c5e", rough=0.45, vary=0.05)
    k.material("grey", "#4c5257", rough=0.55, vary=0.06)
    k.material("pale", "#c3c6c4", rough=0.45, vary=0.05)
    k.material("blue", "#3f678e", rough=0.4, vary=0.03)
    k.material("dark", "#15171a", rough=0.3)
    k.material("white", "#dcdcd6", rough=0.5)
    k.material("screen", "#a9b9d0", rough=0.12, kind="light", lit=0.2)
    k.material("head", "#5b3a78", rough=0.4, kind="light", lit=0.16)
    k.material("yellow", "#c3b272", rough=0.6)
    f = -0.3525
    if k.lod == 2:
        with keep(k):
            with k.use("grey"):
                k.box(0.86, 0.62, 0.4), k.box(0.92, 0.72, 0.1, 0, 0, 1.8)
            with k.use("purple"):
                k.box(0.9, 0.7, 1.45, 0, 0, 0.36, top=False)
            with k.use("pale"):
                panel(k, 0.84, 1.24, 0, 0.42, -0.356)
            with k.use("blue"):
                panel(k, 0.84, 0.36, 0, 0.94, -0.362)
        return
    with keep(k):
        with k.use("grey"):
            k.box(0.86, 0.62, 0.38, top=False)
            body(k, 0.92, 0.74, [(0, 1.80), (0, 1.885), (0.02, 1.9)], r=0.02, bottom=True)
        with k.use("purple"):
            k.box(0.9, 0.7, 1.44, 0, 0, 0.37, bottom=True, top=False)
        with k.use("pale"):
            panel(k, 0.86, 0.55, 0, 1.12, f), panel(k, 0.86, 0.36, 0, 0.40, f)
        with k.use("head"):
            panel(k, 0.86, 0.115, 0, 1.675, f)
        with k.use("blue"):
            panel(k, 0.86, 0.30, 0, 0.95, f)
        with k.use("dark"):
            panel(k, 0.40, 0.29, -0.19, 0.955, f - 0.003), panel(k, 0.26, 0.055, -0.13, 0.80, f - 0.003)
        with k.use("screen"):
            panel(k, 0.29, 0.21, -0.19, 0.985, f - 0.006)
        with k.use("yellow"):
            panel(k, 0.22, 0.19, -0.2, 1.38, f - 0.003)
        if k.lod == 0:
            with k.use("white"):
                for z, w in ((1.735, 0.30), (1.70, 0.34)):          # two lines of text on the head, beside a round sign
                    panel(k, w, 0.016, 0.03, z, f - 0.003)
                disc(k, 0.028, -0.2, f - 0.003, 1.73, 10)
                panel(k, 0.1, 0.11, 0.16, 1.10, f - 0.003), panel(k, 0.13, 0.02, 0.27, 0.82, f - 0.003)
                k.mesh([[0.12, f - 0.003, 1.10], [0.40, f - 0.003, 1.10], [0.40, f - 0.003, 1.20], [0.12, f - 0.003, 1.20]], [[0, 1, 2], [0, 2, 3]])
            with k.use("dark"):
                for i in range(7):
                    panel(k, 0.17 - 0.03 * (i % 3), 0.006, -0.21 + 0.01 * (i % 3), 1.40 + 0.022 * i, f - 0.006)
                panel(k, 0.06, 0.12, 0.30, 1.03, f - 0.005), panel(k, 0.07, 0.02, 0.30, 0.98, f - 0.005), panel(k, 0.05, 0.05, 0.13, 1.02, f - 0.005), panel(k, 0.12, 0.012, 0.22, 1.53, f - 0.003)
            with k.use("purple"):
                panel(k, 0.17, 0.05, 0.25, 1.40, f - 0.003), panel(k, 0.86, 0.02, 0, 0.77, f - 0.003), panel(k, 0.86, 0.02, 0, 0.87, f - 0.003)
            with k.use("grey"):
                k.box(0.06, 0.05, 0.13, 0.36, f - 0.01, 1.42, bottom=True)                                                              # loudspeaker
        with k.use("white"):                                        # sign on the sides
            for s in (-1, 1):
                q = [[s * 0.4535, s * -0.10, 1.05], [s * 0.4535, s * 0.10, 1.05], [s * 0.4535, s * 0.10, 1.45], [s * 0.4535, s * -0.10, 1.45]]
                k.face(q)
        with k.use("purple"):
            for s in (-1, 1):
                for j in range(4 if k.lod == 0 else 0):
                    k.face([[s * 0.456, s * -0.075, 1.09 + 0.085 * j], [s * 0.456, s * 0.075, 1.09 + 0.085 * j], [s * 0.456, s * 0.075, 1.15 + 0.085 * j], [s * 0.456, s * -0.075, 1.15 + 0.085 * j]])


@prop("vending")
def vending(k):
    """Drinks machine: dark housing, lit window with rows of bottles."""
    k.material("body", "#2a2f36", rough=0.45, vary=0.05)
    k.material("side", "#6b3230", rough=0.45, vary=0.05)
    k.material("window", "#c3cdd2", rough=0.1, kind="light", lit=0.13)
    k.material("dark", "#121417", rough=0.3)
    for i, c in enumerate(("#8b2a22", "#c17a1f", "#3b6d3a", "#29507f", "#d8d3c4")):
        k.material(f"drink{i}", c, rough=0.3, kind="light", lit=0.07)
    k.material("steel", "#9a9ea0", rough=0.4, metal=0.5)
    if k.lod == 2:
        with keep(k):
            with k.use("body"):
                k.box(1.0, 0.8, 1.85)
            with k.use("window"):
                panel(k, 0.62, 1.15, -0.12, 0.58, -0.408)
        return
    with keep(k):
        with k.use("body"):
            body(k, 1.0, 0.8, [(0.02, 0), (0.0, 0.05), (0, 1.83), (0.02, 1.85)], r=0.03)
        with k.use("window"):
            panel(k, 0.64, 1.18, -0.12, 0.56, -0.4025)
        rng = np.random.default_rng(4)
        for row_ in range(5):
            z = 0.6 + 0.225 * row_
            if k.lod == 0:
                for i in range(9):
                    with k.use(f"drink{(row_ * 2 + i // 3) % 5}"):
                        x = -0.40 + 0.07 * i
                        panel(k, 0.05, 0.12, x, z, -0.4055), panel(k, 0.022, 0.035, x, z + 0.12, -0.4055)
                with k.use("dark"):
                    panel(k, 0.64, 0.022, -0.12, z - 0.028, -0.4055)
            else:
                for i in range(3):
                    with k.use(f"drink{(row_ * 2 + i) % 5}"):
                        panel(k, 0.19, 0.14, -0.33 + 0.21 * i, z, -0.4055)
        with k.use("side"):
            panel(k, 0.22, 1.18, 0.35, 0.56, -0.4025), panel(k, 0.88, 0.09, 0, 1.75 - 0.005, -0.4025)
        with k.use("dark"):
            panel(k, 0.62, 0.2, -0.12, 0.25, -0.4025)
            if k.lod == 0:
                panel(k, 0.12, 0.08, 0.35, 1.52, -0.4055), panel(k, 0.12, 0.2, 0.35, 1.2, -0.4055), panel(k, 0.09, 0.06, 0.35, 0.68, -0.4055)
        if k.lod == 0:
            with k.use("steel"):
                for i in range(12):
                    panel(k, 0.022, 0.022, 0.32 + 0.03 * (i % 3), 1.22 + 0.04 * (i // 3), -0.408)


@prop("atm")
def atm(k):
    """Cash point: the front plate stands 9 cm out of the wall, whose face is at y = 0.05; the box behind it shows only where one stands free."""
    k.material("frame", "#34495e", rough=0.4, vary=0.04)
    k.material("steel", "#9ea2a4", rough=0.35, metal=0.6)
    k.material("dark", "#111315", rough=0.35)
    k.material("screen", "#8fb2d6", rough=0.1, kind="light", lit=0.25)
    k.material("sign", "#dfe5ea", rough=0.3, kind="light", lit=0.28)
    if k.lod == 2:
        with keep(k):
            with k.use("frame"):
                k.box(0.9, 0.4, 1.6, 0, 0.16, 0.45)
            with k.use("sign"):
                panel(k, 0.9, 0.2, 0, 1.85, -0.047)
        return
    with keep(k):
        with k.use("frame"):
            with k.at(0, 0.16):
                body(k, 0.9, 0.4, [(0, 0.45), (0, 2.03), (0.02, 2.05)], r=0.02, bottom=True)
            k.box(0.8, 0.28, 0.45, 0, 0.22)
        with k.use("sign"):
            panel(k, 0.82, 0.16, 0, 1.85, -0.0425)
        with k.use("steel"):
            panel(k, 0.62, 0.95, 0, 0.78, -0.0425)
            k.box(0.5, 0.14, 0.03, 0, -0.10, 1.02, bottom=True)
        with k.use("dark"):
            panel(k, 0.46, 0.36, -0.04, 1.26, -0.045)
            if k.lod == 0:
                panel(k, 0.3, 0.035, 0, 0.88, -0.045), panel(k, 0.07, 0.03, 0.25, 1.3, -0.045)
                for i in range(12):
                    x, y = -0.055 + 0.04 * (i % 3), -0.15 + 0.03 * (i // 3)
                    k.mesh([[x, y, 1.052], [x + 0.03, y, 1.052], [x + 0.03, y + 0.022, 1.052], [x, y + 0.022, 1.052]], [[0, 1, 2], [0, 2, 3]])
        with k.use("screen"):
            panel(k, 0.36, 0.27, -0.04, 1.31, -0.048)
        if k.lod == 0:
            with k.use("frame"):
                for x, w in ((-0.2, 0.22), (0.08, 0.26)):
                    panel(k, w, 0.05, x, 1.905, -0.045)
                k.box(0.7, 0.10, 0.03, 0, -0.08, 1.72, bottom=True)


# ---- cabinets and boxes -------------------------------------------------------------------------------------------------------------------

@prop("cabinet_grey", info={"edges": [[[-0.49, -0.18, 1.2], [0.49, -0.18, 1.2], "ledge"], [[-0.49, 0.18, 1.2], [0.49, 0.18, 1.2], "ledge"]]})
def cabinet_grey(k):
    """Electric cabinet of light grey plastic on a concrete foot: two doors with ribs, warning sign, remains of stickers, a scribble."""
    k.material("grey", "#a3a49b", rough=0.7, vary=0.12)
    k.material("foot", "#8f8b82", rough=1.0, vary=0.15)
    k.material("dark", "#3a3c3a", rough=0.8)
    k.material("yellow", "#c9a224", rough=0.6)
    k.material("paper", "#cfcac0", rough=0.8, vary=0.2)
    k.material("ink", "#34383f", rough=0.7)
    k.material("sticker", "#8c4a3c", rough=0.6, vary=0.2)
    if k.lod == 2:
        with keep(k), k.use("grey"):
            k.box(1.0, 0.36, 1.2)
        return
    with keep(k):
        with k.use("foot"):
            k.box(0.96, 0.32, 0.14)
        with k.use("grey"):
            k.box(0.98, 0.34, 1.02, 0, 0, 0.14, top=False)
            body(k, 1.02, 0.38, [(0.0, 1.14), (0.0, 1.17), (0.03, 1.2)], r=0.02, bottom=True)
            if k.lod == 0:
                for s in (-1, 1):
                    for i in range(5):                              # ribs of the doors
                        k.box(0.04, 0.012, 0.8, s * (0.09 + 0.08 * i), -0.175, 0.25, bottom=True)
        with k.use("dark"):
            panel(k, 0.01, 0.96, 0, 0.17, -0.1725)
            if k.lod == 0:
                k.box(0.025, 0.03, 0.12, 0.045, -0.185, 0.62, bottom=True)
                for i in range(4):
                    panel(k, 0.3, 0.008, 0.25, 1.075 + 0.014 * i, -0.1725)
        with k.use("paper"):
            panel(k, 0.14, 0.19, -0.27, 0.62, -0.1835), panel(k, 0.1, 0.14, 0.3, 0.78, -0.1835)
        if k.lod == 0:
            with k.use("yellow"):
                k.mesh([[0.17, -0.1835, 0.92], [0.27, -0.1835, 0.92], [0.22, -0.1835, 1.01]], [[0, 1, 2]])
            with k.use("sticker"):
                k.mesh([[-0.40, -0.1835, 0.44], [-0.29, -0.1835, 0.46], [-0.30, -0.1835, 0.54], [-0.41, -0.1835, 0.52]], [[0, 1, 2], [0, 2, 3]])
            with k.use("ink"):                                      # a tag with a marker, on the side and the front
                line = [(-0.18, 0.42), (-0.12, 0.55), (-0.08, 0.40), (-0.03, 0.56), (0.03, 0.43), (0.08, 0.55), (0.16, 0.5), (0.25, 0.53)]
                for (a, b), (c, d) in zip(line[:-1], line[1:]):
                    e = np.array([-(d - b), c - a]) / math.hypot(c - a, d - b) * 0.007
                    k.mesh([[a - e[0], -0.1835, b - e[1]], [c - e[0], -0.1835, d - e[1]], [c + e[0], -0.1835, d + e[1]], [a + e[0], -0.1835, b + e[1]]], [[0, 1, 2], [0, 2, 3]])


@prop("cabinet_low", info={"edges": [[[-0.28, -0.14, 0.8], [0.28, -0.14, 0.8], "ledge"], [[-0.28, 0.14, 0.8], [0.28, 0.14, 0.8], "ledge"]]})
def cabinet_low(k):
    """Yellow gas cabinet of sheet steel with louvres and a sloping lid."""
    k.material("yellow", "#a18b50", rough=0.55, vary=0.12)
    k.material("dark", "#3b3428", rough=0.8)
    k.material("foot", "#8f8b82", rough=1.0)
    k.material("white", "#dedbd0", rough=0.6)
    if k.lod == 2:
        with keep(k), k.use("yellow"):
            k.box(0.6, 0.3, 0.8)
        return
    with keep(k):
        with k.use("foot"):
            k.box(0.56, 0.26, 0.06)
        with k.use("yellow"):
            k.box(0.58, 0.28, 0.72, 0, 0, 0.06, top=False)
            body(k, 0.62, 0.32, [(0, 0.76), (0, 0.785), (0.015, 0.8)], r=0.01, bottom=True)
        with k.use("dark"):
            for z in ((0.13, 0.16, 0.19, 0.66, 0.69, 0.72) if k.lod == 0 else (0.15, 0.68)):
                panel(k, 0.4, 0.012 if k.lod == 0 else 0.05, 0, z, -0.1425)
            if k.lod == 0:
                panel(k, 0.03, 0.05, 0.22, 0.42, -0.1425), panel(k, 0.005, 0.68, -0.265, 0.08, -0.1425), panel(k, 0.005, 0.68, 0.265, 0.08, -0.1425)
        if k.lod == 0:
            with k.use("white"):
                panel(k, 0.13, 0.09, -0.08, 0.46, -0.1425)


@prop("transformer", info={"edges": ring_edges([(-1.29, -1.29, 2.4), (1.29, -1.29, 2.4), (1.29, 1.29, 2.4), (-1.29, 1.29, 2.4)], "ledge")})
def transformer(k):
    """Transformer house: washed concrete walls, flat concrete roof, steel doors with louvres."""
    k.material("wall", "#a39a8a", rough=1.0, vary=0.14)
    k.material("roof", "#8d8a83", rough=1.0, vary=0.16)
    k.material("door", "#5c6b62", rough=0.55, vary=0.08)
    k.material("louvre", "#4a5750", rough=0.6, pattern="corrugated", size=(0.06, 0.06))
    k.material("dark", "#24282a", rough=0.8)
    k.material("yellow", "#c9a224", rough=0.6)
    k.material("ink", "#4b5a78", rough=0.7)
    with keep(k):
        with k.use("wall"):
            k.box(2.5, 2.5, 2.26, top=False)
        with k.use("roof"):
            body(k, 2.62, 2.62, [(0.0, 2.24), (0.0, 2.38), (0.02, 2.4)], r=0.01 if k.lod == 0 else 0, bottom=True) if k.lod < 2 else k.box(2.62, 2.62, 0.16, 0, 0, 2.24)
        with k.use("door"):
            panel(k, 1.5, 2.02, 0, 0.08, -1.256)
        if k.lod == 2:
            return
        with k.use("dark"):
            panel(k, 0.012, 2.0, 0, 0.09, -1.262)
        for a in (0, 90, -90, 180):
            with k.at(yaw=a), k.use("louvre"):
                for x in ((-0.38, 0.38) if a == 0 else (0.0,)):
                    w, z, h, y = (0.5, 1.35, 0.5, -1.264) if a == 0 else (1.0, 1.55, 0.45, -1.256)
                    k.mesh([[x - w / 2, y, z], [x + w / 2, y, z], [x + w / 2, y, z + h], [x - w / 2, y, z + h]], [[0, 1, 2], [0, 2, 3]], [[z, 0], [z, w], [z + h, w], [z + h, 0]])
        if k.lod == 0:
            with k.use("roof"):
                k.box(2.56, 2.56, 0.12)
            with k.use("yellow"):
                k.mesh([[-0.45, -1.264, 1.0], [-0.25, -1.264, 1.0], [-0.35, -1.264, 1.175]], [[0, 1, 2]])
            with k.use("dark"):
                k.box(0.03, 0.05, 0.16, 0.06, -1.275, 0.95, bottom=True)
                for x in (-0.76, 0.76):
                    panel(k, 0.02, 2.06, x, 0.06, -1.259)
                panel(k, 1.54, 0.02, 0, 2.1, -1.259)
            with k.use("ink"):                                      # graffiti on one side, as nearly everywhere
                with k.at(yaw=90):
                    line = [(-0.9, 0.5), (-0.7, 1.15), (-0.5, 0.55), (-0.3, 1.2), (-0.1, 0.6), (0.1, 1.1), (0.3, 1.1), (0.15, 0.6), (0.5, 0.65), (0.7, 1.15), (0.95, 0.9)]
                    for (p, q), (r, s) in zip(line[:-1], line[1:]):
                        e = np.array([-(s - q), r - p]) / math.hypot(r - p, s - q) * 0.03
                        k.mesh([[p - e[0], -1.256, q - e[1]], [r - e[0], -1.256, s - e[1]], [r + e[0], -1.256, s + e[1]], [p + e[0], -1.256, q + e[1]]], [[0, 1, 2], [0, 2, 3]])


@prop("phone")
def phone(k):
    """Emergency and telephone pillar: slim dark grey body, bent magenta front with the number 112."""
    k.material("grey", "#3a4044", rough=0.5, vary=0.05)
    k.material("pink", "#93496f", rough=0.45, vary=0.05)
    k.material("white", "#e2e2de", rough=0.5)
    k.material("steel", "#8f9496", rough=0.4, metal=0.6)
    w, h = 0.44, 2.1
    # outline from the side: (y, z), the front is bent back in the middle
    front = [(-0.13, 0.0), (-0.13, 0.62), (-0.02, 0.88), (0.0, 1.5), (-0.10, 1.82), (-0.13, 1.86), (-0.13, h)]
    if k.lod == 2:
        with keep(k):
            with k.use("grey"):
                k.box(w, 0.26, h, 0, 0.0)
            with k.use("pink"):
                panel(k, w - 0.06, 1.2, 0, 0.62, -0.136)
        return
    with keep(k):
        with k.use("grey"):
            with k.at(yaw=90):
                k.plate(front + [(0.13, h), (0.13, 0.0)], w, -w / 2)
            k.box(0.56, 0.4, 0.03)
        with k.use("pink"):
            for (y0, z0), (y1, z1) in zip(front[1:4], front[2:5]):
                k.face([[-w / 2 + 0.03, y0 - 0.006, z0], [w / 2 - 0.03, y0 - 0.006, z0], [w / 2 - 0.03, y1 - 0.006, z1], [-w / 2 + 0.03, y1 - 0.006, z1]])
        with k.use("white"):
            for x in (-0.12, -0.035):                           # 112
                panel(k, 0.022, 0.15, x, 1.905, -0.134), panel(k, 0.025, 0.022, x - 0.02, 2.02, -0.134)
            for z, a, q in ((1.905, 0.085, 0.0), (1.969, 0.085, 0.0), (2.033, 0.085, 0.0), (1.92, 0.022, -0.0315), (1.985, 0.022, 0.0315)):
                panel(k, a, 0.022 if a > 0.03 else 0.056, 0.07 + q, z, -0.134)
        if k.lod == 0:
            with k.use("steel"):
                k.box(0.09, 0.03, 0.24, 0, -0.018, 1.08, bottom=True)
            with k.use("grey"):
                for i in range(5):
                    panel(k, 0.05, 0.007, 0, 1.24 + 0.014 * i, -0.0345)
                panel(k, 0.04, 0.04, 0, 1.12, -0.0345)


@prop("phone_box")
def phone_box(k):
    """Glass telephone box: dark red steel frame, pale roof slab."""
    k.material("frame", "#6f3336", rough=0.5, vary=0.08)
    k.material("roof", "#c9cac5", rough=0.6, vary=0.1)
    k.material("glass", "#8fa3a4", rough=0.06, kind="glass", pattern="lattice", size=(0.0015, 0.0015), line=0.00013)      # clear panes as in the shelters of stops (stops.py): a sixth of the pixels mirrors, one looks through the others
    k.material("set", "#3a4552", rough=0.5)
    k.material("dark", "#1a1c1e", rough=0.6)
    w, h = 0.92, 2.28
    with keep(k):
        with k.use("roof"):
            body(k, w + 0.1, w + 0.1, [(0, h - 0.18), (0, h - 0.02), (0.02, h)], r=0.03, bottom=True)
        with k.use("frame"):
            k.box(w, w, 0.06)
            for x in (-1, 1):
                for y in (-1, 1):
                    k.box(0.05, 0.05, h - 0.22, x * (w / 2 - 0.03), y * (w / 2 - 0.03), 0.06)
        if k.lod == 2:
            with k.use("roof"):
                k.box(w - 0.12, 0.02, 0.86, 0, w / 2 - 0.045, 1.13, bottom=True)
            with k.use("glass"):
                k.box(w - 0.08, w - 0.08, h - 0.30, 0, 0, 0.12)
            return
        with k.use("glass"):
            for a in (0, 90, 180, 270):
                with k.at(yaw=a):
                    k.box(w - 0.12, 0.01, 0.88, 0, w / 2 - 0.03, 1.12, bottom=True), k.box(w - 0.12, 0.01, 0.98, 0, w / 2 - 0.03, 0.12, bottom=True)
        with k.use("frame"):
            for a in (0, 90, 180, 270):
                with k.at(yaw=a):
                    k.box(w - 0.1, 0.03, 0.05, 0, w / 2 - 0.03, 1.08, bottom=True), k.box(w - 0.1, 0.03, 0.05, 0, w / 2 - 0.03, 0.06, bottom=True), k.box(w - 0.1, 0.03, 0.11, 0, w / 2 - 0.03, 2.0, bottom=True)
        with k.use("roof"):                                         # board that carries the telephone
            k.box(w - 0.12, 0.02, 0.86, 0, w / 2 - 0.045, 1.13, bottom=True)
        with k.use("set"):
            k.box(0.3, 0.14, 0.5, 0, w / 2 - 0.125, 1.15, bottom=True)
        with k.use("dark"):
            k.flat([(-w / 2 + 0.05, -w / 2 + 0.05), (w / 2 - 0.05, -w / 2 + 0.05), (w / 2 - 0.05, w / 2 - 0.05), (-w / 2 + 0.05, w / 2 - 0.05)], 0.065)
            if k.lod == 0:
                k.box(0.045, 0.05, 0.24, -0.18, w / 2 - 0.2, 1.3, bottom=True)
                for i in range(12):
                    panel(k, 0.022, 0.022, -0.02 + 0.036 * (i % 3), 1.36 + 0.036 * (i // 3), w / 2 - 0.203)


@prop("locker", info={"edges": [[[-1.28, -0.34, 2.14], [1.28, -0.34, 2.14], "ledge"], [[-1.28, 0.3, 2.14], [1.28, 0.3, 2.14], "ledge"]]})
def locker(k):
    """Parcel lockers: doors and sides in the colour of the firm with aluminium joints, dark foot, pale roof edge, a screen in one column."""
    k.material("door", "#ffffff", rough=0.45, tint=True, vary=0.05)
    k.material("joint", "#a3a7a8", rough=0.45, metal=0.3, vary=0.05)
    k.material("foot", "#3a4044", rough=0.6, vary=0.06)
    k.material("roof", "#a9adae", rough=0.5, metal=0.3, vary=0.08)
    k.material("dark", "#17191a", rough=0.5)
    k.material("pale", "#d4d6d2", rough=0.5)
    k.material("screen", "#a9c0d4", rough=0.12, kind="light", lit=0.2)
    f, z0, top = -0.29, 0.18, 2.06
    with keep(k):
        with k.use("foot"):
            k.box(2.48, 0.56, z0, top=False)
        with k.use("door"):                                         # the sides and the back
            for a, w, d in ((90, 0.58, 1.25), (-90, 0.58, 1.25), (180, 2.5, 0.29)):
                with k.at(yaw=a):
                    panel(k, w, top - z0, 0, z0, -d)
        with k.use("roof"):
            k.box(2.58, 0.66, 0.08, 0, -0.02, top, bottom=True)
        # doors: x of the middle and width of each column, heights as shares of the column
        columns = [(-1.0, 0.48, (3, 3, 2, 2, 4, 4)), (-0.51, 0.48, (2, 2, 1, 1, 2, 2, 4, 4)), (-0.06, 0.40, None), (0.39, 0.48, (1, 1, 1, 1, 2, 2, 3, 3, 4)), (0.87, 0.46, (4, 4, 2, 2, 3, 3)), (1.17, 0.12, (1, 1, 1, 1, 1, 1))]
        if k.lod == 2:
            with k.use("door"):
                panel(k, 2.5, top - z0, 0, z0, f)
            return
        with k.use("joint"):
            panel(k, 2.5, top - z0, 0, z0, f)
        for x, w, rows in columns:
            rows = rows or (3, 3, 0, 2, 2)                          # the column with the screen has a field without a door
            total, z = sum(rows) + (4 if 0 in rows else 0), z0 + 0.004
            for r in rows:
                h = (top - z0 - 0.008) * (r or 4) / total
                with k.use("door"):
                    if k.lod == 0:
                        k.box(w - 0.004, 0.008, h - 0.012, x, f - 0.004, z + 0.006, top=True, bottom=False)
                    else:
                        panel(k, w - 0.006, h - 0.014, x, z + 0.007, f - 0.004)
                if r == 0:
                    with k.use("dark"):
                        panel(k, 0.25, h * 0.78, x, z + h * 0.12, f - 0.0095)
                    with k.use("screen"):
                        panel(k, 0.17, 0.12, x, z + h * 0.62, f - 0.0125)
                    if k.lod == 0:
                        with k.use("pale"):
                            panel(k, 0.07, 0.09, x - 0.06, z + h * 0.24, f - 0.0125), panel(k, 0.06, 0.05, x + 0.06, z + h * 0.28, f - 0.0125)
                z += h
        if k.lod == 0:
            with k.use("pale"):                                     # a notice across two doors, without a name
                panel(k, 0.2, 0.36, 0.39, 1.42, f - 0.0095)
            with k.use("dark"):
                for i in range(6):
                    panel(k, 0.14 - 0.04 * (i % 2), 0.012, 0.38, 1.48 + 0.04 * i, f - 0.0125)


@prop("container_dome")
def container_dome(k):
    """Collection container for glass, plastic or paper: plastic box with a round head, ribs below, a round hole under a hood on both sides."""
    k.material("shell", "#ffffff", rough=0.55, tint=True, vary=0.08)
    k.material("dark", "#101112", rough=0.9)
    k.material("white", "#d9d9d2", rough=0.6, vary=0.1)
    k.material("black", "#2a2c2d", rough=0.8)
    w, d, h = 1.3, 1.24, 1.8
    n = {0: 5, 1: 3, 2: 1}[k.lod]
    a = np.linspace(0, math.pi / 2, n + 1)
    right = [(w / 2 - 0.02, 0.06), (w / 2, 1.34), *[(w / 2 - 0.3 + 0.3 * math.cos(t), h - 0.3 + 0.3 * math.sin(t)) for t in a]] if k.lod < 2 else [(w / 2, 0), (w / 2, h - 0.25), (w / 2 - 0.3, h)]
    shape = right + [(-x, z) for x, z in reversed(right)]
    with keep(k):
        with k.use("shell"):
            k.plate(shape, d, -d / 2)
        if k.lod == 2:
            return
        with k.use("black"):
            k.box(w - 0.14, d - 0.14, 0.06)
        for _ in k.ring(2, 0, 90):
            with k.use("shell"):
                if k.lod == 0:
                    for i in range(7):
                        k.box(0.09, 0.03, 0.72, -0.48 + 0.16 * i, -d / 2 - 0.01, 0.12, bottom=True)
                    hood = [(0.24 * math.cos(t), 1.42 + 0.24 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
                    for (x0, z0), (x1, z1) in zip(hood[:-1], hood[1:]):
                        p = [[x0, -d / 2 - 0.11, z0], [x1, -d / 2 - 0.11, z1], [x1, -d / 2, z1], [x0, -d / 2, z0]]
                        k.face(p), k.face(p[::-1])
            with k.use("dark"):
                disc(k, 0.15, 0, -d / 2 - 0.006, 1.42, 14)
                if k.lod:
                    for i in range(3):
                        panel(k, 0.05, 0.7, -0.4 + 0.4 * i, 0.12, -d / 2 - 0.006)
            with k.use("white"):
                panel(k, 0.5, 0.26, 0, 0.92, -d / 2 - 0.006)
            if k.lod == 0:
                with k.use("black"):
                    panel(k, 0.34, 0.05, 0.02, 1.09, -d / 2 - 0.009), panel(k, 0.12, 0.09, -0.14, 0.96, -d / 2 - 0.009), panel(k, 0.2, 0.02, 0.07, 1.02, -d / 2 - 0.009), panel(k, 0.2, 0.02, 0.07, 0.97, -d / 2 - 0.009)
        if k.lod == 0:
            with k.use("black"):
                rod(k, [(-0.12, 0, h), (-0.10, 0, h + 0.09), (0.10, 0, h + 0.09), (0.12, 0, h)], 0.015, 6)                                                   # eye for the crane


@prop("container_box", info={"edges": [[[-0.66, -0.55, 1.2], [0.66, -0.55, 1.2], "ledge"]]})
def container_box(k):
    """Rubbish container of 1,100 litres on four wheels."""
    k.material("grey", "#54595b", rough=0.6, vary=0.1)
    k.material("lid", "#474c4e", rough=0.6, vary=0.08)
    k.material("rubber", "#1a1a1a", rough=0.95)
    k.material("steel", "#8d9294", rough=0.5, metal=0.6)
    k.material("orange", "#b5622a", rough=0.6)
    lid = [(-0.56, 1.2), (-0.52, 1.28), (-0.30, 1.36), (0.05, 1.4), (0.40, 1.36), (0.54, 1.27), (0.56, 1.2)]
    with keep(k):
        with k.use("grey"):
            body(k, 1.36, 1.08, [(0.1, 0.19), (0.07, 0.24), (0.0, 1.14), (-0.03, 1.15), (-0.03, 1.2)] if k.lod == 0 else [(0.09, 0.19), (0.0, 1.2)], r=0.06 if k.lod == 0 else 0, seg=2, bottom=True)
        with k.use("lid"), k.at(yaw=90):
            k.plate([(y, z) for y, z in (lid if k.lod == 0 else lid[::2])], 1.36, -0.68)
        if k.lod == 2:
            return
        with k.use("rubber"):
            for x in (-0.5, 0.5):
                for y in (-0.36, 0.36):
                    with k.at(x, y, 0.1, yaw=20 * x):
                        hoop_band(k, [(-0.025, 0.07), (-0.025, 0.1), (0.025, 0.1), (0.025, 0.07)], 10 if k.lod == 0 else 6)
                        for s in (-1, 1):
                            with k.at(yaw=90 * s):
                                disc(k, 0.083, 0, 0, -0.024, 8)
        with k.use("steel"):
            for s in (-1, 1):
                k.box(0.1, 0.06, 0.06, s * 0.73, 0, 1.05, bottom=True)
                if k.lod == 0:
                    rod(k, [(s * 0.55, -0.56, 1.0), (s * 0.55, -0.62, 1.0), (s * 0.2, -0.62, 1.0), (s * 0.2, -0.56, 1.0)], 0.013, 6)
                    for y in (-0.36, 0.36):
                        k.box(0.09, 0.07, 0.09, s * 0.5, y, 0.13)
        if k.lod == 0:
            with k.use("orange"):
                panel(k, 0.3, 0.09, 0.0, 0.72, -0.531)
            with k.use("grey"):
                for x in (-0.4, 0, 0.4):
                    k.mesh([[x - 0.03, -0.484, 0.3], [x + 0.03, -0.484, 0.3], [x + 0.03, -0.552, 1.12], [x - 0.03, -0.552, 1.12]], [[0, 1, 2], [0, 2, 3]])


# ---- on posts -----------------------------------------------------------------------------------------------------------------------------

@prop("mirror")
def mirror(k):
    """Round traffic mirror with a red and white edge."""
    k.material("steel", "#8a8f91", rough=0.5, metal=0.6)
    k.material("mirror", "#c6d0d6", rough=0.04, metal=1.0, vary=0.0)
    k.material("red", "#8a322d", rough=0.45)
    k.material("white", "#dfdfda", rough=0.5)
    z, r = 2.55, 0.36
    with keep(k):
        with k.use("steel"):
            bar(k, (0, 0.1, 0), (0, 0.1, z + 0.1), 0.06) if k.lod else rod(k, [(0, 0.1, 0), (0, 0.1, z + 0.15)], 0.03, 8, True)
        n = {0: 16, 1: 12, 2: 8}[k.lod]
        a = np.linspace(0, 2 * math.pi, n + 1)
        p = lambda q, t, y: [q * math.cos(t), y, z + q * math.sin(t)]
        for i in range(n):
            with k.use("red" if i % 2 else "white"):
                k.face([p(r, a[i], -0.02), p(r + 0.08, a[i], -0.02), p(r + 0.08, a[i + 1], -0.02), p(r, a[i + 1], -0.02)])
        with k.use("mirror"):
            v = [p(0, 0, -0.07)] + [p(r, t, -0.02) for t in a[:-1]]
            nn = [[0, -1, 0]] + [[0.35 * math.cos(t), -0.94, 0.35 * math.sin(t)] for t in a[:-1]]
            k.mesh(v, [[0, i + 1, (i + 1) % n + 1] for i in range(n)], None, nn)
        with k.use("steel"):
            v = [p(0, 0, 0.09)] + [p(r + 0.08, t, -0.02) for t in a[:-1]]
            k.mesh(v, [[0, (i + 1) % n + 1, i + 1] for i in range(n)])
            if k.lod == 0:
                k.box(0.08, 0.1, 0.05, 0, 0.09, z - 0.025, bottom=True)


@prop("clock")
def clock(k):
    """Street clock: dark green cast iron post, box with four lit faces under arched gables, like the one on Oktogon."""
    k.material("iron", "#22392f", rough=0.5, metal=0.2, vary=0.05)
    k.material("face", "#e6e2d2", rough=0.4, kind="light", lit=0.4)
    k.material("black", "#141414", rough=0.6)
    z, w = 3.32, 0.62
    with keep(k):
        with k.use("iron"):
            if k.lod == 2:
                k.box(0.14, 0.14, 3.0), k.box(w, w, 0.7, 0, 0, 2.97, bottom=True)
            else:
                k.lathe([(0.22, 0), (0.22, 0.1), (0.17, 0.16), (0.14, 0.5), (0.16, 0.54), (0.16, 0.6), (0.085, 0.72), (0.065, 2.6), (0.1, 2.66), (0.1, 2.72), (0.06, 2.8), (0.12, 2.93), (0.2, 2.97)] if k.lod == 0 else [(0.22, 0), (0.15, 0.55), (0.08, 0.72), (0.065, 2.7), (0.2, 2.97)], n=14)
                body(k, w, w, [(0, 2.97), (0, 3.67)], r=0.03, top=False, bottom=True)
                body(k, w + 0.1, w + 0.1, [(0.05, 3.67), (0.0, 3.7), (0.0, 3.73), (0.12, 3.8), (0.3, 3.86)], r=0.03)
                if k.lod == 0:
                    k.lathe([(0.05, 3.84), (0.03, 3.88), (0.055, 3.93), (0.055, 3.97), (0.02, 4.02), (0.012, 4.07), (0, 4.08)], n=8)
                    arc = [(0.33 * math.cos(t) / math.cos(0.5), 3.70 + 0.30 * (math.sin(t) - math.sin(0.5))) for t in np.linspace(0.5, math.pi - 0.5, 9)]
                    for _ in k.ring(4, 0, 0):
                        k.plate(arc, 0.12, -w / 2 - 0.045)
                        k.beam((0.2, -0.2, 2.97), (0.05, -0.05, 2.74), 0.025, caps=False)
                    k.box(w + 0.06, w + 0.06, 0.05, 0, 0, 2.95, bottom=True)
        for _ in k.ring(4, 0, 0):
            with k.use("face"):
                if k.lod == 2:
                    panel(k, 0.5, 0.5, 0, z - 0.25, -w / 2 - 0.006)
                    continue
                disc(k, 0.27, 0, -w / 2 - 0.004, z, 24)
            with k.use("black"):
                if k.lod == 0:
                    for i in range(12):
                        t = math.radians(30 * i)
                        a, b, h = 0.20 if i % 3 else 0.18, 0.25, 0.006 if i % 3 else 0.011
                        c, s = math.sin(t), math.cos(t)
                        k.mesh([[c * a - s * h, -w / 2 - 0.007, z + s * a + c * h], [c * a + s * h, -w / 2 - 0.007, z + s * a - c * h], [c * b + s * h, -w / 2 - 0.007, z + s * b - c * h], [c * b - s * h, -w / 2 - 0.007, z + s * b + c * h]], [[0, 1, 2], [0, 2, 3]])
                for t, b, h in ((math.radians(305), 0.14, 0.012), (math.radians(60), 0.22, 0.008)):                                            # ten past ten
                    c, s = math.sin(t), math.cos(t)
                    h *= 1.0 if k.lod == 0 else 1.5
                    k.mesh([[-c * 0.03 - s * h, -w / 2 - 0.009, z - s * 0.03 + c * h], [-c * 0.03 + s * h, -w / 2 - 0.009, z - s * 0.03 - c * h], [c * b + s * h, -w / 2 - 0.009, z + s * b - c * h], [c * b - s * h, -w / 2 - 0.009, z + s * b + c * h]], [[0, 1, 2], [0, 2, 3]])


@prop("cycle_barrier", info={"edges": [[[-0.62, 0, 1.0], [0.62, 0, 1.0], "rail"]]})
def cycle_barrier(k):
    """Bent tube across a path, red and white."""
    k.material("red", "#84332f", rough=0.45, vary=0.05)
    k.material("white", "#dedfda", rough=0.45, vary=0.05)
    r, c, w, top = 0.024, 0.14, 0.726, 0.976
    if k.lod == 2:
        with keep(k):
            with k.use("red"):
                k.box(0.06, 0.06, 0.8, -w), k.box(0.06, 0.06, 0.8, w), k.box(0.5, 0.06, 0.06, 0, 0, 0.94, bottom=True)
            with k.use("white"):
                for s in (-1, 1):
                    k.box(0.5, 0.06, 0.06, s * 0.49, 0, 0.94, bottom=True), k.box(0.06, 0.06, 0.2, s * w, 0, 0.8)
        return
    n = 8 if k.lod == 0 else 6
    a = np.linspace(0, math.pi / 2, 5 if k.lod == 0 else 3)
    r = r if k.lod == 0 else 0.028
    with k.use("white"):
        for s in (-1, 1):
            rod(k, [(s * w, 0, 0.62), *[(s * (w - c + c * math.cos(t)), 0, top - c + c * math.sin(t)) for t in a], (s * 0.36, 0, top)], r, n)
            rod(k, [(s * w, 0, 0.0), (s * w, 0, 0.31)], r, n)
        rod(k, [(-0.24, 0, 0.5), (0.24, 0, 0.5)], r * 0.8, n)
    with k.use("red"):
        rod(k, [(-0.36, 0, top), (0.36, 0, top)], r, n)
        for s in (-1, 1):
            rod(k, [(s * w, 0, 0.31), (s * w, 0, 0.62)], r, n), rod(k, [(s * w, 0, 0.5), (s * 0.24, 0, 0.5)], r * 0.8, n)


@prop("charger")
def charger(k):
    """Charging post for electric cars with two sockets and a cable."""
    k.material("white", "#cfd2cf", rough=0.45, vary=0.05)
    k.material("green", "#4f8a4a", rough=0.5, vary=0.04)
    k.material("dark", "#1b1e20", rough=0.4)
    k.material("light", "#7fe08a", rough=0.3, kind="light", lit=0.35)
    k.material("screen", "#9fb6c4", rough=0.12, kind="light", lit=0.12)
    if k.lod == 2:
        with keep(k):
            with k.use("white"):
                k.box(0.4, 0.26, 1.6)
            with k.use("green"):
                panel(k, 0.4, 0.4, 0, 1.15, -0.137)
        return
    with keep(k):
        with k.use("dark"):
            k.box(0.44, 0.3, 0.05)
        with k.use("white"):
            body(k, 0.4, 0.26, [(0, 0.05), (0, 1.57), (0.02, 1.6)], r=0.05, seg=2)
        with k.use("green"):
            panel(k, 0.3, 0.38, 0, 1.17, -0.1325)
        with k.use("light"):
            panel(k, 0.3, 0.018, 0, 1.56 - 0.035, -0.1335)
        with k.use("dark"):
            for s in (-1, 1):
                disc(k, 0.045, s * 0.08, -0.1335, 0.98, 10)
        if k.lod == 0:
            with k.use("screen"):
                panel(k, 0.14, 0.09, 0, 1.38, -0.1355)
            with k.use("white"):
                panel(k, 0.16, 0.025, 0, 1.26, -0.1355), panel(k, 0.1, 0.025, -0.03, 1.21, -0.1355)
            with k.use("dark"), k.nocollide():
                k.box(0.07, 0.09, 0.07, 0.08, -0.16, 0.945, bottom=True)
                rod(k, [(0.08, -0.2, 0.96), (0.09, -0.25, 0.80), (0.12, -0.21, 0.35), (0.17, -0.17, 0.12), (0.24, -0.09, 0.06), (0.245, 0.03, 0.35), (0.215, 0.02, 0.8)], 0.013, 6, True)


@prop("toilet", info={"edges": [[[-1.2, -1.6, 2.7], [-1.2, 1.6, 2.7], "ledge"], [[1.2, -1.6, 2.7], [1.2, 1.6, 2.7], "ledge"]]})
def toilet(k):
    """Automatic toilet: rounded cabin of ribbed grey green panels with a sliding door."""
    k.material("wall", "#6f7d74", rough=0.6, pattern="corrugated", size=(0.12, 0.12), vary=0.06)
    k.material("trim", "#424c47", rough=0.55, vary=0.05)
    k.material("door", "#8f9793", rough=0.4, metal=0.4)
    k.material("dark", "#16191a", rough=0.6)
    k.material("sign", "#d5dde2", rough=0.4, kind="light", lit=0.3)
    k.material("green", "#5fd070", rough=0.4, kind="light", lit=0.4)
    r, seg = (0.5, 4) if k.lod == 0 else (0.5, 2)
    with keep(k):
        if k.lod == 2:
            with k.use("wall"):
                k.box(2.36, 3.96, 2.45)
            with k.use("trim"):
                k.box(2.44, 4.04, 0.25, 0, 0, 2.45, bottom=True)
            with k.use("door"):
                panel(k, 0.95, 2.05, 0.1, 0.1, -1.988)
            return
        with k.use("trim"):
            body(k, 2.4, 4.0, [(0, 0), (0, 0.12)], r=r, seg=seg, top=False), body(k, 2.44, 4.04, [(0.0, 2.42), (0.0, 2.62), (0.05, 2.7)], r=r, seg=seg, bottom=True)
        with k.use("wall"):
            body(k, 2.36, 3.96, [(0, 0.12), (0, 2.42)], r=r, seg=seg, top=False)
        with k.use("door"):
            k.box(0.96, 0.05, 2.05, 0.1, -1.99, 0.12)
        with k.use("sign"):
            panel(k, 0.8, 0.13, 0, 2.46, -2.0265)
        if k.lod == 0:
            with k.use("dark"):
                panel(k, 0.012, 2.0, -0.33, 0.14, -2.0175), k.box(0.2, 0.06, 0.5, -0.55, -1.98, 1.0, bottom=True), panel(k, 0.96, 0.03, 0.1, 0.12, -2.0175)
                for x, w in ((-0.2, 0.18), (0.08, 0.26)):
                    panel(k, w, 0.045, x, 2.5, -2.0295)
            with k.use("green"):
                panel(k, 0.03, 0.03, -0.55, 1.42, -2.0125)


@prop("skip", info={"edges": [[[-1.55, -0.85, 1.3], [1.55, -0.85, 1.3], "rail"], [[-1.55, 0.85, 1.3], [1.55, 0.85, 1.3], "rail"]]})
def skip(k):
    """Builder's skip: sloping ends, ribs, half full of rubble."""
    k.material("steel", "#6b573f", rough=0.85, vary=0.22)
    k.material("rust", "#5a3a26", rough=0.95, vary=0.25)
    k.material("rubble", "#8d857a", rough=1.0, vary=0.3)
    k.material("brick", "#8d5340", rough=1.0, vary=0.2)
    side = [(-1.05, 0.08), (1.05, 0.08), (1.7, 1.3), (-1.7, 1.3)]
    with keep(k):
        if k.lod == 2:
            with k.use("steel"):
                for y, f in ((-0.85, 1), (0.85, -1)):
                    k.face([[x, y, z] for x, z in side][::f])
                k.face([[1.05, -0.85, 0.08], [1.05, 0.85, 0.08], [1.7, 0.85, 1.3], [1.7, -0.85, 1.3]]), k.face([[-1.05, 0.85, 0.08], [-1.05, -0.85, 0.08], [-1.7, -0.85, 1.3], [-1.7, 0.85, 1.3]])
            with k.use("rubble"):
                k.flat([(-1.5, -0.83), (1.5, -0.83), (1.5, 0.83), (-1.5, 0.83)], 1.1)
            return
        inner = [(-1.0, 0.13), (1.0, 0.13), (1.64, 1.3), (-1.64, 1.3)]
        with k.use("steel"):
            for y, f in ((-0.85, 1), (0.85, -1)):
                k.face([[x, y, z] for x, z in side][::f])
            k.face([[1.05, -0.85, 0.08], [1.05, 0.85, 0.08], [1.7, 0.85, 1.3], [1.7, -0.85, 1.3]]), k.face([[-1.05, 0.85, 0.08], [-1.05, -0.85, 0.08], [-1.7, -0.85, 1.3], [-1.7, 0.85, 1.3]])
        with k.use("rust"):
            for y, f in ((-0.81, -1), (0.81, 1)):
                k.face([[x, y, z] for x, z in inner][::f])
            k.face([[1.0, 0.81, 0.13], [1.0, -0.81, 0.13], [1.64, -0.81, 1.3], [1.64, 0.81, 1.3]]), k.face([[-1.0, -0.81, 0.13], [-1.0, 0.81, 0.13], [-1.64, 0.81, 1.3], [-1.64, -0.81, 1.3]])
        with k.use("steel"):
            for s in (-1, 1):                                       # rim and ribs
                k.box(3.46, 0.08, 0.07, 0, s * 0.85, 1.24, bottom=True), k.box(0.08, 1.7, 0.07, s * 1.69, 0, 1.24, bottom=True)
                for x in ((-0.9, -0.3, 0.3, 0.9) if k.lod == 0 else (-0.6, 0.6)):
                    k.box(0.07, 0.05, 1.16, x, s * 0.875, 0.08)
                for x in (-0.75, 0.75):                             # pins for the chains
                    if k.lod == 0:
                        rod(k, [(x * 1.6, s * 0.86, 0.95), (x * 1.6, s * 0.98, 0.95)], 0.035, 8, True)
        rng = np.random.default_rng(8)
        nx, ny = (12, 7) if k.lod == 0 else (5, 3)
        x, y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-0.82, 0.82, ny))
        heap = 0.72 + 0.34 * np.exp(-((x + 0.15) ** 2 * 2.2 + (y * 1.1) ** 2)) + (rng.normal(0, 0.055, x.shape) if k.lod == 0 else 0)
        wide = 1.05 + 0.65 * (heap - 0.08) / 1.22
        v = np.column_stack([(x * wide).ravel(), y.ravel(), heap.ravel()])
        f = [t for j in range(ny - 1) for i in range(nx - 1) for q in (j * nx + i,) for t in ((q, q + 1, q + nx + 1), (q, q + nx + 1, q + nx))]
        with k.use("rubble"):
            k.mesh(v, f)
        if k.lod == 0:
            for i in range(16):
                with k.use(("brick", "rubble", "brick")[i % 3]), k.nocollide():
                    px, py = rng.uniform(-1.1, 0.9), rng.uniform(-0.6, 0.6)
                    pz = 0.72 + 0.34 * math.exp(-((px / 1.35 + 0.15) ** 2 * 2.2 + (py * 1.1) ** 2))
                    with k.at(px, py, pz, yaw=rng.uniform(0, 360), pitch=rng.uniform(-35, 35), roll=rng.uniform(-25, 25)):
                        k.box(rng.uniform(0.15, 0.4), rng.uniform(0.1, 0.22), rng.uniform(0.07, 0.14), z=-0.04, bottom=True)


if __name__ == "__main__":
    main(KINDS, sys.argv[1:])
