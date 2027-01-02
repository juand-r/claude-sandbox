// Plays tasks with the real skating, camera and collision data of the city, without a browser:   node tests/missions_play.mjs v1 i1 ...
// A robot holds the keys like a careful beginner in the simple mode.  Prints for each step what it took, and what went wrong.
// The enemy is the real one without its picture, the paint is the stand-in of missions_stage.mjs.  Regions that do not exist yet are named; their tasks are left out.
//   --reach v1 i1 ...    does not play, but looks whether every place of a task can be reached over the real ground, and how far it is
//   --all                all tasks
import { Game, keys, cityDir } from './skate_world.mjs';
import { gameData, Paint, Storage } from './missions_stage.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';
import { Score } from '../web/src/game/score.js';
import { Districts } from '../web/src/game/districts.js';
import { Missions } from '../web/src/game/missions.js';
import { Save } from '../web/src/core/save.js';
import { Touch } from '../web/src/game/enemy_touch.js';
import { Brain } from '../web/src/game/enemy_brain.js';
import { Streets } from '../web/src/game/enemy_streets.js';
import { parse } from '../web/src/core/container.js';
import { addLandmarks, Ways, LOW } from './missions_way.mjs';
import { Street } from './street_world.mjs';
import { Body } from '../web/src/game/skate_body.js';
import { Room } from '../web/src/game/skate_room.js';
import { surfaces } from '../web/src/game/skate_feel.js';
import fs from 'node:fs';
import zlib from 'node:zlib';

const TRAIL = 45;                                                  // metres that the robot looks ahead along the strokes of a race
const FAR = 40;                                                    // metres from the next white piece of a street from which he makes no tricks on the way
const LONGEST = 600, VERBOSE = !!process.env.VERBOSE;             // seconds until a task is given up
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), off = (p, q) => Math.hypot(p[0] - q[0], p[2] - q[2]);
globalThis.fetch = async (u) => new Response(JSON.stringify(gameData(u.match(/game\/(\w+)\.json/)[1])));
class Kept extends Save { constructor(g) { super(g, () => new Storage()); } }

function streets() {
  const name = 'web/data/enemy/streets.bin', here = new URL('../' + name, import.meta.url).pathname, file = fs.existsSync(here) ? here : '/home/user/claude-sandbox/explorations/budapest-skate/' + name;
  let b = fs.readFileSync(file); if (b[0] === 0x1f && b[1] === 0x8b) b = zlib.gunzipSync(b); return new Streets(parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)));
}
class Enemy {                                                      // game/enemy.js without what is drawn
  name = 'enemy';
  constructor(g) { this.brain = new Brain(g); g.groundHeight = (x, z) => g.solid.heightAt(x, z, 400) ?? g.player.pos[1]; }
  get active() { return this.brain.active; }
  get pos() { return this.brain.pos; }
  get colour() { return this.brain.colour; }
  get hem() { return this.brain.rig.hem; }
  get top() { return this.brain.active ? Math.max(0, this.brain.rig.tip.p[1] + 0.6) : 0; }
  init(g) {
    const { brain } = this; brain.streets = streets(); this.touch = new Touch(g, this);
    g.on('comboEnd', (c) => brain.combo(c)); g.on('trick', () => brain.trick(g.player.pos)); g.on('land', () => brain.land(g.player.pos)); for (const n of ['comboLost', 'bail']) g.on(n, () => brain.lost());
  }
  update(g, dt) { this.brain.update(dt); this.touch.update(dt); }
  call(where, options) { this.brain.call(where, options); }
  dismiss() { this.brain.dismiss(); }
  slippery(x, z) { return this.brain.slippery(x, z); }
}

// Where to steer: along a way that was found over the real ground.  m: the robot's memory {way, i, to, since}.
const PATIENT = 10;                                               // seconds without getting nearer after which he looks for another way
const LOST = 5, ROUND = 3;                                         // metres beside the way after which a new one is looked for; metres that a goal may move before the same
function clear(g, a, b, ways) {                                    // can he roll straight from a to b, without a wall or water between?
  const w = g.solid.world, hit = { n: [0, 0, 0], p: [0, 0, 0] }, l = off(a, b); if (l < 0.5) return true; const d = [(b[0] - a[0]) / l, 0, (b[2] - a[2]) / l];
  for (let s = 1; s < l - 2; s++) { const x = a[0] + d[0] * s, z = a[2] + d[2] * s; if (ways.tile(x, z) && ways.world.down(x, z, Math.max(a[1], b[1]) + 1.5, hit) && hit.surf === ways.water) return false; }
  for (const r of [-0.5, 0.5]) for (const h of [0.35, 1]) if (w.ray([a[0] - d[2] * r, a[1] + h, a[2] + d[0] * r], d, l, hit) && Math.abs(hit.n[1]) < 0.6) return false;
  return true;
}
function low(g) {                                                 // something upright right in front of him that he can jump over
  const p = g.player, w = g.solid.world, hit = { n: [0, 0, 0], p: [0, 0, 0] }, d = [Math.sin(p.heading), 0, -Math.cos(p.heading)], far = 0.7 + p.speed * 0.3, at = (h, l) => w.ray([p.pos[0], p.pos[1] + h, p.pos[2]], d, l, hit) && Math.abs(hit.n[1]) < 0.6;
  return p.speed > 2 && at(0.5, far) && !at(LOW + 0.2, far + 1.5);
}
function steer(g, to, m) {
  const p = g.player, turn = (q) => Math.atan2(q[0] - p.pos[0], p.pos[2] - q[2]); m.slow = 1;
  if (off(p.pos, to) < 25 && Math.abs(to[1] - p.pos[1]) < 1.5 && clear(g, p.pos, to, m.ways)) { m.way = null; return turn(to); }
  let i = -1; if (m.way && off(m.to, to) < ROUND + 0.1 * off(p.pos, to)) { let least = LOST; for (let k = Math.max(0, m.i - 4); k < Math.min(m.way.length, m.i + 30); k++) { const r = off(p.pos, m.way[k]); if (r < least) { least = r; i = k; } } }
  if (i < 0) { if (p.state !== 'ride' && m.way) return p.heading; const f = m.ways.find(p.pos, to); if (!f.done) m.blocked = f; m.way = f.way; m.to = [...to]; i = 0; }
  // Who gets no nearer for a while is held up by something that the search does not see (a gap that is too narrow for riding): the way through this place becomes dear, and he looks for another one.
  const rest = m.way.length - i; if (!m.goal || off(m.goal, to) > ROUND) { m.goal = [...to]; m.least = 1e9; } if (rest < m.least) { m.least = rest; m.good = g.time; }
  if (g.time > m.good + PATIENT) { m.ways.shun(m.way[Math.min(m.way.length - 1, i + 2)]); m.goal = m.way = null; return p.heading; }
  m.i = i; const W = m.way; let k = Math.min(W.length - 1, i + Math.round(3 + p.speed * 0.5)); while (k > i + 2 && !clear(g, p.pos, W[k], m.ways)) k--;
  const a = turn(W[k]), bend = Math.abs(wrap(a - p.heading)); if (bend > 0.8 && p.speed > 5) m.slow = 0.6; return a;          // slower round a corner
}

// The stick for a direction in the world.  The skating reads it from the way he goes, and from the camera as long as that looks elsewhere (steer() in game/skate.js).
function stick(g, want, far = 1) {
  const h = g.player.heading, cam = g.cam.yaw, a = Math.abs(wrap(h - cam)) > 1.2 ? wrap(want - cam) : Math.max(-1.8, Math.min(1.8, wrap(want - h))); return [Math.sin(a) * far, Math.cos(a) * far];
}

// Inside a circle: the free way that needs the least turning, and never out of the circle.
function roam(g, area) {
  const p = g.player, w = g.solid.world, o = [p.pos[0], p.pos[1] + 0.8, p.pos[2]], hit = { n: [0, 0, 0], p: [0, 0, 0] }; let best = -1e9, to = area;
  for (let k = -9; k <= 9; k++) {
    const a = p.heading + k * 0.35, d = [Math.sin(a), 0, -Math.cos(a)], free = w.ray(o, d, 20, hit) && Math.abs(hit.n[1]) < 0.6 ? hit.t : 20, q = [o[0] + d[0] * 12, area[1], o[2] + d[2] * 12];
    const v = free - Math.abs(k) * 0.8 - Math.max(0, off(q, area) - area[3] * 0.75) * 2; if (v > best) { best = v; to = q; }
  }
  return to;
}

function robot(g) {
  const m = { ways: new Ways(g), slow: 1 }; let step = null, jump = -9, trick = -9, n = 0, way = 0;
  return (input, t) => {
    const st = g.missions.step, p = g.player; if (!st || g.missions.pause > 0) { keys(input); return; } if (st !== step) { step = st; way = 0; }
    const d = st.d, b = {}; if (g.missions.low > 5 && p.state !== 'air') { keys(input, { reset: true }); return; }          // as the hint says
    let to = d.kind === 'find' ? d.at : st.target, tricks = false;          // who looks for a place finds it at once here
    if (d.kind === 'collect') to = st.marks.find((k) => k.on)?.pos ?? to;          // in their order along the way, not always the nearest: that one may lie behind a house
    if (d.kind === 'race' && st.path) { const [, s] = st.path.near(p.pos[0], p.pos[2]); if (s + TRAIL < st.path.length) to = st.path.at(s + TRAIL, []); }          // along the strokes on the street
    if (d.kind === 'tricks') { tricks = off(p.pos, st.area) < st.area[3] * 0.85; if (tricks) to = roam(g, st.area); const c = g.score.combo; if (c && (d.want.moves && new Set(c.moves).size >= st.total || d.want.points && c.points >= st.total)) tricks = false; }          // enough: land and roll
    if (d.kind === 'paint' || d.combo) tricks = d.kind !== 'paint' || off(p.pos, to) < FAR;            // far from the white street he goes back first: who jumps all the time never finds the way out of a side street
    if (d.kind === 'enemy') {                                       // past it with a trick, four metres beside it, and back again
      const q = st.target, r = off(p.pos, q), a = Math.atan2(q[0] - p.pos[0], p.pos[2] - q[2]), h = p.heading; tricks = r < 26;
      to = r > 14 || Math.cos(a - h) > 0 ? [q[0] + Math.cos(a) * 4, q[1], q[2] + Math.sin(a) * 4] : [p.pos[0] + Math.sin(h) * 15, p.pos[1], p.pos[2] - Math.cos(h) * 15];
    }
    if (d.kind === 'slide') {                                       // beside the line and along it, then a jump onto it
      const [r, l] = st.lines.map((q) => [q.near(p.pos[0], p.pos[2]), q]).sort((x, y) => x[0][0] - y[0][0])[0], at = Math.max(0, Math.min(l.length, r[1]));
      if (way === 0 || p.state === 'ride' && (way > 0 ? l.length - at : at) < 9) way = at < l.length / 2 ? 1 : -1;
      const on = [...l.at(Math.max(0, Math.min(l.length, at + 7 * way)))].slice(0, 3); to = on; b.grind = p.state !== 'ride';
      if (p.state === 'ride') {
        const q = l.at(at), yaw = q.yaw + (way < 0 ? Math.PI : 0), side = Math.sign((p.pos[0] - q[0]) * Math.cos(yaw) + (p.pos[2] - q[2]) * Math.sin(yaw)) || 1; to = [on[0] + Math.cos(yaw) * side * 0.9, on[1], on[2] + Math.sin(yaw) * side * 0.9];
        if (r[0] < 1.8 && p.speed > 3.5 && Math.abs(wrap(p.heading - yaw)) < 0.5 && t > jump + 1.2) jump = t;
      }
      if (t < jump + 0.2) b.jump = true; keys(input, { move: stick(g, steer(g, to, m)), ...b }); return;
    }
    if (tricks && p.state === 'ride' && p.speed > 4 && t > jump + 1.1) jump = t;
    if (p.state === 'ride' && t > jump + 1.1 && low(g)) jump = t;           // a gate or a low fence in front of him
    if (p.state === 'grind' && t > jump + 1.5) jump = t;           // off the edge again: it may lead away
    if (t < jump + 0.42) b.jump = true;
    if (p.state === 'air' && t > jump + 0.45 && t > trick + 0.5 && (tricks)) { trick = t; n++; } if (t < trick + 0.15) b[['trick', 'grab'][n % 2]] = true;
    if (d.speed && p.speed < d.speed + 1 || d.time || d.kind === 'race') b.sprint = true;
    if (tricks && p.state === 'air') { const k = n % 4; keys(input, { move: [[0, 1], [1, 0.3], [-1, 0.3], [0, -1]][k], ...b }); return; }
    const a = steer(g, to, m); keys(input, { move: stick(g, a, m.slow), ...b });
  };
}

const need = (d) => [...new Set([d.start, ...d.steps.flatMap((s) => [...(s.gates ?? []), ...(s.spots ?? []), ...(s.path ?? []), ...(s.rival?.path ?? []), ...(s.enemy ?? []), ...(s.lines ?? []).flat(), ...(s.area ? [s.area] : []), ...(s.at ? [s.at] : [])])].map((p) => `${Math.floor(p[0] / 1024)}_${Math.floor(-p[2] / 1024)}`))];
async function city(id) {                                          // the game with all regions of a task, or null
  const g = new Game([Kept, Edges, Street, Skate, Chase, Paint, Enemy, Score, Districts, Missions]); g.clock = { day: 172, hour: 15, speed: 0 }; g.ui = { say() {}, open() {} };
  const d = gameData('missions').find((m) => m.id === id), list = need(d), missing = list.filter((k) => !fs.existsSync(`${cityDir()}/r_${k}.bin`)); if (missing.length) { console.log(`${id}: no region ${missing}`); return null; }
  await g.load(list.map((k) => k.split('_').map(Number))); addLandmarks(g, g.solid.world); await g.init(); return { g, d };
}

// Every place of a task in its order: a way from the last one, its length, and where the ground lies higher or lower than the map says
async function reach(id) {
  const c = await city(id); if (!c) return; const { g, d } = c, ways = new Ways(g), out = []; let at = d.start, sum = 0;
  const go = (what, q, r = 2) => {
    const f = ways.find(at, q, r), end = f.way.at(-1); sum += f.length; if (!f.done) { out.push(`${what} at ${q.slice(0, 3).map(Math.round)} NOT REACHED from ${at.slice(0, 3).map(Math.round)}: ${off(end, q).toFixed(0)} m away at ${end.map(Math.round)}`); return; }
    if (Math.abs(end[1] - q[1]) > 1.5) out.push(`${what} at ${q.slice(0, 3).map(Math.round)}: ground ${(end[1] - q[1]).toFixed(1)} m beside the map`); if (f.length > 60 + 2.5 * off(at, q)) out.push(`${what}: a detour, ${f.length.toFixed(0)} m for ${off(at, q).toFixed(0)}`); at = end;
  };
  const body = new Body(ways.world), here = new Room(body, surfaces(g.city.index)), room = (what, q) => {          // a mark in a bench or a bus stop looks foolish, and he cannot begin there
    ways.tile(q[0], q[2]); if (!body.under(q[0], q[2], q[1] + 1.5)) return; const at = [q[0], body.ground.y, q[2]]; if (here.stands(...at)) return; here.arrived(at); const f = here.look(at, 0);
    out.push(`${what} at ${q.slice(0, 3).map(Math.round)}: in a thing of the street, free ground ${f ? off(f, q).toFixed(1) + ' m away' : 'not near'}`);
  };
  const hit = { n: [0, 0, 0], p: [0, 0, 0] }, wet = (q) => ways.tile(q[0], q[2]) && ways.world.down(q[0], q[2], q[1] + 1.5, hit) && hit.surf === ways.water;
  d.steps.forEach((s, i) => { for (const what of ['gates', 'spots', 'path']) (s[what] ?? []).forEach((q, k) => { if (wet(q)) out.push(`step ${i + 1} ${s.kind}, ${what} ${k + 1} at ${q.slice(0, 3).map(Math.round)}: in the water`); }); });
  room('start', at); go('start', at, 3);
  d.steps.forEach((s, i) => { const n = `step ${i + 1} ${s.kind}`; (s.gates ?? []).forEach((q, k) => { room(`${n}, gate ${k + 1}`, q); go(`${n}, gate ${k + 1}`, q, 3); }); (s.spots ?? []).forEach((q, k) => { room(`${n}, blot ${k + 1}`, q); go(`${n}, blot ${k + 1}`, q); }); if (s.area) go(`${n}, middle`, s.area, 8); if (s.goal) go(`${n}, goal`, s.goal, 3); if (s.at) go(`${n}, place`, s.at, 3); (s.lines ?? []).forEach((l) => { go(`${n}, line`, l[0], 3.5); go(`${n}, line's end`, l.at(-1), 3.5); }); if (s.kind === 'paint') { const l = s.path; for (let k = 0; k < l.length; k += 3) go(`${n}, street`, l[k], 3); } });
  console.log(`${id}: ${out.length ? out.length + ' notes' : 'all places reached'}, ${sum.toFixed(0)} m${out.map((t) => '\n   ' + t).join('')}`);
}

async function play(id) {
  const c = await city(id); if (!c) return; const { g, d } = c; g.missions.travel(id); for (let i = 0; i < 900 && (g.skate.waiting || !g.solid.done); i++) g.frame(0);
  if (!g.missions.active) g.missions.start(id);
  const t0 = g.time, r = robot(g), trail = [], steps = []; let step = -1, from = 0, fails = 0, falls = 0, last = null, stuck = 0, spot = null; g.on('bail', () => falls++); g.on('mission', (e) => { if (e.what === 'failed') fails++; });
  g.input.script((i) => r(i, g.time - t0, g));
  while (!g.missions.last && g.time - t0 < LONGEST) {
    g.frame(1 / 60); const a = g.missions.active, t = g.time - t0; if (!a) break; if (a.step !== step) { if (step >= 0) steps.push(`${last} ${(t - from).toFixed(0)} s`); step = a.step; from = t; last = a.kind; }
    if (!spot || off(g.player.pos, spot) > 3) { spot = [...g.player.pos]; stuck = t; } else if (t - stuck > 20) break;
    if (VERBOSE && Math.floor(t) !== Math.floor(t - 1 / 60)) console.log(t.toFixed(0), a.kind, a.count + '/' + a.total, g.player.state, g.player.speed.toFixed(1), g.player.pos.map((x) => x.toFixed(1)).join(' '), 'to', a.target?.map((x) => x.toFixed(0)).join(' '), a.hint, g.score.combo ? `${g.score.combo.points} x${g.score.combo.mult} ${g.score.combo.moves}` : '');
  }
  const t = g.time - t0, done = !!g.missions.last; if (done) steps.push(`${last} ${(t - from).toFixed(0)} s`); const first = g.paint.splats.length;
  const land = g.log.find((e) => e.msg === 'land' && !e.hop), a = g.missions.active, moves = [...new Set(g.log.filter((e) => e.msg === 'trick').map((e) => e.name))];
  console.log(`${id}: ${done ? 'done' : `STOPPED in step ${a?.step} (${a?.kind} ${a?.count}/${a?.total}) at ${g.player.pos.map(Math.round)}, target ${a?.target?.map(Math.round)}, ${g.player.state}`} after ${t.toFixed(0)} s, par ${d.par}; ${steps.join(', ')}; failed ${fails}, fell ${falls}, points ${g.score.points}, first landing ${land ? (land.at - t0).toFixed(1) + ' s' : 'none'}, moves: ${moves.join(' ')}`);
}

const args = process.argv.slice(2), ids = args.includes('--all') ? gameData('missions').map((m) => m.id) : args.filter((a) => !a.startsWith('--'));
for (const id of ids) await (args.includes('--reach') ? reach(id) : play(id));
