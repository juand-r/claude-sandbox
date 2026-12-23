"""Arithmetic on engine T, and whether its times make sense."""
import pytest
from bench import CELLS, Bench, both_ways, random_bits
from flatten import flatten
from process import MODEL, SUPPLY, ohms

BITS = 32
MOSIS_STAGE_PS = 1e6 / (2 * 31 * 258.30)     # ring oscillator of 31 stages at 258.30 MHz, run T7CZ (see process.py)


def adder():
    """Ripple-carry adder: two XOR and three NAND gates per bit."""
    b = Bench()
    for i in range(BITS):
        a, y, c, d = f"a[{i}]", f"b[{i}]", f"c[{i}]", f"c[{i + 1}]"
        b.cell("XOR2", f"p{i}", a, y, f"p[{i}]")
        b.cell("XOR2", f"s{i}", f"p[{i}]", c, f"s[{i}]")
        b.cell("NAND2", f"g{i}", a, y, f"g[{i}]")
        b.cell("NAND2", f"t{i}", f"p[{i}]", c, f"t[{i}]")
        b.cell("NAND2", f"o{i}", f"g[{i}]", f"t[{i}]", d)
    return b.engine()


def put(t, a, b, carry):
    for i in range(BITS):
        t.drive(f"a[{i}]", (a >> i) & 1)
        t.drive(f"b[{i}]", (b >> i) & 1)
    t.drive("c[0]", carry)


ZERO = {**{f"{n}[{i}]": 0 for n in "ab" for i in range(BITS)}, "c[0]": 0}


def test_adder():
    t, r = adder(), random_bits(4)
    numbers = [(r.getrandbits(BITS), r.getrandbits(BITS), r.randrange(2)) for _ in range(500)]

    def steps(t):
        logs = []
        for a, b, carry in numbers:
            put(t, a, b, carry)
            t.settle()
            logs.append(t.events())
            assert t.word("s[%d]", BITS) + (t[f"c[{BITS}]"] << BITS) == a + b + carry
        return logs
    both_ways(t, ZERO, steps)


def test_carry_walks():
    """The carry passes one bit after the other, each because of the one before."""
    t = adder()
    assert t.inject({**ZERO, **{f"a[{i}]": 1 for i in range(BITS)}}) == 0
    t.log()
    t.drive("c[0]", 1)
    total = t.settle()
    events = t.events()
    when = {t.names[net]: time for time, net, _, _ in events}
    arrivals = [when[f"c[{i}]"] for i in range(BITS + 1)]
    gaps = [b - a for a, b in zip(arrivals, arrivals[1:])]
    assert min(gaps) > 0 and total >= arrivals[-1]
    assert max(gaps[1:-1]) == min(gaps[1:-1])                # all inner bits are alike
    # Follow the causes back from the last carry: it must lead through every carry to the input.
    row = next(i for i, e in enumerate(events) if t.names[e[1]] == f"c[{BITS}]")
    path = []
    while row != 0xFFFFFFFF:
        path.append(t.names[events[row][1]])
        assert events[row][3] == 0xFFFFFFFF or events[events[row][3]][0] < events[row][0]
        row = events[row][3]
    assert [n for n in path if n.startswith("c[")] == [f"c[{i}]" for i in range(BITS, -1, -1)]


def test_glitch_is_swallowed():
    """A pulse shorter than the delay of a gate does not come out; a long one does."""
    b = Bench()
    b.cell("INV", "i", "a", "y")
    b.cell("INV", "j", "y", "z")
    t = b.engine()
    t.inject({"a": 0})
    t.log()
    t.drive("a", 1)
    delay = t.settle()
    first = next(e[0] for e in t.events() if t.names[e[1]] == "y")
    assert 0 < first < delay
    for width, passes in ((first - 1, False), (delay * 3, True)):
        t.drive("a", 0)
        t.settle()
        assert t["y"] == 1
        t.drive("a", 1)
        t.wait(width)
        t.drive("a", 0)
        t.wait(0)
        assert t["y"] == (0 if passes else 1)
        t.settle()
        assert t["y"] == 1


def test_second_path():
    """The output of a NAND is on its way up through one transistor when the second one joins in.
    The earlier of the two arrival times counts: an early helper speeds it up, a late one never slows it down."""
    b = Bench()
    b.cell("NAND2", "u", "a", "b", "y")
    b.cell("INV", "load", "y", "z")
    t = b.engine()

    def rise(gap):
        """Time from the fall of a to the rise of y, when b falls `gap` ps after a (None: not at all)."""
        assert t.inject({"a": 1, "b": 1}) == 0
        t.log()
        t.drive("a", 0)
        if gap is not None:
            t.wait(gap)
            t.drive("b", 0)
        t.settle()
        assert t["y"] == 1
        return next(e[0] for e in t.events() if t.names[e[1]] == "y") + (gap or 0)
    alone = rise(None)
    assert rise(alone * 9 // 10) == alone
    assert abs(rise(alone // 10) - (alone // 10 + alone / 2)) <= 1


def test_ring_oscillator():
    """31 inverters in a ring. The time per stage must be of the order MOSIS measured on
    silicon. Ours is faster: gates switch at once here, and the wires are short."""
    b, n = Bench(), 31
    b.cell("NAND2", "i0", f"n[{n - 1}]", "on", "n[0]")
    for i in range(1, n):
        b.cell("INV", f"i{i}", f"n[{i - 1}]", f"n[{i}]")
    names, arrays = flatten(b.netlist())
    t = b.engine()
    assert t.inject({"on": 0}) == 0
    t.log(100000)
    t.drive("on", 1)
    t.lib.t_settle(200_000)
    rises = [e[0] for e in t.events() if t.names[e[1]] == "n[7]" and e[2] == 1]
    periods = [y - x for x, y in zip(rises[2:], rises[3:])]
    assert len(periods) > 10 and max(periods) - min(periods) <= 1
    stage = periods[0] / (2 * n)
    print(f"\nring oscillator: {stage:.0f} ps per stage, MOSIS measured {MOSIS_STAGE_PS:.0f} ps")
    assert 0.5 < stage / MOSIS_STAGE_PS < 1.5


@pytest.mark.parametrize("kind,value,constant", [("n", 0, 8840), ("n", 1, 19960), ("p", 0, 58920), ("p", 1, 21950)])
def test_resistances_follow_from_the_model(kind, value, constant):
    """The numbers in tsim.c are the ones process.py works out."""
    assert f"{constant}" in open(__file__.replace("tests/tsim/test_t_timing.py", "tsim/tsim.c")).read()
    assert abs(ohms(kind, value) - constant) < 0.002 * constant
    assert MODEL[kind]["vt"] < SUPPLY / 2


def test_delay_is_resistance_times_capacitance():
    """An inverter with a known load, compared with the product done by hand."""
    b = Bench()
    b.cell("INV", "u", "a", "y")
    for i in range(5):
        b.cell("INV", f"load{i}", "y", f"z{i}")
    names, arrays = flatten(b.netlist())
    t = b.engine()
    farads = float(arrays["cap"][names.index("y")])
    t.inject({"a": 0})
    t.log()
    for v, square, width in ((1, 8840, 8), (0, 21950, 16)):
        t.drive("a", v)
        t.settle()
        got = next(e[0] for e in t.events() if t.names[e[1]] == "y")
        assert abs(got - square * 2 / width * farads / 1000) <= 1


def test_all_static_cells_have_tables():
    """Every static gate must be worked out by table, otherwise the engine gets slow unnoticed."""
    b = Bench()
    for c in CELLS.values():
        if c.stages:
            b.cell(c.name, c.name.lower(), *[f"{c.name}.{p}" for p in c.pins])
    t = b.engine()
    assert t.info["lines"] == 0 and t.info["stages"] == sum(len(c.stages) for c in CELLS.values())
