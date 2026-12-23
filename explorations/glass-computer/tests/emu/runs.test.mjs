// The CRC-32, and playing recorded runs (docs/ARCHITECTURE.md, section 7.6).

import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { crc32 as zlibCrc32 } from "node:zlib";
import { crc32 } from "../../emu/crc.mjs";
import { Machine } from "../../emu/machine.mjs";
import { check, play, record } from "../../emu/runs.mjs";
import { Reference } from "./reference.mjs";
import { Random, wildProgram } from "./random.mjs";
import { assemble } from "./asm.mjs";

test("crc32 is the one of zlib", () => {
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xCBF43926);     // the usual check value
  const random = new Random(1);
  const words = Uint32Array.from({ length: 1536 }, () => random.word());
  const bytes = new Uint8Array(words.buffer);
  assert.equal(crc32(words), zlibCrc32(bytes));
  assert.equal(crc32(new Uint8Array(0)), 0);
  for (let i = 0; i < 200; i++) {
    const from = random.below(6144), to = random.between(from, 6144), middle = random.between(from, to);
    const part = bytes.subarray(from, to);
    assert.equal(crc32(part), zlibCrc32(part));
    assert.equal(crc32(bytes.subarray(middle, to), crc32(bytes.subarray(from, middle))), zlibCrc32(part), "in two pieces");
  }
});

/** Plays a run on the plain model, cycle by cycle, as section 7.6 describes it. */
function playOnReference(program, { cycles, keys }) {
  const reference = new Reference(program);
  for (let cycle = 0; cycle < cycles; cycle++) {
    reference.reset = cycle < 2;
    for (const [c, bits] of keys) if (c === cycle) reference.keyPads = bits;
    if (reference.halted) return null;
    reference.cycle();
  }
  const { pc, time, regs, ram, halted, fault } = reference;
  return { pc, time, regs, ram_crc32: zlibCrc32(ram), screen_crc32: zlibCrc32(ram.subarray(0, 144 * 32)), halted, fault };
}

test("a run is played as section 7.6 says", () => {
  let whole = 0, early = 0, halting = 0;
  for (let seed = 1; seed <= 200; seed++) {
    const random = new Random(seed);
    const program = wildProgram(random, 200);
    let cycles = random.pick([2, 3, 100, random.between(2, 40000)]);
    const times = Array.from({ length: random.below(12) }, () => random.below(random.pick([4, cycles + 1])));
    const keys = times.filter(c => c <= cycles).sort((a, b) => a - b).map(c => [c, random.below(64)]);
    let final = playOnReference(program, { cycles, keys });
    const machine = new Machine(program);
    if (final === null) {
      // It halts too early. That must be reported, and with the right length it can be played.
      assert.throws(() => play(machine, { cycles, keys }), /halted after/, `seed ${seed}`);
      early++;
      cycles = machine.cycle;
      final = playOnReference(program, { cycles, keys: keys.filter(([c]) => c <= cycles) });
      assert.equal(final.halted, 1);
    }
    const run = record(machine, { program: "random", cycles, keys: keys.filter(([c]) => c <= cycles) });
    assert.deepEqual(run.final, final, `seed ${seed}`);
    assert.equal(machine.reset, 0, "the machine can go on from there");
    check(machine, run);
    check(new Machine(program), JSON.parse(JSON.stringify(run)));
    whole++;
    halting += final.halted;
  }
  console.log(`${whole} runs, ${halting} of them end with a halt, ${early} were too long at first`);
  assert.ok(early > 10 && whole - halting > 10);
});

const PROGRAM = { rom: assemble("li a0, 0x40000\nli a2, 0x20000\nloop:\nlw a1, 0(a0)\nadd a3, a3, a1\nsw a3, 0(a2)\nj loop"), tables: [] };

test("check notices every difference", () => {
  const machine = new Machine(PROGRAM);
  const good = record(machine, { program: "sum of keys", cycles: 5000, keys: [[0, 3], [100, 0], [3000, 32]] });
  const changed = change => {
    const run = structuredClone(good);
    change(run);
    return run;
  };
  check(machine, good);
  check(machine, changed(run => { run.final.regs[13] |= 0; run.final.halted = false; }));
  for (const field of ["pc", "time", "ram_crc32", "screen_crc32", "halted", "fault"]) {
    assert.throws(() => check(machine, changed(run => { run.final[field] += 1; })), new RegExp(`${field} is`), field);
    assert.throws(() => check(machine, changed(run => { delete run.final[field]; })), new RegExp(`${field} is`), `${field} missing`);
  }
  for (let r = 0; r < 16; r++) assert.throws(() => check(machine, changed(run => { run.final.regs[r] ^= 0x100; })), new RegExp(`x${r} is`));
  assert.throws(() => check(machine, changed(run => { run.final.regs.pop(); })), /x15 is/);
  assert.throws(() => check(machine, changed(run => { run.cycles++; })));
  assert.throws(() => check(machine, changed(run => { run.keys[1][0] += 4; })), "a key later, by one pass of the loop");
  assert.throws(() => check(machine, changed(run => { run.keys[2][1] = 16; })), "another key");
});

test("a malformed run is refused", () => {
  const machine = new Machine(PROGRAM);
  const refused = [
    [1, [], /cannot have 1 cycles/], [2.5, [], /cannot have 2\.5 cycles/], [undefined, [], /cannot have undefined cycles/],
    [100, [[50, 1], [49, 0]], /change at cycle 49:/], [100, [[101, 1]], /change at cycle 101:/], [100, [[-1, 1]], /change at cycle -1:/],
    [100, [[5.5, 1]], /change at cycle 5\.5:/], [100, [[undefined, 1]], /change at cycle undefined:/],
    [100, [[5, 64]], /key pads: 64/], [100, [[5]], /key pads: undefined/],
  ];
  for (const [cycles, keys, message] of refused) assert.throws(() => play(machine, { cycles, keys }), { name: "RangeError", message });
});

const RUNS = new URL("../runs/", import.meta.url);
const files = existsSync(RUNS) ? readdirSync(RUNS).filter(name => name.endsWith(".json")).sort() : [];

for (const file of files) {
  test(`recorded run ${file}`, () => {
    const run = JSON.parse(readFileSync(new URL(file, RUNS), "utf8"));
    const where = new URL(`../../build/${run.program}.json`, import.meta.url);
    assert.ok(existsSync(where), `it needs build/${run.program}.json, which has not been built`);
    const image = JSON.parse(readFileSync(where, "utf8"));
    // game/record.mjs writes down the CRC-32 of program and tables, because a run ends
    // differently in every version of a program, and that is no fault of the emulator.
    if (run.image_crc32 !== undefined) {
      assert.equal(crc32(Uint32Array.from(image.tables), crc32(Uint32Array.from(image.rom))), run.image_crc32,
        `it was recorded with another version of ${run.program} than the one in build/. Compile the program and record the runs again`);
    }
    const start = performance.now();
    check(new Machine(image), run);
    console.log(`${file}: ${run.cycles} cycles, ${run.keys.length} key changes, ${(performance.now() - start).toFixed(0)} ms, final state as recorded`);
  });
}

if (files.length === 0) test("recorded runs", { skip: "there are none in tests/runs yet" });
