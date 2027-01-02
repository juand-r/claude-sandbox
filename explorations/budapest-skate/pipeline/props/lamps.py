"""Street lamps of Budapest, 15 kinds (descriptions and sizes: prop_kinds.py).

    python props/lamps.py                 exports all
    python props/lamps.py lamp_pole ...   exports some
Modelled after photographs of Wikimedia Commons (list in docs/sources/street.md, section "Lamps, signals, masts").

Frame: the arm of a lamp points to -y, the wall of a wall lamp stands at y > 0.  The place of the light agrees with SHAPE in objects_lamps.py, because the
light on the street and the points of light in the distance (world/lamps.js) are put there.
Level 0 is seen up to 40 m (candelabra) or 70 m (masts), level 1 up to 140 or 240 m, level 2 beyond.  Level 2 is drawn a little thicker than it is, because a post
of 12 cm is half a pixel wide there and would flicker.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit.kit
from kit import export

RAYS = (64, 32, 16)
IRON = dict(color="#2c3733", rough=0.42, vary=0.06)                # painted cast iron of the inner city: green so dark that it looks black against the sky
STEEL = dict(color="#8d9394", rough=0.5, metal=0.35, vary=0.05)    # zinc that has become dull


# ---- parts that signals.py and masts.py use as well ----
def turned(k, profile, n=10, lobes=0, depth=0.12, x=0, y=0, z=0, twist=0.0):
    """Turned iron body.  lobes > 0: ribbed like a melon or fluted like a column, `depth` is the depth of the grooves as a share of the radius (2 corners for each rib).
    twist: turns of the ribs from bottom to top."""
    if not lobes or k.lod:
        return k.lathe(profile, n, x, y, z)
    p, m = np.asarray(profile, float), lobes * 2
    a = np.arange(m + 1) * math.pi / lobes
    r = np.where(np.arange(m + 1) % 2, 1.0 - depth, 1.0)
    v = np.concatenate([np.column_stack([q * r * np.cos(a + twist * 2 * math.pi * i / (len(p) - 1)), q * r * np.sin(a + twist * 2 * math.pi * i / (len(p) - 1)), np.full(m + 1, h)]) for i, (q, h) in enumerate(p)]) + [x, y, z]
    j, w = np.arange(m), m + 1
    f = np.concatenate([np.concatenate([np.column_stack([i * w + j, i * w + j + 1, i * w + j + w + 1]), np.column_stack([i * w + j, i * w + j + w + 1, i * w + j + w])]) for i in range(len(p) - 1)])
    k.mesh(v, f)


def frustum4(k, w0, w1, z0, z1, n=4, turn=45, top=False):
    """Straight or tapered body with n flat sides; w: width across the flats (three sides: as wide as a post of w looks on average)."""
    a, c = np.radians(turn + 360 / n * np.arange(n)), math.cos(math.pi / n) if n > 3 else 0.8
    lo, hi = [np.column_stack([w / 2 / c * np.cos(a), w / 2 / c * np.sin(a), np.full(n, z)]) for w, z in ((w0, z0), (w1, z1))]
    for i in range(n):
        j = (i + 1) % n
        k.face([lo[i], lo[j], hi[j], hi[i]] if w1 > 1e-6 else [lo[i], lo[j], hi[i]])
    if top:
        k.face(hi)


def spiral(cx, cz, r0, r1, a0, a1, n):
    """Points of a scroll round (cx, cz) whose radius goes from r0 to r1; angles in degrees, 0 = outwards, 90 = up."""
    t = np.linspace(0, 1, n)
    a, r = np.radians(a0 + (a1 - a0) * t), r0 + (r1 - r0) * t
    return list(zip(cx + r * np.cos(a), cz + r * np.sin(a)))


def curve(points, n):
    """Catmull-Rom line through points, n pieces between two of them."""
    p = np.asarray(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [*map(tuple, out), tuple(p[-1])]


def leaves(k, n, r, z, h, out, w, start=0):
    """Ring of acanthus leaves that stand up from (r, z) and curl outwards: two bent strips each."""
    if k.small(w, h, out):
        return
    for _ in k.ring(n, 0, start):
        a, b, c = (0, -r, z), (0, -r - out * 0.35, z + h * 0.62), (0, -r - out, z + h)
        s = w / 2
        k.face([(-s * 0.7, -r + 0.004, z), a, b, (-s, b[1] + 0.012, b[2])]); k.face([a, (s * 0.7, -r + 0.004, z), (s, b[1] + 0.012, b[2]), b])
        k.face([(-s, b[1] + 0.012, b[2]), b, c]); k.face([b, (s, b[1] + 0.012, b[2]), c])
        k.face([(s, b[1] + 0.012, b[2]), (-s, b[1] + 0.012, b[2]), (0, -r - out * 0.8, z + h * 0.92)])                                  # the back, seen from above


def lantern(k, z, s=1.0, x=0, y=0, sides=6, turn=0, glass="glass", iron="iron"):
    """The Budapest lantern: six panes that widen upwards, eaves with a crest, low roof, chimney with a crown.  z: foot of the panes; s = 1: panes 0.52 high, together 0.98."""
    with k.at(x, y, z, yaw=turn, scale=s):
        lo, hi, h = 0.125, 0.235, 0.52                             # radius of the corners below and above
        if k.lod == 2:
            with k.use(glass):
                frustum4(k, 0.24, 0.45, -0.02, h)
            with k.use(iron):
                frustum4(k, 0.45, 0, h, h + 0.36)
            return
        n, c = sides, math.cos(math.pi / sides)
        a = np.arange(n + 1) * 2 * math.pi / n
        ring = lambda r, u: np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n + 1, u)])
        def band(rows):                                            # body with six flat sides
            for (r0, u0), (r1, u1) in zip(rows, rows[1:]):
                p, q = ring(r0, u0), ring(r1, u1)
                for i in range(n):
                    k.face([p[i], p[i + 1], q[i + 1], q[i]] if r1 > 1e-6 else [p[i], p[i + 1], q[i]])
        with k.use(glass):
            p, q = ring(lo, 0), ring(hi, h)
            for i in range(n):
                k.face([p[i], p[i + 1], q[i + 1], q[i]])
        with k.use(iron):
            if k.lod == 1:
                band([(0.05, -0.12), (lo + 0.004, 0.0)])
                band([(hi, h - 0.03), (hi + 0.055, h + 0.02), (0.10, h + 0.13), (0.085, h + 0.30), (0, h + 0.40)])
                for i in range(n):
                    p, q = ring(lo, 0)[i], ring(hi, h)[i]
                    t = np.array([-math.sin(a[i]), math.cos(a[i]), 0]) * 0.02
                    o = np.array([math.cos(a[i]), math.sin(a[i]), 0]) * 0.012
                    k.face([p - t + o, p + t + o, q + t + o, q - t + o])
                return
            band([(0.045, -0.13), (0.055, -0.07), (0.115, -0.03), (lo + 0.03, 0.0), (lo + 0.025, 0.03), (lo - 0.002, 0.034)])
            for i in range(n):                                     # bars between the panes
                p, q = ring(lo, 0.02)[i], ring(hi, h)[i]
                t, o = np.array([-math.sin(a[i]), math.cos(a[i]), 0]) * 0.014, np.array([math.cos(a[i]), math.sin(a[i]), 0]) * 0.016
                k.face([p - t, p + o, q + o, q - t]); k.face([p + o, p + t, q + t, q + o])
            band([(hi - 0.012, h - 0.035), (hi + 0.012, h - 0.03), (hi + 0.02, h), (hi + 0.052, h + 0.015), (hi + 0.055, h + 0.04), (hi + 0.02, h + 0.045), (0.15, h + 0.115), (0.095, h + 0.14)])
            p = ring(hi + 0.05, h + 0.035)                         # crest: four points on each side, a taller one on the corners
            for i in range(n):
                d = (p[i + 1] - p[i]) / 4
                o = np.array([math.cos(a[i] + math.pi / n), math.sin(a[i] + math.pi / n), 0]) * 0.012
                for j in range(4):
                    b0, b1 = p[i] + d * (j + 0.08), p[i] + d * (j + 0.92)
                    tip = (b0 + b1) / 2 + [0, 0, (0.042, 0.056, 0.056, 0.042)[j]] + o
                    k.face([b0, b1, tip]); k.face([b1, b0, tip])
                r = p[i] * [1, 1, 0]
                r = r / np.linalg.norm(r) * 0.02
                e = np.array([-r[1], r[0], 0]) * 0.9
                k.face([p[i] - e, p[i] + e, p[i] + r + [0, 0, 0.075]]); k.face([p[i] + e, p[i] - e, p[i] + r + [0, 0, 0.075]])
            k.lathe([(0.094, h + 0.135), (0.088, h + 0.15), (0.086, h + 0.265), (0.108, h + 0.275), (0.104, h + 0.30), (0.05, h + 0.335), (0.022, h + 0.345), (0.034, h + 0.37), (0.012, h + 0.395), (0, h + 0.45)], 8)
            for _ in k.ring(6, 0, 30):                             # points of the crown round the chimney
                k.face([(-0.03, -0.104, h + 0.29), (0.03, -0.104, h + 0.29), (0, -0.122, h + 0.345)]); k.face([(0.03, -0.104, h + 0.29), (-0.03, -0.104, h + 0.29), (0, -0.122, h + 0.345)])


def bar(k, points, r, n=5):
    """Bar of wrought iron along points in space.  Coarser with the level, but never left out."""
    p = np.asarray(points, float)
    if k.lod:
        p = p[np.unique(np.linspace(0, len(p) - 1, max(2, len(p) // 3 + 1)).round().astype(int))]
        r, n = np.maximum(r, k.min * 0.52), 3
    k.tube(p, r, n, caps=False)


def stick(k, a, b, w):
    """Bar of three sides between two points, for level 2, where the kit leaves out beams below 15 cm.  w: how wide it looks."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    s /= np.linalg.norm(s)
    c = [(s * math.cos(q) + np.cross(d, s) * math.sin(q)) * w * 0.62 for q in np.radians((90, 210, 330))]
    for i in range(3):
        j = (i + 1) % 3
        k.face([a + c[i], a + c[j], b + c[j], b + c[i]])


def side(points, x=0.0, sign=1.0):
    """[(out, up), ...] -> points in space, out to -y (sign 1) or +y (sign -1)."""
    return [(x, -sign * o, u) for o, u in points]


def hat_lamp(k, z, s=1.0, x=0, y=0, dark="iron", pale="pale", glass="glass"):
    """The round lamp with a wide hat and a glass bowl that hangs in half the city.  z: middle of the bowl."""
    with k.at(x, y, z, scale=s):
        if k.lod == 2:
            with k.use(dark):
                k.lathe([(0.27, 0.05), (0.09, 0.17), (0.07, 0.42), (0, 0.42)], 12)
            with k.use(glass):
                frustum4(k, 0.12, 0.36, -0.10, 0.05)
            return
        with k.use(dark):
            k.lathe([(0.30, 0.055), (0.302, 0.075), (0.25, 0.10), (0.15, 0.135), (0.118, 0.17), (0.112, 0.255), (0.125, 0.262), (0.12, 0.285), (0.075, 0.325), (0.03, 0.34), (0.028, 0.42), (0, 0.43)] if not k.lod else
                    [(0.30, 0.055), (0.15, 0.135), (0.112, 0.27), (0.03, 0.34), (0, 0.43)], 14)
        with k.use(pale):                                          # white enamel inside the hat
            k.lathe([(0.12, 0.12), (0.24, 0.085), (0.30, 0.055)] if not k.lod else [(0.12, 0.11), (0.30, 0.055)], 14, crease=80)
        with k.use(glass):
            k.lathe([(0, -0.155), (0.035, -0.15), (0.085, -0.10), (0.118, -0.02), (0.128, 0.05), (0.13, 0.118)] if not k.lod else [(0, -0.155), (0.09, -0.09), (0.13, 0.11)], 10, crease=80)


def cobra_head(k, dark, glass, s=1.0, tilt=8):
    """Long lamp head of the sodium years: a grey shell and a bowl of clear plastic.  In the frame of its neck: the lamp reaches from the origin to -y."""
    with k.at(0, 0, 0, pitch=-tilt, scale=s):
        rows = [(0.0, 0.035, 0.03), (0.16, 0.055, 0.045), (0.30, 0.125, 0.09), (0.50, 0.155, 0.105), (0.68, 0.12, 0.08), (0.78, 0.03, 0.025)]                 # way out, half width, height
        n = 6 if not k.lod else 3
        a = np.linspace(0, math.pi, n + 1)
        with k.use(dark):
            v = np.concatenate([np.column_stack([w * np.cos(a), np.full(n + 1, -o), h * np.sin(a)]) for o, w, h in rows])
            nn = np.concatenate([np.column_stack([np.cos(a) / max(w, 0.02), np.full(n + 1, (0, 0, 0, 0, -4.0, -30.0)[i]), np.sin(a) / max(h, 0.02)]) for i, (o, w, h) in enumerate(rows)])
            nn /= np.linalg.norm(nn, axis=1)[:, None]
            f = [t for i in range(len(rows) - 1) for j in range(n) for t in ((i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1), (i * (n + 1) + j, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j))]
            k.mesh(v, f, n=nn)
            k.flat([(-w, -o) for o, w, h in rows] + [(w, -o) for o, w, h in rows[::-1]], 0, up=False)
        with k.use(glass):                                         # the bowl hangs a little out of the shell
            b = [(0.30, 0.122, 0), (0.37, 0.118, -0.045), (0.52, 0.115, -0.06), (0.63, 0.10, -0.035), (0.68, 0.115, 0)] if not k.lod else [(0.30, 0.122, 0), (0.48, 0.10, -0.06), (0.68, 0.115, 0)]
            for (o0, w0, h0), (o1, w1, h1) in zip(b, b[1:]):
                k.face([(w0, -o0, h0), (w1, -o1, h1), (-w1, -o1, h1), (-w0, -o0, h0)])
                for q in (1, -1):
                    p = [(q * w0, -o0, 0), (q * w0, -o0, h0), (q * w1, -o1, h1), (q * w1, -o1, 0)]
                    k.face(p if q < 0 else p[::-1])


def led_head(k, dark, glass, s=1.0, tilt=5):
    """Flat LED lamp: a thin plate, narrower at the neck, with ribs for cooling on top."""
    with k.at(0, 0, 0, pitch=-tilt, scale=s):
        plan = [(-0.05, 0.02), (-0.06, -0.10), (-0.135, -0.18), (-0.135, -0.60), (-0.10, -0.66), (0.10, -0.66), (0.135, -0.60), (0.135, -0.18), (0.06, -0.10), (0.05, 0.02)]
        if k.lod:
            plan = [(-0.13, 0), (-0.13, -0.66), (0.13, -0.66), (0.13, 0)]
        with k.use(dark):
            top = [(x * 0.86, y * 0.96 - 0.01) for x, y in plan]
            for i in range(len(plan)):
                a, b, c, d = plan[i], plan[(i + 1) % len(plan)], top[(i + 1) % len(plan)], top[i]
                k.face([(*a, 0), (*b, 0), (*c, 0.055), (*d, 0.055)])
            k.flat(top, 0.055)
            k.flat(plan, 0, up=False)
            if not k.lod:
                for i in range(5):
                    k.box(0.012, 0.26, 0.03, -0.08 + 0.04 * i, -0.36, 0.055)
        with k.use(glass):
            k.face([(0.105, -0.22, -0.006), (0.105, -0.58, -0.006), (-0.105, -0.58, -0.006), (-0.105, -0.22, -0.006)])


def far_mast(k, w0, w1, h, mat, sides=3):
    with k.use(mat):
        frustum4(k, w0, w1, 0, h, sides, 90)


def steel_mast(k, h, r0, r1, mat="steel", n=10, door=True, steps=()):
    """Round steel mast on a foot plate, with the small door for the cables.  steps: heights where the tube gets thinner."""
    with k.use(mat):
        z = [0, *steps, h]
        r = lambda q: r0 + (r1 - r0) * q / h
        p = [(r0 * 1.02, 0)]
        for i, q in enumerate(steps):
            p += [(r(z[i]), q), (r(q), q + 0.06)] if i == 0 else [(r(z[i]) * 0.98, q), (r(q), q + 0.06)]
        k.lathe([*p, (r1, h)], n, crease=12)
        if not k.lod:
            k.lathe([(r0 * 1.9, 0), (r0 * 1.9, 0.025), (r0 * 1.02, 0.03)], 8)
            for _ in k.ring(4, r0 * 1.55, 45):
                k.lathe([(0.018, 0.025), (0.018, 0.06), (0, 0.065)], 5)
            if door:                                               # towards the pavement
                k.box(0.105, 0.02, 0.42, 0, r0 * 0.97, 0.55, bottom=True)


# ---- historic candelabra ----
def pedestal(k, s=1.0, h=1.05):
    """Eight-sided foot of the inner city's candelabra: plinth, tapered body, moulded cap.  h: top of the cap."""
    f = lambda w0, w1, z0, z1: frustum4(k, w0 * s, w1 * s, z0, z1, 8, 22.5)
    if k.lod:
        frustum4(k, 0.46 * s, 0.42 * s, 0, 0.13, 8, 22.5, top=True); frustum4(k, 0.37 * s, 0.26 * s, 0.13, h, 8, 22.5)
        return k.lathe([(0.13 * s, h - 0.05), (0.18 * s, h), (0.08 * s, h + 0.05)], 8)
    f(0.50, 0.49, 0, 0.09); f(0.49, 0.42, 0.09, 0.115); f(0.42, 0.40, 0.115, 0.17); f(0.40, 0.35, 0.17, 0.21)
    f(0.345, 0.262, 0.21, h - 0.12)
    for i in range(8):                                             # raised field on each side of the body
        a = math.radians(45 * i)
        with k.at(0, 0, 0, yaw=45 * i):
            z0, z1 = 0.30, h - 0.20
            y = lambda q: -(0.345 + (0.262 - 0.345) * (q - 0.21) / (h - 0.33)) / 2 * s
            w0, w1 = 0.044 * s, 0.034 * s
            k.face([(-w0, y(z0) - 0.009, z0), (w0, y(z0) - 0.009, z0), (w1, y(z1) - 0.009, z1), (-w1, y(z1) - 0.009, z1)])
            k.face([(-w0 - 0.008, y(z0), z0 - 0.01), (w0 + 0.008, y(z0), z0 - 0.01), (w0, y(z0) - 0.009, z0), (-w0, y(z0) - 0.009, z0)])
    k.lathe([(0.128 * s, h - 0.13), (0.15 * s, h - 0.11), (0.15 * s, h - 0.085), (0.137 * s, h - 0.07), (0.182 * s, h - 0.03), (0.186 * s, h), (0.15 * s, h + 0.012), (0.10 * s, h + 0.03)], 16)


def lamp_candelabra(k):
    k.material("iron", **IRON)
    k.material("glass", "#c9cdc5", rough=0.3, kind="light", tint=True, lit=1.5)
    foot, s = 4.06, 1.12                                           # foot of the panes; their middle lies at 4.35
    lantern(k, foot, s, turn=0)
    if k.lod == 2:
        with k.use("iron"):
            frustum4(k, 0.42, 0.30, 0, 1.1, 3, 90)
            frustum4(k, 0.17, 0.13, 1.1, foot, 3, 90)
        return
    with k.use("iron"):
        pedestal(k, 1.0, 1.10)
        turned(k, [(0.085, 1.12), (0.122, 1.19), (0.128, 1.25), (0.10, 1.33), (0.075, 1.40)] if not k.lod else [(0.085, 1.12), (0.125, 1.22), (0.07, 1.42)], 8, lobes=8, depth=0.13)
        k.lathe([(0.072, 1.39), (0.094, 1.41), (0.094, 1.43), (0.074, 1.46)], 12)
        turned(k, [(0.070, 1.45), (0.064, 2.30)], 8, lobes=8, depth=0.17)
        k.lathe([(0.064, 2.29), (0.086, 2.315), (0.086, 2.345), (0.064, 2.37)], 12)
        turned(k, [(0.062, 2.36), (0.050, 3.50)], 8, lobes=8, depth=0.17)
        k.lathe([(0.050, 3.49), (0.070, 3.51), (0.070, 3.535), (0.050, 3.56), (0.052, 3.60), (0.092, 3.76), (0.098, 3.79), (0.06, 3.805), (0.045, 3.83), (0.066, 3.87), (0.030, 3.92)] if not k.lod else
                [(0.05, 3.49), (0.05, 3.60), (0.095, 3.78), (0.04, 3.84), (0.03, 3.95)], 12)
        leaves(k, 8, 0.052, 3.60, 0.17, 0.052, 0.045)
        leaves(k, 8, 0.095, 1.115, 0.15, 0.05, 0.075, 22.5)
        for _ in k.ring(3, 0, 30):                                 # three curved holders carry the lantern
            bar(k, side(curve([(0.05, 3.80), (0.088, 3.86), (0.078, 3.95), (0.125, foot + 0.01)], 3)), 0.011, 4)
        k.flood(0, 0, foot - 0.02, 0.5)


def lamp_candelabra_large(k):
    k.material("iron", **IRON)
    k.material("glass", "#c9cdc5", rough=0.3, kind="light", tint=True, lit=1.5)
    arm, low, high, s = 0.70, 5.02, 5.86, 1.2                      # lanterns: distance from the post, foot of the panes at the sides and in the middle, size
    if k.lod == 2:
        for x, z in ((-arm, low), (arm, low), (0, high)):
            with k.use("glass"), k.at(x, 0, 0):
                frustum4(k, 0.30, 0.54, z, z + 0.62, 3, 90)
            with k.use("iron"), k.at(x, 0, 0):
                frustum4(k, 0.54, 0, z + 0.62, z + 1.1, 3, 90)
        with k.use("iron"):
            frustum4(k, 0.42, 0.14, 0, high, 3, 90)
            k.face([(-arm, 0, low - 0.18), (arm, 0, low - 0.18), (arm, 0, low), (-arm, 0, low)]); k.face([(arm, 0, low - 0.18), (-arm, 0, low - 0.18), (-arm, 0, low), (arm, 0, low)])
        return
    lantern(k, high, s)
    for x in (-arm, arm):
        lantern(k, low, s, x)
    with k.use("iron"):
        pedestal(k, 1.32, 1.42)
        turned(k, [(0.105, 1.45), (0.16, 1.55), (0.168, 1.64), (0.13, 1.76), (0.092, 1.86)] if not k.lod else [(0.105, 1.45), (0.165, 1.6), (0.09, 1.88)], 8, lobes=10, depth=0.12)
        leaves(k, 10, 0.125, 1.45, 0.20, 0.06, 0.085)
        k.lathe([(0.09, 1.85), (0.118, 1.88), (0.118, 1.91), (0.092, 1.95)], 14)
        turned(k, [(0.088, 1.94), (0.080, 2.95)], 8, lobes=10, depth=0.16)
        k.lathe([(0.080, 2.94), (0.108, 2.97), (0.115, 3.02), (0.095, 3.08), (0.078, 3.12)] if not k.lod else [(0.08, 2.94), (0.112, 3.02), (0.078, 3.12)], 14)
        turned(k, [(0.076, 3.11), (0.062, 4.22)], 8, lobes=10, depth=0.16)
        k.lathe([(0.062, 4.21), (0.088, 4.235), (0.088, 4.265), (0.066, 4.29), (0.07, 4.33), (0.125, 4.47), (0.13, 4.51), (0.09, 4.54), (0.10, 4.62), (0.085, 4.78), (0.10, 4.81), (0.10, 4.84), (0.055, 4.88), (0.045, 5.50), (0.08, 5.62), (0.085, 5.66), (0.04, 5.69)] if not k.lod else
                [(0.062, 4.21), (0.07, 4.33), (0.128, 4.5), (0.09, 4.6), (0.10, 4.82), (0.05, 4.88), (0.045, 5.5), (0.085, 5.65), (0.04, 5.69)], 12)
        leaves(k, 8, 0.07, 4.31, 0.21, 0.06, 0.06)
        leaves(k, 8, 0.047, 5.47, 0.17, 0.04, 0.04)
        for _ in k.ring(3, 0, 30):
            bar(k, side(curve([(0.05, 5.64), (0.09, 5.70), (0.08, 5.78), (0.135, high + 0.01)], 3)), 0.012, 4)
        with k.nocollide():
            for turn in (90, -90):                                 # arms along the pavement
                with k.at(0, 0, 0, yaw=turn):
                    main = curve([(0.07, 4.58), (0.20, 4.62), (0.27, 4.74), (0.35, 4.78), (0.42, 4.68), (0.50, 4.55), (0.62, 4.55), (0.69, 4.66), (arm, 4.78)], 2)
                    bar(k, side(main), np.linspace(0.030, 0.022, len(main)) if not k.lod else 0.027, 5)
                    bar(k, side(spiral(0.235, 4.705, 0.105, 0.022, 200, -250, 13)), 0.013, 3)
                    if not k.lod:
                        bar(k, side(spiral(0.505, 4.665, 0.105, 0.025, 265, 640, 12)), 0.012, 3)
                        bar(k, side(curve([(0.085, 4.80), (0.17, 4.90), (0.16, 5.06), (0.09, 5.12), (0.055, 5.03), (0.10, 4.99)], 3)), 0.014, 3)
                        bar(k, side(curve([(0.05, 5.42), (0.12, 5.36), (0.135, 5.22), (0.09, 5.13)], 3)), 0.013, 3)
                        for o, u, w in ((0.42, 4.70, 0.05), (0.62, 4.55, 0.045), (0.14, 4.885, 0.05)):                                       # small leaves on the bars
                            k.face([(-0.012, -o - w * 0.5, u - 0.01), (0.012, -o - w * 0.5, u - 0.01), (0, -o - w * 0.2, u + w)]); k.face([(0.012, -o - w * 0.5, u - 0.01), (-0.012, -o - w * 0.5, u - 0.01), (0, -o - w * 0.2, u + w)])
                    k.lathe([(0.024, 4.70), (0.05, 4.73), (0.052, 4.76), (0.036, 4.78), (0.066, 4.84), (0.066, 4.865), (0.03, 4.885), (0.03, 4.92)] if not k.lod else [(0.025, 4.70), (0.045, 4.75), (0.066, 4.85), (0.03, 4.9)], 10, 0, -arm)
                    leaves(k, 6, 0.028, 4.62, 0.10, 0.03, 0.03)
        k.flood(0, 0, 5.22, 0.8)


def lamp_wall_lantern(k):
    """Square lantern of the Castle on a bracket: level bar, below it a branch with leaves."""
    k.material("iron", **IRON)
    k.material("glass", "#c9cdc5", rough=0.3, kind="light", tint=True, lit=1.5)
    foot, s, wall, rail = 3.80, 1.05, 0.70, 3.44
    if k.lod == 2:
        lantern(k, foot, s, turn=45)
        with k.use("iron"):
            stick(k, (0, 0, rail), (0, wall, rail), 0.07)
            stick(k, (0, 0.10, rail), (0, wall, rail - 0.4), 0.07)
            stick(k, (0, 0, rail - 0.1), (0, 0, foot), 0.09)
        return
    lantern(k, foot, s, sides=4, turn=45)
    with k.use("iron"), k.nocollide():
        k.beam((0, -0.05, rail), (0, wall, rail), 0.035, 0.035)
        k.lathe([(0, rail - 0.20), (0.02, rail - 0.16), (0.045, rail - 0.10), (0.022, rail - 0.05), (0.05, rail - 0.03), (0.05, rail + 0.03), (0.03, rail + 0.06), (0.085, rail + 0.11), (0.075, rail + 0.14), (0.035, rail + 0.16), (0.055, rail + 0.21), (0.022, rail + 0.25)], 10)
        for i in range(4):
            with k.at(0, 0, 0, yaw=45 + 90 * i):
                bar(k, side(curve([(0.05, rail + 0.13), (0.085, rail + 0.18), (0.07, rail + 0.26), (0.125, foot + 0.01)], 3)), 0.011, 4)
        k.box(0.14, 0.02, 0.64, 0, wall - 0.01, rail - 0.50, bottom=True)
        for z in (rail - 0.52, rail + 0.13):
            k.lathe([(0, -0.05), (0.035, -0.02), (0.02, 0.01), (0.03, 0.04), (0, 0.08)], 6, 0, wall - 0.03, z)
        out = lambda pts: [(0, wall - o, u) for o, u in pts]       # o: distance from the wall
        branch = curve([(0.02, rail - 0.44), (0.16, rail - 0.41), (0.32, rail - 0.28), (0.46, rail - 0.12), (0.60, rail - 0.10), (0.66, rail - 0.17), (0.61, rail - 0.23), (0.565, rail - 0.18)], 3)
        bar(k, out(branch), 0.016, 5)
        bar(k, out(spiral(0.155, rail - 0.175, 0.145, 0.03, 262, -190, 16)), 0.013, 4)
        bar(k, out(spiral(0.375, rail - 0.115, 0.085, 0.02, 215, -170, 12)), 0.011, 4)
        if not k.lod:
            for o, u, a, w in ((0.155, rail - 0.175, 70, 0.075), (0.155, rail - 0.175, 190, 0.07), (0.155, rail - 0.175, 310, 0.075), (0.375, rail - 0.115, 60, 0.05), (0.375, rail - 0.115, 200, 0.045), (0.27, rail - 0.32, 20, 0.07), (0.50, rail - 0.09, 250, 0.055), (0.44, rail - 0.145, 150, 0.05)):
                c, q = np.array([0, wall - o, u]), math.radians(a)
                d, e = np.array([0, -math.cos(q), math.sin(q)]) * w, np.array([0, -math.sin(q), -math.cos(q)]) * w * 0.42
                for sx in (0.012, -0.012):                         # leaf: four corners, a little hollow
                    pts = [c - d * 0.1, c + d * 0.5 + e + [sx, 0, 0], c + d, c + d * 0.5 - e + [sx, 0, 0]]
                    k.face(pts[:3] if sx < 0 else pts[:3][::-1]); k.face([pts[0], pts[2], pts[3]] if sx < 0 else [pts[0], pts[2], pts[3]][::-1])
        k.flood(0, 0, foot - 0.03, 0.5)


# ---- masts of steel and concrete ----
CONCRETE = dict(color="#a3a097", rough=0.92, vary=0.14)
SHELL = dict(color="#7d8385", rough=0.55, vary=0.06)


def lamp_mast(k):
    k.material("steel", **STEEL)
    k.material("head", "#5d6467", rough=0.5, vary=0.05)
    k.material("glass", "#dfe2de", rough=0.25, kind="light", tint=True, lit=2.4)
    h, arm = 9.0, 1.6                                              # the light: height, distance from the mast
    if k.lod == 2:
        far_mast(k, 0.19, 0.12, h, "steel")
        with k.use("steel"):
            frustum_arm(k, h, arm, 0.10)
        with k.use("glass"):
            k.face([(-0.13, -arm - 0.3, h - 0.02), (0.13, -arm - 0.3, h - 0.02), (0.13, -arm + 0.3, h - 0.02), (-0.13, -arm + 0.3, h - 0.02)][::-1])
        return
    steel_mast(k, h - 0.35, 0.095, 0.043, steps=(2.6, 5.8))
    with k.nocollide():
        with k.use("steel"):
            path = curve([(0, h - 0.40), (0.02, h - 0.16), (0.14, h - 0.04), (0.42, h - 0.01), (arm - 0.33, h + 0.055)], 3)
            bar(k, side(path), 0.03, 8)
            if not k.lod:
                k.lathe([(0.052, h - 0.44), (0.052, h - 0.30), (0.036, h - 0.28)], 10)
        with k.at(0, -arm + 0.36, h + 0.04):
            led_head(k, "head", "glass")


def lamp_mast_ornate(k):
    """Tall iron mast of squares of the inner city: foot and lower shaft of a candelabra, a slim shaft with rings, and a crook with scrolls from which one lamp with a hat hangs."""
    k.material("iron", **IRON)
    k.material("pale", "#d8d8d0", rough=0.5)
    k.material("glass", "#dcd8c8", rough=0.25, kind="light", tint=True, lit=2.4)
    h, arm = 9.0, 1.6                                              # the light: height, distance from the mast
    hat_lamp(k, h, 1.25, 0, -arm)
    if k.lod == 2:
        with k.use("iron"):
            frustum4(k, 0.42, 0.26, 0, 1.5, 3, 90), frustum4(k, 0.18, 0.12, 1.5, h + 0.4, 3, 90)
            stick(k, (0, 0, h + 0.35), (0, -arm * 0.5, h + 0.95), 0.10), stick(k, (0, -arm * 0.5, h + 0.95), (0, -arm, h + 0.50), 0.10)
        return
    with k.use("iron"):
        pedestal(k, 1.15, 1.30)
        turned(k, [(0.098, 1.32), (0.140, 1.41), (0.146, 1.49), (0.112, 1.60), (0.088, 1.68)] if not k.lod else [(0.098, 1.32), (0.145, 1.46), (0.086, 1.70)], 8, lobes=8, depth=0.13)
        turned(k, [(0.084, 1.67), (0.076, 3.00)], 8, lobes=8, depth=0.17)
        for z, r in ((3.0, 0.076), (5.6, 0.062), (8.0, 0.050)):    # rings where the parts of the shaft meet
            k.lathe([(r, z - 0.03), (r * 1.45, z), (r * 1.5, z + 0.05), (r, z + 0.10)] if not k.lod else [(r, z - 0.03), (r * 1.5, z + 0.03), (r, z + 0.10)], 12)
        k.lathe([(0.066, 3.08), (0.060, 5.58)], 10), k.lathe([(0.056, 5.68), (0.048, 7.98)], 10), k.lathe([(0.045, 8.08), (0.040, h + 0.42)], 8)
        leaves(k, 8, 0.098, 1.32, 0.18, 0.055, 0.08)
        with k.nocollide():
            crook = curve([(0, h + 0.40), (0.06, h + 0.72), (0.34, h + 0.98), (0.80, h + 1.02), (1.28, h + 0.90), (arm - 0.02, h + 0.68), (arm, h + 0.50)], 4)
            bar(k, side(crook), np.linspace(0.036, 0.024, len(crook)) if not k.lod else 0.030, 6)
            bar(k, side(spiral(0.26, h + 0.60, 0.22, 0.05, 170, -330, 14)), 0.016, 4)
            if not k.lod:
                bar(k, side(spiral(0.72, h + 0.84, 0.15, 0.03, 100, 560, 14)), 0.013, 3)
                bar(k, side(curve([(0.05, h - 0.25), (0.20, h + 0.05), (0.42, h + 0.42)], 4)), 0.015, 4)
                k.lathe([(0.040, h + 0.40), (0.062, h + 0.44), (0.062, h + 0.48), (0.03, h + 0.55), (0.036, h + 0.62), (0, h + 0.78)], 10)


def lamp_four_arms(k):
    """The tall cast-iron column of the boulevards (Astoria): a heavy foot, a shaft with rings, and at the top four arms that roll out into scrolls and carry a bell-shaped lamp each, 11 m high in all."""
    k.material("iron", "#36404a", rough=0.5, vary=0.07)
    k.material("pale", "#c9ccc8", rough=0.5)
    k.material("glass", "#dcd8c8", rough=0.25, kind="light", tint=True, lit=2.2)
    out, low, top = 0.92, 8.45, 10.35                              # of the lamps: distance from the column, height of the light; height where the arms hang them
    for turn in (45, 135, 225, 315):
        with k.at(0, 0, 0, yaw=turn):
            hat_lamp(k, low, 1.28, 0, -out)
            with k.use("iron"):
                if k.lod == 2:
                    stick(k, (0, 0, 8.6), (0, -out * 0.62, top + 0.1), 0.09), stick(k, (0, -out * 0.62, top + 0.1), (0, -out, low + 0.5), 0.07)
                    continue
                k.lathe([(0.036, low + 0.5), (0.09, low + 0.56), (0.024, low + 0.70), (0.022, top - 0.40), (0.06, top - 0.34), (0.018, top - 0.02)] if not k.lod else [(0.05, low + 0.5), (0.03, top)], 5, 0, -out)
                with k.nocollide():
                    arm = curve([(0.10, 8.35), (0.34, 8.75), (0.40, 9.35), (0.30, 9.95), (0.42, 10.32), (0.68, 10.40), (out, top)], 2)
                    bar(k, side(arm), 0.030, 3)
                    bar(k, side(spiral(out + 0.10, top + 0.10, 0.15, 0.04, 220, -200, 9)), 0.016, 3)
                    if not k.lod:
                        bar(k, side(spiral(0.60, 10.16, 0.17, 0.04, 90, 560, 9)), 0.014, 3)
                        bar(k, side(spiral(0.24, 9.02, 0.13, 0.03, 20, -380, 8)), 0.014, 3)
    with k.use("iron"):
        if k.lod == 2:
            frustum4(k, 0.92, 0.50, 0, 1.55, 4, 45), frustum4(k, 0.42, 0.27, 1.55, 8.3, 4, 45), frustum4(k, 0.22, 0.06, 8.3, 11.1, 3, 90)
            return
        f = lambda w0, w1, z0, z1, top=False: frustum4(k, w0, w1, z0, z1, 8, 22.5, top)
        f(0.96, 0.94, 0, 0.16, True); f(0.84, 0.74, 0.16, 0.42); f(0.74, 0.56, 0.42, 1.28)
        k.lathe([(0.29, 1.26), (0.36, 1.32), (0.37, 1.42), (0.27, 1.50), (0.245, 1.62), (0.29, 1.68), (0.29, 1.76), (0.215, 1.84)] if not k.lod else [(0.29, 1.26), (0.37, 1.38), (0.25, 1.55), (0.29, 1.72), (0.215, 1.84)], 12)
        turned(k, [(0.21, 1.83), (0.185, 3.55)], 10, lobes=8, depth=0.14)
        k.lathe([(0.185, 3.54), (0.25, 3.60), (0.25, 3.70), (0.175, 3.80), (0.165, 7.55), (0.22, 7.62), (0.23, 7.74), (0.17, 7.82), (0.16, 8.10), (0.24, 8.22), (0.26, 8.36), (0.13, 8.50), (0.075, 8.60), (0.062, 10.55), (0.11, 10.62), (0.05, 10.72), (0.035, 11.0), (0.07, 11.08), (0, 11.24)]
                if not k.lod else [(0.185, 3.54), (0.25, 3.65), (0.17, 3.80), (0.165, 7.55), (0.23, 7.70), (0.16, 7.9), (0.25, 8.3), (0.08, 8.60), (0.06, 10.6), (0.10, 10.7), (0, 11.2)], 12)
        leaves(k, 8, 0.20, 1.84, 0.34, 0.10, 0.10)
        leaves(k, 8, 0.17, 7.82, 0.32, 0.08, 0.10)
    k.flood(0, 0, low - 0.25, 1.4)


def frustum_arm(k, z, arm, w, start=0.0):
    """Arm and head of a lamp from afar: one bar of three sides from the mast to the head."""
    a, b = np.array([0, -start, z - 0.06]), np.array([0, -arm - 0.36, z + 0.04])
    c = [np.array(q) * w for q in ((-1.1, 0, 0), (1.1, 0, 0), (0, 0, 0.9))]
    for i in range(3):
        j = (i + 1) % 3
        k.face([a + c[i], a + c[j], b + c[j], b + c[i]])


def lamp_mast_old(k):
    """Mast of spun concrete with a long bent tube and a sodium lamp, as between 1960 and 1990."""
    k.material("concrete", **CONCRETE)
    k.material("steel", "#6f7470", rough=0.7, vary=0.12)
    k.material("shell", **SHELL)
    k.material("glass", "#d8d6cc", rough=0.25, kind="light", tint=True, lit=2.2)
    h, arm, top = 9.0, 1.6, 7.9
    if k.lod == 2:
        far_mast(k, 0.28, 0.18, top, "concrete")
        with k.use("steel"):
            stick(k, (0, -0.05, top - 0.1), (0, -0.35, h - 0.12), 0.09)
        with k.use("shell"):
            frustum_arm(k, h - 0.02, arm, 0.10, 0.3)
        with k.use("glass"):
            k.face([(-0.13, -arm - 0.3, h - 0.06), (0.13, -arm - 0.3, h - 0.06), (0.13, -arm + 0.3, h - 0.06), (-0.13, -arm + 0.3, h - 0.06)][::-1])
        return
    with k.use("concrete"):
        k.lathe([(0.152, 0), (0.092, top), (0, top + 0.01)], 12)
        if not k.lod:
            k.box(0.12, 0.02, 0.32, 0, 0.143, 0.7, bottom=True)
    with k.use("steel"):
        k.lathe([(0.098, top - 0.42), (0.102, top - 0.42), (0.101, top + 0.03), (0.04, top + 0.06)], 10)
        with k.nocollide():
            bar(k, side(curve([(0, top + 0.02), (0.015, top + 0.45), (0.12, h - 0.22), (0.42, h - 0.03), (0.80, h + 0.05), (arm - 0.38, h + 0.12)], 3)), 0.032, 8)
    if not k.lod:                                                  # cable that enters the tube from outside, and its clamps
        with k.use("steel"):
            for z in (top - 0.34, top - 0.08):
                k.lathe([(0.105, z - 0.025), (0.112, z - 0.02), (0.112, z + 0.02), (0.105, z + 0.025)], 10)
    with k.nocollide(), k.at(0, -arm + 0.44, h + 0.105):
        cobra_head(k, "shell", "glass", tilt=9)


def lamp_double(k):
    k.material("steel", **STEEL)
    k.material("head", "#5d6467", rough=0.5, vary=0.05)
    k.material("glass", "#dfe2de", rough=0.25, kind="light", tint=True, lit=2.4)
    h, arm = 10.0, 1.6
    if k.lod == 2:
        far_mast(k, 0.22, 0.13, h, "steel")
    else:
        steel_mast(k, h - 0.3, 0.11, 0.05, steps=(2.8, 6.4))
        with k.use("steel"):
            k.lathe([(0.062, h - 0.36), (0.062, h - 0.05), (0.03, h - 0.02), (0, h - 0.01)], 10)
    for turn in (0, 180):
        with k.at(0, 0, 0, yaw=turn), k.nocollide():
            if k.lod == 2:
                with k.use("steel"):
                    frustum_arm(k, h, arm, 0.10)
                with k.use("glass"):
                    k.face([(-0.13, -arm - 0.3, h - 0.02), (0.13, -arm - 0.3, h - 0.02), (0.13, -arm + 0.3, h - 0.02), (-0.13, -arm + 0.3, h - 0.02)][::-1])
                continue
            with k.use("steel"):
                bar(k, side(curve([(0.03, h - 0.24), (0.35, h - 0.11), (0.85, h - 0.01), (arm - 0.33, h + 0.055)], 2)), 0.03, 8)
            with k.at(0, -arm + 0.36, h + 0.04):
                led_head(k, "head", "glass")


def lamp_high(k):
    """High mast of the big junctions: six floodlights on a ring that can be let down."""
    k.material("steel", **STEEL)
    k.material("head", "#565c5f", rough=0.5, vary=0.05)
    k.material("glass", "#dfe2de", rough=0.2, kind="light", tint=True, lit=3.0)
    h, r = 20.0, 0.85
    if k.lod == 2:
        far_mast(k, 0.40, 0.22, h, "steel")
    else:
        steel_mast(k, h + 0.35, 0.21, 0.085, n=14, steps=(4.5, 9.0, 14.0))
        with k.use("steel"):
            k.lathe([(0.13, h + 0.15), (0.17, h + 0.2), (0.17, h + 0.42), (0.05, h + 0.6), (0, h + 0.6)], 10)
            a = np.linspace(0, 2 * math.pi, 13)
            with k.nocollide():
                bar(k, np.column_stack([r * 0.72 * np.cos(a), r * 0.72 * np.sin(a), np.full(13, h + 0.12)]), 0.035, 6)
                for _ in k.ring(3, 0, 30):
                    k.beam((0, 0.05 - 0.1, h + 0.3), (0, -r * 0.72, h + 0.12), 0.05, 0.05)
    for _ in k.ring(6, 0, 0):
        with k.nocollide(), k.at(0, -r * 0.86, h, pitch=-38):
            with k.use("head"):
                if k.lod == 2:
                    k.face([(-0.28, -0.2, 0.0), (0.28, -0.2, 0.0), (0.28, 0.28, 0.12), (-0.28, 0.28, 0.12)])
                else:
                    pts = [(-0.22, -0.20), (0.22, -0.20), (0.22, 0.18), (-0.22, 0.18)]
                    for i in range(4):
                        a, b = pts[i], pts[(i + 1) % 4]
                        k.face([(*a, -0.05), (*b, -0.05), (b[0] * 0.7, b[1] * 0.8, 0.10), (a[0] * 0.7, a[1] * 0.8, 0.10)])
                    k.flat(pts, -0.05, up=False)
                    k.flat([(x * 0.7, y * 0.8) for x, y in pts], 0.10)
            with k.use("glass"):
                if k.lod == 2:
                    k.face([(-0.28, -0.2, 0.0), (-0.28, 0.28, 0.12), (0.28, 0.28, 0.12), (0.28, -0.2, 0.0)])
                else:
                    k.face([(-0.20, -0.18, -0.056), (-0.20, 0.16, -0.056), (0.20, 0.16, -0.056), (0.20, -0.18, -0.056)])


def lamp_pole(k):
    """Concrete pole of the garden streets, square with a sunk field on each side, that carries lamp and house wires."""
    k.material("concrete", **CONCRETE)
    k.material("groove", "#7f7c74", rough=0.95, vary=0.12)
    k.material("steel", "#7c8180", rough=0.6, metal=0.2, vary=0.1)
    k.material("shell", **SHELL)
    k.material("glass", "#d8d6cc", rough=0.25, kind="light", tint=True, lit=2.2)
    h, arm, top = 7.5, 1.4, 7.3
    if k.lod == 2:
        far_mast(k, 0.25, 0.16, top, "concrete")
        with k.use("shell"):
            frustum_arm(k, h, arm, 0.09)
        with k.use("glass"):
            k.face([(-0.11, -arm - 0.28, h - 0.04), (0.11, -arm - 0.28, h - 0.04), (0.11, -arm + 0.25, h - 0.04), (-0.11, -arm + 0.25, h - 0.04)][::-1])
        return
    w = lambda z: 0.24 - 0.10 * z / top
    with k.use("concrete"):
        frustum4(k, w(0), w(top), 0, top, 4, 45, top=True)
    with k.use("groove"):                                          # two sides are hollow between the flanges: a darker field, a finger in front of the face
        for turn in (90, 270):
            for z0, z1 in ((0.9, 2.45), (2.65, 4.2), (4.4, 6.4)) if not k.lod else ((0.9, 6.4),):
                with k.at(0, 0, 0, yaw=turn):
                    k.face([(-w(z0) * 0.27, -w(z0) / 2 - 0.004, z0), (w(z0) * 0.27, -w(z0) / 2 - 0.004, z0), (w(z1) * 0.27, -w(z1) / 2 - 0.004, z1), (-w(z1) * 0.27, -w(z1) / 2 - 0.004, z1)])
    with k.use("steel"), k.nocollide():
        path = curve([(0.105, top - 0.85), (0.12, top - 0.45), (0.22, top - 0.12), (0.60, h - 0.02), (arm - 0.32, h + 0.085)], 3)
        bar(k, side(path), 0.024, 6)
        if not k.lod:
            for z in (top - 0.80, top - 0.38):
                frustum4(k, w(z) + 0.022, w(z) + 0.022, z - 0.03, z + 0.03)
                k.box(0.05, 0.06, 0.06, 0, -w(z) / 2 - 0.03, z - 0.03, bottom=True)
    with k.nocollide(), k.at(0, -arm + 0.36, h + 0.075):
        cobra_head(k, "shell", "glass", s=0.80, tilt=9)


# ---- parks ----
GREEN = dict(color="#2f4b3d", rough=0.45, vary=0.06)


def lamp_park(k):
    """Slender green post with the square lantern of the city's parks."""
    k.material("iron", **GREEN)
    k.material("glass", "#c9cdc5", rough=0.3, kind="light", tint=True, lit=1.5)
    foot, s = 3.78, 1.0
    if k.lod == 2:
        lantern(k, foot, s, turn=45)
        with k.use("iron"):
            frustum4(k, 0.17, 0.12, 0, foot, 3, 90)
        return
    lantern(k, foot, s, sides=4, turn=45)
    with k.use("iron"):
        k.lathe([(0.17, 0), (0.17, 0.06), (0.125, 0.11), (0.105, 0.16), (0.092, 0.72), (0.112, 0.76), (0.112, 0.80), (0.07, 0.88), (0.062, 0.95)] if not k.lod else [(0.17, 0), (0.17, 0.06), (0.10, 0.14), (0.092, 0.75), (0.112, 0.80), (0.062, 0.92)], 12)
        turned(k, [(0.058, 0.94), (0.046, 3.30)], 8, lobes=8, depth=0.14)
        k.lathe([(0.046, 3.29), (0.066, 3.31), (0.066, 3.335), (0.046, 3.36), (0.044, 3.42), (0.082, 3.53), (0.086, 3.56), (0.035, 3.59), (0.030, 3.68)] if not k.lod else [(0.046, 3.3), (0.044, 3.42), (0.086, 3.55), (0.03, 3.6), (0.03, 3.68)], 10)
        for i in range(4):
            with k.at(0, 0, 0, yaw=45 + 90 * i):
                bar(k, side(curve([(0.05, 3.56), (0.085, 3.62), (0.07, 3.70), (0.12, foot + 0.01)], 3)), 0.010, 4)


def lamp_park_globe(k):
    """Housing estates: a plain green tube, a white funnel of plastic and a flat hat."""
    k.material("post", "#4a5f52", rough=0.55, vary=0.08)
    k.material("glass", "#d9d8ce", rough=0.4, kind="light", tint=True, lit=1.2)
    k.material("hat", "#4d524e", rough=0.6, vary=0.08)
    if k.lod == 2:
        with k.use("post"):
            frustum4(k, 0.12, 0.10, 0, 3.95, 3, 90)
        with k.use("glass"):
            frustum4(k, 0.14, 0.56, 3.92, 4.26)
        with k.use("hat"):
            frustum4(k, 0.56, 0.1, 4.26, 4.36)
        return
    with k.use("post"):
        k.lathe([(0.11, 0), (0.11, 0.02), (0.055, 0.03), (0.055, 0.95), (0.04, 1.0), (0.036, 3.80)] if not k.lod else [(0.055, 0), (0.055, 0.95), (0.038, 1.0), (0.036, 3.8)], 10)
        k.lathe([(0.036, 3.775), (0.075, 3.79), (0.075, 3.90), (0.080, 3.92)], 12)
        if not k.lod:
            k.box(0.075, 0.015, 0.26, 0, 0.055, 0.45, bottom=True)
    with k.use("glass"):
        k.lathe([(0.078, 3.915), (0.16, 3.98), (0.262, 4.13), (0.30, 4.26)], 16, crease=80)
    with k.use("hat"):
        k.lathe([(0.296, 4.25), (0.33, 4.25), (0.335, 4.275), (0.28, 4.32), (0.12, 4.375), (0, 4.39)], 16, crease=50)


# ---- lamps on wires, walls and in the ground ----
def lamp_wire(k):
    """Hat lamp in the middle of a wire over the street, with the scrolls that some inner streets have.  The wire runs along x at WIRE metres above the light."""
    k.material("iron", "#3c4343", rough=0.5, vary=0.06)
    k.material("pale", "#c3c5c0", rough=0.45, vary=0.05)
    k.material("glass", "#c6c8c2", rough=0.2, kind="light", tint=True, lit=1.8)
    z, s = 7.5, 1.05
    hat_lamp(k, z, s)
    if k.lod == 2:
        return
    w = z + WIRE
    with k.use("pale"), k.nocollide():
        k.beam((-0.95, 0, w), (0.95, 0, w), 0.012, 0.035)
        for sx in (1, -1):
            line = lambda pts: [(sx * o, 0, u) for o, u in pts]
            bar(k, line(curve([(0.05, z + 0.44), (0.10, w - 0.05), (0.22, w - 0.09), (0.40, w - 0.055), (0.62, w - 0.075), (0.80, w - 0.03)], 2)), 0.010, 4)
            if not k.lod:
                bar(k, line(spiral(0.16, w - 0.115, 0.055, 0.015, 60, -330, 9)), 0.009, 4)
                bar(k, line(spiral(0.86, w - 0.055, 0.05, 0.012, 150, 500, 8)), 0.008, 4)
        k.lathe([(0.02, z + 0.42), (0.032, w - 0.05), (0.032, w + 0.05), (0, w + 0.07)], 8)


WIRE = 0.60


def lamp_wall(k):
    """Hat lamp on a bent tube from a wall at y = 0.8."""
    k.material("iron", "#33393a", rough=0.5, vary=0.06)
    k.material("pale", "#c3c5c0", rough=0.45, vary=0.05)
    k.material("glass", "#c6c8c2", rough=0.2, kind="light", tint=True, lit=1.8)
    z, wall, s = 5.5, 0.8, 0.95
    hat_lamp(k, z, s)
    with k.use("iron"), k.nocollide():
        if k.lod == 2:
            stick(k, (0, 0, z + 0.45), (0, wall, z + 0.2), 0.08)
            return
        bar(k, [(0, o, u) for o, u in curve([(0, z + 0.38), (0.01, z + 0.50), (0.12, z + 0.60), (0.32, z + 0.55), (0.60, z + 0.30), (wall, z + 0.14)], 3)], 0.022, 7)
        k.box(0.12, 0.015, 0.40, 0, wall - 0.008, z - 0.02, bottom=True)
        bar(k, [(0, o, u) for o, u in curve([(wall - 0.01, z + 0.02), (0.62, z + 0.06), (0.52, z + 0.20), (0.50, z + 0.38)], 2)], 0.012, 5)


def lamp_low(k):
    k.material("post", "#4d5355", rough=0.5, metal=0.2, vary=0.06)
    k.material("glass", "#dcdeda", rough=0.35, kind="light", tint=True, lit=1.6)
    if k.lod == 2:
        with k.use("post"):
            frustum4(k, 0.15, 0.15, 0, 0.66, 3); frustum4(k, 0.15, 0.13, 0.8, 0.9, top=True)
        with k.use("glass"):
            frustum4(k, 0.13, 0.13, 0.66, 0.8)
        return
    with k.use("post"):
        k.lathe([(0.075, 0), (0.075, 0.66), (0.06, 0.66)], 12)
        k.lathe([(0.06, 0.80), (0.082, 0.80), (0.082, 0.87), (0.06, 0.895), (0, 0.9)], 12)
        if not k.lod:
            k.lathe([(0.11, 0), (0.11, 0.012), (0.076, 0.016)], 12)
            for _ in k.ring(4, 0.068, 45):
                k.box(0.012, 0.012, 0.16, 0, 0, 0.65, top=False)
    with k.use("glass"):
        k.lathe([(0.062, 0.655), (0.062, 0.805)], 12)


KINDS = [lamp_mast, lamp_mast_ornate, lamp_four_arms, lamp_mast_old, lamp_double, lamp_high, lamp_pole, lamp_park, lamp_park_globe, lamp_candelabra, lamp_candelabra_large, lamp_wire, lamp_wall_lantern, lamp_wall, lamp_low]


def main(kinds, infos=None, refine=True):
    """Exports all kinds of a file, or those named on the command line.  refine=False: the kit does not split long faces where the baked light changes; for thin bars that only
    costs triangles (a lattice tower would have 10,000 in place of 3,200)."""
    if not refine:
        kit.kit.REFINE = [None, None, None]
    chosen = sys.argv[1:] or [f.__name__ for f in kinds]
    names = {f.__name__: f for f in kinds}
    for n in chosen:
        if n not in names:
            raise SystemExit(f"{n}: unknown kind, choose from {', '.join(names)}")
        export(n, names[n], group="props", rays=RAYS, info=(infos or {}).get(n))


if __name__ == "__main__":
    main(KINDS)
