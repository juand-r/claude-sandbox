// Where the page is in the machine's time: in the present, or at an earlier moment.
//
// At an earlier moment the whole chip shows the state of that moment, which the worker works
// out again from the record (past.js). The machine stands there. From there it can go on in
// two ways: resume() plays the record again, just as it happened, until the present is
// reached. playOn() forgets everything that came later, and new keys count from then on.
import { TICK } from "./engine.js";

export class Travel {
  /** changed(): called when the page arrives in another moment, or in the present. */
  constructor(machine, past, changed = () => {}) { Object.assign(this, { machine, past, changed, present: null, wanted: null, going: null }); }

  get isNow() { return this.present === null; }
  /** The cycle that is shown: the chip is in the state before it. */
  get cycle() { return this.machine.engine.cycle; }

  /** Shows the state before a cycle. While the way to one moment is still being worked out,
   *  only the latest wish counts, so this can be called for every movement of a finger.
   *  The promise is kept when the chip shows the moment that was wished for last. */
  to(cycle) {
    const { past, machine } = this;
    cycle = Math.max(past.first, Math.round(cycle));
    if (cycle >= past.now) { this.back(); return Promise.resolve(); }
    if (this.isNow) this.present = { state: machine.engine.snapshot(), recorded: machine.recorded, paused: machine.paused };
    machine.paused = true;
    machine.recorded = null;
    this.wanted = cycle;
    return (this.going ??= this.go().finally(() => { this.going = null; }));
  }
  async go() {
    while (this.wanted !== null) {
      const cycle = this.wanted;
      this.wanted = null;
      const state = await this.past.state(cycle);
      if (this.isNow) return;                     // somebody has gone back to the present meanwhile
      this.machine.show(state);
      this.changed();
    }
  }
  /** One tick later or earlier, at the same place in the tick. */
  byTicks(n) { return this.to((this.wanted ?? this.cycle) + n * TICK); }

  /** Back to the present, as it was left. */
  back() {
    if (this.isNow) return;
    const { state, recorded, paused } = this.present;
    this.present = this.wanted = null;
    this.machine.show(state);
    this.machine.recorded = recorded;
    this.machine.paused = paused;
    this.changed();
  }

  /** Plays the record from here on. When it reaches the present, the machine goes on by itself. */
  resume() {
    if (!this.isNow) this.machine.recorded = this;
    this.machine.paused = false;
  }
  // What the machine asks while a record is played, as in demo.js.
  room() {
    const { past, cycle } = this, next = past.keyEvents.find(([at]) => at > cycle)?.[0] ?? past.now;
    return Math.min(next, past.now) - cycle;
  }
  proceed() {
    const { past, machine, cycle } = this;
    if (cycle < past.now) { machine.engine.setKeys(past.keysAt(cycle)); return; }
    const { ram, pc } = this.present.state, { engine } = machine;
    if (engine.state.pc !== pc || engine.ram.some((word, i) => word !== ram[i])) throw new Error(`The record, played again, does not lead to the present state in cycle ${cycle}`);
    this.present.paused = false;
    this.back();
  }

  /** The moment that is shown becomes the present. What came later is forgotten. */
  playOn() {
    if (this.isNow) return;
    this.past.cut(this.cycle);
    this.present = this.wanted = null;
    this.machine.recorded = null;
    this.machine.paused = false;
    this.changed();
  }
}
