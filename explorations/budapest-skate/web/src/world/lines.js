// Fences, walls, hedges, railings, handrails, gates, steps and open tracks: everything that runs along a line of the map (docs/LINES.md).
//
// Panels: lines/library.bin (pipeline/lines_panels.py), all kinds in one vertex and one index buffer, two levels of detail.
// Lines:  part "lines" of the near files n_<rx>_<rn>.bin (pipeline/pack_lines.py); lines_build.js sets the panels between their points, tile by tile, when the camera comes near.
//
// All kinds and levels are drawn with one call, as in props.js: the graphics chip fetches the panels from a texture that is filled anew when the camera has moved, and bends each
// between its two points.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { PATTERN } from './models.js';
import { Chunk, SURF } from './collide.js';
import { WORDS, making, solids, edges } from './lines_build.js';
import { hyp } from '../core/math.js';

const REGION = 1024, TILE = 256, OVER = 40;                        // a line belongs to one tile and may reach this far out of it
const WIDTH = 1024, HEAD = 2, TEXELS = WORDS / 4;                  // texture of the panels: texels per row (a multiple of TEXELS is used); rows with the table of draws
const PER_ROW = Math.floor(WIDTH / TEXELS);
const MOVE = 6;                                                    // metres that the camera moves before the lists are made anew
const FARTHEST = 700, SHADOW = 110, SOLID = 80, MS = 0.8;          // metres to the end of the second shadow map; metres round the player in which lines are solid; milliseconds in one frame for making them so
const UNITS = { inst: 2, palette: 1 };
const LOOK = { leaf: 2, wire: 3, old: 4 };                         // `lit` of a solid material, see lines_panels.py

const VS = (multi) => `${multi ? '#extension GL_ANGLE_multi_draw : require\n' : ''}${COMMON}
uniform vec3 uOrigin, uWorld; uniform highp sampler2D tInst; uniform float uUnit; uniform vec4 uKind[KINDS]; uniform vec3 uTints[TINTS];
${multi ? '#define DRAW (gl_DrawID + uDraw)' : '#define DRAW uDraw'}
uniform int uDraw;
in vec3 aPos; in vec2 aOct; in vec2 aUv; in uvec4 aMat;
#ifndef DEPTH_ONLY
out vec3 vN, vT, vLeaf; out vec2 vUv; flat out uint vMat; out vec2 vSky; flat out vec3 vTint; out vec3 vRel; flat out float vSeed;
#endif
void main() {
  vec4 D = texelFetch(tInst, ivec2(DRAW, 0), 0), kind = uKind[int(D.y)]; int k = int(D.x) + gl_InstanceID; ivec2 at = ivec2(k % ${PER_ROW} * ${TEXELS}, k / ${PER_ROW} + ${HEAD});     // kind: end of the post, 1 steps, material of leaves
  vec4 a = texelFetch(tInst, at, 0), b = texelFetch(tInst, at + ivec2(1, 0), 0), c = texelFetch(tInst, at + ivec2(2, 0), 0);
#ifdef DEPTH_ONLY
  if ((aMat.x < 32u && (VEILS & (1u << aMat.x)) != 0u)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }                                 // a veil would throw the shadow of a wall
#endif
  vec3 p = aPos * uUnit; float X = min(p.x, a.w), t = X / a.w, len = length(b.xz), h = b.w, side = p.z * c.x, s = t * len;
  vec2 u = b.xz / len, mitre = (vec2(floor(c.y / 4096.0), mod(c.y, 4096.0)) - 2000.0) * 0.001; vec3 along = vec3(u.x, 0.0, u.y), right = vec3(-u.y, 0.0, u.x);
  s += side * mix(mitre.x, mitre.y, clamp(t, 0.0, 1.0)); float up = p.y * h;
  vec3 q = a.xyz + along * s + right * side + vec3(0.0, up + (X > kind.x ? b.y * t : 0.0), 0.0);
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float f = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -f : f; n.z += n.z >= 0.0 ? -f : f; n = normalize(n);
  vec3 N = along * n.x + vec3(0.0, n.y, 0.0) + right * n.z;
  if (float(aMat.x) == kind.z) {                                   // hedges and ivy: an uneven surface that goes on from panel to panel
    vec3 w = q + uWorld; float lump = vnoise(w.xz * 1.1 + w.y * 0.7) * 0.6 + vnoise(w.zx * 2.9 + w.y * 2.3) * 0.4 - 0.5; q += N * lump * 0.30 * min(c.x, 1.0) * smoothstep(-0.05, 0.25, up);
  }
  q += uOrigin; gl_Position = vVP * vec4(q, 1.0);
#ifndef DEPTH_ONLY
  vec3 m = abs(n); float walk = c.w + s;                           // pattern: metres along the line, up and across, so that it runs on over the joints
  vUv = m.y > 0.9 ? (kind.y > 0.5 ? vec2(side, walk) : vec2(walk, side)) : m.x > m.z ? vec2(side, up) : vec2(walk, m.y > 0.2 ? aUv.y * 0.01 : up);
  vec3 T = m.y > 0.9 ? (kind.y > 0.5 ? vec3(0, 0, 1) : vec3(1, 0, 0)) : m.x > m.z ? vec3(0, 0, 1) : vec3(1, 0, 0);
  float look = c.z, tint = mod(look, 256.0), sky = mod(floor(look / 256.0), 256.0) / 255.0;
  vN = N; vT = along * T.x + right * T.z; vMat = aMat.x; vSky = vec2(float(aMat.y) / 255.0 * sky, up); vTint = uTints[int(tint)]; vRel = q; vSeed = floor(look / 65536.0) / 255.0; vLeaf = q - uOrigin + uWorld;
#endif
}`;

const FS = `${COMMON}${GBUFFER_OUT}
#define ROW uRow
uniform int uRow;
${PATTERN}
in vec3 vN, vT, vLeaf; in vec2 vUv; flat in uint vMat; in vec2 vSky; flat in vec3 vTint; in vec3 vRel; flat in float vSeed;

// Leaves about 4 cm long: each cell of a grid holds one that leans its own way.  -> tone 0..1, depth between the leaves 0..1, lean
vec4 leaves(vec2 uv, float size) {
  vec2 g = uv / size, i = floor(g), best = vec2(9.0), id = vec2(0.0), d = vec2(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 c = i + vec2(x, y), r = vec2(hash12(c + 3.7), hash12(c + 17.3)), o = c + 0.15 + 0.7 * r - g; float a = 6.2832 * hash12(c + 41.0); vec2 e = vec2(o.x * cos(a) + o.y * sin(a), (o.y * cos(a) - o.x * sin(a)) * 1.7); float l = dot(e, e);
    if (l < best.x) { best = vec2(l, best.x); id = r; d = o; } else best.y = min(best.y, l);
  }
  return vec4(id.x, saturate(best.x * 1.35), (id - 0.5) * 1.6 - d * 0.5);
}
void main() {
  Mat m = material(vMat); Surface s = surface(); vec3 N = normalize(vN), T = normalize(vT - N * dot(vT, N)), B = cross(N, T); vec2 dx = dFdx(vUv), dy = dFdy(vUv); float px = max(length(dx), length(dy));
  s.normal = N; s.sky = openness(vSky.x, N.y); float look = m.kind == 0 ? m.lit : 0.0;
  if (m.pattern == 12) {                                           // holes between bars; from afar a veil that lets as much through as they do
    vec2 g = look == ${LOOK.wire.toFixed(1)} ? vec2(vUv.x + vUv.y, vUv.x - vUv.y) * 0.70711 : vUv, f = abs(fract(g / m.size + 0.5) - 0.5) * m.size; float solid = min(f.x, f.y) < m.line * 0.5 ? 1.0 : 0.0;
    float share = saturate(m.line / m.size.x + m.line / m.size.y);
    if (mix(solid, step(ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)), share), saturate(px / m.size.x * 2.0)) < 0.5) discard;
    m.pattern = 0;
  }
  if (look == ${LOOK.leaf.toFixed(1)}) {
    vec2 uv = vec2(vUv.x, vLeaf.y) + (abs(N.y) > 0.6 ? vec2(0.0, vUv.y) : vec2(0.0)); float near = saturate(1.6 - px / 0.014);
    vec4 a = leaves(uv, 0.036); float lump = vnoise(vLeaf.xz * 3.1 + vLeaf.y * 2.7), old = vnoise(vLeaf.xz * 0.23 + 7.0), tuft = vnoise(uv * 9.0) * 0.6 + vnoise(uv * 23.0) * 0.4;
    if (near > 0.0 && a.y > 0.62 + 0.5 * abs(dot(N, normalize(vRel))) ) discard;                                                         // the outline is torn
    vec3 c = mix(m.c2, m.c, 0.45 + 0.55 * lump); c = mix(c, m.c3, mix(0.12, smoothstep(0.55, 1.0, a.x) * 0.55, near)); c *= mix(0.72, 1.15 - 0.85 * a.y, near) * (0.55 + 0.9 * tuft) * (0.82 + 0.36 * old);
    c = mix(c, c * vec3(1.25, 0.92, 0.62) + 0.012, 0.5 * (1.0 - uSeason.x) + 0.25 * uSeason.y);                                          // winter: privet turns brownish and thin
    s.albedo = c; s.rough = 0.62; s.model = MODEL_FOLIAGE; s.ao = mix(0.66, 1.0 - 0.7 * a.y, near) * mix(0.55, 1.0, smoothstep(0.0, 0.5, vSky.y)) * (0.7 + 0.3 * lump);
    s.normal = normalize(N + (T * a.z + B * a.w) * near * 0.8 + (T * (lump - 0.5) + B * (old - 0.5)) * 0.5 + (T * (tuft - 0.5) - B * (vnoise(uv * 11.0 + 5.0) - 0.5)) * 0.9);
  } else {
    applyPattern(s, m, vUv, T, B, px); s.albedo = mix(s.albedo, s.albedo * vTint * 2.0, m.tint);
    float foot = smoothstep(0.35, 0.0, vSky.y + 0.25 * vnoise(vUv * vec2(1.7, 0.6)) - 0.12);                                            // splashed dirt at the foot
    s.albedo *= mix(0.74, 1.0, smoothstep(0.05, 0.55, vSky.x + 0.25 * vnoise(vUv * 0.8)));
    if (m.pattern == 0 && m.metal > 0.0) foot *= 0.3;
    s.albedo = mix(s.albedo, s.albedo * vec3(0.66, 0.63, 0.57), foot * 0.7);
    if (look == ${LOOK.old.toFixed(1)}) {                                                                                                // old walls: streaks below the coping, moss where it stays wet
      float streak = vnoise(vec2(vUv.x * 4.3, vUv.y * 0.35 + vSeed * 9.0)), moss = smoothstep(0.62, 0.86, vnoise(vUv * 0.7 + 3.0) * 0.55 + vnoise(vUv * 5.1) * 0.25 + foot * 0.45);
      s.albedo *= 1.0 - 0.28 * smoothstep(0.55, 0.9, streak); s.albedo = mix(s.albedo, vec3(0.075, 0.085, 0.040), moss * 0.55);
    }
  }
  writeSurface(s);
}`;

export class Lines {
  name = 'lines'; late = 1;

  constructor(g) { this.g = g; this.regions = new Map(); this.at = [1e9, 0, 1e9]; this.table = []; this.lists = null; this.solid = null; this.job = null; this.tile = null; this.total = 0; this.done = true; }

  async init(g) {
    const { gpu } = g, gl = gpu.gl, multi = this.multi = gpu.ext.multi ?? null, attribs = { aPos: 0, aOct: 1, aUv: 2, aMat: 3 }, { meta, arrays: a } = await load(DATA + 'lines/library.bin'), s = 16;
    this.kinds = meta.kinds; this.unit = meta.unit; this.palette = meta.palette;
    const veils = meta.palette.reduce((m, p, i) => (p.pattern === 12 ? m | 1 << i : m), 0) >>> 0, defines = { KINDS: this.kinds.length, TINTS: meta.tints.length, VEILS: veils + 'u' };
    this.prog = { full: gpu.program('lines', VS(multi), FS, { attribs, defines }), depth: gpu.program('linesDepth', VS(multi), 'void main() {}', { attribs, defines: { ...defines, DEPTH_ONLY: 1 } }) };
    const leaf = meta.palette.findIndex((p) => p.kind === 0 && p.lit === LOOK.leaf);
    this.uKind = new Float32Array(this.kinds.flatMap((k) => [k.post, k.stepped ? 1 : 0, leaf, 0])); this.uTints = new Float32Array(meta.tints.flat());
    const vb = gpu.buffer(a.v), ib = gpu.buffer(a.i, gl.ELEMENT_ARRAY_BUFFER); this.type = a.i instanceof Uint32Array ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT; this.size = a.i.BYTES_PER_ELEMENT;
    this.vao = gpu.vao([{ loc: 0, size: 3, type: gl.SHORT, stride: s, buffer: vb }, { loc: 1, size: 2, type: gl.BYTE, stride: s, offset: 6, buffer: vb }, { loc: 2, size: 2, type: gl.SHORT, stride: s, offset: 8, buffer: vb }, { loc: 3, size: 4, type: gl.UNSIGNED_BYTE, stride: s, offset: 12, integer: true, buffer: vb }], ib);
    this.rows = 32; this.make(); g.nearby.on(this);
  }

  ready(g) { this.row = g.models.addPalette(this.palette); this.surfaces = this.kinds.map((k) => (k.stepped ? SURF.ground + g.city.index.ground.stairs : /^(wall|retain|rampart|cheek|noise|jersey)/.test(k.name) ? SURF.wall : SURF.prop + 255)); }

  make() {                                                         // texture for the panels; grows when there are more of them
    const { gpu } = this.g, gl = gpu.gl; if (this.tex) gpu.free(this.tex);
    this.capacity = this.rows * PER_ROW; this.tex = gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: this.rows + HEAD, filter: gl.NEAREST, bytes: 16 }); this.data = new Float32Array(WIDTH * (this.rows + HEAD) * 4);
  }

  add(key, region, meta, a) {                                      // from nearby.js; meta.lines: [first line, lines, first point, points] of the 16 tiles
    if (!a.lh) { console.error(`Near file of region ${key} is older than pack_lines.py: no fences and steps there`); return; }
    this.regions.set(key, { ...region, lh: a.lh, lp: a.lp, lk: a.lk, tiles: meta.lines, made: new Array(16).fill(null) }); this.at[0] = 1e9;
  }
  remove(key) { this.regions.delete(key); this.at[0] = 1e9; }

  update(g) {
    const p = g.cam.pos; this.done = this.build(p, g.tool ? Infinity : performance.now() + MS);
    const moved = hyp(p[0] - this.at[0], p[1] - this.at[1], p[2] - this.at[2]) > MOVE; if (moved) { this.at = [...p]; this.fill(p); }
    if (!moved || g.tool) this.collide(g);                         // not both in one frame
  }

  // Sets the panels of the tiles within sight, the nearest first, until the time is over.  -> true when none is left
  build(p, end) {
    for (;;) {
      if (!this.tile) {
        let best = null, d = Infinity; this.each(p, FARTHEST, (r, t, away) => { if (!r.made[t] && away < d) { best = [r, t]; d = away; } }); if (!best) return true;
        const [r, t] = best; this.tile = { r, t, job: making(this.kinds, r, ...r.tiles[t].slice(0, 3)) };
      }
      const { r, t, job } = this.tile; let s; do s = job.next(); while (!s.done && performance.now() < end); if (!s.done) return false;
      r.made[t] = s.value; this.tile = null; this.at[0] = 1e9; if (performance.now() >= end) return false;
    }
  }

  each(p, reach, f) {                                              // tiles with lines within reach of a place
    for (const r of this.regions.values()) for (let t = 0; t < 16; t++) {
      if (!r.tiles[t][1]) continue;
      const tx = r.rx * REGION + (t % 4 + 0.5) * TILE, tz = -(r.rn * REGION + (Math.floor(t / 4) + 0.5) * TILE), away = Math.max(Math.abs(tx - p[0]), Math.abs(tz - p[2])) - TILE / 2 - OVER; if (away < reach) f(r, t, away);
    }
  }

  // Sorts all panels within sight into lists by kind and level of detail, and sends them to the graphics chip.
  fill(p) {
    const { kinds } = this, n = kinds.length, q = this.g.renderer.q.near / 170, near = kinds.map((k) => (k.near * q) ** 2), far = kinds.map((k) => (k.levels[1][1] ? Math.min(k.far * q, FARTHEST) : k.near * q) ** 2), counts = new Uint32Array(n * 3), found = [];
    const origin = this.origin = [Math.round(p[0] / 64) * 64, 0, Math.round(p[2] / 64) * 64];
    this.each(p, FARTHEST, (r, t) => {
      const m = r.made[t]; if (!m) return;
      const x = r.cx - p[0], z = r.cz - p[2], { D, K } = m;
      for (let i = 0, o = 0; i < m.n; i++, o += WORDS) {
        const dx = D[o] + D[o + 4] * 0.5 + x, dz = D[o + 2] + D[o + 6] * 0.5 + z, dy = D[o + 1] - p[1], d = dx * dx + dy * dy + dz * dz, k = K[i]; if (d > far[k]) continue;
        const b = k * 3 + (d < near[k] ? 0 : d < SHADOW * SHADOW ? 1 : 2); counts[b]++; found.push(r, m, o, b);
      }
    });
    const total = found.length / 4; while (total > this.capacity) { this.rows *= 2; this.make(); }
    const start = new Uint32Array(n * 3); for (let b = 1; b < n * 3; b++) start[b] = start[b - 1] + counts[b - 1];
    const next = start.slice(), T = this.data, base = HEAD * WIDTH * 4;
    for (let f = 0; f < found.length; f += 4) {
      const r = found[f], { D } = found[f + 1], i = found[f + 2], c = next[found[f + 3]]++, o = base + (Math.floor(c / PER_ROW) * WIDTH + c % PER_ROW * TEXELS) * 4;
      for (let j = 0; j < WORDS; j++) T[o + j] = D[i + j];
      T[o] += r.cx - origin[0]; T[o + 2] += r.cz - origin[2];
    }
    // table of draws: first panel and kind; then the lists for the views
    this.table = []; const put = (b, level) => { const [first, count] = kinds[Math.floor(b / 3)].levels[level]; if (!counts[b] || !count) return; T.set([start[b], Math.floor(b / 3), 0, 0], this.table.length * 4); this.table.push([count, first * this.size, counts[b]]); };
    const list = (rule) => { const first = this.table.length; for (let b = 0; b < n * 3; b++) { const l = rule(kinds[Math.floor(b / 3)], b % 3); if (l >= 0) put(b, l); } return [first, this.table.length - first]; };
    this.lists = { main: list((k, b) => Math.min(b, 1)), shadow: [list((k, b) => (b || k.shade < 1 ? -1 : 0)), list((k, b) => (b > 1 || k.shade < 1 ? -1 : b)), list((k) => (k.shade < 2 ? -1 : 1)), null] };
    const { gpu } = this.g, gl = gpu.gl, rows = HEAD + Math.ceil(total / PER_ROW); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, rows, gl.RGBA, gl.FLOAT, T.subarray(0, rows * WIDTH * 4)); this.total = total;
  }

  draw(g, view) {
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', list = view.kind === 'probe' ? null : shadow ? this.lists?.shadow[view.cascade] : this.lists?.main; if (!list || !list[1]) return;
    const u = gpu.use(shadow ? this.prog.depth : this.prog.full), [first, n] = list, rows = this.table.slice(first, first + n), o = this.origin;
    if (u.tPalette) { gpu.bind(UNITS.palette, g.models.palette); gl.uniform1i(u.tPalette, UNITS.palette); gl.uniform1i(u.uRow, this.row); gl.uniform3fv(u.uTints, this.uTints); }
    gpu.bind(UNITS.inst, this.tex); gl.uniform1i(u.tInst, UNITS.inst); gl.uniform1f(u.uUnit, this.unit); gl.uniform4fv(u.uKind, this.uKind);
    gl.uniform3f(u.uOrigin, o[0] - view.origin[0], -view.origin[1], o[2] - view.origin[2]); gl.uniform3f(u.uWorld, o[0], 0, o[2]); gl.bindVertexArray(this.vao);
    if (this.multi) { gl.uniform1i(u.uDraw, first); this.multi.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, rows.map((r) => r[0]), 0, this.type, rows.map((r) => r[1]), 0, rows.map((r) => r[2]), 0, n); gpu.stats.draws++; }
    else rows.forEach((r, i) => { gl.uniform1i(u.uDraw, first + i); gl.drawElementsInstanced(gl.TRIANGLES, r[0], this.type, r[1], r[2]); gpu.stats.draws++; });
    gpu.stats.tris += rows.reduce((s, r) => s + r[0] * r[2] / 3, 0); gl.bindVertexArray(null);
  }

  // Lines near the player as thin boxes of the collision world, and the edges one can slide along; made anew every 25 m, a little in each frame.
  collide(g) {
    if (!g.solid) return;
    const p = g.player?.pos ?? g.cam.pos, state = this.regions.size + (this.done ? 0 : 0.5);
    if (!this.job && !(this.solid && hyp(p[0] - this.solid[0], p[2] - this.solid[1]) < 25 && this.solid[2] === state)) { this.solid = [p[0], p[2], state]; this.job = this.around(g, [...p]); }
    if (this.job) { const end = g.tool ? Infinity : performance.now() + MS; let r; do r = this.job.next(); while (!r.done && performance.now() < end); if (r.done) this.job = null; }
  }

  * around(g, p) {
    const tri = [], surf = [], list = [], todo = []; this.each(p, SOLID, (r, t) => { if (r.made[t]) todo.push([r, r.made[t]]); });
    for (const [r, m] of todo) for (let i = 0, o = 0; i < m.n; i++, o += WORDS) {
      if ((m.D[o] + r.cx - p[0]) ** 2 + (m.D[o + 2] + r.cz - p[2]) ** 2 > SOLID * SOLID) continue;
      const k = this.kinds[m.K[i]]; solids(k, m.D, o, r.cx, r.cz, tri); edges(k, m.D, o, r.cx, r.cz, list); while (surf.length < tri.length / 9) surf.push(this.surfaces[m.K[i]]);
      if (i % 64 === 63) yield;
    }
    yield;
    if (tri.length) g.solid.world.add('lines', yield* Chunk.slices(new Float32Array(tri), new Uint16Array(surf), true)); else g.solid.world.remove('lines');
    yield;
    if (g.edges) { g.edges.remove('lines'); if (list.length) g.edges.add('lines', list); }
  }
}
