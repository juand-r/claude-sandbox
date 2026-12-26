// Falling rain and snow, and what they do to surfaces.
// Drops and flakes live in boxes that repeat around the camera.  Each is drawn as the line it covers while a shutter is open, seen from the moving
// camera, so rain slants towards somebody who rides fast.  They are drawn over the finished picture: the temporal filter would wipe them out.
// A map of the scene from above keeps them out from under roofs and puts the splashes on the ground.
import { COMMON, LIGHT, TONE } from '../core/glsl.js';
import { orthographic, viewRotation, mul, frustumPlanes, clamp, lerp } from '../core/math.js';
import { FOG_LAYERS } from './sky.js';
import { LAMP_COLOR } from '../world/lamps.js';

// ---- wet and snowy surfaces, for the light pass (needs COMMON and the struct Surface) ----
// Grass takes the water in: no film, no mirror.  It is known by its roughness of exactly 1 (ground.js, grass_shaders.js), which holds for brown grass in autumn too; other ground stays at 0.98 or below.
// Surface.bare is the share of snow and standing water that is kept away (wheel tracks, cleared pavements, grates).
export const SURFACE_WEATHER = `
float sparkle = 0.0, film = 0.0;                                   // sun caught by single crystals of snow; film of water, which mirrors half as much as stone when seen from above
vec2 rings(vec2 p, float t) {                                      // slope of standing water in the rain
  vec2 s = vec2(0.0);
  for (int k = 0; k < 3; k++) {
    float cell = 0.21 + 0.09 * float(k); vec2 q = p / cell + float(k) * 17.3, c = floor(q);
    float r = hash12(c + float(k) * 7.7), u = t * (1.7 + 0.6 * r) + r * 9.0, n = floor(u), f = u - n;
    if (hash12(c * 1.3 + n * 3.1) > uFall.x) continue;             // no drop this time
    vec2 o = q - c - 0.3 - 0.4 * hash22(c + n * 1.9); float d = length(o), x = (d - 0.06 - f * 0.42) * 38.0;
    s += o / max(d, 0.01) * sin(x) * exp(-x * x * 0.12) * sq(1.0 - f) * smoothstep(0.5, 0.35, d);
  }
  return s;
}
void weatherSurface(inout Surface s, vec3 world, vec3 toSun, vec3 toEye, float dist) {
  vec3 at = toEye * dist, ax = dFdx(at), ay = dFdy(at), plane = cross(ax, ay); float flat_ = abs(plane.y) / max(length(plane), 1e-9);   // the surface without the bumps of its texture
  float px = max(length(ax), length(ay));                          // metres of a pixel: patches smaller than that would flicker
  if (uWeather.x + uWeather.y <= 0.0 || s.model == MODEL_WATER || s.model == MODEL_TOON) return;
  float up = s.normal.y, open = smoothstep(0.10, 0.45, s.sky), held = 1.0 - s.bare; vec2 p = world.xz;
  if (uWeather.x > 0.0) {
    float porous = saturate((s.rough - 0.30) * 1.7) * (1.0 - s.metal), grass = smoothstep(0.985, 0.998, s.rough), side = 0.30 + 0.35 * vnoise(vec2((p.x + p.y) * 1.3, world.y * 0.22));   // walls get only streaks
    float wet = uWeather.x * open * mix(side, 1.0, smoothstep(0.15, 0.7, up));
    float low = 0.52 * vnoise(p * 0.19) + 0.30 * vnoise(p * 0.83) + 0.18 * mix(0.5, vnoise(p * 2.9), saturate(1.6 - px * 4.0)), dry = mix(0.98, 0.60, smoothstep(0.25, 1.0, uWeather.x)), level = smoothstep(0.994, 0.9992, flat_);   // where water can stand
    float shine = mix(0.45, mix(0.62, 0.34, smoothstep(dry - 0.36, dry, low)), level);                              // round the puddles the ground is wetter and mirrors more
    shine = mix(shine, 0.85, grass);
    float puddle = level * smoothstep(0.80, 0.93, up) * smoothstep(dry, dry + 0.09, low) * open * held * smoothstep(1.35, 1.1, s.albedo.g / max(s.albedo.r, 1e-3)) * (1.0 - grass);
    s.albedo *= mix(1.0, mix(0.50, 0.72, grass), wet * porous) * mix(1.0, 0.70, puddle);
    s.rough = mix(mix(s.rough, min(s.rough, up > 0.6 ? shine : 0.45), wet * 0.9), 0.03, puddle); film = wet * (1.0 - s.metal) * (1.0 - grass);
    s.ao = mix(s.ao, 1.0, puddle); if (up > 0.7) s.normal = normalize(mix(s.normal, vec3(0.0, 1.0, 0.0), 0.45 * wet * (1.0 - grass) * smoothstep(0.96, 0.99, flat_)));   // a film of water levels small bumps
    vec2 r = puddle > 0.0 && uFall.x > 0.0 && dist < 30.0 ? rings(p, uCam.w) * 0.22 * smoothstep(30.0, 12.0, dist) : vec2(0.0);
    s.normal = normalize(mix(s.normal, vec3(-r.x, 1.0, -r.y), puddle));
  }
  if (uWeather.y > 0.0) {
    float fine = mix(0.5, vnoise(p * 5.3), saturate(1.6 - px * 8.0)), broad = mix(0.5, vnoise(p * 0.6 + world.y * 0.3), saturate(1.6 - px));
    float lie = smoothstep(0.30, 0.68, up + (fine - 0.5) * 0.25) * smoothstep(0.15, 0.55, s.sky) * (s.model == MODEL_FOLIAGE ? 0.75 : 1.0);
    lie *= smoothstep(0.0, 0.22, uWeather.y * 1.45 - s.bare * 1.5 - broad * 0.35 - fine * mix(0.12, 0.34, smoothstep(0.0, 0.3, s.bare)));   // where it is driven or trodden on, snow lies in patches
    float e = 0.12; vec2 soft = dist < 60.0 ? vec2(vnoise(p * 2.1 + vec2(e, 0.0)) - vnoise(p * 2.1 - vec2(e, 0.0)), vnoise(p * 2.1 + vec2(0.0, e)) - vnoise(p * 2.1 - vec2(0.0, e))) * 0.35 : vec2(0.0);
    s.normal = normalize(mix(s.normal, normalize(s.normal + vec3(-soft.x, 1.2, -soft.y)), lie));
    s.albedo = mix(s.albedo, mix(vec3(0.84, 0.865, 0.89), vec3(0.40, 0.385, 0.36), smoothstep(0.15, 0.75, s.bare + (broad - 0.5) * 0.3)) * (0.94 + 0.06 * fine), lie); s.rough = mix(s.rough, 0.62, lie); film *= 1.0 - lie; s.metal *= 1.0 - lie; s.ao = mix(s.ao, 1.0, 0.6 * lie);
    if (lie > 0.5 && dist < 22.0) {                                // a crystal shines when it happens to mirror the sun
      vec2 c = floor(p * 95.0), a = hash22(c) * 2.0 - 1.0;
      sparkle = smoothstep(0.9975, 0.9998, dot(normalize(vec3(a.x, 1.1, a.y)), normalize(toSun + toEye))) * smoothstep(22.0, 6.0, dist) * lie;
    }
  }
}
`;

// ---- drops and flakes ----
const CLASSES = [[7, 1, 0.55], [17, 0.92, 0.80], [38, 0.85, 1]];   // size of the box in metres, speed, share of the largest drops
const COVER = `
uniform highp sampler2D tCover; uniform vec4 uCover;               // its middle relative to the camera, half its height range
float coverHeight(vec2 xz) {                                       // highest thing over a place, relative to the camera
  vec2 uv = vec2(xz.x - uCover.x, uCover.z - xz.y) / (2.0 * COVER_HALF) + 0.5;
  return uCover.y + uCover.w * (1.0 - 2.0 * textureLod(tCover, clamp(uv, 0.002, 0.998), 0.0).r);
}`;
const FALL_VS = `${COMMON}${LIGHT}${TONE}${COVER}
uniform vec3 uSkyLamp;                                             // light of the street lamps
uniform vec4 uBox[3];                                              // way of the drops against the camera as a share of the box; size of the box
uniform vec4 uMove, uPix;                                          // way during one shutter time, 1 = snow; pixels per metre at one metre, size of the picture, saturation
uniform float uDeep;                                              // see toneMap()
out vec2 vQ; out float vZ; flat out vec4 vC; flat out float vLong;
void main() {
  int i = gl_VertexID / 6, k = gl_VertexID - i * 6; uint h = uint(i) * 4u; float snow = uMove.w;
  vec4 r = vec4(hashU(h), hashU(h + 1u), hashU(h + 2u), hashU(h + 3u)), b = uBox[i % 3];
  vec3 p = (fract(r.xyz + b.xyz) - 0.5) * b.w;
  p += snow * 0.16 * vec3(sin(uCam.w * 1.9 + r.w * 40.0), 0.4 * sin(uCam.w * 2.7 + r.w * 17.0), cos(uCam.w * 1.5 + r.w * 23.0));
  vec4 a = uVPNow * vec4(p, 1.0), c = uVPNow * vec4(p - uMove.xyz, 1.0);
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vC = vec4(0.0);
  if (min(a.w, c.w) < 0.3 || p.y < coverHeight(p.xz)) return;
  vec2 s0 = a.xy / a.w * uPix.yz * 0.5, s1 = c.xy / c.w * uPix.yz * 0.5, d = s1 - s0; float len = length(d); d = len > 0.01 ? d / len : vec2(0.0, 1.0);
  float size = snow > 0.5 ? mix(0.0026, 0.0085, r.w * r.w) : mix(0.0008, 0.0019, r.w), wide = size * uPix.x / a.w, w = max(wide, snow > 0.5 ? 0.95 : 0.62), cap = snow > 0.5 ? w : 0.0;
  vec2 q = vec2(k == 1 || k == 2 || k == 4 ? 1.0 : -1.0, k >= 2 && k != 3 ? 1.0 : 0.0);        // two triangles: across, along
  vec2 at = mix(s0 - d * cap, s1 + d * cap, q.y) + vec2(-d.y, d.x) * q.x * w;
  vZ = mix(a.w, c.w, q.y); vQ = vec2(q.x, q.y * (len + 2.0 * cap) / w); vLong = (len + 2.0 * cap) / w;
  gl_Position = vec4(at * 2.0 / uPix.yz, 0.0, 1.0);
  float edge = 0.5 * b.w - max(max(abs(p.x), abs(p.z)), abs(p.y)), thin = wide / w;
  float seen = smoothstep(0.0, 0.12 * b.w, edge) * smoothstep(0.35, 0.9, a.w);
  vec3 l = snow > 0.5 ? skyIrradiance(vec3(0, 1, 0)) * 0.62 + skyIrradiance(normalize(-p)) * 0.3 + uSkyLamp : skyIrradiance(normalize(vec3(p.x, 0.0, p.z))) * 1.25;
  if (snow < 0.5) l = mix(vec3(lum(l)), l, 0.4) + uSkyLamp * 1.5;    // a drop shows a bit of everything around it, so it has hardly a colour
  float solid = snow > 0.5 ? 0.92 * thin * min(1.0, 2.0 * w / (len + w) + 0.25) : 0.42 * sqrt(thin);                                    // blurred along its way
  vC = vec4(toneMap(l, uPix.w, uDeep), solid * seen);
}`;
const SEEN = `
uniform highp sampler2D tDepth;
bool hidden(float z) { return viewZ(texture(tDepth, gl_FragCoord.xy / uPixels * uScale.xy).r) < z; }`;
const FALL_FS = `${COMMON}
uniform vec2 uPixels; in vec2 vQ; in float vZ; flat in vec4 vC; flat in float vLong; layout(location = 0) out vec4 o;${SEEN}
void main() {
  if (hidden(vZ)) discard;
  float x = vQ.x, y = vQ.y < 1.0 ? vQ.y - 1.0 : max(vQ.y - vLong + 1.0, 0.0), a = SNOW > 0 ? smoothstep(1.0, 0.45, length(vec2(x, y))) : (1.0 - x * x) * smoothstep(0.0, 0.25, min(vQ.y, vLong - vQ.y) / vLong);
  o = vec4(vC.rgb, vC.a * a);
}`;

// ---- splashes: a few droplets thrown up where a drop lands ----
const SPLASH_VS = `${COMMON}${LIGHT}${TONE}${COVER}
uniform vec3 uSkyLamp; uniform float uDeep; uniform vec4 uAt, uPix; out vec2 vQ; out float vZ; flat out vec4 vC; flat out vec2 vLife;   // uAt: place of the camera as a share of the field (x, z), size of the field, rain
void main() {
  int i = gl_VertexID / 6, k = gl_VertexID - i * 6; uint h = uint(i) * 5u; float r = hashU(h), u = uCam.w / (0.30 + 0.25 * r) + r * 37.0, n = floor(u), life = (u - n) * 2.2; uint m = h + pcg(uint(n) & 65535u);
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vC = vec4(0.0); if (life > 1.0) return;
  vec2 xz = (fract(vec2(hashU(m + 1u), hashU(m + 2u)) - uAt.xy) - 0.5) * uAt.z; vec3 p = vec3(xz.x, coverHeight(xz), xz.y); float d = length(p);
  vec2 q = vec2(k == 1 || k == 2 || k == 4 ? 1.0 : -1.0, k >= 2 && k != 3 ? 1.0 : 0.0); float size = 0.030 + 0.030 * hashU(m + 3u);
  vec4 a = uVPNow * vec4(p, 1.0); if (a.w < 0.4) return;
  float px = size * uPix.x / a.w, big = max(px, 1.6) / px; vQ = q * vec2(1.0, 1.0); vZ = a.w - 0.05; vLife = vec2(life, hashU(m + 4u) * 6.28);
  gl_Position = vec4(a.xy / a.w + q * vec2(1.0, 1.3) * size * big * uPix.x / a.w * 2.0 / uPix.yz, 0.0, 1.0);
  vC = vec4(toneMap(skyIrradiance(vec3(0, 1, 0)) * 0.9 + uSkyLamp * 1.5, uPix.w, uDeep), 0.75 * uAt.w / (big * big) * smoothstep(0.5 * uAt.z, 0.3 * uAt.z, d));
}`;
const SPLASH_FS = `${COMMON}
uniform vec2 uPixels; in vec2 vQ; in float vZ; flat in vec4 vC; flat in vec2 vLife; layout(location = 0) out vec4 o;${SEEN}
void main() {
  if (hidden(vZ)) discard;
  float t = vLife.x, a = 0.0;
  for (int i = 0; i < 5; i++) {                                    // five droplets on their parabolas
    float f = float(i) * 1.2566 + vLife.y, s = 0.55 + 0.35 * sin(f * 3.7); vec2 c = vec2(cos(f) * 0.85 * t, s * 3.2 * t * (1.0 - t));
    a = max(a, smoothstep(0.22, 0.08, length(vQ - c)));
  }
  o = vec4(vC.rgb, vC.a * a * (1.0 - t * t));
}`;

// ---- halos of the street lamps in fog: light that is scattered once on its way to the eye falls off with 1 / distance from the lamp ----
const HALOS = 72, HALO_WIDE = 9, HALO_REACH = 190, HALO_STEP = 12; // lamps at once, radius, how far, way after which the lamps are chosen again (metres)
const HALO_VS = `${COMMON}${LAMP_COLOR}${FOG_LAYERS}
uniform vec4 uLamps[${HALOS}]; uniform vec3 uFrom; uniform vec2 uWide; out vec2 vQ; flat out vec3 vC;   // uFrom: origin of the list minus the camera; uWide: half pictures per metre at one metre
void main() {
  int i = gl_VertexID / 6, k = gl_VertexID - i * 6; vec4 l = uLamps[i]; vec3 p = l.xyz + uFrom; float d = max(length(p), 0.1), y = p.y + uCam.y;
  float fog = uFog2.x * layerMean(y, y, uFog2.y, uFog2.z) + uFog.w * layerMean(y, y, 98.0, 3.5), near = 1.0 - min(5.0, d * 0.5) / d;   // drawn in front of the walls beside the lamp
  vQ = vec2(k == 1 || k == 2 || k == 4 ? 1.0 : -1.0, k >= 2 && k != 3 ? 1.0 : -1.0);
  vec4 c = vVP * vec4(p * near, 1.0); gl_Position = vec4(c.xy + vQ * WIDE * near * uWide, c.zw);
  vC = lampColor(mod(l.w, 4.0) * 0.5) * floor(l.w / 4.0) * fog * airPass(p / d, d) / (WIDE * 133000.0) * uMisc.z * uNight.x * smoothstep(REACH, REACH * 0.7, d);
}`;
const HALO_FS = `${COMMON}
in vec2 vQ; flat in vec3 vC; layout(location = 0) out vec4 o;
void main() { float r = length(vQ); if (r > 1.0) discard; o = vec4(vC * (1.0 / max(r, 0.015) - 1.0), 0.0); }`;

const DROPS = 12000, FLAKES = 16500, SPLASHES = 1000;              // at tier high and full strength
const FIELD = 22;                                                  // metres over which splashes are spread
const COVER_HALF = 32, COVER_SIZE = 256, COVER_UP = 90, COVER_STEP = 9;   // half width in metres, texels, height range up and down, way after which it is drawn again
const SHUTTER = { rain: 1 / 50, snow: 1 / 110 };                   // seconds
const frac = (x) => x - Math.floor(x);

export class Weather {
  name = 'falling';                                                // not 'weather': g.weather is the name of the chosen weather
  constructor(g) { this.g = g; this.way = CLASSES.map(() => [0, 0, 0]); this.last = null; this.vel = [0, 0, 0]; }

  init() {
    const { gpu } = this.g, gl = gpu.gl, defines = { COVER_HALF: COVER_HALF.toFixed(1) };
    this.prog = {
      rain: gpu.program('rain', FALL_VS, FALL_FS, { defines: { ...defines, SNOW: 0 } }), snow: gpu.program('snow', FALL_VS, FALL_FS, { defines: { ...defines, SNOW: 1 } }),
      splash: gpu.program('splash', SPLASH_VS, SPLASH_FS, { defines }), halo: gpu.program('halo', HALO_VS, HALO_FS, { defines: { WIDE: HALO_WIDE.toFixed(1), REACH: HALO_REACH.toFixed(1) } }),
    };
    this.cover = gpu.texture({ format: gl.DEPTH_COMPONENT16, w: COVER_SIZE, h: COVER_SIZE, filter: gl.NEAREST }); this.coverFb = gpu.target([], this.cover);
  }

  update(g, dt) {
    const p = g.cam.pos, a = g.air, k = lerp(0.5, 7, a.wind), w = [Math.sin(a.windDir) * k, -Math.cos(a.windDir) * k];
    if (this.last && dt > 0) { const v = p.map((x, i) => (x - this.last[i]) / dt), jump = Math.hypot(...v) > 90; this.vel = jump ? [0, 0, 0] : v; }
    this.last = [...p];
    this.fall = a.flakes > a.rain ? [w[0] * 0.6, -1.25, w[1] * 0.6] : [w[0] * 0.8, -8.6, w[1] * 0.8];
    this.way.forEach((s, i) => { for (let c = 0; c < 3; c++) s[c] += this.fall[c] * CLASSES[i][1] * dt; });
  }

  // The scene from above, drawn only while something falls and after the camera has gone some way.
  prepare(g, r) {
    if (g.air.rain + g.air.flakes <= 0) return;
    const p = g.cam.pos, c = this.center;
    if (!r.reset && c && Math.hypot(p[0] - c[0], p[2] - c[2]) < COVER_STEP && Math.abs(p[1] - c[1]) < COVER_UP / 3 && (this.age += g.dt) < 4) return;
    const { gpu } = g, gl = gpu.gl, at = this.center = [...p]; this.age = 0;
    const vp = mul(orthographic(COVER_HALF, COVER_HALF, -COVER_UP, COVER_UP, gpu.reversed), viewRotation([1, 0, 0], [0, 0, -1], [0, 1, 0]));
    const view = { kind: 'shadow', cascade: 2, vp, origin: at, planes: frustumPlanes(vp, false), eye: p, reach: COVER_HALF };
    gpu.bindTarget(this.coverFb, COVER_SIZE, COVER_SIZE); gl.clearDepth(1); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.CULL_FACE); gl.clear(gl.DEPTH_BUFFER_BIT);
    r.setView(view); for (const f of g.features) f.draw?.(g, view);
    gl.enable(gl.CULL_FACE); gpu.depthTest(true); gl.bindVertexArray(null);
  }

  drawAfter(g, view) {
    const { air, lamps, gpu, cam } = g; if (view.kind !== 'main' || g.night <= 0.01 || !lamps || air.fog + air.mist * 0.022 < 5e-4) return;
    const p = cam.pos, h = this.halos; if (!h || Math.hypot(p[0] - h.at[0], p[2] - h.at[2]) > HALO_STEP) {
      const at = [...p], list = lamps.around(p[0], p[2], HALO_REACH, HALOS).map((v, i) => (i % 4 < 3 ? v - at[i % 4] : v)); this.halos = { at, list: new Float32Array(list), n: list.length / 4 };
    }
    const { at, list, n } = this.halos, gl = gpu.gl, o = view.origin; if (!n) return;
    const u = gpu.use(this.prog.halo), f = 1 / Math.tan(cam.fov / 2); gl.uniform4fv(u.uLamps, list); gl.uniform3f(u.uFrom, at[0] - o[0], at[1] - o[1], at[2] - o[2]); gl.uniform2f(u.uWide, f * g.renderer.h / g.renderer.w, f);
    gl.disable(gl.CULL_FACE); gl.bindVertexArray(gpu.emptyVao); gpu.arrays(gl.TRIANGLES, 0, n * 6); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  drawOver(g, r) {
    const { rain, flakes } = g.air, snowing = flakes > rain, much = Math.max(rain, flakes); if (much <= 0) return;
    const { gpu, cam } = g, gl = gpu.gl, k = Math.min(1, r.q.maxOutput / 3), lamp = r.light.lamps * g.sky.exposure * 0.5, n = Math.round((snowing ? FLAKES : DROPS) * k * much);
    const common = (u) => {
      gpu.bind(0, r.t.depth); gl.uniform1i(u.tDepth, 0); gpu.bind(1, this.cover); gl.uniform1i(u.tCover, 1); const c = this.center;
      gl.uniform4f(u.uCover, c[0] - cam.pos[0], c[1] - cam.pos[1], c[2] - cam.pos[2], COVER_UP);
      gl.uniform4f(u.uPix, r.H / 2 / Math.tan(cam.fov / 2), r.W, r.H, r.look.saturation); gl.uniform1f(u.uDeep, r.deep); gl.uniform2f(u.uPixels, r.W, r.H); gl.uniform3f(u.uSkyLamp, lamp * 1.35, lamp * 0.95, lamp * 0.55);
    };
    gpu.bindTarget(null, r.W, r.H); gpu.depthTest(false, false); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(gpu.emptyVao);
    let u = gpu.use(snowing ? this.prog.snow : this.prog.rain); common(u);
    gl.uniform4fv(u.uBox, CLASSES.flatMap(([size], i) => [...this.way[i].map((s, c) => frac((s - cam.pos[c]) / size)), size]));
    gl.uniform4f(u.uMove, ...this.fall.map((v, c) => (v - this.vel[c]) * (snowing ? SHUTTER.snow : SHUTTER.rain)), snowing ? 1 : 0);
    gpu.arrays(gl.TRIANGLES, 0, n * 6);
    if (rain > 0.02) {
      u = gpu.use(this.prog.splash); common(u); gl.uniform4f(u.uAt, frac(cam.pos[0] / FIELD), frac(cam.pos[2] / FIELD), FIELD, Math.min(1, rain * 2));
      gpu.arrays(gl.TRIANGLES, 0, Math.round(SPLASHES * k * clamp(rain, 0, 1)) * 6);
    }
    gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.bindVertexArray(null);
  }
}
