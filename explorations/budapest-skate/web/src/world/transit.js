// Trams, buses, trolleybuses, suburban trains, the cogwheel railway, the funicular and the Children's Railway on their real lines, at the minutes of a normal weekday.
//
//   transit_worker.js   finds in the timetable who is near, and sends each vehicle's next legs and their paths
//   transit_run.js      moves one vehicle and puts its bodies on the path
//   transit_draw.js     draws all bodies; transit_signs.js line numbers and destinations
//   here                who is near, the clock, what stands in the way, doors and bells, lamps, solid boxes for the skater
//
// The clock runs in seconds of real time from the hour of the game.  While the hour of the game stands still (g.clock.speed = 0) the vehicles go on; when somebody turns the hour,
// everything is put to its new place.
//
//   g.transit.list      Vehicle objects near the camera (line, head: numbers in g.transit.lines, g.transit.heads)
//   g.movers            solid boxes that move, see docs/VEHICLES.md; also filled by other parts
import { DATA } from './city.js';
import { Vehicle, Way, BACKWARDS } from './transit_run.js';
import { Fleet } from './transit_draw.js';
import { Signs } from './transit_signs.js';

const REACH = 1500, KEEP = 1650, ASK = 1.0, MOVED = 60;            // metres from the camera; seconds and metres between two questions to the worker
const DAY = 86400, DRIFT = 2700, JUMP = 90;                        // seconds: so far the clock may run away from the hour of the game when that is sped up; so much the hour must change at once to count as turned
const SOLID = 100, HEARD = 130, LOOK = 60;                         // metres: solid boxes, sounds, how far ahead a driver looks for the player
const BELL = 1.7;                                                  // seconds between two rings
const BEAMS = 6, BEAM = { reach: 42, cone: 27, even: 12, lumen: 24000, high: 1.2, down: 0.03 };      // headlights that light the road, computed: about 40 lux at 5 m and 14 at 12 m
const SOUND = { tram: 'tram', trolley: 'trolley', bus: 'bus', hev: 'hev', cog: 'train', children: 'train', funicular: 'funicular' };

const wrap = (t) => ((t % DAY) + DAY) % DAY, apart = (a, b) => { const d = wrap(a - b); return d > DAY / 2 ? d - DAY : d; };

export class Transit {
  name = 'transit'; late = true; done = false;                      // late: not in the picture of the title

  constructor(g) {
    this.g = g; g.movers ??= []; this.list = []; this.known = new Map(); this.ways = new Map(); this.arrived = []; this.clock = null; this.hour = null; this.asked = null; this.answered = null; this.id = 0; this.wait = 0;
    this.fleet = new Fleet(g); this.signs = new Signs(g); this.beams = []; this.turn = 0; this.cost = 0;
  }

  init() {                                                         // does not wait for its files: the city need not wait for its trams
    this.fleet.init(); this.signs.init(); this.fleet.load();
    this.worker = new Worker(new URL('./transit_worker.js', import.meta.url), { type: 'module' });
    this.worker.onerror = (e) => { throw new Error('Worker for the public transport: ' + e.message); };
    this.worker.onmessage = ({ data }) => {
      if (data.what === 'error') throw new Error('Public transport: ' + data.error);
      if (data.what === 'ready') { Object.assign(this, { types: data.types, lines: data.lines, heads: data.heads, units: data.units }); return; }
      this.arrived.push(data);
    };
    this.worker.postMessage({ what: 'start', url: new URL(DATA + 'transit.bin', document.baseURI).href });
  }

  update(g, dt) {
    if (!this.types || !this.fleet.ready) return;
    const t0 = performance.now();
    this.time(g, dt); for (const d of this.arrived.splice(0)) this.answer(d);
    const p = g.cam.pos; this.wait -= dt;
    if (!this.asked && (!this.answered || this.wait <= 0 || Math.hypot(p[0] - this.answered.x, p[2] - this.answered.z) > MOVED)) this.ask(p);
    this.move(g, dt); this.meet(g, dt); this.sound(g); this.fleet.fill(this.list, g); this.signs.fill(this.list, this, g); this.shine(g);
    this.done = !this.turning && !!this.answered && Math.abs(apart(this.answered.clock, this.clock)) < 5 && Math.hypot(p[0] - this.answered.x, p[2] - this.answered.z) < MOVED * 2 && this.fleet.done && this.signs.done;
    this.cost = performance.now() - t0;
  }

  // ---- clock ----
  time(g, dt) {
    const now = g.clock.hour * 3600, before = this.hour ?? now, own = dt * g.clock.speed, turned = this.clock === null || Math.abs(apart(now, before) - own) > JUMP; this.hour = now;
    if (turned) this.turning = true;
    else if (this.turning || g.clock.speed && Math.abs(apart(now, this.clock)) > DRIFT) {                            // the hour has come to rest, or the day runs faster than the trams can
      this.turning = false; this.clock = now; this.known.clear(); for (const v of this.list) this.leave(v); this.list.length = 0; this.asked = null; this.answered = null; return;
    }
    if (this.clock === null) { this.clock = now; this.turning = false; }
    this.clock += dt; if (this.clock >= DAY) { this.clock -= DAY; for (const v of this.list) v.shift += DAY; }
  }

  // ---- who is there ----
  ask(p) {
    this.asked = { id: ++this.id, clock: this.clock, x: p[0], z: p[2] }; this.wait = ASK;
    this.worker.postMessage({ what: 'ask', id: this.id, clock: this.clock, x: p[0], z: p[2], reach: REACH + 100, have: new Map(this.list.map((v) => [v.chain, v.last])) });
  }

  answer(d) {
    for (const w of d.ways) this.ways.set(w.id, new Way(w));                                  // each comes only once
    if (d.id !== this.asked?.id) return;                           // an answer to an older hour
    const shifts = new Map(d.near);
    for (const q of d.plans) {
      let v = this.known.get(q.chain);
      if (!v) {
        const type = this.types[q.type], looks = this.fleet.looks(type.id); if (!looks) continue;
        v = new Vehicle(q, type, looks); v.shift = shifts.get(q.chain); this.known.set(q.chain, v); this.list.push(v);
      }
      v.take(q, this.units, this.ways);
    }
    this.answered = this.asked; this.asked = null;
  }

  leave(v) { this.known.delete(v.chain); v.voice?.stop(); v.voice = null; for (const b of v.bodies) this.unsolid(b); }

  // ---- motion ----
  move(g, dt) {
    const { list } = this, c = g.cam.pos; let n = 0;
    for (const v of list) {
      if (!v.seen(this.clock) || !v.leg) { this.leave(v); continue; }
      v.events.length = 0; v.step(this.clock, dt, this.units, v.free);
      v.place(this.clock);
      let near = 1e9; for (const b of v.bodies) { const x = (b.head[0] + b.tail[0]) / 2 - c[0], y = b.head[1] + 1.5 - c[1], z = (b.head[2] + b.tail[2]) / 2 - c[2]; b.dist = Math.max(0, Math.sqrt(x * x + y * y + z * z) - b.length / 2); near = Math.min(near, b.dist); }
      v.dist = near; v.shown = near < REACH; if (near > KEEP) { this.leave(v); continue; }
      list[n++] = v;
    }
    list.length = n;
  }

  // What stands in the way: the player for every vehicle near him, other vehicles for a few in each frame.
  meet(g, dt) {
    const { list } = this, p = g.mode === 'title' ? null : g.player?.pos ?? (g.explore && !g.explore.flying ? g.cam.pos : null), feet = p && !g.player ? [p[0], p[1] - 1.7, p[2]] : p, every = 6; this.turn = (this.turn + 1) % every;
    for (let i = 0; i < list.length; i++) {
      const v = list[i]; if (v.dist > 400) { v.free = Infinity; continue; }
      if (i % every === this.turn) v.others = this.ahead(v);
      let him = Infinity; const f = v.bodies[0].head;
      if (feet && Math.abs(f[0] - feet[0]) < LOOK && Math.abs(f[2] - feet[2]) < LOOK) him = v.until(feet, 0.55, Math.min(LOOK, 8 + v.speed * v.speed / 2 + v.speed * 2)) - 1.3;
      if (him < Infinity) {
        v.rings = (v.rings ?? 0) - dt;
        if (v.rings <= 0 && (v.speed > 1 || him < 3)) { v.rings = v.speed > 1 ? BELL : BELL * 3; v.events.push('ring'); }
      } else if (v.rings > 0) v.rings -= dt;
      v.free = Math.min(him, v.lag < 120 ? v.others ?? Infinity : Infinity);
    }
  }

  // Free way behind another vehicle that goes the same way.
  ahead(v) {
    let free = Infinity; const h = v.bodies[0], f = h.head;
    if (v.stop >= 0) return free;
    for (const o of this.list) {
      if (o === v) continue; const b = o.bodies[o.bodies.length - 1], e = b.tail, x = e[0] - f[0], z = e[2] - f[2];
      if (x * x + z * z > 45 * 45 || x * h.dir[0] + z * h.dir[2] < 0.5 || b.dir[0] * h.dir[0] + b.dir[2] * h.dir[2] < 0.4) continue;
      free = Math.min(free, v.until([e[0] - b.dir[0], e[1], e[2] - b.dir[2]], 0.2, 45) - 2.5);
    }
    for (const m of this.g.movers) {                               // cars of the traffic; who crosses the way has to wait himself
      if (m.id.startsWith('transit:') || m.kind === 'person') continue; const q = m.quat, fx = 2 * (q[0] * q[2] + q[1] * q[3]), fz = 1 - 2 * (q[0] * q[0] + q[1] * q[1]), l = m.half[2], x = m.center[0] - fx * l - f[0], z = m.center[2] - fz * l - f[2];
      if (x * x + z * z > 45 * 45 || x * h.dir[0] + z * h.dir[2] < 0.5 || fx * h.dir[0] + fz * h.dir[2] < 0.4) continue;
      free = Math.min(free, v.until([m.center[0] - fx * l, m.center[1] - m.half[1], m.center[2] - fz * l], 0.2, 45) - 2);
    }
    return free;
  }

  // ---- what others get ----
  sound(g) {
    for (const v of this.list) {
      const near = v.dist < HEARD && g.audio?.source;
      if (near && !v.voice) v.voice = g.audio.source(SOUND[v.type.mode]);
      if (!near && v.voice) { v.voice.stop(); v.voice = null; }
      if (v.voice) {
        const a = v.bodies[0].head, b = v.bodies[v.bodies.length - 1].tail; v.voice.setPosition((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 1, (a[2] + b[2]) / 2); v.voice.setSpeed(v.speed);
        for (const e of v.events) { const name = e === 'ring' ? ('gong' in v.voice.K.signals ? 'gong' : 'horn') : e; if (name in v.voice.K.signals) v.voice.signal(name); }        // the sound part has no horn for buses yet
      }
      this.solid(g, v);
    }
  }

  solid(g, v) {                                                    // one box for each body, from the road to the roof
    const p = g.player?.pos ?? g.cam.pos;
    for (let k = 0; k < v.bodies.length; k++) {
      const b = v.bodies[k], x = (b.head[0] + b.tail[0]) / 2, z = (b.head[2] + b.tail[2]) / 2;
      if (b.hidden || Math.hypot(x - p[0], z - p[2]) > SOLID) { this.unsolid(b); continue; }
      const h = b.look.roof / 2, q = b.quat, cx = x + 2 * (q[0] * q[1] - q[2] * q[3]) * h, cy = (b.head[1] + b.tail[1]) / 2 + (1 - 2 * (q[0] * q[0] + q[2] * q[2])) * h, cz = z + 2 * (q[1] * q[2] + q[0] * q[3]) * h, m = b.box ?? this.box(v, k, [cx, cy, cz]);
      for (let c = 0; c < 3; c++) { m.was.center[c] = m.center[c]; m.velocity[c] = b.dir[c] * v.speed; } for (let c = 0; c < 4; c++) { m.was.quat[c] = m.quat[c]; m.quat[c] = q[c]; }
      m.center[0] = cx; m.center[1] = cy; m.center[2] = cz; m.speed = v.speed;
    }
  }
  box(v, k, center) {                                              // the boxes of a tram touch each other, so that one can skate over the joints
    const b = v.bodies[k], gap = (i) => { const p = v.bodies[i], q = v.bodies[i + 1]; return p && q ? Math.max(0, q.start - p.start - p.length) / 2 : 0; }, half = [v.type.width / 2, b.look.roof / 2, b.length / 2 + Math.max(gap(k - 1), gap(k))];
    b.box = { id: `transit:${v.chain}:${k}`, kind: v.type.mode, center, half, quat: [...b.quat], velocity: [0, 0, 0], speed: 0, roof: true, was: { center: [...center], quat: [...b.quat] }, events: k ? [] : v.events }; this.g.movers.push(b.box); return b.box;
  }
  unsolid(b) { if (!b.box) return; const m = this.g.movers, i = m.indexOf(b.box); if (i >= 0) m.splice(i, 1); b.box = null; }

  // Headlights on the road, for the nearest vehicles that come with their front.
  shine(g) {
    if (!g.lights) return;
    while (this.beams.length < BEAMS) this.beams.push(g.lights.add({ pos: [0, -1e4, 0], dir: [0, -0.1, 1], cone: BEAM.cone, even: BEAM.even, color: [1, 0.86, 0.66], lumen: BEAM.lumen, reach: BEAM.reach, on: false }));
    const near = g.night > 0.05 ? this.list.filter((v) => v.dist < 160 && !v.bodies[0].hidden).sort((a, b) => a.dist - b.dist).slice(0, BEAMS) : [];
    this.beams.forEach((l, i) => {
      const v = near[i]; l.on = !!v; if (!v) return;
      const b = v.bodies[0], back = v.leg.flags & BACKWARDS, e = back ? v.bodies[v.bodies.length - 1].tail : b.head, s = back ? -1 : 1, d = b.dir;
      l.pos = [e[0] + s * d[0] * 0.3, e[1] + BEAM.high, e[2] + s * d[2] * 0.3]; l.dir = [s * d[0], s * d[1] - BEAM.down, s * d[2]];
    });
  }

  ready(g) { g.solid.world.movers = g.movers; }

  drawMoving(g, view) { if (this.fleet.ready && this.list.length) { this.fleet.draw(view); if (view.kind === 'main') this.signs.draw(view, this.fleet); } }
}
