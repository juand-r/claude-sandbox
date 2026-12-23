// The hand-made buildings and bridges.  The coarse level of all of them is loaded at the start (data/landmarks/far.bin), the detailed files when one comes near.
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { yawQuat, solidTriangles } from './models.js';
import { Chunk, SURF } from './collide.js';

const DETAIL = 1100, DROP = 1500, SOLID = 160;                     // metres from the outside of the landmark

export class Landmarks {
  name = 'landmarks';

  constructor(g) { this.g = g; this.list = []; this.done = false; }

  async init(g) {
    const r = await fetch(DATA + 'landmarks/index.json');
    if (r.status === 404) { this.done = true; return; }            // not built yet
    if (!r.ok) throw new Error('landmarks/index.json: ' + r.status);
    const index = await r.json(), far = await load(DATA + 'landmarks/far.bin');
    index.list.forEach((x, k) => {
      const e = far.meta.list[k], p = x.place, model = { path: 'landmarks/' + x.name, meta: x, unit: x.unit, min: x.min, max: x.max, levels: [], row: g.models.addPalette(x.palette) };
      model.size = Math.hypot(x.max[0] - x.min[0], x.max[1] - x.min[1], x.max[2] - x.min[2]);
      model.levels[2] = g.models.mesh(far.arrays.v.subarray(e.v * 8, (e.v + e.nv) * 8), far.arrays.i.subarray(e.i, e.i + e.ni));
      const one = g.models.one(model, { pos: [p.x, p.y, p.z], yaw: p.yaw });
      this.list.push({ name: x.name, info: x.info, model, one, state: 'far', solid: false });
    });
  }

  update(g) {
    const p = g.cam.pos, q = g.player?.pos ?? p; let busy = false;
    for (const l of this.list) {
      const o = l.one, d = Math.hypot(o.center[0] - p[0], o.center[2] - p[2]) - o.radius, dq = Math.hypot(o.center[0] - q[0], o.center[2] - q[2]) - o.radius;
      if (d < DETAIL && l.state === 'far') {
        l.state = 'loading';
        load(DATA + l.model.path + '.bin').then(({ meta, arrays: a }) => {
          l.model.levels[0] = g.models.mesh(a.v0, a.i0); l.model.levels[1] = g.models.mesh(a.v1, a.i1); if (a.cv) l.model.solid = { v: a.cv, i: a.ci };
          l.state = 'near';
        });
      }
      if (d > DROP && l.state === 'near') {
        for (const k of [0, 1]) { const m = l.model.levels[k]; g.gpu.gl.deleteVertexArray(m.vao); g.gpu.freeBuffer(m.vb); g.gpu.freeBuffer(m.ib); delete l.model.levels[k]; }
        l.state = 'far';
      }
      busy ||= l.state === 'loading';
      const key = 'landmark:' + l.name;
      if (dq < SOLID && !l.solid && l.model.solid) { const t = solidTriangles(l.model, o.pos, o.quat, o.scale); g.solid.world.add(key, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true)); l.solid = true; }
      if (dq > SOLID * 2 && l.solid) { g.solid.world.remove(key); l.solid = false; }
    }
    this.done = !busy;
  }
}
