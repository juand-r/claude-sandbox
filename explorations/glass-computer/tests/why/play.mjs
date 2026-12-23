// Test material: programs, and games played by a random but patient player.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { FIRST_CYCLE, History } from "../../why/history.mjs";
import { randomProgram } from "../lang/programs.mjs";

export const ROOT = join(import.meta.dirname, "..", "..");
export const json = file => JSON.parse(readFileSync(join(ROOT, file), "utf8"));

/** Compiles a program. The file name is relative to the project. */
export function program(file) {
  return compile(readFileSync(join(ROOT, file), "utf8"), { name: file.replace(/^.*\/|\.pane$/g, "") });
}

/** The games to test with: the small one of this folder, and the real one as soon as it is
 *  there. The environment can name others: GAMES=tests/why/title.pane,game/blocks.pane */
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

/** A game of GAMES as somebody plays it: the real one as a beginner did in a recording, who
 *  moves pieces too far and back again, the others at random. */
export function played(file, seconds, seed) {
  const image = program(file);
  if (file !== "game/blocks.pane") return playedAtRandom(image, seconds, seed);
  return recorded(image, json("tests/runs/nudge.json"), FIRST_CYCLE + seconds * 64 * TICK_CYCLES);
}

/** The same run, cut into windows of another length. */
export function again(history, snapshotEvery) {
  const other = new History(history.image, { snapshotEvery });
  for (const [cycle, bits] of history.keyEvents) {
    other.advance(cycle - other.cycle);
    other.setKeys(bits);
  }
  other.advance(history.cycle - other.cycle);
  return other;
}

/** Does a place in the program, or where a jump leads from there, belong to the block that runs
 *  when test s comes out true? program: see why/program.mjs. */
export function isInBlock(program, at, s) {
  const { body } = program.tree.statements[s], isIn = i => program.stmt[i] >= 0 && body.some(({ id }) => program.isWithin(program.stmt[i], id));
  return isIn(at) || isIn(program.behindJumps(at));
}

/** A random program, run with random keys. The windows are short, so that statements and
 *  calls go on from one to the next. */
export function randomHistory(seed, cycles = 60000) {
  const random = randomFrom(seed + 1), below = n => Math.floor(random() * n), image = compile(randomProgram(seed).source, { name: "random" });
  const history = new History(image, { snapshotEvery: 100 + below(3000) });
  while (history.cycle < cycles && !history.machine.halted) {
    history.setKeys(below(64));
    history.advance(1 + below(5000));
  }
  return history;
}
