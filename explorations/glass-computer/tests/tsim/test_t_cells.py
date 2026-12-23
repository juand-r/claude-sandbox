"""Every cell of hw/cells.py on engine T: all inputs, all changes from one to the other."""
import itertools

import pytest
from bench import CELLS, Bench, Schematic, both_ways, random_bits
from cells import evaluate, logic

COMBINATIONAL = [c for c in CELLS.values() if not c.seq and c.stages]


def single(cell, parts=Schematic):
    """The cell alone, pins connected to nets of the same name."""
    b = Bench()
    b.cell(cell.name, "u", *cell.pins)
    return b.engine(parts=parts)


@pytest.mark.parametrize("cell", COMBINATIONAL, ids=lambda c: c.name)
def test_every_change_of_inputs(cell):
    check_every_change(cell, single(cell))


def check_every_change(cell, t):
    """From every input combination to every other one: outputs and inner stages are right,
    nothing fights or floats, and tables and general method give the same events."""
    combinations = list(itertools.product((0, 1), repeat=len(cell.inputs)))
    pairs = [(a, b) for a in combinations for b in combinations]

    def steps(t):
        logs = []
        for pair in pairs:
            for values in pair:
                for pin, v in zip(cell.inputs, values):
                    t.drive(pin, v)
                t.settle()
                logs.append(t.events())
                state = dict(zip(cell.inputs, values))
                want = logic(cell, state)
                for out, expression in cell.stages:
                    state[out] = 1 - evaluate(expression, state)
                    assert t[out if out in cell.outputs else f"u.{out}"] == state[out], (pair, out)
                assert all(t[o] == v for o, v in want.items())
        return logs
    both_ways(t, {p: 0 for p in cell.inputs}, steps)


def test_output_arrives_after_input():
    """An inverter's output changes later than its input, and rising is slower than falling
    only as far as the p transistor is weaker (it is drawn twice as wide)."""
    t = single(CELLS["INV"])
    t.inject({"A": 0})
    t.drive("A", 1)
    fall = t.settle()
    t.drive("A", 0)
    rise = t.settle()
    assert 0 < fall < rise < 2 * fall


def test_flip_flop():
    check_flip_flop(single(CELLS["DFF"]))


def check_flip_flop(t):
    """Random moves of D and CK, compared with an edge-triggered model."""
    r = random_bits(1)
    moves = [(r.randrange(2), r.randrange(2)) for _ in range(2000)]

    def steps(t):
        logs, clock, held = [], 0, 0
        for d, ck in moves:
            # D moves first and settles: changing both at once would be a race.
            t.drive("D", d)
            t.settle()
            logs.append(t.events())
            t.drive("CK", ck)
            t.settle()
            logs.append(t.events())
            if ck and not clock:
                held = d
            clock = ck
            assert (t["Q"], t["QN"]) == (held, 1 - held)
        return logs
    both_ways(t, {"D": 0, "CK": 0, "Q": 0}, steps)


def test_flip_flop_hold_time():
    """D may change soon after the clock edge. The pads of the chip change 2 ns after it."""
    t = single(CELLS["DFF"])
    for q in (0, 1):
        assert t.inject({"D": 1 - q, "CK": 0, "Q": q}) == 0
        t.drive("CK", 1)
        t.wait(2000)
        t.drive("D", q)
        t.settle()
        assert t["Q"] == 1 - q


def test_latch():
    check_latch(single(CELLS["LAT"]))


def check_latch(t):
    """Random moves of D and G, compared with a model that follows while G is high."""
    r = random_bits(2)
    moves = [(r.randrange(2), r.randrange(2)) for _ in range(2000)]

    def steps(t):
        logs, gate, held = [], 0, 0
        for d, g in moves:
            for pin, v in (("D", d), ("G", g)):
                t.drive(pin, v)
                t.settle()
                logs.append(t.events())
                if pin == "G":
                    gate = v
                held = d if gate else held
                assert (t["Q"], t["QN"]) == (held, 1 - held), (d, g, pin)
        return logs
    both_ways(t, {"D": 0, "G": 0, "Q": 0}, steps)


def test_register_bit():
    check_register_bit()


def check_register_bit(parts=Schematic):
    """Writes through the drivers, reads through both ports, with the lines held up by LOADs."""
    b = Bench()
    b.cell("INV4", "dw", "nw", "W")
    b.cell("INV4", "dwn", "w", "WN")
    b.cell("INV", "inv", "w", "nw")
    b.cell("REGBIT", "bit", "WL", "RA", "RB", "W", "WN", "BA", "BB")
    b.cell("LOAD", "la", "BA")
    b.cell("LOAD", "lb", "BB")
    b.cell("INV", "ia", "BA", "a")
    b.cell("INV", "ib", "BB", "b")
    t = b.engine(parts=parts)
    r = random_bits(3)
    moves = [("w", "WL", "RA", "RB")[r.randrange(4)] for _ in range(3000)]

    def steps(t):
        logs, pins, held = [], {"w": 0, "WL": 0, "RA": 0, "RB": 0}, 1
        for pin in moves:
            pins[pin] ^= 1
            t.drive(pin, pins[pin])
            t.settle()
            logs.append(t.events())
            if pins["WL"]:
                held = pins["w"]
            assert t["bit.q"] == held and t["bit.qb"] == 1 - held
            assert t["a"] == (pins["RA"] & held) and t["b"] == (pins["RB"] & held)
        return logs
    both_ways(t, {"w": 0, "WL": 0, "RA": 0, "RB": 0, "bit.q": 1}, steps)


def test_all_cells_are_covered():
    """If a cell is added to the library, a test has to be added here."""
    tested = {c.name for c in COMBINATIONAL} | {"DFF", "LAT", "REGBIT", "LOAD"}
    assert tested == set(CELLS)
