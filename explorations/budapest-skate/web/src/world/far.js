// The distance: everything outside the regions that are loaded in detail.  Made by pipeline/pack_far.py and pack_albedo.py.
//   - buildings as boxes with a roof, 16 bytes each, read from a texture by the vertex shader, one multi-draw for all cells
//   - terrain on a 16 m grid, drawn as square patches of 1024 m with four levels of detail and skirts
//   - hills on the horizon, 60 km x 60 km
// far.bin and ground_first.webp hold what the title shows and come before its picture; rest.bin (the other houses, all heights) and ground.webp follow later (FarRest).
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { load } from '../core/container.js';
import { getFile } from '../core/net.js';
import { hyp } from '../core/math.js';
import { seen } from '../render/hidden.js';
import { WATER } from '../render/water.js';
import { DATA } from './city.js';
import { Compressor, UNSHORE } from '../core/compress.js';
import { ROOF_AFAR } from './shaders.js';
import { LAWN } from './grass_shaders.js';
import { BOXES_FROM } from '../render/shadows.js';

const REGION = 1024, WIDTH = 2048;                                 // texels in a row of the box texture
const CORNERS = 30;                                                // of one box: the two walls that look towards the eye, two gables, two slopes.  The other two walls would only be thrown away as back faces
export const PIXELS = 520;                                         // boxes smaller than distance / PIXELS are left out (the reflection probe has far fewer pixels)
const SHADOW_BOX = 6;                                              // metres: smaller ones throw no shadow worth a texel of 1.8 m
export const LODS = [[1700, 64], [3000, 32], [6500, 16], [1e9, 8]];       // up to this distance: squares per side of a patch
const SINK = '1.5';                                                // metres by which this ground lies below the detailed one in the shadow maps, so that it does not shade it where the grid of 16 m is too coarse
// The reflection probe is a picture of 64 to 128 pixels for 90 degrees: boxes are left out from PROBE_BOX times the size on, patches are PROBE_LAND levels coarser, of the hills it sees every PROBE_HILL-th corner.
const PROBE_BOX = 10, PROBE_LAND = 2, PROBE_HILL = 4, HILL_BLOCK = 32;              // HILL_BLOCK: squares per side of a part of the hills that is drawn or left out as a whole
const LAYERS = { low: 40, medium: 64, high: 96, ultra: 128 }, SHARP = 4200;       // ground pictures of 4 m per pixel within this distance
const FIRST_PICTURE = 2;                                           // heights for one texel of ground_first.webp, in each direction
const SIDE = 256, SHARP_LEVELS = 9;                                // texels per side of such a picture, with all smaller sizes

const BOX_VS = `${COMMON}
uniform highp usampler2D tBox; uniform vec3 uCorner;               // corner of the box grid minus the origin of the view (y: minus its height)
uniform vec3 uEye;                                                 // x and z of the eye minus the origin of the view, 1; in a shadow map the direction to the sun, 0
#ifndef DEPTH_ONLY
out vec3 vN; out vec2 vUv; flat out vec3 vWall, vRoof; flat out ivec4 vInfo; out float vUp;
#endif
// for each corner: along (+-1), across (+-1, 0 for the ridge), level (0 foot, 1 eave, 2 ridge), face
const int C[${CORNERS}] = int[${CORNERS}](${boxCorners().join(',')});
vec3 rgb565(uint c) { return toLinear(vec3(float(c >> 11), float((c >> 5) & 63u) * 0.5, float(c & 31u)) / 31.0); }
void main() {
  int id = gl_VertexID / ${CORNERS}, c = C[gl_VertexID - id * ${CORNERS}], level = (c >> 4) & 3, face = c >> 6;
  uvec4 b = texelFetch(tBox, ivec2(id % ${WIDTH}, id / ${WIDTH}), 0);
  float along = float(c & 3) - 1.0, across = float((c >> 2) & 3) - 1.0, a = float(b.y & 255u) * 0.5, w = float((b.y >> 8) & 255u) * 0.5, dir = float((b.y >> 16) & 255u) * PI / 256.0, wall = float(b.y >> 24) * 0.5;
  float base = float(b.z & 65535u) * 0.1, roof = float((b.z >> 16) & 255u) * 0.25; int kind = int(b.z >> 24) & 3;
  vec2 d = vec2(cos(dir), -sin(dir)), s = vec2(-sin(dir), -cos(dir)), mid = vec2(float(b.x & 65535u), float(b.x >> 16)) * 0.5, eye = uEye.xy - uEye.z * (mid + uCorner.xz);       // along and across in x, z
  if (face == 0 && dot(eye, s) > 0.0 || face == 2 && dot(eye, d) < 0.0) { along = -along; across = -across; face++; }         // of two opposite walls the one that can be seen
  if (level == 2 && kind == 2) along *= max(0.0, 1.0 - w / a);
  float h = level == 0 ? 0.0 : level == 1 ? wall : wall + roof;
  vec3 p = vec3(mid.x, base + h, mid.y); p.xz += d * (along * a) + s * (across * w);
  gl_Position = vVP * vec4(p + uCorner, 1.0);
#ifndef DEPTH_ONLY
  // normals: the walls look along +-s, +-d; the slopes lean outwards; a hip has a sloping end
  vec2 q = face == 0 ? -s : face == 1 ? s : face == 2 || face == 4 ? d : face == 3 || face == 5 ? -d : face == 6 ? -s : s; float up = 0.0;
  if (face >= 6) up = w / max(roof, 0.01); else if (face >= 4 && kind == 2) up = min(a, w) / max(roof, 0.01);
  vN = normalize(vec3(q.x, up, q.y)); if (face >= 6 && roof < 0.1) vN = vec3(0, 1, 0);
  vUv = vec2(face < 2 ? along * a : across * w, h); vUp = h; vWall = rgb565(b.w & 65535u); vRoof = rgb565(b.w >> 16);
  vInfo = ivec4(id, face >= 6 || face >= 4 && kind == 2 ? 1 : 0, int(b.z >> 26) & 63, int(wall * 2.0));
#endif
}`;

function boxCorners() {
  const f = [], q = (face, a, b, c, d) => { for (const p of d ? [a, b, c, a, c, d] : [a, b, c]) f.push((p[0] + 1) | (p[1] + 1) << 2 | p[2] << 4 | face << 6); };
  q(0, [-1, -1, 0], [1, -1, 0], [1, -1, 1], [-1, -1, 1]); q(2, [1, -1, 0], [1, 1, 0], [1, 1, 1], [1, -1, 1]);                    // the shader turns them round into faces 1 and 3
  q(4, [1, -1, 1], [1, 1, 1], [1, 0, 2]); q(5, [-1, 1, 1], [-1, -1, 1], [-1, 0, 2]); q(6, [-1, -1, 1], [1, -1, 1], [1, 0, 2], [-1, 0, 2]); q(7, [1, 1, 1], [-1, 1, 1], [-1, 0, 2], [1, 0, 2]);
  return f;
}

const BOX_FS = `${COMMON}${GBUFFER_OUT}${ROOF_AFAR}
in vec3 vN; in vec2 vUv; flat in vec3 vWall, vRoof; flat in ivec4 vInfo; in float vUp;
void main() {
  Surface s = surface(); s.normal = normalize(vN); s.rough = 0.85;
  if (vInfo.y == 1) { s.albedo = roofAfar(vRoof) * (0.85 + 0.3 * vnoise(vUv * 0.5)); s.sky = 1.0; }
  else {
    float wall = float(vInfo.w) * 0.5, px = max(fwidth(vUv.x), fwidth(vUv.y));
    vec2 cell = vec2(3.1, 3.5), q = vUv / cell, f = fract(q) - 0.5; float seen = saturate(1.4 - px / 2.0);
    float win = smoothstep(px, -px, abs(f.x) * cell.x - 0.62) * smoothstep(px, -px, abs(f.y) * cell.y - 0.95), share = 0.22;
    win = mix(share, win, seen) * float(vInfo.z & 1) * step(vUv.y, wall - 1.0);
    s.albedo = mix(vWall, vec3(0.035, 0.04, 0.05), win); s.rough = mix(0.85, 0.25, win * seen); s.sky = mix(0.45, 0.95, saturate(vUp / max(wall, 4.0)));
    // lit windows: when many fall into one pixel, groups of them share one random number, so that the city keeps its glitter
    float group = exp2(floor(max(0.0, log2(px / 1.6)))); ivec2 id = ivec2(floor(q / group)); float n = group * group, p = uNight.y * 0.55, r = hashU(uint(vInfo.x) * 7919u + uint(id.x + 512) * 131u + uint(id.y + 64)), k = saturate(p + (step(r, p) - p) / sqrt(n));
    s.glow = mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.84, 0.6), fract(r * 17.0)) * uNight.z * 0.8 * k * win;
  }
  writeSurface(s);
}`;

// Terrain patch: gl_VertexID counts through strips of a grid with one more ring of corners for the skirt.
const LAND_VS = `${COMMON}
uniform highp usampler2D tHeight; uniform highp sampler2D tBase; uniform vec4 uGrid; uniform ivec2 uSize;               // uGrid: x and z of height (0, 0) minus the origin of the view, minus its height, step
layout(location = 0) in ivec4 aPatch;                              // first column and row in the height grid, stride, layer of the sharp picture (-1: none, -2: the city stands here in detail, this is only for the shadow maps)
layout(location = 1) in ivec2 aCorner;                             // 0..n+2 on each side, the outer ring hangs down
uniform int uCount; uniform vec2 uBase;                              // uBase: size of the height grid / size of the picture of the ground, which is rounded up when it is packed
${UNSHORE}
#ifndef DEPTH_ONLY
out vec3 vN; out vec2 vBase, vLocal; flat out int vLayer; out vec3 vWorld;
#endif
float at(ivec2 i) { return float(texelFetch(tHeight, clamp(i, ivec2(0), uSize - 1), 0).r) * 0.1; }
void main() {
  ivec2 g = clamp(aCorner - 1, ivec2(0), ivec2(uCount)); bool skirt = any(notEqual(g, aCorner - 1)); ivec2 i = aPatch.xy + g * aPatch.z; float step = uGrid.w;
  vec2 uv = (vec2(i) + 0.5) / vec2(uSize); float y = at(i), canopy = textureLod(tBase, uv * uBase, 0.0).a;
#ifdef PACKED
  canopy = unshore(canopy);
#endif
  canopy = canopy > 0.01 ? canopy * 24.0 : 0.0; if (aPatch.w == -2) { canopy = 0.0; y -= ${SINK}; }
  vec3 p = vec3(uGrid.x + float(i.x) * step, y + canopy + uGrid.z - (skirt ? 14.0 : 0.0), uGrid.y - float(i.y) * step);
  gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  int d = aPatch.z; vN = normalize(vec3(at(i - ivec2(d, 0)) - at(i + ivec2(d, 0)), 2.0 * step * float(d), at(i + ivec2(0, d)) - at(i - ivec2(0, d))));
  vBase = uv * uBase; vLocal = vec2(g) / float(uCount); vLayer = aPatch.w; vWorld = p + vOrigin.xyz;
#endif
}`;

const GROUND_LOOK = `${WATER}${LAWN}
uniform highp sampler2D tBase; uniform highp sampler2DArray tSharp;
// rgb: colour (sRGB), a: 0 = open water, 1/255 = no trees, above: height of the canopy / 24 m
void ground(inout Surface s, vec4 c, vec2 p) {
  vec3 a = toLinear(c.rgb); float tree = smoothstep(0.02, 0.10, c.a);
  if (c.a < 0.002) { water(s, p, length(fwidth(p))); return; }
  // crowns: bumps of about 8 m, and the colour of the season
  vec2 e = vec2(1.2, 0.0); float h = vnoise(p * 0.14), hx = vnoise((p + e.xy) * 0.14), hz = vnoise((p + e.yx) * 0.14), r = vnoise(p * 0.05 + 9.0);
  vec3 leaf = a * (0.7 + 0.6 * h), fall = mix(vec3(0.20, 0.10, 0.025), vec3(0.16, 0.055, 0.02), r), bare = vec3(0.085, 0.072, 0.058) * (0.7 + 0.6 * h);
  leaf = mix(leaf, fall * (0.7 + 0.6 * h), uSeason.y * 0.8); a = mix(a, mix(bare, leaf, uSeason.x), tree);
  a = mix(a, lawnAt(a, 0.2 + 0.6 * vnoise(p * 0.045)).rgb, (1.0 - tree) * smoothstep(1.03, 1.12, a.g / a.r));     // grass as in the near ground
  s.albedo = a; s.rough = mix(0.92, 1.0, smoothstep(1.03, 1.12, a.g / a.r)); s.model = tree > 0.5 ? MODEL_FOLIAGE : MODEL_STANDARD; s.normal = normalize(s.normal + tree * vec3(h - hx, 0.0, h - hz) * 1.6); s.sky = mix(0.92, 0.75, tree);
}`;

const LAND_FS = `${COMMON}${GBUFFER_OUT}${GROUND_LOOK}${UNSHORE}
in vec3 vN; in vec2 vBase, vLocal; flat in int vLayer; in vec3 vWorld;
void main() {
  Surface s = surface(); s.normal = normalize(vN);
  vec4 c = vLayer >= 0 ? texture(tSharp, vec3(vLocal.x, 1.0 - vLocal.y, float(vLayer))) : texture(tBase, vBase);
#ifdef PACKED
  c.a = unshore(c.a);
#endif
  ground(s, c, vWorld.xz); writeSurface(s);
}`;

const HILL_VS = `${COMMON}
uniform vec3 uOrigin; in vec3 aPos; in vec3 aNormal;
#ifndef DEPTH_ONLY
out vec3 vN, vWorld;
#endif
void main() {
  gl_Position = vVP * vec4(aPos + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vN = aNormal; vWorld = aPos;
#endif
}`;
const HILL_FS = `${COMMON}${GBUFFER_OUT}
in vec3 vN, vWorld;
void main() {                                                      // woods on the slopes and heights, fields and villages below
  Surface s = surface(); s.normal = normalize(vN); vec2 p = vWorld.xz; float slope = 1.0 - s.normal.y, n = vnoise(p / 900.0) * 0.6 + vnoise(p / 260.0) * 0.4;
  float wood = smoothstep(0.42, 0.62, n * 0.7 + smoothstep(150.0, 330.0, vWorld.y) * 0.5 + slope * 6.0);
  vec2 f = p / vec2(420.0, 310.0); vec3 field = mix(vec3(0.10, 0.115, 0.045), vec3(0.19, 0.165, 0.09), hash12(floor(f + vnoise(p / 700.0)))), leaf = vec3(0.035, 0.055, 0.018), fall = vec3(0.14, 0.075, 0.025), bare = vec3(0.075, 0.066, 0.055);
  s.albedo = mix(field, mix(bare, mix(leaf, fall, uSeason.y * 0.8), uSeason.x), wood); s.rough = 0.95; writeSurface(s);
}`;

export class Far {
  name = 'far';

  constructor(g) { this.g = g; this.done = true; this.layerOf = new Map(); this.wanted = 0; }

  init(g) { return this.loaded = this.first(g); }

  async first(g) {
    const { gpu } = g, gl = gpu.gl, { meta, arrays } = await load(DATA + 'far/far.bin');
    this.meta = meta; this.ny = meta.ny; this.nx = meta.nx;
    this.rows = { title: 0, rest: Math.ceil(meta.boxes.title / WIDTH) }; this.cells = new Map();
    this.box = gpu.texture({ format: gl.RGBA32UI, w: WIDTH, h: this.rows.rest + Math.max(1, Math.ceil(meta.boxes.rest / WIDTH)), filter: gl.NEAREST }); this.boxes('title', arrays.box, meta);
    this.heights = firstHeights(meta, arrays); this.height = gpu.texture({ format: gl.R16UI, w: meta.nx, h: meta.ny, filter: gl.NEAREST }); this.putHeights();
    this.base = await this.picture('ground_first', FIRST_PICTURE);
    const n = LAYERS[g.renderer.tier] ?? 64; this.free = Array.from({ length: n }, (_, i) => i);
    if (Compressor.wanted(g)) this.pack = new Compressor(gpu, SIDE);
    this.sharp = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: this.pack ? this.pack.formats.bc7shore : gl.RGBA8, bytes: this.pack ? 1 : 4, w: SIDE, h: SIDE, d: n, levels: SHARP_LEVELS, filter: gl.LINEAR_MIPMAP_LINEAR });
    this.one = gpu.texture({ format: gl.RGBA8, w: SIDE, h: SIDE, levels: SHARP_LEVELS, filter: gl.LINEAR_MIPMAP_LINEAR }); this.oneFb = Array.from({ length: SHARP_LEVELS }, (_, level) => gpu.target([{ tex: this.one, level }])); this.arrived = [];
    const side = REGION / meta.step; this.patches = [];
    for (let j = 0; (j + 1) * side < meta.ny; j++) for (let i = 0; (i + 1) * side < meta.nx; i++) {
      const x = meta.origin[0] + i * REGION, z = -(meta.origin[1] + j * REGION);
      this.patches.push({ key: Math.round(x / REGION) + ',' + Math.round(-z / REGION), col: i * side, row: j * side, box: [x - 40, 0, z - REGION - 40, x + REGION + 40, 0, z + 40], x: x + REGION / 2, z: z - REGION / 2 });
    }
    this.bounds();
    this.grids = LODS.map(([, count]) => this.grid(count)); this.patchData = new Int16Array(this.patches.length * 4);
    this.hills = this.hillMesh(undoSlope(arrays.hills, meta.hills.n), meta.hills);
    const packed = this.pack ? { PACKED: 1 } : {}, p = (name, vs, fs, attribs) => ({ full: gpu.program(name, vs, fs, { attribs, defines: packed }), depth: gpu.program(name + 'Depth', vs, 'void main() {}', { attribs, defines: { ...packed, DEPTH_ONLY: 1 } }) });
    this.prog = { box: p('farBox', BOX_VS, BOX_FS), land: p('farLand', LAND_VS, LAND_FS), hills: p('farHills', HILL_VS, HILL_FS, { aPos: 0, aNormal: 1 }) };
    this.empty = gl.createVertexArray();
  }

  ready() { this.base = this.packed(this.base); }                  // the programs of the compressor are ready only now
  packed(base) { return this.pack ? Object.assign(Compressor.whole(this.g.gpu, 'bc7shore', base), { step: base.step }) : base; }

  putHeights() { const { gl } = this.g.gpu, { nx, ny } = this; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.height.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, nx, ny, gl.RED_INTEGER, gl.UNSIGNED_SHORT, this.heights); }

  bounds() {                                                       // of the patches for culling, from the lowest and highest terrain in them
    const side = REGION / this.meta.step, H = this.heights;
    for (const { key, row, col, box } of this.patches) {
      let lo = 65535, hi = 0; for (let v = row; v <= row + side; v += 2) for (let u = col; u <= col + side; u += 2) { const h = H[v * this.nx + u]; if (h < lo) lo = h; if (h > hi) hi = h; }
      box[1] = lo * 0.1 - 16; box[4] = hi * 0.1 + (this.cells.has(key) ? 130 : 26);
    }
  }

  boxes(part, a, { cells, beyond }) {                              // into the texture, from the row where this part begins
    const { gpu } = this.g, gl = gpu.gl, n = this.meta.boxes[part], rows = Math.ceil(n / WIDTH); if (a.length !== n * 8) throw new Error(`far/${part}: ${a.length / 8} boxes, expected ${n}`); if (!n) return;
    const box = new Uint32Array(rows * WIDTH * 4); box.set(new Uint32Array(a.buffer, a.byteOffset, a.length / 2));
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.box.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, this.rows[part], WIDTH, rows, gl.RGBA_INTEGER, gl.UNSIGNED_INT, box);
    // beyond: houses outside the districts; the files of the regions do not have them, so they stay when the region is there in detail
    for (const [list, always] of [[cells, false], [beyond, true]]) for (const [rx, rn, first, ...count] of list) { const key = rx + ',' + rn; if (!this.cells.has(key)) this.cells.set(key, []); this.cells.get(key).push({ first: this.rows[part] * WIDTH + first, count, always }); }
  }

  async rest() {                                                   // called after the first picture (FarRest)
    const [{ meta, arrays }] = await Promise.all([load(DATA + 'far/rest.bin'), this.loaded]);
    this.boxes('rest', arrays.box, meta); this.heights = undoSlope(arrays.h, this.nx); this.putHeights(); this.bounds(); this.whole = true;
    const base = await this.picture('ground', 1); this.g.gpu.free(this.base); this.base = this.g.isReady ? this.packed(base) : base;
  }

  async picture(name, step) {                                      // of the ground: one texel for `step` heights in each direction
    const { gpu } = this.g, gl = gpu.gl, url = `${DATA}far/${name}.webp`, w = Math.ceil(this.nx / step), h = Math.ceil(this.ny / step);
    const b = await createImageBitmap(await getFile(url, (r) => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'flipY' }), t = gpu.texture({ format: gl.RGBA8, w, h, levels: Math.floor(Math.log2(Math.max(w, h))) + 1, filter: gl.LINEAR_MIPMAP_LINEAR });
    if (b.width !== w || b.height !== h) throw new Error(`${url} is ${b.width} x ${b.height}, expected ${w} x ${h}`);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.generateMipmap(gl.TEXTURE_2D); b.close();
    t.step = step; return t;
  }

  grid(count) {                                                    // corners -1..count+1 on both sides, as triangles
    const { gpu } = this.g, gl = gpu.gl, n = count + 3, v = new Int16Array(n * n * 2), ix = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { v[(j * n + i) * 2] = i; v[(j * n + i) * 2 + 1] = j; }
    for (let j = 0; j + 1 < n; j++) for (let i = 0; i + 1 < n; i++) { const a = j * n + i; if ((i === 0 || i === n - 2) && (j === 0 || j === n - 2)) continue; ix.push(a, a + 1, a + n + 1, a, a + n + 1, a + n); }
    const vb = gpu.buffer(v), ib = gpu.buffer(new Uint16Array(ix), gl.ELEMENT_ARRAY_BUFFER), inst = gpu.buffer(this.patches.length * 8, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    return { count, n: ix.length, inst, vao: gpu.vao([{ loc: 0, size: 4, type: gl.SHORT, integer: true, stride: 8, divisor: 1, buffer: inst }, { loc: 1, size: 2, type: gl.SHORT, integer: true, stride: 4, buffer: vb }], ib) };
  }

  hillMesh(h, { n, step }) {                                       // everything outside the terrain grid
    const { gpu } = this.g, gl = gpu.gl, m = this.meta, v = new Float32Array(n * n * 6), ix = [], half = (n - 1) / 2 * step, at = (i, j) => h[Math.min(n - 1, Math.max(0, j)) * n + Math.min(n - 1, Math.max(0, i))] * 0.1;
    const x0 = m.origin[0], x1 = x0 + (m.nx - 1) * m.step, z1 = -m.origin[1], z0 = z1 - (m.ny - 1) * m.step, X = (i) => -half + i * step, Z = (j) => half - j * step;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = X(i), z = Z(j), inside = x > x0 && x < x1 && z > z0 && z < z1; let nx = at(i - 1, j) - at(i + 1, j), nz = at(i, j + 1) - at(i, j - 1); const l = hyp(nx, 2 * step, nz);
      v.set([x, at(i, j) - (inside ? 25 : 0), z, nx / l, 2 * step / l, nz / l], (j * n + i) * 6);                       // the rim lies under the terrain grid
    }
    const parts = (every) => {                                     // squares of `every` steps, in blocks -> [{first, count, box}]
      const S = 1.5 * step, out = [];
      for (let bj = 0; bj + 1 < n; bj += HILL_BLOCK) for (let bi = 0; bi + 1 < n; bi += HILL_BLOCK) {
        const first = ix.length; let lo = 1e9, hi = -1e9;
        for (let j = bj; j < bj + HILL_BLOCK && j + every < n; j += every) for (let i = bi; i < bi + HILL_BLOCK && i + every < n; i += every) {
          const x = X(i), z = Z(j), d = every * step; if (x > x0 + S && x + d < x1 - S && z - d > z0 + S && z < z1 - S) continue;
          const a = j * n + i, b = a + every, c = a + every * n, e = c + every; ix.push(a, b, e, a, e, c); for (const k of [a, b, c, e]) { lo = Math.min(lo, v[k * 6 + 1]); hi = Math.max(hi, v[k * 6 + 1]); }
        }
        if (ix.length > first) out.push({ first: first * 4, count: ix.length - first, box: [X(bi), lo, Z(Math.min(n - 1, bj + HILL_BLOCK)), X(Math.min(n - 1, bi + HILL_BLOCK)), hi, Z(bj)] });
      }
      return out;
    };
    const fine = parts(1), coarse = parts(PROBE_HILL), vb = gpu.buffer(v), ib = gpu.buffer(new Uint32Array(ix), gl.ELEMENT_ARRAY_BUFFER);
    return { fine, coarse, vao: gpu.vao([{ loc: 0, size: 3, type: gl.FLOAT, stride: 24, buffer: vb }, { loc: 1, size: 3, type: gl.FLOAT, stride: 24, offset: 12, buffer: vb }], ib) };
  }

  // Height of the coarse terrain: for the camera and for things where no detailed region is loaded.
  heightAt(x, z) {
    const m = this.meta; if (!m) return undefined;
    const u = (x - m.origin[0]) / m.step, v = (-z - m.origin[1]) / m.step, i = Math.floor(u), j = Math.floor(v); if (i < 0 || j < 0 || i + 1 >= m.nx || j + 1 >= m.ny) return undefined;
    const H = this.heights, a = j * m.nx + i, fu = u - i, fv = v - j; return ((H[a] * (1 - fu) + H[a + 1] * fu) * (1 - fv) + (H[a + m.nx] * (1 - fu) + H[a + m.nx + 1] * fu) * fv) * 0.1;
  }

  detailed(key) { return this.g.city?.regions.get(key)?.state === 'ready'; }

  update(g) {                                                      // sharp ground pictures for the patches nearby
    this.sharpKeys ??= new Set(g.city.index.regions.map((r) => r.rx + ',' + r.rn));
    const p = g.cam.pos; let near = null, best = 1e9;
    for (const q of this.patches) {
      q.dist = hyp(Math.max(0, Math.abs(p[0] - q.x) - REGION / 2), Math.max(0, Math.abs(p[2] - q.z) - REGION / 2));
      if (!this.sharpKeys.has(q.key)) continue;
      const have = this.layerOf.get(q.key);
      if (have !== undefined && q.dist > SHARP * 1.25) { this.layerOf.delete(q.key); if (have >= 0) this.free.push(have); }
      if (have === undefined && q.dist < SHARP && !this.detailed(q.key) && q.dist < best) { best = q.dist; near = q; }
    }
    if (near && this.wanted < 3 && this.free.length) this.fetch(near);
    if (this.arrived.length) this.put(...this.arrived.shift());
    this.done = !this.wanted && !this.arrived.length && (!near || !this.free.length);
  }

  async fetch(q) {
    const layer = this.free.pop(); this.layerOf.set(q.key, -1); this.wanted++;
    const url = `${DATA}far/g_${q.key.replace(',', '_')}.webp`, b = await createImageBitmap(await getFile(url, (r) => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    this.wanted--; this.arrived.push([q, layer, b]);
  }

  put(q, layer, b) {                                               // one picture in a frame: its smaller sizes are made alone, not those of the whole array
    const { gpu } = this.g, gl = gpu.gl, S = this.sharp;
    if (!this.layerOf.has(q.key)) { this.free.push(layer); b.close(); return; }                                          // flown past in the meantime
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.one.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, SIDE, SIDE, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); gl.generateMipmap(gl.TEXTURE_2D);
    if (this.pack) this.pack.layer('bc7shore', this.one, S, layer);
    else { gl.bindTexture(S.target, S.t); for (let l = 0; l < S.levels; l++) { gl.bindFramebuffer(gl.FRAMEBUFFER, this.oneFb[l]); gl.copyTexSubImage3D(S.target, l, 0, 0, layer, 0, 0, SIDE >> l, SIDE >> l); } }
    this.layerOf.set(q.key, layer);
  }

  draw(g, view) {
    const shadow = view.kind === 'shadow', probe = view.kind === 'probe', fine = shadow && view.cascade < BOXES_FROM;                             // fine shadow maps get only the houses that have nothing better
    const { gpu } = g, gl = gpu.gl, o = view.origin, m = this.meta, which = shadow ? 'depth' : 'full', e = view.eye;
    const inside = (b) => seen(view, b);
    const near = this.patches.filter((q) => inside(q.box)), whole = (q) => !fine && (shadow || !this.detailed(q.key)), shown = near.filter(whole);         // the coarse shadow maps have no other houses
    // buildings
    const first = [], count = []; let total = 0;
    for (const q of near) {
      const c = this.cells.get(q.key), all = whole(q); if (!c) continue;
      const need = fine ? 0 : shadow ? Math.max(SHADOW_BOX, q.dist / PIXELS * 2) : q.dist / PIXELS * (probe ? PROBE_BOX : 1); let k = 0; while (k < m.sizes.length - 1 && m.sizes[k] > need) k++;                                  // the classes up to k are large enough to be seen
      for (const part of c) { const n = all || part.always ? part.count[k] : 0; if (n) { first.push(part.first * CORNERS); count.push(n * CORNERS); total += n; } }
    }
    if (total) {
      const u = gpu.use(this.prog.box[which]); gpu.bind(0, this.box); gl.uniform1i(u.tBox, 0); gl.uniform3f(u.uCorner, m.corner[0] - o[0], -o[1], m.corner[1] - o[2]);
      const sun = shadow && (view.cascade < 4 ? g.renderer.shadows.casc[view.cascade] : g.renderer.shadows.cityMap).sun; if (sun) gl.uniform3f(u.uEye, sun[0], sun[2], 0); else gl.uniform3f(u.uEye, e[0] - o[0], e[2] - o[2], 1);
      gl.bindVertexArray(this.empty);
      if (gpu.ext.multi) { gpu.ext.multi.multiDrawArraysWEBGL(gl.TRIANGLES, first, 0, count, 0, first.length); gpu.stats.draws++; } else { first.forEach((f, i) => gl.drawArrays(gl.TRIANGLES, f, count[i])); gpu.stats.draws += first.length; }
      gpu.stats.tris += total * CORNERS / 3;
    }
    if (fine) { gl.bindVertexArray(null); return; }
    // terrain
    const u = gpu.use(this.prog.land[which]); gpu.bind(0, this.height); gl.uniform1i(u.tHeight, 0); gpu.bind(1, this.base); gl.uniform1i(u.tBase, 1); gl.uniform2f(u.uBase, m.nx / (this.base.w * this.base.step), m.ny / (this.base.h * this.base.step)); if (u.tSharp) { gpu.bind(2, this.sharp); gl.uniform1i(u.tSharp, 2); }
    gl.uniform4f(u.uGrid, m.origin[0] - o[0], -m.origin[1] - o[2], -o[1], m.step); gl.uniform2i(u.uSize, m.nx, m.ny);
    let from = 0;
    this.grids.forEach((G, l) => {
      if (probe && l < PROBE_LAND) return;                         // these patches fall to the next levels
      const d = this.patchData; let n = 0;
      for (const q of shown) if (q.dist >= from && q.dist < LODS[l][0]) { d[n * 4] = q.col; d[n * 4 + 1] = q.row; d[n * 4 + 2] = REGION / m.step / G.count; d[n * 4 + 3] = this.detailed(q.key) ? -2 : this.layerOf.get(q.key) ?? -1; n++; }
      from = LODS[l][0]; if (!n) return;
      gl.bindBuffer(gl.ARRAY_BUFFER, G.inst.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d, 0, n * 4);
      gl.uniform1i(u.uCount, G.count); gl.bindVertexArray(G.vao); gpu.elements(G.n, gl.UNSIGNED_SHORT, 0, n);
    });
    if (!shadow) {
      const h = gpu.use(this.prog.hills.full); gl.uniform3f(h.uOrigin, -o[0], -o[1], -o[2]); gl.bindVertexArray(this.hills.vao);
      let from = 0, n = 0; const flush = () => { if (n) gpu.elements(n, gl.UNSIGNED_INT, from); n = 0; };
      for (const q of probe ? this.hills.coarse : this.hills.fine) if (inside(q.box)) { if (n && q.first !== from + n * 4) flush(); if (!n) from = q.first; n += q.count; }             // neighbours become one draw
      flush();
    }
    gl.bindVertexArray(null);
  }
}

// What the title does not show: a feature of its own, because it is loaded after the first picture.
export class FarRest {
  static always = true;
  name = 'farRest'; late = 2;
  async init(g) { await g.far?.rest(); }
}

// All heights from those of far.bin: straight between the coarse ones, and exact where the title looks at them from nearby.
export function firstHeights({ nx, ny, coarse: C, patches, step }, arrays) {
  const w = Math.ceil(nx / C), side = REGION / step + 1, coarse = undoSlope(arrays.coarse, w), fine = undoSlope(arrays.fine, side), out = new Uint16Array(nx * ny);
  for (let v = 0, o = 0; v < ny; v++) {
    const a = Math.min(Math.floor(v / C), Math.ceil(ny / C) - 2) * w, fv = (v - a / w * C) / C;
    for (let u = 0; u < nx; u++, o++) { const i = a + Math.min(Math.floor(u / C), w - 2), fu = (u - (i - a) * C) / C; out[o] = Math.round((coarse[i] * (1 - fu) + coarse[i + 1] * fu) * (1 - fv) + (coarse[i + w] * (1 - fu) + coarse[i + w + 1] * fu) * fv); }
  }
  patches.forEach(([col, row], k) => { for (let v = 0; v < side; v++) out.set(fine.subarray((k * side + v) * side, (k * side + v + 1) * side), (row + v) * nx + col); });
  return out;
}

export function undoSlope(a, width) {                                     // see slope() in pipeline/pack_far.py
  const out = new Uint16Array(a.length);
  for (let i = 0; i < a.length; i++) out[i] = i % width ? out[i - 1] + a[i] : a[i];
  return out;
}
