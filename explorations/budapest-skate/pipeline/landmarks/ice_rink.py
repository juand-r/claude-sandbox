"""Hall of the City Park Ice Rink (Varosligeti Mujegpalya), 1893-1895 by Imre Francsek; renewed 2011.

Plan: OpenStreetMap w25228492 (152.4 m long): middle block with three towers of windows, two glazed wings with octagonal pavilions, curved ends.
Heights above the origin (see GROUND), from a camera fitted to photograph 01 (seen from the castle island): promenade -1.47 m (built at -1.20, see below), string course 2.95, cornice of the side blocks 7.86, parapet of the corner
pavilions 9.64, cornice of the tower 12.63, top of its arch 15.27, clock gable 17.8, foot of the dome 17.6, top of the dome 22.45, tip of the spire 30.5; small domes 11.56 to 13.74, tip 16.5.
Street side from photographs 08 and 09: the street lies 1 to 2 m above the origin, one storey is seen, stairs lead to a round porch.
The promenade in front (own floor, one step down to the lake) follows photographs 02, 05 and 06; the edge of the ice is OpenStreetMap w299440196.
The lake of the city stands at WATER, half a metre above the promenade measured in the photographs: the hall is lifted by 0.50 m and the promenade by another 0.27 m, so that it stays dry.
Guessed: ornament over the windows, division of the end wings, railings.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import box as rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
import shared_g9 as S  # noqa: E402
from shared_lights import lit_windows  # noqa: E402

E, N, FRONT = 2987.89, 1863.01, 43.3
WALK, STRING, CORNICE, ICE = -1.20, 2.95, 7.86, -1.48
WATER = 102.41                                                     # altitude of the lake in terrain.npz
GROUND = WATER - ICE                                               # altitude of z = 0; the terrain at the origin is 0.50 m lower
FOOT = -0.6                                                        # walls of the street side begin here, under the terrain
WING_GLASS, WING_EAVES, WING_ROOF = 3.35, 6.25, 8.1


def materials(k):
    k.material("wall", "#d2ccbe", rough=0.85, pattern="bands", size=(1.0, 0.36), line=0.03, vary=0.08, color2="#b4ada0")
    k.material("plain", "#d4cec1", rough=0.85, vary=0.08)
    k.material("trim", "#ddd8cb", rough=0.8, vary=0.06)
    k.material("base", "#b7b0a0", rough=0.9, pattern="ashlar", size=(1.2, 0.45), line=0.014, vary=0.10, color2="#8d8677")
    k.material("dome", "#4b5157", rough=0.45, metal=0.4, pattern="scales", size=(0.32, 0.24), color2="#363b40", vary=0.10)
    k.material("lead", "#737b81", rough=0.5, metal=0.5, vary=0.08)
    k.material("roof", "#8f999e", rough=0.45, metal=0.45, pattern="seams", size=(0.62, 4.0), color2="#747d82")
    k.material("glass", "#262c30", rough=0.08, kind="window", pattern="panes", size=(0.55, 0.9), color2="#4f3426", line=0.08, lit=0.45)
    k.material("wing", "#2b3236", rough=0.08, kind="window", pattern="panes", size=(1.25, 2.9), color2="#4d5558", line=0.06, lit=0.55)
    k.material("door", "#472a1f", rough=0.5, kind="window", pattern="panes", size=(0.6, 1.1), color2="#5d3524", line=0.16, lit=0.5)
    k.material("walk", "#8d8a83", rough=0.9, pattern="paving", size=(0.6, 0.4), line=0.012, vary=0.10, color2="#6f6c66")
    k.material("edge", "#b9b5aa", rough=0.85, pattern="ashlar", size=(1.6, 1.0), line=0.012, vary=0.08, color2="#918d82")
    k.material("rail", "#3a4043", rough=0.5, metal=0.5)
    k.material("gold", "#c79a3a", rough=0.3, metal=1.0)


def square_dome(k, rows, ribs=True):
    """Dome over a square: rows = [(half side, z), ...] from the foot up, smooth from row to row, with a rib on every edge."""
    P = np.array(rows, float); d = np.gradient(P, axis=0); nz = np.column_stack([d[:, 1], -d[:, 0]]); nz /= np.linalg.norm(nz, axis=1)[:, None]
    for a in range(4):
        with k.at(yaw=90 * a):
            v = np.array([[s * h, -h, z] for h, z in P for s in (-1, 1)]); n = np.array([[0, -q[0], q[1]] for q in nz for _ in (0, 1)]); f = [t for i in range(len(P) - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
            length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); k.mesh(v, np.array(f), n=n, uv=np.array([[s * h, l] for (h, _), l in zip(P, length) for s in (-1, 1)]))
            if ribs and k.lod == 0:
                with k.use("lead"):
                    k.tube([(h, -h, z) for h, z in P], 0.05 + 0.02 * P[0, 0], 4)


def finial(k, z, h, r):
    """Metal spire: vase, ball, needle."""
    with k.use("lead"), k.nocollide():
        k.lathe([(r, 0), (1.25 * r, 0.10 * h), (0.45 * r, 0.24 * h), (1.05 * r, 0.33 * h), (0.36 * r, 0.42 * h), (0.15 * r, 0.75 * h), (0.09 * r, h), (0, h)], k.seg(7, 4), z=z)
    with k.use("gold"), k.nocollide():
        k.sphere(0.45 * r, z=z + 0.54 * h, n=6)


def triple(k, x, z=3.1):
    """Arched window between two narrow side lights (these only near by)."""
    return [arched(x, z, 1.05, 3.45, n=k.seg(6, 3))] + [rect(x + s * 1.05, z + 0.1, 0.42, 2.05) for s in (-1, 1) if k.lod == 0]


def ornament(k, x, z=3.1):
    """Sills, posts and the shell over a triple window."""
    with k.use("trim"):
        k.box(3.0, 0.30, 0.16, x, -0.10, z - 0.16, bottom=True)
        for s in (-1, 1):
            k.box(0.24, 0.16, 2.3, x + s * 0.69, -0.06, z); k.box(0.24, 0.16, 2.3, x + s * 1.40, -0.06, z); k.box(1.15, 0.24, 0.18, x + s * 1.05, -0.09, z + 2.3, bottom=True)
        if k.lod == 0:
            k.surround(arched(x, z + 2.4, 1.05, 1.05, n=6), 0.24, 0.12, sill=False); k.plate([(x + 0.55 * math.cos(t), z + 3.75 + 0.42 * math.sin(t)) for t in np.linspace(-0.3, math.pi + 0.3, 7)], 0.16, -0.16)
            for s in (-1, 1):
                k.plate([(x + s * a, z + b) for a, b in ((0.5, 3.95), (1.15, 3.55), (1.30, 2.9), (1.12, 2.9), (1.0, 3.3), (0.62, 3.5))][::s], 0.10, -0.10)


def front(k, L, axes, z0=WALK, top=CORNICE, arches=True, upper=True, low=0.0):
    """Wall of the middle block, its frame at the start: arches on the ground floor, string course, triple windows, cornice (made elsewhere)."""
    doors = [arched(x, z0, 2.3, 3.3, "door", n=k.seg(8, 4)) for x in axes] if arches and k.lod < 2 else []
    wins = [w for x in axes for w in triple(k, x)] if upper else []
    with k.use("base"):
        k.box(L, 0.10, 0.5, L / 2, 0.0, z0 - 0.9 + low)
    with k.use("wall"):
        k.wall(L, STRING - z0, doors, z=z0, depth=0.45, glass="door"); k.wall(L, top - STRING, wins, z=STRING, depth=0.30, glass="glass", frame="trim", bars=(1, 2))
    with k.use("trim"):
        k.box(L, 0.36, 0.24, L / 2, -0.06, STRING - 0.24, bottom=True)
        for x in axes if arches and k.lod == 0 else ():            # rusticated stones of the arch
            for t in np.linspace(0.25, math.pi - 0.25, 5):
                with k.at(x, -0.05, z0 + 2.15, roll=0):
                    c, s = math.cos(t), math.sin(t); k.plate([(1.17 * c - 0.13 * s, 1.17 * s + 0.13 * c), (1.17 * c + 0.13 * s, 1.17 * s - 0.13 * c), (1.75 * c + 0.19 * s, 1.75 * s - 0.19 * c), (1.75 * c - 0.19 * s, 1.75 * s + 0.19 * c)], 0.12, 0)
    for x in axes if upper else ():
        ornament(k, x)


def pavilion_dome(k, half, z):
    """Small dome of a corner pavilion: drum with round windows in the corners, dome, finial."""
    with k.use("plain"):
        k.box(2 * half, 2 * half, 1.0, z=z)
        for a in range(4) if k.lod == 0 else ():
            with k.at(yaw=45 + 90 * a):
                k.box(0.9, 0.5, 1.6, 0, -half * 1.30, z); k.plate([(0.45 * math.cos(t), z + 1.6 + 0.30 * math.sin(t)) for t in np.linspace(0, math.pi, 7)], 0.5, -half * 1.30 - 0.25); S.disc(k, (0, -half * 1.30 - 0.27, z + 1.05), (0, -1, 0), 0.24, 0.05, 10)
    with k.use("dome"):
        square_dome(k, [(half * 0.94, z + 1.0), (half * 0.86, z + 1.95)], ribs=False)
    with k.use("trim"):
        k.sweep([(0, 0), (0.22, 0.10), (0.22, 0.24), (0, 0.30)], [(-half * 0.9, -half * 0.9), (half * 0.9, -half * 0.9), (half * 0.9, half * 0.9), (-half * 0.9, half * 0.9)], closed=True, z=z + 1.75)
    with k.use("dome"):
        square_dome(k, [(half * q * 0.98, z + 1.95 + 2.15 * t) for q, t in ((1.0, 0), (0.985, 0.22), (0.92, 0.45), (0.79, 0.68), (0.58, 0.87), (0.25, 1.0))][:: (1 if k.lod < 2 else 5)])
    finial(k, z + 4.05, 2.8, 0.36)


def tower(k):
    """Middle of the lake front: big arched window between two piers, clock gable, dome with four turrets."""
    x0, x1, y0, y1 = -5.6, 6.5, -10.7, 2.1; mid = (x0 + x1) / 2; pier = 2.35; top = 12.63
    with k.at(x0, y0, 0):                                          # lower part
        L = x1 - x0; w = [arched(L / 2 + d, 3.15, 1.35, 3.5, n=k.seg(8, 3)) for d in (-2.15, 0, 2.15)]; d = [arched(L / 2 + s * 2.35, WALK, 1.7, 3.1, "door", n=k.seg(8, 3)) for s in (-1, 1)] + [arched(L / 2, WALK + 0.9, 1.5, 2.4, "blind", n=k.seg(8, 3))]
        with k.use("wall"):
            k.wall(L, STRING - WALK, d, z=WALK, depth=0.5, glass="door"); k.wall(L, CORNICE - STRING, w, z=STRING, depth=0.4, glass="glass", frame="trim", bars=(1, 2))
            big = arched(L / 2, 8.75, 6.2, 4.6, n=k.seg(18, 6)); face = shapely.union_all([rectangle(0, CORNICE, L, top), shapely.Point(L / 2, 10.3).buffer(4.3)]).intersection(rectangle(0, CORNICE, L, 20))
            k.wall(L, top - CORNICE, [big], z=CORNICE, outline=face, depth=0.7, glass="glass", frame="door", bars=(3, 1), bar=0.12)
        with k.use("trim"):
            k.box(L + 0.1, 0.42, 0.26, L / 2, -0.10, STRING - 0.24, bottom=True); k.box(L - 2 * pier, 0.3, 0.16, L / 2, -0.10, 2.98)
            for q in (-3.15, -1.08, 1.08, 3.15):                    # columns between the three windows
                with k.at(L / 2 + q, -0.12, 3.2):
                    k.lathe([(0.19, 0), (0.16, 2.6), (0.24, 2.75), (0.24, 2.9)], k.seg(8, 4))
            k.balustrade([(pier + 0.15, -0.15), (L - pier - 0.15, -0.15)], 0.8, 0.34, 7.95 + 0.05)
            for s in (0, 1):                                       # rusticated piers
                x = pier / 2 if s == 0 else L - pier / 2
                with k.use("wall"):
                    k.box(pier, 0.42, 12.63 - WALK, x, -0.19, WALK)
                if k.lod == 0:                                     # cartouche
                    k.plate([(x + 0.55 * u, 11.0 + 0.85 * v) for u, v in ((-0.6, -0.9), (0, -1.2), (0.6, -0.9), (1, 0.1), (0.7, 0.8), (1.1, 1.1), (-1.1, 1.1), (-0.7, 0.8), (-1, 0.1))], 0.12, -0.50)
            arch = S.arc(L / 2, 10.3, 3.1, 0, 180, k.seg(16, 6)); out = S.arc(L / 2, 10.3, 4.55, 10, 170, k.seg(16, 6))
            k.plate([(p[0], p[1]) for p in arch][::-1] + [(p[0], p[1] + 0.35) for p in out], 0.85, -0.45)
            k.plate([(L / 2 - 1.55, 14.6), (L / 2 + 1.55, 14.6), (L / 2 + 1.15, 15.5), (L / 2 + 0.95, 17.0), (L / 2 + 0.6, 17.5), (L / 2, 17.8), (L / 2 - 0.6, 17.5), (L / 2 - 0.95, 17.0), (L / 2 - 1.15, 15.5)], 0.9, -0.35)
            if k.lod == 0:                                         # shield over the arch and coat of arms on the balustrade
                k.plate([(L / 2 + 0.75 * math.cos(t), 14.1 + 0.65 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.2, -0.62); k.plate([(L / 2 + 1.1 * math.cos(t), 8.5 + 0.75 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], 0.25, -0.55)
        with k.use("glass"), k.at(0, -0.38, 0):
            k.face([[L / 2 - 0.3, 0, 15.6], [L / 2 + 0.3, 0, 15.6], [L / 2 + 0.3, 0, 16.6], [L / 2, 0, 16.9], [L / 2 - 0.3, 0, 16.6]])
    body = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    with k.use("wall"):
        k.sweep([(0, CORNICE - 1.0), (0, top)], [(x1, y0), (x1, y1), (x0, y1), (x0, y0)])
        for a, b in (((x1, y0), (x1, -9.4)), ((x0, -9.4), (x0, y0))):
            with k.along(a, b) as L:
                k.wall(L, CORNICE - WALK, z=WALK)
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.05), (0.30, 0.22), (0.30, 0.42), (0, 0.50)], [(x1, y0 - 0.38), (x1, y1), (x0, y1), (x0, y0 - 0.38)], z=top - 0.45); k.sweep([(0, 0), (0.10, 0.05), (0.26, 0.20), (0.26, 0.36), (0, 0.42)], body, closed=True, z=CORNICE - 0.40)
        for s in (0, 1):                                           # tops of the piers: shell gable and turret
            for y in (y0 + 0.9, y1 - 1.2):
                x = x0 + pier / 2 if s == 0 else x1 - pier / 2
                with k.at(x, y, top):
                    k.box(pier + 0.4, 2.2, 0.35); k.box(pier - 0.1, 1.9, 0.9, z=0.35)
                    for q in (-1, 1):
                        k.plate([(1.15 * math.cos(t), 1.25 + 0.75 * math.sin(t)) for t in np.linspace(0, math.pi, k.seg(9, 4))], 0.3, q * 0.95 - 0.15)
                    k.lathe([(0.78, 1.25), (0.70, 1.9), (0.92, 2.0), (0.92, 2.2), (0.6, 2.35)], k.seg(8, 4))
                with k.use("lead"), k.at(x, y, top):
                    k.lathe([(0.60, 2.35), (0.66, 2.65), (0.52, 3.0), (0.16, 3.4), (0.22, 3.85), (0.06, 4.1), (0, 5.3)], k.seg(7, 4))
    cx, cy = mid, -4.3                                             # dome
    with k.use("roof"):
        k.flat([(x0, y0 + 0.75), (x1, y0 + 0.75), (x1, y1), (x0, y1)], top + 0.05)
    with k.at(cx, cy, 0):
        with k.use("dome"):
            square_dome(k, [(4.5, 12.7), (4.05, 14.2), (3.85, 17.0)], ribs=False)
        with k.use("trim"):
            k.sweep([(0, 0), (0.25, 0.10), (0.55, 0.28), (0.55, 0.46), (0, 0.62)], [(-3.85, -3.85), (3.85, -3.85), (3.85, 3.85), (-3.85, 3.85)], closed=True, z=17.0)
            for a in (1, 3):                                       # dormers of the sides
                with k.at(yaw=90 * a):
                    k.box(1.9, 1.3, 3.4, 0, -4.05, 12.7); k.plate([(1.0 * math.cos(t), 16.1 + 0.62 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], 1.3, -4.7)
                    with k.use("glass"):
                        k.face([[-0.35, -5.92, 14.2], [0.35, -5.92, 14.2], [0.35, -5.92, 15.4], [0, -5.92, 15.75], [-0.35, -5.92, 15.4]])
        with k.use("dome"):
            rows = [(3.95, 0), (3.92, 0.12), (3.76, 0.30), (3.48, 0.48), (3.06, 0.65), (2.52, 0.81), (1.90, 0.94), (1.50, 1.0)]; square_dome(k, [(a, 17.6 + 4.85 * t) for a, t in (rows if k.lod < 2 else rows[::7])])
        with k.use("lead"):
            k.sweep([(0, 0), (0.18, 0.06), (0.42, 0.36), (0.42, 0.52), (0, 0.6)], [(-1.4, -1.4), (1.4, -1.4), (1.4, 1.4), (-1.4, 1.4)], closed=True, z=22.4); k.frustum([(-1.4, -1.4), (1.4, -1.4), (1.4, 1.4), (-1.4, 1.4)], 0.55, 0.35, 23.0)
        finial(k, 23.4, 7.1, 0.55)


def middle(k):
    left, right = [(-19.8, -9.7), (-13.5, -9.7)], [(14.5, -9.7), (20.3, -9.7)]
    for (a, b), axes in ((left, (3.15,)), (right, (2.9,)), (((-13.5, -9.4), (-5.6, -9.4)), (2.05, 5.85)), (((6.5, -9.4), (14.5, -9.4)), (2.1, 5.9))):
        with k.along(a, b) as L:
            front(k, L, axes)
    for a, b in (((-19.8, 7.5), (-19.8, -9.7)), ((20.3, -9.7), (20.3, 7.6)), ((-13.5, -9.7), (-13.5, -9.4)), ((14.5, -9.4), (14.5, -9.7))):
        with k.along(a, b) as L:
            front(k, L, (), upper=False)
    for a, b, n in (((20.3, 7.6), (8.0, 7.6), 3), ((-7.4, 7.6), (-19.8, 7.6), 3)):
        with k.along(a, b) as L:                                   # street side
            w = [arched((i + 0.5) * L / n + d, 3.0, 0.95, 2.9, n=k.seg(6, 2)) for i in range(n) for d in (-0.62, 0.62)] if k.lod < 2 else []
            with k.use("wall"):
                k.wall(L, CORNICE - FOOT, w, z=FOOT, depth=0.35, glass="glass", frame="trim", bars=(1, 2))
            with k.use("trim"):
                k.box(L, 0.24, 0.18, L / 2, -0.06, 2.65, bottom=True)
                for i in range(n if k.lod < 2 else 0):
                    k.plate([((i + 0.5) * L / n + 1.45 * math.cos(t), 6.1 + 0.75 * math.sin(t)) for t in np.linspace(0.1, math.pi - 0.1, 9)], 0.12, -0.12)
    body = [(-19.8, -9.55), (20.3, -9.55), (20.3, 7.6), (-19.8, 7.6)]
    with k.use("trim"):
        S.cornice(k, body, 0.55, 0.62, CORNICE - 0.30, closed=True)
        for a, b in (left, right):                                 # parapets of the corner pavilions
            x0, x1 = a[0], b[0]; q = [(x0, -9.7), (x1, -9.7), (x1, -2.4), (x0, -2.4)]
            k.sweep([(0.05, 0), (0.05, 1.30), (0.18, 1.36), (0.18, 1.52), (-0.30, 1.52), (-0.30, 0)], q, closed=True, z=CORNICE + 0.28)
    with k.use("roof"):
        k.flat(body, CORNICE + 0.25)
        k.hip_roof([(-13.8, -9.0), (-5.6, -9.0), (-5.6, 7.2), (-13.8, 7.2)], 2.4, CORNICE + 0.3, over=0.0); k.hip_roof([(6.5, -9.0), (14.8, -9.0), (14.8, 7.2), (6.5, 7.2)], 2.4, CORNICE + 0.3, over=0.0)
    for x in (-16.65, 17.4):
        with k.at(x, -5.6, 0):
            pavilion_dome(k, 2.05, CORNICE + 1.5)
    # round porch towards the street
    ring = [(8.3 - 0.3, 7.6)] + [p for p in S.arc(0.3, 3.2, 7.9, 34, 146, k.seg(9, 4))] + [(-7.4, 7.6)]
    for i, (a, b) in enumerate(zip(ring[:-1], ring[1:])):
        with k.along(a, b) as L:
            with k.use("wall"):
                k.wall(L, CORNICE - 0.3, [arched(L / 2, 2.4, min(1.2, 0.6 * L), 3.6, "door" if abs(i - (len(ring) - 2) / 2) < 1 else "window", n=8)] if L > 1.2 else (), z=0.3, depth=0.35, glass="glass")
    with k.use("trim"):
        S.cornice(k, ring, 0.45, 0.55, CORNICE - 0.25)
    with k.use("roof"):
        k.lathe([(8.2, CORNICE + 0.28), (3.0, CORNICE + 1.4), (0, CORNICE + 1.7)], k.seg(18, 8), 0.3, 3.2, 0, a0=30, a1=150)
    with k.use("base"), k.at(0.3, 11.0, 0, yaw=180):
        k.box(5.4, 1.8, 2.5, 0, 0.3, -0.1)
        with k.at(0, -0.6 - 8 * 0.32, 0):
            k.stairs(4.6, 8, (2.4 - 0.85) / 8, 0.32, 0.85)
        for s in (-1, 1):
            k.box(0.5, 3.6, 2.4, s * 2.55, -1.9, 0.4)


ROOF_ROWS = [(0.0, WING_EAVES - 0.05), (0.02, WING_EAVES + 0.35), (0.10, WING_EAVES + 0.95), (0.24, WING_EAVES + 1.45), (0.46, WING_ROOF - 0.05), (1.0, WING_ROOF - 0.30)]


def strip(k, path, back, step=3.9):
    """Wing between two pavilions: arches below, glass gallery above, bent metal roof. path from left to right along the lake, back: the same number of points on the street side."""
    for i in range(len(path) - 1):
        a, b, c, d = path[i], path[i + 1], back[i + 1], back[i]
        with k.along(a, b) as L:
            n = max(1, round(L / step)); q = L / n
            with k.use("plain"):
                k.wall(L, STRING - WALK, [w for j in range(n) for w in (arched((j + 0.36) * q, WALK, 1.9, 2.9, "door", n=k.seg(6, 3)), rect((j + 0.86) * q, WALK, 0.75, 2.35, "door"))[:2 - k.lod]], z=WALK, depth=0.4, glass="door")
                k.box(L, 0.10, 0.5, L / 2, 0.0, WALK - 0.9)
            with k.use("trim"):
                k.sweep([(0, 0), (0.16, 0.06), (0.34, 0.20), (0.34, 0.36), (-0.25, 0.40)], [(0, 0), (L, 0)], z=STRING)
                for j in range(n + 1) if k.lod == 0 else ():
                    k.box(0.30, 0.14, STRING - WALK, min(max(j * q + 0.12 * q - 0.02, 0.15), L - 0.15), -0.05, WALK)
                for j in range(n) if k.lod == 0 else ():
                    k.surround(arched((j + 0.36) * q, WALK + 1.95, 1.9, 0.95, n=6), 0.16, 0.08, sill=False)
            with k.use("wing"), k.at(0, 0.25, 0):
                k.wall(L, WING_EAVES - WING_GLASS, z=WING_GLASS)
            with k.use("rail"):
                k.box(L, 0.36, 0.14, L / 2, 0.12, WING_EAVES - 0.16, bottom=True)
                for j in range(int(L / 1.25) + 1) if k.lod == 0 else ():
                    k.box(0.07, 0.10, WING_EAVES - WING_GLASS, min(j * 1.25, L - 0.04), 0.20, WING_GLASS)
        with k.along(c, d) as L:
            n = max(1, round(L / 4.2))
            with k.use("wall"):
                k.wall(L, WING_ROOF - 0.7 - FOOT, [arched((j + 0.5) * L / n + e, 3.0, 0.9, 2.5, n=k.seg(4, 2)) for j in range(n if k.lod < 2 else 0) for e in (-0.6, 0.6)], z=FOOT, depth=0.3, glass="glass")
            with k.use("trim"):
                k.box(L, 0.5, 0.45, L / 2, -0.05, WING_ROOF - 0.7, bottom=True)
    rows = ROOF_ROWS if k.lod < 2 else ROOF_ROWS[::5]
    A, B = np.array(path, float), np.array(back, float); u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))])
    with k.use("roof"):
        for (t0, z0), (t1, z1) in zip(rows[:-1], rows[1:]):
            for i in range(len(A) - 1):
                p = lambda i, t, z: [*(A[i] + (B[i] - A[i]) * t), z]; vv = lambda t: t * 8.5
                v = np.array([p(i, t0, z0), p(i + 1, t0, z0), p(i + 1, t1, z1), p(i, t1, z1)]); k.mesh(v, np.array([[0, 1, 2], [0, 2, 3]]), uv=np.array([[u[i], vv(t0)], [u[i + 1], vv(t0)], [u[i + 1], vv(t1)], [u[i], vv(t1)]]))


BACK = 2.4                                                         # street side of the pavilions between the wings


def octagon(k, s):
    """Pavilion between the wings: bay with five sides, small dome."""
    x = (45.1, 49.9, 53.0, 42.2) if s > 0 else (-49.7, -44.7, -41.5, -52.9); y = -6.6
    path = [(x[3], y), (x[0], -9.9), (x[1], -9.9), (x[2], y)]
    for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
        with k.along(a, b) as L:
            front(k, L, (L / 2,))
    for a, b in (((x[2], y), (x[2], BACK)), ((x[2], BACK), (x[3], BACK)), ((x[3], BACK), (x[3], y))):
        with k.along(a, b) as L:
            w = [arched(L / 2 + e, 3.0, 0.95, 2.9, n=k.seg(6, 2)) for e in (-2.9, -1.7, 1.7, 2.9)] if L > 9 and abs(a[1] - b[1]) < 0.1 and k.lod < 2 else []
            with k.use("wall"):
                k.wall(L, CORNICE - FOOT, w, z=FOOT, depth=0.35, glass="glass", frame="trim", bars=(1, 2))
    body = path + [(x[2], BACK), (x[3], BACK)]
    with k.use("trim"):
        S.cornice(k, body, 0.50, 0.62, CORNICE - 0.30, closed=True); k.sweep([(0.05, 0), (0.05, 0.75), (0.16, 0.80), (0.16, 0.94), (-0.28, 0.94), (-0.28, 0)], body, closed=True, z=CORNICE + 0.28)
    with k.use("roof"):
        k.flat(body, CORNICE + 0.35)
    with k.at((x[0] + x[1]) / 2, -4.6, 0):
        pavilion_dome(k, 2.10, CORNICE + 0.5)


LAKE = lambda x: -19.394 - 0.0044 * x                              # edge of the ice
HOOK = [(20.3, -6.6), (42.6, -7.0)], [(20.3, 2.1), (42.6, 1.5)]
END_R = [(53.0, -6.6), (59.2, -6.9), (63.5, -7.7), (68.4, -9.3), (72.9, -11.1)], [(53.0, 1.2), (58.5, 0.6), (64.5, -0.2), (71.1, -2.3), (76.2, -4.5)]
END_L = [(-72.9, -11.0), (-67.7, -8.8), (-63.6, -7.5), (-58.7, -6.3), (-52.9, -6.0)], [(-76.2, -4.3), (-69.7, -1.7), (-65.1, -0.3), (-60.6, 0.6), (-52.6, 1.8)]


def floor_outline():
    front_line = [(-73.5, LAKE(-73.5)), (73.5, LAKE(73.5))]
    return front_line + [(73.5, -11.4)] + END_R[0][::-1] + [(49.9, -9.9), (45.1, -9.9), (42.2, -7.0), (20.3, -6.6), (20.3, -9.7), (14.5, -9.7), (6.5, -10.7), (-5.6, -10.7), (-13.5, -9.7), (-19.8, -9.7), (-19.8, -6.5), (-41.5, -6.0), (-44.7, -9.5), (-49.7, -9.5)] + END_L[0][::-1] + [(-73.5, -11.3)]


def promenade(k):
    """Floor before the hall with steps down to the ice, retaining walls at both ends, benches of stone, lamps, railings."""
    poly = floor_outline(); edge = 1.45                            # the last strip is taken by the steps
    inner = [(-73.5, LAKE(-73.5) + edge), (73.5, LAKE(73.5) + edge)] + poly[2:]
    with k.use("walk"):
        k.flat(inner, WALK)
    n = 1; rise = (WALK - ICE - 0.05) / (n + 1); run = edge / n
    with k.use("edge"):
        for i in range(n + 1):
            y = lambda x, i=i: LAKE(x) + edge - i * run; z = WALK - i * rise; zz = z - rise if i < n else ICE - 0.6
            k.face([[-73.5, y(-73.5), zz], [73.5, y(73.5), zz], [73.5, y(73.5), z], [-73.5, y(-73.5), z]])
            if i < n:
                k.face([[-73.5, y(-73.5) - run, z - rise], [73.5, y(73.5) - run, z - rise], [73.5, y(73.5), z - rise], [-73.5, y(-73.5), z - rise]])
        for s in (-1, 1):                                          # end walls against the higher park
            k.box(0.5, 9.4, 3.4, s * 73.75, -15.2, ICE - 0.6); k.box(0.7, 9.6, 0.14, s * 73.75, -15.2, ICE + 2.8, bottom=True)
        for x in np.arange(-66, 67, 12.0):
            k.box(2.2, 0.6, 0.46, x, -17.0, WALK)
    with k.use("rail"):
        for x in np.arange(-60, 61, 24.0):
            for s in (-1, 1):
                k.tube([(x + s * 1.4, LAKE(x) + 0.1, ICE), (x + s * 1.4, LAKE(x) + 0.1, ICE + 1.05), (x + s * 1.4, LAKE(x) + edge + 0.2, WALK + 0.95), (x + s * 1.4, LAKE(x) + edge + 0.2, WALK)], 0.025, 5)
        for x in np.arange(-66, 67, 11.0) if k.lod < 2 else ():
            with k.at(x + 4.0, -16.6, WALK):
                k.lathe([(0.14, 0), (0.12, 0.5), (0.06, 0.6), (0.045, 3.6)], 8); k.box(0.22, 0.22, 0.5, z=3.6, bottom=True)
            if k.lod == 0:
                k.lamp(x + 4.0, -16.6, WALK + 3.8, 18)


def build(k):
    materials(k)
    tower(k); middle(k)
    strip(k, *HOOK); strip(k, [(-41.5, -6.0), (-19.8, -6.5)], [(-41.5, 1.9), (-19.8, 1.3)]); strip(k, *END_R); strip(k, *END_L)
    for s in (-1, 1):
        octagon(k, s)
    for path, back in (END_R, END_L):                              # end walls
        a, b = (path[-1], back[-1]) if path is END_R[0] else (back[0], path[0])
        with k.along(a, b) as L, k.use("wall"):
            top = [(t * L if path is END_R[0] else (1 - t) * L, z) for t, z in ROOF_ROWS]
            k.wall(L, 1.0, outline=[(0, WALK), (L, WALK)] + sorted(top, reverse=True), z=WALK)
            k.box(0.3, 0.3, WING_EAVES - STRING, 0.15 if path is END_R[0] else L - 0.15, 0.16, STRING)   # closes the end of the glazed gallery
    promenade(k)
    for x, p in ((-58, 40), (-30, 45), (-14, 60), (0.4, 170), (14, 60), (30, 45), (58, 40)):
        k.flood(x, -18.2, WALK + 0.3, p, (0, 1))


if __name__ == "__main__":
    S.export("ice_rink", lit_windows(build, (0, 1, 2)), e=E, n=N, front=FRONT, ground=GROUND, replaces=["w25228492", "ms49f4737b-2b10-4547-b4c7-01e6ad0150c5"], info={"name": "Városligeti Műjégpálya", "year": 1895}, cut=[floor_outline()])
