// Recorded runs (docs/ARCHITECTURE.md, section 7.6): a program, a number of
// clock cycles, the key changes, and the state at the end. Every engine must
// reach the same state from the same recording.

import { crc32 } from "./crc.mjs";
import { SCREEN_BYTES } from "./machine.mjs";

const RESET_CYCLES = 2;                          // reset is on in cycles 0 and 1

/** Switches the machine on and plays a run from its first to its last cycle.
 *  `cycles` counts from power-up, the two cycles of reset included. The machine
 *  must hold the program already. It may halt in the last cycle, not earlier. */
export function play(machine, { cycles, keys }) {
  if (!Number.isInteger(cycles) || cycles < RESET_CYCLES) throw new RangeError(`a run cannot have ${cycles} cycles`);
  let previous = 0;
  for (const [cycle] of keys) {
    if (!Number.isInteger(cycle) || cycle < previous || cycle > cycles) throw new RangeError(`key change at cycle ${cycle}: out of order, or outside the run`);
    previous = cycle;
  }

  const runTo = cycle => {
    machine.run(cycle - machine.cycle);
    if (machine.cycle !== cycle) throw new Error(`the machine halted after ${machine.cycle} of ${cycles} cycles, at address 0x${machine.pc.toString(16)}`);
  };
  machine.powerUp();
  machine.setReset(1);
  for (const [cycle, bits] of [...keys, [cycles, null]]) {
    if (machine.reset && cycle >= RESET_CYCLES) {
      runTo(RESET_CYCLES);
      machine.setReset(0);
    }
    runTo(cycle);
    if (bits !== null) machine.setKeys(bits);
  }
}

/** The "final" part of a recorded run, for the present state of the machine. */
export function finalState({ pc, time, regs, ram, ram8, halted, fault }) {
  return {
    pc, time,
    regs: Array.from(regs, v => v >>> 0),
    ram_crc32: crc32(ram),
    screen_crc32: crc32(ram8.subarray(0, SCREEN_BYTES)),
    halted, fault,
  };
}

/** Plays a run and throws unless it ends in the recorded state. */
export function check(machine, run) {
  play(machine, run);
  const found = finalState(machine), differences = [];
  // Other programs may write a register as a signed number, or true for 1.
  const same = (a, b) => typeof b === "number" || typeof b === "boolean" ? a === Number(b) >>> 0 : false;
  const compare = (what, a, b) => { if (!same(a, b)) differences.push(`${what} is ${a}, recorded ${b}`); };
  for (const field of Object.keys(found)) {
    if (field === "regs") found.regs.forEach((v, r) => compare(`x${r}`, v, run.final.regs[r]));
    else compare(field, found[field], run.final[field]);
  }
  if (differences.length > 0) throw new Error(`${run.program}, ${run.cycles} cycles: ${differences.join("; ")}`);
}

/** Plays a run and returns it with its final state filled in. */
export function record(machine, { program, cycles, keys }) {
  play(machine, { cycles, keys });
  return { program, cycles, keys, final: finalState(machine) };
}
