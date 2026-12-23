// Does game/blocks.pane follow the rules in game/README.md? The program and a second version
// of the rules (model.mjs) get the same key presses, and after every tick they must agree
// about everything: the falling piece, the board, the numbers, the whole screen and the sound.
// Every tick must also be done in time, and no sound may go on for longer than a second.
//
//   node --test tests/game/rules.test.mjs

import assert from "node:assert/strict";
import { test } from "node:test";
import { Autopilot } from "../../game/autopilot.mjs";
import { Bag, COLS, FLASH, KINDS, Model, PLAYING, ROWS, SOUNDS, squaresOf } from "./model.mjs";
import { painter } from "./picture.mjs";
import { TICK_CYCLES } from "../../emu/machine.mjs";
import { compileGame, KEY, Player } from "./play.mjs";
import { Dice, Fingers } from "./random.mjs";

const image = compileGame(), pictureOf = painter(image);
const MOVING = 6000;                               // cycles that a tick with a moving piece may take
const SECOND = 64;                                 // ticks
const USUAL = /^(repeat|turn|no turn|start in|the other)/;           // events of the model that do not make a tick special
const SAME = ["mode", "kind", "turns", "column", "row", "next_kind", "waited", "hurry", "score", "best", "lines", "level"];

// --------------------------------------------------- program and model side by side

class Pair {
  player = new Player(image);
  model = new Model();
  ticks = 0;
  counts = {};                                     // how often each event of the model happened
  slowest = {};                                    // the most cycles that a tick with this event took
  loud = 0;                                        // ticks since the sound was last off
  sound = { ticks: 0, longest: 0, shortestWave: Infinity };

  round(keys = 0) {
    const { player, model } = this, work = player.round(keys), { time } = player.machine;
    const seed = player.get("seed") >>> 0;
    model.round(keys, seed);
    this.ticks += 1;
    for (const event of model.events) this.counts[event] = (this.counts[event] ?? 0) + 1;
    if (model.isStarting) assert.equal(seed, time - time % TICK_CYCLES, "the pieces depend on the tick in which start was pressed");
    this.compare();
    this.measure(work);
  }

  /** Was the tick done in time, and does the sound stop? */
  measure(work) {
    const { model, slowest, sound, player: { machine: { toneP } } } = this, special = model.events.filter(event => !USUAL.test(event));
    const [usual, limit] = model.mode !== PLAYING ? ["no game", TICK_CYCLES] : model.flash > 0 ? ["rows come down", TICK_CYCLES] : ["a piece moves", MOVING];
    for (const event of special.length > 0 ? special : [usual]) slowest[event] = Math.max(slowest[event] ?? 0, work);
    assert.ok(work < (special.length > 0 ? TICK_CYCLES : limit), `tick ${this.ticks} took ${work} cycles: ${special.length > 0 ? special : usual}`);
    this.loud = toneP === 0 ? 0 : this.loud + 1;
    if (toneP > 0) Object.assign(sound, { ticks: sound.ticks + 1, longest: Math.max(sound.longest, this.loud), shortestWave: Math.min(sound.shortestWave, 2 * (toneP + 1)) });
    assert.ok(this.loud <= SECOND, `a sound has not stopped for ${this.loud} ticks`);
  }

  compare() {
    const { player, model } = this, when = `tick ${this.ticks}`;
    for (const name of SAME) assert.equal(player.get(name), model[name], `${name}, ${when}`);
    assert.equal(player.get("flash"), model.flash > 0 ? 1 : 0, `flash, ${when}`);
    assert.deepEqual(player.get("board"), model.board, `board, ${when}`);
    const { toneP } = player.machine, hertz = toneP === 0 ? 0 : Math.round(TICK_CYCLES * SECOND / 2 / (toneP + 1));
    assert.equal(hertz, model.hertz, `the tone in hertz, ${when}`);
    const screen = player.machine.ram16, wrong = pictureOf(model).findIndex((pixels, i) => pixels !== screen[i]);
    assert.equal(wrong, -1, `the screen is wrong in line ${wrong >> 4}, column ${wrong & 15}, ${when}`);
  }

  /** Presses start until a game is on. */
  begin() {
    while (this.model.mode !== PLAYING) for (const keys of [KEY.start, 0]) this.round(keys);
  }

  /** Puts both into another situation, the screen too. changes: the names of the model. The
   *  model keeps `rows` and writes into it, so it has to be a new one every time. */
  arrange(changes) {
    const { player, model } = this;
    Object.assign(model, changes);
    assert.ok(model.flash === 0 && !model.mustPause && model.rows.every(row => row.includes(0)) && model.fits(), "this cannot happen in a game: a row is full already, or the piece stands in the way of others");
    for (const name of SAME) player.set(name, model[name]);
    model.board.forEach((pane, i) => player.set("board", pane, i));
    player.machine.ram16.set(pictureOf(model));
    this.compare();
  }
}

function report(t, { ticks, counts, slowest, sound }) {
  const list = of => Object.entries(of).sort(([a], [b]) => a < b ? -1 : 1).map(([event, n]) => `${event} ${n}`).join(", ");
  t.diagnostic(`${ticks} ticks. How often: ${list(counts)}`);
  t.diagnostic(`most cycles in a tick with: ${list(slowest)}`);
  t.diagnostic(`sound in ${(100 * sound.ticks / ticks).toFixed(1)} % of the ticks, for at most ${sound.longest} in a row, never higher than ${Math.round(TICK_CYCLES * SECOND / sound.shortestWave)} hertz`);
}
const happened = ({ counts }, least) => { for (const [event, n] of Object.entries(least)) assert.ok((counts[event] ?? 0) >= n, `"${event}" has to happen at least ${n} times, or this test says little`); };

// ------------------------------------------------------------- the tests, the quick ones first

test("a piece can be turned everywhere in an empty frame", t => {
  const pair = new Pair(), rows = () => Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  let poses = 0;
  for (let kind = 0; kind < KINDS; kind++) {
    for (let turns = 0; turns < 4; turns++) {
      for (let column = -2; column < COLS; column++) {
        for (const row of [0, 1, 9, ROWS - 4, ROWS - 3, ROWS - 2, ROWS - 1]) {
          const change = { kind, turns, column, row, waited: 0, hurry: 0, level: 1 };
          if (!Object.assign(new Model(), change).fits()) continue;
          pair.begin();
          pair.arrange({ ...change, rows: rows() });
          pair.round(KEY.turn);
          pair.round();
          assert.equal(pair.player.get("turns"), (turns + 1) % 4, `kind ${kind}, ${turns} turns, column ${column}, row ${row}`);
          poses += 1;
        }
      }
    }
  }
  report(t, pair);
  assert.ok(poses > 1000, `only ${poses} poses`);
});

test("a turn that does not fit steps aside or up", t => {
  const pair = new Pair(), dice = new Dice(8);
  for (let i = 0; i < 1000; i++) {
    pair.begin();
    const rows = Array.from({ length: ROWS }, () => Array.from({ length: COLS }, () => dice.below(4) === 0 ? 1 + dice.below(KINDS) : 0));
    for (const row of rows) if (!row.includes(0)) row[0] = 0;
    const change = { rows, waited: 0, hurry: 0, level: 1 };
    do Object.assign(change, { kind: dice.below(KINDS), turns: dice.below(4), column: dice.between(-2, COLS - 1), row: dice.below(ROWS) });
    while (!Object.assign(new Model(), change).fits());
    pair.arrange(change);
    pair.round(KEY.turn);
    pair.round();
  }
  report(t, pair);
  happened(pair, { "turn 0,0": 100, "turn 1,0": 50, "turn -1,0": 50, "turn 2,0": 5, "turn -2,0": 5, "turn 0,-1": 20, "turn 0,-2": 10, "no turn": 20 });
});

test("no tick takes too long, whatever the piece, the place and the keys", t => {
  const pair = new Pair(), numbers = { level: 13, lines: 103, score: 98_765 }, rowsOf = isPane => Array.from({ length: ROWS }, (_, y) => Array.from({ length: COLS }, (_, x) => isPane(x, y) ? 1 + (x + y) % KINDS : 0));
  const poses = [];
  for (let kind = 0; kind < KINDS; kind++) {
    for (let turns = 0; turns < 4; turns++) {
      const squares = squaresOf(kind, turns);
      for (let column = -2; column < COLS; column++) if (squares.every(([x]) => x + column >= 0 && x + column < COLS)) poses.push({ kind, turns, column, squares });
    }
  }
  // Every piece falls through a shaft as wide as itself from the top to the bottom, with every
  // other key at the same moment and an empty bag, and for most of the next pieces there is no room.
  for (const { squares, ...pose } of poses) {
    const isShaft = x => squares.some(([sx]) => sx + pose.column === x);
    for (let next_kind = 0; next_kind < KINDS; next_kind++) {
      const rows = rowsOf((x, y) => !isShaft(x) && (x < COLS - 1 || y < 2));
      pair.begin();
      pair.arrange({ ...pose, ...numbers, next_kind, row: 0, waited: 0, hurry: 0, rows });
      pair.player.set("bag_count", 0);
      pair.model.bag.pieces = [];
      pair.round(KEY.left | KEY.right | KEY.down | KEY.turn | KEY.drop);
      while (pair.model.flash > 0) pair.round();
      pair.round();
    }
  }
  // The same with rows that get full, and with all others coming down.
  for (const { squares, ...pose } of poses) {
    pair.begin();
    pair.arrange({ ...pose, ...numbers, row: 0, waited: 0, hurry: 0, rows: rowsOf(x => !squares.some(([sx]) => sx + pose.column === x)) });
    pair.round(KEY.left | KEY.right | KEY.down | KEY.turn | KEY.drop);
    while (pair.model.flash > 0) pair.round();
    pair.round();
  }
  // A piece in the open does everything at once.
  for (const { squares, ...pose } of poses) {
    pair.begin();
    pair.arrange({ ...pose, ...numbers, row: 0, waited: 60, hurry: 0, rows: rowsOf(() => false) });
    pair.round(KEY.left | KEY.right | KEY.down | KEY.turn);
    pair.round();
  }
  report(t, pair);
  happened(pair, { end: 500, "4 rows": 10 });
  const title = new Player(image).machine.time;
  t.diagnostic(`the title is painted ${title} cycles after power on`);
  assert.ok(title < 2 * TICK_CYCLES);
});

test("at every level an undisturbed piece falls and settles as slowly as the rules say", t => {
  const pair = new Pair();
  for (let level = 1; level <= 15; level++) {
    pair.begin();
    pair.arrange({ rows: Array.from({ length: ROWS }, () => Array(COLS).fill(0)), level, lines: 8 * (level - 1), waited: 0 });
    const from = pair.ticks, settled = pair.counts.settle ?? 0;
    while ((pair.counts.settle ?? 0) === settled) pair.round();
    t.diagnostic(`level ${level}: ${((pair.ticks - from) / 64).toFixed(1)} seconds from the top to the bottom`);
  }
});

test("two sounds that run into each other stop within a second, too", t => {
  const pair = new Pair(), LEVEL_SOUND = 24, BLOCK = 1;        // ticks, a kind
  for (let wait = 0; wait <= LEVEL_SOUND + 1; wait++) {
    pair.begin();
    // A bar fills one row, and the next level begins. The next piece has just enough room, and
    // when it is dropped the game is over: the longest sound comes on top of the second longest.
    const isPane = (x, y) => y > 0 && x > 0 && (x < COLS - 1 || y === ROWS - 1);
    pair.arrange({
      kind: 0, turns: 1, column: -2, row: 0, next_kind: BLOCK, waited: 0, hurry: 0, level: 1, lines: 7, score: 0,
      rows: Array.from({ length: ROWS }, (_, y) => Array.from({ length: COLS }, (_, x) => isPane(x, y) ? 1 + (x + y) % KINDS : 0)),
    });
    pair.round(KEY.drop);
    while (pair.model.flash > 0) pair.round();
    for (let i = 0; i < wait; i++) pair.round();
    pair.round(KEY.drop);
    while (pair.model.hertz > 0 || pair.model.notes.length > 0) pair.round();
  }
  report(t, pair);
  happened(pair, { "1 rows": LEVEL_SOUND + 2, end: LEVEL_SOUND + 2 });
});

test("a pause changes nothing, in whatever tick it comes, even while rows are taken out", t => {
  const pair = new Pair(), dice = new Dice(9), bar = { kind: 0, turns: 1, column: -2, waited: 0, hurry: 0, lines: 0, score: 0, level: 1 };
  const pause = () => { for (const keys of [KEY.start, 0, KEY.left, 0, KEY.start, 0]) pair.round(keys); };
  // Start pressed in a flash stops the game when the rows are gone, and pressed again it changes nothing.
  // A bar falls into a shaft at the left and fills four rows. Some of them are behind the word PAUSE.
  for (const top of [4, 6, 7, 8, 9]) {
    for (let wait = 0; wait <= FLASH; wait++) {
      const isPane = (x, y) => y < top ? x > 0 && dice.below(3) === 0 : y < top + 4 ? x > 0 : x !== 5;
      pair.begin();
      pair.arrange({ ...bar, row: 0, rows: Array.from({ length: ROWS }, (_, y) => Array.from({ length: COLS }, (_, x) => isPane(x, y) ? 1 + dice.below(KINDS) : 0)) });
      pair.round(KEY.drop);
      for (let i = 0; i < wait; i++) pair.round();
      pause();
      while (pair.model.flash > 0) pair.round();
      for (let i = 0; i < 3; i++) pair.round();
    }
  }
  // Start is pressed in a flash after which there is no room for the next piece. The next game must not begin with a pause.
  pair.begin();
  pair.arrange({ ...bar, row: 0, next_kind: 1, rows: Array.from({ length: ROWS }, (_, y) => Array.from({ length: COLS }, (_, x) => x > 0 && (y === ROWS - 1 || x < COLS - 1) ? 1 : 0)) });
  pair.round(KEY.drop);
  pair.round(KEY.start);
  while (pair.model.flash > 0) pair.round();
  assert.equal(pair.player.get("mode"), 3);
  pair.begin();
  for (let i = 0; i < 3; i++) pair.round();
  assert.equal(pair.player.get("mode"), PLAYING);
  // The same with a piece that is falling behind the word.
  for (let row = 0; row < ROWS - 4; row++) {
    pair.arrange({ ...bar, row, rows: Array.from({ length: ROWS }, () => Array(COLS).fill(0)) });
    pause();
  }
  report(t, pair);
  happened(pair, { "4 rows": 5 * (FLASH + 1), "start in a flash": 5 * FLASH, pause: 5 * (FLASH + 1) + ROWS - 4, end: 1 });
});

test("every set of full rows is taken out, at every level and score", t => {
  const pair = new Pair(), dice = new Dice(6), patterns = new Set();
  for (let i = 0; i < 1000; i++) {
    pair.begin();
    // A piece hangs above a hole that it fits into. Beside the hole some rows have more gaps.
    const kind = dice.below(KINDS), turns = dice.below(4), squares = squaresOf(kind, turns);
    const xs = squares.map(([x]) => x), depth = 1 + Math.max(...squares.map(([, y]) => y));
    const column = dice.between(-Math.min(...xs), COLS - 1 - Math.max(...xs)), goal = dice.between(5, ROWS - depth);
    const isHole = (x, y) => squares.some(([sx, sy]) => x === column + sx && y <= goal + sy);
    const rows = Array.from({ length: ROWS }, (_, y) => {
      const row = Array.from({ length: COLS }, (_, x) => y < 4 || isHole(x, y) ? 0 : 1 + dice.below(KINDS));
      for (let gaps = y < goal ? dice.below(COLS) : dice.below(2) * dice.between(1, 3); gaps > 0; gaps--) row[dice.below(COLS)] = 0;
      if (!row.includes(0)) row[dice.below(COLS)] = 0;                 // in a game no row is full before a piece settles
      return row;
    });
    const lines = dice.below(200), score = dice.below(100_000), level = Math.min(15, 1 + Math.floor(lines / 8));
    pair.arrange({ kind, turns, column, row: 0, waited: 0, hurry: 0, rows, lines, score, level });
    pair.round(KEY.drop);
    const { flash } = pair.model;
    if (flash > 0) patterns.add(pair.model.before.map(row => row.includes(0) ? "." : "X").join("").replace(/^\.+|\.+$/g, ""));
    for (let k = dice.between(flash, flash + 40); k > 0; k--) pair.round();
  }
  report(t, pair);
  t.diagnostic(`patterns of full rows: ${[...patterns].sort().join(" ")}`);
  happened(pair, { "1 rows": 100, "2 rows": 100, "3 rows": 20, "4 rows": 5 });
  for (const pattern of ["X", "XX", "XXX", "XXXX", "X.X", "XX.X", "X.XX", "X..X"]) assert.ok(patterns.has(pattern), `no example of the pattern ${pattern}`);
});

test("somebody who presses keys at random gets a game by the rules", t => {
  const pair = new Pair(), fingers = new Fingers(new Dice(5), { rest: 40, start: 1000 });
  for (let i = 0; i < 40_000; i++) pair.round(fingers.keys(pair.model.mode));
  report(t, pair);
  happened(pair, { start: 20, end: 20, settle: 500, repeat: 500, pause: 20, "turn 0,0": 100, "the other key's turn": 50 });
});

test("of left and right the key that was pressed last counts, and then the other one again", t => {
  const pair = new Pair(), WAY = 40;               // ticks, enough from one wall to the other
  pair.begin();
  pair.arrange({ kind: 1, turns: 0, column: 3, row: 0, waited: 0, hurry: 0, level: 1, rows: Array.from({ length: ROWS }, () => Array(COLS).fill(0)) });
  const hold = keys => { for (let i = 0; i < WAY; i++) pair.round(keys); return pair.player.get("column"); };
  const columns = [hold(KEY.left), hold(KEY.left | KEY.right), hold(KEY.left)];
  assert.deepEqual(columns, [-1, COLS - 3, -1]);   // the block fills the two columns in the middle of its field
  t.diagnostic(`left, left and right, left again: the block goes to columns ${columns.join(", ")}`);
});

test("every note is longer than a picture of the page, which looks at the tone 60 times a second", () => {
  for (const [, ticks] of SOUNDS.flat()) assert.ok(ticks * TICK_CYCLES > 2 ** 20 / 60);
});

test("the demo player, disturbed by other keys, plays by the rules", t => {
  const pair = new Pair();
  for (const seed of [1, 2, 3, 4]) {
    const pilot = new Autopilot(image, { seed }), fingers = new Fingers(new Dice(seed), { rest: 400 * seed, start: 1000 });
    for (let i = 0; i < 12_000; i++) pair.round(pilot.keys(pair.player.machine.ram) ^ fingers.keys(pair.model.mode));
  }
  report(t, pair);
  // Three and four rows at once are rare here. The test of every set of full rows makes sure of them.
  happened(pair, { settle: 500, "1 rows": 20, "2 rows": 10, repeat: 300, pause: 20 });
});

// ------------------------------------------------------------- the order of the pieces

/** The first pieces of a game that begins at a certain tick, for somebody who presses these
 *  keys. `held` are other keys that are down before and while start is pressed. */
function order(start, keysAt, count, held = 0) {
  const player = new Player(image), found = [];
  player.rounds(start - 20);
  player.rounds(20, held);
  player.round(KEY.start | held);
  let settled = 0, last = -1;
  for (let i = 0; found.length < count; i++) {
    player.round(keysAt(i));
    assert.equal(player.get("mode"), PLAYING, "the game ended too soon for this test");
    settled = player.get("board").filter(pane => pane > 0).length + COLS * player.get("lines");
    if (settled !== last && player.get("flash") === 0) found.push(player.get("kind"));
    last = settled;
  }
  return found;
}

test("the order of the pieces depends on the tick of the start and on nothing else", t => {
  const COUNT = 8;
  const quiet = order(100, () => 0, COUNT), later = order(101, () => 0, COUNT);
  for (let k = 0; k < 5; k++) {
    const fingers = new Fingers(new Dice(k), { rest: 60, start: null });
    assert.deepEqual(order(100, () => fingers.keys(PLAYING), COUNT), quiet);
  }
  // Other keys make the program a few cycles later. That must not matter.
  for (const held of [KEY.left, KEY.right, KEY.left | KEY.right, KEY.down | KEY.turn | KEY.drop, 31]) {
    assert.deepEqual(order(100, () => 0, COUNT, held), quiet, `keys ${held} held while start is pressed`);
  }
  assert.notDeepEqual(later, quiet, "a start one tick later should give another order");
  t.diagnostic(`start at tick 100: ${quiet.join(" ")}, at tick 101: ${later.join(" ")}`);
});

test("the bag is fair", t => {
  // Every start that a player can choose: one per tick, until the clock comes round again.
  const player = new Player(image);
  player.round(KEY.start);
  const first = player.get("seed") >>> 0, TICK = TICK_CYCLES, STARTS = 2 ** 32 / TICK;
  const orders = new Map(), places = Array.from({ length: 3 * KINDS }, () => Array(KINDS).fill(0));
  for (let i = 0; i < STARTS; i++) {
    const bag = new Bag((first + i * TICK) % 2 ** 32), pieces = Array.from({ length: 3 * KINDS }, () => bag.draw());
    for (let at = 0; at < pieces.length; at += KINDS) assert.equal(new Set(pieces.slice(at, at + KINDS)).size, KINDS, "seven pieces in a row are all different");
    pieces.forEach((kind, place) => { places[place][kind] += 1; });
    const name = pieces.slice(0, KINDS).join("");
    orders.set(name, (orders.get(name) ?? 0) + 1);
  }
  const shares = places.flat().map(n => n / STARTS * KINDS), counts = [...orders.values()], usual = STARTS / 5040;
  const spread = counts.reduce((sum, n) => sum + (n - usual) ** 2 / usual, 0);
  t.diagnostic(`${STARTS} starts: every kind comes in every place ${Math.min(...shares).toFixed(3)} to ${Math.max(...shares).toFixed(3)} times as often as it should`);
  t.diagnostic(`${orders.size} of the 5040 orders of the first bag occur, ${Math.min(...counts)} to ${Math.max(...counts)} times, on average ${usual.toFixed(1)}. Chi squared: ${spread.toFixed(0)}, pure chance gives 5039 +- 100`);
  assert.ok(Math.min(...shares) > 0.98 && Math.max(...shares) < 1.02);
  assert.equal(orders.size, 5040);
});
