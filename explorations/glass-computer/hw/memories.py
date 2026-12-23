"""The units around the memory blocks: which block answers, and which row of it.

Each function builds one unit of docs/ARCHITECTURE.md, section 3. The blocks
themselves are transistor arrays, described in hw/macros.py.
"""
from datapath import WORD, every
from netlist import Bus, codes

ROM_BANKS, TABLE_BANKS = 16, 2
RAM_WORDS_PER_ROW = 8
PINS = range(8)                # every block has 8 address bits for its rows


def bank_lines(c, u, block, chosen_n, row, row_n, lines, what):
    """Lines into the banks of a read-only memory. The address lines of a bank
    move only while it is chosen, so the other banks stay quiet. chosen_n has one
    net per bank; row(b) and row_n(b) give the row number for bank b."""
    # The four nets per bank come straight from chosen_n: one lets the address in,
    # one switches the other rows off, one connects the bank to the read lines.
    on = u.make("INV4", ".on", f"high for the {what} that is read: it lets the row number in", chosen_n, bit=-1)
    dis = u.make("BUF4", ".dis", f"high for every {what} that is not read: it holds all rows low", chosen_n, bit=-1)
    en = u.make("INV4", ".en", f"high for the {what} that is read: it connects the bank to the read lines", chosen_n, bit=-1)
    for b in chosen_n:
        pins = {"dis": dis[b], "en": en[b]}
        for pin, number, text in (("at", row(b), "row number"), ("ac", row_n(b), "opposite of the row number")):
            gate = u.make("NAND2", f".{pin}{b}_n", f"opposite of {u.name}.{pin}{b}", number, on[b], bit=-1)
            line = u.make("INV4", f".{pin}{b}", f"{text} for {what} {b}. All low when the bank is not read", gate, bit=-1)
            pins.update({f"{pin}[{k}]": line[k] for k in PINS})
        pins.update({f"gbl[{k}]": lines[k] for k in WORD})
        c.macro(f"{block}{b}", "rom", pins)


def program_memory(c, pc, pc_n):
    u = c.unit("romsel", "Program memory",
               "The program counter picks one of 16 banks of the program memory and one of 256 rows in it. "
               "That row is the instruction: wherever it has a one, it pulls a line down.")
    bank = u.make("BUF4", ".bank", "number of the bank to read", pc.part(10, 13).moved(-10), bit=-1)
    bank_n = u.make("BUF4", ".bank_n", "opposite of the number of the bank to read", pc_n.part(10, 13).moved(-10), bit=-1)
    chosen_n = u.make("NAND4", ".chosen_n", "low for the bank that is read", *codes(bank, bank_n, range(ROM_BANKS)), bit=-1)
    # One set of strong copies for the eight upper banks, one for the lower ones.
    rows = [(u.make("BUF4", f".row_{half}", f"row to read, for the {half} eight banks", pc.part(2, 9).moved(-2), bit=-1),
             u.make("BUF4", f".row_{half}_n", f"opposite of the row to read, for the {half} eight banks", pc_n.part(2, 9).moved(-2), bit=-1))
            for half in ("upper", "lower")]
    lines = u.shared(".line", WORD, "read lines of the program memory. A line is low where the instruction has a one")
    bank_lines(c, u, "rom", chosen_n, lambda b: rows[b // 8][0], lambda b: rows[b // 8][1], lines, "program memory bank")
    return u.make("INV4", "ir", "the instruction that is being carried out", lines)


def table_memory(c, table_on, address, address_n):
    u = c.unit("tabsel", "Table memory",
               "Holds numbers that never change, such as the shapes of the pieces. It works like the program memory, "
               "but has only two banks, and they answer only when an instruction reads from them.")
    chosen_n = u.make("NAND2", ".chosen_n", "low for the bank that is read", Bus({0: address_n[10], 1: address[10]}), table_on, bit=-1)
    lines = u.shared(".line", WORD, "read lines of the table memory. A line is low where the word has a one")
    row, row_n = address.part(2, 9).moved(-2), address_n.part(2, 9).moved(-2)
    bank_lines(c, u, "tab", chosen_n, lambda b: row, lambda b: row_n, lines, "table memory bank")
    return lines


def memory_control(c, d, clk, address):
    """Address checks and all lines into the RAM except the data and the byte
    enables. Returns the unit so that ram() can add those."""
    u = c.unit("memctl", "Memory control",
               "Works out which memory an address belongs to, and refuses addresses that do not exist. "
               "For the RAM it opens one row, and only while the clock is low.")
    a = address
    a_n = u.make("INV", ".address_n", "opposite of some bits of the address", every(a, [*range(2, 13), *range(16, 20)]), bit=-1)
    zero = u.make("NOR3", ".zero", "high when three neighbouring bits of the address are zero",
                  *[every(a.moved(-k), (4, 7, 13, 20, 23, 26, 29)) for k in range(3)], bit=-1)
    far = u.make("OR2", ".far", "high when the address is larger than anything that exists",
                 u.make("NAND3", ".far1", "high when bits 20 to 28 of the address are not all zero", zero[20], zero[23], zero[26]),
                 u.make("NAND2", ".far2", "high when bits 13 to 15 or 29 to 31 of the address are not all zero", zero[13], zero[29]))
    # Bits 16 to 19 are 1 for table memory, 2 for RAM and 4 for the devices:
    # keys, clock counter and tone.
    region_n = u.make("NAND4", ".region_n", "low for the part of the address space that the address is in: 1 tables, 2 RAM, 4 devices",
                      *codes(a.part(16, 19), a_n.part(16, 19), (1, 2, 4)), bit=-1)
    past_table = u.make("OR2", ".past_table", "high when the address is past the end of the table memory", a[11], a[12])
    past_ram = u.make("AND2", ".past_ram", "high when the address is past the end of the RAM", a[11], a[12])
    past_devices = u.make("OR2", ".past_devices", "high when the address is past the last device", past_table,
                          u.make("NAND4", ".past_devices1", "high when the lower part of the address is past the last device", zero[4], zero[7], a_n[10],
                                 u.make("OR2", ".fourth_n", "low when bits 2 and 3 of the address are both one. No device has such an address", a_n[2], a_n[3])))
    in_table = u.make("NOR3", ".in_table", "high when the address is in the table memory", far, region_n[1], past_table)
    in_ram = u.make("NOR3", ".in_ram", "high when the address is in the RAM", far, region_n[2], past_ram)
    in_devices = u.make("NOR3", ".in_devices", "high when the address is that of the keys, the clock counter or the tone", far, region_n[4], past_devices)

    # What is allowed: anything in the RAM, loads from table memory, loads of
    # whole words from the devices, and storing a whole word in the tone register.
    table_n = u.make("NAND2", ".table_n", "low when the table memory is read", in_table, d.is_load)
    place_ok = u.make("NAND3", ".place_ok", "high when this instruction may use this address", u.make("INV", ".ram_n", "opposite of memctl.in_ram", in_ram), table_n,
                      u.make("NAND3", ".device_n", "low when a device is used in a way that is allowed", in_devices, d.is_word,
                             u.make("OR2", ".load_or_tone", "high for a load, and for the address of the tone register", d.is_load, a[3])))
    even = u.make("AOI22", ".even", "high when a half word starts at an even address and a word at a multiple of four", d.is_word, a[1], d.byte_n, a[0])
    uses = u.make("OR2", ".uses_memory", "high when the instruction reads or writes memory", d.is_load, d.is_store)
    d.access_ok = u.make("NAND2", ".access_ok", "low when a load or store is not allowed", uses,
                         u.make("NAND2", ".access_bad", "high when a load or store to this address would not be allowed", place_ok, even))

    # Devices.
    read_device = u.make("AND2", ".read_device", "high when a device is read", d.is_load, in_devices)
    d.read_keys = u.make("AND2", ".read_keys", "high when the keys are read", read_device,
                         u.make("AND2", ".first", "high when bits 2 and 3 of the address are both zero, as in the address of the keys", a_n[2], a_n[3]))
    d.read_time = u.make("AND2", ".read_time", "high when the clock counter is read", read_device, a[2])
    d.read_tone = u.make("AND2", ".read_tone", "high when the tone register is read", read_device, a[3])
    d.write_tone = u.make("AND2", ".write_tone", "high when the tone register is written", d.memwrite, in_devices)
    table_on = u.make("INV", ".table_on", "high when the table memory is read", table_n)
    return u, in_ram, uses, table_on, a_n


def ram(c, u, d, clk, address, address_n, in_ram, uses, enable, data, data_n):
    """The lines into the RAM, and the block itself.

    A row is open only while the clock is low. When the address changes, all rows
    are closed, and the column lines have the time the clock is high to recover
    from the last access. Without that a row could open while a column line is
    still low from the row before, and lose its bits.
    """
    ram_on = u.make("AND2", ".ram_on", "high when the RAM is read or written", uses, in_ram)
    let_in = u.make("BUF4", ".let_in", "high when the RAM is read or written: it lets the row number in", ram_on)
    pins = {}
    for pin, number, text in (("at", address, "row number"), ("ac", address_n, "opposite of the row number")):
        gate = u.make("NAND2", f".{pin}_n", f"opposite of memctl.{pin}", number.part(5, 12).moved(-5), let_in, bit=-1)
        line = u.make("INV4", f".{pin}", f"{text} for the RAM. All low when the RAM is not used", gate, bit=-1)
        pins.update({f"{pin}[{k}]": line[k] for k in PINS})
    low = u.make("INV", ".clock_low", "high while the clock is low", clk)
    pins["dis"] = u.make("BUF4", ".dis", "high while no row of the RAM may open",
                         u.make("NAND2", ".closed", "high while no row of the RAM may open. memctl.dis is a stronger copy", ram_on, low))

    words = range(RAM_WORDS_PER_ROW)
    word = u.make("NOR3", ".word", "one line for each word of a row: which one is meant", *codes(address_n.part(2, 4), address.part(2, 4), words), bit=-1)
    read = u.make("AND2", ".read_word", "high for the word of the row that is read", word,
                  u.make("AND2", ".ram_read", "high when the RAM is read", d.is_load, in_ram), bit=-1)
    now = u.make("INV", ".write_now", "high while the RAM is written, in the second half of the cycle",
                 u.make("NAND3", ".write_now_n", "low while the RAM is written", d.memwrite, in_ram, low))
    store = u.make("AND2", ".write_word", "high for the word of the row that is written", word, now, bit=-1)
    write = u.make("AND2", ".write_byte", "one line for each byte of a row: high while the byte is written",
                   Bus({4 * w + b: store[w] for w in words for b in range(4)}), Bus({4 * w + b: enable[b] for w in words for b in range(4)}), bit=-1)
    pins.update({f"ws[{w}]": read[w] for w in words})
    pins.update({f"we[{i}]": n for i, n in write.items()})
    pins.update({f"d[{k}]": data[k] for k in WORD})
    pins.update({f"dn[{k}]": data_n[k] for k in WORD})
    lines = u.shared(".line", WORD, "read lines of the RAM. A line is low where the word that is read has a one")
    pins.update({f"rdl[{k}]": lines[k] for k in WORD})
    c.macro("ram", "ram", pins)
    return lines
