// Quality levels, the controller that keeps the frame rate by changing the resolution, and what the player can choose.
import { clamp, DEG } from './math.js';

// Metres around the player or the camera where the houses must be there before a place may be shown (ui/travel.js); the title loads no others until it can be left (world/city.js).
export const NEEDED = 330;

// maxOutput: megapixels of the finished picture; scale: largest and smallest share of it that is really drawn (per side)
// simple: metres from which on the ground is drawn with fewer corners (world/ground_far.js); materials: texels per side of a surface; skip: how many of the finest levels of the pictures of facades and trees are left out
export const TIERS = {
  low:    { maxOutput: 1.3, scale: [0.72, 0.42], shadowSize: 1024, citySize: 2048, shadowTaps: 4, ao: [1, 3], near: 90, mid: 1200, simple: 500, trees: 0.5, clouds: 0.5, reflections: 0, probe: 64, cars: 0.5, materials: 256, skip: 1, aniso: 2 },
  medium: { maxOutput: 2.1, scale: [0.80, 0.50], shadowSize: 1536, citySize: 2048, shadowTaps: 6, ao: [1, 4], near: 130, mid: 1600, simple: 700, trees: 0.75, clouds: 0.75, reflections: 1, probe: 96, cars: 0.8, materials: 512, skip: 0, aniso: 4 },
  high:   { maxOutput: 3.7, scale: [0.90, 0.55], shadowSize: 2048, citySize: 4096, shadowTaps: 8, ao: [2, 4], near: 170, mid: 2000, simple: 700, trees: 1, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, skip: 0, aniso: 8 },
  ultra:  { maxOutput: 8.3, scale: [1.00, 0.67], shadowSize: 2048, citySize: 4096, shadowTaps: 12, ao: [2, 6], near: 240, mid: 2600, simple: 700, trees: 1.25, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, skip: 0, aniso: 16 },
};

// Tablets and phones begin with the first of these pictures, and it grows from there: megapixels of the finished picture, one after the other, as long as the chip keeps up and textures and buffers
// together stay below `memory` megabytes (ResolutionControl).  No browser tells how much a page may take there; an iPad that had 362 lost its picture when the map was opened.
// shares: largest share of each of these pictures that is really drawn (per side).  A pixel that is drawn takes three times the memory of a finished one: 1.6 at 0.6 takes as much as 1.3 at 0.72, and shows more, because
// the temporal filter puts the finished pixels together from several frames.
// ahead: share of the usual margins in which parts of the city are loaded before they are needed and kept after that; things: metres within which street furniture and marks on the ground are there; layers: regions of the city that there is room for.
const TOUCH = { pictures: [1.6, 2.1, 2.6], shares: [0.6, 0.6, 0.6], memory: 230, ahead: 0.5, things: 500, layers: 24, clouds: 0.4, shadowTaps: 6 };
// Steps down after such an accident (the setting `thrift`, raised by ui/trouble.js).  A step is one level of quality; below the lowest level these values take the place of its own.
const LESS = [{}, { pictures: [1.2], shares: [0.6], memory: 180, ahead: 0.5, things: 400, near: 70, mid: 900, simple: 350 }, { pictures: [0.7], shares: [0.6], memory: 130, ahead: 0.3, things: 300, near: 50, mid: 600, simple: 250, materials: 128, trees: 0.3 }];

// What a level of quality means on this machine: its values, `name`: the level after the steps down, pictures, memory and ahead as above.
export function qualityOf(tier, { touch = false, thrift = 0 } = {}) {
  const names = Object.keys(TIERS), i = names.indexOf(tier), down = Math.min(i, thrift), name = names[i - down], q = TIERS[name];
  return { ...q, name, thrift, pictures: [q.maxOutput], shares: [q.scale[0]], memory: Infinity, ahead: 1, things: 900, layers: 48, ...(touch && name === names[0] ? TOUCH : {}), ...LESS[thrift - down] };
}

// First guess from the name of the graphics chip; the controller corrects it afterwards.
export function guessTier(rendererName, cores = 4, touch = false) {
  const r = rendererName;
  if (/SwiftShader|llvmpipe|Basic Render/i.test(r)) return 'low';
  if (touch) return 'low';
  if (/RTX|RX [67]\d{3}|RX 9\d{3}|Radeon Pro|Apple M\d (Max|Ultra)|Arc\(TM\) [AB]\d/i.test(r)) return 'ultra';
  if (/GTX 1[06]|RX 5\d{2,3}|Apple M\d Pro|Apple M[2-9]/i.test(r)) return 'high';
  if (/Apple|Iris|Radeon|Arc/i.test(r)) return 'medium';
  return cores >= 8 ? 'medium' : 'low';
}

// Watches how long frames take and moves the resolution in small steps.
// It looks at the slower half of the last frames, so a single hitch (loading) does not change the picture.
// Without a timer in the graphics card (Firefox, Safari) it only knows the time between frames, which is that of the screen as long as the card keeps up: whether more is possible can only be
// tried.  A try that fails is taken back, and the next one waits four times as long; otherwise the picture would lose its frame rate and its sharpness again and again.
const SLEPT = 250, WINDOW = { frames: 20, ms: 1000, least: 4 }, REST = { start: 500, change: 250 }, PATIENCE = { least: 4, most: 256 };      // ms; a window ends after so many frames or so much time; good windows before a try
//
// The finished picture itself can have several sizes (q.pictures).  When the largest share of it is drawn in time, the next larger one is tried with as many drawn pixels as before; when no more than that
// can be drawn of a larger one, the smaller one comes back.  `room` is asked whether there is memory for it.
const LESS_THAN_BEFORE = 0.9;                                      // of the share at which a larger picture begins: below that it is given up
export class ResolutionControl {
  constructor(tier, target = 60) { this.setTier(tier); this.target = target; this.times = []; this.fixed = 0; }
  setTier(tier, q = qualityOf(tier)) { this.least = q.scale[1]; this.pictures = q.pictures; this.shares = q.shares; this.size = 0; this.scale = this.max; }
  get output() { return this.pictures[this.size]; }                // megapixels
  room = () => true;                                               // (megapixels, share that is drawn, does it stand already) => is there memory for such a picture
  most(size) { return Math.min(this.shares[size], this.share); }   // share: what the player allows
  get max() { return this.most(this.size); }
  get min() { return Math.min(this.least, this.max); }
  equal(size) { return this.most(size - 1) * Math.sqrt(this.pictures[size - 1] / this.pictures[size]); }            // the share at which a picture has as many drawn pixels as the next smaller one at its best
  get grows() { return this.size + 1 < this.pictures.length && this.room(this.pictures[this.size + 1], this.most(this.size + 1), false); }
  larger() { this.size++; this.scale = Math.max(this.min, this.equal(this.size)); }
  smaller() { this.size--; this.scale = clamp(this.scale * Math.sqrt(this.pictures[this.size + 1] / this.pictures[this.size]), this.min, this.max); }
  limit(share) { this.share = share; this.scale = clamp(this.scale, this.min, this.max); }
  frame(ms, gpuMs) {
    if (ms <= SLEPT) this.pace = this.pace ? this.pace + (ms - this.pace) * 0.02 : ms;                       // milliseconds between two frames, for the page of the settings
    if (this.fixed) { this.scale = this.fixed; return; }
    const long = ms > SLEPT, first = long && !this.long; this.long = long; if (first) return;                 // one long frame: the tab was asleep.  Several one after the other: the machine is that slow
    this.times.push(gpuMs ?? ms); this.rest -= ms; this.time += ms;
    const n = this.times.length; if (this.rest > 0 || n < WINDOW.frames && (n < WINDOW.least || this.time < WINDOW.ms)) return;
    const t = this.times.splice(0).sort((a, b) => a - b), slow = t[Math.floor(n * 0.7)], budget = 1000 / this.target, before = this.scale; this.time = 0;
    if (this.size && !this.room(this.output, this.max, true)) { this.smaller(); this.from = null; this.good = 0; this.patience = Math.min(this.patience * 4, PATIENCE.most); }
    else if (gpuMs !== undefined) this.step(slow, slow > budget * 0.88, slow < budget * 0.68, budget); else this.attempt(slow, slow > budget * 1.12, slow < budget * 1.03, budget);
    if (this.scale !== before) this.rest = REST.change;
  }
  step(slow, less, more, budget) {
    if (less) this.scale = clamp(this.scale * clamp(Math.sqrt(budget * 0.8 / slow), 0.8, 0.97), this.min, this.max);
    else if (more && this.scale < this.max) this.scale = clamp(this.scale * 1.04, this.min, this.max); else if (more && this.grows) this.larger();
    if (this.size && this.scale < this.equal(this.size) * LESS_THAN_BEFORE) this.smaller();
  }
  attempt(slow, less, good, budget) {
    if (less) { if (this.from) { [this.scale, this.size] = this.from; this.patience = Math.min(this.patience * 4, PATIENCE.most); } else this.step(slow, true, false, budget); this.from = null; this.good = 0; return; }
    if (!good || ++this.good < (this.from ? PATIENCE.least : this.patience)) return;
    if (this.from) { this.from = null; this.patience = Math.max(this.patience / 2, PATIENCE.least); }          // the last try has held
    this.good = 0; if (this.scale < this.max || this.grows) { this.from = [this.scale, this.size]; this.step(slow, false, true, budget); }
  }
  good = 0; from = null; patience = PATIENCE.least; time = 0; rest = REST.start; long = false; share = 1; scale = 1;    // from: [scale, size] before a try that is not yet judged
}

// ---- what the player can choose ----
//   g.settings.get('fov')   g.settings.set('fov', 70)   message `setting` {key, value}   g.settings.calm: less motion is wanted   g.settings.fov: field of view in radians
// Each entry: the value at the start, then what is allowed: a list, or a range [from, to].
export const CHOICES = {
  quality: ['auto', ['auto', ...Object.keys(TIERS)]],
  resolution: [1, { from: 0.4, to: 1 }],                           // largest share of the full resolution, per side
  fov: [62, { from: 50, to: 95 }],                                 // degrees between the lower and the upper edge of the picture
  look: [1, { from: 0.3, to: 3 }], invert: [false, [false, true]], // speed and direction of looking
  tricks: ['simple', ['simple', 'advanced']],                      // one key does the trick that fits, or the player chooses
  motion: ['system', ['system', 'less', 'full']],
  text: [1, { from: 0.85, to: 1.6 }],                              // size of the letters
  rate: [false, [false, true]],                                    // show the frame rate
  thrift: [0, [0, 1, 2]],                                          // how much memory the game saves: 0 nothing, 1 some, 2 all it can (qualityOf).  Goes up by itself after the browser has taken the picture away (core/visit.js)
};
const allowed = (key, v) => { const rule = CHOICES[key]?.[1]; return Array.isArray(rule) ? rule.includes(v) : !!rule && typeof v === 'number' && v >= rule.from && v <= rule.to; };

// Read directly and not with g.save: the title and the renderer need the values before the parts of the game exist.
// When the browser refuses its storage, g.save tells the player.
export function kept() {
  let found = null;
  try { found = JSON.parse(globalThis.localStorage?.getItem('pamacs.settings') ?? null); } catch (e) { console.warn('No kept settings: ' + e.message); }
  return Object.fromEntries(Object.entries(CHOICES).map(([k, [first]]) => [k, found && allowed(k, found[k]) ? found[k] : first]));
}

export class Settings {
  constructor(g) {
    this.g = g; this.values = g.tool ? Object.fromEntries(Object.entries(CHOICES).map(([k, [first]]) => [k, first])) : kept();
    const { thrift = 0 } = g.options ?? {}; this.raised = thrift > this.values.thrift; if (this.raised) this.values.thrift = thrift;                  // the last visit ended by an accident (core/visit.js)
    g.on('mode', () => this.show('fov')); g.on('save', () => this.keep());                               // a new game keeps the settings
  }
  keep() { this.g.save?.set('settings', this.values); }

  get(key) { if (!(key in CHOICES)) throw new Error(`There is no setting called "${key}"`); return this.values[key]; }
  set(key, v) {
    if (!allowed(key, v)) throw new Error(`The setting "${key}" cannot be ${v}`);
    if (this.values[key] === v) return;
    this.values = { ...this.values, [key]: v }; this.show(key); this.keep(); this.g.emit('setting', { key, value: v });
  }

  get tier() { return this.values.quality === 'auto' ? this.g.guess : this.values.quality; }
  get fov() { return this.values.fov * DEG; }
  get thrift() { return this.values.thrift; }
  get calm() { return this.values.motion === 'less' || this.values.motion === 'system' && matchMedia('(prefers-reduced-motion: reduce)').matches; }

  apply() { for (const k of ['resolution', 'fov', 'look', 'invert', 'tricks']) this.show(k); }

  // Tells the part that a setting belongs to.  The others are asked for with get() by those who need them.
  show(key) {
    const { g, values: v } = this, r = g.renderer;
    if (key === 'quality' || key === 'thrift') r.setTier(this.tier);
    if (key === 'resolution' && r.control.share !== v.resolution) { r.control.limit(v.resolution); r.W = 0; }
    if (key === 'fov' && g.mode === 'explore' && !g.tool) g.cam.fov = this.fov;                       // while skating the camera of game/chase.js reads it
    if (key === 'look') g.input.sensitivity = v.look;
    if (key === 'invert') g.input.invert = v.invert;
    if (key === 'tricks' && g.skate) g.skate.simple = v.tricks === 'simple';
    g.redraw();
  }
}
