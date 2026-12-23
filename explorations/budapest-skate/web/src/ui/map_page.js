// The large map: the whole city, drawn like an engraved plan.  Drag, wheel or two fingers move it, a click goes there.
import { h, text, flag, hide, button } from './dom.js';
import { TownMap, ROMAN } from './map_data.js';
import { drawTile, INK } from './map_draw.js';
import { drawLabels, drawBorders } from './map_labels.js';
import { distance } from './aim.js';
import { colour } from './minimap.js';
import { note } from './trouble.js';
import { clamp, damp } from '../core/math.js';

const TILE = 512, LEVELS = [-5, 1], WORK = 9;                      // pixels of a tile; powers of two of the pixels per metre; milliseconds of drawing per frame (the world stands still)
const SCALE = [0.026, 2.2], WHEEL = 1.0016, SNAP = 160;            // pixels per metre, smallest and largest; metres to the next street
const GRID = 128, PAN = 520;                                       // samples of the paint across a tile; pixels per second with keys and gamepad
const FADED = 0.66;                                                // how much of its colour the map loses where there is no paint: water must stay water
const CITY = { x0: -8700, x1: 13700, z0: -12500, z1: 7800 };       // the thirteen districts

export class MapPage {
  constructor(g, ui) { this.g = g; this.ui = ui; this.town = new TownMap(ui.streets); this.tiles = new Map(); this.at = { x: 0, z: 0, s: 0.2 }; this.to = { ...this.at }; this.pointers = new Map(); this.ownPad = true; this.hover = null; this.chosen = null; this.dirty = true; this.first = true; }

  build() {
    this.canvas = h('canvas', { tabindex: 0, role: 'application', 'data-arrows': 'own', 'aria-label': 'Map of Budapest. Arrow keys move it, plus and minus zoom, Enter goes to the middle.' }); this.c = this.canvas.getContext('2d');
    this.mask = h('canvas', { width: GRID, height: GRID }); this.lead = h('canvas', { width: GRID, height: GRID });
    this.field = h('input', { type: 'search', placeholder: 'Street or place', 'aria-label': 'Search for a street or a place', autocomplete: 'off', spellcheck: 'false', oninput: () => this.search(), onkeydown: (e) => this.typed(e) });
    this.list = h('ul', { class: 'found', role: 'listbox', hidden: true });
    this.tip = h('div', { class: 'tip strip', hidden: true }, this.tipName = h('b'), this.tipText = h('span'), this.tipGo = button('Go there', () => this.travel(this.chosen), { class: 'go' }));
    this.state = h('p', { class: 'state' }); this.wait = h('p', { class: 'unfold', hidden: true }, 'Unfolding the map');
    this.el = h('section', { id: 'map', class: 'page', 'aria-label': 'Map' }, this.canvas, h('i', { class: 'cross', 'aria-hidden': 'true' }), this.wait,
      h('div', { class: 'cartouche strip' }, h('h2', {}, 'Budapest'), this.state, this.field, this.list),
      h('div', { class: 'tools' }, button('+', () => this.zoom(1.7), { 'aria-label': 'Closer', class: 'tool sign' }), button('−', () => this.zoom(1 / 1.7), { 'aria-label': 'Farther', class: 'tool sign' }), button('Me', () => this.home(), { class: 'tool' }), button('City', () => this.whole(), { class: 'tool' })),
      button('Close', () => this.ui.back(), { class: 'shut strip' }), this.tip, h('p', { class: 'source' }, 'Map data © OpenStreetMap contributors'));
    this.ui.root.append(this.el); this.listen();
  }

  // ---- opening and closing ----
  enter(name, from) {
    if (!this.el) this.build(); hide(this.el, false); this.from = from; this.hover = this.chosen = null; hide(this.tip, true); this.following = false; this.resize();
    const { g } = this, d = g.districts, share = g.paint?.share ?? 1; text(this.state, g.mode === 'play' && d ? `${d.count} of ${d.list.length} districts are real` : 'Click to go somewhere');
    if (g.mode === 'title') text(this.state, '');
    if (share !== this.share || g.mode !== this.mode) { this.share = share; this.mode = g.mode; this.tiles.clear(); }
    const p = this.me(); if (this.first || Math.hypot(p[0] - (this.seen?.[0] ?? 1e9), p[2] - (this.seen?.[2] ?? 1e9)) > 200) this.home(true); this.first = false; this.seen = [...p];
    if (!this.town.ready) { hide(this.wait, false); this.town.load().then(() => { hide(this.wait, true); this.dirty = true; }, (e) => { this.town = new TownMap(this.ui.streets); note('The map did not arrive.', { key: 'map', time: 0, label: 'Ask again', act: () => { if (this.ui.screen === 'map') this.enter('map'); } }); throw e; }); }
    this.dirty = true; if (g.input.device !== 'touch') this.canvas.focus({ preventScroll: true });
  }
  leave() { hide(this.el, true); this.field.value = ''; hide(this.list, true); flag(this.el, 'going', false); }
  me() { return this.g.player?.pos ?? this.g.cam.pos; }

  resize() {
    const w = innerWidth, H = innerHeight, r = Math.min(devicePixelRatio, 2, Math.sqrt(4.2e6 / (w * H))); if (w === this.w && H === this.h && r === this.r) return;
    this.w = w; this.h = H; this.r = r; this.canvas.width = Math.round(w * r); this.canvas.height = Math.round(H * r); this.rem = parseFloat(getComputedStyle(document.documentElement).fontSize); this.dirty = true;
  }
  home(now) { const p = this.me(); this.look(p[0], p[2], Math.min(this.w, this.h) / 2600, now); }
  whole() { this.look((CITY.x0 + CITY.x1) / 2, (CITY.z0 + CITY.z1) / 2, Math.min(this.w / (CITY.x1 - CITY.x0), this.h / (CITY.z1 - CITY.z0)) * 0.96); }
  look(x, z, s, now = false) { this.to = { x, z, s: clamp(s, ...SCALE) }; if (now || this.g.settings.calm) this.at = { ...this.to }; this.dirty = true; }
  zoom(k, px = this.w / 2, py = this.h / 2) { const t = this.to, s = clamp(t.s * k, ...SCALE), x = t.x + (px - this.w / 2) / t.s, z = t.z + (py - this.h / 2) / t.s; this.to = { x: x - (px - this.w / 2) / s, z: z - (py - this.h / 2) / s, s }; this.keep(); }
  keep() { this.to.x = clamp(this.to.x, CITY.x0, CITY.x1); this.to.z = clamp(this.to.z, CITY.z0, CITY.z1); this.dirty = true; }
  world(px, py) { return [this.at.x + (px - this.w / 2) / this.at.s, this.at.z + (py - this.h / 2) / this.at.s]; }
  screen(x, z) { return [(x - this.at.x) * this.at.s + this.w / 2, (z - this.at.z) * this.at.s + this.h / 2]; }

  // ---- hands ----
  listen() {
    const c = this.canvas, P = this.pointers; let moved = 0;
    c.addEventListener('pointerdown', (e) => { if (e.button) return; if (!P.size) moved = 0; P.set(e.pointerId, [e.clientX, e.clientY]); c.setPointerCapture(e.pointerId); this.g.input.device = e.pointerType === 'touch' ? 'touch' : 'keyboard'; });
    c.addEventListener('pointermove', (e) => {
      const p = P.get(e.pointerId); if (!p) { if (e.pointerType !== 'touch') this.point(e.clientX, e.clientY); return; }
      const dx = e.clientX - p[0], dy = e.clientY - p[1], n = P.size, other = [...P].find(([id]) => id !== e.pointerId)?.[1]; moved += Math.abs(dx) + Math.abs(dy);
      if (other) { const a = Math.hypot(p[0] - other[0], p[1] - other[1]), b = Math.hypot(e.clientX - other[0], e.clientY - other[1]); if (a > 5) this.zoom(b / a, (e.clientX + other[0]) / 2, (e.clientY + other[1]) / 2); }
      P.set(e.pointerId, [e.clientX, e.clientY]); this.to.x -= dx / n / this.to.s; this.to.z -= dy / n / this.to.s; this.keep(); this.at = { ...this.to }; if (moved > 6) { hide(this.tip, true); this.hover = null; flag(c, 'held', true); }
    });
    const up = (e) => { if (!P.delete(e.pointerId)) return; flag(c, 'held', false); if (e.type === 'pointerup' && moved <= 6 && !P.size) this.pick(e); };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up); c.addEventListener('pointerleave', () => { if (!this.chosen) hide(this.tip, true); this.hover = null; this.dirty = true; });
    c.addEventListener('wheel', (e) => { e.preventDefault(); this.zoom(Math.pow(WHEEL, -e.deltaY * (e.deltaMode ? 20 : 1)), e.clientX, e.clientY); }, { passive: false });
    c.addEventListener('keydown', (e) => this.key(e)); addEventListener('resize', () => { if (this.ui.screen === 'map') this.resize(); });
  }
  key(e) {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.code];
    if (step) { this.to.x += step[0] * 90 / this.to.s; this.to.z += step[1] * 90 / this.to.s; this.keep(); e.preventDefault(); } else if (e.key === '+' || e.key === '=') this.zoom(1.4); else if (e.key === '-') this.zoom(1 / 1.4);
    else if (e.key === 'Enter') { e.preventDefault(); this.travel(this.chosen ?? this.what(this.w / 2, this.h / 2)); } else if (e.key.length === 1 && /[\p{L}/]/u.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey && !['m', 'M', 'p', 'P'].includes(e.key)) { this.field.focus(); if (e.key === '/') e.preventDefault(); }
  }

  // What lies at a point of the screen: a place that is drawn there, or the nearest street.
  what(px, py) {
    if (!this.town.ready) return null;
    const hit = this.labels?.find((l) => l.place && px > l.box[0] - 4 && px < l.box[2] + 4 && py > l.box[1] - 4 && py < l.box[3] + 4), [x, z] = this.world(px, py);
    if (hit) return { ...hit.place, sub: hit.place.sub ?? '' };
    const s = this.ui.streets.near(x, z, Math.max(30, 26 / this.at.s), 5), i = this.g.districts?.at?.(x, z) ?? 0;
    if (i < 0) return null;
    return s ? { name: s.name, sub: `${s.district}. ker.`, x: s.x, z: s.z, street: true } : { name: 'This place', sub: '', x, z };
  }
  point(px, py) { const w = this.what(px, py); if (this.chosen) return; this.hover = w; this.show(w, px, py, false); }
  pick(e) {
    const w = this.what(e.clientX, e.clientY); if (!w) { note('The city ends there.', { key: 'end', time: 3 }); return; }
    if (e.pointerType === 'touch') { this.choose(w); return; } this.travel(w);
  }
  choose(w) { this.chosen = w; this.hover = null; const [x, y] = this.screen(w.x, w.z); this.show(w, x, y, true); this.dirty = true; }
  show(w, px, py, go) {
    hide(this.tip, !w); if (!w) return;
    text(this.tipName, w.name); const p = this.me(); text(this.tipText, [w.sub, distance(Math.hypot(w.x - p[0], w.z - p[2]))].filter(Boolean).join(', ')); hide(this.tipGo, !go); flag(this.tip, 'fixed', go);
    const b = this.tip.getBoundingClientRect(), x = clamp(px + 16, 8, this.w - b.width - 8), y = py + 20 + b.height > this.h - 8 ? py - b.height - 14 : py + 20; this.tip.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
  }

  travel(w) {
    if (!w || this.ui.travels.busy) return; if (this.g.mode === 'title') { note('Choose a ticket first, then the map takes you there.', { key: 'ticket', time: 4 }); return; }
    this.chosen = null; hide(this.tip, true); this.target = w; this.ui.click(); this.ui.travel({ x: w.x, z: w.z, name: w.name, y: w.y, yaw: w.yaw, task: w.task });
  }
  follow() { flag(this.el, 'going', true); const t = this.target; this.look(t.x, t.z, Math.max(this.at.s, 1.1)); }       // while the streets there are loaded

  // ---- search ----
  search() {
    const found = this.town.ready ? this.town.find(this.field.value, innerHeight < 480 ? 4 : 8) : []; hide(this.list, !this.field.value.trim()); this.found = found; this.cursor = -1;
    this.list.replaceChildren(...(found.length ? found.map((f) => h('li', { role: 'option' }, h('button', { type: 'button', onclick: () => this.pickFound(f) }, h('b', {}, f.name), h('span', {}, f.kind === 'street' ? this.numerals(f.mask) : f.also[0] && f.also[0].length < 34 ? f.also[0] : f.kind)))) : [h('li', { class: 'none' }, this.town.ready ? 'Nothing has that name.' : 'The map is still unfolding.')]));
  }
  numerals(mask) { return ROMAN.filter((_, k) => mask >> k & 1).slice(0, 4).join(', '); }
  pickFound(f) { this.field.blur(); hide(this.list, true); this.field.value = f.name; this.look(f.x, f.z, f.kind === 'street' ? clamp(this.h * 0.5 / Math.max(300, f.length ?? 300), 0.25, 0.9) : 0.6, true); this.choose({ name: f.name, sub: f.kind === 'street' ? this.numerals(f.mask) + '. ker.' : f.kind, x: f.x, z: f.z }); this.tipGo.focus(); }
  typed(e) {
    if (e.key === 'Enter' && this.found?.length) this.pickFound(this.found[0]);
    if (e.key === 'Escape') { e.stopPropagation(); if (this.field.value) { this.field.value = ''; this.search(); } else this.canvas.focus(); }
    if (e.key === 'ArrowDown') { e.preventDefault(); e.stopPropagation(); this.list.querySelector('button')?.focus(); }
  }

  // ---- drawing ----
  update(dt) {
    if (this.ui.screen !== 'map' || !this.el) return;
    this.pad(dt); const a = this.at, t = this.to, k = 9;
    if (Math.abs(a.s / t.s - 1) > 1e-3 || Math.hypot(a.x - t.x, a.z - t.z) * a.s > 0.3) { a.s = Math.exp(damp(Math.log(a.s), Math.log(t.s), k, dt)); a.x = damp(a.x, t.x, k, dt); a.z = damp(a.z, t.z, k, dt); this.dirty = true; if (this.chosen) this.choose(this.chosen); }
    if (this.town.ready) this.work(); if (this.dirty) { this.dirty = false; this.draw(); }
  }

  pad(dt) {
    const i = this.g.input; if (i.device !== 'pad') { flag(this.el, 'aiming', false); return; } flag(this.el, 'aiming', true);
    if (this.ui.deaf) return; const [x, y] = i.move; if (x || y) { this.to.x += x * PAN * dt / this.to.s; this.to.z -= y * PAN * dt / this.to.s; this.keep(); }
    if (i.look[1]) this.zoom(Math.exp(i.look[1] * 1.6)); if (i.sprint.down) this.zoom(Math.exp(1.6 * dt)); if (i.grind.down) this.zoom(Math.exp(-1.6 * dt));
    if (i.jump.pressed) this.travel(this.what(this.w / 2, this.h / 2)); else if (i.down.pressed) this.ui.back(); else if (x || y) { const w = this.what(this.w / 2, this.h / 2); this.show(w, this.w / 2, this.h / 2, false); }
  }

  level() { return clamp(Math.ceil(Math.log2(this.at.s * this.r) - 0.12), ...LEVELS); }
  // Tiles that are in the picture; the ones in the middle are drawn first.
  work() {
    const L = this.level(), size = TILE / 2 ** L, [x0, z0] = this.world(0, 0), [x1, z1] = this.world(this.w, this.h), want = [];
    for (let j = Math.floor(z0 / size); j <= z1 / size; j++) for (let i = Math.floor(x0 / size); i <= x1 / size; i++) { const key = `${L}/${i}/${j}`, t = this.tiles.get(key); if (!t?.done) want.push([Math.hypot((i + 0.5) * size - this.at.x, (j + 0.5) * size - this.at.z), key, i, j]); }
    if (!want.length) return; want.sort((a, b) => a[0] - b[0]); const end = performance.now() + WORK;
    for (const [, key, i, j] of want) {
      let t = this.tiles.get(key); if (!t) { const canvas = h('canvas', { width: TILE, height: TILE }), c = canvas.getContext('2d'), v = { x0: i * size, z0: j * size, scale: 2 ** L, size: TILE }; t = { L, i, j, canvas, c, v, done: false, steps: drawTile(c, this.town, v) }; this.tiles.set(key, t); }
      while (performance.now() < end) if (t.steps.next().done) { this.pencil(t); t.done = true; t.steps = null; this.dirty = true; break; }
      if (performance.now() >= end) break;
    }
    const most = 4 * (Math.ceil(this.w * this.r / TILE) + 1) * (Math.ceil(this.h * this.r / TILE) + 1); if (this.tiles.size > most) for (const [k, t] of this.tiles) { if (this.tiles.size <= most) break; if (t.L !== L && t.L !== LEVELS[0]) this.tiles.delete(k); }
  }

  pencil(t) {                                                      // where there is no paint the map is a drawing
    const { g } = this; if (!g.paint || g.mode === 'explore') return;
    const m = this.mask.getContext('2d', { willReadFrequently: true }), l = this.lead.getContext('2d'), bits = m.createImageData(GRID, GRID), step = TILE / t.v.scale / GRID, c = t.c;
    for (let j = 0, k = 3; j < GRID; j++) for (let i = 0; i < GRID; i++, k += 4) bits.data[k] = 255 * (1 - colour(g.paint.at(t.v.x0 + (i + 0.5) * step, t.v.z0 + (j + 0.5) * step)));
    m.putImageData(bits, 0, 0); l.globalCompositeOperation = 'copy'; l.drawImage(this.mask, 0, 0); l.globalCompositeOperation = 'source-in'; l.fillStyle = '#f7f5f0'; l.fillRect(0, 0, GRID, GRID);
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'saturation'; c.globalAlpha = FADED; c.drawImage(this.mask, 0, 0, TILE, TILE); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 0.3; c.drawImage(this.lead, 0, 0, TILE, TILE); c.globalAlpha = 1;
  }

  draw() {
    const { c, r, at } = this; c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = INK.paper; c.fillRect(0, 0, this.canvas.width, this.canvas.height); if (!this.town.ready) return;
    const L = this.level(), list = [...this.tiles.values()].filter((t) => t.done && t.L <= L).sort((a, b) => a.L - b.L), k = at.s * r; c.imageSmoothingQuality = 'high';
    for (const t of list) { const size = TILE / 2 ** t.L, x = Math.round((t.i * size - at.x) * k + this.canvas.width / 2), y = Math.round((t.j * size - at.z) * k + this.canvas.height / 2), x1 = Math.round(((t.i + 1) * size - at.x) * k + this.canvas.width / 2), y1 = Math.round(((t.j + 1) * size - at.z) * k + this.canvas.height / 2); if (x < this.canvas.width && y < this.canvas.height && x1 > 0 && y1 > 0) c.drawImage(t.canvas, x, y, x1 - x, y1 - y); }
    c.setTransform(r, 0, 0, r, 0, 0); drawBorders(c, this); this.labels = drawLabels(c, this);
  }
}
