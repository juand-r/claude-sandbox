// How fast is engine G in node? Millions of clock cycles per second for programs
// that never sleep. Ends with an error if one is below the required speed.
//
//     node tests/hw/speed.mjs
//
// The seconds are processor time of this process, so that other programs on the
// machine do not make it look much slower than it is.
import { Machine } from "../../emu/machine.mjs";
import { assemble } from "../emu/asm.mjs";
import { Gates } from "./gates.mjs";
import { compare } from "./lockstep.mjs";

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

const g = await Gates.open();

/** Best of a few rounds, in million cycles per second. */
function measure(run) {
  let best = 0;
  for (let round = 0; round < ROUNDS; round++) {
    const start = process.cpuUsage();
    run();
    const { user, system } = process.cpuUsage(start);      // microseconds
    best = Math.max(best, CYCLES / (user + system));
  }
  return best;
}

let slow = false;
console.log(" g_run   all buses   (million cycles per second)");
for (const [name, text] of Object.entries(PROGRAMS)) {
  const image = { rom: assemble(text), tables: [] }, e = new Machine(image);
  g.load(image);
  g.powerUp();
  for (const m of [g, e]) { m.setReset(1); m.run(2); m.setReset(0); }
  const fast = measure(() => { if (g.run(CYCLES) !== CYCLES) throw new Error(`${name} has halted`); });
  // g_step writes the value of every bus in every cycle. g_run does so only in the
  // last one, and the C compiler leaves out what the other cycles do not need.
  const full = measure(() => g.exports.g_step(CYCLES));
  // A fast wrong answer is worth nothing.
  e.run(2 * ROUNDS * CYCLES);
  compare(g, e, name);
  console.log(`${fast.toFixed(2).padStart(6)} ${full.toFixed(2).padStart(11)}   ${name}`);
  slow ||= fast < REQUIRED;
}
if (slow) {
  console.log(`too slow: ${REQUIRED} is required`);
  process.exit(1);
}
