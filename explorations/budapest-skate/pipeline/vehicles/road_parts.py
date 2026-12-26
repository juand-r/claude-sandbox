"""Parts that all buses share: materials, wheels, seats, people, handrails, pods on the roof, bellows, mirrors.   Frame: front of the body at y = 0 looking to -y, z = 0 the road."""
import math
import sys
from pathlib import Path

import numpy as np
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit.kit as kitkit  # noqa: E402

GLASS_SHARE = 0.6                                                  # share of the points of a pane that are glass; the others are holes through which one sees the inside


# The light of the sky falls through windows: glass is left out of the scene that casts shadows when the light is baked.  Otherwise every room behind glass would be black by day.
_bake = kitkit.bake


def bake_through_glass(v, n, f, m, palette, lights, rays, threads=2, first=0):
    clear = np.array([q["kind"] == 2 or q["name"].startswith("glass") for q in palette])[m]
    return _bake(v, n, f[~clear], m[~clear], palette, lights, rays, threads, first)


kitkit.bake = bake_through_glass


def glass(k, name, color="#0e1417", share=GLASS_SHARE, rough=0.04):
    """A pane one can see through. The picture has no transparent surfaces, but the lattice pattern leaves holes; with cells of 2 mm it always is in its "seen from afar" state,
    where a share of the points is left out by chance and the temporal filter makes an even veil of them."""
    k.material(name, color, rough=rough, kind="glass", pattern="lattice", size=(0.002, 0.002), line=0.001 * share, vary=0)


def number(words, x, z, h=0.074, widest=0.42, back=False):
    """Outline of the letters of a number plate, their middle at x, their foot at z. back: read by somebody who stands behind the bus, so the letters run towards -x."""
    from vehicles.rail_common import letters
    p, w = letters(words, h)
    if w > widest:
        p, w = affinity.scale(p, widest / w, 1, origin=(0, 0)), widest
    return affinity.translate(affinity.scale(p, -1, 1, origin=(0, 0)), x + w / 2, z) if back else affinity.translate(p, x - w / 2, z)


def materials(k, paint="#2271b3", upper=None, roof=None, skirt=None, door="#101214", seat="#33406e", pole="#e0a800", plate="#e9e9e4"):
    """Every body defines the same list, so that all levels agree."""
    k.material("paint", paint, rough=0.24, vary=0.015)
    k.material("upper", upper or paint, rough=0.24, vary=0.015)
    k.material("roof", roof or paint, rough=0.4, vary=0.05)
    k.material("skirt", skirt or paint, rough=0.35, vary=0.05)
    k.material("black", "#0d0f10", rough=0.12, vary=0.0)                                                                    # printed edge of the panes
    k.material("rubber", "#17181a", rough=0.75, vary=0.03)
    k.material("seam", "#0b1016", rough=0.8, vary=0.0)
    k.material("doorframe", door, rough=0.35, vary=0.0)
    glass(k, "glass")
    glass(k, "glass_front", share=0.26)
    k.material("glassfar", "#1e1c18", rough=0.08, kind="light", lit=0.7, vary=0.0)                                            # windows of the coarse levels: dark by day, lit at night
    k.material("display", "#070707", rough=0.15, vary=0.0)
    k.material("silver", "#b9bdc1", rough=0.35, metal=0.6, vary=0.02)
    k.material("grey", "#6d7276", rough=0.6, vary=0.03)
    k.material("under", "#0c0d0e", rough=0.95, vary=0.0)
    k.material("tyre", "#151617", rough=0.9, vary=0.04)
    k.material("rim", "#a9adb0", rough=0.45, metal=0.3, vary=0.06)
    k.material("lamp", "#eef2f6", rough=0.1, kind="light", lit=2.6, vary=0.0)
    k.material("lamphouse", "#8f989f", rough=0.12, metal=0.5, vary=0.0)
    k.material("reflex", "#7d120e", rough=0.3, vary=0.0)                                # reflectors and the third brake lamp: they do not shine with the tail lamps
    k.material("tail", "#b3121a", rough=0.15, kind="light", lit=1.1, vary=0.0)
    k.material("amber", "#e07a10", rough=0.2, vary=0.0)
    k.material("plate", plate, rough=0.5, vary=0.0)
    k.material("white", "#e6e8e8", rough=0.4, vary=0.0)
    k.material("yellow", "#e8b600", rough=0.5, vary=0.0)
    k.material("sign", "#1b56a8", rough=0.4, vary=0.0)
    k.material("floor", "#4a4e54", rough=0.7, vary=0.05)
    k.material("lining", "#bcc4ce", rough=0.6, vary=0.02)
    k.material("ceiling", "#cdd5df", rough=0.6, vary=0.02)
    k.material("strip", "#eef4ff", rough=0.3, kind="light", lit=2.0, vary=0.0)
    k.material("seat", seat, rough=0.9, vary=0.1)
    k.material("pole", pole, rough=0.35, vary=0.0)
    k.material("skin", "#c49a80", rough=0.7, vary=0.0)
    k.material("hair", "#2c211a", rough=0.9, vary=0.0)
    k.material("cloth1", "#2b3140", rough=0.95, vary=0.05)
    k.material("cloth2", "#7a4038", rough=0.95, vary=0.05)
    k.material("cloth3", "#56616b", rough=0.95, vary=0.05)


# ---- fewer bytes ----
# Flat colours need no texture coordinates; faces are split only where the light really changes.
PLAIN = {"under", "tyre", "rim", "floor", "lining", "ceiling", "strip", "pole", "skin", "hair", "cloth1", "cloth2", "cloth3", "seam", "rubber", "grey", "silver", "lamphouse", "lamp", "tail", "amber", "plate", "sign",
         "yellow", "display", "glass", "glass_front", "glassfar", "black", "doorframe"}
_pack = kitkit.pack


def pack_plain(model, palette, unit, light):
    v, n, uv, aux, f, m, s = model
    plain = np.array([q["name"] in PLAIN and q["pattern"] in (0, kitkit.PATTERNS.index("lattice")) for q in palette])
    off = np.zeros(len(v), bool)
    off[f[plain[m]].reshape(-1)] = True
    glassy = np.array([q["pattern"] != 0 for q in palette])          # the veil of a pane needs coordinates that change, but not finely
    see = np.zeros(len(v), bool)
    see[f[glassy[m]].reshape(-1)] = True
    uv = np.where((off & ~see)[:, None], 0.0, uv)
    return _pack((v, n, uv, aux, f, m, s), palette, unit, light)


kitkit.pack = pack_plain
kitkit.REFINE = [(2.4, 30.0, 0.2, 2), None, None]


# ---- wheels ----
def wheel(k, x, y, r=0.478, w=0.28, rear=False, n=16, fine=True):
    """A wheel whose outer face lies at x. The hub of a front wheel stands out, that of a rear wheel lies deep in the rim."""
    s = 1 if x > 0 else -1
    q, n = r / 0.478, (n if k.lod == 0 else 9)
    with k.at(x, y, r, roll=-90 * s):
        with k.use("tyre"):
            k.lathe([(0.45 * q, -w), (r, -w + 0.04), (r, -0.05), (0.45 * q, -0.004), (0.298 * q, 0)][2 if k.lod else 0:], n, crease=60)
        with k.use("rim"):
            if k.lod:
                k.lathe([(0.298 * q, 0), (0.12 * q, -0.04), (0, -0.04)], n)
            elif rear:
                k.lathe([(0.298 * q, 0), (0.285 * q, -0.02), (0.26 * q, -0.13), (0.15 * q, -0.15), (0.12 * q, -0.03), (0, -0.02)], n)
            else:
                k.lathe([(0.298 * q, 0), (0.285 * q, -0.045), (0.21 * q, 0.0), (0.14 * q, 0.02), (0.115 * q, 0.055), (0, 0.06)], n)
        if k.lod == 0 and fine:                                      # holes of the rim
            z = -0.132 if rear else -0.018
            with k.use("under"):
                for a in np.linspace(0, 2 * math.pi, 10, endpoint=False):
                    c, u = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
                    p = [c * 0.215 * q - u * 0.022, c * 0.262 * q - u * 0.026, c * 0.262 * q + u * 0.026, c * 0.215 * q + u * 0.022]
                    lift = (0.005, 0.005) if rear else (0.012, -0.012)
                    k.face([(*p[0], z + lift[0]), (*p[1], z + lift[1]), (*p[2], z + lift[1]), (*p[3], z + lift[0])])


def arch(k, x, y, r, deep, ra, z0, n=9):
    """The dark inside of a wheel arch: a half pipe with a wall at its end, seen from outside."""
    s = 1 if x > 0 else -1
    a0 = math.asin(max(-1, min(1, (z0 - r) / ra)))
    a = np.linspace(a0, math.pi - a0, n if k.lod == 0 else 4)
    pts = np.column_stack([y + ra * np.cos(a), r + ra * np.sin(a)])
    with k.use("under"):
        for (y0, z0_), (y1, z1) in zip(pts[:-1], pts[1:]):
            q = [(x, y0, z0_), (x - s * deep, y0, z0_), (x - s * deep, y1, z1), (x, y1, z1)]
            k.face(q[::-1] if s > 0 else q)
        wall = [(x - s * deep, yy, zz) for yy, zz in pts]
        k.face(wall if s > 0 else wall[::-1])


# ---- inside ----
def slab(k, outline, x0, x1):
    """A shape drawn in (y, z), counter-clockwise seen from +x, as wide as from x0 to x1, with its two ends. No underside where z falls to the lowest value."""
    p = np.asarray(outline, float)
    low = p[:, 1].min()
    for a, b in zip(p, np.roll(p, -1, 0)):
        if a[1] == low and b[1] == low:
            continue
        k.face([(x1, *a), (x0, *a), (x0, *b), (x1, *b)][::-1])
    k.face([(x1, *q) for q in p])
    k.face([(x0, *q) for q in p[::-1]])


def seat(k, x, y, z, back=False, wide=0.86):
    """Double seat that looks forward (-y), or backward. z: floor under it."""
    with k.at(x, y, z, yaw=180 if back else 0), k.use("seat"):
        slab(k, [(-0.24, 0.36), (0.18, 0.34), (0.2, 0.44), (-0.24, 0.47)], -wide / 2, wide / 2)
        for sx in (-1, 1):
            c = sx * wide / 4
            slab(k, [(0.14, 0.44), (0.2, 0.44), (0.3, 1.02), (0.25, 1.03)], c - wide / 4 + 0.02, c + wide / 4 - 0.02)


def person(k, x, y, z, yaw=0, sits=False, cloth="cloth1", legs="cloth1", h=1.7, hair="hair", arm=None):
    """A passenger seen through a window: torso, head, legs. Looks towards -y before it is turned by yaw. arm: a point (in its own frame) that a hand holds."""
    q = h / 1.7
    with k.at(x, y, z + (0.42 if sits else 0), yaw=yaw), k.nocollide():
        hip = 0.0 if sits else 0.82 * q
        with k.use(legs):
            if sits:
                k.box(0.34, 0.5, 0.15, 0, -0.18, 0.02)
                k.box(0.3, 0.13, 0.46, 0, -0.4, -0.42)
            else:
                k.box(0.3, 0.2, 0.84 * q)
        with k.use(cloth), k.at(0, 0, hip, scale=(1, 0.62, 1)):
            k.lathe([(0.19, 0), (0.22, 0.44 * q), (0.17, 0.55 * q), (0.05, 0.62 * q)], 7, crease=70)
        with k.use("skin"), k.at(0, -0.012, hip + 0.7 * q, scale=(0.9, 1.05, 1.2)):
            k.lathe([(0.05, -0.095), (0.098, -0.01), (0.09, 0.05)], 7, crease=80)
        with k.use(hair), k.at(0, 0.014, hip + 0.7 * q, scale=(0.98, 1.1, 1.24)):
            k.lathe([(0.1, 0.0), (0.085, 0.062), (0, 0.095)], 7, crease=80)
        if arm:
            with k.use(cloth):
                k.tube([(0.2 * (1 if arm[0] > 0 else -1), 0, hip + 0.5 * q), arm], [0.055, 0.04], 5)


def rail(k, path, r=0.017, mat="pole"):
    with k.use(mat), k.nocollide():
        k.tube(path, r, 5, caps=False)


# ---- things on the roof ----
def rounded(x0, x1, y0, y1, r, n=3):
    """Rectangle with round corners, counter-clockwise."""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        out += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return np.array(out)


def loft(k, rings, cap=True, crease=50):
    """Skin over outlines with equally many corners, [(z, points or 3D points), ...] from bottom to top, shaded smoothly where the faces meet at less than `crease` degrees."""
    R = [np.column_stack([p, np.full(len(p), z)]) if np.shape(p)[1] == 2 else np.asarray(p, float) for z, p in rings]
    n = len(R[0])
    P = np.array(R)
    q = lambda i, j: P[i][j % n]
    N = np.zeros((len(R) - 1, n, 3))
    for i in range(len(R) - 1):
        for j in range(n):
            v = np.cross(q(i, j + 1) - q(i + 1, j), q(i + 1, j + 1) - q(i, j))
            N[i, j] = v / max(np.linalg.norm(v), 1e-9)
    c = math.cos(math.radians(crease))
    V, F, NN = [], [], []
    for i in range(len(R) - 1):
        for j in range(n):
            me = N[i, j]
            if not me.any():
                continue
            o = len(V)
            for (a, b) in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                s = np.zeros(3)
                for ii in (a - 1, a):
                    for jj in (b - 1, b):
                        if 0 <= ii < len(R) - 1 and N[ii, jj % n] @ me > c:
                            s = s + N[ii, jj % n]
                V.append(q(a, b)); NN.append(s / np.linalg.norm(s))
            F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    k.mesh(V, F, None, NN)
    if cap:
        top = P[-1]
        k.face([tuple(v) for v in top])


def pod(k, mat, x0, x1, y0, y1, z, h, r=0.18, inset=0.1, front=None, back=None, n=3):
    """A cover on the roof with round corners and rounded upper edges. front, back: how far the top edge lies behind the foot there."""
    if k.lod == 2:
        with k.use(mat):
            k.box(x1 - x0 - inset, y1 - y0 - inset, h, (x0 + x1) / 2, (y0 + y1) / 2, z)
        return
    f, b = front if front is not None else inset, back if back is not None else inset
    n = n if k.lod == 0 else 1
    ring = lambda u: rounded(x0 + inset * u, x1 - inset * u, y0 + f * u, y1 - b * u, r, n)
    rows = [(z, ring(0)), (z + h * 0.62, ring(0.28)), (z + h * 0.9, ring(0.62)), (z + h, ring(1))] if k.lod == 0 else [(z, ring(0)), (z + h * 0.7, ring(0.35)), (z + h, ring(1))]
    with k.use(mat):
        loft(k, rows)


def bellows(k, y0, y1, w, z0, z1, folds, mat="grey", pivot=None):
    """Half of the bellows of an articulated bus, from y0 to y1. pivot: y of the joint; the half that has it carries a drum round the joint, which closes the wedge that opens in a curve."""
    if k.lod == 2:
        with k.use(mat):
            k.box(2 * w - 0.1, abs(y1 - y0), z1 - z0, 0, (y0 + y1) / 2, z0)
        return
    n = folds if k.lod == 0 else 2
    y = np.linspace(y0, y1, 2 * n + 1)
    deep = 0.055 if k.lod == 0 else 0.02
    rows = []
    for i, yy in enumerate(y):
        d = deep if i % 2 == 0 else 0
        ww, top, c = w - d, z1 - d, 0.16
        rows.append([(ww, yy, z0), (ww, yy, top - c), (ww - c, yy, top), (-ww + c, yy, top), (-ww, yy, top - c), (-ww, yy, z0)])
    with k.use(mat):
        for a, b in zip(rows[:-1], rows[1:]):
            for i in range(5):
                k.face([a[i], b[i], b[i + 1], a[i + 1]])
        if pivot is not None:
            k.lathe([(w - 0.06, z0 + 0.02), (w - 0.06, z1 - 0.2), (w - 0.2, z1 - 0.07), (0, z1 - 0.07)], 24, 0, pivot, 0)
