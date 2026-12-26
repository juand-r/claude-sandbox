"""Gellert Bath and Hotel (1912-1918; Hegedus, Sebestyen, Sterk).

Frame: x runs north along the river front, y into the block (west), z = 0 lies 107.1 m above the sea, which is the level of the street
before the main door (laser heights). The bath door on Kelenhegyi ut lies 6 m higher.

Dimensions
- Footprint: OpenStreetMap w46769968 (river front 101.5 m between the outer sides of the round towers, bath front 21.7 m wide).
- Heights: measured in five photographs from the Danube, from the bridge, from the corner of Bartok Bela ut, from the bath door and from Gellert
  Hill, whose cameras were computed together from the footprint (they agree within half a metre): eaves of the wings 26.9, ridge 32.3, main
  cornice of the middle block 24.0, tip of the corner domes 34.3 and 34.9, foot of the lantern 38.4 and its top 46.3, dome of the bath from
  38.6 to 46.3 with a radius of 6.1, small tower in the west 42.0.
- Axes: seven windows on each river wing, the third to fifth as loggias; three between the columns of the middle block; five on the side to the hill.
- Guessed: the courtyard side and the halls of the bath behind (only seen from the hill), the front on Kemenes utca.
The finished state after the rebuilding is shown: clean stone, no scaffold.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export, polygon, rect, round_  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_ground import Ground  # noqa: E402
from shared_5 import arched, balcony, balustrade, bent, frame, grid_mesh, inset_roof, loft, parapet_bay, rail, ring_shape, round_wall, save_weight, segmental, sign, wall  # noqa: E402

E, N, FRONT, GROUND = 902.73, -1563.47, 83.3, 107.1
LOW = -3.2                                                         # foot of all walls
FLOOR2, EAVES = 11.0, 26.9                                         # ledge over the high ground floor; eaves
R1, R2, R3 = (12.1, 2.7), (15.4, 3.0), (19.2, 3.1)                 # sill and height of the windows in the three main storeys


def materials(k):
    k.material("stone", "#ada38f", pattern="ashlar", size=(1.05, 0.46), line=0.012, color2="#7d7565", vary=0.12)
    k.material("trim", "#bbb29f", vary=0.12)
    k.material("plaster", "#dcd7c8", vary=0.05)
    k.material("rustic", "#b8af9d", pattern="rustic", size=(1.35, 0.72), line=0.03, color2="#736b5d", vary=0.12)
    k.material("glass", "#2a343c", rough=0.1, kind="window", pattern="panes", size=(0.775, 1.0), color2="#e6e2d8", line=0.1, lit=0.45)
    k.material("tall", "#2c3a48", rough=0.1, kind="window", pattern="panes", size=(0.77, 1.35), color2="#ded8ca", line=0.12, lit=0.7)
    k.material("gate", "#14181a", rough=0.2, kind="window", pattern="panes", size=(1.07, 2.2), color2="#1b1d1e", line=0.14, lit=1.0)
    k.material("blind", "#96593a", pattern="planks", size=(3.0, 0.06), line=0.012, color2="#6d3f26", vary=0.04)
    k.material("red", "#93503a", pattern="tiles", size=(0.2, 0.33), vary=0.16, color2="#5a3023")
    k.material("brown", "#66564f", pattern="tiles", size=(0.2, 0.33), vary=0.16, color2="#3d2b26")
    k.material("mansard", "#3b302c", pattern="tiles", size=(0.2, 0.33), vary=0.14, color2="#231c1a")
    k.material("copper", "#84b09b", rough=0.6, pattern="seams", size=(0.62, 6.0), line=0.05, color2="#5d8a78", vary=0.1)
    k.material("verdigris", "#79a791", rough=0.6, vary=0.12)
    k.material("dome", "#a59b86", vary=0.12, pattern="seams", size=(0.6, 9.0), line=0.05)
    k.material("slate", "#6f6b66", vary=0.1, pattern="seams", size=(0.45, 9.0), line=0.05)
    k.material("dark", "#1d2224", rough=0.9)
    k.material("iron", "#33403f", rough=0.5, metal=0.3)
    k.material("lattice", "#3c4b4c", rough=0.5, metal=0.3, pattern="lattice", size=(0.13, 0.93), line=0.03)
    k.material("fish", "#5c7a86", rough=0.5, metal=0.2, pattern="lattice", size=(0.2, 0.2), line=0.055)
    k.material("gold", "#a9853c", rough=0.35, metal=0.8)
    k.material("sign", "#f0f0ea", kind="light", lit=0.22)
    k.material("bronze", "#6b4636", rough=0.45, metal=0.5)
    k.material("canopy", "#aebcc0", rough=0.15, kind="window", pattern="panes", size=(0.34, 0.34), color2="#2b2a29", line=0.045, lit=0.9)
    k.material("skylight", "#93a4a8", rough=0.12, kind="window", pattern="panes", size=(0.8, 2.4), color2="#8d9896", line=0.09, lit=0.6)
    k.material("flat", "#918c84", pattern="paving", size=(1.0, 1.0), vary=0.08, line=0.02)
    k.material("terrace", "#b9a38d", pattern="paving", size=(0.4, 0.4), vary=0.1, line=0.012)
    k.material("green", "#33502c", rough=0.95, vary=0.2)
    k.material("greenroof", "#8b978b", rough=0.6, pattern="seams", size=(0.6, 5.0), line=0.04, vary=0.08)
    k.material("flagred", "#b23a36", rough=0.9)
    k.material("lamp", "#ffd9a0", kind="light", lit=0.8)


# ---- pieces of the fronts, drawn on a wall that looks towards -y ----------------------------------------------------------------------
def openings(k, w, z0, z1, holes, x=0.0, depth=0.3, glass="glass", door="gate", back=None, plain=False):
    """A wall between the heights z0 and z1. plain: for the courtyard, panes laid on the wall."""
    wall(k, w, z1 - z0, holes, depth, x, z0, glass=glass, door=door, back=back, far=plain)


def eared(x, z, w, h, c=0.32):
    """Window with cut upper corners, as everywhere on this house."""
    return polygon([(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h - c), (x + w / 2 - c, z + h), (x - w / 2 + c, z + h), (x - w / 2, z + h - c)])


def blind(k, x, z, w, h, y=0.22, share=None):
    """Orange roller blind behind the glass line of a window, let down by a random share."""
    s = k.rng.random() if share is None else share
    if k.lod == 2 or s < 0.45:
        return
    d = h * (0.25 + 0.75 * (s - 0.45) / 0.55)
    with k.use("blind"), k.nocollide():
        k.mesh([[x - w / 2, y, z + h - d], [x + w / 2, y, z + h - d], [x + w / 2, y, z + h], [x - w / 2, y, z + h]], [[0, 1, 2], [0, 2, 3]])


def panel(k, x0, x1, z0, z1, c=0.22, d=0.05):
    """Light field of plaster with notched corners between the stone frames of the windows."""
    if x1 - x0 < 0.5 or k.lod == 2 and x1 - x0 < 1.1:
        return
    p = shapely.box(x0, z0, x1, z1)
    if not k.lod:
        for a in (x0, x1):
            for b in (z0, z1):
                p = p.difference(shapely.box(a - c, b - c, a + c, b + c))
    with k.use("plaster"), k.nocollide():
        v, f = _flat(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), -d), v[:, 1]]), f, uv=v)


def _flat(p):
    from kit.kit import _earcut
    return _earcut(p)


def crest(k, x0, x1, knots, z0, low, high, d=0.32, wide=0.62):
    """Wavy top of the main cornice: one scroll at every knot."""
    if k.lod == 2:
        return k.box(x1 - x0, d, (low + high) / 2 - z0, (x0 + x1) / 2, d / 2, z0)
    n = (4, 1, 1)[k.lod]
    xs = np.unique(np.round(np.concatenate([np.linspace(x0, x1, max(2, int((x1 - x0) / 4.5 * n))), *[np.array([-1.6, -0.9, -0.4, 0, 0.4, 0.9, 1.6][:: 1 if k.lod == 0 else 2]) * wide / 0.62 + q for q in knots]]), 3))
    xs = xs[(xs >= x0) & (xs <= x1)]
    top = np.full(len(xs), low)
    for q in knots:
        t = np.abs(xs - q) / wide
        top = np.maximum(top, low + (high - low) * np.clip(1.25 - 0.5 * t ** 2, 0, 1) * (t < 2.2) + 0.18 * np.exp(-((t - 1.55) / 0.3) ** 2) * (t < 2.4))
    k.plate(Polygon([(x0, z0), (x1, z0), *zip(xs[::-1], top[::-1])]).buffer(0), d)


def cups(k, x0, x1, z0, posts, n=3):
    """Balustrade over the ground floor: hanging bows between flame-shaped knobs, iron fishes in the bows, tubs with thujas on the posts."""
    if k.lod == 2:
        k.box(x1 - x0, 0.3, 1.15, (x0 + x1) / 2, 0.15, z0)
        return
    pts = [(x0, z0)] + [(x1, z0)]
    line, edge = [], [x0, *posts, x1]
    for a, b in zip(edge[:-1], edge[1:]):
        if b - a < 0.4:
            continue
        m = n if b - a > 3 else max(1, round((b - a) / 1.45))
        for i in range(m):
            p, q = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
            for t in np.linspace(0, 1, 5 if not k.lod else 3)[:-1]:
                line.append((p + (q - p) * t, z0 + 0.75 + (0.75 * (2 * t - 1) ** 2 if t else 0.95)))
    line.append((x1, z0 + 1.6))
    k.plate(Polygon(pts + line[::-1]).buffer(0), 0.24)
    if k.lod == 0:
        with k.use("fish"), k.nocollide():
            for y, o in ((0.1, 1), (0.14, -1)):
                k.mesh([[x0, y, z0 + 0.7], [x1, y, z0 + 0.7], [x1, y, z0 + 1.45], [x0, y, z0 + 1.45]], [[0, 1, 2], [0, 2, 3]] if o > 0 else [[2, 1, 0], [3, 2, 0]], uv=[[x0, 0], [x1, 0], [x1, .75], [x0, .75]])
    for p in posts:
        k.lathe([(0.36, z0 - 0.2), (0.34, z0 + 1.6), (0.5, z0 + 1.95), (0.5, z0 + 2.15), (0.3, z0 + 2.25)], 6, p, 0.1)
        with k.use("green"), k.nocollide():
            k.cone(0.34, 1.25, p, 0.1, z0 + 2.2, 6)


def loggia(k, x, w=3.0):
    """Deep niche over two storeys with a bay window below and a balcony with a stone parapet over it. The wall lies in y = 0."""
    d, z0 = 1.5, 12.0
    with k.at(x, d, 0):
        with k.use("plaster"):
            holes = [eared(0, 16.3, 2.0, 2.0)]
            openings(k, w, z0, 19.1, holes, x=-w / 2, depth=0.2)
            blind(k, 0, 16.3, 2.0, 2.0, 0.12)
        plan = [(-w / 2, 0.0), (-0.78, -0.95), (0.78, -0.95), (w / 2, 0.0)]
        for i, (a, b) in enumerate(zip(plan[:-1], plan[1:])):
            with k.along(a, b) as L, k.use("trim"):
                q = [eared(L / 2, 12.35, L - 0.36, 2.35, 0.28)] if k.lod < 2 else []
                openings(k, L, z0, 15.1, q, depth=0.16)
                if q:
                    blind(k, L / 2, 12.35, L - 0.36, 2.35, 0.1, share=0.5 + 0.5 * k.rng.random())
        out = [(-w / 2, -0.06), (-0.82, -1.08), (0.82, -1.08), (w / 2, -0.06)]
        with k.use("trim"):
            k.flat(Polygon([*out, (w / 2, 0), (-w / 2, 0)]), 15.1 + 0.18)
            parapet_bay(k, out, 15.1, 16.25, 0.16)
            if not k.lod:
                for sx in (-0.82, 0.82):
                    k.lathe([(0.16, 15.1), (0.19, 16.4), (0, 16.66)], 4, sx, -1.0)


def niche(x, w=3.0):
    return polygon([(x - w / 2, 12.0), (x + w / 2, 12.0), (x + w / 2, 18.1), (x + w / 4, 19.1), (x - w / 4, 19.1), (x - w / 2, 18.1)], "open")


def wing(k, L, axes, loggias=(), low=LOW, shops=0.9, arches=True, recess=0.9, posts=None, cup=True):
    """One wing of the hotel: length L, positions of the axes, numbers of those with a loggia."""
    mid = [(a + b) / 2 for a, b in zip(axes[:-1], axes[1:])]
    lower = ([segmental(x, shops, 2.6, 3.2) for x in axes] if shops is not None else []) + ([arched(x, 6.6, 2.3, 4.1) for x in axes] if arches else [])
    with k.use("stone"):
        openings(k, L, low, FLOOR2, lower, depth=0.35, glass="tall")
        k.flat([(0, 0), (L, 0), (L, recess + 0.05), (0, recess + 0.05)], FLOOR2)
    if k.lod < 2:
        with k.use("trim"):
            k.cornice([(0, 0), (L, 0)], 0.3, 0.45, z=FLOOR2 - 0.5, kind="simple")
            k.box(L, 0.22, 0.9, L / 2, -0.1, low + 3.2)
            for w in lower if not k.lod else ():
                frame(k, w, 0.2, 0.07)
            if arches and not k.lod:
                for q in mid:                                        # half round pillars in pairs between the arches
                    for s in (-0.42, 0.42):
                        k.lathe([(0.34, 4.9), (0.26, 5.45), (0.26, 10.4), (0.36, 10.6)], 5, q + s, 0.05, a0=180, a1=360)
    if cup:
        with k.use("trim"), k.at(0, -0.15, 0):
            cups(k, 0, L, FLOOR2, mid if posts is None else posts)
    with k.at(0, recess, 0):
        outer = [x for i, x in enumerate(axes) if i not in loggias]
        inner = [axes[i] for i in loggias]
        ww = 1.55
        holes = [eared(x, z, ww, h) for x in outer for z, h in (R1, R2, R3)] + [eared(x, 20.75, 1.9, 1.6, 0.25) for x in inner] + [niche(x) for x in inner]
        with k.use("trim"):
            if k.lod < 2:
                wall(k, L, 23.3 - FLOOR2, holes, depth=0.32, z=FLOOR2, glass="glass", back=1.5)
            else:
                openings(k, L, FLOOR2, 23.3, holes)
            for x in outer:
                for z, h in (R1, R2, R3):
                    blind(k, x, z, ww, h)
            for x in inner:
                blind(k, x, 20.75, 1.9, 1.6)
        for x in inner:
            if k.lod < 2:
                loggia(k, x)
        if k.lod == 0:
            with k.use("trim"):
                for x in outer:
                    frame(k, polygon([(x - 0.98, 11.95), (x + 0.98, 11.95), (x + 0.98, 22.3), (x + 0.6, 22.62), (x - 0.6, 22.62), (x - 0.98, 22.3)]), 0.12, 0.08, sill=False)
                for x in inner:
                    frame(k, niche(x), 0.14, 0.1, sill=False)
        edge = [0.35] + [q for a, b in zip(range(len(axes) - 1), range(1, len(axes))) for q in (axes[a] + (1.78 if a in loggias else 1.22), axes[b] - (1.78 if b in loggias else 1.22))] + [L - 0.35]
        edge.insert(1, axes[0] - (1.78 if 0 in loggias else 1.22)); edge.insert(-1, axes[-1] + (1.78 if len(axes) - 1 in loggias else 1.22))
        for a, b in zip(edge[::2], edge[1::2]):
            panel(k, a, b, 12.2, 22.7)
        if inner:                                                    # band with little tubs over the loggias
            a, b = inner[0] - 2.05, inner[-1] + 2.05
            with k.use("trim"):
                k.cornice([(a, 0), (b, 0)], 0.34, 0.42, z=19.85, kind="simple")
                if not k.lod:
                    for q in [inner[0] - 1.9, *[(p + r) / 2 for p, r in zip(inner[:-1], inner[1:])], inner[-1] + 1.9]:
                        k.lathe([(0.1, 19.5), (0.42, 20.0), (0.42, 20.55), (0, 20.45)], 6, q, -0.35)
        for x in outer:
            for z in (R2[0], R3[0]):
                balcony(k, x, z - 0.12, 2.2, 0.85, 0.95)
        # main cornice, its wavy crest, the ledge behind it and the low storey under the eaves
        with k.use("trim"):
            k.cornice([(0, 0), (L, 0)], 0.75, 0.6, z=23.2)
            with k.at(0, -0.7, 0):
                crest(k, 0, L, [x - 2.2 for x in axes[:1]] + mid + [axes[-1] + 2.2], 23.75, 24.05, 25.15)
            k.flat([(0, -0.72), (L, -0.72), (L, 0.92), (0, 0.92)], 23.86)
        with k.at(0, 0.9, 0):
            small = [segmental(x, 24.72, 1.3, 1.25) for x in axes]
            with k.use("plaster"):
                openings(k, L, 23.4, EAVES, small, depth=0.2)
            with k.use("trim"):
                k.cornice([(0, 0), (L, 0)], 0.45, 0.28, z=EAVES - 0.3, kind="simple")


def tower(k, x, y, middle, sweep=180, shops=0.9):
    """Round corner tower with its green cap. middle: direction of the window in the middle; five axes 36 degrees apart."""
    R, r = 5.3, 5.05
    a0 = middle - sweep / 2
    W, w = math.radians(sweep) * R, math.radians(sweep) * r
    ax = [math.radians(sweep / 2 + 36 * i) for i in (-2, -1, 0, 1, 2)]

    def axis(radius):                                                # frames of the five axes, flat pieces that touch the round wall
        for i, a in enumerate(ax):
            t = math.radians(a0) + a
            with k.at(x + radius * math.cos(t), y + radius * math.sin(t), 0, yaw=math.degrees(t) + 90):
                yield i
    low = [segmental(0, shops, 1.9, 3.0), arched(0, 6.3, 1.9, 4.3)]
    rows = ((12.1, 2.7), (15.6, 2.5), (19.0, 2.6), (22.75, 2.8))
    shift = lambda o, q: (shapely.affinity.translate(o[0], q, 0), o[1])
    folds = [a + math.radians(q) for a in ax for q in ((-12, 12), (-12, 12), (18,))[k.lod]]
    folds = [a for a in folds if a < math.radians(sweep) - 0.02]
    with k.use("stone"):
        round_wall(k, R, x, y, a0, [0, *[a * R for a in folds], W], LOW, FLOOR2 + 0.02, [shift(h, a * R) for a in ax for h in low], glass="tall", depth=0.35)
    with k.use("plaster"):
        round_wall(k, r, x, y, a0, [0, *[a * r for a in folds], w], FLOOR2, EAVES + 0.1, [eared(a * r, z, 1.45, h) for a in ax for z, h in rows], depth=0.3)
    with bent(k, R, x, y, a0, cuts=[a * R for a in folds]):
        if k.lod < 2:
            with k.use("trim"):
                line = [0, *[a * R for a in folds], W]                # with a point at every fold, so that no long face has to be cut
                k.cornice([(c, 0) for c in line], 0.75, 0.75, z=FLOOR2 - 0.62, kind="simple")
                with k.at(0, -0.62, 0):                               # balcony all around with a wavy stone parapet
                    for p, q in zip(line[:-1], line[1:]):
                        crest(k, p, q, [(a + b) / 2 * R for a, b in zip(ax[:-1], ax[1:])] + [ax[0] * R - 1.6, ax[-1] * R + 1.6], FLOOR2, FLOOR2 + 0.75, FLOOR2 + 1.35, 0.18, wide=0.42)
    if not k.lod:
        for i in axis(R - 0.08):
            with k.use("trim"):
                for h in low:
                    frame(k, h, 0.18, 0.1)
    with k.use("trim"):
        k.lathe([(R + 0.62, FLOOR2 + 0.06), (r - 0.1, FLOOR2 + 0.06)], 32, x, y, a0=a0, a1=a0 + sweep)
    with bent(k, r, x, y, a0, cuts=[a * r for a in folds]):
        with k.use("trim"):
            k.cornice([(c, 0) for c in (0, *[a * r for a in folds], w)], 0.5, 0.55, z=EAVES - 0.25)
    for i in axis(r - 0.06):
        for z, h in rows:
            blind(k, 0, z, 1.45, h, 0.24)
        if k.lod == 0:
            with k.use("trim"):                                       # stone band that joins the windows of an axis
                frame(k, polygon([(-0.86, 12.0), (0.86, 12.0), (0.86, 21.7), (0.5, 22.0), (-0.5, 22.0), (-0.86, 21.7)]), 0.14, 0.09, sill=False)
                frame(k, eared(0, 22.75, 1.45, 2.8), 0.14, 0.08, sill=False)
                for z in (15.0, 18.35):
                    k.box(1.6, 0.16, 0.42, 0, -0.03, z)
        if i != 2:
            for z in (15.6, 19.0):
                balcony(k, 0, z - 0.12, 1.9, 0.75, 0.92)
        balcony(k, 0, 22.75 - 0.12, 2.3, 0.7, 0.92, bowl=0.4)
    # the cap: bell-shaped skirt of copper sheet, rim, lobed top
    z = EAVES + 0.3
    with k.use("copper"):
        k.lathe([(4.75, z), (4.5, z + 0.12), (4.25, z + 0.7), (3.75, z + 2.2), (3.3, z + 3.6), (2.95, z + 4.7), (2.75, z + 5.1)], 24, x, y, crease=60)
        if k.lod == 0:
            for i in range(18):                                       # round seams of the skirt
                a = 2 * math.pi * i / 18
                k.tube([(x + q * math.cos(a), y + q * math.sin(a), z + u) for q, u in ((4.34, 0.55), (3.74, 2.3), (2.84, 4.95))], 0.1, 3, caps=False)
    with k.use("verdigris"):
        k.lathe([(2.75, z + 5.05), (3.02, z + 5.2), (3.02, z + 5.42), (2.7, z + 5.55)], 24, x, y)
        n = k.seg(30, 10)
        loft(k, [(ring_shape(n, q, lobes=10, depth=0.07), z + u) for q, u in ((2.62, 5.5), (2.5, 6.0), (2.15, 6.6), (1.6, 7.05), (0.9, 7.35), (0.05, 7.5))], x, y)


def main_block(k):
    """The middle of the river front: rusticated base with the hotel door, columns over three storeys, the name on the roof."""
    x0, x1, y0 = -17.7, 2.1, -47.3
    L = x1 - x0
    c = L / 2
    with k.at(x0, y0, 0):
        door = arched(c, 0.15, 3.3, 4.6, "door")
        low = [door] + [segmental(c + s * 5.0, 0.9, 3.0, 3.4) for s in (-1, 1)] + [eared(c + s * 5.0, 6.3, 3.0, 3.1, 0.5) for s in (-1, 0, 1)] + [segmental(c + s * 8.6, 6.6, 1.0, 2.4) for s in (-1, 1)]
        with k.use("stone"):
            openings(k, L, LOW, 11.6, low, glass="tall", depth=0.45)
        with k.use("trim"):
            if k.lod < 2:
                for w in low[1:] if not k.lod else ():
                    frame(k, w, 0.22, 0.09)
                for a, b in ((0, c - 1.65), (c + 1.65, L)):          # on both sides of the door
                    k.box(b - a, 0.3, 1.0, (a + b) / 2, -0.12, LOW + 3.0)
                for s in (-1, 1):
                    for q in (2.35, 7.6):
                        k.lathe([(0.85, 0), (0.85, 1.1), (0.72, 1.25), (0.72, 8.6), (0.6, 9.0), (0.35, 9.25)], 10, c + s * q, 0.05, a0=180, a1=360)
            k.cornice([(0, 4.2), (0, 0), (L, 0), (L, 4.2)], 0.35, 0.5, z=11.2, kind="simple")
            with k.at(0, -0.2, 0):
                cups(k, 0.2, L - 0.2, 11.7, [])
            k.flat([(0, 0), (L, 0), (L, 1.6), (0, 1.6)], 11.7)
        with k.use("iron"):
            sign(k, "HOTEL GELLÉRT GYÓGYSZÁLLÓ", 0.62, 0.06, c, 10.15)
        # columns before the recessed middle
        rec, a, b = 1.45, 3.45, L - 3.45
        with k.use("stone"):
            for p, q in ((0, a), (b, L)):
                openings(k, q - p, 11.6, 22.6, [], x=p)
            k.face([[a, 0, 11.7], [a, rec, 11.7], [a, rec, 22.6], [a, 0, 22.6]][::-1]); k.face([[b, 0, 11.7], [b, rec, 11.7], [b, rec, 22.6], [b, 0, 22.6]])
            holes = [eared(c + s, z, 1.6 if s else 2.7, h) for s in (-4.65, 0, 4.65) for z, h in ((12.9, 2.4), (16.3, 2.1), (19.2, 2.9))]
            with k.at(0, rec, 0):
                openings(k, b - a, 11.7, 22.6, holes, x=a, depth=0.3)
                for s in (-4.65, 0, 4.65):
                    for z, h in ((12.9, 2.4), (16.3, 2.1), (19.2, 2.9)):
                        blind(k, c + s, z, 1.6 if s else 2.7, h)
                    balcony(k, c + s, 19.05, 2.1 if s else 3.3, 0.8, 0.95)
                if k.lod == 0:
                    with k.use("trim"):
                        for h in holes:
                            frame(k, h, 0.14, 0.06)
                        for s in (-4.65, 0, 4.65):
                            parapet_bay(k, [(c + s - (0.9 if s else 1.5), 0.1), (c + s - (0.8 if s else 1.3), -0.6), (c + s + (0.8 if s else 1.3), -0.6), (c + s + (0.9 if s else 1.5), 0.1)], 15.35, 16.3, 0.14)
                            k.flat([(c + s - 0.9, -0.6), (c + s + 0.9, -0.6), (c + s + 0.9, 0), (c + s - 0.9, 0)], 15.36)
        with k.use("trim"):
            for q in (c - 2.7, c + 2.7, a + 0.1, b - 0.1):
                k.column(22.6 - 11.7, 0.66, q, 0.62, 11.7, n=10)
            k.flat([(a, 0), (b, 0), (b, rec), (a, rec)], 22.6, up=False)
            k.box(L, 0.05, 0.1, c, 0.02, 22.6, top=False)
            k.cornice([(0, 6.6), (0, 0), (L, 0), (L, 6.6)], 0.85, 1.3, z=22.65)
        # low upper storey with a wavy top
        with k.at(0, 0.15, 0), k.use("stone"):
            attic = [arched(c + s, 24.2, 1.5 if s else 2.5, 1.85 if s else 2.0) for s in (-4.7, 0, 4.7)]
            xs = np.linspace(3.2, L - 3.2, (27, 13, 5)[k.lod])
            wave = [(x, 27.65 + 0.35 * math.cos((x - c) / 4.7 * 2 * math.pi) * (1 if abs(x - c) < 7 else 0) + (0.35 if abs(x - c) < 2.4 else 0)) for x in xs]
            out = Polygon([(0, 24.0), (L, 24.0), (L, 27.7), *wave[::-1], (0, 27.7)])
            if k.lod < 2:
                wall(k, L, 4, attic, depth=0.3, outline=out)
                with k.use("trim"):
                    for h in attic:
                        frame(k, h, 0.2, 0.08)
                    with k.at(0, -0.22, 0):
                        k.plate(Polygon([*[(x, z - 0.12) for x, z in wave], *[(x, z + 0.2) for x, z in wave[::-1]]]), 0.5)
            else:
                openings(k, L, 24.0, 27.7, attic)
            k.flat([(0, 0), (L, 0), (L, 1.2), (0, 1.2)], 27.7)
        # the sides of the block
        D = 6.4                                                       # they reach back to the recessed upper storeys of the wings
        for s in (0, 1):
            with k.along((0, D) if s == 0 else (L, 0), (0, 0) if s == 0 else (L, D)) as d, k.use("stone"):
                side = [segmental(2.5 if s else D - 1.9, z, 0.95, 1.5) for z in (13.0, 16.2, 20.2, 24.6)]
                openings(k, d, LOW, 11.6, []); openings(k, d, 11.6, 27.7, side, depth=0.25)
        # figures holding a shield on the two corners
        for x in (1.6, L - 1.6):
            with k.use("trim"):
                k.box(3.3, 3.0, 0.35, x, 1.5, 27.7)
                k.box(2.0, 1.9, 0.9, x, 1.5, 28.0)
                if k.lod == 2:
                    k.box(1.5, 1.4, 3.3, x, 1.5, 28.9)
                else:
                    for q in (-0.5, 0.5):
                        k.statue(3.0, "robe", x + q, 1.3, 28.9, yaw=q * 60, tris=240)
                    k.box(0.9, 0.35, 1.3, x, 0.75, 29.3)
                    k.lathe([(0.55, 0), (0.4, 0.15), (0.62, 0.4), (0.5, 0.75), (0.15, 0.95)], 8, x, 1.4, 31.6)
        with k.at(c, -0.05, 0):
            if k.lod < 2:
                with k.use("sign"):
                    sign(k, "GELLÉRT", 2.0, 0.22, 0, 28.85, 0.6)
                with k.use("iron"), k.nocollide():
                    for z in (28.75, 31.1):
                        k.beam((-5.9, 0.75, z), (5.9, 0.75, z), 0.1)
                    for i in range(7):
                        k.beam((-5.8 + i * 1.93, 0.75, 27.9), (-5.8 + i * 1.93, 0.75, 31.1), 0.07); k.beam((-5.8 + i * 1.93, 0.75, 31.0), (-5.8 + i * 1.93, 2.4, 28.0), 0.05)
            else:
                with k.use("sign"):
                    k.box(11.3, 0.2, 1.7, 0, 0.6, 28.95)
    canopy(k, x0 + c, y0)


def canopy(k, x, y):
    """Glass roof over the hotel door: a hood of copper and small panes that rises from the ground on both sides of the door."""
    if k.lod == 2:
        return
    m, n = k.seg(9, 5), k.seg(12, 7)
    rows, rim = [], [[], []]
    for v in np.linspace(0, 1, m + 1):
        half, top, out = 2.25 + 0.75 * v, 4.9 + 0.75 * v, 5.2 * v ** 0.85
        a0 = math.radians(64) * v ** 0.55
        a = np.linspace(-math.pi / 2 + a0, math.pi / 2 - a0, n + 1)
        row = np.column_stack([x + half * np.sin(a) * (1 + 0.06 * np.cos(2 * a)), np.full(n + 1, y - 0.05 - out), 0.1 + (top - 0.1) * np.cos(a) ** 0.62])
        rows.append(row); rim[0].append(row[0]); rim[1].append(row[-1])
    g = np.array(rows)
    with k.nocollide():
        with k.use("canopy"):
            grid_mesh(k, g, flip=True); grid_mesh(k, g + [0, 0, -0.05])
        with k.use("bronze"):
            for line in (rim[0], rim[1], rows[-1]):
                k.tube(line, 0.13, 6)
    with k.use("sign"), k.at(x, y - 5.42, 5.55):
        sign(k, "HOTEL GELLÉRT", 0.42, 0.05, 0, -0.25)


def main_roof(k):
    """Bell-shaped tiled roof with the copper lantern over the middle block."""
    x, y = -7.75, -36.5
    sq = lambda h: np.array([(-h, -h), (h, -h), (h, h), (-h, h)]) + [x, y]
    def skirt(lines, mat):
        with k.use(mat):
            for (h0, z0), (h1, z1) in zip(lines[:-1], lines[1:]):
                a, b = sq(h0), sq(h1)
                for i in range(4):
                    j = (i + 1) % 4
                    k.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)])
    skirt([(10.4, 27.6), (8.9, 31.7)], "red")
    with k.use("trim"):
        k.flat(sq(10.4), 27.6, up=False)                              # underside of the eaves
    with k.use("dark"):
        if k.lod < 2:
            k.box(17.6, 17.6, 0.55, x, y, 31.6)
    bell = [(9.05, 32.05), (6.55, 34.6), (4.65, 36.9), (3.35, 38.45)]
    skirt(bell if k.lod < 2 else [bell[0], bell[-1]], "red")
    if k.lod == 0:                                                   # ridge tiles with little teeth on the four edges
        with k.use("brown"):
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k.tube([(x + sx * h, y + sy * h, z + 0.05) for h, z in bell], 0.14, 5, caps=False)
                for t in np.linspace(0.05, 0.95, 11):
                    h, z = np.interp(t, np.linspace(0, 1, 4), [b[0] for b in bell]), np.interp(t, np.linspace(0, 1, 4), [b[1] for b in bell])
                    k.box(0.16, 0.16, 0.34, x + sx * h, y + sy * h, z + 0.05)
    n = k.seg(24, 8)
    ring = lambda h, s=0.75: ring_shape(n, h, square=s)
    with k.use("copper"):
        loft(k, [(ring(3.55, 1), 38.3), (ring(3.2, 1), 38.75), (ring(2.95, 0.9), 40.1)], x, y)
        k.flat(Polygon(ring(2.95, 0.9) + [x, y]), 40.1)
    if k.lod == 2:
        with k.use("verdigris"):
            loft(k, [(ring(2.7), 40.1), (ring(2.75), 44.0), (ring(2.3), 45.3), (ring(1.2), 46.1), (ring(0.05), 46.3)], x, y)
        return
    with k.use("verdigris"):                                          # one sees the sky through the lantern
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.lathe([(0.55, 40.1), (0.5, 43.5)], 8, x + sx * 2.22, y + sy * 2.22)
        for i in range(4):
            with k.at(x, y, 40.1, yaw=90 * i):
                for q in (-1.32, -0.66, 0, 0.66, 1.32):
                    k.lathe([(0.2, 0), (0.16, 0.2), (0.15, 3.1), (0.25, 3.4)], 5, q, -2.55, crease=50)
                k.box(4.4, 0.25, 0.7, 0, -2.62, 0)
        loft(k, [(ring(2.65), 43.4), (ring(2.85), 43.5), (ring(2.85), 44.15), (ring(2.72), 44.25), (ring(2.62), 44.75), (ring(2.35), 45.35), (ring(1.85), 45.85), (ring(1.15), 46.15), (ring(0.05), 46.3)], x, y)
        k.flat(Polygon(ring(2.65) + [x, y]), 43.4, up=False)
    if k.lod == 0:
        with k.use("dark"), k.nocollide():                            # the square holes in the top
            for i in range(4):
                with k.at(x, y, 0, yaw=90 * i):
                    for h, z, t in ((2.56, 44.95, 25), (2.24, 45.5, 48)):
                        for q in np.linspace(-1.5, 1.5, 7) * (h / 2.6):
                            with k.at(q, -h - 0.03, z, pitch=-t):
                                k.mesh([[-0.13, -0.02, -0.17], [0.13, -0.02, -0.17], [0.13, -0.02, 0.17], [-0.13, -0.02, 0.17]], [[0, 1, 2], [0, 2, 3]])


def bath_front(k):
    """The monumental block over the bath door on Kelenhegyi ut: portal with figures, columns, gable, dome."""
    X0, Y0, Y1, G = 47.4, -9.9, 11.8, 5.9                             # G: level of the threshold
    with k.along((X0, Y0), (X0, Y1)) as L:
        c, a, b, rec = L / 2, 5.35, L - 5.35, 1.35
        blocks = (2.65, L - 2.65)
        with k.use("trim"):
            openings(k, L, 1.0, 8.0, [], depth=0.4) if k.lod == 2 else wall(k, L, 7.0, [arched(c, 0, 6.1, 14.1, "open")], x=0, z=1.0, depth=1.6)
        with k.use("rustic"):
            hole = [arched(c, 0, 6.1, 14.1, "open")]
            openings(k, L, 8.0, 10.6, hole, depth=1.6)
        low = [arched(q, 10.9, 1.15, 1.95) for q in blocks]
        rows = ((15.7, 3.1, 1.45), (20.7, 1.9, 1.5), (24.1, 1.9, 1.5))
        up = [eared(q, z, w, h, 0.2) for q in blocks for z, h, w in rows]
        hollow = [rect((a + b) / 2, 15.9, b - a, 10.0, "open")]
        with k.use("stone"):
            if k.lod < 2:
                wall(k, L, 27.0 - 10.6, low + up + hollow + [arched(c, 0, 6.1, 14.1, "open")], z=10.6, depth=0.35, back=rec)
            else:
                openings(k, L, 10.6, 27.0, low + up)
            with k.at(0, rec, 0):
                cols = [(-4.0, 1.4), (0, 3.0), (4.0, 1.4)]
                back = [eared(c + s, z, w, h, 0.2) for s, w in cols for z, h in ((16.35, 1.95), (19.3, 2.2), (22.95, 2.0))]
                openings(k, b - a, 14.0 if k.lod < 2 else 15.9, 25.95, back, x=a, depth=0.28)
        if k.lod < 2:
            for w in low + up:
                with k.use("trim"):
                    frame(k, w, 0.17, 0.07)
            for q in blocks:                                          # stone balcony, stone bowl, iron balcony over one another
                with k.use("trim"):
                    k.box(4.1, 1.05, 0.3, q, -0.5, 14.0, bottom=True); k.box(3.2, 0.7, 0.35, q, -0.35, 13.65, bottom=True); k.box(0.8, 0.5, 0.7, q, -0.25, 12.95, bottom=True)
                    parapet_bay(k, [(q - 2.05, 0), (q - 2.05, -1.02), (q + 2.05, -1.02), (q + 2.05, 0)], 14.3, 15.3, 0.16)
                    n = k.seg(8, 4)
                    k.lathe([(0.2, 18.85), (0.75, 19.35), (1.0, 19.5), (1.0, 20.65), (0.88, 20.7), (0.88, 19.7), (0, 19.7)], n * 2, q, 0.05, a0=180, a1=360)
                balcony(k, q, 23.9, 2.2, 0.8)
            with k.at(0, rec, 0):
                for s, w in cols:
                    balcony(k, c + s, 22.8, w + 0.7, 0.8)
                    if not s:
                        balcony(k, c, 19.15, w + 0.8, 0.85)
        with k.use("trim"):
            for q in (c - 2.45, c + 2.45):
                k.column(9.95, 0.6, q, 0.55, 15.95, n=10)
            for q in (a + 0.15, b - 0.15):
                k.column(9.95, 0.5, q, 0.6, 15.95, n=8)
            k.cornice([(a - 0.3, 0), (b + 0.3, 0)], 0.35, 0.4, z=15.6, kind="simple")
            for p, q in ((-0.0, a), (b, L)):
                k.cornice([(p, 0), (q, 0)], 0.4, 0.5, z=26.9, kind="simple")
            if not k.lod:                                             # row of small arches over the columns
                for i in range(22):
                    k.box(0.26, 0.24, 0.42, a + 0.25 + (b - a - 0.5) * i / 21, -0.1, 26.3)
            k.cornice([(a, 0), (b, 0)], 0.45, 0.4, z=26.75, kind="simple")
        # upper part: two blocks with three slits, a wide curved gable between them
        slits = [arched(q + s, 28.0, 0.42, 1.75 + (0.25 if not s else 0), "blind") for q in blocks for s in (-0.72, 0, 0.72)]
        n = (15, 9, 5)[k.lod]
        def hump(x0, x1, z, h):
            t = np.linspace(0, 1, n)
            return [(x0 + (x1 - x0) * q, z + h * (0.5 - 0.5 * math.cos(2 * math.pi * q)) ** 0.7) for q in t]
        top = [(0, 30.4), *hump(0.9, a - 0.9, 30.4, 1.0), (a, 30.4), *hump(a, b, 30.35, 3.2), (b, 30.4), *hump(b + 0.9, L - 0.9, 30.4, 1.0), (L, 30.4)]
        out = Polygon([(0, 27.3), (L, 27.3), *top[::-1]]).buffer(0)
        with k.use("stone"):
            if k.lod < 2:
                wall(k, L, 5, slits, depth=0.3, outline=out)
            else:
                k.plate(out, 0.6)
        if k.lod < 2:
            with k.use("trim"), k.at(0, -0.35, 0):                    # moulding that follows the line of the top
                k.plate(Polygon([*[(x, z - 0.28) for x, z in top], *[(x, z + 0.12) for x, z in top[::-1]]]).buffer(0), 0.75)
            with k.use("dark"):
                for p, _ in slits:
                    v, f = _flat(p)
                    k.mesh(np.column_stack([v[:, 0], np.full(len(v), 0.28), v[:, 1]]), f)
            with k.use("gold"):
                sign(k, "HOTEL·GELLÉRT·GYÓGYFÜRDŐ", 0.52, 0.05, c, 28.2)
            if not k.lod:
                with k.use("trim"):                                   # arms held by two griffins
                    k.blobs([(c, 0, 31.2, 0.75, 0.22, 0.95), (c, -0.05, 32.2, 0.4, 0.25, 0.3), ("cap", c - 1.0, -0.05, 30.6, c - 1.35, -0.1, 31.7, 0.32, 0.22), ("cap", c + 1.0, -0.05, 30.6, c + 1.35, -0.1, 31.7, 0.32, 0.22),
                             ("cap", c - 1.35, -0.05, 31.7, c - 2.1, 0, 31.5, 0.2, 0.1), ("cap", c + 1.35, -0.05, 31.7, c + 2.1, 0, 31.5, 0.2, 0.1), (c - 1.2, 0, 30.3, 0.9, 0.2, 0.2), (c + 1.2, 0, 30.3, 0.9, 0.2, 0.2)], 0.1, tris=450)
        portal(k, c, G)
    # sides and flat roof of the block
    for p, q in (((41.5, Y0), (X0, Y0)), ((X0, Y1), (40.6, Y1))):
        with k.along(p, q) as d, k.use("stone"):
            hol = [segmental(d / 2, z, 1.0, 1.8) for z in (12.4, 16.2, 20.4, 24.0)]
            openings(k, d, 1.0, 27.0, hol); openings(k, d, 27.0, 30.4, [arched(d / 2 + s, 28.0, 0.42, 1.75, "blind") for s in (-0.72, 0, 0.72)] if k.lod < 2 else [])
            with k.use("trim"):
                k.cornice([(0, 0), (d, 0)], 0.4, 0.5, z=26.9, kind="simple"); k.cornice([(0, 0), (d, 0)], 0.3, 0.35, z=30.2, kind="simple")
    with k.use("stone"):
        k.prism([(30.5, Y0), (41.5, Y0), (41.5, Y1), (30.5, Y1)], 26.0, 30.4, top=False)
    with k.use("flat"):
        k.flat([(30.5, Y0), (X0 - 0.6, Y0), (X0 - 0.6, Y1), (30.5, Y1)], 30.4)
    k.lamp(X0 + 0.6, (Y0 + Y1) / 2, 11.5, 9)


def portal(k, c, g):
    """Arch over the bath door: a cloud-like outer ring, a ring with rosettes, two half round piers with groups of figures."""
    z = 11.0
    if k.lod < 2:
        with k.use("trim"):
            with k.at(c, 0, 0):
                for r0, r1, d0, d1 in ((3.05, 3.75, 0.45, 0.0), (2.15, 3.05, 1.6, 0.45)):   # splayed reveal in two steps
                    a = np.linspace(0, math.pi, k.seg(18, 8) + 1)
                    for t, u in zip(a[:-1], a[1:]):
                        q = lambda r, t: (r * math.cos(t), r * math.sin(t))
                        (x0, h0), (x1, h1), (x2, h2), (x3, h3) = q(r1, t), q(r1, u), q(r0, u), q(r0, t)
                        k.face([[x0, d1 - 0.1, z + h0], [x1, d1 - 0.1, z + h1], [x2, d0 - 0.1, z + h2], [x3, d0 - 0.1, z + h3]])
                    for s in (-1, 1):
                        p = [[s * r1, d1 - 0.1, g - 1], [s * r1, d1 - 0.1, z], [s * r0, d0 - 0.1, z], [s * r0, d0 - 0.1, g - 1]]
                        k.face(p if s > 0 else p[::-1])
                with k.at(0, -0.5, z):
                    ring = Polygon([(4.75 * math.cos(t), 4.75 * math.sin(t)) for t in np.linspace(0, math.pi, k.seg(28, 10))] + [(3.75 * math.cos(t), 3.75 * math.sin(t)) for t in np.linspace(math.pi, 0, k.seg(28, 10))]).buffer(0)
                    k.plate(ring, 0.6)
                # outer ring: cushions with three rolls between them
                a = np.linspace(0.0, math.pi, k.seg(41, 15))
                r = 0.5 + 0.11 * np.abs(np.sin(a * 8)) ** 0.5
                k.tube([(5.0 * math.cos(t), -0.2, z + 5.0 * math.sin(t)) for t in a], r, 6)
                if not k.lod:
                    for t in np.linspace(0, math.pi, 9)[1:-1]:
                        with k.at(4.22 * math.cos(t), -0.5, z + 4.22 * math.sin(t), roll=math.degrees(t) - 90):
                            k.lathe([(0.0, 0.0), (0.34, 0.02)], 8)
                            for q in range(4):
                                k.sphere(0.2, 0.2 * math.cos(q * math.pi / 2), 0, 0.2 * math.sin(q * math.pi / 2), 4, 0.9)
            for s in (-1, 1):
                x = c + s * 4.75
                k.lathe([(1.75, g - 2.5), (1.75, g + 1.7), (1.62, g + 1.8), (1.3, g + 1.85), (1.3, g + 4.7), (1.6, g + 4.8), (1.62, g + 5.0), (1.78, g + 5.15), (1.78, g + 5.35), (1.6, g + 5.4), (0, g + 5.4)], 20, x, 0.05, a0=180, a1=360)
                if not k.lod:
                    for i in range(14):
                        t = math.pi * (1 + (i + 0.5) / 14)
                        k.box(0.12, 0.12, 0.16, x + 1.66 * math.cos(t), 0.05 + 1.66 * math.sin(t), g + 4.88)
                for i, t in enumerate(np.radians([196, 232, 268, 306, 344])):
                    pose = ("standing", "robe", "robe", "standing", "robe")[(i + (s > 0)) % 5]
                    k.statue(2.95 - 0.35 * (i % 2), pose, x + 1.42 * math.cos(t), 0.05 + 1.35 * math.sin(t), g + 1.8, yaw=math.degrees(t) + 90, tris=250)
        with k.use("gate"), k.at(0, 1.5, 0):
            p = arched(c, g, 4.3, 6.85)[0]
            v, f = _flat(p)
            k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v - [c - 2.15, g], aux=0.3)
            with k.use("iron"):
                frame(k, p, 0.12, 0.12, sill=False); k.box(4.3, 0.16, 0.45, c, -0.06, g + 2.75, bottom=True)
                for s in (-1.07, 0, 1.07):
                    k.box(0.1, 0.12, 2.75, c + s, -0.05, g)
        with k.use("gold"):
            sign(k, "SZENT", 0.3, 0.04, c, g + 5.3, 1.45); sign(k, "GELLÉRT", 0.34, 0.04, c, g + 4.85, 1.45); sign(k, "GYÓGYFÜRDŐ", 0.2, 0.04, c, g + 4.5, 1.45)
        with k.use("terrace"):
            k.box(9.0, 3.4, 0.14, c, 0.2, g - 0.13)
        for s, m in ((-1, "flagred"), (1, "canopy")):                 # flags at the sides of the arch
            with k.use("iron"):
                k.tube([(c + s * 5.4, 0, 15.6), (c + s * 5.6, -1.4, 17.4)], 0.04, 5)
            if s < 0 and not k.lod:
                for i, q in enumerate(("flagred", "plaster", "green")):
                    with k.use(q), k.nocollide():
                        x = c - 6.55 + 0.62 * i
                        p = [[x, -1.0, 15.5], [x + 0.62, -1.0, 15.5], [x + 0.62, -1.3, 17.2], [x, -1.3, 17.2]]
                        k.face(p); k.face(p[::-1])
    else:
        with k.use("trim"), k.at(c, -0.5, 0):
            k.arch(6.1, 8.1, 2.2, 0.6, 5.9, n=10)
        with k.use("gate"):
            k.box(4.4, 0.1, 6.8, c, -0.1, 5.9)


def bath_dome(k):
    """Main dome on its drum with round windows, eight turrets, and two small domes behind the gable."""
    x, y = 39.05, 0.7
    with k.use("stone"):
        k.lathe([(7.0, 30.4), (7.0, 34.1), (6.35, 34.4), (6.35, 38.2)], (32, 24, 16)[k.lod], x, y)
    with k.use("trim"):
        k.lathe([(6.35, 38.1), (6.75, 38.35), (6.75, 38.7), (6.3, 38.85)], (32, 24, 16)[k.lod], x, y)
        k.lathe([(7.0, 33.7), (7.3, 33.9), (7.3, 34.2), (6.8, 34.35)], (32, 24, 16)[k.lod], x, y)
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            k.lathe([(0.8, 30.4), (0.8, 34.9), (0.95, 35.0), (0.95, 35.25), (0.72, 35.4), (0.72, 35.9), (0.5, 36.3), (0.0, 36.55)], 7, x + 7.0 * math.cos(a), y + 7.0 * math.sin(a))
    if k.lod < 2:
        for i in range(16):
            a = 360 * i / 16
            t = math.radians(a)
            with k.at(x + 6.36 * math.cos(t), y + 6.36 * math.sin(t), 36.4, yaw=a + 90):
                p = round_(0, 0, 0.72, n=8)[0]
                with k.use("dark"):
                    v, f = _flat(p)
                    k.mesh(np.column_stack([v[:, 0], np.full(len(v), -0.09), v[:, 1]]), f)
                with k.use("trim"):
                    frame(k, p, 0.2, 0.2, sill=False)
                    if not k.lod:
                        k.box(0.5, 0.25, 0.5, 1.24, -0.05, -1.5); k.box(0.35, 0.22, 2.0, 1.24, -0.05, -1.0)
    prof = [(6.12, 38.8), (6.05, 39.8), (5.75, 41.2), (5.15, 42.7), (4.25, 44.1), (3.3, 45.05), (2.5, 45.55)]
    with k.use("dome"):
        k.lathe(prof, 40, x, y, crease=60)
        k.lathe([(2.55, 45.5), (2.72, 45.6), (2.65, 45.75), (1.3, 46.25), (0.35, 46.45), (0.0, 46.75)], 24, x, y)
    if k.lod == 0:
        with k.use("trim"):
            for i in range(16):                                       # broad ribs, and the fluting of the lower half
                a = 2 * math.pi * (i + 0.5) / 16
                pts = np.array(prof)
                k._strip(np.column_stack([x + pts[:, 0] * math.cos(a), y + pts[:, 0] * math.sin(a), pts[:, 1]]), (-math.sin(a), math.cos(a), 0), 0.42, 0.13, center=(x, y, 40.0))
        if not k.lod:
            with k.use("dome"):
                for i in range(80):
                    if i % 5:
                        a = 2 * math.pi * (i + 2.5) / 80
                        k.tube([(x + q * math.cos(a), y + q * math.sin(a), z) for q, z in ((6.1, 38.95), (5.72, 41.3), (5.28, 42.4))], [0.15, 0.14, 0.03], 3, caps=False)
            with k.use("dark"), k.nocollide():
                for i in range(16):
                    a = 360 * i / 16
                    t = math.radians(a)
                    with k.at(x + 4.95 * math.cos(t), y + 4.95 * math.sin(t), 43.1, yaw=a + 90, pitch=-32):
                        k.box(0.32, 0.1, 0.32, 0, 0, 0)
    for q, m in ((-7.3, "slate"), (8.8, "dome")):
        with k.use("stone"):
            k.lathe([(2.15, 30.4), (2.15, 32.3), (2.3, 32.4), (2.3, 32.65), (2.05, 32.7)], 24, 44.5, q)
        with k.use(m):
            k.dome(2.1, 2.75, 44.5, q, 32.7, n=18, rows=5, ribs=9 if k.lod == 0 else 0, rib=(0.14, 0.06))


def west_tower(k):
    """Tower at the upper end of the bath: square foot, eight-sided storey with battlements, drum, dome."""
    x, y = 37.0, 39.9
    foot = [(32.0, 36.2), (41.0, 36.0), (41.0, 44.2), (32.1, 44.3)]
    with k.use("stone"):
        for i, L in enumerate(k.sides(foot)):
            openings(k, L, 1.0, 28.6, [eared(L / 2 + s, z, 1.2, 2.2, 0.2) for z in (12.5, 16.2, 20.0, 23.8) for s in (-1.7, 1.7)] if k.lod < 2 or i in (1, 2) else [])
            with k.use("trim"):
                k.cornice([(0, 0), (L, 0)], 0.4, 0.5, z=28.3, kind="simple")
    with k.use("flat"):
        k.flat(foot, 28.7)
    oct_ = lambda r: [(x + r * math.cos(math.radians(22.5 + 45 * i)), y + r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    with k.use("stone"):
        for L in k.sides(oct_(4.2)):
            openings(k, L, 28.6, 33.4, [arched(L / 2, 29.6, 0.75, 1.9)] if k.lod < 2 else [], depth=0.3)
            if not k.lod:
                k.plate(Polygon([(0, 33.4), (L, 33.4), (L, 34.0), (L * 0.75, 33.7), (L / 2, 34.15), (L * 0.25, 33.7), (0, 34.0)]), 0.3)
        k.lathe([(2.95, 33.4), (2.95, 37.5)], 28, x, y)
    with k.use("flat"):
        k.flat(oct_(4.2), 33.4)
    with k.use("trim"):
        for q, r in oct_(4.2):
            k.lathe([(0.42, 28.8), (0.42, 34.3), (0.55, 34.45), (0.4, 34.75), (0.0, 35.4)], 8, q, r)
        k.lathe([(2.95, 37.2), (3.25, 37.45), (3.25, 37.7), (2.9, 37.85)], 28, x, y)
    if k.lod < 2:
        with k.use("dark"):
            for i in range(10):
                a = 36 * i
                t = math.radians(a)
                with k.at(x + 2.98 * math.cos(t), y + 2.98 * math.sin(t), 0, yaw=a + 90):
                    k.box(0.5, 0.08, 1.2, 0, 0, 35.6)
    with k.use("dome"):
        k.lathe([(2.92, 37.8), (2.9, 38.7), (2.65, 39.7), (2.1, 40.7), (1.2, 41.5), (0.4, 41.9), (0.0, 42.1)], 28, x, y, crease=60)


def terrace(k):
    """Restaurant terrace on the corner to the square, with a stone balustrade."""
    edge = [(43.3, -34.7), (50.0, -34.7), (54.3, -33.5), (57.5, -29.5), (58.2, -23.5), (56.8, -18.1), (54.1, -15.2), (50.5, -14.3), (50.7, -10.0), (47.4, -9.9)]
    p = Polygon([*edge, (41.0, -9.9), (41.0, -34.7)])
    with k.use("stone"):
        k.prism(p, 0.5, 4.5, top=False)
    with k.use("terrace"):
        k.flat(p, 4.55)
    with k.use("trim"):
        balustrade(k, edge[:-2], 1.0, 4.55, step=0.42, post=3.2)
        if k.lod < 2:
            k.sweep([(0.0, 0.0), (0.14, 0.05), (0.14, 0.25), (0, 0.3)], edge[:-2], z=4.2)
        for q in edge[1:-2:2]:
            if k.lod == 0:
                k.lathe([(0.2, 5.6), (0.42, 5.9), (0.42, 6.05), (0.3, 6.1)], 8, *q)
    if k.lod == 0:                                                   # steps from the street beside the bath door
        with k.use("terrace"):
            for i in range(4):
                k.box(1.6, 0.34, 0.6, 51.6, -9.6 + 0.34 * i, 4.0 - 0.16 * i)


def back(k):
    """Everything behind the fronts: courtyard side with two copper-roofed stair towers, the halls of the bath with their glass roofs."""
    top = 27.2
    with k.use("plaster"):
        court = [(3.0, -8.0), (-42.0, -10.6)]
        with k.along(*court) as L:
            holes = [rect(x, z, 1.5, 2.1) for x in np.arange(3.0, L - 2, 3.6) for z in (15.6, 19.2, 22.9)]
            openings(k, L, 12.0, top, holes if k.lod < 2 else holes[::2], plain=True)
            crest(k, 0, L, [8.0, 13.5, 24.0, 32.0, 36.5], top, top + 0.7, top + 2.2, 0.4, wide=1.6)
        for p, q in (((27.6, -9.9), (27.6, -27.0)), ((27.6, 11.8), (27.6, -9.9)), ((27.6, 36.2), (27.6, 11.8)), ((27.6, -27.0), (3.0, -27.0)), ((3.0, -27.0), (3.0, -8.0))):
            with k.along(p, q) as L:
                openings(k, L, 12.0, EAVES, [rect(x, z, 1.4, 2.0) for x in np.arange(2.2, L - 1, 3.6) for z in (15.6, 19.2, 22.9)] if k.lod < 2 else [], plain=True)
        with k.along((-41.9, -7.75), (-50.2, -5.85)) as L:            # end walls of the south wing and of the wing with the west tower
            openings(k, L, 1.0, top, [rect(x, z, 1.4, 2.0) for x in (2, 5.6) for z in (12.0, 15.6, 19.2, 22.9)], plain=True)
        with k.along((-41.9, -10.7), (-41.9, -7.75)) as L:
            openings(k, L, 1.0, top, [], plain=True)
        with k.along((40.9, 36.25), (27.6, 36.2)) as L:
            openings(k, L, 1.0, EAVES, [rect(x, z, 1.4, 2.0) for x in (7.5, 11.0) for z in (12.0, 15.6, 19.2, 22.9)] if k.lod < 2 else [], plain=True)
        for p, q in (((41.0, -9.9), (27.6, -9.9)), ((27.6, 11.8), (40.0, 11.8))):                                    # ends of the side wings beside the domed block
            with k.along(p, q) as L:
                openings(k, L, 12.0, EAVES, [], plain=True)
    with k.use("flat"):
        k.flat([(3.0, -27.0), (3.0, -8.0), (27.6, -8.0), (27.6, -27.0)], 12.1)                                  # floor of the inner court
        k.flat([(-42.0, -27.0), (-42.0, -10.6), (3.0, -8.0), (3.0, -27.0)], top)
    with k.use("greenroof"):                                          # low metal roof between the stair towers
        inset_roof(k, -26.5, -8.0, -27.0, -12.5, [(0, top), (0.6, top + 2.6), (7.25, top + 4.4)])
    for x in (-9.0, -29.0):
        with k.use("plaster"):
            k.box(6.4, 5.6, 5.0, x, -11.6, top - 1.0)
        with k.use("copper"):
            n = k.seg(18, 8)
            loft(k, [(ring_shape(n, r, 0.8), z) for r, z in ((3.4, top + 3.9), (2.9, top + 4.5), (2.35, top + 5.2), (2.2, top + 6.0), (1.9, top + 6.7), (1.1, top + 7.2), (0.05, top + 7.4))], x, -11.6)
    # halls: outer walls, flat roofs, the long glass vault from the door to the south, the glass roof of the pool
    low = Polygon([(23.0, 35.9), (22.7, 40.3), (20.8, 40.3), (20.6, 46.6), (1.3, 46.2), (-0.1, 47.3), (-16.8, 47.1), (-18.2, 45.9), (-37.7, 45.9), (-37.7, 40.5), (-40.0, 40.5),
                   (-39.8, 27.7), (-40.0, 19.4), (-39.4, 9.6), (-42.4, 9.6), (-43.4, 8.4), (-43.3, 5.3), (-42.2, 5.3), (-40.8, -2.2), (-42.0, -5.2), (-42.0, -10.6), (27.6, -8.0), (27.6, 36.0)]).buffer(0)
    h = 15.2
    if k.lod < 2:
        with k.use("plaster"):
            for L in k.sides(low.simplify(0.6)):
                openings(k, L, 0.0, h, [arched(x, 10.3, 1.7, 3.2) for x in np.arange(2.8, L - 1.5, 7.2)] if k.lod == 0 else [], depth=0.25, glass="tall")
                with k.use("trim"):
                    k.cornice([(0, 0), (L, 0)], 0.35, 0.4, z=h - 0.6, kind="simple")
    else:
        with k.use("plaster"):
            k.prism(low.simplify(2.5), 0, h, top=False)
    with k.use("flat"):
        k.flat(low.simplify(0.6), h - 0.5)
    m = k.seg(14, 5)
    a = np.linspace(0, math.pi, m + 1)
    with k.use("skylight"):
        g = np.array([[(x, 1.0 - 5.2 * math.cos(t), h - 0.4 + 3.4 * math.sin(t)) for t in a] for x in np.linspace(27.6, -40.5, 13 if k.lod < 2 else 2)])
        grid_mesh(k, g)
    with k.use("plaster"):
        with k.at(-40.5, 1.0, 0, yaw=-90):
            k.plate(Polygon([(-5.6, h - 0.5), (5.6, h - 0.5), *[(5.6 * math.cos(t), h - 0.4 + 3.9 * math.sin(t)) for t in a]]), 0.4)
    with k.use("slate"):                                              # oval roof over the crossing
        loft(k, [(ring_shape(k.seg(22, 10), 1, 0.0) * [7.2 * r, 5.9 * r], z) for r, z in ((1.0, 18.4), (0.97, 19.3), (0.8, 21.6), (0.5, 23.4), (0.22, 24.3), (0.01, 24.6))], 1.5, 1.0)
    with k.use("trim"):
        loft(k, [(ring_shape(k.seg(22, 10), 1, 0.0) * [7.5, 6.2], z) for z in (h - 0.5, 18.5)], 1.5, 1.0)
    with k.use("skylight"):
        inset_roof(k, -37.0, -13.0, 11.0, 36.0, [(0.0, h), (12.0, h + 4.2)], hips=(True, True))
    with k.use("trim"):
        if k.lod < 2:
            k.prism(Polygon([(-37.5, 10.5), (-12.5, 10.5), (-12.5, 36.5), (-37.5, 36.5)], [[(-37, 11), (-37, 36), (-13, 36), (-13, 11)]]), h - 0.5, h + 0.35)
    for x, y in ((-40.0, -6.5), (-39.5, 8.0), (-36.0, 42.5), (12.0, 42.0)):   # small domed pavilions
        with k.use("trim"):
            k.box(4.4, 4.4, 3.0, x, y, h - 0.5)
        with k.use("slate"):
            k.dome(2.1, 2.2, x, y, h + 2.5, n=12, rows=3)


def roofs(k):
    for x0, x1 in ((-49.5, -17.6), (2.0, 34.0)):                      # river wings: red tiles at the eaves, a steep dark band, flat brown top (heights from photograph 01)
        for m, *steps in (("red", (-0.45, EAVES - 0.1), (0.9, 27.85)), ("mansard", (0.9, 27.85), (1.8, 30.1)), ("brown", (1.8, 30.1), (7.6, 32.8))):
            with k.use(m):
                inset_roof(k, x0, x1, -41.4, -26.2, steps)
    with k.use("red"):
        inset_roof(k, 26.5, 40.0, -41.0, -8.6, [(-0.45, EAVES - 0.1), (3.6, 30.6), (6.75, 32.0)][:: 1 if k.lod < 2 else 2], hips=(True, True))
        inset_roof(k, 26.5, 39.2, 9.0, 37.0, [(-0.45, EAVES - 0.1), (3.6, 30.6), (6.35, 31.8)][:: 1 if k.lod < 2 else 2], hips=(True, True))
    # south wing along Kemenes utca, which stands at an angle
    a, b, c, d = np.array((-57.3, -38.5)), np.array((-49.6, -6.0)), np.array((-36.0, -9.0)), np.array((-43.4, -40.0))
    with k.use("red"):
        k.hip_roof([a, d, c, b], 5.2, EAVES - 0.1, 0.3)
    if k.lod == 0:                                                   # spikes on the ends of the ridges and little roof windows
        with k.use("iron"):
            for x, y, z in ((-41.9, -33.8, 32.8), (-25.2, -33.8, 32.8), (9.6, -33.8, 32.8), (26.4, -33.8, 32.8), (33.2, -15.4, 32.0), (33.2, -34.2, 32.0), (32.9, 15.4, 31.8), (32.9, 30.6, 31.8)):
                k.lathe([(0.08, -0.2), (0.05, 0.6), (0.14, 0.75), (0.05, 0.9), (0.0, 1.9)], 5, x, y, z)
        for x in (-41, -33.5, -26, 10, 18, 26):
            with k.use("trim"):
                k.box(1.3, 1.6, 0.9, x, -28.3, 28.4)


def build(k):
    materials(k)
    south = [x + 51.0 for x in (-46.95, -42.3, -37.75, -33.2, -28.7, -24.1, -19.6)]
    north = [x - 1.9 for x in (4.3, 8.75, 13.4, 18.0, 22.55, 27.3, 31.9)]
    with k.along((-51.0, -43.2), (-17.5, -43.2)) as L:
        wing(k, L, south, (2, 3, 4), shops=0.3)
    with k.along((1.9, -43.2), (36.0, -43.2)) as L:
        wing(k, L, north, (2, 3, 4), shops=1.55)
    tower(k, -52.9, -38.35, 232, shops=0.2)
    tower(k, 38.0, -38.1, 308, shops=1.75)
    with k.along((42.3, -36.0), (42.3, -9.9)) as L:                   # side to the hill, over the terrace
        wing(k, L, [y + 36.0 for y in (-31.3, -25.9, -20.9, -16.1, -12.0)], (1, 2, 3), low=1.0, shops=None)
    with k.along((40.8, 11.8), (40.9, 36.3)) as L:
        wing(k, L, [2.9, 7.6, 12.3, 17.0, 21.6], (), low=1.0, shops=None, arches=False, cup=False)
    for p, q, ax in (((-50.1, -5.7), (-53.4, -20.4), 3), ((-53.4, -20.4), (-57.7, -37.9), 4)):
        with k.along(p, q) as L:
            wing(k, L, [L * (i + 0.5) / ax for i in range(ax)], (), shops=None)
    main_block(k); main_roof(k); bath_front(k); bath_dome(k); west_tower(k); terrace(k); back(k); roofs(k)
    # flood lights: at the foot of the fronts and between the storeys
    for x in (-46, -34, -23, 7, 18, 29):
        k.flood(x, -50.5, 0.6, 150)
        k.flood(x, -44.6, 11.6, 14)
    k.flood(-7.8, -62, 1.0, 420, (0, 1)); k.flood(-59, -47, 0.5, 110); k.flood(47, -47, 1.0, 110)
    for y in (-30, -20):
        k.flood(50, y, 5.2, 90)
    k.flood(68, 1, 6.5, 420, (-1, 0)); k.flood(54, -7, 6.5, 60); k.flood(54, 9, 7.2, 60)
    for a in range(0, 360, 60):
        k.flood(39.05 + 9.6 * math.cos(math.radians(a)), 0.7 + 9.6 * math.sin(math.radians(a)), 31.2, 26)
    k.flood(-7.8, -49, 29.0, 60, (0, 1)); k.flood(50, 40, 12, 120)
    k.lamp(-7.8, -48.8, 4.4, 8)


SITE = Site(E, N, FRONT)
OUTLINE = [(-58.4, -38.2), (-57.0, -42.4), (-53.0, -44.0), (-18.5, -43.6), (-18.4, -47.5), (2.9, -47.5), (2.9, -43.6), (37.5, -43.7), (41.5, -42.6), (43.4, -39.4), (43.5, -34.9), (50.0, -34.9), (54.4, -33.6), (57.7, -29.5), (58.4, -23.5),
           (57.0, -18.0), (54.1, -15.0), (50.8, -14.1), (50.8, -9.9), (47.6, -9.9), (47.5, 11.9), (41.0, 11.9), (41.2, 44.4), (20.8, 46.8), (-37.9, 46.1), (-40.2, 40.5), (-40.0, 9.8), (-43.5, 8.4), (-42.2, -5.3), (-50.3, -5.6), (-53.6, -20.3)]
PADS = [([(-49, -56), (-24, -56), (-24, -42), (-49, -42)], 0.0), ([(-20, -57), (6, -57), (6, -42), (-20, -42)], -0.05), ([(10, -56), (44, -56), (44, -42), (10, -42)], 0.3),   # pavement: river front,
        ([(47, -44), (58, -44), (58, -37), (47, -37)], 1.2), ([(56.5, -34), (62, -34), (62, -24), (56.5, -24)], 2.2), ([(55, -20), (60, -20), (60, -13), (52, -13)], 3.5),                  # round the terrace,
        ([(47.5, -9), (59, -9), (59, -4), (47.5, -4)], 4.9), ([(47.5, -3), (57, -3), (57, 5), (47.5, 5)], 5.8), ([(47.5, 6.5), (54, 6.5), (54, 12), (47.5, 12)], 6.5)]                       # at the bath door
G = Ground(E, N, FRONT, GROUND)
for x, y0, y1, z in ((62, -34, -24, 2.2), (60, -20, -13, 3.5), (59, -9, -4, 4.9), (57, -3, 5, 5.8), (54, 6.5, 12, 6.5)):                                       # down to Kelenhegyi ut
    PADS += G.apron([(x, y0), (x, y1)], z, 9, step=4)
PADS += G.apron([(10, -56), (44, -56), (44, -46)], 0.30, 9) + G.apron([(47, -44), (58, -44), (58, -37)], 1.2, 9) + G.apron([(-49, -42), (-49, -56), (-24, -56)], 0.0, 9)                                                                                                                 # Kemenes utca climbs from the corner

if __name__ == "__main__":
    save_weight()
    export("gellert_bath", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w46769968"], cut=[OUTLINE], pads=PADS,
           info={"name": "Gellért Bath and Hotel", "year": 1918, "architect": "Ármin Hegedűs, Artúr Sebestyén, Izidor Sterk"})
