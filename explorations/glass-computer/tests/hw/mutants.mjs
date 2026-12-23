// Used by mutation.py: runs the lockstep test on many changed circuits.
//
//     node tests/hw/mutants.mjs FOLDER SEED NUMBER...
//
// FOLDER/NUMBER/gates.wasm is a changed engine G. Prints as JSON, for every
// number, how it was noticed, or null.
import { join } from "node:path";
import { loadGates } from "./gates.mjs";
import { Difference, lockstep, makeCases } from "./lockstep.mjs";

const [folder, seed, ...numbers] = process.argv.slice(2);
const cases = makeCases(Number(seed), 60, 3, 600);
cases.sort((a, b) => b.name.startsWith("fuzz") - a.name.startsWith("fuzz"));       // fuzz cases find most
const found = {};
for (const k of numbers) {
  const g = await loadGates(join(folder, k));
  try {
    lockstep(cases, g);
    found[k] = null;
  } catch (e) {
    // A trap means that the circuit asked a memory block for something impossible,
    // such as two open rows. Anything else is a mistake in the test.
    if (!(e instanceof Difference || e instanceof WebAssembly.RuntimeError)) throw e;
    found[k] = e.message;
  }
}
console.log(JSON.stringify(found));
