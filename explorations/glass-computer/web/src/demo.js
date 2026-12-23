// The autopilot: it has the keys until somebody takes over, and again when nobody plays.
//
// The page opens in the middle of a game. That game is a recording of the autopilot
// (docs/ARCHITECTURE.md, section 7.6), so it is the same every time: the machine is started from
// power-up and gets the recorded key changes in the same cycles. When the recording is over, or
// when somebody has played and left, the autopilot itself goes on with the game that is there
// (game/autopilot.mjs). It looks at the memory of the machine once in every tick, like a person
// at the screen, and presses keys.
import { Autopilot } from "../../game/autopilot.mjs";
import { TICK } from "./engine.js";

export const AUTOPILOT = "the autopilot";       // who has the keys, for the answers of the past
const START = 2;                                // the first cycle after the reset
const LOOK = TICK - 64;                         // cycles after a tick; then the program has done its work and sleeps
const GOLDEN = (Math.sqrt(5) - 1) / 2;          // the fractions of its multiples are spread evenly: keys do not follow the ticks

export class Demo {
  /** run: the recording; program: the one it was made with. */
  constructor(machine, run, program = machine.program) { Object.assign(this, { machine, run, program, on: false, player: null }); }

  get cycle() { return this.machine.engine.cycle; }

  /** Power on, and go on to this cycle of the recorded game at once. */
  begin(cycle = START) {
    cycle = Math.round(cycle);                 // a part of a cycle would never be reached
    this.machine.restart(this.program, AUTOPILOT);
    this.machine.recorded = this;
    this.on = true;
    this.player = null;
    this.next = 0;
    this.machine.setKeys(0);
    while (this.on && this.cycle < cycle) this.runTo(Math.min(cycle, this.nextChange));
  }
  /** The autopilot goes on with the game as it stands. */
  goOn() {
    const { machine } = this, { time } = machine.engine.state;
    machine.past?.hand(AUTOPILOT);
    machine.recorded = this;
    this.on = true;
    this.player = new Autopilot(this.program, { seed: time || 1 });
    this.nextLook = this.cycle + ((LOOK - time % TICK + TICK) % TICK);
    this.due = null;                            // the key change it has decided on: { cycle, keys }
    this.looks = 0;
  }
  end() { this.on = false; this.player = this.due = null; this.machine.setKeys(0); }

  get nextChange() { return this.next < this.run.keys.length ? this.run.keys[this.next][0] : this.run.cycles; }
  runTo(cycle) {
    if (cycle > this.cycle) this.machine.engine.run(cycle - this.cycle);
    this.pressDue();
  }
  pressDue() {
    const { keys } = this.run;
    while (this.next < keys.length && keys[this.next][0] <= this.cycle) this.machine.setKeys(keys[this.next++][1]);
  }

  /** Most cycles that may run before the next key change or look. */
  room() {
    if (!this.on) return Infinity;
    return Math.max(0, (this.player ? Math.min(this.nextLook, this.due?.cycle ?? Infinity) : this.nextChange) - this.cycle);
  }

  /** Call when the machine has used up the room. */
  proceed() {
    if (!this.on) return;
    if (this.player) this.play();
    else {
      this.pressDue();
      if (this.cycle >= this.run.cycles) this.goOn();
    }
  }
  play() {
    const { machine, cycle } = this;
    if (cycle >= this.due?.cycle) { machine.setKeys(this.due.keys); this.due = null; }
    if (cycle < this.nextLook) return;
    this.nextLook += TICK;
    const keys = this.player.keys(machine.engine.ram);
    if (keys !== machine.keys) this.due = { cycle: cycle + 1 + Math.floor((GOLDEN * ++this.looks) % 1 * (TICK - 2)), keys };
  }
}
