"""The two long hotels on the Danube promenade: Marriott (1969, right) and InterContinental (1981, left).

Dimensions
- Outlines: OpenStreetMap w191243451 (Marriott, with its building:part polygons, which give the stepped plan of the bedroom block) and w24050409 (InterContinental).
- Heights: scaled in the photographs with the lengths of 126 m and 114 m, which agrees with docs/landmarks.md within 1 m: Marriott roof 40.8 m, top block 51.2 m, nine storeys of balconies
  2.95 m high from 14.2 m up, base 11.2 m; InterContinental roof 36 m, top block 43.3 m, nine storeys of 2.95 m.
- Guessed: the folds of the InterContinental front (read from photograph 02), both back sides, everything behind the shop windows.

Both houses have their own level of the ground: the terrain of the game lies lower along the Marriott.

run: python landmarks/promenade_hotels.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export, rect  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 636.50, -205.49, 246.6
site = Site(E, N, FRONT)
ZM, ZI = float(site.ground(140, -21)), float(site.ground(-150, -21))                  # the promenade before each house
ROOM = 4.0                                                         # width of a hotel room, guessed from the posts of the front
STOREY = 2.95


def materials(k):
    k.material("travertine", "#b3a998", pattern="ashlar", size=(1.2, 0.62), line=0.01, vary=0.12, color2="#8c8373")
    k.material("concrete", "#aca597", pattern="ashlar", size=(2.4, 1.5), line=0.02, vary=0.08, color2="#8b8578")
    k.material("olive", "#6f6a47", rough=0.45, metal=0.35, vary=0.1)
    k.material("rail", "#8c8a63", rough=0.3, metal=0.3, vary=0.08)
    k.material("rooms", "#3d4a47", rough=0.08, kind="window", pattern="panes", size=(1.2, 2.5), color2="#8d8765", line=0.07, lit=0.55)
    k.material("bronze", "#5f4e3f", rough=0.4, metal=0.35, pattern="seams", size=(1.6, 1.2), line=0.012, vary=0.1)
    k.material("bronzedark", "#3c332c", rough=0.45, metal=0.3, vary=0.08)
    k.material("bronzeglass", "#2b2220", rough=0.06, kind="window", pattern="panes", size=(1.35, 2.2), color2="#8d7759", line=0.16, lit=0.5)
    k.material("shop", "#1b2326", rough=0.06, kind="window", pattern="panes", size=(1.7, 3.4), color2="#4b4a44", line=0.07, lit=1.0)
    k.material("roof", "#7d7b75", vary=0.13)
    k.material("dark", "#1d1f20", rough=0.7)
    k.material("steps", "#9c968a", pattern="ashlar", size=(1.6, 0.16), line=0.008, vary=0.1)
    k.material("red", "#a51f24", rough=0.4, kind="light", lit=0.4)
    k.material("white", "#e6e4dc", rough=0.4, kind="light", lit=0.6)
    k.material("steel", "#8d9092", rough=0.4, metal=0.6, vary=0.05)


def sheet(k, path, z0, z1, mat, aux=0.0, uv0=0.0):
    """Upright surface along a path (outside on the right) as one strip with a running pattern."""
    u = uv0
    with k.use(mat):
        for a, b in zip(path[:-1], path[1:]):
            L = math.dist(a, b)
            k.mesh([[*a, z0], [*b, z0], [*b, z1], [*a, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[u, 0], [u + L, 0], [u + L, z1 - z0], [u, z1 - z0]], aux=aux or k.rng.random())
            u += L


def saw(a, b, step=7.2, out=0.95):
    """Line from a to b as a zigzag of slanted balconies."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    if L < 5:
        return [tuple(a), tuple(b)]
    u = (b - a) / L
    n = np.array([u[1], -u[0]])
    m = max(1, round(L / step))
    pts = []
    for i in range(m):
        p, q, r = a + u * L * i / m, a + u * L * (i + 0.5) / m, a + u * L * (i + 1) / m
        pts += [tuple(p), tuple(q + n * out)]
    return pts + [tuple(b)]


# ---- Marriott -------------------------------------------------------------------------------------------------------------------------------
def rooms(k, path, z0, n, mat, below=0.0):
    """Glass front of n storeys along a path, room by room: the shader lights a window by its number (aux), so one sheet would be lit or dark as a whole.
    below: how far the lowest storey reaches under z0."""
    width = ROOM if k.lod < 2 else 3 * ROOM
    u = 0.0
    with k.use(mat):
        for a, b in zip(path[:-1], path[1:]):
            L = math.dist(a, b)
            m = max(1, round(L / width))
            for i in range(m):
                p, q = ([a[c] + (b[c] - a[c]) * t for c in (0, 1)] for t in (i / m, (i + 1) / m))
                u0, u1 = u + L * i / m, u + L * (i + 1) / m
                for j in range(n):
                    lo, hi = z0 + j * STOREY - (0 if j else below), z0 + (j + 1) * STOREY
                    k.mesh([[*p, lo], [*q, lo], [*q, hi], [*p, hi]], [[0, 1, 2], [0, 2, 3]], uv=[[u0, lo - z0 + below], [u1, lo - z0 + below], [u1, hi - z0 + below], [u0, hi - z0 + below]],
                           aux=np.random.default_rng([int((u0 + u1) / 2 / width), j]).random())
            u += L


LOW = [(96.8, -17.6), (158.1, -17.9), (175.2, -18.3), (192.0, -18.7), (192.1, -17.2), (204.0, -17.5), (204.7, 10.6), (204.7, 19.0), (95.0, 19.0), (95.1, -4.6), (97.0, -4.7)]
RIVER = [(95.0, 10.0), (105.9, 10.0), (105.9, 9.0), (114.8, 9.0), (114.8, 7.5), (128.6, 7.5), (128.6, 5.2), (136.0, 5.2), (136.0, 3.3), (145.6, 3.3), (145.6, 2.1), (158.6, 2.1), (158.1, -23.8), (175.0, -24.2),
         (175.7, 1.9), (183.3, 1.9), (183.3, 3.7), (186.9, 3.7), (186.9, 4.9), (190.9, 4.9), (190.9, 6.5), (195.3, 6.5), (195.3, 7.5), (199.3, 7.5), (199.3, 10.6), (204.7, 10.5)]
BACK = [(204.7, 10.5), (211.2, 10.4), (211.6, 19.5), (199.6, 20.0), (129.7, 21.6), (124.5, 20.0), (114.7, 20.3), (96.2, 20.0), (85.3, 19.8), (85.4, 13.0), (95.0, 11.6), (95.0, 10.0)]


def marriott(k):
    foot, z0, n = -5.0, 14.2, 9
    top = z0 + n * STOREY
    # room storeys on the river side
    line = []
    for a, b in zip(RIVER[:-1], RIVER[1:]):
        long_ = math.dist(a, b)
        pts = saw(a, b) if long_ > 6 and k.lod < 2 else [a, b]
        line += pts if not line else pts[1:]
    wall = p6._shift(line, -1.25, False)
    rooms(k, wall, z0, n, "rooms", below=0.4); sheet(k, wall, 10.9, z0 - 0.3, "travertine")
    with k.use("travertine"):
        for x in (97.0, 202.5):                                    # blocks that close the base at both ends
            k.box(4.3, 2.2, z0 - foot, x, 11.9, foot)
        for x in (95.7, 203.9):                                    # and the room storeys, behind the last pane
            k.box(1.6, 1.1, top - z0, x, 12.0, z0)
    for i in range(n):
        z = z0 + i * STOREY
        if k.lod == 2:
            with k.use("olive"):
                k.sweep([(-1.2, 0.95), (0, 0.95), (0, -0.2)][::-1], line, z=z)
            continue
        with k.use("olive"):                                       # slab and parapet of bronze sheet, glass rail on it
            k.sweep([(-1.25, -0.25), (-0.1, -0.25), (0.0, -0.1), (0.0, 0.62), (-0.08, 0.62), (-0.08, 0.02), (-1.25, 0.02)] if not k.lod else [(-1.25, -0.25), (0, -0.25), (0, 0.62), (-1.25, 0.62)], line, z=z)
        if not k.lod:
            with k.use("rail"):
                k.sweep([(-0.02, 0.98), (0.05, 0.98), (0.05, 1.05), (-0.02, 1.05)], line, z=z)
    if not k.lod:                                                  # walls between the rooms, seen on edge
        with k.use("olive"):
            for a, b in zip(line[:-1], line[1:]):
                if math.dist(a, b) > 3:
                    q = np.array(b)
                    k.box(0.14, 0.5, top - z0, q[0], q[1] + 1.0, z0, top=False)
    with k.use("travertine"):
        k.sweep([(-1.4, -0.45), (0.15, -0.45), (0.15, 0.35), (-1.4, 0.35)], line, z=top)                                              # edge of the roof
        k.sweep([(-1.3, -1.7), (0.1, -1.7), (0.1, 0.0), (-1.3, 0.0)], line, z=z0 - 0.3)
        # stone slabs at both ends and the back
        for a, b in zip(BACK[:-1], BACK[1:]):
            with k.along(a, b) as L:
                k.wall(L, top + 0.35 - foot, [], z=foot)
                if L > 25 and k.lod < 2:
                    with k.use("shop"):
                        for j in range(round(L / 9.0)):
                            k.box(0.8, 0.06, top - 12, 9.0 * (j + 0.5), -0.02, 9.0, top=False)
                    with k.use("dark"):
                        k.box(L - 6, 0.08, 3.0, L / 2, -0.03, 0.2 - 0.0)
        for x, y in ((88.2, 13.4), (206.4, 12.2)):
            k.box(5.5, 4.0, 1.2, x + 1.2, y + 3, top + 0.3)
    block = shapely.Polygon(RIVER + BACK[1:-1]).buffer(0)
    with k.use("roof"):
        k.flat(block, top + 0.3); k.flat(block, z0 - 0.45, up=False)
    # set back storey with glass and the block with the name
    up = [(118.0, 9.5), (158.5, 4.8), (161.5, -14.0), (173.0, -14.5), (174.5, 4.5), (187.0, 7.5), (187.0, 14.0), (118.0, 16.0)]
    if k.lod < 2:
        sheet(k, up + up[:1], top + 0.3, top + 3.0, "rooms", 0.4)
    with k.use("travertine"):
        k.prism(p6._shift(up, 0.9, True), top + 3.0, top + 4.0, bottom=True)
        tower = [(160.6, -1.0), (173.2, -1.0), (173.2, 12.5), (160.6, 12.5)]
        k.prism(tower, top + 0.3, 51.2)
        k.box(7.0, 5.0, 4.0, 122.5, 13.0, top + 0.3)
    if not k.lod:
        with k.use("red"):
            with k.at(166.9, -1.02, 0):
                p6.letters(k, "Marriott", 0, 48.0, 2.0, 0.12, 8.8, "DejaVu Sans")
            with k.at(160.58, 5.7, 0, yaw=-90):
                p6.letters(k, "Marriott", 0, 48.0, 2.0, 0.12, 8.8, "DejaVu Sans")
        with k.use("steel"):
            for x, y, h in ((162, 1, 4.5), (171, 2, 6), (166, 10, 3.2), (121, 13, 5), (124, 14, 4)):
                k.cylinder(0.09, h, x, y, 51.2 if x > 150 else top + 4.2, 6)
    # base: two storeys of glass behind heavy stone bands
    def layer(d, a, b, mat):
        sheet(k, p6._shift(LOW, d, True) + p6._shift(LOW, d, True)[:1], a, b, mat, 0.7)
    layer(-3.2, foot, 3.7, "shop"); layer(-1.6, 5.4, 8.7, "shop")
    with k.use("travertine"):
        for a, b, d in ((3.6, 5.4, 0.0), (8.6, 11.2, 0.35)):
            q = p6._shift(LOW, d, True)
            k.prism(q, a, b, bottom=True, top=False)
        with k.use("roof"):
            k.flat(LOW, 5.41) if k.lod < 2 else None
            k.flat(p6._shift(LOW, 0.35, True), 11.2)
        k.prism(p6._shift(LOW, 0.0, True), foot, 0.5)              # terrace before the ground floor
        for x in np.arange(100, 204, 8.6):                         # piers of the ground floor
            if k.lod < 2:
                k.box(1.6, 1.0, 3.2, x, -15.2, 0.45, top=False)
        # front block over the promenade
        k.prism([(158.6, -31.4), (174.2, -31.8), (174.6, -17.0), (158.3, -17.0)], 10.6, 13.6, bottom=True)
        for x in (160.5, 172.5):
            k.box(1.2, 1.2, 11.6 + 5, x, -30.0, foot, top=False)
        if k.lod < 2:
            k.prism([(160.2, -29.4), (172.6, -29.6), (172.9, -17.0), (160.0, -17.0)], 3.6, 5.2, bottom=True)
    sheet(k, [(159.6, -17.0), (159.8, -29.0), (173.0, -29.3), (173.2, -17.0)], 5.2, 10.6, "shop", 0.7)
    if k.lod < 2:
        with k.use("rail"):                                        # glass rail with its bar on the terrace of the first floor
            q = p6._shift(LOW, -0.15, True)
            for a, b in zip(q[:5], q[1:6]):
                with k.along(a, b, 5.4) as L:
                    k.box(L, 0.05, 0.06, L / 2, 0, 0.95, bottom=True)
                    for j in range(max(2, round(L / 2.4)) + 1):
                        k.box(0.05, 0.05, 0.95, L * j / max(2, round(L / 2.4)), 0, 0)
        with k.use("steps"):
            for x, w in ((104.0, 9.0), (147.0, 14.0), (186.0, 8.0)):
                with k.at(x, -19.65, 0):
                    k.stairs(w, 5, 0.1, 0.4, 0)
        for x in np.arange(100, 204, 8.6):
            k.lamp(x + 4.3, -16.4, 3.3, 5)


# ---- InterContinental -----------------------------------------------------------------------------------------------------------------------
FOLD = [(-201.0, -7.6), (-196.0, -10.8), (-187.0, -10.5), (-183.0, -13.6), (-157.0, -12.8), (-144.0, -16.4), (-133.0, -16.0), (-128.5, -18.4), (-98.6, -17.6)]
REAR = [(-99.4, 19.2), (-133.0, 18.2), (-137.0, 15.6), (-166.0, 14.8), (-170.0, 17.2), (-200.0, 16.2)]
PODIUM = [(-210.4, -13.3), (-188.9, -12.6), (-188.8, -16.4), (-150.0, -15.2), (-149.9, -18.8), (-124.7, -18.0), (-122.9, -19.3), (-97.4, -18.5), (-98.5, 20.0), (-200.8, 16.9), (-200.7, 12.6), (-208.2, 12.4), (-208.0, 2.7), (-210.9, 2.6)]


def bands(k, path, z0, n):
    """Storeys of bronze sheet and dark glass along a folded front."""
    rooms(k, p6._shift(path, -0.42, False), z0, n, "bronzeglass")
    with k.use("bronze"), p6.kept(k):                              # without them the house would turn black in the distance
        for i in range(n + 1):
            z = z0 + i * STOREY
            k.sweep(([(-0.45, -0.35), (0, -0.35), (0.12, -0.2), (0.12, -0.05), (0, 0.05), (0, 0.62), (-0.45, 0.62)], [(-0.45, -0.35), (0, -0.35), (0, 0.62), (-0.45, 0.62)], [(0, -0.35), (0, 0.62)])[k.lod], path, z=z)
    if not k.lod:                                                  # pairs of light posts between the rooms
        with k.use("rail"):
            for a, b in zip(path[:-1], path[1:]):
                with k.along(a, b) as L:
                    m = max(1, round(L / 4.0))
                    for j in range(m + 1):
                        k.box(0.16, 0.36, n * STOREY, min(max(L * j / m, 0.1), L - 0.1), 0.24, z0, top=False)


def intercontinental(k):
    foot, z0, n = -4.0, 8.2, 9
    top = z0 + n * STOREY
    bands(k, FOLD, z0, n); bands(k, REAR, z0, n)
    with k.use("concrete"):                                        # blank ends with joints
        for a, b, w in ((FOLD[-1], REAR[0], 1.0), (REAR[-1], FOLD[0], 1.0)):
            with k.along(a, b) as L:
                k.wall(L, top + 0.64 - 7.4, [], z=7.4)
                if k.lod < 2:
                    with k.use("bronzedark"):
                        k.box(1.2, 0.1, top - 8, L * 0.5, -0.03, 8.0)
    body = shapely.Polygon(FOLD + REAR).buffer(0)
    with k.use("roof"):
        k.flat(body, top + 0.62)
    # set back storey, top block with a round stair
    up = [(-192.0, -6.0), (-157.0, -7.6), (-143.0, -11.0), (-112.0, -11.5), (-112.0, 11.0), (-192.0, 10.0)]
    with k.use("bronze"):
        k.prism(up, top + 0.5, top + 1.9, top=False); k.prism(p6._shift(up, 0.25, True), top + 2.6, top + 3.2, bottom=True)
    sheet(k, p6._shift(up, -0.2, True) + p6._shift(up, -0.2, True)[:1], top + 1.8, top + 3.0, "bronzeglass", 0.6)
    with k.use("bronzedark"):
        k.prism([(-187.0, -3.0), (-168.0, -3.0), (-168.0, 7.0), (-187.0, 7.0)], 38.6, 43.3)
    with k.use("bronze"):
        k.cylinder(3.4, 4.9, -179.0, -3.2, 38.6, 18)
    with k.use("concrete"):
        for x in (-187.3, -167.7):
            k.box(0.7, 8.0, 5.0, x, 2.0, 38.6)
    if not k.lod:
        with k.use("white"):
            with k.at(-201.05, 4.3, 0, yaw=-89):
                p6.letters(k, "INTERCONTINENTAL", 0, top - 2.6, 1.2, 0.12, 13.5, "DejaVu Sans")
            with k.at(-113.0 - 9, -11.85, 0, yaw=1):
                p6.letters(k, "INTERCONTINENTAL", 0, top + 3.4, 1.3, 0.12, 13.5, "DejaVu Sans")
        with k.use("steel"):
            for x, h in ((-185, 5), (-170, 7), (-140, 3)):
                k.cylinder(0.08, h, x, 3, 43.3 if x < -160 else 38.6, 6)
    # base: dark glass between two light bands, terrace before it
    q = lambda d: p6._shift(PODIUM, d, True)
    sheet(k, q(-2.2) + q(-2.2)[:1], foot, 3.4, "shop", 0.7); sheet(k, q(-1.0) + q(-1.0)[:1], 4.6, 7.0, "shop", 0.7)
    with k.use("concrete"):
        k.prism(PODIUM, 3.3, 4.7, bottom=True)
        k.prism(PODIUM, foot, 0.3)
        if k.lod < 2:
            for i in range(14):
                x = -205 + 8.1 * i
                k.box(0.9, 0.9, 3.2, x, -10.6 if x < -190 else -13.4 if x < -150 else -16.2, 0.2, top=False)
    with k.use("bronzedark"):
        k.prism(q(0.3), 7.0, 8.0, bottom=True, top=False)
    with k.use("roof"):
        k.flat(q(0.3), 8.0)
    for i in range(13):
        x = -201 + 8.1 * i
        k.lamp(x, -13.5 if x < -190 else -15.5 if x < -150 else -18.5, 3.0, 5)


def build(k):
    materials(k)
    with k.at(0, 0, ZM):
        marriott(k)
    with k.at(0, 0, ZI):
        intercontinental(k)


if __name__ == "__main__":
    p6.refine(4.0, 40.0, 0.25, 2)
    if sys.argv[1:2] == ["preview"]:
        views = [((110, -330, 12 + ZM), (150, 0, 22 + ZM), 24), ((72, -48, 2 + ZM), (122, 0, 16 + ZM), 72), ((-270, -100, 14 + ZI), (-160, 0, 16 + ZI), 48), ((60, 150, 90), (140, 0, 15), 50)]
        preview(build, sys.argv[2], views, (640, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        export("promenade_hotels", build, e=E, n=N, front=FRONT, replaces=["w191243451", "w24050409"], info={"name": "Danube promenade hotels", "local": "Marriott és InterContinental szálló", "year": 1969, "architect": "József Finta"})
