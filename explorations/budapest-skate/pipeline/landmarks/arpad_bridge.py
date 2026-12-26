"""Arpad Bridge, 1939-1950 by Janos Kossalka, widened 1980-1984.              run: python landmarks/arpad_bridge.py

Frame of docs/landmarks.md: x along the bridge to Pest, y upstream, z = 0 at the water (96.5 m above the sea).

Looked up. Spans from the west: 65 + 65 + 45 (land) + 82 + 103 + 103 + 82 + 90 (Margaret Island) + 76 + 102 + 76 + 64 m; underside of the girders 110.36 m above the sea over the
channels, haunches of 16 to 19 m length that end 3.9 m lower on the piers (drawing in the album of the Danube Commission). Set on the map with the banks of the island at x = 70 and
160, the row of piers ends at the mapped ends of the deck, x = -475 and 478. Width 35.4 m (Wikipedia); the outline of the deck with the round ramp comes from the map.
Road: 115.5 m in the middle, 115.3 at 200 m, 113.7 at 455 m on the Pest side (laser). The Buda side is taken 0.7 m lower at the same distance, because its street lies lower: a guess.
From photographs 01, 05, 06, 07, 10: girders 2.6 m behind the edge with brackets under the footway, curved lower flanges, piers with rounded ends and a sunk middle, white railing,
low tubular rail beside the roadway, lamps with two arms, poles of the tram between the tracks, ramp on columns with a curved wall.

The map makes one deck of the bridge, its ramps and the flyover at Florian ter, 1.8 km together. The flyover and the round ramp on Margaret Island run beside and under other ways of
that deck, so they are left to the city (LEFT, leaves= of kit.export), which can lay two floors there (pipeline/storeys.py). The rest outside the river is here, as plain slabs on
columns. Its heights are those the city would calculate (pipeline/decks.py), lifted where they leave the bridge.
"""
import functools
import heapq
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import decks  # noqa: E402
import packlib  # noqa: E402
import storeys  # noqa: E402
from kit import export  # noqa: E402
from kit.kit import _earcut  # noqa: E402
from kit.site import Site, _decks  # noqa: E402
from shared_group2 import edge_of, meet, side_ends, BELOW, FOOTWAY, WATER, Road, bar, bars, battered, bulbs, calm, coarse_light, fan, halved, loft, nose, scaled, slab_fence, strips, under_ways, veil  # noqa: E402

E, N, FRONT = 927.94, 4431.34, 199.6
site = Site(E, N, FRONT)
END = 478.0
RIVER_PIERS = (-410.0, -218.0, -115.0, -12.0, 236.0, 338.0)          # piers with haunches
BANK_PIERS = (-475.0, -345.0, -300.0, 70.0, 160.0, 414.0)            # stone piers that reach up to the deck
GIRDERS = (-14.6, -10.2, -4.2, 4.2, 10.2, 14.6)
HALF = 17.7
mid = lambda x: 7.0 + 0.0028 * np.asarray(x, float)                 # middle of the deck, from the outline
road = Road([(-END, 112.3), (-455, 113.0), (-380, 114.1), (-300, 114.8), (-200, 115.2), (-100, 115.45), (0, 115.5), (100, 115.45), (200, 115.3), (300, 114.95), (380, 114.4), (455, 113.7), (END, 112.9)], mid)
LOOP, ARMS, MAIN = 0.075, 0.08, 0.06                                # slopes of the round ramp, of the short arms, of the streets behind the bridge
LINK = 10.0                                                         # metres: a shorter way at the edge of the bridge is a link to the bank and stays with the bridge
ROUND = "w27833777"                                                 # the round ramp, from the bridge down to where it goes under it


@functools.lru_cache(maxsize=1)
def the_deck():
    """The deck of the map without the ways that the model leaves to the city, which stand in "left"."""
    d = next(d for d in _decks() if d["name"] == "Árpád híd")
    west = lambda w: site.to_local(*np.asarray(w["line"], float)[:, :2].T)[0].max() < -END + 8 and shapely.LineString(np.asarray(w["line"], float)[:, :2]).length > LINK
    left = [i for i, w in enumerate(d["way"]) if w["id"] in (ROUND, "w29268798") or west(w)]                              # with the cycle track along the outside of the ramp
    own = [i for i in range(len(d["way"])) if i not in left]
    level = [np.column_stack([np.asarray(w["line"], float)[:, :2], np.zeros(len(w["line"]))]) for w in d["way"]]
    return {**storeys.divided(d, [own, left], level, 0)[0], "left": [d["way"][i] for i in left]}


def on_bridge(x, y):
    """Points of the bridge proper, without the ramps of the island."""
    return abs(x) <= END + 1 and (-13.6 if 102 < x < 140 else -12.6) < y < 27.5       # over the island a footway lies a little outside


def levelled(p, z):
    """Altitude z of the calculation at the point p of an approach, put right behind the bridge in Pest. The map calls a point of the main road at x = 685 "ground", where the terrain
    has a hole of 2 m, and the cycle track got its height over a footpath from the top of the bank beside it, 3 m too high. Both now run level with the other roadway (111.5 m)."""
    x, y = p
    if 539 < x < 600 and 24 < y < 40:
        return max(float(ground(x, y)) + WATER + 0.15, 108.85)
    if 600 <= x < 632 and y > 15:
        return float(np.interp(x, [600, 612, 632], [111.0, 111.3, 111.3]))
    if x >= 632 and y > -20 and y > -8 - (x - 632) * 0.055:
        return float(np.interp(x, [632, 655, 700, 772, 795, 812], [111.3, 111.45, 111.5, 111.5, 111.3, float(ground(817, y)) + WATER]))
    return z


@functools.lru_cache(maxsize=1)
def graph():
    """Heights along all ways of the deck in the frame of the site: [(way, points [n, 2], altitudes [n], path that leads there from the bridge)]."""
    d = the_deck()
    solved = decks.solve(d, packlib.Terrain(pads=False))
    ways = []
    for w, a in zip(d["way"], solved):
        p = np.column_stack(site.to_local(a[:, 0], a[:, 1]))
        foot = w["kind"] == "foot" and p[:, 0].max() > 632
        ways.append((w, p, a[:, 2] if foot else np.array([levelled(q, z) for q, z in zip(p, a[:, 2])])))
    key = lambda p: (round(p[0] / 0.6), round(p[1] / 0.6))
    nodes, edges, best, old = {}, {}, {}, {}
    for w, p, z in ways:
        slope = lambda x, y: MAIN if w["half"] > 4.5 else ARMS
        for i in range(len(p)):
            a = key(p[i])
            nodes.setdefault(a, p[i]); old[a] = max(old.get(a, -1), z[i])
            if i:
                b = key(p[i - 1])
                q = float(np.hypot(*(p[i] - p[i - 1])))
                edges.setdefault(a, []).append((b, q, slope(*p[i]))); edges.setdefault(b, []).append((a, q, slope(*p[i])))
    heap, drop, back = [], {}, {}
    for a, p in nodes.items():
        if on_bridge(*p):
            drop[a] = 0.0
            best[a] = road.z(p[0]) + WATER
            heapq.heappush(heap, (-best[a], a))
    while heap:                                                     # highest first: every node gets the height with the least fall from the bridge
        z, a = heapq.heappop(heap)
        if -z < best[a] - 1e-9:
            continue
        for b, q, s in edges.get(a, []):
            if on_bridge(*nodes[b]):
                continue
            h = best[a] - q * s
            if h > best.get(b, -1):
                best[b] = h; back[b] = a
                heapq.heappush(heap, (-h, b))
    out = []
    for w, p, z in ways:
        if not on_bridge(*p[0]) and (on_bridge(*p[-1]) or best.get(key(p[-1]), -1) > best.get(key(p[0]), -1)):
            w, p, z = {**w, "on_ground": w["on_ground"][::-1]}, p[::-1], z[::-1]                                             # from the bridge outwards
        alt = np.array([road.z(q[0]) + WATER if on_bridge(*q) else max(old[key(q)], best.get(key(q), -1)) for q in p])
        lead, a = [], key(p[0])
        while a in back:
            a = back[a]
            h = road.z(nodes[a][0]) + WATER if on_bridge(*nodes[a]) else max(old[a], best[a])
            lead.append((*nodes[a], h))
        out.append((w, p, alt, lead[::-1]))
    return out


def loop_end():
    """Altitude of the round ramp where it goes under the bridge."""
    p = np.asarray(next(w for w in the_deck()["left"] if w["id"] == ROUND)["line"], float)[:, :2]
    return float(road.z(0.0)) + WATER - LOOP * float(np.hypot(*np.diff(p, axis=0).T).sum())


@functools.lru_cache(maxsize=1)
def lines():
    """Deck lines for the ground step. It takes a line only if at least 480 m of it run on the deck, so every ramp begins with a run along the bridge."""
    middle = [(float(x), float(mid(x)), float(a)) for x, a in zip(road.x, road.alt)]
    out = [middle]
    for w, p, alt, lead in graph():
        if all(on_bridge(*q) for q in p) or w["id"] == "w58507826":       # the path at the edge has its line already
            continue
        arm = [*lead, *((*q, a) for q, a in zip(p, alt))]
        if on_bridge(*arm[-1][:2]) and not on_bridge(*arm[0][:2]):
            arm = arm[::-1]
        x0 = arm[0][0]
        run = middle if x0 > 0 else middle[::-1]
        run = [q for q in run if (q[0] < x0 - 6 if x0 > 0 else q[0] > x0 + 6)]
        keep = [arm[0]]
        for q in arm[1:-1]:                                         # a point every 9 m is enough
            if math.dist(q[:2], keep[-1][:2]) > 9:
                keep.append(q)
        aside = lambda q: (q[0], q[1] + 2.5 * np.clip((q[0] - 590) / 10, 0, 1), q[2]) if q[1] > 12 else q               # not within 3 m of the deck of Róbert Károly körút, which decks.py would
        out.append([tuple(map(float, aside(q))) for q in [*run, *keep, *arm[-2:]]])                                       # take for a part of this bridge: it ended 3.4 m over the street
    # a line that is wholly contained in another one says nothing new
    ends = [tuple(np.round(l[-1][:2], 1)) for l in out]
    inner = {tuple(np.round(q[:2], 1)) for l in out for q in l[:-1]}
    return [l for i, l in enumerate(out) if i == 0 or not (ends[i] in inner or ends[i] in ends[:i])]


@functools.lru_cache(maxsize=1)
def long_lines():
    return [np.array(decks.extended(np.array(l), (True, True))) for l in lines()]


@functools.lru_cache(maxsize=1)
def surface():
    """Heights of the approaches on the same grid on which pack_ground.py lays the decks, so that the body of the bridge fits under its road."""
    o, _ = plan()
    T = packlib.Terrain
    c = shapely.get_coordinates(o)
    e, n = site.to_world(c[:, 0], c[:, 1])
    grid = lambda v, zero: zero + decks.GRID * np.arange(math.floor((v.min() - 8 - zero) / decks.GRID), math.ceil((v.max() + 8 - zero) / decks.GRID) + 1)
    ge, gn = grid(e, T.E0), grid(n, T.N0)
    x, y = site.to_local(*np.meshgrid(ge, gn, indexing="ij"))
    m = shapely.dwithin(o, shapely.points(x, y), 6.0)
    z = np.full(x.shape, np.nan)
    z[m] = decks.height(long_lines(), x[m], y[m]) - WATER
    of = RegularGridInterpolator((ge, gn), z, bounds_error=False, fill_value=np.nan)
    return lambda q: of(np.column_stack(site.to_world(q[:, 0], q[:, 1])))


def height(x, y):
    """Road surface in the frame of the model at any points of the deck; the same rule as in decks.py."""
    x, y = np.asarray(x, float).ravel(), np.asarray(y, float).ravel()
    z = np.zeros(len(x))
    river = (np.abs(x) < 455) & ((x < 66) | (x > 168))
    z[river] = road.z(x[river])
    if (~river).any():
        q = surface()(np.column_stack([x[~river], y[~river]]))
        off = np.isnan(q)                                              # places outside the grid
        if off.any():
            q[off] = decks.height(long_lines(), x[~river][off], y[~river][off]) - WATER
        z[~river] = q
    return z


def ground(x, y):
    return site.altitude() + site.ground(np.asarray(x, float), np.asarray(y, float)) - WATER


def path_pads(path, z0, slope, half, step=4.0):
    """Ground levelled along a street that comes down from the bridge: level pieces of `step` metres, each a little lower, until they meet the terrain."""
    p = np.asarray(path, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = lambda q: np.array([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])
    out = []
    for q in np.arange(0, s[-1] - step, step):
        a, b = at(q), at(q + step)
        z = z0 - slope * (q + step / 2)
        if z < float(ground(*((a + b) / 2))) + 0.1:
            break
        d = (b - a) / np.hypot(*(b - a))
        n = np.array([-d[1], d[0]]) * half
        out.append(([tuple(map(float, c)) for c in (a - n, b - n, b + n, a + n)], float(z)))
    return out


@functools.lru_cache(maxsize=1)
def pads():
    """The tram leaves the deck at both ends, the ramps of the island go on under the bridge and to the south: there the ground comes up to them."""
    out = []
    for f, alt in ((-1, 112.3), (1, 112.9)):
        y0, y1 = (1.8, 13.2) if f < 0 else (3.8, 15.2)
        x = float(np.median(edge_of(site, "Árpád híd", f, np.linspace(y0 + 1, y1 - 1, 9), f * END)))
        out += path_pads([(x, (y0 + y1) / 2), (x + f * 160, (y0 + y1) / 2 - f * 1.5)], alt - WATER - 0.02, 0.055, (y1 - y0) / 2)
    z = loop_end() - WATER
    under = path_pads([(94.5, 30), (92, 13), (90, 0), (88, -15), (85.5, -32), (82, -52), (78, -75)], z, 0.075, 5.6)
    out += under
    z = float(height([91.5], [-48])[0])
    out += path_pads([(92.5, -48.5), (89, -72), (85, -98), (80, -125), (73, -158), (64, -195)], z, 0.075, 7.0)
    for f, y0, y1 in ((-1, 1.8, 13.2), (1, 3.8, 15.2)):              # the exact edge of the tram's deck
        out += meet(site, "Árpád híd", lines(), f, y0, y1, x=f * END, back=8.0, signs=())
    out += held_down()
    return out + side_ends(site, "Árpád híd", lines(), shapely.box(-END - 4, 0, -END + 4, 15).union(shapely.box(END - 4, 2, END + 4, 17)), skip={w["id"] for w in the_deck()["left"]})


def held_down(step=6.0, room=0.5):
    """The roads behind the bridge are bridges on the map but lie on the ground for long pieces: pads keep the ground under them, 3.2 m inside their edges."""
    o = shapely.make_valid(site.local(the_deck()["outline"])).buffer(-3.2)
    out = []
    cells = [(x, -40.0, 80.0) for x in np.arange(626, 814, step)] + [(x, y, 12.0) for x in np.arange(494, 626, step) for y in np.arange(-48, 372, 12.0)]
    for x, y, high in cells:
        for p in shapely.get_parts(o.intersection(shapely.box(x, y, x + step + 0.1, y + high + 0.1))):
            if p.geom_type != "Polygon" or p.area < 2:
                continue
            q = shapely.get_coordinates(p.segmentize(1.5))
            q = np.concatenate([q, q * 0.5 + shapely.get_coordinates(p.centroid) * 0.5])
            top = decks.height(long_lines(), *q.T).min() - WATER
            g = ground(*q.T)
            if g.max() > top - 0.35:
                out.append(([tuple(map(float, c)) for c in p.exterior.coords[:-1]], float(min(top - room, g.min() + 0.2))))
    return out


def materials(k):
    k.material("steel", "#c3c3bb", vary=0.2, rough=0.7)
    k.material("web", "#b9b9b0", pattern="panes", size=(3.2, 6.0), line=0.02, color2="#8f8a7c", vary=0.24, rough=0.7)
    k.material("under", "#6f6a60", pattern="planks", size=(3.2, 1.3), line=0.05, color2="#403c35", vary=0.2, rough=0.85)
    k.material("rail", "#d8dad8", vary=0.06, rough=0.55)
    k.material("fence", "#d4d7d5", pattern="lattice", size=(1, 1000), line=0.3, rough=0.6)
    k.material("asphalt", "#7f7d79", vary=0.12, rough=0.95)
    k.material("stone", "#b4a68d", pattern="ashlar", size=(1.5, 0.62), line=0.022, color2="#6d624c", vary=0.24, rough=0.93)
    k.material("concrete", "#c0b594", vary=0.22, rough=0.93)         # painted walls of the island ramp
    k.material("grey", "#a19d92", vary=0.2, rough=0.93)
    k.material("pole", "#9aa09f", rough=0.5, metal=0.4)
    k.material("glass", "#ffe9c4", kind="light", lit=1.5, rough=0.3)


def soffit(x):
    """Lower edge of the girders."""
    x = np.asarray(x, float)
    r = road.z(x)
    d = np.abs(x[:, None] - np.array(RIVER_PIERS)).min(1)
    flat = np.minimum(110.36 - WATER, r - 4.0)
    return flat - 3.9 * np.clip(1 - (d - 1.0) / 18.5, 0, 1) ** 2


def stations():
    s = [np.linspace(-END, END, 26), BANK_PIERS]
    for p in RIVER_PIERS:
        s.append(p + np.array([-19.5, -14, -9, -4.5, -0.9, 0.9, 4.5, 9, 14, 19.5]))
    s = np.unique(np.round(np.concatenate(s), 2))
    return s[(np.abs(s) <= END) & np.concatenate([[True], np.diff(s) > 0.7])]


def girders(k):
    X = stations()
    if k.lod == 1:
        X = X[(np.arange(len(X)) % 2 == 0) | np.isin(X, [*BANK_PIERS, -END, END]) | (np.abs(X[:, None] - np.array(RIVER_PIERS)).min(1) < 20)]
    if k.lod == 2:
        keep = np.unique(np.concatenate([BANK_PIERS, [-END, END], *[p + np.array([-19.5, -8, -1, 1, 8, 19.5]) for p in RIVER_PIERS]]))
        X = keep[np.abs(keep) <= END]
    for a, b in ((-END, 70.0), (160.0, END)):
        for t in GIRDERS if k.lod == 0 else (-14.6, 14.6):
            outer = abs(t) > 14
            x = X[(X >= a) & (X <= b)]
            if not outer:                                              # the inner ones with half the stations
                x = np.unique(np.concatenate([x[::2], x[-1:]]))
            low, m, r = soffit(x), mid(x), road.z(x)
            with k.use("web"):
                bar(k, x, m + t, low + 0.1, 0.4 if k.lod < 2 else 2.0, r - 0.55 - low - 0.1, caps=False)
            if k.lod == 0 and outer:
                with k.use("steel"):
                    bar(k, x, m + t, low, 0.95, 0.12, caps=False)
        if k.lod == 2:
            continue
        q = np.arange(a + 3.2, b, 6.4)
        rz, lz, my = road.z(q), soffit(q), mid(q)
        with k.use("under"):                                         # cross girders and wind bracing
            f = lambda y, z: np.column_stack([q, my + y, z])
            bars(k, f(-14.6, rz - 0.85), f(14.6, rz - 0.85), 0.4, 0.6, sides=(0, 1, 3))
            if k.lod == 0:
                for t0, t1 in zip(GIRDERS[:-1], GIRDERS[1:]):
                    if t1 - t0 < 7:
                        bars(k, f(t0, lz + 0.35)[::2], f(t1, lz + 0.35)[::2], 0.25, 0.3, sides=(0, 1, 3))
        with k.use("steel"):
            for s in (-1, 1):                                       # brackets under the footways, stiffeners of the outer girders
                foot, tip = f(s * 14.7, rz - 1.5), f(s * (HALF - 0.2), rz - 0.5)
                bars(k, foot[::1 + k.lod], tip[::1 + k.lod], 0.2, 0.26, sides=(0, 1, 3))
                if k.lod == 0:
                    bars(k, f(s * 14.9, lz + 0.1)[::2], f(s * 14.9, rz - 0.6)[::2], 0.16, 0.2, up=(0, 1, 0), sides=(0, 1, 3))
    for a, b in ((-END, 70.0), (160.0, END)):                       # slab with its edges
        x = X[(X >= a) & (X <= b)]
        x = x if k.lod < 2 else np.linspace(a, b, 12)
        z, m = road.z(x), mid(x)
        with k.use("under"):
            bar(k, x, m, z - 0.6, 2 * HALF - 0.4, 0.6 - BELOW, mats=["under", "steel", "asphalt", "steel"])
        with k.use("steel"):
            for s in (-1, 1):
                bar(k, x, m + s * (HALF - 0.12), z - 0.62, 0.24, 0.62 + FOOTWAY + 0.05)


def pieces(poly, cell):
    """The polygon cut into the cells of a grid."""
    if poly.is_empty:
        return []
    x0, y0, x1, y1 = poly.bounds
    out = []
    for i in np.arange(math.floor(x0 / cell), math.ceil(x1 / cell)):
        column = poly.intersection(shapely.box(i * cell, y0 - 1, (i + 1) * cell, y1 + 1))
        if column.is_empty:
            continue
        for j in np.arange(math.floor(y0 / cell), math.ceil(y1 / cell)):
            g = column.intersection(shapely.box(i * cell, j * cell, (i + 1) * cell, (j + 1) * cell))
            out += [shapely.geometry.polygon.orient(p) for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 0.3]
    return out


def finer(v, f, limit):
    """Triangles over the plan split at the middle of each edge where the road is farther than `limit` metres from the straight edge: where ramps part from the bridge a flat
    triangle would stick out of the street by up to 4 m."""
    for _ in range(7):
        z = height(*v.T)
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        edges, of = np.unique(e, axis=0, return_inverse=True)
        of = of.reshape(3, -1).T                                      # numbers of the edges ab, bc, ca of each triangle
        middle = v[edges].mean(1)
        long = np.hypot(*(v[edges[:, 0]] - v[edges[:, 1]]).T)
        cut = (np.abs(height(*middle.T) - z[edges].mean(1)) > limit) & (long > 1.0)
        dent = np.abs(height(*v[f].mean(1).T) - z[f].mean(1)) > limit     # the middle of the triangle is off: split its longest edge
        far = of[np.arange(len(f)), long[of].argmax(1)][dent]
        cut[far[long[far] > 1.0]] = True
        if not cut.any():
            break
        number = np.full(len(edges), -1)
        number[cut] = len(v) + np.arange(cut.sum())
        v = np.concatenate([v, middle[cut]])
        out = []
        for (a, b, c), m in zip(f, number[of]):
            while m[0] < 0 and (m >= 0).any():                        # turn until the first edge is a split one
                (a, b, c), m = (b, c, a), np.roll(m, -1)
            ab, bc, ca = m
            if ab < 0:
                out += [(a, b, c)]
            elif bc < 0 and ca < 0:
                out += [(a, ab, c), (ab, b, c)]
            elif ca < 0:
                out += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
            elif bc < 0:
                out += [(a, ab, ca), (ab, b, c), (ab, c, ca)]
            else:
                out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        f = np.array(out)
    return v, f


def draped(k, p, lift, up=True, limit=0.5):
    """The shape laid on the road, true to `limit` metres. What lies hidden under the road (lift < 0) is lowered as far as it would stick out."""
    v, f = _earcut(p)
    v, f = np.asarray(v, float), np.asarray(f)
    if k.lod < 2:
        v, f = finer(v, f, limit)
    z = height(*v.T)
    if lift < 0 and up:
        w = np.array([[1, 1, 1], [3, 3, 0], [3, 0, 3], [0, 3, 3], [4, 1, 1], [1, 4, 1], [1, 1, 4]]) / np.array([3, 6, 6, 6, 6, 6, 6])[:, None]
        at = np.einsum("sc,tcd->tsd", w, v[f]).reshape(-1, 2)
        lift -= max(0.0, float((np.einsum("sc,tc->ts", w, z[f]).ravel() - height(*at.T)).max()))
    k.mesh(np.column_stack([v, z + lift]), f if up else f[:, ::-1], uv=v)


@functools.lru_cache(maxsize=1)
def plan():
    """Outline of the deck in the frame of the site and its surfaces."""
    o = shapely.make_valid(site.local(the_deck()["outline"]))
    o = max(shapely.get_parts(o), key=lambda q: q.area)
    return o, strips(site, 1000)


def approaches(k):
    """Everything that is not a girder: slabs on columns for the ramps of the island and the streets on both banks."""
    o, laid = plan()
    river = shapely.union_all([shapely.box(-END + 0.5, -13.5, 70, 28), shapely.box(160, -13.5, END - 0.5, 28)])
    body = o.difference(river)
    thick = 0.95
    gaps = under_ways(site)
    body = body.simplify((0.35, 0.8, 1.5)[k.lod])
    cell = (30.0, 45.0, 90.0)[k.lod]
    fill = []
    for p in pieces(body, cell):
        c = np.array(p.exterior.coords)
        z, g = height(*c.T), ground(*c.T)
        with k.use("asphalt"):                                       # the city lays its road surfaces 7 cm above this
            draped(k, p, -BELOW)
        clear = float((z - thick - g).mean())
        if clear < 2.6:                                             # low parts are walls filled with earth
            fill.append(p)
            continue
        with k.use("under" if k.lod else "grey"):
            draped(k, p, -thick, up=False)
    solid = shapely.union_all(fill).buffer(0.02).buffer(-0.02).difference(gaps) if fill else Polygon()
    with k.use("concrete"):
        for p in shapely.get_parts(solid):
            if p.geom_type != "Polygon" or p.area < 2:
                continue
            p = shapely.geometry.polygon.orient(p.simplify(0.1 if k.lod < 2 else 1.0))
            for ring in (p.exterior, *p.interiors):
                walls(k, ring, lambda x, y: height(x, y) - thick + 0.05, lambda x, y, top: np.minimum(ground(x, y) - 1.2, top - 0.5), (9.0, 20.0, 60.0)[k.lod])
    # edge of the slab, railing on it
    mouths = shapely.union_all([shapely.Point(q).buffer(w["half"] + 2.2) for w, p, _, _ in graph() for q, e in ((p[0], w["on_ground"][0]), (p[-1], w["on_ground"][1])) if e] + joints())
    rings = [o.exterior] + [r for r in o.interiors if Polygon(r).area > 60 and Polygon(r).buffer(-2).area > 5]
    for n, ring in enumerate(rings):                                 # the first is the outer edge (shapely hands out a new object for each .exterior, so `is` does not work)
        ring = shapely.geometry.polygon.orient(Polygon(ring), 1 if n == 0 else -1).exterior
        ring = ring.simplify((0.4, 0.9, 2.0)[k.lod])
        with k.use("concrete"):
            walls(k, ring, lambda x, y: height(x, y) + FOOTWAY + 0.12, lambda x, y, top: height(x, y) - thick, (12.0, 20.0, 60.0)[k.lod], skip=river)
        c = shapely.segmentize(ring, (12.0, 20.0, 60.0)[k.lod])
        c = np.array(c.coords)
        z, g = height(*c.T), ground(*c.T)
        free = (z - g > 0.75) & ~shapely.contains_xy(mouths, c[:, 0], c[:, 1])
        d = np.gradient(c, axis=0)
        n = np.column_stack([d[:, 1], -d[:, 0]]) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]                                   # outwards
        inner = np.column_stack([c - n * 0.34, z + FOOTWAY + 0.12])       # top and inner face of the edge beam
        out, foot = np.column_stack([c, inner[:, 2]]), inner - [0, 0, 0.34]
        if k.lod:                                                    # the inner side of the edge beam as one slope; without it one looks through the beam from above
            with k.use("concrete"):
                for i in range(len(c) - 1):
                    if math.dist(c[i], c[i + 1]) > 0.02 and not shapely.contains_xy(river, *((c[i] + c[i + 1]) / 2)):
                        k.face([out[i], out[i + 1], foot[i + 1], foot[i]])
            if k.lod == 2:
                continue
        else:
            with k.use("concrete"):
                for i in range(len(c) - 1):
                    if math.dist(c[i], c[i + 1]) > 0.02 and not shapely.contains_xy(river, *((c[i] + c[i + 1]) / 2)):
                        k.face([out[i], out[i + 1], inner[i + 1], inner[i]])
                        if math.dist(c[i], c[i + 1]) > 1.0:
                            k.face([inner[i], inner[i + 1], foot[i + 1], foot[i]])
        P = np.column_stack([c - n * 0.14, z + FOOTWAY + 0.06])
        i = 0
        while i < len(P):                                           # one fence for each run of free points
            j = i
            while j < len(P) and free[j]:
                j += 1
            if j - i > 1:
                if k.lod:                                            # a sheet is enough far away, but the skater must not go through it: level 1 is also the collision mesh
                    veil(k, P[i:j] + [0, 0, 0.08], P[i:j] + [0, 0, 1.05], 0.15, "fence", cross=False)
                else:
                    slab_fence(k, P[i:j], 1.1, 12.0, "rail", "fence", 0.15, 0.1)
            i = j + 1
    if k.lod == 2:
        return
    # what the map leaves bare between the lanes
    with k.use("grey"):
        for p in pieces(body.difference(laid.buffer(0.02)).simplify(0.25), 40.0):
            if p.area > 3.0:
                draped(k, p, FOOTWAY - 0.004, limit=(0.05, 0.15)[k.lod])
    columns(k, o, river, gaps, thick)


def joints():
    """Places at which the ways that the model leaves to the city go on."""
    ends = lambda w: [site.to_local(*p[:2]) for p in (w["line"][0], w["line"][-1])]
    own = [q for w in the_deck()["way"] for q in ends(w)]
    return [shapely.Point(p).buffer(w["half"] + 1.5) for w in the_deck()["left"] for p in ends(w) if any(math.dist(p, q) < 0.05 for q in own)]


def walls(k, ring, top, foot, step, skip=None):
    """Upright faces along a ring (its outside on the right)."""
    c = np.array(shapely.segmentize(ring, step).coords)
    t = top(*c.T)
    b = np.minimum(foot(*c.T, t), t - 0.05)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    for i in range(len(c) - 1):
        if run[i + 1] - run[i] < 1e-3 or skip is not None and shapely.contains_xy(skip, *((c[i] + c[i + 1]) / 2)):
            continue
        k.mesh([[*c[i], b[i]], [*c[i + 1], b[i + 1]], [*c[i + 1], t[i + 1]], [*c[i], t[i]]], [[0, 1, 2], [0, 2, 3]], uv=[[run[i], b[i]], [run[i + 1], b[i + 1]], [run[i + 1], t[i + 1]], [run[i], t[i]]])


def columns(k, o, river, gaps, thick):
    inside = o.buffer(-1.2)
    keep = gaps.buffer(1.1)
    placed = []
    for w, p, alt, _ in graph():
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        off = max(0.0, w["half"] - 1.4)
        for q in np.arange(7, s[-1], 17.0):
            a = np.array([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])
            b = np.array([np.interp(q + 0.5, s, p[:, 0]), np.interp(q + 0.5, s, p[:, 1])])
            d = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            for side in (-1, 1) if off > 1.6 else (0,):
                x, y = a + np.array([-d[1], d[0]]) * off * side
                if shapely.contains_xy(river, x, y) or not shapely.contains_xy(inside, x, y) or shapely.contains_xy(keep, x, y) or any(math.dist((x, y), r) < 6 for r in placed):
                    continue
                z, g = float(height([x], [y])[0]) - thick, float(ground(x, y))
                if z - g < 2.4:
                    continue
                placed.append((x, y))
                with k.use("concrete"):
                    k.lathe([(0.42, g - 0.8), (0.42, z - 0.35), (0.75, z)], (6, 4, 3)[k.lod], x, y, crease=60)


def piers(k):
    n = (6, 3, 2)[k.lod]
    P = nose(2.5, 15.0, 18.0, "round", n)
    for x in RIVER_PIERS:
        top = float(soffit(np.array([x]))[0]) - 0.75
        with k.at(x, float(mid(x))):
            with k.use("stone"):
                battered(k, [(scaled(P, 0.9, 0.9), -4.5), (scaled(P, 0.0, 0.0), top)])
            if k.lod < 2:
                with k.use("grey"):                                    # raised blocks at the ends and bearings
                    for s in (-1, 1):
                        k.prism([(-2.2, s * 11.0 - 4.2), (2.2, s * 11.0 - 4.2), (2.2, s * 11.0 + 4.2), (-2.2, s * 11.0 + 4.2)], top - 0.1, top + 0.3)
                with k.use("steel"):
                    for t in GIRDERS:
                        k.frustum(shapely.box(-0.8, t - 0.6, 0.8, t + 0.6), 0.75, 0.55, top + 0.02)
    for x in BANK_PIERS:
        r = float(road.z(x))
        g = float(min(ground(x, mid(x) - 17), ground(x, mid(x) + 17), ground(x, mid(x)))) - 1.5
        low = float(soffit(np.array([x]))[0])
        with k.at(x, float(mid(x))):
            with k.use("stone"):
                k.box(4.4, 33.0, low - 0.05 - g, 0, 0, g)
                for s in (-1, 1):                                       # towers of rough stone at both ends, up to the edge of the deck
                    if 60 < x < 170 and s > 0:
                        continue
                    k.box(5.4, 3.4, r - 0.75 - g, 0, s * 17.4, g)
            if k.lod < 2:
                with k.use("grey"):
                    for s in (-1, 1):
                        if 60 < x < 170 and s > 0:
                            continue
                        k.box(5.9, 3.9, 0.35, 0, s * 17.4, r - 0.8, bottom=True)


def edges(x):
    """Outer edges of the two roadways at the stations x, from the map."""
    _, laid = plan()
    area = shapely.union_all([g for name, c, g in site.decks(900) if c == "road" and name == "Árpád híd"])
    lo, hi = [], []
    for q in x:
        cut = area.intersection(shapely.LineString([(q, -14), (q, 29)]))
        lo.append(cut.bounds[1]); hi.append(cut.bounds[3])
    return np.array(lo), np.array(hi)


def furniture(k):
    """Low rail beside the roadway, lamps, poles of the tram."""
    if k.lod == 0:
        for a, b in ((-470.0, 62.0), (172.0, 470.0)):
            x = np.linspace(a, b, round((b - a) / 28) + 1)
            lo, hi = edges(x)
            for y, s in ((lo, -1), (hi, 1)):
                y = np.where(np.abs(y - np.median(y)) > 1.0, np.median(y), y) + s * 0.22
                z = road.z(x) + FOOTWAY
                with k.use("rail"):
                    for h, w in ((0.95, 0.07), (0.55, 0.055)):
                        bar(k, x, y, z + h, w, w, caps=False)
                    q = np.linspace(a, b, round((b - a) / 12.0) + 1)
                    v = np.column_stack([q, np.interp(q, x, y), road.z(q) + FOOTWAY - 0.05])
                    bars(k, v, v + [0, 0, 1.05], 0.08)
                with k.use("pole"):
                    bar(k, x, y - s * 0.12, z + 0.28, 0.05, 0.3, caps=False)          # crash barrier
    for i, x in enumerate(np.arange(-455, 456, 35.0)):
        m = float(mid(x)); z = float(road.z(x))
        for t in (-5.2, 5.2):
            head = [(x, m + t + s * 1.9, z + 9.9) for s in (-1, 1)]
            if k.lod < 2:
                with k.use("pole"):
                    k.lathe([(0.13, 0), (0.12, 1.2), (0.075, 9.6)], 6 if not k.lod else 4, x, m + t, z)
                    if k.lod == 0:
                        for h in head:
                            k.beam((x, m + t, z + 9.5), h, 0.07)
                    else:
                        k.beam((x, m + t - 1.9, z + 9.8), (x, m + t + 1.9, z + 9.8), 0.09)
            bulbs(k, [(a, b, c - 0.05) for a, b, c in head], 0.16 if k.lod < 2 else 0.3, "glass")
            k.lamp(x, m + t, z + 9.4, 34)
        if k.lod < 2:
            with k.use("pole"):
                k.lathe([(0.14, 0), (0.1, 7.6)], 6 if not k.lod else 4, x + 17.5, m, float(road.z(min(x + 17.5, END))))
                if k.lod == 0 and x < 450:
                    zz = float(road.z(x + 17.5))
                    k.beam((x + 17.5, m - 3.2, zz + 6.3), (x + 17.5, m + 3.2, zz + 6.3), 0.07)
                    with k.nocollide():
                        k.beam((x + 17.5, m - 3.2, zz + 6.35), (x + 17.5, m, zz + 7.5), 0.035); k.beam((x + 17.5, m + 3.2, zz + 6.35), (x + 17.5, m, zz + 7.5), 0.035)
    if k.lod == 0:                                                  # contact wires
        with k.use("pole"), k.nocollide():
            x = np.linspace(-455, 455, 27)
            for t in (-2.9, 2.9):
                P = np.column_stack([x, mid(x) + t, road.z(x) + 5.9])
                bars(k, P[:-1], P[1:], 0.025)


def build(k):
    materials(k)
    girders(k)
    approaches(k)
    piers(k)
    furniture(k)
    if k.lod < 2:
        _, laid = plan()
        with k.use("asphalt"):                                       # strips between the lanes on the bridge itself
            x = [road.x[(road.x > a) & (road.x < b)] for a, b in ((-END, 70), (160, END))]
            for (a, b), q in zip(((-END, 70.0), (160.0, END)), x):
                q = np.concatenate([[a], q, [b]])
                box = Polygon([(p, mid(p) - HALF + 0.24) for p in q] + [(p, mid(p) + HALF - 0.24) for p in q[::-1]])
                rest = box.difference(laid.buffer(0.02))
                for p in pieces(rest, 40.0):
                    if p.area > 0.5:
                        draped(k, p, FOOTWAY - 0.004, limit=(0.05, 0.15)[k.lod])
    calm(k)


if __name__ == "__main__":
    coarse_light(14.0, 40.0)
    export("arpad_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(40, 24, 24), deck=lines(), pads=pads(), leaves=[w["id"] for w in the_deck()["left"]], info={"name": "Arpad Bridge", "local": "Árpád híd", "year": 1950, "by": "János Kossalka"})
