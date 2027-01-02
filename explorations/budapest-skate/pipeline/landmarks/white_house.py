"""White House, Budapest (1947 to 1950), Szechenyi rakpart 19: office block of the ministries and of the members of parliament, two long wings clad with travertine, a colonnade along the quay.

Looked up: outline and year from OpenStreetMap; a photograph of 1950 (Fortepan) shows the house finished. No source for the architect could be opened.
Measured: rows of windows, loggia and narrow fronts in a photograph from the river with the outline as the scale, storeys (3.73 m) in a frontal one; the south court (columns of the cross wing, glass hall, step in the
east wing) with the solved camera of a photograph from the street beside it and that of the river photograph, which agree; the block in the middle from the river and in the aerial photograph of 2016.
Guessed: the front towards Balassi Balint utca (only seen at a flat angle), the inner court, the number of windows behind the colonnade and in the north court, which roller shutters are down.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, glazed, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 487.61, 1589.48, 279.06, 105.53 + 0.12
X = 42.14                                                                 # half length of the front on the quay
BAY = 3.918
STOREY = 3.73
FIRST = 9.88                                                              # sill of the first of the five regular storeys
PITCH, BAR = (0.98, 1.02), 0.2                                             # small windows of the narrow fronts: three by three, width of the stone between them
W_, H_ = 1.85, 1.72                                                       # regular window
BOX = 0.26                                                                # height of the green box of the roller shutter in its head
HALL, SLAB, TOP = 3.9, 5.15, 28.9                                          # soffit of the colonnade, parapet of the loggia, roof of the wings
CLAD, HIGH = 32.7, 34.0                                                    # the block in the middle: top of its clad walls towards the courts, its roof
DEEP = 4.2                                                                # depth of the colonnade
WS = [(42.14, 0.0), (42.95, 15.14)]                                       # south end of the west wing
WN = [(-41.32, 15.14), (-42.14, 0.0)]                                      # north end
ES, EN = [(44.06, 36.32), (44.82, 50.69)], [(-39.12, 55.72), (-39.9, 41.34)]
STEP = 1.0                                                                # beside the cross wing the court fronts of the east wing stand back by this
SOUTH = [(19.3, 15.14), (20.6, 38.72)]                                     # faces of the cross wing towards the two courts, each from left to right
NORTH = [(-16.7, 40.95), (-18.5, 15.14)]
STONE, PALE = "#c8c1b3", "#b3a794"                                          # two travertines
CLEAN = 0.7                                                                # roughness: up to 0.7 the shader adds no streaks and soot; the travertine is clean in all photographs of 2013 to 2017
SHUT = (0, 0, 0, 0, 0, 0, 0.35, 0.5, 0.75, 0.97)                            # roller shutters: closed share, one is picked for each window


def materials(k):
    slab = dict(pattern="ashlar", size=(0.86, STOREY / 3), line=0.012, rough=CLEAN)      # upright slabs, three rows for each storey
    k.material("stone", STONE, color3=s.shade(STONE, 0.93), vary=0.05, **slab)
    k.material("court", "#beb29e", color3=PALE, vary=0.1, **slab)
    k.material("trim", s.shade(STONE, 1.05), vary=0.04, rough=CLEAN)
    k.material("strips", "#bdb3a2", pattern="ashlar", size=(0.42, 9.0), line=0.02, color3="#a59a88", vary=0.06, rough=CLEAN)
    k.material("rubble", "#8b7556", pattern="ashlar", size=(0.5, 0.34), line=0.035, color2="#b3a68d", color3="#a8926c", vary=0.22)
    k.material("blocks", "#a59a88", pattern="ashlar", size=(0.8, 0.5), line=0.014, vary=0.12, rough=CLEAN)
    k.material("granite", "#a5a29d", pattern="ashlar", size=(0.44, 9.0), line=0.018, color3="#7f7d79", vary=0.16)
    k.material("grid", STONE, pattern="lattice", size=PITCH, line=BAR, vary=0.05, rough=CLEAN)
    k.material("column", "#cbc6bb", vary=0.05, rough=0.55)
    k.material("green", "#33685f", rough=0.5, vary=0.05)
    k.material("blind", "#b1a995", rough=0.6, pattern="rustic", size=(9.0, 0.09), line=0.008, strength=0.8, vary=0.02)
    k.material("glass", "#323c40", rough=0.08, kind="window", pattern="panes", size=(6.0, 6.0), color2="#2f6058", line=0.06, lit=0.35, color3="#c9c3b4")
    k.material("big", "#3a474d", rough=0.06, kind="window", pattern="panes", size=(0.85, 0.9), color2="#33685f", line=0.07, lit=0.4)
    k.material("glass2", "#2e383b", rough=0.08, kind="window", pattern="panes", size=(0.8, 0.8), color2="#2f6058", line=0.08, lit=0.5)
    k.material("small", "#3b464a", rough=0.08, kind="window", pattern="panes", size=PITCH, color2="#4c5a54", line=0.05, lit=0.3, inside="plain")
    k.material("band", "#323c40", rough=0.1, kind="window", pattern="panes", size=(0.66, 6.0), color2="#3f5650", line=0.07, lit=0.3, inside="home")
    k.material("wide", "#37464b", rough=0.06, kind="window", pattern="panes", size=(2.3, 6.0), color2="#54625c", line=0.06, lit=0.4, inside="hall")
    k.material("black", "#1f272b", rough=0.08, kind="window", pattern="panes", size=(1.49, 6.0), color2="#14181a", line=0.06, lit=0.4, inside="home")
    k.material("iron", "#1b1f21", rough=0.5)
    k.material("metal", "#c3c7c8", rough=0.35, metal=0.5)
    k.material("rail", "#9ba09d", metal=0.4, pattern="lattice", size=(0.14, 1000.0), line=0.03)
    k.material("grille", "#d5d8d8", pattern="lattice", size=(0.16, 1000.0), line=0.035)
    k.material("roller", "#aab2b6", pattern="corrugated", size=(0.12, 0.12), rough=0.5, vary=0.05)
    k.material("roof", "#6d7072", pattern="seams", size=(1.2, 8.0), vary=0.1)
    k.material("pale", "#d6d5d0", vary=0.05)
    k.material("gravel", "#b8a98c", vary=0.12)
    k.material("plaster", "#9d9b95", vary=0.12)
    k.material("soffit", "#c4c0b6", vary=0.05, rough=CLEAN)
    k.material("floor", "#8f8b83", pattern="paving", size=(0.8, 0.8), line=0.01, vary=0.08)
    k.material("bronze", "#3d4138", rough=0.5, metal=0.4, vary=0.08)
    k.material("leaf", "#31492c", vary=0.25)
    k.material("lamp", "#fff0cf", kind="light", lit=0.9)
    s.flag_materials(k)
    s.rows_material(k, STONE, "#2c3639", 0.35)


# ---- windows -----------------------------------------------------------------------------------------------------------------------------

def sashes(k, r, y=0.22):
    """What the kit does not draw in a regular window: the green box of the roller shutter, the post between the wide and the narrow sash, the cross bar of the narrow one."""
    if k.lod:
        return
    q = []
    for x in r.xs:
        x0, x1, z1 = x - r.w / 2, x + r.w / 2, r.z + r.h - BOX
        p, m = x0 + 0.62 * r.w, r.z + (r.h - BOX) * 0.5
        for a, b, c, d, v in ((x0, x1, z1, r.z + r.h, y - 0.06), (p, p + 0.09, r.z, z1, y - 0.03), (p + 0.09, x1, m, m + 0.08, y - 0.03)):
            q.append([(a, v, c), (b, v, c), (b, v, d), (a, v, d)])
    with k.use("green"):
        lv.quads(k, q)


def regular(k, xs, floors=range(5), **kw):
    """Rows of the office windows, some with their shutters down."""
    return [Row(tuple(xs), FIRST + STOREY * i, W_, H_, frame=0, sill=0, bars=(1, 0, 1), shut=("blind", *(float(v) for v in k.rng.choice(SHUT, len(xs)))), **kw) for i in floors]


def wall(k, a, b, rows, z0=FOOT, z1=TOP, gates=(), back=None, mat="stone"):
    """Clad wall from a to b with rows of windows. Returns its length."""
    with k.along(a, b) as L:
        with k.use(mat):
            s.front(k, L, z0, z1, rows, gates, depth=0.22, back=back)
        for r in rows:
            if r.fill == "window" and not r.glass:
                sashes(k, r)
    return L


def rubble(k, poly, y=0.0, cell=1.1, mat="rubble"):
    """Wall of rough stones: the net of the pattern is bent from metre to metre, so that the joints run crooked and the stones differ in size."""
    if k.lod:
        with k.use(mat):
            return lv.poly_face(k, poly, y)
    x0, z0, x1, z1 = poly.bounds
    n, m = max(1, math.ceil((x1 - x0) / cell)), max(1, math.ceil((z1 - z0) / cell))
    dx, dz = (x1 - x0) / n, (z1 - z0) / m
    bend = k.rng.uniform(-0.3, 0.3, (n + 1, m + 1, 2))
    for i in range(n):
        for j in range(m):
            for q in g8._parts(poly.intersection(sbox(x0 + dx * i, z0 + dz * j, x0 + dx * (i + 1), z0 + dz * (j + 1)))):
                c, f = g8._earcut(q)
                u, v = (c[:, 0] - x0) / dx - i, (c[:, 1] - z0) / dz - j
                o = sum(w[:, None] * bend[i + a, j + b] for a, b, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)))
                with k.use(mat):
                    k.mesh(np.column_stack([c[:, 0], np.full(len(c), y), c[:, 1]]), f, uv=c + o)


# ---- front on the quay -------------------------------------------------------------------------------------------------------------------

def quay_front(k):
    """Front on the Danube: colonnade, seven and seven big windows with the loggia between them, five storeys above."""
    with k.at(-X, 0):
        L = 2 * X
        xs = [X + BAY * i for i in range(-10, 11)]
        a, b = X - 13.75, X + 13.75
        hole = sbox(a, SLAB, b, 9.15)
        rows = regular(k, xs)
        with k.use("stone"):
            s.front(k, L, HALL, TOP, rows, [hole], depth=0.22, back=1.9)
        for r in rows:
            sashes(k, r)
        for x in [q for q in xs if abs(q - X) > 14]:                         # big windows in stone frames
            big_window(k, x)
        with k.use("stone"):
            lv.poly_face(k, hole, 1.9)
        with k.use("floor"):
            k.flat([(a, 0.03), (b, 0.03), (b, 1.9), (a, 1.9)], SLAB + 0.01)
        for i in range(7):                                                  # glass walls and columns of the loggia
            x = X + BAY * (i - 3)
            pane(k, sbox(x - 1.62, SLAB + 0.05, x + 1.62, 8.95), 1.84, "wide")
        with k.use("column"):
            for i in range(6):
                k.lathe([(0.27, SLAB), (0.25, 9.15)], 10 if k.lod == 0 else 5, X + BAY * (i - 2.5), 0.4, crease=60)
        with k.use("rail"):
            for y, f in ((0.1, False), (0.12, True)):
                lv.poly_face(k, sbox(a, SLAB, b, SLAB + 0.95), y, flip=f)
        if k.lod == 0:
            with k.use("metal"):
                k.box(b - a, 0.07, 0.05, X, 0.11, SLAB + 0.95, bottom=True)
            for q in (-1, 1):
                s.flag(k, X + q * 2.5 * BAY, 0.14, 6.5, length=3.1, lift=58, cloth=(1.05, 2.0), pole="metal")
        # colonnade
        with k.use("soffit"):
            k.flat([(0, 0), (L, 0), (L + 0.2, DEEP), (0.2, DEEP)], HALL, up=False)
        with k.use("column"):
            for i in range(22):
                k.lathe([(0.32, -0.4), (0.3, HALL)], 12 if k.lod == 0 else 6 if k.lod == 1 else 4, X + BAY * (i - 10.5), 0.42, crease=60)
        with k.use("floor"):
            z = [(0.0, -0.13), (24.0, 0.0), (L, 0.0)]
            lv.quads(k, [[(p, 0, u + s.FLOOR), (q, 0, v + s.FLOOR), (q, DEEP + 0.3, v + s.FLOOR), (p, DEEP + 0.3, u + s.FLOOR)] for (p, u), (q, v) in zip(z[:-1], z[1:])])
    behind_columns(k)
    for i in range(-10, 11, 4):
        x = BAY * i
        with k.use("lamp"):
            if k.lod < 2:
                k.box(0.42, 0.42, 0.07, x, DEEP / 2, HALL - 0.07, bottom=True, top=False)
        k.lamp(x, DEEP / 2, HALL - 0.3, 9)


def behind_columns(k):
    """Wall at the back of the colonnade: entrance between blocks of stone, rough stone beside it and at both ends, two tiers of windows between grey posts."""
    ENTRY, ROUGH, LAST = 5.5, 10.3, 32.95
    with k.at(0, DEEP):
        doors = [sbox(c - 1.55, 0, c + 1.55, 3.0) for c in (-BAY, BAY)]
        with k.use("blocks"):
            lv.poly_face(k, sbox(-ENTRY, FOOT, ENTRY, HALL).difference(doors[0]).difference(doors[1]), 0)
            for p in doors:
                lv.rim(k, p, 0, 0.35)
        for p in doors:
            pane(k, p, 0.35, "black")
        if k.lod == 0:
            with k.use("bronze"):
                s.slab(k, -0.5, 0.5, 2.25, 3.05, 0.05)
            for i, c in enumerate(("flag_red", "flag_white", "flag_green")):         # memorial plaque with the national colours
                with k.use(c):
                    s.slab(k, -0.5, 0.5, 1.15 + 0.22 * (2 - i), 1.37 + 0.22 * (2 - i), 0.05)
        for q in (-1, 1):
            side = lambda a, b, z0, z1: sbox(*sorted((q * a, q * b))[:1], z0, sorted((q * a, q * b))[1], z1)
            slits = [side(6.6 + d, 7.9 + d, z, z + 0.4) for d in (0, 2.1) for z in (1.35, 2.95)]
            rough = side(ENTRY, ROUGH, FOOT, HALL)
            for p in slits if k.lod == 0 else ():
                rough = rough.difference(p)
            rubble(k, rough)
            for p in slits:
                if k.lod == 0:
                    with k.use("trim"):
                        lv.rim(k, p, 0, 0.2)
                pane(k, p, 0.2 if k.lod == 0 else -0.03, "glass2")
            rubble(k, side(LAST, X + 0.11 + q * 0.11, FOOT, HALL))
            xw = sorted(q * BAY * i + d for i in range(3, 9) for d in (-0.95, 0.95))
            rows = [Row(tuple(xw), 0.35, 1.6, 1.35, frame=0, sill=0, glass="glass2", bars=(2, 0, 1), far=False), Row(tuple(xw), 2.05, 1.6, 1.6, frame=0, sill=0, glass="glass2", bars=(2, 0.3, 1))]
            a, b = sorted((q * ROUGH, q * LAST))
            with k.use("blocks"):
                s.front(k, b, FOOT, HALL, rows, depth=0.25, x0=a)
            if k.lod < 2:
                with k.use("trim"):                                         # stone posts between the windows
                    for i in range(3, 10):
                        x = q * BAY * (i - 0.5)
                        s.slab(k, x - 0.2, x + 0.2, 0, HALL, 0.14, top=False, bottom=False)
        if k.lod == 0:
            with k.use("trim"):                                             # two steps before the entrance
                for i in range(2):
                    g8.block(k, -ENTRY - 0.34 * (1 - i), ENTRY + 0.34 * (1 - i), 0, 0.13 * (i + 1), 1.9 - 0.36 * i)
            for i in range(-9, 10, 2):
                if abs(i) > 2:
                    s.box_tree(k, BAY * i / 2 * 2, -DEEP + 0.55 + 1.0, box="pale", leaf="leaf")


def big_window(k, x):
    """Window of the first floor: a box of stone that stands out, green wood in it with two casements under two lights, a panel above and one below."""
    z0, z1, w = SLAB + 0.05, 8.5, 1.15
    if k.lod == 2:
        pane(k, sbox(x - w, z0 + 0.8, x + w, z1), -0.07, "glass2")
        return
    if k.lod == 0:
        with k.use("trim"):
            g8.relief(k, sbox(x - w - 0.15, z0 - 0.15, x + w + 0.15, z1 + 0.15).difference(sbox(x - w, z0, x + w, z1)), 0.27)
    y = -0.05
    with k.use("green"):
        lv.poly_face(k, sbox(x - w, z0, x + w, z1), y)
        if k.lod == 0:
            s.slab(k, x - 0.92, x + 0.92, z0 + 0.12, z0 + 0.82, 0.04, y=y)
            s.slab(k, x - 0.98, x + 0.98, z1 - 0.5, z1 - 0.08, 0.06, y=y)
    glazed(k, sbox(x - 0.92, z0 + 0.92, x + 0.92, z1 - 0.56), y - 0.03, "big", 2, 0.33)


# ---- narrow fronts -----------------------------------------------------------------------------------------------------------------------

def group(x, z):
    """Outline of three by three small windows, x: middle, z: lower edge."""
    w, h = 3 * PITCH[0] - BAR, 3 * PITCH[1] - BAR
    return sbox(x - w / 2, z, x + w / 2, z + h)


def strip(k, x, z):
    """One group of small windows: stone bars flush with the wall and the glass deep behind them; at level 1 a pattern. The pattern has its bars in the middle of its cells, so the first cell begins half an
    opening beside the edge."""
    p = group(x, z)
    x0, z0, *_ = p.bounds
    w, h = PITCH[0] - BAR, PITCH[1] - BAR
    if k.lod == 0:
        cells = [sbox(x0 + PITCH[0] * i, z0 + PITCH[1] * j, x0 + PITCH[0] * i + w, z0 + PITCH[1] * j + h) for i in range(3) for j in range(3)]
        with k.use("trim"):
            bars = p
            for c in cells:
                bars = bars.difference(c)
                lv.rim(k, c, 0.0, 0.3)
            lv.poly_face(k, bars, 0.0)
        pane(k, p, 0.3, "small")
        return
    pane(k, p, -0.03, "small")
    with k.use("grid"):
        lv.poly_face(k, p, -0.1, uv0=(x0 + w / 2, z0 + h / 2))


def narrow(k, a, b, x, groups, balcony=False, base=0):
    """Narrow front of a wing: almost closed wall with one strip of small windows; z: sills of its groups. base: 1, -1: the wing stands on a base of rough stone, which leaves the end of the colonnade open at x = 0 or at the other end."""
    with k.along(a, b) as L:
        ps = [] if k.lod else [group(x, z) for z in groups]
        door = [sbox(x - 1.4, 6.15, L - 1.0, 7.85)] if balcony else []
        with k.use("stone"):
            poly = sbox(0, HALL if base else FOOT, L, TOP)
            for p in ps + door:
                poly = poly.difference(p)
            lv.poly_face(k, poly, 0)
            for p in door:
                lv.rim(k, p, 0, 1.2)
                lv.poly_face(k, p, 1.2)
        if k.lod == 2:                                                         # the groups above each other as one surface, whose bars are the wall between them
            z0, z1 = groups[0], groups[-1] + STOREY
            with k.use("rows"):
                k.mesh([[x - 1.39, -0.06, z0], [x + 1.39, -0.06, z0], [x + 1.39, -0.06, z1], [x - 1.39, -0.06, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0.29, 1], [0.29, 2], [0.29 + len(groups), 2], [0.29 + len(groups), 1]], aux=k.rng.random())
        for z in groups if k.lod < 2 else ():
            strip(k, x, z)
        if balcony:
            x0, x1 = x - 1.4, L - 1.0
            glazed(k, sbox(x0, 6.2, x0 + 0.5 * (x1 - x0), 7.85), 1.15 if k.lod < 2 else -0.05, "glass2", 3, 0)
            if k.lod < 2:
                with k.use("column"):
                    k.lathe([(0.2, 6.2), (0.19, 7.85)], 8 if k.lod == 0 else 5, x0 + 0.56 * (x1 - x0), 0.5, crease=60)
            with k.use("trim"):
                s.slab(k, x0, x1, 5.0, 6.2, 0.45)
        if base:
            u0, u1 = (DEEP, L) if base > 0 else (0, L - DEEP)
            holes = [sbox(u0 + xx - 0.75, z, u0 + xx + 0.75, z + h) for xx in s.spread(u1 - u0, 4) for z, h in ((0.55, 0.9), (2.85, 0.8))]
            wall_ = sbox(u0, FOOT, u1, HALL + 0.02)
            for p in holes if k.lod == 0 else ():
                wall_ = wall_.difference(p)
            rubble(k, wall_, 0.02)
            for p in holes:
                if k.lod == 0:
                    with k.use("blocks"):
                        lv.rim(k, p, 0.02, 0.2)
                pane(k, p, 0.2 if k.lod == 0 else -0.03, "glass2")
    return L


def arms(k, x, z):
    """Coat of arms of Hungary in bronze: shield with four bars on the left and the double cross on three hills on the right, the crown with its leaning cross above."""
    half = [(0, -1.05), (0.34, -0.8), (0.58, -0.25), (0.62, 0.75), (0.0, 0.75)]
    shield = Polygon([(x + a, z + b) for a, b in half] + [(x - a, z + b) for a, b in half[::-1]])
    with k.use("bronze"):
        g8.relief(k, shield, 0.13)
        g8.relief(k, Polygon([(x + 0.5 * math.cos(t), z + 0.82 + 0.5 * math.sin(t)) for t in np.linspace(0, math.pi, 8)]), 0.13)
        s.slab(k, x - 0.55, x + 0.55, z + 0.78, z + 0.94, 0.2)
        k.beam((x, -0.08, z + 1.3), (x + 0.1, -0.08, z + 1.7), 0.06)
        k.beam((x - 0.08, -0.08, z + 1.56), (x + 0.2, -0.08, z + 1.5), 0.06)
    with k.use("trim"):
        for i in range(4):                                                     # bars of silver
            u = z + 0.52 - 0.33 * i
            w = 0.5 if i < 3 else 0.3
            s.slab(k, x - w, x - 0.05, u - 0.07, u + 0.07, 0.03, y=-0.13)
        s.slab(k, x + 0.23, x + 0.31, z - 0.45, z + 0.58, 0.03, y=-0.13)
        for u, w in ((0.3, 0.19), (0.06, 0.24)):
            s.slab(k, x + 0.27 - w, x + 0.27 + w, z + u - 0.04, z + u + 0.04, 0.03, y=-0.13)


def ends(k):
    g4 = [FIRST - 0.35 + STOREY * i for i in range(5)]
    narrow(k, *WS, 9.1, g4, balcony=True, base=1)
    g3 = [FIRST - 0.35 + STOREY * i for i in range(-1, 5)]
    narrow(k, *WN, 7.6, g3, base=-1)
    if k.lod == 0:
        with k.along(*WN) as L:
            arms(k, L - 3.5, 26.0)
    narrow(k, *ES, 7.0, [FIRST - 0.35 + STOREY * i for i in range(-2, 5)])
    narrow(k, *EN, 7.2, [FIRST - 0.35 + STOREY * i for i in range(-1, 5)])


def street_front(k):
    """Front towards Balassi Balint utca."""
    with k.along(ES[1], EN[0]) as L:
        xs = [L / 2 + BAY * i for i in range(-10, 11)]
        rows = [*regular(k, xs, range(-1, 5)), Row(tuple(xs), 2.6, W_, 1.3, frame=0, sill=0, bars=(2, 0, 1))]
        with k.use("stone"):
            s.front(k, L, FOOT, TOP, rows, depth=0.22)
        for r in rows[:-1]:
            sashes(k, r)


# ---- courts ------------------------------------------------------------------------------------------------------------------------------

def east(x):
    """y of the court front of the east wing."""
    (x0, y0), (x1, y1) = ES[0], EN[1]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def courts(k):
    """Walls towards the two open courts."""
    low = dict(far=False)
    pitch = 3.55
    # west wing
    for a, b, n in ((WS[1], SOUTH[0], 6), (NORTH[1], WN[0], 6)):
        L = math.dist(a, b)
        wall(k, a, b, regular(k, [L / 2 + pitch * (i - (n - 1) / 2) for i in range(n)], range(-1, 5), **low), mat="court")
    # cross wing: on the south side five columns of office windows and five of small ones, on the north side four and six; two rows of small ones for each storey
    for (a, b), big, small in ((SOUTH, (9.45, 12.4, 15.35, 18.35, 21.35), (1.05, 2.5, 3.95, 5.4, 6.85)), (NORTH, (2.6, 5.6, 8.6, 11.6), (14.9, 16.4, 17.9, 19.4, 20.9, 22.4))):
        tiny = [Row(small, FIRST + 1.25 + STOREY / 2 * i, 0.6, 0.6, frame=0, sill=0, glass="glass", bars=(1, 0, 1), flat=i < 0 or a is NORTH[0], far=False) for i in range(-1, 11)]
        rows = [r._replace(w=1.5) for r in regular(k, big, range(6))] + [r._replace(w=1.5) for r in regular(k, big, range(-1, 0), **low)]
        with k.along(a, b) as L:
            with k.use("court"):
                s.front(k, L, FOOT, CLAD, [*rows, *tiny], depth=0.22)
            for r in rows:
                sashes(k, r)
    # east wing: beside the cross wing it stands back and is as high as that
    xs, xn = 26.6, -27.0
    a = SOUTH[1]
    wall(k, a, (xs, east(xs) + STEP), [*regular(k, (1.6,), range(-1, 5), **low), *[r._replace(w=0.9) for r in regular(k, (4.4,), range(-1, 5), **low)]], z1=32.0, mat="court")
    wall(k, (xs, east(xs)), ES[0], [*regular(k, [q - xs for q in (27.98, 31.56, 35.01, 38.59, 42.2)], range(-1, 5), **low),
                                   Row(tuple(ES[0][0] - xs - 1.2 - 1.15 * i for i in range(5)), 1.9, 0.55, 0.6, frame=0, sill=0, bars=(1, 0, 1), far=False),
                                   Row(tuple(ES[0][0] - xs - 1.2 - 1.15 * i for i in range(5)), 3.2, 0.55, 0.6, frame=0, sill=0, bars=(1, 0, 1), far=False),
                                   Row((1.6, 5.2), 0.1, 1.5, 3.4, frame=0, sill=0, bars=(2, 0, 1), far=False)], mat="court")
    wall(k, EN[1], (xn, east(xn)), regular(k, (2.3, 5.85, 9.4), range(-1, 5), **low), mat="court")
    wall(k, (xn, east(xn) + STEP), NORTH[0], regular(k, (2.2, 5.2, 8.2), range(-1, 6), **low), z1=CLAD, mat="court")
    with k.use("court"):
        for p, q, z in (((xs, east(xs) + STEP), (xs, east(xs)), 32.0), ((xn, east(xn)), (xn, east(xn) + STEP), CLAD)):
            with k.along(p, q) as L:
                lv.poly_face(k, sbox(0, FOOT, L, TOP), 0)
    with k.use("roof"):
        k.flat([(SOUTH[1][0], SOUTH[1][1]), (xs, east(xs) + STEP), (xs, east(xs) + 9), (SOUTH[1][0], SOUTH[1][1] + 8)], 32.0)
        k.flat([(xn, east(xn) + STEP), NORTH[0], (NORTH[0][0], NORTH[0][1] + 8), (xn, east(xn) + 9)], CLAD)
    with k.use("court"):                                                    # backs of these higher parts, above the roof of the wing
        for ring, z in (([(xs, east(xs) + STEP), (xs, east(xs) + 9), (SOUTH[1][0], SOUTH[1][1] + 8)], 32.0), ([(NORTH[0][0], NORTH[0][1] + 8), (xn, east(xn) + 9), (xn, east(xn) + STEP)], CLAD)):
            for p, q in zip(ring[:-1], ring[1:]):
                with k.along(p, q) as L:
                    lv.poly_face(k, sbox(0, TOP - 0.1, L, z), 0)
    glass_hall(k)
    low_building(k)


def glass_hall(k):
    """Hall of black glass between the wings on the south side: it hangs in a stone frame over four pillars of grey granite; its glass roof slopes forward and carries rows of small lamps."""
    a, b, z0, z1 = (30.8, 18.4), (31.8, 34.0), 4.0, 10.1
    F, back = 0.42, 24.6                                                     # width of the stone frame; here stands the wall of the ground floor
    with k.along(a, b) as L:
        sill, head = z0 + 1.5, z0 + 4.25
        posts = [F + (L - 2 * F) * i / 10 for i in range(11)]
        with k.use("trim"):
            for u in (0, L - F):
                s.slab(k, u, u + F, z0, z1, 0.0 if k.lod else 0.35)
                lv.quads(k, [[(u, 0, z1), (u + F, 0, z1), (u + F, 4.0, z1), (u, 4.0, z1)]])
            s.slab(k, F, L - F, z0 - 0.02, z0 + 0.1, 0.3, ends=False)
        with k.use("granite"):
            lv.poly_face(k, sbox(F, z0, L - F, sill), -0.05)
        pane(k, sbox(F, sill, L - F, head), 0.1, "black")
        with k.use("black"):                                                 # sloping roof of glass
            e = [(F, -0.3, head), (L - F, -0.3, head), (L - F, 1.7, z1 - 0.15), (F, 1.7, z1 - 0.15)]
            k.mesh(e, [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L - 2 * F, 0], [L - 2 * F, 2.6], [0, 2.6]], aux=0.97)
            lv.quads(k, [[(L - F, -0.3, head), (F, -0.3, head), (F, 0.1, head), (L - F, 0.1, head)]])
        with k.use("gravel"):
            k.flat([(F, 1.7), (L - F, 1.7), (L - F, 11.2), (F, 11.2)], z1 - 0.15)
        with k.use("soffit"):
            k.flat([(0, 0), (L, 0), (L, 7.0), (0, 7.0)], z0, up=False)
        with k.use("court"):                                                 # sides
            for u, w in ((0, -1), (L, 1)):
                lv.quads(k, [[(u, 0, z0), (u, 11.2, z0), (u, 11.2, z1), (u, 0, z1)][::w]])
        if k.lod == 0:
            with k.use("iron"):
                for u in posts:
                    s.slab(k, u - 0.035, u + 0.035, z0 + 0.25, head, 0.38, y=0.1, bottom=False, top=False)
            with k.use("metal"):
                s.slab(k, F, L - F, sill - 0.05, sill + 0.03, 0.12, y=0.0, ends=False)
                for t in (0.42, 0.5):
                    y, z = -0.3 + 2.0 * t, head + (z1 - 0.15 - head) * t
                    lv.quads(k, [[(F, y - 0.06, z + 0.03), (L - F, y - 0.06, z + 0.03), (L - F, y - 0.04, z + 0.11), (F, y - 0.04, z + 0.11)]])
            with k.use("lamp"):
                for u in posts:
                    for t in (0.02, 0.33, 0.82):
                        y, z = -0.3 + 2.0 * t - 0.07, head + (z1 - 0.15 - head) * t + 0.06
                        lv.quads(k, [[(u - 0.09, y, z), (u + 0.09, y, z), (u + 0.09, y + 0.02, z + 0.07), (u - 0.09, y + 0.02, z + 0.07)]])
        with k.use("granite"):
            for u in (1.7, 3.2, 12.25, 13.8):
                k.box(0.46, 0.46, z0 - FOOT, u, 1.1, FOOT, top=False)
        if k.lod < 2:
            with k.use("lamp"):
                for u in (4.5, 8.0, 11.5):
                    k.box(0.9, 0.3, 0.05, u, 2.6, z0 - 0.06, bottom=True, top=False)
            k.lamp(L / 2, 2.6, z0 - 0.4, 10)
    with k.along((back, 15.14), (back, east(back) + 1)) as L:                   # ground floor: glass behind a white grille
        with k.use("court"):
            lv.poly_face(k, sbox(0, 2.9, L, z0 + 0.02), 0)
            lv.poly_face(k, sbox(0, FOOT, L, 0.2), 0)
        pane(k, sbox(0, 0.2, L, 2.9), 0.05, "wide")
        if k.lod < 2:
            with k.use("grille"), k.nocollide():
                lv.poly_face(k, sbox(0.4, 0.1, L - 0.4, 2.55), -0.12)
    for (p, q), win, top in ((((29.6, 15.14), (29.75, 18.4)), (1.0, 1.7, 5.0, 7.7), 8.3), (((26.6, 34.0), (26.65, east(26.6))), (0.25, 2.95, 5.4, 7.6), 8.5)):   # the two links between the hall and the wings
        with k.along(p, q) as L:
            hole = sbox(win[0], win[2], min(win[1], L - 0.2), win[3])
            with k.use("court"):
                lv.poly_face(k, sbox(0, z0, L, top).difference(hole) if k.lod == 0 else sbox(0, z0, L, top), 0)
                if k.lod == 0:
                    lv.rim(k, hole, 0, 0.15)
            pane(k, hole, 0.15 if k.lod == 0 else -0.03, "band")
            with k.use("gravel"):
                k.flat([(0, 0), (L, 0), (L, 8), (0, 8)], top)
            with k.use("soffit"):
                k.flat([(0, 0), (L, 0), (L, 6), (0, 6)], z0, up=False)


def low_building(k):
    """North side: a low building closes the court, clad like the wings, with one long band of glass; white pillars and roller doors below."""
    a, b = (-39.95, 41.3), (-41.32, 15.1)
    with k.along(a, b) as L:
        band = sbox(1.0, 4.9, L - 1.4, 8.3)
        with k.use("stone"):
            lv.poly_face(k, sbox(0, HALL, L, 9.3).difference(band), 0)
            lv.rim(k, band, 0, 0.5)
        if k.lod == 0:
            with k.use("trim"):
                g8.relief(k, sbox(0.88, 4.78, L - 1.28, 8.42).difference(band), 0.12)
        pane(k, band, 0.5, "wide")
        with k.use("blocks"):
            lv.poly_face(k, sbox(0, FOOT, L, HALL), 0.9)
        if k.lod < 2:
            with k.use("roller"):
                for i in range(4):
                    s.slab(k, 6.6 + 3.3 * i, 9.6 + 3.3 * i, 0, 3.5, 0.06, y=0.9)
            with k.use("column"):
                for i in range(5):
                    k.lathe([(0.26, FOOT), (0.25, HALL)], 8 if k.lod == 0 else 5, 6.45 + 3.3 * i, 0.4, crease=60)
        with k.use("soffit"):
            k.flat([(0, 0), (L, 0), (L, 0.9), (0, 0.9)], HALL, up=False)
    with k.use("gravel"):
        k.flat([(-41.3, 15.1), (-27.5, 15.1), (-26.6, 37.0), (-39.9, 41.3)], 9.3)
    wall(k, (-27.5, 15.1), (-26.6, 37.0), [Row(s.spread(21.9, 6), 5.6, 1.85, 1.9, frame=0, sill=0)], z1=9.3)


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------

def penthouse(k, x0, x1, y0, y1, lean, glass_side, back):
    """Top storey behind the edge of the roof: band of windows, clad walls, a thin slab over it that hangs out far and has two rows of round holes at its end. lean: how much y falls from x0 to x1. back: up to here (y)
    the slab reaches, behind it the walls are higher."""
    yy = lambda x, y: y - lean * (x - x0) / (x1 - x0)
    z0, z1, z2 = TOP, 30.5, 31.9
    for (xa, ya), (xb, yb), side in (((x0, y0), (x1, y0), "front"), ((x1, y0), (x1, y1), "south"), ((x1, y1), (x0, y1), "back"), ((x0, y1), (x0, y0), "north")):
        with k.along((xa, yy(xa, ya)), (xb, yy(xb, yb))) as L:
            with k.use("strips"):
                lv.poly_face(k, sbox(0, z0, L, z2 if side == "back" else z1 + 0.1), 0)
                if side in ("south", "north"):
                    u = (back - y0) / (y1 - y0) * L
                    lv.poly_face(k, sbox(*((u, z1 + 0.1, L, z2) if side == "south" else (0, z1 + 0.1, L - u, z2))), 0)
            if side == glass_side:
                n = max(1, round(L / 2.0))
                for i in range(n):
                    u = L / n
                    pane(k, sbox(u * i + 0.12, z0 + 0.22, u * (i + 1) - 0.12, z1 - 0.1), -0.05, "band") if k.lod == 0 or i == 0 else None
                if k.lod:
                    pane(k, sbox(0.3, z0 + 0.22, L - 0.3, z1 - 0.1), -0.06, "band")
            elif side == "south":
                pane(k, sbox(0.8, z0 + 0.22, L * 0.42, z1 - 0.1), -0.05, "wide")
            elif side == "back" and k.lod == 0:                                   # pairs of small square holes
                for i in range(5):
                    for q in (0, 0.7):
                        pane(k, sbox(L * (0.2 + 0.15 * i) + q, 30.4, L * (0.2 + 0.15 * i) + q + 0.4, 30.85), -0.03, "small")
    with k.use("roof"):
        k.flat([(x0, yy(x0, back)), (x1, yy(x1, back)), (x1, yy(x1, y1)), (x0, yy(x0, y1))], z2)
    with k.use("strips"), k.along((x0, yy(x0, back)), (x1, yy(x1, back))) as L:
        lv.poly_face(k, sbox(0, z1, L, z2), 0)


def thin_roof(k, corners, holes):
    """The slab over a top storey. corners: front left, front right, back right, back left; the two at the back are round. holes: ends (0: left, 1: right) with two rows of six round holes."""
    a, b, c, d = (np.array(q, float) for q in corners)
    r, n = 1.5, 4 if k.lod == 0 else 1

    def round_(p, u, v):
        """Round corner at p between the directions u and v."""
        u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
        o = p + r * (u + v)
        return [o - r * (u * math.cos(t) + v * math.sin(t)) for t in np.linspace(0, math.pi / 2, n + 1)]
    ring = Polygon([a, b, *round_(c, d - c, b - c), *round_(d, a - d, c - d)])
    z0, z1 = 30.5, 31.02
    cut = []
    for end in holes if k.lod == 0 else ():
        p, q = (d, a) if end == 0 else (c, b)                              # from the round corner forward
        e, inward = (q - p) / np.linalg.norm(q - p), ((b - a) if end == 0 else (a - b)) / np.linalg.norm(b - a)
        cut += [Polygon([p + e * (1.9 + 0.82 * i) + inward * m + 0.25 * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)]) for i in range(6) for m in (0.6, 1.35)]
    body = ring
    for h in cut:
        body = body.difference(h)
    with k.use("trim"):
        k.prism(body, z0, z1, bottom=True)


def roofs(k):
    with k.use("roof"):
        k.flat([(-X, 0), (X, 0), WS[1], WN[0]], TOP)
        k.flat([EN[1], (-27.0, east(-27.0)), (-27.0, east(-27.0) + STEP), NORTH[0], SOUTH[1], (26.6, east(26.6) + STEP), (26.6, east(26.6)), ES[0], ES[1], EN[0]], TOP)
        k.flat(Polygon([NORTH[1], SOUTH[0], SOUTH[1], NORTH[0]]).buffer(-0.5, join_style="mitre").difference(sbox(-6.3, 14.6, 6.3, 34.9)), TOP - 0.02)
    penthouse(k, -39.5, 40.2, 1.3, 13.5, 0.0, "front", 7.5)
    thin_roof(k, [(-41.5, -0.95), (41.7, -0.95), (42.1, 9.5), (-41.1, 9.5)], (0, 1))
    penthouse(k, -36.0, 42.6, 42.1, 54.1, 4.7, "front", 47.0)
    thin_roof(k, [(27.5, 36.4), (43.6, 35.4), (44.1, 47.0), (28.0, 47.9)], (1,))
    # higher block in the middle, round the inner court
    (sx0, sy0), (sx1, sy1) = SOUTH
    (nx0, ny0), (nx1, ny1) = NORTH
    sx = lambda y: sx0 + (sx1 - sx0) * (y - sy0) / (sy1 - sy0)
    nx = lambda y: nx1 + (nx0 - nx1) * (y - ny1) / (ny0 - ny1)
    F, B = 6.0, 47.6
    out, court = [(nx(F), F), (sx(F), F), (sx(B), B), (nx(B), B)], [(-6.3, 14.6), (6.3, 14.6), (6.3, 34.9), (-6.3, 34.9)]
    for i, (a, b) in enumerate(zip(out, out[1:] + out[:1])):
        with k.along(a, b) as L:
            if i in (0, 2):
                with k.use("stone"):
                    lv.poly_face(k, sbox(0, TOP - 0.1, L, HIGH), 0)
            else:                                                            # towards the courts the wall of the cross wing stands in the same plane: here only its plastered top, and the parts beside the courts
                u, v = ((SOUTH[0][1] - F, SOUTH[1][1] - F) if i == 1 else (B - NORTH[0][1], B - NORTH[1][1]))
                with k.use("plaster"):
                    lv.poly_face(k, sbox(0, CLAD, L, HIGH), 0)
                with k.use("court"):
                    for p, q in ((0, u), (v, L)):
                        lv.poly_face(k, sbox(p, TOP - 0.1, q, CLAD), 0)
            if i == 0 and k.lod == 0:
                pane(k, sbox(12.0, 31.7, 13.3, 32.9), -0.03, "band")
    c = court[::-1]
    with k.use("stone"):
        for a, b in zip(c, c[1:] + c[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, 0, L, HIGH), 0)
                for r in regular(k, s.spread(L, 3 if L < 15 else 5), range(-2, 6)):
                    s.far_row(k, r, -0.05)
    with k.use("floor"):
        k.flat(court, 0.0)
    with k.use("pale"):
        edge = g8.inset(out, -0.12)
        k.prism(edge, HIGH - 0.05, HIGH + 0.15, bottom=True, top=False)
        k.flat(Polygon(edge).difference(Polygon(court)), HIGH + 0.15)
        if k.lod < 2:
            for x, y, w, d, h in ((-10, 10, 2.4, 1.6, 1.4), (11, 24, 1.5, 3.0, 1.2), (-12, 30, 1.2, 1.2, 1.8), (2, 41, 3.0, 1.6, 1.3)):
                k.box(w, d, h, x, y, HIGH)
    if k.lod == 0:
        aerials(k)


def aerials(k):
    """What stands on the roofs: dishes beside the step of the east wing, air pipes, masts with aerials."""
    with k.nocollide():
        for x, y, z, r in ((22.4, 39.6, 33.0, 0.62), (23.6, 39.3, 33.7, 0.42), (24.6, 39.5, 32.95, 0.55), (23.4, 39.1, 32.5, 0.38), (26.0, 39.2, 32.9, 0.48)):
            with k.use("metal"):
                with k.at(x, y, z, yaw=75, pitch=-22):
                    for flip in (False, True):                                  # shallow bowl, seen from both sides
                        ring = [(r * math.cos(t), -0.16 * r * 2, r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)]
                        lv.tris(k, [([(0, 0, 0), p, q] if flip else [(0, 0, 0), q, p]) for p, q in zip(ring[:-1], ring[1:])])
            with k.use("iron"):
                k.beam((x, y + 0.1, 32.0), (x, y + 0.1, z), 0.06)
        with k.use("metal"):
            k.lathe([(0.3, HIGH), (0.3, HIGH + 0.9), (0.46, HIGH + 1.0), (0.46, HIGH + 1.2), (0.0, HIGH + 1.35)], 8, 19.0, 33.0, crease=40)
            k.lathe([(0.3, HIGH), (0.3, HIGH + 1.0), (0.5, HIGH + 1.15), (0.3, HIGH + 1.45), (0.0, HIGH + 1.45)], 8, -3.0, 9.0, crease=40)
        with k.use("iron"):
            for x, y, z, h in ((36.0, 10.0, 31.9, 2.9), (30.5, 11.0, 31.9, 1.7), (24.0, 11.5, 31.9, 1.5)):
                k.beam((x, y, z), (x, y, z + h), 0.05)
                k.beam((x - 0.9, y, z + h - 0.15), (x + 0.9, y, z + h - 0.05), 0.04)
                for i in range(4):
                    k.beam((x - 0.7 + 0.45 * i, y - 0.35, z + h - 0.12), (x - 0.7 + 0.45 * i, y + 0.35, z + h - 0.12), 0.03)


def build(k):
    materials(k)
    quay_front(k)
    ends(k)
    street_front(k)
    courts(k)
    roofs(k)


if __name__ == "__main__":
    s.write("white_house", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11764"], info={"name": "Fehér Ház", "name_en": "White House", "year": 1947})
