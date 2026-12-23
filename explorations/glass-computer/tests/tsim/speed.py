"""How fast is engine T? Prints processor time, so other work on the machine disturbs little.

    python tests/tsim/speed.py PROGRAM.json [RUN.json] [CYCLE ...]

At each CYCLE (default 3000) the state of engine G is put into T, and 3000 cycles are run,
five times over; the best time counts. The first cycles of a frame show the computer at
work, the last ones show it asleep.
"""
import os
import sys
import time

from bench import ROOT
from flatten import flatten
from lockstep import HALF, Lockstep, load_json, recorded

CYCLES, ROUNDS = 3000, 5


def best(work):
    times = []
    for _ in range(ROUNDS):
        begin = time.process_time()
        work()
        times.append(time.process_time() - begin)
    return min(times)


def main(program, run=None, *starts):
    image, events = load_json(program), recorded(load_json(run) if run else {"keys": []})
    names, arrays = flatten(load_json(os.path.join(ROOT, "build", "netlist.json")), image["rom"], image["tables"])
    both = Lockstep(names, arrays, image)
    t = both.t
    print(f"{len(names)} nets, {len(arrays['type'])} transistors, {len(t.memory) / 1e6:.1f} MB")
    print(f"loading {1000 * best(lambda: t.lib.t_load(t.pointer(t.file), t.pointer(t.memory), len(t.memory))):.0f} ms")
    both = Lockstep(names, arrays, image)
    for cycle in map(int, starts or ["3000"]):
        both.run(events, cycle, cycle + 1)
        state = both.t.values()
        print(f"cycle {cycle}: setting the state {1000 * best(lambda: both.t.inject(state)):.1f} ms", end="")
        for name, log in (("", 0), (" with the event log", 1 << 20)):
            both.t.log(log)
            seconds = best(lambda: both.t.inject(state) or both.t.lib.t_run(CYCLES, HALF, HALF))
            print(f", {CYCLES / seconds:.0f} cycles per second{name}", end="")
        both.t.log(0)
        both.run(events, cycle, cycle + 1)
        before, begin = both.stats, time.process_time()
        both.go_on(cycle + 1 + CYCLES)
        seconds, s = time.process_time() - begin, both.stats
        print(f", {CYCLES / seconds:.0f} next to engine G, {(s.events - before.events) / CYCLES:.0f} events per cycle")


if __name__ == "__main__":
    main(*sys.argv[1:])
