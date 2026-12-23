// The body of the Meszelo as numbers: how he stands, walks, bends and swings.  No graphics, so it runs in Node.
//
// From the outside come his place, direction and speed, and what he is doing (enemy_moves.js turns that into a pose: some twenty
// numbers).  Here the pose becomes a body: every number follows on a spring, so that nothing starts or stops at once;
//   - the skirt hangs on GUIDES chains of bristles from the binding to the ground.  Their tips are feet: they stay where they stand
//     until it is their turn to step.  So the skirt rolls over the ground and never glides.  Hundreds of drawn bristles lie between them.
//   - the pole is an elastic rod: it lags, overshoots and sways on
//   - the bucket is a pendulum on its hook, with lime that sways in it
// All positions are relative to his place on the ground, in metres: x east, y up, z south.  Heading 0 looks north, clockwise.
import { clamp, lerp, smooth, wrapAngle } from '../core/math.js';
import { POSE, move } from './enemy_moves.js';

export const GUIDES = 18, TAILS = 2, NODES = 6, POLE_NODES = 8, WIDTH = 8;     // WIDTH: numbers of points in a row of the texture
export const ROW = { tails: GUIDES, axis: GUIDES + TAILS, pole: GUIDES + TAILS + 1, front: GUIDES + TAILS + 2, bones: GUIDES + TAILS + 3 }, ROWS = ROW.bones + 3;
export const BONE = { head: 0, hat: 1, bucket: 2, lime: 3, bail: 4, hook: 5 };              // stiff parts, two in a row of the texture
export const SIZE = {
  bristle: 3.78, waist: 0.88, rest: 3.25,                          // length of the bristles, radius of the binding, its height when he stands
  hem: 2.3, spread: 0.8,                                           // radius of the hem when he stands, and how much it grows for each metre he presses down
  socket: 1.05, pole: 5.3,                                         // where the pole starts above the binding, its length
  hook: 0.80, arm: 0.62, hang: 1.18,                               // the bucket: place of its hook along the pole, how far it sticks out, length of the rope
  bucket: 0.46, pivot: 0.30, tail: 1.5,                            // half the height of the bucket; its handle is fixed so far above its middle
};
export const REACH = { side: 9, down: 14, up: 14 };                // nothing of him is ever farther from his place than this, metres
const STEP = 1 / 60, MOST = 8;                                     // the body moves in steps of this length, at most so many at once
const TAU = 2 * Math.PI, G = 9.81;
const WRUNG = 0.95;                                                // radians between head and hem
const WADDLE = 0.10;                                               // radians to each side at every step
const SWING = 0.36;                                                // share of a step cycle in which a bristle is in the air
const LIES = { pole: 0.13, hat: 0.42 };                            // so far above the street the pole and the middle of the hat come to rest, metres

// Names of the numbers of a pose -> their place in the arrays.
const K = Object.fromEntries(Object.keys(POSE).map((k, i) => [k, i])), COUNT = Object.keys(POSE).length;

export class Rig {
  constructor() {
    this.x = new Float64Array(COUNT); this.v = new Float64Array(COUNT); this.want = { ...POSE };
    Object.values(POSE).forEach((v, i) => { this.x[i] = v; });
    this.pos = [0, 0, 0]; this.heading = 0; this.vel = [0, 0]; this.time = 0; this.rest = 0;
    this.phase = 0; this.pace = 0; this.spin = 0; this.name = null;
    this.guide = Array.from({ length: GUIDES }, (_, i) => {
      const a = i / GUIDES * TAU, s = Math.sin(a), c = Math.cos(a), both = Math.abs(s) < 0.5;             // both: in front and behind the skirt steps with either side
      return { a, s, c, both, off: both ? 0.25 : (s > 0 ? 0 : 0.5) - 0.05 * c, foot: [0, 0, 0], from: [0, 0, 0], air: -1, floor: 0 };
    });
    this.n = new Float64Array((GUIDES + TAILS) * NODES * 3); this.nv = new Float64Array(this.n.length); this.nt = new Float64Array(this.n.length);    // points of the chains, their speed, where they want to be
    this.pole = new Float64Array(POLE_NODES * 3); this.bend = [0, 0]; this.bendV = [0, 0]; this.wob = [0, 0]; this.wobV = [0, 0];
    this.frame = { u: [0, 1, 0], f: [0, 0, -1], r: [1, 0, 0] }; this.waist = [0, SIZE.rest, 0]; this.midWas = null; this.midV = [0, 0, 0];
    this.pail = { p: [0, 5, -1], v: [0, 0, 0], u: [0, 1, 0], up: [0, 1, 0], n: [0, 1, 0], nv: [0, 0, 0], front: [0, 0, -1], fore: [0, 0, -1] };
    this.hat = { tilt: [0, 0], v: [0, 0], was: null };
    this.tip = { p: [0, 10, 0], u: [0, 1, 0], f: [0, 0, -1] }; this.hook = [0, 8, 0];
    this.slops = [];                                               // lime that has just been lost: [x, y, z, vx, vy, vz], emptied by whoever draws it
    this.steps = 0;                                                // counts the steps of both sides, for the sound
    this.fresh = true;
  }

  // at: {pos, heading, vel: [x, z] m/s}; act: {name, t, ...} (see enemy_moves.js); ground(x, z) -> height above the sea
  update(dt, at, act, ground) {
    const jump = Math.hypot(at.pos[0] - this.pos[0], at.pos[1] - this.pos[1], at.pos[2] - this.pos[2]) > 6;
    if (this.fresh || jump) this.settle(at, act, ground);
    this.rest = Math.min(this.rest + dt, STEP * MOST);
    const n = Math.floor(this.rest / STEP + 1e-9), from = this.pos, turn = wrapAngle(at.heading - this.heading), h0 = this.heading, all = this.rest; if (!n) return;
    this.rest -= n * STEP;
    for (let i = 1; i <= n; i++) {
      const k = Math.min(1, i * STEP / all);                       // `at` is where he is now, a little after the last step
      this.shift([lerp(from[0], at.pos[0], k), lerp(from[1], at.pos[1], k), lerp(from[2], at.pos[2], k)]);
      this.heading = h0 + turn * k; this.vel = at.vel;
      this.step({ ...act, t: act.t - (n - i) * STEP }, ground);
    }
  }

  // Everything that has a place in the world stays where it is when he moves on.
  shift(p) {
    const d = [this.pos[0] - p[0], this.pos[1] - p[1], this.pos[2] - p[2]]; this.pos = p;
    if (!d[0] && !d[1] && !d[2]) return;
    const add = (v) => { v[0] += d[0]; v[1] += d[1]; v[2] += d[2]; };
    for (const g of this.guide) { add(g.foot); add(g.from); g.floor += d[1]; }
    for (let i = 0; i < this.n.length; i += 3) { this.n[i] += d[0]; this.n[i + 1] += d[1]; this.n[i + 2] += d[2]; }
    add(this.pail.p); if (this.midWas) add(this.midWas); if (this.hat.was) add(this.hat.was);
  }

  settle(at, act, ground) {                                        // stand here at once, without any motion left over
    this.pos = [...at.pos]; this.heading = at.heading; this.vel = [0, 0]; this.fresh = false;
    move(act, this.want, this); for (const k in K) { this.x[K[k]] = this.want[k]; this.v[K[k]] = 0; }
    for (const g of this.guide) { const a = this.heading + g.a, x = Math.sin(a) * SIZE.hem, z = -Math.cos(a) * SIZE.hem; g.floor = ground(this.pos[0] + x, this.pos[2] + z) - this.pos[1]; g.foot = [x, g.floor, z]; g.air = -1; }
    this.bend = [this.want.poleF, this.want.poleS]; this.bendV = [0, 0]; this.wob = [0, 0]; this.wobV = [0, 0]; this.midWas = null; this.hat.was = null; this.hat.tilt = [0, 0]; this.hat.v = [0, 0]; this.nv.fill(0);
    this.posture(); this.chains(true, ground); this.rod(0, ground); const p = this.pail; p.p = [this.hook[0], this.hook[1] - SIZE.hang, this.hook[2]]; p.v = [0, 0, 0]; p.n = [0, 1, 0]; p.nv = [0, 0, 0];
    for (let t = 0; t < TAILS; t++) this.tail(t, true);
    for (let i = 0; i < 40; i++) this.step({ ...act }, ground);
    this.slops.length = 0;
  }

  step(act, ground) {
    this.time += STEP; if (act.wallAt) this.wallAt = act.wallAt;
    const w = this.want, { x, v } = this; move(act, w);
    if (act.name !== this.name) { this.name = act.name; const k = TAU * Math.round(x[K.twist] / TAU); x[K.twist] -= k; this.spin -= k; }      // whole turns are over when the act is over
    const o = TAU * w.rate, c = 2 * w.damp * o;
    for (const k in K) { const i = K[k]; v[i] += (o * o * (w[k] - x[i]) - c * v[i]) * STEP; x[i] += v[i] * STEP; }
    // the tips of the bristles turn with the head only when they are dragged, or when he is wrung more than WRUNG
    this.spin += ((w.drag > 0.5 ? x[K.twist] : 0) - this.spin) * (1 - Math.exp(-(w.drag > 0.5 ? 14 : 1.5) * STEP)); this.spin = clamp(this.spin, x[K.twist] - WRUNG, x[K.twist] + WRUNG);
    this.gait(ground); this.posture(); this.chains(false, ground); this.rod(STEP, ground); this.bucket(act); this.cap();
    for (let t = 0; t < TAILS; t++) this.tail(t, false);
  }

  get(name) { return this.x[K[name]]; }
  // A push that the springs answer: name of a number of the pose, change of its speed.
  kick(name, dv) { this.v[K[name]] += dv; }
  knock(f, s) { this.bendV[0] += f; this.bendV[1] += s; }          // the pole alone

  // Radius of the hem on the ground for the present height of the waist.
  get hem() { const y = this.get('y'); return Math.max(0.5, (SIZE.hem + (SIZE.rest - y) * SIZE.spread) * this.get('hem')); }

  // ---- steps ----
  gait(ground) {
    const v = Math.hypot(...this.vel), { x } = this, sf = Math.sin(this.heading), cf = Math.cos(this.heading), dragged = this.want.drag > 0.5, ride = x[K.ride], wall = x[K.wall], sink = x[K.sink], r = this.hem, side = x[K.side], trail = clamp(x[K.trail], 0, 1);
    let late = 0; this.swing = 0;
    const stride = clamp(1.1 + 0.62 * v, 1.1, 3.4), cycle = v > 0.15 ? v / stride : 0;                       // metres and cycles per second: both sides step once
    const free = dragged || ride > 0.04 || wall > 0.02 || sink > 0.02 || trail > 0.02;
    this.pace = free ? 0 : Math.max(cycle, this.restless ? 0.85 : 0);
    const before = this.phase; this.phase = (this.phase + this.pace * STEP) % 1;
    if (this.pace && (before < 0.4) !== (this.phase < 0.4)) this.steps++;
    for (const g of this.guide) {
      const a = this.heading + this.spin + g.a, sa = Math.sin(a), ca = Math.cos(a), f = g.foot;
      let hx = sa * r + cf * side, hz = -ca * r + sf * side;       // where this foot belongs now
      if (free) {
        // no steps: the tips are dragged along, hang in the air, press against a wall, or lie behind him
        let hy = g.floor, keen = dragged ? 11 : 13;
        if (ride > 0.04 || sink > 0.02) { const k = smooth(0.04, 0.6, ride + sink); hx = lerp(hx, sa * SIZE.hem * 0.52 * x[K.hem], k); hz = lerp(hz, -ca * SIZE.hem * 0.52 * x[K.hem], k); hy = lerp(g.floor, 0, k) + ride - sink; }
        if (trail > 0.02) { const l = 1.35 * g.s, b = -2.1 - 0.35 * (1 - g.c); hx = lerp(hx, sf * b + cf * l, trail); hz = lerp(hz, -cf * b + sf * l, trail); hy = lerp(hy, g.floor + 0.05 + 0.75 * (1 - g.c), trail); }
        if (wall > 0.02 && this.wallAt) { const { p, n } = this.wallAt, q = r * 1.05, along = q * Math.sin(g.a), high = -q * Math.cos(g.a); hx = lerp(hx, p[0] - this.pos[0] - n[1] * along, wall); hz = lerp(hz, p[1] - this.pos[2] + n[0] * along, wall); hy = lerp(hy, x[K.wallH] + high, wall); keen = 17; }
        const q = 1 - Math.exp(-keen * STEP), was = [f[0], f[1], f[2]]; f[0] += (hx - f[0]) * q; f[1] += (hy - f[1]) * q; f[2] += (hz - f[2]) * q;
        g.air = -1; g.rub = Math.hypot(f[0] - was[0], f[2] - was[2]) / STEP;
        if ((this.tick = (this.tick ?? 0) + 1) % 7 === 0 || dragged && g.rub > 3) g.floor = ground(this.pos[0] + f[0], this.pos[2] + f[2]) - this.pos[1];
        if (!wall && sink < 0.02 && f[1] < g.floor) f[1] = g.floor;
        continue;
      }
      g.rub = 0;
      const u = (this.phase - g.off + 2) % 1, w = g.both ? (u % 0.5) / (SWING * 0.7) : u / SWING;
      if (w < 1 && this.pace) {                                    // in the air: from where it stood to where it will be needed
        if (g.air < 0) { g.from = [f[0], f[1], f[2]]; }
        g.air = w;
        const lead = Math.min(1.1, v * (g.both ? 0.5 : 1) * (1 - SWING) / Math.max(this.pace, 0.3) * 0.5), l = v > 0.01 ? lead / v : 0, e = w * w * (3 - 2 * w), lift = (0.20 + 0.07 * Math.min(v, 4)) * (g.both ? 0.6 : 1);
        const tx = hx + this.vel[0] * l, tz = hz + this.vel[1] * l;
        f[0] = lerp(g.from[0], tx, e); f[2] = lerp(g.from[2], tz, e); f[1] = lerp(g.from[1], g.floor, e) + lift * Math.sin(Math.PI * w);
        this.swing += Math.sin(Math.PI * w) / GUIDES;
      } else {
        if (g.air >= 0) { g.air = -1; g.floor = ground(this.pos[0] + f[0], this.pos[2] + f[2]) - this.pos[1]; }
        f[1] = lerp(f[1], g.floor, 0.4);
        const e = Math.hypot(f[0] - hx, f[2] - hz); late = Math.max(late, e);
        if (e > 1.7) { const k = 1.7 / e; f[0] = hx + (f[0] - hx) * k; f[2] = hz + (f[2] - hz) * k; }      // torn along
      }
    }
    if (!free) this.restless = v < 0.3 && (this.restless ? late > 0.12 : late > 0.42);                     // standing badly after a turn: a few small steps
    this.moving = free ? 0 : this.pace ? Math.min(1, 0.45 + v * 0.35) : 0;
  }

  // ---- the binding and the head: a place and three directions ----
  posture() {
    const { x } = this, m = this.moving ?? 0, p = this.phase * TAU, quick = Math.min(1, Math.hypot(...this.vel) / 3);
    // he waddles: over to the side that stands, up while the other one swings, down when it lands
    const over = Math.cos(p - TAU * 0.19) * m, bob = Math.cos(2 * (p - TAU * 0.19)) * m, sh = this.want.shake;
    const shiver = (k) => sh * Math.sin(this.time * TAU * (11 + k * 2.3) + k);
    const yaw = this.heading + x[K.twist] + 0.16 * m * Math.sin(p - TAU * 0.19), pitch = x[K.pitch] + 0.05 * m * quick + shiver(1) * 0.12, roll = x[K.roll] - WADDLE * over + shiver(2) * 0.12; this.sway = -WADDLE * over;
    const sf = Math.sin(this.heading), cf = Math.cos(this.heading), lf = x[K.leanF] + 0.10 * m * quick, ls = x[K.leanS] + x[K.side] * 0.8 - 0.30 * over;
    this.waist = [sf * lf + cf * ls + shiver(3) * 0.1, Math.max(0.35, x[K.y] + 0.09 * bob) + x[K.ride] - x[K.sink], -cf * lf + sf * ls + shiver(4) * 0.1];
    let f = [Math.sin(yaw), 0, -Math.cos(yaw)], r = [Math.cos(yaw), 0, Math.sin(yaw)];
    const cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
    const u1 = [f[0] * sp, cp, f[2] * sp]; f = [f[0] * cp, -sp, f[2] * cp];
    let u = [u1[0] * cr + r[0] * sr, u1[1] * cr, u1[2] * cr + r[2] * sr]; r = [r[0] * cr - u1[0] * sr, -u1[1] * sr, r[2] * cr - u1[2] * sr];
    const wall = x[K.wall];
    if (wall > 0.01 && this.wallAt) {                              // against a wall: the binding stands off the wall, the head points away from it and up
      const { p: q, n } = this.wallAt, off = 0.62 * x[K.y] + 0.3, w = [q[0] - this.pos[0] + n[0] * off, x[K.wallH] + 0.55 * x[K.y] - 0.2, q[1] - this.pos[2] + n[1] * off];
      const up = unit([n[0] * 0.72 + shiver(5) * 0.1, 0.70, n[1] * 0.72]), side = unit(cross(up, [-n[0], 0, -n[1]])), fr = cross(up, side);
      this.waist = this.waist.map((a, i) => lerp(a, w[i], wall));
      u = unit(u.map((a, i) => lerp(a, up[i], wall))); f = unit(f.map((a, i) => lerp(a, -fr[i], wall))); const d = dot(f, u); f = unit(f.map((a, i) => a - u[i] * d)); r = cross(f, u);
    }
    this.frame = { u, f, r };
  }

  // ---- bristles ----
  chains(first, ground) {
    const { u, f, r } = this.frame, { x, n, nv, nt, waist: W } = this, L = SIZE.bristle, puff = x[K.puff], limp = clamp(x[K.limp], 0, 1), air = this.get('ride') > 0.1 || this.get('sink') > 0.1;
    for (let i = 0; i < GUIDES; i++) {
      const g = this.guide[i], q = [0, 0, 0], a = [0, 0, 0], F = g.foot;
      for (let k = 0; k < 3; k++) { a[k] = r[k] * g.s + f[k] * g.c; q[k] = W[k] + a[k] * SIZE.waist - u[k] * 0.12; }
      const c = [F[0] - q[0], F[1] - q[1], F[2] - q[2]], l = Math.hypot(...c) || 1e-6;
      // what is left of the length makes the curve: pressed bristles flare out at the hem, bristling ones bulge in the middle
      const spare = Math.max(0, L - l), sag = 4 * Math.sqrt(3 * l * spare / 8) * (1 - 2 * puff) * (air ? 0.4 : 1) * (1 - 0.5 * limp);
      const e = c[1] / l, out = [a[0] - c[0] / l * dot(a, c) / l, a[1] - e * dot(a, c) / l, a[2] - c[2] / l * dot(a, c) / l], ol = Math.hypot(...out) || 1, bow = 0.55 * puff * L;
      for (let j = 0; j < NODES; j++) {
        const s = j / (NODES - 1), o = (i * NODES + j) * 3, s2 = s * s, s3 = s2 * s, h0 = 2 * s3 - 3 * s2 + 1, h1 = s3 - 2 * s2 + s, h2 = 3 * s2 - 2 * s3, h3 = s3 - s2;
        const soft = lerp(5.2, 1.7, s) * (1 - 0.35 * limp), w = TAU * soft, z = 2 * 0.42 * w;
        for (let k = 0; k < 3; k++) {
          const t0 = c[k] + (-u[k] * 0.35 - out[k] / ol) * sag * 0.9 + out[k] / ol * bow, t1 = c[k] + out[k] / ol * (sag - bow), t = q[k] * h0 + t0 * h1 + F[k] * h2 + t1 * h3, old = nt[o + k];
          nt[o + k] = t;
          if (first || j === 0) { n[o + k] = t; nv[o + k] = 0; continue; }
          if (j === NODES - 1 && !air) { nv[o + k] = (t - n[o + k]) / STEP; n[o + k] = t; continue; }            // the tip is where the foot is
          const vt = clamp((t - old) / STEP, -14, 14) * 0.55;       // the chains know only a part of the speed of their aim, so they hang back
          nv[o + k] += (w * w * (t - n[o + k]) - z * (nv[o + k] - vt)) * STEP; n[o + k] += nv[o + k] * STEP;
        }
        if (j) {                                                   // not farther from its place than this, and not in the ground
          const dx = n[o] - nt[o], dy = n[o + 1] - nt[o + 1], dz = n[o + 2] - nt[o + 2], d = Math.hypot(dx, dy, dz), most = 0.95 * s;
          if (d > most) { const k = most / d; n[o] = nt[o] + dx * k; n[o + 1] = nt[o + 1] + dy * k; n[o + 2] = nt[o + 2] + dz * k; }
          if (!(x[K.sink] > 0.02) && n[o + 1] < g.floor + 0.04) { n[o + 1] = g.floor + 0.04; if (nv[o + 1] < 0) nv[o + 1] = 0; }
        }
      }
    }
  }

  // ---- pole, hook and hat ----
  rod(dt, ground) {
    const { u, f, r } = this.frame, { x, bend, bendV, wob, wobV, pole } = this, base = this.waist.map((v, k) => v + u[k] * SIZE.socket), L = SIZE.pole;
    if (dt) {
      // the middle of the pole feels every change of speed of what carries it; like a bird he tries to hold his head still while he waddles
      const mid = base.map((v, k) => v + u[k] * L * 0.62), was = this.midWas ?? mid, vel = mid.map((v, k) => (v - was[k]) / dt), acc = vel.map((v, k) => clamp((v - this.midV[k]) / dt, -60, 60));
      this.midV = vel; this.midWas = mid;
      const w = TAU * 0.98, stiff = [x[K.poleF], x[K.poleS] - 2.1 * this.sway], push = [dot(acc, f), dot(acc, r)];
      for (let k = 0; k < 2; k++) {
        bendV[k] += (w * w * (stiff[k] - bend[k]) * this.want.grip - 2 * 0.20 * w * bendV[k] * (0.4 + 0.6 * this.want.grip) - push[k] / (L * 0.62) * 0.55) * dt; bend[k] = clamp(bend[k] + bendV[k] * dt, -2.9, 2.9);
        const w2 = TAU * 3.4; wobV[k] += (-w2 * w2 * wob[k] - 2 * 0.10 * w2 * wobV[k] - push[k] * 0.05) * dt; wob[k] = clamp(wob[k] + wobV[k] * dt, -0.35, 0.35);
      }
    }
    const A = Math.hypot(...bend), e = A > 1e-5 ? f.map((v, k) => (v * bend[0] + r[k] * bend[1]) / A) : f, W = Math.hypot(...wob), ew = W > 1e-5 ? f.map((v, k) => (v * wob[0] + r[k] * wob[1]) / W) : f, power = 0.9 + 2.4 * clamp(x[K.curl], 0, 1);
    const p = [...base], seg = L / (POLE_NODES - 1), dir = (s) => { const a = A * Math.pow(s, power), c = Math.cos(a), q = Math.sin(a), b = W * Math.sin(s * TAU); return unit([0, 1, 2].map((k) => u[k] * c + e[k] * q + ew[k] * b)); };
    for (let i = 0; i < POLE_NODES; i++) { pole.set(p, i * 3); if (i < POLE_NODES - 1) { const d = dir((i + 0.5) / (POLE_NODES - 1)); for (let k = 0; k < 3; k++) p[k] += d[k] * seg; } }
    if (Math.min(pole[13], pole[22]) < 1.5 && x[K.sink] < 0.02) {  // it lies down: on the street, not in it
      const end = ground(this.pos[0] + pole[21], this.pos[2] + pole[23]) - this.pos[1];
      for (let i = 0; i < POLE_NODES; i++) { const t = i / (POLE_NODES - 1); pole[i * 3 + 1] = Math.max(pole[i * 3 + 1], end * t + lerp(LIES.pole, LIES.hat, t * t * t)); }
    }
    // the front of the pole at s: turned along with the bend, so that it does not flip when the pole hangs down
    const front = this.front = (s) => { const d = dir(s), a = A * Math.pow(s, power), q = dot(f, e), c = Math.cos(a) - 1, h = f.map((v, k) => v + q * (e[k] * c - u[k] * Math.sin(a))), o = dot(h, d); return unit(h.map((v, k) => v - d[k] * o)); };
    this.tip = { p: [pole[21], pole[22], pole[23]], u: dir(1), f: front(1) };
    const h = SIZE.hook * (POLE_NODES - 1), i = Math.floor(h), t = h - i, ff = front(SIZE.hook), dd = dir(SIZE.hook);
    this.hook = [0, 1, 2].map((k) => lerp(pole[i * 3 + k], pole[i * 3 + 3 + k], t) + ff[k] * SIZE.arm + dd[k] * 0.1); this.arm = { f: ff, u: dd, p: [0, 1, 2].map((k) => lerp(pole[i * 3 + k], pole[i * 3 + 3 + k], t)) };
  }

  // The hat sits loosely: it leans against every motion of the tip.
  cap() {
    const h = this.hat, p = this.tip.p, was = h.was ?? p, v = p.map((a, k) => clamp((a - was[k]) / STEP, -20, 20)); h.was = [...p];
    const { f, u } = this.tip, r = cross(f, u), w = TAU * 2.6, want = [-dot(v, f) * 0.05, -dot(v, r) * 0.05];
    for (let k = 0; k < 2; k++) { h.v[k] += (w * w * (clamp(want[k], -0.5, 0.5) - h.tilt[k]) - 2 * 0.3 * w * h.v[k]) * STEP; h.tilt[k] += h.v[k] * STEP; }
  }

  // ---- bucket ----
  bucket(act) {
    const b = this.pail, H = this.hook, was = [...b.p], pour = this.x[K.pour], floor = Math.min(...this.guide.map((g) => g.floor)), vw = [...b.v];
    b.v[1] -= G * 2.2 * STEP; const q = Math.exp(-1.5 * STEP); for (let k = 0; k < 3; k++) { b.v[k] *= q; b.p[k] += b.v[k] * STEP; }
    for (let it = 0; it < 2; it++) {
      let d = b.p.map((v, k) => v - H[k]), l = Math.hypot(...d) || 1e-6; for (let k = 0; k < 3; k++) b.p[k] = H[k] + d[k] / l * SIZE.hang;
      // it does not swing through the pole or the head
      const c = this.waist, { u } = this.frame; d = b.p.map((v, k) => v - c[k]); const t = clamp(dot(d, u), 0, 4), e = d.map((v, k) => v - u[k] * t), m = Math.hypot(...e), least = t < 1.6 ? SIZE.waist + 0.75 : 0.62;
      if (m < least && m > 1e-4) for (let k = 0; k < 3; k++) b.p[k] += e[k] / m * (least - m);
      if (!(this.x[K.sink] > 0.02) && b.p[1] < floor + SIZE.bucket) b.p[1] = floor + SIZE.bucket;
    }
    for (let k = 0; k < 3; k++) b.v[k] = clamp((b.p[k] - was[k]) / STEP, -25, 25);
    b.u = unit(H.map((v, k) => v - b.p[k])); const a = this.arm.f, side = dot(a, b.u); b.front = unit(a.map((v, k) => v - b.u[k] * side + 1e-6)); b.up = b.u; b.fore = b.front;
    if (Math.abs(pour) > 0.01) { const c = Math.cos(pour), s = Math.sin(pour), u0 = b.u, f0 = b.front; b.u = u0.map((v, k) => v * c + f0[k] * s); b.front = f0.map((v, k) => v * c - u0[k] * s); }
    // the lime in it stays level, or rather tries to
    const acc = b.v.map((v, k) => clamp((v - vw[k]) / STEP, -30, 30)), level = unit([acc[0] * 0.5, acc[1] * 0.4 + G * 2.2, acc[2] * 0.5]), w = TAU * 1.7;
    for (let k = 0; k < 3; k++) { b.nv[k] += (w * w * (level[k] - b.n[k]) - 2 * 0.16 * w * b.nv[k]) * STEP; b.n[k] += b.nv[k] * STEP; }
    b.n = unit(b.n);
    const over = Math.acos(clamp(dot(b.n, b.u), -1, 1)); this.wait = Math.max(0, (this.wait ?? 0) - STEP);
    if (over > 0.40 && this.wait <= 0 && this.slops.length < 24) {  // it slops over on the low side of the rim
      const low = b.n.map((v, k) => v - b.u[k] * dot(b.n, b.u)), l = Math.hypot(...low) || 1, much = pour > 0.6 ? 0.018 : 0.11 / (0.4 + over);
      this.slops.push([...b.p.map((v, k) => v + b.u[k] * 0.42 + low[k] / l * 0.40), ...b.v.map((v, k) => v * 0.55 + low[k] / l * 1.3 + (k === 1 ? 0.6 : 0))]); this.wait = much;
    }
  }

  // The loose ends of the string with which he is bound, like the bow of an apron.
  tail(t, first) {
    const { u, f, r } = this.frame, { n, nv, waist: W } = this, a = Math.PI + (t ? 0.24 : -0.20), sa = Math.sin(a), ca = Math.cos(a), len = SIZE.tail * (t ? 0.8 : 1) / (NODES - 1), hem = this.hem, y0 = W[1];
    const root = W.map((v, k) => v + (r[k] * sa + f[k] * ca) * (SIZE.waist + 0.14) - u[k] * 0.02), at = (j) => ((GUIDES + t) * NODES + j) * 3;
    for (let j = 0; j < NODES; j++) {
      const o = at(j);
      if (j === 0) { n.set(root, o); continue; }
      if (first) { for (let k = 0; k < 3; k++) n[o + k] = root[k] + (r[k] * sa + f[k] * ca) * 0.1 * j - (k === 1 ? len * j : 0); nv.fill(0, o, o + 3); continue; }
      const was = [n[o], n[o + 1], n[o + 2]], c = Math.exp(-1.6 * STEP); nv[o + 1] -= G * STEP;
      for (let k = 0; k < 3; k++) { nv[o + k] *= c; n[o + k] += nv[o + k] * STEP; }
      const d = [n[o] - n[o - 3], n[o + 1] - n[o - 2], n[o + 2] - n[o - 1]], l = Math.hypot(...d) || 1e-6; for (let k = 0; k < 3; k++) n[o + k] = n[o - 3 + k] + d[k] / l * len;
      // outside the skirt, which is wider the lower one looks
      const dx = n[o] - W[0] * 0.5, dz = n[o + 2] - W[2] * 0.5, e = Math.hypot(dx, dz) || 1e-6, least = lerp(SIZE.waist + 0.12, hem, clamp((y0 - n[o + 1]) / Math.max(1, y0), 0, 1) ** 1.4) + 0.08;
      if (e < least) { n[o] += dx / e * (least - e); n[o + 2] += dz / e * (least - e); }
      for (let k = 0; k < 3; k++) nv[o + k] = clamp((n[o + k] - was[k]) / STEP, -18, 18);
    }
  }

  // ---- for the others ----
  // The numbers of the drawing: one row for each chain, then the middle of the skirt, the pole and the stiff parts.
  write(d) {
    const { n, pole } = this, mean = new Float64Array(NODES * 3);
    for (let i = 0; i < GUIDES + TAILS; i++) for (let j = 0; j < NODES; j++) {
      const o = (i * NODES + j) * 3, q = (i * WIDTH + j) * 4; d[q] = n[o]; d[q + 1] = n[o + 1]; d[q + 2] = n[o + 2];
      if (i < GUIDES) for (let k = 0; k < 3; k++) mean[j * 3 + k] += n[o + k] / GUIDES;
    }
    for (let j = 0; j < NODES; j++) for (let k = 0; k < 3; k++) d[(ROW.axis * WIDTH + j) * 4 + k] = mean[j * 3 + k];
    for (let j = 0; j < POLE_NODES; j++) for (let k = 0; k < 3; k++) d[(ROW.pole * WIDTH + j) * 4 + k] = pole[j * 3 + k];
    const put = (b, r, u, f, p) => { const q = (ROW.bones * WIDTH + b * 4) * 4; for (let k = 0; k < 3; k++) { d[q + k] = r[k]; d[q + 4 + k] = u[k]; d[q + 8 + k] = -f[k]; d[q + 12 + k] = p[k]; } };
    const { r, u, f } = this.frame; put(BONE.head, r, u, f, this.waist);
    const h = this.hat, t = this.tip, tr = cross(t.f, t.u), hu = unit(t.u.map((v, k) => v + t.f[k] * (h.tilt[0] + this.get('hatF')) + tr[k] * h.tilt[1])), hf0 = dot(t.f, hu), h0 = unit(t.f.map((v, k) => v - hu[k] * hf0)), hr = cross(h0, hu), ht = this.get('hatT'), hf = h0.map((v, k) => v * Math.cos(ht) + hr[k] * Math.sin(ht));
    put(BONE.hat, cross(hf, hu), hu, hf, t.p.map((v, k) => v + t.u[k] * Math.max(0, this.get('hat'))));
    for (let j = 0; j < POLE_NODES; j++) { const v = this.front(j / (POLE_NODES - 1)); for (let k = 0; k < 3; k++) d[(ROW.front * WIDTH + j) * 4 + k] = v[k]; }
    const a = this.arm; put(BONE.hook, cross(a.f, a.u), a.u, a.f, a.p);
    const b = this.pail, at = b.p.map((v, k) => v + (b.up[k] - b.u[k]) * SIZE.pivot); put(BONE.bucket, cross(b.front, b.u), b.u, b.front, at); put(BONE.bail, cross(b.fore, b.up), b.up, b.fore, this.hook);
    const ln = dot(b.n, b.u) > 0.25 ? b.n : b.u, lf0 = dot(b.front, ln), lf = unit(b.front.map((v, k) => v - ln[k] * lf0)); put(BONE.lime, cross(lf, ln), ln, lf, at);
    return d;
  }

  world(p) { return [this.pos[0] + p[0], this.pos[1] + p[1], this.pos[2] + p[2]]; }
  get top() { const { u } = this.frame; return this.waist[1] + Math.max(0.55, u[1] * 1.15); }                 // height of the head above his place: what one has to jump over
}

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

// What is drawn: the body between two of its steps, one step late.  Pictures do not come in time with the steps, and without this he would halt in some of
// them and jump in others, on fast screens in every second one.
export class Shown {
  constructor() { const state = () => ({ data: new Float32Array(ROWS * WIDTH * 4), pos: [0, 0, 0], time: 0 }); this.data = new Float32Array(ROWS * WIDTH * 4); this.pos = [0, 0, 0]; this.last = state(); this.next = state(); }
  // Returns true when he stands somewhere else all of a sudden, and nothing lies between.
  take(rig, fresh) {
    const jump = fresh || Math.hypot(rig.pos[0] - this.next.pos[0], rig.pos[2] - this.next.pos[2]) > 6;
    if (jump || rig.time !== this.next.time) { const s = this.last; this.last = this.next; this.next = s; rig.write(s.data); s.time = rig.time; for (let k = 0; k < 3; k++) s.pos[k] = rig.pos[k]; }
    const { last, next, data, pos } = this, u = jump ? 1 : clamp((rig.time + rig.rest - STEP - last.time) / (next.time - last.time), 0, 1);
    if (jump) { last.data.set(next.data); last.time = next.time - STEP; for (let k = 0; k < 3; k++) last.pos[k] = next.pos[k]; }
    for (let i = 0; i < data.length; i++) data[i] = last.data[i] + (next.data[i] - last.data[i]) * u;
    for (let k = 0; k < 3; k++) pos[k] = last.pos[k] + (next.pos[k] - last.pos[k]) * u;
    return jump;
  }
}
