// The example programs do what their first lines promise, and the code in
// docs/LANGUAGE.md works. What is expected here is worked out without the compiler.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { boot, compareRuns, readGlobal } from "./compare.mjs";

const FOLDER = new URL("../../lang/examples/", import.meta.url);
const read = name => readFileSync(new URL(`${name}.pane`, FOLDER), "utf8");
const TICK = 16384, WIDTH = 128, HEIGHT = 144;
const [DARK, TEAL, , WHITE] = [0, 1, 2, 3];

/** Runs an example up to the point where it has slept for so many ticks and sleeps
 *  again, or until it ends. onTick is called at every sleep before that. */
function play(name, ticks, { keys = () => 0, onTick = () => {} } = {}) {
  const image = compile(read(name), { name }), machine = boot(image, keys(0));
  const show = {
    machine,
    pixel: (x, y) => machine.ram16[y * 16 + (x >> 3)] >> 2 * (x & 7) & 3,
    get: variable => {
      const global = image.debug.globals.find(g => g.name === variable), values = readGlobal(machine, global);
      return global.array ? values : values[0];
    },
  };
  const isAsleep = () => image.asm[machine.pc >> 2] === "wfi";
  const untilAsleep = () => { while (!isAsleep() && !machine.halted) machine.step(); };
  untilAsleep();
  for (let tick = 0; tick < ticks && !machine.halted; tick++) {
    onTick(show, tick);
    machine.setKeys(keys(tick + 1));
    while (isAsleep()) machine.step();
    untilAsleep();
  }
  assert.equal(machine.fault, 0);
  return show;
}

test("all examples are short, and run like in the interpreter", () => {
  const names = readdirSync(FOLDER).map(file => file.replace(".pane", ""));
  assert.ok(names.length >= 5);
  for (const name of names) {
    const source = read(name);
    assert.ok(source.split("\n").length <= 60, `${name} is too long`);
    for (const checked of [false, true]) {
      const { difference } = compareRuns(source, { trace: true, checked, ticks: 12, maxSteps: 1e6, keys: tick => tick * 5 & 63 });
      assert.equal(difference, null, name);
    }
  }
});

test("ball: a white ball and nothing else, one step on in every tick, a click at the edges", () => {
  const shape = [0b00111100, 0b01111110, 0b11111111, 0b11111111, 0b11111111, 0b11111111, 0b01111110, 0b00111100];
  let last = null, bounces = 0;
  play("ball", 400, {
    onTick: ({ pixel, get, machine }) => {
      const [x, y] = [get("ball_x"), get("ball_y")];
      for (let py = 0; py < HEIGHT; py++) {
        for (let px = 0; px < WIDTH; px++) {
          const isBall = px >= x && px < x + 8 && py >= y && py < y + 8 && shape[py - y] >> (px - x) & 1;
          assert.equal(pixel(px, py), isBall ? WHITE : DARK, `pixel ${px}, ${py}`);
        }
      }
      if (last) assert.deepEqual([Math.abs(x - last.x), Math.abs(y - last.y)], [1, 2]);
      const isAtEdge = x === 0 || x === WIDTH - 8 || y === 0 || y === HEIGHT - 8;
      assert.equal(machine.toneP > 0, isAtEdge);
      if (isAtEdge) bounces++;
      last = { x, y };
    },
  });
  assert.ok(bounces >= 8);
});

test("life: twenty rounds like in another implementation of the game", () => {
  const wide = 32, cells = 32 * 36, steps = [-33, -32, -31, -1, 1, 31, 32, 33];
  const picture = pixel => Array.from({ length: cells }, (_, i) => pixel(i % wide * 4, Math.floor(i / wide) * 4) === TEAL);
  let world = null, rounds = 0, last = -1;
  const next = now => now.map((alive, i) => {
    const count = steps.filter(step => now[(i + step + cells) % cells]).length;
    return count === 3 || (alive && count === 2);
  });
  play("life", 60, {
    onTick: ({ pixel }) => {
      const seen = picture(pixel);
      if (world) assert.deepEqual(seen, next(world), `round ${rounds}`);
      world = seen;
      last = seen.filter(Boolean).length;
      rounds++;
    },
  });
  assert.ok(rounds >= 20 && last > 50, "something is still alive");
});

test("primes: a pixel is lit exactly if its number is a prime", () => {
  const { pixel, machine } = play("primes", 1000);
  assert.equal(machine.halted, 1);
  const isPrime = n => {
    if (n < 2) return false;
    for (let d = 2; d * d <= n; d++) if (n % d === 0) return false;
    return true;
  };
  for (let n = 0; n < WIDTH * HEIGHT; n++) assert.equal(pixel(n % WIDTH, Math.floor(n / WIDTH)), isPrime(n) ? TEAL : DARK, `number ${n}`);
});

test("sort: the same bars in the right order, and the picture shows them", () => {
  let before = null;
  const { pixel, get, machine } = play("sort", 5000, { onTick: ({ get: value }, tick) => { if (tick === 0) before = value("length"); } });
  assert.equal(machine.halted, 1);
  const after = get("length");
  assert.notDeepEqual(before, after);
  assert.deepEqual(after, before.toSorted((a, b) => a - b));
  after.forEach((length, bar) => {
    for (let y = 0; y < HEIGHT; y++) assert.equal(pixel(bar * 8 + 4, y), y >= HEIGHT - length ? TEAL : DARK);
  });
});

test("hanoi: 31 moves by the rules bring the tower to the right peg", () => {
  const pegs = get => [0, 1, 2].map(peg => get("disc").slice(6 * peg, 6 * peg + 6).filter(size => size > 0));
  const positions = [];
  const { machine, get } = play("hanoi", 5000, {
    onTick: show => {
      const now = pegs(show.get);
      for (const peg of now) assert.deepEqual(peg, peg.toSorted((a, b) => b - a), "a larger disc lies on a smaller one");
      if (JSON.stringify(now) !== JSON.stringify(positions.at(-1))) positions.push(now);
    },
  });
  assert.equal(machine.halted, 1);
  assert.equal(positions.length, 31);
  assert.deepEqual(pegs(get), [[], [], [5, 4, 3, 2, 1]]);
});

test("pen: the keys move the pen, change the colour and wipe the screen", () => {
  const [RIGHT, DOWN, DROP, START] = [2, 4, 16, 32];
  const keys = tick => tick < 1 ? 0 : tick <= 10 ? RIGHT : tick === 11 ? DROP : tick <= 16 ? DOWN : 0;
  const { pixel } = play("pen", 17, { keys });
  const lit = [];
  for (let y = 0; y < HEIGHT; y++) for (let x = 0; x < WIDTH; x++) if (pixel(x, y)) lit.push([x, y, pixel(x, y)]);
  assert.deepEqual(lit, [
    ...Array.from({ length: 10 }, (_, i) => [64 + i, 72, TEAL]), [74, 72, 2],
    ...Array.from({ length: 5 }, (_, i) => [74, 73 + i, 2]),
  ]);
  const wiped = play("pen", 18, { keys: tick => tick === 17 ? START : keys(tick) });
  assert.equal(wiped.machine.ram16.subarray(0, 2304).filter(n => n > 0).length, 1, "only the pen itself is left");
});

test("tune: the notes of the song, in tune, for the right time", () => {
  const CLOCK = 1048576;                                     // cycles per second, docs/ARCHITECTURE.md, section 2
  const halfWave = steps => Math.round(CLOCK / (2 * 440 * 2 ** (steps / 12))) - 1;         // steps from the a with 440 Hz
  const [g, c, d, e, f, G, a] = [-14, -9, -7, -5, -4, -2, 0].map(halfWave);
  const song = [c, d, e, c, c, d, e, c, e, f, G, e, f, G, G, a, G, f, e, c, G, a, G, f, e, c, c, g, c, c, g, c];
  const quarters = [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 8, 4, 4, 8, 2, 2, 2, 2, 4, 4, 2, 2, 2, 2, 4, 4, 4, 4, 8, 4, 4, 8];
  const heard = [];
  play("tune", 5000, {
    onTick: ({ machine }) => {
      if (heard.at(-1)?.tone === machine.toneP) heard.at(-1).ticks++;
      else heard.push({ tone: machine.toneP, ticks: 1 });
    },
  });
  const notes = heard.filter(({ tone }) => tone > 0);
  assert.deepEqual(notes.map(({ tone }) => tone), song);
  assert.deepEqual(notes.map(({ ticks }) => ticks + 2), quarters.map(n => n * 6));       // two silent ticks after every note
});

test("the code in LANGUAGE.md compiles and runs like in the interpreter", () => {
  const manual = readFileSync(new URL("../../docs/LANGUAGE.md", import.meta.url), "utf8");
  const blocks = [...manual.matchAll(/(?:^ {4}.*\n(?:\n(?= {4}))?)+/gm)].map(([block]) => block.replace(/^ {4}/gm, ""));
  const [program, declarations, functions, statements, ...others] = blocks;
  assert.deepEqual(others, []);
  const complete = `${declarations}var n\nfun draw(x, y):\n    screen[y] = x\n${functions}fun main():\n    y = 7\n${statements.replace(/^(?=.)/gm, "    ")}`;
  for (const source of [program, complete]) {
    for (const checked of [false, true]) {
      const { difference, why } = compareRuns(source, { trace: true, checked, ticks: 200, maxSteps: 1e6 });
      assert.equal(difference, null);
      assert.equal(why, source === program ? "ticks" : "main");
    }
  }
});
