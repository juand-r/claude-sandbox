"""Parliament (Orszaghaz) on the Danube bank, Imre Steindl, 1885-1904.

    python landmarks/parliament.py                 writes web/data/landmarks/parliament.bin and .json
    python landmarks/parliament.py preview x.png [level]

Frame: -y = Kossuth ter (compass 96.4 degrees), +y = Danube, +x = north; z = 0 is Kossuth ter and the river terrace (106.1 m above the sea; laser points of the square
read 105.6 to 106.5 m). The building is symmetrical, so the half x > 0 is drawn and mirrored. Vertical zones from the ground:
0 - 2.1 plinth, 4.6 - 8.3 ground floor, 10.3 - 12.3 low storey, 13.6 - 14.6 balustrade, 14.7 - 18.8 main floor, 21.3 cornice.

Sources. Published: length 268 m, width 123 m, height 96 m, 365 pinnacles and towers, 242 statues. Outline and courtyards: OpenStreetMap r3199085.
All heights and axes were measured in photographs with a solved camera (river front from the Buda side, main front, south front from a roof); they agree with
each other within 0.7 m. The gilded tip measures 95.7 m.
Guessed: the walls of the courtyards, the vestibule, the roofs that no photograph shows, the depth of the river terrace (from the map).
"""
import contextlib
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, box as B
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, round_  # noqa: E402
from kit.kit import preview  # noqa: E402
from shared_ground import Ground  # noqa: E402
import shared_lipotvaros  # noqa: E402
from shared_lipotvaros import (PAVEMENT, _crockets, balusters, buttress, colonnette, coping, corbels, cornice, cresting, finial, flagpole, gablet, gallery, gate_rim, half_pinnacle, ngon, ogive, panel, plate2,  # noqa: E402
                               poly_face, quads, quatre_parapet, quatrefoil, relief_balustrade, rim, shield, slab_yz, spire, stamp, street_lamp, write)

E, N, FRONT, GROUND = 431.10, 1019.76, 96.4, 106.1

# ---- plan (half x > 0) -------------------------------------------------------------------------------------------------------------------
Y_RIVER, Y_CITY = 44.85, -0.65                                       # faces of the long wings
Y_WALK = 40.8                                                        # back wall of the arcade on the river
RIVER = [26.2, 30.6, 35.9, 41.1, 46.4, 52.7, 57.95, 63.2, 68.45, 74.75, 80.35, 85.95, 91.55, 97.1, 102.7]        # axes between the bays
RIVER_GABLE = (4, 9)
CITY = [36.0, 41.1, 46.6, 52.8, 58.1, 63.3, 68.7, 75.1, 80.6, 86.1, 91.6, 97.1, 102.6]
CITY_GABLE = (2, 6)
X0, X1, YP0, YP1 = 102.6, 126.6, -10.4, 54.5                         # end pavilion
RIS_Y0, RIS_Y1, RIS_X = 14.43, 29.35, 132.7                          # risalit in the middle of the end pavilion
FP_X, FP_Y0, FP_Y1 = 38.66, -53.8, -38.35                            # front pavilion
FW_X = 32.2                                                          # front wing
MR_X, MR_Y = 14.35, -59.25                                           # main risalit
MID_X, MID_Y = 17.4, 59.2                                            # middle block on the river
TOWER = (21.75, 54.9)
DOME_Y = 21.6
HALL = (60.5, 21.6)
COURTS = [B(81.1, 12.4, 114.1, 31.3), Polygon([(17.3, 27.6), (41.6, 27.6), (41.6, 36.4), (14.9, 36.4), (14.9, 31.8)]), Polygon([(14.9, 6.8), (41.6, 6.8), (41.6, 15.6), (17.3, 15.6), (14.9, 11.3)]),
          B(8.5, -38.7, 20, -5.65)]
OUTLINE = Polygon([(0, -59.25), (14.35, -59.25), (14.35, -53.8), (38.66, -53.8), (38.66, -38.35), (32.2, -38.35), (32.2, -5.06), (36, -5.06), (36, -0.65), (102.6, -0.65), (102.6, -10.4), (126.6, -10.4), (126.6, 14.43),
                   (132.7, 14.43), (132.7, 29.35), (126.6, 29.35), (126.6, 54.5), (102.6, 54.5), (102.6, 44.85), (25, 44.85), (25, 59.2), (0, 59.2)])
HALL_FRONT = B(46.4, 33.5, 74.75, 50)                                # low roof between the halls and the river front
QUAY = -4.05                                                         # the road on the quay
TERRACE = Polygon([(0, 40), (102.6, 44), (133.2, 40), (133.2, 62.3), (92, 62.3), (92, 57), (30.6, 57), (30.6, 62.3), (0, 62.3)])
STAIR_X, STAIR_Y = (53.0, 68.2), (57.0, 68.4)

# ---- heights -----------------------------------------------------------------------------------------------------------------------------
WALK, CAP, ARCH = 2.9, 9.15, 11.75                                   # arcade: floor, capitals, apex
MAIN, SILL, CORNICE, TOP = 13.6, 14.7, 21.3, 21.9


def materials(k):
    m = k.material
    m("stone", "#d6cebf", 0.9, pattern="ashlar", size=(0.95, 0.42), color2="#aea491", vary=0.1, line=0.012)
    m("trim", "#ddd6c8", 0.88, vary=0.05)
    m("carved", "#cfc6b5", 0.92, vary=0.08)
    m("plinth", "#c9bca4", 0.93, pattern="rustic", size=(1.0, 0.5), color2="#978a74", vary=0.13, line=0.03)
    m("terrace", "#c2b397", 0.93, pattern="ashlar", size=(0.85, 0.38), color2="#8d7f67", vary=0.2, line=0.02)
    m("coping", "#bd9f90", 0.8, vary=0.06)
    m("floor", "#b0a89a", 0.9, pattern="paving", size=(0.8, 0.8), color2="#8f8879", vary=0.1, line=0.01)
    m("step", "#bdb3a1", 0.9, pattern="ashlar", size=(1.5, 0.6), color2="#9b917f", vary=0.12, line=0.01)
    m("roof", "#6b4a42", 0.7, pattern="scales", size=(0.32, 0.3), color2="#513a34", vary=0.13, line=0.02)
    m("domeroof", "#704640", 0.6, pattern="ashlar", size=(1.25, 0.9), color2="#603a35", vary=0.07, line=0.012)
    m("lead", "#434a45", 0.55, 0.3, pattern="seams", size=(0.7, 3.0), color2="#333935", vary=0.12, line=0.03)
    m("green", "#42564c", 0.7, 0.2, pattern="seams", size=(0.6, 2.0), color2="#33463d", vary=0.16, line=0.03)
    m("dark", "#363c39", 0.55, 0.4, vary=0.1)
    m("glass", "#28333b", 0.1, pattern="panes", size=(0.56, 1.05), color2="#6b3f22", line=0.075, kind="window", lit=0.45)
    m("bigglass", "#27313a", 0.12, pattern="panes", size=(0.36, 0.62), color2="#4b3527", line=0.035, kind="window", lit=0.9)
    m("shutter", "#6e4426", 0.75, pattern="planks", size=(3.0, 0.09), color2="#3a2111", vary=0.1, line=0.02)
    m("blind", "#98602f", 0.8, pattern="planks", size=(3.0, 0.07), color2="#74451f", vary=0.06, line=0.01)
    m("door", "#6b4027", 0.6, pattern="planks", size=(0.45, 1.3), color2="#3d2412", vary=0.08, line=0.03)
    m("shade", "#3b3833", 0.95, vary=0.05)
    m("inner", "#a89c88", 0.92, pattern="ashlar", size=(0.95, 0.42), color2="#8a7f6c", vary=0.1, line=0.012)
    m("iron", "#26292a", 0.5, 0.5)
    m("cresting", "#2f3a37", 0.6, 0.3, pattern="lattice", size=(0.24, 0.42), line=0.035)
    m("railing", "#2a2d2e", 0.5, 0.4, pattern="lattice", size=(0.13, 1.4), line=0.022)
    m("bronze", "#343c33", 0.45, 0.6, vary=0.1)
    m("gold", "#c9a14a", 0.35, 0.8)
    m("lamp", "#ffe2b0", 0.4, kind="light", lit=0.9)
    m("brick", "#a08657", 0.92, pattern="brick", size=(0.28, 0.08), color2="#7d6a48", vary=0.15, line=0.012)
    m("red", "#b8262f", 0.8)
    m("white", "#e9e7e0", 0.8)
    m("flaggreen", "#2f6b45", 0.8)
    m("sky", "#4b95cf", 0.8)
    m("yellow", "#d9b13c", 0.8)
    m("asphalt", "#5d5d5b", 0.95, pattern="paving", size=(0.5, 0.25), color2="#4b4b49", vary=0.1, line=0.01)


# ---- frames and small parts --------------------------------------------------------------------------------------------------------------

EVEN = 0.03                                                          # curves of tracery and hoods may be cut by this much (m); nobody comes nearer than 5 m
HIGH = 13.0                                                          # above this height a hood is only its front plate: its narrow outer edge looks up at the sky


def pinnacle(k, w=0.45, h=3.2, rows=3, shaft=0.4):
    """Pinnacle of the group with three rows of leaves instead of four where nothing else is asked for (there are 550 of them)."""
    shared_lipotvaros.pinnacle(k, w, h, rows, shaft)


def tracery(k, outer, lights, *args, **kw):
    """Tracery of the group with fewer corners in the curves."""
    even = lambda q: (q[0] if isinstance(q, tuple) else q).simplify(EVEN)
    return shared_lipotvaros.tracery(k, outer, [even(q) for q in lights], *args, **kw)


def hood(k, op, w=0.16, d=0.09, mat=None, foot=None):
    """Hood mould of the group; of a thin one high up only the plate is drawn."""
    p = (op[0] if isinstance(op, tuple) else op).simplify(EVEN)
    x0, z0, x1, z1 = p.bounds
    if k.lod or d >= 0.15 or z0 < HIGH:
        return shared_lipotvaros.hood(k, p, w, d, mat, foot)
    clip = B(x0 - 2 * w, z0 if foot is None else foot, x1 + 2 * w, z1 + 3 * w)
    with k.use(mat) if mat else contextlib.nullcontext():
        poly_face(k, p.buffer(w, join_style="mitre", mitre_limit=2).simplify(EVEN).intersection(clip).difference(p), -d)


@contextlib.contextmanager
def axis(k, p0, p1, z=0.0):
    """Frame in the middle of the wall from p0 to p1 (counter-clockwise round the building); gives the length."""
    with k.along(p0, p1, z) as L, k.at(L / 2):
        yield round(L, 2)


def fill(k, op, depth, mat, frame=None):
    """Closes an opening that was cut out of a wall: reveal and a surface behind it; at the coarser levels a surface in front of the wall."""
    p = op[0]
    if k.lod == 0:
        rim(k, p, 0, depth)
        with k.use(mat):
            poly_face(k, p, depth, uv0=p.bounds[:2], aux=k.rng.random())
    elif k.lod == 1 and p.area > 0.5:
        q = p.simplify(0.2)
        with k.use(mat):
            poly_face(k, q, -0.07, uv0=q.bounds[:2], aux=k.rng.random())


def facade(k, W, z0, z1, items=(), holes=()):
    """Wall centred on x with items (opening, depth, material); holes stay open (tracery fills them at level 0)."""
    panel(k, W, z1 - z0, [(p[0], "cut") for p, _, _ in items] + [(p[0], "cut") for p in holes], x=-W / 2, z=z0)
    for p, d, mat in items:
        fill(k, p, d, mat)


def courses(k, L, x=None, city=True, top=True):
    """Mouldings that run along a whole front."""
    P = [(-L / 2 if x is None else x, 0), (L / 2 if x is None else x + L, 0)]
    with k.use("trim"):
        if city:
            cornice(k, P, 0.16, 0.2, 2.1, kind="string"); cornice(k, P, 0.1, 0.16, 4.38, kind="string"); cornice(k, P, 0.1, 0.18, 10.0, kind="string")
        cornice(k, P, 0.2, 0.45, 13.12, kind="simple")
        if top:
            cornice(k, P, 0.36, 0.55, CORNICE + 0.05, kind="simple")


def pier(k, w=0.55, d=0.3, z0=0.0, top=TOP, tip=25.2, foot=True):
    """Strip between two bays, with a pinnacle above the parapet."""
    with k.use("trim"):
        k.box(w, d, top - z0, 0, -d / 2, z0)
        if k.lod == 0:
            if foot and z0 == 0:
                k.box(w + 0.24, d + 0.2, 2.2, 0, -d / 2 - 0.1, 0)
            for z in (4.38, 10.0, 13.35):
                if z > z0:
                    k.box(w + 0.14, d + 0.1, 0.17, 0, -d / 2 - 0.05, z)
        with k.at(0, 0.05, top):
            pinnacle(k, 0.44, tip - top)


def round_pier(k, r=0.42, h=CAP - WALK):
    """Round column of the arcade on the river, standing on z = 0."""
    with k.use("trim"):
        if k.lod == 0:
            k.box(2.5 * r, 2.5 * r, 0.22)
        k.lathe([(r * 1.32, 0), (r * 1.32, 0.42), (r, 0.7), (r * 0.97, h - 1.0), (r * 1.1, h - 0.92), (r * 1.42, h - 0.24)] if k.lod == 0 else [(r, 0), (r, h)], 11, crease=40)
        k.box(3 * r, 3 * r, 0.25, 0, 0, h - 0.24, bottom=True)


def figure(k, h=1.75, canopy=True, pose="robe"):
    """Statue on a bracket under a canopy, in front of a wall; the bracket's lower end is at z = 0."""
    if k.lod == 2:
        return
    if k.lod == 1:
        with k.use("carved"):
            return k.box(0.45, 0.4, h, 0, -0.3, 0.4)
    with k.use("carved"):
        k.lathe([(0.03, 0), (0.12, 0.15), (0.34, 0.4), (0.34, 0.48), (0, 0.48)], 6, 0, -0.27, 0, crease=20)
        k.statue(h, pose, 0, -0.3, 0.48, tris=130)
        if canopy:
            with k.at(0, -0.28, 0.6 + h):
                k.prism(ngon(6, 0.36), 0, 0.3, bottom=True, top=False); k.pyramid(ngon(6, 0.36), 1.2, 0.3)


def relief_pinnacle(k, w=0.34, h=3.0):
    """Pinnacle carved on a pier: half in the wall."""
    with k.use("carved"):
        half_pinnacle(k, w, h)


def crocketed_gable(k, w, h, motif="foil", d=0.45, crockets=7, base=0.0, tip=1.2):
    """Free-standing gable of a roof front, foot at z = 0, front at y = 0. motif: foil, lancets, arms, trefoil, two, five."""
    t = Polygon([(-w / 2, 0), (w / 2, 0), (w / 2, base), (0, h), (-w / 2, base)] if base else [(-w / 2, 0), (w / 2, 0), (0, h)])
    items = []
    if motif == "foil":
        items = [quatrefoil(0, base + (h - base) * 0.4, w * 0.13, n=4)]
    elif motif == "trefoil":
        items = [quatrefoil(0, base + (h - base) * 0.36, w * 0.17, 3, 4, math.pi / 2)]
    elif motif == "two":
        z = base + (h - base) * 0.06
        items = [ogive(s * w * 0.09, z, w * 0.12, h * 0.4, w * 0.1, n=3)[0] for s in (-1, 1)]
    elif motif == "five":                                            # stepped lancets
        items = [ogive(x * w * 0.158, 0.25, w * 0.088, h * f, w * 0.09, n=3)[0] for x, f in ((0, 0.66), (-1, 0.46), (1, 0.46), (-2, 0.2), (2, 0.2))]
    elif motif == "lancets":                                         # five small ones, above them a foil
        items = [ogive((i - 2) * w * 0.148, 0.25, w * 0.1, h * 0.27, w * 0.09, n=3)[0] for i in range(5)] + [quatrefoil(0, h * 0.5, w * 0.13, n=4)]
    if k.lod == 0:
        t2 = t.difference(shapely.union_all(items)) if items else t
        with k.use("stone"):
            poly_face(k, t2, 0)
        with k.use("trim"):
            for s in (-1, 1):
                coping(k, (s * w / 2, base), (0, h), 0.2, d + 0.2, d / 2 - 0.05, crockets, 0.2)
            with k.at(0, d / 2 - 0.05, h + 0.2):
                finial(k, 0.17, tip)
        with k.use("shade"):
            for q in items:
                poly_face(k, q, 0.02)
        with k.use("stone"):
            poly_face(k, t, d, flip=True)
            if base:
                for x in (-w / 2, w / 2):
                    q = [(x, 0, 0), (x, d, 0), (x, d, base), (x, 0, base)]
                    k.face(q if x > 0 else q[::-1])
    else:
        with k.use("stone"):
            poly_face(k, t, 0); poly_face(k, t, d, flip=True)
            c = [(-w / 2, base), (0, h), (w / 2, base)]
            for a, b in zip(c[:-1], c[1:]):
                k.face([(a[0], d, a[1]), (a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], d, b[1])])
        if k.lod == 1:
            with k.use("shade"):
                for q in items:
                    if q.area > 0.25:
                        poly_face(k, q.simplify(0.15), -0.05)


def tent(k, w=4.5, z0=22.0, z1=28.0, d=3.0):
    """Pyramid roof behind the parapet of a wing, with green hips and gutter."""
    a = w / 2
    c = [(-a, 0.35), (a, 0.35), (a, 0.35 + 2 * d), (-a, 0.35 + 2 * d)]
    if k.lod < 2:
        with k.use("lead"):
            for i in range(3 if k.lod else 4):
                p, q = c[i - 1], c[i]
                k.face([(*p, z0), (*q, z0), (*q, z0 + 0.5), (*p, z0 + 0.5)])
        z0 += 0.5
    with k.use("roof"):
        k.pyramid(c, z1 - z0, z0, apex=(0, 0.35 + d))
    if k.lod == 0:
        with k.use("green"), k.nocollide():
            for p in c[:2]:
                k.beam((p[0], p[1], z0), (0, 0.35 + d, z1), 0.22, 0.1, caps=False)
        with k.use("dark"), k.at(0, 0.35 + d, z1 - 0.1):
            finial(k, 0.13, 1.1)


def mansard(k, poly, z0, z1, d, mat="roof", deck="lead", gutter=0.35, crest=0.0):
    """Steep roof over a footprint with right angles (holes allowed): every edge leans in by d; level deck; cresting around it."""
    p = orient(poly)
    tops = []
    for ring in [p.exterior, *p.interiors]:
        c = np.asarray(ring.coords)[:-1]
        e = np.roll(c, -1, 0) - c
        e /= np.hypot(*e.T)[:, None]
        n = np.column_stack([-e[:, 1], e[:, 0]])                      # towards the inside of the shape
        m = np.roll(n, 1, 0)
        off = (n + m) / (1 + (n * m).sum(1))[:, None]
        t = c + off * d
        tops.append(t)
        j = np.roll(np.arange(len(c)), -1)
        z = lambda a, h: np.column_stack([a, np.full(len(a), h)])
        zb = z1 - (0.6 if gutter else 0)
        f = (zb - z0) / (z1 - z0)
        s = c + off * d * f
        with k.use(mat):
            quads(k, np.stack([z(c, z0), z(c[j], z0), z(s[j], zb), z(s, zb)], 1))
        if gutter:
            with k.use("green"):
                g = s - off * gutter if k.lod < 2 else s
                if k.lod < 2:
                    quads(k, np.stack([z(s, zb - 0.05), z(s[j], zb - 0.05), z(g[j], zb + 0.25), z(g, zb + 0.25)], 1))
                quads(k, np.stack([z(g, zb + 0.25 * (k.lod < 2)), z(g[j], zb + 0.25 * (k.lod < 2)), z(t[j], z1), z(t, z1)], 1))
        if crest:
            cresting(k, [tuple(q) for q in t], z1, crest, closed=True, posts=4.0)
    with k.use(deck):
        k.flat(Polygon(tops[0], tops[1:]), z1)


def chimney(k, x, y, z, w=2.4, d=0.9, h=1.9, pots=4):
    if k.lod == 2:
        return
    with k.at(x, y, z):
        with k.use("brick"):
            k.box(w, d, h + 2.4, 0, 0, -2.4)                          # reaches down through the slope of the roof
        with k.use("trim"):
            k.box(w + 0.2, d + 0.2, 0.22, 0, 0, h, bottom=True)
        if k.lod == 0:
            with k.use("dark"):
                for i in range(pots):
                    k.cylinder(0.14, 0.75, (i - (pots - 1) / 2) * w / pots, 0, h + 0.2, n=5, r1=0.11)


def lantern(k, drop=2.4):
    """Hanging lamp of the arcades; z = 0 is the ceiling."""
    with k.nocollide():
        if k.lod == 0:
            with k.use("iron"):
                k.box(0.03, 0.03, drop - 0.5, 0, 0, -drop + 0.5)
                k.lathe([(0.3, -drop + 0.32), (0.06, -drop + 0.55)], 6, crease=20); k.lathe([(0.02, -drop - 0.55), (0.17, -drop - 0.42)], 6, crease=20)
            with k.use("lamp"):
                k.lathe([(0.17, -drop - 0.42), (0.28, -drop + 0.32)], 6, crease=20)
    k.lamp(0, 0, -drop, 9)


# ---- bays of the long wings --------------------------------------------------------------------------------------------------------------

def ground_window(k, w=2.3, z=4.6, h=3.7, mat="glass"):
    """Two round-headed lights under one arch with a small roundel. -> opening for the wall; call with draw=True after the wall."""
    return arched(0, z, w, h, n=7)


def ground_tracery(k, w=2.3, z=4.6, h=3.7, mat="glass"):
    op, a = arched(0, z, w, h, n=7), w * 0.43
    tracery(k, op, [arched(s * w * 0.245, z + 0.02, a, h * 0.83, n=5) for s in (-1, 1)] + [round_(0, z + h - w * 0.2, w * 0.075, n=5)], 0, 0.24, 0.36, "trim", mat)
    hood(k, op, 0.2, 0.1, "trim", foot=z + h - w / 2 - 0.35)
    if k.lod == 0:
        with k.use("trim"):
            colonnette(k, 0, 0.2, z, h * 0.62, 0.085, 5)


def top_bay(k, W, holes=9):
    """Cornice brackets, pierced parapet."""
    with k.use("trim"):
        corbels(k, W - 0.6, CORNICE - 0.25, 0.3, 0.2, 0.2)
        with k.at(0, -0.05, TOP):
            quatre_parapet(k, W - 0.5, holes)


def main_pair(k):
    """Two windows of the main floor on the city side: the openings."""
    return [arched(s * 0.92, SILL, 1.18, 4.2, n=6) for s in (-1, 1)]


def city_bay(k, W, v=0):
    """Regular bay on Kossuth ter. v: 0 all glass, 1 shutters closed on the ground floor, 2 in the low storey, 3 blinds in the main floor."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.15, [(rect(s * 0.55, 0.85, 0.6, 0.75), 0.3, "shade") for s in (-1, 1)])
    main = main_pair(k)
    facade(k, W, 2.15, TOP, [(rect(s * 0.72, 10.3, 0.86, 2.0), 0.32, "shutter" if v == 2 else "glass") for s in (-1, 1)] + [(p, 0.45, "blind" if v == 3 else "glass") for p in main],
           [arched(0, 4.6, 2.3, 3.7, n=7)])
    ground_tracery(k, mat="shutter" if v == 1 else "glass")
    if k.lod == 0:
        with k.use("trim"):
            hood(k, rect(0, 10.3, 2.3, 2.0), 0.14, 0.07)
            for p in main:
                hood(k, p, 0.2, 0.12, foot=17.7)
            for x in (-1.72, 0, 1.72):
                colonnette(k, x, -0.02, SILL, 3.1, 0.1, 4)
    if W > 4:
        relief_balustrade(k, W - 0.9, MAIN)
        for x in (-1.5, 1.5):
            with k.use("carved"):
                shield(k, x, 20.3, 0.72)
    top_bay(k, W)


def city_gable(k, W, v=0):
    """Bay with a gable on Kossuth ter."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.15, [(rect(s * 0.55, 0.85, 0.6, 0.75), 0.3, "shade") for s in (-1, 1)])
    win = ogive(0, SILL, 1.75, 4.7, 1.2, n=6)
    facade(k, W, 2.15, 22.7, [(rect(0, 10.3, 1.0, 2.0), 0.32, "glass"), (win, 0.45, "glass")], [arched(0, 4.6, 2.3, 3.7, n=7)])
    ground_tracery(k, mat="shutter" if v == 1 else "glass")
    balcony_window(k, 3.0)
    gable_top(k, W)


def balcony_window(k, w=3.0, z=MAIN, hood_z=18.6, tip=21.0, out=1.0):
    """Small balcony on brackets, two shafts and a gabled hood over the window of the main floor."""
    if k.lod == 2:
        return
    with k.use("trim"):
        k.box(w, out, 0.28, 0, -out / 2, z - 0.28, bottom=True)
        if k.lod == 0:
            for s in (-1, 1):
                slab_yz(k, s * (w / 2 - 0.25), 0.28, [(0, z - 1.9), (0.22, z - 1.75), (0.3, z - 1.15), (0.62, z - 1.05), (0.75, z - 0.28), (0, z - 0.28)])
                with k.at(s * (w / 2 - 0.13), -out + 0.13, z, yaw=90):
                    stamp(k, balusters, round(out - 0.13, 2), 0.95, 0.34, 0.2, 0.0, True)
                colonnette(k, s * 1.17, -0.18, SILL, hood_z - SILL, 0.11, 5)
            with k.at(-w / 2 + 0.13, -out + 0.13, z):
                stamp(k, balusters, w - 0.26, 0.95, 0.34, 0.2, 0.0, True)
        else:
            k.box(w, out, 0.95, 0, -out / 2, z)
        t = Polygon([(-1.4, hood_z), (1.4, hood_z), (0, tip)])
        inner = ogive(0, SILL, 1.95, hood_z + 0.95 - SILL, 1.3, n=5)[0]
        t = t.difference(inner)
        plate2(k, t, -0.4, 0)
        if k.lod == 0:
            for s in (-1, 1):
                coping(k, (s * 1.4, hood_z), (0, tip), 0.13, 0.6, -0.25, 4, 0.14)
            with k.at(0, -0.25, tip + 0.1):
                finial(k, 0.13, 0.6)


def gable_top(k, W):
    """Stepped lancet gable of the wings with its short saddle roof."""
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.3, 0.4, 22.35, kind="simple")
        corbels(k, W - 1.2, 21.2, 0.35, 0.2, 0.18)
    with k.at(0, 0, 22.7):
        crocketed_gable(k, 4.9, 6.2, "five", 0.45, 8, base=1.1, tip=0.9)
    with k.use("roof"):
        for s in (-1, 1):
            q = [(s * 2.5, 0.45, 23.4), (s * 2.5, 6.5, 23.4), (0, 6.5, 28.6), (0, 0.45, 28.6)]
            k.face(q if s > 0 else q[::-1])
    with k.use("stone"):
        for s in (-1, 1):
            q = [(s * 2.45, 0.45, 21.9), (s * 2.45, 6.5, 21.9), (s * 2.45, 6.5, 23.45), (s * 2.45, 0.45, 23.45)]
            k.face(q if s > 0 else q[::-1])


def triple(k):
    return [arched(x, SILL, 1.06, 4.15, n=6) for x in (-1.59, 0, 1.59)]


def arcade_wall(k, W, z1, main, gable=False, v=0):
    """The river side above the capitals: pointed arch, main floor."""
    w = W - 0.95 if not gable else 4.3
    arch = ogive(0, CAP, w, ARCH - CAP, ARCH - CAP, "open", n=7)
    panel(k, W, z1 - CAP, [arch] + [(p[0], "cut") for p in main], depth=0.9, x=-W / 2, z=CAP, back=0.9)
    for p in main:
        fill(k, p, 0.45, "blind" if v == 3 else "glass")
    with k.use("inner"):
        poly_face(k, B(-W / 2, CAP, W / 2, 12.7).difference(arch[0]), 0.9, flip=True)
    hood(k, arch, 0.34, 0.14, "trim", foot=CAP)
    with k.use("plinth"):
        k.wall(W, WALK, x=-W / 2)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.12, 0.25, WALK - 0.22, kind="string")


def river_bay(k, W, v=0, rail=True):
    """Regular bay of the river front: arcade, three lights in the main floor, parapet."""
    main = triple(k) if W > 5 else [arched(x, SILL, 1.06, 4.15, n=6) for x in (-0.8, 0.8)]
    arcade_wall(k, W, TOP, main, v=v)
    if k.lod == 0:
        with k.use("trim"):
            for p in main:
                hood(k, p, 0.17, 0.1, foot=17.9)
                x = p[0].centroid.x
                k.lathe([(0.14, 19.1), (0.08, 19.8), (0.17, 20.1), (0, 20.8)], 4, x, -0.08, 0, crease=20)
            for x in ((-2.38, -0.795, 0.795, 2.38) if W > 5 else (-1.6, 0, 1.6)):
                colonnette(k, x, -0.04, SILL, 3.3, 0.1, 5)
    relief_balustrade(k, W - 0.7, MAIN)
    top_bay(k, W)
    if rail:
        rails(k, W - 0.8)
    with k.at(0, 2.0, 12.55):
        stamp(k, lantern)


def rails(k, L, z=WALK, h=1.05, y=0.35):
    """Iron railing between the columns."""
    if k.lod < 2:
        with k.use("railing"), k.at(-L / 2, y, z):
            k.face([(0, 0, 0), (L, 0, 0), (L, 0, h), (0, 0, h)]); k.face([(L, 0.02, 0), (0, 0.02, 0), (0, 0.02, h), (L, 0.02, h)])
        if k.lod == 0:
            with k.use("iron"):
                k.box(L, 0.05, 0.05, 0, y, z + h, bottom=True)


def river_gable(k, W, rail=True):
    """Bay with a gable on the river."""
    win = ogive(0, SILL, 1.75, 4.7, 1.2, n=6)
    arcade_wall(k, W, 22.7, [win], gable=True)
    balcony_window(k, 3.0)
    gable_top(k, W)
    if rail:
        rails(k, 4.3)
    with k.at(0, 2.0, 12.55):
        stamp(k, lantern)


def river_pier(k, big=False):
    """What stands between two bays of the river front: round column below, statue, strip and pinnacle above; big: at both sides of a gable."""
    if big:
        with k.use("trim"):
            k.box(1.15, 1.35, CAP - 0.3, 0, 0.2, 0)
            k.box(1.4, 1.6, 0.35, 0, 0.2, CAP - 0.32, bottom=True)
            if k.lod == 0:
                k.box(1.4, 1.6, 3.2, 0, 0.2, 0)
            k.box(0.9, 0.5, TOP + 0.8 - CAP, 0, -0.2, CAP)
        if k.lod == 0:
            for s in (-1, 1):
                with k.at(s * 0.3, -0.42, 10.0):
                    stamp(k, figure, 1.6)
                with k.at(s * 0.3, -0.42, 15.2):
                    stamp(k, relief_pinnacle, 0.3, 4.4)
        for s in (-0.42, 0.42):
            with k.use("trim"), k.at(s, 0.0, TOP + 0.8):
                pinnacle(k, 0.42, 3.9 if s < 0 else 3.4)
        with k.use("trim"), k.at(0, 0.6, TOP + 0.8):
            pinnacle(k, 0.42, 4.6)
        return
    with k.at(0, 0.45, WALK):
        stamp(k, round_pier)
    with k.at(0, -0.06, 9.85):
        stamp(k, figure, 1.6)
    with k.at(0, 0, 0):
        pier(k, 0.42, 0.26, 13.1, TOP, 25.2, foot=False)


def river_wing(k):
    """Long wing on the Danube with the arcade."""
    n = len(RIVER) - 1
    for i in range(n):
        a, b = RIVER[i], RIVER[i + 1]
        stairs = 5 <= i <= 7
        with axis(k, (b, Y_RIVER), (a, Y_RIVER)) as W:
            if i in RIVER_GABLE:
                stamp(k, river_gable, W)
            else:
                stamp(k, river_bay, W, (0, 0, 3)[(i * 5 + 1) % 3] if i not in (0, 5, 6, 7) else 0, not stairs)
                with k.at(0, 0, 0):
                    stamp(k, tent, min(4.6, W - 0.7))
    for i in range(1, n):
        with k.at(RIVER[i], Y_RIVER, 0, yaw=180):
            stamp(k, river_pier, i in (4, 5, 9, 10))
    L = RIVER[-1] - RIVER[0]
    with axis(k, (RIVER[-1], Y_RIVER), (RIVER[0], Y_RIVER)):
        courses(k, L, city=False)
    # the walk behind the columns
    with k.use("floor"):
        k.flat(B(RIVER[0], Y_WALK, RIVER[-1], Y_RIVER), WALK)
    with k.use("inner"):
        k.flat(B(RIVER[0], Y_WALK, RIVER[-1], Y_RIVER), 12.7, up=False)
        with k.along((RIVER[-1], Y_WALK), (RIVER[0], Y_WALK)):
            q = lambda x: RIVER[-1] - x
            m = [(RIVER[i] + RIVER[i + 1]) / 2 for i in range(n)]
            wins = [arched(q(m[i]) + s * 0.52, 4.6, 0.92, 3.6, n=6) for i in (4, 5, 7, 8) for s in (-1, 1)]
            rose = [(quatrefoil(q(m[i]), 9.9, 0.62, 6, 3), "window") for i in (4, 5, 6, 7, 8)]
            top = [arched(q(m[6]) + s * 0.5, 7.0, 0.85, 1.2, n=5) for s in (-1, 1)]
            low = [rect(q(m[i]) + s * 0.6, 3.05, 0.75, 0.9) for i in (4, 5, 7, 8) for s in (-1, 1)]
            panel(k, L, 12.7 - WALK, wins + rose + top + low + [rect(q(m[6]), WALK, 1.9, 3.7, "door")], 0.4, z=WALK)
    for x, s in ((RIVER[0], 1), (RIVER[-1], -1)):
        with k.use("inner"):
            p = [(x, Y_WALK, WALK), (x, Y_RIVER, WALK), (x, Y_RIVER, 12.7), (x, Y_WALK, 12.7)]
            k.face(p if s > 0 else p[::-1])
    # steps up to the walk
    with k.use("step"), k.at((STAIR_X[0] + STAIR_X[1]) / 2, 50.7, 0, yaw=180):
        k.stairs(STAIR_X[1] - STAIR_X[0], 19, WALK / 19, 5.6 / 19)


def city_wing(k):
    """Long wing on Kossuth ter and the front wing at right angles to it."""
    n = len(CITY) - 1
    for i in range(n):
        with axis(k, (CITY[i], Y_CITY), (CITY[i + 1], Y_CITY)) as W:
            if i in CITY_GABLE:
                stamp(k, city_gable, W, i % 2)
            else:
                stamp(k, city_bay, W, (0, 1, 2, 0, 0, 1, 0, 2)[(i * 3) % 8])
                stamp(k, tent, min(4.6, W - 0.7))
    for i in range(1, n):
        g = i in (2, 3, 6, 7)
        with k.at(CITY[i], Y_CITY):
            stamp(k, pier, 0.75 if g else 0.5, 0.45 if g else 0.28, 0.0, TOP + (0.8 if g else 0), 26.6 if g else 25.2)
    with axis(k, (CITY[0], Y_CITY), (CITY[-1], Y_CITY)) as L:
        courses(k, L)
    y = np.linspace(FP_Y1, -5.06, 7)
    for i in range(6):
        with axis(k, (FW_X, y[i]), (FW_X, y[i + 1])) as W:
            stamp(k, city_bay, W, (1, 0, 0, 2, 0, 1)[i])
            stamp(k, tent, 4.6)
    for i in range(1, 6):
        with k.at(FW_X, y[i], yaw=90):
            stamp(k, pier, 0.5, 0.28)
    with axis(k, (FW_X, y[0]), (FW_X, y[-1])) as L:
        courses(k, L)
    # turret in the corner
    with k.at(33.4, -2.85):
        stamp(k, corner_turret)


def corner_turret(k):
    """Square turret in the corner between the front wing and the long wing; the free sides look towards -y and +x."""
    a = 2.75
    for yaw in (0, 90):
        with k.at(yaw=yaw), k.at(0, -a):
            facade(k, 2 * a, 0, TOP + 0.8, [(rect(0, 10.3, 1.0, 2.0), 0.3, "glass"), (ogive(0, SILL, 1.6, 4.6, 1.1, n=5), 0.4, "glass")], [arched(0, 4.6, 2.0, 3.6, n=8)])
            ground_tracery(k, 2.0, 4.6, 3.6)
            hood(k, ogive(0, SILL, 1.6, 4.6, 1.1, n=5), 0.2, 0.12, "trim", foot=17.8)
            relief_balustrade(k, 3.2, MAIN)
            courses(k, 2 * a)
            with k.at(0, 0, TOP + 0.8):
                crocketed_gable(k, 3.7, 4.6, "lancets", 0.4, 5, tip=0.9)
    for yaw in (180, 270):
        with k.at(yaw=yaw), k.at(0, -a), k.use("stone"):
            k.wall(2 * a, 3, x=-a, z=TOP - 2)
            with k.at(0, 0, TOP + 0.8):
                crocketed_gable(k, 3.7, 4.6, "", 0.4, 0)
    for x, y in ((a, -a), (-a, -a), (a, a), (-a, a)):
        with k.use("trim"):
            k.box(0.8, 0.8, TOP + 0.8, x, y)
            with k.at(x, y, TOP + 0.8):
                pinnacle(k, 0.55, 4.6)
    with k.use("roof"):
        k.frustum(B(-2.4, -2.4, 2.4, 2.4), 10.7, 0.45, TOP + 0.6)
    with k.at(0, 0, 33.2):
        dark_spire(k, 1.1, 7.6)


def dark_spire(k, r=1.0, h=9.0, mat="dark"):
    """Metal lantern and spire on a truncated pyramid; z = 0 is its foot, h the height over all."""
    with k.use(mat):
        if k.lod == 2:
            return k.pyramid([(-r, -r), (r, -r), (r, r), (-r, r)], h)
        k.box(2.7 * r, 2.7 * r, 0.35, bottom=True)
        k.box(2.35 * r, 2.35 * r, 0.3, 0, 0, 0.35)
        s = h * 0.3
        k.prism(ngon(8, r * 0.72), 0.65, 0.65 + s)
        if k.lod == 0:
            for i in range(4):
                with k.at(yaw=45 + 90 * i), k.at(0, -r * 1.42, 0.6):
                    k.box(0.2, 0.2, s * 0.7, top=False); k.pyramid([(-0.17, -0.17), (0.17, -0.17), (0.17, 0.17), (-0.17, 0.17)], s * 0.75, s * 0.7)
                with k.at(yaw=90 * i), k.at(0, -r * 0.72, 0.65 + s * 0.45):
                    gablet(k, r * 1.15, s * 0.8, mat, 0.12, 0, back=True)
                with k.at(yaw=90 * i), k.use("railing"):
                    q = [(-r, -r, 0.65), (r, -r, 0.65), (r, -r, 1.45), (-r, -r, 1.45)]; k.face(q); k.face([(x, y + 0.01, z) for x, y, z in q[::-1]])
        with k.at(0, 0, 0.65 + s):
            spire(k, r * 0.8, h * 0.93 - 0.65 - s, 7, 0.19, 8)
        if k.lod == 0:
            k.lathe([(0.03, h * 0.9), (0.14, h * 0.93), (0.03, h * 0.95), (0.0, h)], 5)


# ---- pavilions ---------------------------------------------------------------------------------------------------------------------------

def oculus_window(k, w=3.3, z=SILL, h=6.0, rise=1.95, mat="bigglass", lights=2, glass_h=4.1):
    """Main window of the pavilions: a pointed arch with two lights and an oculus. -> opening"""
    return ogive(0, z, w, h, rise, n=4)


def oculus_tracery(k, w=3.3, z=SILL, h=6.0, rise=1.95, mat="glass"):
    op = ogive(0, z, w, h, rise, n=4)
    tracery(k, op, [arched(s * w * 0.225, z + 0.02, w * 0.34, h * 0.69, n=6) for s in (-1, 1)] + [round_(0, z + h * 0.8, w * 0.17, n=10)], 0, 0.36, 0.42, "trim", mat, rims=False)
    hood(k, op, 0.22, 0.12, "trim", foot=z + h - rise - 0.3)
    if k.lod == 0:
        with k.use("trim"):
            colonnette(k, 0, 0.2, z, h * 0.62, 0.11, 4)


def pavilion_bay(k, W, top="gallery", v=0, door=False, low=True):
    """One axis of an end pavilion. top: gallery or gable."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.15, [(rect(0, 0, 1.25, 2.1), 0.35, "door")] if door else [(rect(s * 0.55, 0.85, 0.6, 0.75), 0.3, "shade") for s in (-1, 1)] if low else [])
    facade(k, W, 2.15, TOP, [(rect(s * 0.72, 10.3, 0.9, 2.05), 0.32, "shutter" if v == 2 else "glass") for s in (-1, 1)], [arched(0, 4.6, 2.3, 3.7, n=7), oculus_window(k)])
    ground_tracery(k, mat="shutter" if v == 1 else "glass")
    oculus_tracery(k, mat="glass")
    if k.lod == 0:
        with k.use("trim"):
            hood(k, rect(0, 10.3, 2.35, 2.05), 0.14, 0.07)
    relief_balustrade(k, W - 1.2, MAIN)
    pavilion_top(k, W, top)


def pavilion_top(k, W, top="gallery"):
    with k.use("trim"):
        corbels(k, W - 1.0, CORNICE - 0.3, 0.35, 0.2, 0.24)
        if top == "gallery":
            with k.at(0, 0, TOP + 0.05):
                gallery(k, W - 0.75, 6 if W > 4.7 else 5, 2.6)
    if top == "gable":
        with k.at(0, -0.1, TOP + 0.05):
            crocketed_gable(k, W - 0.9, 7.6, "lancets", 0.5, 9, tip=1.2)


def pav_pier(k, d=1.1, tip=27.5, w=1.05, top=TOP):
    """Buttress of a pavilion in four steps with a carved pinnacle in front of the main floor and a free one above."""
    if k.lod == 2:
        return
    with k.use("trim"):
        buttress(k, 0, w, ((4.4, d), (9.8, d * 0.86), (13.4, d * 0.72), (top - 0.9, d * 0.42)) if k.lod == 0 else ((13.4, d), (top - 0.9, d * 0.42)))
        k.box(w + 0.26, d + 0.2, 2.2, 0, -d / 2 - 0.1)
        if k.lod == 0:
            with k.at(0, -d * 0.7, 13.5):
                gablet(k, 1.0, 1.3, "trim", 0.12, 0)
            with k.at(0, -d * 0.42 + 0.02, 16.6):
                relief_pinnacle(k, 0.5, 4.9)
        k.box(w * 0.7, 0.9, 2.2, 0, 0.0, top - 0.6)
        with k.at(0, 0, top + 1.5):
            pinnacle(k, 0.55, tip - top - 1.5, 5, 0.3)


def corner_pier(k, d=1.1, tip=27.5):
    """Both buttresses of an outer corner; the walls look towards -y and +x."""
    with k.at(-0.5, 0):
        stamp(k, pav_pier, d, tip)
    with k.at(0, 0.5, yaw=90):
        stamp(k, pav_pier, d, tip)
    if k.lod < 2:
        with k.use("trim"):
            k.box(0.9, 0.9, TOP + 1.2, -0.2, 0.2)
            with k.at(-0.2, 0.2, TOP + 1.2):
                pinnacle(k, 0.6, tip - TOP - 0.6, 5, 0.3)


def river_buttress(k):
    """Long sloping buttress of the end pavilions on the river, with a passage and a pinnacle at its outer end; the wall is y = 0."""
    if k.lod == 2:
        return
    p = Polygon([(0, 0), (5.2, 0), (5.2, 8.3), (4.3, 8.8), (0, 15.8)])
    hole = affinity.translate(ogive(0, 0, 2.0, 4.3, 1.15, n=6)[0], 2.6, 0.0)
    slab_yz(k, 0, 1.15, p.difference(hole))
    with k.use("trim"):
        if k.lod == 0:
            k.beam((0, -5.45, 8.35), (0, -0.0, 15.95 + 0.4), 1.35, 0.2)
            k.box(1.4, 5.6, 0.25, 0, -2.75, 0.0)
        with k.at(0, -4.75, 8.4):
            k.box(1.2, 1.0, 0.9)
            with k.at(0, 0, 0.9):
                pinnacle(k, 0.75, 3.2, 5, 0.25)
            if k.lod == 0:
                with k.at(0, -0.5, 0.1):
                    gablet(k, 1.35, 1.5, "trim", 0.12, 4)


def end_pavilion(k):
    """Pavilion at the end of the building with its four corner towers, and the risalit in the middle."""
    x5 = [X0, X0 + 5.05, X0 + 9.7, X0 + 14.3, X0 + 18.95, X1]
    ya, yb = np.linspace(YP0, RIS_Y0, 6), np.linspace(RIS_Y1, YP1, 6)
    for i in range(5):
        with axis(k, (x5[i], YP0), (x5[i + 1], YP0)) as W:                    # Kossuth ter
            stamp(k, pavilion_bay, W, "gable" if i in (0, 4) else "gallery", (0, 1, 0, 2, 0)[i], i == 4)
        with axis(k, (x5[i + 1], YP1), (x5[i], YP1)) as W:                    # Danube
            stamp(k, pavilion_bay, W, "gable" if i in (0, 4) else "gallery", (2, 0, 0, 1, 0)[i])
        with axis(k, (X1, ya[i]), (X1, ya[i + 1])) as W:                      # end wall
            stamp(k, pavilion_bay, W, "gable" if i == 0 else "gallery", (0, 2, 0, 0, 1)[i])
        with axis(k, (X1, yb[i]), (X1, yb[i + 1])) as W:
            stamp(k, pavilion_bay, W, "gable" if i == 4 else "gallery", (1, 0, 0, 2, 0)[i])
    for (p, q), n in ((((X0, Y_CITY), (X0, YP0)), 2), (((X0, YP1), (X0, Y_RIVER)), 2)):    # inner flanks
        t = np.linspace(0, 1, n + 1)
        P = [tuple(np.array(p) * (1 - s) + np.array(q) * s) for s in t]
        for i in range(n):
            with axis(k, P[i], P[i + 1]) as W:
                corner = (i == 1) == (q[1] == YP0)
                stamp(k, pavilion_bay, W, "gable" if corner else "gallery", i)
        with k.at(*P[1], yaw=-90):
            stamp(k, pav_pier)
        with axis(k, P[0], P[-1]) as L:
            courses(k, L)
    for i in range(1, 5):
        with k.at(x5[i], YP0):
            stamp(k, pav_pier)
        for y in (ya[i], yb[i]):
            with k.at(X1, y, yaw=90):
                stamp(k, pav_pier)
    for i in range(6):
        with k.at(x5[i] + (0.55 if i == 0 else -0.55 if i == 5 else 0), YP1, yaw=180), k.use("stone"):
            stamp(k, river_buttress)
            with k.use("trim"), k.at(0, 0, 0):
                if k.lod == 0:
                    with k.at(0, -0.4, 16.6):
                        relief_pinnacle(k, 0.5, 4.9)
                k.box(0.75, 0.9, 8.3, 0, 0, 15.2)
                with k.at(0, 0, 23.5):
                    pinnacle(k, 0.55, 4.1, 5, 0.3)
    with k.at(X1, YP0):
        corner_pier(k)
    with k.at(X0, YP0, yaw=-90):
        corner_pier(k)
    for a, b in (((X0, YP0), (X1, YP0)), ((X1, YP1), (X0, YP1)), ((X1, YP0), (X1, RIS_Y0)), ((X1, RIS_Y1), (X1, YP1))):
        with axis(k, a, b) as L:
            courses(k, L)
    for x in (105.5, 123.7):
        for y in (-7.45, 51.6):
            with k.at(x, y):
                stamp(k, corner_tower)
    body = B(X0, YP0, X1, YP1).buffer(-0.9, join_style="mitre").difference(B(80, 11.8, 114.7, 31.9))
    mansard(k, body, 22.4, 31.6, 3.2, crest=1.1)
    if k.lod < 2:
        for x, y, w in ((108.5, 1.5, 2.6), (118.5, 3, 3.6), (111, 38, 3.4), (119, 42, 2.6), (118.5, 10.5, 2.4), (109.5, 45, 2.4)):
            chimney(k, x, y, 31.6, w)
        with k.use("green"):
            for y in (2.5, 41.5):
                k.hip_roof(B(107.6, y - 5.5, 121.6, y + 5.5), 1.4, 31.6)
    if k.lod == 0:
        with k.use("dark"):                                          # skylights
            for y in (-7.0,):
                for x in (110.6, 113.2, 116.0, 118.8):
                    k.box(0.75, 0.25, 0.7, x, y + 0.45, 26.6)
    end_risalit(k)


def corner_tower(k):
    """Steep red roof with a dark lantern over a corner of the end pavilions."""
    a = 2.3
    with k.use("roof"):
        k.frustum(B(-a, -a, a, a), 10.0, 0.56, 23.0)
    if k.lod == 0:
        with k.use("green"), k.nocollide():
            for x in (-a, a):
                for y in (-a, a):
                    k.beam((x, y, 23), (x * 0.56, y * 0.56, 33), 0.2, 0.12, caps=False)
    with k.at(0, 0, 32.9):
        dark_spire(k, 1.05, 9.9)


def portal_arch(k, w, z, h, rise=None, depth=0.9, mat="trim", n=8):
    """Mouldings and shafts of a deep arch in a wall (the hole itself is made by the wall)."""
    rise = rise or w * 0.62
    op = ogive(0, z, w, h, rise, "open", n)
    hood(k, op, 0.42, 0.16, mat, foot=z + h - rise)
    if k.lod == 0:
        with k.use(mat):
            for i in range(2):
                q = ogive(0, z, w - 0.36 * (i + 1), h - 0.18 * (i + 1), rise - 0.1 * (i + 1), "open", n)[0]
                ring = op[0].difference(q) if i == 0 else ogive(0, z, w - 0.36, h - 0.18, rise - 0.1, "open", n)[0].difference(q)
                y = depth * (0.3 + 0.35 * i)
                poly_face(k, ring, y); gate_rim(k, q, y, depth * (0.65 + 0.35 * i))
            poly_face(k, op[0].difference(q), depth, flip=True)
            for s in (-1, 1):
                k.box(0.75, 0.3, 0.4, s * (w / 2 + 0.2), -0.12, z + h - rise - 0.4, bottom=True)
                colonnette(k, s * (w / 2 + 0.1), -0.1, z, h - rise - 0.4, 0.13, 6)
    return op


def end_risalit(k):
    """Entrance in the middle of each end: gates on three sides, balcony, rose window, steep roof with a statue."""
    W, D = RIS_Y1 - RIS_Y0, RIS_X - X1
    ym = (RIS_Y0 + RIS_Y1) / 2
    with k.at(RIS_X, ym, yaw=90):                                     # local x = city y, outside = +x
        gates = [affinity.translate(ogive(0, 0, 4.2, 9.0, 2.7, n=8)[0], s * 3.35, 0) for s in (-1, 1)]
        lights = [ogive(x, SILL + 0.3, 1.9, 6.0, 1.5, n=6) for x in (-3.9, -1.3, 1.3, 3.9)]
        panel(k, W, TOP + 1.6, [(g, "open") for g in gates] + [(q[0], "cut") for q in lights], 1.0, x=-W / 2, back=1.0)
        with k.use("inner"):
            poly_face(k, B(-W / 2 + 1, 0, W / 2 - 1, 9.6).difference(shapely.union_all(gates)), 1.0, flip=True)
        for s in (-1, 1):
            with k.at(s * 3.35):
                portal_arch(k, 4.2, 0, 9.0, 2.7)
                with k.at(0, 0, 8.1):
                    gablet(k, 5.4, 4.0, "trim", 0.15, 7)
        for q in lights:
            x = q[0].centroid.x
            tracery(k, q, [ogive(x + s * 0.44, SILL + 0.35, 0.72, 4.2, 0.6, n=4) for s in (-1, 1)] + [round_(x, 19.7, 0.4, n=10)], 0, 0.3, 0.42)
            hood(k, q, 0.2, 0.12, "trim", foot=19.0)
        with k.use("trim"):
            k.box(W - 2.4, 1.3, 0.35, 0, -0.65, 13.3, bottom=True)
            with k.at(-W / 2 + 1.3, -1.15, 13.65):
                stamp(k, balusters, round(W - 2.6, 2), 1.0, post=2.6)
            if k.lod == 0:
                for i in range(6):
                    slab_yz(k, (i - 2.5) * 2.3, 0.35, [(0, 11.9), (0.4, 12.1), (1.1, 13.0), (1.1, 13.3), (0, 13.3)])
            corbels(k, W - 1.2, 22.6, 0.35, 0.2, 0.24)
            cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.36, 0.55, 22.95, kind="simple")
        with k.at(0, 0, 23.5):                                       # gable with a rose
            h, b = 13.4, W - 1.2
            t = Polygon([(-b / 2, 0), (b / 2, 0), (b / 2, 1.2), (0, h), (-b / 2, 1.2)])
            rose = round_(0, 4.4, 1.75, n=20)[0]
            lan = [ogive(x, 7.6 - abs(x) * 0.7, 0.62, 2.3, 0.55, n=3)[0] for x in (-1.0, 0, 1.0)] if k.lod < 2 else []
            side = [ogive(x, 0.6, 0.6, 2.3 - 0.35 * (abs(x) - 3), 0.5, n=3)[0] for x in (-4.6, -3.7, -2.9, 2.9, 3.7, 4.6)]
            with k.use("stone"):
                poly_face(k, t.difference(shapely.union_all([rose, *lan, *side])) if k.lod == 0 else t, 0); poly_face(k, t, 0.7, flip=True)
            tracery(k, rose, [quatrefoil(0, 4.4, 0.55, 6, 3)] + [round_(1.12 * math.cos(q), 4.4 + 1.12 * math.sin(q), 0.36, n=8) for q in np.arange(8) * math.pi / 4], 0, 0.3, 0.42, glass="bigglass")
            hood(k, (rose, ""), 0.25, 0.14, "trim")
            for q in lan + side:
                fill(k, (q, ""), 0.4, "shade")
            with k.use("trim"):
                for s in (-1, 1):
                    coping(k, (s * b / 2, 1.2), (0, h), 0.3, 1.0, 0.3, 16, 0.26)
                k.box(0.7, 0.7, 1.4, 0, 0.3, h - 0.3)
            with k.use("bronze"):
                k.statue(2.5, "raised", 0, 0.3, h + 1.1, tris=400)
        for s in (-1, 1):
            with k.at(s * (W / 2 - 0.45)):
                stamp(k, pav_pier, 1.3, 30.0, 1.25, 23.5)
            with k.use("trim"), k.at(s * 3.6, 0.2, 23.5):
                if k.lod == 0:
                    with k.at(0, 0, 8.2):
                        pinnacle(k, 0.5, 3.6)
        k.lamp(0, 3.0, 6.0, 26)
    for p, q in (((X1, RIS_Y0), (RIS_X, RIS_Y0)), ((RIS_X, RIS_Y1), (X1, RIS_Y1))):          # flanks with a gate for carriages
        with axis(k, p, q) as L:
            win = ogive(0, SILL, 2.6, 6.0, 1.7, n=6)
            panel(k, L, TOP, [ogive(0, 0, 3.7, 9.0, 2.4, "open", n=8), (win[0], "cut")] + [(rect(s * 0.72, 10.6, 0.9, 1.7)[0], "cut") for s in (-1, 1)], 1.0, x=-L / 2, back=1.0)
            with k.use("inner"):
                poly_face(k, B(-L / 2 - 1, 0, L / 2, 9.6).difference(ogive(0, 0, 3.7, 9.0, 2.4, n=8)[0]), 1.0, flip=True)
            for s in (-1, 1):
                fill(k, rect(s * 0.72, 10.6, 0.9, 1.7), 0.32, "glass")
            tracery(k, win, [arched(s * 0.6, SILL + 0.02, 0.95, 4.1, n=6) for s in (-1, 1)] + [round_(0, 19.5, 0.48, n=10)], 0, 0.3, 0.42)
            hood(k, win, 0.2, 0.12, "trim", foot=18.7)
            portal_arch(k, 3.7, 0, 9.0, 2.4)
            relief_balustrade(k, L - 1.6, MAIN)
            pavilion_top(k, L, "gallery")
            courses(k, L, city=False)
    with k.use("inner"):                                             # hall behind the gates
        a, b, c, d = X1 - 2.0, RIS_X - 1.0, RIS_Y0 + 1.0, RIS_Y1 - 1.0
        k.flat(B(a, c, b, d), 9.6, up=False)
        with k.at(a, ym, yaw=90):
            panel(k, d - c, 9.6, [ogive(s * 3.35, 0, 2.6, 6.4, 1.8, "door", n=6) for s in (-1, 1)], 0.5, x=-(d - c) / 2)
        for q in ((X1, c, 1), (X1, d, -1)):
            p = [(a, q[1], 0), (X1 + 0.05, q[1], 0), (X1 + 0.05, q[1], 9.6), (a, q[1], 9.6)]
            k.face(p[::-1] if q[2] > 0 else p)
    # steep saddle roof, ridge at 36.2 m
    z0, z1, h = 23.4, 36.2, W / 2 - 1.0
    r, s = RIS_X - 0.7, 119.8
    with k.use("roof"):
        k.face([(r, ym + h, z0), (s - 3, ym + h, z0), (s, ym, z1), (r, ym, z1)]); k.face([(s - 3, ym - h, z0), (r, ym - h, z0), (r, ym, z1), (s, ym, z1)]); k.face([(s - 3, ym + h, z0), (s - 3, ym - h, z0), (s, ym, z1)])
    with k.use("stone"):
        k.box(D + 1, W - 1.0, 1.6, X1 + D / 2 - 0.5, ym, TOP)
    cresting(k, [(r, ym), (s, ym)], z1, 1.3, posts=4.0)


def front_pavilion(k):
    """Pavilion at the corner of the main front: gates for carriages at the ground, gallery, dormers and a high roof."""
    n = 2
    y = np.linspace(FP_Y0, FP_Y1, n + 1)
    for i in range(n):
        with axis(k, (FP_X, y[i]), (FP_X, y[i + 1])) as W:
            stamp(k, gate_bay, W, "pair", 0)
    x4 = np.linspace(MR_X, FP_X - 6.4, 5)
    with axis(k, (x4[-1], FP_Y0), (FP_X, FP_Y0)) as W:
        stamp(k, gate_bay, W, "balcony", 0)
    for i in range(4):
        with axis(k, (x4[i], FP_Y0), (x4[i + 1], FP_Y0)) as W:
            stamp(k, front_bay, W, 1 if i in (0, 3) else 2, (0, 1, 1, 1)[i], i in (0, 3))
        if i:
            with k.at(x4[i], FP_Y0):
                stamp(k, pier, 0.62, 0.42, 0.0, TOP + 1.4, 27.5)
    with k.at(x4[-1], FP_Y0):
        stamp(k, pav_pier, 0.9)
    with k.at(FP_X, y[1], yaw=90):
        stamp(k, pav_pier, 0.9)
    with k.at(FP_X, FP_Y0):
        corner_pier(k, 0.9)
    with k.at(FP_X, FP_Y1, yaw=90):
        corner_pier(k, 0.9)
    with axis(k, (FP_X, FP_Y1), (FW_X, FP_Y1)) as W:
        stamp(k, gate_bay, W, "pair", 0)
    for p, q in (((MR_X, FP_Y0), (FP_X, FP_Y0)), ((FP_X, FP_Y0), (FP_X, FP_Y1)), ((FP_X, FP_Y1), (FW_X, FP_Y1))):
        with axis(k, p, q) as L:
            courses(k, L, city=False)
    # inside of the passage
    a, b, c, d = FP_X - 6.4, FP_X - 0.9, FP_Y0 + 0.9, FP_Y1 - 0.9
    with k.use("inner"):
        k.flat(B(a, c, b, d), 9.6, up=False)
        with k.at(a, (c + d) / 2, yaw=90):
            panel(k, d - c, 9.6, [arched(s * 3.6 + t * 0.55, 4.6, 0.9, 3.4, n=5) for s in (-1, 1) for t in (-1, 1)] + [rect(0, 0, 1.6, 2.6, "door")], 0.35, x=-(d - c) / 2)
    k.lamp((a + b) / 2, (c + d) / 2, 6.5, 22)
    # roof
    mansard(k, B(FP_X - 7.0, FP_Y0 + 0.9, FP_X - 0.9, FP_Y1 - 0.9), 22.4, 32.6, 2.1, crest=1.2)
    mansard(k, B(8.0, FP_Y0 + 0.9, FP_X - 4.0, FP_Y1 - 0.9), 22.4, 30.6, 3.0, crest=1.0)
    for yy in (y[0] + 3.86, y[1] + 3.86):
        with k.at(FP_X - 1.2, yy, 23.4, yaw=90):
            stamp(k, dormer)
    with k.at(FP_X - 3.3, FP_Y0 + 1.2, 23.4):
        stamp(k, dormer)
    if k.lod == 0:
        with k.use("dark"):
            for x in (16.5, 19.6, 22.4, 25.0):
                k.box(0.8, 0.25, 0.7, x, FP_Y0 + 2.75, 27.4)
    chimney(k, 22, -46, 30.6, 3.0); chimney(k, 17, -45, 30.6, 2.4); chimney(k, 28, -44, 30.6, 2.4)


def dormer(k):
    """White dormer with two lights and a quatrefoil."""
    w, h = 3.0, 6.6
    with k.use("stone"):
        k.box(w - 0.5, 2.6, 4.2, 0, 1.5, 0)
    crocketed_gable(k, w, h, "", 0.5, 5, base=3.6, tip=1.0)
    if k.lod == 0:
        for s in (-1, 1):
            q = ogive(s * 0.5, 1.0, 0.78, 2.4, 0.55, n=4)
            with k.at(0, -0.02):
                with k.use("glass"):
                    poly_face(k, q[0], 0, aux=0.5)
                hood(k, q, 0.12, 0.1, "trim")
        with k.use("shade"):
            poly_face(k, quatrefoil(0, 4.25, 0.5, n=4), -0.03)
    if k.lod < 2:
        with k.use("trim"):
            for s in (-1, 1):
                with k.at(s * w / 2, 0.2, 2.2):
                    pinnacle(k, 0.36, 3.6)
    with k.use("roof"):
        for s in (-1, 1):
            q = [(s * w / 2, 0.5, 3.7), (s * w / 2, 4.4, 3.7), (0, 4.4, h), (0, 0.5, h)]
            k.face(q if s > 0 else q[::-1])


def gate_bay(k, W, main="pair", v=0):
    """Bay of the front pavilion over a gate arch."""
    arch = ogive(0, 0, 4.4, 8.9, 2.55, "open", n=8)
    if main == "balcony":
        items = [(rect(0, 10.3, 1.15, 2.1), 0.32, "shade"), (ogive(0, SILL, 1.9, 4.9, 1.25, n=6), 0.45, "blind")]
    else:
        items = [(rect(s * 0.85, 10.3, 0.95, 2.05), 0.32, "glass") for s in (-1, 1)] + [(ogive(s * 1.0, SILL, 1.3, 4.3, 0.85, n=5), 0.45, "blind") for s in (-1, 1)]
    panel(k, W, TOP, [arch] + [(p[0], "cut") for p, _, _ in items], 0.9, x=-W / 2, back=0.9)
    with k.use("inner"):
        poly_face(k, B(-W / 2, 0, W / 2, 9.6).difference(arch[0]), 0.9, flip=True)
    for p, d, mat in items:
        fill(k, p, d, mat)
    portal_arch(k, 4.4, 0, 8.9, 2.55)
    if main == "balcony":
        balcony_window(k, 3.2, out=1.1)
    else:
        with k.use("trim"):
            for p, _, _ in items[2:]:
                hood(k, p, 0.2, 0.12, foot=17.6)
            if k.lod == 0:
                for x in (-1.85, 0, 1.85):
                    colonnette(k, x, -0.02, SILL, 3.2, 0.11, 5)
        relief_balustrade(k, W - 1.4, MAIN)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.1, 0.18, 10.0, kind="string")
        for x in (-2.4, -1.5, 1.5, 2.4) if main == "balcony" else (-2.1, -0.7, 0.7, 2.1):
            shield(k, x, 20.4, 0.62)
    pavilion_top(k, W)


def front_bay(k, W, n=2, v=1, door=False):
    """Bay between the corner pavilion and the main entrance: n windows in the main floor."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.6, [(rect(0, 0, 1.5, 2.35), 0.4, "door")] if door else [(rect(s * 0.6, 0.85, 0.8, 0.85), 0.3, "shade") for s in (-1, 1)])
    main = [ogive(s * 0.95 if n == 2 else 0, SILL, 1.22, 4.25, 0.8, n=5) for s in ((-1, 1) if n == 2 else (0,))]
    facade(k, W, 2.6, TOP, [(rect(s * 0.72, 10.3, 0.95, 2.05), 0.32, "shutter" if v else "glass") for s in (-1, 1)] + [(p, 0.45, "glass") for p in main], [arched(0, 4.6, 2.3, 3.7, n=7)])
    ground_tracery(k, mat="shutter" if v else "glass")
    if k.lod == 0:
        with k.use("trim"):
            hood(k, rect(0, 10.3, 2.4, 2.05), 0.14, 0.07)
            for p in main:
                hood(k, p, 0.2, 0.12, foot=17.6)
                x = p[0].centroid.x
                with k.use("blind"):
                    poly_face(k, p[0].intersection(B(x - 2, 17.6, x + 2, 20)), 0.43)
            if door:
                k.surround(rect(0, 0, 1.5, 2.35), 0.3, 0.25, sill=False)
            if n == 2:
                colonnette(k, 0, 0.0, SILL, 3.2, 0.11, 5)
    relief_balustrade(k, W - 1.1 if n == 2 else 1.7, MAIN)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.1, 0.16, 4.38, kind="string"); cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.1, 0.18, 10.0, kind="string"); cornice(k, [(-W / 2, -0.1), (W / 2, -0.1)], 0.16, 0.2, 2.55, kind="string")
        for x in (-1.5, -0.5, 0.5, 1.5):
            shield(k, x, 20.4, 0.62)
    pavilion_top(k, W)


# ---- main entrance -----------------------------------------------------------------------------------------------------------------------

R_CORN, R_TOP = 25.6, 26.3                                           # cornice of the risalit


def risalit_bay(k, W, motif):
    """One of the three middle axes of the main entrance."""
    arch = ogive(0, 3.0, 4.05, 9.0, 2.35, "open", n=9)
    win = [ogive(s * 1.02, 18.4, 1.35, 4.8, 0.95, n=6) for s in (-1, 1)]
    panel(k, W, R_TOP - 3.0, [arch] + [(p[0], "cut") for p in win], 1.1, x=-W / 2, z=3.0, back=1.1)
    with k.use("inner"):
        poly_face(k, B(-W / 2, 3, W / 2, 12.6).difference(arch[0]), 1.1, flip=True)
    for p in win:
        fill(k, p, 0.5, "glass")
        hood(k, p, 0.24, 0.14, "trim", foot=21.6)
    hood(k, arch, 0.4, 0.2, "trim", foot=9.6)
    with k.at(0, 0, 10.6):                                           # crocketed gable over the arch
        if k.lod == 0:
            t = Polygon([(-2.45, 0), (2.45, 0), (0, 4.4)]).difference(affinity.translate(ogive(0, 0, 4.05, 9.0, 2.35, n=9)[0], 0, -7.6).buffer(0.38))
            with k.use("trim"):
                plate2(k, t, -0.3, 0)
                for s in (-1, 1):
                    coping(k, (s * 2.45, 0), (0, 4.4), 0.18, 0.6, -0.25, 8, 0.2)
                with k.at(0, -0.25, 4.5):
                    finial(k, 0.2, 0.9)
            with k.use("carved"), k.at(0, -0.3, 2.4, pitch=90):
                k.lathe([(0.48, 0), (0.48, 0.1), (0.34, 0.12), (0.2, 0.2), (0, 0.22)], 10, crease=30)
        elif k.lod == 1:
            with k.use("trim"):
                plate2(k, Polygon([(-1.6, 1.5), (1.6, 1.5), (0, 4.4)]), -0.3, 0)
    if k.lod < 2:
        rails(k, W - 1.3, 3.0, 2.7, 1.3)
    if k.lod == 0:
        with k.use("trim"):
            for x in (-1.9, 0, 1.9):
                colonnette(k, x, -0.05, 18.4, 3.6, 0.15, 6)
        with k.use("carved"):
            for s in (-1, 1):
                shield(k, s * 1.55, 16.1, 1.0)
            for i in range(5):
                shield(k, (i - 2) * 0.8, 24.65, 0.62)
    relief_balustrade(k, W - 0.8, 17.2, 1.0, 0.25, 0.33)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.2, 0.4, 16.85, kind="simple")
        corbels(k, W - 0.6, R_CORN - 0.25, 0.35, 0.2, 0.22)
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.38, 0.6, R_CORN, kind="simple")
        with k.at(-W / 2 + 0.35, 0.0, R_TOP):
            stamp(k, balusters, round(W - 0.7, 2), 1.0, 0.36, 0.3, 0.0, True)
    with k.at(0, 0.9, R_TOP):
        crocketed_gable(k, W - 0.3, 6.9, motif, 0.5, 10, base=0.7, tip=1.3)
        if motif == "arms" and k.lod == 0:                           # coat of arms held by two angels
            with k.use("carved"):
                plate2(k, Polygon([(-0.55, 1.7), (-0.4, 1.2), (0, 0.95), (0.4, 1.2), (0.55, 1.7), (0.55, 2.7), (-0.55, 2.7)]), -0.2, 0)
                for s in (-1, 1):
                    k.statue(1.7, "wings", s * 0.95, -0.05, 1.2, yaw=-20 * s, tris=350)
                    k.box(0.5, 0.3, 0.3, s * 0.95, -0.05, 0.9, bottom=True)
        if motif == "foil" and k.lod == 0:
            hood(k, round_(0, 0.7 + 6.2 * 0.4, 0.95, n=14), 0.14, 0.12, "trim")
    with k.use("roof"):
        for s in (-1, 1):
            q = [(s * W / 2, 1.3, R_TOP + 0.6), (s * W / 2, 5.5, R_TOP + 0.6), (0, 5.5, R_TOP + 6.6), (0, 1.3, R_TOP + 6.6)]
            k.face(q if s > 0 else q[::-1])


def risalit_side(k, W):
    """Outer axis of the main entrance: balcony with a gabled canopy."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.6, [])
    low = arched(0, 4.2, 2.3, 3.75, n=8)
    small = [arched(s * 0.95 + t * 0.36, 22.1, 0.52, 2.1, n=5) for s in (-1, 1) for t in (-1, 1)]
    facade(k, W, 2.6, R_TOP, [(rect(0, 9.9, 1.05, 2.1), 0.32, "shutter"), (ogive(0, 14.1, 2.2, 5.3, 1.5, n=6), 0.9, "inner")] + [(p, 0.35, "glass") for p in small], [low])
    ground_tracery(k, 2.3, 4.2, 3.75, "shutter")
    with k.use("door"), k.at(0, 0.88):
        if k.lod == 0:
            poly_face(k, rect(0, 14.1, 1.2, 2.8)[0], 0)
    with k.at(0, 0, -0.55):
        balcony_window(k, 3.4, 13.6 + 0.05, 18.4, 21.0, 1.25)
    with k.use("trim"):
        for p in (rect(-0.95, 22.0, 1.4, 2.3), rect(0.95, 22.0, 1.4, 2.3)):
            hood(k, p, 0.14, 0.07)
        for z, h in ((2.55, 0.2), (4.0, 0.16), (9.6, 0.18), (12.9, 0.25), (21.6, 0.2)):
            cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.12, h, z, kind="string")
        corbels(k, W - 0.8, R_CORN - 0.25, 0.35, 0.2, 0.22)
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.38, 0.6, R_CORN, kind="simple")
        with k.at(-W / 2 + 0.45, 0.0, R_TOP):
            stamp(k, balusters, round(W - 0.9, 2), 1.0, 0.36, 0.3, 0.0, True)
        for x in (-2.1, -1.2, 1.2, 2.1):
            shield(k, x, 20.4, 0.8)
    with k.at(0, 0.9, R_TOP):
        crocketed_gable(k, W - 1.4, 6.6, "two", 0.5, 10, base=0.7, tip=1.3)


def risalit_pier(k, w=0.95, z0=9.4, top=R_TOP + 0.9, tip=32.0, below=True):
    """Between the arches: round column, statue, strip, pinnacle."""
    if k.lod == 2:
        return
    if below:
        with k.use("trim"), k.at(0, 0.5, 3.0):
            stamp(k, round_pier, 0.62, 6.6)
        with k.at(0, -0.2, 10.0):
            stamp(k, figure, 2.3, False)
        with k.use("trim"):
            with k.at(0, -0.35, 14.2):
                relief_pinnacle(k, 0.5, 2.4)
            k.box(0.6, 0.45, top - 16.8, 0, -0.22, 16.8)
    with k.use("trim"), k.at(0, 0.1, top):
        pinnacle(k, 0.6, tip - top, 5, 0.35)


def big_buttress(k):
    if k.lod == 2:
        return
    with k.use("trim"):
        buttress(k, 0, 1.25, ((4.3, 1.35), (12.8, 1.15), (20.0, 0.95), (25.4, 0.62)) if k.lod == 0 else ((12.8, 1.25), (25.4, 0.7)))
        k.box(1.5, 1.6, 2.6, 0, -0.75)
        if k.lod == 0:
            with k.at(0, -1.2, 14.4):
                gablet(k, 1.2, 1.4, "trim", 0.12, 3)
        k.box(0.95, 0.95, 1.4, 0, -0.1, R_CORN)
        for x, y in ((-0.3, 0.0), (0.35, 0.3), (0, -0.35)):
            with k.at(x, y, R_CORN + 1.4):
                pinnacle(k, 0.46, 5.0 - abs(x) * 2, 5, 0.35)


def main_entrance(k):
    """The half x > 0 of the main risalit without its middle axis."""
    b1, b2 = 2.55, 7.65
    with k.at(5.1, MR_Y):
        stamp(k, risalit_bay, 5.1, "foil")
    with k.at(11.0, MR_Y):
        stamp(k, risalit_side, 6.7)
    with k.at(b1, MR_Y):
        stamp(k, risalit_pier)
    with k.at(b2 + 0.1, MR_Y):
        stamp(k, big_buttress)
    with k.at(MR_X - 0.5, MR_Y):
        stamp(k, big_buttress)
    with k.at(MR_X, MR_Y + 0.5, yaw=90):
        stamp(k, big_buttress)
    with axis(k, (MR_X, MR_Y), (MR_X, FP_Y0)) as W:                   # flank
        with k.use("plinth"), k.at(y=-0.13):
            k.wall(W, 2.6, x=-W / 2)
        facade(k, W, 2.6, R_TOP, [(rect(0.4, 9.9, 1.0, 2.1), 0.32, "glass"), (ogive(0.4, SILL, 1.5, 4.4, 1.0, n=5), 0.4, "glass"), (rect(0.4, 22.0, 1.6, 2.3), 0.3, "glass")], [])
        with k.use("trim"):
            cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.38, 0.6, R_CORN, kind="simple"); cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.2, 0.45, 13.1, kind="simple"); cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.12, 0.18, 9.6, kind="string")
            with k.at(-W / 2 + 0.4, 0, R_TOP):
                stamp(k, balusters, round(W - 0.4, 2), 1.0, 0.36, 0.3, 0.0, True)
    with k.use("stone"):
        k.box(MR_X - 6.5, 14, 4.8, (MR_X + 6.5) / 2, -47, TOP - 0.5)
    # vestibule
    with k.use("inner"):
        k.flat(B(0, MR_Y + 1.1, b2, -52), 12.6, up=False)
        k.face([(b2, MR_Y + 1.1, 3), (b2, -52, 3), (b2, -52, 12.6), (b2, MR_Y + 1.1, 12.6)][::-1])
        with k.at(0, -52):
            panel(k, b2, 9.6, [ogive(x, 3, 2.6, 7.4, 1.8, "door", n=6) for x in (0.0001 + 0, 5.1)][1:], 0.5, z=3)
    with k.use("floor"):
        k.flat(B(0, -61.0, 9.2, -51.9), 3.0)
        k.flat(B(9.2, -61.8, 11.0, MR_Y), 3.0)
    # roofs: steep one over the corner, lower one in the middle
    mansard(k, B(7.6, MR_Y + 1.0, MR_X - 0.1, -43.6), R_TOP + 0.5, 37.6, 2.15, crest=1.3)
    # steps in front, lion, lamp
    with k.use("step"), k.at(3.6, -67.0):
        k.stairs(7.2, 20, 0.15, 0.3)
    with k.use("step"), k.at(11.0, (MR_Y - 61.8) / 2, 0, yaw=0):
        w = MR_Y + 61.8
        with k.at(6.0, 0, 0, yaw=90):                                 # flight along the front, down towards +x
            k.stairs(w, 20, 0.15, 0.3)
    with k.use("trim"):
        k.box(3.2, 4.4, 2.1, 8.8, -64.8); k.box(3.45, 4.65, 0.2, 8.8, -64.8, 2.1, bottom=True)
        for i in range(4):
            k.box(3.2, 0.55, 2.1 + 0.3 * (i + 1) - 0.0, 8.8, -62.55 + 0.45 * i - 0.05)
        k.box(1.6, 1.6, 0.5, 9.4, -61.0, 3.0)
    with k.use("bronze"):
        k.box(1.5, 2.6, 0.18, 8.8, -64.9, 2.3)
        if k.lod < 2:
            seated_lion(k, 8.8, -64.9, 2.48)
    with k.at(9.4, -61.0, 3.5):
        stamp(k, candelabrum)
    k.flood(6, -72, 0.4, 260, (0, 1)); k.flood(16, -68, 0.4, 220, (0, 1)); k.flood(27, -66, 0.4, 260, (0, 1))
    k.lamp(3.5, -56, 9.0, 30)


def seated_lion(k, x, y, z):
    """Lion that sits upright and looks towards -y, 2.5 m high (Bela Markup, bronze; height from photograph 4, details guessed)."""
    c = [(0, 0.6, 0.45, 0.36, 0.42, 0.4), ("cap", 0, 0.5, 0.62, 0, -0.15, 1.35, 0.38, 0.33), (0, -0.28, 1.15, 0.29, 0.25, 0.42)]                    # rump, back, chest
    for s in (-1, 1):
        c += [(s * 0.33, 0.42, 0.42, 0.21, 0.46, 0.4), ("cap", s * 0.42, 0.25, 0.13, s * 0.44, -0.2, 0.1, 0.14, 0.12),                                 # hind leg
              ("cap", s * 0.23, -0.36, 1.1, s * 0.24, -0.5, 0.15, 0.17, 0.12), (s * 0.24, -0.62, 0.09, 0.13, 0.2, 0.1),                                # foreleg, paw
              (s * 0.23, -0.52, 2.15, 0.08, 0.06, 0.1), (s * 0.1, -0.7, 2.02, 0.075, 0.06, 0.05), (s * 0.2, -0.48, 1.36, 0.15, 0.15, 0.24)]          # ear, brow, mane on the chest
    for r, y0, n, w in ((0.31, -0.46, 9, 0.14), (0.36, -0.2, 9, 0.19)):                                                                                # mane: two rings of locks
        c += [(r * math.sin(t), y0, 1.8 + r * math.cos(t), w, 0.15, w * 1.15) for t in np.arange(n) * 2 * math.pi / n + 0.35]
    c += [(0, -0.3, 1.8, 0.3, 0.2, 0.33), (0, -0.55, 1.88, 0.22, 0.2, 0.25), ("cap", -0.05, -0.66, 1.79, -0.06, -0.77, 1.76, 0.13, 0.11), ("cap", 0.05, -0.66, 1.79, 0.06, -0.77, 1.76, 0.13, 0.11), (0, -0.52, 1.25, 0.16, 0.14, 0.3),     # head, muzzle
          ("cap", 0.1, 1.0, 0.12, 0.62, 0.75, 0.1, 0.07, 0.07), ("cap", 0.62, 0.75, 0.1, 0.66, 0.2, 0.1, 0.07, 0.12)]                                 # tail
    with k.at(x, y, z, scale=1.05):
        k.blobs(c, 0.045, 0.35, tris=2200)


def candelabrum(k):
    """Big iron lamp beside the entrance, 5.6 m high."""
    with k.use("iron"):
        k.lathe([(0.6, 0), (0.6, 0.25), (0.35, 0.6), (0.26, 1.2), (0.14, 1.5), (0.1, 3.4), (0.2, 3.5), (0.3, 3.8)], 8, crease=30)
        k.lathe([(0.52, 4.75), (0.2, 5.05), (0.05, 5.7), (0, 5.9)], 6, crease=20)
    with k.use("lamp"):
        k.lathe([(0.3, 3.8), (0.5, 4.75)], 6, crease=20)
    k.lamp(0, 0, 4.4, 22)


# ---- middle block on the river ------------------------------------------------------------------------------------------------------------

def loggia_bay(k, W, door=False):
    """One of the seven axes under the dome on the river."""
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.8, [(rect(s * 0.65, 1.3, 0.66, 0.85), 0.3, "shade") for s in (-1, 1)])
    trio = [rect(x, 10.35, 0.72, 2.05) for x in (-1.07, 0, 1.07)]
    facade(k, W, 2.8, MAIN - 0.1, [(p, 0.3, "glass") for p in trio], [arched(0, 5.0, 2.2, 3.6, n=8)])
    ground_tracery(k, 2.2, 5.0, 3.6)
    if k.lod == 0:
        with k.use("trim"):
            k.surround(rect(0, 10.35, 2.95, 2.05), 0.16, 0.08, sill=False)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.12, 0.2, 4.7, kind="string"); cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.1, 0.18, 10.1, kind="string"); cornice(k, [(-W / 2, -0.1), (W / 2, -0.1)], 0.12, 0.2, 2.7, kind="string")
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.25, 0.45, 13.1, kind="simple")
        with k.at(-W / 2 + 0.4, 0.05, MAIN - 0.05):
            stamp(k, balusters, round(W - 0.8, 2), 1.05, 0.34, 0.3, 0.0, True)
    arch = ogive(0, 20.5, W - 0.85, 2.85, 2.85, "open", n=8)          # loggia
    panel(k, W, 4.1, [arch], 0.7, x=-W / 2, z=20.5, back=0.7)
    with k.use("inner"):
        poly_face(k, B(-W / 2, 20.5, W / 2, 24.1).difference(arch[0]), 0.7, flip=True)
        with k.at(0, 3.4):
            win = ogive(0, 15.7, 3.0, 7.2, 1.9, n=6)
            panel(k, W, 24.1 - MAIN, [(win[0], "cut")] + ([rect(0, MAIN, 2.2, 1.95, "door")] if door else []), 0.3, x=-W / 2, z=MAIN)
            tracery(k, win, [arched(x, 15.75, 0.72, 4.1, n=6) for x in (-0.92, 0, 0.92)] + [round_(0, 21.1, 0.72, n=12)], 0, 0.2, 0.32, "inner")
        k.face([(-W / 2, 3.4, 24.1), (W / 2, 3.4, 24.1), (W / 2, 0.7, 24.1), (-W / 2, 0.7, 24.1)])
    with k.use("floor"):
        k.face([(-W / 2, 0, MAIN), (W / 2, 0, MAIN), (W / 2, 3.4, MAIN), (-W / 2, 3.4, MAIN)])
    hood(k, arch, 0.32, 0.16, "trim", foot=20.5)
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.25, 0.4, 24.2, kind="simple")
    lan = [ogive(x * 0.72, 24.75, 0.42, 1.8, 0.4, n=3) for x in (-2, -1, 0, 1, 2)]
    with k.at(0, 0, 0):
        w = W - 0.7
        t = Polygon([(-W / 2, 24.55), (W / 2, 24.55), (W / 2, 26.3), (w / 2, 26.3), (0, 30.6), (-w / 2, 26.3), (-W / 2, 26.3)])
        foil = quatrefoil(0, 28.1, 0.55, n=4)
        with k.use("stone"):
            poly_face(k, t.difference(shapely.union_all([foil] + [p[0] for p in lan])) if k.lod == 0 else t, 0); poly_face(k, t, 0.5, flip=True)
        for i, p in enumerate(lan):
            if k.lod == 0 or i == 2:
                fill(k, p, 0.18 if i != 2 else 0.4, "stone" if i != 2 else "shade")
        fill(k, (foil, ""), 0.3, "shade")
        with k.use("trim"):
            for s in (-1, 1):
                coping(k, (s * w / 2, 26.3), (0, 30.6), 0.18, 0.7, 0.22, 9, 0.19)
            with k.at(0, 0.2, 30.8):
                finial(k, 0.2, 1.2)
            hood(k, (quatrefoil(0, 28.1, 0.55, n=4).buffer(0.12), ""), 0.12, 0.08)
    with k.use("roof"):
        for s in (-1, 1):
            q = [(s * w / 2, 0.5, 26.3), (s * w / 2, 7.0, 26.3), (0, 7.0, 30.5), (0, 0.5, 30.5)]
            k.face(q if s > 0 else q[::-1])
    with k.at(0, 1.9, 24.0):
        stamp(k, lantern, 5.0)


def loggia_pier(k):
    with k.at(0, 0.35, MAIN):
        stamp(k, round_pier, 0.4, 7.0)
    if k.lod == 0:
        with k.at(0, -0.08, 20.75):
            stamp(k, figure, 1.7)
        with k.use("trim"), k.at(0, -0.1, 24.4):
            relief_pinnacle(k, 0.42, 4.7)


def middle_block(k):
    """The half x > 0 of the middle block without its middle axis."""
    W = 2 * MID_X / 7
    for i in range(1, 4):
        with k.at(i * W, MID_Y, 0, yaw=180):
            stamp(k, loggia_bay, round(W, 3), i == 3)
    for i in range(3):
        with k.at((i + 0.5) * W, MID_Y, 0, yaw=180):
            stamp(k, loggia_pier)
    with k.at(*TOWER, 0, yaw=180):
        river_tower(k)
    with k.use("stone"):
        k.prism(B(0, 38, 25.3, MID_Y - 4.2), TOP - 0.2, 26.3)
        k.prism(B(18.0, Y_WALK, 25.3, MID_Y - 0.75), 0, 27.0, top=False)
    with k.at(17.4, 45.0):                                           # slim turret beside the drum
        with k.use("stone"):
            k.box(2.6, 2.6, 5.0, 0, 0, 24.5)
        with k.use("roof"):
            k.pyramid(B(-1.3, -1.3, 1.3, 1.3), 7.6, 29.3)
    for x in (3.5, 13.0, 23.0):
        k.flood(x, 61.8, 0.5, 210, (0, -1))
    k.flood(21.75, 62.0, 0.6, 300, (0, -1))


def tower_face(k, balcony=True):
    """Lower part of a river tower, 6.4 m wide; the face is y = 0."""
    W = 6.4
    with k.use("plinth"), k.at(y=-0.13):
        facade(k, W, 0, 2.8, [(rect(0, 1.3, 0.7, 0.9), 0.3, "shade")])
    win = ogive(0, 14.9, 1.95, 5.6, 1.35, n=6)
    facade(k, W, 2.8, 27.7, [(rect(s * 0.45, 10.35, 0.72, 2.1), 0.3, "glass") for s in (-1, 1)] + [(win, 0.5, "glass")], [arched(0, 5.0, 2.0, 3.6, n=8)])
    ground_tracery(k, 2.0, 5.0, 3.6)
    with k.use("trim"):
        if k.lod == 0:
            k.surround(rect(0, 10.35, 1.65, 2.1), 0.14, 0.07, sill=False)
        for z in (2.7, 4.7, 10.1):
            cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.12, 0.2, z, kind="string")
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.25, 0.45, 13.1, kind="simple")
        corbels(k, W, 24.1, 0.35, 0.2, 0.24)
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.4, 0.55, 24.4, kind="simple")
        with k.at(0, -0.35, 24.95):
            gallery(k, W + 0.3, 8, 2.75)
    balcony_window(k, 3.5, 13.65, 19.3, 22.2, 1.25)


def tower_pier(k, d=1.25, top=26.5):
    """Corner buttress of a river tower."""
    if k.lod == 2:
        return
    with k.use("trim"):
        buttress(k, 0, 1.2, ((4.6, d), (10.4, d * 0.88), (13.5, d * 0.76), (23.8, d * 0.5)) if k.lod == 0 else ((13.5, d), (23.8, d * 0.5)))
        if k.lod == 0:
            k.box(1.45, d + 0.2, 2.8, 0, -d / 2 - 0.1)
            with k.at(0, -d * 0.88 - 0.1, 7.3):
                gablet(k, 1.2, 1.5, "carved", 0.1, 3); relief_pinnacle(k, 0.5, 4.3)
            with k.at(0, -d * 0.5 - 0.02, 14.2):
                relief_pinnacle(k, 0.55, 3.6)
            with k.at(0, -d * 0.5 + 0.02, 18.1):
                relief_pinnacle(k, 0.55, 5.2)
        k.box(1.2, 1.2, 4.0, 0, 0.3, 23.6)


def octagon_stage(k, a, z0, z1, win, mat="shade", every=1, head=0.5, sill=0.6):
    """Eight-sided storey: a = distance of the sides from the axis; win = width of its slim windows."""
    s = 2 * a * math.tan(math.pi / 8)
    for i in range(8):
        with k.at(yaw=45 * i), k.at(0, -a):
            if i % every == 0:
                op = ogive(0, z0 + sill, win, z1 - z0 - sill - head, win * 0.8, n=5)
                facade(k, s, z0, z1, [(op, 0.35, mat)])
                hood(k, op, 0.13, 0.1, "trim", foot=z1 - head - win * 1.3)
            else:
                k.wall(s, z1 - z0, x=-s / 2, z=z0)


def river_tower(k):
    """Tower beside the middle block; frame: axis of the tower, -y = river (the outer flank is -x)."""
    a = 3.2
    with k.at(0, -a - 1.1):
        stamp(k, tower_face)
    with k.at(-a - 1.1, 0, yaw=-90):
        stamp(k, tower_face)
    with k.use("stone"):
        b = a + 1.1
        for yaw in (90, 180):
            with k.at(yaw=yaw), k.at(0, -b):
                k.wall(2 * b, 9.0, x=-b, z=18.7)
        k.flat(B(-b, -b, b, b), 27.0)
        k.prism(B(-b, 3.0, -3.0, b), 0, 27.0, top=False)             # corner beside the outer face
    for x, y, yaw in ((-3.85, -b, 0), (3.85, -b, 0), (-b, -3.85, -90)):
        with k.at(x, y, yaw=yaw):
            stamp(k, tower_pier, 1.35)
    for y in (-3.4, 1.4):                                            # long buttresses on the outer flank
        with k.at(-b, y, yaw=-90), k.use("stone"):
            stamp(k, flank_buttress)
    for sx in (-1, 1):
        for sy in (-1, 1):
            with k.at(sx * 3.95, sy * 3.95):
                stamp(k, tower_corner)
            if k.lod < 2:                                            # inclined struts from the corner to the octagon
                with k.at(yaw=math.degrees(math.atan2(sx, -sy))):
                    with k.use("trim"):
                        slab_yz(k, 0, 0.5, [(2.6, 36.9), (5.4, 33.2), (5.4, 31.6), (4.6, 32.9), (3.6, 34.4), (2.6, 35.2)])
    with k.use("stone"):
        stamp(k, upper_tower)
    k.flood(0, -6.0, 28.2, 60, (0, 1)); k.flood(-6.0, 0, 28.2, 60, (1, 0)); k.flood(3.6, -3.6, 38.6, 26, (-1, 1)); k.flood(-3.6, -3.6, 38.6, 26, (1, 1))


def flank_buttress(k):
    """Sloping buttress with a passage beside the river towers."""
    if k.lod == 2:
        return
    p = Polygon([(0, 0), (4.4, 0), (4.4, 7.4), (3.4, 8.4), (0, 19.0)])
    slab_yz(k, 0, 1.2, p.difference(affinity.translate(ogive(0, 0, 1.9, 4.2, 1.1, n=6)[0], 2.0, 0)))
    with k.use("trim"):
        if k.lod == 0:
            k.beam((0, -4.5, 7.5), (0, -3.4, 8.6), 1.35, 0.18); k.beam((0, -3.4, 8.5), (0, 0, 19.2), 1.35, 0.18)
        with k.at(0, -3.9, 7.4):
            k.box(1.0, 0.9, 1.0)
            with k.at(0, 0, 1.0):
                pinnacle(k, 0.65, 3.2, 5, 0.25)


def tower_corner(k):
    """Pier with a tall pinnacle at a corner of the platform of a river tower."""
    with k.use("trim"):
        k.box(0.95, 0.95, 8.4, 0, 0, 27.0)
        if k.lod == 0:
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -0.48, 33.4):
                    gablet(k, 0.95, 1.2, "trim", 0.1, 2)
            k.box(1.2, 1.2, 0.3, 0, 0, 27.0); k.box(1.1, 1.1, 0.2, 0, 0, 31.2, bottom=True)
        with k.at(0, 0, 35.4):
            pinnacle(k, 0.8, 6.4, 7, 0.22)


def upper_tower(k):
    """The free part of a river tower from 27 m to its bronze figure at 67.5 m."""
    # stage with four tall windows
    a = 2.75
    s = 2 * a * math.tan(math.pi / 8)
    for i in range(8):
        with k.at(yaw=45 * i), k.at(0, -a):
            op = ogive(0, 28.4, 1.55 if i % 2 == 0 else 1.0, 6.2, 1.2, n=6)
            panel(k, s, 10.4, [(op[0], "cut")], x=-s / 2, z=27.0)
            lights = [ogive(q * 0.38, 28.45, 0.6, 4.6, 0.5, n=4) for q in (-1, 1)] + [quatrefoil(0, 33.65, 0.42, n=3)] if i % 2 == 0 else [ogive(0, 28.45, 0.8, 5.9, 0.9, n=4)]
            tracery(k, op, lights, 0, 0.3, 0.45, glass="shade")
            hood(k, op, 0.18, 0.12, "trim", foot=33.2)
    with k.use("trim"):
        cornice(k, ngon(8, a / math.cos(math.pi / 8)), 0.55, 0.7, 36.6, closed=True, kind="simple")
        k.flat(Polygon(ngon(8, 3.5)), 37.35)
    ring_rail(k, 3.35, 37.35, 0.95)
    # second stage
    octagon_stage(k, 2.35, 37.3, 42.0, 0.85, every=1, sill=1.0, head=0.8)
    with k.use("trim"):
        cornice(k, ngon(8, 2.35 / math.cos(math.pi / 8)), 0.55, 0.7, 41.9, closed=True, kind="simple")
        k.flat(Polygon(ngon(8, 3.05)), 42.65)
        for x, y in ngon(8, 2.95):
            with k.at(x, y, 37.3):
                k.box(0.36, 0.36, 2.4)
                if k.lod == 0:
                    with k.at(0, 0, 2.4):
                        pinnacle(k, 0.36, 3.2, 4, 0.25)
    ring_rail(k, 2.95, 42.65, 0.95)
    # third stage
    octagon_stage(k, 2.05, 42.6, 48.4, 0.6, every=2, sill=1.2, head=1.2)
    with k.use("trim"):
        for x, y in ngon(8, 2.55):
            with k.at(x, y, 42.65):
                k.box(0.34, 0.34, 2.0)
                if k.lod == 0:
                    with k.at(0, 0, 2.0):
                        pinnacle(k, 0.34, 3.0, 4, 0.25)
        cornice(k, ngon(8, 2.05 / math.cos(math.pi / 8)), 0.6, 0.9, 48.3, closed=True, kind="simple")
        k.flat(Polygon(ngon(8, 2.8)), 49.2)
    # arcade at the foot of the spire
    octagon_stage(k, 1.95, 49.2, 51.6, 0.55, every=1, sill=0.25, head=0.35)
    with k.use("trim"):
        for x, y in ngon(8, 2.35):
            with k.at(x, y, 49.2):
                k.box(0.28, 0.28, 2.3)
                with k.at(0, 0, 2.3):
                    if k.lod == 0:
                        pinnacle(k, 0.34, 2.0, 3, 0.2)
        k.prism(Polygon(ngon(8, 2.45)), 51.35, 51.6, bottom=True)
        with k.at(0, 0, 51.6):
            spire(k, 1.62, 13.2, 15, 0.26)
        k.lathe([(0.12, 64.2), (0.34, 64.7), (0.34, 64.9), (0, 65.0)], 6)
    with k.use("bronze"):
        k.statue(2.3, "standing", 0, 0, 64.9, tris=300)
        if k.lod < 2:
            k.cylinder(0.035, 4.0, 0.42, -0.1, 65.4, n=4)
    k.lamp(0, 0, 50.4, 6)


def ring_rail(k, r, z, h):
    """Balustrade round an eight-sided stage."""
    c = ngon(8, r)
    if k.lod == 2:
        return
    with k.use("trim"):
        for a, b in zip(c, c[1:] + c[:1]):
            with k.along(a, b, z) as L:
                stamp(k, balusters, round(L, 3), h, 0.42, 0.22, 0.0, True)


# ---- dome --------------------------------------------------------------------------------------------------------------------------------

DOME = [(12.0, 52.0), (12.02, 54.0), (12.05, 55.5), (11.95, 57.0), (11.7, 58.4), (11.3, 59.8), (10.84, 61.2), (10.24, 62.6), (9.46, 63.9), (8.55, 65.3), (7.45, 66.7), (6.2, 68.0), (4.75, 69.4), (3.96, 70.1), (3.2, 70.9), (2.6, 71.7)]
DRUM_A = 12.65                                                       # distance of the sixteen sides from the axis


def drum_bay(k):
    """One of the sixteen sides of the drum."""
    W = 2 * DRUM_A * math.tan(math.pi / 16)
    win = ogive(0, 31.1, 2.75, 10.4, 2.6, n=8)
    rose = round_(0, 45.4, 1.3, n=20)
    panel(k, W, 19.0, [(win[0], "cut"), (rose[0], "cut")], x=-W / 2, z=29.5)
    tracery(k, win, [ogive(x, 31.15, 0.72, h, 0.6, n=5) for x, h in ((-0.9, 7.2), (0, 7.2), (0.9, 7.2))] + [round_(-0.58, 39.15, 0.42, n=9), round_(0.58, 39.15, 0.42, n=9), round_(0, 40.15, 0.45, n=9)], 0, 0.52, 0.6, glass="bigglass", rims=False)
    hood(k, win, 0.38, 0.2, "trim", foot=31.1)
    tracery(k, rose, [quatrefoil(0, 45.4, 1.22, 8, 3)], 0, 0.36, 0.45, glass="bigglass", rims=False)
    hood(k, rose, 0.4, 0.16, "trim")
    with k.use("trim"):
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.2, 0.35, 43.4, kind="simple")
        corbels(k, W - 0.6, 47.45, 0.4, 0.2, 0.32, 0.5)
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.5, 0.75, 47.8, kind="simple")
        with k.at(0, -0.22, 48.55):
            gallery(k, W - 0.55, 5, 3.6, 0.45)
    with k.use("shade"):
        k.wall(W, 3.8, x=-W / 2, z=48.5) if k.lod < 2 else None


def drum_pier(k):
    """At a corner of the drum: pier with pinnacle, flying buttress, outer pier with pinnacle. Frame: axis of the dome, outwards = -y."""
    R = 12.9
    with k.use("trim"):
        with k.at(0, -R):
            buttress(k, 0, 0.95, ((40.0, 0.85), (47.6, 0.7), (52.3, 0.55)), 29.5, 0.6)
            k.box(0.95, 0.6, 3.6, 0, 0.0, 49.0)
            if k.lod == 0:
                with k.at(0, -0.6, 45.2):
                    relief_pinnacle(k, 0.42, 3.0)
            with k.at(0, -0.1, 52.5):
                pinnacle(k, 0.85, 4.5, 6, 0.3)
        slab_yz(k, 0, 0.6, Polygon([(R, 45.4), (17.5, 40.7), (17.5, 38.6), (16.9, 39.3), (15.8, 40.8), (14.6, 42.0), (R, 43.0)]))
        if k.lod == 0:
            k.beam((0, -R, 45.5), (0, -17.7, 40.6), 0.75, 0.16)
    with k.use("stone"):
        k.box(1.15, 2.6, 9.6, 0, -18.4, 29.6)
        k.box(1.3, 3.4, 8.0, 0, -18.4, 22.0)
    with k.use("trim"):
        if k.lod == 0:
            for z in (33.4, 36.6):
                k.box(1.3, 2.75, 0.2, 0, -18.4, z, bottom=True)
            for s in (-1, 1):
                with k.at(0, -18.4 + s * 1.3, 38.0, yaw=0 if s < 0 else 180):
                    gablet(k, 1.2, 1.6, "trim", 0.12, 3)
            with k.at(0, -19.7, 34.0):
                relief_pinnacle(k, 0.4, 3.4)
        slab_yz(k, 0, 1.15, [(17.1, 39.2), (19.7, 39.2), (18.9, 40.3), (17.5, 41.4), (17.1, 41.0)])
        with k.at(0, -18.5, 39.8):
            pinnacle(k, 0.8, 4.6, 6, 0.3)


def chapel(k):
    """Low ring round the drum between two outer piers."""
    a = 17.4
    W = 2 * a * math.tan(math.pi / 16) - 0.2
    with k.at(0, -a):
        op = ogive(0, 30.7, 1.7, 4.9, 1.4, n=6)
        with k.use("stone"):
            panel(k, W, 14.6, [(op[0], "cut")], x=-W / 2, z=22.0)
        tracery(k, op, [ogive(s * 0.42, 30.75, 0.62, 3.6, 0.5, n=4) for s in (-1, 1)] + [round_(0, 34.75, 0.3, n=8)], 0, 0.36, 0.42, glass="bigglass", rims=False)
        hood(k, op, 0.25, 0.14, "trim", foot=33.6)
        with k.use("trim"):
            cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.25, 0.4, 36.3, kind="simple")
        b = DRUM_A * math.tan(math.pi / 16)
        with k.use("lead"):
            k.face([(-W / 2, 0, 36.6), (W / 2, 0, 36.6), (b, a - DRUM_A, 37.9), (-b, a - DRUM_A, 37.9)])


def dome(k):
    """Drum with sixteen sides, gallery, dome with double ribs, lantern and gilded tip (95.7 m)."""
    with k.at(0, DOME_Y):
        if k.lod < 2:
            for a in k.ring(16, DRUM_A, -90):
                stamp(k, drum_bay)
            for i in range(16):
                with k.at(yaw=22.5 * (i + 0.5)):
                    stamp(k, drum_pier)
            for i in range(16):
                q = (22.5 * i) % 360                                  # 0 = towards Kossuth ter
                if min(q, 360 - q) > 30 and abs(q - 180) > 30:
                    with k.at(yaw=q):
                        stamp(k, chapel)
        with k.use("stone"):
            k.prism(ngon(16, 21.0), 22.0, 30.2)
        # the dome
        n = 48 if k.lod == 0 else 54 if k.lod == 1 else 46
        with k.use("domeroof"):
            k.lathe(DOME if k.lod < 2 else DOME[::3] + [DOME[-1]], n, crease=80)
        if k.lod < 2:
            P = np.array(DOME if k.lod == 0 else DOME[::3])
            with k.use("lead"):
                for i in range(16):
                    t = 2 * math.pi * (i + 0.5) / 16 - math.pi / 2
                    c, s = math.cos(t), math.sin(t)
                    path = np.column_stack([P[:, 0] * c, P[:, 0] * s, P[:, 1]])
                    k._strip(path, (-s, c, 0), 0.62, 0.2, center=(0, 0, 50))
                    if k.lod == 0:                                    # raised middle of the double rib
                        with k.use("green"):
                            k._strip(path, (-s, c, 0), 0.2, 0.34, center=(0, 0, 50))
            with k.use("dark"):                                       # small gablets below the lantern
                for a in k.ring(16, 5.95, -90):
                    with k.at(0, 0, 68.1):
                        if k.lod == 0:
                            k.prism([(-0.6, 0), (0.6, 0), (0.6, 1.3), (-0.6, 1.3)], 0, 1.0)
                            gablet(k, 1.35, 1.7, "dark", 0.1, 3)
                            for s in (-1, 1):
                                with k.at(s * 1.1, 0.1, 0.0):
                                    k.pyramid(ngon(4, 0.14), 2.3)
                        else:
                            k.pyramid([(-0.6, 0), (0.6, 0), (0.6, 1.2), (-0.6, 1.2)], 2.0)
                k.lathe([(2.65, 71.5), (2.95, 71.7), (2.95, 71.95), (2.5, 72.0)], 16, crease=20)
            cresting(k, ngon(16, 2.9), 71.95, 0.9, closed=True)
        with k.use("dark"):
            k.lathe([(2.5, 71.7), (1.75, 72.4), (1.65, 74.3), (2.15, 74.6), (2.15, 74.8)] if k.lod < 2 else [(2.5, 71.7), (1.8, 75), (1.4, 82), (0.6, 83)], 16 if k.lod < 2 else 12, crease=25)
            if k.lod < 2:
                k.prism(ngon(8, 1.2), 74.8, 81.4)
                k.flat(Polygon(ngon(8, 2.15)), 74.8)
                if k.lod == 0:
                    for x, y in ngon(8, 1.9):
                        k.box(0.2, 0.2, 2.6, x, y, 74.8)
                        with k.at(x, y, 77.4):
                            pinnacle(k, 0.24, 2.7, 3)
                    for i in range(8):
                        with k.at(yaw=45 * i), k.at(0, -1.15, 77.0):
                            gablet(k, 1.0, 1.9, "dark", 0.12, 3)
                    for x, y in ngon(8, 1.35):
                        with k.at(x, y, 79.2):
                            pinnacle(k, 0.2, 3.4, 3)
                k.lathe([(1.5, 77.3), (1.75, 77.45), (1.35, 77.6)], 8, crease=10)
            k.pyramid(ngon(8, 0.85), 8.4, 81.0)
        with k.use("lamp"):
            if k.lod == 0:
                for i in range(8):
                    with k.at(yaw=45 * i), k.at(0, -1.13):
                        poly_face(k, ogive(0, 75.1, 0.55, 2.0, 0.5, n=3)[0], 0)
        if k.lod == 0:
            with k.use("dark"):
                for x, y in ngon(8, 0.85):
                    _crockets(k, (x * 0.95, y * 0.95, 81.4), (x * 0.18, y * 0.18, 88.2), 8, 0.18, (x, y, 0.2))
        with k.use("gold"):
            if k.lod < 2:
                k.sphere(0.38, 0, 0, 89.1, 10); k.sphere(0.24, 0, 0, 92.8, 8)
                k.cylinder(0.07, 6.4, 0, 0, 89.2, n=5, r1=0.03)
                if k.lod == 0:
                    k.box(0.9, 0.06, 0.1, 0, 0, 94.4, bottom=True); k.box(0.1, 0.06, 1.0, 0, 0, 94.7)
            else:
                k.pyramid(ngon(4, 0.18), 6.6, 89.1)
        k.lamp(0, 0, 76.0, 8)
        for i in range(16):                                          # floodlights on the platform and on the gallery
            t = 2 * math.pi * i / 16
            c, s = math.cos(t), math.sin(t)
            if i % 2 == 0:
                k.flood(23.0 * c, 23.0 * s, 30.6, 130, (-c, -s)); k.flood(16.5 * c, 16.5 * s, 41.5, 60, (-c, -s))
            else:
                k.flood(24.0 * c, 24.0 * s, 47.0, 230, (-c, -s))


# ---- the two halls -----------------------------------------------------------------------------------------------------------------------

def hall_side(k):
    """One side of a hall between its corner towers, in the plane y = 0: three axes of 5.3 m."""
    W, b = 16.4, 5.3
    wins = [ogive(x, 24.8, 3.7, 6.3, 2.3, n=7) for x in (-b, 0, b)]
    panel(k, W, 35.3 - 20.0, [(w[0], "cut") for w in wins], x=-W / 2, z=20.0)
    for w, x in zip(wins, (-b, 0, b)):
        tracery(k, w, [arched(x + s * 1.16, 24.85, 0.98, 3.7, n=6) for s in (-1, 1)] + [ogive(x, 24.85, 1.0, 5.3, 0.7, n=5)] + [round_(x + s * 0.98, 29.15, 0.3, n=8) for s in (-1, 1)], 0, 0.42, 0.5, glass="bigglass", rims=False)
        hood(k, w, 0.36, 0.18, "trim", foot=28.0)
        with k.at(x):
            gal = [arched((i - 2) * 0.86, 33.0, 0.58, 1.75, n=5) for i in range(5)]
            with k.at(0, -0.02), k.use("shade"):
                if k.lod < 2:
                    for q in gal:
                        poly_face(k, q[0] if k.lod == 0 else q[0].simplify(0.2), 0 if k.lod == 0 else -0.05)
            if k.lod == 0:
                with k.use("trim"):
                    for i in range(6):
                        colonnette(k, (i - 2.5) * 0.86, -0.1, 33.0, 1.3, 0.09, 4)
                    k.box(4.7, 0.3, 0.3, 0, -0.15, 34.75, bottom=True)
            with k.at(0, 0, 35.3):
                crocketed_gable(k, 3.0, 3.9, "trefoil", 0.4, 5, base=0.8, tip=0.9)
                if k.lod < 2:
                    with k.use("trim"):
                        for s in (-1, 1):
                            with k.at(s * 1.62, 0.2):
                                pinnacle(k, 0.34, 3.0, 2)
    with k.use("trim"):
        corbels(k, W, 31.75, 0.35, 0.2, 0.26)
        cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.35, 0.6, 32.05, kind="simple"); cornice(k, [(-W / 2, 0), (W / 2, 0)], 0.25, 0.4, 35.0, kind="simple")
        for x in (-b / 2 - 0, b / 2):
            k.box(0.7, 0.45, 15.3, x, -0.22, 20.0)
            with k.at(x, 0.0, 35.3):
                pinnacle(k, 0.5, 4.2, 5)
        if k.lod < 2:
            k.box(W, 0.35, 0.9, 0, 0.17, 35.3)


def hall_tower(k):
    """Corner tower of a hall; frame: its axis, the outer sides look towards -y and -x; all four sides are alike above the roof."""
    a = 3.1
    for i in range(4):
        with k.at(yaw=90 * i), k.at(0, -a):
            lan = [ogive(x, 32.95, 0.62, 1.95, 0.5, n=4) for x in (-0.95, 0, 0.95)]
            if i in (1, 2):                                          # sides towards the hall
                with k.use("stone"):
                    k.wall(2 * a, 16.4, x=-a, z=20.0)
            else:
                facade(k, 2 * a, 20.0, 36.4, [(p, 0.3, "shade") for p in lan])
                with k.use("trim"):
                    cornice(k, [(-a, 0), (a, 0)], 0.2, 0.35, 32.4, kind="simple")
                    corbels(k, 2 * a, 35.85, 0.35, 0.24, 0.26)
                    for x in (-1.5, -0.5, 0.5, 1.5):
                        shield(k, x, 31.1, 0.8)
            with k.use("trim"):
                cornice(k, [(-a, 0), (a, 0)], 0.42, 0.55, 36.1, kind="simple")
            up = [ogive(s * 0.42, 37.4, 0.55, 2.2, 0.45, n=4) for s in (-1, 1)]
            with k.at(0, 0.15):
                w = 2.5
                if k.lod < 2:
                    with k.at(0, 0, 36.6):
                        crocketed_gable(k, w, 5.4, "", 0.5, 5, base=3.0, tip=0.9)
                    for p in up:
                        with k.use("shade"):
                            poly_face(k, p[0], -0.03 if k.lod == 0 else -0.07)
                        hood(k, p, 0.1, 0.08, "trim")
                    if k.lod == 0:
                        with k.use("shade"):
                            poly_face(k, quatrefoil(0, 40.45, 0.4, 3, 4, math.pi / 2), -0.03)
                with k.use("stone"):
                    k.wall(2 * a - 0.3, 2.0, x=-a + 0.15, z=36.6)
                    k.face([(-a, 0, 38.6), (a, 0, 38.6), (a, 1.0, 38.6), (-a, 1.0, 38.6)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            with k.at(sx * (a - 0.35), sy * (a - 0.35), 36.6), k.use("trim"):
                if k.lod < 2:
                    k.box(0.95, 0.95, 2.6)
                    with k.at(0, 0, 2.6):
                        pinnacle(k, 0.62, 3.2, 5, 0.2)
    with k.use("roof"):
        k.frustum(B(-1.95, -1.95, 1.95, 1.95), 9.8, 0.58, 38.5)
    if k.lod == 0:
        with k.use("green"), k.nocollide():
            for x in (-1.95, 1.95):
                for y in (-1.95, 1.95):
                    k.beam((x, y, 38.5), (x * 0.58, y * 0.58, 48.3), 0.2, 0.12, caps=False)
    with k.at(0, 0, 48.2):
        dark_spire(k, 1.08, 13.9, "green")


def hall(k):
    """Chamber of the deputies and hall of the upper house: two equal blocks with four corner towers."""
    with k.at(*HALL):
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -13.5):
                stamp(k, hall_side)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with k.at(sx * 11.2, sy * 11.2, 0, yaw={(-1, -1): 0, (1, -1): 90, (1, 1): 180, (-1, 1): 270}[sx, sy]):
                    stamp(k, hall_tower)                              # outer sides: -y and -x
        # crossing roofs
        for yaw in (0, 90):
            with k.at(yaw=yaw):
                A, bb, L, l = 7.75, 5.1, 13.0, 9.6                    # half widths and half lengths at the foot and at the top
                z0, z1 = 35.4, 45.4
                f = [(-A, -L), (A, -L), (A, L), (-A, L)]
                t = [(-bb, -l), (bb, -l), (bb, l), (-bb, l)]
                with k.use("roof"):
                    for i in range(4):
                        j = (i + 1) % 4
                        k.face([(*f[i], z0), (*f[j], z0), (*t[j], z1), (*t[i], z1)])
                if k.lod == 0:
                    with k.use("lead"), k.nocollide():
                        for i in range(4):
                            k.beam((*f[i], z0), (*t[i], z1), 0.25, 0.15, caps=False)
                with k.use("green"):
                    k.prism([(x * 1.05, y * 1.03) for x, y in t], z1, z1 + 1.0, bottom=k.lod == 0)
                cresting(k, [(x * 1.03, y * 1.02) for x, y in t], z1 + 1.0, 1.2, closed=True, posts=5.0)
        if k.lod < 2:
            with k.at(0, 0, 46.4):
                stamp(k, flagpole, 12.8, ("red", "white", "flaggreen"), flag=(3.4, 2.0))
        for i in range(4):
            q = math.radians(90 * i)
            c, s = math.cos(q), math.sin(q)
            for t in (-1, 1):
                k.flood(18.5 * c - t * 8 * s, 18.5 * s + t * 8 * c, 29.0, 105, (-c, -s))


# ---- roofs, courtyards, terrace -----------------------------------------------------------------------------------------------------------

def court_wall(k, L, h):
    """Plain wall of a courtyard with four rows of windows drawn as surfaces."""
    with k.use("stone"):
        k.wall(L, h, x=-L / 2)
    if k.lod == 2:
        return
    n = max(1, int(L / 3.6))
    with k.use("glass"):
        for i in range(n):
            x = (i + 0.5) * L / n - L / 2
            for z, w, t in ((1.2, 0.9, 2.2), (4.8, 1.2, 2.6), (10.2, 1.2, 2.0), (14.6, 1.3, 3.6)):
                k.mesh([(x - w / 2, -0.04, z), (x + w / 2, -0.04, z), (x + w / 2, -0.04, z + t), (x - w / 2, -0.04, z + t)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (w, 0), (w, t), (0, t)], aux=k.rng.random())


def roofs(k):
    """Roofs of the wings, the rooms between the dome and the halls and over the main stairs; courtyards."""
    halls = B(HALL[0] - 14, HALL[1] - 14, HALL[0] + 14, HALL[1] + 14)
    base = OUTLINE.difference(shapely.union_all(COURTS))
    with k.use("lead"):
        k.flat(base.difference(B(-1, MID_Y - 3.45, MID_X, MID_Y + 1)).difference(B(-1, MR_Y - 1, MR_X, MR_Y + 2)), TOP - 0.02)     # not through the loggia and the main entrance
    wing = B(24.0, Y_CITY + 1.0, X0 + 1.5, Y_RIVER - 1.0).difference(shapely.union_all([c.envelope.buffer(0.5, join_style="mitre") for c in COURTS[:3]]))
    mansard(k, wing.difference(HALL_FRONT), 22.0, 27.3, 2.2, crest=0.8)
    front = B(20.5, FP_Y1 - 1.0, FW_X - 1.0, Y_CITY + 3)
    mansard(k, front, 22.0, 27.3, 2.2, crest=0.8)
    mansard(k, B(12.0, 15.9, HALL[0] - 13, 27.3), 25.0, 32.4, 4.4, crest=1.4)
    if k.lod < 2:
        for x, y, w in ((29, 40, 2.4), (48, 40.2, 2.4), (74, 40, 2.4), (92, 38, 3.0), (44, 4.0, 2.4), (72, 4.4, 2.4), (90, 5.2, 3.0), (98, 25, 2.4), (26.5, -14, 2.4), (26.5, -28, 2.4), (30, 21.6, 1.8)):
            chimney(k, x, y, 27.3 if x != 30 else 32.4, w)
        with k.use("green"):
            k.hip_roof(B(79, 34.5, 99, 40.5), 1.5, 27.3); k.hip_roof(B(79, 3.0, 99, 8.8), 1.5, 27.3)
    for c in COURTS:
        p = orient(c)
        q = np.asarray(p.exterior.coords)[::-1]                      # clockwise: the walls look into the court
        for a, b in zip(q[:-1], q[1:]):
            with axis(k, a, b) as L:
                court_wall(k, L, TOP)
        with k.use("floor"):
            k.flat(p, 0.05)


def terrace(k):
    """Terrace on the river with its balustrade, the stairs to the quay and the lamps."""
    edge = [(133.2, 56.3), (133.2, 62.3), (92, 62.3), (92, 57), (STAIR_X[1] + 0.9, 57), None, (STAIR_X[0] - 0.9, 57), (30.6, 57), (30.6, 62.3), (0, 62.3)]
    i = edge.index(None)
    for run in (edge[:i], edge[i + 1:]):
        for a, b in zip(run[:-1], run[1:]):
            with k.along(a, b) as L:
                with k.use("terrace"):
                    k.wall(L, -QUAY + 1.5 - 0.35, z=QUAY - 1.5)
                with k.use("trim"):
                    k.box(L + 0.3, 0.45, 0.5, L / 2, -0.12, QUAY - 0.05)
                with k.use("coping"):
                    k.box(L + 0.3, 0.6, 0.3, L / 2, 0.02, -0.33, bottom=True)
                if k.lod < 2:
                    with k.at(0, 0.05), k.use("trim"):
                        stamp(k, balusters, round(L, 3), 1.1, 0.42, 0.34, 3.4)
    for x in (18.0, 25.6):                                           # rusticated piers of the wall below the towers
        with k.use("plinth"), k.at(x, 62.3, 0, yaw=180):
            buttress(k, 0, 1.9, ((-0.5, 0.5),), QUAY - 1.5)
    for x in (103.1, 107.65, 112.3, 116.9, 121.55, 126.05):
        with k.use("plinth"), k.at(x, 62.3, 0, yaw=180):
            buttress(k, 0, 1.9, ((-0.5, 0.5),), QUAY - 1.5)
    # great stairs
    xm, w = sum(STAIR_X) / 2, STAIR_X[1] - STAIR_X[0]
    n = 31
    with k.use("step"), k.at(xm, STAIR_Y[1], QUAY, yaw=180):
        k.stairs(w, n, -QUAY / n, (STAIR_Y[1] - STAIR_Y[0]) / n)
    with k.use("trim"):
        for x in (STAIR_X[0] - 0.45, STAIR_X[1] + 0.45):
            y0, y1 = STAIR_Y[0] - 0.2, STAIR_Y[1] + 0.6
            with k.at(x, y0, 0, yaw=180):
                slab_yz(k, 0, 0.9, [(0, QUAY - 1.5), (y1 - y0, QUAY - 1.5), (y1 - y0, QUAY + 1.0), (y1 - y0 - 0.9, QUAY + 1.05), (0.9, 1.1), (0, 1.1)])
    if k.lod < 2:                                                    # iron fence across the stairs
        with k.along((STAIR_X[1], 56.8), (STAIR_X[0], 56.8)) as L, k.at(L / 2, 0, 0):
            rails(k, L, 0.0, 1.25, 0.0)
    # stairs at the end of the terrace
    with k.use("step"), k.at(133.2 + 9.3, 58.9, QUAY, yaw=90):
        k.stairs(5.0, n, -QUAY / n, 9.3 / n)
    with k.use("trim"):
        for y in (56.2, 61.6):
            with k.at(133.2, y, 0, yaw=90):
                slab_yz(k, 0, 0.7, [(0, QUAY - 1.5), (9.9, QUAY - 1.5), (9.9, QUAY + 0.9), (0, 1.0)])
    for x, y in ((7.5, 62.35), (29.4, 62.35), (40.9, 57.05), (STAIR_X[0] - 0.45, 57.0), (STAIR_X[1] + 0.45, 57.0), (91.0, 57.05), (112.0, 62.35)):
        with k.at(x, y, 1.1):
            stamp(k, street_lamp, 3.3)
    # floodlights that light the river front from the terrace
    for x in (37, 49, 74, 85, 97):
        k.flood(x, 54.0, 0.4, 190, (0, -1))
    for x in np.arange(33.5, 102, 10.6):
        k.flood(x, 46.4, 14.4, 30, (0, -1))
    for x in (105.3, 114.6, 124):
        k.flood(x, 61.6, 0.5, 230, (0, -1))
    for x in (12, 40, 60, 80, 105, 125):
        k.flood(x, 73, QUAY + 0.5, 95, (0, -1))


def floors(k):
    """The ground inside the cut: terrace, gate passages, entrance halls."""
    with k.use("floor"):
        k.flat(shapely.union_all([OUTLINE.buffer(-0.5, join_style="mitre"), TERRACE, B(0, 40, 3, 62.3)]).difference(shapely.union_all(COURTS)), 0.0)


def side(k):
    """Everything that lies at x > 0."""
    river_wing(k)
    city_wing(k)
    end_pavilion(k)
    front_pavilion(k)
    main_entrance(k)
    middle_block(k)
    hall(k)
    roofs(k)
    terrace(k)
    floors(k)
    for x in (43, 56, 69, 82, 95):                                   # city side, from the flower beds
        k.flood(x, -11.5, 0.4, 210, (0, 1)); k.flood(x, -2.2, 14.4, 30, (0, 1))
    for y in (-33, -24, -15):
        k.flood(42.5, y, 0.4, 150, (-1, 0))
    for y in (-50, -42):
        k.flood(48, y, 0.4, 170, (-1, 0))
    for x in (105, 114.6, 124):
        k.flood(x, -19.5, 0.4, 210, (0, 1))
    for y in (-6, 5, 37, 48):
        k.flood(136.5, y, 0.4, 200, (-1, 0))
    k.flood(143, 21.9, 0.4, 300, (-1, 0))
    wash(k)


def wash(k):
    """Wide floodlights that stand for the hundreds of small ones on ledges, roofs and the quay (photo 12: the whole building glows evenly, up to the tips of the towers).
    They hang in the air, so nothing of them is visible; the power gives about 1 on the river front, half of it on the square and on the ends."""
    for x in (12.5, 37.5, 62.5, 87.5, 112.5):
        k.flood(x, 108, 24, 640, (0, -1))
        k.flood(x, -104, 24, 330, (0, 1))
    k.flood(190, 22, 24, 700, (-1, 0))
    k.flood(52, 82, 52, 520, (-0.86, -0.5)); k.flood(48, -34, 60, 420, (-0.66, 0.75))      # dome and river towers
    k.flood(7, 92, 58, 420, (0, -1))


def axis_roofs(k, **kw):
    """Roofs that lie across the axis: over the main stairs and behind the loggia on the river."""
    mansard(k, B(-8.0, FP_Y1 - 1.0, 8.0, Y_CITY + 4), 22.0, 33.0, 5.0, **kw)
    mansard(k, B(-MID_X - 0.8, 40.5, MID_X + 0.8, MID_Y - 3.0), 26.3, 30.8, 2.6)


def centre(k):
    """What lies on the axis of symmetry."""
    dome(k)
    axis_roofs(k)
    with k.at(0, MR_Y):
        stamp(k, risalit_bay, 5.1, "arms")
    with k.use("inner"), k.at(0, -52):
        panel(k, 2.6, 9.6, [ogive(0, 3, 2.4, 7.4, 1.8, "door", n=6)], 0.5, x=-1.3, z=3)
    W = 2 * MID_X / 7
    with k.at(0, MID_Y, 0, yaw=180):
        stamp(k, loggia_bay, round(W, 3), True)
    # roof between the two steep corners of the main entrance
    y0, y1, z0, z1 = MR_Y + 2.0, -43.6, R_TOP + 0.5, 35.4
    with k.use("roof"):
        k.face([(-9, y0, z0), (9, y0, z0), (9, y0 + 3.6, z1), (-9, y0 + 3.6, z1)]); k.face([(9, y1, z0), (-9, y1, z0), (-9, y1 - 3.6, z1), (9, y1 - 3.6, z1)])
    with k.use("lead"):
        k.flat(B(-9, y0 + 3.6, 9, y1 - 3.6), z1)
    cresting(k, [(-8.5, y0 + 3.6), (8.5, y0 + 3.6)], z1, 1.2, posts=3.0)
    for x, c, yaw in ((-11.0, ("sky", "yellow", "sky"), 205), (11.0, ("red", "white", "flaggreen"), 205)):     # flags at the balconies
        if k.lod < 2:
            with k.at(x, MR_Y - 1.2, 13.8, pitch=55):
                flagpole(k, 6.0, c, (2.6, 1.5))


def far(k):
    """Level 2, the half x > 0: masses, roofs and dark rows for the windows. Stays below 4000 triangles for the whole building."""
    base = OUTLINE.difference(shapely.union_all(COURTS))
    with k.use("stone"):
        c = np.asarray(orient(OUTLINE).exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if max(abs(a[0]), abs(b[0])) < 1e-6:
                continue
            with k.along(a, b) as L:
                high = R_TOP if a[1] < -53 and b[1] < -53 and max(a[0], b[0]) < 15 else 26.3 if min(a[1], b[1]) > 50 and max(a[0], b[0]) < 26 else TOP + 1.2
                k.wall(L, high)
                n = max(1, round(L / 5.2))
                if L < 3:
                    continue
                river = abs(a[1] - Y_RIVER) < 0.1 and abs(b[1] - Y_RIVER) < 0.1
                with k.use("shade"):
                    for i in range(n):
                        x, w = (i + 0.5) * L / n, L / n
                        if river:
                            k.face([(x - w * 0.4, -0.08, WALK), (x + w * 0.4, -0.08, WALK), (x + w * 0.4, -0.08, 9.6), (x, -0.08, 11.6), (x - w * 0.4, -0.08, 9.6)])
                with k.use("glass"):
                    for i in range(n):
                        x, w = (i + 0.5) * L / n, L / n
                        for z0, z1, f in ((SILL, 18.9, 0.31), (10.3, 12.3, 0.22), (4.6, 8.2, 0.22)):
                            if river and z1 < 13:
                                continue
                            k.mesh([(x - w * f, -0.08, z0), (x + w * f, -0.08, z0), (x + w * f, -0.08, z1), (x - w * f, -0.08, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (2 * w * f, 0), (2 * w * f, z1 - z0), (0, z1 - z0)], aux=k.rng.random())
        with k.use("trim"):
            for (a, b), step, z, h in ((((102, Y_RIVER), (30, Y_RIVER)), 5.3, TOP + 1, 3.6), (((36, Y_CITY), (102, Y_CITY)), 5.5, TOP + 1, 3.6), (((X0, YP0), (X1, YP0)), 4.8, TOP + 1, 5.5), (((X1, YP1), (X0, YP1)), 4.8, TOP + 1, 5.5),
                                       (((X1, YP0), (X1, YP1)), 5.0, TOP + 1, 5.5), (((14, FP_Y0), (FP_X, FP_Y0)), 4.6, TOP + 1, 5), (((FP_X, FP_Y0), (FP_X, FP_Y1)), 5.1, TOP + 1, 5)):
                with k.along(a, b) as L:
                    n = round(L / step)
                    for i in range(n + 1):
                        with k.at(L * i / n, 0.3):
                            k.pyramid([(-0.4, -0.3), (0.4, -0.3), (0, 0.4)], h, z)
    gab = [((RIVER[i + 1], Y_RIVER), (RIVER[i], Y_RIVER), 28.9) for i in RIVER_GABLE] + [((CITY[i], Y_CITY), (CITY[i + 1], Y_CITY), 28.9) for i in CITY_GABLE]
    gab += [((x, YP0), (x + 4.6, YP0), 29.8) for x in (X0, X1 - 4.6)] + [((x + 4.6, YP1), (x, YP1), 29.8) for x in (X0, X1 - 4.6)] + [((X1, y), (X1, y + 4.6), 29.8) for y in (YP0, YP1 - 4.6)]
    W = 2 * MID_X / 7
    gab += [(((i + 0.5) * W, MID_Y), ((i - 0.5) * W, MID_Y), 30.8) for i in (1, 2, 3)] + [((RIS_X, RIS_Y0), (RIS_X, RIS_Y1), 37.0), ((2.6, MR_Y), (7.6, MR_Y), 33.0), ((7.9, MR_Y), (14.0, MR_Y), 32.7)]
    for a, b, z in gab:
        with k.along(a, b) as L, k.use("stone"):
            z0 = 26.2 if z in (30.8, 33.0, 32.7) else TOP + 1.1
            k.face([(0, 0, z0), (L, 0, z0), (L / 2, 0, z)]); k.face([(L, 0.6, z0), (0, 0.6, z0), (L / 2, 0.6, z)])
        if z < 29.5 or z == 37.0:
            with k.along(a, b) as L, k.use("roof"):
                k.face([(L, 0.6, z0), (L, 7, z0), (L / 2, 7, z - 0.4), (L / 2, 0.6, z - 0.4)]); k.face([(0, 7, z0), (0, 0.6, z0), (L / 2, 0.6, z - 0.4), (L / 2, 7, z - 0.4)])
    for B0, skip, face in ((RIVER, RIVER_GABLE, lambda a, b: ((b, Y_RIVER), (a, Y_RIVER))), (CITY, CITY_GABLE, lambda a, b: ((a, Y_CITY), (b, Y_CITY)))):
        for i in range(len(B0) - 1):
            if i not in skip:
                with axis(k, *face(B0[i], B0[i + 1])):
                    tent(k, 4.6)
    y = np.linspace(FP_Y1, -5.06, 7)
    for i in range(6):
        with axis(k, (FW_X, y[i]), (FW_X, y[i + 1])):
            tent(k, 4.6)
    with k.use("lead"):
        k.flat(base, TOP)
    roofs_far(k)
    # sloping buttresses on the river
    with k.use("stone"):
        for x in np.linspace(X0 + 0.5, X1 - 0.5, 6):
            with k.at(x, YP1, 0, yaw=180):
                slab_yz(k, 0, 1.2, [(0, 0), (5.2, 0), (5.2, 8.6), (0, 15.8)])
    # halls
    with k.at(*HALL):
        with k.use("stone"):
            k.prism(B(-13.5, -13.5, 13.5, 13.5), 20, 36.2)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.prism(B(sx * 11.2 - 3.1, sy * 11.2 - 3.1, sx * 11.2 + 3.1, sy * 11.2 + 3.1), 20, 39.0)
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -13.6):
                with k.use("shade"):
                    for x in (-5.3, 0, 5.3):
                        k.face([(x - 1.7, 0, 24.8), (x + 1.7, 0, 24.8), (x + 1.7, 0, 29), (x, 0, 31), (x - 1.7, 0, 29)])
                with k.use("stone"):
                    for x in (-5.3, 0, 5.3):
                        k.face([(x - 1.6, 0.1, 36.2), (x + 1.6, 0.1, 36.2), (x, 0.1, 39.6)]); k.face([(x + 1.6, 0.4, 36.2), (x - 1.6, 0.4, 36.2), (x, 0.4, 39.6)])
        for sx in (-1, 1):
            for sy in (-1, 1):
                with k.at(sx * 11.2, sy * 11.2):
                    with k.use("stone"):
                        for tx in (-1, 1):
                            for ty in (-1, 1):
                                k.pyramid([(tx * 2.7 - 0.5, ty * 2.7 - 0.5), (tx * 2.7 + 0.5, ty * 2.7 - 0.5), (tx * 2.7, ty * 2.7 + 0.5)], 3.6, 39.0)
                    with k.use("roof"):
                        k.frustum(B(-1.95, -1.95, 1.95, 1.95), 9.8, 0.58, 38.5, top=False)
                    with k.at(0, 0, 48.3):
                        dark_spire(k, 1.05, 13.6, "green")
        for yaw in (0, 90):
            with k.at(yaw=yaw):
                f, t = [(-7.75, -13), (7.75, -13), (7.75, 13), (-7.75, 13)], [(-5.1, -9.6), (5.1, -9.6), (5.1, 9.6), (-5.1, 9.6)]
                with k.use("roof"):
                    for i in range(4):
                        j = (i + 1) % 4
                        k.face([(*f[i], 35.4), (*f[j], 35.4), (*t[j], 45.4), (*t[i], 45.4)])
                with k.use("green"):
                    k.prism(t, 45.4, 46.6)
    # river tower
    with k.at(*TOWER, 0, yaw=180):
        with k.use("stone"):
            k.prism(B(-4.4, -4.4, 4.4, 4.4), 0, 27.6)
            for r, z0, z1 in ((2.95, 27.6, 37.6), (2.5, 37.6, 42.7), (2.2, 42.7, 51.4)):
                k.prism(ngon(8, r), z0, z1)
            with k.at(0, 0, 51.4):
                k.pyramid(ngon(8, 1.75), 15.5)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.prism(B(sx * 3.95 - 0.5, sy * 3.95 - 0.5, sx * 3.95 + 0.5, sy * 3.95 + 0.5), 27.6, 35.5, top=False); k.pyramid(B(sx * 3.95 - 0.5, sy * 3.95 - 0.5, sx * 3.95 + 0.5, sy * 3.95 + 0.5), 6.2, 35.5)
            for x, y in ngon(4, 3.0):
                k.pyramid([(x - 0.4, y - 0.4), (x + 0.4, y - 0.4), (x, y + 0.4)], 9.0, 37.6)
        with k.use("shade"):
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -2.8):
                    k.face([(-0.7, 0, 28.6), (0.7, 0, 28.6), (0.7, 0, 34), (-0.7, 0, 34)])
            for x in (0,):
                k.face([(x - 0.9, -4.5, 14.9), (x + 0.9, -4.5, 14.9), (x + 0.9, -4.5, 20.2), (x - 0.9, -4.5, 20.2)])
    # loggia
    with k.use("shade"):
        for i in (1, 2, 3):
            with k.at(i * W, MID_Y, 0, yaw=180):
                k.face([(-2.0, -0.1, 14.6), (2.0, -0.1, 14.6), (2.0, -0.1, 21.2), (0, -0.1, 23.2), (-2.0, -0.1, 21.2)])
        for x in (5.1,):
            k.face([(x - 1.9, MR_Y - 0.1, 3), (x + 1.9, MR_Y - 0.1, 3), (x + 1.9, MR_Y - 0.1, 10), (x, MR_Y - 0.1, 12), (x - 1.9, MR_Y - 0.1, 10)])
    with k.use("step"):
        k.face([(0, -67, 0), (10.4, -67, 0), (10.4, -61, 3), (0, -61, 3)]); k.face([(10.4, -61, 3), (0, -61, 3), (0, MR_Y, 3), (10.4, MR_Y, 3)][::-1])
    # terrace
    with k.use("terrace"):
        E0 = [(133.2, 40), (133.2, 62.3), (92, 62.3), (92, 57), (30.6, 57), (30.6, 62.3), (0, 62.3)]
        for a, b in zip(E0[:-1], E0[1:]):
            with k.along(a, b) as L:
                k.wall(L, -QUAY + 2.5, z=QUAY - 1.5); k.face([(L, 0.3, 0), (0, 0.3, 0), (0, 0.3, 1.0), (L, 0.3, 1.0)])
    with k.use("step"), k.at(sum(STAIR_X) / 2, STAIR_Y[1], QUAY, yaw=180):
        k.stairs(STAIR_X[1] - STAIR_X[0], 31, -QUAY / 31, 11.4 / 31)
    floors(k)


def roofs_far(k):
    mansard(k, B(24.0, Y_CITY + 1.0, X0 + 1.5, Y_RIVER - 1.0).difference(shapely.union_all([c.envelope.buffer(0.5, join_style="mitre") for c in COURTS[:3]] + [HALL_FRONT])), 22.0, 27.3, 2.2, gutter=0)
    mansard(k, B(20.5, FP_Y1 - 1.0, FW_X - 1.0, Y_CITY + 3), 22.0, 27.3, 2.2, gutter=0)
    mansard(k, B(12.0, 15.9, HALL[0] - 13, 27.3), 25.0, 32.4, 4.4, gutter=0)
    mansard(k, B(X0, YP0, X1, YP1).buffer(-0.9, join_style="mitre").difference(B(80, 11.8, 114.7, 31.9)), 22.4, 31.6, 3.2)
    mansard(k, B(FP_X - 7.0, FP_Y0 + 0.9, FP_X - 0.9, FP_Y1 - 0.9), 22.4, 32.6, 2.1)
    mansard(k, B(8.0, FP_Y0 + 0.9, FP_X - 4.0, FP_Y1 - 0.9), 22.4, 30.6, 3.0)
    mansard(k, B(7.6, MR_Y + 1.0, MR_X - 0.1, -43.6), R_TOP + 0.1, 37.6, 2.15)
    with k.use("stone"):
        k.prism(B(0, 38, 25.0, MID_Y - 0.6), TOP - 0.2, 26.3); k.box(MR_X - 6.5, 14, 4.8, (MR_X + 6.5) / 2, -47, TOP - 0.5)
    ym = (RIS_Y0 + RIS_Y1) / 2
    with k.use("roof"):
        k.face([(RIS_X, ym + 6.5, 23.1), (117, ym + 6.5, 23.1), (119.8, ym, 36.2), (RIS_X, ym, 36.2)]); k.face([(117, ym - 6.5, 23.1), (RIS_X, ym - 6.5, 23.1), (RIS_X, ym, 36.2), (119.8, ym, 36.2)])
    for x in (105.5, 123.7):
        for y in (-7.45, 51.6):
            with k.at(x, y):
                corner_tower(k)
    with k.at(33.4, -2.85):
        with k.use("roof"):
            k.frustum(B(-2.4, -2.4, 2.4, 2.4), 10.7, 0.45, TOP + 0.6)
        with k.at(0, 0, 33.2):
            dark_spire(k, 1.0, 7.6)


def far_centre(k):
    dome(k)
    axis_roofs(k, gutter=0)
    with k.at(0, DOME_Y):
        with k.use("stone"):
            k.prism(ngon(16, 12.9), 30.0, 52.4)
            for x, y in ngon(16, 13.3):
                k.pyramid([(x - 0.5, y - 0.4), (x + 0.5, y - 0.4), (x, y + 0.5)], 4.6, 52.2)
            for i in range(16):
                with k.at(yaw=22.5 * (i + 0.5)):
                    k.box(1.3, 2.6, 17.4, 0, -18.4, 22.0); k.pyramid([(-0.6, -18.9), (0.6, -18.9), (0, -17.8)], 4.8, 39.3)
                    q = [(12.9, 45.4), (17.6, 40.7), (17.6, 38.8), (12.9, 43.0)]
                    k.face([(0, -a, b) for a, b in q]); k.face([(0, -a, b) for a, b in q[::-1]])
        with k.use("shade"):
            for a in k.ring(16, DRUM_A + 0.1, -90):
                k.face([(-1.25, 0, 31.2), (1.25, 0, 31.2), (1.25, 0, 39), (0, 0, 41.2), (-1.25, 0, 39)]); k.face([(-0.9, 0, 44.5), (0.9, 0, 44.5), (0.9, 0, 46.3), (-0.9, 0, 46.3)]); k.face([(-2.1, 0, 49), (2.1, 0, 49), (2.1, 0, 51), (-2.1, 0, 51)])
    with k.use("shade"):
        k.face([(-1.9, MR_Y - 0.1, 3), (1.9, MR_Y - 0.1, 3), (1.9, MR_Y - 0.1, 10), (0, MR_Y - 0.1, 12), (-1.9, MR_Y - 0.1, 10)])
        with k.at(0, MID_Y, 0, yaw=180):
            k.face([(-2.0, -0.1, 14.6), (2.0, -0.1, 14.6), (2.0, -0.1, 21.2), (0, -0.1, 23.2), (-2.0, -0.1, 21.2)])
    with k.use("stone"):
        with k.at(0, MID_Y, 0, yaw=180):
            k.face([(-2.5, 0, 26.2), (2.5, 0, 26.2), (0, 0, 30.8)])
        k.face([(-2.5, MR_Y, R_TOP), (2.5, MR_Y, R_TOP), (0, MR_Y, 33.4)])
    y0, y1, z0, z1 = MR_Y + 2.0, -43.6, R_TOP + 0.1, 35.4
    with k.use("roof"):
        k.face([(-9, y0, z0), (9, y0, z0), (9, y0 + 3.6, z1), (-9, y0 + 3.6, z1)]); k.face([(9, y1, z0), (-9, y1, z0), (-9, y1 - 3.6, z1), (9, y1 - 3.6, z1)])
    with k.use("lead"):
        k.flat(B(-9, y0 + 3.6, 9, y1 - 3.6), z1)


def build(k):
    materials(k)
    k.mat = k.names["stone"]
    for _ in k.mirrored("x"):
        (far if k.lod == 2 else side)(k)
    (far_centre if k.lod == 2 else centre)(k)


def full(half):
    """The whole plan from its half x > 0."""
    return shapely.union_all([half, affinity.scale(half, -1, 1, origin=(0, 0)), B(-0.5, half.bounds[1], 0.5, half.bounds[3])])


def ground_plan():
    """-> (cut, pads): where the model brings its own floor; where the square and the quay are levelled."""
    stairs = B(STAIR_X[0] - 0.9, 56, STAIR_X[1] + 0.9, STAIR_Y[1] + 0.2)
    cut = full(shapely.union_all([OUTLINE.buffer(-0.45, join_style="mitre"), TERRACE.buffer(-0.05), stairs, B(133.0, 56.0, 142.6, 61.9)])).buffer(0.02, join_style="mitre").simplify(0.05)
    city = Polygon([(-150, -78), (150, -78), (150, 40), (134, 56), (133, 40), (20, 30), (-20, 30), (-133, 40), (-134, 56), (-150, 40)])
    quay = Polygon([(-146, 60), (146, 60), (146, 72.3), (-146, 72.3)])
    G = Ground(E, N, FRONT, GROUND)                                   # the terrain falls by up to 1.7 m to the south and lies half a metre lower on the quay: no steps at the edges
    pads = [(list(city.exterior.coords)[:-1], -PAVEMENT), (list(quay.exterior.coords)[:-1], QUAY - PAVEMENT)]
    pads += G.apron([(-150, 40), (-150, -78), (150, -78)], -PAVEMENT, 12, step=12) + G.apron([(146, 64), (146, 72.3), (-146, 72.3), (-146, 64)], QUAY - PAVEMENT, 12, step=12)
    return [list(cut.exterior.coords)[:-1]], pads


VIEWS = {"river": ((0, 477, 0.5), (0, 0, 46.5), 15.2), "roof": ((-155.4, -134.7, 26.4), (-96.0, -54.3, 27.2), 50.2), "front": ((-30, -120, 1.7), (-8, -50, 20), 52), "walk": ((66, 74, -2.8), (56, 40, 12), 65),
         "end": ((190, 100, 22), (118, 22, 16), 40), "air": ((150, -190, 120), (0, 0, 20), 50)}


def main(argv):
    if argv[:1] == ["preview"]:
        names = argv[3].split(",") if len(argv) > 3 else list(VIEWS)
        size = tuple(int(q) for q in argv[4].split("x")) if len(argv) > 4 else (640, 426)
        preview(build, argv[1], [VIEWS[q] for q in names], size, lod=int(argv[2]) if len(argv) > 2 else 0, sun=(120, 40) if "river" not in names else (290, 35), night="night" in argv)
        return
    cut, pads = ground_plan()
    write("parliament", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r3199085"], cut=cut, pads=pads,
           info={"name": "Hungarian Parliament", "local": "Országház", "year": 1904, "by": "Imre Steindl"})


if __name__ == "__main__":
    main(sys.argv[1:])
