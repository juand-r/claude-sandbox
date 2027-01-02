// GLSL shared by all programs.  FRAME_FIELDS defines the uniform block once, for the shaders and for the CPU side.

export const CASCADES = 4;
const FRAME_FIELDS = [
  ['mat4', 'uVP'],               // camera-relative position -> clip space, with the jitter of this frame
  ['mat4', 'uVPNow'],            // the same without jitter
  ['mat4', 'uVPPrev'],           // camera-relative position of NOW -> clip space of the last frame, without jitter
  ['mat4', 'uInvVP'],            // clip space (with jitter) -> camera-relative position
  ['mat4', 'uShadowM', CASCADES],// camera-relative position -> shadow map uv and depth, 0..1
  ['mat4', 'uShadowCityM'],      // the same for the map of the city
  ['vec4', 'uShadowCity'],       // size of its texel x its width, across and along (square metres); metres by which the ground can be wrong; 1: the map is there
  ['vec4', 'uShadowFar'],        // distance at which each cascade ends
  ['vec4', 'uShadowTexel'],      // size of one shadow texel in metres, for each cascade
  ['vec4', 'uCam'],              // camera position in the world; w: time in seconds
  ['vec4', 'uRes'],              // size of the drawn picture in pixels (xy), one over it (zw)
  ['vec4', 'uScale'],            // drawn size / allocated size (xy), jitter in pixels (zw)
  ['vec4', 'uFine'],             // pixel of the finished picture / pixel of the drawn one, its logarithm to base 2, 0, 0
  ['vec4', 'uSunDir'],           // direction to the sun, or to the moon at night; w: 1 sun, 0 moon
  ['vec4', 'uSunCol'],           // its light, already multiplied by the exposure; w: penumbra (tangent of the half angle)
  ['vec4', 'uSH', 9],            // light of the sky as spherical harmonics (irradiance / pi), with exposure
  ['vec4', 'uFog'],              // haze: extinction per metre at the ground, fall-off with height, ground level; mist over the river per metre
  ['vec4', 'uFog2'],             // fog: extinction per metre, height above the sea up to which it is thick, metres over which it thins out above; share of the sun that comes through the clouds
  ['vec4', 'uWeather'],          // wetness, snow on the ground, cloud cover, wind strength
  ['vec4', 'uFall'],             // rain falling now 0..1, snow falling now 0..1, direction the wind blows to (x, z)
  ['vec4', 'uSeason'],           // leaves on the trees 0..1, autumn colour 0..1, dry grass 0..1, day of the year / 365
  ['vec4', 'uNight'],            // street lamps on 0..1, share of lit windows, light of a lit window (with exposure), hour
  ['vec4', 'uPaint'],            // paint map: world x, z of its corner, 1 / size, 1 = the game's pencil world is on
  ['vec4', 'uMisc'],             // frame number, quality tier, exposure, pencil strength outside the map
];

const FLOATS = { mat4: 16, vec4: 4 };
export const FRAME = { floats: 0, at: {} };
for (const [type, name, n = 1] of FRAME_FIELDS) { FRAME.at[name] = FRAME.floats; FRAME.floats += FLOATS[type] * n; }

const block = `layout(std140) uniform Frame {\n${FRAME_FIELDS.map(([t, n, c]) => `  ${t} ${n}${c ? `[${c}]` : ''};`).join('\n')}\n};\n`;

// What is drawn into: the main picture, a shadow map, the reflection probe.
const view = `layout(std140) uniform View {
  mat4 vVP;                     // position relative to the view's origin -> clip space
  vec4 vOrigin;                 // the view's origin in the world; w: 0 main picture, 1 shadow map, 2 probe
};\n`;

export const COMMON = `${block}${view}
#define PI 3.14159265359
#define saturate(x) clamp(x, 0.0, 1.0)
float sq(float x) { return x * x; }
float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec3 toLinear(vec3 c) { return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878); }
vec3 toSrgb(vec3 c) { c = max(c, 0.0); return max(1.055 * pow(c, vec3(0.416666667)) - 0.055, 0.0); }

// ---- noise without textures (Hoskins; PCG for whole numbers) ----
float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 hash22(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
uint pcg(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float hashU(uint v) { return float(pcg(v)) * 2.3283064365386963e-10; }
float ign(vec2 px) { return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715)))); }   // interleaved gradient noise
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y); }

// ---- directions in two numbers ----
vec2 octEncode(vec3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 e = n.y >= 0.0 ? n.xz : (1.0 - abs(n.zx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.z >= 0.0 ? 1.0 : -1.0); return e * 0.5 + 0.5; }
vec3 octDecode(vec2 e) { e = e * 2.0 - 1.0; vec3 n = vec3(e.x, 1.0 - abs(e.x) - abs(e.y), e.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; return normalize(n); }

// ---- depth ----
#if REVERSED_Z
  #define SKY_DEPTH 0.0
  #define NEARER(a, b) ((a) > (b))
#else
  #define SKY_DEPTH 1.0
  #define NEARER(a, b) ((a) < (b))
#endif
#define NEAR_PLANE 0.12
float viewZ(float d) {                                             // depth buffer value -> distance along the view axis
#if REVERSED_Z
  return NEAR_PLANE / max(d, 1e-9);
#else
  return NEAR_PLANE / max(1.0 - d, 1e-7);
#endif
}
#ifdef PROBE                                                       // the light of the probe is computed with its own camera
uniform mat4 uProbeInv;
#define INV_VP uProbeInv
#else
#define INV_VP uInvVP
#endif
vec3 relPos(vec2 uv, float d) {                                    // picture coordinate 0..1 and depth -> position relative to the camera
#if REVERSED_Z
  vec4 p = INV_VP * vec4(uv * 2.0 - 1.0, max(d, 1e-9), 1.0);
#else
  vec4 p = INV_VP * vec4(uv * 2.0 - 1.0, min(d, 0.9999999) * 2.0 - 1.0, 1.0);
#endif
  return p.xyz / p.w;
}
`;

// ---- G-buffer ----
// 0 rgba8:    albedo (square root of linear), ambient occlusion of the material
// 1 rgb10_a2: normal (octahedral), roughness, 1 = moves by itself (no history)
// 2 rgba8:    metalness, free value of the shading model, sky visibility, shading model (3 bits) and share of snow and standing water kept away (5 bits)
// 3 hdr:      light given off or already computed
export const MODEL = { standard: 0, foliage: 1, glass: 2, water: 3, toon: 4, unlit: 5, cloth: 6 };
// foliage: extra = how deep the leaf lies behind the surface that was drawn, in shares of LEAF_DEPTH metres (0 for real geometry)
const models = Object.entries(MODEL).map(([k, v]) => `#define MODEL_${k.toUpperCase()} ${v}\n`).join('') + '#define LEAF_DEPTH 4.0\n';

// Which level of a texture a surface shows, and from which distance on a bar or a letter fades, follows from the change between neighbouring pixels.  The picture is drawn smaller than it is shown, and the temporal
// filter puts the larger one together from several frames; so the surfaces have to be as fine as the finished picture can show them, else a share of 0.6 blurs every texture by three quarters of a level.
const FINER = `#define FINE (vOrigin.w > 0.5 ? 1.0 : uFine.x)
#define dFdx(v) (dFdx(v) * FINE)
#define dFdy(v) (dFdy(v) * FINE)
#define fwidth(v) (fwidth(v) * FINE)
`;

const SURFACE_OUT = `${models}
layout(location = 0) out vec4 g0;
layout(location = 1) out vec4 g1;
layout(location = 2) out vec4 g2;
layout(location = 3) out vec4 g3;
struct Surface { vec3 albedo; vec3 normal; float rough; float metal; float ao; float sky; vec3 glow; int model; float extra; float moving; float bare; };
Surface surface() { return Surface(vec3(0.5), vec3(0, 1, 0), 0.8, 0.0, 1.0, 1.0, vec3(0.0), MODEL_STANDARD, 0.0, 0.0, 0.0); }
void writeSurface(Surface s) {
  g0 = vec4(sqrt(saturate(s.albedo)), saturate(s.ao));
  g1 = vec4(octEncode(s.normal), saturate(s.rough), s.moving);
  g2 = vec4(saturate(s.metal), saturate(s.extra), saturate(s.sky), float(s.model + 8 * int(saturate(s.bare) * 31.0 + 0.5)) / 255.0);   // a whole number: the chip rounds, and half a step may become the next one
  g3 = vec4(s.glow, 1.0);
}
`;
export const GBUFFER_OUT = FINER + SURFACE_OUT, GBUFFER_OUT_DOTS = SURFACE_OUT;       // the second for what covers a pixel only in part and is drawn as random dots (leaves): these know the drawn pixels only

export const GBUFFER_IN = `${models}
uniform sampler2D tG0, tG1, tG2, tG3;
uniform highp sampler2D tDepth;
struct Surface { vec3 albedo; vec3 normal; float rough; float metal; float ao; float sky; int model; float extra; float moving; float bare; };
Surface readSurface(ivec2 px) {
  vec4 a = texelFetch(tG0, px, 0), b = texelFetch(tG1, px, 0), c = texelFetch(tG2, px, 0);
  Surface s;
  s.albedo = a.rgb * a.rgb; s.ao = a.a;
  s.normal = octDecode(b.xy); s.rough = b.z; s.moving = b.w;
  int m = int(c.a * 255.0 + 0.5); s.metal = c.r; s.extra = c.g; s.sky = c.b; s.model = m & 7; s.bare = float(m >> 3) / 31.0;
  return s;
}
`;

// Light of the sky from a direction, and what reaches a surface.
export const LIGHT = `
vec3 skyIrradiance(vec3 n) {
  return max(vec3(0.0), uSH[0].rgb + uSH[1].rgb * n.y + uSH[2].rgb * n.z + uSH[3].rgb * n.x
    + uSH[4].rgb * (n.x * n.y) + uSH[5].rgb * (n.y * n.z) + uSH[6].rgb * (3.0 * n.z * n.z - 1.0) + uSH[7].rgb * (n.x * n.z) + uSH[8].rgb * (n.x * n.x - n.y * n.y));
}
// Light thrown to and fro between the houses of a street, as if the street were an endless canyon: open = share of the sky seen from its ground.
// The light that enters through the opening (sun and sky on a horizontal plane) is spread over ground and walls, 35 percent of it is reflected each time.
// A wall in the shade looks at the sunny side of the street, so it gets more than the sunny wall does.
vec3 streetLight(vec3 n, vec3 l, vec3 sunFlat, float open) {
  float v = clamp(open, 0.02, 0.99), w = v / sqrt(1.0 - v * v), out_ = w / (1.0 + w), k = 0.35 * out_ * (1.0 - out_) / (1.0 - 0.35 * (1.0 - out_));
  return (sunFlat * (1.0 - 0.55 * dot(n.xz, l.xz)) + skyIrradiance(vec3(0.0, 1.0, 0.0))) * vec3(1.1, 1.0, 0.84) * k;
}
float D_GGX(float a, float nh) { float a2 = a * a, d = (nh * a2 - nh) * nh + 1.0; return a2 / (PI * d * d); }
float V_SmithFast(float a, float nv, float nl) { return 0.5 / mix(2.0 * nl * nv, nl + nv, a); }
vec3 F_Schlick(vec3 f0, float u) { float f = pow(1.0 - u, 5.0); return f + f0 * (1.0 - f); }
vec3 envBRDF(vec3 f0, float rough, float nv) {                     // Karis' fit
  const vec4 c0 = vec4(-1.0, -0.0275, -0.572, 0.022), c1 = vec4(1.0, 0.0425, 1.04, -0.04);
  vec4 r = rough * c0 + c1; float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; vec2 ab = vec2(-1.04, 1.04) * a004 + r.zw; return f0 * ab.x + ab.y;
}
`;

// The tone curve: light with exposure -> colour on the screen.  For the last pass and for things drawn over the finished picture (drawOver).
// The finished picture that is kept for the next frame, in ten bits for each colour: the square root of a value that never reaches 1, so that dark and bright places are equally exact and
// the texture takes half the memory of one with half floats, which is read five times for every pixel.
export const KEPT = `
vec3 keep(vec3 c, float noise) { c = max(c, 0.0); return sqrt(c / (1.0 + max(c.r, max(c.g, c.b)))) + (noise - 0.5) / 1023.0; }      // noise 0..1: without it small steps would be rounded away for ever
vec3 kept(vec3 p) { p = max(p, 0.0); p *= p; return p / max(1.0 - max(p.r, max(p.g, p.b)), 1e-3); }
`;
export const keepGrey = (c) => Math.sqrt(c / (1 + c));               // keep() for a grey value, without the noise

// By day a photograph has deeper shade and brighter light than AgX gives: an S through the tones on the screen, up to `deep` strong, that leaves black, white and TURN where they are.
// Fitted to the brightness of 314 photographs by day (1, 5, 25, 50, 75, 95, 99 %: 15 33 82 131 182 221 237) against the game without it (32 54 106 141 173 201 220).
// The shader and the pencil, which has to undo the curve for its paper, share the numbers.  At night there is none: lit streets were measured without it.  Rain gets less, because it is exposed darker.
const DEEP = 1.2, TURN = 0.6, DEEP_IN_RAIN = 0.4;
export const deepTone = (night, rain) => DEEP * (1 - night) * (1 - (1 - DEEP_IN_RAIN) * rain);
export const deepen = (v, deep) => v + deep * v * (1 - v) * (v - TURN);
export function undeepen(v, deep) { let lo = 0, hi = 1; for (let i = 0; i < 20; i++) { const m = (lo + hi) / 2; if (deepen(m, deep) < v) lo = m; else hi = m; } return (lo + hi) / 2; }      // the curve always rises

export const TONE = `
#define DARK_COLOUR 0.55
#define CONTRAST 1.35
#define FULL_CONTRAST 0.35                                         // below this tone the contrast fades to that of plain AgX, else deep shade and night streets drown in black (5 % darkest pixels: 33 of 255 in 314 photographs by day)
#define WHITER 0.08                                                // light tones: AgX alone never gets near white (95 % of a photograph: 221 of 255 by day, 180 at night)
vec3 toneMap(vec3 v, float saturation, float deep) {               // AgX (Sobotka; polynomial by Wrensch) with more contrast
  const mat3 M = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
  const mat3 I = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
  v = M * v; v = clamp(log2(max(v, 1e-10)), -12.47393, 4.026069); v = (v + 12.47393) / 16.5;
  vec3 x2 = v * v, x4 = x2 * x2; v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
  // Contrast for each colour by itself makes dark tones far too colourful: shade twice as blue as red came out three times as blue.  So they get less saturation.
  v = max(v, 0.0); v = pow(v, mix(vec3(1.0), vec3(CONTRAST), min(v / FULL_CONTRAST, 1.0))); v *= 1.0 + WHITER * smoothstep(0.45, 0.95, v); float l = lum(v); saturation *= mix(DARK_COLOUR, 1.0, smoothstep(0.05, 0.42, l)); v = toSrgb(pow(max(I * (l + saturation * (v - l)), 0.0), vec3(2.2)));
  l = lum(v); return v * (1.0 + deep * (1.0 - l) * (l - ${TURN}));              // deepen() for the brightness; the colour keeps its shares
}
`;

// Sun shadow: four cascades near the camera, one map of the city beyond.
export const SHADOW = `
uniform highp sampler2DArrayShadow tShadow;
uniform highp sampler2DShadow tShadowCity;
// Reading points in a disc.  The quality levels read only the first four, six or eight, turned to another angle at each pixel: so each of these groups lies around the middle and fills the disc from there to its rim.
// Four points that all lay near the rim drew every small spot of light under a tree as a ring.
const vec2 POISSON[12] = vec2[](vec2(-0.277, -0.220), vec2(0.824, 0.443), vec2(0.005, -0.612), vec2(-0.610, 0.502), vec2(-0.029, 0.519), vec2(0.349, -0.797),
  vec2(0.184, 0.078), vec2(-0.698, 0.055), vec2(0.412, -0.181), vec2(-0.638, -0.744), vec2(-0.292, 0.691), vec2(0.814, 0.164));
float shadowCascade(int c, vec3 rel, vec3 n, float noise, int taps) {
  float texel = uShadowTexel[c], nl = dot(n, uSunDir.xyz);
  // The point is lifted off its surface, so that the surface does not shade itself.  Towards the sun, where it falls on it steeply: this moves no shadow sideways, while along the normal every map would put the edge
  // somewhere else, with a step in it where the next one begins.
  vec3 lift = mix(n, uSunDir.xyz / max(nl, 0.2), smoothstep(0.2, 0.5, nl)) * texel * 1.6, p = (uShadowM[c] * vec4(rel + lift, 1.0)).xyz;
  if (any(lessThan(p.xy, vec2(0.002))) || any(greaterThan(p.xy, vec2(0.998))) || p.z >= 1.0) return 1.0;
  // Small maps are read more softly, else the edge of every shadow near the feet shows their texels as teeth.
  float size = 1.0 / float(textureSize(tShadow, 0).x), least = max(1.0, (c == 0 ? 2048.0 : 1536.0) * size), r = clamp(uSunCol.w * 3.0 / texel, least, 5.0) * size, s = 0.0;
  float a = noise * 6.2831853, sa = sin(a), ca = cos(a);
  for (int i = 0; i < taps; i++) { vec2 o = POISSON[i]; s += texture(tShadow, vec4(p.xy + vec2(o.x * ca - o.y * sa, o.x * sa + o.y * ca) * r, float(c), p.z)); }
  return s / float(taps);
}
// Its texels have different sizes across and along the light, so the surface is lifted by what one and a half of them mean on this surface, no more: a lift shortens every shadow.
float shadowCity(vec3 rel, vec3 n, float noise) {
  if (uShadowCity.w == 0.0) return 1.0;
  vec3 p = (uShadowCityM * vec4(rel + n * (1.5 * dot(abs((mat3(uShadowCityM) * n).xy), uShadowCity.xy) + uShadowCity.z), 1.0)).xyz; vec2 e = abs(p.xy - 0.5);
  float rim = smoothstep(0.44, 0.5, max(e.x, e.y)), a = noise * 6.2831853, sa = sin(a), ca = cos(a), r = 1.0 / float(textureSize(tShadowCity, 0).x), s = 0.0; if (rim >= 1.0 || p.z >= 1.0) return 1.0;
  for (int i = 0; i < 4; i++) { vec2 o = POISSON[i]; s += texture(tShadowCity, vec3(p.xy + vec2(o.x * ca - o.y * sa, o.x * sa + o.y * ca) * r, p.z)); }
  return mix(s * 0.25, 1.0, rim);                                  // the map ends softly
}
float sunShadow(vec3 rel, vec3 n, float dist, float noise, int taps) {
  int c = dist < uShadowFar.x ? 0 : dist < uShadowFar.y ? 1 : dist < uShadowFar.z ? 2 : 3;
  if (dist >= uShadowFar.w) return shadowCity(rel, n, noise);
  float edge = uShadowFar[c]; if (smoothstep(edge * 0.88, edge, dist) <= noise) return shadowCascade(c, rel, n, noise, taps);
  return c < 3 ? shadowCascade(c + 1, rel, n, noise, taps) : shadowCity(rel, n, noise);                // the change from one map to the next is dithered
}
`;
