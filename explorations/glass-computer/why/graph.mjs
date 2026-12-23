// Which executed statement used what which other one had written (docs/WHY.md, 2 and 3).
//
//   const graph = graphOf(history);
//   const id = graph.lastBefore(cycle);           the last instruction before a cycle
//   graph.reads(instance, roots)                  what a statement used from outside
//   graph.openBranches(instance)                  the tests that decided that it ran
//
// The unit is the statement instance: one execution of one statement. For if, while and for
// it is one evaluation of the test. Every executed instruction has a number, its id, that
// grows with time. An instance is named by the id of its first instruction.
//
// Nothing is stored for good. A window of the history is run again in traced mode when
// something in it is needed, and the latest ones are kept.

import {
  BEFORE, FROM_KEYS, FROM_TABLE, FROM_TIME, KEYS, Machine, NONE, RAM_BASE, RAM_BYTES, RAM_WORDS, TIME, TONE, Trace,
} from "../emu/machine.mjs";
import { hasByte } from "./history.mjs";
import { holdsValues, NO_STATEMENT, programOf } from "./program.mjs";

const ALL = -1;                                  // all 32 bits
const SIGN = 1 << 31;
export const BITS_OF = { 1: 0xFF, 2: 0xFFFF, 4: ALL };      // all bits of an element of so many bytes
const SP = 2, T0 = 5, A0 = 10, A1 = 11;
const FIRST_CAPACITY = 2 ** 16;                  // entries of a trace, doubled when it is full
const KEPT_ENTRIES = 2 ** 20;                    // of all windows in memory together; an entry takes about 100 bytes
const KEPT_WINDOWS = 2;                          // but so many at least, for a program that never sleeps
const REMEMBERED = 2 ** 14;                      // results of smaller questions
const FLIP_CYCLES = 2 ** 18;                     // a test with a function that takes longer than this counts as decisive
const OPEN = -1;                                 // the instance goes on after the end of the window
const NO_REGION = -1, OLDER = -2;                // no test around; not known in this window

/** The bits of a number up to its highest 1: what can influence these bits of a sum. */
const upTo = mask => mask === 0 ? 0 : 0xFFFFFFFF >>> Math.clz32(mask) | 0;
/** Which bits of x say whether it is zero? If it is, all of them do. If not, its ones: each of them is enough. */
const tellZero = x => x === 0 ? ALL : x;

/** The bytes from an address on that have bits in the mask, counted from the start of the RAM. */
const bytesOf = (address, mask) => [0, 1, 2, 3].filter(b => mask >>> 8 * b & 0xFF).map(b => address - RAM_BASE + b);

const graphs = new WeakMap();
export function graphOf(history) {
  if (!graphs.has(history)) graphs.set(history, new Graph(history));
  const graph = graphs.get(history);
  graph.catchUp();
  return graph;
}

// ------------------------------------------------------------- one window

/** A trace of one window, cut into statement instances and calls. */
class Window {
  constructor(program, history, k, trace) {
    this.k = k;
    this.until = history.windowEnd(k);
    this.trace = trace;
    this.program = program;
    this.count = trace.count;
    const { count } = this;
    this.instance = new Int32Array(count);       // the first instruction of its instance, as far as this window can tell
    this.last = new Int32Array(count).fill(OPEN);       // for the first instruction of an instance: the last one
    this.region = new Int32Array(count).fill(OLDER);    // for the first instruction of an instance: the innermost region it lies in
    this.regions = [];                           // { branch, join, haveMet, below }: from a test to the place where its ways meet again
    this.frame = new Int32Array(count);          // the call it belongs to, a place in frames
    this.frames = [];
    this.previousStore = new Int32Array(count).fill(NONE);     // for a store: the one before it to the same word
    this.lastStore = new Int32Array(RAM_WORDS).fill(NONE);
    this.sleeps = [];                            // where the program had slept until a tick
    this.cut(history.snapshots[k]);
  }

  at(i) {
    return this.trace.pc[i] >>> 2;
  }

  /** A call that this window sees. older: null if it begins here; else it was the call
   *  number `older`, counted from the innermost one, when the window began. */
  newFrame(first, call, older) {
    const frame = {
      number: this.frames.length, first, call, older,
      open: first,                               // the instance that is running
      stmt: null, at: -1,                        // its statement, the last instruction in the program,
      final: first,                              // and in the trace
      region: older === null ? NO_REGION : OLDER,
      end: OPEN,                                 // the instruction that returns from it
      firstStmt: null, firstAt: -1,              // the first instruction seen that belongs to a statement
    };
    this.frames.push(frame);
    return frame;
  }

  /** start: the state in which the window begins. */
  cut(start) {
    const { count, trace, program, instance, regions } = this, { address } = trace;
    const { code, stmt, runtime, decides, join, enters, round } = program;
    let frame = this.newFrame(0, null, 0);
    if (count > 0 && runtime[this.at(0)]) {      // the window begins inside * or /, and t0 tells who needs it
      const caller = (start.regs[T0] >>> 2) - 1;
      Object.assign(frame, { stmt: stmt[caller], at: caller, firstStmt: stmt[caller], firstAt: caller + 1 });
    }
    const stack = [frame];
    for (let i = 0; i < count; i++) {
      const at = this.at(i), ins = code[at];
      if (ins.isStore && address[i] !== TONE) {
        const word = address[i] - RAM_BASE >>> 2;
        this.previousStore[i] = this.lastStore[word];
        this.lastStore[word] = i;
      }
      if (ins.name === "wfi") this.sleeps.push(i);
      this.frame[i] = frame.number;
      if (runtime[at]) {                         // part of the statement that multiplies or divides
        instance[i] = frame.open;
        frame.final = i;
        continue;
      }
      while (frame.region >= 0 && this.isOver(regions[frame.region], at)) frame.region = regions[frame.region].below;
      if (round[at] !== NO_STATEMENT) {          // what was decided in the last round of a loop is over
        while (frame.region >= 0 && program.isWithin(this.tested(frame.region), round[at])) frame.region = regions[frame.region].below;
      }
      if (frame.stmt === null) {
        Object.assign(frame, { stmt: stmt[at], firstStmt: stmt[at], firstAt: at });
        this.region[frame.first] = frame.region;
      } else if (stmt[at] !== frame.stmt || at <= frame.at) {       // another statement, or the same one again
        this.last[frame.open] = frame.final;
        frame.open = i;
        frame.stmt = stmt[at];
        this.region[i] = frame.region;
      }
      instance[i] = frame.open;
      frame.at = at;
      frame.final = i;
      if (decides[at]) {
        // Of the branches of one test only the last one counts.
        const below = frame.region >= 0 && this.tested(frame.region) === stmt[at] ? regions[frame.region].below : frame.region;
        frame.region = regions.push({ branch: i, join: join[at], haveMet: false, below }) - 1;
      }
      if (enters[at] !== null) {
        frame = this.newFrame(i + 1, i, null);
        stack.push(frame);
      } else if (ins.name === "jalr") {
        this.last[frame.open] = frame.final;
        frame.end = i;
        const { older } = stack.pop();
        if (stack.length === 0) stack.push(this.newFrame(i + 1, null, older + 1));
        frame = stack.at(-1);
      }
    }
    this.stack = stack.reverse();                // the calls that are open at the end, innermost first
  }

  /** The statement whose test opened a region. */
  tested(region) {
    return this.program.stmt[this.at(this.regions[region].branch)];
  }

  /** Is a test over when the instruction at a place of the program comes? Then its two ways
   *  have met again. But that alone is not enough: in a loop that only a `break` can end, all
   *  ways lead to this `break`, and still it runs because of the `if` around it. */
  isOver(region, at) {
    region.haveMet ||= region.join === at;
    return region.haveMet && !this.program.isInBlock(at, this.at(region.branch));
  }
}

/** Runs windows again in traced mode. It writes into one large trace, again and again. */
class Tracer {
  constructor(history) {
    this.history = history;
    this.machine = new Machine(history.image);
    this.trace = new Trace(FIRST_CAPACITY);
  }

  /** What ran in window k, in a trace that is just as long as it has to be. */
  of(k) {
    const { history, machine } = this;
    this.trace.clear();
    machine.restore(history.snapshots[k]);
    machine.setKeys(history.keysAt(machine.cycle));
    history.follow(machine, history.windowEnd(k), undefined, n => {
      machine.runTraced(n, this.trace);
      if (this.trace.count === this.trace.capacity) this.trace = resized(this.trace, 2 * this.trace.capacity);
    });
    return resized(this.trace, this.trace.count);
  }
}

/** The same trace with room for another number of entries. */
function resized(trace, capacity) {
  const other = new Trace(capacity);
  for (const [name, value] of Object.entries(trace)) {
    if (ArrayBuffer.isView(value)) other[name].set(value.subarray(0, other[name].length));
    else if (name !== "capacity") other[name] = value;
  }
  return other;
}

// ----------------------------------------------------------- all windows

export class Graph {
  constructor(history) {
    this.history = history;
    this.program = programOf(history.image);
    this.span = history.snapshotEvery;           // no window has more instructions than cycles
    this.windows = new Map();                    // k -> Window, the one used last at the end
    this.kept = 0;
    this.tracer = new Tracer(history);
    this.branches = new Map();                   // see branchesOf() and flipped()
    this.flips = new Map();
  }

  /** The history may have gone on. Then a statement that was at work at its end has more
   *  instructions now. */
  catchUp() {
    if (this.until === this.history.cycle) return;
    this.until = this.history.cycle;
    this.branches.clear();
  }

  window(k) {
    const { windows, recent, history } = this;
    if (recent?.k === k && recent.until === history.windowEnd(k)) return recent;
    let w = windows.get(k);
    windows.delete(k);
    if (w?.until !== history.windowEnd(k)) {
      if (w) this.kept -= w.count;
      w = new Window(this.program, history, k, this.tracer.of(k));
      this.kept += w.count;
    }
    windows.set(k, w);
    for (const [other, old] of windows) {
      if (this.kept <= KEPT_ENTRIES || windows.size <= KEPT_WINDOWS) break;
      windows.delete(other);
      this.kept -= old.count;
    }
    return this.recent = w;
  }

  // ---- instructions by id

  id(w, i) {
    return w.k * this.span + i;
  }

  /** { w, i }: the window and the place in its trace. */
  entry(id) {
    return { w: this.window(Math.floor(id / this.span)), i: id % this.span };
  }

  /** Place in the program memory. */
  at(id) {
    const { w, i } = this.entry(id);
    return w.at(i);
  }

  cycle(id) {
    const { w, i } = this.entry(id);
    return w.trace.cycle[i];
  }

  statement(id) {
    return this.program.stmt[this.at(id)];
  }

  /** What an instruction wrote: into its register, or a store into memory. */
  written(id) {
    const { w, i } = this.entry(id);
    return this.program.code[w.at(i)].isStore ? w.trace.value[i] : w.trace.result[i];
  }

  address(id) {
    const { w, i } = this.entry(id);
    return w.trace.address[i];
  }

  /** The last instruction that ran before a cycle, or null. */
  lastBefore(cycle) {
    for (let k = this.history.windowOf(cycle); k >= 0; k--) {
      const w = this.window(k), { trace, count } = w;
      let low = 0, high = count;
      while (low < high) {
        const middle = low + high >>> 1;
        if (trace.cycle[middle] < cycle) low = middle + 1; else high = middle;
      }
      if (low > 0) return this.id(w, low - 1);
    }
    return null;
  }

  /** The instruction that ran before another one, or null. */
  previous(id) {
    let { w, i } = this.entry(id);
    while (i === 0) {
      if (w.k === 0) return null;
      w = this.window(w.k - 1);
      i = w.count;
    }
    return this.id(w, i - 1);
  }

  /** The last sleep before an instruction: the `wfi`, which counts from the tick on that
   *  ended it. null if there was none. */
  sleepBefore(id) {
    let { w, i } = this.entry(id);
    for (;;) {
      const sleep = w.sleeps.findLast(s => s < i);
      if (sleep !== undefined) return this.id(w, sleep);
      if (w.k === 0) return null;
      w = this.window(w.k - 1);
      i = w.count;
    }
  }

  /** The last instruction before another one that belongs to a statement or to one inside it. */
  lastWithin(statement, id) {
    const { program } = this;
    for (let p = this.previous(id); p !== null; p = this.previous(p)) {
      const at = this.at(p), s = program.stmt[at];
      if (s !== NO_STATEMENT && !program.runtime[at] && program.isWithin(s, statement)) return p;
    }
    return null;
  }

  next(id) {
    let { w, i } = this.entry(id);
    while (i + 1 === w.count) {
      if (w.k + 1 >= this.history.snapshots.length) return null;
      w = this.window(w.k + 1);
      i = -1;
    }
    return this.id(w, i + 1);
  }

  // ---- calls and instances

  /** The call that was number j from the inside when window k began, as an earlier window
   *  left it: { w, frame }. null if there was none. */
  frameBefore(k, j) {
    while (k > 0) {
      const w = this.window(--k), outermost = w.stack.length - 1, frame = w.stack[j];
      if (frame && (frame.older === null || frame.first < w.count)) return { w, frame };
      j += w.stack[outermost].older - outermost;              // window k has not touched it
    }
    return null;
  }

  /** The same call in the next window that sees it: { w, frame }, or null. */
  frameAfter({ w, frame }) {
    let j = w.stack.indexOf(frame);
    if (j < 0) return null;                                   // it has returned
    for (let k = w.k + 1; k < this.history.snapshots.length; k++) {
      const later = this.window(k), found = later.frames.find(f => f.older === j);
      if (found && found.first < later.count) return { w: later, frame: found };
      const outermost = later.stack.length - 1;
      j += outermost - later.stack[outermost].older;
    }
    return null;
  }

  /** Does a call go on in a later window in the middle of a statement? */
  goesOn(before, after) {
    return after.firstStmt === null || (after.firstStmt === before.stmt && after.firstAt > before.at);
  }

  /** The first instruction of the statement instance that an instruction belongs to. */
  instanceOf(id) {
    let { w, i } = this.entry(id);
    for (;;) {
      const start = w.instance[i], frame = w.frames[w.frame[start]];
      if (frame.older === null || start !== frame.first) return this.id(w, start);
      const before = this.frameBefore(w.k, frame.older);
      if (!before || !this.goesOn(before.frame, frame)) return this.id(w, start);
      w = before.w;
      i = before.frame.open;
    }
  }

  /** The last instruction of an instance, as far as the history goes. */
  lastOf(instance) {
    let { w, i } = this.entry(instance), frame = w.frames[w.frame[i]];
    while (w.last[i] === OPEN) {
      const after = this.frameAfter({ w, frame });
      if (!after || !this.goesOn(frame, after.frame)) return this.id(w, frame.final);
      ({ w, frame } = after);
      i = frame.first;
    }
    return this.id(w, w.last[i]);
  }

  /** The instructions of an instance in the order in which they ran, without those of the
   *  functions that it called. */
  instructionsOf(instance) {
    const last = this.lastOf(instance), list = [];
    let { w, i } = this.entry(instance), frame = w.frames[w.frame[i]];
    for (;;) {
      while (i < w.count) {
        list.push(this.id(w, i));
        if (list.at(-1) === last) return list;
        const callee = this.program.enters[w.at(i)] !== null && i + 1 < w.count ? w.frames[w.frame[i + 1]] : null;
        if (callee?.end === OPEN) break;                      // the window ends before it returns
        i = callee ? callee.end + 1 : i + 1;
      }
      ({ w, frame } = this.frameAfter({ w, frame }));
      i = frame.first;
    }
  }

  /** The instruction that called the function an instruction belongs to. null if nobody has
   *  to know, because the function is main, or the start of the program. */
  callOf(id) {
    let { w, i } = this.entry(id), frame = w.frames[w.frame[i]];
    const f = this.program.fn[w.at(i)];
    if (this.program.runsOnce[f] || this.program.inStart(w.at(i))) return null;
    while (frame.older !== null) {
      const before = this.frameBefore(w.k, frame.older);
      if (!before) return null;
      ({ w, frame } = before);
    }
    return this.id(w, frame.call);
  }

  /** The branches that decided that an instance runs, the latest first: the last test of
   *  every if and loop around it, and tests that could have led past it by return, break or
   *  continue. Tests in earlier rounds of a loop are left out, except for that of the loop. */
  openBranches(instance) {
    const { stmt, join, roundsAround } = this.program;
    const list = [], seen = new Set();                        // seen: the statements of these tests
    const add = (w, region) => {
      list.push(this.id(w, w.regions[region].branch));
      seen.add(w.tested(region));
    };
    let { w, i } = this.entry(instance), region = w.region[i], frame = w.frames[w.frame[i]];
    for (; region >= 0; region = w.regions[region].below) add(w, region);

    // If the call began before this window, look back for tests of that time.
    const passed = new Set();                                 // instructions of this call that ran since then
    const at = this.at(instance), deciders = this.program.deciders(at);
    // haveMet: the ways of the branch had met before the later window began.
    const isOver = (branch, haveMet = false) => !this.program.isInBlock(at, branch) && (haveMet || passed.has(join[branch]) || roundsAround[stmt[branch]].some(place => passed.has(place)));
    for (let end = i + 1; region !== NO_REGION;) {
      for (let e = frame.first; e < end; e++) if (w.frame[e] === frame.number) passed.add(w.at(e));
      if (deciders.every(branch => seen.has(stmt[branch]) || isOver(branch))) break;
      const before = this.frameBefore(w.k, frame.older);
      if (!before) break;
      ({ w, frame } = before);
      end = w.count;
      for (region = frame.region; region >= 0; region = w.regions[region].below) {
        const { branch, haveMet } = w.regions[region];
        if (!seen.has(w.tested(region)) && !isOver(w.at(branch), haveMet)) add(w, region);
      }
    }
    return list;
  }

  // ---- who wrote a register or a byte last

  /** Of register rs1 (which = 1) or rs2 of an instruction. A number below 0 is no
   *  instruction: NONE, or BEFORE for what was there when the power came on. */
  registerSource(id, which) {
    const { w, i } = this.entry(id), from = (which === 1 ? w.trace.from1 : w.trace.from2)[i];
    if (from >= 0) return this.id(w, from);
    if (from === NONE) return NONE;
    const ins = this.program.code[w.at(i)];
    return this.registerBefore(w.k, which === 1 ? ins.rs1 : ins.rs2);
  }

  registerBefore(k, register) {
    while (k > 0) {
      const w = this.window(--k), from = w.trace.lastReg[register];
      if (from >= 0) return this.id(w, from);
    }
    return BEFORE;
  }

  /** Of byte b of what an instruction loaded. Also FROM_TABLE, FROM_KEYS, FROM_TIME. */
  byteSource(id, b) {
    const { w, i } = this.entry(id), from = w.trace.fromByte[4 * i + b];
    if (from >= 0) return this.id(w, from);
    if (from !== BEFORE) return from;
    return w.trace.address[i] === TONE ? this.toneBefore(w.k) : this.byteBefore(w.k, w.trace.address[i] + b - RAM_BASE);
  }

  /** The last store before a cycle to one of the bytes from an address on whose bits are in the mask, or BEFORE. */
  lastStoreTo(address, mask, cycle) {
    const offset = address - RAM_BASE, wanted = bytesOf(address, mask);
    for (let k = this.history.windowOf(cycle); k >= 0; k--) {
      const { written } = this.history.record(k);
      if (!wanted.some(b => hasByte(written, b))) continue;
      const w = this.window(k), { trace } = w;
      for (let i = w.lastStore[offset >>> 2]; i !== NONE; i = w.previousStore[i]) {
        const from = trace.address[i] - RAM_BASE, to = from + this.program.code[w.at(i)].size;
        if (trace.cycle[i] < cycle && wanted.some(b => b >= from && b < to)) return this.id(w, i);
      }
    }
    return BEFORE;
  }

  byteBefore(k, offset) {
    while (k > 0) {
      if (!hasByte(this.history.record(--k).written, offset)) continue;
      const w = this.window(k);
      return this.id(w, w.trace.lastByte[offset]);
    }
    return BEFORE;
  }

  toneBefore(k) {
    while (k > 0) {
      const w = this.window(--k), { lastTone } = w.trace;
      if (lastTone >= 0) return this.id(w, lastTone);
    }
    return NONE;
  }

  /** The store that gave some bits of the RAM the value they have now. It is not always
   *  the last one that wrote them: what writes the same value again changes nothing.
   *
   *  last: the last store to the word of `address`. mask: which bits, the lowest bit of the
   *  byte at `address` first. Returns BEFORE if the bits are as they were when the power
   *  came on. */
  lastChange(address, mask, last) {
    const offset = address - RAM_BASE;
    let { w, i: store } = this.entry(last);
    const size = 4 - Math.floor(Math.clz32(mask) / 8);        // bytes from address up to the highest one in the mask
    const touches = (w, i) => {                               // the bits of the mask that a store writes
      const from = w.trace.address[i] - address, bytes = this.program.code[w.at(i)].size;
      let bits = 0;
      for (let b = Math.max(from, 0); b < Math.min(from + bytes, size); b++) bits |= 0xFF << 8 * b;
      return bits & mask;
    };
    const stored = (w, i) => {                                // its value, moved to where the bits of the mask are
      const from = w.trace.address[i] - address, value = w.trace.value[i];
      return from >= 0 ? value << 8 * from : value >>> -8 * from;
    };
    for (;;) {
      while (store !== NONE) {
        const bits = touches(w, store);
        if (bits !== 0) {
          // What was there before? Look at the earlier stores until every bit is known.
          let unknown = bits, old = 0, earlier = w.previousStore[store];
          for (; unknown !== 0 && earlier !== NONE; earlier = w.previousStore[earlier]) {
            const known = touches(w, earlier) & unknown;
            old |= stored(w, earlier) & known;
            unknown &= ~known;
          }
          if (unknown !== 0) old |= snapshotBits(this.history.snapshots[w.k], offset) & unknown;
          if (((old ^ stored(w, store)) & bits) !== 0 || this.program.inStart(w.at(store))) return this.id(w, store);
        }
        store = w.previousStore[store];
      }
      // The last window that changed one of the bytes. The first one is looked at in any
      // case: what the start of the program wrote counts even if it was there already.
      let k = w.k - 1;
      while (k > 0 && !this.changedIn(k, offset, mask)) k--;
      if (k < 0) return BEFORE;
      w = this.window(k);
      store = w.lastStore[offset >>> 2];
    }
  }

  /** How many stores wrote to these bits after the store `id`, or after BEFORE, up to and with
   *  the store `last`? If `id` was the last change, these have written the same value again. */
  repeatsOf(id, address, mask, last) {
    if (id === last) return 0;
    return this.history.countStores(bytesOf(address, mask), id === BEFORE ? this.history.first : this.cycle(id) + 1, this.cycle(last) + 1);
  }

  changedIn(k, offset, mask) {
    const { changed } = this.history.record(k);
    for (let b = 0; b < 4; b++) if ((mask >>> 8 * b & 0xFF) !== 0 && hasByte(changed, offset + b)) return true;
    return false;
  }

  // ---- branches inside an instance

  /** The branches of an instance that decide something: [{ id, joined }], in the order in
   *  which they ran. joined is the instruction at which the two ways had met again, or
   *  Infinity if they lead out of the statement. */
  branchesOf(instance) {
    const known = this.branches.get(instance);
    if (known) return known;
    const { decides, join } = this.program, list = [];
    for (const id of this.instructionsOf(instance)) {
      const at = this.at(id);
      for (const b of list) if (b.joined === Infinity && join[this.at(b.id)] === at) b.joined = id;
      if (decides[at]) list.push({ id, joined: Infinity });
    }
    remember(this.branches, instance, list);
    return list;
  }

  /** What would have happened if a branch had gone the other way: { at, regs }, the place
   *  in the program where its ways meet again or where the statement ends, and the registers
   *  there. null if it does not get there. */
  flipped(id) {
    if (this.flips.has(id)) return this.flips.get(id);
    const { code, join, stmt, runtime, enters } = this.program, at = this.at(id);
    const machine = this.history.stateAt(this.cycle(id));
    machine.run(1);
    machine.pc = machine.pc === 4 * (at + 1) ? 4 * at + code[at].imm : 4 * (at + 1);
    let result = null, depth = 0;
    for (let n = 0; n < FLIP_CYCLES && !machine.halted; n++) {
      const here = machine.pc >>> 2;
      if (depth === 0 && !runtime[here] && (here === join[at] || stmt[here] !== stmt[at])) {
        result = { at: here, regs: machine.regs.slice() };
        break;
      }
      if (enters[here] !== null) depth++;
      else if (code[here].name === "jalr" && !runtime[here]) depth--;
      machine.run(1);
    }
    remember(this.flips, id, result);
    return result;
  }

  /** The branches that led out of a test the way it went: [{ id, sure }]. In `if a or b`
   *  with a = 0 and b = 1 only that of b counts: with another a the block would have run
   *  all the same. sure is false if no single one would have changed the way, as with a = 1
   *  and b = 1, where b was not even looked at. */
  tests(instance) {
    const list = this.branchesOf(instance).filter(b => !this.program.isInner(this.at(b.id)));
    if (list.length === 0) throw new Error(`the statement at instruction ${this.at(instance)} tests nothing`);
    if (this.program.ways[this.statement(instance)].length === 1) return [{ id: list[0].id, sure: true }];
    const after = this.next(this.lastOf(instance));
    if (after === null) return [{ id: list.at(-1).id, sure: false }];
    const way = this.program.behindJumps(this.at(after));
    const sure = list.filter(({ id }) => {
      const other = this.flipped(id);
      return !other || this.program.behindJumps(other.at) !== way;
    });
    return sure.length > 0 ? sure.map(({ id }) => ({ id, sure: true })) : [{ id: list.at(-1).id, sure: false }];
  }

  // ---- what an instance worked out from what

  /** Follows values back through the instructions of an instance until they come from
   *  outside. A root says where to begin:
   *    { id, mask }                 the result of an instruction, or the value that a store stores
   *    { id, place: true }          the address of a store
   *    { id, sure }                 the decision of a branch, as tests() gives it
   *  mask: which bits of the value matter.
   *
   *  Returns a list of uses:
   *    { role, reader, from, mask, sure, isPart, factor, value, name, index, address, symbol }
   *  role    "value", "place" (it helped to find the address of the store), "test", or
   *          "index" (it helped to find the element of an array that was read; tables never
   *          change, so there the index is all that matters and counts like a value)
   *  reader  id of the instruction that read it
   *  from    id of the instruction that wrote it last, or a negative number as in byteSource
   *  mask    the bits that matter
   *  sure    those of them that no other operand of an `and` or `or` made up for. An `and` of
   *          two zeros is zero because of either, so none of these bits is sure. It does not
   *          say that any other value would have led to another result: 5 < 10, but 6 is, too
   *  isPart  has the program picked these bits out of the value, as in keys & 1? If not, it is
   *          the whole value that was used, even if a few bits of it have settled the matter:
   *          5 and 4 differ in the last bit, but they are compared as numbers
   *  factor  how fast the result (or the address) grows with the value, null if that cannot
   *          be said
   *  name    of the variable, null for a value without one, such as a result of a function;
   *          index for an element of an array or table, else null */
  reads(instance, roots) {
    const { handsOn } = this.program;
    const uses = [], work = new Map();                        // what is asked about which instruction
    const ask = item => {
      const key = `${item.role} ${item.isTest ? "test" : "result"} ${item.id}`, known = work.get(key);
      if (known) add(known, item); else work.set(key, item);
    };
    const use = u => {
      Object.assign(u, this.nameOf(u));
      const same = uses.find(v => ["role", "from", "address", "name"].every(f => v[f] === u[f]) && (u.from >= 0 || u.reader === v.reader));
      if (same) add(same, u); else uses.push(u);
    };
    const isInside = id => handsOn[this.at(id)] || this.instanceOf(id) === instance;

    // The value of register `number` that instruction `from` of this instance wrote is used
    // by `reader`. Then the branches in between had a say in it, if it would be another one
    // had they gone the other way.
    const result = ({ role, reader, name, isPart }, number, from, mask, sure, factor) => {
      ask({ role, id: from, mask, sure, isPart, factor, name: handsOn[this.at(from)] ? name : undefined });
      if (handsOn[this.at(from)]) return;
      const passed = this.branchesOf(instance).filter(b => b.id < reader && from < b.joined && (b.joined <= reader || reader === Infinity));
      if (passed.length === 0) return;
      const decisive = passed.filter(b => {
        const other = this.flipped(b.id);
        return !other || ((other.regs[number] ^ this.written(from)) & mask) !== 0;
      });
      if (decisive.length === 0 && this.isConstant(from)) ask({ role, id: passed.at(-1).id, isTest: true, mask: 0, sure: 0, isPart: false, factor: null });
      for (const b of decisive) ask({ role, id: b.id, isTest: true, mask: 0, sure, isPart: false, factor: null });
    };

    // The value of a register that instruction `reader` read.
    const register = ({ role, id: reader, name, isPart }, which, mask, sure, factor) => {
      const at = this.at(reader), ins = this.program.code[at], number = which === 1 ? ins.rs1 : ins.rs2;
      if (mask === 0 || !holdsValues(number)) return;
      const from = this.registerSource(reader, which);
      name ??= this.program.localInRegister(at, number)?.name;
      if (from >= 0 && isInside(from)) result({ role, reader, name, isPart }, number, from, mask, sure, factor);
      else use({ role, reader, from, mask, sure, isPart, factor, name, address: null, value: from >= 0 ? this.written(from) : undefined });
    };

    for (const { id, mask, place, sure } of roots) {
      const { isStore, isBranch, rd, size } = this.program.code[this.at(id)], isPart = mask !== (isStore ? BITS_OF[size] : ALL);
      if (isBranch) ask({ role: "test", id, isTest: true, mask: 0, sure: sure ? ALL : 0, isPart: false, factor: null });
      else if (place) register({ role: "place", id, isPart: false }, 1, ALL, ALL, 1);
      else if (isStore) ask({ role: "value", id, mask, sure: mask, isPart, factor: 1 });
      else result({ role: "value", reader: Infinity, isPart }, rd, id, mask, mask, 1);
    }
    while (work.size > 0) {
      let latest = null, key = null;
      for (const [k, d] of work) if (!latest || d.id > latest.id) [key, latest] = [k, d];
      work.delete(key);
      if (latest.isTest) this.decision(latest.id, (which, mask) => register({ role: latest.role, id: latest.id, isPart: false }, which, mask, latest.sure === 0 ? 0 : mask, null));
      else this.follow(latest, { register, ask, use, isInside });
    }
    return uses;
  }

  /** Does an instruction put a number of the program itself into its register? */
  isConstant(id) {
    const { isLoad, rs1, rs2 } = this.program.code[this.at(id)];
    return !isLoad && !holdsValues(rs1) && !holdsValues(rs2);
  }

  /** One step back from the result of an instruction to what it read. */
  follow(d, { register, ask, use, isInside }) {
    const { id, role, mask, sure, factor } = d, at = this.at(id), { name, imm, isLoad, isStore, size } = this.program.code[at];
    if (this.program.runtime[at]) return this.followRuntime(d, register);
    const [a, b] = [1, 2].map(which => () => this.registerValue(id, which));
    const times = n => factor === null ? null : Math.imul(factor, n);
    const first = (m, s = m & sure, f = null) => register(d, 1, m, s, f), second = (m, s = m & sure, f = null) => register(d, 2, m, s, f);
    const picks = { ...d, isPart: true };        // for the operands of & and |
    const compares = { ...d, isPart: false };
    const truth = (which, m) => { if (mask & 1) register(compares, which, m, sure & 1 ? m : 0, null); };
    if (isStore) return second(mask, sure, factor);           // a value that was laid down on the stack for a while
    if (isLoad) {
      register({ ...d, role: this.program.isTableAt(this.address(id)) ? role : "index", name: undefined, isPart: false }, 1, ALL, ALL, null);
      return this.followLoad(d, size, name === "lb" || name === "lh", { ask, use, isInside });
    }
    switch (name) {
      case "lui": case "auipc": case "jal": case "jalr": return undefined;                // numbers in the program itself
      case "addi": return first(imm === 0 ? mask : upTo(mask), sure, factor);
      case "add":
        first(upTo(mask), sure, factor);
        return second(upTo(mask), sure, factor);
      case "sub":
        first(upTo(mask), sure, factor);
        return second(upTo(mask), sure, times(-1));
      case "xori": return first(mask);
      case "xor":
        first(mask);
        return second(mask);
      case "andi": return register(picks, 1, mask & imm, mask & sure & imm, null);
      case "ori": return register(picks, 1, mask & ~imm, mask & sure & ~imm, null);
      case "and": {                              // a 1 needs both; a 0 comes from the side that is 0
        const x = a(), y = b();
        register(picks, 1, mask & (y | ~x), mask & sure & y, null);
        return register(picks, 2, mask & (x | ~y), mask & sure & x, null);
      }
      case "or": {
        const x = a(), y = b();
        register(picks, 1, mask & (~y | x), mask & sure & ~y, null);
        return register(picks, 2, mask & (~x | y), mask & sure & ~x, null);
      }
      case "slli": return first(mask >>> imm, sure >>> imm, times(1 << imm));
      case "srli": return first(mask << imm, sure << imm);
      case "srai": return first(mask << imm | (mask >> 31 - imm ? SIGN : 0), sure << imm);
      case "sll": case "srl": case "sra": {
        const n = b() & 31;
        if (name === "sll") first(mask >>> n, sure >>> n, times(1 << n));
        else first(mask << n | (name === "sra" && mask >> 31 - n ? SIGN : 0), sure << n);
        return register(compares, 2, 31, 31, null);
      }
      // These give a single bit.
      case "slti": return truth(1, imm === 0 ? SIGN : ALL);
      case "sltiu": return truth(1, imm === 1 ? tellZero(a()) : ALL);
      case "slt": case "sltu":
        if (name === "sltu" && this.program.code[at].rs1 === 0) return truth(2, tellZero(b()));
        truth(1, ALL);
        return truth(2, ALL);
      default: throw new Error(`${name} at instruction ${at} has no result to follow`);
    }
  }

  /** What a branch looked at: calls operand(which, mask). */
  decision(id, operand) {
    const { name, rs1, rs2 } = this.program.code[this.at(id)];
    if (name === "beq" || name === "bne") {
      const mask = tellZero(this.registerValue(id, 1) ^ this.registerValue(id, 2));
      operand(1, mask);
      operand(2, mask);
    } else if (rs2 === 0) {
      operand(1, SIGN);                          // x < 0
    } else {
      if (rs1 !== 0) operand(1, ALL);
      operand(2, ALL);
    }
  }

  registerValue(id, which) {
    const source = this.registerSource(id, which);
    if (source === NONE) return 0;
    if (source === BEFORE) throw new Error(`instruction ${this.at(id)} reads a register that the program never wrote`);
    return this.written(source);
  }

  /** The routines for * and / work bit by bit, in loops. It is clear without looking at
   *  them that the result comes from both numbers. */
  followRuntime({ id, mask, sure, ...d }, register) {
    let first = id;
    for (let p = this.previous(id); p !== null && this.program.runtime[this.at(p)]; p = this.previous(p)) first = p;
    const isMultiply = this.program.functions[this.program.fn[this.at(first)]].name === "_multiply";
    const readers = {};                          // register -> [instruction, 1 or 2] that read it first
    for (let i = first; !(readers[A0] && readers[A1]); i = this.next(i)) {
      const { rs1, rs2 } = this.program.code[this.at(i)];
      if (this.registerSource(i, 1) < first) readers[rs1] ??= [i, 1];
      if (rs2 >= 0 && this.registerSource(i, 2) < first) readers[rs2] ??= [i, 2];
    }
    const [a, b] = [A0, A1].map(r => this.registerValue(...readers[r]));
    const operand = (r, other, own) => {
      if (isMultiply && other === 0 && own !== 0) return;     // 0 times anything
      const [reader, which] = readers[r];
      if (!isMultiply) return register({ ...d, id: reader, isPart: false }, which, ALL, sure === 0 ? 0 : ALL, null);
      const zeros = other === 0 ? 0 : 31 - Math.clz32(other & -other);         // at the end of the other number
      return register({ ...d, id: reader }, which, upTo(mask) >>> zeros, other === 0 ? 0 : sure >>> zeros, d.factor === null ? null : Math.imul(d.factor, other));
    };
    operand(A0, b, a);
    operand(A1, a, b);
  }

  /** The content of what a load read, byte by byte. */
  followLoad({ id, role, mask, sure, isPart, factor, name }, size, isSigned, { ask, use, isInside }) {
    const address = this.address(id), sign = 1 << 8 * size - 1;
    if (size < 4) {                              // the bits above are copies of the sign, or zeros
      if (isSigned && mask & -sign) mask |= sign;
      mask &= 2 * sign - 1;
      sure &= 2 * sign - 1;
    }
    const parts = new Map();                     // who wrote it -> which bits
    for (let b = 0; b < size; b++) {
      const bits = mask & 0xFF << 8 * b;
      if (bits === 0) continue;
      const from = this.byteSource(id, b);
      parts.set(from, parts.get(from) | bits);
    }
    for (const [from, bits] of parts) {
      if (from >= 0 && isInside(from)) {
        const moved = address - this.address(from);           // the store may have begun at another byte
        const move = m => moved >= 0 ? m << 8 * moved : m >>> -8 * moved;
        ask({ role, id: from, mask: move(bits), sure: move(bits & sure), isPart, factor, name });
      } else {
        use({ role, reader: id, from, mask: bits, sure: bits & sure, isPart, factor, name, address, value: this.written(id) });
      }
    }
  }

  /** The variable that a use read: { name, index, symbol }. */
  nameOf({ reader, address, name }) {
    if (address === null) return { name: name ?? null, index: null, symbol: null };
    const found = this.program.memoryAt(address);
    if (found) return found;
    const at = this.at(reader), { rs1, imm } = this.program.code[at];
    return { name: name ?? (rs1 === SP ? this.program.localOnStack(at, imm)?.name : null) ?? null, index: null, symbol: null };
  }
}

/** A value is used in two ways: everything that is known about both. */
function add(known, { mask, sure, isPart, factor }) {
  known.mask |= mask;
  known.sure |= sure;
  known.isPart &&= isPart;
  known.factor = known.factor === null || factor === null ? null : known.factor + factor | 0;
}

/** Puts something into a map that must not grow without end. */
function remember(map, key, value) {
  if (map.size >= REMEMBERED) map.clear();
  map.set(key, value);
}

/** Four bytes of the RAM in a snapshot, from any offset. */
function snapshotBits({ ram }, offset) {
  const shift = 8 * (offset & 3), word = offset >>> 2;
  return shift === 0 ? ram[word] | 0 : ram[word] >>> shift | (ram[word + 1] ?? 0) << 32 - shift;
}

export { BEFORE, FROM_KEYS, FROM_TABLE, FROM_TIME, NONE };
