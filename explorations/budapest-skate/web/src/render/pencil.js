// The city as a pencil drawing, and the border where paint turns it into reality.  How it works: docs/PENCIL.md
import { COMMON, GBUFFER_IN, LIGHT, FRAME, MODEL } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { clamp, dot, rng, smooth, DEG } from '../core/math.js';

const DIRS = 8;                                                    // directions of walls and roofs: every 45 degrees
const SETS = 2 * DIRS + 2;                                         // walls, roofs, ground for two neighbouring directions of the camera
const FRAMES = SETS * 3;                                           // each with two directions of strokes and one plain grid
const WRAP = 8192, PIECE = 64;                                     // metres after which patterns repeat; part of it that is kept apart for precision
const CURVE = 32;                                                  // steps of the measured tone curve
const BOIL = 2.6;                                                  // how often per second a stroke is drawn anew

// Classes of surfaces in the alpha channel of the trace
const CLASS = { sky: 0, keep: 1, flat: 2, leaf: 3, water: 4, moving: 5, wall: 8, glass: 16, roof: 24 };
const classes = Object.entries(CLASS).map(([k, v]) => `#define C_${k.toUpperCase()} ${v}\n`).join('');

// ---- how real a place is ----
// 0 drawing, 0.5 edge of the paint, 1 real.  Walls take the paint from the ground in front of them, all the way up.
const PAINT = `
uniform sampler2D tFine, tCoarse; uniform vec4 uCoarse;            // coarse map: corner relative to the camera, one over its size
float paintAt(vec3 rel, vec3 n) {
  vec2 p = rel.xz + uCam.xz, m = (p - uPaint.xy) * uPaint.z, e = abs(m - 0.5);
  float v = texture(tFine, p * uPaint.z).r;
  return max(v, 1.0 - uPaint.w);
}
`;

// ---- first pass: outlines, tone and kind of surface ----
// r: edges that run upwards on the screen, g: edges that run across, b: darkness (light at night), a: class + 32 * neighbour that is nearer
const TRACE_FS = `${COMMON}${GBUFFER_IN}${LIGHT}${classes}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tLit; uniform vec4 uPen, uFull;
${PAINT}
float iz(ivec2 p) {                                                // one over the distance: a straight line across every plane
  float d = texelFetch(tDepth, p, 0).r;
#if REVERSED_Z
  return d;
#else
  return 1.0 - d;
#endif
}
float differ(vec3 a, vec3 b) { vec3 d = abs(a - b); return max(d.r, max(d.g, d.b)) / (0.35 + max(max(a.r, b.r), max(a.g, b.g))); }
void main() {
  ivec2 px = ivec2(gl_FragCoord.xy), lim = ivec2(uRes.xy) - 1;
  ivec2 pl = max(px - ivec2(1, 0), ivec2(0)), pr = min(px + ivec2(1, 0), lim), pb = max(px - ivec2(0, 1), ivec2(0)), pt = min(px + ivec2(0, 1), lim);
  float c = iz(px), l = iz(pl), r = iz(pr), b = iz(pb), t = iz(pt), near = max(max(l, r), max(b, t));
  if (near <= 0.0 && c <= 0.0) { o = vec4(0.0, 0.0, 0.0, float(C_SKY) / 255.0); return; }
  int side = near < c * 1.02 ? 0 : near == l ? 1 : near == r ? 2 : near == b ? 3 : 4;

  vec4 g2 = texelFetch(tG2, px, 0); int model = int(g2.a * 255.0);
  vec4 a0 = texelFetch(tG0, px, 0), g1 = texelFetch(tG1, px, 0); vec3 n = octDecode(g1.xy);
  float dist = c > 0.0 ? viewZ(texelFetch(tDepth, px, 0).r) : 1e5, fine = dist * uPen.x;       // metres per pixel of the finished picture

  // outlines: steps in depth are heavy lines, corners are medium, changes of colour are thin and only drawn near by
  float m = max(c, near), ex = abs(l + r - 2.0 * c) / m, ey = abs(b + t - 2.0 * c) / m;
  vec2 e = smoothstep(vec2(0.004), vec2(0.03), vec2(ex, ey)) * mix(vec2(0.42), vec2(1.0), smoothstep(vec2(0.02), vec2(0.7), vec2(ex, ey)));
  if (c > 0.0 && model != MODEL_FOLIAGE && model != MODEL_WATER) {
    if (r > 0.0) { vec3 q = octDecode(texelFetch(tG1, pr, 0).xy), a = texelFetch(tG0, pr, 0).rgb;
      e.x = max(e.x, max(0.6 * smoothstep(0.04, 0.35, 1.0 - dot(n, q)), 0.5 * smoothstep(0.07, 0.3, differ(a0.rgb, a)) * smoothstep(0.24, 0.07, fine))); }
    if (t > 0.0) { vec3 q = octDecode(texelFetch(tG1, pt, 0).xy), a = texelFetch(tG0, pt, 0).rgb;
      e.y = max(e.y, max(0.6 * smoothstep(0.04, 0.35, 1.0 - dot(n, q)), 0.5 * smoothstep(0.07, 0.3, differ(a0.rgb, a)) * smoothstep(0.24, 0.07, fine))); }
  }

  if (c <= 0.0) { o = vec4(e, 0.0, float(C_SKY + 32 * side) / 255.0); return; }

  // tone: how much of the light of a sunlit place arrives here, and a little of the colour of the thing itself
  vec3 lit = texelFetch(tLit, px, 0).rgb, alb = a0.rgb * a0.rgb;
  float light = lum(lit) / (lum(alb) + 0.035) * uFull.x;
  float dark = 1.0 - smoothstep(0.05, 0.60, light);
  float own = 1.0 - smoothstep(0.015, 0.36, lum(alb));
  float tone = saturate(dark * 0.50 + own * (0.06 + 0.30 * dark));

  int k = int(floor(atan(n.x, -n.z) / PI * 4.0 + 0.5)) & 7, kind;
  if (model == MODEL_TOON) kind = C_KEEP;
  else if (model == MODEL_WATER) kind = C_WATER;
  else if (model == MODEL_FOLIAGE) kind = C_LEAF;
  else if (g1.w > 0.5) kind = C_MOVING;
  else if (n.y > 0.93) kind = C_FLAT;
  else if (model == MODEL_GLASS) { kind = C_GLASS + k; tone = max(tone, 0.66 + 0.26 * dark); }
  else kind = (n.y > 0.35 ? C_ROOF : C_WALL) + k;
  o = vec4(e, tone, (float(kind + 32 * side) + 0.25) / 255.0);
}`;

// ---- second pass: the drawing ----
const DRAW_FS = `${COMMON}${classes}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tTrace, tLit, tGrain; uniform highp sampler2D tDepth;
uniform vec4 uStroke[${FRAMES * 3}]; uniform vec4 uCurve[${CURVE / 4 + 1}];
uniform vec4 uPen;                                                 // metres per pixel at 1 m, size of strokes, clock of the redrawing, share of the second ground direction
uniform vec4 uSheet;                                               // size of the finished picture, one over the size of the trace texture
uniform vec3 uPaper, uLead;
${PAINT}
const ivec2 NEXT[5] = ivec2[](ivec2(0), ivec2(-1, 0), ivec2(1, 0), ivec2(0, -1), ivec2(0, 1));

vec3 light(vec3 c) {                                               // colour on the screen -> light before the tone curve
  vec3 x = clamp(c, 0.0, 1.0) * ${CURVE}.0, f = fract(x); ivec3 i = min(ivec3(x), ${CURVE - 1}), j = i + 1; f = x - vec3(i);
  vec3 a = vec3(uCurve[i.x >> 2][i.x & 3], uCurve[i.y >> 2][i.y & 3], uCurve[i.z >> 2][i.z & 3]), b = vec3(uCurve[j.x >> 2][j.x & 3], uCurve[j.y >> 2][j.y & 3], uCurve[j.z >> 2][j.z & 3]);
  return exp2(mix(a, b, f));
}
vec4 four(uint h) { return vec4(h & 255u, (h >> 8u) & 255u, (h >> 16u) & 255u, h >> 24u) / 255.0; }
vec4 trace(vec2 px) { return texture(tTrace, px * uSheet.zw); }

vec3 P, Dx, Dy; float S;                                           // the point, its change from pixel to pixel, size of the strokes

// Graphite on paper: p pressure, g height of the paper's grain.  Light strokes only touch the peaks, strong ones fill the valleys.
float rub(float p, float g) { p = saturate(p); return p * mix(0.35 + 1.15 * g * g, 1.0, p * p); }

// Parallel strokes on a surface.  Their number changes with the distance so that they stay as far apart on the paper: every second
// stroke fades out before the next level starts.  Each stroke is one line of the world, so nothing slides when the camera moves.
float strokes(int f, float dark, float gap, float wide, float soft, float reach, uint seed) {
  vec4 A = uStroke[f * 3], B = uStroke[f * 3 + 1]; vec2 hi = uStroke[f * 3 + 2].xy;
  float c = dot(P, A.xyz) + A.w, a = dot(P, B.xyz) + B.w;
  vec2 dc = vec2(dot(Dx, A.xyz), dot(Dy, A.xyz)), da = vec2(dot(Dx, B.xyz), dot(Dy, B.xyz));
  float gc = clamp(length(dc), 1e-5, 8.0), ga = clamp(length(da), 1e-5, 8.0);
  vec2 dir = vec2(-dc.y, dc.x) / gc;
  float space = gap * S, l = clamp(log2(gc * space), -10.0, 6.0), L = floor(l), step1 = exp2(L), thin = exp2(1.0 - (l - L)) - 1.0;
  float x = c / step1, i0 = floor(x + 0.5), ink = 0.0; int base = int(hi.x / step1);
  for (int k = 0; k < 2; k++) {
    float j = k == 0 ? i0 : i0 + (x > i0 ? 1.0 : -1.0); int i = int(j) + base;
    uint h = pcg(uint(i << (int(L) + 10)) ^ seed); vec4 r = four(h);
    float len = exp2(floor(log2(ga * 90.0 * S) + r.x)), y = a / len + r.y * 7.0, s = floor(y), t = y - s;
    uint hs = pcg(h ^ (uint(int(s) + int(hi.y / len)) * 2654435761u)); vec4 q = four(hs);
    vec4 b = four(pcg(hs + uint(uPen.z + r.w)));                   // changes a few times per second, not for all strokes at once
    float off = ((r.z - 0.5) * 0.42 + (q.x - 0.5) * 0.30 + (t - 0.5) * (q.y - 0.5) * 0.7) * space + (b.x - 0.5) * 0.7 * S;
    float d = trace(gl_FragCoord.xy + dir * (q.z - 0.5) * 2.0 * reach * S).b * dark;
    float p = smoothstep(q.w * 0.35, q.w * 0.35 + 0.5, d) * (0.85 + 0.3 * b.y) * ((i & 1) == 1 ? thin : 1.0);
    p *= smoothstep(0.0, 0.07, t) * (1.0 - 0.85 * smoothstep(0.72, 1.0, t));
    float w = wide * S * (0.8 + 0.4 * p), dist = abs((x - j) * step1 / gc - off);
    ink = max(ink, p * (1.0 - smoothstep(w * 0.5 - soft, w * 0.5 + soft, dist)));
  }
  return ink;
}

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy); S = uPen.y;
  vec4 e0 = texelFetch(tTrace, px, 0); int code = int(e0.a * 255.0 + 0.1), kind = code & 31, side = code >> 5;
  vec3 real = texelFetch(tLit, px, 0).rgb;
  if (kind == C_KEEP) { o = vec4(real, 1.0); return; }
  ivec2 np = px + NEXT[side]; float d = texelFetch(tDepth, np, 0).r;
  P = relPos((vec2(np) + 0.5) * uRes.zw, d); Dx = dFdx(P); Dy = dFdy(P);

  // paper, in the place of the finished picture
  vec2 sheet = (gl_FragCoord.xy - uScale.zw) * uRes.zw * uSheet.xy;
  vec4 paper = texture(tGrain, sheet / 256.0), blot = texture(tGrain, sheet / 1900.0);
  float grain = paper.r, D = 0.0, T = e0.b;
  int f = kind >= C_ROOF ? (${DIRS} + kind - C_ROOF) * 3 : kind >= C_GLASS ? (kind - C_GLASS) * 3 : kind >= C_WALL ? (kind - C_WALL) * 3 : ${2 * DIRS * 3};

  // tone: the side of the pencil, then fine strokes, then a second direction where it is darkest
  if (kind != C_SKY) {
    float broad = strokes(f, 1.0, 11.0, 12.0, 4.5 * S, 10.0, 5u), a = strokes(f, 1.0, 5.4, 1.7, 0.55, 9.0, 11u), b = strokes(f + 1, 1.0, 5.4, 1.6, 0.55, 5.0, 77u);
    float t2 = smoothstep(0.6, 0.95, T);
    D = 1.0 - (1.0 - rub(broad * (0.25 + 0.35 * T), mix(grain, blot.a, 0.2)) * 0.62) * (1.0 - rub(a * 0.8, grain) * 0.72) * (1.0 - rub(b * t2, grain) * 0.75);
  }

  // outlines: the trace is read a little beside its place, with an offset that belongs to the place in the world
  vec4 A = uStroke[f * 3 + 6], B = uStroke[f * 3 + 7]; vec2 hi = uStroke[f * 3 + 8].xy;
  vec2 g = vec2(dot(P, B.xyz) + B.w, dot(P, A.xyz) + A.w), gp = vec2(length(vec2(dot(Dx, B.xyz), dot(Dy, B.xyz))), length(vec2(dot(Dx, A.xyz), dot(Dy, A.xyz))));
  vec2 s0 = exp2(floor(log2(clamp(gp, 1e-5, 8.0) * 26.0 * S))) * 16.0, s1 = s0 * 4.0;    // size of the noise in metres, across and along a line
  vec4 up = texture(tGrain, vec2(g.x / s0.x + fract(hi.y / s0.x), g.y / s1.y + fract(hi.x / s1.y)));
  vec4 ac = texture(tGrain, vec2(g.y / s0.y + fract(hi.x / s0.y), g.x / s1.x + fract(hi.y / s1.x)) + 0.37);
  float lu = trace(gl_FragCoord.xy + vec2((up.g - 0.5) * 3.0 * S, 0.0)).r * mix(0.45, 1.25, up.b), la = trace(gl_FragCoord.xy + vec2(0.0, (ac.g - 0.5) * 3.0 * S)).g * mix(0.45, 1.25, ac.b);
  float line = max(lu * smoothstep(0.02, 0.3, up.b + T), la * smoothstep(0.02, 0.3, ac.b + T));
  D = 1.0 - (1.0 - D) * (1.0 - rub(line, grain) * 0.9);

  vec3 sheetColour = uPaper * (1.0 - 0.035 * (0.5 - grain) - 0.02 * (blot.g - 0.5));
  o = vec4(light(mix(sheetColour, uLead, D * 0.92)), 1.0);
}`;

export class Pencil {
  name = 'pencil';

  constructor(g) { this.g = g; this.frames = new Float32Array(FRAMES * 12); this.curve = null; }

  init(g) {
    const { gpu } = g, gl = gpu.gl;
    this.p = { trace: gpu.program('pencilTrace', FULLSCREEN_VS, TRACE_FS), draw: gpu.program('pencilDraw', FULLSCREEN_VS, DRAW_FS) };
    this.grain = gpu.texture({ format: gl.RGBA8, w: GRAIN, h: GRAIN, levels: Math.log2(GRAIN) + 1, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT });
    gl.bindTexture(gl.TEXTURE_2D, this.grain.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GRAIN, GRAIN, gl.RGBA, gl.UNSIGNED_BYTE, grainTexture()); gl.generateMipmap(gl.TEXTURE_2D);
    g.renderer.hooks.pencil = (r, lit) => this.sketch(r, lit);
  }

  resize(g, r) {
    const { gpu } = g;
    if (this.trace) { gpu.free(this.trace); gpu.gl.deleteFramebuffer(this.fb); }
    this.trace = gpu.texture({ format: gpu.gl.RGBA8, w: r.aw, h: r.ah }); this.fb = gpu.target([this.trace]);
  }

  // Directions of the strokes for walls, roofs and ground, with the place of the camera along them.  Computed in double precision:
  // the shader only sees numbers that are exact near the camera.
  directions(cam) {
    const F = this.frames, mod = (v) => ((v % WRAP) + WRAP) % WRAP;
    const put = (i, across, along) => {
      const c = mod(dot(across, cam.pos)), a = mod(dot(along, cam.pos)), ch = Math.floor(c / PIECE) * PIECE, ah = Math.floor(a / PIECE) * PIECE;
      F.set([...across, c - ch, ...along, a - ah, ch, ah, 0, 0], i * 12);
    };
    // strokes at an angle in the plane of two axes
    const plane = (i, right, up, angles) => angles.forEach((deg, k) => {
      const c = Math.cos(deg * DEG), s = Math.sin(deg * DEG);
      put(i + k, right.map((v, q) => v * s - up[q] * c), right.map((v, q) => v * c + up[q] * s));
    });
    for (let k = 0; k < DIRS; k++) {                               // seen from outside, so that strokes lean the same way on all walls
      const az = k * 45 * DEG, right = [-Math.cos(az), 0, -Math.sin(az)];
      plane(k * 3, right, [0, 1, 0], [61, -38, 0]);
      plane((DIRS + k) * 3, right, [0, 1.3, 0], [82, 8, 0]);
    }
    const turn = cam.yaw / (22.5 * DEG), k0 = Math.floor(turn);
    for (let k = 0; k < 2; k++) { const az = (k0 + k) * 22.5 * DEG; plane((2 * DIRS + k) * 3, [Math.cos(az), 0, Math.sin(az)], [Math.sin(az), 0, -Math.cos(az)], [4, 24, 0]); }
    return smooth(0.35, 0.65, turn - k0);
  }

  sketch(r, lit) {
    const g = this.g, paint = g.paint;
    if (!paint || paint.outside <= 0) return false;
    if (!this.curve) this.curve = this.measure(r);
    const { gpu, cam } = g, gl = gpu.gl, { full, tex } = r.helpers, T = r.t, F = r.frameU.data, A = FRAME.at;
    const lumAt = (at) => F[at] * 0.2126 + F[at + 1] * 0.7152 + F[at + 2] * 0.0722;
    const sky = lumAt(A.uSH) + lumAt(A.uSH + 4) - lumAt(A.uSH + 24) - lumAt(A.uSH + 32), sun = lumAt(A.uSunCol);
    const second = this.directions(cam), size = 2 * Math.tan(cam.fov / 2) / r.H, S = clamp(r.h / 1080, 0.62, 2);
    const common = (u) => {
      gl.uniform4f(u.uPen, size, S, g.time * BOIL, second);
      tex(u, 'tDepth', 0, T.depth); tex(u, 'tLit', 1, lit); tex(u, 'tFine', 2, paint.fine); tex(u, 'tCoarse', 3, paint.coarse);
    };
    full(this.fb, r.w, r.h, this.p.trace, (u) => { common(u); tex(u, 'tG0', 4, T.g0); tex(u, 'tG1', 5, T.g1); tex(u, 'tG2', 6, T.g2); gl.uniform4f(u.uFull, 1 / (sun * 0.8 + sky), 0, 0, 0); });
    full(r.fb.hdr2, r.w, r.h, this.p.draw, (u) => {
      common(u); tex(u, 'tTrace', 4, this.trace); tex(u, 'tGrain', 5, this.grain);
      gl.uniform4fv(u.uStroke, this.frames); gl.uniform4fv(u.uCurve, this.curve);
      gl.uniform4f(u.uSheet, r.W, r.H, 1 / r.aw, 1 / r.ah);
      gl.uniform3f(u.uPaper, 0.949, 0.938, 0.912); gl.uniform3f(u.uLead, 0.15, 0.165, 0.195);
    });
    return true;
  }

  // The drawing is defined by its colours on the screen, but it is made before the tone curve.  So the curve is measured once:
  // a row of greys goes through the renderer's last step, and the result is turned round.  Log2 of the light for 33 levels.
  measure(r) {
    const { gpu } = this.g, gl = gpu.gl, n = 256, lo = -9, hi = 5, src = gpu.texture({ format: gl.RGBA16F, w: n, h: 1, filter: gl.NEAREST }), dst = gpu.texture({ format: gl.RGBA8, w: n, h: 1 }), fb = gpu.target([dst]);
    const v = new Float32Array(n * 4), at = (i) => lo + (hi - lo) * i / (n - 1), out = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) v.fill(2 ** at(i), i * 4, i * 4 + 4);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, n, 1, gl.RGBA, gl.FLOAT, v);
    r.helpers.full(fb, n, 1, r.p.final, (u) => { r.helpers.tex(u, 'tIn', 0, src); r.helpers.tex(u, 'tBloom', 1, src); gl.uniform4f(u.uOut, n, 1, 1 / n, 1); gl.uniform4f(u.uLook, 0, 0, 0, r.look.saturation); });
    gl.readPixels(0, 0, n, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
    gpu.free(src); gpu.free(dst); gl.deleteFramebuffer(fb);
    const curve = new Float32Array(CURVE + 4);
    for (let k = 0, i = 0; k <= CURVE; k++) {
      const want = k / CURVE * 255; while (i < n - 1 && out[i * 4 + 1] < want) i++;
      const a = out[Math.max(0, i - 1) * 4 + 1], b = out[i * 4 + 1]; curve[k] = i === 0 ? lo : at(i - 1 + (b > a ? clamp((want - a) / (b - a), 0, 1) : 1));
    }
    if (out[(n - 1) * 4 + 1] < 240 || curve[CURVE / 2] < -6 || curve[CURVE / 2] > 1) throw new Error('Pencil: the tone curve of the renderer could not be measured: ' + curve);
    return curve;
  }
}

// ---- grain of the paper and soft noise ----
// r: tooth of the paper, g: soft patches of 16 pixels, b: other patches, a: streaks.  Every channel is spread evenly over 0..1.
const GRAIN = 256;
function grainTexture() {
  const N = GRAIN, n = N * N, out = new Uint8Array(n * 4), r = rng(1907);
  const white = () => Float32Array.from({ length: n }, () => r() - 0.5);
  const blur = (src, sx, sy) => {                                  // Gaussian that wraps around
    const pass = (a, s, dx, dy) => {
      if (s <= 0) return a;
      const R = Math.ceil(s * 2.6), w = Array.from({ length: 2 * R + 1 }, (_, i) => Math.exp(-0.5 * ((i - R) / s) ** 2)), sum = w.reduce((p, q) => p + q), b = new Float32Array(n);
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let v = 0; for (let k = -R; k <= R; k++) v += w[k + R] * a[(y + k * dy & N - 1) * N + (x + k * dx & N - 1)]; b[y * N + x] = v / sum; }
      return b;
    };
    return pass(pass(src, sx, 1, 0), sy, 0, 1);
  };
  const put = (c, a) => { const order = Uint32Array.from({ length: n }, (_, i) => i).sort((i, j) => a[i] - a[j]); order.forEach((i, k) => { out[i * 4 + c] = k / n * 256; }); };
  const w = white(), fine = blur(w, 0.75, 0.75), wide = blur(w, 2.2, 2.2), long = blur(white(), 5, 0.6);
  put(0, fine.map((v, i) => v - 0.8 * wide[i] + 0.25 * long[i]));
  put(1, blur(white(), 7, 7)); put(2, blur(white(), 7, 7)); put(3, blur(white(), 11, 0.9));
  return out;
}
