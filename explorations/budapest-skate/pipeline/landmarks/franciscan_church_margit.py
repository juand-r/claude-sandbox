"""Franciscan church of Saint Stephen the First Martyr, Margit korut 23: built 1731 to 1770, front by Mate Nopauer; two towers and a hollow front between them, yellow and white.

Measured: distance of the tower axes (13.56 m) and the nave from the map. Heights and all parts of the front from photographs 01 and 03 of 2015, whose focal length is known, solved together
(5 and 9 pixels off): main cornice 13.3, string course 15.4, second cornice 22.9, top cornice 30.9, roof tips 35.6, ball 37.0, cross 39.9 m; ridge of the nave about 25, its gutter about 16 m.
The hollow between the towers from 02. The roof of the south tower is of green copper, that of the north tower dark (03, 05).
Guessed: windows of the long sides, choir and its roof.

z = 0 lies 113.38 m above the sea; the pavement before the front is at -0.3 to -0.4 m.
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

E, N, FRONT, GROUND = -442.8, 1637.7, 108.0, 113.38
TOWERS = (-6.735, 6.825)                                           # axes, seen from the street: south tower left, north tower right
YT = -15.5                                                         # middle of the towers
H1, H2, H3 = 2.5, 2.3, 2.07                                        # half width of the three storeys
FOOT = -2.0
CORN = (12.4, 0.9, 0.78)                                           # main cornice: lower edge, height, how far it reaches out
HOLLOW = [(-4.235, -17.1), (-3.05, -16.55), (-1.75, -16.1), (1.75, -16.1), (3.05, -16.55), (4.325, -17.1)]     # wall between the towers
NAVE, YN = 8.67, 11.35                                             # half width and end of the nave
EAVE, RIDGE, SLOPE = 15.9, 25.2, 1.01                              # height of the gutter and of the ridge, rise of the roof for each metre


def materials(k):
    """Painted plaster, roughness below 0.7 (weathered() in web/src/world/models.js puts rain streaks on rougher walls); the ornament of bare stone is dark, nearly black where it lies in the rain."""
    k.material("wall", "#cea75c", rough=0.69, vary=0.09)
    k.material("trim", "#d6d3ca", rough=0.69, vary=0.06)
    k.material("stucco", "#c3bcab", rough=0.69, vary=0.1)
    k.material("stone", "#706b62", vary=0.26)
    k.material("plinth", "#8f8371", vary=0.24, pattern="ashlar", size=(1.2, 0.6), line=0.016, color2="#675d50", color3="#786c5c")
    k.material("shadow", "#c4c1b8", rough=0.69, vary=0.05)
    k.material("dark", "#1b1d1c", rough=0.9)
    k.material("statue", "#57524a", vary=0.16)
    k.material("glass", "#3a444a", rough=0.15, kind="window", pattern="panes", size=(0.72, 0.8), line=0.045, color2="#28342f", lit=0.3, inside="plain")
    k.material("grid", "#2c3336", rough=0.15, kind="window", pattern="panes", size=(0.46, 0.48), line=0.03, color2="#1b2122", lit=0.3, inside="plain")
    k.material("louvre", "#20282a", pattern="planks", size=(3.0, 0.24), line=0.09, color2="#07090a", vary=0.1)
    k.material("shutter", "#4a6670", pattern="planks", size=(3.0, 0.14), line=0.04, color2="#2c4148", vary=0.12)
    k.material("leaf", "#3a545d", rough=0.6, vary=0.06)
    k.material("door", "#1f4a33", rough=0.55, vary=0.06)
    k.material("tiles", "#9a4a31", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#6f3525", vary=0.2)
    k.material("copper", "#79a593", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#58806f", vary=0.2)
    k.material("slate", "#363c3e", rough=0.55, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#23282a", vary=0.12)
    k.material("sheet", "#33383a", rough=0.6, metal=0.3)
    k.material("iron", "#2b2d2d", rough=0.5, metal=0.5)
    k.material("gold", "#c49c3c", rough=0.35, metal=0.7)


IN = 0.34                                                          # the pillars of the towers stand this far from the corners, the yellow wall shows beside them


def pilaster(k, x0, x1):
    """Flat pillar of the main storey from the plinth to the main cornice."""
    kb.plate(k, x0, x1, 0.7, 12.4, 0.16)
    if k.lod < 2:
        s8.block(k, x0 - 0.05, x1 + 0.05, 3.45, 3.95, 0.23)
        s8.block(k, x0 - 0.06, x1 + 0.06, 11.15, 11.3, 0.24); s8.block(k, x0 - 0.1, x1 + 0.1, 11.36, 11.56, 0.32)
        kb.step(k, x0, x1, CORN[0], CORN[1], CORN[2])


def parapet(k, z0, z1, w):
    """Stone slab below a tower window, pierced by a ring between two half rings."""
    if k.lod == 2:
        return
    c = (z0 + z1) / 2 - 0.03
    slab = s8.box_poly(-w / 2, z0 + 0.14, w / 2, z1 - 0.16)
    if k.lod == 0:
        holes = [Polygon(kb.oval(0, c, 0.27, 0.23, 10))]
        for s in (-1, 1):
            holes.append(Polygon([(s * 0.4, c + 0.22), (s * 0.62, c + 0.1), (s * 0.84, c + 0.24), (s * 0.84, c - 0.24), (s * 0.62, c - 0.1), (s * 0.4, c - 0.22), (s * 0.33, c)]).buffer(0))
        slab = slab.difference(shapely.union_all(holes))
        with k.use("dark"):
            s14.sheet(k, s8.box_poly(-w / 2 + 0.05, z0 + 0.15, w / 2 - 0.05, z1 - 0.17), -0.06)
        kb.stroke(k, kb.oval(0, c, 0.31, 0.27, 10) + [(0.31, c)], 0.05, 0.06, -0.24, (1, 1, 1))
    s8.relief(k, slab, 0.18, -0.06)
    s8.block(k, -w / 2 - 0.1, w / 2 + 0.1, z0, z0 + 0.14, 0.3); s8.block(k, -w / 2 - 0.12, w / 2 + 0.12, z1 - 0.16, z1, 0.34)
    for s in (-1, 1):
        s8.block(k, s * w / 2 - 0.1, s * w / 2 + 0.1, z0 + 0.14, z1 - 0.16, 0.29)


def capital(k, w, h, d=0.22):
    """Dark capital of the towers and of the upper wall: spirals, shell in the middle, festoon below."""
    kb.volutes(k, w, h, d, drop=True, ring=8)
    kb.palmette(k, 0, h * 0.5, h * 0.52, 0.16, 5, -d * 1.4, 150)


def shell(k, x, z, r):
    """Hood of a tall window: shell between two scrolls and hanging leaves."""
    kb.palmette(k, x, z + 0.1, r, 0.2, 7, 0, 170)
    kb.boss(k, kb.oval(x, z + 0.22, r * 0.24, r * 0.2, 7), 0.28)
    for s in (-1, 1):
        kb.stroke(k, kb.scroll(x + s * r * 1.35, z + 0.3, r * 0.36, 1.2, 90, -s, (x + s * r * 0.35, z + 0.62), 9), 0.06, 0.2)
        kb.stroke(k, [(x + s * r * 0.3, z + 0.14), (x + s * r * 0.9, z + 0.02), (x + s * r * 1.45, z + 0.05), (x + s * r * 1.7, z - 0.25)], 0.08, 0.16, 0, (0.5, 1.1, 0.4))


def tower_foot(k, t):
    """Front of the main storey of a tower: low window, tall window with stucco, niche with a saint."""
    low = kb.round_top(k, 0.05, 0.95, 1.2, 1.55)
    tall = rect(0, 4.78, 1.4, 2.35)
    holy = arched(0, 8.5, 1.24, 2.5, "open")
    with k.at(t, YT - H1, 0):
        with k.use("wall"):
            k.wall(1, 1, kb.pierced(k, [low, tall], 0.35, "grid") + ([holy] if k.lod < 2 else []), 0.35, outline=shapely.box(-H1, FOOT, H1, 12.45), reveal="trim")
        with k.use("trim"):
            pilaster(k, -H1 + IN, -H1 + 1.34); pilaster(k, H1 - 1.34, H1 - IN)
            kb.plate(k, -H1, H1, 11.56, 12.42, 0.1)
            if k.lod < 2:
                s8.frame(k, holy, 0.24, 0.1)
                s8.block(k, -H1 + 1.34, H1 - 1.34, 0.7, 0.95, 0.03)
            else:
                k.face([(-0.65, -0.05, 8.4), (0.65, -0.05, 8.4), (0.65, -0.05, 11.1), (-0.65, -0.05, 11.1)])
        with k.use("stone"):
            s8.strip(k, 2 * H1 + 0.3, 0, 3.12, 0.33, 0.32)
            s8.frame(k, low, 0.24, 0.14); s8.frame(k, tall, 0.22, 0.14)
            if k.lod == 0:
                s8.relief(k, [(-0.06, 2.45), (0.16, 2.45), (0.22, 2.86), (-0.12, 2.86)], 0.24)
                shell(k, 0, 7.42, 0.5)
            if k.lod < 2:
                s8.sill(k, 0, 4.78, 1.95, 0.2, 0.16); s8.sill(k, 0, 8.5, 1.8, 0.22, 0.15); s8.sill(k, 0.05, 1.05, 1.5, 0.16, 0.14)
                s8.block(k, -0.98, 0.98, 7.3, 7.44, 0.26)
                if k.lod:
                    s8.relief(k, Polygon([(-0.6, 7.45), (0.6, 7.45), (0.36, 7.8), (0.3, 8.05), (0, 8.25), (-0.3, 8.05), (-0.36, 7.8)]), 0.2)
        if k.lod < 2:
            kb.hollow(k, 0, 8.5, 1.24, 2.5)
            kb.saint(k, 0, 8.5, 1.85, foot=0.15, tris=900, more=[("cap", -0.3, -0.2, 0.9, 0.2, -0.24, 1.75, 0.025, 0.025), ("cap", -0.1, -0.22, 1.58, 0.16, -0.24, 1.48, 0.022, 0.022), ("cap", -0.3, 0.1, 1.35, -0.36, 0.1, 0.15, 0.08, 0.13)] if t < 0
                     else [(-0.14, -0.2, 1.3, 0.09, 0.08, 0.12), ("cap", 0.3, -0.05, 1.3, 0.36, 0.08, 0.15, 0.08, 0.13), ("cap", 0.06, -0.13, 1.1, 0.1, -0.16, 0.3, 0.02, 0.02)])
        with k.use("plinth"):
            kb.plate(k, -H1 - 0.05, H1 + 0.05, FOOT, 0.72, 0.24)


def window_hood(k, z, half, op=None):
    """Bent stone cornice over a tower window: a round piece between two short level ends; op: the window, whose stone field reaches up to it."""
    if k.lod:
        return
    line = kb.arc_line(0, z, half * 0.7, half * 0.5, 8, wings=(-half, half))
    s14.moulding(k, line, [(0.1, 0), (0.24, 0.03), (0.34, 0.17), (0, 0.22)])
    if op:
        x0, z0, x1, z1 = op[0].bounds
        s8.relief(k, Polygon([(-half + 0.16, z1 - 0.75), (half - 0.16, z1 - 0.75), (half - 0.16, z), *line[1:-1][::-1], (-half + 0.16, z)]).difference(op[0].buffer(0.1)), 0.12)
        s8.relief(k, [(-0.14, z1 - 0.04), (0.14, z1 - 0.04), (0.22, z + half * 0.5), (-0.22, z + half * 0.5)], 0.22)
        for s in (-1, 1):                                          # ears
            s8.block(k, s * (x1 + 0.34) - 0.1, s * (x1 + 0.34) + 0.1, z1 - 0.95, z1 - 0.45, 0.14)


def opening(k, z, w, h, x=0.0):
    """Round-headed window; a plain rectangle at the farthest level."""
    return arched(x, z, w, h) if k.lod < 2 else rect(x, z, w, h - 0.15)


def tower(k, t, roof):
    tower_foot(k, t)
    sq = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
    outer = 3 if t < 0 else 1                                      # number of the side that looks away from the nave
    with k.at(t, YT, 0):
        for i in range(4):
            with k.at(yaw=90 * i):
                if i == outer:                                     # side wall of the main storey
                    with k.at(0, -H1, 0):
                        with k.use("wall"):
                            k.wall(1, 1, [], 0.3, outline=shapely.box(-H1, FOOT, H1, 12.45))
                        with k.use("trim"):
                            pilaster(k, -H1 + IN, -H1 + 1.34); pilaster(k, H1 - 1.34, H1 - IN)
                            kb.plate(k, -H1, H1, 11.56, 12.42, 0.1)
                        with k.use("stone"):
                            s8.strip(k, 2 * H1 + 0.3, 0, 3.12, 0.33, 0.32)
                        with k.use("plinth"):
                            kb.plate(k, -H1 - 0.05, H1 + 0.05, FOOT, 0.72, 0.24)
                fine = k.lod == 0 and i != 2                       # the back is seen by nobody
                with k.at(0, -H2, 0):
                    op = opening(k, 17.15, 1.25, 2.8)
                    kb.storey(k, H2, 15.4, 22.05, op, 21.5, shapely.box(-H2, CORN[0], H2, 22.4), "wall", "trim", "stone", w=0.98, louvre="shutter", caps="trim", cap_h=0.05, inset=IN)
                    with k.use("trim"):
                        kb.breaks(k, H2, 0.98, 22.05, 0.86, 0.82, IN)
                    kb.sash(k, op, 0.28, "leaf", 0.09, 0.05, (0,), (19.25,))
                    with k.use("trim"):
                        for s in (-1, 1) if k.lod < 2 or i in (0, outer) else ():
                            kb.plate(k, s * (H2 - 0.55) - 0.6, s * (H2 - 0.55) + 0.6, 13.2, 15.05, 0.17)
                    with k.use("stone"):
                        if fine:
                            for s in (-1, 1):
                                with k.at(s * (H2 - IN - 0.49), 0, 20.72):
                                    capital(k, 0.95, 0.8)
                            kb.breaks(k, H2 + 0.05, 1.12, 15.02, 0.36, 0.5, 0.0)
                            window_hood(k, 20.35, 1.12, op)
                        if i != 2:
                            parapet(k, 16.05, 17.12, 2.05)
                with k.at(0, -H3, 0):
                    arch = [(x, z + 0.05) for x, z in kb.arc_line(0, 30.3, 1.25, 0.8, 8)[::-1]] if k.lod < 2 else []
                    op = opening(k, 25.0, 1.46, 3.15)
                    kb.storey(k, H3, 22.95, 30.3, op, 29.5, Polygon([(-H3, 22.3), (H3, 22.3), (H3, 30.35), *arch, (-H3, 30.35)]), "wall", "trim", "stone", w=0.86, gap=0.98, cap_h=0.05, caps="trim", inset=0.27)
                    with k.use("stone"):
                        if fine:
                            for s in (-1, 1):
                                with k.at(s * (H3 - 0.27 - 0.43), 0, 28.75):
                                    capital(k, 0.8, 0.78)
                            window_hood(k, 28.42, 1.08, op)
                        if k.lod < 2:
                            s8.sill(k, 0, 25.0, 2.1, 0.2, 0.2)
                    with k.use("trim"):
                        if fine:                                   # white bar before the boards, disc without hands in the arch
                            with k.at(0, 0.26, 0):
                                s8.block(k, -0.04, 0.04, 25.0, 28.0, 0.05)
                            s8.relief(k, Polygon(s4.circle(0, 30.1, 0.98, 18)).difference(Polygon(s4.circle(0, 30.1, 0.88, 18))), 0.14)
                        if k.lod < 2:
                            s8.relief(k, Polygon(s4.circle(0, 30.1, 0.9, 18 if k.lod == 0 else 8)), 0.08)
                            kb.clock_cornice(k, H3, 30.25, 0.62, 0.72, 1.25, 0.8, lid=roof)
                            for s in (-1, 1) if k.lod == 0 else ():         # short pieces over the pillars stand forward, the arch between them stays free
                                s8.strip(k, 0.98, s * (H3 - 0.27 - 0.43), 30.25, 0.64, 0.84, ((0, 0), (0.3, 0.05), (0.35, 0.27), (0.84, 0.45), (0.9, 0.7), (1, 0.95)))
        with k.use("stone"):
            kb.eaves(k, sq(H2 + 0.12), 0.42, 0.36, 15.02, closed=True)
        kb.capping(k, sq(H2 + 0.12), 0.42, 15.38, True); kb.capping(k, sq(H2), 0.82, 22.91, True)
        with k.use("trim"):
            kb.eaves(k, sq(H2), 0.82, 0.86, 22.05, closed=True)
            k.flat(sq(H2 + 0.5), 22.92)
            if k.lod == 2:                                         # the arches of the top cornice do not show from far
                kb.eaves(k, sq(H3), 0.72, 0.62, 30.25, closed=True)
        with k.use(roof):                                          # hollow tent roof
            profile = [(2.03, 31.2), (1.58, 32.3), (1.0, 33.75), (0.42, 35.1), (0.14, 35.7)]
            if k.lod < 2:
                s14.square_turn(k, profile, 0.12)
                k.lathe([(0.14, 35.6), (0.1, 36.5), (0.12, 36.7)], 6)
                k.sphere(0.32, z=36.98, n=8 if k.lod == 0 else 5)
            else:
                k.frustum(sq(2.7), 2.9, 0.38, z=30.85, top=False); k.pyramid(sq(1.03), 3.4, z=33.75)
        if k.lod < 2:
            s4.cross(k, 2.55, "iron", 0, 0, 37.3, t=0.09)
            if k.lod == 0:                                         # ring of wrought iron round the foot of the cross
                with k.use("iron"):
                    k.tube([(0.42 * math.cos(q), 0, 38.1 + 0.34 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 11)], 0.03, 4, caps=False)


def hollow_front(k):
    """Wall between the towers: hollow in plan, two storeys and a gable."""
    c = [(0.93, 5.2), (1.43, 5.8), (1.24, 6.15), (1.08, 6.6), (1.04, 7.05), (1.13, 7.55), (1.42, 8.3), (1.2, 8.48), (0.98, 8.75), (0.72, 8.98), (0.4, 9.12)]
    if k.lod == 2:
        c = [c[0], c[1], c[4], c[6], c[10]]
    big = (Polygon(c + [(-x, z) for x, z in c[::-1]]), "window")
    door = arched(0, -1.2, 1.96, 4.27, "door")
    mary = arched(0, 15.55, 1.05, 3.0, "open")
    for i, (a, b) in enumerate(zip(HOLLOW[:-1], HOLLOW[1:])):
        with k.along(a, b) as L, k.at(L / 2, 0, 0):
            mid = i == 2
            box = lambda z0, z1: shapely.box(-L / 2, z0, L / 2, z1)
            with k.use("trim"):                                    # the ground floor is white
                k.wall(1, 1, [(door[0].intersection(box(FOOT, 3.3)), "door")] if mid else [], 0.4, outline=box(FOOT, 3.3), reveal="stone")
            with k.use("wall"):
                k.wall(1, 1, kb.pierced(k, [big], 0.35, "glass") if mid else [], 0.35, outline=box(3.3, 12.45), reveal="trim")
                k.wall(1, 1, [mary] if mid and k.lod < 2 else [], 0.3, outline=box(12.45, 22.2), reveal="trim")
            if i in (1, 3):
                with k.use("trim"):
                    pilaster(k, -0.55, 0.55)
                    kb.plate(k, -0.5, 0.5, 13.2, 15.05, 0.12)
                    kb.plate(k, -0.45, 0.45, 15.4, 21.5, 0.15)
                with k.use("stone"), k.at(0, 0, 20.7):
                    capital(k, 0.86, 0.8) if k.lod == 0 else kb.ionic(k, 0.9, 0.95, 0.24, drop=False)
            elif not mid:
                with k.use("wall"):                                # field with bitten corners beside the portal
                    a1, b1 = -L / 2 + 0.08, L / 2 - 0.08
                    kb.field(k, shapely.box(a1, 0.95, b1, 2.9).difference(shapely.union_all([Polygon(s4.circle(x, z, 0.2, 8)) for x in (a1, b1) for z in (0.95, 2.9)])) if k.lod == 0 else shapely.box(a1, 0.95, b1, 2.9), 0.03)
            with k.use("trim"):
                kb.plate(k, -L / 2, L / 2, 21.5, 22.1, 0.1)
                if k.lod < 2:
                    kb.plate(k, -L / 2, L / 2, 11.56, 12.42, 0.1)
                if mid:
                    kb.plate(k, -1.42, 1.42, 13.2, 15.05, 0.08)
                    if k.lod < 2:
                        s8.frame(k, big, 0.34, 0.16); s8.block(k, -1.35, 1.35, 4.86, 5.2, 0.2)
                        for s in (-1, 1):                          # white pillars beside the niche of Mary
                            a1, b1 = sorted((s * 0.82, s * 1.32))
                            s8.block(k, a1, b1, 15.45, 19.35, 0.14); s8.block(k, a1 - 0.04, b1 + 0.04, 15.45, 15.75, 0.2)
                        s8.frame(k, mary, 0.2, 0.1)
                        stucco(k)
                    else:
                        k.face([(-1.3, -0.05, 15.5), (1.3, -0.05, 15.5), (1.3, -0.05, 19.4), (-1.3, -0.05, 19.4)])
            if not mid:
                continue
            if k.lod < 2:
                kb.hollow(k, 0, 15.55, 1.05, 3.0)
                kb.saint(k, 0, 15.55, 2.15, foot=0.3, more=kb.CHILD + [(0.0, -0.05, 0.12, 0.3, 0.18, 0.14), (-0.2, -0.1, 0.1, 0.18, 0.14, 0.12)], tris=1000)
                if k.lod == 0:
                    with k.use("shadow"):                          # shell in the head of the niche
                        kb.palmette(k, 0, 17.85, 0.62, 0.2, 7, 0.28, 175)
            else:
                with k.use("statue"):
                    k.face([(-0.45, -0.08, 15.7), (0.45, -0.08, 15.7), (0.45, -0.08, 18.4), (-0.45, -0.08, 18.4)])
            with k.use("stone"):
                portal(k, door)
                if k.lod < 2:                                      # shelf over the niche of Mary, on it an urn between two rolled up halves of a gable
                    s8.strip(k, 3.1, 0, 19.3, 0.34, 0.42)
                    s8.block(k, -0.22, 0.22, 19.64, 19.95, 0.3)
                    k.lathe([(0.1, 19.95), (0.2, 20.2), (0.2, 20.35), (0.08, 20.5), (0.1, 20.62), (0.02, 20.85)], 7 if k.lod == 0 else 4, 0, -0.16)
                    for s in (-1, 1):
                        p = [(s * (0.5 + 0.92 * math.cos(q)), 19.64 + 1.1 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 7)]
                        s14.moulding(k, p[::-1] if s > 0 else p, [(0, 0), (0.26, 0.02), (0.3, 0.24), (0, 0.28)])
                        if k.lod == 0:
                            with k.use("stucco"):
                                s8.relief(k, [(s * 0.5, 19.64), (s * 1.4, 19.64), *p[1:]], 0.1)
                            kb.stroke(k, kb.scroll(s * 1.16, 19.98, 0.25, 1.4, 90, -s, None, 9), 0.07, 0.34)
    for a, b in (((HOLLOW[0][0], YT - H1), HOLLOW[0]), (HOLLOW[-1], (HOLLOW[-1][0], YT - H1))):       # inner sides of the towers
        with k.along(a, b) as L, k.use("trim"):
            k.wall(1, 1, [], 0.2, outline=shapely.box(0, FOOT, L, 12.45))
    with k.use("stone"):
        kb.eaves(k, HOLLOW, 0.4, 0.36, 15.02); kb.capping(k, HOLLOW, 0.4, 15.38)
        if k.lod < 2:
            k.cornice(HOLLOW, 0.28, 0.33, 3.12)
    with k.use("trim"):
        kb.eaves(k, HOLLOW, 0.55, 0.8, 22.05)
    kb.capping(k, HOLLOW, 0.55, 22.87)
    gable(k)


def stucco(k):
    """Light rocaille over the big window: shell with two long rolled bands, rows of flowers."""
    if k.lod:
        return
    with k.use("stucco"):
        kb.palmette(k, 0, 10.35, 0.5, 0.1, 7, 0, 200)
        kb.boss(k, kb.oval(0, 10.4, 0.16, 0.13, 7), 0.14)
        kb.stroke(k, [(-0.55, 11.0), (-0.25, 10.93), (0, 11.06), (0.25, 10.93), (0.55, 11.0)], 0.06, 0.1)
        for s in (-1, 1):
            g = lambda q: [(s * x, z) for x, z in q]
            kb.stroke(k, g([(0.5, 11.0), (0.68, 10.8), (0.55, 10.5), (0.3, 10.2), (0.12, 9.98)]), 0.075, 0.12)
            kb.stroke(k, g([(0.45, 10.35), (0.85, 10.2), (1.2, 10.42), (1.5, 10.36), (1.6, 10.05), (1.48, 9.7), (1.56, 9.3), (1.74, 9.0)]), 0.085, 0.12, 0, (0.6, 1, 0.5))
            kb.stroke(k, g([(0.2, 9.75), (0.6, 9.62), (0.95, 9.8), (1.2, 10.12), (1.4, 10.1), (1.32, 9.7), (1.2, 9.45), (1.3, 9.15)]), 0.065, 0.11, 0, (0.6, 1, 0.5))
            for x, z, q in ((0.32, 9.6, 0.09), (0.55, 9.44, 0.1), (0.8, 9.3, 0.09), (0.98, 9.12, 0.07), (0.75, 10.05, 0.08), (1.76, 8.8, 0.09), (1.8, 8.55, 0.1), (1.78, 8.3, 0.09), (1.74, 8.08, 0.07), (1.7, 7.9, 0.05)):
                kb.boss(k, kb.oval(s * x, z, q, q, 6), 0.1)


def gable(k):
    """Low gable over the middle, with the eye of God."""
    y, z, half, top = -16.62, 22.86, 3.45, 24.95
    with k.at(0, y, 0):
        with k.use("wall"):
            s14.sheet(k, Polygon([(-half, z), (half, z), (0, top)]), 0.0)
        with k.use("stone"):
            rise = math.atan2(top - z, half)
            up = 0.34 / math.cos(rise)
            out = 0.42 if k.lod < 2 else 0.15
            if k.lod < 2:
                s14.moulding(k, [(-half, z), (0, top), (half, z)], [(0, 0), (0.18, 0.04), (0.42, 0.22), (0.42, 0.34), (0, 0.36)])
            else:
                for a, b in (((-half, z), (0, top)), ((0, top), (half, z))):
                    k.face([(a[0], -out, a[1]), (b[0], -out, b[1]), (b[0], -out, b[1] + up), (a[0], -out, a[1] + up)])
            with k.at(yaw=180):                                    # back of the gable
                s14.sheet(k, Polygon([(-half, z), (half, z), (0, top + up)]), -0.5)
            for s in (-1, 1):                                      # lids of the two slopes
                q = [(s * half, -out, z + up), (0, -out, top + up), (0, 0.5, top + up), (s * half, 0.5, z + up)]
                k.face(q if s < 0 else q[::-1])
        if k.lod == 0:
            with k.use("gold"):
                for q in np.linspace(math.radians(12), math.radians(168), 9):
                    s8.relief(k, Polygon([(0.3 * math.cos(q - 0.1), 23.5 + 0.3 * math.sin(q - 0.1)), (0.98 * math.cos(q), 23.45 + 0.98 * math.sin(q)), (0.3 * math.cos(q + 0.1), 23.5 + 0.3 * math.sin(q + 0.1))]), 0.1)
            with k.use("statue"):                                  # cloud, triangle of God's eye on it
                for x, z, q in ((-0.5, 23.2, 0.24), (-0.2, 23.12, 0.26), (0.2, 23.12, 0.26), (0.5, 23.2, 0.24), (-0.3, 23.45, 0.22), (0.3, 23.45, 0.22)):
                    kb.boss(k, kb.oval(x, z, q, q * 0.8, 7), 0.22)
                kb.boss(k, [(-0.36, 23.2), (0.36, 23.2), (0, 23.85)], 0.3, 0, 0.1)
        elif k.lod == 1:
            with k.use("statue"):
                s8.relief(k, Polygon(s4.circle(0, 23.5, 0.42, 8)), 0.2)


def portal(k, door):
    """Dark stone frame of the door: pillars with rolled capitals, round cornice that swells forward, urns at both ends, a child with the cross on top; green door of two leaves."""
    top = kb.arc_line(0, 3.45, 1.45, 0.62, 8 if k.lod < 2 else 4)
    edge = Polygon([(-1.72, FOOT), (1.72, FOOT), (1.72, 3.45), *top[::-1], (-1.72, 3.45)])
    kb.field(k, edge.difference(door[0]), 0.26)
    if k.lod == 2:
        return
    s14.moulding(k, kb.arc_line(0, 3.45, 1.45, 0.62, 10 if k.lod == 0 else 5, wings=(-1.95, 1.95)), [(0.2, -0.04), (0.4, 0.02), (0.44, 0.12), (0.72, 0.18), (0.76, 0.3), (0, 0.38)] if k.lod == 0 else [(0.2, 0), (0.62, 0.22), (0, 0.36)])
    for s in (-1, 1):
        s8.block(k, s * 1.45 - 0.2, s * 1.45 + 0.2, FOOT, 3.2, 0.36)
        k.box(0.42, 0.42, 0.2, s * 1.74, -0.3, 3.82)
        k.lathe([(0.1, 4.02), (0.24, 4.22), (0.24, 4.38), (0.09, 4.52), (0.17, 4.68), (0.12, 4.85), (0.02, 5.1)], 7 if k.lod == 0 else 4, s * 1.74, -0.3)
        if k.lod == 0:
            s8.block(k, s * 1.45 - 0.28, s * 1.45 + 0.28, FOOT, -0.05, 0.44)
            with k.at(s * 1.45, -0.3, 2.62):
                kb.volutes(k, 0.42, 0.5, 0.12, False, 7)
            kb.panel(k, s * 1.45 - 0.13, s * 1.45 + 0.13, 0.15, 2.4, 0.05, 0.4)
            kb.stroke(k, kb.scroll(s * 1.5, 3.72, 0.17, 1.2, 90, -s, None, 8), 0.06, 0.1, -0.74)
            kb.console(k, s * 1.13, 1.9, 0.22, 0.8, 0.3, False)
    if k.lod == 0:
        s8.frame(k, door, 0.14, 0.34); s8.relief(k, [(-0.16, 2.98), (0.16, 2.98), (0.24, 3.42), (-0.24, 3.42)], 0.4)
        kb.boss(k, kb.oval(0, 3.72, 0.26, 0.2, 9), 0.1, -0.3)      # letters of Mary in an oval
        with k.use("door"), k.at(0, 0.36, 0):                      # two leaves with fields, post in the middle, beam below the round head
            s8.block(k, -0.05, 0.05, -1.0, 3.0, 0.1); s8.block(k, -0.98, 0.98, 2.02, 2.16, 0.11)
            for s in (-1, 1):
                for z0, z1 in ((-0.35, 0.35), (0.5, 1.2), (1.35, 1.92)):
                    kb.boss(k, [(s * 0.5 - 0.34, z0), (s * 0.5 + 0.34, z0), (s * 0.5 + 0.34, z1), (s * 0.5 - 0.34, z1)], 0.1, 0, 0.03)
                kb.boss(k, [(s * 0.12, 2.28), (s * 0.78, 2.28), (s * 0.52, 2.72), (s * 0.12, 2.88)], 0.1, 0, 0.03)
    with k.nocollide(), k.use("statue"):
        k.statue(1.0, "raised", 0, -0.3, 4.35, res=0.05, tris=400)
        if k.lod == 0:
            k.beam((-0.42, -0.34, 4.45), (-0.16, -0.34, 5.35), 0.1); k.beam((-0.56, -0.34, 5.0), (0.12, -0.34, 4.82), 0.1)


def body(k):
    """Nave, choir and roofs."""
    path = [(-NAVE, YT + H1), (-NAVE, YN), (-5.18, YN + 1.8), (-5.18, 21.0), (-2.9, 21.95), (-1.5, 22.5), (1.5, 22.5), (2.9, 21.95), (5.18, 21.0), (5.18, YN + 1.8), (NAVE, YN), (NAVE, YT + H1)][::-1]
    ring = [(TOWERS[1] + H1, YT + H1), *path, (TOWERS[0] - H1, YT + H1)]             # with the short walls behind the towers
    for a, b in zip(ring[:-1], ring[1:]):
        L0 = math.dist(a, b)
        high = 0.5 * (abs(a[0]) + abs(b[0])) > 6
        long = L0 > 20
        at = [L0 * (j + 0.5) / 4 for j in range(4)] if long else [L0 / 2] if L0 > 6 else []
        with k.along(a, b) as L:
            ops = [opening(k, 8.6 if long else 7.6, 1.7, 3.9, x) for x in at]
            with k.use("wall"):
                k.wall(1, 1, ops, 0.35, outline=shapely.box(0, FOOT, L, 12.45 if L0 < 1 else 15.1 if high else 12.9), reveal="trim")
            with k.use("trim"):
                for op in ops:
                    s8.frame(k, op, 0.24, 0.08)
                if long and k.lod < 2:
                    for j in range(1, 4):
                        s8.block(k, L * j / 4 - 0.5, L * j / 4 + 0.5, 0.7, 14.9, 0.14)
            if L0 > 1:
                with k.use("plinth"):
                    kb.plate(k, 0, L, FOOT, 0.7, 0.1)
    with k.use("trim"):
        kb.eaves(k, path[:3], 0.5, 0.8, 15.05); kb.eaves(k, path[-3:], 0.5, 0.8, 15.05)
        kb.eaves(k, path[2:-2], 0.4, 0.6, 12.85)
    o, yt, y1 = NAVE + 0.55, YT + H1 - 0.02, YN + 0.55
    zr = lambda x: RIDGE - (RIDGE - EAVE) / o * abs(x)
    ridge = (0, 5.0, RIDGE)
    with k.use("tiles"):
        for s in (-1, 1):
            w = 4.25 * s
            p = [(w, yt, zr(w)), (s * o, yt, EAVE), (s * o, y1, EAVE), ridge, (0, -15.6, RIDGE), (w, -15.6, zr(w))]      # starts at the inner corner, from which all others are in sight
            k.face(p if s > 0 else p[::-1])
        k.face([(o, y1, EAVE), (5.6, YN + 2.4, EAVE), ridge]); k.face([(5.6, YN + 2.4, EAVE), (-5.6, YN + 2.4, EAVE), ridge]); k.face([(-5.6, YN + 2.4, EAVE), (-o, y1, EAVE), ridge])
        e, c0, c1 = 13.4, (0, YN + 0.5, 19.0), (0, 18.6, 19.0)     # roof of the choir
        q = [(5.6, YN + 0.5), (5.6, 21.3), (3.1, 22.4), (1.6, 23.0), (-1.6, 23.0), (-3.1, 22.4), (-5.6, 21.3), (-5.6, YN + 0.5)]
        k.face([(*q[0], e), (*q[1], e), c1, c0]); k.face([(*q[6], e), (*q[7], e), c0, c1])
        for i in range(1, 6):
            k.face([(*q[i], e), (*q[i + 1], e), c1])
        if k.lod == 0:
            k.tube([(0, -15.6, RIDGE + 0.03), (0, 5.0, RIDGE + 0.03)], 0.13, 5, caps=False)
    with k.use("trim"):                                            # end wall of the nave above the choir, back of the front
        k.face([(5.18, YN + 1.8, 12.8), (-5.18, YN + 1.8, 12.8), (-5.18, YN + 1.8, 15.5), (5.18, YN + 1.8, 15.5)])
        k.face([(4.3, -15.6, 17.0), (-4.3, -15.6, 17.0), (-4.3, -15.6, 22.85), (4.3, -15.6, 22.85)])
    with k.use("slate"):                                           # lid over the upper cornice of the hollow front
        for a, b in zip(HOLLOW[:-1], HOLLOW[1:]):
            k.face([(a[0], a[1] - 0.5, 22.86), (b[0], b[1] - 0.5, 22.86), (b[0], -15.6, 22.86), (a[0], -15.6, 22.86)])


def build(k):
    materials(k)
    kb.calm_walls(k)
    hollow_front(k)
    body(k)
    tower(k, TOWERS[0], "copper")
    tower(k, TOWERS[1], "slate")
    with k.use("trim"):                                            # main cornice round both towers and through the hollow
        kb.eaves(k, [(TOWERS[0] - H1, YT + H1), (TOWERS[0] - H1, YT - H1), (TOWERS[0] + H1, YT - H1), *HOLLOW, (TOWERS[1] - H1, YT - H1), (TOWERS[1] + H1, YT - H1), (TOWERS[1] + H1, YT + H1)], CORN[2], CORN[1], CORN[0])
    with k.use("wall"):                                            # closes the slit to the convent, whose wall lies further out than the tower
        k.box(0.5, 1.5, 11.0 - FOOT, TOWERS[0] - H1 - 0.2, YT - 1.0, FOOT)
    k.lamp(-1.6, -17.2, 2.8, 7); k.lamp(1.6, -17.2, 2.8, 7)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 860), views=[
            ((0, -46, 1.3), (0, -17, 17), 62), ((-33, -38, 1.3), (-3, -17, 16), 56), ((8, -40, 1.3), (0, -17, 6), 36),
            ((-14, -40, 3), (-3, -17, 27), 40), ((45, 55, 45), (0, 0, 14), 42), ((-50, 40, 45), (-2, 0, 14), 45)])
    else:
        s8.export("franciscan_church_margit", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w249858428", "w1512632221", "w1512632220", "w1512632222"], rays=(56, 32, 24),
                  info={"name": "Országúti Szent István első vértanú Ferences templom", "year": "1770", "architect": "Máté Nöpauer"})
