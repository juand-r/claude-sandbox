// The opening of two worlds: about seventeen seconds in which one wire that differs grows into another
// picture. The camera goes the way of the difference: from the pad along its wire to two flip-flops,
// then to the rows of the program where the ways part. From there it goes back until the whole
// chip is in view, and time runs faster and faster, on the logarithmic clock of the strip. It stands
// still for a moment at everything that has a name.
//
// The film begins while the worker still looks for what it will show. If the next scene is not
// known yet, the present one stands a little longer.
import { KEY_DELAY } from "../../why/history.mjs";
import { TICK } from "./engine.js";

const PAD_SEEN = 2600, FLIPFLOPS_SEEN = 1000;          // lambda; how much of the chip is in view beside the thing itself
const THING_SEEN = [900, 600];                         // the same for a variable or a pixel
const ROWS_SEEN = 22;                                  // rows of the program in view where the ways part
const STEPS = 9;                                       // instructions before the ways part that are shown one by one
const HOLD = 1.5;                                      // seconds for which time stands still at a moment that has a name
const HOMEWARD = 1.4, THROUGH = 0.9;                   // seconds: at least until the first of these moments, while the camera goes back; and for the whole tick after that
const REEL = 44;                                       // moments of the last scene
const REEL_SHARE = 0.72;                               // part of the last scene in which time runs; then it stands still
const EASE = (t) => t * t * (3 - 2 * t);
const clamp = (v) => Math.min(1, Math.max(0, v));

/** The rectangle around some others, made at least so wide and so high. */
export function around(rects, width = 0, height = 0) {
  const [x0, y0, x1, y1] = [0, 1, 2, 3].map((k) => Math[k < 2 ? "min" : "max"](...rects.map((r) => r[k]))), dx = Math.max(0, width - (x1 - x0)) / 2, dy = Math.max(0, height - (y1 - y0)) / 2;
  return [x0 - dx, y0 - dy, x1 + dx, y1 + dy];
}

/** Where a moment of world-words.js happens: a rectangle of the chip. */
export const placeOf = (places, { place }) => around((place.places ?? [place]).map((p) => places.resolve(p)));
/** The same with as much around it as one wants to see. */
export function viewRect(places, moment) {
  const rect = placeOf(places, moment), row = places.instruction(0);
  return { wire: () => around([rect], PAD_SEEN, PAD_SEEN * 0.6), ways: () => around([rect], 0, ROWS_SEEN * (row[3] - row[1])) }[moment.id]?.() ?? around([rect], ...THING_SEEN);
}

/** Time on the logarithmic clock from one cycle to another, with a stop at every moment in between.
 *  Returns { seconds, at(t), moment(t) }: the cycle after t seconds, and the latest moment, or null. */
export function clockThrough({ zero, from, to, moments }) {
  const log = (cycle) => Math.log(cycle - zero), all = log(to) - log(from), legs = [];
  let start = 0, cycle = from, latest = null;
  const run = (next, least) => { const seconds = Math.max(least, THROUGH * (log(next) - log(cycle)) / all); legs.push({ start, seconds, from: cycle, to: next, moment: latest }); start += seconds; cycle = next; };
  for (const moment of moments) {
    run(moment.cycle, legs.length ? 0 : HOMEWARD);
    latest = moment;
    legs.push({ start, seconds: HOLD, from: cycle, to: cycle, moment });
    start += HOLD;
  }
  run(to, legs.length ? 0 : HOMEWARD);
  const leg = (t) => legs.findLast((l) => t >= l.start) ?? legs[0];
  return {
    seconds: start,
    at(t) { const l = leg(t); return l.from === l.to ? l.to : zero + Math.round(Math.exp(log(l.from) + (log(l.to) - log(l.from)) * EASE(clamp((t - l.start) / l.seconds)))); },
    moment: (t) => leg(t).moment,
  };
}

/** The scenes that can be shown as soon as both worlds stand at the press. A scene is
 *  { id, seconds, view, flight, say, at(u) }
 *    view, flight   where the camera goes, as a function, or null to stay, and the seconds that it takes
 *    say            the words under the picture, or a function of u
 *    at(u)          the cycle to be shown at the part u of the scene, from 0 to 1 */
export function firstScenes({ change: { press }, places, camera, inspector, chip, until }, question, wire) {
  const { down } = press, last = until - 1, flipflops = ["k1", "k2"].map((name) => places.cellRect(inspector.driver[chip.netIndex.get(`${name}[${press.key}]`)]));
  return [
    { id: "question", seconds: 2.2, flight: 2, view: () => camera.viewOf(viewRect(places, wire), 0), say: question.short, at: () => down },
    { id: "wire", seconds: 1.5, flight: 0, view: null, say: wire.short, at: () => down },
    // The key passes from one to the other after the camera has come near.
    { id: "flipflops", seconds: 2.5, flight: 1.3, view: () => camera.viewOf(around(flipflops, FLIPFLOPS_SEEN, FLIPFLOPS_SEEN * 0.6), 0), say: "Then two flip-flops, one clock cycle after the other.", at: (u) => Math.min(last, down + (u < 0.4 ? 0 : u < 0.65 ? 1 : KEY_DELAY)) },
  ];
}

/** The rest: where the ways part, how the difference spreads, and what has become of it.
 *  known: { moments, look, end }, see worlds.js. */
export function laterScenes({ change: { press }, places, camera, home, until }, { moments, look, end }) {
  const by = Object.fromEntries(moments.map((m) => [m.id, m])), { ways } = by, zero = look ?? press.down, last = until - 1, scenes = [];
  // While time is logarithmic it passes through the tick in which the program looked at the key, then on to now.
  const from = (ways?.cycle ?? zero + 1) - zero, worked = Math.min(last - zero, TICK), spreads = ways && worked > from;
  if (ways) {
    const first = Math.max(zero, ways.cycle - STEPS), at = (u) => Math.min(last, first + Math.round(clamp((u - 0.3) / 0.25) * (ways.cycle - first)));
    scenes.push({ id: "ways", seconds: 2.9, flight: 1.3, view: () => camera.viewOf(viewRect(places, ways), 0.02), say: (u) => (at(u) < ways.cycle ? "The program looks at the keys." : ways.short), at });
  }
  if (spreads) {
    const clock = clockThrough({ zero, from: ways.cycle, to: zero + worked, moments: moments.filter(({ cycle }) => cycle > ways.cycle && cycle <= zero + worked) }), { seconds } = clock;
    scenes.push({ id: "spread", seconds, flight: 1.4, view: home, say: (u) => (clock.moment(u * seconds) ?? ways).short, at: (u) => clock.at(u * seconds) });
  }
  scenes.push({ id: "end", seconds: 3.7, flight: 1.4, view: spreads ? null : home, say: (u) => (u > 0.35 ? end.short : null), from: Math.min(until, zero + Math.max(1, worked)), at: null });
  return scenes;
}

/** Cycles for the last scene, evenly spaced on the logarithmic clock. Where they are more than a tick apart it is
 *  open at which place in the tick to look. It is a place at which the program works. */
export function reelOf({ zero, from, until }, workingAt, count = REEL) {
  const out = [];
  for (let k = 1; k <= count; k++) {
    const after = (from - zero) * ((until - zero) / (from - zero)) ** (k / count), cycle = Math.round(zero + after), working = cycle - ((cycle - workingAt) % TICK + TICK) % TICK;
    const chosen = k === count ? until : after - (from - zero) > TICK && working > from ? working : cycle;
    if (chosen > (out.at(-1) ?? from)) out.push(chosen);
  }
  return out;
}

export class Film {
  /** worlds: the lens. The first flight, to the pad, needs nothing from the worker. */
  constructor(worlds) {
    Object.assign(this, { worlds, scenes: [], complete: false, k: -1, t: 0, said: null, flight: 0, cycles: [], reel: [], wound: -1, ears: new AbortController() });
    worlds.growth.growing = true;
    // Whoever touches the chip wants to go his own way, and his touch counts already. A key only ends the film:
    // it would else be a key of the game, and the record would be cut off here.
    const { signal } = this.ears, stage = document.getElementById("stage");
    for (const type of ["pointerdown", "wheel"]) stage.addEventListener(type, () => worlds.leaveFilm(), { signal, passive: true });
    addEventListener("keydown", (event) => { if (["Tab", "Shift"].includes(event.key)) return; event.preventDefault(); event.stopPropagation(); worlds.leaveFilm(); }, { signal, capture: true });
  }
  stop() { this.ears.abort(); this.worlds.ui.showCaption(null); this.worlds.growth.growing = false; }
  /** More scenes are known. complete: these were the last ones. */
  add(scenes, complete = false) {
    this.scenes.push(...scenes);
    if (!complete) return;
    this.complete = true;
    const { look, change, moments, until } = this.worlds, { from } = this.scenes.at(-1), working = moments.find(({ id }) => id === "number") ?? moments.find(({ id }) => id === "ways");
    this.cycles = reelOf({ zero: look ?? change.press.down, from, until }, working?.cycle ?? from);
    this.fetch();
  }
  /** The states of the last scene, one after the other, while the earlier ones are shown. */
  async fetch() {
    const { worlds } = this, { split } = worlds;
    for (const cycle of this.cycles) {
      if (worlds.film !== this) return;
      this.reel.push(await split.both(cycle));
    }
  }

  frame(dt) {
    const { worlds, scenes } = this;
    this.t += dt;
    const isOver = this.k < 0 || (this.t >= scenes[this.k].seconds && (this.k < scenes.length - 1 || this.complete));
    if (isOver && this.k === scenes.length - 1) {
      if (this.complete && this.wound === this.cycles.length - 1) worlds.leaveFilm();
      return;
    }
    if (isOver) { this.k++; this.t = 0; this.enter(scenes[this.k]); }
    const scene = scenes[this.k], u = clamp(this.t / scene.seconds), said = typeof scene.say === "function" ? scene.say(u) : scene.say;
    if (said !== this.said) { worlds.ui.showCaption(said && said.replace(/`([^`]*)`/g, "\u201c$1\u201d")); this.said = said; }
    if (scene.at) worlds.runTo(scene.at(u)); else this.wind(u);
  }
  enter({ view, flight }) {
    if (!view) return;
    const mine = ++this.flight;                        // a flight that a later scene has ended is no interruption
    this.worlds.go(view, { seconds: flight }).then((arrived) => { if (!arrived && mine === this.flight && this.worlds.film === this) this.worlds.leaveFilm(); });
  }
  /** Shows the state of the reel that belongs to this part of the last scene. */
  wind(u) {
    const at = Math.min(this.reel.length - 1, Math.floor(u / REEL_SHARE * this.cycles.length));
    if (at <= this.wound) return;
    this.wound = at;
    this.worlds.put(this.reel[at]);
  }
}
