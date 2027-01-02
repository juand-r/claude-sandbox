"""Church of Our Lady of the Snow, Krisztina ter: Kristof Hikisch, 1795 to 1797; lengthened with two rounded side arms and a new choir about 1940. Yellow with cream pillars, green helmet.

Measured: outline from the map (front 19.8 m); only the south-east side arm begins 2.5 m further back than there, as photograph 02 and the aerial photograph show. Heights from photographs 08 of 2017 (from 77 m, straight on) and 02 of 2023, solved together (2 and 5 pixels off): main cornice 16.65, gables of the front to 23.8,
cornices of the tower 25.5, 28.3 and 37.6, ball 57.5, cross 60.1 m. The laser scan agrees (eaves 17.7, ridge about 26 m above the ground, last echo of the tower at the foot of the helmet).
Places of windows, niches and pillars of the front from 08, of the long side from 01 and 02; roof from the aerial photograph, 02 and 12.
Guessed: long side to the north-west (a mirror of the other), windows of the small sacristy.

z = 0 lies 119.77 m above the sea; the square before the front is at -1.1 m, the ground behind the choir at +1.5 m.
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
from kit.kit import arched, preview, rect, segmental  # noqa: E402

E, N, FRONT, GROUND = -665.0, -120.6, 40.6, 119.77
Y0, XL, XR, XM = -23.04, -10.31, 9.48, -0.4                        # plane and ends of the front, its axis
FOOT, BASE = -2.8, 0.25                                            # foot of the walls, top of the stone plinth
CORN, TOP, OUT = 15.95, 16.65, 0.96                                # main cornice
TY, HALF = -19.95, 3.0                                             # tower: middle and half width
RIDGE = 26.4
PILLARS = [(XL, -8.47), (-4.46, -2.4), (1.6, 3.66), (7.6, XR)]
RING = [(XL, Y0), (XR, Y0), (9.53, -2.43), (12.08, -2.43), (13.85, -0.03), (14.77, 2.43), (14.74, 5.52), (13.76, 8.18), (12.17, 10.33), (12.1, 11.0), (4.7, 11.0), (4.51, 19.71), (3.37, 21.05), (1.08, 22.01), (-2.03, 22.35), (-4.9, 21.94),
        (-7.37, 20.94), (-9.31, 19.64), (-10.47, 18.1), (-10.35, 11.03), (-12.02, 9.78), (-13.21, 9.75), (-14.37, 7.43), (-15.13, 4.21), (-14.94, 1.14), (-14.05, -1.43), (-12.48, -3.4), (-10.3, -3.4)]


def materials(k):
    """Painted plaster, roughness below 0.7 where it is clean (weathered() in web/src/world/models.js puts rain streaks on rougher walls): the front yellow, its foot patched in a more reddish tone, the long sides deep yellow, pillars cream."""
    k.material("wall", "#d9b877", rough=0.68, vary=0.06)
    k.material("patch", "#cfae8c", rough=0.69, vary=0.12)
    k.material("side", "#d39c4b", rough=0.68, vary=0.07)
    k.material("trim", "#d3c8a9", rough=0.69, vary=0.06)
    k.material("white", "#dad4c2", rough=0.68, vary=0.05)
    k.material("field", "#dbb56c", rough=0.68, vary=0.05)
    k.material("stone", "#b6a993", pattern="ashlar", size=(1.1, 0.55), line=0.02, color2="#8c8170", vary=0.2)
    k.material("old", "#aa9e88", vary=0.2)
    k.material("shadow", "#c6b998", rough=0.69, vary=0.06)
    k.material("groove", "#a79e8b", vary=0.1)
    k.material("statue", "#a8987f", vary=0.2)
    k.material("marble", "#dcd9d2", rough=0.5, vary=0.05)
    k.material("glass", "#2f3a3b", rough=0.15, kind="window", pattern="panes", size=(0.5, 0.75), line=0.045, color2="#3c6357", lit=0.3)
    k.material("louvre", "#35594c", pattern="planks", size=(3.0, 0.14), line=0.045, color2="#17302a", vary=0.1)
    k.material("green", "#41695c", rough=0.6, vary=0.06)
    k.material("door", "#4a2a24", rough=0.6, pattern="planks", size=(0.35, 5.0), line=0.02, color2="#2a1714", vary=0.1)
    k.material("tiles", "#7c4435", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#532d24", vary=0.24)
    k.material("copper", "#71a38e", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#47705f", vary=0.26)
    k.material("patina", "#374c42", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#22322b", vary=0.3)   # where the rain does not reach
    k.material("slats", "#b4b8b0", pattern="planks", size=(3.0, 0.14), line=0.04, color2="#737b75", vary=0.1)
    k.material("gold", "#c29c48", rough=0.35, metal=0.7)
    k.material("dial", "#9da19e", rough=0.5)
    k.material("hands", "#22272a", rough=0.5)
    k.material("scales", "#a59a89", pattern="scales", size=(0.2, 0.24), line=0.03, color2="#665d50", vary=0.2)
    k.material("sheet", "#7f8582", rough=0.6, metal=0.3)
    k.material("iron", "#2f3331", rough=0.5, metal=0.5)


def doric(k, a, b, d, z0, z1, feet=True):
    """Flat pillar between a and b with a plain capital; stands d in front of the wall."""
    kb.plate(k, a, b, z0, z1, d)
    if k.lod == 2:
        return
    s8.block(k, a - 0.08, b + 0.08, z1 - 0.72, z1 - 0.62, d + 0.06)
    s8.block(k, a - 0.1, b + 0.1, z1 - 0.34, z1 - 0.2, d + 0.1); s8.block(k, a - 0.18, b + 0.18, z1 - 0.2, z1, d + 0.18)
    if feet:
        s8.block(k, a - 0.12, b + 0.12, z0, z0 + 0.3, d + 0.12)


def frieze(k, L, x0=0.0, step=1.68):
    """Band under the main cornice; at the front with grooved plates and round flowers."""
    kb.plate(k, x0, x0 + L, 14.35, CORN + 0.05, 0.12)
    if k.lod == 0:
        s8.block(k, x0, x0 + L, 14.45, 14.62, 0.2)


def tall_window(k, x, frame=True):
    """High window of the nave, frame with ears, keystone and sill; green leaves with two cross bars."""
    op = segmental(x, 7.45, 1.95, 4.75, 0.32)
    kb.sash(k, op, 0.34, "green", 0.12, 0.08, (x,), (9.2, 10.9))
    if frame and k.lod < 2:
        with k.use("trim"):
            s8.frame(k, op, 0.36, 0.12)
            s8.sill(k, x, 7.45, 3.0, 0.26, 0.2)
            s8.block(k, x - 1.2, x + 1.2, 13.0, 14.3, 0.07)
            if k.lod == 0:
                for s in (-1, 1):                                  # ears
                    s8.block(k, x + s * 1.43 - 0.11, x + s * 1.43 + 0.11, 11.2, 12.0, 0.15)
                s8.relief(k, [(x - 0.2, 12.05), (x + 0.2, 12.05), (x + 0.3, 12.85), (x - 0.3, 12.85)], 0.26)
    return op


LEGS = lambda b: [("cap", -0.09, 0.0, 0.7, -0.14, -0.05, 0.14, 0.085, 0.055), ("cap", 0.09, -0.02, 0.7, 0.16, -0.09, 0.14, 0.085, 0.055), (-0.15, -0.12, 0.06, 0.055, 0.13, 0.055), (0.18, -0.16, 0.06, 0.055, 0.13, 0.055), *b]
STEPHEN = LEGS([("cap", 0, 0, 1.05, 0, 0, 1.34, 0.145, 0.17), ("cap", -0.19, 0.02, 1.4, 0.19, 0.02, 1.4, 0.075, 0.075), (0, -0.03, 1.66, 0.08, 0.095, 0.115), (0, 0.05, 1.62, 0.115, 0.09, 0.17), (0, -0.11, 1.5, 0.055, 0.05, 0.13),       # body, head, hair, beard
                *kb.folds(0.98, 0.58, (0.13, 0.1), (0.25, 0.18), 11), ("cap", -0.14, -0.12, 0.98, 0.14, -0.13, 0.9, 0.045, 0.045), *kb.folds(1.4, 0.12, (0.26, 0.12), (0.42, 0.2), 9, (-25, 205), (0.05, 0.075)),                        # skirt, belt, cloak
                ("cap", -0.27, -0.02, 1.36, -0.37, -0.08, 1.1, 0.08, 0.07), ("cap", -0.37, -0.08, 1.1, -0.2, -0.28, 1.02, 0.065, 0.045), (-0.19, -0.33, 1.12, 0.085, 0.08, 0.07), ("cap", -0.19, -0.33, 1.2, -0.19, -0.33, 1.29, 0.018, 0.018),  # crown in his right hand
                ("cap", -0.52, -0.29, 0.99, 0.06, -0.33, 1.03, 0.028, 0.022), (-0.55, -0.29, 0.99, 0.06, 0.055, 0.055), ("cap", 0.27, -0.02, 1.36, 0.37, -0.06, 1.12, 0.08, 0.07), ("cap", 0.37, -0.06, 1.12, 0.22, -0.28, 1.06, 0.065, 0.04), (0.19, -0.33, 1.1, 0.04, 0.045, 0.055)])
LADISLAUS = LEGS([("cap", 0, 0, 1.05, 0, 0, 1.34, 0.14, 0.16), ("cap", -0.18, 0.02, 1.4, 0.18, 0.02, 1.4, 0.075, 0.075), (0, -0.03, 1.62, 0.078, 0.095, 0.12), (-0.09, 0.02, 1.55, 0.04, 0.06, 0.11), (0.09, 0.02, 1.55, 0.04, 0.06, 0.11), (0, 0.06, 1.6, 0.095, 0.07, 0.13),
                  ("cap", 0, 0.01, 1.72, 0, 0.01, 1.77, 0.105, 0.115), (0, 0, 1.87, 0.045, 0.045, 0.04), ("cap", 0, 0, 1.9, 0, 0, 2.0, 0.016, 0.016), *kb.folds(0.98, 0.68, (0.13, 0.1), (0.23, 0.17), 11), ("cap", -0.14, -0.11, 0.93, 0.14, -0.13, 1.0, 0.04, 0.04),
                  *kb.folds(1.4, 0.14, (0.25, 0.12), (0.4, 0.2), 9, (-20, 200), (0.05, 0.07)), ("cap", -0.26, -0.02, 1.36, -0.31, -0.12, 1.13, 0.08, 0.07), ("cap", -0.31, -0.12, 1.13, 0.1, -0.3, 1.0, 0.065, 0.045), (0.14, -0.31, 1.0, 0.05, 0.045, 0.05),
                  ("cap", 0.03, -0.32, 0.92, 0.27, -0.29, 0.89, 0.024, 0.024), ("cap", 0.15, -0.3, 0.92, 0.33, -0.2, 0.12, 0.04, 0.026), ("cap", 0.26, -0.02, 1.36, 0.4, -0.07, 1.17, 0.08, 0.07), ("cap", 0.4, -0.07, 1.17, 0.37, -0.22, 1.37, 0.06, 0.045),   # hand on the sword
                  ("cap", 0.35, -0.24, 1.2, 0.43, -0.26, 1.72, 0.022, 0.026), (0.44, -0.26, 1.77, 0.055, 0.055, 0.07)])                                                                                                                          # sceptre


def king(k, x, z, h, young):
    """Saint Stephen, bearded, the crown and a mace in his right hand (young = False), or Saint Ladislaus with crown, sword and raised sceptre."""
    if k.lod == 2:
        return
    with k.use("statue"), k.nocollide():
        k.box(1.25, 0.8, 0.55, x, -0.05, z)
        with k.at(x, -0.06, z + 0.55, scale=h / 1.8):
            k.blobs(LADISLAUS if young else STEPHEN, 0.024 if k.lod == 0 else 0.05, 0.02, 2600 if k.lod == 0 else 300)


def saint_niche(k, x):
    """Flat niche with one of the holy kings, who stands on a heavy console."""
    op = segmental(x, 7.63, 2.1, 4.5, 0.32, "open")
    if k.lod == 2:
        with k.use("trim"):
            k.face([(x - 1.35, -0.1, 3.6), (x + 1.35, -0.1, 3.6), (x + 1.35, -0.1, 12.6), (x - 1.35, -0.1, 12.6)])
        with k.use("shadow"):
            k.face([(x - 0.7, -0.14, 7.9), (x + 0.7, -0.14, 7.9), (x + 0.7, -0.14, 11.2), (x - 0.7, -0.14, 11.2)])
        return op
    with k.use("shadow"), k.at(0, 0.34, 0):
        k.face([(x - 1.2, 0, 7.5), (x + 1.2, 0, 7.5), (x + 1.2, 0, 12.3), (x - 1.2, 0, 12.3)])
    with k.use("trim"):
        s8.frame(k, op, 0.3, 0.14)
        s8.block(k, x - 1.35, x + 1.35, 3.6, 7.2, 0.08)
        s8.block(k, x - 1.65, x + 1.65, 7.4, 7.63, 0.42); s8.block(k, x - 1.5, x + 1.5, 7.22, 7.4, 0.28)
        if k.lod:
            s8.block(k, x - 0.3, x + 0.3, 6.35, 7.22, 0.5)
        else:                                                      # console with three grooves and drops, ears and curved hood of the frame
            s8.strip(k, 0.95, x, 6.3, 0.92, 0.56, ((0, 0), (0.3, 0.05), (0.72, 0.35), (0.86, 0.7), (1, 1)))
            for d in (-0.28, 0, 0.28):
                with k.use("groove"):
                    kb.stroke(k, [(x + d, 7.18), (x + d, 6.55)], 0.05, 0.02, -0.5, (1, 1, 1))
                kb.boss(k, [(x + d - 0.11, 6.3), (x + d, 5.98), (x + d + 0.11, 6.3)], 0.16)
            for s in (-1, 1):
                s8.block(k, x + s * 1.44 - 0.1, x + s * 1.44 + 0.1, 11.0, 11.8, 0.17)
            s14.moulding(k, [(x - 1.62, 11.9), (x - 1.25, 11.92), (x - 0.7, 12.38), (x, 12.55), (x + 0.7, 12.38), (x + 1.25, 11.92), (x + 1.62, 11.9)], [(0.1, 0), (0.3, 0.08), (0.34, 0.2), (0, 0.27)])
            s8.relief(k, [(x - 1.35, 3.6), (x + 1.35, 3.6), (x + 1.35, 6.9), (x - 1.35, 6.9)], 0.1)
        s8.block(k, x - 0.25, x + 0.25, 12.05, 12.75, 0.24)
        s8.block(k, x - 1.15, x + 1.15, 1.0, 2.6, 0.07)
        s8.block(k, x - 1.2, x + 1.2, 12.9, 14.3, 0.07)             # field above the niche, round apron below the console
        s8.relief(k, Polygon(s4.circle(x, 6.55, 0.95, 14)).intersection(shapely.box(x - 2, 5, x + 2, 6.9)), 0.13)
    with k.use("marble"):                                          # tablet
        if k.lod == 0:
            s8.block(k, x - 1.0, x + 1.0, 1.14, 2.46, 0.1)
    king(k, x, 7.63, 3.0, x > XM)
    return op


def portal(k):
    """Porch with two columns on pedestals and a gable that is broken for a stone cross."""
    x = XM
    door = arched(x, -0.46, 1.9, 3.72, "door")
    if k.lod == 2:
        with k.use("old"):
            k.box(4.5, 0.6, 1.4, x, -0.3, 3.6, bottom=True)
        return door
    n = 12 if k.lod == 0 else 7
    with k.use("old"):
        s8.frame(k, door, 0.3, 0.12)
        if k.lod == 0:                                             # second step of the frame, head on the keystone
            s8.relief(k, door[0].buffer(0.12, join_style="mitre").difference(door[0]).intersection(s8.box_poly(x - 2, -0.46, x + 2, 4)), 0.2)
            s8.relief(k, [(x - 0.16, 3.2), (x + 0.16, 3.2), (x + 0.24, 3.62), (x - 0.24, 3.62)], 0.26)
            with k.use("door"), k.at(0, 0.3, 0):                   # carved leaves
                s8.block(k, x - 0.05, x + 0.05, -0.46, 3.2, 0.1)
                for s in (-1, 1):
                    for z0, z1 in ((-0.35, 0.45), (0.6, 1.5), (1.65, 2.2)):
                        kb.boss(k, [(x + s * 0.48 - 0.33, z0), (x + s * 0.48 + 0.33, z0), (x + s * 0.48 + 0.33, z1), (x + s * 0.48 - 0.33, z1)], 0.1, 0, 0.03)
                s8.block(k, x - 0.95, x + 0.95, 2.28, 2.4, 0.12)
        for s in (-1, 1):
            c = x + s * 1.62
            if k.lod == 0:                                         # capitals with spirals, leaves below them
                with k.at(c, -0.78, 3.28):
                    kb.volutes(k, 0.5, 0.36, 0.1, False, 7)
                kb.stroke(k, kb.scroll(c + s * 0.3, 4.95, 0.3, 1.2, 90, -s, (c - s * 0.5, 5.02), 9), 0.07, 0.12, -0.72)
            k.box(0.86, 0.7, 0.18, c, -0.47, 0.4); k.box(0.72, 0.6, 1.1, c, -0.42, -0.6)
            k.lathe([(0.34, 0.58), (0.34, 0.68), (0.26, 0.74), (0.27, 1.6), (0.23, 3.3), (0.3, 3.4), (0.34, 3.5), (0.34, 3.6)], n, c, -0.47)
            q = Polygon([(c - s * 0.98, 4.45), (c - s * 0.62, 4.98), (c - s * 0.2, 5.28), (c + s * 0.3, 5.1), (c + s * 0.85, 4.62), (c + s * 0.85, 4.45)])
            s8.relief(k, q, 0.72)
        k.box(3.95, 0.66, 0.62, x, -0.34, 3.6, bottom=True); k.box(4.75, 0.86, 0.24, x, -0.43, 4.22, bottom=True)
        s4.cross(k, 1.5, "old", x, -0.45, 5.25, t=0.17)
        k.box(0.7, 0.4, 0.85, x, -0.45, 4.45)
        if k.lod == 0:                                             # cloth over the arms of the cross, moulding of the gable
            kb.stroke(k, [(x - 0.5, 5.3), (x - 0.42, 6.2), (x, 5.85), (x + 0.42, 6.2), (x + 0.5, 5.35)], 0.1, 0.12, -0.5)
            for s in (-1, 1):
                c = x + s * 1.62
                q = [(c - s * 0.98, 4.5), (c - s * 0.62, 5.0), (c - s * 0.2, 5.3), (c + s * 0.3, 5.12), (c + s * 0.85, 4.64)]
                s14.moulding(k, q if s > 0 else q[::-1], [(0.72, -0.06), (0.9, 0.04), (0.92, 0.14), (0, 0.18)])
                with k.use("sheet"):                               # grey metal on top
                    for u, v in zip(q[:-1], q[1:]):
                        f = [(u[0], -0.94, u[1] + 0.17), (v[0], -0.94, v[1] + 0.17), (v[0], 0, v[1] + 0.21), (u[0], 0, u[1] + 0.21)]
                        k.face(f if v[0] > u[0] else f[::-1])
            with k.use("iron"):                                    # handrails of the steps
                for s in (-1, 1):
                    c = x + s * 2.35
                    k.tube([(c, -0.35, 0.45), (c, -0.9, 0.42), (c + s * 0.1, -1.7, -0.05), (c + s * 0.25, -1.95, -0.05)], 0.03, 5)
                    k.tube([(c + s * 0.08, -1.55, 0.05), (c + s * 0.08, -1.55, -0.9)], 0.025, 4)
            s8.dentils(k, [(x - 1.98, -0.67), (x + 1.98, -0.67)], 0.14, 0.12, 0.1, 0.24, z=4.1)
        s8.relief(k, Polygon(s4.circle(x, 7.25, 1.05, 14)).intersection(shapely.box(x - 2, 5, x + 2, 7.26)), 0.09)      # apron under the window
    with k.use("stone"):
        for i, (w, o) in enumerate(((3.6, 1.0), (4.6, 1.45), (5.6, 1.9))):
            z = -0.52 - 0.2 * i
            k.prism([(x - w / 2, 0), (x - w / 2 + 0.6, -o), (x + w / 2 - 0.6, -o), (x + w / 2, 0)], FOOT + 1.2, z)
    return door


def facade(k):
    with k.at(0, Y0, 0):
        win = tall_window(k, XM)
        n1, n2 = saint_niche(k, XM - 6.06), saint_niche(k, XM + 6.06)
        door = portal(k)
        with k.use("wall"):
            k.wall(1, 1, kb.pierced(k, [win], 0.35, "glass") + [door] + ([n1, n2] if k.lod < 2 else []), 0.35, outline=shapely.box(XL, FOOT, XR, TOP - 0.05), reveal="trim")
        with k.use("trim"):
            for i, (a, b) in enumerate(PILLARS):
                doric(k, a, b, 0.24 if i in (0, 3) else 0.34, 3.4, 14.35)
                if i in (1, 2) and k.lod < 2:                      # flat strip beside the inner pillars
                    s = 1 if i == 1 else -1
                    p, q = (b, b + 0.55) if s > 0 else (a - 0.55, a)
                    s8.block(k, p, q, 0.3, 14.35, 0.14)
                u, v = max(a - 0.12, XL), min(b + 0.12, XR)
                kb.plate(k, u, v, BASE, 3.1, 0.36)
                if k.lod < 2:
                    s8.block(k, u, v + 0.0, 3.1, 3.42, 0.5)
                if k.lod == 0:
                    kb.panel(k, a + 0.25, b - 0.25, 0.7, 2.7, 0.08, 0.41)
            frieze(k, XR - XL, XL)
            if k.lod == 0:
                n = 12
                for i in range(n + 1):
                    x = XL + 0.45 + (XR - XL - 0.9) * i / n
                    for d in (-0.24, 0.0, 0.24):
                        s8.block(k, x + d - 0.08, x + d + 0.08, 14.68, 15.75, 0.24)
                    with k.use("groove"):                          # dark grooves between the three bars
                        s14.sheet(k, s8.box_poly(x - 0.3, 14.7, x + 0.3, 15.73), -0.13)
                    s8.block(k, x - 0.36, x + 0.36, 15.75, 15.9, 0.27)
                    if i < n:
                        m = x + (XR - XL - 0.9) / n / 2
                        kb.stroke(k, kb.oval(m, 15.2, 0.33, 0.33, 10) + [(m + 0.33, 15.2)], 0.06, 0.1, -0.12, (1, 1, 1))
                        kb.boss(k, [(m + (0.24 if j % 2 == 0 else 0.13) * math.cos(math.pi * j / 6), 15.2 + (0.24 if j % 2 == 0 else 0.13) * math.sin(math.pi * j / 6)) for j in range(12)], 0.14, -0.12)
                    s8.block(k, x - 0.36, x + 0.36, CORN + 0.02, CORN + 0.2, 0.75)
            gable(k)
        with k.use("patch"):
            for (_, a), (b, _) in zip(PILLARS[:-1], PILLARS[1:]):
                for u, v in ((a, b),) if b < XM - 2 or a > XM + 2 else ((a, XM - 2.3), (XM + 2.3, b)):
                    kb.plate(k, u, v, BASE, 3.35, 0.02)
        for a, b in ((XL - 0.2, XM - 1.35), (XM + 1.35, XR + 0.2)):
            with k.use("stone"):
                kb.plate(k, a, b, FOOT, BASE, 0.4)
        attic(k)
    kb.capping(k, [(XL, Y0 + 1), (XL, Y0), (XR, Y0), (XR, Y0 + 1)], OUT, TOP)


def gable(k):
    """Low gable over the middle of the main cornice."""
    w, h = 4.35, 2.3
    with k.at(XM, -OUT + 0.02, TOP - 0.02):
        if k.lod == 2:
            s14.sheet(k, [(-w, 0), (w, 0), (0, h)], 0.0)
        else:
            with k.use("wall"):
                s14.sheet(k, [(-w + 0.7, 0), (w - 0.7, 0), (0, h - 0.4)], 0.42)
            s8.relief(k, Polygon([(-w, 0), (w, 0), (0, h)]).difference(Polygon([(-w + 0.95, 0.16), (w - 0.95, 0.16), (0, h - 0.5)])), 0.02)
            s8.relief(k, Polygon([(-w, 0), (w, 0), (0, h)]).difference(Polygon([(-w + 0.95, 0.16), (w - 0.95, 0.16), (0, h - 0.5)])), 0.44, y=0.44)
        with k.use("copper"):
            for s in (-1, 1):
                q = [(s * w, -0.025, 0.01), (0, -0.025, h + 0.01), (0, 1.2, h + 0.01), (s * w, 1.2, 0.01)]
                k.face(q if s < 0 else q[::-1])


def attic(k):
    """Storey over the front: tower foot in the middle, hollow gables at both sides, obelisks at the ends."""
    mid = 4.12
    n = 7 if k.lod < 2 else 3
    curve = lambda s: [(XM + s * (8.55 - 4.45 * u), 20.95 + 2.95 * u ** 1.9) for u in np.linspace(0, 1, n)]
    top = 25.1
    ring = Polygon([(XM - 9.75, TOP - 0.3), (XM + 9.75, TOP - 0.3), (XM + 9.75, 20.95), *curve(1), (XM + mid, top), (XM - mid, top), *curve(-1)[::-1], (XM - 9.75, 20.95)]).buffer(0)
    win = kb.round_top(k, XM, 20.23, 2.05, 4.1)
    y = 0.12
    with k.at(0, y, 0):
        with k.use("field"):
            k.wall(1, 1, [win], 0.4, outline=ring, glass="louvre", reveal="white")
            with k.at(yaw=180):
                s8.relief(k, shapely.affinity.scale(ring, -1, 1, origin=(0, 0)), 1.1)
        with k.use("white"):
            s8.frame(k, win, 0.75, 0.12)
            if k.lod == 0:
                s8.relief(k, [(XM - 0.22, 24.25), (XM + 0.22, 24.25), (XM + 0.32, 25.0), (XM - 0.32, 25.0)], 0.3); s8.sill(k, XM, 20.23, 3.6, 0.3, 0.2)
        kb.sash(k, win, 0.38, "green", 0.1, 0.07, (XM,), (21.6, 23.0))
        with k.use("white"):
            kb.plate(k, XM - 9.8, XM + 9.8, TOP - 0.25, 18.1, 0.12)
            for s in (-1, 1):
                a, b = sorted((XM + s * 1.95, XM + s * mid))
                kb.plate(k, a, b, 18.1, top, 0.2)
                if k.lod == 0:
                    m = (a + b) / 2
                    for d in (-0.28, 0, 0.28):                     # three bars with pointed ends, rosette above
                        kb.stroke(k, [(m + d, 20.2), (m + d, 21.6), (m + d, 23.45)], 0.13, 0.05, -0.2, (0.3, 1, 1))
                    kb.panel(k, m - 0.56, m + 0.56, 19.3, 23.7, 0.08, 0.25)
                    kb.stroke(k, kb.oval(m, 24.3, 0.34, 0.34, 10) + [(m + 0.34, 24.3)], 0.06, 0.1, -0.2, (1, 1, 1)); kb.boss(k, kb.oval(m, 24.3, 0.2, 0.2, 7), 0.12, -0.2)
                    s8.block(k, a - 0.06, b + 0.06, 18.1, 18.45, 0.3); s8.block(k, a - 0.05, b + 0.05, 18.95, 19.1, 0.27)
                a, b = sorted((XM + s * 8.6, XM + s * 9.8))
                kb.plate(k, a, b, 18.1, 20.95, 0.16)
                if k.lod < 2:
                    s8.block(k, a - 0.08, b + 0.08, 20.75, 20.97, 0.28)
                    a, b = sorted((XM + s * mid, XM + s * 8.6))
                    s8.block(k, a, b, 20.42, 20.62, 0.16)
                    if k.lod == 0:
                        with k.use("field"):                        # row of small hanging arches
                            n2, band = 9, shapely.box(a, 19.55, b, 20.42)
                            w2 = (b - a) / n2
                            band = band.difference(shapely.union_all([arched(a + w2 * (i + 0.5), 19.5, w2 * 0.56, 0.72)[0] for i in range(n2)]))
                            s8.relief(k, band, 0.13)
                        with k.use("shadow"):
                            s14.sheet(k, s8.box_poly(a, 19.6, b, 20.35), -0.02)
                    s14.moulding(k, curve(s) if s < 0 else curve(s)[::-1], [(0, -0.05), (0.2, 0.0), (0.2, 0.14), (0, 0.18)])
            kb.eaves(k, [(XM - mid, 1.1), (XM - mid, -0.2), (XM + mid, -0.2), (XM + mid, 1.1)], 0.3, 0.42, top - 0.02)
            kb.plate(k, XM - 1.96, XM + 1.96, top - 0.12, top + 0.3, 0.2)   # closes the slit between the two pillars, below the ledge
            k.flat([(XM - mid - 0.3, -0.5), (XM + mid + 0.3, -0.5), (XM + mid + 0.3, 1.1), (XM - mid - 0.3, 1.1)], top + 0.4)
        with k.use("old"):
            for s in (-1, 1):
                obelisk(k, XM + s * 9.2, 0.5, 20.95)


def obelisk(k, x, y, z):
    """Four sided needle covered with scales, on a leafy bulb over a square foot."""
    if k.lod < 2:
        k.box(0.85, 0.85, 0.3, x, y, z); k.box(0.66, 0.66, 0.2, x, y, z + 0.3)
        k.lathe([(0.3, 0.45), (0.28, 0.55), (0.58, 0.95), (0.62, 1.12), (0.42, 1.3)], 12 if k.lod == 0 else 6, x, y, z)
        if k.lod == 0:
            for i in range(8):                                     # leaves
                with k.at(x, y, z, yaw=45 * i), k.at(0, -0.56, 0):
                    kb.boss(k, [(-0.14, 0.75), (0.14, 0.75), (0.17, 1.05), (0, 1.32), (-0.17, 1.05)], 0.12)
    sq = [(x - 0.34, y - 0.34), (x + 0.34, y - 0.34), (x + 0.34, y + 0.34), (x - 0.34, y + 0.34)]
    with k.use("scales"):
        k.pyramid(sq, 4.3 - (1.25 if k.lod < 2 else 0), z=z + (1.25 if k.lod < 2 else 0))


def tower(k):
    sq = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
    with k.at(XM, TY, 0):
        with k.use("field"):
            k.prism(sq(3.14), 25.3, 28.2, top=False, bottom=False)
            k.prism([(-3.14, -1.8), (3.14, -1.8), (3.14, 3.14), (-3.14, 3.14)], 18.0, 25.3, top=False, bottom=False)
        for i in range(4):
            with k.at(yaw=90 * i):
                with k.at(0, -3.14, 0), k.use("white"):             # parapet storey with sunk fields
                    kb.plate(k, -3.14, 3.14, 25.4, 26.0, 0.12)
                    kb.plate(k, -3.14, 3.14, 27.75, 28.3, 0.16)
                    if k.lod < 2:
                        for a, b in ((-3.14, -2.75), (-2.0, -1.5), (1.5, 2.0), (2.75, 3.14)):
                            s8.block(k, a, b, 26.0, 27.75, 0.1)
                    if k.lod == 0:
                        kb.panel(k, -1.0, 1.0, 26.4, 27.4, 0.14, 0.1)
                        for s in (-1, 1):                          # frames of the sunk fields at both sides
                            a, b = sorted((s * 2.05, s * 2.7))
                            kb.panel(k, a, b, 26.2, 27.6, 0.1, 0.08)
                with k.at(0, -HALF, 0):
                    top = kb.arc_line(0, 37.0, 1.55, 1.2, 9 if k.lod < 2 else 4)
                    win = kb.round_top(k, 0, 29.85, 2.05, 4.62)
                    kb.storey(k, HALF, 28.3, 36.75, win, 35.75, Polygon([(-HALF, 27.9), (HALF, 27.9), (HALF, 37.0), *top[::-1], (-HALF, 37.0)]), "field", "white", w=1.0, gap=1.2)
                    kb.sash(k, win, 0.28, "green", 0.1, 0.07, (0,), (31.4, 33.0))
                    with k.use("white"):
                        if k.lod < 2:
                            s8.sill(k, 0, 29.85, 3.2, 0.3, 0.22)
                            s8.block(k, -1.3, 1.3, 28.9, 29.5, 0.1)
                            s8.relief(k, Polygon(s4.circle(0, 36.6, 1.22, 16)).difference(Polygon(s4.circle(0, 36.6, 1.03, 16))), 0.16)
                        kb.clock_cornice(k, HALF, 36.75, 0.88, 0.75, 1.55, 1.2)
                    if k.lod < 2:
                        s14.clock(k, 0, 36.6, 1.04, -0.06, "dial", "hands", hour=8.7)
        with k.use("white"):
            kb.eaves(k, sq(3.14), 0.22, 0.3, 28.1, closed=True)
            k.flat(sq(3.3), 28.4)
        kb.capping(k, sq(3.14), 0.22, 28.4, True)
        with k.use("copper"):
            if k.lod < 2:
                with k.use("patina"):
                    s14.square_turn(k, [(3.1, 38.0), (2.7, 38.4), (2.45, 38.9), (2.5, 39.4), (2.88, 39.85), (3.1, 40.5)], 0.35)
                    s14.square_turn(k, [(1.12, 47.5), (1.55, 47.85), (1.55, 48.2), (1.2, 48.9), (1.0, 49.2)], 0.3)
                s14.square_turn(k, [(3.1, 40.5), (3.12, 41.3), (2.95, 42.1), (2.5, 42.75), (1.95, 43.2), (1.5, 43.6), (1.42, 44.0)], 0.35)
                s14.square_turn(k, [(1.42, 44.0), (1.4, 44.35), (1.12, 44.5), (1.12, 47.5)], 0.3)
                s14.square_turn(k, [(1.0, 49.2), (1.1, 49.5), (0.72, 50.2), (0.47, 51.0), (0.38, 51.8), (0.16, 55.6)], 0.3)
                for i in range(4):
                    with k.at(yaw=90 * i), k.use("slats"), k.at(0, -1.13, 0):
                        s8.relief(k, rect(0, 44.9, 0.95, 2.3)[0], 0.01)
                    with k.at(yaw=90 * i), k.use("patina"):        # small gable over each side of the lantern
                        kb.boss(k, [(-0.9, 48.2), (0.9, 48.2), (0, 48.75)], 0.5, -1.05)
                    if k.lod == 0:
                        for x in (-1.0, 0.0, 1.0):                 # raised seams on the bulge
                            with k.at(yaw=90 * i):
                                k.tube([(x, -2.9, 39.87), (x, -3.11, 40.5), (x, -3.13, 41.3), (x * 0.92, -2.96, 42.1), (x * 0.78, -2.51, 42.76), (x * 0.6, -1.96, 43.2)], 0.07, 4, caps=False)
                k.lathe([(0.16, 55.5), (0.4, 55.8), (0.4, 56.05), (0.15, 56.3), (0.12, 57.0)], 8 if k.lod == 0 else 5)
            else:
                k.frustum(sq(3.4), 1.7, 0.676, z=37.9, top=False)
                k.frustum(sq(2.3), 1.1, 1.35, z=39.6, top=False); k.frustum(sq(3.1), 3.3, 0.45, z=40.7, top=True)
                k.prism(sq(1.2), 44.0, 48.2, top=True); k.pyramid(sq(1.15), 7.6, z=48.2)
        with k.use("gold"):
            if k.lod < 2:
                k.sphere(0.52, z=57.45, n=9 if k.lod == 0 else 5)
                s4.cross(k, 2.2, "gold", 0, 0, 57.9, t=0.14)


def sides(k):
    """Long sides, side arms and choir."""
    ring = RING if k.lod < 2 else [p for i, p in enumerate(RING) if i not in (4, 6, 9, 13, 15, 17, 21, 23, 25)]
    n = len(ring)
    with k.use("stone"):
        for i in range(1, n) if k.lod < 2 else (1, n - 1):
            a, b = ring[i], ring[(i + 1) % n]
            with k.along(a, b) as L:
                kb.plate(k, 0, L, FOOT, 1.2 if i > 4 else BASE + 0.4, 0.16)
    for i in range(1, n):
        a, b = ring[i], ring[(i + 1) % n]
        L0 = math.dist(a, b)
        own, blind, strips = [], [], []
        if L0 > 15:                                                # nave: a blind window beside the front, then two real ones
            t = [3.8, 9.3, 17.0]
            strips = [(0, 1.5), (6.3, 7.5), (11.3, 12.5), (13.6, 14.9), (19.0, L0)]
            if i > 5:                                              # this wall runs towards the front
                own, blind = [L0 - x for x in t[1:]], [L0 - t[0]]
                strips = [(L0 - q, L0 - p) for p, q in strips]
            else:
                own, blind = t[1:], [t[0]]
        elif k.lod < 2 and 2.4 < L0 < 3.5 and (abs(a[0]) > 12 and abs(b[0]) > 12) and i not in (2, 26):
            own = [L0 / 2] if i in (4, 5, 6, 22, 23, 24) else []
            strips = [(0, 0.35), (L0 - 0.35, L0)] if own else [(0, 0.6), (L0 - 0.6, L0)]
        elif L0 > 6:
            blind, strips = [L0 / 2], [(0, 1.1), (L0 - 1.1, L0)]
        elif k.lod < 2 and L0 > 1.5 and i > 10:
            strips = [(0, 0.45), (L0 - 0.45, L0)]
        with k.along(a, b) as L:
            ops = [tall_window(k, x) if L0 > 5 else segmental(x, 7.45, 1.5, 4.6, 0.25) for x in own]
            with k.use("side"):
                k.wall(1, 1, kb.pierced(k, ops, 0.35, "glass"), 0.35, outline=shapely.box(0, FOOT, L, TOP - 0.05), reveal="trim")
            for x, o in zip(own, ops):
                if L0 < 5:
                    kb.sash(k, o, 0.34, "green", 0.1, 0.07, (x,), (9.2, 10.9))
            if L0 > 15 and k.lod == 0:                             # rain pipes, hopper below the cornice
                with k.use("sheet"):
                    for x in ((6.25, L0 - 0.3) if i < 6 else (L0 - 6.25, 0.3)):
                        k.box(0.14, 0.14, CORN - 0.6 - BASE, x, -0.22, BASE); k.box(0.3, 0.24, 0.35, x, -0.24, CORN - 0.6)
            with k.use("trim"):
                for x in own:
                    if L0 < 5 and k.lod < 2:
                        s8.frame(k, segmental(x, 7.45, 1.5, 4.6, 0.25), 0.26, 0.1); s8.sill(k, x, 7.45, 2.2, 0.22, 0.16)
                for x in blind:
                    kb.field(k, segmental(x, 7.45, 2.1, 4.75, 0.32)[0], 0.06)
                    if k.lod == 0:
                        s8.frame(k, segmental(x, 7.45, 2.1, 4.75, 0.32), 0.3, 0.12); s8.sill(k, x, 7.45, 3.0, 0.26, 0.2)
                for p, q in strips:
                    kb.plate(k, max(p, 0), min(q, L), 1.2 if i > 4 else BASE + 0.4, 13.8, 0.12)
                kb.plate(k, 0, L, 13.8, CORN + 0.05, 0.13)
    with k.use("trim"):
        kb.eaves(k, ring, OUT, TOP - CORN, CORN, closed=True)
    kb.capping(k, ring, OUT, TOP, True)


def roof(k):
    e, o = TOP - 0.06, OUT - 0.04
    p, q = (XM, Y0 + 1.0, RIDGE), (-1.7, 12.6, RIDGE)
    left, right = (XL - o, Y0 + 1.0), (XR + o, Y0 + 1.0)
    choir = [(6.0, 11.6), (5.45, 20.2), (3.95, 21.8), (1.3, 22.95), (-2.05, 23.3), (-5.15, 22.85), (-7.85, 21.75), (-10.0, 20.3), (-11.4, 18.4), (-11.3, 11.6)]
    if k.lod == 2:
        choir = [choir[i] for i in (0, 1, 3, 5, 7, 8, 9)]
    with k.use("tiles"):
        k.face([(*right, e), (XR + o, 11.6, e), (-1.0, 11.6, RIDGE), p]); k.face([(XL - o, 11.6, e), (*left, e), p, (-1.0, 11.6, RIDGE)])
        ring = [(choir[0]), *choir[1:]]
        for a, b in zip(ring[:-1], ring[1:]):
            k.face([(*a, e), (*b, e), q])
        k.face([(XR + o, 11.6, e), (*ring[0], e), q, (-1.0, 11.6, RIDGE)])
        k.face([(*ring[-1], e), (XL - o, 11.6, e), (-1.0, 11.6, RIDGE), q])
        k.face([(*right, e - 0.0), p, (*left, e)][::-1])               # end behind the gables of the front
        for s, peak, arm in ((-1, (-6.3, 3.2, RIDGE - 0.7), [(-9.0, 10.9), (-12.4, 10.75), (-13.75, 10.65), (-15.25, 7.7), (-16.05, 4.25), (-15.85, 0.95), (-14.85, -1.9), (-13.0, -4.35), (-9.0, -4.35)]),
                             (1, (6.0, 4.2, RIDGE - 0.7), [(8.0, -3.4), (12.55, -3.4), (14.7, -0.55), (15.7, 2.25), (15.7, 5.65), (14.6, 8.6), (12.95, 10.9), (12.9, 12.0), (8.0, 12.0)])):
            if k.lod == 2:
                arm = [arm[i] for i in (0, 1, 3, 5, 7, 8)]
            inner = (XM, peak[1], RIDGE - 0.7)
            for a, b in zip(arm[1:-2], arm[2:-1]):
                k.face([(*a, e), (*b, e), peak])
            k.face([(XM, arm[0][1], e), (*arm[1], e), peak, inner]); k.face([(*arm[-2], e), (XM, arm[-1][1], e), inner, peak])
        if k.lod == 0:
            k.tube([(XM, Y0 + 6.2, RIDGE + 0.03), (-1.0, 11.6, RIDGE + 0.03), (q[0], q[1], RIDGE + 0.03)], 0.14, 5, caps=False)
            for g in choir:                                        # tiles along the hips of the choir
                k.tube([(*g, e + 0.04), (q[0], q[1], RIDGE)], 0.1, 4, caps=False)
            for s, x0, x1 in ((1, XR + o, -0.7), (-1, XL - o, -0.7)):      # snow guards
                for j in range(18):
                    y, t = Y0 + 2.0 + 0.95 * j, 0.09
                    x, z = x0 + (x1 - x0) * t, e + (RIDGE - e) * t
                    with k.use("iron"):
                        g = [(x, y - 0.08, z), (x, y + 0.08, z), (x, y, z + 0.2)]
                        k.face(g if s > 0 else g[::-1])
    kb.lightning(k, [(q[0], q[1], RIDGE)], 1.6)
    with k.use("copper"):                                          # sheet over the main cornice of the front
        k.flat([(XL - OUT, Y0 - OUT), (XR + OUT, Y0 - OUT), (XR + OUT, Y0 + 1.05), (XL - OUT, Y0 + 1.05)], TOP + 0.01)


def sacristy(k):
    ring = [(4.6, 11.6), (14.79, 11.6), (14.57, 19.33), (4.6, 18.93)]
    for i in (0, 1, 2):
        with k.along(ring[i], ring[i + 1]) as L:
            ops = [rect(L * (j + 0.5) / 3, 2.6, 1.0, 1.9) for j in range(3)] if i else []
            with k.use("side"):
                k.wall(1, 1, kb.pierced(k, ops, 0.25, "glass"), 0.25, outline=shapely.box(0, FOOT + 1, L, 6.0), reveal="trim")
            with k.use("trim"):
                for op in ops:
                    s8.frame(k, op, 0.2, 0.08)
    with k.use("trim"):
        kb.eaves(k, [ring[0], ring[1], ring[2], ring[3]], 0.35, 0.4, 5.6)
    with k.use("tiles"):
        a, b, c, d = (4.6, 11.25), (15.14, 11.25), (14.92, 19.68), (4.6, 19.28)
        k.face([(*a, 5.96), (*b, 5.96), (11.0, 15.4, 9.4), (4.6, 15.3, 9.4)]); k.face([(*b, 5.96), (*c, 5.96), (11.0, 15.4, 9.4)]); k.face([(*c, 5.96), (*d, 5.96), (4.6, 15.3, 9.4), (11.0, 15.4, 9.4)])


def build(k):
    materials(k)
    kb.calm_walls(k)
    facade(k)
    sides(k)
    roof(k)
    sacristy(k)
    tower(k)
    k.lamp(XM - 2.4, Y0 - 1.0, 3.0, 8); k.lamp(XM + 2.4, Y0 - 1.0, 3.0, 8)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 860), views=[
            ((-0.6, -100, 0.5), (-0.4, -23, 26), 43), ((-32.5, -51.2, 0.5), (-4, -18, 24), 60), ((-9, -42, 1), (-1, -23, 7), 42),
            ((-55, -8, 1.5), (-10, -4, 14), 50), ((-55, 50, 55), (0, 0, 14), 42), ((60, -40, 60), (0, -4, 16), 42)])
    else:
        s8.export("krisztina_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w215135898"], rays=(56, 32, 24),
                  info={"name": "Havas Boldogasszony Church (Krisztinaváros)", "year": "1797", "architect": "Kristóf Hikisch"})
