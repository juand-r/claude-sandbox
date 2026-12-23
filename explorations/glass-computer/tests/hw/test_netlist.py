"""The netlist itself: rules of docs/ARCHITECTURE.md, names that others rely on,
and engine G's interface.

    .venv/bin/python -m pytest tests/hw          runs all tests of the circuit
"""
import copy
import os
import re
import sys
from collections import Counter

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
import gates  # noqa: E402
import glass  # noqa: E402
from native import STATE, Gates  # noqa: E402
from netlist import dumps, load, problems, report  # noqa: E402
from programs import RAM, encode  # noqa: E402

WIDE = "pc ir imm rs1 rs2 opb sum result target pcplus4 nextpc memrdata loaded storedata time".split()
SINGLE = "go stall halted fault tick spk taken regwrite memwrite memread".split()
# Bits of these buses that come straight from another bus and have its names.
BORROWED = {"imm": {31: "imm.sign[1]"}, "target": {0: "imm[0]", 1: "imm[1]"}, "pcplus4": {2: "pc_n[2]"}, "storedata": {i: f"rs2[{i}]" for i in range(8)}}
NO_NET = {name: {0: "gnd", 1: "gnd"} for name in ("pc", "nextpc", "pcplus4")}
UNITS = "pc pcinc target imm regs opsel adder compare logic shifter result loadalign storealign decode memctl timer tone keys romsel tabsel".split()


@pytest.fixture(scope="module")
def netlist():
    return load()


def test_build_is_fresh(netlist):
    """build/netlist.json and build/gates.c are what the present sources give."""
    assert dumps(glass.build().as_dict()) == dumps(netlist)
    with open(os.path.join(gates.BUILD, "gates.c")) as f:
        assert f.read() == gates.source(netlist)


def test_rules(netlist):
    """Only cells of the library, one driver per net, no supply on an input, limited
    fan-out, every net in a described bus, unique names, no loops."""
    assert problems(netlist) == []


def cell(d, name):
    return next(c for c in d["cells"] if c[0] == name)


def tie(d):
    cell(d, "sum[4]")[2][0] = 1


def second_driver(d):
    cell(d, "sum[4]")[2][2] = cell(d, "sum[5]")[2][2]


def heavy(d):
    for k in range(14):
        cell(d, f"logic.and[{k}]")[2][0] = d["nets"].index("adder.half[9]")


def undescribed(d):
    d["buses"] = [b for b in d["buses"] if b["name"] != "adder.half"]


def same_name(d):
    cell(d, "sum[4]")[0] = "sum[5]"


def line_without_load(d):
    d["cells"] = [c for c in d["cells"] if c[0] != "romsel.line_load[3]"]


@pytest.mark.parametrize("change,message", [
    (tie, "sum[4].A is tied to a supply"), (second_driver, "sum[5] has 2 drivers"), (heavy, "adder.half[9] (XOR2) drives 1"),
    (undescribed, "adder.half[0] is in no bus"), (same_name, "two cells are called sum[5]"), (line_without_load, "shared line romsel.line[3]: 0 pull-ups")])
def test_rules_notice(netlist, change, message):
    d = copy.deepcopy(netlist)
    change(d)
    assert any(message in p for p in problems(d)), problems(d)


def test_rules_notice_a_loop(netlist):
    d = copy.deepcopy(netlist)
    cell(d, "adder.half[3]")[2][0] = d["nets"].index("sum[7]")
    with pytest.raises(ValueError, match="loop"):
        problems(d)


def test_names_in_the_contract(netlist):
    bus = {b["name"]: b for b in netlist["buses"]}
    for name in WIDE:
        others = {**NO_NET.get(name, {}), **BORROWED.get(name, {})}
        assert [netlist["nets"][n] for n in bus[name]["nets"]] == [others.get(i, f"{name}[{i}]") for i in range(32)]
    for name in SINGLE:
        assert bus[name]["width"] == 1
    assert [u["id"] for u in netlist["units"]] == UNITS
    assert set(netlist["ports"]) == {"clk", "reset", "spk", "halted", "fault", *[f"key[{i}]" for i in range(6)]}
    assert {m["name"]: m["kind"] for m in netlist["macros"]} == {"ram": "ram", "tab0": "rom", "tab1": "rom", **{f"rom{b}": "rom" for b in range(16)}}
    for b in netlist["buses"]:
        assert b["unit"] in UNITS and b["width"] == len(b["nets"]) and len(b["desc"]) > 5, b["name"]


def test_one_bit_of_the_adder(netlist):
    """docs/DIVE.md: "One bit of the sum: two XOR gates and three NAND gates"."""
    for bit in range(32):
        assert Counter(c[1] for c in netlist["cells"] if c[3] == "adder" and c[4] == bit) == {"XOR2": 2, "NAND2": 3}


def test_bits(netlist):
    """A gate that drives bit i of a word is marked with bit i, control with -1. A
    carry belongs to the column that makes it: adder.carry[5] comes from bit 4."""
    carries = ("adder.carry", "pcinc.carry", "target.carry", "timer.carry", "tone.some")
    single = {"imm.sign11_n": 11, "imm.branch11_n": 11, "imm.jump11_n": 11, "target.first_carry": 2, "adder.carry_out": 31}
    for name, _, _, _, bit in netlist["cells"]:
        m = re.fullmatch(r"(.*)\[(\d+)\]", name)
        assert bit == -1 or bit == (int(m[2]) - (m[1] in carries) if m else single[name]), name
    marked = Counter(c[3] for c in netlist["cells"] if c[4] >= 0)
    assert all(marked[u] > 15 for u in "pc pcinc target imm regs opsel adder logic shifter result loadalign storealign timer tone".split())
    assert marked["decode"] == 0


def test_counts_in_the_readme(netlist):
    """hw/README.md shows the counts of the present netlist."""
    with open(os.path.join(HERE, "..", "..", "hw", "README.md")) as f:
        text = f.read()
    for line in report(netlist).splitlines()[1:]:
        unit, cells, transistors = line.split()[:3]
        assert f"| {unit} | {cells} | {transistors} |" in text
    assert f"a list of {len(netlist['cells'])} logic" in text


# ---------------------------------------------------------- engine G's interface

@pytest.fixture
def g():
    return Gates()


def test_power_up(g):
    """The pattern of section 7.5, computed here from its description."""
    x, values = 0x9E3779B9, []
    for _ in range(1536 + 15):
        x = (x ^ x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x = (x ^ x << 5) & 0xFFFFFFFF
        values.append(x)
    g.ram[:], g.regs[:], g.state[:] = 1, 1, 1
    g.power_up()
    assert g.ram.tolist() == values[:1536] and g.regs.tolist() == [0, *values[1536:]] and not g.state.any()


# x1 counts, x2 points to RAM, x3 comes back from RAM.
COUNTER = [encode("lui", 2, imm=RAM >> 12), encode("addi", 1, 0, imm=0), encode("addi", 1, 1, imm=1), encode("sw", 0, 2, 1, 64),
           encode("lw", 3, 2, imm=64), encode("jal", 0, imm=-12)]


def everything(g):
    return g.words.tolist(), g.state.tolist(), g.regs.tolist(), g.ram.tolist()


def start(g, rom):
    g.power_up()
    g.load(rom, [])
    g.set_reset(1)
    assert g.run(2) == 2
    g.set_reset(0)


@pytest.mark.parametrize("rom", [COUNTER, [encode("wfi"), encode("addi", 1, 1, imm=1), encode("jal", 0, imm=-8)]], ids=["counting", "sleeping"])
def test_words_after_run(g, rom):
    """g_run leaves the settled values of the last cycle it ran, as g_step does."""
    for n in (1, 2, 3, 50, 16383, 16384, 16385, 40000):
        start(g, rom)
        g.step(n)
        slow = everything(g)
        start(g, rom)
        assert g.run(n) == n
        assert everything(g) == slow, n


def test_settle(g):
    """g_settle computes the words for the present state and changes nothing else."""
    start(g, COUNTER)
    g.run(8)
    before = everything(g)[1:]
    g.settle()
    words = g.words.tolist()
    assert everything(g)[1:] == before
    g.step(1)
    assert g.words.tolist() == words and everything(g)[1:] != before


def test_run_stops_when_halted(g):
    start(g, [encode("addi", 1, 0, imm=5), encode("ecall")])
    assert g.run(10) == 2                        # the cycle that halts counts
    assert g.words[g.bus["ir"]] == 0x73 and g.words[g.bus["halted"]] == 0      # halted is high from the next cycle on
    assert g.state[STATE.index("halted")] == 1 and g.state[STATE.index("fault")] == 0
    assert g.run(10) == 0
    g.set_reset(1)
    assert g.run(3) == 3                         # a reset wakes it


def test_gates_json(netlist, g):
    """Every net outside the supplies has a word and a bit, and its bus agrees."""
    assert (g.net_word[2:] >= 0).all() and (g.net_word[:2] == -1).all()
    for b in netlist["buses"]:
        for i, n in enumerate(b["nets"]):
            if n > 1 and g.net_word[n] == g.bus[b["name"]]:
                assert g.net_bit[n] == i
    start(g, COUNTER)
    g.run(1000)
    # A bus that shares nets with another one shows the same values.
    values = g.nets()
    for b in netlist["buses"]:
        assert g.words[g.bus[b["name"]]] == sum(int(values[n]) << i for i, n in enumerate(b["nets"])), b["name"]
    assert np.array_equal(values[:2], [0, 0])
