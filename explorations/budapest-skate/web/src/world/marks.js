// What lies flat on the ground near the camera: painted markings, flush rails, lids, gratings, repaired asphalt.
// Drawn from above into textures round the camera, three maps, each four times as wide as the one before; the shader of the ground reads them.
// Data: part "marks" of the near files (nearby.js), made by pipeline/pack_marks.py.
import { COMMON } from '../core/glsl.js';
import { Kerbstones } from './kerbstones.js';
import { shorten } from './short_list.js';

const REGION = 1024, UNITS = [4, 5];                               // texture units while the ground is drawn
const LEVELS = 3, FACTOR = 4, SAMPLES = 4, PART = 256;               // PART: texels per side of the piece of a map that is drawn at once, because four samples for each texel of a whole map would take 34 to 134 MB; 512 took 6 MB more
const TEXEL = { low: 0.05, medium: 0.03, high: 0.025, ultra: 0.0125 }, SIZE = { low: 512, medium: 1024, high: 1024, ultra: 2048 };        // of the finest map, metres; texels
const FINER = { low: 2, medium: 1, high: 1, ultra: 1 };             // the finest map is drawn with so many times more points per side than it keeps: 5 cm with 4 samples know only five steps of cover, and the edge of a line had waves of 2 cm; with 16 samples they are half as large
const HIGH = [70, 55];                                             // metres above the ground at which the maps get four times coarser, and finer again
const GONE = 900;                                                  // from here on there are none

// Reading in the shader of the ground.  uMark[i]: corner of map i in the world (x, z), 1 / size in metres, metres of a texel (0: there is no map)
export const MARKS_GLSL = `
uniform sampler2DArray tMarkA, tMarkB; uniform vec4 uMark[${LEVELS}];
// Cover from a smooth curve through the texels (quadratic B-spline): with straight lines between them the edge of every line on the street has a wave for each texel.
float smoothCover(vec3 q) {
  float n = float(textureSize(tMarkA, 0).x); vec2 x = q.xy * n - 0.5, i = floor(x + 0.5), f = x - i, lo = 0.5 * (0.5 - f) * (0.5 - f), hi = 0.5 * (0.5 + f) * (0.5 + f), mid = 0.375 - 0.5 * f * f, a = lo + mid, b = hi + mid;
  vec4 p = vec4(i + 0.5 - lo / a, i + 0.5 + hi / b) / n;          // each read takes two texels in each direction
  return a.y * (a.x * textureLod(tMarkA, vec3(p.xy, q.z), 0.0).a + b.x * textureLod(tMarkA, vec3(p.zy, q.z), 0.0).a) + b.y * (a.x * textureLod(tMarkA, vec3(p.xw, q.z), 0.0).a + b.x * textureLod(tMarkA, vec3(p.zw, q.z), 0.0).a);
}
void marks(inout Surface s, inout vec2 slope, vec2 w, vec2 dx, vec2 dy, float px, int bridge, float height, float wear) {
  if (uMark[0].w <= 0.0) return;
  vec4 a = vec4(0.0), b = vec4(0.0); float left = 1.0;
  for (int i = 0; i < ${LEVELS} && left > 0.0; i++) {
    vec4 M = uMark[i]; vec2 q = (w - M.xy) * M.z, e = abs(q - 0.5); float k = smoothstep(0.495, 0.44, max(e.x, e.y));
    if (k <= 0.0) continue;
    vec4 A = textureGrad(tMarkA, vec3(q, i), dx * M.z, dy * M.z), B = textureGrad(tMarkB, vec3(q, i), dx * M.z, dy * M.z);
    // a texel is larger than a pixel: the edge is drawn sharp at half cover
    float soft = clamp(px / M.w, 0.12, 1.0), full = soft < 1.0 && i == 0 ? smoothstep(0.5 - 0.5 * soft, 0.5 + 0.5 * soft, A.a > 0.02 && A.a < 0.93 ? smoothCover(vec3(q, i)) : A.a) : A.a, f = A.a > 0.002 ? full / A.a : 0.0;
    a += A * f * k * left; b += B * f * k * left; left *= 1.0 - k;
  }
  if (a.a < 0.004) return;
  vec3 c = a.rgb / a.a; float metal = b.g / a.a, paint = b.b / a.a, up = metal >= 0.45 ? 1.0 : 0.0; if (int(up) != bridge) return;       // on the ground at most 0.4; paint on a bridge is 0.5, which rounding puts just below as often as above
  metal = saturate((metal - 0.5 * up) * 2.5); float cover = a.a, thin = paint * saturate(1.0 - px * 25.0);
  cover *= 1.0 - paint * mix(0.12, 0.75, smoothstep(0.35, 0.75, wear)) * mix(0.55, smoothstep(0.42, 0.75, height), thin);                  // paint is worn away, first from the tops of the stones
  s.albedo = mix(s.albedo, c, cover); s.rough = mix(s.rough, b.r / a.a, cover); s.metal = metal * cover; slope *= 1.0 - cover * (paint > 0.5 ? 0.45 : 0.85);
}`;

const VS = `${COMMON}
in vec2 aPos; in vec2 aUv; in uint aK;
uniform vec4 uTo;                                                  // corner of the region in the map (0..1), size of 2 cm in the map
out vec2 vUv; out vec2 vW; flat out uint vK;
void main() { vec2 p = aPos * uTo.z + uTo.xy; vW = aPos * 0.02; vUv = aUv; vK = aK; gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;

const FS = `${COMMON}
in vec2 vUv; in vec2 vW; flat in uint vK; layout(location = 0) out vec4 oA; layout(location = 1) out vec4 oB;
uniform float uTexel;                                              // metres
uniform float uBare;                                               // 1: near the camera lines.js lays real sleepers
float within(float v, float a, float b, float w) { return saturate((min(v + 0.5 * w, b) - max(v - 0.5 * w, a)) / w); }           // share of a texel of width w at v that lies between a and b
float bars(float v, float period, float full, float w) { float n = floor(v / period + 0.5), x = v - n * period; return w > period * 0.7 ? full / period : within(x, -0.5 * full, 0.5 * full, w); }
void main() {
  uint kind = vK & 255u, shade = (vK >> 9u) & 7u; float bridge = float((vK >> 8u) & 1u), cm = uTexel * 100.0, mm = uTexel * 1000.0;
  vec3 c = vec3(0.05); float a = 1.0, rough = 0.85, metal = 0.0, paint = 0.0; vec2 q = vUv, e = abs(vUv);
  if (kind == 0u) { float d = float(shade) / 7.0; c = mix(vec3(0.052, 0.052, 0.053), vec3(0.103, 0.105, 0.110), d); a = 0.62; rough = mix(0.72, 0.84, d); }
  else if (kind == 1u) { c = vec3(0.016); a = 0.8; rough = 0.42; }
  else if (kind == 2u) {                                           // sleepers in the ballast, each 60 cm
    float n = floor(q.x / 60.0 + 0.5), k = bars(q.x, 60.0, 24.0, cm) * within(q.y, -124.0, 124.0, cm); c = mix(vec3(0.21, 0.20, 0.185), vec3(0.085, 0.065, 0.05), step(0.62, hash12(vec2(floor(n / 180.0), 3.0)))) * (0.8 + 0.4 * hash12(vec2(n, 7.0))); a = k * (1.0 - uBare); rough = 0.92;
  } else if (kind == 3u) {                                         // rail in the street: head, groove, guard
    float head = within(q.y, -37.0, 34.0, mm), groove = within(q.y, 34.0, 66.0, mm), lip = within(q.y, 66.0, 80.0, mm), seam = within(q.y, -55.0, -37.0, mm) + within(q.y, 80.0, 86.0, mm), shine = within(q.y, -26.0, 26.0, mm);
    c = mix(vec3(0.19, 0.155, 0.13), vec3(0.56, 0.55, 0.54), shine) * head + vec3(0.008) * groove + vec3(0.30, 0.27, 0.25) * lip + vec3(0.02) * seam;
    a = head + groove + lip + seam; metal = head * mix(0.5, 1.0, shine) + lip * 0.8; rough = head * mix(0.6, 0.24, shine) + groove + 0.45 * lip + 0.5 * seam; if (a > 0.0) { c /= a; metal /= a; rough /= a; } a = min(a, 1.0);
  } else if (kind == 4u) { float shine = within(q.y, -26.0, 26.0, mm); c = mix(vec3(0.16, 0.10, 0.07), vec3(0.56, 0.55, 0.54), shine); metal = 0.3 + 0.7 * shine; rough = mix(0.7, 0.24, shine); }
  else if (kind == 5u || kind == 6u || kind == 7u) {               // cast iron
    float half_ = kind == 5u ? (shade == 0u ? 33.0 : 11.0) : shade == 0u ? 11.0 : shade == 1u ? 25.0 : shade == 2u ? 32.0 : 45.0, r = length(q), m = max(e.x, e.y); c = vec3(0.105, 0.098, 0.092); metal = 0.55; rough = 0.55;
    if (kind == 7u) { float slot = bars(q.x, 5.2, 2.6, cm) * within(e.y, 2.0, 16.0, cm); c = mix(c, vec3(0.006), slot); metal *= 1.0 - slot; }
    else {
      float edge = kind == 5u ? r : m, w = max(cm, 0.6); a = saturate((half_ - edge) / w + 0.5);
      float ring = within(edge, half_ * 0.86 - 0.8, half_ * 0.86 + 0.4, w), knobs = half_ > 12.0 ? bars(q.x + 0.5 * q.y, 5.0, 2.6, w) * bars(q.y, 4.4, 2.4, w) * step(edge, half_ * 0.82) : 0.0;
      if (kind == 6u && shade == 3u) { c = vec3(0.23, 0.22, 0.205) * (0.9 + 0.2 * vnoise(vW * 40.0)); metal = 0.0; rough = 0.9; knobs = 0.0; }      // large lids are filled with concrete
      c *= 1.0 + 0.9 * knobs; rough -= 0.15 * knobs; c = mix(c, vec3(0.008), ring); metal *= 1.0 - ring;
    }
  } else {
    c = shade == 0u ? vec3(0.62, 0.61, 0.58) : shade == 1u ? vec3(0.58, 0.36, 0.045) : shade == 2u ? vec3(0.30, 0.05, 0.035) : vec3(0.04, 0.10, 0.30); rough = 0.6; paint = 1.0; a = 0.96;
  }
  oA = vec4(c * a, a); oB = vec4(rough, 0.4 * metal + 0.5 * bridge, paint, 1.0) * a;
}`;

export class Marks {
  name = 'marks';

  constructor(g) { this.g = g; this.regions = new Map(); this.maps = []; this.shift = 0; this.on = false; }

  init(g) {
    this.prog = g.gpu.program('marks', VS, FS, { attribs: { aPos: 0, aUv: 1, aK: 2 } });
    this.stones = new Kerbstones(g); this.setup(); g.nearby.on(this); g.city.onRegion(() => { for (const m of this.maps) m.old = true; });
  }

  setup() {
    const { gpu, renderer } = this.g, gl = gpu.gl, tier = renderer.tier, size = this.size = SIZE[tier]; this.tier = tier; this.texel = TEXEL[tier];
    for (const t of [this.a, this.b]) if (t) gpu.free(t);
    const make = ([format, bytes]) => gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format, bytes, w: size, h: size, d: LEVELS, levels: Math.log2(size) - 1, filter: gl.LINEAR_MIPMAP_LINEAR, aniso: renderer.q.aniso });
    [this.a, this.b] = this.formats(gl).map(make);
    this.ms ??= this.samples(); this.maps = Array.from({ length: LEVELS }, () => ({ x: 1e9, z: 1e9, texel: 0, old: true }));
  }

  formats(gl) { return [[gl.RGBA8, 4], [gl.RGB565, 2]]; }          // colour and cover | roughness, metal, paint: five and six bits are enough for these

  samples() {
    const { gpu } = this.g, gl = gpu.gl, fb = gl.createFramebuffer(), kinds = this.formats(gl); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    for (const [i, [format, bytes]] of kinds.entries()) { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, SAMPLES, format, PART, PART); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.RENDERBUFFER, r); gpu.stats.textures += PART * PART * SAMPLES * bytes; }
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { fb, layer: gl.createFramebuffer(), flat: kinds.map(([format, bytes]) => gpu.target([gpu.texture({ format, bytes, w: PART, h: PART })])) };                       // flat: samples can only be put together at the same place of a target, not at (i, j) of a map
  }

  update(g) {
    if (this.tier !== g.renderer.tier) this.setup();
    const [x, y, z] = g.cam.pos, above = y - this.low(x, z);
    if (above > HIGH[0]) this.shift = 1; else if (above < HIGH[1]) this.shift = 0;
    this.on = above < GONE;
  }

  low(x, z) { for (const f of this.g.features) { const h = f.heightAt?.(x, z); if (h !== undefined) return h; } return 100; }

  add(key, region, meta, arrays) {
    const { gpu } = this.g, gl = gpu.gl, idx = new Uint32Array(arrays.mi.length);
    for (const [first, , i0, n] of meta.marks) for (let i = i0; i < i0 + n; i++) idx[i] = arrays.mi[i] + first;
    const list = shorten({ ib: idx, tiles: meta.marks.map((t) => [t[2], t[3]]) }), { tiles } = list, vb = gpu.buffer(arrays.mv), ib = gpu.buffer(list.ib, gl.ELEMENT_ARRAY_BUFFER), S = 10, vao = new Map();
    for (const [, , base] of tiles) if (!vao.has(base)) vao.set(base, gpu.vao([[2, gl.SHORT, 0], [2, gl.SHORT, 4], [1, gl.UNSIGNED_SHORT, 8]].map(([size, type, offset], loc) => ({ loc, size, type, integer: loc === 2, stride: S, offset: base * S + offset, buffer: vb })), ib));
    this.regions.set(key, { ...region, vb, ib, vao, tiles });
    for (const m of this.maps) m.old = true;
  }

  remove(key) { const { gpu } = this.g, r = this.regions.get(key); for (const v of r.vao.values()) gpu.gl.deleteVertexArray(v); gpu.freeBuffer(r.vb); gpu.freeBuffer(r.ib); this.regions.delete(key); }

  // ---- drawing the maps ----
  prepare(g) {
    if (!this.on) return;
    const pos = g.cam.pos, all = g.tool || g.renderer.reset; let left = all ? LEVELS : 1;
    for (let i = 0; i < LEVELS && left; i++) {
      const m = this.maps[i], texel = this.texel * FACTOR ** (i + this.shift), side = texel * this.size, step = texel * 32;
      const ahead = 0.2 * side, x = pos[0] + g.cam.forward[0] * ahead, z = pos[2] + g.cam.forward[2] * ahead;                       // more of it in front of the camera than behind
      if (!m.old && m.texel === texel && Math.abs(x - m.x) < side * 0.09 && Math.abs(z - m.z) < side * 0.09) continue;
      m.x = Math.round(x / step) * step; m.z = Math.round(z / step) * step; m.texel = texel; m.side = side; m.old = false; left--;
      this.draw_(i, m);
    }
  }

  draw_(level, m) {
    const { gpu } = this.g, gl = gpu.gl, n = this.size, x0 = m.x - m.side / 2, z0 = m.z - m.side / 2, finer = level ? 1 : FINER[this.tier], part = PART / finer, wide = part * m.texel, u = gpu.use(this.prog); gl.uniform1f(u.uTexel, m.texel / finer); gl.uniform1f(u.uBare, this.g.lines && m.side < 150 ? 1 : 0);
    gpu.depthTest(false, false); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    for (let j = 0; j < n; j += part) for (let i = 0; i < n; i += part) this.part(level, i, j, part, u, x0 + i * m.texel, z0 + j * m.texel, wide);
    gl.bindVertexArray(null);
    for (const t of [this.a, this.b]) { gpu.bind(0, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gpu.depthTest(true);
  }

  part(level, i, j, n, u, x0, z0, wide) {                          // n x n texels from (i, j) on: a square of `wide` metres with the corner (x0, z0)
    const { gpu } = this.g, gl = gpu.gl, x = x0 + wide / 2, z = z0 + wide / 2;
    gpu.bindTarget(this.ms.fb, PART, PART); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]); gl.clearBufferfv(gl.COLOR, 1, [0, 0, 0, 0]);
    this.stones.draw(x0, z0, wide, wide / PART); gpu.use(this.prog);
    for (const r of this.regions.values()) {
      if (Math.abs(r.cx - x) > (REGION + wide) / 2 + 40 || Math.abs(r.cz - z) > (REGION + wide) / 2 + 40) continue;
      gl.uniform4f(u.uTo, (r.cx - x0) / wide, (r.cz - z0) / wide, 0.02 / wide, 0);
      r.tiles.forEach(([first, count, base], t) => {
        if (!count) return;
        const tx = r.rx * REGION + (t % 4 + 0.5) * 256, tz = -(r.rn * REGION + (Math.floor(t / 4) + 0.5) * 256);
        if (Math.abs(tx - x) > 128 + 40 + wide / 2 || Math.abs(tz - z) > 128 + 40 + wide / 2) return;
        gl.bindVertexArray(r.vao.get(base)); gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, first * 2); gpu.stats.draws++; gpu.stats.tris += count / 3;
      });
    }
    [this.a, this.b].forEach((map, k) => {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.ms.fb); gl.readBuffer(gl.COLOR_ATTACHMENT0 + k); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.ms.flat[k]); gl.blitFramebuffer(0, 0, PART, PART, 0, 0, PART, PART, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.ms.flat[k]); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.ms.layer); gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, map.t, 0, level); gl.blitFramebuffer(0, 0, PART, PART, i, j, i + n, j + n, gl.COLOR_BUFFER_BIT, n === PART ? gl.NEAREST : gl.LINEAR);
    });
  }

  // For the program that draws the ground.
  bind(gpu, u) {
    if (!u.uMark) return;
    const gl = gpu.gl; gpu.bind(UNITS[0], this.a); gpu.bind(UNITS[1], this.b); gl.uniform1i(u.tMarkA, UNITS[0]); gl.uniform1i(u.tMarkB, UNITS[1]);
    gl.uniform4fv(u.uMark, this.maps.flatMap((m) => [m.x - m.side / 2, m.z - m.side / 2, 1 / m.side, this.on && m.texel ? m.texel : 0]).map((v) => (Number.isFinite(v) ? v : 0)));
  }
}
