"""The units that work on 32 bit words: one row of gates per bit.

Each function builds one unit of docs/ARCHITECTURE.md, section 3, and returns the
nets that other units use. Bit 0 is the lowest bit.
"""
from netlist import Bus, codes

WORD = range(32)


def every(bus, bits):
    """The given bits of a bus, under their old numbers."""
    return Bus({i: bus[i] for i in bits})


# -------------------------------------------------------------------- adding

def add_row(u, total, a, b, carry, last):
    """The gates of an adder for every bit of a and b: two XOR gates for the sum
    and three NAND gates for the carry into the next bit. carry[i] is the carry
    into bit i; all but the lowest are driven here. `last` is the leftmost bit
    whose carry out is used. Returns the half sum and the two halves of the
    carries out."""
    bits = range(min(a), last + 1)
    half = u.make("XOR2", ".half", "sum of the two bits while the carry is not yet counted", a, b)
    u.drive("XOR2", total, half, carry)
    both_n = u.make("NAND2", ".both_n", "low where both bits are one: that always gives a carry", every(a, bits), every(b, bits))
    pass_n = u.make("NAND2", ".pass_n", "low where just one bit is one and a carry comes in: the carry goes on",
                    every(half, bits), every(carry, bits))
    u.drive("NAND2", every(carry, range(min(a) + 1, max(a) + 1)), both_n.moved(1), pass_n.moved(1), row=-1)
    return half, both_n, pass_n


def plus_one(u, name, desc, value, value_n):
    """Adds one at the lowest bit of value. A bit flips when all bits to its right
    are one. The lowest bit always flips: it needs no gate, because its flip-flop
    offers the opposite as a second output. Returns the sum and the carries."""
    low, second, *rest = sorted(value)
    carry = u.wires(".carry", rest, "high when all bits to the right are one: then adding one flips this bit", known={second: value[low]})
    total = u.wires(name, [second, *rest], desc, known={low: value_n[low]})
    upper = value.part(second, max(value))
    u.drive("XOR2", total.part(second, max(value)), upper, carry)
    u.drive("AND2", every(carry, rest), upper.moved(1), carry.moved(1), row=-1)
    return total, carry


def next_in_line(c, pc, pc_n):
    u = c.unit("pcinc", "Next in line",
               "Adds 4 to the program counter. An instruction takes 4 bytes, so this is the address of the next one.")
    # The program counter has no bits 0 and 1, so adding one at its lowest bit adds 4.
    pcplus4, _ = plus_one(u, "pcplus4", "address of the next instruction in line", pc, pc_n)
    return pcplus4


def jump_target(c, pc, imm):
    u = c.unit("target", "Jump target",
               "Adds the number inside the instruction to the program counter. The sum is the place where a jump or a branch goes.")
    # The program counter has no bits 0 and 1, so there the sum is the number itself.
    target = u.wires("target", range(2, 32), "program counter plus the number in the instruction", known={0: imm[0], 1: imm[1]})
    u.drive("XOR2", target[2], pc[2], imm[2], bit=2)
    first = u.make("AND2", ".first_carry", "carry out of the lowest bit of the sum", pc[2], imm[2], bit=2)
    carry = u.wires(".carry", range(4, 32), "carry into each bit from the bit to its right", known={3: first})
    add_row(u, target.part(3, 31), pc.part(3, 31), imm.part(3, 31), carry, last=30)
    return target


def adder(c, a, b, subtract):
    u = c.unit("adder", "Adder",
               "Adds two numbers bit by bit, the way you do on paper: each column hands its carry to the next. "
               "To subtract, it takes the second number with every bit flipped and puts a carry in at the right end.")
    total = u.wires("sum", WORD, "sum of the two numbers, or their difference")
    carry = u.wires(".carry", range(1, 32), "carry into each bit from the bit to its right", known={0: subtract})
    half, both_n, pass_n = add_row(u, total, a, b, carry, last=31)
    carry_out = u.make("NAND2", ".carry_out", "carry out of the leftmost bit", both_n[31], pass_n[31], bit=31)
    return total, half[31], carry_out


# ------------------------------------------------------------------ operands

def immediate(c, ir, d):
    u = c.unit("imm", "Number from the instruction",
               "Many instructions carry a number with them, with its bits scattered over the instruction word. "
               "This unit collects the bits and puts them in order.")
    upper = u.make("OR2", ".upper", "high when the instruction carries the upper 20 bits of a number", d.is_lui, d.is_auipc)
    upper_n = u.make("INV", ".upper_n", "opposite of imm.upper", upper)
    middle = u.make("OR2", ".middle", "high when the instruction contains bits 12 to 19 of the number", upper, d.is_jal)
    split = u.make("OR2", ".split", "high when bits 1 to 4 of the number stand on the right, where other instructions name the register to write",
                   d.is_store, d.is_branch)
    whole = u.make("NOR2", ".whole", "high when bits 1 to 4 of the number stand right next to bits 5 to 10", split, upper)
    lowest = u.make("NOR2", ".lowest", "high when bit 0 of the number stands next to bits 1 to 4. Jumps and branches have no bit 0", split, middle)
    small = u.make("NOR3", ".small", "high for a number of 12 bits, where bit 11 is the sign", upper, d.is_jal, d.is_branch)
    sign = u.copies(".sign", "the leftmost bit of the instruction. It is the sign of the number and fills all bits the number does not reach",
                    ir[31], range(11, 32))

    imm = u.wires("imm", range(31), "the number that the instruction carries", known={31: sign[31]})
    u.drive("MUX2", imm.part(20, 30), sign, ir, u.copies(".take_top", "high when bits 20 to 30 come from the instruction, low when they repeat the sign",
                                                         upper, range(20, 31)))
    u.drive("MUX2", imm.part(12, 19), sign, ir, u.copies(".take_middle", "high when bits 12 to 19 come from the instruction, low when they repeat the sign",
                                                         middle, range(12, 20)))
    u.drive("NAND3", imm[11],
            u.make("NAND2", ".sign11_n", "low when bit 11 of the number is one and comes from the sign", sign[11], small, bit=11),
            u.make("NAND2", ".branch11_n", "low when bit 11 of the number is one and comes from its place in a branch", ir[7], d.is_branch, bit=11),
            u.make("NAND2", ".jump11_n", "low when bit 11 of the number is one and comes from its place in a jump", ir[20], d.is_jal, bit=11), bit=11)
    u.drive("AND2", imm.part(5, 10), ir.moved(-20), upper_n)
    right_n = u.make("AOI22", ".right_n", "opposite of bits 0 to 4 of the number",
                     ir.part(20, 24).moved(-20), Bus({0: lowest, **{i: whole for i in range(1, 5)}}),
                     ir.part(7, 11).moved(-7), Bus({0: d.is_store, **{i: split for i in range(1, 5)}}))
    u.drive("INV", imm.part(0, 4), right_n)
    return imm


def registers(c, clk, ir, d, result, regwrite):
    u = c.unit("regs", "Registers",
               "Fifteen numbers of 32 bits that the processor has at hand: in every cycle it reads two of them and can change one. "
               "A sixteenth, register 0, has no cells and always reads as zero.")
    numbers = range(1, 16)
    line_a = u.shared(".line_a", WORD, "read lines for the first number. The chosen register pulls a line low where it holds a one")
    line_b = u.shared(".line_b", WORD, "read lines for the second number. The chosen register pulls a line low where it holds a one")

    def read_select(port, which, number):
        number_n = u.make("INV", f".{port}_n", f"opposite of the number of the {which} register to read", number, bit=-1)
        chosen_n = u.make("NAND4", f".read_{port}_n", f"low for the {which} register to read", *codes(number, number_n, numbers), bit=-1)
        return u.make("INV4", f".read_{port}", f"high for the {which} register to read", chosen_n, bit=-1)

    # Loading a number (lui) is adding it to register 0.
    read_a = read_select("a", "first", u.make("AND2", ".a", "number of the first register to read. It is 0 when the instruction just loads a number",
                                              ir.part(15, 18).moved(-15), d.lui_n, bit=-1))
    read_b = read_select("b", "second", u.alias(".b", ir.part(20, 23).moved(-20), "number of the second register to read"))

    # Writing. The latches are open while the clock is low and take the result,
    # the register number and the permission to write. When the clock goes high
    # they close, and the word line of the register opens. They must not open
    # again before that word line has closed, so they wait for a late copy of the
    # clock.
    ck = u.make("BUF4", ".ck", "clock for the registers", clk)
    late = ck
    for k in range(1, 4):
        late = u.make("BUF4", f".late{k}", "clock for the registers, a little later", late)
    opened = u.copies(".open", "high while the write latches are open",
                      u.make("NOR2", ".both_low", "high when the clock has been low for a moment. By then the register that was written has closed", ck, late), range(32 + 4 + 1))
    data, data_n = u.make("LAT", ".data", "the number to write, held while the clock is high", result, opened.part(0, 31))
    rd, rd_n = u.make("LAT", ".number", "number of the register to write, held while the clock is high",
                      ir.part(7, 10).moved(-7), opened.part(32, 35).moved(-32), bit=-1)
    allowed, _ = u.make("LAT", ".allowed", "high when the instruction writes a register, held while the clock is high", regwrite, opened[36])
    shut = u.make("BUF4", ".shut", "low while a register may be written",
                  u.make("NAND2", ".shut_early", "low while a register may be written. regs.shut is a stronger copy", ck, allowed))
    other = u.make("NAND4", ".write_n", "low for the register to write", *codes(rd, rd_n, numbers), bit=-1)
    write = u.make("BUF4", ".write", "word lines. A register takes the new number while its line is high",
                   u.make("NOR2", ".write_early", "word lines of the registers, still weak. regs.write are the strong copies", other, shut, bit=-1), bit=-1)
    new = u.make("INV4", ".new", "bit lines that carry the new number to all registers", data_n)
    new_n = u.make("INV4", ".new_n", "bit lines that carry the opposite of the new number", data)

    for r in numbers:
        for i in WORD:
            u.place("REGBIT", f".x{r}[{i}]", [write[r], read_a[r], read_b[r], new[i], new_n[i], line_a[i], line_b[i]], i)
    return (u.make("INV", "rs1", "first number to work with: what is in the register that the instruction names first", line_a),
            u.make("INV", "rs2", "what is in the register that the instruction names second", line_b))


def second_operand(c, rs2, imm, d):
    u = c.unit("opsel", "Second number",
               "Chooses the second number to work with: a register, or the number from the instruction. "
               "The adder gets it with every bit flipped when it has to subtract or compare.")
    opb = u.make("MUX2", "opb", "second number to work with", rs2, imm,
                 u.copies(".take_imm", "high when the second number comes from the instruction", d.use_imm, WORD))
    addend = u.make("XOR2", ".addend", "second number as the adder gets it", opb,
                    u.copies(".flip", "high when the adder has to subtract or compare: every bit is flipped", d.subtract, WORD))
    return opb, addend


# ------------------------------------------------------------------- answers

def comparison(c, difference, signs_equal, carry_out, funct3, d):
    u = c.unit("compare", "Comparison",
               "Looks at the difference of the two numbers: if all its bits are zero they are equal, and the last carry and the signs "
               "tell which one is less. This also decides whether a branch is taken.")
    pair = u.make("NOR2", ".pair", "high when two neighbouring bits of the difference are zero",
                  every(difference, range(0, 32, 2)), every(difference.moved(-1), range(0, 32, 2)))
    eight_n = u.make("NAND4", ".eight_n", "low when eight bits of the difference are zero",
                     *[every(pair.moved(-k), range(0, 32, 8)) for k in (0, 2, 4, 6)])
    sixteen = u.make("NOR2", ".sixteen", "high when sixteen bits of the difference are zero",
                     every(eight_n, (0, 16)), every(eight_n.moved(-8), (0, 16)))
    equal = u.make("AND2", ".equal", "high when the two numbers are equal", sixteen[0], sixteen[16])
    # For numbers without a sign, a - b leaves no carry when a is less than b. For
    # numbers with a sign it is the other way round if the signs differ.
    unsigned = u.make("MUX2", ".unsigned", "high when the numbers are taken without a sign", funct3[0], funct3[1], d.is_branch)
    direct = u.make("OR2", ".direct", "high when no carry means less, low when it is the other way round", signs_equal, unsigned)
    less = u.make("XOR2", ".less", "high when the first number is less than the second", carry_out, direct)
    holds = u.make("MUX2", ".holds", "high when the numbers are equal, or when the first is less, whichever the branch asks about", equal, less, funct3[2])
    condition = u.make("XOR2", ".condition", "high when the condition of the branch is true", holds, funct3[0])
    taken = u.make("NAND2", "taken", "high when the program goes on somewhere else: a jump, or a branch whose condition is true",
                   u.make("NAND2", ".branch_n", "low when a branch is taken", d.is_branch, condition), d.link_n)
    return less, taken


def bit_logic(c, a, b):
    u = c.unit("logic", "Bitwise logic",
               "Combines the two numbers bit by bit, in three ways at once: and, or, exclusive or.")
    return (u.make("AND2", ".and", "one where both numbers have a one", a, b),
            u.make("OR2", ".or", "one where at least one of the numbers has a one", a, b),
            u.make("XOR2", ".xor", "one where exactly one of the numbers has a one", a, b))


def shifter(c, number, distance, left, arithmetic):
    u = c.unit("shifter", "Shifter",
               "Moves all bits of a number to the left or to the right. Five rows of switches turn the word around by "
               "1, 2, 4, 8 and 16 places, and a mask blanks the bits that came in again at the other end.")
    # The word is always turned to the right. To move n places to the left it is
    # turned by 32 - n, which is n with its bits flipped above the lowest one.
    some = u.wires(".some", range(2, 6), "high when any lower bit of the distance is one", known={1: distance[0]})
    u.drive("OR2", some.part(2, 5), some.moved(1), distance.moved(1), bit=-1)
    change = u.make("AND2", ".change", "high where a bit of the distance is flipped because the move goes left", some, left, bit=-1)
    turn = u.wires(".turn", range(1, 5), "distance to turn the word to the right", known={0: distance[0]})
    u.drive("XOR2", turn.part(1, 4), distance, change, bit=-1)

    word, inside = number, Bus()
    for k in range(5):
        step = 2 ** k
        word = u.make("MUX2", f".after{step}", f"the word after the row of switches for {step}",
                      word, Bus({i: word[(i + step) % 32] for i in WORD}),
                      u.copies(f".turn{step}", f"high when the word is turned by {step}", turn[k], WORD))
        # Which bits would still be there if zeros came in from the left? The rows
        # so far move by up to 2 * step - 1, so only that many bits at the left
        # end can be lost. The last `step` of them survive if this row does not
        # move and they were there before; the others also if this row does not
        # move, or if the bit that arrives was still there.
        ends = range(33 - 2 * step, 32)
        rest = u.copies(f".rest{step}", f"high when the word is not turned by {step}", turn[k], ends, kind="INV4" if step >= 8 else "INV")
        before, inside = inside, u.wires(f".inside{step}", [i for i in ends if i != 32 - step],
                                         f"high where a bit of the word is still there after moving right by up to {2 * step - 1}",
                                         known={32 - step: rest[32 - step]})
        u.drive("AND2", inside.part(33 - step, 31), before, rest)
        u.drive("OR2", inside.part(33 - 2 * step, 31 - step), before.moved(-step), rest)

    # Moving left keeps exactly the bits that moving right would lose.
    swap = u.copies(".swap", "high when the word moves left: the mask is then turned into its opposite", change[5], WORD)
    keep = u.wires(".keep", WORD, "high where the turned word is used, low where it is blanked")
    u.drive("INV", keep[0], swap[0], bit=0)
    u.drive("XOR2", keep.part(1, 31), inside, swap)
    fill = u.make("AND2", ".fill_bit", "what goes into the blanked bits: a copy of the sign, or zero. shifter.fill are stronger copies", arithmetic, number[31])
    return u.make("MUX2", ".out", "the number after the move",
                  u.copies(".fill", "what goes into the blanked bits: a copy of the sign, or zero", fill, WORD), word, keep)


def answer(c):
    """The unit that chooses the answer, and the wires that carry it. The registers
    need these before there is anything to choose from; result_select() drives them."""
    u = c.unit("result", "Answer",
               "All units work in every cycle, whether they are asked or not. This one lets through the answer that the instruction wants.")
    return u, u.wires("result", WORD, "the answer of the instruction. It goes into a register if regwrite is high")


def result_select(u, d, total, less, moved, bits_and, bits_or, bits_xor, loaded, pcplus4, target, result):

    def strong(name, what, select):
        return u.copies(name, f"high when the answer is {what}", select, WORD)

    a_n = u.make("AOI22", ".a_n", "low where the sum, or the moved number, is wanted and has a one",
                 total, strong(".take_sum", "the sum or difference", d.use_sum), moved, strong(".take_moved", "the moved number", d.use_shift))
    b_n = u.make("AOI22", ".b_n", "low where the bitwise and, or the bitwise or, is wanted and has a one",
                 bits_and, strong(".take_and", "the bitwise and", d.use_and), bits_or, strong(".take_or", "the bitwise or", d.use_or))
    c_n = u.make("AOI22", ".c_n", "low where the exclusive or, or the loaded number, is wanted and has a one",
                 bits_xor, strong(".take_xor", "the exclusive or", d.use_xor), loaded, strong(".take_loaded", "a number from memory", d.is_load))
    # Addresses of instructions end in two zeros. Bit 0 has room for the answer
    # of a comparison, and bit 1 needs no gate.
    d_n = u.wires(".d_n", [0, *range(2, 32)], "low where an address is wanted and has a one. In bit 0: low when a comparison is wanted and is true")
    u.drive("NAND2", d_n[0], less, d.use_less, bit=0)
    u.drive("AOI22", d_n.part(2, 31), pcplus4, strong(".take_next", "the address of the next instruction", d.use_link),
            target, strong(".take_target", "the program counter plus the number", d.is_auipc))
    u.drive("NAND3", result[1], a_n[1], b_n[1], c_n[1], bit=1)
    u.drive("NAND4", every(result, d_n), a_n, b_n, c_n, d_n)


# -------------------------------------------------------------------- memory

def load_align(c, d, ram_line, table_line, time, tone_period, keys, address, funct3_n):
    u = c.unit("loadalign", "Loading",
               "Takes the word that comes out of memory, picks the byte or the half word that was asked for, "
               "and fills the rest of the number with zeros or with copies of its sign.")
    # RAM and table memory answer by pulling lines low, so a NAND gate joins them
    # with the few registers that can be read like memory.
    read_time = u.copies(".take_time", "high when the clock counter is read", d.read_time, WORD)
    read_tone = u.copies(".take_tone", "high when the tone register is read", d.read_tone, range(16))
    device_n = u.wires(".device_n", WORD, "low where the clock counter, or the tone register, is read and has a one")
    u.drive("AOI22", device_n.part(0, 15), time, read_time, tone_period, read_tone)
    u.drive("NAND2", device_n.part(16, 31), time, read_time)
    key_n = u.make("NAND2", ".key_n", "low where the keys are read and one is pressed", keys, d.read_keys)
    word = u.wires("memrdata", WORD, "word that comes from memory. It is zero when nothing is read")
    u.drive("NAND4", every(word, key_n), ram_line, table_line, device_n, key_n)
    u.drive("NAND3", word.part(6, 31), ram_line, table_line, device_n)

    half = u.make("MUX2", ".half", "the half word that was asked for", word.part(0, 15), word.part(16, 31).moved(-16),
                  u.copies(".upper_half", "high when the upper half of the word was asked for", address[1], range(16)))
    loaded = u.wires("loaded", WORD, "number that was read from memory, ready for a register")
    u.drive("MUX2", loaded.part(0, 7), half, half.moved(-8),
            u.copies(".upper_byte", "high when the upper byte of the half word was asked for", address[0], range(8)))
    byte = u.make("BUF4", ".byte", "high when a single byte was asked for", d.is_byte)
    top = u.make("MUX2", ".top", "leftmost bit of the byte or half word", half[15], loaded[7], byte)
    fill = u.copies(".fill", "what goes into the empty bits on the left: a copy of the sign, or zero",
                    u.make("AND2", ".fill_bit", "what goes into the empty bits on the left: a copy of the sign, or zero. loadalign.fill are stronger copies", top, funct3_n[2]), range(8, 32))
    u.drive("MUX2", loaded.part(8, 15), half, fill, byte)
    u.drive("MUX2", loaded.part(16, 31), fill, word, u.copies(".whole", "high when a whole word was asked for", d.is_word, range(16, 32)))
    return loaded


def store_align(c, d, rs2, address, word_n):
    u = c.unit("storealign", "Storing",
               "Puts a byte or a half word that goes to memory into every place of the word where it may be needed. "
               "Four signals then say which bytes of the memory really take it.")
    data = u.wires("storedata", range(8, 32), "word that goes to the RAM", known=rs2.part(0, 7))
    whole = u.copies(".whole", "high when a whole word is stored", d.is_word, range(16, 32))
    byte = u.make("BUF4", ".byte", "high when a single byte is stored", d.is_byte)
    u.drive("MUX2", data.part(8, 15), rs2, rs2.moved(8), byte)
    u.drive("MUX2", data.part(16, 23), rs2.moved(16), rs2, whole)
    u.drive("MUX2", data.part(24, 31), data.moved(16), rs2, whole)

    low, high = (u.make("INV", f".address{k}_n", f"opposite of bit {k} of the address", address[k]) for k in (0, 1))
    in_pair = u.make("NAND2", ".in_pair", "high for the bytes of a half word that are stored", byte, Bus({0: address[0], 1: low}), bit=-1)
    hit_n = u.make("NAND2", ".hit_n", "low for the bytes that a byte or half word goes to",
                   Bus({b: address[1] if b >= 2 else high for b in range(4)}), Bus({b: in_pair[b % 2] for b in range(4)}), bit=-1)
    enable = u.make("NAND2", ".enable", "high for the bytes of the word that are stored", hit_n, word_n, bit=-1)

    line_n = u.make("INV4", ".line_n", "lines that carry the opposite of the word to the RAM", data)
    line = u.make("INV4", ".line", "lines that carry the word to the RAM", line_n)
    return enable, line, line_n
