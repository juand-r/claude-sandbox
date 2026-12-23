// Are the captions of the guided dive true? What they say about the chip is counted here, without a
// browser.   node --test web/tests/dive.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { collect } from "../files.mjs";
import { BIT } from "../src/dive.js";
import { boot, which } from "./node.mjs";

const { chip, places } = await boot(), { cells, blocks } = JSON.parse(collect(which)["fets.json"].toString()), captions = readFileSync(new URL("../src/dive.js", import.meta.url), "utf8");
const says = (words) => assert.ok(captions.includes(words), `the dive no longer says "${words}"`);
// A transistor of fets.json is [type, strength, gate, source, drain].
const ends = ([, , , a, b]) => [a, b].toSorted((x, y) => x - y);

test("two memory cells lie under every pixel, side by side", () => {
  says("lies on top of the two memory cells that hold it");
  for (const [x, y] of [[0, 0], [63, 70], [127, 143]]) {
    const [left, right] = [0, 1].map((k) => places.ramBits(0x20000 + 32 * y + (x >> 2), 2 * (x & 3) + k, 1));
    assert.deepEqual([left[0], left[1], right[2], right[3]], places.pixel(x, y));
    assert.equal(left[2], right[0]);
  }
});

test("a memory cell is two pairs that hold each other, and two doors", () => {
  says("lie six transistors. Four lean against each other in pairs and hold the bit, two let it in and out");
  const { pins, fets } = blocks.ram.bit, wordline = 2 + pins.indexOf("wl"), [doors, holders] = [fets.filter((f) => f[2] === wordline), fets.filter((f) => f[2] !== wordline)];
  assert.equal(fets.length, 6);
  assert.equal(doors.length, 2);
  const sides = Map.groupBy(holders, (f) => f[2]), nodes = [...sides.keys()];
  assert.deepEqual([...sides.values()].map((pair) => pair.map((f) => f[0]).toSorted()), [[0, 1], [0, 1]], "not one n and one p transistor on each side");
  for (const [gate, pair] of sides) for (const f of pair) assert.equal(ends(f)[1], nodes.find((n) => n !== gate), "a pair does not drive the other one");
});

test("the program memory has a transistor for a one and none for a zero", () => {
  says("A transistor is a one, a gap is a zero");
  assert.equal(blocks.rom.bit.fets.length, 1);
  assert.deepEqual(chip.macroKinds.rom.arrays.filter((a) => a.when === "bit").map((a) => [a.nx, a.ny]), [[32, 256]]);
});

test("there are fifteen registers of 32 bits, and the numbers of gates are right", () => {
  says("Fifteen numbers of 32 bits"); says("two XOR gates and three NAND gates"); says("One gate, four transistors");
  assert.deepEqual(places.registers.flatMap((r, i) => (r ? [[i, r.length]] : [])), Array.from({ length: 15 }, (_, i) => [i + 1, 32]));
  const { cells: all } = chip, types = [];
  for (let i = 0; i < all.count; i++) if (all.unit[i] === "adder" && all.bit[i] === BIT) types.push(all.types[all.type[i]]);
  assert.deepEqual(types.toSorted(), ["NAND2", "NAND2", "NAND2", "XOR2", "XOR2"]);
  assert.equal(cells.NAND2.fets.length, 4);
});
