// The traced run (Machine.runTraced) against a simple tracer built around the
// plain model in reference.mjs, and against a small example worked out by hand.

import test from "node:test";
import assert from "node:assert/strict";
import { BEFORE, FROM_KEYS, FROM_TABLE, FROM_TIME, Machine, NONE, Trace } from "../../emu/machine.mjs";
import { Reference, assertSame } from "./reference.mjs";
import { LOADS, Random, STORES, wildProgram } from "./random.mjs";
import { decodeBySpec } from "./spec.mjs";
import { assemble } from "./asm.mjs";

const PROGRAMS = Number(process.env.GLASS_PROGRAMS ?? 300);
const FIRST_SEED = Number(process.env.GLASS_SEED ?? 1);
const CYCLES_PER_PROGRAM = 4000;

const FIELDS = ["cycle", "pc", "result", "address", "value", "from1", "from2", "fromByte"];

/** Entry i of a trace as an ordinary object. */
function entry(trace, i) {
  const e = Object.fromEntries(FIELDS.map(field => [field, trace[field][i]]));
  e.fromByte = [...trace.fromByte.subarray(4 * i, 4 * i + 4)];
  return e;
}

/** Runs the reference model and writes down who wrote what, in the simplest way. */
class SimpleTracer {
  constructor(reference, cycle) {
    this.reference = reference;
    this.cycle = cycle;
    this.entries = [];
    this.writers = new Map();                     // "x5", "byte 131072", "tone" -> entry number
  }
  writer(what) {
    return this.writers.get(what) ?? BEFORE;
  }
  /** One cycle of the reference model, and an entry if an instruction was completed. */
  step() {
    const { reference, writers } = this;
    const { pc } = reference, before = [...reference.regs];
    const d = pc < 0x4000 ? decodeBySpec(reference.rom[pc / 4]) : null;
    reference.cycle();
    const cycle = this.cycle++;
    if (reference.event === "reset") writers.set("tone", NONE);
    if (d === null || reference.event !== d.name || d.name === "ecall" || d.name === "ebreak") return;

    const number = this.entries.length;
    const source = r => (r > 0 ? this.writer(`x${r}`) : NONE);
    const e = { cycle, pc, result: 0, address: 0, value: 0, from1: source(d.rs1), from2: source(d.rs2), fromByte: [NONE, NONE, NONE, NONE] };
    const size = LOADS[d.name] ?? STORES[d.name];
    if (size) {
      e.address = (before[d.rs1] + d.imm + 2 ** 32) % 2 ** 32;
      const bytes = Array.from({ length: size }, (_, b) => e.address + b);
      if (d.name in STORES) {
        e.value = before[d.rs2] % 256 ** size | 0;
        if (e.address === 0x40008) writers.set("tone", number);
        else for (const a of bytes) writers.set(`byte ${a}`, number);
      } else {
        const inRam = e.address >= 0x20000 && e.address < 0x21800;
        // For a load into x0 the value is not in any register afterwards: look it up in the unchanged RAM.
        if (d.rd !== 0) e.value = reference.regs[d.rd] | 0;
        else if (inRam && d.name === "lw") e.value = reference.read(e.address, 4) | 0;
        else e.value = "not checked";
        bytes.forEach((a, b) => {
          e.fromByte[b] = inRam ? this.writer(`byte ${a}`)
            : { 0x40000: FROM_KEYS, 0x40004: FROM_TIME, 0x40008: this.writer("tone") }[e.address] ?? FROM_TABLE;
        });
      }
    }
    if (d.rd > 0) {
      e.result = reference.regs[d.rd] | 0;
      writers.set(`x${d.rd}`, number);
    }
    this.entries.push(e);
  }
}

test(`${PROGRAMS} wild random programs, traced in pieces`, () => {
  const kinds = { before: 0, none: 0, table: 0, keys: 0, time: 0, register: 0, stored: 0 };
  let entries = 0, continued = 0, full = 0;
  for (let seed = FIRST_SEED; seed < FIRST_SEED + PROGRAMS; seed++) {
    const random = new Random(seed);
    const program = wildProgram(random, random.pick([20, 60, 200, 1000]));
    const machine = new Machine(program), reference = new Reference(program);
    const untraced = random.below(500);           // begin the trace somewhere in the middle
    machine.run(untraced);
    for (let i = 0; i < untraced && !reference.halted; i++) reference.cycle();
    const trace = new Trace(random.pick([10, 1000, CYCLES_PER_PROGRAM]));
    const tracer = new SimpleTracer(reference, machine.cycle);
    for (let piece = 0; piece < 6; piece++) {
      if (random.chance(0.5)) {
        const keys = random.below(64);
        machine.setKeys(keys);
        reference.keyPads = keys;
      }
      reference.reset = random.chance(0.1);
      machine.setReset(reference.reset);
      const wanted = random.pick([0, 1, 3, random.below(100), random.below(20000)]);
      const ran = machine.runTraced(wanted, trace);
      for (let i = 0; i < ran; i++) tracer.step();
      assertSame(machine, reference, `seed ${seed}, piece ${piece}`);
      assert.equal(machine.cycle, tracer.cycle);
      // It may stop early only for a good reason.
      const reason = reference.halted || trace.count === trace.capacity;
      assert.ok(ran === wanted || ran < wanted && reason, `seed ${seed}: ran ${ran} instead of ${wanted} cycles`);
      if (trace.count === trace.capacity) full++;
      if (piece > 0 && ran > 0 && trace.count > 0) continued++;
    }
    assert.equal(trace.count, tracer.entries.length, `seed ${seed}: number of entries`);
    tracer.entries.forEach((expected, i) => {
      const found = entry(trace, i);
      if (expected.value === "not checked") expected.value = found.value;
      assert.deepEqual(found, expected, `seed ${seed}, entry ${i}`);
      [expected.from1, expected.from2, ...expected.fromByte].forEach((from, place) => {
        const entry = place < 2 ? "register" : "stored";
        kinds[{ [BEFORE]: "before", [NONE]: "none", [FROM_TABLE]: "table", [FROM_KEYS]: "keys", [FROM_TIME]: "time" }[from] ?? entry]++;
      });
    });
    for (let r = 1; r < 16; r++) assert.equal(trace.lastReg[r], tracer.writer(`x${r}`), `seed ${seed}: last writer of x${r}`);
    for (let b = 0; b < 6144; b++) assert.equal(trace.lastByte[b], tracer.writer(`byte ${0x20000 + b}`), `seed ${seed}: last writer of RAM byte ${b}`);
    assert.equal(trace.lastTone, tracer.writer("tone"), `seed ${seed}: last writer of TONE`);
    entries += trace.count;
  }
  console.log(`${entries} entries, sources ${JSON.stringify(kinds)}, ${continued} continued traces, ${full} full`);
  for (const [kind, n] of Object.entries(kinds)) assert.ok(n > PROGRAMS / 10, `only ${n} sources of kind "${kind}"`);
  assert.ok(continued > PROGRAMS / 2 && full > PROGRAMS / 2);
});

test("an example by hand: a value goes from the keys through RAM to the tone", () => {
  const machine = new Machine({
    rom: assemble(`
      lui a1, 0x40            # entry 0
      lui a2, 0x20            # entry 1
      lw a0, 0(a1)            # entry 2: KEYS
      sb a0, 5(a2)            # entry 3
      wfi                     # entry 4, after many cycles asleep
      sh zero, 6(a2)          # entry 5
      lw a3, 4(a2)            # entry 6: one byte each from before, 3, 5, 5
      lhu a4, 4(a2)           # entry 7
      sw a3, 8(a1)            # entry 8: TONE
      lw a5, 8(a1)            # entry 9
      lw t0, 4(a1)            # entry 10: TIME
      lui a1, 0x10            # entry 11
      lb t1, 3(a1)            # entry 12: table
      add a3, a3, a5          # entry 13
      ecall`),
    tables: [0x80000000],
  });
  machine.setReset(1);
  machine.run(2);
  machine.setReset(0);
  machine.setKeys(9);
  // KEYS is read in cycle 2 after reset, so the pads get through just in time.
  machine.ram[1] = 0x44332211;
  const trace = new Trace(100);
  assert.equal(machine.runTraced(1e6, trace), 16384 + 10, "the ecall is counted as a cycle");
  assert.equal(machine.halted, 1);
  assert.equal(trace.count, 14, "and has no entry");

  const wake = 2 + 16383;                         // two cycles of reset, then the tick at time 16383
  const _ = NONE;
  const row = (cycle, pc, result, address, value, from1, from2, fromByte = [_, _, _, _]) => ({ cycle, pc: 4 * pc, result, address, value, from1, from2, fromByte });
  assert.deepEqual(Array.from({ length: trace.count }, (_, i) => entry(trace, i)), [
    row(2, 0, 0x40000, 0, 0, _, _),
    row(3, 1, 0x20000, 0, 0, _, _),
    row(4, 2, 9, 0x40000, 9, 0, _, [FROM_KEYS, FROM_KEYS, FROM_KEYS, FROM_KEYS]),
    row(5, 3, 0, 0x20005, 9, 1, 2),
    row(wake, 4, 0, 0, 0, _, _),
    row(wake + 1, 5, 0, 0x20006, 0, 1, _),
    row(wake + 2, 6, 0x0911, 0x20004, 0x0911, 1, _, [BEFORE, 3, 5, 5]),
    row(wake + 3, 7, 0x0911, 0x20004, 0x0911, 1, _, [BEFORE, 3, _, _]),
    row(wake + 4, 8, 0, 0x40008, 0x0911, 0, 6),
    row(wake + 5, 9, 0x0911, 0x40008, 0x0911, 0, _, [8, 8, 8, 8]),
    row(wake + 6, 10, 16389, 0x40004, 16389, 0, _, [FROM_TIME, FROM_TIME, FROM_TIME, FROM_TIME]),
    row(wake + 7, 11, 0x10000, 0, 0, _, _),
    row(wake + 8, 12, -128, 0x10003, -128, 11, _, [FROM_TABLE, _, _, _]),
    row(wake + 9, 13, 0x1222, 0, 0, 6, 9),
  ]);
});

test("a sleep is one entry, in the cycle of the tick, however the run is cut", () => {
  for (let before = 0; before < 5; before++) {    // cycles asleep before the tick
    for (let first = 0; first <= before + 1; first++) {
      const machine = new Machine({ rom: assemble("wfi\nnop\nnop"), tables: [] });
      machine.time = 16383 - before;
      const trace = new Trace(10);
      assert.equal(machine.runTraced(first, trace), first);
      assert.equal(trace.count, first > before ? 1 : 0, `${before} cycles asleep, after ${first}`);
      machine.runTraced(before + 3 - first, trace);
      assert.deepEqual([...trace.cycle.subarray(0, trace.count)], [before, before + 1, before + 2], `${before} cycles asleep, cut after ${first}`);
      assert.deepEqual([...trace.pc.subarray(0, trace.count)], [0, 4, 8]);
    }
  }
});

test("the numbers that stand for something else than an instruction", () => {
  assert.deepEqual([BEFORE, NONE, FROM_TABLE, FROM_KEYS, FROM_TIME], [-1, -2, -3, -4, -5]);
});

test("a trace can be cleared and used again, but not continued after something else", () => {
  const rom = assemble("loop:\naddi a0, a0, 1\nj loop");
  const machine = new Machine({ rom, tables: [] });
  const trace = new Trace(4);
  assert.equal(machine.runTraced(100, trace), 4);
  assert.deepEqual([...trace.from1], [BEFORE, NONE, 0, NONE]);
  assert.equal(machine.runTraced(100, trace), 0, "the trace is full");
  trace.clear();
  assert.equal(machine.runTraced(3, trace), 3);
  assert.equal(trace.count, 3);
  assert.deepEqual([...trace.from1.subarray(0, 3)], [BEFORE, NONE, 0]);
  trace.clear();
  machine.runTraced(1, trace);                    // one entry is enough to make this wrong
  machine.run(1);
  assert.throws(() => machine.runTraced(1, trace), /has moved/);
  for (const n of [-1, 0.5, undefined]) assert.throws(() => machine.runTraced(n, new Trace(1)), RangeError);
});
