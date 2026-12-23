// The small round map in the corner: north is up, the player stands in the middle, streets take on colour where the paint is.
// The map comes from tiles that are drawn in small steps between the frames; the dial itself is put together a few times per second.
import { h, svg, text, flag, hide } from './dom.js';
import { drawTile, INK } from './map_draw.js';
import { ROMAN } from './map_data.js';

const REACH = 240, EVERY = 0.2;                                    // metres from the middle to the rim; seconds between two pictures
const TILE = 256, KEPT = 14, WORK = 0.7;                           // pixels of a tile, tiles in memory, milliseconds of drawing per frame
const GRID = 48;                                                   // samples of the paint across the dial
export const colour = (paint) => Math.min(1, Math.max(0, (paint - 0.3) / 0.4));       // the edge of the paint lies at 0.5 (game/paint.js)

export class MiniMap {
  constructor(g, ui) {
    this.g = g; this.ui = ui; this.tiles = new Map(); this.wait = 0; this.canvas = h('canvas'); this.c = this.canvas.getContext('2d');
    this.mask = h('canvas', { width: GRID, height: GRID }); this.m = this.mask.getContext('2d', { willReadFrequently: true }); this.bits = this.m.createImageData(GRID, GRID); this.lead = h('canvas', { width: GRID, height: GRID }); this.l = this.lead.getContext('2d');
    this.arrow = svg('path', { class: 'me', d: 'M50 41L55.5 58.5L50 55L44.5 58.5Z' });
    this.arcs = ROMAN.map((_, i) => svg('path', { class: 'arc', d: arc(i) })); this.ticks = ROMAN.map((_, i) => svg('path', { class: 'arc part', d: arc(i), pathLength: 3 }));
    this.el = h('button', { type: 'button', class: 'dial', onclick: () => ui.open('map') }, this.canvas,
      svg('svg', { viewBox: '0 0 100 100', 'aria-hidden': 'true' }, svg('circle', { class: 'rim', cx: 50, cy: 50, r: 46.2 }), ...this.arcs, ...this.ticks, this.arrow), h('span', { class: 'north', 'aria-hidden': 'true' }, 'N'), this.count = h('span', { class: 'count' }));
    this.news();
  }

  news() {                                                         // the state of the districts has changed
    const { districts: d } = this.g, n = d?.count ?? 0; text(this.count, d ? `${n} of ${d.list.length}` : ''); hide(this.count, !d); this.el.setAttribute('aria-label', d ? `Map. ${n} of ${d.list.length} districts are real` : 'Map');
    ROMAN.forEach((r, i) => { const x = d?.list.find((q) => q.roman === r); flag(this.arcs[i], 'real', !!x?.real); if (x) { this.arcs[i].style.setProperty('--of', x.color ?? ''); this.ticks[i].setAttribute('stroke-dasharray', `${3 * (x.done ?? 0) / x.tasks.length} 9`); } });
  }

  turn() { const p = this.g.player, a = p ? p.heading : this.g.cam.yaw; if (Math.abs(a - (this.a ?? 9)) > 0.01) { this.a = a; this.arrow.setAttribute('transform', `rotate(${(a * 57.2958).toFixed(0)} 50 50)`); } }

  update(dt, now) {
    const { streets } = this.ui; if (!streets.ready) return;
    this.work(); if ((this.wait -= dt) > 0) return;
    this.wait = EVERY; this.draw(this.g.player?.pos ?? this.g.cam.pos);
  }

  // ---- tiles ----
  tile(i, j, near) {
    const key = i + ',' + j; let t = this.tiles.get(key);
    if (!t) {
      const canvas = h('canvas', { width: TILE, height: TILE }), size = TILE / this.scale; t = { canvas, done: false, steps: drawTile(canvas.getContext('2d'), this.ui.streets, { x0: i * size, z0: j * size, scale: this.scale, size: TILE }) };
      this.tiles.set(key, t);
    }
    t.used = this.tick; t.near = near; return t;
  }
  work() {
    let t = null; for (const x of this.tiles.values()) if (!x.done && (!t || x.near > t.near)) t = x; if (!t) return;
    const end = performance.now() + WORK; do { if (t.steps.next().done) { t.done = true; t.steps = null; if (t.near) this.wait = 0; break; } } while (performance.now() < end);
  }

  // ---- the dial ----
  draw(p) {
    const { g, c, canvas } = this, px = Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2)); if (!px) return;
    if (px !== this.px) { this.px = px; canvas.width = canvas.height = px; this.scale = px / 2 / REACH; this.tiles.clear(); }
    const s = this.scale, size = TILE / s, x0 = p[0] - REACH, z0 = p[2] - REACH, x1 = p[0] + REACH, z1 = p[2] + REACH; this.tick = (this.tick ?? 0) + 1;
    c.globalCompositeOperation = 'source-over'; c.fillStyle = INK.town; c.fillRect(0, 0, px, px);
    for (let j = Math.floor((z0 - size / 3) / size); j <= (z1 + size / 3) / size; j++) for (let i = Math.floor((x0 - size / 3) / size); i <= (x1 + size / 3) / size; i++) {
      const seen = i * size < x1 && (i + 1) * size > x0 && j * size < z1 && (j + 1) * size > z0, t = this.tile(i, j, seen ? 1 : 0); if (t.done && seen) c.drawImage(t.canvas, Math.round((i * size - x0) * s), Math.round((j * size - z0) * s));
    }
    if (this.tiles.size > KEPT) for (const [k, t] of this.tiles) if (t.used !== this.tick) this.tiles.delete(k);
    if (g.paint && g.mode !== 'explore') this.pencil(c, px, (i, j) => g.paint.at(x0 + (i + 0.5) / GRID * 2 * REACH, z0 + (j + 0.5) / GRID * 2 * REACH));
    this.marks(p, s, px);
  }

  // Where there is no paint yet the map is a drawing: without colour and lighter.
  pencil(c, px, at) {
    const { bits, m, l, mask, lead } = this;
    for (let j = 0, k = 3; j < GRID; j++) for (let i = 0; i < GRID; i++, k += 4) bits.data[k] = 255 * (1 - colour(at(i, j)));
    m.putImageData(bits, 0, 0);
    c.globalCompositeOperation = 'saturation'; c.drawImage(mask, 0, 0, px, px); c.globalCompositeOperation = 'source-over';
    l.globalCompositeOperation = 'copy'; l.drawImage(mask, 0, 0); l.globalCompositeOperation = 'source-in'; l.fillStyle = '#f7f5f0'; l.fillRect(0, 0, GRID, GRID); c.globalAlpha = 0.5; c.drawImage(lead, 0, 0, px, px); c.globalAlpha = 1;
  }

  marks(p, s, px) {
    const { g, c } = this, r = px / 2, dot = (t, colour, size, hollow) => {
      let x = (t[0] - p[0]) * s, y = (t[2] - p[2]) * s; const d = Math.hypot(x, y), far = r - size * 1.6; if (d > far) { x *= far / d; y *= far / d; }
      c.beginPath(); c.arc(r + x, r + y, size, 0, 7); c.fillStyle = hollow ? '#fbf9f4' : colour; c.fill(); c.lineWidth = px / 70; c.strokeStyle = hollow ? colour : '#fbf9f4'; c.stroke();
    }, u = px / 26;
    if (g.mode === 'play') {
      const a = g.missions?.active; if (!a) for (const o of (g.missions?.offers ?? []).slice(0, 6)) if (!o.result) dot(o.start, '#a63a24', u * 0.75, true);
      if (g.enemy?.active) dot(g.enemy.pos, '#262a32', u * 0.95, true); if (a?.target) dot(a.target, '#a63a24', u, false);
    }
  }
}

function arc(i) {                                                  // one of thirteen pieces of the rim, the first begins at the top
  const n = ROMAN.length, gap = 0.035, a = (i + gap) / n * 2 * Math.PI, b = (i + 1 - gap) / n * 2 * Math.PI, r = 46.2, p = (t) => `${(50 + r * Math.sin(t)).toFixed(2)} ${(50 - r * Math.cos(t)).toFixed(2)}`;
  return `M${p(a)}A${r} ${r} 0 0 1 ${p(b)}`;
}
