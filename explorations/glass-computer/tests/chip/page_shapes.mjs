// What the page shows, as one JSON text on the standard output:
//
//     node tests/chip/page_shapes.mjs FOLDER
//
// The files chip.json, chip.bin and netlist.json of the folder are read by the page's own
// modules. So page_data.py compares the drawing with what the page has after loading, and not
// only with what is written in the files.
import { readFileSync, writeSync } from "node:fs";
import { join } from "node:path";
import { Chip, NO_NET } from "../../web/src/data.js";
import { gatesOf } from "../../web/src/renderer.js";

const folder = process.argv[2], json = (name) => JSON.parse(readFileSync(join(folder, name), "utf8"));
const bin = readFileSync(join(folder, "chip.bin"));
const chip = new Chip(json("chip.json"), bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length), json("netlist.json"), {});

const columns = (from, names) => Object.fromEntries(names.map((n) => [n, Array.from(from[n])]));
// The renderer looks for transistors in all arrays that share a grid.
const sameGrid = (a, b) => a.row === b.row && a.dx === b.dx && a.dy === b.dy && a.y === b.y && Math.abs(a.x - b.x) < Math.abs(a.dx);
const arrays = chip.arrays.map((a) => ({
  ...Object.fromEntries(["template", "x", "y", "dx", "dy", "nx", "ny", "w", "h", "flips", "when"].map((k) => [k, a[k]])),
  block: a.macro.name, kind: a.macro.kind, gates: gatesOf(a, chip.arrays.filter((b) => sameGrid(a, b)), chip.templates) }));

const { cells } = chip, turned = chip.macros.filter((m) => m.flipy);
if (turned.length) throw new Error(`page_data.py does not know blocks that are turned over: ${turned.map((m) => m.name)}`);

const text = Buffer.from(JSON.stringify({
  noNet: NO_NET, layers: chip.layerNames, nets: chip.nets, netT: chip.netT, templates: chip.templates, arrays,
  macros: chip.macros.map(({ name, kind, x, y }) => ({ name, x, y, rects: chip.macroKinds[kind].rects })),
  cells: cells.names.map((name, i) => [name, cells.types[cells.type[i]], cells.x[i], cells.y[i], cells.orient[i]]),
  rects: columns(chip.rects, ["x0", "y0", "x1", "y1", "net", "layerOf"]),
  transistors: columns(chip.transistors, ["x0", "y0", "x1", "y1", "kind", "net"]) }));
for (let at = 0; at < text.length;) at += writeSync(1, text, at);          // a pipe takes only a part at a time
