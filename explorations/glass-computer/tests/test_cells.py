"""Check that the transistors of every cell compute the logic the cell claims.

The solver here is a plain switch-level one: a node takes the value of the
strongest conducting path to a supply or to a driven pin. It is written
independently of the simulators in tsim/.
"""
import itertools
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hw"))
from cells import CELLS, GND, VDD, evaluate, fets, logic  # noqa: E402


def strength(f):
    """3 = ordinary transistor, 2 = access transistor, 1 = weak pull-up."""
    if f.kind == "p" and f.l > 2:
        return 1
    return 2 if f.kind == "n" and f.w == 4 else 3


def settle(fs, driven, state):
    """Relax node values until nothing changes. driven: nodes forced from outside."""
    fixed = {VDD: 1, GND: 0, **driven}
    val = {**state, **fixed}
    nodes = {n for f in fs for n in (f.g, f.s, f.d)}
    for _ in range(200):
        on = [f for f in fs if val.get(f.g) is not None and val[f.g] == (1 if f.kind == "n" else 0)]
        best = {n: {0: 0, 1: 0} for n in nodes}
        for n, v in fixed.items():
            if n in best:
                best[n][v] = 9
        changed = True
        while changed:
            changed = False
            for f in on:
                for a, b in ((f.s, f.d), (f.d, f.s)):
                    if b in fixed:
                        continue
                    for v in (0, 1):
                        s = min(best[a][v], strength(f))
                        if s > best[b][v]:
                            best[b][v] = s
                            changed = True
        new = dict(val)
        for n in nodes:
            if n in fixed:
                continue
            lo, hi = best[n][0], best[n][1]
            if lo != hi:
                new[n] = int(hi > lo)
            elif lo > 0:
                new[n] = None          # a fight: unknown
        if new == val:
            return val
        val = new
    raise AssertionError("does not settle")


COMB = [c for c in CELLS.values() if not c.seq and c.stages]


@pytest.mark.parametrize("cell", COMB, ids=lambda c: c.name)
def test_static_cells(cell):
    for bits in itertools.product((0, 1), repeat=len(cell.inputs)):
        pins = dict(zip(cell.inputs, bits))
        got = settle(fets(cell), pins, {})
        for o, v in logic(cell, pins).items():
            assert got[o] == v, (cell.name, pins, o)


def test_flip_flop():
    cell = CELLS["DFF"]
    # A legal power-up state. Starting a cross-coupled pair with both sides equal
    # makes this solver oscillate, because it updates all nodes at the same time.
    fs, held = fets(cell), None
    state = {"n1": 0, "n2": 1, "n3": 1, "n4": 1, "Q": 0, "QN": 1}
    seq = [(d, ck) for d in (0, 1, 1, 0, 1, 0, 0, 1) for ck in (0, 1)]
    for i, (d, ck) in enumerate(seq):
        state = settle(fs, {"D": d, "CK": ck}, state)
        if ck:
            held = d
            state = settle(fs, {"D": 1 - d, "CK": 1}, state)     # D may change while the clock is high
        if held is not None:
            assert (state["Q"], state["QN"]) == (held, 1 - held), i


def test_latch():
    fs, state, held = fets(CELLS["LAT"]), {"sb": 1, "rb": 1, "Q": 0, "QN": 1}, None
    for d, g in [(1, 1), (1, 0), (0, 0), (0, 1), (1, 1), (0, 1), (0, 0), (1, 0), (1, 1)]:
        state = settle(fs, {"D": d, "G": g}, state)
        held = d if g else held
        assert (state["Q"], state["QN"]) == (held, 1 - held)


def test_register_bit():
    fs = fets(CELLS["REGBIT"]) + fets(CELLS["LOAD"])
    fs = [f if f.d != "Y" else type(f)(f.kind, f.g, f.s, "BA", f.w, f.l) for f in fs]
    fs += [type(fs[-1])("p", GND, VDD, "BB", 4, 8)]
    state = {"q": 0, "qb": 1}
    for w, wl, ra, rb in itertools.product((1, 0, 1), (1, 0), (0, 1), (0, 1)):
        before = state["q"]
        state = settle(fs, {"W": w, "WN": 1 - w, "WL": wl, "RA": ra, "RB": rb}, state)
        assert state["q"] == (w if wl else before) and state["qb"] == 1 - state["q"]
        assert state["BA"] == 1 - (ra & state["q"]) and state["BB"] == 1 - (rb & state["q"])


def test_expression_evaluator():
    assert evaluate(("or", ("and", "a", "b"), "c"), {"a": 1, "b": 0, "c": 1}) == 1
