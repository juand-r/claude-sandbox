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
import { compile } from "../../lang/pane.mjs";
import { chain } from "../../why/chain.mjs";
import { reasons } from "../../why/gates.mjs";
import { History } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { explainPixel, explainVariable } from "../../why/why.mjs";
import { chipWith } from "./chip.mjs";
import { GAMES, json, played, program, randomFrom, ROOT } from "./play.mjs";

const TICK = 16384, RAM = 0x20000, WIDTH = 128, HEIGHT = 144;
const PIXELS = 6, VARIABLES = 2;                             // so many questions about each game
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));
const { cells, macros } = json("build/netlist.json");

/** A story that has been asked for, with everything to check it. */
function told(history, story) {
  const { circuit } = chipWith(history.image);
  return { history, story, found: chain(history, story, { circuit, module }) };
}

/** Stories about pixels and variables at random moments, and all their side branches. Most of
 *  the pixels are lit. */
function randomStories(file, i) {
  const history = played(file, 20, 5 + i), random = randomFrom(71), list = [];
  const variables = history.image.debug.globals.filter(({ name }) => name !== "screen"), below = n => Math.floor(random() * n);
  for (let asked = 0; asked < PIXELS + VARIABLES;) {
    const cycle = Math.floor((0.1 + 0.9 * random()) * history.cycle);
    let story;
    if (asked < PIXELS) {
      const screen = screenOf(history.stateAt(cycle)), p = below(screen.length);
      if (screen[p] === 0 && random() < 0.98) continue;
      story = explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH));
    } else {
      const { name, array, count } = variables[below(variables.length)];
      story = explainVariable(history, cycle, name, array ? below(count) : null);
    }
    if (story.steps[0].pc === null) continue;
    asked++;
    for (const { steps } of [story, ...story.branches]) {
      list.push(told(history, { ...story, steps }));
      assert.ok(list.at(-1).found, `${file}, cycle ${cycle}, ${JSON.stringify(story.subject)}: the way does not lead to the end`);
    }
  }
  return list;
}

/** The story of a dash in the first line of the screen. `body` is what the program does in
 *  every tick, dash the number of the dash. The right key goes down after three ticks, or
 *  others: keys has the pads from there on, tick by tick. */
function storyOf(body, dash, keys = [2, 2]) {
  const history = new History(compile(`
var factor = 37
var divisor = 11
fun leaf(n):
    return n + divisor
fun main():
    while 1:
        sleep()
        ${body.join("\n        ")}
`, { name: "small" }));
  history.advance(3 * TICK);
  for (const bits of keys) {
    history.setKeys(bits);
    history.advance(TICK);
  }
  return told(history, explainPixel(history, history.cycle, 8 * dash, 0));
}

// title.pane has loops that wait for a key.
const games = [...GAMES, "tests/why/title.pane"].map((file, i) => ({ file, stories: randomStories(file, i) }));
games.push({ file: "a multiplication and a division", stories: [storyOf(["x = (KEYS & 3) * factor", "screen[x % divisor] = 0x5555"], 2 * 37 % 11)] });
games.push({ file: "choices inside a statement", stories: [
  storyOf(["both = KEYS & 2 and factor", "screen[2 + both] = 0x5555"], 3),
  storyOf(["any = KEYS & 2 or divisor < 5", "screen[2 + any] = 0x5555"], 3),              // here the number is older than the choice
  storyOf(["screen[(KEYS & 2 and factor > 5) + (KEYS & 1 or divisor < 5) + 6] = 0x5555"], 7),
] });
// The `break` is a jump to the next instruction. The way must not end there.
games.push({ file: "a loop that a key ends", stories: [storyOf(["while 1:", "    sleep()", "    if KEYS & 2:", "        break", "screen[3] = 0x5555"], 3)] });
const others = [..."abcdefghij"];                            // so many variables that the registers are not enough
games.push({ file: "a number on the stack", stories: [storyOf(["k = KEYS & 2", ...others.map((v, i) => `${v} = leaf(${i})`), "screen[2 + k] = 0x5555", `factor = ${others.join(" ^ ")}`], 4)] });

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

/** What would a register hold in cycle `to` if the branch of cycle `from` had gone the other
 *  way? "another number", "the same from elsewhere" if another instruction would have written
 *  it, or "the same". */
function onOtherWay(history, from, to, register) {
  const { imm, format } = codeOf(history.image)[history.stateAt(from).pc / 4], real = history.stateAt(to), machine = history.stateAt(from), at = machine.pc / 4;
  assert.equal(format, "B");
  machine.run(1);
  machine.pc = machine.pc === 4 * (at + 1) ? 4 * at + imm : 4 * (at + 1);
  let isWritten = false;
  const hasMet = walk(history, machine, from + TICK, (m, { rd, format }, place, depth) => {
    if (depth === 0 && 4 * place === real.pc) return true;
    isWritten ||= rd === register && format !== "S" && format !== "B";
    return false;
  }, () => machine.keys);
  assert.ok(hasMet, "the other way does not come here");
  return machine.regs[register] !== real.regs[register] ? "another number" : isWritten ? "the same from elsewhere" : "the same";
}

const nameOf = ({ register, ram, address = ram, flipflop, name = flipflop, bit }) => `${register ?? address ?? name} ${bit}`;

test("what one cycle left is what a later one took over", t => {
  for (const { file, stories } of games) {
    const count = { stories: 0, cycles: 0, registers: 0, memory: 0, places: 0, choices: 0 };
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
        const done = new Set();
        for (const { from, ...bit } of link.took) {
          const isPlace = bit.kind === "flipflop" && bit.name === "pc", what = `${about}, cycle ${link.cycle}: ${JSON.stringify(bit)}`;
          if (j === 0) {
            assert.equal(from, null);
            continue;
          }
          const earlier = links.slice(0, j).find(({ cycle }) => cycle === from), isFork = earlier?.left.some(b => b.flipflop === "pc");
          assert.ok(isFork || earlier?.left.some(b => nameOf(b) === nameOf(bit)), `${what} came from nowhere`);
          const name = `${isPlace ? "place" : bit.kind === "register" ? `register ${bit.register}` : nameOf(bit)} ${from}`;
          if (done.has(name) || bit.kind === "flipflop" && !isPlace) continue;
          done.add(name);
          const isGood = isPlace ? letItRun(history, from, link.cycle) : isFork ? isChosen(history, from, link.cycle, bit.register) : isKept(history, bit, from, link.cycle);
          assert.ok(isGood, `${what} is not what cycle ${from} had left`);
          count[isPlace ? "places" : isFork ? "choices" : bit.kind === "register" ? "registers" : "memory"]++;
        }
        // Everything on the way was of use.
        if (link !== last) assert.ok(links.some(({ took }) => took.some(({ from }) => from === link.cycle)), `${about}: nobody needed cycle ${link.cycle}`);
      }
      count.stories++;
      count.cycles += links.length;
    }
    t.diagnostic(`${file}: ${JSON.stringify(count)}`);
    const special = { "choices inside a statement": "choices", "a number on the stack": "memory" }[file];
    assert.ok(!special || count[special] > 0, `no story of "${file}" has what it is here for`);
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

/** The small game with a key held from the middle of one tick to that of another, and then nothing more until the end. */
function squaresWith(key, down, up, end) {
  const history = new History(program("tests/why/squares.pane")), middle = 5000;
  history.advance(down * TICK + middle);
  history.setKeys(1 << key);
  history.advance((up - down) * TICK);
  history.setKeys(0);
  history.advance((end - up) * TICK);
  return history;
}

/** The lines of the source on the way to a pixel in the left square of the bar, which must be
 *  in the first line of squares. row: of the pixels of this square. */
function linesTo(history, column, row) {
  const machine = history.stateAt(history.cycle), { globals, line, source } = history.image.debug, lines = source.split("\n");
  const valueOf = variable => machine.ram[globals.find(({ name }) => name === variable).addr - RAM >> 2];
  assert.deepEqual([valueOf("column"), valueOf("line")], [column, 0]);
  const { found } = told(history, explainPixel(history, history.cycle, 8 * (5 + column) + 3, row));
  const passed = found.links.filter(({ at }) => at !== null).map(({ at }) => lines[line[at] - 1].replace(/#.*/, "").trim());
  // At the head of a function numbers are only put in place.
  return passed.filter((text, i) => !text.startsWith("fun ") && (text !== passed[i - 1] || text === "place += ROW"));
}

test("the way of a left press through the small game", () => {
  const history = squaresWith(0, 10, 13, 18);
  for (const row of [0, 3, 6]) {
    assert.deepEqual(linesTo(history, 1, row), [
      "keys = KEYS", "play(keys)", "pressed = keys & ~old_keys", "if pressed & 1 or (again and keys & 1):", "try_move(-1, 0, turned)", "column = column + dx",
      "square(column, line, colour)", "place = y * SQUARE + LEFT + x", ...Array(row).fill("place += ROW"), "screen[place] = colour",
    ]);
  }
});

test("a held key goes another way when it repeats", () => {
  // The bar moves twice: when the key goes down, and once more some ticks later. The second
  // move does not go through `pressed`.
  assert.deepEqual(linesTo(squaresWith(1, 2, 20, 21), 4, 0), [
    "keys = KEYS", "play(keys)", "if pressed & 2 or (again and keys & 2):", "try_move(1, 0, turned)", "column = column + dx",
    "square(column, line, colour)", "place = y * SQUARE + LEFT + x", "screen[place] = colour",
  ]);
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

  // Two keys are down, and each alone would do. The story names both. Which of the two bits
  // the gates take for their reason depends on which side of the | it stands.
  const both = ["a | b", "b | a"].map(sum => storyOf(["a = KEYS & 1", "b = KEYS >> 1 & 1", `x = ${sum}`, "screen[2 + x] = 0x5555"], 3, [1, 3, 3]));
  assert.ok(both.every(({ story }) => story.either !== null));
  assert.deepEqual(both.map(({ found }) => found === null).sort(), [false, true]);
});
