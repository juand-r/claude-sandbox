"""Stage 2: the lines on which people walk, for the near files (web/src/world/people_walks.js).  Needs the parts "props" and "sky".

The ground that belongs to walkers (pavements, squares, paths, crossings) is drawn into a picture of 0.4 m per pixel, without everything that stands on it.  Its
middle lines are the net; each point knows how much room there is to both sides.

  wp  [n, 5]  x, z (units of 2 cm from the centre of the region), y (cm above the sea), room to each side in dm | visible sky << 8, kind of ground (KINDS)
  we  [m, 6]  first point, number of points, people at the busiest hour for each 100 m in halves | course of the day << 8 (COURSES), 1 = crosses a carriageway, 2 = with lights,
              node at its beginning, node at its end
  ws  [k, 5]  places where people stay: x, z, y, direction they look (65536 = 360 degrees), weight | kind << 8 (0 stop, 1 way into the underground, 2 lawn of a park)
  wb  [b, 4]  places for birds: x, z, y, kind (BIRDS)
Lines meet where their nodes are the same; at the border of a region where the end points lie together.

    python pack_walks.py [k/n]
"""
import pickle
import sys
from collections import Counter
from functools import lru_cache

import cv2
import numpy as np
import scipy.ndimage as nd
import shapely
from skimage.morphology import skeletonize

import common
import container
import decks
import packlib as P
from pack_ground import load_part
from pack_lines import off_low_decks
from landmark_solids import Solids
from surface import Surface

CELL = 0.4                                                         # metres per pixel
MARGIN = 26.0                                                      # metres around the region that are drawn too, so that the lines of neighbours meet
PAVED = {"setts", "road", "tram_paved"}                             # ground of carriageways: walkers have it where the street or square is pedestrian
ZONE = 3.5                                                         # half of the width of a pedestrian street that is a line on the map, metres
OLD = {"residential", "living_street"}                             # such streets, paved with setts and without a pavement, have walkers on their sides: Castle hill
BESIDE = 5.0                                                       # a pavement counts for a street up to this distance, metres
KINDS = {"sidewalk": 0, "plaza": 1, "path": 2, "stairs": 3, "concrete": 1, "bridge_deck": 0}
CROSSING, DECK = 4, 5
BIRDS = ["pigeon", "crow", "gull"]
APART = {"pigeon": 48.0, "crow": 90.0, "gull": 150.0}              # metres between two flocks
COURSES = ["living", "shops", "main", "park", "night"]             # what the day looks like there; the curves are in people_walks.js
FINE = 5                                                           # places are rounded to this many units of 2 cm: it saves a fifth of the bytes
ROOM = 0.45                                                        # half of the narrowest gap that somebody walks through, metres
HEAD = 1.9                                                         # what hangs higher does not stop anybody
SPUR = 5.0                                                         # dead ends shorter than this (and than 1.6 times the room there) are no ways
SMALL = {"residential", "living_street", "unclassified", "service", "tertiary"}
WEIGHT = {"supermarket": 3, "mall": 9, "restaurant": 1.3, "cafe": 1.5, "fast_food": 1.8, "pub": 1.2, "bar": 1.2, "museum": 2.5, "theatre": 1.5, "cinema": 1.5, "university": 4, "hotel": 1.2, "church": 0.8, "office": 0.4, "vacant": 0.0, "bath": 2.0, "bank": 0.8}
NIGHT = {"pub", "bar", "restaurant", "fast_food"}
BUSY = {"Vörösmarty tér": (60, 22), "Deák Ferenc tér": (60, 20), "Váci utca": (22, 24), "Deák Ferenc utca": (22, 16), "Szent István tér": (45, 16), "Zrínyi utca": (20, 12), "Oktogon": (60, 14), "Nyugati tér": (80, 16),
        "Széll Kálmán tér": (80, 14), "Blaha Lujza tér M": (80, 13), "Kálvin tér": (70, 12), "Fővám tér": (60, 12), "Baross tér": (90, 14), "Móricz Zsigmond körtér": (80, 12), "Kossuth Lajos tér": (80, 6), "Hősök tere": (70, 9),
        "Szentháromság tér": (60, 10), "Tárnok utca": (22, 6), "Dísz tér": (45, 8), "Szent György tér": (60, 9), "Tóth Árpád sétány": (15, 3), "Clark Ádám tér": (60, 6), "Széchenyi István tér": (60, 6), "Batthyány tér": (60, 7), "Liszt Ferenc tér": (40, 12), "Ráday utca": (20, 6), "Kazinczy utca": (20, 7),
        "Király utca": (20, 4), "Andrássy út": (28, 4), "Erzsébet tér": (70, 8), "Ferenciek tere": (60, 12), "Jászai Mari tér": (60, 7), "Astoria M": (60, 9), "Kossuth Lajos utca": (22, 7), "Rákóczi út": (25, 5)}
LATE = {"Erzsébet tér", "Deák Ferenc tér", "Kazinczy utca", "Király utca", "Liszt Ferenc tér", "Ráday utca"}                 # those of BUSY where the evening is the fullest time: bars, beer gardens, people who sit in the park
# places that every visitor of the city knows, by the names on the map: metres round them, more people for each 100 m of line
HUBS = {"Örs vezér tere": 34, "Újbuda-központ": 26, "Göncz Árpád városközpont": 26, "Határ út": 20, "Lehel tér": 20, "Corvin-negyed": 22, "Déli pályaudvar": 18, "Boráros tér": 24, "Kelenföld vasútállomás": 16, "Kőbánya-Kispest": 22, "Újpest-városkapu": 14, "Népliget": 12, "Nagyvárad tér": 16, "Flórián tér": 10}
SPOTS = [((3790, 6942), 26)]                                       # the same for a place without a named stop on the map: Újpest-központ
HUB, HUB_REACH = 7, 75.0                                           # the same for the other stations of underground and suburban railway; metres round their stops
BASE = 2.2                                                         # people for each 100 m of a pavement without any shop or stop, at the fullest hour, in the inner town (a guess like the others)
# How much of that, and of the people whom shops draw, there is beside a street.  Fitted to the people on 98 street photographs (docs/PEOPLE.md): before, a small street had 0.8 and a main road 1.35 everywhere in the city.
SIDE = 0.45                                                        # small streets
MAIN = (1600, 2400, 3500), (1.35, 0.36, 0.18)                      # main roads, by metres from Deak ter: full up to the ring, hardly anybody walks along those farther out
ALLEY, ALLEY_MAIN = 1.2, 2.0                                       # pedestrian streets, and those beside a main road: no car takes photographs there, so these are still guesses
PARKS = {"Városliget": 9, "Margit-sziget": 9, "Szent István park": 10, "BudaPart": 9, "Jubileumi-park": 6, "Városmajor": 6, "Vérmező": 6, "Millenáris park": 9, "Bikás park": 6, "Orczy park": 5, "II. János Pál pápa tér": 6, "Haller park": 5, "Népliget": 2.5, "Óbudai-sziget": 2.5}
PARK, LAWN = 1.5, 13.0                                             # the same for all other parks; metres between two groups on a lawn
STEEP, STEEP_STAIRS = 0.55, 1.1                                    # nobody walks up more than this (height by length): there is a wall which the map does not know
BRIDGES = {"Széchenyi lánchíd": 34, "Szabadság híd": 26, "Margit híd": 20, "Erzsébet híd": 12, "Petőfi híd": 9, "Zielinski híd": 24, "Rákóczi híd": 4, "Árpád híd": 4}      # people for each 100 m of both footways at the fullest hour (a guess by a resident's memory of summer)
GIRDERS = {"Széchenyi lánchíd": 0.95}                               # bridges whose girders stand on the mapped footway: metres free to each side of the footway line of the model
ON_DECK = 0.12                                                     # metres of the footway above the line of its bridge (as in surface.py)
LINK, LINK_STEP = 7.0, 0.5                                         # metres from the end of a bridge to the line of the pavement that goes on, and the greatest step between them
KERB = 0.10                                                        # a point more where the ground is so much higher or lower than the line between two points
TOWN = 4500.0                                                      # metres round Deak ter: other streets of the same name farther out are not meant

@lru_cache(maxsize=12)
def ground(rx, rn):
    f = common.BUILD / "ground_cache" / "part" / f"{rx}_{rn}.pkl"
    return load_part(rx, rn) if f.exists() else {}


@lru_cache(maxsize=1)
def things():
    """Obstacles of the whole city that are not in the part "props", shops and stops as points, crossings, streets."""
    with open(P.BUILD / "objects.pkl", "rb") as f:
        o = pickle.load(f)
    with open(P.BUILD / "ground_cache" / "net.pkl", "rb") as f:
        blocks = [b for b in pickle.load(f)["blocks"] if b["storey"] == "ground" and b["kind"] == "street" and b["tags"]["highway"] in SMALL]
    names = o["meta"]["codes"]["shop"]["kind"]
    s = o["shop"]
    word = np.array([names[int(k)] for k in s["kind"]])
    w = np.array([WEIGHT.get(k, 1.0) for k in word]) * np.where(s["floor"] == 0, 1.0, 0.3)
    m = o["metro_door"]
    t = o["stop"]
    stop_word = o["meta"]["codes"]["stop"]["kind"]
    big = np.array([{"tram": 2.6, "hev": 3.0}.get(stop_word[int(k)], 1.2) for k in t["kind"]])
    pull = np.concatenate([np.column_stack([s["e"], s["n"], w]), np.column_stack([m["e"], m["n"], np.full(len(m), 5.0)]), np.column_stack([t["e"], t["n"], big])]).astype(float)
    night = np.column_stack([s["e"], s["n"], w])[np.isin(word, list(NIGHT))].astype(float)
    tree = o["tree"]
    tree = tree[tree["h"] > 2]
    parks, liked = lawns()
    ways = streets()
    ends = [(b["raw"], b["tags"]["highway"]) for b in blocks if len(b["raw"]) > 1]
    return dict(hubs=hubs(t, m), parks=shapely.STRtree(parks), liked=liked, pull=pull, night=night, trees=np.column_stack([tree["e"], tree["n"], np.clip(tree["r"] * 0.075, 0.12, 0.45)]).astype(float), crossing=o["crossing"], stop=t, metro=m, streets=ends, street_tree=shapely.STRtree([shapely.linestrings(b) for b, _ in ends]),
                main=main_streets(ways), busy=busy_places(ways), zone=pedestrian(ways), old=shapely.STRtree([g.buffer(ZONE) for g, t in ways if t["highway"] in OLD]))


def hubs(stop, door):
    """Stops at the stations of the underground and of the suburban railway, and their doors: (tree of the places, more people for each 100 m)"""
    from scipy.spatial import cKDTree
    near = cKDTree(np.column_stack([door["e"], door["n"]])).query(np.column_stack([stop["e"], stop["n"]]))[0] < 70
    names = np.char.lower(np.concatenate([stop["name"].astype(str), door["station"].astype(str)]))
    at = np.concatenate([np.column_stack([stop["e"], stop["n"]]), np.column_stack([door["e"], door["n"]])]).astype(float)
    more = np.concatenate([np.where(near, float(HUB), 0.0), np.full(len(door), float(HUB))])
    middle = np.hypot(at[:, 0] - 1100, at[:, 1]) < 9000
    for name, v in HUBS.items():
        m = np.char.startswith(names, name.lower()) & middle
        if not m.any():
            raise ValueError(f"pack_walks.py: no stop and no station called {name}")
        more[m] = v
    at, more = np.concatenate([at[more > 0], [xy for xy, _ in SPOTS]]), np.concatenate([more[more > 0], [v for _, v in SPOTS]])
    return cKDTree(at), more


@lru_cache(maxsize=1)
def lawns():
    """Parks of the map and how many people more go there."""
    with open(P.BUILD / "map_cache" / "osm.pkl", "rb") as f:
        a = [(p, t.get("name")) for g, t in pickle.load(f)["area"] if t.get("leisure") == "park" for p in shapely.get_parts(g)]
    missing = set(PARKS) - {name for _, name in a}
    if missing:
        raise ValueError(f"pack_walks.py: no park called {missing}")
    return [p for p, _ in a], np.array([PARKS.get(name, PARK) for _, name in a], float)


def streets(kind="way"):
    """[(shape, tags)] of the streets on the map; kind "area": squares that are drawn as an area"""
    with open(P.BUILD / "map_cache" / "osm.pkl", "rb") as f:
        return [(g, t) for g, t in pickle.load(f)[kind] if t.get("highway")]


def busy_places(ways):
    """[(lines of a place, metres, more people, full in the evening)]"""
    ways = [(g, t["name"]) for g, t in ways if t.get("name") in BUSY]
    middle, out = shapely.Point(1027, -64), []
    for name, (r, more) in BUSY.items():
        g = [w for w, n in ways if n == name and w.distance(middle) < TOWN]
        if not g:
            raise ValueError(f"pack_walks.py: no way called {name} on the map")
        out.append((shapely.union_all(g), r, more, name in LATE))
    return out


def main_streets(ways):
    big = [g for g, t in ways if t["highway"] in ("primary", "secondary", "primary_link", "secondary_link", "tertiary")]
    foot = [g for g, t in ways if t["highway"] == "pedestrian"]
    return shapely.STRtree(big), shapely.STRtree(foot)


def pedestrian(ways):
    """Streets and squares that belong to walkers, whatever they are paved with."""
    return shapely.STRtree([g.buffer(ZONE) for g, t in ways if t["highway"] == "pedestrian"] + [p for g, t in streets("area") if t["highway"] == "pedestrian" for p in shapely.get_parts(g)])


@lru_cache(maxsize=1)
def footprints():
    """For each kind of prop: the box round everything lower than a head, (x0, x1, z0, z1) in the frame of the game, or None."""
    meta, a = container.read(common.DATA / "props" / "library.bin")
    out = []
    v = a["cv"].reshape(-1, 3)
    for k in meta["kinds"]:
        s = k["solid"]
        c = v[s[0]:s[0] + s[1]] * k["unit"] if s else np.zeros((0, 3))
        c = c[c[:, 1] < HEAD]
        out.append((c[:, 0].min(), c[:, 0].max(), c[:, 2].min(), c[:, 2].max()) if len(c) else None)
    return out, [k["name"] for k in meta["kinds"]]


@lru_cache(maxsize=1)
def landmarks():
    return Solids()


class Sheet:
    """Picture of a square of the ground."""

    def __init__(self, rx, rn):
        self.e0, self.n0 = rx * P.REGION - MARGIN, rn * P.REGION - MARGIN
        self.size = int(round((P.REGION + 2 * MARGIN) / CELL))
        self.free = np.zeros((self.size, self.size), np.uint8)
        self.kind = np.zeros((self.size, self.size), np.uint8)

    def px(self, a):
        a = np.asarray(a, float)
        return np.round((a - (self.e0, self.n0)) / CELL * 16 - 8).astype(np.int32)                   # four more bits for cv2: shift=4

    def fill(self, poly, target, value):
        rings = [self.px(poly.exterior.coords)] + [self.px(i.coords) for i in poly.interiors]
        cv2.fillPoly(target, rings, value, shift=4)

    def boxes(self, corners, value=0):
        for c in self.px(corners):
            cv2.fillConvexPoly(self.free, c, value, shift=4)

    def line(self, line, half, target, value):
        cv2.polylines(target, [self.px(line)], False, value, max(1, int(round(2 * half / CELL))), shift=4)

    def at(self, i, j):
        """Middle of a pixel, column i, row j -> east, north."""
        return self.e0 + (np.asarray(i) + 0.5) * CELL, self.n0 + (np.asarray(j) + 0.5) * CELL


def around(rx, rn):
    return [(rx + i, rn + j) for j in (0, -1, 1) for i in (0, -1, 1)]


def sheet(rx, rn, surface):
    """The walkers' ground as a picture; which crossings were used; the ground without the crossings, with the things on it."""
    s, t, boxes = Sheet(rx, rn), things(), footprints()[0]
    view = shapely.box(s.e0, s.n0, s.e0 + s.size * CELL, s.n0 + s.size * CELL)
    paved, setts, zone, old, wet = (np.zeros_like(s.free) for _ in range(5))
    for name, target in (("zone", zone), ("old", old)):
        for k in t[name].query(view, predicate="intersects"):
            s.fill(t[name].geometries[k], target, 1)
    for r in around(rx, rn):
        g = ground(*r)
        for part in ("poly", "poly_outside"):
            for c, items in g.get(part, {}).items():
                if c in PAVED:
                    for q in items:
                        if q.intersects(view):
                            s.fill(q, paved, 1)
                            if c == "setts":
                                s.fill(q, setts, 1)
                if c == "water":
                    for q in items:
                        if q.intersects(view):
                            s.fill(q, wet, 1)
                if c in KINDS:
                    for q in items:
                        if q.intersects(view) and (c != "concrete" or q.area > 60):
                            s.fill(q, s.free, 1)
                            s.fill(q, s.kind, KINDS[c])
    wide = cv2.morphologyEx(s.free, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))                     # a pavement on which one can walk
    bare = cv2.distanceTransform(1 - wide, cv2.DIST_L2, 5) * CELL > BESIDE
    own = ((paved & zone | setts & old & bare) & (s.free ^ 1)) > 0
    s.free[own], s.kind[own] = 1, KINDS["plaza"]
    s.free = cv2.morphologyEx(s.free, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))                   # hair cracks between neighbours
    walk = s.free.copy()
    for r in around(rx, rn):
        for what in ("fence", "wall", "railing"):
            for x in off_low_decks(ground(*r).get(what, [])):
                s.line(x["line"], 0.2, s.free, 0)
        f = P.PACK / "props" / f"r_{r[0]}_{r[1]}.npz"
        if f.exists():
            with np.load(f) as d:
                pp = d["pp"].astype(np.uint16)
            number, e, n = pp[:, 3] & 255, pp[:, 0].view(np.int16) * P.XY_UNIT + (r[0] + 0.5) * P.REGION, (r[1] + 0.5) * P.REGION - pp[:, 1].view(np.int16) * P.XY_UNIT
            near = (e > s.e0 - 5) & (e < s.e0 + s.size * CELL + 5) & (n > s.n0 - 5) & (n < s.n0 + s.size * CELL + 5)
            for k in np.unique(number[near]):
                b = boxes[k]
                if b is None:
                    continue
                m = near & (number == k)
                yaw, scale = pp[m, 4] * (np.pi / 32768), (pp[m, 7] & 255) / 128
                x, z = np.array([b[0], b[1], b[1], b[0]]) - np.array([0.05, -0.05, -0.05, 0.05]), np.array([b[2], b[2], b[3], b[3]]) - np.array([0.05, 0.05, -0.05, -0.05])
                c, q = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
                s.boxes(np.stack([e[m][:, None] + (x * c + z * q) * scale[:, None], n[m][:, None] - (-x * q + z * c) * scale[:, None]], -1))
    m = (t["trees"][:, 0] > s.e0) & (t["trees"][:, 0] < s.e0 + s.size * CELL) & (t["trees"][:, 1] > s.n0) & (t["trees"][:, 1] < s.n0 + s.size * CELL)
    for (e, n, r), (i, j) in zip(t["trees"][m], s.px(t["trees"][m, :2])):
        cv2.circle(s.free, (int(i), int(j)), int(r / CELL * 16), 0, -1, shift=4)
    for ring in landmarks().walls(view, surface.height):
        s.line(ring, 0.1, s.free, 0)
    links = crossings(s, t, walk, view)
    s.free[wet > 0] = 0                                            # a crossing before stairs into the Danube (river_stairs.py) ends at their head
    return s, links, walk


def crossings(s, t, walk, view):
    """Opens the carriageway where people cross it: at mapped crossings and at the mouths of small streets.  -> [(line, lights)]"""
    out = []
    c = t["crossing"]
    c = c[(np.abs(c["e"] - s.e0 - s.size * CELL / 2) < s.size * CELL / 2) & (np.abs(c["n"] - s.n0 - s.size * CELL / 2) < s.size * CELL / 2)]
    for x in c:
        a, b = np.array(x["a"], float), np.array(x["b"], float)
        d = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        out.append((np.array([a - d * 1.6, b + d * 1.6]), bool(x["signals"])))
    inside = lambda p: 0 <= p[0] < s.size and 0 <= p[1] < s.size
    pave = lambda q: inside(p := ((np.asarray(q) - (s.e0, s.n0)) / CELL).astype(int)) and walk[p[1], p[0]]
    taken = shapely.STRtree([shapely.linestrings(l) for l, _ in out])
    for k in t["street_tree"].query(view):
        line = t["streets"][k][0]
        for way in (line, line[::-1]):
            g = shapely.linestrings(way)
            for along in np.arange(2.5, min(g.length * 0.5, 22), 1.0):
                p, q = np.array(g.interpolate(along).coords[0]), np.array(g.interpolate(along + 0.5).coords[0])
                d = (q - p) / max(np.hypot(*(q - p)), 1e-6)
                side = np.array([-d[1], d[0]])
                far = [next((r for r in np.arange(1.0, 6.6, 0.4) if pave(p + side * sg * r)), None) for sg in (1, -1)]
                if None not in far:
                    a, b = p + side * (far[0] + 0.9), p - side * (far[1] + 0.9)
                    if not pave(p) and not len(taken.query(shapely.linestrings([a, b]).buffer(3), predicate="intersects")):
                        out.append((np.array([a, b]), False))
                    break
    for line, _ in out:
        p = s.px(line)
        cv2.line(s.free, tuple(int(v) for v in p[0]), tuple(int(v) for v in p[1]), 1, int(2.6 / CELL), shift=4)
    return out


def trace(free, alone=False):
    """Middle lines of the free ground -> list of (points [k, 2] as column and row, room in metres for each point)."""
    room = cv2.distanceTransform(free, cv2.DIST_L2, 5) * CELL
    wide = room >= ROOM
    wide[[0, -1]] = wide[:, [0, -1]] = False                       # the search below goes by the running number of a pixel: at the rim the last of a row would touch the first of the next
    bone = skeletonize(wide)
    count = nd.convolve(bone.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - 1
    node = bone & (count != 2)
    label, n = nd.label(node, np.ones((3, 3)))
    middle = np.array(nd.center_of_mass(node, label, np.arange(1, n + 1))).reshape(-1, 2)          # row, column
    js, is_ = np.nonzero(bone)
    w = bone.shape[1]
    todo = set((js * w + is_).tolist())
    lab = label.reshape(-1)
    near = (-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1)
    lines, seen = [], set()
    nodes = np.flatnonzero(lab)
    for s in nodes.tolist():
        for d in near:
            q = s + d
            if q not in todo or lab[q] or q in seen:
                continue
            path, last = [q], s
            seen.add(q)
            end = None
            while end is None:
                here = path[-1]
                nxt = None
                for e in near:
                    r = here + e
                    if r == last or r not in todo:
                        continue
                    if lab[r]:
                        if len(path) > 1 or lab[r] != lab[s]:
                            end = r
                            break
                    elif r not in seen and nxt is None:
                        nxt = r
                if end is None:
                    if nxt is None:
                        end = here
                        break
                    last = here
                    path.append(nxt)
                    seen.add(nxt)
            a, b = middle[lab[s] - 1], middle[lab[end] - 1] if lab[end] else np.array(divmod(end, w), float)
            pts = np.vstack([a, np.column_stack(np.divmod(np.array(path), w)), b])[:, ::-1]
            lines.append((pts, lab[s], lab[end]))
    # touching nodes without pixels between them are the same place already
    out = []
    ends = np.bincount([k for _, a, b in lines for k in (a, b)], minlength=n + 1)
    for pts, a, b in lines:
        r = room[np.clip(np.round(pts[:, 1]).astype(int), 0, room.shape[0] - 1), np.clip(np.round(pts[:, 0]).astype(int), 0, room.shape[1] - 1)]
        length = np.hypot(*np.diff(pts, axis=0).T).sum() * CELL
        loose = (a == 0 or ends[a] == 1) or (b == 0 or ends[b] == 1)
        if loose and length < max(SPUR, 1.6 * r.max()) and not (alone and length > 2 and all(k == 0 or ends[k] == 1 for k in (a, b))):
            continue
        out.append((pts, r))
    return out, room


def thin(p, r, tol=0.3):
    """Points that are enough for the line and for its room."""
    q = np.column_stack([p * CELL, r * 0.35])
    keep, todo = {0, len(q) - 1}, [(0, len(q) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]
        i = np.arange(a + 1, b)
        t = np.clip((q[i] - q[a]) @ d / max(d @ d, 1e-9), 0, 1)
        off = np.linalg.norm(q[i] - q[a] - t[:, None] * d, axis=1)
        k = int(i[np.argmax(off)])
        if off.max() > tol or np.hypot(*d[:2]) > 14:
            k = k if off.max() > tol else (a + b) // 2
            keep.add(k)
            todo += [(a, k), (k, b)]
    return np.array(sorted(keep))


def soft(p, times=20):
    """The staircase of the pixels made smooth; both ends stay."""
    p = p.astype(float).copy()
    for _ in range(times):
        p[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[:-2] + p[2:])
    return p


def crowd(e, n, kind, room):
    """People for each 100 m at the busiest hour, and the course of the day, at points of the net."""
    t = things()
    if not len(e):
        return np.zeros(0), np.zeros(0, int)
    q = np.column_stack([e, n])
    tree, dark = pull_tree()
    near = lambda tr, pts: np.array([(pts[i, 2] * np.exp(-((pts[i, :2] - p) ** 2).sum(1) / (2 * 17.0 ** 2))).sum() if i else 0.0 for p, i in zip(q, tr.query_ball_point(q, 45.0))])
    a, b = near(tree, t["pull"]), near(dark, t["night"])
    pts = shapely.points(e, n)
    big, foot = np.zeros(len(e), bool), np.zeros(len(e), bool)
    big[t["main"][0].query(pts, predicate="dwithin", distance=17)[0]] = True
    foot[t["main"][1].query(pts, predicate="dwithin", distance=9)[0]] = True
    middle = np.hypot(e - 1100, n - 0)
    town, main = np.interp(middle, (900, 2600, 5000, 9000), (1.35, 1.0, 0.6, 0.4)), np.interp(middle, *MAIN)
    d = (BASE + 1.5 * a ** 1.15) * town * np.where(foot, np.where(big, ALLEY_MAIN, ALLEY), np.where(big, main, SIDE)) + np.where(big, np.where(foot, 1.0, main / MAIN[1][0]), 0)
    far, k = t["hubs"][0].query(q)
    d += t["hubs"][1][k] * np.exp(-(far / HUB_REACH) ** 2) * np.where(room > 1.2, 1.0, 0.5)
    i, k = t["parks"].query(pts, predicate="intersects")
    np.maximum.at(liked := np.zeros(len(e)), i, t["liked"][k])
    d += liked
    late = np.zeros(len(e), bool)
    for lines, r, more, evening in t["busy"]:
        far = shapely.distance(lines, pts)
        d += more * np.exp(-(far / r) ** 2) * np.where(room > 1.2, 1.0, 0.5)
        late |= evening & (far < r)
    park = (kind == 2) | (kind == 1) & (a < 0.4) & ~big & ~foot
    d = np.where(park, np.maximum(d, 1.2) + 0.6 * np.minimum(room, 5), d)
    course = np.where(late | (b > 0.45 * a) & (a > 3.0), 4, np.where(park & (a < 1.5), 3, np.where(foot | (a > 4.0), 1, np.where(big, 2, 0))))
    return d, course


@lru_cache(maxsize=1)
def pull_tree():
    from scipy.spatial import cKDTree
    t = things()
    return cKDTree(t["pull"][:, :2]), cKDTree(t["night"][:, :2])


def waiting(s, room, rx, rn, surface):
    """Places around the stops and at the ways into the underground."""
    t, rows = things(), []
    size = lambda e, n: np.column_stack([(np.asarray(e) - s.e0) / CELL, (np.asarray(n) - s.n0) / CELL]).astype(int)
    for which, kind, count, near in ((t["stop"], 0, 9, 5.5), (t["metro"], 1, 4, 5.0)):
        m = which[(which["e"] >= rx * P.REGION) & (which["e"] < (rx + 1) * P.REGION) & (which["n"] >= rn * P.REGION) & (which["n"] < (rn + 1) * P.REGION)]
        for x in m:
            if kind == 0 and x["deck"]:
                continue
            rng = np.random.default_rng(int(abs(x["e"]) * 10) * 7919 + int(abs(x["n"]) * 10))
            a, r = rng.uniform(0, 2 * np.pi, 60), near * np.sqrt(rng.uniform(0.03, 1, 60))
            e, n = x["e"] + np.cos(a) * r * (1.3 if kind == 0 else 1), x["n"] + np.sin(a) * r
            i = size(e, n)
            ok = (i >= 0).all(1) & (i < s.size).all(1)
            ok[ok] = room[i[ok, 1], i[ok, 0]] > 0.35
            chosen = []
            for k in np.flatnonzero(ok):
                if all((e[k] - e[q]) ** 2 + (n[k] - n[q]) ** 2 > 0.75 ** 2 for q in chosen):
                    chosen.append(k)
                if len(chosen) == count:
                    break
            face = x["dir"] if np.isfinite(x["dir"]) else 0.0
            rows += [(e[k], n[k], (face + rng.normal(0, 30)) % 360, min(255, 40 * {0: 1, 1: 1.4}[kind] * (1 if kind else 1.5)), kind) for k in chosen]
    rows += on_lawns(rx, rn)
    if not rows:
        return np.zeros((0, 5), np.uint16)
    r = np.array(rows, float)
    h = surface.height(r[:, 0], r[:, 1])
    return np.column_stack([P.to_i16(P.qx(r[:, 0], rx), "walks").view(np.uint16), P.to_i16(P.qz(r[:, 1], rn), "walks").view(np.uint16), P.to_u16(P.qy(h), "walks"), (r[:, 2] / 360 * 65536).astype(int) & 65535, r[:, 3].astype(int) | r[:, 4].astype(int) << 8]).astype(np.uint16)


def on_lawns(rx, rn):
    """Places on the lawns of the parks where people sit in summer: (e, n, direction, weight, 2)"""
    parks, liked = lawns()
    grass = [q for q in ground(rx, rn).get("poly", {}).get("grass", []) if q.area > 150]
    out, rng, tree = [], np.random.default_rng(abs(rx) * 1000 + abs(rn) + 7), shapely.STRtree(parks)
    for q in grass:
        for k in tree.query(q, predicate="intersects"):
            if liked[k] < 3:
                continue
            c = shapely.intersection(q.buffer(-1.5), parks[k])
            if c.area < 60:
                continue
            x0, y0, x1, y1 = c.bounds
            a = np.stack(np.meshgrid(np.arange(x0, x1, LAWN), np.arange(y0, y1, LAWN)), -1).reshape(-1, 2)
            a = a + rng.uniform(0, LAWN * 0.7, a.shape)
            a = a[shapely.contains_xy(c, a[:, 0], a[:, 1])]
            out += [(e, n, rng.uniform(0, 360), min(255, 25 * liked[k]), 2) for e, n in a]
    return out


def birds(s, room, rx, rn, surface):
    """Pigeons on squares, crows on meadows, gulls over the river."""
    g, rows, rng = ground(rx, rn), [], np.random.default_rng(abs(rx) * 1000 + abs(rn))

    def spread(e, n, kind, rank):
        chosen = []
        for k in np.argsort(-rank, kind="stable"):
            if all(np.hypot(e[k] - a, n[k] - b) > APART[kind] for a, b in chosen):
                chosen.append((e[k], n[k]))
        rows.extend((a, b, BIRDS.index(kind)) for a, b in chosen)

    own = np.zeros_like(room, bool)
    m = int(round(MARGIN / CELL))
    own[m:-m, m:-m] = True
    j, i = np.nonzero((s.kind == KINDS["plaza"]) & (room > 3.0) & own)
    pick = rng.permutation(len(i))[:4000]
    spread(*s.at(i[pick], j[pick]), "pigeon", np.minimum(room[j[pick], i[pick]], 8.0))
    for kind, names, least, edge in (("crow", ("grass", "forest"), 2500, 4), ("gull", ("water",), 30000, 25)):
        for q in [q for c in names for q in g.get("poly", {}).get(c, []) if q.area > least]:
            q = q.buffer(-edge)
            if q.is_empty:
                continue
            a = rng.uniform(q.bounds[:2], q.bounds[2:], (int(min(3000, 40 * (q.bounds[2] - q.bounds[0]) * (q.bounds[3] - q.bounds[1]) / APART[kind] ** 2)) + 20, 2))
            a = a[shapely.contains_xy(q, a[:, 0], a[:, 1])]
            spread(a[:, 0], a[:, 1], kind, rng.random(len(a)))
    if not rows:
        return np.zeros((0, 4), np.uint16)
    r = np.array(rows)
    return np.column_stack([P.to_i16(P.qx(r[:, 0], rx), "walks").view(np.uint16), P.to_i16(P.qz(r[:, 1], rn), "walks").view(np.uint16), P.to_u16(P.qy(surface.height(r[:, 0], r[:, 1])), "walks"), r[:, 2].astype(int)]).astype(np.uint16)


def clip(line, rx, rn):
    """Pieces of a line inside the region (cut exactly at its border) -> list of point arrays with all their columns."""
    e0, n0, e1, n1 = rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION
    out, cur = [], []
    for a, b in zip(line[:-1], line[1:]):
        t0, t1 = 0.0, 1.0
        for k, lo, hi in ((0, e0, e1), (1, n0, n1)):
            d = b[k] - a[k]
            if abs(d) < 1e-9:
                if not lo <= a[k] <= hi:
                    t0, t1 = 1.0, 0.0
                continue
            u, v = sorted(((lo - a[k]) / d, (hi - a[k]) / d))
            t0, t1 = max(t0, u), min(t1, v)
        if t0 >= t1:
            if len(cur) > 1:
                out.append(np.array(cur))
            cur = []
            continue
        if not cur or t0 > 0:
            if len(cur) > 1:
                out.append(np.array(cur))
            cur = [a + (b - a) * t0]
        cur.append(a + (b - a) * t1)
        if t1 < 1:
            out.append(np.array(cur))
            cur = []
    if len(cur) > 1:
        out.append(np.array(cur))
    return out


def follow(q, height):
    """More points where the ground between two points is higher or lower than the straight line; heights in the last column."""
    a = q[:-1], q[1:]
    n = np.maximum(1, np.ceil(np.hypot(*(a[1] - a[0])[:, :2].T) / 1.6)).astype(int)
    t = np.concatenate([np.arange(k) / k for k in n] + [[0.0]])
    leg = np.concatenate([np.repeat(np.arange(len(n)), n), [len(n) - 1]])
    t[-1] = 1.0
    fine = q[leg] + (q[leg + 1] - q[leg]) * t[:, None]
    h = height(fine[:, 0], fine[:, 1])
    keep = np.zeros(len(fine), bool)
    keep[np.concatenate([[0], np.cumsum(n)])] = True
    at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(fine[:, :2], axis=0).T))])
    while True:
        k = np.flatnonzero(keep)
        off = np.abs(h - np.interp(at, at[k], h[k]))
        if off.max() <= KERB:
            return np.column_stack([fine[k], h[k]])
        piece = np.searchsorted(k, np.arange(len(h)), side="right") - 1
        for p in np.unique(piece[off > KERB]):
            i = np.flatnonzero(piece == p)
            keep[i[np.argmax(off[i])]] = True


def walkable(q, stairs):
    """Pieces of a line without the places that are too steep."""
    slope = np.abs(np.diff(q[:, 3])) / np.maximum(np.hypot(*np.diff(q[:, :2], axis=0).T), 0.05)
    steep = (slope > np.where(stairs[:-1] | stairs[1:], STEEP_STAIRS, STEEP)) & (np.abs(np.diff(q[:, 3])) > 0.35)
    cut = np.flatnonzero(steep)
    return [q[a:b] for a, b in zip(np.concatenate([[0], cut + 1]), np.concatenate([cut + 1, [len(q)]])) if b - a > 1]


def coarse(v):
    return P.to_i16(np.clip(np.round(np.asarray(v) / FINE) * FINE, -25600, 25600), "walks").view(np.uint16)


def crosses(q, road, s):
    """0: no carriageway, 1: most of the line lies on one, 2: with lights."""
    at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    t = np.linspace(0, at[-1], 9)
    on = road[np.clip(((np.interp(t, at, q[:, 1]) - s.n0) / CELL).astype(int), 0, s.size - 1), np.clip(((np.interp(t, at, q[:, 0]) - s.e0) / CELL).astype(int), 0, s.size - 1)]
    return int(on.max()) if (on > 0).mean() > 0.5 else 0


def bridges(rx, rn, surface):
    """Footways of all bridges over this region: (line with e, n, room; the bridge).  The region files name a bridge only where its
    middle lies, so the list of the whole city is asked.  Bridges on the same layer never touch: one sheet for each layer."""
    e0, n0 = rx * P.REGION, rn * P.REGION
    layers = {}
    for k in surface.deck_tree.query(shapely.box(e0, n0, e0 + P.REGION, n0 + P.REGION), predicate="intersects"):
        d = surface.decks[k]
        shapes = [q for c in ("sidewalk", "path", "plaza", "concrete", "stairs") for q in d["poly"].get(c, [])]
        if shapes:
            layers.setdefault(d["layer"], []).append((d, shapes))
    out = []
    for own in layers.values():
        s = Sheet(rx, rn)
        for _, shapes in own:
            for q in shapes:
                s.fill(q, s.free, 1)
        for p, r in trace(s.free, alone=True)[0]:                   # also short footbridges
            line = np.column_stack([*s.at(*soft(p).T), r])
            middle = shapely.Point(line[len(line) // 2, :2])
            d = min((d for d, _ in own), key=lambda d: d["outline"].distance(middle))
            out.append((beside_girders(line, d), d))
    return out


def beside_girders(line, d):
    """Where the model of a bridge has a footway line of its own (the first line is that of the road), the walkers keep to it."""
    if d["name"] not in GIRDERS:
        return line
    line, at = line.copy(), shapely.points(line[:, :2])
    for l in d["lines"][1:]:
        l = shapely.linestrings(l[:, :2])
        k = shapely.distance(l, at) < 1.6
        line[k, :2] = shapely.get_coordinates(shapely.line_interpolate_point(l, shapely.line_locate_point(l, at[k])))
        line[k, 2] = np.minimum(line[k, 2], GIRDERS[d["name"]])
    return line


def linked(pieces, rx, rn):
    """The ends of bridges joined to the nearest line of the ground or of another bridge.  pieces: [(e, n, room, height), bridge number or -1]"""
    at_rim = lambda p: min(abs(p[0] / P.REGION - rx), abs(p[0] / P.REGION - rx - 1), abs(p[1] / P.REGION - rn), abs(p[1] / P.REGION - rn - 1)) * P.REGION < 0.05
    key = lambda p: (round(p[0], 2), round(p[1], 2))
    ends = Counter(key(p) for q, _ in pieces for p in (q[0], q[-1]))
    todo = [(p, d) for q, d in pieces if d >= 0 for p in (q[0], q[-1]) if ends[key(p)] == 1 and not at_rim(p)]
    pieces = list(pieces)
    for p, d in todo:
        best, where = LINK, None
        for k, (q, other) in enumerate(pieces):
            if other == d:
                continue
            far = np.hypot(q[:, 0] - p[0], q[:, 1] - p[1])
            far[np.abs(q[:, 3] - p[3]) > LINK_STEP] = np.inf
            i = int(far.argmin())
            if far[i] < best:
                best, where = far[i], (k, i)
        if where is None:
            continue
        k, i = where
        q, other = pieces[k]
        if 0 < i < len(q) - 1:                                     # the middle of a line: a node there
            pieces[k:k + 1] = [(q[:i + 1], other), (q[i:], other)]
        if best > 0.05:
            pieces.append((np.array([p, q[i]]), -1))
    return pieces


def region(rx, rn):
    sky_file = P.PACK / "sky" / f"r_{rx}_{rn}.npz"
    with np.load(sky_file) as d:
        sky = d["sky"]
    surface = Surface(rx, rn)
    s, links, walk = sheet(rx, rn, surface)
    lines, room = trace(s.free)
    road = np.zeros_like(s.free)                                   # which pixels lie on a crossing: 1, with lights: 2
    for line, lights in links:
        p = s.px(line)
        cv2.line(road, tuple(int(v) for v in p[0]), tuple(int(v) for v in p[1]), 2 if lights else 1, int(2.2 / CELL), shift=4)
    road[walk > 0] = 0
    pieces = []
    for pts, r in lines:
        pts = soft(pts)
        k = thin(pts, r)
        e, n = s.at(pts[k, 0], pts[k, 1])
        for q in clip(np.column_stack([e, n, r[k]]), rx, rn):
            pieces.append((q, -1))
    own = []
    for l, d in bridges(rx, rn, surface):
        k = thin(l[:, :2] / CELL, l[:, 2])
        for q in clip(l[k], rx, rn):
            pieces.append((q, len(own)))
        own.append(d)
    pixel = lambda e, n: (np.clip(((n - s.n0) / CELL).astype(int), 0, s.size - 1), np.clip(((e - s.e0) / CELL).astype(int), 0, s.size - 1))

    long = lambda q: np.hypot(*np.diff(q[:, :2], axis=0).T).sum() > 0.3
    pieces = [(follow(q, surface.height if d < 0 else lambda e, n, lines=own[d]["lines"]: decks.height(lines, e, n) + ON_DECK), d) for q, d in pieces if long(q)]
    pieces = [(p, d) for q, d in pieces for p in walkable(q, np.full(len(q), d >= 0) | (s.kind[pixel(*q[:, :2].T)] == KINDS["stairs"])) if long(p)]              # the bridges with stairs are not marked
    pieces = linked(pieces, rx, rn)
    on_bridge = np.array([BRIDGES.get(own[d]["name"], 0) / 2 if d >= 0 else 0 for _, d in pieces])
    pieces = [(q, d >= 0) for q, d in pieces]
    if not pieces:
        return np.zeros((0, 5), np.uint16), np.zeros((0, 6), np.uint16), waiting(s, room, rx, rn, surface), birds(s, room, rx, rn, surface)
    count = np.array([len(q) for q, _ in pieces])
    a = np.concatenate([q for q, _ in pieces])
    deck = np.repeat([d for _, d in pieces], count)
    e, n, r, h = a.T
    j, i = pixel(e, n)
    kind = np.where(deck, DECK, np.where(road[j, i] > 0, CROSSING, s.kind[j, i]))
    v = sky[np.clip((((rn + 1) * P.REGION - n) / 4).astype(int), 0, 255), np.clip(((e - rx * P.REGION) / 4).astype(int), 0, 255)]
    first = np.cumsum(count) - count
    middle = first + count // 2
    people, course = crowd(e[middle], n[middle], kind[middle], r[middle])
    people = np.maximum(people, on_bridge)
    over = np.array([crosses(q, road, s) if not d else 0 for q, d in pieces])
    wp = np.column_stack([coarse(P.qx(e, rx)), coarse(P.qz(n, rn)), P.to_u16(P.qy(h), "walks"), np.clip(r * 10, 0, 255).astype(int) | v.astype(int) << 8, kind]).astype(np.uint16)
    ends = np.concatenate([wp[first, :2], wp[first + count - 1, :2]]).astype(np.uint32)
    node = np.unique(ends[:, 0] << 16 | ends[:, 1], return_inverse=True)[1].reshape(2, -1)
    we = np.column_stack([first, count, np.clip(np.round(people * 2), 0, 255).astype(int) | course << 8, over, *node]).astype(np.uint16)
    if first[-1] > 65535:
        raise ValueError(f"region {rx},{rn}: too many points")
    return wp, we, waiting(s, room, rx, rn, surface), birds(s, room, rx, rn, surface)


def main():
    todo = P.regions()
    for a in sys.argv[1:]:
        k, n = map(int, a.split("/"))
        todo = todo[k::n]
    out, metres = P.part_dir("walks"), 0
    for rx, rn in todo:
        wp, we, ws, wb = region(rx, rn)
        np.savez(out / f"r_{rx}_{rn}.npz", wp=wp, we=we, ws=ws, wb=wb)
        x = wp[:, :2].view(np.int16) * P.XY_UNIT if len(wp) else np.zeros((0, 2))
        km = sum(np.hypot(*np.diff(x[f:f + c], axis=0).T).sum() for f, c, *_ in we.astype(int)) / 1000
        metres += km
        print(f"walks {rx},{rn}: {len(we)} lines, {len(wp)} points, {km:.1f} km, {len(ws)} places to wait, {len(wb)} for birds", flush=True)
    print(f"walks: {metres:.0f} km in {len(todo)} regions")


if __name__ == "__main__":
    main()
