// Two worlds: what happened, and what would have happened if one thing had been different
// (docs/WHY.md, section 9).
//
//   const chip = { circuit, module };                     see wires.mjs
//   const worlds = new Worlds(history, { press: presses(history)[7] }, chip);
//   worlds.firsts()             the first wire, instruction, variable and pixel that differ
//   worlds.curve()              how much differs, from the first cycle after the press until now
//   worlds.reunion()            when the worlds became the same again, if they did
//   worlds.tick(cycle)          what both did in one tick: where the ways part and meet again
//   const both = worlds.at(cycle);     both worlds at one moment, ready to go on side by side
//   both.nets()                 every net of the chip that differs
//   both.variables()            every variable that differs
//
// World a is the recorded history. World b is the same run with one change: a key press that
// was never made, or another key in its place. It can also be any other change that replay()
// in history.mjs knows, like a store that did not happen. All later key presses are the same
// in both.
//
// The state "in cycle n" is the state before cycle n, and the nets of cycle n are what
// settles from it. Instructions are numbered by their place in the program memory,
// address / 4. Runs in node and in a web worker.

import { Machine, RAM_BASE, RAM_BYTES, SCREEN_BYTES, TICK_CYCLES, TONE } from "../emu/machine.mjs";
import { beginOf, changedKeys, FIRST_CYCLE, History, replay } from "./history.mjs";
import { programOf } from "./program.mjs";
import { FLOATING, VDD, Wires } from "./wires.mjs";

export { chain, COUNTED } from "./chain.mjs";

const SNAPSHOT_EVERY = 2 ** 20;                  // cycles, of world b
const POINTS = 80;                               // of the curve
const WAKES = TICK_CYCLES - 1;                   // the last cycle of a tick, in which a sleeping program wakes up
const SP = 2, T0 = 5;                            // registers. Multiplying and dividing return through t0 (lang/runtime.mjs)
const WORD = 4, PIXELS_PER_BYTE = 4, BYTES_PER_LINE = 32;
const NOWHERE = -1;                              // see join in program.mjs
const NO_INSTRUCTION = { rd: 0, size: 0 };       // behind the end of the program. It stops the machine
const FLIPFLOPS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];
const WORLDS = ["a", "b"];

const startOfTick = cycle => cycle - (cycle - FIRST_CYCLE) % TICK_CYCLES;

/** Number of ones in a word. */
function ones(x) {
  x -= x >>> 1 & 0x55555555;
  x = (x & 0x33333333) + (x >>> 2 & 0x33333333);
  return Math.imul(x + (x >>> 4) & 0x0F0F0F0F, 0x01010101) >>> 24;
}

/** What stands at an address of the RAM, or in TONE. 0 for all other places. */
function read(machine, address, size, signed = false) {
  if (address === TONE) return machine.toneP;
  const offset = address - RAM_BASE;
  if (offset < 0 || offset >= RAM_BYTES) return 0;
  if (size === 4) return machine.ramS32[offset >>> 2];
  if (size === 2) return (signed ? machine.ramS16 : machine.ram16)[offset >>> 1];
  return (signed ? machine.ramS8 : machine.ram8)[offset];
}

// -------------------------------------------------------------- the worlds

export class Worlds {
  /** change: { press, instead }, press being an entry of presses(history) and instead null or
   *  the number of another key; or another change as in replay().
   *  chip: { circuit, module }, the Circuit of wires.mjs and the compiled build/gates.wasm.
   *  Only what is about nets needs it. */
  constructor(history, change, chip = null) {
    Object.assign(this, { history, change, chip });
    this.program = programOf(history.image);
    this.changes = [change].flat();
    this.from = beginOf(change);                             // the first cycle that is different
    // From this cycle on world b differs only by its state and its keys.
    this.settled = Math.max(...this.changes.map(c => c.press ? c.press.down : beginOf(c) + 1));
    this.keysOfB = changedKeys(history, this.changes.filter(c => c.press));
    this.snapshots = [];                                     // of world b, one for every second from there on
  }

  /** The wires of both worlds, and which bits of the words of engine G are nets. */
  get wires() {
    if (!this.chip) throw new Error("the constructor of Worlds did not get the chip, so nothing is known about its nets");
    if (!this.ownWires) {
      const { circuit, module } = this.chip, a = new Wires(circuit, module), b = new Wires(circuit, module);
      const isNet = new Uint32Array(a.words.length);
      for (let n = VDD + 1; n < a.netWord.length; n++) isNet[a.netWord[n]] |= 1 << a.netBit[n];
      this.ownWires = { a, b, isNet };
    }
    return this.ownWires;
  }

  /** The key pads of a world during a cycle. */
  keys(world, cycle) {
    return world === "a" ? this.history.keysAt(cycle) : this.keysOfB(cycle);
  }

  /** Both worlds in the state before a cycle. */
  at(cycle) {
    return new Both(this, this.run("a", cycle), this.run("b", cycle));
  }

  /** One world in the state before a cycle: { machine, advanceTo(cycle) }, with a machine of
   *  engine E. */
  run(world, cycle) {
    const { history, change, from, settled } = this, keys = c => this.keys(world, c);
    if (cycle > history.cycle) throw new RangeError(`the worlds go up to cycle ${history.cycle}, not to ${cycle}`);
    let machine, follow = c => history.follow(machine, c, keys);
    if (world === "a") {
      machine = history.stateAt(cycle);
    } else if (cycle < settled) {
      const run = replay(history, change, Math.min(cycle, from));
      machine = run.machine;
      follow = c => run.advanceTo(c);
    } else {
      machine = new Machine(history.image);
      machine.restore(this.snapshotBefore(cycle));
      machine.setKeys(keys(machine.cycle));
    }
    const advanceTo = c => {
      if (machine.cycle < c) follow(c);
      if (machine.cycle < c) this.standStill(machine, c, keys);
    };
    advanceTo(cycle);
    return { machine, advanceTo };
  }

  /** The latest snapshot of world b that is not after a cycle. */
  snapshotBefore(cycle) {
    const { snapshots, settled } = this;
    if (snapshots.length === 0) {
      const { machine, advanceTo } = replay(this.history, this.change, this.from);
      advanceTo(settled);
      snapshots.push(machine.snapshot());
    }
    while (snapshots.at(-1).cycle + SNAPSHOT_EVERY <= cycle) {
      const { machine, advanceTo } = this.run("b", snapshots.at(-1).cycle);
      advanceTo(machine.cycle + SNAPSHOT_EVERY);
      snapshots.push(machine.snapshot());
    }
    return snapshots.findLast(s => s.cycle <= cycle);
  }

  /** The program has stopped. Time, sound and key synchronisers go on. */
  standStill(machine, cycle, keys) {
    while (machine.cycle < cycle) {
      const next = Math.min(cycle, this.history.nextEvent(machine.cycle)), n = next - machine.cycle;
      machine.advanceTone(n);
      machine.advance(n);
      machine.setKeys(keys(next));
    }
  }

  /** World b up to a cycle as a History of its own. So the game can go on from there, and
   *  world b can be asked why. Only for changes of keys: a History knows no others. */
  historyOfB(cycle) {
    if (this.changes.some(c => !c.press)) throw new Error("only a change of keys can become a history of its own");
    const { history } = this, other = new History(history.image, { snapshotEvery: history.snapshotEvery, start: history.stateAt(history.first) });
    for (const [event] of history.keyEvents.filter(([event]) => event < cycle)) {
      other.advance(event - other.cycle);
      other.setKeys(this.keysOfB(event));
    }
    other.advance(cycle - other.cycle);
    return other;
  }

  // ---------------------------------------------------------------- how it grows

  /** What differs first: { wire, read, instruction, variable, variables, pixel }. Each has the
   *  cycle in which it happened, or is null if it has not happened up to now.
   *    wire         { cycle, bits }: the pads or the bits of the state that differ first, named
   *                 as in both.bits()
   *    read         { cycle, at }: the first instruction that came to another number
   *    instruction  { cycle, at, a, b }: the last one that both carried out before the ways part,
   *                 and where each world goes from there, or null if it stops
   *    variable     { cycle, by, name, index, address, a, b }: the first global variable that has
   *                 another value and keeps on having one until both programs sleep, with the
   *                 values just after this cycle. by: { a, b }, the instructions with which the
   *                 worlds wrote it in this cycle, null for a world that did not
   *    variables    all variables that differ then, in the order in which it began. The first
   *                 one is often only a copy of the keys
   *    pixel        { cycle, by, x, y, address, a, b }: the same for a pixel, with its colours
   *  Why only what still differs when both programs sleep? While they work, one can be ahead
   *  of the other without anything being different in the end. */
  firsts() {
    const { history, from } = this, end = this.reunion() ?? history.cycle;
    const wire = [from, Math.min(from + 1, end)].map(cycle => ({ cycle, bits: this.at(cycle).bits() })).find(({ bits }) => bits.length > 0) ?? null;
    const found = { wire, read: null, instruction: null, variable: null, variables: [], pixel: null };

    const both = this.at(from), { a, b } = both;
    while (!found.instruction && both.worksBefore(end)) {
      const { cycle, a: x, b: y } = both.step();             // the same instruction, or null if both programs have stopped
      if (x?.value !== y?.value || x?.address !== y?.address) found.read ??= { cycle, at: x.at };
      if (a.pc !== b.pc || a.halted !== b.halted) {
        const [toA, toB] = [a, b].map(machine => machine.halted ? null : machine.pc >>> 2);
        found.instruction = { cycle, at: x.at, a: toA, b: toB };
      }
    }

    const calm = this.at(from);
    for (let last = from; !(found.variable && found.pixel) && calm.goToRest(end); last = calm.cycle) {
      if (!found.variable) found.variables = this.beginnings(last, calm.cycle, calm.variables());
      found.variable ??= found.variables[0] ?? null;
      found.pixel ??= this.beginnings(last, calm.cycle, calm.pixels())[0] ?? null;
    }
    return found;
  }

  /** For variables or pixels that are the same in both worlds in cycle `from` and differ in
   *  cycle `to`: when that began, by which instructions, and the values then. The earliest
   *  one comes first. */
  beginnings(from, to, places) {
    const both = this.at(from), { a, b } = both, since = new Map(), atByte = new Map();
    for (const place of places) {
      for (let k = 0; k < both.sizeOf(place); k++) atByte.set(place.address + k, [...atByte.get(place.address + k) ?? [], place]);
    }
    while (places.length > 0 && both.worksBefore(to)) {
      const did = both.step(), touched = new Map();          // place -> the instructions that wrote it
      for (const world of WORLDS) {
        for (let k = 0; did[world]?.address && k < did[world].size; k++) {
          for (const place of atByte.get(did[world].address + k) ?? []) touched.set(place, { a: null, b: null, ...touched.get(place), [world]: did[world].at });
        }
      }
      for (const [place, by] of touched) {
        const x = both.look(a, place), y = both.look(b, place);
        if (x === y) since.delete(place);
        else if (!since.has(place)) since.set(place, { cycle: did.cycle, by, a: x, b: y });
      }
    }
    return places.map(place => ({ ...place, ...since.get(place) })).sort((x, y) => x.cycle - y.cycle);
  }

  /** How much differs at about eighty moments, spaced evenly on a logarithmic axis from one
   *  cycle after `origin` until now: [{ cycle, after, wires, peak, registers, memory, pixels }].
   *  origin is the cycle of the change or a later one, like that in which the program read the
   *  key: a key press can lie idle until the next tick, up to 16384 cycles.
   *    after       cycles since `origin`
   *    wires       wires between the gates, that is nets of build/netlist.json
   *    peak        the most wires that differed at one time, now or in an earlier cycle of this
   *                tick in which one of the programs worked. Nearly every moment falls into
   *                their sleep, when few wires differ. The peak says how many did before
   *    registers   bits of the registers
   *    memory      bits of the RAM, with the screen
   *    pixels      pixels of the screen */
  curve(origin = this.from) {
    const span = this.history.cycle - origin, both = this.at(origin), points = [];
    const moments = new Set(Array.from({ length: POINTS }, (_, k) => Math.round(span ** (k / (POINTS - 1)))));
    let peak = 0;
    for (const after of span > 0 ? moments : []) {
      const cycle = origin + after, tick = startOfTick(cycle);
      if (tick > both.cycle) {
        both.advanceTo(tick);
        peak = 0;
      }
      while (both.worksBefore(cycle)) {
        peak = Math.max(peak, both.countWires());
        both.step();
      }
      const wires = both.countWires();
      peak = Math.max(peak, wires);
      points.push({ cycle, after, wires, peak, ...both.amounts() });
    }
    return points;
  }

  /** The first cycle from which on both worlds are equal in every bit, or null if they still
   *  differ now. The machine is deterministic: once the state and all later key presses are the
   *  same, nothing can differ any more. So the cycle can be found by halving. */
  reunion() {
    const areEqual = cycle => this.at(cycle).bits().length === 0;
    let low = Math.max(this.settled, this.keysAgreeFrom()), high = this.history.cycle;
    if (low > high || !areEqual(high)) return null;
    while (low < high) {
      const middle = Math.floor((low + high) / 2);
      if (areEqual(middle)) high = middle; else low = middle + 1;
    }
    return low;
  }

  /** From this cycle on the key pads are the same in both worlds. Infinity if they still differ. */
  keysAgreeFrom() {
    const { keyEvents } = this.history;
    const last = keyEvents.findLastIndex(([cycle]) => this.keys("a", cycle) !== this.keys("b", cycle));
    return last < 0 ? this.from : keyEvents[last + 1]?.[0] ?? Infinity;
  }

  // ---------------------------------------------------------------- one tick, side by side

  /** What both worlds did in the tick that contains a cycle, side by side:
   *  { from, to, a, b, stretches }
   *    from, to    its cycles, without `to`
   *    a, b        the instructions that a world carried out:
   *                [{ cycle, at, line, register, address, value, differs }]
   *                line: the source line, 0 for the start of the program. Multiplying and
   *                dividing count to the line that needs them
   *                register or address: where it wrote to, else 0, and the value that it wrote
   *                differs: the other world was somewhere else, or came to another number
   *    stretches   [{ together, a: [from, to], b: [from, to] }], ranges of places in the lists
   *                a and b, without `to`. In a stretch together both carry out the same
   *                instructions, maybe at different times. In a stretch apart each goes its own
   *                way, or one does nothing. The ways part at the last instruction before it,
   *                and meet again at the first one after it
   *  The two ways of a branch meet where they must, whatever happens in between: at the first
   *  instruction that lies on every way from there to the end of the function, or behind the
   *  call of the function. Worlds that begin the tick at different places in the program, or
   *  lose each other in it, meet at its end if they go to sleep in the same place. */
  tick(cycle) {
    const { program: { runtime, debug }, history } = this, from = startOfTick(cycle), to = Math.min(from + TICK_CYCLES, history.cycle);
    const both = this.at(from), tick = { from, to, a: [], b: [] }, lines = {};
    // In case the tick begins in the middle of a multiplication.
    for (const world of WORLDS) lines[world] = debug.line[(both[world].regs[T0] >>> 2) - 1];
    while (both.worksBefore(to)) {
      const did = both.step();
      for (const world of WORLDS) {
        if (did[world] === null) continue;
        const { at, register, address, value } = did[world];
        if (!runtime[at]) lines[world] = debug.line[at];
        tick[world].push({ cycle: did.cycle, at, line: lines[world], register, address, value, differs: true });
      }
    }
    tick.stretches = this.align(tick.a, tick.b);
    for (const { a, b } of tick.stretches.filter(s => s.together)) {
      for (let i = a[0], k = b[0]; i < a[1]; i++, k++) {
        const x = tick.a[i], y = tick.b[k];
        x.differs = y.differs = x.address !== y.address || x.value !== y.value;
      }
    }
    return tick;
  }

  /** The stretches of tick(). */
  align(a, b) {
    const { code, join } = this.program, stretches = [];
    let i = 0, k = 0;
    const goOn = (together, toI, toK) => {
      if (toI > i || toK > k) stretches.push({ together, a: [i, toI], b: [k, toK] });
      [i, k] = [toI, toK];
    };
    while (i < a.length || k < b.length) {
      let n = 0;
      while (i + n < a.length && k + n < b.length && a[i + n].at === b[k + n].at) n++;
      goOn(true, i + n, k + n);
      const goal = n > 0 ? join[a[i - 1].at] : NOWHERE;
      const [toI, toK] = [reach(code, a, i, goal), reach(code, b, k, goal)];
      if (n > 0 && toI < a.length && toK < b.length && a[toI].at === b[toK].at) {
        goOn(false, toI, toK);
      } else {
        const isSamePlace = i < a.length && k < b.length && a.at(-1).at === b.at(-1).at && code[a.at(-1).at].name === "wfi";
        goOn(false, a.length - isSamePlace, b.length - isSamePlace);
        goOn(true, a.length, b.length);
      }
    }
    return stretches;
  }
}

/** The first place from i on where a run arrives at the instruction `goal` or has left the
 *  function that it is in at i. */
function reach(code, run, i, goal) {
  for (let depth = 0; i < run.length; i++) {
    if (depth < 0 || depth === 0 && run[i].at === goal) break;
    const { name, rd } = code[run[i].at] ?? NO_INSTRUCTION;
    if (name === "jal" && rd > 0) depth++;
    if (name === "jalr") depth--;                            // in Pane that is always the end of a function
  }
  return i;
}

// ------------------------------------------------------------- one moment

/** Both worlds at one moment. a and b are machines of engine E in the state before cycle
 *  `cycle`, and must not be changed from outside. */
class Both {
  constructor(worlds, a, b) {
    Object.assign(this, { worlds, runs: [a, b], a: a.machine, b: b.machine });
  }

  get cycle() {
    return this.a.cycle;
  }

  /** Both go on to the state before a later cycle. */
  advanceTo(cycle) {
    for (const run of this.runs) run.advanceTo(cycle);
  }

  // ---- what they do

  /** Is there something to do before cycle `end`? Skips the time in which both programs sleep. */
  worksBefore(end) {
    const { a, b } = this;
    if (this.sleeps(a) && this.sleeps(b)) this.advanceTo(Math.min(end, this.cycle + WAKES - a.time % TICK_CYCLES));
    return this.cycle < end;
  }

  /** Does a program do nothing in this cycle, because it waits for the tick or has stopped? */
  sleeps(machine) {
    return machine.halted === 1 || this.isAtRest(machine) && machine.time % TICK_CYCLES !== WAKES;
  }

  /** Has a program done its work for this tick, or come to its end? */
  isAtRest({ halted, pc }) {
    return halted === 1 || this.worlds.program.code[pc >>> 2]?.name === "wfi";
  }

  /** Goes on to the next last cycle of a tick in which both programs are at rest. Returns
   *  false if there is none up to cycle `end`. */
  goToRest(end) {
    const { a, b } = this;
    do {
      const next = this.cycle + (WAKES - a.time % TICK_CYCLES || TICK_CYCLES);
      if (next > end) return false;
      this.advanceTo(next);
    } while (!this.isAtRest(a) || !this.isAtRest(b));
    return true;
  }

  /** Runs one cycle and returns { cycle, a, b }: what each world did in it, or null for one
   *  that slept. { at, register, address, size, value }: the instruction, the register or the
   *  address in memory that it wrote to, else 0, and what stands there now. */
  step() {
    const did = { cycle: this.cycle };
    for (const world of WORLDS) {
      const { pc, regs } = this[world], at = pc >>> 2, { rd, rs1, imm, size, isStore } = this.worlds.program.code[at] ?? NO_INSTRUCTION;
      did[world] = this.sleeps(this[world]) ? null : { at, register: Math.max(rd, 0), address: isStore ? regs[rs1] + imm >>> 0 : 0, size, value: 0 };
    }
    this.advanceTo(this.cycle + 1);
    for (const world of WORLDS) {
      const d = did[world];
      if (d) d.value = d.address ? read(this[world], d.address, d.size) : this[world].regs[d.register];
    }
    return did;
  }

  // ---- what differs

  /** Every net of the chip that has another value in the two worlds in this cycle: { a, b },
   *  the numbers of the nets that are high only in world a, and only in world b. The values
   *  are the settled ones, or with late: true those just after the clock edge that ends the
   *  cycle. A node that is cut off in one of the worlds does not count: nobody knows its value. */
  nets({ late = false } = {}) {
    const { wires } = this.worlds, found = { a: [], b: [] };
    const [a, b] = WORLDS.map(world => late ? wires[world].load(this[world]).edge() : wires[world].load(this[world]).values);
    a.forEach((value, net) => {
      if (value !== b[net] && value !== FLOATING && b[net] !== FLOATING) found[value === 1 ? "a" : "b"].push(net);
    });
    return found;
  }

  /** How many wires between the gates differ in this cycle. */
  countWires() {
    const { a, b, isNet } = this.worlds.wires;
    a.loadOutside(this.a);
    b.loadOutside(this.b);
    return isNet.reduce((sum, bits, w) => sum + ones((a.words[w] ^ b.words[w]) & bits), 0);
  }

  /** How much of the state differs: { registers, memory, pixels }. The first two count bits.
   *  The memory includes the screen, where every pixel has two of them. */
  amounts() {
    const { a, b } = this, count = { registers: 0, memory: 0, pixels: 0 };
    a.regs.forEach((v, r) => { count.registers += ones(v ^ b.regs[r]); });
    a.ram.forEach((v, i) => {
      const different = v ^ b.ram[i];
      count.memory += ones(different);
      if (i < SCREEN_BYTES / WORD) count.pixels += ones((different | different >>> 1) & 0x55555555);
    });
    return count;
  }

  /** All pads and bits of the state that differ, named like the ends in gates.mjs:
   *  { kind: "pad", name }, { kind: "flipflop", name, bit }, { kind: "register", register, bit },
   *  { kind: "ram", address, bit }. */
  bits() {
    const { a, b } = this, list = [];
    const compare = (x, y, nameOf) => {
      for (let different = x ^ y, bit = 0; different !== 0; different >>>= 1, bit++) if (different & 1) list.push(nameOf(bit));
    };
    compare(a.keys, b.keys, bit => ({ kind: "pad", name: `key[${bit}]` }));
    for (const name of FLIPFLOPS) compare(a[name], b[name], bit => ({ kind: "flipflop", name, bit }));
    a.regs.forEach((v, register) => compare(v, b.regs[register], bit => ({ kind: "register", register, bit })));
    a.ram8.forEach((v, i) => compare(v, b.ram8[i], bit => ({ kind: "ram", address: RAM_BASE + i, bit })));
    return list;
  }

  /** The pixels that differ, with both colours, 0 to 3: [{ x, y, address, a, b }] */
  pixels() {
    const { a, b } = this, list = [];
    for (let i = 0; i < SCREEN_BYTES; i++) {
      if (a.ram8[i] === b.ram8[i]) continue;
      for (let k = 0; k < PIXELS_PER_BYTE; k++) {
        const place = { x: i % BYTES_PER_LINE * PIXELS_PER_BYTE + k, y: Math.floor(i / BYTES_PER_LINE), address: RAM_BASE + i };
        const [inA, inB] = [this.look(a, place), this.look(b, place)];
        if (inA !== inB) list.push({ ...place, a: inA, b: inB });
      }
    }
    return list;
  }

  /** The global variables that differ, with both values: [{ name, index, address, a, b }].
   *  index is null for a single variable. The screen is left out: see pixels(). */
  variables() {
    const { a, b } = this, list = [];
    for (const { name, addr, elem, count, array } of this.worlds.program.globals.filter(g => g.addr >= RAM_BASE + SCREEN_BYTES)) {
      for (let index = 0; index < count; index++) {
        const place = { name, index: array ? index : null, address: addr + index * elem };
        const [inA, inB] = [this.look(a, place), this.look(b, place)];
        if (inA !== inB) list.push({ ...place, a: inA, b: inB });
      }
    }
    return list;
  }

  /** The local variables that differ, with both values: [{ fn, name, a, b }], fn being the
   *  function. They can only be compared if both worlds stand at the same instruction at the
   *  same depth of calls; else the list is empty. */
  locals() {
    const { a, b, worlds: { program } } = this, at = a.pc >>> 2;
    if (a.pc !== b.pc || a.regs[SP] !== b.regs[SP] || at >= program.count) return [];
    return program.localsAt(at).map(({ fn, name, reg, stack }) => {
      const [inA, inB] = [a, b].map(machine => reg !== null ? machine.regs[reg] : read(machine, machine.regs[SP] + stack, WORD));
      return { fn, name, a: inA, b: inB };
    }).filter(local => local.a !== local.b);
  }

  /** What stands in a place of the memory: a pixel, or an element of a global variable. */
  look(machine, { address, x }) {
    if (x !== undefined) return read(machine, address, 1) >>> 2 * (x % PIXELS_PER_BYTE) & 3;
    const { symbol } = this.worlds.program.memoryAt(address);
    return read(machine, address, symbol.elem, symbol.signed);
  }

  /** How many bytes such a place takes up. */
  sizeOf({ address, x }) {
    return x !== undefined ? 1 : this.worlds.program.memoryAt(address).symbol.elem;
  }
}
