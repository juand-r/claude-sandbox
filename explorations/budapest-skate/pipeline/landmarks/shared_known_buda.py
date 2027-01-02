"""Parts that the landmarks of Buda from round 6 share (hilton_budapest, old_town_hall, capuchin_church and the others that name this file).

All functions take the kit `k` first and draw in its current frame. "Wall frame": x along the wall, z up, the outside is -y, the wall face lies in y = 0.
They look after the levels of detail themselves.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

import shared_14 as s14
import shared_4 as s4
import shared_group8 as s8
from kit.kit import _earcut, _parts, arched, as_poly


def crescent(x, z, w, sag, t, n=7):
    """Outline of a hanging garland: between two points w apart, sag deep, t thick in the middle."""
    q = np.linspace(-1, 1, n)
    low = [(x + a * w / 2, z - sag * (1 - a * a) - t * (0.25 + 0.75 * (1 - a * a))) for a in q]
    return Polygon(low + [(x + a * w / 2, z - sag * (1 - a * a)) for a in q[::-1]])


def garland(k, x, z, w, sag=0.35, t=0.16, d=0.1, ends=0.0, n=7):
    """Garland of stucco on a wall, with hanging ends of the given length. Only at the nearest level."""
    if k.lod:
        return
    s8.relief(k, crescent(x, z, w, sag, t, n), d)
    for s in (-1, 1) if ends else ():
        a = x + s * w / 2
        s8.relief(k, Polygon([(a - t * 0.45, z - ends), (a + t * 0.45, z - ends), (a + t * 0.3, z + t * 0.3), (a - t * 0.3, z + t * 0.3)]), d)


def ionic(k, w, h, d, drop=True):
    """Capital of a flat pillar with two volutes and a garland between them; stands on z = 0 in the middle of the pillar."""
    if k.lod == 2:
        return
    s8.block(k, -w * 0.5, w * 0.5, 0, h * 0.5, d)
    s8.block(k, -w * 0.6, w * 0.6, h * 0.5, h * 0.82, d * 1.5)
    s8.block(k, -w * 0.74, w * 0.74, h * 0.82, h, d * 1.9)
    if k.lod:
        return
    r = h * 0.27
    for s in (-1, 1):
        s8.relief(k, Polygon([(s * w * 0.6 + r * math.cos(a), h * 0.56 + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]), d * 2.1)
    if drop:
        s8.relief(k, crescent(0, h * 0.5, w * 0.86, h * 0.4, h * 0.16, 7), d * 1.8)


def pillar(k, x, z0, z1, w, d, cap=0.0, back=1.35, foot=0.5):
    """Flat pillar on a wider flat strip, with a foot and an ionic capital of height `cap`."""
    if k.lod == 2:
        return
    s8.block(k, x - w * back / 2, x + w * back / 2, z0, z1, d * 0.45)
    s8.block(k, x - w / 2, x + w / 2, z0, z1 - cap * 0.9, d)
    if foot:
        s8.block(k, x - w * back / 2 - 0.06, x + w * back / 2 + 0.06, z0, z0 + foot, d + 0.05)
        s8.strip(k, w * back + 0.24, x, z0 + foot, 0.16, d + 0.13)
    if cap:
        with k.at(x, 0, z1 - cap):
            ionic(k, w, cap, d + 0.04)


def panel(k, x0, x1, z0, z1, w=0.07, d=0.04):
    """Thin raised frame of plaster round a field of the wall."""
    if k.lod or x1 - x0 < 3 * w or z1 - z0 < 3 * w:
        return
    s8.relief(k, s8.box_poly(x0, z0, x1, z1).difference(s8.box_poly(x0 + w, z0 + w, x1 - w, z1 - w)), d)


def eaves(k, path, out, h, z, closed=False, kind="classic"):
    """Main cornice below a roof. The kit leaves out cornices at the farthest level; there one sloping band and a lid keep the underside of the roof closed."""
    if k.lod < 2:
        k.cornice(path, out, h, z, closed, kind)
        return
    p = np.asarray(path, float)
    n = len(p)
    normal = lambda i: np.array([(p[(i + 1) % n] - p[i])[1], -(p[(i + 1) % n] - p[i])[0]]) / np.linalg.norm(p[(i + 1) % n] - p[i])
    q = []
    for i in range(n):                                                        # corners moved out, mitred
        sides = [normal(i - 1 if i else n - 1)] if closed or i > 0 else []
        sides += [normal(i)] if closed or i < n - 1 else []
        m = sum(sides) / len(sides)
        q.append(p[i] + out * m / (m @ m))
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        k.face([(*p[i], z), (*p[j], z), (*q[j], z + h), (*q[i], z + h)])
        k.face([(*q[i], z + h), (*q[j], z + h), (*p[j], z + h), (*p[i], z + h)])


def soffit(k, path, d, z):
    """Board over the brackets of a cornice, seen from below between them and from above beside the cornice."""
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L:
            k.face([(0, -d, 0), (L, -d, 0), (L, 0, 0), (0, 0, 0)])
            k.face([(0, 0, -0.01), (L, 0, -0.01), (L, -d, -0.01), (0, -d, -0.01)])


def arc_line(x, z, half, rise, n=8, wings=()):
    """Points (x, z) of a flat arch with its foot points at x - half and x + half on the height z. wings: x where a level piece starts and ends."""
    r = (half * half + rise * rise) / (2 * rise)
    a = math.asin(min(1.0, half / r)) if rise <= half else math.pi - math.asin(half / r)
    q = [(x + r * math.sin(t), z + rise - r + r * math.cos(t)) for t in np.linspace(-a, a, n + 1)]
    return ([(wings[0], z)] if wings else []) + q + ([(wings[1], z)] if wings else [])


def balcony(k, x, z0, z1, w, out=0.28, n=5):
    """Low balustrade before a window: slab, rail and n small posts between two end posts."""
    if k.lod == 2:
        return
    s8.block(k, x - w / 2 - 0.1, x + w / 2 + 0.1, z0, z0 + 0.16, out)
    s8.block(k, x - w / 2 - 0.1, x + w / 2 + 0.1, z1 - 0.16, z1, out)
    for s in (-1, 1):
        s8.block(k, x + s * w / 2 - 0.12, x + s * w / 2 + 0.12, z0 + 0.16, z1 - 0.16, out - 0.04)
    if k.lod == 0:
        h = z1 - z0 - 0.32
        for i in range(n):
            k.lathe([(0.075, 0), (0.05, 0.1 * h), (0.105, 0.34 * h), (0.045, 0.74 * h), (0.08, h)], 6, x + (i - (n - 1) / 2) * (w - 0.3) / n, -out + 0.14, z0 + 0.16, crease=80)


def round_top(k, x, z, w, h, fill="window"):
    """Opening with a half round head, x in the middle; at the farthest level the head has four corners only."""
    if k.lod < 2:
        return arched(x, z, w, h, fill)
    r = w / 2
    return (Polygon([(x - r, z), (x + r, z), (x + r, z + h - r), (x + r * 0.5, z + h - r * 0.1), (x - r * 0.5, z + h - r * 0.1), (x - r, z + h - r)]), fill)


def plate(k, x0, x1, z0, z1, d):
    """Flat pillar or band: a block near by, only its front at the farthest level."""
    if k.lod < 2:
        s8.block(k, x0, x1, z0, z1, d)
    else:
        k.face([(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)])


def field(k, poly, d):
    """Coloured field a little in front of the wall; at the farthest level without its edges."""
    if k.lod < 2:
        s8.relief(k, poly, d)
    else:
        s14.sheet(k, poly, -d)


def storey(k, h, z0, z1, op, cap, outline, wall, trim, white=None, rail=None, w=0.95, louvre="louvre", cap_h=0.9, gap=0.0, caps=None, inset=0.0):
    """One side of a storey of a baroque tower, seen from outside, y = 0 is the wall: opening `op`, ionic pillars at both corners up to `cap`, plain band up to z1.
    h: half width; rail: (from, to) of a small balustrade; white: material of the window frame; gap: half width of the hole in the
    upper band for a clock; caps: material of the capitals, else trim; inset: how far the pillars stand from the corner, where the wall shows as a narrow strip."""
    with k.use(wall):
        k.wall(1, 1, [op], 0.3, outline=outline, glass=louvre, reveal=white or trim)
    e = 0.18 if k.lod == 2 else 0.0                                           # flat plates have to meet at the corners
    with k.use(trim):
        for s in (-1, 1):
            x = s * (h - inset - w / 2)
            plate(k, x - w / 2 - e * (s < 0) * (not inset), x + w / 2 + e * (s > 0) * (not inset), z0, cap, 0.18)
            if k.lod < 2:
                s8.block(k, x - w / 2, x + w / 2, z0, z0 + 0.4, 0.25)
                with k.use(caps or trim), k.at(x, 0, cap - cap_h):
                    volutes(k, w * 0.8, cap_h, 0.2, ring=8)
        for a, b in ((-h - e, -gap), (gap, h + e)) if gap else ((-h - e, h + e),):
            plate(k, a, b, cap, z1, 0.14 if k.lod < 2 else 0.18)
    with k.use(white or trim):
        s8.frame(k, op, 0.3, 0.1)
        if rail:
            balcony(k, 0, *rail, 2.2, 0.32)
        if k.lod == 0:
            top = op[0].bounds[3]
            s8.relief(k, Polygon([(-0.15, top - 0.05), (0.15, top - 0.05), (0.24, top + 0.42), (-0.24, top + 0.42)]), 0.18)


def step(k, x0, x1, z, height, out, e=0.17):
    """Piece of a main cornice that steps forward by e over a pillar between x0 and x1, with its mitred ends; z, height and out as in the cornice itself."""
    if k.lod == 0:
        k.cornice([(x0, 0.0), (x0, -e), (x1, -e), (x1, 0.0)], out, height, z)


def breaks(k, h, w, z, height, out, inset=0.0, e=0.15):
    """The cornice of one side of a tower steps forward over its two corner pillars; further numbers as in storey()."""
    for s in (-1, 1):
        x = s * (h - inset - w / 2)
        step(k, x - w / 2 - 0.04, x + w / 2 + 0.04, z, height, out, e)


def clock_cornice(k, h, z, height, out, half, rise, lid="copper"):
    """Main cornice of a tower that rises in an arch over a clock, for one side; lid: material of the small round roof behind it."""
    if k.lod == 2:                                                            # one sloping band; the moulding would be left out as too small
        low = arc_line(0, z, half, rise, 4, wings=(-h, h))
        high = [(p[0] + out * np.sign(p[0]) * (abs(p[0]) == h), p[1] + height) for p in low]
        for i in range(len(low) - 1):
            k.face([(low[i][0], 0, low[i][1]), (low[i + 1][0], 0, low[i + 1][1]), (high[i + 1][0], -out, high[i + 1][1]), (high[i][0], -out, high[i][1])])
    curve = arc_line(0, z, half, rise, (10, 6, 4)[k.lod], wings=(-h - out + 0.02, h + out - 0.02))
    full = [(0, 0), (0.3, 0.05), (0.35, 0.27), (0.84, 0.45), (0.9, 0.7), (1.0, 0.95), (0, 1.03)]
    if k.lod < 2:
        pr = [(a * out, b * height) for a, b in (full if k.lod == 0 else [(0, 0), (1, 0.45), (1, 0.95), (0, 1.0)])]
        s14.moulding(k, curve, pr)
        for s in (-1, 1):                                                     # close both ends, they show at the corners of the tower
            q = [(s * (h + out - 0.02), -a, z + b) for a, b in pr[-1:] + pr[:-1]]    # from the inner upper corner every point is in sight
            k.face(q if s < 0 else q[::-1])
    with k.use(lid):
        q = arc_line(0, z + height * 0.93, half + height * 0.1, rise, 6 if k.lod < 2 else 4)
        for p, r in zip(q[:-1], q[1:]):
            k.face([(p[0], -out * 0.9, p[1]), (r[0], -out * 0.9, r[1]), (r[0], h * 0.45, r[1]), (p[0], h * 0.45, p[1])])
        for s in (-1, 1):
            a, b = s * (h + out - 0.03), s * (half + 0.45)
            run = abs(a) - abs(b)                                             # the lids of two sides meet on the diagonal
            q = [(a, -out + 0.03, z + height * 0.96), (b, -out + 0.03, z + height * 0.96), (b, -out + 0.03 + run, z + height * 0.96 + run * 0.45)]
            k.face(q if s < 0 else [q[1], q[0], q[2]])


def saint(k, x, z, h=2.0, y=0.05, foot=0.4, pose="robe", stone="statue", tris=560, more=()):
    """Statue on a small block, for niches; more: what it carries, see figure()."""
    if k.lod == 2:
        return
    with k.use(stone), k.nocollide():
        k.box(0.42 * h, 0.26 * h, foot, x, y, z)
        figure(k, h, x, y, z + foot, 0, pose, [*CLOAK, *more], 0.055, tris)


def hollow(k, x, z, w, h, mat="shadow"):
    """Niche behind an opening of the same measures, with a dark plate behind it for the fine slits at its edge."""
    if k.lod == 2:
        return
    s8.niche(k, x, z, w, h, mat)
    with k.use(mat), k.at(0, w / 2 + 0.03, 0):
        k.face([(x - w * 0.6, 0, z - 0.05), (x + w * 0.6, 0, z - 0.05), (x + w * 0.6, 0, z + h + 0.1), (x - w * 0.6, 0, z + h + 0.1)])
    with k.use(mat):
        k.flat([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, w / 2 + 0.03), (x - w / 2, w / 2 + 0.03)], z - 0.005)


def shield(k, x, z, r):
    """Oval shield between scrolls, with a small crown; r: half height of the shield. Near by the rounded one of cartouche()."""
    if k.lod == 0:
        cartouche(k, x, z, r, 0.34, True)
        return
    s8.relief(k, Polygon([(x + 0.72 * r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]), 0.34)
    for s in (-1, 1):
        for dx, dz, q in ((0.95, 0.62, 0.36), (0.85, -0.5, 0.3), (1.35, 0.1, 0.22)):
            s8.relief(k, Polygon(s4.circle(x + s * dx * r, z + dz * r, q * r, 6)), 0.2)
        s8.relief(k, Polygon([(x, z - 1.05 * r), (x + s * 0.9 * r, z - 0.62 * r), (x + s * 1.5 * r, z - 1.0 * r), (x + s * 0.7 * r, z - 1.25 * r)]), 0.14)
    s8.relief(k, Polygon([(x - 0.4 * r, z + 1.0 * r), (x + 0.4 * r, z + 1.0 * r), (x + 0.55 * r, z + 1.5 * r), (x, z + 1.35 * r), (x - 0.55 * r, z + 1.5 * r)]), 0.26)


# ---- ornament with a rounded surface (added when the houses were looked at from the opposite pavement) -----------------------------------------
# A flat cut-out with straight edges catches no light and reads as cardboard. These parts have a ridge or a hump in the middle and normals that run round it.

def stroke(k, pts, w, d, y=0.0, taper=(0.35, 1.0, 0.3)):
    """Rounded moulding along a line of points (x, z) on a wall: w half width, d how far its ridge stands out. taper: share of the width at the start, in the middle and at the end.
    Four triangles a piece. For scrolls, festoons, stems and the rims of cartouches."""
    if k.lod:
        return
    p = np.asarray(pts, float)
    n = len(p)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    side = np.column_stack([-t[:, 1], t[:, 0]])
    q = np.linspace(0, 1, n)
    f = np.interp(q, [0, 0.5, 1], taper)[:, None] * w
    a, b = p + side * f, p - side * f
    v = np.concatenate([np.column_stack([a[:, 0], np.full(n, y), a[:, 1]]), np.column_stack([p[:, 0], y - d * (0.45 + 0.55 * f[:, 0] / w), p[:, 1]]), np.column_stack([b[:, 0], np.full(n, y), b[:, 1]])])
    tri = []
    for i in range(n - 1):
        for r in (0, n):                                                      # a - ridge, ridge - b
            tri += [[r + i, r + n + i, r + n + i + 1], [r + i, r + n + i + 1, r + i + 1]]
    s8.smooth(k, v, tri)


def boss(k, pts, d, y=0.0, rim=0.0, at=None):
    """Shape with a hump: its outline (counter-clockwise, x, z) lies on the wall or `rim` in front of it, its middle stands out by d. For shields, leaves, rosettes."""
    if k.lod:
        return
    p = np.asarray(pts, float)
    n = len(p)
    c = p.mean(0) if at is None else np.asarray(at, float)
    v = np.array([[c[0], y - d, c[1]], *[[q[0], y - rim, q[1]] for q in p], *([[q[0], y, q[1]] for q in p] if rim else [])])
    tri = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    if rim:
        tri += [t for i in range(n) for j in [(i + 1) % n] for t in ([1 + i, 1 + n + i, 1 + n + j], [1 + i, 1 + n + j, 1 + j])]
    s8.smooth(k, v, tri)


def scroll(x, z, r, turns=1.1, start=90, way=1, tail=None, n=9):
    """Points of a spiral round (x, z): from radius r inwards; tail: a point where the line comes from. way: 1 left round, -1 right round."""
    a = np.radians(start) + way * np.linspace(0, 2 * math.pi * turns, n)
    q = r * np.linspace(1, 0.22, n)
    pts = [(x + s * math.cos(t), z + s * math.sin(t)) for s, t in zip(q, a)]
    return ([tail] if tail else []) + pts


def swag(k, x, z, w, sag=0.35, t=0.09, d=0.1, ends=0.0, n=7, y=0.0):
    """Festoon as a rounded moulding, with knots at both ends and hanging ends of the given length."""
    if k.lod:
        return
    q = np.linspace(-1, 1, n)
    stroke(k, [(x + a * w / 2, z - sag * (1 - a * a)) for a in q], t, d, y, (0.5, 1.25, 0.5))
    for s in (-1, 1):
        a = x + s * w / 2
        boss(k, [(a + t * 1.2 * math.cos(u), z + t * 1.2 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 7)[:-1]], d * 1.2, y)
        if ends:
            stroke(k, [(a, z), (a, z - ends * 0.5), (a + s * t * 0.3, z - ends)], t * 0.8, d * 0.8, y, (0.5, 1.2, 0.25))


def oval(x, z, rx, rz, n=10, turn=0.0):
    return [(x + rx * math.cos(a + turn), z + rz * math.sin(a + turn)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]


def cartouche(k, x, z, r, d=0.22, crown=False, y=0.0, wide=1.0):
    """Oval shield between four scrolls, a leaf on top and a drop below; r: half height of the shield."""
    if k.lod == 2:
        return
    if k.lod:
        s8.relief(k, Polygon(oval(x, z, 0.9 * r * wide, 1.1 * r, 6)), d * 0.8, y)
        return
    boss(k, oval(x, z, 0.62 * r * wide, 0.82 * r), d * 0.66, y, d * 0.45)                       # a flat hump: a high one looks like an egg
    if r > 0.5:                                                               # raised rim, a crossbar and a pale as on a coat of arms
        stroke(k, [*oval(x, z, 0.62 * r * wide, 0.82 * r, 12), (x + 0.62 * r * wide, z)], 0.09 * r, d * 0.3, y - d * 0.42, (1, 1, 1))
        stroke(k, [(x - 0.5 * r * wide, z + 0.12 * r), (x + 0.5 * r * wide, z + 0.12 * r)], 0.07 * r, d * 0.16, y - d * 0.58, (1, 1, 1))
        stroke(k, [(x, z + 0.1 * r), (x, z - 0.72 * r)], 0.07 * r, d * 0.16, y - d * 0.58, (1, 1, 1))
    for s in (-1, 1):
        g = lambda pts: [(x + s * a * r * wide, z + b * r) for a, b in pts]
        stroke(k, g([(0.1, 1.12), (0.55, 1.2), (0.95, 0.9), (0.98, 0.45), (0.74, 0.3), (0.62, 0.52)]), 0.15 * r, d * 0.9, y)
        stroke(k, g([(0.74, 0.25), (1.12, 0.02), (1.08, -0.5), (0.7, -0.88), (0.3, -1.02)]), 0.14 * r, d * 0.75, y)
        stroke(k, g([(0.35, -1.05), (0.9, -1.15), (1.3, -0.85), (1.28, -0.5), (1.08, -0.52)]), 0.11 * r, d * 0.6, y)
    boss(k, [(x - 0.3 * r, z + 1.0 * r), (x + 0.3 * r, z + 1.0 * r), (x + 0.42 * r, z + 1.45 * r), (x, z + 1.75 * r), (x - 0.42 * r, z + 1.45 * r)], d * 1.1, y)
    boss(k, [(x, z - 1.75 * r), (x + 0.22 * r, z - 1.2 * r), (x, z - 0.95 * r), (x - 0.22 * r, z - 1.2 * r)], d * 0.8, y)
    if crown:
        s8.block(k, x - 0.45 * r, x + 0.45 * r, z + 1.55 * r, z + 1.75 * r, d, y)
        for a in (-0.42, -0.14, 0.14, 0.42):
            boss(k, [(x + (a - 0.13) * r, z + 1.75 * r), (x + (a + 0.13) * r, z + 1.75 * r), (x + a * r * 1.1, z + 2.15 * r)], d, y, d * 0.5)


def palmette(k, x, z, r, d=0.1, n=5, y=0.0, spread=150):
    """Fan of leaves that stands on (x, z)."""
    if k.lod:
        return
    for i in range(n):
        a = math.radians(90 + spread * (i / (n - 1) - 0.5))
        u = r * (1.0 - 0.35 * abs(i / (n - 1) - 0.5) * 2)
        c, s = math.cos(a), math.sin(a)
        boss(k, [(x, z), (x + u * 0.6 * c + 0.16 * r * s, z + u * 0.6 * s - 0.16 * r * c), (x + u * c, z + u * s), (x + u * 0.6 * c - 0.16 * r * s, z + u * 0.6 * s + 0.16 * r * c)], d, y)


def volutes(k, w, h, d, drop=True, ring=10):
    """Ionic capital with real spirals for a flat pillar; stands on z = 0 in the middle of the pillar. Costs about 150 triangles; further away the plain one of ionic()."""
    if k.lod:
        ionic(k, w, h, d, drop=False)
        return
    s8.block(k, -w * 0.5, w * 0.5, 0, h * 0.5, d)
    s8.block(k, -w * 0.56, w * 0.56, h * 0.5, h * 0.84, d * 1.45)
    s8.strip(k, w * 1.5, 0, h * 0.84, h * 0.16, d * 2.1, ((0.72, 0), (0.85, 0.35), (1, 0.5), (1, 1)))
    r = h * 0.29
    for s in (-1, 1):
        x = s * w * 0.58
        s8.relief(k, Polygon(oval(x, h * 0.55, r, r, ring)), d * 1.7)
        stroke(k, scroll(x, h * 0.55, r * 0.86, 1.25, 90, -s, None, 8), r * 0.2, d * 0.55, -d * 1.7, (1, 0.8, 0.9))
    boss(k, oval(0, h * 0.66, w * 0.2, h * 0.13, 6), d * 0.8, -d * 1.45)
    if drop:
        swag(k, 0, h * 0.42, w * 0.9, h * 0.42, h * 0.085, d * 0.9, 0, 6, -d)


# ---- windows whose frames fit ---------------------------------------------------------------------------------------------------------------

def capping(k, path, out, z, closed=False, mat="sheet"):
    """Edge of the sheet metal that covers a ledge: a thin dark line along the front of a cornice whose top lies at z."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        k.sweep([(out - 0.06, 0.0), (out + 0.03, 0.0), (out + 0.03, 0.045), (out - 0.06, 0.06)], path, closed=closed, z=z)


def lightning(k, points, h=1.4, mat="iron"):
    """Lightning rods that stand on the points (x, y, z)."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        for x, y, z in points:
            k.beam((x, y, z), (x, y, z + h), 0.035)


def lantern(k, x, z, y=0.0, mat="iron"):
    """Small lantern on an iron arm at a wall."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        k.beam((x, y, z + 0.1), (x, y - 0.42, z + 0.16), 0.035)
        with k.at(x, y - 0.42, z):
            k.pyramid([(-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13)], 0.14, 0.0)
            k.flat([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], -0.3, up=False)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k.beam((a * 0.1, b * 0.1, 0.0), (a * 0.07, b * 0.07, -0.3), 0.022)


def crucified(k, h, x, y, z, res=0.04, tris=620):
    """Body on a cross, arms stretched upwards to both sides; h: from the feet to the head, z: height of the feet."""
    if k.lod == 2:
        return
    a = [(-0.03, -0.04, 1.62, 0.09, 0.1, 0.13), (0, 0, 1.25, 0.15, 0.1, 0.24), (0, 0, 1.0, 0.13, 0.09, 0.16), (0, -0.02, 0.86, 0.17, 0.12, 0.11), ("cap", 0.16, 0, 0.84, 0.2, 0, 0.6, 0.06, 0.03)]
    a += [("cap", s * 0.13, 0, 1.4, s * 0.38, 0.02, 1.56, 0.055, 0.045) for s in (-1, 1)] + [("cap", s * 0.38, 0.02, 1.56, s * 0.66, 0.02, 1.78, 0.045, 0.03) for s in (-1, 1)]
    a += [("cap", s * 0.08, 0, 0.8, s * 0.05 + 0.03, -0.06, 0.44, 0.085, 0.06) for s in (-1, 1)] + [("cap", s * 0.05 + 0.03, -0.06, 0.44, s * 0.02, 0.0, 0.05, 0.06, 0.04) for s in (-1, 1)]
    with k.at(x, y, z, scale=h / 1.75), k.nocollide():
        k.blobs(a, res, 0.35, tris)


def calm_walls(k, ring=0.6):
    """From here on k.wall() cuts a box round every opening out of its wall. The corners of an opening lie under its frame and see little sky; in a wall of few long triangles
    that darkness runs as spikes up to the next ledge. With the box it ends beside the frame."""
    plain = k.wall

    def wall(w, h, openings=(), depth=0.25, x=0, z=0, outline=None, **kw):
        poly = outline if isinstance(outline, shapely.Geometry) else as_poly(outline) if outline is not None else shapely.box(x, z, x + w, z + h)
        boxes = [shapely.box(*(np.array(o[0].bounds) + [-ring, -ring, ring, ring])) for o in openings] if k.lod < 2 else []
        boxes = shapely.union_all(boxes).intersection(poly) if boxes else Polygon()
        for part in [*_parts(boxes), *_parts(poly.difference(boxes))]:
            plain(1, 1, [o for o in openings if o[0].intersection(part).area > 1e-6], depth, outline=part, **kw)
    k.wall = wall


def glaze(k, op, y=0.22, mat="glass"):
    """Glass of an opening at the depth y, a window of its own: the shader draws frame, panes and what hangs behind them from its true size (kit/windows.py)."""
    poly = op[0] if isinstance(op, tuple) else op
    with k.use(mat):
        number = k.rng.random()
        for q in _parts(poly):
            v, f = _earcut(q)
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v - poly.bounds[:2], aux=number)


def pierced(k, ops, depth=0.22, mat="glass"):
    """-> openings for k.wall as plain holes; the glass of those with the filling "window" is made here. For walls whose windows have glass of several materials."""
    out = []
    for o in ops:
        if o[1] == "window":
            b = o[0].bounds
            if k.small(b[2] - b[0], b[3] - b[1], 1e3) and not (k.lod < 2 and o[0].area > 0.4):
                continue
            glaze(k, o, depth if depth >= k.min * 0.6 else 0.0, mat)
            out.append((o[0], "open"))
        else:
            out.append(o)
    return out


def sash(k, op, y, mat, w=0.1, d=0.06, mullions=(), transoms=()):
    """Wooden frame inside an opening, in front of its glass at the depth y: strip along the edge, upright posts at `mullions` (x) and cross bars at `transoms` (z)."""
    if k.lod:
        return
    p = op[0] if isinstance(op, tuple) else op
    x0, z0, x1, z1 = p.bounds
    if p.area < 0.05 or min(x1 - x0, z1 - z0) < 3 * w:
        return
    bars = [p.difference(p.buffer(-w, join_style="mitre"))] + [shapely.box(x - w / 2, z0, x + w / 2, z1).intersection(p) for x in mullions] + [shapely.box(x0, z - w / 2, x1, z + w / 2).intersection(p) for z in transoms]
    with k.use(mat):
        if d:
            s8.relief(k, shapely.union_all(bars), d, y)
        else:                                                                 # flat, half the triangles
            s14.sheet(k, shapely.union_all(bars), y)


def console(k, x, z, w, h, d, leaf=True):
    """Bracket in the shape of an S: from the wall at z up to h above it, where it stands out by d; a leaf on its front. About 40 triangles; further away a block."""
    if k.lod == 2:
        return
    if k.lod:
        s8.block(k, x - w / 2, x + w / 2, z + h * 0.45, z + h, d * 0.7)
        return
    q = [(0, 0), (0.16, 0.03), (0.3, 0.16), (0.34, 0.34), (0.5, 0.5), (0.8, 0.58), (0.98, 0.7), (1, 0.86), (0.96, 1.0)]
    q = [(-a * d, z + b * h) for a, b in q]
    for s in (-1, 1):
        v = np.array([[x + s * w / 2, y, t] for y, t in q + [(0, z + h)]])
        tri = [[len(q), i, i + 1] for i in range(len(q) - 1)]
        k.mesh(v, tri if s < 0 else [t[::-1] for t in tri])
    s8.smooth(k, [[x + s * w / 2, y, t] for y, t in q for s in (-1, 1)], [t for i in range(0, 2 * len(q) - 2, 2) for t in ([i, i + 1, i + 3], [i, i + 3, i + 2])])
    if leaf:
        boss(k, [(x - w * 0.42, z + h * 0.9), (x - w * 0.3, z + h * 0.66), (x, z + h * 0.56), (x + w * 0.3, z + h * 0.66), (x + w * 0.42, z + h * 0.9)], 0.07, -d * 0.97)


def sill_rail(k, x, z0, z1, w, out, n=0):
    """Small balustrade below a window: slab, rail and n posts with four sides; n = 0: a closed panel."""
    if k.lod == 2:
        return
    if k.lod or not n:
        s8.block(k, x - w / 2, x + w / 2, z0, z1, out * 0.7)
        return
    s8.block(k, x - w / 2 - 0.08, x + w / 2 + 0.08, z0, z0 + 0.14, out); s8.block(k, x - w / 2 - 0.08, x + w / 2 + 0.08, z1 - 0.14, z1, out)
    for s in (-1, 1):
        s8.block(k, x + s * (w / 2 - 0.1) - 0.1, x + s * (w / 2 - 0.1) + 0.1, z0 + 0.14, z1 - 0.14, out - 0.04)
    for i in range(n):
        k.lathe([(0.06, z0 + 0.14), (0.11, z0 + 0.14 + (z1 - z0 - 0.28) * 0.35), (0.05, z1 - 0.14)], 4, x + (i - (n - 1) / 2) * (w - 0.4) / n, -out + 0.12, crease=80)


def window_wall(k, ops, outline, mat, depth=0.28, flat=False):
    """Wall with windows that have glass of their own; at the farthest level, and always with flat, plates before a closed wall."""
    with k.use(mat):
        if k.lod < 2 and not flat:
            high = [o for o in ops if o[1] == "window"]
            k.wall(1, 1, pierced(k, high, depth) + [o for o in ops if o[1] != "window"], depth, outline=outline, glass="dark", door="dark", reveal="trim")
        else:
            s14.sheet(k, outline, 0.0)
            for o in ops:
                if o[1] == "window" and o[0].area > 1.5:
                    glaze(k, o, -0.04)


def wall_flag(k, x, z, way=0, europe=False):
    """Flag of Hungary, or of the European Union with its ring of stars, on a slanting pole in an iron holder at a wall. The cloth hangs from the upper half of the pole: its stripes fall downwards, red from the tip, green nearest to the wall. Wall frame."""
    a, b = np.array([x, -0.35, z]), np.array([x + 0.25 * way, -2.6, z + 2.9])
    with k.nocollide():
        with k.use("iron"):
            k.beam(a, b, 0.055 if k.lod == 0 else 0.1)
            if k.lod == 0:
                k.beam((x, 0, z - 0.25), (x, -0.42, z + 0.05), 0.06)
                for s in (-1, 1):
                    k.tube([(x, -0.06, z + 0.3), (x + s * 0.25, -0.1, z + 0.42), (x + s * 0.3, -0.12, z + 0.15), (x + s * 0.12, -0.1, z + 0.1), (x + s * 0.2, -0.08, z - 0.3), (x, -0.06, z - 0.75)], 0.03, 4, caps=False)
        down, across = (6, 2) if k.lod == 0 else (2, 1)

        def cloth(u, t):                                           # u: 0 red edge at the tip, 1 green edge; t: 0 at the pole, 1 free end
            p = b + (a - b) * (0.02 + 0.5 * u)
            fold = 0.16 * math.sin(7.5 * u + 2.4 * t) * t ** 0.7
            return (p[0] + way * (0.5 - u) * 0.75 * t + fold, p[1] + (0.5 - u) * 0.45 * t + 0.1 * math.sin(5 * t + 4 * u) * t, p[2] - 2.05 * t * (1 - 0.12 * u))
        for j, mat in enumerate(("blue",) * 3 if europe else ("red", "white", "green")):
            with k.use(mat):
                for c in range(across):
                    u0, u1 = (j + c / across) / 3, (j + (c + 1) / across) / 3
                    for i in range(down):
                        t0, t1 = i / down, (i + 1) / down
                        f = [cloth(u0, t0), cloth(u0, t1), cloth(u1, t1), cloth(u1, t0)]
                        k.face(f); k.face(f[::-1])
        if europe and k.lod == 0:
            with k.use("star"):
                for q in np.linspace(0, 2 * math.pi, 13)[:-1]:
                    u, t = 0.5 + 0.27 * math.cos(q), 0.45 + 0.2 * math.sin(q)
                    f = np.array([cloth(u + 0.045, t), cloth(u, t + 0.034), cloth(u - 0.045, t), cloth(u, t - 0.034)])
                    n = np.cross(f[1] - f[0], f[2] - f[0]); n *= 0.012 / np.linalg.norm(n)
                    k.face(list(f + n)); k.face(list(f - n)[::-1])


# ---- iron and gold --------------------------------------------------------------------------------------------------------------------------

def wrought_cross(k, h, x=0.0, y=0.0, z=0.0, t=0.035, mat="iron"):
    """Baroque cross of wrought iron that stands free: rays and a ring round the crossing, scrolls at the foot, buds at the ends. The same from both sides."""
    with k.use(mat), k.nocollide():
        c = z + h * 0.64
        if k.lod:
            k.beam((x, y, z), (x, y, z + h), t * 2.4); k.beam((x - h * 0.3, y, c), (x + h * 0.3, y, c), t * 2.4)
            return
        rod = lambda pts, r=t: k.tube([(x + a * h, y, z + b * h) for a, b in pts], r, 4, caps=False)
        rod([(0, 0), (0, 1.0)], t * 1.3); rod([(-0.34, 0.64), (0.34, 0.64)], t * 1.3)
        rod([(0.15 * math.cos(a), 0.64 + 0.15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)], t * 0.8)
        for s in (-1, 1):
            for u in (-1, 1):
                rod([(s * 0.03, 0.64 + u * 0.03), (s * 0.14, 0.64 + u * 0.19), (s * 0.19, 0.64 + u * 0.19), (s * 0.27, 0.64 + u * 0.29)], t * 0.8)
            rod([(0, 0.05), (s * 0.13, 0.03), (s * 0.2, 0.11), (s * 0.16, 0.2), (s * 0.08, 0.17), (s * 0.11, 0.11)], t * 0.8)
            rod([(0, 0.4), (s * 0.1, 0.33), (s * 0.13, 0.24)], t * 0.7)
        for a, b in ((0, 1.0), (-0.34, 0.64), (0.34, 0.64), (-0.27, 0.93), (0.27, 0.93), (-0.27, 0.35), (0.27, 0.35)):
            with k.at(x + a * h, y, z + b * h):
                k.pyramid([(-t * 2, 0), (0, -t * 1.6), (t * 2, 0), (0, t * 1.6)], t * 3.4); k.pyramid([(-t * 2, 0), (0, -t * 1.6), (t * 2, 0), (0, t * 1.6)][::-1], -t * 3.4)


def halo(k, x, z, r, y, mat="gold", stars=0):
    """Ring of light behind a head, or a wreath of stars."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        if stars:
            for i in range(stars):
                a = math.radians(-60 + 300 * i / (stars - 1))
                cx, cz, q = x + r * math.cos(a), z + r * math.sin(a), r * 0.2
                boss(k, [(cx + (q if j % 2 == 0 else q * 0.42) * math.cos(math.pi * j / 4), cz + (q if j % 2 == 0 else q * 0.42) * math.sin(math.pi * j / 4)) for j in range(8)], 0.02, y)
        else:
            stroke(k, [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)], r * 0.13, 0.03, y, (1, 1, 1))


WINGS = [("cap", s * 0.08, 0.1, 1.34, s * 0.4, 0.2, 1.86, 0.11, 0.05) for s in (-1, 1)] + [("cap", s * 0.38, 0.2, 1.8, s * 0.5, 0.22, 1.2, 0.1, 0.03) for s in (-1, 1)] + [("cap", s * 0.26, 0.17, 1.6, s * 0.36, 0.2, 0.98, 0.12, 0.03) for s in (-1, 1)]
CHILD = [(0.14, -0.2, 1.24, 0.09, 0.09, 0.14), (0.15, -0.21, 1.43, 0.06, 0.065, 0.075), ("cap", 0.1, -0.24, 1.2, 0.0, -0.27, 1.1, 0.04, 0.03)]
MITRE = [("cap", 0, 0, 1.76, 0, 0, 1.98, 0.1, 0.02)]


# ---- old stone ------------------------------------------------------------------------------------------------------------------------------

def masonry(k, area, mats, cell=(1.5, 0.9), seed=3, holes=(), rough=0.32, turn=3.0, y=0.0):
    """Wall of mixed stone: the area (polygon in x, z) is cut into uneven patches, and every patch gets one of the stones `mats` [(name, share)] with its own place and a small turn of the joints.
    Breaks the brick-like regularity of a single pattern. Nearest level; further away one patch of the first stone."""
    hole = shapely.union_all([h[0] if isinstance(h, tuple) else h for h in holes]) if holes else None
    def put(poly, name, a, o):
        g = poly.difference(hole) if hole is not None else poly
        c, s = math.cos(a), math.sin(a)
        with k.use(name):
            for q in _parts(g):
                v, f = _earcut(q)
                k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=np.column_stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c]) + o)
    if k.lod:
        put(area, mats[0][0], 0.0, np.zeros(2))
        return
    rng = np.random.default_rng(seed)
    x0, z0, x1, z1 = area.bounds
    nx, nz = max(1, round((x1 - x0) / cell[0])), max(1, round((z1 - z0) / cell[1]))
    gx, gz = (x1 - x0) / nx, (z1 - z0) / nz
    g = np.array([[[x0 + gx * i, z0 + gz * j] for i in range(nx + 1)] for j in range(nz + 1)])
    move = (rng.random(g.shape) - 0.5) * 2 * rough * [gx, gz]
    move[:, [0, -1], 0] = 0
    move[[0, -1], :, 1] = 0
    g += move
    names, share = [m[0] for m in mats], np.cumsum([m[1] for m in mats]) / sum(m[1] for m in mats)
    for j in range(nz):
        for i in range(nx):
            q = Polygon([g[j, i], g[j, i + 1], g[j + 1, i + 1], g[j + 1, i]])
            q = (q if q.is_valid else q.buffer(0)).intersection(area)
            if q.area > 0.01:
                put(q, names[int(np.searchsorted(share, rng.random()))], math.radians((rng.random() - 0.5) * 2 * turn), rng.random(2) * 9)


# ---- figures ---------------------------------------------------------------------------------------------------------------------------------

def mask(k, x, z, r, y=0.0, tris=150, beard=True):
    """Carved face (lion or man) on a wall; r: half its height."""
    if k.lod:
        return
    a = [(0, 0, 0.1, 0.62, 0.5, 0.78), (0, -0.52, 0.02, 0.13, 0.2, 0.26), (-0.27, -0.38, -0.06, 0.24, 0.22, 0.2), (0.27, -0.38, -0.06, 0.24, 0.22, 0.2), (0, -0.4, 0.36, 0.5, 0.2, 0.14), (-0.66, 0.05, 0.3, 0.2, 0.2, 0.34), (0.66, 0.05, 0.3, 0.2, 0.2, 0.34)]
    if beard:
        a += [(0, -0.2, -0.62, 0.36, 0.3, 0.42)]
    with k.at(x, y, z, scale=r):
        k.blobs(a, 0.11, 0.3, tris)


def figure(k, h, x=0, y=0, z=0, yaw=0, pose="robe", more=(), res=0.045, tris=520):
    """Statue of the kit with what its saint or god carries: more = shapes as in k.blobs, in the measures of a figure 1.8 m high (x right, -y to the front, z up)."""
    if k.lod == 2:
        return
    old, mesh = k.blobs, k.mesh
    def blobs(spec, *a, **b):
        return old([*spec, *more], *a, **b)
    def whole(v, f, uv=None, n=None, aux=0):                                   # a few corners lose their direction when the shape is thinned out: they look to the front
        return mesh(v, f, uv=uv, n=None if n is None else np.where(np.linalg.norm(np.nan_to_num(n), axis=1)[:, None] > 1e-6, n, [0.0, -1.0, 0.0]), aux=aux)
    k.blobs, k.mesh = blobs, whole
    try:
        k.statue(h, pose, x, y, z, yaw, res=res, tris=tris)
    finally:
        k.blobs, k.mesh = old, mesh


def folds(z0, z1, top, low, n=10, span=(0, 360), thick=(0.045, 0.06), at=(0.0, 0.0)):
    """Cloth hanging in folds round a figure, as shapes for k.blobs: from the oval `top` (half width, half depth) at z0 down to `low` at z1. span: degrees, 0 = the figure's left, 90 = behind it."""
    out = []
    for i, a in enumerate(np.radians(np.linspace(*span, n, endpoint=(span[1] - span[0]) % 360 != 0))):
        g = 1.0 if i % 2 else 0.9                                              # every second fold lies deeper
        out.append(("cap", at[0] + top[0] * math.cos(a), at[1] + top[1] * math.sin(a), z0, at[0] + g * low[0] * math.cos(a), at[1] + g * low[1] * math.sin(a), z1 + (0.03 if i % 3 == 0 else 0), *thick))
    return out


CLOAK = [("cap", -0.16, 0.1, 1.42, -0.26, 0.16, 0.25, 0.1, 0.16), ("cap", 0.16, 0.1, 1.42, 0.24, 0.16, 0.2, 0.1, 0.17), ("cap", 0.12, -0.12, 1.3, -0.12, -0.2, 0.55, 0.05, 0.07), (0, -0.14, 0.3, 0.2, 0.1, 0.3)]   # folds
