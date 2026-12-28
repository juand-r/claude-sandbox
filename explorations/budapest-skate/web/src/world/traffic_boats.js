// Boats on the Danube: sightseeing boats that go round between Margaret Bridge and Petofi Bridge, public boats, a police boat, barges; and the ships and pontoons at the quays.
// Ways, water level and moorings come from data/traffic.bin (meta.ways, meta.ships).  The place of a boat is a function of the time, so it is the same whenever one comes back.
//
// Behind a moving boat lies a strip of mesh on the water that bends with the way it came.  Its shader draws the water of the river with the waves of the boat added, so no edge is seen.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { WATER } from '../render/water.js';
import { yawQuat, solidTriangles } from './models.js';
import { Chunk, SURF } from './collide.js';
import { hash, hyp } from '../core/math.js';

const SLIGHT = /^boat_(gangway|board)/, SLIGHT_SIGHT = 700;         // thin things: from further away nobody sees them; metres
const SIGHT = 2600, NEAR = 1700, SOLID = 90, HEARD = 260;          // metres: boats that are drawn, waves that are drawn, solid ships, sounds
const AFAR = 400, REST = 8;                                        // metres from which a boat is moved in one of so many frames only
const LIGHTS = 10, LAMP = { reach: 13, lumen: 5 };                 // lamps over the water; the lumen in the models are candela of a lantern, this times as many are used
const STRING = 2.4;                                                // metres between the lamps along the roof of a boat, at least
// way, model, how many by day and at night, m/s, metres to the left of the way, so that the fast ones can pass the slow ones
const FLEET = [
  { way: 'round', model: 'boat_tour', day: 9, night: 7, speed: 3.6, side: 0 },
  { way: 'round', model: 'boat_restaurant', day: 1, night: 2, speed: 2.6, side: 9 },
  { way: 'up', model: 'boat_bkk', day: 3, night: 0, speed: 4.2, side: -9 }, { way: 'down', model: 'boat_bkk', day: 3, night: 0, speed: 5.4, side: -9 },
  { way: 'up', model: 'boat_barge', day: 2, night: 2, speed: 2.7, side: 0 }, { way: 'down', model: 'boat_barge', day: 1, night: 1, speed: 4.4, side: 0 },
  { way: 'down', model: 'boat_motor', day: 3, night: 0, speed: 8.5, side: -10 }, { way: 'up', model: 'boat_motor', day: 2, night: 0, speed: 8, side: -10 }, { way: 'up', model: 'boat_police', day: 1, night: 1, speed: 7, side: -10 },
];
const SIZE = { boat_tour: [36, 6.4], boat_bkk: [27, 5.6], boat_restaurant: [58, 8.6], boat_barge: [102, 11], boat_motor: [6.4, 2.3], boat_police: [11.5, 3.6] };
const BODIES = { boat_barge: ['boat_barge_a', 'boat_barge_b'] };   // pushed barge and the pusher behind it
const GAP = 0.6;                                                   // metres between them
const ROWS = 26, WAKE_FLOATS = 7;                                  // of the strip; x, y, z, metres from the bow, metres to the left, width of the hull, speed

// The strip lies above the water, more so from afar: the mesh of the river has long triangles and is some centimetres higher or lower than the boat.
const WAKE_VS = `${COMMON}
in vec3 aPos; in vec4 aWay; uniform vec3 uOrigin; out vec3 vRel; out vec4 vWay;
void main() { vec3 p = aPos + uOrigin; p.y += 0.06 + 0.003 * length(p); p *= 1.0 - (0.03 + 0.0006 * length(p)) / max(length(p), 1.0); vRel = p; vWay = aWay; gl_Position = vVP * vec4(p, 1.0); }`;
const WAKE_FS = `${COMMON}${GBUFFER_OUT}${WATER}
in vec3 vRel; in vec4 vWay; uniform float uLength;
void main() {
  Surface s = surface(); vec2 w = vRel.xz + uCam.xz; float px = length(fwidth(w)), S = vWay.x, a = abs(vWay.y), B = vWay.z * 0.5, v = vWay.w, L = uLength; water(s, w, px); s.sky = 1.0;
  float k = 9.81 / (v * v), age = max(S, 0.0), out_ = a - B * smoothstep(0.0, B * 3.0, S), arm = out_ / max(age, 1.0);              // Kelvin: all waves stay within 19.5 degrees
  float fade = exp(-age / (L * 1.6 + 35.0)) * smoothstep(0.0, 4.0, S) * smoothstep(ROW_END, ROW_END * 0.7, S), edge = smoothstep(0.42, 0.33, arm) * smoothstep(-1.0, 0.5, out_);
  float n = vnoise(w * 0.9 - uCam.w * 0.4) - 0.5, crest = arm - 0.30 + 0.05 * n, side = smoothstep(0.12, 0.02, abs(crest)) * edge;
  float ph = (out_ * 0.82 - S * 0.57) * k * 1.6 + n * 1.5, across = S * k + n * 0.8;
  vec2 along = normalize(vec2(dFdx(S), dFdy(S)) + 1e-6); mat2 J = mat2(dFdx(w), dFdy(w)); float det = J[0].x * J[1].y - J[1].x * J[0].y; vec2 gS = vec2(dFdx(S) * J[1].y - dFdy(S) * J[0].y, dFdy(S) * J[0].x - dFdx(S) * J[1].x) / (abs(det) > 1e-9 ? det : 1e-9);
  gS /= max(length(gS), 1e-4); vec2 gA = vec2(gS.y, -gS.x) * sign(vWay.y);                                                         // directions on the water: backwards along the way, outwards
  float g1 = (dFdx(vWay.y) * J[1].y - dFdy(vWay.y) * J[0].y), g2 = (dFdy(vWay.y) * J[0].x - dFdx(vWay.y) * J[1].x); if (dot(vec2(g1, g2) * sign(det), gA) * sign(vWay.y) < 0.0) gA = -gA;
  float clear = saturate(1.5 - px * k * 1.2), big = min(v * v * 0.0065, 0.16);
  vec2 slope = ((gA * 0.82 - gS * 0.57) * cos(ph) * side * 1.6 + gS * cos(across) * smoothstep(0.30, 0.1, arm) * edge * 0.55 * smoothstep(L * 0.9, L * 1.3, S)) * big * fade * clear;
  float stern = smoothstep(L - 1.0, L + 2.0, S), churn = stern * smoothstep(B * (1.0 + (S - L) * 0.012) + 0.6, B * 0.45, a) * exp(-(S - L) / (12.0 + v * 7.0));
  float bow = smoothstep(1.0 + S * 0.10 * v * 0.3, 0.0, abs(out_ - 0.15 - S * 0.02)) * exp(-S / (3.0 + v * 2.2)) * step(0.3, S) * min(v * 0.16, 1.0), spot = vnoise(w * 3.1 + uCam.w * 0.8) * 0.55 + vnoise(w * 8.3 - uCam.w) * 0.45;
  float foam = saturate((churn * 0.9 + bow * 1.1 + side * fade * big * 1.8) * 1.5 - spot * 1.05); vec2 rough_ = (vec2(vnoise(w * 1.7 + uCam.w), vnoise(w * 1.7 + 9.0 - uCam.w)) - 0.5) * churn * 0.5 * saturate(1.4 - px);
  s.normal = normalize(s.normal + vec3(-slope.x - rough_.x, 0.0, -slope.y - rough_.y)); s.albedo = mix(s.albedo + vec3(0.03, 0.045, 0.04) * churn, vec3(0.62, 0.66, 0.66), foam * 0.75); s.rough = mix(s.rough + churn * 0.12, 0.7, foam); if (foam > 0.6) s.model = MODEL_STANDARD;
  writeSurface(s);
}`;

export class Boats {
  constructor(g) { this.g = g; this.list = []; this.still = []; this.lights = []; this.models = new Map(); this.ready = false; this.busy = 0; }

  init() { const { gpu } = this.g; this.prog = gpu.program('wake', WAKE_VS, WAKE_FS, { attribs: { aPos: 0, aWay: 1 }, defines: { ROW_END: '(uLength + 170.0)' } }); }

  start(meta, bw) {
    const { unit, origin: [e0, n0] } = meta; this.ways = {};
    for (const [name, [first, n]] of Object.entries(meta.ways)) {
      const w = { n, x: new Float64Array(n), y: new Float32Array(n), z: new Float64Array(n), s: new Float32Array(n), ring: name === 'round' }; this.ways[name] = w;
      for (let i = 0; i < n; i++) { w.x[i] = bw[(first + i) * 3] * unit + e0; w.z[i] = -(bw[(first + i) * 3 + 1] * unit + n0); w.y[i] = bw[(first + i) * 3 + 2] * 0.01; if (i) w.s[i] = w.s[i - 1] + hyp(w.x[i] - w.x[i - 1], w.z[i] - w.z[i - 1]); } w.len = w.s[n - 1];
    }
    for (const f of FLEET) for (let k = 0; k < Math.max(f.day, f.night); k++) {
      const w = this.ways[f.way], [L, W] = SIZE[f.model], n = Math.max(f.day, f.night), r = hash(k, f.model.length, f.way.length) / 4294967296;
      this.list.push({ ...f, w, k, L, W, from: (k + 0.25 + 0.5 * r) / n * w.len, id: `boat:${this.list.length}`, bodies: null, hints: [{ i: 0 }, { i: 0 }, { i: 0 }], phase: r * 6.28 });
    }
    this.still = meta.ships.map(([model, x, y, z, yaw, pitch, scale], i) => ({ model, pos: [x, y, z], yaw, pitch, scale, near: false, i })); this.ready = true;
  }

  // Place on a way, s metres from its start; out: x, y, z, direction x, z
  at(w, s, out, hint, side = 0) {
    if (w.ring) s = ((s % w.len) + w.len) % w.len; let i = Math.min(hint.i, w.n - 2); if (w.s[i] > s) i = 0; while (i < w.n - 2 && w.s[i + 1] < s) i++; hint.i = i;
    const f = (s - w.s[i]) / (w.s[i + 1] - w.s[i] || 1), dx = w.x[i + 1] - w.x[i], dz = w.z[i + 1] - w.z[i], l = hyp(dx, dz) || 1; out[0] = w.x[i] + dx * f + dz / l * side; out[1] = w.y[i] + (w.y[i + 1] - w.y[i]) * f; out[2] = w.z[i] + dz * f - dx / l * side; out[3] = dx / l; out[4] = dz / l; return out;
  }

  load(name) {                                                     // the model, or null while it is on its way
    const m = this.models.get(name); if (m !== undefined) return m; this.models.set(name, null); this.busy++;
    this.g.models.load(`vehicles/${BODIES[name] || name.endsWith('_a') || name.endsWith('_b') ? name : name + '_a'}`).then((x) => { this.models.set(name, x); this.busy--; }); return null;
  }

  update(g, dt) {
    if (!this.ready) return; const c = g.cam.pos, t = g.time, night = g.night > 0.5 && (g.clock.hour > 23.3 || g.clock.hour < 8) ? 'late' : g.night > 0.3 ? 'night' : 'day', P = this.P ??= [0, 0, 0, 0, 0], Q = this.Q ??= [0, 0, 0, 0, 0]; this.frame = (this.frame ?? 0) + 1;
    for (const b of this.list) {
      if (b.idle && !g.tool && (this.frame + b.k) % REST) continue;             // nowhere near: looked at in one of so many frames
      const s = b.s = (b.from + b.speed * t) % b.w.len, on = b.k < (night === 'late' ? (b.model === 'boat_barge' ? 1 : 0) : b[night]) && (b.w.ring || s > b.L + 2), names = BODIES[b.model] ?? [b.model + '_a']; this.at(b.w, s, P, b.hints[0], b.side); b.dist = hyp(P[0] - c[0], P[1] - c[1], P[2] - c[2]); b.shown = on && b.dist < SIGHT;
      b.idle = !b.shown; if (b.idle) { this.hide(b); continue; }
      if (!b.bodies) { const m = names.map((n) => this.load(n)); if (m.some((x) => !x)) continue; b.bodies = m.map((x) => g.models.set(x, { origin: [0, 0, 0], capacity: 1, moving: true })); b.fresh = true; }
      const far = b.dist > AFAR; if (far && !b.fresh && (this.frame + b.k * 3) % REST) continue;                                  // from afar nobody sees that it moves in small steps
      let front = s; b.head = [P[0], P[1], P[2]];
      b.bodies.forEach((set, i) => {
        const L = -set.model.min[2]; this.at(b.w, front, P, b.hints[0], b.side); this.at(b.w, front - L, Q, b.hints[1], b.side); front -= L + GAP; const dx = P[0] - Q[0], dz = P[2] - Q[2], yaw = Math.atan2(dx, dz), sway = 0.0022 * Math.min(12 / b.W, 2.5), roll = Math.sin(t * 0.9 + b.phase) * sway * 2.2, pitch = -(b.speed ** 2) * (b.L < 12 ? 0.0006 : 0) + Math.sin(t * 0.7 + b.phase * 2) * sway * 0.5;
        const a = Math.cos(yaw / 2), e = Math.sin(yaw / 2), q = [a * pitch / 2 + e * roll / 2, e, a * roll / 2 - e * pitch / 2, a]; b.yaw = yaw; b.dir = [Math.sin(yaw), Math.cos(yaw)];
        const o = set.origin; if (b.fresh || hyp(P[0] - o[0], P[2] - o[2]) > 600) { set.origin = [Math.round(P[0] / 64) * 64, 0, Math.round(P[2] / 64) * 64]; b.fresh = true; }
        set.count = 1; set.put(0, [P[0], P[1] + (b.L < 12 ? 0.12 : 0) + Math.sin(t * 0.8 + b.phase) * 0.03, P[2]], q, 1, null, 0); if (b.fresh || far) set.still(0); set.commit();
      });
      b.fresh = false; this.voice(g, b); this.solid(g, b);
    }
    this.quay(g, c); this.shine(g, c);
  }
  hide(b) { if (b.bodies) { for (const s of b.bodies) s.free(); b.bodies = null; } b.voice?.stop(); b.voice = null; this.unbox(b); }

  quay(g, c) {                                                     // what lies at the banks: comes and goes with the distance, a few in each frame
    const p = g.player?.pos ?? c, turn = g.tool ? 1 : REST; let late = false;
    for (let i = this.frame % turn; i < this.still.length; i += turn) {
      const m = this.still[i];
      const d = hyp(m.pos[0] - c[0], m.pos[2] - c[2]), reach = SLIGHT.test(m.model) ? SLIGHT_SIGHT : SIGHT, want = d < reach;
      if (want && !m.one) { const x = this.load(m.model); if (!x) { late = true; continue; } m.quat = m.pitch ? this.ramp(m) : yawQuat(180 - m.yaw); m.one = g.models.one(x, { pos: m.pos, quat: m.quat, scale: m.scale }); m.x = x; }
      if (!want && m.one && d > reach + 100) { m.one.remove(); m.one = null; }
      if (!m.one || !g.solid) continue; const q = hyp(m.pos[0] - p[0], m.pos[2] - p[2]) - 60, key = 'boat' + m.i;
      if (q < SOLID && !m.solid && m.x.solid) { const t = solidTriangles(m.x, m.pos, m.quat, m.scale); g.solid.world.add(key, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true)); m.solid = true; }
      if (q > SOLID * 2 && m.solid) { g.solid.world.remove(key); m.solid = false; }
    }
    this.busyQuay = late;
  }
  ramp(m) { const a = (180 - m.yaw) * Math.PI / 360, b = m.pitch * Math.PI / 360, c = Math.cos(a), s = Math.sin(a), d = Math.sin(b), e = Math.cos(b); return [c * d, s * e, -s * d, c * e]; }           // first tilted, then turned; the far end rises

  shine(g, c) {                                                    // lamps over the water beside the nearest boats
    if (!g.lights) return; while (this.lights.length < LIGHTS) this.lights.push(g.lights.add({ pos: [0, -1e4, 0], reach: LAMP.reach, on: false })); const all = [];
    if (g.night > 0.05) {
      const each = (m, pos, yaw, scale) => { const cs = Math.cos(yaw), sn = Math.sin(yaw); for (const [x, y, z, color, lumen] of m.meta.info.water_lights ?? []) { const px = pos[0] + (x * cs - y * sn) * scale, pz = pos[2] + (-x * sn - y * cs) * scale; all.push([hyp(px - c[0], pz - c[2]), [px + Math.sign(x) * cs * 0.4, pos[1] + z, pz - Math.sign(x) * sn * 0.4], color, lumen]); } };
      for (const b of this.list) if (b.bodies && b.dist < 260) each(b.bodies[0].model, b.head, b.yaw, 1);
      for (const m of this.still) if (m.one && hyp(m.pos[0] - c[0], m.pos[2] - c[2]) < 260) each(m.x, m.pos, (180 - m.yaw) * Math.PI / 180, m.scale);
      all.sort((a, b) => a[0] - b[0]);
    }
    this.lights.forEach((l, i) => { const a = all[i]; l.on = !!a; if (a) { l.pos = a[1]; l.color = a[2]; l.lumen = a[3] * LAMP.lumen; } });
  }

  // Their lamps as points of light: calls put(x, y, z, kind) with the kinds of traffic_draw.js.  Where the lamps are warm, a string of them runs along the roof on both sides.
  // On the way every boat also shows a white light on top, and to each side its own: red to port, green to starboard.
  lanterns(put) {
    const c = this.g.cam.pos;
    const each = (m, pos, yaw, scale, sails) => {
      const cs = Math.cos(yaw), sn = Math.sin(yaw), { length: L, width: W, water_lights: lamps = [] } = m.meta.info, at = (x, y, z, kind) => put(pos[0] + (x * cs - y * sn) * scale, pos[1] + z * scale, pos[2] + (-x * sn - y * cs) * scale, kind);
      for (const side of [-1, 1]) {
        const row = lamps.filter((l) => l[0] * side > 0); if (!row.length) continue; const [x, , z, color] = row[0], out = x + side * 0.4;
        if (color[2] >= 0.7) { for (const l of row) at(out, l[1], z, 5); continue; }
        const from = row[0][1] - 3, to = row[row.length - 1][1] + 3, n = Math.round((to - from) / Math.max(STRING, L / 14)); for (let i = 0; i <= n; i++) at(out, from + (to - from) * i / n, z + 0.25, 4);
      }
      if (sails) { const starboard = (c[0] - pos[0]) * cs - (c[2] - pos[2]) * sn > 0; at(0, L * 0.3, m.max[1] + 0.3, 5); at(starboard ? W / 2 : -W / 2, L * 0.2, m.max[1] * 0.7, starboard ? 7 : 6); }
    };
    for (const b of this.list) if (b.bodies && b.shown) each(b.bodies[0].model, b.head, b.yaw, 1, true);
    for (const m of this.still) if (m.one && m.x.meta.info.water_lights) each(m.x, m.pos, (180 - m.yaw) * Math.PI / 180, m.scale, false);
  }

  voice(g, b) {
    if (!g.audio?.source) return; const near = b.dist < HEARD; if (near && !b.voice) b.voice = g.audio.source('boat'); if (!near && b.voice) { b.voice.stop(); b.voice = null; }
    if (b.voice) { b.voice.setPosition(b.head[0] - b.dir[0] * b.L * 0.8, b.head[1] + 1, b.head[2] - b.dir[1] * b.L * 0.8); b.voice.setSpeed(b.speed); }
  }
  solid(g, b) {
    const p = g.player?.pos ?? g.cam.pos, x = b.head[0] - b.dir[0] * b.L / 2, z = b.head[2] - b.dir[1] * b.L / 2; if (hyp(x - p[0], z - p[2]) > 100 + b.L / 2) { this.unbox(b); return; }
    const top = Math.max(1.2, b.bodies[0].model.max[1] * 0.72), h = (top + 0.7) / 2; let m = b.box; if (!m) { m = b.box = { id: b.id, kind: 'boat', center: [0, 0, 0], half: [b.W / 2, h, b.L / 2], quat: null, velocity: [0, 0, 0], speed: b.speed, roof: true, was: null, events: [] }; g.movers.push(m); }
    const a = b.yaw / 2, q = [0, Math.sin(a), 0, Math.cos(a)], y = b.head[1] - 0.7 + h; m.was = m.quat ? { center: [...m.center], quat: m.quat } : { center: [x, y, z], quat: q }; m.center[0] = x; m.center[1] = y; m.center[2] = z; m.quat = q; m.velocity[0] = b.dir[0] * b.speed; m.velocity[2] = b.dir[1] * b.speed;
  }
  unbox(b) { if (!b.box) return; const m = this.g.movers, i = m.indexOf(b.box); if (i >= 0) m.splice(i, 1); b.box = null; }

  // The strips of waves, into the surfaces of the picture.
  draw(g, view) {
    if (!this.ready) return; const near = this.list.filter((b) => b.bodies && b.dist < NEAR && b.L > 5); if (!near.length) return; const { gpu } = g, gl = gpu.gl, V = ROWS * 2;
    if (!this.vb) { this.D = new Float32Array(this.list.length * V * WAKE_FLOATS); this.vb = gpu.buffer(this.D.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); const st = WAKE_FLOATS * 4; this.vao = gpu.vao([{ loc: 0, size: 3, type: gl.FLOAT, stride: st, buffer: this.vb }, { loc: 1, size: 4, type: gl.FLOAT, stride: st, offset: 12, buffer: this.vb }]); }
    const D = this.D, o = view.origin, P = this.P; let k = 0;
    for (const b of near) {
      const end = b.L + 170, h = b.hints[2]; h.i = 0;
      for (let r = 0; r < ROWS; r++) {
        const S = -3 + (end + 3) * (r / (ROWS - 1)) ** 1.4, s = b.s - S; this.at(b.w, b.w.ring ? s : Math.max(s, 0), P, h, b.side); const w = b.W / 2 + 3 + Math.max(S, 0) * 0.4;
        for (const e of [1, -1]) { D[k++] = P[0] + P[4] * w * e - o[0]; D[k++] = P[1] - o[1]; D[k++] = P[2] - P[3] * w * e - o[2]; D[k++] = S; D[k++] = w * e; D[k++] = b.W; D[k++] = b.speed; }
      }
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, this.vb.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D, 0, k); const u = gpu.use(this.prog); gl.uniform3f(u.uOrigin, 0, 0, 0); gl.bindVertexArray(this.vao); gl.disable(gl.CULL_FACE); gpu.depthTest(true, false);                    // the depth stays that of the river: a second one a little higher would throw a dark line (ambient shade) round the strip
    near.forEach((b, i) => { gl.uniform1f(u.uLength, b.L); gl.drawArrays(gl.TRIANGLE_STRIP, i * V, V); gpu.stats.draws++; gpu.stats.tris += V - 2; }); gl.enable(gl.CULL_FACE); gl.bindVertexArray(null); gpu.depthTest(true);
  }
  get done() { return this.busy === 0 && !this.busyQuay; }
}
