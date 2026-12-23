// Why does this pixel look the way it does? (docs/WHY.md, sections 1 to 5)
//
//   const story = explainPixel(history, cycle, x, y);      or explainVariable(history, cycle, "score")
//   story.answer                                           "Because you pressed the left key 1.9 seconds ago."
//   story.steps                                            how it came to that, the latest step first
//   checkStep(history, story, story.steps[1])              the same run without this step
//
// A story is plain data, so it can be sent from a web worker to the page. README.md
// describes every field.
//
// How it is found. The first step is the store that last changed the pixel. From there
// graph.mjs knows exactly what each statement used and who had written it, and search.mjs
// finds the cheapest way back to a key press. Which key press? The most recent one without
// which the pixel would be different now. That is found out by running the machine again
// without it.

import { BEFORE } from "./graph.mjs";
import { FIRST_CYCLE } from "./history.mjs";
import { LINE_BYTES, momentOf, targetOf, without } from "./moment.mjs";
import { causesOf, COST, isCause, isEnd, linksOf, Search } from "./search.mjs";
import { EMPTY, painterOf, Steps, tickOf } from "./steps.mjs";
import { Words } from "./words.mjs";

export { checkStep } from "./check.mjs";
export { History, presses } from "./history.mjs";
export { screenOf } from "./moment.mjs";

const MOST_STEPS = 8;                            // a longer way to a key press is not told
const LIMIT = 24;                                // nor one that costs more than this (search.mjs has the prices)
const MOST_PRESSES = 24;                         // so many of the key presses before the store are tried out, and before the question
const OTHERS = 10;                               // a way to an earlier press may cost so much more than the cheapest way
const NEAR = 3;                                  // and to one of a pair so much more
const RATHER = 4;                                // a branch leads to a key press rather than to the clock, if that costs at most so much more
const MOST_IN_PAIRS = 6;                         // so many presses that are not needed alone are tried out in pairs
const LOCAL = 0.1;                               // price of every local variable that a value goes through on its way to the store
const MOMENTS = new Set(["tick", "pause", "start"]);     // roles of links that say when something was done, and nothing else

// What can be asked about the store of a pixel, and what is added to the price of a way
// that begins there: what is cheap is told first. If a pixel was wiped out, it matters more
// what made the program do so than why it had been painted there.
const PARTS = { column: 0, row: 0, place: 0, colour: 0.5, time: 1.7 };
const PARTS_OF_DARK = { column: 3, row: 3, place: 3, colour: 0.5, time: 0.7 };
const TITLES = {
  column: "Why in this column?", row: "Why in this row?", place: "Why in this place?", colour: "Why this colour?", time: "Why at that moment?",
  value: "Why this value?",
};

/** Why does pixel x, y have its colour in the state before a cycle? options: { who(press) },
 *  the name of the one who pressed a key, if it was not "you". */
export function explainPixel(history, cycle, x, y, options) {
  return new Explanation(history, cycle, { x, y }, options).story();
}

/** The same for a global variable, or with an index for an element of an array. */
export function explainVariable(history, cycle, name, index = null, options = undefined) {
  return new Explanation(history, cycle, { name, index }, options).story();
}

class Explanation {
  constructor(history, cycle, subject, { who = () => "you" } = {}) {
    Object.assign(this, { history, cycle, subject, who });
    this.causes = causesOf(history);
    this.graph = this.causes.graph;
    this.program = this.causes.program;
    this.target = targetOf(this.program, subject);
    this.isPixel = subject.name === undefined;
    this.now = this.target.look(history.stateAt(cycle));
    this.moment = momentOf(history, cycle);
    this.tried = new Map();                      // number of a press -> would the target be different without it?
  }

  story() {
    const { cycle, subject, now, isPixel, moment } = this, last = this.lastChange(cycle);
    // The program may be at work on this pixel just now. Then the moment to compare comes too late.
    this.isInWork = this.lastChange(moment.cycle).id !== last.id;
    const story = {
      question: this.newWords().question(), answer: "", cycle, moment: moment.cycle, isInWork: this.isInWork,
      subject: isPixel ? { ...subject, colour: now } : { ...subject, value: now }, steps: [], branches: [], isNeeded: null, either: null, also: null,
    };
    const repeats = this.graph.repeatsOf(last.id, this.target.address, this.target.mask, last.last);
    const told = last.id === BEFORE || this.causes.isStart(last.id) ? this.neverChanged(story, repeats) : this.changed(story, last.id, repeats);
    return this.isInWork ? told : { ...told, also: this.also(told) };
  }

  newWords() {
    return new Words(this.program, { cycle: this.cycle, subject: this.subject, value: this.now, who: this.who });
  }

  /** The store that gave the target the value that it has before a cycle, and the last one
   *  before that cycle, which may have written the same again: { id, last }. */
  lastChange(cycle) {
    const { graph, target: { address, mask } } = this, last = graph.lastStoreTo(address, mask, cycle);
    return { id: last === BEFORE ? BEFORE : graph.lastChange(address, mask, last), last };
  }

  changed(story, id, repeats) {
    const parts = this.partsOf(id), { way, isNeeded, either } = this.mainWay(id, Object.values(parts).flat()), links = linksOf(way);
    // A way that goes straight to a tick, or to what the program does once, is about the moment, whatever it began with.
    if (MOMENTS.has(links.at(-1).role) && this.stepsOf(id, links).length === 2) links[0] = { ...links[0], part: "time" };
    const main = links[0].part;
    story.steps = this.tell(id, repeats, links);
    story.answer = this.newWords().answer(story.steps.at(-1), { isNeeded, either });
    Object.assign(story, { isNeeded, either });
    const { branches } = story, branch = (part, links) => ({ title: TITLES[part], part, steps: this.sideSteps(id, repeats, withPart(links, part)) });
    for (const [part, links] of Object.entries(parts)) {
      // That something was done at this moment is a question of its own only if nothing else can be asked.
      if (part === main || links.length === 0 || (part === "time" && this.isPixel && branches.length > 0)) continue;
      const other = branch(part, links), above = branches.at(-1);
      if ((part === "place" && other.steps.at(-1).loop) || !hasNews(other.steps, story.steps)) continue;
      // One statement often says both the column and the row, as in paint(3, 4).
      if (part === "row" && above?.part === "column" && this.saidByOne(above.steps, other.steps)) branches.splice(-1, 1, branch("place", links));
      else branches.push(other);
    }
    return story;
  }

  /** Do two branches lead straight to numbers that stand in the same statement? */
  saidByOne(...branches) {
    const { graph } = this, instanceOf = ({ cycle }) => graph.instanceOf(graph.lastBefore(cycle + 1));
    const [a, b] = branches.map(steps => steps.length === 2 && steps[1].isConstant ? instanceOf(steps[1]) : null);
    return a !== null && a === b;
  }

  stepsOf(store, links) {
    return new Steps(this.history, this.causes).along(store, links);
  }

  /** The same with a sentence in every step. */
  tell(store, repeats, links) {
    const steps = this.stepsOf(store, links);
    Object.assign(steps[0], { repeats }, this.isPixel ? { kind: "paint", by: painterOf(this.graph, store), place: { pixel: [this.subject.x, this.subject.y] } } : {});
    return this.newWords().tell(steps);
  }

  // ---- which way

  /** The links from a store to what decided the column, the row and the colour of a pixel,
   *  or the value of a variable, and the moment.
   *
   *  A value often goes through a few local variables on its way to the store. These are
   *  gone through here, because on the way the unit changes: one more in `line` can be 256
   *  more in the address. */
  partsOf(store) {
    const { graph, causes, target } = this, instance = graph.instanceOf(store);
    const weights = this.isPixel && this.now === 0 ? PARTS_OF_DARK : PARTS;
    if (!this.isPixel) {
      const value = causes.uses(instance, [{ id: store, mask: causes.moved(target.mask, target.address, store) }]);
      return { value: withPart(value, "value"), time: withPart([causes.ran(instance)], "time") };
    }
    const parts = { column: [], row: [], place: [], colour: [], time: withPart([causes.ran(instance)], "time") };
    const mask = causes.moved(target.mask, target.address, store), isAround = this.testsAround(instance);
    const open = graph.reads(instance, [{ id: store, place: true }]).map(use => ({ use, factor: use.factor, isColour: false, extra: 0, isStarter: false, via: [] }));
    open.push(...graph.reads(instance, [{ id: store, mask }]).map(use => ({ use, factor: null, isColour: true, extra: 0, isStarter: false, via: [] })));
    while (open.length > 0) {
      const { use, factor, isColour, extra, isStarter, via } = open.shift(), local = this.localOf(use);
      if (use.role === "index") continue;        // What an element holds is the reason, and not which one it was.
      // Something was added to the picture. That the pixel had been dark before is no reason for its colour.
      if (isColour && use.address === graph.address(store) && (use.value & mask) === 0) continue;
      const part = isColour ? "colour" : directionOf(factor, use.value);
      const add = links => parts[part].push(...withPart(links.map(link => ({ ...link, cost: link.cost + extra, via })), part));
      if (local === null) {
        add(causes.behind(use));
        continue;
      }
      const uses = graph.reads(graph.instanceOf(local.id), [local]), isMove = uses.some(({ name }) => name !== null && name === use.name);
      const inner = { extra: extra + LOCAL, isStarter: isStarter || isMove, via: [...via, local] };
      for (const u of uses) open.push({ ...inner, use: u, factor: factor === null || u.factor === null ? null : Math.imul(factor, u.factor), isColour });
      // A number is no reason if a variable only began with it and then changed.
      if (uses.length === 0) add([{ role: "constant", cost: isStarter ? COST.table : COST.constant, use, node: { kind: "constant", id: local.id } }]);
      // Which value it got may also depend on tests. Those that let the store run are no news: they belong to the moment.
      add(causes.reasonsToRun(graph.instanceOf(local.id)).filter(({ role, node }) => role === "if" && !isAround(node.instance)));
    }
    for (const [part, links] of Object.entries(parts)) for (const link of links) link.cost += weights[part];
    return parts;
  }

  /** Tells of a test whether it decided that a statement ran. For a `for` loop around the
   *  statement every round counts, not only the last one. */
  testsAround(instance) {
    const { graph, program } = this, isFor = test => program.statements[graph.statement(test)].kind === "for";
    const nameOf = test => isFor(test) ? `${graph.statement(test)} in ${graph.callOf(test)}` : test;
    const names = new Set([...this.causes.testsAround(instance)].map(nameOf));
    return test => names.has(nameOf(test));
  }

  /** The node of the statement that gave a local variable its value in the same tick, or null
   *  if a use is about something else. */
  localOf(use) {
    const { graph, causes, program } = this, { from, symbol, reader } = use;
    if (from < 0 || symbol || causes.isStart(from) || program.statements[graph.statement(from)]?.kind === "for") return null;
    return tickOf(graph.cycle(from)) < tickOf(graph.cycle(reader)) ? null : { kind: "write", id: from, mask: causes.asked(use) };
  }

  /** The way that is told first: { way, isNeeded, either }. It leads to the most recent press
   *  without which the target would be different now. If none can be reached, it is the
   *  cheapest way to any end. isNeeded: is the press at its end needed? null if the end is no
   *  press, or if nothing could be tried out. either: a second press, if one of the two would
   *  have been enough. */
  mainWay(store, links) {
    const pressOf = way => way.link.node.press, changed = this.graph.cycle(store);
    const isShort = way => this.stepsOf(store, linksOf(way)).length <= MOST_STEPS;
    const search = new Search(this.causes, links), cheapest = search.to(isCause) ?? search.to(isEnd);
    if (this.isInWork) return { way: search.to(isKey, LIMIT) ?? cheapest, isNeeded: null, either: null };
    const earlier = this.causes.presses.filter(p => p.down < changed).slice(-MOST_PRESSES).reverse();
    const needed = earlier.find(press => this.isNeeded([press])), way = needed && search.to(node => isKey(node) && node.press === needed, LIMIT);
    if (way && isShort(way)) return { way, isNeeded: true, either: null };
    // Earlier ones, if the way is not much longer than it has to be.
    const ways = search.all(isKey, cheapest.cost + OTHERS).sort((a, b) => pressOf(b).down - pressOf(a).down);
    const other = ways.find(way => isShort(way) && this.isNeeded([pressOf(way)]));
    if (other) return { way: other, isNeeded: true, either: null };
    const pair = this.eitherOf(ways.filter(({ cost }) => cost <= cheapest.cost + NEAR).slice(0, MOST_IN_PAIRS));
    return pair ? { way: pair[0], isNeeded: false, either: pressOf(pair[1]) } : { way: cheapest, isNeeded: isKey(cheapest.link.node) ? false : null, either: null };
  }

  /** The steps of a branch: the way to the nearest end. That a pause was over, or that something is
   *  asked at every tick, says little. Then it is a key press, if that is not much further away. */
  sideSteps(store, repeats, links) {
    const search = new Search(this.causes, links), nearest = search.to(isEnd), steps = this.tell(store, repeats, linksOf(nearest)), [above, end] = steps.slice(-2);
    const saysLittle = end.isPause || (end.isTick && above.kind === "test"), press = saysLittle ? search.to(isKey, nearest.cost + RATHER) : null;
    return press ? this.tell(store, repeats, linksOf(press)) : steps;
  }

  /** Two ways to presses of which each alone would have been enough. */
  eitherOf(ways) {
    for (let j = 1; j < ways.length; j++) {
      for (let i = 0; i < j; i++) if (this.isNeeded([ways[i], ways[j]].map(way => way.link.node.press))) return [ways[i], ways[j]];
    }
    return null;
  }

  /** Would the target be different without these presses? */
  isNeeded(list) {
    const name = list.map(({ index }) => index).join();
    if (!this.tried.has(name)) {
      const world = without(this.history, list.map(press => ({ press })), this.moment);
      this.tried.set(name, world.failure === null && this.target.look(world.machine) !== this.now);
    }
    return this.tried.get(name);
  }

  // ---- what the story does not tell

  /** The target is as the program left it at its start. */
  neverChanged(story, repeats) {
    const words = this.newWords(), { x, y, name, index } = this.subject;
    const step = { ...EMPTY, kind: "program", cycle: FIRST_CYCLE, repeats, text: words.untouched(repeats), note: "", place: this.isPixel ? { pixel: [x, y] } : { variable: name, index } };
    return { ...story, steps: [step], answer: words.answer(step, { isNeeded: null, either: null }) };
  }

  /** The most recent press of all without which the target would be different, if it is not
   *  the one that the story tells about: { press, value, text }, or null. It may have come
   *  after the last change: without it something else would have been painted here. */
  also({ steps, isNeeded }) {
    const told = steps.at(-1).press ?? null, isTold = press => isNeeded === true && press.index === told.index;
    const press = this.causes.presses.filter(p => p.down < this.cycle).slice(-MOST_PRESSES).reverse().find(p => isTold(p) || this.isNeeded([p]));
    if (!press || isTold(press)) return null;
    const value = this.target.look(without(this.history, { press }, this.moment).machine);
    return { press, value, text: this.newWords().otherwise(press, value) };
  }
}

const withPart = (links, part) => links.map(link => ({ ...link, part }));
const isKey = ({ kind }) => kind === "key";

/** What a value says about where a store went. factor: how many bytes further it would have
 *  gone if the value had been one more; null if that is not the same for every value. A
 *  number that leads over many lines, as in screen[1290], says both. */
function directionOf(factor, value) {
  if (factor === null) return "place";
  if (factor % LINE_BYTES === 0) return "row";
  return Math.abs(factor * value) < LINE_BYTES ? "column" : "place";
}

/** Is there a step in a branch that is not in the main line? One tick is like another. */
function hasNews(branch, main) {
  const isSame = (x, y) => (x.isTick && y.isTick) || ["kind", "cycle", "pc", "isConstant"].every(field => x[field] === y[field]);
  return branch.slice(1).some(step => !main.slice(1).some(other => isSame(step, other)));
}
