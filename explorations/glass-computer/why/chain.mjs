// The way of a key press through the machine, counted: how many instructions, gates and
// transistors lie between the key and the pixel, and how much time (docs/PAGE.md, section 3).
//
//   const story = explainPixel(history, cycle, x, y);                  why.mjs
//   const found = chain(history, story, { circuit, module });          see wires.mjs
//   found.instructions, found.gates, found.transistors, found.cycles
//
// COUNTED says exactly what is counted, in words for the page. Which wires decide a bit is
// said in gates.mjs.
//
// Runs in node and in a web worker.

import { reasons } from "./gates.mjs";
import { graphOf } from "./graph.mjs";
import { targetOf } from "./moment.mjs";
import { holdsValues, programOf } from "./program.mjs";
import { Wires } from "./wires.mjs";

export const COUNTED = {
  instructions: "An instruction counts if it took over something that came from the key press, and left something that a later one took over. " +
    "That can be a number in a register or in the memory. It can also be the place where the program goes on: behind a branch that tested such a number, " +
    "or behind a call or a jump to which the program came because of that. The way is the one that the answer tells. Instructions that merely stood in between " +
    "do not count, although the program had to pass them.",
  gates: "For each of these instructions we take the clock cycle in which it ran, and also the two cycles in which the key goes from its pad through two flip-flops. " +
    "In each cycle we find the wires that decided the bits that were taken over later. Those that depend on a bit that came from the key press are on its way. " +
    "The gates that hold these wires at their values are counted, each once, even if the press went through it several times.",
  transistors: "The transistors that hold these wires at their values: chains of conducting ones that connect them to a supply, in the gates and in the memory blocks. Each counts once.",
  cycles: "The clock cycles from the one in which the key went down to the one that stored what the question is about.",
};

const WORD = 4;
const ALL = -1;                                  // all bits of a register

/** The places of the ones in a word. */
const bitsOf = word => Array.from({ length: 32 }, (_, bit) => bit).filter(bit => word >>> bit & 1);

/** story: what explainPixel() and explainVariable() return. For one of its side branches, like
 *  "Why in this row?", it is { ...story, steps: branch.steps }.
 *
 *  Returns null if there is no way to count. Either nothing has ever changed what the story is
 *  about. Or the story goes through a number that did not decide: in 1 | 1 each side alone is a
 *  good reason for the 1, and the gates may have had the other one. This can happen if one of
 *  two key presses would have been enough.
 *
 *  Else returns { instructions, gates, transistors, cycles, links }. links has one entry for
 *  every clock cycle on the way, in the order of time:
 *    { cycle, at, took, left, nets, gates, transistors }
 *    at        the instruction, by its place in the program memory; null for the two cycles in
 *              which the key goes through k1 and k2
 *    took      the bits that came from the press, named like the ends of reasons(), and with
 *              `from`: the cycle that had left it, or null for the first one. For a bit of the
 *              program counter this is the cycle of the branch or call that led here. A bit is
 *              named once more for every branch that had chosen the number it belongs to
 *    left      the bits that a later cycle took over, as targets for reasons(). So
 *              reasons(wires.load(history.stateAt(cycle)), left) tells everything about them
 *    nets, gates, transistors      the numbers of those on the way, in the order in which the
 *              press reached them
 *  If a story ends with the clock or with the program itself and not with a key, its way
 *  begins with the instruction that read the time or that number. */
export function chain(history, story, { circuit, module }) {
  if (story.steps[0].pc === null) return null;
  const stations = stationsOf(new Way(history, story), story), wires = new Wires(circuit, module);
  // Backwards in time: which bits did later cycles take over?
  for (const station of stations.toReversed()) {
    station.found = reasons(wires.load(history.stateAt(station.cycle)), [...station.targets.values()]);
    for (const { from, isIt } of station.takes) if (from && !from.isFork) for (const end of station.goodEnds().filter(isIt)) from.want(end);
  }
  // Forwards: which of them came from the press, and through which wires?
  for (const station of stations) station.follow(circuit);
  const links = stations.filter(({ left }) => left.size > 0), last = stations.at(-1);
  if (last.left.size === 0) return null;
  const all = name => new Set(links.flatMap(link => [...link[name]])).size;
  return {
    instructions: links.filter(({ at }) => at !== null).length, gates: all("gates"), transistors: all("transistors"), cycles: last.cycle + 1 - links[0].cycle,
    links: links.map(({ cycle, at, took, left, nets, gates, transistors }) => ({ cycle, at, took, left: [...left.values()], nets: [...nets], gates: [...gates], transistors: [...transistors] })),
  };
}

const nameOf = ({ ram, address = ram, register, flipflop, name = flipflop, bit }) => `${name ?? (register !== undefined ? `x${register}` : address)}.${bit}`;

/** A clock cycle that may be on the way. */
class Station {
  /** at: see chain(). isFork: what it leaves is the place where the program goes on. */
  constructor(cycle, at, isFork = false) {
    Object.assign(this, { cycle, at, isFork });
    this.takes = [];                             // { from, isIt(end) }: which bits came from which station. from is null for what begins the way
    this.targets = new Map();                    // the bits that later ones took over, by name
  }

  want({ kind, name, register, address, bit }) {
    const target = kind === "register" ? { register, bit } : kind === "ram" ? { ram: address, bit } : { flipflop: name, bit };
    this.targets.set(nameOf(target), target);
  }

  goodEnds() {
    return this.found.ends.filter(end => end.places.some(i => !this.found.nets[i].quiet));
  }

  /** Finds out what the press reached in this cycle. Those before it are done. */
  follow(circuit) {
    const { nets, targets } = this.found, isReached = new Uint8Array(nets.length);
    this.took = [];
    for (const { places, ...end } of this.goodEnds()) {
      for (const { from, isIt } of this.takes) {
        if (!isIt(end) || from && !(from.isFork ? from.left.size > 0 : from.left.has(nameOf(end)))) continue;
        this.took.push({ ...end, from: from?.cycle ?? null });
        for (const i of places) isReached[i] = 1;
      }
    }
    this.nets = new Set();
    this.gates = new Set();
    this.transistors = new Set();
    nets.forEach(({ net, quiet, needs, on }, i) => {
      isReached[i] ||= needs.some(n => isReached[n]);
      if (quiet) isReached[i] = 0;
      if (!isReached[i]) return;
      this.nets.add(net);
      for (const fet of on) {
        this.transistors.add(fet);
        const { cell } = circuit.whereIs(fet);
        if (cell !== undefined) this.gates.add(cell);          // else it is in a memory block
      }
    });
    this.left = new Map([...this.targets].filter((_, k) => isReached[targets[k]]));
  }
}

/** All cycles that may be on the way of a story, in the order of time. */
function stationsOf(way, { subject }) {
  const { graph, press, last } = way, stations = new Map();
  for (const id of [...way.takes.keys()].sort((a, b) => a - b)) stations.set(id, new Station(graph.cycle(id), graph.at(id), way.isFork(id)));
  for (const [id, takes] of way.takes) {
    for (const { from, register, mask, address, size } of takes) {
      const isIt = register !== undefined ? end => end.kind === "register" && end.register === register && (mask >>> end.bit & 1) === 1
        : address !== undefined ? end => end.kind === "ram" && end.address >= address && end.address < address + size && way.isKept(id, from, end)
        : end => end.name === "pc";
      stations.get(id).takes.push({ from: stations.get(from), isIt });
    }
    // Where the program goes on matters as a whole, whatever the later ones make of it.
    if (way.isFork(id)) for (const bit of way.forkedBits(id)) stations.get(id).want({ kind: "flipflop", name: "pc", bit });
  }
  const { address, mask } = targetOf(way.program, subject);
  for (const bit of bitsOf(mask)) stations.get(last).want({ kind: "ram", address: address + (bit >>> 3), bit: bit & 7 });
  if (!press) {
    stations.get(way.first).takes.push({ from: null, isIt: () => true });
    return [...stations.values()];
  }
  const pad = new Station(press.down, null), k1 = new Station(press.down + 1, null), isKey = name => end => end.name === name && end.bit === press.key;
  pad.takes.push({ from: null, isIt: end => end.name === `key[${press.key}]` });
  k1.takes.push({ from: pad, isIt: isKey("k1") });
  stations.get(way.first).takes.push({ from: k1, isIt: isKey("k2") });
  return [pad, k1, ...stations.values()];
}

/** The instructions on the way of a story. A story names some of them: those of its steps and,
 *  in `via`, those between two steps. Here the others are found that lie in between.
 *
 *  Instructions are named by their ids in graph.mjs, which grow with time.
 *    last, first   the one that stored the pixel, and the one that read the key
 *    press         the key press, or null
 *    takes         id -> what it took over, and `from` which instruction:
 *                    { from, register, mask }   a number in a register, or some bits of it. If
 *                                               `from` is a branch, they are those that it chose
 *                    { from, address, size }    bytes of the memory
 *                    { from }                   the place in the program: `from` is a branch, a
 *                                               call, a jump or a sleep that led there */
export class Way {
  constructor(history, story) {
    this.history = history;
    this.graph = graphOf(history);
    this.program = programOf(history.image);
    this.press = story.steps.at(-1).press ?? null;
    this.takes = new Map();
    const [last, ...stops] = this.stops(story);
    this.last = this.first = last;               // first moves back in time from stop to stop
    this.takes.set(last, []);
    this.asksWhy = false;                        // is the question now why its statement ran at all, and not where a number came from?
    stops.forEach((stop, i) => this.goOn(stop, i === stops.length - 1));
  }

  /** What the story names, the latest first. */
  stops({ steps }) {
    const { graph, program: { code } } = this, idAt = cycle => graph.lastBefore(cycle + 1);
    // A `break` at the end of a loop can be a jump to the next instruction. The program would
    // go on there without it, so nothing hangs on it.
    const isIdle = id => { const { name, rd, imm } = code[graph.at(id)]; return name === "jal" && rd === 0 && imm === WORD; };
    return steps.flatMap(({ kind, via, chain, exit, cycle, seen }) => [
      ...via.map(place => idAt(place.cycle)),
      // A step can stand for several repeats, and the story can go on from any of them.
      ...chain.length > 0 ? chain.slice(0, (exit?.index ?? 0) + 1) : [idAt(kind === "key" ? seen : cycle)],
    ]).filter(id => !isIdle(id));
  }

  /** Goes back to the next thing that the story names. isEnd: it is the last one. */
  goOn(stop, isEnd) {
    const { graph, first } = this, isSame = graph.instanceOf(stop) === graph.instanceOf(first), isRepeat = graph.statement(stop) === graph.statement(first);
    if (this.asksWhy) this.findWhatLed(stop);
    else if (stop !== first && (isEnd || !isSame) && (this.findNumbers(first, stop) || this.findChoices(first, stop))) this.first = stop;
    else if (isSame && (!isEnd || stop === first)) this.asksWhy = true;        // the next stop has the answer
    // A step that stands for several repeats does not say what handed the number on between them.
    else if (isRepeat && this.findNumbers(first, stop, () => true)) this.first = stop;
    else if (!this.findWhoseTest(stop)) throw new Error(`no number went from ${this.say(stop)} to ${this.say(first)}`);
  }

  /** In if KEYS & 2: c = WHITE a test let a statement run that gave the instruction `first` a
   *  number. The story names the test, but not that statement. If there are several, the way
   *  goes through all of them. Returns false if there is none. */
  findWhoseTest(stop) {
    const { graph, first } = this, test = graph.instanceOf(stop), isTest = branch => graph.instanceOf(branch) === test;
    const writers = this.givers(first).filter(id => graph.openBranches(graph.instanceOf(id)).some(isTest));
    for (const writer of writers) {
      this.findNumbers(first, writer);
      this.first = writer;
      this.findWhatLed(stop);
    }
    return writers.length > 0;
  }

  say(id) {
    return `instruction ${this.graph.at(id)} in cycle ${this.graph.cycle(id)}`;
  }

  /** The program came to the instruction `first` because of a test, a call, a tick or the end
   *  of a loop that the story names. */
  findWhatLed(stop) {
    const { graph, program } = this, instance = graph.instanceOf(stop);
    for (let call = graph.callOf(this.first); call !== null && call >= stop; call = graph.callOf(call)) this.cameFrom(call);
    if (graph.instanceOf(this.first) === instance) return;
    const branch = graph.branchesOf(instance).findLast(b => !program.isInner(graph.at(b.id)))?.id;
    if (branch !== undefined) {
      // If the other way of this branch can lead here, too, then the way it went had to pass
      // another test. That one let the program come here, and this branch let it come there.
      for (const inner of graph.openBranches(graph.instanceOf(this.first))) if (inner > branch && !this.hangsOn(branch)) this.cameFrom(inner);
      this.cameFrom(branch);
      this.asksWhy = false;
    } else {
      // A tick, or the `break` or `return` that ended a loop. A `return` can lack a jump of its
      // own. Then the next stop, which says why it ran, also says why the program came here.
      const jump = graph.lastOf(instance);
      if (this.isFork(jump)) this.cameFrom(jump);
    }
  }

  /** Can the program only come to the instruction `first` if a branch goes the way it did? */
  hangsOn(branch) {
    return !this.reachedFrom([this.otherWay(branch)], this.graph.at(branch)).has(this.graph.at(this.first));
  }

  /** The place in the program to which a branch did not go. */
  otherWay(branch) {
    const { graph, program: { code } } = this, at = graph.at(branch), taken = graph.at(graph.next(branch));
    return [at + 1, at + code[at].imm / WORD].find(place => place !== taken);
  }

  /** The program was at the instruction `first` because of another one, a branch, a call, a jump or a sleep. */
  cameFrom(from) {
    this.takes.get(this.first).push({ from });
    this.takes.set(from, []);
    this.first = from;
  }

  /** Finds all instructions through which a number went from `stop` to `at`. Between the two may
   *  lie only instructions of the statement of `at`, and those that merely hand on, or those
   *  that pass another test. Returns false if there are none. */
  findNumbers(at, stop, isAllowed = id => this.isBetween(id, at)) {
    const known = new Map([[stop, true]]), found = new Map();
    const arrives = id => {                      // does something from `stop` arrive at this instruction?
      if (known.has(id)) return known.get(id);
      const good = this.sources(id, stop).filter(({ from }) => from === stop || from > stop && isAllowed(from) && arrives(from));
      if (good.length > 0) found.set(id, good);
      known.set(id, good.length > 0);
      return good.length > 0;
    };
    if (!arrives(at)) return false;
    for (const [id, list] of found) this.takes.set(id, [...this.takes.get(id) ?? [], ...list]);
    if (!this.takes.has(stop)) this.takes.set(stop, []);
    return true;
  }

  /** Does an instruction belong to the statement of `at`, or does it merely hand on? */
  isBetween(id, at) {
    const { graph, program: { handsOn, runtime } } = this;
    return handsOn[graph.at(id)] || runtime[graph.at(id)] || graph.instanceOf(id) === graph.instanceOf(at);
  }

  /** The instructions of other statements that gave the one of `at` its numbers, in registers or on the stack. */
  givers(at) {
    const seen = new Set([at]), list = [];
    for (const id of seen) {
      if (this.isBetween(id, at)) for (const { from } of this.sources(id)) seen.add(from); else list.push(id);
    }
    return list;
  }

  /** In x = KEYS & 1 or y the number can be a 1 that stood in the register before the key was
   *  looked at. Then nothing went through instruction `at`, which had put it there. But those
   *  who took it over took what a branch had chosen. Finds the branches behind `at` that chose
   *  it because of something from `stop`. Returns false if there are none. */
  findChoices(at, stop) {
    let isFound = false, isUsed = false;         // isUsed: does anything still take over the number itself?
    for (const [id, takes] of [...this.takes]) {
      const { register } = takes.find(({ from }) => from === at) ?? {};
      if (register === undefined) continue;
      const choices = this.choices(at, register, id).filter(choice => choice.from > at && this.findNumbers(choice.from, stop));
      if (choices.length > 0) this.takes.set(id, [...takes.filter(({ from }) => from !== at), ...choices]);
      if (choices.length > 0) isFound = true; else isUsed = true;
    }
    if (isFound && !isUsed) this.takes.delete(at);
    return isFound;
  }

  /** Everything that an instruction could have taken over. From a variable in the memory only
   *  what the instruction `stop` had stored there. */
  sources(id, stop = null) {
    const { graph, program } = this, { code, handsOn, runtime } = program, { rs1, rs2, isLoad, size } = code[graph.at(id)], address = graph.address(id);
    const registers = [rs1, rs2].flatMap((register, i) => holdsValues(register) ? [{ from: graph.registerSource(id, i + 1), register, mask: ALL }] : []);
    const list = [...registers];
    if (isLoad && program.memoryAt(address) === null) {     // from the stack
      for (let b = 0; b < size; b++) list.push({ from: graph.byteSource(id, b), address: address + b, size: 1 });
    } else if (isLoad && stop !== null && code[graph.at(stop)].isStore) {
      const first = Math.max(address, graph.address(stop)), end = Math.min(address + size, graph.address(stop) + code[graph.at(stop)].size);
      if (first < end) list.push({ from: stop, address: first, size: end - first });
    }
    // Branches in the middle of a statement, like the `and` in x = a and b, chose which number
    // this instruction found in a register, or let it run.
    for (const { from, register } of registers) if (from >= 0) list.push(...this.choices(from, register, id));
    if (runtime[graph.at(id)]) {
      const branch = this.choiceBefore(id);
      if (branch !== null) list.push({ from: branch });
    } else if (!handsOn[graph.at(id)]) {
      for (const { id: branch, joined } of graph.branchesOf(graph.instanceOf(id))) if (branch < id && id < joined) list.push({ from: branch });
    }
    return list.filter(({ from }) => from >= 0);
  }

  /** Does a bit that a load read still have the value that a store had given it? Others may
   *  have stored something there since, but in this bit only the same. */
  isKept(load, store, { address, bit }) {
    const { graph } = this, latest = graph.byteSource(load, address - graph.address(load));
    return latest === store || graph.lastChange(address, 1 << bit, latest) <= store;
  }

  /** The branches of a statement that chose which number a later instruction found in a
   *  register, when it was the one from instruction `from`: on their other way it would have
   *  been another number. They chose the bits in which the two differ. In a and b with two
   *  zeros it would have been the same number, but the one of b. Then the last branch that led
   *  past another number counts, as in graph.reads(). A product or a quotient is chosen digit
   *  by digit, by the branches in its routine. */
  choices(from, register, reader) {
    const { graph, program: { code, runtime } } = this;
    let passed;
    if (runtime[graph.at(from)]) {
      const run = this.runOf(from);
      passed = reader <= run.at(-1) ? [] : run.filter(id => code[graph.at(id)].isBranch);
    } else {
      const instance = graph.instanceOf(from), isOver = reader > graph.lastOf(instance);
      passed = graph.branchesOf(instance).filter(b => b.id < reader && from < b.joined && (b.joined <= reader || isOver)).map(b => b.id);
    }
    const decisive = passed.map(branch => {
      const other = graph.flipped(branch);       // null if the program would not come out of there
      return { from: branch, register, mask: other === null ? ALL : other.regs[register] ^ graph.written(from) };
    }).filter(({ mask }) => mask !== 0);
    if (decisive.length > 0 || !graph.isConstant(from)) return decisive;
    const last = passed.findLast(branch => branch > from && this.wouldWrite(branch, register));
    return last === undefined ? [] : [{ from: last, register, mask: ALL }];
  }

  /** Would another instruction have written a register if a branch had gone the other way? */
  wouldWrite(branch, register) {
    const { graph, history, program: { code } } = this, end = WORD * graph.flipped(branch).at, machine = history.stateAt(graph.cycle(branch));
    machine.run(1);
    for (machine.pc = WORD * this.otherWay(branch); machine.pc !== end; machine.run(1)) if (code[machine.pc / WORD].rd === register) return true;
    return false;
  }

  /** All instructions of one run of a routine for * or /. It calls nothing, so they follow each other. */
  runOf(id) {
    const { graph, program: { runtime } } = this, run = [id];
    while (runtime[graph.at(graph.previous(run[0]))]) run.unshift(graph.previous(run[0]));
    while (runtime[graph.at(graph.next(run.at(-1)))]) run.push(graph.next(run.at(-1)));
    return run;
  }

  /** The last branch in a routine for * or / that could have led past an instruction, or null. */
  choiceBefore(id) {
    const { graph, program: { code, runtime } } = this;
    for (let p = graph.previous(id); runtime[graph.at(p)]; p = graph.previous(p)) {
      if (code[graph.at(p)].isBranch && this.canAvoid(graph.at(p), graph.at(id))) return p;
    }
    return null;
  }

  /** Is there a way from a branch in a routine to its end that does not lead through instruction `at`? */
  canAvoid(branch, at) {
    const { code } = this.program;
    return [...this.reachedFrom([branch], at)].some(i => code[i].name === "jalr");
  }

  /** All instructions of a function to which some of them can lead, but not through instruction `wall`. */
  reachedFrom(open, wall) {
    const { code } = this.program, reached = new Set();
    while (open.length > 0) {
      const i = open.pop(), { name, rd, imm, isBranch } = code[i], isJump = name === "jal" && rd === 0;
      if (i === wall || reached.has(i)) continue;
      reached.add(i);
      if (isBranch || isJump) open.push(i + imm / WORD);
      if (!isJump && name !== "jalr" && name !== "ecall") open.push(i + 1);
    }
    return reached;
  }

  /** Does an instruction leave the place where the program goes on? */
  isFork(id) {
    const { name, isBranch } = this.program.code[this.graph.at(id)];
    return isBranch || name === "jal" || name === "jalr" || name === "wfi";
  }

  /** The bits of the program counter that would be different if a branch had gone the other
   *  way, if a call had not been made, or if a tick had not come. */
  forkedBits(id) {
    const { graph, program } = this, at = graph.at(id), { name, imm } = program.code[at], next = WORD * (at + 1);
    const other = name === "jalr" ? WORD * graph.at(graph.next(id)) : name === "wfi" ? WORD * at : WORD * at + imm;
    if (other === next) throw new Error(`the program goes on behind instruction ${at} whatever happens there, so nothing can hang on it`);
    return bitsOf(next ^ other);
  }
}
