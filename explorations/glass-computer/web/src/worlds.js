// Two worlds on one chip: what happened, and what would have happened if one key press had not
// been made, or had been another key (docs/PAGE.md, section 5), or if one gate had been broken.
//
//   lenses.open("worlds", { press, instead });        press: an entry of past.presses. instead: the
//                                                     number of another key, or null for no press
//   lenses.open("worlds", { net, value, cell, from }) net number `net` of build/netlist.json, the output of the
//                                                     gate `cell`, stays at 0 or 1 from a cycle on
//
// World a is the machine of the page, world b a second engine that goes through the same clock
// cycles (twin.js). What differs has the ink of the world in which it is high. The strip at the
// foot is a logarithmic clock and a slider (growth.js), the opening is in world-film.js. In what
// the two kinds of change are different is said in world-changes.js. A moment that lies further
// back comes from the worker (past.split, past.breakGate).
import { FIRST_CYCLE } from "../../why/history.mjs";
import { amounts } from "./bits.js";
import { forcedFiles } from "./broken-engine.js";
import { loadTransistors, NO_NET } from "./data.js";
import { CLOCK, TICK, WaveEngine } from "./engine.js";
import { Growth } from "./growth.js";
import { unlessCancelled } from "./past.js";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { Twin } from "./twin.js";
import { TwinWaves } from "./twin-waves.js";
import { el } from "./ui.js";
import { BrokenGate, OtherPress } from "./world-changes.js";
import { around, Film, placeOf, viewRect } from "./world-film.js";
import { decisive } from "./world-words.js";

const NAME = "worlds", CHIPS = "chips";                // the lens, and its panel; and the panel about a broken chip
const LOOKS = 12;                                      // cycles of one picture whose differences are seen while time runs in the film
const MORE = 1.04;                                     // the curve gets a new point when so much more time has passed
const GATE_BY_GATE = 0.25;                             // clock cycles per second at which one can watch a difference spread
const KEYS_THAT_MOVE = { 1: -1, 2: 1 };                // the left and the right key of the game move the slider while time stands still
const SHARPER = 3;                                     // the small screens are painted so much larger than shown, so that they stay crisp
const HINDSIGHT = 10 * CLOCK;                          // so long ago a gate breaks if the page shows the present
const LOAD_AFTER = 2500;                               // milliseconds until the engine for broken gates is loaded
// Colours of the small screens: what is the same in both worlds, what is lit only in this one, only in the other one.
const INK = [239, 231, 217], AMBER = [248, 181, 106], TEAL = [99, 211, 210], DARK = [13, 12, 16];
const LIT = [0, 0.34, 0.46, 0.78], LIT_ALONE = [0, 0.62, 0.78, 1], GHOST = 0.2;       // brightness by the value of the pixel

/** Text with `code` in it, as nodes. */
const rich = (text) => text.split("`").map((part, i) => (i % 2 ? el("code", { textContent: part }) : part));
const button = (text, onclick, className = "") => el("button", { type: "button", textContent: text, onclick, className });

export function installWorlds(page) {
  const lens = new TwoWorlds(page);
  page.lenses.add(NAME, lens);
  page.taps.push((thing) => { lens.offer(thing); return false; });
  return { lens };                                     // not the lens itself: main.js calls frame() of what it gets here, also when another lens is open
}

class TwoWorlds {
  constructor(page) {
    const { data, chip, machine, past, travel, demo, camera, places, inspector, marks, lenses, ui, home, calm, pin } = page;
    Object.assign(this, { data, chip, machine, past, travel, demo, camera, places, inspector, marks, lenses, ui, home, calm, pin, go: page.show });
    Object.assign(this, { turn: 0, twin: null, twinWaves: null, split: null, film: null, ready: false, wanted: null, going: null, learning: false });
    this.box = document.getElementById("growth") ?? document.body.appendChild(el("section", { id: "growth", hidden: true }));
    this.totals = { wires: machine.netWord.length, memory: 32 * machine.engine.ram.length, pixels: SCREEN_W * SCREEN_H };
    this.growth = new Growth(this.box, this.totals, { seek: (cycle) => this.seek(cycle), visit: (moment) => this.visit(moment) });
    this.breakable = null;                             // see findBreakable
    setTimeout(() => this.findBreakable(), LOAD_AFTER);
    for (const [id, title] of [[NAME, "Two worlds"], [CHIPS, "Two chips"]]) ui.addPanel(id, title, (body) => this.fill(body), false);
  }

  /** The panel that belongs to the change. */
  get panel() { return this.change.press ? NAME : CHIPS; }

  // ---- what lens.js calls

  open(what) {
    const { machine, travel, calm } = this, change = what.press ? new OtherPress(what) : new BrokenGate(what), isKnown = !what.press && this.hasBroken;
    this.ran = !(travel.isNow ? machine : travel.present).paused;
    this.box.hidden = false;
    this.ui.settle();
    this.marks.grey = 1;
    this.marks.thread.on = (index) => this.visit(this.moments[index]);
    // Who breaks one gate after the other has seen the opening once and wants to know what happens.
    this.film = calm.matches || isKnown ? null : new Film(this);
    this.hasBroken ||= !what.press;
    this.change = change;
    if (!this.film) this.ui.openPanel(this.panel);
    return this.start(change).catch(unlessCancelled);
  }

  close() {
    this.turn++;
    this.stopFilm();
    const { machine, marks, travel, ui, ran } = this;
    Object.assign(this, { ready: false, wanted: null, learning: false });
    this.box.hidden = true;
    marks.differ(null);
    marks.thread(null);
    marks.thread.on = this.numbered = null;
    marks.grey = 0;
    this.unhitch();
    if (!travel.isNow) travel.back(); else if (ran) machine.paused = false;
    if (this.ownSpeed) this.setSpeed(null);
    this.split?.forget();
    this.split = null;
    if (ui.open === this.panel) ui.closePanel();
    ui.settle();
  }

  /** Escape: first the film ends, then the lens. */
  escape() {
    if (!this.film) return false;
    this.leaveFilm();
    return true;
  }

  /** The keys of the game. While time runs in the present they go to both worlds. While it stands still left and
   *  right move the slider. Any other key closes the lens, and the game goes on. */
  keys(bits) {
    const { machine, growth, travel, demo, past, ui } = this;
    if (machine.paused || !travel.isNow) {
      const by = KEYS_THAT_MOVE[bits];
      if (by && this.ready) growth.nudge(by * growth.step);
      return !!by;
    }
    if (demo.on) {
      if (!bits) return true;
      demo.end();
      past.hand("you");
      machine.hand.begin();
      ui.player("you");
    }
    machine.hand.hold(bits);
    return true;
  }

  frame(dt) {
    if (!this.film && this.ui.open !== this.panel) { this.lenses.close(); return; }          // somebody has closed the panel
    this.film?.frame(dt);
    if (!this.ready) return;
    const { twin, travel, past, firsts } = this;
    if (travel.isNow && firsts?.clash) { this.lenses.close(); return; }                // world b has ended before the present
    this.hitch();
    if (twin.isOver) { this.ends(); return; }
    if (!twin.inStep) this.catchUp();
    if (travel.isNow && past.now !== this.until) this.goesOn();
    if (this.playsWaves()) { this.showWave(); return; }
    if (this.shown !== twin.cycle || twin.looks || this.changed) this.show();
  }

  // ---- a pair of worlds

  /** Everything about one change, from the worker. What is known already is shown meanwhile.
   *  at: the cycle to be shown in the end, if there is no film; null: the present. */
  async start(change, at = null) {
    const turn = ++this.turn, isGone = () => turn !== this.turn, { past, travel, machine } = this, { from } = change;
    this.split?.forget();
    Object.assign(this, { change, ready: false, split: null, moments: [], points: [], end: null, meet: null, look: null, firsts: null, decided: null });
    this.fillWords();
    travel.leave();                                    // the present is kept, and time stands still
    if (from < past.now) travel.to(from);
    machine.byHand = !!this.film;
    const { engine, split } = await change.split(this);
    if (isGone()) return split.forget();
    Object.assign(this, { split, until: past.now });
    const first = await split.both(from);
    if (isGone()) return;
    const twin = this.twin ??= new Twin(machine, engine, past);
    twin.begin(change, engine);
    this.pads = this.firstCycles(first);
    this.put(first);
    this.points = this.pads;
    this.moments = this.momentsFor(null, null);
    this.ready = true;
    this.drawGrowth();
    this.film?.add(change.firstScenes(this));
    await this.learn();
    if (isGone()) return;
    this.fillWords();
    if (this.film) this.film.add(change.laterScenes(this), true); else await this.seek(at ?? this.until);
  }

  /** What differs in the first cycles, in which two flip-flops behind the pad take over the key one after the other. */
  firstCycles(first) {
    const { twin, machine, until, change: { from, delay } } = this, points = [];
    this.put(first);
    for (let k = 0; k <= delay; k++) {
      const counts = twin.count();
      points.push({ cycle: from + k, peak: counts.wires, ...counts });
      if (from + k + 1 >= until) break;
      machine.run(1);
      machine.engine.settle();
      twin.other.settle();
    }
    return points;
  }

  /** Asks the worker for the moments that have a name, for the curve and for the end. */
  async learn(withCurve = true) {
    const { split, turn, pads, twin, change, past: { now } } = this, isGone = () => turn !== this.turn || split !== this.split;
    const firsts = await split.firsts();
    if (isGone()) return;
    const until = Math.min(now, firsts.until ?? now), look = change.lookOf(firsts), last = pads.at(-1);          // a broken chip may have come to an end
    const variable = this.decided ?? await this.variableOf(firsts, split), meet = await split.reunion();
    if (isGone()) return;
    const curve = withCurve ? await split.curve(look ?? change.from) : null, both = await split.both(until);
    if (isGone()) return;
    Object.assign(this, { firsts, look, meet, decided: firsts.pixel ? variable : null });
    if (firsts.clash) this.until = until;
    if (curve) this.points = [...pads.filter(({ cycle }) => cycle < (look ?? Infinity)), ...(look > last.cycle ? [{ ...last, cycle: look }, ...change.jumpsTo(firsts)] : []), ...curve.filter(({ cycle }) => cycle > last.cycle)];
    this.moments = this.momentsFor(firsts, variable);
    this.setEnd({ ...amounts(both.a, both.b), wires: curve?.at(-1)?.wires }, until);
    this.drawGrowth();
    this.changed = true;
    twin.peak = 0;
  }
  momentsFor(firsts, variable) { return this.change.moments(this, { firsts, variable, wires: this.pads[0].wires }); }
  setEnd(counts, until) { this.end = this.change.end(this, { counts, firsts: this.firsts, meet: this.meet, until }); }
  drawGrowth() { const { change: { from, delay, clock }, look, until, points, moments, meet } = this; this.growth.show({ down: from, delay, words: clock, look, until, points, moments, meet }); }

  /** The variable through which the change reaches the picture, see decisive() in world-words.js. */
  async variableOf(firsts, split) {
    const { pixel, variables } = firsts, { past } = this;
    if (!pixel || variables.length < 2) return decisive(firsts);
    // A pixel that only world a has, when the program has finished with this tick.
    const rest = Math.min(this.until, pixel.cycle - (pixel.cycle - past.first) % TICK + TICK - 1), { screens: [a, b] } = await split.both(rest);
    const at = a.findIndex((value, i) => value && !b[i]);
    return decisive(firsts, at < 0 ? null : await past.story(rest, { x: at % SCREEN_W, y: Math.floor(at / SCREEN_W) }));
  }

  // ---- both engines

  /** Both worlds in the state before a cycle, from split.both(). */
  put(states) {
    this.twin.put(states);
    this.hitch();
    this.changed = true;
  }

  /** World b goes along whenever the machine runs. The machine asks `recorded` how far it may run (sim.js), and
   *  several parts of the page put something there: the autopilot, or the record when it is played again.
   *  So world b is hitched to whatever stands there. */
  hitch() {
    const { machine, twin } = this;
    if (!machine.recorded?.isTwin) machine.recorded = twin.along(machine.recorded);
  }
  unhitch() {
    const { machine, travel } = this, alone = (recorded) => (recorded?.isTwin ? recorded.inner : recorded);
    machine.recorded = alone(machine.recorded);
    if (!travel.isNow) travel.present.recorded = alone(travel.present.recorded);
  }

  /** World a has gone somewhere by itself: the record was played, or the time strip was moved. */
  catchUp() {
    const { twin, machine, turn, split } = this, { cycle, shown } = machine.engine;
    if (twin.canFollow) { twin.meet(); this.changed = true; return; }
    if (this.asked === cycle || !split) return;
    this.asked = cycle;
    split.both(shown).then(({ b }) => {
      if (this.asked === cycle) this.asked = null;
      if (turn !== this.turn || machine.engine.cycle !== cycle || machine.engine.shown !== shown) return;
      twin.putOther(b);
      this.changed = true;
    }).catch(unlessCancelled);
  }

  /** Both worlds go on to a later cycle before the present, and its instructions are on the wires then. If they go far,
   *  the picture shows what has differed on the way. When they have arrived it shows this cycle alone. */
  runTo(cycle) {
    const { machine, twin } = this, { engine } = machine, way = cycle - engine.cycle, stride = Math.max(1, Math.ceil(way / LOOKS));
    if (way <= 0 && !this.passing) return;
    while (engine.cycle < cycle && machine.run(Math.min(stride, cycle - engine.cycle)));
    engine.settle();
    twin.other.settle();
    this.passing = way > LOOKS;
    if (!this.passing) twin.forget();
    twin.look();
  }

  /** Both worlds go to a cycle. While the way to one moment is being worked out, only the latest wish counts. */
  seek(cycle) {
    if (!this.split) return Promise.resolve();
    if (this.film) this.leaveFilm();
    this.travel.leave();                               // keeps the present, and stands
    this.wanted = Math.min(cycle, this.until);
    return (this.going ??= this.fetch().finally(() => { this.going = null; }));
  }
  async fetch() {
    while (this.wanted !== null && this.split) {
      const { turn, wanted } = this;
      this.wanted = null;
      const both = await this.split.both(wanted);
      if (turn !== this.turn || !this.split) return;
      if (this.travel.isNow) this.travel.leave();
      this.put(both);
    }
  }

  // ---- time goes on in both worlds

  /** The machine has run on in the present, or the record has been cut because the visitor has played on from an
   *  earlier moment. */
  goesOn() {
    const { twin, past, change, until } = this, { now } = past, zero = this.look ?? change.from;
    if (now <= change.from) { this.lenses.close(); return; }               // the press itself has gone
    this.until = now;
    if (now < until) { this.renew(); return; }
    if (now - zero < MORE * (this.points.at(-1).cycle - zero)) return;
    const counts = twin.count(), isSame = !(counts.wires + counts.registers + counts.memory);
    this.points.push({ cycle: now, peak: Math.max(counts.wires, twin.peak), ...counts });
    twin.peak = 0;
    this.drawGrowth();
    if (change.press) { this.setEnd(counts, now); this.fillEnd(); }        // about a broken chip only the worker knows enough
    // Something may have happened now that had not yet happened when the worker was asked.
    if (this.learning || !change.isOpen(this, isSame)) return;
    this.learnMore();
  }
  async learnMore() {
    const { turn, moments: { length } } = this;
    this.learning = true;
    try { await this.learn(false); } finally { this.learning = false; }
    if (turn === this.turn) if (this.moments.length === length) this.fillEnd(); else this.fillWords();
  }
  /** The worker forgets what the record was before it was cut, so it gets the same question again. */
  async renew() {
    const { change, turn } = this;
    this.split?.forget();
    this.split = this.decided = null;
    const { split } = await change.split(this);
    if (turn !== this.turn) return split.forget();
    this.split = split;
    await this.learn();
    this.fillWords();
  }
  /** The gates of the broken chip do something that this simulation cannot follow, and world b ends. */
  async ends() {
    this.machine.paused = true;
    if (this.learning) return;
    await this.learnMore();
    await this.seek(this.until);
  }

  // ---- what is shown

  /** The chip, the strip and the small screens show the cycle in which both worlds are. */
  show() {
    const { twin, growth, marks, points, moments, panelRows = [] } = this, { cycle } = twin;
    this.changed = false;
    this.shown = cycle;
    twin.collect();
    marks.differ(twin.differ);
    const now = twin.count(), seen = moments.filter((m) => m.cycle <= cycle), current = seen.find((m) => m.cycle === cycle)?.id ?? null;
    this.number(seen, current);
    growth.moveTo(cycle);
    growth.current = current;
    for (const { id, row } of panelRows) row.toggleAttribute("aria-current", id === current);
    growth.tell({ ...now, wires: Math.max(now.wires, points.findLast((p) => p.cycle <= cycle)?.peak ?? 0) });
    this.paint();
  }

  /** The numbers of the strip stand on the chip too, at the left edge of the place where it happened. At the left
   *  of the rows of the program stand its lines, so there the number is at the right. */
  number(seen, current) {
    const key = [...seen.map(({ id, cycle }) => `${id} ${cycle}`), current].join();
    if (key === this.numbered) return;
    this.numbered = key;
    const at = (moment) => { const [x0, y0, x1, y1] = placeOf(this.places, moment), x = moment.id === "ways" ? x1 : x0, y = (y0 + y1) / 2; return { place: { rect: [x, y, x, y] } }; };
    this.marks.thread(seen.map(at), current && seen.findIndex(({ id }) => id === current), { joined: false });
  }

  /** In slow motion: is a clock cycle being played, by two engines T? The second one is loaded when it is needed. */
  playsWaves() {
    const { machine, twin, twinWaves } = this;
    if (!machine.slow || !twin.hasWaves) return false;
    if (twinWaves) return twin.inStep && twinWaves.frame();
    this.secondEngine();
    return false;
  }
  secondEngine() {
    return (this.loadingWaves ??= loadTransistors().then((files) => WaveEngine.start(files, this.chip)).then((waves) => { this.twinWaves = new TwinWaves(this.twin, waves); }));
  }
  showWave() {
    const { twin, twinWaves, marks, growth } = this;
    twinWaves.collect();
    marks.differ(twin.differ);
    if (this.shown !== twin.cycle) { this.show(); twinWaves.collect(); marks.differ(twin.differ); }
    growth.tell({ ...twin.count(), wires: twinWaves.wires });
    this.changed = true;                               // when the wave is over, the end of the cycle is to be shown
  }

  /** Flies to one of the marks, at its moment. */
  async visit(moment) {
    const { camera, places } = this;
    if (this.film) this.leaveFilm();
    this.go(() => camera.viewOf(viewRect(places, moment), 0.02));
    await this.seek(moment.cycle);
  }

  /** Plays the clock cycles from a moment on in slow motion, with the processor and the program in view. */
  async gateByGate(moment) {
    const { camera, places, machine } = this;
    this.go(() => camera.viewOf(around([places.processor, placeOf(places, moment)]), 0.02));
    await Promise.all([this.secondEngine(), this.seek(moment.cycle - 1)]);
    this.setSpeed(GATE_BY_GATE);
    machine.paused = false;
  }
  /** The speed is the visitor's. If this lens has set it, it gives it back. */
  setSpeed(rate) { this.ownSpeed = rate !== null; this.ui.actions.speed(rate); }

  // ---- the opening

  /** The film ends here, because it is over or because the visitor goes his own way. Both worlds stay where they are. */
  leaveFilm() {
    this.stopFilm();
    this.ui.openPanel(this.panel);
  }
  stopFilm() {
    if (!this.film) return;
    this.film.stop();
    this.film = null;
    this.machine.byHand = false;
    this.changed = true;
  }
  /** The film once more. */
  async again() {
    const { split, change } = this, first = await split.both(change.from);
    if (split !== this.split) return;
    this.travel.leave();
    this.film = new Film(this);
    this.ui.closePanel();
    this.machine.byHand = true;
    this.put(first);
    this.film.add([...change.firstScenes(this), ...change.laterScenes(this)], true);
  }

  // ---- the panel

  fill(body) {
    this.body = body;
    if (this.change) this.fillWords();
  }
  fillWords() {
    const { body, change, moments, growth } = this, { names, labels } = change;
    growth.name(labels);
    if (!body) return;
    const words = change.question(this), { label, chosen, options } = change.choices(), isBroken = !change.press;
    this.screens = labels.map((text, k) => {
      const canvas = el("canvas", { width: SHARPER * SCREEN_W, height: SHARPER * SCREEN_H });
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", `The screen ${names[k]}`);
      return { canvas, figure: el("figure", { className: "ab"[k] }, canvas, el("figcaption", { textContent: text })) };
    });
    const choices = options.map(({ name, id, change: other }) => { const b = button(name, () => this.start(other, this.travel.isNow ? null : this.twin.cycle).catch(unlessCancelled)); b.setAttribute("aria-pressed", id === chosen); return b; });
    this.panelRows = moments.map((m, i) => ({ id: m.id, row: el("li", {},
      el("button", { type: "button", className: "moment", onclick: () => this.visit(m) }, el("b", { textContent: i + 1 }), el("span", { textContent: m.title }), el("time", { textContent: growth.say(m.cycle) })),
      ...(m.code ? [el("pre", { textContent: m.code.text })] : []), el("p", {}, ...rich(m.text)),
      ...(m.id === "ways" && !isBroken ? [button("Watch it spread from gate to gate", () => this.gateByGate(m), "more")] : [])) }));
    this.endBox = el("div", { className: isBroken ? "end first" : "end" });
    const screens = el("div", { className: "screens" }, ...this.screens.map(({ figure }) => figure), ...(isBroken
      ? [this.firsts?.clash ? "" : button("Let both chips run on", () => this.runOn()), button("Break another gate", () => this.breakAnother())]
      : [button("Let both worlds run on", () => this.runOn()), button("Go on in this world", () => this.adopt().catch(unlessCancelled))]));
    const rows = el("ol", {}, ...this.panelRows.map(({ row }) => row));
    body.replaceChildren(el("div", { className: "worlds" },
      el("p", { className: "what", textContent: words.what }), el("h3", { textContent: words.if }),
      el("div", { className: "instead", role: "group" }, el("span", { textContent: label }), ...choices),
      ...(isBroken ? [this.endBox, screens, rows] : [screens, rows, this.endBox]),
      button("Show how it began once more", () => this.again().catch(unlessCancelled), "more")));
    this.fillEnd();
    this.changed = true;
  }
  fillEnd() {
    const { endBox, end, change } = this;
    if (end) endBox?.replaceChildren(el("h4", { textContent: end.title }), el("p", {}, ...rich(end.text))); else if (!change.press) endBox?.replaceChildren(el("p", { textContent: "The game since then runs again on the broken chip. This can take a few seconds." }));
  }

  /** The two small screens. What is the same is grey, what differs has the ink of the world in which it is lit. */
  paint() {
    const { twin, screens } = this;
    if (!screens || this.ui.open !== this.panel) return;
    const inks = [AMBER, TEAL], { memories } = twin, small = (this.small ??= new OffscreenCanvas(SCREEN_W, SCREEN_H)).getContext("2d");
    const shade = (ink, s) => (0xFF000000 | ink.map((v, k) => Math.round(DARK[k] + (v - DARK[k]) * s)).reduce((all, v, k) => all | (v << (8 * k)), 0)) >>> 0;
    screens.forEach(({ canvas }, k) => {
      const image = small.createImageData(SCREEN_W, SCREEN_H), out = new Uint32Array(image.data.buffer), own = memories[k], other = memories[1 - k];
      const same = LIT.map((s) => shade(INK, s)), alone = LIT_ALONE.map((s) => shade(inks[k], s)), ghost = shade(inks[1 - k], GHOST);
      for (let i = 0; i < out.length; i++) {
        const at = 2 * (i & 15), v = (own[i >> 4] >>> at) & 3, w = (other[i >> 4] >>> at) & 3;
        out[i] = v === w ? same[v] : v ? alone[v] : ghost;
      }
      small.putImageData(image, 0, 0);
      const pen = canvas.getContext("2d");
      pen.imageSmoothingEnabled = false;
      pen.drawImage(this.small, 0, 0, canvas.width, canvas.height);
    });
  }

  // ---- how it can go on

  /** Time runs in both worlds, from the moment that is shown up to the present and then further. */
  runOn() {
    if (this.ownSpeed) this.setSpeed(null);
    this.go(this.home);                                // from close by, time runs slowly
    this.machine.paused = false;
  }

  /** The other world becomes the run of the page. Who had the keys keeps them. */
  async adopt() {
    const { split, machine, travel, demo, twin } = this;
    machine.paused = true;
    const { cycle } = twin.other, state = await split.adopt(cycle);
    if (split !== this.split) return;
    if (!travel.isNow) travel.playOn();
    this.unhitch();
    machine.show(state);
    if (demo.on) demo.goOn();
    this.split = null;
    this.ran = true;
    this.lenses.close();
  }

  // ---- a gate to break

  /** Which outputs of gates can the engine for broken chips hold? By number of the net and by name of the gate:
   *  { net, cell, pin }, where pin is null if the gate has only one output; or null if it cannot be held. */
  async findBreakable() {
    const { table: { force } } = await forcedFiles(), { chip: { cells, cellTypes, nets }, data: { netlist } } = this, number = new Map(netlist.nets.map((name, n) => [name, n])), byNet = new Map(), byCell = new Map();
    for (let c = 0; c < cells.count; c++) {
      const { inputs, outputs } = cellTypes[cells.types[cells.type[c]]];
      outputs.forEach((pin, k) => {
        const own = cells.pins[c][inputs.length + k], net = own === NO_NET ? undefined : number.get(nets[own]), cell = cells.names[c];
        if (net === undefined) return;
        const fault = force[net] ? { net, cell, pin: outputs.length > 1 ? pin : null } : null;
        byNet.set(own, fault);
        if (!byCell.has(cell)) byCell.set(cell, fault);
      });
    }
    this.breakable = { byNet, byCell };
  }
  /** Adds to the card of a gate, or of the wire at its output, what one can do to it. */
  offer(thing) {
    if (!thing || !this.breakable) return;
    const { byNet, byCell } = this.breakable, isWire = thing.key.startsWith("net "), fault = isWire ? byNet.get(Number(thing.key.slice(4))) : byCell.get(thing.place?.cell);
    if (fault === undefined) return;
    if (fault === null) { thing.text += " It moves with the clock signal, so the page cannot hold it still."; return; }
    const hold = (value) => () => { const from = this.momentOfBreak; this.pin(null); this.lenses.open(NAME, { ...fault, value, from }); };
    thing.actions.push([`Hold ${isWire ? "it" : "its output"} at 0`, hold(0)], ["at 1", hold(1)]);
  }
  /** One gate after the other breaks at the same moment. The first one breaks at the moment that is shown, if it is an
   *  earlier one, else some seconds ago, when the program woke up. */
  get momentOfBreak() {
    const { lenses, travel, past, change } = this;
    if (lenses.current === NAME && !change.press) return change.from;
    if (!travel.isNow) return Math.min(travel.cycle, past.now);
    const long = Math.max(0, past.now - HINDSIGHT - FIRST_CYCLE);
    return FIRST_CYCLE + long - long % TICK;
  }
  breakAnother() {
    const { breakable: { byNet }, change: { from }, camera, places } = this, faults = [...byNet.values()].filter(Boolean), fault = faults[Math.floor(Math.random() * faults.length)];
    this.go(() => camera.viewOf(viewRect(places, { id: "gate", place: { cell: fault.cell } }), 0));
    this.start(new BrokenGate({ ...fault, value: Math.random() < 0.5 ? 0 : 1, from })).catch(unlessCancelled);
  }
}
