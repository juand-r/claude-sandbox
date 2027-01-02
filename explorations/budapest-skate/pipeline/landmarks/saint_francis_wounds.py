"""Church of Saint Francis' Wounds (Szent Ferenc sebei), Fo utca 43: built 1731 to 1757 for the Franciscans, one tower at the right end of the front; light blue with cream pillars since the last restoration.

Measured: outline from the map (front 26.0 m). Heights from photographs 05 and 06 of 2015 (full frames with known focal length, 3 pixels off): main cornice 16.9, its arch 18.75, shoulders of the
gable 25.5, top of the gable 28.7, tower cornices 27.15 and 36.6, ball 53.1, cross 55.5 m. A third view from far away (08) gives the same height for the tower and the profile of the helmet.
Lower part of the front (plinth 3.1, door 2.5 wide, niches 5.7 to 9.3) from 01, colours from 01 to 04 of 2021.
Guessed: side walls and choir with their windows, slopes of the roof behind the gable (plan from the aerial photograph).

z = 0 lies 104.28 m above the sea, about at the pavement in Fo utca.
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

E, N, FRONT, GROUND = -128.7, 1054.5, 270.0, 104.28
Y0 = -16.8                                          # plane of the front
XL, XR, XM = -12.0, 13.95, -1.93                    # ends of the front, axis of door and gable
FOOT = -1.9
PLINTH = 3.1
CAP = 14.7                                          # top of the big capitals
CORN, TOP = 15.8, 16.9                              # main cornice
ARCH = 3.85                                         # half width of its arch
OUT = 1.2                                           # how far it stands out
SHOULDER, GABLE = 25.5, 28.7
TX, TY = 10.745, -13.6                              # axis of the tower
TOWER = [(3.2, 16.5, 19.35), (3.0, 19.35, 27.15), (2.85, 27.15, 36.57)]      # half width, from, to
PILLARS = [(-12.0, -10.6, 0.3), (-8.25, -6.86, 0.4), (-6.64, -5.64, 0.22), (1.6, 2.75, 0.22), (3.05, 4.6, 0.4), (6.64, 7.76, 0.26), (12.8, 13.95, 0.3)]


def materials(k):
    """Painted plaster as after the restoration of 2021: clean, so its roughness stays below 0.7 (weathered() in web/src/world/models.js puts rain streaks on rougher walls)."""
    k.material("field", "#7a9da4", rough=0.68, vary=0.05)
    k.material("cream", "#cdbaab", rough=0.68, vary=0.05)
    k.material("plinth", "#b09c8f", rough=0.69, vary=0.06)
    k.material("shadow", "#56707a", rough=0.68, vary=0.05)
    k.material("statue", "#bba594", vary=0.12)
    k.material("portal", "#a1968a", pattern="ashlar", size=(0.9, 0.42), line=0.01, color2="#80766b", vary=0.16)
    k.material("glass", "#353a3c", rough=0.15, kind="window", pattern="panes", size=(0.36, 0.42), line=0.035, color2="#b0752b", lit=0.3)
    k.material("louvre", "#5a3b24", pattern="planks", size=(3.0, 0.14), line=0.05, color2="#26170d", vary=0.1)
    k.material("wood", "#b97c34", rough=0.6, vary=0.08)
    k.material("door", "#2f2926", rough=0.6, pattern="planks", size=(0.35, 5.0), line=0.02, color2="#1b1512", vary=0.1)
    k.material("tiles", "#9a5540", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#6d3a2c", vary=0.2)
    k.material("copper", "#659a84", rough=0.65, pattern="seams", size=(0.55, 4.0), line=0.03, color2="#3f6c5c", vary=0.22)
    k.material("gold", "#c59a3f", rough=0.3, metal=0.8)
    k.material("iron", "#2b2d2d", rough=0.5, metal=0.5)
    k.material("dial", "#e9e8e2", rough=0.5)
    k.material("sheet", "#4a4f4d", rough=0.6, metal=0.3)


def coil(x, z, w, h, way, n=26):
    """Points of a flat spiral with rounded corners, as at both ends of the gable: from outside inwards, 2.6 turns."""
    out = []
    for i in range(n):
        q = i / (n - 1)
        a, f = math.pi / 2 + way * 2.6 * 2 * math.pi * q, 1 - 0.86 * q
        c, d = math.cos(a), math.sin(a)
        out.append((x + f * w * math.copysign(abs(c) ** 0.62, c), z + f * h * math.copysign(abs(d) ** 0.62, d)))
    return out


def shoulder(s, n):
    """Outline of one wing of the gable from the middle block down to the scroll and the cornice. s = -1 left, 1 right."""
    q = [(8.3 - 1.93 * math.cos(t), 24.3 - 3.7 * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)]        # hollow curve, distance from the axis
    q += [(8.9, 20.75), (9.6, 20.75), (10.1, 20.3), (10.22, 19.5), (10.22, 16.3)]
    return [(XM + s * x, z) for x, z in q]


def gable(k):
    """Wall above the main cornice between two scrolls."""
    n = 6 if k.lod < 2 else 3
    left, right = shoulder(-1, n), shoulder(1, n)
    ring = [*left[::-1], (left[0][0], SHOULDER), (right[0][0], SHOULDER), *right]
    arch = Polygon(kb.arc_line(XM, CORN + 0.4, ARCH, 1.85, 8 if k.lod < 2 else 4) + [(XM + ARCH, 16.0), (XM - ARCH, 16.0)])
    body = Polygon(ring).buffer(0).difference(arch.buffer(0))
    with k.use("cream"):
        kb.field(k, body, 0.02)
        with k.at(yaw=180):                                                   # its back
            s8.relief(k, shapely.affinity.scale(Polygon(ring).buffer(0), -1, 1, origin=(0, 0)), 0.75)
        for a, b, d in ((-6.35, -5.45, 0.28), (-5.1, -3.6, 0.22), (3.6, 5.1, 0.22), (5.45, 6.35, 0.28)):
            kb.plate(k, XM + a, XM + b, 17.0, 24.1, d)
        kb.eaves(k, [(XM - 6.35, 0.7), (XM - 6.35, -0.2), (XM + 6.35, -0.2), (XM + 6.35, 0.7)], 0.55, 0.95, SHOULDER - 0.95)
        kb.plate(k, XM - 6.35, XM + 6.35, 24.1, 24.55, 0.2)
        tri = Polygon([(XM - 6.6, SHOULDER), (XM + 6.6, SHOULDER), (XM, GABLE)])
        s8.relief(k, tri, 0.2)
        with k.at(yaw=180):
            s8.relief(k, Polygon([(-x, z) for x, z in tri.exterior.coords[:-1]][::-1]), 0.7)
        for s in (-1, 1):                                                     # sloping edges
            k.beam((XM + s * 6.95, -0.25, SHOULDER + 0.02), (XM, -0.25, GABLE + 0.2), 0.85, 0.34)
            if k.lod < 2:
                s8.obelisk(k, 1.7, XM + s * 6.2, 0.25, SHOULDER + 0.02)
        if k.lod < 2:
            c = Polygon(s4.circle(XM, 20.9, 1.0, 14 if k.lod == 0 else 8))
            c = shapely.affinity.scale(c, 1.35, 1.12)
            s8.relief(k, shapely.affinity.scale(c, 1.22, 1.22).difference(c), 0.1)
            s14.moulding(k, [(XM - 2.45, 22.25), (XM - 1.5, 22.25), (XM - 0.9, 22.75), (XM, 23.05), (XM + 0.9, 22.75), (XM + 1.5, 22.25), (XM + 2.45, 22.25)], [(0, 0), (0.28, 0.12), (0.28, 0.24), (0, 0.32)])
            for s in (-1, 1):                                                 # scrolls
                if k.lod:
                    s8.relief(k, shapely.affinity.scale(Polygon(s4.circle(XM + s * 9.35, 19.65, 0.72, 6)), 1.0, 0.78), 0.2)
                else:
                    kb.stroke(k, coil(XM + s * 9.32, 19.62, 0.84, 0.72, s), 0.085, 0.16, 0, (1, 1, 1))
            if k.lod == 0:                                                    # ledges round the oval and over it, feet of the posts
                kb.stroke(k, kb.oval(XM, 20.9, 1.45, 1.24, 20) + [(XM + 1.45, 20.9)], 0.09, 0.2, 0, (1, 1, 1))
                s8.relief(k, Polygon([(XM - 0.2, 21.95), (XM + 0.2, 21.95), (XM + 0.3, 22.9), (XM - 0.3, 22.9)]), 0.24)
                for s in (-1, 1):
                    s8.block(k, XM + s * 1.75 - 0.3, XM + s * 1.75 + 0.3, 19.55, 19.72, 0.16)
    with k.use("field"):
        mid = shapely.box(XM - 3.4, 16.5, XM + 3.4, 23.95).difference(Polygon(kb.arc_line(XM, TOP - 0.1, ARCH + 0.3, 1.9, 8 if k.lod < 2 else 4) + [(XM + 5, 16.4), (XM - 5, 16.4)]).buffer(0))
        kb.field(k, mid, 0.035)
        for s in (-1, 1):
            wing = Polygon([(XM + s * 6.75, 17.6), (XM + s * 8.35, 17.6), (XM + s * 8.35, 20.0), (XM + s * 7.7, 20.25), (XM + s * 7.1, 20.85), (XM + s * 6.75, 21.5)]).buffer(0)
            kb.field(k, wing, 0.035)
    if k.lod < 2:
        with k.use("statue"), k.nocollide():
            for s in (-1, 1):                                                 # two bishops with mitre and staff
                x = XM + s * 9.1
                k.box(0.7, 0.6, 0.3, x, 0.3, 20.7)
                kb.figure(k, 2.15, x, 0.3, 21.0, s * 12, "robe", kb.CLOAK + kb.MITRE, 0.055, 620)
                if k.lod == 0:
                    k.tube([(x + s * 0.42, 0.0, 21.0), (x + s * 0.42, 0.0, 23.3), (x + s * 0.55, 0.0, 23.5), (x + s * 0.68, 0.0, 23.3), (x + s * 0.56, 0.0, 23.15)], 0.03, 4, caps=False)
        kb.wrought_cross(k, 2.1, XM, -0.2, GABLE + 0.3, 0.032)


def facade(k):
    with k.at(0, Y0, 0):
        crown = kb.arc_line(XM, CORN + 0.3, ARCH, 1.85, 8 if k.lod < 2 else 4)
        outline = Polygon([(XL, FOOT), (XR, FOOT), (XR, TOP - 0.05), (XM + ARCH, TOP - 0.05), *[p for p in crown[::-1] if p[1] > TOP - 0.05], (XM - ARCH, TOP - 0.05), (XL, TOP - 0.05)])
        big = segmental(XM, 9.45, 2.86, 4.82, 0.65)
        niches = [(-9.65, 5.7, 1.42, 3.6), (XM, 5.75, 1.36, 3.0), (5.97, 5.7, 1.42, 3.6)]
        bell = kb.round_top(k, 10.73, 10.65, 1.5, 3.1)
        yellow = segmental(10.73, 5.95, 1.5, 2.6, 0.35)
        door = kb.round_top(k, XM, -1.0, 2.5, 3.8, "door")
        with k.use("field"):
            k.wall(1, 1, kb.pierced(k, [big], 0.35, "glass", 6, 8, False) + kb.pierced(k, [yellow], 0.35, "glass", 4, 6, False) + [bell] + ([arched(*n, "open") for n in niches] if k.lod < 2 else []), 0.35, outline=outline.intersection(shapely.box(XL, PLINTH, XR, 30)), reveal="cream")
        kb.sash(k, big, 0.34, "wood", 0.13, 0.07, (XM,), (12.3,)); kb.sash(k, yellow, 0.34, "wood", 0.1, 0.06, (10.73,), (7.6,)); kb.sash(k, bell, 0.29, "wood", 0.1, 0.07, (10.73,))
        with k.use("louvre"):
            s = Polygon(bell[0]).buffer(-0.02)
            with k.at(0, 0.3 if k.lod == 0 else -0.02, 0):
                s8.relief(k, s, 0.01)
        with k.use("plinth"):
            k.wall(1, 1, [door, rect(10.8, 0.25, 1.35, 1.9)], 0.35, outline=shapely.box(XL, FOOT, XR, PLINTH + 0.02), reveal="plinth")
        if k.lod < 2:
            for x, z, w, h in niches:
                s8.niche(k, x, z, w, h, "shadow")
                with k.use("shadow"), k.at(0, w / 2 + 0.03, 0):               # dark plate behind the niche, for slits at its edge
                    k.face([(x - w * 0.6, 0, z), (x + w * 0.6, 0, z), (x + w * 0.6, 0, z + h + 0.1), (x - w * 0.6, 0, z + h + 0.1)])
            with k.use("statue"), k.nocollide():                             # Anthony with the child, Mary on clouds with angels' heads, a monk with the cross
                for (x, z, w, h), more in zip(niches, (kb.CHILD, [(0, 0, -0.02, 0.36, 0.26, 0.13), (-0.2, -0.22, -0.14, 0.09, 0.09, 0.1), (0.02, -0.26, -0.15, 0.09, 0.09, 0.1), (0.22, -0.22, -0.14, 0.09, 0.09, 0.1), ("cap", 0.22, 0.05, 1.1, 0.34, 0.08, 0.55, 0.1, 0.05)], [("cap", 0.27, -0.2, 0.9, 0.27, -0.2, 1.75, 0.025, 0.025), ("cap", 0.14, -0.2, 1.62, 0.4, -0.2, 1.62, 0.025, 0.025)])):
                    up = 0.55 if x != XM else 0.36
                    k.box(0.8, 0.5, up, x, 0.05, z); k.box(0.95, 0.6, 0.12, x, 0.05, z)
                    kb.figure(k, 2.2, x, 0.05, z + up, 0, "robe", kb.CLOAK + more, 0.05, 720)
                    kb.halo(k, x, z + up + 2.08, 0.23 if x != XM else 0.42, 0.22, "gold", 0 if x != XM else 11)
        with k.use("plinth"):
            for a, b, d in PILLARS if k.lod < 2 else ():                      # the plinth steps forward under each pillar
                s8.block(k, a - 0.15 * (a > XL), b + 0.15 * (b < XR), FOOT, PLINTH - 0.05, d + 0.06)
            if k.lod < 2:
                for a, b in ((XL, XM - 3.0), (XM + 3.0, XR)):
                    k.cornice([(a, 0), (b, 0)], 0.3, 0.26, PLINTH - 0.1, kind="simple")
        with k.use("cream"):
            for a, b, d in PILLARS:
                pillar(k, a, b, d)
            kb.plate(k, XL, XM - ARCH, CAP + 0.05, CORN, 0.12)
            kb.plate(k, XM + ARCH, XR, CAP + 0.05, CORN, 0.12)
            step = 0.25
            kb.eaves(k, [(XL, 5.0), (XL, 0), (-8.6, 0), (-8.6, -step), (XM - ARCH, -step)], OUT, TOP - CORN, CORN)
            kb.eaves(k, [(XM + ARCH, -step), (4.9, -step), (4.9, 0), (XR, 0), (XR, 6.2)], OUT, TOP - CORN, CORN)
            curve = kb.arc_line(XM, CORN, ARCH, 1.85, (10, 6, 4)[k.lod])
            full = [(0, 0), (0.12, 0.05), (0.14, 0.2), (0.3, 0.34), (0.32, 0.4), (0.82, 0.44), (0.82, 0.66), (0.9, 0.74), (0.98, 0.9), (1.0, 1.0), (0, 1.12)]
            far = [(0, 0), (1, 0.45), (1, 1), (0, 1.1)]
            s14.moulding(k, curve, [(a * OUT + step, b * (TOP - CORN)) for a, b in (full if k.lod == 0 else far)] + [(0, TOP - CORN + 0.1)])
            if k.lod < 2:
                s8.relief(k, Polygon(curve + kb.arc_line(XM, CORN - 0.55, ARCH, 1.85, 6)[::-1]).buffer(0), 0.14)
            s8.frame(k, big, 0.42, 0.12); s8.frame(k, yellow, 0.3, 0.1); s8.frame(k, bell, 0.3, 0.1)
            if k.lod < 2:
                s8.sill(k, XM, 9.45, 4.0, 0.3, 0.2); s8.sill(k, 10.73, 5.95, 2.4, 0.22, 0.16)
            kb.balcony(k, 10.73, 9.4, 10.62, 2.3)
            small = [(0, 0), (0.3, 0.14), (0.3, 0.27), (0, 0.36)]
            if k.lod < 2:
                s14.moulding(k, [(XM - 2.25, 14.95), (XM - 1.35, 14.95), (XM - 0.6, 15.35), (XM, 15.6), (XM + 0.6, 15.35), (XM + 1.35, 14.95), (XM + 2.25, 14.95)], small)
                s8.relief(k, Polygon([(XM - 0.22, 14.2), (XM + 0.22, 14.2), (XM + 0.36, 15.2), (XM - 0.36, 15.2)]), 0.16)
                for x in (-9.65, 5.97):
                    s14.moulding(k, [(x - 0.98, 9.6), (x - 0.66, 9.72), (x - 0.36, 10.18), (x, 10.36), (x + 0.36, 10.18), (x + 0.66, 9.72), (x + 0.98, 9.6)], small)
                    s8.sill(k, x, 5.7, 2.05, 0.3, 0.2)
                    with k.use("field"):                                      # sunk field in the colour of the wall
                        kb.panel(k, x - 0.72, x + 0.72, 10.95, 13.3, 0.09, 0.05)
            if k.lod == 0:                                                    # dark sheets on sills and ledges, capitals of the doorway lamps
                with k.use("sheet"):
                    for x, z, w, d in ((XM, 9.45, 4.1, 0.34), (10.73, 5.95, 2.5, 0.26), (-9.65, 5.7, 2.1, 0.34), (5.97, 5.7, 2.1, 0.34), (XM, 5.75, 1.9, 0.12)):
                        s8.block(k, x - w / 2, x + w / 2, z, z + 0.035, d)
                    for a, b in ((XL, XM - 3.0), (XM + 3.0, XR)):
                        k.sweep([(0.0, 0.0), (0.31, 0.0), (0.31, 0.035), (0, 0.06)], [(a, 0), (b, 0)], z=PLINTH + 0.16)
        portal(k, door)
        gable(k)


def pillar(k, a, b, d):
    """Tuscan pillar of the front from the plinth to the entablature."""
    kb.plate(k, a, b, PLINTH, CAP, d)
    if k.lod == 2:
        return
    lo, hi = a - 0.16 * (a > XL), b + 0.16 * (b < XR)
    s8.block(k, lo, hi, PLINTH + 0.12, PLINTH + 0.4, d + 0.14)
    s8.block(k, lo, hi, 13.95, 14.12, d + 0.07)
    s8.block(k, lo, hi, 14.35, CAP, d + 0.16)
    s8.block(k, a, b, CAP, CORN, d - 0.02)
    if k.lod == 0:
        s8.block(k, lo + 0.05, hi - 0.05, PLINTH + 0.4, PLINTH + 0.62, d + 0.08)
        s8.block(k, lo, hi, CAP + 0.36, CAP + 0.52, d + 0.1)


def portal(k, door):
    """Stone portal with a broken gable, two angels, the shield of the Franciscans (cross and crossed arms) and a plate with letters."""
    with k.use("portal"):
        s8.frame(k, door, 0.3, 0.2)
        for s in (-1, 1):
            x = XM + s * 2.05
            kb.plate(k, x - 0.5, x + 0.5, FOOT, 2.35, 0.42)
            if k.lod < 2:
                s8.block(k, x - 0.62, x + 0.62, 2.85, 3.05, 0.56)
                with k.at(x, 0, 2.2), k.use("cream"):
                    kb.volutes(k, 0.84, 0.68, 0.46, False, 8)
            if k.lod == 0:
                s8.block(k, x - 0.58, x + 0.58, FOOT, -0.55, 0.5)
                s8.block(k, x - 0.26, x + 0.26, -0.2, 1.9, 0.48)
        if k.lod == 0:                                                        # imposts of the arch, second step of the frame
            for s in (-1, 1):
                s8.block(k, XM + s * 1.42 - 0.24, XM + s * 1.42 + 0.24, 1.35, 1.55, 0.28)
            s8.relief(k, door[0].buffer(0.12, join_style="mitre").difference(door[0]).intersection(s8.box_poly(XM - 2, -1, XM + 2, 4)), 0.27)
            for s in (-1, 1):                                                 # leaves of the door: fields and a ledge below the round part
                with k.use("door"), k.at(0, 0.33, 0):
                    for z0, z1 in ((-0.85, 0.0), (0.12, 1.28)):
                        kb.boss(k, [(XM + s * 0.62 + a * 0.48, z0 if b < 0 else z1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.09, 0, 0.02)
                    s8.block(k, XM + s * 0.62 - 0.6, XM + s * 0.62 + 0.6, 1.36, 1.48, 0.08)
            with k.use("door"), k.at(0, 0.33, 0):
                s8.block(k, XM - 0.05, XM + 0.05, -1.0, 2.75, 0.1)
    with k.use("cream"):
        if k.lod < 2:
            k.cornice([(XM - 2.75, 0), (XM - 2.75, -0.45), (XM + 2.75, -0.45), (XM + 2.75, 0)], 0.4, 0.48, 3.05)
            for s in (-1, 1):                                                 # the halves of the gable
                c = [(XM + s * (2.95 - 1.9 * (1 - math.cos(t))), 3.55 + 1.05 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 6)]
                s8.relief(k, Polygon([(XM + s * 1.05, 3.5), *c[::-1], (XM + s * 2.95, 3.5)]).buffer(0), 0.5)
                s14.moulding(k, c[::-1] if s > 0 else c, [(0.5, -0.12), (0.66, 0.0), (0.7, 0.14), (0, 0.2)])
            s8.block(k, XM - 0.45, XM + 0.45, 3.5, 4.0, 0.42)
        if k.lod == 1:
            s8.relief(k, Polygon(kb.oval(XM, 4.85, 0.8, 0.95, 7)), 0.35)
        if k.lod == 0:
            s8.relief(k, Polygon([(XM - 0.24, 2.65), (XM + 0.24, 2.65), (XM + 0.36, 3.1), (XM - 0.36, 3.1)]), 0.5)
            kb.stroke(k, [(XM - 0.2, 3.02), (XM, 2.94), (XM + 0.2, 3.02)], 0.09, 0.1, -0.5)
    if k.lod == 0:
        with k.use("statue"):
            g = lambda pts: [(XM + x, z) for x, z in pts]
            body = g([(-0.5, 4.0), (0.5, 4.0), (0.74, 4.3), (0.66, 4.62), (0.7, 5.1), (0.52, 5.5), (0.3, 5.62), (0, 5.86), (-0.3, 5.62), (-0.52, 5.5), (-0.7, 5.1), (-0.66, 4.62), (-0.74, 4.3)])
            s8.relief(k, Polygon(body), 0.26)
            kb.stroke(k, body + body[:1], 0.07, 0.12, -0.24, (1, 1, 1))
            kb.boss(k, kb.oval(XM, 4.38, 0.52, 0.22, 10), 0.16, -0.26, 0.04)
            for s in (-1, 1):                                                 # scrolls on both sides, the crossed arms
                kb.stroke(k, [(XM + s * a, z) for a, z in ((0.5, 5.45), (0.82, 5.5), (0.92, 5.2), (0.74, 5.08), (0.7, 5.26))], 0.09, 0.2, -0.1)
                kb.stroke(k, [(XM + s * a, z) for a, z in ((0.68, 4.95), (0.95, 4.72), (1.0, 4.35), (0.78, 4.2), (0.72, 4.4))], 0.1, 0.22, -0.1)
                kb.stroke(k, [(XM + s * a, z) for a, z in ((0.9, 4.2), (0.7, 3.92), (0.3, 3.9), (0.12, 4.05))], 0.09, 0.2, -0.1)
                kb.stroke(k, [(XM + s * 0.42, 4.68), (XM + s * 0.1, 4.86), (XM - s * 0.3, 5.0)], 0.06, 0.08, -0.27, (1.2, 1, 0.8))
            s8.block(k, XM - 0.035, XM + 0.035, 4.85, 5.55, 0.33); s8.block(k, XM - 0.2, XM + 0.2, 5.28, 5.35, 0.33)
    if k.lod < 2:
        with k.use("statue"), k.nocollide():
            for s in (-1, 1):
                with k.at(XM + s * 1.95, -0.3, 4.3, yaw=-s * 25):
                    kb.figure(k, 1.95, 0, 0, 0, 0, "seated", [(a, b, c - 0.42, d, e, f - 0.42, g, h, i) if isinstance(a, str) is False else (a, b, c, d - 0.42, e, f, g - 0.42, h, i) for a, b, c, d, e, f, g, h, i in kb.WINGS] + [("cap", 0, -0.1, 0.5, 0.05, -0.3, 0.1, 0.16, 0.12)], 0.05, 620)
                    k.box(0.5, 0.5, 0.35, 0, 0, -0.35)


def tower(k):
    square = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
    with k.at(TX, TY, 0):
        with k.use("cream"):
            h, a, b = TOWER[0]
            k.prism(square(h), a, b, top=False)
            k.flat(square(h), b)
        for i in range(4):
            with k.at(yaw=90 * i):
                h, a, b = TOWER[1]
                with k.at(0, -h, 0):
                    op = kb.round_top(k, 0, 20.78, 1.66, 3.67)
                    storey(k, h, a, 26.1, op, 19.42, 20.75, 25.3, shapely.box(-h, a, h, b - 0.1))
                h, a, b = TOWER[2]
                with k.at(0, -h, 0):
                    op = kb.round_top(k, 0, 29.4, 1.55, 3.29)
                    top = kb.arc_line(0, 35.9, 1.75, 1.45, 8 if k.lod < 2 else 4)
                    storey(k, h, 28.15, 35.5, op, 28.2, 29.38, 34.3, Polygon([(-h, a), (h, a), (h, 35.9), *top[::-1], (-h, 35.9)]), gap=1.42)
                    with k.use("cream"):
                        kb.plate(k, -h, h, a, 28.15, 0.12)
                        curve = kb.arc_line(0, 35.5, 1.75, 1.45, 10 if k.lod == 0 else 4, wings=(-h - 0.42, h + 0.42))
                        full = [(0, 0), (0.14, 0.05), (0.16, 0.3), (0.38, 0.5), (0.4, 0.8), (0.45, 1.05), (0, 1.12)]
                        s14.moulding(k, curve, (full, [(0, 0), (0.44, 0.5), (0.44, 1.05), (0, 1.1)], [(0, 0), (0.44, 1.05), (0, 1.1)])[k.lod])
                    with k.use("copper"):                                     # small round roof over the clock
                        q = kb.arc_line(0, 36.5, 1.85, 1.52, 6 if k.lod < 2 else 4)
                        for p, r in zip(q[:-1], q[1:]):
                            k.face([(p[0], -0.4, p[1]), (r[0], -0.4, r[1]), (r[0], 1.3, r[1]), (p[0], 1.3, p[1])])
                        for x0, x1 in ((-h - 0.42, -2.4), (2.4, h + 0.42)):    # lids over the level parts of the cornice
                            m = 2.4 * (1 if x0 > 0 else -1)
                            k.face([(x0, -0.42, 36.56), (x1, -0.42, 36.56), (m, 0.5, 36.95)])
                    s14.clock(k, 0, 35.0, 1.28, -0.06, "dial", "iron", hour=10.25) if k.lod < 2 else None
                    if k.lod == 2:
                        with k.use("dial"):
                            k.face([(1.2 * math.cos(math.radians(45 * i + 22.5)), -0.03, 35.0 + 1.2 * math.sin(math.radians(45 * i + 22.5))) for i in range(8)])
        with k.use("cream"):
            kb.eaves(k, square(TOWER[1][0]), 0.45, 1.05, 26.1, closed=True)
            k.flat(square(TOWER[1][0] + 0.45), 27.16)
        helmet(k)


def storey(k, h, z0, z1, op, rail0, rail1, cap, outline, gap=0.0):
    """One side of a storey of the tower: blue wall, arched opening with a balustrade, pillars at the corners. gap: half width of the hole in the upper band for the clock."""
    with k.use("field"):
        k.wall(1, 1, [op], 0.3, outline=outline, glass="louvre", reveal="cream")
    with k.use("cream"):
        w = 0.95
        for s in (-1, 1):
            x = s * (h - w / 2 + 0.0)
            e = 0.18 if k.lod == 2 else 0.0                                   # flat plates have to meet at the corners
            kb.plate(k, x - w / 2 - e * (s < 0), x + w / 2 + e * (s > 0), z0, cap, 0.18)
            if k.lod < 2:
                s8.block(k, x - w / 2, x + w / 2, z0, z0 + 0.45, 0.26)
                with k.at(x, 0, cap - 0.95):
                    kb.volutes(k, w * 0.8, 0.95, 0.2, ring=8)
        e = 0.18 if k.lod == 2 else 0.0
        for a, b in ((-h - e, -gap), (gap, h + e)) if gap else ((-h - e, h + e),):
            kb.plate(k, a, b, cap, z1, 0.14 if k.lod < 2 else 0.18)
        s8.frame(k, op, 0.32, 0.12)
        kb.sash(k, op, 0.29, "wood", 0.08, 0.06, (0,))
        kb.balcony(k, 0, rail0, rail1, 2.4, 0.34)
        if k.lod == 0:
            top = op[0].bounds[3]
            s8.relief(k, Polygon([(-0.18, top - 0.1), (0.18, top - 0.1), (0.3, top + 0.5), (-0.3, top + 0.5)]), 0.2)


def helmet(k):
    """Copper helmet: hollow neck, square bulge with cut corners, open lantern, slender point with ball and cross."""
    with k.use("copper"):
        if k.lod < 2:
            s14.square_turn(k, [(2.5, 36.9), (2.15, 37.6), (1.98, 38.6), (1.96, 39.9), (2.5, 40.15), (2.92, 40.65), (3.05, 41.25), (2.92, 41.85), (2.35, 42.35), (1.5, 42.65)], 0.2)
            s14.square_turn(k, [(1.42, 42.6), (1.36, 43.3), (1.0, 43.9), (0.95, 44.0), (0.95, 46.5), (1.22, 46.7), (1.22, 46.95), (0.85, 47.2), (0.85, 47.65), (0.68, 47.85), (0.6, 48.3), (0.3, 50.2), (0.16, 51.05), (0.28, 51.2), (0.12, 51.45), (0.07, 52.75)], 0.25)
            for i in range(4):
                with k.at(yaw=90 * i), k.use("shadow"):
                    with k.at(0, -0.96, 0):
                        s8.relief(k, arched(0, 44.1, 0.72, 2.1)[0], 0.01)
        else:
            k.frustum([(-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6)], 3.2, 0.75, z=36.7, top=False)
            sq = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
            k.frustum(sq(1.95), 1.4, 1.52, z=39.9, top=False)
            k.frustum(sq(2.96), 1.35, 0.5, z=41.3, top=True)
            k.prism(sq(0.98), 42.65, 46.9, top=True)
            k.pyramid(sq(0.8), 5.9, z=46.9)
    with k.use("gold"):
        k.sphere(0.42, z=53.1, n=(8, 5, 3)[k.lod])
        if k.lod < 2:
            s4.cross(k, 2.0, "gold", 0, 0, 53.5, t=0.1)


def body(k):
    """Nave and choir behind the front."""
    nave = [(XL, Y0 + 5.0), (XL, Y0), (XR, Y0), (XR, -10.4), (11.02, -10.4), (11.02, 10.6), (6.65, 10.65), (6.74, 19.66), (5.42, 21.65), (-4.96, 21.72), (-6.06, 19.08), (-5.94, 10.62), (-11.68, 10.2)]
    n = len(nave)
    for i in list(range(2, n)) + [0]:
        a, b = nave[i], nave[(i + 1) % n]
        choir = i in (6, 7, 8, 9, 10)
        top = 15.4 if choir else TOP - 0.05
        with k.along(a, b) as L:
            ops = []
            if L > 8:
                m = 3 if L > 15 else 1
                ops = [kb.round_top(k, L * (j + 0.5) / m, 8.6, 1.9, 4.4) for j in range(m)]
            with k.use("field"):
                k.wall(1, 1, ops, 0.3, outline=shapely.box(0, FOOT, L, top), reveal="cream")
            with k.use("cream"):
                for o in ops:
                    s8.frame(k, o, 0.3, 0.1)
                if i > 2:
                    kb.eaves(k, [(0, 0), (L, 0)], 0.45, 0.6, top - 0.6)
    o = 0.44
    xr, xl, y1 = 11.02 + o, -11.8 - o, 10.6 + o
    mid, ridge, end, e = -0.4, 27.2, 7.4, TOP - 0.05
    with k.use("tiles"):
        k.face([(xr, Y0 + 0.7, e), (xr, y1, e), (mid, end, ridge), (mid, Y0 + 0.7, ridge)])
        k.face([(xl, y1, e), (xl, Y0 + 0.7, e), (mid, Y0 + 0.7, ridge), (mid, end, ridge)])
        k.face([(xr, y1, e), (xl, y1, e), (mid, end, ridge)])
        z = 15.4
        a = [(7.2, 9.6), (7.3, 19.9), (5.7, 22.15), (-5.2, 22.2), (-6.6, 19.2), (-6.5, 9.6)]
        p, q = (0.3, 9.0, 24.2), (0.3, 15.8, 24.2)
        k.face([(*a[0], z), (*a[1], z), q, p]); k.face([(*a[1], z), (*a[2], z), q]); k.face([(*a[2], z), (*a[3], z), q]); k.face([(*a[3], z), (*a[4], z), q]); k.face([(*a[4], z), (*a[5], z), p, q])
        if k.lod == 0:
            k.tube([(mid, Y0 + 0.7, ridge + 0.03), (mid, end, ridge + 0.03)], 0.14, 5, caps=False); k.tube([p, q], 0.14, 5, caps=False)
    with k.use("cream"):                                                      # end wall of the roof behind the gable
        k.face([(xl, Y0 + 0.72, e), (xr, Y0 + 0.72, e), (mid, Y0 + 0.72, ridge)])
    with k.use("copper"):
        k.flat([(6.4, Y0 + 0.1), (XR + 1.1, Y0 + 0.1), (XR + 1.1, -10.7), (6.4, -10.7)], TOP + 0.02)
        k.flat([(XL - 1.1, Y0 + 0.03), (6.4, Y0 + 0.03), (6.4, Y0 + 0.9), (XL - 1.1, Y0 + 0.9)], TOP + 0.01)


def build(k):
    materials(k)
    kb.calm_walls(k)
    facade(k)
    body(k)
    tower(k)
    k.lamp(XM, Y0 - 1.5, 3.4, 12)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 860), views=[
            ((-4.5, -36.3, 1.5), (-0.5, -16.8, 17), 82), ((25.7, -32.9, 1.4), (8, -16.8, 22), 80), ((-19.4, -34.2, 1.5), (2, -16.8, 19), 80),
            ((-3, -34, 2), (-2, -16.8, 6), 50), ((70, 70, 45), (2, -4, 18), 40), ((-60, 30, 60), (0, 0, 20), 45)])
    else:
        s8.export("saint_francis_wounds", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w327597301"], rays=(56, 32, 24),
                  info={"name": "Szent Ferenc sebei Church", "year": "1757"})
