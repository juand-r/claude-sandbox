// Draws people, dogs and birds with one call for each view.  The models: people/people.bin (pipeline/people/make.py), the movements: people_moves.js.
//
// An `Actor` is somebody: place, clothes and the movement that is played.  Every picture `fill` writes all actors in sight into one texture:
//   row 0: table of the draws, then the lists (four numbers in a texel) that tell each draw which actors it draws, then the actors (people_shaders.js: "A record").
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { bake } from './people_moves.js';
import { cutOf } from './people_wear.js';
import { VS, FS, LEASH_VS, LEASH_FS, WIDTH, RECORD } from './people_shaders.js';

export const NEAR = [13, 40], SHADOW = [22, 70];                   // metres up to which level 0 and 1 are drawn; up to which there are shadows in the two nearest maps
const ROWS = 24, MOST = 420, LISTS = 5, LEASHES = 24;              // rows of the texture; actors; rows for the lists
const TURN = 0.35;                                                 // seconds from one movement to the next
const UNITS = { people: 0, moves: 1 };

export class Actor {
  constructor(looks, table) {
    Object.assign(this, { x: 0, y: 0, z: 0, yaw: 0, look: 0, nod: 0, sky: 1, there: 1, seed: Math.random(), fresh: true }, looks); this.clips = table.clips[this.who]; this.stride = table.stride[this.who] * this.size;
    this.a = { clip: null, t: 0 }; this.b = { clip: null, t: 0 }; this.k = 0; this.was = new Float64Array(8);
    this.code = this.pattern + 16 * this.beard + 64 * this.lips;
  }
  // Starts a movement.  at: where in it, 0..1; rate: rounds a second (undefined: the movement of walking, which goes on with the way)
  play(name, rate, at = Math.random(), turn = TURN) {
    if (this.a.name === name) { this.a.rate = rate; return; }
    const clip = this.clips[name]; if (!clip) throw new Error(`people: ${this.who} has no movement ${name}`);
    if (this.a.clip) { const old = this.b; this.b = this.a; this.a = old; this.k = 1; } Object.assign(this.a, { name, clip, t: at, rate, turn });
  }
  get over() { return this.a.clip.once && this.a.t >= 1; }
  // way: metres walked since the last picture
  animate(dt, way) {
    for (const s of [this.a, this.b]) if (s.clip) { s.t += s.rate === undefined ? way / this.stride : dt * s.rate; if (s.clip.once) s.t = Math.min(s.t, 1); else s.t -= Math.floor(s.t); }
    if (this.k > 0) this.k = Math.max(0, this.k - dt / this.a.turn);
  }
}
const row = (s) => s.clip.row + s.t * s.clip.frames;

export class Drawing {
  constructor(g) { this.g = g; this.draws = { main: [0, 0], shadow: [[0, 0], [0, 0]] }; this.table = []; this.leashes = 0; this.counted = [0, 0, 0]; }

  async init(g) {
    const { gpu } = g, gl = gpu.gl, multi = this.multi = gpu.ext.multi ?? null, attribs = { aPos: 0, aSlot: 1, aNormal: 2, aBone: 3, aWeight: 4 }, samplers = { tPeople: UNITS.people, tMoves: UNITS.moves };
    this.prog = { full: gpu.program('people', VS(multi), FS, { attribs, samplers }), depth: gpu.program('people depth', VS(multi), 'void main() {}', { attribs, samplers, defines: { DEPTH_ONLY: 1 } }), leash: gpu.program('leash', LEASH_VS, LEASH_FS, { attribs: { iFrom: 0, iTo: 1 } }) };
    const { meta, arrays: a } = await load(DATA + 'people/people.bin'), stride = 20, buffer = gpu.buffer(a.v); this.meta = meta;
    this.vao = gpu.vao([{ loc: 0, size: 3, type: gl.SHORT, stride, buffer }, { loc: 1, size: 2, type: gl.UNSIGNED_BYTE, integer: true, stride, offset: 6, buffer }, { loc: 2, size: 3, type: gl.BYTE, stride, offset: 8, buffer }, { loc: 3, size: 4, type: gl.UNSIGNED_BYTE, integer: true, stride, offset: 12, buffer }, { loc: 4, size: 4, type: gl.UNSIGNED_BYTE, normalized: true, stride, offset: 16, buffer }], gpu.buffer(a.i, gl.ELEMENT_ARRAY_BUFFER));
    const table = this.moves = bake(meta), half = new Uint16Array(table.data.length), f = new Float32Array(1), u = new Uint32Array(f.buffer);
    for (let i = 0; i < half.length; i++) { f[0] = table.data[i]; const s = u[0] >>> 16 & 0x8000, e = (u[0] >>> 23 & 255) - 112; half[i] = e <= 0 ? s : s | (e << 10) + ((u[0] & 0x7fffff) + 0x1000 >>> 13); }
    this.movesTex = gpu.texture({ format: gl.RGBA16F, w: table.width, h: table.rows, bytes: 8 }); gl.bindTexture(gl.TEXTURE_2D, this.movesTex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, table.width, table.rows, gl.RGBA, gl.HALF_FLOAT, half);
    this.parts = Object.entries(meta.parts).map(([name, levels], i) => ({ name, i, levels, cut: cutOf(name), head: /^(man|woman|child)/.test(name) && cutOf(name) !== cutOf('man/pram') ? meta.figures[name.split('/')[0]].head[1] : 0 })); this.byName = new Map(this.parts.map((p) => [p.name, p.i]));
    this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: ROWS, filter: gl.NEAREST, bytes: 16 }); this.data = new Float32Array(WIDTH * ROWS * 4);
    const n = this.parts.length * 3; this.count = [new Int32Array(n), new Int32Array(n), new Int32Array(n)]; this.start = new Int32Array(n);
    this.leashData = new Float32Array(LEASHES * 8); this.leashBuffer = gpu.buffer(this.leashData.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); this.leashVao = gpu.vao([0, 1].map((loc) => ({ loc, size: 4, type: gl.FLOAT, stride: 32, offset: loc * 16, divisor: 1, buffer: this.leashBuffer })), null);
  }

  actor(looks) { const a = new Actor(looks, this.moves); this.wear(a, looks.parts); return a; }
  wear(a, parts) { a.wear = Uint16Array.from(parts, (p) => { const i = this.byName.get(p); if (i === undefined) throw new Error('people: no part ' + p); return i; }); }

  // actors: everybody; ties: [from, sag, to, sky] of the leashes
  fill(g, actors, ties = []) {
    const { cam } = g, [cx, cy, cz] = cam.pos, q = g.renderer.q.near / 170 * Math.min(1.8, 0.7 / Math.tan(cam.fov / 2)), origin = [Math.round(cx / 64) * 64, 0, Math.round(cz / 64) * 64], D = this.data, base = (1 + LISTS) * WIDTH * 4, moved = !this.origin || origin[0] !== this.origin[0] || origin[2] !== this.origin[2];
    const f = cam.forward, wide = Math.tan(cam.fov / 2) * Math.hypot(1, g.renderer.w / g.renderer.h), inner = Math.cos(Math.atan(wide)), [cMain, cNear, cFar] = this.count, parts = this.parts, shown = this.shown ??= []; shown.length = 0; cMain.fill(0); cNear.fill(0); cFar.fill(0);
    for (const a of actors) {
      const dx = a.x - cx, dy = a.y + 0.9 - cy, dz = a.z - cz, d = Math.hypot(dx, dy, dz), ahead = dx * f[0] + dy * f[1] + dz * f[2], seen = d < 3 || ahead + 1.3 > d * inner; a.far = d; a.seen = seen;
      const near = d < SHADOW[0], far = d < SHADOW[1]; if (!a.hidden && (seen || far) && shown.length < MOST) {
        const level = d < NEAR[0] * q ? 0 : d < NEAR[1] * q ? 1 : 2; a.level = level; shown.push(a); if (seen) for (const w of a.wear) cMain[w * 3 + level]++; if (near) for (const w of a.wear) cNear[w * 3 + Math.max(level, 1)]++; if (far) for (const w of a.wear) cFar[w * 3 + 2]++;
      }
    }
    // the table of the draws, and where each list begins
    this.table.length = 0; let at = 0, tris = 0; const lists = [];
    for (const c of this.count) {
      const first = this.table.length, start = lists.length ? new Int32Array(c.length) : this.start;
      for (let i = 0; i < c.length; i++) { const n = c[i]; if (!n) continue; const p = parts[i / 3 | 0], l = p.levels[i % 3]; start[i] = at; if (l[1]) { const t = this.table.length * 4; D[t] = at; D[t + 1] = p.head; D[t + 2] = p.cut; D[t + 3] = i % 3; this.table.push([l[1], l[0] * 4, n]); tris += l[1] * n / 3; } at += n; }
      lists.push([first, this.table.length - first, start]);
    }
    if (this.table.length > WIDTH || at > LISTS * WIDTH * 4) throw new Error(`people: ${this.table.length} draws with ${at} entries are too many`);
    const L = WIDTH * 4, [sMain, sNear, sFar] = lists.map((l) => l[2]);
    shown.forEach((a, n) => {
      const o = base + n * RECORD * 4, w = a.was, x = a.x - origin[0], z = a.z - origin[2], ra = row(a.a), rb = a.k > 0 ? row(a.b) : ra, k = a.k * a.k * (3 - 2 * a.k), c = a.colours; if (a.seen) for (const p of a.wear) D[L + sMain[p * 3 + a.level]++] = n; if (a.far < SHADOW[0]) for (const p of a.wear) D[L + sNear[p * 3 + Math.max(a.level, 1)]++] = n; if (a.far < SHADOW[1]) for (const p of a.wear) D[L + sFar[p * 3 + 2]++] = n;
      if (a.fresh || a.drawn !== this.frame - 1) { w[0] = a.x; w[1] = a.y; w[2] = a.z; w[3] = a.yaw; w[4] = ra; w[5] = rb; w[6] = k; w[7] = a.look; a.fresh = false; } a.drawn = this.frame;
      D[o] = x; D[o + 1] = a.y; D[o + 2] = z; D[o + 3] = a.yaw; D[o + 4] = ra; D[o + 5] = rb; D[o + 6] = k; D[o + 7] = a.size; D[o + 8] = w[0] - origin[0]; D[o + 9] = w[1]; D[o + 10] = w[2] - origin[2]; D[o + 11] = w[3]; D[o + 12] = w[4]; D[o + 13] = w[5]; D[o + 14] = w[6]; D[o + 15] = a.look;
      for (let i = 0; i < 8; i++) D[o + 16 + i] = c[i] ?? 0; D[o + 24] = a.stout; D[o + 25] = a.nod; D[o + 26] = a.sky; D[o + 27] = a.code; D[o + 28] = a.seed; D[o + 29] = a.there; D[o + 30] = a.sheen ?? 0;
      w[0] = a.x; w[1] = a.y; w[2] = a.z; w[3] = a.yaw; w[4] = ra; w[5] = rb; w[6] = k; w[7] = a.look;
    });
    this.frame = (this.frame ?? 0) + 1; this.origin = origin; this.draws = { main: lists[0], shadow: [lists[1], lists[2]] }; this.tris = tris;
    const { gpu } = g, gl = gpu.gl, rows = 1 + LISTS + Math.ceil(shown.length * RECORD / WIDTH); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, rows, gl.RGBA, gl.FLOAT, D.subarray(0, rows * WIDTH * 4));
    this.leashes = Math.min(ties.length, LEASHES); for (let i = 0; i < this.leashes; i++) { const [a, sag, b, sky] = ties[i]; this.leashData.set([a[0] - origin[0], a[1], a[2] - origin[2], sag, b[0] - origin[0], b[1], b[2] - origin[2], sky], i * 8); }
    if (this.leashes) { gl.bindBuffer(gl.ARRAY_BUFFER, this.leashBuffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.leashData, 0, this.leashes * 8); }
  }

  draw(g, view) {
    if (view.kind === 'probe' || !this.origin) return;
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', list = shadow ? this.draws.shadow[view.cascade] : this.draws.main; if (!list) return;
    const [first, n] = list, o = this.origin, place = (u) => gl.uniform3f(u.uOrigin, o[0] - view.origin[0], -view.origin[1], o[2] - view.origin[2]);
    if (n) {
      const u = gpu.use(shadow ? this.prog.depth : this.prog.full), rows = this.table.slice(first, first + n); gpu.bind(UNITS.people, this.tex); gpu.bind(UNITS.moves, this.movesTex); place(u); gl.uniform1f(u.uUnit, this.meta.unit); gl.uniform2f(u.uMoves, 1 / this.moves.width, 1 / this.moves.rows); gl.uniform1i(u.uFirst, 1 + LISTS); gl.bindVertexArray(this.vao);
      if (this.multi) { gl.uniform1i(u.uDraw, first); this.multi.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, rows.map((r) => r[0]), 0, gl.UNSIGNED_INT, rows.map((r) => r[1]), 0, rows.map((r) => r[2]), 0, n); gpu.stats.draws++; }
      else rows.forEach((r, i) => { gl.uniform1i(u.uDraw, first + i); gl.drawElementsInstanced(gl.TRIANGLES, r[0], gl.UNSIGNED_INT, r[1], r[2]); gpu.stats.draws++; });
      gpu.stats.tris += rows.reduce((s, r) => s + r[0] * r[2] / 3, 0);
    }
    if (this.leashes && !shadow) { const u = gpu.use(this.prog.leash); place(u); gl.bindVertexArray(this.leashVao); gl.disable(gl.CULL_FACE); gpu.arrays(gl.TRIANGLE_STRIP, 0, 22, this.leashes); gl.enable(gl.CULL_FACE); }
    gl.bindVertexArray(null);
  }
}
