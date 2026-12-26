// Motion of one vehicle: from its plan (transit_worker.js) to the places of its bodies.  No drawing, no browser: tests/transit.test.mjs runs this in node.
//
// A vehicle has a clock of its own that normally shows the time of the timetable.  When something stands in its way this clock runs slower or stops, and the vehicle is late;
// later it makes up for that with a clock that is a little too fast and with shorter stops.  So it always stays on its path and always comes to a stop where a stop is.
import { Timetable } from './transit_decoder.js';
import { clamp } from '../core/math.js';

export const COMES = 1, GOES = 2, EMPTY = 4, BACKWARDS = 16;       // flags of a leg (docs/sources/transit.md); flag 8 is already in the distances of the plan
const HURRY = 1.12, DWELL_HURRY = 2.5;                             // clock of a late vehicle, on its way and at a stop
const START = 1.0, BRAKE = 1.3, EMERGENCY = { rail: 3, bus: 5, trolley: 5 };                     // m/s2
const PATIENCE = 5, CREEP = 0.6;                                   // after so many seconds in front of somebody a vehicle pushes him along, m/s
const CLOSE_UP = 0.35;                                             // a vehicle that had to stand behind another one at a stop makes up for this share of the way that it drives
export const VEER = 12;                                            // metres in which a bus changes to the next lane, to pass another one that rests
const SLIP = 14, SLIP_MOST = 8;                                    // metres: where a new leg does not begin exactly where the old one ended, the difference is spread over this way; larger ones are jumps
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
    this.right = 0; this.left = 0; this.stop = -1; this.braking = false; this.events = []; this.seed = (plan.chain * 0.61803) % 1; this.dist = 1e9; this.free = 1e9; this.waits = 0; this.stands = 0; this.hidden = false; this.next = null; this.behind = 0; this.fx = 0; this.gone = 0; this.oldLead = [0, 0, 0]; this.oldRear = [0, 0, 0]; this.slip = null; this.pass = null; this.remains = 0; this.leapt = false; this.from = plan.from; this.to = plan.to;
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

  // The two ends of the vehicle, in the direction in which it drives.
  get backwards() { return (this.leg.flags & BACKWARDS) !== 0; }
  get lead() { return this.backwards ? this.bodies[this.bodies.length - 1].tail : this.bodies[0].head; }
  get rear() { return this.backwards ? this.bodies[0].head : this.bodies[this.bodies.length - 1].tail; }
  heading(out) { const d = (this.backwards ? this.bodies[this.bodies.length - 1] : this.bodies[0]).dir, s = this.backwards ? -1 : 1; out[0] = s * d[0]; out[1] = s * d[1]; out[2] = s * d[2]; return out; }

  // Does it stand at a terminus and leave with its rear in front?
  turnsRound() { const [a, b] = this.legs; return !!b && this.stop === a.x.length - 1 && ((a.flags ^ b.flags) & BACKWARDS) !== 0; }

  // Metres to the next stop, Infinity at a stop or where the line leaves the drawn area.
  get toStop() { const l = this.leg, k = l.at + 1; return this.stop >= 0 || k >= l.x.length ? Infinity : l.x[k] - this.front; }

  // Another vehicle stands at the stop: this one stops here, behind it, and opens its doors.  Its clock jumps to the arrival; if that is early, it waits.
  standShort(clock) { const l = this.leg, k = l.at + 1; this.behind = l.x[k] - this.front; this.fx = l.x[k]; this.lag = clock + this.shift - l.start - l.arrive[k] - 1e-3; }

  // One step.  free: metres of free way in front of it (Infinity: nothing there).  pushes: it is somebody on foot, who is pushed along in the end.
  step(clock, dt, units, free = Infinity, pushes = true) {
    const late = this.lag, stands = this.stop >= 0, v = this.speed; let want = late > 0.05 ? (stands ? DWELL_HURRY : HURRY) : stands && late < 0 ? 0 : 1;
    if (stands && late >= 0 && this.leg && this.time(clock) < this.leg.start) want = late > 0.05 ? HURRY : 1;
    // how fast it may be to stop in front of what is in its way
    if (free < 80 || this.rate < 1) {
      const l = this.leg, t = l ? this.time(clock) - l.start : 0, x = l ? frontOf(l, t, units, G).x : 0, h = Math.max(dt, 0.01), plain = l ? Math.max(0.3, (frontOf(l, t + h, units, G).x - x) / h * (1 + CLOSE_UP * Math.sign(this.behind))) : 1, room = Math.max(0, free);       // plain: speed of the timetable
      let speed = want * plain;
      if (free < 80 && !stands) { this.waits = room < 0.6 ? this.waits + dt : room > 6 || v > 1 ? 0 : this.waits; speed = Math.min(speed, room < 0.6 ? (pushes && this.waits > PATIENCE ? CREEP : 0) : Math.sqrt(2 * BRAKE * room)); }
      const hard = v * v / (2 * Math.max(room, 0.3)) > BRAKE ? EMERGENCY[this.type.mode] ?? EMERGENCY.rail : BRAKE;
      this.rate = Math.min(want, (free < 80 && !stands ? clamp(speed, v - hard * dt, v + START * dt) : Math.min(speed, Math.max(v, 0.3) + START * dt)) / plain); if (stands) this.rate = want;
    } else { this.rate = want; this.waits = 0; }
    if (dt > 0) this.lag = clamp(this.lag + dt * (1 - this.rate), Math.min(this.lag, 0), 1800);

    const t = this.time(clock), leg = this.choose(t); if (!leg) return;
    frontOf(leg, t - leg.start, units, F);
    if (this.jumped) this.change(leg); else if (this.behind && F.x > this.fx) { const by = CLOSE_UP * (F.x - this.fx); this.behind = this.behind > 0 ? Math.max(0, this.behind - by) : Math.min(0, this.behind + by); }
    const before = this.front, moved = this.jumped ? 0 : F.x - this.behind - before; this.fx = F.x; this.front = F.x - this.behind; this.gone += moved;
    if (dt > 0) { const now = moved / dt, slows = this.fresh ? 0 : (v - now) / dt; this.speed = now; this.braking = this.fresh ? F.k >= 0 : slows > 0.25 || F.k >= 0 && F.left > 1; }
    this.doors(leg, dt); this.jumped = false;
  }

  // The next leg begins.  A tram that turns round at a terminus has its front where its rear was; its place short of the stop then lies ahead of the new one.
  change(leg) {
    this.pass = null; if (this.fresh) return; const A = this.oldLead, B = this.oldRear; leg.way.at(F.x, 0, P); const near = Math.hypot(P[0] - A[0], P[2] - A[2]), round = Math.hypot(P[0] - B[0], P[2] - B[2]) < near; if (round) this.behind = -this.behind;
    this.slip = { round, gone: this.gone, lead: null, rear: null };
  }

  doors(leg, dt) {
    const at = F.k, last = leg.x.length - 1, open = at >= 0 && !(leg.flags & EMPTY) && F.since > DOOR.after && (at === last ? F.since < DOOR.wait : F.left > DOOR.before && (at > 0 || F.left < DOOR.wait)), side = at >= 0 ? leg.side[at] : 0, step = dt * DOOR.speed;
    if (at >= 0 && this.stop < 0 && !this.fresh) this.events.push('brake');
    if (open !== !!this.wide) { this.wide = open; if (!this.fresh) this.events.push('doors'); else if (open) this[side > 0 ? 'left' : 'right'] = 1; }
    this.stands = F.since; this.remains = at >= 0 ? F.left : 0; this.right = clamp(this.right + (open && side <= 0 ? step : -step), 0, 1); this.left = clamp(this.left + (open && side > 0 ? step : -step), 0, 1); this.stop = at;
  }

  // Puts the bodies on the path: each stands on its two guides like a real one on its bogies; the rear part of a bus hangs at the joint, a module without wheels between its neighbours.
  place(clock) {
    const leg = this.leg, { way } = leg, back = leg.flags & BACKWARDS, L = this.type.length, B = this.bodies, d0 = back ? this.front - L : this.front, sign = back ? 1 : -1, slip = this.slipNow(way, L), p = this.pass;
    if (p) { const d = p.goal - p.wide, most = 0.2 * Math.abs(this.front - (p.seen ?? this.front)); p.wide += clamp(d, -most, most); p.seen = this.front; }
    for (let k = 0; k < B.length; k++) {
      const b = B[k]; for (let c = 0; c < 3; c++) b.was[c] = b.pos[c]; for (let c = 0; c < 4; c++) b.quatWas[c] = b.quat[c];
      if (!b.guides) continue;
      const [g1, g2] = b.guides, s1 = d0 + sign * g1, s2 = d0 + sign * g2;
      if (b.joint) { const p = B[k - 1].tail; P[0] = p[0]; P[1] = p[1]; P[2] = p[2]; } else { b.i = way.at(s1, b.i, P); if (this.pass) this.veer(P, way, s1, b.i); if (slip) this.shove(P, slip, (this.front - s1) / L); }
      b.j = way.at(s2, b.j, Q); if (this.pass) this.veer(Q, way, s2, b.j); if (slip) this.shove(Q, slip, (this.front - s2) / L); b.hidden = way.tunnels.length > 0 && way.inTunnel(s1) && way.inTunnel(s2);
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
    this.leapt = this.moved(B[0]); for (let c = 0; c < 3; c++) { this.oldLead[c] = this.lead[c]; this.oldRear[c] = this.rear[c]; }
    if (this.fresh || this.leapt) for (const b of B) { for (let c = 0; c < 3; c++) b.was[c] = b.pos[c]; for (let c = 0; c < 4; c++) b.quatWas[c] = b.quat[c]; }
    this.fresh = false;
  }

  // Where the old leg ended, seen from where the new one begins; it fades while the vehicle drives on.
  slipNow(way, L) {
    const q = this.slip; if (!q) return null;
    if (!q.lead) {
      const A = q.round ? this.oldRear : this.oldLead, B = q.round ? this.oldLead : this.oldRear; way.at(this.front, 0, P); q.lead = [A[0] - P[0], A[1] - P[1], A[2] - P[2]]; way.at(this.front - L, 0, P); q.rear = [B[0] - P[0], B[1] - P[1], B[2] - P[2]];
      if (Math.max(Math.hypot(...q.lead), Math.hypot(...q.rear)) > SLIP_MOST) return this.slip = null;
    }
    q.share = 1 - (this.gone - q.gone) / SLIP; if (q.share <= 0) return this.slip = null; q.share *= q.share * (3 - 2 * q.share); return q;
  }
  shove(p, q, t) { for (let c = 0; c < 3; c++) p[c] += (q.lead[c] + (q.rear[c] - q.lead[c]) * t) * q.share; }

  // A bus passes one that rests in its way: so far to the left (to the right when `wide` is negative) at the distance s of the path.  pass: {from, to, wide, turn, goal} in metres of the path; turn: in how many metres it gets there; `wide` moves to `goal` when there is a second one.
  veer(p, way, s, i) {
    const { from, to, wide, turn } = this.pass, a = clamp((s - from) / turn, 0, 1), b = clamp((s - to) / VEER, 0, 1), off = wide * (a * a * (3 - 2 * a) - b * b * (3 - 2 * b)); if (!off) return;
    const dx = way.x[i + 1] - way.x[i], dz = way.z[i + 1] - way.z[i], l = Math.hypot(dx, dz) || 1; p[0] += dz / l * off; p[2] -= dx / l * off;
  }

  moved(b) { return Math.abs(b.pos[0] - b.was[0]) + Math.abs(b.pos[2] - b.was[2]) > 4; }                       // a jump, not a movement

  set(b, p, q, ahead) {                                            // p: front guide, q: rear guide; ahead: from p to the front end, in units of p - q
    const x = p[0] - q[0], y = p[1] - q[1], z = p[2] - q[2], l = Math.hypot(x, y, z) || 1, d = b.dir; d[0] = x / l; d[1] = y / l; d[2] = z / l;
    b.head[0] = p[0] + x * ahead; b.head[1] = p[1] + y * ahead; b.head[2] = p[2] + z * ahead;
    b.tail[0] = b.head[0] - d[0] * b.length; b.tail[1] = b.head[1] - d[1] * b.length; b.tail[2] = b.head[2] - d[2] * b.length;
  }

  // Metres of free way until a round thing at p with radius r, looking at most `far` metres ahead; Infinity when it is not in the way.
  until(p, r, far) {
    const { way } = this.leg, back = this.backwards, half = this.type.width / 2 + r; let i = this.bodies[0].i;
    if (back) i = way.seek(this.front, i);
    for (let d = 0; d <= far; d += 1.2) {
      i = way.at(this.front + d, i, P); const dx = p[0] - P[0], dz = p[2] - P[2]; if (Math.abs(p[1] - P[1]) > 2.4) continue;
      if (dx * dx + dz * dz < half * half) return d;
    }
    return Infinity;
  }
}
