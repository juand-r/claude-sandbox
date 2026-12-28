// Low plants and what lies between them: grass, flowers, fallen leaves within 42 m of the camera, and the squares of open soil around street trees.
//   tree_ground.js     what grows on which ground, which squares of 4 m have something to draw (worker)        grass_shaders.js   shaders, colours
// Nothing is stored for a blade.  The vertex shader throws tufts over each square, always the same ones, and looks up the ground under them in a small map
// that is drawn from above whenever the camera has moved on by 8 m.  Close by a square of 4 m has 288 tufts; further away fewer and wider ones, so that the
// lawn keeps its density in the picture while the number of triangles stays small.  Blades get shorter towards the end and have the colour of the ground.
import { FULLSCREEN_VS } from '../core/gl.js';
import { boxVisible, smooth, clamp } from '../core/math.js';
import { REGION, TILE, TILES, RADIUS, PIT } from './tree_field.js';
import { CELL, CELLS, GROWS, PAVED, NO_TREE, PLANTS, LEAFY_FLOOR, leafReach } from './tree_ground.js';
import { GROUND_ATTRIBS } from './ground.js';
import * as S from './grass_shaders.js';

const TUFTS = 288, BATCHES = [1, 0.5, 0.25, 0.125, 0.0625];        // tufts in a square close to the camera; sizes in which squares are drawn
const ALL_UP_TO = 6, END = 42, REACH = Math.ceil(END / CELL);      // metres: all tufts up to here, none from here on; the same in squares
const STEP = 8;                                                    // the map follows the camera in steps of this many metres
const PIT_END = 48, PIT_HALF = 0.62, PITS = 256;                   // metres, half side of a tree pit, most of them in one picture
const TOO_HIGH = 60;                                               // a camera this far above the ground sees no blades
const MOST = 1024;                                                 // squares in one picture
const TRODDEN = { yard: 1, garden: 0.5, cemetery: 1 };             // looks with places without grass (as in ground.js)

export class Grass {
  name = 'grass'; late = 1;

  constructor(g) { this.g = g; this.done = true; this.corner = null; this.cells = new Float32Array(MOST * 8); this.lists = BATCHES.map(() => new Float32Array(MOST * 8)); this.found = new Uint32Array(BATCHES.length); this.pits = new Float32Array(PITS * 4); }

  async init(g) {
    const { gpu } = g, { gl } = gpu, T = { format: gl.RGBA16F, w: S.MAP_SIDE, h: S.MAP_SIDE, filter: gl.NEAREST };
    this.prog = {
      map: gpu.program('groundMap', S.MAP_VS, S.MAP_FS, { attribs: GROUND_ATTRIBS }), edge: gpu.program('groundEdge', FULLSCREEN_VS, S.EDGE_FS),
      tuft: gpu.program('tufts', S.TUFT_VS, S.TUFT_FS, { attribs: S.TUFT_ATTRIBS }), pit: gpu.program('treePits', S.PIT_VS, S.PIT_FS, { attribs: S.PIT_ATTRIBS }),
    };
    this.raw = gpu.texture(T); this.map = gpu.texture(T); this.depth = gpu.texture({ format: gl.DEPTH_COMPONENT16, w: S.MAP_SIDE, h: S.MAP_SIDE, filter: gl.NEAREST });
    this.fbRaw = gpu.target([this.raw], this.depth); this.fbMap = gpu.target([this.map]);
    this.cellBuf = gpu.buffer(this.cells.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); this.pitBuf = gpu.buffer(this.pits.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    this.vao = gpu.vao([0, 1].map((loc) => ({ loc, size: 4, type: gl.FLOAT, stride: 32, offset: loc * 16, divisor: 1, buffer: this.cellBuf })));
    this.pitVao = gpu.vao([{ loc: 0, size: 4, type: gl.FLOAT, stride: 16, divisor: 1, buffer: this.pitBuf }]);
    g.city.onRegion(() => { this.corner = null; });
  }

  // Numbers and colours of the looks are known once the city's index is there.
  kinds() {
    if (this.kind) return; const looks = this.g.city.index.looks, colour = Object.fromEntries(looks.map((l) => [l.name, l.colour])); if (looks.length >= S.LOOKS) throw new Error('Grass: too many looks of the ground');
    this.kind = new Float32Array(S.LOOKS * 4); this.base = new Float32Array(S.LOOKS * 4);
    for (const [name, [tall, share, flowers, leaves, like = name]] of Object.entries(PLANTS)) {
      const i = looks.findIndex((l) => l.name === name); if (i < 0) throw new Error('Grass: the ground has no look ' + name);
      const bare = TRODDEN[name] ?? 0, c = bare ? colour[name].map((v, k) => (v + colour.grass[k]) / 2) : colour[like];                                    // mixed grounds: ground.js takes the mean as well
      this.kind.set([share, flowers, leaves, LEAFY_FLOOR.includes(name) ? 1 : -bare], i * 4); this.base.set([...c, tall], i * 4);
    }
    const { gpu } = this.g, { gl } = gpu; for (const p of ['tuft', 'edge']) { const u = gpu.use(this.prog[p]); gl.uniform4fv(u.uKind, this.kind); if (u.uBase) gl.uniform4fv(u.uBase, this.base); }
  }

  // ---- map of the ground ----
  prepare(g) {
    const { gpu } = g, { gl } = gpu, p = g.cam.pos; this.kinds();
    const level = g.far.heightAt(p[0], p[2]); this.on = level !== undefined && p[1] - level < TOO_HIGH; if (!this.on) return;
    const half = S.MAP_METRES / 2, c = [Math.round(p[0] / STEP) * STEP - half, Math.round(p[2] / STEP) * STEP - half];
    if (this.corner && this.corner[0] === c[0] && this.corner[1] === c[1]) return;
    this.corner = c; this.zero = Math.round(level); const u = gpu.use(this.prog.map);
    gpu.bindTarget(this.fbRaw, S.MAP_SIDE, S.MAP_SIDE); gpu.depthTest(true); gl.clearBufferfv(gl.COLOR, 0, [0, S.LOOKS - 1, 0, 0]); gpu.clearDepth(); gl.disable(gl.CULL_FACE);
    gpu.bind(0, g.city.skyVis); gl.uniform1i(u.tSkyVis, 0);
    for (const r of g.city.regions.values()) {
      const m = r.state === 'ready' && r.mesh.ground; if (!m) continue; const x0 = r.center[0] - REGION / 2, z1 = r.center[1] + REGION / 2, bits = [];
      for (let t = 0; t < 16; t++) { const x = x0 + (t % 4) * 256, z = z1 - Math.floor(t / 4) * 256 - 256; if (x < c[0] + 2 * half && x + 256 > c[0] && z < c[1] + 2 * half && z + 256 > c[1] && m.tiles[t][1]) bits.push(t); }
      if (!bits.length) continue;
      gl.uniform4f(u.uPlace, r.center[0] - c[0], r.center[1] - c[1], this.zero, 1 / S.MAP_METRES); gl.uniform1f(u.uLayer, r.layer);
      for (const t of bits) { const [first, n, base] = m.tiles[t]; gl.bindVertexArray(m.vao.get(base)); gpu.elements(n, gl.UNSIGNED_SHORT, first * 2); }
    }
    const e = gpu.use(this.prog.edge); gpu.bindTarget(this.fbMap, S.MAP_SIDE, S.MAP_SIDE); gpu.depthTest(false); gpu.bind(0, this.raw); gl.uniform1i(e.tIn, 0);
    gl.bindVertexArray(gpu.emptyVao); gpu.arrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); gpu.depthTest(true); gl.enable(gl.CULL_FACE);
  }

  place(u, unit) {
    const { gpu, cam } = this.g, { gl } = gpu; gpu.bind(unit, this.map); gl.uniform1i(u.tMap, unit);
    gl.uniform4f(u.uMap, this.corner[0] - cam.pos[0], this.corner[1] - cam.pos[2], S.MAP_SIDE / S.MAP_METRES, this.zero - cam.pos[1]);
  }

  // Leaves on the ground: they come down from the middle of October, are thickest at the end of November and brown from then on; streets are swept.
  fallen() {
    const d = this.g.clock.day, lie = smooth(278, 322, d) + (d < 100 ? 1 : 0) * (1 - smooth(40, 95, d)), late = d < 100 ? 0.45 : 1 - 0.55 * smooth(335, 365, d);
    return [lie * late * 0.95, lie * late * (d < 100 ? 0.12 : 0.75), d < 100 ? 0.95 : smooth(310, 345, d) * 0.9, 0];
  }

  // Squares around the camera that hold something and lie in the picture, sorted by the number of tufts they need.  Fills this.cells; returns [tufts, first square, squares] of each batch.
  collect(view, tufts, fallen) {
    const { g } = this, [ex, , ez] = g.cam.pos, P = view.planes, i0 = Math.floor(ex / CELL), j0 = Math.floor(ez / CELL), y0 = this.zero - g.cam.pos[1], paint = g.paint?.uniform?.[3] ? g.paint : null; this.found.fill(0);
    for (let j = j0 - REACH; j <= j0 + REACH; j++) for (let i = i0 - REACH; i <= i0 + REACH; i++) {
      const x = i * CELL - ex, z = j * CELL - ez, d = Math.hypot(Math.max(x, 0, -x - CELL), Math.max(z, 0, -z - CELL)); if (d > END) continue;
      const rx = Math.floor(i / CELLS), rz = Math.floor(j / CELLS), t = this.regionAt(rx, rz); if (!t) continue;
      const u = i - rx * CELLS, v = j - rz * CELLS, c = v * CELLS + u, has = t.cells[c], n = t.near[c]; if (!(has & GROWS) && !(has & PAVED && n !== NO_TREE && fallen[1] > 0.02)) continue;
      if (!boxVisible(P, x - 0.5, y0 - 12, z - 0.5, x + CELL + 0.5, y0 + 12, z + CELL + 0.5)) continue;
      const there = paint ? clamp(paint.at((i + 0.5) * CELL, (j + 0.5) * CELL), 0, 1) : 1; if (there < 0.03) continue;
      const want = tufts * Math.min(1, (ALL_UP_TO / Math.max(d, 0.1)) ** 1.6) * (has & GROWS ? 1 : 0.5); let b = 0; while (b < BATCHES.length - 1 && BATCHES[b + 1] * tufts >= want) b++;
      if (this.found[b] === MOST) continue; const L = this.lists[b], o = this.found[b]++ * 8; L[o] = x; L[o + 1] = z; L[o + 2] = ((i & 4095) * 4096 + (j & 4095)) % 16777213; L[o + 3] = there; L[o + 4] = L[o + 5] = 0; L[o + 6] = 1; L[o + 7] = -1;
      if (n !== NO_TREE) {
        const w = n * 4, T = tileOf(t.tiles, n), p = t.rec[w]; L[o + 4] = (T % TILES) * TILE + (p & 65535) * TILE / 65536 - u * CELL; L[o + 5] = Math.floor(T / TILES) * TILE + (p >>> 16) * TILE / 65536 - v * CELL;
        L[o + 6] = leafReach((t.rec[w + 1] >>> 24) * RADIUS); L[o + 7] = t.rec[w + 2] & 255;
      }
    }
    const out = []; let k = 0;
    this.found.forEach((n, b) => { n = Math.min(n, MOST - k); if (!n) return; this.cells.set(this.lists[b].subarray(0, n * 8), k * 8); out.push([Math.round(BATCHES[b] * tufts), k, n]); k += n; });
    return [out, k];
  }
  regionAt(rx, rz) {                                               // the last answer is mostly the next one
    const l = this.last ??= { rx: NaN }; if (l.rx !== rx || l.rz !== rz || l.frame !== this.g.renderer.index) { const r = this.g.city.regions.get(rx + ',' + (-rz - 1)); this.last = { rx, rz, frame: this.g.renderer.index, t: r?.state === 'ready' ? r.data.trees : null }; }
    return this.last.t;
  }

  drawTufts(view) {
    const { g } = this, { gpu } = g, { gl } = gpu, tufts = Math.round(TUFTS * clamp(g.renderer.q.trees, 0.35, 1) / 16) * 16, fallen = this.fallen(), [list, n] = this.collect(view, tufts, fallen); if (!n) return;
    const u = gpu.use(this.prog.tuft); this.place(u, 0); gpu.bind(1, g.trees.models.lookTex); gl.uniform1i(u.tLook, 1);
    gl.uniform4f(u.uNear, tufts, END, 1 / g.trees.scale(), ALL_UP_TO); gl.uniform4f(u.uFallen, ...fallen);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.cellBuf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.cells, 0, n * 8); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.vao);
    for (const [count, first, cells] of list) { for (let k = 0; k < 2; k++) gl.vertexAttribPointer(k, 4, gl.FLOAT, false, 32, first * 32 + k * 16); gpu.arrays(gl.TRIANGLES, 0, count * S.CORNERS, cells); }
    gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  drawPits(view) {
    const { g } = this, { gpu } = g, { gl } = gpu, e = g.cam.pos, P = view.planes, y0 = this.zero - e[1]; let n = 0;
    for (const f of g.trees.fields.values()) for (const t of f.tiles) {
      if (t.x > e[0] + PIT_END || t.x + TILE < e[0] - PIT_END || t.z > e[2] + PIT_END || t.z + TILE < e[2] - PIT_END) continue;
      for (let i = t.first; i < t.first + t.single && n < PITS; i++) {
        const w = f.rec[i * 4 + 3]; if (!(w >>> 8 & PIT)) continue; const p = f.rec[i * 4], x = t.x + (p & 65535) * TILE / 65536 - e[0], z = t.z + (p >>> 16) * TILE / 65536 - e[2]; if (x * x + z * z > PIT_END * PIT_END || !boxVisible(P, x - 1, y0 - 12, z - 1, x + 1, y0 + 12, z + 1)) continue;
        this.pits.set([x, z, (w >>> 16 & 255) * Math.PI / 256, PIT_HALF], n++ * 4);
      }
    }
    if (!n) return; const u = gpu.use(this.prog.pit); this.place(u, 0); gl.uniform1f(u.uEnd, PIT_END);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.pitBuf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.pits, 0, n * 4); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.pitVao); gpu.arrays(gl.TRIANGLES, 0, S.PIT_CORNERS - 6, n); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  draw(g, view) { if (view.kind !== 'main' || !this.on || !this.corner) return; this.drawPits(view); this.drawTufts(view); }
}
// Tile of 128 m in which tree number n stands; empty tiles have the number 0 for their first tree, so they are skipped.
function tileOf(tiles, n) { for (let t = 0; t < tiles.length; t++) { const a = n - tiles[t][0]; if (a >= 0 && a < tiles[t][1]) return t; } throw new Error('Grass: a leaf without a tree'); }
