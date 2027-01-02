// Trunks near the player as solid things: one can hit them, not grind on them.
import { Chunk, SURF } from './collide.js';
import { TILE, HEIGHT, RADIUS, HEDGE, leanOf, leanAt } from './tree_field.js';
import { hyp } from '../core/math.js';

const REACH = 60, DROP = 130;                                      // tiles closer than this are solid, further than this forgotten (metres)
const SIDES = 6, TOP = 3.2;                                        // a trunk is a prism; what is higher up gives way
const LEAST = 2.5;                                                 // lower plants are not solid, but hedges are
const THICK = 0.36;                                                // half of the width of a hedge, share of its half length

export class Trunks {
  constructor(g) { this.g = g; this.done = true; this.have = new Map(); }                           // have: tile -> { key in the collision world, region, field }

  update(fields, p, models) {
    const world = this.g.solid?.world; if (!world) return; let best = REACH, todo = null, region = null;
    const away = (t) => hyp(Math.max(t.x - p[0], 0, p[0] - t.x - TILE), Math.max(t.z - p[2], 0, p[2] - t.z - TILE));
    for (const [name, f] of fields) for (const t of f.tiles) { const d = away(t); if (d < best && !this.have.has(t)) { best = d; todo = t; region = name; } }
    for (const [t, h] of this.have) if (fields.get(h.region) !== h.field || away(t) > DROP) { world.remove(h.key); this.have.delete(t); }
    if (todo) { const field = fields.get(region), c = this.chunk(field, todo, models), key = `trunks:${region}:${todo.first}`; this.have.set(todo, { key, region, field }); if (c) world.add(key, c); }
    this.done = !todo;
  }

  chunk(f, t, models) {
    const tri = [];
    for (let i = t.first; i < t.first + t.count; i++) {
      const o = i * 4, a = f.rec[o + 1], h = (a >>> 16 & 255) * HEIGHT, hedge = (f.rec[o + 2] & 255) >= HEDGE; if (h < LEAST && !hedge) continue;
      const M = models.models[models.sets[f.rec[o + 2] >>> 8 & 255].model]; if (!M.trunk && !hedge) continue;
      const x = t.x + (f.rec[o] & 65535) * (TILE / 65536), z = t.z + (f.rec[o] >>> 16) * (TILE / 65536), y = (a & 65535) * 0.01, half = (a >>> 24) * RADIUS, r = hedge ? 0 : M.trunk * half / M.radius, y1 = y + (hedge ? h * 0.95 : Math.min(TOP, h * 0.5));
      if (hedge) {                                                 // a box along the hedge
        const w = (f.rec[o + 2] >>> 16 & 255) * Math.PI / 128, c = Math.cos(w), s = -Math.sin(w), P = [[1, THICK], [-1, THICK], [-1, -THICK], [1, -THICK]].map(([u, v]) => [x + half * (c * u - s * v), z + half * (s * u + c * v)]);
        for (let k = 0; k < 4; k++) { const [x0, z0] = P[k], [x1, z1] = P[(k + 1) % 4]; tri.push(x0, y - 0.3, z0, x1, y1, z1, x1, y - 0.3, z1, x0, y - 0.3, z0, x0, y1, z0, x1, y1, z1, x, y1, z, x1, y1, z1, x0, y1, z0); }
        continue;
      }
      const [lx, lz] = leanOf(f.rec[o + 3]), aside = leanAt(y1 - y, h), tx = lx * aside, tz = lz * aside, bx = -lx * 0.3, bz = -lz * 0.3;         // how far its top and its bottom stand beside its foot
      for (let s = 0; s < SIDES; s++) {
        const b = s / SIDES * 2 * Math.PI, c = (s + 1) / SIDES * 2 * Math.PI, x0 = x + r * Math.cos(b), z0 = z + r * Math.sin(b), x1 = x + r * Math.cos(c), z1 = z + r * Math.sin(c);
        tri.push(x0 + bx, y - 0.3, z0 + bz, x1 + tx, y1, z1 + tz, x1 + bx, y - 0.3, z1 + bz, x0 + bx, y - 0.3, z0 + bz, x0 + tx, y1, z0 + tz, x1 + tx, y1, z1 + tz, x + tx, y1, z + tz, x1 + tx, y1, z1 + tz, x0 + tx, y1, z0 + tz);
      }
    }
    return tri.length ? new Chunk(new Float32Array(tri), new Uint16Array(tri.length / 9).fill(SURF.prop)) : null;
  }
}
