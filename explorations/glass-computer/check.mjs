// Runs the checks and writes their numbers into results/checks.json, from where the page and
// the report take them.
//
//   node check.mjs              all checks, a few at a time
//   node check.mjs ID [ID ...]  only these. The entries of the others stay as they are
//   node check.mjs --list       names and commands
//
// Everything a check prints goes to build/checks/ID.log. The numbers are read from there. If a
// check fails, or does not print its number, its entry is taken out, and the exit code is 1.
import { spawn } from "node:child_process";
import { createWriteStream, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const ROOT = new URL(".", import.meta.url).pathname, LOGS = `${ROOT}build/checks`, FILE = `${ROOT}results/checks.json`;
const AT_ONCE = Number(process.env.GLASS_AT_ONCE ?? 3);
const python = ".venv/bin/python";

// `amount` is a pattern for the number in the output. If it is there several times, the numbers are
// added up. Every command ends with an exit code other than 0 if it finds a difference.
const CHECKS = [
  { id: "gates-instructions", title: "Gates against instructions", unit: "clock cycles",
    text: "The simulated gates and the independent instruction simulator hold the same bits after every clock cycle, in random programs.",
    command: "node tests/hw/lockstep.mjs 1 400 8 1500", amount: / cases, (\d+) cycles, all state equal/g },
  { id: "gates-game", title: "Gates play the recorded games", unit: "clock cycles",
    text: "The recorded games and all test programs, on the simulated gates and on the instruction simulator, end every stretch in the same state.",
    command: "node --test --test-reporter=tap tests/hw/images.test.mjs", amount: /# pass (\d+)/g },
  { id: "riscv-tests", title: "Official RISC-V tests", unit: "test programs",
    text: "The official test programs of RISC-V pass on the instruction simulator, and they pass on the gates.",
    command: "node --test --test-reporter=tap tests/emu/riscv-tests.test.mjs", amount: /# pass (\d+)/g },
  { id: "qemu", title: "Instructions against QEMU", unit: "instructions",
    text: "The instruction simulator does the same as QEMU, a widely used emulator, on random programs.",
    command: "node --test --test-reporter=tap tests/emu/qemu.test.mjs", amount: / programs, (\d+) instructions/g },
  { id: "proof", title: "Proof of the circuit", unit: "statements",
    text: "For every possible state and input, the circuit goes to the state that the instruction manual demands. This is a mathematical proof by a solver, not a test of examples.",
    command: `${python} formal/prove.py`, amount: /TODO (\d+)/g },
];

/** The number that a check has printed. */
function amountIn(log, pattern) {
  const found = [...log.matchAll(pattern)].map((m) => Number(m[1].replaceAll(",", "")));
  if (found.length === 0) throw new Error(`nothing in the output looks like ${pattern}`);
  return found.reduce((a, b) => a + b, 0);
}

function run(check) {
  const begin = Date.now(), log = createWriteStream(`${LOGS}/${check.id}.log`);
  return new Promise((resolve) => {
    const child = spawn("sh", ["-c", check.command], { cwd: ROOT });
    child.stdout.pipe(log, { end: false });
    child.stderr.pipe(log, { end: false });
    child.on("close", (code) => log.end(() => resolve({ code, seconds: Math.round((Date.now() - begin) / 1000) })));
  });
}

const wanted = process.argv.slice(2);
if (wanted[0] === "--list") {
  for (const { id, command } of CHECKS) console.log(`${id.padEnd(20)} ${command}`);
  process.exit(0);
}
for (const id of wanted) if (!CHECKS.some((c) => c.id === id)) throw new Error(`there is no check ${id}`);

mkdirSync(LOGS, { recursive: true });
const before = existsSync(FILE) ? JSON.parse(readFileSync(FILE, "utf8")).checks : [];
const entries = new Map(before.filter((e) => CHECKS.some((c) => c.id === e.id)).map((e) => [e.id, e]));
const queue = CHECKS.filter((c) => wanted.length === 0 || wanted.includes(c.id));
let failed = 0;

async function worker() {
  for (let check; (check = queue.shift()); ) {
    const { code, seconds } = await run(check), log = readFileSync(`${LOGS}/${check.id}.log`, "utf8");
    entries.delete(check.id);
    try {
      if (code !== 0) throw new Error(`exit code ${code}`);
      const { id, title, text, unit, command } = check, amount = amountIn(log, check.amount);
      entries.set(id, { id, title, text, amount, unit, differences: 0, command, seconds, date: new Date().toISOString().slice(0, 10) });
      console.log(`${id}: ${amount.toLocaleString("en-US")} ${unit}, ${seconds} s`);
    } catch (error) {
      failed++;
      console.log(`${check.id}: FAILED after ${seconds} s, ${error.message}. See build/checks/${check.id}.log`);
    }
  }
}
await Promise.all(Array.from({ length: AT_ONCE }, worker));

const checks = CHECKS.filter((c) => entries.has(c.id)).map((c) => entries.get(c.id));
writeFileSync(FILE, `${JSON.stringify({ date: new Date().toISOString().slice(0, 10), final: checks.length === CHECKS.length, checks }, null, 1)}\n`);
process.exit(failed ? 1 : 0);
