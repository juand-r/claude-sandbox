"""Engine T against engine G on the whole chip (needs build/netlist.json, gates.c and gates.json).

The programs come from tests/hw/programs.py. Every net of the chip that works a gate
is compared in every cycle, see tsim/lockstep.c."""
import os
import random
import re
import sys

import numpy as np
import pytest
from bench import ROOT
from flatten import flatten
from lockstep import Difference, Lockstep, load_json

sys.path.insert(0, os.path.join(ROOT, "tests", "hw"))
import programs  # noqa: E402

pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "build", "gates.json")), reason="engine G is not built")
CYCLES = 600


@pytest.fixture(scope="module")
def netlist():
    return load_json(os.path.join(ROOT, "build", "netlist.json"))


def case(seed):
    c = programs.random_program(random.Random(f"tsim {seed}"), f"tsim {seed}", CYCLES)
    return c, c["events"]


def engines(netlist, image, change=None):
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    if change:
        change({n: i for i, n in enumerate(names)}, arrays)
    return Lockstep(names, arrays, image, netlist)


def report(name, both):
    s = both.stats
    print(f"\n{name}: {s.cycles} cycles, longest settling time {s.high} ps with the clock high, {s.low} ps low\n{both.coverage()}")


@pytest.mark.parametrize("seed", range(6))
def test_random_programs(netlist, seed):
    """Cycles 0 and 2 run on G alone, and T takes over: at the start, and where the clock counter jumps."""
    image, events = case(seed)
    both = engines(netlist, image)
    both.run(events, 1, CYCLES)
    assert both.stats.cycles == CYCLES - 2
    report(f"program {seed}", both)


def test_forced_states(netlist):
    """Single instructions, legal and nearly legal, each in a random state of the whole machine.
    T must find nothing to change in the state in which G settles, and then runs one cycle."""
    count = 1000
    image = programs.fuzz(random.Random("tsim fuzz"), "tsim fuzz")
    both = engines(netlist, image)
    both.run([[2 * k, change] for k, change in image["events"][:count]], 1, 2 * count)
    assert both.stats.cycles == count
    report("forced states", both)


def test_pieces(netlist):
    """A run that starts in the middle, from the state of G, meets the same values, and
    the same times: nothing that matters is missing from the state."""
    image, events = case(1)
    both = engines(netlist, image)
    both.run(events, 1, 400)
    whole = both.t.values()
    both.run(events, 250, 400)
    assert both.stats.cycles == 150
    different = np.flatnonzero(both.t.values() != whole)
    assert both.t.in_stack()[different].all()


def test_slowest_cycles(netlist):
    """The replay of the slowest cycles ends at the times and nets that the whole run
    reported, and does not touch what was counted there."""
    image, events = case(0)
    both = engines(netlist, image)
    both.run(events, 1, 300)
    stats = both.stats
    for phase in ("high", "low"):
        cycle, path = both.slowest(stats, events, 1, phase)
        assert cycle == getattr(stats, phase + "_cycle")
        time, net, _ = path[-1]
        assert (time, net) == (getattr(stats, phase), both.t.names[getattr(stats, phase + "_net")])
        assert path[0][:2] == (0, "clk") and all(a[0] <= b[0] for a, b in zip(path, path[1:]))
    assert stats.cycles == 298


# ---- does it notice? Every fault below must be found, and found in the right place.

def fails(both, events, end=CYCLES):
    with pytest.raises(Difference) as e:
        both.run(events, 1, end)
    return str(e.value)


@pytest.mark.parametrize("what,index,bit,name", [("regs", 9, 13, "regs.x9[13].q"), ("ram", 700, 21, "ram.q[87][149]")])
def test_flipped_memory_bit_in_g(netlist, what, index, bit, name):
    image, events = case(2)
    both = engines(netlist, image)
    both.run(events, 1, 100)
    getattr(both, what)[index] ^= 1 << bit
    with pytest.raises(Difference, match=name.replace("[", r"\[")):
        both.both(1)


def test_wrong_instruction_bit(netlist):
    image, events = case(3)
    other = {**image, "rom": list(image["rom"])}
    other["rom"][0] ^= 1 << 30
    names, arrays = flatten(netlist, other["rom"], other["tables"])
    message = fails(Lockstep(names, arrays, image, netlist), events)
    began = re.findall(r"(\S+): .* with equal inputs", message)
    assert "rom0.bl[30]" in began and len(began) <= 2 and "ir[30]" in message


def test_swapped_inputs(netlist):
    """Two transistors of the adder have each other's gate connection: bits 4 and 5 of the sum get the wrong carry."""
    def swap(ids, a):
        one, two = (np.flatnonzero(a["gate"] == ids[f"adder.carry[{i}]"])[0] for i in (4, 5))
        a["gate"][[one, two]] = a["gate"][[two, one]]
    image, events = case(4)
    assert re.search(r"sum\[[45]\]", fails(engines(netlist, image, swap), events))


@pytest.mark.parametrize("node", ["ram.q[87][149]", "regs.x9[13].q", "result[7]", "rom0.r[0]"])
def test_missing_transistor(netlist, node):
    """The first n transistor that pulls this net low is gone."""
    def cut(ids, a):
        t = np.flatnonzero((a["type"] == 0) & (a["drain"] == ids[node]))[0]
        a["source"][t] = a["drain"][t]
    image, events = case(5)
    fails(engines(netlist, image, cut), events)
