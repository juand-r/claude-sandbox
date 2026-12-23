// Two worlds, without a browser: world b on the page's second engine against the worlds of why/worlds.mjs,
// which run on engine E. Both must agree at every moment, whichever way the page got there.
import assert from "node:assert/strict";
import { before, test } from "node:test";
import { History, presses } from "../../why/history.mjs";
import { Circuit } from "../../why/wires.mjs";
import { Worlds } from "../../why/worlds.mjs";
import { collect } from "../files.mjs";
import { startGates, WaveEngine } from "../src/engine.js";
import { ONLY_A, ONLY_B, SAME, Twin } from "../src/twin.js";
import { TwinWaves } from "../src/twin-waves.js";
import { boot, dice, which } from "./node.mjs";

const SECOND = 2 ** 20, TICK = 16384, PLAYED = 60 * SECOND;
let machine, twin, twinWaves, history, chip, past, list;

before(async () => {
  const files = collect(which), json = (name) => JSON.parse(files[name].toString()), program = json("program.json"), run = json("demo.json");
  ({ machine } = await boot({ slow: true }));
  machine.recorded = null;
  history = new History(program);
  for (const [cycle, bits] of run.keys.filter(([at]) => at < PLAYED)) { history.advance(cycle - history.cycle); history.setKeys(bits); }
  history.advance(PLAYED - history.cycle);
  chip = { circuit: new Circuit({ netlist: json("netlist.json"), gates: json("gates.json"), fets: json("fets.json") }, program), module: new WebAssembly.Module(files["gates.wasm"]) };
  past = { keyEvents: history.keyEvents, keysAt: (cycle) => history.keysAt(cycle) };
  twin = new Twin(machine, await startGates({ gates: json("gates.json"), wasm: Uint8Array.from(files["gates.wasm"]).buffer, program }), past);
  const bytes = (name) => Uint8Array.from(files[name]).buffer;
  twinWaves = new TwinWaves(twin, await WaveEngine.start({ wasm: bytes("tsim.wasm"), netlist: bytes("chip.tnet"), map: new Uint32Array(bytes("chip.map")) }, machine.chip));
  list = presses(history);
});

const state = (m) => m.snapshot();
/** World a goes on by itself as travel.js does it, with the recorded keys, and world b goes along. */
const record = { room: () => history.nextEvent(machine.engine.cycle) - machine.engine.cycle, proceed() { machine.pads(history.keysAt(machine.engine.cycle)); } };

test("world b stays in step with the worlds of why/worlds.mjs, over key changes and any number of cycles", (t) => {
  const roll = dice(11);
  let compared = 0;
  for (const [press, instead] of [[list[3], null], [list[20], null], [list[41], 0], [list[80], 4], [list.at(-2), null]]) {
    const worlds = new Worlds(history, { press, instead }, chip), start = worlds.at(press.down);
    twin.begin({ press, instead });
    twin.put({ a: state(start.a), b: state(start.b) });
    machine.recorded = twin.along(record);
    for (const step of [1, 1, 1, 200, 3000, TICK, 5 * TICK, roll(SECOND), roll(3 * SECOND)]) {
      for (let left = Math.min(step, history.cycle - machine.engine.cycle - 1); left > 0;) left -= machine.run(left);
      const both = worlds.at(machine.engine.cycle);
      assert.ok(twin.inStep);
      assert.deepEqual([...twin.other.ram], [...both.b.ram], `the memory of world b in cycle ${machine.engine.cycle}`);
      assert.deepEqual([...twin.other.regs.slice(1)], [...both.b.regs.slice(1)].map((v) => v >>> 0));
      const { registers, memory, pixels } = twin.count();
      assert.deepEqual({ registers, memory, pixels }, both.amounts());
      compared++;
    }
  }
  t.diagnostic(`${compared} moments compared`);
});

test("the wires that differ are those of why/worlds.mjs, each in the world in which it is high", (t) => {
  const { chip: { nets } } = machine, seen = [];
  for (const press of [list[3], list[20], list[41]]) {
    const worlds = new Worlds(history, { press, instead: null }, chip), { read, pixel } = worlds.firsts();
    twin.begin({ press, instead: null });
    for (const cycle of [press.down, press.down + 1, press.down + 2, read.cycle, read.cycle + 4, read.cycle + 9, read.cycle + 30, pixel.cycle, pixel.cycle + 500]) {
      const both = worlds.at(cycle), found = both.nets(), names = (list) => new Set(list.map((n) => chip.circuit.name(n)));
      twin.put({ a: state(both.a), b: state(both.b) });
      assert.equal(twin.wires, both.countWires(), `cycle ${cycle}`);
      twin.collect();
      const [a, b] = [names(found.a), names(found.b)];
      machine.netId.forEach((n) => assert.equal(twin.differ.nets[n], a.has(nets[n]) ? ONLY_A : b.has(nets[n]) ? ONLY_B : SAME, `${nets[n]} in cycle ${cycle}`));
      seen.push(twin.wires);
    }
  }
  t.diagnostic(`wires that differ: ${seen.join(" ")}`);
  assert.ok(Math.max(...seen) > 100);
});

test("where the ways have parted, two rows of the program are marked, one for each world", () => {
  const press = list[20], worlds = new Worlds(history, { press, instead: null }, chip), { instruction } = worlds.firsts();
  const both = worlds.at(instruction.cycle + 1), place = (row) => { const bank = machine.macroRow[`rom${row >> 8}`]; return 1024 * bank + (row & 255); };
  twin.begin({ press, instead: null });
  twin.put({ a: state(both.a), b: state(both.b) });
  twin.collect();
  const ofProgram = machine.chip.macros.map(({ name }) => name.startsWith("rom")), rows = [...twin.differ.lines.keys()].filter((i) => twin.differ.lines[i] && i % 1024 < 256 && ofProgram[i >> 10]);
  assert.deepEqual(rows.sort((x, y) => x - y), [place(instruction.a), place(instruction.b)].sort((x, y) => x - y));
  assert.equal(twin.differ.lines[place(instruction.a)], ONLY_A);
  assert.equal(twin.differ.lines[place(instruction.b)], ONLY_B);
});

test("a memory cell is marked for the world in which it is one, and no longer when both agree again", () => {
  const { ram } = machine.engine, { other } = twin, word = 700, before = ram[word];
  other.ram.set(ram);
  other.ram[word] = before ^ 5;
  twin.forget(); twin.collect();
  const marked = [...twin.differ.bits.keys()].filter((i) => twin.differ.bits[i]);
  assert.deepEqual(marked, [32 * word, 32 * word + 2]);
  for (const k of [0, 2]) assert.equal(twin.differ.bits[32 * word + k], (before >>> k) & 1 ? ONLY_A : ONLY_B);
  other.ram[word] = before;
  twin.collect();
  assert.ok(twin.differ.bits.every((v) => v === SAME));
});

/** Plays one more clock cycle in slow motion. Returns how many wires of the page differ at every moment of the wave
 *  that is shown, and what is shown at its end. */
function playWave() {
  const { SHOWN_FRAMES } = playWave, seen = [];
  machine.step();
  do {
    machine.advance(1 / machine.rate / SHOWN_FRAMES);
    if (!twinWaves.frame()) break;
    twinWaves.collect();
    seen.push(machine.netId.reduce((n, net) => n + (twin.differ.nets[net] !== SAME), 0));
  } while (!machine.paused);
  return seen;
}
playWave.SHOWN_FRAMES = 25;

test("in slow motion the difference spreads inside one clock cycle, and ends where the gate-level engines are", (t) => {
  machine.rate = 1;
  for (const press of [list[3], list[20], list[41]]) {
    const worlds = new Worlds(history, { press, instead: null }, chip), { instruction } = worlds.firsts(), both = worlds.at(instruction.cycle - 2);
    twin.begin({ press, instead: null });
    twin.put({ a: state(both.a), b: state(both.b) });
    machine.recorded = twin.along(record);
    const waves = [];
    for (let k = 0; k < 6; k++) {
      const seen = playWave(), { words } = twin.other, { nets } = twinWaves.values, now = worlds.at(machine.engine.shown);
      assert.ok(twin.inStep);
      machine.netId.forEach((net, i) => assert.equal(nets[net], (words[machine.netWord[i]] >>> machine.netBit[i]) & 1, `${machine.chip.nets[net]} in cycle ${machine.engine.shown} of world b`));
      twinWaves.collect();
      assert.equal(machine.netId.reduce((n, net) => n + (twin.differ.nets[net] !== SAME), 0), now.countWires(), "at the end of the wave the same wires differ as in why/worlds.mjs");
      waves.push(seen);
    }
    t.diagnostic(`wires that differ during six clock cycles from the test of the key on: ${waves.map((seen) => `${seen[0]}..${seen[Math.floor(seen.length / 3)]}..${seen.at(-1)}`).join(" | ")}`);
    assert.ok(waves.some((seen) => new Set(seen).size > 5), "the difference grows step by step inside a cycle");
  }
});

test("in slow motion the time asleep is left out only while both worlds sleep", (t) => {
  const press = list[20], worlds = new Worlds(history, { press, instead: null }, chip), { read } = worlds.firsts();
  // The two worlds do not fall asleep in the same cycle. We begin where one sleeps and the other still has three cycles to go.
  const scout = worlds.at(read.cycle);
  while (!scout.isAtRest(scout.a) || !scout.isAtRest(scout.b)) scout.step();
  const from = scout.cycle - 3, both = worlds.at(from);
  assert.notEqual(both.isAtRest(both.a), both.isAtRest(both.b));
  machine.rate = 1;
  twin.begin({ press, instead: null });
  twin.put({ a: state(both.a), b: state(both.b) });
  machine.recorded = twin.along(record);
  let played = 0, jumped = 0;
  for (let k = 0; k < 10 && !jumped; k++) {
    const { shown } = machine.engine;
    playWave();
    played++;
    if (machine.engine.shown === shown + 1) continue;
    jumped = machine.engine.shown - shown;
    const then = worlds.at(shown + 1);
    assert.ok(then.isAtRest(then.a) && then.isAtRest(then.b), `both worlds slept when time was left out after cycle ${shown}`);
  }
  t.diagnostic(`from cycle ${from} on ${played} cycles were played before ${jumped} cycles were left out`);
  assert.ok(played > 1 && jumped > 1000);
});
