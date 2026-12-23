// Lets the demo player of game/ play on engine E and writes its keys down as a recorded run
// (docs/ARCHITECTURE.md, section 7.6). The page plays this run until somebody takes over.
//
//   node web/record.mjs build/blocks.json build/demo.json [seconds] [seed]
//
// `open`, which other recordings do not have, is the cycle in which the page opens: a few
// seconds before many rows go at once for the first time.
import { readFileSync, writeFileSync } from "node:fs";
import { Machine, RAM_BASE, TICK_CYCLES } from "../emu/machine.mjs";
import { record } from "../emu/runs.mjs";
import { Autopilot } from "../game/autopilot.mjs";

const TICKS_PER_SECOND = 64, SECONDS = 240, SEED = 4;
const MANY = 4, BEFORE = 5.3;                    // rows, and seconds from the opening until they are gone

export function recordDemo(program, seconds = SECONDS, seed = SEED) {
  const machine = new Machine(program), player = new Autopilot(program, { seed }), keys = [];
  const lines = program.debug.globals.find((g) => g.name === "lines");
  if (!lines) throw new Error(`The game ${program.name} does not count its rows in a variable "lines"`);
  machine.powerUp();
  machine.setReset(1);
  machine.run(2);
  machine.setReset(0);
  let held = 0, open = null;
  for (let tick = 0; tick < seconds * TICKS_PER_SECOND; tick++) {
    const now = player.keys(machine.ram), count = machine.ram[(lines.addr - RAM_BASE) / 4];
    if (now !== held) { machine.setKeys(held = now); keys.push([machine.cycle, now]); }
    machine.run(TICK_CYCLES);
    if (machine.ram[(lines.addr - RAM_BASE) / 4] >= count + MANY) open ??= machine.cycle - Math.round(BEFORE * TICKS_PER_SECOND) * TICK_CYCLES;
  }
  if (open === null || open < 0) throw new Error(`In ${seconds} seconds with seed ${seed} there is no moment for the page to open: choose another seed`);
  return { ...record(new Machine(program), { program: program.name, cycles: machine.cycle, keys }), open };
}

if (import.meta.filename === process.argv[1]) {
  const [from, to, seconds = SECONDS, seed = SEED] = process.argv.slice(2);
  if (!to) throw new Error("Usage: node web/record.mjs PROGRAM.json RUN.json [seconds] [seed]");
  const run = recordDemo(JSON.parse(readFileSync(from, "utf8")), Number(seconds), Number(seed));
  writeFileSync(to, JSON.stringify(run));
  console.log(`${to}: ${run.keys.length} key changes in ${seconds} seconds, the page opens ${(run.open / (TICKS_PER_SECOND * TICK_CYCLES)).toFixed(1)} seconds after power-up`);
}
