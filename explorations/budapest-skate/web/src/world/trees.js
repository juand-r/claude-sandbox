// Trees of the city: hundreds of thousands, each a real tree near the camera and a picture of itself further away.
//   tree_field.js      places (worker)          tree_models.js     shapes, twigs, colours of the season
//   tree_shaders.js    all shaders              tree_impostors.js  pictures for the distance and for the shadow maps
// Cost: one or two draws for all far trees in each view, and one draw for each shape near the camera; the distance at which a tree becomes
// a picture depends on its size in the picture, and shrinks where many trees stand close together, so that the number of triangles stays in its budget.
import { boxVisible, smooth, clamp, hyp } from '../core/math.js';
import { seen } from '../render/hidden.js';
import { TreeModels } from './tree_models.js';
import { TreePictures } from './tree_impostors.js';
import { REGION, TILE, TILES, HEIGHT, RADIUS, HEDGE, leanOf, LEAN_MOST } from './tree_field.js';
import { Trunks } from './tree_trunks.js';
import { steady, calmSize, SLACK, AIM, LEAST } from './tree_levels.js';
import * as S from './tree_shaders.js';

const BLOCK = 64;                                                  // trees in one instance of the far draw
const DOME = [0, 1, 4, 1, 2, 4, 2, 3, 4, 3, 0, 4], FLAT = [0, 1, 2, 0, 2, 3];   // corners of a far tree: with a middle that stands out, and flat (in shadow maps, in reflections and beyond FLAT_FROM)
const ROW = 1024, ROWS = 128;                                      // trees in a row of the table on the graphics chip; rows at the start, doubled when the woods of Buda need more
const PIXELS = [430, 125];                                         // height of a tree in the picture (pixels) at which the light mesh and the picture take over
const FADE = 0.84;                                                 // the change begins at this share of the distance
const BUDGET = 210000;                                             // triangles of all near trees in the main view, tier high
const JUMP = 60;                                                   // metres between two frames: nobody flies that fast, it is a new place
const NEAR_MAX = 1500;                                             // trees drawn as meshes at once
const SHADOW_NEAR = 42;                                            // trees within this distance (less where they stand close together) throw the shadow of their mesh into the sharpest shadow map
const FLAT_FROM = 420;                                             // metres from which nobody sees that a picture is flat
const THIN_FROM = 450, THIN_OVER = 2800, THIN_LEAST = 0.45;        // forests get thinner with the distance
const THIN_SHADOW = [1, 1, 1, 0.6, 0.25], THIN_PROBE = 0.5;        // and in the shadow maps and reflections
const FAR_END = [2500, 2900];
const STICK_OUT = 16;                                              // crowns reach over the border of their tile by this much (metres)
const WIND_DIR = [0.82, 0.57];                                     // it mostly blows from the north-west

const nearer = (a, b) => (a.away < b.away ? -1 : a.away > b.away ? 1 : 0);      // whole numbers: a difference would be a new object in each comparison

export class Trees {
  name = 'trees'; late = 1;

  constructor(g) {
    this.g = g; this.done = false; this.fields = new Map(); this.used = new Set(); this.tight = 1; this.goal = 0; this.size = 0; this.sizing = false; this.seenFrom = [0, 0, 0]; this.nearFrame = -1;
    this.only = null;                                              // for comparisons: 0, 1 or 2 draws every tree with this level of detail (tests/tree_levels.mjs)
    this.models = new TreeModels(g); this.pictures = new TreePictures(g, this.models); this.trunks = new Trunks(g);
    this.near = Array.from({ length: NEAR_MAX * 4 }, () => ({}));  // reused every frame
    this.inst = new Float32Array(NEAR_MAX * 2 * 12); this.blocks = new Float32Array(8 * 8192); this.pending = [];
    this.sorted = new Map(); this.order = [];                      // reused by lists() and fill(): {n, trees, fades} by shape and level; tiles
  }

  async init(g) {
    const { gpu } = g, gl = gpu.gl, a = { attribs: S.MESH_ATTRIBS }, b = { attribs: { iBlock: 0, iRank: 1 } };
    this.prog = {
      mesh: gpu.program('treeMesh', S.MESH_VS, S.MESH_FS, a), meshDepth: gpu.program('treeMeshDepth', S.MESH_VS, S.MESH_DEPTH_FS, { ...a, defines: { DEPTH_ONLY: 1 } }),
      picture: gpu.program('treePicture', S.PICTURE_VS, S.PICTURE_FS, b), shade: gpu.program('treeShade', S.SHADE_VS, S.SHADE_FS, b),
    };
    this.rows = 0; this.free = []; this.grow(ROWS);
    const corners = (list) => Array.from({ length: BLOCK }, (_, i) => list.map((v) => v + i * 5)).flat(), quads = new Uint16Array([...corners(DOME), ...corners(FLAT)]);
    this.blockBuf = gpu.buffer(this.blocks.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    this.quadVao = gpu.vao([0, 1].map((loc) => ({ loc, size: 4, type: gl.FLOAT, stride: 32, offset: loc * 16, divisor: 1, buffer: this.blockBuf })), gpu.buffer(quads, gl.ELEMENT_ARRAY_BUFFER));
    g.city.onRegion((r) => { if (r.data.trees) this.pending.push(r); });
    await this.models.load(NEAR_MAX * 2);
    this.pictures.init();
  }

  // ---- regions come and go ----
  take(r) {
    const { rec, tiles } = r.data.trees, n = rec.length / 4, m = this.models, key = r.data.meta.rx + ',' + r.data.meta.rn;
    for (let i = 0; i < n; i++) {
      const o = i * 4, c = m.choose(rec[o + 2] & 255, (rec[o + 1] >>> 16 & 255) * HEIGHT, (rec[o + 1] >>> 24) * RADIUS, rec[o + 2] >>> 24);
      rec[o + 2] = rec[o + 2] & ~0xff00 | c.set << 8; rec[o + 1] = rec[o + 1] & 0xffffff | clamp(Math.round(c.radius / RADIUS), 1, 255) << 24; this.used.add(c.set);
    }
    const rows = Math.ceil(n / ROW), row = this.room(rows), x0 = r.center[0] - REGION / 2, z0 = r.center[1] - REGION / 2;
    const list = [];
    tiles.forEach(([first, count, y0, y1, single], t) => {
      if (!count) return; const x = x0 + (t % TILES) * TILE, z = z0 + Math.floor(t / TILES) * TILE;
      list.push({ first, count, single, x, z, y0, y1, box: [x - STICK_OUT, y0 - 1, z - STICK_OUT, x + TILE + STICK_OUT, y1 + 2, z + TILE + STICK_OUT], away: 0, field: null });
    });
    const f = { r, rec, n, row, rows, tiles: list }; for (const t of list) t.field = f; this.fields.set(key, f); this.send(f); this.g.renderer.shadows.cityDirty = true;
  }

  // ---- the table: rows of trees, handed out to the regions ----
  send(f) {
    if (!f.rows) return; const { gl } = this.g.gpu, full = new Uint32Array(f.rows * ROW * 4); full.set(f.rec);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.table.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, f.row, ROW, f.rows, gl.RGBA_INTEGER, gl.UNSIGNED_INT, full);
  }

  grow(more) {
    const { gpu } = this.g, { gl } = gpu, had = this.rows; if (this.table) gpu.free(this.table);
    this.rows += more; this.table = gpu.texture({ format: gl.RGBA32UI, w: ROW, h: this.rows, filter: gl.NEAREST }); this.give(had, more); for (const f of this.fields.values()) this.send(f);
  }

  room(rows) {
    if (!rows) return 0;
    let f = this.free.find((x) => x[1] >= rows); if (!f) { this.grow(Math.max(rows, this.rows)); f = this.free.find((x) => x[1] >= rows); }
    const at = f[0]; f[0] += rows; f[1] -= rows; if (!f[1]) this.free.splice(this.free.indexOf(f), 1); return at;
  }

  drop(key, f) { this.fields.delete(key); if (f.rows) this.give(f.row, f.rows); }

  give(row, rows) {
    this.free.push([row, rows]); this.free.sort((a, b) => a[0] - b[0]);
    for (let i = this.free.length - 1; i > 0; i--) if (this.free[i - 1][0] + this.free[i - 1][1] === this.free[i][0]) { this.free[i - 1][1] += this.free[i][1]; this.free.splice(i, 1); }
  }

  update(g, dt) {
    if (!g.sky.state) return;
    for (const [key, f] of this.fields) if (g.city.regions.get(key) !== f.r) this.drop(key, f);
    while (this.pending.length) { const r = this.pending.shift(); if (g.city.regions.get(r.data.meta.rx + ',' + r.data.meta.rn) === r) this.take(r); if (!g.tool) break; }
    this.models.update(Math.round(g.clock.day));
    const left = this.pictures.update(this.used, g.sky.direction().dir, g.tool ? 1e9 : 3);
    this.trunks.update(this.fields, g.player?.pos ?? g.cam.pos, this.models);
    this.done = !this.pending.length && !left && this.trunks.done;
  }

  // ---- which trees are near ----
  // Pixels that one metre covers at a distance of one metre.
  scale() { const { cam, renderer: r } = this.g; return r.h / (2 * Math.tan(cam.fov / 2)); }
  shadowReach() { return SHADOW_NEAR * this.tight * Math.sqrt(this.g.renderer.q.trees); }

  gather() {
    const { g } = this, eye = g.cam.pos, F = (this.size || this.scale()) * Math.sqrt(g.renderer.q.trees); let n = 0;
    this.k0 = F / PIXELS[0]; this.k1 = F / PIXELS[1]; if (this.only !== null) { this.tight = 1; this.k0 = this.only === 0 ? 1e3 : 1e-3; this.k1 = this.only < 2 ? 1e3 : 1e-3; }
    const near = this.shadowReach(), reach = Math.max(near, 32 * this.k1 * this.tight);
    for (const f of this.fields.values()) for (const t of f.tiles) {
      const b = t.box, d = hyp(Math.max(b[0] - eye[0], 0, eye[0] - b[3]), Math.max(b[1] - eye[1], 0, eye[1] - b[4]), Math.max(b[2] - eye[2], 0, eye[2] - b[5])); if (d > reach) continue;
      for (let i = t.first; i < t.first + t.count; i++) {
        const o = i * 4, a = f.rec[o + 1], h = (a >>> 16 & 255) * HEIGHT, p = f.rec[o], x = t.x + (p & 65535) * (TILE / 65536), z = t.z + (p >>> 16) * (TILE / 65536), y = (a & 65535) * 0.01, dist = hyp(x - eye[0], y + h / 2 - eye[1], z - eye[2]); let tall;
        if (dist > (tall = (f.rec[o + 2] & 255) >= HEDGE ? h * S.HEDGE_TALL : h) * this.k1 * this.tight && dist > near || n >= this.near.length) continue;
        const q = this.near[n++], s = f.rec[o + 2]; q.x = x; q.y = y; q.z = z; q.h = h; q.tall = tall; q.r = (a >>> 24) * RADIUS; q.look = s & 255; q.set = s >>> 8 & 255; q.yaw = (s >>> 16 & 255) * Math.PI / 128; q.seed = (s >>> 24) / 255; q.sky = (f.rec[o + 3] & 255) / 255; q.word = f.rec[o + 3]; q.dist = dist;
      }
    }
    this.count = n;
  }

  // Sorts the near trees into lists for each shape and level: [model, level, number of trees], and fills the buffer of instances.
  lists(view) {
    const { g, models: m } = this, eye = g.cam.pos, o = view.origin, P = view.planes, shadow = view.kind === 'shadow', shady = this.shadowReach(), by = this.sorted; let tris = 0; for (const l of by.values()) l.n = 0;
    const put = (q, model, level, fade) => { const k = model * 2 + level; let l = by.get(k); if (!l) by.set(k, l = { n: 0, trees: [], fades: [] }); l.trees[l.n] = q; l.fades[l.n++] = fade; tris += m.models[model].lod[level].count / 3; };
    for (let i = 0; i < this.count; i++) {
      const q = this.near[i], w = m.sets[q.set].wide * q.r / m.models[m.sets[q.set].model].radius + LEAN_MOST * q.h, model = m.sets[q.set].model; if (shadow && q.dist > shady) continue;
      if (!boxVisible(P, q.x - w - o[0], q.y - 1 - o[1], q.z - w - o[2], q.x + w - o[0], q.y + q.h * 1.1 - o[1], q.z + w - o[2]) || view.hidden?.(q.x - w, q.y - 1, q.z - w, q.x + w, q.y + q.h * 1.1, q.z + w)) continue;
      if (shadow) { put(q, model, 1, 1); continue; }
      const x = q.dist / (q.tall * this.tight), a = smooth(this.k0 * FADE, this.k0, x), b = smooth(this.k1 * FADE, this.k1, x);
      if (a < 1) put(q, model, 0, 1 - a); if (a > 0 && a < 1) put(q, model, 1, -a); if (a === 1 && b < 1) put(q, model, 1, 1 - b);
    }
    const I = this.inst, out = []; let k = 0;
    for (const [key, l] of by) {
      if (!l.n) continue;
      const model = key >> 1, M = m.models[model], first = k; out.push([M, key & 1, first, 0]);
      for (let i = 0; i < l.n && k < NEAR_MAX * 2; i++, k++) {
        const q = l.trees[i], c = k * 12; I[c] = q.x - eye[0]; I[c + 1] = q.y - eye[1]; I[c + 2] = q.z - eye[2]; I[c + 3] = q.yaw; I[c + 4] = q.r / M.radius; I[c + 5] = q.h / M.height; I[c + 6] = l.fades[i]; I[c + 7] = q.seed;
        const [lx, lz] = leanOf(q.word); I[c + 8] = q.look + 256 * Math.round(q.sky * 255); I[c + 9] = lx; I[c + 10] = q.h; I[c + 11] = lz;
      }
      out[out.length - 1][3] = k - first;
    }
    return { out, n: k, tris };
  }

  // Once per frame, before the first view is drawn.
  prepareFrame() {
    const { g } = this; if (this.nearFrame === g.renderer.index) return; this.nearFrame = g.renderer.index;
    const budget = BUDGET * g.renderer.q.trees, look = () => { this.gather(); return this.lists({ kind: 'main', origin: g.cam.pos, planes: g.renderer.planes ?? this.cone(), eye: g.cam.pos }).tris; };
    if (this.only !== null) { this.size = this.scale(); this.gather(); return; }
    const p = g.cam.pos, was = this.seenFrom, jump = hyp(p[0] - was[0], p[1] - was[1], p[2] - was[2]) > JUMP; this.seenFrom = [...p];
    if (g.renderer.reset || jump || !this.size) {                          // a new place: nobody sees the change, so the right distances are found at once
      this.size = this.scale(); this.sizing = false; this.goal = 0;
      for (let i = 0; i < 6; i++) {
        const tris = look(), next = clamp(this.tight * clamp(Math.sqrt(budget * AIM / Math.max(tris, 1)), 0.6, 1.5), LEAST, 1), enough = tris <= budget && (tris >= budget * SLACK[0] || this.tight === 1); if (enough) return; this.tight = next;
      }
      this.gather(); return;
    }
    [this.size, this.sizing] = calmSize(this.size, this.sizing, this.scale(), g.dt);
    const had = this.tight; [this.tight, this.goal] = steady(had, this.goal, look() / budget, g.dt); if (this.tight !== had) this.gather();
  }
  cone() {                                                         // planes of the view, before the renderer has made its own
    const { cam } = this.g, t = Math.tan(cam.fov / 2), s = t * (cam.aspect ?? 1.8), f = cam.forward, plane = (a, b) => { const v = f.map((x, i) => x * a[0] + cam.right[i] * a[1] + cam.up[i] * a[2]), l = Math.hypot(...v); return [v[0] / l, v[1] / l, v[2] / l, 0]; };
    return [plane([s, 1, 0]), plane([s, -1, 0]), plane([t, 0, 1]), plane([t, 0, -1])];
  }

  drawMeshes(view) {
    const { g } = this, { gpu } = g, { gl } = gpu, shadow = view.kind === 'shadow', { out, n, tris } = this.lists(view); if (!n) return;
    const p = shadow ? this.prog.meshDepth : this.prog.mesh, u = gpu.use(p), m = this.models, e = g.cam.pos, o = view.origin;
    gl.bindBuffer(gl.ARRAY_BUFFER, m.instances.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.inst, 0, n * 12);
    gpu.bind(0, m.twig); gl.uniform1i(u.tTwig, 0); gpu.bind(1, m.twigN); if (u.tTwigN) gl.uniform1i(u.tTwigN, 1); gpu.bind(2, m.lookTex); gl.uniform1i(u.tLook, 2);
    gl.uniform3f(u.uShift, e[0] - o[0], e[1] - o[1], e[2] - o[2]); gl.uniform4f(u.uWindDir, ...WIND_DIR, g.dt ?? 1 / 60, 0);
    if (shadow) { const c = g.renderer.shadows.casc[view.cascade]; gl.uniform3f(u.uEyeDir, ...c.sun); gl.uniform2f(u.uThin, c.texel * 0.45, 0); } else gl.uniform2f(u.uThin, 0, 0.55 / this.scale());
    gl.disable(gl.CULL_FACE);
    for (const [M, level, first, count] of out) {
      const l = M.lod[level]; gl.uniform1f(u.uBox, M.box); gl.uniform2f(u.uDense, ...(level ? M.dense : [1, 1])); gl.bindVertexArray(l.vao);
      for (let k = 0; k < 3; k++) gl.vertexAttribPointer(4 + k, 4, gl.FLOAT, false, 48, first * 48 + k * 16);
      gpu.elements(l.count, gl.UNSIGNED_SHORT, 0, count);
    }
    if (!shadow) gl.enable(gl.CULL_FACE); gl.bindVertexArray(null); if (!shadow) this.nearTris = tris;
  }

  // ---- all other trees ----
  fill(view, thin) {                                               // blocks of trees in the tiles that this view sees, near ones first -> number of blocks, how many of them are near
    const o = view.origin, e = view.eye, B = this.blocks, { order } = this; let n = 0, near = 0; order.length = 0;
    for (const f of this.fields.values()) for (const t of f.tiles) {
      const b = t.box; if (!seen(view, b)) continue;
      const d = hyp(t.x + TILE / 2 - e[0], t.z + TILE / 2 - e[2]); if (view.kind === 'probe' && d - TILE > view.reach) continue;
      t.away = d; order.push(t);
    }
    order.sort(nearer);
    for (const t of order) {
      const d = t.away, f = t.field;
      if (d < FLAT_FROM) near = -1; else if (near < 0) near = n;
      const s = clamp(1 - (d - THIN_FROM) / THIN_OVER, THIN_LEAST, 1) * thin, keep = t.count > t.single ? (t.single + s * (t.count - t.single)) / t.count : 1, count = Math.min(t.count, Math.ceil(t.count * keep)), base = f.row * ROW + t.first;
      for (let i = 0; i < count; i += BLOCK, n++) {
        if (n * 8 + 8 > B.length) throw new Error('Trees: too many blocks in one view');
        const c = n * 8; B[c] = t.x - o[0]; B[c + 1] = -o[1]; B[c + 2] = t.z - o[2]; B[c + 3] = base + i; B[c + 4] = Math.min(BLOCK, count - i); B[c + 5] = i; B[c + 6] = 1 / t.count; B[c + 7] = keep >= 1 ? 1 : keep;
      }
    }
    return [n, near < 0 ? n : near];
  }

  drawPictures(view) {
    const { g } = this, { gpu } = g, { gl } = gpu, shadow = view.kind === 'shadow', [n, near] = this.fill(view, shadow ? THIN_SHADOW[view.cascade] : (view.kind === 'probe' ? THIN_PROBE : 1) * Math.min(1, 0.4 + 0.6 * g.renderer.q.trees)); if (!n) return;
    const u = gpu.use(shadow ? this.prog.shade : this.prog.picture), m = this.models, p = this.pictures, o = view.origin, e = view.eye;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.blockBuf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.blocks, 0, n * 8);
    gpu.bind(0, this.table); gl.uniform1i(u.tTrees, 0); gpu.bind(1, m.shapes); gl.uniform1i(u.tShape, 1);
    if (shadow) {
      const s = view.cascade < 4 ? g.renderer.shadows.casc[view.cascade].sun : g.renderer.shadows.cityMap.sun; gpu.bind(2, p.shade); gl.uniform1i(u.tShade, 2);
      gl.uniform3f(u.uSun, ...s); gl.uniform1f(u.uSunTurn, Math.atan2(s[2], s[0])); gl.uniform4f(u.uNearest, e[0] - o[0], e[1] - o[1], e[2] - o[2], view.cascade ? 0 : this.shadowReach());
    } else {
      gpu.bind(2, p.view); gl.uniform1i(u.tView, 2); gpu.bind(3, p.viewN); gl.uniform1i(u.tViewN, 3); gpu.bind(4, m.lookTex); gl.uniform1i(u.tLook, 4);
      const k = view.kind === 'main' ? this.k1 * this.tight : 0; gl.uniform3f(u.uEye, e[0] - o[0], e[1] - o[1], e[2] - o[2]); gl.uniform4f(u.uLod, k * FADE - (k ? 0 : 1), k, ...FAR_END);
    }
    const domes = view.kind === 'main' ? near : 0, part = (list, start, first, count) => {
      if (!count) return; for (const k of [0, 1]) gl.vertexAttribPointer(k, 4, gl.FLOAT, false, 32, first * 32 + k * 16); gpu.elements(BLOCK * list.length, gl.UNSIGNED_SHORT, start, count);
    };
    gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.quadVao); part(DOME, 0, 0, domes); part(FLAT, BLOCK * DOME.length * 2, domes, n - domes); gl.bindVertexArray(null); if (!shadow) gl.enable(gl.CULL_FACE);
  }

  draw(g, view) {
    this.prepareFrame();
    if (view.kind === 'shadow' && view.cascade === 0) this.drawMeshes(view);
    this.drawPictures(view);
  }

  drawMoving(g, view) { if (view.kind === 'main') this.drawMeshes(view); }
}
