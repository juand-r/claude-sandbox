// A small world for the tests of the enemy: flat ground, one or two streets between house fronts, a paint map, and scripted skaters.
// Everything here keeps to the agreement in docs/ENGINE.md (g.player, messages, g.paint, g.edges, g.chase, g.ui).
import { Brain } from '../web/src/game/enemy_brain.js';
import { Streets } from '../web/src/game/enemy_streets.js';
import { Shown } from '../web/src/game/enemy_rig.js';

// Streets from lists of [x, z] points: {points, left, right, name}; widths in metres.
export function streets(list) {
  const p = [], l = [], r = [], e = [], names = [...new Set(list.map((s) => s.name).filter(Boolean))].sort();
  for (const s of list) { for (const [x, z] of s.points) { p.push(x * 2, z * 2); l.push(s.left * 2); r.push(s.right * 2); } e.push(s.points.length + 256 * (s.walkers ? 1 : 0), s.name ? names.indexOf(s.name) + 1 : 0); }
  return new Streets({ meta: { names, reach: 18 }, arrays: { p: new Int16Array(p), w: new Uint8Array([...l, ...r]), e: new Uint16Array(e) } });
}

class Paint {                                                      // cells of 1 m, as in the game: at() is above 0.5 where there is colour
  constructor() { this.on = new Set(); this.erased = []; this.painted = []; }
  disc(x, z, r, fn) { for (let j = Math.floor(z - r); j <= z + r; j++) for (let i = Math.floor(x - r); i <= x + r; i++) if ((i + 0.5 - x) ** 2 + (j + 0.5 - z) ** 2 < r * r) fn(i + ',' + j); }
  splat(x, z, r) { if (!Number.isFinite(x + z + r) || !(r > 0)) throw new Error('bad splat'); this.painted.push([x, z, r]); this.disc(x, z, r, (k) => this.on.add(k)); }
  erase(x, z, r) { if (!Number.isFinite(x + z + r) || !(r > 0)) throw new Error('bad splat'); this.erased.push([x, z, r]); this.disc(x, z, r, (k) => this.on.delete(k)); }
  at(x, z) { return this.on.has(Math.floor(x) + ',' + Math.floor(z)) ? 1 : 0; }
}

export class Stage {
  constructor({ list = [{ points: [[0, 0], [0, -200]], left: 8, right: 8, name: 'Dob utca' }], seed = 1, mode = 'play', paint = true } = {}) {
    this.listeners = {}; this.heard = []; this.said = []; this.shots = []; this.lines = new Map(); this.mode = mode; this.time = 0;
    this.ui = { say: (t) => this.said.push(t) }; this.chase = { shot: (s) => this.shots.push(s), kick() {} };
    this.edges = { add: (k, l) => this.lines.set(k, l), remove: (k) => this.lines.delete(k) }; this.paint = new Paint();
    this.player = { pos: [0, 0, 0], vel: [0, 0, 0], heading: 0, facing: 0, up: [0, 1, 0], state: 'ride', airTime: 0, height: 0 };
    this.brain = this.enemy = new Brain(this, { seed }); this.brain.streets = streets(list);
    this.on('knock', (k) => this.skater?.knocked?.(k)); this.on('comboEnd', (c) => this.brain.combo(c)); this.on('trick', () => this.brain.trick(this.player.pos)); this.on('land', () => this.brain.land(this.player.pos)); for (const n of ['comboLost', 'bail']) this.on(n, () => this.brain.lost());
    if (paint) for (const s of list) for (let i = 1; i < s.points.length; i++) { const [a, b] = [s.points[i - 1], s.points[i]], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 4); for (let k = 0; k <= n; k++) this.paint.splat(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, 11); }
    this.paint.painted.length = 0;
  }
  on(name, fn) { (this.listeners[name] ??= []).push(fn); }
  emit(name, data = {}) { this.heard.push([name, data, this.time]); for (const fn of this.listeners[name] ?? []) fn(data); }
  groundHeight() { return 100; }
  count(name, what) { return this.heard.filter(([n, d]) => n === name && (!what || d.what === what)).length; }

  // Runs until `done` or the end of the time.  Returns the seconds that have passed.
  // The numbers for his picture are asked for after every step, as enemy.js does it.
  draw() { const { brain } = this; if (!brain.here) { this.fresh = true; return; } (this.shown ??= new Shown()).take(brain.rig, this.fresh ?? true); this.fresh = false; }
  run(seconds, { skater = null, dt = 1 / 60, done = () => false, each = null } = {}) {
    this.skater = skater; if (skater) skater.g = this; let t = 0;
    while (t < seconds && !done(this)) { const h = typeof dt === 'function' ? dt(t) : dt; t += h; this.time += h; skater?.update(h); this.brain.update(h); this.draw(); each?.(this, h); }
    return t;
  }
}

// Skates up and down past the enemy and lands a small trick now and then.  Nothing clever: a child could do it.
export class Skater {
  constructor({ speed = 7, every = 4.5, size = 0.16, reach = 16, side = 3, jumpWaves = false, start = [0, 0], wait = 1 } = {}) { Object.assign(this, { speed, every, size, reach, side, jumpWaves, at: start, way: -1, wait, down: 0, air: 0, combo: 0, falls: 0 }); }
  knocked(k) { if (!k.hard) return; this.falls++; this.down = 2.2; this.air = 0; this.combo = 0; }        // a fall costs the combo and two seconds
  update(dt) {
    const g = this.g, p = g.player, e = g.brain, before = [...p.pos];
    if (this.down > 0) { this.down -= dt; p.state = this.down > 0 ? 'bail' : 'ride'; p.vel = [0, 0, 0]; p.pos[1] = 100; return; }
    let [x, z] = this.at; if (e.active && e.pos) { if (z < e.pos[2] - this.reach) this.way = 1; else if (z > e.pos[2] + this.reach) this.way = -1; }
    z += this.way * this.speed * dt; x += ((e.active && e.pos ? e.pos[0] + (e.pos[0] > 0 ? -this.side - 2 : this.side + 2) : 0) - x) * Math.min(1, dt * 1.5); this.at = [x, z];
    // a hop of 0.9 s, 1.3 m high; the combo ends 2.4 s after the landing
    if ((this.wait -= dt) <= 0 && this.air <= 0) { this.air = 0.9; this.wait = this.every; }
    const w = e.wave; if (this.jumpWaves && w && this.air <= 0) { const q = e.path.locate(x, z, e.s, 60), gap = (q.s - w.s) * w.way; if (gap > 0 && gap < 5.5) this.air = 0.9; }
    let y = 0; if (this.air > 0) { this.air -= dt; const u = 1 - Math.max(0, this.air) / 0.9; y = 1.3 * 4 * u * (1 - u); if (this.air <= 0) { this.combo = 2.4; g.player.pos = [x, 100, z]; g.emit('trick', { name: 'mute', group: 'grab', base: 100 }); g.emit('land', { clean: 1 }); } }
    p.pos = [x, 100 + y, z]; p.vel = [(x - before[0]) / dt, 0, (z - before[2]) / dt]; p.state = y > 0 ? 'air' : 'ride'; p.height = y; p.heading = p.facing = this.way < 0 ? 0 : Math.PI;
    if (this.combo > 0 && (this.combo -= dt) <= 0) g.emit('comboEnd', { points: 200, count: 1, size: this.size, clean: 1, pos: [...p.pos] });
  }
}
