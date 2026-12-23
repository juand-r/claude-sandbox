// First version of the city's surface shaders: walls, roofs, ground.  Each has a full version and one that only writes depth.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { WATER } from '../render/water.js';
import { LAWN, PLANTS } from './grass_shaders.js';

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

// ---- walls ----
export const WALL_ATTRIBS = { aPos: 0, aYB: 1, aUL: 2, aN: 3, aTB: 4 };
export const WALL_VS = `${COMMON}${PLACE}${TABLE}
in vec2 aPos; in uvec2 aYB; in vec2 aUL; in ivec4 aN; in uvec2 aTB;
#ifndef DEPTH_ONLY
out vec3 vP; out vec2 vWall; flat out vec4 vInfo; flat out vec3 vN; flat out float vLayer; flat out uvec4 vA, vB, vC, vD;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, float(aYB.x) * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vA = building(aYB.y, 0); vB = building(aYB.y, 1); vC = building(aYB.y, 2); vD = building(aYB.y, 3);
  float g = float(vA.x & 65535u) * CM;
  vP = p; vWall = vec2(aUL.x * CM, p.y - g); vInfo = vec4(aUL.y * CM, float(aTB.x) * CM - g, float(aTB.y) * CM - g, float(aN.z));
  vN = normalize(vec3(float(aN.x), 0.0, float(aN.y))); vLayer = uLayer;
#endif
}`;

export const WALL_FS = `${COMMON}${GBUFFER_OUT}${FIELDS}
in vec3 vP; in vec2 vWall; flat in vec4 vInfo; flat in vec3 vN; flat in float vLayer; flat in uvec4 vA, vB, vC, vD;
${SKYVIS}
void main() {
  Surface s = surface();
  float len = vInfo.x, top = vInfo.y, kind = vInfo.w, u = vWall.x, v = vWall.y;
  float eave = hi16(vA.x) * 0.01, levels = u8at(vA.y, 1), floorH = u8at(vA.z, 0) / 32.0, groundH = u8at(vA.z, 1) / 32.0, bayW = u8at(vA.z, 2) / 32.0, winW = u8at(vA.z, 3) / 255.0;
  vec3 wall = rgbAt(vB.x), trim = rgbAt(vB.y), frame = rgbAt(vB.z), base = rgbAt(vB.w);
  float bays = max(1.0, floor((len - 0.6) / bayW + 0.35)), w = len / bays, bx = (fract(u / w) - 0.5) * w;
  float fl = v < groundH ? 0.0 : 1.0 + floor((v - groundH) / max(floorH, 0.5)), y0 = fl < 0.5 ? 0.0 : groundH + (fl - 1.0) * floorH, h = fl < 0.5 ? groundH : floorH, fy = v - y0;
  float ww = winW * bayW * 0.5, wh = (vD.z & 255u) > 0u ? u8at(vD.z, 0) / 255.0 * h : 0.55 * h, sill = fl < 0.5 ? 1.0 : 0.85;
  vec2 d = vec2(abs(bx) - ww, abs(fy - sill - wh * 0.5) - wh * 0.5); float inside = max(d.x, d.y);
  float px = max(fwidth(u), fwidth(v)), win = kind == 2.0 || len < 1.6 || fl >= levels ? 0.0 : smoothstep(px * 0.5, -px * 0.5, inside), edge = smoothstep(0.16 + px, 0.16, inside) * (1.0 - win) * (kind == 2.0 || len < 1.6 || fl >= levels ? 0.0 : 1.0);
  float r = hashU(vA.w ^ uint(int(floor(u / w)) * 71 + int(fl) * 7919));
  s.albedo = fl < 0.5 && kind == 0.0 ? base : wall;
  s.albedo = mix(s.albedo, trim, edge);
  float cornice = smoothstep(top - 0.75 - px, top - 0.75, v) * float(kind < 1.5); s.albedo = mix(s.albedo, trim, cornice);
  s.albedo *= 0.93 + 0.14 * vnoise(vec2(u * 0.35 + float(vA.w & 255u), v * 0.18)); s.rough = 0.86; s.normal = vN;
  vec3 glass = mix(vec3(0.02, 0.025, 0.03), vec3(0.32, 0.3, 0.27), step(0.62, r) * 0.6);
  float bar = smoothstep(px, 0.0, min(abs(bx), abs(fy - sill - wh * 0.68)) - 0.035);
  s.albedo = mix(s.albedo, mix(glass, frame, bar), win); s.rough = mix(s.rough, mix(0.08, 0.5, bar), win);
  if (win * (1.0 - bar) > 0.5) { s.model = MODEL_GLASS; s.glow = vec3(1.0, 0.72, 0.4) * uNight.z * 0.8 * step(1.0 - uNight.y * 0.5, hashU(vA.w * 7u ^ uint(int(floor(u / w)) * 131 + int(fl) * 17))); }
  s.sky = mix(skyVis(vP.xz + vN.xz * 3.0), 1.0, smoothstep(0.0, 1.0, saturate(v / max(top, 3.0))));
  s.ao = mix(0.75, 1.0, smoothstep(0.0, 1.5, v));
  writeSurface(s);
}`;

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
// Ground with plants has the colour of the blades that stand on it near the camera (grass_shaders.js).
const GREEN = Object.entries(PLANTS).filter(([, p]) => p[0]).map(([name, [c]]) => `  else if (k == G_${name.toUpperCase()}) c = lawn(vec3(${c}), p + uCentre).rgb * (0.7 + 0.6 * fine);`).join('\n');
export const groundFs = (G) => `${COMMON}${GBUFFER_OUT}${LAWN}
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
${GREEN}
  else if (k == G_WATER || k == G_BED) c = vec3(0.03, 0.035, 0.025);
  else c = vec3(0.17, 0.155, 0.125) * (0.75 + 0.5 * n);
  s.albedo = c; s.rough = 0.9; s.sky = skyVis(p);
  if (k == G_WATER && s.normal.y > 0.9) water(s, p + uCentre, length(fwidth(p)));
  writeSurface(s);
}`;
