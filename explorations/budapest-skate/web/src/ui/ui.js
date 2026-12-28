// The interface: decides which screen is open, who gets the keys, and passes the game's news to the pieces on the screen.
//
//   g.ui.screen                 'title' 'play' 'pause' 'settings' 'keys' 'credits' 'again' 'map' 'photo' 'places' 'bar'; 'play' also while exploring: nothing is open
//   g.ui.open('map')            opens a screen; g.ui.back() closes it
//   g.ui.say(text, seconds)     a spoken line at the lower edge
//   g.ui.travel({x, z, yaw, y, look})   brings the player or the walker to a place, with a soft change
//   g.ui.rem, wide, high        pixels of one rem, size of the picture on the page
//
// Plain DOM over the canvas (docs/INTERFACE.md).  Nothing here builds DOM in a frame; numbers and texts are written when they change.
import { h, flag, room } from './dom.js';
import { Hud } from './hud.js';
import { Menu } from './menu.js';
import { MapPage } from './map_page.js';
import { ExploreBar, Places } from './explore_bar.js';
import { Photo } from './photo.js';
import { Touch } from './touch.js';
import { TitleView } from './title_view.js';
import { StreetMap } from './map_data.js';
import { Travel } from './travel.js';
import { moveFocus, nudge } from './focus.js';
import { readLayout } from './keys.js';
import { note } from './trouble.js';
import { BUTTONS } from '../core/input.js';
import { prepare, resume } from '../core/visit.js';

const STILL = new Set(['pause', 'settings', 'keys', 'credits', 'again', 'map', 'photo', 'places']);        // behind these the world stands still; behind the bar the light moves
const LESS = 'The browser had taken the picture away, most likely for want of memory. The game uses less of it now. The settings can change that.';
const REPEAT = [0.42, 0.13];                                       // seconds until a held direction moves the focus again, then between two moves

export class Ui {
  name = 'ui'; awake = true;                                       // updated also while the world stands still

  constructor(g) {
    this.g = g; this.screen = g.tool ? 'play' : 'title'; this.trail = []; this.hidden = false; this.deaf = false; this.on = !document.documentElement.classList.contains('tool');
    if (!this.on) return;
    this.root = document.getElementById('ui'); this.streets = new StreetMap(); this.travels = new Travel(g, this);
    this.hud = new Hud(g, this); this.menu = new Menu(g, this); this.map = new MapPage(g, this); this.bar = new ExploreBar(g, this); this.places = new Places(g, this); this.photo = new Photo(g, this); this.touch = new Touch(g, this);
    this.pages = { pause: this.menu, settings: this.menu, keys: this.menu, credits: this.menu, again: this.menu, map: this.map, photo: this.photo, bar: this.bar, places: this.places };
    this.parts = [this.hud, this.bar, this.touch, this.map, this.photo, this.menu, this.travels];
    this.listen();
  }

  async init(g) {
    if (!this.on) return; readLayout(); this.looks(); for (const p of this.parts) p.init?.(g);
    if (g.tool) { document.getElementById('title').hidden = true; document.documentElement.classList.add('drawn'); this.show('play'); this.streets.load(); }                 // a tool wants the interface, but not the title
  }

  // ---- start ----
  // Called once by main.js.  The first view belongs to the wait: from the share `from` on the title counts its regions.  back, why: from core/visit.js, when the last visit ended by an accident
  start(page, from, { back = null, why = '' } = {}) {
    const { g } = this; if (back) prepare(g, back); this.title = new TitleView(g, page, back); page.known(g.missions?.count ?? 0, g.missions?.list.length);
    this.title.wait(from).then(() => {
      this.streets.load(); page.open((mode) => this.begin(mode)); if (back) { this.show('play'); this.title.leave(); resume(g, back); } this.foot(page); g.initLate();
      if (why === 'gone' || why === 'lost') note(LESS, { key: 'less', time: 14 });
    });
  }

  foot(page) {                                                     // what the title offers beside the two tickets
    const link = (name, label) => h('button', { type: 'button', class: 'link', onclick: () => this.open(name) }, label);
    page.root.querySelector('#foot').replaceChildren(link('settings', 'Settings'), link('keys', 'Help'), link('credits', 'Credits'), this.menu.fullButton('link') || '');
  }

  begin(mode) {
    const g = this.g; this.click(); this.trail.length = 0;
    this.travels.start(mode, () => { this.show('play'); this.title.leave(mode); g.setMode(mode); });
    if (mode === 'play') this.catch();
  }

  // Back to the title: the world goes on behind it.
  leave() { this.trail.length = 0; this.g.input.release(); this.g.setMode('title'); this.title.enter(); this.show('title'); }

  // ---- screens ----
  open(name) {
    if (name === this.screen) return;
    if (!this.pages[name]) throw new Error(`There is no screen called "${name}"`);
    if (!this.on) { this.screen = name; return; }
    if (this.travels.busy) { this.travels.next = name; return; }   // a page that stops the world would stop the loading of the streets
    this.trail.push([this.screen, document.activeElement]); this.g.input.release(); this.g.emit('ui', { what: name === 'map' || name === 'photo' || name === 'pause' ? name : 'open' }); this.show(name);
  }

  back() {
    const [name, focus] = this.trail.pop() ?? [this.g.mode === 'title' ? 'title' : 'play']; this.g.emit('ui', { what: name === 'play' ? 'resume' : 'back' }); this.show(name);
    if (name !== 'play') focus?.focus?.(); else this.catch();
  }
  close() { while (this.trail.length > 1) this.trail.pop(); this.back(); }                         // all the way back to the game or to the title

  show(name) {
    const was = this.screen, a = this.pages[was], b = this.pages[name]; this.screen = name; this.root.dataset.screen = name; this.deaf = true;
    if (a !== b) a?.leave(name); b?.enter(name, was);
    document.getElementById('title').inert = name !== 'title';
    this.g.pause(this.g.mode !== 'title' && STILL.has(name)); this.parts.forEach((p) => p.screen?.(name));
    if (name === 'play') document.activeElement?.blur?.();
  }

  click() { this.g.emit('ui', { what: 'click' }); }

  // ---- for the other parts ----
  say(text, seconds = 4) { if (this.on) this.hud.said.say(text, seconds); }
  travel(to) { if (this.on) this.travels.go(to); }
  hide(on = !this.hidden) { if (!this.on) return; this.hidden = on; flag(this.root, 'bare', on); if (on) this.say(`${{ touch: 'A tap', pad: 'The menu' }[this.device] ?? 'H'} brings the interface back.`, 3); }

  // ---- input ----
  get device() { return this.g.input.device; }
  catch() { if (this.device !== 'touch' && !this.g.tool) this.g.input.capture(); }
  // After Esc a browser gives the mouse back only for a click and not within the next second.  Where it has worked before, nothing is wrong and a click is enough.
  uncaught() {
    if (this.lockable) { this.say('Click into the picture to look around with the mouse.', 3); return; }
    if (!this.refused) { this.refused = true; note('This page may not catch the mouse. Hold a button and drag to look around.', { time: 8 }); }
  }

  listen() {
    const g = this.g, c = g.gpu.canvas; addEventListener('resize', () => this.measure());
    c.addEventListener('click', () => {
      if (this.dragged) return; if (this.screen === 'bar') { this.back(); return; } if (this.screen !== 'play') return;
      if (this.device !== 'touch') { if (!g.input.captured) this.catch(); } else if (this.hidden) this.hide(false);
    });
    c.addEventListener('pointerdown', (e) => { this.dragged = false; this.pressed = [e.clientX, e.clientY]; if (e.pointerType === 'touch') g.input.device = 'touch'; });
    c.addEventListener('pointermove', (e) => { if (e.buttons && this.pressed && Math.hypot(e.clientX - this.pressed[0], e.clientY - this.pressed[1]) > 5) this.dragged = true; });
    document.addEventListener('pointerlockchange', () => {
      flag(this.root, 'caught', g.input.captured); if (g.input.captured) this.lockable = true;
      if (!g.input.captured && this.screen === 'play' && g.mode === 'play' && document.hasFocus()) this.open('pause');             // the key Esc frees the pointer and never reaches the game
    });
    document.addEventListener('pointerlockerror', () => this.uncaught());
    const rest = () => { if (this.screen === 'play' && g.mode === 'play') this.open('pause'); };                  // nobody skates while he looks at another tab or another window
    document.addEventListener('visibilitychange', () => { if (document.hidden) rest(); }); addEventListener('blur', rest);
    // Keys that a button or a slider under the focus uses must not reach the game.
    this.root.addEventListener('keydown', (e) => {
      if (/^(Space|Enter|Arrow|Home|End|Page)/.test(e.code)) { this.arrows(e); e.stopPropagation(); }
      if (e.code === 'Escape' && e.target.matches('input') && this.screen !== 'title') { e.stopPropagation(); this.back(); }        // the game does not listen while a control has the focus
    });
    addEventListener('keydown', (e) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || e.target.matches?.('input:not([type=range]), textarea, select')) return;
      if (e.code === 'KeyH' && this.screen === 'play') this.hide(); if (e.code === 'KeyO' && ['play', 'pause', 'photo'].includes(this.screen)) { if (this.screen === 'photo') this.back(); else this.open('photo'); }
      if (!['play', 'title', 'map'].includes(this.screen) && document.activeElement === document.body && /^(Enter|Space|Arrow)/.test(e.code)) { e.preventDefault(); moveFocus(this.area, [0, 1]); }          // a click beside everything has taken the focus: the first key shows where one is
    });
    g.on('setting', ({ key }) => { if (key === 'text' || key === 'motion') this.looks(); });
  }

  arrows(e) {                                                      // arrows move the focus; in a slider and in a text field they belong to it
    const dir = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.code], t = e.target; if (!dir || e.defaultPrevented) return;
    if (t.matches('input[type=range], select') && dir[0] || t.matches('input[type=text], input[type=search]') && dir[0] || t.closest('[data-arrows=own]')) return;
    e.preventDefault(); moveFocus(this.area, dir);
  }
  get area() { return this.screen === 'title' ? document.getElementById('title') : this.pages[this.screen]?.el ?? this.root; }

  looks() {
    const s = this.g.settings, e = document.documentElement; e.style.setProperty('--text', s.get('text')); e.classList.toggle('calm', s.calm); this.measure();
  }
  measure() { const c = this.g.gpu.canvas; this.rem = room(); this.wide = c.clientWidth; this.high = c.clientHeight; }        // kept, because asking in a frame costs a layout

  // ---- every frame ----
  update(g, dt) {
    if (!this.on) return;
    const now = performance.now() / 1000, real = Math.min(0.1, now - (this.last ?? now)), i = g.input; this.last = now;
    if (this.screen === 'play') {
      if (this.deaf) this.deaf = BUTTONS.some((b) => i[b].down);   // the key that closed a page is still down: it is not a jump
      else if (i.pause.pressed) this.open('pause'); else if (i.map.pressed) this.open('map'); else if (g.mode === 'explore' && i.interact.pressed) this.open('bar');
    } else this.steer(i, now);
    flag(this.root, 'fingers', this.device === 'touch');
    this.title?.update(real); for (const p of this.parts) p.update?.(real, now);
    if (this.screen !== 'play' || this.deaf || this.travels.busy) this.silence(i);
  }
  prepare() { if (this.on) this.hud.place(); }                     // after the camera has moved, so that the mark sits still on its place

  // A page is open: the gamepad moves the focus, presses and goes back.
  steer(i, now) {
    if (this.deaf) { this.deaf = BUTTONS.some((b) => i[b].down); return; }
    if (i.pause.pressed || i.map.pressed && this.screen === 'map' || i.interact.pressed && this.screen === 'bar') { if (this.screen !== 'title') this.back(); return; }
    if (i.map.pressed && this.screen === 'pause') { this.open('map'); return; }
    if (i.device !== 'pad' || this.pages[this.screen]?.ownPad) return;
    if (i.down.pressed && this.screen !== 'title') { this.back(); return; }
    if (i.jump.pressed) { const e = document.activeElement; if (this.area.contains(e)) e.click(); else moveFocus(this.area, [0, 1]); return; }        // the first press shows where one is
    const [x, y] = i.move, dir = Math.max(Math.abs(x), Math.abs(y)) < 0.55 ? null : Math.abs(x) > Math.abs(y) ? [Math.sign(x), 0] : [0, -Math.sign(y)];
    if (!dir) { this.next = 0; return; }
    if (now < this.next) return;
    this.next = now + (this.next ? REPEAT[1] : REPEAT[0]); if (!(dir[0] && nudge(document.activeElement, dir[0]))) moveFocus(this.area, dir);
  }

  silence(i) { i.move[0] = i.move[1] = i.look[0] = i.look[1] = i.zoom = 0; for (const b of BUTTONS) i[b].down = i[b].pressed = i[b].released = false; }
}
