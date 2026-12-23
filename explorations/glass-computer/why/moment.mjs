// The moment at which two runs are compared, and how a run without some step gets there
// (docs/WHY.md, section 5).
//
// The program works after each tick and then sleeps. While it works, the screen can be
// half painted. So runs are compared at rest: in the last cycle before a tick, if the
// program sleeps then.
//
//   const moment = momentOf(history, cycle);      the end of the tick with this cycle
//   const world = without(history, change, moment);
//   world?.screen[128 * y + x]                    colour of a pixel without the step, 0 to 3

import { decode, TICK_CYCLES } from "../emu/machine.mjs";
import { replay } from "./history.mjs";

export const WIDTH = 128, HEIGHT = 144;
/** For so many more ticks a run may go on working before the comparison is given up. */
export const PATIENCE = 16;
const BYTES_PER_LINE = 32, PIXELS_PER_BYTE = 4;

/** The colours of all pixels, line by line, 0 to 3. */
export function screenOf({ ram8 }) {
  const screen = new Uint8Array(WIDTH * HEIGHT);
  for (let i = 0; i < screen.length; i++) screen[i] = ram8[i >>> 2] >>> 2 * (i & 3) & 3;
  return screen;
}

/** Is the work done? The program sleeps, or it has come to its end. */
export function isAtRest(machine) {
  return machine.halted ? machine.fault === 0 : decode(machine.rom[machine.pc >>> 2])?.name === "wfi";
}

/** Lets a run go on to the last cycle before the next tick at which it is at rest.
 *  advanceTo: see replay(). Returns false if the program does not rest for a long time or
 *  stops with a fault. */
export function goToRest(machine, advanceTo) {
  for (let ticks = 0; ticks <= PATIENCE; ticks++) {
    if (!machine.halted) advanceTo(machine.cycle + TICK_CYCLES - 1 - machine.time % TICK_CYCLES);
    if (isAtRest(machine)) return true;
    if (machine.halted) return false;
    advanceTo(machine.cycle + 1);                // over the tick
  }
  return false;
}

/** The moment that belongs to a cycle: { cycle, asked, isRest, screen, machine }.
 *  cycle: when to compare, asked: the cycle of the question. A program that never rests is
 *  compared in the cycle of the question itself, and isRest is false. */
export function momentOf(history, asked) {
  let machine = history.stateAt(asked);
  const isRest = goToRest(machine, cycle => history.follow(machine, cycle));
  if (!isRest) machine = history.stateAt(asked);
  return { cycle: machine.cycle, asked, isRest, screen: screenOf(machine), machine };
}

/** The world at a moment as it would be with a change (see replay): { screen, machine }, or
 *  null if there is no such moment: the run stops with a fault or does not come to rest. */
export function without(history, change, moment) {
  const from = Math.min(...[change].flat().map(c => c.press?.down ?? c.skipWriteAt ?? c.writeAt ?? c.flipAt));
  const run = replay(history, change, from), { machine } = run;
  run.advanceTo(moment.cycle);
  const isThere = moment.isRest ? isAtRest(machine) || goToRest(machine, cycle => run.advanceTo(cycle)) : !run.faulted;
  return isThere && run.missed === 0 ? { screen: screenOf(machine), machine } : null;
}
