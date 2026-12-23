// The answers in a browser: a click on a pixel, the panel, the visits on the chip, the flight from
// the key to the pixel, and that everything is as before when the answer is closed.
//     node --test web/tests/answer.test.mjs
// The chip is not drawn, except where its light is looked at: drawing takes long without a graphics card.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { open } from "./browser.mjs";

const which = process.env.DATA ?? "standin", CLOCK = 2 ** 20, W = 128;
const PLAYED = 13.9;                              // seconds of the recorded game after which the questions are asked
const FLIGHT = [15, 45];                          // seconds, at least and at most, without the last picture
const SCRIPT = 8;                                 // milliseconds that the page may work for a picture of the flight, without drawing: the median, because other programs run here too
let p, page;

/** Pictures pass, and between them the worker gets time to answer. */
const frames = (seconds, dt = 0.05) => page.evaluate(async ([seconds, dt]) => { for (let t = 0; t < seconds; t += dt) { glass.frame(dt); await new Promise((go) => setTimeout(go, 0)); } }, [seconds, dt]);
const seen = () => page.evaluate(() => {
  const { lenses, travel, machine, camera, marks, answers: { flight }, places } = glass, sign = document.querySelector(".sign.on"), box = (e) => { const { left, top, right, bottom } = e.getBoundingClientRect(); return { left, top, right, bottom }; };
  return { lens: lenses.current, isNow: travel.isNow, cycle: travel.cycle, paused: machine.paused, z: camera.z, home: glass.home().z, grey: marks.grey, state: machine.engine.take().reduce((sum, v) => (Math.imul(sum, 31) + v) | 0, 0), panel: !document.getElementById("panel").hidden, sign: sign && { text: sign.innerText, ...box(sign) }, k: flight.k, isPlaying: flight.isPlaying, whole: places.whole, width: innerWidth, height: innerHeight, scroll: document.documentElement.scrollWidth, error: document.getElementById("error").hidden ? null : document.getElementById("error").innerText };
});
/** A lit pixel whose story begins with a key press and has at least so many steps, as { x, y }. */
async function pixelWith(steps) {
  const found = await page.evaluate(async (steps) => {
    const { past, travel, machine } = glass, { ram } = machine.engine;
    for (let i = 128 * 143; i > 0; i -= 7) {
      if (!((ram[i >> 4] >>> 2 * (i & 15)) & 3) || i % 128 > 78) continue;
      const story = await past.story(travel.cycle, { x: i % 128, y: i >> 7 });
      if (story.steps.length >= steps && story.steps.at(-1).press) return { x: i % 128, y: i >> 7 };
    }
    return null;
  }, steps);
  assert.ok(found, "the recorded game has no such pixel");
  return found;
}
async function ask({ x, y }) {
  const at = await page.evaluate(([x, y]) => { const [a, b, c, d] = glass.places.pixel(x, y); return glass.camera.toScreen((a + c) / 2, (b + d) / 2); }, [x, y]);
  await page.mouse.click(...at);
}
const known = () => page.waitForFunction(() => glass.answers.ways.has(glass.answers.story), null, { timeout: 60000 });

async function start(options) {
  p = await open({ which, width: 1200, height: 800, ...options });
  ({ page } = p);
  await page.evaluate((cycle) => { const { demo, machine, renderer } = glass; renderer.draw = () => {}; demo.begin(cycle); machine.paused = false; for (let i = 0; i < 3; i++) glass.frame(0.016); }, PLAYED * CLOCK);
}

test("an answer, from the click to the end", async (t) => {
  before(() => start());
  after(() => p.close());
  let pixel, first;

  await t.test("a click on a pixel gives its story, and all tests come in", async () => {
    pixel = await pixelWith(3);
    first = await seen();
    await ask(pixel);
    assert.equal((await seen()).paused, true);
    await known();
    const shown = await page.evaluate(({ x, y }) => {
      const { story, ways } = glass.answers, { ram } = glass.machine.engine, i = y * 128 + x, plain = (s) => s.replace(/`/g, ""), $ = (q) => document.querySelector(`#panel ${q}`);
      return { subject: story.subject, colour: (ram[i >> 4] >>> 2 * (i & 15)) & 3, heading: $("h2").innerText, answer: $(".said").innerText, said: plain(story.answer), steps: [...document.querySelectorAll("#panel .go span")].map((s) => s.innerText), told: story.steps.map((s) => plain(s.text)),
        waiting: document.querySelectorAll("#panel .waiting").length, tests: [...document.querySelectorAll("#panel .test")].map((s) => s.innerText), way: ways.get(story)?.instructions, between: $(".between").innerText, follow: !$(".follow").disabled };
    }, pixel);
    assert.deepEqual([shown.subject.x, shown.subject.y, shown.subject.colour], [pixel.x, pixel.y, shown.colour]);
    assert.equal(shown.heading, `Why is this pixel ${["dark", "teal", "amber", "white"][shown.colour]}?`);
    assert.equal(shown.answer, shown.said);
    assert.deepEqual(shown.steps, shown.told);
    assert.equal(shown.waiting, 0);
    assert.ok(shown.tests.every((text) => /^(Tested: |No result: |From the record\. )/.test(text)), shown.tests.join("\n"));
    assert.ok(shown.between.includes(` ${shown.way} instructions`) && shown.follow);
  });

  await t.test("the small screen shows the world without the press, and the count is right", async () => {
    const { counted, said, wrong } = await page.evaluate(async () => {
      const { past, answers: { story }, machine: { engine: { ram } } } = glass, step = story.steps.at(-1), { screen } = await past.check(story, step), canvas = document.querySelector("#panel figure canvas"), { data } = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
      let counted = 0, wrong = 0;
      screen.forEach((other, i) => {
        const isOther = other !== ((ram[i >> 4] >>> 2 * (i & 15)) & 3), [r, g] = [data[4 * i], data[4 * i + 1]];
        counted += isOther;
        wrong += isOther !== (g > r + 5);            // teal where it is another one, grey where it is the same
      });
      return { counted, wrong, said: document.querySelector("#panel figcaption").innerText };
    });
    assert.equal(wrong, 0);
    assert.ok(counted > 0 && said.includes(`${counted.toLocaleString("en")} pixel`), `${counted}: ${said}`);
  });

  await t.test("a click on a step goes to its moment and place, and Escape comes back", async () => {
    await page.click("#panel .go >> nth=1");
    await frames(4);
    const there = await seen(), step = await page.evaluate(() => { const { cycle, result } = glass.answers.story.steps[1]; return { cycle, result }; });
    assert.equal(there.cycle, step.cycle + 1);
    assert.ok(there.z > 3 * there.home && there.sign, "the camera or the words are missing");
    const list = await page.evaluate(() => [...document.querySelectorAll("#panel li[aria-current] .more button span")].map((s) => s.innerText));
    assert.ok(list.length > 0 && list.at(-1).startsWith(`${step.result.value} into `), list.join(" / "));
    // An instruction of the list: its cycle, and its number on the wires.
    await page.click("#panel li[aria-current] .more button >> nth=0");
    await frames(3);
    const other = await seen();
    assert.ok(other.cycle < there.cycle && other.sign.text !== there.sign.text);
    await page.keyboard.press("Escape");
    await frames(3);
    const back = await seen();
    assert.deepEqual([back.isNow, back.state, back.lens, back.sign], [true, first.state, "answer", null]);
    assert.ok(Math.abs(back.z / back.home - 1) < 0.01);
  });

  await t.test("the flight goes through all stations with the light of the whole way, and its last picture stays", async (t) => {
    const all = await page.evaluate(() => {
      const { answers: { flight, story, ways }, marks } = glass, found = ways.get(story), wave = marks.wave;
      glass.waves = [];
      marks.wave = (name, what) => { glass.waves.push({ k: flight.k, steps: what.steps }); return wave.call(marks, name, what); };
      document.querySelector("#panel .follow").click();
      return { kinds: flight.stations.map(({ kind }) => kind), nets: marks.numbersOf(found.links.flatMap(({ nets }) => nets)) };
    });
    assert.deepEqual(all.nets.unknown, []);
    const run = await page.evaluate(async () => {
      const { answers: { flight } } = glass, log = [], worked = []; let time = 0;
      while (flight.isPlaying && time < 120) {
        const t = performance.now();
        glass.frame(0.05);
        worked.push(performance.now() - t);
        time += 0.05;
        const words = document.querySelector(".sign.on"), last = log.at(-1), { kind } = flight.stations[flight.k];
        if (last?.k !== flight.k) log.push({ k: flight.k, kind, at: time, read: 0 });
        if (words) { const r = words.getBoundingClientRect(), now = log.at(-1); now.read += 0.05; now.text = words.innerText; now.inside = r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; }
        await new Promise((go) => setTimeout(go, 0));
      }
      return { log, time, script: worked.sort((a, b) => a - b)[worked.length >> 1] };
    });
    t.diagnostic(run.log.map(({ kind, at, read }) => `${kind} ${at.toFixed(1)} s, read ${read.toFixed(1)}`).join("; "));
    t.diagnostic(`${run.script.toFixed(2)} ms of script for a picture`);
    assert.deepEqual(run.log.map(({ kind }) => kind), all.kinds);
    const flown = run.log.at(-1).at;
    assert.ok(flown > FLIGHT[0] && flown < FLIGHT[1], `${flown} seconds`);
    for (const { kind, text, read, inside } of run.log) assert.ok(text && inside && read > 0.13 * text.split(/\s+/).length, `${kind}: "${text}" for ${read} seconds, ${inside ? "inside" : "outside"}`);
    assert.ok(run.script < SCRIPT, `${run.script} ms of script for a picture`);
    // The light of the last picture runs along every wire of the way.
    const lit = await page.evaluate(() => { const { steps } = glass.waves.at(-1); return Object.fromEntries(["nets", "lines", "bits"].map((k) => [k, [...new Set(steps.flatMap((s) => s[k]))].sort((a, b) => a - b)])); });
    for (const k of ["nets", "lines", "bits"]) assert.deepEqual(lit[k], [...new Set(all.nets[k])].sort((a, b) => a - b), k);
    const end = await seen();
    assert.deepEqual([end.lens, end.isPlaying, end.panel], ["answer", false, false]);
  });

  await t.test("it can be stopped, led by the keys, and left", async () => {
    await page.click("#follow button >> nth=0");
    await frames(3);
    await page.keyboard.press("Space");
    const stopped = await seen();
    await frames(3);
    assert.deepEqual([stopped.isPlaying, (await seen()).k], [false, stopped.k]);
    await page.keyboard.press("ArrowRight");
    await frames(1);
    assert.equal((await seen()).k, stopped.k + 1);
    await page.click("#follow > button:last-child");
    await frames(3);
    const back = await seen();
    assert.deepEqual([back.panel, back.lens, back.isNow, back.sign], [true, "answer", true, null]);
    assert.ok(await page.evaluate(() => document.querySelector("#panel .said").innerText.startsWith("Because")));
  });

  await t.test("closing it puts everything back", async () => {
    await page.click("#panel .go >> nth=2");
    await frames(2);
    await page.click("#panel header button");
    await frames(0.02, 0.02);                      // one picture: the lens closes, and the machine has not gone on yet
    const back = await seen();
    assert.deepEqual([back.lens, back.isNow, back.state, back.paused, back.grey, back.sign], [null, true, first.state, first.paused, 0, null]);
    assert.deepEqual(await page.evaluate(() => glass.strip.ticks ?? []), []);
  });

  await t.test("a key of the game ends the answer, and the game gets it", async () => {
    await frames(3);
    await page.evaluate(() => glass.speed(null));
    await ask(pixel);
    await page.waitForFunction(() => glass.answers.story);
    await page.keyboard.down("ArrowLeft");
    await frames(0.1);
    const { lens, paused } = await seen(), keys = await page.evaluate(() => glass.machine.engine.state.keys);
    await page.keyboard.up("ArrowLeft");
    assert.deepEqual([lens, paused, keys], [null, false, 1]);
  });

  await t.test("a number in the working memory has a story too", async () => {
    await frames(0.5);
    await page.evaluate(async () => { glass.show(() => glass.viewOf({ variable: "row" })); });
    await frames(4);
    const at = await page.evaluate(() => { const [x0, y0, x1, y1] = glass.places.resolve({ variable: "row" }); return glass.camera.toScreen((x0 + x1) / 2, (y0 + y1) / 2); });
    await page.mouse.click(...at);
    await known();
    const { heading, value, answer } = await page.evaluate(() => { const { addr } = glass.places.globalByName.get("row"); return { heading: document.querySelector("#panel h2").innerText, value: glass.machine.engine.ram[(addr - 0x20000) >> 2] | 0, answer: document.querySelector("#panel .said").innerText }; });
    assert.equal(heading, `Why is row ${value}?`);
    assert.match(answer, /^(Because|The) /);
  });

  await t.test("a click on a single memory cell asks the same", async () => {
    for (const [place, heading] of [[{ variable: "row" }, /^Why is row \d+\?$/], [{ pixel: [pixel.x, pixel.y] }, /^Why is this pixel (dark|teal|amber|white)\?$/]]) {
      await page.keyboard.press("Escape");
      const at = await page.evaluate((place) => {      // the camera is there at once, so near that single cells can be meant
        const { camera, places } = glass, [x0, y0, x1, y1] = places.resolve(place);
        glass.lenses.close(); camera.stop(); Object.assign(camera, { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: 2.5 }); glass.frame(0.01);
        return camera.toScreen(x0 + (x1 - x0) * 0.4, (y0 + y1) / 2);
      }, place);
      await page.mouse.click(...at);
      await page.waitForFunction(() => glass.lenses.current === "answer" && glass.answers.story);
      assert.match(await page.locator("#panel h2").innerText(), heading);
    }
  });

  assert.deepEqual(p.errors, []);
});

test("on a small phone, without movement", async (t) => {
  before(() => start({ width: 360, height: 640, touch: true, calm: true }));
  after(() => p.close());

  await t.test("the words of every station are inside the window, and the light is there at once", async () => {
    await page.evaluate((subject) => { glass.lenses.open("answer", subject); }, await pixelWith(3));
    await known();
    await frames(0.2);
    assert.equal((await seen()).scroll, 360);
    await page.evaluate(() => { document.querySelector("#panel .follow").click(); });
    const n = await page.evaluate(() => glass.answers.flight.stations.length);
    for (let k = 0; k < n; k++) {
      await page.evaluate((k) => { document.querySelectorAll("#follow li button")[k].click(); }, k);
      await page.waitForFunction((k) => { glass.frame(0.02); return glass.answers.flight.k === k && document.querySelector(".sign.on"); }, k);
      const { sign, scroll, width, height } = await seen(), bar = await page.locator("#follow").boundingBox();
      assert.ok(sign.left >= 0 && sign.right <= width && sign.top >= 0 && sign.bottom <= bar.y + 1 && bar.y + bar.height <= height && bar.x >= 0 && bar.x + bar.width <= width && scroll === width, `station ${k}: ${JSON.stringify({ sign, bar, scroll })}`);
    }
  });
  assert.deepEqual(p.errors, []);
});
