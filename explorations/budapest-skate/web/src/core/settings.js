// Quality levels, the controller that keeps the frame rate by changing the resolution, and what the player can choose.
import { clamp, DEG } from './math.js';

// Metres around the player or the camera where the houses must be there before a place may be shown (ui/travel.js); the title loads no others until it can be left (world/city.js).
export const NEEDED = 330;

// maxOutput: megapixels of the finished picture; scale: largest and smallest share of it that is really drawn (per side)
// materials: texels per side of a surface; skip: how many of the finest levels of the pictures of facades and trees are left out
export const TIERS = {
  low:    { maxOutput: 1.3, scale: [0.72, 0.42], shadowSize: 1024, citySize: 2048, shadowTaps: 4, ao: [1, 3], near: 90, mid: 1200, trees: 0.5, clouds: 0.5, reflections: 0, probe: 64, cars: 0.5, materials: 256, skip: 1, aniso: 2 },
  medium: { maxOutput: 2.1, scale: [0.80, 0.50], shadowSize: 1536, citySize: 2048, shadowTaps: 6, ao: [1, 4], near: 130, mid: 1600, trees: 0.75, clouds: 0.75, reflections: 1, probe: 96, cars: 0.8, materials: 512, skip: 0, aniso: 4 },
  high:   { maxOutput: 3.7, scale: [0.90, 0.55], shadowSize: 2048, citySize: 4096, shadowTaps: 8, ao: [2, 4], near: 170, mid: 2000, trees: 1, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, skip: 0, aniso: 8 },
  ultra:  { maxOutput: 8.3, scale: [1.00, 0.67], shadowSize: 2048, citySize: 4096, shadowTaps: 12, ao: [2, 6], near: 240, mid: 2600, trees: 1.25, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, skip: 0, aniso: 16 },
};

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
export class ResolutionControl {
  constructor(tier, target = 60) { this.setTier(tier); this.target = target; this.times = []; this.fixed = 0; }
  setTier(tier) { [this.best, this.least] = TIERS[tier].scale; this.limit(this.share); this.scale = this.max; }
  limit(share) { this.share = share; this.max = Math.min(this.best, share); this.min = Math.min(this.least, this.max); this.scale = clamp(this.scale, this.min, this.max); }
  frame(ms, gpuMs) {
    if (this.fixed) { this.scale = this.fixed; return; }
    const long = ms > SLEPT, first = long && !this.long; this.long = long; if (first) return;                 // one long frame: the tab was asleep.  Several one after the other: the machine is that slow
    this.times.push(gpuMs ?? ms); this.rest -= ms; this.time += ms;
    const n = this.times.length; if (this.rest > 0 || n < WINDOW.frames && (n < WINDOW.least || this.time < WINDOW.ms)) return;
    const t = this.times.splice(0).sort((a, b) => a - b), slow = t[Math.floor(n * 0.7)], budget = 1000 / this.target, before = this.scale; this.time = 0;
    if (gpuMs !== undefined) this.step(slow, slow > budget * 0.88, slow < budget * 0.68, budget); else this.attempt(slow, slow > budget * 1.12, slow < budget * 1.03, budget);
    if (this.scale !== before) this.rest = REST.change;
  }
  step(slow, less, more, budget) {
    if (less) this.scale = clamp(this.scale * clamp(Math.sqrt(budget * 0.8 / slow), 0.8, 0.97), this.min, this.max); else if (more) this.scale = clamp(this.scale * 1.04, this.min, this.max);
  }
  attempt(slow, less, good, budget) {
    if (less) { if (this.from) { this.scale = this.from; this.patience = Math.min(this.patience * 4, PATIENCE.most); } else this.step(slow, true, false, budget); this.from = 0; this.good = 0; return; }
    if (!good || ++this.good < (this.from ? PATIENCE.least : this.patience)) return;
    if (this.from) { this.from = 0; this.patience = Math.max(this.patience / 2, PATIENCE.least); }             // the last try has held
    this.good = 0; if (this.scale < this.max) { this.from = this.scale; this.step(slow, false, true, budget); }
  }
  good = 0; from = 0; patience = PATIENCE.least; time = 0; rest = REST.start; long = false; share = 1; scale = 1;       // from: the scale before a try that is not yet judged, or 0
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
  thrift: [0, [0, 1, 2]],                                          // how much memory the game saves: 0 nothing, 1 some, 2 all it can.  Goes up by itself after the browser has taken the picture away (core/visit.js)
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
    if (key === 'quality') r.setTier(this.tier);
    if (key === 'resolution' && r.control.share !== v.resolution) { r.control.limit(v.resolution); r.W = 0; }
    if (key === 'fov' && g.mode === 'explore' && !g.tool) g.cam.fov = this.fov;                       // while skating the camera of game/chase.js reads it
    if (key === 'look') g.input.sensitivity = v.look;
    if (key === 'invert') g.input.invert = v.invert;
    if (key === 'tricks' && g.skate) g.skate.simple = v.tricks === 'simple';
    g.redraw();
  }
}
