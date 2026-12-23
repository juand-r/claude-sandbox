// Engine G, the gate-level simulator (docs/ARCHITECTURE.md, section 7.3), and
// engine T, the transistor-level simulator (tsim/tsim.c), behind small interfaces.
import { LINES, LINES_W, SHOWN, SHOWN_SHIFT } from "./data.js";

export const CLOCK = 1048576;            // cycles per second of the real chip
export const TICK = 16384;               // cycles between two wake-ups
const RESET_CYCLES = 2;                  // so many cycles with reset on after power-up
const FLIPFLOPS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];     // the words of g_state, with the names of emu/machine.mjs
const HALF_CYCLE = Math.round(1e12 / CLOCK / 2);   // picoseconds that the clock is high, and low
const INDEX = 2 ** SHOWN_SHIFT - 1;         // the lower bits of an entry of chip.map, see SHOWN in data.js
const WORK_IT_OUT = 2;                   // in place of a value: engine T finds this net out by itself

// Buses that the page reads by name (section 3 of the contract).
const NEEDED = "pc ir imm rs1 rs2 opb sum result target loaded storedata time stall taken regwrite memwrite memread".split(" ");

export async function startGates({ gates, wasm, program }) {
  const { instance } = await WebAssembly.instantiate(wasm, {});
  return new GateEngine(instance.exports, gates, program);
}

export class GateEngine {
  constructor(exports, gates, program) {
    const e = this.exports = exports, words = (address, n) => new Uint32Array(e.memory.buffer, address, n);
    this.busWord = Object.fromEntries(gates.buses.map((b) => [b.name, b.word]));       // place in words
    for (const name of NEEDED) if (this.busWord[name] === undefined) throw new Error(`Engine G does not know the bus ${name}`);
    this.words = words(e.g_words(), gates.words);
    this.ram = words(e.g_ram(), 1536);
    this.regs = words(e.g_regs(), 16);
    const s = words(e.g_state(), 9);
    this.state = { get pc() { return s[0]; }, get time() { return s[1]; }, get tone() { return s[2]; }, get keys() { return s[6]; }, get halted() { return s[7]; }, get fault() { return s[8]; } };
    this.rom = words(e.g_rom(), 4096);
    this.tables = words(e.g_tables(), 512);
    this.flipflops = s;
    this.before = this.regs.slice();       // the registers before the last cycle: what its instruction has read
    this.load(program);
  }
  load(program) {
    this.rom.fill(0); this.rom.set(program.rom);
    this.tables.fill(0); this.tables.set(program.tables);
    this.powerUp();
  }
  /** Power on, two cycles of reset. The next cycle is cycle 2 of a recorded run. */
  powerUp() {
    this.exports.g_power_up();
    this.exports.g_set_reset(1);
    this.exports.g_run(RESET_CYCLES);
    this.exports.g_set_reset(0);
    this.cycle = RESET_CYCLES;             // number of the cycle that runs next, counted from power-up
    this.keys = 0;
    this.settle();
  }
  setKeys(bits) { this.keys = bits; this.exports.g_set_keys(bits); }
  /** Runs n cycles and returns how many it ran: less only if the program stops. Afterwards
   *  `words` holds the settled values of the last one. Its number is `shown`. */
  run(n) {
    const { exports } = this;
    let did = n > 1 ? exports.g_run(n - 1) : 0;
    if (n > 0 && did >= n - 1) { this.before.set(this.regs); did += exports.g_run(1); }
    this.cycle += did;
    if (did) this.shown = this.cycle - 1;
    return did;
  }
  /** Works out the values of the cycle that runs next, without running it. */
  settle() { this.exports.g_settle(); this.shown = this.cycle; }
  /** The whole state, to come back to it later with restore(). */
  save() { return { memory: this.exports.memory.buffer.slice(0), cycle: this.cycle, shown: this.shown, keys: this.keys, before: this.before.slice() }; }
  restore({ memory, before, ...rest }) {
    new Uint8Array(this.exports.memory.buffer).set(new Uint8Array(memory));
    this.before.set(before);
    Object.assign(this, rest);
  }
  // The state in the form that engine E and the record of the past use (emu/machine.mjs).
  /** Flip-flops, registers and RAM in one array, in this order. */
  take() {
    const { flipflops, regs, ram } = this, all = new Uint32Array(flipflops.length + regs.length + ram.length);
    all.set(flipflops); all.set(regs, flipflops.length); all.set(ram, flipflops.length + regs.length);
    return all;
  }
  snapshot() {
    const { flipflops, regs, ram, cycle, keys } = this;
    return { ...Object.fromEntries(FLIPFLOPS.map((name, i) => [name, flipflops[i]])), regs: regs.slice(), ram: ram.slice(), cycle, keys };
  }
  /** Is this the state of the engine, bit for bit? */
  isIn(state) {
    const { flipflops, regs, ram } = this, equal = (own, other) => own.every((word, i) => word === other[i] >>> 0);
    return this.cycle === state.cycle && equal(flipflops, FLIPFLOPS.map((name) => state[name])) && equal(regs, state.regs) && equal(ram, state.ram);
  }
  /** Goes to a state that snapshot() or engine E has given. `words` then holds the settled
   *  values of the cycle that runs next. */
  put(state) {
    FLIPFLOPS.forEach((name, i) => { this.flipflops[i] = state[name]; });
    this.regs.set(state.regs);
    this.ram.set(state.ram);
    this.cycle = state.cycle;
    this.setKeys(state.keys);
    this.settle();
  }
}

/** Engine T plays single clock cycles as lists of timed events. */
export class WaveEngine {
  static async start({ wasm, netlist, map }, chip) {
    const { instance } = await WebAssembly.instantiate(wasm, {});
    return new WaveEngine(instance.exports, new Uint8Array(netlist), map, chip);
  }

  constructor(exports, file, map, chip) {
    Object.assign(this, { e: exports, map, chip });
    const need = (bytes) => {              // room behind everything so far, on a multiple of 16
      const at = this.top, missing = at + bytes - exports.memory.buffer.byteLength;
      if (missing > 0) exports.memory.grow(Math.ceil(missing / 65536));
      this.top = (at + bytes + 15) & ~15;
      return at;
    };
    this.top = (exports.t_heap() + 15) & ~15;
    const at = need(file.length);
    new Uint8Array(exports.memory.buffer, at, file.length).set(file);
    const size = exports.t_size(at);
    if (!size) throw new Error("The transistor netlist is damaged");
    this.transistors = new DataView(file.buffer, file.byteOffset).getUint32(12, true);      // section 7.4 of the contract
    const error = exports.t_load(at, need(size), size);
    if (error) throw new Error(`Engine T cannot load the transistors: error ${error}`);
    this.nets = map.length;
    this.logSize = 1 << 17;
    this.stateAt = need(this.nets);
    this.logAt = need(12 * this.logSize);
    const pins = ["clk", "reset", "key[0]", "key[1]", "key[2]", "key[3]", "key[4]", "key[5]"].map((n) => this.transistorNet(n));
    const pinsAt = need(4 * pins.length);
    new Uint32Array(exports.memory.buffer, pinsAt, pins.length).set(pins);
    if (exports.t_pins(pinsAt)) throw new Error("Engine T does not accept the pads");
    this.info = exports.t_info();
    // Nets whose value the page knows, three numbers for each: net of engine T, and where the
    // value comes from. For a memory cell and a register the last one is 1 on the side that
    // holds the opposite.
    const { netG, nets } = chip;
    this.known = Uint32Array.from(nets.flatMap((_, n) => (netG[n] && chip.netT[n] >= 0 ? [chip.netT[n], ...netG[n]] : [])));
    this.bits = Uint32Array.from([...map].flatMap((code, t) => { const kind = code >>> SHOWN_SHIFT; return kind === SHOWN.bit || kind === SHOWN.opposite ? [t, code & INDEX, kind === SHOWN.opposite ? 1 : 0] : []; }));
    this.registers = Uint32Array.from(Array.from({ length: 15 * 32 }, (_, i) => i + 32).flatMap((i) => ["q", "qb"].flatMap((side, k) => [this.transistorNet(`regs.x${i >> 5}[${i & 31}].${side}`), i, k])));
    this.visible = Uint32Array.from([...map.keys()].filter((t) => map[t] && map[t] >>> SHOWN_SHIFT !== SHOWN.opposite));
    this.columns = this.visible.filter((t) => {              // the bit lines of the RAM
      const at = map[t] & INDEX, line = at % LINES_W;
      return map[t] >>> SHOWN_SHIFT === SHOWN.line && chip.macros[Math.floor(at / LINES_W)].kind === "ram" && line >= LINES.colA && line < LINES.at;
    });
  }

  transistorNet(name) {
    const t = this.chip.netT[this.chip.netIndex.get(name) ?? -1] ?? -1;
    if (t < 0) throw new Error(`Engine T needs the net ${name}, which has no number there`);
    return t;
  }

  /** Takes over the settled state of a cycle: all words, the registers as they were before the
   *  clock edge that ended it, and the RAM. Engine T finds the other nets by itself. The bit
   *  lines of the RAM begin high, as before every access, and the open row then pulls some of
   *  them low. When that has settled, the state is put in once more: it must stand still and
   *  contain everything that was given. */
  inject(words, regs, ram) {
    const { e, known, bits, registers } = this, state = new Uint8Array(e.memory.buffer, this.stateAt, this.nets);
    const bitOf = (memory, i) => (memory[i >> 5] >>> (i & 31)) & 1;
    state.fill(WORK_IT_OUT);
    state[0] = 0; state[1] = 1;
    for (let i = 0; i < known.length; i += 3) state[known[i]] = (words[known[i + 1]] >>> known[i + 2]) & 1;
    for (let i = 0; i < bits.length; i += 3) state[bits[i]] = bitOf(ram, bits[i + 1]) ^ bits[i + 2];
    for (let i = 0; i < registers.length; i += 3) state[registers[i]] = bitOf(regs, registers[i + 1]) ^ registers[i + 2];
    for (const t of this.columns) state[t] = 1;
    e.t_log(0, 0);
    if (e.t_inject(this.stateAt)) {
      const settled = new Uint8Array(e.memory.buffer, e.t_values(), this.nets);
      for (const t of this.columns) state[t] = settled[t];
      let moved = 0;
      for (let t = 0; t < state.length; t++) if (state[t] !== WORK_IT_OUT && state[t] !== settled[t]) moved++;
      if (moved) throw new Error(`Engine T could not take over the state: ${moved} nets do not stay where engine G has them`);
      state.set(settled);
      const wrong = e.t_inject(this.stateAt);
      if (wrong) throw new Error(`Engine T could not take over the state: ${wrong} nets do not settle`);
    }
    e.t_log(this.logAt, this.logSize);
  }

  setKeys(bits) { this.e.t_set_keys(bits); }

  /** One clock cycle. Events come in the order of time (picoseconds since the rising
   *  edge). The quiet times after the wave, with the clock high and low, are cut out;
   *  `fall` is when the clock falls on this shortened time line. */
  cycle() {
    const { e } = this, problems = e.t_cycle(HALF_CYCLE, HALF_CYCLE), n = e.t_log_count();
    if (problems) throw new Error(`Engine T reports ${problems} electrical problems in this cycle`);
    if (n >= this.logSize) throw new Error(`More than ${this.logSize} events in one cycle`);
    const log = new Uint32Array(e.memory.buffer, this.logAt, 3 * n);
    const wave = { count: n, time: new Float64Array(n), what: new Uint32Array(n), value: new Uint8Array(n), fall: 0, end: 0 };
    let last = 0;
    for (let i = 0; i < n; i++) if (log[3 * i] < HALF_CYCLE) last = log[3 * i];
    wave.fall = last * 1.08 + 200;
    for (let i = 0; i < n; i++) {
      const t = log[3 * i], net = log[3 * i + 1];
      wave.time[i] = t < HALF_CYCLE ? t : t - HALF_CYCLE + wave.fall;
      wave.what[i] = this.map[net & 0x3FFFFFFF];
      wave.value[i] = net >>> 30;
    }
    wave.end = n ? wave.time[n - 1] : 0;
    return wave;
  }

  /** Calls visit(what, value) for every net that the page shows. */
  eachValue(visit) {
    const values = new Uint8Array(this.e.memory.buffer, this.e.t_values(), this.nets), { map, visible } = this;
    for (let i = 0; i < visible.length; i++) visit(map[visible[i]], values[visible[i]]);
  }

  /** Names of nets on which the two engines differ, at most `limit`. */
  differences(words, limit = 5) {
    const out = [], { chip } = this;
    for (let n = 0; n < chip.nets.length && out.length < limit; n++) {
      const g = chip.netG[n];
      if (g && chip.netT[n] >= 0 && this.e.t_value(chip.netT[n]) !== ((words[g[0]] >>> g[1]) & 1)) out.push(chip.nets[n]);
    }
    return out;
  }
}
