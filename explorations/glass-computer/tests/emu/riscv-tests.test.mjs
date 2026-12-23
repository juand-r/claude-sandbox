// The official RISC-V tests (rv32ui) on the emulator. riscv-tests/build.mjs
// says what was adapted; two of the 43 tests cannot apply.

import test from "node:test";
import assert from "node:assert/strict";
import { decode, INSTRUCTIONS, Machine } from "../../emu/machine.mjs";
import { buildAll, NOT_APPLICABLE } from "./riscv-tests/build.mjs";

const LIMIT = 100000;                             // cycles; the longest test needs a few thousand
const A0 = 10, GP = 3;

const images = buildAll();
const executed = new Set();

for (const image of images) {
  test(`rv32ui ${image.name}`, () => {
    const machine = new Machine(image);
    while (!machine.halted && machine.time < LIMIT) {
      executed.add(decode(image.rom[machine.pc / 4])?.name);
      machine.step();
    }
    const testNumber = machine.regs[GP] >> 1;
    assert.equal(machine.halted, 1, `still running after ${LIMIT} cycles, in test ${machine.regs[GP]}`);
    assert.equal(machine.fault, 0, `fault at ${machine.pc.toString(16)}, in test ${machine.regs[GP]}`);
    assert.equal(machine.regs[A0], 0, `test number ${testNumber} failed`);
    assert.equal(machine.regs[GP], 1);
  });
}

test("the official tests are complete", () => {
  assert.equal(images.length, 41);
  assert.deepEqual(Object.keys(NOT_APPLICABLE), ["fence_i", "ma_data"]);
  const missing = INSTRUCTIONS.map(i => i.name).filter(name => !executed.has(name));
  assert.deepEqual(missing, ["ebreak", "wfi"], "instructions that no official test executes");
});
