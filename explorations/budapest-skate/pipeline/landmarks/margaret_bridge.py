"""Margaret Bridge (Margit hid), 1872-1876, Ernest Gouin, island arm 1900, rebuilt 1948, renovated 2009-2011.            run: python landmarks/margaret_bridge.py

Frame: x roughly along the river front to Pest, y upstream towards the island, z = 0 at the water, 96.5 m above the sea. The two river arms are built in frames of
their own: s metres outwards from the bend B, t across. The mapped outline gives B = (2.8, 11.5) and the directions 195.1 degrees (Buda) and -14.0 degrees (Pest).

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, L = laser points, O = OpenStreetMap):
  spans between the axes of the piers from the middle outwards 100.21, 88.67, 76.5 m, clear openings 87.88, 82.67, 73.5 m (D, W): river piers 6.0 m, middle pier 2 x 9.3 m thick;
  deck 32 m wide at the bend and 28.4 m at the banks (O); island arm 13.3 m wide, 75 m long, one arch (O, photo 08); figures on the piers 6 m high (W).
Altitude of the road: 108.8 m at the Buda end (L). The crown of the largest arch has its underside at 111.85 m (D); the rib is 1.7 m deep (drawing) and the deck above it 1.0 m
  (photos 05, 07), so the road is at 114.55 m over that crown, 55 m from the bend. Both points lie on a line of 2.75 percent; a parabola of 40 m rounds the top: 115.5 m at the bend.
  The arch rises 9 m (drawing), so its feet stand at 102.85 m; the feet of the smaller arches follow the drawing at 102.4 and 101.9 m.
  At the banks the road runs on almost level to the mapped ends of the deck (374 and 371 m from the bend), where the streets come up to it (terrain of 26 December: 108.5 m in Buda,
  108.0 m in Pest). Before, the ramps dived to 106 m and the squares stood 2 to 3 m over the road.
  Island arm: from the bend down with 5.5 percent to 110.6 m at the end of the deck; from there an embankment on the island (pads) with the same slope down to its terrain of 106 m.
Measured on photographs, 10 percent: spandrel panels 4.4 m, railing 1.1 m high with posts every 2.1 m, lamps 8 m high.
Guessed: number of ribs (6), depth of the piers below the water, supports of the approach spans.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, beside, deck_outline, edge_of, meet, ramp, rim_walls, side_ends, FOOTWAY, WATER, Road, Turned, bar, bars, battered, crossbeams, drape, halved, lantern4, loft, nose, scaled, openings, sheets, strips, under_ways, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 243.06, 1860.49, 193.2
site = Site(E, N, FRONT)
B = np.array([2.8, 11.5])                                          # bend: the axes of the two arms meet here
ARMS = {"buda": 195.1, "pest": -14.0}
SPANS = [(9.33, 97.21, 102.85), (103.21, 185.88, 102.4), (191.88, 265.38, 103.2)]         # clear openings of an arm and altitude of the feet
PIERS = (100.21, 188.88)
END = 265.4
RIB, DECK = 1.7, 1.0                                               # depth of a rib, of the deck over the crown
RIBS = (10.6, 6.36, 2.12)                                          # distance of the ribs from the axis
PLINTH = 102.6 - WATER
ISLAND = (27.0, 101.0)                                             # island arm: first and last y


# southern footway, which the map shows as a deck of its own (frame of the site)
WALK = [(-351.3, -104.5), (-332.9, -99.9), (-319.7, -94.6), (-305.0, -87.6), (-292.7, -79.9), (-12.0, -5.9), (1.0, -4.0), (19.7, -7.4), (237.3, -59.9), (294.3, -75.0), (349.0, -90.1), (358.4, -101.5)]


NAME = "Margit híd"                                                # of the deck on the map


def arm_road(place):
    s = np.unique(np.concatenate([np.arange(0, 41, 8.0), np.linspace(40, END, 16), PIERS]))
    alt = np.where(s <= 40, 115.5 - 0.0275 / 80 * s * s, 114.95 - 0.0275 * (s - 40))
    return Road(list(zip(s, alt)) + ramp(place, END, float(alt[-1]), -0.0275, float(np.median(edge_of(place, NAME, 1, BANK_Y))), BANK_Y))


BANK_Y = (-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0)                  # the road, the tracks and the footways at the ends of the deck
PLACE = {name: Turned(site, yaw, B) for name, yaw in ARMS.items()}
ROADS = {name: arm_road(p) for name, p in PLACE.items()}
ISLE = Turned(site, 90 + math.degrees(math.atan2(3.05, 75.0)), (3.05, 26.0))                    # frame of the island arm: x outwards from y = 26
ISLE_END = float(np.median(edge_of(ISLE, NAME, 1, [-3.0, 0.0, 3.0])))
ISLE_ROAD = Road([(-14, 115.45), (-6, 115.3), (0, 115.02), (6, 114.7), (20, 113.93), (ISLE_END, 113.93 - 0.055 * (ISLE_END - 20))])


# The quay roads pass close to the feet of the last arches: with the ground of the city (103 to 103.9 m) a rider would hit the ribs. They dip under the bridge, as underpasses do.
# For each arm: altitude under the bridge, points (x, y) of the road in the frame of the arm (map).
QUAYS = {"buda": (101.8, [(258, -48), (257.5, -9), (257, 8), (258, 36), (259, 57)]), "pest": (102.0, [(264, -45), (260, -31), (258, -20), (255, -9), (252, 11), (251, 30), (250, 50)])}


def dips(half=7.2, step=3.0, level=17.0, slope=0.06, reach=48.0):
    """Pads that lower the quay roads under the arms, with ramps on both sides."""
    out = []
    for name, (alt, line) in QUAYS.items():
        p, x, y = PLACE[name], *np.array(line, float).T
        for n in range(int((reach - level) / step), -1, -1):
            for a, b in (((-level, level),) if n == 0 else ((level + step * (n - 1), level + step * n), (-level - step * n, -level - step * (n - 1)))):
                q = np.clip([a, 0, b] if n == 0 else [a, b], y[0], y[-1])
                if q[-1] - q[0] < 1:
                    continue
                plan = [(float(np.interp(v, y, x)) + d, float(v)) for d, vs in ((-half, q), (half, q[::-1])) for v in vs]
                here = [p.altitude() + float(p.ground(*c)) for c in ((float(np.interp(v, y, x)), float(v)) for v in q)]
                z = alt + slope * step * n
                if z < min(here):
                    out.append(([tuple(map(float, p.world(*c))) for c in plan], z - WATER))
    return out


def half_width(s):
    """Half width of the deck: 16.1 m at the bend, 14.2 m at the banks."""
    return 16.1 - 1.9 * np.clip(np.asarray(s, float) / END, 0, 1.0)


LINTEL = 0.4                                                       # thin, for the ramp in Buda lies only 2.6 m above the tram tracks


def deck_lines():
    """The ground step takes a line only if half of the longest way of the deck lies along it, so the line of the island comes from Buda. (Alone it was left out,
    and the arm hung level in the air, 9 m over the island.)"""
    buda = PLACE["buda"].line(ROADS["buda"])[::-1]
    main = buda + PLACE["pest"].line(ROADS["pest"])[1:]
    island = buda + [p for p, x in zip(ISLE.line(ISLE_ROAD), ISLE_ROAD.x) if x >= -8]
    return [main, island, beside(main, WALK)]


def flare(place, x0, room=60):
    """The mapped deck beyond x0: at its ends it is wider than the bridge."""
    p = shapely.make_valid(deck_outline(place, NAME).intersection(shapely.box(x0, -room, place_end(place) + 8, room)))
    return max(shapely.get_parts(p), key=lambda g: g.area)


def place_end(place):
    return ISLE_END if place is ISLE else float(next(r for n, r in ROADS.items() if PLACE[n] is place).x[-1])


def ends():
    """Pads at the three ends of the deck and at the footpaths that leave it beside them."""
    lines, out = deck_lines(), []
    for name, p in PLACE.items():
        y0, _, y1 = flare(p, float(ROADS[name].x[-1]) - 6.0).bounds[1::1]
        out += meet(p, NAME, lines, 1, max(y0, -31.5), min(y1, 34.0), x=float(ROADS[name].x[-1]), slope=0.055, reach=40.0, side=2.5)
    out += meet(ISLE, NAME, lines, 1, -13.0, 13.0, x=ISLE_END, slope=0.055, reach=95.0, side=4.0)
    done = shapely.union_all([shapely.Polygon([p.world(x + a, y) for a, y in ((-6, -31), (9, -31), (9, 28), (-6, 28))]) for p, x in ((PLACE["buda"], ROADS["buda"].x[-1]), (PLACE["pest"], ROADS["pest"].x[-1]), (ISLE, ISLE_END))])
    return out + side_ends(site, NAME, lines, done)


PADS = dips() + ends()


def materials(k):
    k.material("ochre", "#c4ac66", pattern="none", vary=0.07, rough=0.6)
    k.material("rib", "#c8b06c", pattern="panes", size=(0.3, 0.22), line=0.0, vary=0.08, rough=0.6)
    k.material("web", "#c4ac66", pattern="lattice", size=(1, 1), line=0.1, rough=0.6)
    k.material("fence", "#cab87c", pattern="lattice", size=(1, 1000), line=0.3, rough=0.6)
    k.material("frieze", "#cab87c", pattern="lattice", size=(1, 1), line=0.24, rough=0.6)
    k.material("corbels", "#c5ab5a", pattern="seams", size=(0.55, 0.6), line=0.2, color2="#6a5a2a", vary=0.05, rough=0.65)
    k.material("shade", "#6d6034", pattern="none", vary=0.1, rough=0.8)
    k.material("under", "#a08c4c", pattern="planks", size=(2.2, 1.3), line=0.06, color2="#51461f", vary=0.12, rough=0.8)
    k.material("asphalt", "#86827a", pattern="paving", size=(1.0, 2.0), line=0.008, vary=0.08, rough=0.95)
    k.material("stone", "#c9bda6", pattern="ashlar", size=(1.5, 0.6), line=0.018, color2="#857a68", vary=0.17, rough=0.92)
    k.material("plinth", "#b9ad98", pattern="ashlar", size=(1.7, 0.72), line=0.02, color2="#6d6455", vary=0.18, rough=0.92)
    k.material("trim", "#ddd4c2", pattern="none", vary=0.08, rough=0.9)
    k.material("figure", "#cdc2ae", pattern="none", vary=0.17, rough=0.95)
    k.material("lampgreen", "#25332e", pattern="none", vary=0.06, rough=0.5)
    k.material("glass", "#fdf0d0", kind="light", lit=1.4, rough=0.3)


# ---- one arm ------------------------------------------------------------------------------------------------------------------------------------------

def arch_z(road, span, s):
    """Underside of the rib over a span."""
    a, b, foot = span
    c = (a + b) / 2
    crown = float(road.z(c)) - DECK - RIB
    return crown - (crown - (foot - WATER)) * (2 * (np.asarray(s, float) - c) / (b - a)) ** 2


def arches(k, road):
    for span in SPANS:
        a, b, _ = span
        n = (14, 8, 6)[k.lod]
        s = np.linspace(a - 0.35, b + 0.35, n + 1)
        z = arch_z(road, span, s)
        slope = np.gradient(z, s)
        h = RIB * np.sqrt(1 + slope ** 2)
        top = lambda q: np.interp(q, s, z + h)
        P = np.linspace(a, b, 2 * round((b - a) / 8.8) + 1)
        roof = road.z(P) - DECK + 0.15
        gap = roof - top(P)
        for j, y in enumerate([v * t for v in RIBS for t in (-1, 1)]):
            outer = j < 2
            if k.lod == 2 and not outer:
                continue
            with k.use("ochre"):
                bar(k, s, y, z, 0.62, h, mats=["ochre", "rib", "ochre", "rib"])
                if k.lod == 0 and outer:
                    bar(k, s, y, z - 0.06, 0.95, 0.08, caps=False)
                if k.lod == 2:
                    veil(k, np.column_stack([P, 0 * P + y, top(P)]), np.column_stack([P, 0 * P + y, np.maximum(roof, top(P) + 0.05)]), 4.4, "web")
                    continue
                lo, hi = np.column_stack([P, 0 * P + y, top(P) - 0.05]), np.column_stack([P, 0 * P + y, roof])
                ok = gap > 0.35
                if not outer and k.lod:
                    continue
                if not outer:                                       # the inner ribs are seen only from below
                    veil(k, lo, np.maximum(hi, lo + [0, 0, 0.05]), 4.4, "web")
                else:
                    bars(k, lo[ok], hi[ok], 0.34, 0.26, up=(0, 1, 0))
                    veil(k, lo, np.maximum(hi, lo + [0, 0, 0.05]), 4.4, "web")
            if k.lod == 0 and outer:                                 # long ovals pressed into the web of the outer ribs
                q = np.arange(a + 2.2, b - 1.6, 3.3)
                t = np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8
                m = np.interp(q, s, z + h / 2)
                g = np.interp(q, s, slope)
                f = math.copysign(1.0, y)
                for c, w, gg in zip(q, m, g):
                    e = np.array([1, gg]) / math.hypot(1, gg)
                    ring = lambda r: np.array([[c + e[0] * (0.62 * np.sign(math.cos(u)) + r * math.cos(u)) - e[1] * r * math.sin(u), y + f * 0.33, w + e[1] * (0.62 * np.sign(math.cos(u)) + r * math.cos(u)) + e[0] * r * math.sin(u)] for u in t])
                    with k.use("shade"), k.nocollide():
                        v = ring(0.4)
                        k.face(v if f < 0 else v[::-1])
                    with k.nocollide():
                        v = ring(0.31) + [0, f * 0.02, 0]
                        k.face(v if f < 0 else v[::-1])
        if k.lod < 2:                                                # bracing between the ribs
            q = P[1:-1] if k.lod == 0 else P[1:-1:2]
            crossbeams(k, q, np.interp(q, s, z) + 0.75, RIBS[0], 0.28, 0.4, "ochre")
            if k.lod == 0:
                y = np.sort(np.concatenate([RIBS, np.negative(RIBS)]))
                lo = np.column_stack([P, 0 * P, np.interp(P, s, z) + 0.35])
                for u, v in ((y[0], y[1]), (y[-2], y[-1])):
                    with k.use("ochre"):
                        bars(k, lo[:-1:2] + [0, u, 0], lo[1::2] + [0, v, 0], 0.16, 0.14); bars(k, lo[1:-1:2] + [0, v, 0], lo[2::2] + [0, u, 0], 0.16, 0.14)


def railing(k, P, rail=True):
    """Yellow cast railing along the points P [n, 3] on the edge of the footway: posts, a broad rail, upright bars with a frieze of crosses."""
    H = 1.1
    P = np.asarray(P, float)
    up = np.array([0, 0, 1.0])
    with k.use("ochre"):
        for a, b in ((H - 0.1, 0.1), (0.1, 0.08), (0.7, 0.05))[:(3, 2, 1)[k.lod]]:
            q = P + up * a
            d = np.gradient(q, axis=0)
            o = np.cross(d, up)
            o /= np.linalg.norm(o, axis=1, keepdims=True)
            w = 0.085 if a > 1 else 0.05
            loft(k, np.stack([q + o * w, q + o * w + up * b, q - o * w + up * b, q - o * w], 1)[:, ::-1], caps=False)
    if k.lod == 2:
        sheets(k, P[:-1], P[1:], P[1:] + up * H, P[:-1] + up * H, 0.6, "frieze")
        return
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(1, round(L[-1] / 2.1))
    q = np.column_stack([np.interp(np.linspace(0, L[-1], n + 1), L, P[:, i]) for i in range(3)])
    if k.lod == 0:
        with k.use("ochre"):
            bars(k, q, q + up * (H - 0.1), 0.15)
    veil(k, P + up * 0.16, P + up * 0.74, 0.19, "fence", cross=False)
    sheets(k, P[:-1] + up * 0.74, P[1:] + up * 0.74, P[1:] + up * (H - 0.08), P[:-1] + up * (H - 0.08), 0.32, "frieze")


def deck(k, road, s0, s1, width, side_y=(-1, 1)):
    """Deck between the stations s0 and s1: slab, footway plates with brackets, corbel frieze, railings."""
    x = np.unique(np.concatenate([[s0, s1], road.x[(road.x > s0 + 0.5) & (road.x < s1 - 0.5)]]))
    if k.lod:
        x = halved(x) if k.lod == 1 else np.linspace(s0, s1, max(2, round((s1 - s0) / 45) + 1))
    z, w = road.z(x), width(x)
    if k.lod == 2:
        with k.use("under"):
            bar(k, x, 0, z - DECK, 2 * w, DECK + FOOTWAY - 0.1, mats=["under", "corbels", "asphalt", "corbels"])
    else:
        inner = np.minimum(w - 2.6, w * 0.86)
        with k.use("under"):
            bar(k, x, 0, z - DECK, 2 * inner, DECK - BELOW, mats=["under", "ochre", "asphalt", "ochre"])
            for t in side_y:
                m = (inner + w - 0.35) / 2
                bar(k, x, t * m, z - 0.22, w - 0.35 - inner, 0.26, mats=["under", "ochre", "asphalt", "ochre"], caps=False)
        for t in side_y:
            c = [(-0.5, -0.4), (-0.18, -0.36), (-0.1, 0.02), (0.02, 0.06), (0.02, 0.2), (-0.5, 0.2)]
            rows = np.stack([np.column_stack([x, t * (w + p), z + q]) for p, q in c], 1)
            with k.use("ochre"):
                loft(k, rows if t > 0 else rows[:, ::-1], ["ochre", "corbels", "ochre", "ochre", "ochre", "ochre"] if t > 0 else ["ochre", "ochre", "ochre", "corbels", "ochre", "ochre"], caps=True)
            n = max(1, round((s1 - s0) / (2.2 if k.lod == 0 else 6.6)))
            q = np.linspace(s0 + 0.6, s1 - 0.6, n + 1)
            zq, wq = road.z(q), width(q)
            iq = np.interp(q, x, inner)
            if k.lod == 0:                                           # brackets under the footway
                f = np.array([[0, 1, 2], [5, 4, 3], [0, 3, 4], [0, 4, 1]])         # both sides and the slanted lower edge
                lean = np.array([[u, -0.3 * t, -0.5] for u in (-1.0, 1.0) for _ in range(3)])
                with k.use("ochre"):
                    for a, b, c0, i0 in zip(q, zq, wq, iq):
                        v = [(a + u * 0.09, t * y, b + h) for u in (-1, 1) for y, h in ((i0, -0.9), (c0 - 0.4, -0.32), (i0, -0.2))]
                        k.mesh(v, f if t < 0 else f[:, ::-1], None, lean / np.linalg.norm(lean, axis=1)[:, None])
    for t in side_y:
        railing(k, np.column_stack([x, t * (w - 0.22), z + 0.2]) if t > 0 else np.column_stack([x, t * (w - 0.22), z + 0.2])[::-1])


def figure(k):
    """Winged woman on the prow of a ship, 6 m high; looks towards -y, stands with her back at y = 0, z = 0 on the plinth."""
    if k.lod == 2:
        k.frustum([(-1.2, -1.6), (1.2, -1.6), (1.2, 0), (-1.2, 0)], 6.0, 0.6)
        return
    c = [("cap", 0, -0.3, 0.55, 0, -0.55, 1.5, 0.75, 0.95), ("cap", 0, -0.6, 1.9, 0, -1.5, 2.25, 0.85, 0.42), ("cap", 0, -1.6, 2.3, 0, -1.95, 2.75, 0.3, 0.18), (0, -0.2, 2.2, 1.15, 0.7, 0.35),
         # figure: lap, body, chest, head with crown
         ("cap", -0.3, -0.5, 2.7, -0.3, -1.15, 2.75, 0.34, 0.27), ("cap", 0.3, -0.5, 2.7, 0.3, -1.15, 2.75, 0.34, 0.27), ("cap", -0.3, -1.2, 2.7, -0.28, -1.25, 1.95, 0.25, 0.2), ("cap", 0.3, -1.2, 2.7, 0.28, -1.25, 1.95, 0.25, 0.2),
         ("cap", 0, -0.42, 2.8, 0, -0.42, 3.75, 0.46, 0.4), (0, -0.62, 3.75, 0.42, 0.28, 0.25), ("cap", 0, -0.45, 4.1, 0, -0.5, 4.5, 0.16, 0.14), (0, -0.55, 4.75, 0.25, 0.28, 0.31), (0, -0.5, 5.02, 0.27, 0.27, 0.1),
         ("cap", -0.5, -0.45, 3.85, -0.72, -0.7, 3.2, 0.17, 0.14), ("cap", 0.5, -0.45, 3.85, 0.72, -0.7, 3.2, 0.17, 0.14), ("cap", -0.72, -0.7, 3.2, -0.2, -1.1, 3.15, 0.14, 0.12), ("cap", 0.72, -0.7, 3.2, 0.2, -1.1, 3.15, 0.14, 0.12)]
    for s in (-1, 1):
        for i in range(6):                                           # wings
            u = i / 5
            c.append(("cap", s * (0.45 + 0.35 * u), -0.05, 3.7 + 0.5 * u, s * (0.95 + 0.42 * u), 0.0, 3.1 + 2.85 * u, 0.17, 0.09))
        c += [("cap", s * 0.75, -0.7, 1.7, s * 1.05, -1.05, 0.12, 0.09, 0.16), ("cap", s * 0.95, -0.25, 1.75, s * 1.3, -0.45, 0.12, 0.09, 0.16), ("cap", s * 0.5, -0.9, 1.35, s * 0.95, -0.2, 1.5, 0.16, 0.2)]     # oars, garland
    k.blobs(c, 0.085, smooth=0.5, tris=950 if k.lod == 0 else 160)


def crown_block(k, w, d):
    """Pedestal over a pier in the line of the railing with relief and the stone crown (photo 10); z = 0 at the footway, looks towards -y."""
    q = lambda g: [(-w / 2 - g, -d / 2 - g), (w / 2 + g, -d / 2 - g), (w / 2 + g, d / 2 + g), (-w / 2 - g, d / 2 + g)]
    with k.use("trim"):
        k.prism(q(0), -0.2, 1.25)
        if k.lod < 2:
            k.sweep([(0, 0), (0.1, 0.05), (0.1, 0.16), (0, 0.2)], q(0), True, 0); k.sweep([(0, 0), (0.14, 0.08), (0.14, 0.24), (-0.1, 0.3)], q(0), True, 1.12)
            k.flat(Polygon(q(-0.08)), 1.42)
            k.lathe([(0.75, 1.4), (0.75, 1.55), (0.5, 1.65), (0.52, 2.05), (0.6, 2.1), (0.6, 2.2), (0.5, 2.45), (0.25, 2.62), (0.08, 2.68), (0, 2.7)] if k.lod == 0 else [(0.7, 1.4), (0.55, 2.2), (0, 2.65)], 10 if k.lod == 0 else 6, crease=40)
        if k.lod == 0:
            k.box(0.09, 0.09, 0.42, z=2.66); k.box(0.3, 0.09, 0.09, z=2.86, bottom=True)
            with k.at(0, -d / 2 - 0.02, 0.62):
                k.blobs([(0, 0, 0, 0.42, 0.14, 0.5), ("cap", -1.7, 0, 0.0, -0.5, 0, -0.1, 0.16, 0.24), ("cap", 1.7, 0, 0.0, 0.5, 0, -0.1, 0.16, 0.24)], 0.07, tris=180)


def pier(k, road, s0):
    """River pier: battered plinth with round ends, stone body up to the deck, figures at both ends."""
    P = nose(3.75, 12.5, 18.6, "round", (7, 4, 2)[k.lod])
    R = lambda d: scaled(P, d, d)
    top = float(road.z(s0)) + FOOTWAY
    w = float(half_width(s0))
    with k.at(s0, 0):
        with k.use("plinth"):
            battered(k, [(R(0.9), -4.0), (R(0.0), PLINTH - 0.75)], top=False)
        with k.use("trim"):
            battered(k, [(R(0.0), PLINTH - 0.75), (R(0.16), PLINTH - 0.65), (R(0.16), PLINTH - 0.5), (R(0.05), PLINTH - 0.45), (R(0.05), PLINTH - 0.1), (R(-0.25), PLINTH), (R(-1.4), PLINTH + 0.35)] if k.lod < 2 else [(R(0), PLINTH - 0.75), (R(-0.3), PLINTH)])
        with k.use("stone"):
            k.box(4.7, 2 * (w - 1.6), top - 0.5 - PLINTH, z=PLINTH)
        for t in (-1, 1):
            with k.at(0, t * (w - 1.6), 0, yaw=0 if t < 0 else 180):
                with k.use("figure"):
                    with k.at(0, -0.1, PLINTH + 0.1):
                        figure(k)
                with k.use("trim"):
                    if k.lod < 2:
                        q = [(-2.35, 0.9), (-2.35, 0), (2.35, 0), (2.35, 0.9)]
                        k.sweep([(0, 0), (0.16, 0.06), (0.16, 0.24), (0.1, 0.3), (0.1, 0.95), (0.7, 1.15), (0.95, 1.2), (0.95, 1.5), (1.15, 1.56), (1.15, 1.8), (0, 1.85)], q, z=top - 2.05)
                        if k.lod == 0:
                            for i in range(5):
                                k.box(0.36, 0.62, 0.72, (i - 2) * 1.05, -0.36, top - 1.7, bottom=True)
                    with k.at(0, -1.0, top):
                        crown_block(k, 4.9, 1.1)


def lamp(k, s, y, z):
    """Lamp post with three lanterns, 8 m high (photos 04, 14)."""
    with k.at(s, y, z):
        if k.lod < 2:
            with k.use("lampgreen"):
                k.lathe([(0.3, 0), (0.3, 0.5), (0.2, 0.7), (0.24, 1.2), (0.1, 1.5), (0.08, 5.3), (0.06, 6.7), (0.14, 6.8)] if k.lod == 0 else [(0.28, 0), (0.12, 1.4), (0.07, 6.8)], 4, crease=100)
                for q in (-1, 1):
                    k.tube([(0, 0, 5.4), (0, q * 0.5, 5.25), (0, q * 0.8, 5.6)] if k.lod == 0 else [(0, 0, 5.4), (0, q * 0.8, 5.6)], 0.045, 4)
                    if k.lod == 0:
                        k.tube([(0, q * 0.1, 6.3), (0, q * 0.55, 6.5), (0, q * 0.7, 6.15), (0, q * 0.45, 6.0)], 0.035, 3)
        for y0, z0 in ((0, 6.8), (-0.8, 5.6), (0.8, 5.6)) if k.lod < 2 else ((0, 6.2),):
            lantern4(k, 0, y0, z0, 0.95, "lampgreen", "glass")
        k.lamp(0, 0, 6.9, 14)


def mast(k, s, z):
    """Mast of the tram wires in the middle of the bridge with two scrolled arms (photo 14)."""
    if k.lod == 2:
        return
    with k.at(s, -0.2, z), k.use("lampgreen"):
        k.lathe([(0.26, 0), (0.26, 0.9), (0.14, 1.1), (0.11, 5.6), (0.18, 5.75), (0.08, 6.0), (0.06, 7.0), (0, 7.4)], 6 if k.lod == 0 else 4, crease=100)
        for q in (-1, 1):
            k.tube([(0, 0, 6.1), (0, q * 2.6, 6.35), (0, q * 3.6, 6.1), (0, q * 3.9, 5.7)] if k.lod == 0 else [(0, 0, 6.1), (0, q * 3.8, 6.0)], 0.06, 4)
            if k.lod == 0:
                k.tube([(0, q * 0.1, 5.2), (0, q * 0.9, 5.5), (0, q * 1.5, 6.2)], 0.04, 3)


def obelisk(k, z):
    """Stone needle with a bronze belt and lamps at the bridgeheads (photo 11)."""
    q = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
    with k.use("trim"):
        battered(k, [(q(0.85), z - 0.3), (q(0.85), z + 0.5), (q(0.72), z + 0.62), (q(0.72), z + 0.85), (q(0.56), z + 1.1), (q(0.52), z + 1.9), (q(0.46), z + 2.0), (q(0.31), z + 5.6), (q(0.02), z + 5.95)] if k.lod < 2 else [(q(0.8), z), (q(0.3), z + 5.8)])
    if k.lod < 2:
        with k.use("lampgreen"):
            k.sweep([(0, 0), (0.08, 0.03), (0.08, 0.5), (0, 0.56)], q(0.52), True, z + 1.75)
            for a in (0, 180):
                with k.at(yaw=a):
                    k.tube([(0, -0.55, z + 1.7), (0, -0.95, z + 2.1), (0, -0.85, z + 2.8), (0, -0.95, z + 3.0)], 0.09, 5)
    for a in (-1, 1):
        lantern4(k, 0, a * 0.95, z + 3.0, 1.0, "lampgreen", "glass")
    k.lamp(0, 0, z + 3.6, 9)


def arm(k, name, laid):
    road, place = ROADS[name], PLACE[name]
    arches(k, road)
    deck(k, road, 0.5, END, half_width)
    for s0 in PIERS:
        pier(k, road, s0)
        for t in (-1, 1):
            for d in (-1, 1):
                k.flood(s0 + d * 6.5, t * 8, PLINTH + 0.8, 26)                       # up into the arches
            k.flood(s0, t * 18.0, PLINTH + 0.6, 24, aim=(0, -t)); k.flood(s0, t * 23.0, 3.0, 45, aim=(0, -t))
    for a, b, _ in SPANS:
        for t in (-1, 1):                                            # along the outer ribs (photo 13: the arches shine over their whole length)
            for u in (0.2, 0.5, 0.8):
                x = a + (b - a) * u
                k.flood(x, t * 16.5, float(road.z(x)) - 6.5, 55)
    q = np.arange(24.0, END, 35.2)
    for s0 in q:
        for t in (-1, 1):
            lamp(k, s0, t * (float(half_width(s0)) - 0.85), float(road.z(s0)) + FOOTWAY)
        mast(k, s0 + 17.6, float(road.z(s0 + 17.6)))
    # abutment and approach to the end of the ramp
    far = float(road.x[-1])
    w = float(half_width(END)) + 0.25
    with k.at(END + 3.0, 0):
        for t in (-1, 1):
            with k.at(0, t * (w - 0.9)):
                obelisk(k, float(road.z(END + 3)) + FOOTWAY)
    body = shapely.union_all([shapely.box(END - 0.4, -w, far - 12, w), flare(place, END + 60).buffer(0.01)]).buffer(0.3, join_style="mitre").buffer(-0.3, join_style="mitre").simplify(0.1)
    body = max(shapely.get_parts(body), key=lambda g: g.area)
    gaps = under_ways(place)
    if k.lod < 2:
        openings(k, body, gaps, road, place, "stone", "rib", lintel=LINTEL)
    rim_walls(k, place, NAME, body, road, "stone", "trim", gaps, LINTEL, skip=lambda p, r: max(p[0], r[0]) < END + 1)
    with k.use("asphalt"):
        half = shapely.box(-8, -w - 3, far, w + 3)                     # this side of the seam at the bend
        tilt = math.tan(math.radians((ARMS["buda"] - 180 - ARMS["pest"]) / 2))                       # half of the bend
        turn = 1 if name == "buda" else -1
        seam = Polygon([(turn * -20 * tilt, -20), (400, -20), (400, 20), (turn * 20 * tilt, 20)])
        edge = Polygon([(-8, -half_width(0) + 0.3), (0, -half_width(0) + 0.3), (END, -half_width(END) + 0.3), (far + 0.1, -w), (far + 0.1, w), (END, half_width(END) - 0.3), (0, half_width(0) - 0.3), (-8, half_width(0) - 0.3)])
        a = -ARMS[name]
        mine = affinity.rotate(affinity.translate(laid, -B[0], -B[1]), a, origin=(0, 0))
        drape(k, shapely.make_valid(edge.intersection(seam).intersection(half)).difference(mine if k.lod < 2 else shapely.box(8, -20, END, 20)), road, FOOTWAY - 0.004 if k.lod < 2 else 0.05)


def middle(k, laid):
    """Middle pier at the bend and the arm to the island."""
    top = float(ROADS["buda"].z(0)) + FOOTWAY
    n = (7, 4, 2)[k.lod]
    south = [(11.8 * math.cos(a) + 2.8, -4.5 + 10.5 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 2 * n + 1)]
    plan = Polygon(south + [(15.0, 27.5), (-9.4, 27.5)])
    grow = lambda d: np.asarray(shapely.geometry.polygon.orient(plan.buffer(d, join_style="mitre")).exterior.coords)[:-1]
    c0 = np.asarray(shapely.geometry.polygon.orient(plan).exterior.coords)[:-1]
    m = c0.mean(0)
    R = lambda d: m + (c0 - m) * (1 + d / 12.0)
    with k.use("plinth"):
        battered(k, [(R(1.0), -4.0), (R(0), PLINTH - 0.75)], top=False)
    with k.use("trim"):
        battered(k, [(R(0), PLINTH - 0.75), (R(0.16), PLINTH - 0.6), (R(0.16), PLINTH - 0.1), (R(-0.3), PLINTH), (R(-1.2), PLINTH + 0.3)])
    body = shapely.geometry.polygon.orient(Polygon([(-4.9, -3.4), (10.3, -3.4), (11.9, 1.0), (13.4, 25.9), (-7.4, 25.9), (-6.3, 1.0)]))
    with k.use("stone"):
        k.prism(body, PLINTH, top - 0.6)
    with k.at(2.7, -3.4, 0):
        with k.use("figure"):
            with k.at(0, 0, PLINTH + 0.1, scale=1.1):
                figure(k)
        with k.use("trim"):
            if k.lod < 2:
                k.sweep([(0, 0), (0.16, 0.06), (0.16, 0.24), (0.1, 0.3), (0.1, 0.95), (0.7, 1.15), (0.95, 1.2), (0.95, 1.5), (1.15, 1.56), (1.15, 1.8), (0, 1.85)], [(-7.6, 0.9), (-7.6, 0), (7.6, 0), (7.6, 0.9)], z=top - 2.05)
                if k.lod == 0:
                    for i in range(15):
                        k.box(0.36, 0.62, 0.72, (i - 7) * 1.05, -0.36, top - 1.7, bottom=True)
            with k.at(0, -0.6, top):
                k.box(15.4, 1.1, 1.1, 0, 0, -0.1); k.box(15.6, 1.3, 0.18, 0, 0, 1.0, bottom=True)
                crown_block(k, 5.2, 1.4)
    k.flood(2.8, -11, PLINTH + 0.6, 40, aim=(0, 1))
    # island arm: one arch with four ribs
    with k.at(*ISLE.o, 0, yaw=math.degrees(math.atan2(ISLE.u[1], ISLE.u[0]))):
        r = ISLE_ROAD
        L = ISLAND[1] - ISLAND[0]
        width = lambda s: np.interp(s, [0, 5, 80], [8.5, 6.85, 6.65])
        n = (18, 10, 6)[k.lod]
        s = np.linspace(0.5, L, n + 1)
        foot, last = 102.85 - WATER, float(r.z(L)) - 3.4
        up = float(r.z(s[0])) - DECK - RIB
        line = np.interp(s, [s[0], L], [foot, last])
        bow = lambda u: 4 * u * (1 - u)
        u = (s - s[0]) / (L - s[0])
        rise = min((float(r.z(q)) - DECK - RIB - float(np.interp(q, [s[0], L], [foot, last]))) / float(bow((q - s[0]) / (L - s[0]))) for q in np.linspace(8, L - 6, 30))
        z = line + rise * bow(u)
        h = RIB * 0.85 * np.sqrt(1 + np.gradient(z, s) ** 2)
        P = np.linspace(s[0], L, 17)
        roof, low = r.z(P) - DECK + 0.1, np.interp(P, s, z + h)
        for y in ((-5.3, 5.3, -1.8, 1.8) if k.lod < 2 else (-5.3, 5.3)):
            with k.use("ochre"):
                bar(k, s, y, z, 0.6, h, mats=["ochre", "rib", "ochre", "rib"])
                a, b = np.column_stack([P, 0 * P + y, low - 0.05]), np.column_stack([P, 0 * P + y, np.maximum(roof, low)])
                ok = roof - low > 0.35
                if k.lod == 0:
                    bars(k, a[ok], b[ok], 0.3, 0.26, up=(0, 1, 0))
                    ok = (roof - low)[:-1] > 0.9
                    bars(k, a[:-1][ok], b[1:][ok], 0.12, 0.24); bars(k, b[:-1][ok], a[1:][ok], 0.12, 0.24)
                else:
                    veil(k, a, b + [0, 0, 0.05], 4.4, "web")
        if k.lod < 2:
            crossbeams(k, P[1:-1], np.interp(P[1:-1], s, z) + 0.7, 5.3, 0.26, 0.4, "ochre")
        deck(k, r, 0.4, L, width)
        for q in (14.0, 38.0, 62.0):
            for t in (-1, 1):
                lamp(k, q, t * 5.9, float(r.z(q)) + FOOTWAY)
        rim_walls(k, ISLE, NAME, flare(ISLE, L), r, "stone", "trim", skip=lambda p, q: max(p[0], q[0]) < L + 0.2)
        far = float(r.x[-1])
        with k.use("stone"):                                         # front of the abutment under the end of the arch
            wall_to_ground(k, [(L, 6.7), (L, 0.0), (L, -6.7)], np.full(3, float(r.z(L)) + FOOTWAY), ISLE)
        a = -math.degrees(math.atan2(ISLE.u[1], ISLE.u[0]))
        mine = affinity.rotate(affinity.translate(laid, -ISLE.o[0], -ISLE.o[1]), a, origin=(0, 0))
        with k.use("asphalt"):
            drape(k, shapely.box(0.4, -6.6, far, 6.6).difference(mine), r, FOOTWAY - 0.004 if k.lod < 2 else 0.05)


def build(k):
    materials(k)
    laid = strips(site, 420)
    for name, yaw in ARMS.items():
        with k.at(*B, 0, yaw=yaw):
            arm(k, name, laid)
    middle(k, laid)
    calm(k)


if __name__ == "__main__":
    coarse_light(10.0, 28.0, 0.4)
    export("margaret_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), deck=deck_lines(), pads=PADS,
           info={"name": "Margaret Bridge", "local": "Margit híd", "year": 1876, "by": "Ernest Goüin"})
