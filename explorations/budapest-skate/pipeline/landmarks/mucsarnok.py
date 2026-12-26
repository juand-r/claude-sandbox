"""Mucsarnok (Hall of Art), 1895-1896; architects Albert Schickedanz and Fulop Herzog.

Plan: OpenStreetMap w25216715 (51.8 x 110.1 m): portico, cross wing of the front, long hall, apse with a small portico behind.
Heights: from a camera fitted to photograph 03: floor of the portico 1.1 m, top of the columns 12.15 m, cornice 14.6 m, tip of the gable 19.2 m, columns 3.98 m apart and 4.77 m in the middle,
eaves of the wings 11.8 m, windows 2.1 to 4.6 m, ceramic band at 7 m.  Back portico and apse from photograph 07, roof from photograph 08 (ridge about as high as the gable).
Guessed: figures of the mosaics (King Saint Stephen in the middle is certain), number of windows on the long sides, inside of the porch above the door.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
import shared_g9 as S  # noqa: E402
import shared_hidden  # noqa: E402

E, N, FRONT = 2914.20, 1780.24, 314.7
X0 = 0.5                                                           # axis of the portico
FLOOR, CAPS, CORNICE, TIP, EAVES = 1.1, 12.15, 14.6, 19.2, 11.8
FRONT_Y, WALL_Y = -55.0, -44.6
COLUMNS = [-10.345, -6.365, -2.385, 2.385, 6.365, 10.345]


def materials(k):
    k.material("brick", "#a67556", rough=0.9, pattern="brick", size=(0.28, 0.08), line=0.012, vary=0.14, color2="#c2a58a")
    k.material("cream", "#d9c598", rough=0.85, vary=0.09)
    k.material("shaft", "#d6c6a6", rough=0.55, pattern="bands", size=(1.0, 1.35), line=0.010, vary=0.10, color2="#c6b797")
    k.material("plinth", "#c3b698", rough=0.92, pattern="ashlar", size=(1.4, 0.5), line=0.014, vary=0.12, color2="#968a70")
    k.material("gold", "#c99a3e", rough=0.34, metal=1.0, vary=0.06)
    k.material("ceramic", "#d9c594", rough=0.45, pattern="diamond", size=(0.62, 0.40), line=0.02, color2="#a3a48f", color3="#bd8a5c", vary=0.10)
    k.material("blue", "#93a09b", rough=0.45, pattern="scales", size=(0.55, 0.42), color2="#d3c298", color3="#6d8287", vary=0.10)
    k.material("mosaic", "#cdb673", rough=0.4, metal=0.15, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.14, color2="#a68c4c")
    k.material("m_red", "#8b4a39", rough=0.6, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.22, color2="#5f2f25")
    k.material("m_blue", "#4d5f68", rough=0.6, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.22, color2="#2e3b43")
    k.material("m_green", "#66705a", rough=0.6, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.22, color2="#414938")
    k.material("m_skin", "#a9835f", rough=0.6, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.22, color2="#775a3f")
    k.material("m_white", "#c2b495", rough=0.6, pattern="paving", size=(0.09, 0.09), line=0.012, vary=0.22, color2="#94876a")
    k.material("roof", "#6b757b", rough=0.5, metal=0.4, pattern="seams", size=(0.6, 3.0), color2="#535c62")
    k.material("skylight", "#8a9aa2", rough=0.15, kind="glass", pattern="panes", size=(0.8, 2.4), color2="#5b6469", line=0.07)
    k.material("glass", "#23292d", rough=0.1, kind="window", pattern="panes", size=(0.6, 0.85), color2="#e4dac0", line=0.07, lit=0.3)
    k.material("door", "#3e2c20", rough=0.6, pattern="planks", size=(0.35, 2.2), color2="#241810")
    k.material("ceiling", "#6d3a2a", rough=0.8, pattern="paving", size=(1.6, 1.6), line=0.14, color2="#a5824a", vary=0.05)
    k.material("iron", "#2a2f31", rough=0.5, metal=0.4)


def shape(k, mat, pts):
    """Flat patch of colour in the plane y = 0, looking towards -y."""
    with k.use(mat):
        k.face([[x, 0, z] for x, z in pts])


def person(k, x, z, h, robe, seated=False, lean=0.0):
    """Figure of a mosaic: robe, a cloak in another colour over one shoulder, arm, head."""
    w = h * (0.30 if seated else 0.20); s = 1 if lean >= 0 else -1; cloak = {"m_red": "m_white", "m_white": "m_blue", "m_blue": "m_skin", "m_green": "m_red"}[robe]
    shape(k, robe, [(x - w, z), (x + w, z), (x + w * 0.75 + lean, z + 0.55 * h), (x + 0.45 * w + lean, z + 0.82 * h), (x - 0.45 * w + lean, z + 0.82 * h), (x - w * 0.8 + lean, z + 0.5 * h)])
    with k.at(0, -0.01, 0):
        shape(k, cloak, [(x + s * a * w + lean * b, z + b * h) for a, b in ((-0.95, 0.02), (-0.1, 0.30), (0.35, 0.62), (0.40, 0.82), (-0.45, 0.82), (-0.85, 0.50))][::s])
    with k.at(0, -0.02, 0):
        shape(k, "m_skin", [(x + s * a * w + lean * 0.6, z + b * h) for a, b in ((0.30, 0.62), (1.25, 0.56), (1.30, 0.62), (0.40, 0.72))][::s])
        shape(k, "m_skin", [(x + lean + 0.075 * h * math.cos(t), z + 0.90 * h + 0.09 * h * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]])


def mosaic(k, half, rise):
    """Gable: Saint Stephen on his throne, artists and saints to both sides, on gold ground."""
    if k.lod == 2:
        return
    q = np.random.default_rng(8); robes = ["m_blue", "m_red", "m_green", "m_white", "m_blue", "m_green", "m_red"]
    with k.nocollide():
        for s in (-1, 1):
            for row, count in ((0, 11), (1, 12)):                  # two rows of standing and kneeling figures
                for i, x in enumerate(np.linspace(0.15, 0.80 + 0.05 * row, count)):
                    h = max(0.6, min(2.6 - 0.75 * row, rise * (1 - x) * (0.86 - 0.24 * row))) * q.uniform(0.86, 1.0)
                    with k.at(0, -0.02 - 0.10 * row - 0.03 * (i % 3), 0):
                        person(k, s * (x + 0.02 * row) * half, 0.10, h, robes[q.integers(7)], seated=row == 1, lean=-s * q.uniform(-0.05, 0.16))
        with k.at(0, -0.21, 0):
            shape(k, "m_skin", [(-0.85, 0.1), (0.85, 0.1), (0.85, 1.9), (0.78, 2.5), (0.70, 2.0), (-0.70, 2.0), (-0.78, 2.5), (-0.85, 1.9)])
        with k.at(0, -0.22, 0):
            person(k, 0, 0.35, 2.9, "m_white")
        with k.at(0, -0.25, 0):
            shape(k, "m_red", [(-0.72, 0.9), (-0.22, 1.7), (0.22, 1.7), (0.72, 0.9), (0.55, 2.35), (0.22, 2.66), (-0.22, 2.66), (-0.55, 2.35)]); shape(k, "gold", [(0.42 * math.cos(t), 2.98 + 0.42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]])
        with k.at(0, -0.27, 0):
            shape(k, "m_skin", [(0.2 * math.cos(t), 2.93 + 0.25 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]); shape(k, "gold", [(-0.22, 3.08), (0.22, 3.08), (0.27, 3.32), (0.1, 3.2), (0, 3.38), (-0.1, 3.2), (-0.27, 3.32)])


def portico(k):
    half = 10.9; y = -53.9; out = 0.80
    with k.use("plinth"):
        k.sweep([(0.35, -1.5), (0.35, 0.25), (0.1, 0.4), (0.1, FLOOR - 0.2), (0.25, FLOOR - 0.12), (0.25, FLOOR)], [(-half - 0.35, WALL_Y), (-half - 0.35, FRONT_Y + 0.25), (half + 0.35, FRONT_Y + 0.25), (half + 0.35, WALL_Y)])
        k.flat([(-half - 0.6, FRONT_Y), (half + 0.6, FRONT_Y), (half + 0.6, WALL_Y), (-half - 0.6, WALL_Y)], FLOOR)
        with k.at(0, FRONT_Y - 7 * 0.38, 0):                       # from the pavement, 0.12 m above the terrain
            k.stairs(2 * half - 1.2, 7, (FLOOR - 0.12) / 7, 0.38, 0.12); k.box(2 * half - 1.2, 2.6, 0.6, 0, 1.3, -0.48)
        for s in (-1, 1):                                          # low blocks beside the steps
            k.box(1.75, 3.6, FLOOR + 1.0, s * (half - 0.1 + 0.4), FRONT_Y - 1.6, -1.0); k.box(1.95, 3.8, 0.16, s * (half + 0.3), FRONT_Y - 1.6, FLOOR, bottom=True)
    for x in COLUMNS:
        with k.use("shaft"):
            S.column(k, CAPS - FLOOR, 0.64, x, y, FLOOR, cap=1.5, fine=0.5, cap_mat="gold")
    with k.use("cream"):
        path = [(-half, WALL_Y + 8), (-half, y - 0.55), (half, y - 0.55), (half, WALL_Y + 8)]          # runs on over the roof of the wings to the end of the gable roof
        S.entablature(k, path, CAPS, CORNICE - CAPS, out, teeth=0.52, frieze="ceramic")
        k.flat([(-half, y - 0.55), (half, y - 0.55), (half, y + 0.55), (-half, y + 0.55)], CAPS, up=False)
        for s in k.mirrored("x"):
            k.face([[-half, WALL_Y, FLOOR - 0.5], [-half, WALL_Y - 0.5, FLOOR - 0.5], [-half, WALL_Y - 0.5, CAPS + 0.1], [-half, WALL_Y, CAPS + 0.1]])
            k.flat([(-half, y + 0.5), (-half + 1.1, y + 0.5), (-half + 1.1, WALL_Y), (-half, WALL_Y)], CAPS, up=False); k.face([[-half + 1.1, y + 0.55, CAPS], [-half + 1.1, WALL_Y, CAPS], [-half + 1.1, WALL_Y, CAPS + 0.6], [-half + 1.1, y + 0.55, CAPS + 0.6]])
        k.face([[half, y + 0.55, CAPS], [-half, y + 0.55, CAPS], [-half, y + 0.55, CAPS + 0.6], [half, y + 0.55, CAPS + 0.6]])
        S.gable(k, half + out, y - 0.55 - out, CORNICE, TIP - CORNICE, 0.42, 0.95, WALL_Y + 8, "roof", "mosaic")
        for s in (-1, 1):                                          # shells on the corners
            with k.at(s * (half + 0.2), y - 1.0, CORNICE + 0.1):
                k.box(1.1, 0.5, 0.35); k.plate([(-0.18, 0.35), (0.18, 0.35)] + [(0.62 * math.cos(t), 0.75 + 0.62 * math.sin(t)) for t in np.linspace(-0.35, math.pi + 0.35, 9)], 0.22, -0.11)
    with k.at(0, y - 0.55 + 0.13, CORNICE):
        mosaic(k, half - 2.0, TIP - CORNICE - 0.9)
    with k.use("m_white"), k.at(0, y - 0.55 - 0.03 * (CORNICE - CAPS) - 0.03, 0):
        z0 = CAPS + 0.36 * (CORNICE - CAPS); k.wall(13.2, 0.62, x=-6.6, z=z0)
        with k.use("gold"), k.at(0, -0.02, 0):
            S.letters(k, "A MAGYAR KÉPZŐMŰVÉSZETNEK MDCCCXCVI", 0.32, 12.4, z=z0 + 0.13, w=0.21)
    with k.use("ceiling"):
        k.flat([(-half, y - 0.4), (half, y - 0.4), (half, WALL_Y), (-half, WALL_Y)], CAPS + 0.6, up=False)
    # back wall of the porch: brick fields in ceramic frames, painted frieze, door with a fanlight
    with k.at(0, WALL_Y - 0.5, 0):
        door = arched(0, FLOOR, 2.3, 5.6, "door")
        with k.use("cream"):
            k.wall(2 * half, CAPS + 0.6 - FLOOR, [door], x=-half, z=FLOOR, depth=0.6)
            k.surround(door, 0.5, 0.16, sill=False); k.box(4.0, 0.45, 0.35, 0, -0.2, 8.0, bottom=True)
            for x in (-half + 0.55, -2.75, 2.75, half - 0.55):
                with k.at(x, 0, FLOOR):
                    k.pilaster(0.95 if abs(x) > 5 else 0.6, 0.22, 7.2)
        for s in (-1, 1):
            with k.at(0, -0.03, 0):
                with k.use("ceramic"):
                    k.wall(5.9, 7.1, x=s * 6.6 - 2.95, z=FLOOR + 0.25)
                with k.at(0, -0.03, 0), k.use("brick"):
                    k.wall(5.0, 6.2, x=s * 6.6 - 2.5, z=FLOOR + 0.5)
        with k.use("glass"), k.at(0, -0.02, 0):
            k.face([[-1.15, 0.5, 5.55], [1.15, 0.5, 5.55]] + [[1.15 * math.cos(t), 0.5, 5.55 + 1.15 * math.sin(t)] for t in np.linspace(0, math.pi, 9)[1:-1]])
        with k.use("gold"), k.at(0, -0.22, 0):
            S.letters(k, "MŰCSARNOK", 0.36, 2.9, z=7.35, w=0.20)
        with k.use("m_blue"), k.at(0, -0.04, 0):                   # frescoes: light figures on dark ground
            k.wall(2 * half - 1.0, 2.3, x=-half + 0.5, z=8.9)
        for x in (-10.35, -5.6, -2.5, 2.5, 5.6, 10.35):
            with k.use("ceramic"):
                k.box(0.22, 0.30, 2.3, x, -0.05, 8.9)
        if k.lod < 2:
            q = np.random.default_rng(3); robes = ["m_white", "m_white", "m_red", "m_green"]
            with k.nocollide():
                for i in range(34):
                    with k.at(0, -0.06 - 0.03 * (i % 3), 0):
                        person(k, -half + 0.9 + i * 0.61, 9.0, q.uniform(1.2, 2.0), robes[q.integers(4)], seated=q.random() < 0.3, lean=q.uniform(-0.2, 0.2))


def bands(k, L, n=0, rich=True, back=False):
    """Wall of the front wing, its frame at the start: stone foot, brick with framed windows, ceramic band, upper floor with small windows, blue frieze, cornice."""
    step = L / max(n, 1)
    low = [rect((i + 0.5) * step, 2.1, 1.45, 2.5) for i in range(n)]
    up = [rect((i + 0.5) * step + d, 7.95, 0.95, 1.6) for i in range(n) for d in ((-step * 0.28, step * 0.28) if rich else (0,))]
    with k.use("plinth"):
        k.box(L, 0.24, 2.5, L / 2, 0.0, -1.5)
    with k.use("brick"):
        k.wall(L, 6.0, low, z=0.95, depth=0.35, glass="glass", frame="cream" if rich else None, bars=(1, 2))
    with k.use("cream"):
        k.wall(L, 2.55, up, z=7.55, depth=0.3, glass="glass"); k.wall(L, 0.75, z=11.0)
        for w in low:
            k.surround(w, 0.34, 0.14); x = (w[0].bounds[0] + w[0].bounds[2]) / 2; k.box(2.6, 0.45, 0.28, x, -0.18, 5.0, bottom=True)
        k.box(L, 0.30, 0.14, L / 2, -0.05, 6.90, bottom=True); k.box(L, 0.34, 0.14, L / 2, -0.05, 7.48, bottom=True); k.box(L, 0.22, 0.12, L / 2, -0.03, 10.02, bottom=True)
        if rich and k.lod == 0:                                    # ornamental fields between the upper windows
            for i in range(n):
                k.box(step * 0.36, 0.12, 1.55, (i + 0.5) * step, -0.03, 7.95)
                with k.use("ceramic"):
                    k.box(step * 0.30, 0.10, 1.3, (i + 0.5) * step, -0.06, 8.08)
                for d in (-0.5, -0.215, 0.215, 0.5):
                    k.box(0.22, 0.16, 2.3, (i + 0.5 + d) * step if abs(d) < 0.5 else min(max((i + 0.5 + d) * step, 0.15), L - 0.15), -0.05, 7.66)
    with k.use("ceramic"):
        k.wall(L, 0.52, z=6.98)
    with k.use("blue"):
        k.wall(L, 0.90, z=10.10)


def wing(k):
    """Cross wing of the front; right half, the left one is mirrored."""
    poly = [(10.2, WALL_Y), (25.6, WALL_Y), (25.6, -31.5), (20.6, -31.5)]
    for a, b, n, rich in ((poly[0], poly[1], 3, True), (poly[1], poly[2], 2, True), (poly[2], poly[3], 0, False)):
        with k.along(a, b) as L:
            bands(k, L, n, rich)
    with k.use("cream"):
        S.cornice(k, poly, 0.65, 0.75, EAVES - 0.75, teeth=0.62)
    with k.use("roof"):
        k.flat([(0, WALL_Y), (25.6, WALL_Y), (25.6, -31.5), (0, -31.5)], EAVES - 0.02)
        k.face([[11.0, WALL_Y - 0.6, EAVES], [26.2, WALL_Y - 0.6, EAVES], [24.0, -40, EAVES + 1.0], [0, -40, EAVES + 1.0]]); k.face([[26.2, WALL_Y - 0.6, EAVES], [26.2, -31, EAVES], [24.0, -36, EAVES + 1.0], [24.0, -40, EAVES + 1.0]]); k.face([[0, -40, EAVES + 1.0], [24.0, -40, EAVES + 1.0], [24.0, -36, EAVES + 1.0], [0, -36, EAVES + 1.0]])
        k.face([[26.2, -31, EAVES], [0, -31, EAVES], [0, -36, EAVES + 1.0], [24.0, -36, EAVES + 1.0]])


def hall(k):
    """Long hall: brick walls with blind fields, side risalits, raised glass roof, apse, back portico."""
    right = [(20.6, -31.5), (20.9, 11.7), (25.0, 11.7), (25.0, 27.0), (21.8, 27.0)]
    for s in k.mirrored("x"):
        for i, (a, b) in enumerate(zip(right[:-1], right[1:])):
            with k.along(a, b) as L:
                bands(k, L, {0: 9, 2: 3}.get(i, 0), rich=i == 2)
        with k.use("cream"):
            S.cornice(k, right, 0.55, 0.75, EAVES - 0.75)
    apse = S.arc(0.4, 27.0, 21.4, 0, 180, k.seg(18, 6))
    for a, b in zip(apse[:-1], apse[1:]):
        with k.along(a, b) as L:
            w = [arched(L / 2, 2.4, 1.7, 4.0, n=6)]
            with k.use("plinth"):
                k.box(L + 0.04, 0.2, 2.9, L / 2, 0, -1.2)
            with k.use("brick"):
                k.wall(L, 6.0, w if L < 5 else (), z=0.95, depth=0.35, glass="glass")
            with k.use("cream"):
                k.wall(L, 1.7, z=6.95)
                if L < 5:
                    k.box(L, 0.24, 0.2, L / 2, -0.03, 6.9)
            with k.use("blue"):
                k.wall(L, 0.9, z=8.6)
    with k.use("cream"):
        S.cornice(k, apse, 0.55, 0.8, 9.4)
    with k.use("roof"):
        k.lathe([(21.9, 10.2), (10.0, 13.0), (0, 14.2)], 24, 0.4, 27.0, 0, a0=0, a1=180)
        a, b, y0, y1, z1 = 21.4, 9.6, -36.0, 27.0, EAVES + 1.5
        for s in k.mirrored("x"):
            k.flat([(0, -36)] + [(x, max(y, -36.0)) for x, y in right] + [(0, 27.0)], EAVES - 0.02)
            k.face([[a, y0, EAVES], [a, y1, EAVES], [b, y1, z1], [b, y0, z1]]); k.hip_roof([(12, 11.2), (25.5, 11.2), (25.5, 27.4), (12, 27.4)], 1.0, EAVES, over=0.0)
        k.face([[a, y1, 9.0], [-a, y1, 9.0], [-a, y1, EAVES], [-b, y1, z1], [b, y1, z1], [a, y1, EAVES]])
    lantern = [(-9.6, -36.0), (9.6, -36.0), (9.6, 26.5), (-9.6, 26.5)]
    for L in k.sides(lantern, EAVES + 1.3):
        with k.use("skylight"):
            k.wall(L, 1.9)
    with k.use("roof"):
        k.sweep([(0, 3.15), (0.5, 3.2), (0.5, 3.4), (0, 3.45)], lantern, closed=True, z=EAVES)
    with k.use("skylight"):
        k.hip_roof(lantern, 3.6, EAVES + 3.4, over=0.35)
    # back portico: podium, four columns, gable, arched windows behind
    with k.at(2.0, 0, 0):
        half, y0, y1, fl, top, cor, tip = 7.2, 54.2, 46.4, 1.9, 9.6, 11.2, 14.2
        with k.use("plinth"):
            k.prism([(-half - 0.3, y1 - 2), (half + 0.3, y1 - 2), (half + 0.3, y0 + 0.4), (-half - 0.3, y0 + 0.4)], -1.0, fl)
        with k.at(0, y0, 0, yaw=180):
            for x in (-6.5, -2.4, 2.4, 6.5):
                with k.use("shaft"):
                    S.column(k, top - fl, 0.5, x, 0.55, fl, cap=1.15, cap_mat="gold")
            with k.use("cream"):
                S.entablature(k, [(-half, 9), (-half, 0.05), (half, 0.05), (half, 9)], top, cor - top, 0.6, teeth=0, frieze="blue"); S.gable(k, half + 0.6, -0.55, cor, tip - cor, 0.32, 0.6, 9, "roof", "ceramic")
                k.flat([(-half, 0.05), (half, 0.05), (half, 8), (-half, 8)], top + 0.02, up=False)
            w = [arched(-4.4, fl + 0.4, 2.0, 4.6, n=8), arched(0, fl, 2.4, 5.4, "door", n=8), arched(4.4, fl + 0.4, 2.0, 4.6, n=8)]
            with k.at(0, 6.8, 0):
                with k.use("brick"):
                    k.wall(2 * half, top - fl + 0.1, w, x=-half, z=fl, depth=0.4, glass="glass")
                with k.use("cream"):
                    for o in w:
                        k.surround(o, 0.35, 0.14)
            for s in (-1, 1):
                with k.use("cream"):
                    k.box(1.3, 1.3, top - fl, s * (half - 0.65), 6.6, fl)


def build(k):
    materials(k)
    with k.at(X0, 0, 0):
        portico(k)
        for x in (-9, 0, 9):
            k.flood(x, -72, 1.0, 200, (0, 1))
        for x in (-8.3, -4.4, 0, 4.4, 8.3):
            k.lamp(x, -49.5, 4.5, 7)
    for s in k.mirrored("x"):
        wing(k)
        k.flood(18, -52, 0.6, 40, (0, 1))
    hall(k)


if __name__ == "__main__":
    S.export("mucsarnok", shared_hidden.seen_only(build), e=E, n=N, front=FRONT, refine=(3.5, 26.0, 0.22, 2), replaces=["w25216715"], info={"name": "Műcsarnok", "year": 1896})
