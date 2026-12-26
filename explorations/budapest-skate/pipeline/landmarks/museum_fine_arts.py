"""Museum of Fine Arts (Szepmuveszeti Muzeum), 1900-1906; architects Albert Schickedanz and Fulop Herzog.

Plan: OpenStreetMap w25216718 (129.2 x 112.4 m).  The front lies 1.8 m to the left of the middle of the back block; the plan is made symmetrical to the axis of the portico.
Heights: from a camera fitted to photograph 01 (columns 4.04 m apart from the width of the portico in the plan): floor of the portico 3.55 m, top of its columns 18.1 m, cornice 21.6 m,
tip of the gable 25.6 m, columns of the links 3.55 to 10.05 m, their cornice 11.7 m, railing of the main block 19.8 m.  Side pavilions from photographs 02 and 12: six columns, 13.4 m, gable 18.6 m.
Guessed: roofs behind the railings, back front, window axes of the back block (photograph 10 shows only its corner), the central block behind the portico.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402
import shared_hidden  # noqa: E402

E, N, FRONT = 2734.20, 2032.05, 142.5
site = Site(E, N, FRONT)
X0 = -1.8                                                          # axis of the portico
FLOOR, CAPS, CORNICE, TIP = 3.55, 18.12, 21.6, 25.6                # portico
PITCH, R = 4.04, 0.80
FRONT_Y = -56.1                                                    # edge of the portico's floor
LINK_Y, MAIN_Y = -42.0, -28.0                                      # front of the links, front of the main block above them
RAIL = 19.83                                                       # top of the railing on the main block


def materials(k):
    k.material("stone", "#cbc4b1", rough=0.9, pattern="ashlar", size=(1.35, 0.55), line=0.010, vary=0.10, color2="#a29b89")
    k.material("plinth", "#bdb6a4", rough=0.92, pattern="ashlar", size=(1.6, 0.58), line=0.016, vary=0.13, color2="#8f8877")
    k.material("trim", "#d3cdbc", rough=0.88, vary=0.09)
    k.material("inside", "#b3a994", rough=0.92, pattern="ashlar", size=(1.5, 0.75), line=0.008, vary=0.05, color2="#998f7b")
    k.material("frieze", "#c6bfab", rough=0.9, pattern="scales", size=(0.8, 0.5), color2="#a8a08c", color3="#bab39f", vary=0.08)
    k.material("marble", "#e2dfd6", rough=0.75, vary=0.08)
    k.material("tympanum", "#9d9789", rough=0.95, vary=0.08)
    k.material("gold", "#c79d45", rough=0.4, metal=1.0, vary=0.03)
    k.material("roof", "#76838d", rough=0.45, metal=0.4, pattern="seams", size=(0.62, 4.0), color2="#5c6770")
    k.material("skylight", "#8fa0aa", rough=0.15, metal=0.0, pattern="panes", size=(0.7, 2.2), color2="#6c757a", line=0.06, kind="glass")
    k.material("glass", "#262c30", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.9), color2="#4b3f33", line=0.07, lit=0.25)
    k.material("door", "#4a3021", rough=0.6, pattern="planks", size=(0.32, 2.4), color2="#2e1d13")
    k.material("iron", "#23282a", rough=0.5, metal=0.4)
    k.material("rustic", "#c0b9a6", rough=0.95, pattern="rustic", size=(1.4, 0.62), line=0.05, vary=0.12, color2="#8d8675")
    k.material("steps", "#cdc8bb", rough=0.9, pattern="ashlar", size=(1.9, 0.5), line=0.008, vary=0.12, color2="#a39d8f")
    k.material("flag", "#b83c36", rough=0.9); k.material("flagwhite", "#dcdad2", rough=0.9); k.material("flaggreen", "#3f7350", rough=0.9)


def podium(k, path, z, closed=False):
    """Plinth of the whole front: foot, wall, top moulding."""
    k.sweep([(0.45, -1.6), (0.45, 0.55), (0.30, 0.75), (0.12, 0.95), (0, 1.0), (0, z - 0.45), (0.10, z - 0.38), (0.22, z - 0.12), (0.22, z)] if k.lod == 0 else [(0.45, -1.6), (0.45, 0.6), (0, 1.0), (0, z - 0.4), (0.22, z)], path, closed)


def portico(k):
    """Eight fluted columns, second row behind the outer ones, recessed door, gable with a battle of centaurs."""
    a = 3.5 * PITCH; y = FRONT_Y + 1.1; half = a + 0.74
    with k.use("plinth"):
        podium(k, [(-half - 0.25, LINK_Y + 0.5), (-half - 0.25, FRONT_Y + 0.22), (half + 0.25, FRONT_Y + 0.22), (half + 0.25, LINK_Y + 0.5)], FLOOR)
    with k.use("steps"):
        k.flat([(-half - 0.47, FRONT_Y), (half + 0.47, FRONT_Y), (half + 0.47, LINK_Y), (-half - 0.47, LINK_Y)], FLOOR)
        with k.at(0, FRONT_Y - 22 * 0.40, 0):
            k.stairs(26.8, 22, FLOOR / 22, 0.40)
    with k.use("trim"):
        for i in range(8):
            S.column(k, CAPS - FLOOR, R, (i - 3.5) * PITCH, y, FLOOR, cap=1.86, flutes=20, fine=0.5, form=S.FLAT)
        for i in (0, 1, 6, 7):
            S.column(k, CAPS - FLOOR, R, (i - 3.5) * PITCH, y + PITCH, FLOOR, cap=1.86, flutes=20, leaves=6, fine=None, form=S.ZIGZAG)
    for s in k.mirrored("x"):                                      # side walls and the niches beside the door
        with k.use("stone"):
            with k.along((-half, MAIN_Y), (-half, y + 2 * PITCH - 0.8)) as L:
                k.wall(L, CAPS - FLOOR, z=FLOOR)
            with k.at(0, y + 2 * PITCH - 0.8, FLOOR):
                k.box(1.5, 0.3, CAPS - FLOOR, -half + 0.75, 0.15)
        with k.use("inside"):
            with k.at(0, y + 2 * PITCH - 0.5, FLOOR):
                k.wall(half - 2 * PITCH - 0.6, CAPS - FLOOR + 0.7, x=-half + 1.0)
            k.face([[-2 * PITCH + 0.4, y + 2 * PITCH - 0.5, FLOOR], [-2 * PITCH + 0.4, y + 2 * PITCH + 3.2, FLOOR], [-2 * PITCH + 0.4, y + 2 * PITCH + 3.2, CAPS + 0.7], [-2 * PITCH + 0.4, y + 2 * PITCH - 0.5, CAPS + 0.7]])
        with k.use("trim"):
            for x in (-3.5 * PITCH + 0.2, -2.5 * PITCH, -2 * PITCH - 0.35):
                with k.at(x, y + 2 * PITCH - 0.5, FLOOR):
                    k.pilaster(1.3, 0.25, CAPS - FLOOR, cap=False)
                    k.box(1.7, 0.55, 1.7, 0, -0.1, CAPS - FLOOR - 1.7, bottom=True); k.box(1.6, 0.45, 0.6, 0, -0.1, 0)
    with k.use("inside"), k.at(0, y + 2 * PITCH + 3.2, FLOOR):
        k.wall(4 * PITCH - 0.8, CAPS - FLOOR + 0.7, [rect(0, 0, 2.7, 7.0, "door")], depth=0.5, x=-2 * PITCH + 0.4, door="door")
        with k.use("trim"):
            k.surround(rect(0, 0, 2.7, 7.0), 0.45, 0.25, sill=False); k.box(4.4, 0.7, 0.45, 0, -0.3, 7.5, bottom=True)
        with k.use("inside"):
            for x in (-5.0, 5.0):
                k.surround(rect(x, 1.2, 3.0, 6.5), 0.3, 0.12)
    with k.use("inside"):
        k.flat([(-half, FRONT_Y + 0.4), (half, FRONT_Y + 0.4), (half, LINK_Y), (-half, LINK_Y)], CAPS + 0.7, up=False)
    ent = CORNICE - CAPS; out = 1.10; path = [(-half, -30), (-half, y - 0.74), (half, y - 0.74), (half, -30)]
    with k.use("trim"):
        S.entablature(k, path, CAPS, ent, out, teeth=0.50)
        for u in (0, 1):                                           # underside and inner side of the beam over the columns
            z = CAPS; w = 1.48
            k.face([[-half, y - 0.74 + w, z], [half, y - 0.74 + w, z], [half, y - 0.74, z], [-half, y - 0.74, z]]) if u == 0 else k.face([[half, y - 0.74 + w, z], [-half, y - 0.74 + w, z], [-half, y - 0.74 + w, z + 0.7], [half, y - 0.74 + w, z + 0.7]])
        for s in k.mirrored("x"):
            k.face([[-half, y + 2 * PITCH, CAPS], [-half + 1.48, y + 2 * PITCH, CAPS], [-half + 1.48, y, CAPS], [-half, y, CAPS]]); k.face([[-half + 1.48, y, CAPS], [-half + 1.48, y + 2 * PITCH, CAPS], [-half + 1.48, y + 2 * PITCH, CAPS + 0.7], [-half + 1.48, y, CAPS + 0.7]])
        if k.lod == 0:
            for i in range(1, 7):                                  # beams of the ceiling
                k.beam(((i - 3.5) * PITCH, y + 0.7, CAPS + 0.42), ((i - 3.5) * PITCH, y + 2 * PITCH + 3, CAPS + 0.42), 0.8, 0.55)
        S.gable(k, half + out, y - 0.74 - out, CORNICE, TIP - CORNICE, 0.55, 1.25, -30, "roof", "tympanum")
    with k.use("gold"), k.at(0, y - 0.74 - 0.03 * ent - 0.03, 0):
        S.letters(k, "SZÉPMŰVÉSZETI MÚZEUM", 0.70, 13.9, z=CAPS + 0.37 * ent, w=0.19)
    with k.use("marble"), k.at(0, y - 0.74 - 0.10, CORNICE + 0.22, scale=(1.08, 1, 1.09)):
        f = S.Fig(); battle(f, half + out - 2.6, TIP - CORNICE - 1.05); f.draw(k, 3800, res=0.045)
    for s in k.mirrored("x"):                                      # blocks beside the stairs
        with k.use("plinth"):
            k.prism([(13.4, FRONT_Y - 8.6), (15.6, FRONT_Y - 8.6), (15.6, FRONT_Y + 0.3), (13.4, FRONT_Y + 0.3)], -1.2, FLOOR - 0.3, top=False)
            box = [(13.3, FRONT_Y - 10.4), (15.75, FRONT_Y - 10.4), (15.75, FRONT_Y - 8.0), (13.3, FRONT_Y - 8.0)]
            k.sweep([(0.28, -1.2), (0.28, 0.40), (0.12, 0.55), (0, 0.7), (0, FLOOR - 0.42)], box, closed=True)
        with k.use("trim"):
            k.sweep([(0, FLOOR - 0.45), (0.12, FLOOR - 0.36), (0.22, FLOOR - 0.12), (0.22, FLOOR + 0.05)], box, closed=True); k.flat([(13.08, FRONT_Y - 10.62), (15.97, FRONT_Y - 10.62), (15.97, FRONT_Y - 7.78), (13.08, FRONT_Y - 7.78)], FLOOR + 0.05)
            k.box(2.5, 8.6, 0.33, 14.5, FRONT_Y - 3.9, FLOOR - 0.3)
    with k.use("iron"):
        for x0, x1 in ((-13.0, -3.1), (-1.3, 9.6), (12.0, 13.0)):
            k.fence([(x0, FRONT_Y - 9.9), (x1, FRONT_Y - 9.9)], 1.5, float(site.ground(X0, FRONT_Y - 10)), step=0.24, post=1.9)
        k.tube([(0, y - 1.2, TIP), (0, y - 1.2, TIP + 3.2)], 0.05, 6)
    for i, mat in enumerate(("flaggreen", "flagwhite", "flag")):                                  # hangs from the pole at a slant, as in photograph 08
        with k.use(mat), k.nocollide():
            a, b, c, d = [0.05, y - 1.2, TIP + 1.95 + 0.4 * i], [1.7, y - 0.9, TIP + 1.65 + 0.4 * i], [1.7, y - 0.9, TIP + 2.05 + 0.4 * i], [0.05, y - 1.2, TIP + 2.35 + 0.4 * i]; k.face([a, b, c, d]); k.face([d, c, b, a])


def battle(f, half, rise):
    """Lapiths and centaurs: the tall figures in the middle, crouching and lying ones towards the corners."""
    top = lambda x: rise * (1 - abs(x) / half) * 1.02 + 0.25
    for i, x in enumerate(np.linspace(-0.64 * half, 0.64 * half, 15)):
        h = top(x); f_h = min(h, 3.2); sit = 0.0 if h > 2.1 and i % 4 != 1 else 0.55
        S.nude(f, x, 0, max(f_h * (1.0 + 0.45 * sit), 1.5), lean=(-1) ** i * 7 * (abs(x) > 0.1), arms=i % 4, sit=sit, yaw=(-1) ** i * 25, seed=30 + i)
    for i, x in enumerate((-0.52, -0.27, 0.24, 0.50)):             # horse bodies of the centaurs
        q = x * half; h = top(q) * 0.38; s = 1 if x > 0 else -1; f.group(0.12, crease=0.04)
        f.ell((q, 0.0, h), (0.95, 0.30, 0.34)); f.ell((q + s * 0.75, 0.0, h + 0.1), (0.38, 0.32, 0.38)); f.chain([(q - s * 0.7, 0, h + 0.1, 0.28), (q - s * 1.0, -0.05, h + 0.75, 0.24)])
        for d in (-0.75, -0.5, 0.65, 0.95):
            f.chain([(q + d, -0.1, h - 0.1, 0.15), (q + d + 0.12 * s, -0.16, h * 0.45, 0.085), (q + d, -0.12, 0.08, 0.07)])
    for s in (-1, 1):                                              # crouching and lying figures in the corners
        for u, l in ((0.76, 1.5), (0.90, 1.7)):
            q = s * u * half; f.group(0.06, crease=0.02)
            f.chain([(q + s * l / 2, -0.05, 0.12, 0.09), (q + s * 0.25, -0.1, 0.20 + 0.25 * (u < 0.8), 0.15), (q - s * 0.15, -0.05, 0.22, 0.20), (q - s * 0.55, -0.08, 0.42 * (1.5 - u), 0.19)]); f.ell((q - s * 0.72, -0.1, 0.62 * (1.55 - u) + 0.05), (0.13, 0.13, 0.15)); f.chain([(q - s * 0.5, -0.15, 0.32, 0.08), (q - s * 0.85, -0.2, 0.12, 0.06)])
    f.solid(half, 0.2, rise * 0.4, 0, 0, 0)


def link(k):
    """Low colonnade between portico and side pavilion (left one; the right one is mirrored), its metal roof and the wall of the main block above."""
    x0, x1 = -35.6, -15.0; w = x1 - x0; top = 10.06
    with k.use("plinth"):
        podium(k, [(x0, LINK_Y), (x1, LINK_Y)], FLOOR); k.flat([(x0, LINK_Y - 0.22), (x1, LINK_Y - 0.22), (x1, LINK_Y + 3), (x0, LINK_Y + 3)], FLOOR)
    with k.use("inside"), k.at(0, LINK_Y + 2.7, FLOOR):
        k.wall(w, top - FLOOR + 0.6, x=x0)
    with k.use("trim"):
        n = 7
        for i in range(n):
            x = x0 + w * (i + 0.75) / (n + 0.5); S.column(k, top - FLOOR, 0.37, x, LINK_Y + 0.7, FLOOR, cap=0.86, flutes=10, form=S.ZIGZAG, leaves=6, fine=None)
        path = [(x0, LINK_Y + 0.36), (x1, LINK_Y + 0.36)]
        S.entablature(k, path, top, 11.69 - top, 0.62, teeth=0.55); k.flat([(x0, LINK_Y + 0.36), (x1, LINK_Y + 0.36), (x1, LINK_Y + 2.8), (x0, LINK_Y + 2.8)], top, up=False)
    with k.use("roof"):
        k.face([[x0 - 4, LINK_Y - 0.3, 11.7], [x1 + 0.5, LINK_Y - 0.3, 11.7], [x1 + 0.5, MAIN_Y, 14.6], [x0 - 4, MAIN_Y, 14.6]])
    with k.at(0, MAIN_Y, 0):
        with k.use("frieze"):
            k.wall(x1 - x0 + 14, 17.2 - 14.4, x=x0 - 13, z=14.4)
    with k.use("trim"):
        S.cornice(k, [(x0 - 13, MAIN_Y), (x1 + 1, MAIN_Y)], 0.8, 1.2, 17.2)
        S.parapet(k, [(x0 - 13, MAIN_Y - 0.1), (x1 + 1, MAIN_Y - 0.1)], RAIL - 18.4, 18.4, step=0.80, post=3.4)


def pavilion(k):
    """Side pavilion with a temple front of six columns (left one)."""
    xc, w = -44.4, 17.4; top, cor, tip = 13.4, 16.1, 18.7; r = 0.52; yf = -46.6; pitch = 2.98; half = 2.5 * pitch + 0.48; y = yf + 0.95; end = -13.4
    with k.at(xc, 0, 0):
        with k.use("plinth"):
            podium(k, [(-half - 0.22, end), (-half - 0.22, yf + 0.22), (half + 0.22, yf + 0.22), (half + 0.22, end)], FLOOR); k.flat([(-half - 0.44, yf), (half + 0.44, yf), (half + 0.44, end), (-half - 0.44, end)], FLOOR)
        with k.use("trim"):
            for i in range(6):
                S.column(k, top - FLOOR, r, (i - 2.5) * pitch, y, FLOOR, cap=1.24, flutes=16, leaves=6, fine=None, form=S.ZIGZAG)
            S.entablature(k, [(-half, end), (-half, y - 0.48), (half, y - 0.48), (half, end)], top, cor - top, 0.85, teeth=0); S.dentils(k, [(-half, y - 0.48), (half, y - 0.48)], top + 0.673 * (cor - top), 0.085, 0.25, 0.12, 0.17, 0.46)
            k.flat([(-half, y - 0.48), (half, y - 0.48), (half, y + 0.48), (-half, y + 0.48)], top, up=False)
            S.gable(k, half + 0.85, y - 1.33, cor, tip - cor, 0.38, 0.95, end, "roof")
            for x, z in ((0, tip), (-half - 0.5, cor + 0.1), (half + 0.5, cor + 0.1)):             # ornaments on tip and corners
                k.lathe([(0.30, 0), (0.22, 0.2), (0.40, 0.55), (0.30, 0.9), (0.08, 1.25), (0, 1.3)], 8, x, y - 1.0, z)
            for s in (-1, 1):
                with k.at(s * (half - 0.45), y + pitch, FLOOR):
                    k.box(0.95, 0.95, top - FLOOR); k.box(1.25, 1.2, 1.1, z=top - FLOOR - 1.1, bottom=True)
        with k.use("inside"):
            k.flat([(-half, y), (half, y), (half, y + pitch + 1), (-half, y + pitch + 1)], top + 0.3, up=False)
            with k.at(0, y + pitch + 0.5, FLOOR):
                k.wall(2 * half, top - FLOOR + 0.3, [rect(0, 0, 2.0, 4.6, "door")], x=-half, depth=0.4)
                with k.use("trim"):
                    k.surround(rect(0, 0, 2.0, 4.6), 0.35, 0.2, sill=False); k.box(3.2, 0.5, 0.32, 0, -0.2, 5.1, bottom=True)
        for a, b in (((-half, end), (-half, y + pitch)), ((half, y + pitch), (half, end)), ((half, end), (-half, end))):
            with k.along(a, b) as L:
                with k.use("stone"):
                    k.wall(L, top - FLOOR, z=FLOOR)
                with k.use("frieze"), k.at(0, -0.02, 0):
                    k.wall(L - 1, 1.1, x=0.5, z=top - 1.35)
                with k.use("trim"):
                    k.box(L, 0.24, 0.16, L / 2, -0.06, top - 1.52)
        with k.use("iron"):
            k.fence([(-half - 0.3, end), (-half - 0.3, y + 5)], 1.0, cor + 0.1, step=2.0, post=2.0); k.fence([(half + 0.3, y + 5), (half + 0.3, end)], 1.0, cor + 0.1, step=2.0, post=2.0)


def block(k):
    """Back block: rusticated ground floor, upper floor with arched windows between pilasters, railing; glass roofs over the halls."""
    poly = [(-64.4, -3.4), (-51.1, -3.4), (-51.1, MAIN_Y), (47.6, MAIN_Y), (47.6, -3.6), (64.4, -3.6), (64.4, 52.4), (53.4, 52.4), (53.4, 50.4), (17.4, 50.4), (17.4, 56.0), (-12.3, 56.0), (-12.3, 50.5), (-53.2, 50.5), (-53.2, 52.7), (-64.4, 52.7)]
    if k.lod == 2:
        with k.use("stone"):
            k.prism(poly, -1, RAIL)
        return
    hidden = lambda a, b: abs(a[1] - MAIN_Y) < 0.1 and abs(b[1] - MAIN_Y) < 0.1
    for a, b in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if hidden(a, b):                                           # drawn by link()
            continue
        n = max(1, round(L / 4.6)); step = L / n
        with k.along(a, b):
            low = [rect((i + 0.5) * step, 2.6, 1.3, 1.9) for i in range(n)] if L > 6 else []
            up = [arched((i + 0.5) * step, 9.2, 1.7, 4.6, n=6) for i in range(n)] if L > 6 else []
            with k.use("rustic"):
                k.wall(L, 6.6 + 1.6, low, depth=0.3, z=-1.6, glass="glass")
            with k.use("stone"):
                k.wall(L, 17.2 - 6.6, up, depth=0.35, z=6.6, glass="glass")
                with k.use("trim"):
                    for i in range(len(up)):
                        k.box(2.5, 0.30, 0.30, (i + 0.5) * step, -0.12, 14.2, bottom=True)
                    for i in range(n + 1):
                        k.pilaster(0.75, 0.20, 17.2 - 7.3, min(max(i * step, 0.38), L - 0.38), 7.3, cap=False)
    with k.use("trim"):
        k.sweep([(0, 6.5), (0.22, 6.65), (0.28, 6.95), (0.16, 7.15), (0, 7.3)], poly, closed=True); S.cornice(k, poly, 0.85, 1.25, 17.2, closed=True)
        S.parapet(k, [p for p in poly[4:]] + [p for p in poly[:3]], RAIL - 18.45, 18.45, post=4.6, bars=False)
    with k.use("roof"):
        k.flat(poly, 18.45)
        for x, y, w, d in ((-38, 12, 20, 48), (36, 12, 20, 48), (0, 40, 34, 14)):
            k.prism([(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], 18.4, 19.4, top=False)
            with k.use("skylight"):
                k.hip_roof([(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], 3.2, 19.4)


def hall(k):
    """High middle block behind the portico with a row of windows under its cornice and a flat glass roof."""
    a, y0, y1, z0, z1 = 14.6, -30.0, 22.0, 18.0, 23.0; poly = [(-a, y0), (a, y0), (a, y1), (-a, y1)]
    for L in k.sides(poly):
        n = round(L / 2.9); step = L / n; w = [rect((i + 0.5) * step, z0 + 2.2, 1.7, 2.2) for i in range(n)]
        with k.use("stone"):
            k.wall(L, z1 - z0, w, depth=0.3, z=z0, glass="glass")
        with k.use("trim"):
            for i in range(n + 1 if k.lod == 0 else 0):
                k.box(0.6, 0.16, 2.9, i * step, -0.08, z0 + 2.0)
    with k.use("trim"):
        S.cornice(k, poly, 0.9, 1.2, z1, closed=True)
    with k.use("roof"):
        k.flat([(-a - 0.8, y0 - 0.8), (a + 0.8, y0 - 0.8), (a + 0.8, y1 + 0.8), (-a - 0.8, y1 + 0.8)], z1 + 1.22)
    with k.use("skylight"):
        k.hip_roof([(-a + 2, y0 + 3), (a - 2, y0 + 3), (a - 2, y1 - 3), (-a + 2, y1 - 3)], 2.6, z1 + 1.25)


def build(k):
    materials(k)
    with k.at(X0, 0, 0):
        portico(k)
        for _ in k.mirrored("x"):
            link(k); pavilion(k)
        hall(k)
        for x in (-12, 0, 12):
            k.flood(x, -79, 1.0, 300, (0, 1))
        for x in (-10.1, -6.0, -2.0, 2.0, 6.0, 10.1):
            k.lamp(x, FRONT_Y + 5, FLOOR + 2.5, 9)
        for s in (-1, 1):
            for x in (20, 26, 32):
                k.flood(s * x, LINK_Y - 8, 0.6, 50, (0, 1))
            k.flood(s * 44.4, -58, 1.0, 130, (0, 1)); k.lamp(s * 44.4, -43.5, FLOOR + 3, 8)
    block(k)


if __name__ == "__main__":
    S.export("museum_fine_arts", shared_hidden.seen_only(build), e=E, n=N, front=FRONT, refine=(3.5, 26.0, 0.22, 2), replaces=["w25216718"], info={"name": "Szépművészeti Múzeum", "year": 1906})
