// The simulators as the page drives them:   node --test web/tests/machine.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { finalState } from "../../emu/runs.mjs";
import { CLOCK } from "../src/engine.js";
import { rateFor } from "../src/time.js";
import { boot, dice } from "./node.mjs";

const state = ({ engine: e }) => finalState({ pc: e.state.pc, time: e.state.time, regs: e.regs, ram: e.ram, ram8: new Uint8Array(e.ram.buffer, e.ram.byteOffset, e.ram.byteLength), halted: e.state.halted, fault: e.state.fault });
/** The present value of every net that engine G knows, next to what the page wants to show. */
function wrongNets({ engine, netId, netWord, netBit, goal }) {
  return [...netId].filter((id, k) => goal[id] !== ((engine.words[netWord[k]] >>> netBit[k]) & 1));
}

test("the recorded game ends in the recorded state, with slow motion in between", async () => {
  const { machine, demo, run } = await boot({ slow: true }), random = dice(7);
  let ended = null, slowCycles = 0;
  demo.begin();
  const begin = demo.begin;
  demo.begin = () => { ended ??= state(machine); begin.call(demo); };        // called when the recording is over
  for (let frame = 0; !ended; frame++) {
    // Every now and then somebody zooms in: a few cycles are played one by one.
    const slow = frame % 97 === 50;
    machine.rate = slow ? 20 : CLOCK * (1 + random(3)) / 2;
    for (let k = 0; k < (slow ? 40 : 1) && !ended; k++) { const before = machine.wave; machine.advance(slow ? 0.03 : 0.2 + random(100) / 1000); if (slow && machine.wave !== before) slowCycles++; }
  }
  console.log(`  ${run.cycles} cycles, ${run.keys.length} key changes, ${slowCycles} cycles in slow motion`);
  assert.ok(slowCycles > 50);
  assert.deepEqual(ended, run.final);
});

test("both simulators agree, and a wave ends with every wire at its value", async () => {
  const { machine, demo } = await boot({ slow: true });
  demo.begin(5 * CLOCK);
  machine.rate = 1;
  let events = 0, cycles = 0, unsorted = 0;
  for (let last = null; cycles < 300;) {
    machine.advance(0.02);                                       // throws when the two disagree about a net
    if (machine.wave && machine.wave !== last) {
      last = machine.wave;
      cycles++;
      events += last.count;
      for (let i = 1; i < last.count; i++) if (last.time[i] < last.time[i - 1]) unsorted++;
      machine.wavePs = last.end;                                   // let it finish at once
      machine.waveFor = 1;
      machine.advance(0);
      const wrong = wrongNets(machine).map((id) => machine.chip.nets[id]);
      assert.deepEqual(wrong, [], `cycle ${cycles}`);
    }
  }
  console.log(`  ${cycles} cycles, ${events} events`);
  assert.equal(unsorted, 0);
  assert.ok(events / cycles > 200, "hardly anything happens in a cycle");
});

test("the readout tells the truth: chip time that passes per second", async () => {
  const { machine, demo } = await boot({ slow: true });
  demo.begin(5 * CLOCK);
  machine.rate = CLOCK / 4;
  const t0 = machine.engine.state.time;
  for (let i = 0; i < 100; i++) machine.advance(0.01);
  assert.equal(machine.scale, 0.25);
  assert.ok(Math.abs(machine.engine.state.time - t0 - CLOCK / 4) <= 2, `${machine.engine.state.time - t0} cycles in a second`);
  // Slow motion: the scale times the seconds a wave was shown is the length of the wave.
  machine.rate = 2;
  machine.advance(0.001);
  const { wave } = machine;
  let shown = machine.scale * 0.001;
  while (machine.wavePs < wave.end) { machine.advance(0.001); shown += machine.scale * 0.001; }
  assert.ok(Math.abs(shown * 1e12 - wave.end) < 0.01 * wave.end, `${shown} s for a wave of ${wave.end} ps`);
});

test("time runs slower the closer one looks", () => {
  assert.equal(rateFor(0.05), CLOCK);
  let last = Infinity;
  for (let z = 0.06; z < 300; z *= 1.1) { const r = rateFor(z); assert.ok(r <= last && r > 0.1); last = r; }
});

test("one step is one instruction, and a pause holds everything", async () => {
  const { machine, demo } = await boot({ slow: true });
  demo.begin(5 * CLOCK);
  for (const rate of [CLOCK, 2]) {
    machine.rate = rate;
    machine.advance(0.01);
    machine.paused = true;
    const { time } = machine.engine.state;
    for (let i = 0; i < 20; i++) machine.advance(0.05);
    assert.equal(machine.engine.state.time, time, "the machine went on during the pause");
    if (rate === 2) while (machine.wave) { machine.paused = false; machine.advance(0.01); machine.paused = true; }
    const from = machine.engine.state.time;
    machine.step();
    for (let i = 0; i < 40; i++) machine.advance(0.05);
    const passed = machine.engine.state.time - from;
    assert.ok(machine.paused, "still running after one step");
    assert.ok(passed === 1 || (rate === 2 && passed > 1 && passed <= 16384), `${passed} cycles in one step`);
  }
});

test("the stripes on the picture are the bits of the screen memory", async () => {
  const { machine, demo, places } = await boot(), random = dice(3);
  demo.begin(8 * CLOCK);
  for (let i = 0; i < 40; i++) machine.advance(0.02);
  const { ram } = machine.engine, bytes = new Uint8Array(ram.buffer, ram.byteOffset, ram.byteLength);
  let lit = 0;
  for (let k = 0; k < 3000; k++) {
    const x = random(128), y = random(144), at = 32 * y + (x >> 2), shift = 2 * (x & 3);
    const [x0, y0, x1, y1] = places.pixel(x, y), a = places.ramBits(0x20000 + at, shift, 1), b = places.ramBits(0x20000 + at, shift + 1, 1);
    assert.deepEqual([a[0], a[1], b[2], b[3], a[2]], [x0, y0, x1, y1, b[0]], `pixel ${x}, ${y}`);
    for (const plane of [0, 1]) {
      const bit = (bytes[at] >> (shift + plane)) & 1, shown = machine.bytes.ram[2 * (256 * y + 2 * x + plane)];
      lit += bit;
      if (bit) assert.equal(shown, 255); else assert.ok(shown < 255);
    }
  }
  assert.ok(lit > 50, "the screen was dark, so the test says nothing");
});
