"""Keleti palyaudvar, the eastern railway station (Gyula Rochlitz and Janos Feketehazy, 1881 to 1884). The iron hall can be entered through the gate of the front and from the tracks.

Origin: middle of the outline on the map. x to the right for somebody who stands on Baross ter, y towards the tracks, z = 0 is the pavement before the front.
Dimensions
  outline       OpenStreetMap r9906133 and its parts: front block x -19.1 to 27.1, y -92.7 to -88.5; hall 46.3 x 181 m; six pavilions, four lower wings. The axis is x = 4.0
  heights       a camera fitted to photograph 01 (seen from the right at about 40 degrees, error 4 to 20 pixels), stretched by 2 percent so that the top of the group of statues is at 43 m,
                the height that Wikipedia gives for the front: main cornice 32.4 (OpenStreetMap: 31.4), attic 35.8, lintel of the portico 6.6, balcony 8.4, iron beam 14.8,
                centre of the arch 17.4, radius 9.3, crown of the glass 26.7, cornice of the pavilions 17.0, their roofs 21.4. The 41.5 m of the reference for the corner blocks
                come from the same photograph without a correction for its slanting view and are too much.
  hall          42 m wide inside (Wikipedia); OpenStreetMap: ridge 31 m. The curve of the roof is a circle, measured on photograph 11: rise 15.7 m on 46.3 m
  back          two arches of iron with a glazed bay between them, photograph 07
Guessed: the lower wings (two storeys, 12.4 m), the middle pavilions (like those of the front), the number of the arches inside, the glass strips of the roof.
Floor, platforms, track beds and rails inside are part of the model (cut=), at the height of the platforms and tracks of the ground data at the back.

    python landmarks/keleti_station.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched
from kit import kit as kit_module
from kit.kit import preview
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.shared_g11 import brighten_indoors

s8.CLEAR.add("panes")

E, N, FRONT = 3295.55, 286.23, 270.2
AX = 4.0                                        # axis of the front and of the hall; everything below is drawn in a frame moved there
HALF = 23.1                                     # half width of the hall
Y0, Y1, Y2 = -92.6, -88.5, 92.4                 # front, back of the front block, end of the hall
WALLY = -91.9                                   # face of the middle part
WIN = -89.5                                     # plane of the iron window
SPRING, RAD = 17.4, 9.3                         # centre and radius of the big arch
PORT, LINT, BALC, BEAM = 1.1, 6.6, 8.4, 14.8
CAP, CORN, ATTIC = 29.3, 32.4, 35.8
EAVE, RISE = 16.5, 15.7                         # springing and rise of the roof
R = (HALF ** 2 + RISE ** 2) / (2 * RISE)
ZC = EAVE + RISE - R
FRAMES = 18
BAY = (Y2 - Y1) / FRAMES
TRACKS = [t - AX for t in (-4.5, 0.6, 12.6, 17.2)]
BEDS = [(-6.2 - AX, 1.9 - AX), (10.6 - AX, 18.4 - AX)]
BUFFER = -57.0


def roof(x):
    return ZC + math.sqrt(R * R - x * x)


def floor(y):
    """From the portico up to the platforms, which are level with those outside at the back."""
    return float(np.interp(y, [WIN, -64.0, Y2], [PORT, 2.46, 2.55]))


def materials(k):
    k.material("rustic", "#bdb6a6", pattern="rustic", size=(1.5, 0.62), color2="#7d7769", vary=0.1, line=0.05)
    k.material("banded", "#c6c0b1", pattern="ashlar", size=(2.6, 0.55), color2="#85806f", vary=0.07, line=0.035)
    k.material("stone", "#cbc5b7", pattern="ashlar", size=(1.9, 0.8), color2="#a8a292", vary=0.08, line=0.01)
    k.material("trim", "#d0cabc", rough=0.9, vary=0.1)
    k.material("shade", "#a59f91", rough=0.95, vary=0.12)
    k.material("statue", "#c9c3b4", rough=0.9, vary=0.12)
    k.material("plinth", "#9d978a", pattern="ashlar", size=(1.2, 0.5), color2="#7a7468", vary=0.09)
    k.material("yellow", "#bba06c", pattern="rustic", size=(1.35, 0.46), color2="#8f7443", vary=0.1, line=0.03)
    k.material("plaster", "#c6a76c", rough=0.92, vary=0.12)
    k.material("cream", "#cbbd97", rough=0.9, vary=0.09)
    k.material("glass", "#262c30", rough=0.1, kind="window", pattern="panes", size=(0.62, 1.05), color2="#6f7468", line=0.08, lit=0.4)
    k.material("door", "#54402e", rough=0.6, pattern="panes", size=(0.6, 1.1), color2="#3a2a1c", line=0.06, vary=0.05)
    k.material("iron", "#77766a", rough=0.6, vary=0.06)
    k.material("lace", "#77766a", rough=0.6, pattern="lattice", size=(0.4, 0.4), line=0.12)
    k.material("girder", "#5f6158", rough=0.6, pattern="lattice", size=(0.8, 0.8), line=0.16)
    k.material("grid", "#85857a", rough=0.5, pattern="lattice", size=(0.95, 1.5), line=0.07)
    k.material("panes", "#2b3235", rough=0.08, kind="window", pattern="panes", size=(0.95, 1.5), color2="#6d6d61", line=0.07, lit=0.0)
    k.material("sky", "#9a9b92", rough=0.4, pattern="lattice", size=(0.7, 2.2), line=0.06)
    k.material("zinc", "#6f7473", rough=0.55, metal=0.2, pattern="seams", size=(0.62, 2.4), vary=0.08, line=0.03)
    k.material("slate", "#54524f", rough=0.7, pattern="seams", size=(0.55, 1.8), color2="#403e3b", vary=0.11, line=0.03)
    k.material("lead", "#8b8f8e", rough=0.55, metal=0.2, vary=0.08)
    k.material("wood", "#6d5a44", rough=0.85, pattern="planks", size=(3.0, 0.22), color2="#41331f", vary=0.12, line=0.02)
    k.material("floor", "#75726d", rough=0.8, pattern="paving", size=(0.6, 0.6), color2="#5c5954", vary=0.08, line=0.01)
    k.material("asphalt", "#5d5c5a", rough=0.95, vary=0.1)
    k.material("edge", "#a9a59b", rough=0.85, pattern="paving", size=(1.0, 0.5), color2="#86827a", vary=0.06)
    k.material("tactile", "#c98b3a", rough=0.9, vary=0.08)
    k.material("ballast", "#7a7166", rough=1.0, vary=0.18)
    k.material("sleeper", "#7a7166", rough=1.0, pattern="bands", size=(0.38, 0.25), color2="#5b5148", vary=0.12)
    k.material("steel", "#8d8a86", rough=0.35, metal=0.8, vary=0.05)
    k.material("step", "#b3ada0", rough=0.85, pattern="paving", size=(1.6, 0.4), color2="#8f897c", vary=0.09)
    k.material("clock", "#ece9dd", kind="light", lit=0.25)
    k.material("black", "#22211f", rough=0.6, vary=0.03)
    k.material("blue", "#24508f", rough=0.5, vary=0.03)
    k.material("board", "#d9a93a", kind="light", lit=0.3)
    k.material("red", "#a5332c", rough=0.6, vary=0.05)
    k.material("green", "#5d7a3c", rough=0.95, vary=0.2)
    k.material("lantern", "#ffe9c4", kind="light", lit=1.0)
    k.material("lace2", "#cbbd97", rough=0.9, pattern="lattice", size=(0.3, 1.2), line=0.13)


# ---- the front ---------------------------------------------------------------------------------------------------------------------------

def tower(k):
    """The right corner block; the left one is its mirror image."""
    lo, mid, up = (14.3, 23.1), (14.55, 22.85), (14.95, 22.5)
    yl, ym, yu = Y0, Y0 + 0.25, Y0 + 0.55
    c = (up[0] + up[1]) / 2
    with k.use("plinth"):
        k.prism(g12.rect_ring(lo[0] - 0.25, lo[1] + 0.25, yl - 0.25, Y1), -1.5, 1.1)
    with k.use("rustic"):
        g12.shell(k, *lo, yl, Y1, 1.1, 7.9, front=[arched(c - lo[0] + 0.1, 1.5, 1.75, 4.5, n=8)], depth=0.5, skip="b")
    with k.use("banded"):
        g12.shell(k, *mid, ym, Y1, 8.6, 15.6, skip="b")
    with k.use("trim"):
        for z, (a, b), y, o, h in ((7.9, lo, yl, 0.4, 0.75), (15.5, mid, ym, 0.4, 0.9)):
            k.cornice([(a, Y1), (a, y), (b, y), (b, Y1)], o, h, z, kind="simple")
        k.prism(g12.rect_ring(up[0] - 0.15, up[1] + 0.15, yu - 0.72, Y1), 16.3, 17.2)
        k.face([[mid[1] - 0.4, Y1 + 0.05, 7.5], [lo[1] + 0.2, Y1 + 0.05, 7.5], [lo[1] + 0.2, Y1 + 0.05, 17.2], [mid[1] - 0.4, Y1 + 0.05, 17.2]])
        # tablet with the year
        with k.at(c, ym, 0):
            s8.block(k, -1.25, 1.25, 10.7, 12.5, 0.14)
            s8.hood(k, 0, 12.6, 3.0, "segment", 0.3, 0.2, 0.45)
            if k.lod == 0:
                s8.relief(k, [(-0.9, 10.7), (-0.5, 10.25), (0, 10.05), (0.5, 10.25), (0.9, 10.7)], 0.16)
                with k.at(0, -0.14, 0), k.use("black"):
                    g12.word(k, "1884", 0.7, 0, 11.25, 0.04, wide=1.0)
    with k.use("stone"):
        ops = [arched(c - up[0], 20.2, 2.75, 6.7, "open", 8)]
        g12.shell(k, *up, yu, Y1, 17.2, CAP, front=ops, depth=0.05, skip="b")
    with k.at(c, yu + 0.02, 0), k.use("shade"):
        s8.niche(k, 0, 20.2, 2.75, 6.7)
    with k.use("trim"), k.at(c, yu, 0):
        for s in (-1, 1):
            s8.block(k, min(s * 1.42, s * 1.95), max(s * 1.42, s * 1.95), 20.0, 25.0, 0.2)
            s8.block(k, min(s * 1.36, s * 2.05), max(s * 1.36, s * 2.05), 25.0, 25.4, 0.32)
        g12.arc_sweep(k, [(2.0, 0), (2.0, -0.22), (1.42, -0.22), (1.37, 0)], 25.52, n=12)
        s8.block(k, -0.3, 0.3, 26.9, 27.9, 0.4)
        s8.block(k, -2.1, 2.1, 19.6, 20.0, 0.3)
    with k.use("statue"):
        with k.at(c, yu + 0.55, 0):
            k.box(1.3, 1.1, 1.9, z=20.2); k.box(1.5, 1.25, 0.25, z=22.0, bottom=True)
            if k.lod < 2:
                k.statue(3.0, "standing", 0, 0, 22.25, res=0.05, tris=620)
    with k.use("trim"):
        for x in (up[0] + 1.0, up[1] - 1.0):
            s8.column(k, CAP - 17.2, 0.56, x, yu + 0.05, 17.2, cap=1.55, n=12)
        ent(k, [(up[0], WALLY), (up[0], yu - 0.3), (up[1] + 0.05, yu - 0.3), (up[1] + 0.05, Y1)])
        k.flat(g12.rect_ring(up[0], up[1] + 0.05, yu - 0.3, yu + 0.05), CAP, up=False)
        attic(k, up)
    with k.use("lead"):
        k.flat(g12.rect_ring(up[0] + 0.1, up[1] - 0.1, yu, Y1), ATTIC - 0.05)
    with k.use("iron"):
        if k.lod < 2:
            k.lathe([(0.28, 0), (0.1, 0.9), (0.06, 6.0), (0.0, 6.1)], 6, c, (yu + Y1) / 2, ATTIC)


def ent(k, path):
    """Architrave, frieze and main cornice with consoles."""
    body = [(0, CAP), (0.05, CAP), (0.12, CAP + 0.55), (0.2, CAP + 0.6), (0.05, CAP + 0.72), (0.05, CAP + 1.6)]
    if k.lod == 2:
        k.sweep([(0, CAP), (0.05, CORN - 0.9), (1.15, CORN - 0.5), (1.15, CORN - 0.1), (0, CORN)], path)
        return
    k.sweep([(-0.05, CAP - 0.02), *body[1:], (0.3, CAP + 1.75), (0.3, CAP + 2.05), (1.1, CAP + 2.1), (1.12, CAP + 2.5), (1.3, CAP + 2.8), (1.3, CORN), (-0.05, CORN + 0.12)], path)
    if k.lod == 0:
        s8.modillions(k, _off(path, 0.3), step=0.85, w=0.3, d=0.72, h=0.32, z=CAP + 1.78)
        s8.dentils(k, _off(path, 0.05), step=0.55, w=0.26, d=0.16, h=0.2, z=CAP + 1.4)


def _off(path, d):
    """The path moved to its right by d with mitred corners."""
    p = np.asarray(path, float)
    out = []
    for i in range(len(p)):
        a = p[i] - p[i - 1] if i else p[1] - p[0]
        b = p[i + 1] - p[i] if i + 1 < len(p) else a
        n = [np.array([q[1], -q[0]]) / np.hypot(*q) for q in (a, b)]
        out.append(p[i] + (n[0] + n[1]) / (1 + n[0] @ n[1]) * d)
    return [tuple(q) for q in out]


def attic(k, up):
    """Low storey with garlands above the main cornice of a corner block."""
    a, b, y = up[0] + 0.1, up[1] - 0.1, Y0 + 0.7
    ring = g12.rect_ring(a, b, y, Y1)
    k.prism(ring, CORN - 0.1, ATTIC, top=False)
    k.cornice(ring, 0.3, 0.5, ATTIC - 0.45, closed=True, kind="simple")
    if k.lod < 2:
        for x in (a + 0.6, b - 0.6):
            k.box(1.5, 0.5, ATTIC - CORN - 0.35, x, y - 0.1, CORN)
    if k.lod == 0:
        with k.at((a + b) / 2, y, CORN + 1.75):
            pts = [(-1.9, 0.35), (-1.6, -0.05), (-1.1, -0.3), (-0.6, -0.05), (-0.35, 0.2), (0, -0.5), (0.35, 0.2), (0.6, -0.05), (1.1, -0.3), (1.6, -0.05), (1.9, 0.35)]
            s8.relief(k, Polygon([*[(x, z - 0.32) for x, z in pts], *[(x, z + 0.18) for x, z in pts[::-1]]]).buffer(0), 0.16)


def middle(k):
    """Pier, great arch, frieze with the name, balustrade and the block that carries the statues."""
    with k.use("banded"):
        for _ in k.mirrored("x"):
            k.prism(g12.rect_ring(RAD + 0.1, 14.6, WALLY, WIN + 0.6), -1.5, SPRING - 1.3, top=False)
    with k.use("trim"):
        for _ in k.mirrored("x"):
            for z, o, h in ((7.9, 0.35, 0.7), (SPRING - 1.35, 0.42, 0.95)):
                k.sweep([(-0.02, 0), (o * 0.4, h * 0.3), (o, h * 0.55), (o, h), (-0.02, h * 1.05)], [(RAD + 0.1, WIN + 0.4), (RAD + 0.1, WALLY), (14.6, WALLY)], z=z)
            k.prism(g12.rect_ring(RAD + 0.05, 14.5, WALLY, WIN + 0.6), SPRING - 0.42, SPRING)
    out = RAD + 1.2
    if k.lod < 2:
        hole = Polygon([(out * math.cos(a), SPRING + out * math.sin(a)) for a in np.linspace(0, math.pi, k.seg(36, 10) + 1)])
        wall = shapely.box(-14.95, SPRING, 14.95, CAP + 0.05).difference(hole)
        with k.use("stone"), k.at(0, WALLY, 0):
            for p in shapely.get_parts(wall):
                v, f = s8._earcut(shapely.geometry.polygon.orient(p))
                k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)
        with k.use("trim"), k.at(0, WALLY, 0):
            g12.arc_sweep(k, [(out + 1.15, 0.0), (out + 1.15, -0.34), (out + 0.85, -0.42), (out + 0.8, -0.2)], SPRING, n=40)
            g12.arc_sweep(k, [(out + 0.22, -0.2), (out + 0.16, -0.36), (out, -0.3), (out, 0.1), (RAD + 0.25, 1.7), (RAD + 0.25, 1.9), (RAD, 2.0), (RAD, WIN - WALLY)], SPRING, n=40)
            for _ in k.mirrored("x"):                               # sunk triangle with a wreath in the corner
                if k.lod == 0:
                    with k.at(12.0, 0, 27.0):
                        g12.arc_sweep(k, [(0.95, 0), (0.95, -0.2), (0.55, -0.2), (0.5, 0)], 0, 0, 360, 14)
                        s8.relief(k, [(-0.25, -2.6), (0.35, -1.9), (0.5, -1.0), (-0.4, -1.0), (-0.5, -1.7)], 0.12); s8.relief(k, [(-2.6, 0.6), (-1.0, 0.2), (-1.0, 0.75), (-1.9, 1.0)], 0.12)
                        s8.block(k, 1.3, 1.45, -5.2, 1.5, 0.08); s8.block(k, -4.6, 1.3, 1.35, 1.5, 0.08)
        with k.use("shade"), k.at(0, WALLY, 0):                     # band of leaves in the archivolt
            g12.arc_sweep(k, [(out + 0.8, -0.2), (out + 0.51, -0.26), (out + 0.22, -0.2)], SPRING, n=40)
            if k.lod == 0:
                with k.use("trim"), k.nocollide():
                    for i in range(46):
                        a = math.pi * (i + 0.5) / 46
                        with k.at((out + 0.5) * math.cos(a), -0.23, SPRING + (out + 0.5) * math.sin(a), roll=math.degrees(a) - 90):
                            k.mesh([[-0.3, 0, -0.16], [0.3, 0, -0.16], [0.3, 0, 0.16], [-0.3, 0, 0.16], [0, -0.17, 0]], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        with k.use("trim"), k.at(0, WALLY, 0):                      # keystone
            s8.relief(k, [(-0.75, SPRING + RAD + 0.6), (0.75, SPRING + RAD + 0.6), (0.9, SPRING + RAD + 2.0), (-0.9, SPRING + RAD + 2.0)], 0.62)
            s8.block(k, -1.1, 1.1, SPRING + RAD + 2.0, SPRING + RAD + 2.25, 0.75)
            if k.lod == 0:
                with k.nocollide():
                    for i in range(1, 22):                          # rosettes in the soffit
                        a = math.pi * i / 22
                        r = RAD + 0.72
                        with k.at(r * math.cos(a), 0.9, SPRING + r * math.sin(a), roll=math.degrees(a) + 90):
                            k.box(0.55, 0.55, 0.14, 0, 0, 0.0)
    else:
        with k.use("stone"), k.at(0, WALLY, 0):
            hole = Polygon([(RAD * math.cos(a), SPRING + RAD * math.sin(a)) for a in np.linspace(0, math.pi, 9)])
            for p in shapely.get_parts(shapely.box(-14.95, SPRING, 14.95, CAP).difference(hole)):
                k.plate(p, 0.1)
        g12.arc_sweep(k, [(RAD, 0), (RAD, WIN - WALLY)], SPRING, n=24)
    with k.use("trim"):
        ent(k, [(-14.95, WALLY), (14.95, WALLY)])
    with k.use("black"), k.at(0, WALLY - 0.06, 0):
        g12.word(k, "KELETI PÁLYAUDVAR", 0.8, 0, CAP + 0.62 - 0.05, 0.1, wide=1.25, gap=0.26)
    with k.use("trim"):
        y = WALLY + 0.1
        k.prism(g12.rect_ring(-6.4, 6.4, y, Y1 + 0.1), CORN - 0.1, ATTIC - 0.4, top=False)
        k.cornice(g12.rect_ring(-6.4, 6.4, y, Y1 + 0.1), 0.3, 0.5, ATTIC - 0.5, closed=True, kind="simple")
        k.flat(g12.rect_ring(-6.4, 6.4, y, Y1 + 0.1), ATTIC)
        k.box(9.0, 2.6, 0.45, 0, (y + Y1) / 2, ATTIC)
        for _ in k.mirrored("x"):
            s8.balusters(k, [(6.6, y + 0.35), (14.9, y + 0.35)], 1.9, CORN, step=0.62, post=4.15, w=0.42, r=0.17, n=5, grade="far")
    with k.use("lead"):
        k.flat(g12.rect_ring(-14.95, 14.95, WALLY, Y1), CORN + 0.03)
    with k.use("stone"):                                            # back of the front block above the roof of the hall
        for a, b, z in ((-22.5, -15.05, ATTIC), (-14.95, -6.4, CORN), (-6.4, 6.4, ATTIC - 0.4), (6.4, 14.95, CORN), (15.05, 22.5, ATTIC)):
            k.face([[b, Y1, 15.5], [a, Y1, 15.5], [a, Y1, z], [b, Y1, z]])


def statues(k):
    """The group on the front: a winged figure with a raised arm between two seated ones with a sea horse and a dragon (after Gyula Bezeredy), 7 m high."""
    z, y = ATTIC + 0.4, (WALLY + Y1) / 2
    with k.use("statue"), k.nocollide():
        if k.lod == 2:
            k.box(1.6, 1.4, 6.0, 0, y, z); k.box(7.4, 1.6, 2.2, 0, y, z)
            return
        k.statue(5.4, "wings", 0, y, z + 0.9, res=0.05, tris=1500)
        with k.at(0.75, y - 0.1, z + 4.9):
            k.blobs([("cap", 0, 0, 0, 0.35, -0.1, 1.3, 0.17, 0.13), ("cap", 0.35, -0.1, 1.3, 0.38, -0.1, 1.9, 0.09, 0.05)], 0.09, tris=160)
        k.lathe([(0.9, 0), (1.25, 0.45), (0.9, 0.95)], 10, 0, y, z, crease=60)
        k.statue(4.3, "seated", -2.5, y, z + 0.5, yaw=-38, res=0.06, tris=850); k.statue(4.3, "seated", 2.5, y, z + 0.5, yaw=38, res=0.06, tris=850)
        for s in k.mirrored("x"):
            with k.at(0, y, z):
                k.blobs([("cap", 1.2, 0, 0.35, 3.4, -0.1, 0.45, 0.55, 0.5), ("cap", 3.2, 0, 0.5, 4.5, -0.1, 0.3, 0.42, 0.22), ("cap", 1.5, -0.45, 0.6, 1.9, -0.6, 1.7, 0.36, 0.26), ("cap", 1.9, -0.6, 1.7, 1.55, -1.0, 1.95, 0.24, 0.14),
                         ("cap", 4.4, -0.1, 0.3, 4.9, 0, 0.75, 0.18, 0.05), ("cap", 2.4, -0.5, 0.5, 3.6, -0.8, 0.25, 0.3, 0.2)], 0.12, tris=420)


def portico(k):
    """Steps, four pillars, entablature with balcony and four statues, open gates behind."""
    n, rise, run = 7, PORT / 7, 0.36
    w = RAD + 1.6
    with k.use("step"):
        with k.at(0, WALLY - 0.2 - n * run, 0):
            k.stairs(2 * w, n, rise, run)
            k.box(2 * w, 0.02, 0.6, 0, 0.01, -0.6)
        k.box(2 * w, 0.4, PORT + 0.5, 0, WALLY - 0.05, -0.5)
        k.flat(g12.rect_ring(-RAD - 0.1, RAD + 0.1, WALLY - 0.2, WIN + 0.6), PORT)
    with k.use("plinth"):
        for _ in k.mirrored("x"):                                   # low walls beside the steps
            k.box(0.9, n * run + 0.3, PORT + 0.75, w + 0.45, WALLY - 0.1 - n * run / 2, -0.6)
            k.box(1.05, n * run + 0.45, 0.16, w + 0.45, WALLY - 0.1 - n * run / 2, PORT + 0.15, bottom=True)
    xs = (-6.08, -2.03, 2.03, 6.08)
    y = WALLY + 0.45
    with k.use("trim"):
        for x in xs:
            k.box(1.25, 1.25, 0.75, x, y, PORT); k.box(1.35, 1.35, 0.12, x, y, PORT + 0.75, bottom=True)
            s8_col(k, LINT - PORT - 0.87, 0.44, x, y, PORT + 0.87)
        for s in (-1, 1):
            k.box(0.7, 0.9, LINT - PORT, s * (RAD - 0.25), y, PORT)
        k.box(2 * RAD + 0.2, 1.1, BALC - LINT, 0, y, LINT, bottom=True)
        k.box(2 * RAD + 0.2, WIN - y - 0.3, 0.35, 0, (WIN + y) / 2 + 0.2, BALC - 0.35, bottom=True)
        k.cornice([(-RAD - 0.1, y - 0.55), (RAD + 0.1, y - 0.55)], 0.45, 0.6, BALC - 0.6, kind="simple")
        k.cornice([(-RAD - 0.1, y - 0.55), (RAD + 0.1, y - 0.55)], 0.12, 0.2, LINT + 0.55, kind="string")
        s8.balusters(k, [(-RAD, y - 0.45), (RAD, y - 0.45)], 1.0, BALC, step=0.36, w=0.3, r=0.1, n=6, posts=[0.15, *[x + RAD for x in xs], 2 * RAD - 0.15])
        for x in xs:
            k.box(0.75, 0.75, 1.15, x, y - 0.4, BALC)
    with k.use("statue"):
        if k.lod < 2:
            for x, p in zip(xs, ("standing", "robe", "robe", "standing")):
                k.statue(2.35, p, x, y - 0.4, BALC + 1.15, res=0.05, tris=400)


def s8_col(k, h, r, x, y, z):
    """Plain round pillar with base and flat capital."""
    k.lathe([(r * 1.35, 0), (r * 1.35, 0.12), (r * 1.08, 0.25), (r, 0.3), (r * 0.9, h - 0.5), (r * 1.05, h - 0.45), (r * 0.95, h - 0.38), (r * 1.3, h - 0.18)], 14, x, y, z, crease=50)
    k.box(2.9 * r, 2.9 * r, 0.18, x, y, z + h - 0.18, bottom=True)


def window(k):
    """The iron screen behind the balcony, the beam with the clock and the fan of glass, seen from both sides."""
    y = WIN
    r = RAD
    fan = Polygon([(-r, BEAM + 0.9), (r, BEAM + 0.9), *[(r * math.cos(a), SPRING + r * math.sin(a)) for a in np.linspace(0, math.pi, k.seg(40, 10) + 1)]])
    low = shapely.box(-r, LINT, r, BEAM)
    for g in (fan, low):
        v, f = s8._earcut(shapely.geometry.polygon.orient(g))
        with k.use("panes"):
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v, aux=0.3)
        with k.use("grid"):
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y + 0.03), v[:, 1]]), f[:, ::-1], uv=v)
    with k.use("iron"):
        k.box(2 * r, 0.9, 0.9, 0, y, BEAM, bottom=True)
        k.box(2 * r, 1.5, 0.16, 0, y - 0.1, BEAM + 0.74, bottom=True)
    if k.lod == 2:
        return
    def rib(a, r0, r1, w, d=0.16):
        c, s = math.cos(a), math.sin(a)
        k.beam((r0 * c, y - 0.02, SPRING + r0 * s), (r1 * c, y - 0.02, SPRING + r1 * s), w, d * 2, up=(0, 1, 0), caps=False)
    with k.use("iron"), k.nocollide():
        for a in range(1, 11):
            rib(math.pi * a / 11, 1.75, r, 0.17)
        for q, w in ((r - 0.12, 0.3), (6.0, 0.42), (3.9, 0.12), (7.6, 0.1), (1.75, 0.3)):
            _ring(k, q, w, y)
        k.box(2 * r, 0.2, 0.16, 0, y, SPRING - 0.1, bottom=True)
        for x in (-7.6, -4.2, 4.2, 7.6):
            k.box(0.14, 0.24, SPRING - BEAM - 0.8, x, y, BEAM + 0.8)
        # screen: pairs of arched lights between colonnettes
        m = 10
        for i in range(m + 1):
            x = -r + 2 * r * i / m
            wide = 0.34 if i % 2 == 0 else 0.2
            k.box(wide, 0.36, BEAM - BALC, x, y, BALC)
            if i % 2 == 0 and k.lod == 0:
                k.box(wide * 1.7, 0.5, 0.3, x, y, BEAM - 1.75, bottom=True)
        for i in range(m):
            x, w = -r + 2 * r * (i + 0.5) / m, 2 * r / m - 0.24
            head = shapely.box(x - w / 2 - 0.02, BEAM - 1.45, x + w / 2 + 0.02, BEAM).difference(Polygon([(x - w / 2, BEAM - 1.5), (x + w / 2, BEAM - 1.5), *[(x + w / 2 * math.cos(a), BEAM - 1.4 + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, k.seg(8, 4) + 1)]]))
            for p in shapely.get_parts(head):
                if p.geom_type == "Polygon" and p.area > 0.01:
                    v, f = s8._earcut(shapely.geometry.polygon.orient(p))
                    for q, g in ((y - 0.12, f), (y + 0.12, f[:, ::-1])):
                        k.mesh(np.column_stack([v[:, 0], np.full(len(v), q), v[:, 1]]), g, uv=v)
        if k.lod == 0:
            for i in range(24):
                k.box(0.18, 0.5, 0.22, -r + 2 * r * (i + 0.5) / 24, y - 0.55, BEAM + 0.5, bottom=True)
    for turn in (0, 180):
        with k.at(0, y, 0, yaw=turn):
            with k.use("iron"):
                s8.relief(k, Polygon([(1.55 * math.cos(a), SPRING - 0.35 + 1.55 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]), 0.45)
            g12.clock(k, 0, SPRING - 0.35, 1.05, -0.45, rim="trim")
    gates(k)


def _ring(k, q, w, y):
    with k.at(0, y, 0):
        g12.arc_sweep(k, [(q + w / 2, 0.16), (q + w / 2, -0.18), (q - w / 2, -0.18), (q - w / 2, 0.16), (q + w / 2, 0.16)], SPRING, n=36)


def gates(k):
    """Iron and glass wall of the portico: the three middle bays stand open."""
    y = WIN
    edges = (-RAD, -6.08, -2.03, 2.03, 6.08, RAD)
    for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        c, w = (a + b) / 2, b - a - 0.3
        with k.use("iron"):
            for x in (a, b):
                k.box(0.34, 0.4, LINT - PORT, x, y, PORT)
            k.box(b - a, 0.36, 0.3, c, y, PORT + 3.1, bottom=True)
        def pane(z0, z1):
            with k.use("panes"):
                k.face([[c - w / 2, y, z0], [c + w / 2, y, z0], [c + w / 2, y, z1], [c - w / 2, y, z1]])
            with k.use("grid"):
                k.face([[c + w / 2, y + 0.03, z0], [c - w / 2, y + 0.03, z0], [c - w / 2, y + 0.03, z1], [c + w / 2, y + 0.03, z1]])
        pane(PORT + 3.4, LINT)
        if i in (0, 4):
            pane(PORT, PORT + 3.1)
            if k.lod == 0:
                with k.use("iron"):
                    for x in (-w / 6, w / 6):
                        k.box(0.12, 0.2, 3.1, c + x, y, PORT)
                    k.box(w, 0.16, 0.7, c, y, PORT)
    if k.lod == 0:
        for x in (-4.05, 0, 4.05):
            s8.lantern_hanging(k, x, y - 1.3, BALC - 0.4, 1.2, 1.1, "black", "lantern", 9)


# ---- pavilions and wings -------------------------------------------------------------------------------------------------------------------

def pavilion(k, x0, x1, y0, y1, sides):
    """Block of two storeys: yellow blocks below, Ionic half columns above, balustrade, curved roof with round dormers. sides: {letter of the wall: number of windows}."""
    walls = {"f": ((x0, y0), (x1, y0)), "r": ((x1, y0), (x1, y1)), "b": ((x1, y1), (x0, y1)), "l": ((x0, y1), (x0, y0))}
    if k.lod == 2:
        with k.use("yellow"):
            k.prism(g12.rect_ring(x0, x1, y0, y1), -1.5, 8.2, top=False)
        with k.use("plaster"):
            k.prism(g12.rect_ring(x0, x1, y0, y1), 8.2, 16.0, top=False)
        with k.use("cream"):
            k.prism(g12.rect_ring(x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4), 16.0, 17.9)
        for name, n in sides.items():
            with k.along(*walls[name]) as L, k.use("glass"):
                for z0, z1 in ((2.0, 6.2), (9.6, 13.6)):
                    k.face([[2.2, -0.05, z0], [L - 2.2, -0.05, z0], [L - 2.2, -0.05, z1], [2.2, -0.05, z1]], uv=[[0, 0], [n * 1.1, 0], [n * 1.1, 4], [0, 4]])
    else:
        for name, n in sides.items():
            with k.along(*walls[name]) as L:
                facade(k, L, n)
        with k.use("cream"):
            path = [p for name, (p, _) in walls.items() if name in sides]
            closed = len(sides) == 4
            line = path if closed else _open_path(walls, sides)
            k.cornice(line, 0.95, 1.25, 15.85, closed=closed)
            if k.lod == 0:
                s8.modillions(k, _off(line, 0.1) if not closed else line, step=1.75, w=0.42, d=0.55, h=0.3, z=16.05, closed=closed)
            s8.balusters(k, _off(line, -0.35), 1.05, 17.1, post=2.4, w=0.36, lace="lace2", closed=closed)
    with k.use("lead"):
        k.flat(g12.rect_ring(x0, x1, y0, y1), 17.1)
    foot, dx, dy = (x0 + 0.7, y0 + 0.7, x1 - 0.7, y1 - 0.7), 4.2, 4.2
    head = (x0 + dx, y0 + dy, x1 - dx, y1 - dy)
    with k.use("slate"):
        s8.mansard(k, foot, head, 17.3, 21.0, rows=7, bulge=0.85, ribs=True, rib_w=0.4, rib_mat="lead")
    with k.use("lead"):
        g = g12.rect_ring(head[0] - 0.2, head[2] + 0.2, head[1] - 0.2, head[3] + 0.2)
        k.prism(g, 20.9, 21.4)
        if k.lod < 2:
            with k.use("black"):
                q = g12.rect_ring(head[0], head[2], head[1], head[3])
                if k.lod == 0:
                    for a, b in zip(q, q[1:] + q[:1]):
                        with k.along(a, b, 21.4) as L, k.use("lace"), k.nocollide():
                            s8.sheet(k, [[0, 0, 0], [L, 0, 0], [L, 0, 0.7], [0, 0, 0.7]])
    if k.lod == 0:
        for name, n in sides.items():
            with k.along(*walls[name]) as L:
                for x in centres(L, n):
                    dormer(k, x)


def _open_path(walls, sides):
    """Corners of the walls that are drawn, in order round the block, starting behind the gap."""
    order = "frbl"
    start = next(i for i in range(4) if order[i] in sides and order[i - 1] not in sides)
    names = [order[(start + j) % 4] for j in range(4) if order[(start + j) % 4] in sides]
    return [walls[names[0]][0], *[walls[q][1] for q in names]]


def dormer(k, x):
    """Round window of sheet metal on the curved roof."""
    y, z = 1.35, 18.55
    with k.use("lead"), k.nocollide():
        t = np.linspace(0, 2 * math.pi, 7)
        for a, b in zip(t[:-1], t[1:]):
            p, q = (x + 0.52 * math.cos(a), z + 0.52 * math.sin(a)), (x + 0.52 * math.cos(b), z + 0.52 * math.sin(b))
            k.face([[p[0], y - 0.45, p[1]], [p[0], y + 1.2, p[1]], [q[0], y + 1.2, q[1]], [q[0], y - 0.45, q[1]]])
        with k.at(0, y - 0.45, 0):
            g12.arc_sweep(k, [(0.62, 0), (0.6, -0.08), (0.36, -0.06)], z, 0, 360, 7, x)
        k.box(1.5, 0.7, 0.24, x, y - 0.1, z - 0.8, bottom=True)
    with k.use("glass"):
        g12.disc(k, x, z, 0.38, y - 0.36, 10)


def deep(k, d):
    """Depth of the windows: far away they lie flat in the wall."""
    return d if k.lod == 0 else 0.0


def centres(L, n, margin=1.95):
    """Axes of n windows between the corner stones of a wall."""
    m = min(margin, L * 0.12)
    return [m + (L - 2 * m) * (i + 0.5) / n for i in range(n)]


def facade(k, L, n):
    xs = centres(L, n)
    step = xs[1] - xs[0] if n > 1 else L - 3.0
    w = min(1.85, step * 0.42)
    a = [arched(x, 1.75, w, 4.6, n=4 if k.lod == 0 else 3) for x in xs]
    b = [arched(x, 9.35, w, 4.4, n=4 if k.lod == 0 else 3) for x in xs]
    with k.use("plinth"):
        s8.block(k, -0.12, L + 0.12, -1.5, 1.2, 0.14)
    with k.use("yellow"):
        s8.wall(k, L, 9.7, a, deep(k, 0.35), 0, -1.5)
    with k.use("plaster"):
        s8.wall(k, L, 7.85, b, deep(k, 0.35), 0, 8.2)
    m = min(1.95, L * 0.12)
    with k.use("cream"):
        for z0, z1 in ((1.2, 7.6), (8.8, 15.3)):                    # corner stones
            for q in (0, L - m + 0.3):
                s8.block(k, q - 0.06 if q == 0 else q, m - 0.3 if q == 0 else L + 0.06, z0, z1, 0.12)
        s8.strip(k, L + 0.3, L / 2, 7.5, 0.8, 0.42)
        s8.block(k, 0, L, 14.95, 15.4, 0.22)
        s8.block(k, 0, L, 8.35, 8.75, 0.16)
        for x in xs:
            c = [(x + (w / 2 + 0.42) * math.cos(t), 1.75 + 4.6 - w / 2 + (w / 2 + 0.42) * math.sin(t)) for t in np.linspace(0, math.pi, 5)]
            d = [(x + w / 2 * math.cos(t), 1.75 + 4.6 - w / 2 + w / 2 * math.sin(t)) for t in np.linspace(math.pi, 0, 5)]
            if k.lod == 0:
                s8.relief(k, Polygon([*c, *d]).buffer(0), 0.14)
                s8.relief(k, Polygon([(p, q + 7.4) for p, q in [*c, *d]]).buffer(0), 0.14)
                s8.block(k, x - 0.16, x + 0.16, 6.2, 7.05, 0.3)
                for s in (-1, 1):
                    q = x + s * (w / 2 + 0.24)
                    s8.block(k, q - 0.18, q + 0.18, 9.35, 12.85, 0.12)
                s8.block(k, x - w / 2 - 0.45, x + w / 2 + 0.45, 9.12, 9.35, 0.26)
        stops = [0.0 + m - 0.3, *[(p + q) / 2 for p, q in zip(xs[:-1], xs[1:])], L - m + 0.3]
        for p, q in zip(xs, stops[:-1]):                            # band at the springing of the lower arches
            s8.block(k, q, p - w / 2 - 0.05, 5.0, 5.45, 0.1)
        for p, q in zip(xs, stops[1:]):
            s8.block(k, p + w / 2 + 0.05, q, 5.0, 5.45, 0.1)
        for x in stops[1:-1]:
            with k.at(x, -0.12, 8.8):
                if k.lod == 0:
                    k.lathe([(0.4, 0), (0.33, 0.3), (0.28, 5.75)], 7, crease=60)
                    k.box(0.9, 0.6, 0.4, z=5.75, bottom=True)
                else:
                    k.box(0.6, 0.5, 6.1)
    if k.lod == 0:
        with k.use("lace2"):
            for x in xs:
                s8.sheet(k, [[x - w / 2, 0.02, 8.75], [x + w / 2, 0.02, 8.75], [x + w / 2, 0.02, 9.12], [x - w / 2, 0.02, 9.12]])


def wing(k, x0, x1, y0, y1, n, side, H=12.4):
    """Lower building between two pavilions: windows on the outer side ("l" or "r"), roof that rises towards the hall."""
    wall = ((x1, y0), (x1, y1)) if side == "r" else ((x0, y1), (x0, y0))
    if k.lod == 2:
        with k.use("yellow"):
            k.prism(g12.rect_ring(x0, x1, y0, y1), -1.5, H, top=False)
        with k.along(*wall) as L, k.use("glass"):
            for z0, z1 in ((2.2, 5.8), (8.4, 11.2)):
                k.face([[2, -0.05, z0], [L - 2, -0.05, z0], [L - 2, -0.05, z1], [2, -0.05, z1]], uv=[[0, 0], [n * 1.1, 0], [n * 1.1, 3], [0, 3]])
    else:
        with k.along(*wall) as L:
            xs = [L * (i + 0.5) / n for i in range(n)]
            a = [arched(x, 1.9, 1.7, 4.1, n=5 if k.lod == 0 else 3) for x in xs]
            b = [arched(x, 8.2, 1.4, 3.0, n=5 if k.lod == 0 else 3) for x in xs]
            with k.use("plinth"):
                s8.block(k, 0, L, -1.5, 1.3, 0.12)
            with k.use("yellow"):
                s8.wall(k, L, 8.7, a, deep(k, 0.3), 0, -1.5)
            with k.use("plaster"):
                s8.wall(k, L, H - 7.2, b, deep(k, 0.3), 0, 7.2)
            with k.use("cream"):
                s8.strip(k, L, L / 2, 6.85, 0.6, 0.3)
                for o in a + b if k.lod == 0 else ():
                        if o in b:                                  # upper floor: a flat band, without the edges that cannot be seen from below
                            ring = o[0].buffer(0.26, join_style="mitre").difference(o[0]).intersection(shapely.box(o[0].bounds[0] - 1, o[0].bounds[1], o[0].bounds[2] + 1, 20))
                            for q in s8._parts(ring):
                                v, f = s8._earcut(shapely.geometry.polygon.orient(q))
                                k.mesh(np.column_stack([v[:, 0], np.full(len(v), -0.05), v[:, 1]]), f, uv=v)
                        else:
                            s8.frame(k, o, 0.26, 0.1)
                        p = o[0].bounds
                        s8.block(k, p[0] - 0.3, p[2] + 0.3, p[1] - 0.2, p[1], 0.2)
                for i in range(n + 1):
                    x = min(max(L * i / n, 0.35), L - 0.35)
                    s8.block(k, x - 0.32, x + 0.32, 7.45, H - 0.8, 0.1)
        with k.use("cream"):
            k.cornice(wall, 0.6, 0.85, H - 0.75, kind="simple")
    z1 = 16.1
    if side == "r":
        roof_ = [[x1 + 0.3, y0, H + 0.1], [x1 + 0.3, y1, H + 0.1], [x0, y1, z1], [x0, y0, z1]]
    else:
        roof_ = [[x0 - 0.3, y1, H + 0.1], [x0 - 0.3, y0, H + 0.1], [x1, y0, z1], [x1, y1, z1]]
    with k.use("slate"):
        k.face(roof_)


def houses(k):
    """All that stands beside the hall. The numbers are the outline of the map minus the axis."""
    q = AX
    pavilion(k, 27.1 - q, 51.7 - q, -88.4, -70.2, dict(f=5, r=4, b=5))
    pavilion(k, -44.9 - q, -19.1 - q, -88.8, -70.5, dict(f=5, l=4, b=5))
    pavilion(k, 26.9 - q, 51.6 - q, 74.7, 92.7, dict(f=5, r=4, b=5))
    pavilion(k, -45.0 - q, -19.3 - q, 74.4, 92.3, dict(f=5, l=4, b=5))
    pavilion(k, 26.9 - q, 49.1 - q, -11.4, 19.1, dict(f=4, r=7, b=4))
    pavilion(k, -51.7 - q, -19.2 - q, -11.8, 18.8, dict(f=6, l=7, b=6))
    wing(k, 26.9 - q, 41.4 - q, -70.3, -11.4, 14, "r"); wing(k, 26.8 - q, 41.4 - q, 19.0, 74.7, 13, "r")
    wing(k, -39.7 - q, -19.1 - q, -70.6, -11.7, 14, "l"); wing(k, -39.8 - q, -19.3 - q, 18.7, 74.5, 13, "l")
    with k.use("cream"):                                            # two low blocks beside the entrance from Thokoly ut
        for y0, y1 in ((-19.9, -11.8), (18.7, 27.1)):
            g12.shell(k, -44.9 - q, -39.7 - q, y0, y1, -1.5, 6.4, skip="r", left=[arched((y1 - y0) / 2, 1.6, 2.0, 3.9, "window", 6)])
            k.prism(g12.rect_ring(-45.2 - q, -39.6 - q, y0 - 0.1, y1 + 0.1), 6.4, 7.0)
    side_doors(k)


def side_doors(k):
    """Doors and iron canopies of the middle pavilions, with steps."""
    if k.lod == 2:
        return
    for s, x, y0, y1 in ((-1, -51.7 - AX, -11.8, 18.8), (1, 49.1 - AX, -11.4, 19.1)):
        a, b = ((x, y0), (x, y1)) if s > 0 else ((x, y1), (x, y0))
        with k.along(a, b) as L:
            for d in (-4.3, 0.0, 4.3):
                with k.use("door"):
                    k.face([[L / 2 + d - 0.92, -0.18, 0.9], [L / 2 + d + 0.92, -0.18, 0.9], [L / 2 + d + 0.92, -0.18, 4.4], [L / 2 + d - 0.92, -0.18, 4.4]])
            with k.use("step"):
                for i in range(5):
                    k.box(13.4 + 0.7 * (4 - i), 1.5 + 0.35 * (4 - i), 1.5 if i == 0 else 0.18, L / 2, -(1.5 + 0.35 * (4 - i)) / 2, (-1.32 if i == 0 else 0.18 * i) + 0.0)
            with k.use("iron"):
                for d in (-6.4, -2.1, 2.1, 6.4):
                    k.beam((L / 2 + d, -0.1, 5.1), (L / 2 + d, -4.2, 5.7), 0.14, 0.22)
                k.beam((L / 2 - 6.7, -4.2, 5.7), (L / 2 + 6.7, -4.2, 5.7), 0.16, 0.3)
            with k.use("sky"):
                s8.sheet(k, [[L / 2 - 6.6, -4.2, 5.85], [L / 2 + 6.6, -4.2, 5.85], [L / 2 + 6.6, -0.1, 5.25], [L / 2 - 6.6, -0.1, 5.25]])
            for d in (-7.6, 7.6):
                k.lamp(L / 2 + d, -1.2, 4.4, 10)


# ---- the hall ------------------------------------------------------------------------------------------------------------------------------

LANT = 3.7                                      # half width of the raised glass lantern on the ridge
SKY = (7.0, 13.5)                               # glass strips on both sides


def hall_roof(k):
    ya, yb = Y1, Y2 + 0.9
    n = {0: 4, 1: 2, 2: 1}[k.lod]
    zones = [(LANT, SKY[0], False, n), (*SKY, True, n), (SKY[1], HALF + 0.75, False, n + 2 * (k.lod < 2))]
    a = lambda x: math.asin(x / R)
    glass0, glass1 = Y1 + 2 * BAY, Y2 - BAY
    for s in (-1, 1):
        for x0, x1, glazed, m in zones:
            t = np.linspace(a(x0), a(x1), m + 1)
            pt = lambda q, r: (s * r * math.sin(q), ZC + r * math.cos(q))
            for q0, q1 in zip(t[:-1], t[1:]):
                def sheet(y0, y1, r, mat, outside, both=False):
                    (xa, za), (xb, zb) = pt(q0, r), pt(q1, r)
                    na, nb = (s * math.sin(q0), 0, math.cos(q0)), (s * math.sin(q1), 0, math.cos(q1))
                    v = [[xa, y0, za], [xb, y0, zb], [xb, y1, zb], [xa, y1, za]]
                    nn = np.array([na, nb, nb, na])
                    uv = [[y, r * q] for y, q in ((y0, q0), (y0, q1), (y1, q1), (y1, q0))]
                    with k.use(mat):
                        for o in ((True, False) if both else (outside,)):
                            f = [[0, 1, 2], [0, 2, 3]] if (s > 0) == o else [[2, 1, 0], [3, 2, 0]]
                            k.mesh(np.array(v) + nn * (0.012 if both and o else -0.012 if both else 0), f, uv=uv, n=nn if o else -nn)
                parts = [(ya, glass0, False), (glass0, glass1, True), (glass1, yb, False)] if glazed else [(ya, yb, False)]
                for y0, y1, g in parts:
                    if g and k.lod:                                 # far away the bars over the dark hall only flicker: closed panes
                        sheet(y0, y1, R + 0.12, "panes", True)
                    elif g:
                        sheet(y0, y1, R + 0.12, "sky", True, True)
                    else:
                        sheet(y0, y1, R, "zinc", True); sheet(y0, y1, R - 0.3, "wood", False)
        e = s * (HALF + 0.75)
        with k.use("iron"):
            k.beam((e, ya, roof(HALF + 0.75) - 0.1), (e, yb, roof(HALF + 0.75) - 0.1), 0.5, 0.45)
        # lantern: glazed walls and a flat glass roof
        z0, z1 = roof(LANT), roof(LANT) + 1.5
        y0, y1 = Y1 + BAY, Y2 - BAY
        for q0, q1 in ((ya, y0), (y1, yb)):
            for r, m, o in ((R, "zinc", True), (R - 0.3, "wood", False)):
                c, z = r * math.sin(a(LANT)), ZC + r * math.cos(a(LANT))
                p = [[0, q0, ZC + r], [s * c, q0, z], [s * c, q1, z], [0, q1, ZC + r]]
                with k.use(m):
                    k.face(p if (s > 0) == o else p[::-1])
        with k.use("panes" if k.lod else "sky"):
            s8.sheet(k, [[s * LANT, y0, z0], [s * LANT, y1, z0], [s * LANT, y1, z1], [s * LANT, y0, z1]])
            s8.sheet(k, [[s * (LANT + 0.4), y0, z1], [s * (LANT + 0.4), y1, z1], [0, y1, z1 + 0.8], [0, y0, z1 + 0.8]])
        with k.use("iron"):
            for y in (y0, y1):
                s8.sheet(k, [[0, y, z0 - 0.4], [s * LANT, y, z0 - 0.4], [s * LANT, y, z1], [0, y, z1 + 0.8]])
            k.beam((s * (LANT + 0.4), y0, z1), (s * (LANT + 0.4), y1, z1), 0.2, 0.2)


def arch_points(k, r, n=14, half=HALF - 0.3):
    t0 = math.asin(half / r)
    return [(r * math.sin(t), ZC + r * math.cos(t)) for t in np.linspace(-t0, t0, k.seg(n, 6) + 1)]


def trusses(k):
    """Arched lattice girders with a tie rod and hangers, purlins, consoles."""
    if k.lod == 2:
        return
    for i in range(1, FRAMES):
        y = Y1 + i * BAY
        up, lo = arch_points(k, R - 0.32), arch_points(k, R - 1.35)
        with k.use("girder"):
            for (a, b), (c, d) in zip(zip(up[:-1], up[1:]), zip(lo[:-1], lo[1:])):
                s8.sheet(k, [[c[0], y, c[1]], [d[0], y, d[1]], [b[0], y, b[1]], [a[0], y, a[1]]])
        with k.use("iron"), k.nocollide():
            for a, b in zip(lo[:-1], lo[1:]):
                k.beam((a[0], y, a[1]), (b[0], y, b[1]), 0.34, 0.12, caps=False)
            if k.lod == 0:
                z = EAVE + 0.9
                k.tube([(-HALF + 0.3, y, z), (HALF - 0.3, y, z)], 0.045, 4, caps=False)
                for x in (-14, -7, 0, 7, 14):
                    k.tube([(x, y, z), (x, y, roof(x) - 1.3)], 0.03, 3, caps=False)
    for s in (-1, 1):
        for d in (4.2, 7.0, 10.2, 13.5, 17.0, 20.3):
            x, z = s * d, roof(d) - 0.34
            with k.use("girder"):
                s8.sheet(k, [[x, Y1, z - 0.55], [x, Y2, z - 0.55], [x, Y2, z], [x, Y1, z]])


def hall_walls(k):
    """Side walls with an arcade below and arched windows between pilasters above, seen from inside."""
    for s in (-1, 1):
        x = s * (HALF - 0.45)
        a, b = ((x, Y1), (x, Y2)) if s < 0 else ((x, Y2), (x, Y1))
        with k.along(a, b) as L:
            if k.lod == 2:
                with k.use("cream"):
                    k.wall(L, EAVE + 2, (), 0, 0, -0.5)
                continue
            low, high, nn = [], [], 6 if k.lod == 0 else 4
            for i in range(FRAMES):
                c = L * (i + 0.5) / FRAMES
                f = floor(Y1 + c if s < 0 else Y2 - c)
                low += [arched(c - 2.4, f, 3.3, 6.0, "door" if i % 3 else "window", nn), arched(c + 2.4, f, 3.3, 6.0, "window" if i % 3 else "door", nn)]
                high += [arched(c + d, 10.9, 1.7, 3.5, "window", nn - 2 + (nn == 4)) for d in (-3.1, 0, 3.1)]
            with k.use("cream"):
                s8.wall(k, L, 9.4, low, deep(k, 0.4), 0, 0)
                s8.wall(k, L, EAVE + 0.8 - 9.4, high, deep(k, 0.3), 0, 9.4)
                k.sweep([(0, 0), (0.2, 0.05), (0.25, 0.45), (0.45, 0.6), (0.45, 0.8), (0, 0.9)], [(0, 0), (L, 0)], z=9.0)
                k.sweep([(0, 0), (0.15, 0.05), (0.2, 0.4), (0.75, 0.75), (0.8, 1.15), (0, 1.25)], [(0, 0), (L, 0)], z=EAVE - 1.3)
                for o in low:
                    p = o[0].bounds
                    m, r = (p[0] + p[2]) / 2, 1.65
                    if k.lod == 0:
                        g12.arc_sweep(k, [(r + 0.42, 0), (r + 0.42, -0.16), (r, -0.16), (r, 0)], p[3] - r, n=5, x=m)
                for i in range(FRAMES + 1):
                    c = min(max(L * i / FRAMES, 0.55), L - 0.55)
                    s8.block(k, c - 0.5, c + 0.5, 1.0, 9.0, 0.3); s8.block(k, c - 0.42, c + 0.42, 9.9, EAVE - 1.3, 0.22)
                    s8.block(k, c - 0.62, c + 0.62, EAVE - 2.0, EAVE - 1.3, 0.34)
                if k.lod == 0:
                    for o in high:
                        s8.frame(k, o, 0.24, 0.1, "trim")
                    s8.modillions(k, [(0, -0.2), (L, -0.2)], 2.6, 0.45, 0.5, 0.4, z=EAVE - 0.9)
    # the wall behind the front, seen from the hall
    if k.lod < 2:
        gate = Polygon([(-RAD, 0), (RAD, 0), *[(RAD * math.cos(t), SPRING + RAD * math.sin(t)) for t in np.linspace(0, math.pi, k.seg(30, 8) + 1)]])
        full = Polygon([(-HALF, 0), (HALF, 0), *[(p, q - 0.0) for p, q in arch_points(k, R - 0.3, half=HALF)[::-1]]])
        for p in shapely.get_parts(full.difference(gate)):
            v, f = s8._earcut(shapely.geometry.polygon.orient(p))
            with k.use("cream"):
                k.mesh(np.column_stack([v[:, 0], np.full(len(v), Y1 + 0.02), v[:, 1]]), f[:, ::-1], uv=v)
        with k.use("trim"):
            for s in (-1, 1):
                q = [[s * RAD, WIN, 0], [s * RAD, Y1, 0], [s * RAD, Y1, SPRING], [s * RAD, WIN, SPRING]]
                k.face(q if s < 0 else q[::-1])
            g12.arc_sweep(k, [(RAD, WIN), (RAD, Y1 + 0.02)], SPRING, n=30)


def back(k):
    """Open end of the hall: beam of iron, two wide arches with glazed spandrels, glass above."""
    y = Y2
    zb, zt = 14.4, 16.2
    pts = arch_points(k, R - 0.1, 18, HALF)
    glass = Polygon([(-HALF, zt), (HALF, zt), *[(p, max(q, zt)) for p, q in pts[::-1]]]).buffer(0)
    c, w, foot, top = 9.4, 14.2, 8.0, 13.9
    arch = lambda s: Polygon([(s * c + w / 2 * math.cos(a), foot + (top - foot) * math.sin(a)) for a in np.linspace(0, math.pi, k.seg(20, 8) + 1)] + [(s * c - w / 2, foot - 0.1), (s * c + w / 2, foot - 0.1)]).convex_hull
    low = shapely.box(-HALF, foot, HALF, zb).difference(shapely.union_all([arch(-1), arch(1)]))
    for g in (*shapely.get_parts(glass), *shapely.get_parts(low)):
        v, f = s8._earcut(shapely.geometry.polygon.orient(g))
        with k.use("panes"):
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y + 0.03), v[:, 1]]), f[:, ::-1], uv=v, aux=0.3)
        with k.use("grid"):
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v)
    with k.use("cream"):                                            # piers of masonry below
        for x0, x1 in ((-HALF, -c - w / 2), (-c + w / 2, c - w / 2), (c + w / 2, HALF)):
            k.prism(g12.rect_ring(x0, x1, y - 0.9, y + 0.5), 0.8, foot - 0.5, top=False)
            k.cornice(g12.rect_ring(x0, x1, y - 0.9, y + 0.5), 0.35, 0.7, foot - 0.6, closed=True, kind="simple")
    with k.use("iron"):
        k.box(2 * HALF, 0.9, zt - zb, 0, y, zb, bottom=True)
        k.box(2 * HALF, 1.8, 0.2, 0, y + 0.1, zt - 0.1, bottom=True)
        if k.lod == 2:
            return
        for s in (-1, 1):
            t = np.linspace(0, math.pi, k.seg(20, 8) + 1)
            line = [(s * c + (w / 2) * math.cos(a), y, foot + (top - foot) * math.sin(a)) for a in t]
            for a, b in zip(line[:-1], line[1:]):
                k.beam(a, b, 0.3, 0.8, up=(0, 1, 0), caps=False)
        for x in (-HALF + 0.2, -c - w / 2, -c + w / 2 + 0.15, c - w / 2 - 0.15, c + w / 2, HALF - 0.2):
            k.box(0.4, 0.5, zb - foot, x, y, foot)
        for i in range(-6, 7):
            x = i * 3.4
            h = roof(abs(x)) - zt - 0.2
            if h > 0.6:
                k.box(0.2, 0.34, h, x, y, zt)
        for r, d in ((R - 0.15, 0.7), (R - 1.2, 0.25)):
            p = arch_points(k, r, 18, HALF - 0.1)
            for a, b in zip(p[:-1], p[1:]):
                if min(a[1], b[1]) > zt - 0.9:
                    k.beam((a[0], y + 0.3, a[1]), (b[0], y + 0.3, b[1]), d, 0.3, caps=False)
        if k.lod == 0:
            s8.modillions(k, [(HALF, y + 0.45), (-HALF, y + 0.45)], 1.7, 0.24, 0.5, 0.45, z=zt - 0.6)
            with k.use("lace"):
                s8.sheet(k, [[-HALF, y + 0.95, zt + 0.1], [HALF, y + 0.95, zt + 0.1], [HALF, y + 0.95, zt + 1.1], [-HALF, y + 0.95, zt + 1.1]])


def ground_floor(k):
    """Concourse, platforms, track beds, rails, buffers."""
    ys = [WIN - 0.1, Y1, -64.0, BUFFER, -20.0, 20.0, 60.0, Y2]
    def sheet(x0, x1, y0, y1, h, mat, dz=0.0):
        with k.use(mat):
            for a, b in zip(ys[:-1], ys[1:]):
                a, b = max(a, y0), min(b, y1)
                if b > a:
                    k.face([[x0, a, h(a) + dz], [x1, a, h(a) + dz], [x1, b, h(b) + dz], [x0, b, h(b) + dz]])
    bed = lambda y: 2.0
    w = HALF - 0.05
    sheet(-RAD, RAD, WIN - 0.1, Y1, floor, "floor")
    sheet(-w, w, Y1, BUFFER, floor, "floor")
    for x0, x1 in ((-w, BEDS[0][0]), (BEDS[0][1], BEDS[1][0]), (BEDS[1][1], w)):
        sheet(x0, x1, BUFFER, Y2, floor, "asphalt")
    for x0, x1 in BEDS:
        sheet(x0, x1, BUFFER, Y2, bed, "ballast")
        for x, s in ((x0, 1), (x1, -1)):
            with k.use("edge"):
                q = [[x, BUFFER, 1.8], [x, Y2, 1.8], [x, Y2, floor(Y2)], [x, BUFFER, floor(BUFFER)]]
                k.face(q if s > 0 else q[::-1])
            if k.lod < 2:
                for d0, d1, m in ((0, 0.5, "edge"), (1.0, 1.3, "tactile")):
                    if k.lod and m == "tactile":
                        continue
                    with k.use(m):
                        t = [[x - s * d0, BUFFER, floor(BUFFER) + 0.012], [x - s * d1, BUFFER, floor(BUFFER) + 0.012], [x - s * d1, Y2, floor(Y2) + 0.012], [x - s * d0, Y2, floor(Y2) + 0.012]]
                        k.face(t if s < 0 else t[::-1])
        with k.use("edge"):
            k.face([[x1, BUFFER, 1.8], [x0, BUFFER, 1.8], [x0, BUFFER, floor(BUFFER)], [x1, BUFFER, floor(BUFFER)]])
    if k.lod == 2:
        return
    for t in TRACKS:
        sheet(t - 1.3, t + 1.3, BUFFER, Y2, bed, "sleeper", 0.015)
        with k.use("steel"):
            for s in (-1, 1):
                k.beam((t + s * 0.72, BUFFER, 2.1), (t + s * 0.72, Y2, 2.1), 0.07, 0.17)
        with k.at(t, BUFFER + 1.2, 2.0):
            with k.use("black"):
                for s in (-1, 1):
                    k.beam((s * 0.72, 0, 0.1), (s * 0.72, 0, 1.25), 0.18, 0.18); k.beam((s * 0.72, -1.1, 0.12), (s * 0.72, 0, 1.0), 0.14, 0.14)
            with k.use("red"):
                k.box(2.5, 0.22, 0.4, 0, 0.1, 0.85, bottom=True)


def furniture(k):
    """Departure board, track signs, planters, benches and lamps."""
    if k.lod == 2:
        return
    y = -66.0
    with k.at(0, y, floor(y)):
        with k.use("black"):
            for s in (-1, 1):
                k.box(0.24, 0.24, 3.4, s * 5.4)
            k.box(11.6, 0.5, 3.4, 0, 0, 3.3, bottom=True)
        for r in (0, 180):
            with k.at(yaw=r), k.use("board"):
                for i in range(10 if k.lod == 0 else 0):
                    z = 6.2 - 0.28 * i
                    for x, w in ((-5.4, 1.0), (-4.0, 3.2 - 0.5 * (i % 3)), (0.2, 3.9 - 0.7 * (i * 7 % 4)), (4.7, 0.6)):
                        k.face([[x, -0.26, z], [x + w, -0.26, z], [x + w, -0.26, z + 0.13], [x, -0.26, z + 0.13]])
    for j, t in enumerate(TRACKS):
        with k.at(t, BUFFER - 1.6, floor(BUFFER)):
            with k.use("iron"):
                for s in (-1, 1):
                    k.box(0.12, 0.12, 2.9, s * 1.4)
                k.box(2.9, 0.2, 0.3, 0, 0, 2.8, bottom=True)
            with k.use("blue"):
                k.box(0.9, 0.3, 0.9, 0, 0, 2.95, bottom=True)
            with k.use("edge"):
                k.box(2.4, 0.7, 0.5)
            if k.lod == 0:
                with k.use("green"):
                    for i in range(3):
                        k.sphere(0.4, -0.75 + 0.75 * i, 0, 0.58, 6, 0.8)
    for x in (-15.0, 2.2, 18.6):
        for i in range(8):
            y = -42 + 17 * i
            with k.at(x, y, floor(y)):
                with k.use("wood"):
                    k.box(0.45, 2.2, 0.07, 0, 0, 0.42, bottom=True); k.box(0.07, 2.2, 0.42, 0.24, 0, 0.5, bottom=True)
                with k.use("black"):
                    for s in (-1, 1):
                        k.box(0.42, 0.07, 0.42, 0, s * 0.85, 0)
    for i in range(1, FRAMES, 2):
        y = Y1 + i * BAY
        for d in (-12.0, 0.0, 12.0):
            z = 14.0
            with k.nocollide():
                with k.use("black"):
                    k.box(0.05, 0.05, 3.2, d, y, z + 0.4)
                with k.use("lantern"):
                    k.lathe([(0.12, -0.3), (0.36, 0.05), (0.1, 0.45)], 8, d, y, z)
            k.lamp(d, y, z - 0.5, 80)
    for s in (-1, 1):                                               # lamps before the front
        s8.candelabrum(k, 5.2, 3, "black", "lantern", s * (RAD + 3.3), Y0 - 1.3, 0, 16)


def arcade(k):
    """The arched wall between the tracks outside on the south side, behind the hall, with wooden roofs on iron brackets on both sides (photograph 06)."""
    x, y0, y1, z0 = 28.3 - AX, 92.7, 122.7, 2.55
    n, H = 6, 8.6
    step = (y1 - y0) / n
    with k.use("cream" if k.lod else "plaster"):
        for turn in (0, 1):
            a, b = ((x + 0.4, y0), (x + 0.4, y1)) if turn else ((x - 0.4, y1), (x - 0.4, y0))
            with k.along(a, b) as L:
                s8_ops = [arched(step * (i + 0.5), 0.5, 3.3, 7.3, "open", 8) for i in range(n)]
                k.wall(L, z0 + H, [(o[0], "open") for o in s8_ops] if k.lod < 2 else (), 0.4, 0, 0)
                with k.use("cream"):
                    for o in s8_ops if k.lod == 0 else ():
                        c = (o[0].bounds[0] + o[0].bounds[2]) / 2
                        g12.arc_sweep(k, [(2.05, 0), (2.05, -0.12), (1.65, -0.12), (1.65, 0)], 7.8 - 1.65, n=8, x=c)
                    if k.lod < 2:
                        k.sweep([(0, 0), (0.2, 0.1), (0.2, 0.35), (0, 0.4)], [(0, 0), (L, 0)], z=8.4)
        k.face([[x + 0.4, y1, 0], [x - 0.4, y1, 0], [x - 0.4, y1, z0 + H], [x + 0.4, y1, z0 + H]])
    with k.use("lead"):
        k.flat(g12.rect_ring(x - 0.6, x + 0.6, y0, y1 + 0.2), z0 + H)
    for s in (-1, 1):
        a, b = x + s * 0.4, x + s * 4.4
        top = [[a, y0, 10.6], [b, y0, 9.4], [b, y1, 9.4], [a, y1, 10.6]]
        with k.use("wood"):
            q = [[c[0], c[1], c[2] - 0.12] for c in top]
            k.face(q if s < 0 else q[::-1])
        with k.use("zinc"):
            k.face(top if s > 0 else top[::-1])
        if k.lod < 2:
            with k.use("iron"):
                k.beam((b, y0, 9.3), (b, y1, 9.3), 0.12, 0.3)
                for i in range(n + 1):
                    y = min(max(y0 + step * i, y0 + 0.2), y1 - 0.2)
                    k.beam((a, y, 10.3), (b, y, 9.15), 0.12, 0.22)
                    if k.lod == 0:
                        k.tube([(a, y, 7.4), (a + s * 0.5, y, 8.9), (a + s * 2.2, y, 9.6)], 0.07, 5, caps=False)


def build(k):
    materials(k)
    for x, p in ((-24, 330), (-12, 330), (12, 330), (24, 330)):
        k.flood(AX + x, -112, 0.6, p)
    for x in (-5, 5):
        k.flood(AX + x, WALLY + 0.8, BALC + 1.4, 26)
    for x in (-18.7, 18.7):
        k.flood(AX + x, Y0 - 1.4, 16.8, 26)
    for x in (-38, 38):
        k.flood(AX + x, -101, 0.6, 90)
    with s8.coarse(k), k.at(AX):
        for _ in k.mirrored("x"):
            tower(k)
        middle(k)
        statues(k)
        portico(k)
        window(k)
        houses(k)
        hall_roof(k)
        trusses(k)
        hall_walls(k)
        back(k)
        ground_floor(k)
        furniture(k)
        arcade(k)


CUT = [(-19.05, -88.4), (AX - RAD, -88.4), (AX - RAD, -92.2), (AX + RAD, -92.2), (AX + RAD, -88.4), (27.0, -88.4), (27.0, 92.5), (-19.05, 92.5)]

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        kit_module.REFINE[0] = (7.0, 60.0, 0.35, 1)                 # fewer triangles split for the light than in the other models of the group: this one is the largest
        brighten_indoors(Polygon(CUT).buffer(-0.1), 0.12)
        s8.export("keleti_station", build, smallest=0.7, e=E, n=N, front=FRONT, ground=g12.ground("keleti_station"), replaces=["r9906133"], cut=[CUT], rays=(56, 32, 24),
                  info={"name": "Keleti pályaudvar", "name_en": "Keleti railway station", "year": 1884, "architect": "Gyula Rochlitz, János Feketeházy"})
