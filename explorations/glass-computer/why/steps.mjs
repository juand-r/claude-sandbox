// From a way through the graph to the steps of a story (docs/WHY.md, sections 1 and 4).
//
//   const steps = new Steps(history, causesOf(history)).along(store, linksOf(way));
//
// A way leads through every statement that handed something on, often a dozen of them. Told
// are only those that changed something which stays, a question that a function answered,
// and the end. The others stand in `via` of the next step.

import { RAM_BASE, SCREEN_BYTES, TICK_CYCLES } from "../emu/machine.mjs";
import { BITS_OF } from "./graph.mjs";
import { FIRST_CYCLE } from "./history.mjs";
import { valueAt } from "./moment.mjs";
import { NO_STATEMENT } from "./program.mjs";
import { workOut } from "./values.mjs";

const MOST_REPEATS = 200;                        // so many repeats of a step are looked for
const CONTROL = new Set(["ran", "if", "call", "after", "tick", "pause", "start"]);         // links that say why something ran, not where a value came from

export const tickOf = cycle => Math.floor((cycle - FIRST_CYCLE) / TICK_CYCLES);

export class Steps {
  constructor(history, causes) {
    Object.assign(this, { history, causes, graph: causes.graph, program: causes.program });
  }

  /** The steps of a way, the latest first, without words.
   *  store: the instruction that wrote what the question is about. links: how it goes on from there. */
  along(store, links) {
    const steps = [this.ofStore(store)];
    let since = [], passed = [];                 // links and nodes since the last step
    links.forEach((link, i) => {
      const { node, via = [] } = link, above = steps.at(-1);
      since.push(link);
      const isValue = node.kind === "write" && since.every(({ role }) => !CONTROL.has(role));
      if (isValue && this.isSameStep(above, node.id)) {
        if (!above.chain.includes(node.id)) this.lengthen(above, node.id);
        above.exit = { index: above.chain.indexOf(node.id), cycle: this.graph.cycle(node.id) };     // the way goes on from this repeat
      } else if (this.isTold(link, links.slice(i + 1))) {
        steps.push({
          ...this.of(link, links[i - 1]), isGuarded: since.some(l => l.role === "if" || l.isGuarded), part: since[0].part ?? null, relation: this.relationOf(since),
          via: [...passed, ...via].map(n => this.placeOf(n.id ?? n.instance)),
        });
      } else {
        passed.push(...via, node);
        return;
      }
      since = [];
      passed = [];
    });
    return steps;
  }

  /** What a step has to do with the one above it. "value", "place" or "test": it is about a
   *  value that this one used. "index": it says from which element of an array the value was
   *  taken. "control": it says why the statement ran. */
  relationOf(links) {
    const roles = links.map(({ role }) => role);
    return roles.some(role => CONTROL.has(role)) ? "control" : roles.includes("index") ? "index" : roles[0];
  }

  /** Is a node a step of its own? rest: the links that lead on from it. */
  isTold({ node, use }, rest) {
    const { graph, program } = this, [next] = rest, isEarlier = (id, than) => tickOf(graph.cycle(id)) < tickOf(graph.cycle(than));
    switch (node.kind) {
      case "write": {
        if (this.causes.isStart(node.id)) return false;       // the end comes next: the program begins with this value
        // What a local variable holds is only on its way to somewhere, unless it is kept from one tick to the next.
        if (!use.symbol) return isEarlier(node.id, use.reader);
        // A variable that only says which keys are down: the key itself is told.
        const isValue = ({ role }) => !CONTROL.has(role), end = rest.at(-1)?.node;
        if (use.isPart && end?.kind === "key" && rest.every(isValue) && !isEarlier(end.id, node.id)) return false;
        const copied = program.copied(graph.statement(node.id));
        return copied === null || !program.isShared(copied) || !isValue(next) || (next.node.kind === "write" && isEarlier(next.node.id, node.id));
      }
      // A test that rests on what a function gave back.
      case "test": return next?.node.kind === "write" && program.statements[graph.statement(next.node.id)]?.kind === "return";
      case "run": return false;
      default: return true;
    }
  }

  // ---- one step

  /** before: the link that led to this one. */
  of({ node, role, use }, before) {
    const { graph } = this;
    switch (node.kind) {
      case "write": return use.symbol ? { ...this.ofStore(node.id), repeats: graph.repeatsOf(node.id, use.address, use.mask, use.from), bits: this.bitsOf(use, node.id) } : this.ofLocal(node.id, use.name);
      case "test": {
        const { id, to } = this.wayOut(node.instance), { pc, cycle, ...rest } = this.placeOf(id), paper = this.onPaper(node.instance);
        return {
          ...EMPTY, kind: "test", cycle, pc, ...rest, values: paper.values, sum: paper.sum, result: { name: null, index: null, value: paper.result, before: null },
          change: { flipAt: cycle, to: 4 * to, pc }, place: { instruction: pc / 4 },
        };
      }
      case "key": {
        const { press, id } = node, { values, sum } = this.onPaper(graph.instanceOf(id));
        return { ...EMPTY, kind: "key", ...this.placeOf(id), values, sum, cycle: press.down, seen: graph.cycle(id), press, change: { press }, place: { pad: `key[${press.key}]` } };
      }
      case "loop": {
        const place = this.placeOf(node.id);
        return { ...EMPTY, kind: "program", ...place, loop: { name: use.name, value: use.value }, values: [{ name: use.name, value: use.value }], place: { instruction: place.pc / 4 } };
      }
      case "clock": {
        const isPause = role === "pause", isTick = isPause || role === "tick", { values, sum } = this.onPaper(graph.instanceOf(node.id));
        return { ...EMPTY, kind: "clock", ...this.placeOf(node.id), values, sum, isTick, isPause, time: isTick ? null : use.value, place: { unit: "timer" } };
      }
      case "program": case "table": case "constant": {
        // What the program does before main writes whole words. So the name comes from who read the variable.
        const isInitial = role === "begin", isConstant = node.kind === "constant", variable = ({ name, index, value }) => ({ name, index, value }), place = this.placeOf(node.id);
        const { values, sum } = this.onPaper(graph.instanceOf(node.id));
        return { ...EMPTY, kind: "program", ...place, values, sum, isInitial, isConstant, table: node.kind === "table" ? variable(use) : null, source: isInitial ? variable(before.use) : null, bits: isInitial ? this.bitsOf(before.use, node.id) : null, place: { instruction: place.pc / 4 } };
      }
      default: throw new Error(`a ${node.kind} is no step`);
    }
  }

  /** The bits of a variable that were asked about, if other bits of it have changed since the
   *  store that gave them their value. Then the step must not speak about the whole value. */
  bitsOf(use, id) {
    if (!use.isPart || this.graph.lastChange(use.address, BITS_OF[use.symbol.elem], use.from) === id) return null;
    return use.mask;
  }

  /** The step of a store into the screen, a variable or an array. */
  ofStore(id) {
    const { graph, program } = this, address = graph.address(id), { size } = program.code[graph.at(id)];
    const { name, index } = program.memoryAt(address), place = this.placeOf(id), value = graph.written(id);
    const { values, sum, result } = this.onPaper(graph.instanceOf(id));
    if (result !== null && result !== value) throw new Error(`line ${place.line} stored ${value}, but on paper it is ${result}`);
    const step = {
      ...EMPTY, kind: index === null ? "assign" : "store", ...place, values, sum, result: { name, index, value, before: null }, isMove: this.moved(id) !== null, chain: [],
      change: { skipWriteAt: place.cycle, pc: place.pc }, place: index === null ? { variable: name } : { variable: name, index },
    };
    return this.lengthen(step, id);
  }

  /** Adds a store of the same statement into the same variable to a step, and those before it
   *  that belong together with it. */
  lengthen(step, id) {
    const { graph, program, history } = this, { list, source } = this.chain(id);
    step.chain.push(...list);
    step.source = source;
    const first = step.chain.at(-1), firstCycle = graph.cycle(first), old = source ? step.chain[0] : first;
    step.result.before = valueAt(history.stateAt(graph.cycle(old)), graph.address(old), program.code[graph.at(old)].size);
    if (step.chain.length > 1) step.repeat = { count: step.chain.length, firstCycle };
    return step;
  }

  isSameStep({ chain, stmt }, id) {
    const { graph } = this;
    return chain.includes(id) || (chain.length > 0 && graph.statement(id) === stmt && graph.address(id) === graph.address(chain[0]));
  }

  /** The step that gave a local variable its value. */
  ofLocal(id, name) {
    const { graph, program, history } = this, instance = graph.instanceOf(id), at = graph.at(id), place = this.placeOf(id);
    const { values, sum } = this.onPaper(instance), { rd, isStore } = program.code[at];
    const hadValue = program.localsAt(graph.at(instance)).some(l => l.name === name);
    // A register is often used for an intermediate result first, so the old value comes from before the statement.
    const old = isStore ? null : history.stateAt(graph.cycle(instance)).regs[rd];
    return {
      ...EMPTY, kind: "assign", ...place, values, sum, result: { name, index: null, value: graph.written(id), before: hadValue ? old : null },
      change: isStore ? { skipWriteAt: place.cycle, pc: place.pc } : { writeAt: place.cycle, value: old, pc: place.pc },
      place: isStore ? { instruction: at } : { register: rd },
    };
  }

  placeOf(id) {
    const { graph, program } = this, at = graph.at(id), stmt = program.stmt[at], s = program.statements[stmt];
    return { cycle: graph.cycle(id), pc: 4 * at, stmt, line: s?.line ?? 0, code: s?.text ?? "", comment: s?.doc ?? "", fn: program.functions[program.fn[at]].name };
  }

  onPaper(instance) {
    return workOut(this.history, instance) ?? { values: [], sum: null, result: null };
  }

  /** The last branch of a test, and the place in the program where the test did not lead: { id, to }. */
  wayOut(instance) {
    const { graph, program } = this, id = graph.branchesOf(instance).findLast(b => !program.isInner(graph.at(b.id))).id;
    const taken = graph.at(graph.next(id)), others = program.exits(graph.statement(instance)).filter(at => at !== taken);
    if (others.length !== 1) throw new Error(`the test in line ${this.placeOf(id).line} has ${others.length + 1} ways out`);
    return { id, to: others[0] };
  }

  // ---- repeats

  /** What a store took from the old value of its own variable, or null. Only if it added
   *  something to it or took something away, as in x += 1. */
  moved(id) {
    const { graph, program } = this, address = graph.address(id), mask = BITS_OF[program.code[graph.at(id)].size];
    if (address < RAM_BASE + SCREEN_BYTES || program.inStart(graph.at(id))) return null;
    return graph.reads(graph.instanceOf(id), [{ id, mask }]).find(use => use.address === address && use.role === "value" && use.factor === 1) ?? null;
  }

  /** What a store took unchanged from another place of the same array, as in
   *  row[i] = row[i - 1], or null. The value may have gone through arguments and local variables. */
  shifted(id) {
    const { graph, program } = this, { name } = program.memoryAt(graph.address(id)), value = graph.written(id), bits = BITS_OF[program.code[graph.at(id)].size];
    for (let from = id, mask = bits; from >= 0;) {
      const [use, ...others] = graph.reads(graph.instanceOf(from), [{ id: from, mask }]).filter(({ role }) => role === "value");
      if (!use || others.length > 0 || use.factor !== 1 || ((use.value ^ value) & bits) !== 0) return null;
      if (use.symbol) return use.name === name && use.index !== null ? use : null;
      ({ from, mask } = use);
    }
    return null;
  }

  /** A store and those before it that belong together with it. Either the same statement had
   *  moved the same variable in the same direction, as when a piece falls line by line. Or it
   *  had handed the same value on from element to element, as when rows move down.
   *    list     their ids, the latest first
   *    source   the element from which the first one took the value: { name, index }. null if
   *             the value was not handed on */
  chain(id) {
    const { graph } = this, list = [id], isShift = this.shifted(id) !== null, taken = x => isShift ? this.shifted(x) : this.moved(x);
    let use = taken(id), after = graph.written(id);
    while (use?.from >= 0 && list.length < MOST_REPEATS) {
      const earlier = graph.lastChange(use.address, use.mask, use.from);
      if (earlier < 0 || graph.statement(earlier) !== graph.statement(id)) break;
      const previous = taken(earlier);
      if (!previous || (!isShift && Math.sign(after - use.value) !== Math.sign(use.value - previous.value))) break;
      list.push(earlier);
      [use, after] = [previous, use.value];
    }
    return { list, source: isShift ? { name: use.name, index: use.index } : null };
  }
}

/** The function that painted. If all that its caller does is to paint, it is the caller, and
 *  so on: the one that paints a whole piece says more than the one that paints a square. */
export function painterOf(graph, store) {
  const { program } = graph, functionOf = id => program.fn[graph.at(id)];
  let f = functionOf(store);
  for (let call = graph.callOf(store); call !== null && program.paints[functionOf(call)]; call = graph.callOf(call)) f = functionOf(call);
  return program.functions[f].name;
}

/** What not every kind of step has. */
export const EMPTY = { pc: null, stmt: null, line: 0, code: "", comment: "", fn: "", values: [], sum: null, result: null, isMove: false, repeat: null, repeats: 0, bits: null, chain: [], source: null, exit: null, change: null, part: null, relation: null, isGuarded: false, via: [] };
