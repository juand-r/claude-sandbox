// The tricks as data: names, groups, points before multipliers, and which one fits a moment.
//
// Every move that is finished is told with g.emit('trick', {name, group, base}).
// Groups: grab spin flip (in the air), grind, wall, manual, slide, air (gaps, drops, near misses, everything about the way he took).
import { clamp } from '../core/math.js';

const T = (group, base, rest = {}) => ({ group, base, ...rest });

// Directions of the stick: 0 none, then clockwise 1 forward, 2 forward right, 3 right, 4 back right, 5 back, 6 back left, 7 left, 8 forward left.
export function direction(x, y) { return Math.hypot(x, y) < 0.35 ? 0 : (Math.round(Math.atan2(x, y) / (Math.PI / 4)) + 8) % 8 + 1; }

// Grabs: held as long as the key is down.  time: how long he needs for it at least, seconds.
export const GRABS = {
  Safety:     T('grab', 50, { dir: [0, 6], time: 0.34 }),
  Rocket:     T('grab', 70, { dir: [1], time: 0.40 }),
  Mute:       T('grab', 60, { dir: [3], time: 0.36 }),
  Stale:      T('grab', 70, { dir: [7], time: 0.38 }),
  Method:     T('grab', 80, { dir: [5], time: 0.40 }),
  Cannonball: T('grab', 60, { dir: [8], time: 0.34 }),
  Kick:       T('grab', 70, { dir: [2], time: 0.40 }),
  Judo:       T('grab', 80, { dir: [4], time: 0.40 }),
};

// Turns in the air.  spin and flip: whole turns, spin to the side of the stick, flip forward (+) or backward (-).
export const TURNS = {
  '180':               T('spin', 40, { spin: 0.5, time: 0.28 }),
  '360':               T('spin', 90, { spin: 1, time: 0.44 }),
  '540':               T('spin', 150, { spin: 1.5, time: 0.60 }),
  '720':               T('spin', 220, { spin: 2, time: 0.78 }),
  '900':               T('spin', 300, { spin: 2.5, time: 0.95 }),
  '1080':              T('spin', 400, { spin: 3, time: 1.12 }),
  'Front flip':        T('flip', 120, { flip: 1, time: 0.58, dir: [0, 1] }),
  'Back flip':         T('flip', 120, { flip: -1, time: 0.58, dir: [5] }),
  'Bio 360':           T('flip', 200, { flip: 1, spin: 1, time: 0.72 }),
  'Flatspin 360':      T('flip', 200, { flip: -1, spin: 1, time: 0.72 }),
  'Misty 540':         T('flip', 250, { flip: 1, spin: 1.5, time: 0.84, dir: [2, 8] }),
  'Rodeo 540':         T('flip', 250, { flip: -1, spin: 1.5, time: 0.84, dir: [4, 6] }),
  'Cork 720':          T('flip', 330, { flip: -1, spin: 2, time: 1.02, dir: [3, 7] }),
  'Double front flip': T('flip', 300, { flip: 2, time: 1.06 }),
  'Double back flip':  T('flip', 300, { flip: -2, time: 1.06 }),
};

// Grinds.  The body turns by `turn` degrees away from the direction of the edge.
export const GRINDS = {
  Frontside: T('grind', 50, { dir: [0], turn: 90 }),
  Backside:  T('grind', 50, { dir: [5], turn: -90 }),
  Soul:      T('grind', 70, { dir: [1], turn: 50 }),
  Acid:      T('grind', 80, { dir: [3], turn: 20 }),
  Royale:    T('grind', 70, { dir: [7], turn: 86 }),
  Farv:      T('grind', 80, { dir: [6], turn: -86 }),
  Backslide: T('grind', 100, { dir: [4], turn: 82 }),
  Makio:     T('grind', 90, { dir: [2], turn: 26 }),
  Mizou:     T('grind', 80, { dir: [8], turn: 58 }),
  Unity:     T('grind', 80, { dir: [], turn: 88 }),
};
// What the same grind is worth on different edges, and how fast it slides: loss of speed in m/s2.
export const EDGE = {
  kerb: { worth: 0.6, drag: 0.75 }, bench: { worth: 0.8, drag: 0.7 }, ledge: { worth: 1, drag: 0.7 }, quay: { worth: 1, drag: 0.7 }, track: { worth: 0.9, drag: 0.45 },
  rail: { worth: 1.2, drag: 0.35 }, roof: { worth: 1.3, drag: 0.8 }, wire: { worth: 2, drag: 0.3 },
};

// Moves that come from the way he takes, not from a key of their own.
export const MOVES = {
  'Wall ride':   T('wall', 80), 'Wall climb': T('wall', 70), 'Wall plant': T('wall', 70), 'Wall jump': T('wall', 60), 'Corner': T('wall', 130), 'Ledge catch': T('wall', 60),
  'Manual':      T('manual', 40), 'Power slide': T('slide', 40), 'Vault': T('air', 40),
  'Transfer':    T('air', 120), 'Roof gap': T('air', 200), 'Onto the roof': T('air', 140), 'Long jump': T('air', 90), 'Big drop': T('air', 140), 'Near miss': T('air', 80),
};

export const ALL = { ...GRABS, ...TURNS, ...GRINDS, ...MOVES };
for (const k in ALL) ALL[k].name = k;

const byDirection = (table) => { const out = []; for (const t of Object.values(table)) for (const d of t.dir ?? []) out[d] = t; return out; };
const GRAB_AT = byDirection(GRABS), FLIP_AT = byDirection(TURNS), GRIND_AT = byDirection(GRINDS);

// ---- advanced mode: the player says what he wants ----
export const grabFor = (dir) => GRAB_AT[dir];
export const flipFor = (dir) => FLIP_AT[dir];
export const grindFor = (dir) => GRIND_AT[dir];
export const spinName = (half) => String(clamp(half, 1, 6) * 180);

// ---- simple mode: something that fits, and not always the same ----
const L = (table, f) => Object.values(table).filter(f);
const GRAB_LIST = Object.values(GRABS), GRIND_LIST = Object.values(GRINDS), SPINS = L(TURNS, (t) => t.group === 'spin' && t.spin >= 1), HALF = [TURNS['180']];
const SIDE = L(TURNS, (t) => t.spin >= 1), BACK = L(TURNS, (t) => t.flip < 0), FORWARD = [...GRAB_LIST, ...L(TURNS, (t) => t.flip > 0)];
const REST = 9;                                                    // after so many other tricks a trick is as good as new

export class Choice {
  constructor() { this.last = new Map(); this.count = 0; }         // name -> number of its last turn

  take(list, time) {                                               // worth most among those that fit into the time, less when it was used a short while ago
    let best = null, value = -1;
    for (const t of list) { if ((t.time ?? 0) > time) continue; const v = t.base ** 0.4 * Math.min(this.count - (this.last.get(t.name) ?? -REST), REST); if (v > value) { value = v; best = t; } }
    if (best) this.last.set(best.name, ++this.count);
    return best;
  }

  // time: seconds until he lands; x, y: the stick.  null when nothing fits.
  air(time, x, y) {
    if (Math.abs(x) > 0.5) return this.take(time > 0.8 ? SIDE : SPINS, time) ?? this.take(HALF, time);
    if (y < -0.5) return this.take(BACK, time) ?? this.take(GRAB_LIST, time);
    return this.take(FORWARD, time) ?? this.take(HALF, time);
  }
  edge() { return this.take(GRIND_LIST, 0); }
}
