// Full-screen shaders: ambient occlusion, light, temporal upscaling, bloom, tone curve.
import { COMMON, GBUFFER_IN, KEPT, LIGHT, SHADOW, TONE } from '../core/glsl.js';
import { SKY_LOOKUP, SKY_PICTURE, HAZE_LOOKUP, FOG_LAYERS } from './sky.js';
import { CLOUD_PLANE } from './clouds.js';
import { SURFACE_WEATHER } from './weather.js';
import { REFLECT } from './reflect_glsl.js';
import { FACET } from './water.js';
import { FOAM } from './piers.js';

export { SKY_LOOKUP };

// ---- ground-truth ambient occlusion, half resolution (Jimenez et al. 2016) ----
export const GTAO_FS = `${COMMON}${GBUFFER_IN}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform vec4 uHalf;                                                // size of the half-resolution picture, one over it
uniform float uRadius;
float zAt(vec2 uv) { return viewZ(textureLod(tDepth, uv * uScale.xy, 0.0).r); }
vec3 at(vec2 uv) { return relPos(uv, textureLod(tDepth, uv * uScale.xy, 0.0).r); }
void main() {
  vec2 uv = gl_FragCoord.xy * uHalf.zw;
  ivec2 px = ivec2(uv * uRes.xy);
  float d = texelFetch(tDepth, px, 0).r;
  if (d == SKY_DEPTH) { o = vec4(1.0, 6e4, 0.0, 0.0); return; }
  vec3 p = relPos((vec2(px) + 0.5) * uRes.zw, d), v = normalize(-p), n = octDecode(texelFetch(tG1, px, 0).xy);
  float z = viewZ(d), rPix = clamp(uRadius * uHalf.y * 0.9 / z, 3.0, 64.0), noise = ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)), noise2 = fract(noise * 7.13 + 0.37);
  float vis = 0.0;
  const int SLICES = AO_SLICES, STEPS = AO_STEPS;
  for (int s = 0; s < SLICES; s++) {
    float phi = (float(s) + noise) * PI / float(SLICES); vec2 dir = vec2(cos(phi), sin(phi));
    vec4 a = uInvVP * vec4(dir, 0.5, 0.0);                          // the slice direction in the world, across the view
    vec3 dw = normalize(a.xyz), ortho = normalize(cross(dw, v)), t = cross(v, ortho);
    vec3 pn = n - ortho * dot(n, ortho); float pl = length(pn), g = sign(dot(t, pn)) * acos(clamp(dot(pn, v) / max(pl, 1e-4), -1.0, 1.0));
    float h0 = -1.0, h1 = -1.0;
    for (int i = 0; i < STEPS; i++) {
      float r = rPix * sq((float(i) + 0.35 + noise2 * 0.65) / float(STEPS)) + 1.0; vec2 off = dir * r * uHalf.zw;
      vec3 a0 = at(uv + off) - p, a1 = at(uv - off) - p; float l0 = length(a0), l1 = length(a1);
      h0 = max(h0, mix(dot(a0, v) / l0, -1.0, saturate(l0 / uRadius * 1.2 - 0.2)));
      h1 = max(h1, mix(dot(a1, v) / l1, -1.0, saturate(l1 / uRadius * 1.2 - 0.2)));
    }
    float th0 = acos(clamp(h0, -1.0, 1.0)), th1 = -acos(clamp(h1, -1.0, 1.0));
    float s0 = dot(cross(dw, v), ortho) >= 0.0 ? 1.0 : -1.0;
    float a0 = min(th0, g * s0 + PI * 0.5), a1 = max(th1, g * s0 - PI * 0.5), cg = cos(g), sg = sin(g * s0);
    vis += pl * 0.25 * ((cg + 2.0 * a0 * sg - cos(2.0 * a0 - g * s0)) + (cg + 2.0 * a1 * sg - cos(2.0 * a1 - g * s0)));
  }
  o = vec4(saturate(vis / float(SLICES)), z, 0.0, 0.0);
}`;

export const AO_BLUR_FS = `${COMMON}
layout(location = 0) out vec4 o; uniform sampler2D tAo;
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy); vec2 m = texelFetch(tAo, c, 0).rg; float s = 0.0, w = 0.0;
  for (int y = -2; y < 2; y++) for (int x = -2; x < 2; x++) {
    vec2 a = texelFetch(tAo, c + ivec2(x, y), 0).rg; float k = exp(-abs(a.y - m.y) / (0.02 * m.y + 0.05)); s += a.x * k; w += k;
  }
  o = vec4(w > 0.0 ? s / w : m.x, m.y, 0.0, 0.0);
}`;

// ---- light ----
// lamps: {glsl, onSurface} with a function lampOn(surface, diffuse, f0, world, to the eye, occlusion), from lamps.js.  reflect: the probe and the marched reflections, from reflect.js.
// With PROBE defined (the number of pixels of a side) the same shader lights the probe.
export const lightFs = ({ lamps = null, reflect = null } = {}) => `${COMMON}${GBUFFER_IN}${LIGHT}${SHADOW}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tAo; uniform vec4 uHalf; uniform sampler2D tCloudShadow; uniform vec4 uCloudMap; uniform float uDeep;
${SKY_PICTURE}${FOG_LAYERS}${SURFACE_WEATHER}${FACET}${FOAM}
// Wet asphalt: how rough the film of water is, and how much of the ground it covers; the tips of the stones look out.  So lamps, windows and the sky stand in long streaks on wet streets.
#define WET_ROUGH 0.40
#define WET_FILM 0.75
${lamps ? lamps.glsl + lamps.onSurface : ''}
${reflect ? KEPT + REFLECT : ''}
// A drawn figure (MODEL_TOON) brings its own tones; here it only gets the light of the place.  extra = its share of the direct light.
#define TOON_REACH 1.3                                             // it looks for shadows this many metres towards the sun, so that it throws none on itself
#define TOON_LEAST 0.40                                            // light it always has (full sun is about 2.9), so that it is never lost in the dark
// Its colours are drawn for the screen, so it does not take part in the deep tones of the day: a black dog would lose its hair.  In stops the light that brings back what deepen() will take is nearly straight
// over the stops of the light: 1.1 at 0.02, 0.4 at 0.16, 0 at 0.5, -0.3 at 2.
#define TOON_KEEP 0.2
#define TOON_SOFT 0.25                                             // how much less it takes of strong light, so that in the sun its colours look as they were drawn
// Crowns: leaves point everywhere and hide each other, so a crown has hardly a highlight, though each leaf shines.  Far away the shadow maps are too coarse for the shadows that leaves throw on each
// other; these take about half of the sunlight.  Measured: 99 photographs from May to September have foliage of 60,71,42 (median), far crowns came out as 117,130,108 without the first two numbers.
// Crowns across a pond (40 to 150 m) were still a third too light and flat, without the dark between the boughs: so it begins at 30 m, and the light of the sky gets less far into a crown too.
#define LEAF_GLOSS 0.3
// The moon of the game is some 100 times too strong, so that roofs keep their shape (MOONLIGHT in sky.js).  On water its path was a white sheet, brighter than the floodlit Parliament beside it.
#define MOON_PATH 0.06
#define MATT 0.97                                                 // ground as rough as this is grass or fallen leaves: the same holds for it, else the blue of the sky lies on lawns at dusk
// In the hollows between the masses of leaves (little open sky: s.ao) twigs that no shadow map shows take most of the sunlight; without this near crowns were flat and as bright as lawns.
// On five photographs of single street trees the light tenth of a crown is 4 to 9 times as bright as the dark tenth (on the screen), here it was 2 to 3 times.
#define LEAF_HOLLOW vec3(0.18, 0.62, 0.30)                         // openness at which a leaf gets the least sun, and all of it; the least share
// Share of the sunlight on the leaves of a sunny crown near by and far away: leaves stand at all angles, so near ones too take less than a wall that faces the sun.
#define LEAF_NEAR 0.80
#define LEAF_SHADE 0.62
#define LEAF_SKY 0.7
#define LEAF_FAR vec2(30.0, 200.0)
float aoAt(vec2 uv, float z) {                                     // half resolution, weighted by depth
  vec2 p = uv * uHalf.xy - 0.5; ivec2 b = ivec2(floor(p)); vec2 f = fract(p); float s = 0.0, w = 1e-4;
  for (int i = 0; i < 4; i++) { ivec2 k = ivec2(i & 1, i >> 1); vec2 a = texelFetch(tAo, clamp(b + k, ivec2(0), ivec2(uHalf.xy) - 1), 0).rg;
    float g = (k.x == 1 ? f.x : 1.0 - f.x) * (k.y == 1 ? f.y : 1.0 - f.y) * exp(-abs(a.y - z) / (0.02 * z + 0.02)) + 1e-5; s += a.x * g; w += g; }
  return s / w;
}
void main() {
  ivec2 px = ivec2(gl_FragCoord.xy);
  float d = texelFetch(tDepth, px, 0).r;
#ifdef PROBE
  vec2 uv = gl_FragCoord.xy / PROBE;
  if (d == SKY_DEPTH) { o = vec4(skyAt(relPos(uv, d), 0.0), 1.0); return; }
#else
  vec2 uv = gl_FragCoord.xy * uRes.zw;
  if (d == SKY_DEPTH) discard;                                     // the sky is drawn by its own pass
#endif
  Surface s = readSurface(px);
  vec3 glow = texelFetch(tG3, px, 0).rgb;
  if (s.model == MODEL_UNLIT) { o = vec4(glow, 1.0); return; }
  vec3 rel = relPos(uv, d), v = normalize(-rel), world = rel + uCam.xyz;
  float dist = length(rel), z = viewZ(d), noise = ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0));
  vec3 l = uSunDir.xyz, h = normalize(l + v); bool toon = s.model == MODEL_TOON;
  weatherSurface(s, world, l, v, dist);                            // rain and snow change the surface itself
#ifdef PROBE
  float ao = s.ao, sky = s.sky;
#else
  float ao = toon ? s.ao : min(s.ao, aoAt(uv, z)), sky = s.sky;
#endif
  float white = s.model == MODEL_WATER ? foam(world.xz, dist) : 0.0; s.albedo = mix(s.albedo, vec3(0.62), white);
  vec3 n = s.normal;
  float nl = toon ? s.extra : dot(n, l), nv = max(dot(n, v), 0.02), nh = saturate(dot(n, h)), vh = saturate(dot(v, h));
  vec3 f0 = mix(vec3(s.model == MODEL_GLASS ? 0.11 : mix(0.04, 0.02, film)), s.albedo, s.metal), diff = s.albedo * (1.0 - s.metal);
  float a = max(s.rough * s.rough, 0.002);
  // far crowns are drawn on a smooth hull; extra tells how deep behind it a leaf lies, so that shadows on it are broken up like on real leaves
  // and no crown is as flat as the cards and pictures that show it: without some play in the depth the shadows of twigs run over it as long stripes along the light
  float play = (hash12(gl_FragCoord.xy + mod(uMisc.x, 64.0) * 9.17) - 0.5) * clamp(dist * 0.09, 0.2, 2.2);
  float sh = s.model == MODEL_FOLIAGE || nl > 0.0 ? sunShadow(toon ? rel + l * TOON_REACH : s.model == MODEL_FOLIAGE ? rel - v * (s.extra * LEAF_DEPTH + play) : rel, s.model == MODEL_FOLIAGE ? l : n, dist, noise, SHADOW_TAPS) : 0.0;
  vec2 cu = (world.xz + l.xz / max(l.y, 0.08) * (${CLOUD_PLANE}.0 - world.y)) * uCloudMap.z + uCloudMap.xy;
  vec3 beam = uSunCol.rgb * mix(1.0, texture(tCloudShadow, cu).r, uCloudMap.w);                        // under a cloud the light that the street throws back fades too
  if (s.model == MODEL_STANDARD || s.model == MODEL_GLASS) sh *= 1.0 - s.extra;                          // shadows finer than the shadow maps, computed by the surface itself
  float misty = uFog2.x > 0.0 ? sunInFog(world.y) : 1.0;           // share of the direct light that the fog lets through; the rest comes from all sides
  vec3 sun = beam * sh * misty, c;
  if (s.model == MODEL_FOLIAGE) {                                  // leaves let light through
    float wrap = saturate(nl * 0.6 + 0.4), back = pow(saturate(dot(-v, l)), 4.0);
    float open = mix(LEAF_HOLLOW.z, 1.0, smoothstep(LEAF_HOLLOW.x, LEAF_HOLLOW.y, s.ao));
    c = diff * sun * open * (wrap * 0.8 + 0.35 + back * 1.6 * vec3(0.9, 1.0, 0.35)) * mix(LEAF_NEAR, LEAF_SHADE, smoothstep(LEAF_FAR.x, LEAF_FAR.y, dist));
  } else c = diff * sun * saturate(nl);
  // light of the sky, less in narrow streets; what the sunlit street throws back
  vec3 mist = uSunCol.rgb * uFog2.w * max(l.y, 0.0) * (1.0 - misty), down = beam * max(l.y, 0.0) * misty + mist * 0.6;                   // down: of the sun, on level ground
  vec3 amb = (skyIrradiance(n) + mist * (0.45 + 0.2 * n.y)) * sky, ground = skyIrradiance(vec3(0, 1, 0)) * sky + down * mix(0.25, 0.8, sky);
  amb += ground * mix(0.17, 0.55, uWeather.y) * (0.5 - 0.5 * n.y) + streetLight(n, l, down, sky) * (1.0 + 0.7 * uWeather.y);           // snow throws back more
  if (s.model == MODEL_FOLIAGE) amb = mix(1.0, LEAF_SKY, smoothstep(LEAF_FAR.x, LEAF_FAR.y, dist)) * (amb + 0.8 * ((skyIrradiance(-n) + mist * (0.45 - 0.2 * n.y)) * sky + ground * 0.17 * (0.5 + 0.5 * n.y)));    // what falls on the other side of a leaf comes through
  vec3 multi = max(vec3(ao), ((ao * (2.0404 * s.albedo - 0.3324) + (-4.7951 * s.albedo + 0.6417)) * ao + (2.7552 * s.albedo + 0.6903)) * ao);
  c += diff * amb * multi;
  // reflections
  bool wave = s.model == MODEL_WATER; vec3 r = reflect(-v, n), share = envBRDF(f0, s.rough, nv);
  float mirror = wave ? 1.0 - white : film * WET_FILM * smoothstep(0.80, 0.95, n.y), blur = s.rough;                      // water, and level ground under a film of it, seen as many small facets
  float one = 0.0; Mirror waves = Mirror(vec3(0.0), vec3(0.0, 1.0, 0.0), 0.0, 0.0);
  if (mirror > 0.0) {
    float bumps = wave ? s.rough : min(s.rough, WET_ROUGH); vec3 m = facet(n, v, bumps, pick(gl_FragCoord.xy, mod(uMisc.x, 1024.0))); r = reflect(-v, m); r.y = abs(r.y) + 0.004;
    one = F_Schlick(vec3(0.02), saturate(dot(m, v))).r; blur = max(min(bumps, 0.10), 0.45 * bumps);
    if (wave) waves = inWaves(n, v, bumps);
    share = mix(share, vec3(wave ? waves.share : one), mirror); c *= 1.0 - share;
  } else r = mix(r, n, a);
  r = normalize(r); float so = saturate(pow(nv + ao, exp2(-16.0 * s.rough - 1.0)) - 1.0 + ao);
  float occ = mix(1.0, so, s.rough) * mix(1.0, saturate(sky * 1.4), wave || smoothstep(-0.2, 0.7, r.y) < 0.99 ? 0.75 : 0.4);
  if (!toon) {
    vec3 env = wave ? mirror * ${reflect ? 'riverMirror(rel, dist, n, waves, r, one, blur, noise)' : '(waves.sky + waves.low * skyAt(waves.bank, 0.3))'} : share * ${reflect ? 'environment(rel, dist, n, r, blur, sky, noise)' : 'skyAt(r, s.rough)'};
    float gloss = s.model == MODEL_FOLIAGE || s.rough > MATT ? LEAF_GLOSS : 1.0;
    c += env * occ * gloss;
    if (nl > 0.0) c += sun * mix(1.0, MOON_PATH, mirror * (1.0 - uSunDir.w)) * PI * (min(D_GGX(a, nh) * V_SmithFast(a, nv, nl), 60.0) * F_Schlick(f0, vh) * nl * gloss + sparkle * 1.6);
  }
  ${lamps ? 'c += lampOn(s, diff, f0, world, v, ao);' : ''}
  if (toon) { vec3 light = c / max(diff, vec3(1e-3)); float y = lum(light); c = diff * (mix(vec3(y), light, 0.5) / (1.0 + TOON_SOFT * y) + max(0.0, TOON_LEAST - y)); c *= pow(clamp(2.0 * lum(c), 0.04, 4.0), -TOON_KEEP * uDeep); }      // and keeps more of its own colours than a real thing
  c += glow;
  o = vec4(c, 1.0);
}`;

// ---- haze between the camera and what it sees; drawn over the lit picture and the sky ----
export const HAZE_FS = `${COMMON}${LIGHT}
in vec2 vUv; layout(location = 0) out vec4 o; uniform highp sampler2D tDepth; uniform vec4 uSunSky;
${SKY_LOOKUP}${HAZE_LOOKUP}
void main() {
  float d = texelFetch(tDepth, ivec2(gl_FragCoord.xy), 0).r; vec3 rel = relPos(gl_FragCoord.xy * uRes.zw, d);
  if (d == SKY_DEPTH) {                                            // the haze is part of the sky already, fog and mist are not
    if (uFog2.x + uFog.w < 1e-6) discard;
    o = fogBetween(normalize(rel), 30000.0);
  } else { float dist = length(rel); o = airBetween(rel / dist, dist); }
}`;

// ---- temporal anti-aliasing and upscaling ----
// Leaves need a calmer rule than walls.  A leaf far away covers a part of a pixel only and is drawn as random dots (cover() in world/tree_shaders.js), so in every frame other pixels at the edge of a crown show leaf or sky.
// Where the nine pixels around happen to be all sky, the past of that place was thrown away, and the edge trembled by 3.6 of 255 levels from frame to frame in flight; everything else by 0.9 (docs/ENGINE.md, "Edges of the crowns").
// So near leaves eight more pixels say in which range the past may lie, and the new picture is filtered wider, the more so the faster it moves.  The alpha of the history remembers for three frames that there was a leaf.
// Giving the new picture less weight as well would be calmer still at rest, but leaves streaks on near crowns in flight.
// After a jump the first frames count alike (uLeast: 1, 1/2, 1/3 ...).  With the usual share of 3 to 12 % for a new frame the dots of the very first one could be seen for about a second.
export const TAA_FS = `${COMMON}${KEPT}${GBUFFER_IN}
const ivec2 AROUND[8] = ivec2[8](ivec2(-2, -2), ivec2(0, -2), ivec2(2, -2), ivec2(-2, 0), ivec2(2, 0), ivec2(-2, 2), ivec2(0, 2), ivec2(2, 2));
const float RENEW = 0.2, SHARP = 2.3, SHARP_WIDE = 0.7, AT_REST = 0.5, FORGET = 0.34;      // how narrow the filter of the new picture is; share of the wide one while nothing moves (all of it from one pixel a frame on), so that a standing eye sees finer leaves; what a mark loses in a frame without a leaf (two bits hold it in thirds)
uniform float uLeaves;                                             // 0 = the rule for leaves is off (in the drawing)
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tColor, tHistory, tVelocity; uniform vec4 uOut; uniform float uLeast, uKeep;                    // uLeast: what this frame counts at least, 1 = there is no past; uKeep: exposure of this frame / of the last one
vec3 enc(vec3 c) { c = c / (1.0 + max(c.r, max(c.g, c.b))); return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 dec(vec3 y) { vec3 c = vec3(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z); c = max(c, 0.0); return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-4); }
vec3 history(vec2 uv) {                                            // sharp cubic filter in five reads
  vec2 p = uv * uOut.xy, c = floor(p - 0.5) + 0.5, f = p - c;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
  vec2 w12 = w1 + w2, t12 = (c + w2 / w12) * uOut.zw, t0 = (c - 1.0) * uOut.zw, t3 = (c + 2.0) * uOut.zw;
  vec4 r = vec4(texture(tHistory, vec2(t12.x, t0.y)).rgb, 1.0) * (w12.x * w0.y) + vec4(texture(tHistory, vec2(t0.x, t12.y)).rgb, 1.0) * (w0.x * w12.y)
    + vec4(texture(tHistory, t12).rgb, 1.0) * (w12.x * w12.y) + vec4(texture(tHistory, vec2(t3.x, t12.y)).rgb, 1.0) * (w3.x * w12.y) + vec4(texture(tHistory, vec2(t12.x, t3.y)).rgb, 1.0) * (w12.x * w3.y);
  return kept(r.rgb / r.a);
}
void main() {
  vec2 p = vUv * uRes.xy; ivec2 c = ivec2(p), lim = ivec2(uRes.xy) - 1; float narrow = SHARP * sq(uOut.x * uRes.z);          // the filter is as narrow as a pixel of the finished picture, not as one that is drawn
  vec3 m1 = vec3(0.0), m2 = vec3(0.0), sum = vec3(0.0), wide = vec3(0.0), wide2 = vec3(0.0); float ws = 0.0, wsWide = 0.0, nearest = 9.0, best = SKY_DEPTH; ivec2 bp = c;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    ivec2 q = clamp(c + ivec2(x, y), ivec2(0), lim);
    vec3 k = enc(texelFetch(tColor, q, 0).rgb); float d = texelFetch(tDepth, q, 0).r;
    vec2 off = vec2(q) + 0.5 - uScale.zw - p; float away = dot(off, off), w = exp(-narrow * away), wl = exp(-SHARP_WIDE * away);
    sum += k * w; ws += w; wide += k * wl; wide2 += k * k * wl; wsWide += wl; nearest = min(nearest, away); m1 += k; m2 += k * k;
    if (NEARER(d, best)) { best = d; bp = q; }
  }
  float mark = uLeaves < 0.5 ? 0.0 : (int(texelFetch(tG2, bp, 0).a * 255.0 + 0.5) & 7) == MODEL_FOLIAGE ? 1.0 : uLeast > 0.99 ? 0.0 : max(0.0, texelFetch(tHistory, ivec2(gl_FragCoord.xy), 0).a - FORGET);
  bool leaf = mark > 0.2;
  if (leaf) {
    for (int i = 0; i < 8; i++) {
      ivec2 q = clamp(c + AROUND[i], ivec2(0), lim); vec3 k = enc(texelFetch(tColor, q, 0).rgb); float d = texelFetch(tDepth, q, 0).r;
      m1 += k; m2 += k * k; if (NEARER(d, best)) { best = d; bp = q; }
    }
  } else { m1 = wide * (17.0 / wsWide); m2 = wide2 * (17.0 / wsWide); }     // soft limits for the old picture, else an edge that appears behind somebody who walks has steps as large as a drawn pixel
  float noise = ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)); vec3 now = sum / ws, mean = m1 / 17.0, dev = sqrt(max(m2 / 17.0 - mean * mean, 0.0));
  vec2 vel = texelFetch(tVelocity, bp, 0).rg, prev;
  if (vel.x < 100.0) prev = vUv - vel;
  else {
    vec3 rel = relPos((vec2(bp) + 0.5) * uRes.zw, best); vec4 q = uVPPrev * vec4(rel, best == SKY_DEPTH ? 0.0 : 1.0); vec4 n = uVPNow * vec4(rel, best == SKY_DEPTH ? 0.0 : 1.0);
    prev = vUv - (n.xy / n.w - q.xy / q.w) * 0.5;
  }
  if (uLeast > 0.99 || any(lessThan(prev, vec2(0.0))) || any(greaterThan(prev, vec2(1.0)))) { o = vec4(keep(dec(now), noise), mark); return; }
  float speed = length((vUv - prev) * uOut.xy), box = leaf ? mix(1.6, 0.9, saturate(speed * 0.12)) : mix(1.8, 1.0, saturate(speed * 0.12));
  if (leaf) now = mix(now, wide / wsWide, mix(AT_REST, 1.0, saturate(speed)));
  vec3 h = enc(history(prev) * uKeep), lo = mean - dev * box, hi = mean + dev * box, mid = (lo + hi) * 0.5, ext = (hi - lo) * 0.5 + 1e-4, t = abs((h - mid) / ext);
  float mt = max(t.x, max(t.y, t.z)); if (mt > 1.0) h = mid + (h - mid) / mt;
  // how much of the new picture: more where one of its pixels lies near, more in movement, and more where the old picture was wrong, as behind somebody who walks
  float k = max(uLeast, clamp(0.12 * exp(-SHARP * nearest) + saturate(speed * 0.02) * 0.08, 0.03, 0.25) + (leaf ? 0.0 : RENEW * saturate(mt - 1.0)));
  o = vec4(keep(dec(mix(h, now, k)), noise), mark);
}`;

// ---- bloom: thirteen reads down, nine up (Jimenez 2014) ----
export const BLOOM_DOWN_FS = `${COMMON}${KEPT}
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 d) { vec3 c = texture(tIn, vUv + d * uTexel).rgb; if (uFirst > 0.5) { c = kept(c); c /= 1.0 + lum(c) * 0.12; } return c; }
void main() {
  vec3 a = s(vec2(-2, 2)), b = s(vec2(0, 2)), c = s(vec2(2, 2)), d = s(vec2(-2, 0)), e = s(vec2(0)), f = s(vec2(2, 0)), g = s(vec2(-2, -2)), h = s(vec2(0, -2)), i = s(vec2(2, -2));
  vec3 j = s(vec2(-1, 1)), k = s(vec2(1, 1)), l = s(vec2(-1, -1)), m = s(vec2(1, -1));
  o = vec4(max(e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125, 0.0), 1.0);
}`;
export const BLOOM_UP_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn; uniform vec2 uTexel; uniform float uGain;
vec3 s(float x, float y) { return texture(tIn, vUv + vec2(x, y) * uTexel).rgb; }
void main() { o = vec4((s(-1., 1.) + s(1., 1.) + s(-1., -1.) + s(1., -1.) + 2.0 * (s(0., 1.) + s(-1., 0.) + s(1., 0.) + s(0., -1.)) + 4.0 * s(0., 0.)) / 16.0 * uGain, 1.0); }`;

// Mean brightness for the exposure: the logarithm of the smallest bloom level.
export const METER_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn;
void main() { float s = 0.0, w = 0.0; for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) { vec2 p = (vec2(x, y) + 0.5) / 8.0; float k = exp(-3.0 * dot(p - vec2(0.5, 0.45), p - vec2(0.5, 0.45)));
  s += k * log2(max(lum(texture(tIn, p).rgb), 1e-4)); w += k; } o = vec4(saturate((s / w + 14.0) / 24.0)); }`;

// ---- the last step: bloom, tone curve, sharpening ----
export const FINAL_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn, tBloom; uniform vec4 uOut; uniform float uGain, uDeep; uniform vec4 uLook;   // bloom, sharpness, vignette, saturation
${TONE}${KEPT}
vec3 at(vec2 uv) { return kept(texture(tIn, uv).rgb); }
void main() {
  vec3 c = at(vUv), n = at(vUv + vec2(0, uOut.w)), s = at(vUv - vec2(0, uOut.w)), e = at(vUv + vec2(uOut.z, 0)), w = at(vUv - vec2(uOut.z, 0));
  float lc = lum(c), lo = min(lc, min(min(lum(n), lum(s)), min(lum(e), lum(w)))), hi = max(lc, max(max(lum(n), lum(s)), max(lum(e), lum(w))));
  float amp = sqrt(saturate(min(lo, 1.0 / (1.0 + hi)) / max(hi, 1e-4)));      // contrast-adaptive sharpening
  float k = -amp * uLook.y * 0.2; c = max((c + (n + s + e + w) * k) / (1.0 + 4.0 * k), 0.0);
  c = mix(c, texture(tBloom, vUv).rgb, uLook.x);
  vec2 q = vUv - 0.5; c *= uGain * (1.0 - uLook.z * dot(q, q));
  c = toneMap(c, uLook.w, uDeep);
  o = vec4(c + (ign(gl_FragCoord.xy) - 0.5) / 255.0, 1.0);
}`;

// Shows one of the renderer's buffers instead of the picture (renderer.debug = 'albedo', 'normal', 'rough', 'sky', 'ao', 'depth', 'light', 'model').
export const DEBUG = ['', 'albedo', 'normal', 'rough', 'sky', 'ao', 'depth', 'light', 'model', 'metal', 'history'];
export const DEBUG_FS = `${COMMON}${GBUFFER_IN}${KEPT}
in vec2 vUv; layout(location = 0) out vec4 o; uniform int uWhat; uniform sampler2D tIn, tAo, tLit;
void main() {
  ivec2 px = ivec2(vUv * uRes.xy); Surface s = readSurface(px); float d = texelFetch(tDepth, px, 0).r; vec3 c = vec3(0.0);
  if (uWhat == 1) c = toSrgb(s.albedo); else if (uWhat == 2) c = s.normal * 0.5 + 0.5; else if (uWhat == 3) c = vec3(s.rough); else if (uWhat == 4) c = vec3(s.sky);
  else if (uWhat == 5) c = vec3(s.ao * texelFetch(tAo, px / 2, 0).r); else if (uWhat == 6) c = vec3(log2(1.0 + viewZ(d)) / 14.0); else if (uWhat == 7) { c = texelFetch(tLit, px, 0).rgb; c = toSrgb(c / (1.0 + c)); }
  else if (uWhat == 8) c = 0.5 + 0.5 * cos(float(s.model) * vec3(1.7, 2.9, 4.3)); else if (uWhat == 9) c = vec3(s.metal, s.extra, s.moving); else { c = kept(texture(tIn, vUv).rgb); c = toSrgb(c / (1.0 + c)); }
  o = vec4(c, 1.0);
}`;
