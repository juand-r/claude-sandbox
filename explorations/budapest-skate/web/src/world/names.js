// Lettering in the streets: signs of shops, street name plates, house numbers and names of stops.
//
// Data: part "names" of the near files (pipeline/pack_names.py), names/words.bin with all words of the city, names/glyphs.webp and glyphs.bin with the letters
// (pipeline/names_glyphs.py).  names_text.js says where each letter stands, names_shaders.js how it looks.
//
// Everything near the camera is one draw for the boards and one for the letters.  When the camera has moved a few metres, the signs of the cells of 64 m around it are copied
// into one texture and one buffer; the letters of a cell are arranged once, a little in each frame.
import { FULLSCREEN_VS } from '../core/gl.js';
import { load } from '../core/container.js';
import { getFile } from '../core/net.js';
import { DATA } from './city.js';
import { DEPTH_FS } from './shaders.js';
import { Compressor } from '../core/compress.js';
import { COLUMNS, DARK, FORM, HANGING, Letters, lettering } from './names_text.js';
import { BODY_FS, BODY_VS, EDGE, FADE, GLOW_FS, GLOW_VS, LETTER_FS, LETTER_SHADOW_FS, LETTER_VS, LIT, SHEET_FS, SIGN_ROW, SIGN_TEXELS } from './names_shaders.js';
import { hyp } from '../core/math.js';

const CELL = 64, HALF = 512;                                         // metres
const MOVE = 6;                                                      // the lists are made anew after so many metres
const CLASS = [{ form: [FORM.panel, FORM.lightbox, FORM.letters, FORM.wood, FORM.awning, FORM.valance, FORM.blade, FORM.cross], reach: 230 }, { form: [FORM.street, FORM.stop], reach: 110 }, { form: [FORM.number, FORM.plate], reach: 55 }];
const CLASS_OF = new Uint8Array(16); CLASS.forEach((c, i) => { for (const f of c.form) CLASS_OF[f] = i; });
const NEARER = { low: 0.6, medium: 0.8, high: 1, ultra: 1.25 };       // the reach by quality
const MAX_SIGNS = 4096, MAX_LETTERS = 32768;
const MANY = 24;                                                    // signs arranged in one go
const SORTED = 256;                                                  // signs put into cells in one go
const MS = 1.2;                                                      // milliseconds in one frame for arranging letters
const FLOATS = SIGN_TEXELS * 4, UNITS = { signs: 0, glyphs: 1, cut: 2 };
const DIM = 80;                                                      // letters darker than this (of 255) do not shine themselves, light falls on the wall behind them
const NIGHT_LIT = { panel: 0.5, wood: 0.65 };                        // share of the painted boards with small lamps above them
const rgb = (s) => parseInt(s.slice(1), 16), light = (c) => (c >> 16) * 0.3 + (c >> 8 & 255) * 0.6 + (c & 255) * 0.1;

export class Names {
  name = 'names'; late = true; done = false;

  constructor(g) { this.g = g; this.regions = new Map(); this.origin = [0, 0]; this.at = null; this.signs = 0; this.letters = 0; this.dirty = false; }

  async init(g) {
    const { gpu } = g, gl = gpu.gl, dir = DATA + 'names/';
    const [words, glyphs, picture] = await Promise.all([load(dir + 'words.bin'), load(dir + 'glyphs.bin'), getFile(dir + 'glyphs.webp', async (r) => createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))]);
    this.packed = Compressor.wanted(g); if (this.packed) new Compressor(gpu, 4).free();              // only for its programs, which are used in sheet()
    this.words = words.meta.words; this.check = words.meta.check; this.colours = words.meta.colours.map((c) => c.map(rgb)); this.text = new Letters(glyphs.meta, glyphs.arrays.glyph);
    const { em, reach, width: w, height: h } = glyphs.meta;
    this.raw = gpu.texture({ format: gl.R8, w, h, filter: gl.NEAREST, bytes: 1 }); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RED, gl.UNSIGNED_BYTE, picture); picture.close();
    const n = glyphs.arrays.glyph.length / 7, cut = new Float32Array(n * 8), r = glyphs.arrays.glyph;                  // first row: place in the picture, second row: where it lies from the pen
    for (let i = 0; i < n; i++) { cut.set(r.subarray(i * 7, i * 7 + 4), i * 4); cut[(n + i) * 4] = r[i * 7 + 4] / 1000; cut[(n + i) * 4 + 1] = r[i * 7 + 5] / 1000; }
    this.cut = gpu.texture({ format: gl.RGBA32F, w: n, h: 2, filter: gl.NEAREST, bytes: 16 }); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, n, 2, gl.RGBA, gl.FLOAT, cut);
    this.table = gpu.texture({ format: gl.RGBA32F, w: SIGN_ROW, h: MAX_SIGNS * SIGN_TEXELS / SIGN_ROW, filter: gl.NEAREST, bytes: 16 });
    this.room();
    this.buffer = gpu.buffer(this.G.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); const quad = gpu.buffer(new Uint16Array([0, 1, 2, 0, 2, 3]), gl.ELEMENT_ARRAY_BUFFER);
    this.vao = gpu.vao([{ loc: 0, size: 4, type: gl.FLOAT, stride: 16, buffer: this.buffer, divisor: 1 }], quad);
    const attribs = { aGlyph: 0 }, samplers = { tSigns: UNITS.signs, tGlyphs: UNITS.glyphs, tCut: UNITS.cut }, depth = { DEPTH_ONLY: 1 };
    this.prog = {
      body: gpu.program('nameBoards', BODY_VS, BODY_FS, { samplers }), letter: gpu.program('nameLetters', LETTER_VS(em), LETTER_FS(em, reach), { samplers, attribs }), glow: gpu.program('nameGlow', GLOW_VS, GLOW_FS, { samplers }), sheet: gpu.program('nameSheet', FULLSCREEN_VS, SHEET_FS(reach), { samplers }),
      bodyDepth: gpu.program('nameBoardsDepth', BODY_VS, DEPTH_FS, { samplers, defines: depth }), letterDepth: gpu.program('nameLettersDepth', LETTER_VS(em), LETTER_SHADOW_FS, { samplers, attribs, defines: depth }),
    };
  }

  room() { this.S = new Float32Array(MAX_SIGNS * FLOATS); this.G = new Float32Array(MAX_LETTERS * 4); }

  // The picture of the letters: red the distance to the edge, green how much of a texel is ink.  The smaller pictures of green give the right grey far away.
  // The graphics chip makes it from the picture that was loaded.
  sheet(gpu) {
    const gl = gpu.gl, { w, h } = this.raw;
    this.glyphs = gpu.texture({ format: gl.RG8, w, h, levels: 6, filter: gl.LINEAR_MIPMAP_LINEAR, aniso: 8, bytes: 2 });
    const fb = gpu.target([{ tex: this.glyphs, level: 0 }]); gl.disable(gl.BLEND); gpu.depthTest(false, false); gpu.bindTarget(fb, w, h); gpu.use(this.prog.sheet); gpu.bind(UNITS.glyphs, this.raw); gpu.fullscreen(); gl.deleteFramebuffer(fb); gpu.free(this.raw); this.raw = null;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.glyphs.t); gl.generateMipmap(gl.TEXTURE_2D);
    if (this.packed) this.glyphs = Compressor.whole(gpu, 'bc5', this.glyphs, { aniso: 8 });
  }

  ready(g) { this.sheet(g.gpu); this.reach = NEARER[g.renderer.tier]; g.nearby.on(this); }

  // ---- regions ----
  add(key, region, meta, arrays) {
    const nm = arrays.nm; if (!nm) { console.error(`Near file of region ${key} is older than pack_names.py: no signs there`); return; }
    if (arrays.nc[0] !== this.check) throw new Error(`the signs of region ${key} belong to other words than names/words.bin: run pack_names.py and pack.py near again`);
    this.regions.set(key, { nm, r: new Uint16Array(nm.buffer, nm.byteOffset, nm.length), next: 0, cells: new Map(), cx: region.cx, cz: region.cz }); this.dirty = true;
  }

  sort(R) {                                                          // puts the next signs of a region into its cells
    const { nm, cells } = R, end = Math.min(nm.length, R.next + SORTED * COLUMNS);
    for (let o = R.next; o < end; o += COLUMNS) {
      const x = Math.floor((nm[o] * 0.02 + HALF) / CELL), z = Math.floor((nm[o + 1] * 0.02 + HALF) / CELL), at = (z + 8) * 64 + x + 8, k = CLASS_OF[nm[o + 7] & 15];
      let c = cells.get(at); if (!c) cells.set(at, c = { x: R.cx - HALF + (x + 0.5) * CELL, z: R.cz - HALF + (z + 0.5) * CELL, parts: [] });
      let p = c.parts.findLast((q) => q.k === k); if (!p || p.list.length >= MANY) c.parts.push(p = { k, list: [], made: null }); p.list.push(o / COLUMNS);
    }
    R.next = end;
  }

  remove(key) { this.regions.delete(key); this.dirty = true; }

  // The signs of a list as they go to the graphics chip: 16 numbers for each sign, 4 for each letter.  x and z from the centre of the region.
  arrange(R, list) {
    const S = new Float32Array(list.length * 2 * FLOATS), G = [], { nm, r } = R; let n = 0;
    for (const i of list) {
      const o = i * COLUMNS, form = r[o + 7] & 15, seed = r[o + 11] >> 8, hang = r[o + 7] >> 8 & HANGING, letters = [], sq = lettering(this.text, this.words, r, o, (k, x, y, size) => letters.push(x, y, size, k)), two = form === FORM.blade || form === FORM.cross;
      const pair = this.colours[r[o + 11] & 255], [ground, , edge] = pair, ink = r[o + 7] >> 8 & DARK && light(pair[0]) < light(pair[1]) ? pair[0] : pair[1], dir = r[o + 3] / 65536 * 2 * Math.PI, chance = (seed * 37 & 255) / 255;
      let lit = LIT.none, edging = EDGE.none, wide = 0; for (let k = 0; k < letters.length; k += 4) wide = Math.max(wide, Math.abs(letters[k]));          // half the width of the text, for the light on the wall behind it
      if (form === FORM.lightbox || form === FORM.blade) lit = LIT.face; else if (form === FORM.cross) lit = LIT.letters; else if (form === FORM.letters) lit = chance > 0.85 ? LIT.none : chance < 0.4 || light(ink) < DIM ? LIT.halo : LIT.letters;
      else if ((form === FORM.panel && chance < NIGHT_LIT.panel) || (form === FORM.wood && chance < NIGHT_LIT.wood)) lit = LIT.lamp;
      if (form === FORM.street || form === FORM.number || form === FORM.plate) edging = edge === ground ? EDGE.none : form === FORM.street && light(edge) < DIM && (ground >> 16) <= (ground & 255) ? EDGE.iron : (ground >> 16) - (ground & 255) > 24 ? EDGE.border : EDGE.inset; else if (form === FORM.panel && chance > 0.7) edging = EDGE.inset;
      for (let side = 0; side < (two ? 2 : 1); side++, n++) {        // signs at right angles to the wall are read from both sides
        const s = n * FLOATS; for (let k = 0; k < letters.length; k += 4) G.push(letters[k], letters[k + 1], letters[k + 2], letters[k + 3] * 4096 + n);
        S[s] = (nm[o] + (r[o + 4] & 255) / 256) * 0.02; S[s + 1] = r[o + 2] / 100; S[s + 2] = (nm[o + 1] + (r[o + 4] >> 8) / 256) * 0.02; S[s + 3] = dir + side * Math.PI;
        S[s + 4] = r[o + 5] / 200; S[s + 5] = r[o + 6] / 200; S[s + 6] = (r[o + 12] & 255) / 100; S[s + 7] = side ? (form === FORM.cross ? (r[o + 12] >> 8) / 100 : 0.001) : (r[o + 12] >> 8) / 100;
        S[s + 8] = ground; S[s + 9] = ink; S[s + 10] = edge; S[s + 11] = form * 256 + seed; S[s + 12] = lit | edging << 3 | (hang ? 32 : 0); S[s + 13] = sq; S[s + 14] = r[o + 13] / 255; S[s + 15] = wide;
      }
    }
    return { n, S: S.subarray(0, n * FLOATS), G: new Float32Array(G) };
  }

  update(g) {
    const p = g.cam.pos;
    if (!this.dirty && this.at && hyp(p[0] - this.at[0], p[2] - this.at[2]) < MOVE) return;
    if (!this.regions.size) { this.done = true; this.signs = this.letters = 0; return; }
    const todo = [], end = g.tool ? Infinity : performance.now() + MS; let left = false;
    for (const R of this.regions.values()) {
      while (R.next < R.nm.length && performance.now() < end) this.sort(R);
      if (R.next < R.nm.length) { left = true; continue; }
      for (const c of R.cells.values()) {
        const d = Math.max(0, hyp(c.x - p[0], c.z - p[2]) - CELL * 0.71); for (const q of c.parts) if (d < CLASS[q.k].reach * this.reach) todo.push([d + q.k * 40, R, c, q]);
      }
    }
    todo.sort((a, b) => a[0] - b[0]);
    for (const [, R, , q] of todo) if (!q.made) { if (performance.now() > end) { left = true; break; } q.made = this.arrange(R, q.list); }
    this.fill(g, todo); this.at = [...p]; this.dirty = left; this.done = !left;
  }

  fill(g, todo) {                                                    // copies the near signs side by side and hands them to the graphics chip
    const { S, G } = this, ox = Math.round(g.cam.pos[0] / 64) * 64, oz = Math.round(g.cam.pos[2] / 64) * 64, gl = g.gpu.gl; let n = 0, m = 0; this.origin = [ox, oz];
    for (const [, R, c, q] of todo) {
      const a = q.made; if (!a) continue; if (n + a.n > MAX_SIGNS || m + a.G.length / 4 > MAX_LETTERS) break;       // the nearest come first
      S.set(a.S, n * FLOATS); for (let i = 0, s = n * FLOATS; i < a.n; i++, s += FLOATS) { S[s] += R.cx - ox; S[s + 2] += R.cz - oz; }
      if (hyp(c.x - g.cam.pos[0], c.z - g.cam.pos[2]) - CELL * 0.71 - MOVE < FADE[1]) { G.set(a.G, m * 4); for (let i = m * 4 + 3, e = m * 4 + a.G.length; i < e; i += 4) G[i] += n; m += a.G.length / 4; }
      n += a.n;
    }
    if (n) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.table.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, SIGN_ROW, Math.ceil(n * SIGN_TEXELS / SIGN_ROW), gl.RGBA, gl.FLOAT, S); }
    if (m) { gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer.b); gl.bufferData(gl.ARRAY_BUFFER, G.byteLength, gl.DYNAMIC_DRAW); gl.bufferSubData(gl.ARRAY_BUFFER, 0, G, 0, m * 4); }
    this.signs = n; this.letters = m;
  }

  // ---- drawing ----
  use(g, prog, view) {
    const { gpu } = g, u = gpu.use(prog); gpu.bind(UNITS.signs, this.table); if (u.tGlyphs) gpu.bind(UNITS.glyphs, this.glyphs); if (u.tCut) gpu.bind(UNITS.cut, this.cut);
    gpu.gl.uniform3f(u.uOrigin, this.origin[0] - view.origin[0], -view.origin[1], this.origin[1] - view.origin[2]);
    gpu.gl.uniform3f(u.uReach, ...CLASS.map((c) => c.reach * this.reach - MOVE)); return u;
  }

  draw(g, view) {
    if (!this.signs || view.kind === 'probe' || (view.kind === 'shadow' && view.cascade > 1)) return;
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow';
    this.use(g, shadow ? this.prog.bodyDepth : this.prog.body, view); gl.bindVertexArray(gpu.emptyVao); gpu.arrays(gl.TRIANGLES, 0, 36, this.signs);
    if (this.letters && !(shadow && view.cascade > 0)) { this.use(g, shadow ? this.prog.letterDepth : this.prog.letter, view); gl.bindVertexArray(this.vao); gpu.elements(6, gl.UNSIGNED_SHORT, 0, this.letters); }
    gl.bindVertexArray(null);
  }

  drawAfter(g, view) {
    if (!this.signs || !(g.night > 0)) return;
    this.use(g, this.prog.glow, view); g.gpu.gl.bindVertexArray(g.gpu.emptyVao); g.gpu.arrays(g.gpu.gl.TRIANGLES, 0, 6, this.signs); g.gpu.gl.bindVertexArray(null);
  }
}
