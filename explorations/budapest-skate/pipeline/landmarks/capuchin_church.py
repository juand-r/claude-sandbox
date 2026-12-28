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
import shared_group8 as s8  # noqa: E402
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
    k.material("plaster", "#c9b19c", vary=0.1)
    k.material("trim", "#dcd3c3", vary=0.1)
    k.material("stone", "#b5aa99", pattern="ashlar", size=(1.1, 0.55), line=0.012, color2="#8b8172", vary=0.14)
    k.material("tiles", "#8a4c39", pattern="tiles", size=(0.24, 0.3), line=0.015, color2="#6f3d2c", vary=0.2)
    k.material("spire", "#7b8883", rough=0.6, metal=0.3, pattern="seams", size=(0.5, 1.6), line=0.02, color2="#5c6864", vary=0.15)
    k.material("sheet", "#7c8482", rough=0.6, metal=0.3)
    k.material("glass", "#3a3f42", rough=0.2, kind="window", pattern="panes", size=(0.42, 0.7), line=0.035, color2="#23282b", lit=0.3)
    k.material("louvre", "#3a332c", pattern="planks", size=(4.0, 0.2), line=0.04, color2="#1b1713", vary=0.1)
    k.material("door", "#533229", rough=0.6, pattern="planks", size=(0.4, 4.0), line=0.02, color2="#3c1b17", vary=0.1)
    k.material("statue", "#d9d5cb", vary=0.08)
    k.material("shadow", "#6d6055", vary=0.1)
    k.material("iron", "#3b4a44", rough=0.6, metal=0.4)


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
            k.wall(L, EAVES - FOOT, ops, 0.35, 0, FOOT, reveal="trim")
        with k.use("stone"):
            s8.block(k, 0, L, FOOT, 0.35 if niche_at is None else -0.3, 0.12)
        with k.use("trim"):
            for x, o in zip(places, ops):
                s8.frame(k, o, 0.42, 0.12)
            k.cornice([(0, 0), (L, 0)], 0.2, 0.32, BAND, kind="string")
            k.cornice([(0, 0), (L, 0)], 0.62, 0.55, EAVES - 0.55)
            s8.block(k, 0, L, EAVES - 1.62, EAVES - 1.5, 0.12)
            if k.lod == 0:
                bay = L / 7
                for i in range(7):                                           # groups of hanging strips between panels
                    trefoil_panel(k, bay * i + 0.5, EAVES - 1.05, 0.3)
                    for j in range(11):
                        x = bay * i + 1.15 + j * (bay - 1.4) / 11
                        s8.block(k, x, x + 0.22, EAVES - 1.35, EAVES - 0.55, 0.12)
        # portal
        with k.at(door_at, 0, 0):
            w, d = 3.05, 1.4
            with k.use("trim"):
                op = arched(0, -1.0, 2.0, 4.0, "door")
                with k.at(0, -d, 0):
                    with k.use("plaster"):
                        k.wall(2 * w, BAND + 0.1 - FOOT, [op], 0.6, -w, FOOT, reveal="trim")
                    s8.frame(k, op, 0.4, 0.14)
                    for s in (-1, 1):
                        s8.block(k, s * (w - 0.45) - 0.4, s * (w - 0.45) + 0.4, FOOT, BAND, 0.22)
                    s8.relief(k, Polygon([(-1.75, BAND - 0.2), (1.75, BAND - 0.2), (1.75, BAND + 0.1), (0, BAND + 1.35), (-1.75, BAND + 0.1)]), 0.3)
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
                    k.statue(2.3, "robe", niche_at, -0.5, 0.0, res=0.06, tris=360)


def turret(k, x):
    """Eight-sided post at a corner of the front, with a white pinnacle."""
    with k.at(x, Y0, 0):
        ring = lambda r: [(r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8 if k.lod < 2 else 4)]
        with k.use("plaster"):
            k.prism(ring(0.86), 4.2, 12.5, top=False)
        with k.use("trim"):
            k.prism(ring(1.0), FOOT, 4.2, top=True)
            if k.lod == 0:
                for i in range(8):                                           # raised edges of the shaft
                    a = math.radians(22.5 + 45 * i)
                    with k.at(0.86 * math.cos(a), 0.86 * math.sin(a), 0, yaw=22.5 + 45 * i + 90):
                        k.box(0.2, 0.1, 7.6, 0, 0, 4.6, top=False)
            k.prism(ring(1.02), 12.0, 12.5, top=True, bottom=True)
            k.prism(ring(1.2), 12.5, 13.2, top=True, bottom=True)
        with k.use("statue"):
            k.frustum(ring(0.86), 1.9, 0.78, z=13.2, top=True)
            k.prism(ring(0.6), 15.1, 17.3, top=False)
            if k.lod == 0:
                for i in range(8):                                           # little gables and dark slots
                    with k.at(yaw=45 * i):
                        with k.at(0, -0.6, 0):
                            s8.relief(k, Polygon([(-0.26, 17.0), (0.26, 17.0), (0, 17.75)]), 0.12)
                            with k.use("shadow"):
                                s8.relief(k, Polygon([(-0.1, 15.5), (0.1, 15.5), (0.1, 16.7), (0, 16.95), (-0.1, 16.7)]), 0.01)
            k.pyramid(ring(0.6), 3.2, z=17.3)
            if k.lod < 2:
                s4.cross(k, 1.0, "statue", 0, 0, 20.4, t=0.14)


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
            k.wall(2 * HALF, 1, ops, 0.4, outline=outline, reveal="trim")
        with k.use("stone"):
            s8.block(k, -HALF, HALF, FOOT, -0.2, 0.14)
        with k.use("trim"):
            for o in ops:
                s8.frame(k, o, 0.34, 0.16)
            k.cornice([(-HALF, 0), (HALF, 0)], 0.24, 0.36, BAND, kind="string")
            s8.block(k, -2.0, -1.4, FOOT, 3.9, 0.35); s8.block(k, 1.4, 2.0, FOOT, 3.9, 0.35)
            for s in (-1, 1):
                s8.block(k, s * 5.6 - 0.5, s * 5.6 + 0.5, 0.4, 3.2, 0.06)    # sunk fields beside the door, drawn as raised ones
                for i in range(5):
                    x = s * (HALF - 0.95 - STEP * (i + 0.5))
                    z = tops[i]
                    if k.lod < 2:
                        k.box(STEP * 1.04, 0.62, 0.3, x, 0.05, z - 0.22, bottom=True)                     # lid of the step
                        s8.block(k, x - STEP / 2, x + STEP / 2, z - 1.25, z - 0.2, 0.2)
                        e = x + s * (STEP / 2 - 0.14)
                        s8.block(k, e - 0.15, e + 0.15, z - 3.0, z - 0.2, 0.3)
                    if k.lod == 0:
                        trefoil = Polygon(s4.circle(x, z - 0.72, 0.3, 8))
                        with k.at(0, -0.2, 0):
                            with k.use("shadow"):
                                s8.relief(k, trefoil, 0.012)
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
                with k.use("shadow"):
                    s8.relief(k, Polygon(s4.circle(0, 20.7, 0.5, 10)), 0.115)
            else:
                k.face([(-TOWER, 0, 14.2), (TOWER, 0, 14.2), (TOWER, 0, BELFRY), (-TOWER, 0, BELFRY)])
        if k.lod < 2:
            with k.use("statue"), k.nocollide():
                k.statue(2.9, "robe", 0, 0.3, 14.05, res=0.06, tris=520)
    with k.use("trim"):
        for a, b in ((c[1], c[2]), (c[2], c[3]), (c[3], c[0])):
            with k.along(a, b) as L:
                k.face([[0, 0, 14.2], [L, 0, 14.2], [L, 0, BELFRY], [0, 0, BELFRY]])
        k.flat(c, 14.2, up=False)
        k.cornice(c, 0.42, 0.7, BELFRY - 0.35, closed=True)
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
                if k.lod == 0:
                    s8.relief(k, Polygon(s4.circle(m, 30.6, 0.42, 10)).difference(Polygon(s4.circle(m, 30.6, 0.27, 10))), 0.12)
                    for s in (-1, 1):
                        s8.relief(k, Polygon(s4.circle(m + s * 0.95, 29.9, 0.2, 8)), 0.08)
            with k.use("spire"):                                             # roof of the gable
                q = TOWER * 0.9
                k.face([[-0.2, 0, eaves], [m, 0, GABLE], [m, q, GABLE]]); k.face([[L + 0.2, 0, eaves], [m, q, GABLE], [m, 0, GABLE]])
    with k.at(0, Y0 - d + TOWER, 0):
        n = 8
        ring = [(1.62 * math.cos(math.radians(22.5 + 45 * i)), 1.62 * math.sin(math.radians(22.5 + 45 * i))) for i in range(n)]
        with k.use("spire"):
            k.pyramid(ring, BALL - 31.2, z=31.2)
            k.sphere(0.34, z=BALL, n=8)
        if k.lod < 2:
            s4.cross(k, 2.3, "iron", 0, 0, BALL + 0.25, t=0.14)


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
    with k.use("sheet"):
        k.flat([(a[0], y0), (b[0], y0), (b[0], y1), (a[0], y1)], EAVES - 0.02, up=False)
    with k.use("plaster"):
        k.box(1.0, 0.8, 7.0, 5.4, 12.0, 15.5)                                # chimney
        with k.along((HALF, Y1), (-HALF, Y1)) as L:
            k.face([[0, 0, FOOT], [L, 0, FOOT], [L, 0, EAVES], [0, 0, EAVES]])


def build(k):
    materials(k)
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
