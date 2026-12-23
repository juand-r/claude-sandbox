// Where the page is in the machine's time: in the present, or at an earlier moment.
//
// At an earlier moment the whole chip shows the state of that moment, which the worker works
// out again from the record (past.js). The machine stands there. When it goes on, it gets the
// recorded keys again, in the same cycles, so everything happens as it did, until the present
// is reached. There the state must be the one that was left. playOn() forgets everything that
// came later instead, and new keys count from then on.
import { TICK } from "./engine.js";

const ASLEEP = TICK - 2;                         // place in a tick of the last cycle in which the machine sleeps. The next one has the tick

export class Travel {
  /** changed(): called when the page arrives in another moment, or in the present. */
  constructor(machine, past, changed = () => {}) {
    Object.assign(this, { machine, past, changed, present: null, wanted: null, backwards: 0, going: null, held: false });
  }

  get isNow() { return this.present === null; }
  /** The cycle that runs next: the chip is in the state before it. */
  get cycle() { return this.machine.engine.cycle; }

  // -- to another moment

  /** Shows the state before a cycle. While the way to one moment is still being worked out,
   *  only the latest wish counts, so this can be called for every movement of a finger.
   *  The promise is kept when the chip shows the moment that was wished for last. */
  to(cycle) {
    const { past } = this;
    cycle = Math.max(past.first, Math.round(cycle));
    if (cycle >= past.now && !this.held) { this.back(); return Promise.resolve(); }
    this.leave();
    this.wanted = Math.min(cycle, past.now);
    this.backwards = 0;
    return this.move();
  }
  /** Keeps the present, to come back to it, and stands. */
  leave() {
    const { machine, past } = this, { paused } = machine;
    machine.paused = true;                         // a replay may come to the present here
    if (!this.isNow) return;
    past.follow(machine.engine);
    this.present = { state: machine.engine.snapshot(), recorded: machine.recorded, paused };
    machine.recorded = this;                       // whoever lets the machine go on now plays the record
  }
  move() { return (this.going ??= this.go().finally(() => { this.going = null; })); }
  async go() {
    const { past, machine } = this;
    let trip = this.present;
    while (this.wanted !== null || this.backwards > 0) {
      const cycle = this.wanted, found = cycle === null ? await past.before(machine.engine.shown) : { state: cycle === past.now ? trip.state : await past.state(cycle) };
      if (this.isNow) return;                      // somebody has gone back to the present meanwhile
      if (this.present !== trip) { trip = this.present; continue; }      // and has left it again
      if (cycle === null) this.backwards = found ? Math.max(0, this.backwards - 1) : 0; else if (this.wanted === cycle) this.wanted = null;
      if (!found) continue;                        // nothing has happened before
      machine.show(found.state, cycle === null);
      if (this.cycle === past.now && !this.held) this.arrive();
      this.changed();
    }
  }

  /** One tick earlier (-1) or later (1), or n: to the end of a tick, when the program sleeps and
   *  the picture is finished. In the present the machine runs on to the end of the next tick. */
  byTicks(n) {
    const { machine, past } = this;
    this.leave();
    const at = (this.wanted ?? this.cycle) - past.first, tick = Math.floor((at + TICK - 1 - ASLEEP) / TICK), isWorking = this.wanted === null && machine.awake;
    const goal = past.first + TICK * (tick + n - (n > 0 && isWorking ? 1 : 0)) + ASLEEP;
    if (goal < past.now) return this.to(goal);
    this.present.paused = true;
    this.back();
    machine.runTo(goal);
    return Promise.resolve();
  }
  /** The instruction before (-1) or after (1) the one that is shown, together with its result. Time asleep is skipped. */
  byInstructions(n) {
    const { machine } = this;
    if (n > 0) { machine.paused = true; machine.step(); return Promise.resolve(); }
    this.leave();
    this.backwards -= n;
    return this.move();
  }

  // -- a finger on the time strip

  /** The machine stands as long as the finger is there, at the end of the record too. */
  hold() { this.leave(); this.held = true; }
  /** The finger is gone. At the end of the record the present goes on as it was left. */
  letGo() {
    this.held = false;
    if (!this.isNow && (this.wanted ?? this.cycle) >= this.past.now) this.back();
  }

  // -- and back to the present

  /** Back to the present, as it was left. */
  back() {
    if (this.isNow) return;
    const { machine, present: { state, recorded, paused } } = this;
    this.present = this.wanted = null;
    this.backwards = 0;
    if (machine.engine.isIn(state)) machine.pads(state.keys); else machine.show(state);
    machine.recorded = recorded;
    machine.paused = paused;
    this.changed();
  }
  /** Plays the record from here on. */
  resume() { this.machine.paused = false; }
  /** A replay has come to the present. */
  arrive() {
    const { machine, present: { state, recorded } } = this;
    if (!machine.engine.isIn(state)) throw new Error(`The record, played again, does not lead to the present state in cycle ${state.cycle}`);
    this.present = null;
    machine.recorded = recorded;
    machine.pads(state.keys);
  }

  // What the machine asks while a record is played, as in demo.js.
  room() {
    const { past, cycle } = this, next = past.keyEvents.find(([at]) => at > cycle)?.[0] ?? past.now;
    return Math.min(next, past.now) - cycle;
  }
  proceed() {
    const { past, machine, cycle } = this;
    if (cycle < past.now) {
      const bits = past.keysAt(cycle);
      if (bits !== machine.keys) machine.pads(bits);
      return;
    }
    this.arrive();
    // In slow motion a replay ends here. At speed the game goes on, as if one had never been away.
    if (machine.slow) machine.stepping = true;
    this.changed();
  }

  /** The moment that is shown becomes the present. What came later is forgotten. */
  playOn() {
    if (this.isNow) return;
    this.past.cut(this.cycle);
    this.machine.recorded = this.present.recorded;
    this.present = this.wanted = null;
    this.backwards = 0;
    this.held = false;
    this.machine.paused = false;
    this.changed();
  }
}
