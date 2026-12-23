// Shaders of the facades.  The wall shader draws every wall of the detailed city; the near shader draws the real geometry close to the camera.
// Both take colours and surfaces from the same functions, so the change from one to the other is hard to see.
import { COMMON, GBUFFER_OUT } from '../../core/glsl.js';
import { PROFILES_GLSL } from './profiles.js';
import { RAILINGS_GLSL } from './railings.js';
import { STRETCH } from './layout.js';
import { NEAR_UNIT } from './near_mesh.js';

// ---- one row of the building table, unpacked (byte layout: pipeline/facade_table.py) ----
const HOUSE = `
struct House { vec3 wall, trim, frame, base; float eave, levels, floorH, groundH, plinth, cornice, dirt, plaster, baseMat, rustic, quoins, lit, curtain; int corniceKind, courses; uint seed, flags, use; };
float u8at(uint v, int i) { return float((v >> uint(8 * i)) & 255u); }
vec3 rgbAt(uint v) { return toLinear(vec3(float(v & 255u), float((v >> 8u) & 255u), float((v >> 16u) & 255u)) / 255.0); }
House house(uvec4 a, uvec4 b, uvec4 c, uvec4 d) {
  House h; h.eave = float(a.x >> 16u) * 0.01; h.levels = u8at(a.y, 1); h.flags = a.y >> 24u; h.floorH = max(u8at(a.z, 0) / 32.0, 0.5); h.groundH = max(u8at(a.z, 1) / 32.0, 0.5);
  h.seed = a.w & 65535u; h.plinth = u8at(a.w, 2) * 0.01; h.cornice = u8at(a.w, 3) * 0.01;
  h.wall = rgbAt(b.x); h.dirt = u8at(b.x, 3) / 255.0; h.trim = rgbAt(b.y); h.plaster = u8at(b.y, 3); h.frame = rgbAt(b.z); h.base = rgbAt(b.w); h.baseMat = u8at(b.w, 3);
  h.corniceKind = int(c.z & 255u); h.courses = int((c.z >> 8u) & 255u); h.quoins = u8at(c.z, 2); h.rustic = u8at(c.z, 3); h.lit = u8at(d.y, 2) / 255.0; h.curtain = u8at(d.y, 3) / 255.0; h.use = (d.z >> 8u) & 255u;
  return h;
}
#define FLAG_GALLERY 2u
`;

// ---- surfaces ----
// place: metres along the wall and above floor 0.  px: size of a pixel on the wall in metres.
const SURFACES = `
#define M_WALL 0
#define M_TRIM 1
#define M_FRAME 2
#define M_GLASS 3
#define M_IRON 4
#define M_WOOD 5
#define M_STONE 6
#define M_SIGN 7
#define M_CLOTH 8
#define M_BARS 9
vec3 materialColour(int m, House h, uint seed) {
  if (m == M_TRIM) return h.trim;
  if (m == M_FRAME) return h.frame;
  if (m == M_IRON || m == M_BARS) return vec3(0.022, 0.024, 0.026);
  if (m == M_WOOD) return mix(vec3(0.085, 0.045, 0.024), h.frame, 0.35 + 0.4 * hashU(uint(h.seed) + 5u));
  if (m == M_STONE) return mix(h.base, vec3(0.33, 0.31, 0.27), 0.5);
  if (m == M_SIGN || m == M_CLOTH) { float t = hashU(seed + 11u); return t < 0.2 ? vec3(0.32, 0.03, 0.03) : t < 0.4 ? vec3(0.02, 0.07, 0.2) : t < 0.55 ? vec3(0.03, 0.12, 0.06) : t < 0.75 ? vec3(0.5, 0.47, 0.42) : t < 0.88 ? vec3(0.03) : vec3(0.5, 0.33, 0.05); }
  return h.wall;
}
// Rendered wall: slow stains, soot where rain does not reach, splashes at the foot, fine grain close by.
void render(inout Surface s, House h, vec2 place, float shelter, float px, vec3 T) {
  vec2 q = place + float(h.seed & 255u) * 3.7;
  float big = vnoise(q * vec2(0.22, 0.16)), mid = vnoise(q * vec2(1.3, 0.8)), streak = vnoise(vec2(q.x * 3.1, q.y * 0.22)), fine = saturate(1.0 - px * 25.0);
  float grime = h.dirt * (0.35 * big + 0.3 * streak + 0.35 * mid);
  grime += h.dirt * shelter * 0.45 + 0.35 * h.dirt * smoothstep(0.9, 0.0, place.y) * (0.4 + 0.6 * mid);
  s.albedo *= mix(vec3(1.0), vec3(0.42, 0.4, 0.38), saturate(grime * 0.85)) * (0.95 + 0.1 * big);
  if (fine > 0.0) {
    vec2 g = q * 38.0; float a = vnoise(g), b = vnoise(g + vec2(0.7, 0.0)), c = vnoise(g + vec2(0.0, 0.7));
    s.albedo *= 1.0 + fine * 0.12 * (a - 0.5); s.normal = normalize(s.normal + fine * 0.16 * ((a - b) * T + (a - c) * vec3(0.0, 1.0, 0.0)));
  }
  s.rough = 0.9;
}
`;

// ---- windows ----
// A room behind every pane: the ray goes on into a box as wide as the field and as high as the storey.  By day it is dim, in the evening some are lit.
const PANE = `
struct Pane { vec2 at; vec2 room; vec3 dir; float px; uint seed; float curtain; float lit; };   // at: place in the room's front, from its lower left corner; dir: right, up, inwards
void pane(inout Surface s, Pane p) {
  float r0 = hashU(p.seed), r1 = hashU(p.seed + 1u), r2 = hashU(p.seed + 2u), r3 = hashU(p.seed + 3u);
  bool on = r0 < p.lit * uNight.y * 2.0;
  vec3 lamp = r1 < 0.72 ? vec3(1.0, 0.66, 0.34) : r1 < 0.93 ? vec3(1.0, 0.86, 0.68) : vec3(0.55, 0.7, 1.0);
  vec3 day = uSH[0].rgb * 0.045, lampL = on ? lamp * uNight.z * 0.8 : vec3(0.0), wallC = mix(vec3(0.55, 0.5, 0.42), vec3(0.5, 0.42, 0.33), r2) * (0.7 + 0.5 * r3);
  // curtains: drawn aside, or a thin white one in front of everything
  float x = p.at.x / p.room.x, side = 0.16 + 0.2 * r1 * r1, thin = step(1.0 - p.curtain, r2), fold = 0.75 + 0.25 * sin(p.at.x * 55.0 + 9.0 * r3) * saturate(1.0 - p.px * 40.0);
  float cloth = max(thin * 0.62, smoothstep(side + p.px, side, min(x, 1.0 - x)) * step(0.35, r3));
  vec3 c = vec3(0.0);
  if (p.px < 0.25) {
    vec3 size = vec3(p.room, 4.2), o = vec3(p.at, 0.0), d = p.dir, inv = 1.0 / (abs(d) + 1e-4) * sign(d + 1e-6), t3 = (step(0.0, d) * size - o) * inv;
    float t = min(t3.x, min(t3.y, max(t3.z, 0.0))); vec3 hit = o + d * t, n = t == t3.y ? vec3(0.0, -sign(d.y), 0.0) : t == t3.x ? vec3(-sign(d.x), 0.0, 0.0) : vec3(0.0, 0.0, -1.0);
    vec3 a = n.y > 0.5 ? vec3(0.13, 0.075, 0.04) : n.y < -0.5 ? vec3(0.62) : wallC;
    if (n.z < -0.5) { vec2 pic = hit.xy - vec2(size.x * (0.3 + 0.4 * r3), 1.5); a = mix(a, vec3(0.12, 0.1, 0.09) + 0.25 * vec3(r1, r2, r3), step(max(abs(pic.x) - 0.45, abs(pic.y) - 0.35), 0.0)); if (hit.y < 0.85 && abs(hit.x - size.x * r2) < 0.9) a = mix(vec3(0.2, 0.12, 0.08), vec3(0.12, 0.14, 0.2), r1); }
    vec3 bulb = vec3(size.x * 0.5, size.y - 0.55, 2.1), l = bulb - hit; float q = dot(l, l);
    c = a * (lampL * 5.0 * saturate(dot(n, l) / sqrt(q)) / (q + 0.6) + lampL * 0.35 + day * exp(-hit.z * 0.45));
    vec3 m = bulb - o - d * dot(bulb - o, d); c += lampL * 9.0 * smoothstep(0.02, 0.0, dot(m, m)) * step(dot(bulb - o, d), t);
  } else c = wallC * (lampL * 0.9 + day * 0.5);
  vec3 clothC = mix(vec3(0.72, 0.7, 0.66), mix(vec3(0.5, 0.36, 0.22), vec3(0.4, 0.42, 0.45), r1), 1.0 - thin) * fold;
  s.albedo = clothC * cloth * 0.75; s.glow = mix(c, clothC * lampL * 0.55, cloth); s.rough = 0.06; s.metal = 0.0; s.model = MODEL_GLASS;
}
`;

// ---- pieces ----
const PIECES = `
uniform highp sampler2DArray tFacA, tFacB;                         // normal right and up, height, openness | shares of trim, frame, glass, special
uniform highp sampler2D tOpen;                                     // row = piece: [middle, sill, width, height] of the hole, [rise, depth, cell width, cell height], [special material, holes, 0, 0], second hole
float hole(vec2 p, vec4 o, float rise) {                           // distance in metres to the edge of the hole, positive inside
  float x = abs(p.x - o.x), hw = o.z * 0.5, top = o.y + o.w - rise + (rise > 0.0 ? rise * sqrt(max(0.0, 1.0 - sq(x / hw))) : 0.0);
  return min(hw - x, min(p.y - o.y, top - p.y));
}
`;

const VARY = (dir) => `
${dir} vec3 vP; ${dir} vec2 vWall; flat ${dir} vec4 vInfo; flat ${dir} vec3 vN; flat ${dir} float vLayer; flat ${dir} uvec4 vA, vB, vC, vD; flat ${dir} uvec4 vGrid; flat ${dir} float vNear;`;

const PLACE = `
uniform vec3 uOrigin;                                              // centre of the region minus the origin of the view
uniform float uLayer;                                              // layer of the region in the sky visibility map
uniform highp usampler2D tBuildings; uniform int uRow;
uvec4 building(uint i, int k) { return texelFetch(tBuildings, ivec2(int(i & 255u) * 4 + k, uRow + int(i >> 8)), 0); }
`;

// ---- walls ----
export const WALL_ATTRIBS = { aPos: 0, aYB: 1, aUL: 2, aN: 3, aTB: 4, aField: 5, aGrid: 6 };
export const WALL_LAYOUT = (gl) => [
  { loc: 0, size: 2, type: gl.SHORT }, { loc: 1, size: 2, type: gl.UNSIGNED_SHORT, offset: 4, integer: true }, { loc: 2, size: 2, type: gl.UNSIGNED_SHORT, offset: 8 }, { loc: 3, size: 4, type: gl.BYTE, offset: 12, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 16, integer: true }, { loc: 5, size: 1, type: gl.UNSIGNED_INT, offset: 20, integer: true }, { loc: 6, size: 2, type: gl.UNSIGNED_SHORT, offset: 24, integer: true }];

export const WALL_VS = `${COMMON}${PLACE}
uniform highp usampler2D tNear;                                    // x: block of the region, y: layer; 1 = its walls have real holes now
in vec2 aPos; in uvec2 aYB; in vec2 aUL; in ivec4 aN; in uvec2 aTB; in uint aField; in uvec2 aGrid;
#if !defined(DEPTH_ONLY) || defined(CUT)
${VARY('out')}
#endif
void main() {
  vec3 p = vec3(aPos.x * 0.02, float(aYB.x) * 0.01, aPos.y * 0.02);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#if !defined(DEPTH_ONLY) || defined(CUT)
  vA = building(aYB.y, 0); vB = building(aYB.y, 1); vC = building(aYB.y, 2); vD = building(aYB.y, 3);
  float g = float(vA.x & 65535u) * 0.01;
  vP = p; vWall = vec2(aUL.x * 0.01, p.y - g); vInfo = vec4(aUL.y * 0.01, float(aTB.x) * 0.01 - g, float(aTB.y) * 0.01 - g, float(aN.z));
  vN = normalize(vec3(float(aN.x), 0.0, float(aN.y))); vLayer = uLayer; vGrid = uvec4(aField & 0xffffffu, aField >> 24u, aGrid.x & 255u, aGrid.x >> 8u);
  vNear = float(texelFetch(tNear, ivec2(int(aGrid.y), int(uLayer)), 0).r);
#endif
}`;

const FIELD = `
uniform highp usampler2D tCells;                                   // piece of every field of the region
struct Field { int piece, i, j, axes; float w, h, y0; vec2 f; };   // f: place in the field, 0..1
Field field(House h, float u, float v) {
  Field q; q.axes = int(vGrid.y); float pier = float(vGrid.w) * 0.02, a, b;
  q.w = q.axes > 0 ? (vInfo.x - 2.0 * pier) / float(q.axes) : vInfo.x; a = (u - pier) / q.w; q.i = int(floor(a));
  bool low = v < h.groundH; b = low ? v / h.groundH : (v - h.groundH) / h.floorH; q.j = low ? (v < 0.0 ? -1 : 0) : 1 + int(floor(b)); q.h = low ? h.groundH : h.floorH; q.y0 = low ? 0.0 : h.groundH + float(q.j - 1) * h.floorH;
  q.f = vec2(a - float(q.i), low ? b : fract(b)); q.piece = 0;
  if (q.axes > 0 && q.i >= 0 && q.i < q.axes && q.j >= 0 && q.j < int(vGrid.z)) { int k = int(vGrid.x) + q.j * q.axes + q.i; q.piece = int(texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r); }
  return q;
}
vec2 stretch(Field q, vec4 info) { return vec2(clamp(q.w / info.z, ${STRETCH[0]}, ${STRETCH[1]}), q.h / info.w); }
vec2 inPiece(Field q, vec4 info, vec2 k) { return vec2((q.f.x - 0.5) * q.w / k.x, q.f.y * info.w); }                 // metres in the frame of the piece
`;

// Depth only, with the holes that the near mesh fills.
export const WALL_CUT_FS = `${COMMON}${GBUFFER_OUT}${HOUSE}${PIECES}${VARY('in')}${FIELD}
void main() {
  if (vNear < 0.5) return;
  House h = house(vA, vB, vC, vD); Field q = field(h, vWall.x, vWall.y);
  if (q.piece > 0) { vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); vec2 p = inPiece(q, e, stretch(q, e));
    if (hole(p, o, e.x) > 0.0 || (m.y > 1.5 && hole(p, texelFetch(tOpen, ivec2(3, q.piece), 0), m.z) > 0.0)) discard; }
}`;

export const WALL_FS = `${COMMON}${GBUFFER_OUT}${HOUSE}${SURFACES}${PANE}${PIECES}${PROFILES_GLSL}${VARY('in')}${FIELD}
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
float under(float below, float out_, vec3 l) { return below > 0.0 && l.z > 0.02 && l.y > 0.0 ? step(below, out_ * l.y / l.z) : 0.0; }   // shadow of a ledge that is "below" metres higher
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD);
  float u = vWall.x, v = vWall.y, top = vInfo.y; int kind = int(vInfo.w + 0.5);
  vec3 N = vN, T = vec3(N.z, 0.0, -N.x), d = normalize(vP + uOrigin), dt = vec3(dot(d, T), d.y, max(-dot(d, N), 0.02)), lt = vec3(dot(uSunDir.xyz, T), uSunDir.y, dot(uSunDir.xyz, N));
  vec2 cu = vec2(u, v), gx = dFdx(cu), gy = dFdy(cu); float px = max(length(gx), length(gy)), pxMin = min(length(gx), length(gy));
  Field q = field(h, u, v);
  vec3 nt = vec3(0.0, 0.0, 1.0); vec4 share = vec4(0.0); float height = 0.0, open = 1.0, shade = 0.0, shelter = 0.0; bool glass = false; vec2 paneAt = vec2(0.0); int special = M_IRON;
  s.albedo = q.j == 0 && kind == 0 ? h.base : h.wall;
  if (q.piece > 0) {
    vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); special = int(m.x);
    vec2 k = stretch(q, e), p = inPiece(q, e, k), sc = vec2(1.0 / (k.x * e.z), 1.0 / (k.y * e.w)); float rise = e.x, depth = e.y;
    if (m.y > 1.5) { vec4 o2 = texelFetch(tOpen, ivec2(3, q.piece), 0); if (abs(p.x - o2.x) < abs(p.x - o.x)) { o = o2; rise = m.z; } }
    float in0 = hole(p, o, rise); vec2 at = p; int side = 0;
#ifdef CUT
    if (vNear > 0.5 && in0 > 0.0) discard;
#endif
    if (in0 > 0.0 && px < 0.3) {                                   // the window lies behind the wall: follow the ray to its plane or to the side of the hole
      vec2 sl = dt.xy / dt.z / k, b = p + sl * depth;
      if (hole(b, o, rise) <= 0.0) {
        float hw = o.z * 0.5, tx = sl.x > 0.0 ? (o.x + hw - p.x) / sl.x : sl.x < 0.0 ? (o.x - hw - p.x) / sl.x : 1e3, ty = sl.y > 0.0 ? (o.y + o.w - rise * 0.5 - p.y) / sl.y : sl.y < 0.0 ? (o.y - p.y) / sl.y : 1e3, t = clamp(min(tx, ty), 0.0, depth);
        side = tx < ty ? 1 : 2; nt = side == 1 ? vec3(-sign(sl.x), 0.0, 0.0) : vec3(0.0, -sign(sl.y), 0.0); height = -t; open = mix(0.75, 0.35, t / depth); at = p + sl * t;
        vec2 sp = at + lt.xy / max(lt.z, 0.03) * t / k; shade = lt.z > 0.0 && hole(sp, o, rise) > -0.02 ? 0.0 : 1.0;
      } else { at = b; vec2 sp = b + lt.xy / max(lt.z, 0.03) * depth / k; shade = lt.z > 0.0 ? smoothstep(0.02 + px, -0.02 - px * 0.2, hole(sp, o, rise)) : 1.0; }
    }
    if (side == 0) {
      vec3 uv = vec3(at.x / e.z + 0.5, at.y / e.w, float(q.piece)); vec4 A = textureGrad(tFacA, uv, gx * sc, gy * sc); share = textureGrad(tFacB, uv, gx * sc, gy * sc);
      nt.xy = A.xy * 2.0 - 1.0; nt.z = sqrt(max(0.05, 1.0 - dot(nt.xy, nt.xy))); height = A.z * 2.0 - 0.5; open = A.a;
      if (in0 <= 0.0 && lt.z > 0.02 && px < 0.35) {                // shadows of ledges and balconies, a few steps through the relief towards the sun
        vec2 st = lt.xy / lt.z * vec2(1.0 / (k.x * e.z), 1.0 / (k.y * e.w));
        for (int i = 0; i < 4; i++) { float up = float[](0.07, 0.22, 0.5, 0.95)[i]; if (up <= height) continue; vec2 z = uv.xy + st * (up - max(height, 0.0)); if (abs(z.x - 0.5) > 0.5 || z.y > 1.0) break; shade = max(shade, smoothstep(up - 0.08, up + 0.03, textureLod(tFacA, vec3(z, uv.z), log2(max(px * 85.0, 1.0))).z * 2.0 - 0.5)); }
      }
      shelter = saturate(textureLod(tFacA, vec3(uv.x, uv.y + 0.07, uv.z), 3.0).z * 2.0 - 0.5 - height) * 2.5;
      if (share.b > 0.5) { glass = true; paneAt = vec2((at.x / e.z + 0.5) * q.w, at.y * k.y); }
    }
  }
  float wallShare = 1.0 - saturate(dot(share, vec4(1.0)));
  // ---- bands along the wall ----
  bool eave = abs(top - h.eave) < 0.4; float small = kind == 1 ? 0.5 : 1.0, ch = eave && kind != 2 ? h.cornice * small : 0.0, co = ch * CORNICE_OUT[clamp(h.corniceKind, 0, ${5 - 1})], t = v - (top - ch);
  float trim = 0.0;
  if (ch > 0.0) {
    float in_ = smoothstep(-px, px, t); trim = in_; float f = saturate(t / ch); nt = mix(nt, normalize(vec3(0.0, f < 0.4 ? -0.35 : f > 0.85 ? 0.5 : -0.1, 1.0)), in_); open = mix(open, f < 0.45 ? 0.55 : 0.9, in_);
    shade = max(shade, under(-t, co, lt)); shelter = max(shelter, smoothstep(-0.9, 0.0, t) * 0.5);
  }
  if (kind != 1 && kind != 2 && h.courses > 0) for (int c = 0; c < 2; c++) {
    int lev = int(h.levels), j = c == 0 ? q.j : q.j + 1; if (j < 1 || j >= lev || !((h.courses & 2) != 0 || (j == 1 && (h.courses & 1) != 0) || (j == lev - 1 && lev > 2 && (h.courses & 4) != 0))) continue;
    float b = v - (h.groundH + float(j - 1) * h.floorH), in_ = smoothstep(px, -px, abs(b) - COURSE_H * 0.5); trim = max(trim, in_); nt = mix(nt, vec3(0.0, sign(b) * 0.35, 0.94), in_); shade = max(shade, under(-b - COURSE_H * 0.1, COURSE_OUT, lt) * (1.0 - in_));
  }
  if (kind == 1 && (h.flags & FLAG_GALLERY) != 0u && vNear < 0.5) for (int c = 0; c < 2; c++) {            // galleries seen from afar
    int j = q.j + c; if (j < 1 || j >= int(h.levels)) continue; float b = v - (h.groundH + float(j - 1) * h.floorH); shade = max(shade, under(-b - GALLERY_THICK, GALLERY_DEPTH, lt)); open *= mix(1.0, 0.45, smoothstep(-1.2, -0.1, b) * step(b, 0.0));
    float slab = smoothstep(px, -px, abs(b + GALLERY_THICK * 0.5) - GALLERY_THICK * 0.5); trim = max(trim, slab);
  }
  if (h.rustic > 0.0 && kind != 1 && kind != 2 && q.j >= 0 && float(q.j) < h.rustic && ch * step(0.0, t) == 0.0 && height > -0.02) {      // courses of cut stone, grooves of 3 cm
    float rows = max(1.0, floor(q.h / 0.42)), rh = q.h / rows, y = (v - q.y0) / rh, row = floor(y), fy = (y - row) * rh, gy_ = min(fy, rh - fy), l = 1.05, x = u / l + 0.5 * mod(row, 2.0), fx = (x - floor(x)) * l, gx_ = min(fx, l - fx), g = min(gy_, gx_);
    float groove = smoothstep(0.02 + px, 0.02 - px * 0.5, g) * saturate(1.2 - px * 12.0) * wallShare; s.albedo *= 1.0 - 0.45 * groove; open *= 1.0 - 0.4 * groove; if (px < 0.03) nt.xy += wallShare * smoothstep(0.045, 0.02, g) * (gy_ < gx_ ? vec2(0.0, fy < rh * 0.5 ? -0.7 : 0.7) : vec2(fx < l * 0.5 ? -0.7 : 0.7, 0.0));
    s.albedo *= 0.94 + 0.12 * hash12(vec2(floor(x), row) + float(h.seed & 63u));
  }
  float pl = kind == 1 || kind == 2 ? 0.0 : h.plinth; s.albedo = mix(s.albedo, h.base * 0.75, smoothstep(px, -px, v - pl) * wallShare);
  // ---- colours ----
  vec3 wallC = s.albedo; uint seed = uint(h.seed) * 31u + uint(max(q.i, 0)) * 1009u + uint(max(q.j, 0)) * 9176u; seed &= 65535u;
  s.albedo = wallC * wallShare + h.trim * share.r + h.frame * share.g + materialColour(special, h, seed) * share.a + vec3(0.03) * share.b; s.albedo = mix(s.albedo, h.trim, trim); if (trim > 0.5) glass = false;
  nt = normalize(vec3(nt.xy, max(nt.z, 0.05))); s.normal = normalize(T * nt.x + vec3(0.0, nt.y, 0.0) + N * nt.z);
  if (glass) {
    pane(s, Pane(paneAt, vec2(q.w, q.h), dt, px, pcg(seed), h.curtain, h.lit)); s.normal = normalize(N + 0.012 * (hash22(vec2(q.i, q.j) + float(h.seed)).x - 0.5) * T);
  } else { render(s, h, cu, shelter, pxMin, T); s.rough = mix(s.rough, 0.45, share.g); }
  s.ao = open * mix(0.78, 1.0, smoothstep(0.0, 1.4, v - vInfo.z)); s.extra = shade;
  s.sky = mix(texture(tSkyVis, vec3((vP.xz + N.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(v / max(top, 3.0))));
  writeSurface(s);
}`;

// ---- near mesh ----
export const NEAR_ATTRIBS = { aPos: 0, aHM: 1, aOct: 2, aLO: 3, aUv: 4, aSeed: 5 };
export const NEAR_LAYOUT = (gl) => [
  { loc: 0, size: 3, type: gl.SHORT }, { loc: 1, size: 1, type: gl.UNSIGNED_SHORT, offset: 6, integer: true }, { loc: 2, size: 2, type: gl.BYTE, offset: 8 }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 10, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 12, normalized: true }, { loc: 5, size: 1, type: gl.UNSIGNED_SHORT, offset: 16, integer: true }];
export const NEAR_VS = `${COMMON}${PLACE}
uniform vec3 uBlock;                                               // middle of the block relative to the middle of the region, height of its zero level
in vec3 aPos; in uint aHM; in vec2 aOct; in uvec2 aLO; in vec2 aUv; in uint aSeed;
out vec3 vP; out vec3 vNrm; out vec3 vBar; out vec2 vUv; flat out uvec4 vA, vB, vC, vD; flat out ivec3 vWhat; flat out uint vSeed; out float vOpen; flat out float vLayer;
void main() {
  vec3 p = aPos * ${NEAR_UNIT} + uBlock; gl_Position = vVP * vec4(p + uOrigin, 1.0); vWhat = ivec3(int(aHM >> 12u), int(aLO.x), 0); vOpen = float(aLO.y) / 255.0;
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vBar = vec3(dot(p.xz, vec2(abs(n.z), n.x * sign(n.z + 1e-4) * -1.0)), vOpen, aUv.x * 255.0);          // the same number on both sides of a panel
#ifndef DEPTH_ONLY
  uint b = aHM & 4095u; vA = building(b, 0); vB = building(b, 1); vC = building(b, 2); vD = building(b, 3); vP = p; vSeed = aSeed; vLayer = uLayer; vNrm = n; vUv = aUv;
#endif
}`;
export const NEAR_DEPTH_FS = `${RAILINGS_GLSL}
in vec3 vBar; flat in ivec3 vWhat;
void main() { if (vWhat.x == 9 && railing(vBar.xy, int(vBar.z + 0.5), fwidth(vBar.x)) < 0.4) discard; }`;
export const NEAR_FS = `${COMMON}${GBUFFER_OUT}${HOUSE}${SURFACES}${PANE}${PIECES}${RAILINGS_GLSL}
in vec3 vP; in vec3 vNrm; in vec3 vBar; in vec2 vUv; flat in uvec4 vA, vB, vC, vD; flat in ivec3 vWhat; flat in uint vSeed; in float vOpen; flat in float vLayer;
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD); int m = vWhat.x, piece = vWhat.y; vec3 n = normalize(vNrm), rel = vP + uOrigin; float px = max(fwidth(vP.y), length(fwidth(vP.xz))), y = vP.y - float(vA.x & 65535u) * 0.01;
  if (m == M_BARS && railing(vBar.xy, int(vBar.z + 0.5), px) < ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))) discard;            // half covered pixels: the temporal filter averages them
  vec3 f = abs(n.y) > 0.98 ? vec3(0.0, 0.0, 1.0) : normalize(vec3(n.x, 0.0, n.z)), T = vec3(f.z, 0.0, -f.x);
  if (m == M_GLASS) {
    vec4 e = texelFetch(tOpen, ivec2(1, piece), 0); vec3 d = normalize(rel); bool low = y < h.groundH;
    pane(s, Pane(vUv * e.zw, e.zw, vec3(dot(d, T), d.y, max(-dot(d, f), 0.02)), px, pcg(vSeed), h.curtain, h.lit)); s.normal = f;
  } else {
    s.normal = n; s.albedo = m == M_WALL ? (y < h.groundH ? h.base : h.wall) : materialColour(m, h, vSeed);
    if (piece > 0) { vec4 a = texture(tFacA, vec3(vUv, float(piece))); if (dot(n, f) > 0.9) { vec2 r = a.xy * 2.0 - 1.0; s.normal = normalize(n + (T * r.x + vec3(0.0, r.y, 0.0)) * 0.9); } }
    if (m == M_WALL || m == M_TRIM || m == M_STONE) render(s, h, vec2(dot(vP, T), y), 0.35 * (1.0 - vOpen), px, T);
    else { s.rough = m == M_IRON || m == M_BARS ? 0.5 : m == M_CLOTH ? 0.95 : 0.5; s.albedo *= 0.88 + 0.24 * vnoise(vec2(dot(vP, T), y) * vec2(9.0, 2.5)); }
  }
  s.ao = m == M_BARS ? 0.9 : vOpen; s.sky = mix(texture(tSkyVis, vec3((vP.xz + f.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(y / max(h.eave, 3.0))));
  writeSurface(s);
}`;
