"""Gerbeaud house, Vörösmarty tér 7-8 (József Hild and Antal Gottgeb, 1860s; the front of today with columns, cartouches and attic is a work of about 1910).

Sources: outline from the map (r11897). Levels and axes measured on the photographs of Globetrotter19 of 2 December 2019 (front 01, east side with the fountain 02, corner 05), of 12 June 2026
(whole front, 04) and on one by Bjoertvedt (2015, 11); scale from the length of the sides in the map. Roof and yards from the aerial photographs of 2016 and 2025.
The awning over the terrace stands as in the summer of 2026 (04).
Guessed: the west side towards Dorottya utca (no photograph: like the east side), the walls of the yards, the height of the glass roof over the west yard.
The names of the café and of the house in gold letters are in pipeline/places_own.json.

Frame: front towards the square looks to -y. The east side runs back at 112 degrees.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

E, N, FRONT = 755.9, -88.9, 149.0
A, B, C, D, F, G = np.array([(-33.31, 14.59), (-31.07, -16.67), (26.25, -16.53), (37.1, 9.85), (3.57, 23.73), (3.96, 16.71)])
SIDES = {"west": (A, B), "front": (B, C), "east": (C, D)}
YARD_W = [(-16.0, 8.9), (-2.9, 10.0), (-2.1, 0.6), (-15.2, -0.6)]
YARD_E = [(14.2, 14.0), (20.6, 10.8), (15.3, -0.7), (8.3, -0.1)]
BAY, END = 6.1, 3.0                                                 # width of the corner bays and of the bays at the north ends
MID, HALF = 28.66, 8.6                                              # centre block: middle and half width along the front
AX = 3.03                                                           # its axes
OUT = {"bay": 0.15, "mid": 0.5, "end": 0.2}
LOW = 1.15                                                          # how far its ground floor stands out
SHOP, STR, TOP, CROWN, PAR = 7.7, 16.8, 20.7, 22.9, 26.2            # string courses, foot of the attic, parapet
CAP = 16.35                                                         # top of the giant columns


def materials(k):
    k.material("plaster", "#dbd6ca", rough=v.PAINT, vary=0.05)
    k.material("trim", "#e0dcd1", rough=v.PAINT, vary=0.05)
    k.material("carved", "#d3cdc0", rough=v.PAINT, vary=0.12)
    k.material("stone", "#d9d4c8", rough=v.PAINT, pattern="ashlar", size=(1.7, 0.62), line=0.03, color2="#aaa497", vary=0.05)
    relief = dict(rough=v.PAINT, pattern="carved", vary=0.06)
    k.material("scrolls", "#dcd6c9", motif="scroll", size=(1.05, 1.0), color2="#938b7d", **relief)
    k.material("garlands", "#ded9cd", motif="garland", size=(1.5, 1.0), color2="#a29a8c", **relief)
    k.material("meander", "#dcd6c9", motif="key", size=(1.1, 1.0), color2="#9a9284", **relief)
    k.material("teeth", "#ddd8cc", motif="teeth", size=(1.1, 1.0), color2="#6d665a", **relief)
    k.material("ovals", "#ddd8cc", motif="braid", size=(0.95, 1.0), color2="#3c3630", strength=1.3, **relief)
    k.material("leafage", "#dcd6c9", motif="leaves", size=(0.5, 1.0), color2="#8d8577", **relief)
    k.material("marble", "#624942", rough=0.35, vary=0.14)
    k.material("plinth", "#2f302f", rough=0.4, vary=0.1)
    k.material("glass", "#39434b", rough=0.1, kind="window", pattern="panes", size=(0.62, 1.55), color2="#e6e4dd", line=0.075, lit=0.35)
    k.material("shop", "#2a2624", rough=0.1, kind="window", pattern="panes", size=(0.78, 1.6), color2="#a8843f", line=0.05, lit=1.0)
    k.material("brass", "#b48d45", rough=0.38, metal=0.75, vary=0.06)
    k.material("door", "#5a3320", rough=0.5, pattern="planks", size=(0.62, 4.0), line=0.02, color2="#33190f", vary=0.1)
    k.material("leaf", "#3b332e", rough=0.15, kind="window", pattern="panes", size=(0.375, 0.48), color2="#7a3d20", line=0.05, lit=0.8, inside="plain")
    k.material("board", "#18181a", rough=0.25, vary=0.05)
    k.material("iron", "#23262a", rough=0.6, metal=0.4)
    k.material("bars", "#23262a", rough=0.6, metal=0.4, pattern="lattice", size=(0.72, 1.0), line=0.03, scrolls=True)
    k.material("cloth", "#eeebe3", rough=0.7, vary=0.04)
    k.material("lampblack", "#3a3a38", rough=0.6)
    k.material("zinc", "#98a6ae", rough=0.55, metal=0.25, pattern="seams", size=(0.6, 2.4), color2="#7b8890", vary=0.08)
    k.material("flat", "#a9b1b4", rough=0.75, vary=0.12)
    k.material("skylight", "#2b3238", rough=0.12, metal=0.2, pattern="panes", size=(0.95, 0.95), color2="#8d979c", line=0.09, kind="window", lit=0.5)
    k.material("yard", "#d6d1c4", vary=0.08)
    k.material("lantern", "#fff0d4", kind="light", lit=0.8)
    k.material("machine", "#c9cccb", rough=0.6, vary=0.05)
    k.material("flutes", "#dfdacf", rough=v.PAINT, pattern="planks", size=(0.165, 20.0), line=0.05, color2="#aaa396", vary=0.03)


def P(side, x, out=0.0):
    """Point of the plan: x metres along a side, `out` metres in front of it."""
    p, q = SIDES[side]
    t = (q - p) / np.linalg.norm(q - p)
    return p + t * x + np.array([t[1], -t[0]]) * out


def length(side):
    p, q = SIDES[side]
    return float(np.linalg.norm(q - p))


def meet(a, b, out):
    """The corner between two sides, both moved out."""
    p, q, r, s = P(a, 0, out), P(a, 1, out), P(b, 0, out), P(b, 1, out)
    t = np.linalg.solve(np.column_stack([q - p, r - s]), r - p)
    return p + (q - p) * t[0]


def street(o=0.0):
    """Line of the three fronts with its breaks, moved out by o."""
    w, f, e = length("west"), length("front"), length("east")
    b, m, n = OUT["bay"] + o, OUT["mid"] + o, OUT["end"] + o
    return [P("west", 0, n), P("west", END + o, n), P("west", END + o, o), P("west", w - BAY - o, o), P("west", w - BAY - o, b), meet("west", "front", b),
            P("front", BAY + o, b), P("front", BAY + o, o), P("front", MID - HALF - o, o), P("front", MID - HALF - o, m), P("front", MID + HALF + o, m), P("front", MID + HALF + o, o),
            P("front", f - BAY - o, o), P("front", f - BAY - o, b), meet("front", "east", b), P("east", BAY + o, b), P("east", BAY + o, o), P("east", e - END - o, o), P("east", e - END - o, n), P("east", e, n)]


# ---- parts of the walls, in the wall frame ---------------------------------------------------------------------------------------------------

def shell_hood(k, x, z):
    """Garlands and a shell over a window."""
    if k.lod:
        return
    s8.relief(k, [(x - 0.42, z + 0.1), (x + 0.42, z + 0.1), (x + 0.5, z + 0.5), (x + 0.2, z + 0.78), (x - 0.2, z + 0.78), (x - 0.5, z + 0.5)], 0.16)
    v.swag(k, x - 0.62, z + 0.45, 0.62, 0.1, 0.1, 0.2, ends=False, n=3); v.swag(k, x + 0.62, z + 0.45, 0.62, 0.1, 0.1, 0.2, ends=False, n=3)
    drops(k, x, z + 0.42, 0.98)


def drops(k, x, z, out, h=0.75):
    if k.lod:
        return
    for s in (-1, 1):
        v.plane(k, [(x + s * out - 0.14, z), (x + s * out - 0.1, z - h), (x + s * out + 0.1, z - h), (x + s * out + 0.14, z)], -0.12)


def flat_hood(k, x, z):
    s8.hood(k, x, z + 0.42, 2.2, "flat", 0.3, 0.2)
    drops(k, x, z + 0.36, 0.92)
    if not k.lod:
        s8.relief(k, [(x - 0.35, z + 0.12), (x + 0.35, z + 0.12), (x + 0.3, z + 0.38), (x - 0.3, z + 0.38)], 0.09)


def upper(k, w, xs, alternate=True, first=0, framed=True, rich=True):
    """First to third floor over w metres with windows at xs. framed: bands around the windows of the second floor, which only the front needs."""
    one, two, three = [v.arch(x, 8.05, 1.3, 3.05, n=5) for x in xs], [v.arch(x, 13.2, 1.12, 2.6, n=5) for x in xs], [v.arch(x, 17.75, 1.05, 2.05, n=5) for x in xs]
    with k.use("plaster"):
        if k.lod or rich:
            v.wall(k, w, TOP + 0.6 - SHOP, one + two + (three if k.lod < 2 or framed else []), 0.22, 0, SHOP)
        else:                                                                       # the side that no photograph shows: flat panes on the upper floors
            v.wall(k, w, TOP + 0.6 - SHOP, one, 0.22, 0, SHOP)
            with k.use("glass"):
                for p, _ in two + three:
                    v.plane(k, p, -0.03, p.bounds[:2], k.rng.random())
    if k.lod == 2:
        return
    v.bands(k, (one if rich else []) + (two if framed else []), 0.18, 0.05)
    with k.use("trim"):
        for i, x in enumerate(xs):
            s8.sill(k, x, 13.2, 1.7, 0.16, 0.12)
            if not rich:
                s8.hood(k, x, 11.67, 2.2, "flat", 0.3, 0.2)
            elif alternate and (i + first) % 2 == 0:
                shell_hood(k, x, 11.25)
            else:
                flat_hood(k, x, 11.25)


def bay(k, w):
    """Corner bay: arched window in white banded stone, one wide window on each floor, balcony on the third."""
    m = w / 2
    low = v.arch(m, 0.62, 2.5, 4.5, "open", 9)
    with k.use("stone"):
        v.wall(k, w, SHOP - v.FOOT, [low], 0.45, 0, v.FOOT)
    v.shop(k, m - 1.25, m + 1.25, 0.62, 5.12, 2, 3.4, 0.45, foot=0.2) if k.lod else arched_shop(k, m, 0.62, 2.5, 4.5)
    one, two = rect(m, 7.95, 2.05, 3.05), rect(m, 13.3, 1.25, 2.45)
    three = [rect(m, 17.72, 1.35, 2.35), rect(m - 1.17, 17.72, 0.55, 2.35), rect(m + 1.17, 17.72, 0.55, 2.35)]
    with k.use("plaster"):
        v.wall(k, w, TOP + 0.6 - SHOP, [one, two, *three], 0.25, 0, SHOP)
    if k.lod == 2:
        return
    v.dress(k, [one], "trim", 0.22, 0.08, sill_d=0)
    v.dress(k, [two], "trim", 0.16, 0.05, sill_d=0.18)
    v.balcony(k, m, 17.6, 3.5, 0.95, 1.0, 0.24, "trim", 4, 1.25, 0.28)
    if k.lod:
        return
    with k.use("trim"):
        s8.hood(k, m, 11.6, 3.1, "flat", 0.42, 0.34)
        drops(k, m, 11.5, 1.36, 0.95)
        for s in (-1, 1):                                                           # two sphinxes back to back beside a basket
            s8.relief(k, [(m + s * x, z) for x, z in ((0.18, 11.96), (1.35, 11.96), (1.4, 12.2), (1.05, 12.35), (0.75, 12.3), (0.62, 12.75), (0.42, 12.85), (0.3, 12.6), (0.24, 12.3))][::s], 0.22)
            s8.relief(k, s8.box_poly(m - 1.75 if s < 0 else m + 1.6, 17.6, m - 1.6 if s < 0 else m + 1.75, 20.3), 0.1)
        s8.relief(k, [(m - 0.2, 11.96), (m + 0.2, 11.96), (m + 0.26, 12.9), (m - 0.26, 12.9)], 0.26)
        s8.relief(k, s8.box_poly(m - 1.75, 20.3, m + 1.75, 20.5), 0.14)
        for s in (-1, 1):                                                           # wreaths at both ends of the cornice of the ground floor
            x = m + s * (w / 2 - 0.62)
            s8.relief(k, v.rounded(x, 7.1, 1.0, 1.5, 8).difference(v.rounded(x, 7.1, 0.52, 0.98, 8)), 0.2)
    for s in (-1, 1):
        v.wall_lamp(k, m + s * 1.75, 3.6, s=1.15)


def arched_shop(k, x, z, w, h):
    """Glass and brass bars in an arched opening."""
    o = v.arch(x, z, w, h, n=9)[0]
    with k.use("shop"):
        v.plane(k, o, 0.45, (x - w / 2, z), k.rng.random())
    with k.use("brass"):
        k.box(w, 0.1, 0.12, x, 0.4, z + h * 0.62, bottom=True); k.box(0.1, 0.1, h * 0.62, x, 0.4, z)


def fascia(k, w):
    """Red-brown marble with a flat place for a sign over the shops."""
    with k.use("trim"):
        s8.strip(k, w, w / 2, SHOP - 0.02, 0.18, 0.32) if k.lod < 2 else None


def shops(k, w, parts):
    """Ground floor of polished red-brown granite. parts: (x0, x1, panes) or (x0, x1, "door")."""
    ops = [rect((a + b) / 2, 0.1 if n == "door" else 0.62, b - a, 3.45 if n == "door" else 5.6, "open") for a, b, n in parts]
    with k.use("marble"):
        v.wall(k, w, SHOP + 0.62 - 0.62 - 0.0, ops, 0.3, 0, 0.0)
    with k.use("plinth"):
        if k.lod < 2:
            for a, b in gaps(w, [(a, b) for a, b, n in parts if n == "door"]):
                s8.block(k, a, b, 0, 0.58, 0.06)
        v.plane(k, s8.box_poly(0, v.FOOT, w, 0))
    for a, b, n in parts:
        if k.lod == 2 and (n == "door" or b - a < 3):
            continue
        if n == "door":
            v.shop(k, a, b, 0.1, 3.55, 1, None, 0.3, door=0, doormat="leaf", frame="door", bar=0.08)
            if not k.lod:
                k.lamp((a + b) / 2, -0.4, 3.4, 4)
                with k.use("marble"):                               # the stepped slab over the door that carries the name
                    m = (a + b) / 2
                    s8.relief(k, [(m + x, z) for x, z in ((-1.3, 3.66), (1.3, 3.66), (1.3, 4.4), (0.85, 4.4), (0.8, 4.58), (0.35, 4.8), (-0.35, 4.8), (-0.8, 4.58), (-0.85, 4.4), (-1.3, 4.4))], 0.07)
        else:
            v.shop(k, a, b, 0.62, 6.22, n, 4.1, 0.3, frame="brass", bar=0.12, foot=0.12)
    fascia(k, w)


def gaps(w, holes):
    x, out = 0.0, []
    for a, b in sorted(holes):
        out.append((x, a)); x = b
    return [*out, (x, w)]


def side_wing(k, w, rich=True):
    """Seven axes of a side: shops, the entrance of the offices in white stone below the middle axis, iron balconies in the middle of the first and the third floor."""
    xs = v.spread(0, w, 7)
    m = w / 2
    upper(k, w, xs, first=1, framed=False, rich=rich)
    p0, p1 = m - 2.15, m + 2.15
    for a, b, parts in ((0, p0, [(0.7, 5.55, 1), (5.95, p0 - 0.25, 1)]), (p1, w, [(0.25, w - p1 - 5.95, 1), (w - p1 - 5.55, w - p1 - 0.7, 1)])):
        with k.at(a):
            shops(k, b - a, parts)
    door = v.arch(m, 0.05, 2.5, 4.75, "door", 9)
    with k.use("stone"):
        v.wall(k, p1 - p0, SHOP - v.FOOT, [door], 0.5, p0, v.FOOT)
    for x in (m - 1.72, m + 1.72):
        v.wall_lamp(k, x, 3.4, s=1.1)
    v.balcony(k, m, SHOP + 0.1, 3 * w / 7 + 0.9, 1.15, 1.05, 0.26, "trim", 4 if not k.lod else 0, 0.95, 0.34)
    v.balcony(k, m, 17.6, w / 7 * 3 + 0.4, 0.95, 1.0, 0.22, "trim", 6, 1.1, 0.26)


def front_wing(k, w, first):
    xs = v.spread(0, w, 5)
    upper(k, w, xs, first=first)
    d = 0.75
    a = (w - 3.4) / 2
    shops(k, w, [(0.55, a - 0.12, 1), (w / 2 - d, w / 2 + d, "door"), (w - a + 0.12, w - 0.55, 1)])
    if not k.lod:
        for s in (-1, 1):                                                           # three-armed lamps beside the door
            v.wall_lamp(k, w / 2 + s * 1.25, 3.0, s=0.8, power=3)


def cartouche(k, a):
    """White field over an arched door: a marble arch between two round lobes, garlands that swing from it to the corners, a coping that rises over the middle."""
    top = [(2.35, 7.95), (1.45, 7.95), (1.2, 8.2), (0.95, 8.36), (-0.95, 8.36), (-1.2, 8.2), (-1.45, 7.95), (-2.35, 7.95)]
    d = 0.16
    with k.use("trim"):
        s8.relief(k, [(a + x, z) for x, z in ((-2.35, 6.15), (2.35, 6.15), *top)], d)
        k.face([(a + 2.35, 0.0, 7.95), (a + 2.35, 0.3, 7.95), (a - 2.35, 0.3, 7.95), (a - 2.35, 0.0, 7.95)])
    full = lambda q, p: math.copysign(abs(q) ** p, q)                                # marble: a lying oval, fuller below, with a notch for the keystone of the door, and a small oval at each shoulder
    oval = lambda grow, t: (a + (1.45 + grow) * full(math.cos(t), 1.0 if math.sin(t) > 0 else 0.7), 7.12 + (0.7 + grow) * full(math.sin(t), 1.0 if math.sin(t) > 0 else 0.7))
    field = Polygon([oval(0.0, t) for t in np.linspace(0, 2 * math.pi, 29 if not k.lod else 11)[:-1]]).difference(Polygon([(a - 0.66, 6.3), (a + 0.66, 6.3), (a + 0.5, 6.64), (a - 0.5, 6.64)]))
    for s in (-1, 1):
        field = field.union(v.rounded(a + s * 1.2, 7.4, 0.78, 0.6, 12 if not k.lod else 6))
    with k.use("marble"):
        v.plane(k, field, -d - 0.015)
    if k.lod:
        return
    with k.use("trim"):
        edge = np.array(top) + (a, 0)
        for p, q in zip(edge[:-1], edge[1:]):                                        # coping
            k.face([(p[0], -0.27, p[1] + 0.02), (p[0], 0.3, p[1] + 0.02), (q[0], 0.3, q[1] + 0.02), (q[0], -0.27, q[1] + 0.02)])
            k.face([(p[0], -0.27, p[1] - 0.12), (p[0], -0.27, p[1] + 0.02), (q[0], -0.27, q[1] + 0.02), (q[0], -0.27, q[1] - 0.12)])
        turn = np.linspace(0.84, math.pi - 0.84, 11)
        rim = [oval(0.2, t) for t in turn] + [oval(0.03, t) for t in turn[::-1]]
        s8.relief(k, rim, d + 0.1)
        for s in (-1, 1):
            v.swag(k, a + s * 1.5, 7.56, 1.32, 0.58, d + 0.14, 0.15, ends=False, n=9, flat=False)
            v.volute(k, a + s * 2.1, 7.55, 0.2, d + 0.16)
            s8.relief(k, [(a + s * 2.1 + x, z) for x, z in ((-0.12, 7.4), (-0.08, 6.75), (0.08, 6.75), (0.12, 7.4))], d + 0.1)
        v.volute(k, a + 0.84, 7.86, 0.17, d + 0.2); v.volute(k, a - 0.84, 7.86, 0.17, d + 0.2)


def parapet(k, m):
    """White parapet of ovals over the entrance, from -m to m."""
    y = -0.25
    if k.lod == 2:
        return
    k.box(2 * m, 0.2, 0.14, 0, y, SHOP, bottom=False); k.box(2 * m, 0.24, 0.16, 0, y, SHOP + 0.96, bottom=True)
    for s in (-1, 1):
        k.box(0.3, 0.26, 1.12, s * (m - 0.15), y, SHOP)
    v.carved(k, [(-m + 0.3, y), (m - 0.3, y)], SHOP + 0.14, 0.82, "ovals", 0.05)
    with k.use("ovals"):
        v.plane(k, s8.box_poly(-m + 0.3, SHOP + 0.14, m - 0.3, SHOP + 0.96), y + 0.05, (-m + 0.3, SHOP + 0.14), back=True)


def terrace(k, f):
    """The long white awning of the café, rolled out, in the frame of the whole front."""
    with k.use("cloth"):
        for a, b, y, z in ((BAY - 0.6, MID - HALF - 0.1, -0.1, 6.15), (MID - HALF + 0.05, MID + HALF - 0.05, -LOW - 0.1, 6.0), (MID + HALF + 0.1, f - BAY + 0.6, -0.1, 6.15)):
            v.awning(k, (a + b) / 2, b - a, z, 5.4 + y, z - 4.15, 0.34, y, "cloth")
            if not k.lod:
                with k.use("zinc"), k.nocollide():
                    k.box(b - a, 0.3, 0.16, (a + b) / 2, y - 0.1, z, bottom=True)
                with k.use("iron"), k.nocollide():
                    n = max(2, round((b - a) / 4))
                    for i in range(n + 1):                                          # arms under the cloth
                        x = a + 0.1 + (b - a - 0.2) * i / n
                        k.beam((x, y - 0.1, z - 0.06), (x, -5.45, 4.12), 0.06, caps=False)


def centre(k):
    """Five axes behind six giant columns on a ground floor that stands out. Origin: middle of the block, y = 0 its wall."""
    w = 2 * HALF
    xs = [AX * i for i in range(-2, 3)]
    with k.at(-HALF):
        upper(k, w, [x + HALF for x in xs], alternate=False)
    cols = [AX * (i - 2.5) for i in range(6)]
    front = -(LOW - OUT["mid"])                                                     # face of the ground floor
    with k.use("trim"):
        for x in cols:
            with k.use("flutes"):
                v.column(k, CAP - SHOP - 0.3, 0.44, x, -0.62, SHOP + 0.3, 1.1, 11 if not k.lod else 6, 0.9)
            if k.lod < 2:
                k.box(1.12, 1.12, 0.14, x, -0.62, SHOP)
                k.lathe([(0.55, 0.14), (0.58, 0.22), (0.45, 0.31)], 10 if not k.lod else 6, x, -0.62, SHOP, crease=60)
        path = [(-HALF, 0), (-HALF, -1.05), (HALF, -1.05), (HALF, 0)]
        k.sweep([(0, 0), (0.05, 0.05), (0.05, 0.55), (0.18, 0.68), (0.18, 0.84), (0, 0.92)], path, z=CAP)
        k.flat(s8.box_poly(-HALF, -1.05, HALF, 0), CAP + 0.9)
        with k.nocollide():
            k.flat(s8.box_poly(-HALF, -1.05, HALF, 0), CAP, up=False)
        if k.lod < 2:
            for x in cols:
                v.vase(k, 1.5, x, -0.62, CAP + 0.9, 7)
            for x in xs:                                                            # a meander below the windows of the second floor, teeth over those of the first
                v.carved(k, [(x - 1.05, 0), (x + 1.05, 0)], 12.55, 0.45, "meander", 0.03)
                v.carved(k, [(x - 1.05, 0), (x + 1.05, 0)], 11.72, 0.2, "teeth", 0.06, most=0)
        v.spots(k, [x + s * 0.34 for x in cols for s in (-1, 1)], CAP + 0.9, -0.98)
    # ground floor of the block
    with k.at(0, front):
        for s in (-1, 1):
            a = s * 2 * AX
            x0, x1 = (2 * AX - 2.27, HALF) if s > 0 else (-HALF, 2.27 - 2 * AX)
            with k.use("stone"):
                v.wall(k, x1 - x0, SHOP - v.FOOT, [v.arch(a, 0.62, 2.5, 4.5, "open", 9)], 0.45, x0, v.FOOT)
            if k.lod:
                v.shop(k, a - 1.25, a + 1.25, 0.62, 5.0, 1)
            else:
                arched_shop(k, a, 0.62, 2.5, 4.5)
            if k.lod < 2:
                cartouche(k, a)
                for t in (-1, 1):
                    v.wall_lamp(k, a + t * 1.72, 3.6, s=1.15)
        m = 2 * AX - 2.27
        with k.at(-m):
            parts = [(0.28, m - 1.85, 2), (m - 1.4, m + 1.4, 3), (m + 1.85, 2 * m - 0.28, 2)]
            with k.use("marble"):
                v.wall(k, 2 * m, SHOP - v.FOOT, [rect((a + b) / 2, 0.62 if n < 3 else 0.1, b - a, 5.9 if n < 3 else 6.42, "open") for a, b, n in parts], 0.3, 0, v.FOOT)
            for a, b, n in parts:
                v.shop(k, a, b, 0.62 if n < 3 else 0.1, 6.52, n, 4.2, 0.3, frame="brass", bar=0.11, foot=0.15, door=1 if n == 3 else None)
            if k.lod < 2:                                           # black board with the name and a small brass canopy over the entrance of the café
                with k.use("board"):
                    s8.relief(k, [(m + x, z) for x, z in ((-1.36, 4.4), (1.36, 4.4), (1.36, 4.64), (0.9, 4.64), (0.9, 5.2), (0.42, 5.62), (-0.42, 5.62), (-0.9, 5.2), (-0.9, 4.64), (-1.36, 4.64))], 0.12, 0.25)
                with k.use("brass"):
                    k.box(2.8, 0.8, 0.11, m, -0.12, 4.28, bottom=True)
            k.lamp(m, -0.6, 4.0, 5)
        with k.use("trim"):
            k.box(2 * m, LOW + 0.45, 0.4, 0, (LOW + 0.45) / 2 - 0.45, SHOP - 0.42, bottom=True)
            parapet(k, m - 0.1)
        with k.use("flat"):
            k.flat(s8.box_poly(-HALF + 0.2, 0, HALF - 0.2, LOW - 0.4), SHOP)
        with k.use("stone"):
            for s in (-1, 1):                                                       # flanks of the block
                x = s * HALF
                p, q = ((x, 0), (x, LOW)) if s > 0 else ((x, LOW), (x, 0))
                k.face([(*p, v.FOOT), (*q, v.FOOT), (*q, SHOP), (*p, SHOP)])


def attic(k):
    """Low storey over the main cornice: small windows in groups, pilaster strips, coping."""
    line = street(-0.2)
    with k.use("trim"):
        for i, (p, q) in enumerate(zip(line[:-1], line[1:])):
            if 8 <= i <= 10:                                                        # the pavilion covers the middle
                continue
            L = float(np.linalg.norm(np.subtract(q, p)))
            with k.along(p, q) as _:
                ops = []
                if L > 9:
                    n = max(2, round(L / 3.5))
                    for x in v.spread(0, L, n):
                        g = (-0.75, 0, 0.75) if 6 <= i <= 12 else (-0.42, 0.42)
                        ops += [rect(x + d, 23.2, 0.52, 1.3) for d in g]
                        if not k.lod:
                            for s in (-1, 1):                                       # posts between the groups, with a plate of leaves and drops at the head
                                if s < 0 or x > L - L / n:
                                    c = x + s * L / n / 2
                                    s8.block(k, c - 0.26, c + 0.26, CROWN, 24.95, 0.07)
                                    with k.use("leafage"):
                                        v.plane(k, s8.box_poly(c - 0.25, 24.4, c + 0.25, 24.9), -0.1, (c - 0.25, 24.4))
                                    for t in (-0.42, 0.42):
                                        v.plane(k, [(c + t - 0.05, 24.75), (c + t - 0.03, 24.05), (c + t + 0.03, 24.05), (c + t + 0.05, 24.75)], -0.05)
                            v.carved(k, [(x - 1.05, 0), (x + 1.05, 0)], 24.56, 0.17, "teeth", 0.05, most=0)
                v.plane(k, s8.box_poly(0, CROWN, L, PAR))
                if k.lod == 0:
                    with k.use("glass"):
                        for o in ops:
                            v.plane(k, o[0], -0.03, o[0].bounds[:2], k.rng.random())
                elif k.lod == 1:                                                    # three small panes are one from afar
                    with k.use("glass"):
                        for x in v.spread(0, L, n) if ops else []:
                            v.plane(k, s8.box_poly(x - 0.8, 23.2, x + 0.8, 24.5), -0.05, (0, 0), k.rng.random())
        for part in (line[:9], line[11:]):
            v.carved(k, part, 25.28, 0.66, "garlands", 0.03)
            v.course(k, part, 24.95, 0.22, 0.2)
            v.course(k, part, PAR - 0.16, 0.18, 0.14)
            k.sweep([(0, 0.0), (-0.3, 0.0), (-0.3, -0.7)], part, z=PAR)


def turret(k, a, b, xa, xb, back):
    """Rounded turret on a corner of the attic with a window between two columns on both streets, a low zinc dome with a crown of leaves, and a flagpole. a, b: the two sides that meet."""
    w = 5.3
    la = length(a)
    inn = -0.2
    c = meet(a, b, OUT["bay"] + inn)
    ta, tb = P(a, 1) - P(a, 0), P(b, 1) - P(b, 0)
    ring = [c - ta * w, c - ta * 0.75, c + tb * 0.75, c + tb * w, c + tb * w - ta * w * 0.98]
    z1 = 26.7
    with k.use("trim"):
        k.prism([tuple(q) for q in ring], CROWN, z1, top=False)
        path = [tuple(q) for q in ring]
        v.course(k, path, 25.7, 0.24, 0.2, closed=True)
        k.cornice(path, 0.42, 0.42, z1 - 0.3, True, "simple")
        for p, q in ((ring[0], ring[1]), (ring[2], ring[3])):
            with k.along(p, q) as L:
                m = L / 2 + (0.15 if p is ring[2] else -0.15)
                if not k.lod:
                    with k.use("glass"):
                        v.plane(k, s8.box_poly(m - 0.72, 23.2, m + 0.72, 25.35), -0.02, (m - 0.72, 23.2), 0.3)
                    s8.relief(k, s8.box_poly(m - 1.0, 22.9, m + 1.0, 25.6).difference(s8.box_poly(m - 0.72, 23.2, m + 0.72, 25.35)), 0.16)
                    for s in (-1, 1):
                        k.lathe([(0.19, 22.95), (0.16, 25.4), (0.26, 25.65)], 7, m + s * 0.92, -0.32)
                        s8.relief(k, v.rounded(m + s * 1.75, 24.5, 0.5, 0.9, 6), 0.1)
                elif k.lod == 1:
                    with k.use("glass"):
                        v.plane(k, s8.box_poly(m - 0.72, 23.2, m + 0.72, 25.35), -0.06, (m - 0.72, 23.2), 0.3)
    mid = np.mean(ring, axis=0)
    if k.lod == 2:
        with k.use("zinc"):
            k.pyramid(path, 1.8, z1)
        return
    with k.use("zinc"):
        s8.skirt(k, [tuple(q) for q in s8.inset(path, -0.3)], z1 + 0.1, [tuple(mid + (np.asarray(q) - mid) * 0.52) for q in path], z1 + 0.75)
        k.flat([tuple(mid + (np.asarray(q) - mid) * 0.52) for q in path], z1 + 0.75)
        with k.at(*mid, z1 + 0.7):
            k.lathe([(1.35, 0), (1.42, 0.25), (1.1, 0.7), (0.22, 1.1), (0.16, 1.5)], 9, crease=40)
            if not k.lod:
                for i in range(8):                                                  # crown of leaves
                    t = 2 * math.pi * i / 8
                    with k.at(1.25 * math.cos(t), 1.25 * math.sin(t), 0.3, yaw=math.degrees(t) + 90):
                        k.frustum(s8.box_poly(-0.36, -0.14, 0.36, 0.14), 0.62, 0.6)
    with k.at(*mid, z1 + 2.1), k.use("iron"), k.nocollide():
        if k.lod < 2:
            k.beam((0, 0, 0), (0, 0, 3.0), 0.09)
        if not k.lod:
            for i in range(6):
                t, u = 2 * math.pi * i / 6, 2 * math.pi * (i + 1) / 6
                k.beam((0.28 * math.cos(t), 0, 2.0 + 0.28 * math.sin(t)), (0.28 * math.cos(u), 0, 2.0 + 0.28 * math.sin(u)), 0.05)


def pavilion(k):
    """Attic over the centre: three wide windows between columns, four small towers with pointed tops. Origin as in centre()."""
    w, d, z1 = 8.3, 4.2, 26.75
    y = 0.15
    with k.at(0, y):
        ops = [rect(x, 23.2, 1.95, 2.3) for x in (-4.75, 0, 4.75)]
        with k.use("trim"):
            v.wall(k, 2 * w, z1 + 0.75 - CROWN, ops, 0.35, -w, CROWN)
            k.prism(s8.box_poly(-w, 0.001, w, d), CROWN, z1 + 0.75, top=False) if k.lod == 2 else None
            if k.lod < 2:
                for s in (-1, 1):
                    p, q = ((w, 0), (w, d)) if s > 0 else ((-w, d), (-w, 0))
                    k.face([(*p, CROWN), (*q, CROWN), (*q, z1 + 0.75), (*p, z1 + 0.75)])
                k.face([(w, d, CROWN), (-w, d, CROWN), (-w, d, z1 + 0.75), (w, d, z1 + 0.75)])
            piers = (-7.35, -2.38, 2.38, 7.35)
            line = [(-w, d), (-w, 0)]
            for x in piers:
                line += [(x + a, b) for a, b in (((-0.82, 0), (-0.66, -0.3), (-0.3, -0.46), (0.3, -0.46), (0.66, -0.3), (0.82, 0)) if not k.lod else ((-0.8, 0), (-0.5, -0.44), (0.5, -0.44), (0.8, 0)))]
            line += [(w, 0), (w, d)]
            if k.lod == 2:
                line = [line[0], line[1], *line[-2:]]
            v.course(k, line, 26.0, 0.3, 0.3)                                       # the ledge swings round the piers
            v.course(k, line, z1 + 0.58, 0.2, 0.14)
            for i, x in enumerate(piers):
                if k.lod == 2:
                    k.pyramid(s8.box_poly(x - 0.8, -0.5, x + 0.8, 1.0), 1.9, z1 + 0.5)
                    continue
                shape = line[2 + i * (len(line) - 4) // 4:2 + (i + 1) * (len(line) - 4) // 4]
                k.prism([*shape, (x + 0.8, 0.2), (x - 0.8, 0.2)], CROWN, z1 + 0.6)
                v.mask(k, x, 25.35, 0.62, 0.86, 0.12, -0.46, (0.6, 1.1, 0.6))
                with k.at(x, 0.05):                                                 # stepped top like a pine cone
                    k.box(1.1, 1.0, 0.85, z=z1 + 0.75)
                    k.box(1.26, 1.16, 0.13, z=z1 + 1.55, bottom=True)
                    if not k.lod:
                        with k.use("leafage"):
                            v.plane(k, s8.box_poly(-0.5, z1 + 0.8, 0.5, z1 + 1.5), -0.515, (-0.5, z1 + 0.8))
                    k.lathe([(0.42, z1 + 1.68), (0.5, z1 + 1.78), (0.47, z1 + 1.95), (0.33, z1 + 2.05), (0.39, z1 + 2.13), (0.35, z1 + 2.28), (0.2, z1 + 2.38), (0.24, z1 + 2.44), (0.15, z1 + 2.55), (0, z1 + 2.62)]
                            if not k.lod else [(0.46, z1 + 1.68), (0.4, z1 + 2.2), (0, z1 + 2.62)], 8 if not k.lod else 5, crease=40)
            for x0, x1 in zip(piers[:-1], piers[1:]):                               # parapet of scrolls and a band of garlands over the windows
                v.carved(k, [(x0 + 0.82, 0), (x1 - 0.82, 0)], 26.4, 0.85, "scrolls", 0.03)
                v.carved(k, [(x0 + 0.82, 0), (x1 - 0.82, 0)], 25.56, 0.42, "garlands", 0.06)
            if not k.lod:
                for x in (-4.75, 0, 4.75):
                    for s in (-1, 1):
                        k.lathe([(0.2, CROWN), (0.17, 25.75), (0.28, 25.98)], 7, x + s * 1.2, -0.28)
        with k.use("zinc"):
            k.face([(-w, 0, z1 + 0.74), (w, 0, z1 + 0.74), (w, d, z1 + 0.76), (-w, d, z1 + 0.76)])


def roofs(k):
    ring = [tuple(q) for q in (P("west", 0.2, -0.65), meet("west", "front", -0.65), meet("front", "east", -0.65), P("east", length("east") - 0.1, -0.65), F, G)]
    if k.lod == 2:
        with k.use("zinc"):
            s8.skirt(k, ring, PAR - 0.5, v.inner(ring, [5, 5, 5, 0.1, 0.1, 0.1]), PAR + 1.2)
            k.flat(v.inner(ring, [5, 5, 5, 0.1, 0.1, 0.1]), PAR + 1.2)
        return
    v.roof(k, ring, PAR - 0.6, [5.2, 5.2, 5.2, 0.05, 0.05, 0.05], PAR + 1.2, [YARD_W, YARD_E], "zinc", "flat")
    v.yard(k, YARD_W, PAR + 1.2, (9.0, 13.2, 17.4), 3.2); v.yard(k, YARD_E, PAR + 1.2, (4.5, 9.0, 13.2, 17.4), 3.2)
    with k.use("skylight"):
        k.flat(YARD_W, PAR - 1.6)
    with k.use("flat"):
        k.flat(YARD_E, 0.0)
    with k.use("machine"):
        for x, y, a, b, h in ((2.5, 7.5, 5.0, 3.0, 1.5), (4.0, 12.5, 3.0, 2.0, 1.2), (24.5, 6.0, 4.0, 3.0, 1.6), (-20.5, 5.0, 2.0, 5.0, 1.2)):
            k.box(a, b, h, x, y, PAR + 1.2)


def north(k):
    """Walls towards the neighbours: they stand free only above their roofs."""
    lo, hi = PAR - 0.6, PAR + 1.2
    for p, q, a, b in ((D, F, 5.7, 0), (F, G, 0, 0), (G, A, 0, 5.7)):
        with k.along(p, q) as L, k.use("yard"):
            v.plane(k, [(0, v.FOOT), (L, v.FOOT), (L, lo if b else hi), (L - b, hi), (a, hi), (0, lo if a else hi)])


def build(k):
    materials(k)
    s8.coarse(k, 0.5)
    w, f, e = length("west"), length("front"), length("east")
    # west side: end bay, eight axes less one, corner bay
    with k.along(*SIDES["west"]):
        with k.at(0, -OUT["end"]):
            upper(k, END, [END / 2], first=1, framed=False, rich=False); end_ground(k)
        with k.at(END):
            side_wing(k, w - END - BAY, False)
        with k.at(w - BAY, -OUT["bay"]):
            bay(k, BAY + 0.15)
    with k.along(*SIDES["front"]):
        with k.at(-0.15, -OUT["bay"]):
            bay(k, BAY + 0.15)
        a = MID - HALF - BAY
        with k.at(BAY):
            front_wing(k, a, 0)
        with k.at(MID, -OUT["mid"]):
            centre(k); pavilion(k)
        with k.at(MID + HALF):
            front_wing(k, f - BAY - MID - HALF, 0)
        with k.at(f - BAY, -OUT["bay"]):
            bay(k, BAY + 0.1)
    with k.along(*SIDES["east"]):
        with k.at(-0.1, -OUT["bay"]):
            bay(k, BAY + 0.1)
        with k.at(BAY):
            side_wing(k, e - END - BAY)
        with k.at(e - END, -OUT["end"]):
            upper(k, END, [END / 2], first=1); end_ground(k)
    line = street()
    with k.use("plaster"):                                                          # flanks of the bays
        for p, q in zip(line[:-1], line[1:]):
            if np.linalg.norm(q - p) < 0.7:
                k.face([(*p, v.FOOT), (*q, v.FOOT), (*q, CROWN), (*p, CROWN)])
    pts = [tuple(q) for q in line]
    v.course(k, pts, STR - 0.05, 0.16, 0.1, mat="trim") if k.lod == 0 else None
    v.course(k, pts, 17.58, 0.15, 0.14, mat="trim") if k.lod < 2 else None
    v.course(k, pts, TOP, 0.22, 0.14, mat="trim") if k.lod < 2 else None
    v.carved(k, pts, 21.16, 0.84, "scrolls", 0.03)                                  # leaf scrolls round the whole house, a row of small consoles under the cornice
    v.course(k, pts, 21.06, 0.1, 0.07, mat="trim") if not k.lod else None
    v.carved(k, pts, 22.02, 0.27, "teeth", 0.16)
    with k.use("trim"):
        for p, q in zip(line[:-1], line[1:]):
            with k.along(p, q) as L:
                v.plane(k, s8.box_poly(0, 22.0, L, CROWN), 0)
    v.crown(k, pts, CROWN - 0.62, 0.66, 0.85, mat="trim")
    with k.along(*SIDES["front"]):
        terrace(k, f)
        v.spots(k, [x for x in v.spread(BAY, f - BAY, 15) if abs(x - MID) > HALF], CROWN + 0.03, -0.55)
    attic(k)
    turret(k, "west", "front", 0, 0, 0); turret(k, "front", "east", 0, 0, 0)
    roofs(k); north(k)
    for x in (MID - 20, MID - 5, MID + 5, MID + 20):
        q = P("front", x, 9.0)
        k.flood(*q, 0.6, power=70, aim=(*P("front", x, 0), 13))


def end_ground(k):
    """Ground floor of the end bays: a gate in white stone."""
    with k.use("stone"):
        v.wall(k, END, SHOP - v.FOOT, [v.arch(END / 2, 0.05, 1.7, 4.3, "door", 7)], 0.4, 0, v.FOOT)


if __name__ == "__main__":
    v.main("gerbeaud_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=["r11897"],
           info={"name": "Gerbeaud-ház", "name_en": "Gerbeaud house", "year": 1860, "architect": "József Hild, Antal Gottgeb"})
