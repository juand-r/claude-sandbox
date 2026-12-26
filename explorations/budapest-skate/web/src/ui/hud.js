// What is on the screen while one skates or walks: small map, task, mark in the world, points, pot of paint, combo, signs of places, spoken lines,
// keys.  Everything stays at the border and fades when nothing happens.  A frame costs a few comparisons; the DOM is touched only when a value changes.
import { h, svg, text, flag, style, hide } from './dom.js';
import { MiniMap } from './minimap.js';
import { Hints } from './hints.js';
import { aim, distance } from './aim.js';
import { clamp } from '../core/math.js';

const NUMBER = new Intl.NumberFormat('en-GB', { useGrouping: true }), number = (n) => NUMBER.format(Math.round(n)).replaceAll(',', '\u202f');        // thin spaces, as in Hungary
const AWAKE = 7;                                                   // seconds that a changed thing stays before it fades
const MOVES = 4;                                                   // last moves of a combo that are written out
const BEAT = 0.08;                                                 // seconds between two numbers of a running combo: nobody reads faster, and every new number costs a layout
const LINE = 2.4;                                                  // seconds of a full pencil line under the combo (RULES.hold in game/score.js)
const PLATE = 3.4, REAL = 7, AGAIN = 150;                          // a sign stays so long, that of a finished district longer; the same street is announced again after so many seconds
const BESIDE = { play: 33, explore: 13 };                          // rem from the left border to the end of the task, or of the small map: a sign that does not fit beside it takes its place
const REST = 2.5;                                                  // who stands still so long wants to read: everything comes back
const HERE = 14, LOOK = 0.4;                                       // metres to the middle of a street; seconds between two looks at the map
const BELOW = 0.46;                                                // on an upright phone the sign at the border stands below this share of the height: over it are the spoken lines
const NEW = 2;                                                     // whoever has finished fewer tasks is told how one begins and where the next one is
const RING = 'Roll into the painted ring and the task begins.';
const STARS = ['', 'one star of three', 'two stars of three', 'three stars of three'];          // how quickly a task was done

// How far a step is, in the unit of its kind.  a: g.missions.active.  In a race it is the rival who counts: the sign shows how far the player has to go.
export function tally({ kind, count, total, unit = '', rival }) {
  if (rival) return `${rival.name}: ${distance(rival.rest)} to go`;
  if (kind === 'paint' || kind === 'enemy') return `${Math.round(count)} % ${kind === 'paint' ? 'painted' : 'full of colour'}`;
  return total > 1 ? `${number(count)} of ${number(total)} ${unit}`.trimEnd() : '';
}

export class Hud {
  constructor(g, ui) { this.g = g; this.ui = ui; }

  init(g) {
    this.mini = new MiniMap(g, this.ui); this.said = new Said(); this.plate = new Plate(g, this.ui); this.hints = new Hints(g, this.ui); this.mark = new Mark(g, this.ui);
    this.task = h('div', { class: 'task strip' }, this.title = h('small'), this.step = h('p'), h('div', { class: 'tally' }, this.count = h('span'), this.clock = h('span', { class: 'clock' })), this.hint = h('p', { class: 'aside' }));
    this.points = h('b', {}, '0'); this.gain = h('span', { class: 'gain', 'aria-hidden': 'true' });
    this.pot = pot(); this.score = h('div', { class: 'score' }, h('div', { class: 'strip' }, this.points, h('small', {}, 'points')), this.pot.el, this.gain);
    this.menu = h('button', { type: 'button', class: 'menu', 'aria-label': 'Menu', onclick: () => this.ui.open('pause') }, h('span', { 'aria-hidden': 'true' }, 'Menu'));
    this.combo = new Combo(this); this.rate = h('div', { class: 'rate strip', hidden: true });
    this.el = h('div', { id: 'hud' }, this.mark.el, h('div', { class: 'tl' }, this.mini.el, this.task), h('div', { class: 'tr' }, this.score, this.rate, this.menu), this.combo.el, this.plate.el, h('div', { class: 'low' }, this.said.el, this.hints.el));
    this.ui.root.append(this.el);
    this.wakes = new Map(); this.frames = 0; this.second = 0; this.shown = new Map();
    g.on('comboEnd', (e) => { this.combo.end(e, true); this.won(e.points); }); g.on('comboLost', (e) => this.combo.end(e, false)); g.on('pot', () => this.wake(this.score));
    g.on('district', (e) => { if (e.what === 'enter') this.district(e.index); if (e.what === 'real') this.real(e.index); if (e.what === 'real' || e.what === 'task') this.mini.news(); });
    g.on('mission', (e) => { this.wake(this.task, 12); this.mission(e); });
    g.on('mode', () => { this.wake(this.score); this.mini.news(); this.street = 0; this.combo.clear(); });
  }

  // A thing that changed is fully visible for a while.
  wake(e, seconds = AWAKE) { this.wakes.set(e, Math.max(this.wakes.get(e) ?? 0, seconds)); flag(e, 'faded', false); }
  sleep(dt) { for (const [e, t] of this.wakes) if (t <= dt) { this.wakes.delete(e); flag(e, 'faded', true); } else this.wakes.set(e, t - dt); }

  update(dt, now) {
    const { g, ui } = this, play = g.mode === 'play';
    flag(this.el, 'play', play); flag(this.el, 'show', !!g.districts?.show); hide(this.el, g.mode === 'title');
    this.said.update(dt); if (g.mode === 'title') return;
    if (ui.screen === 'play' || ui.screen === 'bar') { this.sleep(dt); this.plate.update(dt); this.hints.update(dt); this.mini.update(dt, now); if ((this.look = (this.look ?? 0) - dt) <= 0) { this.look = LOOK; this.streets(now); } }
    if (play) { this.tell(); this.combo.update(dt); this.still = g.player?.speed > 0.6 ? 0 : (this.still ?? 0) + dt; if (this.still > REST) { this.wake(this.task, 1); this.wake(this.score, 1); } }
    this.speed(dt);
  }

  place() { this.mark.place(); this.mini.turn(); }

  // ---- task ----
  tell() {
    const { g } = this, a = g.missions?.active, s = g.score; let title = '', step = '', count = '', clock = '', aside = '';
    if (a) { title = a.title; step = a.text; aside = a.hint ?? ''; count = tally(a); if (a.left !== null && a.left !== undefined) clock = `${Math.floor(a.left / 60)}:${String(Math.floor(a.left % 60)).padStart(2, '0')}`; }
    else {
      const o = g.missions?.offers?.find((x) => !x.result); if (o) { title = 'Task near here'; step = o.title; count = distance(o.away ?? 0); }
      else if (g.missions?.next) { title = 'Next task'; step = g.missions.next.title; count = distance(g.missions.next.away ?? 0); }
    }
    if (step !== this.step.shown || aside && aside !== this.hint.shown || a && !g.missions.count) this.wake(this.task, 12);       // the very first task stays: its sentences are the lesson
    text(this.title, title); text(this.step, step); text(this.count, count); text(this.clock, clock); text(this.hint, aside); hide(this.hint, !aside); hide(this.count.parentNode, !count && !clock);
    hide(this.task, !step); flag(this.task, 'free', !a); flag(this.task, 'counts', !!a && !!(count || clock)); flag(this.clock, 'late', a?.left < 10);
    if (s) { const p = number(s.points); if (p !== this.points.shown) { if (this.points.shown) this.wake(this.score); text(this.points, p); } this.pot.fill(s.pot, s.wide); flag(this.pot.el, 'near', s.pot > 0.6 || s.wide > 0); }
  }

  mission({ what }) {
    const { missions } = this.g, last = missions?.last;
    if (what === 'offer' && missions.count < NEW) this.ui.say(RING, 4);
    if (what === 'start') this.said.drop(RING);                     // who comes by the map stands in the ring already
    if (what !== 'done' || !last) return;
    const time = `${Math.floor(last.time / 60)}:${String(Math.floor(last.time % 60)).padStart(2, '0')}`; if (last.first && missions.count === 1) this.ui.say('The blue sign leads to the next task. Or skate where you like: all of Budapest is open.', 7);
    if (last.fact) this.said.say(last.fact, 7, true);
    const { districts } = this.g, i = districts?.of?.(last.id) ?? -1; this.plate.now(last.best && !last.first ? 'Done, your best time' : 'Done', time, STARS[last.grade] ?? '');
    if (districts?.list[i] && !districts.list[i].real) this.district(i);                          // and then how far this district is; a finished one has a sign of its own
  }

  won(points) { this.wake(this.score); text(this.gain, '+' + number(points)); this.gain.classList.remove('up'); void this.gain.offsetWidth; this.gain.classList.add('up'); }

  // ---- signs ----
  district(i) {                                                    // two districts have no name but their number
    const d = this.g.districts?.list[i], ker = `${d?.roman}. kerület`; if (d) this.plate.show(d.name === ker ? 'Budapest' : ker, d.name, d.real ? 'real' : `${d.done ?? 0} of ${d.tasks.length} tasks done here`);
  }

  // A finished district: the picture from above belongs to it, everything else steps back (class 'show').
  real(i) { const { list, count } = this.g.districts, d = list[i]; this.plate.show('Real now', d.name, count === list.length ? 'and with it all of Budapest' : `${count} of ${list.length} districts`, REAL); }

  streets(now) {                                                   // a well-known street under the feet?
    const { streets } = this.ui, p = this.g.player?.pos ?? this.g.cam.pos; if (!streets.ready || this.g.mode === 'explore' && this.g.explore?.flying) return;
    const s = streets.near(p[0], p[2], HERE); if (!s || !s.known || s.id === this.street) return;
    this.street = s.id; if (now - (this.shown.get(s.id) ?? -1e9) < AGAIN) return;
    this.shown.set(s.id, now); this.plate.show(`${s.district}. ker.`, s.name);
  }

  // ---- frame rate ----
  speed(dt) {
    const on = this.g.settings.get('rate'); hide(this.rate, !on); if (!on) return;
    this.frames++; this.second += dt; if (this.second < 0.5) return;
    const r = this.g.renderer; text(this.rate, `${Math.round(this.frames / this.second)} fps  ${r.w}×${r.h}`); this.frames = this.second = 0;
  }
}

// ---- the mark in the world ----
// A stop sign on a pole.  Outside of the picture it stands at the border and its arrow shows where to turn.
const LIFT = 2.6, CLOSE = 9;                                       // metres above the ground; nearer than this the mark in the world itself is enough

class Mark {
  constructor(g, ui) {
    this.g = g; this.ui = ui; this.at = {}; this.goal = [0, 0, 0];
    this.el = h('div', { class: 'mark', hidden: true, 'aria-hidden': 'true' }, h('i', { class: 'pole' }), this.disc = h('b'), this.arrow = h('i', { class: 'arrow' }), this.far = h('span'));
  }
  place() {
    const { g, el } = this, a = g.missions?.active, o = !a && g.missions?.offers?.find((x) => !x.result) || !a && g.missions?.next, t = a ? a.target : o?.start;
    const show = g.mode === 'play' && this.ui.screen === 'play' && !!t && !g.districts?.show; hide(el, !show); if (!show) return;
    const { wide: w, high: H } = this.ui, size = g.settings.get('text'), p = this.at;
    const thumb = g.input.device === 'touch', key = [w, H, size, thumb].join();
    if (this.key !== key) { this.key = key; const u = this.ui.rem; this.edge = { l: u * 3, r: u * (thumb && w > H ? 16.5 : 3), t: Math.min(u * 13, H * 0.34), b: H > w ? H * 0.42 : Math.min(u * 6, H * 0.2) }; }        // free of what stands at the border
    this.goal[0] = t[0]; this.goal[1] = t[1] + LIFT; this.goal[2] = t[2]; g.cam.aspect = w / H;
    aim(g.cam, this.goal, w, H, this.edge, p);
    if (!p.inside && thumb && H > w) p.y = Math.max(p.y, H * BELOW);
    el.style.transform = `translate3d(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px, 0)`; flag(el, 'out', !p.inside); if (!p.inside) this.arrow.style.transform = `rotate(${p.turn.toFixed(2)}rad)`;
    const mid = Math.hypot(p.x - w / 2, p.y - H / 2) / H, fade = clamp((p.away - CLOSE) / 8, 0, 1) * (p.inside ? clamp(0.55 + mid * 2, 0.55, 1) : 1); style(el, 'opacity', fade.toFixed(2));
    text(this.far, distance(p.away)); text(this.disc, a ? String(a.step + 1) : '?'); flag(el, 'offer', !a);
  }
}

// ---- the pot ----
function pot() {
  const level = svg('rect', { x: 5, width: 30, height: 30, y: 34, class: 'paint' });
  const el = h('div', { class: 'pot', role: 'img' }, svg('svg', { viewBox: '0 0 40 42', 'aria-hidden': 'true' }, svg('clipPath', { id: 'pot-inside' }, svg('path', { d: 'M6 13H34L32 37Q20 40 8 37Z' })), svg('g', { 'clip-path': 'url(#pot-inside)' }, level),
    svg('path', { class: 'pencil', d: 'M5 12Q20 8 35 12Q20 16 5 12L8 37Q20 41 32 37L35 12M6 13Q20-6 34 13' })), h('small', { class: 'brim' }), h('small'));
  const [, word, time] = el.childNodes;
  return { el, fill(share, wide) {
    hide(el, share === undefined); if (share === undefined) return;
    const s = wide > 0 ? 1 : share; style(level, 'transform', `translateY(${(-s * 24).toFixed(1)}px)`); flag(el, 'full', s >= 1); flag(el, 'pouring', wide > 0);
    const t = wide > 0 ? 'broad brush' : s >= 1 ? 'full' : ''; text(word, t); text(time, wide > 0 ? `${Math.ceil(wide)} s` : ''); if (el.said !== t) { el.said = t; el.setAttribute('aria-label', `Pot of paint ${t || Math.round(s * 100) + ' %'}`); }
  } };
}

// ---- the combo ----
class Combo {
  constructor(hud) { this.hud = hud; this.el = h('div', { class: 'combo', hidden: true }, this.moves = h('ol'), h('p', {}, this.points = h('b'), this.mult = h('span', { class: 'mult' })), h('div', { class: 'left' }, this.line = h('i'))); this.gone = 0; this.key = ''; }

  update(dt) {
    const c = this.hud.g.score?.combo;
    if (!c) { if (this.gone > 0 && (this.gone -= dt) <= 0) this.clear(); return; }
    if (this.gone) this.clear(); hide(this.el, false);
    const key = c.moves.length + c.moves.at(-1); if (key !== this.key) { this.key = key; this.write(c.moves); this.beat = 0; }
    if ((this.beat -= dt) <= 0) { this.beat = BEAT; text(this.points, number(c.points)); text(this.mult, `×${c.mult}`); }
    style(this.line, 'transform', `scaleX(${clamp(c.left / LINE, 0, 1).toFixed(2)})`);
  }
  write(moves) { this.moves.replaceChildren(...moves.slice(-MOVES).map((m) => h('li', {}, m))); }
  end({ points }, won) { this.gone = won ? 1.4 : 1.9; hide(this.el, false); text(this.points, number(points)); this.el.classList.add(won ? 'won' : 'lost'); }
  clear() { this.gone = 0; this.key = ''; this.el.classList.remove('won', 'lost'); hide(this.el, true); }
}

// ---- the enamel sign ----
class Plate {
  constructor(g, ui) { this.g = g; this.ui = ui; this.el = h('div', { class: 'plate', hidden: true }, this.over = h('small'), this.name = h('b'), this.under = h('span')); this.left = 0; this.next = []; }
  show(over, name, under = '', stay = PLATE) { this.next = this.next.filter((n) => n[1] !== name).slice(-1); this.next.push([over, name, under, stay]); }
  now(...sign) { this.next.length = 0; this.show(...sign); this.left = Math.min(this.left, 0.9); }          // a reward does not wait behind the names of streets
  update(dt) {
    if (this.left > 0) { this.left -= dt; if (this.left < 0.35) flag(this.el, 'in', false); if (this.left > (this.next.length ? 0.9 : 0)) return; hide(this.el, true); this.left = 0; }
    const n = this.next.shift(); if (!n) return;
    text(this.over, n[0]); text(this.name, n[1]); text(this.under, n[2]); hide(this.under, !n[2]); hide(this.el, false);
    flag(this.el, 'over', innerWidth - this.el.offsetWidth < 2 * BESIDE[this.g.mode] * this.ui.rem); flag(this.el, 'in', true); this.left = n[3];        // (asking for the width also makes the browser show the start of the movement)
  }
}

// ---- spoken lines ----
export class Said {
  constructor() { this.el = h('p', { class: 'said strip', hidden: true, 'aria-live': 'polite' }); this.left = 0; this.next = []; }
  // patient: the line waits until the one before it has had its time
  say(s, seconds, patient = false) { if (this.el.shown === s && this.left > 0) { this.left = seconds; return; } this.next.push([s, seconds]); if (this.next.length > 3) this.next.shift(); if (this.left > 1.4 && !patient) this.left = 1.4; }        // the old line gets a moment to be read to its end
  drop(s) { this.next = this.next.filter(([t]) => t !== s); if (this.el.shown === s) this.left = 0; }
  update(dt) {
    if (this.left > 0 && (this.left -= dt) > 0) return;
    const n = this.next.shift(); if (!n) { hide(this.el, true); return; }
    text(this.el, n[0]); this.left = n[1]; hide(this.el, false);
  }
}

