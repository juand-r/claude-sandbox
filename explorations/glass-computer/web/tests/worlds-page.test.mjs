// Two worlds in the page itself, in a real browser: the opening, the slider, another key, both worlds
// running on, and the other world as the one in which the game goes on.
//
//   node --test web/tests/worlds-page.test.mjs
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { open } from "./browser.mjs";

const which = process.env.DATA ?? "standin", SMALL = { which, width: 900, height: 700 }, SECOND = 2 ** 20;

test("two worlds", async (t) => {
  let p, page;
  /** Lets the page draw n pictures. Between two of them it can hear from its worker. */
  const frames = (n, dt = 0.05) => page.evaluate(async ([n, dt]) => { for (let k = 0; k < n; k++) { glass.frame(dt); await new Promise((done) => setTimeout(done, 0)); } }, [n, dt]);
  const until = async (what, dt = 0.05, most = 400) => {
    for (let k = 0; k < most; k++) { if (await page.evaluate(what)) return; await frames(1, dt); }
    assert.fail(`This never happened: ${what}. ${await page.evaluate(() => document.getElementById("error").textContent)}`);
  };
  const click = (text) => page.evaluate((text) => { const b = [...document.querySelectorAll("#panel button")].find((b) => b.textContent === text); if (!b) throw new Error(`There is no button "${text}"`); b.click(); }, text);
  const openLens = async (change) => {
    await page.evaluate(({ n, instead }) => { const { past, lenses } = glass; void lenses.open("worlds", { press: past.presses.at(-n), instead }); }, { instead: null, ...change });
  };
  const learned = () => until(() => { const w = glass.worlds.lens; return !!w.end && w.moments.length > 1 && !w.going && !w.learning; });
  const text = () => page.evaluate(() => document.querySelector("#panel .worlds").textContent);
  /** World b on the page's second engine against the worker, which works it out on engine E. */
  const sameAsWorker = () => page.evaluate(async () => {
    const { twin, split } = glass.worlds.lens, { other, machine: { engine } } = twin, { a, b } = await split.both(engine.cycle);
    return { inStep: twin.inStep, cycle: engine.cycle, a: a.ram.every((v, i) => v === engine.ram[i]), b: b.ram.every((v, i) => v === other.ram[i]) && b.regs.every((v, i) => i === 0 || v === other.regs[i]) };
  });

  before(async () => {
    p = await open(SMALL);
    ({ page } = p);
    // The picture itself is not looked at here, and takes most of the time.
    await page.evaluate(() => { glass.renderer.draw = glass.renderer.setValues = () => {}; });
    await frames(40);
  });
  after(() => p.close());

  await t.test("the opening goes from the pad to the present in about sixteen seconds, and then shows the panel", async () => {
    // At speed a pause lets the program finish its work of this tick. The time after that is the present.
    await page.evaluate(() => { glass.machine.paused = true; });
    await frames(1);
    const before = await page.evaluate(() => ({ now: glass.past.now, presses: glass.past.presses.length }));
    await openLens({ n: 6 });
    const seen = [];
    let seconds = 0, planned = 0;                      // the film waits when the worker is not ready, and here time runs faster than the worker
    for (; seconds < 40; seconds += 0.1) {
      await frames(1, 0.1);
      const now = await page.evaluate(() => { const { film, twin } = glass.worlds.lens; return film && { id: film.scenes[film.k]?.id, cycle: glass.machine.engine.cycle, inStep: !twin?.other.words || twin.inStep, said: document.getElementById("caption").textContent, planned: film.scenes.reduce((sum, { seconds }) => sum + seconds, 0), wires: document.querySelector("#growth .values b").textContent, panel: !document.getElementById("panel").hidden }; });
      if (!now) break;
      if (now.id && (seen.at(-1)?.id !== now.id || seen.at(-1).said !== now.said)) seen.push(now);
      planned = now.planned;
      assert.equal(now.panel, false);
    }
    t.diagnostic(`${planned.toFixed(1)} seconds, shown in ${seconds.toFixed(1)}: ${seen.filter(({ said }) => said).map(({ id, said }) => `${id}: ${said}`).join(" | ")}`);
    assert.deepEqual([...new Set(seen.map(({ id }) => id))], ["question", "wire", "flipflops", "ways", "spread", "end"]);
    assert.ok(planned > 14 && planned < 18, `${planned} seconds`);
    assert.ok(seen.every(({ cycle }, i) => i === 0 || cycle >= seen[i - 1].cycle), "time goes forward");
    const after = await page.evaluate(() => ({ now: glass.past.now, presses: glass.past.presses.length, cycle: glass.machine.engine.cycle, paused: glass.machine.paused, open: glass.ui.open, caption: document.getElementById("caption").hidden, title: document.querySelector("#panel h3").textContent }));
    assert.deepEqual(after, { ...before, cycle: before.now, paused: true, open: "worlds", caption: true, title: "What if it had not?" });
  });

  await t.test("the slider moves both worlds, and the marks are places to go to", async () => {
    await learned();
    for (const by of [-0.1, -0.3, 0.05]) {
      await page.evaluate((by) => glass.worlds.lens.growth.nudge(by), by);
      await until(() => !glass.worlds.lens.going);
      const now = await sameAsWorker();
      assert.deepEqual(now, { inStep: true, cycle: now.cycle, a: true, b: true });
    }
    const marks = await page.evaluate(() => glass.worlds.lens.moments.map(({ cycle, title }) => ({ cycle, title })));
    assert.equal(marks.length, 4);
    for (const [i, { cycle }] of marks.entries()) {
      await page.evaluate((i) => document.querySelectorAll("#growth .marks button")[i].click(), i);
      await until(() => !glass.worlds.lens.going && !glass.camera.moving);
      await frames(2);
      assert.equal(await page.evaluate(() => glass.machine.engine.shown), cycle);
      assert.equal(await page.evaluate(() => document.querySelector("#panel li[aria-current] b").textContent), String(i + 1));
    }
    t.diagnostic(`marks: ${marks.map(({ title }) => title).join(", ")}`);
  });

  await t.test("the arrow keys move the slider while time stands, and cut nothing off", async () => {
    const before = await page.evaluate(() => ({ cycle: glass.machine.engine.cycle, now: glass.past.now, presses: glass.past.presses.length }));
    await page.keyboard.press("ArrowLeft");
    await until(() => !glass.worlds.lens.going);
    const after = await page.evaluate(() => ({ cycle: glass.machine.engine.cycle, now: glass.past.now, presses: glass.past.presses.length, open: glass.lenses.current }));
    assert.ok(after.cycle < before.cycle);
    assert.deepEqual([after.now, after.presses, after.open], [before.now, before.presses, "worlds"]);
  });

  await t.test("another key in place of the press", async () => {
    const key = await page.evaluate(() => { const row = [...document.querySelectorAll("#panel .instead button")]; const b = row.find((b) => b.getAttribute("aria-pressed") === "false"); b.click(); return b.textContent; });
    await learned();
    assert.match(await text(), new RegExp(`What if it had been the ${key} key\\?`));
    const now = await sameAsWorker();
    assert.deepEqual(now, { inStep: true, cycle: now.cycle, a: true, b: true });
    await click("nothing");
    await learned();
    assert.match(await text(), /What if it had not\?/);
  });

  await t.test("both worlds run on, up to the present and further, and the numbers follow", async () => {
    const before = await page.evaluate(() => glass.past.now);
    await click("Let both worlds run on");
    await until(() => glass.travel.isNow && glass.past.now > glass.worlds.lens.points[0].cycle + 5 * 2 ** 20, 0.05, 900);
    await page.evaluate(() => { glass.machine.paused = true; });
    await frames(3);
    const now = await sameAsWorker(), { until: end, pixels, shown } = await page.evaluate(() => { const w = glass.worlds.lens; return { until: w.until, pixels: w.twin.count().pixels, shown: document.querySelectorAll("#growth .values b")[2].textContent }; });
    assert.deepEqual(now, { inStep: true, cycle: now.cycle, a: true, b: true });
    assert.ok(now.cycle > before && end === now.cycle);
    assert.equal(shown, pixels.toLocaleString("en-US"));
    t.diagnostic(`from ${(before / SECOND).toFixed(2)} s to ${(now.cycle / SECOND).toFixed(2)} s, ${pixels} pixels differ`);
  });

  await t.test("while time runs the keys are for both worlds", async () => {
    await page.evaluate(() => { glass.machine.paused = false; });
    await page.keyboard.down("ArrowLeft");
    await frames(6);
    await page.keyboard.up("ArrowLeft");
    await frames(10);
    const now = await page.evaluate(() => { const { past, demo, lenses, worlds: { lens } } = glass, press = past.presses.at(-1); return { key: press.key, by: past.playerOf(press), demo: demo.on, open: lenses.current, other: lens.twin.keysOfB(press.down) & 1 }; });
    assert.deepEqual(now, { key: 0, by: "you", demo: false, open: "worlds", other: 1 });
    await page.evaluate(() => { glass.machine.paused = true; });
    await frames(3);
    const same = await sameAsWorker();
    assert.deepEqual(same, { inStep: true, cycle: same.cycle, a: true, b: true });
  });

  await t.test("the other world becomes the one in which the game goes on", async () => {
    const before = await page.evaluate(() => { const { lens } = glass.worlds, { press } = lens.change; return { down: press.down, key: press.key, cycle: glass.machine.engine.cycle, presses: glass.past.presses.length, other: [...lens.twin.other.ram] }; });
    await click("Go on in this world");
    await until(() => !glass.lenses.current);
    const after = await page.evaluate(() => ({ ram: [...glass.machine.engine.ram], cycle: glass.machine.engine.cycle, presses: glass.past.presses.map(({ down, key }) => [down, key]), paused: glass.machine.paused, twin: !!glass.machine.recorded?.isTwin, grey: glass.marks.grey, strip: document.getElementById("growth").hidden, panel: glass.ui.open }));
    assert.equal(after.presses.length, before.presses - 1);
    assert.ok(!after.presses.some(([down, key]) => down === before.down && key === before.key));
    assert.deepEqual({ paused: after.paused, twin: after.twin, grey: after.grey, strip: after.strip, panel: after.panel }, { paused: false, twin: false, grey: 0, strip: true, panel: null });
    assert.ok(after.ram.every((v, i) => v === before.other[i]), "the memory is that of the other world");
    await frames(20);
    assert.ok(await page.evaluate(() => glass.machine.engine.cycle) > before.cycle, "the game goes on");
  });

  await t.test("a touch ends the opening, and Escape the lens; then the page is as before", async () => {
    await page.evaluate(() => { glass.machine.paused = false; });
    await openLens({ n: 2 });
    await until(() => glass.worlds.lens.film?.k === 1);
    await page.mouse.move(300, 300);
    await page.mouse.down();
    await page.mouse.up();
    await frames(2);
    assert.deepEqual(await page.evaluate(() => [!!glass.worlds.lens.film, glass.ui.open, glass.machine.paused]), [false, "worlds", true]);
    await page.keyboard.press("Escape");
    await frames(2);
    assert.deepEqual(await page.evaluate(() => [glass.lenses.current, glass.ui.open, glass.machine.paused, glass.travel.isNow, !!glass.machine.recorded?.isTwin, glass.marks.grey, document.getElementById("growth").hidden]), [null, null, false, true, false, 0, true]);
    assert.deepEqual(p.errors, []);
  });
});
