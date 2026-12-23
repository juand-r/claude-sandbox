// The first seconds, the screen by cause, what is real here, and all controls, in a real browser.
//
//   node --test web/tests/front.test.mjs            with the stand-in data
//   DATA=build node --test web/tests/front.test.mjs with the real layout
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { Machine } from "../../emu/machine.mjs";
import { play } from "../../emu/runs.mjs";
import { open } from "./browser.mjs";

const which = process.env.DATA ?? "standin", read = (name) => readFileSync(new URL(name, import.meta.url), "utf8");
const TICK = 16384, SECOND = 2 ** 20, W = 128, H = 144, FRAME = 1 / 30, KEYS = 6;
const SIZES = [[360, 640, "touch"], [390, 844, "touch"], [844, 390, "touch"], [667, 375, "touch"], [768, 1024, ""], [1024, 700, ""], [1440, 900, ""], [2560, 1440, ""]];

/** Without the picture everything is much faster. The page runs only when frames() is called. */
const blind = (page) => page.evaluate(() => { glass.renderer.draw = glass.renderer.setValues = () => {}; });
const frames = (page, seconds) => page.evaluate(([n, dt]) => { for (let i = 0; i < n; i++) glass.frame(dt); }, [Math.ceil(seconds / FRAME), FRAME]);
const ring = (page) => page.evaluate(() => {
  const button = document.getElementById("ring"), { ring } = glass.real, r = button.getBoundingClientRect(), { camera, places } = glass;
  return { shown: button.classList.contains("shown"), pixel: ring.pixel, words: button.textContent, hasFocus: document.activeElement === button,
    off: ring.pixel && Math.max(...camera.toScreen(...((p) => [(p[0] + p[2]) / 2, (p[1] + p[3]) / 2])(places.pixel(...ring.pixel))).map((v, i) => Math.abs(v - [r.left + r.width / 2, r.top + r.height / 2][i]))) };
});
const screen = (page) => page.evaluate(() => Array.from({ length: 128 * 144 }, (_, i) => (glass.machine.engine.ram[i >> 4] >>> (2 * (i & 15))) & 3));

test("the first seconds", async (t) => {
  let p;
  before(async () => { p = await open({ which, width: 900, height: 600 }); await blind(p.page); });
  after(() => p.close());

  await t.test("the ring sits on a lit pixel of the piece that moves", async () => {
    await frames(p.page, 1);
    let moves = 0, inside = 0, last = null;
    for (let i = 0; i < 90; i++) {
      await frames(p.page, 0.1);
      const now = { ...(await ring(p.page)), screen: await screen(p.page) };
      if (now.shown) assert.ok(now.screen[W * now.pixel[1] + now.pixel[0]], `pixel ${now.pixel} is dark`);
      // What changes on the screen when the piece moves is the piece. The number of a pixel that belongs to anything else is not among it.
      if (last?.shown) {
        const changed = now.screen.flatMap((v, i) => (v !== last.screen[i] && i % W < 80 ? [[i % W, Math.floor(i / W)]] : []));
        if (changed.length) {
          moves++;
          const [x, y] = last.pixel, xs = changed.map((c) => c[0]), ys = changed.map((c) => c[1]);
          if (x >= Math.min(...xs) && x <= Math.max(...xs) && y >= Math.min(...ys) && y <= Math.max(...ys)) inside++;
        }
      }
      last = now;
    }
    assert.ok(moves > 10, `the piece has moved only ${moves} times`);
    assert.ok(inside > 0.9 * moves, `only at ${inside} of ${moves} moves the ring was on what moved`);
  });

  await t.test("it follows the piece on the window, and leaves while somebody plays", async () => {
    await p.page.evaluate(() => { glass.machine.paused = true; });
    await frames(p.page, 1);
    const { shown, off } = await ring(p.page);
    assert.ok(shown && off < 1, `${off} pixels beside its place`);
    await p.page.keyboard.down("ArrowLeft");
    await frames(p.page, 0.3);
    await p.page.keyboard.up("ArrowLeft");
    await frames(p.page, 1);
    assert.equal((await ring(p.page)).shown, false);
    await frames(p.page, 2.5);
    assert.equal((await ring(p.page)).shown, true);
  });

  await t.test("with the keyboard alone one can ask about any pixel", async () => {
    await p.page.keyboard.press("?");
    const first = await ring(p.page);
    assert.ok(first.shown && first.hasFocus && await p.page.evaluate(() => glass.machine.paused));
    const cycle = await p.page.evaluate(() => glass.machine.engine.cycle);
    for (const key of ["ArrowRight", "ArrowRight", "Shift+ArrowDown", "ArrowUp"]) await p.page.keyboard.press(key);
    await frames(p.page, 0.2);
    const { pixel } = await ring(p.page);
    assert.deepEqual(pixel, [(first.pixel[0] + 2) % W, (first.pixel[1] + 7) % H]);
    assert.equal(await p.page.evaluate(() => glass.machine.engine.cycle), cycle, "the arrow keys have played");
    await p.page.keyboard.press("Escape");
    assert.equal(await p.page.evaluate(() => glass.machine.paused), false);
  });

  await t.test("a click while the piece is painted elsewhere asks about a lit pixel all the same", async () => {
    const found = await p.page.evaluate(() => {
      const { machine, real: { ring }, lenses } = glass, open = lenses.open.bind(lenses), out = [];
      lenses.open = (name, { x, y }) => { machine.paused = true; out.push(ring.colour([x, y])); machine.paused = false; };
      let moved = 0;
      for (let k = 0; k < 4000 && moved < 4; k++) {        // steps of a sixteenth of a tick, so that some end in the middle of the painting
        machine.run(1024);
        if (!machine.awake) { ring.pixel = ring.onPiece(); continue; }
        if (!ring.pixel) continue;
        const before = ring.pixel;
        ring.ask();
        if (String(before) !== String(ring.pixel)) moved++;
      }
      delete lenses.open;
      return { moved, out };
    });
    assert.equal(found.moved, 4, "the piece never moved during a click, so nothing was tested");
    assert.ok(found.out.every((colour) => colour > 0), "the answer would be about a dark pixel");
  });

  await t.test("a click on it asks about its pixel, and after that it is gone", async () => {
    await frames(p.page, 0.5);
    const asked = await p.page.evaluate(() => {
      const { lenses } = glass, open = lenses.open.bind(lenses), log = [];
      lenses.open = (name, what) => { log.push([name, what]); open(name, what); };
      document.getElementById("ring").click();
      delete lenses.open;
      return { log, pixel: glass.real.ring.pixel };
    });
    assert.deepEqual(asked.log, [["answer", { x: asked.pixel[0], y: asked.pixel[1] }]]);
    await frames(p.page, 0.2);
    assert.equal((await ring(p.page)).shown, false);
    await p.page.evaluate(() => glass.lenses.close());
    await frames(p.page, 4);
    assert.equal((await ring(p.page)).shown, false);
    assert.deepEqual(p.errors, []);
  });
});

test("the screen by cause", async (t) => {
  let p, shown, known;
  /** What the page shows: the inks that it gives to the renderer, and the colours of the strip. */
  const seen = () => p.page.evaluate(() => ({ ...globalThis.inks && { owner: Array.from(inks.owner), colours: inks.colours }, strip: glass.strip.colours && [...glass.strip.colours] }));
  before(async () => {
    p = await open({ which, width: 900, height: 600 });
    await blind(p.page);
    await frames(p.page, 1);
    await p.page.evaluate(() => {
      const { marks } = glass, pixels = marks.pixels.bind(marks);
      marks.pixels = (what) => { globalThis.inks = what; pixels(what); };
      document.getElementById("tool-causes").click();
    });
    await p.page.waitForFunction(() => !document.getElementById("legend").classList.contains("working"), null, { timeout: 60000 });
    await frames(p.page, 3);                       // the camera goes closer, so that one can point at a pixel
    shown = await seen();
  });
  after(() => p.close());

  await t.test("every pixel has the last press without which it would look different", async () => {
    // From the definition: every press is left out, and the instruction simulator starts from power-up each time.
    const { program, keys, cycle, time } = await p.page.evaluate(() => ({ program: glass.data.program, keys: glass.past.keyEvents, cycle: glass.travel.cycle, time: glass.machine.engine.state.time }));
    const cycles = cycle - time % TICK + TICK - 1, before = keys.filter(([at]) => at < cycle), machine = new Machine(program);
    const without = (key, down, up) => {
      play(machine, { cycles, keys: before.map(([at, bits]) => [at, at >= down && at < up ? bits & ~(1 << key) : bits]) });
      return Uint8Array.from({ length: W * H }, (_, i) => (machine.ram[i >> 4] >>> (2 * (i & 15))) & 3);
    };
    const now = without(0, Infinity, Infinity), owner = new Array(W * H).fill(null), presses = [];
    for (let key = 0; key < KEYS; key++) before.forEach(([at, bits], i) => {
      if (!((bits >> key) & 1) || ((before[i - 1]?.[1] ?? 0) >> key) & 1) return;
      presses.push({ key, down: at, up: before.slice(i).find(([, b]) => !((b >> key) & 1))?.[0] ?? Infinity });
    });
    presses.sort((a, b) => a.down - b.down);
    for (const press of presses.toReversed()) without(press.key, press.down, press.up).forEach((v, i) => { if (v !== now[i]) owner[i] ??= press; });
    known = { owner, presses, now };
    // The page gives a press two inks: one for its lit pixels, one for its dark ones.
    const names = new Map(shown.strip), wrong = [];
    for (let i = 0; i < W * H; i++) {
      const ink = shown.owner[i], press = owner[i], colour = ink < 0 ? null : shown.colours[ink];
      if (!press) { if (now[i] ? names.values().some((c) => c === colour) || colour === null : ink !== -1) wrong.push(i); } else if (now[i] ? colour !== names.get(presses.indexOf(press)) : colour === null) wrong.push(i);
    }
    t.diagnostic(`${presses.length} presses, ${new Set(owner.filter(Boolean)).size} of them own pixels, ${owner.filter((o, i) => o && now[i]).length} lit and ${owner.filter((o, i) => o && !now[i]).length} dark ones`);
    assert.deepEqual(wrong.slice(0, 5), []);
    assert.ok(owner.some(Boolean));
  });

  await t.test("the strip has the same colours, and younger presses the lighter ones", async () => {
    const light = (hex) => [1, 3, 5].reduce((sum, i, k) => sum + [0.2126, 0.7152, 0.0722][k] * parseInt(hex.slice(i, i + 2), 16), 0);
    const strip = shown.strip.toSorted(([a], [b]) => b - a).map(([, colour]) => light(colour));
    assert.ok(strip.length > 5);
    strip.forEach((v, i) => assert.ok(i === 0 || v <= strip[i - 1] + 1e-9, "an older press is lighter than a younger one"));
  });

  await t.test("pointing at a pixel names its press and lifts all of its pixels", async () => {
    const i = known.owner.findIndex((o, i) => o && known.now[i]), press = known.owner[i], of = (k) => shown.owner.flatMap((ink, i) => (known.owner[i] === known.presses[k] && known.now[i] ? [i] : []));
    const at = await p.page.evaluate(([x, y]) => { const r = glass.places.pixel(x, y); return glass.camera.toScreen((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); }, [i % W, Math.floor(i / W)]);
    await p.page.mouse.move(at[0] - 3, at[1]);
    await p.page.mouse.move(...at);
    await frames(p.page, 0.2);
    const card = await p.page.evaluate(() => document.getElementById("card").textContent), name = ["Left", "Right", "Down", "Turn", "Drop", "Start"][press.key];
    assert.match(card, new RegExp(`^${name} key, .* ago`));
    const now = await seen(), mine = of(known.presses.indexOf(press));
    for (const j of mine) assert.equal(now.colours[now.owner[j]], shown.colours[shown.owner[j]], "a pixel of the press has lost its colour");
    const other = known.owner.findIndex((o, j) => o && o !== press && known.now[j]);
    assert.notEqual(now.colours[now.owner[other]], shown.colours[shown.owner[other]], "the other presses have not stepped back");
  });

  await t.test("a list names the presses, and its numbers of pixels are right", async () => {
    await p.page.mouse.move(2, 598);
    await p.page.evaluate(() => { document.querySelector("#legend .exact").click(); });
    const rows = await p.page.evaluate(() => [...document.querySelectorAll(".presses li small")].map((e) => e.textContent)), counts = new Map();
    known.owner.forEach((o, i) => { if (o) (counts.get(o) ?? counts.set(o, [0, 0]).get(o))[known.now[i] ? 0 : 1]++; });
    const wanted = known.presses.toReversed().filter((o) => counts.has(o)).map((o) => counts.get(o)).map(([lit, dark]) => [lit && `${lit.toLocaleString("en-US")} lit`, dark && `${dark.toLocaleString("en-US")} dark`].filter(Boolean).join(", "));
    assert.deepEqual(rows, wanted);
    await p.page.evaluate(() => glass.ui.closePanel());
  });

  await t.test("a click on a pixel opens its answer", async () => {
    const at = await p.page.evaluate(() => { const r = glass.places.pixel(124, 90); return glass.camera.toScreen((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); });
    await p.page.mouse.click(...at);
    assert.equal(await p.page.evaluate(() => glass.lenses.current), "answer");
    await p.page.evaluate(() => glass.lenses.close());
  });

  await t.test("closing it gives everything back", async () => {
    await p.page.evaluate(() => { glass.machine.paused = false; glass.lenses.open("causes"); });
    await frames(p.page, 0.2);
    await p.page.keyboard.press("Escape");
    const state = await p.page.evaluate(() => ({ lens: glass.lenses.current, grey: glass.marks.grey, inks: globalThis.inks, strip: glass.strip.colours, on: glass.strip.on, about: glass.inspector.about, legend: document.getElementById("legend").hidden, paused: glass.machine.paused }));
    assert.deepEqual(state, { lens: null, grey: 0, inks: null, strip: null, on: null, about: null, legend: true, paused: false });
    assert.deepEqual(p.errors, []);
  });
});

test("what is real here", async (t) => {
  const p = await open({ which, width: 900, height: 600 });
  try {
    await blind(p.page);
    await p.page.click("#tool-real");
    const text = () => p.page.evaluate(() => document.querySelector("#panel .body").innerText), number = async () => Number((await text()).match(/([\d,]+) clock cycles compared so far/)[1].replaceAll(",", ""));
    await frames(p.page, 1);
    await p.page.waitForTimeout(300);
    await frames(p.page, 0.1);
    const early = await number();
    await frames(p.page, 2);
    await p.page.waitForTimeout(500);
    await frames(p.page, 0.1);
    const late = await number(), words = await text(), { checks } = JSON.parse(read("../../results/checks.json"));
    assert.ok(late >= early + SECOND, `the count went from ${early} to ${late} in two seconds`);
    assert.match(words, /\n0 differences/);
    for (const c of checks) {
      assert.equal(words.includes(c.title), c.amount !== null, c.title);
      if (c.amount !== null) assert.ok(words.includes(`${c.amount.toLocaleString("en-US")} ${c.unit}`), c.id);
    }
    const { standin, from } = await p.page.evaluate(() => ({ standin: glass.data.chip.standin, from: glass.data.transistorsFrom }));
    assert.equal(/stand-ins/.test(words), standin);
    assert.equal(/read out of the drawing/.test(words), from === "drawing");
    const known = read("../../docs/prior_work.md"), links = await p.page.evaluate(() => [...document.querySelectorAll("#panel a")].map((a) => [a.href, a.textContent, a.parentElement.textContent.match(/, (\d{4})\./)[1]]));
    assert.ok(links.length >= 5);
    for (const [href, name, year] of links) assert.ok(known.split("\n").some((line) => line.includes(href) && line.includes(name) && line.includes(year)), `${name}, ${year}, ${href} is not in docs/prior_work.md`);
    assert.deepEqual(p.errors, []);
  } finally { await p.close(); }
});

test("the controls", async (t) => {
  /** Everything one can see and press or read around the chip, as rectangles. Words count line by line. */
  const controls = (page) => page.evaluate(() => {
    const parts = ["#intro > *", "#where > *", "#tools > *", "#closer", "#ruler", "#further", "#whole", "#bar", "#clock", "#transport > *", "#player", "#pads > *", "#legend", "#panel", "#strip"].flatMap((s) => [...document.querySelectorAll(s)]);
    const lines = (e) => {
      const out = [], walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), range = document.createRange();
      while (walk.nextNode()) { range.selectNodeContents(walk.currentNode); out.push(...range.getClientRects()); }
      return out;
    };
    return parts.filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true })).flatMap((e) => (e.matches("h1, p") ? lines(e) : [e.getBoundingClientRect()])
      .map((r) => ({ name: e.id || e.textContent.trim().slice(0, 24) || e.dataset.key, x0: r.left, y0: r.top, x1: r.right, y1: r.bottom }))).filter((r) => r.x1 > r.x0 && r.y1 > r.y0);
  });
  for (const touch of [true, false]) await t.test(`nothing lies on anything else, from 360 to 2560 pixels${touch ? ", with fingers" : ""}`, async () => {
    const sizes = SIZES.filter((s) => (s[2] === "touch") === touch), p = await open({ which, touch, width: sizes[0][0], height: sizes[0][1] });
    try {
      await blind(p.page);
      for (const [width, height] of sizes) for (const mode of ["start", "causes", "panel", "answer"]) {
        await p.page.evaluate(() => { glass.lenses.close(); glass.ui.closePanel(); });
        await p.page.setViewportSize({ width, height });
        await p.page.waitForFunction((width) => glass.camera.width === width, width);
        await p.page.evaluate((mode) => { if (mode === "causes") glass.lenses.open("causes"); if (mode === "panel") glass.ui.openPanel("real"); if (mode === "answer") glass.lenses.open("answer", { x: 90, y: 14 }); }, mode);
        await frames(p.page, 2);
        await p.page.evaluate(() => new Promise((go) => requestAnimationFrame(() => requestAnimationFrame(go))));
        await p.page.evaluate(() => document.getAnimations().forEach((a) => a.finish()));
        const list = await controls(p.page), where = `${width} x ${height}, ${mode}`;
        if (mode === "start") {                             // the chip follows the size of the window
          const [z, fit] = await p.page.evaluate(() => [glass.camera.z, glass.camera.fit]);
          assert.ok(z > 0.9 * fit && z < 1.1 * fit, `${where}: the chip has ${(z / fit).toFixed(2)} of the size that fits`);
          for (const pixel of [[1, 1], [78, 1], [126, 1]]) {
            const words = await p.page.evaluate((pixel) => { const { ring } = glass.real; ring.choose(pixel); const { left, top, right, bottom } = ring.words.getBoundingClientRect(); ring.button.blur(); return [left, top, right, bottom]; }, pixel);
            assert.ok(words[0] >= 0 && words[1] >= 0 && words[2] <= width && words[3] <= height, `${where}: the question about pixel ${pixel} is cut: ${words}`);
          }
        }
        const panel = mode === "panel" || mode === "answer" ? list.find((c) => c.name === "panel") : null;
        for (const c of list) assert.ok(c.x0 >= -1 && c.y0 >= -1 && c.x1 <= width + 1 && c.y1 <= height + 1, `${where}: ${JSON.stringify(c)} is cut`);
        list.forEach((a, i) => list.slice(i + 1).forEach((b) => {
          if (panel && width < height && (a === panel || b === panel)) return;              // a sheet may lie on the buttons
          assert.ok(Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) < 1.5 || Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) < 1.5, `${where}: ${JSON.stringify(a)} and ${JSON.stringify(b)}`);
        }));
      }
      assert.deepEqual(p.errors, []);
    } finally { await p.close(); }
  });

  await t.test("the Tab key reaches every button, every button has a name, and one sees where one is", async () => {
    const p = await open({ which, width: 1200, height: 800 });
    try {
      await blind(p.page);
      await frames(p.page, 1);
      const wanted = await p.page.evaluate(() => [...document.querySelectorAll("button, a, input, [tabindex='0']")].filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true })).map((e, i) => (e.dataset.n = String(i))));
      const reached = new Map();
      for (let i = 0; i < wanted.length + 5; i++) {
        await p.page.keyboard.press("Tab");
        const at = await p.page.evaluate(() => {
          const e = document.activeElement, s = getComputedStyle(e), inner = e.id === "ring" ? getComputedStyle(e.querySelector("i")) : s;
          return { n: e.dataset.n, name: e.getAttribute("aria-label") ?? (e.labels?.[0]?.textContent || e.textContent.trim() || e.title), seen: inner.outlineStyle !== "none" && parseFloat(inner.outlineWidth) >= 1 };
        });
        if (at.n !== undefined) reached.set(at.n, at);
      }
      assert.deepEqual(wanted.filter((n) => !reached.has(n)), []);
      for (const at of reached.values()) { assert.ok(at.name, JSON.stringify(at)); assert.ok(at.seen, `the focus on "${at.name}" cannot be seen`); }
    } finally { await p.close(); }
  });

  await t.test("after a click with the mouse the keys play again", async () => {
    const p = await open({ which, width: 900, height: 600 });
    try {
      await blind(p.page);
      await p.page.click("#pause");
      await p.page.click("#pause");
      await p.page.evaluate(() => { const log = globalThis.log = []; const { machine } = glass, set = machine.setKeys.bind(machine); glass.demo.end(); machine.setKeys = (bits) => { log.push(bits); set(bits); }; });
      await p.page.keyboard.down("Space");
      await frames(p.page, 0.2);
      await p.page.keyboard.up("Space");
      await frames(p.page, 0.2);
      assert.equal(await p.page.evaluate(() => glass.machine.paused), false, "the space bar has pressed the button");
      assert.ok((await p.page.evaluate(() => log)).includes(16), "the space bar has not reached the chip");
    } finally { await p.close(); }
  });

  await t.test("text is at least 13 pixels high, and says nothing with an exclamation mark or a long dash", async () => {
    const p = await open({ which, width: 1200, height: 800 });
    try {
      await blind(p.page);
      await frames(p.page, 1);
      for (const step of [() => {}, () => glass.ui.openPanel("real"), () => glass.lenses.open("causes"), () => document.querySelector("#legend .exact").click()]) {
        await p.page.evaluate(step);
        await frames(p.page, 0.5);
        const found = await p.page.evaluate(() => {
          const out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          for (let n = walk.nextNode(); n; n = walk.nextNode()) {
            const e = n.parentElement, text = n.data.trim();
            if (!text || ["SCRIPT", "STYLE"].includes(e.tagName) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
            const size = parseFloat(getComputedStyle(e).fontSize);
            if (size < 13 || /[!\u2014]/.test(text) || getComputedStyle(e).fontStyle !== "normal") out.push([text, size]);
          }
          return out;
        });
        assert.deepEqual(found, []);
      }
    } finally { await p.close(); }
  });
});
