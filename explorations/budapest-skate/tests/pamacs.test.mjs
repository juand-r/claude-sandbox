// Pamacs without a picture: skeleton, coat and mesh.  The states come from the demo driver and from hand-made g.player objects that follow the
// conventions of the physics (docs/ENGINE.md).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Rig, BONE, BONES, SIZE, point } from '../web/src/game/pamacs_rig.js';
import { Cords, NODES } from '../web/src/game/pamacs_cords.js';
import { GRABS, HOLD, FOOT, P, SIDES, sign } from '../web/src/game/pamacs_poses.js';
import { Demo, SCENES } from '../web/src/game/pamacs_demo.js';
import { bodyMesh } from '../web/src/game/pamacs_body.js';
import { Pamacs } from '../web/src/game/pamacs.js';

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const at = (rig, name, side, x = 0, y = 0, z = 0) => point(rig.bones, (BONE[name] + side) * 12, x, y, z, [0, 0, 0]);
const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

// Plays a scene of the demo driver; each(rig, player, t, dt) is called after every frame
function play(name, { fps = 60, from = -1.6, to = 1, each = () => {}, change = () => {} } = {}) {
  const rig = new Rig(), dt = 1 / fps, demo = new Demo({ emit: (n, d) => { if (d.name === 'Ledge catch') rig.s.haul = 0; }, cam: { pos: [0, 0, 0] }, pamacs: { rig, act: (n) => rig.act(n) } }, name, 0, { at: [0, 0], ground: 0 }); demo.t = from;
  while (demo.t < to - 1e-9) { const t = demo.t; demo.tick(dt); change(demo.player, t); rig.update(demo.player, dt, {}); each(rig, demo.player, t, dt); }
  return rig;
}

test('in every scene the bones stay whole and the wheels stay on the ground', () => {
  for (const name of Object.keys(SCENES)) {
    let deep = 0, high = 0;
    play(name, { to: 2, each: (rig, p, t) => {
      const B = rig.bones, where = `${name} at ${t.toFixed(2)} s`;
      assert.ok(B.every(Number.isFinite), `${where}: a bone is not a number`);
      for (let b = 0; b < BONES; b++) for (let a = 0; a < 3; a++) assert.ok(Math.abs(Math.hypot(B[b * 12 + a * 3], B[b * 12 + a * 3 + 1], B[b * 12 + a * 3 + 2]) - 1) < 1e-6, `${where}: bone ${b} is stretched`);
      for (const i of SIDES) {
        assert.ok(Math.abs(far(at(rig, 'thigh', i), at(rig, 'shin', i)) - SIZE.thigh) < 1e-3, `${where}: length of the thigh`);
        assert.ok(far(at(rig, 'shin', i), at(rig, 'skate', i, ...SIZE.ankle)) - SIZE.shin < 1e-3, `${where}: length of the shin`);
        assert.ok(Math.abs(far(at(rig, 'upper', i), at(rig, 'fore', i)) - SIZE.upper) < 1e-3, `${where}: length of the upper arm`);
        if (rig.X[FOOT[i] + 7] && rig.lies < 0.01 && p.state !== 'wall' && p.state !== 'grind') { const h = dot(rig.touch[i], rig.normal); deep = Math.min(deep, h); high = Math.max(high, h); }
      }
    } });
    assert.ok(deep > -0.012 && high < 0.012, `${name}: planted wheels between ${deep.toFixed(3)} and ${high.toFixed(3)} m`);
  }
});

test('hands hold the skates, with either side', () => {
  for (const name of Object.keys(GRABS)) for (const side of [-1, 1]) {
    const rig = play(name, { to: 0.55, change: (p) => { if (p.trick) p.trick.side = side; } }); let held = 0;
    for (const i of SIDES) {
      const g = rig.s.grips[i]; if (!g) continue; held++;
      const [x, y, z] = HOLD[g.place], d = far(at(rig, 'fore', i, 0, -SIZE.fore, 0), at(rig, 'skate', g.skate, sign(g.skate) * x, y, z));
      assert.ok(d < 0.03, `${name} ${side}: the hand is ${d.toFixed(3)} m from the skate`);
    }
    assert.ok(held > 0, `${name} ${side}: no hand holds anything`);
    if (held === 1) assert.ok(rig.s.grips[side > 0 ? 1 : 0], `${name}: the wrong hand`);
  }
});

test('turns are those of the physics: facing + spin, whole turns taken out at the end', () => {
  let worst = 0; const TAU = 2 * Math.PI;
  const rig = play('jump', { to: 1.6, change: (p, t) => { p.facing = 0.4; p.vel = [0, p.vel[1], -7]; const u = Math.max(0, Math.min(1, t / 0.95)); if (p.state === 'air') p.spin = TAU * 1.5 * u; else if (t > 0) { p.facing = 0.4 + Math.PI; p.spin = 0; } },
    each: (r, p, t) => { if (p.state === 'air' && t > 0.4 && t < 0.9) worst = Math.max(worst, Math.abs(wrap(r.yaw + r.X[P.turn] - p.facing - p.spin))); } });
  assert.ok(worst < 0.02, `${worst.toFixed(2)} rad away from the turn of the physics`);
  assert.ok(Math.abs(wrap(rig.yaw + rig.X[P.turn] - 0.4 - Math.PI)) < 0.02);
});

test('no sudden turn when the physics breaks a turn off, lands, or a wall ends', () => {
  const fastest = (name, change, to = 1.4, limit = 30) => {
    let was = null, most = 0, when = 0;
    play(name, { to, change, each: (r, p, t, dt) => { const q = r.bones.slice(BONE.pelvis * 12, BONE.pelvis * 12 + 9); if (was && t > -1) { const c = (dot(q, was) + dot(q.slice(3), was.slice(3)) + dot(q.slice(6), was.slice(6)) - 1) / 2, a = Math.acos(Math.max(-1, Math.min(1, c))) / dt; if (a > most) { most = a; when = t; } } was = q; } });
    assert.ok(most < limit, `${name}: ${most.toFixed(0)} rad/s at ${when.toFixed(2)} s`);
  };
  fastest('jump', (p, t) => { if (p.state === 'air') p.spin = t < 0.5 ? 6 * t : 0; });
  fastest('jump', (p, t) => { if (p.state === 'air') p.flip = t < 0.5 ? 5 * t : 0; });
  // up a wall, at the top the way turns round at once
  fastest('climb', (p, t) => { if (p.state === 'wall') { p.vel = [0, 7 - 16 * t, 0]; p.pos[1] = 7 * t - 8 * t * t; const k = Math.min(1, t / 0.15) * 1.2; p.up = [0, Math.cos(k), Math.sin(k)]; } }, 0.85);
});

test('a roll over the shoulder and a fall touch the ground and end on the wheels', () => {
  for (const name of ['shoulder', 'bail']) {
    const rig = play(name, { to: 2.2, each: (r, p, t) => {
      if (t < 0.1) return;
      const low = Math.min(...SIDES.flatMap((i) => [at(r, 'head', 0)[1] - 0.13, at(r, 'chest', 0)[1] - 0.15, at(r, 'pelvis', 0)[1] - 0.14, at(r, 'shin', i)[1] - 0.05, at(r, 'fore', i, 0, -SIZE.fore, 0)[1] - 0.04, ...SIZE.axles.map((a) => at(r, 'skate', i, 0, SIZE.wheel, a)[1] - SIZE.wheel)]));
      assert.ok(low > -0.04 && low < 0.13, `${name} at ${t.toFixed(2)} s: lowest point ${low.toFixed(3)} m`);
    } });
    assert.ok(at(rig, 'head', 0)[1] > 0.7, name + ': he stands again'); assert.ok(rig.bones[BONE.head * 12 + 4] > 0.85, name + ': head up');
  }
});

// ---- the coat ----
function coat() { const c = new Cords(); return { c, turn: new Float64Array(c.count) }; }
function check(c, rig, what) {                                     // whole, as long as it should be, and on the dog
  let long = 0, who = '', away = 0; const { N } = c, m = at(rig, 'chest', 0);
  for (let i = 0; i < c.count; i++) for (let k = 0; k < NODES; k++) {
    const o = (i * NODES + k) * 6; assert.ok(Number.isFinite(N[o] + N[o + 1] + N[o + 2]), what + ': a cord is not a number'); away = Math.max(away, far([N[o], N[o + 1], N[o + 2]], m));
    if (k) { const l = Math.hypot(N[o] - N[o - 6], N[o + 1] - N[o - 5], N[o + 2] - N[o - 4]) / c.seg[i] - 1; if (l > (c.list[i].part === 'scarf' ? 0.6 : 0.02) && l > long) { long = l; who = c.list[i].part + ' ' + k; } }      // the scarf is knitted
  }
  assert.ok(long === 0, `${what}: ${who} is ${(long * 100).toFixed(0)} % too long`); assert.ok(away < 1.4, `${what}: a cord is ${away.toFixed(2)} m from the chest`);
}

test('the coat never explodes: uneven frames, wild turns, falls, being set down elsewhere', () => {
  let seed = 7; const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const rig = new Rig(), { c, turn } = coat(), p = { pos: [0, 0, 0], vel: [0, 0, -9], heading: 0, facing: 0, up: [0, 1, 0], lean: 0, crouch: 0, state: 'air', stride: { phase: 0, strength: 0 }, spin: 0, flip: 0, trick: null, grind: null, surf: 0, airTime: 0, height: 5 };
  for (let i = 0; i < 700; i++) {
    const dt = i % 50 === 0 ? 0 : 0.004 + 0.046 * random() ** 2, was = [...p.pos];
    if (i % 90 < 45) { p.spin += 42 * dt; p.flip += 17 * dt; } else if (i % 90 === 45) { p.spin = 0; p.flip = 0; }
    p.state = ['air', 'ride', 'bail', 'air', 'manual'][Math.floor(i / 60) % 5]; p.vel = [20 * Math.sin(i / 9), p.state === 'air' ? -30 * random() : 0, -20 * random()];
    for (let k = 0; k < 3; k++) p.pos[k] += p.vel[k] * dt; if (i % 130 === 129) p.pos = [5000 * random(), 90, -4000 * random()];
    rig.update(p, dt, {}); c.update(dt, rig.bones, { move: p.pos.map((v, k) => v - was[k]), wind: [9 * random(), 0, 4], wet: random(), floor: p.state === 'air' ? null : [0, 1, 0, 0], turn, spread: random(), tongue: random() });
    if (i % 5 === 0) check(c, rig, 'frame ' + i);
  }
});

test('the coat looks the same at 30, 60 and 144 frames per second', () => {
  const tips = [30, 60, 144].map((fps) => {
    const { c, turn } = coat(), sum = [0, 0, 0]; let n = 0, was = null;
    play('stride', { fps, from: -3, to: 1.5, each: (rig, p, t, dt) => {
      c.update(dt, rig.bones, { move: was ? p.pos.map((v, k) => v - was[k]) : [0, 0, 0], wind: [0, 0, 0], wet: 0, floor: [0, 1, 0, 0], turn, tongue: 0.5 }); was = [...p.pos];
      if (t < -1.5) return; n++;
      c.list.forEach((l, i) => { if (l.part === 'body') { const o = (i * NODES + NODES - 1) * 6; for (let k = 0; k < 3; k++) sum[k] += c.N[o + k]; } });
    } });
    return sum.map((v) => v / n / c.list.filter((l) => l.part === 'body').length);
  });
  for (const t of [tips[0], tips[2]]) assert.ok(far(t, tips[1]) < 0.015, `the tips hang ${(far(t, tips[1]) * 1000).toFixed(0)} mm away from where they are at 60`);
});

test('cords fly out in a spin and hang at rest', () => {
  const wide = (name, change) => {
    const { c, turn } = coat(); let r = 0, was = null; const rig = play(name, { to: 0.7, change, each: (g, p, t, dt) => { c.update(dt, g.bones, { move: was ? p.pos.map((v, k) => v - was[k]) : [0, 0, 0], wind: [0, 0, 0], wet: 0, floor: null, turn, tongue: 0 }); was = [...p.pos]; } }), m = at(rig, 'pelvis', 0);
    const l = c.list.map((x, i) => i).filter((i) => c.list[i].part === 'body'); for (const i of l) { const o = (i * NODES + NODES - 1) * 6; r += Math.hypot(c.N[o] - m[0], c.N[o + 2] - m[2]) / l.length; } return r;
  };
  const still = wide('idle'), spun = wide('jump', (p, t) => { if (p.state === 'air') p.spin = 14 * t; });
  assert.ok(spun > still + 0.05, `tips ${still.toFixed(3)} m from the axis at rest, ${spun.toFixed(3)} m in a spin`);
});

test('the mesh of the body is closed enough to be drawn: right side out, inside its box', () => {
  const m = bodyMesh(), v = new DataView(m.vertices.buffer ?? m.vertices, m.vertices.byteOffset ?? 0), n = m.vertices.byteLength / 20; let volume = 0;
  const pos = (i) => [v.getFloat32(i * 20, true), v.getFloat32(i * 20 + 4, true), v.getFloat32(i * 20 + 8, true)];
  assert.equal(m.index.length % 3, 0); assert.ok(n < 65536);
  for (let i = 0; i < m.index.length; i += 3) { const [a, b, c] = [0, 1, 2].map((k) => { assert.ok(m.index[i + k] < n); return pos(m.index[i + k]); }); volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; }
  assert.ok(volume > 0.002, `volume ${volume.toFixed(4)} m3`);
});

test('behind a menu (dt = 0) he keeps his pose and nothing moves; close to the camera he fades', () => {
  const player = { pos: [5, 100, 7], vel: [0, 0, -6], heading: 0, facing: 0, up: [0, 1, 0], lean: 0, crouch: 0, state: 'ride', stride: { phase: 0.1, strength: 0.6 }, spin: 0, flip: 0, trick: null, airTime: 0, height: 0 };
  const g = { mode: 'play', player, cam: { pos: [5, 101.5, 12] }, air: { wet: 0, wind: 0.2, windDir: 1 }, renderer: {} }, h = new Pamacs(g); h.upload = () => { h.moved = true; };               // no graphics here
  for (let i = 0; i < 30; i++) { player.pos[2] -= 0.1; player.stride.phase += 0.02; h.update(g, 1 / 60); }
  assert.ok(h.visible && h.moved); const bones = [...h.rig.bones], cords = [...h.cords.N];
  for (let i = 0; i < 2; i++) h.update(g, 0);
  assert.equal(h.moved, false); assert.deepEqual([...h.rig.bones], bones); assert.deepEqual([...h.cords.N], cords);
  assert.equal(h.fade, 0); g.cam.pos = [5, 101, player.pos[2] + 0.3]; assert.equal(h.fade, 1, 'the camera is inside him');
  g.cam.pos[2] += 0.6; g.chase = { near: 1 }; assert.ok(h.fade > 0.5 && h.fade < 0.9, 'a veil, so that one sees where one goes');
});

test('the demo ends at the place asked for, with the wheels on the ground of that place', () => {
  const ground = (x, z) => 100 + 0.12 * Math.sin(x * 0.4) + 0.05 * Math.cos(z * 0.7), at_ = [30, -40];                 // a street that is not level
  for (const name of ['stride', 'sprint', 'curveLeft', 'idle']) {
    const world = { list: [], down: (x, z, y, hit) => { hit.y = ground(x, z); return hit.y <= y; } }, g = { mode: 'play', features: [], cam: { pos: [0, 0, 0] }, air: { wet: 0, wind: 0, windDir: 0 }, renderer: {}, emit() {}, solid: { world, heightAt: ground } }, h = g.pamacs = new Pamacs(g); h.upload = () => {};
    const demo = new Demo(g, name, 0.2, { view: 'near', at: at_, heading: 45 }); g.player = demo.player; assert.equal(demo.update(1 / 60), true);
    assert.ok(Math.hypot(h.pos[0] - at_[0], h.pos[2] - at_[1]) < 1e-6, `${name}: ${h.pos}`);
    for (const i of SIDES) if (h.rig.X[FOOT[i] + 7] === 1) { const [x, y, z] = h.rig.touch[i], gap = h.pos[1] + y - ground(h.pos[0] + x, h.pos[2] + z); assert.ok(Math.abs(gap) < 0.02, `${name}: wheel ${gap.toFixed(3)} m from the ground`); }
  }
});
