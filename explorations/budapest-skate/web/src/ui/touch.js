// Touch: a stick appears under the left thumb, a finger on the right side turns the view, and buttons lie where the right thumb rests.
// Until somebody has used the stick twice (hints.js), a faint one lies in the corner and shows by itself how it is pushed.
// Trick, Grab and Slide also read a short swipe: its direction chooses the trick, as the stick does on a gamepad.
import { h, flag, hide } from './dom.js';
import { TOUCH } from './keys.js';

const LEFT = 0.42;                                                 // share of the width that belongs to the stick
const RIM = 3.2;                                                   // letters (rem) from the middle of the stick to its rim; the stick follows a thumb that goes farther
const INSET = 0.5;                                                 // the stick appears under the thumb, but its middle stays half a rim away from the border, so that it can also be pushed there.  More would push him to the left at the first touch
const TURN = 0.0055;                                               // radians for one pixel
const LISTEN = 90, SWIPE = 18, KEPT = 200;                         // a press waits so many milliseconds for a swipe of so many pixels; so long the direction of the swipe replaces the stick
const SWIPED = new Set(['trick', 'grab', 'grind']);
// [button of the input, place on the screen (ui.css), another name]
export const SETS = {
  simple: [['jump', 'a'], ['trick', 'b'], ['sprint', 'c'], ['reset', 'r']], advanced: [['jump', 'a'], ['trick', 'b'], ['sprint', 'c'], ['grab', 'd'], ['grind', 'e'], ['reset', 'r']],
  walk: [['jump', 'a'], ['fly', 'b'], ['sprint', 'c', 'Run']], fly: [['up', 'a'], ['down', 'b'], ['sprint', 'c', 'Fast'], ['fly', 'd', 'Walk']], photo: [],
};
// What stands on a button of the glass in these sets, each word once
export const onGlass = (name, sets) => [...new Set(sets.flatMap((s) => SETS[s].filter(([n]) => n === name).map(([n, , label]) => label ?? TOUCH[n])))];

// Direction of a swipe [dx, dy in pixels, dy down] as a stick [x, y up], one of eight; null when it is too short
export function swipe(dx, dy, least = SWIPE) { if (Math.hypot(dx, dy) < least) return null; const a = Math.round(Math.atan2(dx, -dy) / (Math.PI / 4)) * Math.PI / 4; return [Math.sin(a), Math.cos(a)].map((v) => Math.round(v * 1000) / 1000); }

export class Touch {
  constructor(g, ui) { this.g = g; this.ui = ui; this.stick = null; this.eye = null; this.set = ''; this.move = [0, 0]; this.turned = { until: 0, dir: null }; }

  init(g) {
    this.base = h('div', { class: 'stick', hidden: true }, this.knob = h('i')); this.rest = h('div', { class: 'stick rest', hidden: true }, h('i')); this.pads = Object.fromEntries(Object.entries(SETS).map(([name, list]) => [name, h('div', { class: 'pads', hidden: true }, ...list.map((b) => this.pad(...b)))]));
    this.el = h('div', { id: 'touch', hidden: true }, this.rest, this.base, ...Object.values(this.pads)); this.ui.root.append(this.el);
    document.addEventListener('pointerdown', (e) => { if (e.pointerType === 'touch') g.input.device = 'touch'; else if (g.input.device === 'touch') g.input.device = 'keyboard'; }, { capture: true });
    const c = g.gpu.canvas; c.addEventListener('pointerdown', (e) => this.down(e)); c.addEventListener('pointermove', (e) => this.drag(e)); for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, (e) => this.up(e));
  }

  // ---- buttons ----
  pad(name, place, label = TOUCH[name]) {
    const { g } = this, b = h('button', { type: 'button', class: 'pad ' + place, tabindex: -1 }, h('span', {}, label)); let from = null, timer = 0;
    const press = (dir) => { clearTimeout(timer); timer = 0; if (dir) this.turned = { dir, until: performance.now() + KEPT }; g.input.touch({ press: name, ...(dir && { move: dir }) }); };
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); from = [e.clientX, e.clientY]; flag(b, 'held', true); if (SWIPED.has(name)) timer = setTimeout(() => press(null), LISTEN); else press(null); });
    b.addEventListener('pointermove', (e) => { if (!timer) return; const d = swipe(e.clientX - from[0], e.clientY - from[1]); if (d) press(d); });
    const end = () => { if (timer) press(null); flag(b, 'held', false); g.input.touch({ release: name }); }; for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, end);
    b.addEventListener('contextmenu', (e) => e.preventDefault()); return b;
  }

  // ---- stick and view ----
  get on() { const s = this.ui.screen; return this.g.mode !== 'title' && (s === 'play' || s === 'photo'); }
  down(e) {
    if (e.pointerType !== 'touch' || !this.on) return;
    if (!this.stick && e.clientX < innerWidth * LEFT) { this.rim = RIM * this.ui.rem; this.stick = { id: e.pointerId, x: Math.max(e.clientX, this.rim * INSET), y: Math.min(e.clientY, innerHeight - this.rim * INSET) }; hide(this.base, false); this.drag(e); } else if (!this.eye) this.eye = { id: e.pointerId, x: e.clientX, y: e.clientY };
    else return; this.g.gpu.canvas.setPointerCapture(e.pointerId);
  }
  drag(e) {
    const { stick: s, eye: o, rim: r, g } = this;
    if (s?.id === e.pointerId) {
      let dx = e.clientX - s.x, dy = e.clientY - s.y; const l = Math.hypot(dx, dy); if (l > r) { s.x += dx * (1 - r / l); s.y += dy * (1 - r / l); dx *= r / l; dy *= r / l; }
      this.move = [dx / r, -dy / r]; this.base.style.transform = `translate(${s.x.toFixed(0)}px, ${s.y.toFixed(0)}px)`; this.knob.style.transform = `translate(${dx.toFixed(0)}px, ${dy.toFixed(0)}px)`;
    } else if (o?.id === e.pointerId) { const k = TURN * g.input.sensitivity; g.input.touch({ look: [(e.clientX - o.x) * k, -(e.clientY - o.y) * k * (g.input.invert ? -1 : 1)] }); o.x = e.clientX; o.y = e.clientY; }
  }
  up(e) { if (this.stick?.id === e.pointerId) { this.stick = null; this.move = [0, 0]; hide(this.base, true); this.g.input.touch({ move: this.move }); } if (this.eye?.id === e.pointerId) this.eye = null; }

  // ---- every frame ----
  update() {
    const { g, ui } = this, on = this.on && g.input.device === 'touch'; hide(this.el, !on); if (!on) { if (this.stick) { this.stick = this.eye = null; this.move = [0, 0]; hide(this.base, true); g.input.touch({ move: this.move }); g.input.device = 'touch'; } return; }
    const set = ui.screen === 'photo' ? 'photo' : g.mode === 'explore' ? (g.explore.flying ? 'fly' : 'walk') : g.settings.get('tricks');
    if (set !== this.set) { if (this.set) hide(this.pads[this.set], true); hide(this.pads[set], false); this.set = set; }
    hide(this.rest, !!this.stick || set === 'photo' || ui.hud.hints.knows('move'));
    const t = this.turned; if (t.dir && performance.now() > t.until) t.dir = null; if (this.stick || t.dir || this.led) { this.led = !!t.dir; g.input.touch({ move: t.dir ?? this.move }); }
  }
}
