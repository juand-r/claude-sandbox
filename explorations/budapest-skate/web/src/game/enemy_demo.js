// Shows the Meszelo in any act without a player: for pictures and for looking at one movement again and again.  Loaded only on demand.
//   game.enemy.demo('walk', 0.5)                       half a second after the beginning of the act, held still
//   game.enemy.demo('dance', 0, { play: true })        goes on by itself
// Options: at [x, z] (default: below the camera; the nearest street is taken), way (1 or -1 along the street), side (1 right, -1 left front),
// d (metres to the right of the middle of the street), view (see VIEWS), turn (degrees added to the view), colour 0..1, hits [[angle in degrees, height 0..1, size, colour 0..4], ...],
// anger 0..3, player [metres ahead, metres to the right], play, warm (seconds before the moment).
import { DEG, clamp } from '../core/math.js';
import { TIME } from './enemy_moves.js';

const FRAME = 1 / 60;
// Cameras: distance, height above his feet, degrees around him (0 = he is seen from the front, 90 = from his right side), height of the point looked at, angle of view,
// metres ahead of him of the point looked at.  The option `view` also takes such a list.
export const VIEWS = {
  game: [17, 1.9, 20, 4.6, 62], wide: [24, 1.9, 24, 4.6, 62], front: [15, 3.2, 0, 4.9, 46], front34: [15, 3.2, 35, 4.9, 46], side: [15, 3.2, 90, 4.9, 46], left: [15, 3.2, -90, 4.9, 46], back34: [15, 3.2, 150, 4.9, 46], back: [15, 3.2, 180, 4.9, 46],
  head: [6.5, 6.6, 30, 5.2, 40], hem: [6, 1.5, 40, 1.4, 45], top: [13, 15, 30, 2, 50], far: [120, 2.0, 0, 5, 40], farther: [200, 2.0, 0, 5, 30], slap: [13, 4.2, 62, 1.6, 58, 6], wave: [24, 1.9, 6, 2.6, 62], street: [15, 3.2, -125, 4.9, 50],
};
// What he does: [act, its details, seconds of standing before it].  Longer scenes follow from the acts themselves.
const act = (name, more = {}, before = 1.2) => ({ name, more, before });
export const SCENES = {
  stand: act('stand'), walk: act('walk', { quick: 0 }, 3), hurry: act('walk', { quick: 1 }, 3), mop: act('mop', { pace: 0.8 }, 2), dab: act('dab'), wipe: act('wipe'), fling: act('fling', { dir: 1 }), sulk: act('sulk'), notice: act('notice'),
  fume: act('fume'), sweep: act('sweepWarn', { dir: 1 }), slap: act('slapWarn'), flood: act('floodWarn'), hit: act('hit', { from: 0.7, much: 0.8 }), shake: act('shake'), stagger: act('stagger'), full: act('full'), dance: act('dance'), bow: act('bow'), enter: act('enter', {}, 0), leave: act('leave'), exit: act('exit'),
};
const ENDLESS = new Set(['walk', 'hurry', 'mop', 'stand', 'stagger']);              // held in the act for as long as one looks

export class Demo {
  constructor(enemy, name, t = 0, options = {}) {
    if (!(name in SCENES)) throw new Error(`No scene "${name}". Known: ${Object.keys(SCENES).join(', ')}`);
    Object.assign(this, { enemy, name, scene: SCENES[name], until: t, way: 1, side: 1, d: null, view: null, turn: 0, colour: 0, hits: [], anger: 0, player: null, play: false, warm: null, ready: false }, options);
    const { cam } = enemy.g; this.at ??= [cam.pos[0], cam.pos[2]]; cam.pos = [this.at[0], cam.pos[1], this.at[1]];                        // the city is loaded around the camera
  }
  get still() { return !this.play || !this.ready; }

  update(dt) {                                                     // false while the streets or the ground are not loaded
    const { enemy } = this, { brain, g } = enemy;
    if (!this.ready) { if (!brain.streets || g.solid && !g.solid.done) return false; this.begin(); this.ready = true; g.renderer.reset = true; } else if (this.play) this.tick(dt);
    if (this.view) this.look(); return true;
  }

  begin() {
    const { enemy, scene } = this, { brain, skin, lime, g } = enemy; brain.reset(); skin.clear(); lime.clear(); enemy.fresh = true; brain.rig.fresh = true;
    const path = brain.streets.path(this.at[0], this.at[1], 90, 90, { reach: 40 }); if (!path) throw new Error(`No street near ${this.at}`);
    const way = this.way, [a, b] = path.room(path.start, 2.4); Object.assign(brain, { path, s: path.start, way, side: this.side, active: true, anger: this.anger, colour: this.colour, shown: this.colour, noticed: true, time: 20 });
    brain.d = clamp(this.d ?? (this.side > 0 ? Math.min(5, b) : Math.max(-5, a)) * (['wipe', 'mop', 'walk', 'hurry', 'fling'].includes(this.name) ? 1 : 0), a, b); brain.place(1); brain.heading = brain.headingAlong(way);
    for (const [angle, high, size, colour] of this.hits) skin.splash(angle * DEG, high, size, colour, brain.random);
    const q = this.player; if (q) { const f = [Math.sin(brain.heading), -Math.cos(brain.heading)], x = brain.pos[0] + f[0] * q[0] - f[1] * q[1], z = brain.pos[2] + f[1] * q[0] + f[0] * q[1]; brain.puppet = { pos: [x, brain.height(x, z), z], vel: [0, 0, 0], state: 'ride' }; }
    this.t = -scene.before; brain.go('stand'); if (scene.before === 0) this.start();
    const warm = scene.before + this.until; for (let i = Math.round(warm / FRAME); i >= 0; i--) this.tick(FRAME);
  }

  start() {
    const { brain } = this.enemy, { name, more } = this.scene; if (name === 'dance') { const L = brain.path.length; Object.assign(brain, { lo: Math.max(0, brain.s - 30), hi: Math.min(L, brain.s + 30), pace: 1.6, left: 60, last: null, turned: true, taken: null }); }
    if (name === 'full' || name === 'exit') brain.turned = true; if (name === 'enter' || name === 'leave') brain.puddle('door', brain.pos[0], brain.pos[2], 3.1, TIME[name] + 0.6); if (name === 'exit') brain.puddle('colour', brain.pos[0], brain.pos[2], 3.4, TIME.exit + 0.4);
    if (name === 'wipe') { const w = brain.front(); if (!w) throw new Error('No house front is near enough to be wiped here'); brain.go('wipe', w); } else brain.go(name, name === 'slapWarn' ? { along: brain.way } : { ...more });
    brain.goal = name === 'walk' ? brain.s + brain.way * 80 : null; brain.slow = 1;
    for (const m of { notice: ['shock'], hit: ['shock'], fume: ['steam'], stagger: ['dizzy'], dance: ['notes'], full: ['shock'] }[name] ?? []) brain.mark(m, { shock: 0.7, steam: 1.6 }[m] ?? 60);
    this.begun = true;
  }

  tick(dt) {
    const { enemy } = this, { brain } = enemy; this.t += dt; if (!this.begun && this.t >= 0) this.start();
    if (ENDLESS.has(this.name) && this.begun && brain.act.name === this.scene.name) { brain.goal = brain.act.name === 'walk' ? brain.s + brain.way * 40 : null; if (this.name === 'stand' || this.name === 'mop') brain.act.t %= 1.5; }
    brain.cool = 9; brain.time = 20; enemy.advance(dt);
  }

  look() {
    const V = Array.isArray(this.view) ? this.view : VIEWS[this.view]; if (!V) throw new Error(`No view "${this.view}". Known: ${Object.keys(VIEWS).join(', ')}`);
    const [far, high, around, aim, fov, ahead = 0] = V, { brain, g } = this.enemy, h = brain.headingAlong(this.way), p = [brain.pos[0] + Math.sin(h) * ahead, brain.pos[1], brain.pos[2] - Math.cos(h) * ahead], a = h + (around + this.turn) * DEG, { cam } = g;
    cam.pos = [p[0] + Math.sin(a) * far, p[1] + high, p[2] - Math.cos(a) * far]; cam.yaw = Math.atan2(p[0] - cam.pos[0], -(p[2] - cam.pos[2])); cam.pitch = Math.atan2(aim - high, far); cam.fov = fov * DEG;
  }
}
