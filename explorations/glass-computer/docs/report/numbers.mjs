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
if (existsSync(`${ROOT}results/speed.json`)) {
  const speed = json("results/speed.json");
  numbers.SpeedG = (speed.gates / 1e6).toFixed(1);
  numbers.SpeedT = thousands(Math.round(speed.transistors / 100) * 100);
}
writeFileSync(`${ROOT}docs/report/numbers.tex`, `% Made by docs/report/numbers.mjs. Do not edit.\n${Object.entries(numbers).map(([name, n]) => `\\newcommand{\\${name}}{${n}}`).join("\n")}\n`);
console.log(numbers);
