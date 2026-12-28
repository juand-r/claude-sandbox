// Packs textures on the graphics chip into blocks of 4 x 4 texels: a quarter of the memory for four channels, a half for two.
// A fragment shader writes one block as four whole numbers; the driver then copies them into the packed texture.  Which format a chip can read differs:
//   bc    BC7 and BC5: desktop computers, and iPads with an M chip
//   etc   ETC2 and EAC: all iPads and phones
// (ASTC 4x4, which most of these know too, was tried with one line through the colours of a block: no better for colours, four times as wrong in the fourth channel.  Numbers: docs/ENGINE.md.)
// The kinds of pictures have the names that they have on a desktop computer: 'bc7' is for textures that the shaders read as light (the source is an sRGB texture), 'bc7raw' for four plain numbers, for example shares of materials,
// 'bc5' packs the first two channels, 'bc5ba' the last two.  'bc7shore' is for the pictures of the far ground (world/far.js), where a fourth channel of 0 means water and 1 of 255 a meadow: a difference that packing would lose.
// Everything but water is lifted by SHORE; the shader takes it back with UNSHORE.
import { FULLSCREEN_VS } from './gl.js';

const SHORE = 0.25;
export const UNSHORE = `float unshore(float a) { return a < 0.02 ? 0.0 : max((a - ${SHORE}) / ${1 - SHORE}, 1.0 / 255.0); }\n`;
const HEAD = `
uniform highp sampler2D tSrc; uniform int uLevel; layout(location = 0) out highp uvec4 block;
vec4 texel(ivec2 p) {
  vec4 c = texelFetch(tSrc, min(p, textureSize(tSrc, uLevel) - 1), uLevel);
#ifdef SHORE
  if (c.a > 0.002) c.a = SHORE + (1.0 - SHORE) * c.a;
#endif
  return c;
}
#ifdef RAW
vec4 srgb(vec4 c) { return c; }
const vec4 WEIGHT = vec4(1.0);
#else
vec4 srgb(vec4 c) { return vec4(mix(12.92 * c.rgb, 1.055 * pow(max(c.rgb, 0.0031), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c.rgb)), c.a); }
const vec4 WEIGHT = vec4(1.0, 1.0, 1.0, 0.5);                      // errors of the fourth channel are seen less
#endif
`;
// The line through the colours c of a block that is right for so many steps between its ends e0 and e1
const LINE = `
void line(vec4 c[16], float steps, out vec4 e0, out vec4 e1) {
  vec4 mean = vec4(0.0), lo = vec4(9.0), hi = vec4(-9.0);
  for (int i = 0; i < 16; i++) { mean += c[i]; lo = min(lo, c[i]); hi = max(hi, c[i]); }
  mean /= 16.0;
  mat4 cov = mat4(0.0); for (int i = 0; i < 16; i++) { vec4 d = (c[i] - mean) * WEIGHT; cov += outerProduct(d, d); }
  vec4 ax = (hi - lo) * WEIGHT + 1e-5; for (int k = 0; k < 6; k++) { ax = cov * ax; ax /= max(max(abs(ax.x), abs(ax.y)), max(max(abs(ax.z), abs(ax.w)), 1e-12)); }
  ax /= max(length(ax), 1e-6);
  float t0 = 1e9, t1 = -1e9; for (int i = 0; i < 16; i++) { float t = dot((c[i] - mean) * WEIGHT, ax); t0 = min(t0, t); t1 = max(t1, t); }
  vec4 dir = ax / WEIGHT; e0 = mean + dir * t0; e1 = mean + dir * t1;
  // one round of least squares with the steps found so far
  vec4 d = (e1 - e0) * WEIGHT; float dd = dot(d, d); if (dd <= 1e-7) return;
  float A = 0.0, B = 0.0, C = 0.0; vec4 X = vec4(0.0), Y = vec4(0.0);
  for (int i = 0; i < 16; i++) { float w = round(clamp(dot((c[i] - e0) * WEIGHT, d) / dd, 0.0, 1.0) * steps) / steps, v = 1.0 - w; A += v * v; B += v * w; C += w * w; X += v * c[i]; Y += w * c[i]; }
  float det = A * C - B * B; if (abs(det) > 1e-3) { e0 = (C * X - B * Y) / det; e1 = (A * Y - B * X) / det; }
}
`;

// Mode 6 of BC7: one line through the colours of the block with 16 steps, 7 bits and a shared lowest bit for each end.
const BC7_FS = `${HEAD}${LINE}
void ends(vec4 e, out uvec4 q, out uint p) {                       // nearest 7 bits and lowest bit
  vec4 v = clamp(e, 0.0, 1.0) * 255.0, a = clamp(round(v * 0.5), 0.0, 127.0), b = clamp(round((v - 1.0) * 0.5), 0.0, 127.0);
  vec4 da = (a * 2.0 - v) * WEIGHT, db = (b * 2.0 + 1.0 - v) * WEIGHT;
  if (dot(da, da) <= dot(db, db)) { q = uvec4(a); p = 0u; } else { q = uvec4(b); p = 1u; }
}
void main() {
  ivec2 o = ivec2(gl_FragCoord.xy) * 4; vec4 c[16], e0, e1; for (int i = 0; i < 16; i++) c[i] = srgb(texel(o + ivec2(i & 3, i >> 2)));
  line(c, 15.0, e0, e1); uvec4 q0, q1; uint p0, p1; ends(e0, q0, p0); ends(e1, q1, p1);
  vec4 f0 = vec4(q0 * 2u + p0) / 255.0, d = (vec4(q1 * 2u + p1) / 255.0 - f0) * WEIGHT; float dd = max(dot(d, d), 1e-9);
  uint idx[16]; for (int i = 0; i < 16; i++) idx[i] = uint(round(clamp(dot((c[i] - f0) * WEIGHT, d) / dd, 0.0, 1.0) * 15.0));
  if (idx[0] > 7u) { uvec4 t = q0; q0 = q1; q1 = t; uint s = p0; p0 = p1; p1 = s; for (int i = 0; i < 16; i++) idx[i] = 15u - idx[i]; }   // the first step has only 3 bits
  block.x = 64u | q0.r << 7 | q1.r << 14 | q0.g << 21 | q1.g << 28;
  block.y = q1.g >> 4 | q0.b << 3 | q1.b << 10 | q0.a << 17 | q1.a << 24 | p0 << 31;
  block.z = p1 | idx[0] << 1; for (int i = 1; i < 8; i++) block.z |= idx[i] << (4 * i);
  block.w = 0u; for (int i = 8; i < 16; i++) block.w |= idx[i] << (4 * (i - 8));
}`;

// Two independent channels, each with its own ends and 8 steps.
const BC5_FS = `${HEAD}
uvec2 channel(float v[16]) {
  float lo = 1.0, hi = 0.0; for (int i = 0; i < 16; i++) { lo = min(lo, v[i]); hi = max(hi, v[i]); }
  uint a = uint(round(hi * 255.0)), b = uint(round(lo * 255.0)); uvec2 r = uvec2(a | b << 8, 0u);
  if (a == b) return r;
  for (int i = 0; i < 16; i++) {
    int k = int(round(clamp((v[i] * 255.0 - float(b)) / float(a - b), 0.0, 1.0) * 7.0)); uint n = k == 7 ? 0u : k == 0 ? 1u : uint(8 - k);
    int at = 16 + 3 * i;
    if (at < 32) { r.x |= n << at; if (at > 29) r.y |= n >> (32 - at); } else r.y |= n << (at - 32);
  }
  return r;
}
void main() {
  ivec2 o = ivec2(gl_FragCoord.xy) * 4; float x[16], y[16];
  for (int i = 0; i < 16; i++) { vec2 v = texel(o + ivec2(i & 3, i >> 2)).CHANNELS; x[i] = v.x; y[i] = v.y; }
  block = uvec4(channel(x), channel(y));
}`;

// EAC: a middle and one of sixteen patterns of eight steps around it, times a factor.  All patterns are tried.
const EAC = `
const int STEP[128] = int[](-3, -6, -9, -15, 2, 5, 8, 14, -3, -7, -10, -13, 2, 6, 9, 12, -2, -5, -8, -13, 1, 4, 7, 12, -2, -4, -6, -13, 1, 3, 5, 12, -3, -6, -8, -12, 2, 5, 7, 11, -3, -7, -9, -11, 2, 6, 8, 10, -4, -7, -8, -11, 3, 6, 7, 10, -3, -5, -8, -11, 2, 4, 7, 10,
  -2, -6, -8, -10, 1, 5, 7, 9, -2, -5, -8, -10, 1, 4, 7, 9, -2, -4, -8, -10, 1, 3, 7, 9, -2, -5, -7, -10, 1, 4, 6, 9, -3, -4, -7, -10, 2, 3, 6, 9, -1, -2, -3, -10, 0, 1, 2, 9, -4, -6, -8, -9, 3, 5, 7, 8, -3, -5, -7, -9, 2, 4, 6, 8);
uint turned(uint v) { return v >> 24 | (v >> 8 & 0xff00u) | (v << 8 & 0xff0000u) | v << 24; }                                         // the format has its first byte on top
uvec2 channel(float v[16], float top, float unit, float half_) {      // top: largest value; unit: of the middle and the steps; half_: added to each value
  float lo = 1e9, hi = -1e9, best = 1e18, base = 0.0, times = 1.0; int row = 0; for (int i = 0; i < 16; i++) { v[i] *= top; lo = min(lo, v[i]); hi = max(hi, v[i]); }
  for (int r = 0; r < 16; r++) for (int k = 0; k < 2; k++) {
    float a = float(STEP[r * 8 + 3]), b = float(STEP[r * 8 + 7]), m = clamp(floor((hi - lo) / (unit * (b - a))) + float(k), 1.0, 15.0), c = clamp(round((0.5 * (lo + hi) - half_) / unit - 0.5 * (a + b) * m), 0.0, 255.0), sum = 0.0;
    for (int i = 0; i < 16; i++) { float near = 1e9; for (int j = 0; j < 8; j++) near = min(near, abs(clamp((c + float(STEP[r * 8 + j]) * m) * unit + half_, 0.0, top) - v[i])); sum += near * near; }
    if (sum < best) { best = sum; base = c; times = m; row = r; }
  }
  uvec2 o = uvec2(uint(base) << 24 | uint(times) << 20 | uint(row) << 16, 0u);
  for (int i = 0; i < 16; i++) {
    int x = i >> 2, y = i & 3; float t = v[y * 4 + x], near = 1e9; uint k = 0u;                    // column by column
    for (int j = 0; j < 8; j++) { float e = abs(clamp((base + float(STEP[row * 8 + j]) * times) * unit + half_, 0.0, top) - t); if (e < near) { near = e; k = uint(j); } }
    int at = 45 - 3 * i; if (at < 32) { o.y |= k << at; if (at > 29) o.x |= k >> (32 - at); } else o.x |= k << (at - 32);
  }
  return uvec2(turned(o.x), turned(o.y));
}
`;
const EAC_FS = `${HEAD}${EAC}
void main() {
  ivec2 o = ivec2(gl_FragCoord.xy) * 4; float x[16], y[16];
  for (int i = 0; i < 16; i++) { vec2 v = texel(o + ivec2(i & 3, i >> 2)).CHANNELS; x[i] = v.x; y[i] = v.y; }
  block = uvec4(channel(x, 2047.0, 8.0, 4.0), channel(y, 2047.0, 8.0, 4.0));
}`;

// ETC2 for the colours, EAC for the fourth channel.  Three of the ways that ETC2 has are tried, and the best one is taken:
// a mean colour for each half of the block, upright or lying, and four steps of brightness around it;
// T: two colours for the whole block, the second one also lighter and darker; H: two colours, each lighter and darker.  These keep the edge between two colours that have nothing in common.
const ETC2_FS = `${HEAD}${EAC}
const vec2 BRIGHT[8] = vec2[](vec2(2, 8), vec2(5, 17), vec2(9, 29), vec2(13, 42), vec2(18, 60), vec2(24, 80), vec2(33, 106), vec2(47, 183));
const float APART[8] = float[](3.0, 6.0, 11.0, 16.0, 23.0, 32.0, 41.0, 64.0);
float off(vec4 c, vec3 to) { vec3 v = c.rgb - clamp(to, 0.0, 255.0); return dot(v, v); }
vec3 farthest(vec4 c[16], vec3 from) { float most = -1.0; vec3 o; for (int i = 0; i < 16; i++) { float d = off(c[i], from); if (d > most) { most = d; o = c[i].rgb; } } return o; }
uint word(uvec3 c) { return c.r << 8 | c.g << 4 | c.b; }
void twoColours(vec4 c[16], inout float best, inout uvec2 w) {     // T and H; the difference of red (T) or green (H) runs out of its range, which tells the chip that it is not the first way
  vec3 mean = vec3(0.0); for (int i = 0; i < 16; i++) mean += c[i].rgb / 16.0;
  vec3 p = farthest(c, mean), q = farthest(c, p);
  for (int round_ = 0; round_ < 2; round_++) {                     // each texel to the nearer colour, then the means of both groups
    vec4 s = vec4(0.0), t = vec4(0.0); for (int i = 0; i < 16; i++) if (off(c[i], p) <= off(c[i], q)) s += vec4(c[i].rgb, 1.0); else t += vec4(c[i].rgb, 1.0);
    p = s.rgb / max(s.w, 1.0); q = t.rgb / max(t.w, 1.0);
  }
  uvec3 a = uvec3(round(p / 17.0)), b = uvec3(round(q / 17.0)); p = vec3(a * 17u); q = vec3(b * 17u);
  int way = -1, row = 0;                                           // 0: T with b lighter and darker, 1: T with a, 2: H
  for (int r = 0; r < 8; r++) {
    float d = APART[r]; vec3 sum = vec3(0.0, 0.0, a == b ? 1e18 : 0.0);
    for (int i = 0; i < 16; i++) { float A = off(c[i], p), B = off(c[i], q), As = min(off(c[i], p + d), off(c[i], p - d)), Bs = min(off(c[i], q + d), off(c[i], q - d)); sum += vec3(min(A, min(B, Bs)), min(B, min(A, As)), min(As, Bs)); }
    for (int k = 0; k < 3; k++) if (sum[k] < best) { best = sum[k]; way = k; row = r; }
  }
  if (way < 0) return;
  if (way == 1 || (way == 2 && (word(a) >= word(b)) != ((row & 1) == 1))) { uvec3 t = a; a = b; b = t; }                              // H keeps the lowest bit of the step in the order of its colours
  p = vec3(a * 17u); q = vec3(b * 17u); uint R = uint(row); float d = APART[row];
  vec3 paint[4]; if (way < 2) { paint[0] = p; paint[1] = q + d; paint[2] = q; paint[3] = q - d; } else { paint[0] = p + d; paint[1] = p - d; paint[2] = q + d; paint[3] = q - d; }
  w.y = 0u; for (int i = 0; i < 16; i++) { float near = 1e18; uint n = 0u; for (int k = 0; k < 4; k++) { float s = off(c[i], paint[k]); if (s < near) { near = s; n = uint(k); } } int at = (i & 3) * 4 + (i >> 2); w.y |= (n & 1u) << at | (n >> 1) << (at + 16); }
  if (way < 2) { uint hi = a.r >> 2, lo = a.r & 3u; w.x = (hi + lo > 3u ? 7u << 29 : 1u << 26) | hi << 27 | lo << 24 | a.g << 20 | a.b << 16 | word(b) << 4 | R >> 1 << 2 | 2u | (R & 1u); return; }
  uint hi = (a.g & 1u) << 1 | a.b >> 3, lo = a.b >> 1 & 3u; int d3 = int(a.g >> 1); if (d3 > 3) d3 -= 8;
  w.x = (int(a.r) + d3 < 0 ? 1u << 31 : 0u) | a.r << 27 | a.g >> 1 << 24 | (hi + lo > 3u ? 7u << 21 : 1u << 18) | hi << 19 | lo << 16 | (a.b & 1u) << 15 | word(b) << 3 | R >> 2 << 2 | 2u | (R >> 1 & 1u);
}
void main() {
  ivec2 o = ivec2(gl_FragCoord.xy) * 4; vec4 c[16]; float a[16]; for (int i = 0; i < 16; i++) { c[i] = srgb(texel(o + ivec2(i & 3, i >> 2))) * 255.0; a[i] = c[i].a / 255.0; }
  float best = 1e18; uvec2 out_ = uvec2(0u);
  for (int lying = 0; lying < 2; lying++) {
    vec3 mean[2]; mean[0] = mean[1] = vec3(0.0); for (int i = 0; i < 16; i++) mean[(lying == 1 ? i >> 3 : i >> 1 & 1)] += c[i].rgb / 8.0;
    ivec3 p = ivec3(round(clamp(mean[0], 0.0, 255.0) / 255.0 * 31.0)), q = ivec3(round(clamp(mean[1], 0.0, 255.0) / 255.0 * 31.0)), d = q - p; bool close = all(greaterThanEqual(d, ivec3(-4))) && all(lessThanEqual(d, ivec3(3)));
    uvec2 w; vec3 base[2];                                         // two colours of 5 bits that differ little, or two of 4 bits
    if (close) { base[0] = vec3(p << 3 | p >> 2); base[1] = vec3(q << 3 | q >> 2); uvec3 P = uvec3(p), D = uvec3(d & 7); w.x = P.r << 27 | D.r << 24 | P.g << 19 | D.g << 16 | P.b << 11 | D.b << 8 | 2u; }
    else { uvec3 P = uvec3(round(clamp(mean[0], 0.0, 255.0) / 17.0)), Q = uvec3(round(clamp(mean[1], 0.0, 255.0) / 17.0)); base[0] = vec3(P * 17u); base[1] = vec3(Q * 17u); w.x = P.r << 28 | Q.r << 24 | P.g << 20 | Q.g << 16 | P.b << 12 | Q.b << 8; }
    w.x |= uint(lying); w.y = 0u; float sum = 0.0;
    for (int h = 0; h < 2; h++) {
      float least = 1e18; uint bits = 0u, row = 0u;
      for (int r = 0; r < 8; r++) {
        float e = 0.0; uint b = 0u;
        for (int i = 0; i < 16; i++) if ((lying == 1 ? i >> 3 : i >> 1 & 1) == h) {
          float near = 1e18; uint n = 0u; for (int k = 0; k < 4; k++) { vec3 v = clamp(base[h] + (k > 1 ? -1.0 : 1.0) * BRIGHT[r][k & 1], 0.0, 255.0) - c[i].rgb; float s = dot(v, v); if (s < near) { near = s; n = uint(k); } }
          int at = (i & 3) * 4 + (i >> 2); e += near; b |= (n & 1u) << at | (n >> 1) << (at + 16);
        }
        if (e < least) { least = e; bits = b; row = uint(r); }
      }
      sum += least; w.y |= bits; w.x |= row << (h == 0 ? 5 : 2);
    }
    if (sum < best) { best = sum; out_ = w; }
  }
  twoColours(c, best, out_);
  block = uvec4(channel(a, 255.0, 1.0, 0.0), turned(out_.x), turned(out_.y));
}`;

// ext: what the browser must offer; formats: four channels read as light, four plain ones, two; four, two: the programs.  All of them take 16 bytes for a block.
export const FAMILIES = {
  bc: { ext: ['bptc', 'rgtc'], formats: [0x8E8D, 0x8E8C, 0x8DBD], four: BC7_FS, two: BC5_FS },
  etc: { ext: ['etc'], formats: [0x9279, 0x9278, 0x9272], four: ETC2_FS, two: EAC_FS },
};
const KINDS = { bc7: [0, 'four', {}], bc7raw: [1, 'four', { RAW: 1 }], bc7shore: [1, 'four', { RAW: 1, SHORE }], bc5: [2, 'two', { RAW: 1, CHANNELS: 'rg' }], bc5ba: [2, 'two', { RAW: 1, CHANNELS: 'ba' }] };

export class Compressor {
  // The family of formats for this chip, or null; chosen once.  ?compress= names one, to see on a desktop computer what an iPad does; 'none' packs nothing.
  static family({ gpu, options }) {
    if (gpu.family !== undefined) return gpu.family;
    const can = Object.keys(FAMILIES).filter((f) => FAMILIES[f].ext.every((e) => gpu.ext[e])), wish = options.compress, name = wish in FAMILIES || wish === 'none' ? wish : can[0];
    if (wish in FAMILIES && !can.includes(wish)) throw new Error(`This chip does not read ${wish}, only: ${can.join(', ')}`);
    gpu.family = name in FAMILIES ? name : null; gpu.packing = gpu.family ?? 'nothing is packed';
    if (gpu.family) { const wrong = test(gpu); if (wrong) { console.error(`Textures stay unpacked, the test of ${gpu.family} failed: ${wrong}`); gpu.packing = `not packed: ${gpu.family} failed, ${wrong}`; gpu.family = null; } }
    return gpu.family;
  }
  static possible(g) { return !!Compressor.family(g); }
  static wanted(g) { return Compressor.possible(g) && (!g.gpu.software || g.options.compress != null); }          // the software renderer reads plain textures faster
  // For parts that pack one picture with whole() later: asks whether to, and has the programs compiled.
  static prepare(g) { const yes = Compressor.wanted(g); if (yes) new Compressor(g.gpu, 4).free(); return yes; }
  // side: largest width of the textures to compress.  The programs are ready after gpu.allReady().
  constructor(gpu, side) {
    const gl = gpu.gl, f = FAMILIES[gpu.family], all = Object.entries(KINDS); this.gpu = gpu;
    this.formats = Object.fromEntries(all.map(([kind, [k]]) => [kind, f.formats[k]]));
    this.prog = Object.fromEntries(all.map(([kind, [, fs, defines]]) => [kind, gpu.programs.get(kind) ?? gpu.program(kind, FULLSCREEN_VS, f[fs], { defines })]));    // shared by all compressors
    const b = Math.ceil(side / 4); this.tex = gpu.texture({ format: gl.RGBA32UI, w: b, h: b, filter: gl.NEAREST }); this.fb = gpu.target([this.tex]);
    this.buffer = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.buffer); gl.bufferData(gl.PIXEL_PACK_BUFFER, b * b * 16, gl.STREAM_COPY); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
  }
  // src: texture with all its mip levels; dst: compressed array of the same size, or smaller by `skip` levels, or one compressed picture (layer undefined), whose sides may be rounded up to a multiple of 4
  layer(kind, src, dst, layer, skip = 0) {
    const { gpu } = this, gl = gpu.gl, u = gpu.use(this.prog[kind]); gl.disable(gl.BLEND); gpu.depthTest(false, false);
    gpu.bind(0, src); gl.uniform1i(u.tSrc, 0);
    for (let l = 0; l < dst.levels; l++) {
      const w = Math.max(1, dst.w >> l), h = Math.max(1, dst.h >> l), bw = Math.ceil(w / 4), bh = Math.ceil(h / 4), bytes = bw * bh * 16;
      gpu.bindTarget(this.fb, bw, bh); gl.uniform1i(u.uLevel, l + skip); gpu.fullscreen();
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.buffer); gl.readPixels(0, 0, bw, bh, gl.RGBA_INTEGER, gl.UNSIGNED_INT, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(dst.target, dst.t); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, this.buffer);
      if (layer === undefined) gl.compressedTexSubImage2D(dst.target, l, 0, 0, w, h, this.formats[kind], bytes, 0); else gl.compressedTexSubImage3D(dst.target, l, 0, 0, layer, w, h, 1, this.formats[kind], bytes, 0);
      gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); gl.activeTexture(gl.TEXTURE0);
    }
  }
  // One picture for good: takes the plain texture and gives back a compressed one.
  static whole(gpu, kind, src, { aniso } = {}) {
    const up = (v) => Math.ceil(v / 4) * 4, w = up(src.w), h = up(src.h), pack = new Compressor(gpu, Math.max(w, h)), gl = gpu.gl;
    const dst = gpu.texture({ format: pack.formats[kind], bytes: 1, w, h, levels: src.levels, filter: src.levels > 1 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, aniso }); pack.layer(kind, src, dst); pack.free(); gpu.free(src); return dst;
  }
  free() { const { gl } = this.gpu; gl.deleteBuffer(this.buffer); gl.deleteFramebuffer(this.fb); this.gpu.free(this.tex); }
}

// Packs a small picture, half of it soft and half with a hard edge, in the ways that the game needs, two layers of an array with smaller pictures below, and reads it back through a shader.  Returns what is wrong, or nothing.
const SIDE = 16, OFF = 20;                                         // texels; steps of 255 by which a texel of this picture may differ
const LOOK_FS = 'uniform highp sampler2DArray tWhat; uniform int uLayer, uLevel; layout(location = 0) out vec4 o; void main() { o = texelFetch(tWhat, ivec3(gl_FragCoord.xy, uLayer), uLevel); }';
function test(gpu) {
  const gl = gpu.gl, made = [], tex = (o) => { const t = gpu.texture({ w: SIDE, h: SIDE, filter: gl.NEAREST, ...o }); made.push(t); return t; }, pack = new Compressor(gpu, SIDE), look = gpu.program('packTest', FULLSCREEN_VS, LOOK_FS); while (gl.getError());
  const px = new Uint8Array(SIDE * SIDE * 4).map((_, i) => { const x = (i >> 2) % SIDE, y = (i >> 2) / SIDE | 0, t = (x * 3 + y * 5) / 120; return (y < SIDE / 2 ? [40 + 170 * t, 110 + 120 * t, 20 + 150 * t, 240 - 180 * t] : x < 6 ? [255, 0, 0, 255] : [0, 51, 255, 51])[i & 3]; }), back = tex({ format: gl.RGBA8 }), fb = gpu.target([back]); let wrong = null;
  for (const [kind, format, to] of [['bc7raw', gl.RGBA8, [0, 1, 2, 3]], ['bc5', gl.RGBA8, [0, 1]], ['bc5ba', gl.RGBA8, [2, 3]], ['bc7', gl.SRGB8_ALPHA8, null]]) {
    const src = tex({ format, levels: 2, filter: gl.NEAREST_MIPMAP_NEAREST }); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, SIDE, SIDE, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.generateMipmap(gl.TEXTURE_2D);
    const dst = tex({ target: gl.TEXTURE_2D_ARRAY, format: pack.formats[kind], bytes: 1, d: 2, levels: 2, filter: gl.NEAREST_MIPMAP_NEAREST }); for (const k of [0, 1]) pack.layer(kind, src, dst, k);
    for (const [layer, level] of [[1, 0], [0, 1]]) {
      const n = SIDE >> level, got = new Uint8Array(n * n * 4), u = gpu.use(look); gpu.bindTarget(fb, n, n); gpu.bind(0, dst); gl.uniform1i(u.tWhat, 0); gl.uniform1i(u.uLayer, layer); gl.uniform1i(u.uLevel, level); gpu.fullscreen(); gl.readPixels(0, 0, n, n, gl.RGBA, gl.UNSIGNED_BYTE, got);
      const light = (v) => { const c = v / 255; return 255 * (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4); }; let most = 0;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) for (const [j, c] of (to ?? [0, 1, 2, 3]).entries()) {
        const at = (X, Y) => px[(Y * SIDE + X) * 4 + c], s = 1 << level; let want = 0; for (let k = 0; k < s * s; k++) { const v = at(x * s + k % s, y * s + (k / s | 0)); want += (to || c === 3 ? v : light(v)) / (s * s); }
        most = Math.max(most, Math.abs(got[(y * n + x) * 4 + j] - want));
      }
      if (most > OFF) wrong ??= `${kind} is off by ${Math.round(most)} of 255`;
    }
    const error = gl.getError(); if (error) wrong ??= `${kind}: error 0x${error.toString(16)}`;
  }
  gl.activeTexture(gl.TEXTURE0); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb); made.forEach((t) => gpu.free(t)); pack.free(); return wrong;
}
