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
// added up. `count` is a pattern for lines to be counted. Every command ends with an exit code other than 0 if it finds a difference. Checks with the
// same command share one run.
const CHIP = `${python} layout/chip.py check build/blocks.json`;
const CHECKS = [
  { id: "proof", title: "Proof of the circuit", unit: "claims",
    text: "For every possible state and input, the circuit goes to the state that the instruction manual demands. This is a mathematical proof by a solver, not a test of examples.",
    command: `${python} formal/prove.py`, amount: /(\d+) claims proved, none wrong/g },
  { id: "gates-instructions", title: "Gates against instructions", unit: "clock cycles",
    text: "The simulated gates and the independent instruction simulator hold the same bits after every clock cycle, in random programs.",
    command: "node tests/hw/lockstep.mjs 1 400 8 1500", amount: / cases, (\d+) cycles, all state equal/g },
  { id: "gates-plain", title: "Fast gates against slow gates", unit: "clock cycles",
    text: "The fast code made from the circuit gives the same value on every wire as a slow and simple evaluation of each gate.",
    command: `${python} tests/hw/check_scalar.py 1 20 10 200`, amount: / cases, (\d+) cycles, \d+ nets compared/g },
  { id: "gates-game", title: "Gates against instructions, in the game", unit: "clock cycles",
    text: "The same comparison while the gates play the four recorded games.",
    command: "node --test --test-reporter=tap --test-name-pattern='recorded runs' tests/hw/images.test.mjs", amount: /^ *# \S+: (\d+) cycles/gm },
  { id: "riscv-tests", title: "Official RISC-V tests", unit: "test programs",
    text: "The official test programs of RISC-V pass on the instruction simulator.",
    command: "node --test --test-reporter=tap tests/emu/riscv-tests.test.mjs", count: /^ok \d+ - rv32ui /gm },
  { id: "qemu", title: "Instructions against QEMU", unit: "instructions",
    text: "The instruction simulator does the same as QEMU, a widely used emulator, on random programs.",
    command: "GLASS_PROGRAMS=8000 node --test --test-reporter=tap tests/emu/qemu.test.mjs", amount: /8000 programs, (\d+) instructions/g },
  { id: "compiler", title: "Compiler against interpreter", unit: "programs",
    text: "Random programs give the same result compiled and interpreted.",
    command: "node --test --test-reporter=tap --test-concurrency=1 tests/lang/random.test.mjs", amount: /^# (\d+) programs, \d+ cycles/gm },
  { id: "design-rules", title: "Design rules", unit: "rectangles",
    text: "Every wire and transistor in the drawing keeps the distances and sizes that the rules of the process ask for.",
    command: CHIP, amount: /0 design rule violations among (\d+) rectangles/g },
  { id: "drawing-circuit", title: "Drawing against circuit", unit: "transistors",
    text: "The transistors and connections found in the drawing are those of the circuit, and no others.",
    command: CHIP, amount: /(\d+) transistors in the schematic/g },
  { id: "transistors-gates", title: "Transistors against gates", unit: "clock cycles",
    text: "The transistors taken from the drawing play a recorded game, and every wire has the value that the gates give it, in every clock cycle.",
    command: `${python} tsim/lockstep.py build/blocks.json --run tests/runs/short.json --netlist build/extracted.tnet`, amount: /no difference in (\d+) cycles/g },
];

/** The number that a check has printed. */
function amountIn(log, { amount, count }) {
  const found = [...log.matchAll(amount ?? count)];
  if (found.length === 0) throw new Error(`nothing in the output looks like ${amount ?? count}`);
  return count ? found.length : found.reduce((sum, m) => sum + Number(m[1].replaceAll(",", "")), 0);
}

function run(command, file) {
  const begin = Date.now(), log = createWriteStream(file);
  return new Promise((resolve) => {
    const child = spawn("sh", ["-c", command], { cwd: ROOT });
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
const queue = [...Map.groupBy(CHECKS.filter((c) => wanted.length === 0 || wanted.includes(c.id)), (c) => c.command).values()];
let failed = 0;

function read(check, { code, seconds }, log) {
  entries.delete(check.id);
  try {
    if (code !== 0) throw new Error(`exit code ${code}`);
    const { id, title, text, unit, command } = check, amount = amountIn(log, check);
    entries.set(id, { id, title, text, amount, unit, differences: 0, command, seconds, date: new Date().toISOString().slice(0, 10) });
    console.log(`${id}: ${amount.toLocaleString("en-US")} ${unit}, ${seconds} s`);
  } catch (error) {
    failed++;
    console.log(`${check.id}: FAILED after ${seconds} s, ${error.message}. See ${check.log}`);
  }
}

async function worker() {
  for (let group; (group = queue.shift()); ) {
    const file = `build/checks/${group[0].id}.log`, done = await run(group[0].command, ROOT + file), log = readFileSync(ROOT + file, "utf8");
    for (const check of group) read({ ...check, log: file }, done, log);
  }
}
await Promise.all(Array.from({ length: AT_ONCE }, worker));

const checks = CHECKS.filter((c) => entries.has(c.id)).map((c) => entries.get(c.id));
writeFileSync(FILE, `${JSON.stringify({ date: new Date().toISOString().slice(0, 10), final: checks.length === CHECKS.length, checks }, null, 1)}\n`);
process.exit(failed ? 1 : 0);
