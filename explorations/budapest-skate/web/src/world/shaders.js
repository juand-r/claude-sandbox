// Shared parts of the surface shaders, and the roofs (walls: facade/glsl.js, ground: ground.js).  Each has a full version and one that only writes depth.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { CAP_COLOURS } from './facade/profiles.js';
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
// Corners as pipeline/pack_buildings.py writes them, x, z | y, normal (two signed bytes) | building | kind, material, and the ends that roof_mesh.js adds
export const ROOF_ATTRIBS = { aPos: 0, aYN: 1, aB: 2, aK: 3, aEnds: 4 };
export const ROOF_LAYOUT = (gl) => [
  { loc: 0, size: 2, type: gl.SHORT }, { loc: 1, size: 2, type: gl.UNSIGNED_SHORT, offset: 4, integer: true }, { loc: 2, size: 1, type: gl.UNSIGNED_SHORT, offset: 8, integer: true }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 10, integer: true },
  { loc: 4, size: 2, type: gl.UNSIGNED_SHORT, offset: 12, integer: true }];

export const ROOF_VS = `${COMMON}${PLACE}${TABLE}
in vec2 aPos; in uvec2 aYN; in uint aB; in uvec2 aK; in uvec2 aEnds;
#ifndef DEPTH_ONLY
out vec3 vP; out vec2 vEnds; flat out vec3 vN; flat out float vLayer; flat out uvec2 vK; flat out uvec4 vA, vB, vC, vD;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, float(aYN.x) * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = vec2(ivec2(aYN.yy << uvec2(24, 16)) >> 24) / 127.0; vN = normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y)); vLayer = uLayer; vK = aK; vEnds = vec2(float(aEnds.x) - float(aYN.x), float(aYN.x) - float(aEnds.y)) * CM;
  vA = building(aB, 0); vB = building(aB, 1); vC = building(aB, 2); vD = building(aB, 3);
#endif
}`;

// Surfaces for each roof covering (index.roofMats) and the share of roofs that have them
const COVER = {
  tile_red: { roof_beaver: 0.4, roof_old: 0.4, roof_interlocking: 0.2 }, tile_brown: { roof_old: 0.5, roof_beaver: 0.2, roof_interlocking: 0.3 }, tile_grey: { roof_interlocking: 0.7, roof_slate: 0.3 }, slate: { roof_slate: 1 },
  metal_green: { roof_copper: 1 }, metal_grey: { roof_zinc: 1 }, metal_red: { roof_zinc: 0.7, metal_corrugated: 0.3 }, bitumen: { roof_bitumen: 1 }, gravel: { gravel: 1 }, concrete: { concrete_rough: 1 }, glass: { metal_painted: 1 }, grass: { grass_short: 1 },
};
// Dust and lichen take the red away from old tiles.  roofAfar: the mean of all that the shader of the roofs does to tiles, for roofs without a surface (far.js); tiles are what is clearly redder than blue.
const LICHEN = 'const vec3 LICHEN = vec3(0.150, 0.130, 0.108);';
export const ROOF_AFAR = `${LICHEN}
vec3 roofAfar(vec3 c) { return c.r > 1.25 * c.b ? c * vec3(0.53, 0.52, 0.51) + 0.31 * LICHEN : c; }
`;
const KINDS = 3;                                                   // at most so many surfaces for one covering
export function roofFs(index, materials) {
  const layer = (name) => { if (!(name in materials.number)) throw new Error(`roofs: there is no surface ${name}`); return materials.number[name]; };
  // for each covering KINDS entries: the layer, and the sum of the shares up to it
  const rows = index.roofMats.flatMap((m) => { if (!COVER[m]) throw new Error(`roofs: no covering for ${m}`); let sum = 0; const c = Object.entries(COVER[m]).map(([name, share]) => [layer(name), sum += share]); while (c.length < KINDS) c.push(c[c.length - 1]); return c; }), n = index.roofMats.length;
  return `${COMMON}${GBUFFER_OUT}${surfaces(index, materials)}
${index.roofMats.map((m, i) => `#define ROOF_${m.toUpperCase()} ${i}`).join('\n')}
const int COVER[${rows.length}] = int[](${rows.map((r) => r[0]).join(', ')}); const float SHARE[${rows.length}] = float[](${rows.map((r) => r[1].toFixed(2)).join(', ')});
const vec3 CAP[${n}] = vec3[](${index.roofMats.map((m) => `vec3(${(CAP_COLOURS[m] ?? CAP_COLOURS.metal_grey).map((v) => v.toFixed(3)).join(', ')})`).join(', ')});          // colours of turrets
int cover(int mat, float t) { int i = mat * ${KINDS}; return t < SHARE[i] ? COVER[i] : t < SHARE[i + 1] ? COVER[i + 1] : COVER[i + 2]; }
in vec3 vP; in vec2 vEnds; flat in vec3 vN; flat in float vLayer; flat in uvec2 vK; flat in uvec4 vA, vB, vC, vD;
${SKYVIS}
${LICHEN}
void main() {
  Surface s = surface(); s.normal = vN; House h = house(vA, vB, vC, vD); int kind = int(vK.x), mat = min(int(vK.y), ${n - 1}); vec3 n = vN;
  vec3 U = n.y > 0.985 ? vec3(0.0, 0.0, -1.0) : normalize(vec3(-n.x * n.y, 1.0 - n.y * n.y, -n.z * n.y)), R = cross(U, n);                 // up the slope, along the eave
  vec2 p = vec2(dot(vP, R), dot(vP, U)), px0 = dFdx(p), px1 = dFdy(p), dx = gentle(px0, px1), dy = gentle(px1, px0); float px = max(length(px0), length(px1)), floor0 = float(vA.x & 65535u) * 0.01, age = hashU(h.seed + 61u);
  if (kind == 1 || kind == 3 || kind == 4) {                       // gables and parapets: the skin of the house; between the old houses of a block they are party walls, but not if they look to the street (4)
    bool block = h.style == STYLE_ECLECTIC || h.style == STYLE_SECESSION || h.style == STYLE_PALACE; vec2 at = vec2(p.x, vP.y - floor0); Spot w = Spot(at, at, dx, dy, px, R, vec3(0.0, 1.0, 0.0), 0.0, 0.0, 0.0);
    if (kind == 1 && block) partyWall(s, h, w, p.x, 0.0, h.eave); else skin(s, h, h.plaster, kind == 3 ? h.trim : h.wall, w);
    writeSurface(s); return;
  }
  if (kind == 5) { s.albedo = vec3(0.02, 0.024, 0.026); s.rough = 0.08; s.metal = 0.0; s.ao = s.sky = 1.0; s.model = MODEL_GLASS; s.glow = vec3(1.0, 0.85, 0.6) * uNight.z * 0.25 * uNight.x * step(0.6, hashU(h.seed + 91u)); writeSurface(s); return; }          // windows of dormers and turrets (pipeline/facade_crowns.py)
  bool shed = h.style == STYLE_SHED || h.style == STYLE_INDUSTRIAL_SHED; int k = cover(mat, hashU(h.seed + 62u)); if (shed && (mat == ROOF_METAL_GREY || mat == ROOF_TILE_GREY)) k = MAT_METAL_CORRUGATED;
  vec3 c = rgbAt(vD.x); if ((kind == 2 || n.y > 0.985) && mat <= ROOF_SLATE) { mat = ROOF_BITUMEN; k = cover(mat, 0.0); c = vec3(0.13, 0.13, 0.135); }          // ledges and terraces of tiled roofs
  if (kind == 6) c = CAP[mat];
  vec2 o = vec2(float(h.seed & 255u), float(h.seed >> 8u)) * 0.41; float near = smoothstep(0.35, 0.15, px);
  vec4 big = stain(p + o, px); Material m = Material(vec3(1.0), 0.0, vec2(0.0), uMatN[k].z); if (near > 0.0) { m = material(k, p, dx, dy); m.colour = mix(vec3(1.0), m.colour, near); m.slope *= near; }
  bool tiles = mat <= ROOF_SLATE, metal = mat == ROOF_METAL_GREEN || mat == ROOF_METAL_GREY || mat == ROOF_METAL_RED; float ridge = 9.0, low = 9.0; if (kind == 0 && n.y < 0.985) { ridge = vEnds.x / length(n.xz); low = vEnds.y / length(n.xz); }
  c *= m.colour * (1.0 + 0.7 * (big.r - 0.55));
  if (tiles) {
    vec2 cell = floor((p + o) / vec2(5.1, 3.6)), f = p + o - (cell + 0.5) * vec2(5.1, 3.6); uint r = pcg(uint(int(cell.x)) * 1597u + uint(int(cell.y)) * 51749u + h.seed);      // tiles that were replaced: newer and cleaner
    float fresh = hashU(r) < 0.18 + 0.3 * age ? smoothstep(0.05 + px, -0.05 - px, max(abs(f.x) - 0.4 - 1.7 * hashU(r + 1u), abs(f.y) - 0.3 - 1.1 * hashU(r + 2u)) + 0.25 * (big.a - 0.5)) : 0.0;
    float grime = saturate((0.35 + 0.5 * age) * (0.6 + 0.9 * (big.g - 0.47) + 0.35 * (big.b - 0.5))) * (1.0 - 0.8 * fresh); c *= mix(vec3(1.0), SOOT * 1.15, grime);
    c = mix(c, LICHEN * m.colour, (0.2 + 0.25 * age) * saturate(0.95 + 0.9 * (big.a - 0.47)) * (1.0 - 0.6 * fresh));                                                          // dust and lichen take the red away
    c *= 1.0 + fresh * (0.1 + 0.25 * (hashU(r + 3u) - 0.3));
    float wet = saturate(0.5 - 0.6 * dot(n, vec3(0.0, 0.0, -1.0)) * -1.0), moss = smoothstep(0.72, 0.92, big.g + 0.10 * wet + 0.12 * (age - 0.5) + 0.10 * smoothstep(1.2, 0.0, low));          // most on the north side, at the eave and on old roofs
    c = mix(c, vec3(0.105, 0.11, 0.062) * m.colour, 0.5 * mix(moss, above(0.82), smoothstep(0.2, 0.5, px)));
    if (ridge < 0.13 && px < 0.4) { float e = fract(p.x / 0.36), bow = (ridge - 0.02) / 0.11; c *= 1.05 - 0.3 * smoothstep(0.93, 1.0, e); m.slope = vec2(0.0, 0.5 - bow); }                         // ridge tiles
  } else if (metal) { c *= 1.0 + 0.35 * (big.b - 0.5); s.rough = 0.45; if (mat == ROOF_METAL_RED) c = mix(c, vec3(0.16, 0.07, 0.035), 0.5 * smoothstep(0.66, 0.74, big.g)); }
  else if (mat == ROOF_GLASS) { float bar = max(line(abs(fract(p.x / 0.6) - 0.5) * 0.6, 0.05, 0.6, px), line(abs(fract(p.y / 2.4) - 0.5) * 2.4, 0.06, 2.4, px)); c = mix(vec3(0.03, 0.035, 0.035), vec3(0.2), bar); if (bar < 0.5) { s.model = MODEL_GLASS; s.glow = vec3(1.0, 0.85, 0.6) * uNight.z * 0.25 * uNight.x; } }
  else c *= mix(vec3(1.0), vec3(0.62, 0.6, 0.57), smoothstep(0.5, 0.62, mix(big.g, 0.5, smoothstep(0.3, 0.8, px))) * 0.7);                                            // flat roofs: where water stood and dried
  if (low < 0.16 && tiles) { c = mix(c, ${colour('#8d8f90')} * 0.8, smoothstep(px, -px, low - 0.1)); m.slope = vec2(0.0); }                                          // gutter
  s.albedo = c; s.normal = bump(n, R, U, m.slope); s.rough = mat == ROOF_GLASS ? 0.08 : metal ? 0.42 + 0.2 * big.a : m.rough; s.metal = metal && mat == ROOF_METAL_GREY ? 0.35 : 0.0; s.sky = 1.0;
  s.ao = tiles ? 1.0 - 0.25 * near * saturate(-m.height * 60.0) : 1.0;
  writeSurface(s);
}`;
}
