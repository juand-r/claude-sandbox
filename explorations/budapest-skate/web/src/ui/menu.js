// The sketchbook: menu on the left page, on the right page how far one is, keys, settings, credits, and the question before starting again.
import { h, svg, text, flag, hide, button } from './dom.js';
import { signs } from './hints.js';
import { CREDITS } from './credits.js';
import { dateOf, clockText } from './day.js';
import { distance } from './aim.js';
import { note } from './trouble.js';
import { CHOICES } from '../core/settings.js';
import { about } from './about.js';

const TITLES = { pause: '', keys: 'Help', settings: 'Settings', credits: 'Credits', again: 'Start again' };
const RULES = [
  'What you skate past takes on colour. Every landing makes a splash, and it is wider the more different tricks you did before it.',
  'Tricks that follow each other quickly are a combo. Each different one raises the number in the red ring. The pencil line below shows how long the combo waits for the next.',
  'Each district has three tasks: red rings on the map. The blue sign leads to the next one. The quicker you are, the more stars you get. After the third task the whole district becomes real and stays so.',
  'Points fill the pot of paint. When it is full, the next trick floods the street with colour.',
  'The Meszelő, a whitewasher\'s brush as tall as a house, paints the streets white again. He cannot bear colour: tricks close to him splash him with it until he changes sides.',
];
const number = (n) => Math.round(n).toLocaleString('en-GB').replaceAll(',', '\u202f'), percent = (v) => `${Math.round(v * 100)}%`;

const fullLabel = () => (document.fullscreenElement ? 'Leave full screen' : 'Full screen');

export class Menu {
  constructor(g, ui) { this.g = g; this.ui = ui; this.device = null; document.addEventListener('fullscreenchange', () => { for (const b of document.querySelectorAll('.full')) text(b, fullLabel()); }); }

  enter(name) {
    if (!this.el) { this.index = h('nav', { class: 'index', 'aria-label': 'Menu' }); this.leaf = h('div', { class: 'leaf' }); this.el = h('section', { id: 'book', class: 'page', role: 'dialog', 'aria-label': 'Menu' }, h('div', { class: 'book' }, this.index, this.leaf)); this.ui.root.append(this.el); this.el.addEventListener('pointerdown', (e) => { if (e.target === this.el) this.ui.back(); }); }
    hide(this.el, false); this.name = name; this.contents(name); this.write(name);
  }
  leave(next) { if (this.ui.pages[next] !== this) hide(this.el, true); }

  // ---- left page ----
  contents(name) {
    const { g, ui } = this, title = g.mode === 'title', play = g.mode === 'play', go = (n) => () => (n === this.name ? null : ui.open(n));
    const item = (label, fn, key = '') => h('li', {}, button(label, fn, { 'aria-current': key && key === name ? 'page' : null }));
    const items = [
      item(title ? 'Back to the title' : play ? 'Skate on' : 'Go on', () => ui.close(), title ? '' : 'pause'), !title && item('Map', go('map')), item('Help', go('keys'), 'keys'), item('Settings', go('settings'), 'settings'), !title && item('Photo', go('photo')), ui.hidden && item('Show the interface', () => { ui.close(); ui.hide(false); }),
      !title && item(play ? 'Explore from here' : 'Skate from here', () => this.change()), g.save && item('Start again', go('again'), 'again'), item('Credits', go('credits'), 'credits'), !title && item('To the title', () => ui.leave()),
    ];
    this.index.replaceChildren(h('ul', {}, ...items.filter(Boolean)), h('div', { class: 'edge' }, this.fullButton('link') || ''));
    (this.index.querySelector('[aria-current]') ?? this.index.querySelector('button')).focus({ preventScroll: true });
  }

  // From skating to walking at the same place, and back.
  change() {
    const { g, ui } = this, p = g.player?.pos ?? g.cam.pos, yaw = g.player?.heading ?? g.cam.yaw, mode = g.mode === 'play' ? 'explore' : 'play', at = { x: p[0], z: p[2], yaw, name: mode === 'play' ? 'Skates on' : 'Skates off', fly: false };
    g.setMode(mode); ui.close(); ui.travel(at);
  }

  fullButton(cls) {
    return document.fullscreenEnabled && button(fullLabel(), () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen({ navigationUI: 'hide' })).catch((e) => note('This page may not fill the screen: ' + e.message)), { class: cls + ' full' });
  }

  // ---- right page ----
  write(name) { this.device = this.g.input.device; this.leaf.replaceChildren(TITLES[name] && h('h2', {}, TITLES[name]), ...this[name]()); this.leaf.scrollTop = 0; }
  update() { if (this.el && !this.el.hidden && this.name === 'settings') this.live?.(); }

  pause() {
    const { g, ui } = this, d = g.districts, s = g.score, a = g.missions?.active, next = g.missions?.next;
    if (g.mode === 'explore') {
      const p = g.cam.pos, near = ui.streets.ready ? ui.streets.near(p[0], p[2], 90) : null;
      return [h('h2', {}, near ? near.name : 'Above the city'), h('p', { class: 'where' }, near ? `${near.district}. kerület` : ''), h('dl', {}, h('dt', {}, 'Day'), h('dd', {}, dateOf(g.clock.day)), h('dt', {}, 'Hour'), h('dd', {}, clockText(g.clock.hour)), h('dt', {}, 'Weather'), h('dd', {}, g.weather)),
        h('p', {}, 'The bar at the lower edge changes the hour, the day and the weather. The map takes you anywhere.')];
    }
    const done = g.missions?.count ?? d?.list.reduce((n, x) => n + (x.done ?? 0), 0) ?? 0, all = d?.list.reduce((n, x) => n + x.tasks.length, 0) ?? 0;
    return [
      d && h('h2', {}, d.count === d.list.length ? 'All of Budapest is real' : `${d.count} of ${d.list.length} districts are real`), d && this.ticket(d),
      s && h('dl', {}, h('dt', {}, 'Points'), h('dd', {}, number(s.points)), h('dt', {}, 'Best combo'), h('dd', {}, number(s.best)), h('dt', {}, 'Tasks done'), h('dd', {}, `${done} of ${all}`)),
      a ? h('div', { class: 'now' }, h('small', {}, a.title), h('p', {}, a.text), button('Leave this task', () => { g.missions.cancel(); this.write('pause'); }, { class: 'link' }))
        : next && h('div', { class: 'now' }, h('small', {}, 'Next'), h('p', {}, `${next.title}, ${distance(next.away ?? 0)} from here`), button('Go there', () => { ui.close(); ui.travel({ task: next.id, name: next.title }); }, { class: 'link' })),
    ].filter(Boolean);
  }

  ticket(d) {
    return h('ol', { class: 'thirteen' }, ...d.list.map((x) => h('li', { class: x.real ? 'real' : '', style: `--of:${x.color ?? 'var(--blue)'}`, 'aria-label': `${x.roman}, ${x.name}: ${x.real ? 'real' : `${x.done ?? 0} of ${x.tasks.length} tasks`}` },
      h('b', {}, x.roman), h('span', {}, x.name.startsWith(x.roman + '.') ? '' : x.name.replace(/(?<=\p{L}{3})(?=(város|megyer|vidék)$)/u, '\u00ad')), h('i', { 'aria-hidden': 'true' }, ...x.tasks.map((_, k) => h('s', { class: k < (x.done ?? 0) ? 'on' : '' }))))),
      h('li', { class: 'stamp', 'aria-hidden': 'true' }, h('b', {}, 'Budapest'), h('span', {}, 'one ticket, thirteen districts')));
  }

  keys() {
    const simple = this.g.settings.get('tricks') === 'simple', row = (b, what, dir, sets) => { const s = signs(b, this.device, '', simple, sets); return s.length ? h('tr', {}, h('td', {}, ...s, dir && h('span', { class: 'plus' }, this.device === 'touch' ? 'and swipe' : 'and a direction')), h('td', {}, what)) : null; };
    const free = (b, what) => row(b, what, false, ['walk', 'fly']), table = (name, ...rows) => h('table', {}, h('caption', {}, name), h('tbody', {}, ...rows.filter(Boolean)));
    const same = signs('jump', this.device)[0]?.textContent === signs('up', this.device)[0]?.textContent, devices = [['keyboard', 'keyboard'], ['pad', 'gamepad'], ['touch', 'touch']];
    return [h('div', { class: 'rules' }, ...RULES.map((r) => h('p', {}, r))), h('h3', {}, 'Controls'), this.radio('device', devices, this.device, (v) => { this.device = v; const name = this.leaf; const down = name.scrollTop; name.replaceChildren(h('h2', {}, TITLES.keys), ...this.keys()); name.scrollTop = down; name.querySelector(':checked').focus(); }),
      h('p', { class: 'aside' }, simple ? `Tricks are simple: one ${this.device === 'keyboard' ? 'key' : 'button'} does what fits. In the settings you can choose every trick yourself.` : 'Tricks are advanced: the direction you hold chooses the trick, and you must land it.'), h('div', { class: 'tables' },
      table('Skating', row('move', 'push, steer, brake'), row('look', 'look around'), row('jump', 'jump; held, he jumps higher'), row('trick', simple ? 'a trick in the air; held at an edge or a rail: slide' : 'spin or flip in the air', !simple), !simple && row('grab', 'grab in the air', true), !simple && row('grind', 'slide on edges and rails', true), row('sprint', 'push harder'), row('camera', 'camera'), row('reset', 'back on the street')),
      table('Walking and flying', row('move', 'walk or fly'), row('look', 'look around'), free('sprint', 'run, fly faster'), row('jump', same ? 'jump; up while flying' : 'jump'), !same && row('up', 'up'), row('down', 'down'), free('fly', 'fly or walk'), this.device !== 'touch' && row('interact', 'hour, day, weather')),
      table('Everywhere', row('map', 'map'), row('pause', 'menu'), this.device === 'keyboard' && h('tr', {}, h('td', {}, h('kbd', {}, 'O')), h('td', {}, 'photo')), row('hide', 'hide the interface'), this.device === 'keyboard' && this.g.audio && h('tr', {}, h('td', {}, h('kbd', {}, 'N'), h('kbd', {}, 'B')), h('td', {}, 'music, all sound'))))];
  }

  settings() {
    const { g } = this, s = g.settings, r = g.renderer, own = (key, list) => this.radio(key, list, s.get(key), (v) => s.set(key, v)), range = (key, step, show) => this.slider({ ...CHOICES[key][1], step, value: s.get(key), show, set: (v) => s.set(key, v) });
    const size = h('small', { class: 'live' }), rows = (title, ...list) => h('section', {}, h('h3', {}, title), ...list), row = (label, control, extra) => h('div', { class: 'row' }, h('span', { class: 'label' }, label), h('div', {}, control, extra));
    const device = about(g); this.live = () => { text(size, `now ${r.w} × ${r.h} of ${r.W} × ${r.H}`); device.update(); }; this.live();
    const a = g.audio, volume = (name, label) => row(label, this.slider({ from: 0, to: 1, step: 0.05, value: a.volume[name], show: percent, set: (v) => a.setVolume(name, v) }));
    return [
      rows('Picture', row('Quality', own('quality', [['auto', `automatic (${g.guess})`], ['low', 'low'], ['medium', 'medium'], ['high', 'high'], ['ultra', 'ultra']])), row('Resolution, at most', range('resolution', 0.05, percent), size), row('Field of view', range('fov', 1, (v) => `${v}°`)), row('Memory', own('thrift', [[0, 'normal'], [1, 'less'], [2, 'least']]), h('small', {}, this.memory())), row('Frame rate', own('rate', [[false, 'hidden'], [true, 'shown']]))),
      rows('Skating', row('Tricks', own('tricks', [['simple', 'simple'], ['advanced', 'advanced']]), h('small', {}, `Simple: one ${this.ui.device === 'keyboard' ? 'key' : 'button'} does the trick that fits, and the dog lands by himself. Advanced: you choose, and you land.`))),
      rows('Looking around', row('Speed', range('look', 0.05, (v) => `×${v.toFixed(2)}`)), row('Up and down', own('invert', [[false, 'as moved'], [true, 'reversed']]))),
      a && rows('Sound', a.state === 'refused' && h('p', { class: 'aside' }, 'This browser refuses sound here. Everything else works.'), volume('master', 'All'), volume('effects', 'Skates'), volume('city', 'City'), volume('music', 'Music')),
      rows('Comfort', row('Movement of the picture', own('motion', [['system', 'as the system'], ['less', 'less'], ['full', 'full']])), row('Size of text', range('text', 0.05, percent))),
      g.save?.trouble && h('p', { class: 'aside' }, 'Nothing is being saved here. ', g.save.trouble !== 'elsewhere' && button('Clear what is stored', () => { g.save.clear(); this.write('settings'); }, { class: 'link' })),
      device.el,
    ].filter(Boolean);
  }

  memory() {
    const n = this.g.visit?.note.total ?? 0, often = n === 1 ? 'once' : n === 2 ? 'twice' : `${n} times`;
    return `With less memory the picture is less sharp, and less is shown far away. ${n ? `The browser has taken the picture away ${often} here, and each time the game went down by one step.` : 'When the browser takes the picture away, the game goes down by one step.'}`;
  }

  credits() {
    const linked = (text) => text.split(/(https:\/\/[^\s)]+)/).map((part, i) => (i % 2 ? h('a', { href: part, target: '_blank', rel: 'noopener' }, part.slice(8)) : part));          // every second part is an address
    return [h('div', { class: 'credits' }, ...CREDITS.map(([title, ...lines]) => h('section', {}, h('h3', {}, title), ...lines.map((l) => h('p', {}, linked(l))))))];
  }

  again() {
    return [h('p', {}, 'The city becomes a drawing again. Paint, points and finished districts are lost. Settings stay.'), h('p', { class: 'ask' },
      button('Keep my city', () => this.ui.back(), { class: 'go' }), button('Start again', () => { this.g.save.clear(); this.ui.leave(); }, { class: 'go red' }))];
  }

  // ---- controls ----
  radio(name, list, value, set) {
    return h('div', { class: 'radio', role: 'radiogroup' }, ...list.map(([v, label]) => { const i = h('input', { type: 'radio', name, onchange: () => { set(v); this.ui.click(); } }); i.checked = v === value; return h('label', {}, i, h('span', {}, label)); }));
  }
  slider({ from, to, step, value, show, set }) {
    const out = h('output', {}, show(value)), i = h('input', { type: 'range', min: from, max: to, step }), paint = () => i.style.setProperty('--at', (i.value - from) / (to - from)); i.value = value; paint();
    i.addEventListener('input', () => { const v = Math.min(to, Math.max(from, +i.value)); text(out, show(v)); paint(); set(v); }); return h('div', { class: 'slider' }, i, out);
  }
}
