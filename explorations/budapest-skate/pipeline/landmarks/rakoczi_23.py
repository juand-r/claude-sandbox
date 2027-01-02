"""House Rakoczi ut 23, left of the Urania: shops, two storeys behind eight fluted white pilasters before a dark brown wall, an ochre top storey with seven windows, and on the roof the iron frame of an old neon sign with the outline of a bottle.

Origin: middle of the front; -y looks to Rakoczi ut (north-north-west, 341 degrees); z = 0 is the terrain there.
Measured in the photograph of 2016 that shows it beside the Urania: the camera was fitted to eleven points of the Urania (errors 1 to 7 pixels of 1280), both fronts stand in one line. The axes and the iron frame come from the nearly frontal photograph
of 2017, the state of today from that of 2025. Guessed: the ground floor behind the blind, the whole back. The word on the iron frame belongs to the layer of signs.

    python landmarks/rakoczi_23.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect
from kit.kit import preview
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d
import shared_known_quarter_street as st

E, N, FRONT = 1894.29, -274.03, 341.01
W = 9.74                                       # half width of the front
AXES = (-8.03, -5.5, -3.0, 0.0, 3.0, 5.5, 8.03)
PILLARS = (-9.38, -6.86, -4.32, -1.77, 1.77, 4.32, 6.86, 9.38)
SHOPS, BAND, TOP, EAVE = 4.88, 13.1, 16.9, 18.5                                             # top of the shop floor, white band under the top storey, foot of the cornice, gutter
FRAME = (-6.25, 6.85, 19.55, 24.5)             # iron frame on the roof: left, right, foot, top
BOX = s8.box_poly
PAINT = "#93a093"


def materials(k):
    k.material("ochre", "#8f6338", vary=0.12)
    k.material("sooty", "#6e5b47", vary=0.14)
    k.material("umber", "#5d4c3b", vary=0.12)
    k.material("trim", "#b3ada2", vary=0.12)
    k.material("cornice", "#8d8172", vary=0.12)
    k.material("slabs", "#a08d80", rough=0.5, pattern="ashlar", size=(0.9, 0.6), color2="#857366", vary=0.08, line=0.008)
    d.glass(k, "glass", "#2a323a", PAINT, size=(0.5, 0.8), line=0.08, lit=0.45)
    k.material("frame", PAINT, rough=0.5, vary=0.05)
    k.material("shop", "#26241f", rough=0.1, kind="window", lit=0.95, inside="hall", **d.NO_BARS)
    k.material("steel", "#332e2a", rough=0.5, metal=0.2)
    k.material("board", "#4f4039", rough=0.4, vary=0.08)
    k.material("cloth", "#6a1f28", rough=0.9, vary=0.1)
    k.material("rust", "#7c6350", rough=0.8, vary=0.3)
    k.material("net", "#7c6350", rough=0.8, pattern="lattice", size=(1.31, 0.41), line=0.07)
    k.material("tin", "#a9aaa5", rough=0.5, metal=0.2, vary=0.1)
    k.material("iron", "#26282a", rough=0.5, metal=0.3)
    k.material("dark", "#17181a", rough=0.9)
    st.common(k, "#a9987f", "#4f4a46")


def sash(k, o, y, rail, small=False):
    """Green window with two leaves under a fixed upper part, which the top storey has in small panes."""
    x0, z0, x1, z1 = o[0].bounds
    d.casement(k, o, y, "frame", (0.5,), ((rail * (z1 - z0), 0.08),), w=0.07, bar=0.07, out=0.06, whole_head=False, sides=False)
    if small and k.lod == 0:
        with k.use("frame"), k.at(0, y):
            for i in (1, 2, 4, 5):
                k.box(0.025, 0.04, (1 - rail) * (z1 - z0) - 0.08, x0 + (x1 - x0) * i / 6, -0.02, z0 + rail * (z1 - z0))


def fluted(k, x, z0, z1):
    """Flat pillar with grooves from top to bottom."""
    w, out, g = 0.34, 0.24, 0.07
    if k.lod == 2:
        with k.use("trim"):
            k.face([(x - w, -0.15, z0), (x + w, -0.15, z0), (x + w, -0.15, z1), (x - w, -0.15, z1)])
        return
    with k.use("trim"):
        if k.lod == 1:
            s8.block(k, x - w, x + w, z0, z1, out)
            return
        n, pts = 6, [(x - w, 0.0), (x - w, -out)]
        for i in range(n):                                             # a groove is a wedge between two narrow ridges
            a, b = x - w + 2 * w * (i + 0.12) / n, x - w + 2 * w * (i + 0.88) / n
            pts += [(a, -out), ((a + b) / 2, -out + g), (b, -out)]
        pts += [(x + w, -out), (x + w, 0.0)]
        k.prism(pts, z0, z1)
        s8.block(k, x - w - 0.03, x + w + 0.03, z1 - 0.16, z1, out + 0.04); s8.block(k, x - w - 0.03, x + w + 0.03, z0, z0 + 0.2, out + 0.04)


def front(k):
    top, upper, lower = [rect(x, 14.33, 1.14, 1.62) for x in AXES], [rect(x, 10.14, 1.0, 2.3) for x in AXES], [rect(x, 5.8, 1.0, 2.44) for x in AXES]
    glass = d.pane(k, "glass")
    if k.lod == 2:
        for m, z0, z1 in (("umber", SHOPS, BAND), ("ochre", BAND, TOP)):
            with k.use(m):
                k.face([(-W, 0, z0), (W, 0, z0), (W, 0, z1), (-W, 0, z1)])
        q.panes(k, [(x, 14.33, 1.14, 1.62) for x in AXES] + [(x, 10.14, 1.0, 2.3) for x in AXES] + [(x, 5.8, 1.0, 2.44) for x in AXES], -0.05, "glass_far")
    else:
        d.calm_wall(k, BOX(-W, BAND, W, TOP), [(BOX(AXES[0] - 0.9, 14.1, AXES[2] + 0.9, 16.3), top[:3]), (BOX(-0.9, BAND + 0.1, 0.9, 16.3), top[3:4]), (BOX(AXES[4] - 0.9, 14.1, AXES[6] + 0.9, 16.3), top[4:])], [], "ochre", 0.26, top=0.5, foot=0.6, glass=glass)
        cut = [(BOX(a + 0.3, SHOPS, b - 0.3, BAND), [upper[i], lower[i]]) for i, (a, b) in enumerate(zip(PILLARS[:-1], PILLARS[1:]))]
        with k.use("umber"):
            for shape, ops in cut:
                k.wall(1, 1, ops, 0.3, outline=shape, glass=glass)
            for p in PILLARS:
                k.face([(max(-W, p - 0.4), 0.02, SHOPS), (min(W, p + 0.4), 0.02, SHOPS), (min(W, p + 0.4), 0.02, BAND), (max(-W, p - 0.4), 0.02, BAND)])
        for o in top:
            sash(k, o, 0.26, 0.68, small=True)
        for o in upper + lower:
            sash(k, o, 0.3, 0.66)
        with k.use("sooty"):
            s8.block(k, -W, W, 16.42, TOP, 0.012)
        with k.use("cornice"):                                         # ledges over and under the two rows of three windows, flat strips beside the windows
            for s in (-1, 1):
                c = s * (AXES[4] + AXES[6]) / 2
                s8.strip(k, 7.05, c, 16.08, 0.13, 0.17); s8.strip(k, 7.15, c, 14.17, 0.11, 0.14)
                for x in (AXES[4:] if s > 0 else AXES[:3]):
                    for t in (-1, 1):
                        s8.block(k, x + t * 0.72 - 0.15, x + t * 0.72 + 0.15, 14.28, 16.08, 0.035)
        with k.use("trim"):                                            # small portal round the window in the middle
            for s in (-1, 1):
                s8.block(k, s * 0.75 - 0.11, s * 0.75 + 0.11, 13.68, 16.08, 0.1)
                if k.lod == 0:
                    for t in (-0.06, 0.0, 0.06):
                        k.box(0.03, 0.03, 2.2, s * 0.75 + t, -0.105, 13.76)
            s8.strip(k, 2.05, 0, 16.06, 0.13, 0.22); s8.strip(k, 1.3, 0, 14.2, 0.1, 0.12)
            if k.lod == 0:
                d.mask(k, 0, 16.42, 0.36, 0.42, 0.16)
                for s in (-1, 1):
                    d.vine(k, [(s * 0.12, 16.3), (s * 0.3, 16.42), (s * 0.45, 16.26), (s * 0.56, 16.24)], 0.16, 0.1, taper=0.5)
                for x in AXES:                                         # faces between the two storeys of windows
                    d.mask(k, x, 9.2, 0.42, 0.56, 0.16)
    for x in PILLARS:
        fluted(k, x, SHOPS + 0.9, BAND)
    with k.use("trim"):
        if k.lod == 2:
            k.face([(-W, -0.35, BAND), (W, -0.35, BAND), (W, -0.35, BAND + 0.6), (-W, -0.35, BAND + 0.6)])
        else:
            k.sweep([(0.0, BAND - 0.05), (0.26, BAND - 0.03), (0.28, BAND + 0.12), (0.33, BAND + 0.16), (0.35, BAND + 0.36), (0.46, BAND + 0.46), (0.48, BAND + 0.58), (-0.02, BAND + 0.64)], [(-W, 0), (W, 0)])
    with k.use("cornice"):
        if k.lod == 2:
            k.face([(-W, 0, TOP), (W, 0, TOP), (W, -0.6, EAVE), (-W, -0.6, EAVE)])
        else:
            k.sweep([(0.0, SHOPS), (0.18, SHOPS + 0.02), (0.2, SHOPS + 0.4), (0.3, SHOPS + 0.5), (0.34, SHOPS + 0.72), (0.34, SHOPS + 0.84), (-0.02, SHOPS + 0.9)], [(-W, 0), (W, 0)])
            k.sweep([(0.0, TOP), (0.06, TOP + 0.03), (0.08, TOP + 0.2), (0.17, TOP + 0.24), (0.19, TOP + 0.42), (0.29, TOP + 0.46), (0.31, TOP + 0.64), (0.42, TOP + 0.7), (0.46, TOP + 0.95), (0.6, TOP + 1.05), (0.64, TOP + 1.3), (-0.02, TOP + 1.34)], [(-W, 0), (W, 0)])
    with k.use("tin"):
        if k.lod < 2:
            k.sweep([(0.4, EAVE - 0.28), (0.66, EAVE - 0.24), (0.66, EAVE - 0.14), (0.74, EAVE - 0.12), (0.8, EAVE - 0.02), (0.78, EAVE + 0.08), (0.6, EAVE + 0.06), (0.1, EAVE + 0.2)], [(-W, 0), (W, 0)])
            with k.nocollide():
                k.tube([(W - 0.5, -0.7, EAVE - 0.1), (W - 0.5, -0.6, EAVE - 0.7), (W - 0.14, -0.3, EAVE - 1.6), (W - 0.1, -0.52, BAND + 0.4), (W - 0.1, -0.3, BAND - 0.3), (W - 0.1, -0.3, 0.0)], 0.06, 6 if k.lod == 0 else 4, caps=False)


def shops(k):
    """Shop fronts under a band of pinkish slabs, a dark board for a name, a dark red sun blind."""
    places = [(-9.2, -6.4), (-5.9, -3.2), (-2.7, -0.95), (-0.55, 1.05), (1.6, 4.6), (5.1, 9.2)]
    if k.lod == 2:
        with k.use("slabs"):
            k.face([(-W, 0, -1.5), (W, 0, -1.5), (W, 0, SHOPS), (-W, 0, SHOPS)])
        q.panes(k, [((a + b) / 2, 0.0, b - a, 2.95) for a, b in places], -0.05, "shop")
    else:
        holes = [(BOX(a, 0.0, b, 3.0), "open") for a, b in places]
        with k.use("slabs"):
            k.wall(1, 1, holes, 0.28, outline=BOX(-W, -1.5, W, SHOPS))
        for i, (a, b) in enumerate(places):
            hole = holes[i][0]
            with k.at(0, 0.28):
                with k.use("shop"):
                    k.mesh([(a, 0, 0), (b, 0, 0), (b, 0, 3.0), (a, 0, 3.0)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (b - a, 0), (b - a, 3.0), (0, 3.0)], aux=k.rng.random())
                if k.lod == 0:
                    n = max(1, round((b - a) / 1.15)); L = (b - a) / n
                    d.lattice(k, hole, shapely.union_all([BOX(a + L * j + 0.05, 0.5 if (j + i) % 3 and i != 3 else 0.1, a + L * (j + 1) - 0.05, 2.25) for j in range(n)] + [BOX(a + L * j + 0.05, 2.34, a + L * (j + 1) - 0.05, 2.92) for j in range(n)]), 0.0, 0.1, "steel")
        with k.use("board"):
            for a, b in ((1.4, 5.0), (-9.3, -3.1)):
                s8.block(k, a, b, 3.25, 4.5, 0.07)
    st.awning(k, 1.3, 6.5, 3.15, 1.9, 0.7, "cloth")


def iron_frame(k):
    """Frame of an old neon sign: seven trestles, a dozen level bars in front, the outline of a bottle in white tin."""
    x0, x1, z0, z1 = FRAME
    y, back = 0.75, 2.5
    with k.nocollide():
        if k.lod:
            with k.use("net"):
                pts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; uv = [(0, 0), (x1 - x0, 0), (x1 - x0, z1 - z0), (0, z1 - z0)]
                k.face(pts, uv=uv); k.face(pts[::-1], uv=uv[::-1])
            return
        with k.use("rust"):
            for i in range(7):
                x = x0 + (x1 - x0) * i / 6
                k.beam((x, y, z0 - 0.9), (x, y, z1), 0.12, 0.1); k.beam((x, back, z0 + 0.1), (x, y + 0.05, z1 - 0.1), 0.08, 0.08); k.beam((x, back, z0 - 0.1), (x, back, z0 + 0.5), 0.08, 0.08)
                for z in (z0 + 1.6, z0 + 3.2):
                    k.beam((x, y, z), (x, back + (y - back) * (z - z0) / (z1 - z0), z), 0.06, 0.06, caps=False)
            for i, z in enumerate((0.0, 0.42, 0.62, 1.15, 1.42, 1.85, 2.1, 2.55, 3.05, 3.4, 3.75, 4.15, 4.5, 4.95)):
                k.beam((x0 - (0.35 if i < 4 else 0.0), y - 0.08, z0 + z), (x1 + (0.3 if i < 4 else 0.0), y - 0.08, z0 + z), 0.055, 0.05)
        with k.use("tin"):
            put = lambda u, v: (x0 + (x1 - x0) * (u - 365) / 1235, y - 0.16, z0 + (z1 - z0) * (490 - v) / 388)                                                          # pixels of the enlarged photograph of 2017
            outline = [(352, 262), (366, 250), (520, 228), (640, 205), (690, 186), (735, 200), (790, 212), (835, 205), (862, 190), (880, 196), (890, 240), (868, 250), (830, 248), (780, 272), (735, 318), (660, 336), (560, 352), (470, 378), (392, 392), (378, 384), (352, 262)]
            for a, b in zip(outline[:-1], outline[1:]):
                k.beam(put(*a), put(*b), 0.13, 0.06)
            k.beam(put(512, 230), put(540, 356), 0.08, 0.06)
            label = [put(*p) for p in ((665, 330), (722, 320), (690, 188), (636, 205))]
            s8.sheet(k, label, 0.02)


def behind(k):
    """House at the street with a dark saddle roof, two long wings beside a narrow yard."""
    st.wing(k, [(-W, 0.0), (W, 0.0), (11.6, 12.4), (-8.3, 13.3)], EAVE + 0.1, 3.5, hidden=(0,), rows=(1.2, 5.8, 10.2, 14.4))
    st.wing(k, [(11.6, 12.4), (19.59, 68.0), (12.95, 68.8), (5.14, 12.4)], 15.5, 2.0, rows=(1.2, 5.0, 8.8, 12.4))
    st.wing(k, [(-1.5, 13.2), (6.67, 69.5), (-0.11, 70.3), (-8.2, 13.4)], 15.5, 2.0, rows=(1.2, 5.0, 8.8, 12.4))
    st.chimneys(k, [(-6.6, 4.6, 1.1), (-3.0, 5.0, 1.3), (-1.2, 5.0, 1.0), (2.9, 5.0, 0.8), (3.7, 5.2, 1.2)], EAVE + 2.3, 1.5)


def build(k):
    materials(k)
    front(k)
    shops(k)
    iron_frame(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("rakoczi_23", build, e=E, n=N, front=FRONT, replaces=["w261802933"], rays=(56, 32, 24),
                  info={"name": "Rákóczi út 23", "name_en": "House with the bottle sign", "year": 0, "architect": ""})
