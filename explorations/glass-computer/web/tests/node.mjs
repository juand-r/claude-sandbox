// The page's own modules in node, without a browser: chip, engines, demo, places.
import { collect } from "../files.mjs";
import { Camera } from "../src/camera.js";
import { Chip } from "../src/data.js";
import { Demo } from "../src/demo.js";
import { startGates, WaveEngine } from "../src/engine.js";
import { Inspector } from "../src/inspector.js";
import { Places } from "../src/places.js";
import { Machine } from "../src/sim.js";
import { Words } from "../src/words.js";

export const which = process.env.DATA ?? "standin";

export async function boot({ slow = false } = {}) {
  const files = collect(which), json = (n) => JSON.parse(files[n].toString()), bytes = (n) => Uint8Array.from(files[n]).buffer;
  const chip = new Chip(json("chip.json"), bytes("chip.bin"), json("netlist.json"), json("cells.json")), program = json("program.json"), run = json("demo.json");
  const machine = new Machine(chip, await startGates({ gates: json("gates.json"), wasm: bytes("gates.wasm"), program }), program);
  if (slow) machine.waves = await WaveEngine.start({ wasm: bytes("tsim.wasm"), netlist: bytes("chip.tnet"), map: new Uint32Array(bytes("chip.map")) }, chip);
  const demo = machine.recorded = new Demo(machine, run), places = new Places(chip, program), words = new Words(machine, places), camera = new Camera(chip.die);
  camera.resize(1400, 900, { left: 0, right: 0, top: 0, bottom: 0 });
  return { chip, program, run, machine, demo, places, words, camera, inspector: new Inspector({ chip, camera, machine, places, words }) };
}

/** Repeatable random whole numbers below n. */
export function dice(seed) {
  let x = seed;
  return (n) => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) % n; };
}
