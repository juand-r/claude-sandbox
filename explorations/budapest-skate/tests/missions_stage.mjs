// A stage for the tests of the rules: small stand-ins for the parts that other people build, which keep to docs/ENGINE.md, and a player
// who can be told what to do.  The rules themselves (score, districts, missions, save) are the real ones.
import { existsSync, readFileSync } from 'node:fs';
import { Score } from '../web/src/game/score.js';
import { Districts } from '../web/src/game/districts.js';
import { Missions } from '../web/src/game/missions.js';
import { End, LAST } from '../web/src/game/mission_end.js';
import { MissionMarks } from '../web/src/game/mission_marks.js';
import { Save } from '../web/src/core/save.js';

// The files are not in git; they are looked for where tools/serve.mjs looks for them.
export function gameData(name) {
  const here = new URL('../web/data/game/', import.meta.url).pathname, main = here.replace(/\/\.claude\/worktrees\/[^/]+/, '');
  for (const d of [process.env.DATA_DIR && process.env.DATA_DIR + '/game/', here, main]) if (d && existsSync(d + name + '.json')) return JSON.parse(readFileSync(d + name + '.json', 'utf8'));
  throw new Error(`data/game/${name}.json is missing: run pipeline/pack_game.py`);
}

export class Storage {                                             // like localStorage; `room` in characters
  constructor(room = 5e6) { this.map = new Map(); this.room = room; }
  get length() { return this.map.size; }
  key(i) { return [...this.map.keys()][i] ?? null; }
  getItem(k) { return this.map.get(k) ?? null; }
  setItem(k, v) { v = String(v); let n = v.length; for (const [a, b] of this.map) if (a !== k) n += b.length; if (n > this.room) throw new Error('QuotaExceededError'); this.map.set(k, v); }
  removeItem(k) { this.map.delete(k); }
}

const CELL = 4;                                                    // the paint, in squares of 4 m
export class Paint {
  name = 'paint';
  constructor() { this.cells = new Set(); this.splats = []; this.waves = []; this.area = 0; this.stored = null; }
  key(i, j) { return i * 100003 + j; }
  round(x, z, r, fn) { for (let i = Math.floor((x - r) / CELL); i <= (x + r) / CELL; i++) for (let j = Math.floor((z - r) / CELL); j <= (z + r) / CELL; j++) if (Math.hypot((i + 0.5) * CELL - x, (j + 0.5) * CELL - z) < Math.max(r, CELL * 0.75)) fn(this.key(i, j)); }
  splat(x, z, r) { if (![x, z, r].every(Number.isFinite)) throw new Error('paint: bad splat'); this.splats.push([x, z, r]); this.round(x, z, r, (k) => this.cells.add(k)); this.area = this.cells.size * CELL * CELL; }
  erase(x, z, r) { this.round(x, z, r, (k) => this.cells.delete(k)); this.area = this.cells.size * CELL * CELL; }
  at(x, z) { return this.cells.has(this.key(Math.floor(x / CELL), Math.floor(z / CELL))) ? 1 : 0; }
  wave(inside, x, z, speed) { this.waves.push({ inside, x, z, speed }); }
  reset() { this.cells.clear(); this.area = 0; }
  save() { this.stored = new Set(this.cells); return true; }
  load() { if (this.stored) this.cells = new Set(this.stored); }
}

export class Enemy {
  name = 'enemy';
  constructor(g) { this.g = g; this.active = false; this.pos = null; this.colour = 0; this.calls = 0; }
  call(path) { if (!(path?.length >= 2)) throw new Error('enemy: no path'); this.active = true; this.path = path; this.pos = [...path[0]]; this.colour = 0; this.calls++; this.g.emit('enemy', { pos: this.pos, what: 'coming' }); }
  hit(c) { if (!this.active) return; this.colour += c; this.g.emit('enemy', { pos: this.pos, what: 'hit' }); if (this.colour >= 1) this.leave('turned'); }
  leave(what) { if (what === 'turned') this.g.emit('enemy', { pos: this.pos, what }); this.active = false; this.g.emit('enemy', { pos: this.pos, what: 'gone' }); }
  dismiss() { if (this.active) this.leave('gone'); }
}

// The player.  say(fn) gives it a mind: fn(player, dt) is asked in every frame and calls go(), hop(), slide() ...
class Skate {
  name = 'skate';
  constructor(g) { this.g = g; this.simple = false; this.held = false; this.mind = null; this.top = 9; this.floor = () => 0; g.player = this.p = { pos: [0, 0, 0], vel: [0, 0, 0], heading: 0, facing: 0, state: 'ride', glide: 0, airTime: 0, height: 0, grind: null, trick: null }; this.edges = new Map(); this.speed = 0; this.air = 0; this.placed = 0; }
  place(x, z, yaw = 0, y = this.g.solid.heightAt(x, z)) { if (![x, z, yaw, y].every(Number.isFinite)) throw new Error('place: bad numbers'); this.level = undefined; Object.assign(this.p, { pos: [x, y, z], vel: [0, 0, 0], heading: yaw, state: 'ride' }); this.speed = 0; this.air = 0; this.placed++; }
  hold(on) { this.held = on; }
  // ---- what a mind may do ----
  go(q, dt, top = this.top) {                                      // skate towards a place, with the numbers of the movement table
    const p = this.p, dx = q[0] - p.pos[0], dz = q[q.length - 1] - p.pos[2], want = Math.atan2(dx, -dz), turn = 16.7 / Math.max(this.speed, 3) * dt; let d = want - p.heading; d = Math.atan2(Math.sin(d), Math.cos(d));
    p.heading += Math.max(-turn, Math.min(turn, d)); const v = Math.abs(d) > 0.9 ? Math.min(top, 5) : top; this.speed += Math.max(-9 * dt, Math.min(4 * dt, v - this.speed)); if (q.length === 3) this.level = q[1];
  }
  hop(tricks = [], clean = 1, height = 0) { if (this.p.state === 'air') return; this.p.state = 'air'; this.air = 0.9; this.tricks = tricks; this.clean = clean; this.drop = height; this.g.emit('jump', { power: 0.6 }); }
  move(name, base = 100, group = 'grab') { this.g.emit('trick', { name, group, base }); }
  slide(on, name = 'Fifty', base = 100) { if (on && this.p.state !== 'grind') { this.p.state = 'grind'; this.along = 0; this.g.emit('grindStart', { kind: name, surf: 0 }); } else if (!on && this.p.state === 'grind') { this.p.state = 'ride'; this.g.emit('trick', { name, group: 'grind', base }); this.g.emit('grindEnd', { along: this.along }); } }
  fall() { this.p.state = 'bail'; this.speed = 0; this.g.emit('bail', { speed: 9, why: 'test' }); this.air = 1; }
  update(g, dt) {
    const p = this.p; if (this.held) this.speed = 0; else if (this.mind) this.mind(this, dt); else this.speed = Math.max(0, this.speed - 3 * dt);
    p.vel = [Math.sin(p.heading) * this.speed, 0, -Math.cos(p.heading) * this.speed];
    p.pos = [p.pos[0] + p.vel[0] * dt, this.level ?? p.pos[1], p.pos[2] + p.vel[2] * dt];
    if (p.state === 'grind') this.along += this.speed * dt;
    if (this.air > 0 && (this.air -= dt) <= 0) {
      if (p.state === 'bail') { p.state = 'ride'; return; }
      p.state = 'ride'; for (const t of this.tricks) this.move(...[t].flat()); this.g.emit('land', { speed: this.speed, impact: 4.5 + this.drop * 0.6, height: 1.6 + this.drop, clean: this.clean, surf: 0, hop: false });
    }
  }
}

export class Stage {
  constructor({ storage = new Storage(), districts, respect = [], missions = [], mode = 'play', ground = () => 0 } = {}) {
    this.handlers = {}; this.log = []; this.said = []; this.shots = []; this.mode = mode; this.time = 0; this.storage = storage; this.clock = { day: 172, hour: 15.5, speed: 0 }; this.input = { device: 'keyboard' }; this.solid = { heightAt: ground }; this.cam = { pos: [0, 2, 0] };
    const all = [(g) => new Save(g, () => { if (storage instanceof Error) throw storage; return storage; }), (g) => new Skate(g), (g) => new Paint(g), (g) => new Enemy(g), (g) => new Score(g), (g) => new Districts(g), (g) => new Missions(g), (g) => new MissionMarks(g), ...(missions.some((m) => m.id === LAST) ? [(g) => new End(g)] : [])];
    this.edges = { lists: new Map(), add(k, l) { this.lists.set(k, l); }, remove(k) { this.lists.delete(k); } };
    this.chase = { shot: (s) => { this.shots.push(s); return { then: (fn) => { this.key = fn; } }; } };          // key(): the player ends the picture
    this.ui = { screen: 'play', say: (t, s) => { if (typeof t !== 'string' || /undefined|NaN|\{/.test(t)) throw new Error('ui.say: ' + t); this.said.push(t); }, open: (n) => this.said.push('open ' + n) };
    this.features = all.map((f) => { const x = f(this); this[x.name] = x; return x; });
    this.score.init(this); this.districts.setup(districts ?? [square('V', 0, 0, 500, missions.map((m) => m.id))], respect); this.missions.setup(missions); this.districts.restore(); this.save.init(this);
  }
  on(name, fn) { (this.handlers[name] ??= []).push(fn); }
  emit(name, data = {}) { this.log.push([name, data]); for (const fn of this.handlers[name] ?? []) fn(data); }
  frame(dt = 1 / 60) { this.time += dt; this.clock.hour += dt * this.clock.speed / 3600; this.cam.pos = this.player.pos; for (const f of this.features) f.update?.(this, dt); }
  // Runs until `end` is true.  -> seconds; an error when it takes longer than `most`
  run(mind, end, most = 30, dt = 1 / 60) { this.skate.mind = mind; let t = 0; while (!end(this)) { if ((t += dt) > most) throw new Error(`not reached in ${most} s`); this.frame(dt); } this.skate.mind = null; return t; }
  wait(s, mind = null) { let t = 0; return this.run(mind, () => (t += 1 / 60) > s, s + 1); }
  heard(name, what) { return this.log.filter(([n, d]) => n === name && (what === undefined || d.what === what)).map(([, d]) => d); }
}

// A square district around (x, z) with `half` metres to each side
export const square = (roman, x, z, half, tasks) => ({ roman, name: roman, color: '#888888', rings: [[[x - half, z - half], [x + half, z - half], [x + half, z + half], [x - half, z + half]]], center: [x, z], area: half * half * 4e-6, tasks, view: { from: [x, 200, z + 200], look: [x, 20, z] } });
