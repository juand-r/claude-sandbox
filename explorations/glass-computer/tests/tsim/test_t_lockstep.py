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
    # T cannot jump to another state in the middle of a run, so leave out the jump of the clock counter.
    pads = [[cycle, {k: v for k, v in change.items() if k != "state"}] for cycle, change in c["events"]]
    return c, pads


def engines(netlist, image, change=None):
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    if change:
        change({n: i for i, n in enumerate(names)}, arrays)
    return Lockstep(names, arrays, image, netlist)


@pytest.mark.parametrize("seed", range(6))
def test_random_programs(netlist, seed):
    image, pads = case(seed)
    both = engines(netlist, image)
    both.run(pads, 1, CYCLES)
    s = both.stats
    assert s.cycles == CYCLES - 1
    print(f"\nprogram {seed}: {s.cycles} cycles, longest settling time {s.high} ps with the clock high, {s.low} ps low")


def test_pieces(netlist):
    """A run that starts in the middle, from the state of G, meets the same values, and
    the same times: nothing that matters is missing from the state."""
    image, pads = case(1)
    both = engines(netlist, image)
    both.run(pads, 1, 400)
    whole = both.t.values()
    both.run(pads, 250, 400)
    assert both.stats.cycles == 150
    different = np.flatnonzero(both.t.values() != whole)
    assert both.t.in_stack()[different].all()


# ---- does it notice? Every fault below must be found, and found in the right place.

def fails(both, pads, end=CYCLES):
    with pytest.raises(Difference) as e:
        both.run(pads, 1, end)
    return str(e.value)


@pytest.mark.parametrize("what,index,bit,name", [("regs", 9, 13, "regs.x9[13].q"), ("ram", 700, 21, "ram.q[87][149]")])
def test_flipped_memory_bit_in_g(netlist, what, index, bit, name):
    image, pads = case(2)
    both = engines(netlist, image)
    both.run(pads, 1, 100)
    getattr(both, what)[index] ^= 1 << bit
    with pytest.raises(Difference, match=name.replace("[", r"\[")):
        both.both(1)


def test_wrong_instruction_bit(netlist):
    image, pads = case(3)
    other = {**image, "rom": list(image["rom"])}
    other["rom"][0] ^= 1 << 30
    names, arrays = flatten(netlist, other["rom"], other["tables"])
    message = fails(Lockstep(names, arrays, image, netlist), pads)
    assert "ir[30]" in message and "rom0.bl[30]" in message


def test_swapped_inputs(netlist):
    """Two transistors of the adder have each other's gate connection: bits 4 and 5 of the sum get the wrong carry."""
    def swap(ids, a):
        one, two = (np.flatnonzero(a["gate"] == ids[f"adder.carry[{i}]"])[0] for i in (4, 5))
        a["gate"][[one, two]] = a["gate"][[two, one]]
    image, pads = case(4)
    assert re.search(r"sum\[[45]\]", fails(engines(netlist, image, swap), pads))


@pytest.mark.parametrize("node", ["ram.q[87][149]", "regs.x9[13].q", "result[7]", "rom0.r[0]"])
def test_missing_transistor(netlist, node):
    """The first n transistor that pulls this net low is gone."""
    def cut(ids, a):
        t = np.flatnonzero((a["type"] == 0) & (a["drain"] == ids[node]))[0]
        a["source"][t] = a["drain"][t]
    image, pads = case(5)
    fails(engines(netlist, image, cut), pads)
