// Sky, sun, moon and stars, and the numbers that light the scene.  The colours come from atmosphere.js, computed in a worker
// whenever the clock or the weather has moved enough.
import { COMMON } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { SKY_LOOKUP } from './passes.js';
import { clamp, lerp, smooth, norm } from '../core/math.js';
import { sunPosition, evalSH } from './atmosphere.js';

const SKY_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform highp sampler2D tDepth; uniform vec4 uSunSky, uSunDisc, uMoon; uniform float uStars; uniform sampler2D tClouds; uniform vec4 uCloudMap;
${SKY_LOOKUP}
void main() {
  ivec2 px = ivec2(gl_FragCoord.xy);
  if (texelFetch(tDepth, px, 0).r != SKY_DEPTH) discard;
  vec3 dir = normalize(relPos(gl_FragCoord.xy * uRes.zw, SKY_DEPTH));
  vec3 c = skyMap(dir);
  float mu = dot(dir, uSunSkyDir);
  // stars: a few thousand points in cells of a cube around the camera
  if (uStars > 0.0 && dir.y > 0.0) {
    vec3 a = abs(dir), q = a.x > a.y && a.x > a.z ? vec3(dir.yz / a.x, sign(dir.x)) : a.y > a.z ? vec3(dir.xz / a.y, 2.0 * sign(dir.y)) : vec3(dir.xy / a.z, 3.0 * sign(dir.z));
    vec2 g = q.xy * 90.0, i = floor(g); vec2 r = hash22(i + q.z * 57.0); float m = hash12(i * 1.7 + q.z * 13.0);
    if (m > 0.93) { float d = length(fract(g) - 0.2 - 0.6 * r); c += vec3(0.8 + 0.4 * r.x, 0.9, 1.0) * uStars * pow((m - 0.93) / 0.07, 6.0) * smoothstep(0.09, 0.0, d) * smoothstep(0.0, 0.25, dir.y); }
  }
  float ma = dot(dir, uMoon.xyz);
  if (uMoon.w > 0.0 && ma > 0.99996) { vec3 u = normalize(cross(uMoon.xyz, vec3(0, 1, 0))), w = cross(u, uMoon.xyz); vec2 p = vec2(dot(dir, u), dot(dir, w)) / 0.0045;
    c += uMoon.w * vec3(1.0, 0.96, 0.88) * (0.75 + 0.35 * vnoise(p * 2.0 + 7.0)) * smoothstep(1.0, 0.93, length(p)); }
  if (mu > 0.9999) c += uSunDisc.rgb * smoothstep(0.999978, 0.999988, mu) * (0.6 + 0.4 * smoothstep(0.999978, 0.999998, mu));
  c += uSunDisc.rgb * 0.0000035 / (1.00003 - mu) * 0.02;                                                        // glare
#ifdef CLOUDS
  c = applyClouds(c, dir);
#endif
  o = vec4(c, 1.0);
}`.replace('uniform vec4 uSunSky,', 'uniform vec3 uSunSkyDir; uniform vec4 uSunSky,');

const HAZE = { clear: 1.2, fair: 1.8, overcast: 3, rain: 3.5, fog: 5, snow: 4 };
// cover: clouds 0..1; sun: share of direct sun that gets through on average; wet, snow, fog: extra extinction per metre at the ground
export const WEATHER = {
  clear:    { cover: 0.12, sun: 1.00, wet: 0, snow: 0, fog: 0.000025, wind: 0.25 },
  fair:     { cover: 0.42, sun: 0.95, wet: 0, snow: 0, fog: 0.000035, wind: 0.40 },
  overcast: { cover: 0.95, sun: 0.10, wet: 0, snow: 0, fog: 0.000070, wind: 0.45 },
  rain:     { cover: 1.00, sun: 0.03, wet: 1, snow: 0, fog: 0.000220, wind: 0.70 },
  fog:      { cover: 0.60, sun: 0.12, wet: 0.35, snow: 0, fog: 0.004500, wind: 0.05 },
  snow:     { cover: 0.90, sun: 0.10, wet: 0.2, snow: 1, fog: 0.000300, wind: 0.30 },
};
// Extinction near the ground of clean air: about 25 km of sight on a clear day.

const EXPOSURE_KEY = 1.5;                                          // brightness that the exposure aims at
const SKY_GAIN = 1.35;                                             // the model's sky is a little darker than measured skies
// Light is measured in units of the sun above the air: 1 = 133 000 lux, as radiance 133 000 cd/m2 (times pi).  A lit street has about 20 lux = 1.5e-4,
// a floodlit wall 15 cd/m2 = 1.1e-4, a lit window 150 cd/m2 = 1.1e-3 (see uNight.z).  At night the eye adapts to the lamps, not to the moon:
const LAMP_LEVEL = 2.2e-5;                                         // gives an exposure of about 5000: windows bright, walls under floodlight normal, side streets dark

export class Sky {
  constructor(g) {
    this.g = g;
    const gl = g.gpu.gl;
    this.prog = g.gpu.program('sky', FULLSCREEN_VS, SKY_FS);
    this.W = 64; this.H = 64;
    this.tex = g.gpu.texture({ format: gl.RGBA16F, w: this.W, h: this.H });
    this.worker = new Worker(new URL('./atmosphere_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this.receive(e.data);
    this.worker.onerror = (e) => { throw new Error('Sky worker: ' + e.message); };
    this.asked = null; this.busy = false; this.state = null;
    this.exposure = 1; this.metered = null; this.indoor = 0;
  }

  // Ask for a new sky when the sun has moved by more than a twentieth of a degree or the air has changed.
  update(clock, weather) {
    const s = sunPosition(clock.day, clock.hour), haze = weather.haze;
    this.sun = s;
    const a = this.asked;
    if (this.busy || a && Math.abs(a.elevation - s.elevation) < 0.0009 && Math.abs(a.haze - haze) < 0.05) return;
    this.asked = { elevation: s.elevation, haze }; this.busy = true;
    this.worker.postMessage({ elevation: s.elevation, haze, W: this.W, H: this.H });
  }

  receive(d) {
    const { gpu } = this.g, gl = gpu.gl;
    this.busy = false; this.state = d;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, this.W, this.H, gl.RGBA, gl.FLOAT, d.map);
    this.waiting?.(); this.waiting = null;
  }
  first() { return this.state ? Promise.resolve() : new Promise((r) => { this.waiting = r; }); }

  // Everything that depends on the hour and the weather, for the uniform block.
  light(weather, night) {
    const st = this.state, sun = this.sun, el = sun.elevation, moonUp = el < -0.02;
    // the moon stands opposite the sun, but never low, so that nights keep some shape
    const mAz = sun.azimuth + Math.PI * 0.86, mEl = clamp(-el, 0.45, 0.9), moon = [Math.sin(mAz) * Math.cos(mEl), Math.sin(mEl), -Math.cos(mAz) * Math.cos(mEl)];
    const dir = moonUp ? moon : norm([sun.dir[0], Math.max(sun.dir[1], 0.03), sun.dir[2]]);
    const direct = moonUp ? [1.5e-6, 1.7e-6, 2.1e-6] : st.sun.map((c) => c * smooth(-0.022, 0.012, el));
    // under clouds the light comes from the whole sky, white and even
    const cover = weather.cover, grey = cover * cover * (cover > 0.8 ? 1 : 0.55), gl = Math.max(0, Math.sin(el));
    const cloudLight = (0.055 + 0.20 * gl) * smooth(-0.12, 0.25, el) * lerp(1, 0.62, weather.wet);
    const sh = st.sh.map((c, i) => c.map((v, k) => lerp(v * SKY_GAIN, i === 0 ? cloudLight * [0.97, 1.0, 1.05][k] : i === 1 ? cloudLight * 0.35 : 0, grey)));
    const glowNight = 1.6e-5 * night;                              // the city lights up the air above it
    [1.0, 0.72, 0.46].forEach((k, c) => { sh[0][c] += glowNight * k * (1 + 2 * cover); sh[0][c] += 1.2e-6 * [0.6, 0.8, 1.2][c]; });
    const c = Math.cos(sun.azimuth - Math.PI / 2), s = Math.sin(sun.azimuth - Math.PI / 2);     // the map's x axis points to the sun
    return { dir, sunDir: sun.dir, isMoon: moonUp, direct: direct.map((v) => v * weather.sun), sh: rotateSH(sh, c, s), grey, moon, zenith: evalSH(sh, 0, 1, 0), lamps: LAMP_LEVEL * night };
  }

  // Exposure like a camera on automatic: from the light that falls on a street, then corrected by what the picture really shows.
  // g.sky.indoor (0..1, set by the interiors) lets it open much further, for rooms on a sunny day.
  expose(light, dt, snap) {
    const e = (light.zenith[1] + light.direct[1] / Math.PI * Math.max(light.dir[1], 0.12)) * 0.30 + (light.lamps ?? 0);
    const base = EXPOSURE_KEY / Math.pow(Math.max(e, 1e-7), 0.86) * 0.33;
    if (this.metered !== null && !snap) this.trim = clamp((this.trim ?? 1) * Math.pow(2, clamp(Math.log2(0.2) - this.metered, -1, 1) * dt * 1.2), 0.55, lerp(2.1, 60, this.indoor));
    const want = base * (this.trim ?? 1);
    this.exposure = snap ? want : Math.exp(lerp(Math.log(want), Math.log(this.exposure), Math.exp(-dt * 2.5)));
    return this.exposure;
  }

  draw(r) {
    const { gpu } = this.g, gl = gpu.gl, u = gpu.use(this.prog), L = r.light, x = this.exposure;
    gpu.bind(0, r.t.depth); gl.uniform1i(u.tDepth, 0);
    gpu.bind(1, this.tex); gl.uniform1i(u.tSky, 1);
    this.uniforms(u, r);
    const el = this.sun.elevation;
    gl.uniform3f(u.uSunSkyDir, ...this.sun.dir);
    const disc = 1500 * (1 - L.grey) * x * smooth(-0.02, 0.0, el);
    gl.uniform4f(u.uSunDisc, this.state.sun[0] * disc, this.state.sun[1] * disc, this.state.sun[2] * disc, 0);
    gl.uniform4f(u.uMoon, ...L.moon, L.isMoon ? 2.4e-4 * x * (1 - L.grey) : 0);
    gl.uniform1f(u.uStars, 6e-5 * x * smooth(-0.08, -0.25, el) * (1 - L.grey));
    gpu.fullscreen();
  }

  uniforms(u, r) { if (u.uSunSky) this.g.gpu.gl.uniform4f(u.uSunSky, this.sun.dir[0], this.sun.dir[2], this.exposure * SKY_GAIN * lerp(1, 0.75, r.light.grey), 0); }
}

// Turn the harmonics about the vertical axis. Order: 1, y, z, x, xy, yz, 3zz-1, xz, xx-yy (degree 2 is rebuilt from samples).
function rotateSH(sh, c, s) {
  const out = sh.map((v) => [...v]);
  for (let k = 0; k < 3; k++) {
    const x = sh[3][k], z = sh[2][k]; out[3][k] = c * x - s * z; out[2][k] = s * x + c * z;
    const xy = sh[4][k], yz = sh[5][k]; out[4][k] = c * xy - s * yz; out[5][k] = s * xy + c * yz;
    // f = a (3zz - 1) + b xz + d (xx - yy) as a quadratic form in x, y, z with trace zero
    const a = sh[6][k], b = sh[7][k], d = sh[8][k];
    // xx: d - a, yy: -d - a, zz: 2a, xz: b (using xx + yy + zz = 1 to spread the constant)
    const xx = d - a, zz = 2 * a, X = c * c * xx + s * s * zz - c * s * b, Z = s * s * xx + c * c * zz + c * s * b, XZ = 2 * c * s * (xx - zz) + (c * c - s * s) * b;
    out[6][k] = Z / 2; out[7][k] = XZ; out[8][k] = X + Z / 2;
  }
  return out;
}

export { SKY_LOOKUP };
