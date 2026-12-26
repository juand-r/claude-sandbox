// What a tram or a bus finds on its way besides the player: red lights and cars.  Lights and cars belong to the traffic (traffic.js, traffic_net.js).  No drawing: runs in node.
import { colorAt } from './traffic_net.js';

const CELL = 32, STEP = 4;                                         // metres: squares of the index; steps along the path of a vehicle
const BESIDE = 13;                                                 // metres: so far beside the track the stop line of the cars may lie (trams run in the middle of the boulevards)
const SAME = 0.85;                                                 // cosine between the lane and the path: the light is for this direction
const APART = 28;                                                  // metres: two stop lines of one junction on one path that are closer than this are the same light
const square = (a, b) => (a + 4096) * 8192 + b + 4096;              // number of a square of the index
const CALM = 1.6;                                                  // m/s2: at amber he stops if this is enough

// All stop lines with a light near the camera, worked out a few at a time.
export class StopLines {
  constructor(net) { this.net = net; this.cells = new Map(); this.known = new Set(); this.todo = []; }

  around(x, z, reach) { const { net, known, todo } = this; for (const b of net.near(x, z, reach)) if (!known.has(b) && (net.stops.has(b * 2) || net.stops.has(b * 2 + 1))) { known.add(b); todo.push(b); } }
  get ready() { return !this.todo.length; }

  work(streets = Infinity) {
    const { net, todo } = this, P = [0, 0, 0, 0], Q = [0, 0, 0, 0]; for (; streets > 0 && todo.length; streets--) {
      const block = todo.pop(); for (let d = 0; d < 2; d++) {
        if (!net.stops.has(block * 2 + d) || !net.lanes(block, d)) continue; const lane = net.lane(block, d, 0);
        for (const [s, code] of lane.stops) { net.at(lane, s, P); net.at(lane, s - 1, Q); const l = Math.hypot(P[0] - Q[0], P[2] - Q[2]) || 1, k = square(Math.floor(P[0] / CELL), Math.floor(P[2] / CELL)); (this.cells.get(k) ?? this.cells.set(k, []).get(k)).push({ x: P[0], y: P[1], z: P[2], ux: (P[0] - Q[0]) / l, uz: (P[2] - Q[2]) / l, code }); }
      }
    }
  }

  // Stop lines for a path between two distances -> [{s, code}], nearest first.
  along(way, from, to, list) {
    const P = [0, 0, 0], Q = [0, 0, 0]; let i = 0;
    for (let s = from; s < to; s += STEP) {
      i = way.at(s, i, P); way.at(s + STEP, i, Q); const l = Math.hypot(Q[0] - P[0], Q[2] - P[2]) || 1, ux = (Q[0] - P[0]) / l, uz = (Q[2] - P[2]) / l, a = Math.floor(P[0] / CELL), b = Math.floor(P[2] / CELL); let best = null, near = BESIDE;
      for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) { const c = this.cells.get(square(a + j, b + k)); if (c) for (const h of c) {
        if (h.ux * ux + h.uz * uz < SAME || Math.abs(h.y - P[1]) > 4) continue; const x = h.x - P[0], z = h.z - P[2], on = x * ux + z * uz, off = Math.abs(x * uz - z * ux); if (on >= 0 && on < STEP && off < near) { near = off; best = { s: s + on, code: h.code }; }
      } }
      if (best && !list.some((o) => o.code === best.code && best.s - o.s < APART)) list.push(best);
    }
    return list;
  }
}

// Metres from the front of a vehicle to the next light that stops it; Infinity when none does.  Looks 20 m farther ahead in each frame.
export function redLight(v, lines, clock, far) {
  let q = v.lights; if (!q || q.leg !== v.leg) q = v.lights = { leg: v.leg, to: v.front, list: [] };
  if (q.to < v.front + far) { lines.along(v.leg.way, q.to, q.to + 5 * STEP, q.list); q.to += 5 * STEP; }
  while (q.list.length && q.list[0].s < v.front) q.list.shift();
  for (const h of q.list) { const d = h.s - v.front, state = colorAt(h.code, clock); if (state === 'red' || state === 'ready' || state === 'amber' && v.speed * v.speed / (2 * CALM) < d) return d; }
  return Infinity;
}
