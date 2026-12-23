// Full-screen shaders: ambient occlusion, light, temporal upscaling, bloom, tone curve.
import { COMMON, GBUFFER_IN, LIGHT, SHADOW } from '../core/glsl.js';
import { REFLECT } from './reflect_glsl.js';

// ---- sky colour as a function of direction (map made by atmosphere.js) ----
export const SKY_LOOKUP = `
uniform sampler2D tSky;
vec3 skyMap(vec3 d) {                                              // columns: angle from the sun's azimuth, rows: elevation, denser at the horizon
  vec2 h = normalize(uSunSky.xy + 1e-5), e = normalize(d.xz + 1e-6);
  float az = acos(clamp(dot(h, e), -1.0, 1.0)) / PI, el = asin(clamp(d.y, -1.0, 1.0)) / (PI * 0.5);
  return texture(tSky, vec2(az, sign(el) * sqrt(abs(el)) * 0.5 + 0.5)).rgb * uSunSky.z;
}
`;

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
// lamps: {glsl} with a function lampLight(world, normal), from lamps.js.  reflect: the probe and the marched reflections, from reflect.js.
// With PROBE defined (the number of pixels of a side) the same shader lights the probe.
export const lightFs = ({ lamps = null, reflect = null } = {}) => `${COMMON}${GBUFFER_IN}${LIGHT}${SHADOW}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tAo; uniform vec4 uHalf; uniform vec4 uSunSky; uniform sampler2D tCloudShadow; uniform vec4 uCloudMap;
${SKY_LOOKUP}
${lamps ? lamps.glsl : ''}
${reflect ? REFLECT : ''}
// A drawn figure (MODEL_TOON) brings its own tones; here it only gets the light of the place.  extra = its share of the direct light.
#define TOON_REACH 1.3                                             // it looks for shadows this many metres towards the sun, so that it throws none on itself
#define TOON_LEAST 0.30                                            // light it always has (sunlight is about 1.2), so that it is never lost in the dark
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
  if (d == SKY_DEPTH) { o = vec4(skyMap(normalize(relPos(uv, d))), 1.0); return; }
#else
  vec2 uv = gl_FragCoord.xy * uRes.zw;
  if (d == SKY_DEPTH) discard;                                     // the sky is drawn by its own pass
#endif
  Surface s = readSurface(px);
  vec3 glow = texelFetch(tG3, px, 0).rgb;
  if (s.model == MODEL_UNLIT) { o = vec4(glow, 1.0); return; }
  vec3 rel = relPos(uv, d), v = normalize(-rel), world = rel + uCam.xyz;
  float dist = length(rel), z = viewZ(d), noise = ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0));
  bool toon = s.model == MODEL_TOON;
#ifdef PROBE
  float ao = s.ao, sky = s.sky;
#else
  float ao = toon ? s.ao : min(s.ao, aoAt(uv, z)), sky = s.sky;
#endif
  vec3 n = s.normal, l = uSunDir.xyz, h = normalize(l + v);
  float nl = toon ? s.extra : dot(n, l), nv = max(dot(n, v), 0.02), nh = saturate(dot(n, h)), vh = saturate(dot(v, h));
  // snow and rain change the surface itself
  float snow = uWeather.y * smoothstep(0.35, 0.75, n.y) * smoothstep(0.25, 0.7, sky) * (s.model == MODEL_WATER || s.model == MODEL_TOON ? 0.0 : 1.0);
  snow *= smoothstep(0.0, 0.35, uWeather.y * 1.3 - vnoise(world.xz * 0.7) * 0.35 - vnoise(world.xz * 5.0) * 0.2);
  s.albedo = mix(s.albedo, vec3(0.82, 0.86, 0.9), snow); s.rough = mix(s.rough, 0.75, snow); s.metal *= 1.0 - snow;
  vec3 f0 = mix(vec3(s.model == MODEL_GLASS ? 0.11 : 0.04), s.albedo, s.metal), diff = s.albedo * (1.0 - s.metal);
  float a = max(s.rough * s.rough, 0.002);
  float sh = 0.0;
  if (s.model == MODEL_FOLIAGE || nl > 0.0) {
    sh = sunShadow(toon ? rel + l * TOON_REACH : rel, s.model == MODEL_FOLIAGE ? l : n, dist, noise, SHADOW_TAPS);
    vec2 cu = (world.xz + l.xz / max(l.y, 0.08) * (1400.0 - world.y)) * uCloudMap.z + uCloudMap.xy;
    sh *= mix(1.0, texture(tCloudShadow, cu).r, uCloudMap.w);
  }
  if (s.model == MODEL_STANDARD || s.model == MODEL_GLASS) sh *= 1.0 - s.extra;                          // shadows finer than the shadow maps, computed by the surface itself
  vec3 sun = uSunCol.rgb * sh, c;
  if (s.model == MODEL_FOLIAGE) {                                  // leaves let light through
    float wrap = saturate(nl * 0.6 + 0.4), back = pow(saturate(dot(-v, l)), 4.0);
    c = diff * sun * (wrap * 0.8 + 0.35 + back * 1.6 * vec3(0.9, 1.0, 0.35));
  } else c = diff * sun * saturate(nl);
  // light of the sky, less in narrow streets; what the sunlit street throws back
  vec3 amb = skyIrradiance(n) * sky, ground = skyIrradiance(vec3(0, 1, 0)) * sky + uSunCol.rgb * max(l.y, 0.0) * mix(0.25, 0.8, sky);
  amb += ground * 0.17 * (0.5 - 0.5 * n.y) + streetLight(n, l, uSunCol.rgb * max(l.y, 0.0), sky);
  vec3 multi = max(vec3(ao), ((ao * (2.0404 * s.albedo - 0.3324) + (-4.7951 * s.albedo + 0.6417)) * ao + (2.7552 * s.albedo + 0.6903)) * ao);
  c += diff * amb * multi;
  // reflections
  vec3 r = reflect(-v, n); if (s.model == MODEL_WATER) r.y = abs(r.y) + 0.004; r = normalize(mix(r, n, a)); float so = saturate(pow(nv + ao, exp2(-16.0 * s.rough - 1.0)) - 1.0 + ao);
  float occ = mix(1.0, so, s.rough) * mix(1.0, saturate(sky * 1.4), smoothstep(-0.2, 0.7, r.y) < 0.99 ? 0.75 : 0.4);
  if (!toon) {
    vec3 env = ${reflect ? 'environment(rel, dist, n, r, s.rough, sky, s.model, noise)' : 'skyMap(r)'};
    c += env * envBRDF(f0, s.rough, nv) * occ;
    if (nl > 0.0) c += sun * PI * min(D_GGX(a, nh) * V_SmithFast(a, nv, nl), 60.0) * F_Schlick(f0, vh) * nl;
  }
  ${lamps ? 'c += diff * lampLight(world, n) * mix(1.0, ao, 0.7);' : ''}
  if (toon) { vec3 light = c / max(diff, vec3(1e-3)); float y = lum(light); c = diff * (mix(vec3(y), light, 0.5) + max(0.0, TOON_LEAST - y)); }      // and keeps more of its own colours than a real thing
  c += glow;
  o = vec4(c, 1.0);
}`;

// ---- haze between the camera and what it sees; drawn over the lit picture and the sky ----
export const HAZE_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o; uniform highp sampler2D tDepth; uniform vec4 uSunSky;
${SKY_LOOKUP}
void main() {
  float d = texelFetch(tDepth, ivec2(gl_FragCoord.xy), 0).r;
  if (d == SKY_DEPTH) discard;
  vec3 rel = relPos(gl_FragCoord.xy * uRes.zw, d); float dist = length(rel); vec3 dir = rel / dist;
  float k = uFog.y, h0 = max(uCam.y - uFog.z, 0.0), dy = dir.y * dist, x = k * dy;
  float od = uFog.x * dist * exp(-k * h0) * (abs(x) > 1e-3 ? (1.0 - exp(-x)) / x : 1.0);
  vec3 T = exp(-od * vec3(0.85, 1.0, 1.25));
  float mu = dot(dir, uSunDir.xyz), g = 0.72, ph = (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5) * 0.08;
  vec3 in0 = skyMap(normalize(vec3(dir.x, max(dir.y, 0.0) + 0.035, dir.z))) + uSunCol.rgb * ph * 0.12;
  o = vec4(in0 * (1.0 - T), dot(T, vec3(0.3333)));
}`;

// ---- temporal anti-aliasing and upscaling ----
export const TAA_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform sampler2D tColor, tHistory, tVelocity; uniform highp sampler2D tDepth; uniform vec4 uOut; uniform float uReset;
vec3 enc(vec3 c) { c = c / (1.0 + max(c.r, max(c.g, c.b))); return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 dec(vec3 y) { vec3 c = vec3(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z); c = max(c, 0.0); return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-4); }
vec3 history(vec2 uv) {                                            // sharp cubic filter in five reads
  vec2 p = uv * uOut.xy, c = floor(p - 0.5) + 0.5, f = p - c;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
  vec2 w12 = w1 + w2, t12 = (c + w2 / w12) * uOut.zw, t0 = (c - 1.0) * uOut.zw, t3 = (c + 2.0) * uOut.zw;
  vec4 r = vec4(texture(tHistory, vec2(t12.x, t0.y)).rgb, 1.0) * (w12.x * w0.y) + vec4(texture(tHistory, vec2(t0.x, t12.y)).rgb, 1.0) * (w0.x * w12.y)
    + vec4(texture(tHistory, t12).rgb, 1.0) * (w12.x * w12.y) + vec4(texture(tHistory, vec2(t3.x, t12.y)).rgb, 1.0) * (w3.x * w12.y) + vec4(texture(tHistory, vec2(t12.x, t3.y)).rgb, 1.0) * (w12.x * w3.y);
  return max(r.rgb / r.a, 0.0);
}
void main() {
  vec2 p = vUv * uRes.xy; ivec2 c = ivec2(p), lim = ivec2(uRes.xy) - 1;
  vec3 m1 = vec3(0.0), m2 = vec3(0.0), sum = vec3(0.0); float ws = 0.0, wm = 0.0, best = SKY_DEPTH; ivec2 bp = c;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    ivec2 q = clamp(c + ivec2(x, y), ivec2(0), lim);
    vec3 k = enc(texelFetch(tColor, q, 0).rgb); float d = texelFetch(tDepth, q, 0).r;
    vec2 off = vec2(q) + 0.5 - uScale.zw - p; float w = exp(-2.3 * dot(off, off) * UPSHARP);
    sum += k * w; ws += w; wm = max(wm, w); m1 += k; m2 += k * k;
    if (NEARER(d, best)) { best = d; bp = q; }
  }
  vec3 now = sum / ws, mean = m1 / 9.0, dev = sqrt(max(m2 / 9.0 - mean * mean, 0.0));
  vec2 vel = texelFetch(tVelocity, bp, 0).rg, prev;
  if (vel.x < 100.0) prev = vUv - vel;
  else {
    vec3 rel = relPos((vec2(bp) + 0.5) * uRes.zw, best); vec4 q = uVPPrev * vec4(rel, best == SKY_DEPTH ? 0.0 : 1.0); vec4 n = uVPNow * vec4(rel, best == SKY_DEPTH ? 0.0 : 1.0);
    prev = vUv - (n.xy / n.w - q.xy / q.w) * 0.5;
  }
  if (uReset > 0.5 || any(lessThan(prev, vec2(0.0))) || any(greaterThan(prev, vec2(1.0)))) { o = vec4(dec(now), 1.0); return; }
  float speed = length((vUv - prev) * uOut.xy), box = mix(1.6, 0.9, saturate(speed * 0.12));
  vec3 h = enc(history(prev)), lo = mean - dev * box, hi = mean + dev * box, mid = (lo + hi) * 0.5, ext = (hi - lo) * 0.5 + 1e-4, t = abs((h - mid) / ext);
  float mt = max(t.x, max(t.y, t.z)); if (mt > 1.0) h = mid + (h - mid) / mt;
  float k = clamp(0.09 * wm / 0.75 + saturate(speed * 0.02) * 0.08, 0.03, 0.25);
  o = vec4(dec(mix(h, now, k)), 1.0);
}`;

// ---- bloom: thirteen reads down, nine up (Jimenez 2014) ----
export const BLOOM_DOWN_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 d) { vec3 c = texture(tIn, vUv + d * uTexel).rgb; return uFirst > 0.5 ? c / (1.0 + lum(c) * 0.12) : c; }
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
in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tIn, tBloom; uniform vec4 uOut; uniform vec4 uLook;   // bloom, sharpness, vignette, saturation
vec3 agx(vec3 v) {                                                 // AgX tone curve (Sobotka; polynomial by Wrensch), a little more contrast
  const mat3 M = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
  const mat3 I = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
  v = M * v; v = clamp(log2(max(v, 1e-10)), -12.47393, 4.026069); v = (v + 12.47393) / 16.5;
  vec3 x2 = v * v, x4 = x2 * x2; v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
  float l = lum(v); v = pow(max(v, 0.0), vec3(1.22)); v = lum(v) + uLook.w * (v - lum(v));
  return I * v;
}
vec3 at(vec2 uv) { return texture(tIn, uv).rgb; }
void main() {
  vec3 c = at(vUv), n = at(vUv + vec2(0, uOut.w)), s = at(vUv - vec2(0, uOut.w)), e = at(vUv + vec2(uOut.z, 0)), w = at(vUv - vec2(uOut.z, 0));
  float lc = lum(c), lo = min(lc, min(min(lum(n), lum(s)), min(lum(e), lum(w)))), hi = max(lc, max(max(lum(n), lum(s)), max(lum(e), lum(w))));
  float amp = sqrt(saturate(min(lo, 1.0 / (1.0 + hi)) / max(hi, 1e-4)));      // contrast-adaptive sharpening
  float k = -amp * uLook.y * 0.2; c = max((c + (n + s + e + w) * k) / (1.0 + 4.0 * k), 0.0);
  c = mix(c, texture(tBloom, vUv).rgb, uLook.x);
  vec2 q = vUv - 0.5; c *= 1.0 - uLook.z * dot(q, q);
  c = agx(c); c = pow(max(c, 0.0), vec3(2.2)); c = toSrgb(c);
  o = vec4(c + (ign(gl_FragCoord.xy) - 0.5) / 255.0, 1.0);
}`;

// Shows one of the renderer's buffers instead of the picture (renderer.debug = 'albedo', 'normal', 'rough', 'sky', 'ao', 'depth', 'light', 'model').
export const DEBUG = ['', 'albedo', 'normal', 'rough', 'sky', 'ao', 'depth', 'light', 'model', 'metal', 'history'];
export const DEBUG_FS = `${COMMON}${GBUFFER_IN}
in vec2 vUv; layout(location = 0) out vec4 o; uniform int uWhat; uniform sampler2D tIn, tAo, tLit;
void main() {
  ivec2 px = ivec2(vUv * uRes.xy); Surface s = readSurface(px); float d = texelFetch(tDepth, px, 0).r; vec3 c = vec3(0.0);
  if (uWhat == 1) c = toSrgb(s.albedo); else if (uWhat == 2) c = s.normal * 0.5 + 0.5; else if (uWhat == 3) c = vec3(s.rough); else if (uWhat == 4) c = vec3(s.sky);
  else if (uWhat == 5) c = vec3(s.ao * texelFetch(tAo, px / 2, 0).r); else if (uWhat == 6) c = vec3(log2(1.0 + viewZ(d)) / 14.0); else if (uWhat == 7) { c = texelFetch(tLit, px, 0).rgb; c = toSrgb(c / (1.0 + c)); }
  else if (uWhat == 8) c = 0.5 + 0.5 * cos(float(s.model) * vec3(1.7, 2.9, 4.3)); else if (uWhat == 9) c = vec3(s.metal, s.extra, s.moving); else { c = texture(tIn, vUv).rgb; c = toSrgb(c / (1.0 + c)); }
  o = vec4(c, 1.0);
}`;
