"""Tests of the drawing of the program memory bank, layout/rom.py.

    .venv/bin/python -m pytest -q tests/layout/test_rom.py      about a minute and a half

Every program gives another drawing, and nobody can check them all. But a bit can
only be in the way of bits near it. So a bank in which every arrangement of near
bits occurs speaks for all programs. MIXED is such a bank, and the first test makes
sure of that.
"""
import glob
import json
import os
import random
import sys
from collections import defaultdict

import klayout.db as kdb
import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "layout"), os.path.join(ROOT, "hw")]
import rom                                                                       # noqa: E402
from cells import GND, VDD                                                       # noqa: E402
from check import drc, extract, lvs                                              # noqa: E402
from macros import ROM_BITS, ROM_ROWS, rom_bank                                  # noqa: E402
from rules import GRID, LAYERS, ROW_H, WIRE                                      # noqa: E402
from shapes import bbox, draw, flip, label, layer_info, new_layout, place, rect, translate   # noqa: E402
from test_check import inverter, without                                         # noqa: E402

MIXED_SEED = 224               # the first seed for which the next test holds
FORMS = ("bottom", "top")


def random_words(seed):
    rng = random.Random(seed)
    return [rng.getrandbits(ROM_BITS) for _ in range(ROM_ROWS)]


ZEROS, ONES, MIXED = [0] * ROM_ROWS, [(1 << ROM_BITS) - 1] * ROM_ROWS, random_words(MIXED_SEED)


# ---- design rules, and comparison with the schematic --------------------------------------

def test_the_mixed_bank_has_every_arrangement():
    # What a one adds is far from the ones two columns or three rows away: farther than any
    # rule looks, which is 6. (Only wide metal 5 needs more, and the bank has no metal 5.)
    x0, y0, x1, y1 = bbox(rom.BIT)
    assert 2 * rom.P + x0 - x1 > 6 and 3 * rom.P + y0 - y1 > 6

    def window(r, k, rows, columns):
        return tuple(MIXED[r + i] >> k & (1 << columns) - 1 for i in range(rows))
    tops, lefts = range(ROM_ROWS - 2), range(ROM_BITS - 2)
    # Even and odd rows are drawn differently, so each pattern has to start in both kinds.
    assert len({(r % 2, window(r, k, 3, 3)) for r in tops for k in lefts}) == 2 * 2 ** 9
    # The outer columns have other things beside them, the first and the last row above or below them.
    assert len({(r % 2, k, window(r, k, 3, 1)) for r in tops for k in (0, ROM_BITS - 1)}) == 2 * 2 * 2 ** 3
    assert len({(r, window(r, k, 2, 2)) for r in (0, ROM_ROWS - 2) for k in range(ROM_BITS - 1)}) == 2 * 2 ** 4


def longest_program():
    names = [os.path.basename(path)[:-len(".pane")] for path in glob.glob(os.path.join(ROOT, "lang", "examples", "*.pane"))]
    images = [path for path in (os.path.join(ROOT, "build", f"{name}.json") for name in names) if os.path.exists(path)]
    if not images:
        pytest.skip("no program in build/. Make one: node lang/cli.mjs lang/examples/hanoi.pane")
    programs = []
    for path in images:
        with open(path) as f:
            programs.append(json.load(f)["rom"])
    words = max(programs, key=len)[:ROM_ROWS]
    return words + [0] * (ROM_ROWS - len(words))


@pytest.mark.parametrize("contents, form", [("mixed", "bottom"), ("mixed", "top"), ("zeros", "bottom"), ("ones", "top"), ("program", "bottom")])
def test_clean_and_equal_to_the_schematic(contents, form):
    words = longest_program() if contents == "program" else {"mixed": MIXED, "zeros": ZEROS, "ones": ONES}[contents]
    bank = rom.draw_rom(new_layout(), "BANK", words, form)
    assert [str(v) for v in drc(bank)] == []
    report = lvs(bank, *rom_bank(words))
    assert report.ok, str(report)


# ---- the same drawing in other hands --------------------------------------------------------

def regions(shapes):
    """layer -> everything drawn in it, as one KLayout region."""
    boxes = defaultdict(list)
    for layer, *box, _ in shapes:
        boxes[layer].append(kdb.Box(*box))
    return {layer: kdb.Region(boxes[layer]) for layer in LAYERS}


def different(a, b):
    return [layer for layer in LAYERS if not (a[layer] ^ b[layer]).is_empty()]


@pytest.mark.parametrize("form", FORMS)
def test_the_list_of_shapes_is_the_same_drawing_as_the_cell(form):
    w, h, shapes = rom.rom_shapes(MIXED, form)
    assert (w, h) == (464, 2144)
    x0, y0, x1, y1 = bbox(shapes)
    assert x0 >= 0 and y0 >= 0 and x1 <= w and y1 <= h
    assert len({s[:5] for s in shapes}) == len(shapes), "a shape is listed twice"
    bank = rom.draw_rom(new_layout(), "BANK", MIXED, form)
    drawn = {layer: kdb.Region(bank.begin_shapes_rec(bank.layout().layer(layer_info(layer)))) for layer in LAYERS}
    assert different(regions(shapes), drawn) == []
    # Here every shape has a name, so this finds a wrong name on any of them.
    report = lvs(shapes, *rom_bank(MIXED))
    assert report.ok, str(report)


# Node that the page takes for a role, in the tile at column i and row j (ROLES in web/src/renderer.js).
PAGE_NODE = {"r": lambda i, j: f"r[{j}]", "bl": lambda i, j: f"bl[{i}]", "at": lambda i, j: f"at[{i}]", "ac": lambda i, j: f"ac[{i}]",
             "bl_even": lambda i, j: f"bl[{2 * i}]", "bl_odd": lambda i, j: f"bl[{2 * i + 1}]",
             "gbl_even": lambda i, j: f"gbl[{2 * i}]", "gbl_odd": lambda i, j: f"gbl[{2 * i + 1}]"}


def arrays_as_the_page_draws_them(data, arrays, words):
    """Placing as in web/src/data.js, choice of the tiles as in the shader."""
    out = set()
    for a in arrays:
        tile = data["templates"][a["template"]]
        for j in range(a["ny"]):
            upside_down = {"none": False, "odd": j % 2 == 1, "all": True}[a.get("flipy", "none")]
            for i in range(a["nx"]):
                there = {"bit": words[j] >> i & 1 == 1, "row0": j >> i & 1 == 0, "row1": j >> i & 1 == 1}
                if "when" in a and not there[a["when"]]:
                    continue
                x, y = a["x"] + i * a["dx"], a["y"] + j * a["dy"]
                for layer, x0, y0, x1, y1, role in tile["rects"]:
                    if upside_down:
                        y0, y1 = tile["h"] - y1, tile["h"] - y0
                    out.add((layer, x + x0, y + y0, x + x1, y + y1, PAGE_NODE[role](i, j) if role in PAGE_NODE else role))
    return out


@pytest.mark.parametrize("kind, form", [("rom", "bottom"), ("rom_top", "top")])
def test_the_page_gets_the_same_drawing(kind, form):
    data = json.loads(json.dumps(rom.abstract()))
    block = data["kinds"][kind]
    assert (block["w"], block["h"]) == (data["w"], data["h"]) == (rom.W, rom.H)
    page = arrays_as_the_page_draws_them(data, block["arrays"], MIXED) | {tuple(s) for s in block["rects"]}
    assert page == set(rom.rom_shapes(MIXED, form)[2])


def test_four_pictures_of_a_bit_draw_the_whole_program():
    """rom_zero and rom_one, with forms for odd rows, put where "bits" says: that is all of the arrays."""
    data = json.loads(json.dumps(rom.abstract()))
    bits, shapes = data["bits"], []
    assert (bits["nx"], bits["ny"]) == (ROM_BITS, ROM_ROWS)
    for r in range(bits["ny"]):
        for k in range(bits["nx"]):
            name = ("rom_one" if MIXED[r] >> k & 1 else "rom_zero") + ("_odd" if r % 2 else "")
            assert (data["templates"][name]["w"], data["templates"][name]["h"]) == (8, 8)
            shapes += translate(data["templates"][name]["rects"], bits["x"] + k * bits["dx"], bits["y"] + r * bits["dy"])
    arrays = [a for a in data["kinds"]["rom"]["arrays"] if a["template"] in ("rom_cell", "rom_bit")]
    assert different(regions(shapes), regions(arrays_as_the_page_draws_them(data, arrays, MIXED))) == []


@pytest.mark.parametrize("form", FORMS)
def test_every_one_is_a_transistor_in_its_place(form):
    """Section 4 of the contract: row 0 at the top, bit 0 at the left. A step is 8 in both directions."""
    bits = rom.abstract()["bits"]
    assert (bits["dx"], bits["dy"]) == (8, -8)
    assert all((rom.x_of_bit(k), rom.y_of_row(r)) == (bits["x"] + 8 * k, bits["y"] - 8 * r) for k in range(ROM_BITS) for r in range(ROM_ROWS))
    found = {}
    for f in extract(rom.draw_rom(new_layout(), "BANK", MIXED, form)).fets:
        if f.g.startswith("r["):
            column, = {f.s, f.d} - {GND}
            found[f.g, column] = f.x0, f.y0, f.x1, f.y1
    assert found == {(f"r[{r}]", f"bl[{k}]"): (x + 2, y + 3, x + 6, y + 5)
                     for r in range(ROM_ROWS) for k in range(ROM_BITS) if MIXED[r] >> k & 1
                     for x, y in [(bits["x"] + 8 * k, bits["y"] - 8 * r)]}


# ---- the block among others ---------------------------------------------------------------------

@pytest.mark.parametrize("form", FORMS)
def test_a_wire_from_outside_reaches_every_pin(form):
    """As the router draws it: 4 wide on its grid, straight to the pin, in the layer of the pin."""
    schematic, names = rom_bank(ZEROS)
    pins, far = rom.pins(form), 5 * GRID
    assert set(pins) == {*names, GND, VDD}
    wires = []
    for name, points in pins.items():
        for layer, x, y in points:
            assert x % GRID == y % GRID == GRID // 2, (name, x, y)
            if layer == "m2":
                y0, y1 = (-far, y + 2) if form == "bottom" else (y - 2, rom.H + far)
                wires.append(rect("m2", x - 2, y0, x + 2, y1, name))
            else:
                x0, x1 = (-far, x + 2) if x < rom.W // 2 else (x - 2, rom.W + far)
                wires.append(rect(layer, x0, y - 2, x1, y + 2, name))
    layout = new_layout()
    bank = rom.draw_rom(layout, "BANK", ZEROS, form)
    place(bank, draw(layout, "WIRES", wires), 0, 0)
    for layer, x0, y0, x1, y1, name in wires:                        # named outside, so that a wire on the wrong line is a short
        label(bank, layer, x0 + 1 if x0 < 0 else x1 - 1, y0 + 1 if y0 < 0 else y1 - 1, name)
    assert [str(v) for v in drc(bank)] == []
    report = lvs(bank, schematic, names)
    assert report.ok, str(report)


def test_the_abstract_describes_the_other_form_too():
    """A placer turns the abstract upside down for the banks that have their pins at the top."""
    data = json.loads(json.dumps(rom.abstract()))
    w, h = data["w"], data["h"]
    assert w % GRID == h % GRID == 0
    assert data["pins"] == rom.pins("bottom")
    turned = {name: sorted([layer, x, h - y] for layer, x, y in points) for name, points in data["pins"].items()}
    assert turned == {name: sorted(points) for name, points in rom.pins("top").items()}
    used = {s[0] for s in rom.rom_shapes(ONES)[2]}
    assert {m for m in used if m in ("m1", "m2", "m3", "m4", "m5")} == set(data["blocked"])
    assert all(boxes == [[0, 0, w, h]] for boxes in data["blocked"].values())


def test_banks_may_touch():
    """Two banks side by side show each other two right edges, two left ones, or one of each. The
    same holds for bottom and top. All of these meet here, for both forms."""
    layout = new_layout()
    banks = [rom.draw_rom(layout, form, ZEROS, form) for form in FORMS]
    top = draw(layout, "TOP", [])
    turned = (False, False, True, False)
    for i, mirrored in enumerate(turned):
        for j, flipped in enumerate(turned):
            place(top, banks[(i + j // 2) % 2], i * rom.W, j * rom.H, rom.W, rom.H, mirrored=mirrored, flipped=flipped)
    assert [str(v) for v in drc(top)] == []


def test_cells_and_wires_beside_the_bank():
    """Standard cells 8 away on every side, once with their n-wells towards the bank and once with the
    others, and wires on the tracks next to the outline, in all metals that the router uses."""
    layout, gap = new_layout(), GRID
    cells = {upside_down: draw(layout, f"CELL{upside_down}", flip(inverter(), ROW_H) if upside_down else inverter()) for upside_down in (False, True)}
    cell_w, w, h = 16, rom.W, rom.H
    top = draw(layout, "TOP", [])
    for form, upside_down, x in (("bottom", False, 0), ("top", True, 2 * w)):
        place(top, rom.draw_rom(layout, form, ZEROS, form), x, 0)
        for y in (-gap - ROW_H, h + gap):                                          # a row below and one above
            place(top, cells[upside_down], x, y, nx=w // cell_w, dx=cell_w)
        for j in range(h // ROW_H):                                                # the ends of rows at the left and at the right
            for x_cell in (x - gap - cell_w, x + w + gap):
                place(top, cells[(j % 2 == 1) != upside_down], x_cell, j * ROW_H)
        for m in ("m2", "m3", "m4", "m5"):
            c, half = GRID // 2, WIRE // 2                                         # from the outline to the middle of the next track
            wires = [rect(m, -c - half, -c - half, w + c + half, -c + half), rect(m, -c - half, h + c - half, w + c + half, h + c + half),
                     rect(m, -c - half, -c - half, -c + half, h + c + half), rect(m, w + c - half, -c - half, w + c + half, h + c + half)]
            place(top, draw(layout, f"{form} {m}", wires), x, 0)
    assert [str(v) for v in drc(top)] == []


# ---- what the checks are worth: the same drawing with small mistakes ---------------------------------

def first_bit(value, rows, columns=range(4, 28)):
    return next((r, k) for r in rows for k in columns if MIXED[r] >> k & 1 == value)


def test_breaks_and_shorts_are_found():
    r, k = first_bit(1, range(40, 60, 2))
    x, y = rom.x_of_bit(k), rom.y_of_row(r)
    shapes = without(
        rom.rom_shapes(MIXED)[2],
        ("cont", x + 4, y + 8),                                                    # from a one to its ground line
        ("v1", rom.X_ROW_CONTACT, rom.y_of_row(77) + 5),                           # from the decoder to a row line
        ("m2", rom.x_of_bit(9) + 6, rom.y_of_row(100) + 4),                        # a piece of a column line
        *[("m1", rom.X_BUS - 1, rom.y_of_row(120) + 8 + d) for d in (-1, 1)])      # both halves of the end of a ground line
    x, y = rom.x_of_bit(20), rom.y_of_row(160)
    shapes.append(rect("m2", x + 7, y, x + 14, y + 3))                             # from column 20 to column 21
    found = [d.split(":")[1].strip() for d in lvs(shapes, *rom_bank(MIXED)).differences if d.startswith(("open", "short"))]
    assert sorted(found) == ["bl[20] and bl[21] are connected", "bl[9] is in 2 separate pieces", "gnd is in 3 separate pieces", "r[77] is in 2 separate pieces"]


def test_wrong_transistors_are_found(monkeypatch):
    """A one without its transistor, a zero with one, and a decoder transistor at the wrong address line."""
    (r1, k1), (r0, k0), (row, bit) = first_bit(1, range(20, 40)), first_bit(0, range(200, 220)), (141, 3)
    assert row >> bit & 1 == 1
    wrong = {("rom_bit", k1, r1), ("rom_bit", k0, r0), ("rom_dec_at", bit, row), ("rom_dec_ac", bit, row)}
    right = rom._is_drawn
    monkeypatch.setattr(rom, "_is_drawn", lambda a, i, j, words: right(a, i, j, words) != ((a["template"], i, j) in wrong))
    report = lvs(rom.draw_rom(new_layout(), "BANK", MIXED), *rom_bank(MIXED))
    found = sorted(d.split(" at (")[0] for d in report.differences)
    assert found == [f"only in the layout: n transistor, gate at[{bit}] 4/2, from gnd to r[{row}]",
                     f"only in the layout: n transistor, gate r[{r0}] 4/2, from bl[{k0}] to gnd",
                     f"only in the schematic: n transistor, gate ac[{bit}] 4/2, from gnd to r[{row}]",
                     f"only in the schematic: n transistor, gate r[{r1}] 4/2, from bl[{k1}] to gnd"]


def test_a_bit_in_the_wrong_place_is_found():
    """One transistor stands 1 too far to the right, beside another one. drc has to see it and nothing else."""
    r, k = next((r, k) for r in range(100, 150, 2) for k in range(4, 28) if MIXED[r] >> k & 3 == 2)       # a zero, then a one
    x, y = rom.x_of_bit(k), rom.y_of_row(r)
    layout = new_layout()
    bank = rom.draw_rom(layout, "BANK", MIXED)
    place(bank, layout.cell("rom_bit"), x + 1, y)
    found = drc(bank)
    assert found and all(x <= v.x0 and v.x1 <= x + 16 and y - 8 <= v.y0 and v.y1 <= y + 16 for v in found), [str(v) for v in found]


# ---- the file for the others -----------------------------------------------------------------------

def test_writing_the_abstract_keeps_what_others_wrote(tmp_path, monkeypatch):
    path = tmp_path / "abstract.json"
    monkeypatch.setattr(rom, "ABSTRACT", str(path))
    rom.main()                                                                     # also when there is no file yet
    assert json.loads(path.read_text()) == {"macros": {"rom": json.loads(json.dumps(rom.abstract()))}}
    others = {"row_h": 80, "cells": {"INV": {"w": 16}}, "macros": {"rom": {"w": 1}, "ram": {"w": 6832}}}
    path.write_text(json.dumps(others))
    rom.main()
    data = json.loads(path.read_text())
    assert data["macros"].pop("rom") == json.loads(json.dumps(rom.abstract()))
    del others["macros"]["rom"]
    assert data == others
    assert os.listdir(tmp_path) == ["abstract.json"]
