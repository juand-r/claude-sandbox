// Moving cars and taxis, traffic lights, boats on the Danube.
//
//   traffic_net.js     the lanes of the city and the clock of the traffic lights
//   traffic_sim.js     how the cars drive
//   traffic_draw.js    the cars nearby and their lamps
//   traffic_far.js     cars far away: boxes by day, points of light at night
//   traffic_boats.js   boats on their way and at the quays, with their waves
//   traffic_crowd.js   how many cars there are and in which streets
//   here               what they look like, and what others get
//
//   g.traffic.signal(x, z) -> { state: 'green' | 'amber' | 'ready' | 'red', phase, junction, since, left } of the nearest traffic light within 30 m, or null
//   g.traffic.cars            all cars nearby: { id, x, y, z, yaw, v, ux, uz (direction), K: { name, length, width, height } }
//   g.movers                  solid boxes that move (docs/VEHICLES.md); the cars and boats near the player are in it
import { load } from '../core/container.js';
import { rng } from '../core/math.js';
import { DATA } from './city.js';
import { Net, lightAt } from './traffic_net.js';
import { Sim } from './traffic_sim.js';
import { Crowd, REACH } from './traffic_crowd.js';
import { FarTraffic } from './traffic_far.js';
import { Boats } from './traffic_boats.js';
import { CarDrawing, LAMP, paint, TAXI } from './traffic_draw.js';

const LIMIT = { low: 70, medium: 110, high: 140, ultra: 180 };      // cars at the same time
const PLAN = 0.3;                                                  // seconds after which it is worked out again how many cars belong into each street
const WARM = 18, WARM_STEP = 0.15;                                 // seconds that the traffic has already driven when one arrives somewhere: queues stand at the lights
const HOURS = [22, 14, 9, 5, 4, 12, 38, 82, 100, 84, 72, 70, 70, 72, 76, 86, 98, 100, 94, 80, 66, 56, 46, 34];         // percent of the fullest hour, at 0, 1, 2 ... o'clock (a guess, no counts were at hand)
const SHARE = { car_hatchback: 20, car_saloon: 13, car_estate: 13, car_suv: 15, car_suv_small: 13, car_small: 9, car_electric: 5, car_van: 8, car_minibus: 3, car_hatchback_old: 4, car_taxi: 5, car_oldtimer: 0.3, car_trabant: 0.4 };
const BIKE = { name: 'cyclist', bike: true, length: 1.8, width: 0.62, height: 1.75, track: 0, front: 0.52, rear: 0.52, r: 0.34, head: [0, 0.8, 0.47], tail: [0, 0.71, -0.75], top: 5.2 };
const BIKES = 0.07, BIKE_RANK = 4, BIKE_LIMIT = 14;                                 // share of the bicycles by day; not on roads of a higher class or with a higher limit (m/s) than this
const SOLID = 70, HEARD = 60, VOICES = 7, BEAMS = 14;              // metres; sounds and headlight beams at the same time
const BEAM = { cone: 36, even: 8, lumen: 11300, reach: 34, down: 0.05 };      // low beam, computed: 12 lux at 2 m, 23 at 3 m, 13 at 5 m and 3 at 10 m; without `even` it burns a white wedge into the road before the bumper
const EYE = 1.7;

const quat = (yaw, pitch, roll, out) => { const a = Math.cos(yaw / 2), b = Math.sin(yaw / 2), c = Math.cos(-pitch / 2), d = Math.sin(-pitch / 2), e = Math.cos(roll / 2), f = Math.sin(roll / 2); out[0] = a * d * e + b * c * f; out[1] = b * c * e - a * d * f; out[2] = a * c * f - b * d * e; out[3] = a * c * e + b * d * f; return out; };
export const busyAt = (hour) => { const h = ((hour % 24) + 24) % 24, i = Math.floor(h); return (HOURS[i] + (HOURS[(i + 1) % 24] - HOURS[i]) * (h - i)) / 100; };

export class Traffic {
  name = 'traffic'; late = true; done = false;

  constructor(g) { this.g = g; g.movers ??= []; this.cars = []; this.drawing = new CarDrawing(g); this.far = new FarTraffic(g); this.boats = new Boats(g); this.random = rng(20261); this.beams = []; this.boxes = new Map(); this.others = []; this.next = 0; this.cost = 0; }

  init() { this.drawing.init(); this.far.init(); this.boats.init(); }

  async start() {
    this.started = true; const { meta, arrays } = await load(DATA + 'traffic.bin'); this.net = new Net(meta, arrays); this.drawing.kindsOf(meta.cars); await this.drawing.cyclist(BIKE);
    const sum = Object.values(SHARE).reduce((a, b) => a + b, 0); this.share = meta.cars.map((c) => { if (!(c.name in SHARE)) throw new Error(`traffic.js: how many ${c.name} are there?`); return SHARE[c.name] / sum; });
    this.sim = new Sim(this.net, [...meta.cars, BIKE], this.random); this.cars = this.sim.cars; this.crowd = new Crowd(this.net, this.sim, this.random, (lane, s) => this.appear(lane, s)); this.away = (x, y, z, r) => this.unseen(x, y, z, r); this.leaves = (c) => this.gone(c); this.far.start(this.net, meta, arrays.rt); this.boats.start(meta, arrays.bw); if (this.g.props) this.g.props.at[0] = 1e9;                      // the traffic lights can now be lit
  }

  // ---- traffic lights
  signal(x, z) { const l = this.net?.lightNear(x, z, 30); return l ? { ...lightAt(l.code, this.clock), phase: l.phase, junction: l.junction } : null; }
  // For the pictures of the lights themselves (props.js): 0 = none known, else 1 + code for signalLit() in traffic_net.js
  signalCode(x, z, name) { const l = this.net?.lightNear(x, z, 3, name === 'signal_pedestrian' ? 2 : name === 'signal_arm' ? 1 : 0) ?? this.net?.lightNear(x, z, 12); return l ? l.code + 1 : 0; }
  get clock() { return this.g.time; }                               // seconds, the same as uCam.w in the shaders

  // ---- one frame
  update(g, dt) {
    if (!this.started) { if (g.tool || g.isReady) this.start(); return; }
    if (!this.sim) return;
    const t0 = performance.now(), p = g.cam.pos, jump = !this.last || Math.hypot(p[0] - this.last[0], p[2] - this.last[2]) > 120 || Math.abs(g.clock.hour - this.lastHour) > 0.4; this.last = [...p]; this.lastHour = g.clock.hour;
    this.crowd.look(p); this.obstacles(g);
    if (jump) this.arrive();
    this.sim.step(Math.min(dt, 0.1), this.clock); if ((this.next -= dt) < 0) this.plan(); this.crowd.tend(dt, this.away, this.leaves); this.show(g); this.drawing.fill(this.cars); this.solid(g); this.shine(g); this.sound(g); this.far.nearest = REACH - 15; this.far.update(dt, busyAt(g.clock.hour), g.tool); this.boats.update(g, dt); this.done = !!this.far.parts && this.boats.done;
    this.cost += (performance.now() - t0 - this.cost) * 0.05;
  }

  plan() { this.next = PLAN; this.crowd.wanted(LIMIT[this.g.renderer.tier] ?? LIMIT.high, busyAt(this.g.clock.hour)); }
  appear(lane, s) {
    let r = this.random(), k = 0; while (k < this.share.length - 1 && (r -= this.share[k]) > 0) k++; if (lane.rank <= BIKE_RANK && lane.limit < BIKE_LIMIT && this.random() < BIKES * (this.g.night > 0.5 ? 0.4 : 1)) k = this.share.length; const K = this.sim.kinds[k];
    return this.sim.spawn(k, lane, s, Math.min(lane.limit * 0.6, K.top ?? 99), { tint: K.name === 'car_taxi' ? TAXI : K.name === 'car_van' && this.random() < 0.6 ? paint(() => 0) : paint(this.random), free: this.random() < 0.6, now: null, was: null, flash: this.random() });
  }
  arrive() {                                                       // after a jump: all streets full, and everybody on his way for a while
    while (this.cars.length) this.gone(this.cars[0]); const n = WARM / WARM_STEP; this.plan();
    for (let k = 0; k < n; k++) { if (k % 20 === 0) this.crowd.fill(k ? 0.3 : 1); this.sim.step(WARM_STEP, this.clock - (n - k) * WARM_STEP); for (let i = this.cars.length - 1; i >= 0; i--) if (this.cars[i].lost) this.gone(this.cars[i]); }
  }

  // Is a place out of sight?  behind the camera, or behind houses (hidden: the test of the last picture)
  unseen(x, y, z, r = 3) {
    const { pos: p, forward: f, fov } = this.g.cam, dx = x - p[0], dy = y - p[1], dz = z - p[2], d = Math.hypot(dx, dy, dz), wide = Math.tan(fov / 2) * Math.hypot(1, this.g.renderer.w / this.g.renderer.h);
    return dx * f[0] + dy * f[1] + dz * f[2] < d * Math.cos(Math.atan(wide)) - r * 1.5 || !!this.hidden?.(x - r, y - 0.2, z - r, x + r, y + 1.6, z + r);
  }
  gone(c) { c.voice?.stop(); c.voice = null; this.unbox(c); this.sim.remove(c); }

  show(g) {                                              // what the drawing needs
    const p = g.cam.pos, dusk = g.night > 0.02 || g.weather?.wet > 0.4, on = this.clock;
    for (const c of this.cars) {
      const now = c.was ?? { p: [0, 0, 0], q: [0, 0, 0, 1] }, was = c.now; now.p[0] = c.x; now.p[1] = c.y; now.p[2] = c.z; quat(c.yaw, c.pitch, c.roll, now.q); c.now = now; c.was = was ?? { p: [...now.p], q: [...now.q] };
      const dx = c.x - p[0], dy = c.y + 0.7 - p[1], dz = c.z - p[2]; c.dist = Math.hypot(dx, dy, dz); c.seen = c.dist < 8 || !this.outside(dx, dy, dz, 3);
      const flash = (on * 1.5 + c.flash) % 1 < 0.5; c.lamps = LAMP.head * (dusk || c.flash < 0.72) | LAMP.tail * dusk | (c.brake ? LAMP.brake : 0) | (flash && c.blink > 0 ? LAMP.indicator_left : 0) | (flash && c.blink < 0 ? LAMP.indicator_right : 0) | (c.free ? LAMP.sign : 0); c.sky = 200;
    }
  }
  outside(dx, dy, dz, r) { const { forward: f, fov } = this.g.cam, d = Math.hypot(dx, dy, dz), wide = Math.tan(fov / 2) * Math.hypot(1, this.g.renderer.w / this.g.renderer.h); return dx * f[0] + dy * f[1] + dz * f[2] < d * Math.cos(Math.atan(wide)) - r * 1.5; }

  // What they must not touch: the player, and trams and buses, in round pieces.
  obstacles(g) {
    const o = this.others; o.length = 0; const feet = g.mode === 'title' ? null : g.player?.pos ?? (g.explore && !g.explore.flying ? [g.cam.pos[0], g.cam.pos[1] - EYE, g.cam.pos[2]] : null), v = g.player?.vel ?? [0, 0, 0];
    if (feet) { const me = this.me ??= { person: true, r: 0.4, id: 'player' }; me.x = feet[0]; me.y = feet[1]; me.z = feet[2]; me.vx = v[0]; me.vz = v[2]; o.push(me); this.sim.focus = me; } else this.sim.focus = null;
    for (const t of g.transit?.list ?? []) if (t.dist < REACH + 60) for (const b of t.bodies) { const [x0, y0, z0] = b.tail, [x1, y1, z1] = b.head, n = Math.ceil(b.length / 2.4); for (let i = 0; i <= n; i++) { const f = i / n; o.push({ x: x0 + (x1 - x0) * f, y: y0 + (y1 - y0) * f, z: z0 + (z1 - z0) * f, vx: b.dir[0] * t.speed, vz: b.dir[2] * t.speed, r: 1.3, id: t.chain, lets: t.speed < 0.3 ? t.across : 0 }); } }
    for (const m of g.movers) if (m.kind === 'person') o.push({ x: m.center[0], y: m.center[1] - m.half[1], z: m.center[2], vx: m.velocity[0], vz: m.velocity[2], r: 0.4, person: true, id: m.id });
    this.sim.others = o;
  }

  // ---- what others get
  solid(g) {
    const p = g.player?.pos ?? g.cam.pos;
    for (const c of this.cars) {
      if (Math.abs(c.x - p[0]) > SOLID || Math.abs(c.z - p[2]) > SOLID) { this.unbox(c); continue; }
      const h = c.K.height * 0.49, q = c.now.q; let m = c.box; if (!m) { m = c.box = { id: `traffic:${c.id}`, kind: c.K.bike ? 'bike' : /van|minibus/.test(c.K.name) ? 'van' : 'car', center: [0, 0, 0], half: [c.K.width / 2, h, c.K.length / 2], quat: q, velocity: [0, 0, 0], speed: 0, roof: !c.K.bike, was: null, events: [] }; g.movers.push(m); }
      m.was = { center: m.was ? [...m.center] : [c.x, c.y + h, c.z], quat: m.quat }; m.center[0] = c.x; m.center[1] = c.y + h; m.center[2] = c.z; m.quat = q; m.velocity[0] = c.ux * c.v; m.velocity[1] = Math.tan(c.pitch) * c.v; m.velocity[2] = c.uz * c.v; m.speed = c.v;
    }
  }
  unbox(c) { if (!c.box) return; const m = this.g.movers, i = m.indexOf(c.box); if (i >= 0) m.splice(i, 1); c.box = null; }

  shine(g) {
    if (!g.lights) return; while (this.beams.length < BEAMS) this.beams.push(g.lights.add({ pos: [0, -1e4, 0], dir: [0, -0.1, 1], cone: BEAM.cone, even: BEAM.even, color: [1, 0.9, 0.74], lumen: BEAM.lumen, reach: BEAM.reach, on: false }));
    const near = g.night > 0.05 ? this.cars.filter((c) => !c.K.bike && c.dist < 180 && (c.seen || c.dist < 40)).sort((a, b) => a.dist - b.dist) : [];
    for (const c of this.cars) c.beam = false;
    this.beams.forEach((l, i) => { const c = near[i]; l.on = !!c; if (!c) return; c.beam = true; const k = c.K.head[2] + 0.25, t = Math.tan(c.pitch); l.pos = [c.x + c.ux * k, c.y + 0.68 + t * k, c.z + c.uz * k]; l.dir = [c.ux, t - BEAM.down, c.uz]; });
  }

  sound(g) {
    if (!g.audio?.source) return; const near = this.cars.filter((c) => c.dist < HEARD && !c.K.bike).sort((a, b) => a.dist - b.dist).slice(0, VOICES);
    for (const c of this.cars) { const k = near.includes(c); if (k && !c.voice) c.voice = g.audio.source('car'); if (!k && c.voice) { c.voice.stop(); c.voice = null; } if (c.voice) { c.voice.setPosition(c.x, c.y + 0.6, c.z); c.voice.setSpeed(c.v); if (c.honk && 'horn' in c.voice.K.signals) c.voice.signal('horn'); } c.honk = false; }
  }

  drawMoving(g, view) { if (view.kind === 'main') this.hidden = view.hidden; if (!this.sim) return; this.drawing.draw(view); if (view.kind === 'main') this.far.draw(view, false); }
  draw(g, view) { if (this.sim && view.kind === 'main') this.boats.draw(g, view); }
  drawAfter(g, view) { if (this.sim && g.night > 0.01) { this.drawing.drawPools(g, view, this.cars); this.drawing.drawLamps(g, view, this.cars, this.boats); this.far.draw(view, true); } }
}
