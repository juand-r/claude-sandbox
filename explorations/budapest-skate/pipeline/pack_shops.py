"""Stage 2, shop fronts: which window axes of the ground floors belong to which shop, what it sells, and where the doors of the houses are.

    python pack_shops.py [k/n]            BUILD/pack/shops/r_<rx>_<rn>.npz for all regions; after pack_buildings.py and pack_ground.py (heights of the pavements)

This is decided once, here, and read by everybody: web/src/world/facade/layout.js (pieces of the walls, awnings, light on the pavement), the wall shader (the room behind the glass) and pack_names.py (signs).
On each wall, in this order:
  0. places with fronts of their own (places_own.json): the axes that the table says
  1. the doors of the houses that the map knows, and those of hotels, theatres and other houses that one enters through the main door, at their place
  2. the shops of the map: each as wide as its kind and its neighbours allow, its middle at most about 3 m from its true place; one for which there is no room does without a window and gets only a sign (place())
  3. where the map knows no door: the door of the house, at the free axis nearest to its place by rule (gateAxis in layout.js)
  4. invented shops in the free axes of shopping streets, up to the share of the house (shopShare in facade_rules.py), with a word of names_rules.py and a trade that fits it; the rest are windows

Array "sf", three numbers of 16 bits for each front, sorted by wall and axis: wall | first axis + (axes - 1) << 8 | trade + flags << 8 (FRONT in layout.js, trades.js).
BUILD/shop_fronts/r_<rx>_<rn>.npz: the same with the shop of the map or the invented word of each front, for pack_names.py (names_walls.read_fronts).
"""
import collections
import functools
import json
import re
import subprocess
import sys

import numpy as np

import facade_table as T
import names_rules as R
import names_walls as W
import objects_places as S
import pack_names as N
import packlib as P
import places_own as O
from facade_designs import GATE_HERE, SECOND_HERE, SHOP_HERE
from modules.ground import SIGNS
from names_walls import AWNED, CLOSED, GATE, OLD, SECOND, WIDEST
from surface import Surface

# Costs of a place for a shop, in metres.  A shift counts as it is up to NEAR, and what goes beyond it STEEP times more; nothing is moved farther than FAR.  A shop without a window is the dearest thing: its neighbours rather make room.
NEAR, STEEP, FAR, NO_WINDOW = 1.5, 3.0, 2.9, 12.0
NARROWER = 3.2                                                      # times the missing share of the usual width of its kind: half of it is a little dearer than a shift by NEAR
CENTRED = 0.02                                                      # for each metre from the middle of an outline: it decides only where everything else is equal
OWN_DOOR = 1.6                                                      # metres: an entrance of the map this near to a shop, in a house with other doors, is that of the shop
SLOPE_ROOM = (-0.5, 0.6)                                            # metres that the pavement at the ends of a front may lie below and above its foot
GROWN = 1.2                                                         # metres that the middle of a shop may move when it takes a single free axis beside it
SECOND_SHARE, AWNING_SHARE = 0.35, 0.6                               # of the shops: with the second front of a house that has two; with an awning, in houses that have some, of kinds that use them
SHOPS_IN_ROW = (2, 3)                                               # axes of an invented shop
AS = {"": "vacant", "bath": "hotel", "hall": "hotel"}                # kinds that have no trade: the door of a house; behind the glass door of a bath, or of a hall of which the map says nothing, lies a lobby
WINDOWLESS = {"church"}                                             # kinds without any sign
OVER_THE_DOOR = {"hotel", "hostel", "theatre", "cinema", "museum", "library", "bath", "hospital", "police", "mall"}      # their name hangs over the door and not over a shop window
WHOLE_HOUSES = OVER_THE_DOOR - {"hostel", "mall"} | {"school", "kindergarten", "university", "government", "embassy"}        # they fill their house: no invented shops beside them
OLD_KIND = re.compile(r"étkezd[eé]|vendéglő|söröző|borozó|presszó|csárd[aá]|kocsm[aá]|falatozó|kifőzd[eé]", re.I)      # shops of the old kind, for the rooms behind the glass
FANCY = "shop_wood"                                                  # carved front of wood: not for the shops of the old kind, which use the openings of the house as they are (docs/STREET.md)
HALL = N.HALL[0]                                                    # houses with this door are halls: each shop in them has an entrance of its own, with its name on the board above it


@functools.lru_cache(1)
def trades():
    """name of a trade -> the kinds of places that belong to it, in the order of their numbers (web/src/world/facade/trades.js)"""
    out = subprocess.run(["node", "--input-type=module", "-e", f"import {{ TRADES }} from '{(W.HERE.parent / 'web/src/world/facade/trades.js').as_uri()}'; console.log(JSON.stringify(TRADES))"],
                         capture_output=True, check=True, text=True)
    return json.loads(out.stdout)


@functools.lru_cache(1)
def trade_of():
    """kind of a place -> number of its trade"""
    return {kind: k for k, kinds in enumerate(trades().values()) for kind in kinds}


def bare(text):
    """Letters and digits in small letters, one blank between words and at both ends"""
    return f" {' '.join(re.findall(r'[^\W_]+', text.lower()))} "


@functools.lru_cache(None)
def invented_words():
    return {word: bare(word) for choice in (R.UNMAPPED, R.VISITORS, R.FINE) for (word, _), _ in choice if word}


def said(name):
    """The words of the invented shops that stand in the name of a real one: no invented ÉTKEZDE beside Kádár étkezde"""
    text = bare(name)
    return [word for word, plain in invented_words().items() if plain in text]


class Front:
    """Axes first .. last of a wall.  shop: row in objects.pkl, -1 for an invented one with a word and a kind, and for the door of a house (kind ""); own: name of its trade if places_own.json gives it a room of its own"""
    def __init__(self, first, count, shop=-1, kind="", word="", flags=0, own=""):
        self.first, self.count, self.shop, self.kind, self.word, self.flags, self.own = first, count, shop, kind, word, flags, own

    @property
    def trade(self):
        return list(trades()).index(self.own) if self.own else trade_of()[AS.get(self.kind, self.kind)]

    @property
    def last(self):
        return self.first + self.count - 1

    def middle(self, wall):
        return (wall.middle(self.first) + wall.middle(self.last)) / 2


class Place:
    """A shop of the map on a wall: between u0 and u1 metres from its start (equal for a point), as many axes as it would like."""
    def __init__(self, row, u0, u1, kind, width, step):
        self.row, self.u0, self.u1, self.kind = row, u0, u1, kind
        self.want = int(np.clip(round(width / step), 1, WIDEST)) if step else 1

    def away(self, u, ends=(0.0, np.inf)):
        """Metres from the place to the middle u of a front.  ends: as ends(); a shop at the corner of the house has its front beginning there, that does not count as moved."""
        least, most = ends
        return max(min(max(self.u0, least), most) - u, u - max(min(self.u1, most), least), 0.0)

    @property
    def middle(self):
        return (self.u0 + self.u1) / 2


def ends(wall, count):
    """Middles of the first and of the last front of so many axes that a wall has room for."""
    half = (count - 1) * wall.step / 2
    return wall.middle(0) + half, wall.middle(wall.n - 1) - half


class Ground:
    """What the ground floor of a wall allows."""
    def __init__(self, wall):
        house, self.wall = wall.house, wall
        piece = lambda name: W.pieces()[int(W.field(house.row, name))][0]
        self.shop, self.second, self.shut, self.door = (piece(n) for n in ("shop", "shopB", "shut", "door"))
        self.hall = self.door == HALL
        seen = wall.bottom <= 0.5 and house.h <= wall.top + 0.35    # as `hidden` in choose() of layout.js
        self.windows = seen and wall.n > 0 and bool(int(W.field(house.row, "flags")) & T.FLAG_SHOPS) and (self.shop in SIGNS or self.hall)
        self.doors = seen and wall.n > 0 and self.door != "plain"
        slope = int(wall.region.wl[wall.i, 8])
        signed = lambda v: ((v & 255) + 128) % 256 - 128
        ends = [signed(slope) * W.LIFT_UNIT, signed(slope >> 8) * W.LIFT_UNIT] if slope and wall.kind in (W.STREET_WALL, W.OPEN) else None          # slopeOf() and slopes() in layout.js
        self.before = (lambda u: ends[0] + (ends[1] - ends[0]) * u / wall.length) if ends else (lambda u: 0.0)
        self.free = np.ones(wall.n, bool)
        self.kinds = None                                           # of a designed front: which axes have the second kind of shop front

    def lift(self, u):
        """How far a front with this middle is moved to stand on the ground, None if there is no room for it: as lift() in layout.js."""
        g, house, wall = self.before(u), self.wall.house, self.wall
        if abs(g) < 0.25:
            return 0.0
        return round(g / W.LIFT_UNIT) * W.LIFT_UNIT if g + 0.9 * house.h < wall.top + 0.35 and g > wall.bottom - 0.6 else None

    def carries(self, first, count):
        """Can a shop stand here: are the axes free, and can one enter it from the pavement all along?"""
        if not self.free[first:first + count].all() or self.wall.pair[first] == 2 or self.wall.pair[first + count - 1] == 1 or self.kinds is not None and len(set(self.kinds[first:first + count])) > 1:
            return False
        wall, a, b = self.wall, first, first + count - 1
        up = self.lift((wall.middle(a) + wall.middle(b)) / 2)
        if up is None:
            return False
        name = self.shop if self.shop in SIGNS else HALL
        z = SIGNS[name][2] if name in SIGNS else N.HALL[1][2]
        kz = wall.house.h / next(p[2] for p in W.pieces().values() if p[0] == name)
        here = [wall.ground(wall.middle(i)) for i in range(a, b + 1)]
        return all(SLOPE_ROOM[0] < g - up < SLOPE_ROOM[1] for g in here) and N.HEADROOM < up + z * kz - max(here) and up + z * kz - min(here) < N.UP_THE_HILL


def place(ground, places, widest=WIDEST):
    """Gives the shops of a wall their axes: the cheapest way to put them side by side in the order of their places.  -> [Front]; shops that find no room are left out."""
    wall, n = ground.wall, ground.wall.n
    places = sorted(places, key=lambda p: p.middle)
    fits = functools.lru_cache(None)(ground.carries)
    best, how = np.zeros((len(places) + 1, n + 1)), {}               # best[k, a]: cost of the shops k .. when the axes from a on are free
    for k in range(len(places) - 1, -1, -1):
        p = places[k]
        best[k, n] = best[k + 1, n] + NO_WINDOW
        near = int(np.ceil(FAR / wall.step)) + widest
        for a in range(n - 1, -1, -1):
            cost, move = best[k, a + 1], ("later", 0)                # not in this axis
            if best[k + 1, a] + NO_WINDOW < cost:
                cost, move = best[k + 1, a] + NO_WINDOW, ("none", 0)
            if p.u0 - near * wall.step < wall.middle(a) < p.u1 + near * wall.step:
                for c in range(1, min(widest, n - a, p.want) + 1):
                    d = p.away((wall.middle(a) + wall.middle(a + c - 1)) / 2, ends(wall, c))
                    here = d + STEEP * max(0.0, d - NEAR) + NARROWER * (p.want - c) / p.want + CENTRED * abs((wall.middle(a) + wall.middle(a + c - 1)) / 2 - p.middle)
                    if d <= FAR and here + best[k + 1, a + c] < cost and fits(a, c):
                        cost, move = here + best[k + 1, a + c], ("here", c)
            best[k, a], how[k, a] = cost, move
    out, k, a = [], 0, 0
    while k < len(places) and a < n:
        what, c = how[k, a]
        if what == "later":
            a += 1
        elif what == "none":
            k += 1
        else:
            out.append(Front(a, c, places[k].row, places[k].kind))
            k, a = k + 1, a + c
    return out


def nearest_free(ground, axis):
    """The free axis nearest to this one, None if there is none."""
    free = np.flatnonzero(ground.free)
    return int(free[np.abs(free - axis).argmin()]) if len(free) else None


def runs(free):
    """Free axes side by side: [(first, how many)]"""
    edge = np.flatnonzero(np.diff(np.concatenate([[0], free.astype(int), [0]])))
    return [(int(a), int(b - a)) for a, b in zip(edge[::2], edge[1::2])]


def invent(ground, fronts, places, share, rng, choice, used):
    """Fills free axes with invented shops until this share of the wall belongs to shops."""
    wall, n = ground.wall, ground.wall.n
    need = 2 * max(1, round(share * -(-n // 2))) - sum(f.count for f in fronts if not f.flags & GATE)
    of = {p.row: p for p in places}
    parts = []
    for a, k in runs(ground.free):
        if k == 1 and need > 0:                                     # one window between two shops: the shop beside it is larger than we thought
            for f in fronts:
                if f.shop >= 0 and not f.flags & GATE and f.count < WIDEST and a in (f.first - 1, f.last + 1):
                    first = min(f.first, a)
                    if of[f.shop].away((wall.middle(first) + wall.middle(first + f.count)) / 2) <= GROWN:
                        was, ground.free[f.first:f.last + 1] = ground.free.copy(), True
                        if ground.carries(first, f.count + 1):
                            f.first, f.count = first, f.count + 1
                            ground.free[f.first:f.last + 1] = False
                            break
                        ground.free = was
            else:
                parts.append((a, 1))
                continue
            need -= 1
            continue
        while k:
            c = SHOPS_IN_ROW[1] if k == 3 else min(k, SHOPS_IN_ROW[0])
            parts.append((a, c))
            a, k = a + c, k - c
    for j in rng.permutation(len(parts)):
        a, c = parts[j]
        if need <= 0:
            break
        while c and not ground.carries(a, c):
            c -= 1
        if not c:
            continue
        here = wall.point((wall.middle(a) + wall.middle(a + c - 1)) / 2)
        for _ in range(12):                                         # the same word does not stand twice in a street
            word, kind = N.pick(rng, choice)
            if not word or all(np.hypot(*(here - q)) > N.WORD_AGAIN for q in used[word]):
                break
        else:
            word, kind = "", "vacant"
        used[word].append(here)
        fronts.append(Front(a, c, -1, kind, word))
        ground.free[a:a + c] = False
        need -= c


def dress(ground, f, name, rng):
    """Shutter, second front and awning of a shop, and whether it is one of the old kind."""
    wall = ground.wall
    if f.kind == "vacant" and ground.shut != "plain":
        f.flags |= CLOSED
        return
    if ground.kinds is not None:
        f.flags |= SECOND * bool(ground.kinds[f.first])
    elif ground.second != "plain" and (ground.shop == FANCY if OLD_KIND.search(name) and FANCY in (ground.shop, ground.second) else rng.random() < SECOND_SHARE):
        f.flags |= SECOND
    if wall.house.awning and wall.kind == W.STREET_WALL and wall.bottom < 1 and wall.house.h >= N.AWNING["low"] + N.AWNING["height"] and R.KINDS[f.kind][6] > 0 and rng.random() < AWNING_SHARE:
        f.flags |= AWNED
    if OLD_KIND.search(name):
        f.flags |= OLD


def doors_of(walls):
    """Doors of the houses that the map knows: (house, wall of walls.pkl) -> [(metres from its start, is it a main door)]"""
    d, out = N.objects()["door"], collections.defaultdict(list)
    for k in np.flatnonzero(d["kind"] <= 1):
        w = W.wall_at(walls, d["building"][k], d["e"][k], d["n"][k], d["dir"][k])
        if w:
            out[d["building"][k], w[0]].append((w[1], d["kind"][k] == 0))
    return out


def designed(ground, plan, named, fronts):
    """Leaves only the designed shop windows of a wall free and sets its gates; each place with a door of its own (named: hotels, theatres ...) gets the gate nearest to it.  -> has it a gate?"""
    ground.free &= (plan == SHOP_HERE) | (plan == SECOND_HERE)
    ground.kinds = plan == SECOND_HERE
    at, who = np.flatnonzero((plan == GATE_HERE) & (ground.wall.pair != 2)), {}
    for u0, u1, k, kind in named if len(at) else []:
        who.setdefault(int(at[np.abs([ground.wall.centre(a) - (u0 + u1) / 2 for a in at]).argmin()]), (k, kind))
    fronts += [Front(int(a), 2 if ground.wall.pair[a] else 1, *who.get(int(a), (-1, "")), flags=GATE) for a in at]
    return len(at) > 0


def region_fronts(r, walls, doors, mine):
    """-> {wall of the region: [Front]}, counts.  mine: rows of the shops whose house belongs to the region"""
    s, kinds, texts = N.objects()["shop"], N.code("shop"), N.shop_names()
    region, surface, count = W.Region(r), Surface(*r), collections.Counter()
    here, gates, by_house, own, whole = *(collections.defaultdict(list) for _ in range(4)), set()
    for k in mine:
        kind, w = kinds[s["kind"][k]], W.wall_at(walls, s["building"][k], s["e"][k], s["n"][k], s["dir"][k])
        i = None if w is None else region.wall(walls[s["building"][k]][w[0]])
        if i is None or s["floor"][k] or kind in WINDOWLESS:
            continue
        if O.place(s["osm"][k]):
            own[i].append(k)
            continue
        if kind in WHOLE_HOUSES or s["osm"][k] in S.ALONE:
            whole.add(region.home(i))
        u0, u1 = np.clip(w[1] + np.array([s["from_"][k], s["to"][k]], float) - s["along"][k], 0, w[2])
        if kind in OVER_THE_DOOR and not s["plate"][k]:
            gates[i].append((u0, u1, k, kind))
        elif not s["plate"][k] and R.KINDS[kind][1] != R._plate:
            here[i].append((u0, u1, k, kind))
    wall_of = {i: W.Wall(region, i) for i in range(len(region.wl)) if region.cells[i, 0]}
    region.level([w for i, w in wall_of.items() if i in here or i in own or w.kind == W.STREET_WALL and int(W.field(w.house.row, "flags")) & T.FLAG_SHOPS], surface)
    main = {}
    for i, wall in wall_of.items():
        by_house[region.home(i)].append(i)
        if wall.gate != W.NO_GATE:
            main[region.home(i)] = i
    known = collections.defaultdict(list)
    for (house, k), ds in doors.items():
        w = walls[house][k]
        i = region.wall(w)
        if i is not None and i in wall_of and wall_of[i].kind != W.YARD:
            known[i] += ds
    out, used = collections.defaultdict(list), collections.defaultdict(list)
    for i, xs in here.items():
        for u0, u1, k, kind in xs:
            used[texts[k][1]].append(wall_of[i].point((u0 + u1) / 2) if i in wall_of else np.zeros(2))
    for k in mine:
        for word in said(s["name"][k]):
            used[word].append(np.array([s["e"][k], s["n"][k]]))
    for house, mine_ in by_house.items():
        grounds, told = {i: Ground(wall_of[i]) for i in mine_}, False
        for i in mine_:                                             # fronts that somebody designed (facade_designs.py): shops and gates stand where he saw them
            if i in region.plans:
                told |= designed(grounds[i], region.plans[i], gates[i], out[i])
        entrances = sum(len(known[i]) for i in mine_)
        for i in mine_:                                             # 0. places with fronts of their own
            for k in own[i]:
                for q in O.place(s["osm"][k])["fronts"]:
                    axes = slice(q["axis"], q["axis"] + q.get("axes", 1))
                    if axes.stop > wall_of[i].n or not grounds[i].free[axes].all():
                        raise ValueError(f"{O.FILE.name}: {texts[k][0]} wants axis {axes.start} of a wall with {wall_of[i].n} axes, or somebody else has it")
                    out[i].append(Front(axes.start, axes.stop - axes.start, k, kinds[s["kind"][k]], flags=SECOND * bool(q.get("second")), own=q["trade"]))
                    grounds[i].free[axes] = False
                count["place of its own"] += 1
        for i in mine_:                                             # 1. doors of the map, and hotels, theatres ...
            g, wall = grounds[i], wall_of[i]
            if not g.doors or i in region.plans:
                continue
            wish = [] if g.hall else [(u, main_, -1, "") for u, main_ in known[i] if main_ or entrances == 1 or not any(abs(u - (a + b) / 2) < OWN_DOOR for a, b, *_ in here[i])]
            wish += [((u0 + u1) / 2, True, k, kind) for u0, u1, k, kind in gates[i]]
            for u, _, k, kind in sorted(wish, key=lambda x: (x[2] < 0, not x[1])):          # hotels first: they have a name, then main doors
                a = wall.axis(u)
                have = next((f for f in out[i] if f.first == a), None)
                if have is None and g.free[a]:
                    out[i].append(Front(a, 1, k, kind, flags=GATE))
                    g.free[a] = False
                    count["door of the map" if k < 0 else "door with a name"] += 1
                    told = True
        for i in mine_:                                             # 2. the shops of the map
            g, wall = grounds[i], wall_of[i]
            if g.hall:                                              # the shop has the door that the map knows in its outline
                at = lambda u0, u1: next(([u, u] for u, _ in sorted(known[i], key=lambda d: not d[1]) if u0 - OWN_DOOR < u < u1 + OWN_DOOR), [u0, u1])
                here[i] = [(*at(u0, u1), k, kind) for u0, u1, k, kind in here[i]]
            places = [Place(k, u0, u1, kind, float(s["width"][k]), wall.step) for u0, u1, k, kind in here[i]]
            if g.windows and places:
                got = place(g, places, 1 if g.hall else WIDEST)
                for f in got:
                    f.flags |= GATE if g.hall else 0
                    told |= g.hall
                    g.free[f.first:f.last + 1] = False
                out[i] += got
                count["shop of the map"] += len(got)
                count["without a window"] += len(places) - len(got)
            else:
                count["house without shop windows"] += len(places)
            for u, _ in known[i] if g.hall and g.doors else []:     # its other doors
                a = wall.axis(u)
                if g.free[a]:
                    out[i].append(Front(a, 1, kind="hall", flags=GATE))
                    g.free[a], told = False, True
        i = main.get(house)
        if i is not None and not told and grounds[i].doors:         # 3. the door of the house
            g, wall = grounds[i], wall_of[i]
            a = nearest_free(g, wall.gate)
            if a is None:                                           # everything is taken by shops: the widest one makes room
                f = max(out[i], key=lambda f: f.count)
                if f.count > 1:
                    a = f.first if abs(f.first - wall.gate) < abs(f.last - wall.gate) else f.last
                    f.first, f.count = f.first + (a == f.first), f.count - 1
                    count["door beside a shop"] += 1
            if a is not None:
                g.free[a] = False
                if a != wall.gate or g.hall:
                    out[i].append(Front(a, 1, kind="hall" if g.hall else "", flags=GATE))
            count["house without a door"] += a is None
        for i in mine_:                                             # 4. invented shops
            g, wall = grounds[i], wall_of[i]
            plan = i in region.plans
            share = 0.0 if not g.windows else 1.0 if plan else float(W.field(wall.house.row, "shopShare"))
            if share > 0 and not g.hall and (wall.kind == W.STREET_WALL or plan) and house not in whole:
                places = [Place(k, u0, u1, kind, 0, 0) for u0, u1, k, kind in here[i]]
                rng = N.dice("unmapped", round(float(wall.a[0])), round(float(wall.a[1])))
                before = len(out[i])
                invent(g, out[i], places, share, rng, N.inventions(wall.point(wall.length / 2, -N.INSIDE)), used)
                count["invented"] += len(out[i]) - before
            for f in out[i]:
                if not f.flags & GATE and not f.own:
                    name = texts[f.shop][0] if f.shop >= 0 else f.word
                    dress(g, f, name, N.dice("front", round(float(wall.a[0]), 1), round(float(wall.a[1]), 1), f.first))
    return {i: sorted(f, key=lambda f: f.first) for i, f in out.items() if f}, count, region


def pack(fronts):
    """-> array "sf" and the rows of the fronts in the same order"""
    rows = [(i, f) for i in sorted(fronts) for f in fronts[i]]
    a = np.array([(i, f.first | f.count - 1 << 8, f.trade | f.flags << 8) for i, f in rows], np.int64).reshape(-1, 3)
    P.to_u16(a, "shop front")
    return a.astype(np.uint16).view(np.int16), [f for _, f in rows]


def main():
    walls, out = P.load("walls.pkl"), P.part_dir("shops")
    W.FRONTS.mkdir(exist_ok=True)
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    home, doors, number = N.homes(N.objects()["shop"]["building"]), doors_of(walls), N.shops_check()
    for r in todo:
        fronts, count, _ = region_fronts(r, walls, doors, np.flatnonzero((home == r).all(1)))
        sf, rows = pack(fronts)
        np.savez(out / f"r_{r[0]}_{r[1]}.npz", sf=sf)
        np.savez(W.FRONTS / f"r_{r[0]}_{r[1]}.npz", sf=sf, shop=np.array([f.shop for f in rows], np.int32), word=np.array([f.word for f in rows] or [""][:0], str), kind=np.array([f.kind for f in rows] or [""][:0], str), check=np.array([number], np.uint32))
        print(f"shops {r[0]},{r[1]}: {len(sf)} fronts, {dict(count)}", flush=True)


if __name__ == "__main__":
    main()
