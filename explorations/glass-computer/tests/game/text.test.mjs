// The source of the game is printed on the chip and read on the page, and other programs look
// into its variables. Does it keep to what they expect?
//
//   node --test tests/game/text.test.mjs

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { COLS, KINDS, ROWS, squaresOf } from "./model.mjs";
import { compileGame, GAME } from "./play.mjs";

const CODE = 60, WITH_COMMENT = 90;                // characters in a line
const MOST_INSTRUCTIONS = 1300;                    // the program shall stay small
const lines = readFileSync(GAME, "utf8").split("\n"), image = compileGame(), { debug } = image;

test("every line is short, and in plain characters", () => {
  const wrong = lines.flatMap((line, i) => {
    const code = line.replace(/\s*#.*/, "");
    return code.length > CODE || line.length > WITH_COMMENT || /[^ -~]/.test(line) || line !== line.trimEnd() ? [`${i + 1}: ${line}`] : [];
  });
  assert.deepEqual(wrong, []);
});

test("every constant, variable, table and function has a comment", () => {
  const names = [debug.constants, debug.globals, debug.tables, debug.functions].flat();
  assert.ok(names.length > 150, `only ${names.length} names were found`);
  assert.deepEqual(names.filter(({ doc }) => !doc).map(({ name }) => name), []);
});

test("no name is there without being used", () => {
  const code = lines.map(line => line.replace(/#.*/, "")).join("\n");
  const names = [debug.constants, debug.globals, debug.tables, debug.functions].flat().filter(({ line }) => line > 0).map(({ name }) => name);
  assert.deepEqual(names.filter(name => name !== "main" && code.match(new RegExp(`\\b${name}\\b`, "g")).length < 2), []);
});

test("the names that others read are there and mean what game/README.md says", t => {
  const constant = name => debug.constants.find(c => c.name === name)?.value;
  assert.deepEqual([constant("COLS"), constant("ROWS")], [COLS, ROWS]);
  assert.deepEqual(["TITLE", "PLAYING", "PAUSED", "ENDED"].map(constant), [0, 1, 2, 3]);
  for (const name of ["mode", "flash", "kind", "turns", "column", "row", "next_kind", "score", "lines", "level", "best"]) {
    assert.equal(debug.globals.find(g => g.name === name)?.count, 1, name);
  }
  const board = debug.globals.find(g => g.name === "board"), shapes = debug.tables.find(({ name }) => name === "shapes");
  assert.deepEqual([board.elem, board.count, shapes.elem, shapes.count], [1, COLS * ROWS, 2, 4 * KINDS]);
  // The shapes are pictures of the pieces that are really turned to the right.
  const halves = new Uint16Array(new Uint32Array(image.tables).buffer), first = (shapes.addr - 0x10000) / 2;
  for (let kind = 0; kind < KINDS; kind++) {
    for (let turns = 0; turns < 4; turns++) {
      const bits = squaresOf(kind, turns).reduce((sum, [x, y]) => sum | 1 << 4 * y + x, 0);
      assert.equal(halves[first + 4 * kind + turns], bits, `shapes[${4 * kind + turns}]`);
    }
  }
  t.diagnostic(`${image.rom.length} instructions, ${image.tables.length * 4} bytes of tables, ${debug.memory.variables} bytes of variables, at most ${debug.memory.stack} bytes of stack`);
  assert.ok(image.rom.length <= MOST_INSTRUCTIONS);
});
