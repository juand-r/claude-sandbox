"""Hungarian State Opera House, Andrassy ut 22 (Miklos Ybl, 1875-1884, restored 2017-2022).

Dimensions and where they come from
- outline: OpenStreetMap w24000390, 53.2 m x 108.4 m; with the porches 59.3 m x 113.4 m, Wikipedia says 59.06 m x 113.22 m
- highest point 50.69 m above the street (Wikipedia): needle of the two lanterns on the stage house
- all other heights: camera fitted to the outline corners in photograph 01 (front, f = 999 px, 41 m before the porch) and in photograph 09 (roofs, from the dome of the
  Basilica at a known place); the two agree within 0.3 m where both see the same edge:
  plinth 1.83, lower cornice 9.43, pedestals of the columns 11.3, capitals 17.5 to 18.6, main cornice 20.3, handrail 21.8, statues 22.0 to 24.5, attic of the front block 26.8,
  its roof deck 32.1; stage house: cornice 31.7, handrail 33.4, roof deck 40.7, lanterns 45 to 47
- loggia: five bays of 4.45 m, columns 1.0 m thick; porch: three arches of 2.7 m at 4.55 m, crown 6.35 m
Guessed: the back front to Lazar utca (no photograph), the width of the stage house (28.4 m), the plan of the carriage ramp.

The building is symmetrical within 0.3 m, so one half is modelled and mirrored about x = -0.2.
Run: python landmarks/opera.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import rect, arched  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_group8 as s8  # noqa: E402

E, N, FRONT = 1356.83, 548.79, 139.3
X0 = -0.2                                                          # axis of symmetry
FY, HF = -54.1, 15.45                                              # front block: wall plane and half width
SY, HS = -40.5, 24.8                                               # side blocks: front plane; half width of the long body
PV, PF, PB = 26.4, (-37.2, -28.4), (39.6, 48.9)                    # corner pavilions: half width, y of the front and back pair
BY, BM, HM = 52.4, 54.15, 15.9                                     # back wall, its middle part, half width of that
Z1, Z2 = 9.43, 20.3                                                # top of the lower cornice, top of the main cornice
BAY = 4.45                                                         # bays of the loggia
PY, HP, PZ = -59.1, 7.45, 0.95                                     # front porch: outer face, half width, floor
PLINTH = 0.22                                                      # the plinth stands out this much
MID, STEP = 5.9, 4.5                                               # middle of the long sides and spacing of their axes

HALF = [(HF, FY), (HF, SY), (HS, SY), (HS, PF[0]), (PV, PF[0]), (PV, PF[1]), (HS, PF[1]), (HS, PB[0]), (PV, PB[0]), (PV, PB[1]), (HS, PB[1]), (HS, BY), (HM, BY), (HM, BM)]
FOOT = HALF + [(-x, y) for x, y in reversed(HALF)]
UPPER = 0.1                                                         # the upper storey lies this much behind the lower one
CORNER = [1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1]              # of HALF: 1 convex, -1 concave
FACES_BACK = [0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1]            # of HALF: 1 where the walls at the corner look to the back
SIDE_AXES = [-26.0, -21.6, -17.2, -12.8, -8.4] + [MID + i * STEP for i in range(-2, 3)] + [19.9, 24.2, 28.5, 32.8, 37.1]


def materials(k):
    k.material("rustic", "#ad9d81", pattern="ashlar", size=(1.15, 0.47), line=0.035, color2="#74674f", vary=0.14, rough=0.92)
    k.material("wall", "#b9ab8e", pattern="ashlar", size=(1.05, 0.44), line=0.010, color2="#978a70", vary=0.10, rough=0.9)
    k.material("trim", "#beb196", vary=0.11, rough=0.88)
    k.material("plinth", "#c3bcad", pattern="ashlar", size=(1.7, 0.92), line=0.012, color2="#8d8678", vary=0.09, rough=0.8)
    k.material("white", "#dad4c6", vary=0.09, rough=0.85)
    k.material("openrail", "#d2ccbd", vary=0.05, pattern="lattice", size=(0.46, 3.0), line=0.21)      # balusters high above the street
    k.material("render", "#dbd2b4", pattern="ashlar", size=(1.0, 0.42), line=0.012, color2="#bdb393", vary=0.05, rough=0.95)
    k.material("glass", "#2b3035", rough=0.08, kind="window", pattern="panes", size=(0.62, 0.85), color2="#54402f", line=0.075, lit=0.45)
    k.material("grille", "#22262a", rough=0.15, kind="window", pattern="panes", size=(0.21, 0.24), color2="#15171a", line=0.03, lit=0.3)
    k.material("door", "#6a3f25", pattern="planks", size=(0.55, 0.9), color2="#3f2414", line=0.03, vary=0.1, rough=0.55)
    k.material("slate", "#42464e", pattern="scales", size=(0.32, 0.24), color2="#2e3138", line=0.012, vary=0.12, rough=0.6)
    k.material("zinc", "#8e989c", pattern="seams", size=(0.62, 3.0), color2="#737d81", line=0.03, vary=0.08, rough=0.5, metal=0.35)
    k.material("crest", "#98a3a7", vary=0.08, rough=0.5, metal=0.35)
    k.material("iron", "#20242a", vary=0.05, rough=0.45, metal=0.6)
    k.material("lantern", "#fff0cf", kind="light", strength=1.0, rough=0.3)
    k.material("floor", "#a8a196", pattern="paving", size=(0.9, 0.6), color2="#827c72", line=0.012, vary=0.08, rough=0.8)
    k.material("setts", "#7a7670", pattern="paving", size=(0.18, 0.12), color2="#4f4c47", line=0.02, vary=0.16, rough=0.9)
    k.material("fresco", "#cdbf9b", pattern="diamond", size=(0.62, 0.62), color2="#b9a77f", color3="#a89a7c", line=0.03, vary=0.05)
    k.material("shrub", "#4d5a35", vary=0.2, rough=1.0)
    k.material("red", "#b3323a", rough=0.9)
    k.material("green", "#3d7450", rough=0.9)
    k.material("blue", "#2d3f8c", rough=0.9)


def moved(d):
    """The right half of the footprint moved inwards by d metres."""
    return [(x - d, y + (-d if b else d)) for (x, y), b in zip(HALF, FACES_BACK)]


def around(right):
    """Closed footprint from its right half."""
    return right + [(-x, y) for x, y in reversed(right)]


def ends(i, d):
    """How much wall i of the right half grows at its two ends when it moves inwards by d."""
    return -d * CORNER[i], -d * (CORNER[i + 1] if i < 13 else 0)


def halves(k):
    """The frame of the right half, then mirrored the left one."""
    with k.at(X0, 0, 0):
        yield from k.mirrored("x")


# ---- far away ----------------------------------------------------------------------------------------------------------------------------

def far(k):
    """Level 2: masses only."""
    with k.at(X0, 0, 0):
        with k.use("rustic"):
            k.prism(FOOT, -1, Z1, top=False)
            k.box(2 * HP, 5, 7.9, 0, PY + 2.5, 0.8)
        with k.use("wall"):
            front = [(-HF + .3, FY + .3), (-11.4, FY + .3), (-11.4, -50), (11.4, -50), (11.4, FY + .3), (HF - .3, FY + .3)]
            body = front + [(x, y) for x, y in HALF[1:]] + [(-x, y) for x, y in reversed(HALF[1:])]
            k.prism(body, Z1, Z2 - 1.2, top=False)
            for i in range(-2, 3):
                k.box(1.1, 1.1, 9.2, (i + 0.5) * BAY if i < 2 else -2.5 * BAY, FY + .9, Z1)
        with k.use("trim"):
            k.sweep([(0, -1.5), (1.2, -0.4), (1.2, 0), (0, 0)], FOOT, True, Z2)
            k.sweep([(0, -0.5), (0.35, -0.2), (0.35, 0), (0, 0.1)], FOOT, True, Z1)
        with k.use("white"):
            k.sweep([(-0.3, 0), (-0.3, 1.45), (-0.6, 1.45), (-0.6, 0)], FOOT, True, Z2)
            k.box(2 * HP, 0.4, 1.0, 0, PY + 0.4, 8.67)
        with k.use("zinc"):
            k.flat(FOOT, Z2 + 0.15)
        with k.use("render"):
            k.box(24.0, 24.0, 6.6, 0, -38.0, Z2)
            k.box(28.4, 57.8, 13.1, 0, 6.4, Z2)
            k.box(28.4, 18.4, 6.5, 0, 44.4, Z2)
            for s in (-1, 1):
                k.box(7.0, 10.2, 5.6, s * 20.7, -33.8, Z2); k.box(8.2, 8.8, 6.7, s * 21.0, 44.2, Z2); k.box(10.4, 23.6, 6.8, s * 19.3, MID, Z2)
        with k.use("slate"):
            s8.mansard(k, (-12, -50, 12, -26), (-7.3, -43.7, 7.3, -30.7), 26.9, 32.2)
            s8.mansard(k, (-13.2, -21.5, 13.2, 34.3), (-8.2, -13.9, 8.2, 26.9), 32.6, 39.3)
            s8.mansard(k, (-14.0, 34, 14.0, 53.4), (-8, 34, 8, 45), 26.8, 33)
            for s in (-1, 1):
                a, b = sorted((s * 14.2, s * 24.4)), sorted((s * 15.2, s * 20.6))
                s8.mansard(k, (a[0], -5.9, a[1], 17.7), (b[0], -1.7, b[1], 13.5), 27.1, 30.2, top=True, bulge=0)
                a, b = sorted((s * 17.4, s * 24.0)), sorted((s * 19.3, s * 22.1))
                s8.mansard(k, (a[0], -38.7, a[1], -28.9), (b[0], -35.6, b[1], -32), 25.9, 30.4, top=True, bulge=0)
                s8.mansard(k, (a[0], 40, a[1], 48.4), (b[0], 42.5, b[1], 46), 27, 30, top=True, bulge=0)
        with k.use("zinc"):
            k.flat(s8._rect((-7.3, -43.7, 7.3, -30.7)), 32.2); k.box(14.6, 0.4, 1.0, 0, -43.7, 32.2); k.box(14.6, 0.4, 1.0, 0, -30.7, 32.2)
            k.box(16.4, 40.8, 2.0, 0, 6.5, 39.3)
            k.flat(s8._rect((-8, 34, 8, 45)), 33)
            for s in (-1, 1):
                k.face([[s * 24.3, y, 21.6] for y in ((-28.4, 39.6) if s > 0 else (39.6, -28.4))] + [[s * 14.2, y, 26.3] for y in ((39.6, -28.4) if s > 0 else (-28.4, 39.6))])
        with k.use("crest"):
            for y in (20.4, -5.9):
                k.lathe([(2.1, 41.3), (2.1, 45), (2.6, 45), (0.5, 46.8), (0.15, 47), (0, 50.4)], 14, 0, y)


# ---- walls of the lower storey -----------------------------------------------------------------------------------------------------------

def low_wall(k, L, ops, corners=(1, 1), deep=0.35):
    """Plinth and rusticated storey in a wall frame of length L. corners: 1 convex, -1 concave, 0 none at the start and the end."""
    lo = [o for o in ops if o[0].bounds[1] < 1.8]
    with k.use("rustic"):
        k.wall(L, Z1 - 0.8 - 1.83, [o for o in ops if o[0].bounds[3] > 1.83], deep, 0, 1.83, glass="grille", reveal="trim")
    with k.use("plinth"), k.at(0, -PLINTH, 0):
        k.wall(L + PLINTH * sum(corners), 1.83 + 1.3, lo, deep + PLINTH, -PLINTH * corners[0], -1.3, glass="grille", reveal="trim")
        k.face([[-PLINTH * corners[0], 0, 1.83], [L + PLINTH * corners[1], 0, 1.83], [L, PLINTH, 1.83], [0, PLINTH, 1.83]])


def up_wall(k, i, L, ops, deep=0.3, **more):
    """Upper storey of wall i of the right half, a little behind the lower one."""
    a, b = ends(i, UPPER)
    with k.use("wall"), k.at(0, UPPER):
        k.wall(L + a + b, ZE - Z1, ops, deep, -a, Z1, reveal="trim", **more)


def pediment_door(k, x, w=1.7, h=3.7, z=1.15):
    """Door with frame, consoles and triangular gable (both sides of the front corners)."""
    d = rect(x, z, w, h, "door")
    s8.dressed(k, d, w=0.42, d=0.2, top="triangle", top_w=w + 2.0, top_d=0.75, top_h=0.34, rise=0.95, gap=0.62, consoles=1.5, sill_d=0)
    with k.use("trim"):
        s8.block(k, x - w / 2 - 0.4, x + w / 2 + 0.4, z + h + 0.45, z + h + 1.0, 0.16)
    return d


def door_steps(k, x, w, z=1.15, n=6, run=0.36):
    """Flight before a door in a wall frame; the wall stands at y = 0."""
    with k.use("plinth"):
        for i in range(n):
            a = (n - i) * run + 0.5
            h = z * (i + 1) / n
            k.box(w, a, h + 1.0, x, -a / 2, -1.0)


# ---- upper storey ------------------------------------------------------------------------------------------------------------------------

ZP, ZC, ZE = 11.3, 18.61, 18.61                                    # pedestals, capitals, entablature


def muse(k, x, seed):
    """Niche with a standing figure on a console between two pilasters. Wall frame."""
    n = arched(x, 13.0, 1.5, 4.0, "open")
    with k.at(0, 0.02):
        s8.niche(k, x, 13.0, 1.5, 4.0, "trim")
    with k.use("trim"):
        s8.frame(k, n, 0.2, 0.1)
        s8.strip(k, 1.7, x, 12.2, 0.8, 0.62, ((0.1, 0), (0.45, 0.4), (0.9, 0.7), (1, 1)))
        s8.block(k, x - 0.75, x + 0.75, 17.5, 18.1, 0.08)
    with k.use("white"):
        k.box(0.8, 0.6, 0.75, x, 0.0, 13.0)
        k.statue(2.35, "robe" if seed % 2 else "standing", x, 0.05, 13.75, res=0.055, tris=400)
    return n


def loggia_arch(k, x, w=2.9, figures=False):
    """Opening of the upper storey: arch with archivolt, imposts and balustrade on consoles. Wall frame; gives the opening."""
    o = arched(x, 11.25, w, 6.1, "open", n=k.seg(14, 6))
    with k.use("trim"):
        ring = arched(x, 15.85, w, 1.5, n=k.seg(14, 6))[0]
        s8.relief(k, ring.buffer(0.34, join_style="mitre").difference(ring).intersection(s8.box_poly(x - w, 15.85, x + w, 18.0)), 0.13) if k.lod < 2 else None
        for s in (-1, 1):
            s8.block(k, x + s * (w / 2 + 0.24) - 0.3, x + s * (w / 2 + 0.24) + 0.3, 15.5, 15.85, 0.2)
        s8.strip(k, 0.42, x, 17.0, 0.9, 0.42, ((0.45, 0), (0.6, 0.5), (1, 0.85), (1, 1)))                            # keystone
        s8.block(k, x - w / 2 - 0.12, x + w / 2 + 0.12, 11.0, 11.25, 0.5)
        for s in (-1, 1):
            s8.strip(k, 0.3, x + s * (w / 2 - 0.25), 10.0, 1.0, 0.45, ((0.25, 0), (0.4, 0.4), (1, 0.85), (1, 1)))
        if figures and k.lod == 0:                                                                                 # figures in the spandrels
            for s in (-1, 1):
                with k.at(x + s * (w / 2 + 0.33), -0.02, 17.15, roll=s * 38), k.nocollide():
                    k.blobs([(0, 0, 0.35, 0.16, 0.13, 0.36), (0, -0.05, 0.82, 0.11, 0.12, 0.13), ("cap", 0, 0, 0.1, 0.18 * s, -0.02, -0.55, 0.13, 0.07)], 0.07, tris=130)
    with k.use("white"):
        s8.balusters(k, [(x - w / 2, -0.32), (x + w / 2, -0.32)], 1.0, 11.25, post=9, r=0.095, n=5, ends=False)
    return o


def glazed_back(k, x, z=11.25):
    """Window with a gable on the back wall of the loggia. Wall frame."""
    o = rect(x, z + 0.9, 1.5, 3.0)
    s8.dressed(k, o, w=0.24, d=0.1, top="triangle", top_w=2.6, top_d=0.35, top_h=0.2, rise=0.5, gap=0.3)
    return o


def front_block(k):
    ax = [(i - 2) * BAY for i in range(5)]
    with k.at(X0, 0, 0):
        # lower storey, front
        with k.along((-HF, FY), (HF, FY)) as L:
            c = L / 2
            ops = [arched(c + x, PZ, 1.9, 4.3, "door") for x in (-4.55, 0, 4.55)]
            for x in (-12.75, 12.75):
                o = rect(c + x, 5.31, 0.95, 1.2); ops.append(o)
                s8.dressed(k, o, w=0.26, d=0.12, top="flat", top_w=2.1, top_d=0.36, top_h=0.24, gap=0.2, consoles=0.45)
                b = rect(c + x - 0.6 * (1 if x > 0 else -1), 0.55, 1.1, 0.75); ops.append(b)
            for x in (-9.3, 9.3):
                n = arched(c + x, 2.3, 1.7, 3.6, "open"); ops.append(n)
                s8.niche(k, c + x, 2.3, 1.7, 3.6, "trim")
                with k.use("trim"):
                    s8.frame(k, n, 0.32, 0.1)
                    s8.strip(k, 0.5, c + x, 6.0, 0.75, 0.35, ((0.5, 0), (1, 0.4), (1, 1)))
                with k.use("white"):                                                                               # Liszt and Erkel, seated, on tall blocks before the niches
                    k.box(1.75, 1.35, 2.3 + 1.0, c + x, -0.45, -1.0)
                    k.box(1.55, 1.2, 0.35, c + x, -0.42, 2.3)
                    k.statue(2.75, "seated", c + x, -0.2, 2.62, res=0.055, tris=700)
            low_wall(k, L, ops)
            for x in (-4.55, 0, 4.55):
                with k.use("trim"):
                    s8.frame(k, arched(c + x, PZ, 1.9, 4.3), 0.26, 0.14)
        # arcade wall of the loggia
        with k.at(0, FY + 0.75):
            ops = [loggia_arch(k, x, figures=True) for x in ax]
            with k.use("wall"):
                k.wall(22.9, ZE - Z1, ops, 0.8, -11.45, Z1, reveal="trim")
                for x in ax:                                                                                       # low windows under the balconies
                    k.wall(1.3, 0.75, [rect(x, 9.98, 1.2, 0.6)], 0.05, x - 0.65, 9.85, glass="grille") if k.lod == 0 else None
            with k.at(yaw=180, y=0.8), k.use("wall"):                                                              # its inner face
                k.wall(22.9, ZE - 11.2, [arched(x, 11.25, 2.9, 6.1, "open", n=k.seg(14, 6)) for x in ax], 0.0, -11.45, 11.2)
        for i in range(4):                                                                                          # free columns on pedestals
            x = (i - 1.5) * BAY
            with k.use("trim"):
                k.box(1.62, 1.35, 0.35, x, FY + 0.5, ZP - 0.35, bottom=True); k.box(1.4, 1.2, ZP - 0.35 - Z1, x, FY + 0.55, Z1)
                s8.column(k, ZC - ZP, 0.5, x, FY + 0.45, ZP, cap=1.12, n=12)
                k.box(0.95, 0.6, ZC - ZP, x, FY + 0.95, ZP) if k.lod == 0 else None
        with k.use("trim"):
            k.flat(s8._rect((-HF + 0.1, FY + 0.28, HF - 0.1, FY + 0.8)), ZE, up=False)
            for s in (-1, 1):
                q = [[11.45, FY + 0.32, Z1], [11.45, FY + 0.32, ZE], [11.45, FY + 0.76, ZE], [11.45, FY + 0.76, Z1]]
                k.face([[s * x, y, z] for x, y, z in (q if s > 0 else q[::-1])])
        with k.use("floor"):
            k.flat(s8._rect((-11.45, FY + 0.75, 11.45, -49.9)), 11.2)
        with k.use("fresco"):
            for x in ax:
                s8.vault(k, x - BAY / 2 + 0.12, x + BAY / 2 - 0.12, FY + 1.55, -49.9, 15.85, rise=2.05, n=12)
        with k.use("trim"):
            for i in range(6):                                                                                      # ribs between the vaults
                x = min(max((i - 2.5) * BAY, -11.2), 11.2)
                k.box(0.5, 2.7, 2.6, x, (FY + 1.55 - 49.9) / 2, 15.6, bottom=True)
        with k.along((-11.45, -49.9), (11.45, -49.9)) as L, k.use("wall"):
            k.wall(L, ZE - 11.2, [glazed_back(k, L / 2 + x) for x in ax], 0.25, 0, 11.2, frame="door")
        for s in k.mirrored("x"):
            with k.use("wall"):
                k.face([[11.45, -49.9, 11.2], [11.45, FY + 1.5, 11.2], [11.45, FY + 1.5, ZE], [11.45, -49.9, ZE]])
            # end pier of the front: two pilasters and the muse in her niche
            with k.along((11.45, FY + 0.32), (HF - 0.12, FY + 0.32)) as L:
                with k.use("wall"):
                    k.wall(L, ZE - Z1, [muse(k, 1.75, 1)], 0.1, 0, Z1, reveal="trim")
                with k.use("trim"):
                    s8.block(k, 0, L, Z1, ZP - 0.25, 0.12); s8.block(k, 0, L, ZP - 0.25, ZP, 0.28)
                    for x in (0.28, L - 0.5):
                        s8.pilaster(k, 0.95, 0.2, ZC - ZP, x, ZP, cap=1.1)
            # side of the front block
            with k.along((HF, FY), (HF, SY)) as L:
                o = rect(2.5, 5.31, 0.95, 1.2)
                s8.dressed(k, o, w=0.26, d=0.12, top="flat", top_w=2.1, top_d=0.36, top_h=0.24, gap=0.2, consoles=0.45)
                low_wall(k, L, [o, rect(2.5, 0.55, 1.1, 0.75), pediment_door(k, 8.9)], (1, -1))
                door_steps(k, 9.6, 6.4)
            with k.along((HF - 0.12, FY + 0.32), (HF - 0.12, SY + 0.2)) as L:
                a = loggia_arch(k, 8.6)
                with k.use("wall"):
                    k.wall(L, ZE - Z1, [muse(k, 2.0, 2), a], 0.6, 0, Z1, reveal="trim")
                with k.use("trim"):
                    s8.block(k, 0, 4.2, Z1, ZP - 0.25, 0.12); s8.block(k, 0, 4.2, ZP - 0.25, ZP, 0.28);
                    for x in (0.5, 3.6, 6.5, 10.7):
                        s8.pilaster(k, 0.95, 0.2, ZC - ZP, x, ZP, cap=1.1)
                recess(k, 8.6)


def recess(k, x, w=2.9, deep=2.6):
    """Small dark room behind an open arch of the upper storey: floor, back wall with a window, sides, vault. Wall frame, arch centred on x."""
    a, b = x - w / 2 - 0.3, x + w / 2 + 0.3
    with k.use("wall"):
        with k.at(0, deep):
            k.wall(b - a, 6.9, [glazed_back(k, x)], 0.25, a, 11.2, frame="door")
        k.face([[a, 0.6, 11.2], [a, deep, 11.2], [a, deep, 18.1], [a, 0.6, 18.1]]); k.face([[b, deep, 11.2], [b, 0.6, 11.2], [b, 0.6, 18.1], [b, deep, 18.1]])
    with k.use("floor"):
        k.flat(s8._rect((a, 0, b, deep)), 11.24)
    with k.use("fresco"):
        s8.vault(k, a, b, 0.6, deep, 15.9, rise=1.9, n=10)


# ---- side blocks, pavilions, long sides, back --------------------------------------------------------------------------------------------

def sides(k):
    for s in halves(k):
        # front of the side block
        with k.along((HF, SY), (HS, SY)) as L:
            low_wall(k, L, [pediment_door(k, 4.6)], (-1, 1))
            door_steps(k, 4.0, 6.6)
            with k.at(0, 0.2):
                with k.use("wall"):
                    k.wall(L + 0.02, ZE - Z1, [loggia_arch(k, 4.5)], 0.6, -0.12, Z1, reveal="trim")
                recess(k, 4.5)
                with k.use("trim"):
                    for x in (2.45, 6.55):
                        s8.pilaster(k, 0.95, 0.2, ZC - ZP, x, ZP, cap=1.1)
        for i in (2, 3, 5, 7, 9, 10, 12):
            with k.along(HALF[i], HALF[i + 1]) as L:
                low_wall(k, L, [], CORNER[i:i + 2])
                up_wall(k, i, L, [])
        # corner pavilions
        for i in (4, 8):
            with k.along(HALF[i], HALF[i + 1]) as L:
                c = L / 2
                o = arched(c, 0.9, 2.2, 6.4, "blind")
                with k.use("trim"):
                    s8.frame(k, o, 0.4, 0.12)
                    s8.strip(k, 0.6, c, 7.1, 1.0, 0.4, ((0.4, 0), (1, 0.45), (1, 1)))
                low_wall(k, L, [arched(c, 1.83, 2.2, 5.5, "blind")], deep=0.45)
                with k.at(0, 0.44 if k.lod < 2 else 0):
                    d = rect(c, 1.0, 1.3, 2.9)
                    with k.use("door"):
                        s8.block(k, c - 0.7, c + 0.7, 0.9, 3.9, 0.06)
                    with k.use("trim"):
                        s8.hood(k, c, 4.0, 2.0, "triangle", 0.35, 0.18, 0.45)
                    with k.use("glass"):
                        s8.block(k, c - 0.6, c + 0.6, 5.0, 6.5, 0.03)
                w = rect(c, 12.35, 1.5, 3.1)
                s8.dressed(k, w, w=0.3, d=0.14, top="triangle", top_w=2.9, top_d=0.5, top_h=0.26, rise=0.6, gap=0.4, consoles=0.7, sill_d=0.6, sill_h=0.3)
                u = rect(c, 9.95, 1.2, 0.8)
                up_wall(k, i, L, [w, u], frame="door")
                with k.use("trim"):
                    for x in (-1.0, 1.0):
                        s8.strip(k, 0.3, c + x, 10.9, 1.1, 0.6, ((0.2, 0), (0.4, 0.4), (1, 0.85), (1, 1)))
        # long sides with fifteen axes
        with k.along((HS, PF[1]), (HS, PB[0])) as L:
            lo, up = [], []
            for i, y in enumerate(SIDE_AXES):
                x = y - PF[1]
                mid = 5 <= i <= 9
                g = rect(x, 2.15, 1.3, 2.75) if i not in (1, 13) else rect(x, 0.4, 1.6, 4.2, "door")
                m = rect(x, 6.15, 1.2, 1.55)
                lo += [g, m] + ([rect(x, 0.5, 1.2, 0.75)] if i not in (1, 13) else [])
                if not mid or i in (5, 9):
                    with k.use("trim"):
                        s8.sill(k, x, 6.15, 1.75, 0.42, 0.17); s8.strip(k, 0.36, x, 5.1, 0.88, 0.32, ((0.2, 0), (0.7, 0.6), (1, 1)))
                        s8.frame(k, g, 0.28 if i in (1, 13) else 0.06, 0.14)
                        if i in (1, 13):
                            s8.hood(k, x, 5.0, 2.6, "flat", 0.45, 0.26)
                w, u, t = rect(x, 12.35, 1.35, 3.0), rect(x, 9.98, 1.1, 0.85), rect(x, 17.0, 1.1, 1.2)
                up += [w, u, t]
                s8.dressed(k, w, w=0.24, d=0.12, top="flat", top_w=2.5, top_d=0.5, top_h=0.27, gap=0.45, consoles=0.75, sill_d=0)
                with k.use("trim"):
                    s8.block(k, x - 1.1, x + 1.1, 11.25, 11.45, 0.6); s8.block(k, x - 1.1, x + 1.1, 12.15, 12.35, 0.55)
                    if k.lod == 0:
                        for j in range(5):
                            s8.block(k, x - 0.98 + j * 0.45, x - 0.82 + j * 0.45, 11.45, 12.15, 0.5)
                        for q in (-0.85, 0.85):
                            s8.strip(k, 0.26, x + q, 10.0, 1.25, 0.55, ((0.2, 0), (0.4, 0.45), (1, 0.85), (1, 1)))
            low_wall(k, L, lo, (-1, -1))
            up_wall(k, 6, L, up, frame="door", bars=(1, 2))
            with k.use("trim"):                                                                                    # pilasters of the middle part
                for i in range(6):
                    x = MID + (i - 2.5) * STEP - PF[1]
                    s8.pilaster(k, 0.85, 0.3, ZC - 11.1, x, 11.1, cap=1.05)
                    s8.block(k, x - 0.6, x + 0.6, Z1, 11.1, 0.42)
        side_porch(k)
        # back front, half
        for i, a, b, xs in ((11, HALF[11], HALF[12], (4.4,)), (13, HALF[13], (0, BM), (2.2, 6.6, 11.0, 15.4))):
            with k.along(a, b) as L:
                lo, up = [], []
                for x in xs:
                    if x < L - 0.1:
                        lo += [rect(x, 2.3, 1.3, 2.6), rect(x, 6.15, 1.2, 1.5)]
                        w = rect(x, 12.35, 1.35, 3.0)
                        s8.dressed(k, w, w=0.24, d=0.12, top="flat", top_w=2.5, top_d=0.45, top_h=0.27, gap=0.4, sill_d=0.3)
                        up += [w, rect(x, 17.0, 1.1, 1.2)]
                low_wall(k, L, lo, (1, -1) if i == 11 else (1, 0))
                up_wall(k, i, L, up)


def side_porch(k):
    """Carriage porch in the middle of the long side: three arches on two columns and two pillars. Frame of the right half."""
    x0, x1, yc, hw, zf = HS, 29.6, 6.0, 6.95, 0.75
    zs, zt = 4.75, 7.35                                                                                             # springing, underside of the entablature
    with k.use("plinth"):
        k.prism(s8._rect((x0, yc - hw + 0.2, x1 - 0.1, yc + hw - 0.2)), -1.0, zf, top=False)
        for i in range(3):
            a = 0.4 * (3 - i)
            k.box(a, 2 * hw - 2.2, 1.0 + zf * (i + 1) / 4, x1 - 0.1 + a / 2, yc, -1.0)
    with k.use("floor"):
        k.flat(s8._rect((x0, yc - hw + 0.2, x1 - 0.1, yc + hw - 0.2)), zf)
    arches = [(-4.55, 3.5), (0, 3.9), (4.55, 3.5)]
    with k.use("trim"):
        with k.along((x1, yc - hw), (x1, yc + hw)) as L:
            face = s8.box_poly(0, zf, L, zt + 0.45)
            for c, w in arches:
                a = arched(c + L / 2, zf - 0.5, w, zs - zf + 0.5 + w / 2, "open", n=k.seg(14, 6))[0]
                face = face.difference(a)
                ring = a.buffer(0.3, join_style="mitre").difference(a).intersection(s8.box_poly(0, zs, L, zt + 0.2))
                if k.lod < 2:
                    s8.relief(k, ring, 0.1)
            for c in (-2.3, 2.3):                                                                                   # the arches rest on columns here
                face = face.difference(s8.box_poly(c + L / 2 - 0.62, zf - 1, c + L / 2 + 0.62, zs))
            k.plate(face, 0.85)
            for c in (-2.3, 2.3):
                s8.column(k, zs - zf, 0.38, c + L / 2, 0.42, zf, cap=0.85, n=10)
            s8.strip(k, 0.45, L / 2, zs + 1.95, 0.75, 0.35, ((0.5, 0), (1, 0.5), (1, 1)))
        for y, flip in ((yc - hw, False), (yc + hw, True)):
            p = ((x0, y), (x1, y)) if not flip else ((x1, y), (x0, y))
            with k.along(*p) as L:
                a = arched(L / 2 + (-0.1 if not flip else 0.1), zf - 0.5, 3.1, zs - zf + 0.5 + 1.55, "open", n=k.seg(14, 6))[0]
                k.plate(s8.box_poly(0, zf - 1.5, L, zt + 0.45).difference(a), 0.85)
                if k.lod < 2:
                    s8.relief(k, a.buffer(0.3, join_style="mitre").difference(a).intersection(s8.box_poly(0, zs, L, zt + 0.2)), 0.1)
    path = [(x0, yc - hw), (x1, yc - hw), (x1, yc + hw), (x0, yc + hw)]
    with k.use("trim"):
        k.cornice(path, 0.75, 0.75, zt + 0.35, kind="classic")
        s8.modillions(k, path, 0.62, 0.2, 0.5, 0.3, zt + 0.32)
    with k.use("zinc"):
        k.flat(s8._rect((x0, yc - hw - 0.6, x1 + 0.6, yc + hw + 0.6)), zt + 1.15)
    with k.use("fresco"):
        for c, w in arches:
            s8.groin(k, x0, x1 - 0.85, yc + c - 2.3, yc + c + 2.3, zs, 2.4)
    with k.use("white"):
        s8.balusters(k, [(x0, yc - hw + 0.1), (x1 - 0.1, yc - hw + 0.1), (x1 - 0.1, yc + hw - 0.1), (x0, yc + hw - 0.1)], 0.95, zt + 1.15, post=4.6, n=5, grade="far")
    with k.along((x0 - 0.02, yc - hw), (x0 - 0.02, yc + hw)) as L:                                                  # doors in the wall behind
        with k.use("door"):
            s8.block(k, L / 2 - 0.85, L / 2 + 0.85, zf, zf + 3.4, 0.03)
        for c in (-4.55, 4.55):
            with k.use("grille"):
                s8.block(k, L / 2 + c - 0.65, L / 2 + c + 0.65, 2.15, 4.9, 0.03)
        with k.use("trim"):
            for c in (-2.3, 2.3):
                s8.block(k, L / 2 + c - 0.45, L / 2 + c + 0.45, zf, zs, 0.4)
            s8.hood(k, L / 2, zf + 3.6, 2.6, "flat", 0.4, 0.25)
    for c in (-4.55, 0, 4.55):
        s8.lantern_hanging(k, (x0 + x1) / 2, yc + c, 6.9, 1.2, 0.75, power=3.5)
    for y in (yc - hw - 1.6, yc + hw + 1.6):
        with k.use("plinth"):
            k.box(1.15, 1.15, 1.9, x1 + 1.0, y, -1.0)
            k.box(1.3, 1.3, 0.14, x1 + 1.0, y, 0.82)
        s8.candelabrum(k, 4.0, 3, x=x1 + 1.0, y=y, z=0.95, power=8)


# ---- porch and forecourt -----------------------------------------------------------------------------------------------------------------

def porch(k, site):
    xs = (-4.55, 0.0, 4.55)
    zs, zt = 4.95, 7.1
    with k.at(X0, 0, 0):
        with k.use("trim"):
            with k.along((-HP, PY + 0.35), (HP, PY + 0.35)) as L:                                                     # front with three arches
                face = s8.box_poly(0, PZ, L, zt)
                for x in xs:
                    a = arched(L / 2 + x, PZ - 0.5, 2.75, zs - PZ + 0.5 + 1.38, "open", n=k.seg(16, 6))[0]
                    face = face.difference(a)
                    if k.lod < 2:
                        s8.relief(k, a.buffer(0.32, join_style="mitre").difference(a).intersection(s8.box_poly(0, zs, L, zt)), 0.12)
                        s8.strip(k, 0.42, L / 2 + x, zs + 1.3, 0.72, 0.4, ((0.4, 0), (0.6, 0.5), (1, 0.85), (1, 1)))
                    for s in (-1, 1):
                        s8.block(k, L / 2 + x + s * 1.62 - 0.27, L / 2 + x + s * 1.62 + 0.27, zs - 0.33, zs, 0.14)
                k.plate(face, 1.0)
                for x in (-6.9, -2.28, 2.28, 6.9):                                                                   # half columns with plain bands on pedestals
                    s8.column(k, zt - 1.76, 0.42, L / 2 + x, -0.12, 1.76, cap=0.5, n=12, bands=0)
                if k.lod == 0:                                                                                      # wreaths and garlands beside the arches
                    for x in xs:
                        for s in (-1, 1):
                            with k.nocollide():
                                with k.at(L / 2 + x + s * 1.72, 0, zs + 1.55, pitch=90):
                                    k.lathe([(0.3, 0), (0.29, 0.07), (0.2, 0.1), (0.15, 0.05), (0, 0.04)], 9, crease=60)
            for s in k.mirrored("x"):
                with k.along((HP, PY + 0.35), (HP, FY)) as L:                                                       # carriage arches
                    a = arched(L / 2 + 0.25, PZ - 0.5, 3.1, zs - PZ + 0.5 + 1.55, "open", n=k.seg(16, 6))[0]
                    k.plate(s8.box_poly(0, PZ - 1.5, L, zt).difference(a), 0.9)
                    if k.lod < 2:
                        s8.relief(k, a.buffer(0.34, join_style="mitre").difference(a).intersection(s8.box_poly(0, zs, L, zt)), 0.12)
            path = [(-HP, FY), (-HP, PY + 0.2), (HP, PY + 0.2), (HP, FY)]
            k.sweep([(-0.25, 0), (0.12, 0.0), (0.12, 0.36), (0.2, 0.42), (0.02, 0.44), (0.02, 0.98)], path, z=zt)
            k.cornice(path, 0.6, 0.55, zt + 0.98, kind="classic")
            s8.dentils(k, path, 0.27, 0.15, 0.12, 0.14, zt + 0.86)
            for x in (-6.9, -2.28, 2.28, 6.9):                                                                       # the entablature breaks forward over the columns
                k.box(1.15, 0.5, 1.45, x, PY + 0.02, zt + 0.02, bottom=True); k.box(1.75, 0.75, 0.24, x, PY - 0.13, zt + 1.32, bottom=True)
            if k.lod == 0:                                                                                          # triglyph-like fluting of the frieze
                with k.along((-HP, PY + 0.2), (HP, PY + 0.2)) as L:
                    for i in range(48):
                        x = L * (i + 0.5) / 48
                        if min(abs(x - L / 2 - c) for c in (-6.9, -2.28, 2.28, 6.9)) > 0.75:
                            s8.block(k, x - 0.055, x + 0.055, zt + 0.5, zt + 0.92, 0.08)
        with k.use("plinth"):
            for x in (-6.9, -2.28, 2.28, 6.9):
                k.box(1.2, 1.5, 0.66, x, PY + 0.55, PZ); k.box(1.32, 1.62, 0.15, x, PY + 0.55, PZ + 0.66, bottom=True)
        with k.use("fresco"):
            for x in xs:
                s8.groin(k, x - 2.2, x + 2.2, PY + 1.35, FY, zs, 2.05)
        with k.use("floor"):
            k.flat(s8._rect((-HP - 0.1, PY - 0.4, HP + 0.1, FY + 0.3)), PZ)
            k.flat(s8._rect((-HP + 0.2, PY + 0.5, HP - 0.2, FY)), zt + 1.53)
        with k.use("white"):
            s8.balusters(k, [(-HP + 0.1, FY), (-HP + 0.1, PY + 0.35), (HP - 0.1, PY + 0.35), (HP - 0.1, FY)], 0.86, zt + 1.56, post=4.6, n=6, ends=False)
            for x in (-6.9, -2.28, 2.28, 6.9):
                k.box(1.15, 0.75, 1.02, x, PY + 0.35, zt + 1.56)
        for s in (-1, 1):                                                                                           # bronze children with globes on the corners of the balcony
            s8.candelabrum(k, 1.9, 0, x=s * 6.9, y=PY + 0.35, z=zt + 2.58, power=0, top=False)
            with k.use("lantern"), k.nocollide():
                k.sphere(0.24, s * 6.9, PY + 0.35, zt + 4.15, 10)
            k.lamp(s * 6.9, PY + 0.1, zt + 4.2, 3)
        with k.nocollide():                                                                                         # flags of Hungary and the European Union
            for x, m in ((-0.9, ("red", "white", "green")), (0.9, ("blue",) * 3)):
                with k.at(x, PY + 0.1, zt + 2.35, pitch=-38):
                    with k.use("iron"):
                        k.box(0.05, 0.05, 2.4)
                    if k.lod < 2:
                        for i, q in enumerate(m):
                            with k.use(q):
                                a, b = 0.35 * i, 0.35 * (i + 1)
                                k.face([[0.03, 0, 2.3 - a], [0.03, 0, 2.3 - b], [0.13, 1.35, 1.95 - b], [0.13, 1.35, 1.95 - a]]); k.face([[0.01, 0, 2.3 - b], [0.01, 0, 2.3 - a], [0.11, 1.35, 1.95 - a], [0.11, 1.35, 1.95 - b]])
        for x in xs:
            s8.lantern_hanging(k, x, -56.6, 6.9, 1.3, 0.85, power=5)
        forecourt(k, site)


def forecourt(k, site):
    """Steps, lamp pedestals, carriage ramp on both sides, flower beds. Frame on the axis."""
    g = lambda x, y: float(site.ground(x + X0, y))
    with k.use("plinth"):
        n = 5
        z0 = min(g(-8, -62), g(8, -62), g(0, -62))
        for i in range(n):
            a = 0.36 * (n - i)
            top = PZ - (n - 1 - i) * (PZ - 0.25) / n - (PZ - 0.25) / n
            k.box(2 * HP + 0.4, a, top + 1.0, 0, PY - 0.4 - a / 2, -1.0) if top > z0 - 0.05 else None
        k.prism(s8._rect((-HP - 0.1, PY - 0.4, HP + 0.1, FY)), -1.0, PZ, top=False)
    for s in (-1, 1):
        with k.use("plinth"):
            k.box(1.7, 2.6, PZ + 1.35, s * (HP + 1.0), PY - 1.4, -1.0); k.box(1.35, 1.35, 0.55, s * (HP + 1.0), PY - 1.9, PZ + 0.35); k.box(1.5, 1.5, 0.12, s * (HP + 1.0), PY - 1.9, PZ + 0.9)
        s8.candelabrum(k, 4.4, 3, x=s * (HP + 1.0), y=PY - 1.9, z=PZ + 1.02, power=10)
        # ramp: from the carriage arch round the corner of the front block down to the street
        st = [(8.0, -58.75, -54.35, PZ), (10.5, -59.0, -54.35, 0.80), (13.0, -59.6, -54.35, 0.52), (15.6, -60.7, -54.35, 0.24), (18.5, -62.4, -53.6, 0.02), (21.5, -64.4, -51.5, -0.1)]
        L = [(s * x, y0, y1, max(z, g(s * x, (y0 + y1) / 2) + 0.03)) for x, y0, y1, z in st]
        for (xa, a0, a1, za), (xb, b0, b1, zb) in zip(L[:-1], L[1:]):
            q = [[xa, a0, za], [xb, b0, zb], [xb, b1, zb], [xa, a1, za]]
            low = [[xa, a0, -1.0], [xb, b0, -1.0], [xb, b0, zb], [xa, a0, za]]
            with k.use("setts"):
                k.face(q if s > 0 else q[::-1])
            with k.use("plinth"):
                k.face(low if s > 0 else low[::-1])
        with k.use("plinth"):                                                                                      # stone edge of the ramp, good to grind
            for (xa, a0, _, za), (xb, b0, _, zb) in zip(L[:-2], L[1:-1]):
                k.beam((xa, a0 - 0.1, za), (xb, b0 - 0.1, zb), 0.36, 0.36)
            xe, ye = L[-2][0], L[-2][1]
            k.box(1.4, 1.4, 2.0, xe, ye - 0.1, -1.0); k.box(1.55, 1.55, 0.14, xe, ye - 0.1, 0.95)
        s8.candelabrum(k, 4.4, 3, x=xe, y=ye - 0.1, z=1.08, power=10)
        # flower bed between ramp and steps
        bed = [(s * 9.3, -59.35), (s * 13.0, -60.05), (s * 15.4, -61.2), (s * 14.6, -62.4), (s * 9.3, -62.4)]
        zb = max(g(x, y) for x, y in bed) + 0.32
        with k.use("plinth"):
            P = bed if s > 0 else bed[::-1]
            k.prism(P[::-1] if s > 0 else P[::-1], -1.0, zb - 0.02, top=False)
        with k.use("shrub"):
            k.flat(bed, zb - 0.04)
            if k.lod < 2:
                with k.nocollide():
                    for i, (x, y, r) in enumerate(((10.4, -61.2, 0.75), (11.7, -61.3, 0.62), (12.9, -61.4, 0.7), (14.0, -61.7, 0.55), (11.2, -60.3, 0.5), (12.6, -60.7, 0.5))):
                        k.blobs([(s * x, y, zb + r * 0.35, r, r * 0.9, r * 0.75), (s * (x + 0.4), y + 0.25, zb + r * 0.7, r * 0.6, r * 0.5, r * 0.5)], 0.17, tris=110)
        # sphinx on a block beside the side door
        with k.use("plinth"):
            k.box(1.5, 3.0, 2.35, s * 22.6, -43.2, -1.0); k.box(1.65, 3.15, 0.14, s * 22.6, -43.2, 1.32)
        with k.use("white"):
            sphinx(k, s * 22.6, -43.1, 1.46)


def sphinx(k, x, y, z):
    """Lying lion body with the head and headcloth of a woman, looking to the avenue."""
    c = [(0, 0.35, 0.38, 0.3, 0.8, 0.33), (0, -0.42, 0.62, 0.3, 0.36, 0.45), (0, -0.55, 1.18, 0.16, 0.18, 0.22), (0, -0.44, 1.12, 0.29, 0.17, 0.3), (0, 0.95, 0.36, 0.33, 0.4, 0.36),
         ("cap", -0.22, -0.45, 0.32, -0.24, -1.25, 0.12, 0.15, 0.1), ("cap", 0.22, -0.45, 0.32, 0.24, -1.25, 0.12, 0.15, 0.1), ("cap", -0.34, 1.0, 0.28, -0.4, 0.4, 0.12, 0.18, 0.1), ("cap", 0.34, 1.0, 0.28, 0.4, 0.4, 0.12, 0.18, 0.1)]
    with k.at(x, y, z, scale=1.08):
        k.blobs(c, 0.06, tris=600)


# ---- cornices, parapets, attics, roofs ---------------------------------------------------------------------------------------------------

def crown(k):
    """Everything that runs round the building, parapets and their statues."""
    with k.at(X0, 0, 0):
        with k.use("trim"):
            k.sweep([(0.0, -0.8), (0.1, -0.76), (0.1, -0.62), (0.03, -0.56), (0.03, -0.3), (0.3, -0.12), (0.34, 0.0), (0.0, 0.1)], FOOT, True, Z1)
            up = around(moved(UPPER))
            up = [(x, y + 0.2 if y < -53 else y) for x, y in up]
            k.sweep([(0.0, 0.0), (0.16, 0.02), (0.16, 0.42), (0.22, 0.48), (0.06, 0.52), (0.06, 0.82)], up, True, ZE)
            k.cornice(up, 1.3, 0.95, Z2 - 0.92, True)
            s8.modillions(k, up, 0.86, 0.26, 0.82, 0.3, ZE + 0.86, True)
        with k.use("zinc"):
            k.sweep([(1.28, 0.04), (0.0, 0.42)], up, True, Z2) if k.lod < 2 else None
            k.flat(up, Z2 + 0.12)
        par = [(x, y + 0.2 if y < -53 else y) for x, y in around(moved(0.55))]
        with k.use("white"):
            n = len(par)
            for i in range(n):
                a, b = par[i], par[(i + 1) % n]
                near = max(a[1], b[1]) < -27.0
                s8.balusters(k, [a, b], 1.36, Z2 + 0.12, post=BAY if a[1] == b[1] and near else 4.4, w=0.34, r=0.12, lace="openrail")
        s8_stat = [(x * BAY / 2, FY + 0.75) for x in (-5, -3, -1, 1, 3, 5)]
        poses = ["robe", "standing", "robe", "standing", "robe", "standing"]
        for i, (x, y) in enumerate(s8_stat):
            roof_statue(k, x, y, 0, poses[i])
        for s in k.mirrored("x"):
            x = HF - 0.55
            with k.use("white"):
                s8.obelisk(k, 2.75, x, FY + 0.75, Z2 + 1.5); s8.obelisk(k, 2.75, HS - 0.55, SY + 0.75, Z2 + 1.5)
            for i, y in enumerate((-51.2, -47.3, -43.4)):
                roof_statue(k, x, y, 90, ("standing", "robe", "standing")[i])
            roof_statue(k, HF + 3.0, SY + 0.75, 0, "standing"); roof_statue(k, HF + 6.6, SY + 0.75, 0, "robe")


def roof_statue(k, x, y, yaw, pose):
    with k.use("white"):
        k.box(0.78, 0.78, 0.42, x, y, Z2 + 1.42, bottom=True)
        k.statue(2.5, pose, x, y, Z2 + 1.84, yaw=yaw, res=0.07, tris=300) if k.lod < 2 else None


def attic(k, x0, y0, x1, y1, z1, axes_x=(), axes_y=(), win=(1.35, 0.95), cornice=0.55, mat="render", teeth=False):
    """Upper storey set back from the parapet: walls with small windows, pilaster strips and a cornice. axes_x: windows on the front and back, axes_y: on the two sides."""
    P = s8._rect((x0, y0, x1, y1))
    h = z1 - Z2
    zw = z1 - 2.45
    for i, L in enumerate(k.sides(P)):
        ax = axes_x if i % 2 == 0 else axes_y
        o0 = P[i][0] if i % 2 == 0 else P[i][1]
        sg = 1 if i in (0, 1) else -1
        ops = [rect((q - o0) * sg, zw, win[0], win[1]) for q in ax]
        with k.use(mat):
            k.wall(L, h, ops, 0.25, 0, Z2, frame="door", bars=(1, 0))
        with k.use("trim"):
            for o in ops:
                s8.frame(k, o, 0.18, 0.08)
            m = [((a[0].bounds[2] + b[0].bounds[0]) / 2) for a, b in zip(sorted(ops, key=lambda q: q[0].bounds[0])[:-1], sorted(ops, key=lambda q: q[0].bounds[0])[1:])]
            for x in [0.45, *m, L - 0.45]:
                s8.block(k, x - 0.42, x + 0.42, Z2, z1 - 0.7, 0.12)
    with k.use("trim"):
        k.cornice(P, cornice, 0.6, z1 - 0.6, True)
        if teeth:
            s8.dentils(k, P, 0.8, 0.26, 0.3, 0.24, z1 - 0.72, True)


def roofs(k):
    with k.at(X0, 0, 0):
        # front block
        attic(k, -12.0, -50.0, 12.0, -26.5, 26.75, [-6.9, -2.3, 2.3, 6.9], [-46, -41.5, -37, -32.5], cornice=0.5, mat="wall", teeth=True)
        with k.use("slate"):
            s8.mansard(k, (-11.7, -49.7, 11.7, -26.8), (-7.3, -43.7, 7.3, -30.7), 26.8, 31.4, 7, bulge=0.5, ribs=True, rib_mat="crest")
        with k.use("zinc"):
            k.flat(s8._rect((-7.4, -43.8, 7.4, -30.6)), 32.15)
        deck = s8._rect((-7.4, -43.8, 7.4, -30.6))
        with k.use("crest"):
            k.cornice(deck, 0.45, 0.85, 31.3, True, "simple")
            s8.crest(k, deck, 0.95, 32.2)
            for x, y in deck:
                s8.spike(k, 3.9, x, y, 33.1, 0.2)
            for i in range(6):
                s8.urn(k, 2.05, (i - 2.5) * 4.6, -49.7, 26.8)
            for y in (-45.2, -40.6, -36.0, -31.4, -26.9):
                for s in (-1, 1):
                    s8.urn(k, 2.05, s * 11.6, y, 26.8)
            for x in (-4.9, 0, 4.9):                                                                                # round dormers
                dormer(k, x, -46.3, 30.3)
        # joint between front block and stage house
        with k.use("zinc"):
            for s in k.mirrored("x"):
                k.face([[12.5, -26.5, 26.2], [12.5, -22, 26.2], [6, -22, 30], [6, -26.5, 30]])
            k.flat(s8._rect((-6, -31, 6, -22)), 30.0)
        # stage house and auditorium
        H = 14.2
        A, B = -22.5, 35.3
        ws = [-17.8 + i * 4.75 for i in range(11)]
        with k.use("render"):
            for i, L in enumerate(k.sides(s8._rect((-H, A, H, B)))):
                if i % 2:
                    ax = [(y - A) if i == 1 else (B - y) for y in ws]
                    ops = [rect(x, 27.4, 1.15, 1.75, "window" if j in (0, 1, 2) and i == 1 or j in (0, 1, 2) and i == 3 else "blind") for j, x in enumerate(ax)]
                    k.wall(L, 31.0 - Z2, ops, 0.16, 0, Z2)
                    with k.use("trim"):
                        for o in ops:
                            s8.frame(k, o, 0.14, 0.07)
                            x_, z_, x__, _ = o[0].bounds
                            s8.sill(k, (x_ + x__) / 2, z_, 2.0, 0.25, 0.16)
                        for x in [0.6] + [(a + b) / 2 for a, b in zip(ax[:-1], ax[1:])] + [L - 0.6]:
                            s8.block(k, x - 0.4, x + 0.4, 24, 30.9, 0.1)
                else:
                    k.wall(L, 31.0 - Z2, [], 0.2, 0, Z2)
        R = s8._rect((-H, A, H, B))
        with k.use("trim"):
            k.cornice(R, 0.75, 0.75, 31.0, True)
        with k.use("white"):
            q = s8._rect((-H + 0.3, A + 0.3, H - 0.3, B - 0.3))
            s8.balusters(k, q, 1.55, 31.8, post=4.4, w=0.36, r=0.13, closed=True, lace="openrail")
        with k.use("zinc"):
            k.flat(R, 31.85)
        with k.use("crest"):
            for j in range(13):
                for s in (-1, 1):
                    s8.urn(k, 2.35, s * (H - 0.3), A + 0.3 + (B - A - 0.6) * j / 12, 33.4)
            for x in (-7.1, 0, 7.1):
                s8.urn(k, 2.35, x, A + 0.3, 33.4); s8.urn(k, 2.35, x, B - 0.3, 33.4)
        with k.use("slate"):
            s8.mansard(k, (-H + 0.9, A + 0.9, H - 0.9, B - 0.9), (-8.3, -14.0, 8.3, 27.0), 32.2, 39.2, 8, bulge=0.45, ribs=True, rib_w=0.6, rib_mat="crest")
        with k.use("zinc"):                                                                                         # sheet metal bands on the slates
            for y in (-8.5, 2.5, 9.0, 13.5, 20.5):
                bands(k, y)
        D = s8._rect((-8.3, -14.0, 8.3, 27.0))
        with k.use("crest"):
            k.cornice(D, 0.6, 1.4, 39.1, True, "simple")
            s8.crest(k, D, 1.05, 40.5, step=1.4)
            for x, y in D:
                s8.spike(k, 3.0, x, y, 41.5, 0.2)
        with k.use("zinc"):
            for s in k.mirrored("x"):
                k.face([[8.3, -14, 40.55], [8.3, 27, 40.55], [0, 27, 41.35], [0, -14, 41.35]])
            k.box(5.5, 7.5, 1.1, 0.8, 9.5, 41.0)
        for y in (20.4, -5.9):
            lantern(k, y)
        # house behind the stage
        with k.use("render"):
            for i, L in enumerate(k.sides(s8._rect((-H, B - 0.5, H, 53.9)))):
                k.wall(L, 26.2 - Z2, [rect(x, 22.8, 1.1, 1.7) for x in ((3.8, 8.6, 13.4) if i == 1 else (5.2, 10, 14.8) if i == 3 else (3.5, 8.8, 14.2, 19.6, 24.9) if i == 2 else ())], 0.2, 0, Z2)
        Q = s8._rect((-H, B - 0.5, H, 53.9))
        with k.use("trim"):
            k.cornice(Q, 0.5, 0.6, 26.2, True)
        with k.use("slate"):
            s8.mansard(k, (-H + 0.3, 30, H - 0.3, 53.5), (-9.4, 30, 9.4, 47.0), 26.8, 31.8, 6, bulge=0.55, ribs=True, rib_mat="crest")
        with k.use("zinc"):
            s8.mansard(k, (-9.4, 30, 9.4, 47.0), (-0.05, 30, 0.05, 39.0), 31.8, 34.7, 1, bulge=0)
        # wings beside: sheet roofs, pavilions
        for s in k.mirrored("x"):
            with k.use("zinc"):
                for a, b in ((-28.6, -6.1), (17.5, 40.0)):
                    k.face([[24.2, a, 21.4], [24.2, b, 21.4], [14.2, b, 26.2], [14.2, a, 26.2]])
                k.face([[24.2, 48.0, 21.4], [24.2, 52.2, 21.4], [14.2, 52.2, 24.5], [14.2, 48.0, 24.5]])
                k.face([[24.2, 52.2, 21.4], [14.2, 53.6, 21.4], [14.2, 52.2, 24.5]])
            wing(k, 13.8, -6.1, 24.35, 17.9, 27.05, 30.1, [MID + i * STEP for i in range(-2, 3)], (15.0, -1.7, 20.4, 13.5), crest_=0.8)
            wing(k, 17.2, 39.9, 24.2, 48.6, 27.05, 30.2, [44.25], (19.3, 42.4, 22.1, 46.1), crest_=0.6)
            wing(k, 17.2, -38.6, 24.1, -28.8, 26.0, 30.3, [-33.7], (19.1, -35.7, 22.2, -31.7), crest_=0.7, spikes=True, mat="wall")


def bands(k, y, n=6):
    """Sheet metal strip up both long slopes of the big roof at depth y."""
    if k.lod:
        return
    p = []
    for i in range(9):
        a = i / 8 * math.pi / 2
        s, h = 0.55 * i / 8 + 0.45 * (1 - math.cos(a)), 0.55 * i / 8 + 0.45 * math.sin(a)
        p.append((13.3 + (8.3 - 13.3) * s, 32.2 + 7.0 * h))
    for (xa, za), (xb, zb) in zip(p[:-1], p[1:]):
        for s in (-1, 1):
            q = [[s * (xa + 0.05), y - 0.35, za + 0.04], [s * (xa + 0.05), y + 0.35, za + 0.04], [s * (xb + 0.05), y + 0.35, zb + 0.04], [s * (xb + 0.05), y - 0.35, zb + 0.04]]
            k.face(q if s > 0 else q[::-1])


def wing(k, x0, y0, x1, y1, z1, z2, axes, head, crest_=0.8, spikes=False, mat="render"):
    """Pavilion on the parapet with a mansard roof."""
    attic(k, x0, y0, x1, y1, z1, (), axes, win=(1.2, 1.9), cornice=0.5, mat=mat)
    with k.use("slate"):
        s8.mansard(k, (x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2), head, z1 + 0.05, z2, 3, bulge=0.35, ribs=True, rib_w=0.3, rib_mat="crest")
    H = s8._rect(head)
    with k.use("zinc"):
        k.flat(H, z2 + 0.03)
    with k.use("crest"):
        k.cornice(H, 0.35, 0.4, z2 - 0.3, True, "simple")
        s8.crest(k, H, crest_, z2, step=0.9, rings=False)
        if spikes:
            for x, y in H:
                s8.spike(k, 2.6, x, y, z2 + crest_, 0.16)
        for x, y in s8._rect((x0 + 0.35, y0 + 0.35, x1 - 0.35, y1 - 0.35)):
            s8.urn(k, 2.1, x, y, z1)


def dormer(k, x, y, z):
    """Small round window in the slates of the front roof."""
    if k.lod:
        return
    with k.at(x, y, z):
        with k.use("crest"):
            k.box(1.5, 1.6, 0.9, 0, 0.8, -0.2)
            s8.strip(k, 1.75, 0, 0.7, 0.18, 0.2)
            s8.relief(k, [(-0.8, 0.88), (0.8, 0.88), (0, 1.35)], 0.05)
            k.face([[-0.85, -0.1, 0.88], [0, -0.1, 1.38], [0, 1.8, 1.38], [-0.85, 1.8, 0.88]][::-1]); k.face([[0.85, -0.1, 0.88], [0, -0.1, 1.38], [0, 1.8, 1.38], [0.85, 1.8, 0.88]])
        with k.use("glass"), k.at(0, -0.03, 0.3, pitch=90):
            k.lathe([(0.34, 0), (0, 0.001)], 10)


def lantern(k, y):
    """Eight-sided ventilation lantern on the stage house."""
    with k.at(0, y, 41.0):
        with k.use("crest"):
            k.lathe([(2.5, 0), (2.5, 0.5), (2.15, 0.6)], 8 if k.lod == 0 else 14, crease=5)
            for _ in k.ring(8, 2.15 * 0.924, 22.5):
                w = 2 * 2.15 * 0.3827
                k.wall(w, 3.5, [rect(0, 1.0, w * 0.62, 2.4)], 0.12, -w / 2, 0.55, glass="zinc")
                k.box(0.22, 0.22, 3.4, w / 2, 0.0, 0.6)
            k.lathe([(2.2, 3.9), (2.75, 4.1), (2.75, 4.28), (1.7, 5.0), (0.9, 5.75), (0.5, 6.1), (0.42, 6.4), (0.5, 6.45), (0, 6.7)], 8 if k.lod == 0 else 14, crease=5)
            s8.spike(k, 3.2, 0, 0, 6.5, 0.2)


# ---- light -------------------------------------------------------------------------------------------------------------------------------

def lights(k):
    """Photographs 11 and 12: the walls themselves stay dim; what glows is the loggia, the porch behind its three arches, and the balustrade with the statues, lit from the cornice at their feet."""
    with k.at(X0, 0, 0):
        for i in range(5):
            k.flood((i - 2) * BAY, -51.6, 13.2, 14)                                                                 # loggia
        for x in (-4.55, 0, 4.55):
            k.flood(x, PY + 2.5, 4.4, 9)                                                                            # porch
        for i in range(7):
            k.flood((i - 3) * 4.4, FY - 1.0, Z2 + 0.2, 3.0, (0, 1))                                                 # statues and balustrade over the front
        for x in (-9, -3, 3, 9):
            k.flood(x, -52.2, 21.2, 9, (0, 1))                                                                      # the wall behind them
        for x in (-12.5, -4.5, 4.5, 12.5):
            k.flood(x, -72, 1.0, 50, (0, 1))                                                                        # what the street gives to the front
        for s in (-1, 1):
            k.flood(s * 21, -54, 0.6, 30, (0, 1))
            k.flood(s * 20, -38.4, 13.2, 10); k.flood(s * 13.4, -45.5, 13.2, 9)                                     # side loggias
            for y in (-20, 25):
                k.flood(s * 36, y, 5, 40, (-s, 0))


def build(k):
    materials(k)
    site = Site(E, N, FRONT)
    if k.lod == 2:
        far(k)
        lights(k)
        return
    porch(k, site)
    with s8.coarse(k):
        front_block(k)
        sides(k)
        crown(k)
        roofs(k)
    lights(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("opera", build, smallest=0.25, rays=(56, 32, 24), e=E, n=N, front=FRONT, replaces=["w24000390", "w1345994568", "w1345994569", "w1345994570"],
               info={"name": "Magyar Állami Operaház", "name_en": "Hungarian State Opera House", "year": 1884, "architect": "Ybl Miklós"})
