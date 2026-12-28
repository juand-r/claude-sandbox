// Things in the streets that stand still, many copies of few kinds: lamps, signs, benches, kiosks, parked cars ...
//
// Models: props/library.bin, all kinds in one vertex and one index buffer (pipeline/pack_library.py).
// Copies: part "props" of the near files n_<rx>_<rn>.bin (pipeline/pack_props.py), 16 bytes each:
//   i16 x, z (2 cm, from the centre of the region), u16 y (cm above the sea), kind | variant << 8, yaw (65536 = 360 degrees), pitch | roll << 8 (signed, half degrees),
//   tint (number in library "tints") | sky << 8 (visible share of the sky, 255 = all), scale (128 = 1) | flags << 8 (bit 0: its lamps are always on)
//
// All kinds and levels are drawn with one to three calls: the graphics chip fetches its copies from a texture that is filled anew when the camera has moved.
// The copies are chosen all round the camera, in groups: those close by, and three rings of twelve sectors of 30 degrees.  Every view, shadow maps too, draws the groups that lie inside it;
// the main picture also leaves out groups that stand behind houses.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { PATTERN, QUAT, MODEL_MAIN, LAMP_GLSL } from './models.js';
import { LIGHT_GLSL } from './traffic_net.js';
import { PLATE_GLSL } from './plates.js';
import { Chunk, SURF } from './collide.js';
import { hyp } from '../core/math.js';

const REGION = 1024, TILE = 256, WORDS = 8;                        // 16-bit words of a copy
const WIDTH = 1024, HEAD = 8;                                      // texture of the copies: texels per row; rows with the table of draws
const MOVE = 6;                                                    // metres that the camera moves before the lists are made anew
const FARTHEST = 900;
const SECTORS = 12, RINGS = [25, 90, 250, FARTHEST];                // borders of the rings, metres; the first two follow the shadow maps (FAR in render/shadows.js)
const GROUPS = 1 + SECTORS * (RINGS.length - 1), CLOSE = RINGS[0]; // group 0: copies within 25 m; the others: sectors, counted from +x towards +z, ring after ring
const group = (x, z) => { const d = hyp(x, z); return d < CLOSE ? 0 : 1 + (d < RINGS[1] ? 0 : d < RINGS[2] ? SECTORS : 2 * SECTORS) + (Math.floor(Math.atan2(z, x) * SECTORS / (2 * Math.PI)) + SECTORS) % SECTORS; };
const RIM = Array.from({ length: SECTORS + 1 }, (_, i) => [Math.cos(i * 2 * Math.PI / SECTORS), Math.sin(i * 2 * Math.PI / SECTORS)]);
const SOLID = 60;                                                  // metres round the player in which things are solid
const LAYER = 15;                                                  // metres above and below him
const MS = 0.6;                                                    // milliseconds in one frame for sorting the copies, and as many for the solid triangles
const LEAP = 30;                                                   // metres: who has moved farther since the last time has been put to another place, and everything is done at once
const PIECE = 1500;                                                // copies or corners between two looks at the clock
const UNITS = { inst: 2, palette: 1 };

const VS = (multi) => `${multi ? '#extension GL_ANGLE_multi_draw : require\n' : ''}${COMMON}${QUAT}
uniform vec3 uOrigin; uniform highp sampler2D tInst;
${multi ? '#define DRAW (gl_DrawID + uDraw)' : '#define DRAW uDraw'}
uniform int uDraw;
in vec3 aPos; in vec2 aOct; in vec2 aUv; in uvec4 aMat;
#ifndef DEPTH_ONLY
out vec3 vN, vT; out vec2 vUv; flat out uint vMat; out vec3 vLight; flat out vec4 vTint; out vec3 vRel; flat out float vSeed; flat out int vRow; flat out int vCode; flat out uint vPlate;
#endif
vec4 euler(float yaw, float pitch, float roll) {                   // turn about the length, then the width, then upright
  vec3 h = 0.5 * vec3(pitch, yaw, roll), c = cos(h), s = sin(h);
  return vec4(c.y * s.x * c.z + s.y * c.x * s.z, s.y * c.x * c.z - c.y * s.x * s.z, c.y * c.x * s.z - s.y * s.x * c.z, c.y * c.x * c.z + s.y * s.x * s.z);
}
void main() {
  vec4 D = texelFetch(tInst, ivec2(DRAW % ${WIDTH}, DRAW / ${WIDTH}), 0); int k = (int(D.x) + gl_InstanceID) * 2;                   // first copy, row of the palette, unit
  vec4 a = texelFetch(tInst, ivec2(k % ${WIDTH}, k / ${WIDTH} + ${HEAD}), 0), b = texelFetch(tInst, ivec2(k % ${WIDTH} + 1, k / ${WIDTH} + ${HEAD}), 0);
  vec4 q = euler(a.w, (mod(b.x, 256.0) - 128.0) * (PI / 360.0), (floor(b.x / 256.0) - 128.0) * (PI / 360.0));
  vec3 p = turn(q, aPos * D.z * b.y) + a.xyz + uOrigin; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vec3 tan = abs(n.y) > 0.9987 ? vec3(1, 0, 0) : normalize(vec3(n.z, 0.0, -n.x));
  float sky = mod(b.w, 256.0) / 255.0;
  vN = turn(q, n); vT = turn(q, tan); vUv = aUv * 0.01; vMat = aMat.x; vLight = vec3(aMat.yzw) / 255.0; vLight.x *= sky;
  vec3 tint = mod(floor(b.z / vec3(1.0, 256.0, 65536.0)), 256.0) / 255.0; vTint = vec4(tint * tint, mod(floor(b.w / 256.0), 256.0));           // roots, see pack_library.py
  vCode = int(b.w / 65536.0); vRel = p; vSeed = fract(dot(a.xyz + uOrigin + uCam.xyz, vec3(0.731, 0.377, 0.519))); vRow = int(D.y);
  uvec2 at = uvec2(ivec2(round((a.xz + uOrigin.xz + uCam.xz) * 50.0)) + 4000000); vPlate = at.x * 73856093u ^ at.y * 19349663u;                        // from its place in steps of 2 cm, as it is packed
#endif
}`;

const FS = `${COMMON}${GBUFFER_OUT}
flat in int vRow, vCode; flat in uint vPlate;
#define PLATE_NUMBER vPlate
#define ROW vRow
#define WINDOW_ID fract(vLight.z + vSeed)
${PATTERN}${PLATE_GLSL}${LAMP_GLSL}${LIGHT_GLSL}
// Traffic lights: texScale of the material says which light it is (pipeline/props/signals.py), vCode the junction and phase (0: no traffic light).
vec3 propGlow(Mat m, vec3 tint, float on) { return m.texScale > 10.5 ? vCode == 0 ? vec3(0.0) : lampGlow(m.c, 16000.0) * signalLit(int(m.texScale), vCode - 1, uCam.w) : m.c * mix(vec3(1.0), tint * 2.0, m.tint) * m.lit * uNight.z * 4.0 * max(uNight.x, on); }
#define LAMP_GLOW(m) propGlow(m, vTint.rgb, vTint.a > 0.5 ? 1.0 : 0.0)
${MODEL_MAIN}`;

// Goes on with a generator for some milliseconds; true when it has come to its end.
function work(job, ms = Infinity) { const end = ms === Infinity ? 0 : performance.now() + ms; do if (job.next().done) return true; while (!end || performance.now() < end); return false; }

export class Props {
  name = 'props'; late = 1;

  constructor(g) { this.g = g; this.regions = new Map(); this.at = [1e9, 0, 1e9]; this.solid = null; this.sorting = null; this.building = null; this.stale = false; this.found = new Uint32Array(3 * 16384); }

  async init(g) {
    const { gpu } = g, gl = gpu.gl, multi = this.multi = gpu.ext.multi ?? null, attribs = { aPos: 0, aOct: 1, aUv: 2, aMat: 3 };
    const { meta, arrays: a } = await load(DATA + 'props/library.bin'), s = 16; this.tints = meta.tints;
    this.prog = { full: gpu.program('props', VS(multi), FS, { attribs }), depth: gpu.program('propsDepth', VS(multi), 'void main() {}', { attribs, defines: { DEPTH_ONLY: 1 } }) };
    const vb = gpu.buffer(a.v), ib = gpu.buffer(a.i, gl.ELEMENT_ARRAY_BUFFER);
    this.vao = gpu.vao([{ loc: 0, size: 3, type: gl.SHORT, stride: s, buffer: vb }, { loc: 1, size: 2, type: gl.BYTE, stride: s, offset: 6, buffer: vb }, { loc: 2, size: 2, type: gl.SHORT, stride: s, offset: 8, buffer: vb }, { loc: 3, size: 4, type: gl.UNSIGNED_BYTE, stride: s, offset: 12, integer: true, buffer: vb }], ib);
    this.kinds = meta.kinds.map((k) => ({ ...k, row: g.models.addPalette(k.palette), solid: k.solid ? { v: a.cv.slice(k.solid[0] * 3, (k.solid[0] + k.solid[1]) * 3), i: a.ci.slice(k.solid[2], k.solid[2] + k.solid[3]) } : null }));       // slice: a part of the array itself would keep the whole file
    this.byName = new Map(this.kinds.map((k, i) => [k.name, i])); for (const k of this.kinds) k.signal = /^signal_(vehicle|arm|pedestrian)$/.test(k.name);
    this.rows = 64; this.make(); g.nearby.on(this);
  }

  make() {                                                         // texture for the copies; grows when there are more of them
    const { gpu } = this.g, gl = gpu.gl; if (this.tex) gpu.free(this.tex);
    this.capacity = this.rows * WIDTH / 2; this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: this.rows + HEAD, filter: gl.NEAREST, bytes: 16 }); this.data = new Float32Array(WIDTH * (this.rows + HEAD) * 4);
  }

  add(key, region, meta, arrays) {                                 // from nearby.js; meta.props, meta.attic: [first, count] for each of the 16 tiles
    for (const [part, w] of [['props', arrays.pp], ['attic', arrays.pa]]) {                                       // attic: what stands on roofs
      if (!w) continue;
      const W = new Uint16Array(w.buffer, w.byteOffset, w.length), tiles = meta[part];
      this.regions.set(key + part, { ...region, W, S: new Int16Array(w.buffer, w.byteOffset, w.length), tiles, runs: tiles.map(([first, n]) => this.runs(W, first, n)) });
    }
    this.stale = true;
  }
  runs(W, first, n) {                                              // the copies of a tile are sorted by kind: [kind, first word, end] for each, so that whole kinds can be left out far away
    const out = []; for (let i = first; i < first + n; i++) { const kind = W[i * WORDS + 3] & 255, r = out[out.length - 1]; if (r && r[0] === kind) r[2] += WORDS; else { if (!this.kinds[kind]) throw new Error(`props/library.bin has ${this.kinds.length} kinds, a near file asks for number ${kind}: run pack_library.py and pack.py near`); out.push([kind, i * WORDS, (i + 1) * WORDS]); } }
    return out;
  }
  remove(key) { this.regions.delete(key + 'props'); this.regions.delete(key + 'attic'); this.stale = true; }

  update(g) {
    const p = g.cam.pos, d = hyp(p[0] - this.at[0], p[1] - this.at[1], p[2] - this.at[2]);
    if (d > LEAP || g.tool && (d > MOVE || this.stale)) { this.at = [...p]; this.stale = false; this.sorting = null; this.fill(p); }
    else if (!this.sorting && (d > MOVE || this.stale)) { this.at = [...p]; this.stale = false; this.sorting = this.sort(this.at); }
    if (this.sorting && work(this.sorting, MS)) this.sorting = null;
    this.collide(g);
  }

  // Sorts all copies within sight into lists by kind and level of detail, and sends them to the graphics chip.  sort() does it in pieces: until its end the old lists are drawn.
  fill(p) { work(this.sort(p)); }
  * sort(p) {
    const { kinds } = this, K = kinds.length, q = this.g.renderer.q.near / 170, far = kinds.map((k) => Math.min(k.far * q, FARTHEST)), most = Math.max(...far, 0), counts = new Uint32Array(K * 3 * GROUPS); let total = 0, looked = 0;
    const low = new Float32Array(GROUPS).fill(1e9), high = new Float32Array(GROUPS).fill(-1e9), wide = new Float32Array(GROUPS);                             // of each group: heights above the camera, size of its largest copy
    const origin = [Math.round(p[0] / 64) * 64, 0, Math.round(p[2] / 64) * 64], regions = [...this.regions.values()]; let { found } = this;                  // three numbers for each copy: region, first word, list
    for (let n = 0; n < regions.length; n++) for (let t = 0; t < 16; t++) {
      const r = regions[n];
      if (!r.runs[t].length) continue;
      const tx = r.rx * REGION + (t % 4 + 0.5) * TILE, tz = -(r.rn * REGION + (Math.floor(t / 4) + 0.5) * TILE), nearest = hyp(Math.max(Math.abs(tx - p[0]) - TILE / 2, 0), Math.max(Math.abs(tz - p[2]) - TILE / 2, 0)) - 1; if (nearest > most) continue;
      for (const [kind, start, end] of r.runs[t]) {
        if (nearest > far[kind]) continue;
        const k = kinds[kind], far2 = far[kind] ** 2, n0 = (k.near[0] * q) ** 2, n1 = (k.near[1] * q) ** 2, { W, S } = r;
        for (let i = start; i < end; i += WORDS) {
          const x = S[i] * 0.02 + r.cx - p[0], z = S[i + 1] * 0.02 + r.cz - p[2], y = W[i + 2] * 0.01 - p[1], d = x * x + z * z + y * y; if (d > far2) continue;
          const s = group(x, z), b = (kind * 3 + (d < n0 ? 0 : d < n1 ? 1 : 2)) * GROUPS + s, size = k.size * (W[i + 7] & 255) / 128; counts[b]++; if (y < low[s]) low[s] = y; if (y > high[s]) high[s] = y; if (size > wide[s]) wide[s] = size;
          if (total * 3 === found.length) { const more = new Uint32Array(found.length * 2); more.set(found); found = this.found = more; }
          found[total * 3] = n; found[total * 3 + 1] = i; found[total++ * 3 + 2] = b;
        }
        looked += (end - start) / WORDS; if (looked > PIECE) { looked = 0; yield; }
      }
    }
    const grown = total > this.capacity; while (total > this.capacity) { this.rows *= 2; this.make(); }                  // a new texture is empty: it must be filled within this frame
    const start = new Uint32Array(counts.length); for (let b = 1; b < start.length; b++) start[b] = start[b - 1] + counts[b - 1];
    const fill = start.slice(), D = this.data, base = HEAD * WIDTH * 4;
    for (let f = 0; f < total * 3; f += 3) {
      if (f % (PIECE * 3) === 0 && f && !grown) yield;
      const r = regions[found[f]], i = found[f + 1], o = base + fill[found[f + 2]]++ * 8, W = r.W, tint = this.tints[W[i + 6] & 255];
      D[o] = r.S[i] * 0.02 + r.cx - origin[0]; D[o + 1] = W[i + 2] * 0.01; D[o + 2] = r.S[i + 1] * 0.02 + r.cz - origin[2]; D[o + 3] = W[i + 4] * (Math.PI / 32768);
      D[o + 4] = (W[i + 5] & 255 ^ 128) + 256 * (W[i + 5] >> 8 ^ 128); D[o + 5] = (W[i + 7] & 255) / 128; D[o + 6] = tint; D[o + 7] = (W[i + 6] >> 8) + 256 * (W[i + 7] >> 8) + (kinds[W[i + 3] & 255].signal ? 65536 * (this.g.traffic?.signalCode(D[o] + origin[0], D[o + 2] + origin[2], kinds[W[i + 3] & 255].name) ?? 0) : 0);
    }
    // table of draws: first copy, row of the palette, unit; then the lists for the views
    this.table = [];
    const put = (kind, level, from, n) => { const k = kinds[kind], l = k.levels[level]; if (!n || !l[1]) return; D.set([from, k.row, k.unit, 0], this.table.length * 4); this.table.push([l[1], l[0] * 4, n]); };
    // rule(kind, distance class) tells the level of detail, or -1 for nothing -> for each group [first draw, draws]
    const lists = (rule) => Array.from({ length: GROUPS }, (_, s) => { const first = this.table.length; for (let k = 0; k < K; k++) for (let b = 0; b < 3; b++) { const l = rule(kinds[k], b), c = (k * 3 + b) * GROUPS + s; if (l >= 0) put(k, l, start[c], counts[c]); } return [first, this.table.length - first]; });
    this.groups = lists((k, b) => b); this.shadow = [lists((k, b) => (b === 0 ? 1 : -1)), lists((k, b) => (b < 2 ? Math.max(b, 1) : -1)), lists((k) => (k.size > 3 ? 2 : -1)), null];
    this.centre = [...p]; this.origin = origin; Object.assign(this, { low, high, wide }); this.calls = [0, 1, 2].map((i) => Int32Array.from(this.table, (r) => r[i]));      // indices, first byte, copies
    if (this.table.length > HEAD * WIDTH) throw new Error('props: too many draws');
    const { gpu } = this.g, gl = gpu.gl, rows = HEAD + Math.ceil(total * 2 / WIDTH); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, rows, gl.RGBA, gl.FLOAT, D.subarray(0, rows * WIDTH * 4)); this.total = total;
  }

  // Groups that a view can see, neighbours joined: [[first draw, draws], ...]
  seen(view, groups) {
    const out = [], c = this.centre, o = view.origin, x = c[0] - o[0], z = c[2] - o[2]; let last = null;
    for (let s = 0; s < GROUPS; s++) {
      const [first, n] = groups[s]; if (!n) continue;
      if (s && !this.inView(view, s, x, c[1] - o[1], z)) { last = null; continue; }
      if (last) last[1] += n; else out.push(last = [first, n]);
    }
    return out;
  }
  // x, y, z: the place where the groups were made, minus the origin of the view
  inView(view, s, x, y, z) {
    const ring = Math.floor((s - 1) / SECTORS), a = RIM[(s - 1) % SECTORS], b = RIM[(s - 1) % SECTORS + 1], inner = RINGS[ring], outer = RINGS[ring + 1] / Math.cos(Math.PI / SECTORS), low = y + this.low[s], high = y + this.high[s], wide = this.wide[s];      // outer: the corners reach round the arc
    for (const p of view.planes) {
      const u0 = p[0] * a[0] + p[2] * a[1], u1 = p[0] * b[0] + p[2] * b[1];
      if (p[0] * x + p[2] * z + p[3] + Math.max(p[1] * low, p[1] * high) + Math.max(u0 * inner, u0 * outer, u1 * inner, u1 * outer) < -wide) return false;
    }
    if (!view.hidden) return true;
    const o = view.origin, xs = [a[0] * inner, a[0] * outer, b[0] * inner, b[0] * outer], zs = [a[1] * inner, a[1] * outer, b[1] * inner, b[1] * outer];
    return !view.hidden(o[0] + x + Math.min(...xs) - wide, o[1] + low - wide, o[2] + z + Math.min(...zs) - wide, o[0] + x + Math.max(...xs) + wide, o[1] + high + wide, o[2] + z + Math.max(...zs) + wide);
  }

  draw(g, view) {
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow'; if (view.kind === 'probe' || !this.groups) return;
    const groups = shadow ? this.shadow[view.cascade] : this.groups, lists = groups ? this.seen(view, groups) : [], [size, from, copies] = this.calls; if (!lists.length) return;
    const u = gpu.use(shadow ? this.prog.depth : this.prog.full);
    if (u.tPalette) { gpu.bind(UNITS.palette, g.models.palette); gl.uniform1i(u.tPalette, UNITS.palette); }
    gpu.bind(UNITS.inst, this.tex); gl.uniform1i(u.tInst, UNITS.inst); gl.uniform3f(u.uOrigin, this.origin[0] - view.origin[0], -view.origin[1], this.origin[2] - view.origin[2]); gl.bindVertexArray(this.vao);
    for (const [first, n] of lists) {
      if (this.multi) { gl.uniform1i(u.uDraw, first); this.multi.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, size, first, gl.UNSIGNED_INT, from, first, copies, first, n); gpu.stats.draws++; }
      else for (let i = first; i < first + n; i++) { gl.uniform1i(u.uDraw, i); gl.drawElementsInstanced(gl.TRIANGLES, size[i], gl.UNSIGNED_INT, from[i], copies[i]); gpu.stats.draws++; }
      for (let i = first; i < first + n; i++) gpu.stats.tris += size[i] * copies[i] / 3;
    }
    gl.bindVertexArray(null);
  }

  // Things near the player as triangles of the collision world, and the edges one can slide along; made anew every 20 m, or 5 m up or down.
  collide(g) {
    if (!g.solid) return;
    const p = g.player?.pos ?? g.cam.pos, was = this.solid, d = was ? hyp(p[0] - was[0], p[2] - was[1]) : 1e9;
    if (d > SOLID / 3 || was[2] !== this.regions.size || Math.abs(p[1] - was[3]) > LAYER / 3) { this.solid = [p[0], p[2], this.regions.size, p[1]]; this.building = this.build(g, p[0], p[1], p[2]); }
    if (this.building && work(this.building, g.tool || d > LEAP ? Infinity : MS)) this.building = null;
  }
  * build(g, px, py, pz) {                                         // in pieces: until its end the old things stay solid, which reach 40 m farther than he has come
    const list = [], edges = []; let corners = 0, done = 0;
    this.around(px, pz, SOLID, (c) => { if (c.y > py + LAYER || c.y + c.kind.size * c.scale < py - LAYER) return; list.push(c); corners += c.kind.solid?.i.length ?? 0; });          // on the street the things on the roofs do not count, and the other way round
    const out = new Float32Array(corners * 3), surf = new Uint16Array(corners / 3); let o = 0, f = 0; yield;
    for (const c of list) {
      const cy = Math.cos(c.yaw), sy = Math.sin(c.yaw), at = (q) => [(q[0] * cy + q[2] * sy) * c.scale + c.x, q[1] * c.scale + c.y, (-q[0] * sy + q[2] * cy) * c.scale + c.z];
      for (const [a, b, kind] of c.kind.edges) edges.push({ a: at(a), b: at(b), kind });
      const s = c.kind.solid, e = c.kind.unit * c.scale; if (!s) continue;
      for (let n = 0; n < s.i.length; n++, o += 3) { const a = s.i[n] * 3, x = s.v[a] * e, y = s.v[a + 1] * e, z = s.v[a + 2] * e; out[o] = x * cy + z * sy + c.x; out[o + 1] = y + c.y; out[o + 2] = -x * sy + z * cy + c.z; }                         // the small tilt is left out
      for (let n = 0; n < s.i.length; n += 3) surf[f++] = SURF.prop + c.number;
      done += s.i.length; if (done > PIECE) { done = 0; yield; }
    }
    const chunk = corners ? yield* Chunk.slices(out, surf, true) : null; yield;
    if (chunk) g.solid.world.add('props', chunk); else g.solid.world.remove('props');
    if (g.edges) { g.edges.remove('props'); if (edges.length) g.edges.add('props', edges); }
  }

  // Calls f({kind, number, variant, x, y, z, yaw, scale}) for everything within r metres of a place.
  around(x, z, r, f) {
    for (const g of this.regions.values()) for (let t = 0; t < 16; t++) {
      const [first, n] = g.tiles[t], tx = g.rx * REGION + (t % 4 + 0.5) * TILE, tz = -(g.rn * REGION + (Math.floor(t / 4) + 0.5) * TILE); if (!n || Math.max(Math.abs(tx - x), Math.abs(tz - z)) - TILE / 2 > r) continue;
      for (let i = first * WORDS, end = i + n * WORDS; i < end; i += WORDS) {
        const px = g.S[i] * 0.02 + g.cx, pz = g.S[i + 1] * 0.02 + g.cz; if ((px - x) ** 2 + (pz - z) ** 2 > r * r) continue;
        const number = g.W[i + 3] & 255; f({ kind: this.kinds[number], number, variant: g.W[i + 3] >> 8, x: px, y: g.W[i + 2] * 0.01, z: pz, yaw: g.W[i + 4] * (Math.PI / 32768), scale: (g.W[i + 7] & 255) / 128 });
      }
    }
  }
}
