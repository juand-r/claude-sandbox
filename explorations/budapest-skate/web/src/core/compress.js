// Compresses textures on the graphics chip: BC7 for colours (one quarter of the memory), BC5 for two independent values (one half).
// A fragment shader writes one block of 4 x 4 texels as four whole numbers; the driver then copies them into the compressed texture.
import { FULLSCREEN_VS } from './gl.js';

const HEAD = `
uniform highp sampler2D tSrc; uniform int uLevel; layout(location = 0) out highp uvec4 block;
vec4 texel(ivec2 p) { return texelFetch(tSrc, min(p, textureSize(tSrc, uLevel) - 1), uLevel); }
`;

// Mode 6 of BC7: one line through the colours of the block with 16 steps, 7 bits and a shared lowest bit for each end.
export const BC7_FS = `${HEAD}
vec4 srgb(vec4 c) { return vec4(mix(12.92 * c.rgb, 1.055 * pow(max(c.rgb, 0.0031), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c.rgb)), c.a); }
const vec4 WEIGHT = vec4(1.0, 1.0, 1.0, 0.5);                      // errors of the fourth channel are seen less
void ends(vec4 e, out uvec4 q, out uint p) {                       // nearest 7 bits and lowest bit
  vec4 v = clamp(e, 0.0, 1.0) * 255.0, a = clamp(round(v * 0.5), 0.0, 127.0), b = clamp(round((v - 1.0) * 0.5), 0.0, 127.0);
  vec4 da = (a * 2.0 - v) * WEIGHT, db = (b * 2.0 + 1.0 - v) * WEIGHT;
  if (dot(da, da) <= dot(db, db)) { q = uvec4(a); p = 0u; } else { q = uvec4(b); p = 1u; }
}
void main() {
  ivec2 o = ivec2(gl_FragCoord.xy) * 4; vec4 c[16], mean = vec4(0.0), lo = vec4(9.0), hi = vec4(-9.0);
  for (int i = 0; i < 16; i++) { c[i] = srgb(texel(o + ivec2(i & 3, i >> 2))); mean += c[i]; lo = min(lo, c[i]); hi = max(hi, c[i]); }
  mean /= 16.0;
  mat4 cov = mat4(0.0); for (int i = 0; i < 16; i++) { vec4 d = (c[i] - mean) * WEIGHT; cov += outerProduct(d, d); }
  vec4 ax = (hi - lo) * WEIGHT + 1e-5; for (int k = 0; k < 6; k++) { ax = cov * ax; ax /= max(max(abs(ax.x), abs(ax.y)), max(max(abs(ax.z), abs(ax.w)), 1e-12)); }
  ax /= max(length(ax), 1e-6);
  float t0 = 1e9, t1 = -1e9; for (int i = 0; i < 16; i++) { float t = dot((c[i] - mean) * WEIGHT, ax); t0 = min(t0, t); t1 = max(t1, t); }
  vec4 dir = ax / WEIGHT, e0 = mean + dir * t0, e1 = mean + dir * t1;
  // one round of least squares with the steps found so far
  { vec4 d = (e1 - e0) * WEIGHT; float dd = dot(d, d);
    if (dd > 1e-7) {
      float A = 0.0, B = 0.0, C = 0.0; vec4 X = vec4(0.0), Y = vec4(0.0);
      for (int i = 0; i < 16; i++) { float w = round(clamp(dot((c[i] - e0) * WEIGHT, d) / dd, 0.0, 1.0) * 15.0) / 15.0, v = 1.0 - w; A += v * v; B += v * w; C += w * w; X += v * c[i]; Y += w * c[i]; }
      float det = A * C - B * B; if (abs(det) > 1e-3) { e0 = (C * X - B * Y) / det; e1 = (A * Y - B * X) / det; }
    } }
  uvec4 q0, q1; uint p0, p1; ends(e0, q0, p0); ends(e1, q1, p1);
  vec4 f0 = vec4(q0 * 2u + p0) / 255.0, d = (vec4(q1 * 2u + p1) / 255.0 - f0) * WEIGHT; float dd = max(dot(d, d), 1e-9);
  uint idx[16]; for (int i = 0; i < 16; i++) idx[i] = uint(round(clamp(dot((c[i] - f0) * WEIGHT, d) / dd, 0.0, 1.0) * 15.0));
  if (idx[0] > 7u) { uvec4 t = q0; q0 = q1; q1 = t; uint s = p0; p0 = p1; p1 = s; for (int i = 0; i < 16; i++) idx[i] = 15u - idx[i]; }   // the first step has only 3 bits
  block.x = 64u | q0.r << 7 | q1.r << 14 | q0.g << 21 | q1.g << 28;
  block.y = q1.g >> 4 | q0.b << 3 | q1.b << 10 | q0.a << 17 | q1.a << 24 | p0 << 31;
  block.z = p1 | idx[0] << 1; for (int i = 1; i < 8; i++) block.z |= idx[i] << (4 * i);
  block.w = 0u; for (int i = 8; i < 16; i++) block.w |= idx[i] << (4 * (i - 8));
}`;

// Two independent channels, each with its own ends and 8 steps.
export const BC5_FS = `${HEAD}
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
  for (int i = 0; i < 16; i++) { vec2 v = texel(o + ivec2(i & 3, i >> 2)).rg; x[i] = v.x; y[i] = v.y; }
  block = uvec4(channel(x), channel(y));
}`;

export class Compressor {
  static possible(gpu) { return !!(gpu.ext.bptc && gpu.ext.rgtc); }
  // side: largest width of the textures to compress.  The programs are ready after gpu.allReady().
  constructor(gpu, side) {
    const gl = gpu.gl; this.gpu = gpu;
    this.formats = { bc7: gpu.ext.bptc.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT, bc5: gpu.ext.rgtc.COMPRESSED_RED_GREEN_RGTC2_EXT };
    const program = (name, fs) => gpu.programs.get(name) ?? gpu.program(name, FULLSCREEN_VS, fs); this.prog = { bc7: program('bc7', BC7_FS), bc5: program('bc5', BC5_FS) };   // shared by all compressors
    const b = Math.ceil(side / 4); this.tex = gpu.texture({ format: gl.RGBA32UI, w: b, h: b, filter: gl.NEAREST }); this.fb = gpu.target([this.tex]);
    this.buffer = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.buffer); gl.bufferData(gl.PIXEL_PACK_BUFFER, b * b * 16, gl.STREAM_COPY); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
  }
  // src: texture with all its mip levels; dst: compressed array of the same size
  layer(kind, src, dst, layer) {
    const { gpu } = this, gl = gpu.gl, u = gpu.use(this.prog[kind]); gl.disable(gl.BLEND); gpu.depthTest(false, false);
    gpu.bind(0, src); gl.uniform1i(u.tSrc, 0);
    for (let l = 0; l < dst.levels; l++) {
      const w = Math.max(1, dst.w >> l), h = Math.max(1, dst.h >> l), bw = Math.ceil(w / 4), bh = Math.ceil(h / 4), bytes = bw * bh * 16;
      gpu.bindTarget(this.fb, bw, bh); gl.uniform1i(u.uLevel, l); gpu.fullscreen();
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.buffer); gl.readPixels(0, 0, bw, bh, gl.RGBA_INTEGER, gl.UNSIGNED_INT, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(dst.target, dst.t); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, this.buffer);
      gl.compressedTexSubImage3D(dst.target, l, 0, 0, layer, w, h, 1, this.formats[kind], bytes, 0); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); gl.activeTexture(gl.TEXTURE0);
    }
  }
  free() { const { gl } = this.gpu; gl.deleteBuffer(this.buffer); gl.deleteFramebuffer(this.fb); this.gpu.free(this.tex); }
}
