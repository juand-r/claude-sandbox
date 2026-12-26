// Finds ways for the robot of missions_play.mjs over the ground, stairs, walls and water that the game itself collides with, in cells of one metre.
// Careful on purpose: jumps only over what is lower than a gate, and no climbing.  What cannot be reached like this can only be reached by a player with an idea.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { Chunk, CollisionWorld, SURF } from '../web/src/world/collide.js';
import { parse } from '../web/src/core/container.js';
import { cityDir } from './skate_world.mjs';

globalThis.WebGL2RenderingContext ??= class {};                    // models.js asks for its numbers when it is loaded, and there is no graphics chip here
const { solidTriangles, yawQuat } = await import('../web/src/world/models.js');

const REGION = 1024, TILE = 256;
const UP = 0.55, DOWN = 3;                                         // metres: highest step up, deepest drop between two cells
const BODY = 0.55, WIDE = 0.95;                                    // metres of room to every side: enough to pass, enough to ride
const FLOOR = 3;                                                   // metres between two levels at the same place: a bridge and the street below it
const MOST = 60000, EACH = 500;                                    // cells that are looked at before a way is given up, and so many more for each metre to the goal
const EAGER = 1.35;                                                // more than 1: straight at the goal, a way may then be a little longer than the shortest
export const LOW = 1.3; const OVER = [2, 3, 4], HOP = 8;                        // metres: what he can jump over from slow skating; the cells behind it in which he may land; what such a jump costs, in metres of way
const SHUN = 2.5, DEAR = 25;                                       // metres around a place where he was held up, and what a cell there costs more
const SIDES = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

// The landmarks as the game collides with them (world/landmarks.js), those near the loaded regions: bridges, stairs and roofs that the packed city leaves to their models.
export function addLandmarks(g, world) {
  const dir = cityDir() + '/../sights/';                            // the packer writes both beside each other (pipeline/pack_landmarks.py)
  for (const { name, unit, place: p, min, max } of JSON.parse(fs.readFileSync(dir + 'index.json', 'utf8')).list) {
    const r = Math.hypot(Math.max(-min[0], max[0]), Math.max(-min[2], max[2]));
    if (![...g.city.regions.values()].some(({ center: c }) => Math.max(Math.abs(p.x - c[0]), Math.abs(p.z - c[1])) < REGION / 2 + r)) continue;
    const b = zlib.gunzipSync(fs.readFileSync(`${dir}${name}.bin`)), { arrays: a } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); if (!a.cv) continue;
    const t = solidTriangles({ solid: { v: a.cv, i: a.ci }, unit }, [p.x, p.y, p.z], yawQuat(p.yaw)); world.add('landmark:' + name, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true));
  }
}

class Heap {                                                       // smallest first
  constructor() { this.k = []; this.v = []; }
  push(k, v) { const { k: K, v: V } = this; let i = K.length; while (i > 0) { const p = (i - 1) >> 1; if (K[p] <= k) break; K[i] = K[p]; V[i] = V[p]; i = p; } K[i] = k; V[i] = v; }
  pop() {
    const { k: K, v: V } = this, top = V[0], k = K.pop(), v = V.pop(), n = K.length; if (!n) return top;
    let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && K[c + 1] < K[c]) c++; if (K[c] >= k) break; K[i] = K[c]; V[i] = V[c]; i = c; } K[i] = k; V[i] = v; return top;
  }
}

export class Ways {
  constructor(g) { this.g = g; this.world = new CollisionWorld(); this.hit = { n: [0, 0, 0], p: [0, 0, 0] }; this.water = g.city.index.ground.water; this.cells = new Map(); this.shunned = []; addLandmarks(g, this.world); }

  shun(p) { this.shunned.push(p); }                                // a place where he was held up: ways round it are preferred from now on

  tile(x, z) {                                                     // the city is loaded piece by piece, where a way looks
    const rx = Math.floor(x / REGION), rn = Math.floor(-z / REGION), t = 4 * Math.floor((-z - rn * REGION) / TILE) + Math.floor((x - rx * REGION) / TILE), key = `${rx},${rn}/${t}`;
    if (this.world.has(key)) return true; const r = this.g.city.regions.get(`${rx},${rn}`); if (!r) return false; this.world.add(key, this.g.solid.tile(r, t)); this.g.street?.tile(this.world, rx, rn, t); return true;
  }

  // Height of the ground in a cell, looked at from y, or undefined; `room` metres around it are free of walls
  stand(i, j, y, room) {
    const x = i + 0.5, z = j + 0.5; if (!this.tile(x, z) || !this.world.down(x, z, y + UP + 0.15, this.hit) || this.hit.surf === this.water) return undefined;
    const h = this.hit.y, key = `${i},${j},${Math.round(h * 10)}`; let free = this.cells.get(key);
    if (free === undefined) { free = WIDE + 1; this.world.sphere([x, h + 0.25 + WIDE, z], WIDE, (nx, ny, nz, depth) => { if (Math.abs(ny) < 0.6) free = Math.min(free, WIDE - depth); }); this.world.sphere([x, h + 0.25 + BODY, z], BODY, (nx, ny) => { if (Math.abs(ny) < 0.6) free = 0; }); this.cells.set(key, free); }
    return free >= room ? h : undefined;
  }

  // -> {done, way: [[x, y, z], ...], length}; without `done` the way leads to the place that is nearest to the goal
  find(from, to, reach = 2) { const wide = this.search(from, to, reach, WIDE); return wide.done ? wide : this.search(from, to, reach, BODY); }

  search(from, to, reach, room) {
    const i0 = Math.floor(from[0]), j0 = Math.floor(from[2]), id = (i, j, h) => (i + 16384) * 32768 * 64 + (j + 16384) * 64 + (Math.round(h / FLOOR) & 63), far = (i, j) => Math.hypot(i + 0.5 - to[0], j + 0.5 - to[2]);
    const open = new Heap(), seen = new Map(); let h0; for (const up of [0, 1, 3]) h0 ??= this.stand(i0, j0, from[1] + up, 0) ;
    const first = { i: i0, j: j0, h: h0 ?? from[1], c: 0, from: null, shut: false }; seen.set(id(i0, j0, first.h), first); open.push(far(i0, j0), first); let best = first, least = far(i0, j0), n = 0; const most = MOST + EACH * least;
    while (open.k.length && n++ < most) {
      const a = open.pop(); if (a.shut) continue; a.shut = true; const r = far(a.i, a.j); if (r < least) { least = r; best = a; }
      if (r < reach && Math.abs(a.h - to[1]) < 6) return this.trace(a, true);
      for (const [di, dj] of SIDES) {
        let i = a.i + di, j = a.j + dj, l = di && dj ? Math.SQRT2 : 1, more = 0, h = this.stand(i, j, a.h, Math.abs(i - i0) + Math.abs(j - j0) < 3 ? 0 : room);
        if (h === undefined || h - a.h > UP * l) { const k = this.over(a, di, dj); if (!k) continue; i = a.i + di * k; j = a.j + dj * k; l *= k; more = HOP; h = this.stand(i, j, a.h, 0.01); }
        if (a.h - h > DOWN) continue;
        if (!more && di && dj && a.from && (this.stand(a.i + di, a.j, a.h, 0.01) === undefined || this.stand(a.i, a.j + dj, a.h, 0.01) === undefined)) continue;
        for (const p of this.shunned) if (Math.hypot(i + 0.5 - p[0], j + 0.5 - p[2]) < SHUN) more += DEAR;
        const c = a.c + l + more + Math.max(0, h - a.h) * 4 + Math.max(0, a.h - h - 0.4) * 3, k = id(i, j, h), b = seen.get(k); if (b && b.c <= c) continue;
        const q = { i, j, h, c, from: a, shut: false }; if (b) b.shut = true; seen.set(k, q); open.push(c + EAGER * far(i, j), q);
      }
    }
    return this.trace(best, false);
  }

  // How many cells on he lands when he jumps over a low fence or a gate, or 0.
  over(a, di, dj) {
    const l = Math.hypot(di, dj), d = [di / l, 0, dj / l], o = [a.i + 0.5, a.h + LOW + 0.2, a.j + 0.5];
    for (const k of OVER) { const h = this.stand(a.i + di * k, a.j + dj * k, a.h, 0.01); if (h !== undefined && Math.abs(h - a.h) < 1) return this.world.ray(o, d, k * l + 0.5, this.hit) ? 0 : k; }
    return 0;
  }

  trace(a, done) { const way = []; let length = 0; for (let q = a; q; q = q.from) { way.push([q.i + 0.5, q.h, q.j + 0.5]); if (q.from) length += Math.hypot(q.i - q.from.i, q.j - q.from.j); } return { done, way: way.reverse(), length }; }
}
