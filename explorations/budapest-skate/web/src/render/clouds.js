// Clouds.  A volume of water drops is traced once for every direction of the upper half of the sky into a square map (octahedral, about
// 1024 texels wide), a few tiles per frame.  Such a map is a key frame: it belongs to one moment, one place and one position of the sun.
// Two key frames are always blended while the third is being drawn, and each is shifted for the wind and the way of the camera since then,
// so nothing jumps.  The map holds shares of light, not colours: r direct sun, g light of the sky, b light from the ground, a what
// passes through.  The colours are put in when the map is read, so that they follow the clock at once.
// The same volume is traced along the sun into a map of shadows on the city.
import { COMMON } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { clamp, lerp, smooth } from '../core/math.js';
import { SIZE } from './cloud_noise.js';
import { closedCover } from './air.js';

export const W_TILE = 36864;                                       // metres after which the weather map repeats; the other sizes divide it
const B_TILE = 4096, D_TILE = 768, C_TILE = 36864;                 // billows, small billows, ice clouds
export const CLOUD_PLANE = 1500;                                   // height above the sea at which the maps are pinned to the clouds
const ICE_HEIGHT = 9000;
const SHADOW_SPAN = 18432, SHADOW_SIZE = 512;                      // metres and texels of the shadow map (it repeats)
export const SECTORS = 8, BANDS = 4;                               // directions in which the light of the clouds is measured for the ambient light

// ---- the volume ----
// All lengths in metres.  x and z move with the wind.
const VOLUME = `
uniform sampler3D tShape, tDetail; uniform sampler2D tWeather;
uniform vec4 uForm;                                                // cover, 0 layers .. 1 heaps, height of the base, thickness
uniform vec4 uForm2;                                               // extinction per metre, depth of the billows, depth of the small ones, waviness of the base
uniform vec4 uDrift;                                               // slow change of the billows; w: metres of cloud that a closed layer has everywhere
#define RIM 1700.0
// Metres inside the smooth outline of the cloud (negative: outside).  up: metres to its top, low: metres above its base
float hull(vec3 p, out float up, out float low) {
  vec4 w = textureLod(tWeather, p.xz / ${W_TILE}.0, 0.0);
  float m = mix(w.g, w.r, uForm.y) - 1.0 + uForm.x, rim = m * RIM, deep = saturate(m / uForm.x), base = uForm.z + (w.a - 0.5) * uForm2.w;
  float rise = uForm.w * (0.5 + w.b) * mix(0.14 + 0.86 * deep * sqrt(deep), 1.0 - exp(-max(rim, 0.0) / 260.0), uForm.y) + uDrift.w;   // layers are thin in the seams between their lumps
  low = p.y - base; up = base + rise - p.y;
  return min(rim, min(up, low * 2.5));
}
// The same with billows cut into it.  soft: metres over which the edge fades: crisp on the billows, torn between them
float body(vec3 p, float lod, out float up, out float low, out float soft) {
  float d = hull(p, up, low); soft = 40.0; if (d < -60.0) return d;
  float n = 1.0 - textureLod(tShape, (p + uDrift.xyz) / ${B_TILE}.0, lod).r;
  soft = 14.0 + 150.0 * n * n;
  return d - n * uForm2.y * mix(0.3, 1.0, saturate(low / 260.0));
}
float fray(vec3 p, float lod, float low) {                         // small billows at the edge; threads at the base
  float n = textureLod(tDetail, (p + uDrift.xyz * 1.7) / ${D_TILE}.0, lod).r;
  return mix(n, 1.0 - n, saturate(low / 90.0)) * uForm2.z;
}
// Drops grow on their way up, so a cloud is thin at its base.
float water(float d, float soft, float low) { return saturate(d / soft) * mix(0.22, 1.0, saturate(low / 240.0)); }
`;

// The upper half of all directions on a square: (0, 0) .. (1, 1), the horizon is its rim.
export const HEMI = `
vec3 hemiDir(vec2 uv) { vec2 e = uv * 2.0 - 1.0, p = vec2(e.x + e.y, e.x - e.y) * 0.5; return normalize(vec3(p.x, max(1.0 - abs(p.x) - abs(p.y), 0.0), p.y)); }
// The map holds shares of three lights (sun up to 3, sky, ground) and what passes through, in 8 bits: the square root of the shares, with noise below one step, so that no steps show.
vec4 packCloud(vec4 c, float noise) { return vec4(sqrt(saturate(c.rgb / vec3(3.0, 1.0, 1.0))) + (noise - 0.5) / 255.0, c.a); }
vec4 openCloud(vec4 c) { return vec4(c.rgb * c.rgb * vec3(3.0, 1.0, 1.0), c.a); }
vec2 hemiUv(vec3 d) { vec2 p = d.xz / (abs(d.x) + abs(d.y) + abs(d.z)); return vec2(p.x + p.y, p.x - p.y) * 0.5 + 0.5; }
`;
const RADIUS = 6371000;

const MAP_FS = `${COMMON}${VOLUME}${HEMI}
layout(location = 0) out vec4 o;
uniform vec3 uEye, uLight; uniform float uSize;
float shell(float y, float mu) { float c = (y - uEye.y) * (2.0 * ${RADIUS}.0 + y + uEye.y), b = (${RADIUS}.0 + uEye.y) * mu; return c / (b + sqrt(b * b + c)); }
float thick(vec3 p, float t) {                                     // optical depth from a point towards the light
  float s = 0.0, len = 14.0, at = 0.0;
  for (int i = 0; i < 6; i++) {
    at += len * 0.5; vec3 q = p + uLight * at; float up, low, soft, d = body(q, 0.0, up, low, soft); if (i < 3 && d > 0.0) d -= fray(q, 0.0, low);
    s += water(d, soft, low) * len; at += len * 0.5; len *= 2.1;
  }
  return s * uForm2.x;
}
void main() {
  vec3 dir = hemiDir(gl_FragCoord.xy / uSize); if (dir.y < 0.011) dir = normalize(vec3(dir.x, 0.011, dir.z));             // lower down the clouds are too far away to be traced, and hidden in the haze
  float mu = dir.y, lo = uForm.z - uForm2.w * 0.5 - 5.0, hi = uForm.z + uForm2.w * 0.5 + uForm.w * 1.5 + uDrift.w;
  float t = shell(lo, mu), end = min(shell(hi, mu), 90000.0), foot = 2.2 / uSize, T = 1.0, c = dot(dir, uLight); vec3 L = vec3(0.0);
  t += ign(gl_FragCoord.xy) * 20.0;
  // light scattered once goes mostly forward; light scattered many times comes from everywhere
  float g1 = 0.80, g2 = -0.25, once = 0.0796 * mix((1.0 - g1 * g1) / pow(1.0 + g1 * g1 - 2.0 * g1 * c, 1.5), (1.0 - g2 * g2) / pow(1.0 + g2 * g2 - 2.0 * g2 * c, 1.5), 0.35);
  float half1 = 0.0796 * (1.0 - 0.16) / pow(1.0 + 0.16 - 0.8 * c, 1.5);
  for (int i = 0; i < STEPS; i++) {
    if (t > end || T < 0.012) break;
    vec3 p = uEye + dir * t; p.y += t * t * (1.0 - mu * mu) / (2.0 * ${RADIUS}.0);
    float up, low, soft, lod = max(0.0, log2(t * foot / 43.0)), d = body(p, lod, up, low, soft), fine = max(11.0, t * foot * 1.2);
    if (d < -8.0) { t += max(clamp(-d * 0.55, fine, 420.0 + t * 0.012), (end - t) / float(STEPS - i) * 0.6); continue; }   // the steps must last to the end of the layer
    d -= fray(p, max(0.0, log2(t * foot / 12.0)), low);
    float k = water(d, max(soft, t * foot * 1.6), low);
    if (k > 0.0) {
      float ext = k * uForm2.x, e = exp(-ext * fine), tau = thick(p, t), above = max(up, 0.0) * uForm2.x * 0.8;
      float inner = 0.55 + 0.45 * saturate(d / 90.0);              // light gathers inside a billow and leaves it at the edge
      float sun = once * exp(-tau) + half1 * 0.7 * exp(-0.33 * tau) + (0.145 * exp(-0.15 * tau) + 0.06 * exp(-0.04 * tau)) * inner;       // the sunny side of a thick cloud is as bright as snow
      sun += 0.30 * (1.0 - 0.45 * uForm.y) * max(uLight.y, 0.0) / (1.0 + 0.20 * above) * (1.0 - exp(-0.12 * tau) * uForm.y);   // what seeps through from above
      float sky = mix(1.0 / (1.0 + 0.10 * above), 0.35, 0.25 * uForm.y), gnd = exp(-low * uForm2.x * 0.10);
      L += T * (1.0 - e) * vec3(sun, sky, gnd); T *= e;
    }
    t += fine;
  }
  L /= max(1.0 - T, 1e-4); T = saturate((T - 0.012) / 0.988);
  o = packCloud(vec4(L * (1.0 - T), T), ign(gl_FragCoord.xy + 17.0));
}`;

// ---- shadows of the clouds, on the plane at CLOUD_PLANE, seen along the light ----
const SHADOW_FS = `${COMMON}${VOLUME}
layout(location = 0) out vec4 o;
uniform vec3 uLight; uniform vec2 uCenter;                         // the place around which the repeating map is laid out
void main() {
  vec2 q = gl_FragCoord.xy / ${SHADOW_SIZE}.0 * ${SHADOW_SPAN}.0; q += round((uCenter - q) / ${SHADOW_SPAN}.0) * ${SHADOW_SPAN}.0;
  float lo = uForm.z - uForm2.w * 0.5, hi = uForm.z + uForm2.w * 0.5 + uForm.w * 1.5 + uDrift.w, dy = (hi - lo) / float(TAPS), s = 0.0; vec2 slope = uLight.xz / max(uLight.y, 0.08);
  for (int i = 0; i < TAPS; i++) {
    float y = lo + (float(i) + 0.5) * dy, up, low, soft; vec3 p = vec3(q + slope * (y - ${CLOUD_PLANE}.0), y).xzy;
    s += saturate((body(p, 0.0, up, low, soft) - uForm2.z * 0.4) / 60.0);
  }
  o = vec4(exp(-s * dy * uForm2.x / max(uLight.y, 0.08) * 0.35));
}`;

// ---- light that comes from the clouds, for the harmonics of the sky: means of the map over sectors of equal weight ----
const SEEN_FS = `${COMMON}${HEMI}
layout(location = 0) out vec4 o; uniform sampler2D tMap;
void main() {
  vec4 s = vec4(0.0); vec2 c = floor(gl_FragCoord.xy);
  for (int j = 0; j < 6; j++) for (int i = 0; i < 6; i++) {
    float y = sqrt((c.y + (float(j) + 0.5) / 6.0) / ${BANDS}.0), a = (c.x + (float(i) + 0.5) / 6.0) / ${SECTORS}.0 * 2.0 * PI, r = sqrt(1.0 - y * y);
    s += openCloud(textureLod(tMap, hemiUv(vec3(cos(a) * r, y, sin(a) * r)), 0.0));
  }
  s /= 36.0; o = vec4(sqrt(s.r * 0.5), s.gba);
}`;

// ---- reading the map (sky, reflections) ----
// Usage: put CLOUD_LOOKUP behind COMMON and SKY_LOOKUP, call g.clouds.uniforms(u, unit) for the program (three texture units from `unit` on).
// Reflections and the probe have it cheaper with skyAt() from sky.js, a small picture of the finished sky.
export const CLOUD_LOOKUP = `${HEMI}
uniform sampler2D tCloudA, tCloudB, tIce; uniform vec4 uCloudShiftA, uCloudShiftB, uCloudMix, uIce; uniform vec3 uCloudSun[3], uCloudMoon, uCloudSky, uCloudGround, uIceSun; uniform vec2 uCloudAz;
float shellAt(float mu, float up) { return 2.0 * up / (mu + sqrt(mu * mu + up * ${2 / RADIUS})); }   // distance to a layer that many metres above the camera, on the round earth
vec2 cloudUv(vec3 d, vec4 shift) {                                 // shift: way of the camera against the clouds since the map was drawn; w: height of the clouds above the camera
  vec3 q = d * shellAt(d.y, shift.w) + shift.xyz; return hemiUv(vec3(q.x, max(q.y, 0.0), q.z));
}
vec2 curl(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash22(i), hash22(i + vec2(1, 0)), f.x), mix(hash22(i + vec2(0, 1)), hash22(i + vec2(1, 1)), f.x), f.y) - 0.5; }
// Detail finer than the map: its texels are pushed about a little, and edges are bitten into, so that they look torn instead of blurred.
vec4 cloudTexel(sampler2D t, vec2 uv, bool crisp) {
  if (!crisp) return openCloud(textureLod(t, uv, 0.0));
  float s = float(textureSize(t, 0).x); vec2 p = uv * s, w = curl(p * 0.27) * 1.5 + curl(p * 0.71 + 7.7) * 0.55;
  vec4 m = openCloud(textureLod(t, uv + w / s, 0.0)); float a = 1.0 - m.a, n = length(curl(p * 0.61 + 3.1)) + 0.5 * length(curl(p * 1.37 + 5.9));
  float k = 1.0 - m.a * saturate((n - 0.42) * 2.2); return vec4(m.rgb * k, 1.0 - a * k);
}
vec4 cloudsAt(vec3 d, bool crisp) {                                // colour (premultiplied) and what passes through; crisp: for the picture itself, not for reflections
  vec4 a = cloudTexel(tCloudA, cloudUv(d, uCloudShiftA), crisp), b = cloudTexel(tCloudB, cloudUv(d, uCloudShiftB), crisp), m = mix(a, b, uCloudMix.x);
  float x = clamp(dot(uCloudAz, d.xz) * shellAt(d.y, uCloudShiftB.w) / 75000.0, -1.0, 1.0);                    // clouds towards the sun see it higher
  vec3 sun = mix(uCloudSun[0], x > 0.0 ? uCloudSun[1] : uCloudSun[2], abs(x));
  return vec4(mix(a.r * mix(sun, uCloudMoon, uCloudMix.z), b.r * mix(sun, uCloudMoon, uCloudMix.w), uCloudMix.x) + m.g * uCloudSky + m.b * uCloudGround, m.a);
}
vec4 iceAt(vec3 d, float mu) {                                     // thin fibres high above
  vec2 q = (d.xz * shellAt(d.y, uIce.z) + uIce.xy) / ${C_TILE}.0;
  vec2 a = texture(tIce, q).rg, b = texture(tIce, q * 0.31 + 0.31).rg; float fine = texture(tIce, q * 2.7 + 0.17).r * 0.6 + a.r * 0.4;
  float where = saturate((b.g * 0.55 + a.g * 0.45 - 1.0 + uIce.w) / 0.6), n = where * where * (0.15 + 1.1 * a.r * a.r) + where * fine * fine * a.r;
  float od = n * 0.62 * smoothstep(0.01, 0.10, d.y), ph = 0.55 + 0.35 * mu * mu + 0.9 * pow(saturate(mu), 24.0);
  return vec4((uIceSun * ph + uCloudSky * 0.8) * (1.0 - exp(-od)), exp(-od));
}
// c: all that lies behind the clouds; air: colour of the air in front of them (airLight)
vec3 applyClouds(vec3 c, vec3 air, vec3 d, bool crisp) {
  vec4 ice = iceAt(d, dot(d.xz, uCloudAz)); c = c * ice.a + ice.rgb;
  vec4 m = cloudsAt(d, crisp); float far = exp(-uCloudMix.y * shellAt(d.y, uCloudShiftB.w));                          // the air in front of a far cloud hides it
  return c * m.a + m.rgb * far + air * (1.0 - m.a) * (1.0 - far);
}
`;

const CYCLE = 1.7;                                                 // seconds for one key frame
const GRID = [16, 8];                                              // tiles of a key frame, across and down
const wrap = (x, m) => ((x % m) + m) % m;
const angle = (a, b) => Math.acos(clamp(a[0] * b[0] + a[1] * b[1] + a[2] * b[2], -1, 1));

export class Clouds {
  static always = true;                                            // the sky cannot do without them, whatever ?parts= says
  name = 'clouds';

  constructor(g) {
    this.g = g; const { gpu } = g, q = g.renderer.q, F = FULLSCREEN_VS;
    this.prog = {
      map: gpu.program('cloudMap', F, MAP_FS, { defines: { STEPS: 90 } }), shadow: gpu.program('cloudShadow', F, SHADOW_FS, { defines: { TAPS: 12 } }),
      seen: gpu.program('cloudSeen', F, SEEN_FS),
    };
    this.wind = [0, 0]; this.ice = [0, 0]; this.life = 0;          // way of the clouds since the start, metres; age in seconds
    this.seen = null;                                              // light of the clouds by direction: {data, open}
  }

  async init() {
    const { gpu } = this.g, gl = gpu.gl;
    const w = new Worker(new URL('./atmosphere_worker.js', import.meta.url), { type: 'module' });
    const n = await new Promise((ok, no) => { w.onmessage = (e) => ok(e.data); w.onerror = (e) => no(new Error('Cloud noise worker: ' + e.message)); w.postMessage({ noise: true }); });
    w.terminate();
    const vol = (data, s) => {
      const t = gpu.texture({ target: gl.TEXTURE_3D, format: gl.R8, w: s, h: s, d: s, levels: 4, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT });
      gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, 0, s, s, s, gl.RED, gl.UNSIGNED_BYTE, data); gl.generateMipmap(gl.TEXTURE_3D); return t;
    };
    const flat = (data, s, format, layout) => {
      const t = gpu.texture({ format, w: s, h: s, levels: Math.log2(s) + 1, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT, aniso: 4 });
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, s, s, layout, gl.UNSIGNED_BYTE, data); gl.generateMipmap(gl.TEXTURE_2D); return t;
    };
    this.tex = { shape: vol(n.shape, SIZE.shape), detail: vol(n.detail, SIZE.detail), weather: flat(n.weather, SIZE.weather, gl.RGBA8, gl.RGBA), ice: flat(n.cirrus, SIZE.cirrus, gl.RG8, gl.RG) };
    this.keys = [{}, {}, {}]; this.resize(this.g, this.g.renderer);
    this.shade = gpu.texture({ format: gl.R8, w: SHADOW_SIZE, h: SHADOW_SIZE, wrap: gl.REPEAT }); this.shadeFb = gpu.target([this.shade]);
    this.seenFb = gpu.target([gpu.texture({ format: gl.RGBA8, w: SECTORS, h: BANDS, filter: gl.NEAREST })]);
    this.pbo = gpu.buffer(SECTORS * BANDS * 4, gl.PIXEL_PACK_BUFFER, gl.STREAM_READ); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
  }

  resize(g, r) {                                                   // about two pixels of the picture for one texel of the map
    if (!this.keys || !r.H) return;                                // too early: init() comes back to it
    const { gpu } = g, gl = gpu.gl, size = clamp(Math.round(1024 * Math.sqrt(r.q.clouds) * Math.min(1, r.H / 1080) / 128), 4, 16) * 128; if (size === this.size) return;
    this.giveBack(g); this.size = size;
    for (const k of this.keys) { k.tex = gpu.texture({ format: gl.RGBA8, w: size, h: size }); k.fb = gpu.target([k.tex]); }
    r.reset = true;
  }
  giveBack({ gpu }) { for (const k of this.keys ?? []) if (k.tex) { gpu.free(k.tex); gpu.gl.deleteFramebuffer(k.fb); k.tex = null; } this.size = 0; }

  update(g, dt) {
    const a = g.air, v = lerp(6, 17, a.wind) * dt;
    this.wind = [this.wind[0] + Math.sin(a.windDir) * v, this.wind[1] - Math.cos(a.windDir) * v];
    this.ice = [this.ice[0] + Math.sin(a.windDir - 0.4) * 20 * dt, this.ice[1] - Math.cos(a.windDir - 0.4) * 20 * dt];
    this.life = wrap(this.life + dt, 40960);
  }

  // Place, time and weather of a new key frame.
  freeze(k, light, moon = false) {
    const { cam, air } = this.g;
    k.cam = [cam.pos[0], clamp(cam.pos[1], 0, air.base - 250), cam.pos[2]]; k.wind = [...this.wind]; k.life = this.life; k.light = [...light]; k.moon = moon;
    k.eye = [wrap(k.cam[0] - this.wind[0], W_TILE), k.cam[1], wrap(k.cam[2] - this.wind[1], W_TILE)];
    k.form = { cover: closedCover(air.cover), heaps: air.heaps, base: air.base, thick: air.thick, ext: air.ext, billow: air.billow, fray: air.fray, wave: air.wave, least: Math.max(air.rain, air.flakes) * air.billow * 0.8 };   // no blue sky through clouds that rain
    return k;
  }

  volume(u, k) {                                                   // uniforms of the volume
    const { gpu } = this.g, gl = gpu.gl, f = k.form, T = this.tex;
    [['tShape', T.shape], ['tDetail', T.detail], ['tWeather', T.weather]].forEach(([n, t], i) => { if (u[n]) { gpu.bind(i, t); gl.uniform1i(u[n], i); } });
    gl.uniform4f(u.uForm, f.cover, f.heaps, f.base, f.thick); gl.uniform4f(u.uForm2, f.ext, f.billow, f.fray, f.wave);
    gl.uniform4f(u.uDrift, k.life * 0.6, -k.life * 0.9, k.life * 0.3, f.least); gl.uniform3f(u.uLight, ...k.light);
  }

  drawMap(k, x, y, w, h) {
    const { gpu } = this.g, gl = gpu.gl, S = this.size;
    gpu.bindTarget(k.fb, S, S); gl.scissor(x, y, w, h);
    const u = gpu.use(this.prog.map); this.volume(u, k); gl.uniform3f(u.uEye, ...k.eye); gl.uniform1f(u.uSize, S);
    gpu.fullscreen();
  }

  drawShade(k, y, h, share) {                                      // rows y to y + h; share: how much of the new value goes in
    const { gpu } = this.g, gl = gpu.gl, S = SHADOW_SIZE, l = k.light, up = (CLOUD_PLANE - k.eye[1]) / Math.max(l[1], 0.08);
    gpu.bindTarget(this.shadeFb, S, S); gl.scissor(0, y, S, h);
    if (share < 1) { gl.enable(gl.BLEND); gl.blendColor(0, 0, 0, share); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); }
    const u = gpu.use(this.prog.shadow); this.volume(u, k); gl.uniform2f(u.uCenter, k.eye[0] + l[0] * up, k.eye[2] + l[2] * up);
    gpu.fullscreen(); gl.disable(gl.BLEND);
  }

  // Means of a finished key frame.  wait: at a jump the numbers are needed in the same frame
  measure(k, wait) {
    const { gpu } = this.g, gl = gpu.gl, n = SECTORS * BANDS * 4, b = new Uint8Array(n);
    gpu.bindTarget(this.seenFb, SECTORS, BANDS); const u = gpu.use(this.prog.seen); gpu.bind(0, k.tex); gl.uniform1i(u.tMap, 0); gpu.fullscreen();
    if (wait) { gl.readPixels(0, 0, SECTORS, BANDS, gl.RGBA, gl.UNSIGNED_BYTE, b); if (this.sync) { gl.deleteSync(this.sync); this.sync = null; } this.take(b); this.seen = this.goal; return; }
    if (this.sync) return;
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.readPixels(0, 0, SECTORS, BANDS, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
  }
  collect() {                                                      // the answer, some frames later
    const { gpu } = this.g, gl = gpu.gl;
    if (!this.sync || gl.clientWaitSync(this.sync, 0, 0) === gl.TIMEOUT_EXPIRED) return;
    const b = new Uint8Array(SECTORS * BANDS * 4); gl.deleteSync(this.sync); this.sync = null;
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, b); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); this.take(b);
  }
  take(b) {
    const data = Float32Array.from(b, (v) => v / 255); let open = 0;
    for (let i = 0; i < b.length; i += 4) { data[i] = data[i] * data[i] * 2; open += data[i + 3]; }
    this.goal = { data, open: open / (SECTORS * BANDS) };
  }

  // Start, or a jump in time or weather: everything at once.  Called by the sky before it adds up the light.
  restart(cloudLight, moon, sceneLight) {
    const { gpu } = this.g, gl = gpu.gl, S = this.size;
    gpu.depthTest(false, false); gl.disable(gl.BLEND); gl.enable(gl.SCISSOR_TEST);
    this.drawMap(this.freeze(this.keys[0], cloudLight, moon), 0, 0, S, S); this.drawShade(this.shadeKey = this.freeze({}, sceneLight), 0, SHADOW_SIZE, 1);
    gl.disable(gl.SCISSOR_TEST);
    this.measure(this.keys[0], true); gpu.depthTest(true);
    this.alone = true; this.t = 0; this.tile = 0; this.row = 0; this.freeze(this.keys[2], cloudLight, moon); this.fresh = true;
  }

  prepare(g, r) {
    const { gpu } = g, gl = gpu.gl, L = r.light, S = this.size, tiles = GRID[0] * GRID[1], C = this.keys[2], tw = S / GRID[0], th = S / GRID[1];
    this.collect();
    if (this.goal && this.seen !== this.goal) { const k = 1 - Math.exp(-(g.dt ?? 0) * 1.5), a = this.seen; this.seen = { data: a.data.map((v, i) => lerp(v, this.goal.data[i], k)), open: lerp(a.open, this.goal.open, k) }; if (Math.abs(this.seen.open - this.goal.open) < 1e-3 && k > 0) this.seen = this.goal; }
    if (!r.reset) {
      const B = this.keys[this.alone ? 0 : 1], late = Math.max(angle(B.light, L.cloudDir) / 0.03, Math.abs(B.form.cover - closedCover(g.air.cover)) / 0.05);
      this.t += (g.dt ?? 0) / CYCLE * clamp(late, 1, 4);           // faster when the sun or the weather run
      gpu.depthTest(false, false); gl.enable(gl.SCISSOR_TEST);
      const due = Math.min(tiles, Math.ceil(this.t * tiles));
      for (; this.tile < due; this.tile++) this.drawMap(C, this.tile % GRID[0] * tw, Math.floor(this.tile / GRID[0]) * th, tw, th);
      const rows = Math.min(SHADOW_SIZE, Math.ceil(this.t * SHADOW_SIZE)) - this.row;
      if (rows > 0) { this.drawShade(this.shadeKey, this.row, rows, 0.5); this.row += rows; }
      gl.disable(gl.SCISSOR_TEST); gpu.depthTest(true);
      if (this.t >= 1) {                                           // the new key frame is finished: go on to it
        const [a, b, c] = this.keys; this.keys = this.alone ? [a, c, b] : [b, c, a]; this.alone = false;
        this.measure(c, false); this.t = 0; this.tile = 0; this.row = 0; this.freeze(this.keys[2], L.cloudDir, L.cloudMoon); this.shadeKey = this.freeze({}, L.dir);
      }
    }
    r.cloudShadow = this.shade; r.cloudMap = [wrap(-this.wind[0] / SHADOW_SPAN, 1), wrap(-this.wind[1] / SHADOW_SPAN, 1), 1 / SHADOW_SPAN, 1];
  }

  // For every program that contains CLOUD_LOOKUP; takes three texture units from `unit` on.
  uniforms(u, unit) {
    const { gpu, cam, sky, renderer, air } = this.g, gl = gpu.gl, L = renderer.light, x = sky.exposure, A = this.keys[0], B = this.keys[this.alone ? 0 : 1], rgb = (loc, c) => { if (loc) gl.uniform3f(loc, c[0] * x, c[1] * x, c[2] * x); };
    [['tCloudA', A.tex], ['tCloudB', B.tex], ['tIce', this.tex.ice]].forEach(([n, t], i) => { if (u[n]) { gpu.bind(unit + i, t); gl.uniform1i(u[n], unit + i); } });
    const shift = (loc, k) => gl.uniform4f(loc, cam.pos[0] - k.cam[0] - (this.wind[0] - k.wind[0]), cam.pos[1] - k.cam[1], cam.pos[2] - k.cam[2] - (this.wind[1] - k.wind[1]), Math.max(300, air.base + 0.35 * air.thick - cam.pos[1]));
    if (u.uCloudShiftA) { shift(u.uCloudShiftA, A); shift(u.uCloudShiftB, B); }
    gl.uniform4f(u.uCloudMix, smooth(0, 1, this.t), air.haze * 0.55 / 1200 + 1.0e-5, A.moon ? 1 : 0, B.moon ? 1 : 0);
    if (u.uCloudSun) gl.uniform3fv(u.uCloudSun, [...L.cloudSun, ...L.cloudNear, ...L.cloudFar].map((c) => c * x));
    rgb(u.uCloudMoon, L.cloudMoonlight); rgb(u.uCloudSky, L.cloudSky); rgb(u.uCloudGround, L.cloudGround);
    if (u.uIce) { gl.uniform4f(u.uIce, cam.pos[0] - this.ice[0], cam.pos[2] - this.ice[1], ICE_HEIGHT - cam.pos[1], air.ice); rgb(u.uIceSun, L.iceSun.map((c) => c * 0.16)); }
    const s = sky.sun.dir, h = Math.hypot(s[0], s[2]) || 1; gl.uniform2f(u.uCloudAz, s[0] / h, s[2] / h);
  }
}
