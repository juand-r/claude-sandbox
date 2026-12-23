// The emulator against the plain cycle-by-cycle model in reference.mjs.
// Every state field, register and RAM byte is compared after every call.
//
// Set GLASS_PROGRAMS to run more random programs than usual, GLASS_SEED to
// start at another seed.

import test from "node:test";
import assert from "node:assert/strict";
import { Machine } from "../../emu/machine.mjs";
import { Reference, assertSame } from "./reference.mjs";
import { BRANCHES, LOADS, Random, STORES, wildProgram } from "./random.mjs";
import { SPEC } from "./spec.mjs";

const USUAL_PROGRAMS = 1500;
const PROGRAMS = Number(process.env.GLASS_PROGRAMS ?? USUAL_PROGRAMS);
const FIRST_SEED = Number(process.env.GLASS_SEED ?? 1);
const CYCLES_PER_PROGRAM = 6000;
const LONG_RUN = 40000;                           // cycles, more than two ticks

// Everything that can happen in a cycle, and how often it did.
const CAN_FAULT = ["fetch", "illegal", "jal", "jalr", ...BRANCHES, ...Object.keys(LOADS), ...Object.keys(STORES)];
const EVENTS = [...SPEC.map(row => row.name), ...CAN_FAULT.map(name => `fault: ${name}`), "asleep", "reset"];
const count = Object.fromEntries(EVENTS.map(event => [event, 0]));

function runReference(reference, n) {
  let done = 0;
  while (done < n && (reference.reset || !reference.halted)) {
    reference.cycle();
    count[reference.event]++;
    done++;
  }
  return done;
}

test(`${PROGRAMS} wild random programs with keys, resets and odd run lengths`, () => {
  const seen = { cycles: 0, comparisons: 0, resets: 0, toggles: 0 };
  for (let seed = FIRST_SEED; seed < FIRST_SEED + PROGRAMS; seed++) {
    const random = new Random(seed);
    const program = wildProgram(random, random.pick([20, 60, 200, 1000, 4096]));
    const machine = new Machine(program), reference = new Reference(program);
    if (random.chance(0.3)) {
      // Close to a tick, or to the end of the 32 bit time.
      const time = random.pick([16384, 2 ** 32]) - random.below(300);
      machine.time = reference.time = time;
    }
    let left = random.chance(0.05) ? LONG_RUN : CYCLES_PER_PROGRAM;
    while (left > 0) {
      const where = `seed ${seed}, cycle ${machine.cycle}`;
      if (random.chance(0.2)) {
        const keys = random.below(64);
        machine.setKeys(keys);
        reference.keyPads = keys;
      }
      if (random.chance(reference.reset ? 0.6 : 0.01)) {
        reference.reset = !reference.reset;
        machine.setReset(reference.reset);
        seen.resets++;
      }
      const spk = reference.spk;
      const n = random.pick([0, 1, 1, 2, 3, random.below(20), random.below(300), random.below(LONG_RUN)]);
      if (random.chance(0.1)) {
        machine.step();
        reference.cycle();
        left -= 1;
      } else {
        const wanted = Math.min(n, left);
        const ran = runReference(reference, wanted);
        assert.equal(machine.run(wanted), ran, `${where}: number of cycles run`);
        left -= Math.max(1, wanted);
        seen.cycles += ran;
      }
      assertSame(machine, reference, where);
      seen.comparisons++;
      if (reference.spk !== spk) seen.toggles++;
      if (reference.halted && random.chance(0.5)) break;
    }
  }
  console.log(JSON.stringify(seen));
  console.log(JSON.stringify(count));
  assert.ok(seen.toggles > PROGRAMS / 20, "the speaker hardly moves");
  // Enough of everything, if the usual number of programs has been run.
  if (PROGRAMS >= USUAL_PROGRAMS) for (const event of EVENTS) assert.ok(count[event] >= 5, `"${event}" came up ${count[event]} times`);
});
