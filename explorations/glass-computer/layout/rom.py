"""The program memory bank: 256 instructions of 32 bits, one instruction to a row.

It is the block rom_bank(words) of hw/macros.py. Two more banks of the same kind hold
the tables of the program. Row 0 is at the top, bit 0 at the left.

    y                                                            (pins at the bottom)
    2144 +--------+--------------------------+----------------------------------+
         | supply | ground                   | loads of the columns             |  head
    2096 +--------+--------------------------+----------------------------------+
         | loads  | row decoder: 8 times     | row 0     bit 0 ... bit 31       |  g
         | of the | a ground line, at[k],    | row 1                            |  n
         | rows,  | ac[k]                    | ...                              |  d
         | dis    |                          | row 255                          |
      48 +--------+--------------------------+----------------------------------+
         | pins dis, at, ac                  | en, pass transistors, pins gbl   |  foot
       0 +--------+--------------------------+----------------------------------+
         0        56                         199                                464  x

A bit is 8 x 8. Its row line runs across it in poly, its column line down in m2.
A one is a transistor under the row line, from a contact of the column line to a
ground line in m1. A zero is the same place without the transistor. Two rows share
their column contacts, the next two their ground line, so odd rows are even rows
upside down.

The decoder is the same fabric turned by a quarter: address lines down in poly,
ground lines down in m1, row lines across in m2. A row has one transistor for each
address bit, on the line that is high when the address is a wrong one. So exactly
one row stays high.

In both planes the m2 line runs beside the transistors and covers only a quarter of
them. So the program can be seen from above: a one is a transistor, a zero a gap.

pins_at says at which short edge the signal pins are. With "top" the foot and the
head change places and are turned upside down. The rows stay as they are.

Two banks may touch, in any orientation. Standard cells must stay 8 away.

    rom_shapes(words, pins_at)            the drawing as a list of shapes
    draw_rom(layout, name, words, ...)    the same as a KLayout cell made of tiles
    x_of_bit(k), y_of_row(r)              lower left corner of a bit
    TILES, WHOLE_BITS, parts(pins_at)     the tiles and where they are repeated
    python layout/rom.py                  writes "macros.rom" of build/abstract.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "hw")]
from cells import GND, L_LOAD, VDD                                     # noqa: E402
from macros import ROM_BITS, ROM_ROWS                                  # noqa: E402
from rules import CONT_SIZE, GRID, WIRE                                # noqa: E402
from shapes import draw, finger, flip, label, mirror, place, rect, square, stack, translate, transpose  # noqa: E402

ABSTRACT = os.path.join(HERE, "..", "build", "abstract.json")

P = GRID                                   # a bit is P wide and P high
ADDRESS_BITS = 8
W = 464
EDGE = 48                                  # height of the foot and of the head
TOP = EDGE + ROM_ROWS * P                  # upper edge of the rows
H = TOP + EDGE

# Centres of vertical lines, and where the two planes begin.
X_VDD, X_LOAD, X_DIS, X_DECODER = 12, 25, 52, 56
X_ROW_CONTACT, X_EN, X_GND = 192, 196, 460
X_PINS = 200                               # from here one pin gbl and one pass transistor every P, on the routing grid
X_BITS = X_PINS - 1                        # 1 further left, or the last column line would come too close to the supply pins
X_END = X_BITS + ROM_BITS * P
X_BUS = 457                                # left edge of the ground bus at the right; X_GND is where its contacts stand
SUPPLY_PINS = range(180, TOP, 256)         # heights of the supply pins, each in the middle of a row


def x_of_bit(k):
    """Left edge of column k. A transistor in it is centred P / 2 further right."""
    return X_BITS + P * k


def y_of_row(r):
    """Lower edge of row r; the row line is centred P / 2 higher."""
    return TOP - P * (r + 1)


def x_of_ground(k):
    """Centre of ground line k of the decoder, 0 to 8. Address bit k is between lines k and k + 1."""
    return X_DECODER + 2 * P * k


# ---- the fabric of both planes ---------------------------------------------------
# Drawn for the decoder, where the m2 lines run from left to right. transpose() turns
# it for the bits. A row is 8 high: its contacts stand at height 4, its vias at 5, and
# its m2 line runs from 5 to 8. Every piece of m1 or m2 on a row line then stays between
# 2 and 8, and the gap to the next row is 3, the smallest that is allowed.

def cut(layer, x, y, node):
    return square(layer, x, y, CONT_SIZE, node)


def line(x0, x1, y, node):
    """The m2 line beside contacts at height y."""
    return rect("m2", x0, y + 1, x1, y + 4, node)


def to_line(x, y, node):
    """From a contact at (x, y) up to the m2 line beside it."""
    return [cut("cont", x, y, node), rect("m1", x - 2, y - 2, x + 2, y + 3, node),
            cut("v1", x, y + 1, node), square("m2", x, y + 1, WIRE, node)]


def ground_bus(y0, y1):
    """A piece of the bus at the right edge, to which all ground lines lead."""
    return rect("m1", X_BUS, y0, X_GND + 2, y1, GND)


def diffusion(shapes):
    """A transistor without its gate, for places where a long poly line is the gate of many."""
    return [s for s in shapes if s[0] != "poly"]


def pull_down(gate, node):
    """The transistor: from a contact of the m2 line at x = 0, under a poly line at 4, to a ground line at 8."""
    return diffusion(finger("n", 4, 2, 6, gate, node, GND)) + [cut("cont", 8, 4, GND)]


# ---- tiles --------------------------------------------------------------------
# Nodes in tiles are roles: "r" is the row line of the row in which the tile is put.
# ROLES below turns them into node names.

# One bit in an even row: the row line, the lower half of the ground line, the column line.
ZERO = transpose([rect("poly", 3, 0, 5, P, "r"), rect("m1", 6, 0, 8, P, GND), line(0, P, 4, "bl")])

# What a one adds.
BIT = transpose(pull_down("r", "bl") + to_line(0, 4, "bl"))

# One row and one address bit of the decoder. Exactly one of the two transistors is there.
DECODER = [rect("m1", 0, 0, 2, P, GND), rect("poly", 3, 0, 5, P, "at"), rect("poly", 11, 0, 13, P, "ac"),
           rect("m1", 14, 0, 16, P, GND), line(0, 2 * P, 4, "r")] + to_line(8, 4, "r")
DECODER_AC = translate(pull_down("ac", "r"), 8, 0)
DECODER_AT = mirror(translate(pull_down("at", "r"), 8, 0), 2 * P)

# The left part of a row, up to its first bit.
ROW = (
    # The load, a weak p transistor. Its gate is one broad poly line for all rows.
    [rect("m1", 10, 0, 19, P, VDD), rect("ntap", 10, 2, 14, 6, VDD), cut("cont", X_VDD, 4, VDD), cut("cont", 17, 4, VDD)]
    + finger("p", X_LOAD, 2, 6, "dis", VDD, "r", l=L_LOAD, reach_left=7) + to_line(32, 4, "r")
    # The transistor that holds the row low while the bank is off. It ends on ground line 0 of the decoder.
    + [rect("poly", X_DIS - 1, 0, X_DIS + 1, P, "dis")] + translate(pull_down("dis", "r"), X_DIS - 4, 0) + to_line(X_DIS - 4, 4, "r")
    # The row line before and after the decoder, then down to poly.
    + [line(30, X_DECODER, 4, "r"), line(x_of_ground(8), X_ROW_CONTACT + 2, 4, "r")]
    + to_line(X_ROW_CONTACT, 4, "r") + [square("poly", X_ROW_CONTACT, 4, WIRE, "r"), rect("poly", X_ROW_CONTACT + 2, 3, X_BITS, 5, "r")]
    # The outer halves of the first and the last ground line of the decoder.
    + [rect("m1", x_of_ground(0) - 2, 0, x_of_ground(0), P, GND), rect("m1", x_of_ground(8), 0, x_of_ground(8) + 2, P, GND)])

# The right end of an even row: the ground bus, tied to the substrate, and a link to the ground line.
END = translate([ground_bus(0, P), rect("m1", X_END, 6, X_BUS, P, GND), square("ptap", X_GND, 4, WIRE, GND),
                 cut("cont", X_GND, 4, GND)], -X_END, 0)

# The load of a column, above row 0. Its gate is always on.
COLUMN_LOAD = (
    transpose(finger("p", 23, 2, 6, GND, "bl", VDD, l=L_LOAD, reach_right=7) + to_line(16, 4, "bl") + [line(0, 18, 4, "bl")])
    + [rect("ntap", 2, 34, 6, 38, VDD), cut("cont", 4, 31, VDD), cut("cont", 4, 36, VDD), rect("m1", 0, 29, P, 38, VDD)])


def _pass_transistor(x, y, gbl, bl):
    """From the column line above to the pin below, with its gate at height y. x is on the grid of the pins.

    The transistor is as wide as a column, so two neighbours cannot stand side by side.
    """
    def contact(y, node):
        return [cut("cont", x + 4, y, node)] + stack("m1", "m2", x + 4, y, node)

    return (diffusion(transpose(finger("n", y, x, x + P, "en", gbl, bl)))
            + contact(y - 4, gbl) + [rect("m2", x + 2, 2, x + 6, y - 2, gbl)]
            + contact(y + 4, bl) + [rect("m2", x + 4, y + 2, x + 7, EDGE, bl)])


EN_LINES = (32, 16)                        # heights of the gates of even and of odd columns
PASS_PAIR = ([rect("poly", 0, y - 1, 2 * P, y + 1, "en") for y in EN_LINES]
             + _pass_transistor(0, EN_LINES[0], "gbl_even", "bl_even")
             + _pass_transistor(P, EN_LINES[1], "gbl_odd", "bl_odd"))

# Name -> (width, height, shapes). parts() says where they go.
TILES = {
    "rom_row": (X_BITS, P, ROW), "rom_end": (W - X_END, P, END),
    "rom_cell": (P, P, ZERO), "rom_bit": (P, P, BIT),
    "rom_dec": (2 * P, P, DECODER), "rom_dec_at": (2 * P, P, DECODER_AT), "rom_dec_ac": (2 * P, P, DECODER_AC),
    "rom_foot": (2 * P, EDGE, PASS_PAIR), "rom_head": (P, EDGE, COLUMN_LOAD)}

# Complete single bits, for whoever wants to show one; the block is not made of them.
WHOLE_BITS = {"rom_zero": (P, P, ZERO), "rom_one": (P, P, ZERO + BIT),
              "rom_zero_odd": (P, P, flip(ZERO, P)), "rom_one_odd": (P, P, flip(ZERO + BIT, P))}

# Role -> node name in the tile at column i and row j of its array. Other roles are node names already.
ROLES = {"r": lambda i, j: f"r[{j}]", "bl": lambda i, j: f"bl[{i}]",
         "at": lambda i, j: f"at[{i}]", "ac": lambda i, j: f"ac[{i}]",
         "bl_even": lambda i, j: f"bl[{2 * i}]", "bl_odd": lambda i, j: f"bl[{2 * i + 1}]",
         "gbl_even": lambda i, j: f"gbl[{2 * i}]", "gbl_odd": lambda i, j: f"gbl[{2 * i + 1}]"}


# ---- what is there only once ----------------------------------------------------

def _foot():
    """Below the rows: pins and ends of the address lines, the ground lines joined."""
    s = []
    lines = [(X_DIS, "dis")]
    for k in range(ADDRESS_BITS):
        lines += [(x_of_ground(k) + 4, f"at[{k}]"), (x_of_ground(k) + 12, f"ac[{k}]")]
    for x, node in lines:
        s += stack("poly", "m2", x, 28, node) + [rect("poly", x - 1, 30, x + 1, EDGE, node), rect("m2", x - 2, 2, x + 2, 26, node)]
    # dis also drives the gate line of the row loads, which are p transistors and off when it is high.
    s += [rect("poly", 21, 26, 29, EDGE, "dis"), cut("cont", X_LOAD, 28, "dis"), rect("m1", 23, 26, X_DIS, 30, "dis")]
    s += [rect("m2", X_EN - 2, 2, X_EN + 2, 34, "en")]
    last = X_PINS + ROM_BITS * P           # the gate lines end 2 beyond the last pass transistor
    for y in EN_LINES:
        s += stack("poly", "m2", X_EN, y, "en") + [rect("poly", X_EN + 2, y - 1, X_PINS, y + 1, "en"), rect("poly", last, y - 1, last + 2, y + 1, "en")]
    s += [rect("m1", 54, 40, X_BITS, 46, GND), rect("m1", X_BITS, 41, X_BUS, 50, GND), ground_bus(41, EDGE)]
    return s + _ground_ends(40, EDGE, 43)


def _head():
    """Above the rows: the ground lines joined, the supply of the loads, the gate line of the column loads."""
    s = [rect("m1", 54, TOP + 2, X_BITS, TOP + 8, GND), rect("m1", X_BITS, TOP - 2, X_BUS, TOP + 7, GND), ground_bus(TOP, TOP + 25)]
    s += [rect("poly", X_END, TOP + 19, X_GND + 2, TOP + 27, GND), cut("cont", X_GND, TOP + 23, GND)]
    s += [rect("m1", 10, TOP, 19, TOP + 38, VDD), rect("m1", 10, TOP + 29, X_BITS, TOP + 38, VDD)]
    s += [rect("nwell", X_BITS - 4, TOP + 8, X_END + 4, TOP + 41)]
    return s + _ground_ends(TOP, TOP + 8, TOP + 5)


def _ground_ends(y0, y1, y_tap):
    """The ground lines of the decoder led to a bus, and contacts to the substrate between them."""
    s = [rect("m1", x_of_ground(k) - 2, y0, x_of_ground(k) + 2, y1, GND) for k in range(ADDRESS_BITS + 1)]
    for k in range(ADDRESS_BITS):
        s += stack("ptap", "m1", x_of_ground(k) + 8, y_tap, GND)
    return s


def _supplies():
    """The well of the row loads and the supply pins: m3 at the left and right edge."""
    s = [rect("nwell", 7, EDGE - 4, 40, TOP + 4)]
    for y in SUPPLY_PINS:
        s += stack("m1", "m3", X_VDD, y, VDD) + [rect("m3", 2, y - 2, 10, y + 2, VDD)] + stack("m1", "m3", X_GND, y, GND)
    return s


def _substrate_contacts():
    """In every eighth row, wherever a ground line of the decoder has no transistor at either side."""
    s = []
    for r in range(2, ROM_ROWS, 8):
        used = {k + ((r >> k) & 1) for k in range(ADDRESS_BITS)} | {0}         # line 0 has the transistor of dis
        for k in set(range(ADDRESS_BITS + 1)) - used:
            s += [square("ptap", x_of_ground(k), y_of_row(r) + 4, WIRE, GND), cut("cont", x_of_ground(k), y_of_row(r) + 4, GND)]
    return s


# ---- the block ------------------------------------------------------------------

def parts(pins_at="bottom"):
    """The block as (arrays, single shapes).

    An array is a dict: the tile at column i and row j has its lower left corner at
    (x + i dx, y + j dy). flipy "odd" turns the tiles of odd rows upside down, "all"
    all of them. when "bit" draws the tile only if bit i of row j is a one, "row0"
    and "row1" only if bit i of the number j is 0 or 1. The page uses the same dicts.
    """
    assert pins_at in ("bottom", "top"), pins_at
    rows = {"y": y_of_row(0), "dy": -P, "ny": ROM_ROWS}
    bits = {"x": X_BITS, "dx": P, "nx": ROM_BITS, "flipy": "odd", **rows}
    address = {"x": X_DECODER, "dx": 2 * P, "nx": ADDRESS_BITS, **rows}
    arrays = [{"template": "rom_row", "x": 0, "dx": X_BITS, "nx": 1, **rows},
              {"template": "rom_cell", **bits}, {"template": "rom_bit", "when": "bit", **bits},
              {"template": "rom_dec", **address}, {"template": "rom_dec_at", "when": "row0", **address},
              {"template": "rom_dec_ac", "when": "row1", **address},
              {"template": "rom_end", "x": X_END, "dx": W - X_END, "nx": 1, "flipy": "odd", **rows}]
    ends = [{"template": "rom_foot", "x": X_PINS, "y": 0, "dx": 2 * P, "dy": EDGE, "nx": ROM_BITS // 2, "ny": 1},
            {"template": "rom_head", "x": X_BITS, "y": TOP, "dx": P, "dy": EDGE, "nx": ROM_BITS, "ny": 1}]
    single = _foot() + _head() + _supplies()
    if pins_at == "top":
        ends = [{**a, "y": H - EDGE - a["y"], "flipy": "all"} for a in ends]
        single = flip(single, H)
    return arrays + ends, single + _substrate_contacts()


def _is_drawn(array, i, j, words):
    when = array.get("when")
    if when is None:
        return True
    return (words[j] >> i) & 1 == 1 if when == "bit" else (j >> i) & 1 == {"row0": 0, "row1": 1}[when]


def _is_flipped(array, j):
    return {"none": False, "odd": j % 2 == 1, "all": True}[array.get("flipy", "none")]


def _check_words(words):
    assert len(words) == ROM_ROWS and all(0 <= w < 1 << ROM_BITS for w in words), "a bank is 256 words of 32 bits"


def rom_shapes(words, pins_at="bottom"):
    """The bank with these contents: (width, height, shapes)."""
    _check_words(words)
    arrays, single = parts(pins_at)
    out = dict.fromkeys(single)            # a dict, because neighbours draw the contact they share twice
    for a in arrays:
        _, h, tile = TILES[a["template"]]
        forms = tile, flip(tile, h)
        for j in range(a["ny"]):
            shapes, y = forms[_is_flipped(a, j)], a["y"] + j * a["dy"]
            for i in range(a["nx"]):
                if not _is_drawn(a, i, j, words):
                    continue
                x = a["x"] + i * a["dx"]
                for layer, x0, y0, x1, y1, role in shapes:
                    node = ROLES[role](i, j) if role in ROLES else role
                    out[layer, x + x0, y + y0, x + x1, y + y1, node] = None
    return W, H, list(out)


def inner_labels():
    """(layer, x, y, node) for the nodes that have no pin: one place on each row and column line."""
    return ([("m2", X_DECODER, y_of_row(r) + 6, f"r[{r}]") for r in range(ROM_ROWS)]
            + [("m2", x_of_bit(k) + 6, EDGE + 4, f"bl[{k}]") for k in range(ROM_BITS)])


def draw_rom(layout, name, words, pins_at="bottom"):
    """The same drawing as a new KLayout cell. All banks in a layout share the tiles.

    Every node has a name in the cell: the pins and supplies from the single shapes,
    the row and column lines from inner_labels().
    """
    _check_words(words)
    arrays, single = parts(pins_at)
    bank = draw(layout, name, single)
    for a in arrays:
        w, h, tile = TILES[a["template"]]
        cell = layout.cell(a["template"]) or draw(layout, a["template"], tile)
        if "when" in a:
            for j in range(a["ny"]):
                for i in range(a["nx"]):
                    if _is_drawn(a, i, j, words):
                        place(bank, cell, a["x"] + i * a["dx"], a["y"] + j * a["dy"], w, h, flipped=_is_flipped(a, j))
        else:
            step = min(2, a["ny"])         # rows of equal form: every second one, or the only one
            for j in range(step):
                place(bank, cell, a["x"], a["y"] + j * a["dy"], w, h, flipped=_is_flipped(a, j),
                      nx=a["nx"], ny=a["ny"] // step, dx=a["dx"], dy=step * a["dy"])
    for layer, x, y, node in inner_labels() + [(*pins(pins_at)[f"gbl[{k}]"][0], f"gbl[{k}]") for k in range(ROM_BITS)]:
        label(bank, layer, x, y, node)
    return bank


# ---- for the placer, the router and the page --------------------------------------

def pins(pins_at="bottom"):
    """Pin -> [[layer, x, y], ...], all on the routing grid. Every supply point has to be connected."""
    y = {"bottom": 4, "top": H - 4}[pins_at]
    out = {"dis": [["m2", X_DIS, y]], "en": [["m2", X_EN, y]]}
    for k in range(ADDRESS_BITS):
        out[f"at[{k}]"], out[f"ac[{k}]"] = [["m2", x_of_ground(k) + 4, y]], [["m2", x_of_ground(k) + 12, y]]
    for k in range(ROM_BITS):
        out[f"gbl[{k}]"] = [["m2", X_PINS + P * k + 4, y]]
    heights = [v if pins_at == "bottom" else H - v for v in SUPPLY_PINS]
    return {**out, VDD: [["m3", 4, v] for v in heights], GND: [["m3", X_GND, v] for v in heights]}


def abstract():
    """What build/abstract.json says about the block (section 7.8 of docs/ARCHITECTURE.md).

    "pins" and "blocked" are those of the form with the pins at the bottom. The other
    form has the same frame upside down, so a placer may use orientation 2 (flipped)
    for it. "bits" is where bit k of row r is: its lower left corner is at
    (x + k dx, y + r dy), in both forms. "templates" and "kinds" are for the page.
    """
    full = [[0, 0, W, H]]
    kinds = {}
    for name, pins_at in (("rom", "bottom"), ("rom_top", "top")):
        arrays, single = parts(pins_at)
        kinds[name] = {"w": W, "h": H, "arrays": arrays, "rects": single}
    return {"w": W, "h": H, "pins": pins(), "blocked": {"m1": full, "m2": full, "m3": full},
            "bits": {"x": x_of_bit(0), "y": y_of_row(0), "dx": P, "dy": -P, "nx": ROM_BITS, "ny": ROM_ROWS},
            "templates": {name: {"w": w, "h": h, "rects": s} for name, (w, h, s) in {**TILES, **WHOLE_BITS}.items()},
            "kinds": kinds}


def main():
    """Replace only our own entry: the cells and the other memory are written by their own programs."""
    known = {}
    if os.path.exists(ABSTRACT):
        with open(ABSTRACT) as f:
            known = json.load(f)
    known.setdefault("macros", {})["rom"] = abstract()
    os.makedirs(os.path.dirname(ABSTRACT), exist_ok=True)
    fresh = f"{ABSTRACT}.{os.getpid()}"
    with open(fresh, "w") as f:
        json.dump(known, f, separators=(",", ":"))
    os.replace(fresh, ABSTRACT)            # in one step: others read this file
    print(f"macros.rom written: {W} x {H}, {len(pins())} pins")


if __name__ == "__main__":
    main()
