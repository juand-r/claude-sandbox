// Trunks near the player as solid things: one can hit them, not grind on them.
import { Chunk, SURF } from './collide.js';
import { TILE, HEIGHT, RADIUS } from './tree_field.js';

const REACH = 60, DROP = 130;                                      // tiles closer than this are solid, further than this forgotten (metres)
const SIDES = 6, TOP = 3.2;                                        // a trunk is a prism; what is higher up gives way
const LEAST = 2.5;                                                 // lower plants are not solid

export class Trunks {
  constructor(g) { this.g = g; this.done = true; this.have = new Map(); }

  update(fields, p, models) {
    const world = this.g.solid?.world; if (!world) return; let best = REACH, todo = null; const live = new Set();
    for (const [key, f] of fields) for (const t of f.tiles) {
      const d = Math.hypot(Math.max(t.x - p[0], 0, p[0] - t.x - TILE), Math.max(t.z - p[2], 0, p[2] - t.z - TILE)); if (d > DROP) continue;
      const k = `trunks:${key}:${t.first}`; live.add(k); if (d < best && !this.have.has(k)) { best = d; todo = [k, f, t]; }
    }
    for (const k of this.have.keys()) if (!live.has(k)) { world.remove(k); this.have.delete(k); }
    if (todo) { const [k, f, t] = todo, c = this.chunk(f, t, models); this.have.set(k, true); if (c) world.add(k, c); }
    this.done = !todo;
  }

  chunk(f, t, models) {
    const tri = [];
    for (let i = t.first; i < t.first + t.count; i++) {
      const o = i * 4, a = f.rec[o + 1], h = (a >>> 16 & 255) * HEIGHT; if (h < LEAST) continue;
      const M = models.models[models.sets[f.rec[o + 2] >>> 8 & 255].model]; if (!M.trunk) continue;
      const x = t.x + (f.rec[o] & 65535) * (TILE / 65536), z = t.z + (f.rec[o] >>> 16) * (TILE / 65536), y = (a & 65535) * 0.01, r = M.trunk * (a >>> 24) * RADIUS / M.radius, y1 = y + Math.min(TOP, h * 0.5);
      for (let s = 0; s < SIDES; s++) {
        const b = s / SIDES * 2 * Math.PI, c = (s + 1) / SIDES * 2 * Math.PI, x0 = x + r * Math.cos(b), z0 = z + r * Math.sin(b), x1 = x + r * Math.cos(c), z1 = z + r * Math.sin(c);
        tri.push(x0, y - 0.3, z0, x1, y1, z1, x1, y - 0.3, z1, x0, y - 0.3, z0, x0, y1, z0, x1, y1, z1, x, y1, z, x1, y1, z1, x0, y1, z0);
      }
    }
    return tri.length ? new Chunk(new Float32Array(tri), new Uint16Array(tri.length / 9).fill(SURF.prop)) : null;
  }
}
