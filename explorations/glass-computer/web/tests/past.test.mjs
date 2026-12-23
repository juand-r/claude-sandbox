// The past in a real browser: the worker follows the page's engine, finds no difference,
// goes back to any moment, and answers. Needs playwright with Chromium.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { after, before, test } from "node:test";
import { serve } from "../serve.mjs";

const { chromium } = createRequire(import.meta.url)("playwright");
const which = process.env.DATA ?? "standin", SECOND = 2 ** 20;
let server, browser, page;

before(async () => {
  server = await serve(0, which);
  browser = await chromium.launch();
  page = await browser.newPage();
  page.on("pageerror", (error) => { throw error; });
  const address = `http://127.0.0.1:${server.address().port}`;
  await page.goto(`${address}/tests/empty.html`);
  await page.evaluate(async () => {
    const [{ loadAll }, { startGates }, { Machine }, { Demo }, { Past }, { Travel }] = await Promise.all(["data", "engine", "sim", "demo", "past", "travel"].map((name) => import(`/src/${name}.js`)));
    const data = await loadAll(), machine = new Machine(data.chip, await startGates(data), data.program), past = Past.start(data);
    machine.past = past;
    const demo = machine.recorded = new Demo(machine, data.demo), travel = new Travel(machine, past);
    globalThis.t = { data, machine, past, demo, travel };
  });
});
after(async () => { await browser?.close(); server?.close(); });

test("the worker follows and finds no difference", async (t) => {
  const seen = await page.evaluate(async (SECOND) => {
    const { machine, past, demo } = globalThis.t;
    demo.begin(5 * SECOND);
    past.follow(machine.engine);
    for (let frame = 0; frame < 600; frame++) { machine.run(Math.min(17476, machine.recorded.room())); past.follow(machine.engine); }
    await past.state(past.now);                   // everything before it has been worked on now
    return { compared: past.compared, now: past.now, presses: past.presses.length, cycle: machine.engine.cycle };
  }, SECOND);
  t.diagnostic(JSON.stringify(seen));
  assert.equal(seen.compared.differences, 0);
  assert.ok(seen.compared.times > 100 && seen.compared.cycles > 5 * SECOND);
  assert.ok(seen.presses > 5);
});

test("a difference is found", async () => {
  const found = await page.evaluate(async () => {
    const { machine, past } = globalThis.t, { engine } = machine;
    engine.ram[1500] ^= 4;
    machine.run(1);
    past.follow(engine);
    await past.state(past.now);
    engine.ram[1500] ^= 4;
    return past.compared;
  });
  assert.equal(found.differences, 1);
  assert.deepEqual(found.first.what, ["RAM word 1500"]);
});

test("back to earlier moments, and forward again", async () => {
  const states = await page.evaluate(async () => {
    const { machine, past, travel } = globalThis.t, { engine } = machine, now = engine.cycle, present = [...engine.take()].join(), seen = [];
    for (const back of [1, 100, 16384, 3000000, 500]) {
      await travel.to(now - back);
      const there = [...engine.take()].join(), { cycle } = engine;
      machine.paused = false;
      travel.resume();
      let steps = 0;
      while (!travel.isNow && steps++ < 1e5) machine.run(50000);
      seen.push({ back, cycle: now - cycle, moved: there !== present, same: [...engine.take()].join() === present, now: engine.cycle === now });
    }
    return seen;
  });
  for (const { back, cycle, same, now } of states) { assert.equal(cycle, back); assert.ok(same && now, `after ${back} cycles back`); }
  assert.ok(states.some(({ moved }) => moved));
});

test("a story, its checks, the way through the gates, the screen by cause and two worlds", async (t) => {
  const seen = await page.evaluate(async () => {
    const { machine, past, data: { program } } = globalThis.t, { engine } = machine, times = {};
    const timed = async (name, promise) => { const start = performance.now(), result = await promise; times[name] = Math.round(performance.now() - start); return result; };
    const map = await timed("causes", past.causes(past.now)), lit = (i) => (engine.ram[i >> 4] >>> 2 * (i & 15)) & 3, at = map.owner.findIndex((o, i) => o >= 0 && lit(i));
    const story = await timed("story", past.story(past.now, { x: at % 128, y: Math.floor(at / 128) }));
    const checks = [];
    for (const step of story.steps) checks.push(await timed("check", past.check(story, step)));
    const chain = await timed("chain", past.chain(story));
    const press = map.presses[map.owner[at]], split = await timed("split", past.split(press));
    const firsts = await timed("firsts", split.firsts()), curve = await timed("curve", split.curve()), both = await timed("both", split.both(past.now));
    return { times, answer: story.answer, steps: story.steps.length, outcomes: checks.map((c) => c?.outcome ?? null), chain: { gates: chain.gates, instructions: chain.instructions, transistors: chain.transistors }, firsts: Object.keys(firsts), curve: curve.length, screens: both.screens.map((s) => s.length), present: both.a.ram.every((w, i) => w === engine.ram[i]) };
  });
  t.diagnostic(JSON.stringify(seen));
  assert.ok(seen.steps > 0 && seen.curve > 10 && seen.present);
});

test("a question can be taken back", async () => {
  const name = await page.evaluate(async () => {
    const { past } = globalThis.t, question = past.causes(past.now);
    question.cancel();
    return question.then(() => "answered", (error) => error.name);
  });
  assert.equal(name, "Cancelled");
});

test("the past is cut, and the run goes on with new keys", async () => {
  const seen = await page.evaluate(async () => {
    const { machine, past, travel, demo } = globalThis.t, { engine } = machine, before = past.presses.length;
    demo.end();
    await travel.to(past.now - 3e6);
    const from = engine.cycle, times = past.compared.times;
    travel.playOn();
    past.hand("you");
    machine.setKeys(2);
    for (let k = 0; k < 100; k++) { machine.run(20000); past.follow(engine); if (k === 20) machine.setKeys(0); }
    await past.state(past.now);
    return { from, before, now: past.presses.length, last: past.presses.at(-1), who: past.playerOf(past.presses.at(-1)), differences: past.compared.differences, times: past.compared.times - times };
  });
  assert.equal(seen.last.down, seen.from);
  assert.equal(seen.who, "you");
  assert.equal(seen.differences, 1);             // the one that was planted above
});
