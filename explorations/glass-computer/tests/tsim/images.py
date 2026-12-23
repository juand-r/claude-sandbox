"""Engine T against engine G on every program that is in build/.

    python tests/tsim/images.py [NAME ...]

These are the RISC-V tests (3000 cycles each, by then they have halted) and the example
programs written in Pane (20000 cycles, with random keys). Stops at the first difference.
Prints the longest settling times. Takes a few minutes.
"""
import glob
import os
import random
import sys
import time

from bench import ROOT
from flatten import flatten
from lockstep import Lockstep, load_json, recorded

TEST_CYCLES, PROGRAM_CYCLES, KEY_CHANGES = 3000, 20000, 20


def check(netlist, path, cycles, changes):
    image, r = load_json(path), random.Random(os.path.basename(path))
    events = recorded({"keys": [[c, r.getrandbits(6)] for c in sorted(r.sample(range(100, cycles), changes))]})
    both = Lockstep(*flatten(netlist, image["rom"], image["tables"]), image, netlist)
    both.run(events, 1, cycles)
    s = both.stats
    print(f"{os.path.basename(path)[:-5]:12s} {s.cycles} cycles agree, {s.events / s.cycles:5.0f} events per cycle, settled after "
          f"{s.sum_high / s.cycles / 1000:5.2f} and {s.sum_low / s.cycles / 1000:4.2f} ns on average, {s.high / 1000:5.2f} and {s.low / 1000:4.2f} at most", flush=True)
    return s.cycles, (s.high, both.t.names[s.high_net], path, s.high_cycle), (s.low, both.t.names[s.low_net], path, s.low_cycle)


def main(wanted):
    build = os.path.join(ROOT, "build")
    netlist = load_json(os.path.join(build, "netlist.json"))
    images = [(p, TEST_CYCLES, 0) for p in sorted(glob.glob(os.path.join(build, "riscv-tests", "*.json")))]
    images += [(p, PROGRAM_CYCLES, KEY_CHANGES) for p in sorted(glob.glob(os.path.join(build, "*.json"))) if "rom" in load_json(p)]
    images = [i for i in images if not wanted or os.path.basename(i[0])[:-5] in wanted]
    assert images, "there is no program image of this name in build/"
    begin = time.time()
    cycles, high, low = zip(*(check(netlist, *i) for i in images))
    print(f"{len(images)} programs, {sum(cycles)} cycles in {time.time() - begin:.0f} s")
    for name, slowest in (("high", max(high)), ("low", max(low))):
        ps, net, path, cycle = slowest
        print(f"longest with the clock {name}: {ps / 1000:.2f} ns, {net}, {os.path.basename(path)[:-5]}, cycle {cycle}")


if __name__ == "__main__":
    main(sys.argv[1:])
