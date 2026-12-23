// The hand-made buildings and bridges (pipeline/pack_landmarks.py).  The coarse level of all of them is loaded at the start (data/sights/far.bin), level 1 and the collision mesh about a
// kilometre away, level 0 when one comes near.
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { yawQuat, solidTriangles, LOD_DISTANCE } from './models.js';
import { Chunk, SURF } from './collide.js';

// Metres from the outside of the landmark: files with their levels, the distance at which they are loaded and at which they are given back
const FILES = [{ tail: '', level: 1, load: 1100, drop: 1500 }, { tail: '_0', level: 0, load: LOD_DISTANCE[0] + 130, drop: LOD_DISTANCE[0] + 350 }], SOLID = 160;

export class Landmarks {
  name = 'landmarks';

  constructor(g) { this.g = g; this.list = []; this.done = false; }

  async init(g) {
    const r = await fetch(DATA + 'sights/index.json');
    if (!r.ok) throw new Error('sights/index.json: ' + r.status);
    const index = await r.json(), far = await load(DATA + 'sights/far.bin');
    index.list.forEach((x, k) => {
      const e = far.meta.list[k], p = x.place, model = { path: 'sights/' + x.name, meta: x, unit: x.unit, min: x.min, max: x.max, levels: [], row: g.models.addPalette(x.palette) };
      model.size = Math.hypot(x.max[0] - x.min[0], x.max[1] - x.min[1], x.max[2] - x.min[2]);
      model.levels[2] = g.models.mesh(far.arrays.v.subarray(e.v * 8, (e.v + e.nv) * 8), far.arrays.i.subarray(e.i, e.i + e.ni));
      const one = g.models.one(model, { pos: [p.x, p.y, p.z], yaw: p.yaw });
      this.list.push({ name: x.name, info: x.info, model, one, state: ['far', 'far'], solid: false });
    });
  }

  update(g) {
    const p = g.cam.pos, q = g.player?.pos ?? p; let busy = false;
    for (const l of this.list) {
      const o = l.one, d = Math.hypot(o.center[0] - p[0], o.center[2] - p[2]) - o.radius, dq = Math.hypot(o.center[0] - q[0], o.center[2] - q[2]) - o.radius;
      FILES.forEach((f, k) => {
        if (d < f.load && l.state[k] === 'far') {
          l.state[k] = 'loading';
          load(DATA + l.model.path + f.tail + '.bin').then(({ arrays: a }) => {
            l.model.levels[f.level] = g.models.mesh(a['v' + f.level], a['i' + f.level]); if (a.cv) l.model.solid = { v: a.cv, i: a.ci };
            l.state[k] = 'near';
          });
        } else if (d > f.drop && l.state[k] === 'near') {
          const m = l.model.levels[f.level]; g.gpu.gl.deleteVertexArray(m.vao); g.gpu.freeBuffer(m.vb); g.gpu.freeBuffer(m.ib); delete l.model.levels[f.level]; l.state[k] = 'far';
        }
        busy ||= l.state[k] === 'loading';
      });
      const key = 'landmark:' + l.name;
      if (dq < SOLID && !l.solid && l.model.solid) { const t = solidTriangles(l.model, o.pos, o.quat, o.scale); g.solid.world.add(key, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true)); l.solid = true; }
      if (dq > SOLID * 2 && l.solid) { g.solid.world.remove(key); l.solid = false; }
    }
    this.done = !busy;
  }
}
