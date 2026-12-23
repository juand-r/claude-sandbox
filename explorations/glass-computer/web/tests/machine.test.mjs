// The simulators as the page drives them:   node --test web/tests/machine.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { finalState } from "../../emu/runs.mjs";
import { compile } from "../../lang/pane.mjs";
import { CLOCK, TICK } from "../src/engine.js";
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
  const { nets } = machine.chip.buses.get("sum"), LOOKS = 20;         // how often one looks at the sum during a wave
  let events = 0, cycles = 0, unsorted = 0, halfway = 0;
  for (let last = null; cycles < 300;) {
    machine.advance(0.02);                                       // throws when the two disagree about a net
    if (machine.wave && machine.wave !== last) {
      last = machine.wave;
      cycles++;
      events += last.count;
      for (let i = 1; i < last.count; i++) if (last.time[i] < last.time[i - 1]) unsorted++;
      for (let k = 1; k < LOOKS; k++) {
        machine.wavePs = (last.end * k) / LOOKS;
        machine.advance(0);
        if (machine.wordNow("sum") === machine.engine.words[machine.engine.busWord.sum]) continue;
        halfway++;
        assert.ok(machine.settling(nets), "a sum that is not the final one is said to be settled");
      }
      machine.wavePs = last.end;                                   // let it finish at once
      machine.waveFor = 1;
      machine.advance(0);
      const wrong = wrongNets(machine).map((id) => machine.chip.nets[id]);
      assert.deepEqual(wrong, [], `cycle ${cycles}`);
      assert.ok(!machine.settling(nets), "the wave is over and the sum is still said to change");
    }
  }
  console.log(`  ${cycles} cycles, ${events} events, a sum on its way ${halfway} times`);
  assert.ok(halfway > cycles, "nobody ever sees the sum change");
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
    for (let k = 0; k < 50; k++) {
      const { engine } = machine, from = engine.state.time, asleep = engine.words[engine.busWord.stall] & 1;
      machine.step();
      for (let i = 0; i < 40 && !machine.paused; i++) machine.advance(0.05);
      const passed = engine.state.time - from;
      assert.ok(machine.paused, "still running after one step");
      // A step out of sleep goes to the first instruction after the next tick.
      if (asleep) assert.ok(passed > 1 && passed <= TICK + 1 && !(engine.words[engine.busWord.stall] & 1), `${passed} cycles in a step out of sleep`);
      else assert.equal(passed, 1);
    }
  }
});

test("slow motion can begin in any cycle", async () => {
  const { machine, demo, program } = await boot({ slow: true }), { engine, waves } = machine, seen = new Map();
  demo.begin(4 * CLOCK);
  while (!machine.keys) machine.run(1000);                              // so that the program has something to do
  const asleep = () => engine.words[engine.busWord.stall] & 1;
  machine.run(TICK - (engine.state.time % TICK) - 1);
  while (asleep()) machine.run(1);
  // Every cycle of one tick: calls, loads, stores, the keys. Engine T takes over in each of
  // them, and plays the one that follows.
  for (let k = 0; k < 80 && !asleep(); k++) {
    const regs = engine.regs.slice();
    machine.run(1);
    waves.inject(engine.words, regs, engine.ram);                       // throws if it does not fit
    waves.setKeys(machine.keys);
    const kind = program.asm[engine.words[engine.busWord.pc] >>> 2].split(" ")[0], here = engine.save();
    seen.set(kind, (seen.get(kind) ?? 0) + 1);
    engine.run(1);
    waves.cycle();
    assert.deepEqual(waves.differences(engine.words), [], `after ${kind}`);
    engine.restore(here);
  }
  console.log(`  began with ${[...seen].map(([kind, n]) => `${n} ${kind}`).join(", ")}`);
  assert.ok(seen.get("lw") >= 3 && seen.get("sw") >= 3, "no loads and stores among them");
});

test("a program that halts stops the machine, not the page", async () => {
  const { machine } = await boot({ slow: true }), image = compile("fun main():\n  halt()\n");
  machine.recorded = null;
  for (const rate of [CLOCK, 1000, 2]) {
    machine.restart(image);
    machine.rate = CLOCK;
    if (rate === 2) while (!machine.engine.state.halted) { machine.engine.run(1); }
    machine.advance(0.05);
    machine.rate = rate;
    for (let i = 0; i < 30; i++) machine.advance(0.1);                  // must come back
    assert.equal(machine.engine.state.halted, 1);
    machine.step();
    machine.advance(0.1);
    machine.paused = false;
  }
});

test("below real time the machine sleeps for a quarter of a second at most", async () => {
  const { machine } = await boot(), { engine } = machine, { words, busWord } = engine;
  machine.recorded = null;
  // A program that does nothing but sleep. How many cycles is it awake in every tick?
  machine.restart(compile("fun main():\n  while 1:\n    sleep()\n"));
  const asleep = () => words[busWord.stall] & 1, toTick = () => { do engine.run(1); while (engine.state.time % TICK); };
  toTick();
  let awake = 0;
  for (let k = 0; k < TICK; k++) { engine.run(1); if (!asleep()) awake++; }
  assert.ok(awake > 1 && awake < 20);
  for (const rate of [30000, 2000, 40]) {
    machine.rate = rate;
    const from = engine.state.time, seconds = 20;
    for (let i = 0; i < 60 * seconds; i++) machine.advance(1 / 60);
    const ticks = (engine.state.time - from) / TICK, expected = seconds / (0.25 + awake / rate);
    console.log(`  ${rate} cycles per second: ${ticks.toFixed(1)} ticks in ${seconds} s, awake for ${awake} cycles in each`);
    assert.ok(Math.abs(ticks - expected) < 0.03 * expected, `${ticks} ticks instead of ${expected}`);
  }
});

test("only wires that really switched flash up, and none for viewers who want no movement", async () => {
  const { machine, demo } = await boot(), { engine, netId, netWord, netBit, spark } = machine;
  demo.begin(5 * CLOCK);
  machine.rate = CLOCK;
  // Watch the engine from outside: what changed in each single cycle that was run by itself.
  const run = machine.run, single = [];
  machine.run = function (n) { const before = engine.words.slice(), done = run.call(this, n); if (n === 1) single.push(engine.words.map((w, i) => w ^ before[i])); return done; };
  let flashes = 0;
  for (let frame = 0; frame < 200; frame++) {
    single.length = 0;
    machine.advance(1 / 60);
    const last = single.at(-1);
    netId.forEach((id, k) => { if (spark[id] === 1) { flashes++; assert.ok(last && (last[netWord[k]] >>> netBit[k]) & 1, machine.chip.nets[id]); } });
  }
  console.log(`  ${(flashes / 200).toFixed(1)} of ${netId.length} wires flash up per frame`);
  assert.ok(flashes / 200 > 0.005 * netId.length && flashes / 200 < 0.2 * netId.length);
  machine.calm = true;
  for (let frame = 0; frame < 60; frame++) { machine.advance(1 / 60); if (frame > 40) assert.ok(netId.every((id) => spark[id] < 0.02)); }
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
