// The time strip in a browser, with the mouse, with a finger and with the keyboard alone.
//     node --test web/tests/strip.test.mjs
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { open } from "./browser.mjs";

const which = process.env.DATA ?? "standin", CLOCK = 2 ** 20, TICK = 16384, KEYS = 6;
const LEFT = 36, RIGHT = 20, TOP = 15, PITCH = 9;       // as in strip.js: where the lanes are
const AMBER = [248, 181, 106], GREY = [133, 125, 113];
let p, page, box;

/** Pictures pass. Between them the worker gets time to answer. */
const run = async (frames, dt = 0.02) => { await page.evaluate(([n, dt]) => { for (let i = 0; i < n; i++) glass.frame(dt); }, [frames, dt]); };
const wait = async () => { await page.evaluate(async () => { await glass.travel.going; glass.frame(0.02); }); };
const now = () => page.evaluate(() => {
  const { travel, past, machine, strip } = glass, canvas = document.querySelector("#strip canvas");
  return { isNow: travel.isNow, cycle: travel.cycle, now: past.now, paused: machine.paused, awake: machine.awake, pixels: strip.pixels, span: strip.span, whole: strip.whole, width: strip.width, state: [...machine.engine.take()].join(),
    text: canvas.getAttribute("aria-valuetext"), back: !document.getElementById("present").hidden, tip: strip.tip.hidden ? null : strip.tip.innerText.split("\n"), lens: glass.lenses.current };
});
const place = ({ width, pixels, now }, cycle) => width - RIGHT - ((now - cycle) / CLOCK) * pixels;
const tapKey = async (code, frames = 6) => { await page.keyboard.down(code); await run(frames); await page.keyboard.up(code); await run(frames); };

before(async () => {
  p = await open({ which, width: 900, height: 600 });
  ({ page } = p);
  await run(10);
  // The visitor takes over and plays a little.
  for (const code of ["ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown", "Space", "ArrowLeft", "ArrowLeft"]) await tapKey(code, 5);
  await run(20);
  await page.keyboard.press("p");
  await run(30);
  box = await page.locator("#strip canvas").boundingBox();
});
after(async () => { await p?.close(); });

test("every press is a bar in the lane of its key, and one sees who pressed", async (t) => {
  const seen = await page.evaluate(({ KEYS, TOP, PITCH }) => {
    const { strip, past } = glass, { canvas, context, ratio } = strip, { data } = context.getImageData(0, 0, canvas.width, canvas.height);
    const at = (x, y) => { const i = 4 * (Math.floor(y * ratio) * canvas.width + Math.floor(x * ratio)); return [...data.subarray(i, i + 4)]; };
    const bars = past.presses.map((press) => ({ ...press, who: past.playerOf(press), x: strip.right - ((past.now - (press.down + press.up) / 2) / 2 ** 20) * strip.pixels })).filter(({ x }) => x > 40);
    return bars.map((bar) => ({ ...bar, colours: Array.from({ length: KEYS }, (_, key) => at(bar.x, TOP + PITCH * (key + 0.5))) }));
  }, { KEYS, TOP, PITCH });
  const close = (a, b) => a.slice(0, 3).every((v, i) => Math.abs(v - b[i]) < 40) && a[3] > 200;
  for (const { key, who, colours, down } of seen) assert.ok(close(colours[key], who === "you" ? AMBER : GREY), `the bar of ${who} in lane ${key}, pressed in cycle ${down}, is ${colours[key]}`);
  t.diagnostic(`${seen.length} bars, ${seen.filter(({ who }) => who === "you").length} of the visitor`);
  assert.equal(seen.filter(({ who }) => who === "you").length, 7);
  assert.ok(seen.length > 20);
  // Lanes without a press at that moment are empty.
  const free = seen.filter(({ down, up }, i) => seen.every((other, j) => i === j || other.up < down - 0.2 * CLOCK || other.down > up + 0.2 * CLOCK));
  assert.ok(free.length > 3);
  for (const { key, colours } of free) colours.forEach((c, k) => { if (k !== key) assert.ok(c[3] < 100, `lane ${k} beside a press in lane ${key} is ${c}`); });
});

test("dragging goes back, the whole chip follows, and letting go leaves the machine standing there", async () => {
  const present = await now();
  assert.ok(present.isNow && !present.back && present.paused);
  const y = box.y + 6, wishes = [4, 3, 8, 6.5].map((s) => s * present.pixels);
  await page.mouse.move(box.x + present.width - RIGHT, y);
  await page.mouse.down();
  let last;
  for (const wish of wishes) {
    await page.mouse.move(box.x + present.width - RIGHT - wish, y, { steps: 6 });
    await wait();
    last = await now();
    const seconds = (last.now - last.cycle) / CLOCK;
    assert.ok(Math.abs(seconds - wish / present.pixels) < 1.5 / present.pixels + 1 / 64, `${seconds} seconds ago instead of ${wish / present.pixels}`);
    assert.ok(!last.isNow && last.back && last.paused && !last.awake, "the program is in the middle of its work");
    // What the chip shows is the state of that moment: engine E has it in the worker.
    assert.ok(await page.evaluate(async () => { const { machine: { engine }, past } = glass; return engine.isIn(await past.state(engine.cycle)); }));
  }
  await page.mouse.up();
  await run(20);
  const stands = await now();
  assert.equal(stands.cycle, last.cycle);
  assert.equal(stands.state, last.state);
  assert.match(stands.text, /^6(\.5)? seconds ago$|^7 seconds ago$/);
  await page.click("#present");
  await run(2);
  const again = await now();
  assert.ok(again.isNow && !again.back && again.paused);
  assert.equal(again.state, present.state);
});

test("the wires show the moment too", async () => {
  await page.mouse.click(box.x + 300, box.y + 5);
  await wait();
  await run(40, 0.05);
  const wrong = await page.evaluate(() => { const { machine: m } = glass; return [...m.netId].filter((net, i) => Math.abs(m.level[net] - ((m.engine.words[m.netWord[i]] >>> m.netBit[i]) & 1)) > 0.02 && net > 1).length; });
  assert.equal(wrong, 0);
  const pixels = await page.evaluate(() => { const { machine: m } = glass; let wrong = 0; for (let i = 0; i < 49152; i++) if ((m.bytes.ram[2 * i] > 200) !== !!((m.engine.ram[i >> 5] >>> (i & 31)) & 1)) wrong++; return wrong; });
  assert.equal(pixels, 0);
  await page.keyboard.press("Escape");
  await run(2);
  assert.ok((await now()).isNow);
});

test("a drag back to the right end is the present again", async () => {
  const present = await now(), y = box.y + 6;
  await page.mouse.move(box.x + 400, y);
  await page.mouse.down();
  await wait();
  assert.ok(!(await now()).isNow);
  await page.mouse.move(box.x + present.width - 2, y, { steps: 8 });
  await wait();
  const held = await now();
  assert.ok(held.paused);
  assert.equal(held.cycle, present.now);
  await page.mouse.up();
  await run(2);
  const after = await now();
  assert.ok(after.isNow && !after.back);
  assert.equal(after.state, present.state);
});

test("the wheel changes how much time is shown, from ten seconds to the whole run", async () => {
  const { span, whole } = await now();
  await page.mouse.move(box.x + 300, box.y + 30);
  for (let k = 0; k < 20; k++) await page.mouse.wheel(0, -300);
  await run(40);
  assert.equal((await now()).span, 10);
  for (let k = 0; k < 30; k++) await page.mouse.wheel(0, 300);
  await run(40);
  const wide = await now();
  assert.ok(wide.span >= whole && wide.span < 1.1 * whole, `${wide.span} s of ${whole}`);
  assert.ok(wide.span > span);
  assert.ok(place(wide, 2) > LEFT, "the beginning of the run is not in view");
});

test("a click on a press is about that press, and says who pressed it", async () => {
  await page.evaluate(() => { glass.strip.chosen = 10; });
  await run(40);
  const present = await now(), press = await page.evaluate(() => glass.past.presses.findLast(({ key }) => key === 1)), x = box.x + place(present, press.down) + 3, y = box.y + TOP + PITCH * 1.5;
  await page.mouse.move(x, y);
  await run(1);
  const { tip } = await now();
  assert.match(tip[0], /^Right key, \d(\.\d)? seconds? ago$/);
  assert.match(tip[1], /^You held it for 0\.\d\d s$/);
  const chosen = await page.evaluate(() => { globalThis.asked = []; glass.strip.on = { point: (press) => asked.push(["point", press?.index ?? null]), choose: (press) => asked.push(["choose", press.index]) }; });
  assert.equal(chosen, undefined);
  await page.mouse.move(x + 1, y);
  await page.mouse.click(x, y);
  await page.mouse.move(box.x + 100, box.y - 60);
  const asked = await page.evaluate(() => { glass.strip.on = null; return asked; });
  assert.deepEqual(asked.filter(([what]) => what === "choose"), [["choose", press.index]]);
  assert.deepEqual(asked.at(-1), ["point", null]);
  assert.ok((await now()).isNow, "a click on a press must not go back");
});

test("with the keyboard alone", async () => {
  // Tab until the strip has the focus.
  for (let k = 0; k < 40 && !(await page.evaluate(() => document.activeElement === glass.strip.canvas)); k++) await page.keyboard.press("Tab");
  assert.ok(await page.evaluate(() => document.activeElement === glass.strip.canvas), "the strip cannot be reached with Tab");
  const present = await now();
  assert.equal(present.text, "now");
  const step = async (key) => { await page.keyboard.press(key); await wait(); return now(); };
  const one = await step("ArrowLeft"), two = await step("ArrowLeft"), back = await step("ArrowRight");
  assert.ok(Math.abs(one.now - one.cycle - CLOCK) <= TICK && Math.abs(one.cycle - two.cycle - CLOCK) <= 1, `${one.now - one.cycle}, ${one.cycle - two.cycle}`);
  assert.equal(back.cycle, one.cycle);
  assert.equal(back.text, "1 second ago");
  assert.equal(await page.evaluate(() => glass.machine.keys), 0, "the arrows have played the game");
  // From press to press.
  const presses = await page.evaluate(() => glass.past.presses);
  await step("End");
  const last = await step("Shift+ArrowLeft"), before = await step("Shift+ArrowLeft"), next = await step("Shift+ArrowRight");
  assert.deepEqual([last.cycle, before.cycle, next.cycle], [presses.at(-1).down, presses.at(-2).down, presses.at(-1).down]);
  assert.match(last.text, /seconds? ago, Left key, pressed by you$/);
  const chosen = await page.evaluate(() => { globalThis.asked = []; glass.strip.on = { choose: (press) => asked.push(press.index) }; });
  assert.equal(chosen, undefined);
  await page.keyboard.press("Enter");
  assert.deepEqual(await page.evaluate(() => { glass.strip.on = null; return asked; }), [presses.length - 1]);
  // One instruction and one tick, everywhere on the page.
  const a = await step(","), b = await step(","), c = await step(".");
  assert.ok(a.cycle > b.cycle && c.cycle === a.cycle);
  const d = await step("Shift+Comma"), e = await step("Shift+Comma"), f = await step("Shift+Period");
  assert.ok(d.cycle - e.cycle === TICK && f.cycle === d.cycle);
  const first = await step("Home");
  assert.equal(first.cycle, TICK);
  const end = await step("End");
  assert.ok(end.isNow);
  assert.equal(end.state, present.state);
});

test("nothing is painted while nothing changes", async () => {
  const drawn = await page.evaluate(() => {
    const { strip } = glass, { draw } = strip;
    let count = 0;
    for (let i = 0; i < 60; i++) glass.frame(0.05);
    strip.draw = function () { count++; draw.call(this); };
    for (let i = 0; i < 30; i++) glass.frame(0.02);
    delete strip.draw;
    return count;
  });
  assert.equal(drawn, 0);
  assert.deepEqual(p.errors, []);
});

test("with a finger: drag, tap a press, and two fingers for more or less time", async () => {
  const phone = await open({ which, width: 390, height: 844, ratio: 2, touch: true }), desk = page;
  ({ page } = phone);
  try {
    await run(20);
    const strip = await page.locator("#strip canvas").boundingBox(), client = await page.context().newCDPSession(page);
    assert.ok(strip.height >= 44);
    const touch = (type, ...points) => client.send("Input.dispatchTouchEvent", { type, touchPoints: points.map(([x, y], id) => ({ x: strip.x + x, y: strip.y + y, id })) });
    const start = await now();
    await touch("touchStart", [300, 8]);
    await wait();
    for (const x of [280, 240, 200, 150]) { await touch("touchMove", [x, 8]); await wait(); }
    await touch("touchEnd");
    await run(3);
    const there = await now();
    assert.ok(!there.isNow && there.back && there.paused);
    assert.ok(Math.abs((there.now - there.cycle) / CLOCK - (start.width - RIGHT - 150) / there.pixels) < 0.1);
    await page.tap("#present");
    await run(3);
    assert.ok((await now()).isNow);
    // Two fingers move apart: less time.
    const { span } = await now();
    await touch("touchStart", [150, 30], [200, 30]);
    await touch("touchMove", [140, 30], [210, 30]);
    await touch("touchMove", [120, 30], [230, 30]);
    await touch("touchEnd");
    await run(40);
    const near = await now();
    assert.ok(near.isNow && near.span < 0.8 * span, `${near.span} s after ${span} s`);
    // A tap on a press.
    await page.evaluate(() => { globalThis.asked = []; glass.machine.paused = true; glass.strip.on = { choose: (press) => asked.push(press.index) }; });
    await run(3);
    const press = await page.evaluate(() => glass.past.presses.at(-2)), at = await now(), spot = [place(at, press.down) + 2, TOP + PITCH * (press.key + 0.5)];
    await touch("touchStart", spot);
    await touch("touchEnd");
    assert.deepEqual(await page.evaluate(() => asked), [press.index]);
    assert.deepEqual(phone.errors, []);
  } finally { await phone.close(); page = desk; }
});
