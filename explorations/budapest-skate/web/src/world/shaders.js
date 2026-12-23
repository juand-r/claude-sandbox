// Shared parts of the surface shaders, and the roofs (walls: facade/glsl.js, ground: ground.js).  Each has a full version and one that only writes depth.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { colour, surfaces } from './facade/surfaces.js';

export const UNITS = '#define XY 0.02\n#define CM 0.01\n';

// Position of a corner: region-local metres, and relative to the origin of the view.
export const PLACE = `${UNITS}
uniform vec3 uOrigin;                                              // centre of the region minus the origin of the view
uniform float uLayer;                                              // layer of the region in the sky visibility map
`;
export const SKYVIS = `
uniform highp sampler2DArray tSkyVis;
float skyVis(vec2 local) { return texture(tSkyVis, vec3(local / 1024.0 + 0.5, vLayer)).r; }
`;

export const TABLE = `
uniform highp usampler2D tBuildings; uniform int uRow;
uvec4 building(uint i, int k) { return texelFetch(tBuildings, ivec2(int(i & 255u) * 4 + k, uRow + int(i >> 8)), 0); }
`;

export const DEPTH_FS = 'void main() {}';

// ---- roofs ----
// 16 bytes for each corner: x, z (i16, 2 cm) | y (cm), house (u16) | normal (i8 x, z), kind, material (u8) | highest and lowest point of the face (u16, cm)
export const ROOF_STRIDE = 16;
export const ROOF_ATTRIBS = { aPos: 0, aYB: 1, aN: 2, aK: 3, aEnds: 4 };
export const ROOF_LAYOUT = (gl) => [
  { loc: 0, size: 2, type: gl.SHORT }, { loc: 1, size: 2, type: gl.UNSIGNED_SHORT, offset: 4, integer: true }, { loc: 2, size: 2, type: gl.BYTE, offset: 8 }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 10, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 12, integer: true }];

// Roof corners of a region file (rv of pipeline/pack_buildings.py, 6 numbers each) with the height of the ridge and of the eave of their face added.
export function roofMesh(rv) {
  const n = rv.length / 6, src = new Uint16Array(rv.buffer, rv.byteOffset, rv.length), out = new Uint16Array(n * 8), faces = new Map(), key = (o) => (src[o + 4] * 65536 + src[o + 3]) * 8 + (src[o + 5] & 7);     // house, normal, kind
  for (let i = 0; i < n; i++) { const o = i * 6, k = key(o), y = src[o + 2], f = faces.get(k); if (!f) faces.set(k, [y, y]); else { f[0] = Math.max(f[0], y); f[1] = Math.min(f[1], y); } }
  for (let i = 0; i < n; i++) { const o = i * 6, q = i * 8; for (let c = 0; c < 6; c++) out[q + c] = src[o + c]; [out[q + 6], out[q + 7]] = faces.get(key(o)); }
  return out.buffer;
}

export const ROOF_VS = `${COMMON}${PLACE}${TABLE}
in vec2 aPos; in uvec2 aYB; in vec2 aN; in uvec2 aK; in uvec2 aEnds;
#ifndef DEPTH_ONLY
out vec3 vP; out vec2 vEnds; flat out vec3 vN; flat out float vLayer; flat out uvec2 vK; flat out uvec4 vA, vB, vC, vD;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, float(aYB.x) * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = aN / 127.0; vN = normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y)); vLayer = uLayer; vK = aK; vEnds = vec2(float(aEnds.x) - float(aYB.x), float(aYB.x) - float(aEnds.y)) * CM;
  vA = building(aYB.y, 0); vB = building(aYB.y, 1); vC = building(aYB.y, 2); vD = building(aYB.y, 3);
#endif
}`;

// Layer of the surfaces for each roof covering (index.roofMats): [usual one, second one, share of the second one]
const COVER = {
  tile_red: ['roof_beaver', 'roof_interlocking', 0.22], tile_brown: ['roof_beaver', 'roof_interlocking', 0.5], tile_grey: ['roof_interlocking', 'roof_slate', 0.3], slate: ['roof_slate', 'roof_slate', 0],
  metal_green: ['roof_copper', 'roof_copper', 0], metal_grey: ['roof_zinc', 'roof_zinc', 0], metal_red: ['roof_zinc', 'metal_corrugated', 0.3], bitumen: ['roof_bitumen', 'roof_bitumen', 0], gravel: ['gravel', 'gravel', 0],
  concrete: ['concrete_rough', 'concrete_rough', 0], glass: ['metal_painted', 'metal_painted', 0], grass: ['grass_short', 'grass_short', 0],
};
export function roofFs(index, materials) {
  const layer = (name) => { if (!(name in materials.number)) throw new Error(`roofs: there is no surface ${name}`); return materials.number[name]; };
  const table = (k) => index.roofMats.map((m) => { if (!COVER[m]) throw new Error(`roofs: no covering for ${m}`); return k < 2 ? layer(COVER[m][k]) : COVER[m][2].toFixed(2); }).join(', '), n = index.roofMats.length;
  return `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}
${index.roofMats.map((m, i) => `#define ROOF_${m.toUpperCase()} ${i}`).join('\n')}
const int COVER_A[${n}] = int[](${table(0)}), COVER_B[${n}] = int[](${table(1)}); const float SHARE_B[${n}] = float[](${table(2)});
in vec3 vP; in vec2 vEnds; flat in vec3 vN; flat in float vLayer; flat in uvec2 vK; flat in uvec4 vA, vB, vC, vD;
${SKYVIS}
void main() {
  Surface s = surface(); s.normal = vN; House h = house(vA, vB, vC, vD); int kind = int(vK.x), mat = min(int(vK.y), ${n - 1}); vec3 n = vN;
  vec3 U = n.y > 0.985 ? vec3(0.0, 0.0, -1.0) : normalize(vec3(-n.x * n.y, 1.0 - n.y * n.y, -n.z * n.y)), R = cross(U, n);                 // up the slope, along the eave
  vec2 p = vec2(dot(vP, R), dot(vP, U)), dx = dFdx(p), dy = dFdy(p); float px = max(length(dx), length(dy)), floor0 = float(vA.x & 65535u) * 0.01, age = hashU(h.seed + 61u);
  if (kind == 1 || kind == 3) {                                    // gables and parapets: the skin of the house; between the old houses of a block they are party walls
    bool block = h.style == STYLE_ECLECTIC || h.style == STYLE_SECESSION || h.style == STYLE_PALACE; Spot w = Spot(vec2(p.x, vP.y - floor0), dx, dy, px, R, vec3(0.0, 1.0, 0.0), 0.0, 0.0, 0.0);
    if (kind == 1 && block) partyWall(s, h, w, p.x, 0.0, h.eave); else skin(s, h, h.plaster, kind == 3 ? h.trim : h.wall, w);
    writeSurface(s); return;
  }
  bool shed = h.style == STYLE_SHED || h.style == STYLE_INDUSTRIAL_SHED; int k = age < SHARE_B[mat] ? COVER_B[mat] : COVER_A[mat]; if (shed && (mat == ROOF_METAL_GREY || mat == ROOF_TILE_GREY)) k = MAT_METAL_CORRUGATED;
  vec3 c = rgbAt(vD.x); vec2 o = vec2(float(h.seed & 255u), float(h.seed >> 8u)) * 0.41; float near = smoothstep(0.35, 0.15, px);
  vec4 big = stain(p + o, vec2(19.0), px), mid = stain(p + o.yx, vec2(3.7), px); Material m = Material(vec3(1.0), 0.0, vec2(0.0), uMatN[k].z); if (near > 0.0) { m = material(k, p, dx, dy); m.colour = mix(vec3(1.0), m.colour, near); m.slope *= near; }
  bool tiles = mat <= ROOF_SLATE, metal = mat == ROOF_METAL_GREEN || mat == ROOF_METAL_GREY || mat == ROOF_METAL_RED; float ridge = 9.0, low = 9.0; if (kind == 0 && n.y < 0.985) { ridge = vEnds.x / length(n.xz); low = vEnds.y / length(n.xz); }
  c *= m.colour * (1.0 + 0.45 * (big.r - 0.5) + 0.3 * (mid.r - 0.5));
  if (tiles) {
    vec2 cell = floor((p + o) / vec2(5.1, 3.6)), f = p + o - (cell + 0.5) * vec2(5.1, 3.6); uint r = pcg(uint(int(cell.x)) * 1597u + uint(int(cell.y)) * 51749u + h.seed);      // tiles that were replaced: newer and cleaner
    float fresh = hashU(r) < 0.18 + 0.3 * age ? smoothstep(0.05 + px, -0.05 - px, max(abs(f.x) - 0.4 - 1.7 * hashU(r + 1u), abs(f.y) - 0.3 - 1.1 * hashU(r + 2u)) + 0.25 * (mid.g - 0.5)) : 0.0;
    float grime = saturate((0.25 + 0.5 * age) * (0.5 + 1.2 * (big.g - 0.5) + 0.8 * (mid.b - 0.5))) * (1.0 - 0.8 * fresh); c *= mix(vec3(1.0), SOOT * 1.15, grime); c *= 1.0 + fresh * (0.1 + 0.25 * (hashU(r + 3u) - 0.3));
    float wet = saturate(0.5 - 0.6 * dot(n, vec3(0.0, 0.0, -1.0)) * -1.0), moss = smoothstep(0.60, 0.75, 0.5 * big.g + 0.5 * mid.g + 0.10 * wet + 0.12 * (age - 0.5) + 0.10 * smoothstep(1.2, 0.0, low));          // most on the north side, at the eave and on old roofs
    c = mix(c, uMat[MAT_MOSS].rgb * vec3(0.95, 1.0, 0.8), 0.75 * mix(moss, above(0.68), smoothstep(0.2, 0.5, px)));
    if (ridge < 0.13 && px < 0.4) { float e = fract(p.x / 0.36), bow = (ridge - 0.02) / 0.11; c *= 1.05 - 0.3 * smoothstep(0.93, 1.0, e); m.slope = vec2(0.0, 0.5 - bow); }                         // ridge tiles
  } else if (metal) { c *= 1.0 + 0.35 * (stain(p + o, vec2(2.3, 9.0), px).b - 0.5); s.rough = 0.45; if (mat == ROOF_METAL_RED) c = mix(c, vec3(0.16, 0.07, 0.035), 0.5 * smoothstep(0.62, 0.72, mid.g)); }
  else if (mat == ROOF_GLASS) { float bar = max(line(abs(fract(p.x / 0.6) - 0.5) * 0.6, 0.05, 0.6, px), line(abs(fract(p.y / 2.4) - 0.5) * 2.4, 0.06, 2.4, px)); c = mix(vec3(0.03, 0.035, 0.035), vec3(0.2), bar); if (bar < 0.5) { s.model = MODEL_GLASS; s.glow = vec3(1.0, 0.85, 0.6) * uNight.z * 0.25 * uNight.x; } }
  else c *= mix(vec3(1.0), vec3(0.62, 0.6, 0.57), smoothstep(0.52, 0.62, mix(0.5 * big.g + 0.5 * mid.r, 0.5, smoothstep(0.3, 0.8, px))) * 0.7);                                            // flat roofs: where water stood and dried
  if (low < 0.16 && tiles) { c = mix(c, ${colour('#8d8f90')} * 0.8, smoothstep(px, -px, low - 0.1)); m.slope = vec2(0.0); }                                          // gutter
  s.albedo = c; s.normal = bump(n, R, U, m.slope); s.rough = mat == ROOF_GLASS ? 0.08 : metal ? 0.42 + 0.2 * mid.a : m.rough; s.metal = metal && mat == ROOF_METAL_GREY ? 0.35 : 0.0; s.sky = 1.0;
  s.ao = tiles ? 1.0 - 0.25 * near * saturate(-m.height * 60.0) : 1.0;
  writeSurface(s);
}`;
}
