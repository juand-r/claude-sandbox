// Draws the town map like an engraved plan: washes for town, parks and water, hatched blocks, lines along the shores, strokes on the hills.
// A tile is drawn step by step (a generator), so that the page stays quick; map_page.js and minimap.js put tiles together.
import { BRIDGE, TUNNEL, CLASS } from './map_data.js';

export const INK = { paper: '#f4f0e6', town: '#eadfcb', block: '#dcbfae', edge: '#8d6f62', street: '#fffdf7', main: '#f6e3b0', casing: '#8a8378', water: '#c4dbe2', shore: '#5f8ba1', wood: '#c3cfa4', park: '#d5dfb6', grave: '#d3d8bd', hill: '#9c7c5b', rail: '#4a4a50', tram: '#b0503a', path: '#a39a86', district: '#a63a24', text: '#262a32' };
// Width of a street in metres by class, and the smallest width in pixels at which it is drawn as two lines
const WIDTH = [22, 20, 17, 14, 9.5, 9, 3, 4], ORDER = [5, 4, 3, 2, 1, 0], CASED = 2.6;
const FROM = [0, 0, 0, 0.045, 0.11, 0.11, 0.5, 0.7];               // pixels per metre from which on a class is shown
const SLICE = 700;                                                 // lines between two looks at the clock

// map: a TownMap, or a StreetMap for the small map in the corner; v: {x0, z0 (world metres of the upper left corner), scale (pixels per metre), size (pixels)}
export function* drawTile(c, map, v) {
  const { layers: L, lines: S, hills } = map, s = v.scale, x1 = v.x0 + v.size / s, z1 = v.z0 + v.size / s, small = !L.t;
  const shows = (box, i, m = 0) => box[4 * i] - m < x1 && box[4 * i + 2] + m > v.x0 && box[4 * i + 1] - m < z1 && box[4 * i + 3] + m > v.z0;
  const line = (l, i, close) => { const e = l.start[i + 1]; let k = l.start[i]; c.moveTo(l.x[k], l.z[k]); for (k++; k < e; k++) c.lineTo(l.x[k], l.z[k]); if (close) c.closePath(); };
  function* all(l, close, m = 0, take = null) { let n = 0; c.beginPath(); for (let i = 0; i < l.count; i++) if (shows(l.box, i, m) && (!take || take(i))) { line(l, i, close); if (++n % SLICE === 0) yield; } }
  const px = 1 / s;                                                // one pixel in metres
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = small ? INK.town : INK.paper; c.fillRect(0, 0, v.size, v.size); c.setTransform(s, 0, 0, s, -v.x0 * s, -v.z0 * s); c.lineJoin = 'round'; c.lineCap = 'round';

  if (!small) { yield* all(L.t, true); c.fillStyle = INK.town; c.fill('evenodd'); yield; }
  for (const [k, colour] of [['w', INK.wood], ['g', INK.park], ['y', INK.grave]]) { yield* all(L[k], true); c.fillStyle = colour; c.fill('evenodd'); if (s > 0.1) { c.strokeStyle = colour; c.globalCompositeOperation = 'multiply'; c.lineWidth = 1.2 * px; c.stroke(); c.globalCompositeOperation = 'source-over'; } yield; }
  if (!small) yield* strokes(c, hills, v, x1, z1, px);
  yield* all(L.r, true); c.fillStyle = INK.water; c.fill('evenodd'); c.strokeStyle = INK.shore; c.lineWidth = Math.max(1.3 * px, 1.5); c.stroke(); yield;
  if (!small && s > 0.05) { yield* all(L.s, true); c.globalAlpha = Math.min(0.55, 0.2 + s); c.lineWidth = 0.7 * px; c.stroke(); c.globalAlpha = 1; yield; }

  // streets: wide dark lines, then narrower light ones on top
  const wide = (k) => Math.max(WIDTH[k], (k < 4 ? 1.7 - k * 0.2 : 1.1) * px), shown = ORDER.filter((k) => s >= FROM[k]);
  const lines = {}; for (let i = 0; i < S.count; i++) if (shows(S.box, i, 20)) { const k = S.cls[i] & CLASS; if (s >= FROM[k] && !(S.cls[i] & TUNNEL)) (lines[k] ??= []).push(i); } yield;
  const path = function* (k, only) { c.beginPath(); let n = 0; for (const i of lines[k] ?? []) if (!only || S.cls[i] & BRIDGE) { line(S, i, false); if (++n % SLICE === 0) yield; } };
  if (!small && s >= 0.13) { yield* all(L.b, true, 0); c.fillStyle = INK.block; c.fill('evenodd'); if (s >= 0.4) { c.save(); c.clip('evenodd'); hatch(c, v, x1, z1, px); c.restore(); } yield; }
  for (const pass of [0, 1]) for (const k of shown) {
    const w = wide(k), cased = w * s >= CASED; if (!lines[k] || !pass && !cased) continue;
    yield* path(k); c.strokeStyle = pass ? cased ? (k < 3 ? INK.main : INK.street) : INK.casing : INK.casing; c.lineWidth = cased ? (pass ? w : w + 1.7 * px) : Math.max(k < 3 ? 1.4 * px : 0.7 * px, w * 0.35); if (pass && !cased) c.globalAlpha = k < 4 ? 0.95 : 0.6; c.stroke(); c.globalAlpha = 1; yield;
  }
  if (!small && s >= 0.13) { yield* all(L.b, true, 0); c.strokeStyle = INK.edge; c.lineWidth = Math.min(1.1, 0.45 + s * 0.7) * px; c.stroke(); yield; }
  for (const k of [6, 7]) if (lines[k]) { yield* path(k); c.strokeStyle = INK.path; c.lineWidth = Math.max(0.8 * px, k === 7 ? 3 : 1); c.setLineDash(k === 7 ? [1.2, 1.6] : [3 * px, 2.4 * px]); c.lineCap = 'butt'; c.stroke(); c.setLineDash([]); c.lineCap = 'round'; yield; }

  if (small) return;
  yield* all(L.k, false); c.strokeStyle = INK.rail; c.lineWidth = Math.max(0.9 * px, 1.2); c.stroke(); if (s > 0.08) { c.setLineDash([0.9 * px, 7 * px]); c.lineCap = 'butt'; c.lineWidth = Math.max(4.4 * px, 4); c.stroke(); c.setLineDash([]); c.lineCap = 'round'; } yield;
  if (s > 0.16) { yield* all(L.m, false); c.strokeStyle = INK.tram; c.lineWidth = Math.max(0.8 * px, 1); c.stroke(); yield; }
  if (s >= 0.13) for (const pass of [0, 1]) for (const k of [3, 2, 1, 0]) if (lines[k]) {           // bridges lie over the river and its lines
    const w = wide(k) * 1.05; yield* path(k, true); c.lineCap = 'butt'; c.strokeStyle = pass ? INK.main : INK.edge; c.lineWidth = pass ? w : w + 2.6 * px; c.stroke(); c.lineCap = 'round';
  }
}

// Every second, fourth ... stroke on small maps, longer and lighter ones then.
function* strokes(c, h, v, x1, z1, px) {
  const s = v.scale, every = s < 0.05 ? 9 : s < 0.09 ? 5 : s < 0.18 ? 3 : 1, long = Math.min(3, Math.sqrt(every)), n = h.count; let k = 0;
  c.strokeStyle = INK.hill;
  for (let steep = 0; steep < 3; steep++) {
    c.beginPath();
    for (let i = steep; i < n; i += every) if (h.steep[i] === steep) { const x = h.x[2 * i], z = h.x[2 * i + 1]; if (x > v.x0 - 60 && x < x1 + 60 && z > v.z0 - 60 && z < z1 + 60) { c.moveTo(x, z); c.lineTo(x + h.d[i] * long, z + h.d[n + i] * long); if (++k % (SLICE * 8) === 0) yield; } }
    c.globalAlpha = 0.34 + 0.16 * steep; c.lineWidth = Math.max((0.6 + 0.35 * steep) * px, 1); c.stroke(); yield;
  }
  c.globalAlpha = 1;
}

function hatch(c, v, x1, z1, px) {                                 // fine parallel lines, in step from tile to tile
  const step = 7 * px, a = Math.floor((v.x0 - (z1 - v.z0)) / step - 1) * step; const h = z1 - v.z0, z0 = v.z0, off = ((z0 % step) + step) % step;
  c.beginPath(); for (let x = a - off; x < x1 + step; x += step) { c.moveTo(x, z0 + h); c.lineTo(x + h, z0); }
  c.strokeStyle = INK.edge; c.globalAlpha = 0.3; c.lineWidth = 0.55 * px; c.stroke(); c.globalAlpha = 1;
}
