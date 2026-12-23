// Runs to compare with, as simple as possible: a machine that starts at power-up and gets
// its keys one cycle at a time from a function. Of why/ this uses only the recorded key list.

import { decode, Machine, RAM_BASE, TICK_CYCLES } from "../../emu/machine.mjs";
import { KEY_NAMES } from "../../why/history.mjs";

const RESET_CYCLES = 2, STORE_SIZE = { sb: 1, sh: 2, sw: 4 };

/** The machine as it is before a cycle. pads(cycle): the keys that are down, by default the
 *  recorded ones. change: { cycle, step(machine) } does something in one cycle in place of
 *  machine.run(1). */
export function plainRun(history, cycle, pads = c => history.keysAt(c), change = null) {
  const machine = new Machine(history.image);
  machine.setReset(1);
  machine.run(RESET_CYCLES);
  machine.setReset(0);
  const stops = [...history.keyEvents.map(([c]) => c), change?.cycle ?? cycle, cycle].filter(c => c <= cycle).sort((a, b) => a - b);
  for (const stop of stops) {
    machine.setKeys(pads(machine.cycle));
    machine.run(stop - machine.cycle);
    machine.setKeys(pads(machine.cycle));
    if (stop === change?.cycle && machine.cycle === stop) change.step(machine);
  }
  machine.setKeys(pads(machine.cycle));
  return machine;
}

/** The key pads without some presses, or with another key down in their place. */
export const padsWithout = (list, gone, instead = null) => cycle => {
  const isDown = p => p.down <= cycle && cycle < p.up, isGone = p => gone.some(q => q.index === p.index);
  return KEY_NAMES.reduce((bits, _, key) => bits | (list.some(p => p.key === key && isDown(p) && !isGone(p)) || (key === instead && gone.some(isDown))) << key, 0);
};

/** One instruction whose write is lost, or is another number. */
export const writeOther = (cycle, value = null) => ({ cycle, step(machine) {
  const { regs, ram, toneP } = machine.snapshot(), { rd } = decode(machine.rom[machine.pc >>> 2]);
  machine.run(1);
  machine.regs.set(regs);
  machine.ram.set(ram);
  machine.toneP = toneP;
  if (value !== null) machine.regs[rd] = value;
} });

/** One branch that leads to another place. */
export const goTo = (cycle, pc) => ({ cycle, step(machine) { machine.run(1); machine.pc = pc; } });

const instructionAt = machine => decode(machine.rom[machine.pc >>> 2]);

/** Lets a plain run go on until the program sleeps in the last cycle before a tick, or has
 *  come to its end. Returns false if it does not within `ticks`. */
export function rest(machine, pads, ticks = 20) {
  for (let n = 0; n < ticks; n++) {
    if (!machine.halted && machine.time % TICK_CYCLES !== TICK_CYCLES - 1) walk(machine, machine.cycle + TICK_CYCLES - 1 - machine.time % TICK_CYCLES, pads);
    if (machine.halted) return machine.fault === 0;
    if (instructionAt(machine).name === "wfi") return true;
    walk(machine, machine.cycle + 1, pads);
  }
  return false;
}

const LONGEST_STEP = 4096;

function walk(machine, cycle, pads) {
  while (machine.cycle < cycle && !machine.halted) {
    machine.setKeys(pads(machine.cycle));
    let n = Math.min(cycle - machine.cycle, LONGEST_STEP);
    while (n > 1 && pads(machine.cycle + n - 1) !== pads(machine.cycle)) n = n >>> 1;            // no key changes on the way
    machine.run(n);
  }
  machine.setKeys(pads(machine.cycle));
}

/** Runs a history again, one instruction after the other, and calls visit({ cycle, pc, address,
 *  size, before, after }) for every one. size: how many bytes it stored, 0 if it is no store.
 *  before and after: the whole word of the RAM that it wrote to, null outside of the RAM. */
export function eachInstruction(history, visit, from = RESET_CYCLES, until = history.cycle) {
  const machine = history.stateAt(from);
  const wordAt = address => machine.ram[(address - RAM_BASE) >>> 2] ?? null;
  while (machine.cycle < until && !machine.halted) {
    const { cycle, pc } = machine, { name, rs1, imm } = instructionAt(machine), size = STORE_SIZE[name] ?? 0;
    if (name === "wfi") {
      history.follow(machine, Math.min(until, cycle + TICK_CYCLES - machine.time % TICK_CYCLES));
      visit({ cycle, pc, address: 0, size, before: null, after: null });
      continue;
    }
    const address = size ? machine.regs[rs1] + imm >>> 0 : 0, before = size ? wordAt(address) : null;
    history.follow(machine, cycle + 1);
    visit({ cycle, pc, address, size, before, after: size ? wordAt(address) : null });
  }
}

/** The same for the stores alone. */
export function eachStore(history, visit, from, until) {
  eachInstruction(history, step => { if (step.size > 0) visit(step); }, from, until);
}
