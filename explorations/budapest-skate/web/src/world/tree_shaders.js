// Shaders of the trees.  Three ways to draw one tree, from near to far:
//   mesh      tubes of bark and cards with pictures of twigs (tree_unpack.js explains the corners), two levels of detail
//   picture   a rectangle with one of 16 views of the tree, made in the browser from the lighter mesh (tree_impostors.js)
//   shade     the same for shadow maps: a rectangle across the sunlight with the outline of the tree as the sun sees it
import { COMMON, GBUFFER_OUT_DOTS as GBUFFER_OUT } from '../core/glsl.js';
import { HEDGE, LEAN_GLSL, BEND_GLSL } from './tree_field.js';

export const VIEWS = [[0, 8], [35, 5], [68, 3]];                   // height of the eye in degrees, number of directions around the tree
export const GRID = 4;                                             // pictures of one shape stand in 4 x 4 cells
export const TURNS = 2;                                            // outlines for the sun stand in 2 x 2 cells, a quarter turn apart
export const HEDGE_TALL = 5;                                       // hedges are long and cheap: their level of detail is that of a tree so many times higher
const RAD = Math.PI / 180;

// ---- look of a species on this day: one row of a small texture, written by tree_models.js ----
const LOOK = `
uniform highp sampler2D tLook;
struct Look { vec3 leaf, fallA, fallB, barkA, barkB; float leaves, autumn, under, leafLayer, bareLayer, barkLayer; };
Look lookOf(int i) {
  vec4 a = texelFetch(tLook, ivec2(0, i), 0), b = texelFetch(tLook, ivec2(1, i), 0), c = texelFetch(tLook, ivec2(2, i), 0), d = texelFetch(tLook, ivec2(3, i), 0), e = texelFetch(tLook, ivec2(4, i), 0), f = texelFetch(tLook, ivec2(5, i), 0);
  return Look(a.rgb, b.rgb, c.rgb, d.rgb, e.rgb, a.w, b.w, c.w, d.w, e.w, f.x);
}
// Light that arrives at a place in the crown: computed with all leaves on; a bare crown lets most of it through.
float lightIn(float open, float leaves) { return mix(0.62 + 0.38 * open, open, leaves); }
// Neighbours of the same species are never quite at the same day: each tree has its own share of leaves and autumn.
float leavesOf(Look l, float seed) { return saturate(l.leaves + (fract(seed * 17.3) - 0.5) * 0.9 * l.leaves * (1.0 - l.leaves) * 2.0); }
vec3 leafColour(Look l, float seed, float one) {
  float own = fract(seed * 7.7), p = l.autumn <= 0.0 ? 0.0 : saturate(l.autumn * 1.35 - 0.35 + (own - 0.5) * 0.8 + (one - 0.5) * 0.45);
  vec3 c = mix(l.leaf, mix(l.fallA, l.fallB, smoothstep(0.25, 0.75, fract(seed * 5.1) * 0.6 + one * 0.4)), p);
  return c * (0.88 + 0.24 * one) * (0.90 + 0.20 * fract(seed * 3.3));
}
`;

const TURN = `
vec3 turn(vec3 p, vec2 cs) { return vec3(cs.x * p.x + cs.y * p.z, p.y, cs.x * p.z - cs.y * p.x); }
float skyAt(float street, float height) { return mix(street, 1.0, smoothstep(0.0, 22.0, height) * 0.85); }     // the crown rises out of the street
`;

// Wind: the whole tree leans, limbs swing, twigs flutter.  p: place in the tree (world directions), h: height of the tree
const WIND = `
uniform vec4 uWindDir;                                             // x, z: direction; z: seconds since the last frame
vec3 wind(vec3 p, float h, float sway, float phase, float seed, float t) {
  float w = uWeather.w, a = t * 0.9 + seed * 40.0 + dot(p.xz, uWindDir.xy) * 0.08, gust = 0.55 + 0.3 * sin(a) + 0.15 * sin(a * 2.7 + 1.0), up = saturate(p.y / h);
  vec3 o = vec3(uWindDir.x, 0.0, uWindDir.y) * (w * gust * (0.018 * h * up * up + 0.16 * sway));
  float b = t * (1.6 + fract(phase * 3.7)) + phase * 6.2831853;
  return o + vec3(sin(b), 0.55 * sin(b * 1.31 + 2.0), sin(b * 0.83 + 4.0)) * (w * sway * (0.05 + 0.07 * gust));
}
`;

export const MESH_ATTRIBS = { aPos: 0, aDir: 1, aInfo: 2, aMore: 3, iPos: 4, iSize: 5, iLook: 6 };
const EXPAND = `
in vec4 aPos, aDir, aInfo; in uvec4 aMore;
uniform float uBox;                                                // side of the model's box in metres
uniform vec2 uDense;                                               // share of leaves and of bare twigs that is drawn (below 1 in the light mesh, see balance() in pipeline/trees/build.py)
const float BARK = 1.1;                                            // metres of trunk on one bark picture
#define IS_WOOD ((aMore.z & 16u) != 0u)
vec3 inModel() { return (aPos.xyz - vec3(0.5, 0.06, 0.5)) * uBox; }
// Corner of a card: base point, twig direction a, card normal f, eye direction; writes the axes of the card
vec3 cardCorner(float size, vec3 a, inout vec3 f, vec3 eye, float follow, out vec3 side, out vec2 uv, out float under) {
  float s = dot(f, eye) < 0.0 ? -1.0 : 1.0; under = s < 0.0 ? 1.0 : 0.0;
  vec3 q = eye - a * dot(eye, a); f = normalize(mix(f * s, q / max(length(q), 1e-3), follow)); f = normalize(f - a * dot(a, f)); side = cross(a, f);
  int c = int(aMore.z & 3u), cell = int(aMore.z >> 2u) & 3; vec2 e = vec2(c == 1 || c == 2 ? 1.0 : 0.0, c > 1 ? 1.0 : 0.0);
  vec2 at = vec2((cell & 1) == 1 ? 1.0 : 0.0, cell < 2 ? 1.0 : 0.0);                      // cells: two below, two above (pipeline/trees/twigs.py)
  uv = (at + mix(vec2(0.006), vec2(0.994), vec2(e.x, 1.0 - e.y))) * 0.5;
  return a * (size * e.y) + side * (size * (e.x - 0.5));
}
`;

// ---- mesh ----
export const MESH_VS = `${COMMON}${LOOK}${TURN}${WIND}${EXPAND}${BEND_GLSL}
in vec4 iPos, iSize, iLook;                                        // place relative to the camera, turn | width, height as shares of the model; share drawn, seed | species + 256 * sky in 255ths, lean to x, height, lean to z
uniform vec3 uShift, uEyeDir;                                      // camera minus origin of the view; in shadow maps: direction to the sun
uniform vec2 uThin;                                                // smallest radius of wood: metres, and metres per metre of distance
out vec2 vUv; flat out float vLayer; out float vCover; flat out float vFade;
#ifndef DEPTH_ONLY
out vec3 vN, vT, vB, vNow, vOld; out float vAo; flat out vec3 vLeaf, vBarkA, vBarkB; flat out vec4 vMore; out float vSky;
#endif
void main() {
  vec2 cs = vec2(cos(iPos.w), sin(iPos.w)); vec3 S = vec3(iSize.x, iSize.y, iSize.x);
  Look l = lookOf(int(iLook.x) & 255); float seed = iSize.w, h = iLook.z, sway = float(aMore.x) / 255.0 * h * 0.35, phase = float(aMore.y) / 255.0 + seed;
  vec3 at = turn(inModel() * S, cs); at.xz += iLook.yw * leanAt(at.y, h); vec3 p = iPos.xyz + at + wind(at, h, sway, phase, seed, uCam.w), a = turn(octDecode(aDir.xy), cs), f = turn(octDecode(aDir.zw), cs), n, t, b;
  vec3 before = wind(at, h, sway, phase, seed, uCam.w - uWindDir.z) - wind(at, h, sway, phase, seed, uCam.w); float dist = length(p);
  vCover = 1.0; vFade = iSize.z;
#ifdef DEPTH_ONLY
  vec3 eye = uEyeDir;
#else
  vec3 eye = -p / dist;
#endif
  if (IS_WOOD) {
    float r = aPos.w * uBox * 0.25 * iSize.x, least = uThin.x + uThin.y * dist; vCover = min(1.0, r / least); r = max(r, least);
    n = f; b = a; t = cross(a, f); p += f * r;
    vUv = vec2(aInfo.w * float(aMore.w), (aInfo.x + aInfo.y * 256.0) * 255.0 * 0.005 / BARK); vLayer = l.barkLayer;
#ifndef DEPTH_ONLY
    vMore = vec4(1.0, 0.0, seed, 0.0); vLeaf = vec3(0.0); vAo = lightIn(0.35 + 0.65 * aInfo.z, l.leaves);
#endif
  } else {
    float under, size = aPos.w * uBox * 0.5 * (iSize.x + iSize.y), order = aInfo.w, w = uWeather.w, k = uCam.w * 5.0 + phase * 50.0;
    a = normalize(a + vec3(sin(k), sin(k * 1.3 + 1.0), sin(k * 0.8 + 2.0)) * 0.10 * w);
    vCover = smoothstep(0.02, 0.30, abs(dot(f, eye))) * 0.999 + 0.001; p += cardCorner(size, a, f, eye, 0.45, t, vUv, under); b = a;
    bool leafy = order * 0.98 < leavesOf(l, seed); vLayer = leafy ? l.leafLayer : l.bareLayer; vCover *= leafy ? uDense.x : uDense.y;
#ifndef DEPTH_ONLY
    n = turn(octDecode(aInfo.xy), cs); vMore = vec4(0.0, mix(1.0, l.under, under), seed, fract(order * 57.3 + phase)); vLeaf = leafColour(l, seed, fract(order * 13.7)); vAo = lightIn(0.22 + 0.9 * aInfo.z, l.leaves);
#endif
  }
  gl_Position = vVP * vec4(p + uShift, 1.0);
#ifndef DEPTH_ONLY
  vN = n; vT = t; vB = b; vBarkA = l.barkA; vBarkB = l.barkB; vSky = skyAt(float(int(iLook.x) >> 8) / 255.0, at.y);
  vec4 now = uVPNow * vec4(p, 1.0), old = uVPPrev * vec4(p + before, 1.0); vNow = now.xyw; vOld = old.xyw;
#endif
}`;

// Brighter leaves are also more yellow.  Leaves have a skin of wax: in the shade much of what one sees of them is the reflected sky.
const LEAF_LIGHT = `
const float LEAF_ROUGH = 0.72;
vec3 leafLight(vec3 c, float shade) { return c * mix(vec3(0.88, 0.97, 1.05), vec3(1.10, 1.03, 0.82), saturate(shade - 0.4)) * shade; }
`;

// The light pass lays snow on everything that faces up.  Bare twigs are too thin for that: here each one gets it on its upper side; up = how far this side looks up, seen from afar the mean.
const SNOW_LIGHT = `
// Young shoots are darker than the limbs that carry them; without that a bare crown is a pale haze.  b: brightness in the pictures, below 0.08 twigs, up to 0.2 limbs.
float twigLight(float b) { return 0.15 + 5.0 * b; }
vec3 snowOnTwig(vec3 c, float up) { return mix(c, vec3(0.80, 0.84, 0.88), uWeather.y * smoothstep(0.05, 0.45, up + 0.22)); }
`;

// Coverage of the twig pictures: sharp edges near by, true shares far away, so that crowns keep their density at every distance.
const COVER = `
uniform sampler2DArray tTwig;                                      // coverage, brightness (wood below 0.2, leaves above 0.3)
float cover(float a, vec2 uv) { vec2 d = fwidth(uv) * float(textureSize(tTwig, 0).x); float k = saturate(log2(max(d.x, d.y)) + 1.0); return mix(saturate((a - 0.5) * 3.0 / max(max(d.x, d.y), 0.35) + 0.5), a, k); }
#define NOISE ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0))
// Two levels of detail share the pixels while one replaces the other: the first keeps the pixels with little noise (f = its share), the second the rest (f = minus its share).
// Returns the noise spread over 0..1 again for the edges of the leaves, shifted by own so that leaves behind each other cover different pixels; 2 = pixel of the other level.
float mine(float f, float n, float own) { float k = max(abs(f), 1e-3); n = (f >= 0.0 ? n : n - 1.0 - f) / k; return n < 0.0 || n >= 1.0 ? 2.0 : fract(n + own); }
`;

export const MESH_FS = `${COMMON}${GBUFFER_OUT}${LEAF_LIGHT}${SNOW_LIGHT}${COVER}
layout(location = 4) out vec2 vel;
in vec2 vUv; flat in float vLayer; in float vCover; flat in float vFade; in vec3 vN, vT, vB, vNow, vOld; in float vAo; flat in vec3 vLeaf, vBarkA, vBarkB; flat in vec4 vMore; in float vSky;
uniform sampler2DArray tTwigN;
void main() {
  float noise = mine(vFade, NOISE, vMore.w); if (noise > 1.0) discard;
  vec2 c = texture(tTwig, vec3(vUv, vLayer)).rg, m = texture(tTwigN, vec3(vUv, vLayer)).rg * 2.0 - 1.0; bool wood = vMore.x > 0.5;
  if (noise >= (wood ? 1.0 : cover(c.r, vUv)) * vCover) discard;
  Surface s = surface(); vec3 T = normalize(vT), B = normalize(vB);
  if (wood) {
    s.normal = normalize(normalize(vN) * 1.0 + (T * m.x + B * m.y) * 1.1); s.albedo = mix(vBarkA, vBarkB, c.g * c.g) * (0.72 + 0.4 * c.g); s.rough = 0.9; s.ao = vAo * (0.55 + 0.45 * smoothstep(0.1, 0.5, c.g));
  } else {
    float leaf = smoothstep(0.2, 0.3, c.g), shade = max(0.0, c.g - 0.3) / 0.7 * 1.6;
    vec3 eye = -normalize(relPos(gl_FragCoord.xy * uRes.zw, gl_FragCoord.z));                // thin twigs are round: the side that one sees faces the eye, wherever they stand in the crown
    s.normal = normalize(mix(eye * 0.7, normalize(vN) * 0.67, leaf) + (T * m.x + B * m.y));
    s.albedo = mix(snowOnTwig(mix(vBarkA, vBarkB, 0.35) * twigLight(c.g * 0.6), (T * m.x + B * m.y).y), leafLight(vLeaf, shade) * vMore.y, leaf); s.rough = mix(0.92, LEAF_ROUGH, leaf); s.ao = min(1.0, vAo * mix(0.9, 0.55 + 0.45 * shade, leaf)); s.model = leaf > 0.5 ? MODEL_FOLIAGE : MODEL_STANDARD;
  }
  s.sky = vSky; writeSurface(s); vel = (vNow.xy / vNow.z - vOld.xy / vOld.z) * 0.5;
}`;

export const MESH_DEPTH_FS = `${COMMON}${COVER}
in vec2 vUv; flat in float vLayer; in float vCover; flat in float vFade;
void main() { float n = hash12(gl_FragCoord.xy); if (n >= cover(texture(tTwig, vec3(vUv, vLayer)).r, vUv) * vCover) discard; }`;

// ---- pictures ----
// Size of a shape: x half height, y half width, z height of the model, w radius of its crown.  A picture shows it from the side by (width, half height * cos + width * sin).
const SHAPE = `
uniform highp sampler2D tShape;
uniform highp usampler2D tTrees;
${LEAN_GLSL}
${BEND_GLSL}
struct Tree { vec3 foot; float h, r, seed, yaw, sky; vec2 lean; int look, set, flags; };
Tree treeAt(int i, vec3 corner) {
  uvec4 t = texelFetch(tTrees, ivec2(i & 1023, i >> 10), 0); Tree o;
  o.foot = corner + vec3(float(t.x & 65535u) * ${128 / 65536}, float(t.y & 65535u) * 0.01, float(t.x >> 16) * ${128 / 65536}); o.h = float((t.y >> 16) & 255u) * 0.2; o.r = float(t.y >> 24) * 0.1;
  o.look = int(t.z & 255u); o.set = int((t.z >> 8) & 255u); o.yaw = float((t.z >> 16) & 255u) * ${Math.PI / 128}; o.seed = float(t.z >> 24) / 255.0; o.sky = float(t.w & 255u) / 255.0; o.flags = int((t.w >> 8) & 3u); o.lean = leanOf(t.w);
  return o;
}
in vec4 iBlock, iRank;                                             // corner of the tile minus origin of the view, first tree | trees in this block, rank of the first, 1 / trees of the tile, share drawn
// Fewer trees far away, the rest a little wider so that the wood stays closed.  Returns the size of this tree, 0 = not drawn.
float share(int q) { float rank = (iRank.y + float(q)) * iRank.z, s = iRank.w; return s >= 1.0 ? 1.0 : smoothstep(0.0, 0.08, s - rank) * mix(1.0, sqrt(1.0 / s), 0.8); }
const vec2 CORNER[5] = vec2[5](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, 1), vec2(0, 0));
// How far a point of the picture, y above its middle, stands beside the tree when that leans: as far as the axis of the tree there.  Seen from high above, the axis is short in the picture, and the crown moves as a whole.
vec3 aside(Tree t, float hh, float y, float el) { float s = leanAt(hh + y / max(cos(el), 0.5), t.h); return vec3(t.lean.x * s, 0.0, t.lean.y * s); }
// Row of the picture (0..1) for a height y above the middle of the tree, for a picture taken from the height el, so that foot and top fit exactly.
vec2 rows(float hh, float rr, float el, vec2 real) {               // real: heights of foot and top as they appear now -> scale and offset
  float c = cos(el), s = sin(el), H = hh * c + rr * s, a = (-hh * c / H) * 0.5 + 0.5, b = 1.0; return vec2((b - a) / (real.y - real.x), a - real.x * (b - a) / (real.y - real.x));
}
`;

const RINGS = VIEWS.map(([el]) => (el * RAD).toFixed(5));
export const PICTURE_VS = `${COMMON}${LOOK}${TURN}${SHAPE}
uniform vec3 uEye; uniform vec4 uLod;                              // camera minus origin of the view; distance / height at which pictures begin and are alone; distances between which they end
out vec2 vU; out vec2 vV; flat out ivec4 vCell; flat out vec4 vMix; flat out vec3 vRight, vUp, vOut, vLeaf, vLeaf2, vBark; flat out vec4 vMore; out vec3 vHigh;
const float EL[3] = float[3](${RINGS}); const int COUNT[3] = int[3](${VIEWS.map((v) => v[1])}); const int FIRST[3] = int[3](${VIEWS.map((_, i) => VIEWS.slice(0, i).reduce((s, v) => s + v[1], 0))});
ivec2 around(int ring, float turnTo, out float f) { float n = float(COUNT[ring]), x = fract(turnTo / 6.2831853) * n; int i = int(x); f = x - float(i); return FIRST[ring] + ivec2(i, i + 1 >= COUNT[ring] ? 0 : i + 1); }
void main() {
  int q = gl_VertexID / 5, corner = gl_VertexID % 5; gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vU = vV = vec2(0.0); vCell = ivec4(0); vMix = vec4(0.0); vRight = vUp = vOut = vLeaf = vLeaf2 = vBark = vHigh = vec3(0.0); vMore = vec4(0.0);
  if (q >= int(iRank.x)) return;
  Tree t = treeAt(int(iBlock.w) + q, iBlock.xyz); vec4 shape = texelFetch(tShape, ivec2(t.set, 0), 0); float grow = share(q); if (grow <= 0.0) return;
  vec3 mid = t.foot + vec3(0.0, t.h * 0.5, 0.0), to = uEye - mid; float d = length(to), show = smoothstep(uLod.x, uLod.y, d / (t.look >= ${HEDGE} ? t.h * ${HEDGE_TALL}.0 : t.h)) * (1.0 - smoothstep(uLod.z, uLod.w, d)); if (show <= 0.0) return;
  float sr = t.r / shape.w * grow, sy = t.h / shape.z * mix(1.0, grow, 0.5), hh = shape.x * sy, rr = shape.y * sr; mid.y = t.foot.y + hh;
  vec3 D = to / d, R = normalize(vec3(D.z, 0.0, -D.x) + vec3(1e-5, 0.0, 0.0)), U = cross(D, R); float el = asin(clamp(D.y, -1.0, 1.0)), e = abs(el), H = hh * cos(e) + rr * sin(e);
  vec2 c = CORNER[corner], real = vec2(-hh * cos(e), H); float y = c.y * H;
  vec3 p = mid + R * (c.x * rr) + U * y + aside(t, hh, y, e); if (corner == 4) p = mix(p, uEye, min(0.5, 0.8 * rr / d));      // the middle stands out towards the eye, so that light and shadow fall on a round crown
  gl_Position = vVP * vec4(p, 1.0);
  // two rings of views around the height of the eye, two neighbours on each
  int r0 = e < EL[1] ? 0 : 1, r1 = min(r0 + 1, 2); float az = atan(D.z, D.x) + t.yaw, f0, f1; ivec2 a0 = around(r0, az, f0), a1 = around(r1, az, f1);
  vCell = ivec4(a0, a1); vMix = vec4(f0, f1, smoothstep(0.25, 0.75, saturate((e - EL[r0]) / (EL[r1] - EL[r0]))), show);
  vec2 k0 = rows(shape.x, shape.y, EL[r0], real), k1 = rows(shape.x, shape.y, EL[r1], real); vU = vec2(c.x * 0.5 + 0.5, float(t.set)); vV = vec2(y * k0.x + k0.y, y * k1.x + k1.y);
  Look l = lookOf(t.look); vRight = R; vUp = U; vOut = D; vLeaf = leafColour(l, t.seed, 0.25); vLeaf2 = leafColour(l, t.seed, 0.75); vBark = mix(l.barkA, l.barkB, 0.35);
  vHigh = vec3((y * cos(e) + hh) / (2.0 * hh), skyAt(t.sky, hh + y), c.x); vMore = vec4(float(t.flags & 1), t.seed, rr, hh);
}`;

const CELLS = `
uniform sampler2DArray tView, tViewN;                              // coverage, coverage x brightness | normal seen from the eye, light that arrives
vec3 cellUv(int cell, vec2 p, float layer) { vec2 e = vec2(1.0 / ${GRID * 128}.0); return vec3((vec2(float(cell & 3), float(cell >> 2)) + clamp(p, e * 2.0, 1.0 - e * 2.0)) * ${1 / GRID}, layer); }
`;
export const PICTURE_FS = `${COMMON}${GBUFFER_OUT}${LEAF_LIGHT}${SNOW_LIGHT}${CELLS}${COVER}
in vec2 vU; in vec2 vV; flat in ivec4 vCell; flat in vec4 vMix; flat in vec3 vRight, vUp, vOut, vLeaf, vLeaf2, vBark; flat in vec4 vMore; in vec3 vHigh;
void main() {
  float n3 = mine(-vMix.w, NOISE, vMore.y); if (n3 > 1.0) discard;
  // The dots that choose one of the four pictures around the eye are others than those that decide whether there is a leaf: made from the same number they made crowns thinner or thicker between two pictures, and restless in flight.
  float n1 = ign(gl_FragCoord.yx + 5.588238 * mod(uMisc.x, 64.0) + 31.0 * vMore.y); bool high = n1 < vMix.z; float n2 = high ? n1 / max(vMix.z, 1e-3) : (n1 - vMix.z) / max(1.0 - vMix.z, 1e-3); vec2 side = smoothstep(0.3, 0.7, vMix.xy); ivec2 k = high ? vCell.zw : vCell.xy; float v = high ? vV.y : vV.x;
  int cell = n2 < (high ? side.y : side.x) ? k.y : k.x; if (v < 0.0 || v > 1.0) discard;
  vec3 at = cellUv(cell, vec2(vU.x, v), vU.y); vec2 g = vec2(${1 / GRID}) * vec2(dFdx(vU.x), dFdy(high ? vV.y : vV.x));
  vec2 c = textureGrad(tView, at, vec2(g.x, 0.0), vec2(0.0, g.y)).rg; if (n3 >= c.r) discard;
  vec3 m = textureGrad(tViewN, at, vec2(g.x, 0.0), vec2(0.0, g.y)).rgb; vec2 nn = m.rb * 2.0 - 1.0;
  float b = c.g / max(c.r, 0.004), leaf = smoothstep(0.2, 0.3, b), shade = max(0.0, b - 0.3) / 0.7 * 1.6; Surface s = surface();
  s.normal = normalize(vRight * nn.x + vUp * nn.y + vOut * sqrt(max(0.05, 1.0 - dot(nn, nn))));
  float one = hash12(floor(vec2(vU.x, v) * vec2(vMore.z, vMore.w) * 2.0 + vMore.y * 97.0));
  s.albedo = mix(snowOnTwig(vBark * twigLight(b), 0.0), leafLight(mix(vLeaf, vLeaf2, one), shade), leaf);
  s.ao = m.g * mix(1.0, mix(0.35, 1.0, smoothstep(0.25, 0.95, vHigh.x)), vMore.x); s.rough = mix(0.92, LEAF_ROUGH, leaf); s.model = leaf > 0.5 ? MODEL_FOLIAGE : MODEL_STANDARD; s.extra = leaf > 0.5 ? saturate((1.0 - m.g) * vMore.z * 0.9 / LEAF_DEPTH) : 0.0; s.sky = vHigh.y;
  writeSurface(s);
}`;

// ---- outlines for the sun ----
export const SHADE_VS = `${COMMON}${TURN}${SHAPE}
uniform vec3 uSun; uniform float uSunTurn;                         // direction to the sun; its direction around the vertical, radians
uniform vec4 uNearest;                                             // eye minus origin; trees closer than w throw the shadow of their mesh
out vec3 vAt; flat out vec2 vDeep; flat out float vSeed;
void main() {
  int q = gl_VertexID / 5, corner = gl_VertexID % 5; gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vAt = vec3(0.0); vDeep = vec2(0.0); vSeed = 0.0; if (q >= int(iRank.x)) return;
  Tree t = treeAt(int(iBlock.w) + q, iBlock.xyz); vec4 shape = texelFetch(tShape, ivec2(t.set, 0), 0); float grow = share(q); if (grow <= 0.0) return;
  vec3 mid = t.foot + vec3(0.0, t.h * 0.5, 0.0); if (uNearest.w > 0.0 && distance(uNearest.xyz, mid) < uNearest.w) return;
  float sr = t.r / shape.w * grow, sy = t.h / shape.z * mix(1.0, grow, 0.5), hh = shape.x * sy, rr = shape.y * sr, e = max(0.0, asin(clamp(uSun.y, -1.0, 1.0))), H = hh * cos(e) + rr * sin(e); mid.y = t.foot.y + hh;
  vec3 R = normalize(vec3(uSun.z, 0.0, -uSun.x) + vec3(1e-5, 0.0, 0.0)), U = cross(uSun, R); vec2 c = CORNER[corner], real = vec2(-hh * cos(e), H); float y = c.y * H;
  gl_Position = vVP * vec4(mid + R * (c.x * rr) + U * y + aside(t, hh, y, e), 1.0);
  vec2 k = rows(shape.x, shape.y, e, real); int turnNo = int(floor((uSunTurn + t.yaw) / 1.5707963 + 0.5)) & 3;
  vAt = vec3((vec2(float(turnNo & 1), float(turnNo >> 1)) + vec2(c.x * 0.5 + 0.5, y * k.x + k.y)) * 0.5, float(t.set)); vDeep = vec2(max(hh, rr) * (vVP * vec4(uSun, 0.0)).z, rr); vSeed = t.seed;
}`;
export const SHADE_FS = `${COMMON}
const float SPOTS = ${(TURNS * 2 / 0.3).toFixed(1)};                               // outlines are measured in widths of their sheet; two gaps are 0.3 m apart at least
in vec3 vAt; flat in vec2 vDeep; flat in float vSeed; uniform sampler2DArray tShade;                                       // front, coverage, back: how far towards the sun
void main() {                                                      // a random depth inside the crown: leaves deeper in the crown lie in more shadow
  vec3 c = texture(tShade, vAt).rgb; float n = hash12(gl_FragCoord.xy + vSeed * 57.0); if (n >= c.g) discard;
  if (vnoise(vAt.xy * vDeep.y * SPOTS + vSeed * 91.0) < 0.21) discard;                                                     // the light spots under a tree: gaps as wide as a hand, about a twelfth of the crown
  float front = c.r / max(c.g, 0.03) * 2.0 - 1.0, back = 1.0 - c.b / max(c.g, 0.03) * 2.0, at = mix(back, front, 0.75 * hash12(gl_FragCoord.yx * 1.37 + 11.0));
#if REVERSED_Z
  gl_FragDepth = gl_FragCoord.z + at * vDeep.x + 2e-5;
#else
  gl_FragDepth = gl_FragCoord.z + at * vDeep.x * 0.5 + 2e-5;
#endif
}`;

// ---- taking the pictures ----
export const BAKE_ATTRIBS = { aPos: 0, aDir: 1, aInfo: 2, aMore: 3 };
export const BAKE_VS = `${COMMON}${LOOK}${TURN}${EXPAND}
uniform vec4 uViews[4]; uniform vec4 uSize; uniform int uLook;        // direction to the eye, its height angle | half height, half width, pixels of a view, number of views side by side
out vec2 vUv; flat out float vLayer; out float vCover; out vec3 vN, vT, vB; out float vAo; flat out float vWood; out float vDeep; flat out float vOrder;
void main() {
  vec4 v = uViews[gl_InstanceID]; vec3 D = v.xyz, R = normalize(cross(vec3(0, 1, 0), D)), U = cross(D, R); float H = uSize.x * cos(v.w) + uSize.y * sin(v.w), texel = uSize.y * 2.0 / uSize.z;
  Look l = lookOf(uLook); vec3 p = inModel(), a = octDecode(aDir.xy), f = octDecode(aDir.zw), n, t, b; float leaves = l.leaves; vWood = 0.0; vCover = 1.0; vOrder = aInfo.w;
  if (IS_WOOD) {
    float r = aPos.w * uBox * 0.25; vCover = min(1.0, r / (0.6 * texel)); r = max(r, 0.6 * texel); n = f; b = a; t = cross(a, f); p += f * r;
    vUv = vec2(aInfo.w * float(aMore.w), (aInfo.x + aInfo.y * 256.0) * 255.0 * 0.005 / BARK); vLayer = l.barkLayer; vWood = 1.0; vAo = lightIn(0.35 + 0.65 * aInfo.z, leaves);
  } else {
    float under; vCover = smoothstep(0.02, 0.30, abs(dot(f, D))) * 0.999 + 0.001; p += cardCorner(aPos.w * uBox, a, f, D, 0.45, t, vUv, under); b = a; n = octDecode(aInfo.xy);
    bool leafy = aInfo.w * 0.98 < leaves; vLayer = leafy ? l.leafLayer : l.bareLayer; vCover *= leafy ? uDense.x : uDense.y; vAo = lightIn(0.22 + 0.9 * aInfo.z, leaves);
  }
  p.y -= uSize.x; vec2 at = vec2(dot(p, R) / uSize.y, dot(p, U) / H) * 0.5 + 0.5; vDeep = dot(p, D) / max(uSize.x, uSize.y);
  gl_Position = vec4((float(gl_InstanceID) + at.x) / uSize.w * 2.0 - 1.0, at.y * 2.0 - 1.0, 0.0, 1.0);
#if REVERSED_Z
  gl_Position.z = 0.5 + 0.4 * vDeep;
#else
  gl_Position.z = -0.8 * vDeep;
#endif
  vN = vec3(dot(n, R), dot(n, U), dot(n, D)); vT = vec3(dot(t, R), dot(t, U), dot(t, D)); vB = vec3(dot(b, R), dot(b, U), dot(b, D));
}`;
export const BAKE_FS = `${COMMON}${COVER}
in vec2 vUv; flat in float vLayer; in float vCover; in vec3 vN, vT, vB; in float vAo; flat in float vWood; in float vDeep; flat in float vOrder;
uniform sampler2DArray tTwigN;
#ifdef OUTLINE
layout(location = 0) out vec4 o;
#else
layout(location = 0) out vec4 o; layout(location = 1) out vec4 o1;
#endif
void main() {
  vec2 c = texture(tTwig, vec3(vUv, vLayer)).rg; float n = hash12(gl_FragCoord.xy + vOrder * 31.0); if (n >= (vWood > 0.5 ? 1.0 : cover(c.r, vUv)) * vCover) discard;
#ifdef OUTLINE
  o = vec4(vDeep * 0.5 + 0.5, 1.0, 0.5 - vDeep * 0.5, 1.0);
#else
  vec2 m = texture(tTwigN, vec3(vUv, vLayer)).rg * 2.0 - 1.0; bool leaf = c.g > 0.25; vec3 nn = normalize((vWood > 0.5 || leaf ? normalize(vN) * 0.75 : vec3(0.0, 0.0, 0.7)) + normalize(vT) * m.x + normalize(vB) * m.y); if (nn.z < 0.0) nn = normalize(vec3(nn.xy, 0.05));
  float b = vWood > 0.5 ? 0.08 + 0.12 * c.g : c.g > 0.25 ? c.g : c.g * 0.6, shade = b > 0.3 ? 0.55 + 0.45 * (b - 0.3) / 0.7 * 1.6 : 0.9;
  o = vec4(1.0, b, 0.0, 1.0); o1 = vec4(nn.x * 0.5 + 0.5, min(1.0, vAo * shade), nn.y * 0.5 + 0.5, 1.0);
#endif
}`;
