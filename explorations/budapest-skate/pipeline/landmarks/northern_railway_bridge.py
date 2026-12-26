"""Northern (Ujpest) Railway Bridge, piers of 1896, trusses of 2009.              run: python landmarks/northern_railway_bridge.py

Frame of docs/landmarks.md: x along the bridge to Ujpest, z = 0 at the water (96.5 m above the sea). Two bridges in one line: x = -598 to 100 over the Danube, x = 351 to 598 over the bay.

Looked up. Danube: spans 92.54 + 5 x 93.04 + 92.54 m, underside 110.10 m above the sea, piers about 5 m thick at the water and 3 m at the top (drawing of the Danube Commission; its trusses
are those of 1955). Width with the paths 11.9 m (Wikipedia). From photograph 03 (cyclist as scale): truss 8.0 m high from edge to edge, triangles 7.4 m wide, without posts; from 05 and 07: leaning
end posts, cross bracing at the top, green railings of upright bars 1.2 m high, lamps outside, a stretch with low trusses at one end; from 11: orange lamps along the path at night.
Guessed: the place of the spans on the map (from the banks), the low truss over the street on the Buda bank, the spans of the bay bridge (three, from photograph 02), its altitudes from the terrain.
"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, FOOTWAY, WATER, Road, bar, bars, battered, bulbs, calm, coarse_light, deck_outline, meet, nose, scaled, slab_fence, under_ways, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 2276.18, 7155.30, 202.5
site = Site(E, N, FRONT)
TRUSS, PANEL = 8.0, 7.45                                             # height of the trusses, width of a triangle
SIDE = 2.75                                                          # middle of a truss from the track
EDGE = 6.1                                                           # railing from the track
DEPTH = 1.35                                                         # from the underside of the truss to the way


def track(x):
    """y of the railway, from the map."""
    x = np.asarray(x, float)
    return np.where(x < 200, 0.155 + 0.00245 * x, np.where(x < 545, 1.0 - 0.0021 * (x - 360), 0.61 - 0.00064 * np.clip(x - 545, 0, None) ** 2))


class Part:
    def __init__(self, a, b, points, piers, trusses, low):
        self.a, self.b, self.piers, self.trusses, self.low = a, b, piers, trusses, low
        self.road = Road(points, track)

    def line(self):
        return [(float(x), float(track(x)), float(a)) for x, a in zip(self.road.x, self.road.alt)]


SPANS = [-557.5, -465.0, -372.0, -279.0, -186.0, -93.0, 0.0, 92.5]
DANUBE = Part(-598.0, 100.0, [(-598, 110.3), (-560, 111.42), (-300, 111.45), (92, 111.45), (100, 111.5)], SPANS, list(zip(SPANS[:-1], SPANS[1:])), [(-597.0, -558.5)])
BAY = Part(351.0, 598.0, [(351, 111.7), (400, 112.0), (450, 112.2), (545, 112.45), (598, 112.9)], [359.0, 418.5, 485.5, 545.0], [(359.0, 418.5), (418.5, 485.5), (485.5, 545.0)], [(546.0, 597.5)])
PARTS = (DANUBE, BAY)


def materials(k):
    k.material("steel", "#5c685a", vary=0.22, rough=0.65)
    k.material("dark", "#454b42", vary=0.2, rough=0.8)
    k.material("grid", "#5a5f56", pattern="planks", size=(1.0, 0.25), line=0.03, color2="#34382f", vary=0.15, rough=0.8)
    k.material("rail", "#5a6a56", vary=0.12, rough=0.6)
    k.material("fence", "#5a6a56", pattern="lattice", size=(1, 1000), line=0.34, rough=0.6)
    k.material("stone", "#a69a82", pattern="ashlar", size=(1.3, 0.6), line=0.022, color2="#6b604c", vary=0.26, rough=0.93)
    k.material("cap", "#b5ab96", vary=0.18, rough=0.9)
    k.material("glass", "#ffb765", kind="light", lit=1.3, rough=0.3)


def at(part, x, y, z):
    """Points at the stations x, y metres beside the track and z metres above the way."""
    x = np.asarray(x, float)
    return np.column_stack([x, track(x) + y, part.road.z(x) + z])


def trusses(k, part, a, b, height):
    """Two trusses from a to b with leaning end posts; the low ones (height < 5) have no bracing on top."""
    a, b = a + 0.6, b - 0.6
    n = max(2, round((b - a) / PANEL))
    low = np.linspace(a, b, n + 1)
    top = (low[:-1] + low[1:]) / 2
    zl, zt = -DEPTH + 0.35, -DEPTH + height - 0.3
    bridge = height > 5
    for s in (-SIDE, SIDE):
        with k.use("steel"):
            ends = low[[0, -1]] if k.lod else low
            bar(k, ends, track(ends) + s, part.road.z(ends) + zl - 0.35, 0.55, 0.7)
            q = np.concatenate([[top[0]], top[1:-1] if k.lod == 0 else [], [top[-1]]])
            bar(k, q, track(q) + s, part.road.z(q) + zt - 0.3, 0.55, 0.6)
            up, down = (at(part, low[:-1], s, zl), at(part, top, s, zt)), (at(part, top, s, zt), at(part, low[1:], s, zl))
            for A, B in (up, down):
                bars(k, A, B, 0.44, 0.44, up=(1, 0, 0))
            if k.lod == 0:                                          # node plates
                for x in top:
                    k.box(1.7, 0.47, 0.5, x, float(track(x)) + s, float(part.road.z(x)) + zt - 0.78)
                for x in low[1:-1]:
                    k.box(1.9, 0.47, 0.6, x, float(track(x)) + s, float(part.road.z(x)) + zl + 0.3)
    if not bridge or k.lod == 2:
        return
    with k.use("dark" if k.lod else "steel"):
        bars(k, at(part, top, -SIDE, zt), at(part, top, SIDE, zt), 0.3, 0.34)
        if k.lod == 0:
            bars(k, at(part, top[:-1], -SIDE, zt), at(part, top[1:], SIDE, zt), 0.16)
            bars(k, at(part, top[:-1], SIDE, zt), at(part, top[1:], -SIDE, zt), 0.16)
    with k.use("steel"):                                            # portals: deep beam with corner pieces on the leaning posts
        for x, inner in ((top[0], 1), (top[-1], -1)):
            y, z = float(track(x)), float(part.road.z(x)) + zt
            k.box(0.5, 2 * SIDE + 0.5, 0.95, x - inner * 0.12, y, z - 0.65, bottom=True)
            if k.lod == 0:
                for s in (-1, 1):
                    P = [(x - inner * 0.3, y + s * (SIDE - 0.2), z - 0.6), (x - inner * 0.62, y + s * (SIDE - 0.2), z - 1.5), (x - inner * 0.3, y + s * (SIDE - 1.1), z - 0.6)]
                    k.face(P); k.face(P[::-1])


def deck(k, part):
    x = np.linspace(part.a, part.b, round((part.b - part.a) / (15, 20, 60)[k.lod]) + 1)
    if part is BAY:                                                 # the track bends at the end
        x = np.unique(np.concatenate([x[x < 545], np.linspace(545, part.b, (14, 7, 4)[k.lod])]))
    z, y = part.road.z(x), track(x)
    bar(k, x, y, z - 0.28, 2 * EDGE, 0.28 - BELOW, mats=["dark", "steel", "grid", "steel"])
    if k.lod < 2:
        q = np.arange(part.a + 2, part.b - 1, 3.72 if k.lod == 0 else 14.9)
        with k.use("dark"):
            bars(k, at(part, q, -SIDE, -0.75), at(part, q, SIDE, -0.75), 0.34, 0.9, sides=(0, 1, 3))
            for s in (-1, 1):                                       # brackets under the paths
                bars(k, at(part, q[::2], s * SIDE, -0.85), at(part, q[::2], s * (EDGE - 0.1), -0.42), 0.24, 0.3, sides=(0, 1, 3))
        for s in (-0.75, 0.75):
            with k.use("dark"):
                bar(k, x, y + s, z - 0.95, 0.3, 0.68, caps=False)
    with k.use("steel"):
        for s in (-1, 1):
            bar(k, x, y + s * (EDGE - 0.02), z - 0.34, 0.16, 0.34 + FOOTWAY + 0.05)
    if k.lod == 0:
        for s in (-1, 1):
            slab_fence(k, at(part, x, s * (EDGE - 0.02), FOOTWAY + 0.05), 1.15, 7.45, "rail", "fence", 0.13, 0.09)
            q = x[(x > part.a + 1) & (x < part.b - 1)]                 # inner railing between path and track
            slab_fence(k, at(part, q, s * (SIDE + 0.42), FOOTWAY), 1.05, 7.45, "rail", "fence", 0.13, 0.07)
    if k.lod == 1:                                                  # only sheets, but the skater must not go through them: level 1 is also the collision mesh
        for s in (-1, 1):
            q = x[(x > part.a + 1) & (x < part.b - 1)]
            for p, h in ((at(part, x, s * (EDGE - 0.02), FOOTWAY + 0.05), 1.1), (at(part, q, s * (SIDE + 0.42), FOOTWAY), 1.0)):
                veil(k, p + [0, 0, 0.08], p + [0, 0, h], 0.13, "fence", cross=False)


def piers(k, part):
    P = nose(1.45, 4.2, 5.7, "round", (6, 3, 1)[k.lod])
    for x in part.piers:
        g = float(site.altitude() + min(site.ground(x, -6), site.ground(x, 6), site.ground(x, 0))) - WATER - 1.5
        top = float(part.road.z(x)) - DEPTH
        with k.at(x, float(track(x))):
            foot = min(g, -4.0) if g < 1 else g
            grow = lambda z: 0.05 * (top - 1.35 - z)
            with k.use("stone"):
                battered(k, [(scaled(P, grow(foot), grow(foot)), foot), (scaled(P, 0.0, 0.0), top - 1.35)], top=False)
            with k.use("cap"):
                Q = scaled(P, 0.3, 0.3)
                battered(k, [(scaled(P, 0.0, 0.0), top - 1.36), (Q, top - 1.15), (Q, top - 0.55)])
                if k.lod < 2:
                    for s in (-SIDE, SIDE):
                        k.box(1.9, 1.2, 0.35, 0, s, top - 0.56)
            if k.lod < 2:
                with k.use("dark"):
                    for s in (-SIDE, SIDE):
                        for d in (-0.62, 0.62):
                            k.box(0.55, 0.6, 0.24, d, s, top - 0.22)
    gaps = under_ways(site)
    for x, out in ((part.a, -1), (part.b, 1)):                      # abutments: stone block with wings
        r, y = float(part.road.z(x)), float(track(x))
        g = float(site.altitude() + min(site.ground(x - out * 3, y - 6), site.ground(x - out * 3, y + 6))) - WATER - 1.5
        with k.use("stone"):
            k.box(2.6, 2 * EDGE + 0.5, r - 1.15 - g, x - out * 1.35, y, g)
        with k.use("cap"):
            k.box(2.8, 2 * EDGE + 0.6, 0.3, x - out * 1.4, y, r - 1.16, bottom=True)


def lamps(k, part):
    n = max(2, round((part.b - part.a) / 31.0))
    for i, x in enumerate(part.a + (np.arange(n) + 0.5) * (part.b - part.a) / n):
        s = 1 if i % 2 else -1
        y, z = float(track(x)) + s * (EDGE + 0.12), float(part.road.z(x))
        if k.lod < 2:
            with k.use("rail"):
                k.lathe([(0.1, -0.3), (0.085, 1.2), (0.05, 5.4)], 6 if k.lod == 0 else 3, x, y, z)
                if k.lod == 0:
                    k.box(0.32, 0.75, 0.1, x, y - s * 0.32, z + 5.4, bottom=True)
        bulbs(k, [(x, y - s * 0.4, z + 5.36)], 0.13 if k.lod == 0 else 0.26, "glass")
        k.lamp(x, y - s * 0.4, z + 5.2, 11)


def wire(k, part):
    """Contact wire with its brackets, on the trusses."""
    if k.lod:
        return
    with k.use("dark"), k.nocollide():
        q = np.linspace(part.a + 3, part.b - 3, round((part.b - part.a) / 30) + 1)
        P = at(part, q, 0.0, 5.75)
        bars(k, P[:-1], P[1:], 0.03)


def build(k):
    materials(k)
    for part in PARTS:
        deck(k, part)
        for a, b in part.trusses:
            trusses(k, part, a, b, TRUSS)
        for a, b in part.low:
            trusses(k, part, a, b, 3.6)
        piers(k, part)
        lamps(k, part)
        wire(k, part)
    calm(k)


def pads():
    """The ground of the city comes up or down to the four ends of the two decks, over the width they have on the map."""
    out, name = [], "Újpesti vasúti híd"
    for p in PARTS:
        for x, o in ((p.a, -1), (p.b, 1)):
            _, y0, _, y1 = deck_outline(site, name).intersection(shapely.box(x - 2, -15, x + 2, 15)).bounds
            out += meet(site, name, [p.line()], o, y0 + 0.05, y1 - 0.05, x=x, slope=0.055, reach=95.0, cell=2.0, side=2.5)
    return out


if __name__ == "__main__":
    coarse_light(14.0, 40.0)
    export("northern_railway_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(40, 24, 24), deck=[p.line() for p in PARTS], pads=pads(),
           info={"name": "Northern Railway Bridge", "local": "Újpesti vasúti híd", "year": 2009})
