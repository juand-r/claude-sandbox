// Makes the recorded games in tests/runs/ (docs/ARCHITECTURE.md, section 7.6). After every
// change of the game:
//
//   node lang/cli.mjs game/blocks.pane && node game/record.mjs
//
// Every recording has a purpose, and `wants` says what must happen in it. The seeds of the
// player are tried one after the other until a game is right, so the recordings can be made
// again after most changes of the game. Each one is checked with emu/runs.mjs. At the end the
// script prints what the recordings contain.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { crc32 } from "../emu/crc.mjs";
import { Machine, RAM_BASE, TABLE_BASE, TICK_CYCLES, Trace } from "../emu/machine.mjs";
import { check, record } from "../emu/runs.mjs";
import { compile } from "../lang/pane.mjs";
import { Autopilot } from "./autopilot.mjs";

const path = name => fileURLToPath(new URL(name, import.meta.url));
const SOURCE = path("blocks.pane"), IMAGE = path("../build/blocks.json"), RUNS = path("../tests/runs");

const LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16, START = 32, KEYS = [LEFT, RIGHT, DOWN, TURN, DROP, START];
const PLAYING = 1, OVER = 3;                       // values of mode
const COLS = 10, CELLS = 180;                      // of the board
const FIRST_CYCLE = 2;                             // the first one after the reset
const TICKS_PER_SECOND = 64;
const MOST_TRIES = 500;                            // seeds

/** One number for a program and its tables. A recording is only good for the program with
 *  which it was made. */
export const imageCrc = ({ rom, tables }) => crc32(new Uint32Array(tables), crc32(new Uint32Array(rom)));

// --------------------------------------------------------------- the players

/** Sees the game for the first time: is slow, presses keys one by one, does not think of the
 *  next piece, and often goes too far and back again. Habits: game/autopilot.mjs. */
const BEGINNER = {
  look: [22, 50], press: [5, 9], pause: [6, 18], check: [8, 36], patience: [50, 90], start: [50, 70],
  hold: 0, slip: 0.3, astray: 0.2, overturn: 0.3, doubt: 0.25, watch: 0.3, drop: 0.25, ahead: false, bold: false, mood: 5,
};
/** Does not care much where the pieces go, and drops nearly all of them at once. */
const CARELESS = { look: [13, 26], watch: 0, drop: 0.9, ahead: false, bold: false, mood: 16 };

/** Presses keys by a list of [tick, keys], counted from the press of start. The seed is the
 *  tick of that press. The order of the pieces depends on it. */
class Script {
  static KEYS = [
    [0, START], [4, 0], [14, LEFT], [18, 0], [23, LEFT], [27, 0], [31, TURN], [35, 0],
    [40, DOWN], [49, 0], [54, DROP], [58, 0], [69, RIGHT], [73, 0],
  ];
  constructor(seed) { Object.assign(this, { tick: -seed, down: 0 }); }
  keys() {
    this.down = Script.KEYS.find(([tick]) => tick === this.tick)?.[1] ?? this.down;
    this.tick++;
    return this.down;
  }
}

// ------------------------------------------------------------ the recordings

const seconds = ticks => Math.round(ticks / TICKS_PER_SECOND);
const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

const RECORDINGS = {
  short: {
    cycles: 1_500_000,
    player: (image, seed) => new Script(seed),
    wants: g => g.pieces.length === 1 && g.turned === 1 && g.moved === 3 && g.mode === PLAYING,
    about: () => "A game begins, the first piece goes two squares to the left, is turned, pushed down for a moment and dropped, and the second piece makes one step to the right.",
  },
  long: {
    cycles: 60_000_000,
    player: (image, seed) => new Autopilot(image, { seed }),
    wants: g => g.mode === PLAYING && g.levels.length >= 1 && seconds(g.ticks - g.levels[0]) >= 4 && g.clears.length >= 3 && g.clears.includes(4) && g.back >= 3,
    about: g => `The demo player plays for ${seconds(g.ticks)} seconds: ${g.pieces.length} pieces settle, ${g.lines} lines are cleared, ${Math.max(...g.clears)} of them at once, and after ${seconds(g.levels[0])} seconds the next level begins.`,
  },
  over: {
    cycles: 50_000_000,
    player: (image, seed) => new Autopilot(image, { seed, habits: CARELESS }),
    // The second game begins early, so that there is time to see that nothing is left of the first one.
    wants: g => g.mode === PLAYING && g.ends.length === 1 && g.starts.length === 2 && seconds(g.starts[1]) < 30 && g.clears.length >= 1 && g.pieces.filter(tick => tick > g.starts[1]).length >= 4,
    about: g => `A careless player fills the board in ${seconds(g.ends[0] - g.starts[0])} seconds, the game is over, and ${seconds(g.starts[1] - g.ends[0])} seconds later another one begins.`,
  },
  nudge: {
    cycles: 32_000_000,
    player: (image, seed) => new Autopilot(image, { seed, habits: BEGINNER }),
    wants: g => g.mode === PLAYING && g.presses >= 40 && g.pieces.length >= 9 && g.back >= 4 && g.holes >= 3 && g.clears.length >= 1,
    about: g => `A beginner plays for ${seconds(g.ticks)} seconds with ${g.presses} key presses, moves pieces too far and back again, turns them too often, and leaves ${count(g.holes, "hole")} in the wall.`,
  },
};

/** Lets somebody play. Returns the key changes, and what happened in the game, with times in ticks. */
function playAndWatch(image, player, cycles) {
  const machine = new Machine(image), { globals, tables } = image.debug;
  const at = Object.fromEntries(globals.map(({ name, addr }) => [name, addr - RAM_BASE])), read = name => machine.ramS32[at[name] >> 2];
  const board = machine.ram8.subarray(at.board, at.board + CELLS), shapes = tables.find(({ name }) => name === "shapes").addr - TABLE_BASE >> 1;
  const look = () => ({
    mode: read("mode"), flash: read("flash"), lines: read("lines"), level: read("level"), column: read("column"),
    shape: machine.tables16[shapes + 4 * read("kind") + read("turns")], squares: board.reduce((n, b) => n + (b > 0), 0),
  });
  const keys = [], game = { ticks: 0, presses: 0, starts: [], ends: [], pieces: [], clears: [], levels: [], lines: 0, moved: 0, back: 0, turned: 0 };
  let last = null, down = 0, side = 0;

  machine.setReset(1);
  machine.run(FIRST_CYCLE);
  machine.setReset(0);
  for (let tick = 0; ; tick++) {
    // The player looks shortly before every tick, when the program has done its work. A person
    // knows nothing of ticks, so the keys follow at any moment between this look and the next.
    const moment = FIRST_CYCLE + TICK_CYCLES * (tick + 1) - JUST_BEFORE;
    if (moment >= cycles) break;
    machine.run(moment - machine.cycle);

    const now = look();
    last ??= now;
    game.ticks = tick;
    if (now.mode === OVER && last.mode === PLAYING) game.ends.push(tick);
    if (now.mode === PLAYING && last.mode !== PLAYING) game.starts.push(tick);
    if (last.mode === PLAYING && now.squares !== last.squares) game.pieces.push(tick);          // 4 more, less 10 for every full row
    if (now.lines > last.lines) game.clears.push(now.lines - last.lines);
    if (now.level > last.level && now.level > 1) game.levels.push(tick);
    if (now.mode === PLAYING && last.mode === PLAYING && now.squares === last.squares && !now.flash && !last.flash) {
      const step = Math.sign(now.column - last.column);            // it is still the same piece
      if (step !== 0) game.moved++;
      if (step !== 0 && step === -side) game.back++;
      side = step || side;
      if (now.shape !== last.shape) game.turned++;
    } else {
      side = 0;
    }
    last = now;

    const next = player.keys(machine.ram), later = moment + Math.floor(GOLDEN * tick % 1 * (TICK_CYCLES - 1));
    if (next === down || later >= cycles) continue;
    keys.push([later, next]);
    game.presses += KEYS.filter(key => next & key && !(down & key)).length;
    machine.run(later - machine.cycle);
    machine.setKeys(down = next);
  }
  machine.run(cycles - machine.cycle);
  if (machine.halted) throw new Error(`the game stopped in cycle ${machine.cycle}, in line ${image.debug.line[machine.pc >> 2]} of the program`);
  game.mode = read("mode");
  game.lines = game.clears.reduce((sum, n) => sum + n, 0);
  game.holes = board.filter((b, i) => !b && Array.from({ length: Math.floor(i / COLS) }, (_, y) => board[y * COLS + i % COLS]).some(above => above)).length;
  return { keys, game };
}
const JUST_BEFORE = 64;                            // cycles
const GOLDEN = (Math.sqrt(5) - 1) / 2;             // the fractions of its multiples are spread evenly from 0 to 1

/** In which share of the clock cycles does the processor work? In the others it sleeps. */
function busyShare(image, { cycles, keys }) {
  const machine = new Machine(image), trace = new Trace(2 ** 18);
  let busy = 0;
  const runTo = cycle => {
    while (machine.cycle < cycle) {
      machine.runTraced(cycle - machine.cycle, trace);
      busy += trace.count;                         // one entry for every instruction, and an instruction takes one cycle
      trace.clear();
    }
  };
  machine.setReset(1);
  runTo(FIRST_CYCLE);
  machine.setReset(0);
  for (const [cycle, down] of keys) {
    runTo(cycle);
    machine.setKeys(down);
  }
  runTo(cycles);
  return busy / cycles;
}

function make(name, image) {
  const { cycles, player, wants, about } = RECORDINGS[name];
  for (let seed = 1; seed <= MOST_TRIES; seed++) {
    const { keys, game } = playAndWatch(image, player(image, seed), cycles);
    if (!wants(game)) continue;
    const { final } = record(new Machine(image), { program: image.name, cycles, keys });
    const run = { program: image.name, image_crc32: imageCrc(image), about: about(game), cycles, keys, final };
    // One field in a line. Read back and played by somebody else it must lead to the same state.
    const text = `{\n${Object.entries(run).map(([field, value]) => `${JSON.stringify(field)}: ${JSON.stringify(value)}`).join(",\n")}\n}\n`;
    check(new Machine(image), JSON.parse(text));
    writeFileSync(`${RUNS}/${name}.json`, text);
    return { seed, run, game };
  }
  throw new Error(`${name}: none of ${MOST_TRIES} games was as it should be. Has the game changed so much that "wants" in game/record.mjs must change too?`);
}

function main() {
  const image = JSON.parse(readFileSync(IMAGE, "utf8")), fresh = compile(readFileSync(SOURCE, "utf8"), { name: image.name });
  if (imageCrc(image) !== imageCrc(fresh)) throw new Error("build/blocks.json is not made from the present game/blocks.pane. First run: node lang/cli.mjs game/blocks.pane");
  mkdirSync(RUNS, { recursive: true });
  const rows = {};
  for (const name of Object.keys(RECORDINGS)) {
    const { seed, run, game } = make(name, image);
    console.log(`tests/runs/${name}.json: ${run.about}`);
    rows[name] = {
      seed, cycles: run.cycles, seconds: Number((run.cycles / TICK_CYCLES / TICKS_PER_SECOND).toFixed(1)), "key presses": game.presses,
      pieces: game.pieces.length, "lines at once": game.clears.join(" "), levels: 1 + game.levels.length, holes: game.holes,
      "processor works": `${(100 * busyShare(image, run)).toFixed(1)} %`,
    };
  }
  console.table(rows);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main();
