// The demo player (game/autopilot.mjs) and the recorded games (game/record.mjs, tests/runs/).
//
//     node --test tests/game/autopilot.test.mjs
//
// The player is watched on the real game, on engine E. The numbers that the tests print say
// how it plays: how long, how full the board is, and what its hands do.

import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { crc32 } from "../../emu/crc.mjs";
import { Machine, TICK_CYCLES } from "../../emu/machine.mjs";
import { check } from "../../emu/runs.mjs";
import { Autopilot } from "../../game/autopilot.mjs";
import { imageCrc } from "../../game/record.mjs";
import { compile } from "../../lang/pane.mjs";
import { GAME, KEY, Player } from "./play.mjs";

const TITLE = 0, PLAYING = 1, PAUSED = 2, OVER = 3;          // mode
const SECOND = 64, MINUTE = 60 * SECOND;                     // in ticks
const COLS = 10, ROWS = 18;
const LEFT_HAND = [KEY.left, KEY.right, KEY.down], RIGHT_HAND = [KEY.turn, KEY.drop, KEY.start];

// Read only once: somebody may be working on the game while the tests run.
const source = readFileSync(GAME, "utf8"), image = compile(source, { name: "blocks" });

/** The game with the demo player at the keys. */
class Show {
  constructor({ seed = 1, habits } = {}) {
    this.game = new Player(image);
    this.player = new Autopilot(image, { seed, habits });
    this.tick = 0;
  }
  get(name) { return this.game.get(name); }

  /** One tick. `instead`: the keys that somebody else presses in this tick. Returns the keys of the player. */
  step(instead) {
    const keys = this.player.keys(this.game.machine.ram);
    this.game.round(instead ?? keys);
    this.tick++;
    return keys;
  }
  /** Goes on until the condition is true. Returns how many ticks that took. */
  until(condition, most, what) {
    const from = this.tick;
    while (!condition()) {
      assert.ok(this.tick - from < most, `${what}: not within ${most} ticks`);
      this.step();
    }
    return this.tick - from;
  }
  /** The heights of the columns, and the number of squares and of holes under other squares. */
  board() {
    const board = this.get("board"), heights = new Array(COLS).fill(0);
    let squares = 0, holes = 0;
    board.forEach((look, i) => {
      const column = i % COLS;
      if (look) {
        squares++;
        heights[column] ||= ROWS - Math.floor(i / COLS);
      } else if (heights[column]) holes++;
    });
    return { squares, holes, heights };
  }
}

const mean = list => list.reduce((sum, x) => sum + x, 0) / list.length;
const percent = (part, whole) => `${Math.round(100 * part / whole)} %`;

/** The keys for each of the first ticks after power on. The engine must hold the game already.
 *  This runs in node and, sent as source text, in a browser. */
function keysOn(engine, player, ticks, cyclesPerTick) {
  engine.setReset(1);
  engine.run(2);
  engine.setReset(0);
  engine.run(cyclesPerTick / 2);
  return Array.from({ length: ticks }, () => {
    const keys = player.keys(engine.ram);
    engine.setKeys(keys);
    engine.run(cyclesPerTick);
    return keys;
  });
}
const keysInNode = (seed, ticks) => keysOn(new Machine(image), new Autopilot(image, { seed }), ticks, TICK_CYCLES);

test("the same seed gives the same keys, another seed gives others", () => {
  const first = keysInNode(7, MINUTE);
  assert.deepEqual(keysInNode(7, MINUTE), first);
  assert.notDeepEqual(keysInNode(8, MINUTE), first);
  assert.ok(new Set(first).size > 5, "in a minute it needs most of its keys");
});

const GATES = new URL("../../build/gates.wasm", import.meta.url);

test("it presses the same keys when the game runs on the gates", { skip: existsSync(GATES) ? false : "build/gates.wasm has not been built" }, async () => {
  const { Gates } = await import("../hw/gates.mjs"), gates = await Gates.open();
  gates.load(image);
  gates.powerUp();
  assert.deepEqual(keysOn(gates, new Autopilot(image, { seed: 3 }), 20 * SECOND, TICK_CYCLES), keysInNode(3, 20 * SECOND));
});

test("it presses the same keys in a browser", async () => {
  const { chromium } = createRequire(import.meta.url)("playwright");
  const server = createServer(({ url }, response) => {
    if (url === "/") return response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>test</title>");
    if (!/^\/(emu|game)\/\w+\.mjs$/.test(url)) return response.writeHead(404).end();
    return response.writeHead(200, { "content-type": "text/javascript" }).end(readFileSync(new URL(`../..${url}`, import.meta.url)));
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    const there = await page.evaluate(async ([game, ticks, code]) => {
      const { Machine: Engine, TICK_CYCLES: cyclesPerTick } = await import("/emu/machine.mjs"), { Autopilot: Player } = await import("/game/autopilot.mjs");
      return new Function(`return ${code}`)()(new Engine(game), new Player(game, { seed: 4 }), ticks, cyclesPerTick);
    }, [image, MINUTE, keysOn.toString()]);
    assert.deepEqual(there, keysInNode(4, MINUTE));
  } finally {
    await browser.close();
    server.close();
  }
});

test("it only looks, and never writes into the memory", () => {
  const show = new Show({ seed: 2 }), { ram } = show.game.machine;
  for (let i = 0; i < 40 * SECOND; i++) {
    const before = crc32(ram), keys = show.player.keys(ram);
    assert.equal(crc32(ram), before, `tick ${i}`);
    show.game.round(keys);
  }
  assert.ok(show.board().squares > 0);
});

test("it plays long games, and the board is worth looking at", () => {
  const GAMES = 20, LONGEST = 9 * MINUTE, LONG = 4 * MINUTE;
  const FILLED = 20 * SECOND;                       // so long it takes until there is something on the board
  const lengths = [], levels = [], boards = [], clears = [0, 0, 0, 0, 0];
  let minutes = 0;
  for (let seed = 1; seed <= GAMES; seed++) {
    const show = new Show({ seed });
    show.until(() => show.get("mode") === PLAYING, 4 * SECOND, "the first game");
    const start = show.tick;
    let lines = 0;
    while (show.get("mode") === PLAYING && show.tick - start < LONGEST) {
      show.step();
      const now = show.get("lines");
      if (now > lines) clears[now - lines] += now - lines;
      lines = now;
      if (show.tick % 16 === 0 && show.tick - start > FILLED && !show.get("flash")) boards.push(show.board());
    }
    lengths.push(show.tick - start);
    levels.push(show.get("level"));
    minutes += (show.tick - start) / MINUTE;
  }
  const long = lengths.filter(ticks => ticks >= LONG).length, lines = clears.reduce((sum, n) => sum + n), squares = mean(boards.map(b => b.squares));
  const height = mean(boards.map(b => mean(b.heights))), highest = mean(boards.map(b => Math.max(...b.heights))), holes = mean(boards.map(b => b.holes));
  console.log(`${GAMES} games: ${long} are longer than ${LONG / MINUTE} minutes, they last for ${Math.round(Math.min(...lengths) / SECOND)} to ${Math.round(Math.max(...lengths) / SECOND)} seconds and end in level ${Math.min(...levels)} to ${Math.max(...levels)}
    ${(lines / minutes).toFixed(1)} lines per minute; share of the lines that go alone, two, three, four at once: ${clears.slice(1).map(n => percent(n, lines)).join(", ")}
    from second ${FILLED / SECOND} on: ${squares.toFixed(1)} of ${COLS * ROWS} squares filled (${percent(squares, COLS * ROWS)}), ${holes.toFixed(1)} holes, columns ${height.toFixed(1)} rows high, the highest ${highest.toFixed(1)}`);
  assert.ok(long >= 0.75 * GAMES, "most games shall last for some minutes");
  assert.ok(Math.max(...lengths) < LONGEST, "every game shall end, before it is only a race");
  assert.ok(squares > 42 && squares < 78, "about a third of the board shall be filled");
  assert.ok(highest < 12, "it shall not live dangerously all the time");
  assert.ok(holes < 4, "a good player leaves few holes");
  assert.ok(lines / minutes > 15);
  assert.ok(clears[1] < 0.3 * lines, "most lines shall go in company");
});

/** Every press of a key: which one, from which tick, and for how many. */
function pressesIn(log) {
  const presses = [];
  for (const key of Object.values(KEY)) {
    log.forEach((keys, tick) => {
      if (!(keys & key) || log[tick - 1] & key) return;
      let ticks = 1;
      while (log[tick + ticks] & key) ticks++;
      presses.push({ key, tick, ticks });
    });
  }
  return presses.sort((a, b) => a.tick - b.tick);
}

test("its hands are the hands of a person", () => {
  const SHORT = 7, REPEATS = 11, LONGEST = 137;     // ticks: a single press, a held key acts again, about two seconds
  const count = { pieces: 0, dropped: 0, pushed: 0, watched: 0, corrected: 0, held: 0, presses: 0 }, lengths = [], looks = [];
  let ticks = 0;
  for (let seed = 1; seed <= 12; seed++) {
    // The first two levels, in which the pieces are slow and nobody has to hurry.
    const show = new Show({ seed }), log = [], pieces = [];
    let settled = -1;
    while (show.get("mode") !== OVER && show.get("level") < 3) {
      log.push(show.step());
      // A new piece: with every one that settles the board gets fuller, or lines go.
      const { squares } = show.board(), now = show.get("mode") === PLAYING && show.get("flash") === 0 ? squares + COLS * show.get("lines") : settled;
      if (now !== settled) pieces.push(log.length);
      settled = now;
    }
    ticks += log.length;
    for (const keys of log) {
      for (const hand of [LEFT_HAND, RIGHT_HAND]) assert.ok(hand.filter(key => keys & key).length <= 1, `seed ${seed}: one hand on two keys`);
    }

    const presses = pressesIn(log);
    for (const hand of [LEFT_HAND, RIGHT_HAND]) {
      const own = presses.filter(({ key }) => hand.includes(key));
      own.slice(1).forEach((p, i) => assert.ok(p.tick - own[i].tick - own[i].ticks >= 4, `seed ${seed}, tick ${p.tick}: no pause between two presses`));
    }
    for (const { key, tick, ticks } of presses.slice(0, -1)) {                 // the last one may have been cut off
      assert.ok(ticks >= 4 && ticks < LONGEST, `seed ${seed}, tick ${tick}: key ${key} is down for ${ticks} ticks`);
      assert.ok(ticks <= SHORT || [KEY.left, KEY.right, KEY.down].includes(key), `seed ${seed}, tick ${tick}: there is no reason to hold key ${key}`);
      if (key !== KEY.down) lengths.push(ticks);
    }
    pieces.slice(0, -1).forEach((from, i) => {
      const own = presses.filter(({ tick }) => tick >= from && tick < pieces[i + 1]), sideways = own.filter(({ key }) => key === KEY.left || key === KEY.right);
      const has = key => own.some(p => p.key === key), last = own.at(-1);
      count.pieces++;
      count.dropped += has(KEY.drop);
      count.pushed += has(KEY.down);
      // Nothing is pressed for more than a second while the piece falls.
      count.watched += own.some((p, n) => (own[n + 1]?.tick ?? pieces[i + 1]) - p.tick - p.ticks > SECOND) || (last === undefined && pieces[i + 1] - from > SECOND);
      count.corrected += new Set(sideways.map(({ key }) => key)).size === 2;
      count.held += sideways.some(p => p.ticks >= REPEATS);
      if (own.length > 0) looks.push(own[0].tick - from);
    });
    count.presses += presses.length;
  }
  const inPieces = name => percent(count[name], count.pieces);
  console.log(`${count.pieces} pieces in ${(ticks / MINUTE).toFixed(0)} minutes: dropped ${inPieces("dropped")}, pushed down ${inPieces("pushed")}, watched for more than a second ${inPieces("watched")}
    moved by holding the key ${inPieces("held")}, moved to and fro ${inPieces("corrected")}; ${(count.presses / ticks * MINUTE).toFixed(0)} key presses per minute
    first key ${Math.round(1000 * Math.min(...looks) / SECOND)} to ${Math.round(1000 * Math.max(...looks) / SECOND)} ms after a new piece, on average ${Math.round(1000 * mean(looks) / SECOND)}; shortest press ${Math.round(1000 * Math.min(...lengths) / SECOND)} ms`);
  assert.ok(Math.min(...looks) >= 0.2 * SECOND, "nobody knows at once where a piece shall go");
  for (const [name, least] of Object.entries({ dropped: 0.3, pushed: 0.15, watched: 0.02, corrected: 0.03, held: 0.1 })) {
    assert.ok(count[name] >= least * count.pieces, `${name}: only ${count[name]} of ${count.pieces} pieces`);
    assert.ok(count[name] <= 0.8 * count.pieces, `${name}: ${count[name]} of ${count.pieces} pieces, that is no variety`);
  }
});

test("it starts a game from the title, leaves a pause, and begins again after the end", () => {
  const PATIENCE = [1.5 * SECOND, 2.6 * SECOND];    // about two seconds, and the time that the game needs
  const waits = [], wait = (mode, what) => {
    const ticks = show.until(() => show.get("mode") === PLAYING, PATIENCE[1], `from mode ${mode}, ${what}`);
    assert.ok(ticks >= PATIENCE[0], `${what}: already after ${ticks} ticks`);
    waits.push(ticks);
  };
  let show;
  for (let seed = 1; seed <= 10; seed++) {
    show = new Show({ seed });
    assert.equal(show.get("mode"), TITLE);
    wait(TITLE, "it presses start on the title");
    const pieces = n => {
      const before = show.board().squares + COLS * show.get("lines");
      show.until(() => show.board().squares + COLS * show.get("lines") >= before + 4 * n, 6 * n * SECOND, `${n} pieces settle`);
    };
    pieces(3);

    for (let i = 0; i < 4; i++) show.step(KEY.start);           // somebody else stops the game
    assert.equal(show.get("mode"), PAUSED);
    wait(PAUSED, "it goes on after a pause");
    pieces(3);

    // A row of squares near the top, so that the next piece has no room. The present one must be below it.
    show.until(() => show.get("row") > 2 && !show.get("flash"), MINUTE, "a piece is pushed down, not dropped");
    for (let column = 0; column < COLS - 1; column++) show.game.set("board", 1, COLS + column);
    show.until(() => show.get("mode") === OVER, 10 * SECOND, "the game ends");
    wait(OVER, "it begins another game");
    assert.equal(show.board().squares, 0);
    pieces(3);
  }
  console.log(`it pressed start after ${(Math.min(...waits) / SECOND).toFixed(1)} to ${(Math.max(...waits) / SECOND).toFixed(1)} seconds`);
});

test("it goes on when somebody else has played for a while", () => {
  const settled = [];
  for (let seed = 1; seed <= 10; seed++) {
    const show = new Show({ seed });
    let dice = seed;
    for (let turn = 0; turn < 12; turn++) {
      for (let i = 0; i < SECOND; i++) {                         // somebody hits all keys at random, start too
        if (i % 8 === 0) dice = Math.imul(dice, 69069) + 1 | 0;
        show.step(dice >>> 16 & 63);
      }
      // Whatever has become of the game by then, a pause or its end: the player goes on.
      let pieces = 0, before = show.board().squares;
      for (let i = 0; i < 12 * SECOND; i++) {
        show.step();
        const { squares } = show.board();
        pieces += squares !== before && squares > 0;             // 4 more, less 10 for every full row. 0: another game
        before = squares;
      }
      settled.push(pieces);
    }
  }
  console.log(`in the 12 seconds after somebody else has hit the keys ${Math.min(...settled)} to ${Math.max(...settled)} pieces settle`);
  assert.ok(Math.min(...settled) >= 4);
});

test("it finds the way to a shaft beside a tower", () => {
  // A long bar comes, and column 0 waits for it. The player once thought that it could not turn
  // the bar here, because the tower would be in the way a few key presses later. It lost the game.
  const BAR = 0, SHAFT_TOP = 12, TOWER_TOP = 5, TOWER = [4, 5];
  for (let seed = 1; seed <= 20; seed++) {
    const show = new Show({ seed });
    show.until(() => show.get("mode") === PLAYING, 4 * SECOND, "the game");
    for (let i = 0; i < COLS * ROWS; i++) {
      const row = Math.floor(i / COLS), column = i % COLS;
      show.game.set("board", Number(row >= SHAFT_TOP ? column > 0 : row >= TOWER_TOP && TOWER.includes(column)), i);
    }
    show.game.set("kind", BAR);
    show.until(() => show.get("lines") === 4, 12 * SECOND, `seed ${seed}: four lines at once`);
  }
});

test("it finds another place when somebody has moved the piece away from the first one", () => {
  // The right side is a cave with a roof and a wall. The player has begun to move a piece
  // outside, and then it is in the cave. If it did nothing, the piece would fall for 7 seconds.
  const ROOF = 6, WALL = 4, PATIENCE = 4 * SECOND, times = [];
  for (let seed = 1; seed <= 20; seed++) {
    const show = new Show({ seed });
    show.until(() => show.get("mode") === PLAYING, 4 * SECOND, "the game");
    for (let i = 0; i < COLS * ROWS; i++) {
      const row = Math.floor(i / COLS), column = i % COLS;
      show.game.set("board", Number(row === ROOF ? column >= WALL : row > ROOF && column === WALL), i);
    }
    while (!(show.step() & (KEY.left | KEY.right | KEY.turn)));
    for (const [name, value] of Object.entries({ row: ROOF + 1, column: WALL + 2, turns: 0 })) show.game.set(name, value);
    const { squares } = show.board();
    times.push(show.until(() => show.board().squares > squares, PATIENCE, `seed ${seed}: the piece settles in the cave`));
  }
  console.log(`it brings a piece down from an unexpected place in ${(Math.min(...times) / SECOND).toFixed(1)} to ${(Math.max(...times) / SECOND).toFixed(1)} seconds`);
});

test("a program that is not the game is refused", () => {
  const other = compile("var mode\nfun main():\n    while 1:\n        sleep()\n", { name: "other" });
  assert.throws(() => new Autopilot(other), /the demo player needs COLS/);
  const changed = (from, to) => {
    assert.ok(source.includes(from), `the game does not contain "${from}" any more, so this test must change too`);
    return compile(source.replaceAll(from, to), { name: "changed" });
  };
  assert.throws(() => new Autopilot(changed("next_kind", "coming_kind")), /the demo player needs next_kind/);
  assert.throws(() => new Autopilot(changed("const COLS = 10 ", "const COLS = 9 ")), /only play if COLS is 10/);
  assert.throws(() => new Autopilot(image, { habits: { lazy: 1 } }), /no habit called lazy/);
});

// ------------------------------------------------------------ the recorded games

const AGAIN = "Record the games again: node lang/cli.mjs game/blocks.pane && node game/record.mjs";

/** The recording, if it was made with this program. */
function recorded(name, program) {
  const file = new URL(`../runs/${name}.json`, import.meta.url);
  assert.ok(existsSync(file), `tests/runs/${name}.json does not exist. ${AGAIN}`);
  const run = JSON.parse(readFileSync(file, "utf8"));
  assert.equal(run.image_crc32, imageCrc(program), `tests/runs/${name}.json was made with another version of game/blocks.pane. ${AGAIN}`);
  return run;
}

/** Plays a recording and looks at the game after every tick. */
function replay({ cycles, keys }, visit) {
  const game = new Player(image), { machine } = game, changes = [...keys];
  machine.powerUp();
  machine.setReset(1);
  machine.run(2);
  machine.setReset(0);
  for (let cycle = 2 + TICK_CYCLES; cycle < cycles; cycle += TICK_CYCLES) {
    while (changes[0]?.[0] < cycle) {
      const [when, down] = changes.shift();
      machine.run(when - machine.cycle);
      machine.setKeys(down);
    }
    machine.run(cycle - machine.cycle);
    visit(game);
  }
}

test("a recording of another version of the game is noticed", () => {
  const changed = source.replace(/^const FIRST_COLUMN = 3 /m, "const FIRST_COLUMN = 4 ");
  assert.notEqual(changed, source, "the game has no FIRST_COLUMN any more, so this test must change another line of it");
  assert.throws(() => recorded("short", compile(changed, { name: "blocks" })), /another version of game\/blocks\.pane.*node game\/record\.mjs/);
  // Only what the machine sees counts. A comment changes nothing.
  assert.equal(imageCrc(compile(`${source}# the end\n`, { name: "blocks" })), imageCrc(image));
});

const M = 1e6;                                      // cycles
/** What must happen in each recording: from, to. says: a part of the sentence in "about". */
const EXPECTED = {
  short: { cycles: [1.2 * M, 2 * M], modes: "0 1", presses: [7, 7], pieces: [1, 1], lines: [0, 0], level: 1, says: () => "the second piece" },
  long: { cycles: [55 * M, 65 * M], modes: "0 1", presses: [80, 300], pieces: [25, 60], lines: [8, 30], level: 2, says: f => `${f.pieces} pieces settle, ${f.lines} lines are cleared` },
  over: { cycles: [30 * M, 65 * M], modes: "0 1 3 1", presses: [80, 300], pieces: [20, 80], lines: [1, 30], level: 1, says: () => "the game is over" },
  nudge: { cycles: [28 * M, 35 * M], modes: "0 1", presses: [40, 200], pieces: [9, 30], lines: [1, 10], level: 1, says: f => `${f.presses} key presses` },
};
for (const [name, expected] of Object.entries(EXPECTED)) {
  test(`the recorded game ${name} is up to date and is what it should be`, () => {
    const run = recorded(name, image);
    check(new Machine(image), run);

    const modes = [], found = { cycles: run.cycles, presses: pressesIn(run.keys.map(([, down]) => down)).length, pieces: 0, lines: 0 };
    let level = 1, before = { squares: 0, lines: 0 };
    replay(run, game => {
      const mode = game.get("mode"), now = { squares: game.get("board").filter(look => look > 0).length, lines: game.get("lines") };
      if (mode !== modes.at(-1)) modes.push(mode);
      if (now.squares !== before.squares && now.squares > 0) found.pieces++;       // 4 more, less 10 for every full row. 0: another game
      if (now.lines > before.lines) found.lines += now.lines - before.lines;
      level = Math.max(level, game.get("level"));
      before = now;
    });
    console.log(`${name}: ${run.about}
    ${(run.cycles / TICK_CYCLES / SECOND).toFixed(1)} seconds, ${found.presses} key presses, ${found.pieces} pieces, ${found.lines} lines, level ${level}`);
    assert.equal(modes.join(" "), expected.modes);
    assert.equal(level, expected.level);
    for (const [what, value] of Object.entries(found)) {
      const [least, most] = expected[what];
      assert.ok(value >= least && value <= most, `${what}: ${value} is not between ${least} and ${most}`);
    }
    assert.ok(run.about.includes(expected.says(found)), `"about" does not say what happens: ${expected.says(found)}`);
  });
}
