// Two worlds on one chip: what happened, and what would have happened if one key press had not
// been made, or had been another key (docs/PAGE.md, section 5).
//
//   lenses.open("worlds", { press, instead });   press: an entry of past.presses. instead: the
//                                                number of another key, or null for no press
//
// World a is the machine of the page, world b a second engine that goes through the same clock
// cycles (twin.js). What differs has the ink of the world in which it is high. The strip at the
// foot is a logarithmic clock and a slider (growth.js), the words are in world-words.js, the
// opening is in world-film.js. A moment that lies further back comes from the worker (past.split).
import { KEY_DELAY } from "../../why/history.mjs";
import { startGates, TICK } from "./engine.js";
import { brief, Growth } from "./growth.js";
import { unlessCancelled } from "./past.js";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { amounts, Twin } from "./twin.js";
import { el } from "./ui.js";
import { Film, firstScenes, laterScenes, rectOf } from "./world-film.js";
import { decisive, endOf, momentsOf, question, worldNames } from "./world-words.js";
import { KEY_NAMES } from "./words.js";

const NAME = "worlds";
const LOOKS = 12;                                      // cycles of one picture whose differences are seen while time runs in the film
const MORE = 1.04;                                     // the curve gets a new point when so much more time has passed
const SHARPER = 3;                                     // the small screens are painted so much larger than shown, so that they stay crisp
// Colours of the small screens: what is the same in both worlds, what is lit only in this one, only in the other one.
const INK = [239, 231, 217], AMBER = [248, 181, 106], TEAL = [99, 211, 210], DARK = [13, 12, 16];
const LIT = [0, 0.34, 0.46, 0.78], LIT_ALONE = [0, 0.62, 0.78, 1], GHOST = 0.2;       // brightness by the value of the pixel

/** Text with `code` in it, as nodes. */
const rich = (text) => text.split("`").map((part, i) => (i % 2 ? el("code", { textContent: part }) : part));
const button = (text, onclick, className = "") => el("button", { type: "button", textContent: text, onclick, className });

export function installWorlds(page) {
  const lens = new TwoWorlds(page);
  page.lenses.add(NAME, lens);
  return { lens };                                     // not the lens itself: main.js calls frame() of what it gets here, also when another lens is open
}

class TwoWorlds {
  constructor(page) {
    const { data, chip, machine, past, travel, demo, camera, places, marks, lenses, ui, dive, home, calm } = page;
    Object.assign(this, { data, chip, machine, past, travel, demo, camera, places, marks, lenses, ui, dive, home, calm });
    Object.assign(this, { turn: 0, twin: null, split: null, film: null, ready: false, wanted: null, going: null });
    this.box = document.getElementById("growth") ?? document.body.appendChild(el("section", { id: "growth", hidden: true }));
    this.totals = { wires: machine.netWord.length, memory: 32 * machine.engine.ram.length, pixels: SCREEN_W * SCREEN_H };
    this.growth = new Growth(this.box, this.totals, { seek: (cycle) => this.seek(cycle), visit: (moment) => this.visit(moment) });
    ui.addPanel(NAME, "Two worlds", (body) => this.fill(body), false);
  }

  // ---- what lens.js calls

  open({ press, instead = null }) {
    this.box.hidden = false;
    this.marks.grey = 1;
    const withFilm = !this.calm.matches;
    if (withFilm) this.film = new Film(this); else this.ui.openPanel(NAME);
    return this.start({ press, instead }).catch(unlessCancelled);
  }

  close() {
    this.turn++;
    this.stopFilm();
    const { machine, marks, travel, ui } = this;
    Object.assign(this, { ready: false, wanted: null });
    this.box.hidden = true;
    marks.differ(null);
    marks.grey = 0;
    this.unhitch();
    travel.back();
    machine.byHand = false;
    this.split?.forget();
    this.split = null;
    if (ui.open === NAME) ui.closePanel();
  }

  /** Escape: first the film ends, then the lens. */
  escape() {
    if (!this.film) return false;
    this.leaveFilm();
    return true;
  }

  frame(dt) {
    if (!this.film && this.ui.open !== NAME) { this.lenses.close(); return; }          // somebody has closed the panel
    this.film?.frame(dt);
    if (!this.ready) return;
    this.hitch();
    const { twin, travel, past } = this;
    if (!twin.inStep) this.catchUp();
    if (travel.isNow && past.now !== this.until) this.goesOn();
    if (this.shown !== twin.cycle || twin.looks || this.changed) this.show();
  }

  // ---- a pair of worlds

  /** Everything about one change, from the worker. What is known already is shown meanwhile.
   *  at: the cycle to be shown in the end, if there is no film. */
  async start(change, at = null) {
    const turn = ++this.turn, isGone = () => turn !== this.turn, { press, instead } = change, { past, travel, machine } = this;
    this.split?.forget();
    Object.assign(this, { change, ready: false, split: null, moments: [], points: [], end: null, meet: null, look: null });
    this.fillWords();
    travel.to(press.down);                             // the present is kept, and time stands still
    machine.byHand = true;
    this.twin ??= new Twin(machine, await startGates(this.data), past);
    if (this.loaded !== machine.program) { this.twin.other.load(machine.program); this.loaded = machine.program; }
    const split = await past.split(press, instead);
    if (isGone()) return split.forget();
    this.split = split;
    this.until = past.now;
    const first = await split.both(press.down), { twin } = this, { down } = press;
    if (isGone()) return;
    twin.begin(change);
    this.put(first);
    const pads = [];                                   // the first cycles, in which the two flip-flops behind the pad take over the key
    for (let k = 0; k <= KEY_DELAY && down + k < this.until; k++) {
      const counts = twin.count();
      pads.push({ cycle: down + k, peak: counts.wires, ...counts });
      if (down + k + 1 < this.until) machine.run(1);
      machine.engine.settle(); twin.other.settle();
    }
    this.put(first);
    this.ready = true;
    this.points = pads;
    this.drawGrowth();
    const wires = pads[0].wires, wireCount = this.totals.wires, [wire] = momentsOf({ program: machine.program, change, wireCount }, { firsts: null, variable: null, wires });
    this.film?.add(firstScenes(this, question(change, past.playerOf(press), this.until), wire));

    const firsts = await split.firsts();
    if (isGone()) return;
    const variable = await this.variableOf(firsts, split), meet = await split.reunion();
    if (isGone()) return;
    const look = firsts.read?.cycle ?? null, curve = await split.curve(look ?? down), now = await split.both(this.until);
    if (isGone()) return;
    Object.assign(this, { firsts, look, meet, wires });
    this.points = [...pads.filter(({ cycle }) => cycle < (look ?? Infinity)), ...(look === null ? [] : [{ ...pads.at(-1), cycle: look }]), ...curve.filter(({ cycle }) => cycle > pads.at(-1).cycle)];
    this.moments = momentsOf({ program: machine.program, change, wireCount }, { firsts, variable, wires });
    this.setEnd(amounts(now.a, now.b));
    this.drawGrowth();
    this.fillWords();
    if (this.film) this.film.add(laterScenes(this, this), true); else await this.seek(at ?? this.until);
  }
  setEnd(counts) {
    const { change, firsts, meet, until, points, totals } = this;
    this.end = endOf({ change, totals }, { firsts, meet, until, counts, points });
  }
  drawGrowth() { this.growth.show({ down: this.change.press.down, look: this.look, until: this.until, points: this.points, moments: this.moments, meet: this.meet }); }

  /** The variable through which the press reaches the picture, see decisive() in world-words.js. */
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
    const { twin, machine, turn } = this, { cycle } = machine.engine;
    if (twin.canFollow) { twin.meet(); this.changed = true; return; }
    if (this.asked === cycle) return;
    this.asked = cycle;
    this.split.both(cycle).then(({ b }) => {
      if (this.asked === cycle) this.asked = null;
      if (turn !== this.turn || machine.engine.cycle !== cycle) return;
      twin.putOther(b);
      this.changed = true;
    }).catch(unlessCancelled);
  }

  /** Both worlds go on to a later cycle before the present, with a look at some of the cycles on the way. */
  runTo(cycle) {
    const { machine, twin, travel } = this, { recorded } = machine, stride = Math.max(1, Math.ceil((cycle - machine.engine.cycle) / LOOKS));
    machine.recorded = twin.along(travel);             // the keys of the record
    while (machine.engine.cycle < cycle && machine.run(Math.min(stride, cycle - machine.engine.cycle)));
    machine.recorded = recorded;
  }

  /** Both worlds go to a cycle. While the way to one moment is being worked out, only the latest wish counts. */
  seek(cycle) {
    if (!this.split) return Promise.resolve();
    if (this.film) this.leaveFilm();
    const { machine, travel, past } = this;
    this.wanted = Math.min(cycle, past.now);
    if (travel.isNow) travel.to(Math.min(this.wanted, past.now - 1));        // this keeps the present
    machine.paused = machine.byHand = true;
    return (this.going ??= this.go().finally(() => { this.going = null; }));
  }
  async go() {
    while (this.wanted !== null && this.split) {
      const { turn, wanted } = this;
      this.wanted = null;
      const both = await this.split.both(wanted);
      if (turn !== this.turn || !this.split) return;
      this.machine.byHand = true;
      this.put(both);
    }
  }

  // ---- time goes on in both worlds

  /** The machine has run on in the present, or the record has been cut because the visitor has played on from an
   *  earlier moment. */
  goesOn() {
    const { twin, past, points, change: { press } } = this, isCut = past.now < this.until;
    if (past.now <= press.down) { this.lenses.close(); return; }          // the press itself has gone
    this.until = past.now;
    if (isCut) { this.points = points.filter(({ cycle }) => cycle < past.now); this.moments = this.moments.filter(({ cycle }) => cycle < past.now); }
    const zero = this.look ?? press.down, last = this.points.at(-1);
    if (!isCut && past.now - zero < MORE * (last.cycle - zero)) return;
    const counts = twin.count(), peak = Math.max(counts.wires, twin.peak);
    this.points.push({ cycle: past.now, peak, ...counts });
    twin.peak = 0;
    this.setEnd(counts);
    this.drawGrowth();
    this.fillEnd();
  }

  // ---- what is shown

  /** The chip, the strip and the small screens show the cycle in which both worlds are. */
  show() {
    const { twin, growth, marks } = this;
    this.changed = false;
    this.shown = twin.cycle;
    twin.collect();
    marks.differ(twin.differ);
    const now = twin.count();
    growth.moveTo(twin.cycle);
    growth.tell({ ...now, wires: Math.max(now.wires, this.points.findLast(({ cycle }) => cycle <= twin.cycle)?.peak ?? 0) });
    this.paint();
  }

  /** Flies to one of the marks, at its moment. */
  async visit(moment) {
    const { camera, places } = this;
    if (this.film) this.leaveFilm();
    this.dive.end();
    camera.flyTo(camera.viewOf(rectOf(places, moment), 0.02));
    this.growth.current = moment.id;
    await this.seek(moment.cycle);
  }

  // ---- the opening

  /** The visitor goes his own way: both worlds stay where they are. */
  leaveFilm() {
    this.stopFilm();
    this.ui.openPanel(NAME);
  }
  /** It has come to its end, which is the present. */
  finishFilm() { this.leaveFilm(); }
  stopFilm() {
    if (!this.film) return;
    this.film.stop();
    this.film = null;
    this.changed = true;
  }

  // ---- the panel

  fill(body) {
    this.body = body;
    if (this.change) this.fillWords();
  }
  fillWords() {
    const { body, change, past, moments } = this, names = worldNames(change);
    this.growth.name(names);
    if (!body) return;
    const { press, instead } = change, words = question(change, past.playerOf(press), past.now);
    this.screens = names.map((name, k) => {
      const canvas = el("canvas", { width: SHARPER * SCREEN_W, height: SHARPER * SCREEN_H });
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", `The screen ${name}`);
      return { canvas, figure: el("figure", { className: "ab"[k] }, canvas, el("figcaption", { textContent: name })) };
    });
    const choice = (name, key) => { const b = button(name, () => this.start({ press, instead: key }, this.twin.cycle).catch(unlessCancelled)); b.setAttribute("aria-pressed", key === instead); return b; };
    const row = (m, i) => el("li", {}, el("button", { type: "button", onclick: () => this.visit(m) }, el("b", { textContent: i + 1 }), el("span", { textContent: m.title }), el("time", { textContent: this.growth.clock ? this.growth.say(m.cycle) : "" })), ...(m.code ? [el("pre", { textContent: m.code.text })] : []), el("p", {}, ...rich(m.text)));
    this.endBox = el("div", { className: "end" });
    body.replaceChildren(el("div", { className: "worlds" },
      el("p", { className: "what", textContent: words.what }), el("h3", { textContent: words.if }),
      el("div", { className: "instead", role: "group" }, el("span", { textContent: "In its place:" }), choice("nothing", null), ...KEY_NAMES.map((name, key) => (key === press.key ? null : choice(name, key))).filter(Boolean)),
      el("div", { className: "screens" }, ...this.screens.map(({ figure }) => figure)),
      el("ol", {}, ...moments.map(row)), this.endBox,
      el("div", { className: "on" }, button("Let both worlds run on", () => this.runOn()), button("Go on from here in the other world", () => this.adopt().catch(unlessCancelled)))));
    this.fillEnd();
    this.changed = true;
  }
  fillEnd() {
    if (this.endBox && this.end) this.endBox.replaceChildren(el("h4", { textContent: this.end.title }), el("p", {}, ...rich(this.end.text)));
  }

  /** The two small screens. What is the same is grey, what differs has the ink of the world in which it is lit. */
  paint() {
    const { twin, machine, screens } = this;
    if (!screens) return;
    const rams = [machine.engine.ram, twin.other.ram], inks = [AMBER, TEAL], small = (this.small ??= new OffscreenCanvas(SCREEN_W, SCREEN_H)).getContext("2d");
    const shade = (ink, s) => (0xFF000000 | ink.map((v, k) => Math.round(DARK[k] + (v - DARK[k]) * s)).reduce((all, v, k) => all | (v << (8 * k)), 0)) >>> 0;
    screens.forEach(({ canvas }, k) => {
      const image = small.createImageData(SCREEN_W, SCREEN_H), out = new Uint32Array(image.data.buffer), own = rams[k], other = rams[1 - k];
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

  /** From the moment that is shown up to the present, and then further. */
  runOn() {
    const { travel, machine } = this;
    if (travel.isNow) machine.paused = false; else travel.resume();
  }

  /** The other world becomes the run of the page. */
  async adopt() {
    const { split, machine, travel, past, demo, twin } = this;
    machine.paused = true;
    const state = await split.adopt(twin.cycle);
    demo.end();
    machine.show(state);
    travel.playOn();
    past.hand("you");
    this.split = null;
    this.lenses.close();
    machine.paused = false;
  }
}
