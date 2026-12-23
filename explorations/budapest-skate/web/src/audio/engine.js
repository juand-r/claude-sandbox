// Everything that sounds behind one door.  The same object runs in the game, in the listening room (sound_room.html) and in the measurements.
import { Mixer } from './mixer.js';
import { Space } from './space.js';
import { Skate } from './skate.js';
import { City } from './city.js';
import { Birds } from './birds.js';
import { Bells } from './bells.js';
import { Music } from './music.js';
import { GameSounds } from './game.js';
import { Walk } from './walk.js';

// Messages of the game that make a sound (docs/ENGINE.md); a part answers one by having a method of that name.
export const MESSAGES = ['jump', 'land', 'grindStart', 'grindEnd', 'wallStart', 'wallEnd', 'knock', 'bail', 'splash', 'trick', 'combo', 'comboEnd', 'comboLost', 'paint', 'erase', 'pot',
  'mission', 'district', 'enemy', 'enemyMove', 'glass', 'pickup', 'ui', 'lightning'];

export class Engine {
  constructor(ctx, bank, fleet, index, seed) {
    const m = this.m = new Mixer(ctx, bank); this.ear = { pos: [0, 0, 0], right: [1, 0, 0], forward: [0, 0, -1], vel: [0, 0, 0] }; this.old = null;
    this.space = new Space(m); this.fleet = fleet; fleet.start(m, this.space);
    this.skate = new Skate(m, index); this.city = new City(m, this.space); this.birds = new Birds(m, this.space); this.bells = new Bells(m, this.space); this.walk = new Walk(m, index); this.music = new Music(m, seed); this.game = new GameSounds(m, this.music);
    this.parts = [this.skate, this.city, this.bells, this.music, this.game];
  }

  message(name, data) { for (const p of this.parts) p[name]?.(data); }

  update(g, dt) {
    const { ear, m } = this, { cam } = g;
    if (this.old && dt > 0) { const k = 1 - Math.exp(-dt * 12); let far = 0; for (let i = 0; i < 3; i++) far += (cam.pos[i] - this.old[i]) ** 2; for (let i = 0; i < 3; i++) ear.vel[i] += ((far > 9e4 * dt * dt ? 0 : (cam.pos[i] - this.old[i]) / dt) - ear.vel[i]) * k; }
    this.old = [cam.pos[0], cam.pos[1], cam.pos[2]]; ear.pos = this.old; ear.right = cam.right ?? ear.right; ear.forward = cam.forward ?? ear.forward;

    const quiet = !!g.paused; m.hold(quiet);                       // behind a menu the world stands still
    this.space.update(g, ear); this.game.update(g, ear);
    if (quiet) this.fleet.rest(); else { this.skate.update(g, ear, dt); this.walk.update(g, ear, dt); this.fleet.update(g, ear, dt); }
    this.city.update(g, ear, dt); this.birds.update(g, ear, dt, this.city.now); this.bells.update(g, ear, dt); this.music.update(g, ear, dt, quiet && g.ui?.screen !== 'settings');      // who sets the volume of the music wants to hear it
    m.sketch(this.city.real, g.mode === 'explore'); m.tidy();
  }
}
