// The files that the page loads, by name. The development server and the bundler
// both take them from here, so they show the same page.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { LINES, LINES_W, SHOWN, SHOWN_SHIFT } from "./src/data.js";

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, ".."), BUILD = join(ROOT, "build");
export const LAYOUTS = { standin: join(HERE, "standin", "build"), build: BUILD };

/** The name in the folder, where it is not the one on the page: the program is the game. */
const NAMES = { "program.json": "blocks.json" };

/** Loaded only when a feature needs them, see src/data.js. */
const BROKEN = ["gates_forced.json", "gates_forced.wasm"];

/** which: "standin", "build", or the path of another folder with the same files. */
export function collect(which) {
  const own = LAYOUTS[which] ?? which;
  if (!existsSync(own)) throw new Error(`No data set "${which}": it is ${Object.keys(LAYOUTS).join(", ")} or a folder`);
  const files = {};
  for (const name of ["chip.json", "chip.bin", "chip.tnet", "program.json", "demo.json", "netlist.json", "gates.json", "gates.wasm", "fets.json", "tsim.wasm", "origin.json", ...BROKEN]) files[name] = readFileSync(join(own, NAMES[name] ?? name));
  files["checks.json"] = readFileSync(join(ROOT, "results", "checks.json"));
  files["cells.json"] = execFileSync(join(ROOT, ".venv", "bin", "python"), [join(HERE, "cells.py")]);
  files["chip.map"] = transistorMap(JSON.parse(readFileSync(join(own, "chip.tnet.json"), "utf8")).nets, JSON.parse(files["chip.json"]));
  return files;
}

/** For every net of the transistor netlist: what it is on the page (see SHOWN in src/data.js). */
function transistorMap(names, { nets, macros }) {
  const page = new Map(nets.map((n, i) => [n, i])), row = new Map(macros.map((m, i) => [m.name, i]));
  const kinds = { "rom.r": LINES.row, "rom.bl": LINES.colA, "ram.wl": LINES.row, "ram.bl": LINES.colA, "ram.blb": LINES.colB };
  const map = new Uint32Array(names.length);
  let lost = 0;
  names.forEach((name, i) => {
    if (page.has(name)) { map[i] = SHOWN.net * 2 ** SHOWN_SHIFT + page.get(name); return; }
    const [, block, line, a, b] = /^(\w+)\.(\w+)\[(\d+)\](?:\[(\d+)\])?$/.exec(name) ?? [];
    if (!row.has(block)) { lost++; return; }              // a net that the layout does not show
    const side = { q: SHOWN.bit, qb: SHOWN.opposite }[line];
    if (side) map[i] = side * 2 ** SHOWN_SHIFT + Number(a) * 256 + Number(b);
    const base = kinds[`${macros[row.get(block)].bank === undefined ? "ram" : "rom"}.${line}`];
    if (base !== undefined) map[i] = SHOWN.line * 2 ** SHOWN_SHIFT + row.get(block) * LINES_W + base + Number(a);
  });
  if (lost > 0.01 * names.length) throw new Error(`${lost} of ${names.length} nets of the transistor netlist are not in the layout`);
  return Buffer.from(map.buffer);
}
