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
import { causesOf, isEnd, linksOf, Search } from "./search.mjs";
import { EMPTY, Steps } from "./steps.mjs";
import { Words } from "./words.mjs";

export { checkStep } from "./check.mjs";
export { History, presses } from "./history.mjs";
export { screenOf } from "./moment.mjs";

const SLACK = 5;                                 // a way to a key press may cost so much more than the cheapest way to any end (search.mjs has the prices)
const MOST_IN_PAIRS = 6;                         // so many presses that are not needed alone are tried out in pairs
const MOST_FOR_DARK = 12;                        // so many are tried out if nothing has ever been painted
const LOCAL = 0.1;                               // price of every local variable that a value goes through on its way to the store

// What can be asked about the store of a pixel, and what is added to the price of a way
// that begins there: what is cheap is told first. If a pixel was wiped out, the moment says
// more than the place.
const PARTS = { column: 0, row: 0, place: 0, colour: 0.5, time: 1.7 };
const PARTS_OF_DARK = { column: 1, row: 1, place: 1, colour: 0.5, time: 0.7 };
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
      question: this.newWords().question(subject, now), answer: "", cycle, moment: moment.cycle, isInWork: this.isInWork,
      subject: isPixel ? { ...subject, colour: now } : { ...subject, value: now }, steps: [], branches: [], isNeeded: null, either: null, also: null,
    };
    return last.id === BEFORE || this.causes.isStart(last.id) ? this.neverChanged(story, last) : this.changed(story, last);
  }

  newWords() {
    return new Words(this.program, { cycle: this.cycle, colour: this.isPixel ? this.now : null, who: this.who });
  }

  /** The store that gave the target the value that it has before a cycle: { id, repeats }. */
  lastChange(cycle) {
    const { graph, target: { address, mask } } = this, last = graph.lastStoreTo(address, mask, cycle);
    return last === BEFORE ? { id: BEFORE, repeats: 0 } : graph.lastChange(address, mask, last);
  }

  changed(story, { id, repeats }) {
    const parts = this.partsOf(id), { way, isNeeded, either } = this.mainWay(Object.values(parts).flat());
    const main = linksOf(way)[0].part;
    story.steps = this.tell(id, way);
    story.steps[0].repeats = repeats;
    story.answer = this.newWords().answer(story.steps.at(-1), { isNeeded, either, value: this.now });
    Object.assign(story, { isNeeded, either });
    for (const [part, links] of Object.entries(parts)) {
      if (part === main || part === "time" || links.length === 0) continue;
      story.branches.push({ title: TITLES[part], part, steps: this.tell(id, new Search(this.causes, links).to(isEnd)) });
    }
    return story;
  }

  tell(store, way) {
    const steps = new Steps(this.history, this.causes).along(store, linksOf(way));
    if (this.isPixel) Object.assign(steps[0], { kind: "paint", place: { pixel: [this.subject.x, this.subject.y] } });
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
    const mask = causes.moved(target.mask, target.address, store);
    const open = graph.reads(instance, [{ id: store, place: true }]).map(use => ({ use, factor: use.factor, isColour: false, via: [] }));
    open.push(...graph.reads(instance, [{ id: store, mask }]).map(use => ({ use, factor: null, isColour: true, via: [] })));
    while (open.length > 0) {
      const { use, factor, isColour, via } = open.shift();
      const inner = this.behindLocal(use);
      if (inner) {
        for (const u of inner.uses) open.push({ use: u, factor: factor === null || u.factor === null ? null : Math.imul(factor, u.factor), isColour, via: [...via, inner.node] });
        continue;
      }
      const part = isColour ? "colour" : factor === null ? "place" : factor % LINE_BYTES === 0 ? "row" : Math.abs(factor) < LINE_BYTES ? "column" : "place";
      parts[part].push(...withPart(causes.behind(use).map(link => ({ ...link, cost: link.cost + LOCAL * via.length, via })), part));
    }
    for (const [part, links] of Object.entries(parts)) for (const link of links) link.cost += weights[part];
    return parts;
  }

  /** What a local variable was worked out from, or null if a use is about something else. */
  behindLocal({ role, from, symbol, mask }) {
    const { graph, causes, program } = this;
    if (role === "index" || from < 0 || symbol || causes.isStart(from)) return null;
    if (program.statements[graph.statement(from)]?.kind === "for") return null;
    const node = { kind: "write", id: from, mask }, uses = graph.reads(graph.instanceOf(from), [node]);
    return uses.length > 0 ? { node, uses } : null;
  }

  /** The way that is told first: { way, isNeeded, either }. It leads to the most recent press
   *  among those not too far away without which the target would be different now. isNeeded:
   *  false if there is none; then it is the cheapest way to any end. null if nothing could be
   *  tried out. either: a second press, if one of the two would have been enough. */
  mainWay(links) {
    const search = new Search(this.causes, links), cheapest = search.to(isEnd), most = cheapest.cost + SLACK;
    const isKey = ({ kind }) => kind === "key", pressOf = way => way.link.node.press;
    if (this.isInWork) return { way: search.to(isKey, most) ?? cheapest, isNeeded: null, either: null };
    const ways = search.all(isKey, most).sort((a, b) => pressOf(b).down - pressOf(a).down);
    const way = ways.find(way => this.isNeeded([pressOf(way)]));
    if (way) return { way, isNeeded: true, either: null };
    const pair = this.eitherOf(ways.slice(0, MOST_IN_PAIRS));
    return pair ? { way: pair[0], isNeeded: false, either: pressOf(pair[1]) } : { way: cheapest, isNeeded: false, either: null };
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
      this.tried.set(name, world !== null && this.target.look(world.machine) !== this.now);
    }
    return this.tried.get(name);
  }

  // ---- nothing to explain

  /** The target is as the program left it at its start. */
  neverChanged(story, { repeats }) {
    const words = this.newWords(), { now, subject } = this;
    story.steps = [{ ...EMPTY, kind: "program", cycle: FIRST_CYCLE, place: this.isPixel ? { pixel: [subject.x, subject.y] } : { variable: subject.name, index: subject.index }, repeats, text: words.untouched(subject, now, repeats), note: "" }];
    story.answer = words.answer(story.steps[0], { isNeeded: null, either: null, value: now });
    if (this.isInWork) return story;
    const press = this.causes.presses.filter(p => p.down < this.cycle).slice(-MOST_FOR_DARK).reverse().find(p => this.isNeeded([p]));
    if (press) story.also = this.without(press);
    return story;
  }

  /** { press, value, text }: a press to which no step of the story leads, but without which the
   *  target would have another value. */
  without(press) {
    const value = this.target.look(without(this.history, { press }, this.moment).machine);
    return { press, value, text: this.newWords().otherwise(press, value) };
  }
}

const withPart = (links, part) => links.map(link => ({ ...link, part }));
