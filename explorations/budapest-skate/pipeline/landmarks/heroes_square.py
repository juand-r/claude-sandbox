"""Heroes' Square (Hosok tere) with the Millennium Monument, 1896-1929; architect Albert Schickedanz, sculptor Gyorgy Zala and others.

Published: column 36 m, archangel 4.8 m to the head; two colonnades with 14 rulers; seven chieftains on horseback.
Plan: OpenStreetMap (both colonnades, stage of the column, square, fence).  The arcs were fitted to it: centre (19.9, -3.0), outer radius 24.6 m.
Heights: measured in the photographs 01, 02 and 03 of the reference with cameras that were fitted to the plan; they give 36 m and 40.8 m for the column and its angel.
Ledge of the colonnades 3.4 m, columns to 11.0 m, cornice 13.3 m, attics of the inner piers 16.0 m, riders' stage 4.0 m, pedestal of the column 11.8 m.
Paving: read from the rectified photographs 01 and 02 (spirals, nested rectangles, Greek key); the fields farther than 16 m from the axis are only similar to the real ones.
Guessed: back sides of the figures, subjects of the reliefs, back of the stage.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402
import shared_hidden  # noqa: E402

E, N, FRONT = 2873.37, 1929.79, 227.0
site = Site(E, N, FRONT)
LIFT = 0.12                                                        # paved squares lie a kerb's height above the terrain

SQUARE = [(-70.5, -115.7), (57.9, -122.0), (57.9, -118.3), (57.2, -39.3), (56.5, -18.5), (54.5, -7.0), (50.6, 2.3), (48.3, 6.4), (45.7, 10.2), (41.0, 15.7), (35.7, 20.5), (31.1, 23.1), (24.2, 26.0),
          (16.7, 27.0), (-3.1, 26.5), (-18.8, 26.0), (-27.1, 25.0), (-33.2, 22.9), (-38.7, 19.6), (-43.8, 15.3), (-51.0, 7.6), (-56.2, -0.6), (-59.6, -6.8), (-63.0, -16.0), (-65.2, -32.8), (-70.1, -110.5)]

CX, CY = 19.9, -3.0                                                # centre of the arc of the right colonnade; the left one is its mirror image
STEP = 11.0                                                        # degrees from statue to statue
LEDGE, SOFFIT, ROOF = 3.4, 11.0, 13.8
AXIS = -17.0                                                       # y of the column

# Profiles (out, up).  BASE: base of the colonnade, out from the face of its plinth.  ENT: entablature above SOFFIT, out from the architrave.
BASE = [(0.88, -1.6), (0.88, 0.62), (0.82, 0.64), (0.82, 1.28), (0.68, 1.34), (0.43, 1.44), (0.30, 1.62), (0.16, 1.76), (0.10, 1.80), (0, 1.84), (0, 3.02), (0.08, 3.10), (0.18, 3.22), (0.24, 3.26), (0.24, LEDGE)]
ENT = [(0, 0), (0, 0.30), (0.05, 0.32), (0.05, 0.62), (0.13, 0.68), (0.13, 0.75), (0.03, 0.78), (0.03, 1.45), (0.11, 1.5), (0.11, 1.62), (0.30, 1.66), (0.30, 1.82), (0.80, 1.86), (0.80, 2.05), (0.93, 2.25), (0.93, 2.30), (0.05, 2.45), (0.05, 2.8)]
COARSE = {"base": ([(0.88, -1.6), (0.88, 1.3), (0.30, 1.62), (0, 1.84), (0, 3.1), (0.24, 3.26), (0.24, LEDGE)], [(0.88, -1.6), (0.88, 1.3), (0, 1.84), (0.1, LEDGE)]),
          "ent": ([(0, 0), (0.1, 0.72), (0.03, 0.78), (0.03, 1.5), (0.30, 1.66), (0.80, 1.86), (0.93, 2.28), (0.05, 2.45), (0.05, 2.8)], [(0, 0), (0.1, 1.55), (0.93, 2.2), (0.05, 2.8)])}


def materials(k):
    k.material("stone", "#d3c4a6", rough=0.9, pattern="ashlar", size=(1.25, 0.46), line=0.012, vary=0.11, color2="#a39273")
    k.material("plinth", "#dfd7c6", rough=0.88, pattern="ashlar", size=(1.55, 0.64), line=0.014, vary=0.10, color2="#a59a84")
    k.material("trim", "#dccfb5", rough=0.88, vary=0.10)
    k.material("rough", "#c9b592", rough=0.95, pattern="ashlar", size=(1.05, 0.60), line=0.02, vary=0.19, color2="#a18f70")
    k.material("ornament", "#cdbb97", rough=0.92, pattern="scales", size=(0.30, 0.31), color2="#9c8a69", color3="#b8a681", vary=0.12)
    k.material("bronze", "#738a7e", rough=0.66, metal=0.2, vary=0.30)
    k.material("dark", "#5d7469", rough=0.64, metal=0.25, vary=0.24)
    k.material("gold", "#d2aa48", rough=0.32, metal=1.0, vary=0.04)
    k.material("cover", "#4c4f4a", rough=0.55, metal=0.4, pattern="seams", size=(0.6, 2.0), color2="#383b37")
    k.material("iron", "#94a4ac", rough=0.5, metal=0.3, vary=0.06)
    k.material("grille", "#94a4ac", rough=0.5, metal=0.3, pattern="lattice", size=(0.93, 0.93), line=0.045)
    k.material("granite", "#64665e", rough=0.72, pattern="paving", size=(0.96, 0.48), line=0.010, vary=0.10, color2="#484a44")
    k.material("stripe", "#c9c0ae", rough=0.78, pattern="paving", size=(0.48, 0.48), line=0.010, vary=0.08, color2="#8f887a")
    k.material("cobble", "#89867d", rough=0.9, pattern="paving", size=(0.12, 0.12), line=0.014, vary=0.16, color2="#5f5c54")
    k.material("paving_far", "#7a7a72", rough=0.78, vary=0.08)


def ground(x, y):
    return site.ground(x, y) + LIFT


def pol(r, a):
    """Point of the right colonnade: radius, degrees from its inner end."""
    t = math.radians(87.5 - a)
    return CX + r * math.cos(t), CY + r * math.sin(t)


def turn(a, s=1):
    """Yaw of something that looks from the angle a to the centre of the arc; s = -1 on the left side."""
    return s * (-2.5 - a)


def profile(k, what):
    return {"base": BASE, "ent": ENT}[what] if k.lod == 0 else COARSE[what][k.lod - 1]


def entablature(k, poly):
    """Over a pier: entablature round a footprint, closed below and above."""
    k.sweep(profile(k, "ent"), poly, closed=True, z=SOFFIT); k.flat(poly, SOFFIT, up=False); k.flat(Polygon(poly).buffer(0.06, join_style="mitre"), ROOF)
    S.dentils(k, poly, SOFFIT + 1.45, 0.11, step=0.52, w=0.24, closed=True)
    if k.lod == 0:
        with k.use("ornament"):
            k.sweep([(0.055, 0.33), (0.055, 0.61)], poly, closed=True, z=SOFFIT)


def foot(k, poly):
    with k.use("plinth"):
        k.sweep(profile(k, "base"), poly, closed=True); k.flat(Polygon(poly).buffer(0.24, join_style="mitre"), LEDGE)
    with k.use("cover"):
        k.sweep([(0.15, LEDGE - 0.03), (0.30, LEDGE - 0.03), (0.30, LEDGE + 0.04), (-0.05, LEDGE + 0.05)], poly, closed=True)


def colonnade(k):
    """Right colonnade between its two piers."""
    line = lambda r, a0=-6.0, a1=72.0: [pol(r, a) for a in np.linspace(a0, a1, (20, 10, 5)[k.lod] + 1)]
    front = [(0.12 + o, u) for o, u in profile(k, "base")]; back = [(-4.0 - 0.7 * o, u) for o, u in profile(k, "base")][::-1]
    with k.use("plinth"):
        k.sweep(front + back, line(20.0), caps=False)
    with k.use("cover"):
        k.sweep([(0.27, LEDGE - 0.03), (0.42, LEDGE - 0.03), (0.42, LEDGE + 0.04), (0.02, LEDGE + 0.05)], line(20.0), caps=False)
    ent = profile(k, "ent"); half = 1.25
    with k.use("stone"):
        k.sweep([(half + o, u) for o, u in ent] + [(-half - o, u) for o, u in ent[::-1]] + [(half, 0)], line(22.3), z=SOFFIT, caps=False)
        S.dentils(k, line(22.3 - half), SOFFIT + 1.45, 0.11, step=0.52, w=0.24); S.dentils(k, line(22.3 + half)[::-1], SOFFIT + 1.45, 0.11, step=0.52, w=0.24)
    with k.use("cover"):
        k.sweep([(half + 0.1, 0), (half + 0.1, 0.07), (-half - 0.1, 0.07), (-half - 0.1, 0), (half + 0.1, 0)], line(22.3), z=ROOF, caps=False)
    if k.lod == 0:
        with k.use("ornament"):
            k.sweep([(half + 0.055, 0.33), (half + 0.055, 0.61)], line(22.3), z=SOFFIT)
    with k.use("trim"):
        for i in range(6):
            a = STEP * (i + 0.5)
            for r, square in ((21.4, False), (23.2, True)):
                with k.at(*pol(r, a), LEDGE, yaw=turn(a)):
                    S.column(k, SOFFIT - LEDGE, 0.42 if not square else 0.40, square=square, cap=0.94)
    for i in range(7 if k.lod < 2 else 0):
        a = STEP * i
        with k.at(*pol(21.8, a), LEDGE, yaw=turn(a)), k.use("plinth"):
            k.lathe([(0.94, 0), (0.94, 0.09), (0.82, 0.15), (0.80, 0.45), (0.88, 0.51), (0.88, 0.56), (0, 0.56)], 16)


def inner_pier(k):
    """Pier beside the gap: ashlar block, two columns, attic with a round front towards the gap."""
    foot(k, [(12.95, 16.75), (15.0, 16.75), (15.0, 16.45), (19.45, 16.45), (19.45, 23.4), (15.0, 23.4), (15.0, 23.1), (12.95, 23.1)])
    block = [(15.2, 16.75), (19.1, 16.75), (19.1, 23.1), (15.2, 23.1)]; top = SOFFIT
    with k.use("stone"):
        k.prism(block, LEDGE, top, top=False)
    with k.use("trim"):
        k.sweep([(0.20, LEDGE), (0.20, LEDGE + 0.28), (0.06, LEDGE + 0.42), (0, LEDGE + 0.46)], block, closed=True)
        k.sweep([(0, 9.88), (0.09, 9.94), (0.09, 10.02), (0.03, 10.04)], block, closed=True); k.sweep([(0.03, 10.84), (0.10, 10.88), (0.10, SOFFIT)], block, closed=True)
        for y in (17.35, 22.5):
            with k.at(13.6, y, LEDGE):
                S.column(k, SOFFIT - LEDGE, 0.42, cap=0.94)
            with k.at(15.15, y, LEDGE, yaw=-90):
                k.pilaster(0.80, 0.22, SOFFIT - LEDGE - 0.6); k.box(1.05, 0.40, 0.72, 0, -0.16, SOFFIT - LEDGE - 0.78, bottom=True)
    if k.lod < 2:
        with k.use("ornament"):
            k.sweep([(0.03, 10.04), (0.03, 10.84)], block, closed=True)
    with k.use("stone"):
        entablature(k, [(12.95, 16.75), (14.95, 16.75), (14.95, 16.5), (19.3, 16.5), (19.3, 23.35), (14.95, 23.35), (14.95, 23.1), (12.95, 23.1)])
    yc, xc = 19.92, 14.9
    drum = lambda w, e=0.0: [(19.05 + e, yc - w), (19.05 + e, yc + w), *S.arc(xc, yc, w, 90, 270, k.seg(14, 5))]
    with k.use("trim"):
        k.prism(drum(2.95, 0.1), 13.2, 14.0)
        k.sweep([(0.16, 0), (0.16, 0.10), (0, 0.2), (0, 1.36), (0.08, 1.42), (0.2, 1.50), (0.2, 1.64)], drum(2.5), closed=True, z=14.0); k.flat(Polygon(drum(2.5)).buffer(0.2), 15.64)
    if k.lod == 0:
        with k.use("ornament"):
            k.sweep([(0.012, 0.30), (0.012, 1.28)], drum(2.5), closed=True, z=14.0)
        with k.use("trim"):
            for y, a in ((yc - 2.5, -1), (yc + 2.5, 1)):
                for x in (16.0, 17.35, 18.65):
                    S.disc(k, (x, y + a * 0.03, 14.79), (0, a, 0), 0.40, 0.12, 12); S.disc(k, (x, y + a * 0.05, 14.79), (0, a, 0), 0.17, 0.2, 8)
            for t in (110, 145, 180, 215, 250):
                x, y = S.arc(xc, yc, 2.5, t, t, 1)[0]; S.disc(k, (x, y, 14.79), (math.cos(math.radians(t)), math.sin(math.radians(t)), 0), 0.40, 0.16, 12)
    with k.use("cover"):
        k.prism(drum(2.62, 0.05), 15.64, 16.0)


def outer_pier(k):
    """Pier at the outer end of the arc: square block and stepped pedestal for two figures."""
    a, w, d = 73.2, 3.0, 3.4
    rect4 = lambda e: [(-w / 2 - e, -d / 2 - e), (w / 2 + e, -d / 2 - e), (w / 2 + e, d / 2 + e), (-w / 2 - e, d / 2 + e)]
    with k.at(*pol(22.3, a), 0, yaw=turn(a)):
        foot(k, rect4(0.30))
        with k.use("stone"):
            k.prism(rect4(0), LEDGE, SOFFIT, top=False); entablature(k, rect4(0.12))
        with k.use("trim"):
            k.sweep([(0.20, LEDGE), (0.20, LEDGE + 0.28), (0.06, LEDGE + 0.42), (0, LEDGE + 0.46)], rect4(0), closed=True)
            k.sweep([(0, 9.70), (0.09, 9.76), (0.09, 9.84), (0.03, 9.86)], rect4(0), closed=True); k.sweep([(0.03, 10.84), (0.10, 10.88), (0.10, SOFFIT)], rect4(0), closed=True)
            k.prism(rect4(0.05), 13.7, 14.15); k.sweep([(-0.15, 14.15), (-0.15, 14.35), (-0.42, 14.62), (-0.48, 15.45), (-0.36, 15.62), (-0.36, 15.8), (-0.52, 15.84), (-0.52, 16.2)], rect4(0), closed=True); k.flat(rect4(-0.52), 16.2)
            for x in (-1, 1):
                for y in (-1, 1):
                    S.disc(k, (x * 1.22, y * 1.2, 14.5), (1, 0, 0), 0.30, 0.34, 12)
        if k.lod < 2:
            with k.use("ornament"):
                k.sweep([(0.03, 9.86), (0.03, 10.84)], rect4(0), closed=True)


STAGE = [(-1.4, -23.75), (1.4, -23.75), (1.4, -22.9), (5.5, -22.9), (5.5, -21.3), (6.75, -21.3), (6.75, -13.2), (5.5, -13.2), (5.5, -12.6), (-5.5, -12.6), (-5.5, -13.2), (-6.75, -13.2), (-6.75, -21.3), (-5.5, -21.3), (-5.5, -22.9), (-1.4, -22.9)]
STAGE_TOP = 4.0


def stage(k):
    """Stepped stage of the seven riders."""
    with k.use("plinth"):
        k.sweep([(0.95, -1.2), (0.95, 0.45), (0.72, 0.45), (0.72, 0.95), (0.50, 0.95), (0.50, 1.40), (0.42, 1.46), (0.30, 1.62), (0.12, 2.0), (0.05, 2.3), (0, 2.45), (0, 2.6)] if k.lod < 2 else [(0.95, -1.2), (0.95, 0.45), (0.4, 1.46), (0, 2.6)], STAGE, closed=True)
    with k.use("ornament"):
        k.sweep([(0, 2.6), (0, 3.55)], STAGE, closed=True)
    with k.use("trim"):
        k.sweep([(0, 3.55), (0.10, 3.62), (0.24, 3.80), (0.28, 3.84), (0.28, STAGE_TOP)] if k.lod < 2 else [(0, 3.55), (0.28, STAGE_TOP)], STAGE, closed=True); k.flat(Polygon(STAGE).buffer(0.28, join_style="mitre"), STAGE_TOP)
        with k.at(0, -21.75, STAGE_TOP, scale=(0.62, 1, 1)):
            k.lathe([(2.3, 0), (2.3, 0.12), (2.15, 0.18), (2.02, 0.36), (2.02, 0.44), (0, 0.44)], 24)


def pillar(k):
    """Pedestal and column with the globe."""
    die = lambda e: [(x * (2.1 + e), AXIS + y * (2.1 + e)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    with k.use("trim"):
        k.sweep([(0.62, 4.0), (0.62, 4.42), (0.46, 4.46), (0.40, 4.62), (0.16, 4.92), (0.06, 5.0), (0, 5.08)], die(0), closed=True)
    with k.use("rough"):
        k.prism(die(0), 5.0, 10.4, top=False)
    with k.use("ornament"):
        k.sweep([(0, 10.4), (0.03, 10.4), (0.03, 10.88)], die(0), closed=True)
    with k.use("trim"):
        k.sweep([(0.03, 10.86), (0.10, 10.93), (0.18, 11.08), (0.46, 11.18), (0.46, 11.52), (0.54, 11.72), (0.54, 11.80), (0, 11.88)], die(0), closed=True); k.prism(die(-0.12), 11.8, 12.4)
        k.lathe([(1.84, 12.4), (1.92, 12.52), (1.90, 12.74), (1.70, 12.82), (1.60, 12.95), (1.55, 13.08), (1.62, 13.12), (1.64, 13.26), (1.50, 13.34), (1.30, 13.38), (1.24, 13.45)], 32, 0, AXIS, crease=50)
        with k.at(0, AXIS, 13.45):
            S.shaft(k, 19.5, 1.225, 1.075, 24, rings=2)
    with k.use("dark"):
        with k.at(0, AXIS, 32.95):
            if k.lod == 2:
                k.box(2.9, 2.9, 2.95, bottom=True)
            else:
                S.capital(k, 1.075, 2.95, fine=1)
        k.sphere(0.76, 0, AXIS, 36.52, 20)
    if k.lod == 0:
        with k.use("iron"), k.nocollide():                          # floodlights on the cornice of the pedestal
            for x in (-1, 1):
                for y in (-1, 1):
                    with k.at(x * 2.35, AXIS + y * 2.35, 11.86, yaw=math.degrees(math.atan2(x, -y))):
                        k.box(0.08, 0.08, 0.25)
                        with k.at(0, 0, 0.25, pitch=-40):
                            k.box(0.55, 0.28, 0.36, bottom=True)


def bay(k, w, h=0.95, gate=False):
    """One square panel of the cast-iron fence: frame, diagonals (drawn by the lattice pattern), a ring in the middle, half circles on the four sides."""
    with k.use("grille"):
        q = [[0, 0, 0], [w, 0, 0], [w, 0, h], [0, 0, h]]; uv = [[0, 0], [0.93, 0], [0.93, 0.93], [0, 0.93]]
        k.mesh(np.subtract(q, (0, 0.001, 0)), [[0, 1, 2], [0, 2, 3]], uv=uv); k.mesh(np.add(q, (0, 0.001, 0)), [[2, 1, 0], [3, 2, 0]], uv=uv)
    if k.lod:
        return
    with k.nocollide(), k.use("iron"):
        def strip(p, b=0.032):
            p = np.asarray(p, float); c = p[:-1] + (p[1:] - p[:-1]) / 2; V, F = [], []
            for a, e in zip(p[:-1], p[1:]):
                n = np.array([-(e - a)[1], (e - a)[0]]); n = n / np.linalg.norm(n) * b / 2; m = len(V); V += [[*q2[:1], 0, q2[1]] for q2 in (a - n, e - n, e + n, a + n)]; F += [(m, m + 1, m + 2), (m, m + 2, m + 3), (m + 2, m + 1, m), (m + 3, m + 2, m)]
            k.mesh(np.array(V), F)
        c = (w / 2, h / 2)
        strip(S.arc(*c, 0.135, 0, 360, 5))
        for (x, z), a in (((w / 2, 0), 0), ((w, h / 2), 90), ((w / 2, h), 180), ((0, h / 2), 270)):
            strip(S.arc(x, z, 0.27, a, a + 180, 2))
        strip([(w / 2, 0), (w / 2, h / 2 - 0.13)]); strip([(w / 2, h / 2 + 0.13), (w / 2, h)]); strip([(0, h / 2), (w / 2 - 0.13, h / 2)]); strip([(w / 2 + 0.13, h / 2), (w, h / 2)])


POST = [(0.13, 0), (0.07, 0.10), (0.125, 0.28), (0.055, 0.44), (0.055, 1.10), (0.09, 1.24), (0, 1.36)]


def enclosure(k):
    """Fence around the memorial stone of the heroes, and the stone itself."""
    if k.lod == 2:
        return
    X, Y0, Y1, G, KERB = 6.2, -52.2, -30.9, 1.75, 0.36
    runs = [((-X, Y0), (-G, Y0), 1), ((-G, Y0), (G, Y0), 0), ((G, Y0), (X, Y0), 1), ((X, Y0), (X, Y1), 1), ((X, Y1), (-X, Y1), 1), ((-X, Y1), (-X, Y0), 1)]
    for a, b, kerb in runs:
        za, zb = float(ground(*a)), float(ground(*b)); L = math.hypot(b[0] - a[0], b[1] - a[1]); pitch = math.degrees(math.atan2(zb - za, L))
        with k.along(a, b, za), k.at(roll=pitch):
            if kerb:
                with k.use("plinth"):
                    k.box(L + 0.5, 0.5, KERB + 0.3, L / 2, 0, -0.3)
            n = 2 * max(1, round(L / 1.86)); w = L / n; z = KERB + 0.06
            with k.use("iron"):
                for i in range(0, n + 1, 2 if kerb else n):
                    if k.lod == 0:
                        k.lathe(POST, 5, L * i / n, 0, KERB, crease=80)
                k.beam((0, 0, z + 1.0), (L, 0, z + 1.0), 0.07); k.beam((0, 0, z), (L, 0, z), 0.05)
                if k.lod == 0:
                    for i in range(n):
                        k.box(0.04, 0.03, 0.97, L * i / n + 0.08, 0, z, top=False)
            for i in range(n):
                with k.at(w * i + 0.13, 0, z + 0.02):
                    bay(k, w - 0.10)
    z = float(ground(0, -44.7)); x = 0.15
    with k.use("trim"):
        k.box(7.1, 10.1, 0.17 + 0.4, x, -44.75, z - 0.4); k.box(6.4, 9.4, 0.17, x, -44.75, z + 0.17)
    with k.use("rough"):
        k.box(2.1, 4.6, 0.62, x, -47.0, z + 0.34)
    with k.use("plinth"):
        k.box(2.0, 4.5, 0.05, x, -47.0, z + 0.96); k.box(1.45, 0.05, 0.17, x, -49.31, z + 0.66)


# ---- figures -------------------------------------------------------------------------------------------------------------------------------

RIDERS = [  # name, x, y, yaw, triangles, scale, horse, rider
    ("Arpad", 0.0, -21.35, 0, 2600, 1.70, dict(pose="stand", head=0.55), dict(hat="plume", beard=0.5, prop="sword", shield=True, cloak=1.15, right=((-0.44, -0.04, 1.98), (-0.44, -0.34, 1.96)))),
    ("Elod", 3.35, -20.7, -8, 1900, 1.60, dict(pose="walk", head=0.75, turn=-10), dict(hat="crow", beard=0.9, prop="mace", cloak=0.8)),
    ("Ond", 5.35, -18.6, 44, 1900, 1.60, dict(pose="stand", head=0.35, antlers=True), dict(hat="wings", beard=0.7, prop="spear", cloak=0.7, right=((-0.42, 0.02, 2.00), (-0.42, -0.26, 2.14)))),
    ("Kond", 5.15, -15.4, 74, 1850, 1.60, dict(pose="step", head=0.45), dict(hat="horns", beard=0.4, prop="mace", cloak=0.6, quiver=True, right=((-0.38, -0.08, 1.88), (-0.36, -0.42, 1.80)))),
    ("Tas", -3.30, -20.7, 10, 1900, 1.60, dict(pose="stand", head=0.6, turn=14), dict(hat="cap", beard=0.3, cloak=1.0, look=8)),
    ("Huba", -5.30, -18.4, -52, 1900, 1.60, dict(pose="walk", head=0.5), dict(hat="fur", beard=0.6, prop="flag", cloak=0.7, right=((-0.36, -0.04, 1.98), (-0.34, -0.26, 2.12)))),
    ("Tohotom", -5.15, -15.3, -76, 1850, 1.60, dict(pose="stand", head=0.7), dict(hat="helmet", beard=0.8, cloak=0.9, prop="bow", quiver=True)),
]

UP = ((0.36, -0.06, 1.40), (0.42, -0.24, 1.62))
KINGS = [  # side, place from the inner pier, arguments
    (-1, 6, dict(hat="crown", beard=0.7, dress="robe", prop="cross", halo=True, left=UP)),                                                           # Istvan
    (-1, 5, dict(hat="crown", beard=0.6, dress="coat", halo=True, prop="sword", right=((-0.33, 0.02, 1.16), (-0.24, -0.20, 0.98)), left=((0.34, 0.06, 1.17), (0.18, -0.10, 1.04)))),    # Laszlo
    (-1, 4, dict(hat="cap", beard=0.8, dress="robe", prop="book", right=((-0.32, -0.02, 1.18), (-0.32, -0.18, 1.12)), look=-14)),                      # Konyves Kalman
    (-1, 3, dict(hat="crown", beard=0.5, dress="robe", right=((-0.30, -0.02, 1.15), (-0.06, -0.24, 1.20)))),                                         # Andras II
    (-1, 2, dict(hat="crown", beard=0.9, dress="robe", cloak=1.15, look=16, weight=-1, left=((0.29, 0.0, 1.15), (0.10, -0.23, 1.26)))),                # Bela IV
    (-1, 1, dict(hat="crown", beard=0.3, dress="armour", prop="sword shield", right=((-0.34, 0.0, 1.17), (-0.33, -0.20, 1.02)), left=((0.33, 0.0, 1.16), (0.30, -0.14, 0.92)))),      # Karoly Robert
    (-1, 0, dict(hat="crown", beard=0.8, dress="armour", prop="sword", cloak=1.1, right=((-0.32, -0.02, 1.16), (-0.18, -0.26, 1.04)), look=-10)),      # Nagy Lajos
    (1, 0, dict(hat="plume", beard=0.0, dress="armour", prop="banner", right=((-0.32, -0.02, 1.20), (-0.36, -0.20, 1.34)), left=((0.34, 0.08, 1.17), (0.20, -0.06, 1.02)))),           # Hunyadi
    (1, 1, dict(hat="laurel", beard=0.0, hair=0.9, dress="armour", cloak=1.1, weight=-1, prop="sabre", right=((-0.33, -0.02, 1.17), (-0.30, -0.24, 1.06)))),                             # Matyas
    (1, 2, dict(hat="fur", beard=0.7, dress="coat", cloak=1.0, prop="mace", right=((-0.32, -0.02, 1.16), (-0.24, -0.24, 1.08)))),                      # Bocskai
    (1, 3, dict(hat="cap", beard=0.6, dress="coat", cloak=0.9, prop="sabre", weight=-1, left=((0.33, 0.02, 1.16), (0.24, -0.12, 0.98)))),              # Bethlen
    (1, 4, dict(hat="fur", beard=0.2, dress="coat", cloak=1.0, prop="sabre", right=((-0.34, 0.06, 1.17), (-0.18, -0.10, 1.05)), look=12)),             # Thokoly
    (1, 5, dict(hat="cap", beard=0.0, hair=0.9, dress="coat", cloak=1.1, prop="sabre", right=((-0.42, -0.10, 1.32), (-0.62, -0.30, 1.38)))),            # Rakoczi
    (1, 6, dict(hat=None, beard=0.8, hair=0.3, dress="coat", cloak=0.0, right=((-0.36, -0.12, 1.24), (-0.44, -0.36, 1.32)), left=((0.32, 0.04, 1.15), (0.30, -0.10, 0.92)))),            # Kossuth
]


def archangel(f):
    """Gabriel: robe pressed to the body by the wind, crown held out in the right hand, staff with the double cross in the raised left one, wings upright and close (photographs 01 and 05). 1.8 m to the head."""
    f.group(0.05)
    S.leg(f, (-0.09, 0, 0.93), (-0.12, -0.12, 0.50), (-0.10, -0.04, 0.09), 0.095); S.leg(f, (0.09, 0, 0.93), (0.10, 0.0, 0.50), (0.10, 0.15, 0.10), 0.095)
    S.torso(f, 0.96, group=False)
    S.arm(f, (-0.19, 0.0, 1.40), (-0.31, -0.24, 1.62), (-0.37, -0.50, 1.97), 0.050); S.arm(f, (0.19, 0.0, 1.41), (0.31, -0.05, 1.72), (0.37, -0.12, 2.10), 0.050)
    f.group(0.03, crease=0.012)
    f.cloth((0, 0.0, 1.14), (0.03, 0.08, 0.06), 0.145, 0.25, n=10, amp=0.17, flat=1.12, bulge=-0.05); f.cloth((0, 0, 1.45), (0, 0, 1.05), 0.135, 0.168, n=9, amp=0.07, flat=1.25)
    f.group(0.05, crease=0.02)
    f.chain([(0.08, 0.10, 0.95, 0.09), (0.22, 0.16, 0.50, 0.11), (0.40, 0.22, 0.12, 0.09), (0.50, 0.28, 0.02, 0.04)]); f.chain([(0.0, 0.14, 0.95, 0.09), (0.08, 0.26, 0.45, 0.10), (0.16, 0.38, 0.06, 0.05)])
    S.head(f, 0, -0.02, 1.68, hair=1.0, nod=-6)
    for s in (-1, 1):
        f.group(0.03, crease=0.015)
        f.chain([(s * 0.08, 0.10, 1.36, 0.06), (s * 0.27, 0.22, 1.56, 0.07), (s * 0.43, 0.27, 1.95, 0.06), (s * 0.55, 0.26, 2.44, 0.045)])
        root = [(0.56, 2.42), (0.55, 2.32), (0.53, 2.22), (0.51, 2.12), (0.48, 2.01), (0.45, 1.90), (0.41, 1.79), (0.36, 1.68), (0.30, 1.58), (0.22, 1.48)]
        tip = [(0.64, 2.84), (0.74, 2.77), (0.82, 2.64), (0.87, 2.47), (0.90, 2.27), (0.90, 2.06), (0.88, 1.84), (0.82, 1.62), (0.72, 1.43), (0.56, 1.29)]
        for i, ((x0, z0), (x1, z1)) in enumerate(zip(root, tip)):
            f.group(0.012, crease=0.006); y = 0.27 + 0.022 * (i % 2)
            f.chain([(s * x0, y, z0, 0.055), (s * (x0 * 0.4 + x1 * 0.6), y + 0.02, z0 * 0.4 + z1 * 0.6, 0.060), (s * x1, y + 0.03, z1, 0.022)])


def wheel(f, x, y, z, r):
    f.group(0.006, crease=0.004)
    f.chain([(x, y + r * math.cos(t), z + r * math.sin(t), 0.034) for t in np.linspace(0, 2 * math.pi, 17)]); f.cap((x - 0.07, y, z), (x + 0.07, y, z), 0.07)
    for i in range(4):
        t = math.pi * i / 4; f.cap((x, y - r * math.cos(t), z - r * math.sin(t)), (x, y + r * math.cos(t), z + r * math.sin(t)), 0.020)


def biga(f, war):
    """Chariot with two horses: War with rearing horses and a whip, Peace with walking horses, a palm branch and a billowing cloak."""
    for x, pose in ((-0.42, "rear" if war else "walk"), (0.42, "rear" if war else "step")):
        with f.at(x, -0.80 if war else -0.85, 0, yaw=(4 if x < 0 else -4) * war):
            S.horse(f, pose, head=0.45 if war else 0.8, turn=(-14 if x < 0 else 12))
    f.group(0.01, crease=0.01); f.cap((0, -1.6, 0.98), (0, 0.6, 0.58), 0.035); f.cap((-0.62, -1.25, 1.36), (0.62, -1.25, 1.36), 0.03)
    for x in (-0.55, 0.55):
        wheel(f, x, 0.86, 0.43, 0.43)
    f.group(0.02, crease=0.01); f.box((0, 0.90, 0.50), (0.40, 0.42, 0.04)); f.cloth((0, 0.84, 1.22), (0, 0.84, 0.48), 0.46, 0.40, n=0, amp=0, thick=0.06, side=0, span=236, flat=0.95)
    with f.at(0, 0.94, 0.54, pitch=5 if war else -3):
        if war:
            f.group(0.045, crease=0.012); S.leg(f, (-0.10, 0, 0.93), (-0.16, -0.16, 0.52), (-0.16, -0.06, 0.09)); S.leg(f, (0.10, 0, 0.93), (0.14, 0.06, 0.52), (0.18, 0.22, 0.09)); S.torso(f, 0.96, muscles=True)
            S.arm(f, (-0.20, 0.0, 1.42), (-0.44, 0.02, 1.62), (-0.40, -0.16, 1.92)); S.arm(f, (0.20, 0.0, 1.42), (0.32, -0.22, 1.24), (0.16, -0.50, 1.22)); f.group(0.03, crease=0.01); f.cloth((0, 0, 1.06), (0, 0, 0.70), 0.155, 0.22, n=9, amp=0.08, flat=1.15)
            S.head(f, 0, -0.03, 1.69, hat="wings", hair=0.3); S.rod(f, (-0.40, -0.10, 1.80), (-0.46, -0.50, 2.35), 0.016); f.chain([(-0.46, -0.50, 2.35, 0.014), (-0.40, -0.80, 2.45, 0.012), (-0.28, -1.05, 2.30, 0.010)])
            f.group(0.03, crease=0.012); f.cloth((0, 0.06, 1.50), (0.05, 0.62, 0.72), 0.17, 0.34, n=8, amp=0.17, thick=0.05, side=180, span=200)
        else:
            f.group(0.045, crease=0.012); S.torso(f, 0.96); S.arm(f, (-0.20, 0.0, 1.42), (-0.36, -0.10, 1.26), (-0.28, -0.36, 1.36)); S.arm(f, (0.20, 0.0, 1.42), (0.36, -0.04, 1.62), (0.34, -0.20, 1.86))
            f.group(0.03, crease=0.012); f.cloth((0, 0, 1.14), (0, 0.06, 0.02), 0.15, 0.27, n=11, amp=0.14, flat=1.15); f.cloth((0, 0, 1.45), (0, 0, 1.05), 0.135, 0.17, n=9, amp=0.07, flat=1.25); S.head(f, 0, -0.02, 1.69, hair=0.8, hat="laurel")
            f.group(0.03, crease=0.012); f.cloth((0, 0.10, 1.62), (0, 0.42, 0.35), 0.26, 0.42, n=6, amp=0.13, thick=0.05, side=180, span=200, bulge=0.30)
            f.group(0.012, crease=0.005); p = [(-0.28, -0.36, 1.30, 0.02), (-0.30, -0.42, 1.75, 0.024), (-0.24, -0.22, 2.15, 0.022), (-0.12, 0.12, 2.34, 0.018), (0.0, 0.42, 2.30, 0.010)]; f.chain(p)
            for i in range(9):
                u = 0.9 + i * 0.34; j = int(u); q = np.array(p[j][:3]) * (1 - u + j) + np.array(p[min(j + 1, 4)][:3]) * (u - j)
                for s in (-1, 1):
                    f.cap(q, q + [s * 0.16, 0.10, -0.10], 0.026, 0.008)


def couple(f, work):
    """The pairs over the outer piers. work: Labour and Welfare (man with a scythe, woman with fruit); else Knowledge and Glory (man with a golden statuette, woman with a palm)."""
    with f.at(0.32, -0.04, 0, yaw=10):                             # man
        f.group(0.045, crease=0.012); S.leg(f, (-0.09, 0, 0.93), (-0.13, -0.12, 0.51), (-0.12, 0.02, 0.09)); S.leg(f, (0.09, 0, 0.93), (0.14, 0.04, 0.50), (0.20, 0.10, 0.09)); S.torso(f, 0.96, muscles=True, wide=1.08)
        if work:
            S.arm(f, (-0.21, 0, 1.43), (-0.34, -0.10, 1.20), (-0.20, -0.30, 1.26)); S.arm(f, (0.21, 0, 1.43), (0.38, 0.02, 1.24), (0.40, -0.18, 1.44)); f.group(0.03, crease=0.01); f.cloth((0, 0, 1.05), (0, 0, 0.62), 0.155, 0.20, n=8, amp=0.09, flat=1.15)
            S.rod(f, (0.44, -0.20, 0.02), (0.38, -0.20, 2.15), 0.02); f.group(0.01); f.chain([(0.38, -0.20, 2.13, 0.03), (0.10, -0.26, 2.20, 0.035), (-0.20, -0.28, 2.06, 0.028), (-0.40, -0.26, 1.84, 0.010)])
        else:
            S.arm(f, (-0.21, 0, 1.43), (-0.34, -0.02, 1.18), (-0.30, -0.10, 0.95)); S.arm(f, (0.21, 0, 1.43), (0.42, -0.06, 1.26), (0.66, -0.16, 1.24)); f.group(0.02, crease=0.01); f.chain([(-0.14, -0.10, 0.98, 0.05), (0.12, -0.10, 0.96, 0.05), (0.18, 0.06, 0.92, 0.06), (0.26, 0.16, 0.40, 0.05)])
        S.head(f, 0, -0.01, 1.69, yaw=12, hair=0.2, beard=0.4 if work else 0)
    with f.at(-0.30, 0.05, 0, yaw=-14):                            # woman
        f.group(0.045, crease=0.012); S.torso(f, 0.92, wide=0.92); S.arm(f, (-0.18, 0, 1.36), (-0.32, -0.04, 1.12), (-0.24, -0.26, 1.10)); S.arm(f, (0.18, 0, 1.36), (0.30, 0.0, 1.28), (0.46, -0.10, 1.42))
        f.group(0.03, crease=0.012); f.cloth((0, 0, 1.10), (-0.04, 0.02, 0.02), 0.145, 0.31, n=11, amp=0.15, flat=1.15); f.cloth((0, 0, 1.42), (0, 0, 1.02), 0.13, 0.165, n=9, amp=0.07, flat=1.25); f.cloth((0, 0.05, 1.45), (-0.12, 0.20, 0.10), 0.16, 0.36, n=8, amp=0.16, thick=0.05, side=180, span=190)
        S.head(f, 0, -0.01, 1.63, yaw=-10, hair=0.8, hat="laurel")
        f.group(0.02, crease=0.01)
        if work:
            f.ell((-0.26, -0.30, 1.16), (0.17, 0.13, 0.09)); [f.ell((-0.26 + 0.07 * math.cos(t), -0.30 + 0.07 * math.sin(t), 1.24), (0.045, 0.045, 0.045), k=0.008) for t in np.linspace(0, 5.2, 6)]
        else:
            f.chain([(-0.24, -0.28, 0.9, 0.018), (-0.34, -0.24, 1.6, 0.05), (-0.50, -0.10, 2.05, 0.055), (-0.62, 0.10, 2.2, 0.01)])
    f.solid(1.1, 0.5, 1.6)


def relief(f, seed):
    """Bronze panel of the plinth, 1.94 x 0.94 m, in half relief: a horseman and people beside him, or (every third) only people.  The scenes themselves are not copied."""
    q = np.random.default_rng(seed); s = int(q.choice([-1, 1])); f.group(0.02, crease=0.008); f.box((0, 0.04, 0.47), (0.97, 0.04, 0.47), round_=0.012)
    first = 0.34 if seed % 3 else -0.72
    if seed % 3:
        P = lambda u, y, z, r: (s * (u - 0.38), y, z, r); f.group(0.03, crease=0.008)
        for u, z, a, b in ((-0.22, 0.47, 0.17, 0.16), (0, 0.46, 0.24, 0.13), (0.22, 0.49, 0.16, 0.16)):
            f.ell(P(u, -0.05, z, 0)[:3], (a, 0.10, b))
        f.chain([P(0.27, -0.08, 0.56, 0.11), P(0.42, -0.09, 0.73, 0.075), P(0.50, -0.09, 0.79, 0.055)]); f.chain([P(0.48, -0.09, 0.80, 0.055), P(0.62, -0.09, 0.66, 0.036)])
        for legs in ([(0.24, 0.38, 0.07), (0.46, 0.34, 0.042), (0.44, 0.17, 0.030)], [(0.18, 0.36, 0.06), (0.22, 0.20, 0.036), (0.30, 0.07, 0.030)], [(-0.24, 0.40, 0.085), (-0.34, 0.22, 0.042), (-0.27, 0.06, 0.032)], [(-0.16, 0.36, 0.07), (-0.12, 0.20, 0.036), (-0.18, 0.06, 0.030)]):
            f.chain([P(u, -0.06, z, r) for u, z, r in legs])
        f.chain([P(-0.36, -0.06, 0.54, 0.05), P(-0.47, -0.07, 0.42, 0.045), P(-0.50, -0.06, 0.24, 0.02)]); f.group(0.02, crease=0.008)
        f.chain([P(0.02, -0.13, 0.56, 0.075), P(-0.02, -0.14, 0.76, 0.085)]); f.ell(P(0, -0.15, 0.875, 0)[:3], (0.048, 0.048, 0.055)); f.chain([P(0.04, -0.15, 0.56, 0.06), P(0.12, -0.16, 0.40, 0.045), P(0.06, -0.15, 0.24, 0.035)])
        f.chain([P(0, -0.16, 0.78, 0.045), P(0.14, -0.17, 0.70 + q.uniform(0, 0.12), 0.034), P(0.26, -0.16, 0.80 + q.uniform(-0.1, 0.08), 0.026)]); f.chain([P(-0.06, -0.12, 0.78, 0.07), P(-0.22, -0.10, 0.70, 0.085), P(-0.38, -0.08, 0.72 + q.uniform(-0.1, 0.1), 0.05)])
    for u in np.arange(first, 0.84, 0.20):
        x, h, l = s * (u + q.uniform(-0.03, 0.03)), q.uniform(0.70, 0.84), q.uniform(-0.05, 0.05); y = -0.05 - 0.04 * (round((u - first) / 0.20) % 2); f.group(0.02, crease=0.008)
        f.chain([(x, y + 0.02, 0.10, 0.085), (x + l * 0.4, y, h * 0.55, 0.070), (x + l, y - 0.01, h * 0.80, 0.080)]); f.ell((x + l, y - 0.03, h + 0.03), (0.046, 0.050, 0.056))
        e = q.uniform(-0.18, 0.18) if abs(x) < 0.7 else -0.12 * np.sign(x); f.chain([(x + l, y - 0.05, h * 0.82, 0.040), (x + l + e * 0.6, y - 0.07, h * 0.62, 0.032), (x + l + e, y - 0.06, h * q.uniform(0.45, 1.0), 0.026)])


def figures(k):
    with k.use("bronze"):
        for name, x, y, yaw, tris, scale, horse, rider in RIDERS:
            f = S.Fig(); S.horse(f, **horse); S.rider(f, **rider)
            with k.at(x, y, STAGE_TOP + (0.44 if name == "Arpad" else 0), yaw=yaw, scale=scale):
                f.draw(k, tris, res=0.026)
        for s, i, king in KINGS:
            f = S.Fig(); S.king(f, **king); a = STEP * i; x, y = pol(21.8, a)
            with k.at(s * x, y, LEDGE + 0.56, yaw=turn(a, s), scale=1.55):
                f.draw(k, 820, res=0.019)
        if k.lod < 2:
            for s in (-1, 1):
                for i in range(7):
                    f = S.Fig(); relief(f, 20 + 10 * s + i); a = STEP * i; x, y = pol(19.80, a)
                    with k.at(s * x, y, 1.98, yaw=turn(a, s), scale=(1, 0.65, 1)):
                        f.draw(k, 420, res=0.018, least=60)
        for s in (-1, 1):                                          # War on the left, Peace on the right; both drive towards the gap
            f = S.Fig(); biga(f, s < 0)
            with k.at(s * 16.7, 19.92, 16.0, yaw=-s * 90, scale=2.05):
                f.draw(k, 2700, res=0.028)
            f = S.Fig(); couple(f, s < 0); x, y = pol(22.3, 73.2)
            with k.at(s * x, y, 16.2, yaw=turn(73.2, s), scale=1.65):
                f.draw(k, 1350, res=0.021)
        f = S.Fig(); archangel(f)
        with k.at(0, AXIS, 37.2, scale=1.95):
            f.draw(k, 2600, res=0.024, far=True)
            with k.nocollide():
                k.tube([(0.36, -0.15, 1.10), (0.38, -0.15, 2.22)], 0.018, 6)
    if k.lod < 2:
        with k.use("gold"), k.nocollide():
            with k.at(0, AXIS, 37.2, scale=1.95):
                k.beam((0.38, -0.15, 2.22), (0.385, -0.15, 2.84), 0.034, 0.024); k.beam((0.20, -0.15, 2.52), (0.565, -0.15, 2.52), 0.030, 0.024); k.beam((0.26, -0.15, 2.68), (0.505, -0.15, 2.68), 0.030, 0.024)
                with k.at(-0.375, -0.53, 2.03):                    # the Holy Crown
                    k.lathe([(0, 0), (0.095, 0), (0.10, 0.02), (0.10, 0.085), (0.085, 0.13), (0.045, 0.165), (0, 0.17)], 12); k.box(0.012, 0.012, 0.06, z=0.17); k.box(0.04, 0.012, 0.012, z=0.20)
                    for a in k.ring(8, 0.10):
                        k.box(0.03, 0.012, 0.05, z=0.08)
            x, y = pol(22.3, 73.2)
            with k.at(x, y, 16.2, yaw=turn(73.2), scale=1.65), k.at(0.32, -0.04, 0, yaw=10):          # Glory's statuette
                k.lathe([(0.04, 1.28), (0.02, 1.36), (0.035, 1.46), (0.04, 1.56), (0.02, 1.62), (0.028, 1.66), (0, 1.70)], 7, 0.66, -0.16, 0)
                k.beam((0.60, -0.16, 1.58), (0.76, -0.16, 1.70), 0.03)


# ---- floor ---------------------------------------------------------------------------------------------------------------------------------

U, W = 1.44, 0.48                                                  # distance of the lines of the pattern, their width


def stripe(points, w=W):
    return LineString(points).buffer(w / 2, cap_style="square", join_style="mitre")


def pattern(coarse):
    """Light stripes of the paving; coarse: only those of the axis."""
    out = []
    centres = [-58.6 - 18 * U * i for i in range(3)]
    for yc in centres:                                             # double spirals of the axis; each path runs on into the border of the next field
        right = [(8.16, yc - 15 * U), (8.16, yc + 2 * U), (0.96, yc + 2 * U), (0.96, yc - 2 * U), (5.28, yc - 2 * U), (5.28, yc), (3.84, yc), (3.84, yc - U), (2.40, yc - U), (2.40, yc + U), (6.72, yc + U), (6.72, yc - 3 * U), (-8.16, yc - 3 * U), (-8.16, yc - 20 * U)]
        out += [stripe(right), stripe([(-x, 2 * yc - y) for x, y in right])]
        for w, h in ((5.28, 5 * U), (1.92, 2 * U)):
            m = yc - 9 * U; out.append(stripe([(-w, m - h), (w, m - h), (w, m + h), (-w, m + h), (-w, m - h)]))
    for s in (-1, 1):
        out += [stripe([(s * x, -125), (s * x, -26)]) for x in (11.3, 15.0, 16.0)]
        if coarse:
            continue
        for i in range(34):                                        # Greek key
            y = -124 + 2.88 * i; q = lambda u, v: (s * (12.15 + u), y + v)
            out.append(stripe([q(0, 0), q(0, 2.88), q(1.85, 2.88), q(1.85, 0.96), q(0.64, 0.96), q(0.64, 2.0), q(1.22, 2.0)], 0.30))
        for i in range(4):                                         # the wide fields at the sides: rectangles in rectangles, linked by short pieces
            for j in range(-1, 7):
                x, y = 17.4 + 11.52 * i, -36.0 - 14.4 * j; q = lambda u, v: (s * (x + u), y - v)
                out += [stripe([q(1.4, 0), q(9.9, 0), q(9.9, 11.5), q(4.3, 11.5), q(4.3, 9.0)]), stripe([q(1.4, 0), q(1.4, 11.5)]), stripe([q(3.4, 2.4), q(7.8, 2.4), q(7.8, 7.6), q(3.4, 7.6), q(3.4, 2.4)]), stripe([q(5.6, 7.6), q(5.6, 9.4), q(9.9, 9.4)]),
                        stripe([q(-1.4, 5.7), q(1.4, 5.7)]), stripe([q(9.9, 5.7), q(12.9, 5.7)]), stripe([q(7.0, 11.5), q(7.0, 14.4)])]
    return shapely.union_all(out)


def floor(k):
    square = Polygon(SQUARE)
    ring = lambda r0, r1, s: Polygon(S.arc(s * CX, CY, r1, 87.5 if s > 0 else 92.5, 7 if s > 0 else 173, 24) + S.arc(s * CX, CY, r0, 7 if s > 0 else 173, 87.5 if s > 0 else 92.5, 24))
    walk = shapely.union_all([ring(16.8, 19.4, s) for s in (-1, 1)]); kerb = shapely.union_all([ring(16.6, 16.8, s) for s in (-1, 1)])
    bodies = shapely.union_all([ring(19.4, 24.2, s) for s in (-1, 1)] + [Polygon(STAGE).buffer(0.5, join_style="mitre"), rectangle(12.6, 16.3, 19.2, 23.4), rectangle(-19.2, 16.3, -12.6, 23.4)])
    area = square.difference(bodies)
    if k.lod == 2:
        area = area.simplify(0.6)
    lines = pattern(k.lod > 0).difference(shapely.union_all([walk.buffer(0.6), kerb, rectangle(-6.4, -52.4, 6.4, -30.7), Polygon(STAGE).buffer(1.6)])).difference(shapely.union_all([Point(s * CX, CY).buffer(16.0) for s in (-1, 1)]).intersection(rectangle(-60, -20, 60, 40)))
    plaza = shapely.union_all([stripe(S.arc(s * CX, CY, 15.4, 84 if s > 0 else 96, 10 if s > 0 else 170, 20)) for s in (-1, 1)] + [stripe([(s * 8.2, -24), (s * 8.2, 26)]) for s in (-1, 1)] + [stripe([(s * x, -19.2), (s * x, y)]) for s in (-1, 1) for x, y in ((14.0, 7), (20.0, 9), (26.0, 7), (31.5, 1))]
                              + [stripe([(s * 9.6, y), (s * w, y)]) for s in (-1, 1) for y, w in ((-19.2, 33), (-12.5, 33), (-5.8, 34), (1.0, 32))])
    lines = shapely.union_all([lines, plaza.difference(walk.buffer(0.3))])
    S.paved(k, ground, area, [("stripe", lines), ("cobble", walk), ("trim", kerb)], "granite", "paving_far", cell=24.0)


def lights(k):
    """Night: colonnades in warm light from below and in front, the column from the piers and from the ground."""
    for s in (-1, 1):
        for a in (6, 24, 42, 60, 74):
            x, y = pol(10.5, a); k.flood(s * x, y, 0.6, 62, (s * (x - CX), y - CY))
        for i in range(6):
            x, y = pol(22.3, STEP * (i + 0.5) - 5.5); k.flood(s * x, y, 4.4, 5)
        k.flood(s * 13, -40, 2.5, 620, (-s * 13, 23)); k.flood(s * 13.2, 14.5, 14.5, 420, (-s * 13.2, -31.5))
        k.flood(s * 4.2, -26.6, 1.2, 24, (-s * 0.5, 1)); k.flood(s * 9.6, -18, 1.2, 24, (-s, 0))
    k.flood(0, -30, 1.0, 34, (0, 1))


def build(k):
    materials(k)
    for _ in k.mirrored("x"):
        colonnade(k); inner_pier(k); outer_pier(k)
    stage(k); pillar(k); enclosure(k); figures(k); floor(k); lights(k)


if __name__ == "__main__":
    S.export("heroes_square", shared_hidden.seen_only(build, 5), refine=(4.0, 30.0, 0.25, 1), e=E, n=N, front=FRONT, info={"name": "Hősök tere, Millenniumi emlékmű", "year": 1906}, cut=[SQUARE])
