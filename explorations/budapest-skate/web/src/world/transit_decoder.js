// The timetable of a day: where every vehicle is at each second.  This class is the text of docs/sources/transit.md, word for word (tests/transit.test.mjs compares both);
// pipeline/transit_check.py proves it against the Python that made the data.  Everything of the game's own is in transit_worker.js and transit.js.
export class Timetable {
  // header: the parsed JSON. buffer: ArrayBuffer with the arrays.
  constructor(header, buffer) {
    const kinds = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array };
    const a = this.a = {}, u = this.u = header.units;
    for (const name in header.arrays) {
      const [kind, offset, count] = header.arrays[name];
      a[name] = new kinds[kind](buffer, offset, count);
    }
    this.types = header.types;
    this.polylines = [];
    this.seconds = Uint32Array.from(a.profile_pattern, (p, k) => {      // how long each profile takes
      let t = 0, i = a.profile_first[k];
      for (let n = a.pattern_first[p + 1] - a.pattern_first[p] - 1; n > 0; n--, i++) t += a.run[i] + a.dwell[i] * u.dwell;
      return t;
    });
    const n = a.chain_type.length;
    this.slots = Array.from({ length: 2 * 288 + 1 }, () => []);         // the vehicles of every five minutes of two days
    this.from = new Float64Array(n);                                    // when each vehicle is seen first and last
    this.to = new Float64Array(n);
    const flags = leg => a.pattern_flags[a.profile_pattern[a.leg_profile[leg]]];
    for (let c = 0; c < n; c++) {
      const i = a.chain_first[c], j = a.chain_first[c + 1] - 1;
      this.from[c] = a.leg_start[i] * u.start - (flags(i) & 1 ? 0 : u.linger);
      this.to[c] = a.leg_start[j] * u.start + this.seconds[a.leg_profile[j]] + (flags(j) & 2 ? 0 : u.linger);
      for (let k = Math.max(0, Math.floor(this.from[c] / 300)); k * 300 < this.to[c]; k++) this.slots[k].push(c);
    }
  }

  // Polyline of a path in metres: x east, y north, s distance along.
  path(k) {
    if (this.polylines[k]) return this.polylines[k];
    const a = this.a, x = [], y = [];
    for (let i = a.path_first[k]; i < a.path_first[k + 1]; i++) {
      const piece = a.path_piece[i] >> 1, px = [a.piece_start[2 * piece]], py = [a.piece_start[2 * piece + 1]];
      for (let j = a.piece_first[piece]; j < a.piece_first[piece + 1]; j++) {
        px.push(px[px.length - 1] + a.delta[2 * j]);
        py.push(py[py.length - 1] + a.delta[2 * j + 1]);
      }
      if (a.path_piece[i] & 1) { px.reverse(); py.reverse(); }
      for (let j = x.length ? 1 : 0; j < px.length; j++) { x.push(px[j] / this.u.cm); y.push(py[j] / this.u.cm); }
    }
    const s = new Float64Array(x.length);
    for (let i = 1; i < s.length; i++) s[i] = s[i - 1] + Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
    return this.polylines[k] = { x: Float64Array.from(x), y: Float64Array.from(y), s };
  }

  // Point of a path at a distance, and the direction there. Beyond its ends the path goes straight on.
  at(k, distance) {
    const { x, y, s } = this.path(k);
    let lo = 0, hi = s.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m] <= distance) lo = m; else hi = m; }
    const d = s[hi] - s[lo], dx = (x[hi] - x[lo]) / d, dy = (y[hi] - y[lo]) / d, q = distance - s[lo];
    return { x: x[lo] + dx * q, y: y[lo] + dy * q, dx, dy };
  }

  // null, or { kind, layer } where the path is on a bridge (1), in a tunnel (2) or under a building (3).
  level(k, distance) {
    const a = this.a, cm = distance * this.u.cm;
    for (let i = a.level_first[k]; i < a.level_first[k + 1]; i++)
      if (cm >= a.level_from[i] && cm <= a.level_to[i]) return { kind: a.level_kind[i], layer: a.level_layer[i] };
    return null;
  }

  // Part of the way between two stops that is done after x of the 16 equal steps of time. A smooth curve without overshoot.
  // comes, goes: true where the line crosses the border of the drawn area. There the vehicle is moving. At a stop it stands.
  share(section, x, comes, goes) {
    const n = this.u.knots, o = section * (n - 1) - 1, knots = this.a.knots;
    const f = k => k <= 0 ? 0 : k >= n ? 1 : knots[o + k] / this.u.fraction, d = k => f(k + 1) - f(k);
    const slope = k => {
      if (k === 0) return comes ? d(0) : 0;
      if (k === n) return goes ? d(n - 1) : 0;
      const p = d(k - 1), q = d(k);
      return p * q <= 0 ? 0 : 2 * p * q / (p + q);
    };
    const i = Math.min(Math.floor(x), n - 1), t = x - i, m0 = slope(i), m1 = slope(i + 1), e = d(i);
    return f(i) + t * (m0 + t * (3 * e - 2 * m0 - m1 + t * (m0 + m1 - 2 * e)));
  }

  // Distance of the front along the path, some seconds after the start of a profile.
  front(profile, seconds, length) {
    const a = this.a, u = this.u, pattern = a.profile_pattern[profile];
    const first = a.pattern_first[pattern], last = a.pattern_first[pattern + 1] - 1, flags = a.pattern_flags[pattern];
    let t = seconds, i = a.profile_first[profile];
    for (let k = first; k < last; k++, i++) {
      const x0 = a.point_dist[k] / u.cm + (k === first && flags & 8 ? length : 0), x1 = a.point_dist[k + 1] / u.cm;
      if (t <= 0) return { front: x0, stands: true };
      if (t < a.run[i]) {
        const comes = k === first && (flags & 1) !== 0, goes = k === last - 1 && (flags & 2) !== 0;
        return { front: x0 + (x1 - x0) * this.share(a.point_section[k], t / a.run[i] * u.knots, comes, goes), stands: false };
      }
      t -= a.run[i];
      if (t <= a.dwell[i] * u.dwell) return { front: x1, stands: true };
      t -= a.dwell[i] * u.dwell;
    }
    return { front: a.point_dist[last] / u.cm, stands: true };
  }

  // All vehicles at a second of the day (0 to 86400, fractions allowed).
  vehicles(clock) {
    const a = this.a, u = this.u, out = [];
    for (let t = clock; t <= clock + 86400; t += 86400) for (const c of this.slots[Math.floor(t / 300)]) {
      if (t < this.from[c] || t >= this.to[c]) continue;
      const end = a.chain_first[c + 1];
      let leg = a.chain_first[c];
      while (leg + 1 < end && a.leg_start[leg + 1] * u.start <= t) leg++;
      // In a break the vehicle stands where its next leg begins.
      if (leg + 1 < end && a.leg_start[leg] * u.start + this.seconds[a.leg_profile[leg]] <= t) leg++;
      const profile = a.leg_profile[leg], start = a.leg_start[leg] * u.start, pattern = a.profile_pattern[profile];
      const { front, stands } = this.front(profile, t - start, this.types[a.chain_type[c]].length);
      out.push({
        chain: c, type: a.chain_type[c], line: a.pattern_line[pattern], head: a.pattern_head[pattern], path: a.pattern_path[pattern],
        front, stands, turned: (a.pattern_flags[pattern] & 16) !== 0,
        trip: t >= start && t < start + this.seconds[profile] && !(a.pattern_flags[pattern] & 4),
      });
    }
    return out;
  }
}
