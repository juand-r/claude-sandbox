// Keeps the collision world filled around the camera: city tiles within REACH metres, and whatever other parts add (landmarks, props).
import { Chunk, CollisionWorld, SURF } from './collide.js';

const REACH = 180, DROP = 260, REGION = 1024, TILE = 256;

export class Solid {
  name = 'solid';

  constructor(g) { this.g = g; this.world = new CollisionWorld(); this.hit = { n: [0, 1, 0], p: [0, 0, 0] }; this.done = false; }

  // The parts of the city near the player: g.player when there is one, else the camera.
  update(g) {
    const p = g.player?.pos ?? g.cam.pos; let todo = null, best = 1e9;
    for (const [key, r] of g.city.regions) {
      if (r.state !== 'ready') continue;
      for (let t = 0; t < 16; t++) {
        const x0 = r.center[0] - REGION / 2 + (t % 4) * TILE, z1 = r.center[1] + REGION / 2 - Math.floor(t / 4) * TILE, k = key + '/' + t;
        const d = Math.hypot(Math.max(x0 - p[0], 0, p[0] - x0 - TILE), Math.max(z1 - TILE - p[2], 0, p[2] - z1)), have = this.world.has(k);
        if (have && d > DROP) this.world.remove(k);
        if (!have && d < REACH && d < best) { best = d; todo = [r, t, k]; }
      }
    }
    for (const k of this.world.chunks.keys()) if (k.includes('/') && !g.city.regions.has(k.slice(0, k.indexOf('/')))) this.world.remove(k);
    if (todo) this.world.add(todo[2], this.tile(todo[0], todo[1]));
    this.done = !todo && g.city.done;
  }

  // Is everything there that the city will ever have at x, z?
  ready(x, z) {
    const rx = Math.floor(x / REGION), rn = Math.floor(-z / REGION), t = 4 * Math.floor((-z - rn * REGION) / TILE) + Math.floor((x - rx * REGION) / TILE);
    return this.world.has(`${rx},${rn}/${t}`) || !(this.g.city.index.regions ?? []).some((r) => r.rx === rx && r.rn === rn);
  }

  tile(r, t) {                                                     // one city tile as triangles
    const { ground, walls, roofs } = r.solid, cx = r.center[0], cz = r.center[1], parts = [[ground, 6, 12], [walls, 10, 20], [roofs, 6, 12]].filter(([m]) => m);
    const n = parts.reduce((s, [m]) => s + m.tiles[t][1] / 3, 0), tri = new Float32Array(n * 9), surf = new Uint16Array(n); let o = 0, f = 0;
    for (const [m, words] of parts) {
      const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), [first, count] = m.tiles[t];
      for (let i = first; i < first + count; i += 3, f++) {
        for (let c = 0; c < 3; c++) { const v = m.ib[i + c] * words; tri[o++] = S[v] * 0.02 + cx; tri[o++] = U[v + 2] * 0.01; tri[o++] = S[v + 1] * 0.02 + cz; }
        const v = m.ib[i] * words;
        surf[f] = m === ground ? SURF.ground + (U[v + 4] & 255) : m === walls ? SURF.wall : SURF.roof + (U[v + 5] >> 8);
      }
    }
    return new Chunk(tri, surf);
  }

  heightAt(x, z, y = 1e4) { return this.world.down(x, z, y, this.hit) ? this.hit.y : undefined; }
}
