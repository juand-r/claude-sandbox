// Shapes and shaders for what is seen of the tasks (mission_marks.js) and for the rivals of the races (mission_rivals.js).
//
// One program and one buffer of instances for everything.  Strokes of a brush are strips whose streaks and dry ends come from the pixel
// shader; trams are tubes whose windows, doors and bands come from it too.  All are flat coloured figures (MODEL_TOON) like Pamacs, so
// they keep their colour where the city is still a drawing.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';

// Instance, 16 floats: place x y z and direction | size x y z and slope | colour r g b (linear) and strength | way since the last frame and a number of its own
export const WORDS = 16;
export const SHAPE = { hoop: 0, stroke: 1, bar: 2, drop: 3, run: 4, car: 5, racer: 6 };
export const ATTRIBS = { aCorner: 0, aNormal: 1, aPart: 2, iPos: 3, iSize: 4, iColour: 5, iMore: 6 };

// ---- meshes: lists of corners (place, normal, part) and of triangles ----
class Mesh {
  constructor() { this.v = []; this.i = []; }
  get n() { return this.v.length / 7; }
  put(p, n, part = 0) { this.v.push(...p, ...n, part); return this.n - 1; }
  grid(nu, nv, at) {                                               // at(u, v) -> [place, normal, part]; u, v in 0..1
    const b = this.n; for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) this.put(...at(i / nu, j / nv));
    for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = b + i * (nv + 1) + j, c = a + nv + 1; this.i.push(a, c, a + 1, a + 1, c, c + 1); }
    return this;
  }
  ball(c, r, part, nu = 12, nv = 8, squash = 1) {
    return this.grid(nu, nv, (u, v) => { const a = u * 2 * Math.PI, b = v * Math.PI, n = [Math.sin(b) * Math.sin(a), Math.cos(b), Math.sin(b) * Math.cos(a)]; return [[c[0] + n[0] * r, c[1] + n[1] * r * squash, c[2] + n[2] * r], n, part]; });
  }
  // A body along z from sections [z, half width, bottom, top]; round: 2 ellipse, more: a box with round corners
  loft(sections, round, part, x0 = 0, around = 20) {
    const p = (k, t) => { const [z, w, y0, y1] = sections[k], a = t * 2 * Math.PI, c = Math.sin(a), s = Math.cos(a), q = (x) => Math.sign(x) * Math.abs(x) ** (2 / round); return [x0 + w * q(c), (y0 + y1) / 2 + (y1 - y0) / 2 * q(s), z]; };
    const n = sections.length - 1;
    this.grid(n, around, (u, v) => {
      const k = Math.round(u * n), t = v, e = 0.004, a = p(k, t - e), b = p(k, t + e), c = p(Math.max(0, k - 1), t), d = p(Math.min(n, k + 1), t), x = sub(b, a), y = sub(d, c), m = cross(x, y), l = Math.hypot(...m) || 1; return [p(k, t), m.map((q) => q / l), part];
    });
    for (const [k, s] of [[0, 1], [n, -1]]) {                      // lids; the first section lies behind (z positive)
      const [z, , y0, y1] = sections[k], m = this.put([x0, (y0 + y1) / 2, z], [0, 0, s], part), b = this.n; for (let j = 0; j <= around; j++) this.put(p(k, j / around), [0, 0, s], part);
      for (let j = 0; j < around; j++) this.i.push(...(s > 0 ? [m, b + j + 1, b + j] : [m, b + j, b + j + 1]));
    }
    return this;
  }
  wheel(x, y, z, r, half, part) {
    const s = []; for (const [w, q] of [[half, 0.86], [half * 0.7, 1], [-half * 0.7, 1], [-half, 0.86]]) s.push([w, r * q]);
    this.grid(3, 18, (u, v) => { const [w, q] = s[Math.round(u * 3)], a = v * 2 * Math.PI; return [[x + w, y + Math.cos(a) * q, z + Math.sin(a) * q], [0.25 * Math.sign(w), Math.cos(a), Math.sin(a)], part]; });
    for (const d of [1, -1]) { const m = this.put([x + d * half, y, z], [d, 0, 0], 2), b = this.n; for (let j = 0; j <= 18; j++) { const a = j / 18 * 2 * Math.PI; this.put([x + d * half, y + Math.cos(a) * r * 0.86, z + Math.sin(a) * r * 0.86], [d, 0, 0], j % 3 ? 2 : 1); } for (let j = 0; j < 18; j++) this.i.push(m, b + j, b + j + 1); }
    return this;
  }
}
const sub = (a, b) => a.map((x, i) => x - b[i]), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

function box(m) {                                                  // from -0.5 to 0.5
  for (let k = 0; k < 3; k++) for (const s of [-1, 1]) {
    const n = [0, 0, 0]; n[k] = s; const a = (k + 1) % 3, b = (k + 2) % 3, c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([p, q]) => { const v = [0, 0, 0]; v[k] = s / 2; v[a] = p / 2; v[b] = q / 2; return m.put(v, n); });
    m.i.push(c[0], c[1], c[2], c[0], c[2], c[3]);
  }
  return m;
}

// The racing car of 1936: a cigar on four wheels, the driver in the open; metres, forward is -z
function racer() {
  const m = new Mesh().loft([[2.15, 0.05, 0.42, 0.56], [1.9, 0.2, 0.34, 0.74], [1.3, 0.36, 0.27, 0.96], [0.7, 0.42, 0.25, 0.98], [0.3, 0.42, 0.25, 0.86], [-0.4, 0.41, 0.25, 0.86], [-1.3, 0.36, 0.26, 0.82], [-1.75, 0.30, 0.28, 0.76], [-1.95, 0.22, 0.32, 0.70]], 2.4, 0);
  m.loft([[1.55, 0.02, 0.9, 0.95], [0.95, 0.10, 0.9, 1.10], [0.62, 0.11, 0.9, 1.12]], 2, 0);                // the fairing behind the head
  m.loft([[-1.94, 0.20, 0.34, 0.68], [-1.99, 0.19, 0.35, 0.67]], 2.4, 1);                                  // the mouth
  for (const x of [-0.72, 0.72]) { m.wheel(x, 0.35, 1.15, 0.35, 0.10, 1); m.wheel(x, 0.33, -1.25, 0.33, 0.08, 1); }
  m.loft([[1.19, 0.68, 0.32, 0.38], [1.11, 0.68, 0.32, 0.38]], 3, 2); m.loft([[-1.21, 0.68, 0.30, 0.36], [-1.29, 0.68, 0.30, 0.36]], 3, 2);          // axles
  m.ball([0, 1.08, 0.42], 0.135, 3); m.ball([0, 0.80, 0.42], 0.22, 4, 12, 6, 0.9);
  m.loft([[0.9, 0.045, 0.40, 0.49], [-0.9, 0.045, 0.44, 0.53]], 2, 2, -0.47, 8);                           // the exhaust
  return m;
}

export function meshes() {
  const strip = (n) => new Mesh().grid(n, 2, (u, v) => [[u, v * 2 - 1, 0], [0, 0, 1], 0]);
  const tube = new Mesh().loft([[0.5, 0.42, 0.02, 0.97], [0.485, 0.485, 0, 1], [0.4, 0.5, 0, 1], [-0.4, 0.5, 0, 1], [-0.485, 0.485, 0, 1], [-0.5, 0.42, 0.02, 0.97]], 9, 0, 0, 36);
  return [strip(72), strip(6), box(new Mesh()), new Mesh().ball([0, 0, 0], 1, 0, 16, 10), strip(14), tube, racer()].map(outwards).map(({ v, i }) => ({ v: new Float32Array(v), i: new Uint16Array(i) }));
}
// The graphics chip leaves out triangles that turn their back to the camera.  Which side is the front follows from the normals of their corners.
function outwards(m) {
  const { v, i } = m, at = (c, o) => [0, 1, 2].map((k) => v[c * 7 + o + k]);
  for (let t = 0; t < i.length; t += 3) {
    const [a, b, c] = [i[t], i[t + 1], i[t + 2]], n = cross(sub(at(b, 0), at(a, 0)), sub(at(c, 0), at(a, 0))), out = [a, b, c].reduce((s, q) => s + at(q, 3).reduce((e, x, k) => e + x * n[k], 0), 0);
    if (out < 0) { i[t + 1] = c; i[t + 2] = b; }
  }
  return m;
}

// ---- shaders ----
const names = Object.entries(SHAPE).map(([k, v]) => `#define ${k.toUpperCase()} ${v}\n`).join('');

export const VS = `${COMMON}${names}
uniform vec3 uOrigin; uniform int uShape;
in vec3 aCorner, aNormal; in float aPart; in vec4 iPos, iSize, iColour, iMore;
#ifndef DEPTH_ONLY
out vec3 vN, vRel, vNow, vWas, vLocal; out vec2 vAt; flat out vec4 vColour; flat out vec3 vSize; flat out float vOwn; out float vPart;
#endif
vec3 turned(vec3 p) {                                              // slope first (the front goes up), then direction: 0 north, clockwise
  float c = cos(iSize.w), s = sin(iSize.w); p = vec3(p.x, p.y * c - p.z * s, p.y * s + p.z * c);
  c = cos(iPos.w); s = sin(iPos.w); return vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c);
}
void main() {
  vec3 at = iPos.xyz + uOrigin, p, n; float u = aCorner.x, v = aCorner.y;
  if (uShape == HOOP) {                                            // one turn of a round brush and a little more
    float a = u * 6.75 + iMore.w * 6.28, w = 0.5 * iSize.z * (0.30 + 0.70 * sin(PI * pow(u, 0.62))), r = iSize.x + v * w;
    p = turned(vec3(sin(a) * r, cos(a) * r, (u - 0.5) * 0.06)); n = turned(vec3(sin(a) * v * 0.5, cos(a) * v * 0.5, 1.0));
    n *= dot(n, at + p) > 0.0 ? -1.0 : 1.0;                        // both sides are painted
  } else if (uShape == STROKE) {                                   // on the ground, pointed at the front
    float w = (1.0 - pow(abs(u * 2.0 - 1.0), 3.0) * (u > 0.5 ? 0.9 : 0.35)) * (0.9 + 0.1 * sin(iMore.w * 50.0 + u * 9.0));
    p = turned(vec3(v * 0.5 * iSize.x * w, 0.0, (0.5 - u) * iSize.z)); n = vec3(0.0, 1.0, 0.0);
  } else if (uShape == RUN) {                                      // hangs in the air and turns to the viewer
    vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), -vec3(at.x, 0.0, at.z) + vec3(1e-4))); float w = 0.5 * iSize.x * (1.0 - 0.3 * smoothstep(0.0, 0.5, u) + 0.2 * smoothstep(0.5, 1.0, u));
    p = side * v * w + vec3(0.0, u * iSize.y, 0.0) + side * 0.05 * iSize.x * sin(u * 5.0 + iMore.w * 20.0 + uCam.w * 1.3) * u; n = normalize(-at) * 0.6 + side * v * 0.25 + vec3(0.0, 0.7, 0.0);          // half upwards: it has to be bright from all sides
  } else { p = turned(aCorner * (uShape == RACER ? vec3(1.0) : iSize.xyz)); n = turned(aNormal / (uShape == RACER ? vec3(1.0) : iSize.xyz)); }
  p += at; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vN = n; vRel = p; vNow = (uVPNow * vec4(p, 1.0)).xyw; vWas = (uVPPrev * vec4(p - iMore.xyz, 1.0)).xyw;
  vLocal = aCorner * iSize.xyz; vAt = vec2(u, v); vColour = iColour; vSize = iSize.xyz; vOwn = iMore.w; vPart = aPart;
#endif
}`;

export const FS = `${COMMON}${GBUFFER_OUT}${names}
layout(location = 4) out vec2 g4;
uniform int uShape;
in vec3 vN, vRel, vNow, vWas, vLocal; in vec2 vAt; flat in vec4 vColour; flat in vec3 vSize; flat in float vOwn; in float vPart;
float band(float a, float b, float x) { float w = max(fwidth(x), 1e-4); return smoothstep(a - w, a + w, x) * (1.0 - smoothstep(b - w, b + w, x)); }

// The body of a tram: x across, y up from its bottom, z along, all in metres.  vColour.a: 1 closed at both ends, 2 driver's cab in front, 3 behind.  vOwn: 0 tram, 1 small underground, 2 cogwheel train, 3 Siklo
vec3 body(inout Surface s, vec3 n) {
  float h = vLocal.y / vSize.y, len = vSize.z, z = vLocal.z, end = vColour.a > 1.5 ? (vColour.a > 2.5 ? z : -z) - len * 0.5 : -9.0; int kind = int(vOwn + 0.5);
  vec3 paint = vColour.rgb, light = kind == 2 ? vec3(0.80, 0.78, 0.72) : kind == 3 ? vec3(0.55, 0.42, 0.22) : vec3(0.72, 0.70, 0.62), c = paint;
  float low = kind == 3 ? 0.42 : 0.36, high = kind == 1 ? 0.80 : 0.76, every = kind == 3 ? vSize.z : 1.45;
  c = mix(c, vec3(0.045), 1.0 - smoothstep(0.10, 0.11, h));                                        // wheels and frame in the dark below
  c = mix(c, light, band(kind == 2 ? 0.30 : high + 0.02, kind == 2 ? 0.80 : 0.87, h));
  c = mix(c, vec3(0.42, 0.43, 0.44), smoothstep(0.87, 0.88, h));                                   // roof
  float side = step(0.5, abs(n.x)), f = fract(z / every + 0.5), pane = band(low, high, h) * band(0.07, 0.93, f) * side;
  float door = side * step(0.5, fract((z / len) * 1.0 + 0.25)) * band(0.44, 0.56, fract(z / len * 2.0 + 0.5)) * (kind == 3 ? 0.0 : 1.0);
  pane = max(pane, door * band(0.17, high, h) * (1.0 - band(0.495, 0.505, fract(z / len * 2.0 + 0.5))));
  float front = step(-0.35, end) * (1.0 - side); pane = max(pane, front * band(0.42, 0.80, h) * band(-0.42, 0.42, vLocal.x / vSize.x));
  float lamp = front * (1.0 - smoothstep(0.09, 0.11, length(vec2(abs(vLocal.x) - vSize.x * 0.33, vLocal.y - vSize.y * 0.24))));
  float line = max(band(0.115, 0.125, h), band(low - 0.02, low - 0.012, h)); c = mix(c, c * 0.35, line * side * 0.8);
  c = mix(c, mix(vec3(0.030, 0.040, 0.048), vec3(0.16, 0.19, 0.21), smoothstep(low, high, h) * 0.6 + 0.25 * step(0.5, fract(vRel.x * 0.05 + h))), pane);
  s.glow += pane * uNight.x * uNight.z * 0.55 * vec3(1.0, 0.86, 0.62) + lamp * vec3(1.0, 0.93, 0.78) * (0.25 + 2.5 * uNight.x) * uNight.z; return mix(c, vec3(0.9), lamp);
}

void main() {
  vec3 n = normalize(vN), c = vColour.rgb; Surface s = surface(); float noise = ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)), keep = 1.0; s.extra = 0.85;
  if (uShape == HOOP || uShape == STROKE || uShape == RUN) {       // hairs of the brush leave streaks, and towards the end it runs dry
    float drip = 1.0;
    if (uShape == RUN) { float q = vAt.y * 3.5 + 3.5, e = fract(q) - 0.5; drip = smoothstep(-0.006, 0.006, vAt.x - 0.20 * vnoise(vec2(floor(q) * 5.7 + 0.5, vOwn * 53.0)) - 0.12 * e * e * e * e * 16.0); }          // it hangs down in seven drops
    float along = uShape == HOOP ? 14.0 : uShape == RUN ? 5.0 : 2.0, hair = vnoise(vec2(vAt.y * 6.0 + vOwn * 91.0, vAt.x * along)) * 0.65 + vnoise(vec2(vAt.y * 17.0 + vOwn * 37.0, vAt.x * along * 2.0)) * 0.35;
    float dry = uShape == RUN ? smoothstep(0.35, 1.0, vAt.x) : smoothstep(0.45, 1.05, vAt.x) * 0.8, rim = 1.0 - smoothstep(0.80, 1.0, abs(vAt.y) + 0.25 * (hair - 0.5));
    keep = smoothstep(dry - 0.12, dry + 0.12, hair * 0.8 + 0.16) * rim * drip * vColour.a; c *= 0.50 + 0.85 * hair; s.extra = 0.6;
    s.glow = c * uNight.x * uNight.z * 0.30;                       // paint that can be found at night
  } else if (uShape == CAR) c = body(s, n);
  else if (uShape == RACER) { int p = int(vPart + 0.5); c = p == 1 ? vec3(0.018) : p == 2 ? vec3(0.42, 0.42, 0.40) : p == 3 ? vec3(0.20, 0.085, 0.035) : p == 4 ? vec3(0.50, 0.47, 0.40) : c; }
  else { keep = vColour.a; if (uShape == DROP) { c = mix(c, vec3(1.0), 0.75 * smoothstep(0.90, 0.96, dot(n, normalize(vec3(-0.4, 0.8, 0.45) - normalize(vRel) * 0.5)))); s.glow = c * uNight.x * uNight.z * 0.25; } }
  if (keep < 0.999 && keep < noise + 0.001) discard;
  s.albedo = c; s.normal = n; s.rough = uShape == CAR || uShape == RACER ? 0.45 : 0.9; s.model = MODEL_TOON; s.sky = 0.9;
  bool moves = uShape == DROP || uShape == CAR || uShape == RACER; s.moving = moves ? 1.0 : 0.0; writeSurface(s); g4 = moves ? (vNow.xy / vNow.z - vWas.xy / vWas.z) * 0.5 : vec2(1000.0);         // 1000: only the camera moves
}`;
export const DEPTH = 'void main() {}';
