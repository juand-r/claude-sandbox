// A test of the tests: makes one small change at a time in a copy of the compiler and
// runs the tests on the copy. They should notice every change that matters. Those they
// miss are printed, to be judged one by one: some changes do no harm, for example in the
// numbers that only decide which of two good registers is taken.
//
//   nice -n 10 node tests/lang/mutation.mjs 150        150 changes chosen at random, about 20 minutes
//   nice -n 10 node tests/lang/mutation.mjs 150 7      150 others (7 is the seed, else 1)
//   nice -n 10 node tests/lang/mutation.mjs --only 17 203      these, by the numbers it prints
//
// All in a temporary folder. The project is not touched.

import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const FILES = ["syntax", "check", "generate", "registers", "frames", "pane", "runtime", "target"];
// Fast ones first. The slowest part of errors.test.mjs is left out by its name.
const CHECKS = {
  code: "tests/lang/code.test.mjs",
  debug: "tests/lang/debug.test.mjs",
  running: "tests/lang/running.test.mjs",
  errors: "--test-name-pattern=mistakes --test-name-pattern=limit --test-name-pattern=long tests/lang/errors.test.mjs",
  random: "tests/lang/random.mjs 0 60 --trace",
  wild: "tests/lang/random.mjs 0 60 --trace --wild",
  assembler: "--test-name-pattern=every --test-name-pattern=refused tests/lang/assembler.test.mjs",
  operators: "tests/lang/operators.test.mjs",
  large: "tests/lang/random.mjs 0 8 --trace --large",
  "more random": "tests/lang/random.mjs 100 200 --trace",
};
// Seconds of processor time for each, several times what it needs. Some changes lead to an endless loop.
const TIME_LIMIT = 30;

const pairs = (...list) => Object.fromEntries(list.flatMap(([a, b]) => [[a, b], [b, a]]));
const SWAPS = {
  "%": "*", "~": "", "^": "|",
  ...pairs(["+", "-"], ["&", "|"], ["<<", ">>>"], ["===", "!=="], ["<", "<="], [">", ">="], ["&&", "||"], ["true", "false"],
    ["rs1", "rs2"], ["push", "unshift"], ["some", "every"], ["min", "max"]),
  ">>": ">>>",
  ...pairs(['"srai"', '"srli"'], ['"blt"', '"bltu"'], ['"bge"', '"bgeu"'], ['"beq"', '"bne"'], ['"add"', '"sub"'], ['"slt"', '"sltu"'],
    ['"slti"', '"sltiu"'], ['"xori"', '"ori"'], ['"value"', '"address"'], ['"jump"', '"loop"']),
  '"slli"': '"srli"', '"test"': '"value"', '"frame"': '"value"',
};
// Comments and most texts are skipped, everything else that can be changed is found.
const TOKEN = /\/\/.*|\/\*[^]*?\*\/|"[^"\n]*"|`[^`]*`|=>|\+\+|--|[-+&|^]=|0x[0-9A-F]+|\b\d+\b|\b\w+\b|===|!==|>>>|<<|>>|<=|>=|&&|\|\||[-+&|^%~<>]/g;

const project = fileURLToPath(new URL("../../", import.meta.url));
const folder = mkdtempSync(join(tmpdir(), "pane-mutation-"));
process.on("exit", () => rmSync(folder, { recursive: true }));
for (const name of ["emu", "lang", "tests/lang"]) cpSync(project + name, join(folder, name), { recursive: true });

const sources = Object.fromEntries(FILES.map(file => [file, readFileSync(`${project}lang/${file}.mjs`, "utf8")]));
const changes = FILES.flatMap(file => [...sources[file].matchAll(TOKEN)].flatMap(({ 0: token, index }) => {
  const isNumber = /^(\d+|0x[0-9A-F]+)$/.test(token);
  const change = isNumber ? String(Number(token) + 1) : Object.hasOwn(SWAPS, token) ? SWAPS[token] : undefined;
  return change === undefined ? [] : [{ file, index, token, change }];
}));

function chosen(args) {
  if (args[0] === "--only") return args.slice(1).map(Number);
  const [count, seed = 1] = args.map(Number);
  if (!Number.isInteger(count)) throw new Error("how many changes?");
  let state = seed;
  const left = changes.map((_, i) => i);
  return Array.from({ length: Math.min(count, left.length) }, () => {
    state = Math.imul(state, 48271) + 11 >>> 0;
    return left.splice(state % left.length, 1)[0];
  });
}

/** The name of the first check that fails, or undefined. */
const run = () => Object.keys(CHECKS).find(name =>
  spawnSync("bash", ["-c", `ulimit -t ${TIME_LIMIT} && exec node ${CHECKS[name]}`], { cwd: folder }).status !== 0);

const numbers = chosen(process.argv.slice(2));
if (run() !== undefined) throw new Error(`${run()} fails without any change`);
const caught = {};
let missed = 0;
for (const i of numbers) {
  const { file, index, token, change } = changes[i], source = sources[file], path = join(folder, `lang/${file}.mjs`);
  writeFileSync(path, source.slice(0, index) + change + source.slice(index + token.length));
  const by = run();
  writeFileSync(path, source);
  if (by === undefined) {
    missed++;
    const line = source.slice(0, index).split("\n").length;
    console.log(`${i}, ${file}.mjs, line ${line}: ${token} to ${change || "nothing"} in  ${source.split("\n")[line - 1].trim()}`);
  } else {
    caught[by] = (caught[by] ?? 0) + 1;
  }
}
console.log(`${numbers.length} of ${changes.length} possible changes, ${missed} missed, caught by the first check that failed: ${JSON.stringify(caught)}`);
