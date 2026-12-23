"""The circuit of the Glass chip: the processor and everything around it.

This file connects the units. The units themselves are in datapath.py (rows of
gates, one per bit), control.py (decoder, counters, program counter) and
memories.py (memory blocks and address checks).

    python hw/glass.py          writes build/netlist.json and prints the counts
"""
import os
import sys

import control
import datapath
import memories
from netlist import BUILD, Bus, Netlist, longest_chain, problems, report

# Order of the units in the documentation and, from left to right, on the chip.
UNITS = ("pc pcinc target imm regs opsel adder compare logic shifter result loadalign storealign "
         "decode memctl timer tone keys romsel tabsel").split()
# Buses with fixed names (docs/ARCHITECTURE.md, section 3) and the state.
FIXED = ("pc ir imm rs1 rs2 opb sum result target pcplus4 nextpc memrdata loaded storedata time "
         "go stall halted fault tick spk taken regwrite memwrite memread tone_p tone_c k1 k2").split()


def build():
    c = Netlist()
    clk, reset = c.port("clk"), c.port("reset")
    key = Bus({i: c.port(f"key[{i}]") for i in range(6)})

    # Fetch the instruction and take it apart.
    pc_unit, pc, pc_n = control.program_counter(c)
    ir = memories.program_memory(c, pc, pc_n)
    d = control.decoder(c, ir)
    imm = datapath.immediate(c, ir, d)

    # Fetch the numbers and work on them, in all units at once.
    result_unit, result = datapath.answer(c)
    rs1, rs2 = datapath.registers(c, clk, ir, d, result, d.regwrite)
    opb, addend = datapath.second_operand(c, rs2, imm, d)
    total, signs_equal, carry_out = datapath.adder(c, rs1, addend, d.subtract)
    less, taken = datapath.comparison(c, total, signs_equal, carry_out, d.funct3, d)
    bits = datapath.bit_logic(c, rs1, opb)
    moved = datapath.shifter(c, rs1, opb.part(0, 4), d.funct3_n[2], ir[30])
    pcplus4 = datapath.next_in_line(c, pc, pc_n)
    target = datapath.jump_target(c, pc, imm)

    # Memory and devices. The sum is the address.
    time, tick = control.timer(c, clk, reset)
    keys = control.key_inputs(c, clk, reset, key)
    memctl, in_ram, uses, table_on, address_n = memories.memory_control(c, d, clk, total)
    tone_period, spk = control.tone_generator(c, clk, reset, rs2, d.write_tone)
    enable, data, data_n = datapath.store_align(c, d, rs2, total, d.word_n)
    ram_line = memories.ram(c, memctl, d, clk, total, address_n, in_ram, uses, enable, data, data_n)
    table_line = memories.table_memory(c, table_on, total, address_n)
    loaded = datapath.load_align(c, d, ram_line, table_line, time, tone_period, keys, total, d.funct3_n)

    # Pick the answer, decide whether all is well, and go on.
    datapath.result_select(result_unit, d, total, less, moved, *bits, loaded, pcplus4, target, result)
    halted, fault = control.control(d, clk, reset, pc, tick, taken, total[1], imm[1], d.access_ok)
    control.next_address(pc_unit, clk, reset, pc, pc_n, d, taken, pcplus4, target, total)

    c.ports.update(spk=spk, halted=halted, fault=fault)
    c.bus("clk", clk, "decode", "the clock. One cycle of it is one instruction")
    c.bus("reset", reset, "decode", "high while the machine is being reset")
    c.bus("key", key, "keys", "the key pads: left, right, down, turn, drop, start")

    c.units.sort(key=lambda u: UNITS.index(u["id"]))
    rank = {name: k for k, name in enumerate(FIXED)}
    missing = set(FIXED) - {b["name"] for b in c.buses}
    if missing:
        raise ValueError(f"buses without a net: {sorted(missing)}")
    c.buses.sort(key=lambda b: rank.get(b["name"], len(rank)))
    return c


def main():
    c = build()
    found = problems(c.as_dict())
    if found:
        sys.exit("\n".join(found))
    os.makedirs(BUILD, exist_ok=True)
    c.write(os.path.join(BUILD, "netlist.json"))
    print(report(c.as_dict()))
    print(f"{len(c.nets)} nets, {len(c.buses)} described buses")
    chain = longest_chain(c.as_dict())
    carry = sum(name.startswith(("adder.carry", "adder.pass_n")) for name in chain)
    print(f"longest chain: {len(chain)} cells and memory blocks, from {chain[0]} to {chain[-1]}; {carry} of them carry a one through the adder")


if __name__ == "__main__":
    main()
