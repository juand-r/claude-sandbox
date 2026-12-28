"""Parts that the landmarks of Buda from round 6 share (hilton_budapest, old_town_hall, capuchin_church and the others that name this file).

All functions take the kit `k` first and draw in its current frame. "Wall frame": x along the wall, z up, the outside is -y, the wall face lies in y = 0.
They look after the levels of detail themselves.
"""
import math

import numpy as np
from shapely.geometry import Polygon

import shared_14 as s14
import shared_group8 as s8
from kit.kit import arched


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
        for i in range(n):
            k.box(0.15, 0.15, z1 - z0 - 0.32, x + (i - (n - 1) / 2) * (w - 0.3) / n, -out + 0.14, z0 + 0.16, top=False)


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
