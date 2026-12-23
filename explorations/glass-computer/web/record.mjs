// Lets the demo player of game/ play on engine E and writes its keys down as a recorded run
// (docs/ARCHITECTURE.md, section 7.6). The page plays this run until somebody takes over.
//
//   node web/record.mjs build/blocks.json build/demo.json
//
// `open`, which other recordings do not have, is the cycle in which the page opens: a few
// seconds before four rows go at once for the first time. The seeds of the player are tried one
// after the other until that happens early and the game lasts, so the run can be made again
// after changes of the game. It is good only for the program with which it was made.
import { readFileSync, writeFileSync } from "node:fs";
import { Machine, RAM_BASE, TICK_CYCLES } from "../emu/machine.mjs";
import { record } from "../emu/runs.mjs";
import { Autopilot } from "../game/autopilot.mjs";

const TICKS_PER_SECOND = 64, SECONDS = 240, FIRST_CYCLE = 2;
const MANY = 4, BEFORE = 5.3;                    // rows, and seconds from the opening until they are gone
const EARLIEST = 15, LATEST = 35;                // seconds from power-up to the opening
const GAME_OVER = 3;                             // value of `mode`, see game/README.md
const MOST_TRIES = 500;                          // seeds

/** One game: { keys, open }, or null if it is not good enough. */
function play(program, seed) {
  const machine = new Machine(program), player = new Autopilot(program, { seed }), keys = [];
  const place = (name) => (program.debug.globals.find((g) => g.name === name).addr - RAM_BASE) / 4, lines = place("lines"), mode = place("mode");
  machine.powerUp();
  machine.setReset(1);
  machine.run(FIRST_CYCLE);
  machine.setReset(0);
  let held = 0, open = null;
  for (let tick = 0; tick < SECONDS * TICKS_PER_SECOND; tick++) {
    const now = player.keys(machine.ram), before = machine.ram[lines];
    if (now !== held) { machine.setKeys(held = now); keys.push([machine.cycle, now]); }
    machine.run(TICK_CYCLES);
    const second = tick / TICKS_PER_SECOND - BEFORE;
    if (open === null && machine.ram[lines] - before === MANY) open = Math.round(second * TICKS_PER_SECOND) * TICK_CYCLES + FIRST_CYCLE;
    if (machine.ram[mode] === GAME_OVER || (open === null ? second > LATEST : open < EARLIEST * TICKS_PER_SECOND * TICK_CYCLES)) return null;
  }
  return { keys, open };
}

export function recordDemo(program) {
  for (let seed = 1; seed <= MOST_TRIES; seed++) {
    const game = play(program, seed), cycles = SECONDS * TICKS_PER_SECOND * TICK_CYCLES + FIRST_CYCLE;
    if (game) return { ...record(new Machine(program), { program: program.name, cycles, keys: game.keys }), open: game.open };
  }
  throw new Error(`None of ${MOST_TRIES} games is good enough for the page. Has the game changed so much that the limits in web/record.mjs must change too?`);
}

if (import.meta.filename === process.argv[1]) {
  const [from, to] = process.argv.slice(2);
  if (!to) throw new Error("Usage: node web/record.mjs PROGRAM.json RUN.json");
  const run = recordDemo(JSON.parse(readFileSync(from, "utf8")));
  writeFileSync(to, JSON.stringify(run));
  console.log(`${to}: ${run.keys.length} key changes in ${SECONDS} seconds, the page opens ${(run.open / TICKS_PER_SECOND / TICK_CYCLES).toFixed(1)} seconds after power-up`);
}
