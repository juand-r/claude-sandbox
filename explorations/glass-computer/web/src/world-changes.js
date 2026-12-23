// The two kinds of change that make a second world: a key press, and a broken gate. Here is everything in which the
// lens (worlds.js) treats them differently. Both have
//
//   from                      the first cycle in which the worlds can differ
//   names, labels             what the worlds are called in a sentence, and beside a picture
//   clock                     words for the logarithmic strip, see growth.js
//   delay                     cycles that the change takes to the program, if it is awake
//   split(lens)               { engine, split }: the engine of world b, and the answers of the worker (past.js)
//   question(lens)            { what, if, short }
//   choices(lens)             { label, chosen, options: [[name, change], ...] }: what else could be changed
//   lookOf(firsts)            the cycle in which the logarithmic clock begins, or null: with the change
//   jumpsTo(firsts)           points of the curve in that cycle, if it does not grow from there on but jumps
//   moments(lens, found), end(lens, found)      see world-words.js and broken-words.js
//   isOpen(lens, isSame)      can the worker know more about it now, after more time has passed?
//   firstScenes(lens), laterScenes(lens)        of the opening, see world-film.js
import { KEY_DELAY } from "../../why/history.mjs";
import { BrokenEngine, forcedFiles } from "./broken-engine.js";
import { brokenEnd, brokenMoments, brokenQuestion, CHIPS } from "./broken-words.js";
import { startGates } from "./engine.js";
import { brokenScenes, firstScenes, laterScenes, questionScene } from "./world-film.js";
import { endOf, momentsOf, question, worldNames } from "./world-words.js";
import { KEY_NAMES } from "./words.js";

const MOMENTS = 4;                                     // of a press: the pad, the ways, a number, a pixel

/** One engine is enough for all changes of a kind. Another program may have been put into the machine since. */
const engines = {};
async function engineOf(kind, start, program) {
  const engine = await (engines[kind] ??= start());
  if (engine.program !== program) { engine.load(program); engine.program = program; }
  return engine;
}

/** Another key in place of a press, or none. */
export class OtherPress {
  constructor({ press, instead = null }) {
    const names = worldNames({ press, instead });
    Object.assign(this, { press, instead, from: press.down, delay: KEY_DELAY, names, labels: names, clock: { start: "press", wait: "sleeps", clock: "Time since the program looked at the key, logarithmic" } });
  }
  async split({ data, machine, past }) {
    const engine = await engineOf("sound", () => startGates(data), machine.program);
    return { engine, split: await past.split(this.press, this.instead) };
  }
  question({ past }) { return question(this, past.playerOf(this.press), past.now); }
  choices() {
    const { press, instead } = this;
    return { label: "In its place:", chosen: instead, options: [["nothing", null], ...KEY_NAMES.flatMap((name, key) => (key === press.key ? [] : [[name, key]]))].map(([name, key]) => ({ name, id: key, change: new OtherPress({ press, instead: key }) })) };
  }
  lookOf(firsts) { return firsts.read?.cycle ?? null; }
  jumpsTo() { return []; }
  moments({ machine: { program }, totals }, { firsts, variable, wires }) { return momentsOf({ program, change: this, wireCount: totals.wires }, { firsts, variable, wires }); }
  end({ totals }, found) { return endOf({ change: this, totals }, found); }
  isOpen({ moments, meet }, isSame) { return moments.length < MOMENTS || (isSame && meet === null); }
  firstScenes(lens) { return firstScenes(lens, this.question(lens).short, lens.moments[0]); }
  laterScenes(lens) { return laterScenes(lens, lens); }
}

/** A gate whose output is held at 0 or 1 from a cycle on. net: number of the output in build/netlist.json. cell: name of
 *  the gate. pin: name of the output, if the gate has more than one. */
export class BrokenGate {
  constructor({ net, value, cell, from, pin = null }) {
    Object.assign(this, { net, value, cell, from, pin, delay: 0, ...CHIPS, clock: { start: "break", wait: "no effect for", clock: "Time since the output was wrong for the first time, logarithmic" } });
  }
  async split({ machine, past }) {
    const files = await forcedFiles(), engine = await engineOf("broken", async () => new BrokenEngine(files, machine.program), machine.program);
    engine.hold(this.net, this.value);
    return { engine, split: await past.breakGate(this, files) };
  }
  question({ chip: { cells, cellIndex, unitById }, inspector, past }) {
    const c = cellIndex.get(this.cell), bit = cells.bit[c], where = `${unitById.get(cells.unit[c]).title}${bit >= 0 ? `, bit ${bit}` : ""}`;
    return brokenQuestion(this, { title: inspector.gate(c).title, where }, past.now, past.first);
  }
  choices() { return { label: "Its output stays at:", chosen: this.value, options: [0, 1].map((value) => ({ name: String(value), id: value, change: new BrokenGate({ ...this, value }) })) }; }
  lookOf({ wire: { cycle } }) { return cycle === null || cycle === this.from ? null : cycle; }
  jumpsTo({ wire: { cycle, wires } }) { return cycle === null ? [] : [{ cycle, wires, peak: wires, registers: 0, memory: 0, pixels: 0 }]; }
  moments({ machine: { program }, totals }, found) { return brokenMoments({ program, change: this, wireCount: totals.wires }, found); }
  end({ totals }, found) { return brokenEnd({ change: this, totals }, found); }
  isOpen({ firsts: { stop, clash, pixel } }) { return !clash && !(stop && pixel); }
  firstScenes(lens) { return [questionScene(lens, this.question(lens).short)]; }
  laterScenes(lens) { return brokenScenes(lens, lens); }
}
