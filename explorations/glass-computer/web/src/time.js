// How fast the machine runs at which zoom (docs/ARCHITECTURE.md, section 9).
//
// Measured against what is on the screen: a function name can be read from about
// 0.3 pixels per lambda, a source line from 1.5, one instruction from 3, a gate or a
// transistor from 6 on.
import { CLOCK } from "./engine.js";
import { curve } from "./look.js";

export const SLOWEST = 0.125;                   // cycles per second
const logRate = curve([[0.3, Math.log(CLOCK)], [1.5, Math.log(8)], [3.2, Math.log(1)], [9, Math.log(0.25)], [40, Math.log(0.16)]]);
/** Cycles per second that suit a zoom of z CSS pixels per lambda. */
export const rateFor = (z) => Math.exp(logRate(z));

/** Steps of the speed control, slowest first. The last one is real time. */
export const SPEEDS = [SLOWEST, 0.25, 0.5, 1, 2, 4, 8, 15, 60, 250, 1000, 4096, 16384, 65536, 262144, CLOCK];
