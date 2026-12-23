// What is looked at when two runs are compared, and when (docs/WHY.md, section 5).
//
// The program works after each tick and then sleeps. While it works, the screen can be
// half painted. So runs are compared at rest: in the last cycle before a tick, if the
// program sleeps then.
//
//   const moment = momentOf(history, cycle);      the end of the tick with this cycle
//   const world = without(history, change, moment);
//   world.screen[128 * y + x]                     colour of a pixel without the step, 0 to 3

import { decode, RAM_BASE, TICK_CYCLES } from "../emu/machine.mjs";
import { beginOf, replay } from "./history.mjs";

export const WIDTH = 128, HEIGHT = 144, LINE_BYTES = 32;
const PIXELS_PER_BYTE = 4, WORD = 4;
/** For so many more ticks a run may go on working before the comparison is given up. */
export const PATIENCE = 16;

// ---- what

/** What a question is about: { address, mask, look }. mask: its bits, the lowest bit of the
 *  byte at `address` first. look(machine): the colour of the pixel, 0 to 3, or the value of
 *  the variable. subject: { x, y }, or { name, index } with index null for a single variable. */
export function targetOf(program, { x, y, name, index }) {
  if (name === undefined) {
    const isOnScreen = Number.isInteger(x) && x >= 0 && x < WIDTH && Number.isInteger(y) && y >= 0 && y < HEIGHT;
    if (!isOnScreen) throw new RangeError(`there is no pixel ${x}, ${y}`);
    const offset = LINE_BYTES * y + Math.floor(x / PIXELS_PER_BYTE), shift = 2 * (x % PIXELS_PER_BYTE);
    return { address: RAM_BASE + offset, mask: 3 << shift, look: ({ ram8 }) => ram8[offset] >>> shift & 3 };
  }
  const symbol = program.globals.find(g => g.name === name);
  if (!symbol) throw new RangeError(`the program has no global variable "${name}"`);
  if (symbol.array !== (index !== null)) throw new RangeError(symbol.array ? `${name} is an array and needs an index` : `${name} is no array`);
  if (symbol.array && !(Number.isInteger(index) && index >= 0 && index < symbol.count)) throw new RangeError(`there is no ${name}[${index}]`);
  const { addr, elem } = symbol, address = addr + elem * (index ?? 0);
  return { address, mask: elem === WORD ? -1 : 2 ** (8 * elem) - 1, look: machine => valueAt(machine, address, elem) };
}

/** An element of 1, 2 or 4 bytes of the RAM. Only the last kind can be negative. */
export function valueAt({ ram8, ram16, ramS32 }, address, size) {
  const offset = address - RAM_BASE;
  return size === 1 ? ram8[offset] : size === 2 ? ram16[offset >>> 1] : ramS32[offset >>> 2];
}

/** The colours of all pixels, line by line, 0 to 3. */
export function screenOf({ ram8 }) {
  const screen = new Uint8Array(WIDTH * HEIGHT);
  for (let i = 0; i < screen.length; i++) screen[i] = ram8[i >>> 2] >>> 2 * (i & 3) & 3;
  return screen;
}

// ---- when

/** Is the work done? The program sleeps, or it has come to its end. */
export function isAtRest(machine) {
  return machine.halted ? machine.fault === 0 : decode(machine.rom[machine.pc >>> 2])?.name === "wfi";
}

/** Lets a run go on to the last cycle before the next tick at which it is at rest.
 *  advanceTo: see replay(). Returns false if the program does not rest for a long time or
 *  stops with a fault. */
export function goToRest(machine, advanceTo) {
  for (let ticks = 0; ticks <= PATIENCE; ticks++) {
    if (!machine.halted) advanceTo(machine.cycle + TICK_CYCLES - 1 - machine.time % TICK_CYCLES);
    if (isAtRest(machine)) return true;
    if (machine.halted) return false;
    advanceTo(machine.cycle + 1);                // over the tick
  }
  return false;
}

/** The moment that belongs to a cycle: { cycle, asked, isRest, screen, machine }.
 *  cycle: when to compare, asked: the cycle of the question. A program that never rests is
 *  compared in the cycle of the question itself, and isRest is false. */
export function momentOf(history, asked) {
  let machine = history.stateAt(asked);
  const isRest = goToRest(machine, cycle => history.follow(machine, cycle));
  if (!isRest) machine = history.stateAt(asked);
  return { cycle: machine.cycle, asked, isRest, screen: screenOf(machine), machine };
}

/** The world at a moment as it would be with a change (see replay): { failure, screen, machine }.
 *  failure is null if there is such a moment. Else it says why not: "fault" if the program
 *  stops with a fault, "unrest" if it does not come to rest, "missed" if one of several
 *  changes found another instruction in its cycle. */
export function without(history, change, moment) {
  return arrive(replay(history, change, beginOf(change)), moment);
}

/** Lets a changed run go on to a moment, or to the next rest after it. Returns what without() does. */
export function arrive(run, moment) {
  const { machine } = run;
  run.advanceTo(moment.cycle);
  const isAtMoment = !moment.isRest || isAtRest(machine) || goToRest(machine, cycle => run.advanceTo(cycle));
  return { failure: run.faulted ? "fault" : !isAtMoment ? "unrest" : run.missed > 0 ? "missed" : null, screen: screenOf(machine), machine };
}
