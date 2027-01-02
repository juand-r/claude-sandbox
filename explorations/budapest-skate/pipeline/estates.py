"""How the blocks of flats built of slabs (style "panel") are painted: each estate has its own colours, and its own habit which parts get the second one.

From descriptions of photographs of 28 estates (facades_ref/estates.json, written by estates_read.py): a block that somebody described looks as described; the others get the habits of their estate, blocks that stand close
together mostly the same; estates without photographs get the mean of all.  web/src/world/facade/painted.js puts the second colour on the fields of the walls.
"""
import functools
import json
import math
import re

import numpy as np

import common

FILE, PAINTED_JS = common.REPO / "pipeline/facades_ref/estates.json", common.REPO / "web/src/world/facade/painted.js"
NEAR = 900                                                          # m, farther from the middle of an estate a block does not belong to it
ROW = 170                                                           # m, blocks in one square of this size were mostly painted together
ALIKE = 0.75                                                        # estimated: share of the blocks that look like the others of their row
RAW_SHADE = 0.87                                                    # the words are those for paint: slabs with washed gravel called "pale grey" are darker (swatches "bare" of docs/facades.json)
BARE_PATTERNS = {"loggias", "strips", "bays", "parapets", "stairs"}            # ways that are built, with coloured gravel, and not only painted


@functools.lru_cache(None)
def data():
    return json.loads(FILE.read_text())


@functools.lru_cache(None)
def codes():
    """(name of a way to paint -> its number, first number, number added for the narrow ends) as painted.js has them"""
    text = PAINTED_JS.read_text()
    get = lambda name: int(re.search(rf"\b{name} = (\d+)", text).group(1))
    return {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"PAINTED = \{([^}]*)\}", text).group(1))}, get("PAINTED_FROM"), get("GABLE")


def quoins(where, ends):
    """The byte of the building table."""
    ways, first, gable = codes()
    return first + ways[where] + (gable if ends else 0)


@functools.lru_cache(None)
def mean():
    """The habits of all estates together, each counted once."""
    es, out = data()["estates"], {}
    for k in ("main", "accent", "where"):
        sum_ = {}
        for e in es:
            for v, share in e[k]:
                sum_[v] = sum_.get(v, 0) + share
        out[k] = sorted(([v, s] for v, s in sum_.items()), key=lambda x: -x[1])
    return {**out, "name": "", "painted": float(np.mean([e["painted"] for e in es])), "raw": None, "ends": float(np.mean([e["ends"] for e in es]))}


def estate_of(id_, east, north):
    for e in data()["estates"]:
        if id_ in e["ids"]:
            return e
    e = min(data()["estates"], key=lambda e: math.hypot(e["at"][0] - east, e["at"][1] - north))
    return e if math.hypot(e["at"][0] - east, e["at"][1] - north) < NEAR else mean()


def orders(id_, building, east, north, levels, dice_of, bare, mapped=None):
    """Orders for shape() and paint() of facade_rules.py.  building: id that the sections of one building share; mapped: colour of the wall from the map; dice_of(text): a Dice; bare: colours of washed concrete with their shares, for blocks of which only is known that they are not painted."""
    e, block, own = estate_of(id_, east, north), data()["blocks"].get(id_), dice_of(building)
    row = dice_of(f"{e['name']} {round(east / ROW)} {round(north / ROW)} {levels > 6}") if own("like the row") < ALIKE else own
    out = {}
    if block:
        raw, wall, trim, where, ends = block["raw"], block["wall"], block["trim"], block["where"], block["ends"]
    else:
        raw, trim = row("painted") >= e["painted"], row.pick("second colour", e["accent"])
        wall = row.pick("slabs", bare) if raw else row.pick("paint", e["main"] or mean()["main"])
        where, ends = row.pick("where", e["where"] or mean()["where"]), row("ends") < 2 * e["ends"]              # the shares add up to one over all places; a block has a painted end and another place together
        if raw and (where not in BARE_PATTERNS or row("coloured slabs") < 0.5):
            trim = None
    if mapped and not block:
        raw, wall = False, mapped
    out["surface"], out["wall"] = ("concrete_washed" if raw else "plaster_smooth"), wall
    if raw and block:
        out["wall"] = "#%02x%02x%02x" % tuple(round(int(wall[i:i + 2], 16) * RAW_SHADE) for i in (1, 3, 5))
    if trim and trim != wall:
        out["trim"], out["quoins"] = trim, quoins(where or "parapets", ends)
    return out
