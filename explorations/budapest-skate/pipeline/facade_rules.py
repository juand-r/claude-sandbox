"""Which front a building gets: house type, pieces of each storey, axes, heights, colours, surfaces, mouldings, balconies, shops, dirt.

The shares and sizes are data in docs/facades.json (explained in docs/facades.md); this file turns them into one front for each building:

    sites(buildings)          what the rules must know about the surroundings (zone, main wall, shops, twins, neighbours); needs the whole city
    fronts(buildings, sites)  the front of each building: a dict with the names of facade_table.FIELDS in metres, names of pieces and of materials, "#rrggbb"

Every choice is drawn from the id of the house and the name of the question (class Dice).  So the city is the same after every run, and a new rule does not
change the answers to the other questions.  facade_table.py packs the fronts into bytes.
"""
import functools
import hashlib
import json
import math
import pickle
import re
import statistics
import zlib
from dataclasses import dataclass, field

import numpy as np
import shapely

import common
import estates
import facade_designs
import packlib as P

FACADES = common.REPO / "docs/facades.json"
SEEN = common.REPO / "pipeline" / "facades_ref/seen_colours.txt"
DESCRIBED, SURE = SEEN.with_name("houses_described.txt"), 2              # readings in words; those that the reader called a guess (1) are left out
STREET, YARD, FIRE, OPEN = range(4)                                 # kinds of walls (buildings_walls.py)

# The same as in web/src/world/facade/layout.js, which divides the walls.
SHORTEST, STRETCH, PIER_SHARE, UNIT, PIER_UNIT = 1.7, (0.85, 1.12), 0.15, 1 / 32, 0.02
TALLEST = 255 * UNIT                                                # m, the table holds heights of storeys and widths of axes up to here

# Main streets of the research (docs/facades.json, meta.zones): houses of more than two storeys there make the zone "main".
MAIN = {"Andrássy út", "Szent István körút", "Teréz körút", "Erzsébet körút", "József körút", "Ferenc körút", "Rákóczi út", "Kossuth Lajos utca", "Váci utca",
        "Károly körút", "Múzeum körút", "Vámház körút", "Bajcsy-Zsilinszky út", "Belgrád rakpart", "Bem rakpart", "Üllői út", "Baross utca", "Bartók Béla út",
        "Margit körút", "Krisztina körút", "Pozsonyi út", "Váci út", "Fő utca", "Kálvin tér", "Blaha Lujza tér", "Oktogon", "Thököly út", "Dózsa György út",
        "Attila út", "Király utca", "Lajos utca", "Bécsi út", "Fehérvári út", "Karinthy Frigyes út", "Móricz Zsigmond körtér"}
HEAVY_TRAFFIC = {"Rákóczi út", "Kossuth Lajos utca", "Üllői út", "Thököly út", "Váci út", "Bajcsy-Zsilinszky út", "Baross utca", "Teréz körút", "Erzsébet körút",
                 "József körút", "Ferenc körút", "Károly körút", "Múzeum körút", "Blaha Lujza tér", "Krisztina körút", "Margit körút"}        # guess: more soot
# Show streets of the city: soot, yes, but no fallen plaster (it starts at a dirt of 0.55).  General knowledge.
LOOKED_AFTER = {"Andrássy út", "Oktogon", "Kodály körönd", "Váci utca", "Vörösmarty tér", "Deák Ferenc utca", "Szent István tér", "Zrínyi utca", "Szabadság tér", "Kossuth Lajos tér", "Széchenyi István tér",
                "József nádor tér", "Erzsébet tér", "Vigadó tér", "Szentháromság tér", "Szentháromság utca", "Tárnok utca", "Úri utca", "Fortuna utca", "Országház utca", "Dísz tér", "Hess András tér"}
MOST_DIRT = 0.5                                                     # there
DEAK, FAR = (1050.0, 10.0), 4500.0                                   # Deák tér; further away is the zone "outer"
MAIN_SIGHT, MAIN_SHARE = 45.0, 0.2                                  # m, a house belongs to a main street if this share of its walls sees one within this distance

# Places of docs/objects that have a door plate but no shop window (names of objects_places.KINDS).
NO_SHOP_WINDOW = {"theatre", "cinema", "museum", "library", "arts_centre", "hotel", "hostel", "school", "kindergarten", "university", "hospital", "doctor", "dentist",
                  "government", "police", "embassy", "church", "social", "bath", "office"}
AXES_OF_A_SHOP = 1.8                                                # window axes that one shop takes, guess from the photographs of shopping streets


def seed_of(id_):
    return zlib.crc32(str(id_).encode())


# ---------------------------------------------------------------- chance

@functools.lru_cache(None)
def _salt(topic):
    return int.from_bytes(hashlib.blake2b(topic.encode(), digest_size=8).digest(), "little")


_NORMAL, _MASK = statistics.NormalDist(), (1 << 64) - 1


class Dice:
    """Random numbers that depend only on the id of a house and on the name of the question."""

    def __init__(self, id_):
        self.seed = seed_of(id_)

    def __call__(self, topic):
        """Even between 0 and 1."""
        x = (self.seed * 0x9E3779B97F4A7C15 ^ _salt(topic)) & _MASK          # splitmix64
        x = ((x ^ x >> 30) * 0xBF58476D1CE4E5B9) & _MASK
        x = ((x ^ x >> 27) * 0x94D049BB133111EB) & _MASK
        return (x ^ x >> 31) / 2 ** 64

    def between(self, topic, lo, hi):
        return lo + (hi - lo) * self(topic)

    def normal(self, topic, mean, sd, lo=-math.inf, hi=math.inf):
        """A value of the bell curve between lo and hi.  It is drawn from that part of the curve, so that no heap of equal values gathers at a limit."""
        if not sd:
            return min(hi, max(lo, mean))
        a, b = _NORMAL.cdf((lo - mean) / sd), _NORMAL.cdf((hi - mean) / sd)
        return min(hi, max(lo, mean + sd * _NORMAL.inv_cdf(min(max(a + (b - a) * self(topic), 1e-9), 1 - 1e-9))))

    def pick(self, topic, shares):
        """One of [[value, weight], ...] or of {value: weight}."""
        return pick(shares, self(topic))


def pick(shares, u):
    shares = list(shares.items()) if isinstance(shares, dict) else shares
    u *= sum(w for _, w in shares)
    for value, w in shares:
        u -= w
        if u < 0:
            return value
    return shares[-1][0]


# ---------------------------------------------------------------- colours

def rgb(text):
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def text_of(c):
    return "#%02x%02x%02x" % tuple(int(min(255, max(0, round(v)))) for v in c)


def mix(a, b, t):
    return text_of([x + (y - x) * t for x, y in zip(rgb(a), rgb(b))])


def scaled(a, k):
    return text_of([v * k for v in rgb(a)])


@functools.lru_cache(None)
def lab(text):
    """CIE L*a*b* of an sRGB colour, D65."""
    c = [v / 255 for v in rgb(text)]
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)
    x, y, z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def from_lab(l, a, b):
    y = (l + 16) / 116
    x, y, z = (t ** 3 if t > 0.2069 else (t - 16 / 116) / 7.787 for t in (y + a / 500, y, y - b / 200))
    x, z = x * 0.95047, z * 1.08883
    c = 3.2406 * x - 1.5372 * y - 0.4986 * z, -0.9689 * x + 1.8758 * y + 0.0415 * z, 0.0557 * x - 0.2040 * y + 1.0570 * z
    return text_of([255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055) for v in c])


def chroma(text):
    return math.hypot(*lab(text)[1:])


def faded(text, k, free=0.0):
    """The same hue and lightness, but only the share k of the chroma (of what lies above "free")."""
    l, a, b = lab(text)
    c = math.hypot(a, b)
    return text if c <= free else from_lab(l, a * (t := (free + (c - free) * k) / c), b * t)


def distance(a, b):
    return math.dist(lab(a), lab(b))


STONE = "#a49d92"                                                   # grey artificial stone of bases and frames ("stone grey"), between the classes light grey and beige
PALE_RENDER = "#c9bfae"                                             # rendered ground floors and mouldings of brick fronts, between this and STONE
PALE, WHITE = "#ebe6da", "#dedcd6"                                  # what "lighter than the wall" goes half way to; painted white
CERAMIC = [["#6f8a7d", 0.35], ["#8a5a45", 0.25], ["#b8954f", 0.2], ["#5f7f93", 0.2]]                 # guess: Zsolnay colours of accents
SHOP_PAINT = [["#d9d2c0", 0.3], ["#3b3a39", 0.25], ["#7a352e", 0.1], ["#35503f", 0.1], ["#5b6a73", 0.1], ["#8f8a80", 0.15]]                 # guess
JOINTED = {"main": 0.25, "side": 0.12, "outer": 0.03}               # eclectic houses whose plaster has the joints of cut stone above the ground floor as well.  With the types in ashlar this makes 26 % on the main streets;
                                                                    # of 35 such houses in photos.json 11 have them.  The numbers for the other streets are guesses
ABOVE_TOO = 8                                                       # added to "rustic" of these houses
CLAD = "box_clad"                                                  # wall of a hall between its entrances: no front of a shop, though the research lists it with them
SHUTTER, GARAGES = "shop_shutter", {"grd_garage"}                    # piece of a closed shop: single shops of a house get it (pack_shops.py), never all of them | pieces of the ground floor that are doors
WARM = 0.15                                                         # least a* of a yellow or brown paint, as a share of its b*: the light of the sky took the red out of the pictures, and khaki houses are not seen in Budapest
GREY, LEAST_YELLOW = 5.0, 2.0                                       # chroma below which a paint is grey, and its least b*: soot and old plaster are never violet, the shade on a photograph is
OTHER_BRICK = {"red": "#c9b39b", "yellow": "#9a654e"}               # brick bands of the other colour
# Letters of facades_ref/seen_colours.txt, as in facades_ref/labels.py and palettes.py.
SEEN_STYLE = dict(e="eclectic", s="secession", b="baroque", m="modern30", c="socreal", f="slab60", p="panel", r="new_res", o="new_office", v="villa", h="house", i="industrial_brick", k="church", l="palace",
                  q="industrial_shed", z="box", g="slab60")
SEEN_USE = {"g": "office"}                                          # offices, schools and hotels of 1957 to 1990 whose use the map does not tell
SEEN_ACCENT = dict(O="#c47a43", R="#a8543f", Y="#d2b45c", N="#7da48b", U="#5f8cb0", G="#8c8f91")       # strips and loggias of painted panel blocks, by eye
SEEN_COLOUR = dict(W="white", G="light grey", D="dark, sooty grey", C="cream", B="beige", Y="yellow", O="ochre, orange", T="brown", P="pink, salmon", R="red render", K="red or brown brick", L="yellow brick",
                   N="green", U="blue")
BRICKS = {"red or brown brick": [["brick_red", 0.5], ["brick_old", 0.5]], "yellow brick": [["brick_yellow", 1]]}
BRICK_CLASS = {"brick_red": "red or brown brick", "brick_old": "red or brown brick", "brick_yellow": "yellow brick"}                # their colours: the swatches of these classes in docs/facades.json
# Colours of stone and concrete, which take no paint.  The wall shader multiplies the picture of a material, relative to its mean, with the colour of the house.
STONES = {"limestone_ashlar": "#bfb5a0", "limestone_rough": "#a39a89", "sandstone": "#b3a084", "concrete_washed": "#8e897f", "concrete_panels": "#8d8c88"}

# Chroma (CIE Lab).  The swatches of the classes are the cleanest examples; the walls of the same houses are paler by weather and age.  A program that read 1081 photographs found
# a mean of 6, but it takes window, shop or sky for the wall in one picture of three (houses that the eye calls red got 7 at the lower quartile).  Walls picked by hand in 39
# photographs have a mean of 12 where the program says 10 for the same houses, 160 fronts looked at closely 8.  So paint keeps FADED of the chroma of its swatch.
FADED, FRESH_PAINT, FRESH_SHARE = (0.68, 0.14, 0.35, 0.95), (0.9, 1.0), 0.1                          # mean, sd, least, most | of a fresh house | share of fresh houses
# Houses whose colour was seen on a photograph.  Walls that the eye calls yellow have a mean chroma of 17 in the pictures (a little more by hand), their swatch 30.  The baroque houses of the Castle are painted afresh.
SEEN_FADED, SEEN_FRESH = (0.6, 0.85), (0.75, 1.0)
SHOP_FADED, ACCENT_FADED = 0.6, 0.7                                 # paint of shops, accents of panel blocks and tiles
OWN_PAINT = {"new_office", "box"}                                   # painted metal in the colours of a firm does not fade: colours of the map stay as they are
PAINT_SHADES, BRICK_SHADES = (0.95, 1.05), (0.88, 1.08)             # brightness of two houses with the same paint, or of the same brick or stone
NEIGHBOUR_DISTANCE = 4.0                                            # difference in L*a*b* that two adjoining houses must have at least; more would push out the beige and grey of real streets
TRIES = 10


# ---------------------------------------------------------------- rules

class Rules:
    def __init__(self):
        d = json.loads(FACADES.read_text())
        for shares in [c["swatches"] for c in d["colour_classes"].values()] + [s["colours"]["wall"] for s in d["styles"].values()] + [d["styles"]["panel"]["colours"]["wall_schemes"]["painted"]]:
            for x in shares:
                x[0] = warm(x[0])
        self.styles, self.pieces = d["styles"], {p["name"]: p for p in d["pieces"]}
        self.roofs, self.yard_walls, self.fire = d["roofs"]["colours"], d["courtyard"]["wall_colours"], d["fire_walls"]
        self.awnings = d["ground_floor_things"]["awnings"]
        self.known = d["landmark_facades"]
        self.class_of = {}                                          # swatch -> name of its colour class
        self.swatches = {c["name"]: c["swatches"] for c in d["colour_classes"].values()}
        for c in d["colour_classes"].values():
            for hex_, _ in c["swatches"]:
                self.class_of.setdefault(hex_, c["name"])

    def need(self, name):
        """The narrowest axis for a piece: its openings at the smallest scale and 15 cm of wall at each side."""
        if name in (None, "blank"):
            return 0.0
        o = self.pieces[name]["openings"]
        return 2 * max(abs(x["x"]) + x["w"] / 2 for x in o) * STRETCH[0] + 0.3 if o else 0.0

    def cell(self, name):
        return self.pieces[name]["cell"]


@functools.lru_cache(None)
def rules():
    return Rules()


# ---------------------------------------------------------------- surroundings

@dataclass
class Site:
    """What the rules know about the surroundings of a building."""
    zone: str = "side"
    front: float | None = None                                      # length of the main wall as layout.js chooses it, m
    shops: int | None = None                                        # shops on the ground floor, None: nobody knows
    shop_chance: float = 0.0                                        # chance of shops where the map shows none
    twin: str = ""                                                  # id that decides the type; the same for sections of one building and for twins
    paint: str = ""                                                 # id that decides the colours; the same for sections of one building
    street: str = ""                                                # street that its walls look at most
    neighbours: list = field(default_factory=list)                  # indices of the buildings with a common wall
    bay: float | None = None                                        # width of a window axis on the designed sides of the house (facade_designs.py), m


def main_wall(walls):
    """Length of the wall with the gate: the longest at a street, else the longest open one."""
    best = {STREET: 0.0, OPEN: 0.0}
    for e0, n0, e1, n1, _, _, kind in walls:
        if kind in best:
            best[kind] = max(best[kind], math.hypot(e1 - e0, n1 - n0))
    return best[STREET] or best[OPEN]


def streets_in_sight(ids):
    """For each building: the street that most of its walls look at, and whether it stands at one of the main streets.  From the samples of objects_fronts.py."""
    import objects_fronts
    if not objects_fronts.CACHE_FILE.exists():
        raise FileNotFoundError(f"{objects_fronts.CACHE_FILE} is missing: run  python objects_fronts.py")
    with np.load(objects_fronts.CACHE_FILE) as z:
        house, code, dist, names, have = z["house"], z["street"], z["dist"], z["names"], z["ids"]
    see = (code >= 0) & (dist < MAIN_SIGHT)
    n = len(have)
    pair, count = np.unique(house[see].astype(np.int64) * len(names) + code[see], return_counts=True)
    order = np.lexsort((count, pair // len(names)))
    last = np.r_[np.diff(pair[order] // len(names)) > 0, True] if len(order) else np.zeros(0, bool)
    street = {int(pair[k] // len(names)): str(names[pair[k] % len(names)]) for k in order[last]}
    is_main = np.isin(names, list(MAIN))
    at_main = np.bincount(house[see], is_main[code[see]], n) / np.maximum(1, np.bincount(house[see], minlength=n)) >= MAIN_SHARE
    row = {id_: k for k, id_ in enumerate(have.tolist())}
    return [(street.get(row.get(i, -1), ""), bool(at_main[row[i]]) if i in row else False) for i in ids]


def sites(buildings, walls, shops):
    """Site of every building of the core.  buildings: all of them; walls: walls.pkl; shops: the shop records of objects.pkl."""
    import objects_places
    with open(common.BUILD / "buildings_cache/style.pkl", "rb") as f:
        group = pickle.load(f)["group"]
    if len(group) != len(buildings):
        raise ValueError("buildings_cache/style.pkl does not belong to buildings.pkl: run  python buildings.py")
    core = np.array([b["zone"] == "core" for b in buildings])
    row = np.full(len(buildings), -1)
    row[core] = np.arange(core.sum())
    out = [Site() for _ in range(core.sum())]
    bs = [b for b in buildings if b["zone"] == "core"]

    kinds = [k for k in objects_places.KINDS]
    window = np.array([k not in NO_SHOP_WINDOW for k in kinds])
    count = {}
    for id_, plate, floor, kind in zip(shops["building"], shops["plate"], shops["floor"], shops["kind"]):
        if id_ and not plate and floor == 0 and window[kind]:
            count[id_] = count.get(id_, 0) + 1

    contact = np.load(common.BUILD / "buildings_cache/contacts.npz")
    first, section = {}, list(range(len(bs)))                       # section: union of touching buildings of one group

    def root(k):
        while section[k] != k:
            section[k] = section[section[k]]
            k = section[k]
        return k

    for i, j in zip(contact["i"], contact["j"]):
        a, b = row[i], row[j]
        if a >= 0 and b >= 0:
            out[a].neighbours.append(int(b))
            out[b].neighbours.append(int(a))
            if group[i] == group[j]:
                a, b = root(a), root(b)
                section[max(a, b)] = min(a, b)
    g = group[core]
    for k, b in enumerate(bs):
        first.setdefault(int(g[k]), b["id"])
    seen = streets_in_sight([b["id"] for b in bs])
    for k, (b, s) in enumerate(zip(bs, out)):
        s.street, at_main = (b["street"], b["street"] in MAIN) if b["street"] else seen[k]
        c = b["poly"].centroid
        far = math.hypot(c.x - DEAK[0], c.y - DEAK[1]) > FAR
        s.zone = "outer" if b["levels"] <= 2 else "main" if at_main or seen[k][1] else "outer" if far else "side"
        design = facade_designs.designs().get(b["id"])
        mine = facade_designs.opened(design, walls[b["id"]]) if design else walls[b["id"]]
        s.front = main_wall(mine)
        s.bay = facade_designs.axes_of(design, mine) if design else None
        s.shops = count.get(b["id"], 0)
        s.twin, s.paint = first[int(g[k])], bs[root(k)]["id"]
    # Where the map shows fewer shops than the research counted, the rest is drawn by chance.
    have = {}
    for b, s in zip(bs, out):
        n = have.setdefault((b["style"], s.zone), [0, 0])
        n[0] += 1
        n[1] += s.shops > 0
    for b, s in zip(bs, out):
        n, want = have[b["style"], s.zone], rules().styles[b["style"]]["ground_floor"]["shops"][s.zone]
        mapped = n[1] / n[0]
        s.shop_chance = max(0.0, (want - mapped) / (1 - mapped)) if mapped < 1 else 0.0
    return bs, out


# ---------------------------------------------------------------- the shape of a front

# Storey heights of the data are kept if they lie within these shares of the usual one of the style.  Otherwise the height is trusted and the number of storeys corrected.
PLAUSIBLE = (0.76, 1.30)
PLAUSIBLE_OF = {"panel": (0.93, 1.09), "slab60": (0.88, 1.18), "new_res": (0.88, 1.18), "industrial_shed": (0.55, 1.45), "box": (0.5, 1.4), "shed": (0.5, 1.9),
                "villa": (0.66, 1.30)}                              # the upper floor of a villa often stands half in the roof
LOWEST_STOREY = 2.0                                                 # m, of a house with more than one
FLAT_ROOFS = {"modern30", "slab60", "panel", "new_res", "new_office", "industrial_shed", "box"}      # their "frieze" is a parapet of fixed height
OLD = {"eclectic", "secession", "baroque", "palace"}
WIDE = 4.0                                                          # m, cell of a piece for which a house can be too narrow
HEAVY = 1.4                                                         # "heavy cornice" of a listed house against its style
RAISED = 1.22                                                       # a piece is stretched upwards by this factor at most, what is left of the wall stays plain below the cornice
ARCHED = {"shop_arch", "gate_arch", "grd_arch", "ecl_arch_ring"}                     # pieces of an arcade: gate, shops and windows of a ground floor are either all arched or all straight
QUOIN_WIDTH = 0.66                                                  # m, wall that corner blocks need beside the first axis
WINDOWS_OF_A_CHURCH = 7.6                                           # m, storey for one row of church windows


def ground_share(name, style, zone, levels, shops):
    """Height of the ground floor as a share of a storey (docs/facades.json: split.ground and the notes to "ground")."""
    full = style["split"]["ground"]
    if name == "eclectic":                                          # 5.5 m on main streets, 4.6 in side streets, 3.9 for one or two storeys
        return 0.9 if levels <= 2 else full if zone == "main" else 1.16 if shops else 1.05
    if name == "slab60":
        return (4.75 if shops else style["ground_without_shops"]) / style["storey"]["mean"]
    if name in ("modern30", "secession", "socreal", "new_res"):     # guess: half of the extra height without shops
        return full if shops or zone == "main" else 1 + (full - 1) / 2
    return full


def storeys(name, style, zone, shops, eave, levels, cornice, dice, told=False, own=None):
    """(number of storeys, height of the ground floor, of the others).  told: somebody counted the storeys, and the height of the house was derived from their number, not the other way round.
    own: usual height of a storey in this type of house, if it differs from that of the style."""
    frieze = style["split"]["frieze"] * (1.0 if name in FLAT_ROOFS else dice.between("frieze", 0.5, 1.5))
    lo, hi = PLAUSIBLE_OF.get(name, PLAUSIBLE)
    usual = lambda n: own or style.get("storey_by_levels", {}).get(str(n), style["storey"]["mean"])
    split = lambda n: ground_share(name, style, zone, n, shops)
    height = lambda n: (eave - cornice) / (n - 1 + split(n) + frieze)
    good = lambda n: lo * usual(n) <= height(n) <= hi * usual(n) and (n == 1 or height(n) >= LOWEST_STOREY)
    if not (told and height(levels) >= LOWEST_STOREY) and not good(levels):
        near = [n for n in range(max(1, levels - 3), levels + 4) if good(n)]
        levels = min(near, key=lambda n: (abs(n - levels), abs(math.log(height(n) / usual(n))))) if near else min(range(1, 60), key=lambda n: abs(math.log(height(n) / usual(n))))
    return levels, min(TALLEST, height(levels) * split(levels)), min(TALLEST, height(levels))


def church_rows(wall):
    """Storeys for one or two rows of tall windows above a bare foot: a church has no floors, and the table holds storeys of at most 8 m."""
    if wall <= 7.0:
        return 1, wall, 0.0
    n = max(1, round(wall * 0.75 / WINDOWS_OF_A_CHURCH))
    f = min(TALLEST, wall * (0.64 if n == 1 else 0.75) / n)
    return n + 1, min(TALLEST, wall - n * f), f


def types_for(style, use):
    """The types that are made for this use of a building, else those that are for no special use."""
    return [t for t in style["types"] if use in t.get("uses", ())] or [t for t in style["types"] if not t.get("uses")]


def house_type(style, zone, year, front, use, dice):
    """One of style["types"] by the weight of the zone, among those for this use of the building and built in this year if the year is known."""
    types = [t for t in types_for(style, use) if t["weight"][zone] > 0]
    if year:
        types = [t for t in types if t["years"][0] - 3 <= year <= t["years"][1] + 3] or types
    if front:                                                       # wide pieces (pairs of windows) need room for two of them
        widest = lambda t: max(rules().cell(p)[0] for part in t["pieces"].values() for p, _ in part if p != "blank")
        types = [t for t in types if widest(t) < WIDE or front >= 1.7 * widest(t)] or types
    return pick([[t, t["weight"][zone]] for t in types], dice("type"))


def in_steps(v, unit):
    """v as the table holds it, so that the game divides the wall in the same way."""
    return int(v / unit + 0.5) * unit


def axes(front, bay, pier):
    """Number of window axes and the room for them, as layout.js finds them."""
    if not front or front < SHORTEST or bay <= 0:
        return 0, 0.0
    pier = in_steps(min(pier, front * PIER_SHARE), PIER_UNIT)
    room = front - 2 * pier
    n = int(room / bay + 0.5)
    if n > 0 and room / n < bay * 0.72:
        n -= 1
    return (1 if n == 0 and room > bay * 0.72 else n), room


def bay_for(front, pier, wish, narrowest, odd):
    """The width of an axis that divides the main wall evenly: near to the wish, not under the narrowest, with an odd number of axes if the gate stands in the middle."""
    wish = max(wish, narrowest)
    n, room = axes(front, wish, pier)
    if n < 1:
        return wish
    fit = [m for m in range(max(1, n - 2), n + 3) if room / m >= narrowest * 0.97 and 0.84 <= room / m / wish <= 1.2]
    if not fit:                                                     # rather too few and wide than narrower than their pieces
        return room / min(n, max(1, int(room / (narrowest * 0.97))))
    even_out = lambda m: abs(math.log(room / m / wish)) + (0.09 if odd and m % 2 == 0 and m > 2 else 0.0)
    return room / min(fit, key=even_out)


# Offices, schools, shops and stations of these styles have no balconies (photographs: facades_ref/rules.py, "window grid"); those of older styles have, over the gate.
BARE_AT_WORK, WORK = {"modern30", "socreal", "slab60", "panel"}, {"office", "public", "retail", "transport"}


def balcony_share(bal, place):
    """Mean and spread of the share of axes.  Houses with balconies at every axis are part of the mean, so the others have fewer."""
    mean, sd, everywhere = bal["axes"]["mean"] or 0.2, bal["axes"]["sd"], bal["place"].get("all", 0.0)
    full = 1.0 if everywhere <= 0.2 else 0.75                       # where "all" is common it means that they are spread over the whole front
    return (full, 0.1) if place == "all" and everywhere < 1 else (max(0.1, (mean - everywhere * full) / (1 - everywhere)) if everywhere < 1 else mean, sd)


def balcony_axes(place, share, n):
    """How many of n axes have a balcony, and whether they stand in the middle or grow from the ends.  layout.js keeps them symmetrical: an odd number if there is an
    odd number of axes, else an even one."""
    if place not in ("middle axis", "middle and ends", "all", "ends", "in pairs, every third and fourth axis"):
        raise ValueError(f"unknown place of balconies: {place}")
    want, middle = max(1, round(share * n)), place in ("middle axis", "all") or n <= 3
    if not middle:
        want = max(want, 3 if n % 2 else 2)                         # one at each end, and one in the middle if the axes are odd
    if (n - want) % 2:
        want += 1 if want == 1 or place == "all" else -1
    return min(n, want), middle


def balcony_floors(shares, levels, dice):
    """Bits: bit k = upper floor k + 1, the last one stands for the eighth and all above."""
    if "all" in shares:
        return 255
    if "top" in shares:
        return 1 << min(7, max(0, levels - 2))
    last = shares[max(shares, key=int)]
    p = [shares.get(str(k + 1), last if k >= len(shares) else 0.0) for k in range(8)]
    bits = sum(1 << k for k in range(8) if k < max(1, levels - 1) and dice(f"balcony floor {k}") < p[k])
    return bits or 1 << pick([[k, w] for k, w in enumerate(p[:max(1, levels - 1)])], dice("balcony floor"))


def gate_bits(place, dice):
    """Bits 3 to 5 of the seed, by which layout.js sets the gate: in the middle, at the start or at the end of the main wall."""
    middle = place in ("middle", "middle of the west front")
    return (0 if middle else 2) << 3 | (dice("gate side") < 0.5) << 5


@functools.lru_cache(None)
def balcony_chance(name, zone, use):
    """Share of houses with balconies among the types that can have them, so that the share of the whole style is right."""
    style = rules().styles[name]
    types = types_for(style, use)
    never = sum(t["weight"][zone] for t in types if t["balcony"] == []) / sum(t["weight"][zone] for t in types)
    return min(1.0, style["balcony"]["houses"][zone] / (1 - never)) if never < 1 else 0.0


@functools.lru_cache(None)
def cornice_shares(name, zone):
    """Kinds of cornices for the types that do not name their own: what those with their own leave of the shares of the style."""
    style = rules().styles[name]
    total, taken = sum(t["weight"][zone] for t in style["types"]), {}
    for t in style["types"]:
        if t.get("cornice") is not None:
            taken[t["cornice"]] = taken.get(t["cornice"], 0) + t["weight"][zone] / total
    rest = [[k, max(0.0, w - taken.get(k, 0.0))] for k, w in style["cornice"]["kinds"]]
    return rest if any(w for _, w in rest) else style["cornice"]["kinds"]


def shape(b, site, orders):
    """Everything about a front that does not depend on its colour.  orders: what is known about this very house (known_houses)."""
    R, own, dice = rules(), Dice(b["id"]), Dice(site.twin or b["id"])
    name = orders.get("style", b["style"])
    style, zone = R.styles[name], site.zone
    year, old, use = b["year"] or 0, name in OLD, orders.get("use", b["use"])
    kind = house_type(style, zone, year, site.front, use, dice)
    ground, share = style["ground_floor"], own("shops")
    shops = orders.get("shops", bool(site.shops) if site.shops else share < site.shop_chance if site.shops is not None else share < ground["shops"][zone])
    shops = bool(shops and ground["shop_pieces"])

    # ---- cornice, storeys ----
    c = style["cornice"]
    cornice_kind = kind["cornice"] if kind.get("cornice") is not None else dice.pick("cornice", cornice_shares(name, zone))
    cornice = 0.0 if cornice_kind == 0 else dice.normal("cornice height", c["height"]["mean"], c["height"]["sd"], 0.6 * c["height"]["mean"], 1.7 * c["height"]["mean"])
    cornice = min(cornice * (HEAVY if orders.get("cornice_heavy") else 1.0), 0.08 * b["eave"])
    data = int(max(1, round(orders.get("levels") or b["levels"])))
    if name == "church":
        levels, ground_h, floor_h = church_rows(b["eave"] - cornice)
    else:
        levels, ground_h, floor_h = storeys(name, style, zone, shops, b["eave"], data, cornice, dice, told=b["h_src"] == "osm_levels" or "designed" in orders, own=kind.get("storey"))

    # ---- pieces ----
    part = kind["pieces"]
    pieces = {"main": dice.pick("main", part["main"]), "upper": dice.pick("upper", part["upper"]), "top": dice.pick("top", part["top"]), "main_b": None, "top_b": None}
    for row in kind.get("alternate") or []:
        if row in ("main", "top") and len(part[row]) > 1:
            pieces[row], pieces[row + "_b"] = part[row][0][0], part[row][1][0]
    arcade = dice("arcade")                                         # the same number for gate, shops and windows: arched pieces stand first in the lists
    arches_first = lambda shares: sorted(shares, key=lambda x: x[0] not in ARCHED)
    pieces["door"] = pick(arches_first(ground["gate_pieces"]), arcade)
    fronts_ = [x for x in ground["shop_pieces"] if x[0] not in (SHUTTER, CLAD)]
    pieces["shop"] = pick(arches_first(fronts_), arcade) if fronts_ else None
    pieces["ground"] = pieces["main"] if ground.get("windows_as_above") or not ground["window_pieces"] else pick(arches_first(ground["window_pieces"]), arcade)
    pieces["yard"] = dice.pick("yard", style["yard"]["pieces"])
    if name == "shed" and (site.front or 0) < 8:                    # a lone shed has one door, a row of garages one for each axis
        pieces["ground"] = "blank"
    pieces.update({k: v for k, v in orders.items() if k in pieces})

    # ---- balconies ----
    bal = style["balcony"]
    balconies = [] if name in BARE_AT_WORK and use in WORK else bal["pieces"] if kind["balcony"] is None else kind["balcony"]
    balcony = own.pick("balcony", balconies) if balconies and levels > 1 and own("balcony at all") < balcony_chance(name, zone, use) else None
    place = own.pick("balcony place", bal["place"]) if balcony else None
    if "balcony" in orders:
        balcony, place = orders["balcony"] if levels > 1 else None, orders.get("place", place or "middle axis")

    # ---- axes ----
    above = [p for p in ("main", "main_b", "upper", "top", "top_b") if pieces[p] and (levels > 2 or p == "top")] if levels > 1 else ["ground"]
    cells = [R.cell(pieces[p])[0] for p in above if pieces[p] != "blank"] or [R.cell(pieces["door"])[0]]
    used = [pieces[p] for p in above] + [pieces["door"], pieces["ground"]] + [pieces["shop"]] * shops + [balcony] * bool(balcony)
    narrowest = max([R.need(p) for p in used] + [STRETCH[0] * max(cells)])
    gate = orders.get("gate_place") or dice.pick("gate place", ground["gate_place"])
    quoins = orders.get("quoins", dice.pick("quoins", style["quoins"]))
    pier = in_steps(dice.normal("pier", style["end_pier"]["mean"], style["end_pier"]["sd"], QUOIN_WIDTH if 0 < quoins < estates.quoins("parapets", False) else 0.06, 2.4), PIER_UNIT)
    if b.get("mast"):
        bay = 0.0                                                   # chimneys, masts, water towers: no windows
    elif site.bay:
        bay = in_steps(min(TALLEST, site.bay), UNIT)
    else:
        bay = in_steps(min(TALLEST, bay_for(site.front, pier, sum(cells) / len(cells) * dice.normal("bay", 1.02, 0.05, 0.92, 1.14), narrowest, gate.startswith("middle"))), UNIT)
    n, _ = axes(site.front, bay, pier)
    # Shops of one house do not look alike: some have another front, some are closed.  A front is put before an old arcade, but no arch is broken into a straight wall later.
    others = [x for x in fronts_ if x[0] not in ARCHED | {pieces["shop"]} and R.need(x[0]) <= bay] if shops else []
    second = own.pick("second shop front", others) if others else None
    shut = SHUTTER if shops and any(p == SHUTTER for p, _ in ground["shop_pieces"]) and R.need(SHUTTER) <= bay else None

    # ---- too tall for its piece: the rest of the wall stays plain ----
    if name != "church":
        fits = lambda p, h: min(h, RAISED * R.cell(p)[1]) if p and p != "blank" else h
        ground_h = fits(pieces["ground"] if pieces["ground"] != "blank" else pieces["door"], ground_h) if levels == 1 else ground_h

    # ---- balconies again, now that the axes are known ----
    seed = own.seed & 0xFFFF & ~0b111001 | gate_bits(gate, own)
    out = {}
    if balcony:
        share = orders.get("balcony_share") or own.normal("balcony share", *balcony_share(bal, place), 0.05, 1.0)
        count, middle = balcony_axes(place, share, n) if n else (0, True)
        out["balconyShare"], out["balconyFloors"] = count / n if n else 0.0, orders.get("floors") or balcony_floors(bal["floors"] or {"1": 1.0}, levels, own)
        seed |= middle
    out.update(style=name, levels=levels, floorH=floor_h, groundH=ground_h, bay=bay, pier=pier, seed=seed, cornice=cornice, corniceKind=cornice_kind, type=kind["name"], data_levels=data, axes=n, shops=shops,
               plinth=dice.normal("plinth", style["plinth"]["mean"], style["plinth"]["sd"], 0.0, 1.8) if not (shops and old) else dice.between("plinth", 0.2, 0.45),
               courses=orders.get("courses", dice.pick("courses", kind["courses"])), rustic=orders.get("rustic", dice.pick("rustic", kind["rustic"])),
               jointed=name == "eclectic" and levels > 2 and dice("jointed wall") < JOINTED[zone],
               quoins=quoins, parapet=orders.get("parapet", dice.pick("parapet", style["parapet"])),
               door=pieces["door"], shop=pieces["shop"] if shops else None, shopB=second, shut=shut, balcony=balcony, modGround=pieces["ground"], modYard=pieces["yard"],
               mod1=pieces["main"], mod1b=pieces["main_b"], modTop=pieces["top"], modTopB=pieces["top_b"],
               # With two storeys layout.js takes mod2 for the upper one: it is the last storey, but in palaces the main one.
               mod2=pieces["upper"] if levels > 2 else pieces["main"] if name in ("palace", "church") else pieces["top"])
    if name == "church" and levels > 1:
        out["modGround"] = "blank"
    out["gallery"] = pieces["yard"] == "yard_gallery" and levels > 1
    if shops:
        out["shopShare"] = min(1.0, max(0.25, site.shops * AXES_OF_A_SHOP / n)) if site.shops and n and zone != "main" else 1.0
        if own("awning") < R.awnings["share"].get(zone, 0.0):
            out["awning"] = 1 + pick([[k, w] for k, (_, w) in enumerate(R.awnings["colours"])], own("awning colour"))
    return out


# ---------------------------------------------------------------- colours and surfaces

RENOVATED = {"eclectic": 0.4, "secession": 0.45, "baroque": 0.7, "palace": 0.45, "modern30": 0.35, "socreal": 0.3, "villa": 0.5, "house": 0.4, "slab60": 0.3, "panel": 0.45}
FRESH = {"yellow", "pink, salmon", "green", "blue", "red render", "ochre, orange", "white"}             # classes that are mostly fresh paint: soot turns walls grey and beige
CLEAN = (0.02, 0.2)                                                 # dirt of a renovated front
SOOTY = "dark, sooty grey"
# One eclectic house of six shows bare brick, mostly at the foot (docs/facades.json, ground_floor_things.lost_render).  The material plaster_weathered has patches all over
# the wall, so only few houses get it above the ground floor.  Shares of the houses that are not clean.
LOST_RENDER, LOST_AT_THE_FOOT = 0.05, 0.2


# The table has one colour for the whole ground floor, the plinth is a darker shade of it.  What the research calls the base of these styles is only the plinth, so their
# ground floor keeps the colour of the wall, but for a few (guess).
PLINTH_ONLY, DARK_GROUND_FLOOR = {"house", "villa", "industrial_brick", "industrial_shed", "box", "shed", "glasshouse"}, 0.15


def nearest_class(hex_):
    """Name of the colour class that a colour belongs to."""
    return rules().class_of.get(hex_) or min(rules().class_of.items(), key=lambda x: distance(x[0], hex_))[1]


def warm(hex_):
    """A paint without the green cast that the light of the sky gives to yellow walls, and without the violet one of grey walls."""
    l, a, b_ = lab(hex_)
    if math.hypot(a, b_) < GREY and b_ < LEAST_YELLOW:
        return from_lab(l, min(a, LEAST_YELLOW / 2), LEAST_YELLOW)
    return hex_ if b_ < 12 or a < -4 or a > WARM * b_ else from_lab(l, WARM * b_, b_)


def brickish(hex_):
    """Could this be bare brick?  Reddish to yellow-brown, neither pale nor bright."""
    l, a, b_ = lab(hex_)
    return 35 < l < 72 and a > 8 and b_ > 10


# Walls of 134 offices, schools and other public buildings of 1957 to 1990 on photographs: 77 plaster, 26 washed or bare concrete, 22 brick, 5 stone, 4 metal.  The stone is that of the bands between slabs.
OFFICE_WALLS = [["plaster_smooth", 0.3], ["plaster_rough", 0.31], ["concrete_washed", 0.21], ["brick_red", 0.11], ["brick_old", 0.05], ["brick_yellow", 0.02]]
OFFICE_STUFF_FIXED = {"window bands", "posts and coloured sheets", "concrete grid", "upright ribs"}


@functools.lru_cache(None)
def brick_share(name):
    """Share of brick fronts in a style whose types are all rendered."""
    return sum(w for c, w in rules().styles[name]["colours"]["wall_classes"].items() if "brick" in c) if "wall_classes" in rules().styles[name]["colours"] else 0.0


def surface(name, kind, b, orders, dice, hex_):
    """(material of the wall, its colour if the material brings its own).  hex_: colour given by the map or known, else None."""
    if "surface" in orders:
        m = orders["surface"]
    elif b.get("color") and not (kind["wall_surface"].startswith("brick") and brickish(hex_)):
        m = "metal_painted" if name in ("new_office", "box") else "brick_red" if name == "industrial_brick" and brickish(hex_) else "plaster_smooth"
    elif name == "panel":
        m = "concrete_washed" if dice("panels") >= 0.45 else "plaster_smooth"                # 45 % of the blocks are insulated and painted
    elif kind["name"] == "brick and render":
        m = dice.pick("brick", [["brick_red", 0.45], ["brick_old", 0.45], ["brick_yellow", 0.1]])
    elif name == "industrial_brick":
        m = dice.pick("brick", [["brick_old", 0.35], ["brick_red", 0.2], ["brick_yellow", 0.3], ["plaster_dirty", 0.15]])       # classes of its walls: brick .54, yellow brick .31, render .15
    elif name == "slab60" and kind.get("uses"):
        m = kind["wall_surface"] if kind["name"] in OFFICE_STUFF_FIXED else dice.pick("office wall", OFFICE_WALLS)
    elif name not in ("eclectic", "church") and dice("brick wall") < brick_share(name):
        m = dice.pick("brick", [["brick_red", 0.5], ["brick_old", 0.35], ["brick_yellow", 0.15]])
    elif name == "church" and kind["wall_surface"].startswith("brick"):
        m = dice.pick("brick", [["brick_red", 0.3], ["brick_old", 0.15], ["limestone_ashlar", 0.2], ["plaster_smooth", 0.35]])  # only 15 % of all churches are brick
    elif name == "industrial_shed" and kind["wall_surface"] == "concrete_panels":
        m = dice.pick("hall", [["concrete_panels", 0.35], ["plaster_dirty", 0.4], ["plaster_rough", 0.25]])                     # "concrete or masonry"
    elif name in ("new_office", "palace") and kind["wall_surface"] == "limestone_ashlar":
        m = "limestone_ashlar" if dice("stone or render") < (0.6 if name == "palace" else 0.45) else "plaster_smooth"           # "grid of stone or render"
    elif name == "modern30" and kind["name"] == "four-leaf windows":
        m = "limestone_ashlar" if dice("stone or render") < 1 / 3 else kind["wall_surface"]
    else:
        m = kind["wall_surface"]
    if "paint" in orders and "surface" not in orders and m in STONES and nearest_class(STONES[m]) != orders["paint"]:
        m = "plaster_smooth"                                        # the colour on the photograph is not that of this stone or concrete
    return m, dice.pick("brick colour", rules().swatches[BRICK_CLASS[m]]) if m in BRICK_CLASS else STONES.get(m)


def render_of(name, m, dirt, zone, dice):
    """The same render clean, rough or decayed, by the dirt of the house."""
    if not m.startswith("plaster") or name not in OLD | {"villa", "socreal", "modern30"}:
        return m
    if dirt > 0.4 and name == "eclectic" and zone != "main" and dice("lost render") < LOST_RENDER:
        return "plaster_weathered"
    if dirt < 0.25:
        return "plaster_smooth" if m != "plaster_rough" or dice("render") < 0.4 else "plaster_rough"
    return "plaster_dirty" if dirt > 0.6 and dice("render") < 0.35 else "plaster_rough"


def wall_shares(style, name, m):
    """The colours for a painted wall of this style: without the classes that stand for bare brick."""
    c = style["colours"]
    if name == "panel":
        return c["wall_schemes"]["painted"]
    free = [x for x in c["wall"] if "brick" not in rules().class_of[x[0]]]
    return free or c["wall"]


def paint(buildings, all_sites, shapes, orders):
    """Adds wall, trim, frame, base, roof, dirt and the surfaces to the shapes.  Sections of one building share them; houses next to each other differ."""
    R = rules()
    colour = [None] * len(buildings)
    given = lambda k: orders[k].get("wall") or buildings[k].get("color")
    sections = {}
    for k, s in enumerate(all_sites):
        sections.setdefault(s.paint or buildings[k]["id"], []).append(k)
    of = {}                                                         # (id, known colour or "") -> sections that are painted together; those of unknown colour join the first known one
    for id_, ks in sections.items():
        first = next((given(k) for k in ks if given(k)), "")
        for k in ks:
            of.setdefault((id_, given(k) or first), []).append(k)
    # First the houses whose colour is known, then those whose class is, then the others in an order that depends on their ids only.
    order = sorted(of, key=lambda x: (not x[1], "paint" not in orders[of[x][0]], Dice(x[0])("turn"), x))
    for id_, known_colour in order:
        ks = of[id_, known_colour]
        k = next((k for k in ks if given(k)), ks[0])
        b, f, o, dice = buildings[k], shapes[k], orders[k], Dice(id_)
        name = f["style"]
        style = R.styles[name]
        c, kind = style["colours"], next(t for t in style["types"] if t["name"] == f["type"])
        wall = given(k)
        m, own_look = surface(name, kind, b, o, dice, wall)
        fade = dice.between("fresh paint", *FRESH_PAINT) if dice("fresh") < FRESH_SHARE else dice.normal("fade", *FADED)
        swatch = wall or own_look                                   # the class of a colour is that of the swatch, before it fades
        if wall and not o.get("wall") and name not in OWN_PAINT:
            wall = faded(wall, fade)
        around = {colour[j] for i in ks for j in all_sites[i].neighbours if colour[j]}
        if wall is None:
            if own_look:                                            # brick and stone bring their own colour; a neighbour of the same is rare enough
                wall = scaled(own_look, dice.between("shade", *BRICK_SHADES))
            else:
                seen = o.get("paint")                                # class of the colour on a photograph of this house
                shares, best = R.swatches[seen] if seen else wall_shares(style, name, m), None
                if seen:
                    fade = dice.between("seen paint", *(SEEN_FRESH if name == "baroque" else SEEN_FADED))
                for t in range(TRIES):
                    swatch = pick(shares, dice(f"wall {t}"))
                    h = scaled(faded(swatch, fade), dice.between("shade", *PAINT_SHADES))                                    # the same paint never looks quite the same
                    d = min((distance(h, x) for x in around), default=99.0)
                    if best is None or d > best[0]:
                        best = d, h, swatch
                    if d >= NEIGHBOUR_DISTANCE:
                        break
                _, wall, swatch = best
        class_ = nearest_class(swatch)
        for i in ks:
            colour[i] = wall

        # ---- dirt: renovated fronts are clean, the others the blacker for it ----
        d, clean = style["dirt"], RENOVATED.get(name, 0.0) * (1.4 if class_ in FRESH else 0.8)
        year = b["year"] or 0
        if "dirt" in o:
            dirt = o["dirt"]
        elif class_ == SOOTY and name in OLD | {"modern30"}:
            dirt = dice.between("dirt", 0.6, 0.95)
        elif dice("renovated") < clean:
            dirt = dice.between("dirt", *CLEAN)
        else:
            r = RENOVATED.get(name, 0.0)
            dirt = dice.normal("dirt", (d["mean"] - r * sum(CLEAN) / 2) / (1 - r), 0.8 * d["sd"], 0.02, 1.0)
            dirt += 0.1 if all_sites[k].street in HEAVY_TRAFFIC and name in OLD | {"modern30", "socreal"} else 0.0
        if year > 2000:
            dirt = min(dirt, 0.12)
        dirt = min(MOST_DIRT if all_sites[k].street in LOOKED_AFTER and "dirt" not in o else 1.0, dirt)

        # ---- frames, mouldings, ground floor ----
        rule = dice.pick("trim", kind.get("trim_rule") or c["trim_rule"])
        accent = None
        if rule == "panel_parapet":                                 # parapets of balconies: an accent on painted blocks, grey concrete on the others
            schemes = c.get("wall_schemes", R.styles["panel"]["colours"]["wall_schemes"])
            accent = faded(pick(schemes["accent"], dice("accent")), ACCENT_FADED) if not own_look or name != "panel" else scaled(wall, 1.12)
        brick = "yellow" if m == "brick_yellow" else "red"
        trim = o.get("trim") or {
            "lighter than the wall": lambda: mix(wall, PALE, 0.5), "as the wall": lambda: mix(wall, PALE, 0.12), "stone grey": lambda: scaled(STONE, dice.between("stone", 0.9, 1.15)), "white": lambda: WHITE,
            "ceramic accents": lambda: mix(wall, faded(dice.pick("ceramic", CERAMIC), ACCENT_FADED), 0.35), "brick of the other colour": lambda: OTHER_BRICK[brick], "panel_parapet": lambda: accent}[rule]()
        if m in BRICK_CLASS and rule == "as the wall" and "trim" not in o and name in OLD:           # hoods and frames on brick fronts are render or stone
            trim = mix(PALE_RENDER, STONE, dice("stone"))
        rule = dice.pick("base", c["base_rule"])
        plinth_only = f["levels"] == 1 or name == "church" or name in PLINTH_ONLY and dice("dark ground floor") >= DARK_GROUND_FLOOR
        if plinth_only or rule == "painted by the shop" and (o or not f["shops"]):
            rule = "as the wall"
        o_base = o.get("base")
        stone = scaled(STONE, dice.between("stone", 0.8, 1.05))
        base = o_base or {"as the wall": lambda: scaled(wall, 0.96), "darker, stone grey": lambda: stone if dice("base stone") < 0.5 else scaled(mix(wall, STONE, 0.35), 0.88),
                                 "painted by the shop": lambda: faded(dice.pick("shop paint", SHOP_PAINT), SHOP_FADED)}[rule]()
        surface_ = render_of(name, m, dirt, all_sites[k].zone, dice)
        base_m = o.get("base_surface") or surface_
        if "base_surface" not in o:
            if m in BRICK_CLASS and name in ("eclectic", "secession", "palace"):                     # the ground floor of a brick front is always rendered
                base_m = "plaster_rough"
                base = o_base or (mix(PALE_RENDER, STONE, dice("stone")) if rule != "painted by the shop" else base)
            elif rule == "darker, stone grey" and name in ("modern30", "palace", "slab60") and dice("base material") < 0.35:
                base_m, base = "limestone_ashlar", STONES["limestone_ashlar"]                       # clad with stone slabs
            elif f["shops"] and base_m == "plaster_weathered":
                base_m = "plaster_rough"
            elif not f["shops"] and dirt > 0.4 and name == "eclectic" and dice("lost render") < LOST_AT_THE_FOOT:
                base_m = "plaster_weathered"
        frame = o.get("frame") or dice.pick("frame", c["frame"])
        glass = 1 + pick([[i, w] for i, (_, w) in enumerate(c["glass"])], dice("glass")) if "glass" in c else 0

        roof = c_roof = o.get("roof") or b.get("roof_color")
        if not c_roof:
            shares = R.roofs.get(b["roof_mat"]) or ROOF_ELSE[b["roof_mat"]]
            roof = scaled(dice.pick("roof", shares), dice.between("roof shade", 0.94, 1.06))
        for i in ks:
            shapes[i].update(wall=wall, trim=trim, frame=frame, base=base, plaster=surface_, baseMat=base_m, dirt=dirt, glass=glass, roof=buildings[i].get("roof_color") or roof, wall_class=m if own_look else class_)


ROOF_ELSE = {"glass": [["#8fa3ad", 1]], "grass": [["#5d6b45", 1]]}  # not in docs/facades.json


# ---------------------------------------------------------------- light at night

# Guesses: share of the windows with light in the evening, share with a thin white curtain.
WINDOWS_AT_NIGHT = {
    "apartments": (0.32, 0.5), "house": (0.3, 0.5), "office": (0.22, 0.12), "retail": (0.4, 0.03), "public": (0.14, 0.2), "church": (0.05, 0.0), "industrial": (0.08, 0.02),
    "garage": (0.0, 0.0), "hotel": (0.42, 0.65), "transport": (0.35, 0.02), "sport": (0.15, 0.02), "other": (0.12, 0.15)}


def night(b, f, dice):
    lit, curtain = WINDOWS_AT_NIGHT.get(b["use"], WINDOWS_AT_NIGHT["other"])
    f["lit"], f["curtain"] = lit * dice.between("lit", 0.6, 1.4), min(1.0, curtain * dice.between("curtain", 0.6, 1.4))


# Every material that surface(), render_of() and paint() can choose.
MATERIALS = ("plaster_smooth", "plaster_rough", "plaster_weathered", "plaster_dirty", "metal_painted", "metal_corrugated", *BRICK_CLASS, *STONES)


def fronts(buildings, all_sites=None):
    """The front of each building: dicts in metres, with names of pieces and materials and "#rrggbb"."""
    all_sites = all_sites or [invented_site(b, k, len(buildings)) for k, b in enumerate(buildings)]
    orders = [known_houses().get(b["id"], {}) for b in buildings]
    bare = rules().styles["panel"]["colours"]["wall_schemes"]["bare"]
    for k, (b, o, s) in enumerate(zip(buildings, orders, all_sites)):
        if (o.get("style", b["style"]) == "panel" or b["style"] == "slab60" and b["id"] in estates.data()["blocks"]) and "designed" not in o:
            c = b["poly"].centroid
            orders[k] = {**estates.orders(b["id"], s.paint or b["id"], c.x, c.y, b["levels"], Dice, bare, b.get("color")), **o}
    out = [shape(b, s, o) for b, s, o in zip(buildings, all_sites, orders)]
    paint(buildings, all_sites, out, orders)
    for b, f, o in zip(buildings, out, orders):
        night(b, f, Dice(b["id"]))
        f["known"] = o.get("listed", False)
        if "designed" in o:
            f.update(jointed=False, designed=True, awning=0, shopB=None, shut=None)          # nothing by chance
            f.update(facade_designs.designs()[b["id"]].look)
    return out


def distant_site(b):
    """For the buildings outside of the core, which are only seen as boxes from afar: what matters are the colours."""
    return Site(zone="outer", front=float(np.hypot(*np.diff(shapely.get_coordinates(shapely.get_exterior_ring(b["poly"])), axis=0).T).max()), shops=0, twin=b["id"], paint=b["id"])


def invented_site(b, k, n):
    """For the houses of tools/facade.mjs, which stand in no city: they stand side by side, "quarter" may name the zone, shops by the share of the zone."""
    zone = b.get("quarter") or ("outer" if b["levels"] <= 2 else "side")
    if zone not in ("main", "side", "outer"):
        raise ValueError(f'"quarter" of an invented house is its zone: main, side or outer, not {zone}')
    e0, _, e1, _ = b["poly"].bounds
    return Site(zone=zone, front=e1 - e0, twin=b["id"], paint=b["id"], street=b["street"], neighbours=[j for j in (k - 1, k + 1) if 0 <= j < n])


# ---------------------------------------------------------------- houses that somebody looked at

ROUND, TWIN, HOOD, PEDIMENT = "ecl_arch_ring", "ecl_bifora", "ecl_hood", "ecl_pediment"
ARCADE = {"shop": "shop_arch", "ground": "grd_arch", "door": "gate_arch"}
GIANTS = {"main": "pal_order", "upper": "pal_order"}
MIDDLE_1 = {"place": "middle axis", "balcony_share": 0.01, "floors": 1}
YELLOW_BASE, RED_BASE, SOOTY_BASE, PALE_BASE = "#bda05a", "#96503f", "#6b675f", "#d6d1c6"
# What the notes of docs/facades.json, landmark_facades.features mean for the rules above: later lines win over earlier ones.
# Keys: names of rows as in shape(), balcony with place, balcony_share, floors (bits), and the keys that shape() and paint() read from "orders".
WORDS = [(re.compile(p), o) for p, o in [
    # openings
    (r"plain frames|thin frames|smooth grey front|smooth first floor", {"main": "ecl_frame", "upper": "ecl_frame"}),
    (r"closely set windows", {"main": "ecl_cartouche", "upper": "ecl_cartouche"}),
    (r"thick frames", {"main": "ecl_segment", "upper": "ecl_frame"}),
    (r"cartouche|garland|rich stucco|medallions|heads over the windows|relief figures|busts", {"main": "ecl_cartouche"}),
    (r"straight hoods|hoods in rows|row of hoods|hoods on brackets|stone hoods", {"main": HOOD, "upper": HOOD}),
    (r"straight hoods, segmental hoods and arched windows from floor to floor", {"main": HOOD, "upper": "ecl_segment", "top": "ecl_arch_hood"}),
    (r"pediments", {"main": PEDIMENT}),
    (r"pediments on the second floor", {"main": HOOD, "upper": PEDIMENT}),
    (r"triangular and segmental pediments in turn", {"main": PEDIMENT, "main_b": "ecl_segment"}),
    (r"shell pediments", {"main": "ecl_pair_segment", "upper": "ecl_pair_segment", "top": "ecl_pair_hood"}),
    (r"common hood or segmental pediment", {"main": "ecl_pair_segment", "upper": "ecl_pair_hood", "top": "ecl_pair_hood"}),
    (r"arched windows(?! (on|under) )|pointed arches|arched middle window", {"upper": ROUND}),
    (r"arched windows on all floors|arched windows in rings", {"main": ROUND, "upper": ROUND, "top": ROUND}),
    (r"arched first floor|arched windows on the first floor", {"main": ROUND}),
    (r"arched second floor|arched windows on the second floor|arched windows between small columns on the second floor", {"upper": ROUND}),
    (r"arched top floor|arched upper windows|three arches under the roof", {"top": ROUND}),
    (r"small arches under the cornice|rows of small arches", {"top": "ecl_arch_hood"}),
    (r"pairs of arched windows", {"main": TWIN, "upper": TWIN}),
    (r"pairs of arched windows (under the cornice|on the top floor)", {"main": HOOD, "upper": "ecl_frame", "top": TWIN}),
    (r"twin lights", {"main": TWIN, "upper": TWIN, "top": TWIN}),
    (r"groups of three arched windows|blind arches between pairs", {"main": "ecl_arcade_blind", "upper": "ecl_arcade_blind", "top": "ecl_arcade_blind"}),
    (r"giant pilasters over|giant pilasters, sooty|columns over two floors|giant columns|half columns|Corinthian pilasters|figures over two floors|between pilasters|, pilasters", GIANTS),
    (r"windows of four leaves", {"main": "mod_four", "upper": "mod_four", "top": "mod_four"}),
    (r"regular window grid", {"main": "mod_two", "upper": "mod_two", "top": "mod_two"}),
    (r"window bands|bands and long windows", {"main": "pub_band", "upper": "pub_band", "top": "pub_band"}),
    (r"windows of three lights", {"main": "sec_triple", "upper": "sec_triple", "top": "sec_triple"}),
    (r"bent gables", {"main": "sec_gable_hood", "top": "sec_gable_hood"}),
    (r"slender columns", {"main": "sec_pair_columns", "upper": "sec_pair_columns"}),
    (r"segmental windows", {"main": "sec_segment", "upper": "sec_segment"}),
    (r"niches between|statues in niches", {"main": "bar_stone", "main_b": "bar_niche", "top": "bar_stone"}),
    (r"pairs of windows under one cornice", {"main": "bar_pair", "top": "bar_pair"}),
    (r"crowned heads", {"main": "bar_crown", "top": "bar_crown"}),
    (r"stone frames|incised lines", {"main": "bar_stone", "top": "bar_stone"}),
    (r"salmon brick|bands of red brick|red fields between", {"surface": "brick_red"}),
    (r"cream brick|ochre brick", {"surface": "brick_yellow"}),
    (r"brown brick(?! lines)", {"surface": "brick_old"}),
    # ground floor
    (r"shop", {"shops": True}),
    (r"arcade|arched shops|arched ground floor|arched gate|shop fronts?, arched", ARCADE),
    (r"flat shop fronts|large shop|modern shop front|one large shop|tall shop windows", {"shops": True, "shop": "shop_wide"}),
    (r"wooden shop front|doors in arches", {"shops": True, "shop": "shop_wood"}),
    (r"jointed ground floor|jointed arcade", {"rustic": 1}),
    (r"rusticated (ground floor|arcade|base|corner house)|rusticated or|dark rusticated", {"rustic": 2}),
    (r"wall jointed|jointed wall|wall jointed like stone|rusticated wall|stone over the whole wall|scraped render|stone slabs", {"rustic": 4}),
    (r"stone clad (ground floor|base)", {"base_surface": "limestone_ashlar", "base": STONES["limestone_ashlar"]}),
    (r"rubble stone", {"base_surface": "limestone_rough", "base": STONES["limestone_rough"]}),
    # the edges
    (r"rusticated corners|toothed|white blocks", {"quoins": 1}),
    (r"strips? at the corners|corner strip|pilasters$|white pilasters|beige pilasters", {"quoins": 2}),
    (r"balustrade on the roof|balustrade with vases", {"parapet": 1}),
    (r"gables?\b(?! dormers)", {"parapet": 3}),
    (r"heavy cornice", {"cornice_heavy": True}),
    # balconies
    (r"balcon(y|ies)", {"balcony": "bal_iron", "place": "middle axis"}),
    (r"iron balcon", {"balcony": "bal_iron", "place": "ends"}),
    (r"bowed (iron )?balcon", {"balcony": "bal_bowed", "place": "ends"}),
    (r"eight bowed iron balconies", {"balcony": "bal_bowed", "place": "middle and ends", "balcony_share": 0.35, "floors": 0b11}),
    (r"balcon(y|ies) with balusters|stone balcon", {"balcony": "bal_baluster"}),
    (r"porch|over the gate|balcony in the middle|balcony over the shops", {"balcony": "bal_baluster", **MIDDLE_1}),
    (r"two (stone )?balconies|balconies at both ends", {"place": "ends"}),
    (r"three balconies", {"place": "middle and ends"}),
    (r"long balcon|continuous balcon|long pale balconies|balcony over five axes", {"place": "middle axis", "balcony_share": 0.6, "floors": 1}),
    (r"long balcony on the second floor|stone balcony on the second floor", {"floors": 0b10}),
    (r"over the full middle part on five floors", {"balcony": "bal_baluster", "place": "middle axis", "balcony_share": 0.5, "floors": 0b11111}),
    (r"many balconies", {"place": "middle and ends", "balcony_share": 0.35, "floors": 0b1111}),
    (r"long pale balconies", {"balcony": "bal_concrete", "floors": 255}),
    (r"solid parapets", {"balcony": "bal_concrete", "place": "ends", "floors": 255}),
    (r"round balconies at both ends", {"balcony": "bal_concrete", "place": "ends", "floors": 255}),
    (r"solid parapets on all floors", {"place": "all", "balcony_share": 1.0}),
    (r"loggias", {"balcony": "bal_concrete", "place": "middle axis", "balcony_share": 0.35, "floors": 255}),
    (r"glazed loggias", {"balcony": "pan_loggia_glazed", "place": "all", "balcony_share": 1.0, "floors": 255}),
    (r"(bay windows?|corner bays?|round bays|closed (wooden )?bay)", {"balcony": "ori_old", "place": "ends", "balcony_share": 0.3, "floors": 0b111}),
    (r"bay windows over four floors", {"floors": 0b1111}),
    (r"bay windows over five floors", {"floors": 0b11111}),
    (r"closed (wooden )?bay|bay window at|bay window with|shallow bay|yellow bay window", {"place": "middle axis", "balcony_share": 0.01}),
    (r"four bay windows", {"balcony_share": 0.4, "floors": 0b1111}),
    (r"bay on the second floor", {"floors": 0b10}),
    # colours
    (r"oxblood windows|dark red windows|crimson window", {"frame": "#5a2f2a"}),
    (r"green windows|green doors", {"frame": "#33493c"}),
    (r"dark brown windows|brown shutters", {"frame": "#5b4032"}),
    (r"dark windows|black shutters", {"frame": "#33373a"}),
    (r"white (toothed )?frames|white strips|white blocks|white pilasters|white giant pilasters|between white|white (ornament|cloth)|and white", {"trim": WHITE}),
    (r"cream frames|cream bay windows|beige pilasters|beige-grey", {"trim": "#d5c8b0"}),
    (r"ochre frames", {"trim": "#a39170"}),
    (r"light grey frames|grey stone pediments|grey stone frames|bands of grey stone|stone frames", {"trim": "#aaa59c"}),
    (r"yellow (base|rusticated|painted shops|ground floor)|over a yellow", {"base": YELLOW_BASE}),
    (r"brick red base|red base|red stone base|brick red fields below", {"base": RED_BASE}),
    (r"sooty (base|ground floor|arcade|lower floors|over)|dark (sooty|rusticated) base|dark brown sooty upper floors over a jointed arcade", {"base": SOOTY_BASE}),
    (r"white (arcade|arched shops)|light base|cream base", {"base": PALE_BASE}),
    (r"orange ground floor", {"base": "#b9794a"}),
    (r"pink jointed ground floor|pinkish base", {"base": "#bf9a8e"}),
    (r"sooty|dark grey|dark stone", {"dirt": 0.7}),
    (r"nearly black|dark sooty|black with soot|dark with soot", {"dirt": 0.92}),
    (r"sooty (base|ground floor|arcade|lower floors|shops)|bright|\bpale\b|smooth|^white|painted|vivid", {"dirt": 0.15}),
    (r"orange-red tiles|vivid tiles|red tiled", {"roof": "#ab5a3c"}),
    (r"slate roof", {"roof": "#4f5257"}),
    (r"green dome", {"roof": "#7d9f8b"}),
]]


def seen_letters(id_, letters):
    """What the letters of a reading say: style, colour, and on painted blocks the second colour."""
    style, colour, *accent = letters
    out = {"style": SEEN_STYLE[style], "paint": SEEN_COLOUR[colour]}
    if style in SEEN_USE:
        out["use"] = SEEN_USE[style]
    if accent:
        out["trim"] = SEEN_ACCENT[accent[0].upper()]
    if colour in "KL":
        out["surface"] = Dice(id_).pick("brick", BRICKS[SEEN_COLOUR[colour]])
    return out


def seen_houses():
    """Id of a building -> style and class of colour that the eye read from a photograph of it: facades_ref/seen_colours.txt and houses_described.txt, whose photographs are newer, so it goes first.
    This is only the start for houses that nobody has designed yet; the designs (facade_designs.py) go before both."""
    out = {}
    for line in SEEN.read_text().splitlines()[1:]:
        id_, letters, _ = line.split("|", 2)
        out[id_] = seen_letters(id_, letters)
    for line in DESCRIBED.read_text().splitlines()[1:]:
        id_, letters, _, sure, _ = line.split("|", 4)
        if int(sure) >= SURE:
            out[id_] = seen_letters(id_, letters)
    return out | {id_: {"style": d.style} for id_, d in facade_designs.designs().items()}


@functools.lru_cache(None)
def known_houses():
    """Id of a building -> what is known about it, as orders for shape() and paint(): the designs (facade_designs.py), else docs/facades.json, landmark_facades, else the letters of seen_houses()."""
    out = seen_houses()
    listed = set()
    for x in rules().known:
        id_ = x["osm"] or KNOWN_BY_ADDRESS.get((x["street"], x["number"]))
        if id_ is None or id_ in listed:                            # one outline of OSM stands for Ferenc körút 2-4, 6 and 8: the first one speaks for it
            continue
        listed.add(id_)
        o = {"listed": True, "style": x["style"], **({"wall": warm(x["wall"])} if x["wall_from"] == "pixels of this house" else {"paint": x["colour"]})}
        if x["storeys"]:
            o["levels"] = x["storeys"]
        for pattern, words in WORDS:
            if pattern.search(x["features"]):
                o.update(words)
        o.update({k: FITTING[o["style"], v] for k, v in o.items() if isinstance(v, str) and (o["style"], v) in FITTING})
        if x["colour"] in BRICKS:
            o["surface"] = Dice(id_).pick("brick", BRICKS[x["colour"]])
        out[id_] = o
    return out | {id_: d.orders() for id_, d in facade_designs.designs().items()}


# The same words mean another piece on a house of another style: style and piece of WORDS -> the piece of that style
FITTING = {("modern30", "ori_old"): "ori_box30"}

# Listed houses without an id in the research that the map knows by their address.
KNOWN_BY_ADDRESS = {("Erzsébet körút", "1-3"): "r16766096/0", ("Országház utca", "28"): "w258360795/w258360799", ("Országház utca", "30"): "w37135060",
                    ("Pozsonyi út", "20"): "w133332368"}
