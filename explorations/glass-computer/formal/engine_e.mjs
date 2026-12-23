// Runs the cases of tests/hw/programs.py on engine E, for test_spec.py.
//
//     node formal/engine_e.mjs CASES.json OUT
//
// OUT, in 32-bit words, for every case: the RAM at power-up, and then for every clock
// cycle the pads (reset, keys) and all state before and after the cycle, see `state`.
import { readFileSync, writeFileSync } from "node:fs";
import { crc32 } from "../emu/crc.mjs";
import { Machine } from "../emu/machine.mjs";

const NAMES = { tone_p: "toneP", tone_c: "toneC" };          // where engine E has other names

const state = (m) => [m.pc, m.time, m.toneP, m.toneC, m.spk, m.k1, m.k2, m.halted, m.fault, ...m.regs, crc32(m.ram)];

const [, , casesFile, outFile] = process.argv;
const parts = [];
for (const { rom, tables, cycles, events } of JSON.parse(readFileSync(casesFile, "utf8"))) {
  const machine = new Machine({ rom, tables }), pads = { reset: 0, keys: 0 }, words = [];
  parts.push(Uint32Array.from(machine.ram));
  for (let cycle = 0, next = 0; cycle < cycles; cycle++) {
    for (; next < events.length && events[next][0] === cycle; next++) {
      const { state: forced = {}, ...change } = events[next][1];
      Object.assign(pads, change);
      for (const [name, value] of Object.entries(forced)) {
        if (name === "regs") machine.regs.set(value);
        else machine[NAMES[name] ?? name] = value;
      }
    }
    machine.setReset(pads.reset);
    machine.setKeys(pads.keys);
    words.push(pads.reset, pads.keys, ...state(machine));
    machine.step();
    words.push(...state(machine));
  }
  parts.push(Uint32Array.from(words));
}
writeFileSync(outFile, Buffer.concat(parts.map((p) => Buffer.from(p.buffer))));
