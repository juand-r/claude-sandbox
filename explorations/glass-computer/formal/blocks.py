"""Checks, from their transistors, that cells and memory blocks do what the proof takes for granted.

    .venv/bin/python formal/blocks.py        about two minutes

prove.py treats a gate as its line of Verilog and a storage cell or memory block as its
module in storage.v. Here the transistor lists of hw/cells.py and hw/macros.py are worked
out with a switch-level solver and compared with these Verilog modules:

gates           all input values
storage cells   all states, and after every change of an input all orders in which the
                nodes inside can move. While a cell holds, its data pins may do anything
ROM bank        all 256 addresses: exactly the right row line is high. All bits of all rows as
                0 and as 1
RAM             the same for rows and words. All 49152 cells with every combination of old bit,
                new bit and write enable, in two orders of opening and closing. While the RAM is
                closed, all its other pins may do anything

The solver knows two strengths. A transistor is weak if it is one of the long p-type
pull-ups, or if it passes the value that its type passes badly (n a one, p a zero). A node
takes the value of the strongest path to a supply or a driven pin. That strong beats weak
is an assumption about sizes; only a calculation with real currents can show it.
"""
import random
import re
import sys
import time

import numpy as np
from numba import njit

from cut import BUILD, HERE, OUT
from aig import Graph, translate

sys.path.insert(0, str(HERE.parent / "hw"))
from cells import CELLS, GND, LG, VDD, Fet, W_LOAD, L_LOAD, fets  # noqa: E402
from macros import RAM_COLS, RAM_ROWS, ROM_BITS, ROM_ROWS, ram_block, rom_bank  # noqa: E402

CASES = 64                                   # one case in each bit of a machine word
ALL = np.uint64(2**CASES - 1)
BYTE, WORD, ROW_WORDS = 8, 32, RAM_COLS // 32
ADDRESSES = 256


# ---------------------------------------------------------------------- solver
@njit
def targets(is_p, weak, gate, left, right, driven, low, high):
    """The value that every node is pulled to, given the values of all gates.

    Bit c of low[n] (high[n]) says that node n can be 0 (1) in case c; both together mean
    unknown. A path is a chain of transistors that conduct. reach[certain, value, strong]
    has the nodes with such a path to this value; certain: all gates on the way are known.
    """
    reach = np.zeros((2, 2, 2, len(low)), np.uint64)
    for n in np.nonzero(driven)[0]:
        for strong in (0, 1):
            reach[0, 0, strong, n], reach[0, 1, strong, n] = low[n], high[n]
            reach[1, 0, strong, n], reach[1, 1, strong, n] = low[n] & ~high[n], high[n] & ~low[n]
    changed = True
    while changed:
        changed = False
        for t in range(len(gate)):
            a, b, g = left[t], right[t], gate[t]
            on = (low[g], low[g] & ~high[g]) if is_p[t] else (high[g], high[g] & ~low[g])
            for certain in (0, 1):
                for value in (0, 1):
                    for strong in (0, 1):
                        if strong and (weak[t] or is_p[t] != value):
                            continue
                        r = reach[certain, value, strong]
                        both = (r[a] | r[b]) & on[certain]
                        if not driven[a] and both & ~r[a]:
                            r[a] |= both
                            changed = True
                        if not driven[b] and both & ~r[b]:
                            r[b] |= both
                            changed = True
    new_low, new_high = low.copy(), high.copy()
    for n in range(len(low)):
        if driven[n]:
            continue
        maybe, sure = reach[0, :, :, n], reach[1, :, :, n]
        is_0 = sure[0, 1] & ~maybe[1, 1] | sure[0, 0] & ~maybe[1, 0]
        is_1 = sure[1, 1] & ~maybe[0, 1] | sure[1, 0] & ~maybe[0, 0]
        floats = ~(maybe[0, 0] | maybe[1, 0])          # no path at all: keeps its charge
        new_low[n] = floats & low[n] | ~floats & ~is_1
        new_high[n] = floats & high[n] | ~floats & ~is_0
    return new_low, new_high


class Switches:
    """A list of transistors with the present value of every node, in 64 cases at once."""

    def __init__(self, transistors, pins):
        names = {GND: 0, VDD: 1}
        for f in transistors:
            for node in (f.g, f.s, f.d):
                names.setdefault(node, len(names))
        self.index = names
        self.is_p = np.array([f.kind == "p" for f in transistors])
        self.weak = np.array([f.kind == "p" and f.l > LG for f in transistors])
        self.gate, self.left, self.right = (np.array([names[getattr(f, x)] for f in transistors]) for x in "gsd")
        self.low, self.high = (np.full(len(names), ALL) for _ in range(2))      # all unknown
        self.driven = np.zeros(len(names), bool)
        self.driven[[0, 1, *(names[p] for p in pins)]] = True
        self.high[0] = self.low[1] = np.uint64(0)

    def numbers(self, names):
        return np.array([self.index[n] for n in names])

    def put(self, nodes, ones):
        """Gives nodes values. ones: a word per node with a bit for each case, None for unknown."""
        self.high[nodes] = ALL if ones is None else ones
        self.low[nodes] = ALL if ones is None else ~np.asarray(ones, np.uint64)

    def get(self, nodes):
        """The values of nodes. An error if one is unknown in any case."""
        if np.any(self.low[nodes] & self.high[nodes]):
            names = [n for n, i in self.index.items() if i in set(np.atleast_1d(nodes)) and self.low[i] & self.high[i]]
            raise ValueError(f"unknown: {names[:5]}")
        return self.high[nodes]

    def targets(self):
        return targets(self.is_p, self.weak, self.gate, self.left, self.right, self.driven, self.low, self.high)

    def settle(self, frozen=()):
        """Moves all nodes to their targets, again and again until nothing moves. Nodes in
        frozen keep their values."""
        own, self.driven = self.driven, self.driven.copy()
        self.driven[list(frozen)] = True
        for _ in range(100):
            new = self.targets()
            if np.array_equal(new[0], self.low) and np.array_equal(new[1], self.high):
                self.driven = own
                return
            self.low, self.high = new
        raise ValueError("the circuit does not settle")


def load(line):
    """The weak pull-up that a shared line has outside of the block."""
    return Fet("p", GND, VDD, line, W_LOAD, L_LOAD)


# ----------------------------------------------------------------------- gates
def patterns(count):
    """All values of a few inputs, one combination per case."""
    return [sum(1 << c for c in range(CASES) if c >> i & 1) for i in range(count)]


def check_gates(verilog):
    """verilog: type -> Graph of its module in glass_netlist.v."""
    for cell in (CELLS[name] for name in verilog):
        circuit = Switches(fets(cell), cell.inputs)
        values = dict(zip(cell.inputs, patterns(len(cell.inputs))))
        circuit.put(circuit.numbers(cell.inputs), np.array(list(values.values()), np.uint64))
        circuit.settle()                    # from unknown nodes, so the result does not depend on the past
        expected = verilog[cell.name].evaluate({None: int(ALL), **values}, cell.outputs)
        for pin in cell.outputs:
            if circuit.get(circuit.index[pin]) != expected[pin]:
                raise ValueError(f"{cell.name}: transistors and Verilog differ")
    return f"{len(verilog)} types, all input values"


# --------------------------------------------------------------- storage cells
class Explorer:
    """All orders in which the nodes of a small circuit can move. A state is a tuple with
    the value of every pin and of every node that is the gate of a transistor."""

    def __init__(self, name):
        cell = CELLS[name]
        self.circuit = Switches(fets(cell) + [load(pin) for pin in cell.inout], cell.inputs)
        self.inputs = cell.inputs
        gates = {f.g for f in fets(cell)} - {GND, VDD}
        self.names = list(dict.fromkeys([*cell.pins, *sorted(gates)]))
        self.nodes = self.circuit.numbers(self.names)
        self.known = {}

    def put(self, state):
        self.circuit.put(self.nodes, np.array([-v % 2**CASES for v in state], np.uint64))

    def moves(self, state):
        """The states after one of the unstable nodes has moved."""
        if state not in self.known:
            self.put(state)
            low, high = self.circuit.targets()
            low, high = low[self.nodes], high[self.nodes]
            if np.any(low & high):
                raise ValueError(f"unknown value next to {dict(zip(self.names, state))}")
            goals = [int(h & np.uint64(1)) for h in high]
            self.known[state] = [state[:i] + (goal,) + state[i + 1:] for i, goal in enumerate(goals) if goal != state[i]]
        return self.known[state]

    def stable(self):
        """All states in which nothing moves."""
        count = len(self.names)
        states = (tuple(n >> i & 1 for i in range(count)) for n in range(2**count))
        return [s for s in states if not self.moves(s)]

    def change(self, state, inputs):
        """Changes inputs and follows every order of movements. Returns the final state, an
        error if there are several, and the names of all nodes that move in some order."""
        start = tuple(inputs.get(n, v) for n, v in zip(self.names, state))
        final, moved, seen, todo = [], set(), {start}, [start]
        while todo:
            here = todo.pop()
            after = self.moves(here)
            if not after:
                final.append(here)
            for new in after:
                moved |= {n for n, a, b in zip(self.names, here, new) if a != b}
                if new not in seen:
                    seen.add(new)
                    todo.append(new)
        if len(final) != 1:
            raise ValueError(f"{len(final)} ways to end after {inputs}")
        return dict(zip(self.names, final[0])), moved


    def keeps(self, state, node, pins):
        """Whether a node keeps its value whatever these pins do. An unknown value stands
        for any value and for any movement."""
        self.put(state)
        self.circuit.put(self.circuit.numbers(pins), None)
        self.circuit.settle()
        return self.circuit.get(self.circuit.index[node]) & np.uint64(1) == state[self.names.index(node)]


# Storage cells: the node with the bit, the pin that lets a new bit in, and the data pins. A
# flip-flop takes a new bit only when its clock rises, so it holds at both levels.
STORAGE = {"DFF": ("Q", None, ["D"]), "LAT": ("Q", "G", ["D"]), "REGBIT": ("q", "WL", ["RA", "RB", "W", "WN"])}


def check_storage_cells(stubs):
    """Every input of every stable state is changed. The modules in storage.v say what a
    cell shows and holds. While it has to hold, the stored bit must not move at all. A latch
    may flicker when it opens, and it can; nothing is written at that time."""
    counts = []
    for name, (held_node, lets_in, data_pins) in STORAGE.items():
        cell, changes = Explorer(name), 0
        stable = cell.stable()
        for state in stable:
            before = dict(zip(cell.names, state))
            if not (lets_in and before[lets_in]) and not cell.keeps(state, held_node, data_pins):
                raise ValueError(f"{name}: the data pins change what it holds in {before}")
            for pins in [(p,) for p in cell.inputs] + ([("W", "WN")] if name == "REGBIT" else []):
                now = {**before, **{p: 1 - before[p] for p in pins}}
                if name == "REGBIT" and now["WL"] and now["W"] == now["WN"]:
                    continue                                      # theorem.v: "clash" never happens
                if name == "REGBIT" and before["WL"] and before["W"] == before["WN"]:
                    continue
                after, moved = cell.change(state, {p: now[p] for p in pins})
                stub = {"held": before[held_node], "shown": 0, **{p: now[p] for p in cell.inputs}}
                shown = stubs[name].evaluate(stub, stubs[name].outputs)
                if name == "REGBIT":                              # in the end it shows what it has taken
                    shown = stubs[name].evaluate({**stub, "shown": shown["after"]}, stubs[name].outputs)
                if name == "DFF":
                    # storage.v: Q shows what is held, and next is taken when CK rises.
                    holds = before["CK"] or not shown["clock"]
                    bit = before["Q"] if holds else shown["next"]
                    expected = {"Q": bit, "QN": 1 - bit}
                else:
                    holds, bit = not shown["open"], shown["after"]
                    expected = {held_node: bit, **{p: shown[p] for p in cell.names if p in shown}}
                wrong = {n: after[n] for n, v in expected.items() if after[n] != v}
                if wrong:
                    raise ValueError(f"{name}: {wrong} after {pins} of {before}")
                if holds and held_node in moved:
                    raise ValueError(f"{name}: {held_node} moves after {pins} of {before}")
                changes += 1
        counts.append(f"{name} {len(stable)} states, {changes} changes")
    return "; ".join(counts)


# ------------------------------------------------------------------- ROM banks
def columns(numbers, width):
    """Turns a list of numbers, one per case, into a word per bit."""
    return np.array([sum((int(n) >> i & 1) << c for c, n in enumerate(numbers)) for i in range(width)], np.uint64)


def address_pins(circuit, addresses):
    at, ac = (circuit.numbers([f"{x}[{k}]" for k in range(BYTE)]) for x in ("at", "ac"))
    lines = None if addresses is None else columns(addresses, BYTE)
    circuit.put(at, lines)
    circuit.put(ac, None if lines is None else ~lines)


def check_rom_bank(words, stub, change=lambda transistors: transistors):
    """words: the 256 words that the bank is made with. change can break it, for tests."""
    transistors, pins = rom_bank(words)
    lines = [f"gbl[{k}]" for k in range(ROM_BITS)]
    circuit = Switches(change(transistors) + [load(x) for x in lines], [p for p in pins if p not in lines])
    lines, rows = circuit.numbers(lines), circuit.numbers([f"r[{r}]" for r in range(ROM_ROWS)])

    def compare(what, dis, en, contents):
        circuit.settle()
        inputs = {f"word[{k}]": int(column) for k, column in enumerate(columns(contents, ROM_BITS))}
        inputs |= {f"{x}[{k}]": 0 for x in ("at", "ac") for k in range(BYTE)}
        shown = stub.evaluate({None: int(ALL), "dis": dis, "en": en, **inputs}, stub.group("gbl"))
        if [int(v) for v in circuit.get(lines)] != list(shown.values()):
            raise ValueError(f"ROM bank: wrong word, {what}")

    on = int(ALL)
    for first in range(0, ADDRESSES, CASES):
        addresses = range(first, first + CASES)
        circuit.put(circuit.index["dis"], 0)
        circuit.put(circuit.index["en"], on)
        address_pins(circuit, addresses)
        compare(f"addresses {first} to {first + CASES - 1}", 0, on, [words[a] for a in addresses])
        if not np.array_equal(circuit.get(rows), one_case_each(addresses, ROM_ROWS)):
            raise ValueError(f"ROM bank: wrong row, addresses from {first}")
    # Switched off in either way, whatever the address lines are.
    address_pins(circuit, None)
    circuit.put(circuit.index["dis"], on)
    compare("dis", on, on, [0] * CASES)
    if circuit.get(rows).any():
        raise ValueError("ROM bank: a row is open in spite of dis")
    circuit.put(circuit.index["dis"], None)
    circuit.put(circuit.index["en"], 0)
    compare("not en", on, 0, [0] * CASES)
    return len(transistors)


# ------------------------------------------------------------------------- RAM
class Ram:
    """The RAM block with its pins and cells in arrays."""

    def __init__(self, change=lambda transistors: transistors):
        transistors, pins = ram_block()
        lines = [f"rdl[{k}]" for k in range(WORD)]
        self.transistors = len(transistors)
        self.circuit = Switches(change(transistors) + [load(x) for x in lines], [p for p in pins if p not in lines])
        number = self.circuit.numbers
        self.lines, self.ws = number(lines), number([f"ws[{w}]" for w in range(ROW_WORDS)])
        self.we, self.d, self.dn = (number([f"{x}[{i}]" for i in range(32)]) for x in ("we", "d", "dn"))
        self.at, self.ac = (number([f"{x}[{k}]" for k in range(BYTE)]) for x in ("at", "ac"))
        self.dis, self.rows = self.circuit.index["dis"], number([f"wl[{r}]" for r in range(RAM_ROWS)])
        self.q, self.qb = (number([f"{x}[{r}][{c}]" for r in range(RAM_ROWS) for c in range(RAM_COLS)])
                           .reshape(RAM_ROWS, RAM_COLS) for x in ("q", "qb"))

    def fill(self, contents):
        """Closes all rows and stores contents: a word for every cell."""
        put = self.circuit.put
        put(self.dis, ALL)
        address_pins(self.circuit, [0] * CASES)
        for pins in (self.ws, self.we, self.d, self.dn):
            put(pins, 0)
        put(self.q.ravel(), contents.ravel())
        put(self.qb.ravel(), ~contents.ravel())
        self.circuit.settle(frozen=[*self.q.ravel(), *self.qb.ravel()])   # first everything around the cells
        self.circuit.settle()
        self.expect(contents, "filled")

    def compare(self, stub, when, words=None):
        """The read lines show what the module in storage.v says. words: what the chosen row
        and word hold, a number per case; None if the lines should not depend on it."""
        inputs = {None: int(ALL), "dis": int(self.circuit.get(self.dis))}
        for name in ("at", "ac", "ws", "we", "d", "dn"):
            inputs |= {f"{name}[{i}]": int(x) for i, x in enumerate(self.circuit.get(getattr(self, name)))}
        for filler in (0, int(ALL)):
            word = [filler] * WORD if words is None else [int(x) for x in columns(words, WORD)]
            shown = stub.evaluate(inputs | {f"word[{k}]": x for k, x in enumerate(word)}, stub.group("rdl"))
            if [int(v) for v in self.circuit.get(self.lines)] != list(shown.values()):
                raise ValueError(f"RAM: wrong word, {when}")

    def expect(self, contents, when):
        if not np.array_equal(self.circuit.get(self.q), contents) or not np.array_equal(self.circuit.get(self.qb), ~contents):
            raise ValueError(f"RAM: a cell does not hold the right bit, {when}")


def random_words(rng, *shape):
    return rng.integers(0, int(ALL), shape, np.uint64, endpoint=True)


def one_case_each(selected, count):
    """selected: a number per case. Returns a word per number: the cases that select it."""
    return np.array([sum(1 << c for c, s in enumerate(selected) if s == n) for n in range(count)], np.uint64)


def check_ram_reads(ram, stub, rng):
    """Every word of every address, with random contents and their complement. The write
    enables are low, so the data lines must not matter."""
    cases = [(a, w, flip) for a in range(ADDRESSES) for w in range(ROW_WORDS) for flip in (0, 1)]
    pattern = rng.integers(0, 2, (RAM_ROWS, RAM_COLS), np.uint64)
    for first in range(0, len(cases), CASES):
        address, word, flip = zip(*cases[first:first + CASES])
        contents = np.where(pattern, ALL, np.uint64(0)) ^ columns(flip, 1)[0]
        ram.fill(contents)
        selects = one_case_each(word, ROW_WORDS)
        ram.compare(stub, "all rows closed")
        address_pins(ram.circuit, address)
        ram.circuit.put(ram.dis, 0)
        ram.circuit.put(ram.ws, selects)
        ram.circuit.put(ram.d, random_words(rng, WORD))
        ram.circuit.put(ram.dn, random_words(rng, WORD))
        ram.circuit.settle()
        if not np.array_equal(ram.circuit.get(ram.rows), one_case_each(address, ADDRESSES)[:RAM_ROWS]):
            raise ValueError(f"RAM: wrong row, cases from {cases[first]}")
        # Rows from 192 on do not exist and read as zero.
        words = [sum((int(pattern[a, WORD * w + k]) ^ f) << k for k in range(WORD)) if a < RAM_ROWS else 0
                 for a, w, f in zip(address, word, flip)]
        ram.compare(stub, f"cases from {cases[first]}", words)
        ram.expect(contents, "after reading")
        ram.circuit.put(ram.ws, 0)
        ram.circuit.settle()
        ram.compare(stub, "no word chosen")
        ram.circuit.put(ram.ws, selects)
        ram.circuit.put(ram.dis, ALL)
        ram.circuit.settle()
        ram.compare(stub, "rows closed again")
    return len(cases)


def check_ram_writes(ram, stub, rng, row_first):
    """In eight cases per row, every cell sees each combination of old bit, new bit and
    write enable once. All cells of all rows are looked at afterwards. row_first: the row
    opens before the write enables rise, and closes before they fall. The read lines stay
    high all the time."""
    cases = [(row, n) for row in range(ADDRESSES) for n in range(8)]
    seen = np.zeros((RAM_ROWS, RAM_COLS, 8), bool)
    old_pattern = rng.integers(0, 2, (RAM_ROWS, RAM_COLS))
    we_pattern, d_pattern = rng.integers(0, 2, 32), rng.integers(0, 2, WORD)
    column = np.arange(RAM_COLS)
    enable_of, bit_of = column // BYTE, column % WORD
    for first in range(0, len(cases), CASES):
        rows, numbers = zip(*cases[first:first + CASES])
        old_flip, new_flip, enable_flip = columns(numbers, 3)
        old = np.where(old_pattern, ALL, np.uint64(0)) ^ old_flip
        new = np.where(d_pattern, ALL, np.uint64(0)) ^ new_flip
        enable = np.where(we_pattern, ALL, np.uint64(0)) ^ enable_flip
        ram.fill(old)
        here = one_case_each(rows, ADDRESSES)[:RAM_ROWS, None]
        written = here & enable[enable_of]
        expected = old & ~written | new[bit_of] & written
        put, settle = ram.circuit.put, ram.circuit.settle
        put(ram.d, new)
        put(ram.dn, ~new)
        address_pins(ram.circuit, rows)
        for step in (0, 1):
            if (step == 0) == row_first:
                put(ram.dis, 0)
            else:
                put(ram.we, enable)
            settle()
            ram.compare(stub, "while writing")
        ram.expect(expected, f"while writing, cases from {cases[first]}")
        for step in (0, 1):
            if (step == 0) == row_first:
                put(ram.dis, ALL)
            else:
                put(ram.we, 0)
            settle()
        ram.expect(expected, f"after writing, cases from {cases[first]}")
        for c, row in enumerate(rows):
            if row < RAM_ROWS:
                bit = np.uint64(c)
                kind = (old[row] >> bit & np.uint64(1)) + 2 * (new[bit_of] >> bit & np.uint64(1)) + 4 * (enable[enable_of] >> bit & np.uint64(1))
                seen[row, column, kind.astype(int)] = True
    if not seen.all():
        raise RuntimeError("some cell has not seen all combinations")
    return seen.size


def check_ram_holds(ram, rng):
    """dis is high and nothing is written: all rows are closed and no cell changes, whatever
    the other pins do."""
    contents = random_words(rng, RAM_ROWS, RAM_COLS)
    ram.fill(contents)
    address_pins(ram.circuit, None)
    for pins in (ram.ws, ram.d, ram.dn):
        ram.circuit.put(pins, None)
    ram.circuit.settle()
    if ram.circuit.get(ram.rows).any():
        raise ValueError("RAM: a row is open in spite of dis")
    ram.expect(contents, "closed")
    return contents.size


def storage_modules(folder):
    """The modules of storage.v: name -> Graph."""
    paths = translate(["DFF", "LAT", "REGBIT", "ROM", "RAM"], [HERE / "storage.v"], folder)
    return {name: Graph(path) for name, path in paths.items()}


def main():
    rng, start = np.random.default_rng(1), time.time()

    def report(text):
        print(f"{text}  ({time.time() - start:.0f} s)", flush=True)

    text = (BUILD / "glass_netlist.v").read_text()
    folder = OUT / "cells"
    folder.mkdir(parents=True, exist_ok=True)
    cells = folder / "cells.v"
    cells.write_text(text[:text.index("module glass(")])
    used = [name for name in re.findall(r"^module (\w+)", cells.read_text(), re.M) if name in CELLS]
    gates = [name for name in used if CELLS[name].stages and not CELLS[name].seq]
    verilog = {name: Graph(path) for name, path in translate(gates, [cells], folder).items()}
    stubs = storage_modules(folder)
    report(f"gates: {check_gates(verilog)}")
    report(f"storage cells: {check_storage_cells(stubs)}")
    words = [random.Random(1).getrandbits(ROM_BITS) for _ in range(ROM_ROWS)]
    size = check_rom_bank(words, stubs["ROM"])
    check_rom_bank([w ^ 0xFFFFFFFF for w in words], stubs["ROM"])
    report(f"ROM bank: {ADDRESSES} addresses, 2 contents, {size} transistors")
    ram = Ram()
    report(f"RAM: {check_ram_reads(ram, stubs['RAM'], rng)} reads, {ram.transistors} transistors")
    report(f"RAM: {check_ram_holds(ram, rng)} cells keep their bits while it is closed")
    for row_first in (True, False):
        combinations = check_ram_writes(ram, stubs["RAM"], rng, row_first)
        report(f"RAM: {combinations} combinations of cell, old bit, new bit and write enable, "
               f"{'row' if row_first else 'write enables'} first")


if __name__ == "__main__":
    main()
