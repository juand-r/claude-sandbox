// The page in a real browser (software rendering, so the pictures are right but slow).
//
//   node --test web/tests/page.test.mjs            with the stand-in data
//   DATA=build node --test web/tests/page.test.mjs with the real layout
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { compile } from "../../lang/pane.mjs";
import { page as build } from "../build.mjs";
import { open } from "./browser.mjs";
import { cost, most } from "./cost.mjs";

// Bounds for one frame, at any place and zoom. Layers: how often a pixel is painted, on the
// average over the window.
const BUDGET = { "1400 900": { draws: 200, instances: 300000, layers: 15 }, "2560 1440": { draws: 300, instances: 600000, layers: 15 } };
const which = process.env.DATA ?? "standin", read = (name) => readFileSync(new URL(name, import.meta.url), "utf8");
const SMALL = { which, width: 700, height: 540 };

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

/** Switches the picture off or on again. Without it, tests of the camera, the machine and the
 *  labels are much faster. */
const picture = (page, on) => page.evaluate((on) => {
  const { renderer } = glass;
  if (on) { delete renderer.draw; delete renderer.setValues; } else renderer.draw = renderer.setValues = () => {};
}, on);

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
    for (const [size, budget] of Object.entries(BUDGET)) {
      const worst = most(await cost(p.page, ...size.split(" ").map(Number)));
      console.log(`  window ${size.replace(" ", " x ")}: at most ${worst.draws} draw calls, ${worst.instances} rectangles, ${worst.layers.toFixed(1)} layers per pixel`);
      for (const k in budget) assert.ok(worst[k] <= budget[k], `${k}: ${worst[k]} in a window of ${size}`);
    }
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

  await t.test("a key takes over from the autopilot and reaches the chip", async () => {
    assert.equal(await p.page.evaluate(() => glass.demo.on), true);
    await p.page.keyboard.down("ArrowLeft");
    const during = await p.page.evaluate(() => { glass.speed(1048576); glass.frame(0.05); return { on: glass.demo.on, keys: glass.machine.engine.state.keys, scroll: scrollY }; });
    await p.page.keyboard.up("ArrowLeft");
    const afterwards = await p.page.evaluate(() => { glass.frame(0.05); glass.speed(null); return glass.machine.engine.state.keys; });
    assert.deepEqual([during, afterwards], [{ on: false, keys: 1, scroll: 0 }, 0]);
  });

  await t.test("a click names the thing under the pointer, the card can be closed with Escape", async () => {
    const at = await p.page.evaluate(() => { const { camera, places } = glass; Object.assign(camera, camera.viewOf(places.resolve({ pad: "key[4]" }), 0.3)); return camera.toScreen(camera.x, camera.y); });
    await p.page.mouse.click(...at);
    assert.equal(await p.page.locator("#card h2").textContent(), "Drop key");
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

  await t.test("every instruction in view has its text, every variable with enough room its name", async () => {
    await picture(p.page, false);
    const found = await p.page.evaluate(() => {
      const { camera, places, labels } = glass, { rom, debug } = places.program, bare = [];
      let rows = 0, names = 0;
      document.getElementById("stage").dispatchEvent(new PointerEvent("pointerleave"));        // no card in the way
      const look = ([x0, y0, x1, y1], z) => {
        camera.stop(); Object.assign(camera, { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z }); camera.keepInside();
        for (let i = 0; i < 30; i++) glass.frame(0.09);          // long enough for the labels to see the controls and to fade
        return new Map(labels.items.map((i) => [i.id, i]));
      };
      const NEAR = 3;                                           // pixels; so close to a control a label gives way
      const covered = (b) => labels.keepOut.some((k) => b.x - NEAR < k.x + k.w && b.x + b.w + NEAR > k.x && b.y - NEAR < k.y + k.h && b.y + b.h + NEAR > k.y);
      for (const z of [4, 5, 7]) for (const at of [20, 120, 230, rom.length - 20]) {
        const items = look(places.instruction(at), z);
        for (let i = 0; i < rom.length; i++) {
          const b = labels.box(places.instruction(i)), item = items.get(`asm ${i}`);
          if (!b || b.y < 0 || b.y > innerHeight || (item && covered(item))) continue;
          rows++;
          if (!(item?.shown > 0.9)) bare.push(`instruction ${i} at zoom ${z}`);
        }
      }
      const single = debug.globals.filter((g) => g.count === 1);
      for (const z of [0.4, 0.8, 1.5, 3]) for (const g of single.filter((_, k) => k % 3 === 0)) {
        const items = look(places.variable(g.name)[0], z);
        for (const o of single) {
          // The part of the variable that is in the window has to have room for its name and number.
          const b = labels.box(places.variable(o.name)[0]), item = items.get(`var ${o.name}`), room = b && Math.min(b.r, innerWidth) - Math.max(b.l, 0), wide = 8.2 * `${o.name} = 0000000000`.length + 14;
          if (!b || b.t < 0 || b.b > innerHeight || (item && covered(item)) || room < wide) continue;
          names++;
          if (!(item?.shown > 0.9)) bare.push(`variable ${o.name} at zoom ${z}`);
        }
      }
      return { rows, names, bare };
    });
    await picture(p.page, true);
    console.log(`  ${found.rows} rows and ${found.names} variables looked at`);
    assert.deepEqual(found.bare, []);
    assert.ok(found.rows > 80 && found.names > 20);
  });

  await t.test("the guided dive tells what docs/DIVE.md says and gives everything back", async () => {
    const told = [...read("../../docs/DIVE.md").matchAll(/^\| \d+ \|.*\| (?:\(.*?\) )?([^|]+?) \|$/gm)].map((m) => m[1]);
    await picture(p.page, false);                      // the way counts here
    const { seen, time, asks, after } = await p.page.evaluate(async () => {
      const { dive, camera, machine, labels } = glass, seen = [], caption = document.getElementById("caption"), pause = (ms) => new Promise((done) => setTimeout(done, ms));
      while (!document.body.dataset.slow) await pause(100);
      let over = false, time = 0;
      glass.real.ring.done = true;                     // as after a first answer
      dive.play().then(() => { over = true; });
      for (let i = 0; i < 6000 && !over; i++) {
        glass.frame(0.05);
        time += 0.05;
        await pause(0);
        if (caption.hidden) continue;
        if (caption.textContent !== seen.at(-1)?.caption) seen.push({ caption: caption.textContent });
        document.getAnimations().forEach((a) => a.finish());          // the controls go softly
        const words = caption.getBoundingClientRect(), under = labels.outline.map((r) => labels.box(r)).filter((b) => b && b.b > words.top && b.t < words.bottom && b.r > words.left && b.l < words.right);
        Object.assign(seen.at(-1), { zoom: +(camera.z / camera.fit).toFixed(1), framed: labels.outline.length, under: under.length, controls: getComputedStyle(document.getElementById("tools")).visibility });
      }
      return { seen, time, asks: !glass.real.ring.done, after: { over, on: dive.on, classes: document.body.classList.contains("diving"), caption: caption.hidden, paused: machine.paused, speed: glass.ownRate, whole: camera.z < 1.1 * camera.fit, framed: labels.outline.length } };
    });
    await picture(p.page, true);
    console.log(`  ${seen.length} stops in ${time.toFixed(0)} seconds, zoom ${seen.map((s) => s.zoom).join(", ")}`);
    assert.ok(told.length > 10, "docs/DIVE.md has no table of stops");
    assert.ok(time > 75 && time < 100, `the dive takes ${time.toFixed(0)} seconds`);
    assert.ok(asks, "the ring does not ask again at the end");
    assert.equal(seen.length, told.length);
    // Numbers in braces are filled in; the caption of a stop may say more than the document.
    told.forEach((text, i) => assert.match(seen[i].caption.replace(/\u2011/g, "-"), new RegExp(text.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{[^}]*\}/g, ".+"))));
    assert.ok(seen.every((s) => s.controls === "hidden"), "controls stand in the way");
    assert.deepEqual(seen.filter((s) => s.under).map((s) => s.caption), [], "captions that cover the thing they speak about");
    assert.ok(seen.filter((s) => s.framed).length > 5, "hardly anything gets a frame");
    assert.ok(Math.max(...seen.map((s) => s.zoom)) > 100, "the dive does not go down to a transistor");
    assert.deepEqual(after, { over: true, on: false, classes: false, caption: true, paused: false, speed: null, whole: true, framed: 0 });
  });

  await t.test("whatever the viewer does ends the dive, and does nothing else", async () => {
    const start = () => p.page.evaluate(() => { const { dive } = glass; dive.play(); for (let i = 0; i < 30; i++) glass.frame(0.05); return dive.on; });
    const { mouse, keyboard } = p.page, ways = {
      click: () => mouse.click(350, 220), drag: async () => { await mouse.move(300, 200); await mouse.down(); await mouse.move(340, 230); await mouse.up(); }, wheel: () => mouse.wheel(0, 100),
      Escape: () => keyboard.press("Escape"), "a key of the game": () => keyboard.press("ArrowLeft"), "another key": () => keyboard.press("p"), "the button": () => p.page.getByRole("button", { name: "Leave the dive" }).click() };
    for (const [name, act] of Object.entries(ways)) {
      assert.equal(await start(), true);
      await act();
      const now = await p.page.evaluate(() => ({ on: glass.dive.on, card: document.getElementById("card").hidden, caption: document.getElementById("caption").hidden, paused: glass.machine.paused, speed: glass.ownRate }));
      assert.deepEqual(now, { on: false, card: true, caption: true, paused: false, speed: null }, `after ${name}`);
    }
  });

  await t.test("a changed program can be put into the chip while the page is open", async () => {
    const line = "column -= 1 + 0", source = read("../../game/blocks.pane"), image = compile(source.replace("column -= 1 ", `${line} `), { name: "changed" });
    const found = await p.page.evaluate(([image, line]) => {
      const { machine, labels, renderer, places, demo } = glass, { gl, romTexture } = renderer, fb = gl.createFramebuffer(), px = new Uint8Array(4 * 256 * 768);
      glass.loadProgram(image);
      glass.speed(1048576);
      for (let i = 0; i < 40; i++) glass.frame(0.05);
      glass.speed(null);
      // The bits that the picture is made of, read back from the graphics card.
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, romTexture.t, 0);
      gl.readPixels(0, 0, 256, 768, gl.RGBA, gl.UNSIGNED_BYTE, px);
      gl.deleteFramebuffer(fb);
      let wrong = 0;
      for (let i = 0; i < 4096; i++) for (let k = 0; k < 32; k++) wrong += (px[4 * (((i >> 11) * 256 + (i & 255)) * 256 + ((i >> 8) & 7) * 32 + k)] > 0) !== !!((image.rom[i] >>> k) & 1);
      const { halted, fault } = machine.engine.state;
      return { wrong, halted, fault, demo: demo.on, line: labels.lines.some((l) => l.text.trim().startsWith(line)), rows: places.program.rom.length, lit: machine.engine.ram.subarray(0, 1152).some(Boolean) };
    }, [image, line]);
    assert.deepEqual(found, { wrong: 0, halted: 0, fault: 0, demo: false, line: true, rows: image.rom.length, lit: true });
  });

  await t.test("a panel is a sheet from below in an upright window and stands beside the chip in a wide one", async () => {
    const show = () => p.page.evaluate(() => {
      const { ui, camera } = glass, at = [2000, 3000], place = (id) => { const { left, top, width, height } = document.getElementById(id).getBoundingClientRect(); return { left, top, width, height }; };
      let frames = 0;
      if (!document.getElementById("tool-test")) ui.addPanel("test", "A test", (body) => { body.textContent = "Words."; return () => { frames++; }; });
      ui.actions.zoomBy(1);                            // moved by hand: then the picture stays where it is
      camera.stop();
      Object.assign(camera, camera.viewOf(glass.places.unit("adder"), 0.1));
      const before = camera.toScreen(...at), free = [camera.freeWidth, camera.freeHeight];
      document.getElementById("tool-test").click();
      for (let i = 0; i < 3; i++) glass.frame(0.05);
      const after = camera.toScreen(...at);
      return { frames, moved: Math.hypot(after[0] - before[0], after[1] - before[1]), narrower: free[0] - camera.freeWidth, lower: free[1] - camera.freeHeight, panel: place("panel"), transport: place("transport"), strip: place("strip") };
    });
    await p.page.setViewportSize({ width: 500, height: 700 });
    await p.page.waitForFunction(() => glass.camera.width === 500);
    const sheet = await show(), bottom = sheet.panel.top + sheet.panel.height;
    assert.ok(sheet.frames === 3 && sheet.moved < 1 && sheet.narrower === 0 && sheet.lower > 100, JSON.stringify(sheet));
    assert.ok(sheet.panel.left === 0 && sheet.panel.width === 500 && Math.abs(bottom - sheet.strip.top) < 1, `the sheet does not stand on the strip: ${JSON.stringify(sheet)}`);
    await p.page.keyboard.press("Escape");
    assert.equal(await p.page.locator("#panel").isHidden(), true);
    await p.page.setViewportSize({ width: 1400, height: 800 });
    await p.page.waitForFunction(() => glass.camera.width === 1400);
    const side = await show(), { panel, transport, strip } = side;
    assert.ok(side.moved < 1 && side.lower === 0 && side.narrower === panel.width && panel.top === 0 && Math.abs(panel.height - strip.top) < 1, JSON.stringify(side));
    assert.ok(transport.left + transport.width <= panel.left, "the controls of time are under the panel");
    await p.page.keyboard.press("Escape");
    assert.equal(await p.page.evaluate(() => glass.camera.freeWidth), 1400);
    await p.page.setViewportSize({ width: SMALL.width, height: SMALL.height });
    assert.deepEqual(p.errors, []);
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
  const policy = "default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; worker-src blob:; style-src 'unsafe-inline'; font-src data:; img-src data:";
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
