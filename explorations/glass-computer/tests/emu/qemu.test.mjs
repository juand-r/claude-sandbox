// The emulator against qemu-riscv32 on random programs that end by themselves.
//
// Set GLASS_PROGRAMS to run more programs than usual, GLASS_SEED to start at
// another seed.

import test from "node:test";
import assert from "node:assert/strict";
import { decode, INSTRUCTIONS, Machine } from "../../emu/machine.mjs";
import { Random, terminatingProgram } from "./random.mjs";
import { runOnQemu } from "./qemu.mjs";

const PROGRAMS = Number(process.env.GLASS_PROGRAMS ?? 2000);
const FIRST_SEED = Number(process.env.GLASS_SEED ?? 1);
const STEPPED_PROGRAMS = 40;
const LIMIT = 1e7;                                // cycles, far more than any of these programs needs

const hex = v => (v >>> 0).toString(16);

/** Runs one program on both, and compares x0 to x15 and the whole RAM at the end. */
function compare(seed, options) {
  const program = terminatingProgram(new Random(seed));
  const machine = new Machine(program);
  const before = { regs: machine.regs.slice(), ram: machine.ram.slice() };
  const cycles = machine.run(LIMIT);
  assert.ok(machine.halted && !machine.fault, `seed ${seed}: the program did not end with ecall, pc ${hex(machine.pc)}`);
  const qemu = runOnQemu({ ...program, ...before }, options);
  for (let r = 0; r < 16; r++) assert.equal(hex(machine.regs[r]), hex(qemu.regs[r]), `seed ${seed}: x${r}`);
  for (let i = 0; i < 1536; i++) assert.equal(hex(machine.ram[i]), hex(qemu.ram[i]), `seed ${seed}: RAM word ${i}`);
  return { program, cycles, qemu };
}

test(`${PROGRAMS} random programs give the same registers and RAM as QEMU`, () => {
  let instructions = 0;
  for (let i = 0; i < PROGRAMS; i++) instructions += compare(FIRST_SEED + i).cycles;
  console.log(`${PROGRAMS} programs, ${instructions} instructions`);
});

test(`${STEPPED_PROGRAMS} random programs agree with QEMU after every instruction`, () => {
  const count = Object.fromEntries(INSTRUCTIONS.map(({ name }) => [name, 0]));
  let steps = 0;
  for (let i = 0; i < STEPPED_PROGRAMS; i++) {
    const seed = FIRST_SEED + PROGRAMS + i;
    const { program, cycles, qemu } = compare(seed, { trace: true });
    assert.equal(qemu.trace.length, cycles, `seed ${seed}: number of instructions`);
    const machine = new Machine(program);
    for (const { pc, regs } of qemu.trace) {
      const where = `seed ${seed}, before instruction ${machine.time}, pc ${hex(pc)}`;
      assert.equal(hex(machine.pc), hex(pc), where);
      for (let r = 0; r < 16; r++) assert.equal(hex(machine.regs[r]), hex(regs[r]), `${where}: x${r}`);
      count[decode(program.rom[pc / 4]).name]++;
      machine.step();
      steps++;
    }
  }
  console.log(`${STEPPED_PROGRAMS} programs, ${steps} instructions, by name: ${JSON.stringify(count)}`);
  for (const [name, n] of Object.entries(count)) {
    if (name !== "ebreak" && name !== "wfi") assert.ok(n >= 20, `${name} was executed only ${n} times`);
  }
});
