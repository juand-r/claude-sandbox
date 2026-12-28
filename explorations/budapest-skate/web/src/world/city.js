// The detailed city: loads regions of 1024 m around the camera, keeps them on the graphics chip and draws their visible tiles.
import { UNIT } from '../core/gl.js';
import { getFile } from '../core/net.js';
import { hyp } from '../core/math.js';
import { Rows } from '../core/rows.js';
import { NEEDED } from '../core/settings.js';
import { seen } from '../render/hidden.js';
import * as S from './shaders.js';
import * as L from './ground.js';
import * as F from './facade/glsl.js';
import { Pieces, reliefDefines } from './facade/pieces.js';
import { Near } from './facade/near.js';
import { Stains } from './facade/stains.js';
import { Rooms, shopDefines } from './facade/room_sheet.js';
import { SAMPLERS, setSamplers, WALL_WORDS, WALLS_WIDE } from './facade/layout.js';
import { ROOF_STRIDE } from './roof_mesh.js';
import { runs } from './short_list.js';
import { BOXES_FROM } from '../render/shadows.js';

const REGION = 1024, TILE = 256, TILES = 4;
const ROWS = Array.from({ length: TILES * TILES }, (_, t) => t);      // the tiles of a region in the order in which they lie in the files
const AWAY = new Float64Array(ROWS.length);                         // metres from the camera to each of them, for nearFirst()
const FULL_GROUND = [100, 200];                                    // metres beyond q.simple, from where on a tile has the ground of ground_far.js: a region nearer than the first needs the full ground on the graphics chip, beyond the second it gives it back
const KEEP = 0.35;                                                 // a region is given back when it is farther away than it was loaded, by this share of the distance
const BUILDING_WORDS = 4;                                          // texels per building
const CELLS_WIDTH = 1024;                                          // of the texture with the pieces of all fields of a region
const MARGIN = 60;                                                 // things may stick out of their tile by this much (metres)
export const DATA = './data/';

export class City {
  name = 'city';

  also = null;                                                     // a second place [x, y, z] to load the city around, set before the camera jumps there

  constructor(g) { this.g = g; this.regions = new Map(); this.queue = []; this.flying = 0; this.listeners = []; this.pieces = new Pieces(); this.near = new Near(this); this.stains = new Stains(); this.rooms = new Rooms(); }

  async init() {
    const { gpu } = this.g, gl = gpu.gl;
    this.index = await getFile(DATA + 'city/index.json', (r) => r.json());
    this.byKey = new Map(this.index.regions.map((x) => [x.rx + ',' + x.rn, x]));
    this.table = new Rows(gpu, { format: gl.RGBA32UI, width: this.index.tableWidth * BUILDING_WORDS, rows: 48 });                // the buildings of the regions that are here; a region has up to nine rows
    const { layers } = this.g.renderer.q; this.skyVis = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.R8, w: 256, h: 256, d: layers });
    this.layers = Array.from({ length: layers }, (_, i) => layers - 1 - i);
    const defines = { ...reliefDefines(this.g), ...shopDefines(this.g) }, p = (name, vs, fs, attribs) => ({ full: gpu.program(name, vs, fs, { attribs, defines }), depth: gpu.program(name + 'Depth', vs, S.DEPTH_FS, { attribs, defines: { DEPTH_ONLY: 1 } }) });
    const wallFs = F.wallFs(this.index, this.g.materials);
    this.prog = {
      walls: p('walls', F.WALL_VS, wallFs), roofs: p('roofs', S.ROOF_VS, S.roofFs(this.index, this.g.materials), S.ROOF_ATTRIBS),
      ground: p('ground', L.GROUND_VS, L.groundFs(this.index, this.g.materials.glsl), L.GROUND_ATTRIBS),
    };
    // walls of tiles in which the near mesh stands behind real holes
    this.cut = { full: gpu.program('wallsCut', F.WALL_VS, wallFs, { defines: { ...defines, CUT: 1 } }), depth: gpu.program('wallsCutDepth', F.WALL_VS, F.wallCutFs(this.index), { defines: { CUT: 1, DEPTH_ONLY: 1 } }) };
    await this.pieces.init(this.g, DATA + 'pieces/'); this.near.init(gpu, layers); this.stains.init(this.g); this.rooms.init(gpu);
    this.workers = Array.from({ length: 2 }, () => {
      const w = new Worker(new URL('./city_worker.js', import.meta.url), { type: 'module' });
      w.onmessage = ({ data }) => { if (data.error) this.lose(data); if (data.near) { this.near.arrive(data); return; } if (data.far) { this.simple(data); return; } if (data.light) { this.g.lamps.arrive(data); return; } this.flying--; this.arrive(data); }; w.onerror = (e) => { throw new Error('City worker: ' + e.message); };
      w.postMessage({ init: { fields: this.index.buildingFields, pieces: this.pieces.meshes, looks: this.index.looks.map((l) => l.name), kerb: this.index.ground.kerb } });
      return w;
    });
  }

  ready() { this.pieces.finish(this.g); this.stains.finish(this.g.gpu, this.g.renderer.q.aniso); L.setLooks(this.g.gpu, this.prog.ground.full, this.index.looks); }   // all programs are compiled

  // ---- loading ----
  distance(x, pos) {                                               // from the camera to the square of a region, seen from above
    const cx = (x.rx + 0.5) * REGION, cz = -(x.rn + 0.5) * REGION, h = REGION / 2;
    return hyp(Math.max(0, Math.abs(pos[0] - cx) - h), Math.max(0, Math.abs(pos[2] - cz) - h));
  }

  update() {
    const pos = this.g.cam.pos, { mid: far, ahead } = this.g.renderer.q, early = this.g.early, second = early ? this.g.player?.pos : this.also;          // early: the place where the skating will begin
    const want = [];
    for (const x of this.index.regions) {
      const d = second ? Math.min(this.distance(x, pos), this.distance(x, second) / (early ? 1 : ahead)) : this.distance(x, pos), key = x.rx + ',' + x.rn, have = this.regions.get(key);
      if (d < (early ? NEEDED : far) && !have) want.push([d, x, key]);
      if (have) { have.dist = d; if (have.state === 'ready') { if (d > far * (1 + KEEP * ahead)) this.unload(key, have); else this.fullGround(have); } }
    }
    want.sort((a, b) => a[0] - b[0]);
    for (const [d, x, key] of want) {
      if (this.flying >= 4 || this.queue.length > 3 || !this.layers.length) break;
      const worker = this.workers[(Math.floor(x.rx / 2) + Math.floor(x.rn / 2)) & 1];        // neighbours to the same one: in a release they lie in one pack (tools/packs.mjs)
      this.regions.set(key, { key, state: 'loading', dist: d, x, worker, cut: 0 });
      this.flying++;
      worker.postMessage({ id: key, url: new URL(DATA + `city/r_${x.rx}_${x.rn}.bin`, document.baseURI).href });
    }
    this.missing = want.length;
    const t0 = performance.now();                                  // a few milliseconds of uploads per frame
    while (this.queue.length && (this.g.tool || performance.now() - t0 < 3)) this.queue.shift()();
    this.near.update(this.g);
    const all = (!want.length || !this.layers.length) && !this.flying && !this.queue.length, simple = !all || !this.simplify();
    this.done = all && this.near.done && (simple || !this.g.tool);                                   // the pictures of the tools wait for the simple ground, the player does not
  }

  // Asks for the simple ground of a region when all are there, for one after the other.  Returns whether there is something to wait for.
  simplify() {
    if (this.asked) return true;
    for (const [id, r] of this.regions) if (r.state === 'ready' && r.dist > 0 && r.solid.ground && !r.mesh.far) { const { vb, ib, tiles } = r.solid.ground; r.worker.postMessage({ far: { id, ground: { vb, ib, tiles } } }); this.asked = id; return true; }
    return false;
  }

  simple({ id, far }) {
    const r = this.regions.get(id); this.asked = null;
    if (r?.state === 'ready' && !r.mesh.far) this.mesh(r, 'far', far, 12, L.GROUND_LAYOUT(this.g.gpu.gl));                             // it may have been left behind in the meantime
  }

  // A region that is far away needs only its simple ground on the graphics chip; the full one stays in the memory of the page.
  fullGround(r) {
    if (!r.mesh.far || r.waits) return; const beyond = r.dist - this.g.renderer.q.simple;
    if (r.mesh.ground && beyond > FULL_GROUND[1]) this.freeMesh(r, 'ground');
    else if (!r.mesh.ground && beyond < FULL_GROUND[0]) { r.waits = true; this.queue.push(() => { r.waits = false; if (this.regions.get(r.key) === r) this.mesh(r, 'ground', r.solid.ground, 12, L.GROUND_LAYOUT(this.g.gpu.gl)); }); }
  }

  mesh(r, name, m, stride, attribs) {
    const { gpu } = this.g, vb = gpu.buffer(m.vb), ib = gpu.buffer(m.ib, gpu.gl.ELEMENT_ARRAY_BUFFER);
    const vao = new Map(m.tiles.map((t) => [t[2], null])); for (const base of vao.keys()) vao.set(base, gpu.vao(attribs.map((a) => ({ ...a, stride, offset: (a.offset ?? 0) + base * stride, buffer: vb })), ib));      // one for each group of tiles (short_list.js)
    r.mesh[name] = { vb, ib, tiles: m.tiles, kerbs: m.kerbs, vao };
  }
  walls(r, { table, tiles }) {                                     // drawn without buffers: the shader makes the corners from the table
    const { gpu } = this.g, { gl } = gpu, w = WALLS_WIDE * WALL_WORDS / 8, h = table.length / 4 / w, tex = gpu.texture({ format: gl.RGBA32UI, w, h, filter: gl.NEAREST });
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGBA_INTEGER, gl.UNSIGNED_INT, table); r.mesh.walls = { tex, tiles };
  }
  freeMesh(r, name) { const { gpu } = this.g, m = r.mesh[name]; if (m.tex) { gpu.free(m.tex); delete r.mesh[name]; return; } for (const v of m.vao.values()) gpu.gl.deleteVertexArray(v); gpu.freeBuffer(m.vb); gpu.freeBuffer(m.ib); delete r.mesh[name]; }

  arrive(d) {
    const r = this.regions.get(d.id), { gpu } = this.g, gl = gpu.gl;
    r.data = d; r.center = [(d.meta.rx + 0.5) * REGION, -(d.meta.rn + 0.5) * REGION]; r.layer = this.layers.pop(); r.mesh = {};
    if (d.ground) this.queue.push(() => this.mesh(r, 'ground', d.ground, 12, L.GROUND_LAYOUT(gl)));
    if (d.walls) {
      this.queue.push(() => this.walls(r, d.walls));
      this.queue.push(() => this.mesh(r, 'roofs', d.roofs, ROOF_STRIDE, S.ROOF_LAYOUT(gl)));
    }
    this.queue.push(() => {
      gl.activeTexture(gl.TEXTURE0);
      if (d.table?.length) r.row = this.table.add(new Uint32Array(d.table.buffer));
      if (d.cells) { const h = d.cells.length / CELLS_WIDTH; r.cells = gpu.texture({ format: gl.R8UI, w: CELLS_WIDTH, h, filter: gl.NEAREST }); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, CELLS_WIDTH, h, gl.RED_INTEGER, gl.UNSIGNED_BYTE, d.cells); r.blocks = d.blocks; }
      if (d.sky) { gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.skyVis.t); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, r.layer, 256, 256, 1, gl.RED, gl.UNSIGNED_BYTE, d.sky); }
      // boxes of the tiles, for culling: [x0, y0, z0, x1, y1, z1]
      r.box = Array.from({ length: 16 }, (_, t) => {
        const i = t % TILES, j = Math.floor(t / TILES), x0 = d.meta.rx * REGION + i * TILE, z1 = -(d.meta.rn * REGION + j * TILE), gy = d.ground?.y[t] ?? [1e9, -1e9], b = d.built?.[t] ?? [1e9, -1e9];
        return [x0 - MARGIN, Math.min(gy[0], b[0]), z1 - TILE - MARGIN, x0 + TILE + MARGIN, Math.max(gy[1], b[1]), z1 + MARGIN];
      });
      r.solid = { ground: d.ground, walls: d.walls, roofs: d.roofs };  // kept for collisions
      r.state = 'ready'; r.data = { meta: d.meta, firstBuilding: d.firstBuilding, trees: d.trees };
      for (const f of this.listeners) f(r);
      this.g.renderer.shadows.cityDirty = true;
    });
  }

  // Calls fn(region) for every region that arrives, and for those that are here already.
  onRegion(fn) { this.listeners.push(fn); for (const r of this.regions.values()) if (r.state === 'ready') fn(r); }

  lose({ id, error }) { const r = this.regions.get(id); if (r?.state === 'loading') { r.state = 'lost'; this.flying--; } throw new Error(`Region ${id}: ${error}`); }        // the others go on loading
  retry() { for (const [key, r] of this.regions) if (r.state === 'lost') this.regions.delete(key); }        // asks again for regions that did not arrive

  unload(key, r) {
    const { gpu } = this.g; this.near.forget(key); r.worker.postMessage({ drop: key }); if (r.cells) gpu.free(r.cells);
    for (const name of Object.keys(r.mesh)) this.freeMesh(r, name);
    if (r.row !== undefined) this.table.remove(r.row); this.layers.push(r.layer); this.regions.delete(key);
  }

  // ---- drawing ----
  // Visible tiles of a region as bits, tested against the planes of the view.
  visible(r, view) {
    let bits = 0; const o = view.origin;
    for (let t = 0; t < 16; t++) {
      const b = r.box[t];
      if (b[1] > b[4]) continue;
      if (view.kind === 'probe' && hyp(Math.max(b[0] - o[0], 0, o[0] - b[3]), Math.max(b[2] - o[2], 0, o[2] - b[5])) > view.reach) continue;
      if (seen(view, b)) bits |= 1 << t;
    }
    return bits;
  }

  // Which tiles of a region have the simple ground: the far ones in the picture, all in reflections, none in shadow maps as long as the full one is there.
  simpler(r, view) {
    if (!r.mesh.far) return 0; if (!r.mesh.ground || view.kind === 'probe') return 0xffff; if (view.kind === 'shadow') return 0; const e = view.eye, { simple } = this.g.renderer.q; let bits = 0;
    for (const t of ROWS) { const b = r.box[t]; if (hyp(Math.max(b[0] - e[0], 0, e[0] - b[3]), Math.max(b[2] - e[2], 0, e[2] - b[5])) > simple) bits |= 1 << t; }
    return bits;
  }

  // The tiles of a region, near ones first, so that they hide the others before these are shaded.
  nearFirst(r, eye) {
    for (const t of ROWS) { const b = r.box[t]; AWAY[t] = hyp(Math.max(b[0] - eye[0], 0, eye[0] - b[3]), Math.max(b[2] - eye[2], 0, eye[2] - b[5])); }
    return [...ROWS].sort((a, b) => Math.sign(AWAY[a] - AWAY[b]));
  }

  draw(g, view) {
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', o = view.origin, multi = gpu.ext.multi; if (shadow && view.cascade >= BOXES_FROM && g.far) return;
    const list = [];
    for (const r of this.regions.values()) if (r.state === 'ready') { const bits = this.visible(r, view); if (bits) list.push([r, bits, view.kind === 'main' && multi ? this.nearFirst(r, view.eye) : ROWS]); }
    list.sort((a, b) => a[0].dist - b[0].dist);                    // near things first, they hide the others
    gpu.bind(UNIT.buildings, this.table.tex);
    if (!shadow) gpu.bind(0, this.skyVis);
    gpu.bind(SAMPLERS.tNear, this.near.flags); gpu.bind(SAMPLERS.tOpen, this.pieces.open); gpu.bind(UNIT.facA, this.pieces.relief); gpu.bind(UNIT.facB, this.pieces.shares); if (this.pieces.normals && !shadow) gpu.bind(UNIT.facN, this.pieces.normals); gpu.bind(SAMPLERS.tStains, this.stains.noise); gpu.bind(SAMPLERS.tTags, this.stains.tags); this.rooms.bind();
    const holes = view.kind !== 'probe' && !(shadow && view.cascade > 1);                                  // where the near mesh is drawn, the walls have holes for it
    const pass = (prog, part, bitsOf) => {
      let u = null;
      for (const [r, bits, order] of list) {
        const m = r.mesh[part], b = bitsOf(r, bits); if (!m || !b) continue;
        const groups = runs(m, b, order); if (!groups.length) continue;
        if (!u) { u = gpu.use(prog); setSamplers(gl, u); g.marks?.bind(gpu, u); }
        gl.uniform3f(u.uOrigin, r.center[0] - o[0], -o[1], r.center[1] - o[2]);
        if (u.uLayer) gl.uniform1f(u.uLayer, r.layer);
        if (u.uCentre) gl.uniform2f(u.uCentre, r.center[0], r.center[1]);
        if (u.uRow) gl.uniform1i(u.uRow, r.row);
        if (u.tCells) gpu.bind(SAMPLERS.tCells, r.cells);
        for (const { base, counts, places } of groups) {
          const n = counts.length, many = multi && n > 1;
          if (m.tex) {                                             // walls have no lists
            const firsts = places.map((x) => x / 2); gpu.bind(SAMPLERS.tWalls, m.tex); gl.bindVertexArray(gpu.emptyVao);
            if (many) multi.multiDrawArraysWEBGL(gl.TRIANGLES, firsts, 0, counts, 0, n); else for (let i = 0; i < n; i++) gl.drawArrays(gl.TRIANGLES, firsts[i], counts[i]);
          } else {
            gl.bindVertexArray(m.vao.get(base));
            if (many) multi.multiDrawElementsWEBGL(gl.TRIANGLES, counts, 0, gl.UNSIGNED_SHORT, places, 0, n); else for (let i = 0; i < n; i++) gl.drawElements(gl.TRIANGLES, counts[i], gl.UNSIGNED_SHORT, places[i]);
          }
          gpu.stats.draws++; gpu.stats.tris += counts.reduce((a, b) => a + b, 0) / 3;
        }
      }
    };
    const how = shadow ? 'depth' : 'full', all = (r, bits) => bits;
    if (holes) this.near.draw(g, view);
    pass(this.prog.walls[how], 'walls', holes ? (r, bits) => bits & ~r.cut : all);
    if (holes) pass(this.cut[how], 'walls', (r, bits) => bits & r.cut);
    pass(this.prog.roofs[how], 'roofs', all);
    if (!(shadow && view.cascade < 2)) { pass(this.prog.ground[how], 'ground', (r, bits) => bits & ~this.simpler(r, view)); pass(this.prog.ground[how], 'far', (r, bits) => bits & this.simpler(r, view)); }
    gl.bindVertexArray(null);
  }
}
