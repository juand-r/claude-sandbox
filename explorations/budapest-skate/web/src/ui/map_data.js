// The town map as numbers: reads data/map/streets.bin and map.bin (made by pipeline/pack_map.py) and answers questions about streets and places.
import { load } from '../core/container.js';
import { searchIndex, search } from './names.js';

export const ROMAN = ['I', 'II', 'III', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV'];
export const BRIDGE = 16, TUNNEL = 32, CLASS = 15;                 // flags and mask in the class of a street line
const CELL = 128, OFF = 16384, SIDE = 256;                         // grid for "which street is near": metres per cell, shift to positive numbers, cells per side
const DATA = './data/map/';

// Lines of a layer: all points one after the other in metres, start[i] .. start[i + 1] is line i; box: x0, z0, x1, z1 of each line.
export function unpack(a, p, unit = 1) {
  const n = a[p + 'n'], first = a[p + 'p'], dx = a[p + 'x'], dz = a[p + 'z'], start = new Uint32Array(n.length + 1), x = new Int16Array(dx.length + n.length), z = new Int16Array(x.length), box = new Int16Array(n.length * 4);
  for (let i = 0, o = 0, k = 0; i < n.length; i++) {
    let X = first[2 * i], Z = first[2 * i + 1], x0 = X, x1 = X, z0 = Z, z1 = Z; start[i] = o; x[o] = X; z[o++] = Z;
    for (let e = k + n[i]; k < e; k++) { X += dx[k] * unit; Z += dz[k] * unit; x[o] = X; z[o++] = Z; if (X < x0) x0 = X; if (X > x1) x1 = X; if (Z < z0) z0 = Z; if (Z > z1) z1 = Z; }
    start[i + 1] = o; box[4 * i] = x0; box[4 * i + 1] = z0; box[4 * i + 2] = x1; box[4 * i + 3] = z1;
  }
  return { count: n.length, start, x, z, box };
}

const layersOf = (meta, a) => Object.fromEntries(Object.entries(meta.units).map(([k, unit]) => [k, unpack(a, k, unit)]));

export class StreetMap {
  constructor() { this.ready = false; }

  load(url = DATA + 'streets.bin') { return this.loading ??= load(url).then(({ meta, arrays }) => this.take(meta, arrays)); }

  take(meta, a) {
    this.lines = unpack(a, 'l'); this.lines.cls = a.lc; this.lines.street = a.ls;                // street: number of the name + 1, 0 = without a name
    this.names = meta.names.split('\n').map((name, id) => ({ id, name, kind: 'street', x: a.sp[2 * id], z: a.sp[2 * id + 1], yaw: a.sa[id] / 256 * 2 * Math.PI, mask: a.sd[id], length: a.sl[id], known: !!a.sk[id] }));
    this.layers = layersOf(meta, a); this.grid(); this.ready = true; return this;
  }

  grid() {                                                         // for each cell the segments that cross it, packed one after the other
    const { x, z, start, count } = this.lines, n = new Uint32Array(SIDE * SIDE + 1);
    const each = (fn) => { for (let l = 0; l < count; l++) for (let k = start[l]; k < start[l + 1] - 1; k++) {
      const i0 = Math.min(x[k], x[k + 1]) + OFF >> 7, i1 = Math.max(x[k], x[k + 1]) + OFF >> 7, j0 = Math.min(z[k], z[k + 1]) + OFF >> 7, j1 = Math.max(z[k], z[k + 1]) + OFF >> 7;
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(j * SIDE + i, k, l);
    } };
    each((c) => { n[c + 1]++; }); for (let c = 0; c < SIDE * SIDE; c++) n[c + 1] += n[c];
    const at = n.slice(), seg = new Uint32Array(n.at(-1)), line = new Uint16Array(seg.length); each((c, k, l) => { seg[at[c]] = k; line[at[c]++] = l; });
    this.cells = n; this.seg = seg; this.line = line;
  }

  // Nearest point on a street within r metres: {x, z, d, yaw, cls, bridge, id, name, known, district} or null.  most: largest class that counts (4: streets, 5: also those for walkers, 7: all)
  near(px, pz, r = 60, most = 5, named = true) {
    const { x, z, cls, street } = this.lines; let best = r * r, hit = -1, own = 0, hx = 0, hz = 0;
    const i0 = Math.max(0, px - r + OFF >> 7), i1 = Math.min(SIDE - 1, px + r + OFF >> 7), j0 = Math.max(0, pz - r + OFF >> 7), j1 = Math.min(SIDE - 1, pz + r + OFF >> 7);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (let c = j * SIDE + i, s = this.cells[c], e = this.cells[c + 1]; s < e; s++) {
      const l = this.line[s], k = this.seg[s]; if ((cls[l] & CLASS) > most || cls[l] & TUNNEL || named && !street[l]) continue;
      const ax = x[k], az = z[k], dx = x[k + 1] - ax, dz = z[k + 1] - az, t = Math.min(1, Math.max(0, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz || 1))), qx = ax + dx * t, qz = az + dz * t, d = (px - qx) ** 2 + (pz - qz) ** 2;
      if (d < best) { best = d; hit = k; own = l; hx = qx; hz = qz; }
    }
    if (hit < 0) return null;
    const n = this.names[street[own] - 1];
    return { x: hx, z: hz, d: Math.sqrt(best), yaw: Math.atan2(x[hit + 1] - x[hit], z[hit] - z[hit + 1]), cls: cls[own] & CLASS, bridge: !!(cls[own] & BRIDGE), id: n?.id ?? null, name: n?.name ?? '', known: !!n?.known, district: n ? districts(n.mask) : '' };
  }
}

export const districts = (mask) => ROMAN.filter((_, k) => mask >> k & 1).join('., ');

// Everything of the large map that is not a street.
export class TownMap {
  constructor(streets) { this.streets = streets; this.ready = false; }

  load(url = DATA + 'map.bin') { return this.loading ??= Promise.all([load(url), this.streets.load()]).then(([{ meta, arrays }]) => this.take(meta, arrays)); }

  take(meta, a) {
    this.source = meta.source; this.layers = { ...this.streets.layers, ...layersOf(meta, a) }; this.lines = this.streets.lines;
    this.hills = { x: a.hp, d: a.hd, steep: a.hs, count: a.hs.length };                            // x: pairs of a foot; d: all steps in x, then all steps in z
    this.districts = meta.districts;
    const also = meta.also.split('\n'); this.places = meta.places.split('\n').map((name, i) => ({ name, also: also[i] ? also[i].split(';') : [], kind: meta.kinds[a.pk[i]], rank: a.pr[i], x: a.pp[2 * i], z: a.pp[2 * i + 1] }));
    // Famous places first, then long streets
    this.index = searchIndex([...this.places.map((p) => Object.assign(p, { weight: 0.9 - p.rank * 0.2 })), ...this.streets.names.map((s) => Object.assign(s, { weight: (s.known ? 0.35 : 0) + Math.min(0.25, s.length / 12000) }))]);
    this.ready = true; return this;
  }

  find(query, limit) { return search(this.index, query, limit); }
}
