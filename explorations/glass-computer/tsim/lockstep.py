"""Runs engine T next to engine G and compares every net in every cycle.

    python tsim/lockstep.py PROGRAM.json [--run RUN.json] [--from CYCLE] [--cycles N]
                            [--part I/N] [--netlist FILE.tnet] [--path]

PROGRAM is a program image (docs/ARCHITECTURE.md, section 7.1), RUN a recorded run
with its keys (7.6). --netlist takes a transistor netlist from a file, for example
the one extracted from the layout, whose program memory must hold the same program.
Without it the schematic is flattened for this program.

G first runs alone up to the cycle before CYCLE. T then takes over its state, so any
piece of a long run can be checked by itself. --part 3/8 checks the third of eight
equal pieces. --path shows how the signal travelled in the slowest cycle.

What is compared, and how, is written in lockstep.c. The program ends with an error
at the first cycle in which anything differs, and names the nets.
"""
import argparse
import ctypes
import itertools
import json
import os
import re
import subprocess
import sys
import time

import numpy as np

import flatten
from cells import CELLS, evaluate
from engine import Engine, library, u8p, u32, u32p
from macros import RAM_COLS, RAM_ROWS, ROM_BITS, ROM_ROWS

SOURCES = [os.path.join(flatten.HERE, f) for f in ("lockstep.c", "tsim.c")] + [os.path.join(flatten.BUILD, "gates.c")]
LIBRARY = os.path.join(flatten.BUILD, "lockstep.so")

CLOCK_HZ = 1_048_576
HALF = round(1e12 / CLOCK_HZ / 2)          # half a clock period in ps
RESET_CYCLES = 2
RAM_WORDS, WORD = RAM_ROWS * RAM_COLS // 32, 32
LINE_WORDS = 8                             # words of truth[] for the row lines of a block, for bl and for blb
TRUTH_WORDS = 1024
PROGRAM, TABLES, RAM = range(3)

PLACE = np.dtype([("word", "u2"), ("bit", "u1"), ("flip", "u1")])
CHECK = np.dtype([("net", "u4"), ("is", PLACE)])
INNER = np.dtype([("net", "u4"), ("in", PLACE, 4), ("value", "u4"), ("valid", "u4")])
BLOCK = np.dtype([("at", PLACE, 8), ("ac", PLACE, 8), ("dis", PLACE), ("holds", "u4"), ("start", "u4"), ("rows", "u4"), ("words", "u4"), ("truth", "u4")])


class Plan(ctypes.Structure):
    _fields_ = [(n, ctypes.c_void_p) for n in ("check", "inner", "block", "cell", "cell_of", "state", "list")] \
        + [(n, u32) for n in ("nets", "checks", "inners", "blocks", "list_room", "g_words", "regs_at")]


class Stats(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ("events", "sum_high", "sum_low")] \
        + [(n, u32) for n in ("cycles", "high", "high_net", "high_cycle", "low", "low_net", "low_cycle")]


class Difference(Exception):
    pass


def load_json(path):
    with open(path) as f:
        return json.load(f)


def build():
    if not os.path.exists(LIBRARY) or os.path.getmtime(LIBRARY) < max(map(os.path.getmtime, SOURCES)):
        subprocess.run(["cc", "-std=c11", "-O3", "-Wall", "-Wextra", "-fPIC", "-shared", "-fvisibility=hidden", "-o", LIBRARY, *SOURCES], check=True)


def inner_nodes(cell):
    """Nodes between the stages of a cell: name -> (values, valid), one bit for every
    combination of the inputs. valid is 0 where the inputs alone do not decide the
    value (a flip-flop while the clock is high)."""
    inner = [(o, e) for o, e in cell.stages if o not in cell.outputs]
    table = {o: [0, 0] for o, _ in inner}
    for k in range(1 << len(cell.inputs)):
        pins = {p: k >> i & 1 for i, p in enumerate(cell.inputs)}
        possible = []
        for values in itertools.product((0, 1), repeat=len(inner)):
            v = dict(zip(table, values))
            if all(v[o] == 1 - evaluate(e, {**pins, **v}) for o, e in inner):
                possible.append(v)
        for o in table:
            if len({v[o] for v in possible}) == 1:
                table[o][0] |= possible[0][o] << k
                table[o][1] |= 1 << k
    return table


class Lockstep:
    def __init__(self, names, arrays, image, netlist=None, gates=None):
        """names, arrays: transistor netlist. image: its program. netlist, gates: the
        contents of build/netlist.json and build/gates.json."""
        build()
        self.netlist = netlist or load_json(os.path.join(flatten.BUILD, "netlist.json"))
        self.gates = gates or load_json(os.path.join(flatten.BUILD, "gates.json"))
        self.lib = library(LIBRARY)
        for name, result, *args in (("l_plan", None, ctypes.POINTER(Plan)), ("l_stats", ctypes.POINTER(Stats)), ("l_differences", u32),
                                    ("l_start", u32), ("l_run", u32, u32, u32, u32), ("g_power_up", None), ("g_set_reset", None, u32),
                                    ("g_set_keys", None, u32), ("g_run", u32, u32), ("g_step", None, u32), ("g_words", u32p), ("g_rom", u32p),
                                    ("g_tables", u32p), ("g_ram", u32p), ("g_regs", u32p), ("g_state", u32p)):
            f = getattr(self.lib, name)
            f.restype, f.argtypes = result, args
        self.t = Engine(names, arrays, ["clk", "reset"] + [f"key[{i}]" for i in range(6)], self.lib)
        self.words, self.rom, self.tables, self.ram, self.regs = (
            np.ctypeslib.as_array(getattr(self.lib, "g_" + n)(), (count,))
            for n, count in (("words", self.gates["words"]), ("rom", 4096), ("tables", 512), ("ram", RAM_WORDS), ("regs", 16)))
        for memory, contents in ((self.rom, image["rom"]), (self.tables, image["tables"])):
            memory[:] = 0
            memory[:len(contents)] = contents
        self.make_plan()
        self.power_up()

    # ---- which net has which value

    def places(self):
        """Net name -> (word, bit) of engine G. The two files are written one after the
        other, so make sure that they belong together: by the buses."""
        nets, word, bit = self.netlist["nets"], self.gates["netWord"], self.gates["netBit"]
        name_of = {b["word"]: b["name"] for b in self.gates["buses"]}
        members = {b["name"]: b["nets"] for b in self.netlist["buses"]}
        assert len(nets) == len(word), "gates.json and netlist.json do not belong together"
        for i in range(2, len(nets)):
            assert members[name_of[word[i]]][bit[i]] == i, f"gates.json and netlist.json disagree about {nets[i]}"
        return {nets[i]: (word[i], bit[i]) for i in range(2, len(nets))}

    def make_plan(self):
        ids, places = self.t.ids, self.places()
        g_words = self.gates["words"]
        zero, regs_at, blocks_at = g_words, g_words + 1, g_words + 17      # after G's words: a word that stays 0, registers, memory blocks
        nets, cells, macros = self.netlist["nets"], self.netlist["cells"], self.netlist["macros"]
        assert blocks_at + 3 * LINE_WORDS * len(macros) <= TRUTH_WORDS, "TRUTH in lockstep.c is too small"
        checks = {name: (*place, 0) for name, place in places.items()}     # net -> word, bit, flip
        self.kinds = {"nets of the gate netlist": len(checks)}
        inner, templates = {}, {name: inner_nodes(c) for name, c in CELLS.items() if c.stages}
        for name, kind, pins, *_ in cells:
            if kind == "REGBIT":
                r, k = map(int, re.fullmatch(r"regs\.x(\d+)\[(\d+)\]", name).groups())
                checks[name + ".q"], checks[name + ".qb"] = (regs_at + r, k, 0), (regs_at + r, k, 1)
            elif kind != "LOAD":
                where = [(*places[nets[p]], 0) for p in pins[:len(CELLS[kind].inputs)]]
                for node, (values, valid) in templates[kind].items():
                    inner[f"{name}.{node}"] = (where + [(zero, 0, 0)] * (4 - len(where)), values, valid)
        blocks = []
        for i, m in enumerate(macros):
            name, truth = m["name"], blocks_at + 3 * LINE_WORDS * i
            ram = m["kind"] == "ram"
            rows, words = (RAM_ROWS, RAM_COLS // WORD) if ram else (ROM_ROWS, 1)
            pin = {p: (*places[nets[n]], 0) for p, n in m["pins"].items()}
            blocks.append(([pin[f"at[{k}]"] for k in range(8)], [pin[f"ac[{k}]"] for k in range(8)], pin["dis"],
                           RAM if ram else TABLES if name.startswith("tab") else PROGRAM,
                           0 if ram else ROM_ROWS * int(name[3:]), rows, words, truth))
            for node, first, count, flip in (("r", 0, rows, 0), ("rn", 0, rows, 1), ("wl", 0, rows, 0), ("bl", 1, RAM_COLS, 0),
                                             ("blb", 2, RAM_COLS, 0), ("x", 2, RAM_COLS, 1)) if ram else (("r", 0, rows, 0), ("bl", 1, ROM_BITS, 0)):
                for k in range(count):
                    checks[f"{name}.{node}[{k}]"] = (truth + LINE_WORDS * first + k // WORD, k % WORD, flip)
        cell_names = [f"ram.{q}[{b // RAM_COLS}][{b % RAM_COLS}]" for b in range(RAM_WORDS * WORD) for q in ("q", "qb")]
        self.kinds.update({"nets inside cells": len(inner), "register cells and memory lines": len(checks) - len(places), "RAM cell nets": len(cell_names)})

        missing = [n for n in itertools.chain(checks, inner, cell_names) if n not in ids]
        assert not missing, f"{len(missing)} nets are not in the transistor netlist, among them {missing[:8]}"
        a = self.arrays = {
            "check": np.array([(ids[n], p) for n, p in checks.items()], CHECK),
            "inner": np.array([(ids[n], *row) for n, row in inner.items()], INNER),
            "block": np.array(blocks, BLOCK),
            "cell": np.array([ids[n] for n in cell_names], np.uint32),
            "cell_of": np.zeros(len(self.t.names), np.uint32),
            "state": np.zeros(len(self.t.names), np.uint8),
            "list": np.zeros(1000, np.uint32)}
        a["cell_of"][a["cell"]] = np.arange(len(a["cell"]))
        compared = np.concatenate([a["check"]["net"], a["inner"]["net"], a["cell"]])
        assert len(set(compared.tolist())) == len(compared), "two names for one transistor net"
        rest = np.setdiff1d(np.arange(2, len(self.t.names)), compared)
        exposed = rest[~self.t.in_stack()[rest]]
        assert not len(exposed), f"nobody would compare {[self.t.names[n] for n in exposed[:8]]}"
        self.kinds["not compared, inside stacks"] = len(rest)
        self.lib.l_plan(ctypes.byref(Plan(**{k: v.ctypes.data for k, v in a.items()}, nets=len(self.t.names), checks=len(checks),
                                          inners=len(inner), blocks=len(blocks), list_room=len(a["list"]), g_words=g_words, regs_at=regs_at)))

    # ---- running

    def power_up(self):
        self.lib.g_power_up()
        self.cycle = 0

    def set_pads(self, reset=None, keys=None):
        for pad, value in (("reset", reset), ("keys", keys)):
            if value is not None:
                getattr(self.lib, "g_set_" + pad)(value)
                getattr(self.lib, "t_set_" + pad)(value)

    def start(self):
        """T takes over the state in which G settles in this cycle."""
        wrong = self.lib.l_start()
        self.check(not wrong, f"T does not accept G's state: {self.t.info['guessed']} nets unknown, {self.t.info['moved']} want to change")
        self.cycle += 1

    def both(self, cycles, high=HALF, low=HALF):
        good = self.lib.l_run(cycles, high, low)
        self.cycle += good
        self.check(good == cycles, "engines T and G differ")

    def check(self, fine, what):
        if fine:
            return
        found, t = self.lib.l_differences(), self.t
        pc = self.word("pc")
        lines = [f"cycle {self.cycle}: {what}. pc {pc:05x}, instruction {self.word('ir'):08x}"]
        lines += [f"  {t.names[x & 0x3FFFFFFF]}: T has {'01X'[t.lib.t_value(x & 0x3FFFFFFF)]}, G has {'01?'[x >> 30]}"
                  for x in self.arrays["list"][:min(found, 20)].tolist()]
        lines += [f"  and {found - 20} more"] if found > 20 else []
        problems = t.problems()
        if problems:
            i = t.info
            lines.append(f"  T reports {problems}, first at {t.names[i['first_net']]}, {i['first_time']} ps after the edge")
        if t.info["late_high"] or t.info["late_low"]:
            lines.append(f"  not settled in time: {t.info['late_high']} nets with the clock high, {t.info['late_low']} with the clock low")
        raise Difference("\n".join(lines))

    def word(self, bus):
        """Settled value of a bus in engine G."""
        return int(self.words[next(b["word"] for b in self.gates["buses"] if b["name"] == bus)])

    def alone(self, cycles):
        done = self.lib.g_run(cycles)
        self.lib.g_step(cycles - done)     # g_run stops when the machine halts
        self.cycle += cycles

    def run(self, pads, first, end, high=HALF, low=HALF):
        """From power-up to cycle `end`; compared are the cycles from `first` on (at least 1).
        pads: [[cycle, {"reset": 0 or 1, "keys": bits}], ...] in order."""
        self.power_up()
        self.set_pads(0, 0)
        pads, begin = list(pads), max(first, 1) - 1
        while self.cycle < end:
            while pads and pads[0][0] == self.cycle:
                self.set_pads(**pads.pop(0)[1])
            until = min(end, pads[0][0] if pads else end)
            if self.cycle < begin:
                self.alone(min(until, begin) - self.cycle)
            elif self.cycle == begin:
                self.start()
            else:
                self.both(until - self.cycle, high, low)

    @property
    def stats(self):
        return self.lib.l_stats().contents

    def slowest(self, pads, first, phase, high=HALF, low=HALF):
        """The events that led to the last one in the slowest cycle of the last run:
        rows of (time in ps, net, value). phase: "high" or "low"."""
        cycle = max(first, 1) + getattr(self.stats, phase + "_cycle")
        self.run(pads, first, cycle, high, low)
        for c, change in pads:
            if c == cycle:
                self.set_pads(**change)
        self.t.log()
        self.both(1, high, low)
        events = self.t.events()
        self.t.log(0)
        net = getattr(self.stats, phase + "_net")
        start, stop = (0, high) if phase == "high" else (high, high + low)
        row = max(np.flatnonzero((events[:, 0] < stop) & (events[:, 0] >= start) & (events[:, 1] == net)))
        path = []
        while row != 0xFFFFFFFF:
            path.append((int(events[row, 0]) - start, self.t.names[events[row, 1]], int(events[row, 2])))
            row = events[row, 3]
        return cycle, path[::-1]


def recorded(run):
    """The pads of a recorded run (section 7.6)."""
    pads = [[0, {"reset": 1}], [RESET_CYCLES, {"reset": 0}]] + [[c, {"keys": bits}] for c, bits in run["keys"]]
    return sorted(pads, key=lambda p: p[0])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("--run")
    p.add_argument("--from", type=int, default=1, dest="first", metavar="CYCLE")
    p.add_argument("--cycles", type=int)
    p.add_argument("--part", default="1/1")
    p.add_argument("--netlist")
    p.add_argument("--path", action="store_true")
    a = p.parse_args()
    image, run = load_json(a.program), load_json(a.run) if a.run else {"keys": [], "cycles": 20000}
    netlist = load_json(os.path.join(flatten.BUILD, "netlist.json"))
    names, arrays = flatten.read(a.netlist) if a.netlist else flatten.flatten(netlist, image["rom"], image["tables"])
    both = Lockstep(names, arrays, image, netlist)
    print(f"{len(names)} nets, {len(arrays['type'])} transistors. " + ", ".join(f"{k}: {v}" for k, v in both.kinds.items()))
    pads = recorded(run)
    part, parts = map(int, a.part.split("/"))
    end = min(run["cycles"], a.first + a.cycles) if a.cycles else run["cycles"]
    cuts = [a.first + (end - a.first) * k // parts for k in range(parts + 1)]
    first, end = cuts[part - 1], cuts[part]
    begin = time.time()
    both.run(pads, first, end)
    s, seconds = both.stats, time.time() - begin
    print(f"cycles {max(first, 1)} to {end - 1}: no difference in {s.cycles} cycles. {seconds:.1f} s, {s.cycles / seconds:.0f} cycles per second, "
          f"{s.events / s.cycles:.0f} events per cycle")
    for phase in ("high", "low"):
        cycle, path = both.slowest(pads, first, phase)
        print(f"clock {phase}: settles in {getattr(s, 'sum_' + phase) / s.cycles / 1000:.2f} ns on average, at most {path[-1][0] / 1000:.2f} ns "
              f"(cycle {cycle}, {path[-1][1]}, after {len(path)} events in a row)")
        if a.path:
            print("\n".join(f"  {time_ps:7d} ps  {net} = {value}" for time_ps, net, value in path))


if __name__ == "__main__":
    main()
