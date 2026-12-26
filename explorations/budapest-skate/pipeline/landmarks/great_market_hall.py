"""Great Market Hall (Kozponti Vasarcsarnok), Samu Pecz, 1894 to 1897. The hall can be entered at the front, through the arcades and through the annex at the back.

Origin: middle of the building's box on the map; x to the right for somebody who stands on Fovam ter, y towards the back, z = 0 is the pavement before the main gate.
Dimensions
  outline   OpenStreetMap w24323859: 57.2 m wide (x -28.8 to 28.4), front at y = -91.6, long sides to y = 46, then the annex with its slanting ends to y = 92
  front     two cameras fitted together to photographs 01 and 02 (13 pixels rms; the width of the map gives the scale; both halves of the front came out alike within
            0.2 m), heights enlarged by 4 percent because persons beside the wall came out short:
            string course 6.1, eaves of the wings 10.4, middle block 21.5 wide, shoulders 18.4, attic 24, ornament 28.4, big window 4.95 x 9.3 m,
            wing arches 2.2 wide every 4 m, corner towers 6.0 x 8.2 m, their eaves 14, their roofs 25.2
  sides     a camera fitted to photograph 05: six gables every 21.3 m, the first centre 21.2 m behind the front, 17.2 m wide, 17 m high; windows 3.6 and 2.1 m wide;
            the spacing agrees with the vanishing line of photograph 04
  hall      Wikipedia: main hall 150 m long, front 60 m, 28 m high (that is the top of the front, not the ridge)
  annex     photographs 10 and 11: four arches at the short end, spired piers, roof with a lantern, chimney
Inside, photograph 13 shows a transept: trusses, windows, railing. Guessed: exact place of the gallery and its stairs, rows of the stalls, the ramp to the annex (the ground
falls by 1.9 m to the back), the shops in the arcades, place and height of the chimney.

    python landmarks/great_market_hall.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import kit as kit_module
from kit.kit import preview
from landmarks import shared_group8 as s8
from landmarks import shared_g11 as g
from landmarks.shared_g11 import arch_line, arch_shape, layered, quad, quads, relief, ring, stamp

s8.CLEAR.add("panes")

W = 28.7                                       # half width of the building
F = -91.6                                      # plane of the wings of the front
FB = F - 0.6                                   # plane of the middle block
FT = F - 0.4                                   # plane of the corner towers
A = 10.75                                      # half width of the middle block, and of the nave
T0, TD = 22.6, 8.2                             # inner edge and depth of the corner towers
BACK = F + 7.8                                 # back of the front building
STR = 6.1                                      # string course
EAVE = 10.4
SH = 18.4                                      # shoulders of the middle gable
P0, P, NG, GH = -70.6, 21.3, 6, 8.6            # first gable, spacing, number, half width
END = P0 + P * (NG - 1) + GH + 1.4             # end of the nave
GAL, GFLOOR = 5.55, 0.10                       # gallery and ground floor
LOW = -1.6                                     # floor of the annex
GX = 20.6                                      # inner edge of the gallery along the outer walls
RIDGE, MON = 21.3, 23.4                        # roof of the nave at the lantern, top of the lantern
CENTRES = [P0 + P * i for i in range(NG)]
GAPS = [(BACK, CENTRES[0] - GH)] + [(c + GH, c + P - GH) for c in CENTRES[:-1]] + [(CENTRES[-1] + GH, END)]
ANNEX = [(28.7, END), (29.0, 50.9), (28.3, 82.7), (5.5, 92.0), (-25.6, 60.6), (-27.4, 58.0), (-28.1, 54.7), (-28.7, END)]


def materials(k):
    k.material("brick", "#c0a67c", pattern="brick", size=(0.29, 0.08), color2="#96836a", vary=0.09, line=0.012)
    k.material("red", "#8c5240", pattern="brick", size=(0.29, 0.08), color2="#a58a76", vary=0.10, line=0.011)
    k.material("bands", "#8c5240", pattern="bands", size=(0.50, 0.34), color2="#bfa379", vary=0.08)
    k.material("diaper", "#b9976c", pattern="diamond", size=(1.05, 1.0), color2="#bea277", color3="#93573f", vary=0.07)
    k.material("voussoir", "#8f533f", pattern="bands", size=(0.30, 0.24), color2="#c3a980", vary=0.07)
    k.material("majolica", "#d9d0ba", pattern="diamond", size=(0.62, 0.62), color2="#a8643f", color3="#7c4632", vary=0.05)
    k.material("trim", "#b3a892", rough=0.9, pattern="ashlar", size=(0.95, 0.42), color2="#8b8170", vary=0.10, line=0.01)
    k.material("white", "#cbc3b2", rough=0.85, vary=0.14)
    k.material("console", "#7a5134", rough=0.7, vary=0.10)
    k.material("shade", "#3b2c25", rough=0.9, vary=0.05)
    k.material("roof", "#b48d3c", rough=0.32, pattern="diamond", size=(0.68, 1.05), color2="#a87634", color3="#45644f", vary=0.10)
    k.material("ridge", "#a4632c", rough=0.4, vary=0.10)
    k.material("tile", "#79483c", rough=0.6, pattern="tiles", size=(0.24, 0.32), vary=0.11)
    k.material("seam", "#75827a", rough=0.55, metal=0.2, pattern="seams", size=(0.6, 2.5), vary=0.09, line=0.03)
    k.material("zinc", "#7d8386", rough=0.5, metal=0.3, pattern="seams", size=(0.7, 3.0), vary=0.08, line=0.03)
    k.material("glass", "#252b2f", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.62), color2="#4a4038", line=0.06, lit=0.35)
    k.material("panes", "#2c3338", rough=0.08, kind="window", pattern="panes", size=(0.55, 0.92), color2="#3a3f40", line=0.06, lit=0.5)
    k.material("grid", "#3d4142", rough=0.6, pattern="lattice", size=(0.55, 0.92), line=0.055)
    k.material("door", "#4a3b2c", rough=0.6, pattern="panes", size=(0.55, 1.1), color2="#33281e", line=0.06, vary=0.06)
    k.material("iron", "#4b5450", rough=0.55, vary=0.06)
    k.material("lace", "#434b48", rough=0.6, pattern="lattice", size=(0.24, 0.24), line=0.055)
    k.material("web", "#4b5450", rough=0.6, pattern="lattice", size=(0.62, 0.62), line=0.13)
    k.material("plaster", "#b2976a", rough=0.9, vary=0.07)
    k.material("wood", "#b08a62", rough=0.75, pattern="planks", size=(4.0, 0.16), color2="#7d5c3d", vary=0.09, line=0.015)
    k.material("floor", "#a8a297", rough=0.55, pattern="paving", size=(0.6, 0.6), color2="#827d73", vary=0.07)
    k.material("deck", "#7f7a70", rough=0.7, pattern="paving", size=(0.4, 0.4), color2="#66615a", vary=0.06)
    k.material("kiosk", "#2f4e40", rough=0.55, pattern="planks", size=(1.0, 0.2), color2="#22382e", vary=0.05, line=0.012)
    k.material("counter", "#8a6a48", rough=0.6, pattern="planks", size=(1.4, 0.18), color2="#5c452e", vary=0.10, line=0.012)
    k.material("awning", "#a8382f", rough=0.85, pattern="bands", size=(0.24, 0.24), color2="#d9d2c2", vary=0.04)
    k.material("awning2", "#3f7a52", rough=0.85, pattern="bands", size=(0.24, 0.24), color2="#dcd6c6", vary=0.04)
    k.material("sign", "#d8b04a", rough=0.6, vary=0.03)
    k.material("paprika", "#a42b1c", rough=0.6, pattern="scales", size=(0.11, 0.09), vary=0.25)
    k.material("orange", "#c97a26", rough=0.6, pattern="scales", size=(0.12, 0.10), vary=0.2)
    k.material("greens", "#5f8436", rough=0.7, pattern="scales", size=(0.15, 0.12), vary=0.3)
    k.material("sausage", "#7d3328", rough=0.5, pattern="planks", size=(0.5, 0.07), color2="#40201a", vary=0.2, line=0.012)
    k.material("cloth", "#cfc8ba", rough=0.95, pattern="paving", size=(0.42, 0.7), color2="#a3483c", vary=0.25, line=0.05)
    k.material("dark", "#25282a", rough=0.6, vary=0.05)
    k.material("globe", "#fff0d0", kind="light", lit=0.8)
    k.material("face", "#e4e1d6", rough=0.4, vary=0.02)


# ---- walls -------------------------------------------------------------------------------------------------------------------------------

def rows(x0, x1, foot=-1.6, top=STR):
    """Layers of the ground floor: stone plinth, red brick, stripes, net pattern."""
    return [(x0, x1, foot, 0.55, "trim"), (x0, x1, 0.55, 1.55, "red"), (x0, x1, 1.55, 1.75, "trim"), (x0, x1, 1.75, 3.45, "bands"), (x0, x1, 3.45, top, "diaper")]


def ledge(k, path, z=STR, out=0.34, closed=False):
    """String course with a strip of consoles below."""
    g.moulding(k, path, z, out, 0.22, "trim", closed=closed)
    if k.lod == 0:
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                if L > 1.2:
                    g.consoles(k, L, z - 0.22, 0.66 if L < 13 else 1.1, 0.22 if L < 13 else 0.3, 0.24, 0.24, "console", dark="red")


def cornice(k, path, z, out=0.75, frieze=True):
    """Main cornice: tray, consoles, majolica frieze below."""
    g.moulding(k, path, z, out, 0.26, "dark")
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b) as L:
            if L < 1.5:
                continue
            g.consoles(k, L, z - 0.26, 0.78, 0.28, out * 0.72, 0.5, "console", dark="red")
            if frieze and k.lod < 2:
                with k.use("majolica"):
                    g.flat_shape(k, sbox(0, z - 1.22, L, z - 0.8), -0.03 if k.lod == 0 else -0.05)


def grille(k, w, top, z0=0.1):
    """Ironwork in the head of the main gate."""
    with k.use("lace"):
        g.sheet_shape(k, arch_shape(0, z0, w, top, top - 1.9).intersection(sbox(-w, 3.1, w, 9)), 0.0)
    with k.use("iron"), k.nocollide():
        k.box(w, 0.12, 0.14, 0, 0, 3.05, bottom=True)
        for x in (-w * 0.27, w * 0.27):
            k.box(0.14, 0.14, 4.5, x, 0, 0.1, top=False)


def middle_block(k):
    """The big gable of the front. Wall frame at the plane of the block, x = 0 in the middle."""
    gate = arch_shape(0, -1.6, 5.5, 5.0, 3.1, 14)
    near = [(gate, "open", 1.2)] + [(arch_shape(s * 5.62, -1.6, 1.25, 4.15, 3.5, 8), "open", 1.2) for s in (-1, 1)]
    layered(k, rows(-A, A), near, reveal="red")
    line = arch_line(0, STR, 7.5, 20.0, 12.4, 26)
    big = Polygon(line).buffer(0)
    gable = Polygon([(-A, STR), (A, STR), (A, SH - 0.2), (9.2, SH - 0.2), (3.3, 22.4), (3.3, 23.9), (-3.3, 23.9), (-3.3, 22.4), (-9.2, SH - 0.2), (-A, SH - 0.2)])
    if k.lod < 2:
        with k.use("brick"):
            g.flat_shape(k, gable.difference(big))
        with k.use("red"):
            g.edge(k, big, 0, 0.4)
    else:
        with k.use("brick"):
            g.flat_shape(k, gable)
    mid = arch_shape(0, 6.9, 4.95, 19.3, 16.4, 18, 0.12)
    ops = [(mid, "grid")] + [(arch_shape(s * 5.2, 8.4, 2.9, 14.25, 12.7, 14, 0.1), "grid") for s in (-1, 1)] + [(shapely.Point(s * 4.4, 16.15).buffer(0.68, 6), "grid") for s in (-1, 1)]
    red = shapely.union_all([o[0].buffer(0.62) for o in ops] + [sbox(-7.5, STR, 7.5, 8.4), sbox(-3.75, 6, 3.75, 15), sbox(-7.5, 6, -6.4, 12.4), sbox(6.4, 6, 7.5, 12.4)]).intersection(big)
    with k.at(0, 0.4 if k.lod < 2 else -0.1):
        layered(k, [(red, "red"), (big.difference(red), "brick")], ops, depth=0.45, glass="panes", reveal="red")
        if k.lod == 0:
            with k.use("trim"):
                for s in (-1, 1):
                    k.box(3.5, 0.5, 0.3, s * 5.2, -0.05, 8.12)
                relief(k, sbox(-7.5, STR, 7.5, 6.95), 0.12)
            with k.use("iron"), k.nocollide():
                for x, w, zs in ((0, 4.95, (9.6, 13.0, 16.0)), (-5.2, 2.9, (10.0, 12.5)), (5.2, 2.9, (10.0, 12.5))):
                    for z in zs:
                        k.box(w, 0.14, 0.12, x, 0.36, z, bottom=True)
                for x in (-0.95, 0.95):
                    k.box(0.12, 0.14, 12.0, x, 0.36, 6.9, top=False)
        if k.lod < 2:                                               # the clock
            with k.at(0, 0.3, 17.4):
                s8_disc(k, 0.66, 0.12, "face", 16)
                if k.lod == 0:
                    with k.use("dark"), k.nocollide():
                        k.beam((0, -0.14, 0), (0.12, -0.14, 0.42), 0.05, 0.02); k.beam((0, -0.14, 0), (0.28, -0.14, -0.1), 0.06, 0.02)
                        for i in range(12):
                            a = math.pi * i / 6
                            k.beam((0.5 * math.sin(a), -0.13, 0.5 * math.cos(a)), (0.6 * math.sin(a), -0.13, 0.6 * math.cos(a)), 0.04, 0.02, caps=False)
    ring(k, arch_line(0, 9.9, 7.55, 20.05, 12.4, 26), 1.15, d=0.06, mat="voussoir")
    ring(k, arch_line(0, 6.4, 7.5, 20.0, 12.4, 26), 0.28, d=0.14, mat="red")
    for s in (-1, 1):                                               # pieces of ornament on the piers
        quoins(k, s)
        if k.lod == 0:
            with k.use("majolica"):
                for z in (10.4, 11.3):
                    relief(k, sbox(*sorted((s * 7.55, s * 9.6))[:1], z, sorted((s * 7.55, s * 9.6))[1], z + 0.2), 0.05)
            with k.at(s * 8.75, 0, 16.9):
                s8_disc(k, 0.72, 0.1, "ridge", 14)
                s8_disc(k, 0.5, 0.13, "dark", 12)
            with k.use("ridge"):
                relief(k, Polygon([(s * 8.7, 8.4), (s * 8.7 + 0.5, 8.9), (s * 8.7, 9.4), (s * 8.7 - 0.5, 8.9)]), 0.06)
    roof_line = [(-A - 0.05, SH), (-9.15, SH), (-3.35, 22.55)]
    for s in k.mirrored("x"):
        for a, b in zip(roof_line[:-1], roof_line[1:]):
            g.slope_strip(k, a, b, 0.95, 1.45, 0, "majolica")
            if k.lod == 0:
                n = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 0.5))
                with k.use("console"), k.nocollide():
                    for i in range(n):
                        x, z = np.asarray(a) + (np.asarray(b) - a) * (i + 0.5) / n
                        k.box(0.2, 0.5, 0.36, x, -0.25, z - 0.62, bottom=True)
        for (x0, z0), (x1, z1) in zip(roof_line[:-1], roof_line[1:]):
            with k.use("trim"):                                     # coping, 1.5 m deep
                a, b, c, d = (x0 - (0.55 if x0 < -10 else 0), z0), (x1, z1), (x1, z1 - 0.32), (x0 - (0.55 if x0 < -10 else 0), z0 - 0.32)
                yy = (-0.62, 1.0)
                quad(k, (a[0], yy[0], a[1]), (b[0], yy[0], b[1]), (b[0], yy[1], b[1]), (a[0], yy[1], a[1]))
                quad(k, (d[0], yy[0], d[1]), (c[0], yy[0], c[1]), (b[0], yy[0], b[1]), (a[0], yy[0], a[1]))
                if k.lod < 2:
                    quad(k, (d[0], 0, d[1]), (c[0], 0, c[1]), (c[0], yy[0], c[1]), (d[0], yy[0], d[1]))
                    quad(k, (b[0], 1.0, b[1] - 1.9), (a[0], 1.0, a[1] - 0.8), (a[0], 1.0, a[1]), (b[0], 1.0, b[1]))
        with k.use("brick"):                                        # return of the block above the wings
            quad(k, (-A, 9.0, 0), (-A, 0, 0), (-A, 0, SH - 0.2), (-A, 9.0, SH - 0.2))
            quad(k, (-3.3, 1.6, 21.5), (-3.3, 0, 21.5), (-3.3, 0, 23.9), (-3.3, 1.6, 23.9))
            quad(k, (-A, 1.0, SH - 0.4), (-9.2, 1.0, SH - 0.4), (-9.2, 1.0, SH), (-A, 1.0, SH)) if k.lod == 0 else None
        with k.use("trim"):                                         # end of the coping, pedestal, lion
            quad(k, (-A - 0.6, 1.0, SH - 0.32), (-A - 0.6, -0.62, SH - 0.32), (-A - 0.6, -0.62, SH), (-A - 0.6, 1.0, SH))
            if k.lod < 2:
                k.box(2.2, 1.7, 0.5, -10.2, 0.2, SH); k.frustum(sbox(-11.1, -0.55, -9.4, 0.95), 1.9, 0.72, SH + 0.5)
                s = Polygon([(-9.5, SH + 0.2), (-7.4, SH + 1.35), (-9.5, SH + 1.9)])
                with k.at(0, -0.2):
                    g.sheet_shape(k, s, 0.4, gap=0.8)
            else:
                k.box(1.6, 1.5, 3.4, -10.2, 0.2, SH)
        if k.lod < 2:
            with k.use("white"), k.nocollide(), k.at(-10.25, 0.2, SH + 2.4, yaw=0):
                sitting_lion(k)
    if k.lod:
        with k.use("trim"):
            k.box(6.8, 1.6, 0.5, 0, 0.8, 23.9)
        with k.use("white"):
            k.box(3.4, 0.5, 2.6, 0, 0.5, 24.4)
            for s in (-1, 1):
                k.box(0.8, 0.8, 4.2, s * 1.5, 0.5, 24.4)
        return
    with k.at(0, 0, 0):                                             # attic with the coat of arms
        with k.use("trim"):
            k.sweep([(0, 23.6), (0.5, 23.95), (0.5, 24.3), (0, 24.45)], [(-3.35, 1.6), (-3.35, 0), (3.35, 0), (3.35, 1.6)])
            k.flat(sbox(-3.35, 0, 3.35, 1.6), 24.4)
            for s in (-1, 1):
                k.box(0.55, 0.7, 2.5, s * 1.5, -0.2, 21.6, bottom=True)
                k.box(0.42, 0.5, 0.5, s * 1.5, -0.25, 21.1, bottom=True)
            relief(k, arch_shape(0, 22.1, 1.9, 23.5, 22.6).buffer(0.18).difference(arch_shape(0, 21.8, 1.9, 23.5, 22.6)), 0.12)
        g.consoles(k, 6.7, 23.62, 0.42, 0.18, 0.36, 0.34, "console", x0=-3.35, dark="red")
    from landmarks import shared_4 as s4
    with k.at(0, 0.5, 24.4), k.nocollide():
        with k.use("white"):
            for s in (-1, 1):
                s4.pinnacle(k, 0.55, 4.1, s * 1.55, 0, 0, crockets=4)
                s4.pinnacle(k, 0.4, 2.9, s * 1.98, 0.55, 0, crockets=3)
                relief(k, Polygon([(s * 1.9, 0), (s * 3.2, 0), (s * 2.7, 0.35), (s * 2.3, 0.9), (s * 1.95, 1.8)]).buffer(0), 0.25)
            relief(k, Polygon([(-1.3, 0), (1.3, 0), (1.3, 1.0), (1.05, 2.2), (0.6, 2.75), (-0.6, 2.75), (-1.05, 2.2), (-1.3, 1.0)]), 0.18)
            with k.at(0, -0.18):
                relief(k, Polygon([(-0.72, 2.35), (0.72, 2.35), (0.72, 1.2), (0.45, 0.65), (0, 0.4), (-0.45, 0.65), (-0.72, 1.2)]), 0.14)
                for s in (-1, 1):
                    for i, (x, z) in enumerate(((0.95, 0.9), (0.98, 1.4), (0.9, 1.9), (0.7, 0.45), (0.3, 0.22))):
                        k.sphere(0.17, s * x, -0.05, z, 6)
            k.lathe([(0.45, 2.7), (0.55, 2.9), (0.4, 3.1), (0.3, 3.35), (0.12, 3.5), (0.16, 3.62), (0, 3.75)], 10)
            quad(k, (1.3, 0.01, 0), (-1.3, 0.01, 0), (-1.3, 0.01, 2.6), (1.3, 0.01, 2.6), both=True)


def s8_disc(k, r, d, mat, n):
    """Round plate before a wall, centred on the frame."""
    with k.use(mat):
        relief(k, shapely.Point(0, 0).buffer(r, max(3, n // 4)), d)


def quoins(k, s):
    g.quoins(k, s * A, STR, SH - 0.2, -s, 0.85, 1.35, 0.62)
    g.quoins(k, s * A, 0.55, STR - 0.2, -s, 0.85, 1.35, 0.62)
    g.quoins(k, s * 6.25, 0.55, 3.3, s, 0.35, 0.6, 0.55)
    ring(k, arch_line(s * 5.62, 3.3, 0.63, 4.15, 3.5, 8), 0.5, d=0.05, mat="voussoir")


def sitting_lion(k):
    """Lion on its haunches, 1.35 m, that looks to the front."""
    k.blobs([(0, 0.15, 0.42, 0.3, 0.42, 0.36), ("cap", 0, 0.0, 0.5, 0, -0.18, 1.0, 0.27, 0.2), (0, -0.2, 1.16, 0.26, 0.24, 0.27), (0, -0.4, 1.1, 0.12, 0.16, 0.12),
             ("cap", -0.15, -0.22, 0.7, -0.16, -0.34, 0.05, 0.1, 0.08), ("cap", 0.15, -0.22, 0.7, 0.16, -0.34, 0.05, 0.1, 0.08), (-0.27, 0.05, 0.2, 0.14, 0.32, 0.2), (0.27, 0.05, 0.2, 0.14, 0.32, 0.2)], 0.05, tris=700)


def portal(k):
    """Stone porch round the main gate with the inscription board. Frame: middle of the block's wall."""
    if k.lod == 2:
        return
    with k.use("trim"):
        body = Polygon([(-4.3, 0), (-4.3, 5.7), (4.3, 5.7), (4.3, 0)]).difference(arch_shape(0, -1, 5.5, 5.0, 3.1, 14))
        k.plate(body, 0.5, -0.5)
        k.sweep([(0, 5.6), (0.12, 5.75), (0.12, 5.95), (0.55, 6.2), (0.55, 6.45), (0, 6.5)], [(-4.4, 0), (-4.4, -0.8), (4.4, -0.8), (4.4, 0)])
        k.flat(sbox(-4.4, -0.8, 4.4, 0.0), 6.48)
        for s in (-1, 1):
            k.box(1.5, 0.45, 1.3, s * 3.65, -0.72, 0)
            for x in (3.2, 4.02):
                k.column(4.45, 0.2, s * x, -0.75, 1.2, "gothic", n=9)
        if k.lod == 0:
            ring(k, arch_line(0, 0.2, 2.75, 5.0, 3.1, 14), 0.42, y=-0.5, d=0.12, mat="white")
            for s in (-1, 1):
                with k.at(s * 2.62, -0.5, 4.75):
                    s8_disc(k, 0.34, 0.14, "white", 10)
    if k.lod:
        with k.use("white"):
            k.box(4.6, 0.6, 3.4, 0, -0.3, 6.5)
        return
    with k.at(0, -0.35, 6.5), k.nocollide():
        with k.use("white"):
            k.box(4.3, 0.5, 1.85, 0, 0.1); k.box(5.0, 0.7, 0.18, 0, 0.1, 1.85, bottom=True)
            for s in (-1, 1):
                k.box(0.42, 0.62, 2.5, s * 2.1, 0.02); k.pyramid(sbox(s * 2.1 - 0.24, -0.28, s * 2.1 + 0.24, 0.34), 1.2, 2.5)
                k.box(1.1, 0.5, 0.45, s * 3.5, 0.05)
                k.cylinder(0.16, 1.15, s * 3.85, 0, 0.45, n=7); k.cone(0.2, 0.7, s * 3.85, 0, 1.6, n=7); k.cylinder(0.16, 1.15, s * 3.35, 0.05, 0.45, n=7); k.cone(0.2, 0.7, s * 3.35, 0.05, 1.6, n=7)
                k.blobs([("cap", s * 2.7, 0, 0.35, s * 2.75, 0, 1.0, 0.24, 0.2), (s * 2.72, -0.08, 1.28, 0.15, 0.16, 0.18), ("cap", s * 2.7, 0, 0.3, s * 3.1, -0.05, 0.2, 0.2, 0.14)], 0.07, tris=260)
                relief(k, Polygon([(s * 0.3, 2.0), (s * 1.75, 2.0), (s * 1.65, 2.3), (s * 1.1, 2.35), (s * 0.7, 2.85), (s * 0.35, 3.0)]).buffer(0), 0.22, 0.1)
            k.lathe([(0.4, 2.0), (0.5, 2.4), (0.28, 2.9), (0.34, 3.2), (0.2, 3.6), (0.24, 3.8), (0, 4.3)], 8, 0, 0.05)
        with k.use("red"):
            relief(k, sbox(-1.75, 0.3, 1.75, 1.65), 0.04, -0.15)
        text(k, "I.SZÁMÚ", 0.3, 1.18); text(k, "VÁSÁRCSARNOK", 0.42, 0.5)


def text(k, words, h, z, widest=3.2):
    from landmarks.shared_5 import letters
    shapes = letters(words, h)
    shape = shapely.union_all(shapes) if isinstance(shapes, (list, tuple)) else shapes
    x0, _, x1, _ = shape.bounds
    if x1 - x0 > widest:
        shape = shapely.affinity.scale(shape, widest / (x1 - x0), 1, origin=(0, 0))
        x0, _, x1, _ = shape.bounds
    with k.use("sign"):
        g.flat_shape(k, shapely.affinity.translate(shape, -(x0 + x1) / 2, z), -0.2)


# ---- wings and towers (right half, drawn twice) ---------------------------------------------------------------------------------------------

def wing_front(k, L):
    """Wall frame of the wing, x from the block to the tower."""
    xs = [2.05, 6.05, 10.0]
    gates = [(arch_shape(x, -1.6, 2.25, 4.4, 3.3, 10), "open", 0.8) for x in xs]
    wins = [(arch_shape(x, 6.4, 1.55, 8.75, 8.0, 8), "window") for x in xs]
    layered(k, rows(0, L), gates, reveal="red")
    layered(k, [(0, L, STR, 7.4, "bands"), (0, L, 7.4, EAVE, "brick")], wins, depth=0.3, reveal="brick")
    for x in xs:
        ring(k, arch_line(x, 3.0, 1.13, 4.4, 3.3, 10), 0.62, mat="red")
    for i in range(6):                                              # windows and blind arches in turn
        x = 2.05 + 2.0 * i
        if x < L - 0.4:
            ring(k, arch_line(x, 7.9, 0.79, 8.75, 8.0, 8), 0.36, mat="voussoir")
    if k.lod == 0:
        with k.use("trim"):
            for x in xs:
                for s in (-1, 1):
                    relief(k, sbox(x + s * 1.13 - 0.02 if s > 0 else x - 1.13 - 0.42, 1.55, x + 1.13 + 0.42 if s > 0 else x - 1.13 + 0.02, 1.95), 0.08)
                k.box(1.9, 0.3, 0.14, x, -0.1, 6.27)
        with k.use("shade"), k.nocollide():
            for x in xs:
                k.box(0.09, 0.1, 2.0, x, 0.24, 6.4, top=False); k.box(1.5, 0.1, 0.1, x, 0.24, 7.9, bottom=True)


def dormer(k, h=1.0):
    """Small gothic dormer of glazed clay; origin on the roof, front at y = 0, looking to -y."""
    if k.lod:
        return
    with k.use("ridge"), k.nocollide():
        k.plate(Polygon([(-0.55, 0), (0.55, 0), (0.55, 0.95), (0, 1.75), (-0.55, 0.95)]).difference(arch_shape(0, 0.2, 0.72, 0.98, 0.65, 6)), 0.16)
        for s in (-1, 1):
            quad(k, (0, -0.12, 1.85), (s * 0.68, -0.12, 0.86), (s * 0.68, 1.3, 0.86), (0, 1.9, 1.85), both=True)
            k.box(0.16, 0.16, 1.15, s * 0.6, -0.02); k.cone(0.12, 0.45, s * 0.6, -0.02, 1.15, 4)
            quad(k, (s * 0.55, 0.1, 0), (s * 0.55, 1.0, 0.9), (s * 0.55, 1.0, 0.95), (s * 0.55, 0.1, 0.95), both=True)
        k.lathe([(0.1, 1.75), (0.13, 1.95), (0.06, 2.1), (0.1, 2.2), (0, 2.5)], 5, 0, -0.05)
    with k.use("glass"):
        g.flat_shape(k, arch_shape(0, 0.2, 0.72, 0.98, 0.65, 6), 0.12, aux=0.3)


def crest(k, a, b, mat="ridge", step=0.42, r=0.13):
    """Ridge of clay tiles with a row of knobs."""
    with k.use(mat):
        k.beam(a, b, 2 * r, 2 * r, caps=False)
    if k.lod:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(1, int(np.linalg.norm(b - a) / step))
    c = a + np.outer((np.arange(n) + 0.5) / n, b - a) + (0, 0, r)
    w, h = 0.07, 0.2
    t = []
    for dx, dy, ex, ey in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
        t.append(np.stack([c + (dx * w, dy * w, 0), c + (ex * w, ey * w, 0), c + (0, 0, h)], 1))
    with k.use(mat), k.nocollide():
        g.tris(k, np.concatenate(t))


def chimney(k, x, y, z):
    if k.small(1.2, 0.7, 3):
        return
    with k.use("trim"):
        k.box(1.5, 0.75, 2.7, x, y, z); k.box(1.75, 1.0, 0.2, x, y, z + 2.7, bottom=True)
    if k.lod == 0:
        with k.use("dark"):
            for s in (-0.4, 0.4):
                k.cylinder(0.16, 0.7, x + s, y, z + 2.9, 6); k.cone(0.22, 0.3, x + s, y, z + 3.6, 6)


def wing(k):
    L = T0 - A
    with k.along((A, F), (T0, F)) as _:
        wing_front(k, L)
    ledge(k, [(A, F), (T0, F)])
    cornice(k, [(A, F), (T0, F)], EAVE, 0.8, frieze=False)
    ry, rz = F + 3.7, 15.6
    with k.use("roof"):
        quad(k, (A, F - 0.75, EAVE), (T0 + 1.2, F - 0.75, EAVE), (T0 + 1.2, ry, rz), (A, ry, rz))
        quad(k, (T0 + 1.2, BACK, EAVE), (A, BACK, EAVE), (A, ry, rz), (T0 + 1.2, ry, rz))
    crest(k, (A, ry, rz), (T0 + 1.6, ry, rz))
    m = (rz - EAVE) / (ry - F + 0.75)
    for x in (13.0, 16.7, 20.3):
        y = F + 0.9
        with k.at(x, y, EAVE + (y - F + 0.75) * m - 0.05):
            dormer(k)
    chimney(k, T0 - 0.2, ry + 0.6, 14.2)
    with k.use("brick"):                                            # back wall above the roofs of the hall
        quad(k, (T0, BACK, 9.0), (A, BACK, 9.0), (A, BACK, EAVE), (T0, BACK, EAVE))


def tower(k):
    c, w, d = (T0 + W) / 2, W - T0, TD
    y1 = FT + d
    front, side = (T0, FT), (W, FT)
    top = 14.0
    # front face
    with k.along(front, side) as L:
        m = L / 2
        layered(k, rows(0, L), [(arch_shape(m, -1.6, 2.5, 4.3, 3.1, 10), "open", 1.0)], reveal="red")
        ops = [(arch_shape(m, 5.7, 1.85, 9.3, 8.4, 10), "window")] + [(arch_shape(m + i * 0.95, 11.15, 0.68, 13.0, 12.66, 7), "window") for i in (-1, 0, 1)]
        layered(k, [(0, L, STR, 11.0, "brick"), (0, L, 11.0, top, "brick")], ops, depth=0.35, reveal="brick")
        ring(k, arch_line(m, 3.0, 1.26, 4.3, 3.1, 10), 0.6, mat="red")
        ring(k, arch_line(m, 7.9, 0.95, 9.3, 8.4, 10), 0.6, mat="voussoir")
        top_arcade(k, m, 5, 0.95, 0.68)
        if k.lod < 2:                                               # balcony
            with k.use("trim"):
                k.box(4.3, 1.35, 0.25, m, -0.68, 5.65, bottom=True)
                for s in (-1.7, 0, 1.7) if k.lod == 0 else ():
                    k.box(0.45, 1.0, 0.55, m + s, -0.5, 5.1, bottom=True); k.box(0.4, 0.6, 0.6, m + s, -0.3, 4.5, bottom=True)
                s8.balusters(k, [(m - 2.05, 0), (m - 2.05, -1.2), (m + 2.05, -1.2), (m + 2.05, 0)], 0.95, 5.9, step=0.3, post=4.5, w=0.22, r=0.08, n=6)
    # street side
    with k.along(side, (W, y1)) as L:
        layered(k, rows(0, L), [(arch_shape(4.2, -1.6, 4.0, 4.7, 3.3, 12), "open", 1.0)], reveal="red")
        slits = [(sbox(x - 0.13, 6.9, x + 0.13, 9.1), "window") for x in (2.75, 5.85)]
        layered(k, [(0, L, STR, 11.0, "brick"), (0, L, 11.0, top, "brick")], slits, depth=0.25)
        ring(k, arch_line(4.2, 3.0, 2.01, 4.7, 3.3, 12), 0.7, mat="voussoir")
        if k.lod == 0:
            with k.use("majolica"):
                for z in (8.3, 10.35):
                    relief(k, sbox(0.95, z, L - 0.95, z + 0.2), 0.04)
            with k.use("red"):
                for z in (7.35, 9.5):
                    g.flat_shape(k, sbox(0.95, z, L - 0.95, z + 0.28), -0.015)
            with k.use("trim"):
                for x in (2.75, 5.85):
                    relief(k, sbox(x - 0.28, 9.1, x + 0.28, 9.4), 0.06); relief(k, sbox(x - 0.28, 6.6, x + 0.28, 6.9), 0.06)
        top_arcade(k, L / 2, 6, 1.05, 0.72)
    with k.along((W, y1), (T0, y1)) as L, k.use("brick"):
        k.wall(L, 6.5, [], z=top - 6.5)
    with k.along((T0, y1), front) as L, k.use("brick"):
        k.wall(L, 5.2, [], z=top - 5.2)
        g.flat_shape(k, sbox(L - 0.4 + 0.0, -1.5, L, EAVE))
    corners = [(T0, y1), front, side, (W, y1)]
    if k.lod < 2:
        for a, b in ((front, side), (side, (W, y1))):
            with k.along(a, b) as L:
                for z0, z1 in ((0.55, 5.8), (STR, 10.9)):
                    g.quoins(k, 0, z0, z1, 1, 0.6, 0.95, 0.55); g.quoins(k, L, z0, z1, -1, 0.6, 0.95, 0.55)
    ledge(k, [front, side, (W, y1)])
    g.moulding(k, corners + [corners[0]], 11.05, 0.2, 0.2, "trim")
    if k.lod == 0:
        for a, b in ((front, side), (side, (W, y1))):
            with k.along(a, b) as L, k.use("majolica"):
                relief(k, sbox(0, 10.55, L, 10.8), 0.04)
    cornice(k, corners + [corners[0]], top + 0.15, 0.85)
    e = 0.85
    base = [(T0 - e, FT - e), (W + e, FT - e), (W + e, y1 + e), (T0 - e, y1 + e)]
    r0, r1, z0, z1 = FT + d / 2 - 1.4, FT + d / 2 + 1.4, top + 0.12, 25.2
    H = [(c, r0, z1), (c, r1, z1)]
    knee = 0.10                                                     # the foot of the roof flares out a little
    P1 = [(x + (c - x) * 0.13, y + ((r0 if y < FT + d / 2 else r1) - y) * 0.13, z0 + 0.85) for x, y in base]
    P0_ = [(*b, z0) for b in base]
    with k.use("roof"):
        for i in range(4):
            j = (i + 1) % 4
            quad(k, P0_[i], P0_[j], P1[j], P1[i])
        k.face([P1[0], P1[1], H[0]]); k.face([P1[1], P1[2], H[1], H[0]]); k.face([P1[2], P1[3], H[1]]); k.face([P1[3], P1[0], H[0], H[1]])
    with k.use("dark"):
        k.flat(sbox(T0 - e, FT - e, W + e, y1 + e), z0 - 0.02, up=False)
    for i, h in ((0, 0), (1, 0), (2, 1), (3, 1)):
        crest(k, P1[i], H[h], step=0.5, r=0.09)
    crest(k, H[0], H[1])
    if k.lod < 2:
        with k.use("ridge"), k.nocollide():
            for h in H:
                k.lathe([(0.34, -0.5), (0.2, 0.0), (0.26, 0.1), (0.1, 0.35), (0.12, 1.0), (0.2, 1.15), (0.08, 1.35), (0.13, 1.6), (0, 2.1)], 7, *h)
    for x, y, yaw in ((c, FT - e, 0), (W + e, FT + d / 2, 90)):
        q = 2.0                                                     # dormers at a third of the height
        t = 0.26
        z = z0 + (z1 - z0) * t
        px, py = (c, FT - e + (r0 - FT + e) * t) if yaw == 0 else (W + e + (c - W - e) * t, FT + d / 2)
        with k.at(px, py, z - 0.35, yaw=yaw):
            dormer(k)


def top_arcade(k, m, n, step, w):
    """Row of small arches on colonnettes under the eaves of the towers."""
    for i in range(n):
        x = m + (i - (n - 1) / 2) * step
        ring(k, arch_line(x, 12.55, w / 2 + 0.03, 13.0, 12.66, 5), 0.3, mat="red" if k.lod else "voussoir")
    if k.lod == 0:
        with k.use("trim"), k.nocollide():
            for i in range(n + 1):
                k.cylinder(0.08, 1.35, m + (i - n / 2) * step, -0.05, 11.1, 6, top=False); k.box(0.28, 0.24, 0.18, m + (i - n / 2) * step, -0.05, 12.4, bottom=True)


# ---- long sides (right one, drawn twice) ----------------------------------------------------------------------------------------------------

def gable_shape(top=16.7):
    return Polygon([(-GH - 0.3, STR), (GH + 0.3, STR), (GH + 0.3, 12.5), (GH - 1.0, 12.5), (0, top), (-GH + 1.0, 12.5), (-GH - 0.3, 12.5)])


def side_gable(k):
    """One gable of the long side; wall frame with x = 0 in its middle."""
    arches = [(arch_shape(x, 0.9, 2.7, 4.2, 3.4, 10), "grid") for x in (-5.4, 0, 5.2)]
    layered(k, rows(-GH - 0.3, GH + 0.3, -3.4), arches, depth=0.4, glass="panes", reveal="red")
    shape = gable_shape()
    ops = [(arch_shape(0, 6.35, 3.6, 13.8, 11.9, 14, 0.1), "grid")] + [(arch_shape(s * 5.15, 6.35, 2.15, 11.0, 9.9, 10, 0.1), "grid") for s in (-1, 1)]
    layered(k, [(shape.intersection(sbox(-20, STR, 20, 7.0)), "bands"), (shape.intersection(sbox(-20, 7.0, 20, 20)), "brick")], ops, depth=0.45, glass="panes", reveal="red")
    ring(k, arch_line(0, 6.35, 1.82, 13.8, 11.9, 14, 0.1), 0.75, mat="voussoir")
    for s in (-1, 1):
        ring(k, arch_line(s * 5.15, 6.35, 1.09, 11.0, 9.9, 10, 0.1), 0.55, mat="voussoir")
    for x in (-5.4, 0, 5.2):
        ring(k, arch_line(x, 2.9, 1.36, 4.2, 3.4, 10), 0.6, mat="red")
    if k.lod == 0:
        with k.use("brick"):
            for a, b in ((-GH - 0.3, -GH + 0.2), (GH - 0.2, GH + 0.3)):
                g.flat_shape(k, sbox(a, 9.9, b, 12.5), 0.42, back=True)
        with k.use("majolica"):
            for z in (8.9, 9.7):
                for a, b in ((-3.9, -2.65), (2.65, 3.9), (-GH - 0.3, -6.85), (6.85, GH + 0.3)):
                    relief(k, sbox(a, z, b, z + 0.18), 0.04)
        with k.use("iron"), k.nocollide():
            for z in (8.7, 11.3):
                k.box(3.6, 0.12, 0.1, 0, 0.36, z, bottom=True)
        with k.use("trim"):
            for x, w in ((0, 4.0), (-5.15, 2.5), (5.15, 2.5)):
                k.box(w, 0.4, 0.22, x, -0.05, 6.12)
    for s in (1, -1):
        a, b = ((-GH - 0.3, 12.5), (-GH + 1.0, 12.5)), ((-GH + 1.0, 12.5), (0, 16.7))
        with contextmirror(k, s):
            for p, q in (a, b):
                g.slope_strip(k, p, q, 0.45, 0.95, 0, "majolica")
            with k.use("trim"):
                (x0, z0), (x1, z1) = b
                o = 0.55
                quad(k, (x0, -o, z0 + 0.32), (x1, -o, z1 + 0.32), (x1, 0.5, z1 + 0.32), (x0, 0.5, z0 + 0.32)); quad(k, (x0, -o, z0), (x1, -o, z1), (x1, -o, z1 + 0.32), (x0, -o, z0 + 0.32))
                if k.lod == 0:
                    quad(k, (x0, 0, z0), (x1, 0, z1), (x1, -o, z1), (x0, -o, z0))
                k.box(1.5, 1.2, 0.35, -GH + 0.35, 0, 12.5, bottom=True)
                if k.lod < 2:
                    k.box(1.1, 0.9, 0.7, -GH + 0.35, 0, 12.85); k.pyramid(sbox(-GH - 0.3, -0.55, -GH + 1.0, 0.55), 1.5, 13.55)
            if k.lod == 0:
                n = 15
                with k.use("console"), k.nocollide():
                    for i in range(n):
                        t = (i + 0.5) / n
                        k.box(0.18, 0.4, 0.3, b[0][0] + (b[1][0] - b[0][0]) * t, -0.2, b[0][1] + (b[1][1] - b[0][1]) * t - 0.33, bottom=True)


def contextmirror(k, s):
    """Mirrors x when s is -1."""
    return k.at(scale=(s, 1, 1))


def side_gap(k, w, first):
    """Low part between two gables: loggia window above, one arch below; wall frame from 0 to w."""
    m = w / 2
    layered(k, rows(0, w, -3.4), [(arch_shape(m, 0.9, 2.1, 4.2, 3.4, 9), "grid")], depth=0.4, glass="panes", reveal="red")
    layered(k, [(0, w, STR, 9.9, "brick")], [(sbox(m - 1.5, 6.5, m + 1.5, 8.6), "grid")], depth=0.5, reveal="trim")
    ring(k, arch_line(m, 2.9, 1.06, 4.2, 3.4, 9), 0.6, mat="red")
    if k.lod == 0:
        with k.use("trim"):
            for x in (-0.55, 0.55):
                k.box(0.3, 0.3, 2.1, m + x, 0.15, 6.5, top=False)
            k.box(3.5, 0.4, 0.22, m, -0.02, 8.6, bottom=True)
    g.moulding(k, [(0, 0), (w, 0)], 9.95, 0.35, 0.3, "trim")


def side(k):
    y0 = FT + TD
    for c in CENTRES:
        with k.at(W, c, 0, yaw=90):
            stamp(k, side_gable)
    for i, (a, b) in enumerate(GAPS):
        a = max(a, y0)
        a, b = (a, b - 0.3) if i == 0 else (a + 0.3, b - 0.3) if i < NG else (a + 0.3, b)
        with k.at(W, a, 0, yaw=90):
            side_gap(k, b - a, i == 0)
    ledge(k, [(W, y0), (W, END)])
    for i, c in enumerate(CENTRES):                                 # roofs of the transepts
        for s in (-1, 1):
            e = 9.0
            p = [(A - 0.1, c + s * e, 12.45), (W + 0.4, c + s * e, 12.45), (W + 0.4, c, 16.95), (A - 0.1, c, 16.95)]
            with k.use("tile"):
                quad(k, *(p if s < 0 else p[::-1]))
            if k.lod < 2:
                with k.use("grid" if k.lod == 0 else "panes"):          # strip of glass under the eaves
                    q = [(A, c + s * GH, 9.9), (W, c + s * GH, 9.9), (W, c + s * GH, 12.4), (A, c + s * GH, 12.4)]
                    quad(k, *(q if s < 0 else q[::-1]), uv=[[0, 0], [W - A, 0], [W - A, 2.5], [0, 2.5]], both=True)
                with k.use("iron"):
                    k.beam((A, c + s * GH, 12.42), (W, c + s * GH, 12.42), 0.25, 0.2)
        with k.use("zinc"):
            k.beam((A, c, 16.98), (W + 0.4, c, 16.98), 0.35, 0.12)
        if k.lod < 2:
            with k.use("ridge"), k.nocollide():                     # iron vents on the roofs
                for s in (-1, 1):
                    with k.at(16.5, c + s * 6.8, 13.4):
                        k.lathe([(0.28, 0), (0.24, 1.0), (0.34, 1.2), (0.16, 1.5), (0.2, 1.8), (0, 2.6)], 6)
    for i, (a, b) in enumerate(GAPS):                               # flat roofs between them
        a, b = (a if i == 0 else a, b)
        with k.use("zinc"):
            k.flat(sbox(A - 0.2, a, W + 0.1, b), 9.9)
        if k.lod == 2:
            with k.use("panes"):
                if i < NG:
                    quad(k, (A, b, 9.9), (W, b, 9.9), (W, b, 12.45), (A, b, 12.45))
                if i:
                    quad(k, (W, a, 9.9), (A, a, 9.9), (A, a, 12.45), (W, a, 12.45))


def nave_roof(k):
    """Outer skin of the nave above the transepts (right half)."""
    y0, y1 = FB + 1.0, END
    wall = sbox(y0 + 6.0, 9.9, y1, SH - 0.5)
    holes = shapely.union_all([Polygon([(c - 9.0, 9.0), (c - 9.0, 12.45), (c, 16.95), (c + 9.0, 12.45), (c + 9.0, 9.0)]) for c in CENTRES])
    with k.at(A, 0, 0, yaw=90):
        shape = wall.difference(holes)
        if k.lod == 0:
            with k.use("grid"):
                g.sheet_shape(k, shape, uv0=(0, 0))
        else:
            with k.use("panes"):
                g.flat_shape(k, shape)
    with k.use("console"):
        k.beam((A + 0.05, y0 + 6, SH - 0.4), (A + 0.05, y1, SH - 0.4), 0.3, 0.5)
    e, m = A + 0.75, 3.5
    with k.use("tile"):
        quad(k, (e, y0, SH - 0.42), (e, y1, SH - 0.42), (m, y1, RIDGE), (m, y0, RIDGE))
    with k.use("zinc"):
        k.beam((e, y0, SH - 0.5), (e, y1, SH - 0.5), 0.2, 0.22)
    if k.lod < 2:
        with k.use("wood"):
            quad(k, (A - 0.05, y0, SH - 0.5), (A - 0.05, y1, SH - 0.5), (e, y1, SH - 0.5), (e, y0, SH - 0.5))
    y0 += 0.8
    if k.lod < 2:                                                   # lantern along the ridge
        with k.at(m - 0.3, 0, 0, yaw=90), k.use("grid" if k.lod == 0 else "panes"):
            (g.sheet_shape if k.lod == 0 else g.flat_shape)(k, sbox(y0, RIDGE, y1, 22.5))
        with k.use("iron"):
            k.beam((m - 0.3, y0, RIDGE + 0.05), (m - 0.3, y1, RIDGE + 0.05), 0.12, 0.3)
        if k.lod == 0:
            with k.nocollide(), k.use("zinc"):                      # walkway beside it
                k.beam((m + 0.55, y0, RIDGE + 0.05), (m + 0.55, y1, RIDGE + 0.05), 0.7, 0.05)
            g.rail(k, [(m + 0.9, y0), (m + 0.9, y1)], RIDGE, 0.9, lace="web", post=9)
    curve = [(m + 0.5, 22.35), (m - 0.2, 22.85), (m - 1.7, 23.25), (0, MON)] if k.lod < 2 else [(m + 0.3, RIDGE - 0.15), (0, MON)]
    with k.use("seam"):
        for (x0, z0), (x1, z1) in zip(curve[:-1], curve[1:]):
            quad(k, (x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1))
        with k.at(0, y1, 0, yaw=180):
            pass


def back_gable(k):
    """Gable of the nave above the annex, looking to the back. Frame: x from -A to A seen from behind."""
    with k.at(0, END, 0, yaw=180):
        gable = Polygon([(-A - 0.3, 4.7), (A + 0.3, 4.7), (A + 0.3, SH - 0.3), (9.4, SH - 0.3), (0, 22.9), (-9.4, SH - 0.3), (-A - 0.3, SH - 0.3)])
        win = arch_shape(0, 9.8, 11.0, 17.2, 13.2, 16)
        layered(k, [(gable, "brick")], [(win, "grid")], depth=0.5, glass="panes", reveal="red")
        ring(k, arch_line(0, 9.8, 5.55, 17.2, 13.2, 16), 1.1, mat="voussoir")
        for s in (1, -1):
            with contextmirror(k, s):
                a, b = (-9.4, SH - 0.3), (0, 22.9)
                g.slope_strip(k, a, b, 0.4, 0.95, 0, "majolica")
                with k.use("trim"):
                    quad(k, (a[0], -0.5, a[1] + 0.3), (0, -0.5, b[1] + 0.3), (0, 0.4, b[1] + 0.3), (a[0], 0.4, a[1] + 0.3)); quad(k, (a[0], -0.5, a[1]), (0, -0.5, b[1]), (0, -0.5, b[1] + 0.3), (a[0], -0.5, a[1] + 0.3))
        with k.use("red"):
            k.box(4.2, 1.4, 2.9, 0, 0.75, 21.4)
        with k.use("seam"):
            k.gable_roof(4.2, 1.6, 1.1, 24.3, 0.3) if k.lod < 2 else None
        low = Polygon([(-W, -3.4), (W, -3.4), (W, 9.9), (-W, 9.9)]).difference(sbox(-A - 0.3, -4, A + 0.3, 10)).difference(sbox(-W, -4, W, 4.0))
        with k.use("brick"):
            g.flat_shape(k, low)


# ---- annex -------------------------------------------------------------------------------------------------------------------------------

def annex(k):
    E = 6.0                                                         # eaves
    pts = ANNEX
    arch = lambda x, w: arch_shape(x, LOW + 1.0, w, LOW + 6.3, LOW + 6.3 - w / 2, 12)
    piers = []
    for a, b in zip(pts[:-1], pts[1:]):
        with k.along(a, b) as L:
            n = 5 if L > 40 else max(1, round(L / 6.0)) if L > 5.5 else 0
            n = 7 if L > 40 else n
            south = abs(a[0] - 28.3) < 0.01
            step = (L - 2.0) / n if n else 0
            w = min(4.4, step - 1.2) if n else 0
            layers = [(0, L, LOW - 1.8, LOW + 0.45, "trim"), (0, L, LOW + 0.45, LOW + 1.9, "red"), (0, L, LOW + 1.9, LOW + 3.6, "bands"), (0, L, LOW + 3.6, E, "brick")]
            ops = []
            for i in range(n):
                x = 1.0 + step * (i + 0.5)
                o = arch(x, w)
                if south and i in (1, 2):                           # gates: the lower half stands open
                    o = shapely.union_all([o, sbox(x - w / 2, LOW - 0.4, x + w / 2, LOW + 1.4)])
                    ops.append((o, "hole"))
                    if k.lod == 0:
                        with k.use("red"):
                            g.edge(k, o, 0, 0.5, floor=False)
                        with k.use("grid"):
                            g.sheet_shape(k, o.intersection(sbox(0, LOW + 2.75, L, 9)), 0.4)
                        with k.use("iron"):
                            k.box(w, 0.16, 0.3, x, 0.4, LOW + 2.6, bottom=True)
                            for s in (-1, 1):                       # leaves folded back
                                k.box(0.08, w * 0.32, 2.6, x + s * (w / 2 - 0.12), 0.5 + w * 0.2, LOW)
                            for s in (-1, 1):
                                with k.use("lace"):
                                    g.sheet_shape(k, sbox(min(x + s * w / 2, x + s * w * 0.27), LOW, max(x + s * w / 2, x + s * w * 0.27), LOW + 2.6), 0.4)
                    else:
                        with k.use("panes"):
                            g.flat_shape(k, o, -0.06, uv0=o.bounds[:2], aux=0.4)
                else:
                    ops.append((o, "grid"))
                ring(k, arch_line(x, LOW + 3.0, w / 2 + 0.02, LOW + 6.3, LOW + 6.3 - w / 2, 9), 0.85, mat="voussoir")
            layered(k, layers, ops, depth=0.5, glass="panes", reveal="red")
            if k.lod == 0 and L > 1.0:
                with k.use("brick"):
                    g.flat_shape(k, sbox(0, LOW, L, E + 0.2).difference(shapely.union_all([o[0] for o in ops] + [Polygon()])), 0.5, back=True)
    g.moulding(k, pts, E + 0.3, 0.55, 0.3, "dark")
    if k.lod == 0:
        for a, b in zip(pts[:-1], pts[1:]):
            with k.along(a, b) as L:
                g.consoles(k, L, E, 0.85, 0.26, 0.4, 0.4, "console", dark="red")
    inset = lambda d: s8_inset(pts, d)
    lo, hi, top = [np.asarray(q) for q in (inset(-0.5), inset(6.2), inset(8.2))]
    z0, z1 = E + 0.25, 8.1
    strip = lambda p, zp, q, zq, mat, both=False: [quad_mat(k, mat, (*p[i], zp), (*p[i + 1], zp), (*q[i + 1], zq), (*q[i], zq)) for i in range(len(p) - 1)]
    strip(lo, z0, hi, z1, "tile")
    if k.lod == 0:
        hi2 = np.asarray(inset(6.3))
        for i in range(len(hi) - 1):
            with k.along(hi2[i], hi2[i + 1]) as L, k.use("grid"):
                g.sheet_shape(k, sbox(0, z1 - 0.1, L, z1 + 1.0))
    else:
        strip(hi, z1, hi, z1 + 1.0, "panes")
    e1 = np.asarray(inset(5.7))
    mid = np.asarray(inset(7.0))
    if k.lod < 2:
        strip(hi, z1 + 0.98, e1, z1 + 0.94, "wood")
    if k.lod == 0:                                                 # undersides, seen from inside the annex
        strip(hi, z1 - 0.03, lo, z0 - 0.03, "wood"); strip(mid, z1 + 1.42, e1, z1 + 0.92, "wood"); strip(top, z1 + 1.62, mid, z1 + 1.42, "wood")
    strip(e1, z1 + 0.95, mid, z1 + 1.45, "seam"); strip(mid, z1 + 1.45, top, z1 + 1.65, "seam")
    with k.use("seam"):
        k.flat(Polygon([*top, (top[-1][0], END), (top[0][0], END)]).buffer(0), z1 + 1.65)
    # piers with spires at both corners of the short end and where the annex begins
    for x, y in ((28.2, 82.5), (5.7, 91.6), (28.75, END + 0.3)):
        with k.at(x, y):
            with k.use("red"):
                k.box(1.9, 1.9, E + 0.9 - LOW + 1.8, z=LOW - 1.8)
            with k.use("trim"):
                k.box(2.05, 2.05, 0.9, z=LOW - 0.5)
                k.box(2.3, 2.3, 0.4, z=E + 0.9)
            if k.lod < 2:
                with k.use("red"):
                    k.lathe([(0.95, E + 1.3), (0.95, E + 2.4)], 8)
                with k.use("trim"):
                    k.lathe([(1.0, E + 2.4), (1.25, E + 2.6), (1.25, E + 2.85), (0.85, E + 3.0)], 8)
            with k.use("red"):
                k.lathe([(0.85, E + 1.3 if k.lod == 2 else E + 2.95), (0.22, E + 6.0)], 8)
            with k.use("dark"):
                k.lathe([(0.24, E + 5.9), (0.3, E + 6.05), (0.12, E + 6.4), (0.16, E + 6.6), (0, E + 7.5)], 6)
    with k.at(17.0, 54.0):                                          # chimney
        with k.use("brick"):
            k.lathe([(1.35, LOW), (1.2, 17.0)], 8, crease=10)
        if k.lod == 0:
            with k.use("red"), k.nocollide():
                for i in range(8):
                    a = math.pi * (i + 0.5) / 4 * 1.0 + math.pi / 8
                    with k.at(1.18 * math.cos(a), 1.18 * math.sin(a), 0):
                        k.lathe([(0.16, 7.0), (0.12, 16.9)], 4)
        with k.use("trim"):
            k.lathe([(1.2, 17.0), (1.35, 17.3), (1.35, 17.9), (1.65, 18.5), (1.65, 18.8), (1.1, 19.4), (0.75, 19.4), (0.75, 18.6)], 8, crease=10)


def quad_mat(k, mat, *p):
    with k.use(mat):
        quad(k, *p)


def s8_inset(pts, d):
    """The open line of the annex moved inwards by d; its two ends stay on the line y = END."""
    P = np.asarray(pts, float)
    t = np.diff(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]])                         # to the left, that is inwards
    out = []
    for i in range(len(P)):
        if i in (0, len(P) - 1):
            j = 0 if i == 0 else -1
            q = P[i] + n[j] * d
            s = (END - q[1]) / t[j][1]
            out.append(q + t[j] * s)
        else:
            m = n[i - 1] + n[i]
            m /= np.linalg.norm(m)
            out.append(P[i] + m * d / (m @ n[i]))
    return [tuple(q) for q in out]


# ---- inside ------------------------------------------------------------------------------------------------------------------------------

def stall(k, kind, awning):
    """Market stall 3.0 m wide and 2.2 m deep, open to -y: counter, sloping trays with goods, posts, sign, awning."""
    with k.use("kiosk"):
        k.box(2.95, 0.95, 0.85, 0, 0.5); quad(k, (-1.475, 2.15, 0), (1.475, 2.15, 0), (1.475, 2.15, 2.5), (-1.475, 2.15, 2.5), both=True)
        with k.nocollide():
            for s in (-1, 1):
                x = s * 1.43                                        # post: front and the two sides
                for p, q in (((x - 0.045, 0.035), (x + 0.045, 0.035)), ((x + 0.045, 0.035), (x + 0.045, 0.125)), ((x - 0.045, 0.125), (x - 0.045, 0.035))):
                    quad(k, (*p, 0), (*q, 0), (*q, 2.55), (*p, 2.55))
            k.box(2.95, 0.08, 0.36, 0, 0.05, 2.5, bottom=True)
            k.box(2.95, 1.9, 0.08, 0, 1.2, 2.55, bottom=True)
    with k.use(awning), k.nocollide():
        quad(k, (-1.5, -0.75, 2.12), (1.5, -0.75, 2.12), (1.5, 0.04, 2.62), (-1.5, 0.04, 2.62), uv=[[0, 0], [0, 3], [0.9, 3], [0.9, 0]], both=True)
        quad(k, (-1.5, -0.75, 1.95), (1.5, -0.75, 1.95), (1.5, -0.75, 2.12), (-1.5, -0.75, 2.12), uv=[[0, 0], [0, 3], [0.2, 3], [0.2, 0]], both=True)
    goods = {"fruit": ("orange", "paprika", "greens", "orange"), "veg": ("greens", "paprika", "greens", "orange"), "meat": ("sausage", "sausage", "cloth", "sausage"), "paprika": ("paprika", "sausage", "paprika", "cloth")}[kind]
    with k.nocollide():
        for i, m in enumerate(goods):
            x = -1.1 + i * 0.73
            with k.use("counter"):
                quad(k, (x - 0.35, 0.02, 0.85), (x + 0.35, 0.02, 0.85), (x + 0.35, 0.02, 0.93), (x - 0.35, 0.02, 0.93))
            with k.use(m):                                          # a heap: three slopes
                a, b = (x - 0.34, 0.04), (x + 0.34, 0.95)
                quad(k, (a[0], a[1], 0.9), (b[0], a[1], 0.9), (b[0], b[1], 1.3), (a[0], b[1], 1.3), both=True)
        if kind in ("meat", "paprika"):                             # strings of paprika or sausages from the roof
            with k.use("paprika" if kind == "paprika" else "sausage"):
                quad(k, (-1.35, 0.35, 1.85), (1.35, 0.35, 1.85), (1.35, 0.35, 2.5), (-1.35, 0.35, 2.5), uv=[[0, 0], [0, 2.7], [0.65, 2.7], [0.65, 0]], both=True)
        else:
            with k.use("cloth"):
                quad(k, (-1.3, 2.08, 1.2), (1.3, 2.08, 1.2), (1.3, 2.08, 2.3), (-1.3, 2.08, 2.3))
    with k.use("sign"):
        g.flat_shape(k, sbox(-1.0, 2.58, 1.0, 2.8), 0.005)


def gift_stall(k, awning):
    """Stall of the gallery with clothes and souvenirs, 3 m wide, open to -y."""
    with k.use("kiosk"):
        k.box(2.95, 0.7, 0.9, 0, 0.35); quad(k, (-1.475, 1.6, 0), (1.475, 1.6, 0), (1.475, 1.6, 2.4), (-1.475, 1.6, 2.4), both=True)
        with k.nocollide():
            k.box(2.95, 1.7, 0.07, 0, 0.8, 2.4, bottom=True); k.box(2.95, 0.07, 0.4, 0, -0.03, 2.3, bottom=True)
    with k.nocollide():
        with k.use("cloth"):
            quad(k, (-1.4, 0.05, 1.35), (1.4, 0.05, 1.35), (1.4, 0.05, 2.25), (-1.4, 0.05, 2.25)); quad(k, (-1.4, 1.55, 0.9), (1.4, 1.55, 0.9), (1.4, 1.55, 2.3), (-1.4, 1.55, 2.3))
        with k.use(awning):
            quad(k, (-1.4, 0.02, 0.92), (1.4, 0.02, 0.92), (1.4, 0.6, 1.0), (-1.4, 0.6, 1.0))
        with k.use("sign"):
            g.flat_shape(k, sbox(-1.1, 2.4, 1.1, 2.62), -0.07)


def lattice_post(k, h, w=0.5):
    """Riveted column: four corner bars and see-through bracing between them."""
    with k.use("trim"):
        k.box(w + 0.35, w + 0.35, 0.35)
    with k.use("iron"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box(0.13, 0.13, h, sx * (w / 2 - 0.05), sy * (w / 2 - 0.05), 0, top=False)
    with k.use("web"):
        for a in range(4):
            with k.at(yaw=90 * a):
                quad(k, (-w / 2, -w / 2, 0.35), (w / 2, -w / 2, 0.35), (w / 2, -w / 2, h), (-w / 2, -w / 2, h), uv=[[0, 0], [w, 0], [w, h], [0, h]])


def strut(k, a, b, w):
    """Thin bar of a truss that stands in the plane y = 0: a band seen from both sides."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[2], 0, d[0]]) * w / 2
    for y, s in ((-0.03, 1), (0.03, -1)):
        o = np.array([0, y, 0])
        quad(k, *[a - n + o, b - n + o, b + n + o, a + n + o][::s])


def nave_truss(k):
    """Truss across the nave: rafters, bent lower chord, bracing; in the plane y = 0."""
    n = 8
    x = np.linspace(-A + 0.3, A - 0.3, n + 1)
    up = np.array([min(SH - 0.75 + (A + 0.75 - abs(q)) * (RIDGE - SH + 0.42) / (A + 0.75 - 3.5), RIDGE - 0.25) for q in x])
    lo = 14.2 + (up[n // 2] - 1.5 - 14.2) * (1 - (np.abs(x) / x[-1]) ** 2.2)
    bar = lambda a, b, w, h=None: k.beam(a, b, w, h, up=(0, 1, 0), caps=False)
    with k.use("iron"), k.nocollide():
        for i in range(n):
            bar((x[i], 0, up[i]), (x[i + 1], 0, up[i + 1]), 0.26); bar((x[i], 0, lo[i]), (x[i + 1], 0, lo[i + 1]), 0.2)
            a, b = ((x[i], 0, up[i]), (x[i + 1], 0, lo[i + 1])) if x[i] < -0.01 else ((x[i], 0, lo[i]), (x[i + 1], 0, up[i + 1]))
            strut(k, a, b, 0.12)
        for i in range(1, n):
            strut(k, (x[i], 0, lo[i]), (x[i], 0, up[i]), 0.12)


def transept_truss(k):
    """Light truss across a transept; frame: x along the transept's width."""
    n = 6
    x = np.linspace(-GH, GH, n + 1)
    up = 16.6 - np.abs(x) * (4.35 / GH)
    lo = 10.6 + (15.4 - 10.6) * (1 - (np.abs(x) / GH) ** 2)
    bar = lambda a, b, w: k.beam(a, b, w, w, up=(0, 1, 0), caps=False)
    with k.use("iron"), k.nocollide():
        for i in range(n):
            bar((x[i], 0, up[i]), (x[i + 1], 0, up[i + 1]), 0.2); bar((x[i], 0, lo[i]), (x[i + 1], 0, lo[i + 1]), 0.15)
            a, b = ((x[i], 0, up[i]), (x[i + 1], 0, lo[i + 1])) if x[i] < -0.01 else ((x[i], 0, lo[i]), (x[i + 1], 0, up[i + 1]))
            strut(k, a, b, 0.11)


def gallery_plan():
    """Right half of the gallery: strip along the outer wall and a tongue in every low bay, bridges over the nave at the front, in the middle and at the end."""
    parts = [sbox(GX, BACK, W - 0.3, END)]
    parts += [sbox(A - 0.45, a, W - 0.3, b) for a, b in GAPS]
    return shapely.union_all(parts)


BRIDGES = (0, 3, 6)


def globe_lamp(k, power):
    """Post of the gallery with two globes."""
    with k.use("iron"), k.nocollide():
        k.cylinder(0.05, 2.6, n=5, top=False); k.beam((-0.55, 0, 2.55), (0.55, 0, 2.55), 0.05)
    with k.use("globe"), k.nocollide():
        for s in (-1, 1):
            k.sphere(0.17, s * 0.55, 0, 2.75, 6)
    k.lamp(0, 0, 3.2, power)


def inside(k):
    # floors: the hall, the arcades, the annex
    hall = sbox(-W + 0.05, F - 0.55, W - 0.05, END)
    with k.use("floor"):
        k.flat(hall, GFLOOR)
        k.flat(sbox(-A + 0.01, FB, A - 0.01, F - 0.55), GFLOOR)
    pit = Polygon([*ANNEX])
    ramp = sbox(-4, END, 4, END + 10)
    side_steps = [sbox(4, END, 9, END + 3), sbox(-9, END, -4, END + 3)]
    with k.use("floor"):
        k.flat(pit.difference(shapely.union_all([ramp, *side_steps])), LOW)
        quad(k, (-4, END + 10, LOW), (-4, END, GFLOOR), (4, END, GFLOOR), (4, END + 10, LOW))
    with k.use("trim"):
        for s in (-1, 1):
            tri = [(s * 4, END, LOW), (s * 4, END + 10, LOW), (s * 4, END, GFLOOR)]
            k.face(tri if s > 0 else tri[::-1])
            with k.at(s * 6.5, END + 3, LOW, yaw=0):
                with k.at(yaw=0):
                    n = 10
                    with k.at(0, -3.0, 0):
                        steps_down(k, 5.0, n, (GFLOOR - LOW) / n, 0.3)
            quad(k, *((s * 9, END, LOW), (s * W, END, LOW), (s * W, END, GFLOOR), (s * 9, END, GFLOOR))[::-s])
    # front building: ceiling of the arcades and of the vestibule, walls towards the hall
    with k.use("plaster"):
        k.flat(sbox(-W + 0.1, F + 0.0, W - 0.1, F + 4.0), 5.3, up=False)
        k.flat(sbox(-4.5, F + 4.0, 4.5, BACK), 5.3, up=False)
        k.flat(sbox(T0, F + 4.0, W - 0.1, FT + TD), 5.3, up=False); k.flat(sbox(-W + 0.1, F + 4.0, -T0, FT + TD), 5.3, up=False)
        for s in k.mirrored("x"):
            shops = [sbox(x - 1.0, GFLOOR, x + 1.0, 3.2) for x in (12.8 - 4.5, 16.8 - 4.5, 20.7 - 4.5, 8.8 - 4.5)]
            with k.along((4.5, F + 4.0), (T0, F + 4.0)) as L:
                layered(k, [(0, L, GFLOOR, 5.3, "plaster")], [(p, "window", "panes") for p in shops], depth=0.2)
                with k.use("kiosk"):
                    relief(k, shapely.union_all([p.buffer(0.14, join_style="mitre") for p in shops]).difference(shapely.union_all(shops)), 0.06)
            quad(k, (4.5, F + 4.0, 0), (4.5, BACK, 0), (4.5, BACK, 5.3), (4.5, F + 4.0, 5.3), both=True)
            with k.along((T0, FT + TD), (T0, F + 4.0)) as L:
                k.wall(L, 5.3, [])
            with k.along((W, FT + TD), (T0, FT + TD)) as L:
                pass
            with k.along((T0, FT + TD), (W, FT + TD)) as L:
                door = sbox(1.6, GFLOOR, 4.2, 3.0)
                layered(k, [(0, L, GFLOOR, 5.3, "plaster")], [(door, "open", 0.4)])
            # wall of the front building seen from the hall
            with k.along((W, BACK + 0.35), (-0.0, BACK + 0.35)) as L:
                ops = [(sbox(W - 4.4, -1, W + 1, 4.9), "open", 0.4), (sbox(W - T0 - 4.2, -1, W - T0 - 1.6, 3.0), "open", 0.4), (sbox(W - A + 0.35, GAL - 0.4, W + 1, 20), "open", 0.4)]
                ops += [(arch_shape(W - x, GAL + 0.05, 1.3, GAL + 2.6, GAL + 1.95, 7), "window") for x in (14.5, 18.0, 25.0)]
                layered(k, [(0, L, GFLOOR, 9.9, "plaster")], ops, depth=0.25, reveal="trim")
                with k.use("trim"):
                    g.flat_shape(k, sbox(0, 8.7, W - A, 8.95), -0.02)
            with k.along((A - 0.35, BACK), (A - 0.35, FB + 0.9)) as L:   # inner sides of the block above the gallery
                k.wall(L, SH - GAL, [], z=GAL)
    # inner faces of the arcades and tower rooms, yellow fascia of the low bays towards the nave
    with k.use("plaster"):
        for s in k.mirrored("x"):
            with k.at(0, F + 0.8, 0, yaw=180):                      # x of this frame = -x
                holes = [arch_shape(-x, -1, 2.25, 4.4, 3.3, 8) for x in (12.8, 16.8, 20.75)] + [arch_shape(-(T0 + W) / 2, -1, 2.5, 4.3, 3.1, 8), arch_shape(-5.62, -1, 1.25, 4.15, 3.5, 8), sbox(-2.76, -1, 1, 5.4)]
                g.flat_shape(k, sbox(-W + 0.1, GFLOOR, 0, 5.3).difference(shapely.union_all(holes)))
            with k.at(W - 1.0, 0, 0, yaw=-90):
                g.flat_shape(k, sbox(-FT - TD, GFLOOR, -F - 0.6, 5.3).difference(arch_shape(-FT - 4.2, -1, 4.0, 4.7, 3.3, 10)))
            for a, b in GAPS:
                with k.at(A - 0.22, b, 0, yaw=-90), k.nocollide():
                    g.sheet_shape(k, sbox(0, 9.0, b - a, 9.95))
            for c in CENTRES:
                with k.use("iron"), k.nocollide():
                    for e in (-9.0, 9.0):
                        k.beam((A - 0.15, c + e, 12.3), (A - 0.15, c, 16.8), 0.2, 0.45, caps=False)
    # inner faces of the front gable
    with k.at(0, FB + 0.9, 0, yaw=180), k.use("plaster"):
        inner = Polygon([(-A, GAL), (A, GAL), (A, SH - 0.5), (3.5, RIDGE), (-3.5, RIDGE), (-A, SH - 0.5)])
        wins = [arch_shape(0, 6.9, 4.95, 19.3, 16.4, 18, 0.12)] + [arch_shape(s * 5.2, 8.4, 2.9, 14.25, 12.7, 14, 0.1) for s in (-1, 1)] + [shapely.Point(s * 4.4, 16.15).buffer(0.68, 6) for s in (-1, 1)]
        g.flat_shape(k, inner.difference(shapely.union_all(wins)))
        with k.use("trim"):
            relief(k, wins[0].buffer(0.5).difference(wins[0]).intersection(inner), 0.04)
    with k.at(0, END - 0.02, 0):
        inner = Polygon([(-A, 4.7), (A, 4.7), (A, SH - 0.5), (3.5, RIDGE), (-3.5, RIDGE), (-A, SH - 0.5)]).difference(arch_shape(0, 9.8, 11.0, 17.2, 13.2, 16))
        with k.use("plaster"):
            g.flat_shape(k, inner)
            for s in (-1, 1):                                       # aisles: a wall with a wide opening to the annex
                a, b = sorted((s * A, s * W))
                g.flat_shape(k, sbox(a, GFLOOR, b, 9.9).difference(sbox(*((a + 2, GFLOOR, a + 8, 4.0) if s > 0 else (b - 8, GFLOOR, b - 2, 4.0)))))
    with k.at(0, END + 0.02, 0, yaw=180), k.use("brick"):
        for s in (-1, 1):
            a, b = sorted((s * A, s * W))
            g.flat_shape(k, sbox(a, LOW, b, E_ANNEX).difference(sbox(*((a + 2, GFLOOR, a + 8, 4.0) if s > 0 else (b - 8, GFLOOR, b - 2, 4.0)))))
        g.flat_shape(k, sbox(-A, 4.7, A, 9.0))
    with k.use("wood"):                                             # ceilings
        for s in k.mirrored("x"):
            quad(k, (A + 0.4, FB + 1, SH - 0.62), (3.3, FB + 1, RIDGE - 0.12), (3.3, END, RIDGE - 0.12), (A + 0.4, END, SH - 0.62))
            quad(k, (4.0, FB + 1.8, 22.33), (0, FB + 1.8, 23.2), (0, END, 23.2), (4.0, END, 22.33))
            for c in CENTRES:
                quad(k, (W, c - 8.55, 12.5), (A, c - 8.55, 12.5), (A, c, 16.78), (W, c, 16.78)); quad(k, (A, c + 8.55, 12.5), (W, c + 8.55, 12.5), (W, c, 16.78), (A, c, 16.78))
            for a, b in GAPS:
                k.flat(sbox(A - 0.2, a, W, b), 9.75, up=False)
        z0, z1 = E_ANNEX + 0.1, 7.9
        lo, hi, top = [s8_inset(ANNEX, d) for d in (0.0, 6.4, 8.2)]
        for i in range(len(lo) - 1):
            quad(k, (*lo[i + 1], z0), (*lo[i], z0), (*hi[i], z1), (*hi[i + 1], z1))
        k.flat(Polygon([*hi, (hi[-1][0], END), (hi[0][0], END)]).buffer(0), 9.0, up=False)
    with k.use("plaster"):                                          # inner faces of the outer walls
        for s in k.mirrored("x"):
            with k.at(W - 0.45, 0, 0, yaw=-90):                     # x of this frame = -y
                holes = []
                for c in CENTRES:
                    holes += [arch_shape(-c - x, 0.9, 2.7, 4.2, 3.4, 8) for x in (-5.4, 0, 5.2)]
                    holes += [arch_shape(-c, 6.35, 3.6, 13.8, 11.9, 12, 0.1)] + [arch_shape(-c + q * 5.15, 6.35, 2.15, 11.0, 9.9, 8, 0.1) for q in (-1, 1)]
                body = [sbox(-END, GFLOOR, -BACK, 9.75)] + [Polygon([(-c - 8.5, 9.7), (-c + 8.5, 9.7), (-c + 8.5, 12.45), (-c, 16.7), (-c - 8.5, 12.45)]) for c in CENTRES]
                for i, (a, b) in enumerate(GAPS):
                    a0 = max(a, FT + TD)
                    m = (a0 + b) / 2 if i == 0 else (a + b) / 2
                    holes += [arch_shape(-m, 0.9, 2.1, 4.2, 3.4, 8), sbox(-m - 1.5, 6.5, -m + 1.5, 8.6)]
                g.flat_shape(k, shapely.union_all(body).difference(shapely.union_all(holes)))
    # gallery
    plan = gallery_plan()
    whole = [plan, shapely.affinity.scale(plan, -1, 1, origin=(0, 0))] + [sbox(-A, GAPS[i][0], A, GAPS[i][1] if i else GAPS[i][1]) for i in BRIDGES] + [sbox(-A + 0.35, FB + 0.9, A - 0.35, BACK)]
    deck = shapely.union_all(whole).buffer(0.01, join_style="mitre").buffer(-0.01, join_style="mitre")
    stairs_at = [(CENTRES[0], 1), (CENTRES[5], -1), (CENTRES[2], 1)]
    with k.use("deck"):
        k.flat(deck, GAL)
    with k.use("wood"):
        k.flat(deck.difference(sbox(-A, FB, A, BACK)), GAL - 0.32, up=False)
    lines = []
    for p in shapely.get_parts(deck):
        for i, r in enumerate([p.exterior, *p.interiors]):
            c = np.asarray(shapely.geometry.polygon.orient(Polygon(r)).exterior.coords)[:, :2]
            if i:                                                      # a hole: its edge looks inwards
                c = c[::-1]
            for a, b in zip(c[:-1], c[1:]):
                if min(a[1], b[1]) < BACK + 0.2 and abs(a[1] - b[1]) < 0.1 or max(a[1], b[1]) < BACK + 0.2 or min(abs(a[0]), abs(b[0])) > W - 1 or max(a[1], b[1]) > END - 0.1 and abs(a[1] - b[1]) < 0.1:
                    continue
                lines.append((a, b))
    for a, b in lines:
        with k.along(a, b) as L, k.use("iron"):
            g.sheet_shape(k, sbox(0, GAL - 0.42, L, GAL + 0.05), -0.05); quad(k, (0, -0.05, GAL + 0.05), (L, -0.05, GAL + 0.05), (L, 0.15, GAL + 0.05), (0, 0.15, GAL + 0.05))
            with k.use("web"), k.nocollide():
                if L > 6:                                           # arches of the brackets between the columns
                    n = max(1, round(L / 5.7))
                    for i in range(n):
                        x0, x1 = L * i / n, L * (i + 1) / n
                        g.sheet_shape(k, sbox(x0, GAL - 1.7, x1, GAL - 0.42).difference(arch_shape((x0 + x1) / 2, GAL - 3, x1 - x0 - 0.3, GAL - 0.55, GAL - 1.7, 8)), 0.0)
    cuts = []
    for c, s in stairs_at:                                          # flights along the edge of the outer strip, up to a landing in the low bay
        for m in (s,):
            x = m * (GX - 1.25)
            y1 = c + GH
            n, rise, run = 34, (GAL - GFLOOR) / 34, 0.31
            with k.use("deck"), k.at(x, y1 - n * run, GFLOOR):
                steps_up(k, 2.3, n, rise, run)
            with k.use("iron"):
                for q in (-1.18, 1.18):
                    k.beam((x + q, y1 - n * run, GFLOOR), (x + q, y1, GAL - 0.1), 0.08, 0.35)
            g.rail(k, [(x - m * 1.18, y1 - n * run, GFLOOR + 0.1), (x - m * 1.18, y1, GAL)], 0, 1.0)
            g.rail(k, [(x + m * 1.18, y1 - n * run, GFLOOR + 0.1), (x + m * 1.18, y1 - 0.1, GAL)], 0, 1.0)
            cuts.append((sorted((x - 1.18, x + 1.18)), y1))
    for a, b in lines:
        for (x0, x1), y in cuts:
            if abs(a[1] - y) < 0.05 and abs(b[1] - y) < 0.05 and min(a[0], b[0]) < x0 + 0.1 and max(a[0], b[0]) > x1 - 0.1:
                u = (b - a) / np.linalg.norm(b - a)
                q0, q1 = (x0, x1) if u[0] > 0 else (x1, x0)
                if abs(q0 - a[0]) > 0.3:
                    g.rail(k, [tuple(a), (q0, y)], GAL)
                if abs(b[0] - q1) > 0.3:
                    g.rail(k, [(q1, y), tuple(b)], GAL)
                break
        else:
            g.rail(k, [tuple(a), tuple(b)], GAL, post=2.8)
    # columns and trusses
    ys = [y for c in CENTRES for y in (c - GH, c + GH)]
    for s in k.mirrored("x"):
        for y in ys:
            with k.at(A - 0.3, y, GFLOOR):
                stamp(k, lattice_post, 17.6, 0.62)
            with k.at(GX, y, GFLOOR):
                stamp(k, lattice_post, 12.2, 0.4)
        for c in CENTRES:
            for x in (15.6, GX + 0.2):
                with k.at(x, c, 0, yaw=90):
                    stamp(k, transept_truss)
            for s2 in (-1, 1):                                      # girders under the glass of the transepts
                with k.use("plaster"), k.nocollide():
                    quad(k, (A, c + s2 * GH, 9.0), (W - 0.4, c + s2 * GH, 9.0), (W - 0.4, c + s2 * GH, 9.95), (A, c + s2 * GH, 9.95), both=True)
                with k.use("wood"):
                    y = sorted((c + s2 * GH, c + s2 * 9.0))
                    k.flat(sbox(A, y[0], W + 0.35, y[1]), 12.4, up=False)
            with k.use("web"), k.nocollide(), k.at(A - 0.3, c, 0, yaw=90):   # arch between the big columns towards the transept
                g.sheet_shape(k, Polygon([(-GH, 11.0), (-GH, 12.6), (0, 17.0), (GH, 12.6), (GH, 11.0)]).difference(Polygon([(-GH + 0.3, 9), (-GH + 0.3, 11.4), (0, 15.9), (GH - 0.3, 11.4), (GH - 0.3, 9)])), 0)
        with k.use("web"), k.nocollide():
            for x, z0, z1 in ((A - 0.3, 17.0, 17.9), (6.9, 18.6, 19.5)):
                quad(k, (x, BACK, z0), (x, END, z0), (x, END, z1), (x, BACK, z1), uv=[[0, 0], [END - BACK, 0], [END - BACK, z1 - z0], [0, z1 - z0]], both=True)
    for y in ys + [(a + b) / 2 for a, b in zip(ys[::2], ys[1::2])]:
        with k.at(0, y, 0):
            stamp(k, nave_truss)
    # stalls: two double rows in the nave, one row on each side in the transepts, gift shops on the gallery
    kinds, awnings = ("fruit", "meat", "veg", "paprika"), ("awning", "awning2")
    count = 0
    for i, c in enumerate(CENTRES):
        for s in (-1, 1):
            for j in range(5):
                y = c + (j - 2) * 3.1
                for x, yaw in ((s * 5.0, 90 * s - 180), (s * 9.4, 90 * s)):
                    count += 1
                    with k.at(x, y, GFLOOR, yaw=yaw):
                        stamp(k, stall, kinds[(count * 7 + i) % 4], awnings[(j + i) % 2])
            for j in range(4):                                      # under the gallery, against the outer wall
                y = c + (j - 1.5) * 3.6
                count += 1
                with k.at(s * 24.8, y, GFLOOR, yaw=90 * s - 180):
                    stamp(k, stall, kinds[(count * 5 + i) % 4], awnings[(j + i + 1) % 2])
                if j < 3 and (i + (s > 0)) % 2 == 0:
                    with k.at(s * 15.0, y + 1.0, GFLOOR, yaw=90 * s - 180):
                        stamp(k, stall, kinds[(count * 3) % 4], awnings[j % 2])
            for j in range(3):
                with k.at(s * 26.3, c + (j - 1) * 3.4 + 0.5, GAL, yaw=90 * s - 180):
                    stamp(k, gift_stall, awnings[(j + i) % 2])
    # lamps
    for s in (-1, 1):
        for i, (a, b) in enumerate(GAPS):
            with k.at(s * (A + 1.5), (a + b) / 2, GAL):
                globe_lamp(k, 26)
        for c in CENTRES:
            with k.use("globe"), k.nocollide():
                k.sphere(0.24, s * 7.2, c, 9.0, 6)
            with k.use("iron"), k.nocollide():
                k.beam((s * 7.2, c, 9.2), (s * 7.2, c, 18.5), 0.03)
            k.lamp(s * 7.2, c, 8.0, 34)
            k.lamp(s * 23.0, c, 4.6, 14); k.lamp(s * 24.0, c, 9.5, 18)
    for x in (-24, -14, -5, 5, 14, 24):
        k.lamp(x, F + 2.2, 4.8, 9)
    for x, y in ((10, 60), (-10, 56), (18, 72), (5, 78)):
        k.lamp(x, y, 4.6, 26)


E_ANNEX = 6.0


def steps_up(k, w, n, rise, run):
    """Open flight that climbs towards +y, with a plain underside; centred on x, foot at the origin."""
    q = []
    for i in range(n):
        y, z = i * run, i * rise
        q.append([(-w / 2, y, z), (w / 2, y, z), (w / 2, y, z + rise), (-w / 2, y, z + rise)]); q.append([(-w / 2, y, z + rise), (w / 2, y, z + rise), (w / 2, y + run, z + rise), (-w / 2, y + run, z + rise)])
    q.append([(w / 2, 0, -0.05), (-w / 2, 0, -0.05), (-w / 2, n * run, n * rise - 0.3), (w / 2, n * run, n * rise - 0.3)])
    quads(k, q)


def steps_down(k, w, n, rise, run):
    """Flight that comes down towards +y from height n * rise at y = 0."""
    q = []
    for i in range(n):
        y, z = i * run, (n - i) * rise
        q.append([(w / 2, y + run, z - rise), (-w / 2, y + run, z - rise), (-w / 2, y + run, z), (w / 2, y + run, z)]); q.append([(-w / 2, y, z), (w / 2, y, z), (w / 2, y + run, z), (-w / 2, y + run, z)])
    quads(k, q)
    H = n * rise
    for s in (-1, 1):
        k.face([(s * w / 2, 0, 0), (s * w / 2, n * run, 0), (s * w / 2, 0, H)][::1 if s > 0 else -1])


def build(k):
    materials(k)
    with k.at(0, FB):
        middle_block(k)
        portal(k)
        if k.lod == 0:
            with k.at(0, 0.9):
                grille(k, 5.5, 5.0)
    ledge(k, [(-A, FB + 0.6), (-A, FB), (-4.4, FB)]); ledge(k, [(4.4, FB), (A, FB), (A, FB + 0.6)])
    for s in k.mirrored("x"):
        with k.use("trim"):
            quad(k, (A, FB, -1.6), (A, F, -1.6), (A, F, SH - 0.4), (A, FB, SH - 0.4))
        wing(k)
        tower(k)
        side(k)
        nave_roof(k)
    with k.use("seam"):
        for y in (FB + 1.8, END):
            g_ = [(-4.0, 22.35), (4.0, 22.35), (0, MON)] if k.lod < 2 else [(-3.8, RIDGE - 0.15), (3.8, RIDGE - 0.15), (0, MON)]
            k.face([(x, y, z) for x, z in (g_ if y < 0 else g_[::-1])])
    back_gable(k)
    annex(k)
    if k.lod == 0:
        inside(k)
        for s in (-1, 1):                                           # lamps at the gate
            with k.at(s * 8.6, FB, 0), k.nocollide():
                with k.use("dark"):
                    k.beam((0, 0, 3.6), (0, -0.8, 4.3), 0.07); k.beam((0, 0, 4.5), (0, -0.9, 4.4), 0.06); k.box(0.3, 0.3, 0.12, 0, -0.85, 4.25, bottom=True)
                with k.use("globe"):
                    k.box(0.24, 0.24, 0.36, 0, -0.85, 3.88, bottom=True)
                k.lamp(0, -1.3, 3.9, 8)
    for x in (-20, -7, 7, 20):
        k.flood(x, F - 17, 1.0, 230, (0, 1))
    for y in (-60, -20, 20):
        k.flood(W + 9, y, 1.0, 60, (-1, 0))


def main():
    kit_module.REFINE[0] = (7.0, 60.0, 0.4, 1)                     # few triangles split for the light: the hall with its stalls is close to the limit of 90 000
    e, n, front, ground = g.ground_of("great_market_hall")
    floor = Polygon([(-W + 0.1, F + 0.1), (W - 0.1, F + 0.1), (W - 0.1, END), *ANNEX[1:-1], (-W + 0.1, END)]).buffer(-0.05)
    g.brighten_indoors(floor.buffer(-0.5), 0.17)
    g.export("great_market_hall", build, e=e, n=n, front=front, ground=ground, replaces=["w24323859"], solid_level=0, cut=[list(floor.exterior.coords)[:-1]],
             pads=[([(-W - 0.5, F - 3.0), (W + 0.5, F - 3.0), (W + 0.5, F), (-W - 0.5, F)], 0.04), ([(29.0, 82.9), (30.2, 85.4), (7.0, 95.0), (5.6, 92.2)], LOW - 0.04)],
             info={"name": "Great Market Hall", "year": 1897, "architect": "Samu Pecz"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
