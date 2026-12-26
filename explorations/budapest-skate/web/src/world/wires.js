// Overhead wires of trams, trolleybuses and railways with everything that holds them, and the wires of the lamps that hang over the street (docs/WIRES.md).
//
// Data: part "wires" of the near files (pipeline/pack_wires.py): straight or sagging pieces of round things, 16 bytes each.  They lie in one texture for each region, and the
// vertex shader makes the corners from it, so a region is one draw.
//
//   drawAfter   everything thinner than about a pixel: a strip that faces the camera and is blended over the lit picture with the share of the pixel that the wire covers.
//               Its motion goes into the velocity buffer, because a wire has no depth there and the temporal filter would take it for a part of the sky and wipe it out.
//   draw        bars, insulators and clamps near the camera as real geometry, also in the shadow maps.  In the pencil world (play mode) the wires as well,
//               one pixel wide: the pencil only sees what is in the G-buffer.
import { COMMON, GBUFFER_OUT, LIGHT, SHADOW } from '../core/glsl.js';
import { boxVisible } from '../core/math.js';
import { SKY_LOOKUP, HAZE_LOOKUP } from '../render/sky.js';

export const OVER = 40; const REGION = 1024, TILE = 256;                        // a piece belongs to the tile of its middle and may reach this far out of it
export const WORDS = 8; const ROW = 512;                                        // texels in a row of the texture, two for each piece; 16-bit numbers of a piece
const FAR = 500, FADE = 380;                                       // metres where the last wire is gone, where they begin to fade
const BENDS = 8, SIDES = 6;                                        // straight parts of a sagging wire; sides of a round bar
const BAR_CORNERS = SIDES * 6 + (SIDES - 2) * 6;                   // the jacket and two ends
const STRONG = 2.4;                                                // a wire is drawn as dark as if so many hung side by side: on a photograph the lens and its sharpening do the same, and the true share looks too faint
const SOLID = 1.3;                                                 // from this many pixels on a bar is real geometry
const EDGE = { reach: 70, move: 18, parts: 4, lowest: 4 };         // edges to slide on: metres round the player, metres until they are made anew, pieces of a sagging wire
const SLIDE = new Set([0, 1, 3, 5]);                               // kinds that can be slid on
const RODS = 16;                                                   // kinds from here on are bars

// radius (mm), colour (sRGB), roughness, metalness, ribs per metre
export const KINDS = {
  0: [6.5, 0x5a4b41, 0.38, 0.6, 0], 1: [5.5, 0x4b463f, 0.5, 0.45, 0], 2: [3.0, 0x504c46, 0.5, 0.4, 0], 3: [4.5, 0x5a5e5f, 0.45, 0.5, 0], 4: [12, 0x17181a, 0.55, 0, 0], 5: [4.0, 0x565a5b, 0.45, 0.5, 0],
  16: [30, 0x6b7272, 0.5, 0.25, 0], 17: [21, 0x6b7272, 0.5, 0.25, 0], 18: [55, 0x4a281a, 0.22, 0, 14], 19: [21, 0x2b2320, 0.35, 0, 22], 20: [15, 0x4a4238, 0.5, 0.4, 0], 21: [32, 0x6d766f, 0.55, 0.15, 0], 22: [14, 0x6d766f, 0.55, 0.15, 0], 23: [12, 0x70767a, 0.45, 0.4, 0],
};
const COUNT = 24, THICKEST = 2 * Math.max(...Object.values(KINDS).map((k) => k[0])) / 1000;       // metres

// One piece, and what both kinds of vertex shader need.  uPixel: metres per pixel of the drawn picture at 1 m.
const PIECE = `
uniform highp usampler2D tWires; uniform vec3 uOrigin, uEye; uniform float uPixel; uniform vec4 uKind[${COUNT}], uColour[${COUNT}];
float s16(uint v) { return float(int(v << 16u) >> 16); }
vec3 A, B; float Sag, Radius, Sky; int Kind;
void piece(int k) {
  ivec2 at = ivec2(k % ${ROW / 2} * 2, k / ${ROW / 2}); uvec4 p = texelFetch(tWires, at, 0), q = texelFetch(tWires, at + ivec2(1, 0), 0);
  A = vec3(s16(p.x) * 0.02, float(p.z) * 0.01, s16(p.y) * 0.02) + uOrigin; B = vec3(s16(p.w) * 0.02, float(q.y) * 0.01, s16(q.x) * 0.02) + uOrigin;
  Kind = int(q.z & 255u); Sag = float(q.z >> 8u) * 0.01; Sky = float(q.w & 255u) / 255.0; Radius = uKind[Kind].x;
}
bool solid() { return Kind >= ${RODS} && 2.0 * Radius > ${SOLID} * uPixel * length((A + B) * 0.5 - uEye); }        // a bar near enough to be real geometry
`;

// Strips that face the camera.  WIDE: pixels added on each side.
const STRIP_VS = `${COMMON}${PIECE}
uniform int uParts; uniform float uWide;
out vec3 vRel; out vec3 vAlong; out float vOff; flat out int vKind; flat out float vSky;
void main() {
  int per = uParts * 6, k = gl_VertexID / per, v = gl_VertexID % per, c = v % 6; piece(k);
  if (solid()) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float t = (float(v / 6) + (c == 1 || c == 2 || c == 4 ? 1.0 : 0.0)) / float(uParts), side = c == 0 || c == 1 || c == 3 ? -1.0 : 1.0;
  vec3 d = B - A, p = A + d * t; p.y -= 4.0 * Sag * t * (1.0 - t); d.y -= 4.0 * Sag * (1.0 - 2.0 * t);
  vec3 u = cross(p, d); float l = length(u); u = l > 1e-5 ? u / l : vec3(0.0, 1.0, 0.0);
  float w = max((vVP * vec4(p, 1.0)).w, 0.0); vOff = side * (Radius + uWide * uPixel * w);
  vRel = p + u * vOff; vAlong = d; vKind = Kind; vSky = Sky; gl_Position = vVP * vec4(vRel, 1.0);
}`;

// Share of a pixel that a wire covers whose middle lies vOff metres away: exact for a square pixel along the wire.
const COVER = `
in vec3 vRel; in vec3 vAlong; in float vOff; flat in int vKind; flat in float vSky; uniform vec4 uKind[${COUNT}], uColour[${COUNT}]; uniform float uPixel;
float cover(float px, float r) { float a = clamp(min(vOff + 0.5 * px, r) - max(vOff - 0.5 * px, -r), 0.0, px) / px; return 1.0 - pow(1.0 - a, ${STRONG}); }
float fade() { return 1.0 - smoothstep(${FADE}.0, ${FAR}.0, length(vRel)); }
`;
// How real the place is in the play mode: 1 is a street in full colour under a coloured sky.
const PAINTED = `
uniform sampler2D tFine; uniform float uSkyReal;
float painted() { return uPaint.w <= 0.0 ? 1.0 : uSkyReal * smoothstep(0.7, 0.9, texture(tFine, (vRel.xz + uCam.xz) * uPaint.z).g); }
`;

const BLEND_FS = (lamps) => `${COMMON}${LIGHT}${SHADOW}${COVER}${PAINTED}
uniform vec4 uSunSky; layout(location = 0) out vec4 o;
${SKY_LOOKUP}${HAZE_LOOKUP}${lamps}
void main() {
  float px = uPixel / gl_FragCoord.w, r = uKind[vKind].x, a = cover(px, r) * fade() * painted(); if (a < 0.004) discard;
  float dist = length(vRel), rough = uKind[vKind].y, metal = uKind[vKind].z, spread = saturate(px / (2.0 * r)); vec3 v = -vRel / dist, t = normalize(vAlong), f = normalize(v - t * dot(v, t)), side = cross(t, f), l = uSunDir.xyz, h = normalize(l + v), albedo = uColour[vKind].rgb;
  if (dot(side, cross(vRel, t)) < 0.0) side = -side;
  vec3 world = vRel + uCam.xyz, sun = uSunCol.rgb * sunShadow(vRel, l, dist, ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)), 2) * uFog2.w, down = uSunCol.rgb * uFog2.w * max(l.y, 0.0), c = vec3(0.0);
  vec3 diff = albedo * (1.0 - metal), f0 = mix(vec3(0.04), albedo, metal); float al = max(rough * rough, 0.02), here = clamp(vOff / r, -0.98, 0.98);
  for (int i = -1; i <= 1; i++) {                                  // near: the round surface at this place; far: the mean of what the wire shows.  A thin round mirror shows a lamp even when it is behind: hence -n
    float u = clamp(mix(here + float(i) * 0.1, float(i) * 0.75, spread), -0.98, 0.98); vec3 n = side * u + f * sqrt(1.0 - u * u); float nl = saturate(dot(n, l)), nv = max(dot(n, v), 0.05);
    vec3 amb = skyIrradiance(n) * vSky + (skyIrradiance(vec3(0, 1, 0)) * vSky + down * mix(0.25, 0.8, vSky)) * mix(0.17, 0.55, uWeather.y) * (0.5 - 0.5 * n.y) + streetLight(n, l, down, vSky);
    c += diff * (sun * nl + amb) + f0 * (amb * 0.8 + sun * PI * min(D_GGX(al, saturate(dot(n, h))) * V_SmithFast(al, nv, nl), 12.0) * nl);
    ${lamps ? 'c += (diff + f0) * lampLight(world, n) + f0 * 0.5 * lampLight(world, -n);' : ''}
  }
  vec4 air = airBetween(vRel / dist, dist); o = vec4((c / 3.0 * air.a + air.rgb) * a, a);
}`;

// Motion of the wires on the screen, where they decide the look of a pixel: before the sky always, before a house only where they cover much of it.
const MOTION_FS = `${COMMON}${COVER}${PAINTED}
uniform highp sampler2D tDepth; layout(location = 0) out vec2 o;
void main() {
  float d = texelFetch(tDepth, ivec2(gl_FragCoord.xy), 0).r, w = 1.0 / gl_FragCoord.w, a = min(${STRONG * 2} * uKind[vKind].x / (uPixel * w), 1.0) * fade() * painted();
  if (d == SKY_DEPTH ? a < 0.03 : a < 0.4 || w > viewZ(d)) discard;
  vec4 n = uVPNow * vec4(vRel, 1.0), q = uVPPrev * vec4(vRel, 1.0); o = (n.xy / n.w - q.xy / q.w) * 0.5;
}`;

const SURFACE = `
void bar(vec3 n, int k, float sky, float ribs) {
  Surface s = surface(); s.albedo = uColour[k].rgb * ribs; s.normal = n; s.rough = uKind[k].y; s.metal = uKind[k].z; s.sky = sky; s.ao = ribs; s.bare = 0.6; writeSurface(s);
}`;
// The same strips for the pencil: a line of full strength.  Thin things far away would fill the sheet with lines, so of the droppers and ropes only the near ones are drawn.
const PENCIL_FS = `${COMMON}${GBUFFER_OUT}${COVER}${PAINTED}${SURFACE}
void main() {
  float w = 1.0 / gl_FragCoord.w, r = uKind[vKind].x; if (abs(vOff) > max(r, 0.5 * uPixel * w) || painted() > 0.5 || w > (vKind == 2 || vKind >= ${RODS} ? 45.0 : vKind == 0 ? 130.0 : 70.0)) discard;
  vec3 t = normalize(vAlong), v = -normalize(vRel); bar(normalize(v - t * dot(v, t)), vKind, vSky, 1.0);
}`;

const BAR_VS = `${COMMON}${PIECE}
#ifndef DEPTH_ONLY
out vec3 vN; out float vS; flat out int vKind; flat out float vSky;
#endif
void main() {
  int k = gl_VertexID / ${BAR_CORNERS}, v = gl_VertexID % ${BAR_CORNERS}, side, end; piece(k);
  if (!solid()) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  bool cap = v >= ${SIDES * 6}; int c = v % 6;
  if (!cap) { side = v / 6 + (c == 1 || c == 2 || c == 4 ? 1 : 0); end = c == 2 || c == 4 || c == 5 ? 1 : 0; }
  else { int f = (v - ${SIDES * 6}) / 3, g = (v - ${SIDES * 6}) % 3; end = f / ${SIDES - 2}; f %= ${SIDES - 2}; side = g == 0 ? 0 : (g == 1) == (end == 1) ? f + 1 : f + 2; }
  vec3 d = B - A; float l = length(d); d /= l; vec3 x = normalize(abs(d.y) > 0.9 ? cross(d, vec3(1, 0, 0)) : cross(d, vec3(0, 1, 0))), y = cross(d, x); float a = float(side) * ${(2 * Math.PI / SIDES).toFixed(6)};
  vec3 n = x * cos(a) + y * sin(a), p = (end == 1 ? B : A) + n * Radius; gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vN = cap ? (end == 1 ? d : -d) : n; vS = float(end) * l; vKind = Kind; vSky = Sky;
#endif
}`;
const BAR_FS = `${COMMON}${GBUFFER_OUT}
in vec3 vN; in float vS; flat in int vKind; flat in float vSky; uniform vec4 uKind[${COUNT}], uColour[${COUNT}];${SURFACE}
void main() {
  float f = uKind[vKind].w, w = f > 0.0 ? 0.5 + 0.5 * cos(vS * f * 2.0 * PI) : 1.0;                     // sheds of an insulator
  bar(normalize(vN), vKind, vSky, mix(1.0, 0.35 + 0.65 * w, saturate(1.5 - fwidth(vS) * f * 3.0)));
}`;

const pixel = (g) => 2 * Math.tan(g.cam.fov / 2) / g.renderer.h;       // metres that one pixel of the drawn picture covers at a distance of 1 m

export class Wires {
  name = 'wires'; late = true;

  constructor(g) { this.g = g; this.regions = new Map(); this.at = null; this.dirty = false; this.done = true; }

  init(g) {
    const { gpu } = g, lamps = g.lamps?.glsl ?? '';
    this.p = {
      blend: gpu.program('wires', STRIP_VS, BLEND_FS(lamps)), motion: gpu.program('wiresMotion', STRIP_VS, MOTION_FS), pencil: gpu.program('wiresPencil', STRIP_VS, PENCIL_FS),
      bars: gpu.program('wireBars', BAR_VS, BAR_FS), depth: gpu.program('wireBarsDepth', BAR_VS, 'void main() {}', { defines: { DEPTH_ONLY: 1 } }),
    };
    const linear = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); this.kind = new Float32Array(COUNT * 4); this.colour = new Float32Array(COUNT * 4);
    for (const [k, [r, c, rough, metal, ribs]] of Object.entries(KINDS)) { this.kind.set([r / 1000, rough, metal, ribs], k * 4); this.colour.set([c >> 16, c >> 8 & 255, c & 255].map((v) => linear(v / 255)), k * 4); }
    g.nearby.on(this);
  }

  add(key, region, meta, a) {                                      // from nearby.js; meta.wires: [first piece, sagging, straight, bars, lowest, highest] of the 16 tiles
    if (!a.ww) { console.error(`Near file of region ${key} is older than pack_wires.py: no overhead wires there`); return; }
    const { gpu } = this.g, gl = gpu.gl, n = a.ww.length / WORDS; if (!n) return;
    const rows = Math.ceil(n * 2 / ROW), full = new Uint16Array(rows * ROW * 4); full.set(a.ww);
    const tex = gpu.texture({ format: gl.RGBA16UI, w: ROW, h: rows, filter: gl.NEAREST });
    gl.bindTexture(gl.TEXTURE_2D, tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, ROW, rows, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, full);
    const tiles = meta.wires.map(([first, sagging, straight, bars, lo, hi], t) => {
      const x = region.rx * REGION + t % 4 * TILE, z = -(region.rn * REGION + (Math.floor(t / 4) + 1) * TILE);
      return { first, sagging, straight, bars, box: [x - OVER, lo * 0.01 - 1, z - OVER, x + TILE + OVER, hi * 0.01 + 1, z + TILE + OVER] };
    });
    this.regions.set(key, { ...region, tex, tiles, ww: a.ww }); this.dirty = true;
  }
  remove(key) { const r = this.regions.get(key); if (r) { this.g.gpu.free(r.tex); this.regions.delete(key); this.dirty = true; } }

  resize(g, r) { if (this.over) g.gpu.gl.deleteFramebuffer(this.over); this.over = g.gpu.target([r.t.vel]); }

  // Draws the visible tiles of every region with one call.  pick(tile) -> [[first piece, pieces, corners of a piece]] of those within `far` metres
  each(g, view, far, u, pick, setup) {
    const { gpu } = g, gl = gpu.gl, eye = g.cam.pos, o = view.origin; let any = false;
    for (const r of this.regions.values()) {
      const runs = new Map();
      for (const t of r.tiles) {
        const b = t.box, away = Math.hypot(Math.max(b[0] - eye[0], 0, eye[0] - b[3]), Math.max(b[2] - eye[2], 0, eye[2] - b[5]));
        if (away > far || !boxVisible(view.planes, b[0] - o[0], b[1] - o[1], b[2] - o[2], b[3] - o[0], b[4] - o[1], b[5] - o[2]) || view.hidden?.(...b)) continue;
        for (const [first, n, parts] of pick(t)) if (n) { const l = runs.get(parts) ?? runs.set(parts, { first: [], count: [], n: 0 }).get(parts); l.first.push(first); l.count.push(n); l.n += n; }
      }
      if (!runs.size) continue;
      if (!any) {
        any = true; setup(); gl.bindVertexArray(gpu.emptyVao); gl.uniform4fv(u.uKind, this.kind); if (u.uColour) gl.uniform4fv(u.uColour, this.colour);
        gl.uniform1i(u.tWires, 0); gl.uniform1f(u.uPixel, pixel(g)); gl.uniform3f(u.uEye, eye[0] - o[0], eye[1] - o[1], eye[2] - o[2]);
      }
      gpu.bind(0, r.tex); gl.uniform3f(u.uOrigin, r.cx - o[0], -o[1], r.cz - o[2]);
      for (const [parts, l] of runs) {
        const per = parts ? parts * 6 : BAR_CORNERS, first = l.first.map((v) => v * per), count = l.count.map((v) => v * per); if (parts) gl.uniform1i(u.uParts, parts);
        if (gpu.ext.multi) gpu.ext.multi.multiDrawArraysWEBGL(gl.TRIANGLES, first, 0, count, 0, first.length); else first.forEach((f, i) => gl.drawArrays(gl.TRIANGLES, f, count[i]));
        gpu.stats.draws += gpu.ext.multi ? 1 : first.length; gpu.stats.tris += l.n * per / 3;
      }
    }
    if (any) gl.bindVertexArray(null);
    return any;
  }

  strips(g, view, u, wide, setup) {
    const { gl } = g.gpu; gl.disable(gl.CULL_FACE);
    this.each(g, view, FAR, u, (t) => [[t.first, t.sagging, BENDS], [t.first + t.sagging, t.straight + t.bars, 1]], () => { gl.uniform1f(u.uWide, wide); this.paint(g, u); setup?.(); });
    gl.enable(gl.CULL_FACE);
  }
  paint(g, u) {
    const { gl } = g.gpu; if (!u.tFine) return;
    if (g.paint) g.gpu.bind(2, g.paint.fine); gl.uniform1i(u.tFine, 2); gl.uniform1f(u.uSkyReal, g.paint && g.paint.sky > 0.9 ? 1 : 0);
  }

  draw(g, view) {
    if (view.kind === 'probe' || view.kind === 'shadow' && view.cascade > 0) return;
    const { gpu } = g, shadow = view.kind === 'shadow', u = gpu.use(shadow ? this.p.depth : this.p.bars);
    this.each(g, view, THICKEST / (SOLID * pixel(g)), u, (t) => [[t.first + t.sagging + t.straight, t.bars, 0]], () => {});
    if (!shadow && g.paint?.outside > 0) this.strips(g, view, gpu.use(this.p.pencil), 0.5);
  }

  drawAfter(g, view) {
    const { gpu, renderer: r } = g, gl = gpu.gl;
    // motion first: another target, no depth test, because the depth is read there.  Two pixels more on each side: the sky that the wire has just uncovered would keep a trace of it
    gl.disable(gl.BLEND); gpu.bindTarget(this.over, r.w, r.h); gpu.depthTest(false, false);
    const m = gpu.use(this.p.motion); this.strips(g, view, m, 2.0, () => { gpu.bind(3, r.t.depth); gl.uniform1i(m.tDepth, 3); });
    gpu.bindTarget(r.fb.hdrDepth, r.w, r.h); gpu.depthTest(true, false); gl.enable(gl.BLEND);
    const u = gpu.use(this.p.blend); this.strips(g, view, u, 0.75, () => { gpu.bind(1, g.sky.tex); gl.uniform1i(u.tSky, 1); g.sky.uniforms(u, r); g.lamps?.bind(u, r); });
  }

  // ---- wires as lines to slide on ----
  update(g) {
    if (!g.edges) return;
    const p = g.player?.pos ?? g.cam.pos;
    if (!this.dirty && this.at && Math.hypot(p[0] - this.at[0], p[2] - this.at[1]) < EDGE.move) return;
    this.dirty = false; this.at = [p[0], p[2]]; const list = this.edges(p); g.edges.remove('wires'); if (list.length) g.edges.add('wires', list);
  }

  edges(p) {
    const list = [], q = EDGE.reach;
    for (const r of this.regions.values()) {
      const W = r.ww, S = new Int16Array(W.buffer, W.byteOffset, W.length);
      for (const t of r.tiles) {
        const b = t.box; if (p[0] < b[0] - q || p[0] > b[3] + q || p[2] < b[2] - q || p[2] > b[5] + q) continue;
        for (let i = t.first, end = t.first + t.sagging + t.straight; i < end; i++) {
          const o = i * WORDS, kind = W[o + 6] & 255; if (!SLIDE.has(kind)) continue;
          const x0 = S[o] * 0.02 + r.cx, z0 = S[o + 1] * 0.02 + r.cz, y0 = W[o + 2] * 0.01, dx = S[o + 3] * 0.02 + r.cx - x0, dz = S[o + 4] * 0.02 + r.cz - z0, dy = W[o + 5] * 0.01 - y0, sag = (W[o + 6] >> 8) * 0.01;
          if (Math.hypot(x0 + dx / 2 - p[0], z0 + dz / 2 - p[2]) > q || dx * dx + dz * dz < 1) continue;
          const n = sag ? EDGE.parts : 1, at = (s) => [x0 + dx * s, y0 + dy * s - 4 * sag * s * (1 - s) + KINDS[kind][0] / 1000, z0 + dz * s];
          for (let k = 0; k < n; k++) list.push({ a: at(k / n), b: at((k + 1) / n), kind: 'wire' });
        }
      }
    }
    return list;
  }
}
