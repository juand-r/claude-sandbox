// Names and marks on the large map.  They are drawn over the shapes in their own size, sharp and upright while one zooms; what does not fit is left out.
import { ROMAN } from './map_data.js';
import { INK } from './map_look.js';
import { HALO } from './map_glyphs.js';

const FROM = [0, 0.03, 0.085, 0.34, 0.9];                          // pixels per metre from which on a place of rank 1..4 is written
const NUMERALS = 0.2;                                              // numerals of the districts disappear on closer maps
const COLOUR = { hill: '#6e4f2f', park: '#4c5f2c', island: '#4c5f2c', bath: '#1f5f7a', station: '#3c3c44', quarter: '#6b655a', square: '#4f4a42', bridge: '#4f4a42' };
const DONE = '#1f4a63';                                            // the player, and what is done
// The river has no name in the data as a line, so it is written by hand in the middle of the water: x, z, degrees, smallest and largest scale
export const DUNA = [[1040, 1265, 51, 0.05, 1], [185, -1350, 88, 0.05, 1], [432, 330, 65, 0.2, 1], [1465, -5400, -67, 0.025, 1], [1165, 5100, -66, 0.025, 1], [1970, 2600, 73, 0.1, 1]];

class Room {                                                       // the free space of the picture
  constructor(w, h) { this.w = w; this.h = h; this.boxes = []; }
  free(b) { return b[0] > 4 && b[1] > 4 && b[2] < this.w - 4 && b[3] < this.h - 4 && !this.boxes.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]); }
  take(b) { this.boxes.push(b); }
}

const finished = (g, i) => g.mode === 'play' && g.districts?.list.find((d) => d.roman === ROMAN[i])?.real;

// c: a Pen (map_glyphs.js).  Returns what can be pointed at: [{box: [x0, y0, x1, y1], place}]
export function drawLabels(c, m) {
  const { at, w, h, g, rem, town } = m, room = new Room(w, h), out = [], s = at.s, X = (x) => (x - at.x) * s + w / 2, Y = (z) => (z - at.z) * s + h / 2, seen = (x, y, b = 60) => x > -b && y > -b && x < w + b && y < h + b;
  for (const e of m.el.querySelectorAll('.cartouche, .tools, .shut, .source')) { const b = e.getBoundingClientRect(); room.take([b.left, b.top, b.right, b.bottom]); }

  // the player, the tasks, the enemy
  const p = m.me(), px = X(p[0]), py = Y(p[2]); me(c, px, py, rem, g.player?.heading ?? g.cam.yaw); room.take([px - rem * 0.8, py - rem * 0.8, px + rem * 0.8, py + rem * 0.8]);
  const active = g.mode === 'play' ? g.missions?.active : null; if (active?.target) dot(c, X(active.target[0]), Y(active.target[2]), rem * 0.5, INK.district, true);
  if (g.mode === 'play') for (const t of g.missions?.all ?? g.missions?.list ?? []) {
    const x = X(t.start[0]), y = Y(t.start[2]); if (!seen(x, y, 0)) continue; const r = rem * (s < 0.06 ? 0.27 : 0.42), box = [x - r, y - r, x + r, y + r];
    if (t.result) tick(c, x, y, r); else dot(c, x, y, r, INK.district, false); room.take(box); out.push({ box, place: { name: t.title, task: t.id, sub: t.result ? 'a task, done' : 'a task', x: t.start[0], z: t.start[2], y: t.start[1] + 3, yaw: t.start[3] } });
    if (s > 0.12 && !t.result) { const f = 0.92 * rem, tw = c.width('Hand', f, t.title), b = [x + r + 4, y - rem * 0.6, x + r + 8 + tw, y + rem * 0.6]; if (room.free(b)) { c.write('Hand', f, t.title, x + r + 5 + tw / 2, y, INK.district); room.take(b); } }
  }
  if (g.mode === 'play' && g.enemy?.active) { const x = X(g.enemy.pos[0]), y = Y(g.enemy.pos[2]); dot(c, x, y, rem * 0.5, INK.text, false); }

  if (s < NUMERALS) town.districts.forEach((d, i) => {             // numerals of the districts, large on small maps
    const x = X(d.x), y = Y(d.z), big = rem * (s < 0.05 ? 1.7 : 2.3), name = g.districts?.list.find((q) => q.roman === ROMAN[i])?.name, tw = Math.max(c.width('Sign', big, ROMAN[i]), 20), b = [x - tw / 2 - 3, y - big * 0.55, x + tw / 2 + 3, y + big * 0.55]; if (!seen(x, y) || !room.free(b)) return;
    c.write('Sign', big, ROMAN[i], x, y, finished(g, i) ? DONE : INK.district, { halo: 5 }); room.take(b);
    if (name && s > 0.05) { const q = rem * 0.95, nw = c.width('Sign', q, name), nb = [x - nw / 2, y + big * 0.55, x + nw / 2, y + big * 0.55 + rem * 1.15]; if (room.free(nb)) { c.write('Sign', q, name, x, y + big * 0.55 + rem * 0.5, INK.district); room.take(nb); } }
  });

  for (const [x, z, a, from, to] of DUNA) if (s >= from && s < to) along(c, room, 'DUNA', X(x), Y(z), a / 57.3, rem * Math.min(2, 1 + s * 2.2), '#2f6a86', 0.22);

  for (const q of town.places) {
    if (s < FROM[q.rank]) break;                                   // sorted by rank
    const x = X(q.x), y = Y(q.z); if (!seen(x, y)) continue;
    const size = rem * (q.rank === 1 ? 1.12 : q.rank === 2 ? 1 : 0.88), area = q.kind === 'quarter' || q.kind === 'island' || q.kind === 'park', tw = c.width('Sign', size, q.name), r = area ? 0 : rem * 0.26, spot = [x - r, y - r, x + r, y + r];
    if (q.kind === 'quarter' && (s < 0.05 || s > 0.5)) continue; if (r && !room.free(spot)) continue;
    const tries = area ? [[x - tw / 2, y - size / 2]] : [[x + r + 3, y - size / 2], [x - r - 3 - tw, y - size / 2], [x - tw / 2, y - r - size - 1], [x - tw / 2, y + r + 1]];
    const t = tries.map(([l, u]) => [l - 1, u, l + tw + 1, u + size]).find((b) => room.free(b)); if (!t && q.rank > 2) continue;
    if (r) { symbol(c, q.kind, x, y, r); room.take(spot); }
    if (t) { c.write('Sign', size, q.name, (t[0] + t[2]) / 2, (t[1] + t[3]) / 2 + size * 0.04, COLOUR[q.kind] ?? INK.text); room.take(t); }
    out.push({ box: t ? [Math.min(t[0], spot[0]), Math.min(t[1], spot[1]), Math.max(t[2], spot[2]), Math.max(t[3], spot[3])] : spot, place: q });
  }

  if (s > 0.16) for (const n of town.streets.byLength ??= [...town.streets.names].sort((a, b) => b.known - a.known || b.length - a.length)) {
    if (s < 0.42 && !n.known) break; const x = X(n.x), y = Y(n.z); if (!seen(x, y, 0)) continue;
    const size = rem * (n.known ? 0.95 : 0.8); if (n.length * s < c.width('Sign', size, n.name) * 0.95) continue;
    along(c, room, n.name, x, y, n.yaw - Math.PI / 2, size, '#4a463f', 0);
  }
  if (m.chosen) dot(c, X(m.chosen.x), Y(m.chosen.z), rem * 0.45, INK.district, true); return out;
}

// A name along a street or the river, never upside down.
function along(c, room, s, x, y, a, size, colour, spread) {
  while (a > Math.PI / 2) a -= Math.PI; while (a <= -Math.PI / 2) a += Math.PI;
  const gap = size * spread, tw = c.width('Sign', size, s) + gap * (s.length - 1), n = Math.max(2, Math.round(tw / size)), boxes = [];
  for (let i = 0; i <= n; i++) { const t = (i / n - 0.5) * (tw - size * 0.6), bx = x + Math.cos(a) * t, by = y + Math.sin(a) * t, r = size * 0.5, b = [bx - r, by - r, bx + r, by + r]; if (!room.free(b)) return; boxes.push(b); }
  boxes.forEach((b) => room.take(b)); c.write('Sign', size, s, x, y, colour, { halo: gap ? 2.5 : 3, angle: a, gap });
}

// ---- marks ----
function me(c, x, y, r, yaw) { c.mark('disc', x, y, r * 0.78, DONE + '38'); c.mark('arrow', x, y, r, HALO, { more: 1.25, angle: yaw }); c.mark('arrow', x, y, r, DONE, { angle: yaw }); }
function dot(c, x, y, r, colour, full) { c.mark('disc', x, y, r, full ? HALO : colour, { more: 1 }); c.mark('disc', x, y, r, full ? colour : HALO, { more: -1 }); if (!full) c.mark('disc', x, y, r * 0.35, colour); }
function tick(c, x, y, r) { c.mark('tick', x, y, r, HALO, { half: 2.5 }); c.mark('tick', x, y, r, DONE, { half: 1 }); }
const SYMBOL = { church: 'church', hill: 'hill', bath: 'bath', station: 'block', museum: 'square', stage: 'square' };
function symbol(c, kind, x, y, r) { const name = SYMBOL[kind] ?? 'ring', full = name === 'block'; c.mark(name, x, y, r, HALO, full ? { more: 2.25 } : { half: 2.25 }); c.mark(name, x, y, r, COLOUR[kind] ?? INK.text, full ? { more: 0.8 } : { half: 0.8 }); }
