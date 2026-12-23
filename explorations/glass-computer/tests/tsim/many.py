"""Engine T against engine G on many random cases, for longer runs than the test suite.

    python tests/tsim/many.py SEED PROGRAMS FUZZES

First comes a program that uses every word of the RAM and of the tables. The other
cases come from tests/hw/programs.py: random programs of 600 cycles, and fuzz cases,
4096 single instructions, each in a random state of the whole machine. Stops at the
first difference. Prints the longest settling times and how many nets have been 0 as
well as 1, and names those that have not.
A program takes about 3 seconds, a fuzz case about 40.
"""
import os
import random
import re
import sys
import time

import numpy as np
from bench import ROOT
from flatten import flatten
from lockstep import Lockstep, load_json
from test_t_lockstep import programs, sweep

CYCLES = 600


def cases(seed, count, fuzzes):
    """Name, image, events, end."""
    yield "whole memories", *sweep()
    for k in range(count):
        c = programs.random_program(random.Random(f"many {seed} {k}"), f"program {seed}/{k}", CYCLES)
        yield c["name"], c, c["events"], CYCLES
    for k in range(fuzzes):
        c = programs.fuzz(random.Random(f"many fuzz {seed} {k}"), f"fuzz {seed}/{k}")
        # T takes over the state in which G settles, then both run one more cycle.
        yield c["name"], c, [[2 * cycle, change] for cycle, change in c["events"]], 2 * c["cycles"]


def short(names):
    """pc[2] pc[3] pc[4] becomes pc[2-4]; only the first index of a name counts."""
    groups = {}
    for name in names:
        start, index, end = re.fullmatch(r"([^\[]*)(?:\[(\d+)\])?(.*)", name).groups()
        groups.setdefault((start, end), []).append(index)
    text = []
    for (start, end), found in groups.items():
        ranges = []
        for i in sorted(int(i) for i in found if i is not None):
            if ranges and ranges[-1][1] == i - 1:
                ranges[-1][1] = i
            else:
                ranges.append([i, i])
        inside = ",".join(f"{a}-{b}" if b > a else f"{a}" for a, b in ranges)
        text.append(start + (f"[{inside}]" if inside else "") + end)
    return " ".join(text)


def main(seed, count, fuzzes):
    netlist = load_json(os.path.join(ROOT, "build", "netlist.json"))
    seen, cycles, slowest = 0, 0, {"high": (0,), "low": (0,)}
    begin = time.time()
    for name, image, events, end in cases(seed, count, fuzzes):
        both = Lockstep(*flatten(netlist, image["rom"], image["tables"]), image, netlist)
        both.run(events, 1, end)
        s = both.stats
        cycles += s.cycles
        seen |= both.seen()
        for phase in slowest:
            slowest[phase] = max(slowest[phase], (getattr(s, phase), both.t.names[getattr(s, phase + "_net")], name, getattr(s, phase + "_cycle")))
        print(f"{name}: {s.cycles} cycles agree, settled after at most {s.high} and {s.low} ps", flush=True)
    print(f"{cycles} cycles in {time.time() - begin:.0f} s. Longest settling times (ps, net, case, cycle): {slowest}")
    print(both.coverage(seen))
    print("Never both:", short(both.compared[n] for n in np.flatnonzero(seen != 3)))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
