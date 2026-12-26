// Motion of one vehicle: from its plan (transit_worker.js) to the places of its bodies.  No drawing, no browser: tests/transit.test.mjs runs this in node.
//
// A vehicle has a clock of its own that normally shows the time of the timetable.  When something stands in its way this clock runs slower or stops, and the vehicle is late;
// later it makes up for that with a clock that is a little too fast and with shorter stops.  So it always stays on its path and always comes to a stop where a stop is.
import { Timetable } from './transit_decoder.js';
import { clamp } from '../core/math.js';

const EMPTY = 4, FROM_REAR = 8, BACKWARDS = 16;                    // flags of a leg (docs/sources/transit.md); FROM_REAR is already in the distances of the plan
const COMES = 1, GOES = 2;
const HURRY = 1.12, DWELL_HURRY = 2.5;                             // clock of a late vehicle, on its way and at a stop
const START = 1.0, BRAKE = 1.3, EMERGENCY = { rail: 3, bus: 5, trolley: 5 };                     // m/s2
const PATIENCE = 5, CREEP = 0.6;                                   // after so many seconds in front of somebody a vehicle pushes him along, m/s
const DOOR = { after: 0.7, before: 2.6, speed: 1.1, wait: 45 };    // seconds after the stop, before the start; shares per second; seconds before the first departure

export class Way {
  constructor(w) { Object.assign(this, w); this.n = w.s.length; }

  seek(d, i) {                                                     // number of the piece in which d lies; i: where to begin to look
    const { s, n } = this; if (i > n - 2) i = n - 2;
    if (Math.abs(d - s[i]) > 200) { let lo = 0, hi = n - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m] <= d) lo = m; else hi = m; } return lo; }
    while (i > 0 && s[i] > d) i--; while (i < n - 2 && s[i + 1] <= d) i++;
    return i;
  }

  // Point at a distance; beyond the ends straight on.  Returns the number of the piece for the next search.
  at(d, i, out) {
    const { x, y, z, s } = this; i = this.seek(d, i);
    const l = s[i + 1] - s[i], t = (d - s[i]) / l, h = clamp(t, 0, 1);
    out[0] = x[i] + (x[i + 1] - x[i]) * t; out[1] = y[i] + (y[i + 1] - y[i]) * h; out[2] = z[i] + (z[i + 1] - z[i]) * t;
    return i;
  }

  inTunnel(d) { const t = this.tunnels; for (let i = 0; i < t.length; i += 2) if (d >= t[i] && d <= t[i + 1]) return true; return false; }
}

// Makes the legs of a plan ready: the curve between two stops is computed by the decoder itself, on arrays that hold only this leg.
export function legFrom(l, units, ways) {
  const curve = Object.create(Timetable.prototype); curve.u = units; curve.a = { knots: l.knots };
  return { ...l, curve, way: ways.get(l.path), at: 0 };
}

// Where the front is `t` seconds after the start of a leg -> out.x, out.k (stop at which it stands, else -1), out.since, out.left (seconds of the stop)
export function frontOf(leg, t, units, out) {
  const { x, arrive, leave } = leg, n = x.length; let k = leg.at;
  while (k > 0 && arrive[k] > t) k--; while (k < n - 1 && arrive[k + 1] <= t) k++; leg.at = k;
  if (t < 0) { out.x = x[0]; out.k = 0; out.since = 1e9; out.left = -t; return out; }
  if (t <= leave[k] || k === n - 1) { out.x = x[k]; out.k = k; out.since = k ? t - arrive[k] : 1e9; out.left = k === n - 1 ? 1e9 : leave[k] - t; return out; }
  out.x = x[k] + (x[k + 1] - x[k]) * leg.curve.share(k, (t - leave[k]) / (arrive[k + 1] - leave[k]) * units.knots, k === 0 && (leg.flags & COMES) !== 0, k === n - 2 && (leg.flags & GOES) !== 0);
  out.k = -1; out.since = 0; out.left = 0; return out;
}

const F = { x: 0, k: 0, since: 0, left: 0 }, G = { ...F }, P = [0, 0, 0], Q = [0, 0, 0];

export class Vehicle {
  // type: entry of the header; looks: [{model, turned, lamps}] for its bodies
  constructor(plan, type, looks) {
    this.chain = plan.chain; this.type = type; this.looks = looks; this.shift = 0; this.lag = 0; this.rate = 1; this.speed = 0; this.push = 0; this.front = 0; this.fresh = true; this.legs = []; this.last = -1;
    this.right = 0; this.left = 0; this.stop = -1; this.braking = false; this.events = []; this.seed = (plan.chain * 0.61803) % 1; this.dist = 1e9; this.free = 1e9; this.waits = 0; this.hidden = false; this.next = null; this.from = plan.from; this.to = plan.to;
    this.bodies = type.bodies.map((b, i) => ({ ...looks[i], start: b.start, length: b.length, guides: b.guides, joint: i > 0 && b.guides && Math.abs(b.guides[0] - b.start) < 0.01, head: [0, 0, 0], tail: [0, 0, 0], dir: [0, 0, 1], pos: [0, 0, 0], quat: [0, 0, 0, 1], was: [0, 0, 0], quatWas: [0, 0, 0, 1], i: 0, j: 0, hidden: false, slot: null }));
  }

  take(plan, units, ways) {                                        // the next legs have arrived
    for (const l of plan.legs) if (l.leg > this.last) { this.legs.push(legFrom(l, units, ways)); this.last = l.leg; }
  }

  get leg() { return this.legs[0]; }

  // The leg that belongs to a time: the next one begins as soon as the present one has ended (a vehicle in a break stands where its next leg begins).
  choose(t) { while (this.legs.length > 1 && (this.legs[1].start <= t || this.legs[0].start + this.legs[0].seconds <= t)) { this.legs.shift(); this.next = null; this.jumped = true; } return this.legs[0]; }

  time(clock) { return clock + this.shift - this.lag; }
  seen(clock) { const t = clock + this.shift; return t >= this.from && (t < this.to || this.lag > 0 && this.time(clock) < this.to); }

  // One step.  free: metres of free way in front of it (Infinity: nothing there).
  step(clock, dt, units, free = Infinity) {
    const late = this.lag, stands = this.stop >= 0, v = this.speed; let want = late > 0.05 ? (stands ? DWELL_HURRY : HURRY) : 1;
    if (stands && this.leg && this.time(clock) < this.leg.start) want = late > 0.05 ? HURRY : 1;
    // how fast it may be to stop in front of what is in its way
    if (free < 80 || this.rate < 1) {
      const l = this.leg, t = l ? this.time(clock) - l.start : 0, x = l ? frontOf(l, t, units, G).x : 0, plain = l ? Math.max(0.3, (frontOf(l, t + 0.25, units, G).x - x) * 4) : 1, room = Math.max(0, free);       // plain: speed of the timetable
      let speed = want * plain;
      if (free < 80 && !stands) { this.waits = room < 0.6 ? this.waits + dt : room > 6 ? 0 : this.waits; speed = Math.min(speed, room < 0.6 ? (this.waits > PATIENCE ? CREEP : 0) : Math.sqrt(2 * BRAKE * room)); }
      const hard = v * v / (2 * Math.max(room, 0.3)) > BRAKE ? EMERGENCY[this.type.mode] ?? EMERGENCY.rail : BRAKE;
      this.rate = Math.min(want, (free < 80 && !stands ? clamp(speed, v - hard * dt, v + START * dt) : Math.min(speed, Math.max(v, 0.3) + START * dt)) / plain); if (stands) this.rate = want;
    } else { this.rate = want; this.waits = 0; }
    if (dt > 0) this.lag = clamp(this.lag + dt * (1 - this.rate), 0, 1800);

    const t = this.time(clock), leg = this.choose(t); if (!leg) return;
    frontOf(leg, t - leg.start, units, F);
    const before = this.front, moved = this.jumped ? 0 : F.x - before; this.front = F.x;
    if (dt > 0) { const now = moved / dt, slows = this.fresh ? 0 : (v - now) / dt; this.speed = now; this.braking = this.fresh ? F.k >= 0 : slows > 0.25 || F.k >= 0 && F.left > 1; }
    this.doors(leg, dt); this.jumped = false;
  }

  doors(leg, dt) {
    const at = F.k, last = leg.x.length - 1, open = at >= 0 && !(leg.flags & EMPTY) && F.since > DOOR.after && (at === last ? F.since < DOOR.wait : F.left > DOOR.before && (at > 0 || F.left < DOOR.wait)), side = at >= 0 ? leg.side[at] : 0, step = dt * DOOR.speed;
    if (at >= 0 && this.stop < 0 && !this.fresh) this.events.push('brake');
    if (open !== !!this.wide) { this.wide = open; if (!this.fresh) this.events.push('doors'); else if (open) this[side > 0 ? 'left' : 'right'] = 1; }
    this.right = clamp(this.right + (open && side <= 0 ? step : -step), 0, 1); this.left = clamp(this.left + (open && side > 0 ? step : -step), 0, 1); this.stop = at;
  }

  // Puts the bodies on the path: each stands on its two guides like a real one on its bogies; the rear part of a bus hangs at the joint, a module without wheels between its neighbours.
  place(clock) {
    const leg = this.leg, { way } = leg, back = leg.flags & BACKWARDS, L = this.type.length, B = this.bodies, d0 = back ? this.front - L : this.front, sign = back ? 1 : -1;
    for (let k = 0; k < B.length; k++) {
      const b = B[k]; for (let c = 0; c < 3; c++) b.was[c] = b.pos[c]; for (let c = 0; c < 4; c++) b.quatWas[c] = b.quat[c];
      if (!b.guides) continue;
      const [g1, g2] = b.guides, s1 = d0 + sign * g1, s2 = d0 + sign * g2;
      if (b.joint) { const p = B[k - 1].tail; P[0] = p[0]; P[1] = p[1]; P[2] = p[2]; } else b.i = way.at(s1, b.i, P);
      b.j = way.at(s2, b.j, Q); b.hidden = way.tunnels.length > 0 && way.inTunnel(s1) && way.inTunnel(s2);
      this.set(b, P, Q, (g1 - b.start) / Math.hypot(P[0] - Q[0], P[1] - Q[1], P[2] - Q[2]));
    }
    for (let k = 1; k < B.length - 1; k++) { const b = B[k]; if (!b.guides) { this.set(b, B[k - 1].tail, B[k + 1].head, 0); b.hidden = B[k - 1].hidden && B[k + 1].hidden; } }
    const sway = 0.0035 * Math.min(1, Math.abs(this.speed) / 9);
    for (const b of B) {
      const [x, y, z] = b.dir, s = b.turned ? -1 : 1, yaw = Math.atan2(s * x, s * z) / 2, lift = -Math.asin(clamp(s * y, -1, 1)) / 2, roll = sway * Math.sin(clock * 5.1 + b.start * 0.31 + this.seed * 40) / 2;
      const sy = Math.sin(yaw), cy = Math.cos(yaw), sx = Math.sin(lift), cx = Math.cos(lift), sr = roll, qx = cy * sx, qy = sy * cx, qz = -sy * sx, qw = cy * cx, q = b.quat;
      q[0] = qx + qy * sr; q[1] = qy - qx * sr; q[2] = qz + qw * sr; q[3] = qw - qz * sr;                     // the roll is so small that its cosine is 1
      const e = b.turned ? b.tail : b.head; b.pos[0] = e[0]; b.pos[1] = e[1]; b.pos[2] = e[2];
    }
    if (this.fresh || this.moved(B[0])) for (const b of B) { for (let c = 0; c < 3; c++) b.was[c] = b.pos[c]; for (let c = 0; c < 4; c++) b.quatWas[c] = b.quat[c]; }
    this.fresh = false;
  }

  moved(b) { return Math.abs(b.pos[0] - b.was[0]) + Math.abs(b.pos[2] - b.was[2]) > 4; }                       // a jump, not a movement

  set(b, p, q, ahead) {                                            // p: front guide, q: rear guide; ahead: from p to the front end, in units of p - q
    const x = p[0] - q[0], y = p[1] - q[1], z = p[2] - q[2], l = Math.hypot(x, y, z) || 1, d = b.dir; d[0] = x / l; d[1] = y / l; d[2] = z / l;
    b.head[0] = p[0] + x * ahead; b.head[1] = p[1] + y * ahead; b.head[2] = p[2] + z * ahead;
    b.tail[0] = b.head[0] - d[0] * b.length; b.tail[1] = b.head[1] - d[1] * b.length; b.tail[2] = b.head[2] - d[2] * b.length;
  }

  // Metres of free way until a round thing at p with radius r, looking at most `far` metres ahead; Infinity when it is not in the way.
  until(p, r, far) {
    const { way } = this.leg, back = this.leg.flags & BACKWARDS, half = this.type.width / 2 + r; let i = this.bodies[0].i;
    if (back) i = way.seek(this.front, i);
    for (let d = 0; d <= far; d += 1.2) {
      i = way.at(this.front + d, i, P); const dx = p[0] - P[0], dz = p[2] - P[2]; if (Math.abs(p[1] - P[1]) > 2.4) continue;
      if (dx * dx + dz * dz < half * half) return d;
    }
    return Infinity;
  }
}
