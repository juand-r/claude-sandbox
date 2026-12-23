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
OK, OPEN_ROWS, WRITE_CONFLICT, REGISTER_CONFLICT = range(4)
ERRORS = {OPEN_ROWS: "a memory block that is switched on does not have exactly one open row",
          WRITE_CONFLICT: "a RAM bit is told to become one and zero at once",
          REGISTER_CONFLICT: "a register bit is told to become one and zero at once"}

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
        for _ in range(MAX_SWEEPS):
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
        self.d, self.nets, self.ports = d, d["nets"], d["ports"]
        self.v = np.zeros(len(self.nets), np.uint8)
        self.v[1] = 1
        self.rom, self.tables = np.zeros(4096, np.uint32), np.zeros(512, np.uint32)
        self.ram = np.zeros(RAM_ROWS * ROW_WORDS, np.uint32)

        cells, types = d["cells"], sorted({c[1] for c in d["cells"]})
        tables = {t: truth_table(CELLS[t]) if CELLS[t].stages else [] for t in types}
        start = dict(zip(types, np.cumsum([0] + [len(tables[t]) for t in types])))
        self.table = np.array(sum(tables.values(), []), np.uint8)      # the truth tables one after the other
        self.first = np.array([start[c[1]] for c in cells], np.int64)
        self.inputs = np.array([len(CELLS[c[1]].inputs) for c in cells], np.uint8)
        self.pins = np.zeros((len(cells), MAX_PINS), np.int32)
        for k, c in enumerate(cells):
            self.pins[k, :len(c[2])] = c[2]

        def cells_of(*seq):
            return np.array([k for k, c in enumerate(cells) if CELLS[c[1]].seq in seq and c[1] != "LOAD"], np.int32)
        self.keepers, self.regbits = cells_of("dff", "latch"), cells_of("regbit")
        self.clock_cells, self.rest = self._sorted(cells_of(""))
        self.shared = np.array(sorted({c[2][0] for c in cells if c[1] == "LOAD"}), np.int32)
        # What a cell keeps: the stage outputs of a flip-flop or latch, or the bit
        # of a REGBIT. q_at says where Q stands among them; QN is the next one.
        self.kept = np.zeros(len(cells), np.uint8)
        self.q_at = np.zeros(len(cells), np.uint8)
        for k in self.keepers:
            self.q_at[k] = [o for o, _ in CELLS[cells[k][1]].stages].index("Q")
        self.state_cells = self._state_cells()

        self.blocks = np.zeros((len(d["macros"]), RDL + 32), np.int32)      # nets in the order of block_pins()
        self.block_start = np.zeros(len(d["macros"]), np.int64)             # first word of a bank; -1 for the RAM
        for k, m in enumerate(d["macros"]):
            names = self.block_pins(m["kind"])
            if set(names) != set(m["pins"]):
                raise ValueError(f"{m['name']}: unexpected pins")
            self.blocks[k, :len(names)] = [m["pins"][p] for p in names]
            bank = re.fullmatch(r"(rom|tab)(\d+)", m["name"])
            self.block_start[k] = -1 if m["kind"] == "ram" else int(bank[2]) * ROM_ROWS + (0 if bank[1] == "rom" else TABLE_START)
        self.ram_block = next(k for k, m in enumerate(d["macros"]) if m["kind"] == "ram")

    @staticmethod
    def block_pins(kind):
        pins = [f"at[{k}]" for k in range(8)] + [f"ac[{k}]" for k in range(8)] + ["dis"]
        if kind == "rom":
            return pins + ["en"] + [f"gbl[{k}]" for k in range(32)]
        return (pins + [f"ws[{w}]" for w in range(8)] + [f"we[{i}]" for i in range(32)]
                + [f"d[{k}]" for k in range(32)] + [f"dn[{k}]" for k in range(32)] + [f"rdl[{k}]" for k in range(32)])

    def _sorted(self, plain):
        """The plain cells in two lists: those that depend on nothing but the clock,
        and the rest. In both, a cell comes after those it gets its inputs from. The
        order decides how many rounds it takes and not what comes out, with one
        exception: the clock must reach every flip-flop before anything else changes."""
        nets = {k: self.d["cells"][k][2] for k in plain}       # inputs, then the output
        missing = {n[-1] for n in nets.values()}               # outputs of cells that are not in a list yet
        by_clock, clocked, rest = {self.ports["clk"]}, [], []
        while nets:
            ready = [k for k, n in nets.items() if missing.isdisjoint(n[:-1])]
            if not ready:
                raise ValueError("a loop of gates: " + ", ".join(self.d["cells"][k][0] for k in list(nets)[:8]) + " ...")
            for k in ready:
                *inputs, output = nets.pop(k)
                missing.remove(output)
                if by_clock.issuperset(inputs):
                    by_clock.add(output)
                    clocked.append(k)
                else:
                    rest.append(k)
        return np.array(clocked, np.int32), np.array(rest, np.int32)

    # ------------------------------------------------------------- the state

    def _state_cells(self):
        """Where the state is kept: name of the word -> (bit numbers, cells). The
        words are rows of flip-flops, such as `pc`, and registers, such as `regs.x5`."""
        found = defaultdict(list)
        for k, (name, type_, _, _, _) in enumerate(self.d["cells"]):
            if type_ in ("DFF", "REGBIT"):
                word, bit = re.fullmatch(r"(.*?)(?:\[(\d+)\])?", name).groups()
                found[word].append((int(bit or 0), k))
        return {word: tuple(np.array(x, np.int64) for x in zip(*bits)) for word, bits in found.items()}

    def set_word(self, name, value):
        """Force a value into a state word."""
        bits, cells = self.state_cells[name]
        one = value >> bits & 1
        if name.startswith("regs."):
            self.kept[cells] = one
        else:                  # with the clock low, the outputs of n2 and n3 are high, and Q and QN hold each other
            stages = [o for o, _ in CELLS["DFF"].stages]
            self.kept[cells] = (1 << stages.index("n2") | 1 << stages.index("n3") | one << stages.index("Q") | (1 - one) << stages.index("QN"))

    def state(self):
        """The values of all state words."""
        kept = (self.kept >> self.q_at & 1).astype(np.int64)
        return {name: int((kept[cells] << bits).sum()) for name, (bits, cells) in self.state_cells.items()}

    # ---------------------------------------------------------------- running

    def _cells(self, cells):
        """Evaluates plain cells once. True if a net changed."""
        return plain_cells(self.v, cells, self.first, self.inputs, self.pins, self.table)

    def _keepers(self):
        return keeping_cells(self.v, self.keepers, self.first, self.pins, self.table, self.q_at, self.kept)

    def _settle(self, clock):
        """Evaluates everything until nothing changes."""
        self.v[self.ports["clk"]] = clock
        for _ in range(MAX_SWEEPS):
            changed = self._cells(self.clock_cells) | self._keepers() | self._cells(self.rest)
            changed_line, error = shared_lines(self.v, self.pins, self.kept, self.regbits, self.shared, self.blocks, self.block_start,
                                               self.rom, self.tables, self.ram)
            if error == REGISTER_CONFLICT or error and not (changed or changed_line):
                raise RuntimeError(ERRORS[error])
            if not (changed or changed_line):
                return
        raise RuntimeError("the circuit does not settle")

    def low(self):
        """The clock goes low. Afterwards v holds the settled values of the cycle,
        and the RAM has been written."""
        self._settle(0)
        error = write_ram(self.v, self.blocks[self.ram_block], self.ram)
        if error:
            raise RuntimeError(ERRORS[error])

    def high(self, reset, keys):
        """The rising edge that ends the cycle, and the first half of the next one.
        The pads change just after the edge."""
        # First only the clock changes. So every flip-flop sees what its input was
        # before the edge.
        self.v[self.ports["clk"]] = 1
        self._cells(self.clock_cells)
        self._keepers()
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
        return 0, 0
    for r in range(rows):
        for a in range(8):
            if v[net[AC + a]] if (r >> a) & 1 else v[net[AT + a]]:
                break
        else:
            opened, row = opened + 1, r
    return opened, row


@numba.njit(cache=True)
def plain_cells(v, cells, first, inputs, pins, table):
    changed = False
    for k in cells:
        index = 0
        for p in range(inputs[k]):
            index |= v[pins[k, p]] << p
        y, n = table[first[k] + index], pins[k, inputs[k]]
        if v[n] != y:
            v[n] = y
            changed = True
    return changed


@numba.njit(cache=True)
def keeping_cells(v, cells, first, pins, table, q_at, kept):
    """Flip-flops and latches. First all of them look at their inputs, then all
    outputs change."""
    changed = False
    seen = np.zeros(len(cells), np.uint8)
    for j, k in enumerate(cells):
        seen[j] = table[first[k] + (v[pins[k, 0]] | v[pins[k, 1]] << 1 | kept[k] << 2)]
    for j, k in enumerate(cells):
        q, qn = (seen[j] >> q_at[k]) & 1, (seen[j] >> (q_at[k] + 1)) & 1
        if seen[j] != kept[k] or v[pins[k, 2]] != q or v[pins[k, 3]] != qn:
            kept[k], v[pins[k, 2]], v[pins[k, 3]] = seen[j], q, qn
            changed = True
    return changed


@numba.njit(cache=True)
def shared_lines(v, pins, kept, regbits, shared, blocks, block_start, rom, tables, ram):
    """Register bits and memory blocks. A shared line is high unless something pulls
    it low. Returns whether anything changed, and an error number."""
    changed, error = False, OK
    line = np.ones(len(v), np.uint8)
    for k in regbits:
        if v[pins[k, 0]]:                      # the word line is high: take the bit lines
            if v[pins[k, 3]] == v[pins[k, 4]]:
                return True, REGISTER_CONFLICT
            if kept[k] != v[pins[k, 3]]:
                kept[k] = v[pins[k, 3]]
                changed = True
        for port in range(1, 3):
            if v[pins[k, port]] and kept[k]:
                line[pins[k, 4 + port]] = 0
    for m in range(len(block_start)):
        net, start = blocks[m], block_start[m]
        if v[net[DIS]]:
            continue
        opened, row = open_rows(v, net, RAM_ROWS if start < 0 else ROM_ROWS)
        if opened != 1:
            error = OPEN_ROWS
            continue
        if start < 0:
            for w in range(ROW_WORDS):
                if v[net[WS + w]]:
                    pull_low(line, net, RDL, ram[row * ROW_WORDS + w])
        elif v[net[EN]]:
            pull_low(line, net, GBL, tables[start - TABLE_START + row] if start >= TABLE_START else rom[start + row])
    for n in shared:
        if v[n] != line[n]:
            v[n] = line[n]
            changed = True
    return changed, error


@numba.njit(cache=True)
def pull_low(line, net, first_pin, word):
    """Every one bit of the word pulls its line low."""
    for i in range(32):
        if (word >> np.uint32(i)) & 1:
            line[net[first_pin + i]] = 0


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
