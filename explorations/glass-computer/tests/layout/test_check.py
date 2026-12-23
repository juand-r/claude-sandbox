"""Tests of the layout checks: every design rule fires when it should and only then,
and LVS accepts correct drawings and rejects broken ones.

A checker that says "clean" proves nothing until it is shown to complain, so most
of the drawings here are wrong on purpose.
"""
import itertools
import math
import os
import random
import re
import sys
from collections import Counter
from dataclasses import replace

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "layout"), os.path.join(ROOT, "hw")]
import klayout.db as kdb                                                         # noqa: E402

import rules as R                                                                # noqa: E402
from cells import CELLS, GND, VDD, Fet, fets, stage_fets                         # noqa: E402
from check import _compare, _networks, drc, extract, lvs                         # noqa: E402
from macros import ROM_ROWS, rom_bank                                             # noqa: E402
from shapes import (draw, finger, flip, label, mirror, new_layout, place, rect,  # noqa: E402
                    rename, render, square, stack, translate, transpose, wire, write_gds)


# ---- design rules, one by one ------------------------------------------------------

def nmos(top=10, right=12, l=2, y1=8):
    """A bare transistor without contacts: diffusion from x = 0 to right, gate from x = 4."""
    return [rect("ndiff", 0, 0, right, y1), rect("poly", 4, -2, 4 + l, top)]


def cont(layer, x, y, m1=True):
    """A contact centred on (x, y), without its pad on `layer`."""
    return [square("cont", x, y, 2)] + ([square("m1", x, y, 4)] if m1 else [])


def two(layer, gap, w=6, h=6):
    return [rect(layer, 0, 0, w, h), rect(layer, w + gap, 0, 2 * w + gap, h)]


# rule number -> list of (drawing that violates only this rule, drawing that just satisfies it)
CASES = {
    "1.1": [([rect("nwell", 0, 0, 11, 20)], [rect("nwell", 0, 0, 12, 20)])],
    "1.3": [(two("nwell", 5, 12, 12), two("nwell", 6, 12, 12))],
    "2.1": [([rect(d, 0, 0, 2, 9)] + w, [rect(d, 0, 0, 3, 9)] + w) for d, w in (
        ("ndiff", []), ("ptap", []), ("pdiff", [rect("nwell", -9, -9, 12, 18)]), ("ntap", [rect("nwell", -9, -9, 12, 18)]))],
    "2.2": [(two(d, 2) + w, two(d, 3) + w) for d, w in (
        ("ndiff", []), ("ptap", []), ("pdiff", [rect("nwell", -9, -9, 30, 18)]), ("ntap", [rect("nwell", -9, -9, 30, 18)]))],
    "2.3": [([rect("nwell", 0, 0, 20, 20), rect("pdiff", 5, 6, 14, 14)], [rect("nwell", 0, 0, 20, 20), rect("pdiff", 6, 6, 14, 14)]),
            ([rect("nwell", 0, 0, 12, 12), rect("ndiff", 17, 0, 21, 4)], [rect("nwell", 0, 0, 12, 12), rect("ndiff", 18, 0, 22, 4)]),
            ([rect("nwell", 0, 0, 30, 30), rect("ndiff", 12, 12, 18, 18)], [rect("nwell", 0, 0, 30, 30)]),
            ([rect("pdiff", 0, 0, 6, 6)], [rect("pdiff", 0, 0, 6, 6), rect("nwell", -6, -6, 12, 12)])],
    "2.4": [([rect("nwell", 0, 0, 12, 12), rect("ntap", 2, 4, 8, 8)], [rect("nwell", 0, 0, 12, 12), rect("ntap", 3, 4, 8, 8)]),
            ([rect("nwell", 0, 0, 12, 12), rect("ptap", 14, 0, 18, 4)], [rect("nwell", 0, 0, 12, 12), rect("ptap", 15, 0, 19, 4)]),
            ([rect("nwell", 0, 0, 12, 12), rect("ptap", 4, 4, 8, 8)], [rect("nwell", 0, 0, 12, 12)])],
    "2.5": [([rect("ndiff", 0, 0, 10, 4), rect("ptap", 13, 0, 17, 4)], [rect("ndiff", 0, 0, 10, 4), rect("ptap", 14, 0, 18, 4)]),
            ([rect("pdiff", 0, 0, 10, 4), rect("ntap", 13, 0, 17, 4), rect("nwell", -6, -6, 24, 12)],
             [rect("pdiff", 0, 0, 10, 4), rect("ntap", 14, 0, 18, 4), rect("nwell", -6, -6, 24, 12)]),
            # touching is allowed, also when the tap is narrower than the diffusion
            ([rect("ndiff", 0, 0, 10, 8), rect("ptap", 11, 2, 15, 6)], [rect("ndiff", 0, 0, 10, 8), rect("ptap", 10, 2, 14, 6)])],
    "3.1": [([rect("poly", 0, 0, 1, 9)], [rect("poly", 0, 0, 2, 9)])],
    "3.2": [(two("poly", 2), two("poly", 3)),
            # a notch in one piece counts too, and so do two gates on one diffusion
            ([rect("poly", 0, 0, 2, 9), rect("poly", 0, 0, 6, 2), rect("poly", 4, 0, 6, 9)],
             [rect("poly", 0, 0, 2, 9), rect("poly", 0, 0, 7, 2), rect("poly", 5, 0, 7, 9)]),
            (nmos(right=16) + [rect("poly", 8, -2, 10, 10)], nmos(right=16) + [rect("poly", 9, -2, 11, 10)]),
            # a jog is not a gap, although its two inner corners are only 2.8 apart
            (two("poly", 2), [rect("poly", 0, 0, 2, 9), rect("poly", 0, 7, 6, 9), rect("poly", 4, 7, 6, 16)]),
            (two("poly", 2), [rect("poly", 0, 0, 2, 9), rect("poly", 0, 7, 5, 9), rect("poly", 3, 7, 5, 16)])],
    "3.3": [(nmos(top=9), nmos(top=10))],
    "3.4": [(nmos(right=8), nmos(right=9))],
    "3.5": [([rect("ndiff", 0, 0, 8, 4), rect("poly", 0, 4, 8, 6)], [rect("ndiff", 0, 0, 8, 4), rect("poly", 0, 5, 8, 7)]),
            # a gate that widens right above the diffusion
            (nmos(top=12) + [rect("poly", 4, 8, 10, 12)], nmos(top=13) + [rect("poly", 4, 9, 10, 13)])],
    "4.1": [(nmos() + [rect("ptap", 8, 8, 12, 12)], nmos() + [rect("ptap", 9, 8, 12, 12)])],
    "5.1": [([rect("ndiff", 0, 0, 6, 6), rect("m1", 0, 0, 6, 6), rect("cont", 1, 1, 4, 3)],
             [rect("ndiff", 0, 0, 6, 6), rect("m1", 0, 0, 6, 6), rect("cont", 1, 1, 3, 3)]),
            ([rect("ndiff", 0, 0, 6, 6), rect("m1", 0, 0, 6, 6), rect("cont", 1, 1, 3, 2)],
             [rect("ndiff", 0, 0, 6, 6), rect("m1", 0, 0, 6, 6), rect("cont", 1, 1, 3, 3)])],
    "5.3": [([rect("ndiff", 0, 0, 9, 4), rect("m1", 0, 0, 9, 4), rect("cont", 1, 1, 3, 3), rect("cont", 5, 1, 7, 3)],
             [rect("ndiff", 0, 0, 9, 4), rect("m1", 0, 0, 9, 4), rect("cont", 1, 1, 3, 3), rect("cont", 6, 1, 8, 3)])],
    "5.2.b": [([rect("poly", 0, 0, 3, 4)] + cont("poly", 2, 2), [rect("poly", 0, 0, 4, 4)] + cont("poly", 2, 2))],
    "6.2.b": [([rect(d, 0, 0, 3, 4)] + cont(d, 2, 2) + w, [rect(d, 0, 0, 4, 4)] + cont(d, 2, 2) + w) for d, w in (
        ("ndiff", []), ("ptap", []), ("pdiff", [rect("nwell", -9, -9, 13, 13)]), ("ntap", [rect("nwell", -9, -9, 13, 13)]))],
    "7.3": [([rect("ndiff", 0, 0, 4, 4), rect("m1", 0, 0, 3, 4)] + cont("ndiff", 2, 2, m1=False),
             [rect("ndiff", 0, 0, 4, 4), rect("m1", 0, 0, 4, 4)] + cont("ndiff", 2, 2, m1=False)),
            # no metal at all: a contact to nowhere
            ([rect("ndiff", 0, 0, 4, 4)] + cont("ndiff", 2, 2, m1=False), [rect("ndiff", 0, 0, 4, 4)] + cont("ndiff", 2, 2))],
    "5.5.b": [(stack("poly", "m1", 2, 2, "a") + [rect("poly", 7, 0, 9, 10)], stack("poly", "m1", 2, 2, "a") + [rect("poly", 8, 0, 10, 10)]),
              # the same distance to another arm of the same piece is fine
              (stack("poly", "m1", 2, 2, "a") + [rect("poly", 7, 0, 9, 10)],
               stack("poly", "m1", 2, 2, "a") + [rect("poly", 7, 0, 9, 10), rect("poly", 2, 10, 9, 12), rect("poly", 0, 4, 2, 12)]),
              # corner to corner: 2 and 4 is 4.47, 3 and 4 is exactly 5
              (stack("poly", "m1", 2, 2, "a") + [rect("poly", 5, 7, 7, 13)], stack("poly", "m1", 2, 2, "a") + [rect("poly", 6, 7, 8, 13)])],
    "5.6.b": [(nmos(top=14, right=14, l=4) + cont("poly", 6, 10), nmos(top=14, right=14, l=4) + cont("poly", 6, 11))],
    "5.7.b": [(nmos(top=20, right=14, l=4) + cont("poly", 6, 11) + cont("poly", 6, 18), nmos(top=21, right=14, l=4) + cont("poly", 6, 12) + cont("poly", 6, 19))],
    "6.4": [(nmos() + cont("ndiff", 2, 4), nmos(right=14) + cont("ndiff", 9, 4))],
    "6.5.b": [(stack("ndiff", "m1", 2, 2, "a") + [rect("ndiff", 7, 0, 11, 4)], stack("ndiff", "m1", 2, 2, "a") + [rect("ndiff", 8, 0, 12, 4)]),
              # the other arm of the same diffusion is fine
              (stack("ndiff", "m1", 2, 2, "a") + [rect("ndiff", 7, 0, 10, 10)],
               stack("ndiff", "m1", 2, 2, "a") + [rect("ndiff", 7, 0, 10, 10), rect("ndiff", 0, 10, 10, 13), rect("ndiff", 0, 4, 3, 13)])],
    "6.7.b": [([rect("ndiff", 0, 0, 4, 9), rect("poly", 5, -2, 7, 11), rect("m1", 0, 0, 4, 9)] + cont("", 2, 2, False) + cont("", 2, 7, False), good)
              # farther away, or (rule 6.6.b) as near as 2 with a single contact
              for good in ([rect("ndiff", 0, 0, 4, 9), rect("poly", 6, -2, 8, 11), rect("m1", 0, 0, 4, 9)] + cont("", 2, 2, False) + cont("", 2, 7, False),
                           [rect("ndiff", 0, 0, 4, 9), rect("poly", 5, -2, 7, 11), rect("m1", 0, 0, 4, 9)] + cont("", 2, 2, False))],
    "6.8.b": [([rect("ndiff", 0, 0, 4, 4), rect("poly", 5, 0, 9, 4), rect("m1", 0, 0, 9, 4), rect("cont", 1, 1, 3, 3), rect("cont", 6, 1, 8, 3)],
               [rect("ndiff", 0, 0, 4, 4), rect("poly", 6, 0, 10, 4), rect("m1", 0, 0, 10, 4), rect("cont", 1, 1, 3, 3), rect("cont", 7, 1, 9, 3)])],
    "gate": [([rect("ndiff", 0, 0, 14, 10), rect("poly", 5, -2, 7, 5)], [rect("ndiff", 0, 0, 14, 10), rect("poly", 5, -2, 7, 12)]),
             # a gate with a bend
             ([rect("ndiff", 0, 0, 16, 12), rect("poly", 5, -2, 7, 7), rect("poly", 5, 5, 11, 7), rect("poly", 9, 5, 11, 14)],
              [rect("ndiff", 0, 0, 16, 12), rect("poly", 5, -2, 7, 14)]),
             # poly over a corner of the diffusion
             ([rect("ndiff", 0, 0, 12, 12), rect("poly", 8, 8, 14, 14)], [rect("ndiff", 0, 0, 12, 12), rect("poly", 13, 8, 19, 14)])],
    "tap": [([rect("ptap", 0, 0, 10, 4), rect("poly", 4, -2, 6, 6)], [rect("ptap", 0, 0, 10, 4), rect("poly", 11, -2, 13, 6)]),
            ([rect("ntap", 0, 0, 10, 4), rect("poly", 4, -2, 6, 6), rect("nwell", -4, -4, 14, 9)],
             [rect("ntap", 0, 0, 10, 4), rect("poly", 11, -2, 13, 6), rect("nwell", -4, -4, 14, 9)])],
    "implants": [([rect("ndiff", 0, 0, 6, 4), rect("ptap", 5, 0, 10, 4)], [rect("ndiff", 0, 0, 6, 4), rect("ptap", 6, 0, 10, 4)])],
    "landing": [(cont("", 2, 2), stack("ptap", "m1", 2, 2, "a")),
                # on top of a gate: touches poly and diffusion
                (nmos(right=16, l=6) + cont("poly", 7, 4), nmos(right=16, l=6, top=16) + cont("poly", 7, 12))],
}
for m in R.METALS:
    w, s, ws = R.METAL_WIDTH[m], R.METAL_SPACE[m], R.WIDE_SPACE[m]
    CASES[w.number] = [([rect(m, 0, 0, w - 1, 9)], [rect(m, 0, 0, int(w), 9)])]
    CASES[s.number] = [(two(m, s - 1), two(m, int(s)))]
    CASES[ws.number] = [([rect(m, 0, 0, 11, 20), rect(m, 11 + ws - 1, 0, 11 + ws + 3, 20)], [rect(m, 0, 0, 11, 20), rect(m, 11 + ws, 0, 11 + ws + 4, 20)]),
                        # 10 is not wide, and a wire that comes out of a wide piece is not "other" metal
                        ([rect(m, 0, 0, 11, 20), rect(m, 11 + ws - 1, 0, 11 + ws + 3, 20)], [rect(m, 0, 0, 10, 20), rect(m, 10 + s, 0, 10 + s + 4, 20)]),
                        ([rect(m, 0, 0, 11, 20), rect(m, 11 + ws - 1, 0, 11 + ws + 3, 20)], [rect(m, 0, 0, 11, 20), rect(m, 10, 8, 20, 12), rect(m, 16, 8, 20, 30)])]
for v in R.VIA_SIZE:
    (lo,), hi = R.CUTS[v]
    big = [rect(lo, 0, 0, 9, 6), rect(hi, 0, 0, 9, 6)]
    CASES[R.VIA_SIZE[v].number] = [(big + [rect(v, 1, 1, 4, 3)], big + [rect(v, 1, 1, 3, 3)])]
    CASES[R.VIA_SPACE[v].number] = [(big + [rect(v, 1, 1, 3, 3), rect(v, 5, 1, 7, 3)], big + [rect(v, 1, 1, 3, 3), rect(v, 6, 1, 8, 3)])]
    CASES[R.VIA_BELOW[v].number] = [([rect(lo, 0, 0, 5, 4), rect(hi, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)], [rect(lo, 0, 0, 6, 4), rect(hi, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)]),
                                    ([rect(hi, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)], [rect(lo, 0, 0, 9, 4), rect(hi, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)])]
    CASES[R.VIA_ABOVE[v].number] = [([rect(hi, 0, 0, 5, 4), rect(lo, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)], [rect(hi, 0, 0, 6, 4), rect(lo, 0, 0, 9, 4), rect(v, 3, 1, 5, 3)])]


def test_every_rule_has_a_case():
    assert set(CASES) == set(R.RULES)


TURNS = {"as drawn": lambda s: s, "mirrored": lambda s: mirror(s, 0), "flipped": lambda s: flip(s, 0), "transposed": transpose}


@pytest.mark.parametrize("number, bad, good", [(n, b, g) for n, pairs in CASES.items() for b, g in pairs],
                         ids=[f"{n}-{i}" for n, pairs in CASES.items() for i in range(len(pairs))])
def test_rule(number, bad, good):
    for name, turn in TURNS.items():
        found = drc(turn(bad))
        assert {v.rule for v in found} == {number}, (name, [str(v) for v in found])
        assert drc(turn(good)) == [], name


@pytest.mark.parametrize("shapes", [nmos(top=8), nmos(right=6)], ids=["poly stops at the edge", "no drain"])
def test_gate_edge_on_diffusion_edge(shapes):
    """Where both stop at the same line, neither reaches past the other: both rules say so."""
    assert {"3.3", "3.4"} <= {v.rule for v in drc(shapes)}


# ---- layout against schematic: two cells drawn by hand ---------------------------------

def frame(w):
    """What every hand-drawn cell here has: rails with a tap under each, and the well."""
    out = [rect("m1", 0, -4, w, 4, GND), rect("m1", 0, 76, w, 84, VDD), rect("nwell", -4, 48, w + 4, 86)]
    return out + stack("ptap", "m1", 4, 0, GND) + stack("ntap", "m1", 4, 80, VDD)


def inverter():
    return frame(16) + [
        *finger("n", 8, 6, 14, "A", GND, "Y"), *finger("p", 8, 58, 74, "A", VDD, "Y"),
        *stack("ndiff", "m1", 4, 10, GND), rect("m1", 2, 4, 6, 12, GND), *stack("ndiff", "m1", 12, 10, "Y"),
        *stack("pdiff", "m1", 4, 62, VDD), *stack("pdiff", "m1", 4, 70, VDD), rect("m1", 2, 60, 6, 76, VDD),
        *stack("pdiff", "m1", 12, 62, "Y"), *stack("pdiff", "m1", 12, 70, "Y"), rect("m1", 10, 8, 14, 72, "Y"),
        rect("poly", 7, 16, 9, 56, "A"), *stack("poly", "m1", 4, 36, "A"), rect("poly", 6, 34, 9, 38, "A"),
        rect("m1", 2, 26, 6, 46, "A")]


def nand2():
    """gnd [A] x [B] Y below, vdd [A] Y [B] vdd above. A sits next to gnd; in the schematic B does."""
    return frame(24) + [
        *finger("n", 8, 6, 14, "A", GND, "Y.n1"), *finger("n", 16, 6, 14, "B", "Y.n1", "Y"),
        *finger("p", 8, 58, 74, "A", VDD, "Y"), *finger("p", 16, 58, 74, "B", "Y", VDD),
        *stack("ndiff", "m1", 4, 10, GND), rect("m1", 2, 4, 6, 12, GND), *stack("ndiff", "m1", 20, 10, "Y"),
        *[s for x, n in ((4, VDD), (12, "Y"), (20, VDD)) for y in (62, 70) for s in stack("pdiff", "m1", x, y, n)],
        rect("m1", 2, 60, 6, 76, VDD), rect("m1", 18, 60, 22, 76, VDD),
        *wire("m1", [(20, 10), (20, 20), (12, 20), (12, 70)], "Y"),
        rect("poly", 7, 16, 9, 56, "A"), *stack("poly", "m1", 4, 36, "A"), rect("poly", 6, 34, 9, 38, "A"),
        rect("m1", 2, 26, 6, 46, "A"),
        rect("poly", 15, 16, 17, 56, "B"), *stack("poly", "m1", 20, 36, "B"), rect("poly", 15, 34, 18, 38, "B"),
        rect("m1", 18, 28, 22, 46, "B")]


def without(shapes, *gone):
    """The drawing without the shapes on `layer` whose centre is at one of the given points."""
    left = [s for s in shapes if (s[0], (s[1] + s[3]) // 2, (s[2] + s[4]) // 2) not in gone]
    assert len(left) == len(shapes) - len(gone), "the test removed the wrong number of shapes"
    return left


def check(shapes, cell, **kw):
    return lvs(shapes, fets(CELLS[cell]), CELLS[cell].pins, **kw)


@pytest.mark.parametrize("shapes, cell, w", [(inverter(), "INV", 16), (nand2(), "NAND2", 24)], ids=["INV", "NAND2"])
def test_good_cells(shapes, cell, w, tmp_path):
    assert [str(v) for v in drc(shapes)] == []
    row = shapes + mirror(shapes, 2 * w) + flip(shapes, 160) + flip(shapes, 0)       # with neighbours on three sides
    assert [str(v) for v in drc(row)] == []
    for turned in (shapes, mirror(shapes, w), flip(shapes, 80), transpose(shapes)):
        report = check(turned, cell)
        assert report.ok, str(report)
    # the same through a GDS file
    write_gds(shapes, tmp_path / "cell.gds")
    ly = kdb.Layout()
    ly.read(str(tmp_path / "cell.gds"))
    assert drc(ly.top_cell()) == [] and check(ly.top_cell(), cell).ok
    render(shapes, tmp_path / "cell.png")
    assert (tmp_path / "cell.png").stat().st_size > 5000


def test_extracted_list():
    got = {(f.kind, f.g, frozenset((f.s, f.d)), f.w, f.l, f.x0, f.y0, f.x1, f.y1) for f in extract(nand2()).fets}
    assert got == {("n", "A", frozenset((GND, "Y.n1")), 8, 2, 7, 6, 9, 14), ("n", "B", frozenset(("Y.n1", "Y")), 8, 2, 15, 6, 17, 14),
                   ("p", "A", frozenset((VDD, "Y")), 16, 2, 7, 58, 9, 74), ("p", "B", frozenset((VDD, "Y")), 16, 2, 15, 58, 17, 74)}


def crossed_nand2():
    """The upper half of gate B is wired to A instead."""
    cut = [s for s in nand2() if s != rect("poly", 15, 16, 17, 56, "B")]
    cut = [(*s[:5], "A") if s[0] == "poly" and s[2] == 56 and s[1] == 15 else s for s in cut]
    return cut + [rect("poly", 15, 16, 17, 38, "B"), rect("poly", 7, 50, 17, 53, "A"), rect("poly", 15, 50, 17, 56, "A")]


BROKEN = {   # name: (drawing, cell, words that the report must contain)
    "INV input and output exchanged": (rename(inverter(), {"A": "Y", "Y": "A"}), "INV", ["only in the layout", "gate Y 8/2, from A to gnd"]),
    "INV missing contact at the drain": (without(inverter(), ("cont", 12, 10)), "INV", ["open: Y is in 2 separate pieces", "ndiff (9,6)-(14,14)"]),
    "INV missing gate contact": (without(inverter(), ("cont", 4, 36)), "INV", ["open: A is in 2 separate pieces"]),
    "INV n too narrow": ([(l, a, b, c, 12, n) if (l, d) == ("ndiff", 14) else (l, a, b, c, d, n) for l, a, b, c, d, n in inverter()], "INV",
                         ["wrong size: n transistor, gate A 6/2, from Y to gnd", "the schematic has n transistor, gate A 8/2"]),
    "INV gate too long": (inverter() + [rect("poly", 7, 56, 10, 76, "A")], "INV", ["wrong size: p transistor, gate A 16/3"]),
    "INV output touches gnd": (inverter() + [rect("m1", 10, 0, 14, 10, "Y")], "INV", ["short: ", "are connected"]),
    "INV well tap without contact": (without(inverter(), ("cont", 4, 80)), "INV", ["open: vdd is in 2 separate pieces: [1] ntap (2,78)-(6,82)"]),
    "INV well tap without contact or name": (without(inverter(), ("cont", 4, 80), ("ntap", 4, 80)) + [rect("ntap", 2, 78, 6, 82)], "INV",
                                             ["ntap not connected to vdd in metal at (2,78)-(6,82)", "n-well without a tap to vdd"]),
    "INV no well tap": (without(inverter(), ("cont", 4, 80), ("ntap", 4, 80)), "INV", ["n-well without a tap to vdd"]),
    "INV no substrate tap": ([s for s in inverter() if s[0] != "ptap" and s[1:5] != (3, -1, 5, 1)], "INV", ["substrate has no tap to gnd"]),
    "INV source wired only through the well": (without(inverter(), ("cont", 4, 62), ("cont", 4, 70)), "INV", ["open: vdd is in 2 separate pieces"]),
    "INV p outside the well": ([s for s in inverter() if s[0] != "nwell"], "INV", ["p transistor outside an n-well"]),
    "INV pin without a name": (rename(inverter(), {"A": None}), "INV", ["pin A is not in the drawing"]),
    "INV strange name": (rename(inverter(), {"A": "IN"}), "INV", ["pin A is not in the drawing", "unknown name: IN"]),
    "INV named diffusion under the gate": (inverter() + [rect("ndiff", 2, 6, 14, 14, "Y")], "INV", ["lost name: Y on ndiff at (8,10)"]),
    "INV extra transistor": (inverter() + translate(finger("n", 0, 0, 8, "A", GND, "Y"), 40, 6), "INV", ["open: "]),
    "NAND2 crossed gate": (crossed_nand2(), "NAND2", ["wrong size: p transistor, gate A 32/2", "only in the schematic: p transistor, gate B 16/2"]),
    "NAND2 missing contact": (without(nand2(), ("cont", 20, 10)), "NAND2", ["open: Y is in 2 separate pieces"]),
    "NAND2 n too narrow": ([(l, a, b, c, 12, n) if l == "ndiff" and d == 14 and a > 11 else (l, a, b, c, d, n) for l, a, b, c, d, n in nand2()], "NAND2",
                           ["wrong size: n transistors", "B 6/2"]),
    "NAND2 inner node wired to gnd": (nand2() + stack("ndiff", "m1", 12, 10, "Y.n1") + [rect("m1", 10, 0, 14, 12, GND)], "NAND2",
                                      ["short: ", "only in the schematic: n transistors, gate (A 8/2 in series with B 8/2)"]),
    "NAND2 wrong name on the inner node": (rename(nand2(), {"Y.n1": "Y.p1"}), "NAND2", ["unknown name: Y.p1"]),
    "NAND2 checked as NOR2": (nand2(), "NOR2", ["only in the schematic: n transistor, gate A 8/2, from Y to gnd"]),
    "INV checked as INV4": (inverter(), "INV4", ["wrong size", "gate A 32/2"]),
}


@pytest.mark.parametrize("name", BROKEN)
def test_broken_cells(name):
    shapes, cell, words = BROKEN[name]
    report = check(shapes, cell)
    assert not report.ok
    for w in words:
        assert w in str(report), str(report)


def test_split_gnd_needs_join():
    """A tile whose ground arrives in two pieces: an error, unless the caller says they meet outside."""
    tile = [s for s in inverter() if s != rect("m1", 2, 4, 6, 12, GND)]       # source no longer reaches the rail
    assert "open: gnd is in 2 separate pieces" in str(check(tile, "INV"))
    assert check(tile, "INV", join=(GND,)).ok


def test_taps_from_outside():
    tile = [s for s in inverter() if s[0] not in ("ntap", "ptap") and s[1:5] not in ((3, -1, 5, 1), (3, 79, 5, 81))]
    assert not check(tile, "INV").ok
    assert check(tile, "INV", taps=False).ok


def test_parallel_fingers():
    """INV4 as four fingers side by side."""
    s = frame(40)
    for i, x in enumerate((8, 16, 24, 32)):
        left, right = ("Y", "RAIL") if i % 2 else ("RAIL", "Y")
        for kind, y0, y1, rail in (("n", 6, 14, GND), ("p", 58, 74, VDD)):
            s += rename(finger(kind, x, y0, y1, "A", left, right), {"RAIL": rail})
    for x, node in ((4, None), (12, "Y"), (20, None), (28, "Y"), (36, None)):
        s += stack("ndiff", "m1", x, 10, node or GND) + stack("pdiff", "m1", x, 66, node or VDD)
        s += [rect("m1", x - 2, 8, x + 2, 68, "Y")] if node else [rect("m1", x - 2, 0, x + 2, 12, GND), rect("m1", x - 2, 64, x + 2, 80, VDD)]
    s += [rect("m1", 10, 24, 30, 28, "Y"), rect("poly", 7, 44, 33, 50, "A"), *stack("poly", "m1", 20, 47, "A")]
    s += [rect("poly", x - 1, 16, x + 1, 56, "A") for x in (8, 16, 24, 32)]
    assert [str(v) for v in drc(s)] == []
    assert check(s, "INV4").ok, str(check(s, "INV4"))
    assert "wrong size: n transistor, gate A 32/2" in str(check(s, "INV"))


# ---- layout against schematic: what counts as the same circuit --------------------------
#
# These work on lists of transistors, without drawings, so that thousands of
# variations of every cell in the library can be tried.

def redrawn(cell, rng):
    """The same cell as another person might draw it: series transistors in another
    order, sources and drains exchanged, wide transistors in fingers, inner nodes unnamed."""
    def turn(e):
        if isinstance(e, str):
            return e
        args = [turn(a) for a in e[1:]]
        rng.shuffle(args)
        return (e[0], *args)

    out = []
    for o, e in cell.stages:
        out += stage_fets(o, turn(e), cell.fingers.get(o, 1))
    out += cell.extra
    outer = set(cell.pins) | {GND, VDD} | {f.g for f in out}
    names = {n: n if n in outer else f"${i}" for i, n in enumerate(sorted({x for f in out for x in (f.s, f.d)}))}
    drawn = []
    for f in out:
        s, d = rng.sample([names[f.s], names[f.d]], 2)
        n = rng.choice([1, 2]) if f.w % 2 == 0 else 1
        drawn += [Fet(f.kind, f.g, s, d, f.w // n, f.l)] * n
    rng.shuffle(drawn)
    return drawn


def paths(fs, pins):
    """What a list of transistors does, worked out without _networks: every way through inner
    nodes from one outer node to another, with the transistors on it, and the transistors in all."""
    fs = [Fet(k, g, *sorted((s, d)), w, l) for (k, g, s, d, l), w in _summed(fs).items()]
    outer = set(pins) | {GND, VDD} | {f.g for f in fs}
    found = Counter()

    def walk(start, node, used, inner):
        for i, f in enumerate(fs):
            if i in used or node not in (f.s, f.d) or (used and f.kind != fs[used[0]].kind):
                continue
            to = f.d if f.s == node else f.s
            if to in outer:                # (a way back to where it began does nothing)
                if start < to or (start == to and not used):
                    found[start, to, tuple(sorted((fs[j].kind, fs[j].g, fs[j].w, fs[j].l) for j in used + [i]))] += 1
            elif to not in inner:
                walk(start, to, used + [i], inner | {to})

    for n in outer:
        walk(n, n, [], {n})
    return found, Counter((f.kind, f.g, f.w, f.l) for f in fs)


def _summed(fs):
    total = Counter()
    for f in fs:
        total[f.kind, f.g, *sorted((f.s, f.d)), f.l] += f.w
    return total


def same(a, b, pins):
    return _compare(_networks(a, pins), _networks(b, pins), pins)[0]


@pytest.mark.parametrize("cell", CELLS.values(), ids=lambda c: c.name)
def test_equivalent_drawings_are_accepted(cell):
    rng = random.Random(cell.name)
    for _ in range(25):
        drawn = redrawn(cell, rng)
        assert same(drawn, fets(cell), cell.pins), drawn


@pytest.mark.parametrize("cell", CELLS.values(), ids=lambda c: c.name)
def test_single_changes_are_rejected(cell):
    """Change one thing about one transistor. The verdict must agree with the path oracle."""
    rng, good = random.Random(cell.name), fets(cell)
    nodes = sorted({n for f in good for n in (f.g, f.s, f.d)})
    rejected = 0
    for _ in range(60):
        fs = redrawn(cell, rng)
        i = rng.randrange(len(fs))
        f, other = fs[i], rng.choice(nodes)
        fs[i:i + 1] = rng.choice([
            [replace(f, g=other)], [replace(f, s=other)], [replace(f, d=other)], [replace(f, w=f.w + 1)], [replace(f, l=f.l + 1)],
            [replace(f, kind="p" if f.kind == "n" else "n")], [], [f, f]])
        want = paths(fs, cell.pins) == paths(good, cell.pins)
        assert same(fs, good, cell.pins) == want, (f, other, fs)
        rejected += not want
    assert rejected >= 45                 # the changes really do change something


def test_what_may_not_be_reordered():
    """Two stacks A-B and C-D side by side; joining their middles, or trading B for D, is another circuit."""
    f = lambda g, s, d: Fet("n", g, s, d, 8, 2)                                       # noqa: E731
    pins = ("A", "B", "C", "D", "Y")
    good = [f("A", "Y", "x"), f("B", "x", GND), f("C", "Y", "z"), f("D", "z", GND)]
    assert same(good, [f("B", "Y", "x"), f("A", "x", GND), f("D", "Y", "z"), f("C", "z", GND)], pins)
    assert not same(good, [f("A", "Y", "x"), f("D", "x", GND), f("C", "Y", "z"), f("B", "z", GND)], pins)
    assert not same(good, [f("A", "Y", "x"), f("B", "x", GND), f("C", "Y", "x"), f("D", "x", GND)], pins)
    # a middle node that is a pin, or that gates something, is not free to move
    assert not same(good, [f("B", "Y", "x"), f("A", "x", GND), f("C", "Y", "z"), f("D", "z", GND)], pins + ("x",))
    # unequal stacks in parallel are not one wider stack
    wide = lambda g, s, d, w: Fet("n", g, s, d, w, 2)                                 # noqa: E731
    one = [wide("A", "Y", "x", 16), wide("B", "x", GND, 16)]
    halves = lambda a1, b1, a2, b2: [wide("A", "Y", "x", a1), wide("B", "x", GND, b1), wide("A", "Y", "z", a2), wide("B", "z", GND, b2)]   # noqa: E731
    assert same(one, halves(8, 8, 8, 8), pins)
    assert not same(one, halves(12, 4, 4, 12), pins)


def test_rom_bank_schematic():
    """A memory bank of random contents: found equal without any inner names; one moved bit is found."""
    rng = random.Random(3)
    words = [rng.getrandbits(32) for _ in range(ROM_ROWS)]
    good, pins = rom_bank(words)
    hide = lambda n: n if n in pins or n in (GND, VDD) else f"${n}"                   # noqa: E731
    drawn = [replace(f, g=hide(f.g), s=hide(f.d), d=hide(f.s)) for f in good]
    rng.shuffle(drawn)
    equal, pairs = _compare(_networks(drawn, pins), _networks(good, pins), pins)
    assert equal and all(a.lstrip("$") == b for a, b in pairs.items())
    bit = next(k for k in range(32) if (words[7] ^ words[8]) >> k & 1)
    words[7] ^= 1 << bit
    words[8] ^= 1 << bit
    assert not same(drawn, rom_bank(words)[0], pins)
