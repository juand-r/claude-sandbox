"""Stage 2, lettering: signs of shops, street name plates, house numbers and names of stops for the near files (web/src/world/names.js).

    python pack_names.py words            web/data/names/words.bin (all words of the city and the colours of the signs) and the letters (names_glyphs.py)
    python pack_names.py [k/n]            BUILD/pack/names/r_<rx>_<rn>.npz for all regions; needs pack/buildings and pack/sky, so run it again after them

Array "nm", 14 words of 16 bits for each sign: x, z (2 cm from the centre of the region), y (cm above the sea, its middle), direction it looks to (65536 = 360 degrees, 0 north, 90 east),
rest of x | rest of z << 8 (1/256 of 2 cm), width, height (cm), form | typeface << 4 | flags << 8, word, second word, third word (numbers in words.bin, 0 = none),
colour | seed << 8, distance of its face from the wall | depth << 8 (cm), share of the sky.
x and z lie on the wall (signs at right angles and on posts: in the middle of the board).
Array "nc": one number, the checksum of the words and colours that the signs were made with.
"""
import collections
import functools
import json
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

import buildings_shape
import common
import container
import facade_table as T
import names_glyphs as G
import names_rules as R
import packlib as P
from modules.ground import SIGNS
from surface import Surface

HERE = Path(__file__).resolve().parent
WORDS = common.DATA / "names" / "words.bin"
COLUMNS = 14
AXES = 255                                                          # window axes of a wall in the answer of names_walls.mjs
STREET_WALL, YARD, FIRE = 0, 1, 2                                  # kinds of walls, as in web/src/world/facade/layout.js
UNDER_FLOOR = 0.16                                                  # signs end this far below the first floor
SKIP_COST = 25.0                                                    # metres that a shop may be moved along its wall before it rather does without a shop window
CLOSED, CLOSED_COST = "shop_shutter", 20.0                           # piece of a shop that is closed for good; metres that a shop of the map is rather moved than put behind such a shutter
LIFT_UNIT, LIFT_ZERO = 0.1, 128                                     # how far doors and shops are moved on a slope: as LIFT in web/src/world/facade/layout.js
AXES_OF = 3.0                                                       # width of a shop front for each window axis
AWNING = {"low": 2.6, "height": 0.9, "out": 1.2, "valance": 0.22, "share": 0.45}      # of the houses: as AWNING in web/src/world/facade/profiles.js
HALL = ("box_entrance", (-1.5, 1.5, 3.7, 4.9, 0.215))               # entrance of supermarkets and halls: its board above the canopy (x, z, how far it stands out), as in modules/houses.py
OWN_VALANCE = 0.24                                                  # hanging strip of the awnings made here: as in names.js
POSTS_APART = 1.5                                                   # metres between two posts with street name plates
NAME_AGAIN = 5.0                                                   # metres in which the same street name does not hang twice
SURROUND, GATE_SURROUND = (0.24, 0.085), (0.52, 0.17)               # width and depth of the mouldings round windows and shop fronts, and of pilasters and rough stones beside gates, arches and wooden shop fronts
FLAG_POST = (2.52, 2.17, 0.44)                                      # plates of the prop sign_street_name: heights, middle of the plate from the post
JOINT = 0.02                                                        # half the gap between the boards of two shops side by side
BLADE_APART = 0.8                                                   # metres along the wall between two signs at right angles at the same height
HEADROOM, UP_THE_HILL = 1.95, 4.6                                   # a shop front whose board hangs lower or higher than this above the ground stands in or over a slope: nobody uses it
BLADE_LOW = 2.75                                                    # lower edge of a sign at right angles above the ground
WORD_AGAIN = 70.0                                                   # metres in which two shops without a name do not carry the same word
INSIDE = 3.0                                                        # metres from a plate into its house
RANGE_REACH, RANGE_GAP = 180.0, 55.0                                # metres along a block in which house numbers are looked for; largest gap between two of them


@functools.lru_cache(1)
def objects():
    return P.load("objects.pkl")


def code(array, field="kind"):
    c = objects()["meta"]["codes"][array][field]
    return [c[i] for i in range(len(c))]


def dice(*what):
    return np.random.default_rng(zlib.crc32(repr(what).encode()))


def pick(rng, choices):
    """choices: ((value, weight), ...) or (value, ...)"""
    pairs = [c if isinstance(c, tuple) else (c, 1) for c in choices]
    w = np.array([p[1] for p in pairs], float)
    return pairs[int(np.searchsorted(np.cumsum(w) / w.sum(), rng.random()))][0]


# ---------------------------------------------------------------- words

def clean_number(s):
    s = G.plain(s).replace(" ", "")
    return s if len(s) <= 9 else s.replace(",", "-").split("-")[0][:9]


@functools.lru_cache(1)
def ranges():
    """For each street name plate the numbers of its block as they are written on it: "2>16" (the numbers rise or fall to the right), "16<2", "7" or ""."""
    a, p = objects()["address"], objects()["nameplate"]
    by, out = collections.defaultdict(list), []
    for i, s in enumerate(a["street"]):
        by[s].append(i)
    xy = np.column_stack([a["e"], a["n"]]).astype(float)
    look = np.column_stack([np.sin(np.radians(a["dir"])), np.cos(np.radians(a["dir"]))])
    trees = {s: (np.array(i), cKDTree(xy[i])) for s, i in by.items()}
    side = block_side()
    for k in range(len(p)):
        near = trees.get(p["name"][k])
        if near is None:
            out.append("")
            continue
        q, d = np.array([p["e"][k], p["n"][k]], float), np.radians(p["dir"][k])
        n = np.array([np.sin(d), np.cos(d)])
        along = np.array([-n[1], n[0]]) * side[k]                  # away from the corner; the first factor is to the right of somebody who reads the plate
        i = near[0][near[1].query_ball_point(q, RANGE_REACH)]
        rel = xy[i] - q
        s, off = rel @ along, np.abs(rel @ n)
        ok = (s > -4) & (off < 14) & ((a["wall"][i] == 0) | (look[i] @ n > 0.6))
        i, s = i[ok], s[ok]
        o = np.argsort(s, kind="stable")
        i, s = i[o], s[o]
        if len(i):
            gaps = np.flatnonzero(np.diff(np.concatenate([[0.0], s])) > RANGE_GAP)
            i = i[:gaps[0]] if len(gaps) else i
        numbers = [x for x in (clean_number(a["number"][j]) for j in i) if x and len(x) <= 6]
        if not numbers:
            out.append("")
        elif numbers[0] == numbers[-1]:
            out.append(numbers[0])
        else:
            out.append(f"{numbers[0]}>{numbers[-1]}" if side[k] > 0 else f"{numbers[-1]}<{numbers[0]}")
    return out


@functools.lru_cache(1)
def block_side():
    """+1 where the houses that a plate speaks of stand to the right of it (for its reader), else -1."""
    p, walls = objects()["nameplate"], P.load("walls.pkl")
    out = np.ones(len(p), int)
    for k in range(len(p)):
        w = wall_at(walls, p["building"][k], p["e"][k], p["n"][k], p["dir"][k])
        if w is not None:
            out[k] = 1 if w[1] < w[2] / 2 else -1
    return out


@functools.lru_cache(1)
def shop_names():
    """(name to write or "", word of the kind) of each shop"""
    s, kinds, out, lost = objects()["shop"], code("shop"), [], []
    for name, kind in zip(s["name"], s["kind"]):
        t = G.plain(name)
        if name and not t:
            lost.append(name)
        out.append((t, R.KINDS[kinds[kind]][0]))
    if lost:
        print(f"{len(lost)} names in other writing systems, their signs carry the word of the shop: {lost[:12]}")
    return out


def district_line(d, quarter="", colour="enamel_white"):
    """First line of a street name plate, as in the photographs: Buda and Zugló write the quarter, the Castle and Zugló in short, Józsefváros both names on its new plates; the others the name of the district."""
    if d in R.WITH_QUARTER and quarter:
        return f"{R.ROMAN[d]}. ker. {quarter}" if d == 14 or colour == "castle" else f"{R.ROMAN[d]}. kerület, {quarter}"
    line = f"{R.ROMAN[d]}. kerület" + (f", {R.DISTRICT[d]}" if d in R.DISTRICT else "")
    return f"{line}, {quarter}" if d == 8 and quarter and colour == "enamel_white" else line


@functools.lru_cache(1)
def plate_quarters():
    """Name of the quarter (városrész of the map, admin_level 10) in which each street name plate hangs."""
    p = objects()["nameplate"]
    e, n, d = np.asarray(p["e"], float), np.asarray(p["n"], float), np.radians(np.asarray(p["dir"], float))
    wall = code("nameplate", "mount").index("wall") == np.asarray(p["mount"])
    e, n = e - np.sin(d) * INSIDE * wall, n - np.cos(d) * INSIDE * wall                  # into the house: streets are often the border
    out = np.full(len(p), "", object)
    for q in buildings_shape.quarters():
        if q["tags"].get("admin_level") == "10":
            out[shapely.contains_xy(q["geom"], e, n)] = R.QUARTER.get(q["name"], q["name"])
    return out


@functools.lru_cache(1)
def words():
    """word -> number.  Made from the whole city, so it is the same for every region."""
    o, w = objects(), {""}
    for t, kind in shop_names():
        w |= {t, kind}
    w |= {G.plain(x) for x in o["nameplate"]["name"]} | {clean_number(x) for x in o["address"]["number"]} | {G.plain(x) for x in o["address"]["street"]} | set(ranges())
    w |= {district_line(d, q, c) for d, q in {(int(d), q) for d, q in zip(o["nameplate"]["district"], plate_quarters())} for c in ("enamel_white", "enamel_ivory", "castle", "iron_frame")}
    w |= {G.plain(x) for x in o["stop"]["name"]} | {R.KINDS[k][5] or "" for k in R.KINDS} | {"T"} | {x for (x, _), _ in R.UNMAPPED + R.VISITORS}
    out = {x: i for i, x in enumerate(sorted(w))}
    if out[""] != 0 or len(out) > 65535:
        raise ValueError(f"{len(out)} words do not fit into 16 bits")
    return out


def pairs():
    """Pairs of letters that stand side by side somewhere, also in capitals (names_glyphs.py)."""
    out = set()
    for w in words():
        for t in (w, w.upper()):
            out |= {(a, b) for a, b in zip(t, t[1:]) if a != " " and b != " " and G.known(a) and G.known(b)}
    return sorted(out)


# ---------------------------------------------------------------- walls

def wall_at(walls, building, e, n, direction):
    """The wall of a building on which a point lies: (wall, metres from its start, its length), None if there is none.  Walls run from left to right for somebody who looks at them."""
    w = walls.get(building)
    if not w or not building:
        return None
    a = np.array([x[:5] for x in w], float)
    d = a[:, 2:4] - a[:, :2]
    ln = np.maximum(np.hypot(*d.T), 1e-6)
    t = d / ln[:, None]
    u = np.clip(((np.array([e, n]) - a[:, :2]) * t).sum(1), 0, ln)
    off = np.hypot(*(a[:, :2] + t * u[:, None] - (e, n)).T)
    r = np.radians(direction)
    turned = (t[:, 1] * np.sin(r) - t[:, 0] * np.cos(r)) < 0.8     # looks another way
    k = int(np.argmin(off + turned * 5 + (a[:, 4] > 1.0) * 3))
    return (k, float(u[k]), float(ln[k])) if off[k] < 0.6 and not turned[k] else None


def field(row, name):
    at, t = T.FIELDS[name]
    return (int(row[at]) | int(row[at + 1]) << 8 if t == "u16" else int(row[at])) / T.SCALE.get(name, 1)


@functools.lru_cache(1)
def pieces():
    """number of a piece -> (name, width and height of its cell, half width and top of its openings on the ground floor)"""
    import pack_pieces
    info = {p["name"]: p for p in json.loads((common.DATA / "pieces/pieces.json").read_text())["pieces"]}
    out = {0: ("plain", 3.0, 3.0, 0.0, 0.0)}
    for name, number in pack_pieces.layers().items():
        p = info[name]
        half = max([abs(o[0]) + o[2] / 2 for o in p["openings"]] or [0.0])
        out[number] = (name, *p["cell"], half, max([o[1] + o[3] for o in p["openings"]] or [0.0]))
    return out


class House:
    def __init__(self, row):
        self.ground, self.eave, self.levels, self.h, self.seed, self.awning, self.cornice = (field(row, n) for n in ("ground", "eave", "levels", "groundH", "seed", "awning", "cornice"))
        self.top = self.h if self.levels > 1 else max(self.eave - self.cornice, 0.0)          # signs have to stay below it


class Region:
    """Walls, houses and ground floors of one region, as pack_buildings.py has packed them."""

    def __init__(self, r):
        self.r = r
        with np.load(P.PACK / "buildings" / f"r_{r[0]}_{r[1]}.npz") as d:
            self.wl, self.bt = d["wl"], d["bt"]
        with np.load(P.PACK / "sky" / f"r_{r[0]}_{r[1]}.npz") as d:
            self.sky = d["sky"]
        self.src = self.wl.view(np.uint16)
        self.at = {}
        for i in np.argsort(-self.src[:, 4].astype(int), kind="stable"):                     # of walls above each other the lowest one stays
            self.at[tuple(self.wl[i, :4])] = i
        head = np.array([len(self.wl), len(self.bt)], np.uint32).tobytes()
        fields = P.PACK / "names" / "fields.json"
        out = subprocess.run(["node", str(HERE / "names_walls.mjs"), str(fields)], input=head + self.wl.tobytes() + self.bt.tobytes(), capture_output=True, check=False)
        if out.returncode:
            raise RuntimeError(out.stderr.decode())
        self.cells = np.frombuffer(out.stdout, np.uint8).reshape(len(self.wl), 2 + 2 * AXES)
        self.houses, self.levels = {}, {}

    def wall(self, w):
        """Row of a wall of walls.pkl, None if it was not packed."""
        k = (P.qx(w[0], self.r[0]), P.qz(w[1], self.r[1]), P.qx(w[2], self.r[0]), P.qz(w[3], self.r[1]))
        return self.at.get(tuple(int(v) for v in k))

    def house(self, i):
        k = int(self.src[i, 6])
        if k not in self.houses:
            self.houses[k] = House(self.bt[k])
        return self.houses[k]

    def level(self, walls, surface):
        """Reads the altitude of the pavement along these walls, once for all of them."""
        at = [np.linspace(0, w.length, max(2, int(np.ceil(w.length / 3)) + 1)) for w in walls]
        y = grounds([w.point(u, 1.0) for w, us in zip(walls, at) for u in us], surface)
        for w, us, ys in zip(walls, at, np.split(y, np.cumsum([len(a) for a in at])[:-1])):
            self.levels[w.i] = (us, ys)

    def sky_at(self, e, n):
        i = int(np.clip((e - self.r[0] * P.REGION) / 4, 0, 255))
        j = int(np.clip(((self.r[1] + 1) * P.REGION - n) / 4, 0, 255))
        return int(self.sky[j, i])


class Wall:
    """One wall with its ground floor: u = metres from its start, z = metres above floor 0 of the house."""

    def __init__(self, region, i, building=None):
        w, self.region, self.i = region.wl[i], region, i
        cx, cn = (region.r[0] + 0.5) * P.REGION, (region.r[1] + 0.5) * P.REGION
        self.a = np.array([cx + w[0] * P.XY_UNIT, cn - w[1] * P.XY_UNIT])
        b = np.array([cx + w[2] * P.XY_UNIT, cn - w[3] * P.XY_UNIT])
        self.length = float(np.hypot(*(b - self.a)))
        self.t = (b - self.a) / max(self.length, 1e-6)
        self.normal = np.array([self.t[1], -self.t[0]])
        self.house, self.kind = region.house(i), int(region.src[i, 7]) & 255
        self.bottom, self.top = region.src[i, 4] / 100 - self.house.ground, region.src[i, 5] / 100 - self.house.ground
        self.n, self.pier = int(region.cells[i, 0]), region.cells[i, 1] * 0.02
        self.cells = [pieces()[c] for c in region.cells[i, 2:2 + self.n]]
        self.lift = [(int(v) - LIFT_ZERO) * LIFT_UNIT if v else 0.0 for v in region.cells[i, 2 + AXES:2 + AXES + self.n]]              # metres that the piece of an axis stands above floor 0
        self.step = (self.length - 2 * self.pier) / self.n if self.n else 0.0
        self.roof = min(self.house.top, self.top - (self.house.cornice if self.house.levels == 1 else 0)) - UNDER_FLOOR

    def ground(self, u):
        """Altitude of the pavement in front of a place of this wall, in metres above floor 0; Region.level() has to have been called for it."""
        return float(np.interp(u, *self.region.levels[self.i])) - self.house.ground

    def middle(self, i):
        return self.pier + (i + 0.5) * self.step

    def axis(self, u):
        return int(np.clip((u - self.pier) / self.step, 0, self.n - 1))

    def scale(self, i):
        """How much the piece of an axis is stretched: sideways, upwards."""
        _, w, h, _, _ = self.cells[i]
        return float(np.clip(self.step / w, 0.85, 1.12)), self.house.h / h

    def openings_top(self, u0, u1):
        """Upper edge of the highest window or door between two places."""
        if not self.n:
            return 0.0
        return max([self.lift[i] + self.cells[i][4] * self.scale(i)[1] for i in range(self.axis(u0), self.axis(u1) + 1)])

    def free(self, u, half):
        """The place nearest to u where a small plate does not hang in front of a window: a pier between two axes or an end of the wall."""
        half = min(half, self.length / 2)
        lo, hi = half + 0.03, self.length - half - 0.03
        if self.length > 1.6:
            lo = max(lo, min(half + 0.34, self.length / 2))         # the downpipe
        if lo >= hi:
            return self.length / 2
        u = float(np.clip(u, lo, hi))
        if not self.n:
            return u
        spans = []
        for i in range(self.n + 1):                                 # walls between the openings and their mouldings
            left = 0.0 if i == 0 else self.middle(i - 1) + self.cells[i - 1][3] * self.scale(i - 1)[0] + self.surround(i - 1)[0]
            right = self.length if i == self.n else self.middle(i) - self.cells[i][3] * self.scale(i)[0] - self.surround(i)[0]
            spans.append((left, right))
        best = min(spans, key=lambda s: (max(0.0, 2 * half + 0.1 - (s[1] - s[0])) * 6 + abs(u - np.clip(u, s[0] + half, max(s[1] - half, s[0] + half)))))
        m = (best[0] + best[1]) / 2
        return float(np.clip(np.clip(u, best[0] + half, best[1] - half) if best[1] - best[0] > 2 * half else m, lo, hi))

    def surround(self, i):
        """Width and depth of the moulding beside the opening of an axis."""
        return GATE_SURROUND if self.cells[i][0].startswith(("gate", "door", "grd_arch", "shop_wood")) else SURROUND

    def stands_out(self, u, half):
        """How far a plate between these places has to stand out of the wall: more in front of the moulding of a window."""
        i = self.axis(u) if self.n else 0
        return self.surround(i)[1] if self.n and self.cells[i][3] and abs(u - self.middle(i)) - half < self.cells[i][3] * self.scale(i)[0] + self.surround(i)[0] - 0.02 else 0.02

    def point(self, u, out=0.0):
        return self.a + self.t * u + self.normal * out


# ---------------------------------------------------------------- signs

class Signs:
    def __init__(self, region):
        self.region, self.rows, self.boxes, self.blades = region, [], collections.defaultdict(list), collections.defaultdict(list)

    def add(self, p, y, looks, w, h, form, face=0, flags=0, text="", sub="", third="", colour="white", seed=0, out=0.02, depth=0.02, sky=None):
        """p: place (e, n); looks: direction (e, n) of the face"""
        r, g = self.region.r, words()
        x, z = ((p[0] - (r[0] + 0.5) * P.REGION) / P.XY_UNIT, ((r[1] + 0.5) * P.REGION - p[1]) / P.XY_UNIT)
        x0, z0 = int(np.floor(x)), int(np.floor(z))
        turn = np.degrees(np.arctan2(looks[0], looks[1])) % 360
        q = np.asarray(p) + np.asarray(looks) * 2.0
        self.rows.append((x0, z0, round(y * 100), int(round(turn / 360 * 65536)) & 65535, int((x - x0) * 256) | int((z - z0) * 256) << 8, round(w * 100), round(h * 100),
                          form | face << 4 | flags << 8, g[text], g[sub], g[third], R.NUMBER_OF[colour] | (seed & 255) << 8, min(255, round(out * 100)) | min(255, max(1, round(depth * 100))) << 8,
                          self.region.sky_at(*q) if sky is None else sky))

    def clear(self, wall, u, z, w, h, low):
        """Height nearest to z where a small plate does not cover another sign of this wall, None if there is none between low and 1.6 m above z."""
        near = [b for b in self.boxes[tuple(wall.a)] if abs(b[0] - u) < (b[2] + w) / 2 + 0.02]
        free = lambda y: all(abs(b[1] - y) >= (b[3] + h) / 2 + 0.019 for b in near)
        places = [z] + [b[1] + s * ((b[3] + h) / 2 + 0.03) for b in near for s in (-1, 1)]
        places = [y for y in places if low <= y <= z + 1.6 and free(y)]
        return min(places, key=lambda y: abs(y - z)) if places else None

    def stand_out(self, wall, u, z, middle, w, h, form, top=None, **k):
        """A sign at right angles to the wall, its middle so many metres from it, below top (metres above floor 0, else the ground floor); it moves up or along the wall when another one hangs there. -> False if there is no room"""
        taken = self.blades[tuple(wall.a)]
        for du, dz in ((0, 0), (0, 0.7), (0.9, 0), (-0.9, 0), (0, -0.7)):
            v, y = u + du, z + dz
            if y - h / 2 >= wall.ground(v) + 2.3 and y + h / 2 < (top or max(wall.house.h, wall.ground(v) + 3.9)) and 0.1 < v < wall.length - 0.1 and all(abs(v - b) > BLADE_APART or abs(y - c) > (h + s) / 2 + 0.05 for b, c, s in taken):
                taken.append((v, y, h))
                self.add(wall.point(v, middle), wall.house.ground + y, wall.t, w, h, form, **k)
                return True
        return False

    def on_wall(self, wall, u, z, w, h, *a, out=0.02, **k):
        self.boxes[tuple(wall.a)].append((u, z, w, h))
        self.add(wall.point(u), wall.house.ground + z, wall.normal, w, h, *a, out=out, **k)

    def packed(self):
        a = np.array(self.rows, np.int64).reshape(-1, COLUMNS)
        P.to_i16(a[:, :2], "place of a sign"), P.to_u16(a[:, 2:], "sign")
        cell = (a[:, 1] + 32768) // 3200 * 32 + (a[:, 0] + 32768) // 3200                    # neighbours side by side: the differences are small
        a = a[np.lexsort((a[:, 0], a[:, 7] & 15, cell))]
        return np.where(a > 32767, a - 65536, a).astype(np.int16)


def match(shops, axes, extra):
    """Gives shops (places u, sorted) window axes (places, sorted) in the same order with the least moving.  extra: metres that each axis counts as farther away.  -> index of the axis for each shop, -1: none left"""
    m, k = len(shops), len(axes)
    cost = np.full((m + 1, k + 1), np.inf)
    cost[0] = 0
    for i in range(1, m + 1):
        cost[i, 0] = i * SKIP_COST
        for j in range(1, k + 1):
            cost[i, j] = min(cost[i, j - 1], cost[i - 1, j] + SKIP_COST, cost[i - 1, j - 1] + abs(shops[i - 1] - axes[j - 1]) + extra[j - 1])
    out, i, j = [-1] * m, m, k
    while i > 0:
        if j > 0 and cost[i, j] == cost[i, j - 1]:
            j -= 1
        elif cost[i, j] == cost[i - 1, j] + SKIP_COST:
            i -= 1
        else:
            i, j = i - 1, j - 1
            out[i] = j
    return out


def look_of(shop, name, kind, rng):
    """-> (form, typeface, colour, flags) of a shop"""
    _, forms, faces, colours, *_ = R.KINDS[kind]
    form, face, colour = pick(rng, forms), pick(rng, faces), pick(rng, colours)
    for start, (c, f, o) in R.KNOWN.items():
        if name.startswith(start) and not name[len(start):len(start) + 1].isalpha():
            colour, face, form = c, f if f is not None else face, o if o is not None else form
    flags = R.CAPS if face != R.SCRIPT and rng.random() < (0.55 if len(name) < 14 else 0.35) and name not in R.KNOWN else 0
    return form, face, colour, flags


def has_awning(wall, i):
    """As in web/src/world/facade: hasAwning() and isShop() of layout.js, near_mesh.js."""
    house, seed = wall.house, int(wall.house.seed) * 31 + i // 2 * 1009
    return wall.kind == STREET_WALL and wall.bottom < 1 and wall.cells[i][0] != CLOSED and house.awning > 0 and ((seed * 40503 >> 8) & 255) <= AWNING["share"] * 255 and house.h >= AWNING["low"] + AWNING["height"]


def shop_front(signs, wall, i0, i1, name, word, kind, rng, seed):
    """Signs of a shop with the window axes i0 .. i1, which all carry the same shop piece at the same height.  -> True if an awning hangs in front of it"""
    form, face, colour, flags = look_of(None, name, kind, rng)
    if form == R.PLATE:                                             # offices with a shop window have a plain board
        form = R.PANEL
    piece, (kx, kz) = wall.cells[i0], wall.scale(i0)
    x0, x1, z0, z1, y = SIGNS[piece[0]]
    text, house = name or word, wall.house
    sub = word if name and word and rng.random() < 0.55 and not any(w in name.lower() for w in word.lower().split(" – ")) else ""
    cover, single = 0.05, piece[0] in ("shop_arch", "shop_wood")   # the board of the piece reaches this far around its clean field; shops whose axes have boards of their own
    up = wall.lift[i0]
    z0, z1, y = up + z0 * kz - cover, up + z1 * kz + cover, -y
    clothed = [i for i in range(i0, i1 + 1) if has_awning(wall, i)]
    deep = {R.LIGHTBOX: 0.13, R.LETTERS: 0.04}.get(form, 0.035)
    board = dict(face=face, flags=flags, colour=colour, seed=seed)
    cloth = (up or max(wall.bottom, 0)) + AWNING["low"]
    if clothed:                                                     # name on the strip of the awning; the board has to go above the cloth
        if rng.random() < 0.7:
            for i in clothed[:4]:
                signs.on_wall(wall, wall.middle(i), cloth - AWNING["valance"] / 2, 0.9 * wall.step - 0.1, AWNING["valance"] - 0.02, R.VALANCE, out=AWNING["out"] + 0.012, depth=0.01, text=text if i == clothed[0] or rng.random() < 0.6 else word or text, **{**board, "colour": R.ON_CLOTH[min(int(house.awning), len(R.ON_CLOTH)) - 1]})
    middle, half = (wall.middle(i0) + wall.middle(i1)) / 2, (wall.middle(i1) - wall.middle(i0)) / 2 + max(-x0, x1) * kx + cover
    half = min(half, (i1 - i0 + 1) * wall.step / 2 - JOINT, middle - 0.02, wall.length - middle - 0.02)
    cloth_top = cloth + AWNING["height"] + 0.03
    above = max(up + piece[4] * kz + 0.3, z1 + 0.08, cloth_top if clothed else 0)
    if clothed and piece[0] != "shop_arch" and z1 - max(z0, cloth_top) > 0.28:
        z0 = max(z0, cloth_top)                                     # the board of the shop looks out above the cloth
    elif clothed or (piece[0] == "shop_arch" and form == R.LETTERS and i1 > i0):                # on the wall between the arches or awnings and the first floor
        room = wall.roof + up - above
        if room > 0.3 and (clothed or rng.random() < 0.8):
            h = min(room, 0.62)
            dark = R.DARK if form != R.PANEL and rng.random() < 0.7 else 0          # most walls are pale
            signs.on_wall(wall, middle, above + room / 2, 2 * half, h, R.LETTERS if form != R.PANEL else form, text=text, sub=sub, out=0.09 if form != R.PANEL else 0.05, depth=0.04, **{**board, "flags": flags | dark})
            text = word if not clothed else text
        elif clothed:
            single = False
        if clothed:
            return True
    if single:
        for i in range(i0, i1 + 1):
            t = text if i == (i0 + i1) // 2 else word if text != word else ""          # the name once, beside it the word of the shop or an empty board
            signs.on_wall(wall, wall.middle(i), (z0 + z1) / 2, min((x1 - x0) * kx + 2 * cover, wall.step - 2 * JOINT), z1 - z0, R.WOOD if form == R.WOOD else R.LIGHTBOX if form == R.LIGHTBOX else R.PANEL, out=y + 0.02, depth=0.03, text=t, **board)
    else:
        backed = form == R.LETTERS                                  # letters that stand off a board
        if backed:
            signs.on_wall(wall, middle, (z0 + z1) / 2, 2 * half, z1 - z0, R.PANEL, out=y + 0.02, depth=y + 0.02, **{**board, "face": R.PLAIN})
        signs.on_wall(wall, middle, (z0 + z1) / 2, 2 * half, z1 - z0, form, out=y + 0.02 + (0.06 if backed else deep), depth=0.035 if backed else min(y + 0.02 + deep, 0.4), text=text, sub=sub, **board)
    if not clothed and rng.random() < R.KINDS[kind][6] and piece[0] in ("shop_rect", "shop_wide", "shop_shutter", "shop_wood") and not house.awning:
        top = z0 - 0.03
        low = max(2.35, wall.ground(middle) + 2.2, top - 0.8)
        if top - low > 0.28:
            signs.on_wall(wall, middle, (top + low - OWN_VALANCE) / 2, 2 * half - 0.1, top - low + OWN_VALANCE, R.AWNING, out=1.15, depth=1.15, text=text if rng.random() < 0.6 else "", **board)
            return True
    return bool(clothed)


def hall_front(signs, wall, a, name, word, kind, rng, seed):
    """Name of a supermarket on the board above its entrance."""
    form, face, colour, flags = look_of(None, name, kind, rng)
    (kx, kz), (x0, x1, z0, z1, y) = wall.scale(a), HALL[1]
    signs.on_wall(wall, wall.middle(a), wall.lift[a] + (z0 + z1) / 2 * kz, (x1 - x0) * kx + 0.1, (z1 - z0) * kz + 0.06, R.PANEL if form == R.PANEL else R.LIGHTBOX, out=y + 0.12, depth=0.13, face=face, flags=flags, colour=colour, seed=seed, text=name or word,
                  sub=word if name and word and word.lower() not in name.lower() else "")


def visitors(place):
    """Is this a quarter of souvenir shops: the Castle, or the inner city within the small ring road?"""
    if not hasattr(visitors, "area"):
        visitors.area = shapely.union_all([q["geom"] for q in buildings_shape.quarters() if q["name"] in R.VISITED])
        shapely.prepare(visitors.area)
    return shapely.contains_xy(visitors.area, *place)


def unmapped(signs, wall, axes, used):
    """Boards of shop windows that no shop of the map uses: always two axes together, as in shopAxes() of layout.js.  used: words hung so far in this region, with their places."""
    choice, pairs_ = R.VISITORS if visitors(wall.point(wall.length / 2, -INSIDE)) else R.UNMAPPED, collections.defaultdict(list)
    for a in axes:
        pairs_[a // 2].append(a)
    for k, ab in pairs_.items():
        closed = wall.cells[ab[0]][0] == CLOSED
        words_ = [x for x in choice if (x[0][1] == "vacant") == closed]
        rng = dice("unmapped", round(float(wall.a[0])), round(float(wall.a[1])), k)
        here = wall.point(wall.middle(ab[0]))
        for _ in range(12):                                         # the same word does not stand twice in a street
            word, kind = pick(rng, words_)
            if not word or closed or all(np.hypot(*(here - q)) > WORD_AGAIN for q in used[word]):
                break
        else:
            word = ""
        used[word].append(here)
        seed = int(rng.integers(256))
        if word:
            shop_front(signs, wall, ab[0], ab[-1], "", word, kind, rng, seed)
            continue
        if wall.cells[ab[0]][0] == "shop_arch":                    # nothing under the arch
            continue
        for a in ab:                                                # an empty board in front of the coloured one of the house
            x0, x1, z0, z1, y = SIGNS[wall.cells[a][0]]
            kx, kz = wall.scale(a)
            signs.on_wall(wall, wall.middle(a), wall.lift[a] + (z0 + z1) / 2 * kz, min((x1 - x0) * kx + 0.1, wall.step - 2 * JOINT), (z1 - z0) * kz + 0.1, R.PANEL, out=0.02 - y, depth=0.03, colour=R.EMPTY[int(np.random.default_rng(seed + k).integers(len(R.EMPTY)))], seed=seed)


def plain_front(signs, wall, u, width, name, word, kind, rng, seed, taken):
    """Sign of a shop on a wall that has no shop window there: a board or letters above the windows, if there is room; else None."""
    form, face, colour, flags = look_of(None, name, kind, rng)
    text = name or word
    half = min(max(width, 1.6) / 2, 5.0, wall.length / 2 - 0.05)
    if half < 0.4:
        return False
    u = float(np.clip(u, half + 0.03, max(wall.length - half - 0.03, half + 0.03)))
    if any(abs(u - c) < half + d + 0.1 for c, d in taken):
        return False
    low = max(wall.openings_top(u - half, u + half) + 0.14, 2.35, max(wall.ground(u - half), wall.ground(u + half)) + 2.35)
    room = wall.roof - low
    if room < 0.3:
        return False
    h = min(room, 0.75, max(0.34, 0.24 * half * 2))
    big = {"theatre", "cinema", "museum", "hotel", "bath", "supermarket", "mall", "hospital", "police"}
    if kind in big:
        h = min(room, 1.1, max(h, half * 0.35))
    z = low + min((room - h) / 2, 0.5) + h / 2
    out, depth = {R.LETTERS: (0.09, 0.04), R.LIGHTBOX: (0.15, 0.15)}.get(form, (0.05, 0.05))
    flags |= R.DARK if form == R.LETTERS and rng.random() < 0.7 else 0
    signs.on_wall(wall, u, z, 2 * half, h, form, face=face, flags=flags, colour=colour, seed=seed, out=out, depth=depth, text=text, sub=word if name and word and rng.random() < 0.4 and word.lower() not in name.lower() else "")
    taken.append((u, half))
    return True


def blade(signs, wall, u, name, word, kind, rng, seed, low=BLADE_LOW):
    """Small sign at right angles to the wall, seen from both sides; low: its lower edge above the ground. -> False if there is no room for it"""
    _, _, faces, colours, _, icon, _ = R.KINDS[kind]
    form, face, colour, flags = look_of(None, name, kind, rng)
    u = wall.free(u, 0.12)
    low += wall.ground(u)
    room = max(wall.house.h - 0.2, low + 0.6)
    if kind == "pharmacy":
        size = 0.62
        return signs.stand_out(wall, u, min(low + 0.4, room - size / 2), 0.12 + size / 2, size, size, R.CROSS, face=R.ICON, text="cross", colour="bank_green", seed=seed, out=0.06, depth=0.12)
    tall = kind in ("hotel", "hostel", "theatre", "cinema", "pawnbroker") and len(name) < 24
    if tall:
        w, h, text = 0.5, float(np.clip(0.22 * len(word) + 0.5, 1.4, 2.4)), word
    elif icon and rng.random() < 0.62:
        w = h = 0.56
        text = icon
    elif kind == "tobacco":
        w, h, text = 0.55, 0.55, "T"
    else:
        w, h, text = 0.7, 0.5, name if name and len(name) < 18 else word
    z = low + h / 2 if not tall else low + 0.3 + h / 2
    if not tall:
        z = min(z, max(room - h / 2, wall.ground(u) + 2.4 + h / 2))
    return signs.stand_out(wall, u, z, 0.05 + w / 2, w, h, R.BLADE, top=max(wall.top - 0.3, z + h / 2 + 0.01) if tall else None, face=R.ICON if text == icon else face, flags=R.CAPS if tall else flags, colour=colour, seed=seed, out=0.05, depth=0.10, text=text, sub="" if text != icon or not word else word)


def small_plate(signs, wall, u, name, word, kind, rng, seed):
    """Plate beside a door."""
    colour = pick(rng, R.KINDS[kind][3]) if R.PLATE in [f for f, _ in R.KINDS[kind][1]] else pick(rng, ("brass", "enamel_line", "steel"))
    w = 0.42 if len(name) < 30 else 0.55
    u, h = wall.free(u, w / 2), w * 0.68
    z = signs.clear(wall, u, max(wall.bottom + 0.4, wall.ground(u)) + 1.62, w, h, wall.ground(u) + 0.9)
    if z is None:
        return False
    signs.on_wall(wall, u, z, w, h, R.PLATE, face=pick(rng, (R.PLAIN, R.SERIF)), text=name or word, sub=word if name and word.lower() not in name.lower() else "", colour=colour, seed=seed, out=wall.stands_out(u, w / 2) + 0.005, depth=0.02)
    return True


def usable(wall, a):
    """Can the shop window of this axis be used from the street, or does it stand in a slope or high above it?"""
    return HEADROOM < wall.lift[a] + SIGNS[wall.cells[a][0]][2] * wall.scale(a)[1] - wall.ground(wall.middle(a)) < UP_THE_HILL


def shops(signs, region, walls, mine, surface):
    s, kinds, texts = objects()["shop"], code("shop"), shop_names()
    by_wall, wild = collections.defaultdict(list), 0
    for k in mine:
        if not 0 <= s["floor"][k] <= 1 or (s["floor"][k] == 1 and s["plate"][k] == 0 and k % 2):
            continue
        w = wall_at(walls, s["building"][k], s["e"][k], s["n"][k], s["dir"][k])
        i = None if w is None else region.wall(walls[s["building"][k]][w[0]])
        if i is None:
            wild += 1
            continue
        by_wall[i].append((w[1], k))
    count = collections.Counter()
    fronts = np.array([n in SIGNS for n in (pieces()[c][0] for c in range(max(pieces()) + 1))])
    shown = np.flatnonzero((fronts[region.cells[:, 2:2 + AXES]] & (np.arange(AXES) < region.cells[:, :1])).any(1))
    fronts_, used = {i: Wall(region, i) for i in sorted(by_wall.keys() | set(shown.tolist()))}, collections.defaultdict(list)
    region.level(list(fronts_.values()), surface)
    for i, wall in fronts_.items():
        group = sorted(by_wall.get(i, []))
        front = [(u, k) for u, k in group if not s["plate"][k] and R.KINDS[kinds[s["kind"][k]]][1] and R.KINDS[kinds[s["kind"][k]]][1] != R._plate]
        windows = [a for a in range(wall.n) if wall.cells[a][0] in SIGNS]
        axes = [a for a in windows if usable(wall, a)]
        count["shop window in a slope"] += len(windows) - len(axes)
        got = match([u for u, _ in front], [wall.middle(a) for a in axes], [CLOSED_COST * (wall.cells[a][0] == CLOSED) for a in axes])
        owner = {axes[j]: q for q, j in enumerate(got) if j >= 0}
        span = {q: [a, a] for a, q in owner.items()}
        for step in range(4):                                      # shops grow into free axes beside them
            for q, ab in span.items():
                want = max(1, round(s["width"][front[q][1]] / AXES_OF))
                for side in (ab[0] % 2 == 0, ab[0] % 2 == 1):       # first into the other half of its own front (shopFront in layout.js)
                    nxt, last = ab[side] + (1 if side else -1), ab[side]
                    if ab[1] - ab[0] + 1 < want and nxt in axes and nxt not in owner and wall.cells[nxt][0] == wall.cells[last][0] and wall.lift[nxt] == wall.lift[last]:
                        owner[nxt] = q
                        ab[side] = nxt
        free = [a for a in axes if a not in owner]
        for (u, k), j in zip(front, got):
            used[texts[k][1]].append(wall.point(u))
        unmapped(signs, wall, free, used)
        count["shop window without a shop"] += len(free)
        taken = [((wall.middle(a) + wall.middle(b)) / 2, (b - a + 1) * wall.step / 2) for a, b in span.values()]
        doors, halls = [a for a in range(wall.n) if wall.cells[a][0] == HALL[0] and wall.bottom < 1], {}
        for q in sorted((q for q in range(len(front)) if q not in span), key=lambda q: -s["width"][front[q][1]])[:len(doors)]:          # the largest shops of a hall get its entrances
            halls[q] = min((a for a in doors if a not in halls.values()), key=lambda a: abs(wall.middle(a) - front[q][0]))
        taken += [(wall.middle(a), HALL[1][1] * wall.scale(a)[0]) for a in doors]
        for q, (u, k) in enumerate(front):
            kind, (name, word) = kinds[s["kind"][k]], texts[k]
            rng, seed = dice(name, round(float(s["e"][k])), round(float(s["n"][k]))), int(zlib.crc32(f"{name}{k}".encode()))
            if not name and not word:
                continue
            cloth = False
            if q in span:
                a, b = span[q]
                cloth = shop_front(signs, wall, a, b, name, word, kind, rng, seed)
                count["shop window"] += 1
                count["behind a shutter"] += wall.cells[a][0] == CLOSED
                edge = wall.pier + (a if rng.random() < 0.5 else b + 1) * wall.step
            elif q in halls:
                hall_front(signs, wall, halls[q], name, word, kind, rng, seed)
                count["hall"] += 1
                continue
            elif plain_front(signs, wall, u, float(s["width"][k]), name, word, kind, rng, seed, taken):
                count["wall"] += 1
                edge = u + min(max(s["width"][k], 1.6) / 2, 5.0)
            else:
                count["sign at right angles only" if blade(signs, wall, u, name, word, kind, rng, seed) else "no room"] += 1
                continue
            if rng.random() < R.KINDS[kind][4] and (not cloth or kind == "pharmacy"):
                blade(signs, wall, edge, name, word, kind, rng, seed, low=BLADE_LOW if not cloth else 3.6)
        for u, k in group:
            kind, (name, word) = kinds[s["kind"][k]], texts[k]
            if (s["plate"][k] or R.KINDS[kind][1] == R._plate) and (name or word) and R.KINDS[kind][1]:
                count["plate" if small_plate(signs, wall, u, name, word, kind, dice(name, k), int(zlib.crc32(name.encode())) + k) else "no room"] += 1
    return count, wild


def grounds(points, surface):
    p = np.array(points, float).reshape(-1, 2)
    return surface.height(p[:, 0], p[:, 1]) if len(p) else np.zeros(0)


def street_plates(signs, region, walls, wall_plates, free_plates, surface):
    p, count = objects()["nameplate"], collections.Counter()
    rows = []
    for k in wall_plates:
        w = wall_at(walls, p["building"][k], p["e"][k], p["n"][k], p["dir"][k])
        i = None if w is None else region.wall(walls[p["building"][k]][w[0]])
        if i is None:
            count["lost"] += 1
            continue
        rows.append((k, i, w[1]))
    house = [Wall(region, i) for _, i, _ in rows]
    level, done = grounds([w.point(u, 0.7) for w, (_, _, u) in zip(house, rows)], surface), []
    for (k, _, u), wall, y in zip(rows, house, level):
        name, d = G.plain(p["name"][k]), int(p["district"][k])
        rng = dice("plate", p["building"][k], name)
        colour = pick(rng, R.PLATES_OF_QUARTER.get(plate_quarters()[k]) or R.PLATES.get(d, R.PLATES_ELSEWHERE))
        w, h = plate_size(name, colour)
        u = wall.free(u, w / 2)
        z = y - wall.house.ground + 2.75 + 0.25 * rng.random()
        over = wall.openings_top(u - w / 2, u + w / 2) + 0.12
        if wall.n and abs(u - wall.middle(wall.axis(u))) < w / 2 + wall.cells[wall.axis(u)][3] and z - h / 2 < over and over + h < wall.roof + 0.1:
            z = over + h / 2                                       # no free pier: above the window
        z = signs.clear(wall, u, min(z, max(wall.top - 0.4, 1.9)), w, h, y - wall.house.ground + 1.6)
        if z is None:
            count["no room"] += 1
            continue
        if any(name == other and np.hypot(*(wall.point(u) - at)) < NAME_AGAIN for other, at in done):
            count["twice"] += 1
            continue
        done.append((name, wall.point(u)))
        signs.on_wall(wall, u, z, w, h, R.STREET, face=R.PLATE_FACE, text=name, sub=district_line(d, plate_quarters()[k], colour), third=ranges()[k], colour=colour, seed=int(rng.integers(256)), out=wall.stands_out(u, w / 2) + 0.005, depth=0.015)
        count["wall"] += 1
    at = collections.defaultdict(list)
    for k in free_plates:
        at[round(float(p["e"][k]), 1), round(float(p["n"][k]), 1)].append(k)
    level, posts = grounds(list(at), surface), []
    for (e, n), y, ks in zip(at, level, [at[q] for q in at]):
        post = code("nameplate", "mount")[p["mount"][ks[0]]] == "post"
        if any(np.hypot(e - a, n - b) < POSTS_APART for a, b in posts):          # the same corner twice in the map
            count["twice"] += 1
            continue
        posts.append((e, n))
        hung = []                                                   # directions of the upper plates of this post
        for j, k in enumerate(ks[:3]):
            name, d = G.plain(p["name"][k]), int(p["district"][k])
            r = np.radians(p["dir"][k])
            look = np.array([np.sin(r), np.cos(r)])
            right = np.array([-look[1], look[0]])
            common_ = dict(face=R.PLATE_FACE, colour="enamel_white", seed=int(k) & 255, out=0.018, depth=0.036, flags=R.HANGING, sub=district_line(d, plate_quarters()[k]))
            if post:                                                # over the two plates of the prop, which carry no name
                if any(abs(look @ q) > 0.9 for q in hung):          # two streets go on from each other here: the second name hangs on the lower plate already
                    continue
                hung.append(look)
                other = G.plain(p["name"][ks[1 - j]]) if len(ks) > 1 and j < 2 else name
                a = np.radians(p["dir"][k] + 90)
                look2 = np.array([np.sin(a), np.cos(a)])
                right2 = np.array([-look2[1], look2[0]])
                signs.add((e, n) + right * FLAG_POST[2], y + FLAG_POST[0], look, 0.83, 0.35, R.STREET, text=name, **common_)
                if j == 0 or len(ks) > 2:
                    signs.add((e, n) + right2 * FLAG_POST[2], y + FLAG_POST[1], look2, 0.83, 0.35, R.STREET, text=other, **common_)
            else:
                w, h = plate_size(name, "enamel_white")
                signs.add((e, n) + look * 0.11, y + 2.95 - 0.36 * j, look, w, h, R.STREET, text=name, third=ranges()[k], **common_)
            count["post" if post else "lamp"] += 1
    return count


def plate_size(name, colour):
    """Width and height of a street name plate: old ones are smaller."""
    w = np.interp(len(name), [6, 12, 18, 26, 36], [0.56, 0.68, 0.84, 1.02, 1.16])
    if colour == "iron_frame":
        return float(w) + 0.07, 0.35
    return (float(w), 0.29) if colour == "enamel_white" else (float(w) * 0.92, 0.27)


def house_numbers(signs, region, walls, mine, surface):
    a, rows, lost = objects()["address"], [], 0
    for k in mine:
        w = wall_at(walls, a["building"][k], a["e"][k], a["n"][k], a["dir"][k])
        i = None if w is None else region.wall(walls[a["building"][k]][w[0]])
        number = clean_number(a["number"][k])
        if i is None or not number:
            lost += 1
            continue
        rows.append((k, i, w[1], number))
    house = [Wall(region, i) for _, i, _, _ in rows]
    level, same = grounds([w.point(u, 0.7) for w, (_, _, u, _) in zip(house, rows)], surface), collections.defaultdict(list)
    no_room = 0
    for (k, i, u, number), wall, y in zip(rows, house, level):
        rng = dice("number", a["building"][k])
        colour = pick(rng, R.HOUSE_NUMBERS)
        street = G.plain(a["street"][k]) if colour in ("enamel_ivory", "enamel_line") and rng.random() < 0.45 else ""
        w = max(0.17, 0.075 * len(number) + 0.07) if not street else max(0.30, 0.018 * len(street) + 0.06)
        u = wall.free(u, w / 2)
        h = 0.17 if not street else 0.21
        if any(number == t and abs(u - v) < 2.5 for v, t in same[i]):          # one house, two addresses in the map
            continue
        same[i].append((u, number))
        z = signs.clear(wall, u, min(y - wall.house.ground + 2.2 + 0.25 * rng.random(), max(wall.top - 0.35, 1.5)), w, h, y - wall.house.ground + 1.4)
        if z is None:
            no_room += 1
            continue
        signs.on_wall(wall, u, z, w, h, R.NUMBER, face=R.PLATE_FACE if colour != "black" and rng.random() < 0.65 else R.NARROW, text=number, sub=street, colour=colour, seed=int(rng.integers(256)), out=wall.stands_out(u, w / 2), depth=0.012)
    return sum(len(v) for v in same.values()) - no_room, lost


def stops(signs, region, mine, surface):
    """Names on the boards of stops; places from the models in props/stops.py: middle of the field to the right of the post, height, size, distance of its face."""
    s, kinds = objects()["stop"], code("stop")
    board = {"tram": (-0.285, 2.68, 0.46, 0.17, 0.042, "navy"), "bus": (0.07, 2.31, 0.44, 0.165, 0.068, "stop_white"), "trolleybus": (0.07, 2.31, 0.44, 0.165, 0.068, "stop_white"), "hev": (0, 2.94, 1.22, 0.30, 0.066, "navy")}
    level = grounds([(s["e"][k], s["n"][k]) for k in mine], surface)
    deck = surface.on_deck(s["e"][mine], s["n"][mine]) if len(mine) else level
    count = 0
    for k, y, d in zip(mine, level, deck):
        name, kind = G.plain(s["name"][k]), kinds[s["kind"][k]]
        if not name or kind not in board:
            continue
        x, z, w, h, out, colour = board[kind]
        if s["deck"][k]:
            y = d
        r = np.radians(s["dir"][k])
        look = np.array([np.sin(r), np.cos(r)])
        right = np.array([-look[1], look[0]])
        for side in ((1, -1) if kind in ("tram", "hev") else (1,)):
            signs.add((s["e"][k], s["n"][k]) + right * x, y + z, look * side, w, h, R.STOP, face=R.NARROW, text=name, colour=colour, out=out, depth=0.012, flags=R.HANGING)
        count += 1
    return count


def homes(ids):
    """Region of the house of each thing, as in pack_buildings.py: the one in which its middle lies."""
    if not hasattr(homes, "of"):
        homes.of = {}
        for b in P.load("buildings.pkl"):
            if b["zone"] == "core":
                c = b["poly"].centroid
                homes.of[b["id"]] = (int(np.floor(c.x / P.REGION)), int(np.floor(c.y / P.REGION)))
    return np.array([homes.of.get(str(i), (99, 99)) for i in ids], int).reshape(-1, 2)


def check():
    """A number that changes with the words and colours: names.js compares that of a region with that of words.bin, else signs would carry wrong names without a sign of it."""
    return zlib.crc32(json.dumps([list(words()), list(R.COLOURS.values())]).encode())


def write_words():
    WORDS.parent.mkdir(parents=True, exist_ok=True)
    w = words()
    size, _ = container.write(WORDS, {"words": list(w), "colours": list(R.COLOURS.values()), "check": check()}, {"count": np.array([len(w)], np.uint32)})
    print(f"{WORDS}: {len(w)} words, {size / 1e3:.0f} KB")
    G.main(pairs())


def main():
    if sys.argv[1:] == ["words"]:
        return write_words()
    o, walls, out = objects(), P.load("walls.pkl"), P.part_dir("names")
    (out / "fields.json").write_text(json.dumps(T.FIELDS))
    if container.read(WORDS)[0]["check"] != check():
        raise RuntimeError(f"{WORDS} belongs to other objects: run  python pack_names.py words")
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    home = {a: homes(o[a]["building"]) for a in ("shop", "nameplate", "address")}
    place = {a: np.column_stack(P.region_of(o[a]["e"], o[a]["n"])) for a in ("nameplate", "stop")}
    for r in todo:
        here = lambda a, table: np.flatnonzero((table[a] == r).all(1))
        region, surface = Region(r), Surface(*r)
        signs = Signs(region)
        shop_count, wild = shops(signs, region, walls, here("shop", home), surface)
        free = here("nameplate", place)
        plates = street_plates(signs, region, walls, here("nameplate", home), free[o["nameplate"]["mount"][free] > 0], surface)
        numbers, lost = house_numbers(signs, region, walls, here("address", home), surface)
        poles = stops(signs, region, here("stop", place), surface)
        a = signs.packed()
        np.savez(out / f"r_{r[0]}_{r[1]}.npz", nm=a, nc=np.array([check()], np.uint32))
        print(f"names {r[0]},{r[1]}: {len(a)} signs, {len(container.gzip.compress(container._delta(a, True))) / 1e3 if len(a) else 0:.0f} KB; shops {dict(shop_count)}, {wild} without a wall; street names {dict(plates)}; {numbers} house numbers, {lost} without a wall; {poles} stops", flush=True)


if __name__ == "__main__":
    main()
