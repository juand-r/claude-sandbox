// The screen by cause: which key press is each pixel due to? (docs/WHY.md, section 8)
//
//   const { owner, presses } = causeMap(history, cycle);
//   presses[owner[128 * y + x]]        the most recent press without which pixel x, y would
//                                      have another colour, undefined if there is none
//
// The machine runs once for each press, without it, the most recent press first.

import { presses, replay } from "./history.mjs";
import { arrive, momentOf } from "./moment.mjs";

export const NOBODY = -1;

/** Returns { owner, presses, unknown, cycle }.
 *  owner     one number for each pixel, line by line: a place in presses, or NOBODY
 *  presses   as presses(history), those before the question
 *  unknown   numbers of the presses without which the program stops with a fault or does not
 *            come to rest. They own nothing
 *  cycle     when the pixels were compared: at the end of the tick of the question
 *  onProgress({ done, total, press, owner }) is called after every press. The work stops if
 *  it returns false. since: presses that began before this cycle do not count. */
export function causeMap(history, cycle, onProgress = () => true, options = {}) {
  const steps = causeSteps(history, cycle, options);
  for (let step = steps.next(); ; step = steps.next()) {
    if (step.done) return step.value;
    if (onProgress(step.value) === false) return step.value.result;
  }
}

/** The same press by press, for a worker that wants to look at its messages in between. Gives
 *  { done, total, press, owner, result } after every press; result is what causeMap() would
 *  return at this point. */
export function* causeSteps(history, cycle, { since = 0 } = {}) {
  const moment = momentOf(history, cycle), all = presses(history).filter(p => p.down < cycle);
  const wanted = all.filter(p => p.down >= since).reverse(), unknown = [];
  const owner = new Int16Array(moment.screen.length).fill(NOBODY), result = { owner, presses: all, unknown, cycle: moment.cycle };
  let free = owner.length;                       // pixels without an owner
  for (const [k, press] of wanted.entries()) {
    const { failure, screen } = screenWithout(history, press, moment);
    if (failure !== null) unknown.push(press.index);
    else screen.forEach((colour, i) => {
      if (colour === moment.screen[i] || owner[i] !== NOBODY) return;
      owner[i] = press.index;
      free--;
    });
    yield { done: k + 1, total: wanted.length, press, owner, result };
    if (free === 0) break;
  }
  return result;
}

/** The screen without a press: { failure, screen }. If the state is the same again as in a
 *  snapshot of what really happened, nothing can be different from there on. */
function screenWithout(history, press, moment) {
  const run = replay(history, { press }, press.down);
  for (const snapshot of history.snapshots) {
    if (snapshot.cycle <= press.up || snapshot.cycle > moment.cycle) continue;
    run.advanceTo(snapshot.cycle);
    if (isSame(run.machine, snapshot)) return { failure: null, screen: moment.screen };
  }
  return arrive(run, moment);
}

/** Do two states look the same to the program? It cannot see how far the tone generator is. */
function isSame(a, b) {
  return ["pc", "time", "toneP", "k1", "k2", "halted", "fault"].every(field => a[field] === b[field])
    && a.regs.every((value, r) => value === b.regs[r]) && a.ram.every((word, i) => word === b.ram[i]);
}
