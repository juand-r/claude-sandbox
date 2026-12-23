// What would be without a step? (docs/WHY.md, section 5)
//
//   const check = checkStep(history, story, step);
//   check.outcome      "confirmed", "not needed" or "no verdict"
//   check.text         "Tested: without this step this pixel would be dark now."
//   check.screen       the whole screen without the step, 128 * 144 colours
//
// The machine runs once more from just before the step, with one thing different: a write
// is not done, a test comes out the other way, a key is not pressed. Then the same pixel is
// looked at in the same moment, when both programs are at rest.

import { BEFORE, graphOf } from "./graph.mjs";
import { beginOf, fork, presses } from "./history.mjs";
import { momentOf, targetOf, without } from "./moment.mjs";
import { programOf } from "./program.mjs";
import { painterOf } from "./steps.mjs";
import { Words } from "./words.mjs";

const PRESSES_AROUND = 6;                        // so many before and so many after a key press are tried out together with it

/** Checks one step of a story, of its main line or of a branch. Returns null for a step that
 *  cannot be taken away: the clock, or the program itself. options as for explainPixel. */
export function checkStep(history, story, step, { who = () => "you" } = {}) {
  return step.change === null ? null : new Check(history, story, step, who).result();
}

class Check {
  constructor(history, story, step, who) {
    Object.assign(this, { history, story, step, who });
    this.program = programOf(history.image);
    this.target = targetOf(this.program, story.subject);
    this.moment = momentOf(history, story.cycle);
    this.before = this.target.look(this.moment.machine);
  }

  result() {
    const { story, step, before, moment } = this, nothing = { pixelAfter: null, screen: null, differing: null, instead: null, pair: null };
    // The program is at work on this pixel just now. At the end of the work it is another question.
    if (story.isInWork) return this.told({ ...nothing, outcome: "no verdict", failure: "work" });
    const world = without(this.history, step.change, moment), { failure, screen } = world;
    if (failure !== null) return this.told({ ...nothing, outcome: "no verdict", failure });
    const pixelAfter = this.target.look(world.machine), differing = screen.reduce((n, colour, i) => n + (colour !== moment.screen[i]), 0);
    const result = { ...nothing, failure, pixelAfter, screen, differing };
    if (pixelAfter !== before) return this.told({ ...result, outcome: "confirmed" });
    const instead = this.instead(world.machine.cycle), pair = step.kind === "key" ? this.withPress() : instead && this.withStore(instead);
    return this.told({ ...result, outcome: "not needed", instead, pair });
  }

  told(result) {
    const { program, story: { cycle, subject }, step, before, who } = this;
    return { ...result, pixelBefore: before, text: new Words(program, { cycle, subject, value: before, who }).tested(step, result) };
  }

  /** The store that gives the target its value without the step: { cycle, pc, line, code, fn, usual,
   *  isBefore }. usual: the cycle of the store that did so in the story. isBefore: it really
   *  happened, before the step, and nothing would have changed the target since then. null if it
   *  is the same store as in the story, or if the target would be as it was at the start. */
  instead(until) {
    const { history, step, story: { steps: [last], subject }, program, target: { address, mask } } = this;
    const lastChange = (graph, cycle) => {
      const store = graph.lastStoreTo(address, mask, cycle);
      return { graph, id: store === BEFORE ? BEFORE : graph.lastChange(address, mask, store) };
    };
    const world = lastChange(graphOf(fork(history, step.change, until)), until), isBefore = world.id === BEFORE;
    const { graph, id } = isBefore ? lastChange(graphOf(history), beginOf(step.change)) : world;
    if (id === BEFORE || program.inStart(graph.at(id))) return null;
    const cycle = graph.cycle(id), at = graph.at(id), statement = program.statements[program.stmt[at]];
    if (cycle === last.cycle && 4 * at === last.pc) return null;
    const fn = subject.name === undefined ? painterOf(graph, id) : program.functions[program.fn[at]].name;
    return { cycle, pc: 4 * at, line: statement.line, code: statement.text, fn, usual: last.cycle, isBefore };
  }

  /** What the target would be without several things, or its present value if that cannot be found out. */
  valueWithout(changes) {
    const { failure, machine } = without(this.history, changes, this.moment);
    return failure === null ? this.target.look(machine) : this.before;
  }

  /** Another key press that is not needed either, but one of the two is: { press, value }, or
   *  null. Tried are the ones around it, and the last one of the same key before it: the key
   *  that starts a game is not pressed often, but it does the same each time. */
  withPress() {
    const { history, step: { press }, before, moment } = this, others = presses(history).filter(p => p.down < moment.cycle && p.index !== press.index);
    const distance = p => Math.abs(p.index - press.index), same = others.findLast(p => p.key === press.key && p.index < press.index);
    const near = others.filter(p => distance(p) <= PRESSES_AROUND || p === same).sort((a, b) => distance(a) - distance(b) || b.index - a.index);
    for (const other of near) {
      const value = this.valueWithout([{ press }, { press: other }]);
      if (value !== before && this.valueWithout({ press: other }) === before) return { press: other, value };
    }
    return null;
  }

  /** The same for the store that took the place of the step: { store, value }, or null. */
  withStore(store) {
    const value = this.valueWithout([this.step.change, { skipWriteAt: store.cycle, pc: store.pc }]);
    return value === this.before ? null : { store, value };
  }
}
