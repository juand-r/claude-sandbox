"""A plain evaluator of the netlist, used only to check engine G.

One net, one value. Every cell is evaluated by itself from its expressions in
hw/cells.py; flip-flops and latches are evaluated as the cross-coupled gates they
are made of. The clock really goes up and down: a cycle is a high phase and a low
phase, and in each one all cells are evaluated again and again until nothing
changes. Nothing here is shared with the generator of engine G (hw/gates.py).
"""
import itertools
import re
from collections import defaultdict

import numba
import numpy as np

from cells import CELLS, evaluate

MAX_PINS = 7                   # REGBIT has the most
MAX_SWEEPS = 200               # far more than any circuit without loops needs
ROM_ROWS, RAM_ROWS, ROW_WORDS = 256, 192, 8

# Things that the circuit must never do.
OK, NOT_SETTLED, OPEN_ROWS, WRITE_CONFLICT, REGISTER_CONFLICT = range(5)
ERRORS = {NOT_SETTLED: "the circuit does not settle", OPEN_ROWS: "a memory block does not have exactly one open row",
          WRITE_CONFLICT: "a RAM bit is told to become one and zero at once",
          REGISTER_CONFLICT: "a register bit is told to become one and zero at once"}

PLAIN, KEEPS, REGBIT, LOAD = range(4)          # kinds of cells for the kernel

# Places of the pins of a memory block in the kernel's list of nets.
AT, AC, DIS = 0, 8, 16
EN, GBL = 17, 18                               # program and table memory
WS, WE, D, DN, RDL = 17, 25, 57, 89, 121       # RAM
TABLE_START = 1 << 20                          # added to the first word of a bank of the table memory


def truth_table(cell):
    """For a plain cell: input bits -> output bit. For a cell that keeps a bit:
    (stage outputs, input bits) -> stage outputs once they have settled."""
    stages = [o for o, _ in cell.stages]
    table = []
    for bits in itertools.product((0, 1), repeat=len(cell.inputs) + (len(stages) if cell.seq else 0)):
        bits = bits[::-1]      # first name = lowest bit of the index
        v = dict(zip(list(cell.inputs) + stages, bits))
        for _ in range(20):
            before = dict(v)
            for o, e in cell.stages:
                v[o] = 1 - evaluate(e, v)
            if v == before:
                break
        else:
            raise ValueError(f"{cell.name} does not settle from {bits}")
        table.append(sum(v[o] << k for k, o in enumerate(stages)) if cell.seq else v[cell.outputs[0]])
    return table


class Scalar:
    """The whole chip. `v` holds the value of every net."""

    def __init__(self, d):
        self.d, self.nets = d, d["nets"]
        self.v = np.zeros(len(self.nets), np.uint8)
        self.v[1] = 1
        self.rom, self.tables = np.zeros(4096, np.uint32), np.zeros(512, np.uint32)
        self.ram = np.zeros(RAM_ROWS * ROW_WORDS, np.uint32)

        types = sorted({c[1] for c in d["cells"]})
        tables = {t: truth_table(CELLS[t]) if CELLS[t].stages else [0] for t in types}
        start = np.cumsum([0] + [len(tables[t]) for t in types])
        self.table = np.array(sum((tables[t] for t in types), []), np.uint8)
        kinds = {"REGBIT": REGBIT, "LOAD": LOAD, "DFF": KEEPS, "LAT": KEEPS}
        n = len(d["cells"])
        self.kind = np.array([kinds.get(c[1], PLAIN) for c in d["cells"]], np.uint8)
        self.first = np.array([start[types.index(c[1])] for c in d["cells"]], np.int64)
        self.inputs = np.array([len(CELLS[c[1]].inputs) for c in d["cells"]], np.uint8)
        self.pins = np.zeros((n, MAX_PINS), np.int32)
        for k, c in enumerate(d["cells"]):
            self.pins[k, :len(c[2])] = c[2]
        # Where Q and QN stand among the stage outputs of a flip-flop or latch.
        self.q_at = np.array([[o for o, _ in CELLS[c[1]].stages].index("Q") if self.kind[k] == KEEPS else 0 for k, c in enumerate(d["cells"])], np.uint8)
        self.kept = np.zeros(n, np.uint8)      # stage outputs of a flip-flop or latch, or the bit of a REGBIT
        self.order = self._order()

        self.state_cells = self._state_cells()
        self.blocks = np.zeros((len(d["macros"]), 160), np.int32)      # nets in the order of block_pins()
        self.block_start = np.zeros(len(d["macros"]), np.int64)        # first word of a bank; -1 for the RAM
        for k, m in enumerate(d["macros"]):
            names = self.block_pins(m["kind"])
            if set(names) != set(m["pins"]):
                raise ValueError(f"{m['name']}: unexpected pins")
            self.blocks[k, :len(names)] = [m["pins"][p] for p in names]
            bank = re.fullmatch(r"(rom|tab)(\d+)", m["name"])
            self.block_start[k] = -1 if m["kind"] == "ram" else int(bank[2]) * ROM_ROWS + (0 if bank[1] == "rom" else TABLE_START)
        self.ram_block = next(k for k, m in enumerate(d["macros"]) if m["kind"] == "ram")
        self.ports = d["ports"]
        self.shared = np.array(sorted({c[2][0] for c in d["cells"] if c[1] == "LOAD"}), np.int32)

    @staticmethod
    def block_pins(kind):
        pins = [f"at[{k}]" for k in range(8)] + [f"ac[{k}]" for k in range(8)] + ["dis"]
        if kind == "rom":
            return pins + ["en"] + [f"gbl[{k}]" for k in range(32)]
        return (pins + [f"ws[{w}]" for w in range(8)] + [f"we[{i}]" for i in range(32)]
                + [f"d[{k}]" for k in range(32)] + [f"dn[{k}]" for k in range(32)] + [f"rdl[{k}]" for k in range(32)])

    def _order(self):
        """Cells that only depend on the clock first, then the ones that keep bits,
        then the rest by distance from those. The order decides only how many
        rounds it takes, except that the clock must reach every flip-flop before
        anything else changes."""
        cells, driver = self.d["cells"], {}
        for k, (_, t, nets, _, _) in enumerate(cells):
            if self.kind[k] == PLAIN:
                driver[nets[-1]] = k
        clocked, rank = {self.d["ports"]["clk"]}, {}
        changed = True
        while changed:
            changed = False
            for n, k in driver.items():
                if n not in clocked and all(i in clocked for i in cells[k][2][:-1]):
                    clocked.add(n)
                    changed = True

        def depth(k):
            todo = [k]
            while todo:
                k = todo[-1]
                below = [driver[i] for i in cells[k][2][:-1] if i in driver]
                missing = [b for b in below if b not in rank]
                if missing:
                    todo += missing
                else:
                    rank[k] = 1 + max([rank[b] for b in below], default=0)
                    todo.pop()
        for k in driver.values():
            depth(k)
        clock_cells = sorted((k for n, k in driver.items() if n in clocked), key=rank.get)
        keepers = [k for k in range(len(cells)) if self.kind[k] == KEEPS]
        rest = sorted((k for n, k in driver.items() if n not in clocked), key=rank.get)
        self.clock_count, self.keeper_count = len(clock_cells), len(keepers)
        self.regbits = np.array([k for k in range(len(cells)) if self.kind[k] == REGBIT], np.int32)
        return np.array(clock_cells + keepers + rest, np.int32)

    # ------------------------------------------------------------- the state

    def _state_cells(self):
        """Where the state is kept: name of the word -> (bit numbers, cells)."""
        found = defaultdict(list)
        for k, (name, type_, _, _, _) in enumerate(self.d["cells"]):
            if type_ in ("DFF", "REGBIT"):
                m = re.fullmatch(r"(.*)\[(\d+)\]", name)
                found[m[1] if m else name].append((int(m[2]) if m else 0, k))
        return {name: tuple(np.array(x) for x in zip(*sorted(bits))) for name, bits in found.items()}

    def set_word(self, name, value):
        """Force a value into a state word (`pc`, `time`, ...) or a register (`regs.x5`)."""
        bits, cells = self.state_cells[name]
        one = value >> bits & 1
        if name.startswith("regs."):
            self.kept[cells] = one
        else:                  # with the clock low, the outputs of n2 and n3 are high, and Q and QN hold each other
            stages = [o for o, _ in CELLS["DFF"].stages]
            self.kept[cells] = (1 << stages.index("n2") | 1 << stages.index("n3") | one << stages.index("Q") | (1 - one) << stages.index("QN"))

    def get_word(self, name):
        bits, cells = self.state_cells[name]
        return int((((self.kept[cells] >> self.q_at[cells]) & 1).astype(np.int64) << bits).sum())

    # ---------------------------------------------------------------- running

    def _settle(self, clock, edge=False):
        self.v[self.ports["clk"]] = clock
        self._check(settle(self.v, self.kind, self.first, self.inputs, self.pins, self.table, self.q_at, self.kept, self.order,
                           self.clock_count, self.keeper_count, self.regbits, self.shared, self.blocks, self.block_start,
                           self.rom, self.tables, self.ram, edge))

    @staticmethod
    def _check(error):
        if error:
            raise RuntimeError(ERRORS[error])

    def low(self):
        """The clock goes low. Afterwards v holds the settled values of the cycle,
        and the RAM has been written."""
        self._settle(0)
        self._check(write_ram(self.v, self.blocks[self.ram_block], self.ram))

    def high(self, reset, keys):
        """The rising edge that ends the cycle, and the first half of the next one.
        The pads change just after the edge."""
        self._settle(1, edge=True)
        self.pads(reset, keys)
        self._settle(1)
        pins = self.d["macros"][self.ram_block]["pins"]
        if not self.v[pins["dis"]] or any(self.v[pins[f"we[{i}]"]] for i in range(32)):
            raise RuntimeError("the RAM is open while the clock is high")

    def pads(self, reset, keys):
        self.v[self.ports["reset"]] = reset
        for i in range(6):
            self.v[self.ports[f"key[{i}]"]] = keys >> i & 1


@numba.njit(cache=True)
def open_rows(v, net, rows):
    """Number of open rows of a block, and the last one. An address line rules out
    the rows that do not match it."""
    opened, row = 0, 0
    if v[net[DIS]]:
        return opened, row
    for r in range(rows):
        for a in range(8):
            if v[net[AC + a]] if (r >> a) & 1 else v[net[AT + a]]:
                break
        else:
            opened, row = opened + 1, r
    return opened, row


@numba.njit(cache=True)
def settle(v, kind, first, inputs, pins, table, q_at, kept, order, clock_count, keeper_count, regbits, shared, blocks, block_start,
           rom, tables, ram, edge):
    """Evaluates everything until nothing changes. With `edge`, only the gates of
    the clock and the cells that keep bits, once: every flip-flop then sees what
    its input was before the edge."""
    seen = np.zeros(keeper_count, np.uint8)
    line = np.zeros(len(v), np.uint8)
    for _ in range(MAX_SWEEPS):
        changed, many_rows = False, False
        for part in range(2):
            if part == 0:
                low, high = 0, clock_count
            else:
                # All cells that keep bits look at their inputs, then all outputs change.
                for j in range(keeper_count):
                    k = order[clock_count + j]
                    seen[j] = table[first[k] + (v[pins[k, 0]] | v[pins[k, 1]] << 1 | kept[k] << 2)]
                for j in range(keeper_count):
                    k = order[clock_count + j]
                    q, qn = (seen[j] >> q_at[k]) & 1, (seen[j] >> (q_at[k] + 1)) & 1
                    if seen[j] != kept[k] or v[pins[k, 2]] != q or v[pins[k, 3]] != qn:
                        kept[k], v[pins[k, 2]], v[pins[k, 3]] = seen[j], q, qn
                        changed = True
                if edge:
                    return OK
                low, high = clock_count + keeper_count, len(order)
            for j in range(low, high):
                k = order[j]
                index = 0
                for p in range(inputs[k]):
                    index |= v[pins[k, p]] << p
                y = table[first[k] + index]
                n = pins[k, inputs[k]]
                if v[n] != y:
                    v[n] = y
                    changed = True

        # Shared lines are high unless something pulls them low.
        for n in shared:
            line[n] = 1
        for k in regbits:
            if v[pins[k, 0]]:                  # the word line is high: take the bit lines
                if v[pins[k, 3]] == v[pins[k, 4]]:
                    return REGISTER_CONFLICT
                if kept[k] != v[pins[k, 3]]:
                    kept[k] = v[pins[k, 3]]
                    changed = True
            for port in range(1, 3):
                if v[pins[k, port]] and kept[k]:
                    line[pins[k, 4 + port]] = 0
        for m in range(len(block_start)):
            net, start = blocks[m], block_start[m]
            if start < 0:
                opened, row = open_rows(v, net, RAM_ROWS)
                many_rows = opened > 1
                for w in range(ROW_WORDS):
                    if opened == 1 and v[net[WS + w]]:
                        for i in range(32):
                            if (ram[row * ROW_WORDS + w] >> np.uint32(i)) & 1:
                                line[net[RDL + i]] = 0
            else:
                opened, row = open_rows(v, net, ROM_ROWS)
                if opened > 1:
                    many_rows = True
                if opened == 1 and v[net[EN]]:
                    word = tables[start - TABLE_START + row] if start >= TABLE_START else rom[start + row]
                    for i in range(32):
                        if (word >> np.uint32(i)) & 1:
                            line[net[GBL + i]] = 0
        for n in shared:
            if v[n] != line[n]:
                v[n] = line[n]
                changed = True
        if not changed:
            return OPEN_ROWS if many_rows else OK
    return NOT_SETTLED


@numba.njit(cache=True)
def write_ram(v, net, ram):
    """Every byte whose write line is high takes the data lines."""
    opened, row = open_rows(v, net, RAM_ROWS)
    for i in range(32):
        if v[net[WE + i]]:
            if opened != 1:
                return OPEN_ROWS
            word = ram[row * ROW_WORDS + i // 4]
            for k in range(8 * (i % 4), 8 * (i % 4) + 8):
                one, zero = v[net[D + k]], v[net[DN + k]]
                if one and zero:
                    return WRITE_CONFLICT
                if one:
                    word |= np.uint32(1) << np.uint32(k)
                if zero:
                    word &= ~(np.uint32(1) << np.uint32(k))
            ram[row * ROW_WORDS + i // 4] = word
    return OK
