// Draws the small map in the corner: washes for town, parks and water, streets as light strips between two lines.  The large map is drawn by the graphics chip (map_plate.js); both follow map_look.js.
// A tile is drawn step by step (a generator), so that the game stays quick; minimap.js puts tiles together.
import { INK, GREENS, WIDTH, ORDER, CASED, FROM, least } from './map_look.js';
import { TUNNEL, CLASS } from './map_data.js';

const SLICE = 700;                                                 // lines between two looks at the clock

// map: a StreetMap; v: {x0, z0 (world metres of the upper left corner), scale (pixels per metre), size (pixels)}
export function* drawTile(c, map, v) {
  const { layers: L, lines: S } = map, s = v.scale, x1 = v.x0 + v.size / s, z1 = v.z0 + v.size / s;
  const shows = (box, i, m = 0) => box[4 * i] - m < x1 && box[4 * i + 2] + m > v.x0 && box[4 * i + 1] - m < z1 && box[4 * i + 3] + m > v.z0;
  const line = (l, i, close) => { const e = l.start[i + 1]; let k = l.start[i]; c.moveTo(l.x[k], l.z[k]); for (k++; k < e; k++) c.lineTo(l.x[k], l.z[k]); if (close) c.closePath(); };
  function* all(l) { let n = 0; c.beginPath(); for (let i = 0; i < l.count; i++) if (shows(l.box, i)) { line(l, i, true); if (++n % SLICE === 0) yield; } }
  const px = 1 / s;                                                // one pixel in metres
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = INK.town; c.fillRect(0, 0, v.size, v.size); c.setTransform(s, 0, 0, s, -v.x0 * s, -v.z0 * s); c.lineJoin = 'round'; c.lineCap = 'round';

  for (const [k, colour] of GREENS) { yield* all(L[k]); c.fillStyle = colour; c.fill('evenodd'); if (s > 0.1) { c.strokeStyle = colour; c.globalCompositeOperation = 'multiply'; c.lineWidth = 1.2 * px; c.stroke(); c.globalCompositeOperation = 'source-over'; } yield; }
  yield* all(L.r); c.fillStyle = INK.water; c.fill('evenodd'); c.strokeStyle = INK.shore; c.lineWidth = Math.max(1.3 * px, 1.5); c.stroke(); yield;

  // streets: wide dark lines, then narrower light ones on top
  const wide = (k) => Math.max(WIDTH[k], least(k) * px), shown = ORDER.filter((k) => s >= FROM[k]);
  const lines = {}; for (let i = 0; i < S.count; i++) if (shows(S.box, i, 20)) { const k = S.cls[i] & CLASS; if (s >= FROM[k] && !(S.cls[i] & TUNNEL)) (lines[k] ??= []).push(i); } yield;
  const path = function* (k) { c.beginPath(); let n = 0; for (const i of lines[k] ?? []) { line(S, i, false); if (++n % SLICE === 0) yield; } };
  for (const pass of [0, 1]) for (const k of shown) {
    const w = wide(k), cased = w * s >= CASED; if (!lines[k] || !pass && !cased) continue;
    yield* path(k); c.strokeStyle = pass && cased ? (k < 3 ? INK.main : INK.street) : INK.casing; c.lineWidth = cased ? (pass ? w : w + 1.7 * px) : Math.max(k < 3 ? 1.4 * px : 0.7 * px, w * 0.35); if (pass && !cased) c.globalAlpha = k < 4 ? 0.95 : 0.6; c.stroke(); c.globalAlpha = 1; yield;
  }
  for (const k of [6, 7]) if (lines[k]) { yield* path(k); c.strokeStyle = INK.path; c.lineWidth = Math.max(0.8 * px, k === 7 ? 3 : 1); c.setLineDash(k === 7 ? [1.2, 1.6] : [3 * px, 2.4 * px]); c.lineCap = 'butt'; c.stroke(); c.setLineDash([]); c.lineCap = 'round'; yield; }
}
