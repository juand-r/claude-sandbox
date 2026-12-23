// Test material: the chip with a program in it, and random moments to look at.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { Machine } from "../../emu/machine.mjs";
import { Circuit, Wires } from "../../why/wires.mjs";
import { json, ROOT } from "./play.mjs";

const parts = { netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") };
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));

export const chipWith = image => new Wires(new Circuit(parts, image), module);

/** A moment of a recorded game in which the machine does not sleep: a machine that is
 *  about to run this cycle. */
export function awake(history, random) {
  for (;;) {
    const machine = history.stateAt(Math.floor(3 + random() * (history.cycle - 40000)));
    machine.run(16384 - machine.time % 16384);           // to the next tick
    machine.run(Math.floor(1 + random() ** 2 * 3000));   // and some way into the work after it
    if (history.image.asm[machine.pc / 4] !== "wfi") return machine;
  }
}

/** A case of tests/hw/programs.py that has a new state for every cycle: a machine in the
 *  state of cycle k. The registers are made to suit the instruction. */
export function fuzzed({ rom, tables, events }, k) {
  const machine = new Machine({ rom, tables }), [, { reset, keys, state: { regs, tone_p, tone_c, ...rest } }] = events[k];
  machine.powerUp();
  Object.assign(machine, rest, { toneP: tone_p, toneC: tone_c, cycle: k });
  machine.regs.set(regs);
  machine.setReset(reset);
  machine.setKeys(keys);
  return machine;
}
