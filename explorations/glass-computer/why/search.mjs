// From what a statement did back to its causes, and the cheapest way through them to a key
// press, the clock or the program itself (docs/WHY.md, section 4).
//
//   const search = new Search(causesOf(history), links);      links: where to begin
//   const way = search.to(node => node.kind === "key");       { cost, link, before } or null
//   linksOf(way);                                             the same as a list of links
//
// A link says: this happened because of `node`. Every link is a real dependence of the run
// (graph.mjs). The costs only decide what is told first.
//
// A node is a question about one executed statement, or an end:
//   { kind: "write", id, mask }  why has what instruction `id` wrote this value, in the bits of
//                                mask?
//   { kind: "test", instance }   why did this test come out the way it did?
//   { kind: "run", instance }    why did this statement run?
//   { kind: "key", press, id }   an end: somebody pressed a key; id is the instruction that read it
//   { kind: "clock", id }        an end: the program read the time, or a tick came
//   { kind: "program", id }      an end: something that the program does once, at its start
//   { kind: "loop", id }         an end: a for loop had come to this number
//   { kind: "table", id }        an end: a number in a table
//   { kind: "constant", id }     an end: a number that stands in a statement

import { BITS_OF, FROM_KEYS, FROM_TABLE, FROM_TIME, graphOf } from "./graph.mjs";
import { CYCLES_PER_SECOND, KEY_DELAY, KEY_NAMES, presses } from "./history.mjs";
import { NO_STATEMENT } from "./program.mjs";

export const COST = {
  use: 1,                        // a value that helped to work out a value or a place, or that a test looked at
  index: 6,                      // a value that only said which element of an array was read: what it holds says more
  pass: 0.2,                     // an argument, a result of a function, a copy
  again: 0.01,                   // the same statement had moved the same variable once before, as in x += 1. All of them are told as one step
  second: 0.1,                   // more for every second between a deed and its cause
  loop: 15,                      // loop counters, and tests of for loops
  counter: 14,                   // to end with a loop counter: the program goes through all of its values
  unsure: 1,                     // more, if something else would have made up for the value
  absent: 4,                     // more for a test that looked at something that had not happened: a key that was not down, a variable that nothing had changed
  why: 0.3,                      // from what a statement did to why it ran at all
  whyAsked: 2,                   // the same for a test, and for the answer of a function: what they looked at says more
  call: 0.2,                     // it ran because this call was made
  test: 1.5,                     // it ran because this test came out as it did
  outer: 0.3,                    // more for every test further out
  tick: 3,                       // it runs in every tick
  after: 1,                      // it had to wait until a loop before it came to its end
  table: 14,                     // to end with constant data
  constant: 2,                   // to end with a number that stands in the statement, as in paint(3, WHITE)
  start: 1,                      // the program does it once, at its start
  begin: 8,                      // a variable still has the value that it began with
};

const known = new WeakMap();

/** The causes in a history. What has been worked out is kept until the history goes on. */
export function causesOf(history) {
  let causes = known.get(history);
  if (causes?.until !== history.cycle) known.set(history, causes = new Causes(history));
  return causes;
}

/** Two nodes that ask the same have the same name. */
export function nameOf({ kind, id, mask, instance, press }) {
  switch (kind) {
    case "write": return `write ${id} ${mask}`;
    case "key": return `key ${press.index}`;
    case "test": case "run": return `${kind} ${instance}`;
    default: return `${kind} ${id}`;
  }
}

/** Did something happen there? */
export const isCause = ({ kind }) => kind === "key" || kind === "clock" || kind === "program";
/** Every end: a cause, or something that is always the same. */
export const isEnd = node => isCause(node) || node.kind === "loop" || node.kind === "table" || node.kind === "constant";

class Causes {
  constructor(history) {
    this.history = history;
    this.until = history.cycle;
    this.graph = graphOf(history);
    this.program = this.graph.program;
    this.presses = presses(history);
    this.links = new Map();                      // name of a node -> its links
    this.ticks = new Map();                      // see doneBefore()
  }

  /** The causes of a node: [{ role, cost, node, use }]. use: what graph.reads says, for a
   *  value. role: "value", "place", "index" or "test" for a value that was used, "ran" for
   *  the way from a deed to the question why the statement ran at all, "if" for a test and
   *  "call" for a call that let it run, "after" for a loop that it had to wait for, "tick",
   *  "pause" and "start" for the last question of all, "begin" for a value that a variable
   *  had from the start. */
  of(node) {
    const name = nameOf(node);
    if (!this.links.has(name)) this.links.set(name, this.find(node));
    return this.links.get(name);
  }

  find(node) {
    const { graph, program } = this;
    switch (node.kind) {
      case "write": {
        if (this.isStart(node.id)) return [{ role: "begin", cost: COST.begin, node: { kind: "program", id: node.id } }];
        const instance = graph.instanceOf(node.id);
        return [...this.uses(instance, [node]), this.ran(instance)];
      }
      case "test": return [...this.uses(node.instance, graph.tests(node.instance)), { ...this.ran(node.instance), cost: COST.whyAsked }];
      case "run": return this.reasonsToRun(node.instance);
      default: throw new Error(`a ${node.kind} has no causes`);
    }
  }

  ran(instance) {
    return { role: "ran", cost: COST.why, node: { kind: "run", instance } };
  }

  /** Does an instruction belong to what the program does before main: clearing the memory,
   *  start values of variables? */
  isStart(id) {
    return this.program.inStart(this.graph.at(id));
  }

  /** One link for everything from outside that a statement used. roots: see graph.reads. */
  uses(instance, roots) {
    const statement = this.graph.statement(instance);
    return this.graph.reads(instance, roots).flatMap(use => this.behind(use, statement));
  }

  /** The bits of a value that a story asks for: all of them, unless the program itself had
   *  picked some out. Else it would say that a 5 is there because of what made it odd. */
  asked({ mask, isPart, symbol }) {
    return isPart || mask === 0 ? mask : symbol ? BITS_OF[symbol.elem] : BITS_OF[4];
  }

  /** The links from a value that was read to where it came from. */
  behind(read, statement = NO_STATEMENT) {
    const mask = this.asked(read), use = { ...read, mask }, { graph } = this, { role, reader, from, sure, symbol, address } = use;
    if (mask === 0) return [];
    const isUnset = use.isPart && (use.value & mask) === 0, extra = (sure === 0 ? COST.unsure : 0) + (isUnset ? COST.absent : 0);
    const weight = role === "index" ? COST.index : COST.use, now = graph.cycle(reader);
    if (from === FROM_KEYS) return this.pressesIn(use).map(press => ({ role, cost: weight + extra, use, node: { kind: "key", press, id: reader } }));
    if (from === FROM_TIME) return [{ role, cost: weight + extra, use, node: { kind: "clock", id: reader } }];
    if (from === FROM_TABLE) return [{ role, cost: COST.table, use, node: { kind: "table", id: reader } }];
    if (from < 0) return [];                     // the random bits of the power-up: nobody's deed
    const id = symbol ? graph.lastChange(address, mask, from) : from;
    if (id < 0) return [];
    const node = { kind: "write", id, mask: symbol ? this.moved(mask, address, id) : mask };
    const isUntouched = role === "test" && !isUnset && this.isStart(id);
    const cost = weight * this.costOf(id, statement, use.factor) + extra + (isUntouched ? COST.absent : 0) + COST.second * (now - graph.cycle(id)) / CYCLES_PER_SECOND;
    const links = [{ role, cost, use, node }];
    if (this.program.statements[graph.statement(id)]?.kind === "for") links.push({ role, cost: COST.counter, use, node: { kind: "loop", id } });
    return links;
  }

  /** The bits of what a store stored, if `mask` are those of the bytes from `address` on. */
  moved(mask, address, store) {
    const by = address - this.graph.address(store);
    return by >= 0 ? mask << 8 * by : mask >>> -8 * by;
  }

  /** How far is it from a statement to the instruction that wrote a value for it? */
  costOf(writer, statement, factor) {
    const s = this.graph.statement(writer);
    if (s === NO_STATEMENT) return COST.use;
    if (s === statement && factor === 1 && this.program.statements[s].kind !== "for") return COST.again;
    if (this.isPassing(writer)) return COST.pass;
    return this.program.statements[s].kind === "for" ? COST.loop : COST.use;
  }

  /** Does an instruction only hand a value on: an argument, a result of a function, a copy
   *  from one variable to another? */
  isPassing(id) {
    const s = this.program.statements[this.graph.statement(id)];
    if (s === undefined) return false;
    if (s.kind === "assign") return this.program.copied(s.id) !== null;
    return s.kind !== "store" && s.kind !== "for" && s.kind !== "init";
  }

  /** The key presses that a program saw when it read KEYS: those of the keys that were down
   *  among the bits that matter. */
  pressesIn({ reader, mask, value }) {
    const cycle = this.graph.cycle(reader) - KEY_DELAY;
    return KEY_NAMES.flatMap((_, key) => {
      if ((mask & value) >>> key & 1) {
        const press = this.presses.findLast(p => p.key === key && p.down <= cycle);
        if (press && cycle < press.up) return [press];
      }
      return [];
    });
  }

  /** Why a statement ran: the tests that let it, the call of its function, and what the
   *  program had waited for. If nothing of that applies, it is something that the program
   *  does once. */
  reasonsToRun(instance) {
    const { graph, program } = this, links = [], statement = graph.statement(instance), kindOf = s => program.statements[s].kind;
    const tests = [...new Set(graph.openBranches(instance).map(branch => graph.instanceOf(branch)))].filter(test => test !== instance);
    for (const test of tests) {
      const cost = kindOf(graph.statement(test)) === "for" ? COST.loop : COST.test;
      links.push({ role: "if", cost: cost + COST.outer * links.length, node: { kind: "test", instance: test } });
    }
    // If the statement stands in the block of a test, the test is the reason. The call, or the
    // tick, is in turn the reason for the test.
    const around = statement === NO_STATEMENT ? [] : program.around(statement);
    const guards = tests.map(test => graph.statement(test)).filter(t => around.includes(t) && kindOf(t) !== "for");
    const call = graph.callOf(instance);
    const isAnswer = statement !== NO_STATEMENT && kindOf(statement) === "return";
    if (call !== null && guards.length === 0) links.push({ role: "call", cost: isAnswer ? COST.whyAsked : COST.call, node: { kind: "run", instance: graph.instanceOf(call) } });
    links.push(...this.waited(instance, call, guards));
    if (tests.length > 0 || call !== null) links.push(...this.again(instance));
    if (links.length === 0) links.push({ role: "start", cost: COST.start, node: { kind: "program", id: instance } });
    return links;
  }

  /** If the statement has run in the tick before, too, it is something that goes on all the
   *  time, and only the clock says why it was done just now. This leads past the tests and
   *  calls on the way. isGuarded: are there any tests? */
  again(instance) {
    const { graph, program } = this, sleep = graph.sleepBefore(instance);
    if (sleep === null || !this.doneBefore(sleep).has(graph.statement(instance))) return [];
    const isGuarded = [...this.testsAround(instance)].some(test => program.statements[graph.statement(test)].kind !== "for");
    return [{ role: "tick", cost: COST.tick, isGuarded, node: { kind: "clock", id: sleep } }];
  }

  /** The statements that ran in the tick that ended with a sleep. */
  doneBefore(sleep) {
    const { graph, ticks } = this;
    if (!ticks.has(sleep)) {
      const done = new Set(), before = graph.sleepBefore(sleep) ?? -1;
      for (let id = graph.previous(sleep); id !== null && id > before; id = graph.previous(id)) done.add(graph.statement(id));
      ticks.set(sleep, done);
    }
    return ticks.get(sleep);
  }

  /** The tests that decided that a statement ran: those of its function, of the one that
   *  called this, and so on. */
  testsAround(instance) {
    const { graph } = this, tests = new Set();
    for (let at = instance; at !== null;) {
      for (const branch of graph.openBranches(at)) tests.add(graph.instanceOf(branch));
      const call = graph.callOf(at);
      at = call === null ? null : graph.instanceOf(call);
    }
    return tests;
  }

  /** If the program has slept since the function was called, a statement also had to wait
   *  for that. Either it stands in the same loop as the sleep, and runs at every tick. Or
   *  it comes after a loop that had slept for some ticks, or until something happened, like
   *  a key; then this is the reason why it ran only now. A single sleep on the way is no
   *  reason: what led there led to the sleep, too. */
  waited(instance, call, guards) {
    const { graph, program } = this, statement = graph.statement(instance), sleep = graph.sleepBefore(instance);
    if (statement === NO_STATEMENT || sleep === null || (call !== null && sleep < call)) return [];
    let at = sleep, waiting = null;              // waiting: a loop that is over and had slept
    while (graph.callOf(at) !== call) {          // up to the call of this function, if another one that it called had slept
      waiting ??= program.clockAround(graph.statement(at));
      at = graph.callOf(at);
    }
    const loop = program.clockAround(graph.statement(at)), isInside = loop !== null && program.isWithin(statement, loop);
    if (guards.some(t => !isInside || (t !== loop && program.isWithin(t, loop)))) return [];
    if (!isInside) waiting ??= loop;
    if (waiting === null && !isInside) return [];
    if (waiting === null || program.statements[waiting].kind === "for") return [{ role: waiting === null ? "tick" : "pause", cost: COST.tick, node: { kind: "clock", id: sleep } }];
    const last = graph.instanceOf(graph.lastWithin(waiting, instance)), isTest = graph.statement(last) === waiting;
    return [{ role: "after", cost: COST.after, node: { kind: isTest ? "test" : "run", instance: last } }];
  }
}

/** Dijkstra's algorithm. It looks at nodes in the order of their distance, and only as far
 *  as it has to; ask again to go further. */
export class Search {
  constructor(causes, links) {
    this.causes = causes;
    this.heap = [];                              // ways that lead on, the cheapest first: { cost, link, before }
    this.done = new Set();                       // names of the nodes that have been reached
    this.ends = [];                              // the cheapest ways to the ends reached so far, the cheapest first
    this.add(null, links);
  }

  add(before, links) {
    const start = before?.cost ?? 0;
    for (const link of links) if (!this.done.has(nameOf(link.node))) push(this.heap, { cost: start + link.cost, link, before });
  }

  /** Reaches one more node and returns the way to it, or null if there is none that costs at most so much. */
  step(most = Infinity) {
    while (this.heap.length > 0 && this.heap[0].cost <= most) {
      const way = pop(this.heap), { node } = way.link, name = nameOf(node);
      if (this.done.has(name)) continue;
      this.done.add(name);
      if (isEnd(node)) this.ends.push(way); else this.add(way, this.causes.of(node));
      return way;
    }
    return null;
  }

  /** The cheapest way to an end that passes the test, or null if none costs at most so much. */
  to(isWanted, most = Infinity) {
    const isIt = way => isEnd(way.link.node) && isWanted(way.link.node), found = this.ends.find(isIt);
    if (found) return found.cost <= most ? found : null;
    for (let way = this.step(most); way; way = this.step(most)) if (isIt(way)) return way;
    return null;
  }

  /** The cheapest way to each of the ends that pass the test and cost at most so much. */
  all(isWanted, most) {
    while (this.step(most));
    return this.ends.filter(({ cost, link }) => cost <= most && isWanted(link.node));
  }
}

/** The links of a way, from its beginning on. */
export function linksOf(way) {
  const list = [];
  for (let w = way; w; w = w.before) list.unshift(w.link);
  return list;
}

// ---- a heap: every entry is cheaper than the two below it, at 2i + 1 and 2i + 2

function push(heap, entry) {
  let i = heap.push(entry) - 1;
  while (i > 0) {
    const above = i - 1 >>> 1;
    if (heap[above].cost <= entry.cost) break;
    heap[i] = heap[above];
    i = above;
  }
  heap[i] = entry;
}

function pop(heap) {
  const [top] = heap, entry = heap.pop();
  if (heap.length === 0) return top;
  let i = 0;
  for (;;) {
    let below = 2 * i + 1;
    if (below >= heap.length) break;
    if (below + 1 < heap.length && heap[below + 1].cost < heap[below].cost) below++;
    if (heap[below].cost >= entry.cost) break;
    heap[i] = heap[below];
    i = below;
  }
  heap[i] = entry;
  return top;
}
