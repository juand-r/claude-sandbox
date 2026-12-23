// The bank of computed sounds.  A worker computes them: at the start what skating, points and music need, everything else when somebody
// asks for it (a nightingale costs nothing in January).  A sound that is not ready yet is `undefined`; loops simply begin a little later,
// single sounds should be asked for in time with Mixer.ready().
import { SKATE } from './recipes_skate.js';
import { GAME } from './recipes_game.js';
import { CITY } from './recipes_city.js';
import { BIRDS } from './recipes_birds.js';
import { MUSIC } from './recipes_music.js';
import { rng, hash } from '../core/math.js';

export const RECIPES = { ...SKATE, ...GAME, ...CITY, ...BIRDS, ...MUSIC };
const FIRST = [...Object.keys(SKATE), 'hum', 'tyre', 'engine_car', ...Object.keys(GAME), ...Object.keys(MUSIC)];

// The same name always gives the same sound.
export function compute(name) {
  const f = RECIPES[name]; if (!f) throw new Error(`There is no sound called ${name}`);
  return f(rng(hash(...[...name].map((c) => c.charCodeAt(0)))));
}

export class Bank {
  constructor() { this.buffers = new Map(); this.asked = new Set(); this.loops = new Set(); this.bytes = 0; this.ms = 0; }

  get ready() { return !!this.worker && this.buffers.size === this.asked.size; }                // nothing is being computed

  start(names = FIRST) {
    if (this.worker) return;
    this.worker = new Worker(new URL('./bank_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this.put(e.data);
    this.worker.onerror = (e) => { throw new Error('Sound worker: ' + e.message); };
    for (const name of names) this.get(name);
  }

  // The samples go into their buffer when they arrive, one sound at a time, so that no frame has to copy a megabyte at the first use.
  put({ name, rate, loop, channels, ms }) {
    const b = new AudioBuffer({ numberOfChannels: channels.length, length: channels[0].length, sampleRate: rate }); channels.forEach((c, i) => b.copyToChannel(c, i));
    this.buffers.set(name, b); if (loop) this.loops.add(name); this.bytes += channels.length * channels[0].byteLength; this.ms += ms;
  }

  get(name) {
    const b = this.buffers.get(name); if (b || this.asked.has(name)) return b;
    if (!(name in RECIPES)) throw new Error(`There is no sound called ${name}`);
    this.asked.add(name); this.worker.postMessage(name);
  }
}
