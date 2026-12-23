"""Nyugati palyaudvar, the western railway station (August de Serres and Eiffel's company, 1874 to 1877). The iron hall can be entered.

Origin: middle of the building's box on the map. x to the right for somebody who stands on Nyugati ter, y towards the tracks, z = 0 is the terrain at the origin.
Dimensions
  outline       OpenStreetMap w24000268 and its parts: hall x -40.0 to 3.7, y -71.8 to 76.7; two front pavilions of 23.6 m; east and west wings
  heights       a camera fitted to photograph 01 (frontal, error 1 to 5 pixels) and lowered by 0.4 m, because the terrain at the front lies below the origin:
                main cornice 15.0, tower eaves 21.8, dome tops 26.9, needles 34.5, apex of the glass gable 22.85, clock 12.9 (radius 0.8), canopy 7.3;
                gable posts every 4.55 m. Published: hall 146 x 42 m and 25 m high (Wikipedia); laser: 23.9 m for the hall and 27.4 m for the domes above the old ground.
  hall          18 frames of 8.24 m, read from the perspective of an inside photograph; glass strip 6 m to each side of the ridge
  east building cornice, windows and roof from a frontal photograph from Eiffel ter
Guessed: walls of the west wing, the back of the pavilions, details of the two small turrets (the eastern one is not on the map but on a photograph).
The glazing of the hall is a see-through grid of bars, so that one can look in and out. The floor, platforms and track beds inside are part of the model (cut=), because
the ground of the city leaves houses out; their heights meet the platforms and tracks of the ground data at the north end.

    python landmarks/nyugati_station.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched, segmental
from kit.kit import polygon, preview
from landmarks import shared_group8 as s8

s8.CLEAR.add("panes")

E, N, FRONT = 1310.67, 1408.33, 229.5
AX = -17.7                                     # middle of the front; the pavilions are mirror images
HX0, HX1, HY0, HY1 = -39.9, 3.7, -71.8, 76.7   # inside of the hall
RX = -18.0                                     # ridge
EAVE = 22.3                                    # from the ridge to the edge of the roof
SLOPE, APEX = 0.376, 22.85
FRAMES = 18
BAY = (HY1 - HY0) / FRAMES
POSTS = [AX + 4.55 * (i - 3.5) for i in range(8)]
SKY = 6.1                                      # half width of the glass strip
SKY0, SKY1 = HY0 + 3 * BAY, HY0 + 17 * BAY
WALL = 7.7                                     # top of the masonry walls of the hall
CLEAR = 13.1                                   # top of the glass above them
UP = 7.0                                       # floor of the upper storey, iron band of the front
CORN, PAR = 13.75, 15.0
TRACKS = (-30.6, -25.6, -9.8, -4.9)
BEDS = ((-32.2, -24.0), (-11.5, -3.3))
BUFFER = -49.2                                 # end of the tracks


def floor(y):
    """Height of concourse and platforms: level with the pavement at the front, with the platforms of the ground data at the north end."""
    return float(np.interp(y, [HY0, -53.0, HY1], [-0.50, 0.42, 0.76]))


def bed(y):
    return float(np.interp(y, [BUFFER, HY1], [-0.02, 0.33]))


def roof(x):
    return APEX - abs(x - RX) * SLOPE


def materials(k):
    k.material("brick", "#87503f", pattern="brick", size=(0.29, 0.08), color2="#c9b8a2", vary=0.11, line=0.012)
    k.material("yellow", "#ae9369", pattern="brick", size=(0.29, 0.08), color2="#8f7c5e", vary=0.12, line=0.011)
    k.material("trim", "#b3a283", rough=0.88, vary=0.12)
    k.material("plinth", "#a79b88", pattern="ashlar", size=(0.95, 0.45), color2="#7f7566", vary=0.08, line=0.012)
    k.material("glass", "#262c30", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.75), color2="#4d3527", line=0.07, lit=0.45)
    k.material("door", "#53372a", rough=0.6, pattern="panes", size=(0.6, 1.1), color2="#3a251b", line=0.06, vary=0.05)
    k.material("iron", "#557382", rough=0.55, vary=0.05)
    k.material("dark", "#3d4d59", rough=0.55, vary=0.05)
    k.material("lace", "#516f7e", rough=0.6, pattern="lattice", size=(0.42, 0.42), line=0.13)
    k.material("girder", "#3d4d59", rough=0.6, pattern="lattice", size=(0.75, 0.75), line=0.17)
    k.material("grid", "#586f7b", rough=0.5, pattern="lattice", size=(0.91, 1.25), line=0.075)
    k.material("panes", "#1f2624", rough=0.08, kind="window", pattern="panes", size=(0.91, 1.25), color2="#55707e", line=0.075, lit=0.0)      # the glass gables from outside; dark at night, because a lit window has only one, much too bright, strength
    k.material("sky", "#8b989c", rough=0.4, pattern="lattice", size=(0.62, 2.1), line=0.06)
    k.material("zinc", "#969ea1", rough=0.5, metal=0.25, pattern="seams", size=(0.62, 2.4), vary=0.06, line=0.03)
    k.material("slate", "#5b585c", rough=0.7, pattern="scales", size=(0.32, 0.26), vary=0.1)
    k.material("dome", "#4e5457", rough=0.5, metal=0.2, pattern="seams", size=(0.5, 1.4), vary=0.07, line=0.03)
    k.material("rib", "#b3babb", rough=0.5, metal=0.2, vary=0.05)
    k.material("wood", "#8d6c49", rough=0.8, pattern="planks", size=(3.0, 0.24), color2="#4f3a26", vary=0.12, line=0.02)
    k.material("beam", "#6f5338", rough=0.8, vary=0.08)
    k.material("cream", "#d8cfb9", rough=0.9, vary=0.07)
    k.material("floor", "#6d6b69", rough=0.9, vary=0.1)
    k.material("edge", "#a9a59b", rough=0.85, pattern="paving", size=(1.0, 0.5), color2="#86827a", vary=0.06)
    k.material("ballast", "#7a7166", rough=1.0, vary=0.18)
    k.material("sleeper", "#7a7166", rough=1.0, pattern="bands", size=(0.38, 0.25), color2="#5b5148", vary=0.12)
    k.material("steel", "#8d8a86", rough=0.35, metal=0.8, vary=0.05)
    k.material("face", "#ece9dd", rough=0.5, vary=0.02)
    k.material("black", "#22211f", rough=0.6, vary=0.03)
    k.material("blue", "#1f4d9c", rough=0.5, vary=0.03)
    k.material("board", "#2f74c9", kind="light", lit=0.35)
    k.material("board2", "#2f9a55", kind="light", lit=0.35)
    k.material("red", "#b5302a", rough=0.6, vary=0.05)
    k.material("green", "#5d7a3c", rough=0.95, vary=0.2)
    k.material("lantern", "#ffe9c4", kind="light", lit=1.0)


def both(k, pts):
    """A thin sheet that is seen from both sides."""
    s8.sheet(k, pts)


def upright(k, x0, x1, z0, z1, y=0.0, mat="lace"):
    """Standing sheet of a pattern with holes, seen from both sides."""
    if (x1 - x0) * (z1 - z0) < k.min * 2:
        return
    with k.use(mat):
        both(k, [[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]])


# ---- pavilions ---------------------------------------------------------------------------------------------------------------------------

def strip(k, x, w=0.62, z0=0.15, z1=CORN - 0.05):
    """Blue iron pilaster on the brick corners."""
    with k.use("iron"):
        for a, b in ((z0, UP - 0.55), (UP + 0.1, z1)):
            s8.block(k, x - w / 2, x + w / 2, a, b, 0.12)
            s8.block(k, x - w / 2 - 0.08, x + w / 2 + 0.08, b - 0.5, b, 0.3)
            s8.block(k, x - w / 2 - 0.06, x + w / 2 + 0.06, a, a + 0.35, 0.24)
            if k.lod == 0:
                for s in (-1, 1):
                    s8.block(k, x + s * w * 0.42 - 0.05, x + s * w * 0.42 + 0.05, a + 0.35, b - 0.5, 0.18)


def tower_face(k, L, low=True):
    """One brick bay with four windows one above the other."""
    c = L / 2
    ops = ([rect(c, 0.35, 1.25, 2.35), rect(c, 3.86, 1.15, 1.8)] if low else []) + [rect(c, 7.8, 1.15, 2.03), arched(c, 10.86, 1.15, 2.25)]
    z0 = -1.8 if low else 5.0
    with k.use("yellow"):
        k.wall(L, CORN - z0, ops, 0.3, 0, z0, frame=None)
    with k.use("trim"):
        for o in ops:
            s8.frame(k, o, 0.2, 0.08)
            x0, a, x1, b = o[0].bounds
            s8.sill(k, c, a, x1 - x0 + 0.5, 0.2, 0.16)
        s8.hood(k, c, 9.95, 1.9, "flat", 0.22, 0.18)
        if low:
            s8.hood(k, c, 2.95, 2.0, "flat", 0.26, 0.2); s8.hood(k, c, 5.85, 1.9, "flat", 0.22, 0.18)
    if L > 4.4:
        with k.use("brick"):
            for s in (-1, 1):
                for a, b in (((0.6, 6.2),) if low else ()) + ((7.6, 12.9),):
                    m = c + s * 1.38
                    s8.block(k, m - 0.36, m + 0.36, a, b, 0.05)
    for x in (0.4, L - 0.4) if L > 4.4 else (0.36, L - 0.36):
        strip(k, x, z0=0.15 if low else 7.1)


def middle(k, L):
    """Three doors below, three arches of the open loggia above."""
    xs = [L / 2 + 3.69 * i for i in (-1, 0, 1)]
    doors = [rect(x, 0.05, 2.3, 2.65, "door") for x in xs]
    lights = [rect(x, 3.3, 2.3, 2.3) for x in xs]
    arches = [segmental(x, UP, 2.95, 5.4, 1.15, "open") for x in xs]
    with k.use("yellow"):
        k.wall(L, UP + 1.8, doors + lights, 0.4, 0, -1.8)
        k.wall(L, CORN - UP, arches, 0.55, 0, UP)
    with k.use("trim"):
        for o in lights:
            s8.frame(k, o, 0.2, 0.08); s8.sill(k, (o[0].bounds[0] + o[0].bounds[2]) / 2, 3.3, 2.8, 0.25, 0.2)
        for o in arches:
            s8.frame(k, (o[0].intersection(s8.box_poly(-1, 11.2, 99, 99)),), 0.42, 0.1)
        for x in (xs[0] - 1.84, xs[0] + 1.845, xs[1] + 1.845, xs[2] + 1.84):
            s8.block(k, x - 0.44, x + 0.44, 10.9, 11.2, 0.14)
        for x in xs:
            s8.hood(k, x, 2.85, 2.9, "flat", 0.3, 0.25)
    with k.use("brick"):
        s8.block(k, 0.1, L - 0.1, 12.95, CORN, 0.05)
    # the room behind the arches
    d = 2.9
    with k.use("cream"):
        with k.at(0, d, 0):
            k.wall(L, CORN - UP, [rect(x, UP + 0.05, 1.5, 3.6) for x in xs], 0.25, 0, UP)
        for x, s in ((0, 1), (L, -1)):
            q = [[x, 0.5, UP], [x, d, UP], [x, d, CORN - 0.4], [x, 0.5, CORN - 0.4]]
            k.face(q if s > 0 else q[::-1])
        k.flat([(0, 0.5), (L, 0.5), (L, d), (0, d)], CORN - 0.4, up=False)
    with k.use("floor"):
        k.flat([(0, 0.0), (L, 0.0), (L, d), (0, d)], UP + 0.01)
    for x in xs:
        with k.use("iron"):
            k.cylinder(0.075, 4.6, x, 0.28, UP, 6)
            if k.lod == 0:
                for s in (-1, 1):
                    k.tube([(x, 0.28, 10.4), (x + s * 0.3, 0.28, 11.1), (x + s * 0.75, 0.28, 11.55), (x + s * 1.4, 0.28, 11.6)], 0.05, 4, caps=False)
            k.box(2.95, 0.12, 0.1, x, 0.25, UP + 1.0)
        upright(k, x - 1.47, x + 1.47, UP + 0.05, UP + 1.0, 0.25)


def tower(k, x, y):
    with k.at(x, y):
        r = 2.53
        o = [(r * 1.0824 * math.cos(math.radians(22.5 + 45 * i)), r * 1.0824 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
        w = 2 * r * math.tan(math.radians(22.5))
        for _ in k.ring(8, r):
            with k.at(-w / 2):
                a = arched(w / 2, 18.0, 0.85, 2.4)
                with k.use("yellow"):
                    k.wall(w, 7.0, [a], 0.22, 0, PAR - 0.6)
                with k.use("trim"):
                    s8.frame(k, a, 0.16, 0.07); s8.sill(k, w / 2, 18.0, 1.3, 0.16, 0.16)
                with k.use("iron"):
                    s8.block(k, 0.02, 0.2, 15.2, 20.8, 0.1); s8.block(k, w - 0.2, w - 0.02, 15.2, 20.8, 0.1)
        with k.use("trim"):
            k.cornice(o, 0.45, 0.8, z=21.0, closed=True, kind="simple")
            k.lathe([(2.75, 21.8), (2.6, 22.1), (2.5, 22.45)], 8, a0=22.5, a1=382.5)
        if k.lod == 0:
            with k.use("rib"):
                for p in o:
                    k.lathe([(0.12, 0), (0.2, 0.25), (0.06, 0.5), (0.14, 0.7), (0, 0.95)], 5, p[0] * 1.06, p[1] * 1.06, 21.8)
        with k.use("dome"):
            k.dome(2.42, 4.4, z=22.45, n=16, rows=6, ribs=8, rib=(0.24, 0.13), rib_mat="rib")
        with k.use("rib"):
            if k.lod == 0:
                for _ in k.ring(8, 2.32, 22.5):
                    with k.at(0, 0, 22.5):
                        s8.relief(k, [(-0.42, 0), (0.42, 0), (0.42, 0.55), (0.16, 0.95), (0.1, 1.45), (-0.1, 1.45), (-0.16, 0.95), (-0.42, 0.55)], 0.2)
            k.lathe([(0.5, 26.75), (0.3, 27.1), (0.42, 27.45), (0.16, 27.8), (0.3, 28.1), (0.12, 28.5), (0.09, 31.0), (0.035, 34.5)], 6)


def pavilion(k):
    """The right one; x counts from the middle of the hall front."""
    x0, x1, x2, x3, x4 = 19.8, 26.0, 37.2, 43.35, 41.1
    y0, ym, y1, y2 = -76.35, -75.75, -69.4, -55.6
    with k.along((x0, y0), (x1, y0)) as L:
        tower_face(k, L)
    with k.along((x1, ym), (x2, ym)) as L:
        middle(k, L)
        with k.use("plinth"):                                          # steps to the doors, which lie half a metre above the pavement (number and depth guessed)
            for i in range(3):
                k.box(L - 0.6, 0.7 + 0.36 * i, 1.5 - 0.19 * i, L / 2, -(0.7 + 0.36 * i) / 2, -1.46)
    with k.along((x2, y0), (x3, y0)) as L:
        tower_face(k, L)
    with k.use("yellow"):
        for a, b in (((x1, y0), (x1, ym)), ((x2, ym), (x2, y0))):
            with k.along(a, b) as L:
                k.wall(L, CORN + 1.8, (), 0.2, 0, -1.8)
    with k.along((x3, y0), (x3, y1)) as L:
        tower_face(k, L)
    with k.along((x3, y1), (x4, y1)) as L, k.use("yellow"):
        k.wall(L, CORN + 1.8, (), 0.2, 0, -1.8)
    L = (y2 - y1) / 3
    for i in range(3):
        with k.along((x4, y1 + i * L), (x4, y1 + (i + 1) * L)):
            tower_face(k, L)
    with k.along((x4, y2), (x0 + 1.7, y2)) as L:                    # back, above the low wings
        xs = [L * (i + 0.5) / 4 for i in range(4)]
        ops = [rect(x, 9.6, 1.3, 2.4) for x in xs]
        with k.use("yellow"):
            k.wall(L, CORN + 1.8, ops, 0.25, 0, -1.8)
        with k.use("trim"):
            for o in ops:
                s8.frame(k, o, 0.18, 0.08)
    with k.use("cream"):                                             # pier inside the hall where this wall meets it
        k.box(0.95, 0.6, CLEAR + 2.2, x0 + 2.05, y2 - 0.1, -1.0)
        with k.along((x0 + 2.2, HY0), (x0, HY0)) as L:               # and the piece of wall beside the glass gable, seen from inside
            k.wall(L, CLEAR + 2.2, (), 0.2, 0, -1.0)
    with k.along((x0, HY0), (x0, y0)) as L:                          # beside the glass gable
        tower_face(k, L)
    out = [(x0, HY0), (x0, y0), (x1, y0), (x1, ym), (x2, ym), (x2, y0), (x3, y0), (x3, y1), (x4, y1), (x4, y2), (x0 + 1.7, y2)]
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.04), (0.12, 0.3), (0.3, 0.42), (0.34, 0.55), (0, 0.6)], out, z=UP - 0.55)
        k.cornice(out, 0.85, PAR - CORN, z=CORN)
        s8.modillions(k, out, 0.8, 0.22, 0.5, 0.36, CORN + 0.12, inset=0.3)
    with k.use("plinth"):
        k.sweep([(0, 0), (0.16, 0), (0.16, 1.85), (0.0, 2.0)], out, z=-1.9)
    # parapet: pedestals with urns and iron railing between them
    ins = [(x0 + 0.1, HY0), (x0 + 0.1, y0 + 0.1), (x1, y0 + 0.1), (x2, y0 + 0.1), (x3 - 0.1, y0 + 0.1), (x3 - 0.1, y1), (x4 - 0.1, y1), (x4 - 0.1, y2 - 0.1), (x0 + 1.8, y2 - 0.1)]
    with k.use("yellow"):
        k.prism([(x0 - 0.3, HY0), (x0 - 0.3, y0 - 0.3), (x3 + 0.3, y0 - 0.3), (x3 + 0.3, y1), (x4 + 0.3, y1), (x4 + 0.3, y2 + 0.3), (x0 + 1.4, y2 + 0.3), (x0 + 1.4, HY0)], PAR - 0.05, PAR + 0.3)
        for x, y in ((x0 + 0.5, y0 + 0.4), (x1 - 0.5, y0 + 0.4), (x2 + 0.5, y0 + 0.4), (x3 - 0.5, y0 + 0.4), (x3 - 0.5, y1 - 0.5), (x4 - 0.5, y2 - 0.5), (x0 + 2.2, y2 - 0.5), (x0 + 0.5, HY0 - 0.4)):
            k.box(0.95, 0.95, 1.75, x, y, PAR + 0.3)
            with k.use("trim"):
                k.box(1.12, 1.12, 0.16, x, y, PAR + 2.05, bottom=True)
                s8.urn(k, 1.5, x, y, PAR + 2.2, 6)
    for a, b in zip(ins[:-1], ins[1:]):
        with k.along(a, b) as L:
            upright(k, 0, L, PAR + 0.35, PAR + 1.25, 0.3, "girder")
            with k.use("dark"):
                k.box(L, 0.16, 0.14, L / 2, 0.3, PAR + 1.22, bottom=True)
                if k.lod == 0:
                    m = max(1, round(L / 1.1))
                    for i in range(m):
                        k.box(0.2, 0.14, 0.32, L * (i + 0.5) / m, 0.3, PAR + 1.36)
    for x in (23.7, 39.6):
        tower(k, x, -72.3)
    # convex roof with clock gable, round dormers and chimneys
    cx = (x1 + x2) / 2
    with k.use("slate"):
        s8.mansard(k, (x0 + 1.6, -74.6, x4 - 0.3, y2 - 1.2), (cx - 2.4, -68.2, cx + 2.4, -62.2), PAR + 0.25, 20.6, 7, 0.75, ribs=True, rib_w=0.5, rib_mat="rib")
    with k.use("rib"):
        k.prism(s8._rect((cx - 2.6, -68.4, cx + 2.6, -62.0)), 20.5, 20.85)
    for a, b in (((cx - 2.5, -68.3), (cx + 2.5, -68.3)), ((cx + 2.5, -68.3), (cx + 2.5, -62.1)), ((cx + 2.5, -62.1), (cx - 2.5, -62.1)), ((cx - 2.5, -62.1), (cx - 2.5, -68.3))):
        with k.along(a, b) as L:
            upright(k, 0, L, 20.85, 21.6, 0, "girder")
    with k.at(cx, -75.5, PAR + 0.25):
        with k.use("trim"):
            k.box(3.0, 2.6, 3.0, 0, 1.3)
            k.box(3.4, 2.7, 0.3, 0, 1.3, 3.0, bottom=True)
            s8.relief(k, [(-1.25, 3.3), (1.25, 3.3), (0.8, 4.0), (0.35, 4.6), (-0.35, 4.6), (-0.8, 4.0)], 0.2)
            k.box(2.0, 1.4, 1.3, 0, 0.7, 3.3)
            s8.urn(k, 1.6, 0, 0.3, 4.6)
            for s in (-1, 1):
                s8.block(k, s * 1.15 - 0.2, s * 1.15 + 0.2, 0, 3.0, 0.16)
                s8.urn(k, 1.2, s * 1.35, 0.4, 3.3)
        clock(k, 0, -0.04, 1.7, 0.62)
    if k.lod < 2:
        for s in (-1, 1):
            with k.at(cx + s * 3.9, -73.7, 16.6), k.use("rib"):
                k.box(1.0, 1.6, 1.1, 0, 0.8)
                s8.relief(k, [(-0.62, 0), (0.62, 0), (0.62, 0.9), (0.3, 1.35), (0, 1.75), (-0.3, 1.35), (-0.62, 0.9)], 0.12)
                with k.use("glass"):
                    k.face([[0.34 * math.cos(a), -0.14, 0.65 + 0.34 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
    for x, y in ((cx - 1.0, -65.8), (cx + 2.8, -60.4), (cx - 5.6, -61.0)):
        chimney(k, x, y, 17.5, 23.4)


def chimney(k, x, y, z0, z1, w=2.4, d=1.1):
    with k.use("yellow"):
        k.box(w, d, z1 - z0, x, y, z0)
    with k.use("trim"):
        k.box(w + 0.3, d + 0.3, 0.25, x, y, z1 - 0.7, bottom=True); k.box(w + 0.35, d + 0.35, 0.3, x, y, z1 - 0.2, bottom=True)


def clock(k, x, y, z, r):
    """Dial that looks to -y."""
    n = k.seg(20, 8)
    c = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    with k.use("black"):
        s8.relief(k, [(x + r * 1.18 * p, z + r * 1.18 * q) for p, q in c], 0.12, y)
    with k.use("face"):
        k.face([[x + r * p, y - 0.13, z + r * q] for p, q in c]); k.face([[x + r * 1.18 * p, y + 0.02, z + r * 1.18 * q] for p, q in c][::-1])
    if k.lod == 0:
        with k.use("black"), k.at(x, y - 0.14, z):
            for i in range(12):
                with k.at(pitch=0, roll=0):
                    a = math.radians(30 * i)
                    p, q = math.sin(a), math.cos(a)
                    u, v = 0.045 * r * q, -0.045 * r * p
                    k.face([[p * r * 0.78 - u, 0, q * r * 0.78 - v], [p * r * 0.78 + u, 0, q * r * 0.78 + v], [p * r * 0.94 + u, 0, q * r * 0.94 + v], [p * r * 0.94 - u, 0, q * r * 0.94 - v]][::-1])
            for a, l in ((math.radians(300), 0.5), (math.radians(60), 0.76)):                                    # ten past ten
                p, q = math.sin(a), math.cos(a)
                u, v = 0.05 * r * q, -0.05 * r * p
                k.face([[-u, 0, -v], [u, 0, v], [p * l * r + u, 0, q * l * r + v], [p * l * r - u, 0, q * l * r - v]][::-1])


# ---- the hall ----------------------------------------------------------------------------------------------------------------------------

CLEAR_PANE = 47 / 255                          # number of a window without a curtain


def gable(k, y, z0, x0, x1):
    """Glass from z0 up to the roof. From outside dark reflecting panes (photographs 01, 02, 08), from inside only the bars: each side is a sheet of its own."""
    top = lambda x: roof(x) - 0.45
    xs = [x0, RX, x1]
    out = -1 if y == HY0 else 1
    for a, b in zip(xs[:-1], xs[1:]):
        q = [[a, y, z0], [b, y, z0], [b, y, top(b)], [a, y, top(a)]]
        uv = [[p[0] - x0, p[2] - z0] for p in q]
        for mat, turned in (("panes", out > 0), ("grid", out < 0)):
            o = [3, 2, 1, 0] if turned else [0, 1, 2, 3]
            with k.use(mat):
                k.mesh([q[i] for i in o], [[0, 1, 2], [0, 2, 3]], uv=[uv[i] for i in o], aux=CLEAR_PANE)


def hall_front(k):
    x0, x1 = AX - 19.8, AX + 19.8
    y = HY0
    gable(k, y, UP + 0.2, x0, x1)
    edges = [x0, *POSTS, x1]
    gates = (3, 4, 5)
    for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):            # lower part: the three middle bays are open gates
        z = floor(HY0)
        if i in gates:
            upright(k, a, b, 3.6, UP - 0.7, y, "grid")
            with k.use("dark"):
                k.box(b - a, 0.2, 0.25, (a + b) / 2, y, 3.5, bottom=True)
                for x, s in ((a + 0.2, 1), (b - 0.2, -1)):               # leaves of the gate, folded back
                    k.box(0.08, 2.0, 3.6, x, y + 1.1, z)
        else:
            upright(k, a, b, z + 0.9, UP - 0.7, y, "grid")
            with k.use("plinth"):
                k.box(b - a, 0.4, 2.2, (a + b) / 2, y, z - 1.3)
            with k.use("dark"):
                k.box(b - a, 0.16, 0.16, (a + b) / 2, y, 3.55, bottom=True)
    with k.use("iron"):
        for x in POSTS:
            k.box(0.3, 0.42, roof(x) - 0.4 + 1.5, x, y - 0.05, -1.5)
            if k.lod == 0:
                for z in (4.6, roof(x) - 1.7):
                    k.box(0.5, 0.6, 0.22, x, y - 0.05, z, bottom=True); k.box(0.42, 0.52, 0.3, x, y - 0.05, z - 0.45, bottom=True)
        k.box(x1 - x0, 0.5, 0.9, AX, y, UP - 0.7, bottom=True)
        if k.lod == 0:
            for a, b in zip(edges[:-1], edges[1:]):                   # bars between the panes stand out a little
                m = 5
                for i in range(1, m):
                    x = a + (b - a) * i / m
                    k.box(0.07, 0.12, roof(x) - 0.5 - UP - 0.2, x, y - 0.06, UP + 0.2, top=False)
    clock(k, AX, y - 0.42, 12.93, 0.82)
    with k.use("iron"):
        k.box(0.25, 0.5, 0.25, AX, y - 0.2, 12.8, bottom=True)
    # edge of the roof with consoles, knobs and the finial
    for s in (-1, 1):
        a, b = (RX + s * EAVE, roof(RX + EAVE)), (RX, APEX)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for yy, d in ((y - 0.55, 1.5),):
            with k.use("zinc"):
                k.beam((a[0], yy, a[1] + 0.02), (b[0], yy, b[1] + 0.02), d, 0.3, caps=False)
            with k.use("iron"):
                k.beam((a[0], yy - d / 2 + 0.05, a[1] - 0.2), (b[0], yy - d / 2 + 0.05, b[1] - 0.2), 0.14, 0.5, caps=False)
        m = 14
        for i in range(m):
            t = (i + 0.5) / m
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if k.lod == 0:
                with k.use("iron"):
                    k.box(0.16, 1.1, 0.45, x, y - 0.6, z - 0.62, bottom=True)
                    k.box(0.16, 1.1, 0.45, x - s * 0.8, y - 0.6, z - 0.62 + 0.8 * SLOPE, bottom=True)
                with k.use("rib"):
                    k.lathe([(0.16, 0), (0.07, 0.2), (0.17, 0.36), (0, 0.55)], 5, x, y - 1.2, z + 0.12)
    with k.use("iron"):
        k.lathe([(0.95, APEX - 0.3), (0.75, APEX + 0.5), (0.5, APEX + 0.7), (0.42, APEX + 1.6), (0.6, APEX + 1.8), (0.25, APEX + 2.1), (0.36, APEX + 2.5), (0.0, APEX + 3.15)], 8, RX, y - 0.9, 0, crease=30)


def canopy(k):
    """Iron arcade over the pavement in front of the gable."""
    y, x0, x1 = -75.95, AX - 19.7, AX + 19.7
    edges = [x0, *POSTS, x1]
    zs, zt = 4.55, UP + 0.1
    for a, b in zip(edges[:-1], edges[1:]):
        w = b - a
        r = 1.25 * min(1, w / 4.4)
        arc = [(a + 0.12 + (w - 0.24) * (0.5 - 0.5 * math.cos(t)), zs + r * math.sin(t) ** 0.8) for t in np.linspace(0, math.pi, k.seg(10, 4) + 1)]
        with k.use("lace"):
            if k.lod < 2:
                p = [(a, zt), (a, zs)] + arc + [(b, zs), (b, zt)]
                for i in range(len(arc) - 1):
                    (xa, za), (xb, zb) = arc[i], arc[i + 1]
                    both(k, [[xa, y, za], [xb, y, zb], [xb, y, zt], [xa, y, zt]])
        if k.lod < 2:
            with k.use("iron"):
                k.tube([(x, y, z) for x, z in arc], 0.09, 4, caps=False)
    with k.use("iron"):
        k.box(x1 - x0, 0.34, 0.24, AX, y, zt, bottom=True)
        k.box(x1 - x0, 0.12, 0.1, AX, y, 5.95, bottom=True)
        for x in POSTS:
            k.lathe([(0.3, -1.6), (0.3, 0.25), (0.2, 0.35), (0.22, 0.6), (0.13, 0.75), (0.105, 3.9), (0.16, 3.98), (0.12, 4.1), (0.27, 4.5), (0.27, 4.6)], 8, x, y, 0, crease=50)
            k.beam((x, y, 5.95), (x, HY0, 5.95), 0.12, 0.18, caps=False)
            if k.lod == 0:
                with k.use("iron"):                                     # shells on the edge above the columns
                    k.face([[x + 0.32 * math.cos(t), y - 0.12, zt + 0.24 + 0.62 * math.sin(t)] for t in np.linspace(0, math.pi, 8)])
                    k.face([[x + 0.32 * math.cos(t), y - 0.02, zt + 0.24 + 0.62 * math.sin(t)] for t in np.linspace(0, math.pi, 8)][::-1])
    upright(k, x0, x1, zt + 0.24, zt + 0.62, y - 0.05, "lace")
    with k.use("wood"):
        k.flat(s8._rect((x0, y, x1, HY0)), zt + 0.02, up=False)
    with k.use("zinc"):
        k.flat(s8._rect((x0, y, x1, HY0)), zt + 0.05)
    for i in range(0, 8, 2):
        with k.use("lantern"), k.nocollide():
            k.lathe([(0.12, 0), (0.22, 0.3), (0.1, 0.5)], 6, POSTS[i] + 2.27, -74.0, 5.5)
        k.lamp(POSTS[i] + 2.27, -74.0, 5.2, 11)


def hall_roof(k):
    ends = (HY0 - 1.1, HY1 + 0.6)
    drop = 0.32
    for s in (-1, 1):
        e, q = RX + s * EAVE, RX + s * SKY
        def slab(xa, xb, y0, y1):
            for z, mat, up in ((0, "zinc", True), (-drop, "wood", False)):
                p = [[xa, y0, roof(xa) + z], [xb, y0, roof(xb) + z], [xb, y1, roof(xb) + z], [xa, y1, roof(xa) + z]]
                if (s > 0) == up:
                    p = p[::-1]
                with k.use(mat):
                    # seams and planks: u along the hall for the planks, down the slope for the seams
                    run = [math.hypot(1, SLOPE) * abs(c[0] - RX) for c in p]
                    k.face(p, uv=[[c[1], r] for c, r in zip(p, run)])
        slab(e, q, *ends)
        slab(q, RX, ends[0], SKY0); slab(q, RX, SKY1, ends[1])
        with k.use("rib"):                                             # verges
            for y, turn in zip(ends, (1, -1)):
                p = [[e, y, roof(e) - drop], [RX, y, APEX - drop], [RX, y, APEX], [e, y, roof(e)]]
                k.face(p if s * turn < 0 else p[::-1])
        lift = 0.55
        with k.use("sky"):
            both(k, [[q, SKY0, roof(q) + lift], [RX, SKY0, APEX + lift], [RX, SKY1, APEX + lift], [q, SKY1, roof(q) + lift]])
        with k.use("rib"):
            for y in (SKY0, SKY1):
                both(k, [[q, y, roof(q) - drop], [RX, y, APEX - drop], [RX, y, APEX + lift], [q, y, roof(q) + lift]])
            both(k, [[q, SKY0, roof(q) - drop], [q, SKY1, roof(q) - drop], [q, SKY1, roof(q) + lift], [q, SKY0, roof(q) + lift]])
        with k.use("iron"):                                            # gutter
            k.beam((e, ends[0], roof(e) - 0.2), (e, ends[1], roof(e) - 0.2), 0.4, 0.45)
    if k.lod < 2:
        with k.use("rib"):
            k.beam((RX, SKY0, APEX + 0.6), (RX, SKY1, APEX + 0.6), 0.5, 0.16)
            for s in (-1, 1):
                if k.lod == 0:
                    for i in range(1, 14):
                        y = SKY0 + (SKY1 - SKY0) * i / 14
                        k.beam((RX + s * SKY, y, roof(RX + SKY) + 0.56), (RX, y, APEX + 0.56), 0.16, 0.12, caps=False)


def trusses(k):
    """Rafters of lattice iron with tie rods, purlins along the hall, columns with openwork brackets."""
    if k.lod == 2:
        return
    zc = lambda x: roof(x) - 0.34
    half = HX1 - RX
    for i in range(1, FRAMES):
        y = HY0 + i * BAY
        for s in (-1, 1):
            e = RX + s * half
            with k.use("girder"):
                both(k, [[e, y, zc(e) - 0.95], [RX, y, zc(RX) - 0.95], [RX, y, zc(RX)], [e, y, zc(e)]])
            with k.use("dark"):
                k.beam((e, y, zc(e) - 0.95), (RX, y, zc(RX) - 0.95), 0.2, 0.12, caps=False)
                if k.lod == 0:
                    n, m = (RX + s * 9.6, y, 15.9), (RX + s * half / 2, y, zc(RX + half / 2) - 0.95)
                    k.beam(n, m, 0.14, 0.14, caps=False)
            if k.lod == 0:
                with k.use("iron"), k.nocollide():
                    k.tube([(e, y, 13.3), n], 0.045, 4, caps=False); k.tube([n, (RX, y, zc(RX) - 1.0)], 0.04, 4, caps=False)
                    k.tube([n, (RX, y, 16.1)], 0.045, 4, caps=False)
    for s in (-1, 1):
        for d in (4.2, 8.4, 12.6, 16.8):
            x = RX + s * d
            with k.use("girder"):
                both(k, [[x, HY0, zc(x) - 0.6], [x, HY1, zc(x) - 0.6], [x, HY1, zc(x)], [x, HY0, zc(x)]])
            with k.use("dark"):
                k.beam((x, HY0, zc(x) - 0.6), (x, HY1, zc(x) - 0.6), 0.12, 0.08, caps=False)
        if k.lod == 0:
            with k.use("beam"):
                for j in range(int((HY1 - HY0) / 2.75)):
                    y = HY0 + 1.37 + 2.75 * j
                    a, b = (RX + s * half), RX + s * (SKY if SKY0 < y < SKY1 else 0.0)
                    k.beam((a, y, zc(a) - 0.06), (b, y, zc(b) - 0.06), 0.14, 0.18, caps=False)
    for i in range(0, FRAMES + 1):
        y = min(max(HY0 + i * BAY, HY0 + 0.3), HY1 - 0.3)
        for s in (-1, 1):
            x = (HX0 + 0.32) if s < 0 else (HX1 - 0.32)
            f = floor(y)
            with k.use("iron"):
                k.lathe([(0.36, f - 0.6), (0.36, f + 0.6), (0.22, f + 0.9), (0.18, WALL - 0.6), (0.38, WALL), (0.38, WALL + 0.15), (0.19, WALL + 0.4), (0.17, 13.2)], 6, x, y, 0, crease=50)
            if 0 < i < FRAMES:
                with k.use("lace"):                                     # openwork bracket below the rafter
                    t = np.linspace(0, math.pi / 2, k.seg(8, 3) + 1)
                    R = 4.4
                    arc = [(x - s * (R - R * math.cos(a)), 9.0 + (R + 0.35) * math.sin(a)) for a in t]
                    for (xa, za), (xb, zb) in zip(arc[:-1], arc[1:]):
                        both(k, [[xa, y, za], [xb, y, zb], [xb, y, zc(xb) - 0.9], [xa, y, zc(xa) - 0.9]])
                with k.use("iron"):
                    k.tube([(p, y, q) for p, q in arc], 0.07, 4, caps=False)


def hall_walls(k):
    for s in (-1, 1):
        x = HX0 if s < 0 else HX1
        a, b = ((x, HY0), (x, HY1)) if s < 0 else ((x, HY1), (x, HY0))
        with k.along(a, b) as L:
            at = lambda y: y - HY0 if s < 0 else HY1 - y                 # position along the wall
            low, high = [], []
            for i in range(FRAMES):
                ym = HY0 + (i + 0.5) * BAY
                for j in (-1, 1):
                    y = ym + j * 1.95
                    f = floor(y)
                    if (i + (j > 0)) % 2 == 0:
                        low.append(rect(at(y), f - 0.02, 2.2, 3.7, "door"))
                    else:
                        low.append(rect(at(y), f + 1.25, 2.1, 2.5))
                    if i < 2:
                        high.append(rect(at(y), 8.9, 2.0, 2.7))
            with k.use("cream"):
                k.wall(L, WALL + 1.2, low, 0.22, 0, -1.2)
                x2 = at(HY0 + 2 * BAY)
                k.wall(2 * BAY, CLEAR - WALL + 1.25, [(o[0], *o[1:]) for o in high], 0.25, min(at(HY0), x2), WALL)
                if k.lod < 2:
                    k.sweep([(0, 0), (0.1, 0.04), (0.14, 0.3), (0.36, 0.42), (0.4, 0.58), (0, 0.62)], [(0, 0), (L, 0)], z=WALL - 0.55)
                    k.sweep([(0, 0), (0.12, 0.03), (0.16, 0.14), (0, 0.18)], [(0, 0), (L, 0)], z=5.2)
                for o in low + high:
                    s8.frame(k, o, 0.24, 0.1)
                    x0, z0, x1, z1 = o[0].bounds
                    s8.hood(k, (x0 + x1) / 2, z1 + 0.3, x1 - x0 + 0.8, "flat", 0.24, 0.18)
                if k.lod < 2:                                              # top of the wall, seen over the roofs of the wings
                    k.box(L, 0.3, 1.6, L / 2, 0.17, WALL - 1.58)
            # glass above the wall
            g0, g1 = sorted((at(HY0 + 2 * BAY), at(HY1)))
            upright(k, g0, g1, WALL + 0.05, CLEAR, 0.1, "grid")
            with k.use("iron"):
                k.box(g1 - g0, 0.3, 0.25, (g0 + g1) / 2, 0.1, WALL + 0.02)
                k.box(g1 - g0, 0.24, 1.4, (g0 + g1) / 2, 0.1, CLEAR - 0.15, bottom=True)
            if k.lod == 0:
                with k.use("iron"):
                    n = 16 * 3
                    for i in range(n):                                    # arched heads of the lights
                        c, w = g0 + (g1 - g0) * (i + 0.5) / n, (g1 - g0) / n
                        k.tube([(c - w / 2, 0.02, 8.0), (c - w / 2, 0.02, 11.9), (c - w * 0.3, 0.02, 12.6), (c + w * 0.3, 0.02, 12.6), (c + w / 2, 0.02, 11.9)], 0.04, 3, caps=False)
    # girder and glass gable over the open north end
    y = HY1
    gable(k, y, WALL + 0.4, HX0, HX1)
    with k.use("iron"):
        k.box(HX1 - HX0, 0.6, 1.2, (HX0 + HX1) / 2, y, WALL - 0.75, bottom=True)
        for x in [RX + 4.9 * i for i in range(-4, 5)]:
            k.box(0.26, 0.36, roof(x) - 0.5 - WALL - 0.4, x, y, WALL + 0.4)


def ground_floor(k):
    """Concourse, platforms with their edges, track beds, rails, buffers."""
    ys = [HY0, -53.0, BUFFER, -20.0, 10.0, 40.0, HY1]
    def sheet(x0, x1, y0, y1, h, mat, dz=0.0):
        with k.use(mat):
            for a, b in zip(ys[:-1], ys[1:]):
                a, b = max(a, y0), min(b, y1)
                if b > a:
                    k.face([[x0, a, h(a) + dz], [x1, a, h(a) + dz], [x1, b, h(b) + dz], [x0, b, h(b) + dz]])
    sheet(HX0, HX1, HY0, BUFFER, floor, "floor")
    for x0, x1 in ((HX0, BEDS[0][0]), (BEDS[0][1], BEDS[1][0]), (BEDS[1][1], HX1)):
        sheet(x0, x1, BUFFER, HY1, floor, "floor")
    for x0, x1 in BEDS:
        sheet(x0, x1, BUFFER, HY1, bed, "ballast")
        with k.use("edge"):
            for x, s in ((x0, 1), (x1, -1)):
                for a, b in zip(ys[2:-1], ys[3:]):
                    q = [[x, a, bed(a) - 0.3], [x, b, bed(b) - 0.3], [x, b, floor(b)], [x, a, floor(a)]]
                    k.face(q if s > 0 else q[::-1])
                    if k.lod < 2:
                        t = [[x, a, floor(a) + 0.012], [x - s * 0.4, a, floor(a) + 0.012], [x - s * 0.4, b, floor(b) + 0.012], [x, b, floor(b) + 0.012]]
                        k.face(t if s < 0 else t[::-1])
            k.face([[x0, BUFFER, -0.4], [x1, BUFFER, -0.4], [x1, BUFFER, floor(BUFFER)], [x0, BUFFER, floor(BUFFER)]][::-1])
    if k.lod == 2:
        return
    for t in TRACKS:
        sheet(t - 1.3, t + 1.3, BUFFER, HY1, bed, "sleeper", 0.015)
        with k.use("steel"):
            for s in (-1, 1):
                a, b = (t + s * 0.72, BUFFER, bed(BUFFER) + 0.1), (t + s * 0.72, HY1, bed(HY1) + 0.1)
                k.beam(a, b, 0.07, 0.17)
        with k.at(t, BUFFER + 1.2, bed(BUFFER)):                        # buffer stop
            with k.use("dark"):
                for s in (-1, 1):
                    k.beam((s * 0.72, 0, 0.1), (s * 0.72, 0, 1.25), 0.18, 0.18); k.beam((s * 0.72, -1.1, 0.12), (s * 0.72, 0, 1.0), 0.14, 0.14)
            with k.use("red"):
                k.box(2.5, 0.22, 0.4, 0, 0.1, 0.85, bottom=True)
            with k.use("steel"):
                for s in (-1, 1):
                    with k.at(s * 0.86, 0.25, 1.05, pitch=-90):
                        k.cylinder(0.2, 0.35, n=8)


def furniture(k):
    """Boards, signs, planters, bollards, benches and lamps in the hall."""
    if k.lod == 2:
        return
    with k.at(AX, -50.5, floor(-50.5)):
        with k.use("dark"):
            for s in (-1, 1):
                k.box(0.22, 0.22, 2.6, s * 4.2)
            k.box(9.3, 0.4, 3.5, 0, 0, 2.5, bottom=True)
        for (a, b), m in (((-4.55, 0), "board"), ((0, 4.55), "board2")):
            with k.use(m):
                for y, r in ((-0.21, 1), (0.21, -1)):
                    q = [[a, y, 2.65], [b, y, 2.65], [b, y, 5.85], [a, y, 5.85]]
                    k.face(q if r > 0 else q[::-1])
            if k.lod == 0:
                with k.use("face"):                                     # lines of the timetable
                    for i in range(12):
                        z = 5.4 - 0.23 * i
                        k.face([[a + 0.2, -0.215, z], [b - 0.3 - 0.5 * (i % 3), -0.215, z], [b - 0.3 - 0.5 * (i % 3), -0.215, z + 0.09], [a + 0.2, -0.215, z + 0.09]])
    for t in TRACKS:
        with k.at(t, -53.6, floor(-53.6)):
            with k.use("dark"):
                for s in (-1, 1):
                    k.box(0.1, 0.1, 2.3, s * 0.95)
            with k.use("blue"):
                k.box(2.4, 0.3, 1.1, 0, 0, 2.2, bottom=True)
            with k.use("board"):
                k.face([[-0.6, -0.16, 2.35], [1.1, -0.16, 2.35], [1.1, -0.16, 3.15], [-0.6, -0.16, 3.15]])
            with k.use("edge"):
                k.box(2.4, 0.6, 0.45, 0, -0.9)
            if k.lod == 0:
                with k.use("green"):
                    for i in range(3):
                        k.sphere(0.36, -0.75 + 0.75 * i, -0.9, 0.52, 6, 0.8)
        with k.use("iron"):
            for s in (-1, 1):
                k.lathe([(0.13, 0), (0.1, 0.15), (0.09, 0.85), (0.13, 0.92), (0.0, 1.08)], 6, t + s * 1.7, -56.0, floor(-56))
    for x in (-36.4, -17.7, 0.6):
        for y in (-38, -24, -10, 4, 18, 32, 46, 60):
            with k.at(x, y, floor(y)):
                with k.use("beam"):
                    k.box(0.45, 2.0, 0.07, 0, 0, 0.42, bottom=True); k.box(0.07, 2.0, 0.42, 0.24, 0, 0.5, bottom=True)
                with k.use("dark"):
                    for s in (-1, 1):
                        k.box(0.42, 0.07, 0.42, 0, s * 0.85, 0)
    for i in range(1, FRAMES, 2):
        y = HY0 + i * BAY
        for d in (-12.0, 0.0, 12.0):
            z = 13.2 if d else 15.6
            with k.nocollide():
                with k.use("dark"):
                    k.box(0.05, 0.05, 2.6, RX + d, y, z + 0.4)
                with k.use("lantern"):
                    k.lathe([(0.12, -0.25), (0.32, 0.05), (0.1, 0.4)], 8, RX + d, y, z)
            k.lamp(RX + d, y, z - 0.5, 60)
    # iron gallery behind the front
    x0, x1, z, y1 = AX - 19.8, AX + 19.8, UP - 0.35, HY0 + 2.4
    with k.use("iron"):
        k.box(x1 - x0, 2.4, 0.3, AX, HY0 + 1.2, z, bottom=True)
        k.box(x1 - x0, 0.1, 0.1, AX, y1 - 0.05, z + 1.3, bottom=True)
        for x in POSTS:
            k.beam((x, y1 - 0.2, z), (x, HY0, z - 1.8), 0.14, 0.14)
    upright(k, x0, x1, z + 0.3, z + 1.3, y1 - 0.05, "lace")


# ---- wings -------------------------------------------------------------------------------------------------------------------------------

def wing_wall(k, L, n, H=8.1, w=1.95, doors=()):
    """Red brick with yellow piers and tall openings with flat arches."""
    st = L / n
    ops = []
    for i in range(n):
        x = st * (i + 0.5)
        ops += [rect(x, 0.15, w, 2.7, "door") if i in doors else rect(x, 0.75, w, 2.1), segmental(x, 3.3, w, 2.9, 0.4)]
    with k.use("brick"):
        k.wall(L, H + 2.6, ops, 0.3, 0, -2.6)
    with k.use("yellow"):
        for i in range(n + 1):
            x = min(max(st * i, 0.36), L - 0.36)
            s8.block(k, x - 0.36, x + 0.36, 0.5, H - 0.9, 0.12)
    with k.use("trim"):
        for o in ops[1::2]:
            s8.frame(k, o, 0.24, 0.1)
        for i in range(n):
            s8.block(k, st * (i + 0.5) - w / 2 - 0.1, st * (i + 0.5) + w / 2 + 0.1, 2.85, 3.3, 0.1)


def east_wing(k, x0, y0, x1, y1, n, m, doors=()):
    """Low wing with parapet and curved mansard (two of them: beside the front, and at the north end)."""
    H, C = 8.1, 9.0
    P = s8._rect((x0, y0, x1, y1))
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        with k.along(a, b) as L:
            wing_wall(k, L, n if i % 2 == 0 else m, H, doors=doors if i % 2 == 0 else ())
    with k.use("plinth"):
        k.sweep([(0, 0), (0.14, 0), (0.14, 3.05), (0, 3.15)], P, closed=True, z=-2.65)
    with k.use("trim"):
        k.sweep([(0, 0), (0.1, 0.03), (0.12, 0.25), (0, 0.3)], P, closed=True, z=H - 0.95)
        k.cornice(P, 0.6, C - H, z=H, closed=True)
        s8.modillions(k, P, 1.15, 0.26, 0.36, 0.26, H + 0.05, closed=True)
        ins = s8._rect((x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2))
        k.prism(ins, C - 0.05, C + 0.65)
        for i, (a, b) in enumerate(zip(ins, ins[1:] + ins[:1])):
            with k.along(a, b, C + 0.65) as L:
                q = (n if i % 2 == 0 else m) * 2
                if k.lod < 2:
                    for j in range(q):
                        x = L * (j + 0.5) / q
                        s8.relief(k, [(x - 0.34, 0), (x + 0.34, 0), (x + 0.16, 0.3), (x + 0.1, 0.75), (x - 0.1, 0.75), (x - 0.16, 0.3)], 0.12, 0.2) if j % 2 else None
    with k.use("slate"):
        s8.mansard(k, (x0 + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6), (x0 + 5.2, y0 + 4.6, x1 - 5.2, y1 - 4.6), C + 0.5, 13.0, 5, 0.7, ribs=True, rib_w=0.4, rib_mat="rib")
    with k.use("zinc"):
        k.prism(s8._rect((x0 + 5.0, y0 + 4.4, x1 - 5.0, y1 - 4.4)), 12.9, 13.2)
    top = s8._rect((x0 + 5.1, y0 + 4.5, x1 - 5.1, y1 - 4.5))
    for a, b in zip(top, top[1:] + top[:1]):
        with k.along(a, b) as L:
            upright(k, 0, L, 13.2, 13.75, 0, "girder")
    if k.lod < 2:
        for y, yaw in ((y0 + 1.0, 0), (y1 - 1.0, 180)):
            for i in (-1, 0, 1):
                with k.at((x0 + x1) / 2 + i * (x1 - x0) * 0.29, y, 9.9, yaw), k.use("rib"):
                    k.box(0.95, 1.6, 1.0, 0, 0.8)
                    s8.relief(k, [(-0.6, 0), (0.6, 0), (0.6, 0.8), (0.3, 1.2), (0, 1.55), (-0.3, 1.2), (-0.6, 0.8)], 0.12)
                    with k.use("glass"):
                        k.face([[0.32 * math.cos(a), -0.14, 0.6 + 0.32 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
    for s in (-1, 1):
        chimney(k, (x0 + x1) / 2 + s * 8.6, (y0 + y1) / 2, 12.5, 15.2, 1.1, 0.8)


def east_building(k):
    """The old arrivals building that looks to Eiffel ter: seven tall grilled windows, clock gable, curved mansard."""
    x0, y0, x1, y1 = 9.1, -22.1, 29.5, 14.2
    H, C, zr = 12.9, 14.1, 19.4
    def side(L, n, lo):
        st = (L - 6.6) / n
        xs = [3.3 + st * (i + 0.5) for i in range(n)]
        tall = [segmental(x, 4.6, st * 0.72, 6.3, 0.75) for x in xs]
        low = [rect(x, 0.1 + lo, 2.1, 3.0 - lo, "door") for x in xs]
        ends = [o for x in (1.65, L - 1.65) for o in (rect(x, 0.6, 1.1, 2.4), rect(x, 5.0, 1.1, 2.2), arched(x, 8.4, 1.1, 2.2))]
        with k.use("yellow"):
            k.wall(L, H + 3.0, tall + low + ends, 0.4, 0, -3.0)
        with k.use("trim"):
            for o in tall:
                s8.frame(k, (o[0].intersection(s8.box_poly(-1, 9.4, 999, 99)),), 0.4, 0.12)
            for o in ends:
                s8.frame(k, o, 0.18, 0.08)
        with k.use("brick"):
            s8.block(k, 3.25, L - 3.25, 11.45, H - 0.05, 0.06)
        with k.use("dark"):                                              # bars before the tall windows
            if k.lod == 0:
                for x in xs:
                    for j in range(1, 6):
                        k.box(0.06, 0.06, 6.0, x - st * 0.36 + st * 0.72 * j / 6, 0.2, 4.6, top=False)
        for x in (0.4, 2.9, L - 2.9, L - 0.4):
            strip(k, x, 0.5, 0.3, H - 0.05)
    P = s8._rect((x0, y0, x1, y1))
    with k.along(P[1], P[2]) as L:
        side(L, 7, 0.0)
    with k.along(P[0], P[1]) as L:
        side(L, 3, 0.0)
    with k.along(P[2], P[3]) as L:
        side(L, 3, 0.0)
    with k.along(P[3], P[0]) as L, k.use("yellow"):
        k.wall(L, H + 3.0, [rect(L * (i + 0.5) / 7, 9.0, 1.6, 2.4) for i in range(7)], 0.3, 0, -3.0)
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.04), (0.12, 0.3), (0.3, 0.4), (0, 0.45)], P, closed=True, z=3.85)
        k.cornice(P, 0.8, C - H, z=H, closed=True)
        s8.modillions(k, P, 1.0, 0.24, 0.46, 0.32, H + 0.1, closed=True)
        k.prism(s8._rect((x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2)), C - 0.05, C + 0.3)
        for x, y in P:
            q = 1 if x == x0 else -1, 1 if y == y0 else -1
            for a, b in ((0.5, 0.5), (3.0, 0.5), (0.5, 3.0)):
                k.box(0.95, 0.95, 1.5, x + q[0] * a, y + q[1] * b, C + 0.3)
                s8.urn(k, 1.5, x + q[0] * a, y + q[1] * b, C + 1.8)
    for a, b in zip(P, P[1:] + P[:1]):
        with k.along(a, b) as L:
            upright(k, 0, L, C + 0.35, C + 1.15, 0.3, "girder")
            with k.use("dark"):
                k.box(L, 0.16, 0.14, L / 2, 0.3, C + 1.1, bottom=True)
    f, h = (x0 + 1.2, y0 + 1.2, x1 - 1.2, y1 - 1.2), (x0 + 6.6, y0 + 6.6, x1 - 6.6, y1 - 6.6)
    with k.use("slate"):
        s8.mansard(k, f, h, C + 0.25, zr, 7, 0.72, ribs=True, rib_w=0.5, rib_mat="rib")
    with k.use("zinc"):
        k.prism(s8._rect((h[0] - 0.2, h[1] - 0.2, h[2] + 0.2, h[3] + 0.2)), zr - 0.1, zr + 0.25)
    q = s8._rect(h)
    for a, b in zip(q, q[1:] + q[:1]):
        with k.along(a, b) as L:
            upright(k, 0, L, zr + 0.25, zr + 0.95, 0, "girder")
    with k.use("rib"):
        for x, y in q:
            s8.spike(k, 3.2, x, y, zr + 0.2, 0.12)
    ym = (y0 + y1) / 2
    with k.at(x1 - 0.3, ym, C + 0.25, yaw=90):
        with k.use("trim"):
            k.box(4.4, 3.0, 3.0, 0, 1.5); k.box(4.9, 3.1, 0.3, 0, 1.5, 3.0, bottom=True)
            s8.relief(k, [(-2.0, 3.3), (2.0, 3.3), (1.2, 4.1), (0.5, 4.7), (-0.5, 4.7), (-1.2, 4.1)], 0.3)
            k.box(2.6, 1.6, 1.1, 0, 0.8, 3.3)
            for s in (-1, 1):
                s8.block(k, s * 1.6 - 0.28, s * 1.6 + 0.28, 0, 3.0, 0.2); s8.urn(k, 1.3, s * 1.9, 0.4, 3.3)
        clock(k, 0, -0.04, 1.75, 0.8)
    if k.lod < 2:
        for y in (ym - 9.5, ym + 9.5):
            with k.at(x1 - 1.7, y, 15.6, yaw=90), k.use("rib"):
                k.box(1.0, 1.6, 1.1, 0, 0.8)
                s8.relief(k, [(-0.62, 0), (0.62, 0), (0.62, 0.9), (0.3, 1.35), (0, 1.75), (-0.3, 1.35), (-0.62, 0.9)], 0.12)


def low_building(k, x0, y0, x1, y1, z, rise, sides, inner=None):
    """Two storeys of yellow brick between the high parts. sides: which outer walls are seen (0 front, 1 right, 2 back, 3 left)."""
    P = s8._rect((x0, y0, x1, y1))
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        with k.along(a, b) as L, k.use("yellow"):
            ops = []
            if i in sides:
                n = max(1, round(L / 4.2))
                for j in range(n):
                    x = L * (j + 0.5) / n
                    ops += [rect(x, 0.3, 1.9, 2.9, "door" if j % 3 == 1 else "window"), rect(x, 4.4, 1.6, 1.9)]
            k.wall(L, z + 3.0, ops, 0.25, 0, -3.0)
            with k.use("trim"):
                for o in ops:
                    s8.frame(k, o, 0.18, 0.08)
    with k.use("trim"):
        k.cornice(P, 0.4, 0.5, z=z - 0.5, closed=True, kind="simple")
    with k.use("zinc"):
        if rise:
            k.hip_roof(s8._rect((x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4)), rise, z=z)
        else:
            k.flat(s8._rect((x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4)), z)


def shed(k, x0, y0, x1, y1, z, side, n):
    """Iron canopy along a wall. side: +1 the wall is at x0 and the posts at x1, -1 the other way round."""
    a, b = (x0, x1) if side > 0 else (x1, x0)
    with k.use("zinc"):
        p = [[a, y0, z + 0.5], [b, y0, z], [b, y1, z], [a, y1, z + 0.5]]
        k.face(p if side > 0 else p[::-1])
    with k.use("wood"):
        p = [[a, y0, z + 0.35], [b, y0, z - 0.12], [b, y1, z - 0.12], [a, y1, z + 0.35]]
        k.face(p[::-1] if side > 0 else p)
    with k.use("iron"):
        k.beam((b, y0, z - 0.1), (b, y1, z - 0.1), 0.16, 0.3)
        if k.lod < 2:
            for i in range(n + 1):
                y = y0 + 0.3 + (y1 - y0 - 0.6) * i / n
                k.cylinder(0.1, z + 2.6, b - side * 0.2, y, -2.7, 6)
                k.beam((a, y, z + 0.3), (b, y, z - 0.2), 0.1, 0.16, caps=False)
    if k.lod < 2:
        for i, y in enumerate(np.linspace(y0 + 6, y1 - 6, max(2, n // 3))):
            k.lamp((a + b) / 2, y, z - 0.6, 7)


def turret(k, x, y):
    """Small octagonal tower with a ribbed dome on the wings near the north end."""
    with k.at(x, y):
        r = 2.0
        w = 2 * r * math.tan(math.radians(22.5))
        o = [(r * 1.0824 * math.cos(math.radians(22.5 + 45 * i)), r * 1.0824 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
        for i in k.ring(8, r):
            with k.at(-w / 2), k.use("yellow"):
                k.wall(w, 13.6, [arched(w / 2, 9.6, 0.75, 2.3)], 0.2, 0, -1.0)
        with k.use("trim"):
            k.cornice(o, 0.35, 0.5, z=8.4, closed=True, kind="simple"); k.cornice(o, 0.45, 0.6, z=12.4, closed=True, kind="simple")
        with k.use("dome"):
            k.dome(1.95, 3.8, z=13.0, n=16, rows=5, ribs=8, rib=(0.18, 0.1), rib_mat="rib")
        with k.use("rib"):
            k.lathe([(0.4, 16.7), (0.2, 17.1), (0.3, 17.5), (0.1, 17.9), (0.03, 21.5)], 6)


def wings(k):
    east_wing(k, 29.5, -72.3, 61.1, -55.3, 9, 5)
    east_wing(k, 29.5, 49.6, 60.8, 64.1, 9, 4, doors=(3, 4, 5))
    east_building(k)
    low_building(k, 4.0, -55.6, 23.4, -22.0, 7.2, 2.6, ())
    low_building(k, 23.4, -59.0, 29.5, -22.0, 5.2, 0, (1,))
    low_building(k, 3.95, -22.1, 9.2, 14.1, 8.6, 0, ())
    low_building(k, 4.0, 14.0, 23.45, 76.7, 7.2, 2.6, (2,))
    low_building(k, 23.4, 14.1, 29.45, 64.0, 5.2, 0, (1,))
    low_building(k, -54.7, -56.0, -40.2, 27.6, 7.2, 2.4, (3,))
    low_building(k, -59.8, 27.5, -40.2, 41.4, 7.0, 0, (0, 2, 3))
    with k.use("yellow"):
        k.box(11.0, 9.4, 4.4, -46.3, 36.4, 6.8)
    with k.use("trim"):
        k.cornice(s8._rect((-51.8, 31.7, -40.8, 41.1)), 0.4, 0.5, z=10.8, closed=True, kind="simple")
    with k.use("slate"):
        s8.mansard(k, (-51.9, 31.6, -40.7, 41.2), (-49.0, 34.0, -43.6, 38.8), 11.3, 13.8, 4, 0.7, top=True)
    turret(k, -53.1, 42.8)
    turret(k, 17.7, 42.8)
    shed(k, 29.5, -55.2, 32.5, 49.4, 4.1, 1, 24)
    shed(k, -60.5, -56.0, -54.7, 31.4, 4.3, -1, 16)


# ---- everything --------------------------------------------------------------------------------------------------------------------------

def far(k):
    """Level 2: masses only."""
    if True:
        with k.at(AX):
            for _ in k.mirrored("x"):
                with k.use("brick"):
                    k.prism([(19.8, HY0), (19.8, -76.3), (43.3, -76.3), (43.3, -69.4), (41.1, -69.4), (41.1, -55.6), (21.5, -55.6), (21.5, HY0)], -1.5, PAR - 1.0)
                with k.use("trim"):
                    k.prism([(19.3, HY0), (19.3, -76.8), (43.9, -76.8), (43.9, -69.0), (41.6, -69.0), (41.6, -55.1), (21.0, -55.1), (21.0, HY0)], PAR - 1.0, PAR + 0.6)
                with k.use("slate"):
                    s8.mansard(k, (21.4, -74.6, 40.8, -56.8), (29.2, -68.2, 34.0, -62.2), PAR + 0.6, 21.0, 2, 0.75, top=True)
                for x in (23.7, 39.6):
                    with k.use("yellow"):
                        k.lathe([(2.7, PAR), (2.7, 21.8)], 8, x, -72.3, a0=22.5, a1=382.5)
                    with k.use("dome"):
                        k.lathe([(2.6, 21.8), (2.3, 24.0), (1.4, 26.0), (0.25, 27.2), (0.0, 34.5)], 8, x, -72.3)
    hall_roof(k)
    for s in (-1, 1):
        x = HX0 if s < 0 else HX1
        with k.use("cream"):
            both(k, [[x, HY0, -1], [x, HY1, -1], [x, HY1, WALL], [x, HY0, WALL]])
        with k.use("grid"):
            both(k, [[x, HY0, WALL], [x, HY1, WALL], [x, HY1, CLEAR + 1.2], [x, HY0, CLEAR + 1.2]])
    gable(k, HY0, 0, AX - 19.8, AX + 19.8); gable(k, HY1, WALL, HX0, HX1)
    with k.use("iron"):
        k.box(39.4, 4.0, 1.4, AX, -73.9, 5.9, bottom=True)
    ground_floor(k)
    def block(r, z, zr, mat="yellow", b=0.7):
        with k.use(mat):
            k.prism(s8._rect(r), -2.5, z, top=not zr)
        if zr:
            with k.use("slate" if mat == "brick" else "zinc"):
                d = 4.6 if mat == "brick" else 0.49 * min(r[2] - r[0], r[3] - r[1])
                s8.mansard(k, r, (r[0] + d, r[1] + d, r[2] - d, r[3] - d), z, zr, 2, b if mat == "brick" else 0, top=True)
    block((29.5, -72.3, 61.1, -55.3), 9.4, 13.2, "brick"); block((29.5, 49.6, 60.8, 64.1), 9.4, 13.2, "brick"); block((9.1, -22.1, 29.5, 14.2), 14.6, 19.6, "brick")
    block((4.0, -55.6, 23.4, -22.0), 7.2, 9.8); block((4.0, 14.0, 23.45, 76.7), 7.2, 9.8); block((-54.7, -56.0, -40.2, 27.6), 7.2, 9.6)
    block((23.4, -59.0, 32.5, -22.0), 4.8, 0); block((23.4, 14.1, 32.5, 49.6), 4.8, 0); block((-59.8, 27.5, -40.2, 41.4), 7.0, 0); block((-51.8, 31.7, -40.8, 41.1), 11.3, 13.8, "brick")
    for x in (-53.1, 17.7):
        with k.use("yellow"):
            k.lathe([(2.1, -1), (2.1, 13.0)], 6, x, 42.8)
        with k.use("dome"):
            k.lathe([(2.0, 13.0), (1.4, 15.8), (0.2, 17.3), (0, 21.0)], 6, x, 42.8)


def build(k):
    materials(k)
    for x in (AX - 36, AX - 27, AX + 27, AX + 36):
        k.flood(x, -88, 0.5, 260)
    for x in (AX - 14, AX, AX + 14):
        k.flood(x, -84, 5.0, 60)
    if k.lod == 2:
        return far(k)
    with s8.coarse(k):
        with k.at(AX):
            for _ in k.mirrored("x"):
                pavilion(k)
        hall_front(k)
        canopy(k)
        hall_roof(k)
        trusses(k)
        hall_walls(k)
        wings(k)
    ground_floor(k)
    furniture(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("nyugati_station", build, smallest=0.25, e=E, n=N, front=FRONT, replaces=["w24000268", "w1510924479", "w1510924481", "w1510924486", "w1510924487", "w1510924494"],
               cut=[[(HX0, HY0 + 0.3), (HX1, HY0 + 0.3), (HX1, HY1), (HX0, HY1)]],
               rays=(56, 32, 24), info={"name": "Nyugati pályaudvar", "name_en": "Nyugati railway station", "year": 1877, "architect": "August de Serres"})
