// Builds all stand-in data into web/standin/build/:   node web/standin/make.mjs
//
// Only the drawing of the chip is invented (generate.py). The game, the circuit and the
// engines are the real ones. They are copied from build/, so that the set stays in itself
// consistent when the other parts are built again.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { recordDemo } from "../record.mjs";

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, "..", ".."), OUT = join(HERE, "build");

mkdirSync(OUT, { recursive: true });
for (const name of ["blocks.json", "netlist.json", "gates.json", "gates.wasm", "gates_forced.json", "gates_forced.wasm", "fets.json", "tsim.wasm"]) copyFileSync(join(ROOT, "build", name), join(OUT, name));
const program = JSON.parse(readFileSync(join(OUT, "blocks.json"), "utf8")), run = recordDemo(program);
writeFileSync(join(OUT, "demo.json"), JSON.stringify(run));
writeFileSync(join(OUT, "origin.json"), JSON.stringify({ transistorsFrom: "circuit" }));      // generate.py makes chip.tnet with tsim/flatten.py
console.log(`${program.rom.length} instructions; ${run.keys.length} key changes in the demo`);
execFileSync(join(ROOT, ".venv/bin/python"), [join(HERE, "generate.py"), join(OUT, "blocks.json"), OUT], { stdio: "inherit" });
