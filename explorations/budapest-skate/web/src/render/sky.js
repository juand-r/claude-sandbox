// Sky, sun, moon and stars, and the numbers that light the scene.  The colours come from atmosphere.js, computed in a worker
// whenever the clock or the haze has moved enough, and are blended so that nothing steps.
// Units: the sun outside the air gives 1.  What goes to the shaders is multiplied by the exposure and the white balance.
import { COMMON, LIGHT } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { clamp, lerp, smooth, norm, DEG } from '../core/math.js';
import { sunPosition, evalSH, addSH, irradiance, hazePhase, HAZE_LOBES, HAZE_COLOR, HM, RAY, HR } from './atmosphere.js';
import { trimFor } from './exposure.js';
import { WEATHER, settled, step, mistAt, winter } from './air.js';
import { CLOUD_LOOKUP, HEMI, SECTORS, BANDS } from './clouds.js';

export { WEATHER };

const W = 64, H = 64;                                              // size of one map of the sky; there are two, one above the other
const f = (x) => (Number.isInteger(x) ? x + '.0' : String(x));

// ---- colour of the open sky by direction ----
// The program declares  uniform vec4 uSunSky;  and calls g.sky.uniforms(u, renderer).
export const SKY_LOOKUP = `
uniform sampler2D tSky; uniform vec3 uSkyGain, uSkyGlow, uSkyDark; // exposure and white balance; light of the city in the air; moonlit air
uniform vec4 uVeil;                                                // colour of the air below a closed layer of clouds; how closed it is
float hazePhase(float c) { return ${HAZE_LOBES.map(([w, g]) => `${f(w * (1 - g * g) / (4 * Math.PI))} / pow(${f(1 + g * g)} - ${f(2 * g)} * c, 1.5)`).join(' + ')}; }
vec3 skyMap(vec3 d) {                                              // columns: angle from the sun's azimuth, rows: elevation, denser at the horizon
  float el = asin(clamp(d.y, -1.0, 1.0)) / (PI * 0.5), v = clamp(sqrt(abs(el)) * 0.25, ${f(0.25 / H)}, ${f(0.25 - 0.25 / H)}); if (el < 0.0) v = -v;   // the halves above and below never mix
  float az = acos(clamp(dot(uSunSky.xy, d.xz) * inversesqrt(max(dot(uSunSky.xy, uSunSky.xy) * dot(d.xz, d.xz), 1e-12)), -1.0, 1.0)) / PI;
  float mu = dot(d, vec3(uSunSky.x, uSunSky.w, uSunSky.y));
  return (textureLod(tSky, vec2(az, 0.25 + v), 0.0).rgb + textureLod(tSky, vec2(az, 0.75 + v), 0.0).rgb * hazePhase(mu)) * uSkyGain
    + uSkyGlow * (0.05 + exp(-6.5 * abs(d.y))) + uSkyDark;
}
vec3 underClouds(vec3 c, vec3 d) { return mix(c, uVeil.rgb + uSkyGlow * exp(-6.5 * abs(d.y)), uVeil.a); }   // the air between here and the clouds: under grey clouds no sun shines into it
vec3 airLight(vec3 d) { return underClouds(skyMap(d), d); }
`;

// ---- the finished sky with clouds, fog and mist, without the disc of the sun, as a small picture for everything that mirrors it ----
// vec3 skyAt(d, rough): one read, blurred for rough surfaces.  The renderer binds tSkyPic for the light pass and the probe.
const PICTURE = 256;                                               // texels across the upper half of the sky
export const SKY_PICTURE = `${HEMI}
uniform sampler2D tSkyPic;
vec3 skyAt(vec3 d, float rough) { d = normalize(vec3(d.x, max(d.y, 0.0), d.z)); return textureLod(tSkyPic, hemiUv(d), clamp(7.3 + 2.0 * log2(max(rough, 0.05)), 0.0, 5.0)).rgb; }
`;

// ---- air between the camera and a point: haze, fog, mist over the river ----
// vec4 airBetween(dir, dist): light added (rgb) and share of the light that passes (a).  For things drawn over the picture:  c = c * a + rgb.
// fogBetween is the same without haze.  float airPass(dir, dist): only the share that passes, for lamps and other points of light.
// HAZE_LOOKUP needs COMMON, LIGHT and SKY_LOOKUP; FOG_LAYERS, which is a part of it, only COMMON.

export const FOG_LAYERS = `
// Density of a layer that is even up to the height y0 and thins out above it over h metres: its sum over the height, and its mean along a ray.
float layerSum(float y, float y0, float h) { float d = y - y0; return d < 0.0 ? d : h * (1.0 - exp(-d / h)); }
float layerMean(float a, float b, float y0, float h) { float dy = b - a; return abs(dy) > 0.5 ? (layerSum(b, y0, h) - layerSum(a, y0, h)) / dy : exp(-max((a + b) * 0.5 - y0, 0.0) / h); }
float sunInFog(float y) { return exp(-uFog2.x * (uFog2.z - layerSum(y, uFog2.y, uFog2.z)) / max(uSunDir.y, 0.06)); }   // direct light that reaches the height y
float fogDepth(float ya, float yb, float dist, float mist) { return dist * (uFog2.x * layerMean(ya, yb, uFog2.y, uFog2.z) + mist * layerMean(ya, yb, 98.0, 3.5)); }   // optical depth of fog and river mist between two heights
float airPass(vec3 dir, float dist) { float ya = uCam.y, yb = ya + dir.y * dist; return exp(-uFog.x * dist * layerMean(ya, yb, uFog.z, 1.0 / uFog.y) - fogDepth(ya, yb, dist, uFog.w)); }
`;
export const HAZE_LOOKUP = `${FOG_LAYERS}
float wisps(vec3 dir, float dist) {                                // mist over the river is torn and drifts slowly; looked up where the ray enters it
  float t = clamp((101.0 - uCam.y) / (abs(dir.y) > 1e-4 ? dir.y : 1e-4), 0.0, dir.y < 0.0 && uCam.y > 101.0 ? dist : min(dist, 90.0));
  vec2 p = uCam.xz + dir.xz * t - uFall.zw * uCam.w * 0.6; float n = vnoise(p / 130.0) * 0.5 + vnoise(p / 47.0 + 3.7) * 0.32 + vnoise(p / 17.0 + 9.1) * 0.18;
  return mix(1.0, mix(0.15, 2.1, smoothstep(0.28, 0.72, n)), smoothstep(5000.0, 1200.0, t));
}
// Fog is white, lit by the sky and by the sun, which shines through it when the layer is thin.
vec4 fogBetween(vec3 dir, float dist) {
  float ya = uCam.y, mu = dot(dir, uSunDir.xyz), t = exp(-fogDepth(ya, ya + dir.y * dist, dist, uFog.w > 0.0 ? uFog.w * wisps(dir, dist) : 0.0));
  float y = clamp(ya + dir.y * min(dist, 60.0) * 0.5, 90.0, uFog2.y + uFog2.z), deep = uFog2.x * (uFog2.z - layerSum(y, uFog2.y, uFog2.z));   // fog above, as optical depth
  float glow = 0.75 * 0.0796 * (1.0 - 0.5776) / pow(1.5776 - 1.52 * mu, 1.5) + 0.02;
  vec3 lit = skyIrradiance(vec3(0, 1, 0)) * (0.55 + 0.45 / (1.0 + 0.3 * deep)) + uSunCol.rgb * PI * uFog2.w * (glow * exp(-0.5 * deep / max(uSunDir.y, 0.10)) + 0.16 * max(uSunDir.y, 0.0) / (1.0 + 0.25 * deep))
    + uSkyGlow * (1.5 + 3.5 * exp(-max(y - uFog.z, 0.0) / 22.0));                                      // lamps light the fog between the houses
  return vec4(lit * (1.0 - t), t);
}
// Haze and clean air: the light of the horizon in this direction moves in front of things.
vec4 airBetween(vec3 dir, float dist) {
  float ya = uCam.y, yb = ya + dir.y * dist;
  vec3 od = uFog.x * dist * layerMean(ya, yb, uFog.z, 1.0 / uFog.y) * vec3(${HAZE_COLOR.map(f)}) + dist * layerMean(ya, yb, 0.0, ${f(HR * 1000)}) * vec3(${RAY.map((x) => (x / 1000).toExponential(3)).join(', ')});
  vec3 T = exp(-od), c = airLight(normalize(vec3(dir.x, max(dir.y, 0.0) + 0.004, dir.z))) * (1.0 - T); float pass = dot(T, vec3(0.3333));
  c *= 1.0 - 0.75 * exp(-dist / 450.0) * smoothstep(0.5, 0.1, uSunDir.y);   // when the sun is low, the air between the houses lies in their shade
  if (uFog2.x + uFog.w < 1e-6) return vec4(c, pass);
  vec4 f = fogBetween(dir, dist); return vec4(c * f.a + f.rgb, pass * f.a);
}
`;

const SKY_FS = `${COMMON}
in vec2 vUv; layout(location = 0) out vec4 o;
uniform highp sampler2D tDepth; uniform vec4 uSunSky, uMoon; uniform vec3 uDisc, uSunAt;
${SKY_LOOKUP}
${CLOUD_LOOKUP}
void main() {
  if (texelFetch(tDepth, ivec2(gl_FragCoord.xy), 0).r != SKY_DEPTH) discard;
  vec3 dir = normalize(relPos(gl_FragCoord.xy * uRes.zw, SKY_DEPTH));
  vec3 d = dir.y < 0.0 ? normalize(vec3(dir.x, 0.0, dir.z)) : dir, air = skyMap(d), c = air;
  float mu = dot(dir, uSunAt);
  if (mu > 0.9999) c += uDisc * smoothstep(0.999986, 0.999991, mu) * (0.45 + 0.55 * sqrt(saturate((mu - 0.9999892) / 1.08e-5)));   // darker towards its rim
  c += uDisc * 1.5e-8 / (1.00002 - mu);                                                                             // glare in the lens
  float ma = dot(dir, uMoon.xyz);
  if (uMoon.w > 0.0 && ma > 0.99) {
    vec3 u = normalize(cross(uMoon.xyz, vec3(0, 1, 0))), w = cross(u, uMoon.xyz); vec2 p = vec2(dot(dir, u), dot(dir, w)) / 0.0056; float r = length(p);
    float seas = smoothstep(0.35, 0.7, vnoise(p * 1.6 + 3.7) * 0.65 + vnoise(p * 4.1 + 9.0) * 0.35);
    c += uMoon.w * (vec3(1.0, 0.96, 0.88) * mix(1.0, 0.62, seas) * (1.0 - 0.25 * r * r) * smoothstep(1.03, 0.95, r) + vec3(0.7, 0.8, 1.0) * 0.012 / (0.6 + r * r));
  }
  o = vec4(applyClouds(c, underClouds(air, d), d, true), 1.0);
}`;

const PICTURE_FS = `${COMMON}${LIGHT}
layout(location = 0) out vec4 o; uniform vec4 uSunSky;
${SKY_LOOKUP}${CLOUD_LOOKUP}${HAZE_LOOKUP}
void main() {
  vec3 d = hemiDir(gl_FragCoord.xy / ${f(PICTURE)}), s = skyMap(d), c = applyClouds(s, underClouds(s, d), d, false);
  if (uFog2.x + uFog.w > 1e-6) { vec4 m = fogBetween(d, 30000.0); c = c * m.a + m.rgb; }
  o = vec4(min(c, vec3(500.0)), 1.0);
}`;

// Between two answers of the worker the map is blended here and not on the processor.
// uDeep: how much stronger the colours are than the numbers say, see DAY_SKY.
const BLEND_FS = `layout(location = 0) out vec4 o; uniform sampler2D tA, tB; uniform vec2 uShare; uniform float uDeep;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy); vec3 c = texelFetch(tA, p, 0).rgb * uShare.x + texelFetch(tB, p, 0).rgb * uShare.y;
  o = vec4(max(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, uDeep), 0.0), 1.0);
}`;

// ---- the brightest stars over Budapest, as points ----
const STAR_VS = `${COMMON}${CLOUD_LOOKUP}
layout(location = 0) in vec4 aStar; layout(location = 1) in float aHue; out vec3 vC;
uniform vec4 uTurn; uniform float uStars;                          // sidereal time and latitude as cosine and sine; brightness
void main() {
  vec3 e = vec3(aStar.x * uTurn.x + aStar.y * uTurn.y, aStar.y * uTurn.x - aStar.x * uTurn.y, aStar.z);   // towards the meridian, west negative, pole
  vec3 d = vec3(e.y, e.x * uTurn.z + e.z * uTurn.w, -(e.z * uTurn.z - e.x * uTurn.w));                    // east, up, south
  float m = aStar.w, size = 1.6 + 1.3 * smoothstep(1.6, -1.0, m); gl_PointSize = size;
  vC = mix(vec3(0.75, 0.86, 1.15), vec3(1.2, 0.95, 0.7), aHue) * uStars * exp2(-1.33 * m * 0.62) * smoothstep(0.03, 0.4, d.y) / (size * size) * (0.86 + 0.14 * sin(uCam.w * 7.0 + aHue * 50.0 + m * 90.0));
  vC *= d.y > 0.0 ? cloudsAt(d, false).a : 0.0;
  gl_Position = uVP * vec4(d, 0.0);
#if REVERSED_Z
  gl_Position.z = 0.0;
#else
  gl_Position.z = gl_Position.w * 0.9999999;
#endif
}`;
const STAR_FS = 'in vec3 vC; layout(location = 0) out vec4 o; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; o = vec4(vC * max(0.0, 1.0 - dot(p, p)) * 2.0, 1.0); }';
// right ascension (hours), declination (degrees), brightness (magnitude), hue 0 blue .. 1 orange
const STARS = [
  [6.75, -16.7, -1.46, 0.1], [14.26, 19.2, -0.05, 1], [18.62, 38.8, 0.03, 0.1], [5.28, 46.0, 0.08, 0.6], [5.24, -8.2, 0.13, 0], [7.65, 5.2, 0.34, 0.4], [5.92, 7.4, 0.5, 1], [19.85, 8.9, 0.76, 0.3],
  [4.6, 16.5, 0.86, 1], [16.49, -26.4, 0.96, 1], [13.42, -11.2, 0.97, 0], [7.76, 28.0, 1.14, 0.8], [22.96, -29.6, 1.16, 0.2], [20.69, 45.3, 1.25, 0.2], [10.14, 12.0, 1.4, 0], [7.58, 31.9, 1.58, 0.2],
  [5.42, 6.3, 1.64, 0], [5.44, 28.6, 1.65, 0], [5.6, -1.2, 1.69, 0], [5.68, -1.9, 1.77, 0], [5.53, -0.3, 2.23, 0], [5.8, -9.7, 2.06, 0], [12.9, 56.0, 1.77, 0.1], [11.06, 61.8, 1.79, 0.9], [13.79, 49.3, 1.86, 0], [13.4, 54.9, 2.04, 0.1],
  [11.03, 56.4, 2.37, 0.1], [11.9, 53.7, 2.44, 0.1], [12.26, 57.0, 3.3, 0.1], [2.53, 89.3, 1.98, 0.5], [3.41, 49.9, 1.79, 0.5], [0.68, 56.5, 2.24, 0.9], [0.15, 59.2, 2.27, 0.4], [0.95, 60.7, 2.47, 0], [1.43, 60.2, 2.68, 0.2], [1.91, 63.7, 3.37, 0],
  [2.12, 23.5, 2.0, 0.9], [0.14, 29.1, 2.06, 0], [1.16, 35.6, 2.05, 1], [2.07, 42.3, 2.26, 0.9], [23.06, 28.1, 2.42, 1], [23.08, 15.2, 2.49, 0], [0.22, 15.2, 2.83, 0], [21.74, 9.9, 2.39, 0.9], [20.37, 40.3, 2.2, 0.5], [19.51, 28.0, 3.08, 0.7], [20.77, 34.0, 2.46, 0.7], [19.75, 45.1, 2.87, 0.1],
  [18.98, 32.7, 3.24, 0], [18.83, 33.4, 3.52, 0], [15.58, 26.7, 2.23, 0.1], [17.58, 12.6, 2.07, 0.2], [17.94, 51.5, 2.23, 1], [14.85, 74.2, 2.08, 1], [10.33, 19.8, 2.28, 0.9], [11.82, 14.6, 2.13, 0.1], [11.24, 20.5, 2.56, 0.1], [3.79, 24.1, 2.87, 0], [5.99, 44.9, 1.9, 0.1], [6.63, 16.4, 1.93, 0.1], [9.46, -8.7, 1.98, 1], [16.0, -22.6, 2.29, 0], [16.09, -19.8, 2.62, 0], [19.77, 10.6, 2.72, 1], [17.56, -37.1, 1.63, 0], [18.4, -34.4, 1.85, 0.1], [18.92, -26.3, 2.05, 0], [12.93, 38.3, 2.9, 0],
];

const SKY_GAIN = 1.12;                                             // the model leaves out some light that is scattered many times
// Light is measured in units of the sun above the air: 1 = 133 000 lux, as radiance 133 000 cd/m2 (times pi).  A lit street has about 20 lux = 1.5e-4,
// a floodlit wall 15 cd/m2 = 1.1e-4, a lit window 95 cd/m2 = 7e-4 (LIT_WINDOW).  At night the eye adapts to the lamps, not to the moon:
const LAMP_LEVEL = 1.15e-5;                                        // gives an exposure of about 7500: windows bright, asphalt under lamps clearly seen (75 to 115 of 255 in photographs of Deak ter and the quay), side streets dark
const LAMPS_UP = 1.1e-5;                                           // light that lit streets send up to the house fronts and the clouds
export const LIT_WINDOW = 7.0e-4;
// The moon and the night sky are about a hundred times stronger than in reality, so that nights keep some shape.
const MOONLIGHT = [4.9e-5, 5.4e-5, 6.4e-5], MOON_ON_CLOUDS = 0.3;    // clouds over a lit city are grey and hardly brighter than the sky
const MOON_ON_CITY = 1.5;                                          // roofs and walls get more of it than the clouds, so that they keep their shape beside the lit streets
const MOON_FROM = -0.028, CLOUD_MOON_FROM = -0.075;                // height of the sun (radians) below which the moon lights the city, the clouds
const CITY_GLOW = [2.6e-6, 1.95e-6, 1.4e-6], DARK_SKY = [0.75e-6, 0.80e-6, 1.05e-6];     // light in the air above the city, near the horizon; moonlit air and the glow high up (photographs of the night sky: 12 to 25 of 255, nearly grey)
const MOON_DISC = 4.1e-4, STARLIGHT = 2.4e-4;
const LAMP_COLOR = [1.35, 0.95, 0.55];                             // colour of the light that lit streets send up
const NOON = 0.095, KEY = 0.90;                                    // brightness of a street in full sun, and what the exposure makes of it
const HIGH_SUN = 0.55;                                             // sine of the height above which a rising sun makes the ground brighter, but not the walls: the exposure stops there
// Photographs of Budapest on sunny days (39 of them measured) show the sky brighter and bluer than its physical ratio to the ground, and shade nearly grey:
const DAY_SKY = { gain: 0.2, deep: 0.3 }, GREY_SHADE = 0.45;
const highDay = (el) => smooth(8 * DEG, 30 * DEG, el);
// Paving that only the sky lights, blue / red in photographs of Budapest: 1.14, 1.30 and 1.44 with the sun 0 to 1 degree below the horizon, 1.41 and 0.99 at 3 to 4 degrees. So the shade is greyed until the lamps take over.
const SHADE_ENDS = [-12 * DEG, -6 * DEG];                           // height of the sun: greying of the shade begins, is full


export class Sky {
  constructor(g) {
    this.g = g;
    const gl = g.gpu.gl;
    this.prog = g.gpu.program('sky', FULLSCREEN_VS, SKY_FS);
    this.stars = g.gpu.program('stars', STAR_VS, STAR_FS);
    this.small = g.gpu.program('skyPicture', FULLSCREEN_VS, PICTURE_FS);
    this.picture = g.gpu.texture({ format: gl.RGBA16F, w: PICTURE, h: PICTURE, levels: 6, filter: gl.LINEAR_MIPMAP_LINEAR }); this.pictureFb = g.gpu.target([this.picture]);
    this.blend = g.gpu.program('skyBlend', FULLSCREEN_VS, BLEND_FS);
    const map = () => g.gpu.texture({ format: gl.RGBA16F, w: W, h: 2 * H });
    this.tex = map(); this.texFb = g.gpu.target([this.tex]); this.ends = [map(), map()];     // what the shaders read; where the blend starts and ends
    this.worker = new Worker(new URL('./atmosphere_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this.receive(e.data);
    this.worker.onerror = (e) => { throw new Error('Sky worker: ' + e.message); };
    this.asked = null; this.busy = false; this.state = null;       // state: what is shown now; next: where it goes
    this.exposure = 1; this.trim = 1; this.metered = null; this.cut = true; this.indoor = 0;
    this.lamps = null;                                             // brightness of the streets under lamps around the camera, set by the lamps
    const v = new Float32Array(STARS.flatMap(([ra, dec, m, hue]) => { const a = ra * 15 * DEG, d = dec * DEG; return [Math.cos(d) * Math.cos(a), Math.cos(d) * Math.sin(a), Math.sin(d), m, hue]; }));
    const b = g.gpu.buffer(v);
    this.starVao = g.gpu.vao([{ loc: 0, size: 4, type: gl.FLOAT, stride: 20, buffer: b }, { loc: 1, size: 1, type: gl.FLOAT, stride: 20, offset: 16, buffer: b }]);
  }

  // ---- the weather ----
  weather(dt) {                                                    // once per frame, before update()
    const { g } = this, c = g.clock;
    if (dt > 0) step(g.air, g.weather, dt, c.speed / 60, winter(c.day));
    g.air.mist = mistAt(g.air, c.day, c.hour, sunPosition(c.day, c.hour).elevation / DEG);
  }
  settle() { this.g.air = settled(this.g.weather); this.weather(0); }   // as if the weather had always been like this

  // Ask for a new sky when the sun has moved by more than a twentieth of a degree or the air has changed.
  update(clock, air, dt = 0) {
    const s = sunPosition(clock.day, clock.hour), haze = air.haze;
    this.sun = s; this.clock = clock;
    if (this.next && this.t < 1) this.show(Math.min(1, this.t + dt / this.span));
    const a = this.asked;
    if (this.busy || a && Math.abs(a.elevation - s.elevation) < 0.0009 && Math.abs(a.haze - haze) < 0.002) return;
    this.asked = { elevation: s.elevation, haze }; this.busy = true;
    this.worker.postMessage({ elevation: s.elevation, haze, W, H });
  }

  receive(d) {
    this.busy = false;
    const jump = !this.state || this.g.tool || Math.abs(d.elevation - this.state.elevation) > 0.05, now = performance.now();
    if (this.state && !jump) {                                     // go on from what is shown now
      const { last, next, t } = this;
      if (t < 1) { const m = next.map, a = last.map; for (let i = 0; i < m.length; i++) m[i] = a[i] + (m[i] - a[i]) * t; }
      this.last = { ...this.state, map: next.map }; this.store(0, this.last);
    }
    this.next = d; this.store(1, d);
    this.span = clamp((now - (this.when ?? now)) / 1000, 0.05, 0.4); this.when = now;   // the blend takes as long as the answers are apart
    this.show(jump ? 1 : 0);
    this.waiting?.(); this.waiting = null;
  }
  store(i, s) {                                                    // with a factor: at dusk the values would be too small for half floats
    const { gl } = this.g.gpu, k = s.scale = 1 / Math.max(evalSH(s.sh, 0, 1, 0)[1], 1e-10), up = (this.pixels ??= new Float32Array(s.map.length));
    for (let j = 0; j < up.length; j++) up[j] = s.map[j] * k;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.ends[i].t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, W, 2 * H, gl.RGBA, gl.FLOAT, up);
  }
  first() { return this.state ? Promise.resolve() : new Promise((r) => { this.waiting = r; }); }

  show(t) {                                                        // blend of the last answer and the next one
    const a = this.last, b = this.next; this.t = t;
    const mix = (x, y) => (Array.isArray(x) ? x.map((v, i) => mix(v, y[i])) : x + (y - x) * t), s = this.state = {};
    for (const k in b) if (k !== 'map') s[k] = t < 1 ? mix(a[k], b[k]) : b[k];
    this.scale = 1 / Math.max(evalSH(s.sh, 0, 1, 0)[1], 1e-10); this.stale = true;
  }

  // Clear sky in a direction, on the CPU. az: angle from the sun's azimuth
  look(az, y) {
    const s = this.state, el = Math.asin(y), v = Math.sqrt(el / (Math.PI / 2)) * 0.5 + 0.5, j = Math.min(H - 1, Math.floor(v * H)), i = clamp(Math.floor(Math.acos(Math.cos(az)) / Math.PI * W), 0, W - 1);
    const mu = Math.sqrt(1 - y * y) * Math.cos(az) * Math.cos(s.elevation) + y * Math.sin(s.elevation), p = hazePhase(mu), o = (j * W + i) * 4, m = ((H + j) * W + i) * 4;
    const { last, next, t } = this, at = (d, c) => d.map[o + c] + d.map[m + c] * p;
    return [0, 1, 2].map((c) => (t < 1 ? at(last, c) * (1 - t) + at(next, c) * t : at(next, c)));
  }

  // Where the light comes from: the sun, or at night the moon.
  direction() {
    const sun = this.sun, el = sun.elevation, isMoon = el < MOON_FROM;
    // the moon stands opposite the sun, but never low, so that nights keep some shape
    const mAz = sun.azimuth + Math.PI * 0.86, mEl = clamp(-el, 0.45, 0.9), moon = [Math.sin(mAz) * Math.cos(mEl), Math.sin(mEl), -Math.cos(mAz) * Math.cos(mEl)];
    return { isMoon, moon, dir: isMoon ? moon : norm([sun.dir[0], Math.max(sun.dir[1], 0.03), sun.dir[2]]) };
  }

  // Everything that depends on the hour and the weather, for the uniform block.
  light(air, night) {
    const st = this.state, sun = this.sun, el = sun.elevation, k = SKY_GAIN, { clouds, renderer } = this.g, { isMoon, moon, dir } = this.direction();
    const cloudMoon = el < CLOUD_MOON_FROM, cloudDir = cloudMoon ? moon : norm([sun.dir[0], Math.max(sun.dir[1], -0.03), sun.dir[2]]);
    if (renderer.reset || !clouds.fresh) clouds.restart(cloudDir, cloudMoon, dir);
    const seen = clouds.seen, rise = smooth(MOON_FROM, MOON_FROM - 0.05, el), moonlight = MOONLIGHT.map((c) => c * rise * MOON_ON_CLOUDS), direct = isMoon ? MOONLIGHT.map((c) => c * rise * MOON_ON_CITY) : st.sun;
    const albedo = lerp(0.17, 0.6, air.snow), glow = CITY_GLOW.map((c) => c * night * (1 + 0.5 * air.cover)), dark = DARK_SKY.map((c) => c * night);
    const share = clamp(seen.open, 0, 1);                          // open sky, and roughly the share of the city in the sun

    // colours that go into the clouds
    const clear = evalSH(st.sh, 0, 1, 0).map((v, c) => v * k + dark[c]), sinE = Math.max(dir[1], 0);
    const street = clear.map((v, c) => albedo * (direct[c] / Math.PI * sinE * share + v * (0.35 + 0.65 * share)) + glow[c]);
    const L = {
      dir, sunDir: sun.dir, isMoon, moon, direct, cloudDir, cloudMoon,
      cloudSun: st.cloud, cloudNear: st.cloudNear, cloudFar: st.cloudFar, cloudMoonlight: moonlight, iceSun: st.ice.map((v, c) => v + moonlight[c]), cloudSky: clear, cloudGround: street,
      glow, dark, grey: smooth(0.80, 1, air.cover), share,
    };

    // light of the sky as harmonics: the clear sky, minus what the clouds hide, plus what they send down
    const c = Math.cos(sun.azimuth - Math.PI / 2), s = Math.sin(sun.azimuth - Math.PI / 2);     // the map's x axis points to the sun
    const sh = rotateSH(st.sh, c, s).map((v) => v.map((x) => x * k)), more = Array.from({ length: 9 }, () => [0, 0, 0]);
    for (let j = 0, y0 = 0; j < BANDS; j++) {
      const y1 = Math.sqrt((j + 1) / BANDS), y = Math.sqrt((j + 0.5) / BANDS), dw = (y1 - y0) * 2 * Math.PI / SECTORS, r = Math.sqrt(1 - y * y); y0 = y1;
      for (let i = 0; i < SECTORS; i++) {
        const a = (i + 0.5) / SECTORS * 2 * Math.PI, d = [Math.cos(a) * r, y, Math.sin(a) * r], own = glow.map((v, q) => v * (0.05 + Math.exp(-6.5 * y)) + dark[q]);
        const o = (j * SECTORS + i) * 4, m = seen.data, back = this.look(a - (sun.azimuth - Math.PI / 2), y), src = cloudMoon ? moonlight : st.cloud;
        addSH(more, ...d, back.map((v, q) => (m[o + 3] - 1) * v * k + m[o + 3] * own[q] + m[o] * src[q] + m[o + 1] * clear[q] + m[o + 2] * street[q]), dw);
      }
    }
    irradiance(more).forEach((v, i) => v.forEach((x, q) => { sh[i][q] += x; }));
    L.lamps = this.lamps ?? LAMP_LEVEL * night;
    LAMP_COLOR.forEach((c, q) => { const up = c * LAMPS_UP * night; sh[0][q] += up / 2; sh[1][q] -= up / 2; });   // lit streets shine on the facades from below
    const calm = GREY_SHADE * smooth(...SHADE_ENDS, el) * share;
    L.sh = sh.map((v) => { const l = v[0] * 0.2126 + v[1] * 0.7152 + v[2] * 0.0722; return v.map((x) => lerp(x, l, calm)); }); L.zenith = evalSH(L.sh, 0, 1, 0).map((v) => Math.max(v, 1e-9));
    this.balance(L, el);
    return L;
  }

  // White balance like a camera set between daylight and automatic: noon is white, the evening stays warm and the blue hour blue.
  // It is applied to all light alike, so that sky and streets belong together.
  balance(L, el) {
    const m = [0, 1, 2].map((c) => L.direct[c] / Math.PI * Math.max(L.dir[1], 0.2) * (0.3 + 0.7 * L.share) + L.zenith[c] + 1e-9), mean = (m[0] + m[1] + m[2]) / 3;
    const k = lerp(lerp(0.06, 0.36, smooth(-4 * DEG, 20 * DEG, el)), 0.55 + 0.3 * Math.max(this.g.air.rain, this.g.air.flakes), L.grey) * smooth(-14 * DEG, -6 * DEG, el);   // grey days are grey at every hour, wet ones most of all
    const wb = L.wb = m.map((v) => Math.pow(mean / v, k));
    for (const n of ['direct', 'cloudSun', 'cloudNear', 'cloudFar', 'cloudMoonlight', 'iceSun', 'cloudSky', 'cloudGround', 'glow', 'dark', 'zenith']) L[n] = L[n].map((v, c) => v * wb[c]);
    L.sh = L.sh.map((v) => v.map((x, c) => x * wb[c]));
  }

  // Exposure from the light that falls on open ground, so it hardly jumps with the direction of view.  What the picture shows corrects half of the rest: a narrow street in the rain gets three
  // times less light than the open ground, and a camera follows that.  metered: mean brightness of the picture (log2) if the exposure were 1; null until there is one.
  // g.sky.indoor (0..1, set by the interiors) lets it open much further and faster, for rooms on a sunny day.
  expose(light, dt, snap) {
    const e = (light.zenith[1] + light.direct[1] / Math.PI * clamp(light.dir[1], 0.12, HIGH_SUN) * (0.25 + 0.75 * light.share)) * 0.30 + light.lamps;
    // like the eye and a good photographer, the exposure follows the light but not all the way: rain is a stop darker than the sun, dusk 2, night 2.7
    const less = Math.max(0, Math.log2(NOON / Math.max(e, 1e-8))), base = KEY * (1 + 0.45 * this.g.air.snow * light.grey) * (1 - 0.06 * this.g.air.rain) / Math.max(e, 1e-8) * Math.pow(2, -3 * (1 - Math.exp(-less / 6)));   // snow must look white, rain gloomy
    const cut = snap || this.cut, k = this.cut ? 1 : 1 - Math.exp(-dt * lerp(0.4, 1.2, this.indoor));
    if (this.metered !== null) this.trim = trimFor(this.metered + Math.log2(base), this.g.night, this.indoor, this.trim, k, light.grey * (1 - this.g.air.snow) * smooth(0, 10 * DEG, this.sun.elevation));      // lying snow is meant to be white, and evenings dark
    this.cut = snap || (this.cut && this.metered === null);        // after a jump the first measurement counts at once
    const want = base * this.trim;
    this.exposure = cut ? want : Math.exp(lerp(Math.log(want), Math.log(this.exposure), Math.exp(-dt * 2)));
    return this.exposure;
  }

  // The small picture of the sky for this frame, before the probe and the light pass need it.
  prepare(r) {
    const { gpu } = this.g, gl = gpu.gl; gpu.depthTest(false, false); gl.disable(gl.BLEND);
    if (this.stale) {
      const { last, next, t, scale } = this, u = gpu.use(this.blend); this.stale = false;
      gpu.bindTarget(this.texFb, W, 2 * H); gpu.bind(0, this.ends[0]); gl.uniform1i(u.tA, 0); gpu.bind(1, this.ends[1]); gl.uniform1i(u.tB, 1);
      const day = highDay(this.sun.elevation), k = scale * (1 + DAY_SKY.gain * day);
      gl.uniform1f(u.uDeep, 1 + DAY_SKY.deep * day); gl.uniform2f(u.uShare, t < 1 ? (1 - t) * k / last.scale : 0, t * k / next.scale); gpu.fullscreen();
    }
    gpu.bindTarget(this.pictureFb, PICTURE, PICTURE); const u = gpu.use(this.small);
    gpu.bind(1, this.tex); gl.uniform1i(u.tSky, 1); this.uniforms(u, r); this.g.clouds.uniforms(u, 2); gpu.fullscreen();
    gpu.bind(1, this.picture); gl.generateMipmap(gl.TEXTURE_2D); gpu.depthTest(true);
  }

  draw(r) {
    const { gpu } = this.g, gl = gpu.gl, u = gpu.use(this.prog), L = r.light, x = this.exposure;
    gpu.bind(0, r.t.depth); gl.uniform1i(u.tDepth, 0);
    gpu.bind(1, this.tex); gl.uniform1i(u.tSky, 1);
    this.uniforms(u, r); this.g.clouds.uniforms(u, 2);
    gl.uniform3f(u.uSunAt, ...this.sun.dir);
    const disc = L.isMoon ? 0 : Math.min(5000 * x, 3e4 / Math.max(...L.direct));   // the real one is 15000 times brighter than white paper; this is enough to glare, and half floats can hold it
    gl.uniform3f(u.uDisc, ...L.direct.map((c) => c * disc));
    gl.uniform4f(u.uMoon, ...L.moon, L.isMoon ? MOON_DISC * x * smooth(-0.03, -0.1, this.sun.elevation) : 0);
    gpu.fullscreen();
    this.drawStars(r, L, x);
  }

  drawStars(r, L, x) {
    const strength = smooth(-5 * DEG, -13 * DEG, this.sun.elevation); if (!strength) return;
    const { gpu } = this.g, gl = gpu.gl, u = gpu.use(this.stars), c = this.clock, lat = 47.4979 * DEG;
    const utc = c.hour - 1 - (c.day >= 88 && c.day < 299 ? 1 : 0), turn = (6.62 + 0.0657098 * (c.day - 1) + 1.0027379 * utc) * 15 * DEG + 19.0402 * DEG;   // sidereal time in Budapest
    gpu.bindTarget(r.fb.hdrDepth, r.w, r.h); gpu.depthTest(true, false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    this.g.clouds.uniforms(u, 2);
    gl.uniform4f(u.uTurn, Math.cos(turn), Math.sin(turn), Math.cos(lat), Math.sin(lat)); gl.uniform1f(u.uStars, STARLIGHT * x * strength);
    gl.bindVertexArray(this.starVao); gpu.arrays(gl.POINTS, 0, STARS.length); gl.bindVertexArray(null);
    gl.disable(gl.BLEND); gpu.depthTest(false, false);
  }

  // For every program with SKY_LOOKUP
  uniforms(u, r) {
    const gl = this.g.gpu.gl, L = r.light, x = this.exposure;
    if (u.uSunSky) gl.uniform4f(u.uSunSky, this.sun.dir[0], this.sun.dir[2], 1, this.sun.dir[1]);
    if (u.uSkyGain) gl.uniform3f(u.uSkyGain, ...L.wb.map((c) => c * x * SKY_GAIN / this.scale));
    if (u.uSkyGlow) gl.uniform3f(u.uSkyGlow, ...L.glow.map((c) => c * x));
    if (u.uSkyDark) gl.uniform3f(u.uSkyDark, ...L.dark.map((c) => c * x));
    if (u.uVeil) gl.uniform4f(u.uVeil, ...L.zenith.map((c) => c * x), L.grey);
  }

  // Extinction for the uniform block: haze per metre at the ground, 1 / its scale height, ground level, mist over the river;
  // fog per metre, height up to which it is thick, metres over which it thins out above, share of the sun that comes through the clouds.
  fog(air, light) { return [[air.haze / (HM * 1000), 1 / (HM * 1000), 105, air.mist * 0.022], [air.fog, air.fogTop, lerp(14, 120, smooth(150, 350, air.fogTop)), light.share]]; }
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
