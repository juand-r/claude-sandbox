"""The units that decide and count: decoder, program counter, timer, tone, keys.

Each function builds one unit of docs/ARCHITECTURE.md, section 3. The numbers of
opcodes and function codes are those of the RISC-V unprivileged specification,
chapter "RV32/64G Instruction Set Listings".
"""
from types import SimpleNamespace

from datapath import WORD, every, plus_one
from netlist import Bus, codes

# Where each kind of instruction stands in the base opcode map of the
# specification: row = bits 6 and 5 of the instruction, column = bits 4 to 2.
OPCODE_MAP = {
    "lui": (1, 5, "an instruction that loads the upper 20 bits of a number (lui)"),
    "auipc": (0, 5, "an instruction that adds the upper 20 bits of a number to the program counter (auipc)"),
    "jal": (3, 3, "a jump by a distance (jal)"),
    "jalr": (3, 1, "a jump to an address in a register (jalr)"),
    "branch": (3, 0, "a branch: a jump that depends on a comparison"),
    "load": (0, 0, "an instruction that reads memory"),
    "store": (1, 0, "an instruction that writes memory"),
    "opimm": (0, 4, "arithmetic with a register and a number"),
    "op": (1, 4, "arithmetic with two registers"),
    "fence": (0, 3, "fence, which does nothing on this machine"),
    "system": (3, 4, "an instruction that stops the machine or puts it to sleep"),
}


def decoder(c, ir):
    """Everything that depends on the instruction alone. The signals `go`,
    `regwrite` and `memwrite` are only declared here; control() makes them."""
    u = c.unit("decode", "Instruction decoder",
               "Reads the instruction and switches on the parts that have to act on it. "
               "It also stops the machine when an instruction or an address makes no sense.")
    d = SimpleNamespace(u=u)
    d.go = u.wire("go", "high when the instruction is carried out in this cycle: nothing is wrong and the machine is not asleep, stopped or in reset")
    d.regwrite = u.wire("regwrite", "high when the answer goes into a register at the end of the cycle")
    d.memwrite = u.wire("memwrite", "high when the instruction writes memory in this cycle")

    ir_n = u.make("INV", ".ir_n", "opposite of some bits of the instruction", every(ir, (2, 3, 4, 5, 6, 12, 13, 14)), bit=-1)
    row = u.make("NOR2", ".row", "row of the instruction in the table of all kinds of instructions",
                 *codes(ir_n.part(5, 6), ir.part(5, 6), (0, 1, 3)), bit=-1)
    column = u.make("NOR3", ".column", "column of the instruction in the table of all kinds of instructions",
                    *codes(ir_n.part(2, 4), ir.part(2, 4), (0, 1, 3, 4, 5)), bit=-1)
    for kind, (r, k, what) in OPCODE_MAP.items():
        setattr(d, "is_" + kind, u.make("AND2", ".is_" + kind, "high for " + what, row[r], column[k]))
    u.alias("memread", d.is_load, "high when the instruction reads memory")

    # Three bits, funct3, tell apart the instructions of one kind.
    d.funct3, d.funct3_n = ir.part(12, 14).moved(-12), ir_n.part(12, 14).moved(-12)
    f = u.make("NOR3", ".funct3", "the function code, bits 12 to 14 of the instruction, which tell apart the instructions of one kind. One line for each value",
               *codes(d.funct3_n, d.funct3, range(8)), bit=-1)
    asks_shift = u.make("OR2", ".asks_shift", "high when the function code asks for a shift, provided that the instruction is arithmetic", f[1], f[5])
    asks_less = u.make("OR2", ".asks_less", "high when the function code asks for a comparison, provided that the instruction is arithmetic", f[2], f[3])
    d.is_byte = u.make("NOR2", ".is_byte", "high when a load or store moves one byte", ir[12], ir[13])
    d.byte_n = u.make("INV", ".byte_n", "opposite of decode.is_byte", d.is_byte)
    d.is_word, d.word_n = ir[13], ir_n[13]

    # Which answer is wanted.
    alu_n = u.make("NOR2", ".arithmetic_n", "low for arithmetic", d.is_op, d.is_opimm)
    alu = u.make("INV", ".arithmetic", "high for arithmetic", alu_n)
    d.lui_n = u.make("INV", ".lui_n", "opposite of decode.is_lui", d.is_lui)
    less_n = u.make("NAND2", ".less_n", "low when the answer is that of a comparison", alu, asks_less)
    d.use_less = u.make("INV", ".use_less", "high when the answer is that of a comparison", less_n)
    d.use_sum = u.make("NAND2", ".use_sum", "high when the answer is the sum or the difference",
                       u.make("NAND2", ".add_n", "low for an addition or subtraction", alu, f[0]), d.lui_n)
    d.use_shift = u.make("AND2", ".use_shift", "high when the answer is the moved number", alu, asks_shift)
    d.use_xor = u.make("AND2", ".use_xor", "high when the answer is the exclusive or", alu, f[4])
    d.use_or = u.make("AND2", ".use_or", "high when the answer is the bitwise or", alu, f[6])
    d.use_and = u.make("AND2", ".use_and", "high when the answer is the bitwise and", alu, f[7])
    d.link_n = u.make("NOR2", ".link_n", "low for a jump", d.is_jal, d.is_jalr)
    d.use_link = u.make("INV", ".use_link", "high for a jump: the address of the next instruction is kept in a register, as the way back", d.link_n)

    # What goes into the adder.
    d.use_imm = u.make("NOR2", ".use_imm", "high when the second number comes from the instruction", d.is_op, d.is_branch)
    d.subtract = u.make("NAND3", ".subtract", "high when the adder has to subtract: for a difference and for every comparison",
                        u.make("INV", ".branch_n", "opposite of decode.is_branch", d.is_branch), less_n,
                        u.make("NAND3", ".sub_n", "low for a subtraction of two registers", d.is_op, f[0], ir[30]))

    # Which register numbers mean something.
    no_place = u.make("NOR2", ".no_branch_store", "high when the instruction is neither a branch nor a store", d.is_branch, d.is_store)
    no_system = u.make("NOR2", ".no_fence_system", "high when the instruction is neither fence nor a system instruction", d.is_fence, d.is_system)
    no_upper = u.make("NOR3", ".no_upper", "high when the instruction is none of lui, auipc and jal", d.is_lui, d.is_auipc, d.is_jal)
    d.writes = u.make("AND2", ".writes", "high when this kind of instruction writes a register", no_place, no_system)
    reads_a = u.make("AND2", ".reads_a", "high when this kind of instruction uses the first register", no_upper, no_system)
    reads_b = u.make("NAND2", ".reads_b", "high when this kind of instruction uses the second register", no_place,
                     u.make("INV", ".op_n", "opposite of decode.is_op", d.is_op))

    # Is the instruction one of ours? Every wire ending in _ok is high when one
    # particular thing is in order.
    known_ok = u.make("NAND4", ".known_ok", "high when the instruction is of a known kind", no_place, no_system, no_upper,
                      u.make("AND2", ".no_arithmetic_load", "high when the instruction is no arithmetic, no load and no jump to a register", alu_n,
                             u.make("NOR2", ".no_load_jalr", "high when the instruction is neither a load nor a jump to a register", d.is_load, d.is_jalr)))
    code_ok = u.make("AOI22", ".code_ok", "high unless a branch, a fence or a jump to a register has a function code that does not exist",
                     u.make("OR2", ".jalr_fence", "high for instructions that have only one valid function code", d.is_jalr, d.is_fence),
                     u.make("INV", ".funct3_some", "high when the function code, bits 12 to 14 of the instruction, is not zero", f[0]), d.is_branch, asks_less)
    size_ok = u.make("AOI22", ".size_ok", "high unless a load or store asks for something other than 1, 2 or 4 bytes", d.is_load,
                     u.make("NOR2", ".load_size_bad", "high when the function code is not one of a load", ir_n[13],
                            u.make("NOR2", ".signed_even", "high when bits 12 and 14 of the instruction are zero", ir[12], ir[14])),
                     d.is_store,
                     u.make("NAND2", ".store_size_bad", "high when the function code is not one of a store", ir_n[14],
                            u.make("NAND2", ".size3_n", "low when bits 12 and 13 of the instruction are one", ir[12], ir[13])))
    # funct7, the leftmost seven bits: zero, or only bit 30 set for sub, sra, srai.
    left_a = u.make("NOR3", ".left_a", "high when bits 27, 29 and 31 of the instruction are zero", ir[27], ir[29], ir[31])
    left_b = u.make("NOR3", ".left_b", "high when bits 25, 26 and 28 of the instruction are zero", ir[25], ir[26], ir[28])
    left = u.make("AND2", ".left_zero", "high when the leftmost seven bits of the instruction are zero, bit 30 aside", left_a, left_b)
    shift_ok = u.make("NAND3", ".shift_ok", "high unless a shift by a number has wrong bits on the left", d.is_opimm, asks_shift,
                      u.make("NAND2", ".shift_code_bad", "high when the leftmost seven bits do not suit a shift", left,
                             u.make("NAND2", ".left_shift30_n", "low when bit 30 is set in a move to the left", ir[30], f[1])))
    op_ok = u.make("NAND2", ".op_ok", "high unless arithmetic with two registers has wrong bits on the left", d.is_op,
                   u.make("NAND2", ".op_code_bad", "high when the leftmost seven bits do not suit the arithmetic", left,
                          u.make("NAND2", ".other30_n", "low when bit 30 is set where it means nothing", ir[30],
                                 u.make("NOR2", ".no_twin", "high when the function code stands for one operation only", f[0], f[5]))))
    # The three system instructions are fixed words. All have these bits zero.
    zeros = u.make("NOR3", ".zeros", "high when three bits are zero that must be zero in a system instruction",
                   *[Bus(enumerate(ir[i] for i in bits)) for bits in ((24, 19, 16, 11, 9), (25, 21, 17, 15, 8), (26, 23, 18, 10, 7))], bit=-1)
    system_n = u.make("NAND2", ".system_n", "low for a system instruction in which every bit is zero that must be zero", d.is_system,
                      u.make("NOR2", ".zero", "high when all bits are zero that must be zero in a system instruction",
                             u.make("NAND4", ".zero1_n", "low when the first half of the bits are zero that must be zero in a system instruction", zeros[0], zeros[1], zeros[2], left_a),
                             u.make("NAND4", ".zero2_n", "low when the second half of the bits are zero that must be zero in a system instruction", zeros[3], zeros[4], f[0],
                                    u.make("INV", ".bit30_n", "high when bit 30 of the instruction is zero", ir[30]))))
    d.is_wfi = u.make("NOR2", ".is_wfi", "high for the instruction that sleeps until the next tick (wfi)", system_n,
                      u.make("NAND3", ".sleep_code_n", "low when bits 20, 22 and 28 of the instruction are one", ir[20], ir[22], ir[28]))
    d.is_stop = u.make("NOR3", ".is_stop", "high for the instructions that stop the machine (ecall and ebreak)", system_n, ir[22], ir[28])
    system_ok = u.make("NAND2", ".system_ok", "high unless it is a system instruction that this machine does not have", d.is_system,
                       u.make("NOR2", ".no_wfi_stop", "high when the instruction neither sleeps nor stops", d.is_wfi, d.is_stop))
    # Register numbers have 5 bits, but there are only 16 registers.
    numbers_ok = u.make("AOI22", ".numbers_ok", "high unless the first register, or the one to write, has a number above 15",
                        d.writes, ir[11], reads_a, ir[19])
    number_b_ok = u.make("NAND2", ".number_b_ok", "high unless the second register has a number above 15", reads_b, ir[24])
    d.legal = u.make("NOR3", ".legal", "high when the instruction is one that this machine has",
                     u.make("NAND4", ".illegal1", "high when the function code does not suit the kind of instruction", code_ok, size_ok, shift_ok, op_ok),
                     u.make("NAND4", ".illegal2", "high when the kind, a register number or a system instruction is unknown",
                            known_ok, system_ok, numbers_ok, number_b_ok),
                     u.make("NAND2", ".illegal3", "high when the lowest two bits are not both one, as they are in all 32 bit instructions", ir[0], ir[1]))
    return d


def control(d, clk, reset, pc, tick, taken, address1, imm1, access_ok):
    """Decides whether the instruction is carried out, and stops the machine."""
    u = d.u
    halted, halted_n = u.state("halted", None, "high when the machine has stopped")
    fault, fault_n = u.state("fault", None, "high when it has stopped because something was wrong")
    zero = u.make("NOR3", ".pc_zero", "high when three neighbouring upper bits of the program counter are zero",
                  *[every(pc.moved(-k), range(14, 32, 3)) for k in range(3)], bit=-1)
    fetch_ok = u.make("NOR2", ".fetch_ok", "high when the program counter points into the program memory",
                      u.make("NAND3", ".pc_high1", "high when the program counter is too large (bits 14 to 22)", zero[14], zero[17], zero[20]),
                      u.make("NAND3", ".pc_high2", "high when the program counter is too large (bits 23 to 31)", zero[23], zero[26], zero[29]))
    jump_ok = u.make("NAND2", ".jump_ok", "low when the program would jump to the middle of an instruction", taken,
                     u.make("MUX2", ".target1", "bit 1 of the address to jump to. It has to be zero", imm1, address1, d.is_jalr))
    bad = u.make("NAND4", ".bad", "high when something is wrong with this instruction", d.legal, fetch_ok, access_ok, jump_ok)
    stop = u.make("OR2", ".stop", "high when the machine has to stop", bad, d.is_stop)
    stall = u.make("AND2", "stall", "high while the machine sleeps and waits for the next tick", d.is_wfi,
                   u.make("INV", ".tick_n", "opposite of tick", tick))
    u.drive("AND2", d.go, u.make("NOR2", ".awake", "high when the machine is neither stopped nor in reset", reset, halted),
            u.make("NOR2", ".proceed", "high when the instruction neither waits nor stops the machine", stall, stop))
    u.drive("AND2", d.regwrite, d.go, d.writes)
    u.drive("AND2", d.memwrite, d.go, d.is_store)

    ck = u.make("BUF4", ".ck", "clock for the two flip-flops that remember a stop", clk)
    u.drive("DFF", (halted, halted_n), u.make("NOR2", ".halted_in", "what halted becomes at the end of the cycle",
                                              u.make("NOR2", ".running", "high when the machine goes on", halted, stop), reset), ck)
    u.drive("DFF", (fault, fault_n), u.make("NOR2", ".fault_in", "what fault becomes at the end of the cycle",
                                            u.make("NOR2", ".faultless", "high when nothing was wrong so far", fault, bad), reset), ck)
    return halted, fault


def program_counter(c):
    u = c.unit("pc", "Program counter",
               "Holds the address of the instruction that is being carried out. At the end of every cycle it takes the next address: "
               "the one after it, or another one if the program jumps.")
    return u, *u.state("pc", range(2, 32), "address of the instruction that is being carried out")


def next_address(u, clk, reset, pc, pc_n, d, taken, pcplus4, target, address):
    go_n = u.make("INV", ".go_n", "opposite of go", d.go)
    taken_n = u.make("INV", ".taken_n", "opposite of taken", taken)
    bits = range(2, 32)
    # Exactly one of the four is high, and none during reset: then the next
    # address is zero.
    hold = u.make("NOR2", ".hold", "high when the program counter stays as it is", d.go, reset)
    step = u.make("NOR2", ".step", "high when the program goes on with the next instruction", go_n, taken)
    jump = u.make("NOR3", ".jump", "high when the program goes on at the jump target", go_n, taken_n, d.is_jalr)
    call = u.make("AND2", ".jump_register", "high when the program goes on at an address from a register", d.go, d.is_jalr)

    def strong(name, select, what):
        return u.copies(name, what, select, bits)
    nextpc = u.make("NAND2", "nextpc", "address that the program counter takes at the end of the cycle",
                    u.make("AOI22", ".stay_n", "low where the present or the following address is wanted and has a one",
                           pc, strong(".take_same", hold, "high when the program counter stays as it is"),
                           every(pcplus4, bits), strong(".take_step", step, "high when the program goes on with the next instruction")),
                    u.make("AOI22", ".leave_n", "low where the jump target or the address from a register is wanted and has a one",
                           every(target, bits), strong(".take_target", jump, "high when the program goes on at the jump target"),
                           every(address, bits), strong(".take_register", call, "high when the program goes on at an address from a register")))
    u.drive("DFF", (pc, pc_n), nextpc, u.copies(".ck", "clock for the program counter", clk, bits, each=10))


TICK_BIT = 14                  # a tick comes when bits 0 to 13 of the clock counter are all one


def timer(c, clk, reset):
    u = c.unit("timer", "Clock counter",
               "Counts clock cycles. Every 16384th cycle, 64 times a second, gives a tick that wakes the machine when it sleeps.")
    time, time_n = u.state("time", WORD, "number of clock cycles since the last reset")
    more, carry = plus_one(u, ".more", "clock counter plus one", time, time_n)
    following = u.make("AND2", ".in", "what the clock counter takes at the end of the cycle", more,
                       u.copies(".run", "low during a reset", reset, WORD, kind="INV4"))
    u.drive("DFF", (time, time_n), following, u.copies(".ck", "clock for the clock counter", clk, WORD, each=11))
    return time, u.alias("tick", carry[TICK_BIT], "high in every 16384th cycle, when the lower 14 bits of the clock counter are all one")


def tone_generator(c, clk, reset, number, write):
    u = c.unit("tone", "Tone generator",
               "Makes the sound: a counter runs down to zero, flips the speaker line and starts again. The higher it starts, the lower the tone.")
    bits = range(16)
    period, period_n = u.state("tone_p", bits, "where the tone counter starts: half a period of the tone, minus one. Zero is silence")
    count, count_n = u.state("tone_c", bits, "tone counter: clock cycles until the speaker line may flip")
    spk, spk_n = u.state("spk", None, "speaker line")

    some = u.wires(".some", range(2, 17), "high when any bit to the right is one: then subtracting one leaves this bit alone", known={1: count[0]})
    u.drive("OR2", some.part(2, 16), count.moved(1), some.moved(1), row=-1)
    less = u.wires(".less", range(1, 16), "tone counter minus one", known={0: count_n[0]})
    u.drive("XNOR2", less.part(1, 15), count.part(1, 15), some.part(1, 15))
    reset_n = u.make("INV", ".reset_n", "low during a reset", reset)
    down = u.make("AND2", ".down", "high while the tone counter is not yet zero", some[16], reset_n)
    start = u.make("NOR2", ".start", "high when the tone counter starts again", some[16], reset)
    count_in = u.make("INV", ".count_in", "what the tone counter takes at the end of the cycle",
                      u.make("AOI22", ".count_in_n", "opposite of tone.count_in", less,
                             u.copies(".take_less", "high while the tone counter is not yet zero", down, bits),
                             period, u.copies(".take_period", "high when the tone counter starts again", start, bits)))
    period_in = u.make("INV", ".period_in", "what the tone register takes at the end of the cycle",
                       u.make("AOI22", ".period_in_n", "opposite of tone.period_in",
                              number.part(0, 15), u.copies(".take_new", "high when the program sets a new tone", write, bits),
                              period, u.copies(".take_old", "high when the tone stays as it is",
                                               u.make("NOR2", ".keep", "high when the tone stays as it is", write, reset), bits)))

    pair = u.make("NOR2", ".pair", "high when two neighbouring bits of the tone register are zero",
                  every(period, range(0, 16, 2)), every(period.moved(-1), range(0, 16, 2)))
    eight_n = u.make("NAND4", ".eight_n", "low when eight bits of the tone register are zero",
                     *[every(pair.moved(-k), (0, 8)) for k in (0, 2, 4, 6)])
    sound = u.make("OR2", ".sound", "high when the tone register asks for a sound", eight_n[0], eight_n[8])
    spk_in = u.make("INV", ".spk_in", "what the speaker line becomes at the end of the cycle",
                    u.make("AOI22", ".spk_in_n", "opposite of tone.spk_in", spk, down,
                           u.make("AND2", ".flipped", "the speaker line after a flip. It stays low when there is no sound", spk_n, sound), start))
    ck = u.copies(".ck", "clock for the tone generator", clk, range(33), each=11)
    u.drive("DFF", (period, period_n), period_in, ck.part(0, 15))
    u.drive("DFF", (count, count_n), count_in, ck.part(16, 31).moved(-16))
    u.drive("DFF", (spk, spk_n), spk_in, ck[32])
    return period, spk


def key_inputs(c, clk, reset, key):
    u = c.unit("keys", "Keys",
               "Every key goes through two flip-flops, one after the other. So the program sees a clean one or zero, "
               "even if the key moves at an awkward moment.")
    run = u.make("INV4", ".run", "low during a reset", reset)
    ck = u.make("BUF4", ".ck", "clock for the keys", clk)
    first, _ = u.make("DFF", "k1", "keys as they were at the end of the last cycle", u.make("AND2", ".in1", "keys, or zero during a reset", key, run), ck)
    second, _ = u.make("DFF", "k2", "keys as the program sees them, two cycles late", u.make("AND2", ".in2", "keys one cycle later, or zero during a reset", first, run), ck)
    return second
