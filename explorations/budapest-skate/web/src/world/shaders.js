// Shared parts of the surface shaders, and the roofs (walls: facade/glsl.js, ground: ground.js).  Each has a full version and one that only writes depth.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';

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
// Unpacking of the building table (see pipeline/facade_table.py)
export const FIELDS = `
float u8at(uint v, int i) { return float((v >> uint(8 * i)) & 255u); }
vec3 rgbAt(uint v) { return toLinear(vec3(float(v & 255u), float((v >> 8u) & 255u), float((v >> 16u) & 255u)) / 255.0); }
float lo16(uint v) { return float(v & 65535u); }
float hi16(uint v) { return float(v >> 16u); }
`;

export const DEPTH_FS = 'void main() {}';

// ---- roofs ----
// Corners as pack_buildings.py writes them: x, z | y, normal (two signed bytes) | building | kind, material
export const ROOF_ATTRIBS = { aPos: 0, aYN: 1, aB: 2, aK: 3 };
export const ROOF_VS = `${COMMON}${PLACE}${TABLE}
in vec2 aPos; in uvec2 aYN; in uint aB; in uvec2 aK;
#ifndef DEPTH_ONLY
out vec3 vP; flat out vec3 vN; flat out float vLayer; flat out uvec2 vK; flat out uvec4 vA, vB, vD;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, float(aYN.x) * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = vec2(ivec2(aYN.yy << uvec2(24, 16)) >> 24) / 127.0; vN = normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y)); vLayer = uLayer; vK = aK;
  vA = building(aB, 0); vB = building(aB, 1); vD = building(aB, 3);
#endif
}`;
const COVER = ['TILE_RED', 'TILE_BROWN', 'TILE_GREY', 'SLATE', 'METAL_GREEN', 'METAL_GREY', 'METAL_RED', 'BITUMEN', 'GRAVEL', 'CONCRETE', 'GLASS', 'GRASS'];      // ROOF_MATS of pipeline/packlib.py
export const roofFs = (materials) => `${COMMON}${GBUFFER_OUT}${materials}${FIELDS}
in vec3 vP; flat in vec3 vN; flat in float vLayer; flat in uvec2 vK; flat in uvec4 vA, vB, vD;
${SKYVIS}
uniform vec2 uCentre;                                              // of the region, in the world
${COVER.map((n, i) => `#define R_${n} ${i}`).join('\n')}
void main() {
  Surface s = surface(); s.normal = vN; s.rough = 0.8; s.sky = 1.0; vec2 w = vP.xz + uCentre;
  int cover = int(vK.y); vec3 c = rgbAt(vD.x); float slope = length(vN.xz), id = hash12(vec2(vD.x & 65535u, vA.x & 65535u) * 0.013), slow = vnoise(w * 0.09), mid = vnoise(w * 0.55);
  // the surface seen from above its own plane: q.x along the eaves, q.y up the slope
  vec3 right = slope > 0.03 ? normalize(vec3(vN.z, 0.0, -vN.x)) : vec3(1.0, 0.0, 0.0), up = cross(vN, right); vec2 q = vec2(dot(vec3(w.x, vP.y, w.y), right), dot(vec3(w.x, vP.y, w.y), up)), dx = dFdx(q), dy = dFdy(q);
  if (vK.x == 1u || vK.x == 3u) {                                  // gables, fire walls above the eaves, parapets
    Material m = materialFree(MAT_PLASTER_WEATHERED, q, dx, dy); s.albedo = rgbAt(vB.x) * 0.9 * m.colour * (0.85 + 0.3 * mid); s.rough = m.rough; s.normal = bump(vN, right, up, m.slope); writeSurface(s); return;
  }
  bool flat_ = vK.x == 2u || slope < 0.12; Material m; float metal = 0.0, age = 0.75;
  if (flat_ && cover <= R_SLATE) { cover = R_BITUMEN; c = vec3(0.13, 0.13, 0.135); }                     // ledges and terraces of tiled roofs
  if (cover <= R_TILE_GREY) m = material(id < (cover == R_TILE_BROWN ? 0.25 : 0.45) ? MAT_ROOF_BEAVER : id < (cover == R_TILE_BROWN ? 0.5 : 0.8) ? MAT_ROOF_INTERLOCKING : MAT_ROOF_OLD, q, dx, dy);
  else if (cover == R_SLATE) m = material(MAT_ROOF_SLATE, q, dx, dy);
  else if (cover == R_METAL_GREEN) { m = material(MAT_ROOF_COPPER, q, dx, dy); age = 0.5; }
  else if (cover == R_METAL_GREY || cover == R_METAL_RED) { m = material(MAT_ROOF_ZINC, q, dx, dy); metal = cover == R_METAL_GREY ? 0.35 : 0.0; age = 0.6; }
  else if (cover == R_BITUMEN) { m = material(MAT_ROOF_BITUMEN, q, dx, dy); age = 1.0; }
  else if (cover == R_GRAVEL) m = materialFree(MAT_GRAVEL, q, dx, dy);
  else if (cover == R_GRASS) m = materialFree(MAT_GRASS_LONG, q, dx, dy);
  else if (cover == R_GLASS) { float px = max(length(dx), length(dy)); vec2 e = abs(fract(q / vec2(0.9, 1.6)) - 0.5) * vec2(0.9, 1.6); float bar = smoothstep(0.03 + px, 0.03, min(0.45 - e.x, 0.8 - e.y)) * saturate(1.0 - px * 2.0);
    s.albedo = mix(c * 0.25, vec3(0.35), bar); s.rough = mix(0.08, 0.5, bar); s.metal = 0.0; writeSurface(s); return; }
  else m = material(MAT_CONCRETE_ROUGH, q, dx, dy);
  // rain runs down the slope and leaves streaks; soot and lichen in patches
  float streak = flat_ ? mid : vnoise(vec2(q.x * 1.7, q.y * 0.16) + id * 50.0); c *= 1.0 + age * (0.34 * (slow - 0.5) + 0.30 * (streak - 0.5) + 0.14 * (mid - 0.5));
  if (cover <= R_SLATE) { float moss = smoothstep(0.62, 0.8, 0.5 * slow + 0.5 * mid + 0.12 * vN.z * -1.0) * step(0.35, id); c = mix(c, vec3(0.12, 0.13, 0.075), 0.45 * moss); }
  s.albedo = min(c * m.colour, vec3(0.9)); s.rough = m.rough; s.metal = metal; s.normal = bump(vN, right, up, m.slope);
  writeSurface(s);
}`;
