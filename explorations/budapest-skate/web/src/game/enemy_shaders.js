// Ink and wash: how the Meszelo is drawn, in the manner of the hero (pamacs_shaders.js).  Three flat tones and dark outlines, written into the
// G-buffer as MODEL_TOON: the light pass adds sun, shadow of the street, sky and lamps, the pencil world leaves him in colour.
//
// Bristles are ribbons that turn to the viewer: a wide one in ink, set back by more than the thickness of a tuft, and a narrow one with the drawing.
// So lines appear between tufts and around the whole skirt, but not between strands that lie side by side.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { GUIDES, NODES, POLE_NODES, ROW } from './enemy_rig.js';
import { MATERIAL, PAINTS, PART } from './enemy_mesh.js';

const linear = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4).toFixed(5); });
const vec3s = (list) => `vec3[](${list.map((h) => `vec3(${linear(h).join(', ')})`).join(', ')})`;
// The colours that Pamacs paints with, the same as on the tips of his cords: tram yellow, roof tiles, copper green, the river, a summer evening
export const COLOURS = [['#c07f00', '#ffc021', '#ffe27a'], ['#a8321a', '#ee5f34', '#ff9468'], ['#187a63', '#33b893', '#83e2c4'], ['#1c5c9e', '#3a96de', '#8fcaf6'], ['#8e2f6b', '#d8589f', '#f59ccb']];
const INK = '#090a0f';
export const HEM_HIGH = 0.60;                                      // the skirt reaches from 0 to here on the scale hem .. hat

// ---- shared ----
export const STATE = `
uniform highp sampler2D tNow, tWas;                                // chains (a row each), pole and stiff parts, relative to his place: this frame, last frame
uniform vec3 uAt, uAtWas;                                          // his place, relative to the origin of the view: now, and then
uniform vec4 uEye;                                                 // from where he is seen: a point (w = 1) or a direction (w = 0)
uniform vec2 uLine;                                                // width of the ink line: metres, metres per metre of distance
vec3 toEye(vec3 p) { return normalize(uEye.xyz - p * uEye.w); }
vec3 curve(highp sampler2D t, int row, float s, int n, out vec3 dir) {      // smooth line through the n points of a row; s: 0 .. n - 1
  float i = clamp(floor(s), 0.0, float(n - 2)), f = s - i; int k = int(i);
  vec3 b = texelFetch(t, ivec2(k, row), 0).xyz, c = texelFetch(t, ivec2(k + 1, row), 0).xyz, a = k > 0 ? texelFetch(t, ivec2(k - 1, row), 0).xyz : 2.0 * b - c, d = k < n - 2 ? texelFetch(t, ivec2(k + 2, row), 0).xyz : 2.0 * c - b;
  vec3 p = c - a, q = 2.0 * a - 5.0 * b + 4.0 * c - d, r = 3.0 * (b - c) + d - a;
  dir = p + f * (2.0 * q + 3.0 * f * r); return b + 0.5 * f * (p + f * (q + f * r));
}
vec3 boned(highp sampler2D t, int b, vec3 p, float w) { ivec2 a = ivec2((b & 1) * 4, ${ROW.bones} + (b >> 1));
  return texelFetch(t, a, 0).xyz * p.x + texelFetch(t, a + ivec2(1, 0), 0).xyz * p.y + texelFetch(t, a + ivec2(2, 0), 0).xyz * p.z + texelFetch(t, a + ivec2(3, 0), 0).xyz * w; }
vec3 skirt(highp sampler2D t, float angle, float s, float layer, out vec3 dir) {      // a place in the skirt: angle 0..1, s 0 binding .. 1 hem, layer 0 middle .. 1 outside
  float g = fract(angle) * ${GUIDES}.0, f = fract(g); int i = int(g); vec3 da, db, dc;
  vec3 a = curve(t, i, s * ${NODES - 1}.0, ${NODES}, da), b = curve(t, (i + 1) % ${GUIDES}, s * ${NODES - 1}.0, ${NODES}, db), c = curve(t, ${ROW.axis}, s * ${NODES - 1}.0, ${NODES}, dc);
  dir = mix(dc, mix(da, db, f), layer); return mix(c, mix(a, b, f), layer);
}
#ifndef DEPTH_ONLY
out vec3 vRel, vNow, vWas; out float vInk;
void motion(vec3 now, vec3 was) { vRel = now; vNow = (uVPNow * vec4(now, 1.0)).xyw; vWas = (uVPPrev * vec4(was, 1.0)).xyw; }
#endif
`;

export const DRAW = `${COMMON}${GBUFFER_OUT}
layout(location = 4) out vec2 g4;
in vec3 vRel, vNow, vWas; in float vInk;
uniform vec4 uKey;                                                 // main light of the drawing: direction, and how much it counts against the light from above
uniform highp sampler2DArray tSkyVis; uniform vec3 uStreet;        // how much of the sky the street sees where he is
const vec3 PAINT[${Object.keys(PAINTS).length * 3}] = ${vec3s(Object.values(PAINTS).flat())};
const vec3 COLOUR[${COLOURS.length * 3}] = ${vec3s(COLOURS.flat())};
const vec3 INK = ${vec3s([INK]).slice(7, -1)};
float edge(float at, float x) { float w = max(fwidth(x) * 0.75, 1e-4); return smoothstep(at - w, at + w, x); }
float tone(vec3 n) { return 0.5 + 0.5 * dot(n, uKey.xyz); }        // 0 turned away from the light .. 1 towards it
vec3 wash(vec3 dark, vec3 mid, vec3 light, float t, float a, float b) { return mix(mix(dark, mid, edge(a, t)), light, edge(b, t)); }
vec3 paint(int m, float t, float a, float b) { return wash(PAINT[m * 3], PAINT[m * 3 + 1], PAINT[m * 3 + 2], t, a, b); }
uniform float uVeil;                                               // the share of him that is left out because he stands between the camera and the player
void figure(vec3 colour, float direct, vec3 glow) {
  if (max(uVeil, 1.0 - smoothstep(0.5, 1.5, length(vRel))) > ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))) discard;      // every frame other pixels: the temporal filter makes a veil of them
  Surface s = surface(); s.albedo = colour; s.normal = normalize(vec3(0.0, 0.9, 0.0) - normalize(vRel) * 0.6); s.rough = 1.0; s.model = MODEL_TOON; s.extra = direct; s.sky = mix(texture(tSkyVis, uStreet).r, 1.0, 0.12); s.glow = glow; s.moving = 1.0;
  writeSurface(s); g4 = (vNow.xy / vNow.z - vWas.xy / vWas.z) * 0.5;
}
`;

// Colour that he has got: splashes where he was hit (a small picture around him), and a level that rises from the hem to the hat.
const COLOURED = `
uniform sampler2D tSplash; uniform float uFill;                    // the level, 0..1
vec3 coloured(vec3 c, float angle, float high, float t, int own, float ragged) {      // own: colour of this tuft or part; ragged: unevenness of the border -1..1
  vec4 s = texture(tSplash, vec2(angle, high)); vec3 mid = s.rgb * s.rgb / max(s.a * s.a, 1e-4);
  float level = uFill * 1.10 - 0.04 + ragged * 0.055 * smoothstep(0.0, 0.12, uFill), full = 1.0 - edge(level, high);
  c = mix(c, wash(COLOUR[own * 3], COLOUR[own * 3 + 1], COLOUR[own * 3 + 2], t + 0.06, 0.36, 0.84), uFill > 0.004 ? full : 0.0);
  float in_ = edge(0.5, s.a + ragged * 0.10); return mix(c, wash(mid * mid * 0.55 + mid * 0.18, mid, mix(mid, vec3(1.0), 0.38), t + 0.06, 0.34, 0.84), in_);
}`;

// ---- bristles --------------------------------------------------------------------------------------------------------
export const STRAND_ATTRIBS = { aStrand: 0, aOwn: 1 };
const ALONG = 9, CAP = 2, SHADOW_ALONG = 5, SHADOW_CAP = 1;
export const STRAND_CORNERS = 4 * (ALONG + CAP) + 2, STRAND_SHADOW_CORNERS = 2 * (SHADOW_ALONG + SHADOW_CAP);
export const STRAND_VS = `${COMMON}${STATE}
in vec4 aStrand;                                                   // angle 0..1, layer, length, half width
in vec4 aOwn;                                                      // a number of its own, angle of its tuft, colour of the tuft, chain (-1: between the guides)
uniform vec2 uCoarse;                                              // far away: strands are this much wider; thickness of a tuft for the ink
#ifndef DEPTH_ONLY
out vec2 vAt; out vec3 vSide, vTo, vAway; flat out vec4 vStrand, vOwn;
const int ALONG = ${ALONG}, CAP = ${CAP};
#else
const int ALONG = ${SHADOW_ALONG}, CAP = ${SHADOW_CAP};
#endif
vec3 strand(highp sampler2D t, float s, out vec3 dir, out vec3 middle) {
  if (aOwn.w >= 0.0) { middle = vec3(0.0); return curve(t, int(aOwn.w), s * ${NODES - 1}.0, ${NODES}, dir); }
  float together = 0.55 * smoothstep(0.15, 1.0, s), angle = mix(aStrand.x, aOwn.y, together) + 0.0035 * sin(s * 9.0 + aOwn.x * 40.0) * s, tuft = abs(aStrand.x - aOwn.y) * ${GUIDES}.0;      // wet tufts end in points
  vec3 d; middle = curve(t, ${ROW.axis}, s * ${NODES - 1}.0, ${NODES}, d);
  return skirt(t, angle, s * aStrand.z, aStrand.y - 0.10 * s * tuft * tuft + 0.02 * sin(s * 6.0 + aOwn.x * 70.0), dir);
}
void main() {
  int id = gl_VertexID; bool ink = false;
#ifndef DEPTH_ONLY
  const int n = 2 * (ALONG + CAP);                                 // two strips, ink and drawing, joined by two flat triangles
  ink = id <= n; id = id == n ? n - 1 : id == n + 1 ? 0 : id > n ? id - n - 2 : id;
#endif
  int row = id >> 1; float side = float(id & 1) * 2.0 - 1.0, s = row < ALONG ? 0.95 * float(row) / float(ALONG - 1) : 0.95, cap = row < ALONG ? 0.0 : float(row - ALONG + 1) / float(CAP);
  vec3 dir, middle, p = strand(tNow, s + 0.05 * cap, dir, middle) + uAt, to = toEye(p); dir = normalize(dir);
  vec3 across = cross(dir, to); float l = length(across); across = l > 1e-4 ? across / l : normalize(cross(to, vec3(0.31, 0.8, 0.52)));
  bool string = aOwn.w >= 0.0; float w = aStrand.w * (string ? 1.0 : uCoarse.x * mix(0.85, 1.12, smoothstep(0.0, 0.5, s))), narrow = string ? 1.0 : mix(1.0, 0.25, cap * cap);
  float wide = w * narrow;
  if (ink) { float line = uLine.x + uLine.y * length(p) * uEye.w; wide += line * (0.8 + 0.4 * sin(s * 8.0 + aOwn.x * 17.0)); p += dir * line * cap - to * (string ? 0.03 : uCoarse.y); }
  vec3 off = across * side * wide; p += off;
  gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 d, m; motion(p, p - uAt + uAtWas + strand(tWas, s + 0.05 * cap, d, m) - strand(tNow, s + 0.05 * cap, d, m));
  vInk = ink ? 1.0 : 0.0; vAt = vec2(side, s + 0.05 * cap); vSide = across; vTo = to; vStrand = aStrand; vOwn = aOwn; vAway = p - uAt - middle;
#endif
}`;

export const STRAND_FS = `${DRAW}${COLOURED}
in vec2 vAt; in vec3 vSide, vTo, vAway; flat in vec4 vStrand, vOwn;
void main() {
  if (vInk > 0.5) { figure(INK, 0.5, vec3(0.0)); return; }
  float u = vAt.x, s = vAt.y, own = vOwn.x, lit = dot(vSide, uKey.xyz) > 0.0 ? 1.0 : -1.0; int tuft = int(vOwn.z);
  vec3 n = vSide * u + vTo * sqrt(max(0.0, 1.0 - u * u));
  if (vOwn.w >= 0.0) { figure(paint(${MATERIAL.string}, tone(n) - 0.25 * step(0.35, fract(s * 34.0 + u * 0.4)), 0.36, 0.86), 0.9, vec3(0.0)); return; }
  // light: the whole skirt has a light and a dark side, the strand itself only a little; what lies deeper or under the binding is darker
  float t = tone(normalize(n * 0.42 + normalize(vAway) * 1.0)) + (own - 0.5) * 0.20 - (1.0 - vStrand.y) * 1.3 - 0.22 * (1.0 - smoothstep(0.05, 0.24, s)) + 0.06 * sin(s * 5.0 + own * 30.0);
  vec3 c = mix(paint(${MATERIAL.straw}, t, 0.36, 0.80), paint(${MATERIAL.root}, t, 0.36, 0.86), own < 0.22 ? 1.0 : 1.0 - smoothstep(0.02, 0.20, s + own * 0.1));
  // whitewash of many years on the tips, with a ragged border
  float rag = sin(own * 91.0) * 0.5 + 0.35 * sin(vOwn.y * 131.0) + 0.15 * u * lit, from = 0.80 + 0.075 * rag, lime = edge(from, s);
  c = mix(c, paint(${MATERIAL.lime}, t + 0.06, 0.38, 0.72), lime);
  c = coloured(c, vStrand.x + (vOwn.y - vStrand.x) * 0.5, (1.0 - s) * ${HEM_HIGH.toFixed(2)}, t, tuft, rag);
  // a few drawn lines along the side in shadow, and one where the whitewash begins
  float aa = fwidth(u), near = 1.0 - smoothstep(0.25, 0.7, aa), reach = fract(own * 7.0), stroke = (1.0 - edge(-0.62, u * lit)) * step(reach * 0.6, s) * (1.0 - step(reach * 0.6 + 0.35, s)) * step(0.45, fract(own * 13.0)) * near;
  c = mix(c, INK, stroke * 0.55);
  figure(c, 0.9, vec3(0.0));
}`;

// ---- stiff parts, pole, shell inside the skirt ------------------------------------------------------------------------
export const BODY_ATTRIBS = { aPos: 0, aNormal: 1, aRound: 2, aInfo: 3 };
export const BODY_VS = `${COMMON}${STATE}
in vec3 aPos; in vec3 aNormal, aRound; in uvec4 aInfo;             // normal for the light, normal for the outline; part, material, width of the line * 64, place between hem and hat * 255
uniform float uHull;                                               // 1: the shape blown up for the outline
#ifndef DEPTH_ONLY
out vec3 vN, vLocal; flat out ivec2 vPart; out float vHigh;
#endif
vec3 place(highp sampler2D t, vec3 n, out vec3 nn) {
  int part = int(aInfo.x);
  if (part < ${PART.pole}) { nn = boned(t, part, n, 0.0); return boned(t, part, aPos, 1.0); }
  if (part == ${PART.pole}) {
    float s = aPos.y * ${POLE_NODES - 1}.0; int k = min(int(s), ${POLE_NODES - 2}); vec3 dir, p = curve(t, ${ROW.pole}, s, ${POLE_NODES}, dir); dir = normalize(dir);
    vec3 f = mix(texelFetch(t, ivec2(k, ${ROW.front}), 0).xyz, texelFetch(t, ivec2(k + 1, ${ROW.front}), 0).xyz, s - float(k)); f = normalize(f - dir * dot(f, dir)); vec3 r = cross(f, dir);
    nn = r * n.x + dir * n.y - f * n.z; return p + r * aPos.x - f * aPos.z;
  }
  vec3 dir, middle; float angle = atan(aPos.x, -aPos.z) / ${(2 * Math.PI).toFixed(6)}; vec3 p = skirt(t, angle, aPos.y, 0.76, dir), c = skirt(t, angle, aPos.y, 0.0, middle);
  nn = p - c; return p;
}
void main() {
  vec3 nn, was, p = place(tNow, uHull > 0.0 ? aRound : aNormal, nn) + uAt, off = vec3(0.0); nn = normalize(nn);
  if (uHull > 0.0) off = nn * (uLine.x + uLine.y * length(p) * uEye.w) * float(aInfo.z) / 64.0 * (0.9 + 0.3 * sin(dot(aPos, vec3(7.0, 11.0, 9.0))));
  p += off; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 m; motion(p, place(tWas, aNormal, m) + uAtWas + off); vInk = uHull; vN = nn; vLocal = aPos; vPart = ivec2(aInfo.xy); vHigh = float(aInfo.w) / 255.0;
#endif
}`;
export const BODY_FS = `${DRAW}${COLOURED}
in vec3 vN, vLocal; flat in ivec2 vPart; in float vHigh;
float line(float x, float w) { float a = fwidth(x); return 1.0 - smoothstep(w, w + a, abs(fract(x) - 0.5)); }      // lines at every whole number + 0.5
void inside() {                                                    // one looks into the open skirt, when he lifts it or lies down: bristles from within, dark where they grow out of the head
  float s = vLocal.y, angle = atan(vLocal.x, -vLocal.z) / 6.2831853, q = angle * 72.0 + 0.7 * sin(s * 5.0 + angle * 40.0) * s, own = hash11(floor(q + 0.5) + 3.0), t = 0.02 + 0.62 * s * s + (own - 0.5) * 0.34;
  vec3 c = mix(PAINT[${MATERIAL.shell * 3}], paint(${MATERIAL.straw}, t, 0.30, 0.74), edge(0.20 + 0.30 * own, s)); c = mix(c, paint(${MATERIAL.lime}, t, 0.40, 0.80), edge(0.80 + 0.10 * (own - 0.5), s));
  c = coloured(c, angle, (1.0 - s) * ${HEM_HIGH.toFixed(2)}, t, int(own * 4.99), own * 2.0 - 1.0);
  figure(mix(c, INK, line(q, 0.05 + 0.10 * (1.0 - s))), 0.5, vec3(0.0));
}
void main() {
  if (vInk > 0.5) { if (vPart.y == ${MATERIAL.shell}) inside(); else figure(INK, 0.5, vec3(0.0)); return; }
  vec3 n = normalize(vN), p = vLocal; int part = vPart.x, m = vPart.y; float angle = atan(p.x, -p.z) / 6.2831853, t = tone(n), px = length(fwidth(p)), near = 1.0 - smoothstep(0.02, 0.06, px), dark = 0.0;
  vec3 c;
  if (m == ${MATERIAL.shell}) { figure(paint(m, t, 0.4, 0.8), 0.25, vec3(0.0)); return; }
  if (m == ${MATERIAL.wood}) {                                     // grain runs around the turned head; grooves and an old crack
    float ring = p.y * 13.0 + 0.35 * sin(angle * 25.0) + 0.2 * sin(angle * 61.0 + p.y * 9.0), k = hash11(floor(ring) + 3.0);
    c = paint(m, t + 0.05 * sin(ring * 3.1), 0.38, 0.86); dark = line(ring, 0.05) * step(0.35, fract(angle * 3.0 + k * 7.0)) * step(0.3, k) * 0.5 * near;
  } else if (m == ${MATERIAL.pole}) {                              // long fibres, a few knots, whitewash that ran down from the hook
    float a = angle * 9.0, k = hash11(floor(a) + 11.0), run = 0.80 - 0.10 * k - 0.06 * sin(angle * 44.0);
    c = paint(m, t, 0.36, 0.86); dark = line(a, 0.045) * step(0.4, fract(p.y * (2.0 + 2.0 * k) + k * 5.0)) * 0.5 * near;
    c = mix(c, paint(${MATERIAL.lime}, t, 0.36, 0.7), edge(run, p.y) * (1.0 - edge(0.86 + 0.01 * sin(angle * 50.0), p.y)));
  } else if (m == ${MATERIAL.paper}) {                             // newsprint: columns, headlines, a picture; the crown is another page than the band
    vec2 q = part == ${PART.hat} ? vec2(p.z * (p.x > 0.0 ? 1.0 : -1.0) + p.y * 0.12, p.y - p.z * 0.05) : p.xy; q.y += abs(n.y) > 0.8 ? p.x : 0.0;
    float col = q.x * 3.1 + 0.25, row = q.y * 26.0, word = hash12(vec2(floor(q.x * 17.0 + hash11(floor(row)) * 5.0), floor(row))), gap = step(0.09, fract(col)) * step(fract(col), 0.91), id = hash12(vec2(floor(col), floor(q.y * 3.3)));
    c = paint(m, t, 0.42, 0.80); float text = step(0.22, word) * line(row, 0.20) * gap * 0.42, head = step(0.72, id) * step(0.55, fract(q.y * 3.3)) * gap * step(0.25, hash12(vec2(floor(q.x * 11.0), floor(q.y * 3.3)))) * 0.8 * step(0.12, fract(q.x * 11.0)), picture = step(id, 0.16) * gap * (0.35 + 0.35 * step(0.5, fract((q.x + q.y) * 24.0)));
    float far = 1.0 - smoothstep(0.012, 0.035, px); dark = mix(0.13 * gap, id > 0.72 ? max(head, text * step(fract(q.y * 3.3), 0.5)) : id < 0.16 ? picture : text, far);
  } else if (m == ${MATERIAL.zinc}) {                              // sheet metal: a bright band and a dark one
    float b = angle * 6.2831853; c = paint(m, t + 0.10 * sin(b * 3.0 + 1.0), 0.36, 0.80); dark = 0.35 * line(p.y * 1.9 + 0.36, 0.012) * near;
    if (p.y > ${0.40} && dot(vec3(p.x, 0.0, p.z), vec3(p.x, 0.0, p.z)) < 0.19) c = PAINT[${MATERIAL.zinc * 3}];                       // inside
  } else if (m == ${MATERIAL.string}) c = paint(m, t - 0.22 * step(0.5, fract(angle * 46.0 + p.y * 9.0)) * near, 0.36, 0.86);
  else if (m == ${MATERIAL.wire}) c = paint(m, t, 0.42, 0.78);
  else c = paint(m, t, 0.38, 0.84);
  if (m != ${MATERIAL.lime}) c = coloured(c, angle, vHigh, t, (part + m) % 5, sin(angle * 31.0) * 0.6 + 0.4 * sin(angle * 77.0));
  figure(mix(c, INK, dark), 0.9, vec3(0.0));
}`;
export const DEPTH_FS = 'void main() {}';
