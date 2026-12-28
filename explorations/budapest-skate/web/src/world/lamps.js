// Street lamps as light: a picture of the light on the ground around the camera (2 m cells, made in the region worker, see lampmap.js), a coarse one of the whole city,
// and every lamp as a point of light that can be seen from far away.  The lamps themselves (posts, arms, glass) are drawn by the street furniture.
// Data: far/lamps.bin, made by pipeline/pack_lamps.py.  It is loaded after the picture of the title (LampList); until then the streets are dark, which nobody sees by day.
// The fine picture of a region is made when it is wanted for the first time: at night, near the camera.
import { COMMON } from '../core/glsl.js';
import { load } from '../core/container.js';
import { Compressor } from '../core/compress.js';
import { boxVisible } from '../core/math.js';
import { FOG_LAYERS } from '../render/sky.js';
import { DATA } from './city.js';
import { Streaks, STREAK_GLSL } from './streaks.js';

const REGION = 1024, MAP = 512, RECORD = 12;                       // metres of a region; its cells in the fine map; bytes of a lamp
const UNIT_NEAR = 10, UNIT_FAR = 11;                               // flat pictures beside the arrays that other programs keep there
const NEIGHBOURS = 34;                                             // lamps this near to a region light it too
const AGAIN = 0.5;                                                 // hours of the game after which the fine map is made again, because shops have opened or closed
const SPAN = 24;                                                   // metres round a lamp on a bridge that count as roadway
const LUX = 4 / 133000 / Math.PI;                                  // light of 1 lux as radiance of a white surface, in the units of the sky; four times too bright on purpose:
                                                                   // the eye sees lit streets and lit windows at once, one exposure would lose one of them

export const LAMP_COLOR = `
vec3 lampColor(float tint) {                                       // luminance 1: sodium, warm white LED, neutral white LED, as a camera shows them whose white lies between lamp and daylight
  return tint < 0.5 ? mix(vec3(1.62, 0.89, 0.27), vec3(1.25, 0.96, 0.66), tint * 2.0) : mix(vec3(1.25, 0.96, 0.66), vec3(1.02, 0.99, 1.0), tint * 2.0 - 1.0);
}`;
export const LAMP_GLSL = `
uniform sampler2D tLampNear, tLampFar; uniform vec4 uLampNear, uLampFar; uniform float uLux;       // corner x, z and 1 / size of the fine map; corner and 1 / size of the coarse one${LAMP_COLOR}
struct Lit { vec3 colour; float level; vec2 flux; float mean, low, high; };                         // colour of the light, exposed; lux on the ground, and towards east and south; mean of the streets around;
Lit lampsAt(vec3 world, vec3 n) {                                  // share that reaches this height directly; metres above the street
  vec4 f = texture(tLampFar, (world.xz - uLampFar.xy) * uLampFar.zw); vec2 a = (world.xz - uLampNear.xy) * uLampNear.z; float mean = f.r * f.r * 80.0, tint = 0.3 + 0.4 * vnoise(world.xz / 420.0);
  Lit l; l.mean = l.level = mean; l.flux = n.xz * mean * 0.6;
  if (all(greaterThan(a, vec2(0.001))) && all(lessThan(a, vec2(0.999)))) { vec4 t = texture(tLampNear, a); l.level = t.r * t.r * 80.0; vec2 q = (t.gb - 0.50196) * 2.008; l.flux = q * abs(q) * 40.0; tint = t.a; }
  float h = world.y - (95.0 + f.g * 357.0); l.low = 1.0 - smoothstep(5.0, 10.0, h); l.high = max(h, 0.0); l.colour = lampColor(tint) * uLux;
  float deck = smoothstep(-14.0, -9.0, h); l.level *= deck; l.mean *= deck; l.flux *= deck; return l;             // the river under a bridge: the roadway keeps the light of its lamps away (the lower quays are 8 m below it)
}
float fromLamps(Lit l, vec3 n) {                                   // lux: straight from the lamps, and thrown to and fro between the houses, which also reaches the places between two lamps
  return (l.level * max(n.y, 0.0) + max(dot(l.flux, n.xz), 0.0)) * l.low + (0.4 * l.level + 0.6 * l.mean) * (0.24 - 0.06 * n.y) * exp(-l.high / 9.0);
}
vec3 lampLight(vec3 world, vec3 n) { if (uLux <= 0.0) return vec3(0.0); Lit l = lampsAt(world, n); return l.colour * fromLamps(l, n); }      // what a white surface sends back
`;
// The same for the surfaces of the light pass (needs the struct Surface and LIGHT), finished with their colour.
const LAMP_ON = `
#ifndef PROBE
${STREAK_GLSL}
#endif
// A road seen at a flat angle is two to three times as bright under lamps as a matt surface of its colour, most of all when the light comes from ahead: its stones throw the light forward
// (tables of road surfaces of the CIE: 0.07 cd/m2 for each lux on the whole, where matt asphalt would have 0.03).
vec3 lampOn(Surface s, vec3 diff, vec3 f0, vec3 world, vec3 v, float ao) {
  if (uLux <= 0.0) return vec3(0.0);
  vec3 n = s.normal; Lit l = lampsAt(world, n); vec2 away = -v.xz / max(length(v.xz), 1e-3); float slant = 0.75 * length(l.flux) / max(l.level, 0.05), ahead = max(dot(l.flux, away) / max(length(l.flux), 1e-3), 0.0);
  float nv = max(dot(n, v), 0.02), graze = s.model == MODEL_STANDARD ? pow(1.0 - nv, 3.0) * smoothstep(0.7, 0.95, n.y) * l.low * (1.0 - 0.7 * film) : 0.0;                    // film: of water, from weather.js
  vec3 c = diff * (fromLamps(l, n) * (1.0 + graze * (0.8 + 0.55 * min(slant, 3.0) * (0.35 + 0.75 * ahead)))) * mix(1.0, ao, 0.7);
  if (s.rough < 0.7 && s.model != MODEL_WATER && s.model != MODEL_TOON) {                           // wet and polished ground mirrors the lamps: one broad highlight for all of them, towards where most of the light comes from
    vec3 to = normalize(vec3(0.75 * l.flux.x, max(l.level, 0.05), 0.75 * l.flux.y)), h = normalize(to + v); float a = max(s.rough * s.rough, 0.16), nl = max(dot(n, to), 0.0);
    c += F_Schlick(f0, saturate(dot(v, h))) * (PI * D_GGX(a, saturate(dot(n, h))) * V_SmithFast(a, nv, nl) * nl * l.level / max(to.y, 0.2) * l.low * smoothstep(0.7, 0.5, s.rough)) * (1.0 - 0.6 * film);     // under water most of it is in the streaks
  }
#ifndef PROBE
  if (uStreaks > 0 && film > 0.0 && s.model == MODEL_STANDARD) {
    float level = film * WET_FILM * smoothstep(0.80, 0.95, n.y); if (level > 0.0) return c * l.colour + streaks(world - uCam.xyz, n, v, min(s.rough, WET_ROUGH)) * uLux * level * mix(1.0, ao, 0.7);
  }
#endif
  return c * l.colour;
}
`;

const POINT_VS = `${COMMON}
const float GLARE = 2.5;                                           // a lamp in the dark looks brighter than it is
in uvec2 aXz; in uvec4 aMore; in uvec4 aKind;                      // half metres; fractions of x and z, altitude (low, high byte); height, kind, 100 lumen, tint
uniform vec3 uCorner; uniform vec2 uSize;                          // corner of the grid minus the origin of the view; height of the picture in pixels, pixels per metre at 1 m
flat out vec3 vC;
${LAMP_COLOR}${FOG_LAYERS}
void main() {
  vec3 p = vec3(vec2(aXz) * 0.5 + vec2(aMore.xy) / 512.0, float(aMore.z | (aMore.w << 8u)) * 0.1).xzy + uCorner; float d = length(p);
  gl_Position = vVP * vec4(p, 1.0);
  float size = clamp(0.42 * uSize.y / d, 1.5, 28.0); gl_PointSize = size;
  // candela spread over the area that the point covers at its distance: far lamps get dimmer but not smaller than a pixel and a half
  float cd = float(aKind.z) * 100.0 * 0.12 * GLARE, area = sq(size / uSize.y * d) * 0.785;
  vC = lampColor(float(aKind.w) * 0.5) * min(cd / area / 133000.0 * uMisc.z, 40.0) * uNight.x * airPass(p / d, d) * smoothstep(8.0, 40.0, d);
}`;
const POINT_FS = `${COMMON}
flat in vec3 vC; layout(location = 0) out vec4 o;
void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; o = vec4(vC * sq(max(0.0, 1.0 - dot(q, q))) * 1.3, 0.0); }`;

export class Lamps {
  name = 'lamps'; glsl = LAMP_GLSL; onSurface = LAMP_ON; streaks = new Streaks(this);

  constructor(g) { this.g = g; g.renderer.hooks.light.lamps = this; this.stale = true; this.corner = [NaN, NaN]; this.shown = [1e9, 1e9]; this.records = new Uint16Array(0); this.cells = new Map(); this.done = true; }

  init(g) {
    const { gpu, city } = g, gl = gpu.gl; this.packed = Compressor.prepare(g);
    this.none = this.near = gpu.texture({ format: gl.RGBA8, w: 1, h: 1 }); this.far = gpu.texture({ format: gl.RG8, w: 1, h: 1 }); this.size = [1, 1];                 // dark until the list is there
    this.dark = new Uint8Array(MAP * MAP * 4).map((_, i) => [0, 128, 128, 100][i % 4]);
    this.prog = gpu.program('lampPoints', POINT_VS, POINT_FS, { attribs: { aXz: 0, aMore: 1, aKind: 2 } });
    city.onRegion(() => { this.stale = true; });                   // a new region may belong into the fine map
  }

  async list({ gpu }) {                                            // called after the first picture (LampList)
    const gl = gpu.gl, { meta, arrays } = await load(DATA + 'far/lamps.bin');
    this.records = arrays.lamp; this.cells = new Map(meta.cells.map(([rx, rn, first, count]) => [rx + ',' + rn, { rx, rn, first, count }]));
    this.night = arrays.night; this.grid = [meta.nx, meta.ny];
  }

  points() {                                                       // the lamps themselves, for the graphics chip
    const { gpu } = this.g, { gl } = gpu, vb = this.vb = gpu.buffer(this.records);
    this.vao = gpu.vao([{ loc: 0, size: 2, type: gl.UNSIGNED_SHORT, integer: true, stride: RECORD, buffer: vb }, { loc: 1, size: 4, type: gl.UNSIGNED_BYTE, integer: true, stride: RECORD, offset: 4, buffer: vb }, { loc: 2, size: 4, type: gl.UNSIGNED_BYTE, integer: true, stride: RECORD, offset: 8, buffer: vb }]);
  }

  // Corner x, z of the grid in which the lamps are counted: pack_lamps.py takes it from pack_far.py, which writes it into far.bin.
  get origin() { return this.g.far.meta.corner; }

  // The index and the places of the lamps must agree, else all lamps would stand in other streets without any other sign of it.
  check() {
    const R = this.records, [x0, z0] = this.origin;
    for (const { rx, rn, first } of this.cells.values()) {
      const x = R[first * 6] * 0.5 + x0, z = R[first * 6 + 1] * 0.5 + z0;    // half a metre of rounding is allowed
      if (x < rx * REGION - 1 || x > (rx + 1) * REGION + 1 || -z < rn * REGION - 1 || -z > (rn + 1) * REGION + 1) throw new Error(`lamps.bin and far.bin have different corners: a lamp of region ${rx},${rn} stands at ${x}, ${z}`);
    }
  }

  // Lamps that light a region, for its worker: x, z from its centre, height, lumen / 100, tint.
  of(rx, rn) {
    const cx = (rx + 0.5) * REGION, cz = -(rn + 0.5) * REGION, R = this.records, B = new Uint8Array(R.buffer, R.byteOffset, R.byteLength), out = [], half = REGION / 2 + NEIGHBOURS, [x0, z0] = this.origin;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const c = this.cells.get(rx + i + ',' + (rn + j)); if (!c) continue;
      for (let k = c.first; k < c.first + c.count; k++) {
        const b = k * RECORD, x = R[k * 6] * 0.5 + B[b + 4] / 512 + x0 - cx, z = R[k * 6 + 1] * 0.5 + B[b + 5] / 512 + z0 - cz;
        if (Math.abs(x) < half && Math.abs(z) < half) out.push(x, z, B[b + 8] * 0.1, B[b + 10], B[b + 11]);
      }
    }
    return new Float32Array(out);
  }

  // The lamps around a place, nearest first, four numbers each: x, y, z, candela * 4 + tint (0 sodium .. 2 neutral white).
  around(x, z, reach, most) {
    const R = this.records, B = new Uint8Array(R.buffer, R.byteOffset, R.byteLength), found = [], [x0, z0] = this.origin;
    for (const { rx, rn, first, count } of this.cells.values()) {
      if (Math.abs((rx + 0.5) * REGION - x) > REGION / 2 + reach || Math.abs((rn + 0.5) * REGION + z) > REGION / 2 + reach) continue;
      for (let k = first; k < first + count; k++) {
        const b = k * RECORD, px = R[k * 6] * 0.5 + B[b + 4] / 512 + x0, pz = R[k * 6 + 1] * 0.5 + B[b + 5] / 512 + z0, d = Math.hypot(px - x, pz - z);
        if (d < reach) found.push([d, px, (B[b + 6] | B[b + 7] << 8) * 0.1, pz, B[b + 10] * 12 * 4 + B[b + 11]]);
      }
    }
    return found.sort((a, b) => a[0] - b[0]).slice(0, most).flatMap((f) => f.slice(1));
  }

  // At night the regions around the camera get their fine picture from their workers.  The map shows four of them, the ring around these is made ahead.
  update(g) {
    const i0 = Math.round(g.cam.pos[0] / REGION) - 1, j0 = Math.round(g.cam.pos[2] / REGION) - 1, c = this.corner; this.done = true;
    if (c[0] !== i0 || c[1] !== j0) { c[0] = i0; c[1] = j0; this.stale = true; }
    if (!this.records.length) return; if (g.night <= 0) { this.day(g); return; } const hour = Math.floor(g.clock.hour / AGAIN) * AGAIN;
    for (let j = -1; j < 3; j++) for (let i = -1; i < 3; i++) {
      const r = this.region(i, j); if (r?.state !== 'ready' || r.lampHour === hour && r.lampMap) continue; this.done = false;
      if (!r.lampAsked) { r.lampAsked = true; r.lampHour = hour; r.worker.postMessage({ light: { id: r.key, lamps: this.of(r.x.rx, r.x.rn), hour } }); }          // the old map stays until the new one is there
    }
  }

  // By day the fine map with its parts and the points are given back: 5 MB on the graphics chip, and one more for each region.
  day({ gpu, city }) {
    if (this.near !== this.none) { gpu.free(this.near); this.near = this.none; this.stale = true; for (const r of city.regions.values()) r.lampMap = r.lampHour = undefined; }
    if (this.vao) { gpu.gl.deleteVertexArray(this.vao); gpu.freeBuffer(this.vb); this.vao = null; }
  }

  region(i, j) { return this.g.city.regions.get(this.corner[0] + i + ',' + (-(this.corner[1] + j) - 1)); }       // counted from the north-western one of the four, to the east and to the south

  arrive({ id, map }) { const r = this.g.city.regions.get(id); if (r?.state === 'ready') { r.lampMap = map; r.lampAsked = false; this.stale = true; } }               // from the worker, by way of city.js

  prepare(g) {
    const { gpu } = g, gl = gpu.gl; if (!this.records.length) return;
    if (!this.ground && g.far.whole) {                             // the coarse map needs the altitude of the streets to know how high above them a wall is
      const [nx, ny] = this.grid, rg = new Uint8Array(nx * ny * 2); if (nx !== g.far.nx || ny !== g.far.ny) throw new Error('lamps.bin and far.bin have different grids'); this.check();
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const o = (ny - 1 - j) * nx + i, a = j * nx + i; rg[o * 2] = this.night[a]; rg[o * 2 + 1] = Math.max(0, Math.min(255, (g.far.heights[a] * 0.1 - 95) / 1.4)); }
      const R = this.records, m = g.far.meta, [x0, z0] = this.origin, near = Math.ceil(SPAN / m.step);                                       // on bridges the altitude of the roadway counts, not that of the river
      for (let k = 0; k < R.length; k += 6) {
        const base = R[k + 3] * 0.1 - (R[k + 4] & 255) * 0.1, u = Math.round((R[k] * 0.5 + x0 - m.origin[0]) / m.step), v = Math.round((-R[k + 1] * 0.5 - z0 - m.origin[1]) / m.step);
        if (!(base > g.far.heights[v * nx + u] * 0.1 + 3)) continue;
        const c = Math.min(255, (base - 95) / 1.4);
        for (let j = Math.max(0, v - near); j <= Math.min(ny - 1, v + near); j++) for (let i = Math.max(0, u - near); i <= Math.min(nx - 1, u + near); i++) { const o = ((ny - 1 - j) * nx + i) * 2 + 1; if (rg[o] < c) rg[o] = c; }
      }
      gpu.free(this.far); this.far = gpu.texture({ format: gl.RG8, w: nx, h: ny }); this.size = this.grid;
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.far.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, nx, ny, gl.RG, gl.UNSIGNED_BYTE, rg);
      if (this.packed) this.far = Compressor.whole(gpu, 'bc5', this.far);
      this.ground = true; this.night = null;
    }
    this.streaks.update(g);
    if (!this.stale || g.night <= 0) return; if (this.near === this.none) this.near = gpu.texture({ format: gl.RGBA8, w: MAP * 2, h: MAP * 2 });
    this.stale = false; this.shown = this.corner.map((v) => v * REGION); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.near.t);
    for (let k = 0; k < 4; k++) { const i = k & 1, j = k >> 1; gl.texSubImage2D(gl.TEXTURE_2D, 0, i * MAP, j * MAP, MAP, MAP, gl.RGBA, gl.UNSIGNED_BYTE, this.region(i, j)?.lampMap ?? this.dark); }
  }

  bind(u, r) {                                                     // for the light pass
    const { gpu, far } = this.g, gl = gpu.gl, m = far.meta, step = m.step, ny = this.size[1];
    gpu.bind(UNIT_NEAR, this.near); gl.uniform1i(u.tLampNear, UNIT_NEAR); gpu.bind(UNIT_FAR, this.far); gl.uniform1i(u.tLampFar, UNIT_FAR);
    gl.uniform4f(u.uLampNear, this.shown[0], this.shown[1], 1 / (2 * REGION), 0);
    gl.uniform4f(u.uLampFar, m.origin[0] - step / 2, -(m.origin[1] + (ny - 1) * step) - step / 2, 1 / (this.far.w * step), 1 / (this.far.h * step));                // a packed picture is a little larger than the grid
    gl.uniform1f(u.uLux, LUX * this.g.night * r.g.sky.exposure); if (u.uStreaks) this.streaks.bind(gl, u);
  }

  drawAfter(g, view) {
    if (g.night <= 0.01 || !this.records.length) return; if (!this.vao) this.points();
    const { gpu } = g, gl = gpu.gl, o = view.origin, first = [], count = []; let n = 0;
    for (const c of this.cells.values()) {
      const x = c.rx * REGION - o[0], z = -(c.rn + 1) * REGION - o[2]; if (!boxVisible(view.planes, x - 4, 90 - o[1], z - 4, x + REGION + 4, 560 - o[1], z + REGION + 4)) continue;
      first.push(c.first); count.push(c.count); n += c.count;
    }
    if (!n) return;
    const u = gpu.use(this.prog), r = g.renderer; gl.uniform3f(u.uCorner, this.origin[0] - o[0], -o[1], this.origin[1] - o[2]); gl.uniform2f(u.uSize, r.h, r.h / (2 * Math.tan(g.cam.fov / 2)));
    gl.bindVertexArray(this.vao);
    if (gpu.ext.multi) gpu.ext.multi.multiDrawArraysWEBGL(gl.POINTS, first, 0, count, 0, first.length); else first.forEach((f, i) => gl.drawArrays(gl.POINTS, f, count[i]));
    gpu.stats.draws++; gl.bindVertexArray(null);
  }
}

// The list of all lamps: a feature of its own, because it is loaded after the first picture.
export class LampList {
  static always = true;
  name = 'lampList'; late = 2;
  init(g) { return g.lamps?.list(g); }
}
