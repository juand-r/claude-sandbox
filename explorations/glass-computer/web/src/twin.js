// Two worlds side by side. World a is the machine of the page. World b is a second engine G
// that goes through the same clock cycles with other keys. This module keeps them in step and
// knows for every wire, line and memory cell in which of the two worlds it is high.
//
//   const twin = new Twin(machine, await startGates(data), past);
//   twin.begin({ press, instead });
//   twin.put(await split.both(cycle));                   both worlds in the state before a cycle
//   machine.recorded = twin.along(machine.recorded);     from now on world b goes along with machine.run()
//   twin.collect(); marks.differ(twin.differ);           once for every picture
//   twin.count();                                        how much differs in the cycle on the wires
//
// In slow motion both worlds are played by engine T, see twin-waves.js.
import { changedKeys } from "../../why/history.mjs";
import { LINES, LINES_W } from "./data.js";
import { SCREEN_BYTES } from "./places.js";
import { WHOLE_PICTURES } from "./sim.js";

export const SAME = 0, ONLY_A = 1, ONLY_B = 2;         // for every thing: the same in both worlds, or high in one of them
const FOLLOWS = 2 ** 23;                               // cycles that world b can run at once without a pause in the picture
const PIXEL_BITS = 0x55555555;                         // the lower one of the two bits of every pixel
const REGISTERS = 16, BANK_ROWS = 256;

/** Number of ones in a word. */
export function ones(x) {
  x -= (x >>> 1) & 0x55555555;
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  return Math.imul((x + (x >>> 4)) & 0x0F0F0F0F, 0x01010101) >>> 24;
}

/** How many bits of the registers and of the memory, and how many pixels, are different in two states. */
export function amounts(a, b, ramA = a.ram, ramB = b.ram) {
  const found = { registers: 0, memory: 0, pixels: 0 };
  for (let r = 1; r < REGISTERS; r++) found.registers += ones(a.regs[r] ^ b.regs[r]);
  for (let w = 0; w < ramA.length; w++) {
    const x = ramA[w] ^ ramB[w];
    if (!x) continue;
    found.memory += ones(x);
    if (4 * w < SCREEN_BYTES) found.pixels += ones((x | (x >>> 1)) & PIXEL_BITS);
  }
  return found;
}

export class Twin {
  /** machine: the machine of the page (sim.js). other: another engine G with the same program.
   *  past: knows the key changes (past.js). */
  constructor(machine, other, past) {
    Object.assign(this, { machine, other, past, keysOfB: null, looks: 0, lookedAt: null });
    this.peak = 0;                                     // the most wires that differed in one of the looks; whoever reads it may set it to 0
    const { chip } = machine, words = other.words.length;
    this.differ = { nets: new Uint8Array(chip.nets.length), lines: new Uint8Array(LINES_W * chip.macros.length), bits: new Uint8Array(32 * other.ram.length) };
    this.onlyA = new Uint32Array(words);               // for the words of engine G: what was high only in a when it last differed
    this.onlyB = new Uint32Array(words);
    this.isNet = new Uint32Array(words);               // some buses are wider than the wires that they have
    machine.netWord.forEach((w, i) => { this.isNet[w] |= 1 << machine.netBit[i]; });
    this.wireCount = machine.netWord.length;
    this.touched = new Uint8Array(other.ram.length);   // RAM words that are marked in `differ`
    this.registerNet = Array.from({ length: 32 * REGISTERS }, (_, i) => chip.netIndex.get(`regs.x${i >> 5}[${i & 31}].q`) ?? -1);
    this.still = { a: other.ram.slice(), b: other.ram.slice(), known: false };       // both memories at the last moment at which both programs slept
    this.kept = null;                                  // world b before its latest run, for engine T
  }

  /** From now on world b gets the recorded keys with this change: see changedKeys in why/history.mjs. */
  begin(change) { this.keysOfB = changedKeys(this.past, change); }

  get cycle() { return this.machine.engine.cycle; }
  /** Do both worlds stand in the same cycle, and show the same one? */
  get inStep() { const { other, machine: { engine } } = this; return other.cycle === engine.cycle && other.shown === engine.shown; }
  /** Does world b carry out an instruction in the cycle that is on the wires? The machine asks this too: see nextWave in sim.js. */
  get awake() { return !(this.other.words[this.other.busWord.stall] & 1) && !this.other.state.halted; }

  /** Shows a moment in both worlds: states for engine.put(). */
  put({ a, b }) {
    this.machine.show(a);
    this.other.put(b);
    this.forget();
  }
  /** World b alone, when world a has gone somewhere else by itself. b: its state before the cycle that world a shows. */
  putOther(b) {
    const { other, machine: { engine } } = this;
    other.put(b);
    if (engine.cycle > engine.shown) other.run(1);
    this.forget();
  }
  forget() { this.onlyA.fill(0); this.onlyB.fill(0); this.differ.lines.fill(0); this.looks = 0; this.lookedAt = this.kept = null; this.still.known = false; }

  /** Can world b catch up by running? If not, its state must come from past.split(). */
  get canFollow() {
    const { other, machine: { engine } } = this, behind = engine.cycle - other.cycle;
    return behind > 0 ? behind <= FOLLOWS : behind === 0 && engine.shown === engine.cycle;
  }
  /** World b catches up, and shows the same cycle: world a may have been put there, and shows the one that runs next. */
  meet() {
    const { other, machine: { engine } } = this;
    this.follow();
    if (engine.shown === engine.cycle) other.settle();
    this.forget();
  }

  /** World b goes on to the cycle in which world a is, with its own keys on the way. */
  follow() {
    const { other, past: { keyEvents } } = this, { cycle } = this.machine.engine;
    while (other.cycle < cycle && !other.state.halted) {
      const bits = this.keysOfB(other.cycle);
      if (bits !== other.keys) other.setKeys(bits);
      let next = cycle;
      for (let i = keyEvents.length - 1; i >= 0 && keyEvents[i][0] > other.cycle; i--) next = Math.min(next, keyEvents[i][0]);
      other.run(next - other.cycle);
    }
  }

  /** For machine.recorded, which decides how far the machine may run and hears that it has run (see
   *  demo.js and travel.js). `inner` is who had this place before, or null. World b goes along. */
  along(inner) {
    const twin = this;
    return {
      inner,
      isTwin: true,
      room() { return inner?.room() ?? Infinity; },
      proceed() {
        if (twin.cycle !== twin.lookedAt) {
          if (twin.machine.slow) twin.keep();
          twin.follow();
          twin.look();
        }
        inner?.proceed();
      },
      get awake() { return twin.awake; },
    };
  }
  keep() {
    const { shown, words, before, ram } = this.other;
    this.kept = { shown, words: words.slice(), before: before.slice(), ram: ram.slice() };
  }

  // ---- what differs

  /** Notes what differs in this cycle. During one picture many cycles pass, and this is called
   *  for some of them. For a wire that differed several times the last time counts. */
  look() {
    const { machine: { engine }, other, onlyA, onlyB, isNet, still } = this, a = engine.words, b = other.words, { stall } = other.busWord;
    let n = 0;
    this.lookedAt = this.cycle;
    for (let w = 0; w < isNet.length; w++) {
      const x = (a[w] ^ b[w]) & isNet[w];
      if (x) { onlyA[w] = (onlyA[w] & ~x) | (a[w] & x); onlyB[w] = (onlyB[w] & ~x) | (b[w] & x); n += ones(x); }
    }
    this.peak = Math.max(this.peak, n);
    if (this.looks++ === 0) this.differ.lines.fill(0);
    this.lookAtLines();
    if (a[stall] & b[stall] & 1) { still.a.set(engine.ram); still.b.set(other.ram); still.known = true; }
  }

  /** The row lines of the memories that are read or written in this cycle. */
  lookAtLines() {
    const { lines } = this.differ, a = this.rows(this.machine.engine), b = this.rows(this.other);
    for (let k = 0; k < a.length; k++) {
      if (a[k] === b[k]) continue;
      if (a[k] >= 0) lines[a[k]] = ONLY_A;
      if (b[k] >= 0) lines[b[k]] = ONLY_B;
    }
  }
  /** The lines that are high in a world: a row of the program, and a row of the tables and one of the RAM, or -1. */
  rows({ words: w, busWord: bus }) {
    const { macroRow } = this.machine, pc = (w[bus.pc] >>> 2) & 4095, a = w[bus.sum], area = (w[bus.memread] | w[bus.memwrite]) & 1 ? a >>> 16 : 0;
    const line = (name, row) => macroRow[name] * LINES_W + LINES.row + row;
    return [
      line(`rom${pc >> 8}`, pc % BANK_ROWS),
      area === 1 ? line(`tab${(a >>> 10) & 1}`, (a >>> 2) % BANK_ROWS) : -1,
      area === 2 ? line("ram", (a >>> 5) % BANK_ROWS) : -1,
    ];
  }

  /** The memories of both worlds, to be compared and shown. While time runs at speed one program may be in the
   *  middle of its work and its picture half done. Then they are those of the last moment at which both slept. */
  get memories() {
    const { machine, other, still } = this, isTorn = !machine.paused && machine.rate >= WHOLE_PICTURES && still.known;
    return isTorn ? [still.a, still.b] : [machine.engine.ram, other.ram];
  }

  /** Turns what was seen since the last picture into `differ`: one number for every net, line and
   *  RAM bit of the page. */
  collect() {
    if (this.looks === 0) this.look();
    const { machine, other, onlyA, onlyB, differ: { nets, lines, bits }, touched, registerNet, memories: [ramA, ramB] } = this, { netId, netWord, netBit, engine } = machine;
    for (const net of machine.inside) nets[net] = SAME;                    // only engine T knows them
    for (let i = 0; i < netId.length; i++) { const w = netWord[i], b = netBit[i]; nets[netId[i]] = ((onlyA[w] >>> b) & 1) | (((onlyB[w] >>> b) & 1) << 1); }
    for (let r = 1; r < REGISTERS; r++) for (let k = 0, x = engine.regs[r], y = other.regs[r]; k < 32; k++) { const net = registerNet[32 * r + k]; if (net >= 0) nets[net] = ((x >>> k) & 1) === ((y >>> k) & 1) ? SAME : (x >>> k) & 1 ? ONLY_A : ONLY_B; }
    for (const [net, at] of machine.chip.macroPins) lines[at] = nets[net];
    for (let w = 0; w < touched.length; w++) {
      const x = ramA[w], y = ramB[w];
      if (x === y && !touched[w]) continue;
      touched[w] = x === y ? 0 : 1;
      for (let k = 0; k < 32; k++) { const p = (x >>> k) & 1, q = (y >>> k) & 1; bits[32 * w + k] = p === q ? SAME : p ? ONLY_A : ONLY_B; }
    }
    onlyA.fill(0); onlyB.fill(0);
    this.looks = 0;
  }

  /** How many wires differ in this cycle. */
  get wires() {
    const a = this.machine.engine.words, b = this.other.words, { isNet } = this;
    let n = 0;
    for (let w = 0; w < isNet.length; w++) n += ones((a[w] ^ b[w]) & isNet[w]);
    return n;
  }
  /** How much differs in this cycle: { wires, registers, memory, pixels }. Registers and memory are
   *  counted in bits, and the memory contains the screen, as in why/worlds.mjs. */
  count() { return { wires: this.wires, ...amounts(this.machine.engine, this.other, ...this.memories) }; }
}
