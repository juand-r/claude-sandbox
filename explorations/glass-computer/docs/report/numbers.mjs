// Writes docs/report/numbers.tex: every number about the machine that the report uses, taken from the
// files in build/ and results/. In the report they are commands like \NCells{}.
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const ROOT = new URL("../..", import.meta.url).pathname, json = (file) => JSON.parse(readFileSync(ROOT + file));
const netlist = json("build/netlist.json"), fets = json("build/fets.json"), game = json("build/blocks.json"), source = readFileSync(`${ROOT}game/blocks.pane`, "utf8");
const inCells = netlist.cells.reduce((sum, [, type]) => sum + fets.cells[type].fets.length, 0);
const thousands = (n) => n.toLocaleString("en-US");

const numbers = {
  NCells: thousands(netlist.cells.length),
  NNets: thousands(netlist.nets.length - 2),                 // without the two supplies
  NCellFets: thousands(inCells),
  GameLines: thousands(source.trimEnd().split("\n").length),
  GameInstructions: thousands(game.rom.length),
};
if (existsSync(`${ROOT}build/chip.json`)) {
  const { die, layers, lambda_um: lambda, standin } = json("build/chip.json"), mm = (length) => (length * lambda / 1000).toFixed(2);
  if (standin) throw new Error("build/chip.json is the stand-in, not the drawing");
  numbers.DieSize = `${mm(die.w)} by ${mm(die.h)}`;
  numbers.NLayers = String(layers.length);
}
const checks = json("results/checks.json").checks, amount = Object.fromEntries(checks.map((c) => [c.id, c.amount]));
numbers.NRects = amount["design-rules"] ? thousands(amount["design-rules"]) : "\\todo{rectangles}";      // not known before check.mjs has run
numbers.NFets = amount["drawing-circuit"] ? thousands(amount["drawing-circuit"]) : "\\todo{transistors}";
if (existsSync(`${ROOT}results/speed.json`)) {
  const speed = json("results/speed.json");
  numbers.SpeedG = (speed.gates / 1e6).toFixed(1);
  numbers.SpeedT = thousands(Math.round(speed.transistors / 100) * 100);
}
writeFileSync(`${ROOT}docs/report/numbers.tex`, `% Made by docs/report/numbers.mjs. Do not edit.\n${Object.entries(numbers).map(([name, n]) => `\\newcommand{\\${name}}{${n}}`).join("\n")}\n`);
console.log(numbers);

// The table of all checks: what was compared, and how much of it.
const rows = checks.map((c) => `${c.title} & ${c.text} & ${c.amount ? thousands(c.amount) : "\\todo{open}"} ${c.unit} \\\\`);
writeFileSync(`${ROOT}docs/report/checks.tex`, `% Made by docs/report/numbers.mjs. Do not edit.\n\\newcommand{\\CheckRows}{%\n${rows.join("\n\\addlinespace\n")}}\n`);
