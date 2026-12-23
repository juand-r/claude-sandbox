"""The RAM, which is also the screen: ram_block() of hw/macros.py as a drawing.

    .venv/bin/python layout/ram.py                      writes the key macros.ram of build/abstract.json
    .venv/bin/python layout/ram.py check [ROWS COLS]    design rules, and comparison with the schematic
    .venv/bin/python layout/ram.py pictures FOLDER      pictures to look at

For other programs:

    ram_shapes()            (width, height, shapes): the drawing as a list of shapes
    draw_ram(layout, name)  the same as a KLayout cell made of tiles; checks run on this one
    abstract()              outline, pins, places of the rows and columns, data for the page

The block is made of tiles that repeat, and of the wires that do not (wiring()):

    cell      26 x 52    one bit; two bits side by side are one square pixel
    plate     26 x 52    on top of the cells of the screen rows: the light of the pixel
    column    26 x 790   below each column: loads, read and write transistors
    driver    60 x 52    right of each row: makes the word line from the decoder's row line
    bit       16 x 52    right of that, eight in a row: one address bit of the decoder
    bit_gate  16 x 52    the transistor of that bit, on the true or on the complement line

Everything else comes from these: the flat list of shapes, the KLayout cell with
cells inside cells, the templates for the page and the abstract for the router.

Mirroring. Neighbours share contacts, so every second tile is turned over. Even
columns are mirrored in x: the two bits of a pixel meet at their ground line.
Odd rows are flipped in y: rows 0 and 1 share their bit line contacts, rows 1
and 2 their supply line. The last row therefore has its supply line at the
bottom, where the column circuits continue the same n-well.

Which wire runs where:
    m1  inside the tiles; vdd and gnd along every row
    m2  up and down: bit lines, ground, address lines
    m3  left to right: 96 data lines below the array, address lines to the right edge
    m4  up and down: supply over the drivers, taps of the select lines
    m5  the plates of the screen; below them supply bands and select lines
The word line stays in poly over the whole row. A real memory would run metal over it,
because poly is slow, but this chip has time: in a SPICE simulation of the farthest column
(tests/layout/test_ram.py) the data is there 15 ns after a row begins to open, and the bit
lines have recovered 60 ns after it closes. Half a clock cycle is 477 ns.
"""
import json
import os
import resource
import sys
import time
from typing import NamedTuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "hw")]

from check import drc, lvs  # noqa: E402
from macros import RAM_COLS, RAM_ROWS, ram_block  # noqa: E402
from rules import GRID, LAYERS, METALS, ROW_H, WIRE  # noqa: E402
from shapes import (draw, flip, label, mirror, new_layout, place, rect, render, square, stack,  # noqa: E402
                    translate, transpose)

GND, VDD = "gnd", "vdd"
HALF = WIRE // 2

CELL_W, CELL_H = 26, 52
COLUMN_H = 790                 # height of the column circuits below the array
DRIVER_W, BIT_W, ABITS = 60, 16, 8
LEFT = 8                       # free margin left of the array, for the n-well that reaches over its edge
TOP = 10                       # the same above row 0
RIGHT = 12                     # and right of the decoder; makes the width a multiple of 8
WORD, BYTE = 32, 8             # columns that share a word select line and a write line
SCREEN = 3, 4                  # three quarters of the rows carry plates: 144 of 192


# ---- tiles -------------------------------------------------------------------------
#
# Coordinates are inside the tile, in its normal (not turned) position. The name of
# a node is its role: "q" becomes q[17][3] when the tile is placed. Shapes on the
# edge of a tile reach over it and coincide with the same shapes of the neighbour.

def strip(layer, y0, y1, *parts):
    """A strip of diffusion cut by vertical gates: x, node, x, node, ... x. Node None is a channel."""
    return [rect(layer, a, y0, b, y1, node) for a, node, b in zip(parts[::2], parts[1::2], parts[2::2])]


def upright(layer, x0, x1, *parts):
    """The same standing: cut by horizontal gates, from bottom to top."""
    return transpose(strip(layer, x0, x1, *parts))


def supply_edge():
    """Where two tiles meet at the supply line: sources of the pull-ups, well tap between them. Around y = 0."""
    s = [rect("m1", 0, -2, CELL_W, 2, VDD), rect("ntap", 8, -2, 18, 2, VDD)]
    s += [rect("pdiff", x, -3, x + 4, 3, VDD) for x in (4, 18)]
    return s + [square("cont", x, 0, 2, VDD) for x in (6, 13, 20)]


def cell():
    """Six transistors: two inverters in a loop (nodes q and qb) and one switch to each bit line.

    From bottom to top: bit line contacts and substrate tap, word line, pull-downs,
    the two crossing wires of the loop, pull-ups, supply line.
    """
    s = [rect("nwell", -2, 26, CELL_W + 2, CELL_H + TOP)]
    # Switches (4/2, gate wl) below, pull-downs (8/2) above them; the ground contact is shared.
    s += upright("ndiff", 3, 7, -3, "bl", 3, None, 5, "q", 10)
    s += upright("ndiff", 20, 24, -3, "blb", 3, None, 5, "qb", 10)
    s += strip("ndiff", 10, 18, 3, "q", 8, None, 10, GND, 17, None, 19, "qb", 24)
    s += [rect("poly", 0, 3, CELL_W, 5, "wl")]
    # Weak pull-ups (4/4).
    s += upright("pdiff", 4, 8, 35, "q", 40, None, 44, VDD, 50)
    s += upright("pdiff", 18, 22, 35, "qb", 40, None, 44, VDD, 50)
    s += translate(supply_edge(), 0, CELL_H)
    # The gate of each inverter is the output of the other one.
    s += [rect("poly", 8, 8, 10, 34, "qb"), rect("poly", 9, 32, 11, 44, "qb"), rect("poly", 2, 40, 11, 44, "qb")]
    s += [rect("poly", 17, 8, 19, 30, "q"), rect("poly", 15, 28, 17, 44, "q"), rect("poly", 15, 40, 24, 44, "q")]
    s += stack("ndiff", "m1", 5, 14, "q") + stack("poly", "m1", 16, 28, "q") + stack("pdiff", "m1", 6, 37, "q")
    s += [rect("m1", 2, 12, 5, 39, "q"), rect("m1", 2, 26, 18, 30, "q")]
    s += stack("ndiff", "m1", 22, 14, "qb") + stack("poly", "m1", 10, 21, "qb") + stack("pdiff", "m1", 20, 37, "qb")
    s += [rect("m1", 21, 12, 24, 39, "qb"), rect("m1", 8, 19, 24, 23, "qb")]
    # Bit lines, and ground: a line up the pixel's middle and one along the row.
    s += [square("cont", 5, 0, 2, "bl"), rect("m1", 3, -2, 9, 2, "bl"), square("v1", 7, 0, 2, "bl")]
    s += stack("ndiff", "m2", 22, 0, "blb")
    s += [rect("m2", 5, 0, 9, CELL_H, "bl"), rect("m2", 20, 0, 24, CELL_H, "blb"), rect("m2", -2, 0, 2, CELL_H, GND)]
    s += stack("ptap", "m1", 14, 0, GND) + stack("ndiff", "m1", 14, 14, GND)
    s += [rect("m1", 12, -2, 16, 16, GND), rect("m1", 0, 5, CELL_W, 9, GND)] + stack("m1", "m2", 0, 7, GND)
    return s


PLATE = (2, 2, 24, 50)                                    # outline of the plate
SLOTS = ((11, 12, 15, 21), (11, 31, 15, 40))              # holes in it


def plate():
    """The light of one bit: a plate of metal 5 on node q. Two slots keep every part of it at
    most 10 wide. A solid plate would count as wide metal and have to stay 8 away from the next."""
    x0, y0, x1, y1 = PLATE
    (a, b, c, d), (_, e, _, f) = SLOTS
    s = [rect("m5", x0, y0, a, y1, "q"), rect("m5", c, y0, x1, y1, "q")]
    s += [rect("m5", a, lo, c, hi, "q") for lo, hi in ((y0, b), (d, e), (f, y1))]
    return s + stack("m1", "m5", 14, 28, "q")


# Depths where a select line has its tap in the middle of a pair of columns. The ground
# line of m2 leaves a gap there; wiring() closes it in all pairs without a tap.
WS_TAP, WE_TAP = 66, 106
TAPPED_START, TAPPED_END = (WS_TAP - 5, WE_TAP - 5), (WS_TAP + 5, WE_TAP + 5)


def column():
    """Below one column: two loads, the read circuit, the two write chains.

    Drawn from the array downwards, so y is the depth below the array here; it is
    turned over at the end. The read inverter follows the complement bit line blb.
    """
    s = [rect("nwell", -2, 0, CELL_W + 2, 40)] + supply_edge()
    s += [rect("m2", 5, 0, 9, 88, "bl"), rect("m2", 20, 0, 24, 124, "blb")]
    s += [rect("m2", -2, a, 2, b, GND) for a, b in zip((0, *TAPPED_END), (*TAPPED_START, 143))]
    # Loads (4/8), always on: their gate is one long poly line at ground.
    for x, node, via in ((6, "bl", 7), (20, "blb", 22)):
        s += upright("pdiff", x - 2, x + 2, 0, VDD, 5, None, 13, node, 18)
        s += [square("cont", x, 16, 2, node), rect("m1", x - 2, 14, via + 2, 18, node), square("v1", via, 16, 2, node)]
    s += [rect("poly", 0, 5, CELL_W, 13, GND)] + stack("poly", "m2", 0, 9, GND)
    # Read inverter: 16/2 in the well, 8/2 below it, gate blb, output x.
    s += upright("pdiff", 4, 20, 22, VDD, 27, None, 29, "x", 34)
    s += stack("pdiff", "m1", 14, 24, VDD) + [rect("m1", 12, 0, 15, 26, VDD)]
    s += [rect("poly", 2, 27, 24, 29, "blb"), rect("poly", 22, 27, 24, 53, "blb"), rect("poly", 8, 51, 24, 53, "blb")]
    s += stack("poly", "m2", 22, 38, "blb")
    s += stack("pdiff", "m1", 14, 32, "x") + stack("ndiff", "m1", 14, 48, "x")
    s += [rect("m1", 12, 30, 16, 50, "x"), rect("m1", 12, 46, 23, 50, "x"), rect("m1", 19, 46, 23, 61, "x")]
    # One strip holds its pull-down and the two transistors in series that pull the read line low.
    s += upright("ndiff", 10, 18, 46, "x", 51, None, 53, GND, 59, None, 61, "xa", 65, None, 67, "rdl", 72)
    s += [rect("poly", 8, 59, 23, 61, "x")] + stack("poly", "m1", 21, 59, "x")
    s += [rect("poly", 0, 65, 24, 67, "ws")] + stack("ndiff", "m2", 14, 70, "rdl")
    s += stack("ndiff", "m1", 14, 56, GND) + stack("ptap", "m2", 0, 56, GND) + [rect("m1", 0, 54, 16, 58, GND)]
    # Write chains (16/2 each): dn pulls bl low, d pulls blb low, both only while we is high.
    for top, gate, middle, line, out, down in ((78, "dn", "wb", "bl", 7, 7), (114, "d", "wa", "blb", 22, 22)):
        s += strip("ndiff", top, top + 16, 0, GND, 3, None, 5, middle, 10, None, 12, line, 17)
        for y in (top + 4, top + 12):
            s += stack("ndiff", "m1", 0, y, GND) + stack("ndiff", "m1", 15, y, line)
        s += [rect("m1", -2, top + 2, 2, top + 14, GND), rect("m1", 13, top + 2, 17, top + 14, line), square("v1", 0, top + 8, 2, GND)]
        s += [rect("m1", min(out, 15) - 2, top + 6, max(out, 15) + 2, top + 10, line), square("v1", out, top + 8, 2, line)]
        s += [rect("poly", 3, top - 2, 5, top + 21, gate)] + stack("poly", "m1", 4, top + 19, gate)
        s += [rect("m1", 2, top + 17, down + 2, top + 21, gate)] + stack("m1", "m2", down, top + 19, gate)
    s += [rect("poly", 10, 76, 12, 132, "we"), rect("poly", 0, 105, 24, 107, "we")]
    s += [rect("m1", 0, 139, CELL_W, 143, GND)] + stack("ptap", "m2", 0, 141, GND)
    return flip(s, COLUMN_H)


def driver():
    """Right of one row: the decoder's load and disable transistor, and two inverters.

    r (row line of the decoder) -> rn -> wl. The word line comes in from the left in poly.
    """
    s = [rect("nwell", 0, 24, 56, CELL_H + TOP)]          # the well of the last cell reaches into it
    s += [rect("m1", 8, -2, DRIVER_W, 2, GND), rect("m1", 0, 50, 51, 54, VDD)]
    s += [rect("m4", 2, 0, 16, CELL_H, GND), rect("m4", 22, 0, 38, CELL_H, VDD)]
    s += stack("ptap", "m4", 12, 0, GND) + stack("ptap", "m1", 40, 0, GND)
    s += stack("ntap", "m4", 26, CELL_H, VDD) + stack("ntap", "m4", 34, CELL_H, VDD)
    # The strong inverter has two gates (32/2 and 16/2 in all), the other one gate (16/2 and 8/2).
    for layer, y0, y1, rail in (("ndiff", 10, 18, GND), ("pdiff", 30, 46, VDD)):
        s += strip(layer, y0, y1, 10, rail, 15, None, 17, "wl", 23, None, 25, rail, 33, None, 35, "rn", 40)
        for y in range(y0 + 4, y1, 8):
            for x, node in ((12, rail), (20, "wl"), (28, rail), (38, "rn")):
                s += stack(layer, "m1", x, y, node)
    for x in (12, 28):
        s += [rect("m1", x - 2, 0, x + 2, 16, GND), rect("m1", x - 2, 32, x + 2, 52, VDD)]
    s += [rect("m1", 18, 12, 22, 44, "wl"), rect("m1", 3, 22, 22, 26, "wl"), rect("m1", 3, 5, 7, 26, "wl")]
    s += [rect("poly", 0, 3, 7, 5, "wl"), rect("poly", 3, 3, 7, 9, "wl")] + stack("poly", "m1", 5, 7, "wl")
    s += [rect("poly", x, 8, x + 2, 48, node) for x, node in ((15, "rn"), (23, "rn"), (33, "r"))]
    s += [rect("poly", 15, 23, 29, 25, "rn")] + stack("poly", "m1", 27, 24, "rn")
    s += [rect("m1", 36, 12, 40, 44, "rn"), rect("m1", 25, 22, 40, 26, "rn")]
    s += [rect("poly", 33, 23, 49, 25, "r")] + stack("poly", "m1", 47, 24, "r")
    # Load of the row line (4/8), and the transistor that holds it low while the block is off (4/2).
    s += upright("pdiff", 45, 49, 34, "r", 40, None, 48, VDD, 56)
    s += stack("pdiff", "m1", 47, 37, "r") + stack("pdiff", "m1", 47, CELL_H, VDD) + [rect("m1", 45, 22, 49, 39, "r")]
    s += strip("ndiff", 12, 16, 50, GND, 55, None, 57, "r", DRIVER_W + 3)
    s += stack("ndiff", "m1", 52, 14, GND) + [rect("m1", 50, 0, 54, 16, GND)]
    s += [rect("poly", 43, 40, 58, 48, "dis"), rect("poly", 55, 10, 57, 42, "dis")]
    s += stack("poly", "m2", 56, 44, "dis") + [rect("m2", 54, 0, 58, CELL_H, "dis")]
    # The row line goes on to the decoder.
    s += [rect("m1", 45, 22, DRIVER_W, 26, "r"), rect("m1", DRIVER_W - 2, 12, DRIVER_W + 2, 26, "r")]
    return s + [square("cont", DRIVER_W, 14, 2, "r")]


def bit():
    """One address bit of the decoder: the true line at, the complement ac, and a piece of the row line."""
    s = [rect("m2", 2, 0, 6, CELL_H, "at"), rect("m2", 10, 0, 14, CELL_H, "ac")]
    s += [rect("m1", 0, -2, BIT_W, 2, GND), rect("m1", 0, 22, BIT_W, 26, "r")] + stack("ptap", "m1", 8, 0, GND)
    s += strip("ndiff", 12, 16, -3, "r", 7, None, 9, GND, BIT_W + 3)
    s += [square("cont", 0, 14, 2, "r"), rect("m1", -2, 12, 2, 26, "r")]
    return s + [square("cont", BIT_W, 14, 2, GND), rect("m1", BIT_W - 2, 0, BIT_W + 2, 16, GND)]


def bit_gate(line):
    """The transistor (4/2) that pulls the row line low while `line` is high."""
    s = [rect("poly", 7, 10, 9, 33, line), rect("poly", 2, 29, 9, 33, line)] + stack("poly", "m2", 4, 31, line)
    return s if line == "at" else mirror(s, BIT_W)


# ---- the block -----------------------------------------------------------------------

class Tiles(NamedTuple):
    """One tile many times. Tile (i, j) has its lower left corner at (x + i dx, y + j dy).

    flipx and flipy say which tiles are turned over: "none", "odd" or "even". when: None,
    or "row0" / "row1": only where bit i of the row number j is 0 / 1.
    """
    template: str
    shapes: list
    w: int
    h: int
    x: int
    y: int
    dx: int
    dy: int
    nx: int
    ny: int
    flipx: str = "none"
    flipy: str = "none"
    when: str = None

    def used(self, i, j):
        return self.when is None or (j >> i & 1) == (self.when == "row1")

    def turned(self, i, j):
        return self.flipx == ("even", "odd")[i & 1], self.flipy == ("even", "odd")[j & 1]


def node(role, i, j):
    """Name in the schematic of a tile's node. i counts columns (or address bits), j rows."""
    if role in (None, GND, VDD, "dis"):
        return role
    if role in ("q", "qb"):
        return f"{role}[{j}][{i}]"
    if role in ("wl", "r", "rn"):
        return f"{role}[{j}]"
    return f"{role}[{i // WORD if role == 'ws' else i // BYTE if role == 'we' else i % WORD if role in ('d', 'dn', 'rdl') else i}]"


def size(rows, cols):
    return LEFT + cols * CELL_W + DRIVER_W + ABITS * BIT_W + RIGHT, COLUMN_H + rows * CELL_H + TOP


def tiles(rows, cols):
    """Everything that repeats. Row 0 is at the top, column 0 at the left."""
    assert rows % 2 == 0 and cols % WORD == 0, "rows come in pairs, columns in words of 32"
    top, right = COLUMN_H + (rows - 1) * CELL_H, LEFT + cols * CELL_W
    grid = dict(y=top, dy=-CELL_H, flipy="odd")
    cells = dict(w=CELL_W, h=CELL_H, x=LEFT, dx=CELL_W, nx=cols, flipx="even", **grid)
    bits = dict(w=BIT_W, h=CELL_H, x=right + DRIVER_W, dx=BIT_W, nx=ABITS, ny=rows, flipx="odd", **grid)
    return [
        Tiles("ram_cell", cell(), ny=rows, **cells),
        Tiles("ram_plate", plate(), ny=rows * SCREEN[0] // SCREEN[1], **cells),
        Tiles("ram_column", column(), CELL_W, COLUMN_H, LEFT, 0, CELL_W, COLUMN_H, cols, 1, flipx="even"),
        Tiles("ram_driver", driver(), DRIVER_W, CELL_H, right, dx=DRIVER_W, nx=1, ny=rows, **grid),
        Tiles("ram_dec", bit(), **bits),
        Tiles("ram_dec_at", bit_gate("at"), when="row0", **bits),
        Tiles("ram_dec_ac", bit_gate("ac"), when="row1", **bits),
    ]


# Wires below the array. Depths are counted from the array downwards; all lie on routing tracks.
READ_LINES = [d for d in range(10, 275, GRID) if d not in (WS_TAP, WE_TAP)]     # rdl, over the column circuits
WRITE_LINES = range(786, 281, -GRID)                                           # d and dn in turn, below them
SELECT_LINES = range(594, 281, -GRID)                                          # ws and we on m5, over the write lines
VDD_BAND, GND_BAND = (-20, 40), (48, 266)                                      # m5, over the column circuits
WE_PAIR, WS_PAIR = 1, 2        # which pair of columns of a byte, and of a word, has the tap of the select line
SUPPLY_ROWS = 8                # one vdd and one gnd pin for so many rows


def wiring(rows, cols):
    """The wires that do not repeat, and the pins: {name: [[layer, x, y], ...]}."""
    w, h = size(rows, cols)
    right, edge = LEFT + cols * CELL_W, w - HALF
    s, pins = [], {}

    def pin_line(name, layer, x, y):
        """A wire from x to a pin at the right edge."""
        s.append(rect(layer, x - HALF, y - HALF, edge, y + HALF, name))
        pins.setdefault(name, []).append([layer, edge - HALF, y])

    def drop(name, x, a, b, layer="m2"):
        """A wire up or down between two depths, with a via to the layer above at b."""
        y0, y1 = sorted((COLUMN_H - a, COLUMN_H - b))
        s.append(rect(layer, x - HALF, y0 - HALF, x + HALF, y1 + HALF, name))
        s.extend(stack(layer, {"m2": "m3", "m4": "m5"}[layer], x, COLUMN_H - b, name))

    # Data lines, bit 31 at the top as in the datapath, and the drops from every column.
    depth = {}
    for k in range(WORD):
        depth["rdl", k], depth["d", k], depth["dn", k] = READ_LINES[WORD - 1 - k], WRITE_LINES[2 * k], WRITE_LINES[2 * k + 1]
        for name in ("rdl", "d", "dn"):
            pin_line(f"{name}[{k}]", "m3", LEFT + HALF, COLUMN_H - depth[name, k])
    for c in range(cols):
        for name, u, start in (("rdl", 14, 70), ("d", 22, 133), ("dn", 7, 97)):
            x = LEFT + c * CELL_W + (u if c % 2 else CELL_W - u)
            drop(node(name, c, 0), x, start, depth[name, c % WORD])

    # Select lines: poly along a byte or a word, one tap in the middle of a pair, m4 down, m5 to the right.
    names = [f"ws[{i}]" for i in range(cols // WORD)] + [f"we[{i}]" for i in range(cols // BYTE)]
    for name, d in zip(names, SELECT_LINES):
        depth[name] = d
    for p in range(cols // 2):
        x = LEFT + (2 * p + 1) * CELL_W
        for role, tap, pairs, mine in (("ws", WS_TAP, WORD // 2, WS_PAIR), ("we", WE_TAP, BYTE // 2, WE_PAIR)):
            name, y = f"{role}[{p // pairs}]", COLUMN_H - tap
            if p % pairs:                              # joined to the pair on its left
                s.append(rect("poly", x - CELL_W - 2, y - 1, x - CELL_W + 2, y + 1, name))
            if p % pairs == mine:
                s.extend(stack("poly", "m4", x, y, name))
                drop(name, x, tap, depth[name], "m4")
                pin_line(name, "m5", x, COLUMN_H - depth[name])
            else:                                      # no tap here: ground goes on
                s.append(rect("m2", x - HALF, y - 5, x + HALF, y + 5, GND))
                if role == "ws":
                    s.extend(stack("m2", "m5", x, y, GND))

    # Supply: bands of m5 under the array, straps of m4 over the drivers.
    for name, (a, b) in ((VDD, VDD_BAND), (GND, GND_BAND)):
        s.append(rect("m5", LEFT, COLUMN_H - b, edge, COLUMN_H - a, name))
    for c in range(cols):
        s.extend(stack("m1", "m5", LEFT + c * CELL_W + (14 if c % 2 else CELL_W - 14), COLUMN_H, VDD))
    s.append(rect("m4", right + 2, COLUMN_H - GND_BAND[1], right + 16, COLUMN_H, GND))
    s.append(rect("m4", right + 22, COLUMN_H - VDD_BAND[1], right + 38, COLUMN_H, VDD))
    for name, xs, (a, b) in ((GND, (5, 13), GND_BAND), (VDD, (26, 34), VDD_BAND)):
        s += [square("v4", right + x, COLUMN_H - d, 2, name) for x in xs for d in range(a + 4, b - 2, GRID)]
    for name, depths in ((VDD, (34, 10, -14)), (GND, (258, 210, 162, 114, 66))):
        pins[name] = [["m5", edge - HALF, COLUMN_H - d] for d in depths]
    # Pins of the rows. Rails lie 2 off the tracks, so these wires touch the vias from one side.
    for name, x, first, off in ((VDD, 34, 4, -2), (GND, 12, 5, 2)):
        for r in range(first, rows + 1, SUPPLY_ROWS):
            pin_line(name, "m3", right + x, COLUMN_H + r * CELL_H + off)

    # Address lines come down in m2 and leave over the last three rows.
    bits = right + DRIVER_W
    lines = [("dis", bits - 4)]
    for k in range(ABITS):
        lines += [(f"at[{k}]", bits + k * BIT_W + (12 if k % 2 else 4)), (f"ac[{k}]", bits + k * BIT_W + (4 if k % 2 else 12))]
    for n, (name, x) in enumerate(lines):
        y = COLUMN_H + 6 + n * GRID
        s.extend(stack("m2", "m3", x, y, name))
        pin_line(name, "m3", x, y)
    return s, pins


# ---- the block as shapes, as KLayout cells, as data for others -----------------------------

def ram_shapes(rows=RAM_ROWS, cols=RAM_COLS):
    """(width, height, shapes) of the whole block, with the node names of ram_block()."""
    out = wiring(rows, cols)[0]
    for t in tiles(rows, cols):
        ways = {(mx, my): turn(t.shapes, t, mx, my) for mx in (False, True) for my in (False, True)}
        roles = {s[5] for s in t.shapes}
        for j in range(t.ny):
            for i in range(t.nx):
                if t.used(i, j):
                    x, y, name = t.x + i * t.dx, t.y + j * t.dy, {role: node(role, i, j) for role in roles}
                    out += [(l, a + x, b + y, c + x, d + y, name[n]) for l, a, b, c, d, n in ways[t.turned(i, j)]]
    return *size(rows, cols), list(dict.fromkeys(out))          # neighbours draw what they share twice


def turn(shapes, tile, mirrored, flipped):
    shapes = mirror(shapes, tile.w) if mirrored else shapes
    return flip(shapes, tile.h) if flipped else shapes


# One point of every node, by tile: (layer, x, y, role).
NAMES = {"ram_cell": [("m1", 10, 28, "q"), ("m1", 14, 21, "qb")],
         "ram_column": [("m2", 7, COLUMN_H - 24, "bl"), ("m2", 22, COLUMN_H - 24, "blb"), ("m1", 14, COLUMN_H - 40, "x"),
                        ("ndiff", 14, COLUMN_H - 63, "xa"), ("ndiff", 7, COLUMN_H - 86, "wb"), ("ndiff", 7, COLUMN_H - 122, "wa")],
         "ram_driver": [("m1", 20, 28, "wl"), ("m1", 32, 24, "rn"), ("m1", 47, 30, "r")]}


def ram_names(rows=RAM_ROWS, cols=RAM_COLS):
    """[(layer, x, y, node)]: one point for every node of the schematic, for labels. Pins are at their pins."""
    out = []
    for t in tiles(rows, cols):
        for layer, u, v, role in NAMES.get(t.template, []):
            for j in range(t.ny):
                for i in range(t.nx):
                    mx, my = t.turned(i, j)
                    out.append((layer, t.x + i * t.dx + (t.w - u if mx else u), t.y + j * t.dy + (t.h - v if my else v), node(role, i, j)))
    return out + [(layer, x, y, name) for name, points in wiring(rows, cols)[1].items() for layer, x, y in points]


def draw_ram(layout, name="RAM", rows=RAM_ROWS, cols=RAM_COLS):
    """The same drawing as a new KLayout cell made of tiles, with a label on every node."""
    top = draw(layout, name, wiring(rows, cols)[0])
    for t in tiles(rows, cols):
        child = draw(layout, f"{name}_{t.template}", t.shapes)
        if t.when:
            for j in range(t.ny):
                for i in range(t.nx):
                    if t.used(i, j):
                        mx, my = t.turned(i, j)
                        place(top, child, t.x + i * t.dx, t.y + j * t.dy, t.w, t.h, mx, my)
            continue
        for j in range(min(2, t.ny)):                  # one array for each way a tile is turned
            for i in range(min(2, t.nx)):
                mx, my = t.turned(i, j)
                place(top, child, t.x + i * t.dx, t.y + j * t.dy, t.w, t.h, mx, my,
                      nx=len(range(i, t.nx, 2)), ny=len(range(j, t.ny, 2)), dx=2 * t.dx, dy=2 * t.dy)
    for layer, x, y, node_name in ram_names(rows, cols):
        label(top, layer, x, y, node_name)
    return top


def clip(shapes, x0, y0, x1, y1):
    """The parts of the shapes inside a box."""
    cut = [(l, max(a, x0), max(b, y0), min(c, x1), min(d, y1), n) for l, a, b, c, d, n in shapes]
    return [s for s in cut if s[1] < s[3] and s[2] < s[4]]


# Tiles reach over their edge into the neighbour, which draws the same there. At these sides there is none.
OPEN_SIDES = {"ram_cell": ("left", "top"), "ram_column": ("left", "right"), "ram_driver": ("top", "bottom"), "ram_dec": ("right",)}


def overhang(t):
    """What reaches over the outer edge of an array of tiles, on its open sides."""
    x0, x1, y0, y1 = t.x, t.x + t.nx * t.dx, t.y + min(0, (t.ny - 1) * t.dy), t.y + max(0, (t.ny - 1) * t.dy) + t.h
    far = t.h + t.w + max(x1, y1)
    beyond = {"left": (-far, -far, x0, far), "right": (x1, -far, far, far), "bottom": (-far, -far, far, y0), "top": (-far, y1, far, far)}
    border = {"left": (range(1), range(t.ny)), "right": (range(t.nx - 1, t.nx), range(t.ny)),
              "top": (range(t.nx), range(1)), "bottom": (range(t.nx), range(t.ny - 1, t.ny))}      # row 0 is at the top
    out = []
    for side in OPEN_SIDES.get(t.template, ()):
        for i in border[side][0]:
            for j in border[side][1]:
                own = translate(turn(t.shapes, t, *t.turned(i, j)), t.x + i * t.dx, t.y + j * t.dy)
                out += [(*s[:5], node(s[5], i, j)) for s in clip(own, *beyond[side])]
    return out


def page(rows=RAM_ROWS, cols=RAM_COLS):
    """The block for the page: (templates, arrays, rects).

    templates: {name: {"w", "h", "rects": [[layer, x0, y0, x1, y1, role], ...]}}, cut at the edge of the tile.
    arrays: which template stands where, how often and how it is turned (see Tiles).
    rects: everything that is in no array, with node names instead of roles.
    Arrays and rects together are the drawing, with one exception: ram_plate has its outline
    as one rectangle, because the page draws a plate as one piece of light. The slots are listed beside it.
    """
    templates, arrays, rects = {}, [], [list(s) for s in wiring(rows, cols)[0]]
    for t in tiles(rows, cols):
        shapes = t.shapes
        if t.template == "ram_plate":
            shapes = [s for s in shapes if s[0] != "m5"] + [rect("m5", *PLATE, "q")]
        templates[t.template] = {"w": t.w, "h": t.h, "rects": [list(s) for s in clip(shapes, 0, 0, t.w, t.h)]}
        arrays.append({k: getattr(t, k) for k in ("template", "x", "y", "dx", "dy", "nx", "ny", "flipx", "flipy")} | ({"when": t.when} if t.when else {}))
        rects += [list(s) for s in overhang(t)]
    templates["ram_plate"]["slots"] = [list(s) for s in SLOTS]
    return templates, arrays, rects


def abstract(rows=RAM_ROWS, cols=RAM_COLS):
    """The key macros.ram of build/abstract.json: what the router needs, and what the page needs."""
    w, h = size(rows, cols)
    templates, arrays, rects = page(rows, cols)
    first = arrays[0]
    return {"w": w, "h": h, "pins": wiring(rows, cols)[1], "blocked": {m: [[0, 0, w, h]] for m in METALS},
            "cell": {"w": CELL_W, "h": CELL_H, "screen_rows": rows * SCREEN[0] // SCREEN[1]},
            "column_x": [first["x"] + c * first["dx"] for c in range(cols)],         # left edge of column c
            "row_y": [first["y"] + r * first["dy"] for r in range(rows)],            # lower edge of row r
            "templates": templates, "arrays": arrays, "rects": rects}


# ---- command line --------------------------------------------------------------------------

def check(rows, cols):
    start = time.time()
    top = draw_ram(new_layout(), rows=rows, cols=cols)
    violations = drc(top)
    print(f"{rows} rows, {cols} columns: {len(violations)} design rule violations, {time.time() - start:.0f} s", flush=True)
    for v in violations:
        print("  ", v)
    report = lvs(top, *ram_block(rows, cols))
    memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6             # Linux counts in kilobytes
    print(f"{str(report)[:4000]}\n{time.time() - start:.0f} s in all, at most {memory:.1f} GB of memory")
    return not violations and report.ok


def pictures(folder):
    """A cell, two pixels with their plates, and the lower right corner of a small block."""
    def show(name, box, layers=LAYERS):
        render(draw_ram(new_layout(), rows=8, cols=32), os.path.join(folder, name), box, layers=layers, names=False)

    x, y, right = LEFT + 2 * CELL_W, COLUMN_H + 6 * CELL_H, LEFT + 32 * CELL_W
    below_plates = LAYERS[:LAYERS.index("v2")]
    show("ram_cell.png", (x + CELL_W - 2, y - 2, x + 2 * CELL_W + 2, y + CELL_H + 2), below_plates)
    show("ram_pixels.png", (x - 4, y - 4, x + 4 * CELL_W + 4, y + CELL_H + 4))
    show("ram_corner.png", (right - 270, COLUMN_H - 320, right + 208, COLUMN_H + 160))
    show("ram_column.png", (x, COLUMN_H - 150, x + 4 * CELL_W, COLUMN_H + 4), below_plates)
    show("ram_driver.png", (right - 8, COLUMN_H, right + 98, COLUMN_H + 2 * CELL_H), below_plates)


def write(path):
    """Replaces the key macros.ram and leaves everything else in the file as it is."""
    data = {}
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
    data.setdefault("row_h", ROW_H)
    data.setdefault("macros", {})["ram"] = abstract()
    fresh = f"{path}.{os.getpid()}"
    with open(fresh, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    os.replace(fresh, path)                            # in one step: others read this file


def main(args):
    if args[:1] == ["check"]:
        return 0 if check(*(map(int, args[1:3]) if len(args) > 1 else (RAM_ROWS, RAM_COLS))) else 1
    if args[:1] == ["pictures"] and len(args) == 2:
        pictures(args[1])
        return 0
    if args:
        print(__doc__)
        return 2
    write(os.path.join(ROOT, "build", "abstract.json"))
    print("macros.ram written: %d x %d, %d pins" % (*size(RAM_ROWS, RAM_COLS), len(wiring(RAM_ROWS, RAM_COLS)[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
