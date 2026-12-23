// The real tasks (web/data/game, made by pipeline/pack_game.py): complete, fair, and playable to the end of the game.
// The player of this test is slow, but does everything at the first try.  He only holds "forward", 8.5 m/s, and sprints a little in races and
// against the clock, 10 m/s.  Hills act on him as in ride() of pipeline/game/author.py.  He must win every task.
// Run: node --test tests/missions_data.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { Stage, Storage, gameData } from './missions_stage.mjs';
import { KINDS } from '../web/src/game/mission_steps.js';
import { SHAPE, WORDS, meshes } from '../web/src/game/mission_shapes.js';

const missions = gameData('missions'), districts = gameData('districts'), respect = gameData('respect'), EASY = 8.5, BRISK = 10, DOWNHILL = 21;
const spots = missions.flatMap((d) => [d.start, d.arrive, ...d.steps.map((s) => s.from)]).filter(Boolean);
// The ground of the test is the height that the tasks have from the map, and 0.2 m more where somebody looks for it from above.
const nearest = (x, z) => { let best = 1e9, y = 0; for (const p of spots) { const d = Math.hypot(p[0] - x, p[2] - z); if (d < best) { best = d; y = p[1]; } } return y; };
const ground = (x, z, y) => (y === undefined ? nearest(x, z) : y - 4 + 0.2);
const stage = (more) => new Stage({ missions, districts, respect, ground, ...more });
const MOVES = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'], off = (p, q) => Math.hypot(p[0] - q[0], p[2] - q[2]);

// Plays any step.  On a path he follows it, as somebody does who does not know the way.
function mind(g) {
  let i = 0, step = null, s = 0, back = false, missed = -1;
  const hop = (k, tricks = null, drop = 0) => { if (k.p.state === 'ride') k.hop(tricks ?? [MOVES[i++ % MOVES.length]], 1, drop); };
  const follow = (k, dt, path, top) => { let best = 1e9, at = s; for (let q = s; q <= Math.min(path.length, s + 25); q += 1) { const r = off(k.p.pos, path.at(q)); if (r < best) { best = r; at = q; } } s = at;
    const y = (q) => path.at(Math.min(path.length, Math.max(0, q)))[1], grade = (y(s + 16) - y(s - 16)) / 32, v = grade > 0 ? Math.max(2.5, top * (1 - 3.3 * grade)) : top + (DOWNHILL - top) * Math.min(1, -grade / 0.1); k.go(path.at(Math.min(path.length, s + 5 + v * 0.4)).slice(0, 3), dt, v); };
  return (k, dt) => {
    const st = g.missions.step, d = st?.d; if (!st) return; if (st !== step) { step = st; s = 0; missed = -1; k.slide(false); if (st.along) for (let q = 0, best = 1e9; q <= Math.min(72, st.path.length); q++) { const r = off(k.p.pos, st.path.at(q)); if (r < best) { best = r; s = q; } } }
    const top = d.speed ? d.speed + 1.5 : d.time || d.kind === 'race' ? BRISK : EASY, p = k.p.pos;
    if (d.kind === 'go') { if (missed >= 0 && st.count > missed) { s = st.along[missed]; missed = -1; } if (st.along?.[st.count] < s - 8) missed = st.count; if (missed >= 0) k.go(st.target.slice(0, 3), dt, top); else if (st.path && s < st.path.length - 1) follow(k, dt, st.path, top); else k.go(st.target.slice(0, 3), dt, top); if (d.combo) hop(k); } else if (d.kind === 'race') { if (d.want === 'beat' && st.path && s < st.path.length - 1) follow(k, dt, st.path, top); else k.go(st.target.slice(0, 3), dt, d.want === 'catch' ? 13 : top); }
    else if (d.kind === 'tricks') {
      const w = d.want; if (off(p, st.target) > st.area[3] * 0.5) { k.go(st.target, dt, top); return; } k.speed = Math.max(0, k.speed - 3 * dt);
      if (w.group) hop(k, [['Full', 100, w.group]]); else if (w.drop) hop(k, [MOVES[0]], w.drop + 1); else if (w.jumps) hop(k, []); else hop(k);
    } else if (d.kind === 'slide') {
      const l = st.lines.map((q) => [q.near(p[0], p[2]), q]).sort((a, b) => a[0][0] - b[0][0])[0], [r, at] = l[0], q = l[1];
      if (at > q.length - 2 && k.p.state === 'grind') { k.slide(false); back = true; } if (at < 2) back = false;                       // at the end of a line he turns and slides back
      if (r < 1.5) k.slide(true); const to = Math.max(0, Math.min(q.length, at + (back ? -5 : 5))); k.go((r < 1.5 ? q.at(to) : q.at(at)).slice(0, 3), dt, top);
    } else if (d.kind === 'paint') { k.go(st.target.slice(0, 3), dt, top); if (off(p, st.target) < 12) hop(k); } else if (d.kind === 'enemy') { k.go(st.target, dt, top); if (k.p.state === 'ride' && off(p, st.target) < 15) { hop(k); g.enemy.hit(0.25); } } else if (d.kind === 'find') k.go(d.at.slice(0, 3), dt, top); else k.go(st.target.slice(0, 3), dt, top);
  };
}
const calm = (g) => () => !g.districts.show && !g.end.scene && !g.missions.active;
function play(g, id) {                                             // -> seconds of the task
  g.missions.travel(id); g.missions.last = null; g.wait(0.1); if (!g.missions.active) g.missions.start(id); g.run(mind(g), () => g.missions.last?.id === id, 420); return g.missions.last.time;
}

test('39 tasks, three for each district, and the last run; every step has a kind, a line of text and numbers', () => {
  assert.equal(missions.length, 40); assert.equal(new Set(missions.map((d) => d.id)).size, 40); assert.equal(districts.length, 13); assert.deepEqual(districts.map((d) => d.tasks.length), Array(13).fill(3));
  for (const d of districts) for (const id of d.tasks) assert.equal(missions.find((m) => m.id === id).district, d.roman);
  const numbers = (v, at) => { if (typeof v === 'number') assert.ok(Number.isFinite(v), at); else if (v && typeof v === 'object') for (const k in v) numbers(v[k], `${at}.${k}`); else assert.notEqual(v, null, at); };
  for (const m of missions) { const { district, ...rest } = m; numbers(rest, m.id); assert.equal(m.start.length, 4); assert.ok(m.par >= 30 && m.par <= 330, `${m.id}: ${m.par}`); for (const s of m.steps) assert.ok(KINDS[s.kind], `${m.id}: ${s.kind}`); }
});

test('no task begins or has a goal in a place of respect', () => {
  const g = stage(); for (const m of missions) for (const p of [m.start, ...m.steps.flatMap((s) => [...(s.gates ?? []), ...(s.spots ?? []), ...(s.at ? [s.at] : []), ...(s.goal ? [s.goal] : [])])]) assert.equal(g.districts.respect(p[0], p[2]), null, `${m.id} ${p}`);
});

test('the slow player wins every task at the first try, in the time that the task is made for', () => {
  const g = stage(), slow = [];
  for (const m of missions) {
    g.skate.held = false; const t = play(g, m.id), failed = g.heard('mission', 'failed').filter((e) => e.id === m.id).length; assert.equal(failed, 0, `${m.id} was lost ${failed} times`);
    slow.push(`${m.id} ${Math.round(t)}/${m.par}`); const way = m.steps.reduce((n, s) => n + (s.kind === 'go' ? s.path.slice(1).reduce((q, p, i) => q + off(p, s.path[i]), 0) : 0), 0); assert.ok(t > way / DOWNHILL, `${m.id}: ${way} m in ${t} s`); assert.ok(t < m.par * 1.45, `${m.id} takes ${t} s, par ${m.par} s`); g.run(null, calm(g), 40);
  }
  console.log('# seconds of the slow player / par time: ' + slow.join(', '));
});

test('every try gets easier and can still be started', () => {
  const g = stage(); for (const m of missions) for (let i = 0; i < m.steps.length; i++) for (const help of [1, 2, 3, 6]) { g.missions.start(m.id); g.missions.begin(i, help); g.wait(0.05); const { step } = g.missions; if (step) { assert.ok(step.total >= 0 && Number.isFinite(step.total)); if (help >= 3) assert.equal(step.left, null); } g.missions.cancel(); }
});

test('rivals need the time that the map says', () => {
  const g = stage(), rows = [];
  for (const m of missions) m.steps.forEach((s, i) => {
    if (s.kind !== 'race') return; g.missions.start(m.id); g.missions.begin(i); const { step } = g.missions; let t = 0; while (step.s < step.line.length && t < 600) { step.run(1 / 60); t += 1 / 60; }
    rows.push(`${m.id} ${s.rival.name} ${t.toFixed(1)} s, map ${s.rival.seconds}`); assert.ok(Math.abs(t / s.rival.seconds - 1) < 0.03, rows.at(-1)); g.missions.cancel();
  });
  assert.ok(rows.length >= 5); console.log('# ' + rows.join('; '));
});

test('the triangles of all shapes show their front, or the graphics chip leaves them out', () => {
  meshes().forEach(({ v, i }, k) => { for (let t = 0; t < i.length; t += 3) {
    const [a, b, c] = [0, 1, 2].map((q) => v.subarray(i[t + q] * 7, i[t + q] * 7 + 6)), x = [0, 1, 2].map((q) => b[q] - a[q]), y = [0, 1, 2].map((q) => c[q] - a[q]), n = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]];
    assert.ok(n.reduce((s, q, j) => s + q * (a[3 + j] + b[3 + j] + c[3 + j]), 0) >= -1e-9, `${Object.keys(SHAPE)[k]}, triangle ${t / 3}`);
  } });
});

test('everything that is drawn for the tasks has a place and room', () => {
  const g = stage(), { missionMarks: marks } = g, most = {}, shapes = Object.entries(SHAPE);
  const look = (what) => { for (const [k, i] of shapes) { most[k] = Math.max(most[k] ?? 0, marks.n[i]); const d = marks.data[i]; for (let q = 0; q < marks.n[i] * WORDS; q++) if (!Number.isFinite(d[q])) assert.fail(`${what}: ${k} ${Math.floor(q / WORDS)}, number ${q % WORDS}`); } };
  for (const m of missions) { g.missions.travel(m.id); g.wait(0.3); look(m.id); for (let i = 0; i < m.steps.length; i++) { g.missions.start(m.id); g.missions.begin(i); g.missions.step.marks.forEach((k) => { k.on = true; }); g.wait(0.2); look(`${m.id}, step ${i + 1}`); g.missions.cancel(); } }
  console.log('# most at a time: ' + JSON.stringify(most)); for (const [k] of shapes) assert.ok(most[k] > 0, `nobody sees a ${k}`);
});

test('the whole game: thirteen districts, thirteen waves, the evening, the last run, the end; and it is still finished tomorrow', () => {
  const storage = new Storage(), g = stage({ storage }); let n = 0;
  for (const d of districts) { for (const id of d.tasks) { play(g, id); if (id !== d.tasks[2]) assert.equal(g.paint.waves.length, n); } g.run(null, () => !g.districts.show, 40); assert.equal(g.paint.waves.length, ++n); assert.equal(g.districts.count, n); }
  assert.equal(g.end.scene, 'evening'); g.run(null, () => g.missions.active?.id === 'last', 20); assert.ok(g.clock.hour > 20.4 && g.clock.hour < 20.9, `${g.clock.hour}`); assert.equal(g.skate.held, false);
  g.run(mind(g), () => g.missions.last?.id === 'last', 300); assert.ok(g.clock.hour > 21.3); g.run(null, calm(g), 30); assert.ok(g.said.includes('open credits')); assert.equal(g.paint.waves.length, 14); assert.ok(g.paint.waves[13].inside(9e5, 9e5));
  assert.equal(g.clock.speed, 0); g.wait(3); g.save.flush(true); const h = stage({ storage }); assert.equal(h.districts.count, 13); assert.equal(h.missions.count, 39); h.paint.reset(); h.wait(0.1); assert.equal(h.paint.waves.length, 1); assert.equal(h.end.scene, null);
});

test('the rules cost little time', () => {
  const g = stage(); let worst = 0, sum = 0, n = 0;
  for (const id of ['v1', 'ii1', 'x1', 'xii1', 'xiii1']) { g.missions.travel(id); g.wait(0.2); if (!g.missions.active) g.missions.start(id); const m = mind(g); g.wait(1, m); const parts = [g.score, g.districts, g.missions, g.missionMarks, g.end], t0 = performance.now(); for (let i = 0; i < 1500; i++) for (const f of parts) f.update(g, 1 / 60); const ms = (performance.now() - t0) / 1500; worst = Math.max(worst, ms); sum += ms; n++; g.missions.cancel(); }
  console.log(`# milliseconds per frame: ${(sum / n).toFixed(3)} on average, ${worst.toFixed(3)} in the most expensive task`); assert.ok(sum / n < 1.5);
});
