// Keeps the collision world filled around the camera: city tiles within REACH metres, and whatever other parts add (landmarks, props).
import { Chunk, CollisionWorld, SURF } from './collide.js';
import { hyp } from '../core/math.js';
import { eachWall } from './facade/layout.js';

const REACH = 180, DROP = 260, REGION = 1024, TILE = 256;
const MS = 1.2;                                                    // time in one frame for the next tile, as long as he does not stand on it

// The names of the 16 tiles of a region in the collision world, made once: 400 new texts in each frame are a lot of garbage.
export const tileNames = (r, key) => (r.tileNames ??= Array.from({ length: 16 }, (_, t) => key + '/' + t));

export class Solid {
  name = 'solid';

  constructor(g) { this.g = g; this.world = new CollisionWorld(); this.hit = { n: [0, 1, 0], p: [0, 0, 0] }; this.done = false; this.job = null; }

  // The parts of the city near the player: g.player when there is one, else the camera.
  update(g) {
    const p = g.player?.pos ?? g.cam.pos; let todo = null, best = 1e9;
    for (const [key, r] of g.city.regions) {
      if (r.state !== 'ready') continue; const names = tileNames(r, key);
      for (let t = 0; t < 16; t++) {
        const x0 = r.center[0] - REGION / 2 + (t % 4) * TILE, z1 = r.center[1] + REGION / 2 - Math.floor(t / 4) * TILE, k = names[t];
        const d = hyp(Math.max(x0 - p[0], 0, p[0] - x0 - TILE), Math.max(z1 - TILE - p[2], 0, p[2] - z1)), have = this.world.has(k);
        if (have && d > DROP) this.world.remove(k);
        if (!have && d < REACH && d < best) { best = d; todo = [r, t, k]; }
      }
    }
    for (const k of this.world.chunks.keys()) if (k.includes('/') && !g.city.regions.has(k.slice(0, k.indexOf('/')))) this.world.remove(k);
    if (todo && (!this.job || best === 0 && this.job.key !== todo[2])) this.job = { key: todo[2], run: this.slices(todo[0], todo[1]) };
    if (this.job) {
      const end = g.tool || best === 0 ? Infinity : performance.now() + MS; let r;
      do r = this.job.run.next(); while (!r.done && performance.now() < end);
      if (r.done) { this.world.add(this.job.key, r.value); this.job = null; }
    }
    this.done = !todo && !this.job && g.city.done;
  }

  // Is everything there that the city will ever have at x, z?
  ready(x, z) {
    const rx = Math.floor(x / REGION), rn = Math.floor(-z / REGION), t = 4 * Math.floor((-z - rn * REGION) / TILE) + Math.floor((x - rx * REGION) / TILE);
    return this.world.has(`${rx},${rn}/${t}`) || !(this.g.city.index.regions ?? []).some((r) => r.rx === rx && r.rn === rn);
  }

  // Is something at x, z still on its way?  Not where the city has not asked for the region, or has lost it.
  coming(x, z) { const s = this.g.city.regions.get(`${Math.floor(x / REGION)},${Math.floor(-z / REGION)}`)?.state; return !!s && s !== 'lost' && !this.ready(x, z); }

  // One city tile as triangles; slices() makes the same a little at a time.
  tile(r, t) { const run = this.slices(r, t); let s; do s = run.next(); while (!s.done); return s.value; }

  * slices(r, t) {
    const { ground, walls, roofs } = r.solid, cx = r.center[0], cz = r.center[1], parts = [ground, roofs].filter((m) => m);
    const n = [walls, ...parts].reduce((s, m) => s + (m ? m.tiles[t][1] / 3 : 0), 0), tri = new Float32Array(n * 9), surf = new Uint16Array(n); let o = 0, f = 0;
    if (walls) {
      eachWall(walls, t, (x0, z0, x1, z1, y0, y1) => { x0 += cx; x1 += cx; z0 += cz; z1 += cz; tri.set([x0, y0, z0, x1, y0, z1, x1, y1, z1, x0, y0, z0, x1, y1, z1, x0, y1, z0], o); o += 18; surf[f++] = surf[f++] = SURF.wall; });
      yield;
    }
    for (const m of parts) {
      const words = m.stride / 2, S = new Int16Array(m.vb), U = new Uint16Array(m.vb), [first, count, base = 0] = m.tiles[t];
      for (let i = first; i < first + count; i += 3, f++) {
        for (let c = 0; c < 3; c++) { const v = (m.ib[i + c] + base) * words; tri[o++] = S[v] * 0.02 + cx; tri[o++] = U[v + 2] * 0.01; tri[o++] = S[v + 1] * 0.02 + cz; }
        const v = (m.ib[i] + base) * words;
        surf[f] = m === ground ? SURF.ground + (U[v + 4] & 255) : SURF.roof + (U[v + 5] >> 8);
        if (f % 512 === 511) yield;
      }
    }
    return yield* Chunk.slices(tri, surf);
  }

  heightAt(x, z, y = 1e4) { return this.world.down(x, z, y, this.hit) ? this.hit.y : undefined; }
}
