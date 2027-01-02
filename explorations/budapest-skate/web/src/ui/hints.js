// The keys during the first minutes, as keys, buttons of the gamepad or gestures, whatever is in use.  A hint goes for good when it was followed
// twice or has been there long enough; without moving and looking one gets nowhere, so these two stay until they are used.
import { h, svg, hide } from './dom.js';
import { nameOf, moveKeys } from './keys.js';
import { onGlass } from './touch.js';

const TIMES = 2, AT_ONCE = 3, PATIENCE = 40, NEEDED = ['move', 'look'];         // a hint is learned after so many uses; so many are shown; seconds after which an unused one goes
// [name, text, button of the input or 'move' 'look', when it is of use]; text and button may be functions of the game
const PLAY = [
  ['move', 'push and steer', 'move'], ['look', 'look around', 'look'], ['jump', 'jump, hold: higher', 'jump'], ['trick', 'in the air: trick', 'trick', (g) => g.player?.state === 'air' || g.player?.airTime > 0],
  ['grind', 'at an edge: slide', (g) => (g.skate.simple ? 'trick' : 'grind')], ['grab', 'in the air: grab', 'grab', (g) => !g.skate.simple], ['sprint', 'push harder', 'sprint'], ['map', 'map', 'map'], ['reset', 'back on the street', 'reset', (g) => g.player?.state === 'bail'],
];
const EXPLORE = [['move', (g) => (g.explore?.flying ? 'fly' : 'walk'), 'move'], ['look', 'look around', 'look'], ['fly', 'fly or walk', 'fly'], ['interact', 'hour, day, weather', 'interact', (g) => g.input.device !== 'touch'], ['sprint', 'faster', 'sprint'], ['up', 'up', 'up', (g) => g.explore?.flying], ['down', 'down', 'down', (g) => g.explore?.flying], ['map', 'map', 'map'], ['hide', 'hide all this', 'hide']];

export class Hints {
  constructor(g, ui) {
    this.g = g; this.ui = ui; this.el = h('ul', { class: 'hints', 'aria-label': 'Keys' }); this.used = { ...g.save?.get('hints') }; this.shown = []; this.age = new Map(); this.key = '';
    g.on('save', () => { this.used = {}; this.age.clear(); }); g.on('grindStart', () => this.count('grind'));          // sliding is learned by a slide, not by the key: in the simple mode it is the key of the tricks
  }

  knows(name) { return (this.used[name] ?? 0) >= TIMES; }
  count(name, by = 1) { const n = this.used[name] ?? 0; this.used[name] = n + by; if (n < TIMES && n + by >= TIMES) this.g.save?.set('hints', this.used); }

  update(dt) {
    const { g } = this, i = g.input, list = g.mode === 'play' ? PLAY : EXPLORE;
    if (Math.hypot(i.move[0], i.move[1]) > 0.4) this.go = (this.go ?? 0) + dt; else if (this.go > 0.5) { this.go = 0; this.count('move'); }
    this.seen = (this.seen ?? 0) + Math.hypot(i.look[0], i.look[1]); if (this.seen > 1.2) { this.seen = 0; this.count('look'); }
    for (const [name, , b] of list) if (name !== 'grind' && i[b]?.pressed) this.count(name);
    this.wait = (this.wait ?? 0) - dt; if (this.wait > 0) return; this.wait = 0.25;
    const open = list.filter(([name, , , when]) => (this.used[name] ?? 0) < TIMES && (!when || when(g))).slice(0, AT_ONCE);
    for (const [name] of open) if (!NEEDED.includes(name)) { const a = (this.age.get(name) ?? 0) + 0.25; this.age.set(name, a); if (a >= PATIENCE) this.count(name, TIMES); }
    const key = i.device + g.mode + !!g.explore?.flying + !!g.skate?.simple + open.map((o) => o[0]); if (key !== this.key) { this.key = key; this.write(open); }
  }

  write(open) {
    const d = this.g.input.device, pad = navigator.getGamepads?.().find((p) => p?.connected)?.id ?? '';
    const of = (v) => (typeof v === 'function' ? v(this.g) : v);
    this.el.replaceChildren(...open.map(([, text, b]) => h('li', {}, h('span', { class: 'signs' }, ...signs(of(b), d, pad, !!this.g.skate?.simple, this.g.mode === 'explore' ? [this.g.explore.flying ? 'fly' : 'walk'] : [])), h('span', {}, of(text))))); hide(this.el, !open.length);
  }
}

// A tablet held in two hands: where the thumb lies and where it moves to.  x: its place, of 38
const thumb = (x, ...ways) => svg('svg', { viewBox: '0 0 38 24', class: 'glass', 'aria-hidden': 'true' }, svg('rect', { x: 1, y: 1, width: 36, height: 22, rx: 3 }), svg('circle', { cx: x, cy: 12, r: 3.2 }),
  svg('path', { d: ways.map(([i, j]) => `M${x + i * 8} ${12 + j * 8}l${-i * 2.8 - j * 2.2} ${-j * 2.8 - i * 2.2}l${j * 4.4} ${i * 4.4}z`).join('') }));
const STEER = [[0, -1], [1, 0], [0, 1], [-1, 0]], TURN = [[1, 0], [-1, 0]];

// The signs in front of a hint: [keys], the stick, or a gesture.  simple: one key does every trick, and so does the button of the mouse, where the right hand lies already.
// sets: the free walk has other words on the buttons of the glass, SETS in touch.js.
export function signs(b, device, pad = '', simple = false, sets = []) {
  const key = (k, c = '') => h('kbd', { class: c }, k);
  if (b === 'move') return device === 'touch' ? [thumb(11, ...STEER), key('left thumb', 'wide')] : device === 'pad' ? [key('L', 'round')] : moveKeys().map((k) => key(k));
  if (b === 'look') return device === 'touch' ? [thumb(27, ...TURN), key('right thumb', 'wide')] : [device === 'pad' ? key('R', 'round') : key('mouse', 'wide')];
  if (b === 'hide') return device === 'keyboard' ? [key('H')] : [];
  if (b === 'trick' && simple && device === 'keyboard') return [key(nameOf(b, device)), key('click', 'wide')];
  if (device === 'touch' && sets.length) { const words = onGlass(b, sets); if (words.length) return words.map((w) => key(w, 'wide')); }
  const n = nameOf(b, device, { pad }); return n ? [key(n, device === 'pad' && n.length === 1 ? 'round' : n.length > 2 ? 'wide' : '')] : [];
}
