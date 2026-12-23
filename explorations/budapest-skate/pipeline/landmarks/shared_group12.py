"""Parts that the landmarks of group 12 share: Keleti station, the three arenas, two brick churches and the old brewery.

It builds on shared_group8 (light that passes through sheets of the pattern "lattice", correct ends of mouldings, smaller files) and adds arched mouldings, rings for stadiums,
seating bowls and letters. Everything draws in the current frame of the kit.
"""
import json
import math
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

from kit.kit import _earcut
from landmarks import shared_4 as s4
from landmarks import shared_group8 as s8
from landmarks import shared_lipotvaros as lipot
from landmarks.shared_5 import grid_mesh

FACTS = json.loads((Path(__file__).resolve().parents[2] / "docs" / "landmarks.json").read_text())["landmarks"]


def ground(key):
    """Altitude for export(ground=...), from the reference."""
    return FACTS[key]["ground"]


def arc_sweep(k, profile, z, a0=0.0, a1=180.0, n=24, x=0.0):
    """Moulding around an arch in the plane of a wall: profile [(radius, y), ...] from the outer edge over the front to the inner edge, turned around (x, z)."""
    n = k.seg(n, 6)
    t = np.radians(np.linspace(a1, a0, n + 1))
    c, s = np.cos(t), np.sin(t)
    p = np.asarray(profile, float)
    run = t[0] * p[0, 0] - t * p[0, 0]
    at = 0.0
    for (r0, y0), (r1, y1) in zip(p[:-1], p[1:]):
        w = math.hypot(r1 - r0, y1 - y0)
        if w < 1e-6:
            continue
        nr, ny = (y0 - y1) / w, (r1 - r0) / w                  # outward normal of the profile in (radius, y)
        lo = np.column_stack([x + r0 * c, np.full(n + 1, y0), z + r0 * s])
        hi = np.column_stack([x + r1 * c, np.full(n + 1, y1), z + r1 * s])
        nn = np.column_stack([nr * c, np.full(n + 1, ny), nr * s])
        j = np.arange(n)
        f = np.concatenate([np.column_stack([j, n + 1 + j, n + 2 + j]), np.column_stack([j, n + 2 + j, j + 1])])
        v = np.concatenate([lo, hi])
        a, b, q = v[f[0]]
        if np.dot(np.cross(b - a, q - a), nn[0]) < 0:
            f = f[:, ::-1]
        k.mesh(v, f, uv=np.concatenate([np.column_stack([run, np.full(n + 1, at)]), np.column_stack([run, np.full(n + 1, at + w)])]), n=np.concatenate([nn, nn]))
        at += w


def shell(k, x0, x1, y0, y1, z0, z1, front=(), back=(), left=(), right=(), depth=0.25, glass="glass", skip="", top=False):
    """Four walls around a rectangle, each with its own openings (x counted from the left end of each wall as seen from outside, z from the current frame). skip: letters f, b, l, r of walls that are left out."""
    for name, a, b, ops in (("f", (x0, y0), (x1, y0), front), ("r", (x1, y0), (x1, y1), right), ("b", (x1, y1), (x0, y1), back), ("l", (x0, y1), (x0, y0), left)):
        if name in skip:
            continue
        with k.along(a, b) as L:
            if any(fill == "open" for _, fill in ops) and k.lod < 2:
                k.wall(L, z1 - z0, ops, depth, 0, z0, glass=glass)
            else:
                s8.wall(k, L, z1 - z0, ops if k.lod < 2 else (), depth if k.lod == 0 else 0.0, 0, z0, glass=glass)
    if top:
        k.flat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1)


def rect_ring(x0, x1, y0, y1):
    """Corners of a rectangle, counter-clockwise."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def superellipse(a, b, n, e=2.0, start=0.0):
    """n points on |x/a|^e + |y/b|^e = 1, evenly spaced along the line, counter-clockwise from direction `start` (degrees)."""
    t = np.linspace(0, 2 * math.pi, 1441)[:-1] + math.radians(start)
    c, s = np.cos(t), np.sin(t)
    q = np.column_stack([a * np.sign(c) * np.abs(c) ** (2 / e), b * np.sign(s) * np.abs(s) ** (2 / e)])
    return resample(q, n)


def resample(q, n):
    """n points at even distances on a closed line."""
    q = np.asarray(q, float)
    p = np.concatenate([q, q[:1]])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    u = np.linspace(0, run[-1], n, endpoint=False)
    return np.column_stack([np.interp(u, run, p[:, 0]), np.interp(u, run, p[:, 1])])


def ring_normals(p):
    """Unit vectors that look out of a closed counter-clockwise line, one for each point."""
    p = np.asarray(p, float)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.hypot(*d.T)[:, None]
    return np.column_stack([d[:, 1], -d[:, 0]])


def skin(k, rings, flip=False, uv=None):
    """Smooth surface through closed rings [[n, 3], ...] from below upwards; looks outwards, or inwards with flip."""
    grid_mesh(k, np.stack([np.asarray(r, float) for r in rings]), closed_u=True, flip=flip, uv=uv)


def at_height(p, z):
    p = np.asarray(p, float)
    return np.column_stack([p, np.broadcast_to(np.asarray(z, float), len(p))])


def level_ring(k, outer, inner, z, up=True):
    """Level strip between two closed lines with the same number of points. z: number or one height for each point."""
    a, b = at_height(outer, z), at_height(inner, z)
    grid_mesh(k, np.stack([a, b]), closed_u=True, flip=not up)


def word(k, text, h, x=0.0, z=0.0, d=0.12, font="DejaVu Sans", weight="bold", gap=0.19, wide=1.0):
    """Raised letters on a wall, centred on x, foot at z, capitals h metres high. Wall frame. Nothing at level 2."""
    if k.lod == 2 or k.lod == 1 and h < 0.7:
        return
    with k.nocollide():
        for g in s8.letters(text, h, font, weight, gap):
            g = shapely.affinity.translate(shapely.affinity.scale(g, wide, 1, origin=(0, 0)), x, z)
            if k.lod:
                x0, z0, x1, z1 = g.bounds
                k.face([[x0, -d, z0], [x1, -d, z0], [x1, -d, z1], [x0, -d, z1]])
            else:
                s8.relief(k, g, d)


def disc(k, x, z, r, y=0.0, n=20):
    """Flat round plate that looks towards -y."""
    n = k.seg(n, 6)
    k.face([[x + r * math.cos(a), y, z + r * math.sin(a)] for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def clock(k, x, z, r, y=0.0, face="clock", dark="black", hour=10.17, rim=None):
    """Clock on a wall that looks towards -y: rim, white dial, strokes, two hands."""
    if k.lod == 2:
        return
    if rim:
        with k.use(rim):
            s8.relief(k, Polygon([(x + r * 1.14 * math.cos(a), z + r * 1.14 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, k.seg(24, 8), endpoint=False)]), 0.1, y)
    with k.use(face):
        disc(k, x, z, r, y - 0.11, 24)
    if k.lod:
        return
    with k.use(dark), k.nocollide():
        def bar(a, r0, r1, w, d):
            c, s = math.sin(a), math.cos(a)
            p = [(r0, -w), (r1, -w), (r1, w), (r0, w)]
            k.face([[x + q * c + t * s, y - d, z + q * s - t * c] for q, t in p][::-1])
        for i in range(12):
            bar(math.pi / 6 * i, r * 0.78, r * 0.95, r * (0.05 if i % 3 == 0 else 0.028), 0.12)
        bar(math.pi / 6 * hour, -r * 0.1, r * 0.55, r * 0.045, 0.13)
        bar(2 * math.pi * (hour % 1), -r * 0.12, r * 0.82, r * 0.03, 0.135)


def quad_strip(k, a, b, uv=None):
    """Surface between two lines of points with the same number of corners; a below b, both running to the right as seen from outside."""
    g = np.stack([np.asarray(a, float), np.asarray(b, float)])
    grid_mesh(k, g, uv=uv)


# ---- brick churches ----
def lancet_wall(k, a, b, z0, z1, windows=(), gable=0.0, top=None):
    """Wall from a to b (left to right as seen from outside) with pointed or round windows. windows: dicts for shared_4.gothic_window (x counted from the left end);
    gable: height of a triangle on top; top: other outline of the upper edge as points (x, z) from right to left. -> length."""
    with k.along(a, b) as L:
        holes = [s4.gothic_window(k, **w) for w in windows] if k.lod < 2 or len(windows) < 3 else []
        up = top if top is not None else [(L, z1), (L / 2, z1 + gable), (0, z1)] if gable else [(L, z1), (0, z1)]
        s4.pierced(k, [(0, z0), (L, z0), *up], holes)
    return L


def saddle(k, x, y0, y1, eave, ridge, out=0.3, mat="roof"):
    """Saddle roof with its ridge along y over |x'| <= x, without gables. Its eaves reach `out` further along the slope."""
    drop = (ridge - eave) / x * out
    w = x + out
    with k.use(mat):
        k.face([[w, y0, eave - drop], [w, y1, eave - drop], [0, y1, ridge], [0, y0, ridge]]); k.face([[-w, y1, eave - drop], [-w, y0, eave - drop], [0, y0, ridge], [0, y1, ridge]])


def octagon(r, turn=0.0):
    """Corners of a regular octagon with distance r from the middle to its sides; one side looks to -y."""
    return [tuple(p) for p in np.array(lipot.ngon(8, r / math.cos(math.pi / 8), turn))]


def sides(points):
    """(a, b) for each side of a closed counter-clockwise line, so that k.along(a, b) looks outwards."""
    return list(zip(points, [*points[1:], points[0]]))


def steps(k, x0, x1, y, z, n, tread=0.34, sides_too=True):
    """Flight of n steps that comes down towards -y from the height z at y; at the ends they turn round the corner."""
    h = z / n
    for i in range(n - 1):
        g = tread * (i + 1)
        s = g if sides_too else 0.0
        deep = 0.5 if i == n - 2 else 0.0                           # the lowest one reaches into the ground
        k.box(x1 - x0 + 2 * s, g, h + deep, (x0 + x1) / 2, y - g / 2, z - h * (i + 2) - deep)
