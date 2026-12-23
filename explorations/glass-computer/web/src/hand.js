// The keys of the visitor, on their way to the pads of the chip.
//
// The program looks at the keys once in every tick. When time runs slowly, a finger is long gone
// before the next look, and at full speed a very short tap can fall between two of them. So a key
// stays down, and stays up, for at least one tick and a half of the machine's time. What the
// fingers do meanwhile waits its turn. In this way every press arrives, and arrives once,
// however slowly the machine runs.
import { TICK } from "./engine.js";

const LEAST = 1.5 * TICK, KEYS = 6;

export class Hand {
  /** isOn(): do the pads belong to the visitor at this moment? */
  constructor(machine, isOn) {
    Object.assign(this, { machine, isOn });
    this.begin();
  }
  /** The visitor gets the keys. What is on the pads now may change at once. */
  begin() {
    this.waiting = Array.from({ length: KEYS }, () => []);         // for every key: what comes after what is on its pad, 1 for down
    this.since = new Array(KEYS).fill(-Infinity);                  // the cycle of its last change
    this.count = 0;                                                // changes that wait
  }
  /** bits: the keys under the fingers now. */
  hold(bits) {
    this.waiting.forEach((list, key) => {
      const is = (bits >> key) & 1, last = list.at(-1) ?? (this.machine.keys >> key) & 1;
      if (is !== last) { list.push(is); this.count++; }
    });
    if (this.isOn()) this.proceed();
  }

  // What the machine asks, as in demo.js.
  /** Cycles until the next change that waits. */
  room() {
    if (!this.count || !this.isOn()) return Infinity;
    const due = Math.min(...this.since.filter((_, key) => this.waiting[key].length));
    return Math.max(0, due + LEAST - this.machine.engine.cycle);
  }
  proceed() {
    if (!this.count || !this.isOn()) return;
    const { machine, since } = this, { cycle } = machine.engine;
    let { keys } = machine;
    this.waiting.forEach((list, key) => {
      if (!list.length || cycle < since[key] + LEAST) return;
      keys = (keys & ~(1 << key)) | (list.shift() << key);
      since[key] = cycle;
      this.count--;
    });
    if (keys !== machine.keys) machine.setKeys(keys);
  }
}
