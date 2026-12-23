"""Deliberately broken netlists: engine T must notice, name the net, and recover."""
import itertools

import pytest
from bench import CELLS, Bench, both_ways, random_bits
from cells import Fet, evaluate, fets
from engine import Engine
from flatten import Flat, flatten


def transistors(nets, fets):
    """An engine for a loose list of transistors (kind, gate, source, drain, width, length)."""
    flat = Flat(["gnd", "vdd", *nets])
    flat.add("t", [Fet(*f) for f in fets], {n: i + 2 for i, n in enumerate(nets)})
    return Engine(flat.names, flat.arrays())


def alone(cell):
    """The cell with an inverter behind it, so that somebody relies on the output."""
    b = Bench()
    b.cell(cell, "u", *CELLS[cell].pins)
    b.cell("INV", "behind", "Y", "z")
    return b.netlist()


def without(cell, index):
    """The same with one transistor left out."""
    names, arrays = flatten(alone(cell))
    keep = [i for i in range(len(arrays["type"])) if i != index]
    return Engine(names, {k: v[keep] if k != "cap" else v for k, v in arrays.items()})


def test_two_gates_on_one_net():
    b = Bench()
    b.cell("INV", "one", "a", "y")
    b.cell("INV", "two", "b", "y")
    b.cell("NAND2", "after", "y", "c", "z")
    t = b.engine()
    assert t.inject({"a": 0, "b": 0, "c": 1}) == 0
    assert (t["y"], t["z"]) == (1, 0)
    t.drive("b", 1)
    t.settle()
    assert t["y"] == 2 and t["z"] == 2                       # unknown, and it spreads
    info = t.info
    assert info["fights"] > 0 and t.names[info["first_net"]] == "y"
    t.drive("c", 0)                                          # one low input decides the NAND
    t.settle()
    assert t["z"] == 1
    t.drive("a", 1)                                          # both pull down: no fight, all known again
    t.drive("c", 1)
    t.settle()
    assert (t["y"], t["z"]) == (0, 1)
    fights = t.info["fights"]
    t.drive("a", 0)
    t.drive("b", 0)
    t.settle()
    assert (t["y"], t["z"]) == (1, 0) and t.info["fights"] == fights


def test_stronger_side_wins():
    """Weak pull-up, access transistor and ordinary transistor on one line."""
    t = transistors(["w", "a", "o", "line", "out"], [
        ("p", "w", "vdd", "line", 4, 8), ("n", "a", "gnd", "line", 4, 2), ("p", "o", "vdd", "line", 16, 2),
        ("n", "line", "gnd", "out", 8, 2), ("p", "line", "vdd", "out", 16, 2)])
    for w, a, o in itertools.product((0, 1), repeat=3):
        if (w, a, o) == (1, 0, 1):
            continue                                         # nothing conducts: that is the next test
        assert t.inject({"w": w, "a": a, "o": o}) == 0
        want = 1 if not o else 0 if a else 1
        assert t["line"] == want and not t.problems(), (w, a, o)


def test_stronger_signal_hides_a_weaker_one():
    """m is held at 0 by an ordinary transistor and pulled up by an access transistor.
    Through a weak transistor only the 0 of m may be seen on y, not the 1 behind it."""
    t = transistors(["on", "m", "y", "out"], [
        ("n", "on", "gnd", "m", 8, 2), ("n", "on", "vdd", "m", 4, 2), ("p", "gnd", "m", "y", 4, 8),
        ("n", "y", "gnd", "out", 8, 2), ("p", "y", "vdd", "out", 16, 2)])
    assert t.inject({"on": 1}) == 0
    assert (t["m"], t["y"], t["out"]) == (0, 0, 1) and not t.problems()


def test_losing_the_stronger_side():
    """An ordinary and an access transistor hold a line low against a 1 that comes through
    another access transistor. When the ordinary one lets go, both sides are equally strong."""
    t = transistors(["strong", "helper", "join", "line", "far", "out"], [
        ("n", "strong", "gnd", "line", 8, 2), ("n", "helper", "gnd", "line", 4, 2), ("n", "join", "line", "far", 4, 2),
        ("p", "gnd", "vdd", "far", 16, 2), ("n", "line", "gnd", "out", 8, 2), ("p", "line", "vdd", "out", 16, 2)])
    assert t.inject({"strong": 1, "helper": 1, "join": 1}) == 0
    assert (t["line"], t["far"], t["out"]) == (0, 1, 1)
    t.drive("strong", 0)
    t.settle()
    assert (t["line"], t["far"]) == (2, 1) and t.info["fights"] > 0


def test_line_without_load_floats():
    """A read line that lost its always-on load: pulled low it stays low, and this is reported."""
    b = Bench()
    b.cell("REGBIT", "bit", "WL", "RA", "RB", "W", "WN", "BA", "BB")
    b.cell("INV4", "d1", "nw", "W")
    b.cell("INV4", "d2", "w", "WN")
    b.cell("INV", "n", "w", "nw")
    b.cell("LOAD", "lb", "BB")
    b.cell("INV", "ra", "BA", "a")
    b.cell("INV", "rb", "BB", "b")
    t = b.engine()
    t.inject({"w": 1, "WL": 0, "RA": 1, "RB": 1, "bit.q": 1})
    assert t["a"] == 1 and t["b"] == 1 and not t.problems()
    t.drive("RA", 0)
    t.drive("RB", 0)
    t.settle()
    assert t["b"] == 0
    assert t["a"] == 1                                       # wrong value kept: the line floats
    assert t.info["floats"] > 0 and t.names[t.info["first_net"]] == "BA"


@pytest.mark.parametrize("cell", ["INV", "NAND2", "NAND3", "NOR3", "AOI22", "OAI21"])
def test_every_missing_transistor_is_noticed(cell):
    """Any single transistor left out of a gate makes its output float for some input."""
    pins = CELLS[cell].inputs
    count = len(fets(CELLS[cell]))
    for index in range(count):
        t = without(cell, index)
        t.inject({p: 0 for p in pins})
        found = t.info["floats"]
        for a, b in itertools.product(itertools.product((0, 1), repeat=len(pins)), repeat=2):
            for values in (a, b):
                for p, v in zip(pins, values):
                    t.drive(p, v)
                t.settle()
            found += t.info["floats"]
        assert found, f"{cell} without transistor {index}"


def test_shorted_output_is_noticed():
    """An extra transistor that always pulls the output of an inverter low."""
    t = transistors(["a", "y"], [
        ("n", "a", "gnd", "y", 8, 2), ("p", "a", "vdd", "y", 16, 2), ("n", "vdd", "gnd", "y", 8, 2)])
    t.inject({"a": 1})
    assert t["y"] == 0 and not t.problems()
    t.drive("a", 0)
    t.settle()
    assert t["y"] == 2 and t.info["fights"] == 1


def test_supply_short_is_refused():
    with pytest.raises(ValueError, match="joins gnd and vdd"):
        transistors(["a"], [("n", "a", "gnd", "vdd", 8, 2)])


def test_oscillation_is_reported():
    b = Bench()
    for i in range(3):
        b.cell("INV", f"i{i}", f"n{i}", f"n{(i + 1) % 3}")
    t = b.engine()
    t.inject({"n0": 0, "n1": 1, "n2": 0})
    assert t.info["unstable"] == 1


def test_guessed_and_moved_nets_are_counted():
    """A flip-flop whose state is not given has to be guessed; a wrong value does not stay."""
    b = Bench()
    b.cell("DFF", "ff", "d", "ck", "q", "qn")
    t = b.engine()
    assert t.inject({"d": 1, "ck": 0, "q": 1}) == 0 and t["qn"] == 0
    assert t.inject({"d": 1, "ck": 0}) == 1 and t.info["guessed"] == 1
    assert t["q"] == 1 - t["qn"]
    assert t.inject({"d": 1, "ck": 0, "q": 1, "qn": 0, "ff.n1": 0}) > 0 and t.info["moved"] == 1
    assert t["ff.n1"] == 1


@pytest.mark.parametrize("cell", [c for c in CELLS.values() if not c.seq and c.stages], ids=lambda c: c.name)
def test_unknown_inputs(cell):
    """With unknown inputs the output may only be known if every way to fill them in agrees.
    Where each input is used once it must then be known."""
    t = Engine(*flatten(alone(cell.name)))
    t.inject({p: 0 for p in cell.inputs})
    seen_unknown = 0

    def output(values):
        state = dict(zip(cell.inputs, values))
        for out, expression in cell.stages:
            state[out] = 1 - evaluate(expression, state)
        return state["Y"]
    combinations = list(itertools.product((0, 1, 2), repeat=len(cell.inputs)))
    for values in combinations + combinations[::-1]:
        for p, v in zip(cell.inputs, values):
            t.drive(p, v)
        t.settle()
        possible = {output(fill) for fill in itertools.product(*[(0, 1) if v == 2 else (v,) for v in values])}
        if len(possible) == 2:
            assert t["Y"] == 2, values
            seen_unknown += 1
        elif cell.name not in ("XOR2", "XNOR2", "MUX2") or 2 not in values:
            assert {t["Y"]} == possible, values
        else:
            assert t["Y"] in possible | {2}, values
    assert seen_unknown and not t.info["fights"] and not t.info["floats"]


@pytest.mark.parametrize("cell", [c for c in CELLS.values() if not c.seq and c.stages], ids=lambda c: c.name)
def test_recovery_from_unknown_inputs(cell):
    """Random inputs, some of them unknown: tables and general method agree on every event.
    After all known combinations nothing is unknown any more, also not inside the stacks."""
    t = Engine(*flatten(alone(cell.name)))
    r = random_bits(5)
    moves = [[r.randrange(3) for _ in cell.inputs] for _ in range(300)] + list(itertools.product((0, 1), repeat=len(cell.inputs)))

    def steps(t):
        logs = []
        for values in moves:
            for p, v in zip(cell.inputs, values):
                t.drive(p, v)
            t.settle()
            logs.append(t.events())
        assert 2 not in t.values()
        return logs
    both_ways(t, {p: 0 for p in cell.inputs}, steps)
