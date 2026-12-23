// A chip with broken gates: engine G in which the output of any gate can be held at 0 or 1
// (hw/README.md). Runs in node and in the browser.
//
//   const chip = new BrokenChip(module, table);      build/gates_forced.wasm compiled, build/gates_forced.json
//   chip.load(image);  chip.start();                 the power goes on, reset is over
//   chip.hold(net, 1);                               net: a number of build/netlist.json
//   chip.run(16384);                                 fewer cycles if the program stops or if there is a clash

export const RESET_CYCLES = 2;
const STATE = ["pc", "time", "tone_p", "tone_c", "spk", "k1", "k2", "halted", "fault"];      // the order of g_state

export class BrokenChip {
  constructor(module, table) {
    const { exports } = new WebAssembly.Instance(module), words = (address, n) => new Uint32Array(exports.memory.buffer, address, n);
    this.exports = exports;
    this.places = table.force;
    this.counting = new Set(table.counting);
    this.busWord = new Map(table.buses.map(({ name, word }) => [name, word]));
    this.netWord = table.netWord;
    this.netBit = table.netBit;
    this.words = words(exports.g_words(), table.words);
    this.held = words(exports.g_held(), table.forceWords);
    this.level = words(exports.g_level(), table.forceWords);
    this.rom = words(exports.g_rom(), 4096);
    this.tables = words(exports.g_tables(), 512);
    this.ram = words(exports.g_ram(), 1536);
    this.regs = words(exports.g_regs(), 16);
    this.state = words(exports.g_state(), STATE.length);
    this.free();
  }

  load({ rom, tables }) {
    this.rom.fill(0);
    this.rom.set(rom);
    this.tables.fill(0);
    this.tables.set(tables);
  }

  /** Power on and two cycles of reset, with whatever is broken being broken already. */
  start() {
    const { exports } = this;
    exports.g_power_up();
    exports.g_no_clash();
    exports.g_set_keys(0);
    exports.g_set_reset(1);
    exports.g_run(RESET_CYCLES);
    exports.g_set_reset(0);
  }

  /** Takes over the state of a machine of engine E (emu/machine.mjs), the key pads included. */
  take({ pc, time, toneP, toneC, spk, k1, k2, halted, fault, regs, ram, keys }) {
    this.state.set([pc, time, toneP, toneC, spk, k1, k2, halted, fault]);
    this.regs.set(regs);
    this.ram.set(ram);
    this.exports.g_no_clash();
    this.exports.g_set_reset(0);
    this.setKeys(keys);
  }

  /** Works out all nets of the coming cycle without running it. */
  settle() { this.exports.g_settle(); }

  canHold(net) { return this.places[net] !== null; }

  /** Holds the output of a gate at a value from now on. */
  hold(net, value) {
    if (!this.canHold(net)) throw new Error(`net ${net} cannot be held`);
    const [word, bit, inverted] = this.places[net], one = 1 << bit;
    this.held[word] |= one;
    if ((value ^ inverted) === 1) this.level[word] |= one; else this.level[word] &= ~one;
    if (this.counting.has(net)) this.exports.g_may_skip(0);
  }

  /** Repairs everything. What it has done to the state of the machine stays. */
  free() {
    this.held.fill(0);
    this.level.fill(0);
    this.exports.g_no_clash();
    this.exports.g_may_skip(1);
  }

  setKeys(bits) { this.exports.g_set_keys(bits); }
  run(n) { return this.exports.g_run(n); }
  get(name) { return this.state[STATE.indexOf(name)]; }

  /** True if the gates tried something whose result depends on currents (two open rows of the
   *  RAM, a bit pulled both ways). This engine cannot go on from there. */
  get clash() { return this.exports.g_clash() !== 0; }

  /** The value of a net in the last cycle that was run. */
  value(net) { return this.words[this.netWord[net]] >>> this.netBit[net] & 1; }
  bus(name) { return this.words[this.busWord.get(name)]; }
}
