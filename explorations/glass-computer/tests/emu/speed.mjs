// How fast is the emulator? Prints millions of instructions per second for a few
// loops, and ends with an error if one of them is below the required 40. Counts
// processor time, because other programs may be running on the same computer.
//
//   node tests/emu/speed.mjs

import { Machine, Trace } from "../../emu/machine.mjs";
import { assemble } from "./asm.mjs";

const REQUIRED = 40, CYCLES = 5e7, ROUNDS = 4;

const PROGRAMS = {
  "arithmetic and memory": `
      li a1, 1000
      li a2, 0x20000
    loop:
      andi a3, a1, 1023
      slli a4, a3, 2
      add a4, a4, a2
      lw a5, 0(a4)
      add a0, a0, a5
      xor a5, a5, a1
      sw a5, 0(a4)
      srli t0, a0, 3
      beq a3, zero, skip
      sub a0, a0, t0
    skip:
      addi a1, a1, -1
      bne a1, zero, loop
      j loop`,
  "calls, stack and bytes": `
      li sp, 0x21800
      li s0, 0x21200
    loop:
      addi s1, s1, 1
      andi a0, s1, 255
      addi a1, zero, 3
      jal ra, store
      add t2, t2, a0
      j loop
    store:
      addi sp, sp, -8
      sw ra, 4(sp)
      sw s1, 0(sp)
      add a2, s0, a0
      lbu a3, 0(a2)
      slli a4, a1, 2
      or a3, a3, a4
      sb a3, 0(a2)
      sltiu a5, a3, 100
      beq a5, zero, high
      addi a0, zero, 1
      j done
    high:
      addi a0, zero, 0
    done:
      lw ra, 4(sp)
      lw s1, 0(sp)
      addi sp, sp, 8
      jalr zero, 0(ra)`,
};

let slowest = Infinity;
for (const [name, source] of Object.entries(PROGRAMS)) {
  const program = { rom: assemble(source), tables: [] };
  const machine = new Machine(program), trace = new Trace(1e6);
  const rate = work => {
    const before = process.cpuUsage(), instructions = work(), { user, system } = process.cpuUsage(before);
    return instructions / (user + system);         // these are microseconds
  };
  const speeds = Array.from({ length: ROUNDS }, () => rate(() => machine.run(CYCLES)));
  if (machine.halted) throw new Error(`"${name}" must not stop`);
  const traced = Array.from({ length: ROUNDS }, () => rate(() => {
    trace.clear();
    return machine.runTraced(trace.capacity, trace);
  }));
  const show = list => list.map(v => v.toFixed(0)).join(", ");
  console.log(`${name}: ${show(speeds)} million instructions per second, traced ${show(traced)}`);
  slowest = Math.min(slowest, Math.max(...speeds));
}
if (slowest < REQUIRED) throw new Error(`too slow: ${slowest.toFixed(0)} million instructions per second, ${REQUIRED} are required`);
