// Another program in the transistor netlist: refit() must give what tsim/flatten.py gives for that
// program, transistor for transistor and with the same capacitances.
//
//     node --test web/tests/refit.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { compile } from "../../lang/pane.mjs";
import { open, refit } from "../src/refit.js";

const ROOT = join(import.meta.dirname, "..", "..");
const folder = mkdtempSync(join(tmpdir(), "glass-refit-"));
process.on("exit", () => rmSync(folder, { recursive: true }));

const FLATTEN = `
import json, sys
sys.path[:0] = ["tsim", "hw"]
from flatten import flatten, write
netlist = json.load(open("build/netlist.json"))
for name in sys.argv[2:]:
    image = json.load(open(f"{sys.argv[1]}/{name}.json"))
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    write(f"{sys.argv[1]}/{name}.tnet", names, arrays)
`;

const FROM = "blocks", TO = "life", IMAGES = { [FROM]: "game/blocks.pane", [TO]: "lang/examples/life.pane" };
for (const [name, source] of Object.entries(IMAGES)) {
  IMAGES[name] = compile(readFileSync(join(ROOT, source), "utf8"), { name });
  writeFileSync(join(folder, `${name}.json`), JSON.stringify(IMAGES[name]));
}
const done = spawnSync(".venv/bin/python", ["-c", FLATTEN, folder, FROM, TO], { cwd: ROOT, encoding: "utf8" });
assert.equal(done.status, 0, done.stderr);
const file = (name) => new Uint8Array(readFileSync(join(folder, `${name}.tnet`))), namesIn = (name) => JSON.parse(readFileSync(join(folder, `${name}.tnet.json`))).nets;
const names = namesIn(FROM);

const number = new Map(names.map((name, i) => [name, i])), ROWS = 256, BITS = 32, ROMS = 16, SUPPLIES = 2;
const banksWith = ({ rom, tables }) => Array.from({ length: 18 }, (_, b) => {
  const [name, memory, first] = b < ROMS ? [`rom${b}`, rom, b * ROWS] : [`tab${b - ROMS}`, tables, (b - ROMS) * ROWS];
  return { rows: Array.from({ length: ROWS }, (_, r) => number.get(`${name}.r[${r}]`)), columns: Array.from({ length: BITS }, (_, k) => number.get(`${name}.bl[${k}]`)),
    words: Array.from({ length: ROWS }, (_, r) => memory[first + r] ?? 0) };
});

/** Every transistor as text, sorted. Source and drain may change places. The two files number their nets differently. */
const listed = ({ count, type, strength, gate, source, drain, width, length }, names) => Array.from({ length: count }, (_, i) =>
  [type[i], strength[i], names[gate[i]], ...[names[source[i]], names[drain[i]]].sort(), width[i], length[i]].join(" ")).sort();
const differ = (a, b) => a.findIndex((line, i) => line !== b[i]);

test("the same transistors and the same capacitances as made from the other program", () => {
  const made = open(refit(file(FROM), banksWith(IMAGES[TO]))), wanted = open(file(TO)), wantedNames = namesIn(TO);
  assert.equal(made.nets, wanted.nets);
  assert.equal(made.count, wanted.count);
  assert.notEqual(made.count, open(file(FROM)).count, "the two programs should have different numbers of ones");
  const a = listed(made, names), b = listed(wanted, wantedNames), at = differ(a, b);
  assert.equal(at, -1, `made ${a[at]}, wanted ${b[at]}`);
  const wantedCap = new Map(wantedNames.map((name, n) => [name, wanted.cap[n]]));
  names.forEach((name, n) => {
    if (n < SUPPLIES) return;                        // every transistor also makes ground heavier, but its voltage never changes
    const off = Math.abs(made.cap[n] - wantedCap.get(name));
    assert.ok(off < 0.001, `the capacitance of ${name} is off by ${off} fF`);
  });
});

test("the same program changes nothing", () => {
  const made = open(refit(file(FROM), banksWith(IMAGES[FROM]))), before = open(file(FROM));
  assert.equal(differ(listed(made, names), listed(before, names)), -1);
  assert.ok(made.cap.every((c, n) => Math.abs(c - before.cap[n]) < 0.001));
});
