"""Vajdahunyad Castle on the island in the City Park lake (Ignac Alpar, 1896 in wood, 1904-1908 in stone): Romanesque, Gothic, Renaissance and Baroque side by side.

Run from pipeline/: python landmarks/vajdahunyad.py [preview]

Plan: outlines of OpenStreetMap, one for each part; the names below are those of the map. z = 0 is the foot of the lake front, 103.1 m above the sea; the court lies at z = 3.3.
Heights above z = 0 (metres). P: solved from photographs 01 and 14 with the plan as the scale, and compared with docs/landmarks.md.
  Nyebojsza tower: battlements 31.3, tip of the roof 45.2 (docs 31.8 and 45.7; own solution 30.7 and 44.7)
  Gothic palace: floor of the bays 10, their walls to 16.6, eaves 20.4, ridge 31.6 (docs 20.4 and 32.2; own 20.1 and 30.6); chapel eaves 18.5, ridge 25
  Apostles' tower: brick from 20.5, gallery 24, eaves 26, tip of the needle 46 (docs 44.3; own 46.6)
  gate tower: 37 m above the court (Wikipedia) = 40.3; gate wall 10.5 m wide (Wikipedia), 9.5 high; blunt tower eaves 21.7, tip 26
  Baroque wing: eaves 18.4, north dome to 32.5, middle pavilion to 38, German tower: Wikipedia says 50 m, photographs give rather 41 to 45 above the ground; 46 is used
  Jak chapel: portal gable 10.3, bell tower 19.5 above the court (photographs 06 and 07, from the width of the front, 13.5 m)
Guessed: the backs that no photograph shows (outer side of the cloister and of the knights' house), the two courtyards of the Baroque wing.
Anonymus stands where photograph 13 was taken, give or take 5 m.
The Catherine tower (w1344462350) belongs to the castle too and is modelled and replaced here.
"""
import sys
from functools import lru_cache
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from shared_g10 import *                                            # noqa: E402,F401,F403
import shared_g9 as s9                                              # noqa: E402
import shared_hidden                                                # noqa: E402
from shared_g10 import _kit                                         # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit.kit import preview                                         # noqa: E402
from kit.site import Site                                           # noqa: E402

GROUND = 103.1                                                      # the terrain in the court (106.4 to 107 m) then meets COURT; docs/landmarks.json has the bank before the gate
COURT = 3.3
FOOT = -3.0                                                         # walls beside the lake begin here


def materials(k):
    m = k.material
    # Dark brown stone and roofs against pale carved stone make the lake front.  Light against that of the bays, photographs 01 and 14: tower 0.5, foot of the palace 0.25, tiles 0.34.
    m("rubble", "#8a7a61", rough=0.95, pattern="ashlar", size=(0.75, 0.36), color2="#4e463b", vary=0.3, line=0.03)        # Nyebojsza tower
    m("foot", "#5e5342", rough=0.95, pattern="ashlar", size=(0.75, 0.36), color2="#383126", vary=0.32, line=0.03)         # sooty foot of the palace and of its chapel
    m("stone", "#c3baa4", rough=0.9, pattern="ashlar", size=(0.95, 0.42), color2="#968d78", vary=0.13, line=0.012)       # light limestone
    m("trim", "#cbc3ae", rough=0.88, vary=0.12)
    m("rustic", "#a39b89", rough=0.95, pattern="ashlar", size=(0.66, 0.36), color2="#6f6758", vary=0.24, line=0.022)       # blunt tower
    m("grey", "#a0a39e", rough=0.92, vary=0.11)                                                                           # cement plaster
    m("cream", "#cdc6b1", rough=0.92, vary=0.11)
    m("brick", "#96584a", rough=0.92, pattern="brick", size=(0.27, 0.078), color2="#b9a994", vary=0.14, line=0.012)
    m("redpaint", "#9c5747", rough=0.9, vary=0.12)
    m("tile", "#4c3f38", rough=0.85, pattern="tiles", size=(0.22, 0.3), color2="#332a25", vary=0.32)
    m("tile_red", "#8c5a45", rough=0.85, pattern="tiles", size=(0.22, 0.3), color2="#6d3c2d", vary=0.18)
    m("tile_gold", "#8b7253", rough=0.8, pattern="tiles", size=(0.22, 0.3), color2="#5f4c37", vary=0.2)                   # gate tower
    m("tile_diamond", "#5c463b", rough=0.7, pattern="diamond", size=(0.7, 1.1), color2="#55605a", color3="#a58d5f", vary=0.12, line=0.05)
    m("ridge", "#5a473d", rough=0.85, vary=0.12)
    m("copper", "#86ab9b", rough=0.6, pattern="seams", size=(0.5, 1.2), color2="#6b8d7f", vary=0.12)
    m("lead", "#8a949c", rough=0.5, metal=0.1, pattern="ashlar", size=(0.9, 0.5), color2="#79838c", vary=0.1, line=0.02)
    m("leadplain", "#838b92", rough=0.5, metal=0.1, vary=0.1)
    m("yellow", "#c4b08a", rough=0.92, vary=0.09)
    m("yellowband", "#bca985", rough=0.92, pattern="rustic", size=(3.0, 0.62), color2="#98845b", vary=0.08, line=0.035)
    m("cap", "#d3c39c", rough=0.9, vary=0.1)                                                                              # yellow stone parts
    m("glass", "#2b3238", rough=0.12, kind="window", pattern="panes", size=(0.24, 0.3), color2="#8b8474", line=0.03, lit=0.35)      # leaded glass
    m("window", "#3b444b", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.7), color2="#dcd8cb", line=0.07, lit=0.45)     # white bars of the Baroque wing
    m("dark", "#2a2622", rough=1.0)
    m("door", "#58412f", rough=0.7, pattern="planks", size=(0.2, 3.0), color2="#3a2a1e")
    m("iron", "#2c2d2c", rough=0.5, metal=0.5)
    m("statue", "#77756e", rough=0.8, vary=0.15)
    m("marble", "#c9c5ba", rough=0.6, vary=0.1)
    m("bronze", "#4c5c50", rough=0.5, metal=0.5, vary=0.15)
    m("step", "#b9b2a1", rough=0.9, pattern="ashlar", size=(1.6, 0.16), color2="#8d8677", vary=0.1)
    m("lantern", "#ffdf9f", kind="light", strength=2.2)
    m("grille", "#26241f", rough=0.6, metal=0.4, pattern="lattice", size=(0.3, 0.6), line=0.06)
    m("letters", "#c2a25a", rough=0.4, metal=0.6)
    m("court", "#a59c8b", rough=0.95, pattern="paving", size=(0.3, 0.3), color2="#7f7768", vary=0.12)


@lru_cache(maxsize=None)
def k_ground(x, y):
    """Height of the measured terrain in the frame of the model."""
    p = place("vajdahunyad")
    s = Site(p["e"], p["n"], p["front"])
    return float(s.altitude() + s.ground(x, y)) - GROUND


def to_ridge(k, ring, z, a, b, over=0.4, mat=None):
    """Roof over any convex ring that climbs to the ridge from a to b, both (x, y, z)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    def near(p):
        t = np.clip((np.asarray(p) - a[:2]) @ d[:2] / (d[:2] @ d[:2]), 0, 1)
        t = 0.0 if t < 0.12 else 1.0 if t > 0.88 else t
        return a + d * t
    e = grown(ring, over)
    with k.use(mat) if mat else contextlib.nullcontext():
        for p, q in zip(e, e[1:] + e[:1]):
            u, v = near(p), near(q)
            low = z - over * 0.8
            k.face([(*p, low), (*q, low), tuple(v)])
            if np.linalg.norm(u - v) > 0.05:
                k.face([(*p, low), tuple(v), tuple(u)])
        if k.lod == 0:
            k.face([(*p, z - over * 0.8) for p in e][::-1])


def shed(k, x0, x1, y0, z0, y1, z1, mat, edge="trim"):
    """Lean-to roof before a wall that looks towards -y: eaves at y0, z0, top at y1, z1."""
    with k.use(mat):
        k.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)])
    with k.use(edge):
        if k.lod < 2:
            k.face([(x0, y0, z0 - 0.18), (x1, y0, z0 - 0.18), (x1, y0, z0), (x0, y0, z0)])
            k.face([(x0, y1, z0 - 0.18), (x1, y1, z0 - 0.18), (x1, y0, z0 - 0.18), (x0, y0, z0 - 0.18)])
        k.face([(x1, y0, z0 - 0.18), (x1, y1, z0 - 0.18), (x1, y1, z1), (x1, y0, z0)]); k.face([(x0, y0, z0), (x0, y1, z1), (x0, y1, z0 - 0.18), (x0, y0, z0 - 0.18)])


def cross_window(k, x, z, w, h, mat="trim"):
    """Late Gothic window with a stone cross; -> opening for the wall."""
    if k.lod == 0:
        with k.use(mat), k.nocollide():
            k.box(0.12, 0.12, h, x, 0.1, z, top=False); k.box(w, 0.12, 0.12, x, 0.1, z + h * 0.58, bottom=True)
    return rect(x, z, w, h)


def roof_dormers(k, n, length, back, z, slope, mat="tile", w=1.1, h=1.0, margin=3.0):
    """Row of small dormers on a roof plane. Wall frame of the eaves; back: distance behind the eaves line, slope: rise per metre."""
    if k.lod == 2:
        return
    for i in range(n):
        x = margin + (length - 2 * margin) * (i + 0.5) / n
        with k.at(x, back, z):
            dormer(k, w, h, h / slope * 1.5, mat, "dark", "trim", lid=h * 0.5)


# ---- the Gothic part (Hunyad castle) ------------------------------------------------------------------------------------------------------
NYEB = [(-58.1, -47.6), (-50.2, -52.3), (-43.9, -41.8), (-51.8, -37.1)]


def nyebojsza(k):
    """The "do not fear" tower: rough stone, machicolation, steep roof with a short ridge, white chimney, two flags."""
    shaft = grown(NYEB, -0.95)
    with k.use("rubble"):
        k.prism(shaft, FOOT, 27.6, top=False)
        corbels(k, shaft, 24.2, 27.4, 0.95, step=1.35, w=0.72)
        k.prism(NYEB, 27.4, 31.3, bottom=True, top=False)
    if k.lod < 2:
        with k.use("foot"):                                        # the wall behind the brackets lies in their shadow
            for a, b in zip(shaft, shaft[1:] + shaft[:1]):
                with k.along(a, b) as L:
                    k.face([(0, -0.03, 24.9), (L, -0.03, 24.9), (L, -0.03, 27.4), (0, -0.03, 27.4)])
        for L in k.sides(NYEB):
            for x in (L * 0.27, L * 0.73):
                flat_windows(k, [rect(x, 28.6, 0.42, 1.9)], "dark")
        with k.use("trim"):
            k.cornice(NYEB, 0.3, 0.35, z=31.0, closed=True, kind="simple")
        for L in k.sides(shaft):
            flat_windows(k, [rect(L * 0.5, 16.0, 0.6, 1.8), rect(L * 0.5, 21.0, 0.6, 1.4)], "dark")
    p = [np.asarray(q) for q in NYEB]
    m0, m1 = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2
    r0, r1 = m0 + (m1 - m0) * 0.39, m0 + (m1 - m0) * 0.61
    c = (m0 + m1) / 2
    top = [tuple(r0), tuple(r0 + 1e-3), tuple(r1), tuple(r1 + 1e-3)]
    with k.use("tile"):
        eaves = grown(NYEB, 0.6)
        rings = [(eaves, 31.0), ([tuple(c + (q - c) * 0.72) for q in p], 33.6), ([tuple(c + (q - c) * 0.52) for q in p], 36.4), (top, 45.2)]
        for (a, za), (b, zb) in zip(rings[:-1], rings[1:]):
            g8.skirt(k, a, za, b, zb)
        if k.lod == 0:
            k.face([(*q, 31.0) for q in eaves][::-1])
    if k.lod == 0:
        for q in (0, 1, 2, 3):
            e = tuple(c + (p[q] - c) * 0.52)
            g4.ridge_roll(k, (*e, 36.4), (*(r0 if q < 2 else r1), 45.2), 0.16, "ridge")
    for q in (r0, r1):
        with k.use("iron"), k.nocollide():
            if k.lod < 2:
                k.box(0.09, 0.09, 3.3, *q, 45.0)
            if k.lod == 0:
                with k.at(*q, 47.4, yaw=70):
                    g8.sheet(k, [(0.05, 0, 0), (0.95, 0, 0.05), (0.75, 0, 0.35), (0.95, 0, 0.65), (0.05, 0, 0.7)])
    with k.along(p[1], p[2]) as L, k.at(L * 0.75, 2.6, 0):             # chimney on the side of the lake bridge
        with k.use("trim"):
            k.box(1.9, 1.5, 3.2, z=33.0); k.box(1.35, 1.05, 6.6, z=36.2)
            k.box(1.75, 1.45, 0.35, z=41.6, bottom=True)
        if k.lod < 2:
            with k.use("trim"):
                k.box(1.5, 1.2, 1.0, z=41.95)
            with k.use("dark"):
                for s in (-0.38, 0.38):
                    k.box(0.42, 1.24, 0.55, s, 0, 42.1)
        with k.use("tile"):
            k.pyramid([(-0.95, -0.8), (0.95, -0.8), (0.95, 0.8), (-0.95, 0.8)], 0.9, 42.95)


HALL = [(-49.3, -50.7), (-19.8, -48.2), (-21.1, -32.9), (-50.6, -35.4)]


def bay(k):
    """One of the four polygonal bay windows on their stone piers; the frame stands on the wall line."""
    ring = ngon(8, 1.95)
    with k.use("foot"):
        k.box(2.7, 3.2, 8.9 - FOOT, 0, 0, FOOT)
    if k.lod == 2:
        with k.use("stone"):
            k.prism(ring, 8.9, 16.6, top=False, bottom=True)
        with k.use("tile"):
            k.pyramid(grown(ring, 0.2), 5.6, 16.6)
        return
    with k.use("trim"):
        g8.skirt(k, shrunk(ring, 0.72), 8.6, shrunk(ring, 0.86), 9.2); g8.skirt(k, shrunk(ring, 0.86), 9.2, shrunk(ring, 1.06), 9.9)
        k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.25), (0, 0.35)], ring, True, 11.6); k.sweep([(0, 0), (0.1, 0.05), (0.1, 0.16), (0, 0.22)], ring, True, 14.05)
        k.cornice(ring, 0.22, 0.35, z=16.4, closed=True, kind="simple")
    with k.use("stone"):
        for i, L in enumerate(k.sides(ring)):
            front = i in (0, 1, 2, 6, 7)
            w = [cross_window(k, L / 2, 12.15, 0.95, 1.7)] if front else []
            wall(k, L, 16.5 - 9.9, w, 0.22, 0, 9.9)
            if front and k.lod == 0:                              # blind tracery: two pointed fields under an ogee gable
                for s in (-0.36, 0.36):
                    with k.use("rubble"):
                        g4.sheet(k, g4.lancet(L / 2 + s, 14.4, 0.44, 1.05, 0.9, 2), -0.015)
                with k.use("trim"):
                    g8.relief(k, Polygon(g4.ogee(L / 2, 14.4, 1.4, 1.35, 0.5, 3)).difference(Polygon(g4.ogee(L / 2, 14.2, 1.12, 1.32, 0.35, 3)).buffer(0)), 0.09)
                    g8.block(k, -0.1, 0.1, 9.9, 16.4, 0.09)
    spire(k, ring, 16.8, 5.6, 0.28, flare=0.14, foot=0.24, mat="tile")
    with k.use("trim"), k.nocollide():
        g4.finial(k, 0.2, 1.5, z=22.2)


def lake_hall(k):
    """The knights' hall above the lake with four bays, the lean-to roof between them and the high tiled roof."""
    a, b, c, d = HALL
    with k.along(a, b) as L:
        s = [5.45, 13.0, 21.05, 28.05]
        mid = [(p + q) / 2 for p, q in zip(s[:-1], s[1:])]
        with k.use("foot"):
            wall(k, L, 9.6 - FOOT, [rect(x, 5.0, 1.15, 2.3) for x in mid] if k.lod < 2 else [], 0.35, 0, FOOT)
        if k.lod == 0:
            for x in mid:
                g8.dressed(k, rect(x, 5.0, 1.15, 2.3), "trim", 0.2, 0.07)
        with k.use("trim"):
            g4.string(k, L, 9.5, 0.3, 0.5)
        holes = []
        with k.use("stone"):
            if k.lod < 2:
                for x in mid + [2.0]:
                    holes.append(g4.gothic_window(k, x, 11.8, 1.9 if x > 3 else 1.3, 3.6, 2, 0.4, 0.2, trim="trim"))
            g4.pierced(k, shapely.box(0, 10.0, L, 16.8), holes)
        if k.lod == 0:
            with k.use("trim"):
                for x in mid + [2.0]:
                    g8.block(k, x - 1.2, x + 1.2, 10.4, 11.5, 0.08)
        shed(k, -0.1, L + 0.1, -0.3, 16.8, 2.2, 19.2, "tile")
        for x in s:
            with k.at(x, 0, 0):
                bay(k)
        if k.lod < 2:
            with k.at(0, 2.2, 0), k.use("trim"):
                for i in range(9):
                    g8.block(k, 1.2 + i * 3.35, 1.75 + i * 3.35, 18.4, 20.3, 0.25)
    n = np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.dist(a, b)
    a2, b2 = tuple(np.add(a, n * 2.2)), tuple(np.add(b, n * 2.2))
    inner = [a2, b2, c, d]
    with k.use("stone"):
        k.prism(inner, 9.0, 20.4, top=False)
    with k.along(b, c) as L:                                        # end wall towards the chapel, with corner stones
        with k.use("foot"):
            k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, 9.6), (0, 0, 9.6)])
        with k.use("stone"):
            k.face([(0, 0, 9.6), (L, 0, 9.6), (L, 0, 16.8), (0, 0, 16.8)])
    with k.along(c, d) as L:                                        # side towards the inner court
        ops = [Polygon(g4.lancet(x, COURT - 0.2, 2.2, 3.7, 0.75, 4)) for x in (5.0, 9.0, 13.0, 17.0, 21.0)] if k.lod < 2 else []
        with k.use("grey"):
            g4.pierced(k, shapely.box(0, FOOT, L, 9.0), [list(o.exterior.coords)[:-1] for o in ops])
            for o in ops:
                g4.rim(k, list(o.exterior.coords)[:-1], 0, 0.6)
                g4.sheet(k, o, 0.6)
        for o in ops:
            with k.at(0, 0.6, 0):
                flat_windows(k, [rect(o.centroid.x, 4.2, 1.1, 1.9)], "window")
        if k.lod < 2:
            for x in (5.0, 10.0, 15.0, 20.0):
                o = (Polygon(g4.lancet(x, 11.2, 1.7, 5.0, 0.8, 4)), "window")
                flat_windows(k, [o]); g8.dressed(k, o, "trim", 0.25, 0.1)
            with k.use("trim"):
                g4.string(k, L, 9.0, 0.2, 0.35)
    with k.along(d, a) as L, k.use("rubble"):                         # end wall behind the tower
        k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, 16.8), (0, 0, 16.8)])
    with k.use("trim"):
        k.cornice(inner, 0.4, 0.5, z=20.0, closed=True, kind="simple")
    R0, R1 = hipped(k, inner, 20.5, 11.1, 6.6, 0.55, "tile", ridge="ridge")
    with k.along(a2, b2) as L:
        roof_dormers(k, 3, L, 2.9, 25.2, 11.1 / 6.6, w=1.0, h=1.5, margin=3.5)
        if k.lod == 0:                                              # their pointed roofs
            for i in range(3):
                x = 3.5 + (L - 7) * (i + 0.5) / 3
                with k.use("tile"), k.nocollide():
                    k.pyramid([(x - 0.75, 2.6), (x + 0.75, 2.6), (x + 0.75, 4.4), (x - 0.75, 4.4)], 2.1, 26.8)
                with k.use("trim"), k.nocollide():
                    g4.finial(k, 0.12, 0.8, x, 3.5, 28.7)
    with k.use("trim"), k.nocollide():
        for r in (R0, R1):
            g4.finial(k, 0.28, 2.0, *r)


CHAPEL = [(-20.4, -44.0), (-12.9, -43.1), (-10.5, -40.8), (-10.7, -37.5), (-13.7, -35.5), (-21.0, -36.1)]


def chapel(k):
    """Choir of the castle chapel beside the hall: tall Gothic windows between buttresses."""
    for i, L in enumerate(k.sides(CHAPEL)):
        with k.use("foot"):
            ops = [rect(L / 2, 4.6, 1.0, 2.0)] if L < 5 else [rect(L * 0.3, 4.6, 1.0, 2.0), rect(L * 0.72, 4.6, 1.0, 2.0)]
            wall(k, L, 8.0 - FOOT, ops if i < 4 and k.lod < 2 else [], 0.3, 0, FOOT)
            if i < 4 and k.lod == 0:
                for o in ops:
                    g8.dressed(k, o, "trim", 0.2, 0.07)
        with k.use("trim"):
            g4.string(k, L, 8.0, 0.2, 0.4)
        with k.use("stone"):
            holes = []
            if i < 4 and k.lod < 2:
                for x in ([L / 2] if L < 5 else [L * 0.27, L * 0.73]):
                    holes.append(g4.gothic_window(k, x, 9.6, 2.0, 7.4, 2, 0.45, 0.22, trim="trim", hood=0.22))
            g4.pierced(k, shapely.box(0, 8.4, L, 18.5), holes)
        if i < 5 and k.lod < 2:
            with k.use("trim"):
                g4.buttress(k, 0.85, [(1.0, FOOT), (1.0, 8.2), (0.7, 9.4), (0.7, 14.2), (0.35, 15.6), (0.35, 17.2), (0, 18.0)], x=0.0)
    with k.use("trim"):
        k.cornice(CHAPEL, 0.35, 0.5, z=18.1, closed=True, kind="simple")
    to_ridge(k, CHAPEL, 18.6, (-22.0, -40.3, 25.0), (-14.9, -39.7, 25.0), 0.45, "tile")
    if k.lod == 0:
        with k.use("trim"), k.nocollide():
            g4.finial(k, 0.2, 1.5, -14.9, -39.7, 24.9)


WING = [(-15.7, -34.8), (-14.8, -17.2), (-25.4, -16.6), (-26.4, -33.0)]


def wing(k):
    """Range between the chapel and the Apostles' tower with its red painted bands."""
    for i, L in enumerate(k.sides(WING)):
        if i in (1, 3):
            continue
        with k.use("rubble" if i == 0 else "grey"):
            ops = [rect(x, 5.2, 1.2, 2.1) for x in g4.spread(L, 4, 1.0)] if k.lod < 2 else []
            wall(k, L, 8.4 - FOOT, ops, 0.3, 0, FOOT)
        with k.use("trim"):
            g4.string(k, L, 8.3, 0.2, 0.4)
        with k.use("cream"):
            holes = [g4.gothic_window(k, x, 9.3, 2.6, 4.7, 3, 0.4, 0.25, sharp=0.8, trim="redpaint" if i == 0 else "trim") for x in g4.spread(L, 3, 1.0)] if k.lod < 2 else []
            g4.pierced(k, shapely.box(0, 8.6, L, 16.4), holes)
        if k.lod < 2:
            flat = g4.sheet
            with k.use("redpaint"):
                flat(k, shapely.box(0, 14.9, L, 16.3), -0.03)
                if k.lod == 0:
                    n = round(L / 0.9)
                    for j in range(n):
                        flat(k, Polygon([(L * j / n, 14.9), (L * (j + 0.5) / n, 14.35), (L * (j + 1) / n, 14.9)]), -0.03)
    hipped(k, WING, 16.5, 6.6, 0, 0.5, "tile_red", ridge="ridge")
    with k.along(WING[0], WING[1]) as L:
        roof_dormers(k, 2, L, 2.0, 19.0, 1.2, "tile_red", 1.3, 0.8)
    with k.along(WING[2], WING[3]) as L:
        roof_dormers(k, 2, L, 2.0, 19.0, 1.2, "tile_red", 1.3, 0.8)


GREAT = [(-61.3, -42.7), (-46.7, -40.1), (-51.3, -14.2), (-65.9, -16.8)]        # outer corner at the tower, inner corner, court end, gate end


def corner_turret(k, z=18.6, tip=29.0, r=1.2):
    """Octagonal watch turret with open arches and a steep tiled cone."""
    ring = ngon(8, r)
    if k.lod == 2:
        with k.use("stone"):
            k.prism(ring, z, z + 5.2, top=False, bottom=True)
        with k.use("tile"):
            k.pyramid(ring, tip - z - 5.2, z + 5.2)
        return
    with k.use("trim"):
        g8.skirt(k, shrunk(ring, 0.35), z - 1.6, ring, z + 0.2)
        k.cornice(ring, 0.16, 0.25, z=z + 2.6, closed=True, kind="simple"); k.cornice(ring, 0.2, 0.3, z=z + 5.0, closed=True, kind="simple")
    with k.use("stone"):
        k.prism(ring, z + 0.2, z + 2.7, top=False)
        for L in k.sides(ring):
            wall(k, L, 2.4, [arched(L / 2, z + 3.1, 0.48, 1.5, "blind", 4)], 0.2, 0, z + 2.8)
            flat_windows(k, [arched(L / 2, z + 3.1, 0.46, 1.5, n=4)], "dark", 0.17)
    spire(k, ring, z + 5.3, tip - z - 5.3, 0.25, flare=0.12, foot=0.2, mat="tile")
    with k.use("iron"):
        g8.spike(k, 2.0, z=tip - 0.2)


def rose(k, x, z, r):
    """Rose window: ring, eight leaves round a hub and eight outer foils."""
    with k.use("glass"):
        g4.sheet(k, g4.circle(x, z, r, 20), 0.5)
    if k.lod == 2:
        return
    with k.use("trim"):
        g4.splay(k, g4.circle(x, z, r * 1.16, 20), g4.circle(x, z, r, 20), 0.0, 0.5)
        if k.lod == 0:
            holes = [Polygon(g4.circle(x, z, r * 0.13, 8))]
            for i in range(8):
                a = 2 * math.pi * i / 8
                q = np.array([(0.2, -0.05), (0.56, -0.13), (0.66, 0.0), (0.56, 0.13), (0.2, 0.05)]) * r
                R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
                holes.append(Polygon(q @ R + (x, z)))
                b = a + math.pi / 8
                holes.append(Polygon(g4.foil(x + r * 0.76 * math.cos(b), z + r * 0.76 * math.sin(b), r * 0.215, 4, 5)).buffer(0))
                holes.append(Polygon(g4.circle(x + r * 0.86 * math.cos(a), z + r * 0.86 * math.sin(a), r * 0.09, 6)))
            with k.nocollide():
                g4.sheet(k, Polygon(g4.circle(x, z, r, 20)).difference(shapely.union_all(holes)), 0.36)


def great_hall(k):
    """The hall beside the gate: gables and large windows towards the bridge, rose window, porch and loggia in the court."""
    e0, e1, e2, e3 = GREAT
    with k.use("trim"):
        k.cornice(GREAT, 0.4, 0.5, z=19.9, closed=True, kind="simple")
    R0, R1 = hipped(k, [e1, e2, e3, e0], 20.4, 11.4, 6.6, 0.55, "tile", ridge="ridge")
    with k.use("trim"), k.nocollide():
        for r in (R0, R1):
            g4.finial(k, 0.28, 2.0, *r)
    with k.use("grey"):
        with k.along(e0, e1) as L:
            k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, 20.4), (0, 0, 20.4)])
    # towards the bridge
    with k.along(e3, e0) as L:
        n, s = 5, L / 5.0
        xs = [s * (i + 0.5) for i in range(n)]
        with k.use("grey"):
            ops = [segmental(x, 3.4, 3.0, 4.0, 0.9, "blind", 5) for x in xs] if k.lod < 2 else []
            wall(k, L, 9.2 - FOOT, ops, 0.7, 0, FOOT)
        if k.lod < 2:
            for x in xs:
                with k.at(0, 0.7, 0):
                    flat_windows(k, [arched(x, 3.8, 1.5, 2.9, n=5)])
                    if k.lod == 0:
                        with k.use("trim"):
                            g8.frame(k, arched(x, 3.8, 1.5, 2.9, n=5), 0.18, 0.08)
                if k.lod == 0:
                    with k.use("trim"):
                        g8.relief(k, segmental(x, 3.4, 3.5, 4.35, 0.95, n=5)[0].difference(segmental(x, 3.4, 3.0, 4.0, 0.9, n=5)[0]).difference(shapely.box(x - 2, 3, x + 2, 5.8)), 0.1)
        with k.use("trim"):
            g4.string(k, L, 9.1, 0.35, 0.6)
        if k.lod == 0:
            for x in g4.pairs(xs, 1.3):
                flat_windows(k, [rect(x, 7.9, 0.5, 0.8)], "dark"); g8.dressed(k, rect(x, 7.9, 0.5, 0.8), "trim", 0.14, 0.05)
        holes = [g4.gothic_window(k, x, 10.2, 3.0, 7.2, 2, 0.5, 0.35, trim="trim", hood=0.3, round_arch=True) for x in xs] if k.lod < 2 else []
        with k.use("stone"):
            g4.pierced(k, shapely.box(0, 9.5, L, 18.2), holes)
        with k.use("trim"):
            g4.string(k, L, 18.1, 0.25, 0.35)
        with k.use("stone"):
            k.face([(0, 0, 18.4), (L, 0, 18.4), (L, 0, 20.4), (0, 0, 20.4)])
        for x in xs:                                                # five stone gables before the roof
            with k.at(x, -0.12, 0):
                if k.lod == 2:
                    with k.use("trim"):
                        k.face([(-1.7, 0, 18.4), (1.7, 0, 18.4), (0, 0, 24.2)]); k.face([(1.7, 0, 18.4), (0, 2.6, 24.2), (0, 0, 24.2)]); k.face([(-1.7, 0, 18.4), (0, 0, 24.2), (0, 2.6, 24.2)])
                    continue
                with k.use("stone"):
                    body = Polygon([(-1.8, 18.4), (1.8, 18.4), (1.8, 19.6), (0, 23.9), (-1.8, 19.6)])
                    w = [Polygon(g4.lancet(d, 19.7, 0.5, 1.6, 0.8, 2)) for d in (-0.34, 0.34)]
                    g4.slab(k, body.difference(shapely.union_all(w)) if k.lod == 0 else body, 0, 0.45)
                if k.lod == 0:
                    with k.use("dark"):
                        g4.sheet(k, shapely.box(-0.7, 19.5, 0.7, 21.5), 0.3)
                with k.at(0, 0, 0), k.use("trim"):
                    g4.gable_coping(k, 3.6, 4.3, 19.6, 0.12, 0.22, 0.55, crockets=5, size=0.34)
                    with k.nocollide():
                        g4.finial(k, 0.26, 1.3, 0, 0.2, 24.1)
        with k.use("trim"):
            if k.lod < 2:
                for i in range(n + 1):                              # low parapet between the gables, with a figure on a bracket
                    x0, x1 = max(0, s * i - 0.8), min(L, s * i + 0.8)
                    k.box(x1 - x0, 0.4, 1.3, (x0 + x1) / 2, 0.08, 18.4)
                    if k.lod == 0 and 0 < i < n:
                        g8.strip(k, 0.5, s * i, 15.9, 0.8, 0.4)
                        with k.use("statue"):
                            k.statue(1.3, "robe", s * i, -0.28, 16.7, tris=150)
            for x in (0.0, s * 2, L):
                g4.buttress(k, 0.75, [(0.7, FOOT), (0.7, 9.0), (0.45, 9.8), (0.45, 17.0), (0.45, 18.2)] if 0 < x < L else [(0.9, FOOT), (0.9, 12), (0.45, 13), (0.45, 18.2)], x)
                if k.lod < 2:
                    g4.pinnacle(k, 0.6, 3.6, x, -0.2, 18.2, crockets=3)
        with k.at(0, 0, 0):
            slope = 11.4 / 7.4
            if k.lod < 2:
                for i in range(4):
                    with k.at(L * (i + 1.3) / 5.6 + 1.0, 2.9, 24.6):
                        dormer(k, 1.1, 0.8, 1.9, "tile", "dark", "trim", 1.9)
    # end wall in the court: rose window, porch, turrets
    with k.along(e2, e3) as L:
        cx = L * 0.55
        g_out = g4.lancet(cx, 9.6, 6.6, 8.9, 0.8, 6)
        with k.use("grey"):
            g4.pierced(k, shapely.box(0, FOOT, L, 20.4), [g_out] if k.lod < 2 else [])
        if k.lod < 2:
            with k.use("trim"):
                g4.splay(k, g_out, g4.lancet(cx, 9.8, 6.0, 8.4, 0.8, 6), 0, 0.35)
            with k.use("stone"):
                with k.at(0, 0.35, 0):
                    g4.sheet(k, Polygon(g4.lancet(cx, 9.8, 6.0, 8.4, 0.8, 6)).buffer(0).difference(Polygon(g4.circle(cx, 13.7, 2.45 * 1.16, 20))))
                    rose(k, cx, 13.7, 2.45)
        g4.frieze(k, L, 18.9, 0.95, 1.1, 0.22, mat="trim")
        if k.lod:
            with k.use("trim"):
                g4.string(k, L, 19.3, 0.25, 0.7)
        with k.at(cx - 0.3, -3.2, 0):                                    # porch with three pointed arches and a balustrade
            w, top = 9.6, 8.1
            arches = [g4.lancet(-3.1, COURT - 0.5, 2.2, 3.9, 0.85, 5), g4.lancet(0, COURT - 0.5, 2.9, 4.5, 0.85, 5), g4.lancet(3.1, COURT - 0.5, 2.2, 3.9, 0.85, 5)]
            front = shapely.box(-w / 2, COURT - 0.5, w / 2, top)
            with k.use("stone"):
                if k.lod < 2:
                    g4.slab(k, front.difference(shapely.union_all([Polygon(a) for a in arches])), 0, 0.7)
                    for s in (-1, 1):
                        with k.at(s * w / 2, 0.7 if s > 0 else 3.2, 0, yaw=90 * s):
                            g4.slab(k, shapely.box(0, COURT - 0.5, 2.5, top).difference(Polygon(g4.lancet(1.25, COURT - 0.5, 1.6, 3.7, 0.85, 4))), 0, 0.6)
                    k.box(w + 0.3, 3.5, 0.35, 0, 1.6, top - 0.1, bottom=True)
                    for x in (-4.6, -1.7, 1.7, 4.6):
                        with k.at(x, 0, 0):
                            g4.buttress(k, 0.6, [(0.6, COURT - 0.5), (0.6, 5.6), (0.3, 6.4), (0.3, 8.6)])
                            with k.use("trim"):
                                g4.pinnacle(k, 0.45, 2.4, 0, -0.1, 8.3, crockets=2)
                else:
                    k.box(w, 3.2, top - COURT + 0.5, 0, 1.6, COURT - 0.5)
            if k.lod < 2:
                with k.at(-w / 2, 0.1, 0):
                    g4.parapet(k, w, top + 0.25, 1.1, 0.95)
            with k.use("door"):
                with k.at(0, 3.17, 0):
                    g4.sheet(k, g4.lancet(0, COURT, 2.2, 3.3, 0.8, 4))
        with k.use("trim"):
            for x in (0.4, L - 0.4):
                g4.buttress(k, 1.5, [(1.3, FOOT), (1.3, 8.0), (0.8, 9.2), (0.8, 13.5), (0.3, 14.6), (0.3, 17.4), (0.0, 18.0)], x)
                if k.lod == 0:
                    for d in (-0.5, 0.5):
                        g4.pinnacle(k, 0.45, 4.2, x + d, -1.0, 9.2, crockets=2); g4.pinnacle(k, 0.4, 3.4, x + d, -0.55, 13.6, crockets=1)
        for x in (0.15, L - 0.15):
            with k.at(x, 0.15, 0):
                corner_turret(k)
    # court side: loggia
    with k.along(e1, e2) as L:
        a, b = 5.2, 20.4
        with k.use("grey"):
            ops = [rect(x, 4.3, 1.3, 2.2) for x in g4.spread(b - a, 5, 0.6)]
            ops = [rect(q.centroid.x + a, 4.3, 1.3, 2.2) for q, _ in ops]
            wall(k, L, 8.2 - FOOT, ops if k.lod < 2 else [], 0.28, 0, FOOT)
            if k.lod == 0:
                for o in ops:
                    g8.dressed(k, o, "trim", 0.22, 0.07)
            hole = g4.gothic_window(k, 23.4, 9.6, 3.3, 8.2, 4, 0.5, 0.3, trim="trim", hood=0.25) if k.lod < 2 else None
            g4.pierced(k, shapely.box(b, 8.2, L, 20.4), [hole])
            wall(k, b, 16.6 - 8.2, [arched(a + 1.6 + i * 2.05, 9.4, 1.1, 3.2, n=5) for i in range(7)] if k.lod < 2 else [], 0.2, 0, 8.2)
        with k.use("brick"):
            k.face([(0, 0, 16.6), (b, 0, 16.6), (b, 0, 20.4), (0, 0, 20.4)])
        if k.lod < 2:
            with k.use("trim"):
                for z in (16.9, 19.7):
                    g8.block(k, 0, b, z, z + 0.25, 0.05)
                if k.lod == 0:
                    n = 26
                    for i in range(n):                              # white zigzag in the brickwork
                        x0, x1 = b * i / n, b * (i + 1) / n
                        zz = (19.05, 19.6)
                        g8.relief(k, Polygon([(x0, zz[i % 2]), (x1, zz[1 - i % 2]), (x1, zz[1 - i % 2] + 0.12), (x0, zz[i % 2] + 0.12)]), 0.02)
            for i in range(5):
                for s in (-0.42, 0.42):
                    o = arched(a + 1.5 + 3.05 * i + s, 17.4, 0.6, 1.5, n=4)
                    flat_windows(k, [o]); g8.dressed(k, o, "trim", 0.12, 0.05, sill_d=0)
        out = 1.7
        with k.use("trim"):
            if k.lod == 2:
                k.box(b - a, out, 7.0, (a + b) / 2, -out / 2, 8.6, bottom=True)
            else:
                for i in range(22):
                    x = a + (b - a) * (i + 0.5) / 22
                    if k.lod == 0:
                        g8.strip(k, 0.36, x, 7.4, 1.1, out - 0.2, ((0.15, 0), (0.4, 0.3), (0.45, 0.5), (0.95, 0.75), (1, 1)))
                k.box(b - a + 0.2, out + 0.15, 0.4, (a + b) / 2, -out / 2, 8.5, bottom=True)
                with k.at(a, -out + 0.12, 0):
                    g4.parapet(k, b - a, 8.9, 1.05, 0.9)
                    n = 7
                    s = (b - a) / n
                    heads = [Polygon(g4.lancet(s * (i + 0.5), 12.0, s - 0.42, 1.75, 0.75, 4)) for i in range(n)]
                    g4.slab(k, shapely.box(0, 12.0, b - a, 15.2).difference(shapely.union_all(heads)), -0.1, 0.16)
                    for i in range(n + 1):
                        k.column(3.2, 0.17, s * i, 0.03, 8.9, order="gothic", n=6)
                        if k.lod == 0:
                            g4.pinnacle(k, 0.3, 1.9, s * i, -0.12, 14.2, crockets=2)
                    if k.lod == 0:
                        for i in range(n):
                            g8.relief(k, Polygon(g4.foil(s * (i + 0.5), 14.35, 0.42, 4, 6)).difference(Polygon(g4.foil(s * (i + 0.5), 14.35, 0.3, 4, 6))), 0.18)
        shed(k, a - 0.1, b + 0.1, -out - 0.15, 15.35, 0, 16.7, "leadplain")
        if k.lod < 2:
            with k.use("leadplain"):
                for i in range(4):
                    x = a + (b - a) * (i + 0.5) / 4
                    k.pyramid([(x - 0.7, -out + 0.1), (x + 0.7, -out + 0.1), (x + 0.7, -0.3), (x - 0.7, -0.3)], 1.9, 15.7)
        with k.use("trim"):
            for x in (0.1, b + 0.4):
                g4.buttress(k, 0.9, [(1.5, FOOT), (1.5, 8.0), (1.9, 8.8), (1.9, 14.6), (0.5, 16.6), (0.3, 18.6), (0, 19.2)], x)
        roof_dormers(k, 3, L, 2.8, 24.4, 11.4 / 7.4, w=1.3, h=0.8, margin=2.0)


# ---- the gate -----------------------------------------------------------------------------------------------------------------------------
BLUNT = (-69.7, -22.1)
GATE = [(-79.3, -7.3), (-72.9, -5.0), (-75.9, 3.7), (-82.3, 1.4)]


def blunt_tower(k):
    """The low round-shouldered tower of rough blocks on the right of the gate."""
    ring = ngon(8, 4.25, *BLUNT, turn=20)
    shaft = grown(ring, -0.7)
    with k.use("rustic"):
        k.prism(shaft, FOOT, 17.5, top=False)
        corbels(k, shaft, 14.6, 17.3, 0.7, step=1.5, w=0.75)
    with k.use("stone"):
        k.prism(ring, 17.3, 21.4, bottom=True, top=False)
    if k.lod < 2:
        with k.use("dark"):
            for a, b in zip(shaft, shaft[1:] + shaft[:1]):
                with k.along(a, b) as L:
                    k.face([(0, -0.03, 15.2), (L, -0.03, 15.2), (L, -0.03, 17.3), (0, -0.03, 17.3)])
        for L in k.sides(ring):
            flat_windows(k, [rect(L / 2, 18.7, 0.36, 1.5)], "dark")
        for i, L in enumerate(k.sides(shaft)):
            flat_windows(k, [(Polygon(g4.lancet(L / 2, 12.2, 0.5, 1.6, 0.9, 3)), "window")], "dark")
            if i in (6, 7, 0):
                with k.use("trim"):
                    g8.relief(k, Polygon(g4.lancet(L / 2, COURT - 0.2, 2.3, 3.6, 0.85, 4)).difference(Polygon(g4.lancet(L / 2, COURT - 0.3, 1.7, 3.25, 0.85, 4))), 0.12)
                with k.use("dark"):
                    g4.sheet(k, g4.lancet(L / 2, COURT, 1.7, 2.95, 0.85, 4), -0.02)
        with k.use("trim"):
            k.cornice(ring, 0.25, 0.3, z=21.2, closed=True, kind="simple")
    c = np.array(BLUNT)
    d = np.array([math.cos(math.radians(20)), math.sin(math.radians(20))]) * 0.9
    to_ridge(k, ring, 21.6, (*(c - d), 26.6), (*(c + d), 26.6), 0.45, "tile_red")
    with k.use("iron"):
        for q in (c - d, c + d):
            g8.spike(k, 2.0, *q, 26.4)


def turret_box(k, w, z0, z1, tip):
    """Square corner turret of the gate tower."""
    with k.use("trim"):
        k.box(w, w, z1 - z0, z=z0, bottom=True)
        if k.lod < 2:
            k.box(w + 0.22, w + 0.22, 0.25, z=z0 + 1.1, bottom=True); k.box(w + 0.25, w + 0.25, 0.25, z=z1 - 0.25, bottom=True)
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -w / 2, 0):
                    flat_windows(k, [rect(0, z1 - 1.5, 0.42, 0.9)], "dark")
    a = w / 2
    spire(k, [(-a, -a), (a, -a), (a, a), (-a, a)], z1, tip - z1, 0.18, flare=0.12, foot=0.15, mat="tile_red")
    with k.use("leadplain"):
        g8.spike(k, 1.9, z=tip - 0.2)


def gate_tower(k):
    """The tall tower on the left of the gate (after Segesvar and other Transylvanian towns), 37 m above the court."""
    G = COURT
    ring = GATE
    with k.use("grey"):
        for i, L in enumerate(k.sides(ring)):
            ops = [Polygon(g4.lancet(L * 0.5, G - 0.2, 1.7, 3.0, 0.8, 4)), Polygon(g4.lancet(L * 0.5, G - 0.2, 1.7, 3.0, 0.8, 4))]
            w = [rect(L / 2 - 0.85, 14.6, 0.75, 1.5), rect(L / 2 + 0.85, 14.6, 0.75, 1.5)]
            wall(k, L, 19.0 - FOOT, w + ([(ops[0], "door")] if i in (0, 3) else []) if k.lod < 2 else [], 0.25, 0, FOOT)
            for s, x in ((1, 0), (-1, L)):
                with k.use("trim"):
                    quoins(k, x, COURT - 0.5, 18.8, s, h=0.62)
            if k.lod == 0:
                for o in w:
                    g8.dressed(k, o, "trim", 0.2, 0.07)
                if i in (0, 3):
                    with k.use("trim"):
                        g8.relief(k, Polygon(g4.lancet(L * 0.5, G - 0.2, 2.3, 3.4, 0.8, 4)).difference(ops[0]), 0.1)
            if i == 3 and k.lod < 2:                                  # small stone oriel towards the bridge
                with k.at(L * 0.5, -0.45, 0), k.use("trim"):
                    k.box(1.7, 0.9, 3.0, z=9.4, bottom=True); k.box(1.4, 0.7, 0.8, z=8.6, bottom=True); k.box(2.0, 1.1, 0.25, z=9.2, bottom=True)
                    k.box(2.0, 1.15, 0.25, z=12.3, bottom=True)
                    with k.at(0, -0.46, 0):
                        flat_windows(k, [rect(0, 10.4, 0.7, 1.5)])
                    with k.use("tile_red"):
                        k.pyramid([(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)], 1.9, 12.5, apex=(0, 0.4))
    head = grown(ring, 0.18)
    with k.use("stone"):
        k.prism(head, 18.9, 22.2, bottom=True, top=False)
    if k.lod < 2:
        with k.use("trim"):
            k.cornice(ring, 0.35, 0.4, z=18.7, closed=True, kind="simple"); k.cornice(head, 0.3, 0.35, z=22.0, closed=True, kind="simple")
        for L in k.sides(head):
            flat_windows(k, [rect(L * q, 20.0, 0.36, 1.2) for q in (0.3, 0.7)], "dark")
    p = [np.asarray(q) for q in ring]
    c = sum(p) / 4
    with k.use("tile_gold"):
        rings = [(grown(ring, 0.5), 22.0), ([tuple(c + (q - c) * 0.6) for q in p], 25.4), ([tuple(c + (q - c) * 0.3) for q in p], 30.0), ([tuple(c + (q - c) * 0.14) for q in p], 32.1)]
        for (a, za), (b, zb) in zip(rings[:-1], rings[1:]):
            g8.skirt(k, a, za, b, zb)
    yaw = math.degrees(math.atan2(*(p[1] - p[0])[::-1]))
    for q in p:                                                     # corner turrets
        d = (c - q) / np.linalg.norm(c - q)
        with k.at(*(q + d * 0.45), 0, yaw=yaw):
            turret_box(k, 1.5, 21.0, 25.1, 28.6)
    with k.at(*c, 0, yaw=yaw):
        with k.use("leadplain"):
            if k.lod < 2:
                k.box(1.7, 1.7, 0.9, z=32.0, bottom=True); k.box(1.6, 1.6, 0.3, z=34.9, bottom=True)
                for x in (-0.55, 0, 0.55):
                    for y in (-0.55, 0.55):
                        k.box(0.14, 0.14, 2.0, x, y, 32.9)
                k.box(0.14, 1.1, 2.0, -0.55, 0, 32.9); k.box(0.14, 1.1, 2.0, 0.55, 0, 32.9)
            else:
                k.box(1.6, 1.6, 3.2, z=32.0)
        with k.use("tile_gold"):
            k.pyramid([(-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)], 4.0, 35.2)
        with k.use("leadplain"):
            g8.spike(k, 2.6, z=38.0, r=0.16)
        if k.lod < 2:
            for x, y in ((0, -1.55), (1.55, 0), (0, 1.55), (-1.55, 0)):   # small spires at half height of the roof
                with k.at(x, y, 0):
                    with k.use("tile_gold"):
                        k.pyramid([(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)], 3.6, 27.6)
                    with k.use("leadplain"):
                        g8.spike(k, 1.5, z=31.0)


def gate_wall(k):
    """The wall with the pointed arch and the portcullis between the two towers, the fence of iron teeth, the brick battlements."""
    a, b = (-78.0, -6.6), (-71.9, -18.8)                              # outer face, from the gate tower to the blunt tower
    with k.along(a, b) as L:
        thick, top = 2.6, COURT + 9.5
        cx = L / 2
        arch = Polygon(g4.lancet(cx, COURT - 1.5, 8.2, 9.0, 0.72, 8))
        body = shapely.box(-1.5, COURT - 1.5, L + 1.5, top)
        if k.lod == 2:
            arch = Polygon(g4.lancet(cx, COURT - 1.5, 8.2, 9.0, 0.72, 2))
        with k.use("grey"):
            g4.sheet(k, body.difference(arch), 0); g4.sheet(k, body.difference(arch), thick, back=True)
        with k.use("rubble"):
            g4.rim(k, list(arch.exterior.coords)[:-1] if arch.exterior.is_ccw else list(arch.exterior.coords)[:0:-1], 0, thick)
        if k.lod < 2:
            ring = Polygon(g4.lancet(cx, COURT - 1.5, 10.0, 10.0, 0.72, 8)).difference(arch)
            with k.use("rustic"):
                g8.relief(k, ring, 0.18)
                with k.at(0, thick, 0), k.at(L, 0, 0, yaw=180):
                    g8.relief(k, ring, 0.18)
        with k.use("trim"):
            for y, s in ((0, 0), (thick, 180)):
                with k.at(0 if not s else L, y, 0, yaw=s):
                    g4.string(k, L + 1.0, top - 0.1, 0.3, 0.35, -0.5)
                    if k.lod == 0:
                        for x in (0.9, L - 0.9):                    # shields
                            g8.relief(k, Polygon([(x - 0.5, 9.8), (x - 0.4, 9.1), (x, 8.7), (x + 0.4, 9.1), (x + 0.5, 9.8), (x + 0.3, 10.1), (x - 0.3, 10.1)]), 0.12)
        with k.use("brick"):
            k.box(L + 2, thick + 0.3, 1.5, cx, thick / 2, top, bottom=True)
            merlons(k, [(-1, -0.15), (L + 1, -0.15)], top + 1.5, 1.15, 0.75, 0.6, 0.35)
            merlons(k, [(L + 1, thick + 0.15), (-1, thick + 0.15)], top + 1.5, 1.15, 0.75, 0.6, 0.35)
        if k.lod == 0:
            for i in range(9):
                x = L * (i + 0.5) / 9
                flat_windows(k, [arched(x, top + 0.45, 0.35, 0.8, n=4)], "dark", -0.17)
        if k.lod < 2:
            with k.at(0, 1.0, 0), k.nocollide():                    # portcullis: only its lower teeth hang in the arch
                zone = Polygon(g4.lancet(cx, COURT - 1.5, 8.2, 9.0, 0.72, 8)).intersection(shapely.box(0, COURT + 4.9, L, 20))
                with k.use("iron"):
                    for i in range(17):
                        x = cx - 4 + 8 * i / 16
                        col = zone.intersection(shapely.box(x - 0.05, 0, x + 0.05, 30))
                        if col.is_empty:
                            continue
                        z1 = col.bounds[3]
                        k.box(0.1, 0.1, z1 - COURT - 4.75, x, 0, COURT + 4.75, bottom=True)
                    for z in (5.3, 6.0, 6.7):
                        q = zone.intersection(shapely.box(0, COURT + z, L, COURT + z + 0.12))
                        if not q.is_empty:
                            x0, _, x1, _ = q.bounds
                            k.box(x1 - x0, 0.14, 0.12, (x0 + x1) / 2, 0, COURT + z, bottom=True)
        with k.at(cx, 0, 0):
            k.lamp(0, 1.3, COURT + 5.0, 18)


# ---- Romanesque part ----------------------------------------------------------------------------------------------------------------------
def knights_house(k):
    """Romanesque house behind the gate tower: two ranges with stepped gables, a round tower with a copper cone, a round chapel at the back."""
    long_ = [(-83.7, 8.8), (-81.0, 1.9), (-55.7, 11.1), (-58.8, 17.7)]
    short = [(-67.8, 15.1), (-58.6, 17.0), (-66.5, 33.9), (-75.0, 29.8)]
    def house(ring, eaves, rise, mat):
        for i, L in enumerate(k.sides(ring)):
            with k.use("stone"):
                n = max(1, round(L / 3.4))
                ops = [arched(x + s, 7.6 if eaves > 11 else 6.4, 0.75, 1.9, n=5) for x in g4.spread(L, n, 0.4) for s in (-0.5, 0.5)] + [arched(x, COURT + 0.9, 1.0, 1.9, n=5) for x in g4.spread(L, n, 0.4)]
                wall(k, L, eaves - 0.0 + 2.0, ops if k.lod < 2 else [], 0.3, 0, -2.0)
            lombard(k, L, eaves - 0.8, step=1.2, h=0.8)
        hipped(k, ring, eaves, rise, 0, 0.35, mat, ridge="ridge")
    house([long_[1], long_[2], long_[3], long_[0]], 11.0, 4.6, "tile")
    house([short[1], short[2], short[3], short[0]], 9.6, 4.6, "tile_red")
    for a, b, z, h in ((long_[0], long_[1], 10.4, 6.3), (long_[2], long_[3], 10.4, 6.3), (short[2], short[3], 9.0, 6.2)):
        with k.along(a, b) as L:
            stepped_gable(k, L + 0.5, z, h, 5, 0.6, "stone", "trim", x=-0.25)
            if k.lod < 2:
                with k.at(0, -0.17, 0):
                    flat_windows(k, [arched(L / 2 + s, z + 1.2, 0.6, 1.8, n=4) for s in (-0.45, 0.45)], "dark")
                with k.use("trim"):
                    g4.pinnacle(k, 0.55, 2.0, L / 2, 0.15, z + h, gablets=False)
    with k.at(-75.0, 25.4, 0):                                           # round chapel
        with k.use("stone"):
            drum(k, 3.3, FOOT, 8.6, 16, {i: [lambda L: arched(L / 2, 5.0, 0.6, 1.9, n=4)] for i in range(4, 12, 2)}, depth=0.3)
        with k.use("trim"):
            k.lathe([(3.3, 8.2), (3.55, 8.4), (3.55, 8.7)], 16)
        with k.use("tile_red"):
            k.cone(3.75, 3.6, z=8.6, n=16)
    with k.at(-68.3, 8.4, 0):                                            # stair tower with the green cone
        with k.use("stone"):
            k.prism(ngon(8, 1.6), 0, 15.6, top=False)
            for L in k.sides(ngon(8, 1.6)):
                flat_windows(k, [arched(L / 2, 13.2, 0.5, 1.4, n=4)], "dark")
        spire(k, ngon(8, 1.6), 15.6, 3.4, 0.25, flare=0.15, mat="copper")
    with k.use("trim"):
        for x, y in ((-73.0, 7.6), (-63.6, 22.0), (-61.8, 21.0)):
            k.box(0.9, 1.3, 4.6, x, y, 11.6)
            if k.lod < 2:
                k.box(1.2, 1.6, 0.25, x, y, 15.6, bottom=True); k.box(0.7, 1.1, 0.6, x, y, 16.2)


def lombard(k, L, z, out=0.14, step=1.0, h=0.7):
    """Row of small round arches under a cornice, hanging from z + h down to z: three sides to an arch, 14 triangles each (g4.frieze needs 25)."""
    if k.lod:
        return
    n = max(1, round(L / step)); s = L / n; r = s * 0.40
    bow = [(math.cos(t) * r, math.sin(t) * r) for t in np.radians((180, 125, 55, 0))]
    with k.use("trim"), k.nocollide():
        for i in range(n):
            c = (i + 0.5) * s; a = [(c + x, z + y) for x, y in bow]
            g4.sheet(k, Polygon([(c - s / 2, z), *a, (c + s / 2, z), (c + s / 2, z + h), (c - s / 2, z + h)]), -out)
            for p, q in zip(a[:-1], a[1:]):
                k.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -out, q[1]), (p[0], -out, p[1])])


def cloister(k):
    """Kerengo: four low ranges round a little garden; arcades to the court, tiled roofs."""
    ring = [(-56.4, 12.5), (-41.4, 19.0), (-51.6, 39.2), (-65.6, 32.0)]
    inner = [(-54.7, 20.6), (-49.1, 23.2), (-53.1, 31.6), (-58.6, 28.9)]
    h = COURT + 5.0
    for i, L in enumerate(k.sides(ring)):
        front = i == 0
        with k.use("stone"):
            if front and k.lod < 2:
                arches = [arched(x, COURT - 0.3, 2.1, 3.5, "open", 8) for x in (6.3, 9.3)] + [arched(x + s, COURT + 1.1, 0.75, 1.9, "open", 5) for x in (2.6, 13.4) for s in (-0.95, 0, 0.95)]
                k.wall(L, h + 1.2 + 3, arches, 0.6, z=-3.0, back=0.6)
            else:
                wall(k, L, h + 3, [arched(x, COURT + 1.4, 0.7, 1.9, n=5) for x in g4.spread(L, 5, 1)] if k.lod < 2 else [], 0.3, 0, -3.0)
        lombard(k, L, h - 0.9)
        if front:
            with k.use("trim"):
                g4.string(k, L, h - 0.3, 0.22, 0.3); k.box(L + 0.3, 0.7, 0.2, L / 2, 0.2, h + 1.2, bottom=True); k.box(L, 0.5, 1.6, L / 2, 0.3, h - 0.4)
            with k.use("grey"):                                        # vaulted passage behind the arches
                k.face([(0, 3.4, -3), (L, 3.4, -3), (L, 3.4, h), (0, 3.4, h)]); k.face([(0, 3.4, h - 0.2), (L, 3.4, h - 0.2), (L, 0.6, h - 0.2), (0, 0.6, h - 0.2)])
                k.face([(0, 0.6, -3), (0, 3.4, -3), (0, 3.4, h), (0, 0.6, h)]); k.face([(L, 3.4, -3), (L, 0.6, -3), (L, 0.6, h), (L, 3.4, h)])
            with k.use("court"):
                k.face([(0, 0, COURT - 0.02), (L, 0, COURT - 0.02), (L, 3.4, COURT - 0.02), (0, 3.4, COURT - 0.02)])
            with k.at(0, 3.38, 0):
                flat_windows(k, [arched(x, COURT, 1.6, 2.9, n=6) for x in (2.6, 7.8, 13.0)], "dark")
            shed(k, -0.1, L, -1.0, h - 0.5, 0, h + 0.35, "tile_red")
            if k.lod == 0:
                with k.use("trim"):
                    for x in (4.95, 7.8, 10.65):
                        k.column(3.0, 0.16, x, -0.14, COURT - 0.3, order="gothic", n=8)
                    for x in (6.3, 9.3):
                        g8.relief(k, arched(x, COURT - 0.3, 2.7, 3.8, n=8)[0].difference(arched(x, COURT - 0.3, 2.1, 3.5, n=8)[0]).difference(shapely.box(0, 0, 20, COURT + 2.4)), 0.12)
                with k.at(9.8, 0.2, h + 1.4), k.use("statue"):
                    k.statue(1.9, "robe", tris=260)
    with k.use("court"):
        k.flat(Polygon(inner), COURT - 0.05)
    for i, (a, b) in enumerate(zip(inner, inner[1:] + inner[:1])):    # inner arcades look into the garden
        with k.along(b, a) as L:
            with k.use("stone"):
                ops = [arched(x + s, COURT + 0.9, 0.95, 2.6, "blind", 6) for x in g4.spread(L, 3, 0.2) for s in (-0.55, 0.55)] if k.lod < 2 else []
                wall(k, L, h + 3, ops, 0.7, 0, -3)
                if k.lod < 2:
                    with k.at(0, 0.66, 0):
                        flat_windows(k, ops, "dark")
            if k.lod == 0:
                with k.use("trim"):
                    for x in g4.spread(L, 3, 0.2):
                        k.box(0.22, 0.22, 1.95, x, 0.05, COURT + 0.88, top=False)
    # roofs: planes from the outer ring down to the garden, the front range flat
    r = [np.asarray(p) for p in ring]
    q = [np.asarray(p) for p in inner]
    for i in range(4):
        j = (i + 1) % 4
        with k.use("leadplain" if i == 0 else "tile_red" if i == 2 else "tile"):
            zo, zi = (h + 0.9, h + 0.7) if i == 0 else (h, h)
            m0, m1 = r[i] * 0.45 + q[i] * 0.55, r[j] * 0.45 + q[j] * 0.55
            zm = h + 0.8 if i == 0 else h + 2.0
            k.face([(*r[i], zo), (*r[j], zo), (*m1, zm), (*m0, zm)]); k.face([(*m0, zm), (*m1, zm), (*q[j], zi), (*q[i], zi)])
    for i in (0, 1):                                                     # low walls between the flat roof of the front range and the tiled ones
        with k.along(r[i], q[i]) as L, k.use("trim"):
            g4.slab(k, Polygon([(0, h - 0.2), (L, h - 0.2), (L, h + 0.95), (0.55 * L, h + 2.15), (0, h + 1.05)]), -0.12, 0.12)
    with k.at(-55.6, 38.4, 0):                                           # little octagonal tower on the side of the lake
        ring = ngon(8, 2.3)
        with k.use("trim"):
            k.prism(ring, FOOT, 12.2, top=False)
            if k.lod < 2:
                k.cornice(ring, 0.2, 0.3, z=9.0, closed=True, kind="simple")
                for L in k.sides(ring):
                    flat_windows(k, [rect(L / 2, 10.0, 0.6, 1.0)], "dark")
        spire(k, ring, 12.2, 3.9, 0.35, flare=0, mat="tile_red")


def jak(k):
    """Copy of the front of the church of Jak: stepped portal under a gable with Christ and the apostles, two spired towers, a bell tower with a saddle roof."""
    G = COURT + 0.75                                                    # floor of the portal, five steps above the court
    with k.at(-34.75, 20.85, 0, yaw=26.8):
        W = 13.5
        tw = 3.7
        tz = G + 8.3
        # towers
        for s in k.mirrored("x"):
            with k.at(W / 2 - tw / 2, tw / 2, 0):
                ring = [(-tw / 2, -tw / 2), (tw / 2, -tw / 2), (tw / 2, tw / 2), (-tw / 2, tw / 2)]
                for i, L in enumerate(k.sides(ring)):
                    with k.use("stone"):
                        k.face([(0, 0, -2), (L, 0, -2), (L, 0, G + 5.6), (0, 0, G + 5.6)])
                    with k.use("grey"):
                        wall(k, L, tz - G - 5.6, [rect(L / 2, G + 6.0, 0.4, 1.5)] if k.lod < 2 else [], 0.3, 0, G + 5.6, glass="dark")
                    lombard(k, L, tz - 0.85)
                    if k.lod == 0:
                        with k.use("stone"):
                            for x in (0.22, L - 0.22):
                                g8.block(k, x - 0.22, x + 0.22, G + 5.6, tz - 0.3, 0.06)
                with k.use("trim"):
                    if k.lod < 2:
                        k.cornice(ring, 0.18, 0.3, z=G + 5.45, closed=True, kind="simple")
                    k.cornice(ring, 0.28, 0.4, z=tz - 0.3, closed=True, kind="simple")
                with k.use("leadplain"):
                    k.flat(ring, tz + 0.1)
                # open lantern with four gablets and the spire
                b = 1.35
                with k.use("trim"):
                    if k.lod == 2:
                        k.box(2 * b, 2 * b, 2.2, z=tz)
                    else:
                        for i in range(4):
                            with k.at(yaw=90 * i), k.at(0, -b, 0):
                                g4.slab(k, Polygon([(-b, tz + 0.1), (b, tz + 0.1), (b, tz + 1.8), (0, tz + 3.1), (-b, tz + 1.8)]).difference(arched(0, tz + 0.3, 1.0, 1.9, n=6)[0]), -0.12, 0.3)
                                if k.lod == 0:
                                    with k.use("statue"):
                                        k.statue(0.9, "robe", 0, 0.1, tz + 3.0, tris=110)
                    k.pyramid([(-b * 0.8, -b * 0.8), (b * 0.8, -b * 0.8), (b * 0.8, b * 0.8), (-b * 0.8, b * 0.8)], 5.0, tz + 1.7)
                if k.lod < 2:
                    with k.use("dark"):                             # dark inside, up to the foot of the spire
                        k.box(1.6 * b, 1.6 * b, 1.61, z=tz + 0.1, top=False)
                if k.lod < 2:
                    with k.use("statue"):
                        k.statue(1.3, "robe", 0, 0, tz + 6.5, tris=160)
                if k.lod == 0:                                      # figure in a niche on the front
                    with k.at(0.6, -tw / 2, 0):
                        flat_windows(k, [arched(0, G + 2.6, 0.75, 1.7, n=5)], "dark"); g8.dressed(k, arched(0, G + 2.6, 0.75, 1.7, n=5), "trim", 0.1, 0.06)
                        with k.use("statue"):
                            k.statue(1.3, "robe", 0, -0.12, G + 2.65, tris=180)
        # middle: gable with the portal, 0.7 m before the towers
        gw, eave, peak = 8.6, G + 5.7, G + 9.9
        front = Polygon([(-gw / 2, -2), (gw / 2, -2), (gw / 2, eave), (0, peak), (-gw / 2, eave)])
        with k.at(0, -0.75, 0):
            R, spring = 3.05, G + 2.6
            pw, ph = 2 * R, spring + R - G
            hole = arched(0, G, pw, ph, n=12)[0]
            if k.lod < 2:
                n = 6
                small = []
                if k.lod == 0:                                      # thirteen niches that climb with the gable
                    for i in range(-5, 6):
                        x = i * 0.72
                        zf = G + 6.15 - abs(i) * 0.47
                        small.append(arched(x, zf, 0.58, 1.75, n=5)[0])
                with k.use("stone"):
                    g4.sheet(k, front.difference(shapely.union_all([hole, *small]))); g4.sheet(k, front.intersection(shapely.box(-9, eave, 9, 99)), 0.7, back=True)
                    for x in (-gw / 2, gw / 2):
                        k.face([(x, 0, -2), (x, 0.8, -2), (x, 0.8, eave), (x, 0, eave)][::1 if x > 0 else -1])
                for q in small:
                    with k.use("dark"):
                        g4.sheet(k, q, 0.35)
                    with k.use("trim"):
                        g4.rim(k, list(shapely.geometry.polygon.orient(q).exterior.coords)[:-1], 0, 0.35)
                    x0, z0, x1, _ = q.bounds
                    with k.use("statue"):
                        k.statue(1.45, "robe", (x0 + x1) / 2, 0.02, z0 + 0.05, tris=130)
                # stepped portal: rings of stones, each smaller and deeper
                for i in range(n):
                    a, b = R - i * 0.32, R - (i + 1) * 0.32
                    y = i * 0.42
                    oa, ob = arched(0, G, 2 * a, spring + a - G, n=12)[0], arched(0, G, 2 * b, spring + b - G, n=12)[0]
                    with k.use("trim" if i % 2 else "stone"):
                        g4.sheet(k, oa.difference(ob), y + 0.42)
                        g4.rim(k, [p for p in shapely.geometry.polygon.orient(oa).exterior.coords][:-1], y, y + 0.42)
                    if k.lod == 0 and i < n - 1:
                        with k.use("trim"):
                            for s in (-1, 1):
                                k.lathe([(0.15, 0), (0.15, 0.2), (0.085, 0.25), (0.085, 2.25), (0.15, 2.5), (0.17, 2.6)], 6, s * (b + 0.17), y + 0.30, G)
                            pts = [((b + 0.17) * math.cos(t), y + 0.30, spring + (b + 0.17) * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
                            with k.nocollide():
                                k.tube(pts, 0.085, 5, caps=False)
                yb = n * 0.42
                b = R - n * 0.32
                with k.use("trim"):
                    g4.sheet(k, arched(0, G, 2 * b, spring + b - G, n=12)[0].difference(rect(0, G, 1.7, 2.5)[0]), yb)
                with k.use("door"):
                    k.face([(-0.85, yb + 0.2, G), (0.85, yb + 0.2, G), (0.85, yb + 0.2, G + 2.5), (-0.85, yb + 0.2, G + 2.5)])
                with k.use("step"):
                    k.face([(-R, 0, G), (R, 0, G), (R, yb + 0.2, G), (-R, yb + 0.2, G)])
                if k.lod == 0:                                      # zigzag round the arch
                    with k.use("trim"), k.nocollide():
                        for i in range(27):
                            t0, t1 = math.pi * i / 27, math.pi * (i + 1) / 27
                            tm = (t0 + t1) / 2
                            f = lambda r, t: (r * math.cos(t), spring + r * math.sin(t))
                            g8.relief(k, Polygon([f(R + 0.02, t0), f(R + 0.3, tm), f(R + 0.02, t1)]), 0.1)
                    with k.use("dark"):
                        for x in (-0.17, 0.17):
                            g4.sheet(k, arched(x, G + 8.5, 0.24, 0.6, n=4)[0], -0.02)
                    with k.use("statue"):                              # two lions beside the steps
                        for s in (-1, 1):
                            k.lion(1.2, s * (R + 0.25), -0.3, G, tris=420)
            else:
                with k.use("stone"):
                    g4.sheet(k, front)
                with k.use("dark"):
                    g4.sheet(k, arched(0, G, 4.6, 5.0, n=5)[0], -0.05)
            with k.use("tile_red"):
                for s in k.mirrored("x"):
                    k.face([(gw / 2 + 0.3, -0.3, eave - 0.05), (gw / 2 + 0.3, 3.4, eave - 0.05), (0, 3.4, peak + 0.25), (0, -0.3, peak + 0.25)])
            with k.use("trim"):
                if k.lod < 2:
                    g4.gable_coping(k, gw + 0.2, peak - eave, eave, 0.3, 0.22, 0.2)
        # steps
        with k.use("step"):
            with k.at(0, -0.75 - 5 * 0.36, 0):
                k.stairs(8.2, 5, 0.15, 0.36, COURT)
        # nave, bell tower, side gable, apse
        with k.use("grey"):
            k.prism([(-W / 2 + 0.4, tw), (W / 2 - 0.4, tw), (W / 2 - 0.4, 14.8), (-W / 2 + 0.4, 14.8)], FOOT, G + 7.4, top=False)
        ring = [(W / 2 - 0.4, tw - 0.4), (W / 2 - 0.4, 14.8), (-W / 2 + 0.4, 14.8), (-W / 2 + 0.4, tw - 0.4)]
        hipped(k, ring, G + 7.4, 4.6, 0, 0.35, "tile", ridge="ridge")
        with k.use("grey"):
            k.face([(W / 2 - 0.4, 14.8, G + 7.4), (-W / 2 + 0.4, 14.8, G + 7.4), (0, 14.8, G + 12.0)])
        for s, (a, b) in ((1, ((W / 2 - 0.4, tw), (W / 2 - 0.4, 14.8))), (-1, ((-W / 2 + 0.4, 14.8), (-W / 2 + 0.4, tw)))):
            with k.along(a, b) as L:
                lombard(k, L, G + 6.6)
                if k.lod < 2:
                    with k.use("stone"):
                        for x in (0.4, L * 0.52, L - 0.4):
                            g8.block(k, x - 0.4, x + 0.4, FOOT, G + 7.0, 0.12)
                    flat_windows(k, [arched(x, G + 3.4, 0.8, 2.2, n=5) for x in (L * 0.27, L * 0.75)]); [g8.dressed(k, arched(x, G + 3.4, 0.8, 2.2, n=5), "trim", 0.2, 0.08) for x in (L * 0.27, L * 0.75)]
        with k.at(W / 2 - 0.4, tw + 2.9, 0, yaw=90):                    # gabled porch on the right side
            w = 5.0
            with k.use("stone"):
                k.box(w, 2.6, G + 5.8 + 2, 0, 0, -2)
                k.face([(-w / 2, -1.3, G + 5.8), (w / 2, -1.3, G + 5.8), (0, -1.3, G + 8.9)])
            if k.lod < 2:
                with k.at(-w / 2, -1.3, 0):
                    lombard(k, w, G + 5.0); g4.frieze(k, w - 1.0, G + 3.6, 0.7, 1.2, 0.1, x=0.5, sharp=0.5, mat="trim")
                    flat_windows(k, [round_(w / 2, G + 6.9, 0.55, n=12)]); g8.dressed(k, round_(w / 2, G + 6.9, 0.55, n=12), "trim", 0.18, 0.1, sill_d=0)
            with k.use("tile"):
                for s in k.mirrored("x"):
                    k.face([(w / 2 + 0.3, -1.6, G + 5.5), (w / 2 + 0.3, 4.0, G + 5.5), (0, 4.0, G + 9.1), (0, -1.6, G + 9.1)])
        with k.at(0, 14.8, 0):                                          # apse
            r = 3.6
            with k.use("stone"):
                drum(k, r, FOOT, G + 5.6, 12, {i: [lambda L: arched(L / 2, G + 2.0, 0.8, 2.4, n=5)] for i in (2, 5, 8)}, a0=0, a1=180, depth=0.3)
            with k.use("trim"):
                k.lathe([(r, G + 5.2), (r + 0.25, G + 5.4), (r + 0.25, G + 5.7)], 12, a0=0, a1=180)
            with k.use("tile"):
                k.lathe([(r + 0.3, G + 5.6), (0, G + 8.0)], 12, a0=0, a1=180)
        bw, z1, z2 = 5.0, G + 11.4, G + 15.6
        with k.at(0, 4.6, 0):
            ring = [(-bw / 2, -bw / 2 + 0.6), (bw / 2, -bw / 2 + 0.6), (bw / 2, bw / 2 - 0.2), (-bw / 2, bw / 2 - 0.2)]
            with k.use("stone"):                                    # round choir under the tower
                k.lathe([(4.3, G + 5.0), (4.3, G + 8.4)], 16)
            with k.use("trim"):
                k.lathe([(4.3, G + 8.1), (4.55, G + 8.3), (4.55, G + 8.55)], 16)
            with k.use("tile"):
                k.lathe([(4.6, G + 8.5), (2.3, G + 10.2)], 16)
            for i, L in enumerate(k.sides(ring)):
                with k.use("grey"):
                    k.face([(0, 0, G + 7), (L, 0, G + 7), (L, 0, z1), (0, 0, z1)])
                    top = Polygon([(0, z1), (L, z1), (L, z2), (L / 2, z2 + 3.0), (0, z2)]) if i in (0, 2) else shapely.box(0, z1, L, z2)
                    o = arched(L / 2, z1 + 0.35, 2.0 if i in (0, 2) else 1.3, 2.7, n=8)[0]
                    g4.pierced(k, top, [list(o.exterior.coords)[:-1]] if k.lod < 2 else [])
                if k.lod < 2:
                    with k.use("trim"):
                        g4.rim(k, list(shapely.geometry.polygon.orient(o).exterior.coords)[:-1], 0, 0.5)
                        g8.dressed(k, (o, ""), "trim", 0.25, 0.06, sill_d=0)
                        g4.string(k, L, z1 - 0.15, 0.14, 0.25); g4.string(k, L, z2 - 0.5, 0.1, 0.18)
                        for x in (0.3, L - 0.3):
                            g8.block(k, x - 0.3, x + 0.3, G + 7, z2 - 0.5, 0.05)
                        if k.lod == 0:
                            for x in ([L / 2 - 0.75, L / 2, L / 2 + 0.75] if i in (0, 2) else [L / 2 - 0.45, L / 2 + 0.45]):
                                k.column(1.75, 0.13, x, 0.22, z1 + 0.35, order="gothic", n=6)
                            if i in (0, 2):
                                g4.slab(k, o.intersection(shapely.box(-9, z1 + 2.1, 99, 99)).difference(shapely.union_all([arched(L / 2 + d, z1 + 1.5, 0.62, 1.05, n=5)[0] for d in (-0.375, 0.375)])), 0.1, 0.35)
            with k.use("dark"):
                if k.lod < 2:
                    k.box(bw - 1.1, bw - 1.9, 3.4, 0, 0.2, z1 + 0.1)
            with k.use("tile"):
                y0, y1 = -bw / 2 + 0.3, bw / 2 + 0.1
                for s in k.mirrored("x"):
                    g4.sloped(k, [(bw / 2 + 0.3, y0, z2 - 0.3), (bw / 2 + 0.3, y1, z2 - 0.3), (0, y1, z2 + 3.15), (0, y0, z2 + 3.15)], 0.14)
            with k.use("trim"):
                with k.at(0, -bw / 2 + 0.6, 0):
                    g4.gable_coping(k, bw + 0.3, 3.1, z2 - 0.05, 0.25, 0.2, 0.25)
            if k.lod < 2:
                with k.use("statue"):
                    k.statue(1.4, "seated", 0, -bw / 2 + 0.7, z2 + 3.2, tris=200)


# ---- Renaissance house, Apostles' tower, yard ----------------------------------------------------------------------------------------------
APOSTLES = [(-27.5, -16.5), (-14.8, -17.2), (-14.3, -8.1), (-27.0, -7.4)]


def onion(k, r, z, mat, n=8, scale=1.0, tip=None):
    """Copper cap of a turret: bell, neck, ball and needle; r radius of the eaves, scale heights."""
    s = scale
    pr = [(r, 0), (r * 0.94, 0.25 * s), (r * 0.7, 0.55 * s), (r * 0.34, 0.9 * s), (r * 0.16, 1.3 * s), (0.05, 1.9 * s)] if k.lod < 2 else [(r, 0), (r * 0.5, 0.6 * s), (0.05, 1.9 * s)]
    with k.use(mat):
        k.lathe([(a, z + b) for a, b in pr], n, crease=50)
        g8.spike(k, (tip or 1.6 * s), z=z + 1.8 * s, r=0.1)


def apostles_tower(k):
    """Tower with the open wooden gallery and the four copper-capped turrets (after the clock tower of Segesvar)."""
    p = [np.asarray(q) for q in APOSTLES]
    c = sum(p) / 4
    for i, L in enumerate(k.sides(APOSTLES)):
        with k.use("cream"):
            ops = [rect(L * q, z, 0.6, 1.6) for q in (0.3, 0.7) for z in (10.2, 16.6)] if k.lod < 2 else []
            door = [(Polygon(g4.lancet(L / 2, COURT - 0.3, 3.0, 4.4, 0.75, 5)), "door")] if i in (2, 3) and k.lod < 2 else []
            wall(k, L, 20.5 - FOOT, ops + door, 0.3, 0, FOOT, glass="glass")
        with k.use("trim"):
            quoins(k, 0, COURT, 20.4, 1, (0.9, 0.55), 0.72); quoins(k, L, COURT, 20.4, -1, (0.9, 0.55), 0.72)
            if k.lod == 0 and door:
                g8.relief(k, Polygon(g4.lancet(L / 2, COURT - 0.3, 3.7, 4.9, 0.75, 5)).difference(door[0][0]), 0.15)
        with k.use("brick"):
            k.face([(0, -0.06, 20.5), (L, -0.06, 20.5), (L, -0.06, 24.1), (0, -0.06, 24.1)])
        if k.lod < 2:
            with k.use("trim"):
                g4.string(k, L, 20.4, 0.22, 0.3); g4.string(k, L, 23.0, 0.18, 0.25)
                if k.lod == 0:
                    with k.at(0, -0.06, 0):
                        for x in g4.spread(L, max(4, round(L / 1.25)), 0.5):
                            g8.block(k, x - 0.24, x + 0.24, 21.3, 21.95, 0.1); g8.block(k, x - 0.1, x + 0.1, 20.95, 21.3, 0.08)
    head = grown(APOSTLES, 0.35)
    if k.lod < 2:
        with k.use("trim"):                                            # floor and parapet of the gallery
            k.prism(head, 23.9, 24.25, bottom=True)
        for L in k.sides(head):
            with k.use("brick"):
                k.box(L, 0.25, 0.75, L / 2, 0.13, 24.2)
            n = max(4, round(L / 1.35))
            s = L / n
            with k.use("dark"), k.nocollide():
                heads = [arched(s * (j + 0.5), 24.0, s - 0.22, 1.9, n=5)[0] for j in range(n)]
                g4.slab(k, shapely.box(0, 24.9, L, 26.4).difference(shapely.union_all(heads)), 0.05, 0.25) if k.lod == 0 else [k.box(0.2, 0.2, 2.2, s * j, 0.15, 24.2) for j in range(n + 1)]
        with k.use("cream"):
            k.prism(grown(APOSTLES, -1.7), 24.2, 26.6, top=False)
    else:
        with k.use("dark"):
            k.prism(APOSTLES, 24.1, 26.2, top=False)
    at = lambda s: [tuple(c + (q - c) * s) for q in p]
    with k.use("tile"):
        for (a, za), (b, zb) in zip([(grown(APOSTLES, 0.9), 25.9), (at(0.66), 28.4), (at(0.42), 31.4)], [(at(0.66), 28.4), (at(0.42), 31.4), (at(0.17), 35.4)]):
            g8.skirt(k, a, za, b, zb)
        if k.lod == 0:
            k.face([(*q, 25.9) for q in grown(APOSTLES, 0.9)][::-1])
    if k.lod == 0:
        for q in p:
            g4.ridge_roll(k, (*(c + (q - c) * 0.66), 28.4), (*(c + (q - c) * 0.42), 31.4), 0.15, "ridge"); g4.ridge_roll(k, (*(c + (q - c) * 0.42), 31.4), (*(c + (q - c) * 0.17), 35.4), 0.15, "ridge")
    yaw = math.degrees(math.atan2(*(p[1] - p[0])[::-1]))
    for q in p:
        with k.at(*(c + (q - c) * 0.86), 0, yaw=yaw):
            b = 0.85
            sq = [(-b, -b), (b, -b), (b, b), (-b, b)]
            with k.use("tile"):
                k.frustum(shrunk(sq, 1.25), 3.0, 0.62, 26.6)
            with k.use("dark"):
                k.prism(ngon(6, 0.52), 29.4, 30.6, top=False)
            if k.lod == 0:
                with k.use("copper"):
                    for a in k.ring(6, 0.62):
                        k.box(0.1, 0.1, 1.2, 0, 0, 29.4)
            if k.lod == 0:
                with k.use("copper"):
                    k.lathe([(0, 30.5), (0.97, 30.52)], 8)
            onion(k, 0.95, 30.5, "copper", 8, 0.85)
    with k.at(*c, 0):                                                # lantern, bell, second lantern, needle
        with k.use("copper"):
            k.lathe([(0.6, 35.1), (1.35, 35.2), (1.6, 35.4), (1.6, 35.7), (1.3, 35.75)], 10)
        with k.use("dark"):
            k.lathe([(1.0, 35.7), (1.0, 37.0)], 10)
        if k.lod < 2:
            with k.use("copper"):
                for a in k.ring(10, 1.25):
                    k.box(0.16, 0.16, 1.4, 0, 0, 35.7)
        with k.use("copper"):
            k.lathe([(0, 36.9), (1.3, 36.9), (1.85, 37.1), (1.9, 37.5), (1.6, 38.2), (1.0, 39.0), (0.62, 39.6), (0.6, 39.8)] if k.lod < 2 else [(1.85, 37.0), (0.6, 39.7)], 12, crease=50)
            if k.lod < 2:
                for a in k.ring(6, 0.46):
                    k.box(0.1, 0.1, 1.2, 0, 0, 39.7)
                k.lathe([(0.28, 39.7), (0.28, 40.9)], 6)
                k.lathe([(0, 40.8), (0.55, 40.8), (0.78, 41.0), (0.6, 41.6), (0.3, 42.0), (0.22, 42.4)], 8, crease=50)
            else:
                k.lathe([(0.5, 39.7), (0.3, 42.3)], 5)
            k.lathe([(0.22, 42.3), (0.05, 45.4), (0, 45.6)], 5)
            if k.lod < 2:
                k.sphere(0.16, z=45.3, n=6); k.box(0.05, 0.05, 0.9, z=45.4)


def renaissance_house(k):
    """Red brick house with stone windows, a crest of white pinnacles and the terrace with balustrade towards the court."""
    ring = [(-7.6, -32.6), (7.8, -26.9), (-1.3, -5.8), (-4.4, -8.0), (-8.4, -9.8), (-11.8, -10.4), (-14.1, -10.4)]
    house = [(-7.6, -32.6), (7.8, -26.9), (1.9, -13.2), (-12.3, -16.6)]
    top = 13.2
    for i, L in enumerate(k.sides(house)):
        with k.use("rustic"):
            k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, COURT + 1.0), (0, 0, COURT + 1.0)])
        xs = g4.spread(L, max(3, round(L / 3.4)), 0.6)
        ops = [rect(x, 9.2, 1.25, 2.2) for x in xs] + [rect(x, 5.0, 1.15, 1.9) for x in xs]
        with k.use("brick"):
            wall(k, L, top - COURT - 1.0, ops if k.lod < 2 else [], 0.25, 0, COURT + 1.0)
        if k.lod == 0:
            for j, o in enumerate(ops):
                g8.dressed(k, o, "trim", 0.2, 0.08, "triangle" if j < len(xs) else "flat", top_d=0.22, top_h=0.16)
        with k.use("trim"):
            g4.string(k, L, 8.0, 0.16, 0.3); g4.string(k, L, top - 0.35, 0.3, 0.45)
            quoins(k, 0, COURT + 1.0, top - 0.4, 1, h=0.62); quoins(k, L, COURT + 1.0, top - 0.4, -1, h=0.62)
        with k.use("brick"):
            merlons(k, [(0, 0), (L, 0)], top, 1.5, 1.3, 1.0, 0.4, cap="trim")
        if k.lod == 0:
            with k.use("trim"):
                for x in (0.3, L - 0.3):
                    g4.pinnacle(k, 0.55, 2.6, x, 0.3, top, gablets=False)
    with k.use("leadplain"):
        k.flat(house, top + 0.1)
    # terrace with an arcade below
    ter = ccw([(1.9, -13.2), (-1.3, -5.8), (-4.4, -8.0), (-8.4, -9.8), (-11.8, -10.4), (-14.1, -10.4), (-12.3, -16.6)])
    with k.use("grey"):
        k.prism(ter, FOOT, 8.0, top=False)
    with k.use("court"):
        k.flat(ter, 8.0)
    front = [(-1.3, -5.8), (-4.4, -8.0), (-8.4, -9.8), (-11.8, -10.4), (-14.1, -10.4)]
    with k.use("trim"):
        k.cornice(front, 0.3, 0.4, z=7.7, kind="simple")
        g8.balusters(k, front, 1.0, 8.0, 0.5, 2.2, grade="far")
    if k.lod < 2:
        for a, b in zip(front[:-1], front[1:]):
            with k.along(a, b) as L:
                if L > 3:
                    flat_windows(k, [arched(L / 2, COURT, 1.9, 3.2, n=6)], "dark"); g8.dressed(k, arched(L / 2, COURT, 1.9, 3.2, n=6), "trim", 0.25, 0.1, sill_d=0)


def yard(k):
    """Outworks by the lake: ruined wall, the round bastion with its cone, a small round tower."""
    with k.use("rustic"):
        k.prism(ngon(12, 5.0, -4.0, -45.0), FOOT, 7.2, top=False)
    with k.use("rubble"):
        k.flat(ngon(12, 5.0, -4.0, -45.0), 7.2)
        if k.lod < 2:                                               # broken edge of the ruin
            for i, L in enumerate(k.sides(ngon(12, 5.0, -4.0, -45.0))):
                h = (1.6, 0.7, 2.4, 1.1, 0.5, 1.9, 2.9, 1.3, 0.8, 2.1, 1.0, 2.6)[i]
                k.box(L, 0.8, h, L / 2, 0.4, 7.2)
    with k.at(6.0, -47.7, 0):
        with k.use("rustic"):
            drum(k, 3.9, FOOT, 9.9, 16)
        with k.use("stone"):
            drum(k, 4.1, 9.9, 11.9, 16, {i: [lambda L: rect(L / 2, 10.5, 0.4, 0.9)] for i in range(0, 16, 2)}, glass="dark")
        with k.use("trim"):
            k.lathe([(3.9, 9.5), (4.25, 9.75), (4.25, 10.0), (4.1, 10.0)], 16)
        spire(k, ngon(16, 4.15), 11.9, 7.4, 0.5, flare=0.12, foot=0.16, mat="tile")
        with k.use("trim"):
            k.lathe([(0.3, 19.0), (0.22, 19.8), (0, 20.0)], 6)
        with k.use("iron"):
            g8.spike(k, 1.8, z=19.6)
    wallline = [(10.0, -46.6), (19.0, -43.9), (28.8, -44.4), (31.0, -44.4)]
    with k.use("rustic"):
        for a, b in zip(wallline[:-1], wallline[1:]):
            with k.along(a, b) as L:
                k.box(L + 0.3, 1.2, 6.4 - FOOT, L / 2, 0.6, FOOT)
                with k.use("brick"):
                    merlons(k, [(0, 0), (L, 0)], 6.4, 1.3, 1.1, 0.8, 0.5)
    ring = [(-0.4, -39.9), (0.4, -42.5), (10.0, -46.0), (18.6, -43.6), (28.0, -44.0), (30.0, -40.4), (27.9, -37.7), (18.6, -37.8), (18.1, -36.3), (7.2, -38.9), (6.6, -37.6)]
    with k.use("brick"):
        k.prism(ring, FOOT, 5.6, top=False)
    with k.use("court"):
        k.flat(ring, 5.6)
    with k.at(33.2, -42.5, 0):
        with k.use("rustic"):
            drum(k, 2.9, FOOT, 7.6, 14, {i: [lambda L: rect(L / 2, 5.6, 0.35, 1.0)] for i in range(0, 14, 3)}, glass="dark")
        spire(k, ngon(14, 2.95), 7.6, 5.0, 0.4, flare=0.12, foot=0.16, mat="tile")
        with k.use("iron"):
            g8.spike(k, 1.6, z=12.3)


# ---- Baroque wing -------------------------------------------------------------------------------------------------------------------------
EAVES, MIDDLE, BASE = 18.2, 10.6, 4.4
WING_AT, WING_YAW = (25.95, 23.4), 227.6                             # frame B of the Baroque wing
YARDS = [shapely.box(8.5, 17.6, 24.9, 36.4), shapely.box(-26.5, 17.6, -11.2, 36.4)]      # its two courtyards in frame B; the terrain lies up to 3 m above their floors, so the city is cut out there


def yellow_bay(k, L, columns=False, door=False, w=2.5, statues=True, rail=True):
    """One bay of the court front: rusticated ground floor with a segment-headed window, tall round-headed window above, cornice, balustrade."""
    if k.lod == 2:
        with k.use("yellow"):
            k.face([(0, 0, FOOT + 2), (L, 0, FOOT + 2), (L, 0, EAVES + 0.6), (0, 0, EAVES + 0.6)])
        flat_windows(k, [])
        with k.use("window"):
            k.face([(L / 2 - w / 2, -0.05, 11.8), (L / 2 + w / 2, -0.05, 11.8), (L / 2 + w / 2, -0.05, 16.8), (L / 2 - w / 2, -0.05, 16.8)])
        return
    low = arched(L / 2, BASE - 0.4, 1.9, 3.9, "door", 7) if door else segmental(L / 2, 5.4, min(2.1, L * 0.5), 3.1, 0.7, n=6)
    up = arched(L / 2, 11.7, w, 5.3, n=6)
    with k.use("yellowband"):
        wall(k, L, MIDDLE - 2 - FOOT + 0.0, [low], 0.35, 0, FOOT + 2, glass="window")
    with k.use("yellow"):
        wall(k, L, EAVES - MIDDLE, [up], 0.4, 0, MIDDLE, glass="window")
    with k.use("cap"):
        g4.string(k, L, MIDDLE - 0.1, 0.32, 0.55)
        if k.lod == 0:
            g8.frame(k, low, 0.25, 0.08); g8.frame(k, up, 0.24, 0.1)
            for x in (L / 2,):
                g8.strip(k, 0.45, x, 8.6 if not door else 8.0, 0.9, 0.3); g8.strip(k, 0.4, x, 16.7, 0.8, 0.28)
            for x in np.arange(L / 2 - w / 2 + 0.2, L / 2 + w / 2, 0.36):   # little balusters under the window
                k.box(0.15, 0.15, 0.55, x, -0.09, 11.0, top=False)
            g8.block(k, L / 2 - w / 2 - 0.2, L / 2 + w / 2 + 0.2, 11.55, 11.7, 0.2)
        for x in (0.0, L):
            if L > 3.4:
                g8.block(k, max(0, x - 0.42), min(L, x + 0.42), MIDDLE + 0.4, EAVES - 0.7, 0.14)
        if k.lod == 0 and statues and L > 3.4:                       # atlantes between the windows
            with k.use("statue"):
                k.statue(2.0, "robe", 0, -0.28, 14.4, tris=96)


def yellow_top(k, path, statues=(), rail=True, closed=False):
    """Cornice and balustrade along a path (outside on its right), figures over the points `statues`."""
    with k.use("cap"):
        k.cornice(path, 0.75, 1.0, z=EAVES - 0.4, closed=closed)
        if k.lod == 0:
            g8.modillions(k, path, 1.2, 0.3, 0.5, 0.26, EAVES - 0.38, closed)
        if rail:
            g8.balusters(k, path, 1.05, EAVES + 0.65, 0.85, 4.5, closed=closed, r=0.12, n=5, grade="far")
    if statues and k.lod < 2:
        with k.use("statue"):
            for i, p in enumerate(statues):
                with k.at(*p, EAVES + 1.7):
                    if k.lod == 0:
                        k.statue(2.1, ("raised", "robe", "standing")[i % 3], yaw=180, tris=104)
                    else:
                        k.box(0.5, 0.5, 2.0)


def paired_columns(k, x, z0, z1, gap=1.1, out=0.75, r=0.36):
    """Pair of columns on a pedestal before the wall, with a piece of entablature."""
    if k.lod == 2:
        return
    with k.use("yellowband"):
        k.box(gap + 1.1, out + 0.55, MIDDLE - 1.0 - FOOT, x, -(out + 0.55) / 2, FOOT + 1)
    with k.use("cap"):
        k.box(gap + 1.3, out + 0.75, 0.5, x, -(out + 0.55) / 2, MIDDLE, bottom=True)
        for d in (-gap / 2, gap / 2):
            s9.column(k, z1 - z0 - 0.5, r, x + d, -out + 0.1, z0 + 0.5, fine=None, leaves=5) if k.lod == 0 else g8.column(k, z1 - z0 - 0.5, r, x + d, -out + 0.1, z0 + 0.5, n=5)
        k.box(gap + 1.1, out + 0.5, EAVES - z1 + 0.6, x, -(out + 0.5) / 2, z1, bottom=True)


def figure_group(k, x, y, z, h, yaw=0, n=3, tris=84):
    if k.lod == 2:
        return
    with k.use("statue"):
        for i in range(n if k.lod == 0 else 1):
            k.statue(h * (1 - 0.18 * (i % 2)), ("raised", "seated", "robe")[i % 3], x + (i - (n - 1) / 2) * h * 0.42, y, z, yaw=yaw + (i - 1) * 25, tris=tris)


def round_pavilion(k):
    """Corner pavilion with the silver dome; frame at the centre of its circle, front towards -y."""
    r = 6.0
    n = 5
    a0, a1 = 180 - 8, 360 + 8
    pts = [(r * math.cos(t), r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]
    for i in range(n):
        with k.along(pts[i], pts[i + 1]) as L:
            yellow_bay(k, L, door=False, w=2.3 if i != 2 else 2.6, statues=False)
            if k.lod < 2:
                paired_columns(k, 0.0, MIDDLE, 16.9, 0.0, 0.5, 0.33) if i else None
    yellow_top(k, pts)
    ring = ngon(20, 5.0)
    with k.use("leadplain"):
        k.flat([(r * math.cos(t), r * math.sin(t)) for t in np.radians(np.linspace(0, 360, 21)[:-1])], EAVES + 0.6)
    with k.use("cap"):
        k.lathe([(4.9, EAVES + 0.5), (4.9, 20.2), (5.1, 20.4), (5.1, 20.6), (4.7, 20.6)], 20)
    with k.use("lead"):
        prof = [(4.75, 20.5), (4.35, 21.5), (4.2, 22.4), (4.3, 23.4), (4.05, 24.8), (3.4, 26.3), (2.4, 27.6), (1.2, 28.4), (0.5, 28.6)] if k.lod < 2 else [(4.75, 20.4), (4.2, 23.6), (2.6, 27.4), (0.5, 28.6)]
        k.lathe(prof, 20, crease=80)
    if k.lod < 2:
        with k.use("leadplain"):
            k.lathe([(4.3, 22.9), (4.6, 23.1), (4.6, 23.4), (4.3, 23.5)], 20)
            if k.lod == 0:
                p = np.array(prof)
                for i in range(8):
                    a = 2 * math.pi * (i + 0.5) / 8
                    path = np.column_stack([p[:, 0] * math.cos(a), p[:, 0] * math.sin(a), p[:, 1]])
                    k._strip(path, (-math.sin(a), math.cos(a), 0), 0.7, 0.16, center=(0, 0, 23))
            k.lathe([(0.5, 28.5), (0.9, 29.0), (0.45, 29.6), (1.0, 30.4), (0.5, 31.0), (0.25, 31.6), (0.1, 32.5)], 8, crease=40)
        for i in range(1, n):                                       # figures above the columns
            q = np.asarray(pts[i]) * 1.03
            with k.at(*q, 0, yaw=math.degrees(math.atan2(q[1], q[0])) + 90):
                with k.use("cap"):
                    k.box(1.6, 1.0, 1.5, z=EAVES + 0.6)
                figure_group(k, 0, 0, EAVES + 2.1, 2.3, n=2)


def centre_pavilion(k):
    """Middle of the court front: portal, paired columns, gable full of figures, attic with oval windows and the curved mansard with its crown."""
    w = 11.2
    with k.at(-w / 2, 0, 0):
        big = arched(w / 2, 11.4, 4.3, 6.6, n=10)
        low = arched(w / 2, BASE - 0.4, 2.8, 4.5, "door", 8)
        with k.use("yellowband"):
            wall(k, w, MIDDLE - FOOT - 2, [low] if k.lod < 2 else [], 0.5, 0, FOOT + 2)
        with k.use("yellow"):
            wall(k, w, EAVES + 0.6 - MIDDLE, [big] if k.lod < 2 else [], 0.5, 0, MIDDLE, glass="window")
        if k.lod < 2:
            with k.use("cap"):
                g8.frame(k, big, 0.35, 0.16); g8.frame(k, low, 0.35, 0.14)
                k.box(5.4, 1.5, 0.3, w / 2, -0.75, MIDDLE - 0.2, bottom=True)
                g8.balusters(k, [(w / 2 - 2.6, -1.4), (w / 2 + 2.6, -1.4)], 1.0, MIDDLE + 0.1, 0.4, 2.6)
                if k.lod == 0:                                      # bars of the great window
                    for x in (-1.1, 0, 1.1):
                        k.box(0.13, 0.12, 4.4, w / 2 + x, 0.44, 11.4)
                    for z in (13.2, 15.8):
                        k.box(4.3, 0.14, 0.16, w / 2, 0.42, z, bottom=True)
            for x in (1.75, w - 1.75):
                paired_columns(k, x, MIDDLE, 17.0, 1.3, 1.0, 0.42)
        else:
            with k.use("window"):
                k.face([(w / 2 - 2, -0.05, 11.4), (w / 2 + 2, -0.05, 11.4), (w / 2 + 2, -0.05, 17.6), (w / 2 - 2, -0.05, 17.6)])
            with k.use("cap"):
                for x in (1.75, w - 1.75):
                    k.box(2.2, 1.2, EAVES + 0.6 - MIDDLE, x, -0.6, MIDDLE)
    for s in (-1, 1):                                               # curved cornice pieces with reclining figures
        with k.at(s * (w / 2 - 1.75), -0.8, 0):
            with k.use("cap"):
                k.box(3.0, 2.0, 0.7, 0, 0, EAVES + 0.4, bottom=True)
            figure_group(k, 0, -0.2, EAVES + 1.1, 2.4, n=2)
    ring = [(-w / 2, 0.3), (w / 2, 0.3), (9.4, 5.2), (9.4, 8.5), (-9.4, 8.5), (-9.4, 5.2)]
    top = 23.4
    with k.use("yellow"):
        k.prism(ring, EAVES + 0.4, top, top=False)
    if k.lod < 2:
        with k.use("cap"):
            k.cornice(ring, 0.5, 0.7, z=top - 0.3, closed=True)
            k.sweep([(0, 0), (0.25, 0.1), (0.25, 0.4), (0, 0.5)], ring, True, EAVES + 0.5)
        for a, b in ((ring[1], ring[2]), (ring[5], ring[0])):
            with k.along(a, b) as L:
                o = (shapely.affinity.scale(round_(L / 2, 21.0, 0.75, n=14)[0], 1.25, 1.0), "window")
                flat_windows(k, [o], "window"); g8.dressed(k, o, "cap", 0.22, 0.14, sill_d=0)
                if k.lod == 0:
                    with k.use("statue"):
                        for x in (L / 2 - 1.9, L / 2 + 1.9):
                            k.statue(1.7, "robe", x, -0.2, 20.0, tris=150)
        with k.at(0, -0.4, 0), k.use("cap"):                         # big broken gable over the window
            arcp = [(3.4 * math.cos(t), 21.6 + 2.6 * math.sin(t)) for t in np.linspace(0, math.pi, 11)]
            body = Polygon([(-3.4, 18.6), (3.4, 18.6), *arcp])
            g4.slab(k, body, 0, 0.9)
            k.sweep([(0, 0), (0.5, 0.1), (0.5, 0.45), (0, 0.55)], [(3.6, 0.0), (-3.6, 0.0)][::-1], z=18.3)
            for i in range(10):
                (x0, z0), (x1, z1) = arcp[i], arcp[i + 1]
                f = 1.1
                k.face([(x0 * f, -0.45, 21.6 + (z0 - 21.6) * 1.14), (x1 * f, -0.45, 21.6 + (z1 - 21.6) * 1.14), (x1, -0.45, z1), (x0, -0.45, z0)])
                k.face([(x0 * f, -0.45, 21.6 + (z0 - 21.6) * 1.14), (x0 * f, 0.9, 21.6 + (z0 - 21.6) * 1.14), (x1 * f, 0.9, 21.6 + (z1 - 21.6) * 1.14), (x1 * f, -0.45, 21.6 + (z1 - 21.6) * 1.14)])
                k.face([(x0, -0.45, z0), (x1, -0.45, z1), (x1, 0, z1), (x0, 0, z0)])
        with k.use("statue"):
            if k.lod == 0:                                          # arms of the country with two angels
                with k.at(0, -0.45, 0):
                    g8.relief(k, shapely.affinity.scale(round_(0, 21.6, 1.0, n=14)[0], 0.85, 1.1), 0.25)
                    k.statue(2.0, "wings", -1.6, -0.2, 19.6, tris=220); k.statue(2.0, "wings", 1.6, -0.2, 19.6, tris=220)
    c = (0, 4.6)
    sq = lambda s, d=0.0: [(-w / 2 * s, c[1] - 4.3 * s), (w / 2 * s, c[1] - 4.3 * s), (9.3 * s, c[1] + 0.6 * s), (9.3 * s, c[1] + 4.0 * s), (-9.3 * s, c[1] + 4.0 * s), (-9.3 * s, c[1] + 0.6 * s)]
    prof = [(1.03, top + 0.3), (0.86, 24.8), (0.72, 26.2), (0.62, 28.0), (0.60, 28.4), (0.52, 28.5), (0.34, 30.0), (0.22, 32.0), (0.19, 33.2)] if k.lod < 2 else [(1.0, top), (0.68, 26.8), (0.55, 28.5), (0.19, 33.2)]
    with k.use("lead"):
        for (s0, z0), (s1, z1) in zip(prof[:-1], prof[1:]):
            g8.skirt(k, sq(s0), z0, sq(s1), z1)
        k.flat(sq(prof[-1][0]), prof[-1][1])
    if k.lod < 2:
        with k.use("leadplain"):
            k.sweep([(0, 0), (0.25, 0.1), (0.25, 0.4), (0, 0.5)], sq(0.6), True, 28.0)
        for x, y in sq(0.98):
            with k.use("cap"):
                k.box(1.2, 1.2, 1.6, x, y, top + 0.2)
            with k.use("statue"):
                g8.urn(k, 1.9, x, y, top + 1.8)
        for x, y in sq(0.56):
            with k.use("statue"):
                g8.urn(k, 1.8, x, y, 28.4)
    with k.at(*c, 0):                                                # crown of garlands and children
        with k.use("statue"):
            if k.lod < 2:
                k.lathe([(0, 33.1), (1.7, 33.1), (1.3, 33.5), (1.15, 34.6), (0.9, 35.4), (1.15, 35.7), (0.6, 36.4), (0.3, 37.0), (0.35, 37.4), (0, 37.9)], 8, crease=40)
                for i in range(4):
                    a = math.radians(45 + 90 * i)
                    k.statue(1.7, "raised", 1.45 * math.cos(a), 1.45 * math.sin(a), 33.2, yaw=math.degrees(a) + 90, tris=200)
            else:
                k.lathe([(1.5, 33.1), (1.0, 35.6), (0, 37.9)], 6)


def german_tower(k):
    """Back of the Baroque wing: two round towers with patterned cones, a gabled block, the square dome with its lantern; frame: x along the back, front towards -y."""
    for s in (-1, 1):
        with k.at(s * 5.9, 1.4, 0):
            with k.use("stone"):
                drum(k, 2.6, FOOT, 9.6, 14, {i: [lambda L: rect(L / 2, 5.0, 0.7, 1.9)] for i in (8, 10, 12)}, depth=0.3)
            with k.use("yellow"):
                drum(k, 2.35, 9.6, 23.4, 14, {i: [lambda L: arched(L / 2, 12.6, 0.62, 2.6, n=5), lambda L: arched(L / 2, 20.4, 0.55, 1.5, n=5)] for i in range(6, 14, 2)}, depth=0.25)
            with k.use("cap"):
                for z in (9.4, 18.2, 19.6, 23.1):
                    k.lathe([(2.35, z), (2.75, z + 0.2), (2.75, z + 0.45), (2.35, z + 0.6)], 14)
            spire(k, ngon(14, 2.5), 23.5, 7.4, 0.35, flare=0, mat="tile_diamond")
            with k.use("leadplain"):
                g8.spike(k, 2.4, z=30.7)
    with k.use("yellow"):
        k.prism([(-8.1, 1.6), (8.1, 1.6), (8.1, 4.6), (-8.1, 4.6)], FOOT, 21.0)
    with k.at(-4.6, 0.3, 0):
        L = 9.2
        with k.use("stone"):
            wall(k, L, 9.6 - FOOT, [arched(x, 5.0, 1.8, 2.7, n=6) for x in (2.5, 6.7)] if k.lod < 2 else [], 0.4, 0, FOOT, glass="window")
        with k.use("yellow"):
            ops = [arched(x, 11.6, 2.4, 4.6, n=8) for x in (2.6, 6.6)] + [rect(x, 19.6, 0.7, 1.0) for x in (1.8, 4.6, 7.4)]
            wall(k, L, 22.0 - 9.6, ops if k.lod < 2 else [], 0.35, 0, 9.6, glass="window")
        if k.lod == 0:
            for o in ops:
                g8.dressed(k, o, "cap", 0.22, 0.1)
        with k.use("cap"):
            g4.string(k, L, 9.4, 0.3, 0.5); g4.string(k, L, 18.2, 0.3, 0.45); g4.string(k, L, 21.8, 0.4, 0.5)
    a = 5.0
    c = 8.0
    sq = [(-a, c - a), (a, c - a), (a, c + a), (-a, c + a)]
    with k.use("leadplain"):
        k.face([(-5.6, 0.3, 22.2), (5.6, 0.3, 22.2), (5.6, c, 23.6), (-5.6, c, 23.6)])
        k.face([(8.2, 4.0, 18.6), (8.2, 13.0, 18.6), (-8.2, 13.0, 18.6), (-8.2, 4.0, 18.6)])
    with k.use("yellow"):
        k.prism(sq, 18.0, 28.0, top=False); k.prism([(-7.9, 2.0), (7.9, 2.0), (7.9, 13.0), (-7.9, 13.0)], 16.0, 21.0)
    if k.lod < 2:
        for L in k.sides(sq):
            o = arched(L / 2, 24.6, 1.2, 2.0, n=6)
            flat_windows(k, [o]); g8.dressed(k, o, "statue", 0.35, 0.12)
        with k.use("cap"):
            k.cornice(sq, 0.55, 0.8, z=27.5, closed=True); k.sweep([(0, 0), (0.2, 0.1), (0.2, 0.35), (0, 0.45)], sq, True, 23.6)
    prof = [(1.1, 28.1), (1.02, 28.9), (0.98, 29.2), (0.86, 30.4), (0.68, 31.7), (0.45, 32.7), (0.22, 33.3)] if k.lod < 2 else [(1.08, 28.0), (0.85, 30.6), (0.22, 33.3)]
    at = lambda s: [(x * s, c + (y - c) * s) for x, y in sq]
    with k.use("lead"):
        for (s0, z0), (s1, z1) in zip(prof[:-1], prof[1:]):
            g8.skirt(k, at(s0), z0, at(s1), z1)
    if k.lod < 2:
        for i in range(4):
            with k.at(0, c, 0, yaw=90 * i), k.at(0, -a * 0.98, 0):
                with k.use("leadplain"):
                    k.box(1.7, 1.6, 2.3, 0, 0.8, 28.9)
                    k.pyramid([(-1.0, -0.1), (1.0, -0.1), (1.0, 1.8), (-1.0, 1.8)], 0.8, 31.2)
                flat_windows(k, [arched(0, 29.2, 0.9, 1.8, n=5)], "dark")
    with k.at(0, c, 0):
        with k.use("lead"):
            if k.lod < 2:
                k.lathe([(1.5, 33.1), (1.25, 33.8), (1.25, 34.3), (1.45, 34.5)], 8, crease=30)
                for q in k.ring(8, 1.2, 22.5):
                    k.box(0.26, 0.26, 1.9, 0, 0, 34.4)
                k.lathe([(1.2, 36.1), (1.75, 36.5), (1.9, 37.1), (1.6, 37.6), (0.95, 38.1), (0.85, 38.4)], 8, crease=30)
                for q in k.ring(6, 0.66, 0):
                    k.box(0.16, 0.16, 1.2, 0, 0, 38.3)
                k.lathe([(0.7, 39.4), (1.05, 39.8), (0.85, 40.3), (0.4, 40.9), (0.35, 41.3), (0.5, 41.8), (0.25, 42.3), (0.1, 44.2), (0, 46.0)], 8, crease=30)
            else:
                k.lathe([(1.3, 33.1), (1.3, 36.2), (1.8, 37.0), (0.8, 38.3), (0.95, 39.8), (0.2, 42.0), (0, 46.0)], 6, crease=30)
        with k.use("dark"):
            k.lathe([(0.8, 34.4), (0.8, 36.2)], 8)
            if k.lod < 2:
                k.lathe([(0.4, 38.3), (0.4, 39.5)], 6)


def catherine_tower(k):
    """Copy of Catherine's gate in Brasso: square tower, steep brown roof, four corner turrets. Frame: x, y from the middle of its plan."""
    a = 5.4
    sq = [(-a, -a), (a, -a), (a, a), (-a, a)]
    for L in k.sides(sq):
        with k.use("rustic"):
            k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, 7.5), (0, 0, 7.5)])
        ops = [rect(L * q, z, 0.9, 1.7) for q in (0.3, 0.7) for z in (10.5, 15.0)] + [rect(L * q, 24.4, 0.6, 1.0) for q in (0.25, 0.5, 0.75)]
        with k.use("cream"):
            wall(k, L, 26.4 - 7.5, ops if k.lod < 2 else [], 0.3, 0, 7.5)
        with k.use("trim"):
            g4.string(k, L, 7.3, 0.25, 0.4); g4.string(k, L, 23.4, 0.25, 0.35)
            quoins(k, 0, 7.7, 26.2, 1, (0.9, 0.5), 0.8); quoins(k, L, 7.7, 26.2, -1, (0.9, 0.5), 0.8)
        g4.frieze(k, L, 25.4, 0.9, 0.8, 0.2, mat="trim")
        if k.lod == 0:
            for o in ops[:4]:
                g8.dressed(k, o, "trim", 0.2, 0.07)
    spire(k, sq, 26.4, 16.6, 0.5, flare=0.16, foot=0.32, mat="tile")
    with k.use("iron"):
        g8.spike(k, 2.6, z=42.8)
    for x, y in sq:
        with k.at(x * 0.94, y * 0.94, 0):
            with k.use("cream"):
                k.prism(ngon(8, 1.05), 24.6, 28.9, top=False, bottom=True)
                if k.lod < 2:
                    for L in k.sides(ngon(8, 1.05)):
                        flat_windows(k, [rect(L / 2, 27.4, 0.4, 0.9)], "dark")
            spire(k, ngon(8, 1.05), 28.9, 4.6, 0.22, flare=0, mat="tile")
            with k.use("iron"):
                g8.spike(k, 1.4, z=33.3)


def french_corner(k):
    """Corner block towards the lake with its steep dark roof and the tall yellow chimney. Frame: B."""
    ring = [(25.1, 37.0), (38.4, 37.0), (38.3, 50.8), (25.1, 50.8)]
    for i, L in enumerate(k.sides(ring)):
        if i == 0:
            continue
        with k.use("yellowband"):
            wall(k, L, 9.8 - FOOT, [arched(L * q, 5.2, 1.5, 2.6, n=6) for q in (0.27, 0.73)] if k.lod < 2 else [], 0.3, 0, FOOT, glass="window")
        ops = [rect(L * q, z, 1.4, h) for q in (0.27, 0.73) for z, h in ((11.4, 3.0), (16.2, 1.6))]
        with k.use("yellow"):
            wall(k, L, 20.2 - 9.8, ops if k.lod < 2 else [], 0.3, 0, 9.8, glass="window")
        with k.use("cap"):
            g4.string(k, L, 9.6, 0.3, 0.5); g4.string(k, L, 15.2, 0.2, 0.35)
            if k.lod < 2:
                for x in (0.45, L * 0.5, L - 0.45):
                    g8.block(k, x - 0.45, x + 0.45, 10.1, 19.6, 0.16)
        if k.lod == 0:
            for j, o in enumerate(ops):
                g8.dressed(k, o, "cap", 0.2, 0.09, "triangle" if j % 2 == 0 else None, top_d=0.25, top_h=0.16)
            with k.use("brick"):
                g8.block(k, L * 0.5 - 0.9, L * 0.5 - 0.5, 10.6, 14.8, 0.02); g8.block(k, L * 0.5 + 0.5, L * 0.5 + 0.9, 10.6, 14.8, 0.02)
    with k.use("cap"):
        k.cornice(ring, 0.6, 0.8, z=19.8, closed=True)
    hipped(k, [ring[1], ring[2], ring[3], ring[0]], 20.5, 8.8, 5.2, 0.3, "lead")
    with k.at(36.6, 48.4, 0):
        with k.use("yellow"):
            k.box(2.6, 2.0, 11.0, z=19.5); k.box(3.0, 2.4, 0.4, z=24.2, bottom=True); k.box(3.1, 2.5, 0.5, z=29.6, bottom=True)
            if k.lod < 2:
                for x in (-1.0, 1.0):
                    for y in (-0.7, 0.7):
                        k.box(0.5, 0.5, 9.8, x * 1.1, y * 1.15, 19.8)
                for x in (-0.8, 0, 0.8):
                    k.box(0.45, 1.6, 0.7, x, 0, 30.1)


def baroque(k):
    """Museum of Hungarian Agriculture. Frame B: origin in the middle of the court front, which looks towards -y; the back lies at y = 48."""
    front = [(5.6, 0.0), (10.2, 4.3), (15.6, 4.5), (20.9, 2.9), (26.4, 0.9)]
    with k.at(*WING_AT, 0, yaw=WING_YAW):
        centre_pavilion(k)
        for s in (1, -1):
            path = front if s > 0 else [(-x, y) for x, y in front[::-1]]
            for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
                near = i == 0 if s > 0 else i == len(path) - 2
                with k.along(a, b) as L:
                    yellow_bay(k, L, door=near, w=2.5)
            yellow_top(k, path, statues=path[1:] if s > 0 else path[:-1])
            with k.at(32.4 * s, 0.3, 0):
                round_pavilion(k)
        # flat roof behind the court front
        deck = ccw([(-26.4, 0.9), (-20.9, 2.9), (-15.6, 4.5), (-10.2, 4.3), (10.2, 4.3), (15.6, 4.5), (20.9, 2.9), (26.4, 0.9), (38.4, 1.0), (38.4, 17.6), (-37.9, 17.6), (-37.9, 1.0)])
        with k.use("leadplain"):
            k.flat(deck, EAVES + 0.62)
        # two courtyards
        for x0, y0, x1, y1 in (q.bounds for q in YARDS):
            hole = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]          # clockwise: the walls look inwards
            for a, b in zip(hole, hole[1:] + hole[:1]):
                with k.along(a, b) as L:
                    with k.use("yellow"):
                        k.face([(0, 0, 2.0), (L, 0, 2.0), (L, 0, EAVES + 0.2), (0, 0, EAVES + 0.2)])
                    flat_windows(k, [arched(x, z, 1.6, h, n=5) for x in g4.spread(L, max(3, round(L / 4.4)), 0.6) for z, h in ((5.4, 2.6), (11.4, 4.0))], "window")
                    with k.use("cap"):
                        g4.string(k, L, 10.0, 0.2, 0.4)
            with k.use("court"):
                k.flat(ccw(hole), COURT + 0.4)
        # side towards the lake, side towards the park, back
        def side(p, q, n, gable=False, roof=True):
            with k.along(p, q) as L:
                xs = g4.spread(L, n, 0.8)
                lo = [arched(x, 5.0, 1.5, 2.6, n=4) for x in xs]
                up = [arched(x, 11.4, 1.75, 4.2, n=5) for x in xs]
                with k.use("yellowband"):
                    wall(k, L, 9.8 - FOOT, lo if k.lod < 2 else [], 0.3, 0, FOOT, glass="window")
                with k.use("yellow"):
                    wall(k, L, EAVES - 9.8, up if k.lod < 2 else [], 0.3, 0, 9.8, glass="window")
                if k.lod == 2:
                    with k.use("window"):
                        for x in xs[::2]:
                            k.face([(x - 1.5, -0.05, 11.4), (x + 1.5, -0.05, 11.4), (x + 1.5, -0.05, 15), (x - 1.5, -0.05, 15)])
                with k.use("cap"):
                    g4.string(k, L, 9.6, 0.3, 0.5)
                    k.cornice([(0, 0), (L, 0)], 0.7, 0.9, z=EAVES - 0.4)
                    if k.lod == 0:
                        g8.modillions(k, [(0, 0), (L, 0)], 0.9, 0.24, 0.45, 0.26, EAVES - 0.38)
                if k.lod == 0:
                    for o in up:
                        g8.dressed(k, o, "cap", 0.22, 0.1, "segment", top_d=0.32, top_h=0.2)
                    for o in lo:
                        g8.frame(k, o, 0.2, 0.08, "cap")
                if gable and k.lod < 2:                             # attic with balustrade and a curved gable
                    with k.use("cap"):
                        k.box(11.0, 0.7, 1.5, L / 2, 0.3, EAVES + 0.5)
                        curve = [(-5.2, 20.0), (5.2, 20.0), (4.4, 20.9), (2.9, 21.3), (2.3, 22.4), (0.9, 23.0), (-0.9, 23.0), (-2.3, 22.4), (-2.9, 21.3), (-4.4, 20.9)]
                        with k.at(L / 2, 0, 0):
                            g4.slab(k, Polygon(curve), 0.0, 0.6)
                            g8.relief(k, round_(0, 21.6, 0.8, n=12)[0], 0.12)
                            g8.urn(k, 1.4, 0, 0.3, 23.0); g8.urn(k, 1.2, 5.0, 0.3, 20.0); g8.urn(k, 1.2, -5.0, 0.3, 20.0)
                        g8.balusters(k, [(L / 2 - 14, 0.2), (L / 2 - 5.6, 0.2)], 1.0, EAVES + 0.5, 0.45, 4, grade="far", n=4)
                        g8.balusters(k, [(L / 2 + 5.6, 0.2), (L / 2 + 14, 0.2)], 1.0, EAVES + 0.5, 0.45, 4, grade="far", n=4)
        side((38.5, 1.0), (38.4, 37.2), 11, gable=True)
        side((-37.9, 36.6), (-37.7, 0.2), 9)
        side((25.1, 48.3), (8.0, 48.3), 4)
        side((-8.0, 48.3), (-27.6, 48.3), 5)
        with k.at(0, 48.3, 0, yaw=180), k.at(0, -4.0, 0):
            german_tower(k)
        with k.at(-33.1, 42.4, 0):
            catherine_tower(k)
        french_corner(k)
        z = EAVES + 0.4
        hipped(k, [(38.5, 7.0), (38.5, 38.0), (24.9, 38.0), (24.9, 7.0)], z, 5.8, 5.5, 0.5, "tile", ridge="ridge")
        hipped(k, [(-26.5, 7.0), (-26.5, 37.0), (-37.9, 37.0), (-37.9, 7.0)], z, 5.0, 5.0, 0.5, "leadplain")
        hipped(k, [(-28.5, 36.4), (26.0, 36.4), (26.0, 48.3), (-28.5, 48.3)], z, 7.2, 0.8, 0.5, "tile_diamond" if k.lod == 0 else "tile", soffit=False, ridge="ridge")
        hipped(k, [(8.5, 8.0), (8.5, 38.0), (-11.2, 38.0), (-11.2, 8.0)], z, 4.0, 3.0, 0.4, "leadplain", soffit=False)
        if k.lod < 2:                                               # terracotta gablets over the back
            with k.at(0, 48.3, 0, yaw=180):
                for x0, x1 in ((-24.5, -9.0), (9.0, 27.0)):
                    n = round((x1 - x0) / 2.6)
                    for i in range(n + 1):
                        with k.at(x0 + (x1 - x0) * i / n, 0, EAVES + 0.4), k.use("redpaint"):
                            g4.pinnacle(k, 0.55, 2.6, crockets=0)


def anonymus(k, x, y, z, yaw):
    """The hooded chronicler on his marble seat (Miklos Ligeti, 1903)."""
    with k.at(x, y, z, yaw=yaw):
        with k.use("marble"):
            k.box(4.6, 3.4, 0.9, z=-0.5); k.box(3.4, 2.4, 0.35, z=0.4)
            k.box(3.4, 0.55, 1.35, 0, 1.0, 0.75)
            k.box(1.7, 0.9, 0.6, 0, 0.5, 0.75); k.box(0.5, 1.2, 0.95, -1.2, 0.3, 0.75); k.box(0.5, 1.2, 0.95, 1.2, 0.3, 0.75)
        with k.use("bronze"):
            if k.lod < 2:
                k.blobs([(0, 0.2, 2.15, 0.52, 0.42, 0.62), (0, -0.02, 2.95, 0.27, 0.3, 0.36), ("cap", -0.42, 0.1, 2.5, -0.85, -0.2, 1.95, 0.22, 0.17), ("cap", 0.42, 0.1, 2.5, 0.85, -0.25, 1.95, 0.22, 0.17),
                         ("cap", -0.85, -0.2, 1.95, -0.75, -0.6, 1.8, 0.16, 0.1), ("cap", 0.85, -0.25, 1.95, 0.7, -0.6, 1.85, 0.16, 0.1), ("cap", -0.25, 0.1, 1.7, -0.32, -0.62, 1.62, 0.3, 0.26), ("cap", 0.25, 0.1, 1.7, 0.32, -0.62, 1.62, 0.3, 0.26),
                         ("cap", -0.32, -0.66, 1.6, -0.36, -0.75, 0.85, 0.27, 0.36), ("cap", 0.32, -0.66, 1.6, 0.36, -0.75, 0.85, 0.27, 0.36), (0, -0.5, 1.2, 0.5, 0.3, 0.5), ("cap", 0, 0.12, 3.0, 0, 0.3, 2.5, 0.22, 0.3)], 0.07, tris=1300 if k.lod == 0 else 160)
            else:
                k.box(1.4, 1.2, 2.2, 0, 0, 1.1)
        with k.use("dark"):
            if k.lod == 0:
                k.sphere(0.15, 0, -0.2, 2.92, 8)


def lion_bridge(k):
    """Stone parapets of the bridge before the gate with four sitting lions on their ends; the roadway belongs to the city (axis and width after its deck, 27.5 x 4.3 m)."""
    a, b = (-105.0, -24.8), (-77.6, -14.4)
    lo, hi = -2.6, 3.75
    with k.along(a, b) as L:
        for side, y in ((0, -2.75), (1, 2.25)):
            with k.at(0, y, 0):
                spans = [arched(L * (i + 0.5) / 3, lo, L / 3 - 1.8, 3.9, "open", 8)[0] for i in range(3)]
                wall_ = shapely.box(0, lo, L, 2.2)
                with k.use("rustic"):
                    g4.slab(k, wall_.difference(shapely.union_all(spans)) if k.lod < 2 else wall_, 0, 0.5)
                with k.use("stone"):
                    k.box(L, 0.5, hi - 2.2, L / 2, 0.25, 2.2)
                with k.use("trim"):
                    k.box(L + 0.1, 0.66, 0.16, L / 2, 0.25, hi, bottom=True)
                    if k.lod < 2:
                        k.box(L, 0.62, 0.22, L / 2, 0.25, 2.1, bottom=True)
                    for x in (0.0, L):
                        k.box(1.3, 1.3, hi + 0.75 - lo, x, 0.25, lo); k.box(1.5, 1.5, 0.18, x, 0.25, hi + 0.75, bottom=True)
                if k.lod < 2:
                    with k.use("statue"):
                        for x, yaw in ((0.0, -90), (L, 90)):
                            k.lion(1.5, x, 0.25, hi + 0.93, yaw, tris=420 if k.lod == 0 else 100)




def build(k):
    materials(k)
    nyebojsza(k)
    lake_hall(k)
    chapel(k)
    wing(k)
    great_hall(k)
    blunt_tower(k)
    gate_tower(k)
    gate_wall(k)
    knights_house(k)
    cloister(k)
    jak(k)
    apostles_tower(k)
    renaissance_house(k)
    yard(k)
    baroque(k)
    lion_bridge(k)
    anonymus(k, 30.3, 56.0, k_ground(30.3, 56.0), 47.6)
    # light at night: warm floodlight on the towers and the lake front
    for x, y, z, power, aim in LIGHTS:
        k.flood(x, y, z, power, aim)


LIGHTS = [(-50, -66, 2.0, 420, None), (-33, -66, 2.0, 380, None), (-18, -62, 2.0, 300, None), (-84, -34, 3.5, 330, None), (-90, -14, 3.6, 300, None), (-38, -4, 3.8, 260, None), (-26, 12, 3.8, 260, None),
          (18, 40, 5.0, 380, None), (2, 22, 4.6, 260, None), (26, -44, 5.0, 330, None), (8, -26, 14.5, 200, None), (72, -14, 6.0, 300, None)]


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        _kit.REFINE[0] = (16.0, 50.0, 0.4, 1)                              # the parts are small already: splitting more finely adds a tenth to the triangles and shows no difference
        export("vajdahunyad", shared_hidden.seen_only(lit_windows(build), 8), ground=GROUND, replaces=place("vajdahunyad")["replaces"] + ["w1344462350"],
               cut=[shapely.affinity.translate(shapely.affinity.rotate(q, WING_YAW, origin=(0, 0)), *WING_AT) for q in YARDS])
