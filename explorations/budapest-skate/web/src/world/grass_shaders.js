// Shaders for everything low that grows or lies on the ground: grass, flowers, fallen leaves, the squares of soil around street trees.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';

export const MAP_SIDE = 512, MAP_METRES = 102.4;                   // map of the ground around the camera: texels and metres of a side
export const PARTS = 12, CORNERS = PARTS * 3;                      // triangles of a tuft

// What grows on the classes of ground (names as in pipeline/packlib.py): mean colour of the class seen from above (linear; the same numbers as ALBEDO in
// pipeline/pack_albedo.py), height of the blades in metres, share of the tufts that grow, flowers, share of the fallen leaves that stay there.
// Classes that are not listed stay empty.
export const PLANTS = {
  grass: [[0.075, 0.098, 0.034], 0.080, 1.0, 0.5, 1.0], pitch: [[0.070, 0.105, 0.035], 0.040, 1.0, 0.0, 0.25], tram_grass: [[0.085, 0.105, 0.045], 0.075, 0.9, 0.15, 0.5],
  garden: [[0.085, 0.100, 0.042], 0.095, 0.9, 1.0, 1.0], cemetery: [[0.110, 0.115, 0.070], 0.095, 0.75, 0.35, 1.0],
  scrub: [[0.075, 0.080, 0.036], 0.240, 0.7, 0.1, 1.0], forest: [[0.055, 0.060, 0.028], 0.150, 0.2, 0.03, 1.0],
  sidewalk: [null, 0, 0, 0, 0.45], plaza: [null, 0, 0, 0, 0.35], path: [null, 0, 0, 0, 0.6], road: [null, 0, 0, 0, 0.18], parking: [null, 0, 0, 0, 0.35], setts: [null, 0, 0, 0, 0.3],
  tram_paved: [null, 0, 0, 0, 0.12], concrete: [null, 0, 0, 0, 0.35], yard: [null, 0, 0, 0, 0.7], dirt: [null, 0, 0, 0, 0.8], sand: [null, 0, 0, 0, 0.5], playground: [null, 0, 0, 0, 0.5],
};
export const LEAFY_FLOOR = ['forest', 'scrub'], LEAFY = 0.62;      // here dead leaves lie all year, on this share of the ground

// Colour of ground with low plants on it.  The shader of the ground and the blades share it: where the blades end, nothing changes.
// base: mean colour of the class, w: place in the world.  Returns the colour; a = share of dry blades.
export const LAWN = `
vec4 lawn(vec3 base, vec2 w) {
  float n = vnoise(w * 0.045) * 0.45 + vnoise(w * 0.33) * 0.35 + vnoise(w * 1.9) * 0.20, day = uSeason.w * 365.0;
  float winter = 1.0 - smoothstep(72.0, 108.0, day) * (1.0 - smoothstep(312.0, 345.0, day)), fresh = smoothstep(84.0, 112.0, day) * (1.0 - smoothstep(140.0, 178.0, day));
  float dry = saturate(uSeason.z * (0.15 + 1.3 * n) + winter * (0.15 + 0.5 * n));
  vec3 c = base * mix(vec3(0.70, 0.80, 0.62), vec3(1.30, 1.20, 1.38), n) * mix(vec3(1.0), vec3(0.92, 1.22, 0.72), fresh * 0.8);
  return vec4(mix(c, vec3(0.175, 0.140, 0.070) * (0.75 + 0.5 * n), dry * 0.8), dry);
}
const vec3 LITTER = vec3(0.105, 0.062, 0.032);                     // old leaves
float drift(vec2 w) { return 0.55 + 0.9 * vnoise(w * 0.6); }        // they lie in heaps and gaps
`;
// Lines for the ground shader (shaders.js): colour c of the classes with plants, at the place p + uCentre of the world; fine = noise of a few centimetres.
export const GREEN = Object.entries(PLANTS).filter(([, p]) => p[0]).map(([name, [c]]) => {
  const w = 'p + uCentre', green = `lawn(vec3(${c}), ${w}).rgb`;
  return `  else if (k == G_${name.toUpperCase()}) c = ${LEAFY_FLOOR.includes(name) ? `mix(${green}, LITTER, ${LEAFY} * drift(${w}))` : green} * (0.7 + 0.6 * fine);`;
}).join('\n');

// ---- the ground seen from above ----
export const MAP_VS = `${COMMON}
in vec2 aPos; in float aY; in vec2 aN; in uvec2 aK;
uniform vec4 uPlace;                                               // corner of the region's middle minus corner of the map (x, z), height that counts as 0, 1 / side of the map
out float vY; out vec2 vN; flat out float vKind; out vec2 vLocal;
void main() {
  vec2 p = aPos * 0.02; vY = aY * 0.01 - uPlace.z; vN = aN / 127.0; vKind = float(aK.x); vLocal = p / 1024.0 + 0.5;
  float up = 0.5 + vY / 2000.0;                                    // the highest surface wins: nothing grows on the road under a bridge deck
#if REVERSED_Z
  gl_Position = vec4((p + uPlace.xy) * uPlace.w * 2.0 - 1.0, up, 1.0);
#else
  gl_Position = vec4((p + uPlace.xy) * uPlace.w * 2.0 - 1.0, 1.0 - 2.0 * up, 1.0);
#endif
}`;
export const MAP_FS = `in float vY; in vec2 vN; flat in float vKind; in vec2 vLocal; uniform sampler2DArray tSkyVis; uniform float uLayer; layout(location = 0) out vec4 o;
void main() { o = vec4(vY, vKind + 0.9 * texture(tSkyVis, vec3(vLocal, uLayer)).r, vN); }`;       // height, class + share of visible sky, normal
// Second step: green ground next to something else gets 32 added, so that no blade stands on a kerb.
export const EDGE_FS = `uniform sampler2D tIn; uniform vec4 uKind[32]; layout(location = 0) out vec4 o;
bool grows(ivec2 p) { return uKind[int(texelFetch(tIn, clamp(p, ivec2(0), ivec2(${MAP_SIDE - 1})), 0).g) & 31].x > 0.0; }
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy); o = texelFetch(tIn, p, 0); if (!grows(p)) return;
  if (!(grows(p + ivec2(1, 0)) && grows(p - ivec2(1, 0)) && grows(p + ivec2(0, 1)) && grows(p - ivec2(0, 1)))) o.g += 32.0;
}`;

const GROUND = `
uniform highp sampler2D tMap; uniform vec4 uMap;                   // corner of the map relative to the camera (x, z), texels per metre, its zero height minus the height of the camera
struct Soil { float y; vec3 n; int kind; bool edge; float sky; };
Soil soilAt(vec2 at) {
  vec4 g = texelFetch(tMap, clamp(ivec2((at - uMap.xy) * uMap.z), ivec2(0), ivec2(${MAP_SIDE - 1})), 0); int k = int(g.g);
  return Soil(g.r + uMap.w, vec3(g.b, sqrt(max(0.05, 1.0 - dot(g.ba, g.ba))), g.a), k & 31, k >= 32, fract(g.g) / 0.9);
}
`;

// ---- tufts ----
// One tuft has 12 triangles.  They are 6 strips of 5 blades of grass that lean outwards, or 3 flowers, or 6 fallen leaves; the place decides.
export const TUFT_ATTRIBS = { iCell: 0, iTree: 1 };
const BLADES = 5, STRIP = 0.062;                                  // blades in a strip, its width in metres
export const TUFT_VS = `${COMMON}${LAWN}${GROUND}
in vec4 iCell, iTree;                                              // square: corner relative to the camera (x, z), number, share that is there already (paint) | nearest tree: x, z from that corner, reach of its leaves, species (-1: none)
uniform highp sampler2D tLook; uniform vec4 uKind[32], uBase[32];  // share of tufts that grow, flowers, share of leaves, 1 = leaves all year | colour, height of the blades
uniform vec4 uNear, uFallen;                                       // tufts in a square close by, distance at which the last ones end, metres per pixel and metre, distance up to which all are drawn | fallen leaves: on green, on paving, how brown; -
flat out vec3 vC; out vec3 vN; out vec2 vShade; flat out float vSky; out vec2 vBlade; flat out vec2 vTuft;          // colour; normal; light from foot to tip, occlusion; sky; number of the blade and height in it (-1: solid); seed, share of dry blades
const float SIDE = 4.0;
vec4 four(uint s) { uint a = pcg(s), b = pcg(a); return vec4(float(a & 65535u), float(a >> 16), float(b & 65535u), float(b >> 16)) / 65536.0; }
void main() {
  int t = gl_VertexID / ${CORNERS}, part = (gl_VertexID % ${CORNERS}) / 3, corner = gl_VertexID % 3;
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vC = vec3(0.0); vN = vec3(0.0, 1.0, 0.0); vShade = vec2(0.0); vSky = 1.0; vBlade = vec2(-1.0); vTuft = vec2(0.0);
  uint seed = pcg(uint(t) * 7919u + uint(iCell.z)); vec4 r = four(seed); vec2 at = iCell.xy + r.xy * SIDE;
  Soil g = soilAt(at); vec3 foot = vec3(at.x, g.y, at.y); float d = length(foot), want = uNear.x * min(1.0, pow(uNear.w / d, 1.6));
  float grow = saturate((want - float(t)) / (0.35 * want)) * (1.0 - smoothstep(0.72 * uNear.y, uNear.y, d)) * iCell.w; if (grow <= 0.0) return;
  vec4 kind = uKind[g.kind]; vec2 w = at + uCam.xz; float px = d * uNear.z, one = r.w;
  // dead leaves lie where a tree let them fall
  float under = iTree.w < 0.0 ? 0.0 : 1.0 - smoothstep(0.35, 1.0, length(iCell.xy + iTree.xy - at) / iTree.z), heaps = drift(w);
  float leaves = max(under * kind.z * (kind.x > 0.0 ? uFallen.x : uFallen.y) * heaps, kind.w * ${LEAFY} * heaps);
  vSky = g.sky; vec3 p = foot, n = g.n; vec4 q;
  if (r.z < leaves) {                                              // six leaves, each a kite of two triangles
    int leaf = part >> 1; q = four(pcg(seed + uint(leaf) * 977u + 5u)); vec4 e = four(pcg(seed + uint(leaf) * 131u + 9u)); float a = q.x * 6.2832, size = max((0.040 + 0.045 * e.x) * (0.6 + 0.4 * grow), 1.1 * px);
    vec2 off = (q.yz - 0.5) * 0.55; p.xz += off; p.y -= dot(g.n.xz, off) / g.n.y; n = normalize(g.n + vec3(e.y - 0.5, 0.0, e.z - 0.5) * 0.75);
    vec3 u = normalize(cross(n, vec3(cos(a), 0.0, sin(a)))), v = cross(u, n); vec2 c = (part & 1) == 0 ? (corner == 0 ? vec2(-0.5, 0.0) : corner == 1 ? vec2(0.08, -0.40) : vec2(0.55, 0.0)) : (corner == 0 ? vec2(-0.5, 0.0) : corner == 1 ? vec2(0.55, 0.0) : vec2(0.08, 0.40));
    p += (u * c.x + v * c.y) * size + vec3(0.0, 0.006 + 0.014 * q.w + 0.12 * size, 0.0);
    int look = iTree.w < 0.0 ? 14 : int(iTree.w); vec3 fallen = mix(texelFetch(tLook, ivec2(1, look), 0).rgb, texelFetch(tLook, ivec2(2, look), 0).rgb, e.w);
    vC = mix(fallen, LITTER, saturate(max(uFallen.z, kind.w * step(under * uFallen.x, 0.3)) + (e.y - 0.5) * 0.6)) * (0.65 + 0.6 * fract(e.w * 7.0)); vShade = vec2(0.95, 0.9); vN = n;
  } else {
    if (g.edge || fract(r.z * 17.0) > kind.x) return;
    vec4 soil = uBase[g.kind]; vec4 c = lawn(soil.rgb, w); float day = uSeason.w * 365.0, patchy = vnoise(w * 0.16 + 31.0);
    float snowed = 1.0 - 0.85 * uWeather.y, winter = 0.45 + 0.55 * smoothstep(70.0, 125.0, day) * (1.0 - smoothstep(300.0, 340.0, day)), tall = soil.a * (0.65 + 0.7 * vnoise(w * 0.7)) * winter * snowed * grow;
    float bloom = smoothstep(75.0, 110.0, day) * (1.0 - smoothstep(255.0, 300.0, day)), flowers = kind.y * bloom * (kind.y > 0.9 ? smoothstep(0.50, 0.58, patchy) * 0.75 : smoothstep(0.52, 0.80, patchy) * 0.16);
    if (one < flowers) {                                           // three flowers of four triangles: stem, two triangles that make a star, its middle
      int f = part >> 2, piece = part & 3; q = four(pcg(seed + uint(f) * 977u + 5u)); bool bed = kind.y > 0.9; float a = q.x * 6.2832, high = (bed ? 0.16 + 0.16 * q.w : tall * 1.15 + 0.01), size = max((bed ? 0.030 : 0.013) * (0.8 + 0.5 * q.z), 0.8 * px) * grow;
      vec2 off = (q.yz - 0.5) * 0.30; p.xz += off; p.y -= dot(g.n.xz, off) / g.n.y; vec3 top = p + vec3(0.03 * cos(a), high, 0.03 * sin(a)), eye = normalize(-top); n = normalize(vec3(0.0, 1.0, 0.0) + eye * 0.6);
      float hue = floor(vnoise(w * 0.21 + 7.0) * 5.0 + q.w * 0.8), spring = 1.0 - smoothstep(142.0, 160.0, day);
      vec3 tint = bed ? (hue < 1.5 ? vec3(0.50, 0.025, 0.02) : hue < 2.5 ? vec3(0.62, 0.40, 0.03) : hue < 3.5 ? vec3(0.62, 0.58, 0.55) : vec3(0.50, 0.10, 0.22)) : hue < 2.0 && spring > q.y ? vec3(0.62, 0.42, 0.01) : vec3(0.62, 0.62, 0.58);
      if (piece == 0) { vec3 side = normalize(vec3(-eye.z, 0.0, eye.x)) * max(0.003, 0.5 * px); p = corner == 0 ? p - side : corner == 1 ? p + side : top; vC = c.rgb * 0.9; vShade = vec2(corner == 2 ? 1.0 : 0.55, corner == 2 ? 1.0 : 0.5); vN = normalize(g.n + eye * 0.3); }
      else { vec3 u = normalize(cross(n, vec3(cos(a), 0.0, sin(a)))), v = cross(u, n); float b = float(corner) * 2.0944 + float(piece) * 1.0472; p = top + (u * cos(b) + v * sin(b)) * size * (piece == 3 ? 0.55 : 1.0) + n * (piece == 3 ? 0.002 : 0.0); vC = piece == 3 ? (bed ? tint * 0.6 : vec3(0.55, 0.33, 0.01)) : tint; vShade = vec2(1.0); vN = n; }
    } else {
      int strip = part >> 1; uint mine = pcg(seed + uint(strip) * 977u + 5u); q = four(mine); vec2 e = (part & 1) == 0 ? vec2(corner > 0, corner == 2) : vec2(corner == 1, corner > 0);
      float a = (float(strip) + q.x * 0.8) * 1.0472 + r.w * 6.2832, high = tall * (0.75 + 0.55 * q.y), lean = 0.20 + 0.60 * q.z; vec2 away = vec2(cos(a), sin(a)), off = away * (0.02 + 0.09 * q.w); vec3 side = vec3(-away.y, 0.0, away.x);
      p.xz += off; p.y -= dot(g.n.xz, off) / g.n.y + 0.006; p += side * (e.x - 0.5) * max(${STRIP}, 1.3 * px);
      float gust = uWeather.w * (0.5 + 0.5 * sin(uCam.w * 2.1 + dot(w, vec2(0.55, 0.38)))) + 0.1, shiver = sin(uCam.w * 7.0 + a * 5.0) * 0.12 * uWeather.w;
      p.y += high * e.y * (1.0 - 0.35 * lean); p.xz += e.y * (away * high * lean + vec2(0.82, 0.57) * high * (0.45 * gust + shiver));
      vC = c.rgb; vTuft = vec2(float(mine & 4095u), c.a * 0.8); vBlade = vec2(e.x * ${BLADES}.0 + 1.0, e.y); vShade = mix(vec2(0.60, 0.50), vec2(1.25, 1.0), e.y);
      vec3 face = normalize(cross(side, vec3(away.x * lean, 1.0, away.y * lean))); if (dot(face, p) > 0.0) face = -face; vN = normalize(g.n * 1.1 + face * 0.55);
    }
  }
  gl_Position = vVP * vec4(p, 1.0);
}`;
export const TUFT_FS = `${COMMON}${GBUFFER_OUT}
flat in vec3 vC; in vec3 vN; in vec2 vShade; flat in float vSky; in vec2 vBlade; flat in vec2 vTuft;
void main() {
  vec3 c = vC;
  if (vBlade.x >= 0.0) {                                           // cuts the strip into blades that end at different heights; far away their mean share decides
    float x = vBlade.x + (vBlade.y * vBlade.y) * 0.7 * sin(vTuft.x), one = hashU(uint(vTuft.x) + uint(x) * 7919u), other = fract(one * 97.0), wide = 0.62 * (1.0 - vBlade.y / (0.55 + 0.45 * one));
    float px = fwidth(vBlade.x) * 2.0, cover = mix(saturate((wide - abs(fract(x) - 0.5) * 2.0) / px + 0.5), max(wide, 0.0), smoothstep(0.7, 1.8, px));
    if (ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)) >= cover) discard;
    c = mix(c, vec3(0.215, 0.170, 0.085), step(other, vTuft.y) * 0.75) * (0.80 + 0.45 * fract(one * 31.0));
  }
  Surface s = surface(); s.albedo = c * vShade.x; s.ao = vShade.y; s.normal = normalize(vN); s.rough = 0.85; s.sky = vSky; writeSurface(s);
}`;

// ---- squares of open soil around the trees of paved streets ----
// A frame of stone and the soil inside it follow the ground at every corner.
export const PIT_ATTRIBS = { iPit: 0 };
export const PIT_CORNERS = 60;                                     // frame: four sides with a top and an inner face; soil: two triangles
export const PIT_VS = `${COMMON}${GROUND}
in vec4 iPit;                                                      // place relative to the camera (x, z), turn (radians), half side in metres
uniform float uEnd;
out vec3 vP; out vec3 vN; flat out float vSoil; flat out float vSky; flat out float vFade;
const float EDGE = 0.09, HIGH = 0.035;
void main() {
  int side = gl_VertexID / 12, i = gl_VertexID % 12; vec2 cs = vec2(cos(iPit.z), sin(iPit.z)), q; float h; vec3 n = vec3(0.0, 1.0, 0.0); int c = i % 6; c = c == 3 ? 0 : c == 4 ? 2 : c == 5 ? 3 : c; vSoil = 0.0;
  if (side < 4) {                                                  // on each side: top of the stone, then its inner face
    float out1 = iPit.w, in1 = iPit.w - EDGE, x = c == 1 || c == 2 ? 1.0 : -1.0; bool high = c > 1;
    if (i < 6) { float z = high ? in1 : out1; q = vec2(x * z, -z); h = HIGH; } else { q = vec2(x * in1, -in1); h = high ? -0.03 : HIGH; n = vec3(0.0, 0.0, 1.0); }
    vec2 s = side == 0 ? vec2(1, 0) : side == 1 ? vec2(0, 1) : side == 2 ? vec2(-1, 0) : vec2(0, -1); q = vec2(s.x * q.x - s.y * q.y, s.y * q.x + s.x * q.y); n = vec3(s.x * n.x - s.y * n.z, n.y, s.y * n.x + s.x * n.z);
  } else { float e = iPit.w - EDGE; q = vec2(c == 1 || c == 2 ? e : -e, c > 1 ? e : -e); h = 0.012; vSoil = 1.0; }
  vec2 off = vec2(cs.x * q.x - cs.y * q.y, cs.y * q.x + cs.x * q.y), at = iPit.xy + off; Soil g = soilAt(at), mid = soilAt(iPit.xy);
  vN = normalize(vec3(cs.x * n.x - cs.y * n.z, n.y, cs.y * n.x + cs.x * n.z)); if (vN.y > 0.9) vN = g.n; vSky = mid.sky; vP = vec3(at.x + uCam.x, h, at.y + uCam.z); float d = length(vec3(at.x, g.y, at.y)); vFade = 1.0 - smoothstep(0.75 * uEnd, uEnd, d);
  gl_Position = vVP * vec4(at.x, g.y + h, at.y, 1.0);
}`;
export const PIT_FS = `${COMMON}${GBUFFER_OUT}
in vec3 vP; in vec3 vN; flat in float vSoil; flat in float vSky; flat in float vFade;
void main() {
  if (ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)) >= vFade) discard;
  Surface s = surface(); float a = vnoise(vP.xz * 31.0), b = vnoise(vP.xz * 7.0), far = saturate(length(fwidth(vP.xz)) * 20.0);
  if (vSoil > 0.5) { s.albedo = vec3(0.105, 0.080, 0.058) * mix(0.55 + 0.6 * a + 0.35 * b, 1.0, far); s.normal = normalize(vN + vec3(dFdx(a), 0.0, dFdy(a)) * 0.8 * (1.0 - far)); s.rough = 0.95; s.ao = 0.85; }
  else { s.albedo = vec3(0.235, 0.228, 0.215) * mix(0.75 + 0.35 * a + 0.2 * b, 1.05, far); s.normal = normalize(vN); s.rough = 0.8; }
  s.sky = vSky; writeSurface(s);
}`;
