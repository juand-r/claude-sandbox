"""Random test cases for the gate-level engine.

    python tests/hw/programs.py OUT.json SEED PROGRAMS FUZZES CYCLES      writes cases for lockstep.mjs

A case is a dict:
    name
    rom, tables       words (the rest of the memory is zero)
    cycles            how many clock cycles to run
    events            [[cycle, change], ...] in order; a change is applied before the
                      cycle and may contain
                        reset: 0 or 1       the reset pad
                        keys: bits          the key pads
                        state: {...}        values forced into pc, time, tone_p, tone_c,
                                            spk, k1, k2, halted, fault, regs (16 words)

There are five kinds. A program is a sequence of instructions that mostly makes
sense: pointers into every memory, loops, jumps, sleep, and now and then a fault.
A fuzz case runs 4096 unrelated instructions; before each one the whole state is
replaced by a random one that suits the instruction, or nearly so. The next two do
the same, but leave nothing to luck: the flips are all instructions that differ from
a proper one in one or two bits, the accesses are all loads and stores at the ends of
every memory and at every address that differs from these in one bit. The sleeper only
sleeps, while everything around it changes. It is for the short cut in g_run.

Encodings: RISC-V unprivileged specification, chapter "RV32/64G Instruction Set
Listings"; wfi from the privileged specification.
"""
import json
import random
import sys

RAM, TABLES, DEVICES = 0x20000, 0x10000, 0x40000
RAM_BYTES, TABLE_BYTES, ROM_WORDS, TABLE_WORDS = 6144, 2048, 4096, 512
DEVICE_BYTES = 16              # three words of devices, and the fourth address after them, where there is none
ECALL, EBREAK, WFI = 0x00000073, 0x00100073, 0x10500073
MASK = 0xFFFFFFFF

BRANCHES = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}
LOADS = {"lb": 0, "lh": 1, "lw": 2, "lbu": 4, "lhu": 5}
STORES = {"sb": 0, "sh": 1, "sw": 2}
SIZE = {"lb": 1, "lbu": 1, "sb": 1, "lh": 2, "lhu": 2, "sh": 2, "lw": 4, "sw": 4}
OP_IMM = {"addi": 0, "slti": 2, "sltiu": 3, "xori": 4, "ori": 6, "andi": 7}
SHIFT_IMM = {"slli": (1, 0), "srli": (5, 0), "srai": (5, 0x20)}
OP = {"add": (0, 0), "sub": (0, 0x20), "sll": (1, 0), "slt": (2, 0), "sltu": (3, 0),
      "xor": (4, 0), "srl": (5, 0), "sra": (5, 0x20), "or": (6, 0), "and": (7, 0)}
KINDS = ["lui", "auipc", "jal", "jalr", *BRANCHES, *LOADS, *STORES, *OP_IMM, *SHIFT_IMM, *OP, "fence", "ecall", "ebreak", "wfi"]


def encode(name, rd=0, rs1=0, rs2=0, imm=0):
    """The instruction word. imm is the number as the assembler takes it, in bytes
    for jumps and branches, and the upper 20 bits for lui and auipc."""
    if name in ("lui", "auipc"):
        return (imm & 0xFFFFF) << 12 | rd << 7 | (0x37 if name == "lui" else 0x17)
    if name == "jal":
        return ((imm >> 20 & 1) << 31 | (imm >> 1 & 0x3FF) << 21 | (imm >> 11 & 1) << 20 | (imm >> 12 & 0xFF) << 12 | rd << 7 | 0x6F)
    if name in BRANCHES:
        return ((imm >> 12 & 1) << 31 | (imm >> 5 & 0x3F) << 25 | rs2 << 20 | rs1 << 15 | BRANCHES[name] << 12
                | (imm >> 1 & 0xF) << 8 | (imm >> 11 & 1) << 7 | 0x63)
    if name in STORES:
        return (imm >> 5 & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | STORES[name] << 12 | (imm & 31) << 7 | 0x23
    if name in SHIFT_IMM:
        funct3, funct7 = SHIFT_IMM[name]
        return funct7 << 25 | (imm & 31) << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | 0x13
    if name in OP:
        funct3, funct7 = OP[name]
        return funct7 << 25 | rs2 << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | 0x33
    if name == "fence":
        return (imm & 0xFFF) << 20 | rs1 << 15 | rd << 7 | 0x0F
    if name in ("ecall", "ebreak", "wfi"):
        return {"ecall": ECALL, "ebreak": EBREAK, "wfi": WFI}[name]
    funct3, opcode = (0, 0x67) if name == "jalr" else (LOADS[name], 0x03) if name in LOADS else (OP_IMM[name], 0x13)
    return (imm & 0xFFF) << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | opcode


def kind_of(word):
    """The name of an instruction word. The register numbers are not looked at."""
    for name in KINDS:
        mask = MASK if name in ("ecall", "ebreak", "wfi") else 0x7F if name in ("lui", "auipc", "jal") else 0xFE00707F if name in OP or name in SHIFT_IMM else 0x707F
        if (word ^ encode(name)) & mask == 0:
            return name
    raise ValueError(f"0x{word:08x} is no instruction")


def signed(rng, bits):
    return rng.randrange(-1 << bits - 1, 1 << bits - 1)


def random_instruction(rng, name=None):
    """A legal instruction with random fields: (word, name, rs1, rs2, imm)."""
    name = name or rng.choice(KINDS)
    rd, rs1, rs2 = rng.randrange(16), rng.randrange(16), rng.randrange(16)
    imm = signed(rng, 12)
    if name in ("lui", "auipc"):
        imm = rng.getrandbits(20)
    elif name == "jal":
        imm = signed(rng, 20) * 2 & (~3 if rng.random() < 0.8 else ~1)
    elif name in BRANCHES:
        imm = signed(rng, 12) * 2 & (~3 if rng.random() < 0.8 else ~1)
    elif name in SHIFT_IMM:
        imm = rng.randrange(32)
    return encode(name, rd, rs1, rs2, imm), name, rs1, rs2, imm


def random_value(rng):
    """Register contents with a taste for the interesting."""
    return rng.choice([
        lambda: rng.getrandbits(32),
        lambda: rng.getrandbits(32),
        lambda: signed(rng, rng.randrange(2, 32)),
        lambda: rng.choice([0, 1, -1, 0x7FFFFFFF, 0x80000000]),
        lambda: 1 << rng.randrange(32),
        lambda: -1 << rng.randrange(32),
        lambda: rng.choice([RAM, TABLES, DEVICES]) + rng.randrange(-16, 0x2010),
    ])() & MASK


def random_address(rng, size):
    """An address for a load or store, right most of the time."""
    base, length = rng.choice([(RAM, RAM_BYTES), (RAM, RAM_BYTES), (TABLES, TABLE_BYTES), (DEVICES, DEVICE_BYTES)])
    a = base + rng.randrange(length)
    p = rng.random()
    if p < 0.8:
        a &= -size
    elif p < 0.9:              # just outside, or a wrong bit somewhere above
        a = rng.choice([base - rng.randrange(1, 9), base + length + rng.randrange(8), a ^ 1 << rng.randrange(11, 32)])
    return a & MASK


# ------------------------------------------------------------- random programs

# Registers with a purpose in the random programs. The others hold random data.
P_RAM, P_TABLE, P_DEVICE, P_CODE, COUNTER = 1, 2, 3, 4, 5
FREE = [0, *range(6, 16)]


class Program:
    def __init__(self, rng):
        self.rng, self.words = rng, []

    def emit(self, name, rd=0, rs1=0, rs2=0, imm=0):
        self.words.append(encode(name, rd, rs1, rs2, imm))

    def point(self, reg):
        """Set a pointer register to somewhere in its memory."""
        base, length = {P_RAM: (RAM, RAM_BYTES), P_TABLE: (TABLES, TABLE_BYTES), P_DEVICE: (DEVICES, 1)}[reg]
        self.emit("lui", reg, imm=base >> 12)
        offset = self.rng.randrange(length) & ~3
        if offset >= 2048:
            self.emit("lui", COUNTER, imm=offset + 2048 >> 12)
            self.emit("add", reg, reg, COUNTER)
            offset = offset - (offset + 2048 & ~4095)
        self.emit("addi", reg, reg, imm=offset)

    def arithmetic(self):
        rng = self.rng
        for _ in range(rng.randrange(1, 9)):
            name = rng.choice([*OP, *OP, *OP_IMM, *SHIFT_IMM, "lui", "auipc", "fence"])
            imm = rng.randrange(32) if name in SHIFT_IMM else rng.getrandbits(20) if name in ("lui", "auipc") else signed(rng, 12)
            rd = rng.choice(FREE) if name != "fence" else 0
            self.emit(name, rd, rng.randrange(16), rng.randrange(16), imm)

    def memory(self):
        rng = self.rng
        p = rng.random()
        if p < 0.75:
            name = rng.choice([*LOADS, *STORES, *STORES])
            self.emit(name, rng.choice(FREE), P_RAM, rng.randrange(16), rng.randrange(-32, 33) & -SIZE[name])
        elif p < 0.87:
            name = rng.choice([*LOADS])
            self.emit(name, rng.choice(FREE), P_TABLE, 0, rng.randrange(0, 65) & -SIZE[name])
        elif p < 0.95:
            self.emit("lw", rng.choice(FREE), P_DEVICE, 0, rng.choice([0, 4, 8]))
        else:
            self.emit("sw", 0, P_DEVICE, rng.randrange(16), 8)

    def block(self, depth=0):
        rng = self.rng
        p = rng.random()
        if p < 0.40 or depth > 2:
            self.arithmetic()
        elif p < 0.66:
            for _ in range(rng.randrange(1, 5)):
                self.memory()
        elif p < 0.70:
            self.point(rng.choice([P_RAM, P_TABLE, P_DEVICE]))
        elif p < 0.86:                 # a branch over some instructions
            at = len(self.words)
            self.words.append(0)
            self.block(depth + 1)
            a, b = rng.randrange(16), rng.randrange(16)
            self.words[at] = encode(rng.choice([*BRANCHES]), 0, a, a if rng.random() < 0.2 else b, 4 * (len(self.words) - at))
        elif p < 0.91 and depth == 0:  # a loop
            self.emit("addi", COUNTER, 0, 0, rng.randrange(1, 6))
            at = len(self.words)
            self.block(depth + 1)
            self.emit("addi", COUNTER, COUNTER, 0, -1)
            name, rs1, rs2 = rng.choice([("bne", COUNTER, 0), ("blt", 0, COUNTER)])
            self.emit(name, 0, rs1, rs2, 4 * (at - len(self.words)))
        elif p < 0.95:                 # a jump, by distance or by register
            skip = rng.randrange(0, 4)
            if rng.random() < 0.5:
                self.emit("jal", rng.choice(FREE), imm=4 * (skip + 1))
            else:
                self.emit("auipc", P_CODE)
                self.emit("jalr", rng.choice(FREE), P_CODE, 0, 8 + 4 * skip + rng.randrange(2))
            for _ in range(skip):
                self.words.append(rng.getrandbits(32))
        elif p < 0.97:
            self.words.append(WFI)
        else:
            self.arithmetic()

    def fault(self):
        """Something that stops the machine."""
        rng = self.rng
        kind = rng.randrange(7)
        if kind == 0:
            self.words.append(rng.getrandbits(32))
        elif kind == 1:
            self.words.append(random_instruction(rng)[0] ^ 1 << rng.randrange(32))
        elif kind == 2:
            self.emit(rng.choice(["lh", "lw", "sw", "sh"]), 6, P_RAM, 7, rng.choice([1, 3, -1]))
        elif kind == 3:
            self.emit(rng.choice(["sw", "sh", "sb"]), 0, rng.choice([P_TABLE, P_DEVICE]), 7, rng.choice([0, 4]))
        elif kind == 4:
            self.emit(rng.choice([*LOADS, *STORES]), 6, rng.randrange(16), 7, signed(rng, 12))
        elif kind == 5:
            self.emit("jal", 6, imm=rng.choice([2, 6, 0x4000 * rng.randrange(1, 8)]))
        else:
            self.words.append(rng.choice([ECALL, EBREAK]))


def random_program(rng, name, cycles):
    p = Program(rng)
    for reg in (P_RAM, P_TABLE, P_DEVICE):
        p.point(reg)
    size = rng.randrange(20, 400)
    faulty = rng.random() < 0.6
    while len(p.words) < size:
        p.block()
    if faulty:
        p.fault()
    p.emit("jal", 0, imm=-4 * len(p.words))
    # The program stands somewhere in the program memory, with noise around it.
    start = rng.randrange(1, ROM_WORDS - len(p.words))
    rom = [rng.getrandbits(32) if rng.random() < 0.5 else random_instruction(rng)[0] for _ in range(ROM_WORDS)]
    rom[start:start + len(p.words)] = p.words
    rom[0] = encode("jal", 0, imm=4 * start)

    keys = rng.getrandbits(6)
    # A real start with a reset, except that the clock counter then jumps ahead
    # so that a tick is not far.
    events = [[0, {"reset": 1, "keys": keys}], [2, {"reset": 0, "state": {"time": (rng.getrandbits(18) << 14 | rng.randrange(0x3C00, 0x4000)) & MASK}}]]
    for _ in range(rng.randrange(0, 4)):
        events.append([rng.randrange(3, cycles), {"keys": rng.getrandbits(6)}])
    if rng.random() < 0.3:             # a reset in the middle
        at = rng.randrange(10, cycles)
        events += [[at, {"reset": 1}], [at + rng.randrange(1, 4), {"reset": 0}]]
    return {"name": name, "rom": rom, "tables": [rng.getrandbits(32) for _ in range(TABLE_WORDS)], "cycles": cycles,
            "events": sorted(events, key=lambda e: e[0])}


# ---------------------------------------------------------------------- fuzz

def fuzz_state(rng, address, word, name, rs1, rs2, imm):
    """A random state for the instruction `word` at `address`. name, rs1, rs2 and imm
    say what the word was before it was perhaps changed."""
    regs = [0] + [random_value(rng) for _ in range(15)]
    if rs1:
        if name in SIZE and rng.random() < 0.8:
            regs[rs1] = random_address(rng, SIZE[name]) - imm & MASK
        if name == "jalr" and rng.random() < 0.8:
            regs[rs1] = rng.randrange(0x5000) - imm & MASK
        if name in BRANCHES and rng.random() < 0.3:
            regs[rs1] = regs[rs2]
    time = rng.getrandbits(32) | (0x3FFF if rng.random() < 0.15 else 0)
    if rng.random() < 0.05:
        time = (1 << rng.randrange(1, 33)) - 1
    p = rng.random()
    # Also program counters outside the program memory, some of them all ones, so
    # that the carry of pc + 4 runs all the way.
    pc = address if p < 0.96 else address | rng.getrandbits(18) << 14 if p < 0.98 else (1 << rng.randrange(14, 33)) - 4
    # A machine can have halted in two ways: with a fault, or on an ecall or ebreak.
    stopped = int(word in (ECALL, EBREAK) and pc == address and rng.random() < 0.5)
    fault = int(not stopped and rng.random() < 0.03)
    return {"pc": pc,
            "time": time,
            "tone_p": rng.choice([0, rng.getrandbits(16), rng.randrange(4), 1 << rng.randrange(16)]),
            "tone_c": rng.choice([0, rng.getrandbits(16), rng.randrange(4), 1 << rng.randrange(16)]),
            "spk": rng.getrandbits(1), "k1": rng.getrandbits(6), "k2": rng.getrandbits(6),
            "halted": stopped | fault, "fault": fault, "regs": regs}


def one_by_one(rng, name, instructions, p_reset=0.0):
    """A case that runs unrelated instructions, one per cycle, each in a state made for it."""
    rom, events = [], []
    for k, (word, kind, rs1, rs2, imm) in enumerate(instructions):
        rom.append(word)
        events.append([k, {"reset": int(rng.random() < p_reset), "keys": rng.getrandbits(6), "state": fuzz_state(rng, 4 * k, word, kind, rs1, rs2, imm)}])
    return {"name": name, "rom": rom, "tables": [rng.getrandbits(32) for _ in range(TABLE_WORDS)], "cycles": len(rom), "events": events}


def fuzz(rng, name):
    instructions = []
    for _ in range(ROM_WORDS):
        word, *rest = random_instruction(rng)
        p = rng.random()
        if p < 0.15:                   # nearly right
            word ^= 1 << rng.randrange(32)
        elif p < 0.25:
            word = rng.getrandbits(32) | 3
        instructions.append((word, *rest))
    return one_by_one(rng, name, instructions, p_reset=0.03)


def flips(rng, name):
    """Every instruction with every bit and every pair of bits of its word inverted.
    A decoder that forgets to look at one bit cannot pass."""
    masks = [1 << i | 1 << j for i in range(32) for j in range(i + 1)]
    todo = []
    for kind in KINDS:
        for mask in masks:
            word, *rest = random_instruction(rng, kind)
            todo.append((word ^ mask, *rest))
    for start in range(0, len(todo), ROM_WORDS):
        yield one_by_one(rng, f"{name}, part {start // ROM_WORDS}", todo[start:start + ROM_WORDS])


def accesses(rng, name):
    """Every load and store at the first and last word of every memory, at every device,
    and at the words just outside; at each byte of these words, and at every address that
    differs from them in one bit. An address check that forgets one bit cannot pass."""
    words = {DEVICES + 4, DEVICES + 8}
    for base, length in ((TABLES, TABLE_BYTES), (RAM, RAM_BYTES), (DEVICES, DEVICE_BYTES)):
        words |= {base - 4, base, base + length - 4, base + length}
    todo = [(kind, word ^ change) for kind in SIZE for word in sorted(words) for change in (0, 3, *[1 << k for k in range(32)])]
    instructions = []
    for kind, _ in todo:
        rs1 = 0
        while rs1 == 0:                # register 0 cannot hold an address
            word, _, rs1, rs2, imm = random_instruction(rng, kind)
        instructions.append((word, kind, rs1, rs2, imm))
    case = one_by_one(rng, name, instructions)
    for (cycle, change), (_, _, rs1, _, imm), (_, address) in zip(case["events"], instructions, todo):
        change["state"]["regs"][rs1] = address - imm & MASK
        change["state"].update(pc=4 * cycle, halted=0, fault=0)
    return case


def sleeper(rng, name):
    """A machine that only sleeps, beginning at address 0, where a reset puts it too.
    Meanwhile keys, tones, resets and jumps of the clock counter come and go."""
    cycles, events = 5000, []
    for cycle in sorted(rng.sample(range(cycles), 150)):
        events.append([cycle, rng.choice([
            lambda: {"keys": rng.choice([0, rng.getrandbits(6)])},
            lambda: {"reset": int(rng.random() < 0.3)},
            lambda: {"state": {"time": rng.getrandbits(32) | 0x3F00}},
            lambda: {"state": {"tone_p": rng.choice([0, rng.randrange(1, 40), rng.getrandbits(16)]), "tone_c": rng.randrange(100), "spk": rng.getrandbits(1)}},
        ])()])
    return {"name": name, "rom": [WFI, encode("addi", 1, 1, imm=1), encode("jal", 0, imm=-8)], "tables": [], "cycles": cycles, "events": events}


def cases(seed, programs, fuzzes, cycles=600):
    """The same cases for the same arguments. The bit flips, the accesses and the sleeper
    are always among them. The fuzz cases come last."""
    for k in range(programs):
        yield random_program(random.Random(f"program {seed} {k}"), f"program {seed}/{k}", cycles)
    yield from flips(random.Random(f"flips {seed}"), f"flips {seed}")
    yield accesses(random.Random(f"accesses {seed}"), f"accesses {seed}")
    yield sleeper(random.Random(f"sleeper {seed}"), f"sleeper {seed}")
    for k in range(fuzzes):
        yield fuzz(random.Random(f"fuzz {seed} {k}"), f"fuzz {seed}/{k}")


if __name__ == "__main__":
    with open(sys.argv[1], "w") as f:
        json.dump(list(cases(*map(int, sys.argv[2:]))), f)
