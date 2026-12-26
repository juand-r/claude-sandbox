// How the cars drive: they follow the lanes of traffic_net.js, keep their distance, stop at red lights, give way, and never run through anybody.  No drawing, no page: also runs in node.
//
//   const sim = new Sim(net, kinds, random);      kinds: [{ length, width, front, rear, ... }], front and rear: the axles in metres before and behind the middle
//   const car = sim.spawn(kind, lane, s, v);      s: metres of the front bumper along the lane; null when there is no room
//   sim.step(dt, time);                           moves all; every car thinks about eight times a second, those near the player more often
//   sim.others = [{x, y, z, vx, vz, r, id, person, lets}]   round things that they must not touch: the player, trams and buses in pieces; lets: number of the car for which it waits, and which has to drive on
import { colorAt, TURN, full } from './traffic_net.js';
import { clamp } from '../core/math.js';

const THINK = 0.13;                                                // seconds between two thoughts of a car
const PULL = 1.7, CALM = 2.1, HARD = 8;                            // m/s2: pulling away, braking in comfort, braking in an emergency
const GAP = 1.7, FOLLOW = 1.15;                                    // metres behind a standing car; seconds behind a moving one
const PIECE = 2.2, PIECES = 18;                                    // metres between the points at which the way ahead is tested; their greatest number
const TOP = 1.35;                                                  // metres above the street from which somebody is over the car and not before it
const PATIENCE = 9;                                                // seconds after which a driver takes a smaller gap
const BUMPER = 0.35;                                                // metres that always stay between two cars in a row
const CREEP = 1;                                                   // m/s; somebody slower than this has not got going yet
const LET_IN = 22;                                                 // seconds after which those with right of way let him in
const CHANGE = 0.07, GAIN = 9, CLEAR = 24, ENOUGH = 32;             // share of the thoughts in which he looks at the lane beside him; metres more room it must have; metres from the start and to the end of the lane where he may change
const ASIDE = 1.35;                                                // m/s sideways while he changes
const SHY = 45;                                                    // metres round the player in which nobody changes lanes, so that he can tell where a car will go
const WAIT = 1.1;                                                  // metres kept before a stop line

let ids = 1;

export class Sim {
  constructor(net, kinds, random) { Object.assign(this, { net, kinds, random, cars: [], others: [], turn: 0, time: 0, thoughts: 0 }); this.F = Array.from({ length: PIECES }, () => [0, 0, 0, 0]); this.focus = null; this.hint = { i: 0 }; }

  // ---- coming and going
  spawn(kind, lane, s, v, look = {}) {
    const K = this.kinds[kind], P = [0, 0, 0, 0]; this.net.at(lane, s, P); if (s < 0 || s > lane.len) return null;
    for (const c of this.cars) if ((c.x - P[0]) ** 2 + (c.z - P[2]) ** 2 < ((c.K.length + K.length) / 2 + 5) ** 2 && Math.abs(c.y - P[1]) < 4) return null;
    for (const o of this.others) if ((o.x - P[0]) ** 2 + (o.z - P[2]) ** 2 < (K.length + o.r + 3) ** 2) return null;
    const c = { id: ids++, kind, K, path: null, s, v, a: 0, want: 0, trail: [], next: null, hints: [{ i: 0 }, { i: 0 }], x: P[0], y: P[1], z: P[2], yaw: 0, pitch: 0, roll: 0, spin: 0, steer: 0, brake: false, blink: 0, wait: 0, still: 0, temper: 0.86 + 0.24 * this.random(), side: 0, drift: 0, crank: 0, blocker: 0, ahead: null, horn: 0, dive: 0, fresh: true, ...look };
    this.enter(c, lane); this.cars.push(c); this.pose(c, 0); return c;
  }
  // Bumper to bumper with the one before me: a thought may come too late for that.
  bumps(c, o) { const dx = o.x - c.x, dz = o.z - c.z, d = dx * c.ux + dz * c.uz - (c.K.length + o.K.length) / 2; return d < BUMPER && d > -2 && Math.abs(dx * c.uz - dz * c.ux) < (c.K.width + o.K.width) / 2; }
  remove(c) { const i = this.cars.indexOf(c); if (i < 0) return; this.cars.splice(i, 1); this.leave(c.path); if (c.next) this.release(c); for (const p of c.trail) p.cars--; }

  enter(c, p) {
    c.path = p; p.cars++; if (p.turn) return;
    c.next = this.net.next(p, this.random); if (c.next) { c.next.cars++; c.next.to.cars++; }
  }
  leave(p) { p.cars--; }
  release(c) { c.next.cars--; c.next.to.cars--; }

  // ---- one frame
  step(dt, time) {
    this.time = time; const { cars } = this, n = cars.length; if (!n) return;
    for (let k = Math.min(n, Math.ceil(n * dt / THINK)); k > 0; k--) { this.turn = (this.turn + 1) % n; this.think(cars[this.turn]); }
    if (this.focus) for (const c of cars) if ((c.x - this.focus.x) ** 2 + (c.z - this.focus.z) ** 2 < 400) this.think(c);
    for (let i = n - 1; i >= 0; i--) this.move(cars[i], dt);
  }

  move(c, dt) {
    c.a += clamp(c.want - c.a, -18 * dt, 6 * dt); if (c.want < -4) c.a = Math.min(c.a, c.want);
    let v = Math.max(0, c.v + c.a * dt); if (v < 0.08 && c.want <= 0) v = 0;
    if (v > 0 && this.focus && this.touches(c, v * dt)) { v = 0; c.a = 0; }
    if (v > 0 && c.ahead && v > c.ahead.v && this.bumps(c, c.ahead)) { v = c.ahead.v; c.a = 0; }
    c.v = v; c.s += v * dt; c.still = v < 0.2 ? c.still + dt : v < CREEP ? c.still : 0; c.horn -= dt;
    while (c.s > c.path.len) {
      const old = c.path; let to;
      if (old.turn) { to = old.to; old.to.cars--; } else { if (!c.next) { c.s = old.len; c.v = 0; c.lost = true; break; } to = c.next; }
      c.s -= old.len; c.trail.unshift(old);
      if (to.turn) { c.path = to; c.next = null; } else { to.cars--; this.enter(c, to); to.cars++; }
      while (c.trail.length > 3) c.trail.pop().cars--;
    }
    this.pose(c, dt);
  }

  // Place on the way behind the front bumper.
  behind(c, back, out, hint) { let p = c.path, d = c.s - back, k = 0; while (d < 0 && k < c.trail.length) { p = c.trail[k++]; d += p.len; } return this.net.at(p, d, out, hint); }

  pose(c, dt) {
    const K = c.K, half = K.length / 2, A = this.A ??= [0, 0, 0, 0], B = this.B ??= [0, 0, 0, 0]; this.behind(c, half - K.front, A, c.hints[0]); this.behind(c, half + K.rear, B, c.hints[1]);
    const dx = A[0] - B[0], dz = A[2] - B[2], l = Math.hypot(dx, dz) || 1, m = K.rear / (K.front + K.rear); c.ux = dx / l; c.uz = dz / l;
    const yaw = Math.atan2(dx, dz), old = c.yaw; c.yaw = yaw;      // the nose of the models looks to +z
    c.x = B[0] + dx * m + c.uz * c.side; c.z = B[2] + dz * m - c.ux * c.side; c.y = B[1] + (A[1] - B[1]) * m; c.pitch = Math.atan2(A[1] - B[1], l); c.roll = Math.atan((A[3] + B[3]) / 2);
    if (!K.bike) c.dive += (clamp(c.a, -6, 3) * 0.0045 - c.dive) * (1 - Math.exp(-dt * 7));                                 // braking: the nose goes down
    if (K.bike) { c.crank = (c.crank + c.v * dt * 2.1) % (2 * Math.PI); c.side += (-(c.path.turn ? 0.9 : clamp(c.path.width / 2 - 0.35, 0.5, 1.5)) - c.side) * Math.min(1, c.v * dt * 0.25); c.dive = c.crank; }           // at the right-hand edge of the lane; the pedals follow the wheels
    else if (c.side || c.drift) {                                  // on his way into the lane beside: sideways at first slowly, then faster, then slowly again; the nose points a little that way
      const to = -Math.sign(c.side) * Math.min(Math.abs(c.side) * 1.1, ASIDE) * Math.min(1, c.v / 3); c.drift += (to - c.drift) * Math.min(1, dt * 3); const was = c.side; c.side += c.drift * dt; if (Math.abs(c.side) < 0.03 || c.side * was < 0) c.side = c.drift = 0;
      if (c.v > 0.3) { const f = c.drift / c.v, ux = c.ux + c.uz * f, uz = c.uz - c.ux * f, q = Math.hypot(ux, uz); c.ux = ux / q; c.uz = uz / q; c.yaw = Math.atan2(c.ux, c.uz); }
    }
    c.spin = (c.spin + c.v * dt / (K.r ?? 0.32)) % (2 * Math.PI);
    if (dt > 0 && c.v > 0.3 && !c.fresh) { let t = c.yaw - old; if (t > Math.PI) t -= 2 * Math.PI; if (t < -Math.PI) t += 2 * Math.PI; const want = clamp(Math.atan(t / (c.v * dt) * (K.front + K.rear)), -0.6, 0.6); c.steer += (want - c.steer) * (1 - Math.exp(-dt * 8)); }
    c.brake = c.a < -0.5 || c.v < 0.25; c.fresh = false;
    const t = c.path.turn ? c.path : c.next, far = c.path.turn ? 0 : c.path.len - c.s; c.blink = Math.abs(c.side) > 0.4 && !K.bike ? -Math.sign(c.side) : t && far < 38 ? (t.way === TURN.back ? 1 : t.way) : 0;
  }

  // Would the next few centimetres touch the player?  He is tested in every frame, so that nobody ever drives through him.
  touches(c, step) {
    const f = this.focus, dx = f.x - c.x, dz = f.z - c.z, along = dx * c.ux + dz * c.uz, across = dx * c.uz - dz * c.ux; if (f.y > c.y + TOP || f.y < c.y - 2) return false;
    return along > 0 && along < c.K.length / 2 + f.r + step + 0.15 && Math.abs(across) < c.K.width / 2 + f.r;
  }

  // ---- a thought: how hard to pull or brake until the next one
  think(c) {
    this.thoughts++; const { net, F } = this, v = c.v, look = v * v / (2 * CALM) + v * 0.9 + 9, p = c.path, t = p.turn ? null : c.next, v0 = Math.max(p.limit * c.temper * (c.K.speed ?? 1), 1), top = c.K.top ?? 40; let blocker = 0; c.ahead = null;
    let a = PULL * (1 - (v / Math.min(v0, top)) ** 4);
    const keep = (d, w = 0, s0 = GAP) => { const want = s0 + Math.max(0, v * (w > 0.5 ? FOLLOW : 0.55) + v * (v - w) / (2 * Math.sqrt(PULL * CALM))), b = PULL * (1 - (v / Math.min(v0, top)) ** 4 - (want / Math.max(d, 0.2)) ** 2); if (b < a) { a = b; return true; } return false; };
    const slow = (d, w) => { if (v > w) a = Math.min(a, (w * w - v * v) / (2 * Math.max(d, 0.8))); };
    // the way ahead as points
    let n = 0; { let q = p, s = c.s, end = q.len; const h = this.hint; h.i = 0; while (n < PIECES && n * PIECE < look) { while (s > end) { const to = q.turn ? q.to : q === p ? c.next : null; if (!to) { s = -1; break; } s -= end; q = to; end = q.len; h.i = 0; } if (s < 0) break; net.at(q, s, F[n], h); n++; s += PIECE; } }
    if (!p.turn) {
      const D = p.len - c.s, hold = this.lights(c, p, 0, keep, look); if (t) { if (D < look) { slow(D, t.limit * c.temper); this.lights(c, t.to, D + t.len, keep, look); } } else { keep(D); if (D < 4 && v < 0.2) c.lost = true; }
      for (const z of p.zebras) { const d = z - c.s; if (d > 1 && d < look + 6 && this.walker(p, z)) keep(d - 3, 0, 0.8); }
      if (t && D < Math.max(24, look) && !hold && this.mustWait(c, p, t, D)) { keep(Math.max(D - 0.3, 0.05), 0, 0.6); blocker = this.who; if (D < 8 && v < 0.5) { c.wait += THINK; if (c.wait > PATIENCE && full(t.to)) this.turnOff(c, p); } } else if (c.wait > 0 && D > 10) c.wait = 0;
    } else { c.wait = 0; if (p.to.stops.length) this.lights(c, p.to, p.len - c.s, keep, look); if (p.to.limit * c.temper < v) slow(p.len - c.s, p.to.limit * c.temper); }
    // cars before me
    const w1 = c.K.width / 2 + 0.12;
    for (const o of this.cars) {
      if (o === c) continue; const dx = o.x - c.x, dz = o.z - c.z, d2 = dx * dx + dz * dz; if (d2 > (look + 10) ** 2 || Math.abs(o.y - c.y) > 3.5 || dx * c.ux + dz * c.uz < -2) continue;
      const cos = c.ux * o.ux + c.uz * o.uz; if (c.push > this.time && o.v < 0.5 && cos < 0.7 || o.blocker === c.id && c.id < o.id && (p.turn || o.path.turn) && c.still > 1.5 || c.K.bike && !o.K.bike && o.v > 3) continue;                    // two wait for each other: the older one goes
      const r = w1 + o.K.width / 2 - 0.05; let hit = 1e9;
      for (let k = -1; k <= 1; k++) hit = Math.min(hit, this.meets(o.x + o.ux * o.K.length * 0.36 * k, o.z + o.uz * o.K.length * 0.36 * k, r, n));
      if (hit < 1e9 && keep(hit, Math.max(0, o.v * cos), cos > 0.5 ? GAP : 2.4)) { blocker = o.id; if (cos > 0.7) c.ahead = o; }
    }
    for (const o of this.others) {
      if (o.owner === c.id || o.lets === c.id || Math.abs(o.x - c.x) > look + 8 || Math.abs(o.z - c.z) > look + 8 || o.y > c.y + TOP || o.y < c.y - 3) continue;
      let hit = this.meets(o.x, o.z, w1 + o.r, n); if (o.person) hit = Math.min(hit, this.meets(o.x + o.vx * 0.55, o.z + o.vz * 0.55, w1 + o.r, n));
      if (hit === 1e9) continue; blocker = -1; const w = Math.max(0, o.vx * c.ux + o.vz * c.uz); keep(hit, w, o.person ? 1.3 : 2);
      if (o.person) { if (v * v / (2 * Math.max(hit - 0.6, 0.15)) > CALM) a = Math.min(a, Math.max(-HARD, -v * v / (2 * Math.max(hit - 0.6, 0.15)))); if (c.horn <= 0 && (v > 4 && hit < v * 1.1 || c.still > 2.5 && hit < 7)) { c.horn = 3.5 + 5 * this.random(); c.honk = true; } }
    }
    if (c.still > 6 && blocker > 0 && !(c.push > this.time) && this.circle(c)) c.push = this.time + 4;                          // everybody waits for the next one: one of them squeezes through
    c.blocker = blocker; c.want = clamp(a, -HARD, PULL);
    if (!p.turn && c.v > 1.5 && this.random() < CHANGE) this.change(c, p);
  }

  // Into the lane beside him, if there is clearly more room.
  change(c, p) {
    const lanes = this.net.lanes(p.block, p.against); if (lanes < 2 || c.K.bike || c.side || this.focus && Math.hypot(this.focus.x - c.x, this.focus.z - c.z) < SHY || c.s < CLEAR || p.len - c.s < ENOUGH) return;
    const room = (q, s) => { let ahead = q.len - s + 20, behind = 1e9, slow = 0; for (const o of this.cars) if (o.path === q && o !== c) { const d = o.s - s; if (d > 0) { if (d - o.K.length < ahead) { ahead = d - o.K.length; slow = c.v - o.v; } } else behind = Math.min(behind, -d - c.K.length - Math.max(0, o.v - c.v) * 2.5); } return [ahead, behind, slow]; };
    const [mine, , slow] = room(p, c.s); if (mine < 4 + Math.max(0, slow) * 2.2) return;                                         // too near to the one before me to get round him
    let best = null, most = mine + GAIN; for (const k of [p.k + 1, p.k - 1]) { if (k < 0 || k >= lanes) continue; const q = this.net.lane(p.block, p.against, k), s = c.s / p.len * q.len, [ahead, behind] = room(q, s); if (ahead > most && behind > 4) { best = [q, s]; most = ahead; } }
    if (!best) return; const [q, s] = best, P = this.net.at(q, s, [0, 0, 0, 0]); for (const o of this.others) if (Math.hypot(o.x - P[0], o.z - P[2]) < c.K.length + o.r + 1 && Math.abs(o.y - P[1]) < 3) return;           // a bus or a tram is there
    if (c.next) this.release(c); this.leave(p); this.enter(c, q); c.s = s; c.side = (p.k - q.k) * p.width; c.hints[0].i = c.hints[1].i = 0;
  }

  // The street ahead stays full: he takes another one, if there is one with room.
  turnOff(c, p) { const other = this.net.next(p, this.random); if (other === c.next || full(other.to)) return; this.release(c); c.next = other; other.cars++; other.to.cars++; }

  // Does the chain of those who wait for each other come back to me?  Only the one with the lowest number says yes.
  circle(c) { let o = c; for (let k = 0; k < 14; k++) { const id = o.blocker; o = id > 0 ? this.cars.find((q) => q.id === id) : null; if (!o || o.id < c.id || o.still < 3) return false; if (o === c) return true; } return false; }

  // Metres from my front until my way meets a round thing.
  meets(x, z, r, n) {
    const F = this.F; let best = 1e9;
    for (let k = 0; k < n; k++) {
      const f = F[k], q = F[Math.min(k + 1, n - 1)], dx = x - f[0], dz = z - f[2]; if (dx * dx + dz * dz > (r + PIECE) ** 2) continue;
      let ux = q[0] - f[0], uz = q[2] - f[2], l = Math.hypot(ux, uz); if (l < 0.01) { if (n < 2) continue; const e = F[n - 2]; ux = f[0] - e[0]; uz = f[2] - e[2]; l = Math.hypot(ux, uz) || 1; } ux /= l; uz /= l;
      const along = dx * ux + dz * uz, across = Math.abs(dx * uz - dz * ux); if (across > r || along < (k ? -0.01 : 0) || along > PIECE + (k === n - 1 ? 4 : 0.01)) continue;
      best = Math.min(best, Math.max(0, k * PIECE + along - Math.sqrt(r * r - across * across))); if (best < 1e9) return best;
    }
    return best;
  }

  lights(c, lane, from, keep, look) {                              // -> true when a red light holds him
    for (const [s, code] of lane.stops) {
      const d = from + s - (from ? 0 : c.s); if (d < -0.6 || d > look + 8) continue; const state = colorAt(code, this.time);
      if (state === 'red' || state === 'ready' || state === 'amber' && d > c.v * c.v / (2 * 3.4)) { keep(Math.max(d - WAIT, 0.05), 0, 0.5); return true; }
    }
    return false;
  }
  walker(p, z) { for (const o of this.others) if (o.person) { const P = this.net.at(p, Math.min(z, p.len), [0, 0, 0, 0]); if ((o.x - P[0]) ** 2 + (o.z - P[2]) ** 2 < 16 && Math.abs(o.y - P[1]) < 1.5) return true; } return false; }

  // Does he have to wait at the end of his lane?
  mustWait(c, p, t, D) {
    if (c.push > this.time) return false; const mine = (D + t.len) / Math.max(c.v, 3.5) + 1.2, bold = c.wait > PATIENCE;
    for (const o of this.cars) {
      if (o === c) continue; const q = o.path; this.who = o.id;
      if (q === t.to && o.s - o.K.length < Math.min(c.K.length + 1.5, t.to.len - 0.5) && o.v < 2.5) return true;               // no room behind the junction
      const u = q.turn ? q : o.next; if (!u || u.node !== t.node || u.from === p) continue;
      const hit = this.net.conflict(t, u); if (!hit) continue;
      if (c.wait > LET_IN && o.v < 0.4 && !q.turn) continue;                                                                    // the others have stopped for me
      if (o.wait > LET_IN && c.wait < LET_IN && !q.turn && !full(o.next.to) && D > 2 && D > c.v * c.v / (2 * CALM)) return true;           // he has waited so long that I let him in
      if (q.turn) { if (o.s - o.K.length > hit[1] + 0.8) continue; if (o.v < 0.3 && c.wait > PATIENCE * 2) continue; return true; }                     // he is in the junction already
      const far = q.len - o.s; if (far > 45 || o.held) continue; if (!this.yields(p, t, q, u)) continue;
      if (q.stops.some(([s, code]) => s - o.s > -0.5 && colorAt(code, this.time) !== 'green')) continue;                                          // he has red
      if (o.v < 0.4 && (far > 9 || o.wait > c.wait)) continue; const when = (far + hit[1]) / Math.max(o.v, 3); if (when < (bold ? 1.6 : mine)) return true;
    }
    return false;
  }
  yields(p, t, q, u) {                                             // me from lane p on curve t; the other from q on u
    const ruled = (l) => l.stops.length > 0 || l.lit && l.len < 30, lit = ruled(p) && ruled(q), cross = p.d1[0] * q.d1[1] - p.d1[1] * q.d1[0], cos = p.d1[0] * q.d1[0] + p.d1[1] * q.d1[1];
    if (Math.abs(cross) < 0.15 && cos > 0) return p.key > q.key;                                                                 // side by side into the same lane
    if (!lit) { if (p.yields !== q.yields) return p.yields; if (p.rank !== q.rank) return p.rank < q.rank; }
    if (cos < -0.6) return t.way !== u.way ? t.way > u.way : p.key > q.key;                                                      // left turns wait for those who come towards them
    return cross < 0;                                                                                                            // the one who comes from the right goes first
  }
}
