// Compiles a Pane program for the Glass computer:
//
//   node lang/cli.mjs FILE.pane [--checked] [--list]
//
// writes build/FILE.json (docs/ARCHITECTURE.md, section 7.1) and says how large the
// program is. --checked adds tests of every array index and of the stack, --list prints
// the instructions next to the lines they come from.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile, PaneError } from "./pane.mjs";
import { PROGRAM_WORDS, TABLE_BYTES, VARIABLE_BYTES } from "./target.mjs";

const BUILD = fileURLToPath(new URL("../build", import.meta.url));
const USAGE = "usage: node lang/cli.mjs FILE.pane [--checked] [--list]";

/** The instructions as text: address, word, instruction, and the source line where a
 *  new line begins. */
export function listing({ rom, asm, debug }) {
  const lines = debug.source.split(/\r?\n/);
  const rows = [];
  let shown = null;
  rom.forEach((word, i) => {
    const fn = debug.functions.find(f => f.start === i);
    if (fn) {
      rows.push("", `${fn.name}(${fn.params.join(", ")})${fn.doc ? `    ${fn.doc}` : ""}`);
      shown = null;
    }
    const line = debug.line[i];
    const source = line === 0 || line === shown ? "" : `${String(line).padStart(4)}  ${lines[line - 1]}`;
    shown = line;
    const address = (4 * i).toString(16).padStart(4, "0");
    rows.push(`  ${address}  ${word.toString(16).padStart(8, "0")}  ${asm[i].padEnd(26)}${source}`.trimEnd());
  });
  return rows.slice(1).join("\n");
}

function summary({ rom, tables, debug: { memory } }) {
  const stack = memory.stack === null ? "a stack whose depth depends on how often functions call themselves" : `${memory.stack} for the stack`;
  return `${rom.length} of ${PROGRAM_WORDS} instructions, ${4 * tables.length} of ${TABLE_BYTES} bytes of tables, `
    + `${memory.variables} of ${VARIABLE_BYTES} bytes for variables, ${stack}`;
}

function main(args) {
  const options = args.filter(arg => arg.startsWith("--")), files = args.filter(arg => !arg.startsWith("--"));
  if (files.length !== 1 || options.some(option => !["--checked", "--list"].includes(option))) {
    console.error(USAGE);
    return 2;
  }
  const [file] = files, source = readFileSync(file, "utf8"), name = basename(file, ".pane");
  let image;
  try {
    image = compile(source, { name, checked: options.includes("--checked") });
  } catch (error) {
    if (!(error instanceof PaneError)) throw error;
    console.error(`${file}, ${error.message}\n  ${source.split(/\r?\n/)[error.line - 1].trim()}`);
    return 1;
  }
  if (options.includes("--list")) console.log(`${listing(image)}\n`);
  mkdirSync(BUILD, { recursive: true });
  const target = join(BUILD, `${name}.json`);
  writeFileSync(target, JSON.stringify(image));
  console.log(`${target}: ${summary(image)}`);
  return 0;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) process.exitCode = main(process.argv.slice(2));
