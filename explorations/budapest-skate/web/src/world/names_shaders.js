// Shaders of the lettering in the streets (names.js): the boards, the letters on them and the glow round lit signs.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { FORM, VALANCE } from './names_text.js';

export const SIGN_TEXELS = 4, SIGN_ROW = 1024;                       // texels of one sign, texels in a row of the texture
export const LIT = { none: 0, face: 1, letters: 2, halo: 3, lamp: 4 };
export const EDGE = { none: 0, inset: 1, border: 2, iron: 3 };      // iron: the cast frame of the street plates in the inner city
export const FADE = [105, 130];                                      // metres from which letters fade into the colour of their board, and where they are gone
const GLOW_REACH = 160;                                             // metres from the camera at which this light ends
const GLOW = 0.55;                                                  // metres round a lit sign on which its light falls
const f = (x) => x.toFixed(4), forms = Object.entries(FORM).map(([k, v]) => `#define F_${k.toUpperCase()} ${v}\n`).join('');

const SIGN = `${forms}
uniform vec3 uOrigin, uReach; uniform highp sampler2D tSigns;          // uReach: how far boards, street plates and small plates are seen
struct Sign { vec3 pos, N, R; vec2 half_; float out_, depth; vec3 ground, ink, edge; int form; float seed; int lit; int edging; float squeeze, sky, hang, on, wide, fade; };
vec3 unpackRgb(float c) { return toLinear(vec3(floor(c / 65536.0), floor(mod(c, 65536.0) / 256.0), mod(c, 256.0)) / 255.0); }
Sign signAt(int i) {
  ivec2 at = ivec2(i * ${SIGN_TEXELS} % ${SIGN_ROW}, i * ${SIGN_TEXELS} / ${SIGN_ROW}); vec4 a = texelFetch(tSigns, at, 0), b = texelFetch(tSigns, at + ivec2(1, 0), 0), c = texelFetch(tSigns, at + ivec2(2, 0), 0), d = texelFetch(tSigns, at + ivec2(3, 0), 0);
  Sign s; s.pos = a.xyz + uOrigin; s.N = vec3(sin(a.w), 0.0, -cos(a.w)); s.R = vec3(s.N.z, 0.0, -s.N.x); s.half_ = b.xy; s.out_ = b.z; s.depth = b.w;
  s.ground = unpackRgb(c.x); s.ink = unpackRgb(c.y); s.edge = unpackRgb(c.z); s.form = int(c.w) / 256; s.seed = mod(c.w, 256.0) / 255.0;
  int k = int(d.x); s.lit = k & 7; s.edging = k >> 3 & 3; s.hang = float(k >> 5 & 1); s.squeeze = d.y; s.sky = d.z; s.wide = d.w;
  float r = fract(s.seed * 7.31 + s.half_.x), h = uNight.w, until = s.form == F_CROSS || r > 0.88 ? 30.0 : 21.7 + 2.6 * r;                    // most go out between 21:40 and midnight; pharmacies and some others burn all night
  s.on = uNight.x * (h > 12.0 ? step(h, until) : until > 24.0 ? 1.0 : step(5.4 + 2.0 * r, h) + step(h, until - 24.0));
  float far = length(s.pos), reach = s.form < F_PLATE ? uReach.x : s.form == F_STREET || s.form == F_STOP || s.form == F_OVAL ? uReach.y : uReach.z; s.fade = smoothstep(reach, reach * 0.82, far);                    // signs come out of the wall little by little (faded())
  return s;
}`;

// ---- boards ----
// Six faces of a box, made from gl_VertexID: front, left, right, top, bottom, back.
export const BODY_VS = `${COMMON}${SIGN}
#ifndef DEPTH_ONLY
out vec2 vP; flat out vec2 vHalf; flat out vec3 vN, vR, vGround, vInk, vEdge; flat out ivec4 vWhat; flat out vec4 vNum; out vec3 vRel; flat out float vFade;
#endif
void main() {
  Sign s = signAt(gl_InstanceID); int face = gl_VertexID / 6, c = gl_VertexID % 6; vec2 q = c == 0 || c == 3 ? vec2(-1, -1) : c == 1 ? vec2(1, -1) : c == 2 || c == 4 ? vec2(1, 1) : vec2(-1, 1);
  if (s.form == F_LETTERS || s.form == F_VALANCE || s.form == F_CROSS || (face == 5 && s.hang < 0.5) || (face > 0 && s.form == F_OVAL) || s.depth <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  bool cloth = s.form == F_AWNING; float H = s.half_.y, eave = -H + ${f(VALANCE)}; vec3 l, n;                        // l: right (shares), up (metres), 0 at the wall and 1 at the front
  if (face == 0) { l = vec3(q.x, cloth ? (q.y < 0.0 ? -H : eave) : q.y * H, 1.0); n = vec3(0, 0, 1); }
  else if (face == 1 || face == 2) { float e = face == 1 ? -1.0 : 1.0, d = q.x * e < 0.0 ? 1.0 : 0.0; l = vec3(e, cloth ? (d > 0.5 ? eave - (q.y < 0.0 ? 0.02 : 0.0) : q.y < 0.0 ? eave : H) : q.y * H, d); n = vec3(e, 0, 0); }
  else if (face == 3) { l = vec3(q.x, cloth ? (q.y < 0.0 ? eave : H) : H, q.y < 0.0 ? 1.0 : 0.0); n = cloth ? normalize(vec3(0.0, s.depth, H - eave)) : vec3(0, 1, 0); }
  else if (face == 4) { l = vec3(q.x, cloth ? (q.y < 0.0 ? H : eave) - 0.015 : -H, q.y < 0.0 ? 0.0 : 1.0); n = cloth ? normalize(vec3(0.0, -s.depth, eave - H)) : vec3(0, -1, 0); }
  else { l = vec3(-q.x, q.y * H, 0.0); n = vec3(0, 0, -1); }
  vec3 rel = s.pos + s.R * l.x * s.half_.x + vec3(0, l.y, 0) + s.N * (s.out_ - s.depth * (1.0 - l.z));
  gl_Position = vVP * vec4(rel, 1.0);
#ifndef DEPTH_ONLY
  vRel = rel; vN = s.R * n.x + vec3(0, n.y, 0) + s.N * n.z; vR = s.R; vHalf = s.half_; vGround = s.ground; vInk = s.ink; vEdge = s.edge; vWhat = ivec4(s.form, s.lit, s.edging, face); vNum = vec4(s.seed, s.sky, s.on, s.depth); vFade = s.fade;
  vP = face == 0 ? vec2(l.x * s.half_.x, l.y) : face < 3 ? vec2(l.z * s.depth, l.y) : vec2(l.x * s.half_.x, l.z * s.depth);
#endif
}`;

// What the face of a board looks like at the place p (metres from its middle): used by the boards and, behind the letters, by the letters.
const BOARD = `
bool faded(float fade) { return fade < 1.0 && fade <= ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)); }                 // a sign at the end of its reach is drawn in some of the pixels only
float stroke(float d, float w, float px) { return saturate((w * 0.5 - abs(d)) / px + 0.5) * min(1.0, w / px + 0.15); }          // a line of width w at d = 0
float past(float d, float px) { return saturate(d / px + 0.5); }                                                            // 1 where d > 0
struct Board { vec3 c; float rough, metal, ao; vec2 tilt; float shine; };                                                       // tilt: of the surface to the right and upwards; shine: how brightly it is lit from inside
Board boardAt(int form, int edging, vec2 p, vec2 H, vec3 ground, vec3 ink, vec3 edge, float seed, float px) {
  Board b = Board(ground, 0.45, 0.0, 1.0, vec2(0.0), 1.0); vec2 e2 = H - abs(p); float e = min(e2.x, e2.y), k = saturate(1.4 - px * 60.0), way = e2.x < e2.y ? 1.0 : 0.0; vec2 outward = vec2(way * sign(p.x), (1.0 - way) * sign(p.y));
  vec2 at = p + seed * 91.0; float cloud = vnoise(at * vec2(1.3, 2.6)), fine = vnoise(at * 17.0);
  if (form == F_WOOD) {
    float grain = vnoise(vec2(at.x * 2.0, at.y * 70.0)); b.c *= 1.0 + k * (grain - 0.5) * 0.16; b.rough = 0.55;
    float m = past(0.055 - e, px); b.c = mix(b.c, edge, m); b.tilt = outward * (smoothstep(0.012, 0.0, e) * 0.9 - smoothstep(0.022, 0.04, e) * (1.0 - smoothstep(0.048, 0.055, e)) * 0.8) * k; b.ao = 1.0 - 0.35 * smoothstep(0.075, 0.055, e) * (1.0 - m);
    b.c = mix(b.c, ink, stroke(e - 0.072, 0.007, px) * 0.8);
  } else if (form == F_AWNING) {
    b.rough = 0.95; if (seed > 0.55 && p.y > ${f(VALANCE)} - H.y) { float w = 0.16, s = abs(fract(p.x / w * 0.5) - 0.5) * 2.0 * w; b.c = mix(b.c, vec3(0.62, 0.60, 0.54), past(s - w * 0.5, px)); }
    b.tilt = vec2(sin(p.x * 9.0 + seed * 40.0) * 0.10, 0.0) * k; b.c *= 0.86 + 0.2 * cloud; b.c *= 1.0 - 0.3 * stroke(p.y + H.y - 0.012, 0.012, px);
  } else if (form == F_LIGHTBOX || form == F_BLADE) {
    float m = past(0.028 - e, px); b.c = mix(b.c, edge, m); b.rough = 0.22 + 0.25 * m; b.shine = (1.0 - m) * mix(0.72, 1.0, smoothstep(0.0, 0.16, e)) * (0.88 + 0.12 * cloud); b.metal = 0.0;
    float joint = H.x > 1.6 ? stroke(abs(fract((p.x + H.x) / (H.x * 2.0) * ceil(H.x / 1.55)) - 0.5) * 2.0 - 1.0, 0.004, px) : 0.0; b.c *= 1.0 - 0.4 * joint; b.shine *= 1.0 - 0.5 * joint;
  } else if (form == F_STREET || form == F_NUMBER || form == F_PLATE) {
    b.rough = 0.20; float w = form == F_STREET ? 0.009 : 0.005, in_ = form == F_STREET ? 0.016 : 0.009;
    if (edging == ${EDGE.border}) b.c = mix(b.c, edge, past(w * 1.7 - e, px)); else if (edging == ${EDGE.inset}) b.c = mix(b.c, edge, stroke(e - in_, w * 0.6, px) * 0.92);
    b.tilt = outward * smoothstep(0.02, 0.0, e) * 0.35 * k;            // enamel is a little domed at the edge
    vec2 s = abs(p) - H + (form == F_STREET ? 0.022 : 0.014); float r = length(s), size = form == F_STREET ? 0.0055 : 0.0035, screw = past(size - r, px); b.c = mix(b.c, vec3(0.16, 0.15, 0.14), screw); b.rough = mix(b.rough, 0.5, screw);
    if (edging == ${EDGE.iron}) {                                    // a round bar with notches, at each corner a square with a boss
      vec2 q = H - abs(p), z = q - 0.022; float bar = past(0.027 - e, px), corner = past(0.044 - max(q.x, q.y), px), iron = max(bar, corner), along = way > 0.5 ? p.y : p.x, notch = sin(along * 720.0) * smoothstep(0.0022, 0.0008, px);
      screw = 0.0; b.c = mix(ground, edge * (1.0 + 0.5 * notch * bar * (1.0 - corner)), iron); b.rough = mix(b.rough, 0.55, iron); b.ao = 1.0 - 0.4 * smoothstep(0.042, 0.027, e) * (1.0 - iron) * k;
      if (corner > 0.5) b.tilt = -sign(p) * z * (length(z) < 0.014 ? 45.0 : 5.0) * k;
      else if (bar > 0.5) b.tilt = (outward * (1.0 - e / 0.0135) * 0.9 + (1.0 - abs(outward)) * notch * 0.4) * k;
      else b.tilt = vec2(0.0);
    }
    float worn = seed * seed * seed * k * (form == F_PLATE ? 0.4 : edging == ${EDGE.iron} ? 0.15 : 1.0), rust = smoothstep(0.62, 0.8, fine * 0.55 + vnoise(at * 55.0) * 0.45 + 0.35 * smoothstep(0.02, 0.0, min(e, abs(r - size))) - 0.32 * (1.0 - worn)); b.c = mix(b.c, vec3(0.10, 0.045, 0.022), rust * 0.8); b.rough = mix(b.rough, 0.9, rust);
    if (form == F_PLATE && ground.r > ground.b * 2.4) { b.metal = 0.75; b.rough = 0.38; b.c *= 1.5; }        // brass
  } else if (form == F_STOP) b.rough = 0.4;
  else if (form == F_OVAL) {                                         // enamel, a little domed, a dark rim, a thin line inside it
    float r = length(p / H), in_ = (1.0 - r) * min(H.x, H.y); b.rough = 0.22; b.c = mix(b.c, edge, stroke(in_ - 0.035, 0.007, px)); b.c = mix(b.c, vec3(0.05, 0.035, 0.03), past(0.01 - in_, px)); b.tilt = p / H * (0.05 + 0.3 * smoothstep(0.03, 0.0, in_)) * k;
  }
  else {                                                            // painted sheet or board
    float step_ = H.x > 1.9 ? H.x * 2.0 / ceil(H.x / 1.5) : 1e3, j = abs(fract((p.x + H.x) / step_) - 0.5) * step_; j = step_ < 1e2 ? stroke(step_ * 0.5 - j, 0.004, px) : 0.0; b.c *= 1.0 - 0.45 * j;
    b.c = mix(b.c, edge, past(0.014 - e, px)); if (edging == ${EDGE.inset}) b.c = mix(b.c, ink, stroke(e - 0.045, 0.006, px) * 0.75); b.rough = 0.38 + 0.2 * seed;
  }
  if (form < F_PLATE && form != F_VALANCE) { float dust = smoothstep(0.35, 0.9, cloud * 0.7 + 0.3 * vnoise(at * vec2(9.0, 1.4))) * (0.10 + 0.22 * seed) + 0.10 * smoothstep(0.09, 0.0, H.y - p.y); b.c = mix(b.c, vec3(0.17, 0.155, 0.135), dust * 0.55); b.rough += dust * 0.4; }
  return b;
}
vec3 lampFrom(vec2 p, vec2 H, float seed, float px) {                // light of small lamps on arms above a board
  float n = max(1.0, floor(H.x / 0.55)), x = (fract((p.x + H.x) / (2.0 * H.x) * n) - 0.5) * 2.0 * H.x / n, y = H.y + 0.12 - p.y; return vec3(1.0, 0.80, 0.55) * exp(-(x * x) / (0.05 + 0.5 * y * y)) * 0.5 / (0.35 + y * y * 5.0);
}
vec3 through(vec3 c) {                                              // light that a coloured sheet lets through from behind: brighter and purer than its paint by day; black and grey sheets let none through
  float top = max(c.r, max(c.g, c.b)) + 1e-4, low = min(c.r, min(c.g, c.b)); return c * (top > 0.5 ? 0.5 / top : mix(1.0, 0.5 / top, smoothstep(0.35, 0.7, 1.0 - low / top)));                  // white ones are dimmer than their lamps, else the letters drown
}
void shineOf(inout Surface s, int lit, Board b, vec2 p, vec2 H, float cover, vec3 ink, float seed, float on, float px) {
  if (on <= 0.0) return; float power = uNight.z * (0.8 + 0.5 * fract(seed * 17.0));
  if (lit == ${LIT.face}) s.glow = mix(through(b.c), ink, cover) * power * 1.6 * b.shine * on;
  else if (lit == ${LIT.letters}) s.glow = ink * power * 2.0 * cover * on;
  else if (lit == ${LIT.lamp}) s.glow = s.albedo * lampFrom(p, H, seed, px) * power * 1.1 * on;
}`;

export const BODY_FS = `${COMMON}${GBUFFER_OUT}${forms}
in vec2 vP; flat in vec2 vHalf; flat in vec3 vN, vR, vGround, vInk, vEdge; flat in ivec4 vWhat; flat in vec4 vNum; in vec3 vRel; flat in float vFade;
${BOARD}
void main() {
  Surface s = surface(); float px = max(length(dFdx(vP)), length(dFdy(vP))); int form = vWhat.x, face = vWhat.w; bool front = face == 0 || (face == 3 && form == F_AWNING);
  s.sky = vNum.y; s.normal = vN;
  if (front) {
    Board b = boardAt(form, vWhat.z, face == 3 ? vec2(vP.x, vHalf.y - 0.1) : vP, vHalf, vGround, vInk, vEdge, vNum.x, px); s.albedo = b.c; s.rough = b.rough; s.metal = b.metal; s.ao = b.ao;
    s.normal = normalize(vN + vR * b.tilt.x + vec3(0, 1, 0) * b.tilt.y); if (form == F_AWNING) s.model = MODEL_CLOTH; else shineOf(s, vWhat.y, b, vP, vHalf, 0.0, vInk, vNum.x, vNum.z, px);
  } else if (face == 5) { s.albedo = vec3(0.34); s.rough = 0.5; s.metal = 0.6; }          // zinc back of a plate on a post
  else { s.albedo = form == F_AWNING ? vGround * 0.7 : vEdge; s.rough = 0.5; if (face == 4) s.ao = 0.6; if (form == F_LIGHTBOX && vNum.z > 0.0) s.glow = vEdge * uNight.z * 0.03; }
  if (faded(vFade) || (form == F_OVAL && length(vP / vHalf) > 1.0)) discard;      // at the end: the slopes above need all pixels
  writeSurface(s);
}`;

// ---- letters ----
// aGlyph: x, y of the pen in metres from the middle of the board, size of one em in metres, number of the glyph * 4096 + number of the sign.
export const LETTER_VS = (em) => `${COMMON}${SIGN}
uniform sampler2D tCut; in vec4 aGlyph;
out vec2 vT; flat out vec4 vCell; flat out vec4 vLine; flat out vec3 vN, vR, vGround, vInk, vEdge; out vec2 vP; flat out vec2 vHalf; flat out ivec4 vWhat; flat out vec4 vNum; out vec3 vRel; flat out float vFade;
void main() {
  int glyph = int(aGlyph.w / 4096.0); Sign s = signAt(int(mod(aGlyph.w, 4096.0))); vec4 cut = texelFetch(tCut, ivec2(glyph, 0), 0), off = texelFetch(tCut, ivec2(glyph, 1), 0); int c = gl_VertexID; vec2 q = vec2(c == 1 || c == 2 ? 1.0 : 0.0, c > 1 ? 1.0 : 0.0);        // q.y: 0 below
  bool solid = s.form == F_LETTERS || s.form == F_CROSS; vec2 size = vec2(aGlyph.z * s.squeeze, aGlyph.z); vec3 mid = s.pos + s.R * aGlyph.x + vec3(0, aGlyph.y, 0) + s.N * s.out_; float far = length(mid);
#ifdef DEPTH_ONLY
  if (!solid) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
#endif
  if ((s.form != F_CROSS && far > ${f(FADE[1])}) || (s.hang < 0.5 && dot(mid, s.N) > 0.3)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }                      // too far, or seen from behind
  vec2 lo = vec2(0.0), hi = cut.zw;                                  // pixels of the picture, y downwards
  float deep = 0.0;
#ifndef DEPTH_ONLY
  if (solid && far < 45.0) {                                        // the sides of the letters: the ray goes on behind the front, so the front has to be larger
    vec3 m = mid + s.R * (off.x + cut.z / ${f(em * 2)}) * size.x; float dn = max(-dot(m, s.N), 0.02 * far); vec2 slope = vec2(dot(m, s.R) / size.x, -m.y / size.y) / dn * ${f(em)} * s.depth; slope = clamp(slope, -cut.zw * 3.0 - 20.0, cut.zw * 3.0 + 20.0);
    lo -= max(slope, 0.0); hi -= min(slope, 0.0); deep = s.depth;
  }
#endif
  vec2 t = vec2(mix(lo.x, hi.x, q.x), mix(hi.y, lo.y, q.y)), p = aGlyph.xy + vec2(off.x + t.x / ${f(em)}, off.y - t.y / ${f(em)}) * size;
  vec3 rel = s.pos + s.R * p.x + vec3(0, p.y, 0) + s.N * (s.out_ + (solid ? 0.0 : 0.0012)); rel *= 1.0 - 4e-4;                 // a little towards the eye, so that the letters win against their board
  gl_Position = vVP * vec4(rel, 1.0); vRel = rel; vT = cut.xy + t; vCell = vec4(cut.xy, cut.xy + cut.zw); vLine = vec4(size / ${f(em)}, deep, far);
  vN = s.N; vR = s.R; vGround = s.ground; vInk = s.ink; vEdge = s.edge; vP = p; vHalf = s.half_; vWhat = ivec4(s.form, s.lit, s.edging, 0); vNum = vec4(s.seed, s.sky, s.on, s.depth); vFade = s.fade;
}`;

export const LETTER_FS = (em, reach) => `${COMMON}${GBUFFER_OUT}${forms}
uniform sampler2D tGlyphs; in vec2 vT; flat in vec4 vCell, vLine; flat in vec3 vN, vR, vGround, vInk, vEdge; in vec2 vP; flat in vec2 vHalf; flat in ivec4 vWhat; flat in vec4 vNum; in vec3 vRel; flat in float vFade;
${BOARD}
// share of the pixel that is ink: near from the distance to the edge, far from the plain picture, which gets paler as it gets smaller
float inkAt(vec2 t, vec2 dx, vec2 dy, float k) { vec2 z = 1.0 / vec2(textureSize(tGlyphs, 0)); vec2 v = textureGrad(tGlyphs, t * z, dx * z, dy * z).rg; float d = (v.r * 255.0 - 128.0) * ${f(reach / 127)}, w = max(fwidth(d), 0.25); return mix(saturate(d / clamp(w, 0.3, 4.0) + 0.5), v.g, smoothstep(1.6, 3.6, k)); }
float fieldAt(vec2 t) { if (any(lessThan(t, vCell.xy)) || any(greaterThan(t, vCell.zw))) return 0.0; return textureLod(tGlyphs, t / vec2(textureSize(tGlyphs, 0)), 0.0).r; }
void main() {
  int form = vWhat.x; vec2 dx = dFdx(vT), dy = dFdy(vT); float k = max(length(dx), length(dy)), px = k * vLine.y, cover = inkAt(vT, dx, dy, k); if (any(lessThan(vT, vCell.xy)) || any(greaterThan(vT, vCell.zw))) cover = 0.0;
  cover *= form == F_CROSS ? 1.0 : 1.0 - smoothstep(${f(FADE[0])}, ${f(FADE[1])}, vLine.w); gl_FragDepth = gl_FragCoord.z;
  Surface s = surface(); s.normal = vN; s.sky = vNum.y; s.rough = 0.4;
  if (form == F_LETTERS || form == F_CROSS || form == F_VALANCE) {
    vec3 c = vInk; if (form == F_CROSS) c = vGround;
    if (cover < 0.5 && vLine.z > 0.0 && k < 6.0) {                  // beside the face: does the ray meet the side of a letter?
      vec3 v = normalize(vRel); float dn = max(-dot(v, vN), 0.02); vec2 go = vec2(dot(v, vR) / vLine.x, -v.y / vLine.y) / dn * vLine.z, t = vT; float a = 0.0; bool hit = false;
      for (int i = 1; i <= 8; i++) { a = float(i) / 8.0; if (fieldAt(vT + go * a) > 0.5) { hit = true; break; } }
      if (!hit) discard;
      float b0 = a - 0.125, b1 = a; for (int i = 0; i < 3; i++) { float m = (b0 + b1) * 0.5; if (fieldAt(vT + go * m) > 0.5) b1 = m; else b0 = m; } t = vT + go * b1;
      vec2 g = vec2(fieldAt(t - vec2(1, 0)) - fieldAt(t + vec2(1, 0)), fieldAt(t + vec2(0, 1)) - fieldAt(t - vec2(0, 1))); s.normal = normalize(vR * g.x + vec3(0, g.y, 0) + vN * 0.05); s.albedo = form == F_CROSS ? vEdge * 0.7 : mix(vEdge, c, 0.4); s.ao = 1.0 - 0.4 * b1; s.rough = 0.45;
      vec4 clip = vVP * vec4(vRel + v * (b1 * vLine.z / dn), 1.0);
#if REVERSED_Z
      gl_FragDepth = clip.z / clip.w;
#else
      gl_FragDepth = clip.z / clip.w * 0.5 + 0.5;
#endif
      if (vNum.z > 0.0 && vWhat.y != 0) s.glow = c * uNight.z * 0.12 * vNum.z;
    } else {
      if (cover < (k < 1.2 ? 0.5 : 0.08 + 0.84 * ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)))) discard;                   // no board behind: thin letters far away are drawn in some of the pixels only
      s.albedo = c; if (form == F_VALANCE) { s.model = MODEL_CLOTH; s.rough = 0.95; }
      else { if (vWhat.y == ${LIT.letters} && vNum.z > 0.0) s.glow = (form == F_CROSS ? vec3(0.10, 1.0, 0.32) * 0.9 : mix(c, vec3(1.0), 0.15)) * uNight.z * 1.7 * vNum.z; }
    }
  } else {
    Board b = boardAt(form, vWhat.z, vP, vHalf, vGround, vInk, vEdge, vNum.x, px); if (form == F_AWNING && cover < 0.5) discard;
    if (cover < 0.004) discard;
    s.albedo = mix(b.c, vInk, cover); s.rough = b.rough; s.metal = b.metal * (1.0 - cover); s.normal = normalize(vN + vR * b.tilt.x + vec3(0, 1, 0) * b.tilt.y); if (form == F_AWNING) s.model = MODEL_CLOTH;
    else shineOf(s, vWhat.y, b, vP, vHalf, cover, vInk, vNum.x, vNum.z, px);
  }
  if (faded(vFade)) discard;                                       // at the end: the slopes above need all pixels
  writeSurface(s);
}`;

export const LETTER_SHADOW_FS = `${COMMON}
uniform sampler2D tGlyphs; in vec2 vT;
void main() { if (texture(tGlyphs, vT / vec2(textureSize(tGlyphs, 0))).r < 0.5) discard; }`;

// ---- light of the signs on the wall behind them, added to the finished light ----
export const GLOW_VS = `${COMMON}${SIGN}
out vec2 vP; flat out vec2 vHalf; flat out vec3 vC;
void main() {
  Sign s = signAt(gl_InstanceID); int c = gl_VertexID % 6; vec2 q = c == 0 || c == 3 ? vec2(-1, -1) : c == 1 ? vec2(1, -1) : c == 2 || c == 4 ? vec2(1, 1) : vec2(-1, 1);
  if (s.on <= 0.0 || s.lit == ${LIT.none} || s.lit == ${LIT.lamp} || s.form == F_BLADE || s.form == F_CROSS || length(s.pos) > ${f(GLOW_REACH)}) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vHalf = s.form == F_LETTERS ? vec2(s.wide, s.half_.y * 0.25) : s.half_; vP = q * (vHalf + ${f(GLOW)}); vec3 rel = s.pos + s.R * vP.x + vec3(0, vP.y, 0) + s.N * 0.02; gl_Position = vVP * vec4(rel * (1.0 - 3e-4), 1.0);
  vC = (s.lit == ${LIT.halo} ? vec3(1.0, 0.86, 0.66) * 0.24 : s.lit == ${LIT.letters} ? s.ink * 0.12 : s.ground * 0.16) * uNight.z * s.on * smoothstep(${f(GLOW_REACH)}, ${f(GLOW_REACH * 0.8)}, length(s.pos));
}`;
export const GLOW_FS = `${COMMON}
in vec2 vP; flat in vec2 vHalf; flat in vec3 vC; out vec4 o;
void main() { float d = length(max(abs(vP) - vHalf * vec2(1.0, 0.7), 0.0)) / ${f(GLOW)}; float k = saturate(1.0 - d); o = vec4(vC * k * k * (0.35 + 0.65 * k), 0.0); }`;

// ---- the picture of the letters, see sheet() in names.js ----
export const SHEET_FS = (reach) => `uniform sampler2D tGlyphs; out vec4 o;
void main() { float v = texelFetch(tGlyphs, ivec2(gl_FragCoord.xy), 0).r; o = vec4(v, clamp((v * 255.0 - 128.0) * ${f(reach / 127)} + 0.5, 0.0, 1.0), 0.0, 1.0); }`;
