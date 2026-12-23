// node --test web/tests/camera.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { Camera, RHO, flightPath } from "../src/camera.js";

const near = (a, b, eps, what) => assert.ok(Math.abs(a - b) <= eps, `${what}: ${a} is not within ${eps} of ${b}`);
const DIE = { w: 12000, h: 11400 };
function camera(w = 1400, h = 900) {
  const c = new Camera(DIE);
  c.resize(w, h, { left: 10, top: 40, right: 60, bottom: 80 });
  c.z = c.fit;
  return c;
}

test("screen and chip coordinates are inverse to each other at every zoom", () => {
  const c = camera();
  for (const z of [c.fit, 0.5, 7, c.maxZ]) for (const [x, y] of [[0, 0], [1234.5, 9876.25], [12000, 11400]]) {
    Object.assign(c, { x: 5000, y: 7000, z });
    const [sx, sy] = c.toScreen(x, y), [bx, by] = c.toChip(sx, sy);
    near(bx, x, 1e-6, "x"); near(by, y, 1e-6, "y");
  }
  const [, up] = c.toScreen(0, 100), [, down] = c.toScreen(0, 0);
  assert.ok(up < down, "larger chip y is higher on the screen");
});

test("a flight starts and ends exactly at the given views", () => {
  const views = [{ x: 6000, y: 5700, w: 15000 }, { x: 9000, y: 8000.5, w: 6 }, { x: 100, y: 200, w: 300 }, { x: 100, y: 200, w: 9000 }, { x: 100.0000001, y: 200, w: 40 }];
  for (const a of views) for (const b of views) {
    const p = flightPath(a, b);
    assert.deepEqual(p.at(0), a);
    assert.deepEqual(p.at(p.length), b);
    if (a === b) continue;
    // no jump at either end
    const s = p.at(p.length * 1e-6), e = p.at(p.length * (1 - 1e-6));
    near(Math.hypot(s.x - a.x, s.y - a.y) / a.w, 0, 1e-4, "start"); near(s.w / a.w, 1, 1e-4, "start width");
    near(Math.hypot(e.x - b.x, e.y - b.y) / b.w, 0, 1e-4, "end"); near(e.w / b.w, 1, 1e-4, "end width");
  }
});

test("a flight has constant perceived speed, equation (7) of the paper", () => {
  const a = { x: 0, y: 0, w: 10 }, b = { x: 30, y: 40, w: 2 }, p = flightPath(a, b), h = 1e-5;
  for (let i = 1; i < 20; i++) {
    const s = (p.length * i) / 20, m = p.at(s - h), n = p.at(s + h), c = p.at(s);
    const du = Math.hypot(n.x - m.x, n.y - m.y) / (2 * h), dw = (n.w - m.w) / (2 * h);
    near((RHO ** 2 * du ** 2 + (dw / RHO) ** 2) / c.w ** 2, 1, 1e-4, `speed at ${s}`);
  }
});

test("a flight agrees with the paper's own form of u(s) and with its example lengths", () => {
  // Figure 6: from u = 0, w = 10 to u = 40, w = 2. The text gives "about 4.2 to 4.5" for the three values of rho.
  const w0 = 10, w1 = 2, u1 = 40;
  for (const rho2 of [0.625, 1, 1.6]) {
    const rho = Math.sqrt(rho2), p = flightPath({ x: 0, y: 0, w: w0 }, { x: u1, y: 0, w: w1 }, rho);
    const b0 = (w1 ** 2 - w0 ** 2 + rho2 ** 2 * u1 ** 2) / (2 * w0 * rho2 * u1), r0 = Math.log(-b0 + Math.sqrt(b0 ** 2 + 1));
    for (const f of [0.2, 0.5, 0.9]) {
      const s = p.length * f;
      near(p.at(s).x, (w0 / rho2) * Math.cosh(r0) * Math.tanh(rho * s + r0) - (w0 / rho2) * Math.sinh(r0), 1e-9, "u(s)");
      near(p.at(s).w, (w0 * Math.cosh(r0)) / Math.cosh(rho * s + r0), 1e-9, "w(s)");
    }
    assert.ok(p.length > 4.15 && p.length < 4.55, `the paper says about 4.2 to 4.5, got ${p.length}`);
  }
  near(flightPath({ x: 40, y: 0, w: 10 }, { x: 40, y: 0, w: 1 }, 1).length, 2.3, 0.01, "section 5: zooming in from 10 to 1");
});

test("going far zooms out on the way, going near does not", () => {
  const widest = (p) => Math.max(...Array.from({ length: 101 }, (_, i) => p.at((p.length * i) / 100).w));
  assert.ok(widest(flightPath({ x: 0, y: 0, w: 10 }, { x: 5000, y: 0, w: 10 })) > 1000);
  near(widest(flightPath({ x: 0, y: 0, w: 10 }, { x: 1, y: 0, w: 10 })), 10, 0.2, "short hop");
});

test("wheel zoom keeps the point under the pointer still, all the way", () => {
  const c = camera();
  Object.assign(c, { x: 6000, y: 6000, z: 1 });
  const at = [900, 300], before = c.toChip(...at);
  for (let k = 0; k < 6; k++) { c.zoomBy(1.7, ...at); for (let i = 0; i < 9; i++) c.update(1 / 60); }
  while (c.update(1 / 60)) { /* settle */ }
  near(c.z, 1.7 ** 6, 1e-6, "zoom reached");
  const after = c.toChip(...at);
  near(after[0], before[0], 1e-6, "x"); near(after[1], before[1], 1e-6, "y");
});

test("zoom covers a range of 1 to 3000 and stops at its ends", () => {
  const c = camera();
  c.zoomBy(1e9, 700, 450, true);
  near(c.z / c.fit, 3000, 1e-6, "deepest");
  c.zoomBy(1e-9, 700, 450, true);
  near(c.z / c.fit, 0.75, 1e-9, "widest");
  near(c.x, DIE.w / 2, DIE.w * 0.05, "centred"); near(c.y, DIE.h / 2, DIE.h * 0.05, "centred");
});

test("two fingers hold their two points of the chip", () => {
  const c = camera(390, 844);
  Object.assign(c, { x: 6000, y: 6000, z: 0.4 });
  const start = [[100, 300], [220, 420]], end = [[60, 200], [330, 470]];
  const chip = start.map((p) => c.toChip(...p));
  c.hold(start);
  c.drag(end, 0.02);
  end.forEach((p, i) => {
    const q = c.toChip(...p);
    near(q[0], chip[i][0], 1e-6, "x");   // the same angle, so both points fit exactly
    near(q[1], chip[i][1], 1e-6, "y");
  });
});

test("a thrown picture glides and comes to rest; with calm motion it stops at once", () => {
  for (const calm of [false, true]) {
    const c = camera();
    Object.assign(c, { x: 6000, y: 6000, z: 2, calm });
    c.hold([[500, 500]]);
    for (let i = 1; i <= 5; i++) c.drag([[500 + 20 * i, 500]], i / 60);
    const x = c.x;
    c.release(5 / 60 + 0.001);
    let steps = 0;
    while (c.update(1 / 60)) assert.ok(++steps < 600, "never comes to rest");
    if (calm) assert.equal(c.x, x); else assert.ok(x - c.x > 50, `glided only ${x - c.x}`);
  }
});

test("a flight through the camera arrives and tells so; a touch interrupts it", async () => {
  const c = camera();
  const there = c.flyTo({ x: 9000, y: 9000, z: 5 });
  while (c.update(1 / 60)) { /* fly */ }
  assert.equal(await there, true);
  assert.deepEqual([c.x, c.y, c.z], [9000, 9000, 5]);
  const broken = c.flyTo({ x: 100, y: 100, z: 5 });
  c.update(1 / 60);
  c.hold([[1, 1]]);
  assert.equal(await broken, false);
});
