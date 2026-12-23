// Going through the machine's past:   node --test web/tests/travel.test.mjs
//
// The page's own machine, its record and the worker behind it, in node, without a browser.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { Worker } from "node:worker_threads";
import { TICK_CYCLES, Trace } from "../../emu/machine.mjs";
import { History } from "../../why/history.mjs";
import { collect } from "../files.mjs";
import { CLOCK, TICK } from "../src/engine.js";
import { Past } from "../src/past.js";
import { Travel } from "../src/travel.js";
import { boot, dice, which } from "./node.mjs";

const SECONDS = 12;                              // of the recorded game, before the present
let machine, engine, demo, past, travel, worker, history;

before(async () => {
  const files = collect(which), json = (name) => JSON.parse(files[name].toString());
  ({ machine, demo } = await boot({ slow: true }));
  ({ engine } = machine);
  worker = new Worker(new URL("./worker.mjs", import.meta.url), { workerData: "../src/past-worker.js" });
  const page = { postMessage: (...message) => worker.postMessage(...message) };
  worker.on("message", (data) => page.onmessage({ data }));
  worker.on("error", (error) => { throw error; });
  past = machine.past = Past.start({ program: machine.program, netlist: json("netlist.json"), gates: json("gates.json"), fets: json("fets.json"), wasm: Uint8Array.from(files["gates.wasm"]).buffer }, page);
  travel = new Travel(machine, past);
  demo.begin(SECONDS * CLOCK);
  for (let frame = 0; frame < 60; frame++) { machine.advance(1 / 60); past.follow(engine); }
  // The same run on engine E alone, to compare with.
  history = new History(machine.program);
  for (const [cycle, bits] of past.keyEvents) { history.advance(cycle - history.cycle); history.setKeys(bits); }
  history.advance(engine.cycle - history.cycle);
});
after(() => worker?.terminate());

const isRight = () => engine.isIn(history.stateAt(engine.cycle).snapshot());
const image = () => engine.take().join();
/** The machine goes on until it stands, or until this has been true. */
const until = (done, dt = 0.02) => { for (let k = 0; !done() && k < 1e5; k++) machine.advance(dt); };

test("a hundred times back and forward: every moment always looks the same", async () => {
  const random = dice(11), now = engine.cycle, present = image(), seen = new Map(), cycles = Array.from({ length: 25 }, () => 2 + random(now - 3));
  machine.rate = CLOCK;
  for (let k = 0; k < 100; k++) {
    const cycle = cycles[random(cycles.length)];
    await travel.to(cycle);
    assert.equal(engine.cycle, cycle);
    assert.ok(machine.paused && !travel.isNow);
    assert.ok(isRight(), `another state than engine E in cycle ${cycle}`);
    const wires = [...engine.words].join();
    assert.equal(seen.get(cycle) ?? wires, wires, `other values on the wires in cycle ${cycle}`);
    seen.set(cycle, wires);
    if (random(3) === 0) { travel.resume(); machine.advance(0.05); assert.ok(isRight(), "the replay went another way"); machine.paused = true; }
    if (random(5) === 0) { travel.back(); assert.equal(image(), present, "the present has changed"); machine.paused = true; }
  }
  travel.back();
  assert.equal(engine.cycle, now);
  assert.equal(image(), present);
  assert.equal(past.compared.differences, 0);
});

test("only the latest wish counts, and going back to the present ends the journey", async () => {
  const now = engine.cycle, seen = [];
  machine.paused = true;
  travel.changed = () => seen.push(travel.cycle);
  const all = Array.from({ length: 50 }, (_, k) => travel.to(now - 1000 * (k + 1)));
  await Promise.all(all);
  assert.equal(engine.cycle, now - 50000);
  assert.ok(seen.length < 10, `${seen.length} moments were shown for 50 movements`);
  const late = travel.to(now - 9e6);
  travel.back();
  await late;
  assert.ok(travel.isNow && engine.cycle === now);
  travel.changed = () => {};
});

test("one instruction back and forward: the cycles in which engine E carries one out, and no others", async () => {
  // Some cycles before a tick, so that the machine is working, asleep, and working again.
  const trace = new Trace(4 * TICK), from = history.machine.cycle - 2.5 * TICK, start = Math.round(from), e = history.stateAt(start);
  history.follow(e, engine.cycle, undefined, (n) => e.runTraced(n, trace));
  const cycles = [...trace.cycle.subarray(0, trace.count)];
  assert.ok(cycles.some((c, i) => i && c - cycles[i - 1] > 1000), "the machine never slept");
  for (const rate of [CLOCK, 2]) {
    travel.back();
    machine.rate = rate;
    machine.paused = true;
    const last = cycles.length - 1, steps = Math.min(last, rate === 2 ? 150 : 600);
    await travel.byInstructions(-1);
    for (let k = 0; k < steps; k++) {
      assert.equal(engine.shown, cycles[last - k], `step ${k} back`);
      assert.equal(engine.cycle, engine.shown + 1);
      assert.ok(isRight());
      machine.advance(0.02);
      assert.ok(machine.paused);
      await travel.byInstructions(-1);
    }
    for (let k = steps - 1; k >= 0; k--) {
      travel.byInstructions(1);
      until(() => machine.paused);
      assert.equal(engine.shown, cycles[last - k], `step forward again, ${k} before the end`);
      assert.ok(isRight());
    }
    // Quick presses are not lost.
    const quick = [1, 2, 3].map(() => travel.byInstructions(-1));
    await Promise.all(quick);
    assert.equal(engine.shown, cycles[last - 3]);
  }
  travel.back();
});

test("one tick back and forward: finished pictures, one after the other", async () => {
  machine.rate = CLOCK;
  machine.paused = true;
  const now = engine.cycle, places = [];
  for (let k = 0; k < 30; k++) {
    await travel.byTicks(-1);
    assert.equal((engine.state.time % TICK_CYCLES), TICK - 2, "not at the end of a tick");
    assert.ok(!machine.awake);
    places.push(engine.cycle);
  }
  assert.ok(places.every((c, k) => !k || places[k - 1] - c === TICK));
  for (let k = 28; k >= 0; k--) { await travel.byTicks(1); assert.equal(engine.cycle, places[k]); }
  await travel.byTicks(-1);
  await Promise.all([travel.byTicks(-1), travel.byTicks(-1)]);
  assert.equal(engine.cycle, places[3]);
  // Forward in the present: the game goes on by a tick, and stands.
  travel.back();
  machine.paused = true;
  await travel.byTicks(1);
  assert.ok(travel.isNow && machine.paused && engine.cycle > now && engine.cycle <= now + 2 * TICK);
  assert.ok(!machine.awake);
  past.follow(engine);
  history.advance(engine.cycle - history.cycle);
});

test("a replay presses the recorded keys again, at any speed, and comes to the present it has left", async () => {
  for (const [rate, seconds] of [[CLOCK, 3], [16 * CLOCK, 9], [CLOCK / 4, 0.5], [2000, 0.02]]) {
    machine.rate = CLOCK;
    machine.paused = true;
    const now = engine.cycle, left = image();
    await travel.to(now - seconds * CLOCK);
    machine.rate = rate;
    travel.resume();
    let atEnd = null;
    travel.changed = () => { atEnd ??= image(); };
    until(() => travel.isNow, 0.02);
    assert.equal(atEnd, left);
    assert.ok(!machine.paused, "at speed the game goes on from the present");
    travel.changed = () => {};
    machine.paused = true;
    past.follow(engine);
  }
  await past.state(past.now);
  assert.equal(past.compared.differences, 0);
});

test("slow motion in the past: every cycle by itself, and it stops at the present", async () => {
  machine.rate = CLOCK;
  machine.paused = true;
  // The last instructions before the present, and the sleep behind them.
  await travel.byTicks(-1);
  const goal = past.now;
  await travel.byInstructions(-1);
  for (let k = 0; k < 20; k++) await travel.byInstructions(-1);
  machine.rate = 8;
  const shown = [];
  let last = null;
  travel.resume();
  until(() => { if (machine.wave && machine.wave !== last) { last = machine.wave; shown.push(engine.shown); } return machine.paused; }, 0.01);
  assert.ok(travel.isNow && engine.cycle === goal, `it stopped in cycle ${engine.cycle}, the present is ${goal}`);
  assert.ok(shown.length >= 20, `only ${shown.length} cycles were played`);
  for (let k = 0; k < 30; k++) machine.advance(0.05);
  assert.equal(engine.cycle, goal, "it did not stay there");
  assert.ok(machine.waves.differences(engine.words).length === 0);
});

test("standing still means standing still, in slow motion too", async () => {
  const random = dice(5);
  for (let k = 0; k < 12; k++) {
    machine.rate = CLOCK;
    const cycle = past.now - 3 - random(6 * CLOCK);
    await travel.to(cycle);
    machine.rate = 1;
    for (let i = 0; i < 20; i++) machine.advance(0.05);
    assert.equal(engine.cycle, cycle, "the machine moved while it was looked at");
    assert.ok(isRight());
    // Every wire shows the value of this cycle, and the memory what was in it before its end.
    const { words, ram } = engine;
    machine.netId.forEach((id, i) => assert.equal(machine.goal[id], (words[machine.netWord[i]] >>> machine.netBit[i]) & 1, machine.chip.nets[id]));
    for (let i = 0; i < 49152; i++) assert.equal(machine.bitGoal[i], (ram[i >> 5] >>> (i & 31)) & 1);
    assert.ok(machine.synced && machine.goal.every((v) => v === 0 || v === 1), "engine T has not taken over");
  }
  travel.back();
});

test("who has gone back can play on from there", async () => {
  machine.rate = CLOCK;
  const before = past.presses.length;
  await travel.to(past.now - 3 * CLOCK);
  const from = engine.cycle;
  travel.playOn();
  demo.end();
  past.hand("you");
  assert.ok(travel.isNow && !machine.paused && past.now === from);
  machine.setKeys(1);
  for (let k = 0; k < 30; k++) { machine.advance(1 / 60); past.follow(engine); if (k === 10) machine.setKeys(0); }
  await past.state(past.now);
  const press = past.presses.at(-1);
  assert.ok(past.presses.length <= before + 1);
  assert.deepEqual([press.key, press.down, past.playerOf(press)], [0, from, "you"]);
  assert.equal(past.compared.differences, 0);
});
