"""Tests of the standard cells: each cell alone, cells side by side and above each
other, and every pin reached by a wire from outside.

The checks themselves (drc, lvs) are tested in test_check.py.
"""
import json
import os
import random
import sys
from dataclasses import replace

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "layout"), os.path.join(ROOT, "hw")]
import stdcells                                                                  # noqa: E402
import stdcells_search as search                                                 # noqa: E402
from cells import CELLS, GND, VDD, fets                                          # noqa: E402
from check import drc, extract, lvs                                              # noqa: E402
from rules import GRID, ROW_H                                                    # noqa: E402
from shapes import draw, label, new_layout, place, rect, stack, wire             # noqa: E402
from stdcells import NAMES, cell_shapes, choose                                  # noqa: E402

ABSTRACT = stdcells.abstract()


# ---- each cell alone --------------------------------------------------------------

@pytest.mark.parametrize("name", NAMES)
def test_design_rules(name):
    assert drc(cell_shapes(name)[1]) == []


@pytest.mark.parametrize("name", CELLS)
def test_same_circuit_as_the_schematic(name):
    report = lvs(cell_shapes(name)[1], fets(CELLS[name]), CELLS[name].pins)
    assert report.ok, report


@pytest.mark.parametrize("name, a, b", [("AOI21", "A", "C"), ("OAI21", "A", "C"), ("MUX2", "A", "B"), ("LAT", "D", "G"),
                                        ("LAT", "Q", "QN"), ("DFF", "Q", "QN"), ("DFF", "D", "CK"), ("REGBIT", "W", "WN"),
                                        ("REGBIT", "BA", "BB")])
def test_exchanged_pins_are_noticed(name, a, b):
    """Would a cell with two pins swapped pass the test above?"""
    swap = {a: b, b: a}
    swapped = [s[:5] + (swap.get(s[5], s[5]),) for s in cell_shapes(name)[1]]
    assert not lvs(swapped, fets(CELLS[name]), CELLS[name].pins).ok


@pytest.mark.parametrize("name", NAMES)
def test_frame(name):
    """What lets any two cells stand side by side: rails, taps and well run through, all else keeps away from the sides."""
    w, shapes = cell_shapes(name)
    assert w % GRID == 0
    through = {(layer, y0, y1, node) for layer, x0, y0, x1, y1, node in shapes if x0 == 0 and x1 == w}
    assert through >= {("m1", -4, 4, GND), ("m1", 76, 84, VDD), ("ptap", -2, 2, GND), ("ntap", 78, 82, VDD)}
    assert [s for s in shapes if s[0] == "nwell"] == [rect("nwell", -4, 48, w + 4, 86)]
    for tap_y, node in ((0, GND), (ROW_H, VDD)):
        assert [s[1] for s in shapes if s[0] == "cont" and s[2] == tap_y - 1] == list(range(3, w, GRID)), "a tap contact is missing"
    for s in shapes:
        layer, x0, y0, x1, y1, _ = s
        if layer not in ("nwell", "ntap", "ptap") and (x0, x1) != (0, w):
            side = 3 if layer == "cont" else 2
            assert side <= x0 and x1 <= w - side, f"{s} is too close to the side"
            assert -4 <= y0 and y1 <= ROW_H + 4


@pytest.mark.parametrize("name", NAMES)
def test_rectangles_do_not_overlap(name):
    """The page draws them half transparent: an overlap would show as a darker patch."""
    boxes = {}
    for layer, x0, y0, x1, y1, _ in cell_shapes(name)[1]:
        for other in boxes.setdefault(layer, []):
            assert not (x0 < other[2] and other[0] < x1 and y0 < other[3] and other[1] < y1), (layer, (x0, y0, x1, y1), other)
        boxes[layer].append((x0, y0, x1, y1))


# ---- cells side by side and above each other --------------------------------------

def fabric(rows, shapes_of=lambda name: cell_shapes(name)[1]):
    """A layout of rows of cells. rows: lists of (name, mirrored) from the bottom up; odd rows are turned over."""
    ly = new_layout()
    drawn = {name: draw(ly, name, shapes_of(name)) for name in NAMES}
    top = draw(ly, "FABRIC", [])
    for r, row in enumerate(rows):
        x = 0
        for name, mirrored in row:
            w = cell_shapes(name)[0]
            place(top, drawn[name], x, r * ROW_H, w, ROW_H, mirrored=mirrored, flipped=r % 2 == 1)
            x += w
    return top


def connections_between_cells(top, rows):
    """How many nodes of different cells are one node, apart from the rails. Negative: a rail is broken.

    The design rules cannot see this, because two shapes that touch are one shape.
    """
    cells = [name for row in rows for name, _ in row if name in CELLS]
    found = extract(top)
    assert len(found.fets) == sum(len(fets(CELLS[name])) for name in cells)
    own_nodes = lambda name: {n for f in fets(CELLS[name]) for n in (f.g, f.s, f.d)} - {VDD, GND}
    rails = len(rows) + 1                                                # nothing joins them here
    return rails + sum(len(own_nodes(name)) for name in cells) - len({n for f in found.fets for n in (f.g, f.s, f.d)})


def all_neighbours():
    """One long row in which every cell stands to the right of every other one, in both orientations."""
    kinds = [(name, m) for name in NAMES for m in (False, True)]
    after = {k: list(kinds) for k in kinds}                              # an Euler trail over all ordered pairs
    trail, out = [kinds[0]], []
    while trail:
        if after[trail[-1]]:
            trail.append(after[trail[-1]].pop())
        else:
            out.append(trail.pop())
    return out[::-1]


def test_every_pair_of_neighbours_in_rows_that_share_rails():
    """All 44 x 44 ordered pairs, cut into rows of different content above each other."""
    line = all_neighbours()
    pairs = set(zip(line, line[1:]))
    assert len(pairs) == (2 * len(NAMES)) ** 2
    n = 44
    rows = [line[i:i + n + 1] for i in range(0, len(line) - 1, n)]       # the last of a row is the first of the next
    assert {p for row in rows for p in zip(row, row[1:])} == pairs
    top = fabric(rows)
    assert drc(top) == []
    assert connections_between_cells(top, rows) == 0


@pytest.mark.parametrize("reach, too_close, touching", [(2, 0, 0), (1, 1, 0), (0, 0, 1)])
def test_a_cell_that_reaches_its_side_is_noticed(reach, too_close, touching):
    """An inverter whose output wire ends `reach` before its side, next to its own mirror image."""
    longer = [rect("m1", 14, 20, 16 - reach, 24, "Y")] if reach < 2 else []
    rows = [[("INV", False), ("INV", True)]]
    top = fabric(rows, lambda name: cell_shapes(name)[1] + longer * (name == "INV"))
    assert ({v.rule for v in drc(top)}, connections_between_cells(top, rows)) == ({"7.2"} if too_close else set(), touching)


def test_random_rows():
    """Rows of random cells, starting at random places of the grid: what lies above what is different each time."""
    rng = random.Random(1)
    for _ in range(3):
        rows = []
        for _ in range(8):
            row = [("FILL8", False)] * rng.randrange(6)
            rows.append(row + [(rng.choice(NAMES), rng.random() < 0.5) for _ in range(25)])
        assert drc(fabric(rows)) == []


# ---- reaching the pins ------------------------------------------------------------

@pytest.mark.parametrize("name", CELLS)
def test_all_pins_reached_at_once(name):
    """A wire of its own on metal 2 for every pin, through the whole height of the cell."""
    w, shapes = cell_shapes(name)
    chosen = choose(ABSTRACT[name]["pins"])
    assert chosen and len({x for x, _ in chosen.values()}) == len(CELLS[name].pins)
    for pin, (x, y) in chosen.items():
        shapes = shapes + stack("m1", "m2", x, y, pin) + wire("m2", [(x, 8), (x, ROW_H - 8)], pin)
    assert drc(shapes) == []
    report = lvs(shapes, fets(CELLS[name]), CELLS[name].pins)
    assert report.ok, report


@pytest.mark.parametrize("name", CELLS)
def test_every_landing_point(name):
    """A via on every landing point of the abstract, all together: each is legal and on its pin."""
    pins = ABSTRACT[name]["pins"]
    assert list(pins) == list(CELLS[name].pins)
    shapes = cell_shapes(name)[1]
    for pin, points in pins.items():
        assert len(points) >= 2, f"{pin} has too few landing points"
        for x, y in points:
            assert x % GRID == y % GRID == GRID // 2, "off the routing grid"
            shapes = shapes + stack("m1", "m2", x, y, pin)
    assert drc(shapes) == []
    report = lvs(shapes, fets(CELLS[name]), CELLS[name].pins)
    assert report.ok, report


def test_choose_finds_the_only_way_and_says_when_there_is_none():
    assert choose({"A": [(4, 20), (12, 20)], "B": [(4, 36)], "C": [(12, 20), (20, 20)]}) == {"A": (12, 20), "B": (4, 36), "C": (20, 20)}
    assert choose({"A": [(4, 20)], "B": [(4, 36)]}) is None              # two pins, one column


def test_register_file_with_straight_wires():
    """Three registers of four bits. Up run WL, RA and RB of a register, across W, WN, BA and BB of a bit.

    The rows are turned over alternately, as in every block of cells.
    """
    bits, registers = 4, 3
    w, shapes = cell_shapes("REGBIT")
    pins = ABSTRACT["REGBIT"]["pins"]
    up = {p: pins[p][0] for p in ("WL", "RA", "RB")}
    across, used = {}, set()
    for p in ("W", "WN", "BA", "BB"):
        across[p] = next((x, y) for x, y in pins[p] if y not in used)
        used.add(across[p][1])
    assert len({x for x, _ in up.values()}) == 3 and not {x for x, _ in up.values()} & {x for x, _ in across.values()}

    turn = lambda bit, y: bit * ROW_H + (ROW_H - y if bit % 2 else y)
    wires, circuit = [], []
    for p, (x, y) in up.items():
        for r in range(registers):
            wires += wire("m2", [(r * w + x, 8), (r * w + x, bits * ROW_H - 8)], f"{p}{r}")
            wires += [s for b in range(bits) for s in stack("m1", "m2", r * w + x, turn(b, y), f"{p}{r}")]
    for p, (x, y) in across.items():
        for b in range(bits):
            wires += wire("m3", [(x, turn(b, y)), ((registers - 1) * w + x, turn(b, y))], f"{p}{b}")
            wires += [s for r in range(registers) for s in stack("m1", "m3", r * w + x, turn(b, y), f"{p}{b}")]
    for b in range(bits):
        for r in range(registers):
            line = {VDD: VDD, GND: GND, **{p: f"{p}{r}" for p in up}, **{p: f"{p}{b}" for p in across}}
            node = lambda n: line.get(n, f"{n}_{b}_{r}")
            circuit += [replace(f, g=node(f.g), s=node(f.s), d=node(f.d)) for f in fets(CELLS["REGBIT"])]

    ly = new_layout()
    cell, top = draw(ly, "REGBIT", shapes), draw(ly, "REGISTERS", wires)
    for b in range(bits):
        place(top, cell, 0, b * ROW_H, w, ROW_H, flipped=b % 2 == 1, nx=registers, dx=w)
    for rail in range(bits + 1):
        label(top, "m1", 4, rail * ROW_H, VDD if rail % 2 else GND)
    assert drc(top) == []
    names = {f"{p}{r}" for p in up for r in range(registers)} | {f"{p}{b}" for p in across for b in range(bits)}
    report = lvs(top, circuit, sorted(names), join=(VDD, GND))
    assert report.ok, report


# ---- the abstract for placer and router -------------------------------------------

def test_writing_keeps_what_others_wrote(tmp_path):
    path = tmp_path / "build" / "abstract.json"
    stdcells.write({"INV": {"w": 16}}, str(path))
    known = json.loads(path.read_text())
    assert known == {"row_h": ROW_H, "cells": {"INV": {"w": 16}}}
    path.write_text(json.dumps({**known, "macros": {"ram": {"w": 1}}}))
    stdcells.write({"INV": {"w": 24}}, str(path))
    assert json.loads(path.read_text()) == {"row_h": ROW_H, "cells": {"INV": {"w": 24}}, "macros": {"ram": {"w": 1}}}


@pytest.mark.parametrize("wrong", [
    {"m1": {"A": ["4,28 4,44"], "Y": ["12,10 12,52"]}},                          # the wire stops short of the PMOS
    {"m1": {"A": ["4,28 12,28"], "Y": ["12,10 12,70"]}},                         # the input runs into the output
    {"p": "Y A vdd"},                                                            # source and drain exchanged: a short through the wires
    {"cont": {"A": "4,36", "Y": "12,10 12,62 12,66"}}])                          # two contacts too close to each other
def test_a_wrong_plan_is_not_written(wrong, monkeypatch, tmp_path):
    monkeypatch.setitem(stdcells.PLANS, "INV", stdcells.PLANS["INV"]._replace(**wrong))
    monkeypatch.setattr(stdcells, "NAMES", ["INV"])
    monkeypatch.setattr(stdcells, "ABSTRACT", str(tmp_path / "abstract.json"))
    stdcells._drawn.cache_clear()
    try:
        with pytest.raises(SystemExit, match="1 cells are wrong"):
            stdcells.main()
    finally:
        stdcells._drawn.cache_clear()
    assert not list(tmp_path.iterdir())


# ---- the search for plans ---------------------------------------------------------

def test_orders_with_the_fewest_gaps():
    """Known by hand: an inverter's gate can stand two ways. An XOR2 needs a gap, a NAND4 does not."""
    assert len(search.orders(CELLS["INV"], 0)) == 2
    assert search.orders(CELLS["XOR2"], 0) == [] and search.orders(CELLS["XOR2"], 1)
    for order in search.orders(CELLS["NAND4"], 0):
        assert sorted(c[0] for c in order) == ["A", "B", "C", "D"]
        for left, right in zip(order, order[1:]):
            assert left[2] == right[1] and left[4] == right[3], "neighbours do not share a node"


def test_nodes_in_each_others_way():
    """The program does not reroute nodes together that are far apart. A long wire over others joins them all."""
    assert search.apart([(1, 2), (9, 12)])
    assert not search.apart([(1, 2), (4, 12)])
    assert not search.apart([(1, 1), (1, 7), (3, 4), (7, 7)])


def test_and2_needs_a_gap():
    """The contact on the gate of the output inverter would cut the output in two: no order can be wired."""
    for order in search.orders(CELLS["AND2"], 0):
        assert search.Model(CELLS["AND2"], order, 1, False).solve(100000) is False


@pytest.mark.parametrize("name", ["INV", "NAND2", "NOR2"])
def test_search_finds_the_plan_in_use(name):
    """The plans were not edited afterwards, and the program still finds them."""
    said = []
    assert search.search(name, tell=said.append)[1] == stdcells.PLANS[name]
    assert any("nothing cheaper for this order" in line for line in said)


def test_a_search_cut_short_says_so():
    """No wiring found is not the same as no wiring possible. A NAND2 has two orders: Y or vdd in the middle of the upper row."""
    said = []
    assert search.search("NAND2", gaps=0, conflicts=0, tell=said.append) == (float("inf"), None)
    assert "0 of these orders can be wired, 2 undecided" in said[-1], said
