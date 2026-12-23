// "Compute every transistor": the game on engine T alone.   node --test web/tests/alone.test.mjs
//
// The page's own machine, the record of the past and both workers, in node, without a browser.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { Worker } from "node:worker_threads";
import { collect } from "../files.mjs";
import { Alone } from "../src/alone.js";
import { CLOCK, TICK } from "../src/engine.js";
import { Hand } from "../src/hand.js";
import { Past } from "../src/past.js";
import { Travel } from "../src/travel.js";
import { boot, which } from "./node.mjs";

const START = 9 * CLOCK, FRAME = 1 / 60;
const workers = [];
let machine, engine, gates, demo, past, travel, alone, computed = 0;

/** A worker of the page in node, with the face that it has in a browser. */
function worker(name) {
  const inside = new Worker(new URL("./worker.mjs", import.meta.url), { workerData: `../src/${name}-worker.js` }), page = { postMessage: (...message) => inside.postMessage(...message) };
  inside.on("message", (data) => page.onmessage({ data }));
  inside.on("error", (error) => { throw error; });
  workers.push(inside);
  return page;
}
const sleep = (ms) => new Promise((go) => { setTimeout(go, ms); });
/** Pictures pass until this is true. */
async function until(done, what, seconds = 60) {
  for (const end = performance.now() + 1000 * seconds; !done();) {
    if (performance.now() > end) throw new Error(`Waited too long until ${what}, now in cycle ${engine.cycle}`);
    machine.advance(FRAME);
    past.follow(engine);
    await sleep(4);
  }
}
/** Has the worker of the past compared everything so far, and found no difference? */
async function compared() {
  await past.state(past.now);
  assert.deepEqual([past.compared.differences, past.compared.first], [0, null]);
}

before(async () => {
  const files = collect(which), json = (name) => JSON.parse(files[name].toString());
  ({ machine, demo } = await boot({ slow: true }));
  ({ machine: { engine: gates } } = await boot());
  ({ engine } = machine);
  past = machine.past = Past.start({ program: machine.program, netlist: json("netlist.json"), gates: json("gates.json"), fets: json("fets.json"), wasm: Uint8Array.from(files["gates.wasm"]).buffer }, worker("past"));
  travel = new Travel(machine, past);
  machine.hand = new Hand(machine, () => travel.isNow && !demo.on);
  alone = machine.alone = new Alone(machine, worker("alone"));
  demo.begin(START);
  past.follow(engine);
  alone.turn(true);
  await until(() => alone.isReady, "the transistors are loaded");
  // From here on engine G of the page must not compute.
  for (const name of ["run", "settle"]) { const own = engine[name]; engine[name] = function (...args) { computed++; return own.apply(this, args); }; }
});
after(() => { for (const w of workers) w.terminate(); });

test("the recorded game goes on, and engine E finds no difference", async (t) => {
  const from = engine.cycle, change = machine.recorded.nextChange, began = performance.now();
  computed = 0;
  await until(() => engine.cycle > Math.max(change, from + 3 * TICK), "a key has changed and three ticks are over", 120);
  assert.ok(alone.isRunning);
  assert.equal(computed, 0, "engine G has computed something");
  await compared();
  assert.ok(past.keyEvents.some(([cycle]) => cycle === change), "the key has not changed in its cycle");
  t.diagnostic(`${engine.cycle - from} cycles in ${((performance.now() - began) / 1000).toFixed(1)} s, last speed ${Math.round(alone.speed)} per second`);
});

test("every signal that the page shows is what engine G would have, in the same cycle", async () => {
  let looked = 0, awake = 0;
  for (let k = 0; k < 60; k++) {
    const { cycle } = engine;
    await until(() => engine.cycle !== cycle, "the next report");
    if (k === 0 || past.keyEvents.at(-1)[0] >= gates.cycle) { gates.put(engine.snapshot()); continue; }       // a key has changed since the last picture
    gates.run(engine.cycle - gates.cycle);
    assert.deepEqual(gates.words, engine.words);
    assert.deepEqual(gates.before.slice(1), engine.before.slice(1));
    assert.ok(engine.isIn(gates.snapshot()));
    looked++;
    if (machine.awake) awake++;
  }
  assert.ok(looked > 40 && awake > 0, `${looked} pictures compared, ${awake} of them while the program was awake`);
});

test("a pause stands where the picture is, and the game goes on from there", async () => {
  const { cycle } = engine, image = engine.take().join();
  machine.paused = true;
  for (let k = 0; k < 10; k++) { machine.advance(FRAME); past.follow(engine); await sleep(5); }
  assert.equal(engine.cycle, cycle);
  assert.equal(engine.take().join(), image);
  machine.paused = false;
  await until(() => engine.cycle > cycle + TICK, "a tick is over");
  await compared();
});

test("keys of the visitor: each press reaches the pads once and is in the record", async () => {
  demo.end();
  past.hand("you");
  machine.hand.begin();
  const from = past.presses.length;
  // Quick fingers: left, right, left again, turn. Each key waits for its own turn only, so "turn" overtakes the second "left".
  for (const bits of [1, 0, 2, 3, 0, 8, 0]) { machine.hand.hold(bits); machine.advance(FRAME); past.follow(engine); await sleep(7); }
  await until(() => !machine.hand.count && alone.unsaid === null && machine.keys === 0, "all keys have been on the pads", 120);
  const { cycle } = engine;
  await until(() => engine.cycle > cycle + TICK, "the program has seen the last one");
  assert.deepEqual(past.presses.slice(from).map(({ key }) => key), [0, 1, 3, 0]);
  await compared();
});

test("one instruction, and one tick", async () => {
  await until(() => !machine.awake, "the program sleeps");
  machine.paused = true;
  const { cycle } = engine;
  computed = 0;
  await travel.byInstructions(1);
  await until(() => machine.paused, "the instruction is carried out");
  const first = engine.cycle, tick = (c) => Math.floor((c - past.first) / TICK);
  assert.ok(machine.awake && tick(first) === tick(cycle) + 1 && (first - past.first) % TICK < 3, `from ${cycle} to ${first}`);
  await travel.byInstructions(1);
  await until(() => machine.paused, "the instruction is carried out");
  assert.equal(engine.cycle, first + 1);
  await travel.byTicks(1);
  await until(() => machine.paused, "the tick is over");
  assert.ok(!machine.awake && tick(engine.cycle) === tick(first), `${engine.cycle}`);
  assert.equal(computed, 0, "engine G has computed something");
  await compared();
});

test("a moment in the past, played again by engine T, leads to the present", async () => {
  const now = engine.cycle, present = engine.take().join();
  await travel.to(now - 2 * TICK - 99);
  assert.ok(!travel.isNow && machine.paused);
  travel.resume();
  await until(() => travel.isNow, "the present is reached", 120);       // arrive() of travel.js compares the states
  assert.ok(engine.cycle >= now);
  machine.paused = true;
  if (engine.cycle === now) assert.equal(engine.take().join(), present);
  await compared();
});

test("switched off, engine G goes on from the same state", async () => {
  machine.paused = false;
  const { cycle } = engine;
  alone.turn(false);
  machine.advance(FRAME);
  past.follow(engine);
  assert.ok(engine.cycle > cycle + TICK / 2);
  await compared();
  alone.turn(true);
  await until(() => alone.isRunning && engine.cycle > cycle + 2 * TICK, "engine T has taken over again");
  await compared();
});
