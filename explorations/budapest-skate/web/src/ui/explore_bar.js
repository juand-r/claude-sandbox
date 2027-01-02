// The free walk: a ruler along the lower edge for the hour, with the day of the year, the weather, walking or flying, places worth a visit.
// The world reads g.clock and g.weather; this file only changes them.  On a small screen the ruler is a sheet that opens from a small tag.
//
// The mouse is caught while one looks around, so the bar is reached with Esc (the mouse is free) or with E (g.ui.open('bar'), also with the gamepad).
import { h, text, flag, style, hide, button } from './dom.js';
import { sun, moments, band, spread, dateOf, clockText, inBudapest, weathers } from './day.js';
import { PLACES } from './places.js';
import { WEATHER } from '../render/sky.js';

const WIDE = 70, HIGH = 30;                                        // letters (rem) across and down that the open ruler needs
const THUMBS = 19;                                                 // letters across that the stick and the round buttons take from it on a touch screen
const IDLE = 5;                                                    // seconds until it fades while the mouse is caught
const NAMES = { dawn: 'dawn', noon: 'noon', golden: 'golden hour', blue: 'blue hour', night: 'night' };
const TURN = 0.7;                                                  // seconds in which the sun moves to a chosen hour

export class ExploreBar {
  constructor(g, ui) { this.g = g; this.ui = ui; this.idle = 0; this.small = false; this.to = null; }

  init(g) {
    const { ui } = this;
    this.hour = h('input', { type: 'range', min: 0, max: 24, step: 1 / 60, 'aria-label': 'Hour', oninput: () => this.set(+this.hour.value) });
    this.day = h('input', { type: 'range', min: 1, max: 365, step: 1, 'aria-label': 'Day of the year', oninput: () => { g.clock.day = +this.day.value; g.redraw(); } });
    this.clock = h('b', { class: 'clock' }); this.date = h('span', { class: 'date' });
    this.rise = h('i', { class: 'sun' }, h('span')); this.fall = h('i', { class: 'sun' }, h('span'));
    this.words = Object.keys(NAMES).map((k) => button(NAMES[k], () => this.turn(moments(g.clock.day)[k]), { class: 'hour' })); this.lines = this.words.map(() => h('i', { class: 'lead' }));
    this.ruler = h('div', { class: 'ruler' }, this.rise, this.fall, h('div', { class: 'day' }, this.hour), ...this.lines, ...this.words);
    this.sky = h('div', { class: 'radio sky', role: 'radiogroup', 'aria-label': 'Weather' }, ...weathers(WEATHER).map(([k, name]) => this.choice('weather', k, name, () => { g.weather = k; g.redraw(); })));
    this.way = h('div', { class: 'radio way', role: 'radiogroup', 'aria-label': 'Way of moving' }, ...[['walk', 'walk'], ['fly', 'fly']].map(([k, name]) => this.choice('way', k, name, () => { if (g.explore.flying !== (k === 'fly')) g.explore.toggle(); })));
    const now = () => { const n = inBudapest(); g.clock.day = n.day; this.turn(n.hour); };
    this.el = h('section', { id: 'bar', class: 'strip', 'aria-label': 'Hour, day and weather', hidden: true },
      h('div', { class: 'one' }, h('p', { class: 'when' }, this.clock, this.date), this.ruler, button('Now in Budapest', now, { class: 'link now' })),
      h('div', { class: 'two' }, this.way, h('label', { class: 'year' }, h('span', { class: 'months', 'aria-hidden': 'true' }, ...'JFMAMJJASOND'.split('').map((m) => h('i', {}, m))), this.day), this.sky,
        h('div', { class: 'more' }, button('Places', () => ui.open('places'), { class: 'link' }), button('Photo', () => ui.open('photo'), { class: 'link' }), this.hider = button('Hide', () => { this.close(); ui.hide(true); }, { class: 'link' }))));
    this.tag = h('button', { type: 'button', id: 'tag', class: 'strip', hidden: true, onclick: () => ui.open('bar') }, this.tagHour = h('b'), this.tagSky = h('span'));
    ui.root.append(this.el, this.tag);
    this.el.addEventListener('keydown', (e) => { if (e.code === 'KeyE') { e.stopPropagation(); this.close(); } });
    // After a click the keys belong to walking again.
    this.el.addEventListener('pointerup', () => setTimeout(() => { if (ui.screen === 'play' && this.el.contains(document.activeElement)) document.activeElement.blur(); }));
    addEventListener('resize', () => { this.shape = null; }); g.on('setting', ({ key }) => { if (key === 'text') this.shape = null; }); document.fonts?.ready.then(() => { this.shape = null; });
  }

  choice(name, key, label, set) { const i = h('input', { type: 'radio', name, value: key, onchange: () => { set(); this.idle = 0; this.ui.click(); } }); return h('label', {}, i, h('span', {}, label)); }

  set(hour) { this.to = null; this.g.clock.hour = Math.min(hour, 23.999); this.g.redraw(); }
  turn(hour) { this.to = { from: this.g.clock.hour, hour, t: this.g.settings.calm ? TURN : 0 }; this.ui.click(); }

  // ---- as a screen: the keys and the gamepad work in the bar ----
  enter() { flag(this.el, 'open', true); this.look(); this.hour.focus({ preventScroll: true }); }
  leave() { flag(this.el, 'open', false); }
  close() { if (this.ui.screen === 'bar') this.ui.back(); }

  // ---- every frame ----
  update(dt) {
    const { g, ui } = this, on = g.mode === 'explore' && (ui.screen === 'play' || ui.screen === 'bar');
    const fingers = ui.device === 'touch'; if (fingers !== this.fingers) { this.fingers = fingers; this.shape = null; }
    if (on && !this.shape) this.fit();
    hide(this.el, !on || this.small && ui.screen !== 'bar'); hide(this.tag, !on || !this.small || ui.screen === 'bar'); flag(ui.root, 'ruled', on && !this.small); if (!on) return;
    if (this.to) { const m = this.to; m.t += dt; const u = Math.min(1, m.t / TURN), k = u * u * (3 - 2 * u); g.clock.hour = m.from + (m.hour - m.from) * k; if (u === 1) this.to = null; }
    this.idle = g.input.captured && !this.to ? this.idle + dt : 0; flag(this.el, 'faded', this.idle > IDLE);
    this.look();
  }

  look() {                                                         // writes only what has changed
    const { g } = this, { hour, day } = g.clock, minute = Math.floor(hour * 60 + 1e-6);
    if (minute !== this.minute) { this.minute = minute; const t = clockText(hour); text(this.clock, t); text(this.tagHour, t); this.hour.setAttribute('aria-valuetext', t); if (document.activeElement !== this.hour || this.to) this.hour.value = hour; style(this.ruler, '--now', (hour / 24).toFixed(4)); flag(this.ruler, 'dark', g.night > 0.5); }
    if (day !== this.shown && !this.el.hidden) { this.shown = day; const d = dateOf(day); text(this.date, d); this.day.value = day; this.day.setAttribute('aria-valuetext', d); this.scale(day); }
    if (g.weather !== this.is) { this.is = g.weather; const i = this.sky.querySelector(`[value="${g.weather}"]`); if (i) i.checked = true; text(this.tagSky, weathers(WEATHER).find(([k]) => k === g.weather)?.[1] ?? g.weather); }
    if (g.explore.flying !== this.flies) { this.flies = g.explore.flying; this.way.querySelector(`[value="${this.flies ? 'fly' : 'walk'}"]`).checked = true; }
  }

  // Sunrise, sunset and the words under the ruler, for this day of the year
  scale(day) {
    const { rise, set } = sun(day), m = moments(day), rem = this.ui.rem, length = this.ruler.clientWidth;
    style(this.ruler, '--band', band(day)); for (const [e, x, arrow] of [[this.rise, rise, '↑'], [this.fall, set, '↓']]) { style(e, 'left', (x / 24 * 100).toFixed(2) + '%'); text(e.firstChild, `${arrow} ${clockText(x)}`); }
    // Large letters on a phone: not all five words fit, and noon is the one that one misses least.
    const gap = rem * 0.55, keys = Object.keys(NAMES), noon = keys.indexOf('noon'), without = (on) => { hide(this.words[noon], on); hide(this.lines[noon], on); };
    without(false); without(this.words.reduce((sum, w) => sum + w.offsetWidth + gap, -gap) > length);
    const shown = keys.map((_, i) => i).filter((i) => !this.words[i].hidden), words = shown.map((i) => this.words[i]), lines = shown.map((i) => this.lines[i]);
    const at = shown.map((i) => m[keys[i]] / 24 * length), wide = words.map((w) => w.offsetWidth), left = spread(at, wide, gap, length);
    words.forEach((w, i) => { style(w, 'left', left[i].toFixed(1) + 'px'); const to = left[i] + wide[i] / 2, l = lines[i], dx = to - at[i], dy = rem * 0.62; style(l, 'left', at[i].toFixed(1) + 'px'); style(l, 'height', Math.hypot(dx, dy).toFixed(1) + 'px'); style(l, 'transform', `rotate(${(-Math.atan2(dx, dy)).toFixed(3)}rad)`); });
  }

  fit() { const { rem } = this.ui; this.shape = true; this.shown = null; this.small = innerWidth < (WIDE + (this.fingers ? THUMBS : 0)) * rem || innerHeight < HIGH * rem; flag(this.el, 'small', this.small); }
}

// ---- places to see ----
export class Places {
  constructor(g, ui) { this.g = g; this.ui = ui; }
  enter() {
    if (!this.el) {
      const go = (p) => { this.ui.close(); this.ui.travel(p); };
      this.el = h('section', { id: 'places', class: 'page', role: 'dialog', 'aria-label': 'Places to see' }, h('div', { class: 'sheet' }, h('h2', {}, 'Places to see'), h('ul', {}, ...PLACES.map((p) => h('li', {}, h('button', { type: 'button', onclick: () => go(p) }, h('b', {}, p.name), h('span', {}, p.note))))), button('Close', () => this.ui.back(), { class: 'link shut' })));
      this.el.addEventListener('pointerdown', (e) => { if (e.target === this.el) this.ui.back(); }); this.ui.root.append(this.el);
    }
    hide(this.el, false); this.el.querySelector('li button').focus({ preventScroll: true });
  }
  leave() { hide(this.el, true); }
}
