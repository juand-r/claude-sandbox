// The past of the machine (docs/WHY.md, section 2).
//
// The machine is deterministic: the program, the power-up pattern and the list of key
// changes fix everything that ever happened. So only the key changes are recorded, and
// once a second a snapshot, from which any moment can be run again. Runs in node and in
// a web worker.
//
//   const history = new History(image);           the power is on, reset is over
//   history.setKeys(1); history.advance(1048576);
//   history.stateAt(500000)                       a machine in the state before cycle 500000
//   replay(history, { press: presses(history)[0] }, 2)      the same run without this press

import { decode, Machine, RAM_BASE, RAM_BYTES, TONE } from "../emu/machine.mjs";

/** The history begins here: reset is on in cycles 0 and 1 (docs/ARCHITECTURE.md, 7.6). */
export const FIRST_CYCLE = 2;
/** Of machine time: the clock runs at 2^20 Hz. */
export const CYCLES_PER_SECOND = 2 ** 20;
/** The key pads by number, which is also their bit in setKeys and in KEYS. */
export const KEY_NAMES = ["left", "right", "down", "turn", "drop", "start"];
/** A program sees a key two cycles after the pad changed: k1, k2, KEYS. */
export const KEY_DELAY = 2;

const NO_KEYS = 0;

export class History {
  /** image: a compiled program (docs/ARCHITECTURE.md, 7.1). start: a machine in whose state
   *  the history begins, instead of the power-up. */
  constructor(image, { snapshotEvery = CYCLES_PER_SECOND, start = null } = {}) {
    if (!Number.isInteger(snapshotEvery) || snapshotEvery < 1) throw new RangeError(`cannot take a snapshot every ${snapshotEvery} cycles`);
    this.image = image;
    this.snapshotEvery = snapshotEvery;
    this.keyEvents = [];                           // [[cycle, bits], ...]: the pads change before this cycle starts
    this.machine = new Machine(image);             // the present; others must not change it
    if (start) {
      this.machine.restore(start.snapshot());
      this.keyEvents.push([start.cycle, start.keys]);
    } else {
      this.machine.setReset(1);
      this.machine.run(FIRST_CYCLE);
      this.machine.setReset(0);
    }
    this.snapshots = [this.machine.snapshot()];    // number k is the state before cycle first + k * snapshotEvery
    this.records = [];                             // see record()
  }

  /** The cycle in which the history begins. */
  get first() {
    return this.snapshots[0].cycle;
  }

  /** Number of the cycle that runs next, counted from power-up. */
  get cycle() {
    return this.machine.cycle;
  }

  /** Sets the key pads from the next cycle on. */
  setKeys(bits) {
    this.machine.setKeys(bits);
    if (this.keyEvents.at(-1)?.[0] === this.cycle) this.keyEvents.pop();
    if (bits !== (this.keyEvents.at(-1)?.[1] ?? NO_KEYS)) this.keyEvents.push([this.cycle, bits]);
  }

  /** Runs n more cycles and returns how many it ran: less only if the program stops. */
  advance(n) {
    if (!Number.isInteger(n) || n < 0) throw new RangeError(`cannot run ${n} cycles`);
    const { machine, snapshots, snapshotEvery } = this;
    let done = 0;
    while (done < n && !machine.halted) {
      const due = snapshots.at(-1).cycle + snapshotEvery;
      done += machine.run(Math.min(n - done, due - machine.cycle));
      if (machine.cycle === due) snapshots.push(machine.snapshot());
    }
    return done;
  }

  /** The key pads during a cycle. After the last recorded change they stay as they are. */
  keysAt(cycle) {
    const i = this.eventsUpTo(cycle);
    return i > 0 ? this.keyEvents[i - 1][1] : NO_KEYS;
  }

  /** How many key changes happened up to the start of a cycle. */
  eventsUpTo(cycle) {
    let low = 0, high = this.keyEvents.length;
    while (low < high) {
      const middle = low + high >>> 1;
      if (this.keyEvents[middle][0] <= cycle) low = middle + 1; else high = middle;
    }
    return low;
  }

  /** A new machine in the state before a past cycle, with the key pads of that cycle. It
   *  is free to run on; its key pads then stay as they are. */
  stateAt(cycle) {
    if (!Number.isInteger(cycle) || cycle < this.first || cycle > this.cycle) {
      throw new RangeError(`there is no state before cycle ${cycle}; the history goes from ${this.first} to ${this.cycle}`);
    }
    const machine = new Machine(this.image);
    machine.restore(this.snapshots[this.windowOf(cycle)]);
    machine.setKeys(this.keysAt(machine.cycle));
    this.follow(machine, cycle);
    return machine;
  }

  /** Runs a machine on to a cycle, with the recorded keys or with keys(cycle) in their
   *  place. Stops early only if the program stops. run(n) can be another way to run it. */
  follow(machine, cycle, keys = c => this.keysAt(c), run = n => machine.run(n)) {
    while (machine.cycle < cycle && !machine.halted) {
      const next = this.nextEvent(machine.cycle);
      run(Math.min(cycle, next) - machine.cycle);
      if (machine.cycle === next) machine.setKeys(keys(next));
    }
  }

  /** The cycle of the first key change after the start of this cycle, or Infinity. */
  nextEvent(cycle) {
    return this.keyEvents[this.eventsUpTo(cycle)]?.[0] ?? Infinity;
  }

  // ---- windows. Window k is the stretch from snapshot k to the next one.

  windowOf(cycle) {
    // A snapshot is missing if the program stopped before it was due.
    return Math.min(Math.floor((cycle - this.first) / this.snapshotEvery), this.snapshots.length - 1);
  }

  /** The cycle behind the last cycle of window k that has been run. */
  windowEnd(k) {
    return k + 1 < this.snapshots.length ? this.snapshots[k + 1].cycle : this.cycle;
  }

  /** Which bytes of the RAM the program stored to in window k, and which of them had
   *  another value afterwards, at least for a while: { written, changed }, one bit for
   *  each byte (see hasByte). Worked out when it is first asked for, so that running the
   *  machine costs nothing extra. */
  record(k) {
    const until = this.windowEnd(k);
    if (this.records[k]?.until === until) return this.records[k];
    const written = new Uint32Array(RAM_BYTES / 32), changed = new Uint32Array(RAM_BYTES / 32);
    this.watchStores(k, (at, size, value, cycle, ram8) => {
      for (let b = 0; b < size; b++) {
        const bit = 1 << (at + b & 31), word = at + b >>> 5;
        written[word] |= bit;
        if (ram8[at + b] !== (value >>> 8 * b & 0xFF)) changed[word] |= bit;
      }
    });
    return this.records[k] = { until, written, changed };
  }

  /** How many stores wrote to one of these bytes (counted from the start of the RAM), from
   *  cycle `from` up to but not including cycle `until`? Takes about a millisecond for every
   *  window in which there are any. */
  countStores(offsets, from, until) {
    let count = 0;
    for (let k = this.windowOf(from); k <= this.windowOf(until - 1); k++) {
      const { written } = this.record(k);
      if (!offsets.some(b => hasByte(written, b))) continue;
      this.watchStores(k, (at, size, value, cycle) => {
        if (cycle >= from && cycle < until && offsets.some(b => b >= at && b < at + size)) count++;
      });
    }
    return count;
  }

  /** Runs window k again and calls visit(at, size, value, cycle, ram8) before every store to
   *  the RAM. at: the first byte, counted from the start of the RAM; ram8: what was there.
   *
   *  The program of this machine has illegal instructions in place of all stores. So it runs
   *  at full speed and halts at every store, which is then done by hand. */
  watchStores(k, visit) {
    const { machine, stores } = this.watcher ??= new StoreWatcher(this.image), { regs, ram8 } = machine, until = this.windowEnd(k);
    machine.restore(this.snapshots[k]);
    machine.setKeys(this.keysAt(machine.cycle));
    while (machine.cycle < until) {
      this.follow(machine, until);
      const store = machine.halted ? stores[machine.pc >>> 2] : null;
      if (!store) break;                           // the end of the window, or the program itself stops here
      const address = regs[store.rs1] + store.imm >>> 0, value = regs[store.rs2], at = address - RAM_BASE;
      if (address === TONE) {
        machine.toneP = value & 0xFFFF;
      } else if (at < 0 || at >= RAM_BYTES || address % store.size !== 0) {
        break;                                     // here the program stopped with a fault
      } else {
        visit(at, store.size, value, machine.cycle - 1, ram8);      // the machine has counted the cycle in which it halted
        for (let b = 0; b < store.size; b++) ram8[at + b] = value >>> 8 * b;
      }
      machine.pc += 4;
      machine.halted = machine.fault = 0;
    }
  }
}

/** Is the bit for this byte (counted from the start of the RAM) set in a record? */
export const hasByte = (bits, offset) => (bits[offset >>> 5] >>> (offset & 31) & 1) === 1;

const STORE_SIZE = { sb: 1, sh: 2, sw: 4 };
const ILLEGAL_WORD = 0;

class StoreWatcher {
  constructor({ rom, tables }) {
    this.stores = rom.map(word => {
      const d = decode(word);
      return d?.name in STORE_SIZE ? { ...d, size: STORE_SIZE[d.name] } : null;
    });
    this.machine = new Machine({ rom: rom.map((word, i) => this.stores[i] ? ILLEGAL_WORD : word), tables });
  }
}

/** Every press of a single key, in the order in which they began:
 *  { index, key, down, up }. key is the number of the pad, 0 to 5. The key is down in the
 *  cycles from down up to but not including up. up is Infinity while it is still held. */
export function presses({ keyEvents }) {
  const list = [], held = new Map();               // held: key -> its press
  for (const [cycle, bits] of keyEvents) {
    KEY_NAMES.forEach((_, key) => {
      const isDown = (bits >> key & 1) === 1, press = held.get(key);
      if (isDown && !press) {
        held.set(key, { index: list.length, key, down: cycle, up: Infinity });
        list.push(held.get(key));
      } else if (!isDown && press) {
        press.up = cycle;
        held.delete(key);
      }
    });
  }
  return list;
}

/** The key pads of a changed world, as a function of the cycle. change: { press, instead }
 *  or a list of them. From press to release the key of a press is up, and the key
 *  `instead`, if there is one, is down. */
export function changedKeys(history, change) {
  const changes = [change].flat().map(({ press, instead = null }) => ({ press, instead }));
  return cycle => {
    let bits = history.keysAt(cycle);
    for (const c of changes) {
      if (cycle < c.press.down) continue;
      // press.up is out of date if the key was released after presses() was called.
      if (c.press.up === Infinity) c.press = presses(history).find(p => p.key === c.press.key && p.down === c.press.down);
      if (cycle < c.press.up) bits = bits & ~(1 << c.press.key) | (c.instead === null ? 0 : 1 << c.instead);
    }
    return bits;
  };
}

/** A second run that starts from the recorded state before cycle `from` and gets the
 *  recorded keys, except for one change:
 *    null                        none
 *    { press, instead }          this entry of presses() did not happen; instead: null, or the
 *                                number of the key that was pressed in its place
 *    { skipWriteAt: cycle }      the instruction of that cycle does not write its register or
 *                                memory cell; everything else it does
 *    { writeAt: cycle, value }   it writes this value to its register instead
 *    { flipAt: cycle, to }       the conditional branch of that cycle goes the other way, or
 *                                to the address `to`, if that is given
 *  or a list of changes. The last three can have a pc: then they happen only if the
 *  instruction at this address runs in that cycle, and else count in `missed`. That matters
 *  when an earlier change may have altered the course of the program.
 *  A change must not lie before `from`. The run may go on past the present of the
 *  history, and it sees keys that the history records later. */
export function replay(history, change, from) {
  const changes = [change ?? []].flat();
  for (const c of changes) {
    if (begin(c) === undefined) throw new Error(`replay: unknown change ${JSON.stringify(c)}`);
    if (begin(c) < from) throw new RangeError(`replay: the change in cycle ${begin(c)} lies before the start in cycle ${from}`);
  }
  const keys = changedKeys(history, changes.filter(c => c.press));
  const steps = changes.filter(c => !c.press).sort((a, b) => begin(a) - begin(b));
  const machine = history.stateAt(from);
  machine.setKeys(keys(from));
  let missed = 0;
  return {
    machine,
    /** Has the machine stopped with a fault? */
    get faulted() {
      return machine.fault === 1;
    },
    /** How many changes found another instruction in their cycle and were not made. */
    get missed() {
      return missed;
    },
    /** Runs on to the state before a cycle. Returns false if the program stops before. */
    advanceTo(cycle) {
      if (cycle < machine.cycle) throw new RangeError(`replay: cycle ${cycle} is over, the run is at ${machine.cycle}`);
      while (steps.length > 0 && begin(steps[0]) < cycle) {
        const step = steps.shift();
        history.follow(machine, begin(step), keys);
        if (machine.halted) break;
        if (step.pc !== undefined && step.pc !== machine.pc) {
          missed++;
          continue;
        }
        if (step.flipAt === undefined) stepWithoutWrite(machine, step.value); else stepOtherWay(machine, step.to);
        machine.setKeys(keys(machine.cycle));
      }
      history.follow(machine, cycle, keys);
      return machine.cycle === cycle;
    },
  };
}

const begin = change => change.press?.down ?? change.skipWriteAt ?? change.writeAt ?? change.flipAt;

/** The first cycle that a change or a list of changes can make different. */
export const beginOf = change => Math.min(...[change].flat().map(begin));

/** The world with a change as a history of its own, up to a cycle. It begins with the state
 *  after the change, or with the press that is taken out. */
export function fork(history, change, until) {
  const from = beginOf(change), run = replay(history, change, from), keys = changedKeys(history, change.press ? change : []);
  if (!change.press) run.advanceTo(from + 1);
  const world = new History(history.image, { snapshotEvery: history.snapshotEvery, start: run.machine });
  for (let next = history.nextEvent(world.cycle); next < until; next = history.nextEvent(next)) {
    world.advance(next - world.cycle);
    world.setKeys(keys(next));
  }
  world.advance(until - world.cycle);
  return world;
}

const instructionAt = machine => decode(machine.rom[machine.pc >>> 2]);

/** One cycle in which the instruction does everything except its write. If a value is
 *  given, that is written to the register instead. */
function stepWithoutWrite(machine, value) {
  const { cycle, pc, regs, ram } = machine, { name, format, rd, rs1, imm } = instructionAt(machine);
  if (format === "S" && value === undefined) {
    const address = regs[rs1] + imm >>> 0, word = address - RAM_BASE >>> 2;
    const { toneP } = machine, old = ram[word];
    machine.run(1);
    if (address === TONE) machine.toneP = toneP;
    else if (word < RAM_BYTES / 4) ram[word] = old;
  } else if (rd > 0) {
    const old = regs[rd];
    machine.run(1);
    regs[rd] = value ?? old;
  } else {
    throw new Error(`replay: in cycle ${cycle} there is no write to change, only ${name} at address ${pc}`);
  }
}

/** One cycle in which a conditional branch goes the other way, or to the address `to`. */
function stepOtherWay(machine, to) {
  const { cycle, pc } = machine, { name, format, imm } = instructionAt(machine);
  if (format !== "B") throw new Error(`replay: in cycle ${cycle} there is no conditional branch, only ${name} at address ${pc}`);
  machine.run(1);
  machine.pc = to ?? (machine.pc === pc + 4 ? pc + imm : pc + 4);
}
