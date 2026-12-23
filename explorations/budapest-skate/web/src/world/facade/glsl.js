// Shaders of the facades.  The wall shader draws every wall of the detailed city; the near shader draws the real geometry close to the camera.
// Both take colours and surfaces from the same functions (surfaces.js, rooms.js, bands.js), so the change from one to the other is hard to see.
import { COMMON, GBUFFER_OUT } from '../../core/glsl.js';
import { PROFILES_GLSL } from './profiles.js';
import { RAILINGS_GLSL } from './railings.js';
import { END, KIND, STRETCH } from './layout.js';
import { NEAR_UNIT } from './near_mesh.js';
import { HOUSE, colour, surfaces } from './surfaces.js';
import { PANE } from './rooms.js';
import { BANDS } from './bands.js';

// ---- pieces ----
const PIECES = `
uniform highp sampler2DArray tFacA, tFacB;                         // normal right and up, height, openness | shares of trim, frame, glass, special
uniform highp sampler2D tOpen;                                     // row = piece: [middle, sill, width, height] of the hole, [rise, depth, cell width, cell height], [special material, holes, 0, 0], second hole
float hole(vec2 p, vec4 o, float rise) {                           // distance in metres to the edge of the hole, positive inside
  float x = abs(p.x - o.x), hw = o.z * 0.5, top = o.y + o.w - rise + (rise > 0.0 ? rise * sqrt(max(0.0, 1.0 - sq(x / hw))) : 0.0);
  return min(hw - x, min(p.y - o.y, top - p.y));
}
`;

// Which layer and colour a part of the masonry has.  yard: wall of a courtyard; y: height above floor 0
const COAT = `
bool isBrick(int k) { return k == MAT_BRICK_RED || k == MAT_BRICK_OLD || k == MAT_BRICK_YELLOW; }
void coat(House h, bool trim, bool yard, float y, out int k, out vec3 tint) {
  if (yard) { float t = hashU(h.seed + 41u); k = isPlaster(h.plaster) || isBrick(h.plaster) ? MAT_PLASTER_ROUGH : h.plaster; tint = mix(h.wall, t < 0.4 ? ${colour('#c9b98c')} : t < 0.7 ? ${colour('#bdb3a2')} : ${colour('#aaa69e')}, 0.65); if (trim) tint = mix(tint, trimTint(h), 0.4); return; }
  bool low = y < h.low; k = low ? h.baseMat : h.plaster; tint = low ? h.base : h.wall;
  if (trim) { k = isPlaster(h.plaster) || isBrick(h.plaster) ? MAT_PLASTER_SMOOTH : h.plaster; tint = trimTint(h); }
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
export const WALL_ATTRIBS = { aPos: 0, aYB: 1, aUL: 2, aN: 3, aTB: 4, aField: 5, aGrid: 6, aRun: 7 };
export const WALL_LAYOUT = (gl) => [
  { loc: 0, size: 2, type: gl.SHORT }, { loc: 1, size: 2, type: gl.UNSIGNED_SHORT, offset: 4, integer: true }, { loc: 2, size: 2, type: gl.UNSIGNED_SHORT, offset: 8 }, { loc: 3, size: 4, type: gl.BYTE, offset: 12, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 16, integer: true }, { loc: 5, size: 1, type: gl.UNSIGNED_INT, offset: 20, integer: true }, { loc: 6, size: 2, type: gl.UNSIGNED_SHORT, offset: 24, integer: true }, { loc: 7, size: 2, type: gl.UNSIGNED_SHORT, offset: 28, integer: true }];

export const WALL_VS = `${COMMON}${PLACE}
uniform highp usampler2D tNear;                                    // x: block of the region, y: layer; 1 = its walls have real holes now
in vec2 aPos; in uvec2 aYB; in vec2 aUL; in ivec4 aN; in uvec2 aTB; in uint aField; in uvec2 aGrid; in uvec2 aRun;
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
  vN = normalize(vec3(float(aN.x), 0.0, float(aN.y))); vLayer = uLayer; vGrid = uvec4(aField & 0xffffffu, aField >> 24u, aGrid.x & 255u, aGrid.x >> 8u); vRun = vec2(float(aRun.x) * 0.01, 0.0); vEnds = aRun.y & 255u;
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
export const wallCutFs = (index) => `${COMMON}${GBUFFER_OUT}${HOUSE(index)}${PIECES}${VARY('in')}${FIELD}
void main() {
  if (vNear < 0.5) return;
  House h = house(vA, vB, vC, vD); Field q = field(h, vWall.x, vWall.y);
  if (q.piece > 0) { vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); vec2 p = inPiece(q, e, stretch(q, e));
    if (hole(p, o, e.x) > 0.0 || (m.y > 1.5 && hole(p, texelFetch(tOpen, ivec2(3, q.piece), 0), m.z) > 0.0)) discard; }
}`;

export const wallFs = (index, materials) => `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}${PANE}${PIECES}${PROFILES_GLSL}${BANDS}${COAT}${VARY('in')}${FIELD}
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
void put(Surface s, vec3 N, float v, float top) {
  s.ao *= mix(0.78, 1.0, smoothstep(0.0, 1.4, v - vInfo.z)); s.sky = mix(texture(tSkyVis, vec3((vP.xz + N.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(v / max(top, 3.0)))); writeSurface(s);
}
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD);
  float u = vWall.x, v = vWall.y, top = vInfo.y; int kind = int(vInfo.w + 0.5); bool yard = kind == ${KIND.yard};
  vec3 N = vN, T = vec3(N.z, 0.0, -N.x), U = vec3(0.0, 1.0, 0.0), d = normalize(vP + uOrigin), dt = vec3(dot(d, T), d.y, max(-dot(d, N), 0.02)), lt = vec3(dot(uSunDir.xyz, T), uSunDir.y, dot(uSunDir.xyz, N));
  vec2 cu = vec2(u, v), gx = dFdx(cu), gy = dFdy(cu); float pxMax = max(length(gx), length(gy)), pxMin = min(length(gx), length(gy)), px = pxMax, pxs = sqrt(max(pxMin, 0.2 * pxMax) * pxMax);
  vec2 g0 = gentle(gx, gy), g1 = gentle(gy, gx); Spot spot = Spot(vec2(vRun.x + u, v), vec2(vRun.x + u, v), g0, g1, pxs, T, U, 0.0, 0.0, 0.0); s.normal = N;
  if (kind == ${KIND.fire}) { partyWall(s, h, spot, u, vInfo.x, top); put(s, N, v, top); return; }

  // ---- the piece in this field ----
  Field q = field(h, u, v); uint seed = (h.seed * 31u + uint(max(q.i, 0)) * 1009u + uint(max(q.j, 0)) * 9176u) & 65535u;
  vec3 nt = vec3(0.0, 0.0, 1.0); vec4 share = vec4(0.0); float height = 0.0, open = 1.0, shade = 0.0, shelter = 0.0, loose = 0.0; bool glass = false; Pane pn; int special = M_IRON, what = q.j == 0 && kind == ${KIND.street} && (h.flags & FLAG_SHOPS) != 0u ? P_SHOP : yard && q.j > 0 && uint(q.i) == h.seed % uint(max(q.axes, 1)) ? P_STAIRS : P_ROOM; vec4 mainHole = vec4(0.0, 9.0, 0.0, 0.0);
  if (q.piece > 0) {
    vec4 o = texelFetch(tOpen, ivec2(0, q.piece), 0), e = texelFetch(tOpen, ivec2(1, q.piece), 0), m = texelFetch(tOpen, ivec2(2, q.piece), 0); special = int(m.x); mainHole = o;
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
      vec3 uv = vec3(at.x / e.z + 0.5, at.y / e.w, float(q.piece)); vec4 A = textureGrad(tFacA, uv, g0 * sc, g1 * sc); share = textureGrad(tFacB, uv, g0 * sc, g1 * sc);
      nt.xy = A.xy * 2.0 - 1.0; nt.z = sqrt(max(0.05, 1.0 - dot(nt.xy, nt.xy))); height = A.z * 2.0 - 0.5; open = A.a;
      if (in0 <= 0.0) {
        if (lt.z > 0.02 && px < 0.35) {                            // shadows of ledges and balconies, a few steps through the relief towards the sun
          vec2 st = lt.xy / lt.z * vec2(1.0 / (k.x * e.z), 1.0 / (k.y * e.w));
          for (int i = 0; i < 4; i++) { float up = float[](0.07, 0.22, 0.5, 0.95)[i]; if (up <= height) continue; vec2 z = uv.xy + st * (up - max(height, 0.0)); if (abs(z.x - 0.5) > 0.5 || z.y > 1.0) break; shade = max(shade, smoothstep(up - 0.08, up + 0.03, textureLod(tFacA, vec3(z, uv.z), log2(max(px * 85.0, 1.0))).z * 2.0 - 0.5)); }
        }
        float far = smoothstep(0.2, 0.4, px); if (far > 0.0 && lt.z > 0.02) shade = mix(shade, saturate(3.5 * max(height, 0.0) * max(lt.y, 0.0) / max(lt.z, 0.2)), far);          // too small for single shadows: their mean, from the mean height of the relief
        float over = textureLod(tFacA, vec3(uv.x, uv.y + 0.11, uv.z), 3.3).z * 2.0 - 0.5 - max(height, 0.0);     // what stands out above: rain does not reach the wall below it
        shelter = saturate(4.0 * over); loose = 0.6 * shelter;
      }
      if (share.b > 0.5) { glass = true; pn = Pane(vec2((at.x / e.z + 0.5) * q.w, at.y * k.y), vec2(q.w, q.h), vec2((at.x - o.x) / o.z + 0.5, (at.y - o.y) / o.w), o.zw * k, dt, px, pcg(seed), what); }
    }
  }
  float wallShare = 1.0 - saturate(dot(share, vec4(1.0))), flat_ = wallShare * step(-0.02, height);

  // ---- bands along the wall ----
  Band b = Band(vec2(0.0), 0.0, 0.0, 0.0, 0.0, 1.0); int e0 = int(vEnds & 3u), e1 = int((vEnds >> 2u) & 3u); float len = vInfo.x;
  bool eave = abs(top - h.eave) < 0.4; float ch = eave ? h.cornice * (yard ? 0.5 : 1.0) : 0.0, co = ch * CORNICE_OUT[clamp(h.corniceKind, 0, 4)], t = v - (top - ch), last = h.groundH + max(h.levels - 1.0, 0.0) * h.floorH;
  if (t < 0.0) {
    if (!yard && h.rustic > 0 && h.rustic < 4 && v > 0.0 && v < h.low) {       // ground floor of cut stone (or plaster made to look like it)
      float rows = max(1.0, floor(q.h / (h.rustic == 3 ? 0.5 : 0.45) + 0.5));
      stones(b, vec2(spot.p.x, v - q.y0), q.h / rows, h.rustic == 1 ? 0.0 : h.rustic == 2 ? 0.95 : 0.9, h.rustic == 3 ? 0.05 : 0.04, h.rustic == 3 ? 0.08 : 0.03, h.rustic == 3 ? 0.55 : 0.0, pxs, lt, flat_);
    }
    if (!yard && h.rustic == 4) stones(b, vec2(spot.p.x, v - q.y0), q.h / floor(q.h / 0.36 + 0.5), 0.85, 0.02, 0.015, 0.0, pxs, lt, flat_);
    if (h.style == STYLE_PANEL) {                                  // slabs as high as a storey and as wide as an axis, with open joints
      float y = min(v - q.y0, q.y0 + q.h - v), x = min(q.f.x, 1.0 - q.f.x) * q.w, g = max(line(y, 0.035, q.h, pxs), line(x, 0.035, q.w, pxs)); b.hollow = max(b.hollow, 0.8 * g); b.shade = max(b.shade, 0.5 * g); b.shelter += 0.5 * smoothstep(0.9, 0.0, q.y0 + q.h - v);
      b.tone *= 1.0 + 0.14 * (hash12(vec2(q.i, q.j) + float(h.seed & 63u)) - 0.5);
    }
    if (!yard && h.quoins > 0) {
      float from = h.rustic > 0 && h.rustic < 4 ? h.low : h.plinth, to = min(last, top - ch); if (h.levels < 1.5) to = top - ch;
      if (e0 != ${END.inward} && e0 != ${END.on}) quoin(b, h.quoins, u, v, from, to, 1.0, pxs, lt); if (e1 != ${END.inward} && e1 != ${END.on}) quoin(b, h.quoins, len - u, v, from, to, -1.0, pxs, lt);
    }
    if (!yard && h.courses > 0) for (int c = 0; c < 2; c++) {
      int lev = int(h.levels), j = c == 0 ? q.j : q.j + 1; if (j < 1 || j >= lev || !((h.courses & 2) != 0 || (j == 1 && (h.courses & 1) != 0) || (j == lev - 1 && lev > 2 && (h.courses & 4) != 0))) continue;
      float y = v - (h.groundH + float(j - 1) * h.floorH), in_ = smoothstep(px, -px, abs(y) - COURSE_H * 0.5); b.trim = max(b.trim, in_); nt = mix(nt, vec3(0.0, y > 0.0 ? 0.45 : -0.4, 0.86), in_); b.hollow *= 1.0 - in_; b.slope *= 1.0 - in_;
      b.shade = max(b.shade * (1.0 - in_), under(-y - COURSE_H * 0.3, COURSE_OUT, px, lt) * (1.0 - in_)); b.shelter = max(b.shelter, 0.8 * smoothstep(-0.7, -0.1, y) * step(y, 0.0) * (1.0 - in_));
    }
    if (!yard && eave && v > last && top - ch - last > 0.35 && h.corniceKind == 1) {         // frieze: a flat band at its foot, sunk panels above
      float y = v - last, H = top - ch - last, w = q.axes > 0 ? q.w : 3.0, x = (abs(fract((u - float(vGrid.w) * 0.02) / w) - 0.5)) * w, foot = smoothstep(px, -px, abs(y - 0.09) - 0.07);
      b.trim = max(b.trim, foot); b.shade = max(b.shade, 0.7 * under(0.02 - y, 0.05, px, lt)); vec2 e = vec2(0.5 * w - 0.22 - x, min(y - 0.28, H - 0.12 - y)); float edge = min(e.x, e.y), in_ = smoothstep(-px, px, edge);
      b.hollow = max(b.hollow, 0.35 * in_ * smoothstep(0.05 + px, 0.0, edge)); b.shade = max(b.shade, in_ * step(0.03, lt.z) * smoothstep(px, -px, H - 0.12 - y - 0.05 * lt.y / max(lt.z, 0.03))); b.trim = max(b.trim, 0.6 * (1.0 - in_));
    }
  }
  if (ch > 0.0) {
    float in_ = smoothstep(-px, px, t), f = saturate(t / ch), gaps = h.corniceKind == 1 && !yard ? between(f, u, pxs, ch) : 0.0; b.trim = max(b.trim * (1.0 - in_), in_); nt = mix(nt, normalize(vec3(0.0, f < BRACKET_TO ? -0.35 : f > 0.9 ? 0.4 : -0.05, 1.0)), in_);
    open = mix(open, f < BRACKET_TO ? 0.55 - 0.3 * gaps : 0.9, in_); b.hollow = mix(b.hollow, gaps, in_); b.shade = mix(max(b.shade, under(-t, co, px, lt)), f < BRACKET_TO ? step(0.02, lt.z) * smoothstep(0.0, 0.3, lt.y) * (0.6 + 0.4 * gaps) : 0.0, in_);
    b.shelter = max(b.shelter, smoothstep(-1.5, 0.0, t) * (1.0 - in_)); loose += 0.8 * smoothstep(-1.2, 0.0, t);
  }
  if (yard && (h.flags & FLAG_GALLERY) != 0u) for (int c = 0; c < 2; c++) {                  // access galleries: dark and sooty below the slabs, slabs seen from afar
    int j = q.j + c; if (j < 1 || j >= int(h.levels)) continue; float y = v - (h.groundH + float(j - 1) * h.floorH), low = smoothstep(-1.4, -0.1, y) * step(y, 0.0); b.shelter = max(b.shelter, 0.7 * low); if (vNear > 0.5) continue;
    b.shade = max(b.shade, under(-y - GALLERY_THICK, GALLERY_DEPTH, px, lt)); open *= mix(1.0, 0.45, low); b.trim = max(b.trim, smoothstep(px, -px, abs(y + GALLERY_THICK * 0.5) - GALLERY_THICK * 0.5));
  }
  float pl = yard ? 0.0 : h.plinth, foot = smoothstep(px, -px, v - pl) * wallShare; int k; vec3 tint;
  coat(h, max(b.trim, share.r) > 0.5, yard, v, k, tint);
  if (foot > 0.0) {                                                // base: rough stone with a bevel on top, windows of the cellar
    b.trim *= 1.0 - foot; b.shade *= 1.0 - foot; b.hollow *= 1.0 - foot; b.slope = mix(b.slope, vec2(0.0, 0.7 * smoothstep(0.05 + px, 0.0, pl - v) * smoothstep(0.06, 0.02, px)), foot); tint = mix(tint, mix(h.base, ${colour('#8d8780')}, 0.5) * 0.8, foot); if (foot > 0.5) k = MAT_LIMESTONE_ROUGH;
    if (pl > 0.55 && q.axes > 0 && q.i >= 0 && q.i < q.axes && (uint(q.i) + h.seed) % 3u != 0u && mainHole.y > 0.4 && px < 0.4) { float iron, dark = cellar((q.f.x - 0.5) * q.w, v, pl, pxs, iron); tint = mix(tint, mix(vec3(0.012), vec3(0.05), iron), dark); b.hollow = max(b.hollow, dark * 0.5); }
  }
  shade = max(shade, b.shade); spot.shelter = saturate(max(shelter, b.shelter)); spot.hollow = saturate(max(b.hollow, 0.9 - open)); spot.loose = loose; open *= 1.0 - 0.5 * b.hollow;

  // ---- colours ----
  nt = normalize(vec3(nt.xy + b.slope, max(nt.z, 0.05))); s.normal = normalize(T * nt.x + U * nt.y + N * nt.z); s.ao = open; s.extra = shade;
  if (b.trim > 0.5) glass = false;
  if (glass) { s.normal = N; pane(s, h, pn, T); }
  else if (share.g > 0.5 || share.a > 0.5) finish(s, h, share.g > 0.5 ? M_FRAME : special, seed, spot);
  else {
    vec3 mean = tint * (max(b.trim, share.r) > 0.5 ? 1.0 : wallShare + share.r) ; mean = mix(mean, trimTint(h), max(b.trim, share.r) > 0.5 ? 0.0 : saturate(max(b.trim, share.r))); mean += h.frame * share.g + look(special, h, seed).tint * share.a + vec3(paneMean(h, what)) * share.b;
    skin(s, h, k, mean * b.tone, spot); if (share.b > 0.02 && uNight.z > 0.0) s.glow = lampIn(h, pcg(seed), what) * 0.45 * share.b; if (kind != ${KIND.yard} && wallShare > 0.5 && height < 0.04) graffiti(s, h, cu, pxs, len);
  }
  s.extra = max(s.extra, shade); put(s, N, v, top);
}`;

// ---- near mesh ----
export const NEAR_ATTRIBS = { aPos: 0, aHM: 1, aOct: 2, aLO: 3, aUv: 4, aSeed: 5 };
export const NEAR_LAYOUT = (gl) => [
  { loc: 0, size: 3, type: gl.SHORT }, { loc: 1, size: 1, type: gl.UNSIGNED_SHORT, offset: 6, integer: true }, { loc: 2, size: 2, type: gl.BYTE, offset: 8 }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 10, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 12, normalized: true }, { loc: 5, size: 2, type: gl.UNSIGNED_SHORT, offset: 16, integer: true }];
export const NEAR_VS = `${COMMON}${PLACE}
uniform vec3 uBlock;                                               // middle of the block relative to the middle of the region, height of its zero level
in vec3 aPos; in uint aHM; in vec2 aOct; in uvec2 aLO; in vec2 aUv; in uvec2 aSeed;
out vec3 vP; out vec3 vNrm; out vec3 vBar; out vec2 vUv; flat out uvec4 vA, vB, vC, vD; flat out ivec3 vWhat; flat out uint vSeed; out float vOpen; out float vAlong; flat out float vLayer;
void main() {
  vec3 p = aPos * ${NEAR_UNIT} + uBlock; gl_Position = vVP * vec4(p + uOrigin, 1.0); vWhat = ivec3(int(aHM >> 12u), int(aLO.x), 0); vOpen = float(aLO.y) / 255.0;
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vBar = vec3(dot(p.xz, vec2(abs(n.z), n.x * sign(n.z + 1e-4) * -1.0)), vOpen, aUv.x * 255.0);          // the same number on both sides of a panel
#ifndef DEPTH_ONLY
  uint b = aHM & 4095u; vA = building(b, 0); vB = building(b, 1); vC = building(b, 2); vD = building(b, 3); vP = p; vSeed = aSeed.x; vAlong = float(aSeed.y) * 0.01; vLayer = uLayer; vNrm = n; vUv = aUv;
#endif
}`;
export const NEAR_DEPTH_FS = `${RAILINGS_GLSL}
in vec3 vBar; flat in ivec3 vWhat;
void main() { if (vWhat.x == 9 && railing(vBar.xy, int(vBar.z + 0.5), fwidth(vBar.x)) < 0.4) discard; }`;
export const nearFs = (index, materials) => `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}${PANE}${PIECES}${PROFILES_GLSL}${BANDS}${COAT}${RAILINGS_GLSL}
#define M_YARD 12
in vec3 vP; in vec3 vNrm; in vec3 vBar; in vec2 vUv; flat in uvec4 vA, vB, vC, vD; flat in ivec3 vWhat; flat in uint vSeed; in float vOpen; in float vAlong; flat in float vLayer;
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis;
void main() {
  Surface s = surface(); House h = house(vA, vB, vC, vD); int m = vWhat.x, piece = vWhat.y; vec3 n = normalize(vNrm), rel = vP + uOrigin; float px = max(fwidth(vP.y), length(fwidth(vP.xz))), y = vP.y - float(vA.x & 65535u) * 0.01;
  if (m == M_BARS && railing(vBar.xy, int(vBar.z + 0.5), px) < ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))) discard;            // half covered pixels: the temporal filter averages them
  vec3 f = abs(n.y) > 0.98 ? vec3(0.0, 0.0, 1.0) : normalize(vec3(n.x, 0.0, n.z)), T = vec3(f.z, 0.0, -f.x); vec2 p = vec2(vAlong, y);
  if (m == M_GLASS) {
    vec4 o = texelFetch(tOpen, ivec2(0, piece), 0), e = texelFetch(tOpen, ivec2(1, piece), 0); vec3 d = normalize(rel); vec2 at = vec2((vUv.x - 0.5) * e.z, vUv.y * e.w); s.normal = f;
    pane(s, h, Pane(vUv * e.zw, e.zw, vec2((at.x - o.x) / o.z + 0.5, (at.y - o.y) / o.w), o.zw, vec3(dot(d, T), d.y, max(-dot(d, f), 0.02)), px, pcg(vSeed), y < h.groundH && (h.flags & FLAG_SHOPS) != 0u ? P_SHOP : P_ROOM), T);
  } else {
    s.normal = n; s.ao = m == M_BARS ? 0.9 : vOpen; bool lying = abs(n.y) > 0.7; vec3 R = lying ? vec3(1.0, 0.0, 0.0) : T; vec2 tex = lying ? vec2(vP.x, -vP.z) : p, dx = dFdx(tex), dy = dFdy(tex); Spot w = Spot(p, tex, gentle(dx, dy), gentle(dy, dx), px, R, normalize(cross(n, R)), 0.5 * (1.0 - vOpen) + 0.5 * smoothstep(-0.3, -0.8, n.y), 0.9 * (1.0 - vOpen) + 0.35 * smoothstep(0.5, 0.9, n.y), 0.0);
    if (piece > 0) { vec4 a = texture(tFacA, vec3(vUv, float(piece))); if (dot(n, f) > 0.9) { vec2 r = a.xy * 2.0 - 1.0; s.normal = normalize(n + (T * r.x + vec3(0.0, r.y, 0.0)) * 0.9); } }
    bool yard = m == M_YARD; if (m == M_WALL || m == M_TRIM || m == M_CORNICE || yard || m == M_STONE) {
      int k; vec3 tint; coat(h, m == M_TRIM || m == M_CORNICE, yard, y, k, tint); if (m == M_STONE) { Look l = look(m, h, vSeed); k = l.k; tint = l.tint; }
      if (m == M_CORNICE) { float gaps = between(vUv.y, vAlong, px, h.cornice); w.hollow = max(w.hollow, gaps); s.ao *= 1.0 - 0.6 * gaps; s.extra = 0.8 * gaps; }
      skin(s, h, k, tint, w);
    } else finish(s, h, m, vSeed, w);
  }
  s.sky = mix(texture(tSkyVis, vec3((vP.xz + f.xz * 3.0) / 1024.0 + 0.5, vLayer)).r, 1.0, smoothstep(0.0, 1.0, saturate(y / max(h.eave, 3.0))));
  writeSurface(s);
}`;
