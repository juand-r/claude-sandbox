"""Parts that the landmarks of Buda from round 6 share (hilton_budapest, old_town_hall, capuchin_church and the others that name this file).

All functions take the kit `k` first and draw in its current frame. "Wall frame": x along the wall, z up, the outside is -y, the wall face lies in y = 0.
They look after the levels of detail themselves.
"""
import math

import numpy as np
from shapely.geometry import Polygon

import shared_group8 as s8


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
