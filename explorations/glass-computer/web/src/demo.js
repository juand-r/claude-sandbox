// The demo player: a recorded run (docs/ARCHITECTURE.md, section 7.6). The machine
// is started from power-up and gets the recorded key changes in the same cycles, so
// it plays the same game again, at any speed.

const START = 2;                                // the first cycle after the reset
const PLAYER = "the recorded player";            // who has the keys, for the answers of the past

export class Demo {
  /** run: the recording; program: the one it was made with. */
  constructor(machine, run, program = machine.program) { Object.assign(this, { machine, run, program, on: false }); }

  get cycle() { return this.machine.engine.cycle; }

  /** Power on, and go on to this cycle of the game at once. */
  begin(cycle = START) {
    cycle = Math.round(cycle);                 // a part of a cycle would never be reached
    this.machine.restart(this.program, PLAYER);
    this.on = true;
    this.next = 0;
    this.machine.setKeys(0);
    while (this.on && this.cycle < cycle) this.runTo(Math.min(cycle, this.nextChange));
  }
  end() { this.on = false; this.machine.setKeys(0); }

  get nextChange() { return this.next < this.run.keys.length ? this.run.keys[this.next][0] : this.run.cycles; }
  runTo(cycle) {
    if (cycle > this.cycle) this.machine.engine.run(cycle - this.cycle);
    this.pressDue();
  }
  pressDue() {
    const { keys } = this.run;
    while (this.next < keys.length && keys[this.next][0] <= this.cycle) this.machine.setKeys(keys[this.next++][1]);
  }

  /** Most cycles that may run before the next key change. */
  room() { return this.on ? Math.max(0, this.nextChange - this.cycle) : Infinity; }

  /** Call when the machine has used up the room. */
  proceed() {
    if (!this.on) return;
    this.pressDue();
    if (this.cycle >= this.run.cycles) this.begin();
  }
}
