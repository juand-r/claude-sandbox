// node --test tests/skate_moves.test.mjs   Edges, walls, roofs, water, the agreement with the other parts, and every trick of the list by real input.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Mesh, stage, keys, CLASSES as C, WALL, ROOF } from './skate_world.mjs';
import { ALL } from '../web/src/game/tricks.js';

const plain = (surf = C.road) => new Mesh().level(-300, -300, 300, 300, 100, surf);
const hold = (k) => (i) => keys(i, k), names = (g) => g.heard('trick').map((e) => e.name);
const between = (v, a, b, what) => assert.ok(v >= a && v <= b, `${what}: ${v.toFixed(2)} is not in ${a}..${b}`);
const line = (x, y, z0, z1, kind) => [{ a: [x, y, z0], b: [x, y, z1], kind }];
const press = (at, long = 0.12) => (t) => t > at && t < at + long;
// Rolls along and presses a key at a time; collects the states he went through.
async function pass(meshes, edges, k, seconds, { look = () => {}, ...more } = {}) {
  const g = await stage(meshes, { speed: 9, z: 10, ...more }), states = []; if (edges) g.edges.add('test', edges);
  g.play(seconds, (i, t) => keys(i, k(t, g)), (p, t) => { if (states.at(-1) !== p.state) states.push(p.state); look(p, t, g); });
  return Object.assign(g, { states });
}

// ---- edges ---------------------------------------------------------------------------------------------------------------
test('an edge within reach is taken with one key, from the ground and from the air, from both sides', async () => {
  for (const [kind, y] of [['kerb', 0.13], ['bench', 0.45], ['rail', 0.8], ['ledge', 1.0]]) for (const side of [-1.3, -0.5, 0, 0.6, 1.2]) for (const way of ['ground', 'air']) {
    const g = await pass(plain(), line(side, 100 + y, 6, -14, kind), (t) => ({ move: [0, 1], jump: way === 'air' && press(0.3, 0.2)(t), trick: press(way === 'air' ? 0.65 : 0.45)(t) }), 3.8);
    assert.ok(g.states.includes('grind'), `${kind} ${side} m beside him, from the ${way}: ${g.states}`); const s = g.heard('grindStart'), e = g.heard('grindEnd');
    assert.equal(s.length, 1); assert.equal(e.length, 1); assert.equal(s[0].kind, kind); assert.ok(e[0].along > 5, `slid ${e[0].along}`);
  }
});
test('an edge never takes him without the key, nor from far away, nor across its direction', async () => {
  const rail = line(0.4, 100.6, 6, -14, 'rail');
  let g = await pass(plain(), rail, () => ({ move: [0, 1] }), 2.5); assert.deepEqual(g.states, ['ride']);
  g = await pass(plain(), line(2.6, 100.6, 6, -14, 'rail'), (t) => ({ move: [0, 1], trick: press(0.4)(t) }), 2.5); assert.ok(!g.states.includes('grind'), `2.6 m beside him: ${g.states}`);
  g = await pass(plain(), [{ a: [-9, 100.5, 2], b: [9, 100.5, 0], kind: 'rail' }], (t) => ({ move: [0, 1], trick: press(0.5)(t) }), 2.5); assert.ok(!g.states.includes('grind'), `across: ${g.states}`);
});
test('an edge behind a wall is not taken; a wall in the way of the flight gives no speed', async () => {
  const thin = new Mesh().quad([0.6, 100, 40], [0.6, 100, -40], [0.6, 104, -40], [0.6, 104, 40], WALL), rail = line(1.2, 100.6, 6, -14, 'rail');
  let g = await pass([plain(), thin], rail, (t) => ({ move: [0, 1], trick: press(0.4)(t) }), 2.5); assert.ok(!g.states.includes('grind'), `through a wall: ${g.states}`);
  // from a roof down to a rail; the corner of a house stands beside the straight line to it, but in the bow that he flies
  let top = 0; g = await stage([plain(), new Mesh().box(-10, 6, 10, 30, 100, 103), new Mesh().box(-10, -3.5, 0.35, 1.5, 100, 109)], { x: 0.9, y: 104, z: 12, speed: 9 }); g.edges.add('t', line(1.2, 100.8, 3, -14, 'rail'));
  g.play(3, (i, t) => keys(i, { move: [-0.25, 1], trick: press(0.75)(t) }), (p) => { top = Math.max(top, Math.hypot(p.vel[0], p.vel[2])); }); assert.ok(top < 13, `${top} m/s`);
});
test('the way onto an edge has no jump in it, and leaving at its end keeps the speed', async () => {
  let odd = 0, last = null, before = 0; const g = await pass(plain(), line(0.9, 100.7, 6, -9, 'rail'), (t) => ({ move: [0, 1], trick: press(0.4)(t) }), 3, { look: (p, t, g) => {
    if (last) odd = Math.max(odd, Math.hypot(...[0, 1, 2].map((c) => p.pos[c] - last.p[c] - (p.vel[c] + last.v[c]) / 120))); last = { p: [...p.pos], v: [...p.vel] }; if (g.skate.state === 'grind') before = g.skate.s; } });
  assert.ok(odd < 0.06, `jump of ${odd} m`); between(before, 8, 9.6, 'speed on the rail'); const l = g.heard('land').at(-1); assert.ok(l.speed > before * 0.95, `${before} on the rail, ${l.speed} after it`);
});
const ring = (r, n, y) => Array.from({ length: n }, (_, i) => { const p = (k) => [-r + r * Math.cos(k / n * 2 * Math.PI), y, -r * Math.sin(k / n * 2 * Math.PI)]; return { a: p(i), b: p(i + 1), kind: 'kerb' }; });
test('he slides around a curved kerb of many short pieces, and the picture turns evenly', async () => {
  let turned = 0, last = null, most = 0; const g = await pass(plain(), ring(8, 64, 100.14), (t) => ({ move: [0, 1], trick: press(0.75)(t) }), 5, { z: 9, look: (p) => { if (p.state !== 'grind') { last = null; return; } if (last !== null) { const d = Math.atan2(Math.sin(p.heading - last), Math.cos(p.heading - last)); turned += d; most = Math.max(most, Math.abs(d)); } last = p.heading; } });
  assert.ok(Math.abs(turned) > 3, `turned by ${turned}, states ${g.states}`); assert.ok(most < 0.05, `turns by ${most} in one frame`);
});
test('jump and stick leave an edge; another press changes the grind; a post on the rail ends it', async () => {
  let g = await pass(plain(), line(0, 100.6, 6, -40, 'rail'), (t) => ({ move: [0, 1], trick: press(0.4)(t), jump: press(1.5, 0.2)(t) }), 3); assert.equal(g.heard('jump').length, 1); assert.ok(g.heard('grindEnd')[0].at - g.heard('jump')[0].at < 0.05);
  g = await pass(plain(), line(0, 100.6, 6, -40, 'rail'), (t) => ({ move: t > 1.6 ? [1, 0.2] : [0, 1], trick: press(0.4)(t) }), 3); between(g.heard('grindEnd')[0].along, 5, 13, 'way before he steers off'); assert.ok(g.player.pos[0] > 0.6);
  g = await pass(plain(), line(0, 100.6, 6, -40, 'rail'), (t) => ({ move: [0, 1], trick: press(0.4)(t) || press(1.3)(t) || press(2)(t) }), 2.6); assert.equal(new Set(names(g)).size, 2, 'two grinds were paid so far'); assert.equal(g.heard('grindStart').length, 1);
  g = await pass([plain(), new Mesh().box(-0.2, -9.2, 0.2, -8.8, 100, 103, { side: 1024, top: 1024 })], line(0, 100.6, 6, -40, 'rail'), (t) => ({ move: [0, 1], trick: press(0.4)(t) }), 4); assert.equal(g.heard('grindEnd').length, 1); assert.equal(g.heard('bail').length, 0);
});
test('a rail that goes down makes him faster, one that goes up slower', async () => {
  const at = async (up) => { const g = await stage([new Mesh().level(-20, 0, 20, 60, 100, C.road), new Mesh().slope(-20, -40, 20, 0, (x, z) => 100 - z * up, C.stairs)], { z: 9, y: 100, speed: 9 }); g.edges.add('t', [{ a: [0, 100.6, 0], b: [0, 100.6 + 30 * up, -30], kind: 'rail' }]); let v = 0; g.play(3.4, (i, t) => keys(i, { move: [0, 1], trick: press(0.75)(t) }), (p) => { if (p.state === 'grind') v = p.speed; }); return v; };
  assert.ok(await at(-0.3) > 13, 'down'); assert.ok(await at(0.1) < 8, 'up');
});

test('no slide on an edge that lies under the ground or under water, and off it where it dives', async () => {
  const go = async (cover) => { const g = await stage([plain(), ...cover], { z: 9, speed: 9 }); g.edges.add('t', [{ a: [0, 100.1, 4], b: [0, 100.1, -40], kind: 'kerb' }]); g.play(3, (i, t) => keys(i, { move: [0, 1], trick: press(0.3)(t) })); return g; };
  assert.equal((await go([])).heard('grindStart').length, 1, 'free');
  assert.equal((await go([new Mesh().level(-60, -60, 60, 5, 100.5, C.road)])).heard('grindStart').length, 0, 'under the ground');
  const g = await go([new Mesh().level(-60, -60, 60, -10, 100.5, C.water)]); assert.equal(g.heard('grindStart').length, 1); assert.equal(g.heard('splash').length, 1, 'into the water');
});

test('a rim that pavement covers by some centimetres is slid on at the height of the pavement', async () => {
  let deep = 0; const g = await pass([plain(), new Mesh().level(-60, -60, 60, 5, 100.08, C.road)], [{ a: [0, 100, 4], b: [0, 100, -12], kind: 'ledge' }], (t) => ({ move: [0, 1], trick: press(0.3)(t) }), 3, { z: 9, look: (p) => { if (p.state === 'grind') deep = Math.max(deep, 100.08 - p.pos[1]); } });
  assert.ok(g.heard('grindEnd')[0].along > 5); assert.ok(deep < 0.001, `${deep} m below the pavement`);
});

// ---- walls ---------------------------------------------------------------------------------------------------------------
const facade = (x = 2, h = 12) => new Mesh().quad([x, 100, 200], [x, 100, -200], [x, 100 + h, -200], [x, 100 + h, 200], WALL);           // to his right, he goes north
test('the key beside a wall is a ride along it: 8 to 25 m long, 1 to 4 m high, and down again on the wheels', async () => {
  for (const speed of [7, 9.5, 14]) { let top = 0; const g = await pass([plain(), facade()], null, (t) => ({ move: [0, 1], trick: press(0.3)(t) }), 5, { speed, look: (p) => { if (p.state === 'wall') top = Math.max(top, p.pos[1] - 100); } }); const e = g.heard('wallEnd'); assert.equal(e.length, 1, `${speed}: ${g.states}`); between(e[0].along, 7, 28, `way at ${speed}`); between(top, 1, 4.5, `height at ${speed}`); assert.equal(g.heard('bail').length, 0); assert.equal(g.player.state, 'ride'); assert.ok(names(g).includes('Wall ride')); assert.ok(g.player.speed > speed * 0.6); }
});
test('from wall to wall across a street, higher each time', async () => {
  const g = await stage([plain(), new Mesh().box(-30, -30, 30, -5, 100, 124), new Mesh().box(-30, 5, 30, 30, 100, 124)], { z: 4, speed: 9 }); let walls = 0, top = 0; g.on('wallStart', () => walls++);
  g.play(12, (i, t) => { const w = g.player.state === 'wall' && g.skate.t > 0.25; keys(i, { move: [0, t < 1 ? 1 : 0.7], jump: w }); }, (p) => { top = Math.max(top, p.pos[1]); }); assert.ok(walls >= 4, `${walls} walls`); assert.ok(top > 110, `height ${top - 100}`);
});
test('over the top of a wall onto the roof, with speed squared divided by 19 plus the reach of his paws', async () => {
  for (const [v, h, on] of [[10, 5.5, true], [10, 12, false], [16, 13, true]]) { const g = await stage([plain(), new Mesh().box(-20, -40, 20, -4, 100, 100 + h)], { z: 2, speed: v }); let up = false; g.play(3.5, hold({ move: [0, 1] }), (p) => { up ||= p.state === 'ride' && p.pos[1] > 100 + h - 0.1; }); assert.equal(up, on, `${v} m/s, ${h} m: ends at ${g.player.pos}`); }
});
test('a jump that is a little too short catches the ledge', async () => {
  const g = await stage([plain(), new Mesh().box(-20, 0, 20, 30, 100, 112), new Mesh().box(-20, -40, 20, -7, 100, 113.4)], { z: 9, y: 113, speed: 9.5 }); let j = false; g.play(3.6, (i) => { j ||= g.player.pos[2] < 0.6; keys(i, { move: [0, 1], jump: j }); }); assert.ok(names(g).includes('Ledge catch'), names(g).join()); assert.ok(g.player.pos[1] > 113.3, `${g.player.pos}`);
});
test('a wall that bends over him into a vault with a level ceiling lets him go; he keeps his numbers', async () => {
  for (const R of [1.5, 3, 6]) for (const speed of [9, 14, 20]) {
    const m = new Mesh().quad([-60, 100, -4], [60, 100, -4], [60, 101, -4], [-60, 101, -4], WALL), at = (a) => [101 + R * Math.sin(a), -4 + R * (1 - Math.cos(a))];
    for (let i = 0; i < 12; i++) { const [y0, z0] = at(i / 12 * Math.PI / 2), [y1, z1] = at((i + 1) / 12 * Math.PI / 2); m.quad([-60, y0, z0], [60, y0, z0], [60, y1, z1], [-60, y1, z1], WALL); }
    m.quad([-60, 101 + R, R - 4], [60, 101 + R, R - 4], [60, 101 + R, 30], [-60, 101 + R, 30], WALL);
    const g = await stage([plain(), m], { z: 8, speed }); let lean = 0;
    g.play(5, hold({ move: [0, 1] }), (p) => { assert.ok(p.pos.every(Number.isFinite), `radius ${R}, ${speed} m/s: lost his numbers`); if (p.state === 'wall') lean = Math.min(lean, g.skate.wl.n[1]); });
    assert.ok(lean > -0.6, `radius ${R}, ${speed} m/s: he rides on a ceiling, ${lean}`);
  }
});

test('around the outer corner of a house he rides on along the next wall', async () => {
  const g = await stage([plain(), new Mesh().box(2, -12, 30, 60, 100, 118)], { z: 6, speed: 12 }); g.play(3.4, (i, t) => keys(i, { move: [0, 1], trick: press(0.2)(t) })); assert.ok(names(g).includes('Corner'), names(g).join()); assert.equal(g.heard('bail').length, 0);
});

// ---- roofs ---------------------------------------------------------------------------------------------------------------
test('roofs are places to skate: over a ridge, along the slope, and from roof to roof', async () => {
  const gable = new Mesh().box(-20, -8, 20, 8, 100, 110).slope(-20, 0, 20, 8, (x, z) => 110 + (8 - z) * 0.45, ROOF).slope(-20, -8, 20, 0, (x, z) => 110 + (z + 8) * 0.45, ROOF);
  let g = await stage([plain(), gable], { z: 6, y: 112, speed: 11 }); let top = 0; g.play(1.6, hold({ move: [0, 1] }), (p) => { top = Math.max(top, p.pos[1]); }); assert.ok(top > 113.4, `over the ridge: ${top}`); assert.ok(g.player.pos[2] < -2);
  g = await stage([plain(), new Mesh().box(-20, 0, 20, 30, 100, 112), new Mesh().box(-20, -30, 20, -7, 100, 112)], { z: 14, y: 113, speed: 9.5 }); let j = false; g.play(3, (i) => { j ||= g.player.pos[2] < 1; keys(i, { move: [0, 1], jump: j }); }); assert.ok(names(g).includes('Roof gap'), names(g).join()); assert.ok(g.player.pos[1] > 111.9);
});

// ---- where he must not stay -------------------------------------------------------------------------------------------------
test('water: a splash, and within 2 s he stands on the bank again', async () => {
  const g = await stage([new Mesh().level(-50, 0, 50, 60, 100, C.road), new Mesh().level(-50, -60, 50, 0, 97, C.water), new Mesh().quad([-50, 97, 0], [50, 97, 0], [50, 100, 0], [-50, 100, 0], C.quay)], { z: 30, y: 100, speed: 9 }); let t0 = 0, t1 = 0;
  g.play(8, (i, t) => keys(i, { move: [0, t0 ? 0 : 1] }), (p, t) => { if (!t0 && g.heard('splash').length) t0 = t; if (t0 && !t1 && p.state === 'ride') t1 = t; }); assert.equal(g.heard('splash').length, 1); between(t1 - t0, 0.3, 2, 'seconds until he is back'); assert.ok(g.player.pos[2] > 1 && Math.abs(g.player.pos[1] - 100) < 0.01);
});
test('a pit without a way out: after 5 s he is brought back; the end of the world is a wall', async () => {
  const pit = new Mesh().level(-60, -60, 60, 60, 100, C.road), g = await stage(pit, { z: 20 }); g.play(2, hold({ move: [0, 1] })); g.skate.p[1] = 60; g.play(3); assert.ok(Math.abs(g.player.pos[1] - 100) < 0.01, `${g.player.pos}`);
  const e = await stage(pit, { z: -50, speed: 12 }); e.play(3, hold({ move: [0.3, 1] })); assert.ok(e.player.pos[2] > -60.3 && e.player.pos[1] === 100, `${e.player.pos}`);
  const box = new Mesh().level(-60, -60, 60, 60, 100, C.road), c = await stage([box, new Mesh().quad([-0.45, 100, -0.45], [0.45, 100, -0.45], [0.45, 130, -0.45], [-0.45, 130, -0.45], WALL).quad([0.45, 100, 0.45], [-0.45, 100, 0.45], [-0.45, 130, 0.45], [0.45, 130, 0.45], WALL).quad([0.45, 100, -0.45], [0.45, 100, 0.45], [0.45, 130, 0.45], [0.45, 130, -0.45], WALL).quad([-0.45, 100, 0.45], [-0.45, 100, -0.45], [-0.45, 130, -0.45], [-0.45, 130, 0.45], WALL)], { z: 30 });
  c.play(3, hold({ move: [0, 1] })); const p = c.skate.p; p[0] = p[2] = 0; p[1] = 100; let back = 0; c.play(8, hold({ move: [1, 0.5] }), (q, t) => { if (!back && c.skate.state === 'back') back = t; }); between(back, 4.9, 8, 'seconds until he is brought back'); assert.ok(Math.hypot(c.player.pos[0], c.player.pos[2]) > 2);
});

// ---- the agreement -------------------------------------------------------------------------------------------------------------
// One run through everything; every frame is checked against docs/ENGINE.md.
async function tour(simple = true) {
  const g = await stage([plain(), new Mesh().box(8, -60, 40, -20, 100, 120), new Mesh().box(-40, -110, 40, -100, 100, 103)], { z: 40, speed: 6, simple }); g.edges.add('t', line(0.4, 100.6, 20, 4, 'rail')); return g;
}
const tourKeys = (g) => (i, t) => { const z = g.player.pos[2]; keys(i, { move: [z < -8 && z > -22 ? 0.5 : 0, 1], trick: z < 26 && z > 24 || z < 0 && z > -2 || z < -28 && z > -30 || t > 14 && t < 14.7, jump: z < -2 && z > -4 || z < -60 && z > -63, brake: t > 16 }); };
test('g.player keeps to docs/ENGINE.md in every state and in both modes', async () => {
  for (const simple of [true, false]) {
    const g = await tour(simple), seen = new Set(), unit = (v) => Math.abs(Math.hypot(...v) - 1) < 1e-3, angle = (a) => Math.abs(a) <= Math.PI + 1e-9;
    g.play(20, tourKeys(g), (p) => {
      seen.add(p.state); const num = [...p.pos, ...p.vel, p.heading, p.facing, ...p.up, p.lean, p.crouch, p.glide, p.stride.phase, p.stride.strength, p.spin, p.flip, p.surf, p.airTime, p.height]; assert.ok(num.every(Number.isFinite), num.join());
      assert.ok(['ride', 'air', 'grind', 'wall', 'manual', 'bail'].includes(p.state), p.state); assert.ok(unit(p.up) && unit(p.ahead)); assert.ok(angle(p.heading) && angle(p.facing)); for (const v of [p.crouch, p.glide, p.stride.phase, p.stride.strength, p.slide, p.brake, p.breath]) between(v, 0, 1, 'a share');
      between(p.lean, -1, 1, 'lean'); assert.ok(p.airTime >= 0 && p.height >= 0); if (p.state !== 'air') assert.equal(p.airTime, 0); assert.equal(p.grind !== null, p.state === 'grind'); if (p.grind) { assert.ok(p.grind.kind in ALL && unit(p.grind.along) && p.grind.surf >= 0); }
      if (p.trick) { assert.ok(p.trick.name in ALL, p.trick.name); assert.ok(p.trick.t >= 0); assert.ok(['grab', 'grind', 'spin', 'flip', 'wall', 'manual', 'slide'].includes(p.trick.group)); }
      if (p.state === 'ride' && p.speed > 1) assert.ok(Math.cos(Math.atan2(p.vel[0], -p.vel[2]) - p.heading) > 0.99, 'heading is the direction of travel');
    });
    for (const s of simple ? ['ride', 'air', 'grind', 'wall', 'manual'] : ['ride', 'air', 'manual']) assert.ok(seen.has(s), `state ${s} was not reached: ${[...seen]}`);
  }
});
test('messages carry what docs/ENGINE.md promises, starts and ends come in pairs', async () => {
  const g = await tour(); g.play(20, tourKeys(g)); let grind = 0, wall = 0;
  for (const e of g.log) {
    if (e.msg === 'jump') between(e.power, 0, 1, 'power'); if (e.msg === 'land') { for (const k of ['speed', 'impact', 'height', 'clean', 'surf']) assert.ok(Number.isFinite(e[k]) && e[k] >= 0, `land.${k} = ${e[k]}`); between(e.clean, 0, 1, 'clean'); }
    if (e.msg === 'grindStart') { grind++; assert.equal(e.kind, 'rail'); } if (e.msg === 'grindEnd') { grind--; assert.ok(e.along > 0); } if (e.msg === 'wallStart') { wall++; assert.equal(e.surf, WALL); } if (e.msg === 'wallEnd') { wall--; assert.ok(e.along >= 0); }
    if (e.msg === 'trick') { assert.equal(e.group, ALL[e.name].group); assert.ok(Number.isInteger(e.base) && e.base > 0, `${e.name}: ${e.base}`); } between(grind, 0, 1, 'open slides'); between(wall, 0, 1, 'open wall rides');
  }
  assert.ok(g.heard('grindStart').length && g.heard('wallStart').length && g.heard('land').length && g.heard('jump').length);
});
test('the same input gives the same way, to the last digit; other frame rates give nearly the same', async () => {
  const run = async (fps) => { const g = await tour(); const way = []; g.play(20, tourKeys(g), (p, t) => way.push(...p.pos, p.facing), fps); return [way, g]; }, [a] = await run(60), [b] = await run(60); assert.deepEqual(a, b);
  const roll = async (fps) => { const g = await stage(plain(), { z: 100 }); g.play(4, hold({ move: [0.2, 1] }), () => {}, fps); return g.player.pos; }, [p, q, r] = [await roll(60), await roll(144), await roll(30)]; for (const s of [q, r]) assert.ok(Math.hypot(p[0] - s[0], p[2] - s[2]) < 0.35, `${p} against ${s}`);
});
test('between two steps the picture moves evenly at every frame rate', async () => {
  for (const fps of [50, 75, 144, 165]) { const g = await stage(plain(), { z: 100, speed: 9 }); g.play(1, hold({ move: [0, 1] }), () => {}, fps); let odd = 0, last = null; g.play(1, hold({ move: [0, 1] }), (p) => { if (last) odd = Math.max(odd, Math.abs(Math.abs(p.pos[2] - last[0]) * fps - (p.speed + last[1]) / 2)); last = [p.pos[2], p.speed]; }, fps); assert.ok(odd < 0.06, `${fps}: ${odd} m/s`); }
});
test('hold, pause, explore and the title: the keys do nothing, time stands still, there is no skater', async () => {
  const g = await stage(plain(), { speed: 8 }); g.skate.hold(true); g.play(3, hold({ move: [0, 1], jump: true })); assert.equal(g.player.speed, 0); assert.equal(g.heard('jump').length, 0); g.skate.hold(false); g.play(1, hold({ move: [0, 1] })); assert.ok(g.player.speed > 3);
  g.ui = { screen: 'pause' }; const at = [...g.player.pos]; g.play(1, hold({ move: [0, 1] })); assert.deepEqual([...g.player.pos], at); g.ui = null; g.mode = 'explore'; g.play(0.1); assert.equal(g.player, null); g.mode = 'title'; g.play(0.5, hold({ move: [0, 1] })); assert.ok(g.player);
});

// ---- every trick ----------------------------------------------------------------------------------------------------------------
const high = (h) => [plain(), new Mesh().box(-40, 0, 40, 40, 100, 100 + h)];
const DIR = [[0, 0], [0, 1], [0.7, 0.7], [1, 0], [0.7, -0.7], [0, -1], [-0.7, -0.7], [-1, 0], [-0.7, 0.7]];
test('every trick of the list can be performed by a player', async () => {
  const done = new Set(), took = (g) => { for (const n of names(g)) done.add(n); };
  // advanced mode: the key and a direction, from roofs of several heights
  for (const h of [9, 14, 26]) for (let d = 0; d < 9; d++) for (const key of ['grab', 'trick', 'spin', 'twice', 'twist']) {
    const g = await stage(high(h), { z: 6, y: 101 + h, speed: 8, simple: false }); let t0 = 0;
    g.play(4, (i, t) => { if (!t0 && g.player.state === 'air') t0 = t; const u = t0 ? t - t0 : -1, k = { move: u < 0 ? [0, 1] : [0, 0] };
      if (key === 'grab') { if (u > 0.1 && u < 0.7) { k.move = DIR[d]; k.grab = true; } } else if (key === 'trick') { if (u > 0.1 && u < 0.25) { k.move = DIR[d]; k.trick = true; } }
      else if (key === 'twice') { if (u > 0.1 && u < 0.2 || u > 0.3 && u < 0.4) { k.move = DIR[d === 5 ? 5 : 1]; k.trick = true; } } else if (key === 'twist') { if (u > 0.1 && u < 0.2) { k.move = DIR[d === 5 ? 5 : 1]; k.trick = true; } else if (u > 0.2 && u < 0.9) k.move = [1, 0]; }
      else { if (u > 0.05 && u < 0.05 + d * 0.2) k.move = [d % 2 ? 1 : -1, 0]; k.jump = u > 0.2; }
      keys(i, k); }); took(g);                                     // long spins need long flights: the jump key opens the cords
  }
  // grinds by direction
  for (let d = 0; d < 9; d++) { const g = await stage(plain(), { z: 10, speed: 9, simple: false }); g.edges.add('t', line(0.3, 100.6, 6, -10, 'rail')); g.play(3, (i, t) => { const on = t > 0.4 && t < 0.52; keys(i, { move: on ? DIR[d] : [0, 1], grind: on }); }); took(g); }
  { const g = await stage(plain(), { z: 10, speed: 9 }); g.edges.add('t', line(0.3, 100.6, 6, -90, 'rail')); g.play(9, (i, t) => keys(i, { move: [0, 1], trick: t > 0.4 && t % 0.6 < 0.1 })); took(g); }          // the simple mode goes through all of them
  // on the ground, along walls, over gaps
  const run = async (meshes, o, k, sec) => { const g = await stage(meshes, o); g.play(sec, (i, t) => keys(i, k(t, g))); took(g); return g; };
  await run(plain(), { speed: 9 }, (t) => ({ move: [0, 1], trick: t < 1.5 }), 3); await run(plain(), { speed: 12 }, (t) => ({ move: [1, 0.2], trick: t < 1 }), 2); await run([plain(), facade()], { z: 10, speed: 10 }, (t) => ({ move: [0, 1], trick: press(0.3)(t) }), 5);
  await run([plain(), new Mesh().box(-20, -40, 20, -4, 100, 106)], { z: 4, speed: 12 }, () => ({ move: [0, 1] }), 4); await run([plain(), new Mesh().box(-20, -40, 20, -4, 100, 130)], { z: 4, speed: 12 }, (t, g) => ({ move: [0, 1], jump: g.player.state === 'wall' && g.skate.t > 0.08 }), 2); await run([plain(), new Mesh().box(-20, -40, 20, -4, 100, 130)], { z: 4, speed: 12 }, (t, g) => ({ move: [0, 1], jump: g.player.state === 'wall' && g.skate.t > 0.5 }), 2);
  await run([plain(), new Mesh().box(2, -12, 30, 60, 100, 118)], { z: 6, speed: 12 }, (t) => ({ move: [0, 1], trick: press(0.2)(t) }), 3); await run([plain(), new Mesh().box(-20, -4.4, 20, -4, 100, 100.8)], { z: 4, speed: 9 }, () => ({ move: [0, 1] }), 2);
  await run([plain(), new Mesh().box(-20, 0, 20, 30, 100, 112), new Mesh().box(-20, -40, 20, -7, 100, 113.4)], { z: 9, y: 113, speed: 9.5 }, (t, g) => ({ move: [0, 1], jump: g.player.pos[2] < 0.6 || g.player.state === 'air' }), 3.5); await run([plain(), new Mesh().box(-20, 0, 20, 30, 100, 112), new Mesh().box(-20, -30, 20, -7, 100, 112)], { z: 14, y: 113, speed: 9.5 }, (t, g) => ({ move: [0, 1], jump: g.player.pos[2] < 1 && t < 3 }), 3);
  await run(high(9), { z: 6, y: 110, speed: 9 }, () => ({ move: [0, 1] }), 3); await run(plain(), { speed: 14 }, (t) => ({ move: [0, 1], sprint: true, jump: t < 0.9 }), 2); await run([plain(), new Mesh().box(-20, -40, 20, -5, 100, 101)], { z: 4, speed: 9 }, (t) => ({ move: [0, 1], jump: t < 0.9 && t > 0.3 }), 2);
  await run([plain(), new Mesh().box(-0.08, -0.08, 0.08, 0.08, 100, 104, { side: 1024, top: 1024 })], { x: 0.5, z: 9, speed: 12 }, () => ({ move: [0, 1] }), 2);
  const missing = Object.keys(ALL).filter((n) => !done.has(n)); assert.deepEqual(missing, [], `never performed: ${missing.join(', ')}`);
});
test('in the simple mode one key in the air brings many different tricks, all landed', async () => {
  const g = await stage(plain(), { z: 100, speed: 9 }); g.play(60, (i, t) => { const u = t % 1.7; keys(i, { move: [Math.floor(t / 1.7) % 4 === 2 ? 0.9 : 0, Math.floor(t / 1.7) % 4 === 3 && u > 0.5 && u < 0.8 ? -1 : 0.4], jump: u < 0.6, trick: u > 0.2 && u < 0.3 }); }); const set = new Set(names(g).filter((n) => ['spin', 'flip', 'grab'].includes(ALL[n].group))); assert.ok(set.size >= 9, [...set].join()); assert.equal(g.heard('bail').length, 0);
});
test('the advanced mode wants clean landings: a half finished flip throws him down, a finished one does not', async () => {
  const go = async (h, late) => { const g = await stage(high(h), { z: 4, y: 120, speed: 8, simple: false }); let t0 = 0; g.play(3.5, (i, t) => { if (!t0 && g.player.state === 'air') t0 = t; const u = t0 ? t - t0 : -1; keys(i, { move: u > late ? [0, 0] : [0, 1], trick: u > late && u < late + 0.1 }); }); return g; };
  const good = await go(5, 0.02); assert.equal(good.heard('bail').length, 0); assert.ok(names(good).includes('Front flip')); const bad = await go(5, 0.42); assert.equal(bad.heard('bail').length, 1); assert.ok(!names(bad).includes('Front flip'));
});

// ---- low walls ------------------------------------------------------------------------------------------------------------
test('in the simple mode he vaults a low wall once, at every speed, and rolls on behind it', async () => {
  for (const high of [0.5, 0.7, 0.95]) for (const speed of [5, 8, 12, 16]) {
    const g = await stage([plain(), new Mesh().box(-5, -0.4, 5, 0, 100, 100 + high)], { speed, z: 6 }); let least = 99; g.play(2.5, hold({ move: [0, 1] }), (p) => { least = Math.min(least, Math.hypot(p.vel[0], p.vel[2])); });
    const what = `${high} m at ${speed} m/s`; assert.equal(g.heard('jump').length, 1, what); assert.equal(names(g).filter((n) => n === 'Vault').length, 1, what); assert.ok(g.player.pos[2] < -6 && least > speed * 0.7, `${what}: at ${g.player.pos[2]}, slowest ${least}`);
  }
});
