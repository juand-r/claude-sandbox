// The task engine: every kind of step can be won and lost, and a failed one gets easier.  Run: node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { Stage, Storage, square } from './missions_stage.mjs';
import { Path } from '../web/src/game/mission_path.js';
import { Rival } from '../web/src/game/mission_rivals.js';

const line = (n, step = 20) => Array.from({ length: n }, (_, i) => [0, 0, -step * (i + 1)]);
const task = (steps, more = {}) => ({ id: 't1', district: 'V', title: 'Test', place: 'Test tér', fact: 'A fact.', start: [0, 0, 0, 0], par: 60, steps: steps.map((s) => ({ text: 'Do it with {jump}.', ...s })), ...more });
const stage = (steps, more) => { const g = new Stage({ missions: [task(steps, more)] }); g.skate.place(0, 0, 0, 0); return g; };
const done = (g) => !!g.missions.results.t1;
const failed = (n = 1) => (g) => g.heard('mission', 'failed').length >= n;
const chase = (s, dt) => { const t = s.g.missions.active?.target; if (t) s.go(t, dt); };                                 // skates to the target
const lazy = () => {};
// jumps with the next move of a list whenever the wheels are on the ground
const show = (names, also = lazy) => { let i = 0; return (s, dt) => { also(s, dt); if (s.p.state === 'ride') s.hop(names.length ? [names[i++ % names.length]] : []); }; };
const brush = (s, dt) => { chase(s, dt); const t = s.g.missions.active?.target; if (t && s.p.state === 'ride' && Math.hypot(t[0] - s.p.pos[0], t[2] - s.p.pos[2]) < 12) s.hop(['A']); };   // paints with jumps

test('a task starts by rolling into its mark, not from beside it, and says what to do', () => {
  const g = new Stage({ missions: [task([{ kind: 'go', gates: line(3) }], { start: [30, 0, 0, 0] })] });
  g.wait(1); assert.equal(g.missions.active, null); assert.equal(g.missions.offers[0].id, 't1'); assert.equal(g.heard('mission', 'offer').length, 1);
  g.run((s, dt) => s.go([30, 0, 0], dt), () => g.missions.active, 10);
  const a = g.missions.active; assert.equal(a.text, 'Do it with Space.'); assert.deepEqual([a.id, a.step, a.steps, a.count, a.total, a.left], ['t1', 0, 1, 0, 3, null]); assert.deepEqual(a.target, [0, 0, -20]);
});

test('go: won along the gates; a later gate counts for the earlier ones; lost when the time is over', () => {
  let g = stage([{ kind: 'go', gates: line(5), time: 30 }]); g.run(chase, done, 30); assert.equal(g.heard('pickup', 'gate').length, 5);
  g = stage([{ kind: 'go', gates: line(5) }]); g.run((s, dt) => s.go([0, 0, -100], dt), done, 30);
  g = stage([{ kind: 'go', gates: [[40, 0, -40], [0, 0, -90]] }]); g.run((s, dt) => s.go([0, 0, -90], dt), done, 30); assert.equal(g.heard('pickup', 'gate').length, 1);
  g = stage([{ kind: 'go', gates: line(5), time: 5 }]); g.run(lazy, failed(), 10); assert.ok(g.said.some((t) => t.startsWith('Too late.')));
});

test('whoever falls off the way of a step is told so, and the reset key knows the last place on it', () => {
  const path = [[0, 0, 0], [0, 0, -100]], run = (more) => { const g = stage([{ kind: 'go', gates: line(5), path, ...more }]), p = g.player; g.wait(1, lazy); p.pos = [0, 0, -30]; g.wait(1, lazy); p.pos = [14, -8, -30]; g.wait(3, lazy); return g; };
  const g = run({}); assert.equal(g.missions.active.hint, ''); g.wait(3, lazy); assert.match(g.missions.active.hint, /Fallen off\? R /); const q = g.missions.wayBack(); assert.ok(Math.hypot(q[0], q[2] + 30) < 1 && q[1] === 0, `${q}`);
  g.player.pos = [0, 0, -30]; g.wait(1, lazy); assert.equal(g.missions.active.hint, ''); assert.equal(g.missions.wayBack(), null);
});

test('go with strict: every gate counts', () => {
  const g = stage([{ kind: 'go', strict: true, gates: [[40, 0, -40], [0, 0, -90]] }]); g.wait(15, (s, dt) => s.go([0, 0, -90], dt)); assert.equal(g.missions.active.count, 0);
  g.run(chase, done, 40);
});

test('go with speed: a slow pass does not count and says why', () => {
  const g = stage([{ kind: 'go', speed: 12, gates: [[0, 0, -60]] }]); g.run((s, dt) => s.go([0, 0, -60], dt, 8), () => g.missions.active?.hint, 20); assert.match(g.missions.active.hint, /m\/s/);
  let back = true; g.run((s, dt) => { if (s.p.pos[2] > -2) back = false; s.go([0, 0, back ? 0 : -70], dt, 16); }, done, 40);
});

test('go in one combo: won with moves between the gates, lost when the combo ends; more time to breathe after a failure', () => {
  let g = stage([{ kind: 'go', combo: true, gates: line(4) }]); g.run(show(['A', 'B', 'C', 'D', 'E'], chase), done, 40);
  const left = []; g = stage([{ kind: 'go', combo: true, gates: line(4) }]); g.on('pickup', () => left.push(g.score.combo?.left)); g.run(show(['A', 'B', 'C', 'D', 'E'], chase), done, 40); assert.ok(left.slice(0, 3).every((t) => t > 2.3), `a gate gives the combo its time back: ${left}`);
  g = stage([{ kind: 'go', combo: true, gates: line(4) }]); g.run(chase, failed(), 20); assert.ok(g.said.some((t) => t.startsWith('The combo ended')));
  g.wait(2); assert.ok(g.score.ease > 0); g.missions.cancel(); assert.equal(g.score.ease, 0);
});

test('a failed step begins again where it began, and gets easier until the clock is gone', () => {
  const g = stage([{ kind: 'go', gates: line(5, 40), time: 6 }]); g.run((s, dt) => s.go([0, 0, 50], dt), failed(), 10);
  g.run(null, () => g.skate.placed === 2, 3); assert.ok(Math.hypot(g.player.pos[0], g.player.pos[2]) < 1); assert.equal(g.skate.held, true); g.wait(1); assert.equal(g.skate.held, false);
  assert.ok(g.missions.step.limit > 6); g.run(lazy, failed(3), 60); g.wait(3); assert.equal(g.missions.active.left, null); g.run(chase, done, 60);
});

test('tricks: jumps, tidy landings, different moves, points, a deep drop, moves of one kind', () => {
  const area = [0, 0, 0, 25];
  const win = (want, mind) => { const g = stage([{ kind: 'tricks', area, want }]); return g.run(mind, done, 60); };
  win({ jumps: 1 }, show([])); win({ tidy: 2 }, show(['A'])); win({ moves: 3 }, show(['A', 'B', 'C'])); win({ points: 900 }, show(['A', 'B', 'C', 'D'])); win({ n: 2, group: 'spin' }, (s) => { if (s.p.state === 'ride') s.hop([['Full', 100, 'spin']]); });
  win({ drop: 6 }, (s) => { if (s.p.state === 'ride') s.hop([], 1, 7); });
  const lose = (want, mind) => { const g = stage([{ kind: 'tricks', area, want, time: 8 }]); g.run(mind, failed(), 12); };
  lose({ moves: 3 }, show(['A'])); lose({ tidy: 2 }, (s) => { if (s.p.state === 'ride') s.hop(['A'], 0.2); }); lose({ points: 5000 }, show(['A', 'B'])); lose({ n: 2, group: 'spin' }, show(['A']));
});

test('tricks outside the area do not count and the game says so', () => {
  const g = stage([{ kind: 'tricks', area: [0, 0, 0, 10], want: { jumps: 2 } }]); g.run((s, dt) => s.go([60, 0, 0], dt), () => g.player.pos[0] > 30, 20); g.wait(6, show([])); assert.equal(g.missions.active.count, 0); assert.match(g.missions.active.hint, /circle/);
});

test('slide: metres on the line count, beside it they do not; the line is there only during the step', () => {
  const lines = [[[0, 1, -10], [0, 1, -60]]], g = stage([{ kind: 'slide', lines, up: 0, edge: 'rail', metres: 30 }]);
  g.missions.start('t1'); assert.equal(g.edges.lists.get('mission').length, 1);
  g.run((s, dt) => { s.go([0, 0, -80], dt); s.slide(s.p.pos[2] < -12 && s.p.pos[2] > -55); }, done, 30); assert.equal(g.edges.lists.size, 0);
  const h = stage([{ kind: 'slide', lines, up: 0, edge: 'rail', metres: 30, time: 9 }]); h.run((s, dt) => { s.go([30, 0, -80], dt); s.slide(s.p.pos[0] > 8); }, failed(), 12); assert.equal(h.missions.active.count, 0);
});

test('slide: the line stands on the ground that is really there', () => {
  const g = new Stage({ ground: (x, z) => 1.4 - z * 0.01, missions: [task([{ kind: 'slide', lines: [[[0, 1, -10], [0, 1, -60]]], up: 0.9, edge: 'rail', metres: 30 }])] });
  g.missions.start('t1'); const e = g.edges.lists.get('mission')[0]; assert.ok(Math.abs(e.a[1] - (1.5 + 0.9)) < 0.02, `${e.a}`); assert.ok(Math.abs(e.b[1] - (2.0 + 0.9)) < 0.02, `${e.b}`);
});

test('slide in one go: a pause begins the count again', () => {
  const g = stage([{ kind: 'slide', once: true, lines: [[[0, 1, 0], [0, 1, -200]]], up: 0, edge: 'rail', metres: 40 }]);
  g.run((s, dt) => { s.go([0, 0, -200], dt); s.slide(s.p.pos[2] > -30); }, () => g.player.pos[2] < -32, 20); assert.equal(g.missions.active.count, 0); g.run((s, dt) => { s.go([0, 0, -200], dt); s.slide(true); }, done, 20);
});

test('collect: all blots, fewer after a failure; they run after Pamacs', () => {
  const spots = [[10, 0, -10], [20, 0, -30], [0, 0, -50], [-20, 0, -30]]; let g = stage([{ kind: 'collect', spots }]);
  g.run(chase, () => g.missions.flock.length === 2, 40); g.run(chase, done, 40);
  g = stage([{ kind: 'collect', spots, time: 5 }]); g.run(lazy, failed(), 8); g.wait(2); assert.equal(g.missions.active.total, 4 * 0.8 > 3 ? 4 : 3); g.run(lazy, failed(2), 12); g.wait(2); assert.equal(g.missions.active.total, 3);
});

test('race: won by the faster one, lost when the rival is first; the rival gets slower', () => {
  const rival = { path: [[4, 0, 0], [4, 0, -150]], speed: 7, name: 'The tram', vehicle: 'tram' }; let g = stage([{ kind: 'race', want: 'beat', rival }]); g.run(chase, done, 40);
  g = stage([{ kind: 'race', want: 'beat', rival }]); g.run((s, dt) => s.go([0, 0, -150], dt, 3), failed(), 60); assert.ok(g.said.some((t) => t.startsWith('The tram was there first.'))); const v = g.missions.step.limits[0]; g.wait(3); assert.ok(g.missions.step.limits[0] < v);
});

test('race round a lap: whoever turns back to the goal beside the start has not won, whoever goes round has', () => {
  const path = [[0, 0, 0], [0, 0, -100], [60, 0, -100], [60, 0, 0], [20, 0, 0]], rival = { path: [[4, 0, 0], [4, 0, -400]], speed: 4, name: 'The car', vehicle: 'car' }, lap = { kind: 'race', want: 'beat', path, goal: [20, 0, 0, 0], rival };
  let g = stage([lap]); g.wait(1); g.run((s, dt) => s.go([20, 0, 0], dt), () => g.missions.active?.hint, 20); assert.match(g.missions.active.hint, /once round/); g.wait(2); assert.equal(g.heard('mission', 'done').length, 0);
  let i = 1; g = stage([lap]); g.run((s, dt) => { const [x, , z] = path[Math.min(i, 4)]; if (Math.hypot(s.p.pos[0] - x, s.p.pos[2] - z) < 4) i++; s.go(path[Math.min(i, 4)], dt); }, done, 60);
});

test('race with stops: the rival waits at each of them', () => {
  const at = (stops) => { const g = stage([{ kind: 'race', want: 'beat', rival: { path: [[4, 0, 0], [4, 0, -200]], speed: 10, stops, name: 'The tram', vehicle: 'tram' } }]); g.missions.start('t1'); return g.run(lazy, failed(), 90); };
  const a = at([]), b = at([[60, 5], [120, 5]]); assert.ok(b - a > 12 && b - a < 26, `${a} ${b}`);
});

test('race: a rival with grip brakes for a sharp corner and is late for it, one on rails is not', () => {
  const path = [[0, 0, 0], [0, 0, -120], [120, 0, -120]], drive = (more) => { const g = stage([{ kind: 'race', want: 'beat', rival: { path, speed: 25, name: 'The car', vehicle: 'car', ...more } }]); g.missions.start('t1'); let slow = 99; g.run(() => { const r = g.missions.step?.rival; if (r && r.s > 60 && r.s < 180) slow = Math.min(slow, r.speed); }, failed(), 90); return slow; };
  assert.ok(drive({ grip: 6, push: 5 }) < 12); assert.ok(drive({ push: 5 }) > 20);
});

test('race to catch: won within reach, lost when it is gone', () => {
  const rival = { path: [[3, 0, -20], [3, 0, -220]], speed: 6, name: 'The tram', vehicle: 'tram' }, s = [{ kind: 'race', want: 'catch', rival }]; let g = stage(s); g.run(chase, done, 40);
  g = stage(s); g.run(lazy, failed(), 60);
});

test('paint: the street is washed, then painted by jumps along it; lost when the time is over', () => {
  const path = [[0, 0, -5], [0, 0, -65]], s = [{ kind: 'paint', path, width: 6 }]; let g = stage(s); g.run(brush, done, 120);
  g.missions.left = null; g.wait(1); assert.equal(g.paint.at(1, -30), 1); g.missions.start('t1'); assert.equal(g.paint.at(1, -30), 0);
  g = stage([{ kind: 'paint', path, width: 6, time: 5 }]); g.run(lazy, failed(), 8);
});

test('enemy: won when it turns, failed when it gets away, and after two failures its leaving is enough', () => {
  const s = [{ kind: 'enemy', enemy: [[0, 0, -40], [0, 0, -100]] }], hitting = (sk) => { if (sk.p.state === 'ride') { sk.hop(['A']); sk.g.enemy.hit(0.3); } }; let g = stage(s); g.run(hitting, done, 30); assert.equal(g.enemy.calls, 1);
  g = stage(s); g.missions.start('t1'); g.enemy.leave('gone'); g.wait(3); g.enemy.leave('gone'); g.wait(3); assert.equal(g.heard('mission', 'failed').length, 2); g.enemy.leave('gone'); g.wait(0.2); assert.ok(done(g));
  g = stage(s); g.missions.start('t1'); g.missions.cancel(); assert.equal(g.enemy.active, false);
});

test('find: warmer and colder, and the place shows itself after a while', () => {
  const s = [{ kind: 'find', at: [80, 0, -80], near: [40, 0, -40, 90] }], g = stage(s); g.missions.start('t1'); g.wait(0.1); const cold = g.missions.active.hint; assert.equal(g.missions.step.marks[0].on, false);
  g.run((k, dt) => k.go([62, 0, -80], dt), () => g.missions.active.hint === 'Hot.', 30); assert.notEqual(cold, 'Hot.'); g.skate.speed = 0; g.wait(45); assert.equal(g.missions.step.marks[0].on, true); g.run(chase, done, 20);
});

test('several steps, one after another, with the message of each', () => {
  const g = stage([{ kind: 'tricks', area: [0, 0, 0, 20], want: { jumps: 1 } }, { kind: 'go', gates: line(2) }]); g.run(show([], chase), done, 40);
  assert.deepEqual(g.log.filter(([n, d]) => n === 'mission' && d.what !== 'offer').map(([, d]) => d.what), ['start', 'step', 'done']);
});

test('whoever goes far away leaves the task without losing anything', () => {
  const g = stage([{ kind: 'go', gates: line(3) }]); g.missions.start('t1'); g.skate.place(900, 900, 0, 0); g.wait(5); assert.ok(g.missions.active); g.wait(2); assert.equal(g.missions.active, null); assert.ok(g.said.some((t) => t.startsWith('Another time')));
  g.skate.place(0, 0, 0, 0); g.wait(0.5); assert.ok(g.missions.active, 'the mark works again');
});

test('a finished task is kept with its best time and can be done again after a stop in its mark', () => {
  const g = stage([{ kind: 'go', gates: line(2) }]); g.run(chase, done, 20); const first = g.missions.results.t1; assert.equal(first.grade, 3);
  g.run((s, dt) => s.go([0, 0, 40], dt), () => g.player.pos[2] > 25, 20); assert.equal(g.missions.active, null, 'rolling through does not start it again');
  g.skate.place(0, 0, 0, 0); g.wait(0.5); assert.ok(g.missions.active); g.run((s, dt) => s.go(g.missions.active.target, dt, 4), () => g.missions.results.t1.n === 2, 40); assert.equal(g.missions.results.t1.time, first.time);
});

test('a bump of the street does not count as a jump', () => {
  const g = stage([{ kind: 'tricks', area: [0, 0, 0, 25], want: { jumps: 1 } }]); g.missions.start('t1'); g.emit('land', { speed: 9, impact: 1, height: 0.1, clean: 1, surf: 0, hop: true }); g.wait(0.2); assert.ok(g.missions.active); g.run(show([]), done, 5);
});

test('a new game begins with the first task; later Pamacs appears where he was; after clearing it begins anew', () => {
  const storage = new Storage(), missions = [task([{ kind: 'go', gates: [[200, 0, -20]] }], { id: 'v1', start: [200, 0, 0, 0] }), task([{ kind: 'go', gates: line(2) }], { id: 'v2', start: [900, 0, 0, 0] })];
  const g = new Stage({ storage, missions, mode: 'title' }); g.wait(0.5); assert.equal(g.missions.active, null);
  const play = (s) => { s.mode = 'play'; s.emit('mode', { mode: 'play' }); }; play(g); assert.equal(g.missions.active.id, 'v1'); assert.equal(g.player.pos[0], 200); g.run(chase, () => g.missions.results.v1, 20);
  g.run((s, dt) => s.go([200, 0, -90], dt), () => g.player.pos[2] < -80, 20); g.wait(3);
  const h = new Stage({ storage, missions, mode: 'title' }); play(h); assert.equal(h.missions.active, null); assert.ok(Math.hypot(h.player.pos[0] - 200, h.player.pos[2] + 80) < 30, `${h.player.pos}`);
  h.save.clear(); play(h); assert.equal(h.missions.active.id, 'v1'); assert.equal(h.player.pos[2], 0);
});

test('who leaves in the middle of the first task begins it again; who has gone far away does not', () => {
  const storage = new Storage(), missions = [task([{ kind: 'go', gates: [[200, 0, -300]] }], { id: 'v1', start: [200, 0, 0, 0] })], play = (s) => { s.mode = 'play'; s.emit('mode', { mode: 'play' }); return s; }, visit = () => play(new Stage({ storage, missions, mode: 'title' }));
  const g = visit(); g.run((s, dt) => s.go([200, 0, -90], dt), () => g.player.pos[2] < -80, 20); const h = visit(); assert.equal(h.missions.active.id, 'v1'); assert.equal(h.player.pos[2], 0);
  h.run((s, dt) => s.go([900, 0, 0], dt), () => h.player.pos[0] > 850, 200); const k = visit(); assert.equal(k.missions.active, null); assert.ok(k.player.pos[0] > 800);
});

test('a name of a key that does not exist is an error', () => {
  const g = stage([{ kind: 'go', text: 'Press {fire}.', gates: line(2) }]); assert.throws(() => g.missions.start('t1'), /fire/);
});

test('the names of the keys follow the device', () => {
  const g = stage([{ kind: 'go', gates: line(2) }]); g.missions.start('t1'); g.wait(0.1); assert.match(g.missions.active.text, /Space/); g.input.device = 'touch'; g.wait(0.1); assert.match(g.missions.active.text, /Jump/);
});

test('an unknown kind of step or an unknown task is an error', () => {
  const g = stage([{ kind: 'dance' }]); assert.throws(() => g.missions.start('t1'), /dance/); assert.throws(() => g.missions.start('nobody'), /nobody/);
});

test('a tram that waits at the start stays level, whatever lies above the street behind it', () => {
  const line = new Path([[0, 100, 0], [0, 100, -200]]), tilts = [], marks = { floor: (x, y, z) => (z > 1 ? 103 : 100), put: (shape, pos, yaw, w, h, l, tilt) => tilts.push(tilt) };
  new Rival({ line, s: 0, vehicle: 'tram' }).draw(marks, 1 / 60); assert.equal(tilts.length, 3); assert.ok(tilts.every((t) => Math.abs(t) < 1e-9), `tilts ${tilts}`);
});

test('the task tells who the rival is and how far he still has to go', () => {
  const g = stage([{ kind: 'race', want: 'beat', rival: { path: [[4, 0, 0], [4, 0, -150]], speed: 7, name: 'The tram', vehicle: 'tram' } }]); g.missions.start('t1'); g.wait(1); const a = g.missions.active.rival, before = a.rest; assert.equal(a.name, 'The tram'); assert.ok(before > 100 && before <= 150, `${before} m`);
  g.wait(8); const now = g.missions.active.rival.rest; assert.ok(now < before - 20 && now > 60, `${now} m after ${before} m`);          // he starts slowly
});

test('what is counted has a name: hoops, landings, metres; blots only where the sentence speaks of blots', () => {
  const unit = (step) => { const g = stage([step]); g.missions.start('t1'); g.wait(0.1); return g.missions.active.unit; }, spots = [[0, 0, -20], [0, 0, -40]];
  assert.equal(unit({ kind: 'go', gates: [[0, 0, -20, 0], [0, 0, -40, 0]] }), 'hoops'); assert.equal(unit({ kind: 'tricks', area: [0, 0, -20, 30], want: { jumps: 2 } }), 'landings');
  assert.equal(unit({ kind: 'collect', text: 'Two blots of paint.', spots }), 'blots'); assert.equal(unit({ kind: 'collect', text: 'Two notes of an aria.', spots }), '');
});

