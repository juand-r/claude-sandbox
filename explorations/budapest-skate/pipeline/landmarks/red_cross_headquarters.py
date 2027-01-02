"""Red Cross headquarters, Disz ter 1: Alajos Hauszmann and Sandor Hultl, 1902 to 1903; pulled down after the war and built again with the old fronts until 2025. White, two round corners with domes of grey metal.

Measured: outline from the map (front to the south-east 27 m between the corners, side to Disz ter 35 m). Heights and window axes from photograph 01 of 9 March 2025 (focal length known, 2.5 pixels off):
string courses 4.9 and 13.9, main cornice 18.25 (its lip stands 1 m before the wall), gable over the door 22.9, edge of the steep roof 25.2, lantern of the domes 28.1, needles 34.3 m. The laser scan has the roof edge at the same height.
Domes: radius 3.1 at 22 m, 2.9 at 23.3, 2.2 at 24.8, 1.45 at the lantern (26.3); stone dormer 4.1 m wide at its foot, 2.3 at the shoulders, top 22.4 m.
Stone work of the first floor from photograph 03, roof and dome from 04.
Guessed: north-east side (built like the side to Disz ter), the last four windows of the side to Disz ter (mirror of the first ones), the court.

z = 0 lies 161.92 m above the sea; the pavement before the front is at -1.2 m.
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
from kit.kit import arched, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -281.6, 167.1, 140.0, 161.92
FOOT, PLINTH = -4.2, -0.6
SILL = (0.3, 5.4, 9.96, 14.27)                                     # sills and heights of the windows, storey by storey
TALL = (2.65, 2.2, 1.95, 1.9)
CORN, TOP, OUT, EDGE = 17.3, 18.25, 1.0, 25.2                      # main cornice, upper edge of the steep roof
A, RA = (-14.7, -16.1), 4.65                                       # middle and radius of the south corner
B, RB = (12.9, -15.6), 4.1                                         # of the east corner
STEPS = (17.5, 17.0, 21.0, 17.0, 17.5)                             # degrees of the five flat pieces of a round corner
BACK_L, BACK_R = (-22.21, 19.22), (26.24, 18.36)
COURT = [(-6.71, 11.87), (8.32, 12.18), (8.78, -7.43), (-6.25, -7.73)]


def arc(c, r, start):
    a = np.radians(start + np.concatenate([[0], np.cumsum(STEPS)]))
    return [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in a]


LEFT, RIGHT = arc(A, RA, 180), arc(B, RB, 270)
RING = [*LEFT, *RIGHT, BACK_R, BACK_L]                             # counter-clockwise, starts at the side to Disz ter


def materials(k):
    new = 0.68                                                     # plaster of 2025: below 0.7 the game does not make it old (weathered() in models.js)
    k.material("wall", "#ded6c6", rough=new, vary=0.03)
    k.material("base", "#ded6c6", rough=new, pattern="rustic", size=(60.0, 0.42), line=0.022, color2="#9f9684", vary=0.03)
    k.material("trim", "#e4ddcf", rough=new, vary=0.03)
    k.material("stone", "#c8bba9", rough=0.69, pattern="ashlar", size=(1.2, 0.7), line=0.015, color2="#a1937f", vary=0.1)
    k.material("glass", "#333d44", rough=0.12, kind="window", pattern="panes", size=(0.56, 1.1), line=0.085, color2="#46533a", color3="#a5642f", sash="transom", inside="home", lit=0.25)
    k.material("door", "#4b2f1f", rough=0.6, pattern="planks", size=(0.5, 1.2), line=0.03, color2="#2a1a11", vary=0.1)
    k.material("roof", "#4d555b", rough=0.55, metal=0.25, pattern="planks", size=(1.4, 0.42), line=0.03, color2="#343b40", vary=0.12)
    k.material("lead", "#6b7275", rough=0.45, metal=0.45, vary=0.14)
    k.material("rings", "#6b7275", rough=0.5, metal=0.4, pattern="carved", motif="rosettes", size=(0.62, 0.34), color2="#3b4246")
    k.material("louvre", "#2b3033", rough=0.6, metal=0.2, pattern="rustic", size=(60.0, 0.16), line=0.05, color2="#0f1214")
    k.material("iron", "#26292a", rough=0.5, metal=0.5)
    k.material("red", "#b1232c", rough=0.7); k.material("white", "#e6e4de", rough=0.7); k.material("green", "#2c6b41", rough=0.7)
    k.material("blue", "#33439a", rough=0.7); k.material("star", "#e0bd4a", rough=0.6)


def openings(k, ops, outline, mat="wall"):
    """Wall with windows: green frames of two leaves below a light of their own, here and there a brown roller blind (both in the material); at the farthest level plates before a closed wall."""
    if k.lod < 2:
        with k.use(mat):
            k.wall(1, 1, ops, 0.26, outline=outline, reveal="trim")
        return
    with k.use(mat):
        s14.sheet(k, outline, 0.0)
    for op in ops:
        if op[1] == "window":
            kb.glaze(k, op, -0.04)
        else:
            with k.use("door"):
                s14.sheet(k, op[0], -0.04)


def flag(k, x, y, z, w, h, hang=0.0, wind=0.25):
    """Hungarian flag on the edge x = const: w wide (away from the pole), h high, red on top; waves of the cloth, seen from both sides. hang: how far its free end sinks."""
    n = (6, 3, 1)[k.lod]
    with k.nocollide():
        for j, mat in enumerate(("red", "white", "green")):
            z1, z0 = z + h * (1 - j / 3), z + h * (1 - (j + 1) / 3)
            with k.use(mat):
                for i in range(n):
                    u, v = i / n, (i + 1) / n
                    g = lambda t, q: (x + w * t, y + wind * math.sin(5.5 * t) * t ** 0.5, q - hang * t ** 1.5)
                    f = [g(u, z0), g(v, z0), g(v, z1), g(u, z1)]
                    k.face(f); k.face(f[::-1])


def window(k, x, i, w=1.12, rich=True, wide=0.75, gable=True):
    """Window of storey i with its stucco. rich: with ornament; on the first floor under a broken gable with a wreath, or without `gable` under a short straight ledge with a scallop shell on it;
    wide: how far the gable reaches beyond the window."""
    z, h = SILL[i], TALL[i]
    op = rect(x, z, w, h)
    if k.lod == 2:
        return op
    a = w / 2
    with k.use("trim"):
        if i == 0:
            s8.block(k, x - a - 0.2, x + a + 0.2, z - 0.18, z, 0.16)
            if k.lod == 0:
                s8.relief(k, Polygon([(x - 0.2, z + h), (x + 0.2, z + h), (x + 0.32, z + h + 0.75), (x - 0.32, z + h + 0.75)]), 0.2)
                for s in (-1, 1):
                    kb.stroke(k, [(x + s * 0.1, z + h + 0.1), (x + s * 0.17, z + h + 0.68)], 0.05, 0.05, -0.2, (1, 1, 1))
                if z - 1.9 > FOOT:                                 # cellar window with a grille of curls
                    with k.use("door"):
                        s8.block(k, x - 0.55, x + 0.55, -1.45, -0.85, 0.19)
                    with k.use("iron"):
                        for j in range(4):
                            kb.stroke(k, kb.scroll(x + (j - 1.5) * 0.26, -1.15, 0.13, 1.0, 90, 1 if j % 2 else -1, None, 7), 0.022, 0.03, -0.2, (1, 1, 1))
                        s8.block(k, x - 0.55, x + 0.55, -1.32, -1.28, 0.22); s8.block(k, x - 0.55, x + 0.55, -1.0, -0.96, 0.22)
                kb.boss(k, [(x - 0.17, z + h + 0.5), (x + 0.17, z + h + 0.5), (x + 0.24, z + h + 0.82), (x, z + h + 0.95), (x - 0.24, z + h + 0.82)], 0.12, -0.2)
        elif i == 1:
            s8.frame(k, op, 0.17, 0.08)
            s8.block(k, x - a - 0.3, x + a + 0.3, z - 0.15, z, 0.16)
            if rich and not gable:
                s8.relief(k, Polygon([(x - a - 0.3, z + h + 0.1), (x + a + 0.3, z + h + 0.1), (x + a + 0.22, z + h + 0.45), (x + a - 0.06, z + h + 0.72), (x + a - 0.12, z + h + 1.08), (x - a + 0.12, z + h + 1.08), (x - a + 0.06, z + h + 0.72), (x - a - 0.22, z + h + 0.45)]), 0.07)
                s8.strip(k, w + 0.42, x, z + h + 1.08, 0.16, 0.26)
                if k.lod == 0:
                    kb.swag(k, x, z + h + 0.92, 0.66, 0.2, 0.09, 0.12, 0, 6, -0.07)
                    for s in (-1, 1):
                        kb.stroke(k, [(x + s * 0.44, z + h + 0.85), (x + s * 0.5, z + h + 0.6), (x + s * 0.58, z + h + 0.3)], 0.1, 0.12, -0.07, (0.6, 1.1, 0.4))
                        kb.stroke(k, [(x + s * (a + 0.34), z + h + 0.1), (x + s * (a + 0.34), z + h - 0.35), (x + s * (a + 0.34), z + h - 0.85)], 0.08, 0.12, 0, (1.0, 0.8, 0.3))
                        kb.console(k, x + s * (a + 0.2), SILL[2] - 0.72, 0.17, 0.55, 0.17, False)
                    kb.palmette(k, x, z + h + 1.28, 0.56, 0.17, 7, 0, 190)
                    kb.boss(k, kb.oval(x, z + h + 1.34, 0.2, 0.13, 7), 0.2)
            elif rich:
                s8.block(k, x - a - 0.35, x + a + 0.35, z + h + 0.25, z + h + 0.95, 0.07)
                q = [(x - a - wide, z + h + 0.95), (x - a - 0.05, z + h + 0.95), (x - a + 0.1, z + h + 1.3), (x + a - 0.1, z + h + 1.3), (x + a + 0.05, z + h + 0.95), (x + a + wide, z + h + 0.95)]
                s14.moulding(k, q, [(0, 0), (0.24, 0.1), (0.3, 0.22), (0, 0.27)])
                if k.lod == 0:                                     # wreath between festoons below the gable, sheet metal on it, hangings at both sides
                    kb.stroke(k, kb.oval(x, z + h + 0.72, 0.25, 0.27, 9) + [(x + 0.25, z + h + 0.72)], 0.1, 0.16, -0.07, (1, 1, 1))
                    kb.boss(k, [(x - 0.3, z + h + 1.06), (x, z + h + 0.98), (x + 0.3, z + h + 1.06), (x, z + h + 1.2)], 0.16, -0.07)
                    for s in (-1, 1):
                        kb.stroke(k, [(x + s * 0.24, z + h + 0.6), (x + s * (a * 0.7), z + h + 0.42), (x + s * (a + 0.28), z + h + 0.72)], 0.11, 0.13, -0.07)
                        kb.stroke(k, [(x + s * (a + 0.34), z + h + 0.2), (x + s * (a + 0.34), z + h - 0.35), (x + s * (a + 0.34), z + h - 0.85)], 0.09, 0.14, 0, (1.0, 0.8, 0.3))
                    with k.use("lead"):
                        s14.moulding(k, [(p, t + 0.27) for p, t in q], [(0.0, 0.0), (0.33, -0.04), (0.33, 0.01), (0, 0.05)])
        elif i == 2:
            s8.frame(k, op, 0.15, 0.08)
            s8.block(k, x - a - 0.3, x + a + 0.3, z - 0.15, z, 0.18)
            s8.block(k, x - a - 0.3, x + a + 0.3, z + h + 0.4, z + h + 0.55, 0.2)
            if k.lod == 0 and rich and gable:
                s8.block(k, x - a, x + a, z - 0.62, z - 0.18, 0.07)
                for j in range(5):                                 # row of small flowers below the sill, brackets beside it
                    kb.boss(k, kb.oval(x + (j - 2) * 0.22, z - 0.4, 0.1, 0.1, 6), 0.07, -0.07)
                for s in (-1, 1):
                    s8.block(k, x + s * (a + 0.18) - 0.1, x + s * (a + 0.18) + 0.1, z - 0.75, z - 0.15, 0.13)
                    kb.console(k, x + s * (a + 0.2), z + h - 0.05, 0.16, 0.45, 0.19, False)
                kb.boss(k, [(x - 0.16, z + h), (x + 0.16, z + h), (x + 0.22, z + h + 0.42), (x - 0.22, z + h + 0.42)], 0.16)
        else:
            s8.frame(k, op, 0.14, 0.07)
            if k.lod == 0 and rich:
                kb.swag(k, x, z + h + 0.55, w * 0.8, 0.2, 0.1, 0.14, 0, 6)
                for s in (-1, 1):                                  # leaves and fruit of the frieze beside it, brackets with drops
                    kb.stroke(k, [(x + s * (a + 0.15), z + h + 0.62), (x + s * (a + 0.5), z + h + 0.75), (x + s * (a + 0.85), z + h + 0.6)], 0.14, 0.14, 0, (0.6, 1.1, 0.4))
                    kb.console(k, x + s * (a + 0.26), z + h - 0.75, 0.15, 0.5, 0.14, False)
    return op


def levels(k, L, x0=0.0, rich=True):
    """Plinth, string courses and frieze from x0 to x0 + L."""
    a, b = x0, x0 + L
    with k.use("stone"):
        kb.plate(k, a, b, FOOT, PLINTH, 0.18 if k.lod < 2 else 0.05)
    with k.use("trim"):
        if k.lod == 2:
            kb.plate(k, a, b, 4.5, 4.95, 0.06); kb.plate(k, a, b, 13.3, 13.9, 0.06)
            return
        s8.block(k, a, b, PLINTH, PLINTH + 0.14, 0.24)
        s8.block(k, a, b, 4.3, 4.45, 0.12); s8.block(k, a, b, 4.62, 4.95, 0.3)
        s8.block(k, a, b, 12.75, 12.88, 0.1); s8.block(k, a, b, 13.45, 13.62, 0.18); s8.block(k, a, b, 13.62, 13.9, 0.34)
        s8.block(k, a, b, 17.0, 17.14, 0.1); s8.block(k, a, b, 17.95, 18.17, 0.2)
        if k.lod == 0 and rich:
            n = max(1, round(L / 0.72))
            for i in range(n):                                     # frieze of linked rings
                x = a + L * (i + 0.5) / n
                kb.boss(k, kb.oval(x, 13.17, 0.25, 0.22, 6), 0.13)
                if i:
                    kb.boss(k, [(x - L / n / 2 - 0.06, 13.17), (x - L / n / 2, 13.07), (x - L / n / 2 + 0.06, 13.17), (x - L / n / 2, 13.27)], 0.08)
            m = max(1, round(L / 3.3))
            for i in range(m):                                     # panels of pierced work below the first floor
                x = a + L * (i + 0.5) / m
                s8.block(k, x - 0.62, x + 0.62, 4.98, 5.2, 0.1)


def side(k, p0, p1, axes, x_door=None, strips=(), rich=True, columns=True):
    """A straight front from p0 to p1: grooved ground floor, three plain storeys above, windows on `axes`. columns: the front to the south-east with gables over all windows of the first floor;
    the side to Disz ter has one over the door only."""
    with k.along(p0, p1) as L:
        low = [window(k, x, 0) for x in axes if x != x_door]
        if x_door is not None:
            low.append(arched(x_door, -1.6, 2.2, 5.0, "door"))
        openings(k, low, shapely.box(0, FOOT, L, 4.5), "base")
        openings(k, [window(k, x, i, rich=rich, gable=columns or x == x_door) for x in axes for i in (1, 2, 3)], shapely.box(0, 4.5, L, CORN + 0.05))
        levels(k, L, rich=rich)
        if k.lod < 2:
            with k.use("trim"):
                taken = sorted(strips)
                for x0, x1 in zip(axes[:-1], axes[1:]) if rich else ():
                    x = (x0 + x1) / 2
                    if x1 - x0 < 2.9 or any(abs(x - q) < 1.5 for q in taken):
                        continue
                    a = min(0.62, (x1 - x0) / 2 - 1.25)
                    for z0, z1 in ((5.45, 9.2), (9.55, 12.5), (14.2, 16.75)):
                        kb.panel(k, x - a, x + a, z0, z1, 0.06, 0.05)
                for x in strips:                                   # flat strips with masks and long hangings
                    s8.block(k, x - 0.62, x + 0.62, 13.9, 18.0, 0.12)
                    s8.block(k, x - 0.62, x + 0.62, 9.0, 12.75, 0.1)
                    with k.use("base"):                            # grooved below the hangings
                        s8.block(k, x - 0.75, x + 0.75, 4.95, 9.0, 0.1)
                    if k.lod == 0 and rich:
                        kb.cartouche(k, x, 15.35, 0.62, 0.3, False, -0.12)
                        kb.mask(k, x, 16.95, 0.42, -0.16, 130)     # lion's head
                        for u in (-1, 1):                          # cloth that hangs from it
                            kb.stroke(k, [(x + u * 0.2, 17.0), (x + u * 0.55, 16.6), (x + u * 0.5, 15.9), (x + u * 0.66, 15.2)], 0.12, 0.16, -0.12)
                        kb.boss(k, [(x - 0.5, 12.5), (x, 11.95), (x + 0.5, 12.5), (x + 0.3, 12.72), (x - 0.3, 12.72)], 0.3, -0.1, 0.06)
                        for u in (-0.36, -0.12, 0.12, 0.36):       # four strings of pearls
                            kb.stroke(k, [(x + u, 12.3), (x + u, 11.0), (x + u, 9.5 + abs(u) * 2.4)], 0.07, 0.1, -0.1, (1, 0.8, 0.5))
        if x_door is not None:
            portal(k, x_door, columns)
            for s in (-1, 1):
                kb.wall_flag(k, x_door + s * 2.05, 6.9, s, europe=s < 0)


def portal(k, x, columns=True):
    """Arched door below a balcony, which stands on two half columns (front to the south-east) or on large brackets with carved stone between them (front to Disz ter)."""
    with k.use("trim"):
        if k.lod == 2:
            s8.block(k, x - 2.6, x + 2.6, 4.1, 5.5, 1.1)
            return
        s8.frame(k, arched(x, -1.6, 2.2, 5.0), 0.34, 0.14)
        if k.lod == 0:                                             # leaves of the door, head of the arch
            with k.use("door"), k.at(0, 0.22, 0):
                for s in (-1, 1):
                    for z0, z1 in ((-1.3, -0.2), (0.0, 1.5), (1.65, 2.3)):
                        kb.boss(k, [(x + s * 0.55 - 0.42, z0), (x + s * 0.55 + 0.42, z0), (x + s * 0.55 + 0.42, z1), (x + s * 0.55 - 0.42, z1)], 0.1, 0, 0.03)
            kb.mask(k, x, 3.45, 0.36, -0.14, 130)
            for s in (-1, 1):                                      # garlands over the arch
                kb.stroke(k, [(x + s * 0.3, 3.62), (x + s * 0.8, 3.72), (x + s * 1.35, 3.3)], 0.17, 0.18, 0, (0.7, 1.1, 0.5))
        for s in (-1, 1) if not columns else ():
            kb.console(k, x + s * 1.85, 1.5, 0.62, 2.4, 0.95)
            s8.block(k, x + s * 1.85 - 0.36, x + s * 1.85 + 0.36, FOOT + 1.5, 1.5, 0.12)
        for s in (-1, 1) if columns else ():
            k.box(0.95, 0.8, 1.7, x + s * 1.95, -0.4, FOOT + 1.5)
            k.lathe([(0.4, -1.0), (0.4, -0.85), (0.31, -0.75), (0.33, 0.8), (0.27, 3.2), (0.36, 3.35), (0.4, 3.55)], 10 if k.lod == 0 else 6, x + s * 1.95, -0.42)
            k.box(0.85, 0.85, 0.35, x + s * 1.95, -0.42, 3.55, bottom=True)
        k.box(5.0, 1.15, 0.5, x, -0.57, 3.9, bottom=True)
        k.box(4.8, 1.05, 0.14, x, -0.53, 5.36, bottom=True)
        if k.lod == 0:
            ring_parapet(k, [(x - 2.3, -0.95), (x + 2.3, -0.95)], 4.4, 5.36)
            if columns:
                for s in (-1, 1):
                    with k.at(x + s * 1.95, -0.8, 3.05):
                        kb.volutes(k, 0.55, 0.5, 0.1, False, 7)
        else:
            s8.block(k, x - 2.4, x + 2.4, 4.4, 5.36, 0.98)


def ring_parapet(k, path, z0, z1):
    """Parapet of a balcony: stone slabs between square posts, pierced by rows of linked rings. Only at the nearest level."""
    for p, q in zip(path[:-1], path[1:]):
        with k.along(p, q) as L:
            m, c, r = max(2, round(L / 0.5)), (z0 + z1) / 2, min(0.21, (z1 - z0) * 0.32)
            u = [0.22 + (L - 0.44) * (i + 0.5) / m for i in range(m)]
            slab = shapely.box(0.12, z0, L - 0.12, z1).difference(shapely.union_all([Polygon(kb.oval(x, c, r, r * 1.15, 8)) for x in u]))
            s8.relief(k, slab, 0.16, 0.06)
            with k.at(L, 0.0, 0, yaw=180):
                s14.sheet(k, shapely.affinity.scale(slab, -1, 1, origin=(L / 2, 0)), -0.06)
            for x in (0.0, L) if p is path[0] else (L,):
                k.box(0.3, 0.3, z1 - z0, x, 0, z0)


def corner(k, pts, c, r, storeys=(0, 1, 2, 3)):
    """Round corner with three windows on every floor and a balcony at the first."""
    for i in range(5):
        with k.along(pts[i], pts[i + 1]) as L:
            w = (0, 0.95, 1.4, 0.95, 0)[i] * r / RA
            low = [window(k, L / 2, 0, w, False)] if w else []
            up = [window(k, L / 2, j, w, rich=i == 2, wide=0.12) for j in (1, 2, 3)] if w else []
            openings(k, low, shapely.box(0, FOOT, L, 4.5), "base")
            if w:
                openings(k, up, shapely.box(0, 4.5, L, CORN + 0.05))
            else:                                                  # beside the windows the grooves go on up to the first floor
                openings(k, [], shapely.box(0, 4.5, L, 9.0), "base"); openings(k, [], shapely.box(0, 9.0, L, CORN + 0.05))
            levels(k, L)
    q = lambda d, a: [(c[0] + (p[0] - c[0]) * (r + d) / r, c[1] + (p[1] - c[1]) * (r + d) / r) for p in a]
    ends = pts[1:5]
    with k.use("trim"):
        if k.lod == 2:
            k.prism([*q(1.0, ends), *q(-0.2, ends)[::-1]], 4.0, 5.45, bottom=True)
            return
        k.prism([*q(1.15, ends), *q(-0.1, ends)[::-1]], 4.0, 4.4, bottom=True)
        k.prism([*q(1.1, ends), *q(0.78, ends)[::-1]], 5.35, 5.5, bottom=True)
        if k.lod == 0:
            ring_parapet(k, q(0.94, ends), 4.4, 5.35)
            for t in (1, 4):
                p, o = q(0.5, [pts[t]])[0], math.degrees(math.atan2(pts[t][1] - c[1], pts[t][0] - c[0]))
                with k.at(p[0], p[1], 0, yaw=o + 90), k.at(0, 0.5, 0):
                    kb.console(k, 0, 2.75, 0.42, 1.25, 1.0)
        else:
            k.prism([*q(1.05, ends), *q(0.85, ends)[::-1]], 4.4, 5.35)


def dome(k, c, r, out):
    """Metal dome over a round corner with lantern and needle; out: azimuth in the plan (degrees) to which the stone dormer looks."""
    n = (24, 14, 8)[k.lod]
    s = r / RA
    with k.use("roof"):
        k.lathe([(3.45 * s, TOP), (3.4 * s, 19.6), (3.2 * s, 21.6), (3.1 * s, 22.5)] if k.lod < 2 else [(3.45 * s, TOP), (3.15 * s, 22.9)], n, *c)
        k.lathe([(3.02 * s, 23.1), (2.82 * s, 23.8), (2.42 * s, 24.5), (1.95 * s, 25.2), (1.58 * s, 25.85), (1.45 * s, 26.1)] if k.lod < 2 else [(3.15 * s, 22.9), (2.3 * s, 24.7), (1.4 * s, 26.2)], n, *c)
    with k.use("lead"):
        if k.lod < 2:
            k.lathe([(3.1 * s, 22.5), (3.32 * s, 22.6), (3.32 * s, 22.85), (3.12 * s, 22.95), (3.1 * s, 23.1), (3.0 * s, 23.12)], n, *c)
            k.lathe([(1.42 * s, 26.05), (1.66 * s, 26.15), (1.66 * s, 26.35), (1.2 * s, 26.45), (1.05 * s, 26.95), (1.25 * s, 27.05), (1.2 * s, 27.2), (0.75 * s, 27.65), (0.4, 27.95), (0.22, 28.2), (0.4, 28.5), (0.4, 28.8), (0.18, 29.1), (0.1, 29.6), (0.07, 32.3), (0.2, 32.4), (0.06, 32.55), (0.015, 34.3)], n // 2, *c)
            for i in range(4):
                t = math.radians(out + 45 + 90 * i)
                k.lathe([(0.14, 26.3), (0.2, 26.6), (0.08, 26.9), (0.02, 27.5)], 5, c[0] + 1.52 * s * math.cos(t), c[1] + 1.52 * s * math.sin(t))
            if k.lod == 0:
                for i in range(4):                                 # raised ribs of the dome
                    t = math.radians(out + 45 + 90 * i)
                    k.tube([(c[0] + q * s * math.cos(t), c[1] + q * s * math.sin(t), z) for q, z in ((3.05, 23.15), (2.86, 23.8), (2.46, 24.52), (1.99, 25.22), (1.6, 25.88))], 0.16, 5)
        else:
            k.lathe([(1.4 * s, 26.2), (1.1 * s, 27.2), (0.25, 28.3), (0.02, 33.8)], 5, *c)
    if k.lod == 0:                                                 # lion masks where the two front ribs end, a shell above and a drop below
        for i in (0, 3):
            with k.at(*c, 0, yaw=out + 45 + 90 * i + 90), k.at(0, -3.28 * s, 0), k.use("lead"):
                kb.mask(k, 0, 22.95, 0.44, 0.0, 140)
                kb.palmette(k, 0, 23.25, 0.5, 0.16, 5, -0.1, 130)
                kb.boss(k, [(-0.2, 22.45), (0, 21.85), (0.2, 22.45)], 0.16)
                for t in (-1, 1):
                    kb.stroke(k, [(t * 0.3, 22.75), (t * 0.55, 22.6), (t * 0.42, 22.3)], 0.1, 0.14)
    with k.at(*c, 0, yaw=out + 90), k.at(0, -4.35 * s, 0):         # dormer of stone, with scrolls at its foot, nearly over the wall below
        half = [(2.05, TOP - 0.02), (2.0, 18.85), (1.5, 19.15), (1.15, 19.8), (1.05, 20.6), (1.2, 21.0), (1.25, 21.45), (0.8, 21.65), (0.55, 22.2), (0, 22.4)]
        o, back = [(-a * s, b) for a, b in half[:0:-1]][1:] + [(-half[0][0] * s, half[0][1])] + [(a * s, b) for a, b in half], 1.7 * s
        with k.use("trim"):
            win = arched(0, 18.5, 1.08 * s, 1.75)
            if k.lod < 2:
                k.wall(1, 1, [win], 0.25, outline=Polygon(o), glass="glass", reveal="trim")
                s8.frame(k, win, 0.2, 0.12)
                s14.moulding(k, [(-1.25 * s, 21.4), (-0.8 * s, 21.62), (-0.55 * s, 22.15), (0, 22.36), (0.55 * s, 22.15), (0.8 * s, 21.62), (1.25 * s, 21.4)], [(0, 0), (0.28, 0.08), (0.28, 0.2), (0, 0.24)])
                for (x0, z0), (x1, z1) in zip(half, half[1:]):
                    x0, x1 = x0 * s, x1 * s
                    k.face([(x0, 0, z0), (x0, back, z0), (x1, back, z1), (x1, 0, z1)]); k.face([(-x0, back, z0), (-x0, 0, z0), (-x1, 0, z1), (-x1, back, z1)])
                if k.lod == 0:
                    for t in (-1, 1):
                        s8.relief(k, Polygon(s4.circle(t * 1.62 * s, 18.75, 0.42 * s, 10)), 0.22)
                        s8.relief(k, shapely.box(*sorted((t * 0.74 * s, t * 0.98 * s))[:1], 18.4, *sorted((t * 0.74 * s, t * 0.98 * s))[1:], 21.2), 0.1)
                    s8.relief(k, Polygon(s4.circle(0, 21.1, 0.42 * s, 9)), 0.16)
                with k.at(0, back, 0, yaw=180):
                    s14.sheet(k, [(-a, b) for a, b in o][::-1], 0.0)
                with k.use("lead"):
                    k.lathe([(0.1, 22.3), (0.32, 22.75), (0.12, 23.05), (0.02, 23.4)], 6, 0, 0.3)
            else:
                s14.sheet(k, o, 0.0)
                with k.at(yaw=180):
                    s14.sheet(k, [(-a, b) for a, b in o][::-1], 0.0)
                with k.use("glass"):
                    k.face([(-0.52, -0.04, 18.5), (0.52, -0.04, 18.5), (0.52, -0.04, 20.2), (-0.52, -0.04, 20.2)])


def roof(k):
    """Main cornice, steep metal roof with small round dormers, flat top round the court."""
    front = [BACK_L, *RING[:12], BACK_R]
    with k.use("trim"):
        kb.eaves(k, front, OUT, TOP - CORN, CORN)
        kb.capping(k, front, OUT, TOP, mat="lead")
        if k.lod == 0:
            for a, b in zip(front[:-1], front[1:]):
                n = max(1, round(math.dist(a, b) / 0.8))
                with k.along(a, b) as L:
                    for i in range(n):
                        x = L * (i + 0.5) / n
                        s8.block(k, x - 0.14, x + 0.14, CORN + 0.18, CORN + 0.45, 0.68)
        k.flat([*[(p[0], p[1]) for p in RING]], TOP - 0.02)        # floor behind the cornice
    if k.lod < 2:
        with k.use("trim"):
            for a, b, m in ((LEFT[-1], RIGHT[0], 6), (BACK_L, LEFT[0], 8), (RIGHT[-1], BACK_R, 8)):
                with k.along(a, b) as L:
                    k.box(L, 0.3, 0.45, L / 2, 0.35, TOP - 0.05)
                    for i in range(m + 1):
                        x = 0.7 + (L - 1.4) * i / m
                        k.box(0.8, 0.5, 0.85, x, 0.35, TOP - 0.05)
                        if k.lod == 0 and i % 2 == 0:
                            with k.use("lead"):
                                s8.urn(k, 1.3, x, 0.35, TOP + 0.8, 6)
    foot = [(-20.9, 18.9), (-18.7, -15.9), (-14.6, -19.7), (12.8, -18.8), (15.9, -15.6), (24.9, 18.1)]
    top = [(-18.0, 18.9), (-15.7, -15.0), (-13.2, -16.6), (11.8, -15.8), (13.2, -14.4), (22.0, 18.1)]
    with k.use("roof"):
        for i in range(5):
            k.face([(*foot[i], TOP), (*foot[i + 1], TOP), (*top[i + 1], EDGE), (*top[i], EDGE)])
        if k.lod < 2:                                              # behind the parapet the slope is a grille for the air of the machines
            with k.use("louvre"), k.at(0, 0, 0):
                t = 0.16
                for i in range(5):
                    low = [np.array([*foot[i], TOP]), np.array([*foot[i + 1], TOP])]
                    high = [low[0] + t * (np.array([*top[i], EDGE]) - low[0]), low[1] + t * (np.array([*top[i + 1], EDGE]) - low[1])]
                    d = np.cross(low[1] - low[0], high[0] - low[0]); d = d / np.linalg.norm(d) * 0.05
                    w, h = np.linalg.norm(low[1] - low[0]), np.linalg.norm(high[0] - low[0])
                    k.mesh(np.array([low[0], low[1], high[1], high[0]]) + d, [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [w, 0], [w, h], [0, h]])
        deck = Polygon(top, [COURT])
        k.flat(deck, EDGE) if k.lod < 2 else k.flat(top, EDGE)
        k.face([(*foot[5], TOP), (*foot[0], TOP), (*top[0], EDGE), (*top[5], EDGE)])
    with k.use("lead"):
        if k.lod < 2:
            for a, b in ((top[2], top[3]), (top[0], top[1]), (top[4], top[5])):
                with k.along(a, b) as L:
                    s8.strip(k, L, L / 2, EDGE - 0.52, 0.5, 0.3)
                    if k.lod == 0:                                 # row of small rings under the moulding
                        with k.use("rings"), k.at(0, -0.13, EDGE - 0.86):
                            k.mesh([[0, 0, 0], [L, 0, 0], [L, 0.06, 0.34], [0, 0.06, 0.34]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, 0.34], [0, 0.34]])
                    for i in range(int(L / 2.2) + 1):
                        k.lathe([(0.09, EDGE), (0.14, EDGE + 0.4), (0.03, EDGE + 0.8)], 4, 0.4 + (L - 0.8) * i / max(1, int(L / 2.2)), 0.3)
                    if k.lod == 0:                                 # round openings in the slope
                        for i in range(4):
                            x = L * (i + 0.5) / 4
                            with k.at(x, -1.5, 22.2):
                                s8.relief(k, Polygon(kb.oval(0, 0, 0.58, 0.66, 12)), 0.35)
                                kb.stroke(k, kb.oval(0, 0, 0.6, 0.7, 12) + [(0.6, 0)], 0.13, 0.16, -0.34, (1, 1, 1))
                                for s in (-1, 1):
                                    kb.stroke(k, [(s * 0.5, 0.55), (s * 0.95, 0.45), (s * 0.85, 0.0), (s * 1.05, -0.55), (s * 0.6, -0.7)], 0.13, 0.2, -0.15)
                                kb.boss(k, [(-0.3, 0.7), (0.3, 0.7), (0, 1.25)], 0.2, -0.3)
                                with k.use("iron"):
                                    s14.sheet(k, Polygon(kb.oval(0, 0, 0.5, 0.6, 10)), -0.36)
                        with k.use("iron"):                        # cresting of iron lilies on the edge
                            n = int(L / 0.62)
                            for i in range(n):
                                x, z = 0.4 + (L - 0.8) * i / (n - 1), EDGE
                                f = [(x - 0.16, 0.1, z + 0.22), (x, 0.1, z), (x + 0.16, 0.1, z + 0.22), (x, 0.1, z + 0.62)]
                                k.face(f); k.face(f[::-1])
    if k.lod < 2:                                                  # court
        for a, b in zip(COURT, COURT[1:] + COURT[:1]):
            with k.along(a, b) as L:
                n = round(L / 3.2)
                openings(k, [rect(L * (i + 0.5) / n, z, 1.15, h) for i in range(n) for z, h in zip(SILL, TALL)] if k.lod == 0 else [], shapely.box(0, FOOT + 1, L, EDGE))
        with k.use("stone"):
            k.flat(shapely.geometry.polygon.orient(Polygon(COURT)), -0.6)


def mast(k):
    """Flag on the roof behind the gable of the south-east front."""
    with k.use("lead"):
        k.beam((-2.5, -13.5, EDGE), (-2.5, -13.5, 32.2), 0.11 if k.lod < 2 else 0.2)
    with k.at(-2.5, -13.5, 0, yaw=200):
        flag(k, 0.06, 0, 30.0, 2.9, 2.0, 0.25)


def gable(k):
    """Curved stone gable over the door of the south-east front."""
    p, q = LEFT[-1], RIGHT[0]
    with k.along(p, q) as L:
        x = L / 2
        o = [(-4.3, TOP), (4.3, TOP), (4.2, 19.7), (3.4, 20.0), (2.6, 20.1), (1.9, 20.8), (1.6, 21.9), (0.9, 22.3), (0.5, 22.8), (-0.5, 22.8), (-0.9, 22.3), (-1.6, 21.9), (-1.9, 20.8), (-2.6, 20.1), (-3.4, 20.0), (-4.2, 19.7)]
        o = Polygon([(x + a, b) for a, b in o])
        with k.at(0, -0.35, 0), k.use("trim"):
            s8.relief(k, o, 0.25)
            with k.at(0, 0, 0, yaw=180):
                s8.relief(k, shapely.affinity.scale(o, -1, 1, origin=(0, 0)), 0.5)
            if k.lod == 0:
                with k.at(0, -0.25, 0):
                    kb.shield(k, x, 21.2, 0.95)
                for s in (-1, 1):
                    kb.stroke(k, kb.scroll(x + s * 3.55, 19.45, 0.62, 1.4, 90, -s, (x + s * 2.2, 20.2), 12), 0.14, 0.24, -0.25)
                    kb.stroke(k, [(x + s * 1.35, 22.0), (x + s * 1.75, 21.3), (x + s * 1.65, 20.5), (x + s * 2.1, 19.6)], 0.16, 0.22, -0.25)
                    kb.palmette(k, x + s * 2.6, 18.6, 0.8, 0.16, 4, -0.25, 120)


def build(k):
    materials(k)
    kb.calm_walls(k)
    front = math.dist(LEFT[-1], RIGHT[0])
    corner(k, LEFT, A, RA)
    corner(k, RIGHT, B, RB)
    mid = front / 2
    side(k, LEFT[-1], RIGHT[0], [mid - 9.0, mid - 4.5, mid, mid + 4.5, mid + 9.0], x_door=mid, strips=(mid - 11.9, mid + 11.9))
    L = math.dist(BACK_L, LEFT[0])
    axes = [L - t for t in (3.95, 7.0, 11.7, 14.85, 18.15, 21.45, 24.6, 29.3, 32.3)]
    side(k, BACK_L, LEFT[0], axes, x_door=axes[4], strips=(L - 1.2, L - 9.35, L - 26.95), columns=False)
    L = math.dist(RIGHT[-1], BACK_R)
    axes = [t for t in (3.95, 7.0, 11.7, 14.85, 18.15, 21.45, 24.6, 29.3, 32.3)]
    side(k, RIGHT[-1], BACK_R, axes, strips=(1.2, 9.35, 26.95), rich=False)
    with k.use("wall"), k.along(BACK_R, BACK_L) as L:              # wall to the neighbour
        s14.sheet(k, shapely.box(0, FOOT, L, TOP), 0.0)
    roof(k)
    gable(k)
    mast(k)
    dome(k, A, RA, 225.0); dome(k, B, RB, 315.0)
    k.lamp(-0.9 - 2.6, -21.3, 2.4, 8); k.lamp(-0.9 + 2.6, -21.3, 2.4, 8)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(900, 700), views=[
            ((-30, -43.9, 0.7), (-6, -18, 11), 54), ((-1, -48, 1), (-1, -20, 11), 55), ((-55, -5, 2), (-20, 0, 10), 55),
            ((-45, -50, 45), (-3, -3, 12), 42), ((50, -40, 40), (5, 0, 12), 45), ((-28, -30, 14), (-15, -17, 19), 45)])
    else:
        s8.export("red_cross_headquarters", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r17222009"], rays=(56, 32, 24),
                  info={"name": "Vöröskereszt-székház (Red Cross headquarters)", "year": "1903, rebuilt 2025", "architect": "Alajos Hauszmann, Sándor Hültl"})
