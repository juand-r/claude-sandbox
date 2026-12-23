// Plays tasks with the real skating, camera and collision data of the city, without a browser:   node tests/missions_play.mjs v1 i1 ...
// A robot holds the keys like a careful beginner in the simple mode.  Prints for each step what it took, and what went wrong.
// The enemy is the real one without its picture, the paint is the stand-in of missions_stage.mjs.  Regions that do not exist yet are named; their tasks are left out.
import { Game, keys, cityDir } from './skate_world.mjs';
import { gameData, Paint, Storage } from './missions_stage.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';
import { Score } from '../web/src/game/score.js';
import { Districts } from '../web/src/game/districts.js';
import { Missions } from '../web/src/game/missions.js';
import { Save } from '../web/src/core/save.js';
import { Brain } from '../web/src/game/enemy_brain.js';
import { Streets } from '../web/src/game/enemy_streets.js';
import { parse } from '../web/src/core/container.js';
import fs from 'node:fs';
import zlib from 'node:zlib';

const LONGEST = 420, VERBOSE = !!process.env.VERBOSE;             // seconds until a task is given up
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), off = (p, q) => Math.hypot(p[0] - q[0], p[2] - q[2]);
globalThis.fetch = async (u) => ({ ok: true, json: async () => gameData(u.match(/game\/(\w+)\.json/)[1]) });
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
  init(g) { this.brain.streets = streets(); g.on('comboEnd', (c) => this.brain.combo(c)); for (const n of ['trick', 'land']) g.on(n, () => this.brain.trickNear(g.player.pos)); }
  update(g, dt) { this.brain.update(dt); }
  call(where, options) { this.brain.call(where, options); }
  dismiss() { this.brain.dismiss(); }
  slippery(x, z) { return this.brain.slippery(x, z); }
}

// Where to steer: towards the target; round whatever stands in the way, and always by the same side until the straight way is free.  m.side: the robot's memory.
function steer(g, to, m) {
  const p = g.player, w = g.solid.world, hit = { n: [0, 0, 0], p: [0, 0, 0] }, want = Math.atan2(to[0] - p.pos[0], p.pos[2] - to[2]), near = Math.min(off(p.pos, to), 14);
  const free = (a, far) => { const x = Math.sin(a), z = -Math.cos(a); let t = far; for (const r of [-0.4, 0.4]) if (w.ray([p.pos[0] - z * r, p.pos[1] + 0.8, p.pos[2] + x * r], [x, 0, z], far, hit) && Math.abs(hit.n[1]) < 0.6) t = Math.min(t, hit.t); return t; };
  if (free(want, near) > near - 0.5) { m.side = 0; return want; }
  for (let k = 1; k <= 14; k++) for (const s of m.side ? [m.side] : [1, -1]) if (free(want + s * k * 0.2, 9) > 8.5) { m.side = s; return want + s * k * 0.2; }
  return want;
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
  const m = { side: 0 }; let step = null, s = 0, jump = -9, trick = -9, n = 0, way = 0;
  return (input, t) => {
    const st = g.missions.step, p = g.player; if (!st || g.missions.pause > 0) { keys(input); return; } if (st !== step) { step = st; s = 0; way = 0; }
    const d = st.d, b = {}; let to = st.target, tricks = false, slow = 1;
    if (st.path && ['go', 'race', 'paint'].includes(d.kind)) {      // along the way, a little ahead; back to a gate that was missed
      let least = 1e9, at = s; for (let q = Math.max(0, s - 10); q <= Math.min(st.path.length, s + 30); q++) { const r = off(p.pos, st.path.at(q)); if (r < least) { least = r; at = q; } } s = at;
      if (d.kind !== 'paint' && !(st.along?.[st.count] < s - 8) && s < st.path.length - 3) to = [...st.path.at(Math.min(st.path.length, s + 4 + p.speed * 0.5))].slice(0, 3);
    }
    if (d.kind === 'tricks') { tricks = off(p.pos, st.area) < st.area[3] * 0.85; if (tricks) to = roam(g, st.area); }
    if (d.kind === 'paint' || d.combo) tricks = true;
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
      if (t < jump + 0.2) b.jump = true; const a = wrap(steer(g, to, m) - g.cam.yaw); keys(input, { move: [Math.sin(a), Math.cos(a)], ...b }); return;
    }
    if (tricks && p.state === 'ride' && p.speed > 4 && t > jump + 1.1) jump = t;
    if (t < jump + 0.42) b.jump = true;
    if (p.state === 'air' && t > jump + 0.45 && t > trick + 0.5 && (tricks)) { trick = t; n++; } if (t < trick + 0.15) b[['trick', 'grab'][n % 2]] = true;
    if (d.speed && p.speed < d.speed + 1 || d.kind === 'race') b.sprint = true;
    const a = wrap(steer(g, to, m) - g.cam.yaw); if (tricks && p.state === 'air') { const k = n % 4; keys(input, { move: [[0, 1], [1, 0.3], [-1, 0.3], [0, -1]][k], ...b }); return; }
    keys(input, { move: [Math.sin(a) * slow, Math.cos(a) * slow], ...b });
  };
}

async function play(id) {
  const g = new Game([Kept, Edges, Skate, Chase, Paint, Enemy, Score, Districts, Missions]); g.clock = { day: 172, hour: 15, speed: 0 }; const said = []; g.ui = { say: (t) => said.push(t), open() {} };
  const d = gameData('missions').find((m) => m.id === id), pts = [d.start, ...d.steps.flatMap((s) => [...(s.gates ?? []), ...(s.spots ?? []), ...(s.path ?? []), ...(s.rival?.path ?? []), ...(s.enemy ?? []), ...(s.lines ?? []).flat(), ...(s.area ? [s.area] : []), ...(s.at ? [s.at] : [])])];
  const need = [...new Set(pts.map((p) => `${Math.floor(p[0] / 1024)}_${Math.floor(-p[2] / 1024)}`))], missing = need.filter((k) => !fs.existsSync(`${cityDir()}/r_${k}.bin`)); if (missing.length) { console.log(`${id}: no region ${missing}`); return; }
  await g.load(need.map((k) => k.split('_').map(Number))); await g.init(); g.skate.ready?.(g); g.missions.travel(id); for (let i = 0; i < 900 && (g.skate.waiting || !g.solid.done); i++) g.frame(0);
  if (!g.missions.active) g.missions.start(id);
  const t0 = g.time, r = robot(g), steps = []; let step = -1, from = 0, fails = 0, falls = 0, last = null, stuck = 0, spot = null; g.on('bail', () => falls++); g.on('mission', (e) => { if (e.what === 'failed') fails++; });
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

for (const id of process.argv.slice(2)) await play(id);
