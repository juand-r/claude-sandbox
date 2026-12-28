// Keeps real facade geometry around the camera: blocks of 32 m, level 0 close by, level 1 further away.  The meshes are made by the region workers.
import { boxVisible } from '../../core/math.js';
import { BLOCK, BLOCKS, REGION, setSamplers } from './layout.js';
import { reliefDefines } from './pieces.js';
import { shopDefines } from './room_sheet.js';
import { NEAR_STRIDE } from './near_mesh.js';
import { NEAR_ATTRIBS, NEAR_DEPTH_FS, NEAR_LAYOUT, nearFs, nearVs } from './glsl.js';

export const REACH = { low: 20, medium: 28, high: 36, ultra: 50 };   // metres of level 0; level 1 ends at `near` of the quality level
const KEEP = 1.2, IN_FLIGHT = 3, OUT = 2;                            // blocks are dropped at KEEP times the distance; things stick out of a block by at most OUT metres

export class Near {
  constructor(city) { this.city = city; this.blocks = new Map(); this.flying = 0; this.arrived = []; }

  init(gpu, layers) {
    const gl = gpu.gl;
    const vs = nearVs(this.city.index);
    this.prog = { full: gpu.program('nearFacades', vs, nearFs(this.city.index, this.city.g.materials), { attribs: NEAR_ATTRIBS, defines: { ...reliefDefines(this.city.g), ...shopDefines(this.city.g) } }), depth: gpu.program('nearFacadesDepth', vs, NEAR_DEPTH_FS, { attribs: NEAR_ATTRIBS, defines: { DEPTH_ONLY: 1 } }) };
    this.flags = gpu.texture({ format: gl.R8UI, w: BLOCKS * BLOCKS, h: layers, filter: gl.NEAREST });      // 1: this block has level 0 now, so its walls get real holes
  }

  // Distance from the camera to a block; blocks: [number, lowest, highest, tiles as bits]
  distance(r, b, pos) {
    const x0 = r.center[0] - REGION / 2 + (b[0] % BLOCKS) * BLOCK, z0 = r.center[1] - REGION / 2 + Math.floor(b[0] / BLOCKS) * BLOCK;
    return Math.hypot(Math.max(x0 - pos[0], 0, pos[0] - x0 - BLOCK), Math.max(b[1] - pos[1], 0, pos[1] - b[2]), Math.max(z0 - pos[2], 0, pos[2] - z0 - BLOCK));
  }

  update(g) {
    const pos = g.cam.pos, far = g.renderer.q.near, close = REACH[g.renderer.tier], want = [];
    for (const [key, r] of this.city.regions) {
      if (r.state !== 'ready' || !r.blocks?.length || this.city.distance(r.x, pos) > far * KEEP) continue;
      const names = r.blockNames ??= r.blocks.map((b) => key + ':' + b[0]);                  // made once: some hundred new texts in each frame were most of the garbage of this part
      for (let i = 0; i < names.length; i++) {
        const b = r.blocks[i], d = this.distance(r, b, pos), k = names[i], have = this.blocks.get(k);
        if (d > far * KEEP) { if (have) this.drop(k); continue; }
        const level = d < close || (have?.level === 0 && d < close * KEEP) ? 0 : 1;
        if (d < far && (!have || (have.level !== level && have.asked !== level))) want.push([d + (have ? 20 : 0), k, r, b, level]);
      }
    }
    want.sort((a, b) => a[0] - b[0]);
    for (const [, k, r, b, level] of want) {
      if (this.flying >= IN_FLIGHT) break;
      this.flying++; const e = this.blocks.get(k) ?? { level: -1, r, b, k }; e.asked = level; this.blocks.set(k, e);
      r.worker.postMessage({ near: { id: r.key, block: b[0], level } });
    }
    const t0 = performance.now(); while (this.arrived.length && (g.tool || performance.now() - t0 < 2)) this.take(this.arrived.shift());
    this.done = !want.length && !this.flying && !this.arrived.length;
  }

  arrive(d) { this.flying--; this.arrived.push(d); }

  take(d) {
    const k = d.id + ':' + d.block, e = this.blocks.get(k), { gpu } = this.city.g; if (!e || e.asked !== d.level || e.r.state !== 'ready') return;
    this.free(e); e.level = d.level; e.asked = undefined;
    if (d.ib.length) {
      const gl = gpu.gl, vb = gpu.buffer(d.vb), ib = gpu.buffer(d.ib, gl.ELEMENT_ARRAY_BUFFER);
      e.mesh = { vb, ib, n: d.ib.length, vao: gpu.vao(NEAR_LAYOUT(gl).map((a) => ({ ...a, stride: NEAR_STRIDE, buffer: vb })), ib) }; e.at = [d.centre[0], d.base, d.centre[1]];
    }
    this.flag(e);
  }

  free(e) { const { gpu } = this.city.g; if (!e.mesh) return; gpu.gl.deleteVertexArray(e.mesh.vao); gpu.freeBuffer(e.mesh.vb); gpu.freeBuffer(e.mesh.ib); e.mesh = null; }

  flag(e) {                                                        // tells the wall shader, and marks the tiles whose walls need the program with holes
    const { gpu } = this.city.g, gl = gpu.gl, on = e.level === 0 ? 1 : 0;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.flags.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, e.b[0], e.r.layer, 1, 1, gl.RED_INTEGER, gl.UNSIGNED_BYTE, new Uint8Array([on]));
    let cut = 0; for (const x of this.blocks.values()) if (x.r === e.r && x.level === 0) cut |= x.b[3]; e.r.cut = cut;
  }

  drop(k) { const e = this.blocks.get(k); this.free(e); e.level = -1; e.asked = undefined; this.flag(e); this.blocks.delete(k); }

  forget(key) { for (const [k, e] of this.blocks) if (e.r.key === key) this.drop(k); }

  draw(g, view) {                                                  // main picture and the two sharp shadow maps
    const shadow = view.kind === 'shadow'; if (view.kind === 'probe' || (shadow && view.cascade > 1)) return;
    const { gpu } = g, gl = gpu.gl, o = view.origin, u = gpu.use(shadow ? this.prog.depth : this.prog.full); let last = null; setSamplers(gl, u);
    for (const e of this.blocks.values()) {
      if (!e.mesh) continue;
      const c = e.r.center, x = c[0] + e.at[0] - o[0], z = c[1] + e.at[2] - o[2], s = BLOCK / 2 + 14;                         // a part belongs to the block of its middle and may be 26 m long
      if (!boxVisible(view.planes, x - s, e.b[1] - OUT - o[1], z - s, x + s, e.b[2] + OUT - o[1], z + s) || view.hidden?.(x + o[0] - s, e.b[1] - OUT, z + o[2] - s, x + o[0] + s, e.b[2] + OUT, z + o[2] + s)) continue;
      if (last !== e.r) { last = e.r; gl.uniform3f(u.uOrigin, c[0] - o[0], -o[1], c[1] - o[2]); if (u.uLayer) gl.uniform1f(u.uLayer, e.r.layer); if (u.uRow) gl.uniform1i(u.uRow, e.r.row); }
      gl.uniform3f(u.uBlock, ...e.at); gl.bindVertexArray(e.mesh.vao); gpu.elements(e.mesh.n, gl.UNSIGNED_INT);
    }
    gl.bindVertexArray(null);
  }
}
