"""Former headquarters of the Hungarian army, Disz ter 17: Mor Kallina, 1895 to 1897; burnt out in 1945, a ruin of two storeys until 2020, built again since. In April 2026 the front with the dome stood finished,
the south front was still bare concrete; the model shows the whole house finished.

Measured: front to the square from three photographs together (2022 bare concrete, May 2025, April 2026), three pixels off: stone ground floor 16.1 m wide and 1.7 m before the wall with the dome, wings 4.8 m behind that
wall, belt cornice 10.15, order up to 26.0, pediment 29.45, attic 29.85, ring of the dome 39.9, needle 52 m above the square; axes of the wings 4.6 m apart. South front from a photograph of April 2026 with a known
position. Plan from the map, but there the block with the dome is too wide (24 m): the aerial photograph shows 16.
Guessed: everything between the two fronts (west and east side repeat them), courtyard, and the stone ornament of the south front, for which postcards of 1903 to 1907 were followed.

z = 0 is the pavement before the front; the ground rises to +2.8 m at the back.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import arched, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -267.37, 108.44, 319.0, 160.75
FOOT = -1.6
PLINTH, RUST, BELT, EAVE, TOP, RAIL = 2.2, 9.1, 10.15, 24.45, 25.0, 26.15  # plinth, end of the bossed stones, belt cornice, main cornice from and to, balustrade
BASE, BF = 8.0, -1.67                                              # half width and front of the stone ground floor of the block with the dome
HALF, WALL = 7.7, -0.2                                             # the same for its upper floors
YW, XE, XW, ROUND = 4.6, -21.6, 22.5, 1.5                          # front of the wings, their outer corners, radius of these corners
SW, SE, KINK = (29.96, 32.44), (-15.4, 45.49), (-21.8, 27.2)
COLUMNS, AXIS = (-6.73, -2.72, 2.72, 6.73), 4.78                   # columns; side axes of the block
DOME = (0.0, 8.4)                                                  # middle of the dome
CURVE = [(6.6, 31.3), (6.53, 32.5), (6.3, 33.7), (5.95, 34.8), (5.5, 35.9), (4.95, 36.9), (4.3, 37.8), (3.5, 38.6), (2.75, 39.2), (1.95, 39.75)]  # half width of the dome and height


def materials(k):
    new = 0.68                                                     # stone and plaster of 2022 to 2026: below 0.7 the game does not make them old (weathered() in models.js)
    k.material("stone", "#dbd5ca", rough=new, pattern="ashlar", size=(1.9, 0.62), line=0.01, color2="#bfb7a9", color3="#d2cbbe", vary=0.05)
    k.material("boss", "#d3ccb9", rough=new, pattern="rustic", size=(1.55, 0.6), line=0.03, color2="#837b6b", vary=0.06)
    k.material("wedge", "#d6cfbd", rough=new, vary=0.05)
    k.material("wall", "#dacdae", rough=new, pattern="rustic", size=(60.0, 0.75), line=0.018, color2="#a0946f", vary=0.03)
    k.material("trim", "#e0dace", rough=new, vary=0.04)
    k.material("wave", "#e2dcd0", rough=new, pattern="carved", motif="scroll", size=(1.0, 0.5), color2="#b6ad9c", strength=1.2)
    k.material("arms", "#e0dace", rough=new, pattern="carved", motif="leaves", size=(0.7, 1.25), color2="#b9b0a0", strength=1.3)
    k.material("glass", "#33404a", rough=0.1, kind="window", pattern="panes", size=(0.75, 1.5), line=0.08, color2="#2f4b47", sash="transom", inside="hall", lit=0.3)
    k.material("dark", "#2b2b2a", rough=0.8)
    k.material("grille", "#1d2021", rough=0.5, metal=0.4, pattern="lattice", scrolls=True, size=(0.9, 1.1), line=0.05)
    k.material("lace", "#dcd6ca", rough=new, pattern="lattice", size=(0.42, 9.0), line=0.17)
    k.material("zinc", "#7c888d", rough=0.5, metal=0.25, pattern="seams", size=(0.45, 0.45), line=0.015, color2="#616c71", vary=0.1)
    k.material("zinc_trim", "#87939a", rough=0.5, metal=0.25, vary=0.08)
    k.material("pane", "#2c3a44", rough=0.25, pattern="diamond", size=(1.1, 1.1), line=0.03, color2="#3b4a54", color3="#7e8b90", vary=0.05)
    k.material("slate", "#4a4e52", rough=0.75, pattern="tiles", size=(0.3, 0.3), line=0.015, color2="#3a3d41", vary=0.08)
    k.material("bronze", "#5a6b68", rough=0.55, metal=0.35, vary=0.1)
    k.material("plaque", "#7c4038", rough=0.35)
    k.material("gold", "#c69a3a", rough=0.35, metal=0.7)
    k.material("statue", "#e6e1d8", rough=new)


# ---- parts that come back --------------------------------------------------------------------------------------------------------------------
# rich: 2 = front to the square, 1 = west and south side, 0 = east side, which nobody comes near

def fan(k, x, z, r, out, n=9, d=0.1, key=0.0, straight=0.0):
    """Wedge stones round an arch with its centre at (x, z): from the radius r outwards by `out`; key: how much higher the middle stone is. straight: half width of a window with a flat head instead of an arch."""
    if k.lod:
        return
    with k.use("wedge"):
        if straight:
            if out < 0.5:                                          # low ones over the small windows: one stone
                s8.relief(k, Polygon([(x - straight, z), (x + straight, z), (x + straight * 1.3, z + out), (x - straight * 1.3, z + out)]), d)
                return
            for i in (-1, 0, 1):
                a, b = (i - 0.5) * 2 * straight / 3 + 0.02, (i + 0.5) * 2 * straight / 3 - 0.02
                s8.relief(k, Polygon([(x + a, z), (x + b, z), (x + b * 1.55, z + out), (x + a * 1.55, z + out)]), d)
            return
        for i in range(n):
            a, b = math.pi * i / n + 0.018 / r * 1.5, math.pi * (i + 1) / n - 0.018 / r * 1.5
            q = r + out + (key if i == n // 2 else 0)
            m = (a + b) / 2
            s8.relief(k, Polygon([(x + r * math.cos(a), z + r * math.sin(a)), (x + q * math.cos(a), z + q * math.sin(a)), (x + q * math.cos(m) * 1.01, z + q * math.sin(m) * 1.01), (x + q * math.cos(b), z + q * math.sin(b)), (x + r * math.cos(b), z + r * math.sin(b)), (x + r * math.cos(m), z + r * math.sin(m))]).buffer(0), d)


def north_bay(k, x, rich=2):
    """Windows over each other on an axis of the wings: barred ground floor, mezzanine, arched main floor, pair in a stone frame at the top."""
    ops = [rect(x, 2.66, 1.3, 2.14), rect(x, 6.5, 1.3, 2.2), kb.round_top(k, x, 11.15, 1.75, 4.4), rect(x - 0.62, 17.9, 0.88, 2.86), rect(x + 0.62, 17.9, 0.88, 2.86)]
    if k.lod == 2:
        return ops[1:3] + [rect(x, 17.9, 2.1, 2.86)]
    if rich == 2:
        fan(k, x, 4.8, 0, 0.95, straight=0.65); fan(k, x, 8.7, 0, 0.42, straight=0.65)
    with k.use("trim"):
        s8.frame(k, ops[2], 0.34, 0.12)
        s8.block(k, x - 1.2, x + 1.2, 10.95, 11.15, 0.24)
        ring = shapely.box(x - 1.5, 17.55, x + 1.5, 21.15).difference(shapely.union_all([o[0] for o in ops[3:]]))
        s8.relief(k, ring, 0.12)
        s8.strip(k, 3.3, x, 21.5, 0.3, 0.42)
        s8.strip(k, 3.3, x, 17.35, 0.22, 0.34)
        if k.lod == 0 and rich == 2:
            for a in (-1.15, 0, 1.15):
                kb.console(k, x + a, 21.05, 0.24, 0.47, 0.28, False)
            for a in (-1.2, 1.2):
                kb.console(k, x + a, 16.85, 0.24, 0.5, 0.26, False)
            kb.palmette(k, x, 16.45, 0.5, 0.16, 5, 0, 150)         # ornament between the floors
        if k.lod == 0 and rich:
            s8.relief(k, Polygon([(x - 0.17, 15.35), (x + 0.17, 15.35), (x + 0.27, 16.0), (x - 0.27, 16.0)]), 0.26)   # keystone
            for s in (-1, 1):                                      # blocks at the springing of the arch
                s8.block(k, x + s * 1.05 - 0.2, x + s * 1.05 + 0.2, 14.5, 14.72, 0.18)
    if k.lod == 0 and rich:
        with k.use("grille"):
            s14.sheet(k, shapely.box(x - 0.65, 2.66, x + 0.65, 4.8), 0.03)
    with k.use("trim"):
        kb.sill_rail(k, x, BELT, 10.95, 2.3, 0.3, 5 if rich == 2 else 0)
    return ops


def south_bay(k, x, rich=1, tall=False, top="single"):
    """Windows over each other on an axis of the south front: barred ground floor, mezzanine, main floor with a gable, second floor, attic."""
    up = [rect(x, 20.35, 1.2, 2.4)] if top == "single" else [rect(x - 0.5, 21.2, 0.72, 1.3), rect(x + 0.5, 21.2, 0.72, 1.3)]
    main = rect(x, 10.75, 1.5, 3.7) if tall else rect(x, 11.4, 1.35, 2.6)
    ops = [rect(x, 2.9, 1.2, 1.75), rect(x, 5.95, 1.2, 1.4), main, rect(x, 16.2, 1.3, 2.2)] + up
    if k.lod == 2:
        return ops[2:]
    if rich:
        fan(k, x, 4.65, 0, 0.85, straight=0.6)
    with k.use("trim"):
        for o in ops[2:5] if top == "single" else ops[2:]:
            s8.frame(k, o, 0.22, 0.1)
        s8.hood(k, x, 18.72, 2.1, "flat", 0.32, 0.24)
        s8.strip(k, 2.0, x, 15.95, 0.22, 0.26)
        if not tall:
            s8.hood(k, x, 14.35, 2.3, "triangle", 0.38, 0.24, 0.62)
            kb.sill_rail(k, x, BELT, 11.3, 2.0, 0.26, 4 if rich else 0)
        else:
            s8.hood(k, x, 14.75, 2.3, "segment", 0.34, 0.22, 0.45)
        if k.lod == 0 and rich:
            for s in (-1, 1):
                s8.block(k, x + s * 0.95 - 0.1, x + s * 0.95 + 0.1, 13.8 if not tall else 14.2, 14.35 if not tall else 14.75, 0.24)
            if top == "single":
                s8.strip(k, 1.8, x, 20.1, 0.2, 0.2)
    if k.lod == 0 and rich:
        with k.use("grille"):
            s14.sheet(k, shapely.box(x - 0.6, 2.9, x + 0.6, 4.65), 0.03)
    return ops


def side(k, L, north=(), south=(), rich=1, strips=(), top=EAVE, low=FOOT):
    """One straight side of the house: bossed ground floor, belt cornice, plaster above with the windows of the two kinds on the axes given; strips: stone strips (from, to)."""
    ops = [o for x in north for o in north_bay(k, x, rich)] + [o for x in south for o in south_bay(k, x, rich)]
    kb.window_wall(k, [o for o in ops if o[0].bounds[1] < 9], shapely.box(0, low, L, BELT - 0.3), "boss", flat=not rich)
    kb.window_wall(k, [o for o in ops if o[0].bounds[1] > 9], shapely.box(0, BELT - 0.3, L, top), "wall", flat=not rich)
    if k.lod == 2:
        return
    with k.use("boss"):
        s8.block(k, 0, L, low, PLINTH - 0.15, 0.2)
        s8.strip(k, L, L / 2, PLINTH - 0.15, 0.15, 0.2, ((1, 0), (0.3, 1)))
    with k.use("trim"):
        s8.block(k, 0, L, RUST, RUST + 0.24, 0.1)
        s8.block(k, 0, L, 17.0 if north else 19.3, 17.16 if north else 19.5, 0.08)
        s8.block(k, 0, L, 22.35 if north else 23.0, 22.5 if north else 23.18, 0.07)
        for a, b in strips:
            one = k.lod or not rich
            for i in range(1 if one else 11):                      # quoins, long and short in turn
                z, h = (BELT, 22.35 - BELT) if one else (BELT + 0.1 + 1.24 * i, 1.24)
                if z + h < 23.6:                                   # the teeth point away from the corner
                    s8.block(k, a - (0.18 if i % 2 and a > L / 2 else 0), b + (0.18 if i % 2 and a < L / 2 else 0), z, z + h, 0.05)


def crown(k, path, post=4.6, rich=1):
    """Belt cornice, main cornice with its brackets and the balustrade along a path round the house."""
    with k.use("trim"):
        if k.lod < 2:
            k.cornice(path, 0.42, 0.5, BELT - 0.5)
        kb.eaves(k, path, 1.0, TOP - EAVE, EAVE)
        if k.lod == 0 and rich:
            s8.modillions(k, path, step=0.95, w=0.3, d=0.85, h=0.42, z=EAVE - 0.4, inset=0.45)
            kb.soffit(k, path, 0.85, EAVE + 0.02)
        for a, b in zip(path[:-1], path[1:]):
            rail(k, a, b, TOP, rich, post)


def rail(k, a, b, z, rich, post=4.6):
    """Balustrade on the main cornice between two corners: turned posts on the front, a pattern elsewhere, a closed parapet on the short pieces of the round corners."""
    with k.along(a, b, z) as L:
        if k.lod == 2:
            k.face([(0, 0, 0), (L, 0, 0), (L, 0, RAIL - TOP), (0, 0, RAIL - TOP)])
        elif L > 3 and k.lod == 0 and rich:
            s8.balusters(k, [(0, 0.15), (L, 0.15)], RAIL - TOP, step=0.54, post=post, w=0.34, r=0.13, n=5, grade="far", lace=None if rich == 2 else "lace")
        else:
            k.box(L, 0.3, RAIL - TOP, L / 2, 0.15)


def trophy(k, x, z, w, h, y=WALL):
    """Arms and flags in low relief round a helmet, a wreath below it: carved field of about w x h over the windows of the block."""
    if k.lod:
        return
    with k.use("trim"), k.at(0, y, 0):
        for s in (-1, 1):
            for a, t in ((0.95, 0.055), (0.62, 0.05), (0.3, 0.05)):   # poles of flags and spears
                kb.stroke(k, [(x - s * w * 0.14, z - h * 0.3), (x + s * w * a * 0.5, z + h * (0.5 if a < 0.9 else 0.28))], t, 0.12, 0, (1, 1, 0.6))
            kb.boss(k, [(x + s * w * 0.12, z), (x + s * w * 0.4, z + h * 0.1), (x + s * w * 0.46, z + h * 0.36), (x + s * w * 0.3, z + h * 0.3), (x + s * w * 0.18, z + h * 0.36)][::s], 0.2)   # cloth
            kb.boss(k, kb.oval(x + s * w * 0.3, z - h * 0.16, w * 0.13, h * 0.2, 8), 0.24, 0, 0.06)   # shield
            kb.stroke(k, [(x + s * w * 0.1, z - h * 0.34), (x + s * w * 0.32, z - h * 0.46), (x + s * w * 0.47, z - h * 0.3)], 0.1, 0.14, 0, (0.6, 1, 0.3))
        kb.boss(k, kb.oval(x, z + h * 0.1, w * 0.1, h * 0.17, 8), 0.34, 0, 0.1)
        kb.stroke(k, [(x - w * 0.12, z + h * 0.02), (x, z - h * 0.03), (x + w * 0.12, z + h * 0.02)], 0.07, 0.34, 0, (0.7, 1, 0.7))
        kb.stroke(k, [(x + w * 0.05, z + h * 0.24), (x - w * 0.02, z + h * 0.44), (x - w * 0.12, z + h * 0.32)], 0.08, 0.26, 0, (0.6, 1, 0.4))
        kb.stroke(k, [(x + w * 0.13 * math.cos(a), z - h * 0.24 + h * 0.15 * math.sin(a)) for a in np.linspace(-3.6, 0.46, 8)], 0.09, 0.2, 0, (0.7, 1.1, 0.7))


# ---- the block with the dome -----------------------------------------------------------------------------------------------------------------

def ground_floor(k):
    """Bossed stone with three arches and iron gates, and the terrace on it that carries the columns."""
    mid, left, right = arched(0, 0.0, 3.3, 7.4, "door"), arched(-4.76, PLINTH, 2.0, 4.4), arched(4.76, PLINTH, 2.0, 4.4)
    if k.lod == 2:
        mid, left, right = [kb.round_top(k, x, z, w, h) for x, z, w, h in ((0, 0.0, 3.3, 7.4), (-4.76, PLINTH, 2.0, 4.4), (4.76, PLINTH, 2.0, 4.4))]
    with k.at(0, BF, 0):
        with k.use("boss"):
            if k.lod < 2:
                k.wall(1, 1, [mid, left, right], 0.75, outline=shapely.box(-BASE, FOOT, BASE, BELT - 0.3), glass="dark", door="dark", reveal="wedge")
            else:
                s14.sheet(k, shapely.box(-BASE, FOOT, BASE, BELT - 0.3), 0.0)
                with k.use("dark"):
                    for o in (mid, left, right):
                        s14.sheet(k, o[0], -0.04)
        if k.lod < 2:
            for a, b in ((-BASE - 0.02, -1.75), (1.75, BASE + 0.02)):
                with k.use("boss"):
                    s8.block(k, a, b, FOOT, PLINTH - 0.15, 0.18)
                    s8.strip(k, b - a, (a + b) / 2, PLINTH - 0.15, 0.15, 0.18, ((1, 0), (0.3, 1)))
            with k.use("trim"):
                s8.block(k, -BASE, BASE, RUST, RUST + 0.24, 0.12)
        fan(k, 0, 5.75, 1.66, 1.3, 11, 0.12, 0.35)
        for x in (-4.76, 4.76):
            fan(k, x, 5.6, 1.01, 1.15, 9, 0.12, 0.3)
        if k.lod == 0:
            with k.use("grille"):                                  # gates of wrought iron
                s14.sheet(k, mid[0], 0.35)
                for o in (left, right):
                    s14.sheet(k, o[0], 0.25)
            with k.use("bronze"):
                k.beam((-1.65, 0.33, 5.05), (1.65, 0.33, 5.05), 0.14)
                k.beam((0, 0.33, 0), (0, 0.33, 5.05), 0.1)
    for s in (-1, 1):                                              # short sides back to the wings
        a, b = ((BASE, BF), (BASE, YW)) if s > 0 else ((-BASE, YW), (-BASE, BF))
        with k.along(a, b) as L:
            x = L / 2 + s * 0.6
            kb.window_wall(k, [rect(x, 2.66, 1.1, 2.14), rect(x, 6.5, 1.1, 2.0)] if k.lod < 2 else [], shapely.box(0, FOOT, L, BELT - 0.3), "boss")
            if k.lod < 2:
                with k.use("boss"):
                    s8.block(k, 0, L, FOOT, PLINTH - 0.15, 0.18)
                with k.use("trim"):
                    s8.block(k, 0, L, RUST, RUST + 0.24, 0.12)
    path = [(-BASE, YW), (-BASE, BF), (BASE, BF), (BASE, YW)]
    with k.use("trim"):
        kb.eaves(k, path, 0.4, 0.5, BELT - 0.5)
        k.flat([(-BASE - 0.3, BF - 0.3), (BASE + 0.3, BF - 0.3), (BASE + 0.3, YW), (-BASE - 0.3, YW)], BELT - 0.01)
        if k.lod < 2:
            edge = [-BASE + 0.15] + [v for c in COLUMNS for v in (c - 0.72, c + 0.72)] + [BASE - 0.15]
            for a, b in zip(edge[::2], edge[1::2]):                # balustrade between the feet of the columns
                if b - a > 0.5:
                    s8.balusters(k, [(a, BF + 0.35), (b, BF + 0.35)], 1.0, BELT, 0.33, 9.0, 0.3, 0.1, 6) if k.lod == 0 else k.box(b - a, 0.25, 1.0, (a + b) / 2, BF + 0.35, BELT)
            for s in (-1, 1):
                k.box(0.3, 4.0, 1.0, s * (BASE - 0.2), BF + 2.4, BELT)


def order(k):
    """Main floor and the storey over it behind four columns, entablature with the old name in gold, pediment with a relief in bronze, attic with two statues."""
    q = [(-AXIS, 11.15, 1.9, 4.75), (0, 11.15, 2.8, 5.2), (AXIS, 11.15, 1.9, 4.75)]
    arches = [kb.round_top(k, *o) for o in q]
    small = [rect(x, 18.95, 1.55, 1.95) for x in (-AXIS, AXIS)]
    with k.at(0, WALL, 0):
        kb.window_wall(k, arches + small, shapely.box(-HALF, BELT - 0.1, HALF, 25.5), "stone", 0.4)
        if k.lod == 2:
            with k.use("plaque"):
                s14.sheet(k, shapely.box(-1.35, 18.95, 1.35, 20.95), -0.04)
        else:
            with k.use("trim"):
                for o, w in zip(arches, (0.36, 0.42, 0.36)):
                    s8.frame(k, o, w, 0.16)
                for x in COLUMNS:                                  # flat pillars behind the columns
                    s8.block(k, x - 0.55, x + 0.55, BELT, 22.4, 0.14)
                s8.block(k, -HALF, HALF, 10.95, 11.15, 0.1)
                for x, w in ((-AXIS, 1.55), (0, 2.7), (AXIS, 1.55)):   # frames with ears, hoods and sills of the small windows and of the plaque
                    o = shapely.box(x - w / 2, 18.95, x + w / 2, 20.9)
                    s8.relief(k, shapely.box(x - w / 2 - 0.3, 18.6, x + w / 2 + 0.3, 21.3).difference(o), 0.14)
                    s8.strip(k, w + 1.0, x, 21.3, 0.26, 0.38)
                    s8.block(k, x - w / 2 - 0.35, x + w / 2 + 0.35, 18.4, 18.6, 0.2)
            with k.use("plaque"):
                s14.sheet(k, shapely.box(-1.35, 18.95, 1.35, 20.9), -0.06)
            if k.lod == 0:
                with k.use("wave"):                                # band of waves between the floors
                    for a, b in ((-6.1, -3.35), (-2.1, 2.1), (3.35, 6.1)):
                        n = round((b - a) / 1.0)
                        k.mesh([(a, -0.1, 17.55), (b, -0.1, 17.55), (b, -0.1, 18.05), (a, -0.1, 18.05)], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [n, 0], [n, 0.5], [0, 0.5]])
                with k.use("trim"):
                    for z in (17.38, 18.05):
                        s8.block(k, -HALF, HALF, z, z + 0.14, 0.14)
                    for x, top in ((-AXIS, 15.9), (0, 16.35), (AXIS, 15.9)):   # keystones
                        s8.relief(k, Polygon([(x - 0.2, top - 0.1), (x + 0.2, top - 0.1), (x + 0.32, top + 0.62), (x - 0.32, top + 0.62)]), 0.34)
                    for x in (-AXIS, AXIS):                        # leaves on the hoods, drops beside the frames
                        for s in (-1, 1):
                            kb.stroke(k, kb.scroll(x + s * 0.45, 21.78, 0.2, 1.1, 200 if s > 0 else -20, -s, (x + s * 1.15, 21.62), 8), 0.07, 0.14)
                            kb.stroke(k, [(x + s * 1.2, 20.9), (x + s * 1.22, 20.2), (x + s * 1.2, 19.6)], 0.1, 0.14, 0, (0.6, 1, 0.4))
                        kb.palmette(k, x, 21.56, 0.5, 0.16, 5, 0, 130)
                    for s in (-1, 1):
                        kb.stroke(k, [(s * 1.78, 20.9), (s * 1.8, 20.2), (s * 1.78, 19.6)], 0.11, 0.15, 0, (0.6, 1, 0.4))
                        kb.stroke(k, [(s * 0.25, 21.8), (s * 0.8, 22.15), (s * 1.3, 21.75), (s * 1.0, 21.6)], 0.16, 0.2)
                    kb.boss(k, kb.oval(0, 21.85, 0.26, 0.36, 8), 0.34, 0, 0.1)
                with k.use("gold"):                                # lines of the plaque
                    for z, w, h in ((20.6, 2.3, 0.17), (20.4, 1.9, 0.04), (20.12, 2.2, 0.14), (19.94, 1.2, 0.04), (19.76, 1.7, 0.04), (19.5, 1.6, 0.14), (19.32, 1.9, 0.04), (19.08, 0.7, 0.12)):
                        n = round(w / 0.15) if h > 0.1 else 1      # large lines letter by letter, small ones as a thin line
                        for i in range(n):
                            s14.sheet(k, shapely.box(-w / 2 + w * i / n, z, -w / 2 + w * (i + 0.6 if n > 1 else 1) / n, z + h), -0.075)
    trophy(k, -AXIS, 16.75, 2.7, 1.7); trophy(k, AXIS, 16.75, 2.7, 1.7)
    trophy(k, -AXIS, 22.75, 2.5, 1.1); trophy(k, AXIS, 22.75, 2.5, 1.1)
    if k.lod == 0:
        with k.at(0, WALL, 0), k.use("arms"):                      # leaves and ribbons as ground of the three reliefs between the capitals
            for a, b, n in ((-6.1, -3.35, 4), (-2.1, 2.1, 6), (3.35, 6.1, 4)):
                k.mesh([(a, -0.05, 22.15), (b, -0.05, 22.15), (b, -0.05, 23.4), (a, -0.05, 23.4)], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [0.7 * n, 0], [0.7 * n, 1.25], [0, 1.25]])
        with k.at(0, WALL, 0), k.use("trim"):                      # arms between two wings over the plaque; eagle and two seated figures over the middle arch
            kb.cartouche(k, 0, 22.85, 0.42, 0.24, True)
            for s in (-1, 1):
                for i in range(3):
                    kb.stroke(k, [(s * 0.4, 22.9 - 0.16 * i), (s * (1.1 - 0.1 * i), 23.2 - 0.25 * i), (s * (1.85 - 0.25 * i), 22.75 - 0.2 * i)], 0.13, 0.18, 0, (0.8, 1, 0.3))
                    kb.stroke(k, [(s * 0.12, 16.98), (s * (0.5 + 0.1 * i), 17.32 - 0.12 * i), (s * (0.95 + 0.04 * i), 17.12 - 0.17 * i)], 0.1, 0.16, 0, (0.7, 1, 0.3))
                with k.at(s * 1.7, -0.12, 15.72, yaw=s * 24, scale=(1, 0.6, 1)):
                    kb.figure(k, 1.62, 0, 0, 0, 0, "seated", kb.CLOAK, 0.05, 420)
            kb.boss(k, kb.oval(0, 16.98, 0.16, 0.24, 8), 0.36, 0, 0.08)
    with k.use("stone"):                                           # sides of the block, back to the wings and as tower under the dome
        for s in (-1, 1):
            a, b = ((HALF, WALL), (HALF, YW + 0.5)) if s > 0 else ((-HALF, YW + 0.5), (-HALF, WALL))
            with k.along(a, b) as L:
                k.face([(0, 0, BELT - 0.1), (L, 0, BELT - 0.1), (L, 0, 25.5), (0, 0, 25.5)])
                if k.lod == 0:
                    with k.use("trim"):
                        s8.block(k, 0, L, 17.38, 18.19, 0.1); s8.block(k, 0, L, 10.95, 11.15, 0.1)
    with k.use("trim"):
        for x in COLUMNS:
            if k.lod == 2:                                         # too thin for the rule of sizes, but the four columns make the front
                k.face([(x - 0.55, -1.8, BELT), (x + 0.55, -1.8, BELT), (x + 0.55, -1.8, 23.5), (x - 0.55, -1.8, 23.5)])
                continue
            k.box(1.36, 1.36, 1.0, x, -1.3, BELT)
            if k.lod == 0:
                k.box(1.5, 1.5, 0.14, x, -1.3, BELT + 0.9, bottom=True)
            s8.column(k, 23.5 - 11.15, 0.52, x, -1.3, 11.15, n=12) if k.lod == 0 else k.column(23.5 - 11.15, 0.52, x, -1.3, 11.15, n=8)
        body = [(-HALF - 0.05, -1.85), (HALF + 0.05, -1.85), (HALF + 0.05, YW), (-HALF - 0.05, YW)]
        k.prism(body, 23.5, 25.55, top=False, bottom=True)
        path = [body[3], body[0], body[1], body[2]]
        kb.eaves(k, path, 0.95, 0.5, 25.5)
        if k.lod < 2:
            k.cornice(path, 0.14, 0.16, 24.0, kind="string")
        if k.lod == 0:
            s8.modillions(k, path, step=0.84, w=0.3, d=0.75, h=0.4, z=25.12, inset=0.3)
            with k.at(0, -1.3, 23.49):                             # coffers under the beam
                for a, b in zip(COLUMNS[:-1], COLUMNS[1:]):
                    for i in range(2):
                        c = a + (b - a) * (0.33 + 0.34 * i)
                        k.box(0.1, 0.9, 0.08, c, 0, -0.07, bottom=True)
        # pediment: field with the relief, raking cornice with brackets, zinc behind it
        w, z0, z1 = HALF + 0.95, 26.0, 29.4
        k.face([(-w + 0.5, -1.75, z0 - 0.05), (w - 0.5, -1.75, z0 - 0.05), (0, -1.75, z1 - 0.35)])
        line = [(-w, z0), (0, z1), (w, z0)]
        if k.lod < 2:
            s14.moulding(k, line, [(0.0, -0.5), (0.5, -0.42), (0.55, -0.26), (0.9, -0.2), (1.0, 0.04), (0.0, 0.1)], -1.75)
        else:
            k.face([(-w + 0.9, -1.75, z0), (0, -1.75, z1 - 0.4), (0, -2.7, z1), (-w, -2.7, z0)]); k.face([(0, -1.75, z1 - 0.4), (w - 0.9, -1.75, z0), (w, -2.7, z0), (0, -2.7, z1)])
        if k.lod == 0:
            for s in (-1, 1):
                for i in range(1, 10):
                    t = i / 10.3
                    x, z = s * w * (1 - t), z0 + (z1 - z0) * t - 0.62
                    if z > z0 + 0.02:
                        s8.block(k, x - 0.13, x + 0.13, z, z + 0.3, 0.62, -1.75)
    with k.use("zinc_trim"):
        y = -1.8 if k.lod < 2 else -2.7                            # begins behind the stone cornice
        for s in (-1, 1):
            k.face([(s * w, y, z0 + 0.09), (0, y, z1 + 0.09), (0, 0.1, z1 + 0.09), (s * w, 0.1, z0 + 0.09)][::-s])
    if k.lod < 2:
        name(k)
        relief(k)
    attic(k)


def name(k):
    """Old name of the house on the frieze, in gold."""
    words = shapely.union_all(s8.letters("MAGY. KIR. HONVÉDFŐPARANCSNOKSÁG.", 0.52, font="DejaVu Serif", weight="normal", gap=0.16))
    b = words.bounds
    words = shapely.affinity.scale(shapely.affinity.translate(words.simplify(0.03), -(b[0] + b[2]) / 2, 24.38 - b[1]), 12.8 / (b[2] - b[0]), 1, origin=(0, 0))
    with k.use("gold"), k.nocollide():
        if k.lod == 0:
            s14.sheet(k, words, -1.88)


def relief(k):
    """Bronze relief in the pediment: arms with the crown between two winged women, weapons and flags to both corners."""
    with k.use("bronze"):
        if k.lod:
            for s in (-1, 1):
                s8.relief(k, Polygon([(s * 0.1, 26.1), (s * 5.0, 26.1), (s * 2.0, 27.6), (s * 0.1, 28.5)][::s]), 0.4, -1.75)
            return
        with k.at(0, -1.8, 0):
            kb.cartouche(k, 0, 27.15, 0.78, 0.5, True, 0, 0.95)
            for s in (-1, 1):
                arm = [("cap", -s * 0.2, 0.0, 1.3, -s * 0.52, -0.08, 1.42, 0.07, 0.06), ("cap", -s * 0.52, -0.08, 1.42, -s * 0.8, -0.05, 1.2, 0.06, 0.05), ("cap", s * 0.2, -0.05, 1.3, s * 0.3, -0.3, 0.95, 0.07, 0.06)]
                with k.at(s * 1.62, -0.3, 26.05, yaw=s * 24, scale=(1, 0.75, 1)):
                    kb.figure(k, 2.75, 0, 0, 0, 0, "seated", [*arm, (0, 0.0, 0.28, 0.34, 0.26, 0.3)], 0.05, 800)
                for i, (x, z) in enumerate(((2.35, 27.98), (2.72, 27.72), (2.98, 27.38), (3.12, 26.98), (3.1, 26.58), (2.9, 26.25))):   # feathers of the wing
                    kb.stroke(k, [(s * 1.72, 27.25 - 0.08 * i), (s * (1.72 + 0.62 * (x - 1.72)), 27.3 + 0.66 * (z - 27.3) + 0.16), (s * x, z)], 0.3, 0.34 - 0.03 * i, 0, (0.7, 1, 0.5))
                kb.stroke(k, [(s * 1.9, 26.3), (s * 2.7, 26.4), (s * 3.4, 26.15)], 0.32, 0.5, 0, (1, 1, 0.4))   # skirts over the ledge
                for a, b, t in ((3.0, 3.9, 27.2), (3.5, 4.6, 26.95), (4.0, 5.3, 26.75), (4.8, 6.1, 26.5)):       # poles of flags
                    kb.stroke(k, [(s * a, 26.08), (s * b, t)], 0.06, 0.3, 0, (1, 1, 0.7))
                kb.boss(k, [(s * 3.5, 26.25), (s * 4.3, 26.3), (s * 4.45, 26.85), (s * 3.75, 27.0)][::s], 0.34)
                kb.boss(k, kb.oval(s * 3.35, 26.42, 0.34, 0.4, 9), 0.5, 0, 0.12)
                kb.boss(k, kb.oval(s * 4.9, 26.28, 0.45, 0.24, 9), 0.4, 0, 0.1)
                kb.stroke(k, [(s * 5.1, 26.15), (s * 6.0, 26.2), (s * 6.7, 26.1)], 0.13, 0.26, 0, (1, 1, 0.3))


def attic(k):
    """Square tower under the dome with its posts and the two statues."""
    w, y0, y1 = 7.2, 0.15, 16.65
    ring = [(-w, y0), (w, y0), (w, y1), (-w, y1)]
    with k.use("stone"):
        k.prism(ring, 24.0, 29.4, top=False)
    with k.use("trim"):
        kb.eaves(k, ring, 0.55, 0.45, 29.4, closed=True)
        k.flat([(-w - 0.5, y0 - 0.5), (w + 0.5, y0 - 0.5), (w + 0.5, y1 + 0.5), (-w - 0.5, y1 + 0.5)], 29.84)
        for s in (-1, 1):
            if k.lod < 2:
                s8.block(k, s * 6.4 - 0.95, s * 6.4 + 0.95, 26.0, 29.4, 0.3, y0)
                k.cornice([(s * 6.4 - 0.95, y0), (s * 6.4 - 0.95, y0 - 0.3), (s * 6.4 + 0.95, y0 - 0.3), (s * 6.4 + 0.95, y0)], 0.55, 0.45, 29.4)
            if k.lod == 0:
                with k.at(0, y0 - 0.3, 0):
                    kb.cartouche(k, s * 6.4, 28.0, 0.46, 0.14, True)
    spear = [("cap", -0.34, -0.1, 0.0, -0.34, -0.12, 1.5, 0.02, 0.02)]
    armour = [("cap", -0.1, 0, 1.78, 0.1, 0.02, 2.06, 0.03, 0.06), (0, 0.02, 1.84, 0.11, 0.12, 0.08), ("cap", 0.3, -0.05, 0.55, 0.34, -0.06, 1.15, 0.17, 0.15), *spear]
    branch = [("cap", 0.28, -0.12, 0.85, 0.72, -0.2, 0.62, 0.035, 0.02), ("cap", -0.2, -0.1, 1.35, -0.3, -0.2, 1.6, 0.055, 0.05), (0, 0.03, 1.78, 0.09, 0.1, 0.07)]
    for x, pose, more in ((-6.4, "standing", [*armour, *kb.CLOAK[:2]]), (6.4, "robe", [*branch, *kb.CLOAK])):
        with k.use("statue"):
            if k.lod < 2:
                k.box(1.1, 0.9, 0.2, x, 0.65, 29.84)
            if k.lod == 0:
                kb.figure(k, 2.9, x, 0.65, 30.04, 0, pose, more, 0.045, 850)
            elif k.lod == 1:
                kb.figure(k, 2.7, x, 0.65, 30.04, 0, pose, more, 0.1, 160)


def dome(k):
    """Four sided dome with cut corners: on each side an arched field of dark glass between ribs with knobs, a dormer with a round window, above it platform, lantern and needle."""
    x0, y0 = DOME
    R = np.array(CURVE)
    if k.lod:
        R = R[[0, 3, 6, 9]] if k.lod == 1 else R[[0, 5, 9]]
    r, z = R[:, 0], R[:, 1]
    cut = np.interp(z, [31.3, 39.75], [1.5, 0.55])                 # how much of the corner is cut off
    field = np.interp(z, [31.3, 32.0, 33.7, 35.2, 36.6, 37.8, 38.5, 39.75], [4.65, 4.6, 4.4, 4.05, 3.5, 2.8, 2.2, 1.0])
    main = r - cut
    lo, hi = 32.0, 38.55                                           # glass from and to
    for a in range(4):
        with k.at(x0, y0, 0, yaw=90 * a):
            tang = np.gradient(r, z)
            nrm = np.column_stack([np.zeros(len(r)), -np.ones(len(r)), -tang]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
            run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))])
            def strip_(xa, xb, off, mat, rows=range(len(r))):
                """Strip of a side between x = xa and x = xb (arrays), `off` before its surface."""
                rows = list(rows)
                v = [p for i in rows for p in ([xa[i], -r[i] - off, z[i]], [xb[i], -r[i] - off, z[i]])]
                f = [t for j in range(len(rows) - 1) for t in ([2 * j, 2 * j + 1, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 2])]
                with k.use(mat):
                    k.mesh(v, f, n=[nrm[i] for i in rows for _ in (0, 1)], uv=[[x, run[i]] for i in rows for x in (xa[i], xb[i])])
            if k.lod == 2:
                strip_(-main, main, 0.0, "zinc")
                strip_(-field * np.array([1, 1, 0.8]), field * np.array([1, 1, 0.8]), 0.05, "pane", (0, 1, 2))
            else:
                strip_(-main, -field, 0.0, "zinc"); strip_(field, main, 0.0, "zinc")
                strip_(-field, field, 0.0, "pane")
            c = np.column_stack([main, -r, z, r, -main, z])        # cut corner to the next side
            v = [p for q in c for p in (q[:3], q[3:])]
            f = [t for j in range(len(r) - 1) for t in ([2 * j, 2 * j + 1, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 2])]
            n45 = [[-n[1] * 0.7071, n[1] * 0.7071, n[2]] for n in nrm for _ in (0, 1)]
            with k.use("zinc"):
                k.mesh(v, f, n=n45, uv=[[s * (r[i] - main[i]) * 1.414, run[i]] for i in range(len(r)) for s in (0, 1)])
            if k.lod == 0:
                ribs(k, r, z, field, lo, hi)
                dormer(k)
            elif k.lod == 1:
                with k.use("zinc_trim"):
                    k.box(2.4, 1.6, 4.6, 0, -6.2, 30.6)
    half = 6.6
    oct_ = lambda q, c: [(x0 - q + c, y0 - q), (x0 + q - c, y0 - q), (x0 + q, y0 - q + c), (x0 + q, y0 + q - c), (x0 + q - c, y0 + q), (x0 - q + c, y0 + q), (x0 - q, y0 + q - c), (x0 - q, y0 - q + c)]
    with k.use("zinc_trim"):                                       # stepped foot of sheet metal
        low, high = oct_(half + 0.15, 1.5), oct_(half, 1.5)
        for i in range(8):
            j = (i + 1) % 8
            k.face([(*low[i], 29.84), (*low[j], 29.84), (*high[j], 31.35), (*high[i], 31.35)])
        if k.lod == 0:
            k.cornice(oct_(half + 0.05, 1.5), 0.2, 0.2, 31.2, closed=True, kind="string")
            k.cornice(oct_(half + 0.15, 1.5), 0.12, 0.16, 30.1, closed=True, kind="string")
    top(k, x0, y0, oct_)


def ribs(k, r, z, field, lo, hi):
    """Raised band with knobs round the glass of one side of the dome."""
    at = lambda t: (np.interp(t, z, field), np.interp(t, z, r))
    zs = [lo, 33.2, 34.4, 35.5, 36.5, 37.4, 38.1, hi]
    with k.use("zinc_trim"), k.nocollide():
        for s in (-1, 1):
            for a, b in zip(zs[:-1], zs[1:]):
                (fa, ra), (fb, rb) = at(a), at(b)
                o = 0.14
                p = [(s * fa, -ra - o, a), (s * (fa + 0.52), -ra - o, a), (s * (fb + 0.52), -rb - o, b), (s * fb, -rb - o, b)]
                k.face(p if s > 0 else p[::-1])
                for u, v in ((p[0], p[3]), (p[2], p[1])):
                    e = [u, v, (v[0], v[1] + o + 0.05, v[2]), (u[0], u[1] + o + 0.05, u[2])]
                    k.face(e if s > 0 else e[::-1])
        for a, b, w in ((lo - 0.55, lo, at(lo)[0] + 0.52), (hi, hi + 0.4, at(hi)[0] + 0.52)):
            ra, rb = at(a)[1], at(b)[1]
            k.face([(-w, -ra - 0.14, a), (w, -ra - 0.14, a), (w, -rb - 0.14, b), (-w, -rb - 0.14, b)])
            k.face([(-w, -rb - 0.14, b), (w, -rb - 0.14, b), (w, -rb + 0.05, b), (-w, -rb + 0.05, b)])
            k.face([(-w, -ra + 0.05, a), (w, -ra + 0.05, a), (w, -ra - 0.14, a), (-w, -ra - 0.14, a)])
            for s in (-1, 1):                                      # ends of the cross pieces
                k.face([(s * w, -ra - 0.14, a), (s * w, -ra + 0.05, a), (s * w, -rb + 0.05, b), (s * w, -rb - 0.14, b)][::s])
        knobs = [(s * (at(t)[0] + 0.26), t) for s in (-1, 1) for t in np.linspace(lo + 0.35, hi, 11)] + [(x, lo - 0.27) for x in np.linspace(-4.5, 4.5, 11) if abs(x) > 1.4]
        for x, t in knobs:
            y = -at(t)[1] - 0.14
            kb.boss(k, kb.oval(x, t, 0.15, 0.15, 5), 0.16, y)
            

def dormer(k):
    """Dormer of sheet metal with a round window between two scrolls, round gable and crown."""
    y = -7.05
    hole = Polygon(s14.ring_xz(0, 32.75, 0.52, 10))
    with k.use("zinc_trim"), k.at(0, y, 0):
        s8.relief(k, shapely.box(-0.95, 31.3, 0.95, 34.3).difference(hole), 0.1)
        ring = Polygon(s14.ring_xz(0, 32.75, 0.72, 10)).difference(hole)
        s8.relief(k, ring, 0.22)
        for s in (-1, 1):
            k.face([(s * 0.95, 0, 31.3), (s * 0.95, 2.4, 31.3), (s * 0.95, 2.4, 34.3), (s * 0.95, 0, 34.3)][::s])
            s8.block(k, s * 1.0 - 0.17, s * 1.0 + 0.17, 31.5, 34.1, 0.2)
            kb.stroke(k, [(s * 1.2, 34.0), (s * 1.32, 33.2), (s * 1.2, 32.4), (s * 1.48, 31.7), (s * 1.25, 31.45)], 0.15, 0.2, 0, (0.7, 1, 0.8))
            kb.console(k, s * 0.85, 30.65, 0.34, 0.65, 0.3)
        s8.block(k, -1.35, 1.35, 31.25, 31.5, 0.32)
        s8.strip(k, 2.7, 0, 34.1, 0.26, 0.42)
        r = [(1.3 * math.cos(t), 34.34 + 1.05 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
        s8.relief(k, Polygon(r), 0.14)
        q = [(1.05 * math.cos(t), 34.34 + 0.8 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
        s8.relief(k, Polygon(r + q[::-1]).buffer(0), 0.4)
        for a, b in zip(r[:-1], r[1:]):                            # its round roof
            k.face([(a[0], -0.4, a[1]), (a[0], 2.6, a[1]), (b[0], 2.6, b[1]), (b[0], -0.4, b[1])])
        kb.boss(k, [(-0.16, 33.45), (0.16, 33.45), (0.24, 34.1), (-0.24, 34.1)], 0.3, 0, 0.1)
        k.lathe([(0.12, 35.38), (0.2, 35.5), (0.16, 35.62), (0.3, 35.85), (0.24, 36.0), (0.02, 36.3)], 5, 0, 0.0)
    with k.use("pane"), k.at(0, y, 0):
        s14.sheet(k, hole, 0.06)


def top(k, x0, y0, oct_):
    """Platform on the dome with four shells at its corners, lantern with arches, curved cap, vase and needle."""
    with k.use("zinc_trim"):
        k.prism(oct_(2.1, 0.6), 39.7, 40.25, bottom=False)
        if k.lod < 2:
            k.cornice(oct_(2.1, 0.6), 0.4, 0.4, 40.1, closed=True)
            k.flat(oct_(2.45, 0.7), 40.5)
        s = 1.05
        sq = [(x0 - s, y0 - s), (x0 + s, y0 - s), (x0 + s, y0 + s), (x0 - s, y0 + s)]
        if k.lod == 2:
            k.prism(sq, 40.2, 44.0)
            k.pyramid([(x0 - 1.5, y0 - 1.5), (x0 + 1.5, y0 - 1.5), (x0 + 1.5, y0 + 1.5), (x0 - 1.5, y0 + 1.5)], 8.0, 44.0)
            return
        for a in range(4):
            with k.at(x0, y0, 0, yaw=90 * a), k.at(0, -s, 0):
                o = arched(0, 41.1, 0.95, 2.1)
                k.wall(1, 1, [(o[0], "blind")] if k.lod else [o], 0.3, outline=shapely.box(-s, 40.4, s, 43.9), glass="dark", reveal="zinc_trim")
                if k.lod == 0:
                    s8.frame(k, o, 0.14, 0.1)
                    for e in (-1, 1):
                        s8.block(k, e * (s - 0.16) - 0.16, e * (s - 0.16) + 0.16, 40.5, 43.6, 0.08)
                    with k.at(s, 0, 0, yaw=45):                    # scroll at the corner, shell on the platform before it
                        kb.console(k, 0, 40.5, 0.3, 2.9, 0.75)
                    with k.at(1.95, -0.9, 0, yaw=45):
                        kb.palmette(k, 0, 40.55, 1.05, 0.25, 5, 0, 170)
                        with k.at(0, 0, 0, yaw=180):
                            kb.palmette(k, 0, 40.55, 1.05, 0.2, 5, 0, 170)
        k.cornice(sq, 0.45, 0.45, 43.6, closed=True)
        ring = lambda q, z: [(x0 + a * q, y0 + b * q, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        cap = [(1.5, 44.03), (1.42, 44.2), (1.3, 44.9), (1.02, 45.6), (0.6, 46.15), (0.34, 46.4)]
        for (a, za), (b, zb) in zip(cap[:-1], cap[1:]):
            u, v = ring(a, za), ring(b, zb)
            for i in range(4):
                j = (i + 1) % 4
                k.face([u[i], u[j], v[j], v[i]])
        k.lathe([(0.36, 46.35), (0.5, 46.5), (0.3, 46.7), (0.22, 46.9), (0.42, 47.3), (0.5, 47.7), (0.3, 48.0), (0.2, 48.15), (0.24, 48.4), (0.13, 48.6), (0.1, 49.6), (0.19, 49.8), (0.09, 50.0), (0.07, 50.8), (0.17, 51.05), (0.15, 51.25), (0.04, 51.4), (0.02, 52.2)], 8 if k.lod == 0 else 5, x0, y0, crease=40)


# ---- wings, sides and back -------------------------------------------------------------------------------------------------------------------

def corner(k, c, a0, lion=True):
    """Rounded corner of the house, centre c, from the direction a0 (degrees) over a quarter: bossed stone, plaster, arms with the crown, and a bronze trophy on the balustrade."""
    n = {0: 5, 1: 3, 2: 2}[k.lod]
    t = [math.radians(a0 + 90 * i / n) for i in range(n + 1)]
    p = [(c[0] + ROUND * math.cos(a), c[1] + ROUND * math.sin(a)) for a in t]
    for a, b in zip(p[:-1], p[1:]):
        with k.along(a, b) as L:
            with k.use("boss"):
                s14.sheet(k, shapely.box(0, FOOT, L, BELT - 0.3), 0.0)
                if k.lod < 2:
                    s8.block(k, -0.05, L + 0.05, FOOT, PLINTH - 0.1, 0.2)
            with k.use("wall"):
                s14.sheet(k, shapely.box(0, BELT - 0.3, L, EAVE), 0.0)
    m = math.radians(a0 + 45)
    d = (math.cos(m), math.sin(m))
    if k.lod < 2:
        with k.at(c[0] + d[0] * ROUND * 0.97, c[1] + d[1] * ROUND * 0.97, 0, yaw=a0 + 135), k.use("trim"):
            if k.lod == 0:
                kb.cartouche(k, 0, 18.3, 0.95, 0.5, False, 0.05, 0.9)
                k.blobs([(0, 0, 20.5, 0.46, 0.3, 0.5), (0, -0.28, 20.55, 0.24, 0.22, 0.27), (0, -0.44, 20.42, 0.14, 0.14, 0.12)] + [("cap", q * 0.5, -0.05, 20.1, q * 0.72, -0.3, 19.55, 0.17, 0.13) for q in (-1, 1)], 0.07, 0.5, 300)   # lion behind the shield
                for s in (-1, 1):
                    kb.stroke(k, [(s * 0.7, 19.6), (s * 1.1, 18.6), (s * 0.95, 17.4), (s * 0.35, 16.7)], 0.16, 0.24, 0.05)
                kb.boss(k, [(-0.3, 16.9), (0, 16.1), (0.3, 16.9), (0, 17.2)], 0.24, 0.05)
            else:
                s8.relief(k, Polygon(kb.oval(0, 18.4, 0.9, 1.6, 6)), 0.3, 0.05)
        with k.at(c[0] + d[0] * (ROUND - 0.1), c[1] + d[1] * (ROUND - 0.1), RAIL + 0.02, yaw=a0 + 135), k.use("bronze"):
            arms(k)
    return p


def arms(k):
    """Trophy of bronze: armour with a helmet, flags, spears and shields at its sides."""
    if k.lod:
        k.pyramid([(-0.9, -0.5), (0.9, -0.5), (0.9, 0.5), (-0.9, 0.5)], 2.3)
        return
    body = [(0, 0, 0.75, 0.42, 0.3, 0.5), (0, 0, 1.15, 0.5, 0.28, 0.22), (0, 0, 0.25, 0.5, 0.36, 0.3), (0, -0.02, 1.62, 0.22, 0.26, 0.27), (0, 0.02, 1.9, 0.1, 0.34, 0.16), ("cap", 0, 0.1, 2.02, 0, 0.42, 1.55, 0.09, 0.05)]
    body += [("cap", s * 0.5, 0, 1.15, s * 0.72, -0.05, 0.75, 0.14, 0.1) for s in (-1, 1)] + [("cap", s * 0.55, 0.05, 0.1, s * 1.15, 0.1, 0.35, 0.2, 0.12) for s in (-1, 1)] + [(s * 0.95, -0.15, 0.4, 0.3, 0.1, 0.36) for s in (-1, 1)]
    k.blobs(body, 0.08, 0.5, 420)
    for s in (-1, 1):
        for x, h in ((0.95, 2.0), (1.25, 1.5)):
            k.beam((s * 0.5, 0.1, 0.1), (s * x, 0.12, h), 0.05)
            k.pyramid([(s * x - 0.09, 0.08), (s * x + 0.09, 0.08), (s * x + 0.09, 0.16), (s * x - 0.09, 0.16)], 0.35, h)
        k.face([(s * 0.62, 0.1, 0.5), (s * 1.0, 0.05, 0.6), (s * 1.12, 0.12, 1.5), (s * 0.84, 0.1, 1.6)][::s]); k.face([(s * 0.62, 0.11, 0.5), (s * 1.0, 0.06, 0.6), (s * 1.12, 0.13, 1.5), (s * 0.84, 0.11, 1.6)][::-s])


def house(k):
    """Both wings of the front, the long sides and the south front."""
    wl, wr = (XE + ROUND, YW), (XW - ROUND, YW)
    with k.along(wl, (-HALF, YW)) as L:
        side(k, L, [x - wl[0] for x in (-19.18, -14.59, -9.99)], rich=2, strips=[(0.0, 0.55)])
    with k.along((HALF, YW), wr) as L:
        side(k, L, [x - HALF for x in (9.99, 14.59, 19.18)], rich=2, strips=[(L - 0.55, L)])
    right = corner(k, (XW - ROUND, YW + ROUND), -90)
    left = corner(k, (XE + ROUND, YW + ROUND), 180)
    west, east = (right[-1], SW), (KINK, left[0])
    with k.along(*west) as L:
        side(k, L, [3.0 + 4.35 * i for i in range(3)], [L - 2.74 - 3.24 * i for i in range(4)], strips=[(0.0, 0.55), (L - 1.0, L)])
    with k.along(SE, KINK) as L:
        side(k, L, [], [2.74 + 3.24 * i for i in range(5)], rich=0, strips=[(0.0, 1.0)])
    with k.along(*east) as L:
        side(k, L, [2.6 + 4.6 * i for i in range(4)], [], rich=0)
    south(k)
    path = [KINK, *left, (-HALF - 0.1, YW)]
    crown(k, path[:2], rich=0); crown(k, path[1:], rich=2)
    crown(k, [(HALF + 0.1, YW), *right], rich=2); crown(k, [right[-1], SW]); crown(k, [SE, KINK], rich=0)
    roof(k)


def south(k):
    """South front: side parts with four axes, middle part that stands 3.25 m forward with a loggia of four columns over the door."""
    L = math.dist(SW, SE)
    a, b, p = 14.2, L - 14.2, 3.25
    u = ((SE[0] - SW[0]) / L, (SE[1] - SW[1]) / L)
    n = (u[1], -u[0])                                              # outwards
    at = lambda s, o: (SW[0] + u[0] * s + n[0] * o, SW[1] + u[1] * s + n[1] * o)
    with k.along(SW, at(a, 0)) as q:
        side(k, q, [], [2.74, 6.0, 9.24, 12.46], strips=[(0.0, 1.0)])
    with k.along(at(b, 0), SE) as q:
        side(k, q, [], [q - x for x in (12.46, 9.24, 6.0, 2.74)], strips=[(q - 1.0, q)])
    for e, f in ((at(a, 0), at(a, p)), (at(b, p), at(b, 0))):
        with k.along(e, f) as q:
            side(k, q, [], [], top=EAVE + 1.2)
    with k.along(at(a, p), at(b, p)) as q:
        c, zt = q / 2, EAVE + 1.2
        ops = [o for x in (c - 6.9, c + 6.9) for o in south_bay(k, x, tall=True)] + [o for x in (c - 3.55, c, c + 3.55) for o in south_bay(k, x, tall=True, top="pair")]
        door = kb.round_top(k, c, 0.9, 3.0, 6.45, "door")
        ops = [o for o in ops if not (abs((o[0].bounds[0] + o[0].bounds[2]) / 2 - c) < 1 and o[0].bounds[1] < 9)]
        kb.window_wall(k, [o for o in ops if o[0].bounds[1] < 9] + ([door] if k.lod < 2 else []), shapely.box(0, FOOT, q, BELT - 0.3), "boss")
        kb.window_wall(k, [o for o in ops if o[0].bounds[1] > 9], shapely.box(0, BELT - 0.3, q, zt), "wall")
        fan(k, c, 5.85, 1.51, 1.2, 11, 0.1, 0.3)
        if k.lod < 2:
            with k.use("boss"):
                for e, f in ((0, c - 1.9), (c + 1.9, q)):
                    s8.block(k, e, f, FOOT, PLINTH - 0.15, 0.2)
            with k.use("trim"):
                s8.block(k, 0, q, RUST, RUST + 0.24, 0.1); s8.block(k, 0, q, 20.0, 20.2, 0.08)
                for x in (0.55, q - 0.55, c - 5.33, c + 5.33, c - 1.78, c + 1.78):
                    s8.block(k, x - 0.5, x + 0.5, BELT, 19.3 if abs(x - c) < 6 else 23.6, 0.12)
                for x in (c - 5.33, c - 1.78, c + 1.78, c + 5.33):   # loggia
                    k.box(1.3, 1.3, 0.9, x, -1.35, BELT - 0.1)
                    k.column(18.5 - 10.95, 0.42, x, -1.35, 10.95, n=9)
                k.box(12.0, 1.9, 0.75, c, -0.95, 18.5, bottom=True)
                k.cornice([(c - 6.0, 0), (c - 6.0, -1.9), (c + 6.0, -1.9), (c + 6.0, 0)], 0.5, 0.45, 19.2)
                k.box(12.9, 2.3, 0.05, c, -1.15, 19.6)
                k.box(12.6, 2.4, 0.5, c, -1.2, BELT - 0.5, bottom=True)
                for x in (c - 5.7, c + 5.7):
                    k.box(0.8, 2.0, 2.2, x, -1.0, BELT - 2.6, bottom=True)
                if k.lod == 0:
                    for e, f in ((c - 4.6, c - 2.5), (c - 1.05, c + 1.05), (c + 2.5, c + 4.6)):
                        s8.balusters(k, [(e, -1.7), (f, -1.7)], 0.85, BELT, 0.36, 9.0, 0.26, 0.1, 5)
            if k.lod == 0:
                with k.use("statue"):
                    for i, x in enumerate((c - 5.33, c - 1.78, c + 1.78, c + 5.33)):
                        kb.figure(k, 1.9, x, -1.35, 19.64, 0, "robe" if i % 2 else "standing", kb.CLOAK, 0.06, 300)
                with k.use("grille"):
                    s14.sheet(k, door[0], 0.1)
    path = [at(a, 0), at(a, p), at(b, p), at(b, 0)]
    with k.use("trim"):
        crown(k, [SW, at(a, 0)]); crown(k, [at(b, 0), SE])
        if k.lod < 2:
            k.cornice(path, 0.42, 0.5, BELT - 0.5)
        kb.eaves(k, path, 1.0, 0.55, EAVE + 1.2)
        if k.lod == 0:
            s8.modillions(k, path[1:3], step=0.95, w=0.3, d=0.85, h=0.42, z=EAVE + 0.8, inset=0.45)
        for e, f in zip(path[:-1], path[1:]):
            rail(k, e, f, EAVE + 1.75, 1)
    with k.use("slate"):
        k.flat([at(a, p), at(b, p), at(b, -2.5), at(a, -2.5)], EAVE + 1.72)
    with k.use("wall"):                                            # back of the middle part over the roof
        with k.along(at(b, -2.5), at(a, -2.5)) as q:
            k.face([(0, 0, EAVE), (q, 0, EAVE), (q, 0, EAVE + 1.72), (0, 0, EAVE + 1.72)])


def inset(pts, d):
    """Corners of a counter-clockwise outline after all its sides have moved inwards by d."""
    p, out = np.asarray(pts, float), []
    for i in range(len(p)):
        u, v = p[i] - p[i - 1], p[(i + 1) % len(p)] - p[i]
        u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
        m, n = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        out.append(p[i] + d * (m + n) / (1 + m @ n))
    return out


def roof(k):
    """Low slate roof behind the balustrade: up to a ridge all round, flat between ridge and courtyard. It runs on below the tower with the dome."""
    corners = [(XE, YW), (XW, YW), SW, SE, KINK]
    o, r = inset(corners, 0.35), inset(corners, 7.9)
    yard = shapely.box(-4.8, 19.8, 8.7, 31.8).intersection(Polygon(r).buffer(-0.5, join_style="mitre")).simplify(0.3)
    with k.use("slate"):
        s8.skirt(k, o, TOP + 0.05, r, 28.9)
        v, f = s8_cut(Polygon(r).difference(yard))
        k.mesh(np.column_stack([v, np.full(len(v), 28.9)]), f, uv=v)
    with k.use("wall"):
        y = list(shapely.geometry.polygon.orient(yard).exterior.coords)[:-1]
        for a, b in zip(y, y[1:] + y[:1]):                         # walls of the courtyard look inwards
            k.face([(*b, 8.0), (*a, 8.0), (*a, 28.9), (*b, 28.9)])
        k.flat(y, 8.0)
    if k.lod == 0:
        with k.use("zinc_trim"):
            for a, b in zip(o, r):
                k.beam((*a, TOP + 0.12), (*b, 29.0), 0.16)
        kb.lightning(k, [(x, y, 28.9) for x, y in r[:4]], 1.6, "bronze")


def s8_cut(poly):
    from kit.kit import _earcut, _parts
    vs, fs, n = [], [], 0
    for p in _parts(poly):
        v, f = _earcut(shapely.geometry.polygon.orient(p))
        vs.append(v); fs.append(np.asarray(f) + n); n += len(v)
    return np.concatenate(vs), np.concatenate(fs)


def build(k):
    materials(k)
    kb.calm_walls(k)
    ground_floor(k)
    order(k)
    dome(k)
    house(k)
    for x in (-14, 0, 14):                                         # floodlights from the square and on the dome
        k.flood(x, -16, 0.4, 210)
    k.flood(-9, -3.5, 26.3, 40, (0, 6, 36)); k.flood(9, -3.5, 26.3, 40, (0, 6, 36))
    k.flood(36, 22, 0.8, 120); k.flood(12, 58, 2.4, 190); k.flood(-4, 62, 2.6, 150)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("honved_headquarters", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r165911"], rays=(56, 32, 24),
                  info={"name": "Magyar Királyi Honvéd Főparancsnokság", "year": "1897, rebuilt 2021–2026", "architect": "Mór Kallina"})
