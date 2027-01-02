"""Former Capuchin church, Fo utca 32 (church of Saint Elisabeth of the House of Arpad): baroque hall of 1703-1716, front, tower and trim in the romantic style of 1856.

Measured: outline from the map (hall 17.1 x 42.5 m, portals on both sides 1.4 to 1.7 m deep). Heights from photograph 07 of 2015 (focal length known, taken 65 m from the side to Corvin ter),
checked with photograph 03 of 2009 (camera solved with the outline, 6 pixels off): eaves 12.8, ridge 21.3, foot of the belfry 23.2, gables of the belfry 32.9, ball 42.8, cross 45.3 m; windows 6.1 m apart.
Front from photograph 04 of 2004: gable with five steps on each side, corner turrets, niche of the saint, rose panel, group of three windows.
Guessed: the door of the front (only half of it can be seen from the side on photograph 03), the back.

z = 0 lies 106.21 m above the sea; the pavement of Fo utca is at -1.3 m, the ground rises to +3 m at the back.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_4 as s4  # noqa: E402
import shared_14 as s14  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import arched, preview, rect, round_  # noqa: E402

E, N, FRONT, GROUND = -124.9, 473.9, 68.4, 106.21
HALF, Y0, Y1 = 8.58, -20.93, 21.52                       # half width, front and back of the hall
FOOT = -3.2
BAND, SILL, HEAD = 4.2, 4.5, 8.7                         # string course, windows of the sides
EAVES, RIDGE = 12.8, 21.3
WINDOWS = [-17.0, -10.9, -4.8, 1.3, 7.4, 13.5]           # places of the side windows, y
TOWER, BELFRY, GABLE, BALL = 2.35, 23.2, 32.9, 42.8      # half width of the tower, foot and gables of the belfry, ball on the spire
STEP = (HALF - 0.95 - TOWER) / 5                         # width of a step of the gable


def materials(k):
    """Painted plaster, clean on the walls (roughness below 0.7: no streaks of old stone, see weathered() in models.js); the carved tops of the front are black with soot."""
    k.material("plaster", "#cdb19b", rough=0.68, vary=0.05)
    k.material("trim", "#e2d8c8", rough=0.68, vary=0.05)
    k.material("sooty", "#665c4f", vary=0.25)
    k.material("stone", "#c2b7a4", pattern="ashlar", size=(1.1, 0.55), line=0.012, color2="#978d7b", vary=0.14)
    k.material("tiles", "#a5503a", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#7a3a29", vary=0.2)
    k.material("spire", "#8d9995", rough=0.6, metal=0.3, pattern="seams", size=(0.5, 1.6), line=0.02, color2="#69756f", vary=0.15)
    k.material("sheet", "#7c8482", rough=0.6, metal=0.3)
    k.material("glass", "#2c3031", rough=0.2, kind="window", pattern="panes", size=(0.56, 0.7), line=0.055, color2="#67645b", lit=0.3)
    k.material("louvre", "#3a2e24", pattern="planks", size=(4.0, 0.2), line=0.04, color2="#17120f", vary=0.1)
    k.material("door", "#6a3527", rough=0.6, pattern="planks", size=(0.34, 4.0), line=0.03, color2="#43201a", vary=0.1)
    k.material("gate", "#c9bd9f", rough=0.6, pattern="planks", size=(0.5, 4.0), line=0.03, color2="#8b8068", vary=0.06)
    k.material("statue", "#e1dcd2", rough=0.72, vary=0.06)
    k.material("old_statue", "#7c7263", vary=0.2)
    k.material("shadow", "#4a423a", vary=0.1)
    k.material("iron", "#2f3633", rough=0.6, metal=0.4)
    k.material("pipe", "#8b5b3d", rough=0.6, metal=0.3)
    k.material("patina", "#5b9380", rough=0.6, metal=0.2)
    k.material("green", "#3c5230", vary=0.35)


def o2(op, w):
    """Ring of width w round an opening."""
    return op[0].buffer(w, join_style="mitre").difference(op[0])


def trefoil_panel(k, x, z, r):
    """Round sunk panel with four leaves, drawn as a ring."""
    if k.lod:
        return
    s8.relief(k, Polygon(s4.circle(x, z, r, 10)).difference(Polygon(s4.foil(x, z, r * 0.78, 4, 5))), 0.05)


def side(k, a, b, places, door_at, niche_at):
    """Long wall: string course, tall round windows, frieze of short hanging strips under the eaves. places: windows measured from a."""
    with k.along(a, b) as L:
        ops = [arched(x, SILL + 0.35, 1.7, HEAD - SILL - 0.35) for x in places]
        with k.use("plaster"):
            k.wall(L, EAVES - FOOT, kb.pierced(k, ops, 0.5, "glass", 3, 6, False), 0.5, 0, FOOT, reveal="trim")
        with k.use("stone"):
            s8.block(k, 0, L, FOOT, 0.35 if niche_at is None else -0.3, 0.12)
        with k.use("trim"):
            for x, o in zip(places, ops):
                s8.frame(k, o, 0.42, 0.12)
                if k.lod == 0:                                               # a second, higher step next to the glass and the sill
                    s8.relief(k, o[0].buffer(0.16, join_style="mitre").difference(o[0]).intersection(s8.box_poly(x - 2, SILL + 0.35, x + 2, HEAD + 2)), 0.2)
                s8.sill(k, x, SILL + 0.35, 2.7, 0.24, 0.16)
            k.cornice([(0, 0), (L, 0)], 0.2, 0.32, BAND, kind="string")
            k.cornice([(0, 0), (L, 0)], 0.62, 0.55, EAVES - 0.55)
            s8.block(k, 0, L, EAVES - 1.62, EAVES - 1.5, 0.12)
            if k.lod == 0:
                bay = L / 7
                s8.relief(k, [(0, EAVES - 1.5), (L, EAVES - 1.5), (L, EAVES - 0.55), (0, EAVES - 0.55)], 0.05)
                for i in range(7):                                           # groups of hanging strips between panels
                    with k.at(0, -0.05, 0):
                        trefoil_panel(k, bay * i + 0.5, EAVES - 1.05, 0.3)
                        for j in range(13):
                            x = bay * i + 1.1 + j * (bay - 1.3) / 13
                            s8.block(k, x, x + 0.16, EAVES - 1.2, EAVES - 0.55, 0.14)
        if k.lod == 0:
            with k.use("sheet"):                                             # gutter
                k.sweep([(0.58, 0), (0.76, 0), (0.8, 0.16), (0.62, 0.16)], [(0, 0), (L, 0)], z=EAVES - 0.1)
            with k.use("pipe"):
                for x in (1.15, L - 1.15) if niche_at is not None else (1.15,):
                    k.box(0.14, 0.14, EAVES - 0.4 - FOOT, x, -0.14, FOOT)
        # portal
        with k.at(door_at, 0, 0):
            w, d = 3.05, 1.4
            with k.use("trim"):
                op = arched(0, -1.0, 2.2, 4.3, "door")
                with k.at(0, -d, 0):
                    if k.lod == 0:                                           # leaves of the door with fields, light above them
                        with k.at(0, 0.56, 0):
                            with k.use("glass"):
                                s14.sheet(k, op[0].intersection(s8.box_poly(-1.2, 2.25, 1.2, 4)), -0.02)
                            with k.use("door"):
                                s8.block(k, -1.1, 1.1, 2.12, 2.28, 0.1); s8.block(k, -0.07, 0.07, -1.0, 2.2, 0.08)
                                for u in (-0.56, 0.56):
                                    for z0, z1 in ((-0.85, 0.05), (0.2, 1.3), (1.42, 2.02)):
                                        kb.panel(k, u - 0.4, u + 0.4, z0, z1, 0.07, 0.05)
                    with k.use("plaster"):
                        k.wall(2 * w, BAND + 0.1 - FOOT, [op], 0.6, -w, FOOT, reveal="trim")
                    s8.frame(k, op, 0.4, 0.14)
                    for s in (-1, 1):
                        s8.block(k, s * (w - 0.45) - 0.4, s * (w - 0.45) + 0.4, FOOT, BAND, 0.22)
                    s8.relief(k, Polygon([(-1.85, BAND - 0.2), (1.85, BAND - 0.2), (1.85, BAND + 0.1), (0, BAND + 1.35), (-1.85, BAND + 0.1)]), 0.3)
                    for s in (-1, 1) if k.lod < 2 else ():                   # edges of the gable
                        k.beam((s * 2.05, -0.3, BAND + 0.12), (0, -0.3, BAND + 1.55), 0.42, 0.24)
                    if k.lod == 0:
                        kb.boss(k, kb.oval(0, BAND + 0.5, 0.3, 0.3, 8), 0.14, -0.3, 0.06)
                    k.cornice([(-w, d), (-w, 0), (w, 0), (w, d)], 0.22, 0.32, BAND - 0.1, kind="string")
                for s in (-1, 1):                                            # its two flanks
                    x = s * w
                    q = [(x, -d, FOOT), (x, 0, FOOT), (x, 0, BAND + 0.1), (x, -d, BAND + 0.1)]
                    k.face(q if s > 0 else q[::-1])
            with k.use("sheet"):
                k.flat(shapely.box(-w - 0.15, -d - 0.15, w + 0.15, 0), BAND + 0.2)
            if k.lod < 2:
                with k.use("statue"):
                    s4.cross(k, 1.5, "statue", 0, -d + 0.1, BAND + 1.3, t=0.16)
        if niche_at is not None:                                             # white statue in a niche between two trees
            op = arched(niche_at, -0.6, 1.9, 3.9, "blind")
            with k.use("trim"):
                s8.frame(k, op, 0.24, 0.12)
            with k.use("shadow"):
                s8.relief(k, op[0], 0.01)
            if k.lod < 2:
                with k.use("trim"):
                    k.box(1.0, 0.7, 1.0, niche_at, -0.5, -1.0)
                with k.use("statue"), k.nocollide():
                    kb.figure(k, 2.3, niche_at, -0.5, 0.0, 0, "robe", kb.CLOAK, 0.052, 560)
            if k.lod == 0:                                                   # small round roof of sheet metal above it, railing, two clipped trees
                with k.use("iron"):
                    t = np.linspace(0, math.pi, 8)
                    for a, b in zip(t[:-1], t[1:]):
                        p, q = [(niche_at + 1.25 * math.cos(u), 1.9 + 1.25 * math.sin(u)) for u in (a, b)]
                        for f in (1, -1):
                            g = [(p[0], -1.1, p[1]), (p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -1.1, q[1])]
                            k.face(g[::f])
                    k.fence([(niche_at - 4.6, -0.2), (niche_at - 4.6, -2.6), (niche_at + 3.0, -2.6), (niche_at + 3.0, -0.2)], 1.0, -1.25, step=0.28)
                with k.use("green"), k.nocollide():
                    for u in (-2.3, 2.2):
                        k.blobs([(niche_at + u, -1.3, -0.3, 0.75, 0.7, 1.1), (niche_at + u, -1.3, 0.9, 0.6, 0.6, 1.1), (niche_at + u, -1.3, 2.1, 0.35, 0.35, 1.0)], 0.16, 0.3, 160)


def turret(k, x):
    """Eight-sided post at a corner of the front with sunk fields, a dark crown with round holes and an open lantern under a pinnacle."""
    with k.at(x, Y0, 0):
        ring = lambda r: [(r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8 if k.lod < 2 else 4)]
        with k.use("plaster"):
            k.prism(ring(0.86), 4.2, 12.0, top=False)
        with k.use("trim"):
            k.prism(ring(1.0), FOOT, 4.2, top=True)
            if k.lod == 0:
                for i in range(8):                                           # raised edges of the shaft
                    a = math.radians(22.5 + 45 * i)
                    with k.at(0.86 * math.cos(a), 0.86 * math.sin(a), 0, yaw=22.5 + 45 * i + 90):
                        k.box(0.3, 0.14, 7.4, 0, 0, 4.6, top=False)
                k.sweep([(0, 0), (0.12, 0.1), (0.12, 0.2), (0, 0.3)], ring(0.98), closed=True, z=3.9)
            k.prism(ring(1.05), 11.7, 12.6, top=True, bottom=True)
        with k.use("sooty"):
            k.prism(ring(1.24), 12.6, 13.15, top=True, bottom=True)
            if k.lod == 0:
                k.sweep([(0, 0), (0.16, 0.14), (0.16, 0.22), (0, 0.26)], ring(1.05), closed=True, z=12.36)
                for i in range(8):
                    with k.at(yaw=45 * i):
                        with k.at(0, -0.97, 0), k.use("shadow"):
                            s8.relief(k, Polygon(s4.circle(0, 12.05, 0.2, 8)), 0.012)
        with k.use("statue"):
            k.frustum(ring(0.9), 1.9, 0.76, z=13.15, top=True)
            if k.lod:
                k.prism(ring(0.6), 15.05, 17.3, top=False)
            else:
                with k.use("shadow"):
                    k.prism(ring(0.42), 15.05, 17.3, top=False)
                for i in range(8):                                           # posts of the lantern, a little gable over every opening
                    a = math.radians(22.5 + 45 * i)
                    with k.at(0.6 * math.cos(a), 0.6 * math.sin(a), 0, yaw=22.5 + 45 * i + 90):
                        k.box(0.17, 0.17, 2.0, 0, 0.02, 15.05, top=False)
                    with k.at(yaw=45 * i):
                        with k.at(0, -0.5, 0):
                            s8.relief(k, Polygon([(-0.27, 16.85), (-0.12, 16.85), (0, 17.05), (0.12, 16.85), (0.27, 16.85), (0.27, 17.05), (0, 17.75), (-0.27, 17.05)]), 0.16)
            k.pyramid(ring(0.58), 3.1, z=17.3)
            if k.lod == 0:
                k.lathe([(0.1, 19.7), (0.22, 19.85), (0.1, 20.0)], 6)
            if k.lod < 2:
                s4.cross(k, 1.0, "statue", 0, 0, 20.3, t=0.15)


def front(k):
    """Front to Fo utca: stepped gable with hanging posts, the saint in her niche below the tower, three windows, portal."""
    with k.at(0, Y0, 0):
        tops = [14.9 + 1.05 * i for i in range(5)]                          # top of each step, from the corner to the tower
        out = [(-HALF, FOOT), (HALF, FOOT)]
        right = []
        for i in range(5):
            x = HALF - 0.95 - STEP * i
            right += [(x, tops[i]), (x - STEP, tops[i])]
        outline = Polygon([*out, (HALF, 13.0), (HALF - 0.95, 13.0), *right, *[(-x, z) for x, z in right[::-1]], (-HALF + 0.95, 13.0), (-HALF, 13.0)])
        ops = [arched(0, 5.2, 2.0, 6.0), arched(-2.35, 5.2, 1.5, 4.7), arched(2.35, 5.2, 1.5, 4.7), arched(0, -1.15, 2.1, 4.3, "door")]
        with k.use("plaster"):
            k.wall(2 * HALF, 1, kb.pierced(k, ops, 0.45, "glass", 3, 7, False), 0.45, outline=outline, reveal="trim", door="gate")
        with k.use("stone"):
            s8.block(k, -HALF, HALF, FOOT, -0.2, 0.14)
        with k.use("trim"):
            for o in ops:
                s8.frame(k, o, 0.34, 0.16)
                if k.lod == 0:
                    b = o[0].bounds
                    s8.relief(k, o[0].buffer(0.15, join_style="mitre").difference(o[0]).intersection(s8.box_poly(b[0] - 1, b[1], b[2] + 1, b[3] + 1)), 0.26)
            s8.sill(k, 0, 5.2, 7.4, 0.3, 0.2)
            k.cornice([(-HALF, 0), (HALF, 0)], 0.24, 0.36, BAND, kind="string")
            s8.block(k, -2.0, -1.4, FOOT, 3.9, 0.35); s8.block(k, 1.4, 2.0, FOOT, 3.9, 0.35)
            for s in (-1, 1):
                s8.block(k, s * 5.6 - 0.5, s * 5.6 + 0.5, 0.4, 3.2, 0.06)    # sunk fields beside the door, drawn as raised ones
                for i in range(5):
                    x = s * (HALF - 0.95 - STEP * (i + 0.5))
                    z = tops[i]
                    if k.lod < 2:
                        with k.use("sooty"):
                            k.box(STEP * 1.1, 0.72, 0.3, x, 0.05, z - 0.2, bottom=True)                   # lid of the step, black with soot
                        e = x + s * (STEP / 2 - 0.14)
                        s8.block(k, e - 0.15, e + 0.15, z - 3.0, z - 0.2, 0.32)
                    if k.lod == 1:
                        s8.block(k, x - STEP / 2, x + STEP / 2, z - 1.25, z - 0.2, 0.2)
                    if k.lod == 0:
                        h = STEP / 2
                        arc = [(x - 0.36 * math.cos(t), z - 1.72 + 0.36 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
                        plate = Polygon([(x - h, z - 0.2), (x - h, z - 1.72), *arc, (x + h, z - 1.72), (x + h, z - 0.2)])
                        s8.relief(k, plate.difference(Polygon(s4.circle(x, z - 0.78, 0.32, 9))), 0.22)
                        s8.relief(k, Polygon(s4.circle(x, z - 0.78, 0.2, 6)), 0.12)
                        with k.use("sooty"):                                  # ring of the round field, drop at the foot of the post
                            kb.stroke(k, [(x + 0.34 * math.cos(t), z - 0.78 + 0.34 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10)], 0.06, 0.1, -0.2, (1, 1, 1))
                            k.pyramid([(e - 0.13, -0.3), (e + 0.13, -0.3), (e + 0.13, 0), (e - 0.13, 0)][::-1], -0.45, z - 3.0)
                            s8.block(k, e - 0.19, e + 0.19, z - 2.62, z - 2.45, 0.38)
        with k.use("sheet"):                                                 # back of the gable
            k.face([(HALF - 0.9, 0.5, EAVES), (-HALF + 0.9, 0.5, EAVES), (-TOWER, 0.5, tops[-1]), (TOWER, 0.5, tops[-1])])


def tower(k):
    """Square tower that stands out of the gable on two brackets; belfry with four gables and a slender spire."""
    d = 1.35                                                                 # it stands out from the front by this
    c = [(-TOWER, Y0 - d), (TOWER, Y0 - d), (TOWER, Y0 - d + 2 * TOWER), (-TOWER, Y0 - d + 2 * TOWER)]
    zs = 16.3                                                                # springing of the arch over the niche
    with k.at(0, Y0 - d, 0):
        arch = arched(0, 14.0, 2.6, 5.0, "open")
        box = Polygon([(-TOWER, 14.2), (-1.3, 14.2), (-1.3, 14.0), (1.3, 14.0), (1.3, 14.2), (TOWER, 14.2), (TOWER, BELFRY), (-TOWER, BELFRY)])
        with k.use("trim"):
            if k.lod < 2:
                k.wall(1, 1, [arch], 0.7, outline=box.difference(shapely.box(-1.3, 13.9, 1.3, 14.0 + 0.01)))
                for s in (-1, 1):                                            # brackets
                    x = s * (TOWER - 0.45)
                    with k.at(x, d, 0):
                        s8.strip(k, 0.9, 0, 12.4, 1.8, d, ((0, 0), (0.25, 0), (0.45, 0.2), (0.6, 0.55), (1, 0.75), (1, 1)))
                    s8.block(k, x - 0.45, x + 0.45, 14.2, 15.6, 0.1)
                k.box(1.5, 0.9, 0.35, 0, 0.25, 13.7, bottom=True)
                bracket = [(-0.35, 0.0), (0.35, 0.0), (0.35, 0.7), (-0.35, 0.7)]
                k.frustum(bracket, 1.0, 1.8, z=12.7, top=False)
                k.flat(bracket, 12.7, up=False)
                s8.block(k, -0.75, 0.75, 19.9, 21.5, 0.1)
                with k.use("sooty"):
                    s8.relief(k, s8.box_poly(-0.86, 19.8, 0.86, 21.6).difference(s8.box_poly(-0.68, 19.98, 0.68, 21.42)), 0.2)
                    s8.relief(k, Polygon(s4.circle(0, 20.7, 0.62, 12)).difference(Polygon(s4.circle(0, 20.7, 0.45, 12))), 0.2)
                with k.use("shadow"):
                    s8.relief(k, Polygon(s4.circle(0, 20.7, 0.46, 10)), 0.115)
                if k.lod == 0:
                    with k.use("sooty"):
                        for s in (-1, 1):                                    # brackets with round fields and carved ends
                            x = s * (TOWER - 0.45)
                            kb.stroke(k, [(x + 0.24 * math.cos(t), 15.0 + 0.24 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)], 0.07, 0.12, -0.1, (1, 1, 1))
                            k.box(1.02, 0.3, 0.2, x, 0.12, 13.95, bottom=True)
                            kb.palmette(k, x, 12.7, 0.55, 0.2, 3, 1.0, 100)
                            kb.stroke(k, [(x - 0.3, 13.1), (x, 12.9), (x + 0.3, 13.1)], 0.1, 0.3, 1.0)
                        k.box(1.7, 1.0, 0.14, 0, 0.25, 14.02, bottom=True)
                    with k.use("trim"):                                      # front of the small balcony: three fields
                        for x in (-0.5, 0, 0.5):
                            with k.at(0, -0.2, 0):
                                kb.boss(k, kb.oval(x, 13.86, 0.14, 0.12, 6), 0.1)
            else:
                k.face([(-TOWER, 0, 14.2), (TOWER, 0, 14.2), (TOWER, 0, BELFRY), (-TOWER, 0, BELFRY)])
        if k.lod < 2:
            with k.use("old_statue"), k.nocollide():                          # Saint Elisabeth with crown, roses in her apron
                kb.figure(k, 2.9, 0, 0.3, 14.05, 0, "robe", [*kb.CLOAK, (0, 0.02, 1.86, 0.12, 0.12, 0.07), (0.05, -0.26, 1.05, 0.2, 0.12, 0.12), (-0.02, 0.1, 1.55, 0.2, 0.1, 0.25)], 0.053, 640)
        if k.lod == 0:
            with k.use("shadow"), k.at(0, 0.72, 0):
                s14.sheet(k, arched(0, 14.0, 2.6, 5.0)[0], 0.0)
    with k.use("plaster"):
        for a, b in ((c[1], c[2]), (c[2], c[3]), (c[3], c[0])):
            with k.along(a, b) as L:
                k.face([[0, 0, 14.2], [L, 0, 14.2], [L, 0, BELFRY], [0, 0, BELFRY]])
    with k.use("trim"):
        k.flat(c, 14.2, up=False)
        k.cornice(c, 0.34, 0.5, BELFRY - 0.5, closed=True)
        if k.lod < 2:
            with k.use("sooty"):
                k.sweep([(0.3, 0), (0.5, 0.06), (0.52, 0.3), (0, 0.45)], c, closed=True, z=BELFRY - 0.1)
        s8.dentils(k, c, 0.42, 0.24, 0.16, 0.5, z=BELFRY - 0.98, closed=True)
        if k.lod == 0:
            k.sweep([(0, 0), (0.08, 0.02), (0.08, 0.12), (0, 0.14)], c, closed=True, z=BELFRY - 1.15)
    b = [(x * 0.9, Y0 - d + TOWER + (y - (Y0 - d + TOWER)) * 0.9) for x, y in c]
    R = TOWER * 0.9
    eaves = 30.6
    for i in range(4):
        with k.along(b[i], b[(i + 1) % 4]) as L:
            m = L / 2
            shape = Polygon([(0, BELFRY), (L, BELFRY), (L, eaves), (m, GABLE), (0, eaves)])
            op = arched(m, 24.6, 1.25, 4.4)
            with k.use("trim"):
                k.wall(1, 1, [op], 0.3, outline=shape, glass="louvre")
                if k.lod < 2:
                    s8.frame(k, op, 0.26, 0.1)
                    for x in (0.28, L - 0.28):                               # corner strips
                        s8.block(k, x - 0.28, x + 0.28, BELFRY, eaves, 0.12)
                    s8.sill(k, m, 24.6, 1.9, 0.25, 0.2)
                    for s in (-1, 1):                                        # edges of the gable
                        k.beam((m + s * (m + 0.25), -0.12, eaves - 0.05), (m, -0.12, GABLE + 0.12), 0.45, 0.26)
                if k.lod < 2:                                                # coloured field beside and above the opening
                    with k.use("plaster"):
                        s14.sheet(k, Polygon([(m - 1.3, 24.0), (m + 1.3, 24.0), (m + 1.3, 29.35), (m, 30.15), (m - 1.3, 29.35)]).difference(op[0].buffer(0.05)), -0.03)
                if k.lod == 0:
                    for s in (-1, 1):
                        kb.stroke(k, [(m + s * 1.36, 24.0), (m + s * 1.36, 29.4), (m, 30.22)], 0.05, 0.1, 0, (1, 1, 1))
                    s8.relief(k, o2(op, 0.14).intersection(s8.box_poly(m - 2, 24.6, m + 2, 30)), 0.17)
                    s8.relief(k, Polygon(s4.circle(m, 30.75, 0.5, 12)).difference(Polygon(s4.circle(m, 30.75, 0.34, 12))), 0.14)
                    kb.boss(k, kb.oval(m, 30.75, 0.2, 0.2, 8), 0.12)
                    for s in (-1, 1):
                        s8.relief(k, Polygon(s4.circle(m + s * 1.05, 29.95, 0.24, 8)).difference(Polygon(s4.circle(m + s * 1.05, 29.95, 0.14, 8))), 0.1)
                    for q in (-0.9, -0.45, 0, 0.45, 0.9):                     # five short fields that follow the arch of the opening
                        z = 29.35 + 0.42 * math.cos(q * 1.5) - 0.3
                        with k.use("plaster"):
                            s8.block(k, m + q - 0.13, m + q + 0.13, z, z + 0.5 * math.cos(q), 0.04)
                        s8.relief(k, [(m + q - 0.19, z + 0.5 * math.cos(q)), (m + q + 0.19, z + 0.5 * math.cos(q)), (m + q, z + 0.5 * math.cos(q) + 0.16)], 0.1)
            with k.use("spire"):                                             # roof of the gable
                q = TOWER * 0.9
                k.face([[-0.2, 0, eaves], [m, 0, GABLE], [m, q, GABLE]]); k.face([[L + 0.2, 0, eaves], [m, q, GABLE], [m, 0, GABLE]])
    with k.at(0, Y0 - d + TOWER, 0):
        n = 8
        ring = [(1.62 * math.cos(math.radians(22.5 + 45 * i)), 1.62 * math.sin(math.radians(22.5 + 45 * i))) for i in range(n)]
        with k.use("spire"):
            k.pyramid(ring, BALL - 31.2, z=31.2)
        with k.use("patina"):
            k.sphere(0.34, z=BALL, n=8)
            if k.lod == 0:
                k.lathe([(0.12, BALL - 1.0), (0.3, BALL - 0.85), (0.1, BALL - 0.3)], 7)
        if k.lod < 2:
            s4.cross(k, 2.3, "patina", 0, 0, BALL + 0.25, t=0.14)


def roof(k):
    o = 0.55
    hip = 8.4                                                                # the back is hipped
    y0, y1 = Y0 + 0.4, Y1 + o
    a, b = (-HALF - o, EAVES), (HALF + o, EAVES)
    with k.use("tiles"):
        k.face([(b[0], y0, EAVES), (b[0], y1, EAVES), (0, y1 - hip, RIDGE), (0, y0, RIDGE)])
        k.face([(a[0], y1, EAVES), (a[0], y0, EAVES), (0, y0, RIDGE), (0, y1 - hip, RIDGE)])
        k.face([(b[0], y1, EAVES), (a[0], y1, EAVES), (0, y1 - hip, RIDGE)])
        if k.lod == 0:
            k.tube([(0, y0, RIDGE + 0.04), (0, y1 - hip, RIDGE + 0.04)], 0.14, 5, caps=False)
            for s in (-1, 1):                                                # snow guards
                for i in range(int((y1 - y0 - 1) / 0.9)):
                    y, t = y0 + 0.8 + 0.9 * i, 0.9
                    x, z = s * (HALF + o - t), EAVES + t * (RIDGE - EAVES) / (HALF + o)
                    with k.use("iron"):
                        q = [(x, y - 0.08, z), (x, y + 0.08, z), (x, y, z + 0.22)]
                        k.face(q if s > 0 else q[::-1])
    with k.use("sheet"):
        k.flat([(a[0], y0), (b[0], y0), (b[0], y1), (a[0], y1)], EAVES - 0.02, up=False)
    with k.use("plaster"):
        k.box(1.0, 0.8, 7.0, 5.4, 12.0, 15.5)                                # chimney
        with k.along((HALF, Y1), (-HALF, Y1)) as L:
            k.face([[0, 0, FOOT], [L, 0, FOOT], [L, 0, EAVES], [0, 0, EAVES]])


def build(k):
    materials(k)
    kb.calm_walls(k)
    side(k, (HALF, Y0), (HALF, Y1), [y - Y0 for y in WINDOWS], -10.72 - Y0, None)
    side(k, (-HALF, Y1), (-HALF, Y0), [Y1 - y for y in WINDOWS[:3]], Y1 + 10.7, Y1 + 17.0)
    front(k)
    for x in (-HALF, HALF):
        turret(k, x)
    tower(k)
    roof(k)
    k.lamp(0, Y0 - 1.4, 3.2, 14)
    k.flood(-6, Y0 - 9, -1.0, 90, (0, Y0, 12)); k.flood(6, Y0 - 9, -1.0, 90, (0, Y0, 14))


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 760), views=[
            ((-56.8, -34.1, 0.35), (-20, -18, 13), 45), ((6, -40, 0.4), (0, -20, 13), 62), ((70, 6, 1.0), (0, -3, 15), 44),
            ((2, -31, 0.4), (0, -20, 11), 70), ((45, 60, 20), (0, 0, 10), 45), ((30, -60, 45), (0, 0, 10), 45)])
    else:
        s8.export("capuchin_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r3360093"], rays=(56, 32, 24),
                  info={"name": "Szent Erzsébet Church (Capuchin church)", "year": "1716"})
