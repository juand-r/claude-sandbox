// Surface shaders of roofs and ground (walls: facade/glsl.js).  Each has a full version and one that only writes depth.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { WATER } from '../render/water.js';

export const UNITS = '#define XY 0.02\n#define CM 0.01\n';

// Position of a corner: region-local metres, and relative to the origin of the view.
const PLACE = `${UNITS}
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
export const ROOF_ATTRIBS = { aPos: 0, aYB: 1, aN: 2, aK: 3 };
export const ROOF_VS = `${COMMON}${PLACE}${TABLE}
in vec2 aPos; in uvec2 aYB; in vec2 aN; in uvec2 aK;
#ifndef DEPTH_ONLY
out vec3 vP; flat out vec3 vN; flat out float vLayer; flat out uvec2 vK; flat out uvec4 vA, vB, vD;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, float(aYB.x) * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = aN / 127.0; vN = normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y)); vLayer = uLayer; vK = aK;
  vA = building(aYB.y, 0); vB = building(aYB.y, 1); vD = building(aYB.y, 3);
#endif
}`;
export const ROOF_FS = `${COMMON}${GBUFFER_OUT}${FIELDS}
in vec3 vP; flat in vec3 vN; flat in float vLayer; flat in uvec2 vK; flat in uvec4 vA, vB, vD;
${SKYVIS}
void main() {
  Surface s = surface(); s.normal = vN; s.rough = 0.8;
  vec3 c = rgbAt(vD.x);
  if (vK.x == 0u) {
    vec2 dn = normalize(vN.xz + 1e-5), ac = vec2(-dn.y, dn.x); float along = vP.y / max(length(vN.xz), 0.05), across = dot(vP.xz, ac), px = fwidth(along) + fwidth(across);
    float row = along / 0.33, f = fract(row), id = floor(row), t = fract(across / 0.22 + 0.5 * mod(id, 2.0));
    float k = saturate(1.0 - px * 2.5); c *= 1.0 + k * (0.18 * (f - 0.5) - 0.25 * smoothstep(0.1, 0.0, f) - 0.12 * smoothstep(0.08, 0.0, min(t, 1.0 - t)) + 0.22 * (hash12(vec2(id, floor(across / 0.22 + 0.5 * mod(id, 2.0)))) - 0.5));
    c *= 0.85 + 0.3 * vnoise(vP.xz * 0.4);
  } else if (vK.x == 1u || vK.x == 3u) c = rgbAt(vB.x) * 0.95;
  else c *= 0.8 + 0.4 * vnoise(vP.xz * 0.25);
  s.albedo = c; s.sky = 1.0;
  writeSurface(s);
}`;

// ---- ground ----
export const GROUND_ATTRIBS = { aPos: 0, aY: 1, aN: 2, aK: 3, aQ: 4 };
export const GROUND_VS = `${COMMON}${PLACE}
in vec2 aPos; in float aY; in vec2 aN; in uvec2 aK; in uint aQ;
#ifndef DEPTH_ONLY
out vec3 vP; out vec3 vN; flat out float vLayer; flat out uvec3 vK;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, aY * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = aN / 127.0; vN = aK.y == 1u ? normalize(vec3(n.x, 0.0, n.y)) : normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y)); vLayer = uLayer; vK = uvec3(aK, aQ);
#endif
}`;
export const groundFs = (G) => `${COMMON}${GBUFFER_OUT}
in vec3 vP; in vec3 vN; flat in float vLayer; flat in uvec3 vK;
${SKYVIS}${WATER}
uniform vec2 uCentre;                                              // of the region, in the world
${Object.entries(G).map(([k, v]) => `#define G_${k.toUpperCase()} ${v}`).join('\n')}
void main() {
  Surface s = surface(); s.normal = normalize(vN); int k = int(vK.x); vec2 p = vP.xz; float n = vnoise(p * 0.21) * 0.6 + vnoise(p * 1.7) * 0.4, fine = vnoise(p * 23.0);
  vec3 c = vec3(0.3);
  if (k == G_ROAD || k == G_PARKING) c = vec3(0.085, 0.085, 0.088) * (0.75 + 0.5 * n) * (0.85 + 0.3 * fine);
  else if (k == G_SIDEWALK || k == G_PLAZA || k == G_CONCRETE) c = vec3(0.2, 0.195, 0.185) * (0.8 + 0.4 * n) * (0.88 + 0.24 * fine);
  else if (k == G_KERB) c = vec3(0.36, 0.35, 0.33) * (0.8 + 0.3 * fine);
  else if (k == G_QUAY) c = vec3(0.3, 0.28, 0.25);
  else if (k == G_SETTS) c = vec3(0.13, 0.125, 0.12) * (0.7 + 0.6 * fine);
  else if (k == G_GRASS || k == G_FOREST || k == G_SCRUB || k == G_GARDEN || k == G_CEMETERY) c = mix(vec3(0.055, 0.085, 0.02), vec3(0.1, 0.115, 0.04), n) * (0.7 + 0.6 * fine);
  else if (k == G_WATER || k == G_BED) c = vec3(0.03, 0.035, 0.025);
  else c = vec3(0.17, 0.155, 0.125) * (0.75 + 0.5 * n);
  s.albedo = c; s.rough = 0.9; s.sky = skyVis(p);
  if (k == G_WATER && s.normal.y > 0.9) water(s, p + uCentre, length(fwidth(p)));
  writeSurface(s);
}`;
