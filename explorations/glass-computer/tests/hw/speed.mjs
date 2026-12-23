// How fast is engine G in node? Millions of clock cycles per second for programs
// that never sleep. Ends with an error if one is below the required speed.
//
//     node tests/hw/speed.mjs
import { Machine } from "../../emu/machine.mjs";
import { assemble } from "../emu/asm.mjs";
import { BUILD, loadGates } from "./gates.mjs";

const REQUIRED = 1.5, CYCLES = 1e6, ROUNDS = 5;

const PROGRAMS = {
  // Fills the screen with a moving pattern: mostly stores and additions.
  "screen fill": `
      li a2, 0x20000
      li a3, 0x21200
    again:
      addi a0, a0, 1
      addi a1, a2, 0
    row:
      xor a4, a0, a1
      sw a4, 0(a1)
      sw a4, 4(a1)
      sw a4, 8(a1)
      addi a1, a1, 12
      bltu a1, a3, row
      j again`,
  // What compiled code looks like: calls, a stack, bytes, short loops, shifts.
  "calls and bytes": `
      li sp, 0x21800
      li s0, 0x21200
    loop:
      addi s1, s1, 1
      andi a0, s1, 255
      jal ra, count
      add t2, t2, a0
      srai a5, t2, 4
      j loop
    count:
      addi sp, sp, -8
      sw ra, 4(sp)
      sw s1, 0(sp)
      add a2, s0, a0
      li s1, 8
      lbu a3, 0(a2)
      li a0, 0
    bit:
      andi a4, a3, 1
      add a0, a0, a4
      srli a3, a3, 1
      addi s1, s1, -1
      bne s1, zero, bit
      sb a0, 0(a2)
      lw ra, 4(sp)
      lw s1, 0(sp)
      addi sp, sp, 8
      jalr zero, 0(ra)`,
  // The worst case for skipping work: every cycle all values change.
  "random numbers": `
      li a0, 0x12345678
    loop:
      slli a1, a0, 13
      xor a0, a0, a1
      srli a1, a0, 17
      xor a0, a0, a1
      slli a1, a0, 5
      xor a0, a0, a1
      sub a2, a2, a0
      sltu a3, a2, a0
      j loop`,
};

const g = await loadGates(process.env.GLASS_BUILD ?? BUILD);
let slow = false;
for (const [name, text] of Object.entries(PROGRAMS)) {
  const image = { rom: assemble(text), tables: [] };
  g.load(image);
  g.powerUp();
  g.setReset(1); g.run(2); g.setReset(0);
  let best = 0, ran = 2;
  for (let round = 0; round < ROUNDS; round++) {
    const start = performance.now();
    if (g.run(CYCLES) !== CYCLES) throw new Error(`${name} has halted`);
    best = Math.max(best, CYCLES / (performance.now() - start) / 1000);
    ran += CYCLES;
  }
  // A fast wrong answer is worth nothing.
  const e = new Machine(image);
  e.setReset(1); e.run(2); e.setReset(0);
  e.run(ran - 2);
  if (e.pc !== g.state[0] || e.regs.some((x, r) => x >>> 0 !== g.regs[r]) || e.ram.some((x, i) => x !== g.ram[i])) throw new Error(`${name}: wrong result`);
  console.log(`${best.toFixed(2).padStart(6)} million cycles per second  ${name}`);
  slow ||= best < REQUIRED;
}
if (slow) {
  console.log(`too slow: ${REQUIRED} is required`);
  process.exit(1);
}
