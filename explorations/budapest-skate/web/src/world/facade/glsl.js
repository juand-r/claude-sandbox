// Shaders of the facades.  The wall shader draws every wall of the detailed city; the near shader draws the real geometry close to the camera.
// Both take colours and surfaces from the same functions (surfaces.js, rooms.js, bands.js), so the change from one to the other is hard to see.
import { COMMON, GBUFFER_OUT } from '../../core/glsl.js';
import { PROFILES_GLSL } from './profiles.js';
import { FORGED, RAILINGS_GLSL, RAILING_KINDS } from './railings.js';
import { END, KIND, LIFT, OVER_TWO, STRETCH, WALLS_WIDE } from './layout.js';
import { MAT, NEAR_UNIT } from './near_mesh.js';
import { TINT } from './designed.js';
import { HOUSE, colour, surfaces } from './surfaces.js';
import { PANE } from './rooms.js';
import { BANDS } from './bands.js';
import { SHUTTERS, SHUTTER_SKIN, WINDOW } from './shutters.js';

// ---- shadows in the relief of a piece ----
// Steps towards the sun, in metres out of the wall: so close together that the shadow of a sill 3 to 9 cm deep stays in one piece.  Compared with a fine march (80 steps, 19 pieces, 3 suns) the
// mean error is 0.01 to 0.04; most pixels stop after one coarse read that tells whether anything stands out towards the sun.
const RELIEF_SHADOW = `
const float STEP[7] = float[](0.022, 0.055, 0.1, 0.18, 0.34, 0.6, 0.95);
// at: place in the picture (x, y, layer), to: way through the picture for one metre out of the wall, base: height of the place itself, above_: mean height of what stands 0.4 m above it, most: greatest height of the piece
float reliefShadow(vec3 at, vec2 to, float base, float above_, float most, float px) {
  if (most < 0.5 && above_ < base + 0.012 && textureLod(tFacA, vec3(at.xy + to * 0.06, at.z), 4.0).HEIGHT * 2.0 - 0.5 < base + 0.012) return 0.0;
  float shade = 0.0, lod = log2(max(px * 85.0, 1.0));
  for (int i = px > 0.04 ? 2 : 0; i < 7; i++) {
    float up = STEP[i], w = min(up * 0.5, 0.05); vec2 z = at.xy + to * up; if (base + up > most + w || abs(z.x - 0.5) > 0.5 || z.y > 1.0) break;
    shade = max(shade, smoothstep(base + up - w, base + up + w * 0.6, textureLod(tFacA, vec3(z, at.z), lod).HEIGHT * 2.0 - 0.5)); if (shade > 0.98) break;
  }
  return shade;
}
`;

// ---- pieces ----
const PIECES = `
#ifdef RELIEF_SPLIT                                                // packed: tFacA holds height and openness, tFacN the normal
uniform highp sampler2DArray tFacN;
#define HEIGHT x
#define NORMALS tFacN
#define PACKED_NORMAL(a, n) a = vec4(n.xy, a.xy);
#else
#define HEIGHT z
#define NORMALS tFacA
#define PACKED_NORMAL(a, n)
#endif
uniform highp sampler2DArray tFacA, tFacB;                         // normal right and up, height, openness | shares of special, frame, glass, trim (read with .agbr)
uniform highp sampler2D tOpen;                                     // row = piece: [middle, sill, width, height] of the hole, [rise, depth, cell width, cell height], [special material (+ 16: with shutters), holes, rise of the second hole, how far the relief stands out], second hole
float hole(vec2 p, vec4 o, float rise) {                           // distance in metres to the edge of the hole, positive inside
  float x = abs(p.x - o.x), hw = o.z * 0.5, top = o.y + o.w - rise + (rise > 0.0 ? rise * sqrt(max(0.0, 1.0 - sq(x / hw))) : 0.0);
  return min(hw - x, min(p.y - o.y, top - p.y));
}
`;

// Which layer and colour a part of the masonry has.  yard: wall of a courtyard; y: height above floor 0
const COAT = `
bool isBrick(int k) { return k == MAT_BRICK_RED || k == MAT_BRICK_OLD || k == MAT_BRICK_YELLOW; }
bool paintedFoot(House h) { return (h.flags & FLAG_PAINTED_FOOT) != 0u; }                  // the lowest metre of the plaster, its ornament too, is painted over in one grey, against splashes and graffiti
void coat(House h, bool trim, bool yard, float y, out int k, out vec3 tint) {
  if (yard) { float t = hashU(h.seed + 41u); k = isPlaster(h.plaster) || isBrick(h.plaster) ? MAT_PLASTER_ROUGH : h.plaster; tint = mix(h.wall, t < 0.4 ? ${colour('#c9b98c')} : t < 0.7 ? ${colour('#bdb3a2')} : ${colour('#aaa69e')}, 0.65); if (trim) tint = mix(tint, trimTint(h), 0.4); return; }
  bool low = y < h.low; k = low ? h.baseMat : h.plaster; tint = low ? h.base : h.wall;
  if (trim) { k = isPlaster(h.plaster) || isBrick(h.plaster) ? MAT_PLASTER_SMOOTH : h.plaster; tint = trimTint(h); }
  if (y < h.plinth && paintedFoot(h)) { k = MAT_PLASTER_SMOOTH; tint = ${colour('#cfcace')}; }
}
`;

const TINTED = `
void tinted(House h, int code, inout int k, inout vec3 tint) {     // k: surface
  code &= 3; if (code == ${TINT.wall}) return;
  k = code == ${TINT.base} ? h.baseMat : isPlaster(h.plaster) || isBrick(h.plaster) ? MAT_PLASTER_SMOOTH : h.plaster; tint = code == ${TINT.trim} ? trimTint(h) : code == ${TINT.base} ? h.base : h.frame;
}
`;

const VARY = (dir) => `
${dir} vec3 vP; ${dir} vec2 vWall; flat ${dir} vec4 vInfo; flat ${dir} vec3 vN; flat ${dir} float vLayer; flat ${dir} uvec4 vA, vB, vC, vD; flat ${dir} uvec4 vGrid; flat ${dir} vec2 vRun; flat ${dir} uint vEnds; flat ${dir} float vNear;`;

const PLACE = `
uniform vec3 uOrigin;                                              // centre of the region minus the origin of the view
uniform float uLayer;                                              // layer of the region in the sky visibility map
uniform highp usampler2D tBuildings; uniform int uRow;
uvec4 building(uint i, int k) { return texelFetch(tBuildings, ivec2(int(i & 255u) * 4 + k, uRow + int(i >> 8)), 0); }
`;

// ---- walls ----
export const WALL_VS = `${COMMON}${PLACE}
uniform highp usampler2D tNear;                                    // x: block of the region, y: layer; 1 = its walls have real holes now
uniform highp usampler2D tWalls;                                   // two texels for each wall (layout.js); there are no attributes
ivec2 place(uint v) { return ivec2(int(v << 16u) >> 16, int(v) >> 16); }
uvec2 pair(uint v) { return uvec2(v & 65535u, v >> 16u); }
#if !defined(DEPTH_ONLY) || defined(CUT)
${VARY('out')}
#endif
void main() {
  int wall = gl_VertexID / 6, c = gl_VertexID % 6; bool end = c == 1 || c == 2 || c == 4, up = c == 2 || c > 3;                       // start, end below, end above; start below, end above, start above
  ivec2 at = ivec2(wall % ${WALLS_WIDE} * 2, wall / ${WALLS_WIDE}), p0, p1, e; uvec4 a = texelFetch(tWalls, at, 0); p0 = place(a.x); p1 = place(a.y); e = end ? p1 : p0; uvec2 y = pair(a.z), u = pair(a.w);
  vec3 p = vec3(float(e.x) * 0.02, float(up ? y.y : y.x) * 0.01, float(e.y) * 0.02);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#if !defined(DEPTH_ONLY) || defined(CUT)
  uvec4 b = texelFetch(tWalls, at + ivec2(1, 0), 0); uvec2 house = pair(b.x), grid = pair(b.z), run = pair(b.w); vec2 to = vec2(p1 - p0);
  vA = building(house.x, 0); vB = building(house.x, 1); vC = building(house.x, 2); vD = building(house.x, 3);
  float g = float(vA.x & 65535u) * 0.01;
  vP = p; vWall = vec2(float(end ? u.y : u.x) * 0.01, p.y - g); vInfo = vec4(float(house.y) * 0.01, float(y.y) * 0.01 - g, float(y.x) * 0.01 - g, float(run.y >> 8u));
  vN = length(to) > 0.0 ? normalize(vec3(-to.y, 0.0, to.x)) : vec3(0.0, 0.0, 1.0); vLayer = uLayer; vGrid = uvec4(b.y & 0xffffffu, b.y >> 24u, grid.x & 255u, grid.x >> 8u); vRun = vec2(float(run.x) * 0.01, 0.0); vEnds = run.y & 255u;
  vNear = float(texelFetch(tNear, ivec2(int(grid.y), int(uLayer)), 0).r);
#endif
}`;

const FIELD = `
uniform highp usampler2D tCells;                                   // piece of every field of the region
struct Field { int piece, i, j, axes; float w, h, y0, rowH, rowY; vec2 f; bool moved, pair; };   // f: place in the field, 0..1; h, y0: height and foot of the field; rowH, rowY: of the storey, which is another one where a door was moved on a slope; moved: the door of this axis was
// Colour of the wall in a field and what else designed.js knows of it (TINT | LONG << 2 | PAIR << 4); the ends of a wall have that of the axis beside them
int codeOf(Field q) {
  if ((vEnds & 128u) == 0u || q.j < 0 || q.j >= int(vGrid.z)) return ${TINT.wall};
  int k = int(vGrid.x) + (int(vGrid.z) + ((vEnds & 32u) != 0u ? 2 : 0) + ((vEnds & 64u) != 0u ? 2 : 0) + q.j) * q.axes + clamp(q.i, 0, q.axes - 1); return int(texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r);
}
Field field(House h, float u, float v) {
  Field q; q.axes = int(vGrid.y); float pier = float(vGrid.w) * 0.02, a, b;
  q.w = q.axes > 0 ? (vInfo.x - 2.0 * pier) / float(q.axes) : vInfo.x; a = (u - pier) / q.w; q.i = int(floor(a));
  bool low = v < h.groundH; b = low ? v / h.groundH : (v - h.groundH) / h.floorH; q.j = low ? (v < 0.0 ? -1 : 0) : 1 + int(floor(b)); q.h = low ? h.groundH : h.floorH; q.y0 = low ? 0.0 : h.groundH + float(q.j - 1) * h.floorH;
  q.f = vec2(a - float(q.i), low ? b : fract(b)); q.piece = 0;
  if (q.axes > 0 && q.i >= 0 && q.i < q.axes && q.j >= 0 && q.j < int(vGrid.z)) { int k = int(vGrid.x) + q.j * q.axes + q.i; q.piece = int(texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r); }
  q.rowH = q.h; q.rowY = q.y0; q.moved = q.pair = false;
  if ((vEnds & 32u) != 0u && q.i >= 0 && q.i < q.axes) {            // doors and shops on a slope (lift in layout.js)
    int k = int(vGrid.x) + int(vGrid.z) * q.axes + q.i, moved = int(texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r); float y = float(moved - ${LIFT.zero}) * ${LIFT.unit.toFixed(2)}, t = (v - y) / h.groundH;
    q.moved = moved > 0;
    if (q.moved && t >= 0.0 && t < ${LIFT.tall.toFixed(2)}) { k += q.axes; q.piece = int(texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r); q.j = 0; q.y0 = y; q.h = h.groundH; q.f.y = t; }
  }
  if (q.piece > 0) {                                                // over two axes: q is then the field of both, with the number of the first
    int pair = codeOf(q) >> 4; if (pair > 0) { q.f.x = (q.f.x + float(pair - 1)) * 0.5; q.i -= pair - 1; q.w *= 2.0; q.pair = true; }
  }
  return q;
}
// Number of the shop front in this field (frontNumber in layout.js), 0: there is none.  Its two bytes stand in the last rows of the wall.
uint frontOf(Field q) {
  if ((vEnds & 64u) == 0u || q.j != 0 || q.i < 0 || q.i >= q.axes) return 0u;
  int k = int(vGrid.x) + (int(vGrid.z) + ((vEnds & 32u) != 0u ? 2 : 0)) * q.axes + q.i, l = k + q.axes; return texelFetch(tCells, ivec2(k & 1023, k >> 10), 0).r | texelFetch(tCells, ivec2(l & 1023, l >> 10), 0).r << 8u;
}
vec2 stretch(House h, Field q, vec4 info) { return vec2(q.pair ? min(${OVER_TWO[1]}, ${OVER_TWO[0]} * q.w / info.z) : clamp(q.w / info.z, ${STRETCH[0]}, ${STRETCH[1]}) * (q.j > 0 ? h.broad : 1.0), q.h / info.w); }          // stretched() in layout.js
vec2 inPiece(Field q, vec4 info, vec2 k) { return vec2((q.f.x - 0.5) * q.w / k.x, q.f.y * info.w); }                 // metres in the frame of the piece
`;

// Depth only, with the holes that the near mesh fills.
export const wallCutFs = (index) => `${COMMON}${GBUFFER_OUT}${HOUSE(index)}${PIECES}${VARY('in')}${FIELD}
void main() {
  if (vNear < 0.5) return;
  House h = house(vA, vB, vC, vD); Field q = field(h, vWall.x, vWall.y);
  if (q.piece > 0) { vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); vec2 p = inPiece(q, e, stretch(h, q, e));
    if (hole(p, o, e.x) > 0.0 || (m.y > 1.5 && hole(p, texelFetch(tOpen, ivec2(3, q.piece), 0), m.z) > 0.0)) discard; }
}`;

export const wallFs = (index, materials) => `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}${PANE}${PIECES}${RELIEF_SHADOW}${SHUTTERS}${SHUTTER_SKIN}${PROFILES_GLSL}${BANDS}${COAT}${TINTED}${VARY('in')}${FIELD}
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
void put(Surface s, vec3 N, float v, float top) {
  s.ao *= mix(0.78, 1.0, smoothstep(0.0, 1.4, v - vInfo.z)); s.sky = mix(texture(tSkyVis, vec3((vP.xz + N.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(v / max(top, 3.0)))); writeSurface(s);
}
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD);
  float u = vWall.x, v = vWall.y, top = vInfo.y; int kind = int(vInfo.w + 0.5); bool yard = kind == ${KIND.yard}, blank = kind == ${KIND.fire}, front = !yard && !blank;
  vec3 N = vN, T = vec3(N.z, 0.0, -N.x), U = vec3(0.0, 1.0, 0.0), d = normalize(vP + uOrigin), dt = vec3(dot(d, T), d.y, max(-dot(d, N), 0.02)), lt = vec3(dot(uSunDir.xyz, T), uSunDir.y, dot(uSunDir.xyz, N));
  vec2 cu = vec2(u, v), gx = dFdx(cu), gy = dFdy(cu); float pxMax = max(length(gx), length(gy)), pxMin = min(length(gx), length(gy)), px = pxMax, pxs = sqrt(max(pxMin, 0.2 * pxMax) * pxMax);
  vec2 g0 = gentle(gx, gy), g1 = gentle(gy, gx); Spot spot = Spot(vec2(vRun.x + u, v), vec2(vRun.x + u, v), g0, g1, pxs, T, U, 0.0, 0.0, 0.0); s.normal = N;
  if (kind == ${KIND.post}) { finish(s, h, M_PIPE, h.seed, spot); put(s, N, v, top); return; }
  if (blank && !ownBlankWalls(h)) { partyWall(s, h, spot, u, vInfo.x, top); put(s, N, v, top); return; }

  // ---- the piece in this field ----
  Field q = field(h, u, v); uint seed = (h.seed * 31u + uint(max(q.i, 0)) * 1009u + uint(max(q.j, 0)) * 9176u) & 65535u; if (isFront(h, q.piece)) seed = frontOf(q);       // as fieldSeed() and stand() in near_mesh.js
  vec3 nt = vec3(0.0, 0.0, 1.0); vec4 share = vec4(0.0); float height = 0.0, open = 1.0, shade = 0.0, shelter = 0.0, loose = 0.0; bool glass = false; Pane pn; int special = M_IRON, what = sells(h, q.piece) ? P_SHOP : yard && q.j > 0 && uint(q.i) == h.seed % uint(max(q.axes, 1)) ? P_STAIRS : P_ROOM; vec4 mainHole = vec4(0.0, 9.0, 0.0, 0.0); Shutter blind = Shutter(0.0, vec3(0.0)); float slatAt = -1.0; vec2 slatEdge = vec2(0.0); bool window = false;
  tenantOf(h, q.piece, seed);
  if (q.piece > 0) {
    vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); special = int(m.x) & 15; window = (int(m.x) & ${WINDOW}) != 0; mainHole = o;
    vec2 k = stretch(h, q, e), p = inPiece(q, e, k), sc = vec2(1.0 / (k.x * e.z), 1.0 / (k.y * e.w)); float rise = e.x, depth = e.y;
    if (m.y > 1.5) { vec4 o2 = texelFetch(tOpen, ivec2(3, q.piece), 0); if (abs(p.x - o2.x) < abs(p.x - o.x)) { o = o2; rise = m.z; } }
    float in0 = hole(p, o, rise); vec2 at = p; int side = 0;
#ifdef CUT
    if (vNear > 0.5 && in0 > 0.0) discard;
#endif
    if (in0 > 0.0 && window && o.w > 0.7 && px < 0.4) {            // a shutter hangs in front of the joinery
      blind = shutter(h, seed); vec2 c = p + (px < 0.3 ? dt.xy / dt.z / k * SHUTTER_AT : vec2(0.0)); float y = (c.y - o.y) / o.w - (1.0 - blind.down);
      if (blind.down > 0.0 && y > 0.0 && hole(c, o, rise) > 0.0) { slatAt = y * o.w * k.y; slatEdge = vec2(o.z * 0.5 - abs(c.x - o.x), o.y + o.w - c.y) * k; shade = lt.z > 0.0 ? smoothstep(0.02 + px, -0.02 - px * 0.2, hole(c + lt.xy / max(lt.z, 0.03) * SHUTTER_AT / k, o, rise)) : 1.0; open = 0.85; }
    }
    if (slatAt < 0.0 && in0 > 0.0 && px < 0.3) {                   // the window lies behind the wall: follow the ray to its plane or to the side of the hole
      vec2 sl = dt.xy / dt.z / k, b = p + sl * depth;
      if (hole(b, o, rise) <= 0.0) {
        float hw = o.z * 0.5, tx = sl.x > 0.0 ? (o.x + hw - p.x) / sl.x : sl.x < 0.0 ? (o.x - hw - p.x) / sl.x : 1e3, ty = sl.y > 0.0 ? (o.y + o.w - rise * 0.5 - p.y) / sl.y : sl.y < 0.0 ? (o.y - p.y) / sl.y : 1e3, t = clamp(min(tx, ty), 0.0, depth);
        side = tx < ty ? 1 : 2; nt = side == 1 ? vec3(-sign(sl.x), 0.0, 0.0) : vec3(0.0, -sign(sl.y), 0.0); height = -t; open = mix(0.75, 0.35, t / depth); at = p + sl * t;
        vec2 sp = at + lt.xy / max(lt.z, 0.03) * t / k; shade = lt.z > 0.0 && hole(sp, o, rise) > -0.02 ? 0.0 : 1.0;
      } else { at = b; vec2 sp = b + lt.xy / max(lt.z, 0.03) * depth / k; shade = lt.z > 0.0 ? smoothstep(0.02 + px, -0.02 - px * 0.2, hole(sp, o, rise)) : 1.0; }
    }
    if (side > 0) {                                                // the sides have the colour of the surround, if there is one
      vec2 e_ = side == 1 ? vec2(o.x + sign(at.x - o.x) * (o.z * 0.5 + 0.05), at.y) : vec2(at.x, at.y > o.y + 0.5 * o.w ? o.y + o.w + 0.05 : o.y - 0.03);
      share.r = step(0.5, textureLod(tFacB, vec3(e_.x / e.z + 0.5, e_.y / e.w, float(q.piece)), 1.0).a);
    } else if (slatAt < 0.0) {
      vec3 uv = vec3(at.x / e.z + 0.5, at.y / e.w, float(q.piece)); vec4 A = textureGrad(tFacA, uv, g0 * sc, g1 * sc); PACKED_NORMAL(A, textureGrad(tFacN, uv, g0 * sc, g1 * sc)) share = textureGrad(tFacB, uv, g0 * sc, g1 * sc).agbr;
      nt.xy = A.xy * 2.0 - 1.0; nt.z = sqrt(max(0.05, 1.0 - dot(nt.xy, nt.xy))); height = A.z * 2.0 - 0.5; open = pow(A.a, STEEP);
      if (in0 <= 0.0) {
        float over = textureLod(tFacA, vec3(uv.x, uv.y + 0.11, uv.z), 3.3).HEIGHT * 2.0 - 0.5, base = max(height, 0.0);     // what stands out above: rain does not reach the wall below it
        if (lt.z > 0.02 && px < 0.35) shade = reliefShadow(uv, lt.xy / lt.z * vec2(1.0 / (k.x * e.z), 1.0 / (k.y * e.w)), base, over, m.w, px);
        float far = smoothstep(0.2, 0.4, px); if (far > 0.0 && lt.z > 0.02) shade = mix(shade, saturate(3.5 * base * max(lt.y, 0.0) / max(lt.z, 0.2)), far);          // too small for single shadows: their mean, from the mean height of the relief
        over -= base;
        shelter = saturate(4.0 * over); loose = 0.6 * shelter;
      }
      if (share.b > 0.5) { glass = true; pn = Pane(vec2((at.x / e.z + 0.5) * q.w, at.y * k.y), vec2(q.w, q.h), vec2((at.x - o.x) / o.z + 0.5, (at.y - o.y) / o.w), o.zw * k, dt, px, pcg(seed), what); }
    }
  }
  float wallShare = 1.0 - saturate(dot(share, vec4(1.0))), flat_ = wallShare * step(-0.02, height);

  // ---- bands along the wall ----
  Band b = Band(vec2(0.0), 0.0, 0.0, 0.0, 0.0, 1.0); int e0 = int(vEnds & 3u), e1 = int((vEnds >> 2u) & 3u); float len = vInfo.x, pale = 0.0;
  float juts = smoothstep(JUTS.x, JUTS.y, height) * step(0.5, share.r); bool eave = abs(top - h.eave) < 0.4; float ch = eave && !blank ? h.cornice * (yard ? 0.5 : 1.0) : 0.0, co = ch * CORNICE_OUT[clamp(h.corniceKind, 0, 4)], t = v - (top - ch), last = h.groundH + max(h.levels - 1.0, 0.0) * h.floorH;
  if (t < 0.0) {
    if (front && h.rustic > 0 && h.rustic < 4 && v > (paintedFoot(h) ? h.plinth : 0.0) && v < h.low) {       // ground floor of cut stone (or plaster made to look like it)
      float rows = max(1.0, floor(q.rowH / (h.rustic == 3 ? 0.5 : 0.45) + 0.5));
      stones(b, vec2(spot.p.x, v - q.rowY), q.rowH / rows, h.rustic == 1 ? 0.0 : h.rustic == 2 ? 0.95 : 0.9, h.rustic == 3 ? 0.05 : 0.04, h.rustic == 3 ? 0.08 : 0.03, h.rustic == 3 ? 0.55 : 0.0, pxs, lt, flat_);
    }
    if (front && h.lined && (h.rustic == 4 || v > h.low)) stones(b, vec2(spot.p.x, v - q.rowY), q.rowH / floor(q.rowH / 0.36 + 0.5), 0.85, 0.03, 0.02, 0.0, pxs, lt, flat_);
    if (h.style == STYLE_PANEL && h.plaster != MAT_PLASTER_SMOOTH) {       // slabs as high as a storey and as wide as an axis; their joints are filled with a pale paste.  The other blocks got a coat of insulation and are smooth
      float slab = q.axes > 0 ? q.w : 3.2, y = min(v - q.y0, q.y0 + q.h - v), x = (0.5 - abs(fract(q.f.x * q.w / slab) - 0.5)) * slab, g = max(line(y, 0.035, q.h, pxs), line(x, 0.035, slab, pxs)); pale = g; b.shade = max(b.shade, 0.3 * g); b.shelter += 0.5 * smoothstep(0.9, 0.0, q.y0 + q.h - v);
      b.tone *= 1.0 + 0.14 * (hash12(vec2(q.i, q.j) + float(h.seed & 63u)) - 0.5);
    }
    if (front && h.quoins > 0) {
      float from = h.rustic > 0 && h.rustic < 4 ? h.low : h.plinth, to = min(last, top - ch); if (h.levels < 1.5) to = top - ch;
      if (e0 != ${END.inward} && e0 != ${END.on}) quoin(b, h.quoins, u, v, from, to, 1.0, pxs, lt); if (e1 != ${END.inward} && e1 != ${END.on}) quoin(b, h.quoins, len - u, v, from, to, -1.0, pxs, lt);
    }
    if (front && h.courses > 0) for (int c = 0; c < 2; c++) {
      int lev = int(h.levels), j = c == 0 ? q.j : q.j + 1; if (j < 1 || j >= lev || !((h.courses & 2) != 0 || (j == 1 && (h.courses & 1) != 0) || (j == lev - 1 && lev > 2 && (h.courses & 4) != 0))) continue;
      float y = v - (h.groundH + float(j - 1) * h.floorH), in_ = smoothstep(px, -px, abs(y) - COURSE_H * 0.5); b.trim = max(b.trim, in_); juts = max(juts, in_); nt = mix(nt, vec3(0.0, y > 0.0 ? 0.45 : -0.4, 0.86), in_); b.hollow *= 1.0 - in_; b.slope *= 1.0 - in_;
      b.shade = max(b.shade * (1.0 - in_), under(-y - COURSE_H * 0.3, COURSE_OUT, px, lt) * (1.0 - in_)); b.shelter = max(b.shelter, 0.8 * smoothstep(-0.7, -0.1, y) * step(y, 0.0) * (1.0 - in_)); open *= mix(roofed(-y - 0.5 * COURSE_H, COURSE_OUT, px), 1.0, in_);
    }
    if (front && eave && v > last && top - ch - last > 0.35 && h.corniceKind == 1) {         // frieze: a flat band at its foot, sunk panels above
      float y = v - last, H = top - ch - last, w = q.axes > 0 ? q.w : 3.0, x = (abs(fract((u - float(vGrid.w) * 0.02) / w) - 0.5)) * w, foot = smoothstep(px, -px, abs(y - 0.09) - 0.07);
      b.trim = max(b.trim, foot); b.shade = max(b.shade, 0.7 * under(0.02 - y, 0.05, px, lt)); vec2 e = vec2(0.5 * w - 0.22 - x, min(y - 0.28, H - 0.12 - y)); float edge = min(e.x, e.y), in_ = smoothstep(-px, px, edge);
      b.hollow = max(b.hollow, 0.35 * in_ * smoothstep(0.05 + px, 0.0, edge)); b.shade = max(b.shade, in_ * step(0.03, lt.z) * smoothstep(px, -px, H - 0.12 - y - 0.05 * lt.y / max(lt.z, 0.03))); b.trim = max(b.trim, 0.6 * (1.0 - in_));
    }
  }
  if (ch > 0.0) {
    open *= roofed(-t, co, px); float in_ = smoothstep(-px, px, t); juts = max(juts, in_); float f = saturate(t / ch), gaps = h.corniceKind == 1 && !yard ? between(f, u, pxs, ch) : 0.0; b.trim = max(b.trim * (1.0 - in_), in_); nt = mix(nt, normalize(vec3(0.0, f < BRACKET_TO ? -0.35 : f > 0.9 ? 0.4 : -0.05, 1.0)), in_);
    open = mix(open, f < BRACKET_TO ? 0.55 - 0.3 * gaps : 0.9, in_); b.hollow = mix(b.hollow, gaps, in_); b.shade = mix(max(b.shade, under(-t, co, px, lt)), f < BRACKET_TO ? step(0.02, lt.z) * smoothstep(0.0, 0.3, lt.y) * (0.6 + 0.4 * gaps) : 0.0, in_);
    b.shelter = max(b.shelter, smoothstep(-1.5, 0.0, t) * (1.0 - in_)); loose += 0.8 * smoothstep(-1.2, 0.0, t);
  }
  if (yard && (h.flags & FLAG_GALLERY) != 0u) for (int c = 0; c < 2; c++) {                  // access galleries: dark and sooty below the slabs, slabs seen from afar
    int j = q.j + c; if (j < 1 || j >= int(h.levels)) continue; float y = v - (h.groundH + float(j - 1) * h.floorH), low = smoothstep(-1.4, -0.1, y) * step(y, 0.0); b.shelter = max(b.shelter, 0.7 * low); if (vNear > 0.5) continue;
    b.shade = max(b.shade, under(-y - GALLERY_THICK, GALLERY_DEPTH, px, lt)); open *= mix(1.0, 0.45, low); b.trim = max(b.trim, smoothstep(px, -px, abs(y + GALLERY_THICK * 0.5) - GALLERY_THICK * 0.5));
  }
  float pl = yard || paintedFoot(h) ? 0.0 : h.plinth, foot = smoothstep(px, -px, v - pl) * wallShare; int k; vec3 tint;
  coat(h, max(b.trim, share.r) > 0.5, yard, v, k, tint); if (max(b.trim, share.r) <= 0.5) tinted(h, codeOf(q), k, tint);
  if (foot > 0.0) {                                                // base: rough stone with a bevel on top, windows of the cellar
    b.trim *= 1.0 - foot; b.shade *= 1.0 - foot; b.hollow *= 1.0 - foot; b.slope = mix(b.slope, vec2(0.0, 0.7 * smoothstep(0.05 + px, 0.0, pl - v) * smoothstep(0.06, 0.02, px)), foot); tint = mix(tint, mix(h.base, ${colour('#8d8780')}, 0.5) * 0.8, foot); if (foot > 0.5) k = MAT_LIMESTONE_ROUGH;
    if (pl > 0.55 && !q.moved && q.axes > 0 && q.i >= 0 && q.i < q.axes && (uint(q.i) + h.seed) % 3u != 0u && mainHole.y > 0.4 && px < 0.4) { float iron, dark = cellar((q.f.x - 0.5) * q.w, v, pl, pxs, iron); tint = mix(tint, mix(vec3(0.012), vec3(0.05), iron), dark); b.hollow = max(b.hollow, dark * 0.5); }
  }
  tint = mix(tint, ${colour('#c4beb0')}, 0.6 * pale);
  tint *= sooty(h, juts); if (share.r > 0.5 && nt.y > 0.6 && height > 0.03) tint = mix(tint, ZINC, 0.7);                                        // sheet metal and soot on top of hoods and sills
  shade = max(shade, b.shade); spot.shelter = saturate(max(shelter, b.shelter)); spot.hollow = saturate(max(b.hollow, 0.9 - open)); spot.loose = loose; open *= 1.0 - 0.5 * b.hollow;

  // ---- colours ----
  nt = normalize(vec3(nt.xy + b.slope, max(nt.z, 0.05))); s.normal = normalize(T * nt.x + U * nt.y + N * nt.z); s.ao = open; s.extra = shade;
  if (b.trim > 0.5) glass = false;
  if (slatAt >= 0.0) { s.normal = N; shutterSkin(s, h, blind, slatAt, slatEdge, frameTint(h, seed), px, U); }
  else if (glass) { s.normal = N; pane(s, h, pn, T); }
  else if (share.g > 0.5 || share.a > 0.5) finish(s, h, share.g > 0.5 ? M_FRAME : special, seed, spot);
  else {
    vec3 mean = tint * (max(b.trim, share.r) > 0.5 ? 1.0 : wallShare + share.r) ; mean = mix(mean, trimTint(h), max(b.trim, share.r) > 0.5 ? 0.0 : saturate(max(b.trim, share.r))); float cloth = window ? shutterShare(h) * SHUTTER_MEAN : 0.0; vec3 lit, shine; paneMean(h, pcg(seed), what, lit, shine); mean += mix(h.frame, shutterMean(h), cloth) * share.g + look(special, h, seed).tint * share.a + mix(lit, shutterMean(h), cloth) * share.b;
    skin(s, h, k, mean * b.tone, spot); s.glow = shine * share.b; if (kind != ${KIND.yard} && wallShare > 0.5 && height < 0.04) graffiti(s, h, cu, pxs, len);
  }
  s.extra = max(s.extra, shade); put(s, N, v, top);
}`;

// ---- near mesh ----
export const NEAR_ATTRIBS = { aPos: 0, aHM: 1, aOct: 2, aLO: 3, aUv: 4, aSeed: 5 };
export const NEAR_LAYOUT = (gl) => [
  { loc: 0, size: 3, type: gl.SHORT }, { loc: 1, size: 1, type: gl.UNSIGNED_SHORT, offset: 6, integer: true }, { loc: 2, size: 2, type: gl.BYTE, offset: 8 }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 10, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 12, normalized: true }, { loc: 5, size: 2, type: gl.UNSIGNED_SHORT, offset: 16, integer: true }];
export const nearVs = (index) => `${COMMON}${PLACE}${HOUSE(index)}${SHUTTERS}${FORGED}
#define M_SHUTTER ${MAT.shutter}
#define M_BARS ${MAT.bars}
uniform vec3 uBlock;                                               // middle of the block relative to the middle of the region, height of its zero level
in vec3 aPos; in uint aHM; in vec2 aOct; in uvec2 aLO; in vec2 aUv; in uvec2 aSeed;
out vec3 vP; out vec3 vNrm; out vec3 vBar; out vec2 vUv; flat out uvec4 vA, vB, vC, vD; flat out ivec3 vWhat; flat out uint vSeed; out float vOpen; out float vAlong; flat out float vLayer;
void main() {
  vec3 p = aPos * ${NEAR_UNIT} + uBlock; uint b = aHM & 4095u;
  if (int(aHM >> 12u) == M_SHUTTER) {                              // the lower edge hangs as high as this window has it; without a shutter the sheet has no area
#ifdef DEPTH_ONLY
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return;                // its shadow would only fall on the window behind it
#endif
    p.y += (1.0 - aUv.y) * aUv.x * SHUTTER_TALLEST * (1.0 - shutter(house(building(b, 0), building(b, 1), building(b, 2), building(b, 3)), aSeed.x).down);
  }
  gl_Position = vVP * vec4(p + uOrigin, 1.0); vWhat = ivec3(int(aHM >> 12u), int(aLO.x), 0); vOpen = float(aLO.y) / 255.0;
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vBar = vec3(dot(p.xz, vec2(abs(n.z), n.x * sign(n.z + 1e-4) * -1.0)), vOpen, aUv.x * 255.0);          // the same number on both sides of a panel
  if (int(aHM >> 12u) == M_BARS) vBar.z = float(forged(int(vBar.z + 0.5), house(building(b, 0), building(b, 1), building(b, 2), building(b, 3))));
#ifndef DEPTH_ONLY
  vA = building(b, 0); vB = building(b, 1); vC = building(b, 2); vD = building(b, 3); vP = p; vSeed = aSeed.x; vAlong = float(aSeed.y) * 0.01; vLayer = uLayer; vNrm = n; vUv = aUv;
#endif
}`;
export const NEAR_DEPTH_FS = `${RAILINGS_GLSL}
in vec3 vBar; flat in ivec3 vWhat;
void main() { if (vWhat.x == 9 && railing(vBar.xy, int(vBar.z + 0.5), fwidth(vBar.x)) < 0.4) discard; }`;
export const nearFs = (index, materials) => `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}${PANE}${PIECES}${PROFILES_GLSL}${BANDS}${COAT}${RAILINGS_GLSL}${SHUTTERS}${SHUTTER_SKIN}
#define M_YARD ${MAT.yard}
#define M_BASE ${MAT.base}
#define M_SHUTTER ${MAT.shutter}
in vec3 vP; in vec3 vNrm; in vec3 vBar; in vec2 vUv; flat in uvec4 vA, vB, vC, vD; flat in ivec3 vWhat; flat in uint vSeed; in float vOpen; in float vAlong; flat in float vLayer;
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD); int m = vWhat.x, piece = vWhat.y; tenantOf(h, piece, vSeed); vec3 n = normalize(vNrm), rel = vP + uOrigin; float px = max(fwidth(vP.y), length(fwidth(vP.xz))), y = vP.y - float(vA.x & 65535u) * 0.01;
  if (m == M_BARS && railing(vBar.xy, int(vBar.z + 0.5), px) < ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))) discard;            // half covered pixels: the temporal filter averages them
  vec3 f = abs(n.y) > 0.98 ? vec3(0.0, 0.0, 1.0) : normalize(vec3(n.x, 0.0, n.z)), T = vec3(f.z, 0.0, -f.x); vec2 p = vec2(vAlong, y);
  if (m == M_SHUTTER) {
    Shutter r = shutter(h, vSeed); float high = r.down * vUv.x * SHUTTER_TALLEST; s.normal = n; s.ao = 0.85;
    shutterSkin(s, h, r, vUv.y * high, vec2((0.5 - abs(vOpen - 0.5)) * texelFetch(tOpen, ivec2(0, piece), 0).z, (1.0 - vUv.y) * high), frameTint(h, vSeed), px, vec3(0.0, 1.0, 0.0));
  }
  else if (m == M_GLASS) {
    vec4 o = texelFetch(tOpen, ivec2(0, piece), 0), e = texelFetch(tOpen, ivec2(1, piece), 0); vec3 d = normalize(rel); vec2 at = vec2((vUv.x - 0.5) * e.z, vUv.y * e.w); s.normal = f;
    pane(s, h, Pane(vUv * e.zw, e.zw, vec2((at.x - o.x) / o.z + 0.5, (at.y - o.y) / o.w), o.zw, vec3(dot(d, T), d.y, max(-dot(d, f), 0.02)), px, pcg(vSeed), sells(h, piece) ? P_SHOP : P_ROOM), T);
  } else {
    s.normal = n; s.ao = m == M_BARS ? 0.9 : pow(vOpen, STEEP); bool lying = abs(n.y) > 0.7; vec3 R = lying ? vec3(1.0, 0.0, 0.0) : T; vec2 tex = lying ? vec2(vP.x, -vP.z) : p, dx = dFdx(tex), dy = dFdy(tex); Spot w = Spot(p, tex, gentle(dx, dy), gentle(dy, dx), px, R, normalize(cross(n, R)), 0.5 * (1.0 - vOpen) + 0.5 * smoothstep(-0.3, -0.8, n.y), 0.9 * (1.0 - vOpen) + 0.35 * smoothstep(0.5, 0.9, n.y), 0.0);
    if (piece > 0 && m != M_BARS) { vec2 r = texture(NORMALS, vec3(vUv, float(piece))).xy * 2.0 - 1.0; if (dot(n, f) > 0.9) { s.normal = normalize(n + (T * r.x + vec3(0.0, r.y, 0.0)) * 0.9); } }
    bool yard = m == M_YARD; if (m == M_WALL || m == M_TRIM || m == M_CORNICE || yard || m == M_STONE || m == M_BASE) {
      int k; vec3 tint; coat(h, m == M_TRIM || m == M_CORNICE, yard, y, k, tint); if (m == M_STONE) { Look l = look(m, h, vSeed); k = l.k; tint = l.tint; }
      if (m == M_BASE) { k = h.baseMat; tint = h.base; }
      if (m == M_TRIM || m == M_CORNICE) tint *= sooty(h, piece > 0 ? smoothstep(JUTS.x, JUTS.y, textureLod(tFacA, vec3(vUv, float(piece)), 1.0).HEIGHT * 2.0 - 0.5) : 1.0);
      if ((m == M_TRIM || m == M_CORNICE) && n.y > 0.75) tint = mix(tint, ZINC, 0.7);                                       // sheet metal on what lies in the rain
      if (m == M_CORNICE) { float gaps = between(vUv.y, vAlong, px, h.cornice); w.hollow = max(w.hollow, gaps); s.ao *= 1.0 - 0.6 * gaps; s.extra = 0.8 * gaps; }
      skin(s, h, k, tint, w);
    } else finish(s, h, m, vSeed, w);
    if (m == M_BARS && int(vBar.z + 0.5) == ${RAILING_KINDS.indexOf('glass')} && abs(vBar.y - 0.5) < 0.44) { s.albedo = vec3(0.020, 0.028, 0.026); s.normal = n; s.rough = 0.06; s.metal = 0.0; s.model = MODEL_GLASS; }          // parapets of glass mirror the sky
  }
  s.sky = mix(texture(tSkyVis, vec3((vP.xz + f.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(y / max(h.eave, 3.0))));
  writeSurface(s);
}`;
