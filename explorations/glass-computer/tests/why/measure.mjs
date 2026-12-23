// How large are the answers of gates.mjs and chain.mjs, and how long do they and the two
// worlds take? Prints tables.
//
//     node tests/why/measure.mjs sizes|chains|speed [file.pane]
//
// The program is tests/why/squares.pane if none is named. Somebody plays it at random.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { chain } from "../../why/chain.mjs";
import { reasons } from "../../why/gates.mjs";
import { presses } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { explainPixel } from "../../why/why.mjs";
import { Circuit, Wires } from "../../why/wires.mjs";
import { Worlds } from "../../why/worlds.mjs";
import { awake, chipWith } from "./chip.mjs";
import { json, playedAtRandom, program, randomFrom, ROOT } from "./play.mjs";

const [, , what, file = "tests/why/squares.pane"] = process.argv;
const RAM = 0x20000, SCREEN_BYTES = 4608, WIDTH = 128, SECOND = 2 ** 20;
const SECONDS = 30;                              // of play
const history = playedAtRandom(program(file), SECONDS, 1), random = randomFrom(11);
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));
const wires = chipWith(history.image), { circuit } = wires, chip = { circuit, module };
const chipHas = { gates: circuit.netlist.cells.length, transistors: circuit.transistors };

function table(title, rows) {
  console.log(`\n${title}`);
  const at = (list, share) => list[Math.round(share * (list.length - 1))], round = x => x >= 100 ? Math.round(x) : Number(x.toFixed(2));
  console.table(Object.fromEntries(Object.entries(rows).map(([name, values]) => {
    const list = values.toSorted((a, b) => a - b), sum = list.reduce((a, b) => a + b, 0);
    return [name, { least: round(list[0]), median: round(at(list, 0.5)), "9 of 10": round(at(list, 0.9)), most: round(list.at(-1)), mean: round(sum / list.length) }];
  })));
}

const add = (rows, name, value) => (rows[name] ??= []).push(value);

/** Loads the state of a random cycle that stores something in the screen. Returns the machine
 *  in this state and one of the bits that are written. */
function pixelStore() {
  for (;;) {
    const machine = awake(history, random);
    while (machine.run(1) && !(/^s[bhw] /.test(history.image.asm[machine.pc / 4])));
    if (machine.halted) continue;
    wires.load(machine);
    const columns = Array.from({ length: circuit.ram.cols }, (_, c) => c).filter(c => wires.writes(c)), bit = columns[Math.floor(random() * columns.length)];
    const address = wires.openRow * circuit.ram.cols / 8 + (bit >> 3);
    if (columns.length > 0 && address < SCREEN_BYTES) return { machine, target: { ram: RAM + address, bit: bit & 7 } };
  }
}

function storyOfLitPixel() {
  for (;;) {
    const cycle = Math.floor((0.1 + 0.9 * random()) * history.cycle), screen = screenOf(history.stateAt(cycle)), p = Math.floor(random() * screen.length);
    if (screen[p] !== 0) return explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH));
  }
}

const measures = {
  /** What decides one bit of a pixel in the cycle that stores it? */
  sizes() {
    const N = 200, gates = {}, fets = {}, nets = {}, ends = {};
    for (let i = 0; i < N; i++) {
      const { nets: found, cells, ends: bits } = reasons(wires, [pixelStore().target]), good = found.filter(n => !n.quiet), on = list => new Set(list.flatMap(n => n.on)).size;
      const kinds = { all: () => true, value: n => n.role !== "place", place: n => n.role !== "value", "same for every run": n => n.fixed, "depend on data": n => !n.fixed };
      for (const [kind, isIt] of Object.entries(kinds)) {
        add(gates, kind, cells.filter(c => !c.quiet && isIt(c)).length);
        add(fets, kind, on(good.filter(isIt)));
        add(nets, kind, good.filter(isIt).length);
      }
      add(gates, "quiet, on top", cells.filter(c => c.quiet).length);
      add(fets, "quiet, on top", on(found.filter(n => n.quiet)));
      add(nets, "quiet, on top", found.length - good.length);
      const goodEnds = bits.filter(({ places }) => places.some(p => !found[p].quiet));
      for (const kind of ["flipflop", "register", "ram", "pad"]) add(ends, kind, goodEnds.filter(e => e.kind === kind).length);
    }
    console.log(`${file}: ${N} random bits of pixels, each in the cycle that stored it. The chip has ${chipHas.gates} gates and ${chipHas.transistors} transistors.`);
    table("gates", gates);
    table("conducting transistors, with those in the memory blocks", fets);
    table("wires", nets);
    table("bits of the state where it ends", ends);
  },

  /** From the key to the pixel. */
  chains() {
    const N = 40, rows = {}, ends = {};
    for (let n = 0; n < N; n++) {
      const story = storyOfLitPixel(), { kind } = story.steps.at(-1);
      ends[kind] = (ends[kind] ?? 0) + 1;
      if (kind !== "key") continue;
      const found = chain(history, story, chip);
      for (const name of ["instructions", "gates", "transistors"]) add(rows, name, found[name]);
      add(rows, "seconds", found.cycles / SECOND);
      add(rows, "steps of the story", story.steps.length);
    }
    console.log(`${file}: ${N} random lit pixels. Their stories end with ${JSON.stringify(ends)}.`);
    table("from the key to the pixel", rows);
  },

  /** Milliseconds of processor time. Other work on the same machine makes them longer, but by less than the time on the clock. */
  speed() {
    const rows = {}, clock = {}, list = presses(history);
    const time = (name, work) => {
      const start = performance.now(), before = process.cpuUsage(), result = work(), { user, system } = process.cpuUsage(before);
      add(rows, name, (user + system) / 1000);
      add(clock, name, performance.now() - start);
      return result;
    };
    const parts = { netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") };
    for (let i = 0; i < 5; i++) time("new Circuit", () => new Circuit(parts, history.image));
    for (let i = 0; i < 5; i++) time("new Wires", () => new Wires(circuit, module));
    for (let i = 0; i < 60; i++) {
      const { machine, target } = pixelStore();
      time("Wires.loadOutside, a thousand times", () => { for (let k = 0; k < 1000; k++) wires.loadOutside(machine); });
      time("Wires.load", () => wires.load(machine));
      time("Wires.edge", () => wires.edge());
      time("reasons for a pixel bit", () => reasons(wires, [target]));
    }
    for (let i = 0; i < 40; i++) {
      const press = list[Math.floor(random() * list.length)], worlds = new Worlds(history, { press }, chip);
      time("Worlds.firsts", () => worlds.firsts());
      time("Worlds.curve", () => worlds.curve());
      time("Worlds.reunion", () => worlds.reunion());
      time("Worlds.tick", () => worlds.tick(press.down + 2));
      const both = worlds.at(press.down + 2);
      time("Both.nets", () => both.nets());
    }
    for (let i = 0; i < 10; i++) {
      const story = storyOfLitPixel(), { links } = time("chain", () => chain(history, story, chip));
      for (const list of [rows, clock]) add(list, "chain, for each cycle on the way", list.chain.at(-1) / links.length);
    }
    console.log(`${file}: ${SECONDS} seconds of play, ${list.length} presses. Node ${process.version}. Milliseconds. The first ones include compiling the code.`);
    table("processor time", rows);
    table("time on the clock", clock);
  },
};

if (!measures[what]) throw new Error(`what to measure? One of ${Object.keys(measures).join(", ")}`);
measures[what]();
