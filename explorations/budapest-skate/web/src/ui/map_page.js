// The large map: the whole city, drawn like an engraved plan.  Drag, wheel or two fingers move it, a click goes there.
//
// It lies on the canvas of the game and is drawn by the same graphics context (map_plate.js, map_glyphs.js), while the world stands still and has given back its targets
// (`lend` in render/renderer.js): opening the map lowers the memory.  Before, it had a canvas of its own and up to 120 tiles of a megabyte, and tablets lost the whole picture.
import { h, text, flag, hide, button } from './dom.js';
import { TownMap, ROMAN } from './map_data.js';
import { MapPlate } from './map_plate.js';
import { Pen } from './map_glyphs.js';
import { drawLabels } from './map_labels.js';
import { distance } from './aim.js';
import { note } from './trouble.js';
import { clamp, damp } from '../core/math.js';

// The canvas is as sharp as the memory allows that the city has given back: it may take that, less the shapes of the map and something to spare, and so the memory never rises.  Browsers
// keep up to three copies of a canvas, 4 bytes for each pixel.  It grows only when the first map is complete: by then the chip has really let go of what it was told to free.
const BYTES = 3 * 4, SHAPES = 9e6, SPARE = 10e6, SHARE = [1, 0.5, 0];              // SHARE: how much of that is used, by `thrift` of the settings
const WORK = 9;                                                    // milliseconds per frame for shapes that are still missing (the world stands still)
const SCALE = [0.026, 2.2], WHEEL = 1.0016, SNAP = 160;            // pixels per metre, smallest and largest; metres to the next street
const SHORT = 4, LONG = 34;                                        // letters of a second name that is worth showing: no abbreviations, and it has to fit
const PAN = 520;                                                   // pixels per second with keys and gamepad
const CITY = { x0: -8700, x1: 13700, z0: -12500, z1: 7800 };       // the thirteen districts

export class MapPage {
  constructor(g, ui) { this.g = g; this.ui = ui; this.town = new TownMap(ui.streets); this.plate = new MapPlate(g, this.town); this.pen = new Pen(g); this.complete = false; this.at = { x: 0, z: 0, s: 0.2 }; this.to = { ...this.at }; this.pointers = new Map(); this.ownPad = true; this.hover = null; this.chosen = null; this.dirty = true; this.first = true; }

  build() {
    this.table = h('div', { class: 'table', tabindex: 0, role: 'application', 'data-arrows': 'own', 'aria-label': 'Map of Budapest. Arrow keys move it, plus and minus zoom, Enter goes to the middle.' });
    this.field = h('input', { type: 'search', placeholder: 'Street or place', 'aria-label': 'Search for a street or a place', autocomplete: 'off', spellcheck: 'false', oninput: () => this.search(), onkeydown: (e) => this.typed(e) });
    this.list = h('ul', { class: 'found', role: 'listbox', hidden: true });
    this.tip = h('div', { class: 'tip strip', hidden: true }, this.tipName = h('b'), this.tipText = h('span'), this.tipGo = button('Go there', () => this.travel(this.chosen), { class: 'go' }));
    this.state = h('p', { class: 'state' }); this.wait = h('p', { class: 'unfold', hidden: true }, 'Unfolding the map');
    this.el = h('section', { id: 'map', class: 'page', 'aria-label': 'Map' }, this.table, h('i', { class: 'cross', 'aria-hidden': 'true' }), this.wait,
      h('div', { class: 'cartouche strip' }, h('h2', {}, 'Budapest'), this.state, this.field, this.list),
      this.tools = h('div', { class: 'tools' }, button('+', () => this.zoom(1.7), { 'aria-label': 'Closer', class: 'tool sign' }), button('–', () => this.zoom(1 / 1.7), { 'aria-label': 'Farther', class: 'tool sign' }), button('Me', () => this.home(), { class: 'tool' }), button('City', () => this.whole(), { class: 'tool' })),
      button('Close', () => this.ui.back(), { class: 'shut strip' }), this.tip, h('p', { class: 'source' }, 'Map data © OpenStreetMap contributors'));
    this.ui.root.append(this.el); this.listen(); this.plate.start(); this.pen.start().then(() => { this.letters = true; this.dirty = true; });
  }

  // ---- opening and closing ----
  enter(name, from) {
    if (!this.el) this.build(); hide(this.el, false); this.from = from; this.hover = this.chosen = null; hide(this.tip, true); this.following = false; this.complete = this.sharp = false; this.resize();
    const { g } = this, d = g.districts; text(this.state, g.mode === 'title' ? '' : `${g.mode === 'play' && d ? `${d.count} of ${d.list.length} districts are real. The red rings are tasks. ` : ''}${g.input.device === 'touch' ? 'Tap' : 'Click'} a place to go there.`);
    if (g.mode === 'play') g.paint?.upload(1);                     // the chip gets the newest paint at once; as a rule it waits half a second
    const p = this.me(); if (this.first || Math.hypot(p[0] - (this.seen?.[0] ?? 1e9), p[2] - (this.seen?.[2] ?? 1e9)) > 200) this.home(true); this.first = false; this.seen = [...p];
    if (!this.town.ready) this.town.load().catch((e) => { this.town = this.plate.town = new TownMap(this.ui.streets); note('The map did not arrive.', { key: 'map', time: 0, label: 'Ask again', act: () => { if (this.ui.screen === 'map') this.enter('map'); } }); throw e; });
    this.dirty = true; if (g.input.device !== 'touch') this.table.focus({ preventScroll: true });
  }
  leave() { hide(this.el, true); this.field.value = ''; hide(this.list, true); flag(this.el, 'going', false); this.plate.free(); this.w = 0; this.g.renderer.takeBack(); }
  me() { return this.g.player?.pos ?? this.g.cam.pos; }
  get rem() { return this.ui.rem; }

  resize() {
    const { renderer, settings } = this.g, w = innerWidth, H = innerHeight, more = this.sharp ? Math.max(0, renderer.given - SHAPES - SPARE) / BYTES * SHARE[settings.thrift] : 0;
    const r = Math.min(devicePixelRatio, 2, Math.sqrt((renderer.q.maxOutput * 1e6 + more) / (w * H))); if (w === this.w && H === this.h && r === this.r) return;
    this.w = w; this.h = H; this.r = r; renderer.lend(Math.round(w * r), Math.round(H * r)); this.draw();                            // at once: a canvas with a new size is empty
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
    const c = this.table, P = this.pointers; let moved = 0;
    c.addEventListener('pointerdown', (e) => { if (e.button) return; if (!P.size) moved = 0; P.set(e.pointerId, [e.clientX, e.clientY]); c.setPointerCapture(e.pointerId); this.g.input.device = e.pointerType === 'touch' ? 'touch' : 'keyboard'; });
    c.addEventListener('pointermove', (e) => {
      const p = P.get(e.pointerId); if (!p) { if (e.pointerType !== 'touch' && (e.movementX || e.movementY)) this.point(e.clientX, e.clientY); return; }        // browsers send a move of their own when the page changes under a mouse that lies still
      const dx = e.clientX - p[0], dy = e.clientY - p[1], n = P.size, other = [...P].find(([id]) => id !== e.pointerId)?.[1]; moved += Math.abs(dx) + Math.abs(dy);
      if (other) { const a = Math.hypot(p[0] - other[0], p[1] - other[1]), b = Math.hypot(e.clientX - other[0], e.clientY - other[1]); if (a > 5) this.zoom(b / a, (e.clientX + other[0]) / 2, (e.clientY + other[1]) / 2); }
      P.set(e.pointerId, [e.clientX, e.clientY]); this.to.x -= dx / n / this.to.s; this.to.z -= dy / n / this.to.s; this.keep(); this.at = { ...this.to }; if (moved > 6) { hide(this.tip, true); this.hover = null; flag(c, 'held', true); }
    });
    const up = (e) => { if (!P.delete(e.pointerId)) return; flag(c, 'held', false); if (e.type === 'pointerup' && moved <= 6 && !P.size) this.pick(e); };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up); c.addEventListener('pointerleave', () => { if (!this.chosen) hide(this.tip, true); this.hover = null; this.dirty = true; });
    c.addEventListener('wheel', (e) => { e.preventDefault(); this.zoom(Math.pow(WHEEL, -e.deltaY * (e.deltaMode ? 20 : 1)), e.clientX, e.clientY); }, { passive: false });
    c.addEventListener('keydown', (e) => this.key(e)); addEventListener('resize', () => { if (this.ui.screen === 'map') this.resize(); }); document.addEventListener('visibilitychange', () => { this.dirty = true; });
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
    const b = this.tip.getBoundingClientRect(); let x = clamp(px + 16, 8, this.w - b.width - 8), y = py + 20 + b.height > this.h - 8 ? py - b.height - 14 : py + 20, t = this.tools.getBoundingClientRect();
    if (go && x + b.width > t.left - 8 && y + b.height > t.top - 8) x = Math.max(8, t.left - b.width - 8);          // not on the buttons
    this.tip.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
  }

  travel(w) {
    if (!w || this.ui.travels.busy) return; if (this.g.mode === 'title') { note('Choose a ticket first, then the map takes you there.', { key: 'ticket', time: 4 }); return; }
    this.chosen = null; hide(this.tip, true); this.target = w; this.ui.click(); this.ui.travel({ x: w.x, z: w.z, name: w.name, y: w.y, yaw: w.yaw, task: w.task });
  }
  follow() { flag(this.el, 'going', true); const t = this.target; this.look(t.x, t.z, Math.max(this.at.s, 1.1)); }       // while the streets there are loaded

  // ---- search ----
  search() {
    const found = this.town.ready ? this.town.find(this.field.value, innerHeight < 480 ? 4 : 8) : []; hide(this.list, !this.field.value.trim()); this.found = found; this.cursor = -1;
    this.list.replaceChildren(...(found.length ? found.map((f) => h('li', { role: 'option' }, h('button', { type: 'button', onclick: () => this.pickFound(f) }, h('b', {}, f.name), h('span', {}, f.kind === 'street' ? this.numerals(f.mask) : f.also.find((a) => a.length > SHORT && a.length < LONG) ?? f.kind)))) : [h('li', { class: 'none' }, this.town.ready ? 'Nothing has that name.' : 'The map is still unfolding.')]));
  }
  numerals(mask) { return ROMAN.filter((_, k) => mask >> k & 1).slice(0, 4).join(', '); }
  pickFound(f) { this.field.blur(); hide(this.list, true); this.field.value = f.name; this.look(f.x, f.z, f.kind === 'street' ? clamp(this.h * 0.5 / Math.max(300, f.length ?? 300), 0.25, 0.9) : 0.6, true); this.choose({ name: f.name, sub: f.kind === 'street' ? this.numerals(f.mask) + '. ker.' : f.kind, x: f.x, z: f.z }); this.tipGo.focus(); }
  typed(e) {
    if (e.key === 'Enter') { e.preventDefault(); if (this.found?.length) this.pickFound(this.found[0]); }          // the focus goes to "Go there", and without this the same key press would push that button at once
    if (e.key === 'Escape') { e.stopPropagation(); if (this.field.value) { this.field.value = ''; this.search(); } else this.table.focus(); }
    if (e.key === 'ArrowDown') { e.preventDefault(); e.stopPropagation(); this.list.querySelector('button')?.focus(); }
  }

  // ---- drawing ----
  update(dt) {
    if (this.ui.screen !== 'map' || !this.el) return;
    this.pad(dt); const a = this.at, t = this.to, k = 9;
    if (Math.abs(a.s / t.s - 1) > 1e-3 || Math.hypot(a.x - t.x, a.z - t.z) * a.s > 0.3) { a.s = Math.exp(damp(Math.log(a.s), Math.log(t.s), k, dt)); a.x = damp(a.x, t.x, k, dt); a.z = damp(a.z, t.z, k, dt); this.dirty = true; if (this.chosen) this.choose(this.chosen); }
    const ready = this.plate.ready; hide(this.wait, ready); if (ready) { const [whole, fresh] = this.plate.work(this.view(), WORK); if (fresh || whole !== this.complete) this.dirty = true; this.complete = whole; if (whole && !this.sharp) { this.sharp = true; this.resize(); } }
    if (this.dirty) { this.dirty = false; this.draw(); }
  }

  pad(dt) {
    const i = this.g.input; if (i.device !== 'pad') { flag(this.el, 'aiming', false); return; } flag(this.el, 'aiming', true);
    if (this.ui.deaf) return; const [x, y] = i.move; if (x || y) { this.to.x += x * PAN * dt / this.to.s; this.to.z -= y * PAN * dt / this.to.s; this.keep(); }
    if (i.look[1]) this.zoom(Math.exp(i.look[1] * 1.6)); if (i.sprint.down) this.zoom(Math.exp(1.6 * dt)); if (i.grind.down) this.zoom(Math.exp(-1.6 * dt));
    if (i.jump.pressed) this.travel(this.what(this.w / 2, this.h / 2)); else if (i.down.pressed) this.ui.back(); else if (x || y) { const w = this.what(this.w / 2, this.h / 2); this.show(w, this.w / 2, this.h / 2, false); }
  }

  // Everything is drawn again, and only when something has changed.
  view() { const { width: w, height: h } = this.g.gpu.canvas, r = w / this.w; return { x: this.at.x, z: this.at.z, s: this.at.s * r, page: r, w, h }; }
  draw() {
    const v = this.view(); this.plate.draw(v); if (!this.letters || !this.plate.ready || !this.pen.ready) return;
    this.pen.page = v.page; this.labels = drawLabels(this.pen, this); this.pen.draw(v.w, v.h);
  }
}
