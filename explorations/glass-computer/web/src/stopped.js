// A chip whose program has stopped or sleeps. Engine G stops with the program, but the clock of the chip does
// not: time, the tone generator and the flip-flops behind the keys go on. World b needs this, because its program
// may have stopped while that of world a goes on. Used by the page and by its worker.
import { Machine } from "../../emu/machine.mjs";

const FIXED = ["pc", "toneP", "halted", "fault"], KEPT = ["regs", "ram"];        // what only an instruction can change

/** Between these two states, has nothing moved but time, tone and keys? */
export const onlyTimeMoved = (before, after) => FIXED.every((name) => before[name] === after[name]) && KEPT.every((name) => before[name].every((word, i) => word === after[name][i]));

/** The state of a machine without an instruction to carry out, n cycles later, by the formulas of engine E. */
export function standStill(state, n) {
  const machine = Object.assign(Object.create(Machine.prototype), state);
  if (n > 0) { machine.advanceTone(n); machine.advance(n); }
  return machine;
}

/** Lets an engine go on for n cycles after its program has stopped. On a broken chip more may move than time. The gates
 *  themselves go through the first cycle, which shows it, and through the last one, so that its values are on the wires.
 *    engine    { exports, cycle, snapshot(), put(state) }, as in engine.js
 *    byGates   true if the broken gate belongs to one of the counters, which the formulas do not know */
export function standOn(engine, n, byGates = false) {
  const step = (k) => { engine.exports.g_step(k); engine.cycle += k; }, before = engine.snapshot();
  step(1);
  if (n > 2) {
    const after = engine.snapshot();
    if (byGates || !onlyTimeMoved(before, after)) step(n - 2); else engine.put(standStill(after, n - 2));
  }
  if (n > 1) step(1);
}
