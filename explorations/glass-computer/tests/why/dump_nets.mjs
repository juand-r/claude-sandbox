// For test_nets.py: works out every net of the chip in some cycles and writes the values
// to a file, so that engine T can be compared with them.
//
//     node tests/why/dump_nets.mjs CASES.json OUT
//
// CASES.json: [{ rom, tables, events: [[cycle, { reset, keys }], ...], look: [cycles] }].
// Instead of rom, tables and events a case may have { pane, seconds, seed, awake }: a game
// played at random, looked at in `awake` random cycles in which the machine does not sleep.
// Writes OUT.json, the cases as above with everything filled in and the names of all nets,
// and OUT.bin: for every case and every cycle to look at one byte per net, first the
// settled values, then those just after the clock edge.
import { closeSync, openSync, readFileSync, writeFileSync, writeSync } from "node:fs";
import { join } from "node:path";
import { Machine } from "../../emu/machine.mjs";
import { Circuit, Wires } from "../../why/wires.mjs";
import { json, playedAtRandom, program, randomFrom, ROOT } from "./play.mjs";

const [, , casesFile, out] = process.argv;
const parts = { netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") };
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));

function playGame({ pane, seconds, seed, awake }) {
  const image = program(pane), history = playedAtRandom(image, seconds, seed), random = randomFrom(seed + 1), look = new Set();
  while (look.size < awake) {
    const machine = history.stateAt(Math.floor(3 + random() * (history.cycle - 4)));
    // To the next tick, and from there some way into the work that is done after it.
    machine.run(16384 - machine.time % 16384);
    machine.run(Math.floor(1 + random() ** 3 * 2000));
    if (image.asm[machine.pc / 4] !== "wfi" && machine.cycle < history.cycle) look.add(machine.cycle);
  }
  const events = [[0, { reset: 1 }], [2, { reset: 0 }], ...history.keyEvents.map(([cycle, keys]) => [cycle, { keys }])];
  return { rom: image.rom, tables: image.tables, events, look: [...look].sort((a, b) => a - b) };
}

const cases = JSON.parse(readFileSync(casesFile, "utf8")).map(c => c.pane ? playGame(c) : c);
const file = openSync(`${out}.bin`, "w");
let names = null;
for (const { rom, tables, events, look } of cases) {
  const circuit = new Circuit(parts, { rom, tables }), wires = new Wires(circuit, module), machine = new Machine({ rom, tables });
  names ??= Array.from({ length: circuit.nets }, (_, n) => circuit.name(n));
  names.forEach((name, n) => { if (circuit.net(name) !== n) throw new Error(`${name} is net ${circuit.net(name)}, not ${n}`); });
  const todo = [...events];
  for (const cycle of look) {
    while (machine.cycle < cycle || todo[0]?.[0] === cycle) {
      while (todo[0]?.[0] === machine.cycle) {
        const [, { reset, keys }] = todo.shift();
        if (reset !== undefined) machine.setReset(reset);
        if (keys !== undefined) machine.setKeys(keys);
      }
      const n = Math.min(cycle, todo[0]?.[0] ?? Infinity) - machine.cycle;
      for (let left = n - machine.run(n); left > 0; left--) machine.step();        // run stops when the machine halts
    }
    wires.load(machine);
    writeSync(file, wires.values);
    writeSync(file, wires.edge());
  }
}
closeSync(file);
writeFileSync(`${out}.json`, JSON.stringify({ cases, names }));
