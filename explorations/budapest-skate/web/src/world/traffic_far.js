// The traffic beyond the cars of traffic_sim.js: main streets as long ways, on which cars flow without end.  Nobody thinks here: the place of a car is a function of the time,
// worked out by the graphics chip.  By day small boxes up to 1.5 km away, at night points of light, white where they come and red where they go, up to 7 km away.
//
// Texture of the ways: a corner every STEP metres: x, y, z, and by how much of the full traffic there is (0..1) + 2 * lanes of this direction.  A way is cut into parts of PART steps; a part
// has room for CARS cars, SPACE metres from each other and moved by chance.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { FOG_LAYERS } from '../render/sky.js';
import { POOL_GLSL, POOL_FS } from './traffic_draw.js';
import { PER_LANE } from './traffic_crowd.js';
import { hyp } from '../core/math.js';

const STEP = 16, PART = 30, SPACE = 12, CARS = PART * STEP / SPACE, COPIES = CARS + 1, WIDTH = 1024;       // one copy more: the car that is just coming in from the part before
const DAY = 1500, NIGHT = 7000, FADE = 40;                         // metres
const SPEEDS = [9, 11.5, 17];                                      // m/s, by class of the way: city, wide roads, motorways
const FLOATS = 4, SLICE = 1.2;                                     // of a part in the list; milliseconds of one frame for making the ways
const LIT = 2600;                                                  // metres up to which the lamps light the street

const PLACE = `
uniform highp sampler2D tWay; uniform vec3 uOrigin; uniform vec4 uFlow[${SPEEDS.length}]; uniform vec4 uRule;         // metres moved since the start, in whole spaces and the rest, both now and in the last frame; busy, near, far, 1 / fade
in vec4 aPart;                                                     // first corner, places before this part, class of speed, metres from here to the end of the way
vec4 W(int i) { return texelFetch(tWay, ivec2(i % ${WIDTH}, i / ${WIDTH}), 0); }
struct Car { vec3 p, was, dir; float chance, d; bool there; };
Car car() {
  Car c; int j = gl_InstanceID % ${COPIES} - 1, k = int(aPart.x); vec4 f = uFlow[int(aPart.z)]; float n = aPart.y + float(j) - f.x; vec2 id = vec2(mod(n, 4096.0), mod(floor(n / 4096.0), 64.0) + aPart.z * 70.0);
  float s = (float(j) + 0.3 + 0.4 * hash12(id + 0.5)) * ${SPACE}.0 + f.y;
  c.chance = hash12(id.yx + 3.7); float u = max(s, 0.0) / ${STEP}.0; int i = int(u); vec4 a = W(k + i), b = W(k + i + 1); vec3 along = b.xyz - a.xyz; c.dir = normalize(along + vec3(1e-5, 0, 0));
  float lanes = floor(a.w * 0.5), lane = mod(id.x + floor(hash12(vec2(floor(id.x / lanes), id.y)) * lanes), max(lanes, 1.0)) * 3.1; c.p = mix(a.xyz, b.xyz, fract(u)) + vec3(c.dir.z, 0.0, -c.dir.x) * lane + uOrigin; c.was = c.p - c.dir * f.z; c.d = length(c.p);
  c.there = s >= 0.0 && s < aPart.w && hash12(id + 5.3) < (a.w - 2.0 * lanes) * uRule.x && c.d > uRule.y && c.d < uRule.z && a.w > 0.0 && b.w > 0.0; return c;
}`;

const BOX_VS = `${COMMON}${PLACE}
in vec4 aCorner; in vec3 aNormal; out vec3 vN; flat out vec3 vColor; out float vGlass; out vec4 vNow, vWas;
void main() {
  Car c = car(); if (!c.there) { gl_Position = vec4(0, 0, -2, 1); vNow = vWas = vec4(1); return; }
  vec3 z = c.dir, x = normalize(vec3(z.z, 0.0, -z.x)), y = cross(z, x); float big = c.chance > 0.88 ? 1.25 : 1.0; vec3 v = x * aCorner.x + y * aCorner.y * big + z * aCorner.z * (0.9 + 0.2 * c.chance);
  gl_Position = vVP * vec4(c.p + v, 1.0); vNow = uVPNow * vec4(c.p + v, 1.0); vWas = uVPPrev * vec4(c.was + v, 1.0); vN = x * aNormal.x + y * aNormal.y + z * aNormal.z; vGlass = aCorner.w;
  float k = fract(c.chance * 7.31); vColor = k < 0.24 ? vec3(0.78) : k < 0.44 ? vec3(0.27, 0.28, 0.30) : k < 0.62 ? vec3(0.025) : k < 0.76 ? vec3(0.48, 0.50, 0.52) : k < 0.86 ? vec3(0.09, 0.10, 0.11) : k < 0.92 ? vec3(0.03, 0.06, 0.16) : k < 0.95 ? vec3(0.80, 0.46, 0.0) : vec3(0.26, 0.015, 0.018);
}`;
const BOX_FS = `${COMMON}${GBUFFER_OUT}
in vec3 vN; flat in vec3 vColor; in float vGlass; in vec4 vNow, vWas; layout(location = 4) out vec2 g4;
void main() { Surface s = surface(); bool glass = vGlass > 0.02 && vGlass < 0.98; s.normal = normalize(vN); s.albedo = glass ? vec3(0.03, 0.035, 0.04) : vColor; s.rough = glass ? 0.12 : 0.3; s.sky = 0.8; s.moving = 1.0; g4 = (vNow.xy / vNow.w - vWas.xy / vWas.w) * 0.5; writeSurface(s); }`;

const POINT_VS = `${COMMON}${FOG_LAYERS}${PLACE}
uniform vec2 uSize; flat out vec3 vC;
void main() {
  Car c = car(); if (!c.there) { gl_Position = vec4(0, 0, -2, 1); gl_PointSize = 1.0; vC = vec3(0); return; }
  float a = dot(c.dir.xz, -normalize(c.p.xz)), d = c.d, cd = a > 0.0 ? 700.0 + 5000.0 * pow(a, 40.0) + 1800.0 * pow(a, 6.0) : 150.0 * smoothstep(0.0, -0.4, a) + (c.chance > 0.75 ? 260.0 : 0.0);     // two lamps in one point
  vec3 p = c.p + vec3(0, 0.7, 0) + c.dir * (a > 0.0 ? 2.1 : -2.1); gl_Position = vVP * vec4(p * (1.0 - 1.5 / d), 1.0); float size = clamp(1.3 * uSize.y / d, max(a > 0.0 ? 2.2 : 1.8, 0.0036 * uSize.x), 9.0), area = sq(size / uSize.y * d) * 0.785; gl_PointSize = size;
  vC = (a > 0.0 ? vec3(1.0, 0.92, 0.78) : vec3(1.0, 0.06, 0.02)) * min(cd * 6.0 / area / 133000.0 * uMisc.z, 24.0) * uNight.x * airPass(p / d, d);
}`;
const POINT_FS = `${COMMON}
flat in vec3 vC; layout(location = 0) out vec4 o;
void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; o = vec4(vC * sq(max(0.0, 1.0 - dot(q, q))) * 1.3, 0.0); }`;

const POOL_VS = `${COMMON}${FOG_LAYERS}${PLACE}${POOL_GLSL}
out vec2 vRoad; flat out vec3 vLight;
void main() {
  Car c = car(); if (!c.there || c.d > ${LIT}.0) { gl_Position = vec4(0, 0, -2, 1); vRoad = vec2(0); vLight = vec3(0); return; }
  vec2 q = poolCorner(); vec3 p = c.p + c.dir * q.y + normalize(vec3(c.dir.z, 0.0, -c.dir.x)) * q.x + vec3(0, 0.1, 0); float d = length(p);
  vRoad = q; vLight = poolLight(d, p / d) * smoothstep(${LIT}.0, ${LIT}.0 * 0.7, d); gl_Position = vVP * vec4(p * (1.0 - min(0.004 * d, 4.0) / d), 1.0);
}`;

// A car of two boxes: 20 triangles.  w of a corner: height of the glass, 0 for the body, 1 on the roof.
function box() {
  const v = [], i = [], face = (P, n, w) => { const k = v.length / 7; P.forEach((p, j) => v.push(...p, w[j], ...n)); i.push(k, k + 1, k + 2, k, k + 2, k + 3); };
  const X = 0.88, F = 2.15, B = -2.15, H = 0.86, L = 0.2, x = 0.66, f = 0.62, b = -1.55, r = 1.45, F2 = 1.35, B2 = -2.0;
  face([[-X, L, F], [X, L, F], [X, H - 0.12, F], [-X, H - 0.12, F]], [0, 0.2, 1], [0, 0, 0, 0]); face([[X, L, B], [-X, L, B], [-X, H, B], [X, H, B]], [0, 0.1, -1], [0, 0, 0, 0]);
  face([[X, L, F], [X, L, B], [X, H, B], [X, H - 0.06, F]], [1, 0.1, 0], [0, 0, 0, 0]); face([[-X, L, B], [-X, L, F], [-X, H - 0.06, F], [-X, H, B]], [-1, 0.1, 0], [0, 0, 0, 0]);
  face([[-X, H - 0.12, F], [X, H - 0.12, F], [X, H, F2], [-X, H, F2]], [0, 1, 0.12], [0, 0, 0, 0]); face([[-x, r, f], [x, r, f], [x, r, b], [-x, r, b]], [0, 1, 0], [1, 1, 1, 1]);
  face([[-X, H, F2], [X, H, F2], [x, r, f], [-x, r, f]], [0, 0.75, 0.65], [0.03, 0.03, 0.97, 0.97]); face([[X, H, B2], [-X, H, B2], [-x, r, b], [x, r, b]], [0, 0.55, -0.8], [0.03, 0.03, 0.97, 0.97]);
  face([[X, H, F2], [X, H, B2], [x, r, b], [x, r, f]], [0.93, 0.36, 0], [0.03, 0.03, 0.97, 0.97]); face([[-X, H, B2], [-X, H, F2], [-x, r, f], [-x, r, b]], [-0.93, 0.36, 0], [0.03, 0.03, 0.97, 0.97]);
  return { v: new Float32Array(v), i: new Uint16Array(i) };
}

export class FarTraffic {
  constructor(g) { this.g = g; this.parts = null; this.moved = SPEEDS.map(() => 0); this.now = 0; }

  init() {
    const { gpu } = this.g, gl = gpu.gl; this.prog = { box: gpu.program('farCars', BOX_VS, BOX_FS, { attribs: { aPart: 0, aCorner: 1, aNormal: 2 } }), point: gpu.program('farCarLamps', POINT_VS, POINT_FS, { attribs: { aPart: 0 } }), pool: gpu.program('farCarPools', POOL_VS, POOL_FS, { attribs: { aPart: 0 } }) };
    const { v, i } = box(), vb = gpu.buffer(v), ib = gpu.buffer(i, gl.ELEMENT_ARRAY_BUFFER); this.most = 4096; this.list = new Float32Array(this.most * FLOATS); this.buffer = gpu.buffer(this.list.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    const part = { loc: 0, size: 4, type: gl.FLOAT, divisor: COPIES, buffer: this.buffer }; this.indices = i.length;
    this.vao = { box: gpu.vao([part, { loc: 1, size: 4, type: gl.FLOAT, stride: 28, buffer: vb }, { loc: 2, size: 3, type: gl.FLOAT, stride: 28, offset: 16, buffer: vb }], ib), point: gpu.vao([part]) };
  }

  // Corners of all ways, a slice in every frame.
  *make(net, { routes }, rt) {
    const out = [], parts = [], P = [0, 0, 0, 0];
    for (let r = 0; r + 1 < routes.length; r++) {
      let rest = 0, k = 0, fast = 0, x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; const first = out.length / 4, close = () => { x0 = z0 = 1e9; x1 = z1 = -1e9; };
      const add = (x, y, z, w) => { out.push(x, y, z, w); x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); if (++k % PART === 1 && k > 1) { parts.push({ first: first + k - 1 - PART, n: 0, x: (x0 + x1) / 2, y, z: (z0 + z1) / 2, r: hyp(x1 - x0, z1 - z0) / 2 + 8, left: PART * STEP, fast }); close(); x0 = x1 = x; z0 = z1 = z; } };
      for (let i = routes[r]; i < routes[r + 1]; i++) {
        const b = rt[i] >> 1, d = rt[i] & 1, lane = net.lane(b, d, 0), rank = net.rank(b), n = net.lanes(b, d), w = Math.min(0.999, PER_LANE[rank] * n * SPACE / 1000) + 2 * n, L = net.len[b], a = net.bk[b * 10 + 7 + d] * 0.2; fast = lane.limit > 21 ? 2 : lane.limit > 16 ? 1 : 0;
        let s = rest; for (; s < L; s += STEP) { net.at(lane, Math.min(Math.max(s - a, 0), lane.len), P); add(P[0], P[1], P[2], w); } rest = s - L; if (i % 8 === 0) yield;
      }
      const left = (k - 1) % PART; if (left > 0) { const [x, y, z] = out.slice(-4); parts.push({ first: first + k - 1 - left, x: (x0 + x1) / 2, y, z: (z0 + z1) / 2, r: hyp(x1 - x0, z1 - z0) / 2 + 8, left: left * STEP, fast }); while (k % PART !== 1) { out.push(x, y, z, 0); k++; } }
    }
    parts.forEach((p, i) => { p.n = i * CARS; }); return { out, parts };
  }
  start(net, meta, rt) { this.work = this.make(net, meta, Uint32Array.from(rt, (v) => v)); }
  finish({ out, parts }) {
    const { gpu } = this.g, gl = gpu.gl, h = Math.ceil(out.length / 4 / WIDTH), a = new Float32Array(WIDTH * h * 4); a.set(out); this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h, filter: gl.NEAREST, bytes: 16 });
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, h, gl.RGBA, gl.FLOAT, a); this.parts = parts; this.near = parts;
    if (parts.length > this.most) throw new Error(`traffic: ${parts.length} parts of ways`);
  }

  update(dt, busy, all) {                                          // all: finish now, for the tools
    if (this.work) { const t = performance.now(); let r; do r = this.work.next(); while (!r.done && (all || performance.now() - t < SLICE)); if (r.done) { this.work = null; this.finish(r.value); } return; }
    this.busy = busy; this.dt = dt; this.moved = this.moved.map((m, i) => m + SPEEDS[i] * dt);
  }

  draw(view, points) {
    if (!this.parts || !(this.busy > 0)) return; const g = this.g, { gpu } = g, gl = gpu.gl, o = view.origin, far = points ? NIGHT * Math.min(1, g.renderer.q.near / 170) : DAY * Math.min(1.2, g.renderer.q.near / 170), near = this.nearest, D = this.list; let n = 0;
    for (const p of this.parts) {
      const x = p.x - o[0], y = p.y - o[1], z = p.z - o[2], d = hyp(x, z); if (d > far + p.r || d + p.r < near) continue; let out = false; for (const q of view.planes) if (q[0] * x + q[1] * y + q[2] * z + q[3] < -p.r - 20) { out = true; break; }
      if (out) continue; D[n * 4] = p.first; D[n * 4 + 1] = p.n; D[n * 4 + 2] = p.fast; D[n * 4 + 3] = p.left; n++;
    }
    if (!n) return; gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D, 0, n * FLOATS);
    const begin = (prog) => {
      const u = gpu.use(prog); gpu.bind(0, this.tex); gl.uniform1i(u.tWay, 0); gl.uniform3f(u.uOrigin, -o[0], -o[1], -o[2]); gl.uniform4f(u.uRule, this.busy, near, far, 1 / FADE);
      gl.uniform4fv(u.uFlow ?? u['uFlow[0]'], this.moved.flatMap((m, i) => [Math.floor(m / SPACE), m % SPACE, SPEEDS[i] * this.dt, 0])); return u;
    };
    if (points) {
      const r = g.renderer; begin(this.prog.pool); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.vao.point); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n * COPIES); gl.enable(gl.CULL_FACE);
      const u = begin(this.prog.point); gl.uniform2f(u.uSize, r.h, r.h / (2 * Math.tan(g.cam.fov / 2))); gl.drawArraysInstanced(gl.POINTS, 0, 1, n * COPIES); gpu.stats.draws += 2;
    } else { begin(this.prog.box); gl.bindVertexArray(this.vao.box); gpu.elements(this.indices, gl.UNSIGNED_SHORT, 0, n * COPIES); }
    gl.bindVertexArray(null); this.shown = n;
  }
}
