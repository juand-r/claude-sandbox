"""The memory blocks of hw/macros.py at full size and the register file, against plain arrays."""
import pytest
from bench import Bench, Schematic, bits, both_ways, random_bits
from macros import RAM_COLS, RAM_ROWS, ROM_ROWS


class Pins:
    """Drives groups of inputs that belong together."""

    def __init__(self, t):
        self.t = t

    def word(self, name, value, n, inverse=None, on=1):
        for i, b in enumerate(bits(value, n)):
            self.t.drive(f"{name}[{i}]", b & on)
            if inverse:
                self.t.drive(f"{inverse}[{i}]", (1 - b) & on)

    def select(self, name, i, n):
        """One line of n high, or none (i is None)."""
        for k in range(n):
            self.t.drive(f"{name}[{k}]", int(k == i))


def ram(rows, cols, parts=Schematic):
    b = Bench()
    words = cols // 32
    pins = {f"{p}[{k}]": f"{p}[{k}]" for p, n in (("at", 8), ("ac", 8), ("ws", words), ("we", words * 4),
                                                   ("d", 32), ("dn", 32), ("rdl", 32)) for k in range(n)}
    b.block("ram", "ram", {**pins, "dis": "dis"}, rows=rows, cols=cols)
    for k in range(32):
        b.cell("LOAD", f"load{k}", f"rdl[{k}]")
        b.cell("INV", f"out{k}", f"rdl[{k}]", f"out[{k}]")
    return b.engine(parts=parts)


def ram_cells(content, rows, words):
    """Known nets for a RAM: content[row][word]. The second half of each cell is worked out."""
    return {f"ram.q[{r}][{w * 32 + k}]": b for r in range(rows) for w in range(words)
            for k, b in enumerate(bits(content[r][w], 32))}


def idle_ram_pins(words):
    known = {"dis": 1}
    for name, n in (("at", 8), ("ac", 8), ("ws", words), ("we", words * 4), ("d", 32), ("dn", 32)):
        known.update({f"{name}[{k}]": 0 for k in range(n)})
    return known


@pytest.mark.parametrize("rows,cols,count", [(8, 32, 300), (RAM_ROWS, RAM_COLS, 1500)], ids=["small", "full size"])
def test_ram(rows, cols, count):
    check_ram(ram(rows, cols), rows, cols, count)


def check_ram(t, rows, cols, count):
    """Random reads and byte writes. The address changes while the block is on, as in the chip."""
    r, words = random_bits(rows), cols // 32
    content = [[r.getrandbits(32) for _ in range(words)] for _ in range(rows)]
    assert t.inject({**ram_cells(content, rows, words), **idle_ram_pins(words)}) == 0
    pins, slowest_read, slowest_write = Pins(t), 0, 0
    for step in range(count):
        row, word = r.randrange(rows), r.randrange(words)
        writing, off = r.random() < 0.5, r.random() < 0.1
        pins.word("at", row, 8, inverse="ac", on=1 - off)
        t.drive("dis", int(off))
        pins.select("ws", None if off or writing else word, words)
        data = r.getrandbits(32)
        pins.word("d", data, 32, inverse="dn")
        slowest_read = max(slowest_read, t.settle())
        assert t.word("out[%d]", 32) == (0 if off or writing else content[row][word]), step
        if writing and not off:                              # the second half of the cycle
            enables = r.randrange(16)
            for b in range(4):
                t.drive(f"we[{word * 4 + b}]", (enables >> b) & 1)
            slowest_write = max(slowest_write, t.settle())
            for b in range(4):
                t.drive(f"we[{word * 4 + b}]", 0)
            t.settle()
            mask = sum(0xFF << 8 * b for b in range(4) if (enables >> b) & 1)
            content[row][word] = (content[row][word] & ~mask) | (data & mask)
        if step % (count // 5) == 0 or step == count - 1:    # nothing else has changed
            state = t.values()
            for cell, v in ram_cells(content, rows, words).items():
                q = t.ids[cell]
                assert state[q] == v and state[t.ids[cell.replace("q[", "qb[", 1)]] == 1 - v, (step, cell)
    assert not t.problems(), t.problems()
    print(f"\nRAM {rows} x {cols}: slowest access {slowest_read} ps, slowest write {slowest_write} ps")


def test_ram_masks_agree_with_general_method():
    """The same accesses with masks and from zero give the same events (small RAM)."""
    t, words = ram(8, 32), 1
    r = random_bits(5)
    content = [[r.getrandbits(32)] for _ in range(8)]
    moves = [(r.randrange(8), r.getrandbits(32), r.randrange(16)) for _ in range(25)]

    def steps(t):
        logs, pins = [], Pins(t)
        t.drive("dis", 0)
        for row, data, enables in moves:
            pins.word("at", row, 8, inverse="ac")
            pins.word("d", data, 32, inverse="dn")
            t.drive("ws[0]", int(enables % 2))
            t.settle()
            logs.append(t.events())
            pins.word("we", enables, 4)
            t.settle()
            logs.append(t.events())
            pins.word("we", 0, 4)
            t.settle()
            logs.append(t.events())
        return logs
    both_ways(t, {**ram_cells(content, 8, words), **idle_ram_pins(words)}, steps)


def two_banks(rom, parts=Schematic):
    """Two banks on the same shared lines, one per half of the address range."""
    b = Bench()
    for bank in (0, 1):
        pins = {f"gbl[{k}]": f"gbl[{k}]" for k in range(32)}
        pins.update({p: f"{p}{bank}" for p in ("dis", "en")})
        pins.update({f"{p}[{k}]": f"{p}{bank}[{k}]" for p in ("at", "ac") for k in range(8)})
        b.block("rom", f"rom{bank}", pins)
    for k in range(32):
        b.cell("LOAD", f"load{k}", f"gbl[{k}]")
        b.cell("INV", f"out{k}", f"gbl[{k}]", f"out[{k}]")
    return b.engine(rom=rom, parts=parts)


def bank_known():
    known = {}
    for bank in (0, 1):
        known.update({f"dis{bank}": 1, f"en{bank}": 0})
        known.update({f"{p}{bank}[{k}]": 0 for p in ("at", "ac") for k in range(8)})
    return known


def read_banks(t, address, off=False):
    pins = Pins(t)
    for bank in (0, 1):
        on = int(not off and address // ROM_ROWS == bank)
        pins.word(f"at{bank}", address % ROM_ROWS, 8, inverse=f"ac{bank}", on=on)
        t.drive(f"dis{bank}", 1 - on)
        t.drive(f"en{bank}", on)


def test_rom_banks():
    check_rom()


def check_rom(parts=Schematic):
    """Every word of two full banks, in program order and in random order, and switched off."""
    r = random_bits(7)
    rom = [r.getrandbits(32) for _ in range(2 * ROM_ROWS - 20)]      # the last rows stay empty
    rom[5], rom[6] = 0xFFFFFFFF, 0
    t = two_banks(rom, parts)
    assert t.inject(bank_known()) == 0
    content = rom + [0] * 20
    order = list(range(2 * ROM_ROWS)) + r.choices(range(2 * ROM_ROWS), k=1000)
    slowest = 0
    for i, address in enumerate(order):
        off = i > 2 * ROM_ROWS and r.random() < 0.05
        read_banks(t, address, off)
        slowest = max(slowest, t.settle())
        assert t.word("out[%d]", 32) == (0 if off else content[address]), address
    assert not t.problems(), t.problems()
    print(f"\nROM: slowest read {slowest} ps")


def test_rom_masks_agree_with_general_method():
    r = random_bits(8)
    t = two_banks([r.getrandbits(32) for _ in range(2 * ROM_ROWS)])
    order = [r.randrange(2 * ROM_ROWS) for _ in range(12)]

    def steps(t):
        logs = []
        for address in order:
            read_banks(t, address)
            t.settle()
            logs.append(t.events())
        return logs
    both_ways(t, bank_known(), steps)


def test_register_file():
    """15 registers of 32 bits with two read ports, as one array of REGBIT cells."""
    b, n = Bench(), 15
    for k in range(32):
        b.cell("INV", f"n{k}", f"w[{k}]", f"nw[{k}]")
        b.cell("INV4", f"d{k}", f"nw[{k}]", f"W[{k}]")
        b.cell("INV4", f"dn{k}", f"w[{k}]", f"WN[{k}]")
        for port in "AB":
            b.cell("LOAD", f"load{port}{k}", f"B{port}[{k}]")
            b.cell("INV", f"read{port}{k}", f"B{port}[{k}]", f"{port.lower()}[{k}]")
        for x in range(n):
            b.cell("REGBIT", f"x{x + 1}[{k}]", f"WL[{x}]", f"RA[{x}]", f"RB[{x}]", f"W[{k}]", f"WN[{k}]", f"BA[{k}]", f"BB[{k}]")
    t, r = b.engine(), random_bits(9)
    regs = [r.getrandbits(32) for _ in range(n)]
    known = {f"x{x + 1}[{k}].q": (regs[x] >> k) & 1 for x in range(n) for k in range(32)}
    known.update({f"{p}[{x}]": 0 for p in ("WL", "RA", "RB") for x in range(n)})
    known.update({f"w[{k}]": 0 for k in range(32)})
    assert t.inject(known) == 0
    pins = Pins(t)
    for _ in range(1000):
        rs1, rs2, rd, data = r.randrange(n + 1), r.randrange(n + 1), r.randrange(n + 1), r.getrandbits(32)
        # Number 15 stands for x0: no line is selected and zero is read.
        pins.select("RA", rs1 if rs1 < n else None, n)
        pins.select("RB", rs2 if rs2 < n else None, n)
        pins.word("w", data, 32)
        t.settle()
        assert t.word("a[%d]", 32) == (regs[rs1] if rs1 < n else 0)
        assert t.word("b[%d]", 32) == (regs[rs2] if rs2 < n else 0)
        pins.select("WL", rd if rd < n else None, n)
        t.settle()
        if rd < n:
            regs[rd] = data
        pins.select("WL", None, n)
        t.settle()
    for x in range(n):
        assert t.word(f"x{x + 1}[%d].q", 32) == regs[x]
    assert not t.problems(), t.problems()
