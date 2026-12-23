// Runs clock cycles on the WebAssembly build of engine T and compares every event with
// the events of the native build. Called by test_t_interface.py:
//
//     node tests/tsim/wasm.mjs tsim.wasm FOLDER
//
// FOLDER holds chip.tnet, state.bin (one byte per net), run.json and events.bin.
// It is also the shortest example of how to use engine T from JavaScript.
import { readFileSync } from "node:fs";
import { join } from "node:path";

const [, , wasm, folder] = process.argv;
const file = (name) => new Uint8Array(readFileSync(join(folder, name)));
const { pins, cycles, half } = JSON.parse(readFileSync(join(folder, "run.json"), "utf8"));
const { instance } = await WebAssembly.instantiate(readFileSync(wasm), {});
const t = instance.exports;

let top = t.t_heap();
function room(bytes) {                     // the caller hands out all memory, starting at t_heap()
  const at = (top + 63) & ~63;
  top = at + bytes;
  const missing = top - t.memory.buffer.byteLength;
  if (missing > 0) t.memory.grow(Math.ceil(missing / 65536));
  return at;
}
function put(data) {
  const at = room(data.byteLength);
  new Uint8Array(t.memory.buffer, at, data.byteLength).set(new Uint8Array(data.buffer, data.byteOffset, data.byteLength));
  return at;
}
function must(ok, what) { if (!ok) { console.error(what); process.exit(1); } }

const netlist = put(file("chip.tnet")), size = t.t_size(netlist);
must(size > 0 && t.t_load(netlist, room(size), size) === 0, "the netlist does not load");
must(t.t_pins(put(new Uint32Array(pins))) === 0, "the pads are not accepted");
must(t.t_inject(put(file("state.bin"))) === 0, "the state is not complete or not settled");

const native = new Uint32Array(file("events.bin").buffer);
const entries = 1 << 17, log = room(12 * entries);
let at = 0;
for (const { keys, count } of cycles) {
  t.t_log(log, entries);
  t.t_set_keys(keys);
  must(t.t_cycle(half, half) === 0, "electrical problems");
  must(t.t_log_count() === count, `${t.t_log_count()} events instead of ${count}`);
  const mine = new Uint32Array(t.memory.buffer, log, 3 * count);
  for (let i = 0; i < 3 * count; i++) must(mine[i] === native[at + i], `event ${Math.floor(i / 3)} differs`);
  at += 3 * count;
}
must(at === native.length, "events missing");
t.t_log(0, 0);
const more = 3000, seconds = () => process.cpuUsage().user / 1e6;       // processor time, because other work shares the machine
must(t.t_run(more, half, half) === more, "electrical problems");        // warms up the compiler
const begin = seconds();
must(t.t_run(more, half, half) === more, "electrical problems");
console.log(`${at / 3} events in ${cycles.length} cycles are the same. ${Math.round(more / (seconds() - begin))} cycles per second without the log`);
