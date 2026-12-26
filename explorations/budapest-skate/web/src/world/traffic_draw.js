// Draws the cars that drive (all kinds and levels with one call, models from props/library.bin), their lamps as points of light and the light of their headlights on the street.
//
// Texture of the copies: two rows of table (for each draw: first copy, row of the palette, unit, materials of the wheels as bits | wheels: half track, front axle, rear axle, radius),
// (for somebody on a bicycle the half track is 0, and his legs follow the pedals: uRider, from info.rider of vehicles/cyclist),
// then five texels for each car: place, turn of the wheels | rotation | place in the last frame, steering | rotation then | colour, lamps + 256 * light of the sky, dive of the nose, number.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { PATTERN, QUAT, MODEL_MAIN, LAMP_GLSL } from './models.js';
import { PLATE_GLSL } from './plates.js';
import { FOG_LAYERS } from '../render/sky.js';
import { hash } from '../core/math.js';

const WIDTH = 512, HEAD = 2, TEXELS = 5, MOST = 200;               // texels in a row; rows of table; for each car; cars
export const LAMP = { head: 1, tail: 2, brake: 4, indicator_left: 8, indicator_right: 16, reverse: 32, sign: 64 };
const CODE = 20;                                                   // texScale of the lamps in my copy of the palette: 20 + number of the bit
const NITS = [30000, 1400, 14000, 16000, 16000, 14000, 700];       // how bright the glass of each lamp is
const LIMBS = ['thigh_l', 'shin_l', 'shoe_l', 'thigh_r', 'shin_r', 'shoe_r', 'crank'];         // the first materials of the cyclist
const WHEEL = ['rubber', 'silver', 'spokes', 'rim', 'rim_dark', 'disc', 'chrome', 'gap', 'under', 'trim'];     // materials of a wheel; what of them lies outside the wheels does not turn
const POOL = 6;                                                    // numbers for the light of one car on the street
const UNITS = { inst: 2, palette: 1 };

const VS = (multi) => `${multi ? '#extension GL_ANGLE_multi_draw : require\n' : ''}${COMMON}${QUAT}
uniform vec3 uOrigin, uOriginB; uniform highp sampler2D tInst;
${multi ? '#define DRAW (gl_DrawID + uDraw)' : '#define DRAW uDraw'}
uniform int uDraw; uniform vec4 uRider[3];                         // height and depth of hip and pedals | crank, thigh, shin, angle of the left pedal in the model | ankle, seen from the pedal
in vec3 aPos; in vec2 aOct; in vec2 aUv; in uvec4 aMat;
#ifndef DEPTH_ONLY
out vec3 vN, vT; out vec2 vUv; flat out uint vMat; out vec3 vLight; flat out vec4 vTint; out vec3 vRel; flat out float vSeed; flat out int vRow, vLamps; out vec4 vNow, vWas;
#endif
vec4 T(int i) { return texelFetch(tInst, ivec2(i % ${WIDTH}, i / ${WIDTH} + ${HEAD}), 0); }
vec2 rot(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(c * v.x - s * v.y, s * v.x + c * v.y); }
vec2 ankle(float a) { return uRider[0].zw + uRider[1].x * vec2(cos(a), sin(a)) + uRider[2].xy; }
vec2 knee(vec2 to) { vec2 d = to - uRider[0].xy; float l = min(length(d), uRider[1].y + uRider[1].z - 0.001), b = acos((sq(uRider[1].y) + l * l - sq(uRider[1].z)) / (2.0 * uRider[1].y * l)); return uRider[0].xy + rot(d / length(d), -b) * uRider[1].y; }
vec2 turned(vec2 v, vec2 from, vec2 to) { from = normalize(from); to = normalize(to); float c = dot(from, to), s = from.x * to.y - from.y * to.x; return vec2(c * v.x - s * v.y, s * v.x + c * v.y); }
void pedal(int part, float a, inout vec3 v, inout vec3 n) {        // the leg for the pedals at the angle a (from the top, forwards)
  float a0 = uRider[1].w; if (part == 6) { v.yz = rot(v.yz - uRider[0].zw, a - a0) + uRider[0].zw; n.yz = rot(n.yz, a - a0); return; }
  if (part > 2) { part -= 3; a += PI; a0 += PI; } vec2 A0 = ankle(a0), A = ankle(a), K0 = knee(A0), K = knee(A), H = uRider[0].xy;
  if (part == 0) { v.yz = H + turned(v.yz - H, K0 - H, K - H); n.yz = turned(n.yz, K0 - H, K - H); } else if (part == 1) { v.yz = K + turned(v.yz - K0, A0 - K0, A - K); n.yz = turned(n.yz, A0 - K0, A - K); } else v.yz += A - A0;
}
void main() {
  vec4 D = texelFetch(tInst, ivec2(DRAW, 0), 0), W = texelFetch(tInst, ivec2(DRAW, 1), 0); int k = (int(D.x) + gl_InstanceID) * ${TEXELS};
  vec4 a = T(k), q = T(k + 1), b = T(k + 2), r = T(k + 3), e = T(k + 4); vec3 v = aPos * D.z, was, n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y);
  float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vec3 tan = abs(n.y) > 0.9987 ? vec3(1, 0, 0) : normalize(vec3(n.z, 0.0, -n.x));
  bool front = v.z > 0.0; vec3 hub = vec3(sign(v.x) * W.x, W.w, front ? W.y : W.z);
  if ((int(D.w) >> int(aMat.x) & 1) == 1 && length(v.yz - hub.yz) < W.w + 0.02 && abs(v.x - hub.x) < 0.17) {      // a wheel: it turns, and the front ones steer
    vec3 w = v - hub; w.yz = rot(w.yz, a.w); n.yz = rot(n.yz, a.w); tan.yz = rot(tan.yz, a.w);
    if (front) { w.zx = rot(w.zx, b.w); n.zx = rot(n.zx, b.w); tan.zx = rot(tan.zx, b.w); }
    v = w + hub; was = v;                                          // the smear of the turning wheel itself is left out
  } else if (W.x == 0.0) { if (int(aMat.x) < 7) pedal(int(aMat.x), e.z, v, n); was = v; } else { v.yz = rot(v.yz - vec2(0.4, 0.0), -e.z) + vec2(0.4, 0.0); was = v; }
  vec3 p = turn(q, v) + a.xyz + uOrigin; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vNow = uVPNow * vec4(p, 1.0); vWas = uVPPrev * vec4(turn(r, was) + b.xyz + uOriginB, 1.0);
  vN = turn(q, n); vT = turn(q, tan); vUv = aUv * 0.01; vMat = aMat.x; vLight = vec3(aMat.yzw) / 255.0; vLight.x *= floor(e.y / 256.0) / 255.0;
  vec3 tint = mod(floor(e.x / vec3(1.0, 256.0, 65536.0)), 256.0) / 255.0; vTint = vec4(tint * tint, 0.0); vLamps = int(mod(e.y, 256.0)); vRel = p; vSeed = e.w; vRow = int(D.y);
#endif
}`;

const FS = `${COMMON}${GBUFFER_OUT}
flat in int vRow, vLamps;
#define ROW vRow
#define PLATE_NUMBER uint(vSeed * 97.0 + 0.5)
${PATTERN}${PLATE_GLSL}${LAMP_GLSL}
const float NITS[${NITS.length}] = float[](${NITS.map((n) => n.toFixed(1)).join(', ')});
vec3 carGlow(Mat m) { int i = int(m.texScale) - ${CODE}; if (i < 0) return vec3(0.0); return (vLamps >> i & 1) == 1 ? lampGlow(m.c, NITS[i]) : vec3(0.0); }
#define LAMP_GLOW(m) carGlow(m)
${MODEL_MAIN}`;

// Points of light: lamps of the cars nearby and of the boats.  aLamp: place, and kind (0 head, 1 tail, 2 brake, 3 indicator, 4 warm lantern, 5 white one, 6 red, 7 green) + 8 * yaw in 1/256 of a turn
const POINT_VS = `${COMMON}${FOG_LAYERS}
in vec4 aLamp; uniform vec3 uOrigin; uniform vec2 uSize; flat out vec3 vC;
void main() {
  vec3 p = aLamp.xyz + uOrigin; float d = length(p), kind = mod(aLamp.w, 8.0), yaw = floor(aLamp.w / 8.0) * (2.0 * PI / 256.0); gl_Position = vVP * vec4(p * (1.0 - 0.25 / max(d, 1.0)), 1.0);
  float c = dot(vec2(sin(yaw), cos(yaw)), -p.xz / max(length(p.xz), 0.1)) * (kind < 0.5 ? 1.0 : -1.0); if (kind > 2.5) c = abs(c); if (kind > 3.5) c = 1.0;
  float cd = kind < 0.5 ? 420.0 * smoothstep(0.0, 0.3, c) + 4000.0 * pow(max(c, 0.0), 60.0) + 1200.0 * pow(max(c, 0.0), 8.0) : (kind < 1.5 ? 90.0 : kind < 2.5 ? 330.0 : kind < 3.5 ? 300.0 : kind < 4.5 ? 130.0 : kind < 5.5 ? 500.0 : 150.0) * smoothstep(0.0, 0.5, c);
  float size = clamp((kind < 0.5 ? 0.34 : 0.26) * uSize.y / d, max(kind < 0.5 ? 2.0 : 1.7, 0.003 * uSize.x), 22.0), area = sq(size / uSize.y * d) * 0.785; gl_PointSize = size;
  vC = (kind < 0.5 ? vec3(1.0, 0.93, 0.80) : kind < 2.5 ? vec3(1.0, 0.05, 0.02) : kind < 3.5 ? vec3(1.0, 0.42, 0.02) : kind < 4.5 ? vec3(1.0, 0.72, 0.40) : kind < 5.5 ? vec3(0.92, 0.96, 1.0) : kind < 6.5 ? vec3(1.0, 0.05, 0.03) : vec3(0.05, 1.0, 0.35)) * min(cd / area / 133000.0 * uMisc.z, kind < 0.5 ? 20.0 : 7.0) * uNight.x * airPass(p / d, d) * smoothstep(1.5, 7.0, d);
}`;
const POINT_FS = `${COMMON}
flat in vec3 vC; layout(location = 0) out vec4 o;
void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; o = vec4(vC * sq(max(0.0, 1.0 - dot(q, q))) * 1.3, 0.0); }`;

// Light of the lamps on the street, cheap: a flat piece of road before and behind the car with light added to it.  Only the nearest cars have real beams (render/lights.js).
// vRoad: metres to the left, metres before the middle of the car.  Needs FOG_LAYERS.
export const POOL_GLSL = `
const float LUX = 4.0 / 133000.0 / PI, ROAD = 0.11;                // light of 1 lux on a white surface, four times too bright like that of the street lamps (lamps.js); what asphalt sends back
vec2 poolCorner() { int i = gl_VertexID; bool far = i == 1 || i == 2 || i == 4; bool left = i == 2 || i == 4 || i == 5; return vec2(left ? 4.6 : -4.6, far ? 30.0 : -9.0); }
vec3 poolLight(float d, vec3 dir) { return vec3(LUX * ROAD * uMisc.z * uNight.x) * airPass(dir, d); }`;
export const POOL_FS = `${COMMON}
in vec2 vRoad; flat in vec3 vLight; layout(location = 0) out vec4 o;
void main() {
  float z = vRoad.y, f = z - 2.0, b = -2.0 - z, wide = 1.3 + 0.075 * max(f, 0.0);
  float white = smoothstep(0.5, 5.0, f) * exp(-max(f - 6.0, 0.0) / 9.0) * smoothstep(28.0, 20.0, f) * exp(-sq(vRoad.x / wide) * 0.8), red = smoothstep(-0.2, 0.5, b) * exp(-b / 2.0) * smoothstep(7.0, 4.0, b) * exp(-sq(vRoad.x / 1.5));
  o = vec4(vLight * (vec3(1.0, 0.92, 0.78) * 34.0 * white + vec3(1.0, 0.05, 0.02) * 9.0 * red), 0.0);
}`;
const POOL_VS = `${COMMON}${FOG_LAYERS}${POOL_GLSL}
in vec4 aCar; in vec2 aTilt; uniform vec3 uOrigin; out vec2 vRoad; flat out vec3 vLight;      // place on the road, yaw | rise for each metre forwards, share of the light
void main() {
  vec2 q = poolCorner(), z = vec2(sin(aCar.w), cos(aCar.w)); vec3 p = aCar.xyz + uOrigin; p.xz += z * q.y + vec2(z.y, -z.x) * q.x; p.y += q.y * aTilt.x + 0.05; float d = length(p);
  vRoad = q; vLight = poolLight(d, p / d) * aTilt.y; gl_Position = vVP * vec4(p * (1.0 - min(0.02 + 0.004 * d, 1.5) / max(d, 2.0)), 1.0);
}`;

// A colour as the shader wants it, like the tints of pipeline/pack_library.py: the root of half its light, three bytes in one number.
const root = (v) => { v /= 255; return Math.round(255 * Math.sqrt((v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4) / 2)); }, rgb = (hex) => root(hex >> 16 & 255) + 256 * root(hex >> 8 & 255) + 65536 * root(hex & 255);
// Colours of the cars on the road, with their share: mostly white, grey, black and silver.
const PAINTS = [[0xe8e8e6, 20], [0x8e9194, 17], [0x2a2b2d, 17], [0xb9bcbe, 13], [0x55585c, 10], [0x27406b, 7], [0x8c1f22, 6], [0x5c7fa3, 3], [0x3f5240, 2], [0xb5a88e, 2], [0x6b3f2a, 1], [0xc8641e, 1], [0xc9b12c, 1]];
export function paint(random) { let r = random() * PAINTS.reduce((s, p) => s + p[1], 0); for (const [c, w] of PAINTS) if ((r -= w) <= 0) return rgb(c); return rgb(PAINTS[0][0]); }
export const TAXI = rgb(0xe9b400);                                 // the yellow that all taxis of Budapest must have since 2013

export class CarDrawing {
  constructor(g) { this.g = g; this.lists = null; this.points = 0; }

  init() {
    const { gpu } = this.g, gl = gpu.gl, multi = this.multi = gpu.ext.multi ?? null, attribs = { aPos: 0, aOct: 1, aUv: 2, aMat: 3 };
    this.prog = { full: gpu.program('cars', VS(multi), FS, { attribs, defines: { MOVING: 1 } }), depth: gpu.program('carsDepth', VS(multi), 'void main() {}', { attribs, defines: { DEPTH_ONLY: 1 } }), point: gpu.program('carLamps', POINT_VS, POINT_FS, { attribs: { aLamp: 0 } }), pool: gpu.program('carPools', POOL_VS, POOL_FS, { attribs: { aCar: 0, aTilt: 1 } }) };
    this.rows = HEAD + Math.ceil(MOST * TEXELS / WIDTH); this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: this.rows, filter: gl.NEAREST, bytes: 16 }); this.data = new Float32Array(WIDTH * this.rows * 4);
    this.lamps = new Float32Array(MOST * 9 * 4); this.lampBuffer = gpu.buffer(this.lamps.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); this.lampVao = gpu.vao([{ loc: 0, size: 4, type: gl.FLOAT, buffer: this.lampBuffer }]);
    this.pools = new Float32Array(MOST * POOL); this.poolBuffer = gpu.buffer(this.pools.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); const part = { type: gl.FLOAT, stride: POOL * 4, divisor: 1, buffer: this.poolBuffer }; this.poolVao = gpu.vao([{ loc: 0, size: 4, ...part }, { loc: 1, size: 2, offset: 16, ...part }]);
  }

  // cars: the table of traffic.bin; the models are those of the parked cars
  kindsOf(cars) {
    const { props, models } = this.g;
    this.kinds = cars.map((c) => {
      const lib = props.kinds[props.byName.get(c.name)]; if (!lib || !lib.levels[0][1]) throw new Error(`No model of ${c.name} in props/library.bin`);
      const bits = Object.keys(LAMP), palette = lib.palette.map((m) => { const i = bits.indexOf(m.name); return { ...m, texScale: m.kind === 3 ? (i < 0 ? 0 : CODE + i) : m.texScale, tint: m.tint }; });
      let wheels = 0; lib.palette.forEach((m, i) => { if (WHEEL.includes(m.name)) wheels |= 1 << i; });
      return { ...c, lib, row: models.addPalette(palette), wheels };
    });
  }
  // The cyclist has a file of his own; he comes last among the kinds.
  async cyclist(k) {
    const { models } = this.g, m = await models.load('vehicles/cyclist'), { palette, info } = m.meta, r = info.rider, at = ([y, z]) => [z, -y]; if (LIMBS.some((n, i) => palette[i].name !== n)) throw new Error('vehicles/cyclist: the legs must be the first materials');
    this.rider = new Float32Array([...at(r.hip), ...at(r.hub), r.crank, r.thigh, r.shin, r.angle * Math.PI / 180, ...at(r.ankle), 0, 0]); const bits = Object.keys(LAMP);
    let wheels = 0; palette.forEach((p, i) => { if (WHEEL.includes(p.name)) wheels |= 1 << i; });
    this.kinds.push({ ...k, lib: { near: [26, 70], unit: m.unit, levels: m.levels.map((l) => [l.count, l]) }, row: models.addPalette(palette.map((p) => ({ ...p, texScale: p.kind === 3 ? CODE + bits.indexOf(p.name) : p.texScale }))), wheels });
  }

  // Fills the texture for this frame.  cars: from traffic_sim.js, with c.dist, c.seen (in the picture), c.lamps, c.now and c.was: { p, q }, c.tint, c.sky
  fill(cars) {
    const { kinds, data: D } = this, K = kinds.length, near = this.g.renderer.q.near / 170, B = this.sorted ??= Array.from({ length: K * 6 }, () => []), origin = this.origin = this.g.cam.pos.map((v) => Math.round(v / 64) * 64);
    for (const b of B) b.length = 0; const list = cars.length > MOST ? cars.slice().sort((a, b) => a.dist - b.dist).slice(0, MOST) : cars;
    for (const c of list) { const s = kinds[c.kind].lib.near, l = c.dist < s[0] * near * 1.2 ? 0 : c.dist < s[1] * near * 1.3 ? 1 : 2; B[(c.kind * 3 + l) * 2 + (c.seen ? 0 : 1)].push(c); }
    let n = 0; const start = [], base = HEAD * WIDTH * 4;
    for (let b = 0; b < B.length; b++) {
      start.push(n);
      for (const c of B[b]) {
        const o = base + n++ * TEXELS * 4, { now, was } = c;
        D[o] = now.p[0] - origin[0]; D[o + 1] = now.p[1] - origin[1]; D[o + 2] = now.p[2] - origin[2]; D[o + 3] = c.spin; for (let i = 0; i < 4; i++) { D[o + 4 + i] = now.q[i]; D[o + 12 + i] = was.q[i]; }
        D[o + 8] = was.p[0] - origin[0]; D[o + 9] = was.p[1] - origin[1]; D[o + 10] = was.p[2] - origin[2]; D[o + 11] = c.steer;
        D[o + 16] = c.tint; D[o + 17] = c.lamps + 256 * c.sky; D[o + 18] = c.dive; D[o + 19] = (c.id % 97) / 97;
      }
    }
    this.table = [];
    const put = (k, level, first, count) => { const t = kinds[k], l = t.lib.levels[level], i = this.table.length; if (!count || !l[1]) return; const own = l[1].vao ? l[1] : null; D.set([first, t.row, t.lib.unit, t.wheels], i * 4); D.set([t.track, t.front, -t.rear, t.r], (WIDTH + i) * 4); this.table.push(own ? [own.count, 0, count, own] : [l[1], l[0] * 4, count]); };
    const draws = (rule) => { const from = this.table.length; for (let k = 0; k < K; k++) for (let l = 0; l < 3; l++) { const b = (k * 3 + l) * 2, level = rule(l); if (level === 0 || level > 0) put(k, level, start[b], B[b].length + (rule === main ? 0 : B[b + 1].length)); } return [from, this.table.length - from]; };
    const main = (l) => l; this.lists = { main: draws(main), shadow: [draws((l) => (l < 2 ? 1 : -1)), draws((l) => Math.max(l, 1)), draws(() => 2)] }; if (this.table.length > WIDTH) throw new Error('traffic: too many draws');
    this.count = n; const gl = this.g.gpu.gl, rows = HEAD + Math.ceil(n * TEXELS / WIDTH); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, rows, gl.RGBA, gl.FLOAT, D.subarray(0, rows * WIDTH * 4));
  }

  draw(view) {
    const { gpu, models, props } = this.g, gl = gpu.gl, shadow = view.kind === 'shadow', list = view.kind === 'probe' ? null : shadow ? this.lists?.shadow[view.cascade] : this.lists?.main; if (!list || !list[1]) return;
    const u = gpu.use(shadow ? this.prog.depth : this.prog.full), [first, n] = list, rows = this.table.slice(first, first + n), o = this.origin, v = view.origin, was = this.before ?? v;
    if (!shadow) { gpu.bind(UNITS.palette, models.palette); gl.uniform1i(u.tPalette, UNITS.palette); gl.uniform3f(u.uOriginB, o[0] - v[0], o[1] - v[1], o[2] - v[2]); }
    gpu.bind(UNITS.inst, this.tex); gl.uniform1i(u.tInst, UNITS.inst); gl.uniform3f(u.uOrigin, o[0] - v[0], o[1] - v[1], o[2] - v[2]); gl.bindVertexArray(props.vao);
    let m = rows.length; while (m && rows[m - 1][3]) m--;            // the kinds with a file of their own come last
    if (this.multi && m) { gl.uniform1i(u.uDraw, first); const R = rows.slice(0, m); this.multi.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, R.map((r) => r[0]), 0, gl.UNSIGNED_INT, R.map((r) => r[1]), 0, R.map((r) => r[2]), 0, m); gpu.stats.draws++; }
    if (m < rows.length) gl.uniform4fv(u.uRider, this.rider);
    for (let i = this.multi ? m : 0; i < rows.length; i++) { const r = rows[i]; if (r[3]) gl.bindVertexArray(r[3].vao); gl.uniform1i(u.uDraw, first + i); gl.drawElementsInstanced(gl.TRIANGLES, r[0], r[3]?.type ?? gl.UNSIGNED_INT, r[1], r[2]); gpu.stats.draws++; }
    gpu.stats.tris += rows.reduce((s, r) => s + r[0] * r[2] / 3, 0); gl.bindVertexArray(null);
  }

  // The light on the street before those cars that have no beam of their own (c.beam).
  drawPools(g, view, cars) {
    const L = this.pools, o = this.origin; let n = 0; if (!o) return;
    for (const c of cars) { if (!c.seen || c.beam || c.K.bike || n >= MOST) continue; const p = c.now.p; L[n * POOL] = p[0] - o[0]; L[n * POOL + 1] = p[1] - o[1]; L[n * POOL + 2] = p[2] - o[2]; L[n * POOL + 3] = c.yaw; L[n * POOL + 4] = Math.tan(c.pitch); L[n * POOL + 5] = 1; n++; }
    if (!n) return; const { gpu } = g, gl = gpu.gl, u = gpu.use(this.prog.pool); gl.bindBuffer(gl.ARRAY_BUFFER, this.poolBuffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, L, 0, n * POOL);
    gl.uniform3f(u.uOrigin, o[0] - view.origin[0], o[1] - view.origin[1], o[2] - view.origin[2]); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.poolVao); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n); gpu.stats.draws++; gpu.stats.tris += n * 2; gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  // The lamps as points of light, at night.
  drawLamps(g, view, cars, boats) {
    const L = this.lamps, o = this.origin; let n = 0; if (!o) return;
    boats.lanterns((x, y, z, kind) => { if (n < L.length / 4) { L[n * 4] = x - o[0]; L[n * 4 + 1] = y - o[1]; L[n * 4 + 2] = z - o[2]; L[n * 4 + 3] = kind; n++; } });
    for (const c of cars) {
      if (!c.seen || n > L.length / 4 - 6) continue; const K = this.kinds[c.kind], yaw = 8 * (Math.round(c.yaw / (2 * Math.PI) * 256) & 255), up = c.now.p[1] - o[1], x = c.now.p[0] - o[0], z = c.now.p[2] - o[2], tilt = Math.tan(c.pitch);
      const put = (l, side, kind) => { L[n * 4] = x + c.ux * l[2] + c.uz * l[0] * side; L[n * 4 + 1] = up + l[1] + tilt * l[2]; L[n * 4 + 2] = z + c.uz * l[2] - c.ux * l[0] * side; L[n * 4 + 3] = kind + yaw; n++; };
      if (c.lamps & LAMP.head) { put(K.head, 1, 0); put(K.head, -1, 0); } if (c.lamps & LAMP.tail) { const k = c.lamps & LAMP.brake ? 2 : 1; put(K.tail, 1, k); put(K.tail, -1, k); }
      if (c.lamps & LAMP.indicator_left) put(K.tail, 1.05, 3); if (c.lamps & LAMP.indicator_right) put(K.tail, -1.05, 3);
    }
    if (!n) return; const { gpu } = g, gl = gpu.gl, u = gpu.use(this.prog.point), r = g.renderer; gl.bindBuffer(gl.ARRAY_BUFFER, this.lampBuffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, L, 0, n * 4);
    gl.uniform3f(u.uOrigin, o[0] - view.origin[0], o[1] - view.origin[1], o[2] - view.origin[2]); gl.uniform2f(u.uSize, r.h, r.h / (2 * Math.tan(g.cam.fov / 2))); gl.bindVertexArray(this.lampVao); gl.drawArrays(gl.POINTS, 0, n); gpu.stats.draws++; gl.bindVertexArray(null);
  }
}
