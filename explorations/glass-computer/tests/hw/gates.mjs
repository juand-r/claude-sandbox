// Engine G (build/gates.wasm) for the tests in node.
import { readFileSync } from "node:fs";
import { join } from "node:path";

export const BUILD = join(import.meta.dirname, "..", "..", "build");
// Order of the words of g_state, with the names that engine E uses for them.
export const STATE = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];

export async function loadGates(folder = BUILD) {
  const { instance } = await WebAssembly.instantiate(readFileSync(join(folder, "gates.wasm")), {});
  const g = instance.exports;
  const words = (address, n) => new Uint32Array(g.memory.buffer, address, n);
  const gates = {
    run: (n) => g.g_run(n) >>> 0,
    step: g.g_step, settle: g.g_settle, setReset: g.g_set_reset, setKeys: g.g_set_keys, powerUp: g.g_power_up,
    rom: words(g.g_rom(), 4096), tables: words(g.g_tables(), 512), ram: words(g.g_ram(), 1536),
    regs: words(g.g_regs(), 16), state: words(g.g_state(), STATE.length), start: g.g_words(), memory: g.memory,
    load({ rom, tables }) {
      gates.rom.fill(0); gates.rom.set(rom);
      gates.tables.fill(0); gates.tables.set(tables);
    },
  };
  return gates;
}
