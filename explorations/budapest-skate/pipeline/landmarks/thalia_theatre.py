"""Thalia Theatre, Nagymezo utca 22-24: a theatre under a block of flats, opposite the Operetta Theatre. Two high storeys of dark green marble with a round-arched window in green bronze and a round canopy of glass with a figure on a pole;
above a wide cornice with coffers two loggias between two bays, on the bays little towers with Ionic pilasters, columns and gables, and a dentilled gable with a white relief in the middle.

Origin: middle of the front; -y looks to Nagymezo utca (north-east, 48.7 degrees); z = 0 is the terrain there.
Measured in the photograph "Thalia Szinhaz (Budapest), 2017" from twelve pairs of points left and right of the axis, and brought to scale by two known heights: the upper edge of the marble and the distance of the storeys, which the photograph
of the neighbour number 26 shows beside a front of known width. Heights are good to about 0.3 m, places along the front to about 0.1 m.
Guessed: depth of the bays (1.2 m), of the loggias (1.7 m) and of the cornice, the whole back. The name on the canopy and the posters of today belong to the layer of signs; the boards for posters are plain.

    python landmarks/thalia_theatre.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect, arched
from kit.kit import preview
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d
import shared_known_quarter_street as st

E, N, FRONT = 1474.51, 646.35, 48.71
W = 12.02                                      # half width of the front
MARBLE, FLATS = 10.8, 12.5                     # top of the marble, top of the wide cornice
EAVE = 25.35
LOGGIA, BACK = -0.9, 0.85                      # front and back wall of the loggias (y)
BAY = [(3.95, 0.4), (3.95, -1.2), (6.95, -1.2), (7.85, 0.0)]                                # bay on the right, seen from above
AXES = (5.02, 5.655, 6.29)                     # its three narrow windows
OUTER = 9.55                                   # axis of the windows at both ends
BOX = s8.box_poly
PAINT = "#dfddd6"


def materials(k):
    d.flag_colours(k)
    k.material("plaster", "#b69b82", pattern="ashlar", size=(1.5, 0.62), color2="#9d856e", color3="#baa48b", vary=0.05, line=0.008, strength=0.5)
    k.material("trim", "#b2977f", vary=0.06)
    k.material("relief", "#bdbcb5", vary=0.07)
    k.material("marble", "#46524f", rough=0.35, pattern="ashlar", size=(1.5, 0.75), color2="#2a3331", color3="#6c7873", vary=0.22, line=0.008)
    k.material("bronze", "#24504f", rough=0.45, metal=0.2, vary=0.1)
    k.material("pale", "#a3968a", rough=0.5, pattern="ashlar", size=(2.1, 1.3), color2="#8b7f74", vary=0.06, line=0.006)
    k.material("socle", "#8f8474", pattern="ashlar", size=(1.6, 0.8), vary=0.08)
    d.glass(k, "glass", "#2c343b", PAINT, size=(0.55, 0.75), line=0.08, lit=0.45)
    d.glass(k, "hallglass", "#39454b", "#23302f", size=(0.98, 0.78), line=0.07, lit=0.85)
    k.material("frame", PAINT, rough=0.5, vary=0.03)
    k.material("steel", "#1f2b2a", rough=0.5, metal=0.2)
    k.material("blind", "#d3d2cc", pattern="planks", size=(3.0, 0.06), color2="#b9b8b2", vary=0.03, line=0.008)
    k.material("rail", "#22211f", rough=0.5, metal=0.3, pattern="lattice", size=(0.5, 0.8), line=0.03, scrolls=True)
    k.material("iron", "#22211f", rough=0.5, metal=0.3)
    k.material("canopy", "#16573a", rough=0.15, pattern="ashlar", size=(0.24, 2.0), color2="#0f3f2b", color3="#2a7a53", vary=0.2, line=0.006)
    k.material("dome", "#a9b6b8", rough=0.15, kind="glass", pattern="panes", size=(0.45, 2.0), color2="#5d6a6a", line=0.04)
    k.material("glow", "#e9dfc4", kind="light", lit=0.5)
    k.material("foyer", "#2a2522", rough=0.1, kind="window", lit=1.0, inside="hall", **d.NO_BARS)
    k.material("case", "#c4c2ba", rough=0.3, kind="window", lit=0.9, **d.NO_BARS)
    k.material("paper1", "#c4c1b8", rough=0.6, pattern="bands", size=(0.1, 0.035), color2="#a19e97", vary=0.04)                         # posters of no play in particular: lines of writing, pictures in blocks of colour
    for name, colours in (("paper2", ("#7e3331", "#5b2827", "#a3604a")), ("paper3", ("#46506f", "#333a52", "#8b7f86")), ("paper4", ("#9a7b3e", "#7d5f31", "#a8553c"))):
        k.material(name, colours[0], rough=0.6, pattern="ashlar", size=(0.62, 0.48), color2=colours[1], color3=colours[2], vary=0.18, line=0.004)
    k.material("awning", "#3f6b55", pattern="bands", size=(0.14, 0.14), color2="#cfcbbd", rough=0.9)
    k.material("coffer", "#a3876b", pattern="diamond", size=(0.62, 0.62), color2="#8f745a", color3="#6f5943", vary=0.05)
    k.material("green_sheet", "#4f7d6d", rough=0.5, metal=0.2)
    k.material("dark", "#17181a", rough=0.9)
    st.common(k, "#b5a28a")


def sash(k, o, y, posts=(1 / 3, 2 / 3), rails=(0.68,), whole=True):
    h = o[0].bounds[3] - o[0].bounds[1]
    d.casement(k, o, y, "frame", posts, tuple((u * h, 0.07) for u in rails), w=0.07, bar=0.06, out=0.06, whole_head=whole, sides=False)


def ornament(k, x, z, w, h, kind):
    """White relief in a field: 0 wreath with garlands, 1 tall vase with leaves, 2 oval, 3 rosette."""
    with k.use("relief"):
        s8.relief(k, BOX(x - w / 2, z, x + w / 2, z + h), 0.05)
        if k.lod:
            return
        c = z + h / 2
        with k.at(0, -0.05):
            if kind == 0:
                q.oval_ring(k, x, c, h * 0.24, h * 0.24, 0.06, 0.07, 9); d.boss(k, x, c, h * 0.15, h * 0.17, 0.07, n=7)
                for s in (-1, 1):
                    d.vine(k, [(x + s * h * 0.32, c + h * 0.2), (x + s * w * 0.3, c - h * 0.1), (x + s * w * 0.42, c + h * 0.16)], 0.13, 0.06, taper=0.6)
                    d.vine(k, d.spiral(x + s * w * 0.3, c - h * 0.25, h * 0.15, 0.03, 90, 90 + s * 380, 8), 0.05, 0.05); d.boss(k, x + s * w * 0.43, c - h * 0.1, 0.05, h * 0.3, 0.05, n=5)
            elif kind == 1:
                d.boss(k, x, c - h * 0.05, w * 0.2, w * 0.24, 0.08, n=7)
                for dz, r in ((-0.34, 0.3), (-0.2, 0.26), (0.14, 0.3), (0.32, 0.22)):
                    for s in (-1, 1):
                        d.vine(k, [(x, c + h * (dz - 0.06)), (x + s * w * r * 0.7, c + h * dz), (x + s * w * r, c + h * (dz + 0.07))], 0.1, 0.06, taper=0.5)
            elif kind == 2:
                q.oval_ring(k, x, c, w * 0.32, h * 0.4, 0.05, 0.06, 12); d.boss(k, x, c, w * 0.12, h * 0.16, 0.06, n=7)
                d.shell(k, x, c, h * 0.34, 0.04, n=8, a0=0, a1=360)
            else:
                q.oval_ring(k, x, c, w * 0.3, w * 0.3, w * 0.13, 0.06, 9); d.boss(k, x, c, w * 0.2, w * 0.2, 0.07, n=7)


# ---- the two storeys of the theatre -------------------------------------------------------------------------------------------------------

def banner(k, x, z0, z1, w, mats):
    """Board for a poster: three fields."""
    h = z1 - z0
    for (a, b), m in zip(((0, 0.36), (0.36, 0.78), (0.78, 1)), mats):
        with k.use(m), k.at(0, -0.12):
            k.face([(x - w / 2, 0, z0 + h * a), (x + w / 2, 0, z0 + h * a), (x + w / 2, 0, z0 + h * b), (x - w / 2, 0, z0 + h * b)])


def hall(k):
    """Marble front with the arched window over the entrance, two high windows at each side, shops."""
    n = 14 if k.lod == 0 else 6
    arch = Polygon(q.arch_line(0, 6.35, 7.3, 2.1, n))
    door = BOX(-2.35, 0.0, 2.35, 3.85)
    high, low, shop = BOX(4.28, 6.42, 7.46, 10.35), BOX(4.28, 4.15, 7.46, 5.62), BOX(4.28, 0.42, 7.46, 2.75)
    end, endshop = BOX(8.75, 5.85, 10.6, 9.3), BOX(8.75, 0.42, 10.6, 2.75)
    if k.lod == 2:
        with k.use("marble"):
            k.face([(-W, 0, -1.5), (W, 0, -1.5), (W, 0, MARBLE), (-W, 0, MARBLE)])
        with k.use("bronze"):
            k.face([(-2.78, -0.05, 0), (2.78, -0.05, 0), (2.78, -0.05, 10.2), (-2.78, -0.05, 10.2)])
        with k.use("hallglass_far"):
            q.plane(k, arch, -0.1)
        for s in (-1, 1):
            q.panes(k, [(s * 5.87, 6.42, 3.18, 3.93), (s * 9.67, 5.85, 1.85, 3.45)], -0.05, "hallglass_far"); q.panes(k, [(s * 5.87, 0.42, 3.18, 2.33), (s * 9.67, 0.42, 1.85, 2.33)], -0.05, "foyer")
            banner(k, s * 3.5, 2.6, 7.2, 1.15, ("paper1", "paper3", "paper1")); banner(k, s * 8.12, 3.0, 7.0, 0.9, ("paper2", "paper1", "paper4"))
        q.panes(k, [(0, 0, 4.7, 3.8)], -0.1, "foyer"); q.panes(k, [(0, 3.9, 4.2, 2.4)], -0.1, "pale")
        return
    sides = [(p if s > 0 else shapely.affinity.scale(p, -1, 1, origin=(0, 0)), "open") for s in (-1, 1) for p in (high, low, shop, end, endshop)]
    with k.use("marble"):
        k.wall(1, 1, [(BOX(-2.78, 0.0, 2.78, 10.2), "open"), *sides], 0.3, outline=BOX(-W, -1.5, W, MARBLE), reveal="bronze")
    with k.use("bronze"):                                              # sheet of bronze round the arched window
        k.wall(1, 1, [(arch.union(BOX(-2.1, 0.0, 2.1, 6.4)), "open")], 0.25, outline=BOX(-2.78, 0.0, 2.78, 10.2))
        for r, out in ((2.2, 0.16), (2.34, 0.22), (2.48, 0.12)):
            q.moulding(k, q.arch_line(0, 0.4, 7.3, r, n), [(-0.07, 0.0), (-0.04, out), (0.04, out), (0.07, 0.0)])
        if k.lod == 0:
            s8.strip(k, 5.56, 0, 10.02, 0.16, 0.14)
            for s in (-1, 1):
                d.beads(k, [(s * 2.68, 0.6), (s * 2.68, 9.9)], 0.3, 0.045, 0.05, n=4)
                for i in range(7):
                    t = math.radians(60 * i)
                    d.boss(k, s * 2.28 + (0.15 * math.cos(t) if i < 6 else 0), 9.62 + (0.15 * math.sin(t) if i < 6 else 0), 0.07, 0.07, 0.06, n=6)
    with k.at(0, 0.25):
        glass = d.pane(k, "hallglass")
        with k.use(glass):
            k.mesh([(x, 0, z) for x, z in list(arch.exterior.coords)[:-1]], [[0, i, i + 1] for i in range(1, len(arch.exterior.coords) - 2)], uv=list(arch.exterior.coords)[:-1], aux=k.rng.random())
        with k.use("pale"):
            k.face([(-2.1, 0, 3.9), (2.1, 0, 3.9), (2.1, 0, 6.35), (-2.1, 0, 6.35)])
        with k.use("foyer"):
            k.mesh([(-2.1, 0.3, 0), (2.1, 0.3, 0), (2.1, 0.3, 3.9), (-2.1, 0.3, 3.9)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (4.2, 0), (4.2, 3.9), (0, 3.9)], aux=k.rng.random())
        with k.use("dark"):
            k.flat(BOX(-2.1, 0.0, 2.1, 0.3), 0.03)
        if k.lod == 0:
            bars = [BOX(x, 6.35, x + 0.07, 9.5) for x in (-1.03, -0.36, 0.29, 0.96)] + [BOX(-2.2, z, 2.2, z + 0.06) for z in (6.85, 7.55, 8.35)]
            d.lattice(k, arch, arch.buffer(-0.08).difference(shapely.union_all(bars)), 0.0, 0.1, "steel")
            d.lattice(k, BOX(-2.1, 0, 2.1, 3.9), shapely.union_all([BOX(-2.04 + 0.825 * i, 0.12, -2.04 + 0.825 * i + 0.75, 2.4) for i in range(5)] + [BOX(-2.04 + 0.825 * i, 2.5, -2.04 + 0.825 * i + 0.75, 3.8) for i in range(5)]), 0.28, 0.08, "steel")
    for s in k.mirrored("x"):
        for w, mat, cols, rows in ((high, glass, 3, 5), (low, glass, 5, 3), (end, glass, 2, 4)):
            x0, z0, x1, z1 = w.bounds
            with k.at(0, 0.3):
                with k.use(mat):
                    for i in range(cols if k.lod == 0 and cols < 5 else 1):
                        m = cols if k.lod == 0 and cols < 5 else 1; a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m
                        k.mesh([(a, 0, z0), (b, 0, z0), (b, 0, z1), (a, 0, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(a, z0), (b, z0), (b, z1), (a, z1)], aux=k.rng.random())
                if k.lod == 0:
                    L, H = x1 - x0, z1 - z0
                    d.lattice(k, w, shapely.union_all([BOX(x0 + L * i / cols + 0.045, z0 + H * j / rows + 0.035, x0 + L * (i + 1) / cols - 0.045, z0 + H * (j + 1) / rows - 0.035) for i in range(cols) for j in range(rows)]), 0.0, 0.08, "steel")
        for w in (shop, endshop):
            x0, z0, x1, z1 = w.bounds
            with k.at(0, 0.3), k.use("foyer"):
                k.mesh([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(x0, z0), (x1, z0), (x1, z1), (x0, z1)], aux=k.rng.random())
            if k.lod == 0:
                with k.at(0, 0.3):
                    n_ = 3 if x1 - x0 > 2 else 2; L = (x1 - x0) / n_
                    d.lattice(k, w, shapely.union_all([BOX(x0 + L * i + 0.06, z0 + 0.1, x0 + L * (i + 1) - 0.06, z1 - 0.12) for i in range(n_)]), 0.0, 0.12, "bronze")
        with k.use("bronze"):                                          # posts of bronze beside the windows, sills
            for x in (4.2, 7.54):
                s8.block(k, x - 0.08, x + 0.08, 0.42, 10.4, 0.09)
            s8.block(k, 4.12, 7.62, 10.35, 10.5, 0.1); s8.block(k, 4.12, 7.62, 5.62, 5.68, 0.12); s8.block(k, 4.12, 7.62, 2.75, 3.08, 0.14)
        with k.use("paper1" if s > 0 else "paper4"):
            s8.block(k, 4.35, 7.4, 5.7, 6.34, 0.1)
        with k.use("paper3" if s > 0 else "bronze"):
            s8.block(k, 4.35, 7.4, 3.12, 3.62, 0.1)
        if k.lod == 0:
            with k.use("rail"):
                pts = [(4.3, -0.32, 3.72), (7.44, -0.32, 3.72), (7.44, -0.32, 4.34), (4.3, -0.32, 4.34)]; uv = [(0, 0), (3.5, 0), (3.5, 0.62), (0, 0.62)]
                k.face(pts, uv=uv); k.face(pts[::-1], uv=uv[::-1])
            with k.use("iron"):
                k.box(3.2, 0.34, 0.06, 5.87, -0.17, 3.68, bottom=True); k.beam((4.3, -0.32, 4.36), (7.44, -0.32, 4.36), 0.04)
        banner(k, 3.5, 2.6, 7.2, 1.15, ("paper1", "paper3" if s < 0 else "paper2", "paper1")); banner(k, 8.12, 3.0, 7.0, 0.9, ("paper2", "paper1", "paper1") if s < 0 else ("paper3", "paper1", "paper1"))
        with k.use("dark"):                                            # case with the programme
            s8.block(k, 3.14, 3.86, 0.85, 2.25, 0.1)
        with k.use("case"), k.at(0, -0.105):
            k.mesh([(3.2, 0, 0.91), (3.8, 0, 0.91), (3.8, 0, 2.19), (3.2, 0, 2.19)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (0.6, 0), (0.6, 1.3), (0, 1.3)], aux=k.rng.random())
        with k.use("socle"):
            for a, b in ((2.35, 4.2), (4.2, 7.6), (7.6, 8.75), (8.75, W)):
                s8.block(k, a, b, -1.0, 0.42, 0.07)


def canopy(k):
    """Round canopy over the entrance: a lip of green glass, a shallow dome of glass, a figure with a wreath on a pole."""
    x, y, r = 0.0, -2.6, 2.85
    n = 32 if k.lod == 0 else 12 if k.lod == 1 else 8
    with k.nocollide():
        with k.use("canopy"):
            k.lathe([(r, 4.02), (r + 0.03, 4.1), (r + 0.03, 4.68), (r, 4.75)], n if k.lod < 2 else 24, x, y)
        with k.use("bronze"):
            k.lathe([(0.0, 4.9), (1.4, 4.92), (r - 0.3, 4.84), (r, 4.75)][::-1], n if k.lod < 2 else 24, x, y)
            k.lathe([(0.0, 4.1), (r, 4.04)], n if k.lod < 2 else 24, x, y)
            if k.lod == 0:
                k.lathe([(r + 0.02, 4.02), (r + 0.06, 4.06), (r + 0.02, 4.1)], n, x, y); k.lathe([(r + 0.02, 4.66), (r + 0.07, 4.71), (r + 0.02, 4.77)], n, x, y)
        if k.lod < 2:
            with k.use("dome"):
                k.lathe([(1.42, 4.92), (1.3, 5.1), (0.95, 5.28), (0.45, 5.38), (0.0, 5.42)], 20, x, y)
            with k.use("bronze"):
                k.tube([(x, y, 5.38), (x, y, 6.55)], 0.06, 6)
        if k.lod == 0:
            with k.use("glow"):
                for i in range(8):
                    t = math.radians(45 * i + 22)
                    k.flat(Polygon([(x + 1.7 * math.cos(t) + 0.16 * math.cos(u), y + 1.7 * math.sin(t) + 0.16 * math.sin(u)) for u in np.radians(np.arange(0, 360, 60))]), 4.035, up=False)
            with k.use("bronze"):
                raised = d.limb((0.16, 0.0, 1.38, 0.06), (0.22, -0.05, 1.66, 0.05), (0.2, -0.07, 1.96, 0.04)); hanging = d.limb((-0.16, 0.0, 1.38, 0.06), (-0.28, -0.05, 1.16, 0.05), (-0.22, -0.16, 0.98, 0.04))
                d.person(k, [*d.BUST, *d.head(0.0, -0.02, 1.66), *d.robe(0.0, 0.0), *raised, *hanging], 1.25, x, y, 6.5, tris=420, res=0.05)
                k.tube([(x + 0.16 + 0.14 * math.cos(t), y - 0.05, 8.02 + 0.14 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)], 0.025, 4, caps=False)
        for a, b, bands in ((4.35, 3.95, ("red",)), (4.5, 4.55, ("red", "white", "green")), (4.65, 5.15, ("blue",))):                # flags on one bracket, right of the canopy
            d.flag(k, (a, -0.1, 3.35), (b, -1.25, 5.0), bands, wide=0.9, pole="bronze")
    for i in range(3):
        k.lamp(x + (i - 1) * 1.5, y, 3.9, 9)


# ---- the flats -----------------------------------------------------------------------------------------------------------------------------

def wide_cornice(k):
    """Cornice over the marble: a soffit with coffers, teeth, a band with a key pattern; it follows the bays and the small balconies at the ends."""
    line = [(-W, -0.45), (-11.0, -0.95), (-8.2, -0.95), (-7.75, -1.75), (7.75, -1.75), (8.2, -0.95), (11.0, -0.95), (W, -0.45)]
    if k.lod == 2:
        with k.use("trim"):
            k.face([(-W, -1.2, 11.5), (W, -1.2, 11.5), (W, -1.2, FLATS), (-W, -1.2, FLATS)]); k.face([(-W, 0, MARBLE), (W, 0, MARBLE), (W, -1.2, 11.5), (-W, -1.2, 11.5)]); k.face([(-W, -1.2, FLATS), (W, -1.2, FLATS), (W, 0.1, FLATS), (-W, 0.1, FLATS)])
        return
    with k.use("trim"):
        k.sweep([(-0.3, 11.5), (-0.1, 11.52), (0.0, 11.62), (0.0, 12.1), (0.1, 12.2), (0.1, 12.42), (0.16, 12.46), (0.16, FLATS), (-1.9, FLATS)], line)
        k.sweep([(0.0, MARBLE - 0.1), (0.16, MARBLE - 0.05), (0.2, 11.1), (0.42, 11.35), (0.46, 11.5)], [(-W, 0), (W, 0)])
        if k.lod == 0:
            s8.dentils(k, line, 0.22, 0.1, 0.09, 0.14, 11.94)
    with k.use("coffer"):
        k.flat(Polygon([*[(x, y + 0.25) for x, y in line], (W, 0.0), (-W, 0.0)]), 11.5, up=False)


def star_rail(k, x0, x1, z, y, n):
    """Parapet of plaster with openings in the form of a star."""
    h = 0.76
    with k.at(0, y), k.use("trim"):
        k.box(x1 - x0, 0.2, 0.1, (x0 + x1) / 2, 0.1, z + h - 0.1, bottom=True)
        L = (x1 - x0) / n
        if k.lod:
            k.box(x1 - x0, 0.14, h - 0.1, (x0 + x1) / 2, 0.1, z)
            return
        for i in range(n):
            a, b = x0 + L * i + 0.12, x0 + L * (i + 1) - 0.12
            k.box(0.24, 0.18, h - 0.1, x0 + L * i, 0.1, z)
            c, m = (a + b) / 2, z + (h - 0.1) / 2
            for p, r in (((a, z), (b, z + h - 0.1)), ((a, z + h - 0.1), (b, z)), ((a, m), (b, m)), ((c, z), (c, z + h - 0.1))):
                k.beam((p[0], 0.1, p[1]), (r[0], 0.1, r[1]), 0.08, 0.1, up=(0, 1, 0), caps=False)
        k.box(0.24, 0.18, h - 0.1, x1, 0.1, z)


def loggias(k):
    """Two open halls one above the other between the bays, a column in the middle, and the balustrade of the terrace on top."""
    ops = [[rect(s * 1.7, 13.35, 1.95, 1.85) for s in (-1, 1)], [rect(s * 1.7, 15.85, 1.85, 2.5) for s in (-1, 1)], [rect(s * 1.7, 19.3, 1.9, 2.3) for s in (-1, 1)]]
    with k.at(0, BACK):
        with k.use("plaster"):
            s8.wall(k, 7.9, 19.2 - FLATS, ops[0] + ops[1], 0.2, -3.95, FLATS, glass=d.pane(k, "glass"))
        if k.lod < 2:
            for o in ops[0] + ops[1]:
                sash(k, o, 0.2)
                if o[0].bounds[1] > 15 and o[0].centroid.x < 0:
                    with k.use("blind"), k.at(0, 0.16):
                        x0, z0, x1, z1 = o[0].bounds; q.plane(k, BOX(x0, z0 + 0.9, x1, z1))
    with k.use("trim"):
        for z0, z1 in ((15.47, 15.76), (18.5, 19.2)):
            k.box(7.9, BACK - LOGGIA, z1 - z0, 0, (BACK + LOGGIA) / 2, z0, bottom=True)
        if k.lod < 2:
            for s in k.mirrored("x"):
                k.face([(3.37, LOGGIA, FLATS), (3.37, BACK, FLATS), (3.37, BACK, 18.5), (3.37, LOGGIA, 18.5)][::-1])
                with k.at(0, LOGGIA):                                  # slab edges over the openings, slightly arched
                    hole = Polygon([(0.45, 17.9), *[(0.45 + 2.92 * t, 17.98 + 0.34 * math.sin(math.pi * t) ** 0.6) for t in np.linspace(0, 1, 9 if k.lod == 0 else 4)], (3.37, 17.9)])
                    s8.relief(k, BOX(0.3, 17.9, 3.42, 18.55).difference(hole), 0.02, y=0.0)
    with k.at(0, LOGGIA):
        with k.use("plaster"):
            for s in k.mirrored("x"):
                k.box(0.6, 0.5, 19.2 - FLATS, 3.66, 0.25, FLATS)
            k.box(0.96, 0.6, 15.5 - FLATS, 0, 0.3, FLATS)
            k.box(0.84, 0.6, 0.95, 0, 0.3, 15.76)
        with k.use("trim"):
            if k.lod < 2:
                k.box(1.0, 0.68, 0.1, 0, 0.3, 16.7, bottom=True)
                k.lathe([(0.36, 16.8), (0.3, 16.88), (0.31, 17.2), (0.28, 17.86), (0.33, 17.9), (0.3, 17.96), (0.44, 18.12)], 14, 0, 0.3)
                k.box(0.92, 0.7, 0.14, 0, 0.3, 18.12, bottom=True); k.box(0.8, 0.6, 0.3, 0, 0.3, 18.25)
                for s in k.mirrored("x"):
                    k.box(0.72, 0.6, 0.1, 3.66, 0.26, 16.7, bottom=True); k.box(0.72, 0.6, 0.14, 3.66, 0.26, 18.1, bottom=True)
            k.sweep([(0.0, 18.5), (0.06, 18.55), (0.08, 18.75), (0.22, 18.85), (0.24, 19.0), (0.36, 19.1), (0.36, 19.2), (-0.2, 19.2)], [(-3.95, 0), (3.95, 0)])
            if k.lod == 0:
                s8.dentils(k, [(-3.9, -0.06), (3.9, -0.06)], 0.16, 0.08, 0.06, 0.1, 18.72)
        for s in k.mirrored("x"):
            star_rail(k, 0.5, 3.34, FLATS, 0.0, 3)
            if k.lod < 2:
                with k.use("rail"):
                    pts = [(0.44, 0.06, 15.8), (3.36, 0.06, 15.8), (3.36, 0.06, 16.58), (0.44, 0.06, 16.58)]; uv = [(0, 0), (3.0, 0), (3.0, 0.78), (0, 0.78)]
                    k.face(pts, uv=uv); k.face(pts[::-1], uv=uv[::-1])
                with k.use("iron"):
                    k.beam((0.44, 0.06, 16.6), (3.36, 0.06, 16.6), 0.05, 0.035)
            with k.use("trim"):                                        # balustrade of square pillars
                k.box(3.3, 0.24, 0.1, 1.95, -0.1, 19.86, bottom=True); k.box(3.3, 0.2, 0.08, 1.95, -0.1, 19.2)
                k.box(0.34, 0.3, 0.78, 0.17, -0.1, 19.2); k.box(0.34, 0.3, 0.78, 3.72, -0.1, 19.2)
                if k.lod == 0:
                    for i in range(13):
                        k.box(0.11, 0.1, 0.6, 0.5 + 3.05 * i / 12, -0.1, 19.27)
                elif k.lod == 1:
                    k.box(3.0, 0.06, 0.6, 1.95, -0.1, 19.27)
    with k.at(0, 0.3):                                                 # wall behind the terrace
        with k.use("plaster"):
            s8.wall(k, 7.9, 2.7, ops[2], 0.2, -3.95, 19.2, glass=d.pane(k, "glass"))
        if k.lod < 2:
            for o in ops[2]:
                sash(k, o, 0.2)
    if k.lod < 2:
        with k.use("awning"), k.nocollide():
            pts = [(-3.5, -0.85, 21.55), (3.4, -0.85, 21.55), (3.4, 0.2, 21.95), (-3.5, 0.2, 21.95)]; uv = [(0, 0), (0, 6.9), (1.1, 6.9), (1.1, 0)]
            k.face(pts, uv=uv); k.face([(x, y, z - 0.02) for x, y, z in pts[::-1]], uv=uv[::-1])


def bay(k):
    """Bay on the right with three narrow windows in two storeys, white reliefs between them, slanting side."""
    front = [o for x in AXES for o in (rect(x - 3.95, 13.35, 0.5, 1.45), rect(x - 3.95, 16.71, 0.5, 1.56))]
    side = [rect(0.75, 13.35, 0.46, 1.45), rect(0.75, 16.71, 0.46, 1.56)]
    with k.use("plaster"):
        if k.lod == 2:
            k.prism([(3.95, 0.3), (3.95, -1.2), (6.95, -1.2), (7.85, 0.0), (7.85, 0.3)], FLATS, 20.2)
        else:
            q.walls(k, BAY, FLATS, 20.2, {1: front, 2: side}, 0.22, glass=d.pane(k, "glass"))
            k.flat(Polygon([(3.95, 0.3), (3.95, -1.2), (6.95, -1.2), (7.85, 0.0), (7.85, 0.3)]), 20.2)
    with k.at(0, -1.2):
        if k.lod == 2:
            q.panes(k, [(x, z, 0.48, h) for x in AXES for z, h in ((13.35, 1.45), (16.71, 1.5))], -0.05, "glass_far"); q.panes(k, [(AXES[1], 15.2, 1.8, 1.36)], -0.05, "relief")
            return
        for i, x in enumerate(AXES):
            for j, z in enumerate((13.35, 16.71)):
                o = rect(x, z, 0.5, 1.45 + 0.11 * j)
                if (i + j) % 3 == 1 and k.lod == 0:
                    with k.use("blind"), k.at(0, 0.18):
                        q.plane(k, o[0])
                else:
                    sash(k, o, 0.22, posts=(), rails=(0.7,))
            ornament(k, x, 12.62, 0.5, 0.6, 3); ornament(k, x, 15.22, 0.5, 1.32, 1)
        with k.use("trim"):
            for x in (4.705, 5.338, 5.972, 6.605):
                s8.block(k, x - 0.065, x + 0.065, FLATS, 18.5, 0.15)
                if k.lod == 0:
                    s8.block(k, x - 0.1, x + 0.1, 18.28, 18.5, 0.2)
            s8.block(k, 4.4, 6.9, 18.5, 18.72, 0.18)
            s8.relief(k, [(4.3, 18.72), (7.0, 18.72), (7.0, 18.84), (5.655, 19.3), (4.3, 18.84)], 0.2)
            if k.lod == 0:
                q.moulding(k, [(7.02, 18.9), (5.655, 19.36), (4.28, 18.9)], [(-0.1, 0.1), (-0.06, 0.28), (0.02, 0.3), (0.04, 0.1)])
    with k.use("trim"):                                                # cornice round the bay, blocks on its corners
        k.sweep([(0.0, 19.0), (0.08, 19.04), (0.1, 19.2), (0.26, 19.3), (0.3, 19.42), (0.3, 19.5), (-0.1, 19.54)], BAY)
        k.sweep([(0.0, 20.06), (0.07, 20.08), (0.09, 20.2), (-0.2, 20.24)], BAY)
        k.sweep([(0.0, 16.5), (0.06, 16.52), (0.06, 16.66), (0.0, 16.7)], BAY[2:])


def tower(k):
    """Little tower on the bay: two storeys between Ionic pilasters, above a wide cornice an open hall with two columns under a gable."""
    x0, x1, y = 3.6, 7.2, -0.8
    c = (x0 + x1) / 2
    ops = [rect(x - x0, z, 0.48, h) for x in (c - 0.56, c, c + 0.56) for z, h in ((20.3, 0.95), (22.82, 1.28))]
    path = [(x0, 1.6), (x0, y), (x1, y), (x1, 1.6)]
    with k.use("plaster"):
        if k.lod == 2:
            k.prism([(x0, 1.6), (x0, y), (x1, y), (x1, 1.6)], 20.2, 24.8); k.box(x1 - x0 - 0.3, 2.0, 1.6, c, 0.6, 25.8)
        else:
            q.walls(k, path, 20.2, 24.8, {1: ops}, 0.22, glass=d.pane(k, "glass"))
            k.box(x1 - x0 - 0.5, 0.3, 1.7, c, 0.9, 25.7)
    with k.at(0, y):
        if k.lod == 2:
            q.panes(k, [(c, 20.3, 1.6, 0.95), (c, 22.82, 1.6, 1.28)], -0.05, "glass_far"); q.panes(k, [(c, 21.4, 1.6, 1.25)], -0.05, "relief")
        else:
            for i, x in enumerate((c - 0.56, c, c + 0.56)):
                sash(k, rect(x, 20.3, 0.48, 0.95), 0.22, posts=(), rails=(0.6,))
                o = rect(x, 22.82, 0.48, 1.28)
                sash(k, o, 0.22, posts=(), rails=(0.5,))
                with k.use("blind"), k.at(0, 0.17):
                    q.plane(k, BOX(x - 0.24, 23.4, x + 0.24, 24.1))
                ornament(k, x, 21.42, 0.48, 1.22, 2)
            with k.use("trim"):
                for x in (c - 0.28, c + 0.28):
                    s8.block(k, x - 0.06, x + 0.06, 20.25, 24.5, 0.14)
        with k.use("plaster"):
            for x in (x0 + 0.42, x1 - 0.42):                           # Ionic pilasters
                s8.block(k, x - 0.36, x + 0.36, 20.2, 23.75, 0.32)
        with k.use("relief" if k.lod == 0 else "trim"):
            for x in (x0 + 0.42, x1 - 0.42):
                s8.block(k, x - 0.34, x + 0.34, 23.75, 24.4, 0.36)
                if k.lod == 0:
                    for s in (-1, 1):
                        d.vine(k, d.spiral(x + s * 0.28, 24.06, 0.19, 0.04, 90, 90 - s * 400, 10), 0.08, 0.44); d.boss(k, x + s * 0.28, 24.06, 0.05, 0.05, 0.47, n=5)
                    d.acanthus(k, x, 23.76, 0.5, 0.3, 0.1, y=-0.36, n=2); d.fruit(k, x - 0.14, x + 0.14, 24.0, 0.05, 0.035, y=-0.36, n=4)
        with k.use("trim"):
            s8.block(k, x0, x1, 24.4, 24.8, 0.34)
    ring = [(x0, 1.6), (x0, y - 0.3), (x1, y - 0.3), (x1, 1.6)]
    with k.use("trim"):
        if k.lod == 2:
            k.box(x1 - x0 + 1.0, 3.2, 0.8, c, 0.1, 24.9, bottom=True)
        else:
            k.sweep([(0.0, 24.7), (0.06, 24.75), (0.1, 24.95), (0.4, 25.05), (0.45, 25.2), (0.58, 25.35), (0.62, 25.7), (0.5, 25.8), (-1.0, 25.86)], ring)
            k.flat(Polygon([(x0 - 0.4, 1.6), (x0 - 0.4, y - 0.7), (x1 + 0.4, y - 0.7), (x1 + 0.4, 1.6)]), 24.98, up=False)
            if k.lod == 0:
                s8.dentils(k, ring, 0.17, 0.08, 0.07, 0.1, 24.82)
            k.flat(Polygon([(x0, 1.6), (x0, y - 0.3), (x1, y - 0.3), (x1, 1.6)]), 25.84)
        for x in (x0 + 0.5, x1 - 0.5):
            k.box(0.86, 0.7, 0.34, x, y - 0.1, 25.8)
            k.lathe([(0.34, 26.14), (0.29, 26.22), (0.27, 26.98), (0.33, 27.04), (0.3, 27.1), (0.42, 27.26)], 12 if k.lod < 2 else 5, x, y - 0.1)
            k.box(0.84, 0.72, 0.12, x, y - 0.1, 27.26, bottom=True)
    # gable: beam, sloping cornices, a small white relief, roof of sheet metal that runs back into the main roof
    a, b, top, foot = x0 - 0.42, x1 + 0.42, 28.62, 27.62
    with k.use("trim"):
        k.box(b - a, 3.6, 0.24, c, 0.75, 27.38, bottom=True)
        k.face([(a + 0.2, y - 0.4, foot), (b - 0.2, y - 0.4, foot), (c, y - 0.4, top - 0.12)])
        if k.lod < 2:
            with k.at(0, y - 0.25):
                q.moulding(k, [(b, 27.58), (a, 27.58)], [(-0.16, 0.0), (-0.1, 0.1), (-0.04, 0.3), (0.06, 0.34), (0.08, 0.0)])
            with k.at(0, y - 0.4):
                q.moulding(k, [(b + 0.06, foot), (c, top + 0.02), (a - 0.06, foot)], [(-0.18, 0.0), (-0.13, 0.22), (0.0, 0.29), (0.05, 0.1)])
                if k.lod == 0:
                    for s in (-1, 1):
                        for i in range(1, 8):
                            u = i / 8.0
                            k.box(0.09, 0.12, 0.08, c + s * (b - c) * u, -0.06, top - 0.3 - (top - foot) * u, bottom=True)
    if k.lod == 0:
        with k.use("relief"), k.at(0, y - 0.4):
            s8.relief(k, [(c - 1.3, foot + 0.1), (c + 1.3, foot + 0.1), (c, top - 0.3)], 0.04)
            d.boss(k, c, 27.95, 0.14, 0.16, 0.1, n=7)
            for s in (-1, 1):
                d.vine(k, [(c + s * 0.15, 27.85), (c + s * 0.45, 27.95), (c + s * 0.7, 27.8), (c + s * 1.0, 27.8)], 0.12, 0.08, taper=0.4)
    with k.use("sheet"):
        for s in (-1, 1):
            e = b if s > 0 else a
            pts = [(c, y - 0.66, top + 0.04), (e + s * 0.1, y - 0.66, foot), (e + s * 0.1, 3.6, foot), (c, 3.6, top + 0.04)]
            q.slope(k, pts)
            if k.lod < 2:                                              # seen from below, where it stands over the wall
                low = [(x, t, z - 0.03) for x, t, z in pts]; k.face(low[::-1] if s > 0 else low)


def middle(k):
    """Wall with the gable between the towers: two windows with a wreath between them, a swelling balcony, three windows and a white relief under the gable with its teeth."""
    half, foot, apex = 3.66, 28.95, 30.78
    low = [rect(s * 1.68, 22.96, 1.72, 1.16) for s in (-1, 1)]
    high = [rect(x, 26.0, 1.28, 0.98) for x in (-1.72, -0.16, 1.4)]
    with k.at(0, 0.3):
        whole = Polygon([(-half, 21.9), (half, 21.9), (half, foot), (0, apex), (-half, foot)])
        if k.lod == 2:
            with k.use("plaster"):
                q.plane(k, whole, 0.0)
            q.panes(k, [(s * 1.68, 22.96, 1.72, 1.16) for s in (-1, 1)] + [(-0.16, 26.0, 4.4, 0.98)], -0.05, "glass_far")
            with k.use("relief"):
                q.plane(k, Polygon([(-2.45, 27.45), (2.3, 27.45), (-0.05, 28.9)]), -0.05)
            q.panes(k, [(s * 1.68, 21.95, 1.7, 0.7) for s in (-1, 1)], -0.05, "relief")
        else:
            with k.use("plaster"):
                k.wall(1, 1, low + high, 0.2, outline=whole, glass=d.pane(k, "glass"))
            for o in low + high:
                sash(k, o, 0.2, rails=(0.6,))
            with k.use("blind"), k.at(0, 0.15):
                for o in low:
                    x0, z0, x1, z1 = o[0].bounds; q.plane(k, BOX(x0, z0 + 0.72, x1, z1))
            for s in (-1, 1):
                ornament(k, s * 1.68, 21.98, 1.66, 0.72, 0)
                with k.use("trim"):
                    s8.strip(k, 1.95, s * 1.68, 22.8, 0.14, 0.16); s8.frame(k, low[(s + 1) // 2], 0.1, 0.05)
        with k.use("relief"):
            if k.lod == 0:                                             # wreath with hanging garlands between the windows
                q.oval_ring(k, 0, 24.0, 0.28, 0.3, 0.14, 0.12, 12); d.boss(k, 0, 24.0, 0.15, 0.17, 0.08, n=7); s8.relief(k, BOX(-0.56, 24.3, 0.56, 24.5), 0.06)
                for s in (-1, 1):
                    d.vine(k, [(s * 0.46, 24.3), (s * 0.5, 23.9), (s * 0.46, 23.4)], 0.17, 0.1, taper=0.8); d.boss(k, s * 0.46, 23.36, 0.09, 0.1, 0.1, n=6)
                s8.relief(k, [(-2.45, 27.42), (2.3, 27.42), (-0.05, 28.92)], 0.05)
                with k.at(0, -0.05):
                    q.oval_ring(k, -0.05, 28.12, 0.28, 0.4, 0.09, 0.1, 12); d.boss(k, -0.05, 28.25, 0.08, 0.1, 0.13, n=7); d.boss(k, -0.05, 28.0, 0.13, 0.22, 0.12, n=7)
                    for s in (-1, 1):
                        d.vine(k, [(-0.05 + s * t, z) for t, z in ((0.3, 27.9), (0.6, 28.15), (0.85, 27.8), (1.15, 27.85), (1.4, 27.62), (1.9, 27.55))], 0.17, 0.1, taper=0.35)
                        d.vine(k, d.spiral(-0.05 + s * 0.62, 27.72, 0.17, 0.03, 90, 90 - s * 400, 9), 0.07, 0.07); d.vine(k, d.spiral(-0.05 + s * 1.12, 27.66, 0.13, 0.03, 90, 90 - s * 400, 9), 0.06, 0.06)
        with k.use("trim"):
            if k.lod < 2:
                s8.strip(k, 4.9, -0.07, 27.1, 0.26, 0.16)
                if k.lod == 0:
                    s8.dentils(k, [(-2.5, -0.05), (2.36, -0.05)], 0.14, 0.07, 0.07, 0.09, 27.02)
                # cornice of the gable with its teeth
                q.moulding(k, [(half + 0.1, foot + 0.1), (0, apex + 0.16), (-half - 0.1, foot + 0.1)], [(-0.34, 0.0), (-0.3, 0.3), (-0.16, 0.42), (-0.1, 0.62), (0.05, 0.68), (0.1, 0.5), (0.1, -0.3)])
                if k.lod == 0:
                    for s in (-1, 1):
                        L = math.hypot(half, apex - foot); roll = -s * math.degrees(math.atan2(apex - foot, half))
                        for i in range(13):
                            u = (i + 0.5) / 13
                            with k.at(s * half * u, 0, apex - 0.34 - (apex - foot) * u, roll=roll):
                                k.box(0.13, 0.32, 0.16, 0, -0.16, 0, bottom=True)
        # balcony that swells in the middle
        line = [(-2.95, 0.0), (-2.6, -0.4), (-1.0, -0.95), (0.9, -0.95), (2.45, -0.4), (2.8, 0.0)]
        with k.use("trim"):
            if k.lod == 2:
                k.box(5.5, 0.7, 1.7, -0.05, -0.35, 25.1, bottom=True)
            else:
                for i, (o, z) in enumerate(((0.3, 25.1), (0.55, 25.3), (0.8, 25.5), (1.0, 25.72))):
                    poly = Polygon([(x * (0.72 + 0.28 * o), y * o) for x, y in line])
                    k.prism(poly, z, 26.0 if i == 3 else z + 0.24, bottom=True)
                k.sweep([(-0.16, 26.72), (0.04, 26.72), (0.06, 26.78), (0.04, 26.84), (-0.16, 26.84), (-0.16, 26.72)], [(x * 0.97, y * 0.95) for x, y in line])
                for i, (x, y) in enumerate(line[1:-1]):
                    k.box(0.26, 0.26, 0.8, x * 0.95, y * 0.9, 26.0)
                if k.lod == 0:
                    for (xa, ya), (xb, yb) in zip(line[:-1], line[1:]):
                        m = max(1, round(math.dist((xa, ya), (xb, yb)) / 0.24))
                        for j in range(1, m):
                            k.box(0.09, 0.09, 0.74, (xa + (xb - xa) * j / m) * 0.95, (ya + (yb - ya) * j / m) * 0.9, 26.0)
                else:
                    for (xa, ya), (xb, yb) in zip(line[:-1], line[1:]):
                        pts = [(xa * 0.95, ya * 0.9, 26.0), (xb * 0.95, yb * 0.9, 26.0), (xb * 0.95, yb * 0.9, 26.75), (xa * 0.95, ya * 0.9, 26.75)]
                        k.face(pts); k.face(pts[::-1])


def end_axis(k):
    """Wall at both ends with one wide window on each floor, white reliefs, two small balconies with slanting sides."""
    a, b = 7.15, W
    ops = [rect(OUTER, 12.95, 1.7, 1.35), rect(OUTER, 16.39, 1.7, 1.41), rect(OUTER, 19.35, 1.7, 1.5), rect(OUTER, 22.59, 1.7, 1.17)]
    balcony = [(OUTER - 1.5, 0.0), (OUTER - 0.95, -0.85), (OUTER + 0.95, -0.85), (OUTER + 1.5, 0.0)]
    if k.lod == 2:
        with k.use("plaster"):
            k.face([(a, 0, FLATS), (b, 0, FLATS), (b, 0, EAVE), (a, 0, EAVE)])
        q.panes(k, [(OUTER, o[0].bounds[1], 1.7, 1.35) for o in ops], -0.05, "glass_far"); q.panes(k, [(OUTER, 14.72, 1.6, 1.1), (OUTER, 21.28, 1.6, 0.87)], -0.05, "relief")
        with k.use("trim"):
            k.box(2.6, 0.85, 1.2, OUTER, -0.42, 18.7, bottom=True)
        return
    groups = [(BOX(OUTER - 1.05, o[0].bounds[1] - 0.15, OUTER + 1.05, o[0].bounds[3] + 0.15), [o]) for o in ops]
    d.calm_wall(k, BOX(a, FLATS, b, EAVE), groups, [], "plaster", 0.2, top=0.5, foot=0.3, glass=d.pane(k, "glass"), more=(18.5, 20.6))
    for i, o in enumerate(ops):
        sash(k, o, 0.2, rails=(0.62,))
        with k.use("trim"):
            s8.frame(k, o, 0.11, 0.06)
            if i in (1, 3):
                s8.strip(k, 2.05, OUTER, o[0].bounds[1] - 0.16, 0.13, 0.16)
    with k.use("blind"), k.at(0, 0.16):
        for o, h in ((ops[3], 0.72), (ops[1], 0.3)):
            x0, z0, x1, z1 = o[0].bounds; q.plane(k, BOX(x0, z0 + h, x1, z1))
    for s in (-0.42, 0.42):
        ornament(k, OUTER + s, 14.75, 0.74, 1.15, 1)
    ornament(k, OUTER, 21.28, 1.7, 0.9, 0)
    with k.use("trim"):
        k.prism([(x * 0.985 + 0.143, y * 0.98) for x, y in balcony], 18.95, 19.15, bottom=True); k.prism([(OUTER + (x - OUTER) * 0.92, y * 0.8) for x, y in balcony], 18.76, 18.95, bottom=True); k.prism([(OUTER + (x - OUTER) * 0.8, y * 0.55) for x, y in balcony], 18.56, 18.76, bottom=True)
        for p, r in zip(balcony[:-1], balcony[1:]):                    # parapet with white fields
            with k.along(p, r) as L:
                k.wall(1, 1, (), outline=BOX(0, 19.15, L, 20.0)); k.box(L + 0.06, 0.2, 0.1, L / 2, 0.06, 19.98, bottom=True)
                if k.lod == 0:
                    with k.use("relief"):
                        for j in range(2 if L > 1.2 else 1):
                            m = L / (2 if L > 1.2 else 1)
                            s8.relief(k, BOX(m * j + 0.14, 19.28, m * (j + 1) - 0.14, 19.88), 0.04); d.boss(k, m * (j + 0.5), 19.58, 0.2, 0.2, 0.07, n=8)
        if k.lod == 0:
            k.sweep([(0.0, 20.04), (-0.1, 20.06), (-0.1, 19.2)], balcony)
        k.sweep([(0.0, EAVE - 0.5), (0.08, EAVE - 0.45), (0.12, EAVE - 0.25), (0.4, EAVE - 0.15), (0.45, EAVE), (0.5, EAVE + 0.06), (-0.4, EAVE + 0.1)], [(a, 0), (b, 0)])
    star_rail(k, OUTER - 1.0, OUTER + 1.0, FLATS - 0.05, -0.85, 2)
    with k.use("green_sheet"), k.nocollide():
        k.tube([(W - 0.14, -0.3, EAVE - 0.2), (W - 0.14, -0.1, EAVE - 0.9), (W - 0.14, -0.1, 0.0)], 0.06, 5 if k.lod == 0 else 4, caps=False)


def behind(k):
    """Saddle roof along the street with the roof of the gable that runs into it, two wings and a house at the end round the yard."""
    st.wing(k, [(-W, 0.3), (W, 0.3), (12.25, 13.2), (-12.25, 13.2)], EAVE + 0.1, 5.2, z0=FLATS, hidden=(0,), rows=(13.0, 16.4, 19.8, 22.6))
    with k.use("tiles"):
        for s in (-1, 1):
            q.slope(k, [(0, 0.2, 30.85), (s * 3.9, 0.2, 29.0), (s * 3.9, 5.6, 29.0), (0, 7.2, 30.85)])
    with k.use("plaster"):
        for s in k.mirrored("x"):
            k.face([(3.66, 0.3, 21.9), (3.66, 6.0, 21.9), (3.66, 6.0, 29.05), (3.66, 0.3, 29.05)])
    if k.lod < 2:
        with k.use("plaster"):
            for s in k.mirrored("x"):                                  # blank ends of the house over the lower neighbours
                k.face([(W, 0.0, -1.5), (W, 0.35, -1.5), (W, 0.35, EAVE + 0.1), (W, 0.0, EAVE + 0.1)])
    with k.use("yard"):
        for x, y, b, c in ((-W, 0.3, -12.4, 39.2), (12.6, 39.4, W, 0.3)):
            k.face([(x, y, -1.5), (b, c, -1.5), (b, c, 14.0), (x, y, 14.0)][::-1] if x < 0 else [(x, y, -1.5), (b, c, -1.5), (b, c, 14.0), (x, y, 14.0)][::-1])
    st.wing(k, [(-1.8, 13.2), (-1.8, 39.2), (-12.6, 39.2), (-12.2, 13.2)], 22.0, 3.0, rows=(9.5, 13.0, 16.4, 19.2))
    st.wing(k, [(12.3, 13.2), (12.6, 39.4), (4.5, 39.4), (4.5, 13.2)], 22.0, 3.0, rows=(9.5, 13.0, 16.4, 19.2))
    with k.use("sheet"):
        k.flat(Polygon([(-1.8, 13.2), (4.5, 13.2), (4.5, 39.3), (-1.8, 39.3)]), 9.0)
    with k.use("yard"):
        k.face([(4.5, 39.3, -1.5), (-1.8, 39.3, -1.5), (-1.8, 39.3, 9.0), (4.5, 39.3, 9.0)])
    st.chimneys(k, [(-8.5, 5.0, 1.8), (6.2, 9.0, 2.2), (9.6, 5.4, 1.3), (-5.0, 9.4, 1.6)], EAVE + 3.6)


def build(k):
    materials(k)
    hall(k)
    canopy(k)
    wide_cornice(k)
    loggias(k)
    for _ in k.mirrored("x"):
        bay(k); tower(k); end_axis(k)
    middle(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("thalia_theatre", build, e=E, n=N, front=FRONT, replaces=["r3508408"], rays=(56, 32, 24),
                  info={"name": "Thália Színház", "name_en": "Thalia Theatre", "year": 1913, "architect": ""})
