// Ink and wash: how Pamacs is drawn.  Flat colours in three tones with dark outlines, written into the G-buffer as MODEL_TOON, so that the
// light pass adds the sun, the shadow of the street, the sky and the lamps, but no gloss and no soft shading.
//
// Cords are ribbons that turn to the viewer: a wide one in ink, set back by the thickness of the cord, and a narrow one with the drawing.
// So a line appears where a cord lies clearly in front of something else, and not where cords lie side by side, as one would draw it.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { PAINTS, MATERIAL } from './pamacs_body.js';
import { NODES } from './pamacs_cords.js';

const linear = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4).toFixed(5); });
const vec3s = (list) => `vec3[](${list.map((h) => `vec3(${linear(h).join(', ')})`).join(', ')})`;
// Paint that sticks to the tips of the cords: tram yellow, roof tiles, copper green, the river, a summer evening
export const TIPS = [['#c07f00', '#ffc021', '#ffe27a'], ['#a8321a', '#ee5f34', '#ff9468'], ['#187a63', '#33b893', '#83e2c4'], ['#1c5c9e', '#3a96de', '#8fcaf6'], ['#8e2f6b', '#d8589f', '#f59ccb']];
const INK = '#090a0f';

// ---- shared ----
const STATE = `
uniform highp sampler2D tNow, tWas;                                // chains (a row each) and bones, relative to his place: this frame, last frame
uniform vec3 uAt, uAtWas;                                          // his place, relative to the origin of the view: now, and then
uniform vec4 uEye;                                                 // from where he is seen: a point (w = 1) or a direction (w = 0)
uniform vec2 uLine;                                                // width of the ink line: metres, metres per metre of distance
uniform int uBones;                                                // first row of the bones
vec3 toEye(vec3 p) { return normalize(uEye.xyz - p * uEye.w); }
vec3 boned(highp sampler2D t, int b, vec3 p, float w) { ivec2 a = ivec2((b & 1) * 4, uBones + (b >> 1));
  return texelFetch(t, a, 0).xyz * p.x + texelFetch(t, a + ivec2(1, 0), 0).xyz * p.y + texelFetch(t, a + ivec2(2, 0), 0).xyz * p.z + texelFetch(t, a + ivec2(3, 0), 0).xyz * w; }
vec3 curve(highp sampler2D t, int row, float s, out vec3 dir) {    // smooth line through the points of a chain; s: 0 root .. ${NODES - 1} tip
  float i = clamp(floor(s), 0.0, ${NODES - 2}.0), f = s - i; int k = int(i);
  vec3 b = texelFetch(t, ivec2(k, row), 0).xyz, c = texelFetch(t, ivec2(k + 1, row), 0).xyz, a = k > 0 ? texelFetch(t, ivec2(k - 1, row), 0).xyz : 2.0 * b - c, d = k < ${NODES - 2} ? texelFetch(t, ivec2(k + 2, row), 0).xyz : 2.0 * c - b;
  vec3 p = c - a, q = 2.0 * a - 5.0 * b + 4.0 * c - d, r = 3.0 * (b - c) + d - a;
  dir = p + f * (2.0 * q + 3.0 * f * r); return b + 0.5 * f * (p + f * (q + f * r));
}
#ifndef DEPTH_ONLY
out vec3 vRel, vNow, vWas; out float vInk;
void motion(vec3 now, vec3 was) { vRel = now; vNow = (uVPNow * vec4(now, 1.0)).xyw; vWas = (uVPPrev * vec4(was, 1.0)).xyw; }
#endif
`;

const DRAW = `${COMMON}${GBUFFER_OUT}
layout(location = 4) out vec2 g4;
in vec3 vRel, vNow, vWas; in float vInk;
uniform vec4 uKey;                                                 // main light of the drawing: direction, and how much it counts against the light from above
uniform vec4 uMood;                                                // how much of him is left out, wetness, night, paint on the coat
uniform highp sampler2DArray tSkyVis; uniform vec3 uStreet;        // how much of the sky the street sees where he is
const vec3 PAINT[${Object.keys(PAINTS).length * 3}] = ${vec3s(Object.values(PAINTS).flat())};
const vec3 TIP[${TIPS.length * 3}] = ${vec3s(TIPS.flat())};
const vec3 INK = ${vec3s([INK]).slice(7, -1)};
float edge(float at, float x) { float w = max(fwidth(x) * 0.75, 1e-4); return smoothstep(at - w, at + w, x); }
float tone(vec3 n) { return 0.5 + 0.5 * dot(n, uKey.xyz); }        // 0 turned away from the light .. 1 towards it
vec3 wash(vec3 dark, vec3 mid, vec3 light, float t, float a, float b) { return mix(mix(dark, mid, edge(a, t)), light, edge(b, t)); }
vec3 paint(int m, float t, float a, float b) { return wash(PAINT[m * 3], PAINT[m * 3 + 1], PAINT[m * 3 + 2], t, a, b); }
float street() { return mix(texture(tSkyVis, uStreet).r, 1.0, 0.12); }
// In a dark place dark paints are mixed lighter, or the coat would be one black spot.  Bright paints stay as they are.
vec3 lift(vec3 c) {
  float light = lum(uSunCol.rgb) * uFog2.w * uKey.w * 0.7 + lum(max(uSH[0].rgb + uSH[1].rgb, 0.0)) * street();
  return c * mix(clamp(pow(0.6 / max(light, 0.2), 0.8), 1.0, 2.4), 1.0, smoothstep(0.04, 0.3, lum(c)));
}
void figure(vec3 colour, float direct, vec3 glow) {
  if (uMood.x > ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))) discard;                               // the camera is very close: every frame other pixels are left out, the temporal filter makes a veil of them
  Surface s = surface(); s.albedo = colour; s.normal = normalize(vec3(0.0, 0.9, 0.0) - normalize(vRel) * 0.6); s.rough = 1.0; s.model = MODEL_TOON; s.extra = direct; s.sky = street(); s.glow = glow; s.moving = 1.0;
  writeSurface(s); g4 = (vNow.xy / vNow.z - vWas.xy / vWas.z) * 0.5;
}
`;

// ---- cords -----------------------------------------------------------------------------------------------------------
export const CORD_ATTRIBS = { aCord: 0, aLook: 1 };
const ALONG = 13, CAP = 4, SHADOW_ALONG = 6, SHADOW_CAP = 1;       // rows of a ribbon along the cord, and around its tip
export const CORD_CORNERS = 4 * (ALONG + CAP) + 2, CORD_SHADOW_CORNERS = 2 * (SHADOW_ALONG + SHADOW_CAP);
export const CORD_VS = `${COMMON}${STATE}
in vec4 aCord;                                                     // radius, length, a number of its own 0..1, how much it lies under others
in vec4 aLook;                                                     // bone in the middle of this part, paint of the tip, material, length of the paint
#ifndef DEPTH_ONLY
out vec2 vAt; out float vWide; out vec3 vSide, vTo, vAway, vDir; flat out vec4 vCord, vLook;
const int ALONG = ${ALONG}, CAP = ${CAP};
#else
const int ALONG = ${SHADOW_ALONG}, CAP = ${SHADOW_CAP};
#endif
void main() {
  int id = gl_VertexID; bool ink = false;
#ifndef DEPTH_ONLY
  const int n = 2 * (ALONG + CAP);                                 // two strips, ink and drawing, joined by two flat triangles
  ink = id <= n; id = id == n ? n - 1 : id == n + 1 ? 0 : id > n ? id - n - 2 : id;
#endif
  // width along the cord: thin where it grows, thickest in the upper third, and a pointed end like that of a brush
  int row = id >> 1; float side = float(id & 1) * 2.0 - 1.0, r = aCord.x, len = aCord.y, own = aCord.z, end = 0.70 * r, tip = 2.0 * end;
  float body = (len - tip) / len, s = row < ALONG ? body * float(row) / float(ALONG - 1) : body, cap = row < ALONG ? 0.0 : float(row - ALONG + 1) / float(CAP);
  vec3 dir, p = curve(tNow, gl_InstanceID, s * ${NODES - 1}.0, dir) + uAt, to = toEye(p); dir = normalize(dir);
  vec3 across = cross(dir, to); float l = length(across); across = l > 1e-4 ? across / l : normalize(cross(to, vec3(0.31, 0.8, 0.52))); vec3 on = cross(to, across);
  float w = mix(r * mix(0.80, 1.0, smoothstep(0.0, 0.3, s)), end, smoothstep(0.45, 1.0, s / body)) * (1.0 + 0.08 * sin(s * 23.0 + own * 40.0) * (1.0 - cap)), narrow = pow(1.0 - cap * cap, 0.65), out_ = tip * cap;       // felt is never even
  if (ink) { float line = uLine.x + uLine.y * length(p) * uEye.w; w += line * (0.75 + 0.45 * sin(s * 9.0 + own * 17.0) * smoothstep(0.0, 0.2, s)); out_ += line * cap; p -= to * (r * 0.8 + 0.003); }
  vec3 off = across * (side * w * narrow) + on * out_;
  p += off;
  gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 d; motion(p, curve(tWas, gl_InstanceID, s * ${NODES - 1}.0, d) + uAtWas + off);
  vInk = ink ? 1.0 : 0.0; vAt = vec2(side * w * narrow, s * len + out_); vWide = w * narrow; vSide = across; vTo = to; vDir = dir; vCord = aCord; vLook = aLook;
  vAway = p - uAt - boned(tNow, int(aLook.x), vec3(0.0), 1.0);
#endif
}`;

export const CORD_FS = `${DRAW}
in vec2 vAt; in float vWide; in vec3 vSide, vTo, vAway, vDir; flat in vec4 vCord, vLook;
void main() {
  if (vInk > 0.5) { figure(INK, 0.5, vec3(0.0)); return; }
  float u = clamp(vAt.x / max(vWide, 1e-4), -1.0, 1.0), s = vAt.y / vCord.y, own = vCord.z, lit = dot(vSide, uKey.xyz) > 0.0 ? 1.0 : -1.0; int mat = int(vLook.z);
  vec3 n = vSide * u + vTo * sqrt(1.0 - u * u);
  // The strands of a cord wind around it.  Drawn as short strokes that start at the edge in shadow, each of another length; far away they
  // are left out, one sees only the colour.
  float along = vAt.y / (vCord.x * 2.3) + 0.36 * u + own * 7.0, turn = floor(along), f = fract(along) - 0.5, h = hash12(vec2(turn, floor(own * 977.0))), aa = fwidth(vAt.y) / (vCord.x * 2.3);
  float near = 1.0 - smoothstep(0.12, 0.30, aa), apart = 1.0 - smoothstep(0.25, 0.60, aa), reach = h < 0.25 ? -1.0 : mix(-0.5, 0.75, h), wide = 0.13 * smoothstep(reach, -1.0, u * lit) + 0.02;
  float stroke = (1.0 - smoothstep(wide - aa, wide + aa, abs(f))) * step(u * lit, reach) * near;
  // light: the cord itself, and the place of the cord on the whole figure, so that the mass of the coat has a light and a dark side
  float t = tone(normalize(n * 0.80 + normalize(vAway) * 0.75 + vDir * f * 0.30 * near));
  t += (own - 0.5) * 0.12 * apart - vCord.w * 0.50 * (1.0 - smoothstep(0.05, 0.6, s));
  float rim = smoothstep(0.80, 0.97, length(cross(normalize(vAway), vTo))) * (1.0 - 0.55 * uKey.w);             // the outermost cords are drawn lighter, above all without the sun, or a black dog would be lost in the shade
  t += 0.30 * rim * smoothstep(-0.9, 0.3, u * lit);
  vec3 c = paint(mat, t, 0.34, mat == ${MATERIAL.coat} ? 0.855 - 0.12 * uMood.y : 0.86);
  if (mat == ${MATERIAL.coat}) c *= mix(1.03, 0.78 + 0.50 * fract(own * 71.0), apart);                       // no two cords have the same black: so they stay apart where no line is between them.  Where a cord is no wider than two pixels this would only flicker
  // paint on the tips: a few always, more after every trick
  int k = int(vLook.y); float share = fract(own * 31.0) * vLook.w, load = smoothstep(0.62 - 0.62 * uMood.w, 0.72 - 0.62 * uMood.w, share), from = 1.0 - load * (0.13 + 0.17 * max(0.0, vLook.w - 0.8) + 0.30 * uMood.w * fract(own * 53.0)) + 0.02 * sin(u * 5.0 + own * 60.0);
  float wet = load > 0.01 ? edge(from, s) : 0.0;
  if (k >= 0) c = mix(c, wash(TIP[k * 3], TIP[k * 3 + 1], TIP[k * 3 + 2], t + 0.10, 0.36, 0.86), wet);
  c = mix(lift(c), INK, stroke * mix(0.85, 0.4, wet));
  if (mat == ${MATERIAL.tongue}) c = mix(c, PAINT[${MATERIAL.tongue * 3}], (1.0 - edge(0.10, abs(u))) * (1.0 - edge(0.8, s)));
  figure(c, 0.9, vec3(0.0));
}`;

// ---- ends of the scarf: cloth between two chains -----------------------------------------------------------------------
export const CLOTH_ROWS = 14, CLOTH_CORNERS = 4 * CLOTH_ROWS + 2;
export const CLOTH_VS = `${COMMON}${STATE}
uniform int uCloth;                                                // row of the first chain
#ifndef DEPTH_ONLY
out vec2 vAt; out vec3 vN;
#endif
void main() {
  const int n = ${2 * CLOTH_ROWS}; int id = gl_VertexID; bool ink = false;
#ifndef DEPTH_ONLY
  ink = id <= n; id = id == n ? n - 1 : id == n + 1 ? 0 : id > n ? id - n - 2 : id;
#endif
  float s = float(id >> 1) / float(${CLOTH_ROWS - 1}), side = float(id & 1); int row = uCloth + gl_InstanceID * 2;
  vec3 da, db, a = curve(tNow, row, s * ${NODES - 1}.0, da), b = curve(tNow, row + 1, s * ${NODES - 1}.0, db), mid = (a + b) * 0.5, p = mix(a, b, side) + uAt, to = toEye(p), dir = normalize(da + db), half_ = mix(a, b, side) - mid;
  vec3 off = vec3(0.0);
  if (ink) { vec3 across = normalize(cross(dir, to) + 1e-5); float w = uLine.x + uLine.y * length(p) * uEye.w; off = across * w * (dot(half_, across) >= 0.0 ? 1.0 : -1.0) + (s > 0.99 ? dir * w : vec3(0.0)) - to * 0.006; }
  p += off; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 d; motion(p, mix(curve(tWas, row, s * ${NODES - 1}.0, d), curve(tWas, row + 1, s * ${NODES - 1}.0, d), side) + uAtWas + off);
  vInk = ink ? 1.0 : 0.0; vAt = vec2(side, s + float(gl_InstanceID) * 2.0); vN = cross(b - a, dir);
#endif
}`;
const DOTS = `
float dots(vec2 p) { vec2 i = floor(p); p.x += 0.5 * mod(i.y, 2.0); vec2 f = fract(p) - 0.5; return 1.0 - edge(0.23, length(f)); }`;           // white dots on red, a kerchief like his grandmother's
export const CLOTH_FS = `${DRAW}${DOTS}
in vec2 vAt; in vec3 vN;
void main() {
  if (vInk > 0.5) { figure(INK, 0.5, vec3(0.0)); return; }
  float s = fract(vAt.y * 0.5) * 2.0; vec3 n = normalize(vN); if (dot(n, vRel) > 0.0) n = -n;
  float fold = sin((vAt.x * 2.2 + s * 1.7) * 3.0) * 0.16, t = tone(n) + fold;
  vec3 c = paint(${MATERIAL.scarf}, t, 0.36, 0.92); c = mix(c, PAINT[${MATERIAL.cuff * 3 + 1}] * (t > 0.36 ? 1.0 : 0.55), dots(vec2(vAt.x * 2.0, s * 10.0)));
  figure(c, 0.9, vec3(0.0));
}`;

// ---- body ------------------------------------------------------------------------------------------------------------
export const BODY_ATTRIBS = { aPos: 0, aNormal: 1, aInfo: 2 };
export const BODY_VS = `${COMMON}${STATE}
in vec3 aPos; in vec3 aNormal; in uvec4 aInfo;                     // bone, material, width of the line * 64
uniform float uHull;                                               // 1: the shape blown up for the outline
#ifndef DEPTH_ONLY
out vec3 vN, vLocal; flat out int vMat;
#endif
void main() {
  int b = int(aInfo.x); vec3 p = boned(tNow, b, aPos, 1.0) + uAt, n = normalize(boned(tNow, b, aNormal, 0.0)), off = vec3(0.0);
  if (uHull > 0.0) off = n * (uLine.x + uLine.y * length(p) * uEye.w) * float(aInfo.z) / 64.0 * (0.85 + 0.35 * sin(dot(aPos, vec3(31.0, 47.0, 39.0))));
  p += off; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  motion(p, boned(tWas, b, aPos, 1.0) + uAtWas + off); vInk = uHull; vN = n; vLocal = aPos; vMat = int(aInfo.y);
#endif
}`;
export const BODY_FS = `${DRAW}${DOTS}
in vec3 vN, vLocal; flat in int vMat;
void main() {
  if (vInk > 0.5) { figure(INK, 0.5, vec3(0.0)); return; }
  vec3 n = normalize(vN), glow = vec3(0.0); float t = tone(n); vec3 c = paint(vMat, t, 0.38, 0.87);
  if (vMat == ${MATERIAL.eye}) {                                   // iris, pupil and a spark, painted on the front of the ball
    float r = length(vLocal.xy - vec2(0.0, -0.001)) / 0.030, front = step(vLocal.z, 0.0);
    c = mix(c, vec3(0.105, 0.040, 0.012), front * (1.0 - edge(0.68, r))); c = mix(c, vec3(0.004), front * (1.0 - edge(0.44, r))); c = mix(c, vec3(1.0), front * (1.0 - edge(0.17, length(vLocal.xy - vec2(-0.0085, 0.0095)) / 0.030)));
  } else if (vMat == ${MATERIAL.nose}) c = paint(vMat, tone(normalize(n + vec3(0.0, 0.25, 0.0))), 0.45, 0.93);
  else if (vMat == ${MATERIAL.scarf}) c = mix(c, PAINT[${MATERIAL.cuff * 3 + 1}] * (t > 0.38 ? 1.0 : 0.55), dots(vec2(atan(vLocal.x, vLocal.z) * 4.2, vLocal.y * 26.0 + 0.5)));
  else if (vMat == ${MATERIAL.tire}) glow = vec3(0.10, 0.75, 0.62) * 0.55 * uMood.z;                          // small lamps in the wheels, driven by the wheels
  figure(lift(c), 0.9, glow);
}`;
export const DEPTH_FS = 'void main() {}';
