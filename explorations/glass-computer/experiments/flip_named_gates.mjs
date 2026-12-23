// Tests the answers down to the single gate. An answer to "why is this pixel lit" names the
// gates through which the key press went, and the clock cycle in which each of them mattered.
// If that is true, the pixel should look different when one of these gates gives the opposite
// value in that single cycle. And other gates, flipped in the same cycles, should usually make
// no difference.
//
//   node experiments/flip_named_gates.mjs RUN [QUESTIONS] [FLIPS] [SEED]
//
// RUN is a file of tests/runs/ without .json. QUESTIONS random lit pixels at random moments of
// it, whose answers end at a key press, and for each FLIPS named gates and FLIPS other gates,
// chosen at random. The pixel is looked at in the moment of the question, when the program
// sleeps before the next tick. Results: build/lesions/flips.RUN.json.
//
//   changed   the pixel has another colour
//   same      it has the same colour
//   stopped   the program stopped or did not come to rest, so there is nothing to compare
//
// A pixel can stay the same although the gate did its part: a piece one column further to the
// right may cover the same pixel. So a second thing is counted, `bits`: how many flips changed
// at least one of the bits that this cycle handed on, according to the answer.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { BrokenChip } from "../hw/forced.mjs";
import { RAM_BASE } from "../emu/machine.mjs";
import { chain } from "../why/chain.mjs";
import { FIRST_CYCLE, History } from "../why/history.mjs";
import { isAtRest, screenOf, WIDTH } from "../why/moment.mjs";
import { explainPixel } from "../why/why.mjs";
import { Circuit } from "../why/wires.mjs";

const TICK = 16384;
const EARLIEST = 0.15;                           // no questions about this first part of a run
const at = path => new URL(`../${path}`, import.meta.url);
const json = path => JSON.parse(readFileSync(at(path), "utf8"));
const wasm = path => new WebAssembly.Module(readFileSync(at(path)));

/** Random numbers from a seed (xorshift32), 0 up to but not including n. */
function randomFrom(seed) {
  let v = seed * 0x9E3779B9 >>> 0 || 1;
  return n => { v ^= v << 13; v ^= v >>> 17; v ^= v << 5; return Math.floor((v >>> 0) / 2 ** 32 * n); };
}

function pick(list, n, random) {
  const rest = [...list], out = [];
  while (out.length < n && rest.length > 0) out.push(rest.splice(random(rest.length), 1)[0]);
  return out;
}

function historyOf(run, image) {
  const history = new History(image);
  for (const [cycle, bits] of run.keys) {
    if (cycle > history.cycle) history.advance(cycle - history.cycle);
    history.setKeys(bits);
  }
  history.advance(run.cycles - history.cycle);
  return history;
}

/** The value of a bit that a cycle has left, named like a target of reasons() in why/gates.mjs. */
function bitOf(chip, { ram, register, flipflop, bit }) {
  if (register !== undefined) return chip.regs[register] >>> bit & 1;
  if (flipflop !== undefined) return chip.get(flipflop) >>> bit & 1;
  const offset = 8 * (ram - RAM_BASE) + bit;
  return chip.ram[offset >>> 5] >>> (offset & 31) & 1;
}

/** The recorded run once more, from the state before cycle `from` up to cycle `to`, with one
 *  net at the opposite value during cycle `from` (or with none, if net is null). */
function rerun(chip, history, from, to, net, left = []) {
  let bitsMoved = false;
  chip.free();
  chip.take(history.stateAt(from));
  if (net !== null) {
    chip.settle();
    chip.hold(net, 1 - chip.value(net));
    if (chip.run(1) < 1 || chip.clash) return { stopped: true, bitsMoved: true };
    chip.free();
    const after = new Map(left.map(bit => [bit, bitOf(chip, bit)]));
    chip.take(history.stateAt(from + 1));
    bitsMoved = left.some(bit => bitOf(chip, bit) !== after.get(bit));
    chip.take(history.stateAt(from));            // and once more, to go on from there
    chip.settle();
    chip.hold(net, 1 - chip.value(net));
    chip.run(1);
    chip.free();
    from++;
  }
  let cycle = from;
  while (cycle < to) {
    chip.setKeys(history.keysAt(cycle));
    const until = Math.min(to, history.nextEvent(cycle));
    if (chip.run(until - cycle) < until - cycle || chip.clash) return { stopped: true, bitsMoved };
    cycle = until;
  }
  return { stopped: false, bitsMoved, pc: chip.get("pc"), halted: chip.get("halted"), fault: chip.get("fault"), rom: history.image.rom, ram8: new Uint8Array(chip.ram.buffer, chip.ram.byteOffset, chip.ram.byteLength) };
}

function outcome(world, x, y, colour) {
  if (world.stopped || !isAtRest(world)) return "stopped";
  return screenOf(world)[WIDTH * y + x] === colour ? "same" : "changed";
}

function main(name, questions = 40, flips = 40, seed = 1) {
  const random = randomFrom(seed), run = json(`tests/runs/${name}.json`), image = json(`build/${run.program}.json`);
  const history = historyOf(run, image), table = json("build/gates_forced.json");
  const chip = new BrokenChip(wasm("build/gates_forced.wasm"), table);
  chip.load(image);
  const circuit = new Circuit({ netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") }, image);
  const module = wasm("build/gates.wasm"), all = table.force.flatMap((place, net) => place ? [net] : []);
  const ticks = Math.floor((run.cycles - FIRST_CYCLE) / TICK), results = [];
  let skipped = 0;
  while (results.length < questions) {
    const cycle = FIRST_CYCLE + (Math.ceil(EARLIEST * ticks) + random(Math.floor((1 - EARLIEST) * ticks))) * TICK - 1;
    const machine = history.stateAt(cycle), screen = screenOf(machine), lit = [...screen.keys()].filter(p => screen[p]);
    if (!isAtRest(machine) || lit.length === 0) { skipped++; continue; }
    const pixel = lit[random(lit.length)], x = pixel % WIDTH, y = Math.floor(pixel / WIDTH), story = explainPixel(history, cycle, x, y);
    if (story.steps.at(-1).kind !== "key") { skipped++; continue; }
    const way = chain(history, story, { circuit, module }), colour = screen[pixel];
    const undisturbed = outcome(rerun(chip, history, way.links[0].cycle, cycle, null), x, y, colour);
    if (undisturbed !== "same") throw new Error(`without any flip the pixel ${x}, ${y} at cycle ${cycle} is not as recorded: ${undisturbed}`);
    const named = way.links.flatMap(link => link.nets.filter(net => table.force[net]).map(net => [link.cycle, net]));
    const namedAt = new Map(way.links.map(link => [link.cycle, new Set(link.nets)]));
    const others = Array.from({ length: flips }, () => {
      const [when] = named[random(named.length)];                 // the cycles in the same proportion as the named ones
      for (;;) { const net = all[random(all.length)]; if (!namedAt.get(when).has(net)) return [when, net]; }
    });
    const leftAt = new Map(way.links.map(link => [link.cycle, link.left]));
    const count = list => list.reduce((n, [when, net]) => {
      const world = rerun(chip, history, when, cycle, net, leftAt.get(when));
      n[outcome(world, x, y, colour)]++;
      n.bits += world.bitsMoved ? 1 : 0;
      return n;
    }, { changed: 0, same: 0, stopped: 0, bits: 0 });
    const result = { cycle, x, y, colour, answer: story.answer, cycles: way.cycles, instructions: way.instructions, gates: way.gates, namedFlips: named.length, named: count(pick(named, flips, random)), others: count(others) };
    results.push(result);
    console.error(`${results.length}: ${JSON.stringify(result.named)} ${JSON.stringify(result.others)} ${story.answer}`);
  }
  const sum = group => results.reduce((n, r) => { for (const k in n) n[k] += r[group][k]; return n; }, { changed: 0, same: 0, stopped: 0, bits: 0 });
  const total = { run: name, seed, questions, flips, skipped, named: sum("named"), others: sum("others") };
  mkdirSync(at("build/lesions"), { recursive: true });
  writeFileSync(at(`build/lesions/flips.${name}.json`), JSON.stringify({ ...total, results }, null, 1));
  console.log(JSON.stringify(total));
}

const [name, ...numbers] = process.argv.slice(2);
if (!name) throw new Error("usage: flip_named_gates.mjs RUN [QUESTIONS] [FLIPS] [SEED]");
main(name, ...numbers.map(Number));
