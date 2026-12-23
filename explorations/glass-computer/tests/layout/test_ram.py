"""Tests of the drawing of the RAM, layout/ram.py.

    .venv/bin/python -m pytest -q tests/layout/test_ram.py     about a minute and a half
    .venv/bin/python tests/layout/test_ram.py                  prints the numbers of the electrical check
    .venv/bin/python layout/ram.py check                       the whole block: four minutes, 2.2 GB of memory

The whole block has 49152 cells, too many for a test that runs often. Two slices of it
contain everything that depends on the size: four rows with all columns, and all rows
with one word.

The electrical check needs ngspice. See the second half of this file.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter, defaultdict
from dataclasses import replace

import klayout.db as kdb
import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, d) for d in ("layout", "hw", "tsim")]
import ram                                                                       # noqa: E402
from cells import CELLS, GND, L_WEAK, VDD, W_ACCESS, W_WEAK, WP, Fet, fets       # noqa: E402
from check import drc, lvs                                                       # noqa: E402
from macros import RAM_COLS, RAM_ROWS, ram_block                                 # noqa: E402
from process import LAMBDA_UM, NEIGHBOURS, SUPPLY, WIRE, wire_ff                 # noqa: E402
from rules import GRID, LAYERS, METALS, WIDE_SPACE                               # noqa: E402
from shapes import flip, layer_info, mirror, new_layout, rect, translate         # noqa: E402

SCREEN_ROWS = 144


# ---- design rules, and comparison with the schematic --------------------------------------

@pytest.mark.parametrize("rows, cols", [(4, RAM_COLS), (RAM_ROWS, 32)])
def test_a_slice_is_clean_and_equals_the_schematic(rows, cols):
    top = ram.draw_ram(ram.new_layout(), rows=rows, cols=cols)
    assert drc(top) == []
    report = lvs(top, *ram_block(rows, cols))
    assert report.ok, str(report)


def regions(shapes):
    """layer -> everything drawn in it, as one KLayout region."""
    boxes = defaultdict(list)
    for layer, x0, y0, x1, y1, _ in shapes:
        boxes[layer].append(kdb.Box(x0, y0, x1, y1))
    return {layer: kdb.Region(boxes[layer]).merged() for layer in LAYERS}


def test_the_list_of_shapes_is_the_same_drawing_as_the_cell():
    rows, cols = 4, 64
    _, _, shapes = ram.ram_shapes(rows, cols)
    top = ram.draw_ram(new_layout(), rows=rows, cols=cols)
    for layer, region in regions(shapes).items():
        other = kdb.Region(top.begin_shapes_rec(top.layout().layer(layer_info(layer))))
        assert (region ^ other).is_empty(), layer
    assert len(set(shapes)) == len(shapes), "a shape is listed twice"
    # Here every shape carries a name, so this finds a wrong name on any of them.
    report = lvs(shapes, *ram_block(rows, cols))
    assert report.ok, str(report)


def small():
    rows, cols = 4, 32
    return (*ram.ram_shapes(rows, cols), ram_block(rows, cols))


def without(shapes, wanted):
    left = [s for s in shapes if not wanted(s)]
    assert len(left) < len(shapes), "nothing to take away"
    return left


def cut_between(layer, node, y0, y1):
    """The first cut of this layer and node between two heights."""
    return lambda shapes: next(s for s in shapes if s[0] == layer and s[5] == node and y0 <= s[2] and s[4] <= y1)


def lost_word_line_contact(shapes):
    right = ram.LEFT + 32 * ram.CELL_W
    return without(shapes, lambda s: s[0] == "cont" and s[5] == "wl[2]" and right <= s[1] and s[3] <= right + 8)


def lost_bit_line_via(shapes):
    via = cut_between("v1", "bl[5]", 0, ram.COLUMN_H - 60)(shapes)
    return without(shapes, lambda s: s == via)


def drop_on_the_wrong_line(shapes):
    """The wire from a write transistor ends one line further: on dn[3] and not on d[3]."""
    via = cut_between("v2", "d[3]", 0, ram.COLUMN_H)(shapes)
    line = next(s for s in shapes if s[0] == "m3" and s[5] == "dn[3]")
    return without(shapes, lambda s: s == via) + [("v2", via[1], line[2] + 1, via[3], line[2] + 3, None)]


def wrong_address_bit(shapes):
    """Row 0 listens to ac[2] and no longer to at[2]: it would open for row 4."""
    x, y = ram.LEFT + 32 * ram.CELL_W + ram.DRIVER_W + 2 * ram.BIT_W, ram.COLUMN_H + 3 * ram.CELL_H
    right, wrong = (translate(ram.bit_gate(line), x, y) for line in ("at", "ac"))
    places = {s[:5] for s in right}
    return without(shapes, lambda s: s[:5] in places) + [(*s[:5], "ac[2]") for s in wrong]


def broken_ground(shapes):
    """The ground of the write transistors loses its line in metal 2."""
    return without(shapes, lambda s: s[0] == "m2" and s[5] == GND and s[4] == ram.COLUMN_H - ram.TAPPED_END[1])


def swollen_plate(shapes):
    """One plate of the screen is two wider and comes too close to the next one."""
    x0, y0, x1, y1 = ram.PLATE
    bar = next(s for s in shapes if s[0] == "m5" and s[5] == "q[0][1]" and s[4] - s[2] == y1 - y0 and s[1] == ram.LEFT + ram.CELL_W + x0)
    return shapes + [(bar[0], bar[1] - 2, *bar[2:])]


@pytest.mark.parametrize("damage, complaint", [
    (lost_word_line_contact, r"open: wl\[2\]"), (lost_bit_line_via, r"open: bl\[5\]"), (drop_on_the_wrong_line, r"dn?\[3\] and dn?\[3\] are connected"),
    (wrong_address_bit, r"only in the layout: n transistor, gate ac\[2\] 4/2, from gnd to r\[0\]"), (broken_ground, "open: gnd"), (swollen_plate, r"26\.2")])
def test_damage_is_found(damage, complaint):
    """What the checks above are worth: the same drawing with one small mistake."""
    _, _, shapes, schematic = small()
    shapes = damage(shapes)
    found = "\n".join([*map(str, drc(shapes, limit=5)), str(lvs(shapes, *schematic))])
    assert re.search(complaint, found), found[:2000]


# ---- what the router and the page are told ----------------------------------------------------

def test_a_wire_from_outside_reaches_every_pin():
    rows, cols, reach = 16, 32, 5 * GRID
    w, h, shapes = ram.ram_shapes(rows, cols)
    schematic, names = ram_block(rows, cols)
    pins = ram.abstract(rows, cols)["pins"]
    assert w % GRID == h % GRID == 0
    assert set(pins) == {*names, GND, VDD}
    assert all(len(pins[n]) == 1 for n in names)
    for name, points in pins.items():
        for layer, x, y in points:
            assert layer in ("m3", "m5") and x % GRID == y % GRID == GRID // 2, (name, layer, x, y)
            shapes.append(rect(layer, x - 2, y - 2, w + reach, y + 2, name))     # as the router draws it
    assert drc(shapes) == []
    report = lvs(shapes, schematic, names)                                       # a wire on the wrong line would be a short
    assert report.ok, str(report)


def test_other_wires_may_come_as_close_as_the_router_lets_them():
    """The router stays as far from the outline of a block as from a wide piece of metal."""
    w, h, shapes = ram.ram_shapes(4, 32)
    for m in METALS:
        d, far = int(WIDE_SPACE[m]), 30
        shapes += [rect(m, -d - far, -d - far, w + d + far, -d), rect(m, -d - far, h + d, w + d + far, h + d + far),
                   rect(m, -d - far, -d, -d, h + d), rect(m, w + d, -d, w + d + far, h + d)]
    assert drc(shapes) == []


def test_the_pixels_are_where_the_abstract_says():
    """Section 5 of the contract: a pixel is two cells side by side, 52 x 52, row 0 at the
    top, column 0 at the left. Rows 0 to 143 carry plates and the others none."""
    data = ram.abstract()
    x, y = data["column_x"], data["row_y"]
    assert (data["cell"]["w"], data["cell"]["h"], data["cell"]["screen_rows"]) == (26, 52, SCREEN_ROWS)
    assert x == [x[0] + 26 * c for c in range(RAM_COLS)] and y == [y[0] - 52 * r for r in range(RAM_ROWS)]
    plates = {}
    for layer, x0, y0, x1, y1, node in ram.ram_shapes()[2]:
        if layer == "m5" and node.startswith("q["):
            a, b, c, d = plates.get(node, (x0, y0, x1, y1))
            plates[node] = min(a, x0), min(b, y0), max(c, x1), max(d, y1)
    assert plates == {f"q[{r}][{c}]": (x[c] + 2, y[r] + 2, x[c] + 24, y[r] + 50) for r in range(SCREEN_ROWS) for c in range(RAM_COLS)}


# Names of the nodes in the tile at column i and row j of its array, by role.
WHOLE = {role: "{0}[{2}][{1}]" for role in ("q", "qb")} | {role: "{0}[{2}]" for role in ("wl", "r", "rn")}
WHOLE |= {role: "{0}[{1}]" for role in ("bl", "blb", "x", "xa", "wa", "wb", "at", "ac")}


def name_of(role, i, j):
    if role in WHOLE:
        return WHOLE[role].format(role, i, j)
    number = {"ws": i // 32, "we": i // 8, "d": i % 32, "dn": i % 32, "rdl": i % 32}
    return f"{role}[{number[role]}]" if role in number else role


def put_together(data):
    """The block as the page draws it from the abstract (web/src/data.js, placeArrays)."""
    out = [tuple(s) for s in data["rects"]]
    for a in data["arrays"]:
        t = data["templates"][a["template"]]
        tile = [tuple(s) for s in t["rects"]]
        for j in range(a["ny"]):
            for i in range(a["nx"]):
                if "when" in a and (j >> i & 1) != {"row0": 0, "row1": 1}[a["when"]]:
                    continue
                shapes = mirror(tile, t["w"]) if a["flipx"] == ("even", "odd")[i % 2] else tile
                shapes = flip(shapes, t["h"]) if a["flipy"] == ("even", "odd")[j % 2] else shapes
                out += [(*s[:5], name_of(s[5], i, j)) for s in translate(shapes, a["x"] + i * a["dx"], a["y"] + j * a["dy"])]
    return out


def test_the_page_gets_the_same_drawing():
    """Except for the slots in the plates, which the page is told about but which are not cut out."""
    rows, cols = 4, 64
    data = json.loads(json.dumps(ram.abstract(rows, cols)))
    seen = put_together(data)
    page, drawn = regions(seen), regions(ram.ram_shapes(rows, cols)[2])
    for layer in LAYERS:
        assert (drawn[layer] - page[layer]).is_empty(), layer
        extra = page[layer] - drawn[layer]
        if layer == "m5":
            plates = data["arrays"][1]
            slots = {(plates["x"] + i * 26 + a, plates["y"] - j * 52 + b, plates["x"] + i * 26 + c, plates["y"] - j * 52 + d)
                     for i in range(cols) for j in range(plates["ny"]) for a, b, c, d in data["templates"]["ram_plate"]["slots"]}
            assert {(b.left, b.bottom, b.right, b.top) for b in (p.bbox() for p in extra.each())} == slots
        else:
            assert extra.is_empty(), layer
    report = lvs(seen, *ram_block(rows, cols))                                   # the roles are right, too
    assert report.ok, str(report)


def test_writing_the_abstract_keeps_what_others_wrote(tmp_path):
    path = tmp_path / "abstract.json"
    path.write_text(json.dumps({"row_h": 80, "cells": {"INV": {"w": 16}}, "macros": {"rom": {"w": 464}, "ram": {"w": 1}}}))
    ram.write(path)
    data = json.loads(path.read_text())
    assert data["cells"] == {"INV": {"w": 16}} and data["macros"]["rom"] == {"w": 464}
    assert data["macros"]["ram"] == json.loads(json.dumps(ram.abstract()))
    assert os.listdir(tmp_path) == ["abstract.json"]


# ---- electrical check ----------------------------------------------------------------------------
#
# ngspice simulates one column: two rows with their decoders and word line drivers, the two
# cells where they cross the column, the loads, the read circuit and the write transistors.
# These are the transistors of ram_block(), which the drawing was shown to contain. The
# drawing gives the size of every source and drain and the area and edge of every wire. The
# rest of the block is there as load: 510 more gates on each word line, 190 closed cells on
# the bit lines, seven more words on the read line.
#
# Transistor model: BSIM3 (level 49) of a 0.25 um process, which belongs to the book
# J. Rabaey, A. Chandrakasan, B. Nikolic, Digital Integrated Circuits, 2nd ed. It comes in
# five versions: typical (TT), and slow or fast n and p transistors (SS, FF, SF, FS). The file
# is not ours, so it is fetched when it is needed for the first time and kept in build/.

MODEL_URL = "https://icbook.eecs.berkeley.edu/sites/icbook.eecs.berkeley.edu/files/cmos25_level49.txt"
MODEL_SHA256 = "9e4b324c168e8138e7237e7dfa8c88509eeb7cb9d505762191e8d3498b60fb8b"
LENGTH_OFFSET = 0.03           # um: XL of the model. ngspice ignores XL and XW, so they are added here
N_THRESHOLD = 0.37             # V: VTH0 of the fast n transistors in the model file. Below it they are practically off
POLY_OHMS = 3.1                # per square, measured by MOSIS on run T7CZ (source: tsim/process.py)
OUTSIDE = 2000                 # lambda of metal 3 between the block and the gates that take the data
SECTIONS = 10                  # the word line is a chain of so many resistors and capacitors
RAMP = 0.2                     # ns, edges of the inputs
CALM = 100                     # ns, more than enough for everything to settle
HALF_CYCLE = 1e9 / 2 ** 20 / 2                # ns. The rows are closed for one half and may open in the other


def model_file():
    path = os.path.join(ROOT, "build", "cmos25_level49.txt")
    if not os.path.exists(path):
        with urllib.request.urlopen(MODEL_URL, timeout=60) as reply:
            data = reply.read()
        assert hashlib.sha256(data).hexdigest() == MODEL_SHA256, f"{MODEL_URL} is not the file this test was written with"
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        data = f.read()
    assert hashlib.sha256(data).hexdigest() == MODEL_SHA256, f"{path} is damaged. Delete it and run the test again"
    return data.decode().replace("\r", "")


def transistor_models(corner):
    """(the lines for SPICE, what to add to every length, what to add to every width), in um."""
    text = model_file()

    def section(name):
        return re.search(rf"^\.LIB {name}\s*\n(.*?)^\.ENDL {name}", text, re.S | re.M).group(1)

    parameters = re.sub(r"^\.lib .*\n", "", section(corner), flags=re.M)          # it only points to the section MOS
    dxl, dxw = (float(re.search(rf"\b{n} = (\S+)", parameters).group(1)) * 1e6 for n in ("dxl", "dxw"))
    return parameters + section("MOS"), LENGTH_OFFSET + dxl, dxw


class Column:
    """One column with rows 0 and 1, and what the drawing says about it."""

    ROWS = 0, 1
    block = None

    def __init__(self, c):
        if Column.block is None:
            Column.block = ram_block()[0], ram.ram_shapes()[2]
        transistors, shapes = Column.block
        word, k = divmod(c, 32)
        self.c = c
        self.read, self.write, self.d, self.dn, self.out = f"ws[{word}]", f"we[{c // 8}]", f"d[{k}]", f"dn[{k}]", f"rdl[{k}]"
        self.driven = {self.read, self.write, self.d, self.dn, "dis"} | {f"{a}[{i}]" for a in ("at", "ac") for i in range(8)}
        self.nodes = {f"{n}[{c}]" for n in ("bl", "blb", "x", "xa", "wa", "wb")} | {self.out}
        self.nodes |= {f"{n}[{r}]" for n in ("r", "rn", "wl") for r in self.ROWS} | {f"{n}[{r}][{c}]" for n in ("q", "qb") for r in self.ROWS}

        # A transistor that is only partly in the column counts as load: its other ends are at ground.
        inside = self.nodes | self.driven | {GND, VDD}
        self.fets, self.load, ends = [], Counter(), Counter()
        for f in transistors:
            mine = self.nodes.intersection((f.g, f.s, f.d))
            if not mine:
                continue
            ends.update((f.kind, n) for n in (f.s, f.d) if n in mine)
            if inside.issuperset((f.g, f.s, f.d)):
                self.fets.append(f)
            else:
                assert f.kind == "n", f
                self.load[Fet("n", *(n if n in inside else GND for n in (f.g, f.s, f.d)), f.w, f.l)] += 1

        boxes = defaultdict(list)
        for layer, x0, y0, x1, y1, node in shapes:
            if node in self.nodes:
                boxes[node, layer].append(kdb.Box(x0, y0, x1, y1))
        self.wire = dict.fromkeys(self.nodes, 0.0)          # fF
        self.region = {}                                    # (kind, node) -> area in um^2 and edge in um for each transistor end
        for (node, layer), b in boxes.items():
            r = kdb.Region(b).merged()
            area, edge = r.area() * LAMBDA_UM ** 2, r.perimeter() * LAMBDA_UM
            if layer in WIRE:
                plate, fringe, side = WIRE[layer]
                self.wire[node] += (area * plate + edge * (fringe + NEIGHBOURS / 2 * side)) / 1000
            elif layer in ("ndiff", "pdiff"):
                self.region[layer[0], node] = area / ends[layer[0], node], edge / ends[layer[0], node]
        self.wire[self.out] += wire_ff("m3", OUTSIDE)
        self.place = round((RAM_COLS - c - 0.5) / RAM_COLS * SECTIONS)              # along the word line; 0 is at its driver

    def circuit(self, corner, volts, change):
        """The lines for SPICE without the inputs. change: a function that may alter a transistor."""
        models, dl, dw = transistor_models(corner)
        out = ["* one column of the RAM", models, f"vdd vdd 0 {volts}"]

        def add(name, f, gate, count=1):
            f = change(f)
            ends = " ".join("a{0}={1:.4f}p p{0}={2:.4f}u".format(e, *self.region.get((f.kind, n), (0, 0))) for e, n in (("d", f.d), ("s", f.s)))
            out.append(f"m{name} {spice(f.d)} {gate} {spice(f.s)} {'vdd' if f.kind == 'p' else '0'} {f.kind}mos "
                       f"w={f.w * LAMBDA_UM + dw:.4f}u l={f.l * LAMBDA_UM + dl:.4f}u m={count} {ends}")

        for i, f in enumerate(self.fets):
            add(i, f, f"{spice(f.g)}_{self.place}" if f.g.startswith("wl") else spice(f.g))
        for i, (f, count) in enumerate(self.load.items()):
            if f.g.startswith("wl"):
                for s in range(1, SECTIONS + 1):
                    add(f"load{i}_{s}", f, f"{spice(f.g)}_{s}", count // SECTIONS)
            else:
                add(f"load{i}", f, spice(f.g), count)
        for f in fets(CELLS["LOAD"]):                       # the pull-up of the read line is outside the block
            add("pull", replace(f, d=self.out), "0")
        for n in sorted(self.nodes):
            if n.startswith("wl"):
                ohms = POLY_OHMS * RAM_COLS * ram.CELL_W / 2 / SECTIONS             # 2 wide
                out.append(f"r{spice(n)} {spice(n)} {spice(n)}_0 0.01")
                for s in range(SECTIONS):
                    out += [f"r{spice(n)}_{s} {spice(n)}_{s} {spice(n)}_{s + 1} {ohms:.1f}",
                            f"c{spice(n)}_{s} {spice(n)}_{s + 1} 0 {self.wire[n] / SECTIONS:.4f}f"]
            elif self.wire[n]:
                out.append(f"c{spice(n)} {spice(n)} 0 {self.wire[n]:.4f}f")
        return out


def spice(node):
    """Node names for SPICE: q[0][5] becomes q_0_5."""
    return {GND: "0"}.get(node, node.replace("][", "_").replace("[", "_").replace("]", ""))


def as_drawn(f):
    return f


# (row, value to write, or None to read). At the start row 0 holds a one and row 1 a zero. Every
# access finds the bit lines as the one before has left them, and most need them the other way round.
ACCESSES = [(0, 0), (1, 1), (0, None), (1, None), (0, None), (0, 1), (0, None), (1, 0), (1, None), (0, None), (1, None)]


class Run:
    """The accesses one after the other. All rows are closed for `closed` ns, then one is open for `opened` ns."""

    def __init__(self, column, corner, volts, celsius, closed=CALM, opened=CALM, accesses=ACCESSES, change=as_drawn):
        self.column, self.volts, self.accesses = column, volts, accesses
        self.start = [1 + n * (closed + opened) for n in range(len(accesses) + 1)]
        self.open = [t + closed for t in self.start[:-1]]
        end = self.start[-1] + CALM
        self.settled = [*self.open[1:], end]                # the row has closed and the next one is still closed
        lines = column.circuit(corner, volts, change)

        points = {}

        def drive(net, t, value):
            p = points.setdefault(net, [(0, value)])
            if p[-1][1] != value:
                p += [(t, p[-1][1]), (t + RAMP, value)]

        for net in column.driven:
            drive(net, 0, int(net == "dis"))
        for t, t_open, (row, value) in zip(self.start, self.open, accesses):
            drive("dis", t, 1)                              # the clock rises: the row closes, the write ends,
            drive(column.write, t, 0)
            for k in range(8):                              # and the next address and data arrive
                drive(f"at[{k}]", t, row >> k & 1)
                drive(f"ac[{k}]", t, 1 - (row >> k & 1))
            drive(column.read, t, int(value is None))
            if value is not None:
                drive(column.d, t, value)
                drive(column.dn, t, 1 - value)
            drive("dis", t_open, 0)                         # the clock falls
            drive(column.write, t_open, int(value is not None))
        drive("dis", self.start[-1], 1)
        drive(column.write, self.start[-1], 0)
        for net, p in points.items():
            lines.append(f"v{spice(net)} {spice(net)} 0 pwl(" + " ".join(f"{t:.3f}n {v * volts}" for t, v in p) + ")")
        for row, value in zip(column.ROWS, (1, 0)):
            for n, v in ((f"q[{row}][{column.c}]", value), (f"qb[{row}][{column.c}]", 1 - value)):
                lines.append(f".ic v({spice(n)})={v * volts}")
        lines += [f".ic v({spice(n)})={volts}" for n in (f"bl[{column.c}]", f"blb[{column.c}]", column.out)]

        nets = sorted(column.nodes)
        with tempfile.TemporaryDirectory() as folder:       # ngspice also leaves a log where it runs
            out = os.path.join(folder, "out")
            with open(os.path.join(folder, "column.cir"), "w") as f:
                f.write("\n".join(lines + [f".options temp={celsius} reltol=0.002 method=gear", f".tran 0.2n {end}n uic", ".control", "set wr_singlescale",
                                           "run", f"wrdata {out} " + " ".join(f"v({spice(n)})" for n in nets), "quit", ".endc", ".end"]) + "\n")
            done = subprocess.run(["ngspice", "-b", "column.cir"], capture_output=True, text=True, cwd=folder)
            assert os.path.exists(out), done.stdout[-2000:] + done.stderr[-2000:]
            data = np.loadtxt(out)
        self.t, self.v = data[:, 0] * 1e9, dict(zip(nets, data[:, 1:].T / volts))              # ns; 1 is the supply
        assert self.t[-1] > end - 1, "ngspice stopped early:\n" + done.stdout[-2000:]

    def at(self, net, t):
        return float(np.interp(t, self.t, self.v[net]))

    def bit(self, row, t):
        """The value of the cell, or None if its two sides are not clearly high and low."""
        q, qb = (self.at(f"{n}[{row}][{self.column.c}]", t) for n in ("q", "qb"))
        return 1 if q > 0.9 and qb < 0.1 else 0 if q < 0.1 and qb > 0.9 else None

    def after(self, net, level, t):
        """Time from t until the net passes the level."""
        side = self.at(net, t) > level
        there = (self.t > t) & ((self.v[net] > level) != side)
        assert there.any(), f"{net} never passes {level}"
        return self.t[np.argmax(there)] - t

    def story(self):
        """[(what the two cells hold after each access, what the read line says at its end)]"""
        return [([self.bit(r, after) for r in self.column.ROWS], round(self.at(self.column.out, end - 1), 1)) for end, after in zip(self.start[1:], self.settled)]

    def should_be(self):
        bits, out = [1, 0], []
        for row, value in self.accesses:
            if value is not None:
                bits[row] = value
            out.append((list(bits), 1.0 if value is not None else 1.0 - bits[row]))      # a one pulls the read line low
        return out

    def numbers(self):
        """How far a read lifts the low side of a cell and lowers its high side (both in volts), and three times in ns."""
        bits, up, down, data, written, back = [1, 0], [], [], [], [], []
        for (row, value), a, b in zip(self.accesses, self.open, self.start[1:]):
            q, qb = (f"{n}[{row}][{self.column.c}]" for n in ("q", "qb"))
            during = (self.t > a) & (self.t < b)
            if value is None:
                high, low = (q, qb) if bits[row] else (qb, q)
                up.append(self.v[low][during].max())
                down.append(1 - self.v[high][during].min())
                if bits[row]:
                    data.append(self.after(self.column.out, 0.5, a))
            elif value != bits[row]:
                written.append(max(self.after(q, 0.9 if value else 0.1, a), self.after(qb, 0.1 if value else 0.9, a)))
                bits[row] = value
            back.append(self.after(f"{'blb' if bits[row] else 'bl'}[{self.column.c}]", 0.9, b))
        return {"up": max(up) * self.volts, "down": max(down) * self.volts, "data": max(data), "written": max(written), "back": max(back)}


# The two ends of the word line: it reaches column 0 last, and column 255 with the steepest edge.
FAR, NEAR = 0, RAM_COLS - 1
# Every version of the transistors with the supply that makes it worse: 10 % less for slow and
# hard writes, 10 % more for reads that disturb. Hot is worse than cold in all of them.
CONDITIONS = [("TT", SUPPLY, 25), ("SS", 2.25, 100), ("SF", 2.25, 100), ("FS", 2.75, 100), ("FF", 2.75, 100)]


@pytest.fixture(scope="module")
def columns():
    return {c: Column(c) for c in (FAR, NEAR)}


@pytest.mark.parametrize("c", [FAR, NEAR])
@pytest.mark.parametrize("corner, volts, celsius", CONDITIONS)
def test_reading_keeps_the_bit_and_writing_changes_it(columns, c, corner, volts, celsius):
    run = Run(columns[c], corner, volts, celsius)
    assert run.story() == run.should_be()
    n = run.numbers()
    assert n["up"] < N_THRESHOLD, "a read lifts the low side so far that the other pull-down begins to conduct"
    assert n["down"] < 0.05 * volts, "a read weakens the high side"
    assert max(n["data"], n["written"], n["back"]) < HALF_CYCLE / 5, n


def test_a_row_that_opens_too_soon_after_a_write_loses_its_bits(columns):
    """Why the circuit keeps all rows closed while the clock is high. It also shows that the test above can fail."""
    accesses = [(0, 0), (1, 1), (0, 0), (1, None)]
    slow = Run(columns[NEAR], "TT", SUPPLY, 25, accesses=accesses)
    hasty = Run(columns[NEAR], "TT", SUPPLY, 25, closed=2, accesses=accesses)
    assert slow.story() == slow.should_be()
    assert slow.story()[-1][0] == [0, 1] and hasty.story()[-1][0] == [0, 0], hasty.story()


def test_a_strong_pull_up_could_not_be_overwritten(columns):
    """Why the pull-ups of the cell are weak: with those of an ordinary gate the write fails."""
    def stronger(f):
        return replace(f, w=WP, l=2) if (f.kind, f.w, f.l) == ("p", W_WEAK, L_WEAK) else f
    run = Run(columns[FAR], "SF", 2.25, 100, change=stronger)
    assert run.story() != run.should_be()
    assert run.story()[0][0] == [1, 0], "row 0 should have kept its one"


def test_the_load_of_the_column_is_complete(columns):
    """Counted by hand: what hangs on the lines of one column besides the parts that are simulated."""
    load = columns[FAR].load
    assert sum(n for f, n in load.items() if f.g.startswith("wl")) == 2 * 2 * (RAM_COLS - 1)
    assert sum(n for f, n in load.items() if f.w == W_ACCESS and f.g == GND) == 2 * (RAM_ROWS - 2)
    assert sum(n for f, n in load.items() if "rdl[0]" in (f.s, f.d)) == RAM_COLS // 32 - 1
    # 192 rows of 52 lambda in metal 2, 4 wide, are 182 fF (tsim/process.py); the column circuits and pads add to that.
    assert wire_ff("m2", RAM_ROWS * ram.CELL_H) < columns[FAR].wire["bl[0]"] < 1.15 * wire_ff("m2", RAM_ROWS * ram.CELL_H)


def main():
    print(f"Half a clock cycle is {HALF_CYCLE:.0f} ns. Here all rows are closed for {CALM} ns, then one is open for {CALM} ns.")
    print("transistors  supply  temperature  column   works   a read lifts the low side / lowers the high side   data     written   bit line back at 90 %")
    for corner, volts, celsius in CONDITIONS:
        for c in (FAR, NEAR):
            run = Run(Column(c), corner, volts, celsius)
            n = run.numbers()
            print(f"{corner:12s} {volts:.2f} V  {celsius:3d} C        {c:3d}      {'yes' if run.story() == run.should_be() else 'NO ':3s}     "
                  f"{n['up']:.2f} V / {n['down']:.2f} V                                    {n['data']:4.1f} ns  {n['written']:4.1f} ns   {n['back']:4.1f} ns")


if __name__ == "__main__":
    main()
