// Shaders of the pencil drawing.  Three programs: `trace` finds edges and tones, `draw` puts paper, strokes and paint on the sheet,
// `line` draws the edges of the houses near by as single strokes.  An overview is in docs/PENCIL.md
import { COMMON, GBUFFER_IN, LIGHT } from '../core/glsl.js';
import { FOG_LAYERS, SKY_PICTURE } from './sky.js';
import { LOW as SEA, UP } from '../game/paint.js';

export const DIRS = 8;                                             // directions of walls and roofs: every 45 degrees
export const SETS = 2 * DIRS + 2;                                  // walls, roofs, ground for two neighbouring directions of the camera
export const FRAMES = SETS * 3;                                    // each with two directions of strokes and one plain grid
export const CURVE = 32;                                           // steps of the measured tone curve
export const LOW = -9, HIGH = 5;                                   // range of the curve, log2 of the light
const GROUND = 2 * DIRS * 3;                                       // first frame of the ground

// Classes of surfaces in the alpha channel of the trace
const CLASS = { sky: 0, keep: 1, flat: 2, leaf: 3, water: 4, moving: 5, real: 6, wall: 8, glass: 16, roof: 24 };
const classes = Object.entries(CLASS).map(([k, v]) => `#define C_${k.toUpperCase()} ${v}\n`).join('');

// ---- how real a place is ----
// x: how far the paint has come: 0.5 is its edge, about 1.1 and more is real.  y: the same for the paint that has dried; it follows.
// Walls, roofs and trees (lift 1) take paint from farther away than the ground, and more so the higher they are: from 5.5 m at the foot
// of a wall and 9.5 m at 20 m height.  Walls look at the ground 0.8 m in front of them (face: their direction).  So a splat on the street
// colours the houses beside it up to the roof, if it is large enough: the map knows how high each splat reaches.  Fresh paint climbs.
// z: whitewash, where paint has been covered (game/paint.js); under it the drawing is back.  w: metres above the street, to within a metre or two.
const PAINT = `
uniform sampler2D tFine, tCoarse; uniform vec4 uCoarse; uniform float uSkyPaint;
vec4 paintLevel(vec3 rel, vec2 face, float lift) {
  vec2 p = rel.xz + uCam.xz + face * 0.8, m = abs((p - uPaint.xy) * uPaint.z - 0.5);
  vec4 f = texture(tFine, p * uPaint.z); float far = smoothstep(0.44, 0.49, max(m.x, m.y));
  if (far > 0.0) f = mix(f, vec4(vec2(texture(tCoarse, p * uCoarse.zw + uCoarse.xy).r), 1.0 / 255.0, 1.0), far);
  float lime = max(f.g - f.r, 0.0); f.g = min(f.g, f.r);
  float base = f.b * 255.0, above = rel.y + uCam.y - ${SEA}.0 - ${UP}.0 * base, h = abs(above), dried = f.g / max(f.r, 0.01);
  if (base > 1.5) lift = max(lift, smoothstep(2.0, 4.5, above));      // floors of balconies, flat roofs
  vec2 v = f.rg; v += smoothstep(0.0, 0.1, v) * (lift * 0.28 + min(h * 0.01, 0.2)) * (1.0 - smoothstep(0.2, 0.45, lime));
  v = 0.5 + (v - 0.5) * mix(vec2(1.0), vec2(1.7 + 1.3 * lift), step(0.5, v));                 // inside: as steep on walls as on the ground
  float top = f.a > 0.99 ? 9.0 : 0.5 + (f.a * 255.0 - h) / 8.0, climb = base < 0.5 ? 9.0 : 0.5 + (4.0 + 60.0 * dried * dried / (1.002 - dried) - h) / 12.0;
  return vec4(max(min(vec2(max(min(v.x, climb), v.y), v.y), top), 0.0) + 1.6 * (1.0 - uPaint.w), lime * uPaint.w, above);
}
// The sky takes colour when enough of the ground around the player has it: from the horizon upwards.
vec4 paintSky(vec3 dir) { return vec4(vec2(uSkyPaint * 2.1 - 0.1 - 0.5 * saturate(dir.y)), 0.0, 0.0); }
const float REAL = 1.25;                                           // above this level nothing of the drawing is left
`;

// Far things are drawn with a lighter hand, and disappear in the paper where haze and fog would hide them.
const AIR = `${FOG_LAYERS}
float air(vec3 rel) { float dist = max(length(rel), 0.01); return mix(0.24, 1.0, exp(-dist / 620.0)) * airPass(rel / dist, dist); }
`;

// ---- first pass: outlines, tone and kind of surface ----
// r: edges that run upwards on the screen, g: edges that run across, b: tone (0.5 paper, 1 darkest, 0 brightest lamp light),
// a: class + 32 * neighbour that is nearer
export const TRACE_FS = `${COMMON}${GBUFFER_IN}${LIGHT}${classes}${AIR}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tLit;
uniform vec4 uPen, uFull;                                          // uFull: one over the light of a sunlit place, share of the night
${PAINT}
float iz(ivec2 p) {                                                // one over the distance: a straight line across every plane
  float d = texelFetch(tDepth, p, 0).r;
#if REVERSED_Z
  return d;
#else
  return 1.0 - d;
#endif
}
#if REVERSED_Z
#define RAW(v) (v)
#else
#define RAW(v) (1.0 - (v))
#endif
int modelAt(ivec2 p) { return int(texelFetch(tG2, p, 0).a * 255.0 + 0.5) & 7; }                      // the other bits: see core/glsl.js
bool leaf(ivec2 p) { return modelAt(p) == MODEL_FOLIAGE; }
float differ(vec3 a, vec3 b) { vec3 d = abs(a - b); return max(d.r, max(d.g, d.b)) / (0.35 + max(max(a.r, b.r), max(a.g, b.g))); }
void put(vec2 edges, float tone, int kind, int side) { o = vec4(edges, tone * 0.5 + 0.5, float(kind + 32 * side) / 255.0); }

float skyTone(vec3 dir, ivec2 px) {                                // dark undersides of clouds, a few strokes in the blue, at night moon and glow
  vec3 lit = texelFetch(tLit, px, 0).rgb; vec2 q = vec2(atan(dir.x, -dir.z), dir.y) * 3.0; float n = vnoise(q * vec2(1.0, 2.2) + 7.0) * 0.65 + vnoise(q * vec2(2.3, 5.0)) * 0.35;
  float blue = 1.0 - smoothstep(0.55, 0.9, lit.r / max(lit.b, 1e-4)), grey = 1.0 - smoothstep(0.2, 0.75, lum(lit) * uFull.x);
  float day = (0.30 * blue * smoothstep(0.05, 0.4, dir.y) + 0.34 * (1.0 - blue) * grey) * smoothstep(0.46, 0.62, n);
  return mix(day, -smoothstep(0.03, 0.7, lum(lit)), uFull.y);
}

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy), lim = ivec2(uRes.xy) - 1;
  ivec2 pl = max(px - ivec2(1, 0), ivec2(0)), pr = min(px + ivec2(1, 0), lim), pb = max(px - ivec2(0, 1), ivec2(0)), pt = min(px + ivec2(0, 1), lim);
  float c = iz(px); vec2 uv = (vec2(px) + 0.5) * uRes.zw; vec3 rel = relPos(uv, RAW(c)), n = vec3(0.0, 1.0, 0.0); vec4 g1 = vec4(0.0), level = paintSky(normalize(rel)); int model = 0;
  if (c > 0.0) {
    model = modelAt(px); g1 = texelFetch(tG1, px, 0); n = octDecode(g1.xy); float lift = model == MODEL_FOLIAGE ? 1.0 : step(abs(n.y), 0.93);
    if (model == MODEL_TOON || model == MODEL_UNLIT) { put(vec2(0.0), 0.0, C_KEEP, 0); return; }                             // the hero, marks of the game
    level = paintLevel(rel, model == MODEL_FOLIAGE || lift == 0.0 ? vec2(0.0) : normalize(n.xz + 1e-6), lift);
  }
  if (level.y > REAL) { put(vec2(0.0), 0.0, C_REAL, 0); return; }                              // nothing left of the drawing
  float l = iz(pl), r = iz(pr), b = iz(pb), t = iz(pt), near = max(max(l, r), max(b, t));
  if (near <= 0.0 && c <= 0.0) { put(vec2(0.0), skyTone(normalize(rel), px), C_SKY, 0); return; }
  int side = near < c * 1.02 ? 0 : near == l ? 1 : near == r ? 2 : near == b ? 3 : 4;
  if (c <= 0.0) rel = relPos(uv, RAW(near));                       // the sky beside a thing: the line around the thing falls on it
  vec4 a0 = texelFetch(tG0, px, 0);
  float dist = c > 0.0 ? viewZ(RAW(c)) : 1e5, fine = dist * uPen.x;       // metres per pixel of the finished picture

  // outlines: steps in depth are heavy lines, corners are medium, changes of colour are thin and only drawn near by
  // A gap of one pixel is a crack, a railing far away or a tree that dissolves, but no outline: no line in it, and the pixels beside it look across it.
  float L = l, R = r, B = b, T = t;                                // (one over the distance, so larger is nearer)
  if (min(l, r) > 1.1 * c) L = R = c; else { if (l < 0.9 * c && iz(px - ivec2(2, 0)) > 0.9 * c) L = c; if (r < 0.9 * c && iz(px + ivec2(2, 0)) > 0.9 * c) R = c; }
  if (min(b, t) > 1.1 * c) B = T = c; else { if (b < 0.9 * c && iz(px - ivec2(0, 2)) > 0.9 * c) B = c; if (t < 0.9 * c && iz(px + ivec2(0, 2)) > 0.9 * c) T = c; }
  vec4 around = vec4(l, r, b, t); const vec4 ONE = vec4(1.0);         // trees dissolve in a chequered pattern: single leaves and single holes are not drawn either
  if (dot(step(max(1.1 * c, 1e-9), around), ONE) > 2.5 || (model == MODEL_FOLIAGE && dot(step(around, vec4(0.9 * c)), ONE) > 2.5)) L = R = B = T = c;
  float m = max(c, near), ex = abs(L + R - 2.0 * c) / m, ey = abs(B + T - 2.0 * c) / m;
  if (c > 0.0 && model == MODEL_STANDARD && max(ex, ey) > 0.03 && (leaf(pl) || leaf(pr) || leaf(pb) || leaf(pt))) model = MODEL_FOLIAGE;      // a twig between leaves
  vec2 e = smoothstep(vec2(0.004), vec2(0.03), vec2(ex, ey)) * mix(vec2(0.42), vec2(1.0), smoothstep(vec2(0.02), vec2(0.7), vec2(ex, ey)));
  if (c > 0.0 && model == MODEL_FOLIAGE) {                         // only around a crown, not around every leaf
    e.x *= (l <= 0.0 || !leaf(pl)) || (r <= 0.0 || !leaf(pr)) ? 0.75 : 0.55 * smoothstep(0.22, 0.5, ex);
    e.y *= (b <= 0.0 || !leaf(pb)) || (t <= 0.0 || !leaf(pt)) ? 0.75 : 0.55 * smoothstep(0.22, 0.5, ey);
  } else if (c > 0.0 && model != MODEL_WATER) {
    float corner = mix(0.6, 0.85, smoothstep(0.04, 0.015, fine)); vec3 change = n.y > 0.93 ? vec3(0.06, 0.24, 0.72) : vec3(0.07, 0.3, 0.5);       // colours on the ground differ less, and there is little else to draw: joints, cracks, painted lines
    if (r > 0.0 && R == r) { vec3 q = octDecode(texelFetch(tG1, pr, 0).xy), a = texelFetch(tG0, pr, 0).rgb;
      e.x = max(e.x, max(corner * smoothstep(0.04, 0.35, 1.0 - dot(n, q)), change.z * smoothstep(change.x, change.y, differ(a0.rgb, a)) * smoothstep(0.24, 0.07, fine))); }
    if (t > 0.0 && T == t) { vec3 q = octDecode(texelFetch(tG1, pt, 0).xy), a = texelFetch(tG0, pt, 0).rgb;
      e.y = max(e.y, max(corner * smoothstep(0.04, 0.35, 1.0 - dot(n, q)), change.z * smoothstep(change.x, change.y, differ(a0.rgb, a)) * smoothstep(0.24, 0.07, fine))); }
  }
  float weak = air(rel);
  e *= weak * mix(1.0, 0.6, smoothstep(0.25, 1.2, fine));
  if (c <= 0.0) { put(e, skyTone(normalize(relPos(uv, SKY_DEPTH)), px), C_SKY, side); return; }

  // tone: how much of the light of a sunlit place arrives here, and a little of the colour of the thing itself
  vec3 lit = texelFetch(tLit, px, 0).rgb, alb = a0.rgb * a0.rgb;
  float light = lum(lit) / (lum(alb) + 0.035), dark = 1.0 - smoothstep(0.05, 0.60, light * uFull.x), own = 1.0 - smoothstep(0.015, 0.36, lum(alb));
  float tone = saturate(dark * 0.50 + own * (0.15 + 0.24 * dark)), bright = max(smoothstep(0.06, 1.3, light), 0.26 * (1.0 - dark) * smoothstep(0.05, 0.4, lum(alb)));
  int k = int(floor(atan(n.x, -n.z) / PI * 4.0 + 0.5)) & 7, kind;
  if (model == MODEL_WATER) { kind = C_WATER; tone = 0.12 + 0.62 * (1.0 - smoothstep(0.05, 0.9, lum(lit) * uFull.x)); bright = smoothstep(0.05, 0.9, lum(lit)); }
  else if (model == MODEL_FOLIAGE) { kind = C_LEAF; tone = 0.12 + 0.46 * dark; }
  else if (g1.w > 0.5) kind = C_MOVING;
  else if (abs(n.y) > 0.93) { kind = C_FLAT; tone = saturate(dark * 0.52 + own * (0.05 + 0.30 * dark)); }
  else if (model == MODEL_GLASS) { kind = C_GLASS + k; tone = max(tone, 0.66 + 0.26 * dark); bright = smoothstep(0.15, 1.0, lum(lit)); }
  else kind = (n.y > 0.35 ? C_ROOF : C_WALL) + k;
  // even a sunlit wall gets a few loose strokes here and there
  vec3 w = rel + uCam.xyz; if (kind != C_LEAF) tone = max(tone, 0.24 * smoothstep(0.62, 0.8, vnoise(vec2(w.x + w.z, w.y * 1.6 + w.x - w.z) * 0.16)));
  if (kind == C_FLAT) tone = max(tone, 0.27 * smoothstep(0.5, 0.78, vnoise(w.xz * 0.23 + 3.0)));
  put(e, mix(tone, -bright, uFull.y) * weak, kind, side);
}`;

// ---- shared by the drawing and the single strokes ----
const HAND = `
uniform vec4 uCurve[${CURVE / 4 + 1}], uView[${CURVE / 4 + 1}];                    // tone curve: screen -> log2 of the light, and the other way
uniform vec4 uPen;                                                 // metres per pixel at 1 m, size of strokes, clock of the redrawing, share of the second ground direction
uniform vec4 uSheet;                                               // size of the finished picture, one over the size of the trace texture
uniform vec3 uPaper, uLead, uChalk; uniform vec2 uDusk;            // dark and light pencil; x: share of the night, y: outlines are drawn with 0 the dark, 1 the light one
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
float margin(vec2 sheet, float noise) { vec2 q = min(sheet, uSheet.xy - sheet) / uSheet.y; return smoothstep(0.0, 0.085, min(q.x, q.y) + (noise - 0.5) * 0.08); }
vec2 onSheet(vec2 px) { return (px - uScale.zw) * uRes.zw * uSheet.xy; }                      // place in the finished picture
// Graphite on paper: p pressure, g height of the paper's grain.  Light strokes only touch the peaks, strong ones fill the valleys.
float rub(float p, float g) { p = saturate(p); return p * mix(0.35 + 1.15 * g * g, 1.0, p * p); }
`;

// ---- second pass: the drawing ----
export const DRAW_FS = `${COMMON}${classes}${HAND}${SKY_PICTURE}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tLit, tMarks; uniform vec4 uStroke[${FRAMES * 3}]; uniform vec3 uPlace;       // uPlace: place of the camera in a block of 64 m
${PAINT}
const ivec2 NEXT[5] = ivec2[](ivec2(0), ivec2(-1, 0), ivec2(1, 0), ivec2(0, -1), ivec2(0, 1));

vec3 P, Dx, Dy; float S, Wavy = 0.0, Fixed = 1.0;                  // the point, its change from pixel to pixel, size of the strokes, bend in pixels, 1: fixed to the world

// Parallel strokes on a surface.  Their number changes with the distance so that they stay as far apart on the paper: every second
// stroke fades out before the next level starts.  Each stroke is one line of the world, so nothing slides when the camera moves.
// want: +1 draws the dark tones, -1 the light ones.
float strokes(int f, float want, float gap, float wide, float soft, float reach, uint seed) {
  vec4 A = uStroke[f * 3], B = uStroke[f * 3 + 1]; vec2 hi = uStroke[f * 3 + 2].xy * Fixed;
  float c = dot(P, A.xyz) + A.w * Fixed, a = dot(P, B.xyz) + B.w * Fixed;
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
    float off = ((r.z - 0.5) * 0.42 + (q.x - 0.5) * 0.30 + (t - 0.5) * (q.y - 0.5) * 0.7) * space + ((b.x - 0.5) * 0.7 + Wavy * sin((y * 2.0 + r.w) * 2.0 * PI)) * S;
    float d = (trace(gl_FragCoord.xy + dir * (q.z - 0.5) * 2.0 * reach * S).b * 2.0 - 1.0) * want;
    float p = smoothstep(q.w * 0.35, q.w * 0.35 + 0.5, d) * (0.85 + 0.3 * b.y) * ((i & 1) == 1 ? thin : 1.0);
    p *= smoothstep(0.0, 0.07, t) * (1.0 - 0.85 * smoothstep(0.72, 1.0, t));
    float w = wide * S * (0.8 + 0.4 * p), dist = abs((x - j) * step1 / gc - off);
    ink = max(ink, p * (1.0 - smoothstep(w * 0.5 - soft, w * 0.5 + soft, dist)));
  }
  return ink;
}

// The side of the pencil, then fine strokes, then a second direction where it is darkest.  t: tone of this pixel in the wanted sense
float hatch(int f, float want, float t, float grain, float patches) {
  if (want == 0.0) return 0.0;
  float broad = strokes(f, want, 11.0, 12.0, 4.5 * S, 10.0, 5u), a = strokes(f, want, 5.4, 1.75, 0.6, 9.0, 11u), b = strokes(f + 1, want, 5.4, 1.6, 0.55, 5.0, 77u);
  t = max(t, 0.0);
  return 1.0 - (1.0 - rub(broad * (0.22 + 0.45 * t), mix(grain, patches, 0.2)) * 0.7) * (1.0 - rub(a * (0.62 + 0.5 * t), grain) * 0.8) * (1.0 - rub(b * smoothstep(0.6, 0.92, t), grain) * 0.8);
}

// Leaves: loops from a texture that holds, for every pixel, the tone from which on it is drawn.  The depth of leaves is as rough as the
// leaves themselves, so the pattern stands on planes that face the eye, one for every 5.6 degrees: there the depth does not matter.  A
// tree that one passes gets a new plane, and with it a new drawing, a few times per second.
float scribble(float foot, float t, float grain) {
  vec3 v = normalize(P); float az = floor(atan(v.x, -v.z) * 32.0 / PI + 0.5) * PI / 32.0, el = floor(asin(clamp(v.y, -1.0, 1.0)) * 32.0 / PI + 0.5) * PI / 32.0, l = clamp(log2(foot * 300.0 * S), -4.0, 5.0), L = floor(l), size = exp2(L);
  vec3 across = vec3(cos(az), 0.0, sin(az)), up = vec3(-sin(az) * sin(el), cos(el), cos(az) * sin(el)), at = P + uPlace; vec2 m = vec2(dot(at, across), dot(at, up)) + four(pcg(uint(uPen.z))).xy * 1.2 * foot;
  vec2 ink = smoothstep(vec2(0.88 - t), vec2(1.02 - t), vec2(textureLod(tMarks, m / size, 0.0).r, textureLod(tMarks, m / (size * 2.0) + 0.5, 0.0).r));
  return rub(mix(ink.x, ink.y, l - L) * (0.6 + 0.5 * t), grain) * 0.9;
}

// Small marks on the ground near by: short dashes and dots, as one draws asphalt.  They stand still in the world and rush past the
// skater; on white paper nothing else would tell how fast he is.  m: metres, mx, my: their change from pixel to pixel
float grit(vec2 m, vec2 mx, vec2 my) {
  float foot = max(length(mx), length(my)) / S, ink = 0.0;
  for (int k = 0; k < 2; k++) {                                     // small ones and, farther away, large ones
    float size = k == 0 ? 0.30 : 1.1, near = smoothstep(0.075 * size, 0.03 * size, foot) * (k == 0 ? 1.0 : smoothstep(0.004, 0.012, foot)); if (near <= 0.0) continue;
    vec2 c = floor(m / size); vec4 r = four(pcg(uint(int(c.x) * 7919 ^ int(c.y) * 104729) + uint(k) * 977u)), q = four(pcg(uint(int(c.x) * 104729 + int(c.y) * 7919) + uint(k) * 31u));
    if (r.w > 0.62) continue;
    vec2 d = (fract(m / size) - 0.3 - 0.4 * r.xy) * size; float a = r.z * PI; vec2 u = vec2(cos(a), sin(a)), v = vec2(-u.y, u.x);
    float reach =  (q.x < 0.45 ? 0.01 : 0.12 * q.x * q.x) * size, along = dot(d, u), across = dot(d, v) + (q.y - 0.5) * along * along / size;
    float pu = length(vec2(dot(mx, u), dot(my, u))), pv = length(vec2(dot(mx, v), dot(my, v))), away = length(vec2(max(abs(along) - reach, 0.0) / max(pu, 1e-5), across / max(pv, 1e-5)));
    ink = max(ink, near * (0.25 + 0.5 * q.z) * (1.0 - smoothstep(0.45 * S, 0.45 * S + 0.8, away)));
  }
  return ink;
}

// The paint at this pixel: watercolour in three washes that lie over each other, each a little smaller than the one before it.  The first
// is pale, the second stronger, the third is reality.  The first follows the paint, the others follow it while it dries.
// x: covered, y: strength of the colour, z: pigment that has gathered at the edges, w: warm or cold pigment
vec4 wash(int kind, bool sky, float grain, vec2 level, vec2 m, vec2 mx, vec2 my) {
  bool wall = kind >= C_WALL; vec2 h = wall ? m.yx : m, hx = wall ? mx.yx : mx, hy = wall ? my.yx : my;
  vec4 big = textureGrad(tGrain, m / 72.0, mx / 72.0, my / 72.0), mid = textureGrad(tGrain, m / 15.0, mx / 15.0, my / 15.0), hair = textureGrad(tGrain, h / 11.0, hx / 11.0, hy / 11.0);
  vec4 b = big - 0.5, s = mid - 0.5; float bristle = hair.a - 0.5;
  float q0 = level.x + b.g * 0.17 + s.b * 0.08 + bristle * 0.07, q1 = level.y - 0.16 + b.b * 0.16 + s.g * 0.08 + bristle * 0.06, q2 = level.y - 0.33 - b.g * 0.1 + s.b * 0.12;
  // drops thrown ahead of the edge
  float foot = max(length(mx), length(my)), drop = 0.0, drops = 0.0;
  if (!sky && foot < 0.06) {
    vec2 cell = floor(m / 0.8); vec4 r = four(pcg(uint(int(cell.x) * 7919 ^ int(cell.y) * 104729)));
    float size = smoothstep(0.36, 0.50, q0 + (r.z - 0.5) * 0.1) * step(0.55, r.w) * (0.04 + 0.16 * r.z * r.z * r.z) * smoothstep(0.06, 0.03, foot);
    drop = size - length((fract(m / 0.8) - 0.3 - 0.4 * r.xy) * 0.8) * (0.85 + 0.3 * mid.b); drops = step(1e-3, size) * smoothstep(-0.5, 0.7, drop / max(foot, 1e-4));
  }
  // distance from the edge in pixels.  A neighbour that is already real has no value here, and the difference to it is rubbish: hence the limit
  vec2 e = (vec2(q0, q1) - 0.5) / clamp(vec2(length(vec2(dFdx(q0), dFdy(q0))), length(vec2(dFdx(q1), dFdy(q1)))), 1e-5, min(2.5 * foot, 0.35)), on = smoothstep(-0.7, 0.7, e), rim = on * exp(-e * e / sq(2.6 * S));
  // in some places the brush was too dry to fill the valleys of the paper
  on.x *= mix(1.0, smoothstep(0.35, 0.6, grain + (q0 - 0.5) * 9.0), smoothstep(0.5, 0.7, big.b));
  float strong = mix(mix(0.36, 0.68, on.y), 1.0, smoothstep(0.5, 0.74, q2)), soft = 1.0 - strong;
  float pigment = max(rim.x, 0.6 * rim.y) * (0.25 + 1.1 * mid.g) + 0.35 * on.x * exp(-max(q0 - 0.5, 0.0) / 0.035);
  if (drops > on.x) { strong = 0.45; pigment = drops * exp(-sq(drop / max(foot, 1e-4) / (1.8 * S))) * 0.8; }
  return vec4(max(on.x, drops), saturate(strong * (1.0 + soft * (0.9 * s.g + 0.5 * (grain - 0.5)))), pigment * smoothstep(0.0, 0.35, soft), b.b * soft);
}

// Whitewash on a wall, put on with a brush that is a metre wide, up and down.  Two layers of strokes that begin and end at different
// heights; where only one lies or the bristles ran dry, the wall looks through.  At the lower end it runs down in drops.
// m: metres along the wall and upwards, h: metres above the street.  x: how well it covers, y: shade, 0 in the furrows of the bristles .. 1
vec2 whitewash(float amount, vec2 m, vec2 mx, vec2 my, float h) {
  vec2 s1 = vec2(9.0, 2.6), s2 = vec2(37.0, 9.0); float foot = max(length(mx), length(my)), thick = 0.0, low = 0.0;
  vec4 hair = textureGrad(tGrain, m.yx / s1, mx.yx / s1, my.yx / s1), broad = textureGrad(tGrain, m.yx / s2, mx.yx / s2, my.yx / s2);
  for (int k = 0; k < 2; k++) {
    float u = m.x / 1.05 + 0.5 * float(k) + 0.12 * sin(m.y * 0.45 + 2.0 * float(k)), i = floor(u), f = min(u - i, 1.0 - u + i); vec4 r = four(pcg(uint(int(i) + 70000 + 5000 * k)));
    low = 2.7 * r.y * r.y - 1.2; float top = 10.5 + 5.0 * r.x;
    float body = amount * 2.0 - 0.62 + (hair.a - 0.5) * 0.6 + (broad.g - 0.5) * 0.5 + (r.z - 0.5) * 0.35 - 1.5 * smoothstep(top - 4.5, top + 0.5, h) - 1.4 * (1.0 - smoothstep(low - 0.1, low + 0.5, h)) - 0.5 * (1.0 - smoothstep(0.0, 0.07, f));
    thick += smoothstep(0.0, 0.3, body) * mix(0.55, 1.0, smoothstep(0.0, 0.2, f));
  }
  vec2 o = vec2(min(thick, 1.0) * (0.8 + 0.2 * saturate(thick - 0.7)), saturate(0.1 + 0.75 * hair.a + 0.25 * (broad.a - 0.5) + 0.1 * (thick - 1.0)));
  // runs: about half of the places every 17 cm, a finger wide, thicker at the end
  float c = m.x / 0.17, j = floor(c); vec4 q = four(pcg(uint(int(j) + 90000))); float end = low + 0.3 - 1.7 * q.y * q.y, wide = 0.011 + 0.010 * q.z + 0.010 * (1.0 - smoothstep(0.0, 0.1, h - end));
  float d = abs((c - j - 0.35 - 0.3 * q.w) * 0.17 + 0.012 * sin(m.y * 5.0 + q.y * 9.0)), run = step(0.55, q.x) * (1.0 - smoothstep(wide - 0.5 * foot, wide + 0.5 * foot, d)) * step(end, h) * step(h, low + 0.9) * smoothstep(0.35, 0.6, amount) * min(1.0, wide * 2.0 / foot);
  return run > o.x ? vec2(run, 1.0 - 0.8 * smoothstep(0.1, 1.0, d / wide)) : o;
}

float white(vec3 dir) { vec3 c = skyAt(dir, 0.1); return min(c.r, c.b) / max(max(c.r, c.b), 1e-4); }

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy); S = uPen.y;
  vec4 e0 = texelFetch(tTrace, px, 0); int code = int(e0.a * 255.0 + 0.5), kind = code & 31, side = code >> 5;
  ivec2 np = px + NEXT[side]; float d = texelFetch(tDepth, np, 0).r;
  P = relPos((vec2(np) + 0.5) * uRes.zw, d); Dx = dFdx(P); Dy = dFdy(P); vec2 sheet = onSheet(gl_FragCoord.xy);      // before the first return: neighbours need them for their differences
  if (kind == C_KEEP || kind == C_REAL) { o = vec4(texelFetch(tLit, px, 0).rgb, 1.0); return; }
  bool sky = kind == C_SKY, wall = kind >= C_WALL;

  // paper, in the place of the finished picture; the drawing loosens towards the margin of the page
  vec4 paper = texture(tGrain, sheet / 256.0), blot = texture(tGrain, sheet / 1900.0);
  float grain = paper.r, T = e0.b * 2.0 - 1.0, page = margin(sheet, blot.g), D = 0.0, L = 0.0;
  int f = kind >= C_ROOF ? (${DIRS} + kind - C_ROOF) * 3 : kind >= C_GLASS ? (kind - C_GLASS) * 3 : wall ? (kind - C_WALL) * 3 : ${GROUND};

  // paint: its level, and coordinates in the surface (metres, on walls upwards) for the shape of its edge
  float az = float(kind & 7) * PI * 0.25; vec2 face = wall ? vec2(sin(az), -cos(az)) : vec2(0.0), m, mx, my; vec4 level;
  if (sky) { vec3 v = normalize(P); m = vec2(atan(v.x, -v.z), asin(clamp(v.y, -1.0, 1.0)) * 1.6) * 60.0; mx = dFdx(m); my = dFdy(m); if (abs(mx.x) > 90.0) mx = vec2(0.0); level = paintSky(v); }
  else if (wall) { m = vec2(-face.y * (P.x + uCam.x) + face.x * (P.z + uCam.z), P.y + uCam.y); mx = vec2(-face.y * Dx.x + face.x * Dx.z, Dx.y); my = vec2(-face.y * Dy.x + face.x * Dy.z, Dy.y); level = paintLevel(P, face, 1.0); }
  else { m = P.xz + uCam.xz; mx = Dx.xz; my = Dy.xz; level = paintLevel(P, vec2(0.0), kind == C_LEAF ? 1.0 : 0.0); }
  float reach = level.x + abs(dFdx(level.x)) + abs(dFdy(level.x)); vec4 w = vec4(0.0);          // the same decision for neighbouring pixels: the edge needs their difference
  if (level.x > 0.2 || reach > 0.2) w = wash(kind, sky, grain, level.xy, m, mx, my);
  vec3 real = w.x > 0.0 || uDusk.x > 0.02 ? texelFetch(tLit, px, 0).rgb : vec3(1.0);              // pure drawing on white paper does without it
  if (w.y > 0.995 && w.x > 0.995 && level.z < 0.02) { o = vec4(real, 1.0); return; }

  // tone.  By day shadows are drawn with a dark pencil, at night lamp light with a light one, at dusk both on toned paper.
  float dark = page * step(uDusk.x, 0.98), bright = -page * step(0.02, uDusk.x), foot = max(length(Dx), length(Dy)), second = uPen.w;
  if (sky) {                                                       // strokes on a backdrop 600 m away, in sectors, and the outlines of clouds
    vec3 v = normalize(P); float turn = atan(v.x, -v.z) / PI * 4.0, k = floor(turn + 0.5), mid = 1.0 - smoothstep(0.25, 0.48, abs(turn - k)); vec3 far = P;
    P = v * 600.0; Dx = dFdx(P); Dy = dFdy(P); f = (int(k + 4.0) & 7) * 3 + 1;
    D = rub(strokes(f, dark * mid, 11.0, 12.0, 4.5 * S, 10.0, 5u) * 0.3, grain) * 0.6; D = max(D, rub(strokes(f, dark * mid, 8.0, 1.6, 0.6, 9.0, 11u) * 0.55, grain) * 0.8);
    if (bright < 0.0) L = rub(strokes(f, bright * mid, 11.0, 12.0, 4.5 * S, 10.0, 5u) * 0.8, grain) * 0.8;
    // where white turns into blue in the small picture of the sky, which has no small bumps: a few calm curves, pressed harder here and lifted there
    const float R = 0.012; vec4 way = textureGrad(tGrain, m / 75.0, mx / 75.0, my / 75.0); vec3 side = normalize(vec3(-v.z, 0.0, v.x)), up = cross(side, v), q = v + ((way.g - 0.5) * side + (way.b - 0.5) * up) * 0.02;
    vec4 a = vec4(white(q + side * R), white(q - side * R), white(q + up * R), white(q - up * R)); float steep = length(vec2(a.x - a.y, a.z - a.w)) / (2.0 * R);
    float press = smoothstep(0.30, 0.62, textureGrad(tGrain, m / 48.0 + 0.3, mx / 48.0, my / 48.0).b), off = abs(dot(a, vec4(0.25)) - 0.62) / max(steep, 1e-3) / (uPen.x * uSheet.y * uRes.w);       // pixels from the line
    float cloud = (1.0 - smoothstep(0.35 * S * press, 0.35 * S * press + 0.9, off)) * smoothstep(5.0, 11.0, steep) * press * smoothstep(0.03, 0.12, v.y);
    D = max(D, rub(cloud * 0.42, grain) * (1.0 - uDusk.x)); P = far;       // lighter than any line of a house
  } else if (kind == C_LEAF) {
    float t = 0.0; for (int k = 0; k < 8; k++) { float a = float(k) * 0.785 + 0.3, r = ((k & 1) == 0 ? 7.0 : 16.0) * S; t += trace(gl_FragCoord.xy + vec2(cos(a), sin(a)) * r).b * 0.25; }
    t = (t - 1.0) * 1.25 - 0.06;                                   // a crown has a light side, where the paper stays white, and a dark one
    foot = viewZ(d) * uPen.x * uSheet.y * uRes.w;
    if (dark > 0.0) D = scribble(foot, t * page, grain);
    if (bright < 0.0) L = scribble(foot, -t * page, grain);
  } else {
    vec3 at = P;
    if (kind == C_WATER) Wavy = 1.6;
    if (kind == C_MOVING) {                                        // drawn anew on the paper a few times per second, because the pattern would not move with the thing
      f = 12; Fixed = 0.0; P = vec3(gl_FragCoord.xy, 0.0) * 0.01 + vec3(four(pcg(uint(uPen.z * 2.0))).xy * 40.0, 0.0); Dx = vec3(0.01, 0.0, 0.0); Dy = vec3(0.0, 0.01, 0.0);
    }
    bool turning = kind == C_FLAT || kind == C_WATER; float s = turning ? 1.0 - second : 1.0;
    if (s > 0.0) { if (dark > 0.0) D = hatch(f, dark * s, T, grain, blot.a); if (bright < 0.0) L = hatch(f, bright * s, -T, grain, blot.a); }
    if (s < 1.0) { if (dark > 0.0) D = max(D, hatch(f + 3, dark * second, T, grain, blot.a)); if (bright < 0.0) L = max(L, hatch(f + 3, bright * second, -T, grain, blot.a)); }
    P = at;
    if (kind == C_FLAT) { float g = grit(m, mx, my) * page; if (dark > 0.0) D = max(D, rub(g, grain)); if (bright < 0.0) L = max(L, rub(g * 0.5, grain) * uDusk.y); }
  }

  // outlines: the trace is read a little beside its place, with an offset that belongs to the place in the world
  vec4 A = uStroke[f * 3 + 6], B = uStroke[f * 3 + 7]; vec2 hi = uStroke[f * 3 + 8].xy; Dx = dFdx(P); Dy = dFdy(P);
  vec2 g = vec2(dot(P, B.xyz) + B.w, dot(P, A.xyz) + A.w), gp = vec2(length(vec2(dot(Dx, B.xyz), dot(Dy, B.xyz))), length(vec2(dot(Dx, A.xyz), dot(Dy, A.xyz))));
  vec2 s0 = exp2(floor(log2(clamp(gp, 1e-5, 8.0) * 26.0 * S))) * 16.0, s1 = s0 * 4.0;    // size of the noise in metres, across and along a line
  vec4 up = texture(tGrain, vec2(g.x / s0.x + fract(hi.y / s0.x), g.y / s1.y + fract(hi.x / s1.y)));
  vec4 ac = texture(tGrain, vec2(g.y / s0.y + fract(hi.x / s0.y), g.x / s1.x + fract(hi.y / s1.x)) + 0.37);
  float lu = trace(gl_FragCoord.xy + vec2((up.g - 0.5) * 3.0 * S, 0.0)).r * mix(0.45, 1.25, up.b), la = trace(gl_FragCoord.xy + vec2(0.0, (ac.g - 0.5) * 3.0 * S)).g * mix(0.45, 1.25, ac.b);
  float line = rub(max(lu * smoothstep(0.02, 0.3, up.b + abs(T)), la * smoothstep(0.02, 0.3, ac.b + abs(T))) * mix(0.35, 1.0, page), grain) * 0.95;

  // on the sheet
  vec3 sheetColour = uPaper * (1.0 - mix(0.016, 0.10, uDusk.x) * (0.5 - grain) - 0.012 * (blot.g - 0.5)), full = shown(real);
  vec3 chalk = uChalk * mix(vec3(1.0), pow(real / max(max(real.r, real.g), max(real.b, 1e-4)), vec3(0.7)), 0.8);       // the light pencil takes the colour of the lamp
  vec3 c = mix(mix(sheetColour, uLead, D * 0.92), chalk, L * 0.95); c = mix(c, mix(uLead, uChalk * 0.8, uDusk.y), line * 0.92);
  vec4 lime = vec4(0.0);                                           // colour and cover
  if (level.z > 0.02 && wall) {                                    // only the outlines show through the whitewash
    vec2 q = whitewash(level.z, m, mx, my, level.w); lime.a = q.x * 0.96;
    lime.rgb = mix(mix(vec3(0.845, 0.880, 0.925), vec3(0.985, 0.988, 0.985), q.y) - 0.07 * max(T, 0.0), mix(vec3(0.34, 0.40, 0.52), vec3(0.67, 0.72, 0.79), q.y), uDusk.x);
    lime.rgb = mix(lime.rgb, mix(uLead, uPaper, uDusk.y), 0.55 * line + 0.10 * D);
  }
  if (w.x <= 0.0) { o = vec4(light(mix(c, lime.rgb, lime.a)), 1.0); return; }
  // by day transparent colour over pencil on white paper, pale at first also on dark things; on dark paper it has to cover
  vec3 pale = pow(max(full, 0.02) / 0.95, vec3(w.y * (1.0 + 0.7 * w.z) * (1.0 - 0.45 * (1.0 - w.y) * (1.0 - lum(full)))));
  float grey = lum(pale), left = 1.0 - smoothstep(0.45, 0.95, w.y);
  pale = max(grey + (pale - grey) * (1.0 + 0.8 * (1.0 - w.y) * smoothstep(0.1, 0.5, grey)), 0.0) * (1.0 + w.w * vec3(0.10, 0.0, -0.13)) * (1.0 - 0.16 * w.z);
  vec3 day = sheetColour * pale * (1.0 - max(D, line) * 0.92 * left), night = mix(c, full * (1.0 + 0.25 * w.z) + 0.02 * w.z, 0.25 + 0.75 * w.y);
  c = mix(c, mix(day, night, uDusk.x), w.x);
  float all = smoothstep(0.72, 1.0, w.y) * w.x; o = vec4(mix(light(mix(mix(c, full, all), lime.rgb, lime.a)), real, smoothstep(0.97, 1.0, all) * (1.0 - lime.a)), 1.0);
}`;

// ---- strokes along the edges of buildings ----
// Each line of pencil_lines.js becomes up to two strokes: a quad in the plane of the picture that runs a little past the ends of the
// edge.  Whether it is hidden is read from the depth buffer at the middle of the stroke, so that the parts beside the edge show too.
export const LINE_VS = `${COMMON}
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

export const LINE_FS = `${COMMON}${HAND}${AIR}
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
  float accent = 0.72 + 0.4 * sq(2.0 * u - 1.0), tone = abs(trace(mid).b * 2.0 - 1.0);
  float press = ends * accent * mix(0.45, 1.15, noise.b) * mix(0.75, 1.0, tone * 2.0) * seen * (1.0 - smoothstep(0.7, 1.0, length(p) / uFar)) * air(p);
  vec2 sheet = onSheet(gl_FragCoord.xy); press *= mix(0.4, 1.0, margin(sheet, texture(tGrain, sheet / 1900.0).g));
  float w = vLine.w * (0.75 + 0.35 * press), ink = press * (1.0 - smoothstep(w * 0.5 - 0.5, w * 0.5 + 0.6, dist));
  ink *= 1.0 - smoothstep(0.6, 1.0, paintLevel(p, vec2(0.0), 1.0).y);
  if (ink <= 0.003) discard;
  ink = rub(ink, texture(tGrain, sheet / 256.0).r) * 0.92;
  o = vec4(light(mix(uLead, uChalk * 0.8, uDusk.y)), ink);
}`;

// ---- drops that fly from a splat ----
// They leave the middle of the splat in all directions and land where the paint arrives at the same moment.  Half of them have the colour
// of the place where they land, the others one of the colours of Pamacs' cords.
export const DROPS = 260;                                          // for the largest splat
export const SPRAY_VS = `${COMMON}
uniform vec4 uSplat, uDrops; uniform vec3 uColour[5]; uniform sampler2D tLit;    // uSplat: place relative to the camera, radius; uDrops: seconds since the splat, seed, size of a pixel at 1 m
out vec2 vAt; flat out vec4 vInk; flat out vec2 vShape;            // vAt: place in the drop in units of its radius, vShape: half its length, size of a pixel in the same units
vec4 four(uint h) { return vec4(h & 255u, (h >> 8u) & 255u, (h >> 16u) & 255u, h >> 24u) / 255.0; }
const vec2 CORNER[6] = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1));
const float BLUR = 0.009;                                          // seconds of its way that a drop shows as its tail
vec3 flight(vec3 to, float high, float t) { return uSplat.xyz + to * t + vec3(0.0, 0.5 * (1.0 - t) + 4.0 * high * t * (1.0 - t), 0.0); }
void main() {
  int i = gl_VertexID / 6; vec2 c = CORNER[gl_VertexID - i * 6]; uint h = pcg(uint(i) + uint(uDrops.y) * 1024u); vec4 r = four(h), q = four(pcg(h));
  float reach = (0.2 + 0.9 * sqrt(r.y)) * uSplat.w, long1 = 0.30 + 0.45 * r.y + 0.2 * r.z, t = uDrops.x / long1; vAt = c; vInk = vec4(0.0); vShape = vec2(1.0);
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0); if (t >= 1.0) return;
  float a = (r.x + q.x / 256.0) * 2.0 * PI, high = (0.3 + 1.5 * r.w * r.w) * (0.5 + 0.09 * uSplat.w); vec3 to = vec3(cos(a), 0.0, sin(a)) * reach, p = flight(to, high, t);
  vec4 now = vVP * vec4(p, 1.0), next = vVP * vec4(flight(to, high, t + BLUR / long1), 1.0); if (now.w < 0.3 || next.w < 0.3) return;
  float size = (0.010 + 0.075 * q.y * q.y * q.y * q.y) * (0.7 + 0.02 * uSplat.w), pixel = uDrops.z * now.w, wide = max(size, 0.8 * pixel), k = 1.0 / (uDrops.z * uRes.y * 0.5);
  vec2 d = (next.xy / next.w - now.xy / now.w) * vec2(uRes.x * uRes.w, 1.0) * now.w / k; float l = length(d); d = l > 1e-5 ? d / l : vec2(1.0, 0.0);      // metres in the plane of the picture
  float tail = 1.0 + 0.5 * min(l / wide, 6.0); vShape = vec2(tail, pixel / wide); vAt = c * vec2(tail, 1.0) * (1.0 + vShape.y);
  vec2 s = (d * vAt.x + vec2(-d.y, d.x) * vAt.y) * wide * k; now.xy += s * vec2(uRes.y * uRes.z, 1.0); gl_Position = now;
  vec4 e = vVP * vec4(uSplat.xyz + to, 1.0); vec2 at = e.xy / e.w * 0.5 + 0.5; vec3 own = uColour[i % 5];
  if (i % 2 == 0 && e.w > 0.0 && all(greaterThan(at, vec2(0.0))) && all(lessThan(at, vec2(1.0)))) own = texelFetch(tLit, ivec2(at * uRes.xy), 0).rgb;
  vInk = vec4(own, min(1.0, size / wide) * smoothstep(1.0, 0.9, t));
}`;
export const SPRAY_FS = `in vec2 vAt; flat in vec4 vInk; flat in vec2 vShape; layout(location = 0) out vec4 o;
void main() {                                                      // round in front, pointed behind, darker at the rim and with a small light on top
  float k = vShape.x, x = vAt.x - (k - 1.0), u = clamp((vAt.x + k) / (2.0 * k - 1.0), 0.0, 1.0), round1 = sqrt(max(1.0 - x * x, 0.0)), wide = x > 0.0 ? round1 : mix(round1, u * u * (3.0 - 2.0 * u), smoothstep(1.0, 1.5, k));
  float a = 1.0 - smoothstep(-vShape.y, vShape.y, abs(vAt.y) - wide), shine = (1.0 - smoothstep(0.16, 0.34, length(vec2(x + 0.25, vAt.y - 0.35)))) * smoothstep(0.35, 0.15, vShape.y);
  if (a * vInk.a < 0.01) discard;
  o = vec4(mix(vInk.rgb * mix(1.12, 0.72, smoothstep(0.45, 1.0, max(abs(vAt.y) / max(wide, 0.05), length(vec2(max(x, 0.0), vAt.y))))), vec3(max(vInk.r, max(vInk.g, vInk.b)) * 1.3 + 0.15), 0.6 * shine), vInk.a * a);
}`;
