// A test of the tests: makes one small change at a time in a copy of the game and runs the
// tests on the copy. They should notice every change that matters. Those they miss have to be
// judged one by one: some changes do no harm.
//
//   nice -n 10 node tests/game/mutation.mjs 10         10 changes chosen at random, about a minute
//   nice -n 10 node tests/game/mutation.mjs 10 7       10 others (7 is the seed, else 1)
//   nice -n 10 node tests/game/mutation.mjs --only 17 203      these, by the numbers it prints
//
// The pictures of letters, squares and the heap on the title are left alone: whether they are
// right has to be seen. All in a temporary folder. The project is not touched.

import { spawn } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "../../lang/pane.mjs";
import { PaneError } from "../../lang/syntax.mjs";
import { Dice } from "./random.mjs";

const CHECKS = ["--test-name-pattern=names tests/game/text.test.mjs", "--test-name-pattern=random.keys, tests/game/limits.test.mjs", "tests/game/rules.test.mjs"];
const PICTURES = ["looks", "letters", "small", "heap"];

const pairs = (...list) => Object.fromEntries(list.flatMap(([a, b]) => [[a, b], [b, a]]));
const SWAPS = {
  "*": "+", "%": "/", ">>>": "<<", "not ": "", "elif": "if",
  ...pairs(["+", "-"], ["+=", "-="], ["&", "|"], ["<<", ">>"], ["==", "!="], ["<", "<="], [">", ">="], ["and", "or"],
    ["LEFT_KEY", "RIGHT_KEY"], ["TURN_KEY", "DROP_KEY"], ["column", "row"], ["x", "y"], ["kind", "next_kind"], ["keys", "pressed"],
    ["EMPTY", "SHINE"], ["TEAL", "AMBER"], ["score", "best"], ["lines", "level"]),
};
const TOKEN = /#.*|0[xb][0-9A-Fa-f_]+|\b\d+\b|not |[A-Za-z_]\w*|>>>|<<|>>|[-+<>=!]=|[-+*/%&|<>]/g;
const STATEMENT = /^ +(?!if |elif |else:|for |while |return)\S.*$/;           // an assignment or a call

const project = fileURLToPath(new URL("../../", import.meta.url));
const source = readFileSync(`${project}game/blocks.pane`, "utf8"), lines = source.split("\n");
const changes = [];
let table = null;
lines.forEach((line, at) => {
  table = /^table (\w+)/.exec(line)?.[1] ?? (/^ +.*$/.test(line) && table ? table : null);
  if (PICTURES.includes(table) || /^fun|^#/.test(line)) return;
  for (const { 0: token, index } of line.matchAll(TOKEN)) {
    const change = /^\d/.test(token) ? String(Number(token.replaceAll("_", "")) + 1) : Object.hasOwn(SWAPS, token) ? SWAPS[token] : undefined;
    if (change !== undefined) changes.push({ at, what: `${token.trim()} to ${change || "nothing"}`, text: line.slice(0, index) + change + line.slice(index + token.length) });
  }
  if (table === null && STATEMENT.test(line)) changes.push({ at, what: "left out", text: "" });
});

function chosen(args) {
  if (args[0] === "--only") return args.slice(1).map(Number);
  const [count, seed = 1] = args.map(Number);
  if (!Number.isInteger(count)) throw new Error("how many changes?");
  const dice = new Dice(seed), left = changes.map((_, i) => i);
  return Array.from({ length: Math.min(count, left.length) }, () => left.splice(dice.below(left.length), 1)[0]);
}

const folder = mkdtempSync(join(tmpdir(), "game-mutation-"));
process.on("exit", () => rmSync(folder, { recursive: true }));
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => process.exit(1));
for (const name of ["emu", "lang", "game", "tests/game"]) cpSync(project + name, join(folder, name), { recursive: true });

/** The name of the first test that fails, or null. The rest of the tests is not waited for. */
async function firstFailure() {
  for (const check of CHECKS) {
    const child = spawn(process.execPath, ["--test", "--test-reporter=tap", ...check.split(" ")], { cwd: folder });
    let text = "", failed = null;
    child.stdout.on("data", data => {
      text += data;
      failed ??= /^ *not ok \d+ - (.*)$/m.exec(text)?.[1] ?? null;
      if (failed) child.kill();
    });
    const code = await new Promise(done => child.on("close", done));
    if (failed) return failed;
    if (code !== 0) throw new Error(`the tests could not be run:\n${text}`);
  }
  return null;
}

const failure = await firstFailure();
if (failure) throw new Error(`"${failure}" fails without any change`);
const caught = {};
let refused = 0, missed = 0;
for (const i of chosen(process.argv.slice(2))) {
  const { at, what, text } = changes[i], changed = lines.with(at, text).join("\n");
  try {
    compile(changed, { name: "changed" });
  } catch (error) {
    if (!(error instanceof PaneError)) throw error;
    refused += 1;                                  // not a program any more, so it says nothing about the tests
    console.log(`refused by the compiler: ${i}, line ${at + 1}, ${what}`);
    continue;
  }
  writeFileSync(join(folder, "game/blocks.pane"), changed);
  const by = await firstFailure();
  if (by) caught[by] = (caught[by] ?? 0) + 1;
  else missed += 1;
  console.log(`${by ? "noticed" : "MISSED"}: ${i}, line ${at + 1}, ${what}:  ${lines[at].trim()}`);
}
const sum = Object.values(caught).reduce((a, b) => a + b, 0);
console.log(`${changes.length} possible changes. Of those that were tried, ${refused} were not accepted by the compiler, ${sum} were noticed, ${missed} missed`);
for (const [name, count] of Object.entries(caught).sort(([, a], [, b]) => b - a)) console.log(`  ${count} by "${name}"`);
