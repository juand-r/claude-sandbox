// node --test tests/enemy_brain.test.mjs     What the Meszelo does, against scripted skaters (enemy_stage.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';
import { Chunk, CollisionWorld, SURF } from '../web/src/world/collide.js';
import { RULES, SWEEP, WAVE } from '../web/src/game/enemy_brain.js';
import { rng } from '../web/src/core/math.js';
import { Skater, Stage } from './enemy_stage.mjs';

const SEEDS = [1, 2, 3, 4], over = (g) => !g.brain.active, full = (g) => g.brain.turned;
const LAP = { start: [0, -60], speed: 9, reach: 38, every: 8.4, side: 1 };                     // up and down the street, past him each time, with one hop on each way
const fight = (seed, options) => { const g = new Stage({ seed, ...options }); g.player.pos = [0, 100, -60]; g.brain.call([[0, 0, -110], [0, 0, -10]]); return g; };

test('simple play beats him within 90 seconds: small hops near him, no matter whether he hits', () => {
  for (const seed of SEEDS) for (const jumpWaves of [false, true]) {
    const g = fight(seed), t = g.run(120, { skater: new Skater({ start: [0, -60], jumpWaves }), done: full });
    assert.ok(full(g) && t < 90, `seed ${seed}, ${jumpWaves ? 'jumping' : 'not jumping'} over waves: ${t.toFixed(0)} s, colour ${g.brain.colour}`); assert.ok(t > 20, `not in a moment either: ${t.toFixed(0)} s`);
    assert.equal(g.count('enemy', 'turned'), 1); assert.ok(g.count('enemy', 'hit') >= 4);
  }
});

test('a beginner who keeps some distance and tumbles still wins, because it gets easier', () => {
  for (const seed of SEEDS) { const g = fight(seed), sk = new Skater({ start: [0, -60], size: 0.1, every: 7, reach: 24, speed: 6 }), t = g.run(240, { skater: sk, done: (s) => full(s) || over(s) }); assert.ok(full(g), `seed ${seed}: gone after ${t.toFixed(0)} s at ${g.brain.colour.toFixed(2)}, ${sk.falls} falls`); }
});

test('great combos beat him fast, but not at once', () => { for (const seed of SEEDS) { const g = fight(seed), t = g.run(90, { skater: new Skater({ start: [0, -60], size: 0.8, every: 7 }), done: full }); assert.ok(full(g) && t > 15 && t < 60, `${t}`); } });

test('full of colour: he gives back every place that he has whitened, dances for a minute, then he is gone', () => {
  const g = fight(3); g.run(120, { skater: new Skater({ start: [0, -60] }), done: full }); const taken = g.paint.erased.slice(); assert.ok(taken.length > 20); const at = g.time;
  g.run(120, { skater: new Skater({ start: [0, -60] }), done: over }); assert.ok(over(g)); const t = g.time - at; assert.ok(t > 60 && t < 80, `he stayed for ${t} s`);
  for (const [x, z] of taken) assert.equal(g.paint.at(x, z), 1, `still white at ${x}, ${z}`); assert.equal(g.count('enemy', 'gone'), 1); assert.equal(g.heard.filter(([n]) => n === 'knock').filter(([, , w]) => w > at).length, 0, 'a dancer hits nobody'); assert.equal(g.brain.debts.length, 0);
});

test('nobody comes: he works, he gives up, and one good trick there brings the colour back', () => {
  const g = fight(1); g.player.pos = [0, 100, 400]; const t = g.run(200, { done: over }); assert.ok(over(g) && t > RULES.missed && t < RULES.missed + 20, `gone after ${t} s`); assert.equal(g.count('enemy', 'turned'), 0);
  const taken = g.paint.erased.slice(), white = () => taken.filter(([x, z]) => g.paint.at(x, z) < 0.5).length; assert.ok(white() > taken.length * 0.8, 'he has whitened the street'); g.run(20); assert.ok(white() > 0, 'nothing comes back by itself');
  g.emit('comboEnd', { size: 0.05, points: 60, count: 1, clean: 1, pos: [0, 100, -60] }); g.run(5); assert.ok(white() > 0, 'a tiny hop is not enough'); g.emit('comboEnd', { size: 0.2, points: 260, count: 2, clean: 1, pos: [2, 100, -60] }); g.run(6); assert.equal(white(), 0);
});

test('he also leaves after four minutes with somebody who only watches', () => { const g = fight(2), sk = new Skater({ start: [0, -60], wait: 1e9 }), t = g.run(400, { skater: sk, done: over }); assert.ok(over(g) && t < RULES.stay + 15, `${t}`); assert.ok(g.brain.colour < 0.01); });

test('every blow is announced at least half a second before it can reach anybody, and there is time to breathe between two', () => {
  let blows = 0; for (const seed of SEEDS) {
    const g = fight(seed); g.run(120, { skater: new Skater({ ...LAP, size: 0.02 }) }); let warned = -9, last = -99;
    for (const [n, d, t] of g.heard) { if (n === 'enemyMove' && d.what === 'warn') warned = t; if (n === 'enemyMove' && ['sweep', 'slap', 'flood'].includes(d.what)) assert.ok(t - warned >= 0.5, `${d.what} ${t - warned} s after the warning`); if (n === 'knock' && d.hard) { blows++; assert.ok(t - warned >= 0.55, `${d.why} ${t - warned}`); assert.ok(t - last >= RULES.mercy, `${t - last} s after the last`); last = t; } }
  }
  assert.ok(blows > SEEDS.length, `he does hit somebody who is careless: ${blows} times`);
});

test('the wave can be jumped over: whoever hops in time is never hit by it', () => {
  let waves = 0, hops = 0; for (const seed of SEEDS) { const g = fight(seed), sk = new Skater({ ...LAP, wait: 1e9, jumpWaves: true }); g.run(5, { skater: sk }); g.brain.colour = 0.02; g.run(60, { skater: sk }); waves += g.count('enemyMove', 'slap'); hops += g.count('enemyMove', 'dodged'); assert.equal(g.heard.filter(([n, d]) => n === 'knock' && d.why === 'wave' && d.hard).length, 0, `seed ${seed}`); }
  assert.ok(waves > 5 && hops > 3, `${waves} waves, ${hops} jumps`); assert.ok(WAVE.clear < 0.9, 'lower than a small hop');
});

test('who stands still far enough away is not reached by the skirt; who stands beside him is pushed off, softly', () => {
  const g = fight(1), stand = (far) => ({ update() { const e = g.brain, p = g.player; if (e.pos) p.pos = [e.pos[0], 100, e.pos[2] - far]; } }); g.brain.anger = 1; g.run(8); g.brain.go('sweepWarn', { dir: 1 }); g.brain.slow = 1;
  g.run(2, { skater: stand(SWEEP.reach + 0.5) }); assert.equal(g.count('knock'), 0); g.brain.go('stand'); g.run(1, { skater: stand(1.5) }); const k = g.heard.find(([n]) => n === 'knock')[1]; assert.equal(k.hard, false); assert.ok(k.push[2] < 0, 'away from him'); assert.ok(Math.hypot(...k.push) < 5);
  // whoever rides into him bounces off: the push is more than the speed with which he came
  const h = fight(1); h.run(8); h.brain.go('stand'); h.brain.cool = 99; const p = h.player; p.vel = [0, 0, 9]; p.pos = [h.brain.pos[0], 100, h.brain.pos[2] - 1.8]; h.run(1 / 60); const b = h.heard.find(([n]) => n === 'knock')[1]; assert.ok(!b.hard && 9 + b.push[2] < -1 && b.push[2] > -13, `${b.push}`);
});

// ---- the street ----
const bent = [{ points: [[0, 0], [0, -70], [45, -110], [120, -112]], left: 6, right: 6, name: 'Kazinczy utca' }, { points: [[0, -70], [-60, -70]], left: 5, right: 5, name: 'Dob utca' }];
const outside = (x, z) => Math.min(...bent.flatMap((s) => s.points.slice(1).map(([c, d], i) => { const [a, b] = s.points[i], u = c - a, v = d - b, t = Math.max(0, Math.min(1, ((x - a) * u + (z - b) * v) / (u * u + v * v))); return Math.hypot(x - a - u * t, z - b - v * t) - Math.min(s.left, s.right); })));

test('he never leaves the street and never leaps, whatever he does', () => {
  for (const seed of SEEDS.slice(0, 3)) {
    const g = new Stage({ seed, list: bent }), sk = new Skater({ start: [0, -20], size: 0.05 }); let was = null, worst = -9; g.player.pos = [0, 100, -40]; g.brain.call([0, -20]);
    g.run(260, { skater: sk, done: over, each: () => { const e = g.brain; if (!e.active || !e.path) return; const p = e.pos; assert.ok(Number.isFinite(p[0] + p[1] + p[2] + e.heading)); worst = Math.max(worst, outside(p[0], p[2])); if (was) assert.ok(Math.hypot(p[0] - was[0], p[2] - was[2]) < (e.act.name === 'sweepWarn' ? SWEEP.hop * 1.55 / SWEEP.hopTime : 7) / 60, `leapt ${Math.hypot(p[0] - was[0], p[2] - was[2])} m in ${e.act.name}`); was = [...p]; } });
    assert.ok(worst < -1.9, `seed ${seed}: his middle came as near as ${-worst} m to a front`);
  }
});

test('pauses, big steps and a player who is suddenly somewhere else do not disturb him', () => {
  for (const seed of SEEDS) {
    const r = rng(seed + 40), g = fight(seed), sk = new Skater({ start: [0, -60] }), leap = { knocked: (k) => sk.knocked(k), update(dt) { sk.g = g; sk.update(Math.min(dt, 0.1)); if (r() < 0.01) sk.at = [r() * 8000 - 4000, r() * 8000 - 4000]; if (r() < 0.05) sk.at = [r() * 8 - 4, -110 + r() * 100]; } };
    g.run(300, { skater: leap, dt: () => (r() < 0.05 ? 6 : r() < 0.2 ? 0.25 : r() * 0.05 + 1e-4), done: over }); const e = g.brain; assert.ok(Number.isFinite(e.pos[0] + e.pos[1] + e.pos[2] + e.colour)); assert.ok(Math.abs(e.pos[0]) < 8 && e.pos[2] < 1 && e.pos[2] > -201, `${e.pos}`);
    for (const v of e.rig.n) assert.ok(Math.abs(v) < 20);
  }
  const g = fight(1); g.brain.update(0); g.brain.update(NaN); assert.equal(g.brain.time, 0, 'a frame without time does nothing');
});

// ---- called and sent away ----
test('missions call and dismiss him: every order of calls ends with one message "gone" and nothing left behind', () => {
  for (const wait of [0, 0.5, 2.1, 4, 9, 20, 33]) { const g = fight(5); g.run(wait, { skater: new Skater({ start: [0, -60] }) }); if (!g.brain.active) continue; const was = g.count('enemy', 'gone'); g.brain.dismiss(); g.run(1); g.brain.dismiss(); g.run(6); assert.ok(over(g), `after ${wait} s`); assert.equal(g.count('enemy', 'gone'), was + 1); assert.equal(g.lines.size, 0, 'no rail stays on the street'); assert.equal(g.brain.wave, null); }
  const g = fight(5); g.run(5); g.brain.call([[0, 0, -100], [0, 0, -40]]); g.run(5); assert.ok(g.brain.active); assert.equal(g.count('enemy', 'coming'), 2); assert.equal(g.count('enemy', 'gone'), 0, 'a new call is no failure of the task'); assert.throws(() => g.brain.call([])); assert.throws(() => g.brain.call([[NaN, 0]]));
});

test('called to a white street he waits until it has its colour, so that there is something to lose', () => {
  const g = new Stage({ paint: false }); g.player.pos = [0, 100, -60]; g.brain.call([[0, -110], [0, -10]]); g.run(3.2); let n = 0; for (let z = -105; z < -15; z += 5) n += g.paint.at(0, z); assert.ok(n > 16, `${n} of 18 places have colour`);
});

test('called before the streets are loaded he comes as soon as they are there', () => { const g = new Stage(), S = g.brain.streets; g.brain.streets = null; g.brain.call([0, -50]); g.run(1); assert.ok(g.brain.active); assert.ok(g.brain.pos); g.brain.dismiss(); assert.ok(over(g)); g.brain.call([0, -50]); g.run(1); g.brain.streets = S; g.run(1); assert.equal(g.brain.act.name, 'enter'); });

// ---- on his own ----
test('called to a place without a street: one loud error, not one in every frame, whether the streets are there or still on their way', () => {
  const far = [5000, 5000], g = new Stage(), b = g.brain; assert.throws(() => b.call(far), /no street near 5000,5000/); assert.equal(b.active, false); g.run(2); b.call([[0, -30], [0, -100]]); assert.ok(b.active, 'the next call works');
  const late = new Stage(), S = late.brain.streets; late.brain.streets = null; late.brain.call(far); late.brain.streets = S; assert.throws(() => late.run(1), /no street near/); assert.equal(late.brain.active, false); late.run(2);
});

test('on his own he comes to a painted street, at its end, not before the player, and not more often than every four minutes', () => {
  const g = new Stage({ seed: 2 }), sk = { update() { g.player.pos = [0, 100, -80]; } }, came = []; g.on('enemy', (e) => { if (e.what === 'coming') came.push([g.time, e.pos]); else if (e.what === 'gone') for (let z = -200; z <= 0; z += 5) g.paint.splat(0, z, 11); });
  g.run(1000, { skater: sk, dt: 1 / 20 }); assert.ok(came.length >= 2 && came.length <= 4, `${came.length} visits in 17 minutes`); for (const [, p] of came) assert.ok(Math.abs(p[2] + 80) > 27 && Math.abs(p[2] + 80) < 80, `appeared ${Math.abs(p[2] + 80)} m away`);
  const gone = g.heard.filter(([n, d]) => n === 'enemy' && d.what === 'gone').map((h) => h[2]); came.slice(1).forEach(([t], i) => assert.ok(t - gone[i] >= RULES.apart - 1, `${t - gone[i]} s after the last visit`)); assert.equal(g.shots.length, came.length);
});
test('called before the net of streets is there: he waits without a body, and comes when it is loaded', () => {
  const g = new Stage({ seed: 1 }), net = g.brain.streets; g.brain.streets = null; g.brain.call([0, -60]); g.run(3); assert.ok(g.brain.active && !g.brain.here); assert.equal(g.shown, undefined, 'nothing to draw yet');
  g.brain.streets = net; g.run(1); assert.ok(g.brain.here); assert.equal(g.count('enemy', 'coming'), 1); assert.ok(g.shown.data.every(Number.isFinite));
});
test('he does not come: in explore mode, to a white street, during a task, to places of respect, into finished districts', () => {
  const never = (change, options) => { const g = new Stage(options); g.player.pos = [0, 100, -80]; change(g); g.run(900, { dt: 1 / 20 }); assert.equal(g.count('enemy', 'coming'), 0); };
  never((g) => { g.mode = 'explore'; }); never(() => {}, { paint: false }); never((g) => { g.missions = { active: { id: 'x' } }; }); never((g) => { g.score = { respect: () => 'a memorial' }; }); never((g) => { g.districts = { respect: () => null, open: () => false }; });
});

test('a task begins or the player goes exploring while he is there on his own: he leaves, and gives back what he took', () => {
  for (const change of [(g) => { g.missions = { active: { id: 'x' } }; }, (g) => { g.mode = 'explore'; }]) {
    const g = new Stage({ seed: 2 }); g.player.pos = [0, 100, -80]; g.run(400, { dt: 1 / 20, done: () => g.brain.active && g.time > g.shots.length && g.brain.time > 25 }); assert.ok(g.brain.active && g.brain.own); const n = g.paint.erased.length; assert.ok(n > 5);
    change(g); assert.ok(g.run(20, { done: over }) < 4); g.run(15); assert.equal(g.count('enemy', 'gone'), 1); for (const [x, z] of g.paint.erased) assert.equal(g.paint.at(x, z), 1, `still white at ${x}, ${z}`);
  }
  const g = fight(1); g.missions = { active: { id: 'x' } }; g.run(20); assert.ok(g.brain.active, 'the task that has called him does not send him away');
});

test('two streets whitened one after the other: a trick in each brings its colour back', () => {
  const list = [{ points: [[0, 0], [0, -200]], left: 8, right: 8, name: 'Dob utca' }, { points: [[400, 0], [400, -200]], left: 8, right: 8, name: 'Kazinczy utca' }], g = new Stage({ list }), marks = [];
  for (const x of [0, 400]) { g.player.pos = [x, 100, 900]; g.brain.call([[x, -100], [x, -10]]); const n = g.paint.erased.length; g.run(90, { done: over }); assert.ok(over(g)); marks.push(g.paint.erased.slice(n)); } assert.equal(g.brain.debts.length, 2);
  const white = (m) => m.filter(([x, z]) => g.paint.at(x, z) < 0.5).length; for (const i of [0, 1]) { assert.ok(white(marks[i]) > 5); g.emit('comboEnd', { size: 0.2, points: 1, count: 1, clean: 1, pos: [i * 400, 100, -60] }); g.run(6); assert.equal(white(marks[i]), 0); } assert.equal(g.brain.debts.length, 0);
});

test('when he is angry he goes after a player who stands off, and strikes only when the camera shows him', () => {
  for (const seed of SEEDS) {
    const g = fight(seed), b = g.brain, p = g.player; g.run(9); p.pos = [b.pos[0], 100, b.pos[2] + 7]; g.emit('trick', { name: 'mute', group: 'grab', base: 100 }); g.emit('land', { clean: 1 }); g.run(3); assert.ok(b.anger > 0, `seed ${seed}: angry`);
    p.pos = [0, 100, b.pos[2] + 34]; let least = 99; const look = (away) => { g.cam = { pos: [p.pos[0], 102, p.pos[2]], yaw: Math.atan2(b.pos[0] - p.pos[0], -(b.pos[2] - p.pos[2])) + (away ? Math.PI : 0) }; };
    const attacks = () => ['sweepWarn', 'slapWarn', 'floodWarn'].includes(b.act.name); let early = 0; look(true); g.run(14, { each: () => { look(true); least = Math.min(least, b.far); if (attacks()) early++; } });
    assert.ok(least < 16, `seed ${seed}: he came only to ${least.toFixed(0)} m`); assert.equal(early, 0, `seed ${seed}: a blow from behind`);
    assert.ok(g.run(14, { each: () => look(false), done: attacks }) < 14, `seed ${seed}: no blow although he is in the picture`);
  }
});

test('his turning is shown by a camera shot when it happens behind the player, but not in the middle of a combo, and not when it is seen anyway', () => {
  for (const [away, combo, shots] of [[true, null, 1], [true, {}, 0], [false, null, 0]]) {
    const g = fight(2), b = g.brain, p = g.player; g.run(9); p.pos = [2, 100, b.pos[2] + 9]; g.cam = { pos: [2, 102, p.pos[2]], yaw: 0 }; const look = () => { g.cam.yaw = Math.atan2(b.pos[0] - 2, -(b.pos[2] - p.pos[2])) + (away ? Math.PI : 0); }; look();
    g.score = { combo }; const held = []; g.skate = { held: false, hold(on) { this.held = on; held.push(on); } }; g.shots.length = 0; g.chase.shot = (s) => { g.shots.push(s); return new Promise(() => {}); };
    b.colour = 1; b.full(); g.run(6, { each: look }); assert.equal(g.shots.length, shots, `away ${away}, combo ${!!combo}`); assert.deepEqual(held, shots ? [true, false] : []);
    if (shots) assert.ok(Math.hypot(g.shots[0].look[0] - b.pos[0], g.shots[0].look[2] - b.pos[2]) < 4 && g.shots[0].from.every(Number.isFinite));
  }
});

test('he does not strike at somebody who will have passed him before the blow falls', () => {
  const g = fight(1), b = g.brain, p = g.player; g.run(9); b.anger = 2; b.cool = b.mercy = 0; b.turned = false; p.pos = [b.pos[0] + 3, 100, b.pos[2] + 3.5]; p.vel = [0, 0, -10]; b.far = 4.6; g.cam = { pos: [p.pos[0], 102, p.pos[2] + 4.8], yaw: 0 };
  assert.ok(b.watched() && !b.watched(0.6)); assert.equal(b.mayAttack(p), false); p.vel = [0, 0, -2]; assert.equal(b.mayAttack(p), true);
});

test('a new game: he is gone, and nothing of the old city comes back', () => {
  const g = fight(1); g.run(20); g.brain.restart(); assert.ok(over(g)); assert.equal(g.count('enemy', 'gone'), 1); assert.equal(g.brain.debts.length, 0); assert.equal(g.lines.size, 0); const n = g.paint.painted.length; g.emit('comboEnd', { size: 0.5, points: 1, count: 1, clean: 1, pos: [0, 100, -60] }); g.run(5); assert.equal(g.paint.painted.length, n);
});

test('the net of streets cannot be loaded: whoever called him hears that he is gone, and may call again', () => {
  const g = new Stage(), S = g.brain.streets; g.brain.streets = null; g.brain.call([0, -50]); g.run(2); g.brain.stranded(); assert.ok(over(g)); assert.equal(g.count('enemy', 'gone'), 1); g.brain.streets = S; g.brain.call([0, -50]); g.run(4); assert.ok(g.brain.active);
});

test('his camera shot holds the skater and lets him go again, and never comes in the middle of a combo', async () => {
  const g = new Stage({ seed: 2 }), held = []; let end; g.skate = { held: false, hold(on) { this.held = on; held.push(on); } }; g.chase.shot = (s) => { g.shots.push(s); return new Promise((r) => { end = r; }); }; g.score = { combo: { points: 10 } };
  g.player.pos = [0, 100, -80]; g.run(300, { dt: 1 / 20 }); assert.equal(g.shots.length, 0); g.score.combo = null; g.run(5); assert.equal(g.shots.length, 1); assert.deepEqual(held, [true]); end(); await null; await null; assert.deepEqual(held, [true, false]);
  g.skate.held = false; g.brain.call([0, -100]); assert.equal(held.length, 3); g.run(4); assert.deepEqual(held, [true, false, true, false], 'also when nobody says that the shot is over'); end(); await null; await null; assert.equal(held.length, 4);
});

test('trunks, lamps and cars do not stop him and are no house fronts', () => {
  const work = (trees) => {
    const g = new Stage({ seed: 3 }), b = g.brain, tri = [-60, 100, 60, 60, 100, 60, 60, 100, -260], surf = [0], box = (x, z, w, h, kind) => { const c = [[x - w, z + w], [x + w, z + w], [x + w, z - w], [x - w, z - w]]; c.forEach(([ax, az], i) => { const [bx, bz] = c[(i + 1) % 4]; tri.push(ax, 100, az, bx, 100, bz, bx, 100 + h, bz, ax, 100, az, bx, 100 + h, bz, ax, 100 + h, az); surf.push(kind, kind); }); };
    if (trees) for (let z = -190; z < 0; z += 9) for (const x of [-4.6, 4.6]) box(x, z, 0.25, 4, SURF.prop); g.solid = { world: new CollisionWorld() }; g.solid.world.add('street', new Chunk(Float32Array.from(tri), Uint16Array.from(surf)));
    let stopped = 0, n = 0, wide = 0; g.player.pos = [300, 100, 0]; b.call([[0, -30], [0, -150]]); g.run(55, { each: () => { n++; if (b.block > 0) stopped++; wide += Math.abs(b.d); if (b.act.name === 'wipe') assert.fail('wipes a tree'); } }); return [stopped, wide / n];
  }, [stopped, wide] = work(true), [, free] = work(false); assert.equal(stopped, 0); assert.ok(Math.abs(wide - free) < 0.8, `${wide} m from the middle, without trees ${free}`);
});

test('at the beginning of a task he comes out of the ground some way ahead, not on the player', () => {
  for (const z of [0, -10]) { const g = new Stage({ seed: 3 }); g.player.pos = [0, 100, z]; g.brain.call([[0, 0], [0, -190]]); g.run(0.1); const r = Math.hypot(g.brain.pos[0], g.brain.pos[2] - z); assert.ok(r > 22 && r < 28, `${r} m away`); }
});

test('on his own visit he stays out of a place of respect beside his street', () => {
  const quiet = (x, z) => z < -150, g = new Stage({ seed: 3 }); g.score = { respect: (x, z) => (quiet(x, z) ? 'a churchyard' : null) }; let deep = 0, came = false;
  g.run(500, { dt: 1 / 20, skater: { update() { g.player.pos = [0, 100, -75]; } }, each: () => { if (g.brain.active) { came = true; if (quiet(...g.brain.pos.filter((_, i) => i !== 1))) deep++; } } });
  assert.ok(came); assert.equal(deep, 0);
});

test('houses on one side only: he works on that side, whichever it is, and in a square he keeps to the middle', () => {
  const strokes = (left, right) => { const g = new Stage({ seed: 3, list: [{ points: [[0, 0], [0, -300]], left, right, name: 'Szőlő utca' }] }), b = g.brain, sides = { left: 0, right: 0 }; g.player.pos = [400, 100, 0]; b.call([[0, -10], [0, -290]]); g.run(58, { each: () => { if (b.act.name === 'wipe' && b.act.t < 0.02) sides[b.act.wallAt.p[0] < 0 ? 'left' : 'right']++; } }); return sides; };
  const west = strokes(12, 18), east = strokes(18, 12), none = strokes(18, 18); assert.ok(west.left > 8 && !west.right, JSON.stringify(west)); assert.ok(east.right > 8 && !east.left, JSON.stringify(east)); assert.deepEqual(none, { left: 0, right: 0 });
});

test('under a bridge he bends: nothing of him goes through its ceiling, and afterwards he is tall again', () => {
  const quad = (x0, z0, x1, z1, y, up) => { const p = [[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], o = up ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]; return o.flatMap((i) => p[i]); };
  for (const ceiling of [106.4, 104.8]) {
    const g = new Stage({ seed: 2 }), b = g.brain; g.solid = { world: new CollisionWorld() };
    g.solid.world.add('street', new Chunk(Float32Array.from([...quad(-60, -260, 60, 60, 100, true), ...quad(-9, -92, 9, -74, ceiling, false)]), Uint16Array.from([0, 0, SURF.wall, SURF.wall])));
    g.player.pos = [300, 100, 0]; b.call([[0, -30], [0, -150]]);            // nobody disturbs him, and he does not give up (away = 0)
    let under = 0, most = 0, tall = 0; g.run(230, { done: () => b.pos && b.pos[2] < -125, each: () => {
      b.away = 0; if (!b.active || b.act.name === 'wait' || b.act.name === 'enter') return; let top = 0; for (let i = 1; i < b.rig.pole.length; i += 3) { const z = b.pos[2] + b.rig.pole[i + 1]; if (z > -92 && z < -74) most = Math.max(most, b.pos[1] + b.rig.pole[i]); top = Math.max(top, b.rig.pole[i]); }
      if (b.pos[2] > -90 && b.pos[2] < -76) under++; if (b.pos[2] < -118) tall = Math.max(tall, top);
    } });
    assert.ok(under > 60, `${under} steps under the bridge`); assert.ok(most < ceiling, `highest point below a ceiling of ${ceiling}: ${most}`); assert.ok(tall > 8, `${tall} m tall behind it`);
  }
});

// ---- the extras ----
const with_ = (update, before = 9) => { const g = fight(1); g.run(before); g.brain.go('stand'); g.brain.cool = 99; const c = g.brain.colour; g.run(9, { skater: { update: (dt) => { g.brain.cool = 99; if (g.brain.act.name === 'mop' || g.brain.act.name === 'walk') g.brain.go('stand'); update(g, dt); } } }); return [g, g.brain.colour - c, g.heard.filter(([n, d]) => n === 'enemyMove' && d.what === 'extra').map(([, d]) => d.name)]; };
test('riding around him counts, half a circle does not', () => {
  let a = 0; const ring = (most) => (g, dt) => { a = Math.min(most, a + 1.1 * dt); const e = g.brain; g.player.pos = [e.pos[0] + 9 * Math.sin(a), 100, e.pos[2] + 9 * Math.cos(a)]; g.player.state = 'ride'; };
  const [, gain, names] = with_(ring(7)); assert.deepEqual(names, ['circle']); assert.ok(gain > 0.08); a = 0; assert.deepEqual(with_(ring(3))[2], []);
});
test('riding in circles alone does not beat him: every further circle without a trick counts half', () => {
  let a = 0; const g = fight(2); g.run(5); g.run(90, { skater: { update(dt) { const e = g.brain, before = g.player.pos; e.cool = 9; a += 1.0 * dt; g.player.pos = [e.pos[0] + 8 * Math.sin(a), 100, e.pos[2] + 8 * Math.cos(a)]; g.player.vel = [0, 0, 0]; } } });
  const rounds = g.heard.filter(([n, d]) => n === 'enemyMove' && d.name === 'circle').length; assert.ok(rounds > 8, `${rounds} circles`); assert.ok(g.brain.colour > 0.15 && g.brain.colour < 0.45, `${g.brain.colour}`);
});
test('jumping over him counts once for each jump', () => {
  let t = 0; const [, gain, names] = with_((g, dt) => { t += dt; const e = g.brain, u = Math.min(1, t / 1.6), p = g.player; p.pos = [e.pos[0], 100 + 40 * u * (1 - u), e.pos[2] - 12 + 24 * u]; p.state = u < 1 && u > 0 ? 'air' : 'ride'; });
  assert.deepEqual(names, ['over']); assert.ok(gain > 0.1);
});
test('his pole on the street is a rail; sliding on it paints him', () => {
  const g = fight(1); g.run(6); const e = g.brain; e.anger = 1; e.go('slap', { along: 1 }); g.run(0.6); assert.equal(g.lines.get('enemy').length, 3); for (const { a, b } of g.lines.get('enemy')) assert.ok(a[1] > 100 && a[1] < 101.6 && Math.hypot(a[0] - b[0], a[2] - b[2]) > 0.5);
  const c = e.colour; g.run(1, { skater: { update() { const l = g.lines.get('enemy')?.[1]; if (!l) return; g.player.pos = [...l.a]; g.player.state = 'grind'; } } }); assert.ok(e.colour - c > 0.15, `gain ${e.colour - c}`); g.run(3); assert.equal(g.lines.size, 0);
});
test('his flood makes the ground slippery for a while, and only there', () => {
  const g = fight(1); g.run(6); const e = g.brain; e.go('flood'); g.run(2.2); const p = e.puddles.find((q) => q.kind === 'flood'); assert.ok(p); assert.equal(e.slippery(p.x, p.z), 1); assert.equal(e.slippery(p.x + 30, p.z), 0); g.run(14); assert.equal(e.slippery(p.x, p.z), 0);
});
test('a landing with a trick beside him colours him at once, one without a trick does not; a lost combo is forgotten', () => {
  const g = fight(1), e = g.brain, p = g.player; g.run(6); e.cool = 99; p.pos = [e.pos[0], 100, e.pos[2] - 6];
  g.emit('land', { clean: 1 }); g.run(0.8); assert.equal(e.colour, 0); for (const order of [['trick', 'land'], ['land', 'trick']]) { const was = e.colour; for (const n of order) g.emit(n, { name: 'mute' }); g.run(0.7); assert.ok(e.colour > was + 0.02, `${order}: ${e.colour - was}`); }
  g.emit('comboLost', {}); const was = e.colour; p.pos = [e.pos[0], 100, e.pos[2] - 90]; g.emit('comboEnd', { size: 1, points: 1, count: 1, clean: 1, pos: [...p.pos] }); g.run(1); assert.equal(e.colour, was, 'the end of another combo, far away');
});
test('a hit far away is nothing, a hit nearby is worth more than one in the middle', () => {
  const gain = (far) => { const g = fight(1); g.run(6); const e = g.brain; e.cool = 99; g.player.pos = [e.pos[0], 100, e.pos[2] - far]; g.emit('comboEnd', { size: 0.3, points: 1, count: 1, clean: 1, pos: [...g.player.pos] }); g.run(1); return e.colour; }, [a, b, c] = [5, 18, 40].map(gain); assert.ok(a > b * 1.3 && b > 0 && c === 0, `${a} ${b} ${c}`);
});
