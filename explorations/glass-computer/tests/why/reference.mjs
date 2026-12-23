// The slow and simple way to find out who depends on whom, to test why/graph.mjs with.
//
// A Reference steps a machine through a whole history, one cycle after the other, and
// writes down which instruction read what and who had written it. It takes the meaning of
// the words from docs/WHY.md and from the debug information, and shares no code with
// why/graph.mjs and why/program.mjs.
//
// change() is the experiment: it changes one written value and lets the machine run on.
// Every statement that reads the changed value gets it, but what it makes of it is not
// passed on to other statements. So it finds the direct readers for which the value
// matters, and no others.

import { decode, RAM_BASE, RAM_BYTES, TICK_CYCLES, TONE } from "../../emu/machine.mjs";

const REGISTERS = 16;
const TONE_PLACE = REGISTERS + RAM_BYTES;                    // places: registers, bytes of the RAM, TONE
export const NOBODY = -1;
const SIZE = { lb: 1, lbu: 1, sb: 1, lh: 2, lhu: 2, sh: 2, lw: 4, sw: 4 };
const TESTS = new Set(["if", "elif", "while", "for"]);
const LONGEST_FORK = 20000;                                  // cycles

export class Reference {
  constructor(history) {
    const { image } = history, { debug } = image;
    this.history = history;
    this.debug = debug;
    this.code = image.rom.map(decode);
    this.fn = [];
    debug.functions.forEach((f, k) => { for (let i = f.start; i < f.end; i++) this.fn[i] = k; });
    this.isRuntime = this.fn.map(k => debug.functions[k].line === 0 && debug.functions[k].name !== "_start");
    this.isStart = this.fn.map(k => debug.functions[k].name === "_start");
    this.isHelper = this.code.map((_, i) => !this.isRuntime[i] && !this.isStart[i] && (debug.stmt[i] === -1 || debug.role[i] === "frame"));
    this.entries = [];                                       // { at, cycle, reads, writes, call, instance }
    this.instances = [];                                     // { number, stmt, first, last, call }
    this.record();
    this.findVisible();
  }

  /** The places an instruction is about to read and write. outside: it reads something that
   *  no instruction has written. */
  places(machine) {
    const { name, format, rs1, rs2, rd, imm } = this.code[machine.pc >>> 2], { regs } = machine;
    const reads = [], writes = [];
    let address = null;
    if (rs1 > 0) reads.push(rs1);
    if (rs2 > 0) reads.push(rs2);
    if (name in SIZE) {
      address = regs[rs1] + imm >>> 0;
      const list = format === "S" ? writes : reads, offset = address - RAM_BASE;
      if (address === TONE) list.push(TONE_PLACE);
      else if (offset >= 0 && offset < RAM_BYTES) for (let b = 0; b < SIZE[name]; b++) list.push(REGISTERS + offset + b);
    }
    if (rd > 0) writes.push(rd);
    return { reads, writes, address };
  }

  record() {
    const { history, entries, instances, debug } = this;
    const machine = history.stateAt(2), writer = new Array(TONE_PLACE + 1).fill(NOBODY);
    const calls = [{ by: NOBODY, open: null, at: -1, fn: this.fn[0] }];
    for (;;) {
      this.wake(machine);
      if (machine.cycle >= history.cycle) break;
      const at = machine.pc >>> 2, { cycle } = machine;
      const { reads, writes, address } = this.places(machine);
      const value = this.code[at].format === "S" ? machine.regs[this.code[at].rs2] : null;
      this.step(machine);
      if (machine.halted) break;
      const call = calls.at(-1), e = entries.length;
      const entry = { at, cycle, address, value, from: reads.map(p => writer[p]), reads, writes, call, instance: null, result: writes[0] < REGISTERS ? machine.regs[writes[0]] : null };
      entries.push(entry);
      for (const p of writes) writer[p] = e;
      if (!this.isRuntime[at]) {
        if (!call.open || call.open.stmt !== debug.stmt[at] || at <= call.at) {
          call.open = { number: instances.length, stmt: debug.stmt[at], first: e, last: e, call, entries: [], runs: true };
          instances.push(call.open);
        }
        call.at = at;
      }
      entry.instance = call.open;
      call.open.last = e;
      call.open.entries.push(e);
      const { name, rd } = this.code[at];
      if (name === "jal" && rd === 1) calls.push({ by: e, open: null, at: -1, fn: this.fn[machine.pc >>> 2] });
      else if (name === "jalr" && !this.isRuntime[at]) calls.pop();
    }
    this.end = machine.cycle;
  }

  /** One cycle, and the keys of the next. */
  step(machine) {
    machine.run(1);
    machine.setKeys(this.history.keysAt(machine.cycle));
  }

  /** If the machine sleeps, lets it sleep until the cycle of the tick. */
  wake(machine) {
    if (this.code[machine.pc >>> 2].name !== "wfi") return;
    const left = TICK_CYCLES - 1 - machine.time % TICK_CYCLES;
    this.history.follow(machine, Math.min(machine.cycle + left, this.history.cycle));
  }

  /** visible[e]: does another statement read what entry e has written? If only a helper
   *  copies it, it depends on who reads the copy. */
  findVisible() {
    const { entries } = this;
    this.visible = new Array(entries.length).fill(false);
    for (let e = entries.length - 1; e >= 0; e--) {
      const { at, from, instance } = entries[e];
      if (this.isHelper[at] && !this.visible[e]) continue;
      for (const w of from) if (w !== NOBODY && (this.isHelper[at] || this.isHelper[entries[w].at] || entries[w].instance !== instance)) this.visible[w] = true;
    }
  }

  /** Registers that an instance hands on to others: [entry that wrote it last, ...]. */
  results(instance) {
    return instance.entries.filter(e => this.visible[e] && !this.isHelper[this.entries[e].at] && this.entries[e].writes[0] < REGISTERS);
  }

  stores(instance) {
    return instance.entries.filter(e => this.code[this.entries[e].at].format === "S" && !this.isHelper[this.entries[e].at]);
  }

  /** The instruction that really made the value that entry e read as its n-th place:
   *  behind the helpers that only copied it. */
  origin(e, n) {
    let w = this.entries[e].from[n];
    while (w !== NOBODY && this.isHelper[this.entries[w].at]) {
      const { name } = this.code[this.entries[w].at], { from } = this.entries[w];
      w = from[name === "sw" || name === "lw" ? 1 : 0];       // lw: every byte has the same writer, a sw
    }
    return w;
  }

  // ---- the experiment

  /** Changes what entry w wrote to `value`, once, and follows its readers over the next
   *  `span` entries. Returns
   *    changed  Set of the instances whose outcome is another one: what they hand on or store
   *             and where, and for a test the way it goes
   *    unclear  Set of the instances for which it could not be found out
   *    stores   Map from entries that store to { address, value } in the changed world */
  change(w, value, span = Infinity) {
    const { history, entries, code } = this;
    const { cycle, writes, address } = entries[w];
    const [real, other] = [0, 1].map(() => history.stateAt(cycle + 1));
    const owner = new Map();                                 // place -> who made it differ: "source", or an instance
    const changed = new Set(), unclear = new Set(), decided = new Set(), stores = new Map();
    writes.forEach((p, b) => this.put(other, p, p < REGISTERS || p === TONE_PLACE ? value : value >>> 8 * b & 0xFF));
    for (const p of writes) if (this.get(other, p) !== this.get(real, p)) owner.set(p, "source");

    for (let e = w + 1; e < Math.min(entries.length, w + span) && owner.size > 0; e++) {
      const { at, instance, reads, writes } = entries[e], isHelper = this.isHelper[at];
      this.wake(real);
      this.wake(other);
      let passes = isHelper ? null : instance;
      for (const p of reads) {
        const o = owner.get(p);
        if (o === undefined) continue;
        if (isHelper) {
          passes = o;
        } else if (o !== "source" && o !== instance) {       // this reader sees that o has another outcome
          changed.add(o);
          this.copy(real, other, p, owner);
        }
      }
      other.pc = real.pc;
      const there = this.places(other);
      if (code[at].format === "S" && !decided.has(instance)) {
        const value = other.regs[code[at].rs2];
        if (there.address !== entries[e].address || value !== entries[e].value) stores.set(e, { address: there.address, value });
        const bits = this.storedBits(at);
        if (!isHelper && (there.address !== entries[e].address || (value & bits) !== (entries[e].value & bits))) changed.add(instance);
      }
      this.step(real);
      this.step(other);
      if (other.halted) return { changed, unclear, stores, stopped: e };
      if (there.writes[0] >= REGISTERS && there.writes[0] !== writes[0]) for (const p of there.writes) this.copy(real, other, p, owner);
      if (other.pc !== real.pc && !decided.has(instance)) {
        decided.add(instance);
        const answer = this.fork(e, real, other);
        if (answer === null) unclear.add(instance);
        else if (answer) changed.add(instance);
        for (const [p, o] of owner) if (o === instance) this.copy(real, other, p, owner);
      }
      for (const p of writes) {
        if (this.get(real, p) === this.get(other, p) || decided.has(instance)) this.copy(real, other, p, owner);
        else owner.set(p, passes);
      }
      other.pc = real.pc;
    }
    return { changed, unclear, stores };
  }

  /** Entry e is a branch and the changed machine went the other way. Lets both run to the
   *  end of the statement and compares what comes out. null if calls make it too difficult. */
  fork(e, real, other) {
    const { instance } = this.entries[e], kind = this.debug.stmts[instance.stmt].kind;
    const own = instance.entries.findLast(x => x <= e && !this.isRuntime[this.entries[x].at]);
    const from = this.entries[own].at;
    const ends = [real, other].map(m => {
      const machine = this.history.stateAt(m.cycle);
      machine.restore(m.snapshot());
      const stores = [];
      for (let n = 0; n < LONGEST_FORK && !machine.halted; n++) {
        const at = machine.pc >>> 2;
        if (!this.isRuntime[at] && (this.debug.stmt[at] !== instance.stmt || at <= from)) return { machine, at, stores };
        const { name, rd, format } = this.code[at];
        if ((name === "jal" && rd === 1) || name === "wfi") return null;
        if (format === "S" && !this.isHelper[at]) stores.push([this.places(machine).address, machine.regs[this.code[at].rs2] & this.storedBits(at)]);
        this.step(machine);
      }
      return null;
    });
    if (ends.includes(null)) return null;
    if (TESTS.has(kind) && this.behindJumps(ends[0].at) !== this.behindJumps(ends[1].at)) return true;
    if (JSON.stringify(ends[0].stores) !== JSON.stringify(ends[1].stores)) return true;
    return this.results(instance).some(r => {
      const p = this.entries[r].writes[0];
      return ends[0].machine.regs[p] !== ends[1].machine.regs[p];
    });
  }

  /** Which bits of its register a store writes. */
  storedBits(at) {
    return { sb: 0xFF, sh: 0xFFFF, sw: -1 }[this.code[at].name];
  }

  behindJumps(at) {
    while (this.code[at]?.name === "jal" && this.code[at].rd === 0) at += this.code[at].imm / 4;
    return at;
  }

  get(machine, place) {
    return place < REGISTERS ? machine.regs[place] : place === TONE_PLACE ? machine.toneP : machine.ram8[place - REGISTERS];
  }

  put(machine, place, value) {
    if (place < REGISTERS) machine.regs[place] = value;
    else if (place === TONE_PLACE) machine.toneP = value & 0xFFFF;
    else machine.ram8[place - REGISTERS] = value;
  }

  copy(from, to, place, owner) {
    this.put(to, place, this.get(from, place));
    owner.delete(place);
  }
}
