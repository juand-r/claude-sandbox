"""Old Town Hall of Buda, Szentharomsag utca 2: built early in the 18th century on medieval houses, upper storey 1741-42, stairs 1771-72 (plaque at the house).
Two fronts meet at a corner with an oriel on brackets, below it Pallas Athene with her spear before a pointed niche; clock turret with an onion on the roof.

Measured: outline from the map (front to the square 21.3 m, front to Szentharomsag utca 63.9 m). Heights from photograph 02 of 2009 (camera solved with both fronts, 4 pixels off):
string course 2.7, upper windows 3.9 to 6.1, top of their gables 7.25, main cornice 8.3 to 8.85, ridge 15.2, cornices of the turret 17.9 and 20.6, onion 22.3, cross 27.5 m;
windows of the short front 3.1 m apart, 1.1 m wide. Colours, the orange roof and the door in the short front from photograph 03 of 2023, after the restoration.
Guessed: ground floor windows of the long front beyond the gate, the front to Uri utca, the sides to the courts.

z = 0 lies 168.26 m above the sea; the pavement is at -1.4 m at the square and at -0.4 m at Uri utca.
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
import shared_4 as s4  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import arched, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -522.0, 361.1, 49.4, 168.26
A, B, C, D = (-8.19, -34.99), (13.07, -34.98), (8.78, 28.81), (-16.57, 30.16)      # corners: neighbour at the square, oriel, Uri utca, neighbour there
FOOT = -3.2
BAND, SILL, HEAD, EAVES, TOP = 2.7, 3.9, 6.05, 8.3, 8.85
RIDGE = 15.2
P1, P2, P3 = (5.2, -27.2), (1.7, 21.2), (-16.9, 22.4)                               # ridge: above the oriel corner, at Uri utca, at the neighbour
PA = (-6.9, -27.9)                                                                  # ridge at the neighbour at the square
SHORT = [3.55 + 3.1 * i for i in range(5)]                                          # windows of the short front
LONG = [3.9, 7.0, 10.0, 13.0, 16.2, 19.6, 22.9, 26.1, 29.4, 32.8, 36.3, 39.9, 43.5, 47.0, 50.5, 54.0, 57.5, 61.0]
GATE = 19.6
TURRET = (-5.2, -26.6)


def materials(k):
    """State after the restoration of 2022: smooth clean plaster (a roughness below 0.7 keeps the streaks of old stone off it, see weathered() in models.js), white members, grey casements, new orange tiles."""
    k.material("wall", "#cdc3b5", rough=0.68, vary=0.03)
    k.material("trim", "#e3ded4", rough=0.67, vary=0.03)
    k.material("base", "#c2b8a8", rough=0.72, vary=0.1)
    k.material("tiles", "#b4633d", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#82472d", vary=0.2)
    k.material("ridge", "#cf9163", vary=0.1)
    k.material("slate", "#34393a", rough=0.6, metal=0.25, pattern="scales", size=(0.24, 0.24), color2="#23282a", vary=0.14)
    k.material("sheet", "#3f4645", rough=0.6, metal=0.4)
    k.material("glass", "#3c4144", rough=0.15, kind="window", pattern="panes", size=(0.55, 0.54), line=0.09, color2="#b9bcb8", lit=0.35)
    k.material("oriel", "#3c4040", rough=0.15, kind="window", pattern="panes", size=(0.43, 0.7), line=0.075, color2="#7c7a68", lit=0.6)
    k.material("grille", "#1f2122", rough=0.5, metal=0.5, pattern="lattice", size=(0.19, 0.25), line=0.03)
    k.material("door", "#2a2623", rough=0.5, pattern="planks", size=(0.3, 4.0), line=0.02, color2="#171412", vary=0.1)
    k.material("gate", "#4c3a2c", rough=0.6, pattern="planks", size=(0.3, 4.0), line=0.02, color2="#2c2119", vary=0.1)
    k.material("statue", "#dad4c7", rough=0.72, vary=0.06)
    k.material("shadow", "#a89f91", rough=0.69, vary=0.05)
    k.material("dial", "#dcdad2", rough=0.5)
    k.material("iron", "#2b2d2d", rough=0.5, metal=0.5)
    k.material("green", "#4a5a35", vary=0.3)


def upper(k, x, i):
    """Window of the upper storey under a gable, round and pointed ones by turns."""
    s8.frame(k, rect(x, SILL, 1.1, HEAD - SILL), 0.2, 0.11)
    s8.sill(k, x, SILL, 1.7, 0.2, 0.14)
    s8.block(k, x - 0.66, x + 0.66, HEAD + 0.18, HEAD + 0.42, 0.09)
    if k.lod == 0:
        for s in (-1, 1):                                                     # ears of the frame and consoles below the hood
            s8.block(k, x + s * 0.8 - 0.1, x + s * 0.8 + 0.1, HEAD - 0.12, HEAD + 0.2, 0.11)
            s8.block(k, x + s * 0.72 - 0.08, x + s * 0.72 + 0.08, HEAD + 0.2, HEAD + 0.43, 0.2)
    s8.hood(k, x, HEAD + 0.42, 1.85, "segment" if i % 2 == 0 else "triangle", 0.36, 0.14, 0.55)


def lower(k, x, w=1.15, z0=0.0, z1=1.75):
    """Barred window of the ground floor: stone frame with ears at top and bottom."""
    s8.frame(k, rect(x, z0, w, z1 - z0), 0.2, 0.07)
    if k.lod == 0:
        for s in (-1, 1):
            for z in (z0 - 0.02, z1 - 0.28):
                s8.block(k, x + s * (w / 2 + 0.16) - 0.2, x + s * (w / 2 + 0.16) + 0.2, z, z + 0.32, 0.09)
    s8.sill(k, x, z0, w + 0.6, 0.1, 0.16)


def side(k, a, b, up, low, doors, first=0):
    """A front: windows by their distance from a. doors: (place, width, height)."""
    with k.along(a, b) as L:
        ops = [rect(x, SILL, 1.1, HEAD - SILL) for x in up] + [(arched if w > 1.5 else rect)(x, FOOT + 1.7, w, h - FOOT - 1.7, "door") for x, w, h in doors]
        bars = [rect(x, 0.0, 1.15, 1.75) for x in low]
        with k.use("wall"):
            k.wall(L, 1, kb.pierced(k, ops, 0.26, "glass", 2, 4) + kb.pierced(k, bars, 0.26, "glass", 2, 3), 0.26, outline=shapely.box(0, FOOT, L, TOP), door="gate" if doors[0][1] > 1.5 else "door")
        with k.use("grille"):
            for o in bars if k.lod < 2 else ():                               # iron bars in front of the lower windows
                x0, z0, x1, z1 = o[0].bounds
                y = 0.05 if k.lod == 0 else -0.01
                k.mesh([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [x1 - x0, 0], [x1 - x0, z1 - z0], [0, z1 - z0]])
        with k.use("trim"):
            for i, x in enumerate(up):
                upper(k, x, i + first)
            for x in low:
                lower(k, x)
            for x, w, h in doors:
                if w > 1.5:
                    s8.frame(k, arched(x, FOOT + 1.7, w, h - FOOT - 1.7), 0.35, 0.14)
        with k.use("base"):
            s8.block(k, 0, L, FOOT, -0.55, 0.07)


def oriel(k):
    """Room on brackets across the corner, with a broken gable; above it the wall goes on up to the main cornice."""
    turn = 45 + math.degrees(math.atan2(C[1] - B[1], C[0] - B[0]) - math.pi / 2) / 2
    w, front, z0 = 1.16, -0.35, 2.85                                           # half width, plane of its front, underside
    with k.at(B[0] - 0.25, B[1], 0, yaw=turn):
        body = [(-w, front), (w, front), (w, 2.0), (-w, 2.0)]
        with k.use("trim"):
            k.prism(body, z0, 3.95, top=False, bottom=True)
            k.cornice([(-w, 2), (-w, front), (w, front), (w, 2)], 0.1, 0.16, 3.85, kind="string")
            k.cornice([(-w, 2), (-w, front), (w, front), (w, 2)], 0.12, 0.2, z0 - 0.05, kind="string")
            k.cornice([(-w, 2), (-w, front), (w, front), (w, 2)], 0.24, 0.3, 6.35)
        with k.use("wall"):
            k.prism([(-w, front + 0.08), (w, front + 0.08), (w, 2.0), (-w, 2.0)], 6.35, TOP, top=False)
        for a, b, holes in (((-w, 2.0), (-w, front), [(1.85, 0.6)]), ((-w, front), (w, front), [(0.6, 0.86), (1.72, 0.86)]), ((w, front), (w, 2.0), [(0.5, 0.6)])):
            with k.along(a, b) as L, k.use("trim"):
                k.wall(L, 2.45, kb.pierced(k, [rect(x, 3.98, q, 2.1) for x, q in holes], 0.18, "oriel", 2, 3), 0.18, 0, 3.9)
        with k.at(0, front, 0), k.use("trim"):
            if k.lod < 2:
                pr = [(0.0, -0.05), (0.14, -0.02), (0.2, 0.08), (0.34, 0.12), (0.36, 0.22), (0.0, 0.27)] if k.lod == 0 else [(0.0, -0.05), (0.34, 0.12), (0.0, 0.27)]
                for s in (-1, 1):                                             # the two halves of the broken gable
                    q = [(s * 1.5 * math.sin(t), 5.72 + 1.32 * math.cos(t)) for t in np.linspace(0.34, 1.05, 6 if k.lod == 0 else 3)]
                    s14.moulding(k, q if s > 0 else q[::-1], pr)
                s8.block(k, -0.38, 0.38, 6.65, 7.62, 0.1)
                kb.panel(k, -0.3, 0.3, 6.78, 7.5, 0.05, 0.14)
                for x in (-1.07, 0, 1.07):
                    s8.block(k, x - 0.09, x + 0.09, 3.98, 6.35, 0.07)
                if k.lod == 0:
                    kb.panel(k, -0.5, 0.5, 3.12, 3.72, 0.06, 0.05)            # parapet: a field between two carved faces
                    for x in (-0.86, 0.86):
                        kb.mask(k, x, 3.42, 0.24, -0.04)
        with k.use("trim"):                                                   # brackets with volutes, a mask in the middle
            for x in (-0.93, 0.93):
                with k.at(x, 0.62, 0):
                    s8.strip(k, 0.4, 0, 1.55, 1.3, 0.95, ((0, 0), (0.24, 0.0), (0.34, 0.14), (0.34, 0.3), (0.52, 0.42), (0.86, 0.5), (1.0, 0.68), (0.98, 1)))
                    if k.lod == 0:
                        for z, y, q in ((1.72, -0.3, 0.13), (2.5, -0.82, 0.2)):       # rolls at both ends of the bracket
                            k.beam((-0.24, y, z), (0.24, y, z), q * 1.7, q * 1.7)
                        kb.palmette(k, 0, 1.95, 0.4, 0.16, 3, -0.36, 90)
            if k.lod == 0:
                kb.mask(k, 0, 2.58, 0.27, front + 0.25)
            kb.eaves(k, [(-w, 1.6), (-w, front + 0.05), (w, front + 0.05), (w, 1.6)], 0.45, TOP - EAVES, EAVES)
        with k.use("tiles"):                                                  # its own small slopes in front of the big roof
            y = front - 0.42
            q = w + 0.45
            k.face([(-q, y, TOP), (q, y, TOP), (0, 5.2, 12.3)])
            k.face([(-q, 1.9, TOP), (-q, y, TOP), (0, 5.2, 12.3)]); k.face([(q, y, TOP), (q, 1.9, TOP), (0, 5.2, 12.3)])
        with k.use("shadow"):                                                 # pointed niche in the cut-off corner
            if k.lod < 2:
                with k.at(0, 0.55, 0):
                    s8.relief(k, Polygon(s4.lancet(0, -1.0, 1.15, 2.9, 1.0, 4)), 0.02)
        if k.lod < 2:
            with k.use("trim"):
                k.box(0.95, 0.95, 0.5, 0, -0.05, -1.75); k.box(0.72, 0.72, 0.75, 0, -0.05, -1.25); k.box(0.86, 0.86, 0.12, 0, -0.05, -0.5, bottom=True)
            with k.use("statue"), k.nocollide():                              # Pallas Athene: helmet with crest, shield at her side, cloak
                kb.figure(k, 1.62, 0, -0.05, -0.38, 0, "robe", [*kb.CLOAK, (0, 0.03, 1.76, 0.13, 0.16, 0.12), (0, 0.06, 1.93, 0.035, 0.2, 0.09), (-0.4, -0.16, 0.62, 0.3, 0.06, 0.4, 0, 8), ("cap", 0.24, 0, 1.4, 0.42, -0.1, 1.5, 0.06, 0.05)], tris=760)
            if k.lod == 0:
                with k.use("iron"):
                    k.beam((0.5, -0.25, -0.38), (0.34, -0.12, 1.75), 0.04, 0.04)
                    k.pyramid([(0.3, -0.16), (0.38, -0.16), (0.38, -0.08), (0.3, -0.08)], 0.2, 1.75)
    # the corner below the oriel is cut off
    with k.use("wall"):
        d = 0.92
        u = np.array(B) - np.array([d, 0]); w2 = np.array(B) + d * (np.array(C) - np.array(B)) / math.dist(B, C)
        k.face([(*u, FOOT), (*w2, FOOT), (*w2, z0), (*u, z0)])


def turret(k):
    x, y = TURRET
    s = 0.95
    sq = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
    with k.at(x, y, 0):
        with k.use("slate"):
            k.prism(sq(s), 11.5, 20.74, top=False)
        with k.use("sheet"):
            for z, o in ((17.7, 0.18), (19.75, 0.16), (20.45, 0.27)):
                if k.lod < 2:
                    k.sweep([(0, 0), (o, 0.12), (o, 0.2), (0, 0.32)], sq(s), closed=True, z=z)
            k.flat(sq(s), 20.74)
            k.lathe([(0.6, 20.7), (0.72, 20.95), (1.08, 21.4), (1.18, 22.0), (1.02, 22.6), (0.6, 23.05), (0.32, 23.4), (0.17, 24.6), (0.1, 25.3), (0.24, 25.55), (0.08, 25.8)] if k.lod == 0 else [(0.65, 20.7), (1.16, 21.9), (0.55, 23.1), (0.0, 25.8)], 12 if k.lod == 0 else 6, crease=40)
        for i in range(4) if k.lod < 2 else ():
            with k.at(yaw=90 * i):
                with k.at(0, -s - 0.03, 0):
                    s14.clock(k, 0, 18.85, 0.55, 0.0, "dial", "iron", hour=10.25)
        with k.use("iron"):
            if k.lod < 2:
                k.box(0.07, 0.07, 1.7, 0, 0, 25.8)
                for z, w in ((26.6, 0.62), (27.0, 0.4)):
                    k.box(w, 0.07, 0.07, 0, 0, z, bottom=True)


def roof(k):
    o = 0.5                                                                   # to the edge of the main cornice
    z = TOP
    ring = s8.inset([A, B, C, D], -o)                                         # eaves
    a, b, c, d = [tuple(q) for q in np.asarray(ring)]
    a, d = (A[0], a[1]), (D[0], d[1])
    court = [(-5.5, -20.4), (-1.6, -20.4), (-3.4, 14.4), (-16.9, 15.0)]       # eaves on the side of the courts
    with k.use("tiles"):
        k.face([(*a, z), (*b, z), (*P1, RIDGE), (*PA, RIDGE)])
        k.face([(*b, z), (*c, z), (*P2, RIDGE), (*P1, RIDGE)])
        k.face([(*c, z), (*d, z), (*P3, RIDGE - 0.6), (*P2, RIDGE)])
        k.face([(*court[1], z), (*court[0], z), (*PA, RIDGE), (*P1, RIDGE)])
        k.face([(*court[2], z), (*court[1], z), (*P1, RIDGE), (*P2, RIDGE)])
        k.face([(*court[3], z), (*court[2], z), (*P2, RIDGE), (*P3, RIDGE - 0.6)])
        k.face([(-9.6, -3.6, z), (-1.0, -3.6, z), (3.6, 0.2, 13.0), (-9.6, 0.2, 12.2)])       # cross wing
        k.face([(-1.0, 4.0, z), (-9.6, 4.0, z), (-9.6, 0.2, 12.2), (3.6, 0.2, 13.0)])
    with k.use("ridge"):
        if k.lod == 0:
            for p, q in ((PA, P1), (P1, P2), (P2, P3)):
                k.tube([(*p, RIDGE + 0.03 - (0.6 if p is P3 else 0)), (*q, RIDGE + 0.03 - (0.6 if q is P3 else 0))], 0.13, 5, caps=False)
            k.tube([tuple(np.array([*b, z]) * 0.45 + np.array([*P1, RIDGE + 0.05]) * 0.55), (*P1, RIDGE + 0.03)], 0.13, 5, caps=False); k.tube([(*c, z + 0.1), (*P2, RIDGE + 0.03)], 0.13, 5, caps=False)
    with k.use("wall"):                                                       # gable ends at the neighbours, walls to the courts
        k.face([(-5.5, -20.8, z), (A[0], A[1] - o, z), (*PA, RIDGE)])
        k.face([(D[0] - 0.4, D[1] + o, z), (-16.9, 15.0, z), (*P3, RIDGE - 0.6)])
        yard = [(A[0], A[1]), (-5.51, -20.82), (-1.3, -20.79), (-1.36, -5.05), (-1.0, -3.2), (-9.6, -3.2), (-9.6, 3.6), (-3.0, 3.6), (-3.8, 14.8), (-16.9, 15.4), (D[0], D[1])]
        for p, q in zip(yard[:-1], yard[1:]):
            with k.along(q, p) as L:
                k.face([[0, 0, FOOT], [L, 0, FOOT], [L, 0, TOP], [0, 0, TOP]])
        k.face([(-9.6, 4.0, z), (-9.6, -3.6, z), (-9.6, 0.2, 12.2)])
    with k.use("base"):
        k.flat([(-16.9, 3.6), (-3.0, 3.6), (-3.8, 14.8), (-16.9, 15.4)], 0.1)
    if k.lod == 0:
        for p, q in ((A, B), (B, C), (C, D)):
            with k.along(p, q) as L:
                with k.use("sheet"):                                          # gutter
                    k.sweep([(0.46, 0.0), (0.58, 0.0), (0.61, 0.1), (0.5, 0.1)], [(0.4, 0), (L - 0.9, 0)], z=TOP - 0.04)
                with k.use("ridge"):                                          # snow guards
                    for i in range(int((L - 2) / 0.8)):
                        u = 1.0 + 0.8 * i
                        k.face([(u - 0.07, 0.25, z + 0.62), (u + 0.07, 0.25, z + 0.62), (u, 0.3, z + 0.84)])
    if k.lod < 2:
        with k.use("sheet"):
            for p in (P1, P2):                                                # points of sheet metal on the ends of the ridge
                k.lathe([(0.1, 0), (0.1, 0.5), (0.3, 0.85), (0.26, 1.15), (0.07, 1.4), (0.03, 2.2), (0, 2.4)], 6, *p, RIDGE, crease=50)
        with k.use("wall"):
            k.box(1.5, 0.8, 2.6, 0.4, -24.6, 13.2); k.box(0.8, 1.3, 2.4, 1.0, 6.0, 13.8)
        with k.use("sheet"):                                                  # small roof windows like half-closed eyes
            for p, q, s, t in (((A, B, 5.5, 0.35)), ((A, B, 13.0, 0.35)), ((B, C, 12.0, 0.3)), ((B, C, 25.0, 0.3)), ((B, C, 38.0, 0.3)), ((B, C, 50.0, 0.3))):
                with k.along(p, q):
                    y = -o + (7.8 + o) * t
                    zz = z + (RIDGE - z) * t
                    with k.at(s, y, zz):
                        arch = [(0.72 * math.cos(t), 0.5 * math.sin(t) - 0.12) for t in np.linspace(0, math.pi, 7 if k.lod == 0 else 5)]
                        with k.use("iron"):
                            k.face([(u, -0.42, w) for u, w in arch])
                        with k.use("sheet"):
                            for (u0, w0), (u1, w1) in zip(arch[:-1], arch[1:]):
                                k.face([(u0 * 1.12, -0.5, w0 * 1.12), (u0, 0.95, w0), (u1, 0.95, w1), (u1 * 1.12, -0.5, w1 * 1.12)][::-1])


def build(k):
    materials(k)
    side(k, A, B, SHORT, SHORT[1:], [(2.95, 1.35, 1.75)])
    side(k, B, C, LONG, [x for x in LONG if x != GATE and x != LONG[0]][::2] + [47.0], [(GATE, 2.3, 1.9)], first=0)
    side(k, C, D, [3.4 + 3.6 * i for i in range(6)], [3.4 + 3.6 * i for i in (0, 1, 2, 4, 5)], [(14.2, 2.2, 1.9)])
    if k.lod == 0:
        for p, q, s in ((A, B, 0.3), (B, C, 5.1), (B, C, 30.8)):              # rain pipes
            with k.along(p, q), k.use("iron"):
                k.box(0.13, 0.13, TOP - FOOT - 0.6, s, -0.12, FOOT)
    with k.use("trim"):
        k.cornice([A, B, C, D], 0.09, 0.16, BAND, kind="string")
        kb.eaves(k, [A, B, C, D], 0.5, TOP - EAVES, EAVES)
    if k.lod == 0:                                                            # pot with a small tree beside the door
        with k.along(A, B):
            with k.use("iron"):
                k.box(0.75, 0.5, 0.45, 4.5, -0.75, -1.4)
                k.cylinder(0.03, 1.0, 4.5, -0.75, -0.95, 5, top=False)
            with k.use("green"):
                k.sphere(0.42, 4.5, -0.75, 0.3, 8)
    oriel(k)
    turret(k)
    roof(k)
    k.lamp(14.4, -36.6, 2.4, 10)
    with k.along(B, C):
        k.lamp(GATE, -0.8, 2.6, 12)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(860, 620), views=[
            ((24.8, -52.6, 0.42), (15, -38, 4.4), 52), ((21, -44.5, 0.3), (12.5, -34.5, 4), 50), ((-2, -75, 1), (3, -30, 7), 40),
            ((24, 48, 2), (4, 10, 6), 60), ((-45, 40, 40), (0, 0, 5), 50), ((40, -60, 40), (0, -5, 5), 50)])
    else:
        s8.export("old_town_hall", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r4511791"], rays=(56, 32, 24),
                  info={"name": "Régi budai városháza (Old Town Hall of Buda)", "year": "1742"})
