// A chip with one broken gate beside the sound one, without a browser. What web/src/broken.js finds with
// short cuts is compared here with two chips that are simply stepped and compared cycle by cycle.
import assert from "node:assert/strict";
import { before, test } from "node:test";
import { BrokenChip } from "../../hw/forced.mjs";
import { History } from "../../why/history.mjs";
import { FLIPFLOPS, ones } from "../src/bits.js";
import { BrokenEngine } from "../src/broken-engine.js";
import { BrokenWorlds } from "../src/broken.js";
import { Twin } from "../src/twin.js";
import { collect } from "../files.mjs";
import { boot, dice, which } from "./node.mjs";

const TICK = 16384, TICKS = 3, PLAYED = 700 * TICK, FAULTS = 30;
let table, module, history, run, program, breakable, nets;

before(() => {
  const files = collect(which), json = (name) => JSON.parse(files[name].toString());
  [table, program, run] = ["gates_forced.json", "program.json", "demo.json"].map(json);
  nets = json("netlist.json").nets;
  module = new WebAssembly.Module(files["gates_forced.wasm"]);
  history = new History(program);
  for (const [cycle, bits] of run.keys.filter(([at]) => at < PLAYED)) { history.advance(cycle - history.cycle); history.setKeys(bits); }
  history.advance(PLAYED - history.cycle);
  breakable = table.force.flatMap((place, net) => (place ? [net] : []));
});

const files = () => ({ module, table });
const chips = (from, fault = null) => [null, fault].map((f) => { const chip = new BrokenChip(module, table); chip.load(program); chip.take(history.stateAt(from)); if (f) chip.hold(f.net, f.value); return chip; });

/** The same questions, answered in the plainest way: both chips step through every cycle, also while the program sleeps. */
function plainly({ net, value, from }, until) {
  const [x, y] = chips(from, { net, value }), isNet = new Uint32Array(table.words), out = { wire: null, wires: 0, read: null, ways: null, stop: null, clash: null, variable: null, pixel: null, rest: [] };
  table.netWord.forEach((w, n) => { if (n > 1) isNet[w] |= 1 << table.netBit[n]; });
  // Every pixel and every element of a variable: [name, word of the memory, shift, mask].
  const places = Array.from({ length: x.ram.length }, () => []);
  for (let i = 0; i < 128 * 144; i++) places[i >> 4].push([i, 2 * (i & 15), 3]);
  for (const { name, addr, elem, count } of program.debug.globals.filter(({ addr }) => addr >= 0x20000 + 4608)) for (let i = 0; i < count; i++) { const at = addr + i * elem - 0x20000; places[at >> 2].push([`${name} ${i}`, 8 * (at & 3), elem === 4 ? -1 : 2 ** (8 * elem) - 1]); }
  const differed = new Int32Array(x.ram.length);
  let ofTick = { read: null, ways: null, began: new Map() }, pcs = null, words = 0;       // words of the memory that differ
  const same = () => { if (words) return false; for (let i = 0; i < 9; i++) if (x.state[i] !== y.state[i]) return false; for (let i = 0; i < 16; i++) if (x.regs[i] !== y.regs[i]) return false; return true; };
  for (let cycle = from; cycle < until; cycle++) {
    for (const chip of [x, y]) { chip.setKeys(history.keysAt(cycle)); chip.exports.g_step(1); }
    if (out.wire === null) {
      let wires = 0;
      isNet.forEach((mask, w) => { wires += ones((x.words[w] ^ y.words[w]) & mask); });
      if (wires) Object.assign(out, { wire: cycle, wires });
    }
    if (y.clash) { out.clash = cycle; break; }
    for (let w = 0; w < x.ram.length; w++) {
      const d = x.ram[w] ^ y.ram[w];
      if (d === differed[w]) continue;
      words += (d !== 0) - (differed[w] !== 0);
      differed[w] = d;
      for (const [key, shift, mask] of places[w]) if (!((d >>> shift) & mask)) ofTick.began.delete(key); else if (!ofTick.began.has(key)) ofTick.began.set(key, cycle);
    }
    if (ofTick.read === null && !same()) ofTick.read = cycle;
    const now = [x, y].map((chip) => chip.bus("pc") >>> 2);
    if (now[0] !== now[1] && ofTick.ways === null) ofTick.ways = { cycle: cycle - 1, at: pcs?.[0] ?? null, a: now[0], b: y.get("halted") ? null : now[1] };
    pcs = now;
    if (y.get("halted") && out.stop === null) out.stop = cycle;
    const rest = (cycle + 1 - 2) % TICK === TICK - 1 || cycle + 1 === until;                 // the state before the last cycle of a tick
    if (rest) {
      if (!same()) { out.read ??= ofTick.read; if (out.read !== null) out.ways ??= ofTick.ways; }
      const first = (isPixel) => Math.min(...[...ofTick.began].filter(([key]) => (typeof key === "number") === isPixel).map(([, at]) => at));
      out.variable ??= Number.isFinite(first(false)) ? first(false) : null;
      out.pixel ??= Number.isFinite(first(true)) ? first(true) : null;
      out.rest.push({ cycle: cycle + 1, ram: y.ram.slice(), regs: y.regs.slice(), state: y.state.slice() });
      ofTick = { ...ofTick, read: null, ways: null };
    }
  }
  return out;
}

test("it finds what two chips show that are stepped side by side", (t) => {
  const roll = dice(23), seen = { nothing: 0, "only wires": 0, "wrong results": 0, stopped: 0, clash: 0 };
  let compared = 0;
  for (let k = 0; k < FAULTS; k++) {
    const net = breakable[roll(breakable.length)], value = roll(2), from = PLAYED - TICKS * TICK - roll(TICK), until = history.cycle, what = `${nets[net]} held at ${value} from cycle ${from}`;
    const worlds = new BrokenWorlds(history, { net, value, from }, files()), found = worlds.firsts(), plain = plainly({ net, value, from }, until);
    assert.equal(found.wire.cycle, plain.wire, `first wire, ${what}`);
    assert.equal(found.wire.wires, plain.wires, `wires, ${what}`);
    assert.equal(found.clash?.cycle ?? null, plain.clash, `clash, ${what}`);
    assert.equal(found.stop?.cycle ?? null, plain.stop, `stop, ${what}`);
    if (!plain.clash) {
      assert.equal(found.read?.cycle ?? null, plain.read, `first wrong result, ${what}`);
      assert.equal(found.variable?.cycle ?? null, plain.variable, `variable, ${what}`);
      assert.equal(found.pixel?.cycle ?? null, plain.pixel, `pixel, ${what}`);
      if (found.instruction && found.read.cycle <= plain.ways?.cycle) assert.deepEqual(found.instruction, plain.ways, `the ways part, ${what}`);
      if (plain.ways) assert.ok(found.instruction, `the ways part, ${what}`);
    }
    for (const { cycle, ram, regs, state } of plain.rest) {
      const { b } = worlds.at(cycle);
      assert.ok(ram.every((v, i) => v === b.ram[i]) && regs.every((v, i) => v === b.regs[i] >>> 0) && FLIPFLOPS.every((name, i) => state[i] === b[name] >>> 0), `world b before cycle ${cycle}, ${what}`);
      compared++;
    }
    seen[plain.clash !== null ? "clash" : plain.stop !== null ? "stopped" : plain.read !== null ? "wrong results" : plain.wire !== null ? "only wires" : "nothing"]++;
  }
  t.diagnostic(`${JSON.stringify(seen)}, ${compared} states compared`);
  assert.ok(seen.stopped > 3 && seen["wrong results"] > 3 && seen["only wires"] > 3);
});

test("with nothing broken the two chips never differ", (t) => {
  const worlds = new BrokenWorlds(history, { net: breakable[0], value: 0, from: history.first }, files()), found = (worlds.broken.chip.free(), worlds.visitor.chip.free(), worlds.firsts());
  assert.deepEqual({ read: found.read, tone: found.tone, stop: found.stop, clash: found.clash, a: found.moved.a }, { read: null, tone: null, stop: null, clash: null, a: found.moved.b });
  assert.ok(found.moved.a > 0);
  t.diagnostic(`${PLAYED / TICK} ticks`);
});

test("the page's second engine goes the same way, whatever breaks, in strides of any length", async (t) => {
  const { machine } = await boot(), past = { keyEvents: history.keyEvents, keysAt: (cycle) => history.keysAt(cycle) }, other = new BrokenEngine(files(), program), twin = new Twin(machine, other, past);
  const record = { room: () => history.nextEvent(machine.engine.cycle) - machine.engine.cycle, proceed() { machine.pads(history.keysAt(machine.engine.cycle)); } };
  const roll = dice(7), ends = { "goes on": 0, stopped: 0, clash: 0 }, first = PLAYED - 40 * TICK;
  let compared = 0;
  const go = (net, value) => {
    const change = { net, value, from: first + roll(TICK) }, worlds = new BrokenWorlds(history, change, files()), found = worlds.firsts(), what = `${nets[net]} held at ${value}`;
    other.hold(net, value);
    twin.begin(change);
    const start = worlds.at(change.from);
    twin.put({ a: start.a.snapshot(), b: start.b.snapshot() });
    machine.recorded = twin.along(record);
    for (const stride of [1, 1, 2, 3, 500, 3 * TICK, 1, roll(9 * TICK), 2 * TICK]) {
      for (let left = stride; left > 0 && !twin.isOver;) left -= machine.run(left);
      if (twin.isOver) { assert.equal(other.cycle, found.clash?.cycle, `clash, ${what}`); ends.clash++; return; }
      assert.ok(twin.inStep, what);
      const { b } = worlds.at(machine.engine.cycle);
      assert.deepEqual(FLIPFLOPS.map((name, i) => other.flipflops[i]), FLIPFLOPS.map((name) => b[name] >>> 0), `flip-flops, ${what}`);
      assert.ok(b.ram.every((v, i) => v === other.ram[i]) && b.regs.every((v, i) => v >>> 0 === other.regs[i]), `memory, ${what}`);
      compared++;
    }
    ends[found.stop ? "stopped" : "goes on"]++;
  };
  for (let k = 0; k < 24; k++) go(breakable[roll(breakable.length)], roll(2));
  // A chip whose program counter runs on after it has stopped, and two that come to a clash.
  for (const [name, value] of [["pc.step", 1], ["memctl.ac_n[1]", 0], ["regs.new[23]", 0]]) if (nets.includes(name)) go(nets.indexOf(name), value);
  t.diagnostic(`${JSON.stringify(ends)}, ${compared} moments compared`);
  assert.ok(ends.stopped > 3 && ends["goes on"] > 3);
});
