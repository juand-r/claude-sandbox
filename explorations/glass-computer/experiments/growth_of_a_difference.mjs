// How a difference grows. One key press is taken out of a recorded run, and the wires, bits and
// pixels that differ between the two worlds are counted from the first clock cycle on.
//
//   node experiments/growth_of_a_difference.mjs RUN INDEX [INDEX ...]      numbers of presses
//
// Writes results/growth.RUN.json: { run, image_crc32, presses: [{ index, key, down, firsts, curve,
// fromRead }] }, with firsts() and curve() as in why/worlds.mjs. `curve` begins at the press. The
// program may sleep then for up to one tick, so `fromRead` is a second curve that begins when the
// program reads the key.
import { readFileSync, writeFileSync } from "node:fs";
import { History, KEY_NAMES, presses } from "../why/history.mjs";
import { Circuit } from "../why/wires.mjs";
import { Worlds } from "../why/worlds.mjs";

const ROOT = new URL("..", import.meta.url).pathname, json = (file) => JSON.parse(readFileSync(ROOT + file));
const [, , name, ...wanted] = process.argv;
if (!name || wanted.length === 0) throw new Error("usage: growth_of_a_difference.mjs RUN INDEX [INDEX ...]");

const run = json(`tests/runs/${name}.json`), image = json(`build/${run.program}.json`), history = new History(image);
for (const [cycle, bits] of run.keys) {
  history.advance(cycle - history.cycle);
  history.setKeys(bits);
}
history.advance(run.cycles - history.cycle);

const parts = { netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") };
const chip = { circuit: new Circuit(parts, image), module: new WebAssembly.Module(readFileSync(`${ROOT}build/gates.wasm`)) };
const results = wanted.map((index) => {
  const press = presses(history)[index], worlds = new Worlds(history, { press, instead: null }, chip), firsts = worlds.firsts();
  console.log(`press ${index}, ${KEY_NAMES[press.key]}, at ${(press.down / 2 ** 20).toFixed(2)} s`);
  return { ...press, firsts, curve: worlds.curve(), fromRead: firsts.read && worlds.curve(firsts.read.cycle) };
});
writeFileSync(`${ROOT}results/growth.${name}.json`, JSON.stringify({ run: name, image_crc32: run.image_crc32, presses: results }));
