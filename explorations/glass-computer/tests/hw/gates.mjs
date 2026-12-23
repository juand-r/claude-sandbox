// Engine G for the tests in node, with the same interface as engine E
// (emu/machine.mjs), so that a test can take either.
import { readFileSync } from "node:fs";
import { join } from "node:path";

export const ROOT = join(import.meta.dirname, "..", "..");
// The words of g_state, by the names that engine E uses for them.
export const STATE = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];

export class Gates {
  static async open(folder = join(ROOT, "build")) {
    const { instance } = await WebAssembly.instantiate(readFileSync(join(folder, "gates.wasm")), {});
    return new Gates(instance.exports);
  }
  constructor(exports) {
    const words = (address, n) => new Uint32Array(exports.memory.buffer, address, n);
    this.exports = exports;
    this.rom = words(exports.g_rom(), 4096);
    this.tables = words(exports.g_tables(), 512);
    this.ram = words(exports.g_ram(), 1536);
    this.ram8 = new Uint8Array(exports.memory.buffer, exports.g_ram(), 4 * 1536);
    this.regs = words(exports.g_regs(), 16);
    this.state = words(exports.g_state(), STATE.length);
  }
  load({ rom, tables }) {
    this.rom.fill(0); this.rom.set(rom);
    this.tables.fill(0); this.tables.set(tables);
  }
  powerUp() { this.exports.g_power_up(); this.reset = this.cycle = 0; }
  setReset(on) { this.exports.g_set_reset(on); this.reset = on; }
  setKeys(bits) { this.exports.g_set_keys(bits); }
  run(n) { const ran = this.exports.g_run(n); this.cycle += ran; return ran; }
  step() { this.exports.g_step(1); this.cycle++; }
}
STATE.forEach((name, i) => Object.defineProperty(Gates.prototype, name, {
  get() { return this.state[i]; },
  set(value) { this.state[i] = value; },
}));
