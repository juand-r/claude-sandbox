"""Checks the broken-chip variant of engine G (hw/gates_forced.py).

    python tests/hw/check_forced.py [SEED FAULTS CYCLES]

1. With nothing held it does the same as the normal engine: every net, the whole state
   and the RAM after every cycle, on random programs.
2. With one gate output held at a value it does the same as the plain evaluator of
   hw/scalar.py on a changed netlist, in which everything that reads this output is
   connected to a net of its own with that fixed value. FAULTS outputs and values are
   chosen at random. For flip-flops and latches the readers of the opposite output get
   the opposite value.

3. The short cut through the time asleep changes nothing: a compiled program with one
   broken gate ends in the same state with and without it.

A broken chip can do things that depend on currents: two open rows in a memory, a bit
pulled both ways. The plain evaluator refuses to go on there. The run then ends, and
engine G must have noted a clash, or the evaluator's complaint must be about a memory
that engine G can read with several rows open (the program and table memory).
"""
import copy
import ctypes
import json
import os
import random
import sys
import time
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
from cells import CELLS  # noqa: E402
from check_scalar import Mismatch, nothing_seen, run_case  # noqa: E402
from native import BUILD, STATE, Gates  # noqa: E402
from netlist import load  # noqa: E402
from programs import cases  # noqa: E402
from scalar import Scalar  # noqa: E402

READ_PINS = ("at", "ac", "dis", "en", "ws", "we", "d", "dn")       # inputs of the memory blocks
SLEEPERS = ("ball", "pen")                                          # compiled examples that sleep between their steps
QUICK_START = 40                                                    # cycles of a random program before the fault


class Forced(Gates):
    def __init__(self):
        super().__init__(name="gates_forced")
        with open(os.path.join(BUILD, "gates_forced.json")) as f:
            table = json.load(f)
        self.table = table["force"]
        self.held, self.level = self._array("g_held", table["forceWords"]), self._array("g_level", table["forceWords"])
        self.clash, self.no_clash, self.may_skip = self.lib.g_clash, self.lib.g_no_clash, self.lib.g_may_skip
        self.lib.g_may_skip.argtypes = [ctypes.c_uint32]

    def free(self):
        self.held[:] = 0
        self.level[:] = 0
        self.no_clash()

    def hold(self, net, value):
        word, bit, inverted = self.table[net]
        self.held[word] |= 1 << bit
        self.level[word] = (int(self.level[word]) & ~(1 << bit)) | (value ^ inverted) << bit


def cut(d, net, value):
    """The netlist with all readers of a net moved to a net of its own. Returns it with
    {new net: value} and the set of nets whose value then means something else."""
    d = copy.deepcopy(d)
    fixed, other = {net: value}, set()
    for _, type_, nets, _, _ in d["cells"]:
        pins = dict(zip(CELLS[type_].pins, nets))
        if type_ in ("DFF", "LAT") and net in (pins["Q"], pins["QN"]):
            partner = pins["QN"] if net == pins["Q"] else pins["Q"]
            fixed[partner] = 1 - value
    new = {}
    for n, v in fixed.items():
        new[n] = len(d["nets"])
        d["nets"].append(f"cut.{len(new)}")
        other.add(n)
    for cell in d["cells"]:
        type_ = CELLS[cell[1]]
        cell[2] = [new.get(n, n) if p in type_.inputs else n for p, n in zip(type_.pins, cell[2])]
    for m in d["macros"]:
        m["pins"] = {p: new.get(n, n) if p.split("[")[0] in READ_PINS else n for p, n in m["pins"].items()}
    return d, {new[n]: v for n, v in fixed.items()}, fixed


def compare_fault(d, g, case, net, value, cycles, after=QUICK_START):
    """Runs a case for some cycles on the broken engine alone, then `cycles` cycles on both.
    Returns how it ended."""
    changed, constants, fixed = cut(d, net, value)
    s = Scalar(changed)
    g.free()
    g.power_up()
    g.load(case["rom"], case["tables"])
    s.rom[:], s.tables[:] = g.rom, g.tables
    reset, keys, events = 0, 0, list(case["events"])
    checked = np.array([n for n in range(2, len(d["nets"])) if g.net_word[n] >= 0 and n not in fixed])

    def copy_state():
        for name, v in zip(STATE, g.state.tolist()):
            s.set_word(name, v)
        for r, v in enumerate(g.regs.tolist()):
            if r:
                s.set_word(f"regs.x{r}", v)
        s.ram[:] = g.ram
    for cycle in range(min(case["cycles"], after + cycles)):
        while events and events[0][0] == cycle:
            change = events.pop(0)[1]
            reset, keys = change.get("reset", reset), change.get("keys", keys)
            if "state" in change:
                g.force(change["state"])
                if cycle > after:
                    copy_state()
        g.set_reset(reset)
        g.set_keys(keys)
        if cycle < after:
            g.step(1)
            continue
        if cycle == after:
            g.hold(net, value)
            copy_state()
            s.v[s.ports["clk"]] = 0
            for n, v in constants.items():
                s.v[n] = v
        s.pads(reset, keys)
        g.step(1)
        where = f"{case['name']}, {d['nets'][net]} held at {value}, cycle {cycle}"
        try:
            s.low()
            mine, plain = g.nets(), s.v
            bad = checked[mine[checked] != plain[checked]]
            if len(bad):
                raise Mismatch(f"{where}: {len(bad)} nets differ, among them "
                               + ", ".join(f"{d['nets'][n]} (engine G {mine[n]}, plain {plain[n]})" for n in bad[:12]))
            for n, v in fixed.items():
                if g.net_word[n] >= 0 and mine[n] != v:
                    raise Mismatch(f"{where}: {d['nets'][n]} is not held")
            s.high(reset, keys)
        except RuntimeError as e:
            if g.clash():
                return "clash in both"
            if "open row" in str(e):
                return "several rows of a program or table memory"
            raise Mismatch(f"{where}: the plain evaluator says '{e}', engine G nothing") from e
        if g.clash():
            raise Mismatch(f"{where}: engine G notes a clash, the plain evaluator does not")
        mine = {**dict(zip(STATE, g.state.tolist())), **{f"regs.x{r}": v for r, v in enumerate(g.regs.tolist()) if r}}
        plain = {k: v for k, v in s.state().items() if k != "regs.x0"}
        if mine != plain or not np.array_equal(s.ram, g.ram):
            raise Mismatch(f"{where}: state differs: " + ", ".join(f"{k} (engine G {mine[k]}, plain {plain.get(k)})" for k in mine if mine[k] != plain.get(k)))
    return "same to the end"


def counting_nets(d):
    """Outputs of the timer, the tone generator and the key synchronisers. With one of
    them broken the short cut through the time asleep is not allowed."""
    return {n for _, type_, nets, unit, _ in d["cells"] if unit in ("timer", "tone", "keys")
            for p, n in zip(CELLS[type_].pins, nets) if p in CELLS[type_].outputs}


def compare_short_cut(d, g, image, net, value, keys, start=200_000, cycles=300_000):
    """A sleeping program with one broken gate, with and without the short cut. Returns how it ended."""
    ends = []
    for short in (0, 1):
        g.free()
        g.may_skip(1)
        g.power_up()
        g.load(image["rom"], image["tables"])
        g.set_reset(1), g.run(2), g.set_reset(0)
        g.run(start)
        g.hold(net, value)
        g.may_skip(short)
        ran = 0
        for k in keys:
            g.set_keys(k)
            ran += g.run(cycles // len(keys))
        ends.append((ran, g.clash(), g.state.tolist(), g.regs.tolist(), g.ram.tobytes(), g.words.tobytes()))
    if ends[0] != ends[1]:
        raise Mismatch(f"{image['name']}, {d['nets'][net]} held at {value}: the short cut changes the result")
    return "clash" if ends[0][1] else "halted" if ends[0][2][STATE.index("halted")] else "goes on"


def main(seed=1, faults=200, cycles=60):
    d, g, start = load(), Forced(), time.time()
    s = Scalar(d)
    total = 0
    for case in cases(seed, 6, 1, 300):
        g.free()
        total += run_case(case, g, s, *nothing_seen(s))
    print(f"nothing held: {total} cycles, no difference from the plain evaluator, {time.time() - start:.0f} s")
    rng = random.Random(f"faults {seed}")
    nets = [n for n, place in enumerate(g.table) if place]
    programs = [c for c in cases(seed, 20, 0, QUICK_START + cycles) if c["cycles"] >= QUICK_START + cycles and "program" in c["name"]]
    ends = Counter()
    for k in range(faults):
        ends[compare_fault(d, g, rng.choice(programs), rng.choice(nets), rng.randrange(2), cycles)] += 1
    print(f"{faults} broken gates, up to {cycles} cycles each: {dict(ends)}, {time.time() - start:.0f} s")

    counting = counting_nets(d)
    free = [n for n in nets if n not in counting]
    short = Counter()
    for name in SLEEPERS:
        with open(os.path.join(BUILD, name + ".json")) as f:
            image = json.load(f)
        for k in range(faults // len(SLEEPERS)):
            short[compare_short_cut(d, g, image, rng.choice(free), rng.randrange(2), [rng.randrange(64) for _ in range(5)])] += 1
    print(f"{short.total()} broken gates in programs that sleep, with and without the short cut the same: {dict(short)}, {time.time() - start:.0f} s")
    return ends, short


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
