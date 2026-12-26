// The timetable lives here, away from the picture: web/data/transit.bin (pipeline/pack_transit.py) is loaded, unpacked and searched in this worker.
//   {what: 'start', url}                                                              -> {what: 'ready', types, lines, heads}
//   {what: 'ask', id, clock, x, z, reach, have: Map chain -> number of its last leg}  -> {what: 'answer', id, near: [[chain, shift]], plans: [plan], ways: [way]}
// clock: second of the day.  shift: 0, or 86400 for vehicles whose day began before midnight: their own time is clock + shift.
// A plan is what the game needs to move a vehicle by itself for the next minutes: its present leg and the next one (transit_run.js reads it).
import { load } from '../core/container.js';
import { Timetable } from './transit_decoder.js';

const AHEAD = 6;                                                   // seconds: whoever appears within this time is told now
const DAY = 86400, TUNNEL = 2;

let table = null, meta = null, height = null; const sent = new Set();

// The body of transit.pkl: the bytes of each array were stored plane by plane, because that packs better.
export function unpack({ header, bytes }, body) {
  const out = new Uint8Array(bytes), wide = { u1: 1, i1: 1, u2: 2, i2: 2, u4: 4, i4: 4 }; let at = 0;
  for (const [kind, offset, n] of Object.values(header.arrays)) for (let k = 0, w = wide[kind]; k < w; k++) for (let i = 0, o = offset + k; i < n; i++, o += w) out[o] = body[at++];
  return out.buffer;
}

// One path with everything that is needed along it: x, y (altitude), z in metres of the world, s = distance; tunnels: [from, to, ...] in metres.
export function way(table, height, id) {
  const { a, u } = table, line = table.path(id), S = [], Y = []; let s0 = 0;
  for (let i = a.path_first[id]; i < a.path_first[id + 1]; i++) {
    const piece = a.path_piece[i] >> 1, back = a.path_piece[i] & 1, first = height.first[piece], n = height.first[piece + 1] - first; let length = 0;
    for (let j = a.piece_first[piece]; j < a.piece_first[piece + 1]; j++) length += Math.hypot(a.delta[2 * j], a.delta[2 * j + 1]) / u.cm;
    for (let j = 0; j < n; j++) { S.push(s0 + length * j / (n - 1)); Y.push(height.z[first + (back ? n - 1 - j : j)] / 100); }
    s0 += length;
  }
  const n = line.s.length, x = [], y = [], z = [], s = [];
  for (let i = 0, j = 0, k = 0, h = 0; i < n || j < S.length;) {   // both rows of places in one, without doubles
    const at = i < n && (j >= S.length || line.s[i] <= S[j]) ? line.s[i++] : S[j++];
    if (s.length && at - s[s.length - 1] < 0.05 || at > line.s[n - 1]) continue;
    while (k < n - 2 && line.s[k + 1] <= at) k++; while (h < S.length - 2 && S[h + 1] <= at) h++;
    const t = (at - line.s[k]) / (line.s[k + 1] - line.s[k]), q = S[h + 1] > S[h] ? Math.min(1, Math.max(0, (at - S[h]) / (S[h + 1] - S[h]))) : 0;
    s.push(at); x.push(line.x[k] + (line.x[k + 1] - line.x[k]) * t); z.push(-(line.y[k] + (line.y[k + 1] - line.y[k]) * t)); y.push(Y[h] + (Y[h + 1] - Y[h]) * q);
  }
  const tunnels = [];
  for (let i = a.level_first[id]; i < a.level_first[id + 1]; i++) if (a.level_kind[i] === TUNNEL) tunnels.push(a.level_from[i] / u.cm, a.level_to[i] / u.cm);
  if (height.unknown?.has(id)) tunnels.push(0, line.s[n - 1]); // nobody knows where the vehicle drives (pack_transit.py): it is not shown
  return { id, x: Float32Array.from(x), y: Float32Array.from(y), z: Float32Array.from(z), s: Float32Array.from(s), tunnels };
}

// One leg: a trip, or a movement at a terminus.  Times count from its start.
export function legOf(table, leg, length) {
  const { a, u } = table, profile = a.leg_profile[leg], p = a.profile_pattern[profile], first = a.pattern_first[p], n = a.pattern_first[p + 1] - first, flags = a.pattern_flags[p], K = u.knots - 1;
  const x = new Float32Array(n), arrive = new Float32Array(n), leave = new Float32Array(n), side = new Int8Array(n), section = new Uint16Array(n), knots = new Uint16Array(n * K);
  let t = 0;
  for (let k = 0, i = a.profile_first[profile]; k < n; k++) {
    x[k] = a.point_dist[first + k] / u.cm + (k === 0 && flags & 8 ? length : 0); side[k] = a.point_side[first + k]; section[k] = k; arrive[k] = t;
    if (k > 0 && k < n - 1) t += a.dwell[i - 1] * u.dwell;
    leave[k] = t;
    if (k < n - 1) { const from = a.point_section[first + k] * K; knots.set(a.knots.subarray(from, from + K), k * K); t += a.run[i++]; }
  }
  // the last stop: whatever dwell the table has there belongs to the leg
  const seconds = table.seconds[profile];
  return { leg, start: a.leg_start[leg] * u.start, seconds, line: a.pattern_line[p], head: a.pattern_head[p], path: a.pattern_path[p], flags, x, arrive, leave, side, knots };
}

export function setTable(t, h) { table = t; height = h; }             // for the tests

// have: the last leg that the game knows of a vehicle that it already moves; it may be late, so nothing in between is left out.
export function plan(table, chain, t, have) {
  const { a, u } = table, type = a.chain_type[chain], end = a.chain_first[chain + 1], length = table.types[type].length;
  let leg = a.chain_first[chain];
  while (leg + 1 < end && (a.leg_start[leg + 1] * u.start <= t || a.leg_start[leg] * u.start + table.seconds[a.leg_profile[leg]] <= t)) leg++;
  const legs = []; for (let l = have === undefined ? leg : have + 1; l < Math.min(leg + 2, end); l++) legs.push(legOf(table, l, length));
  return { chain, type, from: table.from[chain], to: table.to[chain], legs };
}

const HANDLERS = {
  async start({ url }) {
    const { meta: m, arrays } = await load(url); meta = m.header;
    table = new Timetable(meta, unpack(m, arrays.body)); height = { z: arrays.z, first: arrays.z_first, unknown: new Set(m.unknown) };
    self.postMessage({ what: 'ready', types: meta.types, lines: meta.lines, heads: meta.heads, units: meta.units });
  },
  ask({ id, clock, x, z, reach, have }) {
    const near = [], plans = [], ways = [], move = [], seen = new Set();
    for (const t of [clock, clock + AHEAD]) for (const v of table.vehicles(t % DAY)) {
      if (seen.has(v.chain)) continue;
      const p = table.at(v.path, v.front - table.types[v.type].length / 2); if (Math.hypot(p.x - x, -p.y - z) > reach) continue;
      seen.add(v.chain);
      const shift = t % DAY >= table.from[v.chain] && t % DAY < table.to[v.chain] ? 0 : DAY; near.push([v.chain, shift]);
      const q = plan(table, v.chain, clock + shift, have.get(v.chain)); if (!q.legs.length) continue;
      plans.push(q);
      for (const l of q.legs) if (!sent.has(l.path)) { sent.add(l.path); const w = way(table, height, l.path); ways.push(w); move.push(w.x.buffer, w.y.buffer, w.z.buffer, w.s.buffer); }
    }
    self.postMessage({ what: 'answer', id, clock, near, plans, ways }, move);
  },
};

if (typeof self !== 'undefined' && typeof document === 'undefined' && typeof WorkerGlobalScope !== 'undefined') {
  // an error goes to the page, which throws it: a worker's own errors are easily overlooked
  self.onmessage = async ({ data }) => { try { await HANDLERS[data.what](data); } catch (e) { self.postMessage({ what: 'error', error: String(e?.stack ?? e) }); } };
}
