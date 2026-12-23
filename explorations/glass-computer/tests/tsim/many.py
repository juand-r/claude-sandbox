"""Engine T against engine G on many random cases, for longer runs than the test suite.

    python tests/tsim/many.py SEED PROGRAMS FUZZES

The cases come from tests/hw/programs.py: random programs of 600 cycles, and fuzz
cases, 4096 single instructions, each in a random state of the whole machine. Stops
at the first difference. Prints the longest settling times and how many nets have
been 0 as well as 1, and names those outside the memories that have not.
A program takes about 3 seconds, a fuzz case about 40.
"""
import os
import random
import sys
import time

import numpy as np
from bench import ROOT
from flatten import flatten
from lockstep import Lockstep, load_json

sys.path.insert(0, os.path.join(ROOT, "tests", "hw"))
import programs  # noqa: E402

CYCLES = 600


def cases(seed, count, fuzzes):
    for k in range(count):
        c = programs.random_program(random.Random(f"many {seed} {k}"), f"program {seed}/{k}", CYCLES)
        yield c, c["events"], CYCLES
    for k in range(fuzzes):
        c = programs.fuzz(random.Random(f"many fuzz {seed} {k}"), f"fuzz {seed}/{k}")
        # T takes over the state in which G settles, then both run one more cycle.
        yield c, [[2 * cycle, change] for cycle, change in c["events"]], 2 * c["cycles"]


def main(seed, count, fuzzes):
    netlist = load_json(os.path.join(ROOT, "build", "netlist.json"))
    seen, cycles, slowest = 0, 0, {"high": (0,), "low": (0,)}
    begin = time.time()
    for case, events, end in cases(seed, count, fuzzes):
        both = Lockstep(*flatten(netlist, case["rom"], case["tables"]), case, netlist)
        both.run(events, 1, end)
        s = both.stats
        cycles += s.cycles
        seen |= both.seen()
        for phase in slowest:
            slowest[phase] = max(slowest[phase], (getattr(s, phase), both.t.names[getattr(s, phase + "_net")], case["name"], getattr(s, phase + "_cycle")))
        print(f"{case['name']}: {s.cycles} cycles agree, settled after at most {s.high} and {s.low} ps", flush=True)
    print(f"{cycles} cycles in {time.time() - begin:.0f} s. Longest settling times (ps, net, case, cycle): {slowest}")
    print(both.coverage(seen))
    logic = both.kinds["nets of the gate netlist"] + both.kinds["nets inside cells"]
    print("never both, outside the memories:", *[both.compared[n] for n in np.flatnonzero(seen[:logic] != 3)])


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
