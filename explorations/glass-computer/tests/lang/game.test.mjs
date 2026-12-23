// The game is the largest program in Pane. Here it runs compiled and in the interpreter,
// with the keys that the demo player presses, so that all of it has its turn.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { Autopilot } from "../../game/autopilot.mjs";
import { compile } from "../../lang/pane.mjs";
import { boot, compareRuns, readGlobal } from "./compare.mjs";

const source = readFileSync(new URL("../../game/blocks.pane", import.meta.url), "utf8");
const TICKS = 4000, TICK = 16384, MOST_STEPS = 10_000_000;             // 4000 ticks are a minute
const SPARE = 100;                               // ticks, for work that takes longer than one tick

/** Lets the demo player play. Returns the keys of every tick and the rows it has filled. */
function playedGame(seed, checked) {
  const image = compile(source, { checked }), machine = boot(image), player = new Autopilot(image, { seed });
  const isAsleep = () => image.asm[machine.pc >> 2] === "wfi";
  const keys = [0];
  let rows = 0;
  while (keys.length <= TICKS) {
    while (!isAsleep()) machine.step();
    keys.push(player.keys(machine.ram));
    machine.setKeys(keys.at(-1));
    while (isAsleep()) machine.step();
    rows = Math.max(rows, readGlobal(machine, image.debug.globals.find(g => g.name === "lines"))[0]);
  }
  return { keys, rows };
}

test("the game runs like in the interpreter, statement by statement", t => {
  for (const [seed, checked] of [[7, false], [8, true], [9, false]]) {
    const { keys, rows } = playedGame(seed, checked);
    const { difference, why, steps, cycles } = compareRuns(source, {
      trace: true, checked, keys: tick => keys[tick], ticks: TICKS, maxSteps: MOST_STEPS, maxCycles: (TICKS + SPARE) * TICK,
    });
    t.diagnostic(`demo player ${seed}: ${steps} statements, ${cycles} cycles, ${rows} full rows`);
    assert.equal(difference, null);
    assert.equal(why, "ticks");
    assert.ok(rows > 0, "no row was filled, so a part of the game was not tested");
  }
});
