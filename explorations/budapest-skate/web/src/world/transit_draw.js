// Draws the bodies of the public transport.
//
// Levels 1 and 2 of all bodies lie in one mesh (data/vehicles/library.bin, pipeline/pack_transit.py) and are drawn with one call.  Level 0, with its interior behind glass, is fetched for
// each body when the first of its kind comes near, and is drawn with one call for each body and view.
//
// A copy is five texels in a texture: place and lamps | quaternion | place before and seed | quaternion before | where to read the visible sky, and the doors.
// Lamps are materials of the models that get their own kind here, by name: head, tail, panes that shine at night.  Doors open by leaving out the pixels of the closed door;
// leaves that slide along the outside are the same door drawn once more, moved.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { load } from '../core/container.js';
import { UNIT } from '../core/gl.js';
import { DATA } from './city.js';
import { PATTERN, QUAT } from './models.js';
import { BACKWARDS } from './transit_run.js';

const NEAR = [65, 330], EARLY = 130;                               // metres at tier high and a field of view of 62 degrees: end of level 0 and of level 1; level 0 is fetched this far away
const WHEELS = 45;                                                 // metres: turning wheels of buses
const WIDTH = 1020, HEAD = 2, TEXELS = 5, ROWS = 6;                // texture of the copies: texels per row (a whole number of copies), rows with the table of draws, texels of a copy
const FLOATS = TEXELS * 4, REGION = 1024;
const UNITS = { sky: 0, palette: 1, inst: 2 };
const LAMP = { head: 11, tail: 12, strip: 13 }, NAMES = { headlight: LAMP.head, lamp: LAMP.head, taillight: LAMP.tail, tail: LAMP.tail, strip: LAMP.strip, tube: LAMP.strip };
const BIT = { head: 1, tail: 2, brake: 4, drawn: 8 };               // drawn: it is in the pencil part of the city, where the dots of a pane would look like dirt
const DOORS = 4, PANE = 0.36, PANE_NIGHT = 0.08;                                      // doors of a body; share of the pixels of a pane that show the glass and not what is behind it; fewer at night, when the dots would be dark before a bright room; more at a flat angle, where glass is a mirror
// height of the doors above the rail or the road, as the models have them, and types whose leaves slide along the outside
const DOOR = { combino: [0.3, 2.66], caf: [0.27, 2.7], t5c5: [0.33, 2.52], tw6000: [0.44, 2.68], csmg: [0.43, 2.31], kcsv7: [0.43, 2.31], mxa: [0.95, 2.95], sgp: [0.5, 2.8], children: [0.5, 2.6], siklo: [0.3, 2.4] }, BUS_DOOR = [0.31, 2.66];
const SLIDE = new Set(['combino', 'caf']);

export const INST = `uniform highp sampler2D tInst;
vec4 inst(int k, int i) { k = k * ${TEXELS} + i; return texelFetch(tInst, ivec2(k % ${WIDTH}, k / ${WIDTH} + ${HEAD}), 0); }
`;
const VS = (multi) => `${multi ? '#extension GL_ANGLE_multi_draw : require\n' : ''}${COMMON}${QUAT}${INST}
uniform vec3 uOrigin; uniform highp sampler2DArray tSkyVis; uniform int uDraw, uSkip; uniform vec2 uLeaf;
${multi ? '#define DRAW (gl_DrawID + uDraw)' : '#define DRAW uDraw'}
in vec3 aPos; in vec2 aOct; in vec2 aUv; in uvec4 aMat;
#ifndef DEPTH_ONLY
out vec3 vN, vT; out vec2 vUv; flat out uint vMat; out vec3 vLight; out vec3 vRel; out vec3 vAt; flat out float vSeed; flat out int vRow, vLamps; flat out vec2 vDoor; out vec4 vNow, vWas;
#endif
void main() {
  vec4 D = texelFetch(tInst, ivec2(DRAW, 0), 0); int k = int(D.x) + uSkip + gl_InstanceID;                                          // first copy, row of the palette, unit
  vec4 a = inst(k, 0), q = inst(k, 1); vec3 at = aPos * D.z;
#ifndef DEPTH_ONLY
  vec4 e = inst(k, 4); vDoor = vec2(floor(e.w / 256.0), mod(e.w, 256.0)) / 255.0; vAt = at;
  if (uLeaf.x != 0.0) { at.z += uLeaf.x * uLeaf.y * (at.x < 0.0 ? vDoor.x : vDoor.y); at.x += sign(at.x) * 0.055; }
#endif
  vec3 p = turn(q, at) + a.xyz + uOrigin; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec4 b = inst(k, 2), r = inst(k, 3);
  vNow = uVPNow * vec4(p, 1.0); vWas = uVPPrev * vec4(turn(r, at) + b.xyz + uOrigin, 1.0);
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  vec3 tan = abs(n.y) > 0.9987 ? vec3(1, 0, 0) : normalize(vec3(n.z, 0.0, -n.x));
  vN = turn(q, n); vT = turn(q, tan); vUv = aUv * 0.01; vMat = aMat.x; vLight = vec3(aMat.yzw) / 255.0; vLight.x *= e.z < 0.0 ? 1.0 : textureLod(tSkyVis, vec3(e.xy, e.z), 0.0).r;
  vRel = p; vSeed = b.w; vRow = int(D.y); vLamps = int(a.w);
#endif
}`;

const FS = `${COMMON}${GBUFFER_OUT}
flat in int vRow;
#define ROW vRow
${PATTERN}
in vec3 vN, vT; in vec2 vUv; flat in uint vMat; in vec3 vLight; in vec3 vRel, vAt; flat in float vSeed; flat in int vLamps; flat in vec2 vDoor; in vec4 vNow, vWas; layout(location = 4) out vec2 g4;
uniform vec4 uDoors[${DOORS}]; uniform vec4 uDoorSize; uniform vec2 uLeaf;                                                          // doors: middle, half width; size: bottom, top, |x| from which on a wall is the side, number
void main() {
  // a door that stands open: a hole that grows from its middle.  uLeaf: this pass draws nothing but the leaves of one side of the middle
  bool leaf = false; float side = vAt.x < 0.0 ? vDoor.x : vDoor.y;
  if (int(uDoorSize.w) > 0 && side > 0.01 && abs(vAt.x) > uDoorSize.z && vAt.y > uDoorSize.x && vAt.y < uDoorSize.y) for (int i = 0; i < int(uDoorSize.w); i++) {
    float d = vAt.z - uDoors[i].x; if (abs(d) > uDoors[i].y) continue;
    if (uLeaf.x != 0.0) leaf = d * uLeaf.x > 0.0; else if (uLeaf.y > 0.0 || abs(d) < uDoors[i].y * side - 0.05) discard;
  }
  if (uLeaf.x != 0.0 && !leaf) discard;
  Mat m = material(vMat); Surface s = surface();
  vec3 N = normalize(vN), T = normalize(vT - N * dot(vT, N)), B = cross(N, T); vec2 dx = dFdx(vUv), dy = dFdy(vUv); float px = max(length(dx), length(dy)), far = length(vRel);
  s.normal = N; s.sky = openness(vLight.x, N.y);
  if (m.pattern == 12) {                                           // glass one can see through: a share of the pixels, another one in each frame; closed towards the end of level 0, where the panes are dark
    float share = mix((vLamps & ${BIT.drawn}) != 0 ? 1.0 : mix(${PANE}, ${PANE_NIGHT}, uNight.x), 1.0, max(smoothstep(24.0, 50.0, far), pow(1.0 - abs(dot(N, vRel)) / far, 3.0) * (1.0 - 0.5 * uNight.x)));
    if (ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)) > share) discard;
  }
  if (m.kind == 1) applyWindow(s, m, vUv, vLight.z, px, vRel);
  else {
    applyPattern(s, m, vUv, T, B, px);
    s.albedo *= mix(0.72, 1.0, smoothstep(0.05, 0.55, vLight.x + 0.25 * vnoise(vUv * 0.8)));
    float dirt = smoothstep(1.3, 0.35, vAt.y) * (0.35 + 0.65 * vnoise(vec2(vAt.z * 1.7 + vSeed * 90.0, vAt.y * 5.0))); if (m.kind == 0 && abs(N.y) < 0.6) s.albedo = mix(s.albedo, vec3(0.12, 0.105, 0.085), 0.30 * dirt);          // dust of the street on the skirts
    if (m.kind == ${LAMP.head}) s.glow += (vLamps & ${BIT.head}) != 0 ? m.c * min(uNight.z * 320.0, 5.0) : vec3(0.0);
    else if (m.kind == ${LAMP.tail}) s.glow += m.c * ((vLamps & ${BIT.brake}) != 0 ? min(uNight.z * 260.0, 5.0) : (vLamps & ${BIT.tail}) != 0 ? min(uNight.z * 40.0, 1.6) : 0.0);
    else if (m.kind == ${LAMP.strip}) s.glow += m.c * m.lit * uNight.z * 4.0 * max(uNight.x, 0.25);
    else if (m.kind == 3) s.glow += m.c * m.lit * uNight.z * 4.0 * uNight.x * (0.75 + 0.5 * vnoise(vec2(vAt.z * 1.1 + vSeed * 50.0, vAt.y * 2.0)));
    else s.glow += s.albedo * bakedLight(m, vLight.y, vLight.z);
    if (m.kind == 2 || m.kind == 3) { s.model = MODEL_GLASS; s.rough = m.rough; }
  }
  s.moving = 1.0; g4 = (vNow.xy / vNow.w - vWas.xy / vWas.w) * 0.5;
  writeSurface(s);
}`;

const withLamps = (palette) => palette.map((p) => (NAMES[p.name] ? { ...p, kind: NAMES[p.name] } : p));

export class Fleet {
  constructor(g) { this.g = g; this.ready = false; this.done = true; this.pending = 0; this.pool = []; this.total = 0; this.counts = new Int32Array(WIDTH); this.starts = new Int32Array(WIDTH); this.copies = new Int32Array(WIDTH); this.draws = 0; this.found = []; this.sill = new Float32Array(DOORS * 4); }

  init() {
    const { gpu } = this.g, multi = this.multi = gpu.ext.multi ?? null, attribs = { aPos: 0, aOct: 1, aUv: 2, aMat: 3 };
    this.prog = { full: gpu.program('transit', VS(multi), FS, { attribs }), depth: gpu.program('transitDepth', VS(multi), 'void main() {}', { attribs, defines: { DEPTH_ONLY: 1 } }) };
  }

  async load() {
    const { g } = this, { gpu } = g, gl = gpu.gl, { meta, arrays } = await load(DATA + 'vehicles/library.bin');
    this.types = meta.types; this.mesh = g.models.mesh(arrays.v, arrays.i);
    this.models = new Map(Object.entries(meta.models).map(([name, m], number) => {
      const kind = name.split('_')[0], wide = Math.max(-m.min[0], m.max[0]);
      const doors = (m.info.doors ?? []).slice(0, DOORS).map(([c, w]) => [-c, w / 2]), top = DOOR[kind] ?? BUS_DOOR, edges = m.info.edges ?? [];
      return [name, { name, number, ...m, row: g.models.addPalette(withLamps(m.palette)), levels: [null, ...m.levels], doors, door: [top[0], top[1], wide > 1.3 ? 1.02 : wide - 0.2], slide: SLIDE.has(kind),
        roof: edges.length ? Math.max(...edges.map(([a, b]) => (a[2] + b[2]) / 2)) + 0.05 : m.max[1], wheels: m.info.wheels ?? [], display: m.info.display ?? [], shows: m.info.shows ?? [], lights: m.info.lights ?? {} }];
    }));
    this.data = new Float32Array(WIDTH * (ROWS + HEAD) * 4); this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: ROWS + HEAD, filter: gl.NEAREST, bytes: 16 }); this.ready = true;
  }

  looks(id) {                                                      // the bodies of a type, front first
    const t = this.types[id]; if (!t) { if (!(this.missing ??= new Set()).has(id)) { this.missing.add(id); console.error(`Public transport: there is no model for "${id}"; its vehicles are left out`); } return null; }
    return t.bodies.map((b, i) => ({ look: this.models.get(b.model), turned: b.turned, lamps: b.lamps ?? (i === 0 ? 'head' : i === t.bodies.length - 1 ? 'tail' : 'off'), both: t.bodies.length === 1 }));
  }

  fetch(m) {                                                       // level 0
    m.asked = true; this.pending++;
    load(DATA + `vehicles/${m.name}.bin`).then(({ meta, arrays: a }) => {
      m.near = this.g.models.mesh(a.v0, a.i0); this.pending--; if (JSON.stringify(meta.palette) === JSON.stringify(m.palette)) return;
      console.error(`Public transport: ${m.name} was built again after library.bin; run pipeline/pack_transit.py library`); m.rowNear = this.g.models.addPalette(withLamps(meta.palette));
    });
  }

  // Sorts all bodies by model and level, and sends them to the graphics chip.
  fill(list, g) {
    const k = g.renderer.q.near / 170 * (1.082 / g.cam.fov), c = g.cam.pos, o = this.origin = [Math.round(c[0] / 64) * 64, 0, Math.round(c[2] / 64) * 64], buckets = this.buckets ??= new Map(); for (const b of buckets.values()) b.items.length = 0;
    let used = 0; const put = (look, level, v, b, b0) => {          // b: what is drawn, a body or one of its wheels; b0: the body
      const id = look.number * 3 + level, item = this.pool[used] ??= {}; used++; item.v = v; item.b = b; item.b0 = b0; let k = buckets.get(id); if (!k) buckets.set(id, k = { look, level, items: [] }); k.items.push(item);
    };
    let waits = false;
    for (const v of list) for (const b of v.bodies) {
      if (b.hidden || !v.shown) continue; const m = b.look; if (b.dist < EARLY * k && !m.asked) this.fetch(m);
      if (b.dist < NEAR[0] * k && !m.near) waits = true;
      const level = b.dist < NEAR[0] * k && m.near ? 0 : b.dist < NEAR[1] * k ? 1 : 2;
      put(m, level, v, b, b);
      if (level === 0 && b.dist < WHEELS * k) for (const w of m.wheels) { const l = this.models.get(w.model); if (!l.asked) this.fetch(l); if (l.near) put(l, 0, v, this.wheel(v, b, w), b); }
    }
    const D = this.data, rows = this.rows = [], base = HEAD * WIDTH * 4, most = Math.floor(WIDTH / TEXELS) * ROWS; let n = 0;
    for (const b of buckets.values()) {
      if (!b.items.length) continue; const first = n;
      for (const { v, b: x, b0 } of b.items) {
        if (n === most) throw new Error(`Public transport: more than ${most} bodies near the camera`);
        b0.copy = x === b0 ? n : b0.copy; const w = base + n++ * FLOATS, rear = BIT.tail | (v.braking ? BIT.brake : 0), lamps = b0.both ? BIT.head | rear : b0.lamps === 'off' ? 0 : (b0.lamps === 'head') !== ((v.leg.flags & BACKWARDS) !== 0) ? BIT.head : rear, drawn = b.level === 0 && g.paint?.outside > 0 && g.paint.at(x.pos[0], x.pos[2]) < 0.5 ? BIT.drawn : 0;
        D[w] = x.pos[0] - o[0]; D[w + 1] = x.pos[1]; D[w + 2] = x.pos[2] - o[2]; D[w + 3] = lamps | drawn; for (let i = 0; i < 4; i++) { D[w + 4 + i] = x.quat[i]; D[w + 12 + i] = x.quatWas[i]; }
        D[w + 8] = x.was[0] - o[0]; D[w + 9] = x.was[1]; D[w + 10] = x.was[2] - o[2]; D[w + 11] = v.seed;
        const mx = (b0.head[0] + b0.tail[0]) / 2, mz = (b0.head[2] + b0.tail[2]) / 2, rx = Math.floor(mx / REGION), rn = Math.floor(-mz / REGION), r = g.city.regions.get(rx + ',' + rn), t = b0.turned;
        D[w + 16] = mx / REGION - rx; D[w + 17] = mz / REGION + rn + 1; D[w + 18] = r?.state === 'ready' ? r.layer : -1; D[w + 19] = Math.round((t ? v.left : v.right) * 255) * 256 + Math.round((t ? v.right : v.left) * 255);
      }
      rows.push({ look: b.look, level: b.level, first, n: n - first, items: b.items });
    }
    // table of draws for the common mesh: for each view another choice of levels
    this.draws = 0; const add = (r, near = false) => { const k = this.draws++; if (k >= WIDTH) throw new Error('Public transport: too many draws'); D[k * 4] = r.first; D[k * 4 + 1] = r.level === 0 && near ? r.look.rowNear ?? r.look.row : r.look.row; D[k * 4 + 2] = r.look.unit; return k; };
    const group = (rule) => { const first = this.draws; for (const r of rows) { const l = rule(r); if (l > 0) { const k = add(r); this.starts[k] = r.look.levels[l][0] * 4; this.counts[k] = r.look.levels[l][1]; this.copies[k] = r.n; } } return [first, this.draws - first]; }, body = (r) => !r.look.name.startsWith('bus_wheel');
    this.groups = { main: group((r) => r.level), near: group((r) => (body(r) && r.level < 2 ? 1 : -1)), far: group((r) => (body(r) ? 2 : -1)) };
    this.alone = rows.filter((r) => r.level === 0); for (const r of this.alone) r.draw = add(r, true);
    this.total = n; this.done = !waits && !this.pending; if (!n) return;
    const { gpu } = g, gl = gpu.gl; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, HEAD + Math.ceil(n * TEXELS / WIDTH), gl.RGBA, gl.FLOAT, D);
  }

  // A turning wheel lies over the wheel of the body (pipeline/vehicles/road_wheels.py): its outer face looks to +x of its own frame.
  wheel(v, b, w) {
    const W = (b.wheels ??= new Map()); let x = W.get(w); if (!x) { x = { pos: [0, 0, 0], was: [0, 0, 0], quat: [0, 0, 0, 1], quatWas: [0, 0, 0, 1], new: true }; W.set(w, x); }
    const q = b.quat, [kx, ky, kz] = w.at, p = [kx, kz, -ky], tx = q[1] * p[2] - q[2] * p[1], ty = q[2] * p[0] - q[0] * p[2], tz = q[0] * p[1] - q[1] * p[0];
    for (let i = 0; i < 3; i++) x.was[i] = x.pos[i]; for (let i = 0; i < 4; i++) x.quatWas[i] = x.quat[i];
    x.pos[0] = b.pos[0] + p[0] + 2 * (q[3] * tx + q[1] * tz - q[2] * ty); x.pos[1] = b.pos[1] + p[1] + 2 * (q[3] * ty + q[2] * tx - q[0] * tz); x.pos[2] = b.pos[2] + p[2] + 2 * (q[3] * tz + q[0] * ty - q[1] * tx);
    let steer = 0; if (w.steer) { const i = b.i, y = v.leg.way, dx = y.x[i + 1] - y.x[i], dz = y.z[i + 1] - y.z[i], l = Math.hypot(dx, dz) || 1; steer = Math.max(-0.6, Math.min(0.6, 1.6 * Math.asin(Math.max(-1, Math.min(1, (b.dir[2] * dx - b.dir[0] * dz) / l))))); }
    // the body's turn, then steering and, on the right side, half a turn; then the roll about the axle
    const a = (steer + (kx < 0 ? Math.PI : 0)) / 2, roll = (v.front / w.r % (2 * Math.PI)) * (kx < 0 ? -1 : 1) / 2, sa = Math.sin(a), ca = Math.cos(a), sr = Math.sin(roll), cr = Math.cos(roll), h = [ca * sr, sa * cr, -sa * sr, ca * cr];
    const Q = x.quat; Q[0] = q[3] * h[0] + q[0] * h[3] + q[1] * h[2] - q[2] * h[1]; Q[1] = q[3] * h[1] - q[0] * h[2] + q[1] * h[3] + q[2] * h[0]; Q[2] = q[3] * h[2] + q[0] * h[1] - q[1] * h[0] + q[2] * h[3]; Q[3] = q[3] * h[3] - q[0] * h[0] - q[1] * h[1] - q[2] * h[2];
    if (x.new) { x.new = false; for (let i = 0; i < 3; i++) x.was[i] = x.pos[i]; for (let i = 0; i < 4; i++) x.quatWas[i] = x.quat[i]; }
    return x;
  }

  draw(view) {
    if (!this.total) return;
    const { g, multi } = this, { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', main = view.kind === 'main', u = gpu.use(shadow ? this.prog.depth : this.prog.full), [first, n] = this.groups[main ? 'main' : shadow && view.cascade < 2 ? 'near' : 'far'], { counts, starts, copies } = this;
    if (!shadow) { gpu.bind(UNITS.palette, g.models.palette); gl.uniform1i(u.tPalette, UNITS.palette); gpu.bind(UNITS.sky, g.city.skyVis); gl.uniform1i(u.tSkyVis, UNITS.sky); gl.uniform4f(u.uDoorSize, 0, 0, 0, 0); gl.uniform2f(u.uLeaf, 0, 0); }
    gpu.bind(UNITS.inst, this.tex); gl.uniform1i(u.tInst, UNITS.inst); gl.uniform3f(u.uOrigin, this.origin[0] - view.origin[0], -view.origin[1], this.origin[2] - view.origin[2]);
    if (n) {
      gl.bindVertexArray(this.mesh.vao);
      if (multi) { gl.uniform1i(u.uDraw, first); multi.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, counts, first, this.mesh.type, starts, first, copies, first, n); gpu.stats.draws++; }
      else for (let k = first; k < first + n; k++) { gl.uniform1i(u.uDraw, k); gl.drawElementsInstanced(gl.TRIANGLES, counts[k], this.mesh.type, starts[k], copies[k]); gpu.stats.draws++; }
      for (let k = first; k < first + n; k++) gpu.stats.tris += counts[k] * copies[k] / 3;
    }
    if (main) for (const r of this.alone) {
      const m = r.look, runs = this.runs(view, r); if (!runs.length) continue;
      const open = m.doors.length && r.items.some(({ v }) => v.right > 0.01 || v.left > 0.01), all = () => { for (let i = 0; i < runs.length; i += 2) { gl.uniform1i(u.uSkip, runs[i]); gpu.elements(m.near.count, m.near.type, 0, runs[i + 1]); } }; gl.bindVertexArray(m.near.vao); gl.uniform1i(u.uDraw, r.draw);
      if (open) { for (let i = 0; i < m.doors.length; i++) { this.sill[i * 4] = m.doors[i][0]; this.sill[i * 4 + 1] = m.doors[i][1]; } gl.uniform4fv(this.atDoors ??= gl.getUniformLocation(this.prog.full.p, 'uDoors[0]'), this.sill); gl.uniform4f(u.uDoorSize, ...m.door, m.doors.length); gl.uniform2f(u.uLeaf, 0, m.slide ? 1 : 0); } else gl.uniform4f(u.uDoorSize, 0, 0, 0, 0);
      all(); if (open && m.slide) for (const s of [-1, 1]) { gl.uniform2f(u.uLeaf, s, m.doors[0][1] * 0.94); all(); }
      if (open) gl.uniform2f(u.uLeaf, 0, 0); gl.uniform1i(u.uSkip, 0);
    }
    gl.bindVertexArray(null);
  }

  // Which copies of a row are in the picture -> [first, how many, first, how many ...]: a tram has several bodies of one kind, and most of it is often outside.
  runs(view, r) {
    const out = this.found; out.length = 0; for (let i = 0; i < r.items.length; i++) if (this.inView(view, r.items[i].b0)) { const l = out.length; if (l && out[l - 2] + out[l - 1] === i) out[l - 1]++; else out.push(i, 1); }
    return out;
  }
  inView(view, b) { const x = (b.head[0] + b.tail[0]) / 2, y = b.head[1] + 1.8, z = (b.head[2] + b.tail[2]) / 2; return this.g.models.inside(view, [x, y, z], b.length / 2 + 1.2); }
}
