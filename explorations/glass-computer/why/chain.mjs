// The way of a key press through the machine, counted: how many instructions, gates and
// transistors lie between the key and the pixel, and how much time (docs/PAGE.md, section 3).
//
//   const story = explainPixel(history, cycle, x, y);                  why.mjs
//   const found = chain(history, story, { circuit, module });          see wires.mjs
//   found.instructions, found.gates, found.transistors, found.cycles
//
// What is counted:
//
// instructions   Each took something over that came from the press, and left something that a
//                later one took over. That is a number in a register or in the memory; or it is
//                the place where the program goes on, behind a branch that tested such a number,
//                and behind a call that this made. The way is the one that the story tells.
//                Instructions that only stood in between do not count, although the program had
//                to pass them. A multiplication or division counts with all its instructions.
// gates          For every one of these instructions the clock cycle in which it ran, and also
//                the two cycles in which a key goes from its pad through the flip-flops k1 and
//                k2. In each of them reasons() finds the gates that decided the bits that were
//                taken over later. Counted are those that depend on what the instruction itself
//                had taken over: the press went through them. A gate counts once, even if it
//                went through it in several cycles.
// transistors    Those that conducted in these gates and in the memory blocks and held the
//                wires on this way at their values. Each counts once.
// cycles         From the one in which the key went down to the one that stored the pixel.
//
// Runs in node and in a web worker.

import { RAM_BASE } from "../emu/machine.mjs";
import { reasons } from "./gates.mjs";
import { graphOf } from "./graph.mjs";
import { holdsValues, programOf } from "./program.mjs";
import { Wires } from "./wires.mjs";

const LINE_BYTES = 32, PIXELS_PER_BYTE = 4;
const BITS = Array.from({ length: 32 }, (_, bit) => bit);

/** Returns { instructions, gates, transistors, cycles, links }, or null if nothing has ever
 *  changed what the story is about. links has one entry for every clock cycle in which the
 *  press went on, in the order of time:
 *    { cycle, at, found, carried, gates, transistors }
 *    at           the instruction, by its place in the program memory; null for the two cycles
 *                 in which the key goes through k1 and k2
 *    found        what reasons() says about the bits that were taken over later
 *    carried      the nets on the way of the press, as places in found.nets, from the first to
 *                 the last one that it reached
 *    gates, transistors    how many there were in this cycle
 *  A story that does not begin with a key begins with the instruction that read the clock or
 *  a number of the program. */
export function chain(history, story, { circuit, module }) {
  if (story.steps[0].pc === null) return null;
  const way = new Way(history, story), { graph, program } = way, wires = new Wires(circuit, module);
  const links = [], wanted = new Map([[way.last, lastTargets(story, graph, program, way.last)]]);

  /** Looks at one cycle. takes: what the instruction took over, see Way. */
  const follow = (cycle, at, targets, takes) => {
    wires.load(history.stateAt(cycle));
    const found = reasons(wires, targets), { nets, ends } = found, isOnWay = nets.map(() => false);
    for (const { from, bits, isIt, targetOf } of takes) {
      const taken = ends.filter(end => isIt(end) && end.places.some(i => !nets[i].quiet));
      for (const { places } of taken) for (const i of places) isOnWay[i] = !nets[i].quiet;
      wanted.set(from, [...wanted.get(from) ?? [], ...targetOf(taken)]);
    }
    nets.forEach(({ quiet, needs }, i) => { isOnWay[i] ||= !quiet && needs.some(n => isOnWay[n]); });
    const carried = [...nets.keys()].filter(i => isOnWay[i]), fets = new Set(carried.flatMap(i => nets[i].on));
    const cells = new Set(carried.flatMap(i => [...nets[i].on, ...nets[i].off]).map(fet => circuit.whereIs(fet).cell).filter(cell => cell !== undefined));
    links.unshift({ cycle, at, found, carried, gates: cells, transistors: fets });
  };
}
