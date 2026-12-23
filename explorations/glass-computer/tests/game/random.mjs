// Random numbers and random key presses for the tests. The same seed always gives the same.

import { KEY } from "./play.mjs";
import { PLAYING } from "./model.mjs";

/** The generator xorshift32 (G. Marsaglia, Xorshift RNGs, 2003). */
export class Dice {
  constructor(seed) { this.state = Math.imul(seed + 1, 0x9E3779B9) >>> 0 || 1; }
  next() {
    let x = this.state;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    return this.state = x >>> 0;
  }
  below(n) { return this.next() % n; }
  between(least, most) { return least + this.below(most - least + 1); }
}

const LONGEST_PRESS = 40;                          // ticks
const LONGEST_WAIT = 40;                           // ticks until start is pressed while no piece can move

/** Somebody who presses every key now and then, for a random time. */
export class Fingers {
  /** rest: every key is left alone for up to so many ticks. start: the same for the start key
   *  during a game, null if it is never to be pressed. */
  constructor(dice, { rest, start }) {
    this.dice = dice;
    this.fingers = Object.values(KEY).filter(key => key !== KEY.start || start !== null).map(key => {
      const most = key === KEY.start ? start : rest;
      return { key, most, isDown: false, left: dice.below(most) };
    });
  }

  /** The keys for the next tick. */
  keys(mode) {
    let keys = 0;
    for (const finger of this.fingers) {
      const wait = finger.key === KEY.start && mode !== PLAYING ? LONGEST_WAIT : finger.most;
      // The wait may have been chosen during a game that is over now. Then it is far too long.
      if (!finger.isDown) finger.left = Math.min(finger.left, wait);
      if (finger.left-- <= 0) {
        finger.isDown = !finger.isDown;
        // Mostly short presses, sometimes long ones.
        finger.left = this.dice.below(!finger.isDown ? wait : this.dice.below(4) === 0 ? LONGEST_PRESS : 4);
      }
      if (finger.isDown) keys |= finger.key;
    }
    return keys;
  }
}
