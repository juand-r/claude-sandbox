// Everything around the Meszelo that is wet or drawn: drops, thrown whitewash, the wave, puddles, and the marks above his hat that a
// draughtsman would add (surprise, steam, giddiness, notes).  Three draws: dabs, wave, puddles.
import { clamp, lerp, rng, smooth } from '../core/math.js';
import { COMMON } from '../core/glsl.js';
import { DRAW, STATE } from './enemy_shaders.js';
import { MATERIAL } from './enemy_mesh.js';
import { SWEEP, FLOOD, WAVE } from './enemy_brain.js';

const TAU = 2 * Math.PI, G = 13;                                   // drops fall as fast as things do in this game, m/s2
export const DABS = 420, DAB_FLOATS = 16;
export const ACROSS = 57, PROFILE = 10, WAVE_FLOATS = 11;          // points of the wave across the street and along the way it runs
const GROUND_EVERY = 8;                                            // the height of the street is asked for every eighth of them
// The wave cut along its way: metres in front of the crest, share of its height.  A short back, a crest that leans over, a hollow face.
const BREAKER = [[-2.0, 0], [-1.3, 0.10], [-0.78, 0.38], [-0.36, 0.78], [-0.02, 1.0], [0.27, 0.98], [0.46, 0.80], [0.30, 0.58], [0.20, 0.28], [0.36, -0.04]], LIP = 0.665;
const TONGUE = 1.35;                                               // metres from one tongue of foam to the next
const RINGS = 7, SPOKES = 56, PUDDLES = 4, FIT = 3;                 // FIT: so many rings of a disc are laid on the ground in one frame, each asks for its height 28 times
const NEAR = [2, 6];                                               // drops that fly this close to the camera are left away or drawn smaller, metres
const KIND = { blob: 0, ink: 1, puff: 2 };                         // round with an outline; a stroke of ink; a white cloud

// ---- dabs: round bars that turn to the viewer; a drop is a very short one ----
const DAB_VS = `${COMMON}${STATE}
in vec4 aA, aB, aWas, aLook;                                       // one end and its radius, the other end; first end in the last frame, colour (0 lime, 1..5); kind, width of the line, a number of its own, -
out vec2 vAt; flat out vec4 vDab; flat out vec4 vLook; out vec3 vX, vY, vTo;
void main() {
  vec3 mid = (aA.xyz + aB.xyz) * 0.5, to = toEye(mid), axis = aB.xyz - aA.xyz, y = cross(axis, to); float l = length(y); y = l > 1e-4 ? y / l : normalize(cross(vec3(0.31, 0.9, 0.2), to)); vec3 x = cross(to, y);
  float half_ = 0.5 * abs(dot(axis, x)), line = (uLine.x + uLine.y * length(mid)) * aLook.y, r = max(aA.w, aB.w) + line * 1.5; vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0;
  vAt = vec2(c.x * (half_ + r), c.y * r); vec3 p = mid + x * vAt.x + y * vAt.y; if (dot(axis, x) < 0.0) vAt.x = -vAt.x;
  vDab = vec4(half_, aA.w, aB.w, line); vLook = vec4(aLook.x, aWas.w, aLook.zw); vX = x; vY = y; vTo = to;
  gl_Position = vVP * vec4(p, 1.0); motion(p, p + aWas.xyz - aA.xyz); vInk = 0.0;
}`;
const DAB_FS = `${DRAW}
in vec2 vAt; flat in vec4 vDab; flat in vec4 vLook; in vec3 vX, vY, vTo;
void main() {
  float h = clamp((vAt.x + vDab.x) / max(2.0 * vDab.x, 1e-4), 0.0, 1.0), r = mix(vDab.y, vDab.z, h); vec2 q = vAt - vec2(mix(-vDab.x, vDab.x, h), 0.0); int kind = int(vLook.x), colour = int(vLook.y);
  if (kind == ${KIND.puff}) r *= 1.0 + 0.10 * sin(atan(q.y, q.x) * 5.0 + vLook.z * 40.0);
  float d = length(q) - r; if (d > vDab.w) discard;
  if (kind == ${KIND.ink}) { if (d > 0.0) discard; figure(INK, 0.5, vec3(0.0)); return; }
  if (d > 0.0) { figure(INK, 0.5, vec3(0.0)); return; }
  vec2 s = q / max(r, 1e-4); vec3 n = vX * s.x + vY * s.y + vTo * sqrt(max(0.0, 1.0 - dot(s, s))); float t = tone(n);
  vec3 c = colour == 0 ? paint(${MATERIAL.lime}, t, 0.34, 0.66) : wash(COLOUR[(colour - 1) * 3], COLOUR[(colour - 1) * 3 + 1], COLOUR[(colour - 1) * 3 + 2], t, 0.36, 0.86);
  figure(c, 0.9, vec3(0.0));
}`;

// ---- the wave ----
const WAVE_VS = `${COMMON}${STATE}
in vec3 aPos, aNormal, aWas; in vec2 aUv; uniform float uHull;
out vec3 vN; out vec2 vUv;
void main() {
  vec3 n = normalize(aNormal), off = uHull > 0.0 ? n * (uLine.x + uLine.y * length(aPos)) * 2.2 : vec3(0.0), p = aPos + off;
  gl_Position = vVP * vec4(p, 1.0); motion(p, aWas + off); vInk = uHull; vN = n; vUv = aUv;
}`;
const WAVE_FS = `${DRAW}
in vec3 vN; in vec2 vUv; uniform vec4 uWave;                       // -, time, -, -; vUv: metres across the street, 0 back foot .. 1 front foot
void main() {
  if (vInk > 0.5) { figure(INK, 0.5, vec3(0.0)); return; }
  float x = vUv.x, v = vUv.y, t = tone(normalize(vN)) + 0.05 * sin(x * 1.7 + v * 5.0), run = uWave.y;
  // foam on top, white, with an edge of tongues that hang over the hollow face; the face is a wash of blue with strokes that run up into the foam
  float k = x / ${TONGUE.toFixed(2)}, i = floor(k), own = hash11(i + 7.0), arch = sqrt(max(0.0, 1.0 - pow(abs(fract(k) * 2.0 - 1.0), 2.4))), lip = ${LIP.toFixed(3)} + (0.03 + 0.10 * own) * arch + 0.012 * sin(run * 9.0 + i * 2.0), w = max(0.010, fwidth(v) * 1.1), side = 0.02 + fwidth(k) * 1.2, back = 0.30 + 0.05 * sin(k * 5.0 + own * 6.0);
  bool foam = v < lip && v > back;
  if (v < back) {                                                  // behind the crest: pale water, and streaks of foam that grow thin towards the back foot
    float r = x / ${(TONGUE * 0.6).toFixed(2)} + 0.20 * sin(v * 15.0 + x * 1.3), streak = hash11(floor(r) + 31.0), q = 1.0 - abs(fract(r) * 2.0 - 1.0) - mix(1.05, 0.12, smoothstep(0.14 * streak, back, v)), aq = max(fwidth(q), 1e-4);
    vec3 b = q > 0.0 ? paint(${MATERIAL.lime}, t + 0.12, 0.30, 0.52) : wash(vec3(0.10, 0.16, 0.28), vec3(0.26, 0.36, 0.50), vec3(0.50, 0.59, 0.69), t, 0.34, 0.80);
    figure(mix(b, INK, 1.0 - smoothstep(0.6, 1.6, abs(q) / aq)), 0.9, vec3(0.0)); return;
  }
  vec3 c = foam ? paint(${MATERIAL.lime}, t + 0.22, 0.30, 0.52) : wash(vec3(0.045, 0.075, 0.15), vec3(0.16, 0.25, 0.40), vec3(0.42, 0.52, 0.64), t, 0.30, 0.80);
  float a = foam ? k * 2.0 + 0.6 * sin(v * 16.0 + own * 6.0) : x * 1.9 + 0.5 * sin(v * 9.0 + floor(x * 1.9) * 2.0 + run * 4.0), h = hash11(floor(a) + 5.0), aa = fwidth(a), line = 1.0 - smoothstep(0.05, 0.05 + aa, abs(fract(a) - 0.5)), fine = 1.0 - smoothstep(0.25, 0.7, aa);
  float from = foam ? 0.40 + 0.12 * h : 0.0, to = foam ? from + 0.10 : 0.80 + 0.2 * h;
  c = mix(c, foam ? INK : vec3(0.80, 0.86, 0.92), line * step(from, v) * step(v, to) * step(0.35, h) * fine * (foam ? 0.55 : 0.7));
  if (abs(v - lip) < w || abs(fract(k) - 0.5) > 0.5 - side && v > lip - 0.07 && v < lip) c = INK;
  figure(c, 0.9, vec3(0.0));
}`;

// ---- puddles: whitewash on the ground, the dashed ring that warns of something ----
const PUDDLE_VS = `${COMMON}${STATE}
in vec4 aSpot;                                                     // place relative to the middle, share of the full radius
uniform vec4 uSpot; out vec2 vAt; out float vFar;                  // middle relative to the camera, full radius
void main() { vec3 p = vec3(aSpot.x * uSpot.w, aSpot.y, aSpot.z * uSpot.w) + uSpot.xyz; float d = length(p); p.y += 0.02 + 0.0012 * d; vFar = d; gl_Position = vVP * vec4(p, 1.0); motion(p, p); vInk = 0.0; vAt = vec2(aSpot.x, aSpot.z) * uSpot.w; }`;
const PUDDLE_FS = `${DRAW}
in vec2 vAt; in float vFar; uniform vec4 uPuddle; uniform vec2 uLine; uniform int uKind;    // radius now, time, a number of its own, radius at the end; kind: 0 lime, 1 colours, 2 ring
void main() {
  float a = atan(vAt.y, vAt.x), r = length(vAt), own = uPuddle.z * 6.28, line = (uLine.x + uLine.y * vFar) * 2.2, R = uPuddle.x;
  if (uKind == 2) {                                                // dashes that turn slowly
    float n = floor(uPuddle.w * 1.6), dash = fract(a / 6.2831853 * n + uPuddle.y * 0.6), d = min(0.15 + line * 0.5 - abs(r - R), min(dash, 0.68 - dash) * R * 6.2831853 / n); if (d < 0.0) discard;
    figure(d < 0.035 + line * 0.35 ? INK : PAINT[${MATERIAL.lime * 3} + 2], 0.9, vec3(0.0)); return;      // whitewash with an edge of ink: seen on dark asphalt and on white paper
  }
  R *= 1.0 + 0.07 * sin(a * 3.0 + own) + 0.05 * sin(a * 5.0 - own * 2.0 + uPuddle.y * 0.4) + 0.025 * sin(a * 11.0 + own * 3.0); if (r > R) discard;
  if (r > R - line) { figure(INK, 0.5, vec3(0.0)); return; }
  float d = R - r, w = 0.12 + line, ripple = r * 1.4 - uPuddle.y * 1.6 + 0.4 * sin(a * 4.0 + own), k = hash12(vec2(floor(ripple), floor(a * 2.5 + own))), t = 0.62 + 0.16 * sin(r * 1.3 + a * 2.0 + own) + (d < w * 2.2 ? -0.35 : 0.0);
  vec3 c;
  if (uKind == 1) { float s = a / 6.2831853 * 5.0 + r * 0.55 - uPuddle.y * 0.5; int i = int(mod(floor(s), 5.0)); c = wash(COLOUR[i * 3], COLOUR[i * 3 + 1], COLOUR[i * 3 + 2], t, 0.42, 0.74); }
  else c = paint(${MATERIAL.lime}, t, 0.42, 0.66);
  float aa = fwidth(ripple); c = mix(c, uKind == 1 ? INK : PAINT[${MATERIAL.lime * 3}], (1.0 - smoothstep(0.05, 0.05 + aa, abs(fract(ripple) - 0.5))) * step(0.55, k) * 0.7 * (1.0 - smoothstep(0.2, 0.5, aa)));
  figure(c, 0.9, vec3(0.0));
}`;

export class Lime {
  constructor() { this.random = rng(29); this.drops = []; this.marks = []; this.time = 0; this.n = 0; this.data = new Float32Array(DABS * DAB_FLOATS); this.wave = null; this.wasWave = null; }
  clear() { this.drops.length = 0; this.marks.length = 0; this.n = 0; this.wasWave = null; }

  init(gpu) {
    const gl = gpu.gl, samplers = { tSkyVis: 2 }, float = (loc, size, stride, offset, buffer, divisor = 0) => ({ loc, size, type: gl.FLOAT, stride: stride * 4, offset: offset * 4, buffer, divisor });
    this.dabProg = gpu.program('enemy dabs', DAB_VS, DAB_FS, { attribs: { aA: 0, aB: 1, aWas: 2, aLook: 3 }, samplers }); this.dabs = gpu.buffer(this.data.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    this.dabVao = gpu.vao([0, 1, 2, 3].map((k) => float(k, 4, DAB_FLOATS, k * 4, this.dabs, 1)));
    const index = []; for (let j = 0; j + 1 < PROFILE; j++) for (let i = 0; i + 1 < ACROSS; i++) { const a = j * ACROSS + i, b = a + ACROSS; index.push(a, a + 1, b + 1, a, b + 1, b); }
    this.waveData = new Float32Array(ACROSS * PROFILE * WAVE_FLOATS); this.waveBuffer = gpu.buffer(this.waveData.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); this.waveCorners = index.length;
    this.waveProg = gpu.program('enemy wave', WAVE_VS, WAVE_FS, { attribs: { aPos: 0, aNormal: 1, aWas: 2, aUv: 3 }, samplers });
    this.waveVao = gpu.vao([float(0, 3, WAVE_FLOATS, 0, this.waveBuffer), float(1, 3, WAVE_FLOATS, 3, this.waveBuffer), float(2, 3, WAVE_FLOATS, 6, this.waveBuffer), float(3, 2, WAVE_FLOATS, 9, this.waveBuffer)], gpu.buffer(new Uint16Array(index), gl.ELEMENT_ARRAY_BUFFER));
    const disc = []; for (let j = 0; j < RINGS; j++) for (let i = 0; i < SPOKES; i++) { const a = j * SPOKES + i, b = j * SPOKES + (i + 1) % SPOKES; disc.push(a, a + SPOKES, b + SPOKES, a, b + SPOKES, b); }
    this.puddleProg = gpu.program('enemy puddle', PUDDLE_VS, PUDDLE_FS, { attribs: { aSpot: 0 }, samplers }); this.discIndex = gpu.buffer(new Uint16Array(disc), gl.ELEMENT_ARRAY_BUFFER); this.discCorners = disc.length;
    this.discs = Array.from({ length: PUDDLES + 1 }, () => { const b = gpu.buffer((RINGS + 1) * SPOKES * 16, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); return { b, vao: gpu.vao([float(0, 4, 4, 0, b)], this.discIndex), of: null, row: 0, v: new Float32Array((RINGS + 1) * SPOKES * 4) }; });
  }

  drop(p, v, r, colour = 0, life = 3) { if (this.drops.length < 260) this.drops.push({ p: [...p], was: [...p], v: [...v], r, colour, life, own: this.random() }); }
  // Many drops from one place: up and out, m/s
  burst(p, n, out, up, r, colour) { const R = this.random; for (let i = 0; i < n; i++) { const a = R() * TAU, v = out * (0.3 + 0.7 * R()); this.drop(p, [Math.sin(a) * v, up * (0.4 + 0.6 * R()), -Math.cos(a) * v], r * (0.5 + R()), colour === undefined ? 0 : colour < 0 ? 0 : 1 + (colour + Math.floor(R() * 5)) % 5); } }

  // ---- once per frame ----
  // brain: Brain, ground(x, z), hat: middle of the hat in the world
  update(dt, brain, skin, ground) {
    const { rig } = brain, R = this.random; this.time += dt;
    for (const e of brain.fx.splice(0)) this.event(e, brain, skin);
    for (const s of rig.slops.splice(0)) this.drop(rig.world(s), [s[3], s[4], s[5]], 0.05 + 0.06 * R());
    if (brain.active && brain.act.name === 'flood' && brain.act.t > 0.3 && brain.act.t < 1.25) for (let i = 0; i < 3; i++) { const b = rig.pail, q = rig.world(b.p.map((v, k) => v + b.u[k] * 0.42 + b.front[k] * 0.1)); this.drop(q, [b.front[0] * 0.8 + R() * 0.6 - 0.3, -1.5 - 2 * R(), b.front[2] * 0.8 + R() * 0.6 - 0.3], 0.13 + 0.12 * R()); }
    if (brain.active && brain.act.name === 'shake' && brain.act.t > 0.1 && brain.act.t < 1) for (let i = 0; i < 2; i++) { const g = rig.guide[Math.floor(R() * rig.guide.length)], c = brain.colour > 0.05 && R() < 0.5 ? 1 + Math.floor(R() * 5) : 0; this.drop(rig.world(g.foot), [g.foot[0] * 2.2, 2 + 2 * R(), g.foot[2] * 2.2], 0.05 + 0.07 * R(), c); }
    const w = brain.wave; if (w && w.high > 0.3) for (let i = 0; i < 2; i++) {                                       // spray from the crest
      const [l, r] = brain.waveRoom(w.s, w.d), q = brain.path.at(w.s, lerp(l, r, R()), {}), f = w.way * WAVE.speed * (0.7 + 0.5 * R()); this.drop([q.x + q.tx * w.way * 0.4, ground(q.x, q.z) + w.high * 0.95, q.z + q.tz * w.way * 0.4], [q.tx * f, 1.2 + 2.2 * R(), q.tz * f], 0.05 + 0.08 * R(), 0, 0.8);
    }
    // the bristles rub over the street: spray at the hem
    if (brain.active) for (const g of rig.guide) if ((g.rub ?? 0) > 2.5 && R() < dt * 7) this.drop(rig.world([g.foot[0], g.foot[1] + 0.1, g.foot[2]]), [g.foot[0] * 0.7, 0.8 + 1.2 * R(), g.foot[2] * 0.7], 0.04 + 0.05 * R(), brain.turned ? 1 + Math.floor(R() * 5) : 0);
    for (const d of this.drops) {
      d.was = d.p; d.v[1] -= G * dt; d.p = [d.p[0] + d.v[0] * dt, d.p[1] + d.v[1] * dt, d.p[2] + d.v[2] * dt]; d.life -= dt; if (d.v[1] > 0) continue;
      if (d.floor === undefined) { const t = Math.sqrt(2 * Math.max(0, d.p[1] - brain.pos[1]) / G); d.floor = ground(d.p[0] + d.v[0] * t, d.p[2] + d.v[2] * t); }                // asked once, for the place where it will land
      if (d.p[1] < d.floor) d.life = 0;
    }
    this.drops = this.drops.filter((d) => d.life > 0);
    for (const m of this.marks) m.t += dt; this.marks = this.marks.filter((m) => m.t < m.time && brain.active);
    for (const m of this.marks) if (m.mark === 'steam' || m.mark === 'notes') this.breathe(m, dt, brain);
  }

  event(e, brain, skin) {
    const { rig } = brain, R = this.random, at = brain.pos;
    if (e.what === 'splash') { const high = e.high ?? 0.12 + 0.38 * R(); skin.splash(e.angle, high, e.size, e.colour, R); const a = brain.heading + e.angle, p = [at[0] + Math.sin(a) * 1.6, at[1] + 0.8 + high * 5, at[2] - Math.cos(a) * 1.6]; for (let i = 0; i < 4 + e.size * 8; i++) this.drop(p, [Math.sin(a) * (1 + 3 * R()) + R() - 0.5, 1 + 3 * R(), -Math.cos(a) * (1 + 3 * R()) + R() - 0.5], 0.05 + 0.08 * R(), 1 + e.colour); }
    else if (e.what === 'burst') this.burst([at[0], at[1] + 0.2, at[2]], 46, 4.2, 7.5, 0.14, e.colour);
    else if (e.what === 'whirl') for (let i = 0; i < 40; i++) { const a = R() * TAU, r = 2 + R(), v = 5 + 4 * R(); this.drop([at[0] + Math.sin(a) * r, at[1] + 0.3 + 0.8 * R(), at[2] - Math.cos(a) * r], [Math.sin(a + 0.6) * v, 0.8 + 2 * R(), -Math.cos(a + 0.6) * v], 0.06 + 0.09 * R()); }
    else if (e.what === 'slap') { const t = rig.world(rig.tip.p); this.burst([t[0], t[1] + 0.1, t[2]], 34, 4.5, 5.5, 0.13); this.burst(rig.world([rig.pole[9], 0.2, rig.pole[11]]), 16, 3, 3.5, 0.10); }
    else if (e.what === 'land') this.burst(e.pos, 14, 3.2, 3.6, e.size * 0.35);
    else if (e.what === 'mark') this.marks.push({ mark: e.mark, time: e.time, t: 0, own: R(), next: 0, puffs: [] });
  }

  breathe(m, dt, brain) {                                          // clouds beside the hat, or notes that rise around the dancer
    const R = this.random, tip = brain.rig.world(brain.rig.tip.p), steam = m.mark === 'steam';
    if ((m.next -= dt) < 0 && m.t < m.time - 0.4) { m.next = steam ? 0.13 : 0.42; const s = R() < 0.5 ? -1 : 1, a = R() * TAU; m.puffs.push(steam ? { p: [...tip], v: [s * 2.4, 0.8 + R()], side: true, t: 0, life: 0.75, r: 0.15 + 0.08 * R(), own: R() } : { p: [tip[0] + Math.sin(a) * 2.2, tip[1] - 3 + 3 * R(), tip[2] - Math.cos(a) * 2.2], v: [0.4 * Math.sin(a), 1.5], t: 0, life: 1.7, r: 0.22, own: R(), colour: Math.floor(R() * 5) }); }
    for (const p of m.puffs) p.t += dt; m.puffs = m.puffs.filter((p) => p.t < p.life);
  }

  // Fills the buffer of the dabs, relative to the camera.
  pack(brain, cam, moved, o) {
    const D = this.data; let n = 0;
    const add = (a, b, ra, rb, was, colour, kind, line = 1, own = 0) => { if (n >= DABS) return; const q = n++ * DAB_FLOATS; for (let k = 0; k < 3; k++) { D[q + k] = a[k] - o[k]; D[q + 4 + k] = b[k] - o[k]; D[q + 8 + k] = (moved ? was[k] : a[k]) - o[k]; } D[q + 3] = ra; D[q + 7] = rb; D[q + 11] = colour; D[q + 12] = kind; D[q + 13] = line; D[q + 14] = own; D[q + 15] = 0; };
    for (const d of this.drops) { const s = Math.min(0.055, 0.35 * d.r + 0.01), b = d.p.map((v, k) => v - d.v[k] * s), r = d.r * Math.min(1, d.life * 4) * smooth(...NEAR, Math.hypot(d.p[0] - cam.pos[0], d.p[1] - cam.pos[1], d.p[2] - cam.pos[2])); if (r < 0.004) continue; add(d.p, b, r, r * 0.35, d.was, d.colour, KIND.blob, 0.8, d.own); }
    if (brain.active) for (const b of brain.blobs) if (b.t > 0 && b.p) { const w = b.was ?? b.p, v = b.p.map((c, k) => c - w[k]), l = Math.hypot(...v) || 1, s = Math.min(1.6 * b.r, l * 2.2); add(b.p, b.p.map((c, k) => c - v[k] / l * s), b.r, b.r * 0.45, w, b.kind === 'lime' ? 0 : 1 + b.colour, KIND.blob, 1, 0.3); if (moved) b.was = [...b.p]; }
    if (brain.active && this.marks.length) this.draw(brain, cam, add);
    this.n = n; return n;
  }

  // The marks: strokes in the plane of the picture, around the hat.
  draw(brain, cam, add) {
    const c = brain.rig.world(brain.rig.tip.p), x = cam.right, at = (u, v) => [c[0] + x[0] * u, c[1] + v, c[2] + x[2] * u], ink = (a, b, r0, r1 = r0) => add(a, b, r0, r1, a, 0, KIND.ink, 0);
    for (const m of this.marks) {
      if (m.mark === 'shock') { const k = smooth(0, 0.12, m.t), e = 1 - smooth(m.time - 0.15, m.time, m.t); for (let i = -2; i <= 2; i++) { const a = i * 0.52, r0 = 1.35 + 0.35 * k, r1 = r0 + (i % 2 ? 0.55 : 0.9) * k * e; ink(at(Math.sin(a) * r0, 0.35 + Math.cos(a) * r0), at(Math.sin(a) * r1, 0.35 + Math.cos(a) * r1), 0.085 * e, 0.04 * e); } }
      else if (m.mark === 'dizzy') {
        const e = smooth(0, 0.3, m.t) * (1 - smooth(m.time - 0.4, m.time, m.t)), N = 22, q = (i) => { const f = i / N, a = f * TAU * 2.1 + m.t * 5, r = (0.12 + 1.05 * f) * e; return at(Math.cos(a) * r, 1.55 + Math.sin(a) * r * 0.42); };
        for (let i = 0; i < N; i++) ink(q(i), q(i + 1), 0.045 + 0.02 * Math.sin(i * 0.9), 0.045);
        for (let i = 0; i < 3; i++) { const a = m.t * 2.6 + i * TAU / 3, p = at(Math.cos(a) * 1.55 * e, 1.0 + Math.sin(a) * 0.5 * e), s = 0.24 * e; for (let k = 0; k < 3; k++) { const b = k * Math.PI / 3 + a, d = [x[0] * Math.cos(b) * s, Math.sin(b) * s, x[2] * Math.cos(b) * s]; ink(p.map((v, j) => v - d[j]), p.map((v, j) => v + d[j]), 0.045); } }
      } else for (const p of m.puffs) {
        const k = p.t / p.life, e = (1 - smooth(0.7, 1, k)) * smooth(0, 0.15, k);
        if (m.mark === 'steam') { const q = [p.p[0] + x[0] * p.v[0] * (0.25 + k * 0.6), p.p[1] + 0.2 + p.v[1] * k, p.p[2] + x[2] * p.v[0] * (0.25 + k * 0.6)]; add(q, q, p.r * (1 + 1.8 * k) * e, p.r * (1 + 1.8 * k) * e, q, 0, KIND.puff, 1, p.own); } else {
          const w = 0.35 * Math.sin(p.t * 4 + p.own * 9), q = [p.p[0] + x[0] * w, p.p[1] + p.v[1] * p.t, p.p[2] + x[2] * w], s = 0.95 * e, up = [q[0] + x[0] * 0.2 * s, q[1] + s, q[2] + x[2] * 0.2 * s], foot = [q[0] + x[0] * 0.2 * s, q[1], q[2] + x[2] * 0.2 * s];
          add([q[0] - x[0] * 0.06 * s, q[1] - 0.03 * s, q[2] - x[2] * 0.06 * s], [q[0] + x[0] * 0.06 * s, q[1] + 0.03 * s, q[2] + x[2] * 0.06 * s], 0.2 * s, 0.2 * s, q, 1 + p.colour, KIND.blob, 1, p.own); ink(foot, up, 0.045 * e); ink(up, [up[0] + x[0] * 0.3 * s, up[1] - 0.32 * s, up[2] + x[2] * 0.3 * s], 0.06 * e, 0.025 * e);
        }
      }
    }
  }

  // The wave as a strip across the street, bent like a breaker; relative to the camera.
  packWave(brain, o, ground) {
    const w = brain.wave; if (!w) { this.wasWave = null; return false; }
    const D = this.waveData, { path } = brain, H = w.high, q = {}, [l, r] = brain.waveRoom(w.s, w.d), old = this.wasWave, keep = this.wasWave = this.spare ?? new Float32Array(ACROSS * PROFILE * 3), long = 0.6 + 0.4 * H / WAVE.high, floor = this.floor ??= new Float32Array(ACROSS);
    this.spare = old;
    for (let i = 0; i < ACROSS; i += GROUND_EVERY) { path.at(w.s, lerp(l, r, i / (ACROSS - 1)), q); floor[i] = ground(q.x, q.z); }
    for (let i = 0; i < ACROSS; i++) {
      const u = i / (ACROSS - 1), d = lerp(l, r, u), k = d / TONGUE, g0 = i - i % GROUND_EVERY, y = floor[g0] + (g0 === i ? 0 : (floor[g0 + GROUND_EVERY] - floor[g0]) * (i - g0) / GROUND_EVERY);
      // every tongue rises and falls for itself; towards the houses the wave dies away
      const tongue = 0.88 + 0.16 * Math.sin(k * 2.1 + w.t * 6) + 0.11 * Math.sin(k * TAU + 1.1) + 0.06 * Math.sin(d * 4.3 - w.t * 11), end = smooth(0, 0.7, Math.min(d - l, r - d)), lag = 0.5 * Math.sin(u * Math.PI) + 0.22 * Math.sin(k * 1.3 + w.t * 3) - 0.5, tail = 1 + 0.35 * Math.sin(k * 3.7 + 2);
      path.at(clamp(w.s + lag * w.way, 0, path.length), d, q);
      for (let j = 0; j < PROFILE; j++) { const n = (j * ACROSS + i) * WAVE_FLOATS, [a, b] = BREAKER[j], f = a * long * (j < 2 ? tail : 1) * w.way * (0.35 + 0.65 * end); D[n] = q.x + q.tx * f - o[0]; D[n + 1] = y + b * H * tongue * end - o[1] + (b === 0 ? 0.02 : 0); D[n + 2] = q.z + q.tz * f - o[2]; D[n + 9] = d - l; D[n + 10] = j / (PROFILE - 1); }
    }
    for (let j = 0; j < PROFILE; j++) for (let i = 0; i < ACROSS; i++) {
      const at = (a, b) => (clamp(b, 0, PROFILE - 1) * ACROSS + clamp(a, 0, ACROSS - 1)) * WAVE_FLOATS, k = at(i, j), a = at(i + 1, j), b = at(i - 1, j), c = at(i, j + 1), e = at(i, j - 1), n = j * ACROSS + i;
      const ux = D[a] - D[b], uy = D[a + 1] - D[b + 1], uz = D[a + 2] - D[b + 2], vx = D[c] - D[e], vy = D[c + 1] - D[e + 1], vz = D[c + 2] - D[e + 2], s = w.way; D[k + 3] = (vy * uz - vz * uy) * s; D[k + 4] = (vz * ux - vx * uz) * s; D[k + 5] = (vx * uy - vy * ux) * s; if (D[k + 4] < 0 && j < 5) { D[k + 3] *= -1; D[k + 4] *= -1; D[k + 5] *= -1; }
      for (let m = 0; m < 3; m++) { keep[n * 3 + m] = D[k + m] + o[m]; D[k + 6 + m] = (old ? old[n * 3 + m] : D[k + m] + o[m]) - o[m]; }
    }
    return true;
  }

  // ---- drawing, main picture only ----
  // set(prog) binds a program with the uniforms that all share
  render(g, brain, set, moved, o) {                                // o: origin of the view
    const { gpu } = g, gl = gpu.gl, ground = (x, z) => brain.height(x, z);
    this.pools(g, brain, set, ground, o);
    if (brain.active && this.packWave(brain, o, ground)) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.waveBuffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.waveData); const u = set(this.waveProg); gl.uniform4f(u.uWave, 0, brain.wave.t, 0, 0); gl.bindVertexArray(this.waveVao); gl.disable(gl.CULL_FACE); gl.uniform1f(u.uHull, 0); gpu.elements(this.waveCorners, gl.UNSIGNED_SHORT);
      gl.enable(gl.CULL_FACE); gl.cullFace(brain.wave.way > 0 ? gl.FRONT : gl.BACK); gl.uniform1f(u.uHull, 1); gpu.elements(this.waveCorners, gl.UNSIGNED_SHORT); gl.cullFace(gl.BACK);
    }
    if (this.pack(brain, g.cam, moved, o)) { gl.bindBuffer(gl.ARRAY_BUFFER, this.dabs.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.data, 0, this.n * DAB_FLOATS); set(this.dabProg); gl.bindVertexArray(this.dabVao); gl.disable(gl.CULL_FACE); gpu.arrays(gl.TRIANGLE_STRIP, 0, 4, this.n); gl.enable(gl.CULL_FACE); }
  }

  pools(g, brain, set, ground, o) {
    const { gpu } = g, gl = gpu.gl, list = brain.active ? brain.puddles.slice(-PUDDLES) : [], a = brain.act, warn = this.warn ??= {};
    // the dashed ring: so far the skirt will reach, so far the flood will run
    if (brain.active && a.name === 'sweepWarn') { const [x, z] = a.ring ?? [brain.pos[0], brain.pos[2]]; list.push(Object.assign(warn, { kind: 'ring', x, z, y: brain.pos[1], R: SWEEP.reach + 0.4, r: SWEEP.reach * smooth(0, 0.2, a.t), t: a.t, seed: 0, key: 'sweep' + x.toFixed(1) + z.toFixed(1) })); }
    if (brain.active && a.name === 'floodWarn') { const x = brain.pos[0] + Math.sin(brain.heading) * 4.5, z = brain.pos[2] - Math.cos(brain.heading) * 4.5; list.push(Object.assign(warn, { kind: 'ring', x, z, y: brain.height(x, z), R: FLOOD.radius + 0.4, r: FLOOD.radius * smooth(0.1, 0.5, a.t), t: a.t, seed: 0, key: 'flood' + x.toFixed(0) + z.toFixed(0) })); }
    if (!list.length) return;
    const u = set(this.puddleProg); gl.disable(gl.CULL_FACE);
    const { discs } = this, keys = list.map((p) => p.key ?? p);
    list.forEach((p, i) => {
      if (!(p.r > 0.05)) return; const d = discs.find((q) => q.of === keys[i]) ?? discs.find((q) => !keys.includes(q.of)); if (d.of !== keys[i]) { d.of = keys[i]; d.row = 0; }
      if (d.row <= RINGS) this.fit(gl, d, p, ground); if (d.row <= RINGS) return;
      gl.uniform4f(u.uSpot, p.x - o[0], p.y - o[1], p.z - o[2], p.R * 1.16); gl.uniform4f(u.uPuddle, p.r, p.t, p.seed, p.R); gl.uniform1i(u.uKind, { door: 0, flood: 0, colour: 1, ring: 2 }[p.kind]); gl.bindVertexArray(d.vao); gpu.elements(this.discCorners, gl.UNSIGNED_SHORT);
    });
    gl.enable(gl.CULL_FACE);
  }
  // Lays the disc on the ground, a few rings in each frame, once for each puddle.
  fit(gl, d, p, ground) {
    const { v } = d, R = p.R * 1.16;
    for (const end = Math.min(d.row + FIT, RINGS + 1); d.row < end; d.row++) {
      const k = d.row / RINGS, at = (i) => (d.row * SPOKES + i % SPOKES) * 4;
      for (let i = 0; i < SPOKES; i++) { const a = i / SPOKES * TAU, x = Math.cos(a) * k, z = Math.sin(a) * k, o = at(i); v[o] = x; v[o + 1] = i % 2 ? 0 : ground(p.x + x * R, p.z + z * R) - p.y; v[o + 2] = z; v[o + 3] = k; }
      for (let i = 1; i < SPOKES; i += 2) v[at(i) + 1] = (v[at(i - 1) + 1] + v[at(i + 1) + 1]) / 2;
    }
    if (d.row > RINGS) { gl.bindBuffer(gl.ARRAY_BUFFER, d.b.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, v); }
  }
}
