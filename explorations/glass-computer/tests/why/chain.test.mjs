// why/chain.mjs: did the press really go this way through the machine?
//
//     node --test tests/why/chain.test.mjs
//
// chain() finds its way with graph.mjs. Here every step of it is tried out on the machine
// itself, without that module. What one cycle left must still be there when a later one takes
// it over. And an instruction that ran because of a branch must not run if that branch goes
// the other way.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { decode } from "../../emu/machine.mjs";
import { chain } from "../../why/chain.mjs";
import { reasons } from "../../why/gates.mjs";
import { History } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { explainPixel, explainVariable } from "../../why/why.mjs";
import { chipWith } from "./chip.mjs";
import { GAMES, json, playedAtRandom, program, randomFrom, ROOT } from "./play.mjs";

const TICK = 16384, RAM = 0x20000, WIDTH = 128, HEIGHT = 144;
const PIXELS = 8, VARIABLES = 4;                             // so many stories of each game
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));
const { cells, macros } = json("build/netlist.json");

/** A story that has been asked for, with everything to check it. */
function told(history, story) {
  const { circuit } = chipWith(history.image);
  return { history, story, found: chain(history, story, { circuit, module }) };
}

/** Stories about pixels and variables at random moments. Most of the pixels are lit. */
function randomStories(file, i) {
  const history = playedAtRandom(program(file), 20, 5 + i), random = randomFrom(71), list = [];
  const variables = history.image.debug.globals.filter(({ name }) => name !== "screen"), below = n => Math.floor(random() * n);
  while (list.length < PIXELS + VARIABLES) {
    const cycle = Math.floor((0.1 + 0.9 * random()) * history.cycle);
    let story;
    if (list.length < PIXELS) {
      const screen = screenOf(history.stateAt(cycle)), p = below(screen.length);
      if (screen[p] === 0 && random() < 0.98) continue;
      story = explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH));
    } else {
      const { name, array, count } = variables[below(variables.length)];
      story = explainVariable(history, cycle, name, array ? below(count) : null);
    }
    if (story.steps[0].pc !== null) list.push(told(history, story));
  }
  return list;
}

const games = GAMES.map((file, i) => ({ file, stories: randomStories(file, i) }));

// ---------------------------------------------------------------- one step from cycle to cycle

const codes = new WeakMap();
function codeOf(image) {
  if (!codes.has(image)) codes.set(image, image.rom.map(decode));
  return codes.get(image);
}

/** Lets a machine run and calls visit(machine, instruction, place, depth) before every
 *  instruction, until it returns true. depth counts the calls since the beginning. A sleep
 *  is visited once. Returns what visit() returned, or false if the program stops or cycle `end` comes. */
function walk(history, machine, end, visit, keys = undefined) {
  const code = codeOf(history.image);
  for (let depth = 0; machine.cycle < end && !machine.halted;) {
    const at = machine.pc / 4, ins = code[at];
    if (visit(machine, ins, at, depth)) return true;
    if (ins.name === "jal" && ins.rd > 0) depth++;
    if (ins.name === "jalr") depth--;
    history.follow(machine, Math.min(end, ins.name === "wfi" ? machine.cycle + TICK - machine.time % TICK : machine.cycle + 1), keys);
  }
  return false;
}

/** Is a register or a bit of the RAM still what one cycle had left when a later one begins? */
function isKept(history, { register, address, bit }, from, to) {
  const machine = history.stateAt(from + 1), look = () => machine.ram8[address - RAM] >>> bit & 1, before = register === undefined ? look() : null;
  return !walk(history, machine, to, (_, { rd, format }) => register === undefined ? look() !== before : rd === register && format !== "S" && format !== "B")
    && (register !== undefined || look() === before);
}

/** Did the instruction of cycle `to` run because of that of cycle `from`, a branch, a call or a sleep? */
function letItRun(history, from, to) {
  const code = codeOf(history.image), start = history.stateAt(from), at = start.pc / 4, { name, imm, format } = code[at];
  const target = history.stateAt(to).pc / 4, inBetween = [];
  let depth = 0;
  walk(history, history.stateAt(from), to + 1, (machine, ins, place, d) => { inBetween.push([place, d, ins.name]); depth = d; });
  const between = inBetween.slice(1, -1);
  if (name === "wfi") return between.every(([, , other]) => other !== "wfi");
  if (name === "jal") return depth === 1 && between.every(([, d]) => d >= 1);           // still in the function that was called
  assert.equal(format, "B", `${name} leads nowhere`);
  if (between.some(([place, d]) => place === at && d === 0)) return false;             // it was decided again later
  const machine = history.stateAt(from);
  machine.run(1);
  machine.pc = machine.pc === 4 * (at + 1) ? 4 * at + imm : 4 * (at + 1);
  const other = { pads: machine.keys }, isOver = (_, ins, place, d) => (place === at && d === 0) || d < Math.min(0, depth);
  let ran = false;
  const ended = walk(history, machine, from + 200 * TICK, (m, ins, place, d) => {
    if (isOver(m, ins, place, d)) return true;
    ran ||= place === target && d === depth;
    return ran;
  }, () => other.pads);
  assert.ok(ended || machine.halted, `the other way of the branch in cycle ${from} has no end`);
  return !ran;
}

const nameOf = ({ register, ram, address = ram, flipflop, name = flipflop, bit }) => `${register ?? address ?? name} ${bit}`;

test("what one cycle left is what a later one took over", t => {
  for (const { file, stories } of games) {
    const count = { stories: 0, cycles: 0, registers: 0, memory: 0, places: 0 };
    for (const { history, story, found } of stories) {
      const { links } = found, { subject } = story, about = `${story.question} (cycle ${story.cycle}, ${JSON.stringify(subject)})`, { press } = story.steps.at(-1);
      if (press) {
        assert.deepEqual(links[0].took.map(({ name }) => name), [`key[${press.key}]`], about);
        assert.deepEqual(links.slice(0, 3).map(({ cycle, at }) => [cycle, at === null]), [[press.down, true], [press.down + 1, true], [story.steps.at(-1).seen, false]], about);
      }
      const last = links.at(-1), { globals } = history.image.debug;
      assert.equal(last.cycle, story.steps[0].cycle, about);
      const { addr, elem } = globals.find(({ name }) => name === (subject.name ?? "screen")), { x, y, index } = subject;
      const asked = subject.name ? ({ ram }) => ram >= addr + elem * index && ram < addr + elem * (index + 1) : ({ ram, bit }) => ram === addr + 32 * y + (x >> 2) && bit >> 1 === (x & 3);
      assert.ok(last.left.length > 0 && last.left.every(asked), about);

      for (const [j, link] of links.entries()) {
        if (j === 0) continue;
        const done = new Set();
        for (const bit of link.took) {
          const isPlace = bit.kind === "flipflop" && bit.name === "pc", isIt = isPlace ? b => b.flipflop === "pc" : b => nameOf(b) === nameOf(bit);
          const from = links.slice(0, j).findLast(({ left }) => left.some(isIt)), what = `${about}, cycle ${link.cycle}: ${JSON.stringify(bit)}`;
          assert.ok(from, `${what} came from nowhere`);
          const name = isPlace ? "place" : bit.kind === "register" ? `register ${bit.register}` : nameOf(bit);
          if (done.has(name) || bit.kind === "flipflop" && !isPlace) continue;
          done.add(name);
          assert.ok(isPlace ? letItRun(history, from.cycle, link.cycle) : isKept(history, bit, from.cycle, link.cycle), `${what} is not what cycle ${from.cycle} had left`);
          count[isPlace ? "places" : bit.kind === "register" ? "registers" : "memory"]++;
        }
        // Everything on the way was of use.
        if (link !== last) assert.ok(links.slice(j + 1).some(({ took }) => took.some(b => link.left.some(l => l.flipflop === "pc" ? b.name === "pc" : nameOf(l) === nameOf(b)))), `${about}, cycle ${link.cycle}`);
      }
      count.stories++;
      count.cycles += links.length;
    }
    t.diagnostic(`${file}: ${JSON.stringify(count)}`);
  }
});

test("the wires, gates and transistors on the way", t => {
  // Which gates touch a wire, by the netlist alone. Some wires come out of a memory block.
  const pinsOf = cells.map(([, , pins]) => pins), fromBlocks = new Set(macros.flatMap(({ pins }) => Object.values(pins)));
  for (const { file, stories } of games) {
    const checked = { cycles: 0, nets: 0 };
    for (const { history, found: { links, instructions, gates, transistors, cycles } } of stories.slice(0, 4)) {
      const wires = chipWith(history.image), { circuit } = wires, all = { gates: new Set(), transistors: new Set() };
      for (const link of links) {
        const { nets, targets } = reasons(wires.load(history.stateAt(link.cycle)), link.left), took = new Set(link.took.map(nameOf));
        // A net is on the way if one of its good reasons is, or if it is a bit that came from the press.
        const isOnWay = nets.map(() => null), look = i => isOnWay[i] ??= !nets[i].quiet && (nets[i].needs.length > 0 ? nets[i].needs.some(look) : took.has(nameOf(circuit.bitAt(nets[i].net))));
        assert.ok(targets.every(look), "the press reached every bit that was left");
        const onWay = nets.filter((_, i) => look(i));
        assert.deepEqual(new Set(onWay.map(({ net }) => net)), new Set(link.nets));
        for (const { net, needs } of onWay) {
          if (needs.length === 0 || net >= circuit.cellNet[0] || fromBlocks.has(net)) continue;
          assert.ok(link.gates.some(cell => pinsOf[cell].includes(net)), `no gate on the way holds ${circuit.name(net)}`);
        }
        for (const cell of link.gates) assert.ok(link.nets.some(net => pinsOf[cell].includes(net) || net >= circuit.cellNet[cell] && net < circuit.cellNet[cell + 1]), `${cells[cell][0]} holds no wire on the way`);
        const values = [wires.values, wires.edge()];
        for (const fet of link.transistors) assert.ok(values.some(v => v[circuit.gate[fet]] !== circuit.isP[fet]), "it conducts");
        for (const name of ["gates", "transistors"]) for (const n of link[name]) all[name].add(n);
        checked.cycles++;
        checked.nets += onWay.length;
      }
      assert.deepEqual({ instructions, gates, transistors, cycles }, { instructions: links.filter(({ at }) => at !== null).length, gates: all.gates.size, transistors: all.transistors.size, cycles: links.at(-1).cycle + 1 - links[0].cycle });
    }
    t.diagnostic(`${file}: ${JSON.stringify(checked)}`);
  }
});

// ---------------------------------------------------------------- stories that are known

/** The lines of the source on a way, without repeats of the same line. */
function linesOf(history, { links }) {
  const { line } = history.image.debug;
  return links.filter(({ at }) => at !== null).map(({ at }) => line[at]).filter((n, i, list) => n !== list[i - 1]);
}

test("the way of a left press through the small game", () => {
  const history = new History(program("tests/why/squares.pane")), { source } = history.image.debug, lines = source.split("\n");
  history.advance(10 * TICK + 5000);
  history.setKeys(1);
  history.advance(3 * TICK);
  history.setKeys(0);
  history.advance(5 * TICK);                                  // the bar has not fallen yet
  const machine = history.stateAt(history.cycle), screen = screenOf(machine);
  const { addr } = history.image.debug.globals.find(({ name }) => name === "column"), column = machine.ram[addr - RAM >> 2];
  assert.equal(column, 1);
  for (let row = 0; row < 7; row++) {
    const [x, y] = [8 * (5 + column) + 3, row];                // in the left square of the bar, which is in the first line of squares
    assert.notEqual(screen[WIDTH * y + x], 0);
    const { found } = told(history, explainPixel(history, history.cycle, x, y));
    const heads = found.links.filter(({ at }) => at !== null && /^fun /.test(lines[history.image.debug.line[at] - 1])).length;      // arguments put in place
    assert.deepEqual(linesOf(history, found).map(n => lines[n - 1].replace(/#.*/, "").trim()).filter(line => !line.startsWith("fun ")), [
      "keys = KEYS", "play(keys)", "pressed = keys & ~old_keys", "if pressed & 1 or (again and keys & 1):", "try_move(-1, 0, turned)", "column = column + dx",
      "square(column, line, colour)", "place = y * SQUARE + LEFT + x", ...row > 0 ? ["place += ROW"] : [], "screen[place] = colour",
    ]);
    const rounds = found.links.filter(({ at }) => at !== null && lines[history.image.debug.line[at] - 1].includes("place += ROW")).length;
    assert.equal(rounds, row, "one more for every row of pixels");
    assert.equal(found.instructions - heads - rounds, 13);
  }
});

test("stories without a key, about variables, and about nothing", () => {
  const history = new History(program("tests/why/squares.pane"));
  history.advance(30 * TICK);                                 // the bar has fallen once by itself
  const { circuit } = chipWith(history.image), ask = story => chain(history, story, { circuit, module });

  // Nothing was ever painted in the lower right corner.
  assert.equal(ask(explainPixel(history, history.cycle, WIDTH - 1, HEIGHT - 1)), null);

  const line = explainVariable(history, history.cycle, "line"), found = ask(line), bits = found.links.at(-1).left;
  const { addr } = history.image.debug.globals.find(({ name }) => name === "line");
  assert.notEqual(line.steps.at(-1).kind, "key");
  assert.ok(found.links.every(({ at }) => at !== null) && found.instructions === found.links.length);
  assert.ok(bits.length > 0 && bits.every(({ ram, bit }) => ram >= addr && ram < addr + 4 && bit < 8));
  assert.equal(found.links.at(-1).cycle, line.steps[0].cycle);
  assert.equal(found.cycles, found.links.at(-1).cycle - found.links[0].cycle + 1);
});
