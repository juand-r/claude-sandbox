// The drawing of the large map, straight onto the canvas of the game: triangles for areas, one quad for each straight piece of a line (map_shapes.js).
//
// No picture of it is kept.  Whatever changes, the whole map is drawn again, so every zoom step is sharp and costs the same, and the only memory are the shapes: 9 MB for the whole
// city, given back when the map closes.  The canvas has no samples for smooth edges: a line works out how much of a pixel it covers, an area gets a line of one pixel in its own colour.
import { INK, LEAD, FADED, PALE, GREENS, WIDTH, ORDER, CASED, FROM, least } from './map_look.js';
import { BRIDGE, TUNNEL, CLASS } from './map_data.js';
import { families, packets, triangles, pieces, strokes, once, boxOf, PIECE } from './map_shapes.js';
import { WORLD, FINE, COARSE } from '../game/paint.js';
import { clamp, smooth } from '../core/math.js';

const LEVELS = [-5, 1], EARLY = 0.12;                              // the rules know seven scales, 2 ^ level pixels per metre; the next one begins so much (in powers of two) after the last
const HAIR = 0.8;                                                  // pixels that a line of "one pixel" has: the finest that still looks even.  Closer than the last level lines grow with the map
const BUNDLE = 4000;                                               // points of the shapes that are made at once, 1 to 4 ms
const HATCH = { gap: 7, width: 0.55, strength: 0.3, from: 0.4 };   // lines on the blocks: distance along x in pixels of the level, width, strength, first level
const BORDER = { band: '#f0c9ae', width: 4.5, line: 1.2, dash: [7, 4], until: 0.45 };                    // borders of the districts, in pixels of the page; no longer drawn from this scale on (pixels of the page per metre)
const TIE = [0.9, 8, 4.4];                                         // sleepers of a railway: width, distance and length in pixels

export const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
const deeper = (hex) => { const town = rgb(INK.town); return rgb(hex).map((v, i) => v * (v + town[i]) / 2); };               // the edge of a park, as if the wash had dried there twice

// What is drawn at s pixels per metre, in this order.  set: which shapes; fill: areas in this colour, hatched or not, with a line `ink` around them; without fill only the line.
// width in pixels; strength: how much it covers; dash: [metres from one stroke to the next, metres of a stroke]; blunt: ends that are cut off; every, long: which strokes of the hills are drawn, and how long.
export function plan(s) {
  const at = Math.log2(s) - EARLY, level = clamp(Math.ceil(at), ...LEVELS), lod = 2 ** level, into = clamp(at - level + 1, 0, 1), hair = HAIR * 2 ** Math.max(0, at - LEVELS[1]), px = (w, metres = 0) => Math.max(w * hair, metres * s), out = [{ set: 't', fill: INK.town }];
  for (const [k, fill] of GREENS) out.push({ set: k, fill, ink: lod > 0.1 ? deeper(fill) : null, width: px(1.2) });
  const every = lod < 0.05 ? 9 : lod < 0.09 ? 5 : lod < 0.18 ? 3 : 1;
  for (const steep of [0, 1, 2]) out.push({ set: 'h' + steep, ink: INK.hill, strength: 0.34 + 0.16 * steep, width: px(0.6 + 0.35 * steep, 1), every, long: Math.min(3, Math.sqrt(every)) });
  out.push({ set: 'r', fill: INK.water, ink: INK.shore, width: px(1.3, 1.5) });
  if (lod > 0.05) out.push({ set: 's', ink: INK.shore, strength: Math.min(0.55, 0.2 + lod), width: px(0.7) });
  // Half of the lines of a hatching grow in between the others while one comes closer, so nothing jumps.
  if (lod >= 0.13) { const soft = smooth(0, 0.6, into); out.push({ set: 'b', fill: INK.block, hatch: lod >= HATCH.from ? [HATCH.gap / lod, HATCH.strength * (lod / 2 >= HATCH.from ? 1 : soft), soft, px(HATCH.width)] : null }); }

  const wide = (k) => px(least(k), WIDTH[k]), cased = (k) => Math.max(WIDTH[k] * lod, least(k)) >= CASED, shown = ORDER.filter((k) => lod >= FROM[k]);
  for (const k of shown) if (cased(k)) out.push({ set: 'c' + k, ink: INK.casing, width: wide(k) + 1.7 * hair });
  for (const k of shown) out.push(cased(k) ? { set: 'c' + k, ink: k < 3 ? INK.main : INK.street, width: wide(k) } : { set: 'c' + k, ink: INK.casing, strength: k < 4 ? 0.95 : 0.6, width: Math.max(px(k < 3 ? 1.4 : 0.7), wide(k) * 0.35) });
  if (lod >= 0.13) out.push({ set: 'b', ink: INK.edge, width: px(Math.min(1.1, 0.45 + lod * 0.7)) });
  if (lod >= FROM[6]) out.push({ set: 'c6', ink: INK.path, width: px(0.8, 1), dash: [5.4 / lod, 3 / lod], blunt: true });
  if (lod >= FROM[7]) out.push({ set: 'c7', ink: INK.path, width: px(0.8, 3), dash: [2.8, 1.2], blunt: true });
  out.push({ set: 'k', ink: INK.rail, width: px(0.9, 1.2) }); if (lod > 0.08) out.push({ set: 'k', ink: INK.rail, width: px(TIE[2], 4), dash: [TIE[1] / lod, TIE[0] * hair / s], blunt: true });
  if (lod > 0.16) out.push({ set: 'm', ink: INK.tram, width: px(0.8, 1) });
  if (lod >= 0.13) for (const under of [true, false]) for (const k of [3, 2, 1, 0]) out.push({ set: 'x' + k, ink: under ? INK.edge : INK.main, width: wide(k) * 1.05 + (under ? 2.6 * hair : 0), blunt: true });   // bridges lie over the river and its lines
  return out;
}

// page: pixels of the canvas for one of the page
export function borders(s, page) {
  const css = s / page, metres = 2 ** Math.round(Math.log2(css)); if (css > BORDER.until) return [];
  return [{ set: 'd', ink: BORDER.band, strength: 0.5, width: BORDER.width * page, plain: true }, { set: 'd', ink: INK.district, strength: 0.85, width: BORDER.line * page, dash: [(BORDER.dash[0] + BORDER.dash[1]) / metres, BORDER.dash[0] / metres], blunt: true, plain: true }];
}

const PLACE = `
uniform vec4 uAt;                                                  // x, z of the middle of the picture in metres, pixels per metre, 1: places without paint are a pencil drawing
uniform vec2 uMid;                                                 // half the picture, pixels
`;
const FRAGMENT = `${PLACE}
uniform sampler2D tFine, tCoarse; uniform vec4 uFine, uCoarse;     // the paint: one metre per texel around the player, eight everywhere (game/paint.js)
uniform vec3 uFill, uHatchInk; uniform vec4 uHatch;                // an area; its lines: metres between two, strength, strength of every second one, half their width in pixels
out vec4 oColor;
float cover(float d, float h) { return clamp(min(h, d + 0.5) - max(-h, d - 0.5), 0.0, 1.0); }         // share of a pixel that a line covers: d its distance from the middle of the line, h half the width
vec2 place(vec2 p) { vec2 d = (p - uMid) / uAt.z; return uAt.xy + vec2(d.x, -d.y); }
vec4 four(sampler2D t, vec2 p, vec2 a, vec2 b) { return textureLod(t, p + a, 0.0) + textureLod(t, p + b, 0.0) + textureLod(t, p - a, 0.0) + textureLod(t, p - b, 0.0); }
float paint(vec2 p) {                                              // mean of four places in a pixel; on the coarse map they lie at least half a cell apart, which makes round edges of square cells
  vec2 m = abs((p - uFine.xy) * uFine.z - 0.5); float q = 0.25 / uAt.z; if (max(m.x, m.y) < 0.49) return 0.25 * four(tFine, p * uFine.z, vec2(q, q * 0.5) * uFine.z, vec2(-q * 0.5, q) * uFine.z).r;
  q = max(q, ${COARSE / 2}.0); return 0.25 * four(tCoarse, p * uCoarse.zw + uCoarse.xy, vec2(q, q * 0.5) * uCoarse.zw, vec2(-q * 0.5, q) * uCoarse.zw).r;
}
vec3 pencil(vec3 c, vec2 p) {
  if (uAt.w == 0.0) return c;
  float bare = 1.0 - clamp((paint(p) - 0.3) / 0.4, 0.0, 1.0);
  return mix(mix(c, vec3(dot(c, vec3(0.3, 0.59, 0.11))), bare * ${FADED}), vec3(${rgb(LEAD).map((v) => v.toFixed(4))}), bare * ${PALE});
}
vec3 wash(vec2 p) {
  if (uHatch.y == 0.0) return uFill;
  float q = (p.x + p.y) / uHatch.x, n = floor(q + 0.5);
  return mix(uFill, uHatchInk, cover(abs(q - n) * uHatch.x * uAt.z * 0.7071, uHatch.w) * uHatch.y * (mod(n, 2.0) < 0.5 ? 1.0 : uHatch.z));
}
`;
const AREA_VS = `${PLACE}
in vec2 aPos;
void main() { vec2 p = (aPos - uAt.xy) * uAt.z / uMid; gl_Position = vec4(p.x, -p.y, 0.0, 1.0); }`;
const AREA_FS = `${FRAGMENT}
void main() { vec2 p = place(gl_FragCoord.xy); oColor = vec4(pencil(wash(p), p), 1.0); }`;

const LINE_VS = `${PLACE}
in vec4 aEnds, aCut; in float aWay;
uniform vec4 uPen;                                                 // half the width in pixels, 1: blunt ends, how many times as long as it is, which strokes stay (0: all)
flat out vec4 vEnds, vCut; flat out float vWay;
void main() {
  vec2 a = (aEnds.xy - uAt.xy) * uAt.z * vec2(1.0, -1.0) + uMid, b = a + (aEnds.zw - aEnds.xy) * uPen.z * uAt.z * vec2(1.0, -1.0), d = b - a; float l = length(d); d = l > 0.0 ? d / l : vec2(1.0, 0.0);
  vEnds = vec4(a, b); vCut = aCut * vec4(1.0, -1.0, 1.0, -1.0); vWay = aWay;
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1), p = mix(a, b, c.x) + (d * (c.x * 2.0 - 1.0) + vec2(-d.y, d.x) * (c.y * 2.0 - 1.0)) * (uPen.x + 1.0);
  gl_Position = uPen.w > 0.0 && mod(aWay, uPen.w) > 0.5 ? vec4(2.0, 2.0, 0.0, 1.0) : vec4(p / uMid - 1.0, 0.0, 1.0);
}`;
const LINE_FS = `${FRAGMENT}
flat in vec4 vEnds, vCut; flat in float vWay;
uniform vec4 uPen, uInk; uniform vec4 uDash;                       // colour and strength; metres from one stroke to the next, metres of a stroke, 1: around an area
void main() {
  vec2 p = gl_FragCoord.xy, a = p - vEnds.xy, b = p - vEnds.zw, d = vEnds.zw - vEnds.xy; float l = max(length(d), 1e-4), t = dot(a, d) / l; bool from = vCut.xy != vec2(0.0), to = vCut.zw != vec2(0.0);
  if (from && dot(a, vCut.xy) < 0.0 || to && dot(b, vCut.zw) >= 0.0) discard;                              // the neighbour's side of the corner
  if (uPen.y > 0.0 && (!from && t < 0.0 || !to && t > l)) discard;
  float e = length(a - d / l * clamp(t, 0.0, l)), c = cover(e, uPen.x) * uInk.a;
  if (uDash.x > 0.0) c *= cover(abs(mod(vWay + t / uAt.z - 0.5 * uDash.y + 0.5 * uDash.x, uDash.x) - 0.5 * uDash.x) * uAt.z, 0.5 * uDash.y * uAt.z);
  p = place(p); if (uDash.z == 0.0) { oColor = vec4(pencil(uInk.rgb, p), c); return; }
  float f = clamp(1.0 - e, 0.0, 1.0), all = 1.0 - (1.0 - f) * (1.0 - c); if (all == 0.0) discard;
  oColor = vec4(pencil((wash(p) * f * (1.0 - c) + uInk.rgb * c) / all, p), all);
}`;

export class MapPlate {
  constructor(g, town) { this.g = g; this.town = town; this.sets = null; this.bytes = 0; }

  // ---- programs and shapes ----
  start() {
    const { gpu } = this.g; this.none = gpu.texture({ format: gpu.gl.R8, w: 1, h: 1 }); this.area = gpu.program('mapArea', AREA_VS, AREA_FS, { attribs: { aPos: 0 } }); this.line = gpu.program('mapLine', LINE_VS, LINE_FS, { attribs: { aEnds: 0, aCut: 1, aWay: 2 } });
  }
  get ready() { const { gpu } = this.g; return this.town.ready && gpu.ready(this.area) && gpu.ready(this.line); }

  // The shapes, in bundles of neighbours; nothing is made yet.
  sort() {
    const { layers: L, lines: S, hills } = this.town, count = (l) => (i) => l.start[i + 1] - l.start[i], sets = this.sets = {};
    const lines = (name, l, list, closed) => { sets[name] = packets(list, count(l), BUNDLE).map((q) => ({ box: boxOf(l, q), make: () => ({ line: pieces(l, q, closed) }) })); }, all = (l) => Array.from({ length: l.count }, (_, i) => i);
    for (const k of ['t', 'w', 'g', 'y', 'r', 'b']) {              // which hole lies in which area takes some milliseconds: only when they are wanted
      const l = L[k]; let made = null;
      Object.defineProperty(sets, k, { enumerable: true, get: () => (made ??= packets(families(l), (f) => f.reduce((n, i) => n + count(l)(i), 0), BUNDLE).map((q) => ({ box: boxOf(l, q.map((f) => f[0])), make: () => ({ area: triangles(l, q), line: pieces(l, q.flat(), true) }) }))) });
    }
    for (const k of [0, 1, 2]) sets['h' + k] = [{ box: [-Infinity, -Infinity, Infinity, Infinity], make: () => ({ line: strokes(hills, k) }) }];
    lines('s', L.s, all(L.s), true); lines('k', L.k, all(L.k)); lines('m', L.m, all(L.m)); const d = once(L.d); lines('d', d, all(d));
    for (let k = 0; k < 8; k++) lines('c' + k, S, all(S).filter((i) => (S.cls[i] & CLASS) === k && !(S.cls[i] & TUNNEL)));
    for (let k = 0; k < 4; k++) lines('x' + k, S, all(S).filter((i) => (S.cls[i] & CLASS) === k && S.cls[i] & BRIDGE && !(S.cls[i] & TUNNEL)));
  }

  steps(v) { return [...plan(v.s), ...borders(v.s, v.page)]; }
  seen(v, b, m = 0) { const w = v.w / 2 / v.s + m, h = v.h / 2 / v.s + m; return b.box[0] < v.x + w && b.box[2] > v.x - w && b.box[1] < v.z + h && b.box[3] > v.z - h; }

  // Makes shapes for some milliseconds, first what is missing in the picture, the houses last, then the rest of the city.  Returns [whether the picture is complete, whether something new is in it].
  work(v, ms) {
    if (!this.sets) this.sort(); if (this.all) return [true, false];
    const end = performance.now() + ms, names = [...new Set(this.steps(v).map((s) => s.set))].sort((a, b) => (a === 'b') - (b === 'b')); let fresh = false;
    for (const name of names) for (const b of this.sets[name]) if (!b.made && this.seen(v, b)) { if (performance.now() >= end) return [false, fresh]; this.make(b); fresh = true; }
    for (const name in this.sets) for (const b of this.sets[name]) if (!b.made) { if (performance.now() >= end) return [true, fresh]; this.make(b); }
    this.all = true; return [true, fresh];
  }

  make(b) {
    const { gpu } = this.g, { gl } = gpu, { area, line } = b.make(), made = b.made = { corners: 0, pieces: line.count };
    if (area) { made.corners = area.length / 2; made.ab = gpu.buffer(area); made.area = gpu.vao([{ loc: 0, size: 2, type: gl.SHORT, buffer: made.ab }]); }
    if (line.count) { made.lb = gpu.buffer(line.data); const a = { buffer: made.lb, stride: PIECE, divisor: 1 }; made.line = gpu.vao([{ ...a, loc: 0, size: 4, type: gl.SHORT }, { ...a, loc: 1, size: 4, type: gl.BYTE, normalized: true, offset: 8 }, { ...a, loc: 2, size: 1, type: gl.FLOAT, offset: 12 }]); }
    this.bytes += (area?.byteLength ?? 0) + line.data.byteLength;
  }

  free() {                                                         // the map is closed: nothing of it stays with the graphics chip
    const { gpu } = this.g, { gl } = gpu; if (!this.sets) return;
    for (const name in this.sets) for (const b of this.sets[name]) if (b.made) { for (const q of [b.made.ab, b.made.lb]) if (q) gpu.freeBuffer(q); for (const q of [b.made.area, b.made.line]) if (q) gl.deleteVertexArray(q); b.made = null; }
    this.all = false; this.bytes = 0;
  }

  // ---- drawing ----
  // v: {x, z: metres of the middle, s: pixels per metre, page: pixels of the canvas for one of the page, w, h: size of the canvas}
  draw(v) {
    const { g } = this, { gpu, paint } = g, { gl } = gpu, bare = !!paint && g.mode !== 'explore';
    gpu.stats.draws = gpu.stats.tris = 0; gpu.bindTarget(null, v.w, v.h); gpu.depthTest(false, false); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND);
    const paper = rgb(INK.paper), grey = paper[0] * 0.3 + paper[1] * 0.59 + paper[2] * 0.11; gl.clearColor(...(bare ? paper.map((c, i) => (c + (grey - c) * FADED) * (1 - PALE) + rgb(LEAD)[i] * PALE) : paper), 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.clearColor(0, 0, 0, 0);
    if (!this.ready) { gl.enable(gl.CULL_FACE); return; }
    gpu.bind(0, bare ? paint.fine : this.none); gpu.bind(1, bare ? paint.coarse : this.none);                   // always: the city may have left a texture of whole numbers there, and then the chip refuses to draw
    for (const p of [this.area, this.line]) {
      const u = gpu.use(p); gl.uniform4f(u.uAt, v.x, v.z, v.s, bare ? 1 : 0); gl.uniform2f(u.uMid, v.w / 2, v.h / 2); gl.uniform1i(u.tFine, 0); gl.uniform1i(u.tCoarse, 1); gl.uniform3f(u.uHatchInk, ...rgb(INK.edge));
      if (bare) { gl.uniform4f(u.uFine, paint.map.x0, paint.map.z0, 1 / FINE, 0); gl.uniform4f(u.uCoarse, -WORLD.x / WORLD.w, -WORLD.z / WORLD.h, 1 / WORLD.w, 1 / WORLD.h); }
    }
    if (bare) this.sheet(); if (this.sets) for (const s of this.steps(v)) this.step(s, v);
    gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.bindVertexArray(null);
  }

  sheet() {                                                        // paper with paint on it, as far as the paint knows the world
    const { gpu } = this.g, { gl } = gpu; if (!this.world) { const { x, z, w, h } = WORLD, b = gpu.buffer(new Int16Array([x, z, x + w, z, x, z + h, x, z + h, x + w, z, x + w, z + h])); this.world = gpu.vao([{ loc: 0, size: 2, type: gl.SHORT, buffer: b }]); }
    const u = gpu.use(this.area); gl.uniform3f(u.uFill, ...rgb(INK.paper)); gl.uniform4f(u.uHatch, 1, 0, 0, 0); gl.bindVertexArray(this.world); gpu.arrays(gl.TRIANGLES, 0, 6);
  }

  step({ set, fill, ink, hatch, width = 0, strength = 1, dash, blunt, every = 0, long = 1, plain }, v) {
    const { gpu } = this.g, { gl } = gpu, seen = this.sets[set].filter((b) => b.made && this.seen(v, b, (width / 2 + 1) / v.s)), colour = (c) => (typeof c === 'string' ? rgb(c) : c); if (!seen.length) return;
    if (fill) { const u = gpu.use(this.area); gl.disable(gl.BLEND); gl.uniform3f(u.uFill, ...colour(fill)); gl.uniform4f(u.uHatch, ...(hatch ? [hatch[0], hatch[1], hatch[2], hatch[3] / 2] : [1, 0, 0, 0])); for (const { made } of seen) { gl.bindVertexArray(made.area); gpu.arrays(gl.TRIANGLES, 0, made.corners); } }
    const u = gpu.use(this.line); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    if (fill) { gl.uniform3f(u.uFill, ...colour(fill)); gl.uniform4f(u.uHatch, ...(hatch ? [hatch[0], hatch[1], hatch[2], hatch[3] / 2] : [1, 0, 0, 0])); }
    gl.uniform4f(u.uInk, ...colour(ink ?? fill), ink ? strength : 0); gl.uniform4f(u.uPen, width / 2, blunt ? 1 : 0, long, every); gl.uniform4f(u.uDash, dash?.[0] ?? 0, dash?.[1] ?? 0, fill ? 1 : 0, 0);
    if (plain) gl.uniform4f(u.uAt, v.x, v.z, v.s, 0);              // borders and names keep their colour where the city is still a drawing
    for (const { made } of seen) if (made.pieces) { gl.bindVertexArray(made.line); gpu.arrays(gl.TRIANGLE_STRIP, 0, 4, made.pieces); }
  }
}
