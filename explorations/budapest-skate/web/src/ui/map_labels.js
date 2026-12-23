// Names and marks on the large map.  They are drawn over the tiles, so they stay sharp and upright while one zooms; what does not fit is left out.
import { ROMAN } from './map_data.js';
import { INK } from './map_draw.js';

const FROM = [0, 0.03, 0.085, 0.34, 0.9];                          // pixels per metre from which on a place of rank 1..4 is written
const BORDERS = 0.45, NUMERALS = 0.2;                              // borders and numerals of the districts disappear on closer maps
const HALO = '#f7f3ea', COLOUR = { hill: '#6e4f2f', park: '#4c5f2c', island: '#4c5f2c', bath: '#1f5f7a', station: '#3c3c44', quarter: '#6b655a', square: '#4f4a42', bridge: '#4f4a42' };
// The river has no name in the data as a line, so it is written by hand: x, z, degrees, smallest and largest scale
const DUNA = [[395, 1130, 62, 0.05, 1], [160, -1350, 82, 0.05, 1], [1440, -5400, -58, 0.025, 1], [2130, 5150, 78, 0.025, 1], [1790, 2580, 58, 0.1, 1]];

const widths = new Map();
function width(c, font, s) { const k = font + s; let w = widths.get(k); if (w === undefined) { c.font = font; w = c.measureText(s).width; widths.set(k, w); } return w; }

class Room {                                                       // the free space of the picture
  constructor(w, h) { this.w = w; this.h = h; this.boxes = []; }
  free(b) { return b[0] > 4 && b[1] > 4 && b[2] < this.w - 4 && b[3] < this.h - 4 && !this.boxes.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]); }
  take(b) { this.boxes.push(b); }
}

function write(c, s, x, y, colour, halo = 3.4) { c.lineWidth = halo; c.strokeStyle = HALO; c.strokeText(s, x, y); c.fillStyle = colour; c.fillText(s, x, y); }

const finished = (g, i) => g.mode === 'play' && g.districts?.list.find((d) => d.roman === ROMAN[i])?.real;

export function drawBorders(c, m) {
  const { at, w, h, g } = m, d = m.town.layers.d; if (at.s > BORDERS) return;
  c.lineJoin = 'round';
  for (const dash of [null, [7, 4]]) {                             // a light band with a broken red line on it, as on old plans
    c.beginPath(); for (let i = 0; i < d.count; i++) { for (let k = d.start[i], e = d.start[i + 1]; k < e; k++) { const x = (d.x[k] - at.x) * at.s + w / 2, y = (d.z[k] - at.z) * at.s + h / 2; if (k === d.start[i]) c.moveTo(x, y); else c.lineTo(x, y); } c.closePath(); }
    c.strokeStyle = dash ? INK.district : '#f0c9ae'; c.lineWidth = dash ? 1.2 : 4.5; c.globalAlpha = dash ? 0.85 : 0.5; c.setLineDash(dash ?? []); c.stroke();
  }
  c.setLineDash([]); c.globalAlpha = 1;
}

// Returns what can be pointed at: [{box: [x0, y0, x1, y1], place}]
export function drawLabels(c, m) {
  const { at, w, h, g, rem, town } = m, room = new Room(w, h), out = [], s = at.s, X = (x) => (x - at.x) * s + w / 2, Y = (z) => (z - at.z) * s + h / 2, seen = (x, y, b = 60) => x > -b && y > -b && x < w + b && y < h + b;
  for (const e of m.el.querySelectorAll('.cartouche, .tools, .shut')) { const b = e.getBoundingClientRect(); room.take([b.left, b.top, b.right, b.bottom]); }
  c.textBaseline = 'middle'; c.lineJoin = 'round'; c.textAlign = 'center';

  // the player, the tasks, the enemy
  const p = m.me(), px = X(p[0]), py = Y(p[2]); me(c, px, py, rem, g.player?.heading ?? g.cam.yaw); room.take([px - rem * 0.8, py - rem * 0.8, px + rem * 0.8, py + rem * 0.8]);
  const active = g.mode === 'play' ? g.missions?.active : null; if (active?.target) dot(c, X(active.target[0]), Y(active.target[2]), rem * 0.5, INK.district, true);
  if (g.mode === 'play') for (const t of g.missions?.all ?? g.missions?.list ?? []) {
    const x = X(t.start[0]), y = Y(t.start[2]); if (!seen(x, y, 0)) continue; const r = rem * (s < 0.06 ? 0.27 : 0.42), box = [x - r, y - r, x + r, y + r];
    if (t.result) tick(c, x, y, r); else dot(c, x, y, r, INK.district, false); room.take(box); out.push({ box, place: { name: t.title, task: t.id, sub: t.result ? 'a task, done' : 'a task', x: t.start[0], z: t.start[2], y: t.start[1] + 3, yaw: t.start[3] } });
    if (s > 0.12 && !t.result) { const f = `${0.92 * rem}px "Pamacs Hand"`, tw = width(c, f, t.title), b = [x + r + 4, y - rem * 0.6, x + r + 8 + tw, y + rem * 0.6]; if (room.free(b)) { c.font = f; c.textAlign = 'left'; write(c, t.title, x + r + 5, y, INK.district); c.textAlign = 'center'; room.take(b); } }
  }
  if (g.mode === 'play' && g.enemy?.active) { const x = X(g.enemy.pos[0]), y = Y(g.enemy.pos[2]); dot(c, x, y, rem * 0.5, INK.text, false); }

  if (s < NUMERALS) town.districts.forEach((d, i) => {             // numerals of the districts, large on small maps
    const x = X(d.x), y = Y(d.z), big = rem * (s < 0.05 ? 1.7 : 2.3), f = `${big}px "Pamacs Sign"`, name = g.districts?.list.find((q) => q.roman === ROMAN[i])?.name, tw = Math.max(width(c, f, ROMAN[i]), 20), b = [x - tw / 2 - 3, y - big * 0.55, x + tw / 2 + 3, y + big * 0.55]; if (!seen(x, y) || !room.free(b)) return;
    c.font = f; write(c, ROMAN[i], x, y, finished(g, i) ? '#1f4a63' : INK.district, 5); room.take(b);
    if (name && s > 0.05) { const q = `${rem * 0.95}px "Pamacs Sign"`, nw = width(c, q, name), nb = [x - nw / 2, y + big * 0.55, x + nw / 2, y + big * 0.55 + rem * 1.15]; if (room.free(nb)) { c.font = q; write(c, name, x, y + big * 0.55 + rem * 0.5, INK.district); room.take(nb); } }
  });

  for (const [x, z, a, from, to] of DUNA) if (s >= from && s < to) along(c, room, 'DUNA', X(x), Y(z), a / 57.3, rem * Math.min(2, 1 + s * 2.2), '#2f6a86', 0.22);

  for (const q of town.places) {
    if (s < FROM[q.rank]) break;                                   // sorted by rank
    const x = X(q.x), y = Y(q.z); if (!seen(x, y)) continue;
    const size = rem * (q.rank === 1 ? 1.12 : q.rank === 2 ? 1 : 0.88), f = `${size}px "Pamacs Sign"`, area = q.kind === 'quarter' || q.kind === 'island' || q.kind === 'park', tw = width(c, f, q.name), r = area ? 0 : rem * 0.26, spot = [x - r, y - r, x + r, y + r];
    if (q.kind === 'quarter' && (s < 0.05 || s > 0.5)) continue; if (r && !room.free(spot)) continue;
    const tries = area ? [[x - tw / 2, y - size / 2]] : [[x + r + 3, y - size / 2], [x - r - 3 - tw, y - size / 2], [x - tw / 2, y - r - size - 1], [x - tw / 2, y + r + 1]];
    const t = tries.map(([l, u]) => [l - 1, u, l + tw + 1, u + size]).find((b) => room.free(b)); if (!t && q.rank > 2) continue;
    if (r) { symbol(c, q.kind, x, y, r); room.take(spot); }
    if (t) { c.font = f; write(c, q.name, (t[0] + t[2]) / 2, (t[1] + t[3]) / 2 + size * 0.04, COLOUR[q.kind] ?? INK.text); room.take(t); }
    out.push({ box: t ? [Math.min(t[0], spot[0]), Math.min(t[1], spot[1]), Math.max(t[2], spot[2]), Math.max(t[3], spot[3])] : spot, place: q });
  }

  if (s > 0.16) for (const n of town.streets.byLength ??= [...town.streets.names].sort((a, b) => b.known - a.known || b.length - a.length)) {
    if (s < 0.42 && !n.known) break; const x = X(n.x), y = Y(n.z); if (!seen(x, y, 0)) continue;
    const size = rem * (n.known ? 0.95 : 0.8); if (n.length * s < width(c, `${size}px "Pamacs Sign"`, n.name) * 0.95) continue;
    along(c, room, n.name, x, y, n.yaw - Math.PI / 2, size, '#4a463f', 0);
  }
  if (m.chosen) dot(c, X(m.chosen.x), Y(m.chosen.z), rem * 0.45, INK.district, true); return out;
}

// A name along a street or the river, never upside down.
function along(c, room, s, x, y, a, size, colour, spread) {
  while (a > Math.PI / 2) a -= Math.PI; while (a <= -Math.PI / 2) a += Math.PI;
  const f = `${size}px "Pamacs Sign"`, gap = size * spread, chars = spread ? [...s] : null, tw = width(c, f, s) + (chars ? gap * (chars.length - 1) : 0), n = Math.max(2, Math.round(tw / size)), boxes = [];
  for (let i = 0; i <= n; i++) { const t = (i / n - 0.5) * (tw - size * 0.6), bx = x + Math.cos(a) * t, by = y + Math.sin(a) * t, r = size * 0.5, b = [bx - r, by - r, bx + r, by + r]; if (!room.free(b)) return; boxes.push(b); }
  boxes.forEach((b) => room.take(b)); c.save(); c.translate(x, y); c.rotate(a); c.font = f;
  if (chars) { let l = -tw / 2; for (const k of chars) { const kw = width(c, f, k); write(c, k, l + kw / 2, 0, colour, 2.5); l += kw + gap; } } else write(c, s, 0, 0, colour, 3);
  c.restore();
}

// ---- marks ----
function me(c, x, y, r, yaw) {
  c.beginPath(); c.arc(x, y, r * 0.78, 0, 7); c.fillStyle = 'rgb(31 74 99 / .22)'; c.fill(); c.save(); c.translate(x, y); c.rotate(yaw);
  c.beginPath(); c.moveTo(0, -r * 0.72); c.lineTo(r * 0.46, r * 0.55); c.lineTo(0, r * 0.28); c.lineTo(-r * 0.46, r * 0.55); c.closePath(); c.fillStyle = '#1f4a63'; c.strokeStyle = HALO; c.lineWidth = 2.5; c.stroke(); c.fill(); c.restore();
}
function dot(c, x, y, r, colour, full) { c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = full ? colour : HALO; c.fill(); c.lineWidth = 2; c.strokeStyle = full ? HALO : colour; c.stroke(); if (!full) { c.beginPath(); c.arc(x, y, r * 0.35, 0, 7); c.fillStyle = colour; c.fill(); } }
function tick(c, x, y, r) { for (const [colour, l] of [[HALO, 5], ['#1f4a63', 2]]) { c.beginPath(); c.moveTo(x - r * 0.8, y); c.lineTo(x - r * 0.1, y + r * 0.7); c.lineTo(x + r, y - r * 0.8); c.strokeStyle = colour; c.lineWidth = l; c.stroke(); } }

function symbol(c, kind, x, y, r) {
  const shape = () => {
    c.beginPath();
    if (kind === 'church') { c.moveTo(x, y - r); c.lineTo(x, y + r); c.moveTo(x - r * 0.65, y - r * 0.3); c.lineTo(x + r * 0.65, y - r * 0.3); } else if (kind === 'hill') { c.moveTo(x - r, y + r * 0.7); c.lineTo(x, y - r * 0.8); c.lineTo(x + r, y + r * 0.7); }
    else if (kind === 'bath') { for (const d of [-0.5, 0.4]) { c.moveTo(x - r, y + r * d); c.quadraticCurveTo(x - r / 2, y + r * (d - 0.7), x, y + r * d); c.quadraticCurveTo(x + r / 2, y + r * (d + 0.7), x + r, y + r * d); } } else if (kind === 'station' || kind === 'museum' || kind === 'stage') c.rect(x - r * 0.7, y - r * 0.7, r * 1.4, r * 1.4);
    else c.arc(x, y, r * 0.62, 0, 7);
  };
  shape(); c.strokeStyle = HALO; c.lineWidth = 4.5; c.stroke(); shape(); c.strokeStyle = COLOUR[kind] ?? INK.text; c.lineWidth = 1.6; c.stroke(); if (kind === 'station') { c.fillStyle = COLOUR.station; c.fill(); }
}
