"""Runs engine T next to engine G and compares every net in every cycle.

    python tsim/lockstep.py PROGRAM.json [--run RUN.json] [--from CYCLE] [--cycles N]
                            [--part I/N] [--every N] [--netlist FILE.tnet] [--path]

PROGRAM is a program image (docs/ARCHITECTURE.md, section 7.1), RUN a recorded run
with its keys (7.6). --netlist takes a transistor netlist from a file, for example
the one extracted from the layout, whose program memory must hold the same program.
Without it the schematic is flattened for this program.

G first runs alone up to the cycle before CYCLE. T then takes over its state, so any
piece of a long run can be checked by itself. --part 3/8 checks the third of eight
equal pieces. --every 40 checks only one tick (1/64 second) out of 40, picked at random
but always the same ones, and the last cycles. --path shows how the signal travelled in the
slowest cycle.

A run that goes on to the last cycle of RUN must also end in the state recorded there,
which comes from the emulator.

What is compared, and how, is written in lockstep.c. Without RUN no key is
pressed and the length is 20000 cycles. The program ends with an error at the first
cycle in which anything differs, and names the nets.
"""
import argparse
import ctypes
import itertools
import json
import os
import random
import re
import subprocess
import sys
import time
import zlib

import numpy as np

import flatten
from cells import CELLS, evaluate
from engine import NEVER, Engine, library, u32, u32p
from macros import RAM_COLS, RAM_ROWS, ROM_BITS, ROM_ROWS

SOURCES = [os.path.join(flatten.HERE, f) for f in ("lockstep.c", "tsim.c")] + [os.path.join(flatten.BUILD, "gates.c")]
LIBRARY = os.path.join(flatten.BUILD, "lockstep.so")

CLOCK_HZ = 1_048_576
HALF = round(1e12 / CLOCK_HZ / 2)          # half a clock period in ps
RESET_CYCLES = 2
TICK = 16384                               # cycles from one tick of the timer to the next
PADS = ["clk", "reset"] + [f"key[{i}]" for i in range(6)]
RAM_WORDS, WORD = RAM_ROWS * RAM_COLS // 32, 32
SCREEN_WORDS = 128 * 144 * 2 // WORD       # the screen is at the start of the RAM, two bits per pixel
REGS, LINE_WORDS = 16, 8                   # LINE_WORDS: for the row lines of a block, for bl and for blb
SHOWN = 20                                 # differences printed
ALL_AFTER = 4096                           # cycles from one comparison of all nets to the next, see lockstep.c
PROGRAM, TABLES, RAM = range(3)
STATE = ["pc", "time", "tone_p", "tone_c", "spk", "k1", "k2", "halted", "fault"]      # g_state()
SAME, INVERTED = 0b10, 0b01                # values of a rule with one input

RULE = np.dtype([("net", "u4"), ("in", "u4", 4), ("value", "u2"), ("valid", "u2")])
BLOCK = np.dtype([("at", "u4", 8), ("ac", "u4", 8)] + [(n, "u4") for n in ("dis", "holds", "start", "rows", "words", "lines")])


class Plan(ctypes.Structure):
    _fields_ = [(n, ctypes.c_void_p) for n in ("truth", "before", "rule", "user_at", "user", "block", "expected", "compared", "seen", "list", "changes")] \
        + [(n, u32) for n in ("nets", "rules", "blocks", "words", "list_room", "g_words", "regs_at", "ram_at")]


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
                                    ("l_clear", None), ("l_start", u32), ("l_run", u32, u32, u32, u32, u32, u32), ("g_power_up", None), ("g_set_reset", None, u32),
                                    ("g_set_keys", None, u32), ("g_run", u32, u32), ("g_step", None, u32), ("g_words", u32p), ("g_rom", u32p),
                                    ("g_tables", u32p), ("g_ram", u32p), ("g_regs", u32p), ("g_state", u32p)):
            f = getattr(self.lib, name)
            f.restype, f.argtypes = result, args
        self.t = Engine(names, arrays, PADS, self.lib)
        self.words, self.rom, self.tables, self.ram, self.regs, self.state = (
            np.ctypeslib.as_array(getattr(self.lib, "g_" + n)(), (count,))
            for n, count in (("words", self.gates["words"]), ("rom", 4096), ("tables", 512), ("ram", RAM_WORDS), ("regs", REGS), ("state", len(STATE))))
        for memory, contents in ((self.rom, image["rom"]), (self.tables, image["tables"])):
            memory[:] = 0
            memory[:len(contents)] = contents
        self.all_after = ALL_AFTER
        self.make_plan()
        self.power_up()

    # ---- which net has which value

    def places(self):
        """Net name -> number of its bit among the words of engine G. The two files are
        written one after the other, so make sure that they belong together: by the buses."""
        nets, word, bit = self.netlist["nets"], self.gates["netWord"], self.gates["netBit"]
        name_of = {b["word"]: b["name"] for b in self.gates["buses"]}
        members = {b["name"]: b["nets"] for b in self.netlist["buses"]}
        assert len(nets) == len(word), "gates.json and netlist.json do not belong together"
        for i in range(2, len(nets)):
            assert members[name_of[word[i]]][bit[i]] == i, f"gates.json and netlist.json disagree about {nets[i]}"
        return {nets[i]: WORD * word[i] + bit[i] for i in range(2, len(nets))}

    def make_plan(self):
        """See Plan in lockstep.c."""
        nets, cells, macros = self.netlist["nets"], self.netlist["cells"], self.netlist["macros"]
        g_words = self.gates["words"]
        regs_at = g_words + 1                                      # the word before it stays zero, for unused inputs
        ram_at, lines_at = regs_at + REGS, regs_at + REGS + RAM_WORDS
        words, zero = lines_at + 3 * LINE_WORDS * len(macros), WORD * g_words
        place = self.places()
        rules = {}                                                 # net -> (bits of truth[], value, valid)

        def same(net, bit, value=SAME):
            rules[net] = ([bit, zero, zero, zero], value, 0b11)
        for name, bit in place.items():
            same(name, bit)
        self.kinds = {"nets of the gate netlist": len(rules)}
        templates = {name: inner_nodes(c) for name, c in CELLS.items() if c.stages}
        for name, kind, pins, *_ in cells:
            if kind == "REGBIT":
                r, k = map(int, re.fullmatch(r"regs\.x(\d+)\[(\d+)\]", name).groups())
                same(name + ".q", WORD * (regs_at + r) + k)
                same(name + ".qb", WORD * (regs_at + r) + k, INVERTED)
            elif kind != "LOAD":
                inputs = [place[nets[p]] for p in pins[:len(CELLS[kind].inputs)]]
                for node, table in templates[kind].items():
                    rules[f"{name}.{node}"] = (inputs + [zero] * (4 - len(inputs)), *table)
        self.kinds["nets inside cells"] = len(rules) - sum(self.kinds.values())
        blocks = []
        for i, m in enumerate(macros):
            name, ram = m["name"], m["kind"] == "ram"
            pin = {p: place[nets[n]] for p, n in m["pins"].items()}
            rows, holds, start = (RAM_ROWS, RAM, 0) if ram else (ROM_ROWS, TABLES if name.startswith("tab") else PROGRAM, ROM_ROWS * int(name[3:]))
            row = WORD * (lines_at + 3 * LINE_WORDS * i)
            bl, blb = row + WORD * LINE_WORDS, row + WORD * LINE_WORDS * 2
            blocks.append(([pin[f"at[{k}]"] for k in range(8)], [pin[f"ac[{k}]"] for k in range(8)], pin["dis"], holds, start, rows,
                           RAM_COLS // WORD if ram else 1, row // WORD))
            for r in range(rows):
                same(f"{name}.r[{r}]", row + r)
                if ram:
                    same(f"{name}.rn[{r}]", row + r, INVERTED)
                    same(f"{name}.wl[{r}]", row + r)
                    for c in range(RAM_COLS):
                        same(f"{name}.q[{r}][{c}]", WORD * ram_at + r * RAM_COLS + c)
                        same(f"{name}.qb[{r}][{c}]", WORD * ram_at + r * RAM_COLS + c, INVERTED)
            for c in range(RAM_COLS if ram else ROM_BITS):
                same(f"{name}.bl[{c}]", bl + c)
                if ram:
                    same(f"{name}.blb[{c}]", blb + c)
                    same(f"{name}.x[{c}]", blb + c, INVERTED)
        self.kinds["nets inside the memory blocks"] = len(rules) - sum(self.kinds.values())

        ids, count = self.t.ids, len(self.t.names)
        missing = [n for n in rules if n not in ids]
        assert not missing, f"{len(missing)} nets are not in the transistor netlist, among them {missing[:8]}"
        rule = np.array([(ids[n], *r) for n, r in rules.items()], RULE)
        assert len(np.unique(rule["net"])) == len(rule), "two names for one transistor net"
        compared = np.zeros(count, np.uint8)
        compared[rule["net"]] = 255
        rest = np.flatnonzero(compared[2:] == 0) + 2
        exposed = rest[~self.t.in_stack()[rest]]
        assert not len(exposed), f"nobody would compare {[self.t.names[n] for n in exposed[:8]]}"
        self.compared, self.not_compared = list(rules), len(rest)

        bits = rule["in"].ravel()                                  # which rules use a bit
        user = np.argsort(bits, kind="stable")
        user = user[bits[user] != zero]
        self.arrays = a = {
            "truth": np.zeros(words, np.uint32), "before": np.zeros(words, np.uint32), "rule": rule,
            "user_at": np.searchsorted(bits[user], np.arange(WORD * words + 1)).astype(np.uint32), "user": (user // 4).astype(np.uint32),
            "block": np.array(blocks, BLOCK), "expected": np.zeros(count, np.uint8), "compared": compared, "seen": np.zeros(count, np.uint8),
            "list": np.zeros(1000, np.uint32), "changes": np.zeros(count, np.uint32)}
        self.lib.l_plan(ctypes.byref(Plan(**{k: v.ctypes.data for k, v in a.items()}, nets=count, rules=len(rule), blocks=len(blocks), words=words,
                                          list_room=len(a["list"]), g_words=g_words, regs_at=regs_at, ram_at=ram_at)))

    # ---- running

    def power_up(self):
        self.lib.g_power_up()
        self.cycle = 0

    def set_pads(self, reset=None, keys=None):
        for pad, value in (("reset", reset), ("keys", keys)):
            if value is not None:
                getattr(self.lib, "g_set_" + pad)(value)
                getattr(self.lib, "t_set_" + pad)(value)

    def force(self, state):
        """Puts a state into G: values for pc, time and so on (section 7.3) and for regs.
        T must take it over with start()."""
        for name, value in state.items():
            if name == "regs":
                self.regs[:] = value
            else:
                self.state[STATE.index(name)] = value

    def start(self):
        """T takes over the state in which G settles in this cycle."""
        wrong = self.lib.l_start()
        self.check(not wrong, f"T does not accept G's state: {self.t.info['guessed']} nets unknown, {self.t.info['moved']} want to change")
        self.cycle += 1

    def both(self, cycles, high=HALF, low=HALF):
        good = self.lib.l_run(self.cycle, cycles, high, low, self.all_after)
        self.cycle += good
        self.check(good == cycles, "engines T and G differ")

    def check(self, fine, what):
        if fine:
            return
        found, t = self.lib.l_differences(), self.t
        entries = self.arrays["list"][:found]
        nets = entries & 0x3FFFFFFF
        # Where did it begin? At a net that differs although the gates of all its transistors agree.
        a = t.arrays
        misled = np.isin(a["gate"], nets)
        began = ~np.isin(nets, np.concatenate([a["source"][misled], a["drain"][misled]]))
        lines = [f"cycle {self.cycle}: {what}. pc {self.word('pc'):05x}, instruction {self.word('ir'):08x}"]
        lines += [f"  {t.names[nets[k]]}: T has {'01X'[t.lib.t_value(int(nets[k]))]}, G has {'01?'[entries[k] >> 30]}"
                  + (", with equal inputs" if began[k] else "") for k in np.argsort(~began, kind="stable")[:SHOWN]]
        lines += [f"  and {found - SHOWN} more"] if found > SHOWN else []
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

    def run(self, events, first, end, high=HALF, low=HALF):
        """From power-up to cycle `end`; compared are the cycles from `first` on (at least 1).
        events: [[cycle, change], ...] in order, as in the cases of tests/hw/programs.py. A
        change contains reset, keys or a state for force()."""
        self.run_pieces(events, [(first, end)], high, low)

    def run_pieces(self, events, pieces, high=HALF, low=HALF):
        """The same for several pieces of a run, [(first, end), ...] in order. Between them G runs alone."""
        self.power_up()
        self.set_pads(0, 0)
        self.lib.l_clear()
        self.events = list(events)
        for first, end in pieces:
            self.begin = max(first, 1) - 1
            self.go_on(end, high, low)

    def go_on(self, end, high=HALF, low=HALF):
        while self.cycle < end:
            take_over = self.cycle == self.begin
            while self.events and self.events[0][0] == self.cycle:
                change = dict(self.events.pop(0)[1])
                if "state" in change:
                    self.force(change.pop("state"))
                    take_over |= self.cycle > self.begin
                self.set_pads(**change)
            until = min([end] + [e[0] for e in self.events[:1]])
            if self.cycle < self.begin:
                self.alone(min(until, self.begin) - self.cycle)
            elif take_over:
                self.start()
            else:
                self.both(until - self.cycle, high, low)

    @property
    def stats(self):
        """What was counted since the last run() began, see Stats in lockstep.c. A copy: the next run() clears it."""
        return Stats.from_buffer_copy(self.lib.l_stats().contents)

    def final(self):
        """The state after the last cycle, as in a recorded run (section 7.6)."""
        state = dict(zip(STATE, self.state.tolist()))
        return {**{n: state[n] for n in ("pc", "time", "halted", "fault")}, "regs": self.regs.tolist(),
                "ram_crc32": zlib.crc32(self.ram), "screen_crc32": zlib.crc32(self.ram[:SCREEN_WORDS])}

    def seen(self):
        """For each compared net, in the order of self.compared: 1 if it has been 0, plus 2 if it has been 1."""
        return self.arrays["seen"][self.arrays["rule"]["net"]]

    def coverage(self, seen=None):
        """How many nets of each kind have been 0 as well as 1, as text."""
        both = (self.seen() if seen is None else seen) == 3
        text, at = [], 0
        for kind, count in self.kinds.items():
            text.append(f"{both[at:at + count].sum()} of {count} {kind}")
            at += count
        return "0 and 1 seen on " + ", ".join(text)

    def slowest(self, stats, events, first, phase, high=HALF, low=HALF):
        """Repeats run() up to its slowest cycle. `stats` are those of that run, `phase` is
        "high" or "low". Returns the cycle and the events that led to the last one in it:
        rows of (time in ps after the clock edge, net, value)."""
        cycle = getattr(stats, phase + "_cycle")
        self.run(events, first, cycle, high, low)
        self.t.log()
        self.go_on(cycle + 1, high, low)
        log = self.t.events()
        self.t.log(0)
        net = getattr(stats, phase + "_net")
        start, stop = (0, high) if phase == "high" else (high, high + low)
        row = max(np.flatnonzero((log[:, 0] < stop) & (log[:, 0] >= start) & (log[:, 1] == net)))
        path = []
        while row != NEVER:
            path.append((int(log[row, 0]) - start, self.t.names[log[row, 1]], int(log[row, 2])))
            row = log[row, 3]
        return cycle, path[::-1]


def image_crc(image):
    """One number for a program and its tables, the same as in game/record.mjs."""
    rom, tables = (np.array(image[n], "<u4").tobytes() for n in ("rom", "tables"))
    return zlib.crc32(tables, zlib.crc32(rom))


def sample(first, end, every):
    """Pieces of a long run for run_pieces(): one whole tick out of `every`, and the last cycles."""
    r, ticks = random.Random(every), range(first // TICK, end // TICK)
    picked = [r.choice(ticks[k:k + every]) for k in range(0, len(ticks), every)]
    return [(max(first, t * TICK), (t + 1) * TICK) for t in picked] + [(max(first, end - TICK), end)]


def recorded(run):
    """The events of a recorded run (section 7.6)."""
    events = [[0, {"reset": 1}], [RESET_CYCLES, {"reset": 0}]] + [[c, {"keys": bits}] for c, bits in run["keys"]]
    return sorted(events, key=lambda e: e[0])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("--run")
    p.add_argument("--from", type=int, default=1, dest="first", metavar="CYCLE")
    p.add_argument("--cycles", type=int)
    p.add_argument("--part", default="1/1")
    p.add_argument("--every", type=int, metavar="N")
    p.add_argument("--netlist")
    p.add_argument("--path", action="store_true")
    a = p.parse_args()
    image, run = load_json(a.program), load_json(a.run) if a.run else {"keys": [], "cycles": a.first + (a.cycles or 20000)}
    assert run.get("image_crc32", image_crc(image)) == image_crc(image), f"{a.run} was recorded with another program than {a.program}"
    netlist = load_json(os.path.join(flatten.BUILD, "netlist.json"))
    names, arrays = flatten.read(a.netlist) if a.netlist else flatten.flatten(netlist, image["rom"], image["tables"])
    both = Lockstep(names, arrays, image, netlist)
    print(f"{len(names)} nets, {len(arrays['type'])} transistors. Compared: " + ", ".join(f"{v} {k}" for k, v in both.kinds.items())
          + f". Not compared: {both.not_compared} inside transistor stacks")
    events = recorded(run)
    part, parts = map(int, a.part.split("/"))
    end = min(run["cycles"], a.first + a.cycles) if a.cycles else run["cycles"]
    cuts = [a.first + (end - a.first) * k // parts for k in range(parts + 1)]
    first, end = cuts[part - 1], cuts[part]
    pieces = sample(first, end, a.every) if a.every else [(first, end)]
    begin = time.time()
    both.run_pieces(events, pieces)
    s, seconds = both.stats, time.time() - begin
    print(f"cycles {max(first, 1)} to {end - 1}{f', {len(pieces)} pieces' if a.every else ''}: no difference in {s.cycles} cycles. "
          f"{seconds:.1f} s, {s.cycles / seconds:.0f} cycles per second, "
          f"{s.events / s.cycles:.0f} events per cycle\n{both.coverage()}")
    if end == run["cycles"] and "final" in run:
        found = both.final()
        assert found == run["final"], f"the recording ends with {run['final']}, but G with {found}"
        print("The state after the last cycle is the recorded one")
    for phase in ("high", "low"):
        start = max(f for f, _ in pieces if f <= getattr(s, phase + "_cycle"))
        cycle, path = both.slowest(s, events, start, phase)
        print(f"clock {phase}: settles in {getattr(s, 'sum_' + phase) / s.cycles / 1000:.2f} ns on average, at most {path[-1][0] / 1000:.2f} ns "
              f"(cycle {cycle}, {path[-1][1]}, after {len(path)} events in a row)")
        if a.path:
            print("\n".join(f"  {time_ps:7d} ps  {net} = {value}" for time_ps, net, value in path))


if __name__ == "__main__":
    main()
