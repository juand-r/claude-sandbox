"""Museum of Applied Arts (Odon Lechner, Gyula Partos, 1893-1896), Ulloi ut 33-37.

    python landmarks/applied_arts.py            writes web/data/landmarks/applied_arts.bin and .json

Frame: -y = Ulloi ut (compass 36.1 degrees), z = 0 is the pavement before the porch. The restored state is modelled, with all tiles and the ceramic lantern.

Sources. Outline: OpenStreetMap w240902171 (the porch block is 18.2 m wide and stands out 3.8 m; its front corners are cut off, which the map does not show: photographs 01, 04, 05).
Heights: laser points give 27 to 28 m for the ridges. The other levels come from photographs 01 to 04 with solved cameras, scaled to people on the pavement of 04 and to those ridges:
string over the ground floor 7.2, string over the second floor 15.4, cornice 17.1, cornice of the porch block 22.3, ridges 26, foot of the lantern 34.9, tip of the lantern 43.6 m,
corner turret 26.5 m (all plus or minus 5 percent; the numbers in the code are 6 percent larger, see FIT). Axes: 5 left of the porch, 4 right of it, windows in threes and in twos by turns (01, 02).
Guessed: number of axes in the two side streets, courts, glass roof of the hall behind the dome, the back.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, round_, segmental  # noqa: E402
from shared_lipotvaros import colonnette, coping, gate_rim, hood, panel, plate2, poly_face, quads, rim, stamp, sweep, tris  # noqa: E402
from shared_g13 import Plane, crest, flat_dome, flowers, hip, lattice, lay, lozenge, oct_corners, spike, tile_field, vines, write  # noqa: E402

GF, F2, EAVE, TOP = 7.7, 16.4, 18.2, 23.7                             # strings and cornices, see above
CA, CB = (-56.5, -35.2), (-54.8, -38.6)                              # cut corner at Hogyes Endre utca
T = [(-11.7, -42.4), (-1.7, -42.4), (2.4, -38.6), (2.4, -28.4), (-1.7, -24.4), (-11.7, -24.4), (-15.8, -28.4), (-15.8, -38.6)]     # porch block, eight sides
M = (-6.7, -33.4)                                                    # its middle
RIDGE = 27.7
FIT = 0.94                                                           # the levels in this file were read off photograph 02; people and the pavement in 04 make them 6 percent smaller


def materials(k):
    m = k.material
    m("stone", "#61594d", 0.92, pattern="ashlar", size=(0.95, 0.42), color2="#3d3831", vary=0.24, line=0.014)
    m("carved", "#6f6656", 0.92, vary=0.26)
    m("cream", "#cfc3a2", 0.42, pattern="brick", size=(0.3, 0.095), color2="#a08f69", vary=0.12, line=0.01)
    m("pink", "#b1958a", 0.75, pattern="ashlar", size=(1.4, 0.55), color2="#7f6a62", vary=0.12, line=0.01)
    m("ceramic", "#c9c6b2", 0.3, vary=0.08)
    m("gold", "#b98d3b", 0.3, vary=0.14)
    m("vine", "#45605c", 0.35, vary=0.2)
    m("roof", "#42674d", 0.36, pattern="scales", size=(0.24, 0.2), color2="#2b4935", color3="#5a7f66", vary=0.22, line=0.02)
    m("yellow", "#b99c55", 0.36, pattern="scales", size=(0.24, 0.2), color2="#8c7238", vary=0.14, line=0.02)
    m("ochre", "#a87334", 0.32, vary=0.2)
    m("glass", "#28323a", 0.1, pattern="panes", size=(0.5, 1.05), color2="#5f7d72", line=0.06, kind="window", lit=0.2)
    m("green", "#2d5c48", 0.45, pattern="planks", size=(0.62, 1.05), color2="#1c3b2e", vary=0.08, line=0.02)
    m("redbrick", "#6d2b22", 0.25, pattern="brick", size=(0.3, 0.1), color2="#8c8a6a", vary=0.22, line=0.018)
    m("porch", "#cfc0a0", 0.6, pattern="ashlar", size=(0.8, 0.5), color2="#a3946f", vary=0.12, line=0.01)
    m("white", "#d6d2c6", 0.5, vary=0.05)
    m("marble", "#c4ada2", 0.45, pattern="ashlar", size=(1.9, 0.15), color2="#957d73", vary=0.12, line=0.008)
    m("mosaic", "#77615c", 0.4, pattern="paving", size=(0.12, 0.12), color2="#5d4c48", vary=0.16, line=0.01)
    m("blue", "#7f9db3", 0.4, vary=0.12)
    m("plaster", "#bd8e42", 0.9, vary=0.16)
    m("court", "#8d8373", 0.9, pattern="brick", size=(0.27, 0.078), color2="#6a6257", vary=0.14, line=0.01)
    m("statue", "#b0a58f", 0.85, vary=0.16)
    m("iron", "#24443f", 0.5, 0.4)
    m("copper", "#6f9a88", 0.6, 0.1, pattern="seams", size=(0.5, 1.0), vary=0.2, line=0.02)
    m("glassroof", "#4c5a60", 0.15, pattern="panes", size=(0.7, 2.2), color2="#8d9590", line=0.07, kind="window", lit=0.35)
    m("lamp", "#ffe2b0", 0.4, kind="light", lit=0.8)
    m("net", "#62834e", 0.3, vary=0.12)
    m("tin", "#7d8480", 0.6, 0.3, pattern="seams", size=(0.6, 3.0), vary=0.1, line=0.03)


# ---- one axis of the street fronts --------------------------------------------------------------------------------------------------------------

def toothed(x0, x1, z0, z1, tooth=0.16, step=0.52):
    """Field of cream brick whose upright edges interlock with the stone around it and end in a point at the top."""
    n = max(2, int((z1 - z0) / step / 2) * 2 + 1)
    zs = np.linspace(z0, z1, n + 1)
    right = [p for i in range(n) for p in ((x1 - tooth * (i % 2), zs[i]), (x1 - tooth * (i % 2), zs[i + 1]))]
    left = [(x0 + x1 - x, z) for x, z in right[::-1]]
    return Polygon(right + left)


def ogee_head(op, w):
    """Outline of the carved frame round a window: straight sides, little steps, a pointed top."""
    x0, z0, x1, z1 = op.bounds
    c = (x0 + x1) / 2
    return Polygon([(x0 - w, z0 - 0.25), (x1 + w, z0 - 0.25), (x1 + w, z1 - 1.0), (x1 + w * 1.35, z1 - 0.9), (x1 + w * 1.35, z1 - 0.5), (x1 + w * 0.8, z1 - 0.35), (x1 + w * 0.4, z1 + w * 0.55), (c + 0.42, z1 + w * 0.95),
                    (c + 0.16, z1 + w * 1.2), (c, z1 + w * 1.2 + 0.55), (c - 0.16, z1 + w * 1.2), (c - 0.42, z1 + w * 0.95), (x0 - w * 0.4, z1 + w * 0.55), (x0 - w * 0.8, z1 - 0.35), (x0 - w * 1.35, z1 - 0.5), (x0 - w * 1.35, z1 - 0.9), (x0 - w, z1 - 1.0)])


def framed(k, op, w=0.42, d=0.14):
    p = op[0]
    if k.lod == 0:
        with k.use("carved"):
            f = ogee_head(p, w).difference(p)
            poly_face(k, f, -d)
            rim(k, Polygon(ogee_head(p, w).exterior), -d, 0, inside=False)
            rim(k, p.simplify(0.03), -d, 0)
        with k.use("carved"):
            k.box(p.bounds[2] - p.bounds[0] + 0.7, 0.3, 0.16, (p.bounds[0] + p.bounds[2]) / 2, -0.15, p.bounds[1] - 0.14, bottom=True)


def little_gable(k, w=1.5, h=2.7):
    """Pointed ceramic field that breaks through the cornice, foot at z = 0 on the string of the frieze."""
    if k.lod == 2:
        return
    s = Polygon([(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.55), (w * 0.36, h * 0.66), (w * 0.2, h * 0.8), (0.0, h), (-w * 0.2, h * 0.8), (-w * 0.36, h * 0.66), (-w / 2, h * 0.55)])
    out = s.buffer(0.2, join_style="mitre", mitre_limit=1.6).intersection(B(-9, 0, 9, 99))
    with k.use("carved"):
        plate2(k, out, -0.3, 0.22, back=True)
    with k.use("ceramic"):
        poly_face(k, s, -0.33)
    if k.lod == 0:
        with k.use("gold"):
            poly_face(k, s.difference(s.buffer(-0.09, join_style="mitre")), -0.342)
        vines(k, w * 0.86, h * 0.74, 3, 4, y=-0.35, thick=0.05)
        with k.use("carved"), k.nocollide():
            k.lathe([(0.1, 0), (0.17, 0.2), (0.07, 0.35), (0.15, 0.6), (0.05, 0.75), (0, 1.1)], 5, 0, -0.05, h + 0.2, crease=50)


def cellar(k, w=1.5, h=1.25):
    """Pointed cellar window in the pink plinth."""
    o = Polygon([(-w / 2, 0), (w / 2, 0), (w / 2 * 1.06, h * 0.35), (w / 2 * 0.86, h * 0.7), (w * 0.2, h * 0.95), (0, h * 1.06), (-w * 0.2, h * 0.95), (-w / 2 * 0.86, h * 0.7), (-w / 2 * 1.06, h * 0.35)])
    if k.lod == 0:
        out = o.buffer(0.34, join_style="mitre", mitre_limit=1.5).intersection(B(-9, 0, 9, 99))
        with k.use("pink"):
            plate2(k, out.difference(o), -0.12, 0)
    with k.use("glass"):
        if k.lod < 2:
            poly_face(k, o, -0.03, uv0=o.bounds[:2], aux=k.rng.random())


def wall(k, w, ops, z1=EAVE):
    """Stone wall of one axis with its plinth."""
    with k.use("stone"):
        panel(k, w, z1 - 1.7, ops, 0.34, x=-w / 2, z=1.7)


def axis3(k, w):
    """Axis with a brick field: broad window below, three narrow ones above, ceramic gable in the frieze."""
    big = segmental(0, 8.15, 2.15, 2.95, rise=0.62, n=6)
    top = [arched(1.32 * i, 13.35, 1.0, 2.45, n=6) for i in (-1, 0, 1)]
    low = [segmental(0.66 * s, 3.5, 0.82, 2.25, rise=0.2, n=2) for s in (-1, 1)]
    wall(k, w, low + [big] + top)
    if k.lod < 2:
        f = toothed(-w / 2 + 0.45, w / 2 - 0.45, 7.95, 15.4) if k.lod == 0 else B(-w / 2 + 0.45, 7.95, w / 2 - 0.45, 15.4)
        f = f.union(Polygon([(-w / 2 + 0.5, 15.39), (-w / 2 + 1.35, 15.39), (-w / 2 + 0.95, 16.1)])).union(Polygon([(w / 2 - 0.5, 15.39), (w / 2 - 1.35, 15.39), (w / 2 - 0.95, 16.1)]))
        f = f.difference(B(-2.35, 12.75, 2.35, 16.2)).difference(ogee_head(big[0], 0.3))
        with k.use("cream"):
            poly_face(k, f, -0.02 if k.lod == 0 else -0.1)
    if k.lod == 0:
        framed(k, big)
        with k.use("carved"):
            field = B(-2.3, 13.0, 2.3, 16.1).difference(shapely.union_all([o[0] for o in top]))
            field = field.union(Polygon([(-2.3, 13.01), (-1.9, 12.55), (-1.5, 13.01)])).union(Polygon([(2.3, 13.01), (1.9, 12.55), (1.5, 13.01)]))
            poly_face(k, field, -0.1)
            rim(k, Polygon(field.exterior), -0.1, 0, inside=False)
            for o in top:
                rim(k, o[0], -0.1, 0)
            for x in (-1.98, -0.66, 0.66, 1.98):
                colonnette(k, x, -0.12, 13.2, 1.9, 0.09, 5)
            k.box(4.5, 0.34, 0.16, 0, -0.17, 13.1, bottom=True)
            for s in (-0.66, 0.66):
                k.box(1.05, 0.12, 0.14, s, -0.05, 3.32, bottom=True)
        with k.use("gold"):
            poly_face(k, Polygon([(-0.28, 6.4), (0.28, 6.4), (0.3, 6.62), (0, 7.05), (-0.3, 6.62)]), -0.03)
    with k.at(0, -0.14):
        stamp(k, cellar)
    with k.at(0, 0, F2 + 0.15):
        stamp(k, little_gable)


def axis2(k, w):
    """Axis of dark stone between two flat piers: ceramic field over the broad window, two narrow windows above."""
    big = segmental(0, 8.15, 2.15, 2.95, rise=0.62, n=6)
    top = [arched(0.72 * i, 13.55, 1.05, 2.3, n=6) for i in (-1, 1)]
    low = [segmental(0.66 * s, 3.5, 0.82, 2.25, rise=0.2, n=2) for s in (-1, 1)]
    wall(k, w, low + [big] + top)
    s = B(-1.45, 9.9, 1.45, 13.0).difference(ogee_head(big[0], 0.36))
    tile_field(k, s, y=-0.03 if k.lod == 0 else -0.1)
    tile_field(k, B(-0.75, 16.72, 0.75, 17.95), y=-0.05 if k.lod == 0 else -0.1, border=0.14, mat="gold", edge="ceramic")
    if k.lod == 0:
        framed(k, big, 0.36)
        with k.at(0, 0, 11.75):
            vines(k, 2.7, 1.2, 4, 6, y=-0.05)
        with k.use("carved"):
            for o in top:
                hood(k, o, 0.13, 0.1)
            for x in (-1.4, 0, 1.4):
                colonnette(k, x, -0.1, 13.4, 1.9, 0.09, 5)
            k.box(3.1, 0.34, 0.16, 0, -0.17, 13.3, bottom=True)
            for q in (-0.66, 0.66):
                k.box(1.05, 0.12, 0.14, q, -0.05, 3.32, bottom=True)
        with k.at(0, 0, 16.8), k.nocollide():
            vines(k, 1.1, 1.0, 2, 3, "vine", y=-0.08, thick=0.06)
    with k.use("stone"):
        for q in (-1, 1):
            k.box(0.62, 0.16, EAVE - 0.3, q * (w / 2 - 0.32), -0.08, 0, top=False)
    with k.at(0, -0.14):
        stamp(k, cellar)
    with k.at(0, 0.55, EAVE):
        stamp(k, dormer)


def dormer(k):
    """Gothic window in stone in front of a small tiled roof, on the cornice."""
    if k.lod == 2:
        return
    g = Polygon([(-1.0, 0), (1.0, 0), (1.0, 1.9), (0, 3.4), (-1.0, 1.9)])
    o = Polygon([(-0.42, 0.45), (0.42, 0.45), (0.42, 1.75), (0, 2.45), (-0.42, 1.75)])
    with k.use("carved"):
        poly_face(k, g.difference(o) if k.lod == 0 else g, -0.45)
        rim(k, g, -0.45, 0.25, inside=False)
    with k.use("glass"):
        poly_face(k, o, -0.25 if k.lod == 0 else -0.5, uv0=(-0.42, 0.45), aux=k.rng.random())
    if k.lod == 0:
        with k.use("carved"), k.nocollide():
            rim(k, o, -0.45, -0.25)
            for s in (-1, 1):
                coping(k, (s * 1.05, 1.85), (0, 3.4), 0.16, 0.8, y=-0.1, crockets=2, size=0.18)
                k.box(0.34, 0.5, 2.3, s * 1.12, -0.25, 0)
                k.pyramid([(s * 1.12 - 0.2, -0.45), (s * 1.12 + 0.2, -0.45), (s * 1.12 + 0.2, -0.05), (s * 1.12 - 0.2, -0.05)], 1.1, 2.3)
            k.lathe([(0.1, 0), (0.2, 0.25), (0.08, 0.4), (0.16, 0.7), (0, 1.3)], 5, 0, -0.1, 3.45, crease=50)
    with k.use("roof"):
        for s in (-1, 1):
            f = [(s * 1.05, 0.2, 1.85), (s * 1.05, 1.5, 1.85), (0, 2.7, 3.25), (0, 0.2, 3.25)]
            k.face(f if s > 0 else f[::-1])
    with k.use("carved"):
        for s in (-1, 1):
            f = [(s * 1.0, 0.2, 0), (s * 1.0, 1.6, 1.9), (s * 1.0, 0.2, 1.9)]
            k.face(f if s > 0 else f[::-1])


def axis1(k, w):
    """Narrow face with one window in each floor (corners, cut corner)."""
    big = arched(0, 8.15, 1.45, 2.95, n=6)
    top = arched(0, 13.2, 1.15, 2.55, n=6)
    low = segmental(0, 3.5, 0.95, 2.3, rise=0.22, n=2)
    wall(k, w, [low, big, top])
    if k.lod < 2:
        f = toothed(-w / 2 + 0.42, w / 2 - 0.42, 7.95, 15.2) if k.lod == 0 else B(-w / 2 + 0.42, 7.95, w / 2 - 0.42, 15.2)
        f = f.difference(ogee_head(big[0], 0.3)).difference(B(-1.05, 12.7, 1.05, 16))
        with k.use("cream"):
            poly_face(k, f, -0.02 if k.lod == 0 else -0.1)
    if k.lod == 0:
        framed(k, big, 0.36)
        with k.use("carved"):
            field = B(-1.02, 12.9, 1.02, 16.1).difference(top[0])
            poly_face(k, field, -0.1); rim(k, Polygon(field.exterior), -0.1, 0, inside=False); rim(k, top[0], -0.1, 0)
            k.box(1.9, 0.3, 0.16, 0, -0.15, 13.0, bottom=True)
        with k.use("gold"):
            poly_face(k, Polygon([(-0.28, 6.4), (0.28, 6.4), (0.3, 6.62), (0, 7.05), (-0.3, 6.62)]), -0.03)
    with k.at(0, -0.14):
        stamp(k, cellar, 1.2)
    with k.at(0, 0, F2 + 0.15):
        stamp(k, little_gable)


def pier(k, h=4.2):
    """Stone pier at a corner of the building with its onion pinnacle."""
    with k.use("stone"):
        k.prism(oct_corners(1.15, 1.15, 0.3), -1.5, EAVE + 0.35)
    if k.lod < 2:
        with k.use("pink"):
            k.prism(oct_corners(1.35, 1.35, 0.34), -1.5, 1.7)
        with k.use("carved"):
            for z in (GF - 0.1, F2 - 0.1, EAVE + 0.1):
                k.prism(oct_corners(1.4, 1.4, 0.36), z, z + 0.26, bottom=k.lod == 0)
            k.lathe([(0.42, 0), (0.42, h * 0.5), (0.56, h * 0.53), (0.56, h * 0.6), (0.34, h * 0.64), (0.5, h * 0.74), (0.2, h * 0.8), (0.26, h * 0.86), (0.1, h * 0.9), (0, h * 1.05)] if k.lod == 0 else [(0.45, 0), (0.5, h * 0.7), (0, h)],
                    8, 0, 0, EAVE + 0.35, crease=40)


def street(k, p0, p1, plan):
    """A wall line with its axes. plan: ("3" | "2" | "1" | "P", width) from left to right; the widths are scaled to the length."""
    parts = {"3": axis3, "2": axis2, "1": axis1}
    with k.along(p0, p1) as L:
        f = L / sum(w for _, w in plan)
        if k.lod == 2:
            with k.use("stone"):
                k.box(L, 0.4, EAVE + 1.5, L / 2, 0.2, -1.5, top=False)
            with k.use("cream"):
                k.face([(0.3, -0.12, 7.9), (L - 0.3, -0.12, 7.9), (L - 0.3, -0.12, 15.6), (0.3, -0.12, 15.6)])
            with k.use("glass"):
                quads(k, [[(x - 1.4, -0.2, z), (x + 1.4, -0.2, z), (x + 1.4, -0.2, z + h), (x - 1.4, -0.2, z + h)] for x in np.arange(3.5, L - 2, 6.4) for z, h in ((8.2, 2.7), (13.4, 2.2))])
            return
        x = 0
        for kind, w in plan:
            w *= f
            with k.at(x + w / 2):
                stamp(k, parts[kind], round(w, 3))
            x += w
        with k.use("pink"):
            k.box(L, 0.14, 3.2, L / 2, -0.07, -1.5, top=k.lod > 0)
            sweep(k, [(0.14, 1.7), (0.0, 1.85)], [(0, 0), (L, 0)])
        with k.use("carved"):
            path = [(0, 0), (L, 0)]
            sweep(k, [(0, GF - 0.16), (0.16, GF - 0.06), (0.2, GF + 0.08), (0, GF + 0.2)], path)
            sweep(k, [(0, F2 - 0.12), (0.12, F2 - 0.05), (0.12, F2 + 0.05), (0, F2 + 0.12)], path)
            sweep(k, [(0, EAVE - 0.35), (0.12, EAVE - 0.3), (0.34, EAVE - 0.08), (0.38, EAVE + 0.12), (0.3, EAVE + 0.2), (-0.3, EAVE + 0.2), (-0.3, EAVE - 0.3)], path)
        crest(k, (0.3, -0.05, EAVE + 0.18), (L - 0.3, -0.05, EAVE + 0.18), step=0.7, h=0.75, w=0.5, mat="carved")


# ---- roofs --------------------------------------------------------------------------------------------------------------------------------

def zsolnay(k, plane):
    """Green slope with the net of yellow lozenges under the ridge and scattered flowers below."""
    a = plane.area.buffer(-0.12)
    x0, _, x1, H = plane.area.bounds
    c = (x0 + x1) / 2
    lift = 0.035 if k.lod == 0 else 0.1
    net = lattice(x0, x1, H - 0.35, 1.9, 2.7, 2, 0.74 if k.lod == 0 else 0.68, 0.34 if k.lod == 0 else 0, 3 if k.lod == 0 else 0, c)
    lay(k, plane, net, "yellow", lift, a)
    if k.lod == 0:
        lay(k, plane, flowers(x0, x1, 0.7, H * 0.44, 2.1, 1.4, 0.21, c), "yellow", lift, a)


def pavilion(k, plane):
    """Closed net over the whole slope of a pyramid."""
    a = plane.area.buffer(-0.12)
    x0, _, x1, H = plane.area.bounds
    lay(k, plane, lattice(x0, x1, H - 0.3, 1.5, 2.1, 5 if k.lod == 0 else 4, 0.7, 0, 0, (x0 + x1) / 2), "yellow", 0.035 if k.lod == 0 else 0.1, a)


def ridge(k, a, b):
    """Ochre palmettes on a ridge and the spikes at its ends."""
    crest(k, (*a[:2], a[2] + 0.05), (*b[:2], b[2] + 0.05), 0.75, 0.75, 0.5, "ochre")
    for p in (a, b):
        spike(k, 2.6, 0.24, "ochre", *p)


def chimney(k, x, y, z, h=3.4, pots=4, yaw=0):
    if k.lod == 2:
        return
    with k.at(x, y, z, yaw=yaw):
        with k.use("court"):
            k.box(0.55 * pots, 0.8, h)
        with k.use("ochre"), k.nocollide():
            for i in range(pots):
                k.lathe([(0.17, 0), (0.13, 1.0), (0.2, 1.1), (0.2, 1.25), (0.06, 1.4)] if k.lod == 0 else [(0.17, 0), (0.15, 1.3)], 6, (i - (pots - 1) / 2) * 0.5, 0, h, crease=40)


def tri_eye(k, x, y, z, yaw, s=1.0):
    """Small ochre ventilation gable with three round holes."""
    if k.lod:
        return
    with k.at(x, y, z, yaw=yaw, scale=s), k.nocollide():
        g = Polygon([(-0.62, 0), (0.62, 0), (0.66, 0.6), (0.2, 1.2), (0, 1.6), (-0.2, 1.2), (-0.66, 0.6)])
        with k.use("ochre"):
            plate2(k, g, -0.12, 0.7)
        with k.use("iron"):
            for a, b in ((-0.28, 0.35), (0.28, 0.35), (0, 0.85)):
                poly_face(k, Point(a, b).buffer(0.2, quad_segs=2), -0.14)


# ---- porch block with the dome ----------------------------------------------------------------------------------------------------------------

def foiled(x, z, w, h):
    """Pointed lozenge with curved sides, the small windows of the porch block."""
    return Polygon([(x, z), (x + w * 0.2, z + h * 0.16), (x + w * 0.42, z + h * 0.3), (x + w * 0.5, z + h * 0.5), (x + w * 0.42, z + h * 0.7), (x + w * 0.2, z + h * 0.84), (x, z + h), (x - w * 0.2, z + h * 0.84),
                    (x - w * 0.42, z + h * 0.7), (x - w * 0.5, z + h * 0.5), (x - w * 0.42, z + h * 0.3), (x - w * 0.2, z + h * 0.16)])


def basket(w, h, s=1.0):
    """Opening of the porch: upright sides, corners in two hollow steps, level top."""
    a = w / 2
    return Polygon([(-a, 0), (a, 0), (a, h - 1.75 * s), (a - 0.12 * s, h - 1.3 * s), (a - 0.45 * s, h - 0.95 * s), (a - 0.62 * s, h - 0.45 * s), (a - 1.05 * s, h - 0.08 * s), (a - 1.4 * s, h),
                    (-a + 1.4 * s, h), (-a + 1.05 * s, h - 0.08 * s), (-a + 0.62 * s, h - 0.45 * s), (-a + 0.45 * s, h - 0.95 * s), (-a + 0.12 * s, h - 1.3 * s), (-a, h - 1.75 * s)])


def porch_column(k, x, y, h=4.0, r=0.38):
    with k.use("porch"):
        k.lathe([(r * 1.5, 0), (r * 1.5, 0.9), (r * 1.15, 1.0), (r, 1.15), (r, h * 0.72), (r * 1.15, h * 0.74), (r * 1.0, h * 0.78), (r * 1.3, h * 0.88), (r * 1.55, h * 0.97), (r * 1.55, h)] if k.lod == 0 else [(r * 1.3, 0), (r, 1), (r * 1.2, h)], 10, x, y, 0, crease=40)


def big_gable(k):
    """Stone gable with a pair of windows on the cornice of the porch block, front at y = 0."""
    if k.lod == 2:
        with k.use("carved"):
            k.box(3.6, 0.6, 2.6, 0, 0.3); k.face([(-1.8, 0, 2.6), (1.8, 0, 2.6), (0, 0, 5.4)])
        return
    g = Polygon([(-1.95, 0), (1.95, 0), (1.95, 2.2), (1.65, 2.5), (1.45, 3.1), (1.05, 3.5), (0.85, 4.1), (0.35, 4.6), (0, 5.4), (-0.35, 4.6), (-0.85, 4.1), (-1.05, 3.5), (-1.45, 3.1), (-1.65, 2.5), (-1.95, 2.2)])
    ops = [arched(s * 0.68, 0.45, 1.05, 2.5, n=6)[0] for s in (-1, 1)] + [foiled(0, 2.75, 0.8, 1.15)]
    with k.use("carved"):
        poly_face(k, g.difference(shapely.union_all(ops)) if k.lod == 0 else g, 0); rim(k, g, 0, 0.9, inside=False); poly_face(k, g, 0.9, flip=True)
        for o in ops if k.lod == 0 else ():
            rim(k, o, 0, 0.35)
    a = k.rng.random()
    with k.use("glass"):
        for o in ops:
            poly_face(k, o, 0.35 if k.lod == 0 else -0.07, uv0=o.bounds[:2], aux=a)
    if k.lod == 0:
        with k.use("carved"), k.nocollide():
            for x in (-1.35, 0, 1.35):
                colonnette(k, x, -0.06, 0.3, 2.0, 0.1, 5)
            for s in (-1, 1):
                k.lathe([(0.2, 0), (0.2, 0.9), (0.3, 1.0), (0.12, 1.4), (0.22, 1.7), (0, 2.3)], 5, s * 2.35, 0.2, 0.1, crease=40)
            k.lathe([(0.12, 0), (0.24, 0.35), (0.1, 0.55), (0.22, 0.9), (0.08, 1.1), (0.14, 1.3), (0, 1.8)], 6, 0, 0.4, 5.3, crease=50)
            k.box(4.3, 0.5, 0.22, 0, 0.05, 0, bottom=True)
    with k.use("roof"):
        for s in (-1, 1):
            f = [(s * 1.95, 0.9, 2.2), (s * 1.95, 2.0, 2.2), (0, 3.6, 5.0), (0, 0.9, 5.0)]
            k.face(f if s > 0 else f[::-1])
            f = [(s * 1.95, 0.9, 0), (s * 1.95, 2.0, 2.2), (s * 1.95, 0.9, 2.2)]
            k.face(f if s > 0 else f[::-1])


def block_front(k, L):
    """Front of the porch block: porch, round window in its ceramic field, three high windows and the lozenges above them."""
    c = L / 2
    gate = basket(6.4, 5.7)
    ro = shapely.union_all([Point(1.05 * math.cos(a), 9.75 + 1.05 * math.sin(a)).buffer(0.62, quad_segs=2) for a in np.arange(8) * math.pi / 4] + [Point(0, 9.75).buffer(1.2, quad_segs=2)])
    lan = [Polygon([(x - 0.78, 13.75), (x + 0.78, 13.75), (x + 0.78, 16.9), (x + 0.5, 17.6), (x + 0.2, 17.95), (x, 18.35), (x - 0.2, 17.95), (x - 0.5, 17.6), (x - 0.78, 16.9)]) for x in (-2.05, 0, 2.05)]
    loz = [foiled(-1.02, 17.95, 1.5, 2.0), foiled(1.02, 17.95, 1.5, 2.0), foiled(0, 19.55, 1.6, 2.2)]
    ops = [(gate, "open")] + [(p, "window") for p in [ro] + lan + loz]
    with k.at(c):
        with k.use("stone"):
            panel(k, L, TOP + 1.5, ops, 0.4, x=-c, z=-1.5, back=0.9, reveal="porch")
        lo = Polygon([(-3.05, 8.05), (3.05, 8.05), (3.05, 13.3), (-3.05, 13.3)]).difference(ro.buffer(0.42, quad_segs=2)).difference(B(-1.9, 7, 1.9, 8.5))
        up = Polygon([(-2.75, 18.75), (-2.75, 21.7), (2.75, 21.7), (2.75, 18.75), (2.2, 18.75), (0, 22.3), (-2.2, 18.75)]).buffer(0).difference(shapely.union_all(loz).buffer(0.35, quad_segs=1))
        y = -0.04 if k.lod == 0 else -0.12
        tile_field(k, lo, y, 0.16); tile_field(k, up, y, 0.14)
        tile_field(k, B(-1.35, 22.15, 1.35, 23.35), y, 0.12, "gold", "ceramic")
        tile_field(k, Polygon([(-2.3, 5.95), (2.3, 5.95), (2.3, 6.9), (-2.3, 6.9)]), y, 0.12, "gold", "ceramic")
        if k.lod == 0:
            for x in (-2.0, 0, 2.0):
                with k.at(x, 0, 11.3):
                    vines(k, 1.8, 1.95, 4, 7, y=-0.07, thick=0.05)
            for s in (-1, 1):
                with k.at(s * 2.35, 0, 9.4):
                    vines(k, 1.0, 1.8, 2, 4, y=-0.07)
                with k.at(s * 2.1, 0, 20.3):
                    vines(k, 1.1, 1.3, 2, 4, y=-0.07)
            with k.use("carved"):
                for o in [ro] + lan + loz:
                    r = o.buffer(0.2, join_style="mitre", mitre_limit=1.5).simplify(0.03)
                    poly_face(k, r.difference(o), -0.16); rim(k, r, -0.16, 0, inside=False); rim(k, o, -0.16, 0)
                for x in (-3.0, -1.02, 1.02, 3.0):
                    colonnette(k, x, -0.18, 13.6, 3.4, 0.12, 6)
                k.box(6.6, 0.45, 0.2, 0, -0.22, 13.5, bottom=True)
                poly_face(k, gate.buffer(0.3, join_style="mitre").intersection(B(-9, 0, 9, 9)).difference(gate), -0.12)
                gate_rim(k, gate.buffer(0.3, join_style="mitre").intersection(B(-9, 0, 9, 9)), 0, -0.12); gate_rim(k, gate, -0.12, 0)
            with k.use("ceramic"):                                    # coat of arms
                poly_face(k, Polygon([(-0.42, 23.2), (-0.42, 22.6), (0, 22.2), (0.42, 22.6), (0.42, 23.2)]), -0.1)
            with k.use("redbrick"):
                poly_face(k, Polygon([(-0.36, 23.14), (-0.36, 22.95), (0.0, 22.95), (0.0, 23.14)]).union(B(-0.36, 22.6, 0, 22.75)), -0.12)
        for s in (-1, 1):
            porch_column(k, s * 3.25, 0.5)
        with k.use("carved"):
            for a, b in ((-c, -3.0), (3.0, c)):
                sweep(k, [(0, 18.0), (0.2, 18.1), (0.24, 18.25), (0, 18.4)], [(a, 0), (b, 0)])
        with k.at(0, -0.12, TOP + 0.35):
            stamp(k, big_gable)


def block_cant(k, L, porch=True):
    """Slanting side of the porch block: smaller arch, brick field with one window, lozenge window in ceramic, ceramic gable."""
    c = L / 2
    gate = basket(3.3, 5.5, 0.62)
    win, eye = arched(0, 8.15, 1.4, 2.9, n=6), foiled(0, 18.85, 1.5, 2.3)
    ops = ([(gate, "open")] if porch else []) + [win, (eye, "window")]
    with k.at(c):
        with k.use("stone"):
            panel(k, L, TOP + 1.5, ops, 0.36, x=-c, z=-1.5, back=1.15, reveal="porch")
        f = toothed(-1.85, 1.85, 8.0, 15.4) if k.lod == 0 else B(-1.85, 8.0, 1.85, 15.4)
        f = f.difference(ogee_head(win[0], 0.3)).difference(B(-1.0, 14.6, 1.0, 17))
        y = -0.03 if k.lod == 0 else -0.12
        if k.lod < 2:
            with k.use("cream"):
                poly_face(k, f, y)
        tile_field(k, B(-1.75, 18.55, 1.75, 21.6).difference(eye.buffer(0.35, quad_segs=1)), y, 0.14)
        plaque = Polygon([(-0.7, 15.0), (0.7, 15.0), (0.75, 15.5), (0.4, 15.95), (-0.4, 15.95), (-0.75, 15.5)])
        tile_field(k, plaque, y, 0.12, "gold", "ceramic")
        if k.lod == 0:
            framed(k, win, 0.36)
            with k.use("carved"):
                poly_face(k, plaque.buffer(0.22, join_style="mitre").difference(plaque), -0.1); rim(k, plaque.buffer(0.22, join_style="mitre"), -0.1, 0, inside=False)
                r = eye.buffer(0.2, join_style="mitre", mitre_limit=1.5)
                poly_face(k, r.difference(eye), -0.14); rim(k, r, -0.14, 0, inside=False); rim(k, eye, -0.14, 0)
            for s in (-1, 1):
                for z in (18.7, 20.4):
                    with k.at(s * 1.2, 0, z):
                        vines(k, 0.9, 1.0, 2, 3, y=-0.06)
            for s in (-1, 1):
                tile_field(k, B(s * 1.05 - 0.75, 5.95, s * 1.05 + 0.75, 6.9), y, 0.12, "gold", "ceramic")
        with k.at(0, 0, 21.95):
            stamp(k, little_gable, 1.9, 3.2)
        with k.use("carved"):
            sweep(k, [(0, 18.0), (0.2, 18.1), (0.24, 18.25), (0, 18.4)], [(0 - c, 0), (c, 0)])


def lantern(k, x, y, z):
    """Ceramic lantern, 9 m high: gallery with eight sides, eight columns with little gables, neck, ribbed onion, spike."""
    with k.at(x, y, z), k.use("ochre"), k.nocollide():
        if k.lod == 2:
            k.lathe([(1.6, 0), (1.5, 4.4), (0.6, 5.0), (1.15, 6.1), (0.25, 7.0), (0, 9.1)], 14)
            return
        k.prism(oct_corners(3.9, 3.9, 1.14), 0, 0.3); k.prism(oct_corners(3.1, 3.1, 0.91), 0.3, 1.45)
        k.prism(oct_corners(3.4, 3.4, 1.0), 1.3, 1.5, bottom=True)
        for a in k.ring(8, 1.32, start=22.5):
            k.lathe([(0.2, 0), (0.12, 0.2), (0.12, 1.7), (0.22, 1.95)], 6, 0, 0, 1.5, crease=40)
        side = 3.0 * math.tan(math.radians(22.5))
        for a in k.ring(8, 1.42, start=0):
            g = Polygon([(-side / 2, 0), (side / 2, 0), (side / 2, 0.75), (0, 1.35), (-side / 2, 0.75)]).difference(Polygon([(-0.4, -1), (0.4, -1), (0.4, 0.15), (0, 0.7), (-0.4, 0.15)]))
            with k.at(0, 0, 3.4):
                poly_face(k, g, 0); poly_face(k, g, 0.16, flip=True)
            if k.lod == 0:
                crest(k, (-side / 2, -0.03, 0.3), (side / 2, -0.03, 0.3), 0.3, 0.5, 0.2, "gold")
        for a in k.ring(8, 1.5, start=22.5):
            k.lathe([(0.14, 0), (0.08, 0.5), (0.17, 0.7), (0, 1.25)], 5, 0, 0, 3.6, crease=40)
        k.lathe([(1.42, 4.1), (0.75, 4.35), (0.62, 4.9), (0.72, 5.25), (0.8, 5.35)], 16, crease=40)
        k.flat(oct_corners(3.0, 3.0, 0.88), 4.1, up=False)
        n, prof = 32 if k.lod == 0 else 14, [(0.6, 5.35), (0.98, 5.6), (1.18, 6.0), (1.1, 6.4), (0.75, 6.75), (0.4, 6.9)]
        rib = lambda t: 1.0 + 0.055 * abs(math.cos(8 * t)) if k.lod == 0 else 1.0
        A = np.linspace(0, 2 * math.pi, n + 1)
        P = np.array([[(r * rib(t) * math.cos(t), r * rib(t) * math.sin(t), h) for t in A] for r, h in prof])
        q = [[P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]] for i in range(len(prof) - 1) for j in range(n)]
        quads(k, q)
        k.flat([(0.98 * math.cos(t), 0.98 * math.sin(t)) for t in A[:-1]], 5.55, up=False)
        k.lathe([(0.55, 6.85), (0.3, 7.0), (0.2, 7.3), (0.34, 7.45), (0.18, 7.6), (0.16, 8.1), (0.3, 8.25), (0.14, 8.4), (0.1, 8.7), (0.2, 8.8), (0, 9.4)], 8, crease=40)
        with k.use("gold"):
            if k.lod == 0:
                for a in k.ring(16, 1.2):
                    tris(k, [[(-0.07, 0.04, 5.8), (0.07, 0.04, 5.8), (0, -0.16, 5.98)], [(0.07, 0.04, 5.8), (-0.07, 0.04, 5.8), (0, 0.04, 6.1)], [(-0.07, 0.04, 6.2), (0.07, 0.04, 6.2), (0, -0.14, 6.42)]])


def dome_tiles(k, sh, eye):
    """Net of lozenges round the crown with long drops, flowers in rows below."""
    a = sh.area(0.14)
    H, w = sh.run[-1], sh.width * 0.66
    n = max(2, round(w / 1.15))
    d = w / n
    lift = 0.04 if k.lod == 0 else 0.1
    net = lattice(-w / 2, w / 2, H - 0.15, d, 1.45, 3, 0.6, 0, 3 if k.lod == 0 else 0, d / 2 * (n % 2 == 0))
    lay(k, sh, sh.cut([g for g in net]), "yellow", lift, a)
    if k.lod == 0:
        lay(k, sh, sh.cut(flowers(-sh.width / 2, sh.width / 2, 0.8, H - 6.6, 1.7, 1.35, 0.2)), "yellow", lift, a)


def porch_block(k):
    for i, (a, b) in enumerate(zip(T, T[1:] + T[:1])):
        with k.along(a, b) as L:
            if i == 0:
                block_front(k, L)
            elif i in (1, 7):
                block_cant(k, L)
            else:
                back = i in (3, 4, 5)
                with k.use("plaster" if back else "stone"):
                    k.wall(L, TOP - 14, z=14)
                if i in (2, 6):
                    with k.at(L / 2, -0.12, TOP + 0.35):
                        stamp(k, big_gable)
                    tile_field(k, B(L / 2 - 1.3, 21.9, L / 2 + 1.3, 23.3), -0.04 if k.lod == 0 else -0.12, 0.12, "gold", "ceramic")
    with k.use("carved"):
        if k.lod < 2:
            sweep(k, [(0, TOP - 0.3), (0.14, TOP - 0.24), (0.36, TOP - 0.02), (0.42, TOP + 0.2), (0.3, TOP + 0.32), (-0.35, TOP + 0.32), (-0.35, TOP - 0.2)], T, True)
            sweep(k, [(0, 21.75), (0.12, 21.82), (0.12, 21.95), (0, 22.02)], T, True)
            for a, b in zip(T, T[1:] + T[:1]):
                if a == T[0] or a == T[7] or a == T[1]:
                    with k.along(a, b) as L:
                        sweep(k, [(0, GF - 0.16), (0.2, GF - 0.06), (0.24, GF + 0.08), (0, GF + 0.2)], [(0, 0), (L, 0)])
    for i, (a, b) in enumerate(zip(T, T[1:] + T[:1])):
        with k.along(a, b) as L:
            crest(k, (0.7, -0.05, TOP + 0.3), (L - 0.7, -0.05, TOP + 0.3), 0.75, 0.85, 0.55, "white" if i in (3, 4, 5) else "carved")
    for i, p in enumerate(T):                                         # piers with eight sides at the corners, and the four figures on them
        d = np.subtract(p, M) / np.linalg.norm(np.subtract(p, M))
        x, y = np.asarray(p) - d * 0.35
        front = i in (0, 1, 2, 7)
        with k.at(x, y, yaw=math.degrees(math.atan2(d[1], d[0])) + 90):
            with k.use("stone"):
                if k.lod < 2:
                    k.prism(oct_corners(1.5, 1.5, 0.44), -1.5 if front else 16, TOP + 0.5)
            with k.use("pink"):
                if k.lod < 2 and front:
                    k.prism(oct_corners(1.7, 1.7, 0.5), -1.5, 1.7)
            if k.lod < 2:
                with k.use("carved"):
                    for z in ((GF, 18.2, 21.9, TOP + 0.25) if front else (18.2, TOP + 0.25)):
                        k.prism(oct_corners(1.8, 1.8, 0.53), z - 0.1, z + 0.2, bottom=k.lod == 0)
                    if front:
                        k.lathe([(0.55, 0), (0.55, 0.15), (0.42, 0.3), (0.42, 0.75), (0.55, 0.85), (0.55, 0.95)], 8, 0, 0, TOP + 0.5, crease=30)
                    else:
                        k.lathe([(0.5, 0), (0.45, 1.6), (0.6, 1.8), (0.25, 2.2), (0.4, 2.6), (0, 3.4)], 7, 0, 0, TOP + 0.5, crease=40)
            if front and k.lod < 2:
                with k.use("statue"), k.nocollide():
                    k.statue(2.75, "standing" if i % 2 else "robe", 0, 0, TOP + 1.42, res=0.06, tris=700)
    rings = [(1.0, TOP + 0.2), (0.86, 25.2), (0.74, 27.1), (0.665, 29.2), (0.668, 31.0), (0.64, 32.4), (0.57, 33.9), (0.46, 35.2), (0.33, 36.2), (0.17, 37.1)]
    if k.lod == 2:
        rings = [rings[i] for i in (0, 3, 5, 7, 9)]
    sh = flat_dome(k, T, M, rings, "roof")
    if k.lod < 2:
        for i, s in enumerate(sh):
            dome_tiles(k, s, i)
        if k.lod == 0:
            for i in (0, 1, 2, 3, 5, 6, 7):
                s = sh[i]
                p = s(np.array([[0.0, s.run[-1] - 3.0]]), 0.1)[0]
                tri_eye(k, *(p - [0, 0, 0.5]), math.degrees(math.atan2(s.out[1], s.out[0])) + 90, 0.95)
    lantern(k, *M, 37.1)


def porch(k):
    """Open hall behind the three arches: mosaic floor, marble steps between ceramic railings, green door, white and ochre ceiling."""
    I = Polygon([(-11.0, -41.5), (-2.4, -41.5), (1.5, -37.9), (1.5, -34.0), (-1.2, -31.4), (-12.2, -31.4), (-14.9, -34.0), (-14.9, -37.9)])
    c = list(shapely.geometry.polygon.orient(I).exterior.coords)
    H, F, P = 6.9, 0.1, 1.15
    with k.use("mosaic"):
        k.flat(Polygon([(-12.4, -43.0), (-1.0, -43.0), (3.4, -39.2), (3.4, -30.5), (-16.8, -30.5), (-16.8, -39.2)]), F)
    with k.use("pink"):                                               # edge of the floor to the pavement
        k.prism(Polygon([(-12.4, -43.0), (-1.0, -43.0), (3.4, -39.2), (3.4, -30.5), (-16.8, -30.5), (-16.8, -39.2)]), -1.0, F, top=False)
    if k.lod == 2:
        return
    with k.use("white"):
        k.flat(I, H, up=False)
    gates = {0: basket(6.4, 5.7), 1: basket(3.3, 5.5, 0.62), 7: basket(3.3, 5.5, 0.62)}
    for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
        mid = (np.add(a, b) / 2)
        kind = {(-6.7, -41.5): 0, (-0.45, -39.7): 1, (-12.95, -39.7): 7}.get((round(mid[0], 2), round(mid[1], 2)))
        with k.along(b, a) as L:                                       # seen from inside
            if kind is not None:
                with k.use("porch"):
                    poly_face(k, B(0, F, L, H).difference(shapely.affinity.translate(gates[kind].buffer(0.05, join_style="mitre"), L / 2, 0)), 0)
            elif abs(mid[1] + 31.4) < 0.1:                             # back wall with the door
                door = basket(2.9, 4.5, 0.7)
                with k.at(L / 2, 0, P):
                    with k.use("redbrick"):
                        poly_face(k, B(-L / 2, 0, L / 2, H - P).difference(door), 0)
                    with k.use("porch"):
                        poly_face(k, B(-L / 2, F - P, L / 2, 0), 0)    # beside the landing
                        rim(k, door, 0, 0.35)
                        ring = door.buffer(0.55, join_style="mitre", mitre_limit=1.5).intersection(B(-9, 0, 9, 9)).difference(door)
                        plate2(k, ring, -0.12, 0)
                        for x in (-2.95, 2.95):
                            k.lathe([(0.42, 0), (0.42, 0.7), (0.32, 0.8), (0.3, 3.0), (0.42, 3.3), (0.46, 3.6), (0.46, 3.8)], 10, x, 0.0, 0, crease=40)
                        k.box(L, 0.5, 0.5, 0, -0.1, H - P - 0.5, bottom=True)
                    with k.use("green"):
                        poly_face(k, door.intersection(B(-3, 0, 3, 3.0)), 0.35, uv0=(-1.45, 0))
                        k.box(2.9, 0.12, 0.22, 0, 0.3, 2.95, bottom=True)
                        for x in (-0.72, 0, 0.72):
                            k.box(0.09, 0.08, 2.95, x, 0.31, 0, top=False)
                    with k.use("glass"):
                        poly_face(k, door.intersection(B(-3, 3.0, 3, 9)), 0.35, uv0=(-1.45, 3.0), aux=0.31)
            else:
                with k.use("redbrick"):
                    poly_face(k, B(0, F, L, H), 0)
                with k.use("porch"):
                    k.box(L, 0.12, 1.7, L / 2, -0.06, F); k.box(L, 0.3, 0.5, L / 2, -0.15, H - 0.5, bottom=True)
                    for x in (0.05, L - 0.05):
                        k.lathe([(0.42, 0), (0.42, 1.7), (0.32, 1.8), (0.3, 4.6), (0.45, 4.9), (0.48, 5.3), (0.48, 5.6)], 8, x, 0, F, crease=40)
    x0, W, n, run = -6.7, 6.2, 7, 0.34                                 # marble steps up to the door
    y0 = -31.4 - 1.9 - n * run
    with k.use("marble"):
        for i in range(n):
            e = 0.28 * (n - 1 - i) if i < 2 else 0
            k.box(W + 0.5 * (2 - i) if i < 2 else W, -31.4 - (y0 + i * run) + 0.02, (P - F) / n, x0, (y0 + i * run - 31.4) / 2, F + i * (P - F) / n)
        k.box(8.6, 1.9, P - F - 0.002, x0, -31.4 - 0.95, F)
    if k.lod:
        return
    top, foot = -31.4 - 1.9, y0 + 0.55
    for s in (-1, 1):
        x = x0 + s * (W / 2 + 0.28)
        with k.use("marble"):                                          # sloping cheek
            with k.at(x - 0.24, 0, 0, yaw=90):
                k.plate(Polygon([(foot, F), (top + 0.35, F), (top + 0.35, P + 0.28), (top - 0.1, P + 0.28), (foot, F + 0.42)]), 0.48, y=-0.48)
        with k.use("gold"):
            for y, z in ((foot + 0.22, F + 0.42), (top + 0.1, P + 0.28), (-31.9, P)):
                k.box(0.34, 0.34, 0.95, x, y, z)
                k.lathe([(0.12, 0), (0.24, 0.15), (0.1, 0.3), (0.19, 0.5), (0.08, 0.66), (0, 0.9)], 6, x, y, z + 0.95, crease=50)
            a, b = np.array([x, foot + 0.3, F + 0.55]), np.array([x, top, P + 0.4])
            k.beam(a + [0, 0, 0.7], b + [0, 0, 0.7], 0.16, 0.14); k.beam(a, b, 0.2, 0.14)
            for t in np.linspace(0.15, 0.85, 4):
                p = a + (b - a) * t
                k.tube([p, p + [0, 0.12, 0.25], p + [0, -0.1, 0.45], p + [0, 0, 0.7]], 0.06, 4, caps=False)
            k.beam((x, top + 0.2, P + 1.0), (x, -31.9, P + 0.95), 0.16, 0.14); k.beam((x, top + 0.2, P + 0.25), (x, -31.9, P + 0.2), 0.2, 0.14)
            for t in np.linspace(0.2, 0.8, 3):
                y = top + 0.2 + (-31.9 - top - 0.2) * t
                k.tube([(x, y, P + 0.3), (x, y + 0.1, P + 0.5), (x, y - 0.1, P + 0.75), (x, y, P + 0.95)], 0.06, 4, caps=False)
        with k.use("iron"), k.nocollide():
            k.cylinder(0.05, 1.5, x, top + 0.1, P + 2.05, 6)
        with k.use("lamp"), k.nocollide():
            k.sphere(0.17, x, top + 0.1, P + 3.75, 7)
            for t in range(4):
                k.sphere(0.15, x + 0.33 * math.cos(t * math.pi / 2 + 0.6), top + 0.1 + 0.33 * math.sin(t * math.pi / 2 + 0.6), P + 3.25, 6)
        k.lamp(x, top - 0.5, P + 3.4, 11)
    ceil = lambda uv, lift: np.column_stack([x0 + uv[:, 0], -36.6 - uv[:, 1], np.full(len(uv), H - lift)])
    ell = lambda x, y, a, b: Polygon([(x + a * math.cos(t), y + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
    petals = []
    for i in range(8):
        t = math.pi / 4 * i
        for r, w in ((1.5, 0.75), (3.6, 1.1)):
            u = np.array([math.cos(t + (r > 2) * math.pi / 8), math.sin(t + (r > 2) * math.pi / 8)]); v = np.array([-u[1], u[0]])
            m = u * r * np.array([1.25, 0.95])
            petals.append(Polygon([m - u * 0.95, m + v * w * 0.55, m + u * 1.05, m - v * w * 0.55]))
    room = shapely.affinity.scale(shapely.affinity.translate(I, -x0, 36.6), 1, -1, origin=(0, 0)).buffer(-0.3)
    lay(k, ceil, petals, "gold", 0.02, room)
    lay(k, ceil, [ell(0, 0, 0.6, 0.5)], "gold", 0.03)
    for i in range(16):
        t = math.pi / 8 * i
        c0 = np.array([math.cos(t), math.sin(t)])
        r = 2.55 if i % 2 else 4.4
        lay(k, ceil, [lozenge(c0[0] * r * 1.2, c0[1] * r * 0.85, 0.5, 0.8, 0.45), lozenge(c0[0] * (r - 0.8) * 1.2, c0[1] * (r - 0.8) * 0.85, 0.3, 0.3)], "vine", 0.03, room)
    floor = lambda uv, lift: np.column_stack([x0 + uv[:, 0], -38.6 + uv[:, 1], np.full(len(uv), F + lift)])
    ring = B(-6.8, -2.3, 6.8, 1.0)
    lay(k, floor, [ring.difference(ring.buffer(-0.25, join_style="mitre"))] + [lozenge(x, -0.65, 2.2, 1.7, 0.72) for x in (-4.6, -1.55, 1.55, 4.6)] + [lozenge(x, -0.65, 0.9, 0.7) for x in (-4.6, -1.55, 1.55, 4.6)], "blue", 0.012)


# ---- corner turret, wings, courts --------------------------------------------------------------------------------------------------------------

def turret(k):
    """Small dome with eight sides over the cut corner."""
    d = np.subtract(CB, CA) / np.hypot(*np.subtract(CB, CA))
    m = (np.add(CA, CB) / 2) + np.array([-d[1], d[0]]) * 3.55
    r = 3.55 / math.cos(math.radians(22.5))
    a0 = math.atan2(d[1], d[0]) - math.pi / 2
    c = [(m[0] + r * math.cos(a0 + math.radians(22.5 + 45 * i)), m[1] + r * math.sin(a0 + math.radians(22.5 + 45 * i))) for i in range(8)]
    rings = [(1.0, EAVE - 0.1), (0.82, 19.2), (0.68, 20.6), (0.625, 21.6), (0.64, 22.6), (0.6, 23.5), (0.48, 24.3), (0.3, 24.9), (0.14, 25.2), (0.05, 25.9)]
    if k.lod == 2:
        rings = [rings[i] for i in (0, 3, 5, 7, 9)]
    sh = flat_dome(k, c, m, rings, "roof", rib_w=0.17, knobs=0.4)
    if k.lod < 2:
        for s in sh:
            a, H, w = s.area(0.1), s.run[-1], s.width * 0.64
            lay(k, s, s.cut(lattice(-w / 2, w / 2, H - 1.0, w / 2, 1.05, 2, 0.5, 0, 2 if k.lod == 0 else 0, w / 4)), "yellow", 0.03 if k.lod == 0 else 0.1, a)
            if k.lod == 0:
                lay(k, s, s.cut(flowers(-w, w, 0.7, H - 3.4, 0.9, 0.62, 0.15)), "yellow", 0.03, a)
    spike(k, 2.7, 0.27, "ochre", *m, 25.7)


def court_wall(k, p0, p1, n, top=EAVE - 0.4):
    """Yellow plaster with brick frames and two rows of windows, facing a court."""
    with k.along(p0, p1) as L:
        if k.lod == 2:
            with k.use("plaster"):
                k.wall(L, top + 1.5, z=-1.5)
            return
        ops = []
        for i in range(n):
            x = L * (i + 0.5) / n
            ops += [arched(x, 4.0, 1.5, 2.7, n=3), arched(x, 8.6, 1.5, 3.3, n=3)] + [arched(x + s * 0.8, 13.6, 1.05, 2.4, n=3) for s in (-1, 1)]
        with k.use("plaster"):
            panel(k, L, top - 2.6, ops, 0.25, z=2.6)
        with k.use("court"):
            k.wall(L, 4.1, z=-1.5)
            if k.lod == 0:
                for o in ops:
                    r = o[0].buffer(0.24, join_style="mitre", mitre_limit=1.5).simplify(0.03).difference(o[0])
                    poly_face(k, r, -0.03)
                for i in range(n + 1):
                    k.box(0.3, 0.1, top - 2.6, min(max(L * i / n, 0.15), L - 0.15), -0.05, 2.6, top=False)
        with k.use("tin"):
            sweep(k, [(0, top - 0.3), (0.35, top - 0.1), (0.35, top + 0.1), (0, top + 0.1)], [(0, 0), (L, 0)])


def build(k):
    materials(k)
    with k.at(scale=(1, 1, FIT)):
        body(k)


def body(k):
    left0 = [("P", 1.1), ("3", 7.8), ("2", 4.9), ("3", 7.8), ("2", 4.9), ("3", 7.8)]
    # Ulloi ut
    street(k, CB, (-50.4, -38.6), [("1", 4.4)])
    street(k, (-50.4, -38.6), (-15.8, -38.6), left0[1:])
    street(k, (2.4, -38.6), (28.2, -38.9), [("3", 7.8), ("2", 4.9), ("3", 7.8), ("2", 4.9)])
    street(k, (28.2, -38.9), (33.4, -37.0), [("1", 5.5)])
    street(k, CA, CB, [("1", 3.8)])
    # Kinizsi utca (right) and Hogyes Endre utca (left)
    r0, r1 = np.array([33.4, -37.0]), np.array([56.9, 37.0])
    rp = lambda t: tuple(r0 + (r1 - r0) * t)
    street(k, tuple(r0), rp(0.075), [("1", 5.8)])
    street(k, rp(0.075), tuple(r1), [("2", 4.9), ("3", 7.8)] * 5 + [("2", 4.9)])
    l0, l1 = np.array([-40.7, 37.4]), np.array(CA)
    lp = lambda t: tuple(l0 + (l1 - l0) * t)
    street(k, tuple(l0), lp(0.945), [("2", 4.9), ("3", 7.8)] * 5 + [("2", 4.9)])
    street(k, lp(0.945), CA, [("1", 4.1)])
    for p in ((-50.4, -38.6), (28.2, -38.9), rp(0.075), lp(0.945), tuple(r1), tuple(l0)):
        with k.at(*p):
            stamp(k, pier)
    porch_block(k)
    porch(k)
    turret(k)
    # roofs: front wings
    z = EAVE - 0.25
    e = 0.45
    R0, R1 = (-42.0, -29.6, RIDGE), (-21.6, -29.6, RIDGE)
    hip(k, (-50.6, -38.6 + e, z), (-15.7, -38.6 + e, z), (-15.7, -20.9, z), (-42.4, -20.9, z), R0, R1, ornament=zsolnay, far="net")
    ridge(k, R0, R1)
    Q0, Q1 = (8.2, -29.6, RIDGE), (22.0, -29.6, RIDGE)
    hip(k, (2.3, -38.6 + e, z), (30.6, -38.9 + e, z), (30.0, -20.9, z), (2.3, -20.9, z), Q0, Q1, ornament=zsolnay, far="net")
    ridge(k, Q0, Q1)
    # left wing: outer line lp, inner line (-42.2, -21.1) .. (-33.4, 21.6)
    n = np.array([-(l1 - l0)[1], (l1 - l0)[0]]) / np.linalg.norm(l1 - l0)      # inwards
    A, D = np.array(lp(0.17)), np.array(lp(0.93))
    s0, s1 = np.array(lp(0.24)) + n * 5.9, np.array(lp(0.83)) + n * 5.9
    hip(k, (*(A + n * e), z), (*(D + n * e), z), (*(D + n * 11.6), z), (*(A + n * 11.6), z), (*s0, RIDGE - 0.6), (*s1, RIDGE - 0.6), ornament=zsolnay, far="net")
    ridge(k, (*s0, RIDGE - 0.6), (*s1, RIDGE - 0.6))
    E0, E1 = np.array(lp(0.0)) , np.array(lp(0.175))
    top = tuple((E0 + E1) / 2 + n * 6.6) + (RIDGE + 0.4,)
    hip(k, (*(E0 + n * e), z), (*(E1 + n * e), z), (*(E1 + n * 13.0), z), (*(E0 + n * 13.0), z), top, top, ornament=pavilion, far="net")
    spike(k, 2.6, 0.24, "ochre", *top)
    # right wing
    n2 = np.array([-(r1 - r0)[1], (r1 - r0)[0]]) / np.linalg.norm(r1 - r0)
    A, D = np.array(rp(0.06)), np.array(rp(0.84))
    s0, s1 = np.array(rp(0.16)) + n2 * 6.0, np.array(rp(0.77)) + n2 * 6.0
    hip(k, (*(A + n2 * e), z), (*(D + n2 * e), z), (*(D + n2 * 11.8), z), (*(A + n2 * 11.8), z), (*s0, RIDGE - 0.6), (*s1, RIDGE - 0.6), ornament=zsolnay, far="net")
    ridge(k, (*s0, RIDGE - 0.6), (*s1, RIDGE - 0.6))
    E0, E1 = np.array(rp(0.835)), np.array(rp(1.0))
    top = tuple((E0 + E1) / 2 + n2 * 6.3) + (RIDGE + 0.4,)
    hip(k, (*(E0 + n2 * e), z), (*(E1 + n2 * e), z), (*(E1 + n2 * 12.4), z), (*(E0 + n2 * 12.4), z), top, top, ornament=pavilion, far="net")
    spike(k, 2.6, 0.24, "ochre", *top)
    # back wing at the right: from the end of Kinizsi utca along the neighbours
    hip(k, (14.7, 34.6, z), (41.6, 25.8, z), (49.3, 36.2, z), (18.9, 46.2, z), (24.0, 38.0, RIDGE - 2.5), (40.0, 32.7, RIDGE - 2.5), ornament=None)
    # decks behind the porch block, gutters behind the cornices
    with k.use("tin"):
        k.flat(Polygon([(-16.0, -38.0), (2.6, -38.0), (2.6, -20.9), (-16.0, -20.9)]).difference(Polygon(T).buffer(-0.5)), EAVE - 0.3)
        k.flat(Polygon([(-56.3, -35.2), (-54.7, -38.4), (-15.8, -38.4), (-15.8, -20.9), (-42.0, -20.9), (-33.2, 21.8), (-30.4, 21.2), (-27.2, 34.1), (-40.6, 37.2)]), EAVE - 0.32)
        k.flat(Polygon([(2.4, -38.4), (30.1, -38.8), (33.2, -36.9), (56.7, 36.9), (50.2, 39.2), (49.3, 36.3), (18.9, 46.3), (14.4, 34.6), (41.6, 25.7), (35.3, 4.7), (33.8, -1.6), (26.3, -22.0), (2.4, -20.9)]), EAVE - 0.32)
    # courts
    court_wall(k, (-27.0, -21.0), (-42.2, -21.1), 3)
    court_wall(k, (-42.2, -21.1), (-33.4, 21.6), 8)
    court_wall(k, (-33.4, 21.6), (-30.6, 21.0), 1)
    court_wall(k, (-30.6, 21.0), (-27.2, 34.1), 3)
    court_wall(k, (-27.2, 34.1), (-40.7, 37.4), 3)
    court_wall(k, (26.3, -22.1), (12.2, -21.5), 3)
    court_wall(k, (33.8, -1.6), (26.3, -22.1), 4)
    court_wall(k, (41.6, 25.7), (35.3, 4.7), 4)
    court_wall(k, (14.4, 34.6), (41.6, 25.7), 5)
    court_wall(k, (18.9, 46.4), (14.4, 34.6), 2)
    court_wall(k, (49.3, 36.3), (18.9, 46.4), 6)
    court_wall(k, (56.9, 37.0), (50.2, 39.3), 1)
    court_wall(k, (50.2, 39.3), (49.3, 36.3), 1)
    court_wall(k, (35.3, 4.7), (33.8, -1.6), 1)
    with k.use("plaster"):                                            # round stair with a copper onion, joined to the wing
        k.prism(Polygon([(28.6, 0.2), (34.0, -1.4), (35.4, 4.5), (28.6, 6.0)]), -1.5, 16.0)
        cx, cy, r = 28.6, 3.0, 3.1
        k.cylinder(r, 21.5, cx, cy, -1.5, 16, top=False)
    with k.use("copper"):
        k.lathe([(3.5, 19.9), (3.4, 20.2), (1.6, 21.4), (1.3, 22.0), (1.9, 23.2), (1.8, 24.4), (0.9, 25.4), (0.3, 26.2), (0.12, 27.4), (0, 28.6)], 16, cx, cy, crease=50)
    # the hall in the middle: brick ring with tiled slopes, glass roof
    hall = Polygon([(-27.4, -21.0), (-27.4, 19.1), (-24.5, 22.3), (9.5, 23.4), (12.1, 20.1), (12.6, -21.0)])
    for a, b, n_ in (((-27.4, 19.1), (-27.4, -21.0), 7), ((-24.5, 22.3), (-27.4, 19.1), 1), ((9.5, 23.4), (-24.5, 22.3), 6), ((12.1, 20.1), (9.5, 23.4), 1), ((12.6, -21.0), (12.1, 20.1), 7)):
        court_wall(k, a, b, n_)
    out, inn = [(-27.2, 22.4), (-27.2, -21.0), (12.4, -21.0), (12.4, 23.2)], [(-22.0, 17.2), (-22.0, -17.0), (7.2, -17.0), (7.2, 18.0)]
    with k.use("roof"):
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*out[i], z), (*out[j], z), (*inn[j], 23.0), (*inn[i], 23.0)])
    with k.use("tin"):
        if k.lod < 2:
            k.prism(Polygon(inn[::-1]) if not Polygon(inn).exterior.is_ccw else Polygon(inn), 22.6, 23.4, top=False)
    with k.use("glassroof"):
        a, b, c, d = [(*p, 23.4) for p in inn]
        p, q = (-7.4, -9.0, 28.0), (-7.4, 10.0, 28.0)
        for f in ([a, b, p, q], [b, c, p], [c, d, q, p], [d, a, q]):
            k.face(f)
    if k.lod < 2:
        with k.use("tin"):
            k.beam(p, q, 0.5, 0.4)
            for f in ((a, q), (d, q), (b, p), (c, p)):
                k.beam(*f, 0.3, 0.2)
    chimney(k, -19.5, -25.0, 21.5, 7.0, 4); chimney(k, 6.0, -25.4, 21.5, 7.0, 4); chimney(k, -34.0, -27.5, 25.0, 3.6, 5); chimney(k, 14.5, -27.4, 25.0, 3.6, 5)
    chimney(k, -44.6, -26.0, 21.0, 7.2, 3); chimney(k, -39.0, 4.0, 24.0, 4.0, 4, 78); chimney(k, 39.0, 6.0, 24.0, 4.0, 4, 73); chimney(k, 32.5, -14.0, 24.0, 4.0, 4, 73)
    # floodlights: dome and porch block in full light, wings weaker
    k.flood(-6.7, -58, 1.0, 330); k.flood(-22, -52, 0.5, 170); k.flood(9, -52, 0.5, 170); k.flood(-38, -50, 0.5, 120); k.flood(24, -50, 0.5, 110)
    for x, y in ((-18, -45), (4.6, -45), (-20, -30), (6, -30)):
        k.flood(x, y, 24.5 if y > -40 else 19.0, 45)


if __name__ == "__main__":
    floor = [(-12.2, -42.8), (-1.2, -42.8), (3.2, -39.0), (3.2, -30.8), (-16.6, -30.8), (-16.6, -39.0)]
    write("applied_arts", build, cut=[floor], info={"name": "Museum of Applied Arts", "year": 1896, "architect": "Odon Lechner, Gyula Partos"})
