// The city as a pencil drawing, and the border where paint turns it into reality.  How it works: docs/PENCIL.md
import { COMMON, GBUFFER_IN, LIGHT, FRAME, MODEL } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { clamp, dot, rng, smooth, DEG } from '../core/math.js';
import { WORLD } from '../game/paint.js';

const DIRS = 8;                                                    // directions of walls and roofs: every 45 degrees
const SETS = 2 * DIRS + 2;                                         // walls, roofs, ground for two neighbouring directions of the camera
const FRAMES = SETS * 3;                                           // each with two directions of strokes and one plain grid
const WRAP = 8192, PIECE = 64;                                     // metres after which patterns repeat; part of it that is kept apart for precision
const CURVE = 32;                                                  // steps of the measured tone curve
const LOW = -9, HIGH = 5;                                          // range of the curve, log2 of the light
const BOIL = 2.6;                                                  // how often per second a stroke is drawn anew

// Classes of surfaces in the alpha channel of the trace
const CLASS = { sky: 0, keep: 1, flat: 2, leaf: 3, water: 4, moving: 5, real: 6, wall: 8, glass: 16, roof: 24 };
const classes = Object.entries(CLASS).map(([k, v]) => `#define C_${k.toUpperCase()} ${v}\n`).join('');

// ---- how real a place is ----
// x: how far the paint has come: 0.5 is its edge, 1 and more is real.  y: how dry it is, 0..1.
// Walls and roofs (lift 1) look at the ground in front of them (face: their direction), and everything takes paint from farther away the
// higher it is: 4 m at the foot of a wall, 8 m at the eaves.  So a splat on the street colours the houses beside it up to the roof.
// Fresh paint climbs: it reaches a height that grows while it dries.
const PAINT = `
uniform sampler2D tFine, tCoarse; uniform vec4 uCoarse; uniform float uSkyPaint;
vec2 paintLevel(vec3 rel, vec2 face, float lift) {
  vec2 p = rel.xz + uCam.xz + face * 2.5, m = abs((p - uPaint.xy) * uPaint.z - 0.5);
  vec4 f = texture(tFine, p * uPaint.z); float v = f.r, dry = f.g, far = smoothstep(0.44, 0.49, max(m.x, m.y));
  if (far > 0.0) { v = mix(v, texture(tCoarse, p * uCoarse.zw + uCoarse.xy).r, far); dry = mix(dry, 1.0, far); }
  float h = abs(rel.y + uCam.y - (f.b * 65280.0 + f.a * 255.0) * 0.01);
  v += smoothstep(0.0, 0.1, v) * (lift * 0.2 + min(h * 0.01, 0.2));
  v = min(v, 0.5 + (4.0 + 60.0 * dry * dry / (1.002 - dry) - h) / 12.0);
  if (v > 0.5) v = 0.5 + (v - 0.5) * (1.0 + 2.0 * lift);           // on walls the slope is that of the outside; make the pale rim as narrow as on the ground
  return vec2(v + 1.3 * (1.0 - uPaint.w), mix(1.0, dry, uPaint.w));
}
// The sky takes colour when enough of the ground around the player has it: from the horizon upwards.
vec2 paintSky(vec3 dir) { return vec2(uSkyPaint * 1.75 - 0.25 - 0.45 * saturate(dir.y), 1.0); }
const float RAGGED = 0.16;                                         // the edge is moved by noise, at most by this much of the level
`;

// Far things are drawn with a lighter hand, and disappear in the paper where the haze would hide them.
const AIR = `
float air(vec3 rel) {
  float dist = length(rel), h0 = max(uCam.y - uFog.z, 0.0), x = uFog.y * rel.y, od = uFog.x * dist * exp(-uFog.y * h0) * (abs(x) > 1e-3 ? (1.0 - exp(-x)) / x : 1.0);
  return mix(0.24, 1.0, exp(-dist / 620.0)) * exp(-od);
}
`;

// ---- first pass: outlines, tone and kind of surface ----
// r: edges that run upwards on the screen, g: edges that run across, b: darkness (light at night), a: class + 32 * neighbour that is nearer
const TRACE_FS = `${COMMON}${GBUFFER_IN}${LIGHT}${classes}${AIR}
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
  if (near <= 0.0 && c <= 0.0) { o = vec4(0.0, 0.0, 0.0, float(paintSky(normalize(relPos((vec2(px) + 0.5) * uRes.zw, SKY_DEPTH))).x > 1.0 + RAGGED ? C_REAL : C_SKY) / 255.0); return; }
  int side = near < c * 1.02 ? 0 : near == l ? 1 : near == r ? 2 : near == b ? 3 : 4;
  vec3 rel = relPos((vec2(px) + 0.5) * uRes.zw, texelFetch(tDepth, c > 0.0 ? px : near == l ? pl : near == r ? pr : near == b ? pb : pt, 0).r);

  vec4 g2 = texelFetch(tG2, px, 0); int model = int(g2.a * 255.0);
  vec4 g1 = texelFetch(tG1, px, 0); vec3 n = octDecode(g1.xy); float lift = step(n.y, 0.93) * step(0.05, length(n.xz));
  if (c > 0.0 && model == MODEL_TOON) { o = vec4(0.0, 0.0, 0.0, float(C_KEEP) / 255.0); return; }
  vec2 level = c > 0.0 ? paintLevel(rel, normalize(n.xz + 1e-6) * lift, lift) : paintSky(normalize(rel));
  if (level.x > 1.0 + RAGGED && level.y > 0.99) { o = vec4(0.0, 0.0, 0.0, float(C_REAL) / 255.0); return; }        // nothing left of the drawing
  vec4 a0 = texelFetch(tG0, px, 0);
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

  float weak = air(rel);
  e *= weak * mix(1.0, 0.6, smoothstep(0.25, 1.2, fine));
  if (c <= 0.0) { o = vec4(e, 0.0, float(C_SKY + 32 * side) / 255.0); return; }

  // tone: how much of the light of a sunlit place arrives here, and a little of the colour of the thing itself
  vec3 lit = texelFetch(tLit, px, 0).rgb, alb = a0.rgb * a0.rgb;
  float light = lum(lit) / (lum(alb) + 0.035) * uFull.x;
  float dark = 1.0 - smoothstep(0.05, 0.60, light);
  float own = 1.0 - smoothstep(0.015, 0.36, lum(alb));
  float tone = saturate(dark * 0.50 + own * (0.15 + 0.24 * dark));

  int k = int(floor(atan(n.x, -n.z) / PI * 4.0 + 0.5)) & 7, kind;
  if (model == MODEL_WATER) kind = C_WATER;
  else if (model == MODEL_FOLIAGE) kind = C_LEAF;
  else if (g1.w > 0.5) kind = C_MOVING;
  else if (n.y > 0.93) { kind = C_FLAT; tone = saturate(dark * 0.52 + own * (0.05 + 0.30 * dark)); }
  else if (model == MODEL_GLASS) { kind = C_GLASS + k; tone = max(tone, 0.66 + 0.26 * dark); }
  else kind = (n.y > 0.35 ? C_ROOF : C_WALL) + k;
  // even a sunlit wall gets a few loose strokes here and there
  vec3 w = rel + uCam.xyz; tone = max(tone, 0.24 * smoothstep(0.62, 0.8, vnoise(vec2(w.x + w.z, w.y * 1.6 + w.x - w.z) * 0.16)));
  o = vec4(e, tone * weak, (float(kind + 32 * side) + 0.25) / 255.0);
}`;

// ---- shared by the drawing and the single strokes ----
const HAND = `
uniform vec4 uCurve[${CURVE / 4 + 1}], uView[${CURVE / 4 + 1}];                    // tone curve: screen -> log2 of the light, and the other way
uniform vec4 uPen;                                                 // metres per pixel at 1 m, size of strokes, clock of the redrawing, share of the second ground direction
uniform vec4 uSheet;                                               // size of the finished picture, one over the size of the trace texture
uniform vec3 uPaper, uLead;
uniform sampler2D tTrace, tGrain; uniform highp sampler2D tDepth;
vec3 light(vec3 c) {                                               // colour on the screen -> light before the tone curve
  vec3 x = clamp(c, 0.0, 1.0) * ${CURVE}.0; ivec3 i = min(ivec3(x), ${CURVE - 1}), j = i + 1; vec3 f = x - vec3(i);
  vec3 a = vec3(uCurve[i.x >> 2][i.x & 3], uCurve[i.y >> 2][i.y & 3], uCurve[i.z >> 2][i.z & 3]), b = vec3(uCurve[j.x >> 2][j.x & 3], uCurve[j.y >> 2][j.y & 3], uCurve[j.z >> 2][j.z & 3]);
  return exp2(mix(a, b, f));
}
vec3 shown(vec3 c) {                                               // light -> colour on the screen
  vec3 x = clamp((log2(max(c, 1e-4)) - ${LOW.toFixed(1)}) / ${(HIGH - LOW).toFixed(1)}, 0.0, 1.0) * ${CURVE}.0; ivec3 i = min(ivec3(x), ${CURVE - 1}), j = i + 1; vec3 f = x - vec3(i);
  vec3 a = vec3(uView[i.x >> 2][i.x & 3], uView[i.y >> 2][i.y & 3], uView[i.z >> 2][i.z & 3]), b = vec3(uView[j.x >> 2][j.x & 3], uView[j.y >> 2][j.y & 3], uView[j.z >> 2][j.z & 3]);
  return mix(a, b, f);
}
vec4 four(uint h) { return vec4(h & 255u, (h >> 8u) & 255u, (h >> 16u) & 255u, h >> 24u) / 255.0; }
vec4 trace(vec2 px) { return texture(tTrace, px * uSheet.zw); }
float margin(vec2 sheet, float noise) { vec2 q = min(sheet, uSheet.xy - sheet) / uSheet.y; return smoothstep(0.0, 0.11, min(q.x, q.y) + (noise - 0.5) * 0.09); }
vec2 onSheet(vec2 px) { return (px - uScale.zw) * uRes.zw * uSheet.xy; }                      // place in the finished picture
// Graphite on paper: p pressure, g height of the paper's grain.  Light strokes only touch the peaks, strong ones fill the valleys.
float rub(float p, float g) { p = saturate(p); return p * mix(0.35 + 1.15 * g * g, 1.0, p * p); }
`;

// ---- second pass: the drawing ----
const DRAW_FS = `${COMMON}${classes}${HAND}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tLit; uniform vec4 uStroke[${FRAMES * 3}];
${PAINT}
const ivec2 NEXT[5] = ivec2[](ivec2(0), ivec2(-1, 0), ivec2(1, 0), ivec2(0, -1), ivec2(0, 1));

vec3 P, Dx, Dy; float S;                                           // the point, its change from pixel to pixel, size of the strokes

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

// The paint at this pixel.  x: covered, y: strength of the colour, z: pigment gathered at the edge, w: wet paper in front of it
vec4 wash(int kind, bool sky, float grain) {
  float lift = kind >= C_WALL ? 1.0 : 0.0, az = float(kind & 7) * PI * 0.25; vec2 face = vec2(sin(az), -cos(az)) * lift;
  vec2 level = sky ? paintSky(normalize(P)) : paintLevel(P, face, lift); float q = level.x;
  if (q < 0.5 - RAGGED - 0.1) return vec4(0.0);
  // the edge: tongues of some metres, smaller ones, and the bristles of the brush (upwards on walls)
  vec3 at = P + uCam.xyz; vec2 m = lift > 0.0 ? vec2(-face.y * at.x + face.x * at.z, at.y) : at.xz, d;
  if (sky) { vec3 v = normalize(P); m = vec2(atan(v.x, -v.z), asin(clamp(v.y, -1.0, 1.0)) * 1.6) * 60.0; }
  float big = texture(tGrain, m / 72.0).g, small = texture(tGrain, m / 15.0).b, hair = texture(tGrain, lift > 0.0 ? m.yx / 11.0 : m / 11.0).a;
  q += (big - 0.5) * 0.17 + (small - 0.5) * 0.075 + (hair - 0.5) * 0.06;
  // drops thrown ahead of the edge
  vec2 cell = floor(m / 0.7); vec4 r = four(pcg(uint(int(cell.x) * 7919 ^ int(cell.y) * 104729))); d = (fract(m / 0.7) - 0.3 - 0.4 * r.xy) * 0.7;
  float drop = sky ? 0.0 : smoothstep(0.40, 0.50, q + (r.z - 0.5) * 0.12) * step(0.62, r.w) * (0.05 + 0.12 * r.z * r.z) - length(d);
  float slope = max(length(vec2(dFdx(q), dFdy(q))), 1e-5), e = (q - 0.5) / slope, e2 = drop / max(length(vec2(dFdx(drop), dFdy(drop))), 1e-5);
  float in1 = smoothstep(-0.8, 0.8, e), in2 = step(0.0, drop) * smoothstep(-0.2, 1.0, e2), thick = 1.6 * S;
  float strong = 0.30 + 0.70 * smoothstep(0.5, 0.93, q) * smoothstep(0.05, 1.0, level.y);
  float rim = in1 * exp(-sq(max(e, 0.0) / (2.2 * thick))) + 0.45 * in1 * exp(-(q - 0.5) / 0.03); rim = max(rim, in2 * exp(-e2 / thick)) * (0.6 + 0.8 * small);
  return vec4(max(in1, in2), in1 > 0.0 ? strong : 0.42, rim * (1.0 - smoothstep(0.6, 1.0, strong)), smoothstep(0.42, 0.5, q));
}

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy); S = uPen.y;
  vec4 e0 = texelFetch(tTrace, px, 0); int code = int(e0.a * 255.0 + 0.1), kind = code & 31, side = code >> 5;
  vec3 real = texelFetch(tLit, px, 0).rgb;
  if (kind == C_KEEP || kind == C_REAL) { o = vec4(real, 1.0); return; }
  ivec2 np = px + NEXT[side]; float d = texelFetch(tDepth, np, 0).r;
  P = relPos((vec2(np) + 0.5) * uRes.zw, d); Dx = dFdx(P); Dy = dFdy(P); bool sky = kind == C_SKY;

  // paper, in the place of the finished picture; the drawing loosens towards the margin of the page
  vec2 sheet = onSheet(gl_FragCoord.xy);
  vec4 paper = texture(tGrain, sheet / 256.0), blot = texture(tGrain, sheet / 1900.0);
  float grain = paper.r, D = 0.0, T = e0.b, page = margin(sheet, blot.g);
  int f = kind >= C_ROOF ? (${DIRS} + kind - C_ROOF) * 3 : kind >= C_GLASS ? (kind - C_GLASS) * 3 : kind >= C_WALL ? (kind - C_WALL) * 3 : ${2 * DIRS * 3};

  // tone: the side of the pencil, then fine strokes, then a second direction where it is darkest
  if (!sky) {
    float broad = strokes(f, page, 11.0, 12.0, 4.5 * S, 10.0, 5u), a = strokes(f, page, 5.4, 1.75, 0.6, 9.0, 11u), b = strokes(f + 1, page, 5.4, 1.6, 0.55, 5.0, 77u);
    float t2 = smoothstep(0.6, 0.92, T);
    D = 1.0 - (1.0 - rub(broad * (0.22 + 0.45 * T), mix(grain, blot.a, 0.2)) * 0.7) * (1.0 - rub(a * (0.62 + 0.5 * T), grain) * 0.8) * (1.0 - rub(b * t2, grain) * 0.8);
  }

  // outlines: the trace is read a little beside its place, with an offset that belongs to the place in the world
  vec4 A = uStroke[f * 3 + 6], B = uStroke[f * 3 + 7]; vec2 hi = uStroke[f * 3 + 8].xy;
  vec2 g = vec2(dot(P, B.xyz) + B.w, dot(P, A.xyz) + A.w), gp = vec2(length(vec2(dot(Dx, B.xyz), dot(Dy, B.xyz))), length(vec2(dot(Dx, A.xyz), dot(Dy, A.xyz))));
  vec2 s0 = exp2(floor(log2(clamp(gp, 1e-5, 8.0) * 26.0 * S))) * 16.0, s1 = s0 * 4.0;    // size of the noise in metres, across and along a line
  vec4 up = texture(tGrain, vec2(g.x / s0.x + fract(hi.y / s0.x), g.y / s1.y + fract(hi.x / s1.y)));
  vec4 ac = texture(tGrain, vec2(g.y / s0.y + fract(hi.x / s0.y), g.x / s1.x + fract(hi.y / s1.x)) + 0.37);
  float lu = trace(gl_FragCoord.xy + vec2((up.g - 0.5) * 3.0 * S, 0.0)).r * mix(0.45, 1.25, up.b), la = trace(gl_FragCoord.xy + vec2(0.0, (ac.g - 0.5) * 3.0 * S)).g * mix(0.45, 1.25, ac.b);
  float line = max(lu * smoothstep(0.02, 0.3, up.b + T), la * smoothstep(0.02, 0.3, ac.b + T));
  D = 1.0 - (1.0 - D) * (1.0 - rub(line * mix(0.35, 1.0, page), grain) * 0.95);

  vec3 sheetColour = uPaper * (1.0 - 0.016 * (0.5 - grain) - 0.012 * (blot.g - 0.5)), c = mix(sheetColour, uLead, D * 0.92);
  vec4 w = wash(kind, sky, grain);
  if (w.x > 0.0) {
    // Watercolour over the drawing: transparent colour on white paper, pale at first, with more pigment where the wash ends.
    vec3 full = shown(real), pale = pow(full / 0.95, vec3(w.y * (1.0 + 0.5 * (grain - 0.5) * (1.0 - w.y)))); float grey = lum(pale);
    pale = sheetColour * max(grey + (pale - grey) * (1.0 + 0.7 * (1.0 - w.y)), 0.0) * (1.0 - 0.30 * w.z);
    c = mix(c, pale * (1.0 - D * 0.85 * (1.0 - w.y)), w.x);
    float all = smoothstep(0.7, 1.0, w.y) * w.x; o = vec4(mix(light(mix(c, full, all)), real, smoothstep(0.98, 1.0, all)), 1.0);
  } else o = vec4(light(c * (1.0 - 0.04 * w.w)), 1.0);
}`;

// ---- strokes along the edges of buildings ----
// Each line of pencil_lines.js becomes up to two strokes: a quad in the plane of the picture that runs a little past the ends of the
// edge.  Whether it is hidden is read from the depth buffer at the middle of the stroke, so that the parts beside the edge show too.
const LINE_VS = `${COMMON}
uniform highp usampler2D tLines; uniform vec3 uOrigin; uniform vec4 uPen; uniform float uFar;
out vec2 vAt; flat out vec4 vLine, vHand; flat out vec3 vP0, vP1; flat out vec3 vDir; flat out uint vSeed;
float s16(uint v) { return float(int(v) - (v > 32767u ? 65536 : 0)); }
vec4 four(uint h) { return vec4(h & 255u, (h >> 8u) & 255u, (h >> 16u) & 255u, h >> 24u) / 255.0; }
const vec2 CORNER[6] = vec2[](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));
void main() {
  int i = gl_VertexID / 12, k = gl_VertexID - i * 12; bool again = k > 5; vec2 corner = CORNER[again ? k - 6 : k];
  uvec4 a = texelFetch(tLines, ivec2((i * 2) & 255, (i * 2) >> 8), 0), b = texelFetch(tLines, ivec2((i * 2 + 1) & 255, (i * 2 + 1) >> 8), 0);
  vec3 p0 = vec3(s16(a.x) * 0.02, float(a.z) * 0.01, s16(a.y) * 0.02) + uOrigin, p1 = vec3(s16(b.x) * 0.02, float(b.z) * 0.01, s16(b.y) * 0.02) + uOrigin;
  uint flags = b.w; bool heavy = (flags & 4u) != 0u; gl_Position = vec4(2.0, 2.0, 2.0, 1.0);          // outside: not drawn
  float reach = distance((p0 + p1) * 0.5, vec3(0.0)); if (reach > uFar + distance(p0, p1) * 0.5) return;
  uint h = pcg(a.w + uint(i) * 65536u + (again ? 7u : 0u)); vec4 r = four(h), q = four(pcg(h));
  if (again && (r.w > (heavy ? 0.65 : 0.35) || (flags & 3u) != 0u)) return;                           // some lines are drawn twice
  vec3 start = p0; vec4 c0 = vVP * vec4(p0, 1.0), c1 = vVP * vec4(p1, 1.0); const float N = 0.2;
  if (c0.w < N && c1.w < N) return;
  if (c0.w < N) { float t = (N - c0.w) / (c1.w - c0.w); c0 = mix(c0, c1, t); p0 = mix(p0, p1, t); } else if (c1.w < N) { float t = (N - c1.w) / (c0.w - c1.w); c1 = mix(c1, c0, t); p1 = mix(p1, p0, t); }
  vec2 s0 = (c0.xy / c0.w * 0.5 + 0.5) * uRes.xy, s1 = (c1.xy / c1.w * 0.5 + 0.5) * uRes.xy, d = s1 - s0; float len = length(d), S = uPen.y;
  if (len < 5.0 * S) return;
  d /= len; vec2 n = vec2(-d.y, d.x);
  // the hand: ends run past the corner, more boldly now and then, and miss the edge by a hair
  vec2 past = (vec2(3.0) + vec2(q.x, q.y) * 9.0 + step(0.8, vec2(q.z, q.w)) * 16.0) * S * min(1.0, len / (60.0 * S));
  if ((flags & 1u) != 0u) past.x = 0.5; if ((flags & 2u) != 0u) past.y = 0.5;
  float miss = (again ? 1.7 : 0.7) * S; bool curved = (flags & 3u) != 0u; vec2 off = curved ? vec2(0.0) : (r.xy - 0.5) * 2.0 * miss;
  float wide = (heavy ? 1.75 : 1.25) * mix(1.0, 0.7, smoothstep(0.25, 1.0, reach / uFar)) * (again ? 0.8 : 1.0) * (0.85 + 0.3 * r.z) * S;
  float along = mix(-past.x, len + past.y, corner.x), across = (corner.y - 0.5) * 2.0 * (wide * 0.5 + 3.5 * S + miss);
  gl_Position = vec4((s0 + d * along + n * across) * uRes.zw * 2.0 - 1.0, 0.5, 1.0);
  vAt = vec2(along, across); vLine = vec4(len, 1.0 / c0.w, 1.0 / c1.w, wide); vHand = vec4(past, off); vP0 = p0; vP1 = p1; vDir = vec3(d, distance(start, p0)); vSeed = h;
}`;
const LINE_FS = `${COMMON}${HAND}${AIR}
in vec2 vAt; flat in vec4 vLine, vHand; flat in vec3 vP0, vP1; flat in vec3 vDir; flat in uint vSeed; layout(location = 0) out vec4 o;
uniform float uFar;
${PAINT}
void main() {
  float S = uPen.y, len = vLine.x, a = vAt.x, on = clamp(a, 1.0, max(len - 1.0, 1.0)), u = on / len, iw = mix(vLine.y, vLine.z, u), t = u * vLine.z / iw;
  vec3 p = mix(vP0, vP1, t); vec2 n = vec2(-vDir.y, vDir.x), mid = gl_FragCoord.xy - n * vAt.y - vDir.xy * (a - on);
  float d = texelFetch(tDepth, clamp(ivec2(mid), ivec2(0), ivec2(uRes.xy) - 1), 0).r, seen = d == SKY_DEPTH ? 1.0 : 1.0 - smoothstep(1.01, 1.03, 1.0 / (viewZ(d) * iw));
  if (seen <= 0.0) discard;
  // tremble: slow over some fifty pixels, and one long bow.  The noise is fixed to the metres along the edge.
  float metres = distance(vP0, vP1), step1 = exp2(floor(log2(max(metres / len, 1e-4) * 40.0 * S))) * 16.0; vec4 r = four(pcg(vSeed + 91u)), b = four(pcg(vSeed + uint(uPen.z + r.w)));
  vec4 noise = texture(tGrain, vec2((vDir.z + t * metres) / step1 + r.x, r.y + b.x * 0.02));
  float middle = mix(vHand.z, vHand.w, u) + (noise.g - 0.5) * 1.9 * S + (r.z - 0.5) * 4.0 * S * u * (1.0 - u) * min(1.0, len / (200.0 * S)), dist = abs(vAt.y - middle);
  float ends = smoothstep(-vHand.x, -vHand.x + 7.0 * S, a) * smoothstep(len + vHand.y, len + vHand.y - 7.0 * S, a);
  float accent = 0.72 + 0.4 * sq(2.0 * u - 1.0), tone = trace(mid).b;
  float press = ends * accent * mix(0.45, 1.15, noise.b) * mix(0.75, 1.0, tone * 2.0) * seen * (1.0 - smoothstep(0.7, 1.0, length(p) / uFar)) * air(p);
  vec2 sheet = onSheet(gl_FragCoord.xy); press *= mix(0.4, 1.0, margin(sheet, texture(tGrain, sheet / 1900.0).g));
  float w = vLine.w * (0.75 + 0.35 * press), ink = press * (1.0 - smoothstep(w * 0.5 - 0.5, w * 0.5 + 0.6, dist));
  ink *= 1.0 - smoothstep(0.5, 0.85, paintLevel(p, vec2(0.0), 1.0).x);
  if (ink <= 0.003) discard;
  ink = rub(ink, texture(tGrain, sheet / 256.0).r) * 0.92;
  o = vec4(light(mix(uPaper, uLead, ink)) / light(uPaper), 1.0);   // multiplied with what is there
}`;

export class Pencil {
  name = 'pencil';

  constructor(g) { this.g = g; this.frames = new Float32Array(FRAMES * 12); this.curve = null; this.lines = new Map(); this.busy = null; }

  init(g) {
    const { gpu } = g, gl = gpu.gl;
    this.p = { trace: gpu.program('pencilTrace', FULLSCREEN_VS, TRACE_FS), draw: gpu.program('pencilDraw', FULLSCREEN_VS, DRAW_FS), line: gpu.program('pencilLine', LINE_VS, LINE_FS) };
    this.grain = gpu.texture({ format: gl.RGBA8, w: GRAIN, h: GRAIN, levels: Math.log2(GRAIN) + 1, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT });
    gl.bindTexture(gl.TEXTURE_2D, this.grain.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GRAIN, GRAIN, gl.RGBA, gl.UNSIGNED_BYTE, grainTexture()); gl.generateMipmap(gl.TEXTURE_2D);
    g.renderer.hooks.pencil = (r, lit) => this.sketch(r, lit);
    this.worker = new Worker(new URL('./pencil_lines.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this.receive(e.data); this.worker.onerror = (e) => { throw new Error('Pencil worker: ' + e.message); };
  }

  // The edges of the houses near the camera, one region at a time.
  get far() { return this.g.renderer.q.near * 1.5; }
  update(g) {
    this.done = true;
    if (!g.paint || g.paint.outside <= 0) return;
    for (const key of this.lines.keys()) if (g.city.regions.get(key)?.solid !== this.lines.get(key).solid) this.drop(key);
    for (const [key, r] of g.city.regions) {
      if (r.state !== 'ready' || !r.solid.walls || this.lines.has(key) || g.city.distance(r.x, g.cam.pos) > this.far) continue;
      this.done = false;
      if (this.busy) return;
      this.busy = { key, solid: r.solid, center: r.center }; this.worker.postMessage({ key, walls: r.solid.walls, roofs: r.solid.roofs });
      return;
    }
  }
  receive({ key, data, tiles }) {
    const { gpu } = this.g, gl = gpu.gl, rows = Math.max(1, Math.ceil(data.length / 1024)), full = new Uint16Array(rows * 1024); full.set(data);
    const tex = gpu.texture({ format: gl.RGBA16UI, w: 256, h: rows, filter: gl.NEAREST });
    gl.bindTexture(gl.TEXTURE_2D, tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, rows, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, full);
    this.lines.set(key, { tex, tiles, solid: this.busy.solid, center: this.busy.center }); this.busy = null;
  }
  drop(key) { this.g.gpu.free(this.lines.get(key).tex); this.lines.delete(key); }

  strokes(r, set) {
    const { gpu, cam, city } = this.g, gl = gpu.gl, u = gpu.use(this.p.line), far = this.far, view = r.view;
    set(u); gl.uniform1f(u.uFar, far); gl.uniform1i(u.tLines, 6);
    gl.enable(gl.BLEND); gl.blendFunc(gl.DST_COLOR, gl.ZERO); gl.bindVertexArray(gpu.emptyVao); gl.disable(gl.CULL_FACE);
    for (const [key, m] of this.lines) {
      const region = city.regions.get(key); if (!region || region.dist > far) continue;
      const bits = city.visible(region, view); let run = null;
      gpu.bind(6, m.tex); gl.uniform3f(u.uOrigin, m.center[0] - cam.pos[0], -cam.pos[1], m.center[1] - cam.pos[2]);
      const flush = () => { if (run) gpu.arrays(gl.TRIANGLES, run[0] * 12, run[1] * 12); run = null; };
      m.tiles.forEach(([first, n], t) => {
        const b = region.box[t], near = Math.hypot(Math.max(b[0] - cam.pos[0], 0, cam.pos[0] - b[3]), Math.max(b[2] - cam.pos[2], 0, cam.pos[2] - b[5])) < far;
        if (!n || !near || !(bits >> t & 1)) return;
        if (run && run[0] + run[1] === first) run[1] += n; else { flush(); run = [first, n]; }
      });
      flush();
    }
    gl.disable(gl.BLEND); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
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
      tex(u, 'tDepth', 0, T.depth); tex(u, 'tLit', 1, lit); tex(u, 'tFine', 2, paint.fine); tex(u, 'tCoarse', 3, paint.coarse); gl.uniform4f(u.uCoarse, -WORLD.x / WORLD.w, -WORLD.z / WORLD.h, 1 / WORLD.w, 1 / WORLD.h);
      gl.uniform1f(u.uSkyPaint, paint.sky);
    };
    const hand = (u) => {
      common(u); tex(u, 'tTrace', 4, this.trace); tex(u, 'tGrain', 5, this.grain);
      gl.uniform4fv(u.uCurve, this.curve); gl.uniform4fv(u.uView, this.view); gl.uniform4f(u.uSheet, r.W, r.H, 1 / r.aw, 1 / r.ah);
      gl.uniform3f(u.uPaper, 0.949, 0.938, 0.912); gl.uniform3f(u.uLead, 0.15, 0.165, 0.195);
    };
    full(this.fb, r.w, r.h, this.p.trace, (u) => { common(u); tex(u, 'tG0', 4, T.g0); tex(u, 'tG1', 5, T.g1); tex(u, 'tG2', 6, T.g2); gl.uniform4f(u.uFull, 1 / (sun * 0.8 + sky), 0, 0, 0); });
    full(r.fb.hdr2, r.w, r.h, this.p.draw, (u) => { hand(u); gl.uniform4fv(u.uStroke, this.frames); });
    this.strokes(r, hand);
    return true;
  }

  // The drawing is defined by its colours on the screen, but it is made before the tone curve.  So the curve is measured once:
  // a row of greys goes through the renderer's last step, and the result is turned round.  Log2 of the light for 33 levels.
  measure(r) {
    const { gpu } = this.g, gl = gpu.gl, n = 256, lo = LOW, hi = HIGH, src = gpu.texture({ format: gl.RGBA16F, w: n, h: 1, filter: gl.NEAREST }), dst = gpu.texture({ format: gl.RGBA8, w: n, h: 1 }), fb = gpu.target([dst]);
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
    this.view = Float32Array.from({ length: CURVE + 4 }, (_, k) => out[Math.min(n - 1, Math.round(k / CURVE * (n - 1))) * 4 + 1] / 255);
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
  const w = white(), fine = blur(w, 0.55, 0.55), wide = blur(w, 1.5, 1.5), long = blur(white(), 4, 0.5);
  put(0, fine.map((v, i) => v - 0.9 * wide[i] + 0.2 * long[i]));
  put(1, blur(white(), 7, 7)); put(2, blur(white(), 7, 7)); put(3, blur(white(), 11, 0.9));
  return out;
}
