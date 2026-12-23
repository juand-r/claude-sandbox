// Test material: programs, and games played by a random but patient player.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { FIRST_CYCLE, History } from "../../why/history.mjs";

export const ROOT = join(import.meta.dirname, "..", "..");
export const json = file => JSON.parse(readFileSync(join(ROOT, file), "utf8"));

/** Compiles a program. The file name is relative to the project. */
export function program(file) {
  return compile(readFileSync(join(ROOT, file), "utf8"), { name: file.replace(/^.*\/|\.pane$/g, "") });
}

/** The games to test with: the small one of this folder, and the real one as soon as it is
 *  there. The environment can name others: GAMES=web/standin/blocks.pane */
export const GAMES = process.env.GAMES?.split(",") ?? ["tests/why/squares.pane", "game/blocks.pane"].filter(file => existsSync(join(ROOT, file)));

/** Uniform numbers below one from a fixed start, so that runs can be repeated. */
export function randomFrom(seed) {
  let x = seed * 2654435761 >>> 0 || 1;
  return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) / 2 ** 32; };
}

// What the player does, and how often: [key pads, ticks held at least, at most, weight].
const HABITS = [[1, 2, 5, 5], [2, 2, 5, 5], [1, 16, 40, 1], [2, 16, 40, 1], [8, 2, 4, 3], [16, 2, 4, 3], [4, 4, 20, 2], [32, 3, 6, 1]];

/** A History of a game in which somebody presses keys at random moments. */
export function playedAtRandom(image, seconds, seed = 1) {
  const random = randomFrom(seed), history = new History(image);
  const total = HABITS.reduce((sum, h) => sum + h[3], 0), end = FIRST_CYCLE + seconds * 64 * TICK_CYCLES;
  const go = ticks => history.advance(Math.min(end - history.cycle, Math.floor(ticks * TICK_CYCLES)));
  go(8 + random());
  while (history.cycle < end) {
    let pick = random() * total;
    const [bits, least, most] = HABITS.find(h => (pick -= h[3]) < 0);
    history.setKeys(bits);
    go(least + random() * (most - least));
    history.setKeys(0);
    go(2 + random() * 12);
  }
  return history;
}

/** A recorded run (docs/ARCHITECTURE.md, 7.6) as a History. */
export function recorded(image, run, cycles = run.cycles) {
  const history = new History(image);
  for (const [cycle, bits] of run.keys) {
    if (cycle >= cycles) break;
    history.advance(cycle - history.cycle);
    history.setKeys(bits);
  }
  history.advance(cycles - history.cycle);
  return history;
}
