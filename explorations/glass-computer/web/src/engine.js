// Engine G, the gate-level simulator (docs/ARCHITECTURE.md, section 7.3), and
// engine T, the transistor-level simulator (tsim/tsim.c), behind small interfaces.
import { SHOWN, SHOWN_SHIFT } from "./data.js";

export const CLOCK = 1048576;            // cycles per second of the real chip
export const TICK = 16384;               // cycles between two wake-ups
const RESET_CYCLES = 2;                  // so many cycles with reset on after power-up
const FLIPFLOPS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];     // the words of g_state, with the names of emu/machine.mjs
const HALF_CYCLE = Math.round(1e12 / CLOCK / 2);   // picoseconds that the clock is high, and low

// Buses that the page reads by name (section 3 of the contract).
const NEEDED = "pc ir imm rs1 rs2 opb sum result target loaded storedata time stall taken regwrite memwrite memread".split(" ");

export async function startGates({ gates, wasm, program }) {
  const { instance } = await WebAssembly.instantiate(wasm, {});
  return new GateEngine(instance.exports, gates, program);
}

class GateEngine {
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
    this.settle();
    this.cycle = RESET_CYCLES;             // number of the cycle that runs next, counted from power-up
    this.keys = 0;
  }
  setKeys(bits) { this.keys = bits; this.exports.g_set_keys(bits); }
  /** Runs n cycles. Afterwards `words` holds the settled values of the last one. */
  run(n) {
    const did = this.exports.g_run(n);
    this.cycle += did;
    return did;
  }
  settle() { this.exports.g_settle(); }
  /** The whole state, to come back to it later with restore(). */
  save() { return { memory: this.exports.memory.buffer.slice(0), cycle: this.cycle, keys: this.keys }; }
  restore({ memory, cycle, keys }) {
    new Uint8Array(this.exports.memory.buffer).set(new Uint8Array(memory));
    Object.assign(this, { cycle, keys });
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
    // Nets with a known value, by where the value comes from.
    const { netG, nets } = chip;
    this.known = [];
    nets.forEach((_, n) => { if (netG[n] && chip.netT[n] >= 0) this.known.push([chip.netT[n], ...netG[n]]); });
    this.bits = [];                        // [net of engine T, RAM bit]
    map.forEach((code, t) => { if (code >>> SHOWN_SHIFT === SHOWN.bit) this.bits.push([t, code & 0xFFFFFFF]); });
    this.registers = [];                   // [net of engine T, register, bit]
    for (let r = 1; r < 16; r++) for (let b = 0; b < 32; b++) this.registers.push([this.transistorNet(`regs.x${r}[${b}].q`), r, b]);
  }

  transistorNet(name) {
    const t = this.chip.netT[this.chip.netIndex.get(name) ?? -1] ?? -1;
    if (t < 0) throw new Error(`Engine T needs the net ${name}, which has no number there`);
    return t;
  }

  /** Takes over the settled state of a cycle: all words, the registers as they were
   *  before the clock edge that ended it, and the RAM. Engine T finds the other nets, for
   *  example the bit lines of the memories. After a read or a write its first guess for them
   *  needs time to settle. Then the settled state is put in once more, and it must stand
   *  still and contain everything that was given. */
  inject(words, regs, ram) {
    const { e, known, bits, registers } = this, state = new Uint8Array(e.memory.buffer, this.stateAt, this.nets), WORK_IT_OUT = 2;
    state.fill(WORK_IT_OUT);
    state[0] = 0; state[1] = 1;
    for (const [t, w, b] of known) state[t] = (words[w] >>> b) & 1;
    for (const [t, bit] of bits) state[t] = (ram[bit >> 5] >>> (bit & 31)) & 1;
    for (const [t, r, b] of registers) state[t] = (regs[r] >>> b) & 1;
    e.t_log(0, 0);
    if (e.t_inject(this.stateAt)) {
      const settled = new Uint8Array(e.memory.buffer, e.t_values(), this.nets), moved = state.reduce((n, v, t) => n + (v !== WORK_IT_OUT && v !== settled[t]), 0);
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
    const values = new Uint8Array(this.e.memory.buffer, this.e.t_values(), this.nets);
    this.map.forEach((code, t) => { if (code) visit(code, values[t]); });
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
