// Builds all stand-in data into web/standin/build/:   node web/standin/make.mjs
//
// The circuit and the engines are copied from build/, so that the set stays in
// itself consistent when the other parts are built again.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "../../lang/pane.mjs";
import { recordDemo } from "./record.mjs";

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, "..", ".."), OUT = join(HERE, "build");
const DEMO_SECONDS = 240;

mkdirSync(OUT, { recursive: true });
for (const name of ["netlist.json", "gates.json", "gates.wasm", "tsim.wasm"]) copyFileSync(join(ROOT, "build", name), join(OUT, name));
const program = compile(readFileSync(join(HERE, "blocks.pane"), "utf8"), { name: "blocks" });
writeFileSync(join(OUT, "program.json"), JSON.stringify(program));
const demo = recordDemo(program, DEMO_SECONDS);
writeFileSync(join(OUT, "demo.json"), JSON.stringify(demo.run));
console.log(`${program.rom.length} instructions; demo of ${DEMO_SECONDS} s: ${demo.pieces} pieces, score ${demo.score}, ${demo.run.keys.length} key changes`);
execFileSync(join(ROOT, ".venv/bin/python"), [join(HERE, "generate.py"), join(OUT, "program.json"), OUT], { stdio: "inherit" });
