// The ground of the detailed city: streets, pavements, parks, yards, quays, water, bridges.
// Mesh: pipeline/pack_ground.py.  What each surface looks like: pipeline/ground_look.py, exported as "looks" in city/index.json.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { WATER } from '../render/water.js';
import { PLACE, SKYVIS } from './shaders.js';
import { LAWN } from './grass_shaders.js';
import { MARKS_GLSL } from './marks.js';
import { pavingGlsl } from './paving.js';

const LOOKS = 64;                                                  // size of the uniform array

export const GROUND_ATTRIBS = { aPos: 0, aY: 1, aN: 2, aK: 3, aQ: 4 };
export const GROUND_LAYOUT = (gl) => [{ loc: 0, size: 2, type: gl.SHORT }, { loc: 1, size: 1, type: gl.UNSIGNED_SHORT, offset: 4 }, { loc: 2, size: 2, type: gl.BYTE, offset: 6 }, { loc: 3, size: 2, type: gl.UNSIGNED_BYTE, offset: 8, integer: true }, { loc: 4, size: 1, type: gl.UNSIGNED_SHORT, offset: 10, integer: true }];

// aK: class, kind (bits 0-1: 0 surface, 1 vertical face, 2 underside; bit 2: bridge); aQ: surface: look | direction << 8, vertical face: cm above its lower edge
export const GROUND_VS = `${COMMON}${PLACE}
in vec2 aPos; in float aY; in vec2 aN; in uvec2 aK; in uint aQ;
#ifndef DEPTH_ONLY
out vec3 vP; out vec3 vN; out float vUp; flat out float vLayer; flat out ivec4 vK;
#endif
void main() {
  vec3 p = vec3(aPos.x * XY, aY * CM, aPos.y * XY);
  gl_Position = vVP * vec4(p + uOrigin, 1.0);
#ifndef DEPTH_ONLY
  vP = p; vec2 n = aN / 127.0; uint side = aK.y & 3u;
  vN = side == 2u ? vec3(0.0, -1.0, 0.0) : side == 1u ? normalize(vec3(n.x, 0.0, n.y)) : normalize(vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y));
  vLayer = uLayer; vUp = side == 1u ? float(aQ) * CM : 0.0; vK = ivec4(aK.x, side, aK.y >> 2u, aQ);
#endif
}`;

export const groundFs = (index, materials) => `${COMMON}${GBUFFER_OUT}${materials}${LAWN}
in vec3 vP; in vec3 vN; in float vUp; flat in float vLayer; flat in ivec4 vK;
${SKYVIS}${WATER}
uniform vec2 uCentre;                                              // of the region, in the world
uniform vec4 uLook[${LOOKS}];                                       // colour (linear mean) | texture layer * 4 + mode
${Object.entries(index.ground).map(([k, v]) => `#define G_${k.toUpperCase()} ${v}`).join('\n')}
${index.looks.map((l, i) => `#define L_${l.name.toUpperCase()} ${i}`).join('\n')}
${MARKS_GLSL}
struct Skin { vec3 colour; float rough; vec2 slope; float height; };   // slope along x and z of the world

Skin skin(int look, vec2 p, float angle, vec2 dx, vec2 dy) {
  vec4 L = uLook[look]; int layer = int(L.w) >> 2, mode = int(L.w) & 3; vec2 e = vec2(cos(angle), sin(angle));   // direction of the pattern: east, north
  // metres along (e) and across the pattern; the world has z to the south
  mat2 R = mat2(e.x, -e.y, -e.y, -e.x); vec2 q = R * p; Material m; if (mode == 0) m = material(layer, q, R * dx, R * dy); else m = materialFree(layer, q, R * dx, R * dy);
  return Skin(L.rgb * m.colour, m.rough, R * m.slope, m.height);              // R is its own inverse
}
Skin blend(Skin a, Skin b, float k) { return Skin(mix(a.colour, b.colour, k), mix(a.rough, b.rough, k), mix(a.slope, b.slope, k), mix(a.height, b.height, k)); }
${pavingGlsl(index.looks)}
// Rock on a slope: seen from above its picture would be drawn out along the fall, so steep faces take it from the side, from the south or from the east.
Skin cliff(vec2 w, float y, vec3 n, vec2 dx, vec2 dy) {
  float steep = smoothstep(0.80, 0.68, n.y); Skin a = Skin(vec3(0.0), 1.0, vec2(0.0), 0.0); if (steep < 1.0) a = skin(L_ROCK, w, 0.0, dx, dy);
  if (steep <= 0.0) return a;
  bool east = abs(n.x) > abs(n.z); vec2 along = east ? vec2(0.0, 1.0) : vec2(1.0, 0.0), q = vec2(dot(w, along), y); float up = dFdx(y), vp = dFdy(y);
  vec4 L = uLook[L_ROCK]; Material m = materialFree(int(L.w) >> 2, q, vec2(dot(dx, along), up), vec2(dot(dy, along), vp));
  float shade = (0.50 + 0.75 * vnoise(q * vec2(0.45, 0.17))) * (0.72 + 0.56 * vnoise(q * vec2(0.22, 1.10) + 3.0));      // gullies that run down and beds of stone that run across; from afar only they are seen
  return blend(a, Skin(L.rgb * m.colour * shade, m.rough, along * m.slope.x - normalize(n.xz) * m.slope.y, m.height), steep);
}

// Share of the lying snow that wheels and feet take away: streets are slush, on pavements people tread paths, parks and yards stay white.
float trodden(int k, vec2 w, float mid) {
  float broad = vnoise(w * 0.47 + 5.0);
  if (k == G_ROAD || k == G_PARKING || k == G_BRIDGE_DECK || k == G_TRAM_PAVED) return (k == G_PARKING ? 0.40 : 0.62) + 0.45 * (broad - 0.5) + 0.3 * (mid - 0.5);
  if (k == G_SIDEWALK || k == G_PLAZA || k == G_SETTS || k == G_PATH || k == G_STAIRS) return max(0.0, 0.34 + 0.7 * (broad - 0.5) + 0.35 * (mid - 0.5));
  return 0.0;
}

void main() {
  Surface s = surface(); s.normal = normalize(vN); s.sky = skyVis(vP.xz); int k = vK.x; vec2 w = vP.xz + uCentre, dx = dFdx(w), dy = dFdy(w); float px = max(length(dx), length(dy));
  if (vK.y == 0) {
    int look = vK.w & 255; float angle = float(vK.w >> 8) * (PI / 256.0);
    if (look == L_WATER) { s.albedo = uLook[look].rgb; s.rough = 0.1; water(s, w, px); writeSurface(s); return; }
    float slow = vnoise(w * 0.031), mid = vnoise(w * 0.21), quick = vnoise(w * 1.3); Skin a; bool green = look == L_GRASS || look == L_MEADOW || look == L_VERGE || look == L_SCRUB;
    if (look == L_YARD || look == L_GARDEN || look == L_CEMETERY) {   // grass with trodden and paved places
      a = skin(L_GRASS, w, 0.0, dx, dy); a.colour *= lawn(uLook[L_GRASS].rgb, w).rgb / uLook[L_GRASS].rgb * mix(vec3(1.0), uLook[look].rgb / uLook[L_GRASS].rgb, 0.5);
      float bare = trodden(w, mid, quick) * (look == L_GARDEN ? 0.5 : 1.0);
      if (bare > 0.0) a = blend(a, skin(slow > 0.5 ? L_DIRT : L_GRAVEL_FINE, w, 0.0, dx, dy), bare);
    } else if (look == L_MASONRY) {
      // Banks and walls: seen from above the stones would be drawn out along the fall, so on steep faces their courses are counted by the altitude, and on the level shoulders above and below by the way across.
      // How steep the face itself is: the normals of the corners come from the terrain around it and hide a narrow bank
      vec3 t = vec3(cos(angle), 0.0, -sin(angle)), b = vec3(-t.z, 0.0, t.x), px3 = dFdx(vP), py3 = dFdy(vP); float up = px3.y, vp = py3.y, steep = smoothstep(0.80, 0.66, abs(normalize(cross(px3, py3)).y)); vec3 n = s.normal; a = Skin(vec3(0.0), 0.0, vec2(0.0), 0.0);
      for (int i = 0; i < 2; i++) {                                 // both only where one goes over into the other
        float k = i == 0 ? steep : 1.0 - steep; if (k <= 0.0) continue;
        vec2 q = vec2(dot(w, t.xz), i == 0 ? vP.y : dot(w, b.xz)), qx = vec2(dot(dx, t.xz), i == 0 ? up : dot(dx, b.xz)), qy = vec2(dot(dy, t.xz), i == 0 ? vp : dot(dy, b.xz)); Material m = material(MAT_LIMESTONE_ROUGH, q, qx, qy);
        float weeds = smoothstep(0.62, 0.72, 0.6 * vnoise(q * vec2(0.45, 0.9)) + 0.4 * quick) * (1.0 - uSeason.z * 0.5) * 0.75;
        a = Skin(a.colour + k * mix(uLook[look].rgb * m.colour, lawn(uLook[L_SCRUB].rgb, w).rgb, weeds), a.rough + k * max(m.rough, 0.6), vec2(0.0), a.height + k * m.height);
        s.normal = normalize(mix(s.normal, bump(n, t, i == 0 ? vec3(0, 1, 0) : b, m.slope), k));
      }
    } else if (look == L_COURT) a = skin(slow < 0.45 ? L_CONCRETE : slow < 0.75 ? L_ASPHALT_WALK : L_KERAMIT, w, 0.0, dx, dy);
    else if (ownPaving(look)) a = paving(look, w, dx, dy);          // famous squares
    else {
      a = skin(look, w, angle, dx, dy);
      if (look == L_ASPHALT) {                                      // repaired stretches and old, bleached ones
        float old = smoothstep(0.52, 0.6, slow + 0.12 * (mid - 0.5)); if (old > 0.0) { Material m = material(MAT_ASPHALT_PATCHED, w, dx, dy); a = blend(a, Skin(uLook[look].rgb * 1.12 * m.colour, m.rough, vec2(m.slope.x, -m.slope.y), m.height), old); }
      }
      if (green) a.colour *= lawn(uLook[look].rgb, w).rgb / uLook[look].rgb;    // season and patches, the same as for the blades (grass.js)
      if (look == L_FOREST) a = blend(a, skin(L_MEADOW, w, 0.0, dx, dy), 0.75 * smoothstep(0.35, 0.60, mid) * uSeason.x);
      // Where woods and scrub are steeper than about 35 degrees the rock comes through, as on the river side of Gellert hill; a lawn steeper than 55 degrees is the side of a wall.
      bool wild = look == L_FOREST || look == L_SCRUB; float bare = wild ? smoothstep(0.84, 0.70, s.normal.y) : look == L_ROCK ? 1.0 : green ? smoothstep(0.62, 0.52, s.normal.y) : 0.0;
      if (bare > 0.0 && wild) bare *= smoothstep(0.49, 0.56, 0.5 * (vnoise(vec2(w.x, vP.y) * 0.21) + vnoise(vec2(w.y, vP.y) * 0.21 + 7.0)));
      if (bare > 0.0) a = blend(a, cliff(w, vP.y, s.normal, dx, dy), bare);
    }
    if (!green) a.colour *= (0.84 + 0.32 * mid) * (0.93 + 0.14 * quick);   // stains and wear
    if (look == L_ASPHALT || look == L_ASPHALT_WALK) a.slope *= 0.5;    // wheels and feet have worn it flat; with the full relief of the scan it looks like broken stone
    s.albedo = a.colour; s.rough = green || look == L_YARD || look == L_GARDEN || look == L_CEMETERY || look == L_FOREST ? 1.0 : min(a.rough, 0.98); if (look != L_MASONRY) marks(s, a.slope, w, dx, dy, px, vK.z, a.height, 0.6 * mid + 0.4 * slow); vec3 n = s.normal; s.normal = normalize(n + vec3(a.slope.x, 0.0, a.slope.y));
    if (uWeather.y > 0.0) s.bare = trodden(k, w, mid);
    s.bare = max(s.bare, s.metal);                                 // rails and lids keep neither snow nor water
  } else if (vK.y == 2) { s.albedo = uLook[L_BRIDGE].rgb * (0.8 + 0.4 * vnoise(w * 0.7)); s.rough = 0.9; s.sky = 0.35 * s.sky; }
  else {                                                           // kerbs, quays, sides of bridges
    vec3 t = vec3(-s.normal.z, 0.0, s.normal.x); vec2 q = vec2(dot(vec3(w.x, 0.0, w.y), -t), vUp), qx = dFdx(q), qy = dFdy(q); int layer = MAT_GRANITE; vec3 c = uLook[L_KERB].rgb; float joint = 1.0;
    if (k == G_QUAY) { layer = MAT_LIMESTONE_ROUGH; c = uLook[L_QUAY].rgb * mix(0.55, 1.0, smoothstep(1.2, 2.6, q.y)); }
    else if (k == G_BRIDGE_DECK) { layer = MAT_CONCRETE_ROUGH; c = uLook[L_BRIDGE].rgb; }
    else { float x = abs(fract(q.x) - 0.5); joint = 1.0 - 0.5 * smoothstep(0.012 + px, 0.0, 0.5 - x) * saturate(1.0 - px * 12.0); }
    Material m = material(layer, q, qx, qy); s.albedo = c * m.colour * joint * (0.85 + 0.3 * vnoise(q * 0.8)); s.rough = max(m.rough, 0.6); s.normal = bump(s.normal, -t, vec3(0, 1, 0), m.slope);
  }
  writeSurface(s);
}`;

// Sets the table of looks once, when the program is ready.
export function setLooks(gpu, prog, looks) {
  if (looks.length > LOOKS) throw new Error(`${looks.length} looks of the ground, only ${LOOKS} fit`);
  const a = new Float32Array(LOOKS * 4); looks.forEach((l, i) => a.set([...l.colour, Math.max(l.layer, 0) * 4 + l.mode], i * 4));
  const u = gpu.use(prog); gpu.gl.uniform4fv(u.uLook, a);
}
