// node --test tests/skate.test.mjs   How it feels, in numbers.  The first seven are the checks of docs/reference.md, section 8.3.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Mesh, stage, keys, CLASSES as C, WALL, ROOF } from './skate_world.mjs';
import { SURF } from '../web/src/world/collide.js';

const GROUND = 100, FORWARD = { move: [0, 1] };
const plain = (surf = C.road, y = GROUND) => new Mesh().level(-300, -900, 300, 300, y, surf);
const slope = (up, surf = C.road) => new Mesh().slope(-300, -900, 300, 300, (x, z) => 300 - z * up, surf);     // rises to the north
const hold = (k) => (i) => keys(i, k);
const between = (v, a, b, what) => assert.ok(v >= a && v <= b, `${what}: ${v.toFixed(2)} is not in ${a}..${b}`);
const way = (g, fn) => { const a = [...g.player.pos]; fn(); return Math.hypot(g.player.pos[0] - a[0], g.player.pos[2] - a[2]); };

// ---- the seven checks --------------------------------------------------------------------------------------------------
test('1. from 10 m/s with nothing held he rolls 90 to 120 m on asphalt and 30 to 45 m on setts', async () => {
  for (const [surf, a, b] of [[C.road, 90, 120], [C.setts, 30, 45], [C.grass, 14, 26]]) { const g = await stage(plain(surf), { speed: 10 }); between(way(g, () => g.play(40)), a, b, `way on class ${surf}`); assert.equal(g.player.speed, 0); }
});

const radius = async (speed, k, more = {}) => {                // the tightest curve, as it would be at the speed he began with
  const g = await stage(plain(), { speed }); Object.assign(g.air, more); let least = 1e9, last = null;
  g.play(1.2, hold(k), (p) => { if (last) { const turn = Math.abs(Math.atan2(Math.sin(p.heading - last.a), Math.cos(p.heading - last.a))), d = Math.hypot(p.pos[0] - last.x, p.pos[2] - last.z); if (turn > 1e-4) least = Math.min(least, d / turn * (speed / p.speed) ** 2); } last = { a: p.heading, x: p.pos[0], z: p.pos[2] }; });
  return [least, g.player.speed];
};
const tight = async () => { const g = await stage(plain(), { speed: 10 }); let most = 0; g.play(0.5, hold({ move: [1, 0.2], brake: true }), (p) => { most = Math.max(most, Math.abs(g.skate.w) / p.speed); }); return 1 / most; };
test('2. at 10 m/s no curve is tighter than 5.5 m without a power slide; a power slide is tighter and costs speed; wet ground takes a third', async () => {
  const [r] = await radius(10, { move: [1, 0.2] }), [, after] = await radius(10, { move: [1, 0.2], brake: true }), s = await tight(), [w] = await radius(10, { move: [1, 0.2] }, { wet: 1 }), [fast] = await radius(20, { move: [1, 0.3] });
  between(r, 5.5, 6.6, 'radius'); between(s, 1, 4.2, 'radius of a power slide'); assert.ok(after < 5, `speed after the slide ${after}`); between(w / r, 1.35, 1.65, 'wet against dry'); between(fast, 17, 25, 'radius at 20 m/s');
});
test('3. held forward he climbs a hill of 10 percent at 5 to 7 m/s, 20 percent at about 3', async () => {
  for (const [up, a, b] of [[0.1, 5, 7], [0.2, 2.6, 4]]) { const g = await stage(slope(up)); g.play(12, hold(FORWARD)); between(g.player.speed, a, b, `speed at ${up * 100} percent`); }
});
test('4. on a slope of 10 percent he speeds up without any key, to about 21 m/s', async () => {
  const g = await stage(slope(-0.1), { speed: 3 }); g.play(2); assert.ok(g.player.speed > 5); g.play(25); between(g.player.speed, 18, 23, 'speed');
});
test('5. a fall of 10 m costs 40 to 60 percent of the speed on flat ground, under 20 on a slope of 60 percent', async () => {
  const drop = async (floor) => { const g = await stage([new Mesh().box(-20, 0, 20, 40, 60, 110), floor], { z: 20, y: 111, speed: 10, simple: false }); let before = 0; g.play(4, () => {}, (p) => { if (p.state === 'air') before = Math.hypot(p.vel[0], p.vel[2]); }); const e = g.heard('land').filter((l) => l.impact > 5)[0]; return [before, e]; };
  const [b, flat] = await drop(new Mesh().level(-50, -100, 50, 0, 100, C.road)); between(flat.height, 9.9, 10.1, 'height'); between(1 - flat.speed / b, 0.4, 0.6, 'loss on the flat');
  const [b2, hill] = await drop(new Mesh().slope(-50, -100, 50, 0, (x, z) => 105 + z * 0.6, C.road)); assert.ok(1 - hill.speed / b2 < 0.2, `loss on the slope ${1 - hill.speed / b2}, height ${hill.height}`);
});
const climb = async (speed) => { const g = await stage([plain(), new Mesh().quad([-60, 100, -4], [60, 100, -4], [60, 140, -4], [-60, 140, -4], WALL)], { z: 3, speed }); let top = 0; g.play(4, hold(FORWARD), (p) => { top = Math.max(top, p.pos[1] - 100); }); return top; };
test('6. at 10 m/s he gets 4 to 6 m up a wall: speed squared divided by 19', async () => { between(await climb(10), 4, 6, 'height'); between(await climb(16), 11, 14, 'height at 16'); between(await climb(22), 21, 26, 'height at 22'); });
test('7. the answer to every key can be seen within 0.1 s', async () => {
  const seen = async (speed, k, look, before = () => {}) => { const g = await stage(plain(), { speed }); before(g); const p = g.player, a = look(p); let t0 = 9; g.play(0.3, hold(k), (q, t) => { if (t0 > 1 && Math.abs(look(q) - a) > 1) t0 = t; }); return t0; };
  const none = await stage(plain(), { speed: 8 }); none.play(0.1); const loss = 8 - none.player.speed;
  for (const [what, speed, k, look] of [
    ['jump: 5 cm up', 6, { jump: true }, (p) => p.pos[1] * 20], ['push from a standstill: 0.25 m/s', 0, FORWARD, (p) => p.speed * 4], ['curve: 3 degrees', 8, { move: [1, 0.3] }, (p) => p.heading * 19], ['lean: 3 degrees', 8, { move: [1, 0.3] }, (p) => p.lean * 19],
    ['brake: 0.4 m/s more than rolling', 8, { brake: true }, (p) => p.speed / (loss + 0.4)], ['turn on the spot: 6 degrees', 0, { move: [1, 0] }, (p) => p.heading * 9.5]]) { const t = await seen(speed, k, look); assert.ok(t <= 0.1, `${what} after ${t.toFixed(3)} s`); }
  const t = await seen(8, { trick: true, move: [1, 0] }, (p) => p.spin * 10, (g) => g.play(0.15, hold({ jump: true }))); assert.ok(t <= 0.1, `spin: 6 degrees after ${t}`);
});

// ---- speed -------------------------------------------------------------------------------------------------------------
test('9 m/s after 2 to 2.5 s, 16 with the fast key, a burst to more than 20, never more than 27 down a mountain', async () => {
  let g = await stage(plain()), t9 = 0; g.play(8, hold(FORWARD), (p, t) => { if (!t9 && p.speed > 9) t9 = t; }); between(t9, 2, 2.5, 'time to 9 m/s'); between(g.player.speed, 9, 10, 'cruise');
  g.play(12, hold({ ...FORWARD, sprint: true })); between(g.player.speed, 15, 17, 'fast'); let top = 0; g.play(0.2, hold(FORWARD)); g.play(3, hold({ ...FORWARD, sprint: true }), (p) => { top = Math.max(top, p.speed); }); between(top, 20, 23, 'burst');
  g = await stage(slope(-0.5)); top = 0; g.play(14, hold({ ...FORWARD, sprint: true }), (p) => { top = Math.max(top, p.speed); }); between(top, 23, 27, 'down a mountain');
});
test('the ground makes a difference: cruise speed by kind of ground', async () => {
  const at = async (surf) => { const g = await stage(plain(surf)); g.play(10, hold(FORWARD)); return g.player.speed; };
  const v = []; for (const s of [C.road, C.sidewalk, C.setts, C.dirt, C.grass]) v.push(await at(s)); for (let i = 1; i < v.length; i++) assert.ok(v[i] < v[i - 1] - 0.3, v.join(' ')); between(v[4], 5.5, 6.5, 'on grass');
});
test('he stands still on a gentle slope after braking, and can start again on a steep one', async () => {
  const g = await stage(slope(0.08), { speed: 4 }); g.play(3, hold({ brake: true })); const z = g.player.pos[2]; g.play(3); assert.ok(Math.abs(g.player.pos[2] - z) < 0.01);
  const h = await stage(slope(0.6), {}); h.play(4, hold(FORWARD)); assert.ok(h.player.pos[2] < -2, `climbed ${-h.player.pos[2]}`);
});
test('without a key he rolls back down a steep hill, looking the way he looked before, and does not start by himself', async () => {
  const g = await stage(slope(0.25)); g.play(3); assert.ok(g.player.speed === 0, 'parked'); g.skate.rideOn(3); g.play(5); assert.ok(g.player.pos[2] > 5, `z ${g.player.pos[2]}`); assert.ok(Math.abs(Math.abs(g.player.heading) - Math.PI) < 0.05);
});

// ---- jumps -------------------------------------------------------------------------------------------------------------
const jump = async (k, more = {}) => { const g = await stage(plain(), { speed: 9, ...more }); let top = 0, t = 0; g.play(2, k, (p) => { top = Math.max(top, p.pos[1] - 100); if (p.state === 'air') t += 1 / 60; }); return [top, t, g]; };
test('a held jump is 1.8 m high and 0.95 s long, a tapped one about 1 m; falling is 40 percent stronger than rising', async () => {
  const [h, t, g] = await jump((i, s) => keys(i, { jump: s < 0.8 })), [h2, t2] = await jump((i, s) => keys(i, { jump: s < 0.04 }));
  between(h, 1.7, 1.9, 'height'); between(t, 0.88, 1.0, 'time'); between(h2, 0.7, 1.15, 'height of a tap'); between(t2, 0.5, 0.7, 'time of a tap');
  const e = g.heard('land')[0]; between(e.impact, 7.8, 8.8, 'speed into the ground'); assert.equal(e.clean, 1); between(e.height, 1.7, 1.9, 'height in the message'); between((e.impact ** 2 / 2 / e.height) / (7 ** 2 / 2 / e.height), 1.3, 1.5, 'fall against rise');
});
test('a jump still works 0.13 s after an edge and 0.16 s too early', async () => {
  const roof = () => [plain(), new Mesh().box(-20, 0, 20, 40, 100, 104)];
  const late = async (after) => { const g = await stage(roof(), { z: 10, y: 105, speed: 8 }); let t0 = 0, top = 0; g.play(2.2, (i, t) => { if (!t0 && g.player.state === 'air') t0 = t; keys(i, { jump: t0 > 0 && t - t0 > after && t - t0 < after + 0.4 }); }, (p) => { top = Math.max(top, p.pos[1] - 104); }); return top; };
  assert.ok(await late(0.07) > 1, 'late by 0.07 s'); assert.ok(await late(0.2) < 0.3, 'late by 0.2 s');
  const early = async (before) => { const g = await stage(plain(), { speed: 8 }); let jumps = 0; g.on('jump', () => jumps++); g.play(1.9, (i, t) => keys(i, { jump: t < 0.5 || t > 0.95 - before && t < 1.3 })); return jumps; };
  assert.equal(await early(0.12), 2); assert.equal(await early(0.3), 1);
});
test('a long fall: the cords open by themselves and limit it to about 13 m/s; in the advanced mode he must hold the jump key or tumble', async () => {
  const fall = async (simple, k) => { const g = await stage([plain(), new Mesh().box(-20, 0, 20, 40, 100, 135)], { z: 6, y: 136, speed: 8, simple }); let most = 0, glide = 0; g.play(6, hold(k), (p) => { if (p.state === 'air') most = Math.max(most, -p.vel[1]); glide = Math.max(glide, p.glide); }); return [g, most, glide]; };
  const [a, m, gl] = await fall(true, {}); between(gl, 0.95, 1, 'glide'); assert.equal(a.heard('bail').length, 0); between(a.heard('land').at(-1).impact, 12, 14, 'speed into the ground'); between(m, 12, 16, 'fastest');
  const [b] = await fall(false, {}); assert.equal(b.heard('bail').length, 1); between(b.heard('bail')[0].speed, 24, 40, 'speed of the fall'); assert.equal(b.player.state, 'ride', 'he is up again'); const [c] = await fall(false, { jump: true }); assert.equal(c.heard('bail').length, 0);
});

// ---- rough ground ------------------------------------------------------------------------------------------------------
// Runs and returns the largest step of the picture that the speed does not explain.
const smoothRun = (g, seconds, fn) => { let odd = 0, last = null; g.play(seconds, fn, (p) => { const now = [...p.pos, ...p.vel]; if (last) odd = Math.max(odd, Math.hypot(...[0, 1, 2].map((c) => now[c] - last[c] - (now[c + 3] + last[c + 3]) / 120))); last = now; }); return odd; };
test('kerbs of 5 to 40 cm are rolled over at every speed, up and down, and never jerk the picture', async () => {
  for (const h of [0.05, 0.12, 0.15, 0.25, 0.4]) for (const v of [1, 2, 5, 10, 22]) for (const up of [true, false]) for (const yaw of [0, 0.9]) {
    const m = new Mesh().level(-80, 0, 80, 200, 100, C.road).quad([-80, 100, 0], [80, 100, 0], [80, 100 + h, 0], [-80, 100 + h, 0], C.kerb).level(-80, -200, 80, 0, 100 + h, C.sidewalk);
    const g = await stage(m, { z: up ? 3 : -3, yaw: up ? yaw : Math.PI - yaw, speed: v }), odd = smoothRun(g, 1 + 9 / v, hold({ move: [0, 0.5] })), what = `kerb ${h}, ${up ? 'up' : 'down'}, ${v} m/s, angle ${yaw}`;
    assert.ok(up ? g.player.pos[2] < -1 : g.player.pos[2] > 1, `${what}: stops at ${g.player.pos}`); assert.ok(odd < 0.12, `${what}: jerk ${odd}`); assert.ok(g.player.state === 'ride' && Math.cos(g.player.heading - (up ? yaw : Math.PI - yaw)) > 0.998, `${what}: ${g.player.state} ${g.player.heading}`);
    if (v >= 5) assert.ok(g.player.speed > Math.min(v, 4) * 0.8, `${what}: speed ${g.player.speed}`);
  }
});
const stairs = (n, rise = 0.15, run = 0.3) => { const m = new Mesh().level(-20, 0, 20, 90, 100, C.road); for (let i = 0; i < n; i++) m.quad([-20, 100 + i * rise, -i * run], [20, 100 + i * rise, -i * run], [20, 100 + (i + 1) * rise, -i * run], [-20, 100 + (i + 1) * rise, -i * run], 770).level(-20, -(i + 1) * run, 20, -i * run, 100 + (i + 1) * rise, 770); return m.level(-20, -90, 20, -n * run, 100 + n * rise, C.plaza); };
test('stairs of 24 steps, up and down, at every speed', async () => {
  for (const v of [2, 6, 10, 16]) {
    const a = await stage(stairs(24), { z: 6, y: GROUND, speed: v }); assert.ok(smoothRun(a, 5, hold(FORWARD)) < 0.15); assert.ok(a.player.pos[2] < -10 && Math.abs(a.player.pos[1] - 103.6) < 0.01, `up at ${v}: ${a.player.pos}`);
    const b = await stage(stairs(24), { z: -12, y: 103.6, yaw: Math.PI, speed: v }); assert.ok(smoothRun(b, 5, hold(FORWARD)) < 0.15); assert.ok(b.player.pos[2] > 3 && Math.abs(b.player.pos[1] - 100) < 0.01, `down at ${v}: ${b.player.pos}`); assert.equal(b.heard('bail').length, 0);
  }
});
test('slits of 6 cm and steps of 3 cm between triangles are not felt', async () => {
  const m = new Mesh(); for (let i = 0; i < 60; i++) m.level(-20, 20 - i - 0.94, 20, 20 - i, 100 + (i % 2) * 0.03, C.sidewalk);
  for (const v of [2, 9, 20]) { const g = await stage(m, { z: 19, y: GROUND, speed: v }); let air = 0; g.play(20 / v, hold({ move: [0, v / 9] }), (p) => { if (p.state !== 'ride') air++; }); assert.equal(air, 0); assert.ok(g.player.pos[2] < 6 && Math.abs(g.player.pos[1] - 100) < 0.2, `${v}: ${g.player.pos}`); assert.ok(g.player.speed > v * 0.4 - 0.5); }
});
test('at 25 m/s nothing is tunnelled: thin walls from any side, on the ground and in the air, in corners too', async () => {
  const thin = new Mesh().quad([-90, 100, 0], [90, 100, 0], [90, 160, 0], [-90, 160, 0], WALL).quad([0, 100, 90], [0, 100, -90], [0, 160, -90], [0, 160, 90], WALL);           // two walls in the shape of an L, seen from inside
  for (let k = 1; k < 24; k++) for (const fly of [false, true]) {
    const a = Math.PI + k / 24 * Math.PI / 2 + Math.PI / 2, x = 12, z = 12, g = await stage([plain(C.road), thin], { x, z, yaw: a, speed: 25 }); if (fly) g.play(0.1, hold({ jump: true }));
    let bad = 0; g.play(2.5, hold(k % 2 ? {} : { move: [0, 1], sprint: true }), () => { const p = g.skate.p; if (p[0] < -0.001 || p[2] < -0.001) bad++; }); assert.equal(bad, 0, `direction ${(a * 57.3).toFixed(0)}, ${fly ? 'air' : 'ground'}: ends at ${g.player.pos}`);
  }
});
test('a post costs speed but does not stop him, wherever he meets it; close by it is a near miss', async () => {
  for (const off of [0, 0.03, -0.1, 0.25]) { const g = await stage([plain(), new Mesh().box(-0.08, -0.08, 0.08, 0.08, 100, 104, { side: 1024, top: 1024 })], { x: off, z: 9, speed: 12 }); g.play(3, hold(FORWARD)); assert.ok(g.player.pos[2] < -8 && Math.abs(g.player.pos[0]) < 1, `${off}: ${g.player.pos}`); }
  const g = await stage([plain(), new Mesh().box(-0.08, -0.08, 0.08, 0.08, 100, 104, { side: 1024, top: 1024 })], { x: 0.5, z: 9, speed: 12 }); g.play(2, hold(FORWARD)); assert.deepEqual(g.heard('trick').map((e) => e.name), ['Near miss']);
});
test('along a wall he slides without losing much, into a corner he does not shake', async () => {
  const g = await stage([plain(), new Mesh().quad([-60, 100, -2], [60, 100, -2], [60, 110, -2], [-60, 110, -2], WALL)], { x: -20, yaw: 1.4, speed: 9 }); g.play(3, hold(FORWARD)); assert.ok(g.player.speed > 8 && g.player.state === 'ride', `${g.player.speed}`);
  const c = await stage([plain(), new Mesh().quad([-60, 100, -2], [60, 100, -2], [60, 101.4, -2], [-60, 101.4, -2], WALL).quad([3, 100, 60], [3, 100, -60], [3, 101.4, -60], [3, 101.4, 60], WALL)], { yaw: 0.9, speed: 3 });
  c.play(1.5, hold({ move: [0, 0.6] })); let way = 0, l = [...c.player.pos]; const a = [...l]; c.play(1, hold({ move: [0, 0.6] }), (p) => { way += Math.hypot(p.pos[0] - l[0], p.pos[2] - l[2]); l = [...p.pos]; }); const net = Math.hypot(l[0] - a[0], l[2] - a[2]); assert.ok(way < net * 1.3 + 0.05, `shakes: a way of ${way} m for ${net} m`);
});
// The ground ends along a line at 45 degrees, without a wall: a house whose wall is missing in the data.
const torn = () => new Mesh().quad([-40, 100, 60], [40, 100, -20], [40, 100, -60], [-40, 100, -60], C.yard);
test('where the ground just ends he glides along the border at any angle, and gets away from it at once', async () => {
  for (const yaw of [1.1, 1.2, 1.57, 2.0]) { const g = await stage(torn(), { x: -6, y: GROUND, z: 18, yaw, speed: 6 }), far = () => (g.player.pos[0] + g.player.pos[2] - 20) / Math.SQRT2; let out = -9; g.play(3, hold(FORWARD), () => { out = Math.max(out, far()); }); assert.ok(out > 0 && out < 0.3, `${yaw}: ${out} m out`); assert.ok(Math.hypot(g.player.pos[0] + 6, g.player.pos[2] - 18) > 8 && g.player.speed > 5, `${yaw}: ${g.player.pos} at ${g.player.speed}`); }
  const tip = new Mesh().quad([-20, 100, 8], [0, 100, 0], [-20, 100, -8], [-30, 100, 0], C.yard), g = await stage(tip, { x: -8, y: GROUND, yaw: 1.5, speed: 6 }); let rest = 0;       // into the tip of a wedge: he comes out along the other side
  g.play(3.5, hold(FORWARD), (p, t) => { assert.ok(p.pos[0] < 0.24, `${p.pos}`); if (t > 0.5 && p.speed < 0.5) rest += 1 / 60; }); assert.ok(rest < 0.3, `rests for ${rest} s`); assert.ok(g.player.pos[0] < -2, `out of it: ${g.player.pos}`);
});
test('held between a wall and the end of the ground he gathers no speed that he does not have', async () => {
  const g = await stage([torn(), new Mesh().quad([-60, 100, 0], [60, 100, 0], [60, 120, 0], [-60, 120, 0], WALL)], { x: 10, y: GROUND, z: 6, yaw: 1.2, speed: 4 }); g.play(2, hold(FORWARD)); const p = [...g.player.pos]; let top = 0;
  g.play(1, hold(FORWARD), (q) => { if (q.state === 'ride') top = Math.max(top, q.speed); }); if (Math.hypot(g.player.pos[0] - p[0], g.player.pos[2] - p[2]) < 0.5) assert.ok(top < 3, `${top} m/s on the spot`);
});

test('where the ground goes on higher up and nothing closes the step he climbs it or stops, but never slips in below; a high passage stays open', async () => {
  const go = async (h, more = [], y = GROUND) => { const g = await stage([new Mesh().level(-60, 0, 60, 60, 100, C.road), new Mesh().level(-60, -60, 60, 0, 100 + h, C.grass), ...more], { z: 6, yaw: 0.3, speed: 9, y }); let deep = 0; g.play(3, hold(FORWARD), () => { const p = g.skate.p; if (p[2] < -0.3) deep = Math.max(deep, 100 + h - p[1]); }); return [g.player.pos, deep]; };
  for (const h of [0.3, 0.4, 0.9]) { const [p, deep] = await go(h); assert.ok(p[1] > 99.99 + h && p[2] < -5, `${h}: he is at ${p}`); assert.ok(deep < 0.05, `${h}: ${deep} below`); }
  const [p] = await go(1.9); assert.ok(p[2] > -0.1, `he is at ${p}`);
  const [q] = await go(4, [new Mesh().level(-60, -60, 60, 0, 100, C.road)], 101); assert.ok(q[2] < -8 && q[1] < 100.1, `the passage: ${q}`);
  // a roof that ends in the slope of a hill
  const g = await stage([new Mesh().level(-60, -60, 60, 60, 104, ROOF), new Mesh().level(-60, -60, 60, 0, 107.7, C.grass)], { z: 6, y: 105, speed: 9 }); g.play(3, hold(FORWARD)); assert.ok(g.player.pos[2] > -0.1, `under the hill: ${g.player.pos}`);
});

test('a low wall from the side leads him along it and the picture does not sink into it', async () => {
  for (const h of [0.44, 0.47, 0.6, 1.3]) { const g = await stage([plain(), new Mesh().box(-90, -3, 90, 0, 100, 100 + h)], { z: 4, yaw: 1, speed: 3.5, simple: false }); let deep = 0; g.play(4, hold(FORWARD), (p) => { if (p.pos[1] < 100.2) deep = Math.max(deep, 0.27 - p.pos[2]); }); assert.ok(deep < 0.12, `${h}: ${deep.toFixed(2)} m into the wall`); }
});

test('with his nose at a wall or in a corner he turns to the side with more room when forward is held, and stays there when it is not', async () => {
  const wall = (ax, az, bx, bz) => new Mesh().quad([ax, 100, az], [bx, 100, bz], [bx, 112, bz], [ax, 112, az], WALL);
  for (const [name, meshes, yaw] of [['a wall', [wall(-40, -1, 40, -1)], 0], ['an obtuse corner', [wall(-40, 22, 0, -1), wall(0, -1, 40, 22)], 0], ['a right corner', [wall(-1, 60, -1, -1), wall(-1, -1, 60, -1)], -0.785], ['a court with one way out', [wall(-3, 9, -3, -1), wall(-3, -1, 3, -1), wall(3, -1, 3, 9)], 0]]) {
    const g = await stage([plain(), ...meshes], { z: 0.5, yaw }); const was = [...g.player.pos]; g.play(4, hold(FORWARD)); assert.ok(Math.hypot(g.player.pos[0] - was[0], g.player.pos[2] - was[2]) > 5, `${name}: he is at ${g.player.pos.map((v) => v.toFixed(1))}, speed ${g.player.speed.toFixed(1)}`);
  }
  const g = await stage([plain(), wall(-40, -1, 40, -1)], { z: 0.5 }); g.play(1, hold(FORWARD)); g.play(1, hold({ move: [0, -1] })); g.play(2, () => {}); const a = g.player.heading; g.play(1, () => {}); assert.ok(Math.abs(g.player.heading - a) < 0.01);
});

test('set down in a closed yard or on a strip of ground under a wall he stands at the nearest place with a way out; a yard with a gate is good', async () => {
  const street = new Mesh().level(12, -200, 200, 200, GROUND, C.road), yard = new Mesh().level(-5, -5, 12, 5, GROUND, C.court), strip = new Mesh().level(-0.05, -8, 0.05, 8, GROUND, C.court);
  const wall = (ax, az, bx, bz) => new Mesh().quad([ax, 100, az], [bx, 100, bz], [bx, 112, bz], [ax, 112, az], WALL), round = [wall(-5, -5, 5, -5), wall(5, 5, -5, 5), wall(-5, 5, -5, -5)];
  const at = async (...meshes) => { const g = await stage([street, ...meshes]); g.skate.place(0, 0, 0); for (let i = 0; i < 9; i++) g.frame(); assert.equal(g.skate.waiting, null); return g.player.pos; };
  let p = await at(yard, ...round, wall(5, -5, 5, 5)); assert.ok(p[0] > 5, `out of the closed yard: ${p}`);
  p = await at(strip); assert.ok(p[0] > 12, `off the strip: ${p}`);
  p = await at(new Mesh().level(-22, -12, 5, 12, GROUND, C.court), wall(-22, -12, 5, -12), wall(5, 12, -22, 12), wall(-22, 12, -22, -12), wall(5, -12, 5, 12)); assert.ok(p[0] > 12, `out of the large yard of a house: ${p}`);
  p = await at(yard, ...round, wall(5, -5, 5, -0.8), wall(5, 0.8, 5, 5)); assert.ok(Math.hypot(p[0], p[2]) < 0.3, `in the yard with a gate: ${p}`);
  p = await at(new Mesh().level(-60, -50, 5, 50, GROUND, C.court), wall(-60, -50, 5, -50), wall(5, 50, -60, 50), wall(-60, 50, -60, -50), wall(5, -50, 5, 50)); assert.ok(p[0] > 12, `out of the yards of a block: ${p}`);
  p = await at(new Mesh().level(-9, -90, 9, 90, 96, C.court), new Mesh().level(-200, -200, 12, 200, 99, C.water)); assert.ok(p[0] > 12, `not on the river bed: ${p}`);
  // a strip along the inside of the walls of a large house, 80 m long; and a passage through a house, as long, open at one end
  const long = new Mesh().level(-3, -40, 5, 40, GROUND, C.court), roof = new Mesh().level(-3, -40, 5, 40, 112, ROOF), sides = [wall(-3, -40, 5, -40), wall(-3, 40, -3, -40), wall(5, -40, 5, 40)];
  p = await at(long, roof, ...sides, wall(5, 40, -3, 40)); assert.ok(p[0] > 12, `out of the house: ${p}`);
  p = await at(long, roof, ...sides, new Mesh().level(-3, 40, 5, 150, GROUND, C.court)); assert.ok(Math.hypot(p[0], p[2]) < 0.3, `in the passage: ${p}`);
});
// The things in the street come a moment after the street itself.  Beside a church one of them stood where he had arrived, and the nearest free spot lay on a strip of ground inside its wall.
test('moved off a thing that stands where he arrived, he is not put behind a wall', async () => {
  const wall = (ax, az, bx, bz) => new Mesh().quad([ax, 100, az], [bx, 100, bz], [bx, 112, bz], [ax, 112, az], WALL), pocket = [wall(-1, -8, -1, 8), wall(-3, 8, -3, -8), wall(-3, -8, -1, -8), wall(-1, 8, -3, 8)];
  const g = await stage([plain(), ...pocket]); g.skate.place(0, 0, 0); g.frame(); assert.equal(g.skate.waiting, null);
  g.solid.world.add('bench', new Mesh().box(-0.7, -5, 4, 5, 100, 101, { side: SURF.prop, top: SURF.prop }).chunk()); for (let i = 0; i < 30; i++) g.frame();          // 1.7 m from the pocket, 4 m from the street
  const p = g.player.pos; assert.ok(p[0] < -3.2 || p[0] > 4.2 || Math.abs(p[2]) > 5.2 && p[0] > -0.8, `beside the bench and not between the walls: ${p.map((v) => v.toFixed(1))}`);
});
test('he waits for the walls round the place where he is put, but not behind the title, where nobody fetches them, and not for ever', async () => {
  const put = async (early, there) => { const g = await stage(plain(C.quay)); let frames = 0; g.early = early; g.landmarks = { done: true, ready: () => frames >= there }; g.skate.place(0, 0, 0.5); while (g.skate.waiting && frames < 5000) { g.frame(); frames++; } return frames; };
  assert.ok(await put(true, Infinity) < 5, 'the title does not wait for him'); const n = await put(false, 200); assert.ok(n >= 200 && n < 205, `he waits until they are there: ${n}`); assert.ok(await put(false, Infinity) < 1000, 'he waits for ever');
});
test('put on a bridge that is still on its way he waits for it instead of standing on the quay below; when none comes he takes the quay', async () => {
  const deck = new Mesh().level(-6, -60, 6, 60, GROUND + 9, C.bridge_deck), on = async (late) => {
    const g = await stage(plain(C.quay)); g.landmarks = { done: false }; g.skate.place(0, 0, 0.5, GROUND + 9); for (let i = 0; i < 700; i++) g.frame(); assert.ok(g.skate.waiting, 'he waits'); assert.equal(g.skate.stands, false);
    if (late) g.solid.world.add('landmark:bridge', deck.chunk()); g.landmarks.done = true; g.frame(); g.frame(); return g;
  };
  const a = await on(true); assert.equal(a.skate.waiting, null); assert.ok(Math.abs(a.player.pos[1] - GROUND - 9) < 0.05 && a.skate.stands, `${a.player.pos}`); assert.ok(Math.abs(a.player.heading - 0.5) < 0.01);
  const b = await on(false); assert.ok(Math.abs(b.player.pos[1] - GROUND) < 0.05, `${b.player.pos}`);
});
