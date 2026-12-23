// Plane geometry of the rules: which polygon is a point in, and lines along streets.  Points are [x, z] unless said otherwise.

export const flat = (p) => Math.hypot(p[0], p[1]);
export const away = (x, z, p) => Math.hypot(p[0] - x, p[p.length - 1] - z);                      // distance to [x, z] or [x, y, z]

// Distance from a point to the piece a-b.  -> [metres, share of the way from a to b]
export function toPiece(x, z, ax, az, bx, bz) {
  const dx = bx - ax, dz = bz - az, l = dx * dx + dz * dz, t = l ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / l)) : 0;
  return [Math.hypot(ax + dx * t - x, az + dz * t - z), t];
}

// A line of points [x, z] or [x, y, z] that knows its length.
export class Path {
  constructor(points) {
    if (points.length < 2) throw new Error('A path needs two points');
    this.p = points.map((q) => (q.length === 3 ? q : [q[0], 0, q[1]])); this.s = [0];
    for (let i = 1; i < points.length; i++) this.s.push(this.s[i - 1] + Math.hypot(this.p[i][0] - this.p[i - 1][0], this.p[i][2] - this.p[i - 1][2]));
    this.length = this.s[this.s.length - 1]; this.i = 0;
  }

  // Place after s metres -> out [x, y, z]; out.yaw is the direction (0 north, clockwise)
  at(s, out = [0, 0, 0]) {
    const S = this.s, P = this.p, n = P.length - 2; let i = Math.min(this.i, n);
    while (i < n && s > S[i + 1]) i++; while (i > 0 && s < S[i]) i--; this.i = i;
    const a = P[i], b = P[i + 1], l = S[i + 1] - S[i], t = l ? Math.min(1, Math.max(0, (s - S[i]) / l)) : 0;
    for (let k = 0; k < 3; k++) out[k] = a[k] + (b[k] - a[k]) * t;
    out.yaw = Math.atan2(b[0] - a[0], -(b[2] - a[2]));
    return out;
  }

  // Nearest place on the line -> [metres away from it, metres along it]
  near(x, z) {
    let best = 1e9, along = 0; const P = this.p;
    for (let i = 1; i < P.length; i++) { const [d, t] = toPiece(x, z, P[i - 1][0], P[i - 1][2], P[i][0], P[i][2]); if (d < best) { best = d; along = this.s[i - 1] + (this.s[i] - this.s[i - 1]) * t; } }
    return [best, along];
  }
}

export function inRing(ring, x, z) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const zi = ring[i][1], zj = ring[j][1];
    if (zi > z !== zj > z && x < (ring[j][0] - ring[i][0]) * (z - zi) / (zj - zi) + ring[i][0]) inside = !inside;
  }
  return inside;
}
// Outer rings and holes alike: inside when an odd number of them is around the point
export const inRings = (rings, x, z) => { let c = false; for (const r of rings) if (inRing(r, x, z)) c = !c; return c; };

// Many polygons that may be asked every frame.  A grid knows for each cell whether it lies wholly in one polygon, or which ones to test.
export class Zones {
  constructor(shapes, cell = 128) {                                // shapes: list of lists of rings
    let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9;
    for (const rings of shapes) for (const r of rings) for (const [x, z] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
    Object.assign(this, { shapes, cell, x0, z0, nx: Math.max(1, Math.ceil((x1 - x0) / cell)), nz: Math.max(1, Math.ceil((z1 - z0) / cell)) });
    this.whole = new Int16Array(this.nx * this.nz).fill(-1); this.edge = new Map();
    shapes.forEach((rings, i) => this.put(rings, i));
  }

  put(rings, i) {
    const { nx, nz, cell, x0, z0 } = this, cross = Array.from({ length: nz }, () => []), touched = new Set();
    for (const r of rings) for (let k = 0, j = r.length - 1; k < r.length; j = k++) {
      const [ax, az] = r[j], [bx, bz] = r[k], lo = Math.min(az, bz), hi = Math.max(az, bz), j0 = Math.max(0, Math.floor((lo - z0) / cell)), j1 = Math.min(nz - 1, Math.floor((hi - z0) / cell));
      const at = (z) => (bz === az ? ax : ax + (bx - ax) * Math.min(1, Math.max(0, (z - az) / (bz - az))));
      for (let q = j0; q <= j1; q++) {
        const za = z0 + q * cell, zb = za + cell, mid = za + cell / 2, xa = bz === az ? Math.min(ax, bx) : Math.min(at(za), at(zb)), xb = bz === az ? Math.max(ax, bx) : Math.max(at(za), at(zb));
        for (let p = Math.max(0, Math.floor((xa - x0) / cell)), e = Math.min(nx - 1, Math.floor((xb - x0) / cell)); p <= e; p++) touched.add(q * nx + p);
        if (az > mid !== bz > mid) cross[q].push(at(mid));
      }
    }
    for (const c of touched) { if (!this.edge.has(c)) this.edge.set(c, []); this.edge.get(c).push(i); }
    cross.forEach((xs, q) => {
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) for (let p = Math.max(0, Math.ceil((xs[k] - x0) / cell - 0.5)), e = Math.min(nx - 1, Math.floor((xs[k + 1] - x0) / cell - 0.5)); p <= e; p++) { const c = q * nx + p; if (!touched.has(c)) this.whole[c] = i; }
    });
  }

  at(x, z) {
    const p = Math.floor((x - this.x0) / this.cell), q = Math.floor((z - this.z0) / this.cell); if (p < 0 || q < 0 || p >= this.nx || q >= this.nz) return -1;
    const c = q * this.nx + p, w = this.whole[c]; if (w >= 0) return w;
    const list = this.edge.get(c); if (list) for (const i of list) if (inRings(this.shapes[i], x, z)) return i;
    return -1;
  }
}
