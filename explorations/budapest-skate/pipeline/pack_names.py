"""Stage 2, lettering: signs of shops, street name plates, house numbers and names of stops for the near files (web/src/world/names.js).

    python pack_names.py words            web/data/names/words.bin (all words of the city and the colours of the signs) and the letters (names_glyphs.py)
    python pack_names.py [k/n]            BUILD/pack/names/r_<rx>_<rn>.npz for all regions; needs pack/buildings, pack/sky and the fronts of pack_shops.py, so run it again after them

The sign of a shop hangs over the front that pack_shops.py gave it; hotels, theatres and halls have their name over their door.  A shop without a front has a board, or a sign at right angles, at its true place, and
what lies on an upper floor or in a courtyard has a plate beside the door of the house.

Array "nm", 14 words of 16 bits for each sign: x, z (2 cm from the centre of the region), y (cm above the sea, its middle), direction it looks to (65536 = 360 degrees, 0 north, 90 east),
rest of x | rest of z << 8 (1/256 of 2 cm), width, height (cm), form | typeface << 4 | flags << 8, word, second word, third word (numbers in words.bin, 0 = none),
colour | seed << 8, distance of its face from the wall | depth << 8 (cm), share of the sky.
x and z lie on the wall (signs at right angles and on posts: in the middle of the board).
Array "nc": one number, the checksum of the words and colours that the signs were made with.
"""
import collections
import functools
import json
import sys
import zlib

import numpy as np
import shapely
from scipy.spatial import cKDTree

import buildings_shape
import common
import container
import names_glyphs as G
import names_landmarks as L
import names_rules as R
import objects_osm as OSM
import packlib as P
import places_own as O
from modules.ground import SIGNS
from names_walls import AWNED, DOOR_LEAF, FLAT, GATE, GATE_SURROUND, Region, Wall, grounds, light, read_fronts, wall_at
from surface import Surface

WORDS = common.DATA / "names" / "words.bin"
COLUMNS = 14
AWNING = {"low": 2.6, "height": 0.9, "out": 1.2, "valance": 0.22}      # of the houses: as AWNING in web/src/world/facade/profiles.js
HALL = ("box_entrance", (-1.5, 1.5, 3.7, 4.9, 0.215))               # entrance of supermarkets and halls: its board above the canopy (x, z, how far it stands out), as in modules/houses.py
CANOPY = {"low": 2.45, "least": 0.55, "height": 1.0, "out": 1.35, "beside": 0.5}       # awning over the door of a hotel or theatre: lower edge above the ground, least and usual height, reach, how far it goes beyond the axis of the door on each side
STANDS_OUT = 0.3                                                    # least difference in brightness between letters and the wall behind them (0 to 1)
ON_ROOF = 0.4                                                       # height of the name on the front of the roof over a door
OWN_VALANCE = 0.24                                                  # hanging strip of the awnings made here: as in names.js
POSTS_APART = 1.5                                                   # metres between two posts with street name plates
NAME_AGAIN = 5.0                                                   # metres in which the same street name does not hang twice
FLAG_POST = (2.52, 2.17, 0.44)                                      # plates of the prop sign_street_name: heights, middle of the plate from the post
JOINT = 0.02                                                        # half the gap between the boards of two shops side by side
BLADE_APART = 0.8                                                   # metres along the wall between two signs at right angles at the same height
HEADROOM, UP_THE_HILL = 1.95, 4.6                                   # a shop front whose board hangs lower or higher than this above the ground stands in or over a slope: nobody uses it
BLADE_LOW = 2.75                                                    # lower edge of a sign at right angles above the ground
ON_MODELS = {"high": 0.5, "low": 2.55, "top": 5.2, "widths": (3.6, 2.4, 1.5)}          # boards on landmarks: height, lowest and highest lower edge above the ground, widths to try
ON_MONUMENTS = {"museum", "theatre", "university", "government", "library", "arts_centre", "social", "bath", "school", "hospital"}      # kinds that have only a plate of this size beside the door when a landmark is their house, as such monuments have
MONUMENT_PLATE = (0.8, 0.55)
WORD_AGAIN = 70.0                                                   # metres in which two shops without a name do not carry the same word
CAPITALS = 0.74                                                     # height of capitals as a share of the sign for single letters, as in lettering() of names_text.js
HIGH_UP = 12.0                                                      # metres: a sign of a landmark above this has the whole sky over it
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
    w |= {G.plain(x) for x in o["stop"]["name"]} | {R.KINDS[k][5] or "" for k in R.KINDS} | {"T"} | {x for (x, _), _ in R.UNMAPPED + R.VISITORS + R.FINE}
    w |= {q.get(k, "") for p in O.table()["places"].values() for q in p["signs"] for k in ("text", "sub", "third")} | {q.get(k, "") for _, q in O.on_models() for k in ("text", "sub", "third")}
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


def look_of(shop, name, kind, rng):
    """-> (form, typeface, colour, flags) of a shop"""
    _, forms, faces, colours, *_ = R.KINDS[kind]
    form, face, colour = pick(rng, forms), pick(rng, faces), pick(rng, colours)
    for start, (c, f, o) in R.KNOWN.items():
        if name.startswith(start) and not name[len(start):len(start) + 1].isalpha():
            colour, face, form = c, f if f is not None else face, o if o is not None else form
    if R.name_alone(name, kind):
        return R.LETTERS, R.PLAIN, pick(rng, R.ALONE_COLOURS), R.CAPS
    flags = R.CAPS if face != R.SCRIPT and rng.random() < (0.55 if len(name) < 14 else 0.35) and name not in R.KNOWN else 0
    return form, face, colour, flags


def on_plain_wall(form, colour, wall):
    """Single letters on a wall take the one of their two colours that stands out more from it; wall: how bright it is.  Where that is not enough, and for pale boards on a dark wall, the sign is a board.  -> (form, flag)"""
    if form != R.LETTERS:
        return form, 0
    first, second = (light([int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)]) for c in R.COLOURS[colour][:2])
    dark, pale = wall - min(first, second), max(first, second) - wall
    if max(dark, pale) < STANDS_OUT or pale > dark and first > second:
        return R.PANEL, 0
    return form, R.DARK if dark >= pale else 0


def shop_front(signs, wall, i0, i1, name, word, kind, rng, seed, awning=False):
    """Signs of a shop with the window axes i0 .. i1, which all carry the same shop piece at the same height; awning: the house has one there.  -> True if an awning hangs in front of it"""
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
    clothed = list(range(i0, i1 + 1)) if awning else []
    deep = {R.LIGHTBOX: 0.13, R.LETTERS: 0.04}.get(form, 0.035)
    board = dict(face=face, flags=flags, colour=colour, seed=seed)
    cloth = (up or max(wall.bottom, 0)) + AWNING["low"]

    def on_the_strip():                                             # of the awning; the board has to go above the cloth
        for i in clothed[:4]:
            signs.on_wall(wall, wall.middle(i), cloth - AWNING["valance"] / 2, 0.9 * wall.step - 0.1, AWNING["valance"] - 0.02, R.VALANCE, out=AWNING["out"] + 0.012, depth=0.01, text=text if i == clothed[0] or rng.random() < 0.6 else word or text,
                          **{**board, "colour": R.ON_CLOTH[min(int(house.awning), len(R.ON_CLOTH)) - 1]})
    strip = clothed and rng.random() < 0.7
    if strip:
        on_the_strip()
    middle, half = (wall.middle(i0) + wall.middle(i1)) / 2, (wall.middle(i1) - wall.middle(i0)) / 2 + max(-x0, x1) * kx + cover
    half = min(half, (i1 - i0 + 1) * wall.step / 2 - JOINT, middle - 0.02, wall.length - middle - 0.02)
    cloth_top = cloth + AWNING["height"] + 0.03
    above = max(up + piece[4] * kz + 0.3, z1 + 0.08, cloth_top if clothed else 0)
    if clothed and piece[0] != "shop_arch" and z1 - max(z0, cloth_top) > 0.28:
        z0 = max(z0, cloth_top)                                     # the board of the shop looks out above the cloth
    elif clothed or (piece[0] == "shop_arch" and form == R.LETTERS and i1 > i0):                # on the wall between the arches or awnings and the first floor
        strip_above = wall.strip(middle - half, middle + half, above, 0.3, up)
        if strip_above and (clothed or rng.random() < 0.8):
            low, high, behind = strip_above
            on, ink = on_plain_wall(form if form == R.PANEL or behind > FLAT[1] else R.LETTERS, colour, house.colour)
            on = R.PANEL if behind > FLAT[1] else on
            signs.on_wall(wall, middle, (low + high) / 2, 2 * half, min(high - low, 0.62), on, text=text, sub=sub, out=behind + (0.05 if on == R.PANEL else 0.09), depth=0.04 + (behind if on == R.PANEL else 0), **{**board, "flags": flags | ink})
            text = word if not clothed else text
        elif clothed and not strip:                                 # no room for the name above the cloth
            on_the_strip()
        if clothed:
            return True
    if single:
        for i in [i for i in range(i0, i1 + 1) if wall.pair[i] != 2]:
            t = text if i == (i0 + i1) // 2 - (wall.pair[(i0 + i1) // 2] == 2) else word if text != word else ""          # the name once, beside it the word of the shop or an empty board
            signs.on_wall(wall, wall.centre(i), (z0 + z1) / 2, min((x1 - x0) * kx + 2 * cover, wall.room(i) - 2 * JOINT), z1 - z0, R.WOOD if form == R.WOOD else R.LIGHTBOX if form == R.LIGHTBOX else R.PANEL, out=y + 0.02, depth=0.03, text=t, **board)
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
    h = (z1 - z0) * kz + 0.06
    z = wall.lift[a] + max((z0 + z1) / 2 * kz, DOOR_LEAF + h / 2)   # in a low storey the entrance is pressed flat, and its board would hang before the door
    signs.on_wall(wall, wall.centre(a), z, (x1 - x0) * kx + 0.1, h, R.PANEL if form == R.PANEL else R.LIGHTBOX, out=y + 0.12, depth=0.13, face=face, flags=flags, colour=colour, seed=seed, text=name or word,
                  sub=word if name and word and word.lower() not in name.lower() else "")


def visitors(place):
    """Is this a quarter of souvenir shops: the Castle, or the inner city within the small ring road?"""
    if not hasattr(visitors, "area"):
        visitors.area = shapely.union_all([q["geom"] for q in buildings_shape.quarters() if q["name"] in R.VISITED])
        shapely.prepare(visitors.area)
    return shapely.contains_xy(visitors.area, *place)


@functools.lru_cache(1)
def fine_streets():
    """Ground along the best-known streets."""
    lines = [(t["name"], p) for _, p, _, t in OSM.load("lines") if "highway" in t and t.get("name") in R.FINE_STREETS]
    if missing := set(R.FINE_STREETS) - {name for name, _ in lines}:
        raise ValueError(f"names_rules.FINE_STREETS: the map has no street called {sorted(missing)}")
    area = shapely.union_all(shapely.buffer([shapely.LineString(p) for _, p in lines], R.FINE_REACH))
    shapely.prepare(area)
    return area


def inventions(place):
    """Words for a shop at this place that the map does not know."""
    return R.VISITORS if visitors(place) else R.FINE if shapely.contains_xy(fine_streets(), *place) else R.UNMAPPED


def invented_front(signs, wall, a, b, word, kind, rng, seed, awning):
    """Board of a shop that the map does not know: a word, or an empty board in front of the coloured one of the house."""
    if word:
        shop_front(signs, wall, a, b, "", word, kind, rng, seed, awning)
        return
    if wall.cells[a][0] == "shop_arch":                             # nothing under the arch
        return
    colour = R.EMPTY[int(rng.integers(len(R.EMPTY)))]
    for i in [i for i in range(a, b + 1) if wall.pair[i] != 2]:
        x0, x1, z0, z1, y = SIGNS[wall.cells[i][0]]
        kx, kz = wall.scale(i)
        signs.on_wall(wall, wall.centre(i), wall.lift[i] + (z0 + z1) / 2 * kz, min((x1 - x0) * kx + 0.1, wall.room(i) - 2 * JOINT), (z1 - z0) * kz + 0.1, R.PANEL, out=0.02 - y, depth=0.03, colour=colour, seed=seed)


def over_the_door(signs, wall, a, width, name, word, kind, rng, seed, taken):
    """Name of a hotel, theatre ... over its door in axis a: on the front of the roof over the door, else letters or a board on the wall above, else on an awning in front of the arch.
    -> (its upper edge above floor 0, half its width, whether it is an awning)"""
    u, up = wall.centre(a), wall.lift[a]
    half = min([width / 2, 5.0, u - 0.05, wall.length - u - 0.05] + [max(abs(u - c) - d - 0.1, wall.step / 2 - JOINT) for c, d in taken])
    roof = wall.canopy(a)
    if roof:
        low, top, wide, far = roof
        form, face, colour, flags = look_of(None, name, kind, rng)
        high = max(top - low, ON_ROOF)
        signs.on_wall(wall, u, low + high / 2, 2 * wide, high, R.LIGHTBOX if form == R.LIGHTBOX else R.PANEL, face=face, flags=flags, colour=colour, seed=seed, out=far + 0.05, depth=0.05, text=name or word)
        taken.append((u, wide))
        return low + high, wide, False
    for h in (half, min(half, 1.6)):
        top = plain_front(signs, wall, u, 2 * h, name, word, kind, rng, seed, taken, up)
        if top:
            return top, h, False
    form, face, colour, flags = look_of(None, name, kind, rng)
    foot = max(up, wall.ground(u))
    top = max(min(wall.roof, up + wall.cells[a][4] * wall.scale(a)[1]), foot + CANOPY["low"] + CANOPY["least"])
    low = max(foot + CANOPY["low"], top - CANOPY["height"])
    half = min(half, wall.step / 2 + CANOPY["beside"])
    signs.on_wall(wall, u, (top + low) / 2, 2 * half, top - low, R.AWNING, out=CANOPY["out"], depth=CANOPY["out"], face=face, flags=flags, colour=colour, seed=seed, text=name or word)
    taken.append((u, half))
    return top, half, True


def plain_front(signs, wall, u, width, name, word, kind, rng, seed, taken, up=0.0):
    """Sign of a shop on a wall that has no shop window there: a board or letters above the windows; up: as in Wall.strip().  -> its upper edge above floor 0, None if there is no room"""
    form, face, colour, flags = look_of(None, name, kind, rng)
    text = name or word
    half = min(max(width, 1.6) / 2, 5.0, wall.length / 2 - 0.05)
    if half < 0.4:
        return None
    u = float(np.clip(u, half + 0.03, max(wall.length - half - 0.03, half + 0.03)))
    if any(abs(u - c) < half + d + 0.1 for c, d in taken):
        return None
    strip = wall.strip(u - half, u + half, max(wall.openings_top(u - half, u + half) + 0.1, 2.35, max(wall.ground(u - half), wall.ground(u + half)) + 2.35), 0.3, up)
    if not strip:
        return None
    low, high, behind = strip
    room = high - low
    form, ink = (R.PANEL, 0) if form == R.LETTERS and behind > FLAT[1] else on_plain_wall(form, colour, wall.house.colour)          # letters do not hang in the air
    h = min(room, 0.75, max(0.34, 0.24 * half * 2))
    big = {"theatre", "cinema", "museum", "hotel", "bath", "supermarket", "mall", "hospital", "police"}
    if kind in big:
        h = min(room, 1.1, max(h, half * 0.35))
    z = low + min((room - h) / 2, 0.5) + h / 2
    out, depth = {R.LETTERS: (0.09, 0.04), R.LIGHTBOX: (0.15, 0.15 + behind)}.get(form, (0.05, 0.05 + behind))
    signs.on_wall(wall, u, z, 2 * half, h, form, face=face, flags=flags | ink, colour=colour, seed=seed, out=out + behind, depth=depth, text=text, sub=word if name and word and rng.random() < 0.4 and word.lower() not in name.lower() else "")
    taken.append((u, half))
    return z + h / 2


def blade(signs, wall, u, name, word, kind, rng, seed, low=BLADE_LOW, alone=False):
    """Small sign at right angles to the wall, seen from both sides; low: its lower edge above the ground; alone: the shop has no other sign, so this one has to carry its name. -> False if there is no room for it"""
    _, _, faces, colours, _, icon, _ = R.KINDS[kind]
    form, face, colour, flags = look_of(None, name, kind, rng)
    u = wall.free(u, 0.12)
    low += wall.ground(u)
    room = max(wall.house.h - 0.2, low + 0.6)
    if kind == "pharmacy" and not alone:
        size = 0.62
        return signs.stand_out(wall, u, min(low + 0.4, room - size / 2), 0.12 + size / 2, size, size, R.CROSS, face=R.ICON, text="cross", colour="bank_green", seed=seed, out=0.06, depth=0.12)
    tall = kind in ("hotel", "hostel", "theatre", "cinema", "pawnbroker") and len(name) < 24 and not alone
    if alone:
        w, h, text = (0.7 if len(name) < 12 else 0.95), 0.5, name or word
    elif tall:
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
    door = next((i for i in range(wall.n) if wall.cells[i][0].startswith(DOORS) and abs(u - wall.centre(i)) < wall.cells[i][3] * wall.scale(i)[0] + w / 2 - 0.1), None)
    if door is None:
        z = signs.clear(wall, u, max(wall.bottom + 0.4, wall.ground(u)) + 1.62, w, h, wall.ground(u) + 0.9)
    else:                                                           # the pier is too narrow: over the leaf of the door
        z = signs.clear(wall, u, wall.lift[door] + DOOR_LEAF + h / 2 + 0.05, w, h, wall.lift[door] + DOOR_LEAF)
    if z is None:
        return False
    signs.on_wall(wall, u, z, w, h, R.PLATE, face=pick(rng, (R.PLAIN, R.SERIF)), text=name or word, sub=word if name and word.lower() not in name.lower() else "", colour=colour, seed=seed, out=wall.stands_out(u, w / 2) + 0.005, depth=0.02)
    return True


def on_landmark(signs, face, taken, plate, width, name, word, kind, rng, seed):
    """Sign on a landmark model: a board or letters above the ground floor where the model is flat, else a plate.  taken: the signs that hang here already, [(e, n, height, w, h)].  -> what it is, "" if there is no room"""
    here = [((np.array(q[:2]) - face.a) @ face.t, *q[2:]) for q in taken]
    text, sub = name or word, word if name and word.lower() not in name.lower() else ""
    form, typeface, colour, flags = look_of(None, name, kind, rng)
    sizes = [] if plate or kind in ON_MONUMENTS else [(w, ON_MODELS["high"]) for w in ON_MODELS["widths"] if w <= max(width, ON_MODELS["widths"][-1])]
    for w, h in sizes:
        spot = face.room(w, h, ON_MODELS["low"], ON_MODELS["top"], here)
        if spot:
            u, z, out, uneven, tone = spot
            form, ink = on_plain_wall(R.PANEL if form in (R.PLATE, R.WOOD) else form, colour, tone)
            deep = {R.LETTERS: 0.05, R.LIGHTBOX: 0.13}.get(form, 0.04)
            signs.add(face.point(u, out), face.ground + z, face.normal, w, h, form, face=typeface, colour=colour, flags=flags | ink, seed=seed, out=deep,
                      depth=min(0.4, uneven + deep), text=text, sub=sub if rng.random() < 0.4 else "")
            taken.append((*face.point(u), z, w, h))
            return "board on a landmark"
    for w, h in ((MONUMENT_PLATE,) if kind in ON_MONUMENTS and not plate else ()) + ((0.55, 0.37), (0.42, 0.29)):
        spot = face.room(w, h, 1.15, 2.0, here)
        if spot:
            u, z, out, uneven, _ = spot
            signs.add(face.point(u, out), face.ground + z, face.normal, w, h, R.PLATE, face=pick(rng, (R.PLAIN, R.SERIF)), colour=pick(rng, ("brass", "enamel_line", "steel")), seed=seed, out=0.02, depth=min(0.4, uneven + 0.02), text=text, sub=sub)
            taken.append((*face.point(u), z, w, h))
            return "plate on a landmark"
    return ""


DOORS = ("gate", "door", "box_entrance")                           # beginnings of the names of the pieces of doors


def beside_door(signs, wall, a, name, word, kind, rng, seed):
    """Plate on the wall beside the door in axis a, on its left or on its right, whichever has room.  -> False if there is none"""
    side = wall.cells[a][3] * wall.scale(a)[0] + GATE_SURROUND[0] + 0.3
    return any(small_plate(signs, wall, wall.centre(a) + s * side, name, word, kind, rng, seed) for s in ((1, -1) if rng.random() < 0.5 else (-1, 1)))


def own_signs(signs, wall, place):
    """What places_own.json hangs on the front of a place, and nothing else."""
    for q in place["signs"]:
        u = wall.middle(q["axis"]) + q["x"]
        deep = {"out": q["out"], "depth": q["out"]} if "out" in q else {}
        signs.on_wall(wall, u, wall.ground(u) + q["z"], q["w"], q["h"], R.FORM_OF[q["form"]], face=R.SERIF, colour=q["colour"], text=q["text"], sub=q.get("sub", ""), third=q.get("third", ""), **deep)


def landmark_signs(signs, region):
    """What places_own.json hangs on the landmarks of this region.  -> number of signs"""
    n = 0
    for model, q in O.on_models():
        place = json.loads((common.DATA / "landmarks" / f"{model}.json").read_text())["place"]
        t, r, (x, y, z) = np.radians(place["yaw"]), np.radians(q["yaw"]), q["at"]
        at = np.array([place["x"] + x * np.cos(t) - y * np.sin(t), -place["z"] + x * np.sin(t) + y * np.cos(t)])
        if tuple(np.floor(at / P.REGION).astype(int)) != tuple(region):
            continue
        looks, w, h, single = np.array([np.sin(r) * np.cos(t) + np.cos(r) * np.sin(t), np.sin(r) * np.sin(t) - np.cos(r) * np.cos(t)]), q["w"], q["h"], q["form"] == "letters"
        if single:                                                  # the board that names_text.js puts round letters of this height
            h = h / CAPITALS
            w += 2 * (0.1 + 0.12 * h)
        signs.add(at, place["y"] + z, looks, w, h, R.FORM_OF[q["form"]], face=R.FACES.index(q.get("face", "plain")), text=q["text"], sub=q.get("sub", ""), third=q.get("third", ""), colour=q["colour"],
                  seed=O.SEEDS[q.get("light", "letters")], out=q.get("depth", 0.04), depth=q.get("depth", 0.04), sky=255 if z > HIGH_UP else None)
        n += 1
    return n


def landmark_signs(signs, region):
    """What places_own.json hangs on the landmarks of this region.  -> number of signs"""
    n = 0
    for model, q in O.on_models():
        place = json.loads((common.DATA / "landmarks" / f"{model}.json").read_text())["place"]
        t, r, (x, y, z) = np.radians(place["yaw"]), np.radians(q["yaw"]), q["at"]
        at = np.array([place["x"] + x * np.cos(t) - y * np.sin(t), -place["z"] + x * np.sin(t) + y * np.cos(t)])
        if tuple(np.floor(at / P.REGION).astype(int)) != tuple(region):
            continue
        looks, w, h, single = np.array([np.sin(r) * np.cos(t) + np.cos(r) * np.sin(t), np.sin(r) * np.sin(t) - np.cos(r) * np.cos(t)]), q["w"], q["h"], q["form"] == "letters"
        if single:                                                  # the board that names_text.js puts round letters of this height
            h = h / CAPITALS
            w += 2 * (0.1 + 0.12 * h)
        signs.add(at, place["y"] + z, looks, w, h, R.FORM_OF[q["form"]], face=R.FACES.index(q.get("face", "plain")), text=q["text"], sub=q.get("sub", ""), third=q.get("third", ""), colour=q["colour"],
                  seed=O.SEEDS[q.get("light", "letters")], out=q.get("depth", 0.04), depth=q.get("depth", 0.04), sky=255 if z > HIGH_UP else None)
        n += 1
    return n


def landmark_signs(signs, region):
    """What places_own.json hangs on the landmarks of this region.  -> number of signs"""
    n = 0
    for model, q in O.on_models():
        place = json.loads((common.DATA / "landmarks" / f"{model}.json").read_text())["place"]
        t, r, (x, y, z) = np.radians(place["yaw"]), np.radians(q["yaw"]), q["at"]
        at = np.array([place["x"] + x * np.cos(t) - y * np.sin(t), -place["z"] + x * np.sin(t) + y * np.cos(t)])
        if tuple(np.floor(at / P.REGION).astype(int)) != tuple(region):
            continue
        looks, w, h, single = np.array([np.sin(r) * np.cos(t) + np.cos(r) * np.sin(t), np.sin(r) * np.sin(t) - np.cos(r) * np.cos(t)]), q["w"], q["h"], q["form"] == "letters"
        if single:                                                  # the board that names_text.js puts round letters of this height
            h = h / CAPITALS
            w += 2 * (0.1 + 0.12 * h)
        signs.add(at, place["y"] + z, looks, w, h, R.FORM_OF[q["form"]], face=R.FACES.index(q.get("face", "plain")), text=q["text"], sub=q.get("sub", ""), third=q.get("third", ""), colour=q["colour"],
                  seed=O.SEEDS[q.get("light", "letters")], out=q.get("depth", 0.04), depth=q.get("depth", 0.04), sky=255 if z > HIGH_UP else None)
        n += 1
    return n


def landmark_signs(signs, region):
    """What places_own.json hangs on the landmarks of this region.  -> number of signs"""
    n = 0
    for model, q in O.on_models():
        place = json.loads((common.DATA / "landmarks" / f"{model}.json").read_text())["place"]
        t, r, (x, y, z) = np.radians(place["yaw"]), np.radians(q["yaw"]), q["at"]
        at = np.array([place["x"] + x * np.cos(t) - y * np.sin(t), -place["z"] + x * np.sin(t) + y * np.cos(t)])
        if tuple(np.floor(at / P.REGION).astype(int)) != tuple(region):
            continue
        looks, w, h, single = np.array([np.sin(r) * np.cos(t) + np.cos(r) * np.sin(t), np.sin(r) * np.sin(t) - np.cos(r) * np.cos(t)]), q["w"], q["h"], q["form"] == "letters"
        if single:                                                  # the board that names_text.js puts round letters of this height
            h = h / CAPITALS
            w += 2 * (0.1 + 0.12 * h)
        signs.add(at, place["y"] + z, looks, w, h, R.FORM_OF[q["form"]], face=R.FACES.index(q.get("face", "plain")), text=q["text"], sub=q.get("sub", ""), third=q.get("third", ""), colour=q["colour"],
                  seed=O.SEEDS[q.get("light", "letters")], out=q.get("depth", 0.04), depth=q.get("depth", 0.04), sky=255 if z > HIGH_UP else None)
        n += 1
    return n


def shops(signs, region, walls, mine, surface, fronts):
    """Signs of all shops.  mine: rows of the shops of the map in this region; fronts: what pack_shops.py has decided (names_walls.read_fronts)"""
    s, kinds, texts = objects()["shop"], code("shop"), shop_names()
    by_wall, own, count, wild, models = collections.defaultdict(list), {}, collections.Counter(), 0, collections.defaultdict(list)
    for k in mine:
        if not R.KINDS[kinds[s["kind"][k]]][1]:
            continue
        if L.of(s["building"][k]):
            models[L.of(s["building"][k])].append(k)
            continue
        w = wall_at(walls, s["building"][k], s["e"][k], s["n"][k], s["dir"][k])
        i = None if w is None else region.wall(walls[s["building"][k]][w[0]])
        if i is None:
            wild += 1
            continue
        if O.place(s["osm"][k]):
            own[k] = i
            continue
        u0, u1 = np.clip(w[1] + np.array([s["from_"][k], s["to"][k]], float) - s["along"][k], 0, w[2])          # where it is after the map
        by_wall[i].append((float(u0), float(u1), k))
    table = collections.defaultdict(list)
    for (i, axes, what), k, word, kind in zip(fronts["sf"].astype(np.int64) & 65535, fronts["shop"], fronts["word"], fronts["kind"]):
        table[int(i)].append((int(axes) & 255, (int(axes) & 255) + (int(axes) >> 8), int(what) >> 8, int(k), str(word), str(kind)))
    houses = {region.home(i) for i in by_wall}
    walls_ = {i: Wall(region, i) for i in range(len(region.wl)) if i in by_wall or i in table or (region.home(i) in houses and region.cells[i, 0])}
    region.level(list(walls_.values()), surface)
    doors = collections.defaultdict(list)                           # house -> [(wall, axis)]
    for i, wall in walls_.items():
        if wall.bottom < 1:
            doors[region.home(i)] += [(i, a) for a in range(wall.n) if wall.cells[a][0].startswith(DOORS)]
    upstairs, later = [], []
    for i in sorted(walls_):
        wall, group, taken = walls_[i], sorted(by_wall.get(i, [])), []
        placed = {k: (a, b, flags) for a, b, flags, k, _, _ in table[i] if k >= 0}
        for a, b, flags, k, word, kind in table[i]:
            awning = bool(flags & AWNED)
            if flags & GATE and k < 0 or k in own:
                continue
            if not flags & GATE:
                if wall.cells[a][0] not in SIGNS:
                    raise RuntimeError(f"wall {i} of region {region.r}: a shop stands in axis {a}, where layout.js draws {wall.cells[a][0]}")
                taken.append(((wall.middle(a) + wall.middle(b)) / 2, (b - a + 1) * wall.step / 2))
            if k < 0:
                rng = dice("invented", round(float(wall.a[0])), round(float(wall.a[1])), a)
                invented_front(signs, wall, a, b, word, kind, rng, int(rng.integers(256)), awning)
                count["invented"] += 1
        order = sorted(group, key=lambda x: (x[2] not in placed, -int(s["importance"][x[2]])))
        for u0, u1, k in order:
            kind, (name, word) = kinds[s["kind"][k]], texts[k]
            if not name and not word:
                continue
            alone = R.name_alone(name, kind)
            if alone:
                word = ""
            rng, seed = dice(name, round(float(s["e"][k])), round(float(s["n"][k]))), int(zlib.crc32(f"{name}{k}".encode()))
            here = [a for j, a in doors[region.home(i)] if j == i]
            at = (u0 + u1) / 2 if u1 - u0 < 1 or not here else wall.middle(min(here, key=lambda a: abs(wall.middle(a) - (u0 + u1) / 2)))          # of a whole house: its door
            if s["plate"][k] or R.KINDS[kind][1] == R._plate:
                if s["floor"][k] >= 1:
                    upstairs.append((i, at, k, name, word, kind, rng, seed))
                else:
                    later.append((i, at, k, name, word, kind, rng, seed))
                continue
            cloth, edge, low = False, at, BLADE_LOW
            if k in placed:
                a, b, flags = placed[k]
                if flags & GATE and wall.cells[a][0] == HALL[0]:
                    hall_front(signs, wall, a, name, word, kind, rng, seed)
                    count["hall"] += 1
                    continue
                left = rng.random() < 0.5
                if flags & GATE:
                    top, half, cloth = over_the_door(signs, wall, a, float(s["width"][k]), name, word, kind, rng, seed, taken)
                    count["over the door, on an awning" if cloth else "over the door"] += 1
                    edge = wall.middle(a) + (-half if left else half)
                    low = max(top + 0.1 - wall.ground(edge), BLADE_LOW)          # not before the name
                else:
                    cloth = shop_front(signs, wall, a, b, name, word, kind, rng, seed, bool(flags & AWNED))
                    count["shop window"] += 1
                    edge = wall.pier + (a if left else b + 1) * wall.step
            elif plain_front(signs, wall, at, float(s["width"][k]), name, word, kind, rng, seed, taken):
                count["wall"] += 1
                edge = at + min(max(s["width"][k], 1.6) / 2, 5.0)
            else:
                if blade(signs, wall, at, name, word, kind, rng, seed, alone=True):
                    count["sign at right angles only"] += 1
                else:
                    later.append((i, at, k, name, word, kind, rng, seed))
                continue
            if rng.random() < R.KINDS[kind][4] and (not cloth or kind == "pharmacy") and not alone:
                blade(signs, wall, edge, name, word, kind, rng, seed, low=low if not cloth else 3.6)
    for k, i in own.items():
        own_signs(signs, walls_[i], O.place(s["osm"][k]))
        count["place of its own"] += 1
    for i, at, k, name, word, kind, rng, seed in later:
        count["plate" if small_plate(signs, walls_[i], at, name, word, kind, rng, seed) else "no room"] += 1
    for i, at, k, name, word, kind, rng, seed in upstairs:          # beside the nearest door of the house
        q = walls_[i].point(at)
        near = sorted(doors[region.home(i)], key=lambda x: np.hypot(*(walls_[x[0]].point(walls_[x[0]].middle(x[1])) - q)))
        if any(beside_door(signs, walls_[j], a, name, word, kind, rng, seed) for j, a in near[:2]):
            count["plate at the door"] += 1
        else:
            count["plate" if small_plate(signs, walls_[i], at, name, word, kind, rng, seed) else "no room"] += 1
    for name_, ks in sorted(models.items()):                        # houses for which a landmark model stands
        taken = []
        for k in sorted(ks, key=lambda k: -int(s["importance"][k])):
            kind, (name, word), e, n, r = kinds[s["kind"][k]], texts[k], float(s["e"][k]), float(s["n"][k]), np.radians(float(s["dir"][k]))
            ground = float(grounds([(e + 1.5 * np.sin(r), n + 1.5 * np.cos(r))], surface)[0])
            if O.signed(s["osm"][k]):
                count["in the table of the landmarks"] += 1
            elif name in R.CARVED:
                count["letters of the landmark itself"] += 1
            elif name or word:
                plate = bool(s["plate"][k]) or R.KINDS[kind][1] == R._plate or s["floor"][k] != 0
                count[on_landmark(signs, L.Face(s["building"][k], e, n, float(s["dir"][k]), ground), taken, plate, float(s["width"][k]), name, word, kind, dice(name, round(e), round(n)), int(zlib.crc32(f"{name}{k}".encode())))
                      or "no wall on a landmark"] += 1
    return count, wild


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


def shops_check():
    """A number that changes with the shops of objects.pkl: pack_shops.py writes it, else signs would hang over wrong fronts without a sign of it."""
    s = objects()["shop"]
    return zlib.crc32(json.dumps([len(s), s["osm"].tolist(), s["name"].tolist()]).encode() + b"".join(s[a].tobytes() for a in ("e", "n", "kind", "width", "from_", "to")))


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
        fronts, surface = read_fronts(r), Surface(*r)
        if fronts["check"][0] != shops_check():
            raise RuntimeError(f"the shop fronts of region {r} belong to other objects: run  python pack_shops.py")
        region = Region(r, fronts["sf"])
        signs = Signs(region)
        shop_count, wild = shops(signs, region, walls, here("shop", home), surface, fronts)
        free = here("nameplate", place)
        plates = street_plates(signs, region, walls, here("nameplate", home), free[o["nameplate"]["mount"][free] > 0], surface)
        numbers, lost = house_numbers(signs, region, walls, here("address", home), surface)
        poles = stops(signs, region, here("stop", place), surface)
        on_models = landmark_signs(signs, r)
        a = signs.packed()
        np.savez(out / f"r_{r[0]}_{r[1]}.npz", nm=a, nc=np.array([check()], np.uint32))
        print(f"names {r[0]},{r[1]}: {len(a)} signs, {len(container.gzip.compress(container._delta(a, True))) / 1e3 if len(a) else 0:.0f} KB; shops {dict(shop_count)}, {wild} without a wall; street names {dict(plates)}; {numbers} house numbers, {lost} without a wall; {poles} stops, {on_models} letters and signs on landmarks", flush=True)


if __name__ == "__main__":
    main()
