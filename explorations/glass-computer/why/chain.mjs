// The way of a key press through the machine, counted: how many instructions, gates and
// transistors lie between the key and the pixel, and how much time (docs/PAGE.md, section 3).
//
//   const story = explainPixel(history, cycle, x, y);                  why.mjs
//   const found = chain(history, story, { circuit, module });          see wires.mjs
//   found.instructions, found.gates, found.transistors, found.cycles
//
// What is counted:
//
// instructions   Each took something over that came from the press, and left something that a
//                later one took over. This is a number in a register or in the memory. Or it
//                is the place where the program goes on: behind a branch that tested such a
//                number, and behind a call that was made because of that. The way is the one
//                that the story tells. Instructions that merely stood in between do not count,
//                although the program had to pass them. A multiplication or a division counts
//                with all its instructions.
// gates          For every one of these instructions the clock cycle in which it ran, and also
//                the two cycles in which the key goes from its pad through the flip-flops k1
//                and k2. In each of them reasons() finds the gates that decided the bits that
//                were taken over later. Counted are those of them that depend on what this
//                instruction itself had taken over: the press went through them. A gate counts
//                once, even if the press went through it in several cycles.
// transistors    Those that conducted in these gates and in the memory blocks and held the
//                wires on this way at their values. Each counts once.
// cycles         From the one in which the key went down to the one that stored the pixel.
//
// Runs in node and in a web worker.

import { RAM_BASE, RAM_BYTES } from "../emu/machine.mjs";
import { reasons } from "./gates.mjs";
import { graphOf } from "./graph.mjs";
import { holdsValues, programOf } from "./program.mjs";
import { Wires } from "./wires.mjs";

const LINE_BYTES = 32, PIXELS_PER_BYTE = 4, WORD = 4;

/** Returns { instructions, gates, transistors, cycles, links }, or null if nothing has ever
 *  changed what the story is about. links has one entry for every clock cycle in which the
 *  press went on, in the order of time:
 *    { cycle, at, found, carried, gates, transistors }
 *    at        the instruction, by its place in the program memory; null for the two cycles in
 *              which the key goes through k1 and k2
 *    found     what reasons() says about the bits that were taken over later
 *    carried   the nets on the way of the press, as places in found.nets, in the order in
 *              which it reached them
 *    gates, transistors    how many there were in this cycle
 *  If a story ends with the clock or with the program itself and not with a key, its way
 *  begins with the instruction that read the time or that number. */
export function chain(history, story, { circuit, module }) {
  if (story.steps[0].pc === null) return null;
  const way = new Way(history, story), { graph, press } = way, wires = new Wires(circuit, module);
  const gates = new Set(), transistors = new Set(), links = [];

  /** Looks at one cycle. taken: which bits of the state came from the press, as functions of an
   *  end; null for the instruction with which a story begins that has no key. */
  const look = (cycle, at, targets, isTaken) => {
    const found = reasons(wires.load(history.stateAt(cycle)), targets), { nets, ends } = found, isOnWay = nets.map(n => !n.quiet && isTaken === null);
    for (const end of ends) if (isTaken?.(end)) for (const i of end.places) isOnWay[i] = !nets[i].quiet;
    nets.forEach(({ quiet, needs }, i) => { isOnWay[i] ||= !quiet && needs.some(n => isOnWay[n]); });
    const carried = [...nets.keys()].filter(i => isOnWay[i]);
    const conducting = new Set(carried.flatMap(i => nets[i].on)), cells = new Set();
    for (const fet of carried.flatMap(i => [...nets[i].on, ...nets[i].off])) {
      const { cell } = circuit.whereIs(fet);
      if (cell !== undefined) cells.add(cell);                 // else it is in a memory block
    }
    conducting.forEach(fet => transistors.add(fet));
    cells.forEach(cell => gates.add(cell));
    links.unshift({ cycle, at, found, carried, gates: cells.size, transistors: conducting.size });
    return ends.filter(end => end.places.some(i => !nets[i].quiet));
  };

  // Backwards in time, so that it is known of every instruction which of its bits were needed.
  const wanted = new Map([[way.last, way.lastTargets(story)]]);
  const isKey = end => end.kind === "flipflop" && end.name === "k2" && end.bit === press?.key;
  for (const [id, takes] of [...way.takes].sort(([a], [b]) => b - a)) {
    const begins = id === way.first, isTaken = begins ? (press ? isKey : null) : end => takes.some(t => isPartOf(end, t));
    const needed = look(graph.cycle(id), graph.at(id), wanted.get(id) ?? way.allBits(id), isTaken);
    for (const t of takes) wanted.set(t.from, [...wanted.get(t.from) ?? [], ...way.targetsOf(t, needed.filter(end => isPartOf(end, t)))]);
  }
  if (press) {
    look(press.down + 1, null, [{ flipflop: "k2", bit: press.key }], end => end.name === "k1");
    look(press.down, null, [{ flipflop: "k1", bit: press.key }], end => end.name === `key[${press.key}]`);
  }
  const end = graph.cycle(way.last) + 1;
  return { instructions: way.takes.size, gates: gates.size, transistors: transistors.size, cycles: end - links[0].cycle, links };
}

/** Does an end of reasons() belong to what an instruction took over? */
function isPartOf(end, { register, address, size }) {
  if (register !== undefined) return end.kind === "register" && end.register === register;
  if (address !== undefined) return end.kind === "ram" && end.address >= address && end.address < address + size;
  return end.kind === "flipflop" && end.name === "pc";
}

/** The instructions on the way of a story. A story names some of them: those of its steps and,
 *  in `via`, those between two steps. Here the others are found that lie in between.
 *
 *  Instructions are named by their ids in graph.mjs, which grow with time.
 *    last, first   the one that stored the pixel, and the one that read the key
 *    press         the key press, or null
 *    takes         id -> what it took over: [{ from, register } or { from, address, size } or
 *                  { from }]. from: the instruction that had left it. The last one is the place
 *                  in the program: `from` is a branch or a call that led there */
class Way {
  constructor(history, story) {
    this.graph = graphOf(history);
    this.program = programOf(history.image);
    this.press = story.steps.at(-1).press ?? null;
    this.takes = new Map();
    const [last, ...stops] = this.stops(story);
    this.last = last;
    this.takes.set(last, []);
    this.first = stops.reduce((at, stop) => this.goOn(at, stop), last);
  }

  /** What the story names, the latest first. */
  stops({ steps }) {
    const idAt = cycle => this.graph.lastBefore(cycle + 1);
    return steps.flatMap(({ kind, via, chain, exit, cycle, seen }) => [
      ...via.map(place => idAt(place.cycle)),
      // A step can stand for several repeats, and the story can go on from any of them.
      ...chain.length > 0 ? chain.slice(0, (exit?.index ?? 0) + 1) : [idAt(kind === "key" ? seen : cycle)],
    ]);
  }

  /** From an instruction on the way to the next thing that the story names. Returns the
   *  instruction from which it goes on. */
  goOn(at, stop) {
    const { graph, program } = this, isSame = graph.instanceOf(stop) === graph.instanceOf(at);
    if (stop === at) return at;
    if ((!isSame || this.readsOutside(stop)) && this.findNumbers(at, stop)) return stop;
    if (isSame) return at;                                  // the question is why this statement ran at all; the next stop has the answer
    for (let call = graph.callOf(at); call !== null && call >= stop; call = graph.callOf(at)) at = this.cameFrom(at, call);
    if (graph.instanceOf(at) === graph.instanceOf(stop)) return at;
    const branch = graph.branchesOf(graph.instanceOf(stop)).findLast(b => !program.isInner(graph.at(b.id)));
    return this.cameFrom(at, branch ? branch.id : stop);
  }

  /** The program was at this instruction because of a branch or a call. */
  cameFrom(at, from) {
    this.takes.get(at).push({ from });
    this.takes.set(from, []);
    return from;
  }

  /** Does an instruction read the keys, the time or a table? */
  readsOutside(id) {
    const offset = this.graph.address(id) - RAM_BASE;
    return this.program.code[this.graph.at(id)].isLoad && !(offset >= 0 && offset < RAM_BYTES);
  }

  /** Finds all instructions through which a number went from `stop` to `at`. Returns false if
   *  there are none. */
  findNumbers(at, stop) {
    const { graph, program: { runtime } } = this, known = new Map(), found = [];
    const arrives = id => {                                 // does something from `stop` arrive at this instruction?
      if (id === stop) return true;
      if (known.has(id)) return known.get(id);
      const isRoutine = runtime[graph.at(id)], links = isRoutine ? this.routine(id) : new Map([[id, this.sources(id, stop)]]);
      const [begin] = links.keys();
      const outside = [...links.values()].flat().filter(({ from }) => from < begin || !isRoutine);
      const good = outside.filter(({ from }) => from === stop || from > stop && this.isInside(from, id) && arrives(from));
      for (const i of links.keys()) known.set(i, good.length > 0);
      if (good.length > 0) for (const [i, list] of links) found.push([i, list.filter(link => good.includes(link) || !outside.includes(link))]);
      return good.length > 0;
    };
    if (!arrives(at)) return false;
    for (const [id, links] of found) this.takes.set(id, [...this.takes.get(id) ?? [], ...links]);
    if (!this.takes.has(stop)) this.takes.set(stop, []);
    return true;
  }

  /** Only the statement itself and what merely hands on: everything else would be named by
   *  the story. */
  isInside(from, id) {
    const { graph, program: { handsOn, runtime } } = this, at = graph.at(from);
    return handsOn[at] || runtime[at] || graph.instanceOf(from) === graph.instanceOf(id);
  }

  /** The registers that an instruction read. */
  registers(id) {
    const { rs1, rs2 } = this.program.code[this.graph.at(id)];
    return [rs1, rs2].map((register, i) => ({ from: holdsValues(register) ? this.graph.registerSource(id, i + 1) : -1, register })).filter(({ from }) => from >= 0);
  }

  /** Everything that an instruction could have taken over. */
  sources(id, stop) {
    const { graph, program } = this, { isLoad, size } = program.code[graph.at(id)], address = graph.address(id), list = this.registers(id);
    if (isLoad && program.memoryAt(address) === null) {     // from the stack
      for (let b = 0; b < size; b++) list.push({ from: graph.byteSource(id, b), address: address + b, size: 1 });
    } else if (isLoad && program.code[graph.at(stop)].isStore) {
      const first = graph.address(stop), length = program.code[graph.at(stop)].size;
      if (first < address + size && address < first + length) list.push({ from: stop, address, size });
    }
    // Tests in the middle of a statement, like `x = a and b`: they let this instruction run, or
    // they chose which number it found in a register.
    if (!program.handsOn[graph.at(id)]) {
      for (const { id: branch, joined } of graph.branchesOf(graph.instanceOf(id)).filter(b => b.id < id)) {
        if (id < joined) list.push({ from: branch });
        else list.push(...this.registers(id).filter(({ from }) => from < joined).map(({ register }) => ({ from: branch, register })));
      }
    }
    return list.filter(({ from }) => from >= 0);
  }

  /** The run of a routine for * or / that an instruction belongs to: id -> what it took over. */
  routine(id) {
    const { graph, program: { runtime, code } } = this, links = new Map(), isRuntime = i => i !== null && runtime[graph.at(i)];
    let first = id, branch = null;
    while (isRuntime(graph.previous(first))) first = graph.previous(first);
    for (let i = first; isRuntime(i); i = graph.next(i)) {
      links.set(i, [...this.registers(i), ...branch === null ? [] : [{ from: branch }]]);
      if (code[graph.at(i)].isBranch) branch = i;
    }
    return links;
  }

  // ---------------------------------------------------------------- which bits

  /** The bits that the story is about. */
  lastTargets({ steps: [{ place }], subject }) {
    const store = this.last;
    if (!place.pixel) return this.allBits(store);
    const { x, y } = subject, address = RAM_BASE + LINE_BYTES * y + Math.floor(x / PIXELS_PER_BYTE), low = 2 * (x % PIXELS_PER_BYTE);
    return [{ ram: address, bit: low }, { ram: address, bit: low + 1 }];
  }

  /** The bits that an instruction had to leave for a later one: ends are those that this one
   *  needed of what it took over. */
  targetsOf({ from, register }, ends) {
    if (ends.length === 0 || this.leavesPlace(from)) return this.allBits(from);
    return ends.map(({ address, bit }) => register !== undefined ? { register, bit } : { ram: address, bit });
  }

  leavesPlace(id) {
    const { name, isBranch } = this.program.code[this.graph.at(id)];
    return isBranch || name === "jal" || name === "jalr" || name === "wfi";
  }

  /** All bits that an instruction left: of its register, of what it stored, or of the place
   *  where the program went on. There only those count that would be different otherwise: if a
   *  branch had gone the other way, or without a call. */
  allBits(id) {
    const { graph, program } = this, at = graph.at(id), { rd, isStore, size, imm, name } = program.code[at];
    const bits = (word, target) => Array.from({ length: 32 }, (_, bit) => bit).filter(bit => word >>> bit & 1).map(target);
    if (isStore) return bits(2 ** (8 * size) - 1, bit => ({ ram: graph.address(id), bit }));
    if (!this.leavesPlace(id)) return bits(-1, bit => ({ register: rd, bit }));
    const next = WORD * (at + 1), other = name === "jalr" ? WORD * graph.at(graph.next(id)) : name === "wfi" ? WORD * at : WORD * at + imm;
    return bits(next ^ other, bit => ({ flipflop: "pc", bit }));
  }
}
