// Compares many random programs with the interpreter (compare.mjs says how), and counts
// what they covered.
//
//   node tests/lang/random.mjs FIRST COUNT [--trace] [--wild] [--large]
//   node tests/lang/random.mjs SEED [--wild] [--large]        shows the program of one seed, too
//
// --wild: some indices are wrong, compiled in checked mode. --large: very long functions.

import { fileURLToPath } from "node:url";
import { PaneError } from "../../lang/pane.mjs";
import { compareRuns } from "./compare.mjs";
import { randomProgram } from "./programs.mjs";

const keysOf = seed => tick => (seed * 11 + tick * 7) & 63;                  // some keys, different in every tick

/** Runs the programs first to first + count - 1. Returns
 *    differences   [{ seed, difference }]
 *    ends          how often the programs ended in which way; "too long": a few do not fit
 *                  into the program memory
 *    covered       for every kind of thing the number of programs that have it
 *    cycles        all together */
export function runMany(first, count, { trace = false, wild = false, large = false } = {}) {
  const differences = [], ends = {}, covered = new Map();
  let cycles = 0;
  for (let seed = first; seed < first + count; seed++) {
    const { source } = randomProgram(seed, { wild, large });
    const tally = end => { ends[end] = (ends[end] ?? 0) + 1; };
    let run;
    try {
      run = compareRuns(source, { trace, checked: wild, keys: keysOf(seed) });
    } catch (error) {
      const isTooLong = error instanceof PaneError && error.text.startsWith("the program is too long");
      if (!isTooLong) throw new Error(`program ${seed} cannot be compared`, { cause: error });
      tally("too long");
      continue;
    }
    const { difference, why, image, cycles: taken } = run;
    if (difference) differences.push({ seed, difference });
    tally(why);
    cycles += taken;
    if (taken > 0) for (const thing of contents(image)) covered.set(thing, (covered.get(thing) ?? 0) + 1);
  }
  return { differences, ends, covered, cycles };
}

/** What a program has in it: instructions, kinds of statements, awkward situations. */
function contents(image) {
  const { asm, debug } = image;
  const found = new Set(asm.map(text => text.split(" ")[0]));
  for (const { kind } of debug.stmts) found.add(`statement ${kind}`);
  if (debug.memory.stack === null) found.add("functions that call themselves");
  if (debug.locals.some(l => l.stack !== null)) found.add("a local variable on the stack");
  if (asm.some((text, i) => /^[ls]w (?!ra|s0|s1).*\(sp\)$/.test(text) && debug.role[i] !== "frame")) found.add("intermediate results on the stack");
  if (asm.some(text => /^sw s1/.test(text))) found.add("both kept registers");
  if (debug.functions.some(f => f.params.length === 6)) found.add("a function with six parameters");
  for (const device of ["KEYS", "TIME", "TONE"]) if (new RegExp(`\\b${device}\\b`).test(debug.source)) found.add(device);
  return found;
}

function main(args) {
  const options = Object.fromEntries(args.filter(a => a.startsWith("--")).map(a => [a.slice(2), true]));
  const [first, count] = args.filter(a => !a.startsWith("--")).map(Number);
  if (!Number.isInteger(first) || Object.keys(options).some(o => !["trace", "wild", "large"].includes(o))) {
    console.error("usage: node tests/lang/random.mjs FIRST [COUNT] [--trace] [--wild] [--large]");
    return 2;
  }
  if (count === undefined) console.log(randomProgram(first, options).source);
  const { differences, ends, covered, cycles } = runMany(first, count ?? 1, count === undefined ? { ...options, trace: true } : options);
  console.log(`${count ?? 1} programs, ${cycles} cycles, ends: ${JSON.stringify(ends)}, ${differences.length} differences`);
  for (const { seed, difference } of differences.slice(0, 10)) console.log(`  program ${seed}: ${difference}`);
  if (count !== undefined) console.log([...covered].sort((a, b) => a[1] - b[1]).map(([thing, n]) => `${thing}: ${n}`).join(", "));
  return differences.length > 0 ? 1 : 0;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) process.exitCode = main(process.argv.slice(2));
