// The bank of computed sounds.  A worker fills it in the order of the list; the main thread only copies finished samples into buffers.
import { SKATE } from './recipes_skate.js';
import { GAME } from './recipes_game.js';
import { CITY } from './recipes_city.js';
import { BIRDS } from './recipes_birds.js';
import { MUSIC } from './recipes_music.js';
import { rng, hash } from '../core/math.js';

export const RECIPES = { ...SKATE, ...GAME, ...CITY, ...BIRDS, ...MUSIC };        // in the order in which they are needed

// The same name always gives the same sound.
export function compute(name) {
  const f = RECIPES[name]; if (!f) throw new Error(`There is no sound called ${name}`);
  return f(rng(hash(...[...name].map((c) => c.charCodeAt(0)))));
}

export class Bank {
  constructor() { this.raw = new Map(); this.buffers = new Map(); this.loops = new Set(); this.count = 0; this.bytes = 0; this.ms = 0; }

  // Computes everything in the background.
  start() {
    if (this.worker) return;
    this.worker = new Worker(new URL('./bank_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => { if (e.data.done) { this.worker.terminate(); this.full = true; this.ms = e.data.ms; } else this.put(e.data); };
    this.worker.onerror = (e) => { throw new Error('Sound worker: ' + e.message); };
    this.worker.postMessage(Object.keys(RECIPES));
  }

  put(s) { this.raw.set(s.name, s); this.count++; for (const c of s.channels) this.bytes += c.byteLength; if (s.loop) this.loops.add(s.name); }

  get(ctx, name) {
    let b = this.buffers.get(name); if (b) return b;
    if (!(name in RECIPES)) throw new Error(`There is no sound called ${name}`);
    const s = this.raw.get(name); if (!s) return undefined;
    b = ctx.createBuffer(s.channels.length, s.channels[0].length, s.rate);
    s.channels.forEach((c, i) => b.copyToChannel(c, i));
    this.buffers.set(name, b); this.raw.delete(name);
    return b;
  }
}
