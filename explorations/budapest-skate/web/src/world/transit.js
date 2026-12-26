// Trams, buses, trolleybuses, suburban trains, the cogwheel railway, the funicular and the Children's Railway on their real lines, at the minutes of a normal weekday.
//
//   transit_worker.js   finds in the timetable who is near, and sends each vehicle's next legs and their paths
//   transit_run.js      moves one vehicle and puts its bodies on the path
//   transit_road.js     red lights
//   transit_draw.js     draws all bodies; transit_signs.js line numbers and destinations
//   here                who is near, the clock, what stands in the way, doors and bells, lamps, solid boxes for the skater
//
// The clock runs in seconds of real time from the hour of the game.  While the hour of the game stands still (g.clock.speed = 0) the vehicles go on; when somebody turns the hour,
// everything is put to its new place.
//
//   g.transit.list      Vehicle objects near the camera (line, head: numbers in g.transit.lines, g.transit.heads)
//   g.movers            solid boxes that move, see docs/VEHICLES.md; also filled by other parts
import { DATA } from './city.js';
import { VEER, Vehicle, Way } from './transit_run.js';
import { Fleet } from './transit_draw.js';
import { Signs } from './transit_signs.js';
import { StopLines, redLight } from './transit_road.js';
import { hyp } from '../core/math.js';

const REACH = { low: 800, medium: 1200, high: 1500, ultra: 1500 }, KEEP = 150, ASK = 1.0, MOVED = 60;            // metres from the camera by tier, and how much farther they are kept; seconds and metres between two questions to the worker
const DAY = 86400, DRIFT = 2700, JUMP = 90;                        // seconds: so far the clock may run away from the hour of the game when that is sped up; so much the hour must change at once to count as turned
const SOLID = 100, HEARD = 130, LOOK = 60;                         // metres: solid boxes, sounds, how far ahead a driver looks for the player
const BELL = 1.7;                                                  // seconds between two rings
const CARS = 400, SIGHT = 80, GAP = 2.2, CAR_GAP = 1.8, STANDS = 0.5; // m/s, slower than this a car stands; metres: so near to the camera vehicles look at lights and cars; how far ahead; free way that stays behind another vehicle and behind a car
const MOST_LEFT = 4.5, MOST_RIGHT = 1.5;                           // metres: so far a bus leaves its way to pass another one
const MAKE = 10;                                                   // new vehicles in one frame
const EVERY = 6;                                                   // frames between two looks at what drives ahead
const STUCK = 100, PATIENT = 25, RUDE = 25;                                     // seconds behind something that does not move, and before a car that stands across the way, after which a vehicle goes on through it; for so long
const RAIL = new Set(['tram', 'hev', 'cog', 'children']), POINTS = 4, SOON = 8, FIRST = 90, HIS = 130;         // who meets others on points, crossings and single tracks; metres that stay free before them; a tram that leaves its stop within so many seconds, or the terminus within so many, claims so many metres of its way
const SHORT = 48;                                                  // metres: so far before its stop a vehicle opens its doors when another one stands there
const ROOM = 5;                                                    // metres behind a bus that rests, so that one can drive out
const REST = 25;                                                   // seconds: a bus that stands at least so long is passed
const ROAD = new Set(['bus', 'trolley']), ASIDE = 1.5, BY = 0.6;    // what can leave its way; metres: so far such a one moves to the right for one in the opposite direction, and so much stays free between them (less in curves, where the corners stand out)
const LIGHTS = new Set(['tram', 'bus', 'trolley']);
const BEAMS = 6, BEAM = { reach: 42, cone: 40, even: 12, lumen: 51500, high: 1.2, down: 0.03 };      // headlights that light the road, computed: about 35 lux at 5 m and 15 at 10 m
const SOUND = { tram: 'tram', trolley: 'trolley', bus: 'bus', hev: 'hev', cog: 'train', children: 'train', funicular: 'funicular' };

const wrap = (t) => ((t % DAY) + DAY) % DAY, apart = (a, b) => { const d = wrap(a - b); return d > DAY / 2 ? d - DAY : d; };

const EACH = 1.5, TRACK = Math.ceil(SIGHT / EACH);                 // metres between the points of the way that are compared with others
const points = () => Array.from({ length: TRACK }, () => [0, 0, 0]), H = [0, 0, 0], O = [0, 0, 0], GOAL = [0, 0, 0], SPOT = [0, 0, 0], WAY = points(), OTHER = points(), COARSE = HIS / TRACK;

// Do two vehicles stand in each other?  Their bodies as rectangles on the ground.
const close = (a, b, r) => Math.abs(a.lead[0] - b.lead[0]) < r && Math.abs(a.lead[2] - b.lead[2]) < r;
// Where o stands beside the way: its corners lie from `least` to `most` metres to the left of it, from `begin` to `end` metres ahead.  WAY: the first n points of the way.
function beside(o, n) {
  let most = -Infinity, least = Infinity, begin = Infinity, end = 0;
  for (const b of o.bodies) for (const e of [b.head, b.tail]) {
    let k = 0, near = Infinity; for (let i = 0; i < n - 1; i++) { const d = (e[0] - WAY[i][0]) ** 2 + (e[2] - WAY[i][2]) ** 2; if (d < near) { near = d; k = i; } }
    const p = WAY[k], q = WAY[k + 1], ux = q[0] - p[0], uz = q[2] - p[2], left = ((e[0] - p[0]) * uz - (e[2] - p[2]) * ux) / (hyp(ux, uz) || 1); most = Math.max(most, left); least = Math.min(least, left); begin = Math.min(begin, k * EACH); end = Math.max(end, (k + 1) * EACH);
  }
  return { most, least, begin, end };
}

// How far to the left of its way a bus has to drive to pass o (negative: to the right), when their middles have to be `room` apart, and how far ahead its end is; null when there is no place.
function passing(o, n, room) {
  const { most, least, end } = beside(o, n), a = Math.max(0, most + room), b = Math.min(0, least - room); return -b < MOST_RIGHT && -b < a ? { wide: b, end } : a < MOST_LEFT ? { wide: a, end } : null;
}

// How many metres ahead does o come nearer than r to the way?  Infinity: nowhere.  WAY: the first n points of it.
function reaches(o, n, r) {
  let k = n; for (const b of o.bodies) for (let i = 0, m = Math.ceil(b.length / 3); i <= m; i++) { const t = i / m, x = b.tail[0] + (b.head[0] - b.tail[0]) * t, y = b.tail[1] + (b.head[1] - b.tail[1]) * t, z = b.tail[2] + (b.head[2] - b.tail[2]) * t; for (let j = 0; j < k; j++) if ((x - WAY[j][0]) ** 2 + (z - WAY[j][2]) ** 2 < r * r && Math.abs(y - WAY[j][1]) < 2.4) k = j; }
  return k < n ? k * EACH : Infinity;
}

// Puts the points of a way from a distance on into a list; returns how many.
function along(way, from, long, list, i = 0, step = EACH) { i = way.seek(from, i); let n = 0; for (; n < TRACK && n * step < long; n++) i = way.at(from + n * step, i, list[n]); return n; }

// Two trams whose ways meet on points, on a crossing or on a single track: one waits before the place, and the other one goes first, who is on it already or nearer to it.
// -> metres of free way for v, Infinity when it goes first or their ways do not meet.  WAY: the first n points of its way; turns: o stands at a terminus and leaves the other way.
function meeting(v, o, n, turns) {
  const r2 = ((v.type.width + o.type.width) / 2) ** 2, meets = (a, b) => (a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2 < r2 && Math.abs(a[1] - b[1]) < 2.4; let mine = Infinity, his = Infinity, on = false;
  for (const b of o.bodies) for (let k = 0, m = Math.ceil(b.length / 2); k <= m; k++) { const t = k / m; for (let c = 0; c < 3; c++) SPOT[c] = b.tail[c] + (b.head[c] - b.tail[c]) * t; for (let i = 0; i < n; i++) if (meets(SPOT, WAY[i])) { on = true; if (i < mine) mine = i; break; } }
  if (o.stop < 0 || o.remains < (o.stop ? SOON : FIRST) || turns) {
    const leg = turns ? o.legs[1] : o.leg, m = along(leg.way, turns ? leg.x[0] : o.front, HIS, OTHER, 0, COARSE);
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) if (meets(OTHER[j], WAY[i])) { if (j < his) his = j; if (i < mine) mine = i; break; }
  }
  if (mine < 1 || mine === Infinity) return Infinity;              // I am on it already
  his *= COARSE; mine *= EACH;
  return on || his < mine || his === mine && o.chain < v.chain ? Math.max(0, mine - POINTS) : Infinity;
}

export function touch(a, b, room = 0) {                               // room: metres that a needs before and behind it
  for (const p of a.bodies) for (const q of b.bodies) {
    if (p.hidden !== q.hidden || Math.abs(p.head[1] - q.head[1]) > 3) continue; const x = (q.head[0] + q.tail[0] - p.head[0] - p.tail[0]) / 2, z = (q.head[2] + q.tail[2] - p.head[2] - p.tail[2]) / 2, reach = (p.length + q.length) / 2 + 3 + room; if (x * x + z * z > reach * reach) continue;
    const [ax, , az] = p.dir, [bx, , bz] = q.dir, cos = Math.abs(ax * bx + az * bz), sin = Math.abs(ax * bz - az * bx), w = a.type.width / 2, u = b.type.width / 2, l = p.length / 2 + room, m = q.length / 2;
    if (Math.abs(x * ax + z * az) < l + m * cos + u * sin && Math.abs(x * az - z * ax) < w + m * sin + u * cos - 0.2 && Math.abs(x * bx + z * bz) < m + l * cos + w * sin && Math.abs(x * bz - z * bx) < u + l * sin + w * cos - 0.2) return true;
  }
  return false;
}

export class Transit {
  name = 'transit'; late = 2; done = false;                         // late: not in the picture of the title

  constructor(g) {
    this.g = g; g.movers ??= []; this.list = []; this.known = new Map(); this.ways = new Map(); this.arrived = []; this.clock = null; this.hour = null; this.asked = null; this.answered = null; this.id = 0; this.wait = 0;
    this.fleet = new Fleet(g); this.signs = new Signs(g); this.beams = []; this.turn = 0; this.cost = 0;
  }

  get reach() { return REACH[this.g.renderer?.tier] ?? REACH.high; }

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
    this.time(g, dt); while (this.arrived.length && this.answer(this.arrived[0])) this.arrived.shift();
    const p = g.cam.pos; this.wait -= dt;
    if (!this.asked && (!this.answered || this.wait <= 0 || hyp(p[0] - this.answered.x, p[2] - this.answered.z) > MOVED)) this.ask(p);
    this.move(g, dt); this.meet(g, dt); this.sound(g); this.fleet.fill(this.list, g); this.signs.fill(this.list, this, g); this.shine(g);
    this.done = !this.turning && !!this.answered && Math.abs(apart(this.answered.clock, this.clock)) < 5 && hyp(p[0] - this.answered.x, p[2] - this.answered.z) < MOVED * 2 && this.fleet.done && this.signs.done;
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
    this.worker.postMessage({ what: 'ask', id: this.id, clock: this.clock, x: p[0], z: p[2], reach: this.reach + 100, have: new Map(this.list.map((v) => [v.chain, v.last])) });
  }

  answer(d) {                                                      // a few vehicles in each frame
    if (!d.shifts) { for (const w of d.ways) this.ways.set(w.id, new Way(w)); d.shifts = new Map(d.near); }                                  // each way comes only once
    if (d.id !== this.asked?.id) { for (const v of d.fresh ?? []) if (this.known.get(v.chain) === v) this.known.delete(v.chain); return true; }                      // an answer to an older hour
    const fresh = d.fresh ??= [];
    for (const q of d.plans.splice(0, this.g.tool ? Infinity : MAKE)) {
      let v = this.known.get(q.chain);
      if (!v) {
        const type = this.types[q.type], looks = this.fleet.looks(type.id); if (!looks) continue;
        v = new Vehicle(q, type, looks); v.shift = d.shifts.get(q.chain); this.known.set(q.chain, v); fresh.push(v);
      }
      const first = !v.leg; v.take(q, this.units, this.ways); if (first && v.leg) { v.step(this.clock, 0, this.units); if (v.leg) v.place(this.clock); }
    }
    if (d.plans.length) return false; this.list.push(...fresh); this.settle(fresh); this.answered = this.asked; this.asked = null; return true;
  }

  // The timetable knows no lengths: at 8 o'clock every twenty-fifth vehicle would stand inside another one.  Who has come later stands behind.
  settle(fresh) {
    const there = this.list.filter((v) => v.leg && !fresh.includes(v)), late = (v) => (v.stop >= 0 ? -1e6 - v.stands : -v.front);
    for (const v of fresh.filter((v) => v.leg).sort((a, b) => late(a) - late(b))) {
      const own = there.filter((o) => close(v, o, 130)), room = v.stop >= 0 ? 1.5 : 12; let back = 0;
      while (back <= 80 && own.some((o) => touch(v, o, room))) { back += 2; v.behind = back; v.step(this.clock, 0, this.units); v.place(this.clock); }
      if (back > 80) { v.behind = 0; v.step(this.clock, 0, this.units); v.place(this.clock); }
      v.fresh = true; there.push(v);
    }
  }

  leave(v) { this.known.delete(v.chain); v.voice?.stop(); v.voice = null; for (const b of v.bodies) this.unsolid(b); }

  // ---- motion ----
  move(g, dt) {
    const { list, reach } = this, c = g.cam.pos; let n = 0;
    for (const v of list) {
      if (!v.seen(this.clock) || !v.leg) { this.leave(v); continue; }
      v.events.length = 0; v.step(this.clock, dt, this.units, v.free, v.person);
      v.place(this.clock);
      let near = 1e9; for (const b of v.bodies) { const x = (b.head[0] + b.tail[0]) / 2 - c[0], y = b.head[1] + 1.5 - c[1], z = (b.head[2] + b.tail[2]) / 2 - c[2]; b.dist = Math.max(0, Math.sqrt(x * x + y * y + z * z) - b.length / 2); near = Math.min(near, b.dist); }
      v.dist = near; v.shown = near < reach; if (near > reach + KEEP) { this.leave(v); continue; }
      list[n++] = v;
    }
    list.length = n;
  }

  // What stands in the way: the player for every vehicle near him, red lights, and what drives ahead, for a few vehicles in each frame.
  meet(g, dt) {
    const { list } = this, p = g.mode === 'title' ? null : g.player?.pos ?? (g.explore && !g.explore.flying ? g.cam.pos : null), feet = p && !g.player ? [p[0], p[1] - 1.7, p[2]] : p, c = g.cam.pos, net = g.traffic?.net; this.turn = (this.turn + 1) % EVERY;
    if (net && (!this.scanned || hyp(c[0] - this.scanned.x, c[2] - this.scanned.z) > 100)) { const s = this.stops ??= new StopLines(net); s.around(c[0], c[2], CARS + 250); this.scanned = { x: c[0], z: c[2] }; }
    this.stops?.work(4);
    for (let i = 0; i < list.length; i++) {
      const v = list[i], near = v.dist < CARS; if (i % EVERY === this.turn) v.others = this.ahead(v, near ? g.traffic?.cars : null);
      let him = Infinity, red = Infinity; const f = v.lead;
      if (feet && near && Math.abs(f[0] - feet[0]) < LOOK && Math.abs(f[2] - feet[2]) < LOOK) him = v.until(feet, 0.55, Math.min(LOOK, 8 + v.speed * v.speed / 2 + v.speed * 2)) - 1.3;
      if (him < Infinity) {
        v.rings = (v.rings ?? 0) - dt;
        if (v.rings <= 0 && (v.speed > 1 || him < 3)) { v.rings = v.speed > 1 ? BELL : BELL * 3; v.events.push('ring'); }
      } else if (v.rings > 0) v.rings -= dt;
      if (this.stops?.ready && near && v.stop < 0 && LIGHTS.has(v.type.mode)) red = redLight(v, this.stops, g.traffic.clock, SIGHT) - 0.4;
      // nobody waits for ever behind something that has broken down
      if (v.waits > (v.across ? PATIENT : STUCK)) { v.rude = v.across ? RUDE / 3 : RUDE; v.waits = 0; } if (v.rude > 0) v.rude -= dt;
      const others = v.rude > 0 ? Infinity : v.others ?? Infinity; v.free = Math.min(him, red, others); v.person = him <= v.free;
      if (others < 1.5 && v.speed < 0.3 && v.waits > 0.8 && v.before?.stop >= 0 && v.toStop < SHORT) v.standShort(this.clock);
    }
  }

  // Free way behind another vehicle, or a car, that goes the same way.  Who crosses the way has to wait himself; but a car that stands across it is not driven through.
  ahead(v, cars) {
    let free = Infinity, n = -1; v.before = null; v.across = 0; if (v.stop >= 0) return free;
    const f = v.lead, h = v.heading(H), rail = RAIL.has(v.type.mode), look = Math.min(SIGHT, (v.pass ? 40 : 14) + v.speed * v.speed / 2.4), far = (x, z, more) => Math.abs(x - f[0]) > look + more || Math.abs(z - f[2]) > look + more;
    // is a round thing on my way?  The way itself is worked out only when somebody is there
    const fill = (had) => (had < 0 ? along(v.leg.way, v.front, rail ? SIGHT : look, WAY, v.bodies[0].i) : had);
    const test = (x, y, z, r, gap) => {
      n = fill(n);
      for (let k = 0; k < n && k * EACH < look && k * EACH - gap < free; k++) { const p = WAY[k], dx = x - p[0], dz = z - p[2]; if (dx * dx + dz * dz < r * r && Math.abs(y - p[1]) < 2.4) { free = Math.max(0, k * EACH - gap); return true; } }
      return false;
    };
    if (v.pass && v.front - v.type.length > v.pass.to + VEER) v.pass = null; const road = ROAD.has(v.type.mode), to = v.toStop; let S = null; if (to < SHORT * 2) { v.leg.way.at(v.front + to, v.bodies[0].i, GOAL); S = GOAL; }
    for (const o of this.list) {
      if (o === v || !o.leg) continue; const e = o.lead, long = o.type.length, both = rail && RAIL.has(o.type.mode); if (far(e[0], e[2], both ? SIGHT + long - look : long)) continue; const [ux, , uz] = o.heading(O);
      if (both) {
        const turns = o.turnsRound(); if (turns || ux * h[0] + uz * h[2] < 0.4) { n = fill(n); const d = meeting(v, o, n, turns); if (d < free) { free = d; v.before = null; } if (turns && d < Infinity) continue; }
        if (far(e[0], e[2], long)) continue;
      }
      if (road && ROAD.has(o.type.mode) && ux * h[0] + uz * h[2] < -0.7) {
        n = fill(n); const at = this.aside(v, o, n), d = Math.max(0, at - ROOM);            // no place to get by: who stands there stands across my way, and I wait before it
        if (d < free && (o.stop >= 0 || o.speed < STANDS && o.before !== v)) { free = d; v.before = o; } continue;
      }
      if (ux * h[0] + uz * h[2] < 0.4 || (e[0] - f[0]) * h[0] + (e[2] - f[2]) * h[2] <= 0) continue;
      if (S && o.stop >= 0) {                                      // at the stop where I want to stop as well: I stand behind it, even if my way there runs beside it at first
        const x = S[0] - e[0], z = S[2] - e[2], on = x * ux + z * uz; if (on > -4 && on < SHORT && Math.abs(x * uz - z * ux) < 3 && Math.abs(S[1] - e[1]) < 2.4) { const d = Math.max(0, to - Math.max(on, 0) - long - (o.remains >= REST ? ROOM : GAP)); if (d < free) { free = d; v.before = o; } continue; }
      }
      const r = (v.type.width + o.type.width) / 2 - 0.1, rests = road && o.stop >= 0 && o.remains >= REST, had = free, before = v.before; let hit = false;
      for (const b of o.bodies) for (let k = 0, m = Math.ceil(b.length / 3); k <= m; k++) { const t = k / m; if (test(b.tail[0] + (b.head[0] - b.tail[0]) * t, b.tail[1] + (b.head[1] - b.tail[1]) * t, b.tail[2] + (b.head[2] - b.tail[2]) * t, r, rests ? ROOM : GAP)) hit = true; }
      if (!hit) continue; v.before = o; let past = v.pass?.who.has(o);
      if (past || rests) {                                         // it only stops; behind one that rests at a terminus nobody waits
        const q = passing(o, n, r + 0.4);
        if (q && !v.pass && free < 24 && (free > 8 || v.waits > 4) && to > q.end + 14 && this.wholeRow(v, o, q)) { v.pass = { from: v.front + Math.max(0, free - 10), to: v.front + q.end, wide: q.wide, goal: q.wide, turn: Math.min(VEER, Math.max(5, free + ROOM)), who: new Set([o]) }; past = true; }
        else if (q && v.pass && q.wide * v.pass.goal > 0 && v.front < v.pass.to && to > q.end + 14 && this.wholeRow(v, o, q)) { v.pass.goal = Math.sign(q.wide) * Math.max(Math.abs(q.wide), Math.abs(v.pass.goal)); v.pass.to = Math.max(v.pass.to, v.front + q.end); v.pass.who.add(o); past = true; }       // the next one of a row
      }
      if (past) { free = had; v.before = before; }
    }
    if (cars) for (const c of cars) {
      if (far(c.x, c.z, 3) || (c.x - f[0]) * h[0] + (c.z - f[2]) * h[2] < 0) continue; const cos = c.ux * h[0] + c.uz * h[2], across = cos < 0.4; if (across && c.v > STANDS) continue;
      const l = c.K.length / 2 - 0.6, r = cos < -0.7 ? 1.2 : (v.type.width + c.K.width) / 2 - 0.1, had = free;                 // one who comes towards me in a narrow street and lets me pass is not in the way
      for (let k = -1; k <= 1; k++) if (test(c.x + c.ux * l * k, c.y, c.z + c.uz * l * k, r, CAR_GAP)) v.before = null;
      if (across && free < had && free + CAR_GAP < v.speed * v.speed / 6) free = had; if (free < had) v.across = across ? c.id : 0;        // too late to brake: he has just stopped there and will hardly be in the way for long
    }
    return free;
  }

  // One in the opposite direction, so near to my way that we would touch: I drive a little farther to the right.  -> metres until it when that does not help, else Infinity.
  aside(v, o, n) {
    const room = (v.type.width + o.type.width) / 2 + BY, at = reaches(o, n, room - 0.05); if (at === Infinity) return at;
    const q = passing(o, n, room); if (!q || q.wide >= 0 || -q.wide > ASIDE || v.pass?.goal > 0) return at;
    if (!v.pass) v.pass = { from: v.front + Math.max(0, at - 10), to: v.front + q.end, wide: q.wide, goal: q.wide, turn: Math.min(VEER, Math.max(5, at)), who: new Set([o]) };
    else { v.pass.goal = Math.min(v.pass.goal, q.wide); v.pass.to = Math.max(v.pass.to, v.front + q.end); v.pass.who.add(o); }
    return Infinity;
  }

  // Before a bus drives out to pass o: does it get past those as well that stand right before o, and is the place beside them free of those that stand in the opposite direction?
  // Otherwise it would end beside o, half in the row, or with its corner in another bus; it waits in its lane instead.
  wholeRow(v, o, q) {
    const n = along(v.leg.way, v.front, SIGHT, WAY, v.bodies[0].i), h = v.heading(H), row = [], against = []; let end = q.end, wide = q.wide;
    for (const w of this.list) {
      if (w === v || w === o || !w.leg || !ROAD.has(w.type.mode) || w.stop < 0 && w.speed > STANDS || Math.abs(w.lead[0] - v.lead[0]) > SIGHT || Math.abs(w.lead[2] - v.lead[2]) > SIGHT) continue;
      const [ux, , uz] = w.heading(O), cos = ux * h[0] + uz * h[2], room = (v.type.width + w.type.width) / 2; if (cos > 0.4) row.push([reaches(w, n, room - 0.1), w, room]); else if (cos < -0.7) against.push([beside(w, n), room]);
    }
    for (const [at, w, room] of row.sort((a, b) => a[0] - b[0])) {
      if (at > end + v.type.length + VEER) break;                  // there is place to go back into the lane before it
      const p = passing(w, n, room + 0.3); if (!p || p.wide * q.wide <= 0) return false; end = Math.max(end, p.end); wide = Math.sign(q.wide) * Math.max(Math.abs(wide), Math.abs(p.wide));
    }
    return wide < 0 || !against.some(([p, room]) => p.end > EACH && p.begin < end + VEER && p.least > 0 && p.least < room + wide);
  }

  // ---- what others get ----
  sound(g) {
    for (const v of this.list) {
      const near = v.dist < HEARD && g.audio?.source;
      if (near && !v.voice) v.voice = g.audio.source(SOUND[v.type.mode]);
      if (!near && v.voice) { v.voice.stop(); v.voice = null; }
      if (v.voice) {
        const a = v.bodies[0].head, b = v.bodies[v.bodies.length - 1].tail; v.voice.setPosition((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 1, (a[2] + b[2]) / 2); v.voice.setSpeed(v.speed);
        for (const e of v.events) { const name = e === 'ring' ? ('gong' in v.voice.K.signals ? 'gong' : 'horn') : e; if (name in v.voice.K.signals) v.voice.signal(name); }
      }
      this.solid(g, v);
    }
  }

  solid(g, v) {                                                    // one box for each body, from the road to the roof
    const p = g.player?.pos ?? g.cam.pos;
    for (let k = 0; k < v.bodies.length; k++) {
      const b = v.bodies[k], x = (b.head[0] + b.tail[0]) / 2, z = (b.head[2] + b.tail[2]) / 2;
      if (b.hidden || hyp(x - p[0], z - p[2]) > SOLID) { this.unsolid(b); continue; }
      const h = b.look.roof / 2, q = b.quat, cx = x + 2 * (q[0] * q[1] - q[2] * q[3]) * h, cy = (b.head[1] + b.tail[1]) / 2 + (1 - 2 * (q[0] * q[0] + q[2] * q[2])) * h, cz = z + 2 * (q[1] * q[2] + q[0] * q[3]) * h, m = b.box ?? this.box(v, k, [cx, cy, cz]);
      const was = b.wasBox ??= { center: [0, 0, 0], quat: [0, 0, 0, 1] }; m.was = v.leapt ? null : was;       // a tram that has turned round: its boxes change places, and nobody on a roof is taken to the other end
      for (let c = 0; c < 3; c++) { was.center[c] = m.center[c]; m.velocity[c] = b.dir[c] * v.speed * (v.backwards ? -1 : 1); } for (let c = 0; c < 4; c++) { was.quat[c] = m.quat[c]; m.quat[c] = q[c]; }
      m.center[0] = cx; m.center[1] = cy; m.center[2] = cz; m.speed = v.speed;
    }
  }
  box(v, k, center) {                                              // the boxes of a tram touch each other, so that one can skate over the joints
    const b = v.bodies[k], gap = (i) => { const p = v.bodies[i], q = v.bodies[i + 1]; return p && q ? Math.max(0, q.start - p.start - p.length) / 2 : 0; }, half = [v.type.width / 2, b.look.roof / 2, b.length / 2 + Math.max(gap(k - 1), gap(k))];
    b.box = { id: `transit:${v.chain}:${k}`, kind: v.type.mode, center, half, quat: [...b.quat], velocity: [0, 0, 0], speed: 0, roof: true, was: null, events: k ? [] : v.events }; this.g.movers.push(b.box); return b.box;
  }
  unsolid(b) { if (!b.box) return; const m = this.g.movers, i = m.indexOf(b.box); if (i >= 0) m.splice(i, 1); b.box = null; }

  // Headlights on the road, for the nearest vehicles that come with their front.
  shine(g) {
    if (!g.lights) return;
    while (this.beams.length < BEAMS) this.beams.push(g.lights.add({ pos: [0, -1e4, 0], dir: [0, -0.1, 1], cone: BEAM.cone, even: BEAM.even, color: [1, 0.86, 0.66], lumen: BEAM.lumen, reach: BEAM.reach, on: false }));
    const near = g.night > 0.05 ? this.list.filter((v) => v.dist < 160 && !v.bodies[0].hidden).sort((a, b) => a.dist - b.dist).slice(0, BEAMS) : [];
    this.beams.forEach((l, i) => {
      const v = near[i]; l.on = !!v; if (!v) return;
      const e = v.lead, s = v.backwards ? -1 : 1, d = (v.backwards ? v.bodies[v.bodies.length - 1] : v.bodies[0]).dir;
      l.pos = [e[0] + s * d[0] * 0.3, e[1] + BEAM.high, e[2] + s * d[2] * 0.3]; l.dir = [s * d[0], s * d[1] - BEAM.down, s * d[2]];
    });
  }

  ready(g) { g.solid.world.movers = g.movers; }

  drawMoving(g, view) { if (this.fleet.ready && this.list.length) { this.fleet.draw(view); if (view.kind === 'main') this.signs.draw(view, this.fleet); } }
}
