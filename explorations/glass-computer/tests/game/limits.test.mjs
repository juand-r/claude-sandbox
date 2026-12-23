// Long games on the checked build. It tests every array index before it is used and stops the
// machine if one is wrong (lang/README.md). Player.work() turns such a stop into an error
// that names the line.
//
//   node --test tests/game/limits.test.mjs

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { Autopilot } from "../../game/autopilot.mjs";
import { TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { compileGame, GAME, Player } from "./play.mjs";
import { Dice, Fingers } from "./random.mjs";

const TICKS = Math.ceil(400_000_000 / TICK_CYCLES);
const checked = compileGame({ checked: true });

/** Plays for so many ticks and returns what has happened: games, and rows that were taken out. */
function play(image, ticks, keysOf) {
  const player = new Player(image), found = { games: 0, rows: 0 };
  let mode = 0, lines = 0;
  for (let i = 0; i < ticks; i++) {
    player.round(keysOf(player));
    if (player.get("mode") === 3 && mode !== 3) found.games += 1;
    found.rows += Math.max(0, player.get("lines") - lines);
    mode = player.get("mode");
    lines = player.get("lines");
  }
  return found;
}

test("400 million cycles of random keys, and no index is ever wrong", t => {
  const fingers = new Fingers(new Dice(11), { rest: 40, start: 2000 });
  const { games, rows } = play(checked, TICKS, player => fingers.keys(player.get("mode")));
  t.diagnostic(`${TICKS} ticks, ${games} games ended, ${rows} rows taken out`);
  assert.ok(games > 20);
});

test("400 million cycles of the demo player with random keys in between", t => {
  const pilot = new Autopilot(checked, { seed: 12 }), fingers = new Fingers(new Dice(12), { rest: 1000, start: 2000 });
  const { games, rows } = play(checked, TICKS, player => pilot.keys(player.machine.ram) ^ fingers.keys(player.get("mode")));
  t.diagnostic(`${TICKS} ticks, ${games} games ended, ${rows} rows taken out`);
  assert.ok(rows > 40);
});

test("the checked build would notice a piece that falls through the floor", () => {
  const source = readFileSync(GAME, "utf8"), broken = source.replace("x >= COLS or y >= ROWS:", "x >= COLS:");
  assert.notEqual(broken, source);
  const fingers = new Fingers(new Dice(13), { rest: 40, start: 2000 });
  assert.throws(() => play(compile(broken, { name: "broken", checked: true }), TICKS, player => fingers.keys(player.get("mode"))), /the machine stopped in line \d+:.*board/);
});
