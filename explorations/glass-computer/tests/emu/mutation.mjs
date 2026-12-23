// A test of the tests: makes one small change at a time in a copy of
// emu/machine.mjs and runs the tests on the copy. The tests should notice every
// change. Those they miss are printed, to be judged one by one: some changes
// make no difference to what the machine does.
//
//   nice -n 10 node tests/emu/mutation.mjs             all changes, 10 to 15 minutes
//   nice -n 10 node tests/emu/mutation.mjs 17 203      only these, by the numbers it prints
//
// All in a temporary folder. The project is not touched. The tests must have run
// before, because the official RISC-V tests are copied from build/.

import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

// The fastest first.
const TESTS = ["machine", "cycles", "trace", "riscv-tests", "runs", "qemu", "encodings"];
const FEWER_PROGRAMS = "80";
// Seconds of processor time for each test, several times what it needs. Some changes lead to an endless loop.
const TIME_LIMIT = 8;

const SWAPS = {
  "+": "-", "-": "+", "&": "|", "|": "&", "^": "|", "<<": ">>", ">>": ">>>", ">>>": ">>", "%": "+", "~": "",
  "===": "!==", "!==": "===", "<": "<=", "<=": "<", ">": ">=", ">=": ">", "&&": "||", "||": "&&",
  "rs1": "rs2", "rs2": "rs1", "toneP": "toneC", "toneC": "toneP", "k1": "k2", "k2": "k1", "halted": "fault", "fault": "halted",
};
// Comments and texts are skipped, everything else that can be changed is found.
const TOKEN = /\/\/.*|\/\*[^]*?\*\/|"[^"]*"|`[^`]*`|=>|\+\+|[-+&|^]=|0x[0-9A-F]+|\b\d+\b|\b\w+\b|===|!==|>>>|<<|>>|<=|>=|&&|\|\||[-+&|^%~<>]/g;

const wanted = new Set(process.argv.slice(2).map(Number));
const project = fileURLToPath(new URL("../../", import.meta.url));
const folder = mkdtempSync(join(tmpdir(), "glass-mutation-"));
process.on("exit", () => rmSync(folder, { recursive: true }));
for (const name of ["emu", "tests/emu", "build/riscv-tests"]) cpSync(project + name, join(folder, name), { recursive: true });

const source = readFileSync(`${project}emu/machine.mjs`, "utf8");
const changes = [];
for (const { 0: token, index } of source.matchAll(TOKEN)) {
  const change = /^\d|^0x/.test(token) ? (token.startsWith("0x") ? `0x${(Number(token) + 1).toString(16)}` : `${Number(token) + 1}`)
    : Object.hasOwn(SWAPS, token) ? SWAPS[token] : undefined;
  if (change !== undefined) changes.push({ index, token, change });
}

const run = () => TESTS.find(name => {
  const file = join(folder, `tests/emu/${name}.test.mjs`);
  const { status } = spawnSync("bash", ["-c", `ulimit -t ${TIME_LIMIT} && exec node "$0"`, file], { env: { ...process.env, GLASS_PROGRAMS: FEWER_PROGRAMS } });
  return status !== 0;
});
if (run() !== undefined) throw new Error("the tests fail without any change");

const caught = Object.fromEntries(TESTS.map(name => [name, 0]));
const missed = [];
changes.forEach(({ index, token, change }, i) => {
  if (wanted.size > 0 && !wanted.has(i)) return;
  writeFileSync(join(folder, "emu/machine.mjs"), source.slice(0, index) + change + source.slice(index + token.length));
  const by = run();
  if (by !== undefined) {
    caught[by]++;
    return;
  }
  const line = source.slice(0, index).split("\n").length;
  missed.push(`${i}, line ${line}: "${token}" to "${change}" in  ${source.split("\n")[line - 1].trim()}`);
  console.log(missed.at(-1));
});
const total = missed.length + Object.values(caught).reduce((a, b) => a + b);
console.log(`${total} changes, ${missed.length} missed, caught by the first test that failed: ${JSON.stringify(caught)}`);
