// The way back after an accident of the browser (web/src/core/visit.js): when it counts as one, what the next page does, and the player at the same place in the middle of his task.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Stage, Storage } from './missions_stage.mjs';
import { Visit, RULES, judge, describe, prepare, resume, there } from '../web/src/core/visit.js';
import { Settings } from '../web/src/core/settings.js';

const quiet = (fn) => async () => { const w = console.warn; console.warn = () => {}; try { await fn(); } finally { console.warn = w; } }, minute = 60000;
const PLACE = { mode: 'explore', hour: 12, day: 100, speed: 0, weather: 'fair', pos: [1, 2, 3], yaw: 0, pitch: 0, fly: true };

// A browser: storage and locks that all its tabs share, and a clock.  tab() opens a page; die() is a page that ends without a word, close() one that says good-bye.
class Browser {
  constructor(storage = new Storage(), locks = true) { this.storage = storage; this.time = 1.8e12; this.holder = null; this.locks = locks; }
  async tab(name = { value: '' }, place = PLACE) {
    const b = this, heard = {}, doc = { visibilityState: 'visible', addEventListener: (n, fn) => { heard[n] = fn; } }, page = { heard, tick: [], start: { choice: null } };
    const locks = { query: async () => ({ held: b.holder ? [{ name: 'pamacs-visit' }] : [] }), request: (n, { steal }, fn) => { assert.ok(steal); b.holder?.no(Object.assign(new Error('taken'), { name: 'AbortError' })); return new Promise((ok, no) => { b.holder = { page, no }; fn(); }); } };
    const win = { document: doc, navigator: b.locks ? { locks } : {}, addEventListener: doc.addEventListener, setInterval: (fn) => page.tick.push(fn), get name() { return name.value; }, set name(v) { name.value = v; }, get localStorage() { if (b.storage instanceof Error) throw b.storage; return b.storage; } };
    const visit = page.visit = new Visit(page.start, win, () => b.time); page.last = await visit.open();
    const g = page.g = { mode: place?.mode ?? 'title', clock: { hour: 12, day: 100, speed: 0 }, weather: 'fair', cam: { pos: place?.pos ?? [0, 0, 0], yaw: 0, pitch: 0 }, explore: { flying: true }, ui: { title: { back: null }, travels: { busy: false } }, options: { thrift: page.last.thrift }, on() {}, missions: {}, tool: true }; g.settings = new Settings(g);
    return Object.assign(page, {
      play: (seconds) => { for (let t = 0; t < seconds; t += 3) { b.time += 3000; page.tick.forEach((fn) => fn()); } return page; }, die: () => { if (b.holder?.page === page) b.holder = null; }, close: () => { heard.pagehide(); page.die(); },
      look: (on) => { doc.visibilityState = on ? 'visible' : 'hidden'; heard.visibilitychange(); }, begin: () => { visit.follow(g); return page; },
    });
  }
}

test('a page that says good-bye: the next visit is an ordinary one', async () => { const b = new Browser(); (await b.tab()).begin().play(60).close(); assert.deepEqual((await b.tab()).last, { back: null, ticket: null, why: '', stop: '', thrift: 0, accidents: [], total: 0 }); });

test('a page that falls silent while somebody looks at it: back to the place, with less memory, and that is remembered', async () => {
  const b = new Browser(); (await b.tab()).begin().play(60).die(); b.time += 8000; const p = await b.tab(); assert.deepEqual(p.last.back, PLACE); assert.deepEqual([p.last.why, p.last.stop, p.last.thrift, p.last.total], ['gone', '', 1, 1]);
  assert.equal(p.g.settings.thrift, 1); p.begin().play(9).close(); const q = await b.tab(); assert.deepEqual([q.last.back, q.last.thrift, q.last.total], [null, 1, 1], 'also at the next ordinary visit');
  q.begin(); q.g.settings.values.thrift = 0; q.play(3).close(); assert.equal((await b.tab()).last.thrift, 0, 'the player has set it back');
});

test('on the way back the old place stays the one to go to, whatever happens', async () => {
  const b = new Browser(); (await b.tab()).begin().play(3).die(); const p = await b.tab(undefined, null); p.play(9); p.g.ui.title.back = PLACE; p.begin().play(9).die(); assert.deepEqual((await b.tab()).last.back, PLACE);
});

test('a loss that the page has seen, and one while nobody looked: that is no accident, however long he stays away', async () => {
  const b = new Browser(); let p = (await b.tab()).begin().play(6); assert.equal(p.visit.leave('lost'), true); p.play(30); p.close(); let q = await b.tab(); assert.deepEqual([q.last.why, q.last.back, q.last.thrift], ['lost', PLACE, 1]);
  p = q.begin().play(600); p.look(false); p.visit.leave('away'); b.time += 5 * 60 * minute; p.look(true); p.visit.leave('away'); p.close(); q = await b.tab(); assert.deepEqual([q.last.why, q.last.back, q.last.thrift, q.last.total], ['away', PLACE, 1, 1]);
});

test('a loss that shows when somebody has just come back to the page belongs to the time when it was hidden', async () => {
  const b = new Browser(), p = (await b.tab()).begin().play(60); assert.equal(p.visit.asleep, false, 'the start of a page is no coming back'); p.look(false); assert.equal(p.visit.asleep, true); b.time += minute; p.look(true); b.time += 2000; assert.equal(p.visit.asleep, true); p.play(6); assert.equal(p.visit.asleep, false);
});

test('a hidden page that the browser puts away comes back without an accident, but not on another day', async () => {
  for (const [minutes, back] of [[150, PLACE], [181, null]]) { const b = new Browser(), p = (await b.tab()).begin().play(6); p.look(false); p.die(); b.time += minutes * minute; const { last } = await b.tab(); assert.deepEqual([last.back, last.thrift, last.total], [back, 0, 0]); }
  const b = new Browser(); (await b.tab()).begin().play(6).die(); b.time += 11 * minute; assert.equal((await b.tab()).last.back, null);
});

test('the second accident within a few minutes asks first; the third one knows that no more can be saved', async () => {
  const b = new Browser(), stops = []; for (const minutes of [1, 1, 1, 6]) { const p = (await b.tab()).begin(); stops.push([p.last.stop, p.last.thrift]); p.play(minutes * 60).die(); }
  stops.push([(await b.tab()).last.stop]); assert.deepEqual(stops, [['', 0], ['', 1], ['twice', 2], ['still', 2], ['']]);
});

test('a ticket that was punched while it loaded stays punched', async () => {
  const b = new Browser(), p = await b.tab(undefined, null); p.start.choice = 'play'; p.play(3); p.visit.leave('lost'); p.die(); const { last } = await b.tab(); assert.deepEqual([last.back, last.ticket], [null, 'play']);
});

test('two tabs: a note of a page that lives is no accident, and the tab that was looked at last writes', async () => {
  const b = new Browser(), one = (await b.tab()).begin().play(6), two = await b.tab(undefined, { ...PLACE, pos: [7, 8, 9] }); assert.equal(two.last.back, null); await null; two.begin().play(3); one.play(3); two.die(); assert.deepEqual((await b.tab()).last.back.pos, [7, 8, 9]);
  const c = new Browser(), x = (await c.tab()).begin(), y = (await c.tab(undefined, { ...PLACE, pos: [7, 8, 9] })).begin().play(3); await null; await null; assert.equal(x.visit.leave('lost'), false, 'it cannot keep a note'); y.look(false); x.visit.over = false; x.look(true); await null; await null; x.play(3); y.play(3); x.die(); assert.deepEqual((await c.tab()).last.back.pos, PLACE.pos);
});

test('without storage or without room in it the name of the window takes the note', quiet(async () => {
  for (const storage of [new Error('The operation is insecure.'), new Storage(10)]) {
    const b = new Browser(storage), name = { value: '' }; const p = (await b.tab(name)).begin().play(6); assert.equal(p.visit.leave('lost'), true); p.die(); assert.match(name.value, /^pamacs-visit\{/);
    const q = await b.tab(name); assert.deepEqual([q.last.back, q.last.thrift], [PLACE, 1]); assert.equal((await b.tab()).last.back, null, 'another tab knows nothing of it');
  }
}));

test('a browser without locks, a note that cannot be read, one of another version, a clock that was set back', quiet(async () => {
  const b = new Browser(new Storage(), false); (await b.tab()).begin().play(6).die(); assert.deepEqual((await b.tab()).last.back, PLACE);
  b.storage.setItem('pamacs-visit', '{oops'); assert.equal((await b.tab()).last.why, ''); b.storage.setItem('pamacs-visit', JSON.stringify({ v: 99, state: 'open', at: b.time, place: PLACE })); assert.equal((await b.tab()).last.why, '');
  assert.equal(judge({ v: 1, state: 'open', at: 2000, place: PLACE }, 1000).back, null); assert.equal(judge({ v: 1, state: 'broken', at: 1000, place: PLACE, thrift: 1 }, 2000).thrift, 1, 'less memory is no help against a fault of the game');
}));

test('the list of accidents does not grow for ever', async () => { const b = new Browser(); for (let i = 0; i < 9; i++) (await b.tab()).begin().play(400).die(); const { last } = await b.tab(); assert.equal(last.accidents.length, RULES.kept); assert.equal(last.total, 9); });

// ---- the place ----
const line = (n) => Array.from({ length: n }, (_, i) => [0, 0, -20 * (i + 1)]);
const task = (steps) => ({ id: 't1', district: 'V', title: 'Test', place: 'Test tér', fact: 'A fact.', start: [0, 0, 0, 0], par: 60, steps: steps.map((s) => ({ text: 'Do it.', ...s })) });
function world(steps) {
  const g = new Stage({ missions: [task(steps)], mode: 'title' }); g.ui.title = { back: null }; g.ui.travels = { busy: false }; g.cam = { pos: [0, 0, 0], yaw: 0, pitch: 0 }; g.clock = { day: 1, hour: 1, speed: 0 }; g.sky = { settled: 0, settle() { this.settled++; } }; g.explore = { flying: false, place(...a) { this.placed = a; } };
  Object.defineProperty(g.skate, 'stands', { get() { return this.p.state === 'ride'; } }); g.setMode = (m) => { g.mode = m; g.emit('mode', { mode: m }); }; return g;
}
const again = (note, steps) => { const g = world(steps); prepare(g, note); resume(g, note); g.frame(); return g; };

test('skating: place, direction, hour, day, weather and the step of the task are the same, on the same clock', () => {
  const steps = [{ kind: 'go', gates: line(3) }, { kind: 'go', gates: line(5) }], g = world(steps); g.setMode('play'); g.missions.start('t1', 1); g.missions.time = 44.4; g.skate.place(30, -12, 0.7, 5); Object.assign(g.clock, { day: 300, hour: 21.25, speed: 60 }); g.weather = 'rain';
  const note = JSON.parse(JSON.stringify(describe(g))); assert.deepEqual(note, { mode: 'play', hour: 21.25, day: 300, speed: 60, weather: 'rain', pos: [30, 5, -12], yaw: 0.7, task: { id: 't1', step: 1, time: 44.4 } });
  const n = again(note, steps), a = n.missions.active; assert.deepEqual(n.player.pos.map(Math.round), [30, 5, -12]); assert.ok(Math.abs(n.player.heading - 0.7) < 1e-9); assert.deepEqual([a.id, a.step], ['t1', 1]); assert.ok(Math.abs(n.missions.time - 44.4) < 0.1); assert.deepEqual([n.clock.day, n.weather, n.sky.settled], [300, 'rain', 1]);
});

test('a step with a clock or a rival begins where it began; without a task he only stands there; a task that is gone is no fault', quiet(() => {
  const steps = [{ kind: 'go', gates: line(3), time: 30, from: [9, 0, 9, 1] }], note = { mode: 'play', hour: 1, day: 1, speed: 0, weather: 'fair', pos: [50, 0, 50], yaw: 0, task: { id: 't1', step: 0, time: 12 } };
  let g = again(note, steps); assert.deepEqual(g.player.pos.map(Math.round), [9, 0, 9]); assert.equal(g.skate.held, true); g.wait(1); assert.equal(g.skate.held, false); assert.ok(g.missions.active.left > 27, 'its clock is full again');
  g = again({ ...note, task: null }, steps); assert.deepEqual(g.player.pos.map(Math.round), [50, 0, 50]); assert.equal(g.missions.active, null); g = again({ ...note, task: { id: 'x9', step: 3, time: 1 } }, steps); assert.equal(g.missions.active, null);
}));

test('walking and flying: a walker hangs in the air until his floor is there, also that of a bridge', () => {
  const note = { ...PLACE, pos: [10, 111.7, 20], yaw: 2, pitch: 0.1, fly: false }, g = world([]); prepare(g, note); assert.equal(g.mode, 'explore'); assert.equal(g.early, false); assert.deepEqual([g.cam.pos, g.cam.yaw, g.explore.flying], [[10, 111.7, 20], 2, true]);
  const quay = 100, deck = 110; let floor, city = false; g.solid = { ready: () => city, heightAt: (x, z, y) => { assert.equal(y, 111.7); return floor; } }; g.landmarks = { done: false };
  assert.equal(there(g, note), false); city = true; floor = quay; assert.equal(there(g, note), false, 'only the quay'); floor = deck; assert.equal(there(g, note), true); floor = quay; g.landmarks.done = true; assert.equal(there(g, note), true, 'there is no bridge any more');
  resume(g, note); assert.deepEqual(g.explore.placed, [10, 20, 2, 111.7]); assert.equal(g.cam.pitch, 0.1); assert.equal(there(g, { ...note, fly: true }), true);
});

test('at the title there is no place; on a journey and in the air the last note stays', () => {
  const g = world([]); assert.equal(describe(g), null); g.setMode('play'); g.missions.cancel(); assert.equal(describe(g).task, null); g.player.state = 'air'; assert.equal(describe(g), undefined); g.player.state = 'ride'; g.ui.travels.busy = true; assert.equal(describe(g), undefined);
});
