// The page in a real browser (software rendering, so the pictures are right but slow).
//
//   node --test web/tests/page.test.mjs            with the stand-in data
//   DATA=build node --test web/tests/page.test.mjs with the real layout
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { page as build } from "../build.mjs";
import { open } from "./browser.mjs";

const which = process.env.DATA ?? "standin";
const SMALL = { which, width: 700, height: 450 };

/** Share of the pixels of the window that pass `want(r, g, b)`. */
const share = (page, want) => page.evaluate((text) => {
  const c = document.getElementById("chip"), copy = document.createElement("canvas"), pass = new Function(`return ${text}`)();
  copy.width = c.width; copy.height = c.height;
  glass.frame(0);                                    // the picture is only kept until the browser has shown it
  const pen = copy.getContext("2d");
  pen.drawImage(c, 0, 0);
  const d = pen.getImageData(0, 0, c.width, c.height).data;
  let n = 0;
  for (let i = 0; i < d.length; i += 4) n += pass(d[i], d[i + 1], d[i + 2]);
  return n / (d.length / 4);
}, want.toString());

test("one open page", async (t) => {
  let p;
  before(async () => { p = await open(SMALL); });
  after(() => p.close());

  await t.test("shows the game in teal and amber, and no error", async () => {
    await p.page.evaluate(() => { for (let i = 0; i < 12; i++) glass.frame(0.1); });
    assert.ok(await share(p.page, (r, g, b) => g > 150 && b > 150 && r < 140) > 0.001, "no teal");
    assert.ok(await share(p.page, (r, g, b) => r > 190 && g > 120 && b < 140) > 0.001, "no amber");
    assert.deepEqual(p.errors, []);
  });

  await t.test("draws no more than the frame budget allows, at any zoom", async () => {
    const worst = await p.page.evaluate(() => {
      const { camera, places, renderer } = glass, most = { draws: 0, instances: 0 };
      const middles = [places.whole, places.processor, places.unit("adder"), places.instruction(100), places.pixel(60, 140), places.tables].map(([a, b, c, d]) => [(a + c) / 2, (b + d) / 2]);
      for (const [x, y] of middles) for (let z = camera.minZ; z < 100; z *= 1.45) {
        Object.assign(camera, { x, y, z });
        renderer.draw(camera);
        for (const k in most) most[k] = Math.max(most[k], renderer.stats[k]);
      }
      return most;
    });
    console.log(`  most in one frame: ${worst.draws} draw calls, ${worst.instances} rectangles`);
    assert.ok(worst.draws <= 200 && worst.instances <= 300000, JSON.stringify(worst));
  });

  await t.test("the wheel zooms at the pointer and the page does not scroll", async () => {
    await p.page.evaluate(() => glass.camera.stop() ?? Object.assign(glass.camera, glass.camera.viewOf(glass.places.whole, 0.02)));
    const at = [420, 200], point = () => p.page.evaluate(([x, y]) => [...glass.camera.toChip(x, y), glass.camera.z], at);
    const [x0, y0, z0] = await point();
    await p.page.mouse.move(...at);
    for (let i = 0; i < 3; i++) await p.page.mouse.wheel(0, -800);
    await p.page.evaluate(() => { for (let i = 0; i < 40; i++) glass.camera.update(0.05); });
    const [x1, y1, z1] = await point();
    assert.ok(z1 > 20 * z0, `zoomed only from ${z0} to ${z1}`);
    assert.ok(Math.hypot(x1 - x0, y1 - y0) * z1 < 2, "the point under the pointer moved");
    assert.deepEqual(await p.page.evaluate(() => [scrollX, scrollY]), [0, 0]);
  });

  await t.test("a key takes over from the recorded player and reaches the chip", async () => {
    assert.equal(await p.page.evaluate(() => glass.demo.on), true);
    await p.page.keyboard.down("ArrowLeft");
    const during = await p.page.evaluate(() => { glass.speed(1048576); glass.frame(0.05); return { on: glass.demo.on, keys: glass.machine.engine.state.keys, scroll: scrollY }; });
    await p.page.keyboard.up("ArrowLeft");
    const afterwards = await p.page.evaluate(() => { glass.frame(0.05); glass.speed(null); return glass.machine.engine.state.keys; });
    assert.deepEqual([during, afterwards], [{ on: false, keys: 1, scroll: 0 }, 0]);
  });

  await t.test("a click names the pixel, the card can be closed with Escape", async () => {
    const at = await p.page.evaluate(() => { const { camera, places } = glass; Object.assign(camera, camera.viewOf(places.screen, 0.1)); const [a, b, c, d] = places.pixel(33, 70); return camera.toScreen((a + c) / 2, (b + d) / 2); });
    await p.page.mouse.click(...at);
    assert.equal(await p.page.locator("#card h2").textContent(), "Pixel 33, 70");
    await p.page.keyboard.press("Escape");
    assert.equal(await p.page.locator("#card").isHidden(), true);
  });

  await t.test("a double click flies to the thing under the pointer, Escape goes back up", async () => {
    const at = await p.page.evaluate(() => { const { camera, places } = glass; Object.assign(camera, camera.viewOf(places.whole, 0.02)); const [a, b, c, d] = places.pixel(20, 100); return camera.toScreen((a + c) / 2, (b + d) / 2); });
    const settle = () => p.page.evaluate(() => { for (let i = 0; i < 400 && (glass.camera.moving || !i); i++) glass.camera.update(0.05); const { x, y, z, fit } = glass.camera, [a, b, c, d] = glass.places.pixel(20, 100); return { z: z / fit, off: Math.hypot(x - (a + c) / 2, y - (b + d) / 2) }; });
    await p.page.mouse.dblclick(...at);
    const there = await settle();
    assert.ok(there.z > 30 && there.off < 1, JSON.stringify(there));
    let last = there.z, steps = 0;
    while (last > 1.1 && steps++ < 9) { await p.page.keyboard.press("Escape"); const { z } = await settle(); assert.ok(z < last, "Escape did not go up"); last = z; }
    assert.ok(steps >= 2 && steps < 9, `${steps} steps back`);
  });

  await t.test("an error in a frame is shown on the page", async () => {
    await p.page.evaluate(() => { setTimeout(() => { throw new Error("made by the test"); }); });
    await p.page.waitForSelector("#error:not([hidden])");
    assert.match(await p.page.locator("#error").textContent(), /made by the test/);
    p.errors.length = 0;
  });
});

test("the bundled page needs nothing from outside and no eval", async () => {
  const folder = mkdtempSync(join(tmpdir(), "glass-page-"));
  writeFileSync(join(folder, "index.html"), build(which));
  const policy = "default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; font-src data:; img-src data:";
  const p = await open({ ...SMALL, folder, query: "", headers: { "content-security-policy": policy } });
  await p.page.waitForFunction(() => document.body.dataset.slow || !document.getElementById("error").hidden, null, { timeout: 60000 });
  const { errors, requests } = p;
  await p.close();
  rmSync(folder, { recursive: true });
  assert.deepEqual(errors, []);
  assert.equal(requests.length, 1, `asked for ${requests.join(", ")}`);
});

test("a small phone", async (t) => {
  let p, finger;
  before(async () => { p = await open({ which, width: 360, height: 640, touch: true }); finger = await p.page.context().newCDPSession(p.page); });
  after(() => p.close());
  // The browser hands touch movements to the page once per picture, so wait for two pictures.
  const touch = async (type, ...points) => {
    await finger.send("Input.dispatchTouchEvent", { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
    await p.page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  };
  const view = () => p.page.evaluate(() => { const { x, y, z, fit } = glass.camera; return { x, y, z: z / fit }; });

  await t.test("no sideways scrolling, buttons large enough for fingers", async () => {
    const found = await p.page.evaluate(() => {
      glass.frame(0.1);
      const small = [...document.querySelectorAll("button")].filter((b) => b.offsetWidth && getComputedStyle(b).visibility === "visible" && !b.closest("#where")).filter((b) => b.offsetWidth < 40 || b.offsetHeight < 40).map((b) => b.id || b.textContent);
      return { wide: document.documentElement.scrollWidth, small, pads: document.getElementById("pads").offsetHeight > 0 };
    });
    assert.deepEqual(found, { wide: 360, small: [], pads: true });
  });

  await t.test("two fingers zoom, the chip stays under them, and it glides on after a throw", async () => {
    const under = (x, y) => p.page.evaluate((at) => glass.camera.toChip(...at), [x, y]);
    const from = await under(180, 250), { z: z0 } = await view();
    await touch("touchStart", [160, 250], [200, 250]);
    for (let d = 25; d <= 120; d += 19) await touch("touchMove", [180 - d, 250], [180 + d, 250]);
    const to = await under(180, 250), { z: z1 } = await view();
    assert.ok(Math.abs(z1 / z0 - 6) < 0.1, `the fingers moved apart by 6, the picture grew by ${z1 / z0}`);
    assert.ok(Math.hypot(to[0] - from[0], to[1] - from[1]) < 20, `${from} went to ${to}`);
    await touch("touchEnd");
    // A throw depends on the speed of the finger, so these events carry their own times.
    const [held, later] = await p.page.evaluate(() => {
      const stage = document.getElementById("stage"), { camera } = glass;
      let time = 1000;
      const send = (type, y) => stage.dispatchEvent(Object.defineProperty(new PointerEvent(type, { pointerId: 1, pointerType: "touch", clientX: 200, clientY: y, bubbles: true }), "timeStamp", { value: (time += 10) }));
      camera.stop();
      send("pointerdown", 300);
      for (let y = 300; y >= 200; y -= 20) send("pointermove", y);
      const at = { y: camera.y };
      send("pointerup", 200);
      for (let i = 0; i < 100; i++) camera.update(0.03);
      return [at, { y: camera.y, moving: camera.moving }];
    });
    assert.ok(later.y < held.y - 50, `no glide: ${held.y} to ${later.y}`);
    assert.equal(later.moving, false);
  });

  await t.test("a button presses a key of the chip while it is held", async () => {
    await p.page.evaluate(() => { Object.assign(glass.camera, glass.camera.viewOf(glass.places.whole, 0.015)); glass.speed(1048576); for (let i = 0; i < 9; i++) glass.frame(0.05); });
    const box = await p.page.locator('[data-key="right"]').boundingBox(), keys = () => p.page.evaluate(() => { glass.frame(0.05); return glass.machine.engine.state.keys; });
    await touch("touchStart", [box.x + 29, box.y + 29]);
    const during = await keys();
    await touch("touchEnd");
    assert.deepEqual([during, await keys()], [2, 0]);
    assert.deepEqual(p.errors, []);
  });
});

test("with reduced motion a flight is a cut and nothing glides", async () => {
  const p = await open({ ...SMALL, calm: true });
  const found = await p.page.evaluate(async () => {
    glass.go({ pixel: [5, 5] });
    const { z, moving } = glass.camera, there = glass.camera.viewOf(glass.places.pixel(5, 5), 0.2).z;
    return { cut: Math.abs(z / there - 1) < 0.02, moving };
  });
  await p.close();
  assert.deepEqual(found, { cut: true, moving: false });
});
