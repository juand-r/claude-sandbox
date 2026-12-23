// node --test tests/enemy_rig.test.mjs     The body of the Meszelo: poses, steps, bristles, pole, bucket, and the shapes that are drawn.
import test from 'node:test';
import assert from 'node:assert/strict';
import { BONE, GUIDES, NODES, REACH, Rig, ROW, ROWS, Shown, SIZE, WIDTH } from '../web/src/game/enemy_rig.js';
import { NAMES, TIME } from '../web/src/game/enemy_moves.js';
import { MATERIAL, PART, STRANDS, STRAND_FLOATS, stiffParts, strands } from '../web/src/game/enemy_mesh.js';
import { SKIN, Skin } from '../web/src/game/enemy_skin.js';
import { VIEWS, camera } from '../web/src/game/enemy_demo.js';
import { Chunk, CollisionWorld, SURF } from '../web/src/world/collide.js';
import { rng } from '../web/src/core/math.js';

const STEP = 1 / 60, flat = () => 100;
// Runs an act and calls each(rig, t, numbers of the drawing) after every step.
function play(rig, name, seconds, { speed = 0, turn = 0, ground = flat, dt = STEP, each = () => {}, more = {} } = {}) {
  const d = new Float32Array(ROWS * WIDTH * 4), at = rig.at ??= { pos: [0, ground(0, 0), 0], heading: 0.4, vel: [0, 0] };
  for (let t = dt; t <= seconds; t += dt) {
    at.heading += turn * dt; const f = [Math.sin(at.heading), -Math.cos(at.heading)], x = at.pos[0] + f[0] * speed * dt, z = at.pos[2] + f[1] * speed * dt;
    at.pos = [x, ground(x, z), z]; at.vel = [f[0] * speed, f[1] * speed];
    rig.update(dt, at, { name, t, wallAt: { p: [x + 3 * f[0], z + 3 * f[1]], n: [-f[0], -f[1]] }, ...more }, ground); each(rig, t, rig.write(d));
  }
  return rig;
}

test('every act gives numbers, stays inside the box that is tested against the picture, and never breaks the stiff parts', () => {
  for (const name of NAMES) for (const mood of [0, 1]) play(new Rig(), name, (TIME[name] ?? 4) + 0.5, { speed: name === 'walk' ? 4.6 : 0, more: { mood, look: { a: 2.5, dist: 6, k: 1 }, dir: mood ? 1 : -1, from: 2 }, each: (r, t, d) => {
    for (let k = 0; k < d.length; k += 4) {
      const row = Math.floor(k / 4 / WIDTH), col = k / 4 % WIDTH; assert.ok(Number.isFinite(d[k] + d[k + 1] + d[k + 2]), `${name} at ${t}`);
      if (row === ROW.front || row < ROW.tails && col >= NODES || row >= ROW.bones && col % 4 < 3) continue;                                   // directions, not places
      assert.ok(Math.max(Math.abs(d[k]), Math.abs(d[k + 2])) < REACH.side && d[k + 1] < REACH.up && d[k + 1] > -REACH.down, `${name} at ${t.toFixed(2)} s reaches ${[d[k], d[k + 1], d[k + 2]]}`);
    }
    for (const b of Object.values(BONE)) {                         // right, up, back: length 1, square to each other, not mirrored
      const q = (ROW.bones * WIDTH + b * 4) * 4, [x, y, z] = [0, 4, 8].map((o) => [d[q + o], d[q + o + 1], d[q + o + 2]]), dot = (a, c) => a[0] * c[0] + a[1] * c[1] + a[2] * c[2], det = x[0] * (y[1] * z[2] - y[2] * z[1]) - x[1] * (y[0] * z[2] - y[2] * z[0]) + x[2] * (y[0] * z[1] - y[1] * z[0]);
      assert.ok(Math.abs(det - 1) < 0.02 && Math.abs(dot(x, y)) < 0.02 && Math.abs(dot(y, z)) < 0.02, `${name} at ${t.toFixed(2)} s: part ${b}, volume ${det}`);
    }
  } });
});

test('feet that stand do not glide, whether he strolls, hurries or walks in a circle', () => {
  for (const [speed, turn] of [[1.9, 0], [4.6, 0], [1.9, 0.5]]) {
    const rig = play(new Rig(), 'walk', 2, { speed, turn }), was = rig.guide.map(() => null); let stood = 0, worst = 0;
    play(rig, 'walk', 4, { speed, turn, each: (r) => r.guide.forEach((g, i) => { const p = r.world(g.foot), q = was[i]; if (q && g.air < 0 && q.air < 0) { stood++; worst = Math.max(worst, Math.hypot(p[0] - q.p[0], p[2] - q.p[2])); } was[i] = { p, air: g.air }; }) });
    assert.ok(stood > 1500, 'most feet stand most of the time: ' + stood); assert.ok(worst < 0.012, `a standing foot moved ${worst} m in one step at ${speed} m/s`);
    assert.ok(rig.steps > 6, 'he takes steps: ' + rig.steps);
  }
});

test('bristles stay above the ground, also on a slope and over a kerb', () => {
  const street = (x, z) => 100 + 0.12 * x + (z < -6 ? 0.16 : 0);
  for (const name of ['walk', 'mop', 'sweep', 'slap', 'stagger', 'dance']) play(new Rig(), name, 6, { speed: name === 'walk' ? 2 : 0.8, ground: street, each: (r, t) => { if (t < 0.5) return; for (let i = 0; i < GUIDES * NODES; i++) { const p = r.world([r.n[i * 3], r.n[i * 3 + 1], r.n[i * 3 + 2]]); assert.ok(p[1] > street(p[0], p[2]) - 0.30, `${name}: ${street(p[0], p[2]) - p[1]} m under the street at ${t.toFixed(2)} s`); } } });
});

test('a leap to another place leaves nothing behind, and long pauses do not tear him apart', () => {
  const rig = play(new Rig(), 'walk', 2, { speed: 4 }); rig.at.pos = [900, 100, -700]; const calm = (r) => { for (let i = 0; i < r.n.length; i += 3) assert.ok(Math.hypot(r.n[i], r.n[i + 2]) < 4 && Math.hypot(r.nv[i], r.nv[i + 1], r.nv[i + 2]) < 6, `chain at ${[...r.n.slice(i, i + 3)]}, speed ${[...r.nv.slice(i, i + 3)]}`); };
  play(rig, 'stand', STEP * 1.5, { each: calm }); assert.ok(Math.abs(rig.pos[0] - 900) < 1);
  for (const dt of [0.1, 0.25, 1, 7]) play(rig, 'walk', dt * 5, { speed: 2, dt, each: (r) => { for (const v of r.n) assert.ok(Math.abs(v) < 12, `after a step of ${dt} s: ${v}`); } });
});

test('he presses down: the hem grows; he is thrown up: it does not touch the street', () => {
  const low = play(new Rig(), 'mop', 1).hem, high = play(new Rig(), 'stand', 1).hem; assert.ok(low > high + 0.3, `${low} against ${high}`);
  let up = 0; play(new Rig(), 'full', TIME.full, { each: (r) => { up = Math.max(up, Math.min(...r.guide.map((g) => g.foot[1]))); } }); assert.ok(up > 0.6, 'he jumps for joy, all bristles off the ground: ' + up);
});

test('warnings can be read from the shape: he looks very different half a second before the blow', () => {
  const shape = (name, t) => { const r = play(new Rig(), 'stand', 1); play(r, name, t); return { top: r.tip.p[1], width: r.hem, twist: r.get('twist'), pail: r.pail.p[1], y: r.waist[1], back: r.tip.p[0] * Math.sin(r.heading) - r.tip.p[2] * Math.cos(r.heading) }; }, rest = shape('stand', 1);
  const sweep = shape('sweepWarn', TIME.sweepWarn - 0.15); assert.ok(Math.abs(sweep.twist) > 1.5 && sweep.width < rest.width * 0.95, JSON.stringify(sweep));
  const slap = shape('slapWarn', TIME.slapWarn - 0.15); assert.ok(slap.back < -2.5 && slap.y > rest.y + 0.4, 'the pole goes far back over his shoulder: ' + JSON.stringify(slap));
  const flood = shape('floodWarn', TIME.floodWarn - 0.15); assert.ok(flood.top < rest.top - 1.5, 'he bends down over his bucket: ' + JSON.stringify(flood));
});

test('in the slap the pole lies on the street, so that one can slide on it', () => {
  const r = play(new Rig(), 'slapWarn', TIME.slapWarn); play(r, 'slap', 1.1); for (const i of [3, 5, 7]) assert.ok(r.pole[i * 3 + 1] < 1.25 && r.pole[i * 3 + 1] > 0, `point ${i} is ${r.pole[i * 3 + 1]} m high`);
  const f = [Math.sin(r.heading), -Math.cos(r.heading)]; assert.ok(r.tip.p[0] * f[0] + r.tip.p[2] * f[1] > 5.5, 'full length');
});

test('the stiff parts: closed and turned outwards, every part and paint known; the first strands cover him all around', () => {
  const m = stiffParts(), f = new Float32Array(m.vertices), u = new Uint8Array(m.vertices), volume = {}; assert.ok(m.count < 65536 && m.index.length % 3 === 0 && Math.max(...m.index) < m.count);
  for (let t = 0; t < m.index.length; t += 3) { const [a, b, c] = [0, 1, 2].map((k) => { const i = m.index[t + k]; return [f[i * 6], f[i * 6 + 1], f[i * 6 + 2]]; }), i = m.index[t] * 24, part = u[i + 20]; assert.ok(Object.values(PART).includes(part) && Object.values(MATERIAL).includes(u[i + 21])); volume[part] = (volume[part] ?? 0) + (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; }
  assert.equal(Object.keys(volume).length, Object.keys(PART).length); for (const [part, v] of Object.entries(volume)) if (+part !== PART.shell) assert.ok(v > 0, `part ${part} is inside out: ${v}`);
  const s = strands(); assert.equal(s.length, (STRANDS + 2) * STRAND_FLOATS); for (const n of [48, 100, 300, STRANDS]) { const a = Array.from({ length: n }, (_, i) => s[(i + 2) * STRAND_FLOATS]).sort((x, y) => x - y); assert.ok(Math.max(...a.map((x, i) => (a[i + 1] ?? a[0] + 1) - x)) < 2.7 / n, `${n} strands leave a gap`); }
  assert.ok(SIZE.bristle > SIZE.rest, 'the bristles reach the ground');
});

test('a splash stays where it has hit, runs down, joins across his back, and is cheap', () => {
  const at = (skin, angle, high) => skin.data[(Math.floor(high * SKIN.h) * SKIN.w + ((Math.floor(angle / (2 * Math.PI) * SKIN.w) % SKIN.w) + SKIN.w) % SKIN.w) * 4 + 3], colored = (skin) => { let n = 0; for (let i = 3; i < skin.data.length; i += 4) n += skin.data[i] > 127; return n; };
  const skin = new Skin(), r = rng(4); skin.splash(1, 0.4, 0.8, 2, r); assert.ok(at(skin, 1, 0.4) > 200); assert.equal(at(skin, 1 + Math.PI, 0.4), 0); const first = colored(skin), middle = () => { let sum = 0; for (let j = 0; j < SKIN.h; j++) for (let i = 0; i < SKIN.w; i++) if (skin.data[(j * SKIN.w + i) * 4 + 3] > 127) sum += j; return sum / colored(skin); }, before = middle();
  for (let t = 0; t < 6; t += 1 / 60) skin.update(1 / 60); assert.ok(colored(skin) > first, 'drips add colour'); assert.ok(middle() < before - 0.5, `they run down: ${before} -> ${middle()}`); assert.equal(skin.drips.length, 0, 'and come to rest'); skin.dirty = false; skin.update(1); assert.equal(skin.dirty, false, 'nothing to send when nothing moves');
  const back = new Skin(); back.splash(Math.PI * 2, 0.3, 0.8, 1, r); assert.ok(at(back, 0.05, 0.3) > 200 && at(back, -0.05, 0.3) > 200, 'no seam'); back.clear(); assert.equal(colored(back), 0);
});

test('the cameras for pictures stay in the street, and he is in the picture from hem to hat', () => {
  const HALF = 8, HIGH = 20, wall = (x, side) => { const p = [[x, 100, 200], [x, 100, -400], [x, 100 + HIGH, -400], [x, 100 + HIGH, 200]], o = side < 0 ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]; return o.flatMap((i) => p[i]); }, world = new CollisionWorld();
  world.add('street', new Chunk(Float32Array.from([...wall(-HALF, -1), ...wall(HALF, 1)]), Uint16Array.from([1, 1, 1, 1].map(() => SURF.wall)))); assert.ok(world.ray([0, 103, 0], [1, 0, 0], 20, {}) && world.ray([0, 103, 0], [-1, 0, 0], 20, {}), 'the walls face the street');
  const whole = ['game', 'wide', 'front', 'front34', 'side', 'left', 'back34', 'back', 'street', 'far'];
  for (const [name, view] of Object.entries(VIEWS)) for (const d of [-4.8, 0, 4.8]) for (const heading of [0, Math.PI]) {
    const c = camera(view, [d, 100, 0], heading, 0, world), what = `${name} at ${d}`; assert.ok(Math.abs(c.pos[0]) < HALF - 0.5, `${what}: camera at ${c.pos[0].toFixed(1)}`); if (!whole.includes(name)) continue;
    const far = Math.hypot(c.pos[0] - d, c.pos[2]); for (const y of [0.3, 8.2]) assert.ok(Math.abs(Math.atan2(100 + y - c.pos[1], far) - c.pitch) < c.fov / 2, `${what}: ${y} m above the ground is outside of the picture`);
  }
  const free = camera(VIEWS.side, [0, 100, 0], 0); assert.ok(Math.abs(free.pos[0] - 15) < 1e-9 && !free.mirror, 'without houses the view is as written');
});

test('he is drawn moving evenly, whatever the rhythm of the pictures', () => {
  for (const dt of [() => 1 / 60, (i) => 1 / 60 + (i % 3 - 1) * 2e-4, () => 1 / 144, () => 1 / 75, () => 1 / 30]) {
    const rig = new Rig(), shown = new Shown(), at = { pos: [0, 100, 0], heading: 0, vel: [0, -4.6] }; let was = null, least = 9, most = 0, tips = 0;
    for (let i = 0, t = 0; t < 3; i++) {
      const h = dt(i); t += h; at.pos = [0, 100, -4.6 * t]; rig.update(h, at, { name: 'walk', t }, flat); shown.take(rig, i === 0);
      if (was && t > 1) { const v = Math.hypot(shown.pos[0] - was[0], shown.pos[2] - was[2]) / h; least = Math.min(least, v); most = Math.max(most, v); }
      was = [...shown.pos]; for (const v of shown.data) if (!Number.isFinite(v)) tips++;
    }
    assert.ok(least > 4.5 && most < 4.7, `between ${least.toFixed(2)} and ${most.toFixed(2)} m/s at ${(1 / dt(1)).toFixed(0)} pictures/s`); assert.equal(tips, 0);
  }
});
