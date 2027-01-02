"""Houses that somebody designed with photographs of them open: reads facades_ref/designed/*.json.  They come before every rule and before the descriptions in words.

Each designer has a file: {"designer": "...", "houses": [house, ...]}.  A house:

    id        of the building in buildings.pkl; also: other ids that get the same look (parts of one building, blocks of one series), but not its fronts and not its number of storeys
    address   for the reader
    style     one of packlib.STYLES; storeys: counted on the photograph, with the ground floor
    eave      height of the eave in metres, only if it can be told from the photograph.  Without it a house whose height is only estimated becomes as high as its storeys need, and a measured one
              keeps its height (raised()); buildings.py has to run again before the game shows another height
    photos    [{"title", "year"}, ...]: every photograph that was open during the design, newest first.  "maker" and "licence" if known.  A house without photographs is an error
    look      fields of the table of houses (facade_table.FIELDS) as in places_own.json: metres, shares of 1, "#rrggbb", names of pieces (modules/*.py; null: none) and of surfaces.  Besides:
              corniceKind and parapet by name (CORNICES, PARAPETS), balconyFloors as a list of upper floors, jointed (joints of cut stone above the ground floor too),
              wide (the windows above the ground floor are so much wider than in their piece: 1.2; the pieces have 1.0 to 1.1 m, large flats 1.3 m and more),
              paintedFoot (the plinth is plaster painted grey), tallBase (colour and stones of the ground floor go on over the first floor)
    letters   {"P": "ecl_pediment", ...}: own letters for the rows of the fronts
    fronts    sides of the house that are designed window by window; every other side follows the look:
      side      compass direction in which this side looks, in degrees (tools/house_beside.mjs prints them); all walls that look this way, up to TURN degrees beside it, belong to it.
                If the map takes this side for a courtyard, it becomes a street side (opened())
      part      only this stretch of the side, counted from the left as one sees it from the street, 0 = first; without it the axes are shared out by length
      axes      number of window axes; pier: plain wall at both ends, m.  Without rows the pieces follow the look
      rows      one text for each storey, the top one first, one letter for each axis from left to right: LETTERS or own letters
      tint      the same for the colour of the wall in each field: TINTS
      long      the same for balconies that go on before several windows: LONGS at the foot of each field that they pass.  The windows behind them are those of `rows`
      look      fields that differ on this side only, as above
    crown     what stands above the cornice: facade_crowns.py
    camera    for tools/house_beside.mjs only: {"side", "far", "along", "up"}
    note      for the reader

Whoever writes a word that nobody reads, a piece or a side that does not exist, rows of unequal length, or an id that is not in the city gets an error with the name of the file and the house.
"""
import functools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import common
import packlib as P

FOLDER = Path(__file__).resolve().parent / "facades_ref" / "designed"
KEYS = {"id", "also", "address", "style", "storeys", "photos", "eave", "look", "letters", "fronts", "crown", "camera", "note"}
FRONT_KEYS, PHOTO_KEYS = {"side", "part", "axes", "pier", "rows", "tint", "long", "look"}, {"title", "year", "maker", "licence"}
LETTERS = {".": "plain wall", "w": "the window of this storey by the look (mod1, mod2, modTop, modGround)", "b": "the balcony of the look", "S": "shop (shop)", "s": "shop of the other kind (shopB)", "G": "gate of the house", ">": "the piece on the left goes on over this axis too"}
TINTS = {"-": 0, "t": 1, "b": 2, "f": 3}                           # wall, trim, base, frame: TINT in web/src/world/facade/designed.js
LONGS = {"-": 0, "b": 1, "i": 2, "s": 3}                          # none, stone balusters, iron bars, solid parapet: LONG as there
SHOP_HERE, GATE_HERE, SECOND_HERE, COLOURED, RULED = 255, 254, 253, 1, 2               # as there
CORNICES, PARAPETS = ("none", "classic", "simple", "slab", "eaves"), ("none", "balustrade", "solid", "gable", "panel")          # web/src/world/facade/profiles.js
NOT_IN_LOOK = {"ground", "levels", "style", "seed", "use", "flags", "eave", "roofH", "roofMat"}                                 # from the map, or written elsewhere in the design
EXTRA = {"jointed", "paintedFoot", "tallBase"}
GUESSED = {"model", "osm_levels"}                                   # sources of a height that say nothing about metres
OLDEST = 2015                                                       # of a photograph
WIDE = (1.0, 1.4)                                                   # more than that and the windows of an axis meet
TURN = 20.0                                                         # degrees
STREET, YARD, OPEN = 0, 1, 3                                       # kinds of walls; a design needs a street or open side
DEEP_FRONT = 4.0                                                    # m: walls of a courtyard side that lie so far behind its foremost one still belong to the front
NARROWEST = 0.9                                                     # m, axis
# Fields of the look that the rules must know before they divide the front -> their names there (facade_rules.shape, paint)
AS_ORDER = {"mod1": "main", "mod1b": "main_b", "mod2": "upper", "modTop": "top", "modTopB": "top_b", "door": "door", "shop": "shop", "modGround": "ground", "modYard": "yard", "balcony": "balcony",
            "quoins": "quoins", "parapet": "parapet", "courses": "courses", "rustic": "rustic", "wall": "wall", "trim": "trim", "frame": "frame", "base": "base", "roof": "roof",
            "plaster": "surface", "baseMat": "base_surface", "dirt": "dirt"}
NOTHING = {"balcony": None, "parapet": 0, "quoins": 0}              # what no designed house gets by chance: it has them if the look says so


@dataclass
class Design:
    id: str
    style: str
    storeys: int
    photos: list
    look: dict = field(default_factory=dict)
    letters: dict = field(default_factory=dict)
    fronts: list = field(default_factory=list)
    crown: list = field(default_factory=list)
    camera: dict = field(default_factory=dict)
    eave: float | None = None
    address: str = ""
    where: str = ""                                                 # file and house, for messages
    copy: bool = False                                              # one of "also"

    def view(self):
        """Where tools/house_beside.mjs looks from: at the first side of the design, if it says nothing else"""
        return ({"side": self.fronts[0]["side"]} if self.fronts else {}) | self.camera

    def orders(self):
        """What facade_rules.shape() and paint() are told."""
        out = {"listed": True, "designed": True, "style": self.style, "levels": self.storeys, **NOTHING} | {o: self.look[k] for k, o in AS_ORDER.items() if k in self.look}
        if self.copy:
            del out["levels"]
        if {"S", "s"} & set("".join(r for f in self.fronts for r in f.get("rows", []))) or self.look.get("shop"):
            out["shops"] = True
        elif "shop" in self.look:
            out["shops"] = False
        return out


def spoken(look, where):
    """A look with the numbers of the table instead of the words that are allowed besides them."""
    import facade_table as T
    out = dict(look)
    if set(out) - (set(T.FIELDS) - NOT_IN_LOOK) - EXTRA:
        raise ValueError(f"{where}: the look of a house has no {sorted(set(out) - (set(T.FIELDS) - NOT_IN_LOOK) - EXTRA)}")
    for key, names in (("corniceKind", CORNICES), ("parapet", PARAPETS)):
        if isinstance(out.get(key), str):
            if out[key] not in names:
                raise ValueError(f"{where}: {key} is one of {', '.join(names)}, not {out[key]}")
            out[key] = names.index(out[key])
    if isinstance(out.get("balconyFloors"), list):
        out["balconyFloors"] = sum({1 << min(7, max(0, k - 1)) for k in out["balconyFloors"]})
    if out.get("wide") is not None and not WIDE[0] <= out["wide"] <= WIDE[1]:
        raise ValueError(f"{where}: wide says how much wider the windows are than in their pieces, {WIDE[0]} to {WIDE[1]}")
    have = {*pieces()}
    for key, v in out.items():
        if key in T.PIECES and v is not None and v not in have:
            raise ValueError(f"{where}: there is no piece {v!r} ({key})")
        if key in T.SURFACES and v not in surfaces():
            raise ValueError(f"{where}: there is no surface {v!r} ({key})")
        if key in T.COLOURS and not (isinstance(v, str) and len(v) == 7 and v[0] == "#"):
            raise ValueError(f'{where}: {key} is a colour like "#c8b48a", not {v!r}')
    return out


@functools.lru_cache(1)
def pieces():
    """Names of the pieces by number, 0: plain wall"""
    import pack_pieces
    number = pack_pieces.layers()
    return ["blank", *sorted(set(number) - {"blank"}, key=number.get)]


@functools.lru_cache(1)
def surfaces():
    return {x["name"] for x in json.loads((common.DATA / "tex/materials.json").read_text())["layers"]}


def checked(h, where):
    """One house of a file as a Design."""
    need = {"id", "style", "storeys", "photos"} - set(h)
    if need:
        raise ValueError(f"{where}: {', '.join(sorted(need))} missing" + (": no house is designed without its photographs" if "photos" in need else ""))
    if set(h) - KEYS:
        raise ValueError(f"{where}: nobody reads {sorted(set(h) - KEYS)}")
    if not h["photos"]:
        raise ValueError(f"{where}: no house is designed without its photographs")
    for p in h["photos"]:
        if set(p) - PHOTO_KEYS or not p.get("title") or not isinstance(p.get("year"), int) or p["year"] < OLDEST:
            raise ValueError(f'{where}: a photograph has a "title" and a "year" from {OLDEST} on: {p}')
    if h["style"] not in P.STYLES:
        raise ValueError(f"{where}: there is no style {h['style']!r}")
    if not isinstance(h["storeys"], int) or not 0 < h["storeys"] < 60:
        raise ValueError(f"{where}: storeys {h['storeys']!r}")
    for letter, name in h.get("letters", {}).items():
        if len(letter) != 1 or letter in LETTERS:
            raise ValueError(f"{where}: {letter!r} cannot be an own letter")
        if name not in pieces():
            raise ValueError(f"{where}: there is no piece {name!r} (letter {letter})")
    fronts = []
    for f in h.get("fronts", []):
        here = f"{where}, side {f.get('side')}"
        if set(f) - FRONT_KEYS or not isinstance(f.get("side"), (int, float)):
            raise ValueError(f'{here}: a front has a "side" in degrees and nobody reads {sorted(set(f) - FRONT_KEYS)}')
        for key, letters in (("rows", set(LETTERS) | set(h.get("letters", {}))), ("tint", set(TINTS)), ("long", set(LONGS))):
            rows = f.get(key)
            if rows is None:
                continue
            if len(rows) != h["storeys"] or len({len(r) for r in rows}) != 1:
                raise ValueError(f"{here}: {key} needs {h['storeys']} texts of the same length, one for each storey, and has {[len(r) for r in rows]}")
            if set("".join(rows)) - letters:
                raise ValueError(f"{here}: unknown letters {sorted(set(''.join(rows)) - letters)} in {key}")
            if f.get("axes", len(rows[0])) != len(rows[0]):
                raise ValueError(f"{here}: {f['axes']} axes, but {key} has {len(rows[0])}")
            f = {**f, "axes": len(rows[0])}
        if any(c in r for r in f.get("rows", [])[:-1] for c in "SsG"):
            raise ValueError(f"{here}: shops and gates (S, s, G) stand in the last row, on the ground")
        fronts.append({**f, "look": spoken(f.get("look", {}), here)})
    look = spoken(h.get("look", {}), where)
    if any("S" in r for f in fronts for r in f.get("rows", [])[-1:]) and "shop" in look and look["shop"] is None:
        raise ValueError(f'{where}: a row has shops (S), but the look says "shop": null')
    if any("s" in r for f in fronts for r in f.get("rows", [])[-1:]) and not look.get("shopB"):
        raise ValueError(f'{where}: a row has shops of the other kind (s), but the look has no "shopB"')
    import facade_crowns
    return Design(h["id"], h["style"], h["storeys"], h["photos"], look, h.get("letters", {}), fronts, facade_crowns.checked(h.get("crown", []), where), h.get("camera", {}), h.get("eave"), h.get("address", ""), where)


def read(files):
    """id -> Design of these files"""
    out = {}
    for path in files:
        try:
            d = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            raise ValueError(f"{path.name}: {e}") from e
        if set(d) - {"designer", "houses", "note"} or "houses" not in d:
            raise ValueError(f'{path.name}: a file has "designer", "houses" and perhaps "note", not {sorted(d)}')
        for h in d["houses"]:
            x = checked(h, f"{path.name}, {h.get('id')} {h.get('address', '')}".rstrip())
            for id_ in [x.id, *h.get("also", [])]:
                if id_ in out:
                    raise ValueError(f"{x.where}: {id_} has been designed already ({out[id_].where})")
                out[id_] = x if id_ == x.id else Design(id_, x.style, x.storeys, x.photos, x.look, address=x.address, where=x.where, copy=True)
    return out


def files():
    return sorted(FOLDER.glob("*.json"))


@functools.lru_cache(1)
def designs():
    return read(files())


def all_in(ids):
    """Every designed house has to be in the city."""
    lost = [d.where for k, d in designs().items() if k not in ids]
    if lost:
        raise ValueError(f"designed houses that are not in the city: {'; '.join(lost)}")


def raised(design, b):
    """(height of the eave, storeys) of the building b as designed"""
    import buildings_height
    if design.copy:
        return b["eave"], b["levels"]
    if design.eave:
        return float(design.eave), design.storeys
    if design.storeys == b["levels"] or b["h_src"] not in GUESSED:
        return b["eave"], design.storeys
    return round(float(buildings_height.eave_of_levels([design.style], design.storeys)[0]), 2), design.storeys


# ---------------------------------------------------------------- walls

def looks(w):
    """Compass direction in which a wall looks: outside is on the right of the way from its first to its second point."""
    return (math.degrees(math.atan2(w[2] - w[0], w[3] - w[1])) + 90) % 360


def turned(a, b):
    return abs((a - b + 180) % 360 - 180)


def opened(design, walls):
    """The walls of a house in which every side that the design names is a street side.  The map takes a front on a square or a broad lawn for a courtyard now and then."""
    out = list(walls)
    for f in design.fronts:
        if not stretches(out, f["side"]):
            k = [i for i, w in enumerate(out) if w[6] == YARD and turned(looks(w), f["side"]) <= TURN]
            d = math.radians(f["side"])
            far = {i: max(out[i][j] * math.sin(d) + out[i][j + 1] * math.cos(d) for j in (0, 2)) for i in k}
            for i in k:
                if far[i] > max(far.values()) - DEEP_FRONT:
                    out[i] = (*out[i][:6], STREET)
    return out


def stretches(walls, side):
    """Stretches of a side from left to right, as seen from the street: [(length, [number of the wall, ...])].  Walls above each other are one stretch."""
    r = math.radians(side - 90)
    t = math.sin(r), math.cos(r)
    at = lambda e, n: e * t[0] + n * t[1]
    out = []
    for s0, s1, k in sorted((at(w[0], w[1]), at(w[2], w[3]), k) for k, w in enumerate(walls) if w[6] in (STREET, OPEN) and turned(looks(w), side) <= TURN):
        if out and min(s1, out[-1][1]) - max(s0, out[-1][0]) > 0.5 * min(s1 - s0, out[-1][1] - out[-1][0]):
            out[-1] = (min(s0, out[-1][0]), max(s1, out[-1][1]), out[-1][2] + [k])
        else:
            out.append((s0, s1, [k]))
    return [(max(math.hypot(walls[k][2] - walls[k][0], walls[k][3] - walls[k][1]) for k in ks), ks) for _, _, ks in out]


def sides(walls):
    """Sides of a house: [(direction, length, stretches)], the longest first.  A house that has none to a street gets those of its courtyards: opened()."""
    if not any(w[6] in (STREET, OPEN) for w in walls):
        walls = [(*w[:6], STREET) if w[6] == YARD else w for w in walls]
    left, out = {k for k, w in enumerate(walls) if w[6] in (STREET, OPEN)}, []
    size = lambda k: math.hypot(walls[k][2] - walls[k][0], walls[k][3] - walls[k][1])
    while left:
        d = looks(walls[max(left, key=size)])
        mine = {k for k in left if turned(looks(walls[k]), d) <= TURN}
        parts = stretches([w if k in mine else (*w[:6], -1) for k, w in enumerate(walls)], d)
        out.append((round(d), sum(a for a, _ in parts), parts))
        left -= mine
    return sorted(out, key=lambda s: -s[1])


def shared(n, lengths):
    """n axes for stretches of these lengths; the short ones get none."""
    least = max(1.7, 0.6 * sum(lengths) / n)                        # SHORTEST in layout.js; and a strip much narrower than an axis of this front carries no window
    room = np.array([a if a >= least else 0.0 for a in lengths])
    want = room / room.sum() * n
    out = np.floor(want).astype(int)
    for k in np.argsort(out - want, kind="stable")[:n - out.sum()]:
        out[k] += 1
    return out


def axes_of(design, walls):
    """Mean width of the designed axes, for the sides that the design does not name; None if it names none."""
    room, n = 0.0, 0
    for f in design.fronts:
        if f.get("axes"):
            parts = stretches(walls, f["side"])
            room += sum(a for k, (a, _) in enumerate(parts) if f.get("part", k) == k)
            n += f["axes"]
    return 0.97 * room / n if n else None


def wide_enough(cells, pairs, step, get, here):
    """Stops where the opening of a piece is wider than its field: it would be cut off at the sides."""
    import names_walls
    for number in np.unique(cells):
        name, _, _, half, _ = names_walls.pieces()[get({SHOP_HERE: "shop", SECOND_HERE: "shopB", GATE_HERE: "door"}[number]) if number >= SECOND_HERE else number]
        need = 2 * half * 0.85 + 0.3 if half else 0.0               # as drawn at the narrowest (STRETCH in layout.js), and 15 cm of wall at each side
        for axes in {2 if p else 1 for p in pairs[cells == number].tolist()}:
            if need > axes * step * 1.02:
                raise ValueError(f"{here}: {name} needs an axis of {need:.1f} m, and here it has {axes * step:.1f} m" + ("" if axes > 1 else '; over two axes: "S>"'))


def planned(design, walls, row, choice):
    """The designed walls of a house: [(number of the wall, axes, pier in 2 cm, fields from the ground up, colours, number of the front)].
    Axes None: only the look of this side differs; fields None: the pieces follow the rules; colours None: as everywhere.
    row: the 64 bytes of the house, or a function front -> bytes; choice: facade_table.Choice."""
    import facade_table as T
    out, taken = [], set()
    for no, f in enumerate(design.fronts):
        here = f"{design.where}, side {f['side']}"
        parts = stretches(walls, f["side"])
        if "part" in f:
            if f["part"] >= len(parts):
                raise ValueError(f"{here}: there is no part {f['part']}, this side has {len(parts)}")
            parts = [parts[f["part"]]]
        if not parts:
            raise ValueError(f"{here}: no wall of the house looks there; its sides look to {[s[0] for s in sides(walls)]}")
        bytes_ = row(no)
        get = lambda name: int(bytes_[T.FIELDS[name][0]])
        window = [get("modGround"), *([get("mod2")] * (design.storeys - 1))]
        odd = list(window)
        if design.storeys > 2:
            window[1], odd[1] = get("mod1"), get("mod1b") or get("mod1")
            window[-1], odd[-1] = get("modTop"), get("modTopB") or get("modTop")
        n = f.get("axes")
        column = 0
        for (length, ks), m in zip(parts, shared(n, [a for a, _ in parts]) if n else [None] * len(parts)):
            if taken & set(ks):
                raise ValueError(f"{here}: another front of this design has the same walls; give them different sides or parts")
            taken |= set(ks)
            if m is None:
                out += [(k, None, 0, None, None, no) for k in ks]   # only the look differs
                continue
            pier = round(min(f.get("pier", get("pier") * 0.02), length * 0.15) / 0.02) if m else 0
            if m and (length - 0.04 * pier) / m < NARROWEST:
                raise ValueError(f"{here}: {m} axes on {length:.1f} m, each would be narrower than {NARROWEST} m")
            cells, tints, pairs = np.zeros((design.storeys, m), np.uint8) if "rows" in f else None, None, np.zeros((design.storeys, m), np.uint8)
            for j, text in enumerate([r[column:column + m] for r in reversed(f.get("rows", []))]):
                for i, c in enumerate(text):
                    if c == ">":
                        if i == 0 or text[i - 1] in ".>":
                            raise ValueError(f'{here}: ">" goes on with the piece on its left, and only over one more axis of the same stretch of wall: "{text}"')
                        cells[j, i], pairs[j, i - 1], pairs[j, i] = cells[j, i - 1], 1, 2
                        continue
                    cells[j, i] = {".": 0, "w": odd[j] if (column + i) & 1 else window[j], "b": get("balcony"), "S": SHOP_HERE, "s": SECOND_HERE, "G": GATE_HERE}[c] if c in LETTERS else choice.number(design.letters[c])
                    if c == "b" and not get("balcony"):
                        raise ValueError(f'{here}: a row has balconies (b), but the look has no "balcony"')
            if "tint" in f or "long" in f:
                fields = lambda key, codes: np.array([[codes[c] for c in r[column:column + m]] for r in reversed(f.get(key) or [next(iter(codes)) * n] * design.storeys)], np.uint8).reshape(design.storeys, m)
                tints = fields("tint", TINTS) | fields("long", LONGS) << 2
            if pairs.any():
                tints = pairs << 4 | (0 if tints is None else tints)
                tints[pairs == 2] = tints[pairs == 2] & 252 | tints[pairs == 1] & 3          # one piece has one colour around it
            if cells is not None and m:
                wide_enough(cells, pairs, (length - 0.04 * pier) / m, get, here)
            out += [(k, int(m), int(pier), cells, tints, no) for k in ks]
            column += m
    return sorted(out, key=lambda x: x[0])
