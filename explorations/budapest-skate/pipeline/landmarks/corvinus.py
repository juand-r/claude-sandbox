"""Main Customs House (Fovamhaz), today Corvinus University, Miklos Ybl, 1870 to 1874.

Origin: middle of the outline; the front looks to the river (compass 231.2). z = 0 is the pavement before the middle block (104.7 m).
Dimensions
  outline   OpenStreetMap w25043411: 169 x 56.6 m with two courts
  heights   laser: middle block 25.4 m, corner roofs 28.1, long wings 18.5
  front     photograph 02 (9.8 pixels for a metre): middle block 44.4 m wide with 7 bays of 5.9 m, wings with 10 bays of 4.35 m, corner blocks 19 m with 3 bays; cornice over the ground floor 8.5,
            over the first floor 15.2, main cornice of the corner blocks 21.9, of the middle block 23.4
  ends      photograph 05 (side to Fovam ter): 3 + 3 + 3 bays, middle part 18.5 m wide with a portico of six columns
Guessed: the depth of the projections (1.7 m), the back (made like the front without portico and with simpler frames), the end to the south (made like the one to the north).
On Fovam ter the square lies about 2 m higher than the foot of the building; there is a lowered walk with a wall, a railing and stairs, as in photographs 05 and 08.

    python landmarks/corvinus.py [preview picture.png]
"""
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_group8 as s8
from landmarks import shared_g11 as g
from landmarks.shared_ground import Ground
from landmarks.shared_g11 import arch_shape, box6, layered, quad, relief, stamp

HX, HY = 84.5, 28.3
PX = 65.5                                       # inner edge of the corner blocks
WY = 26.6                                       # plane of the wings
MX, MY = 22.2, 28.0                             # middle block
S1, S2 = 8.5, 15.2
E_PAV, E_WING, E_MID = 21.9, 15.9, 23.4
BASE = -2.0
PORCH = 3.4                                     # depth of the portico
END = 9.25                                      # half width of the middle part of the ends


def materials(k):
    k.material("ashlar", "#a19076", rough=0.92, pattern="ashlar", size=(1.15, 0.52), color2="#83745d", vary=0.10, line=0.012)
    k.material("brick", "#a08a62", rough=0.92, pattern="brick", size=(0.28, 0.08), color2="#b9a888", vary=0.12, line=0.010)
    k.material("trim", "#b3a68c", rough=0.88, vary=0.09)
    k.material("rustic", "#ab9d82", rough=0.92, pattern="rustic", size=(1.1, 0.56), color2="#8a7c64", vary=0.09, line=0.016)
    k.material("white", "#c9c2b1", rough=0.85, vary=0.07)
    k.material("plinth", "#8f8778", rough=0.92, pattern="ashlar", size=(1.5, 0.6), color2="#6f685b", vary=0.10, line=0.012)
    k.material("shadow", "#7b6e59", rough=0.95, vary=0.05)
    k.material("roof", "#64554f", rough=0.8, pattern="scales", size=(0.34, 0.26), color2="#4d413c", vary=0.13)
    k.material("zinc", "#6f7476", rough=0.5, metal=0.2, pattern="seams", size=(0.6, 2.5), vary=0.05)
    k.material("window", "#1f262b", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.95), color2="#3b332c", line=0.05, lit=0.5)
    k.material("door", "#402b27", rough=0.6, pattern="planks", size=(2.8, 0.42), color2="#291b19", vary=0.06, line=0.03)
    k.material("shade", "#2c2823", rough=0.9, vary=0.04)
    k.material("paving", "#9a948a", rough=0.9, pattern="paving", size=(0.6, 0.6), color2="#7b766d", vary=0.09, line=0.01)
    k.material("iron", "#2f3331", rough=0.5, metal=0.3, vary=0.03)
    k.material("lace", "#2f3331", rough=0.5, metal=0.3, pattern="lattice", size=(0.14, 0.85), line=0.022, vary=0.0)
    k.material("glow", "#ffe0a8", kind="light", lit=1.0)


# ---- parts of a bay ----------------------------------------------------------------------------------------------------------------------

def far_pane(k, x0, x1, z0, z1):
    with k.use("window"):
        quad(k, (x0, -0.06, z0), (x1, -0.06, z0), (x1, -0.06, z1), (x0, -0.06, z1))


def twin(x, z, h, w=1.05, gap=0.32):
    return [arch_shape(x + s * (w + gap) / 2, z, w, z + h, n=6) for s in (-1, 1)]


def frame(k, ops, head, rich, d=0.12, w=0.30):
    """Stone frame round one or two windows. head: "flat", "gable" or "" (only the frame follows the arches)."""
    U = shapely.union_all(ops)
    x0, z0, x1, z1 = U.bounds
    m = (x0 + x1) / 2
    if k.lod == 1:
        with k.use("trim"):
            g.flat_shape(k, sbox(x0 - w, z0 - 0.25, x1 + w, z1 + w).difference(shapely.union_all([o.simplify(0.15) for o in ops])), -0.04)
        return
    if head:
        outer = sbox(x0 - w - 0.12, z0, x1 + w + 0.12, z1 + 0.42)
    else:
        outer = U.buffer(w, quad_segs=3, join_style="mitre").intersection(sbox(x0 - 1, z0, x1 + 1, z1 + 1))
    if rich:
        with k.use("trim"):
            relief(k, outer.difference(U), d)
    else:
        with k.use("trim"):
            g.flat_shape(k, outer.difference(U), -0.03)
    with k.use("trim"):
        box6(k, x0 - w - 0.2, x1 + w + 0.2, -0.24, 0, z0 - 0.2, z0)
        if head and rich:
            for s in (-1, 1):                                          # pilaster strips with a small capital
                a = x0 - w - 0.18 if s < 0 else x1 + 0.06
                box6(k, a, a + w + 0.12, -0.2, -d, z0, z1 + 0.05); box6(k, a - 0.05, a + w + 0.17, -0.26, -d, z1 - 0.15, z1 + 0.1)
    if head:
        L, zt = x1 - x0 + 2 * w + 0.5, z1 + 0.95
        with k.at(m - L / 2):
            g.moulding(k, [(0, 0), (L, 0)], zt, 0.42, 0.4, "trim")
        if head == "gable":
            with k.use("trim"):
                T = Polygon([(m - L / 2 - 0.4, zt), (m + L / 2 + 0.4, zt), (m, zt + 0.62)])
                relief(k, T, 0.38)


def bay(k, w, style, rich=True, ground="arch"):
    """One bay with x = 0 in its middle. style: "wing", "pav" or "mid"."""
    h = w / 2
    ops, frames = [], []
    if style == "wing":
        low = [sbox(-0.72, 0.95, 0.72, 3.05), sbox(-0.72, 4.75, 0.72, 6.75)]
        up = [arch_shape(0, 9.75, 1.35, 12.85, n=7)]
        top = E_WING
        ops = [(o, "window") for o in low + up]
        if k.lod == 2:
            quad_list = [(-0.75, 0.75, 0.95, 3.05), (-0.75, 0.75, 4.75, 6.75), (-0.75, 0.75, 9.75, 12.8)]
    else:
        single = w < 5
        top = E_PAV if style == "pav" else E_MID
        z3 = 16.6 if style == "pav" else 16.8
        first = [arch_shape(0, 9.75, 1.3, 13.0, n=7)] if single else twin(0, 9.75, 3.05)
        second = [arch_shape(0, z3, 1.25, z3 + 2.95, n=7)] if single else twin(0, z3, 2.85)
        frames = [(first, "flat"), (second, "gable" if style == "mid" and not single else "")]
        ops = [(o, "window") for o in first + second]
        hw = 0.7 if single else 1.25
        quad_list = [(-hw, hw, 9.75, 12.8), (-hw, hw, z3, z3 + 2.8)]
        if ground == "arch":
            low = arch_shape(0, 1.3, 2.9, 6.55, n=10)
            ops.append((low, "window"))
            quad_list.append((-1.4, 1.4, 1.3, 6.3))
    if k.lod == 2:
        for q in quad_list:
            far_pane(k, *q)
        return
    z_low = S1 - 0.6
    layers = [(-h, h, z_low, top, "brick")] if ground != "arch" and style != "wing" else [(-h, h, BASE, 0.75, "plinth"), (-h, h, 0.75, z_low, "ashlar"), (-h, h, z_low, top, "brick")]
    layered(k, layers, ops, depth=0.38, glass="window", reveal="trim")
    if style == "wing":
        frame(k, up, "flat", rich)
        if k.lod == 0:
            with k.use("trim"):
                for o in low:
                    x0, z0, x1, z1 = o.bounds
                    if rich:
                        relief(k, o.buffer(0.24, join_style="mitre").difference(o), 0.08)
                    else:
                        g.flat_shape(k, o.buffer(0.24, join_style="mitre").difference(o), -0.03)
                    box6(k, x0 - 0.3, x1 + 0.3, -0.2, 0, z0 - 0.18, z0)
        return
    for o, head in frames:
        frame(k, o, head, rich)
    if ground == "arch" and k.lod == 0:
        with k.use("trim"):
            relief(k, low.buffer(0.42, quad_segs=6, join_style="mitre").difference(low).intersection(sbox(-3, 1.3, 3, 9)), 0.14)
            box6(k, -1.45, 1.45, 0.08, 0.38, 4.75, 5.15); box6(k, -0.2, 0.2, 0.12, 0.38, 1.3, 4.75)
            box6(k, -2.0, 2.0, -0.26, 0, 1.08, 1.3)
            for s in (-1, 1):
                box6(k, s * 1.72 - 0.35, s * 1.72 + 0.35, -0.22, 0, 4.85, 5.1)
            box6(k, -0.2, 0.2, -0.3, -0.1, 6.5, 7.2)                    # keystone


def dentils(k, L, z, step, w, d, h):
    """Row of consoles under a cornice, the largest shadow of the front."""
    if k.lod:
        return
    n = max(1, round(L / step))
    x = (np.arange(n) + 0.5) * L / n
    q = []
    for c in x:
        a, b = c - w / 2, c + w / 2
        q += [[(a, -d, z - h * 0.45), (b, -d, z - h * 0.45), (b, -d, z), (a, -d, z)], [(a, 0, z - h), (b, 0, z - h), (b, -d, z - h * 0.45), (a, -d, z - h * 0.45)],
              [(a, 0, z - h), (a, -d, z - h * 0.45), (a, -d, z), (a, 0, z)], [(b, -d, z - h * 0.45), (b, 0, z - h), (b, 0, z), (b, -d, z)]]
    with k.use("trim"), k.nocollide():
        g.quads(k, np.array(q))
    with k.use("shadow"):
        quad(k, (0, -0.03, z - h - 0.1), (L, -0.03, z - h - 0.1), (L, -0.03, z), (0, -0.03, z))


def parapet(k, path, z, h, post, mat="white", step=0.5):
    """Balustrade with square balusters: base and rail are clean edges."""
    path = [np.asarray(p, float) for p in path]
    for p, q in zip(path[:-1], path[1:]):
        with k.along(p, q, z) as L:
            with k.use(mat):
                if k.lod == 2:
                    box6(k, 0, L, -0.02, 0.3, 0, h, bottom=False)
                    continue
                box6(k, 0, L, -0.05, 0.35, 0, 0.3); box6(k, 0, L, -0.06, 0.36, h - 0.22, h)
                n = max(1, round(L / post))
                for i in range(n + 1):
                    x = min(max(i * L / n, 0.32), L - 0.32)
                    box6(k, x - 0.32, x + 0.32, -0.12, 0.42, 0, h + 0.12)
                if k.lod == 1:
                    with k.use("shadow"):
                        box6(k, 0, L, 0.1, 0.2, 0.3, h - 0.22, top=False)
                    continue
                m = int(L / step)
                x = (np.arange(m) + 0.5) * L / m
                x = x[np.abs((x + L / n / 2) % (L / n) - L / n / 2) > 0.42]
                a, b, y0, y1, z0, z1 = x - 0.085, x + 0.085, 0.07, 0.24, 0.3, h - 0.22
                o = np.ones_like(x)
                P = lambda u, y, zz: np.stack([u, y * o, zz * o], 1)
                q4 = [np.stack([P(a, y0, z0), P(b, y0, z0), P(b, y0, z1), P(a, y0, z1)], 1), np.stack([P(b, y1, z0), P(a, y1, z0), P(a, y1, z1), P(b, y1, z1)], 1),
                      np.stack([P(a, y1, z0), P(a, y0, z0), P(a, y0, z1), P(a, y1, z1)], 1), np.stack([P(b, y0, z0), P(b, y1, z0), P(b, y1, z1), P(b, y0, z1)], 1)]
                with k.nocollide():
                    g.quads(k, np.concatenate(q4))
                box6(k, 0, L, 0.1, 0.2, 0.3, 0.32)


def face(k, p, q, bays, style, rich=True, ground="arch", corners=(1, 1), balustrade=False):
    """One stretch of a facade from p to q; the bays are given by their widths."""
    top = {"wing": E_WING, "pav": E_PAV, "mid": E_MID}[style]
    with k.along(p, q) as L:
        if k.lod == 2:
            for a, b, m in ((BASE, S1, "ashlar"), (S1, top, "brick")) if ground == "arch" or style == "wing" else ((S1 - 0.6, top, "brick"),):
                with k.use(m):
                    quad(k, (0, 0, a), (L, 0, a), (L, 0, b), (0, 0, b))
        x = 0.0
        scale = L / sum(bays)
        for w in bays:
            with k.at(x + w * scale / 2):
                stamp(k, bay, round(w * scale, 3), style, rich, ground)
            x += w * scale
        quoin = [(c, s) for c, s in ((0, 1), (L, -1)) if corners[0 if s > 0 else 1]]
        if k.lod < 2:
            with k.use("rustic"):
                for c, s in quoin:
                    relief(k, sbox(min(c, c + s * 0.95), 0.75 if ground == "arch" else S1, max(c, c + s * 0.95), top - 0.9), 0.14)
        g.moulding(k, [(0, 0), (L, 0)], S1 + 0.1, 0.62 if style != "wing" else 0.4, 0.5, "trim")
        if rich:
            dentils(k, L, S1 - 0.36, 1.2, 0.3, 0.42, 0.42)
        if style != "wing":
            g.moulding(k, [(0, 0), (L, 0)], S2 + 0.1, 0.3, 0.42, "trim")
        out = 1.25 if style != "wing" else 0.8
        g.moulding(k, [(-out if corners[0] else 0, 0), (L + (out if corners[1] else 0), 0)], top, out, 0.62 if style != "wing" else 0.5, "trim")
        dentils(k, L, top - 0.5, (1.1 if rich else 2.2) if style != "wing" else 1.05, 0.34, out - 0.3, 0.75 if style != "wing" else 0.45)
        if k.lod < 2:                                                  # sill band of the first floor
            with k.use("trim"):
                box6(k, 0, L, -0.1, 0, 9.3, 9.55)


# ---- porticos ----------------------------------------------------------------------------------------------------------------------------

def column(k, h, r):
    with k.use("trim"):
        box6(k, -r * 1.75, r * 1.75, -r * 1.75, r * 1.75, BASE if k.lod == 0 else -0.5, 1.75)
        box6(k, -r * 1.95, r * 1.95, -r * 1.95, r * 1.95, 1.75, 1.95)
        if k.lod == 2:
            k.cylinder(r, h - 1.95, 0, 0, 1.95, n=5, top=False)
        else:
            k.column(h - 1.95, r, 0, 0, 1.95, order="doric", n=11 if k.lod == 0 else 6)


def figure(k):
    if k.lod:
        with k.use("white"):
            k.lathe([(0.42, 0), (0.5, 0.9), (0.45, 1.7), (0.17, 1.95), (0.2, 2.2), (0.03, 2.45)], 5)
        return
    with k.use("white"), k.nocollide():
        k.statue(2.5, "standing", tris=320)


def doors(k, w, gate):
    """Ground floor behind the portico: arch with a grille and below it a door with a small gable, or a gate that fills the arch."""
    h = w / 2
    a = arch_shape(0, 0.0 if gate else 4.35, 3.5, 6.9, n=10)
    d = sbox(-0.95, 0, 0.95, 3.35)
    ops = [(a, "door" if gate else "window")] + ([] if gate else [(d, "door")])
    layered(k, [(-h, h, BASE, 0.75, "plinth"), (-h, h, 0.75, S1 - 0.5, "ashlar")], ops, depth=0.45, glass="window", reveal="trim")
    if k.lod:
        return
    with k.use("trim"):
        relief(k, a.buffer(0.42, quad_segs=6, join_style="mitre").difference(a).intersection(sbox(-3, 0 if gate else 4.35, 3, 9)), 0.14)
        box6(k, -0.22, 0.22, -0.32, -0.1, 6.85, 7.5)
        if gate:
            box6(k, -1.75, 1.75, 0.1, 0.45, 5.0, 5.3)
            return
        relief(k, d.buffer(0.45, join_style="mitre").difference(d).intersection(sbox(-3, 0, 3, 9)), 0.12)
        relief(k, Polygon([(-1.75, 4.0), (1.75, 4.0), (0, 4.75)]), 0.36)
    with k.at(-1.6):
        g.moulding(k, [(0, 0), (3.2, 0)], 4.02, 0.4, 0.35, "trim")


def portico(k, L, xs, bays, gates, statues):
    """Portico before a middle part; frame of the facade with x = 0 at its left end. xs: places of the columns, bays: widths behind it."""
    x = 0.0
    for i, w in enumerate(bays):
        if k.lod < 2:
            with k.at(x + w / 2):
                stamp(k, doors, round(w, 3), i in gates)
        x += w
    if k.lod == 2:
        with k.use("shade"):
            quad(k, (0, 0, BASE), (L, 0, BASE), (L, 0, S1), (0, 0, S1))
    a, b = xs[0] - 0.95, xs[-1] + 0.95
    y = -PORCH
    for c in xs:
        with k.at(c, y + 0.6):
            stamp(k, column, 7.0, 0.42)
    with k.use("trim"):
        box6(k, a, b, y, y + 1.2, 7.0, S1, top=False)
        for c in (a, b - 1.2):
            box6(k, c, c + 1.2, y + 1.2, 0, 7.0, S1, top=False)
        k.flat(sbox(a, y, b, 0), S1 - 0.05, up=False)
    with k.use("paving"):
        k.flat(sbox(a - 0.4, y - 0.5, b + 0.4, 0), S1 + 0.12)
        if k.lod == 0:
            k.box(b - a + 1.2, PORCH + 1.2, 0.15 - BASE, (a + b) / 2, y / 2 - 0.3, BASE)
    g.moulding(k, [(a, 0), (a, y), (b, y), (b, 0)], S1 + 0.12, 0.7, 0.55, "trim")
    for p, q in (((a, y), (b, y)), ((a, 0), (a, y)), ((b, y), (b, 0))):
        with k.along(p, q) as l:
            dentils(k, l, S1 - 0.38, 0.75, 0.24, 0.5, 0.5)
    parapet(k, [(a, 0), (a, y), (b, y), (b, 0)], S1 + 0.12, 1.1, 5.9, mat="trim")
    for i, c in enumerate(statues):
        with k.at(c, y + 0.2, S1 + 0.12):
            with k.use("trim"):
                k.box(0.95, 0.95, 1.25)
            with k.at(0, 0, 1.25, yaw=(i * 37) % 50 - 25):
                stamp(k, figure)
    if k.lod == 0:
        for c in xs[1:-1:2]:
            k.lamp(c + 2.0, y / 2, 5.0, 10)


# ---- the building ------------------------------------------------------------------------------------------------------------------------

def plain(k, p, q, z0, z1, mat="brick"):
    with k.along(p, q) as L:
        with k.use(mat):
            quad(k, (0, 0, z0), (L, 0, z0), (L, 0, z1), (0, 0, z1))
        g.moulding(k, [(-1.2, 0), (L + 1.2, 0)], z1, 1.2, 0.6, "trim")


def corner_block(k, s):
    """Corner block at x < 0 (s = -1) or x > 0: 19 m wide, as deep as the house, with a portico at the end."""
    f = [(-HX, -HY), (-PX, -HY)] if s < 0 else [(PX, -HY), (HX, -HY)]
    bk = [(-PX, HY), (-HX, HY)] if s < 0 else [(HX, HY), (PX, HY)]
    face(k, *f, [6.35] * 3, "pav")
    face(k, *bk, [6.35] * 3, "pav", rich=False)
    x = s * HX
    side = [(x, s * y) for y in (-HY, -END, END, HY)]
    face(k, side[0], side[1], [6.35] * 3, "pav", rich=s < 0)
    face(k, side[2], side[3], [6.35] * 3, "pav", rich=s < 0)
    out = 0.8 * s                                                      # the middle part stands a little forward
    a, b = (x + out, side[1][1]), (x + out, side[2][1])
    with k.use("ashlar"):
        for p, q in ((side[1], a), (b, side[2])):
            with k.along(p, q) as L:
                quad(k, (0, 0, BASE), (L, 0, BASE), (L, 0, E_PAV), (0, 0, E_PAV))
    face(k, a, b, [4.6, 9.3 * 0.99, 4.6], "pav", rich=s < 0, ground="")
    with k.along(a, b) as L:
        portico(k, L, [0.7, 2.3, 6.3, L - 6.3, L - 2.3, L - 0.7], [4.6, L - 9.2, 4.6], (1,), [0.7, 2.3, L - 2.3, L - 0.7])
        parapet(k, [(0, 1.2), (0, -0.5), (L, -0.5), (L, 1.2)], E_PAV, 1.9, 5.0)
    xi = s * PX                                                        # walls that look over the wings
    if s < 0:
        plain(k, (xi, -HY), (xi, HY), E_WING - 1, E_PAV)
    else:
        plain(k, (xi, HY), (xi, -HY), E_WING - 1, E_PAV)
    for y0, y1 in ((-HY, -WY), (WY, HY)):
        p, q = ((xi, y0), (xi, y1)) if s < 0 else ((xi, y1), (xi, y0))
        with k.along(p, q) as L, k.use("ashlar"):
            quad(k, (0, 0, BASE), (L, 0, BASE), (L, 0, E_WING), (0, 0, E_WING))
    x0, x1 = sorted((s * HX, s * PX))
    with k.use("zinc"):
        k.frustum(sbox(x0 - 1.2, -HY - 1.2, x1 + 1.2, HY + 1.2), 0.7, 0.955, E_PAV, top=False)
    with k.use("roof"):
        k.hip_roof(sbox(x0 - 0.73, -HY + 0.12, x1 + 0.73, HY - 0.12), 5.6, E_PAV + 0.69)


def middle_block(k):
    x, y0, y1 = MX, -MY, -5.0
    face(k, (-x, y0), (x, y0), [6.34] * 7, "mid", ground="")
    with k.along((-x, y0), (x, y0)) as L:
        p = L / 7
        xs = [0.55 + i * (L - 1.1) / 7 for i in range(8)]
        portico(k, L, xs, [p] * 7, (0, 6), [xs[0] - 0.2, xs[0] + 1.3] + xs[1:-1] + [xs[-1] - 1.3, xs[-1] + 0.2])
    for a, b in (((x, y0), (x, y1)), ((x, y1), (-x, y1)), ((-x, y1), (-x, y0))):
        plain(k, a, b, E_WING - 1, E_MID)
    for s in (-1, 1):                                                  # the narrow flanks before the wings
        p, q = ((x, -MY), (x, -WY)) if s > 0 else ((-x, -WY), (-x, -MY))
        with k.along(p, q) as L, k.use("ashlar"):
            quad(k, (0, 0, BASE), (L, 0, BASE), (L, 0, E_WING), (0, 0, E_WING))
    o = 0.55
    parapet(k, [(-x - o, y0 - o), (x + o, y0 - o), (x + o, y1 + o), (-x - o, y1 + o), (-x - o, y0 - o)], E_MID, 1.8, 6.0)
    with k.use("zinc"):
        k.flat(sbox(-x - 1.2, y0 - 1.2, x + 1.2, y1 + 1.2), E_MID + 0.02)
    with k.use("roof"):
        k.frustum(sbox(-x + 1.6, y0 + 1.6, x - 1.6, y1 - 1.6), 4.2, 0.52, E_MID, top=False)
    with k.use("zinc"):
        k.flat(sbox(-(x - 1.6) * 0.52, (y0 + y1) / 2 - (y1 - y0 - 3.2) / 2 * 0.52, (x - 1.6) * 0.52, (y0 + y1) / 2 + (y1 - y0 - 3.2) / 2 * 0.52), E_MID + 4.2)
    if k.lod == 0:
        with k.use("iron"):
            k.cylinder(0.07, 9.0, 0, y0 + 3.4, E_MID, n=5)


def gable(k, x0, x1, y0, y1, z, h, along="x"):
    """Low roof of a wing with its ridge along x or y."""
    with k.use("roof"):
        if along == "x":
            m = (y0 + y1) / 2
            quad(k, (x0, y0, z), (x1, y0, z), (x1, m, z + h), (x0, m, z + h)); quad(k, (x1, y1, z), (x0, y1, z), (x0, m, z + h), (x1, m, z + h))
        else:
            m = (x0 + x1) / 2
            quad(k, (x1, y0, z), (x1, y1, z), (m, y1, z + h), (m, y0, z + h)); quad(k, (x0, y1, z), (x0, y0, z), (m, y0, z + h), (m, y1, z + h))


COURTS = [(-60.0, -24.0, -6.6, 5.3), (26.7, 62.8, -7.5, 4.4)]


def wings(k):
    for s in (-1, 1):
        a, b = sorted((s * PX, s * MX))
        face(k, (a, -WY), (b, -WY), [4.35] * 10, "wing", corners=(0, 0))
        parapet(k, [(a, -WY - 0.35), (b, -WY - 0.35)], E_WING, 1.55, 4.35)
        c = COURTS[0 if s < 0 else 1]
        gable(k, a, b, -WY, c[2], E_WING, 4.3)
        gable(k, a, b, c[3], WY, E_WING, 4.0)
        for x0, x1 in ((a, c[0]), (c[1], b)):                          # flat roofs beside the courts
            if x1 - x0 > 0.1:
                with k.use("zinc"):
                    k.flat(sbox(x0, c[2], x1, c[3]), E_WING)
        with k.use("shadow"):                                          # walls of the court
            for p, q in (((c[0], c[2]), (c[0], c[3])), ((c[1], c[3]), (c[1], c[2])), ((c[1], c[2]), (c[0], c[2])), ((c[0], c[3]), (c[1], c[3]))):
                quad(k, (*q, 4.0), (*p, 4.0), (*p, E_WING), (*q, E_WING), both=True)
            k.flat(sbox(c[0], c[2], c[1], c[3]), 4.0)
        face(k, (b, WY), (a, WY), [4.35] * 10, "wing", rich=False, corners=(0, 0))
        if k.lod < 2:
            for x in (a + 9, a + 24, a + 36):                          # chimneys
                with k.use("ashlar"):
                    k.box(1.6, 0.9, 5.2, x, -8.4, E_WING)
    x = MX
    face(k, (x, HY), (-x, HY), [6.34] * 7, "mid", rich=False)           # back of the middle
    for s in (-1, 1):
        p, q = ((x, 5.0), (x, HY)) if s > 0 else ((-x, HY), (-x, 5.0))
        plain(k, p, q, E_WING - 1, E_MID)
        p, q = ((x, WY), (x, HY)) if s > 0 else ((-x, HY), (-x, WY))
        with k.along(p, q) as L, k.use("ashlar"):
            quad(k, (0, 0, BASE), (L, 0, BASE), (L, 0, E_WING), (0, 0, E_WING))
    plain(k, (-x, 5.0), (x, 5.0), E_WING - 1, E_MID)
    with k.use("zinc"):
        k.flat(sbox(-x, -5.0, x, 5.0), E_WING); k.flat(sbox(-x - 1, 4.0, x + 1, HY + 1), E_MID + 0.02)
    with k.use("roof"):
        k.hip_roof(sbox(-x + 0.5, 5.5, x - 0.5, HY - 0.5), 4.2, E_MID)


WALK = 1.35                                      # the lowered walk on Fovam ter


def square_side(k):
    """Lowered walk before the end on Fovam ter: wall with a railing and two flights of stairs."""
    if k.lod:
        return
    x0, x1 = -HX - 6.4, -HX - 6.0
    top = 3.45
    gaps = [(-15.5, -12.0), (12.0, 15.5)]
    ys = [-31.0] + [v for q in gaps for v in q] + [31.0]
    with k.use("plinth"):
        for a, b in zip(ys[::2], ys[1::2]):
            box6(k, x0, x1, a, b, 0.0, top + 0.12)
    for a, b in zip(ys[::2], ys[1::2]):
        g.rail(k, [((x0 + x1) / 2, a + 0.1), ((x0 + x1) / 2, b - 0.1)], top + 0.12, 0.95)
    n = 14
    with k.use("trim"):
        for a, b in gaps:
            for i in range(n):
                box6(k, x1 + i * 0.32, x1 + (i + 1) * 0.32, a, b, 0.0, top - (i + 1) * (top - WALK) / (n + 1))


def build(k):
    materials(k)
    corner_block(k, -1); corner_block(k, 1)
    middle_block(k); wings(k)
    square_side(k)
    for x in (-75, -58, -44, -30, -18, -9, 0, 9, 18, 30, 44, 58, 75):   # yellow light on the river front, photograph 12
        k.flood(x, -36.0, 0.6, 26)
    for y in (-20, 0, 20):
        k.flood(-HX - 8, y, 3.8, 24)
    for x in (-60, -30, 0, 30, 60):
        k.flood(x, 34.0, 1.5, 12)


def main():
    e, n, front, ground = g.ground_of("corvinus")
    pads = [([(-90.6, -31.0), (-64, -31.0), (-64, 31.0), (-90.6, 31.0)], WALK - 0.03), ([(-64, -30.6), (-44, -30.6), (-44, -20), (-64, -20)], 0.9), ([(-44, -30.6), (-25, -30.6), (-25, -20), (-44, -20)], 0.45),
            ([(-25, -34.0), (25, -34.0), (25, -20), (-25, -20)], -0.02)]
    G = Ground(e, n, front, ground)                                   # the lowered walk climbs to the street at both ends; towards the square it has a wall
    pads += G.apron([(-90.6, -31.0), (-64, -31.0)], WALK - 0.03, 9) + G.apron([(-64, 31.0), (-90.6, 31.0)], WALK - 0.03, 9)
    g.export("corvinus", build, e=e, n=n, front=front, ground=ground, replaces=["w25043411"], pads=pads, info={"name": "Main Customs House, Corvinus University", "year": 1874, "architect": "Miklos Ybl"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
