"""Compares engine G with the plain evaluator of hw/scalar.py: every net in every
cycle, and the whole state after every cycle.

    python tests/hw/check_scalar.py [SEED PROGRAMS FUZZES CYCLES]

CYCLES is the length of a random program. Prints the counts, and coverage: the
nets that had the same settled value in all cycles, and those among them that did
not even change while the clock was high.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
from native import STATE, Gates  # noqa: E402
from netlist import load  # noqa: E402
from programs import cases  # noqa: E402
from scalar import Scalar  # noqa: E402


class Mismatch(Exception):
    pass


def nothing_seen(s):
    """Empty lists for run_case: settled and any_time, each for the values 0 and 1."""
    return [[np.zeros(len(s.nets), bool) for _ in range(2)] for _ in range(2)]


def run_case(case, g, s, settled, any_time):
    """Runs one case on both. settled[v] collects which nets had the value v at the
    end of a cycle, any_time[v] also those that had it while the clock was high."""
    g.power_up()
    g.load(case["rom"], case["tables"])
    s.rom[:], s.tables[:], s.ram[:] = g.rom, g.tables, g.ram
    state = dict(zip(STATE, g.state.tolist()), regs=g.regs.tolist())
    reset, keys, events = 0, 0, list(case["events"])

    def force(state):
        for name, value in state.items():
            if name == "regs":
                for r in range(1, 16):
                    s.set_word(f"regs.x{r}", value[r])
            else:
                s.set_word(name, value)
        g.force(state)
    force(state)
    s.v[s.ports["clk"]] = 0
    checked = np.flatnonzero(g.net_word >= 0)
    for cycle in range(case["cycles"]):
        while events and events[0][0] == cycle:
            change = events.pop(0)[1]
            reset, keys = change.get("reset", reset), change.get("keys", keys)
            force(change.get("state", {}))
        g.set_reset(reset)
        g.set_keys(keys)
        s.pads(reset, keys)

        g.step(1)
        s.low()
        mine, plain = g.nets()[checked], s.v[checked]
        if not np.array_equal(mine, plain):
            bad = checked[mine != plain]
            raise Mismatch(f"{case['name']} cycle {cycle}: {len(bad)} nets differ, among them "
                           + ", ".join(f"{s.nets[n]} (engine G {g.nets()[n]}, plain {s.v[n]})" for n in bad[:12]))
        for value in (0, 1):
            settled[value] |= s.v == value
        s.high(reset, keys)
        for value in (0, 1):
            any_time[value] |= (s.v == value) | settled[value]
        after = {**s.state(), "regs.x0": 0}
        expected = {**dict(zip(STATE, g.state.tolist())), **{f"regs.x{r}": value for r, value in enumerate(g.regs.tolist())}}
        if after != expected:
            raise Mismatch(f"{case['name']} cycle {cycle}: state differs: "
                           + ", ".join(f"{k} (engine G {expected.get(k)}, plain {after.get(k)})" for k in {**after, **expected} if after.get(k) != expected.get(k)))
        if not np.array_equal(s.ram, g.ram):
            raise Mismatch(f"{case['name']} cycle {cycle}: RAM words {np.flatnonzero(s.ram != g.ram)[:8]} differ")
    return case["cycles"]


def main(seed=1, programs=30, fuzzes=2, cycles=400):
    g, s = Gates(), Scalar(load())
    settled, any_time = nothing_seen(s)
    start, total, number = time.time(), 0, 0
    for case in cases(seed, programs, fuzzes, cycles):
        total += run_case(case, g, s, settled, any_time)
        number += 1

    def constant(seen):
        """All nets but the two supplies that never had one of the two values."""
        return [s.nets[n] for n in range(2, len(s.nets)) if not (seen[0][n] and seen[1][n])]
    print(f"{number} cases, {total} cycles, {len(s.nets) - 2} nets compared in each, no difference, {time.time() - start:.0f} s")
    print(f"{len(constant(settled))} nets always had the same settled value: {' '.join(constant(settled))}")
    print(f"{len(constant(any_time))} of them did not change while the clock was high either: {' '.join(constant(any_time))}")
    return total, constant(settled), constant(any_time)


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
