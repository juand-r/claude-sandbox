// How people, dogs and birds are drawn: the shader moves the corners with the bones (people_moves.js) and paints what is too fine for the mesh: faces, buttons, stripes,
// denim, hair.  One texture (people_draw.js) holds what is different for each of them.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { SLOT, CUT } from './people_wear.js';
import { CLOTH } from './people_cloth.js';

export const WIDTH = 512, RECORD = 8;                              // texels of a row of the texture of people; texels for each of them
const list = (o) => Object.entries(o).map(([k, v]) => `#define ${k} ${v}`).join('\n') + '\n';
const HEAD = `${COMMON}${list(Object.fromEntries(Object.entries(SLOT).map(([k, v]) => ['SLOT_' + k.toUpperCase(), v])))}${list(Object.fromEntries(Object.entries(CUT).map(([k, v]) => ['CUT_' + k.toUpperCase(), v])))}
uniform highp sampler2D tPeople; uniform int uFirst;               // the row where the records begin
vec4 record(int who, int k) { int i = who * ${RECORD} + k; return texelFetch(tPeople, ivec2(i % ${WIDTH}, uFirst + i / ${WIDTH}), 0); }
`;

// A record: 0 place, yaw | 1 two rows of the table of movements, how much of the second, size | 2, 3 the same for the last picture, with the turn of the head instead of the size
//           4 colours of skin, hair, top, bottom | 5 of shoes, extra, inner, second colour | 6 stoutness, nod of the head, sky, pattern + 16 * beard + 64 * lips + 256 * hat + 512 * thin top | 7 seed, share that is there, sheen, unused
export const VS = (multi) => `${multi ? '#extension GL_ANGLE_multi_draw : require\n' : ''}${HEAD}
uniform vec3 uOrigin; uniform float uUnit; uniform sampler2D tMoves; uniform vec2 uMoves; uniform int uDraw;
${multi ? '#define DRAW (gl_DrawID + uDraw)' : '#define DRAW uDraw'}
in vec3 aPos; in uvec2 aSlot; in vec3 aNormal; in float aRim; in uvec4 aBone; in vec4 aWeight;
#ifndef DEPTH_ONLY
out vec3 vN, vRel, vBind, vNow, vWas; out float vLight, vRim; flat out int vWho, vSlot; flat out vec4 vPart;
#endif
vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void bone(float row, float x, out vec4 q, out vec3 t) { vec2 uv = vec2(x, row + 0.5) * uMoves; q = texture(tMoves, uv); t = texture(tMoves, uv + vec2(uMoves.x, 0.0)).xyz; }
void posed(vec2 rows, float k, vec3 p, vec3 n, int bones, out vec3 at, out vec3 normal) {
  at = vec3(0.0); normal = vec3(0.0); float sum = 0.0; p.y -= 1.0;
  for (int i = 0; i < bones; i++) {
    float w = aWeight[i]; if (w == 0.0) break; float x = float(aBone[i]) * 2.0 + 0.5; vec4 q; vec3 t; bone(rows.x, x, q, t);
    if (k > 0.0) { vec4 q2; vec3 t2; bone(rows.y, x, q2, t2); q = mix(q, dot(q, q2) < 0.0 ? -q2 : q2, k); t = mix(t, t2, k); }
    q = normalize(q); at += w * (turn(q, p) + t); normal += w * turn(q, n); sum += w;
  }
  at /= sum; at.y += 1.0;
}
vec3 heading(float a, vec3 p) { float c = cos(a), s = sin(a); return vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c); }
// How much a stout person has more at each bone: spine and pelvis, chest, arms and legs
float stout(int b) { return b == 0 || b == 1 || b >= 17 && b < 21 ? 1.0 : b == 2 ? 0.75 : b == 4 || b == 5 || b == 7 || b == 8 || b == 11 || b == 14 ? 0.45 : b == 3 ? 0.4 : b == 10 || b == 13 ? 0.65 : 0.0; }
void main() {
  vec4 D = texelFetch(tPeople, ivec2(DRAW, 0), 0); int k = int(D.x) + gl_InstanceID, who = int(texelFetch(tPeople, ivec2((k / 4) % ${WIDTH}, 1 + k / ${4 * WIDTH}), 0)[k % 4]);     // first in the list, height of the head joint (0: no human), cut, level
  vec4 A = record(who, 0), B = record(who, 1), F = record(who, 6); vec3 p = aPos * uUnit, n = normalize(aNormal), b = p; int level = int(D.w), bones = level == 0 ? 4 : level == 1 ? 2 : 1;
  float head = 0.0, more = 0.0;
  if (D.y > 0.0) {
    int code = int(F.w), slot = int(aSlot.x); if ((code & 256) != 0 && (slot == SLOT_HAIR || slot == SLOT_SKIN && p.y > D.y + 0.13)) { vec3 o = vec3(0.0, D.y + 0.115, 0.0); p = mix(p, o + (p - o) * 0.84, smoothstep(0.0, 0.03, p.y - o.y + 0.015)); }          // hair under a hat
    if ((code & 512) != 0 && int(D.z) == CUT_PACK) p.xz *= vec2(0.93, 0.86);                      // the straps are made for a jacket
    if (slot == SLOT_BOTTOM) p.xz -= n.xz * 0.009 * smoothstep(0.50, 0.56, p.y / D.y);                     // trousers under what hangs over them
    for (int i = 0; i < bones; i++) { int j = int(aBone[i]); more += aWeight[i] * stout(j); if (j == 4) head += aWeight[i]; if (j == 3) head += 0.4 * aWeight[i]; }
    float limb = 0.0; for (int i = 0; i < bones; i++) { int j = int(aBone[i]); if (j >= 5 && j <= 10) limb += aWeight[i]; } p.x += sign(p.x) * limb * max(F.x, 0.0) * 0.6;             // a stout body pushes the arms outwards
    p.xz += n.xz / max(length(n.xz), 0.5) * F.x * more; float belly = max(F.x, 0.0) * more * exp(-sq((p.y / D.y - 0.68) / 0.09)) * smoothstep(0.02, -0.08, p.z); p.z -= belly * 2.0;
    float look = record(who, 3).w * head, nod = F.y * head; vec3 o = vec3(0.0, D.y, 0.02); p -= o;
    if (head > 0.0) { float c = cos(nod), s = sin(nod); p.yz = vec2(p.y * c - p.z * s, p.y * s + p.z * c); n.yz = vec2(n.y * c - n.z * s, n.y * s + n.z * c); p = heading(look, p); n = heading(look, n); }
    p += o;
  }
  if (D.y > 0.0) {                                                 // no two heads and no two pairs of shoulders are alike
    float seed = record(who, 7).x; vec3 vary = fract(seed * vec3(13.7, 29.3, 51.9)) - 0.5; float arm = 0.0, skull = 0.0;
    for (int i = 0; i < bones; i++) { int j = int(aBone[i]); if (j >= 5 && j <= 10) arm += aWeight[i]; if (j == 4) skull += aWeight[i]; }
    p.x += sign(p.x) * arm * vary.x * 0.030; vec3 o = vec3(0.0, D.y, 0.0); p = mix(p, o + (p - o) * vec3(1.0 + 0.10 * vary.y, 1.0 + 0.08 * vary.z, 1.0 + 0.05 * vary.y), skull);
  }
  vec3 at, normal; posed(B.xy, B.z, p, n, bones, at, normal);
  vec3 w = heading(A.w, at * B.w) + A.xyz + uOrigin; gl_Position = vVP * vec4(w, 1.0);
#ifndef DEPTH_ONLY
  vec4 P = record(who, 2), Q = record(who, 3); vec3 before = at, unused; if (level < 2) posed(Q.xy, Q.z, p, n, bones, before, unused);
  vN = heading(A.w, normal); vRel = w; vBind = b; vNow = (uVPNow * vec4(w, 1.0)).xyw; vWas = (uVPPrev * vec4(heading(P.w, before * B.w) + P.xyz + uOrigin, 1.0)).xyw;
  vLight = float(aSlot.y) / 255.0; vRim = aRim * 0.001; vWho = who; vSlot = int(aSlot.x); vPart = D;
#endif
}`;

export const FS = `${HEAD}${GBUFFER_OUT}${CLOTH}
layout(location = 4) out vec2 g4;
in vec3 vN, vRel, vBind, vNow, vWas; in float vLight, vRim; flat in int vWho, vSlot; flat in vec4 vPart;
vec3 colour(float c) { return toLinear(mod(floor(c / vec3(65536.0, 256.0, 1.0)), 256.0) / 255.0); }
float soft(float d, float w) { return smoothstep(w, -w, d); }      // 1 inside of an edge, w: half of its width
float oval(vec2 p, vec2 r) { float a = length(p / r); return a * (a - 1.0) / max(length(p / (r * r)), 1e-3); }      // distance to the edge of an oval, nearly

// Face, in metres of an adult's head round its middle; px: size of a pixel there
vec3 face(vec3 q, vec3 skin, vec3 hair, float beard, float lips, float seed, float px, inout float rough) {
  vec3 c = skin; float x = abs(q.x), front = smoothstep(-0.035, -0.060, q.z);
  float red = exp(-sq(x - 0.040) / 0.0004 - sq(q.y + 0.035) / 0.0006) * 0.6 + exp(-(q.x * q.x / 0.00015 + sq(q.y + 0.028) / 0.0002)) * 0.6 + smoothstep(0.066, 0.078, x) * 0.7;
  c = mix(c, c * vec3(1.10, 0.80, 0.76), red * 0.8);
  if (beard > 0.5) {                                               // 1 stubble, 2 full beard, 3 moustache
    float g = vnoise(vec2(atan(q.x, -q.z) * 90.0, q.y * 260.0)), edge = mix(-0.054, -0.018, smoothstep(0.030, 0.064, x)) + 0.010 * (vnoise(q.xy * 190.0) - 0.5);                 // from the ear down to the corner of the mouth
    float jaw = smoothstep(edge + 0.007, edge - 0.009, q.y) * smoothstep(-0.150, -0.118, q.y) * smoothstep(0.022, -0.006, q.z), lip = exp(-sq((q.y + 0.0545) / 0.0062)) * smoothstep(0.031, 0.021, x) * front;
    float full = max(jaw * (1.0 - soft(oval(vec2(q.x, q.y + 0.0690), vec2(0.0250, 0.0100)), 0.004) * front), lip); c = mix(c, hair * (0.65 + 0.8 * g), beard > 2.5 ? lip * 0.85 : full * (beard > 1.5 ? 0.80 : 0.10 + 0.32 * g)); rough = mix(rough, 0.8, full);
  }
  vec2 m = vec2(q.x, q.y + 0.0683 + 0.0025 * cos(q.x * 90.0)); float mouth = soft(oval(m, vec2(0.0225, 0.0078 - 0.10 * x)), 0.0012 + px) * front, gap = soft(oval(m, vec2(0.0205, 0.0009)), 0.0006 + px) * front;
  c = mix(c, mix(skin * vec3(1.0, 0.68, 0.66), vec3(0.32, 0.035, 0.045), lips), mouth * 0.85); c = mix(c, c * vec3(0.30, 0.18, 0.18), gap * 0.85); rough = mix(rough, 0.38, mouth);
  vec2 b = vec2(x - 0.031, q.y - 0.0195 - 0.0035 * cos((x - 0.036) * 70.0)); c = mix(c, hair * 0.55, soft(oval(b, vec2(0.0170, 0.0034)), 0.0014 + px) * front * 0.92);      // brows
  vec2 e = vec2(x - 0.0310, q.y + 0.0008); float lid = 0.0060 * (1.0 - sq(e.x / 0.0150)), open = soft(abs(e.y) - lid, 0.0005 + px * 0.5) * front;
  c = mix(c, c * vec3(0.72, 0.62, 0.62), soft(oval(e, vec2(0.0185, 0.0105)), 0.004) * front * 0.7);
  vec3 iris = mix(vec3(0.075, 0.035, 0.015), seed < 0.45 ? vec3(0.075, 0.035, 0.015) : seed < 0.75 ? vec3(0.10, 0.15, 0.19) : vec3(0.09, 0.11, 0.055), 1.0); float r = length(e - vec2(0.0, 0.0004));
  vec3 ball = mix(vec3(0.50, 0.46, 0.43), iris, soft(r - 0.0056, 0.0006 + px * 0.5)); ball = mix(ball, vec3(0.006), soft(r - 0.0024, 0.0005 + px * 0.5)); ball *= mix(0.55, 1.0, smoothstep(0.0055, 0.0005, e.y));
  c = mix(c, ball, open); rough = mix(rough, 0.12, open);
  float lash = soft(abs(e.y - lid * 1.05) - 0.0009, 0.0005 + px) * step(-0.001, e.y) * step(abs(e.x), 0.0150) * front; c = mix(c, vec3(0.018, 0.012, 0.010), lash * (0.55 + 0.4 * lips));
  return c;
}

void main() {
  vec4 C = record(vWho, 4), E = record(vWho, 5), F = record(vWho, 6), G = record(vWho, 7); int slot = vSlot, cut = int(vPart.z), level = int(vPart.w), code = int(F.w), pattern = code & 15, beard = (code >> 4) & 3; float lips = float((code >> 6) & 3) / 3.0, seed = G.x;
  if (G.y < 0.996 && hash12(gl_FragCoord.xy + 17.3 * mod(uMisc.x, 64.0)) >= G.y) discard;
  vec3 p = vBind, n = normalize(vN), c = colour(slot < 4 ? C[slot] : slot == SLOT_SHOES ? E.x : slot == SLOT_EXTRA ? E.y : slot == SLOT_INNER ? E.z : slot == SLOT_SOLE ? 0.0 : 1973790.0), second = colour(E.w);
  float rough = 0.88, metal = 0.0, shade = 1.0, height = 0.0, tall = vPart.y, px = length(fwidth(p)) * 0.7, near = saturate(1.6 - px * 260.0), grain = 1.0; vec2 rise = vec2(0.0); vec3 stepX = dFdx(p), stepY = dFdy(p); bool human = tall > 0.0;       // near: 1 where threads can be seen, 0 from about 6 m
  if (human) {
    float s = tall > 1.3 ? (tall > 1.45 ? 1.0 : 0.955) : 0.93; vec3 q = (p - vec3(0.0, tall + (tall > 1.3 ? 0.10 : 0.09), -0.012)) / s; float side = atan(p.x, -p.z);
    if (slot == SLOT_SKIN) {
      rough = 0.52; c *= 0.96 + 0.08 * vnoise(p.xy * 60.0); if (q.y > -0.16 && abs(p.x) < 0.12) c = face(q, c, colour(C.y), float(beard), lips, fract(seed * 7.3), px, rough);
      else {                                                       // elbows and knuckles are redder, dark lines part the fingers
        vec3 a = onArm(p / tall); float hand = (a.x - WRIST) * tall / (tall > 1.5 ? 1.08 : tall > 1.3 ? 0.93 : 0.70), z = p.z / (tall > 1.5 ? 1.08 : tall > 1.3 ? 0.93 : 0.70);
        float knuckle = max(bell(hand - 0.088, 0.012), bell(hand - 0.130, 0.008) * 0.6) * step(0.0, a.x), red = max(knuckle, bell(a.x - ELBOW, 0.025) * smoothstep(0.0, 0.02, p.z) * step(0.0, a.x)); c = mix(c, c * vec3(1.02, 0.82, 0.78), saturate(red + 0.35 * step(0.0, hand)));
        float gap = min(abs(z + 0.019), min(abs(z - 0.0005), abs(z - 0.0175))); shade *= 1.0 - 0.6 * soft(gap - 0.0010, 0.0010 + px) * smoothstep(0.080, 0.092, hand);
      }
      if (q.y > -0.16) { float edge = vRim - 0.007 * vnoise(vec2(side * 60.0, p.y * 90.0)); c = mix(c, colour(C.y) * 0.8, 0.85 * smoothstep(0.006, 0.0, edge) * step(-0.075, q.y)); shade *= mix(0.80, 1.0, smoothstep(0.0, 0.020, vRim)); }          // hair begins in single tufts, and the neck lies in the shade of chin and collar
      else shade *= mix(0.50, 1.0, smoothstep(0.0, 0.030, vRim));  // under the hem of a sleeve or a skirt
      shade *= 1.0 - 0.27 * smoothstep(-0.110, -0.150, q.y) * smoothstep(-0.250, -0.175, q.y) * step(abs(p.x), 0.12);                 // the chin over the neck
    } else if (slot == SLOT_HAIR) {
      vec2 h = vec2(side * 26.0 + p.x * 60.0, p.y * 9.0); if (level < 2) { float rim = abs(dot(n, normalize(vRel))); if (rim < 0.30 * vnoise(vec2(side * 40.0 + p.y * 30.0, p.y * 70.0)) * saturate(1.5 - px * 110.0)) discard; }          // tufts stand out of the outline
      float strand = vnoise(h * vec2(1.0, 0.5)) * 0.5 + vnoise(h * vec2(3.1, 0.9)) * 0.5; c *= mix(1.0, 0.45 + 1.1 * strand, 0.45 + 0.55 * near); shade *= 0.55 + 0.45 * smoothstep(0.0, 0.03, q.y + 0.10 + 0.5 * vLight * 0.1); rough = 0.64; n = normalize(n + (strand - 0.5) * 0.45 * near * vec3(cos(side), 0.0, sin(side)));
    } else if (slot == SLOT_SOLE) { c = seed < 0.5 ? vec3(0.62, 0.60, 0.57) : vec3(0.030); rough = 0.8; }
    else if (slot == SLOT_METAL) { c = vec3(0.030); rough = 0.35; }
    else if (slot == SLOT_SHOES) { rough = 0.55; c *= 0.9 + 0.2 * vnoise(p.xz * 90.0); }
    else {
      float mid = abs(p.x), weave = 1.0;
      if (slot == SLOT_TOP) {
        if (pattern == 1) c = mix(c, second, soft(abs(fract(p.y * 26.0 + abs(p.x) * 2.0) - 0.5) - 0.22, 0.03 + px * 26.0));                                       // stripes
        else if (pattern == 2) { vec2 g = abs(fract(vec2(p.x, p.y) * 15.0 + 0.25) - 0.5); float a = soft(g.x - 0.21, 0.04 + px * 15.0), b = soft(g.y - 0.21, 0.04 + px * 15.0); c = mix(c, second, (a + b) * 0.5); }         // check
        else if (pattern == 3) { vec2 g = p.xy * 31.0 + vec2(0.5 * floor(p.y * 31.0), 0.0) + 7.0 * step(0.0, p.z), i = floor(g), f = fract(g) - 0.5; float a = atan(f.y, f.x) * 5.0 + hash12(i) * 6.0; c = mix(c, second, soft(length(f) - 0.15 - 0.025 * cos(a), 0.06 + px * 24.0) * step(0.25, hash12(i + 3.0))); }  // small flowers
        else if (pattern == 4) c = mix(c, second, soft(0.76 * tall - p.y, 0.002 + px));                                                                            // yoke of another colour
        else if (pattern == 5) { vec2 g = abs(fract(p.xy * vec2(8.0, 7.0)) - 0.5); c = mix(c, second, 0.8 * max(soft(g.x - 0.03, 0.02 + px * 8.0), soft(g.y - 0.03, 0.02 + px * 7.0))); }                                   // window pane check
        else if (pattern == 6 && p.z < 0.0) {                     // something is printed on the chest: a few bars like a line of letters, or a disc with a ring
          vec2 g = vec2(p.x, p.y - 0.785 * tall) / tall * 1.7; float k = floor(seed * 40.0), a = seed < 0.62 ? soft(max(abs(g.x) - 0.085, abs(g.y) - 0.022), 0.002 + px) * step(0.28, hash12(vec2(floor(g.x * 62.0), k))) : max(soft(abs(length(g) - 0.066) - 0.007, 0.002 + px), soft(length(g) - 0.034, 0.002 + px));
          c = mix(c, dot(abs(second - c), vec3(1.0)) < 0.25 ? 1.0 - c : second, a * 0.88);
        }
      }
      bool front = p.z < 0.0 && slot == SLOT_TOP;
      if (cut == CUT_KNIT) { float a = sin(side * 190.0) * sin(p.y * 520.0 + abs(sin(side * 95.0)) * 3.0); weave = 1.0 + 0.16 * a * near; rough = 0.95; n = normalize(n + 0.12 * near * a * vec3(cos(side), 0.0, sin(side))); }
      else if (cut == CUT_DENIM) { float w = vnoise(p.xy * vec2(900.0, 260.0)); weave = 0.82 + 0.36 * mix(0.5, w, near); c *= mix(0.86, 1.22, smoothstep(0.30, 0.70, vnoise(vec2(side * 0.7, p.y * 5.0)))); c = mix(c, c * 0.72, soft(abs(p.x * sign(p.x) - 0.165) - 0.002, 0.002 + px)); }
      else if (cut == CUT_PUFFER) { rough = 0.66; float w = p.y * 13.5 + 0.05 * sin(side * 5.0), q = abs(fract(w) - 0.5); c *= (1.0 - 0.28 * smoothstep(0.42, 0.5, q) * saturate(1.3 - px * 60.0)) * (0.94 + 0.12 * vnoise(p.xy * 40.0)); n = normalize(n + vec3(0.0, 0.30 * sin((fract(w) - 0.5) * 2.0 * PI) * saturate(1.4 - px * 40.0), 0.0)); }          // quilted
      else weave = 1.0 + 0.10 * near * (vnoise(p.xy * 700.0) - 0.5);
      if (front && (cut == CUT_SHIRT || cut == CUT_COAT)) {        // the edge of the front and its buttons
        float edge = soft(abs(mid - (cut == CUT_COAT ? 0.045 : 0.016)) - 0.0012, 0.001 + px) * (cut == CUT_COAT ? step(0.0, p.x) : 1.0), y = p.y * (cut == CUT_COAT ? 8.0 : 11.0), d = length(vec2(p.x - (cut == CUT_COAT ? 0.030 : 0.0), (fract(y) - 0.5) / (cut == CUT_COAT ? 8.0 : 11.0))); float low = step(0.50 * tall, p.y) * step(p.y, 0.87 * tall);
        weave *= 1.0 - 0.45 * edge; c = mix(c, cut == CUT_COAT ? vec3(0.02) : c * 1.5 + 0.10, low * soft(d - (cut == CUT_COAT ? 0.010 : 0.0055), 0.0012 + px));
      }
      if (front && (cut == CUT_ZIP || cut == CUT_PUFFER)) { float z = soft(mid - 0.0045, 0.001 + px); c = mix(c, vec3(0.05), z * 0.85); }
      if (slot == SLOT_EXTRA && cut == CUT_LEATHER) { rough = 0.5; }
      if (slot == SLOT_EXTRA && cut == CUT_SCARF) { float w = fract(p.y * 9.0 + side * 0.8); c = mix(c, second, seed > 0.5 ? soft(abs(w - 0.5) - 0.18, 0.04 + px * 9.0) : 0.0); rough = 0.95; }
      float show = saturate(1.5 - px * 60.0);                      // creases can be seen up to about 25 m
      if (show > 0.0 && slot != SLOT_EXTRA) {
        vec3 q = p / tall, h3 = folds(p, stepX, stepY, tall, slot == SLOT_BOTTOM && cut != CUT_HANG ? 1 : cut == CUT_HANG || cut == CUT_COAT ? 2 : 0, seed); float deep = cut == CUT_PUFFER ? 0.003 : cut == CUT_SLIM ? 0.0035 : cut == CUT_HANG ? 0.013 : cut == CUT_ZIP ? 0.011 : cut == CUT_COAT ? 0.013 : 0.009, h = h3.x;
        rise = h3.yz * deep * show; shade *= mix(1.0, 0.60 + 0.52 * h, show * min(deep / 0.009, 1.0));
        float arm = onArm(q).x, seam = arm < 0.0 ? soft(abs(abs(side) - 1.57) * 0.15 - 0.0008, 0.0008 + px) : 0.0, stitch = soft(abs(vRim - 0.020) - 0.0009, 0.0007 + px), fine = saturate(1.4 - px * 260.0);
        if (cut == CUT_DENIM) { vec2 k = vec2(abs(q.x) - 0.050, q.y - 0.553) / vec2(0.031, 0.034); seam = max(seam, p.z > 0.0 ? soft(abs(max(abs(k.x), abs(k.y) + 0.12 * abs(k.x)) - 1.0) - 0.035, 0.03 + px * 20.0) : soft(abs(q.x * sign(q.x) - 0.092 + 0.55 * (0.585 - q.y)) - 0.0008, 0.0008 + px) * step(0.555, q.y)); }          // pockets
        weave *= 1.0 - 0.30 * max(seam, stitch) * fine; shade *= 0.65 + 0.35 * smoothstep(0.0, 0.004 + px, vRim); height += (0.0012 * smoothstep(0.024, 0.018, vRim) + 0.0010 * smoothstep(0.0, 0.006, abs(abs(side) - 1.57) * 0.15)) * fine;
        if ((cut == CUT_KNIT || cut == CUT_ZIP) && vRim < 0.055) weave *= 1.0 - 0.22 * near * smoothstep(0.055, 0.050, vRim) * (0.5 + 0.5 * sin((arm > 0.0 ? onArm(q).y * 0.05 : side * 0.16) * 1100.0));                  // ribs of cuffs and hem
      }
      c *= weave * (0.92 + 0.16 * vnoise(vec2(side * 2.2 + p.x * 9.0, p.y * 7.0)));
    }
  } else if (cut == CUT_BIRD) {
    rough = 0.6; float body = saturate(p.y * 4.0); c *= 0.85 + 0.3 * vnoise(p.xz * 220.0);
    if (slot == SLOT_METAL) c = colour(C.x); if (slot == SLOT_EXTRA && G.z > 0.5) { float f = saturate(1.0 - abs(dot(n, normalize(vRel)))); c = mix(c, mix(vec3(0.05, 0.20, 0.10), vec3(0.20, 0.06, 0.17), smoothstep(0.3, 0.7, f)), 0.7); rough = 0.35; }       // the neck of a pigeon shines green and purple
    if (slot == SLOT_TOP && G.z > 0.5) c = mix(c, vec3(0.025), max(soft(abs(fract(p.z * 13.0) - 0.5) - 0.13, 0.04) * step(0.0, p.z), 0.0) * 0.85);                                                                          // two dark bars on the wings
  } else if (cut == CUT_COAT_OF_FUR) {
    float h = vnoise(vec2(p.z * 160.0, p.y * 60.0)) * 0.6 + vnoise(vec2(p.x * 170.0 + 9.0, p.z * 60.0)) * 0.4; rough = 0.9; if (slot != SLOT_METAL) { c = mix(c, second, G.z * smoothstep(0.42, 0.58, vnoise(p.zy * vec2(6.0, 9.0) + seed * 40.0) + 0.25 * smoothstep(0.16, 0.05, p.y))); c *= mix(1.0, 0.65 + 0.7 * h, 0.3 + 0.7 * near); } else { c = vec3(0.012); rough = 0.25; }
  } else { rough = slot == SLOT_METAL ? 0.35 : slot == SLOT_SOLE ? 0.8 : 0.75; if (slot == SLOT_METAL) c = vec3(0.35); if (slot == SLOT_SOLE) c = vec3(0.025); c *= 0.95 + 0.1 * vnoise(p.xy * 300.0); }      // pram, umbrella, suitcase
  if (human) n = bumped(n, vRel, rise + vec2(dFdx(height), dFdy(height)));
  if (!gl_FrontFacing) n = -n;
  Surface s = surface(); s.albedo = c * shade; s.normal = n; s.rough = rough; s.metal = metal; s.ao = vLight * mix(1.0, shade, 0.6); s.sky = F.z; s.bare = 1.0; s.moving = 1.0;
  writeSurface(s); g4 = (vNow.xy / vNow.z - vWas.xy / vWas.z) * 0.5;
}`;

// The leash of a dog: a hanging band between hand and collar.
export const LEASH_VS = `${COMMON}
in vec4 iFrom, iTo; uniform vec3 uOrigin; out vec3 vN, vRel; flat out float vSky;             // from: hand, sag; to: collar, sky
void main() {
  float t = float(gl_VertexID / 2) / 10.0, side = float(gl_VertexID & 1) * 2.0 - 1.0; vec3 p = mix(iFrom.xyz, iTo.xyz, t) - vec3(0.0, iFrom.w * 4.0 * t * (1.0 - t), 0.0) + uOrigin, d = iTo.xyz - iFrom.xyz - vec3(0.0, iFrom.w * 4.0 * (1.0 - 2.0 * t), 0.0);
  vec3 across = normalize(cross(d, p)); float w = max(0.008, length(p) * 0.0011); vN = normalize(cross(across, d)); if (dot(vN, p) > 0.0) vN = -vN; p += across * side * w; vRel = p; vSky = iTo.w; gl_Position = vVP * vec4(p, 1.0);
}`;
export const LEASH_FS = `${COMMON}${GBUFFER_OUT}
in vec3 vN, vRel; flat in float vSky; layout(location = 4) out vec2 g4;
void main() { Surface s = surface(); s.albedo = vec3(0.16, 0.02, 0.02); s.normal = normalize(vN); s.sky = vSky; s.bare = 1.0; s.moving = 1.0; writeSurface(s); vec4 a = uVPNow * vec4(vRel, 1.0), b = uVPPrev * vec4(vRel, 1.0); g4 = (a.xy / a.w - b.xy / b.w) * 0.5; }`;
