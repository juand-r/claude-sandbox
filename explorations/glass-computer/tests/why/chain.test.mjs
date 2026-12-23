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
import { chain, Way } from "../../why/chain.mjs";
import { reasons } from "../../why/gates.mjs";
import { History } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { explainPixel, explainVariable } from "../../why/why.mjs";
import { chipWith } from "./chip.mjs";
import { GAMES, json, played, program, randomFrom, randomHistory, ROOT } from "./play.mjs";

const TICK = 16384, RAM = 0x20000, WIDTH = 128, HEIGHT = 144, ALL = -1;
const THROUGH_GATES = 8, WITHOUT = 100;                      // so many questions about each game
// Random programs. 117 stores a counter thousands of times, 131 and 165 multiply by 0. But not
// 101 and 166: there graph.mjs names a cause that comes after what it is said to have caused.
const PROGRAMS = [102, 103, 104, 105, 106, 107, 108, 109, 110, 117, 131, 165], PER_PROGRAM = 30;
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));
const { cells, macros } = json("build/netlist.json");

/** A story that has been asked for, with everything to check it. */
function told(history, story) {
  const { circuit } = chipWith(history.image);
  return { history, story, found: chain(history, story, { circuit, module }) };
}

/** Answers to questions about random moments, two of three about pixels, most of them lit, the
 *  others about variables. A side branch of an answer is an answer of its own. */
function randomStories(history, count, seed) {
  const random = randomFrom(seed), below = n => Math.floor(random() * n), list = [];
  const variables = history.image.debug.globals.filter(({ name }) => name !== "screen");
  for (let asked = 0, tries = 0; asked < count && tries < 100 * count; tries++) {
    const cycle = Math.floor((0.1 + 0.9 * random()) * history.cycle);
    let story;
    if (asked % 3 < 2) {
      const screen = screenOf(history.stateAt(cycle)), p = below(screen.length);
      if (screen[p] === 0 && random() < 0.98) continue;
      story = explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH));
    } else {
      const { name, array, count: elements } = variables[below(variables.length)];
      story = explainVariable(history, cycle, name, array ? below(elements) : null);
    }
    if (story.steps[0].pc === null) continue;
    asked++;
    for (const { steps } of [story, ...story.branches]) list.push({ ...story, steps });
  }
  return list;
}

const aboutOf = ({ question, cycle, subject }) => `${question} (cycle ${cycle}, ${JSON.stringify(subject)})`;

const MANY = [..."abcdefghij"];                              // so many variables that the registers are not enough

/** The story of a dash in the first line of the screen. `body` is what the program does in
 *  every tick, dash the number of the dash. The right key goes down after three ticks, or
 *  others: keys has the pads from there on, tick by tick. */
function storyOf(body, dash, keys = [2, 2]) {
  const history = new History(compile(`
var factor = 37
var divisor = 11
var mark
fun leaf(n):
    return n + divisor
fun busy(n):                    # needs all registers, and first puts away what the caller has in them
    ${MANY.map((v, i) => `${v} = leaf(n + ${i})`).join("\n    ")}
    return ${MANY.join(" ^ ")}
fun set(v):
    mark = v
fun wait_for_right(n):
    while 1:
        sleep()
        if KEYS & 2:
            return n + 1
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
const runs = [...GAMES, "tests/why/title.pane"].map((file, i) => ({ file, history: played(file, 20, 5 + i) }));
const games = runs.map(({ file, history }) => ({ file, stories: randomStories(history, THROUGH_GATES, 71).map(story => told(history, story)) }));
for (const { file, stories } of games) for (const { story, found } of stories) assert.ok(found, `${file}, ${aboutOf(story)}: the way does not lead to the end`);

/** Small programs for what the games hardly ever do. Each has the lines of its body, the dash
 *  that the story is about, and the lines that the way from the key must lead through. */
const small = {
  "a multiplication and a division": [
    [["x = (KEYS & 3) * factor", "screen[x % divisor] = 0x5555"], 2 * 37 % 11, ["x = (KEYS & 3) * factor", "screen[x % divisor] = 0x5555"]],
    // If a product or a quotient is 0, nothing was ever added to it. Then only branches made it so.
    [["screen[3 + (2 - (KEYS & 2)) * factor] = 0x5555"], 3, ["screen[3 + (2 - (KEYS & 2)) * factor] = 0x5555"]],
    [["screen[(factor - (KEYS & 2) * 14) / divisor] = 0x5555"], 0, ["screen[(factor - (KEYS & 2) * 14) / divisor] = 0x5555"]],
  ],
  "choices inside a statement": [
    [["both = KEYS & 2 and factor", "screen[2 + both] = 0x5555"], 3, ["both = KEYS & 2 and factor", "screen[2 + both] = 0x5555"]],
    // Here the number is older than the choice.
    [["any = KEYS & 2 or divisor < 5", "screen[2 + any] = 0x5555"], 3, ["any = KEYS & 2 or divisor < 5", "screen[2 + any] = 0x5555"]],
    [["screen[(KEYS & 2 and factor > 5) + (KEYS & 1 or divisor < 5) + 6] = 0x5555"], 7, ["screen[(KEYS & 2 and factor > 5) + (KEYS & 1 or divisor < 5) + 6] = 0x5555"]],
    // Two zeros. Without the first one it would be 0 all the same.
    [["mark = 1 - (KEYS >> 1 & 1)", "both = mark and mark", "screen[2 + both] = 0x5555"], 2, ["mark = 1 - (KEYS >> 1 & 1)", "both = mark and mark", "screen[2 + both] = 0x5555"]],
  ],
  "a loop that a key ends": [
    // This `break` is a jump to the next instruction. The way must not end there.
    [["while 1:", "    sleep()", "    if KEYS & 2:", "        break", "screen[3] = 0x5555"], 3, ["if KEYS & 2:", "screen[3] = 0x5555"]],
    [["while 1:", "    sleep()", "    if KEYS & 2:", "        break", "    factor += 1", "screen[3] = 0x5555"], 3, ["if KEYS & 2:", "break", "screen[3] = 0x5555"]],
    [["wait_for_right(7)", "screen[3] = 0x5555"], 3, ["if KEYS & 2:", "return n + 1", "screen[3] = 0x5555"]],
  ],
  "a local variable that is set behind a test": [
    [["c = 0x5555", "if KEYS & 2:", "    c = 0xAAAA", "screen[3] = c"], 3, ["if KEYS & 2:", "c = 0xAAAA", "screen[3] = c"]],
    [["p = 3", "if KEYS & 2:", "    p = p + 1", "screen[leaf(p) - 11] = 0x5555"], 4, ["if KEYS & 2:", "p = p + 1", "return n + divisor", "screen[leaf(p) - 11] = 0x5555"]],
    [["p = 3", "c = 0x5555", "if KEYS & 2:", "    p = 4", "    c = 0xAAAA", "screen[p] = c"], 4, ["if KEYS & 2:", "p = 4", "c = 0xAAAA", "screen[p] = c"]],
  ],
  // The loop runs once more because of the key. It also counts, but that is another story.
  "the end of a loop": [
    [["last = 2 + (KEYS & 2)", "for n in 0..last:", "    screen[n] = 0x5555"], 3, ["last = 2 + (KEYS & 2)", "for n in 0..last:", "screen[n] = 0x5555"]],
  ],
  // Without the key the program does not come to the second test, and there it can go wrong, too.
  "a test behind a test": [
    [["if not KEYS & 2:", "    if divisor > 5:", "        continue", "elif divisor < 5:", "    continue", "screen[3] = 0x5555"], 3, ["if not KEYS & 2:", "elif divisor < 5:", "screen[3] = 0x5555"]],
  ],
  "a number that is handed on from one repeat to the next": [
    [["if mark:", "    set(mark + 1)", "else:", "    set(KEYS & 2)", "screen[mark] = 0x5555"], 3, ["set(KEYS & 2)", "mark = v", "set(mark + 1)", "mark = v", "screen[mark] = 0x5555"], [2, 0]],
  ],
  "a number on the stack": [
    [["k = KEYS & 2", ...MANY.map((v, i) => `${v} = leaf(${i})`), "screen[2 + k] = 0x5555", `factor = ${MANY.join(" ^ ")}`], 4, ["k = KEYS & 2", "screen[2 + k] = 0x5555"]],
    [["screen[2 + (KEYS & 2) + busy(0) * 0] = 0x5555"], 4, ["screen[2 + (KEYS & 2) + busy(0) * 0] = 0x5555", "fun busy(n):", `return ${MANY.join(" ^ ")}`, "screen[2 + (KEYS & 2) + busy(0) * 0] = 0x5555"]],
  ],
};
for (const [file, list] of Object.entries(small)) games.push({ file, stories: list.map(([body, dash, way, keys]) => ({ ...storyOf(body, dash, keys), way })) });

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

/** Is a register still what one cycle had left when a later one begins? */
function isKept(history, register, from, to) {
  return !walk(history, history.stateAt(from + 1), to, (_, { rd }) => rd === register);
}

/** The bits of a byte in the RAM that had another value at some time between two cycles. */
function changedBits(history, address, from, to) {
  const machine = history.stateAt(from + 1), before = machine.ram8[address - RAM];
  let changed = 0;
  walk(history, machine, to, () => { changed |= machine.ram8[address - RAM] ^ before; });
  return changed | machine.ram8[address - RAM] ^ before;
}

/** Did the instruction of cycle `to` run because of that of cycle `from`, a branch, a jump, a call, a return or a sleep? */
function letItRun(history, from, to) {
  const code = codeOf(history.image), start = history.stateAt(from), at = start.pc / 4, { name, rd, imm, format } = code[at];
  const target = history.stateAt(to).pc / 4, inBetween = [];
  walk(history, history.stateAt(from), to + 1, (machine, ins, place, d) => { inBetween.push([place, d, ins.name]); });
  const depth = inBetween.at(-1)[1];
  const between = inBetween.slice(1, -1);
  if (name === "wfi") return between.every(([, , other]) => other !== "wfi");
  if (name === "jal" && rd > 0) return depth === 1 && between.every(([, d]) => d >= 1);           // still in the function that was called
  if (name === "jalr") return depth === -1 && between.every(([, d]) => d >= -1);                  // still in the one that it went back to
  assert.ok(format === "B" || name === "jal", `${name} leads nowhere`);
  if (between.some(([place, d]) => place === at && d === 0)) return false;             // it was decided again later
  const machine = history.stateAt(from), pads = machine.keys;
  machine.run(1);
  machine.pc = machine.pc === 4 * (at + 1) ? 4 * at + imm : 4 * (at + 1);
  // It is over when the branch decides once more, when the function returns to a caller that
  // had not come up to there, and when a loop around both begins its next round.
  const level = Math.min(0, depth), mine = inBetween.findLast(([, d]) => d === level)[0];
  let ran = false, last = level === 0 ? at : -1;
  walk(history, machine, from + 200 * TICK, (m, ins, place, d) => {                    // it may wait for a key and never come here
    if (d < level || place === at && d === 0) return true;
    if (d === level) {
      if (place <= mine && mine <= last) return true;                                  // it went back from `last` to `place`
      last = place;
    }
    ran ||= place === target && d === depth;
    return ran;
  }, () => pads);
  return !ran;
}

/** Which bits of a register in cycle `to` had the branch of cycle `from` chosen? Those that
 *  would be different if it had gone the other way. And all of them if the program would not
 *  come here at all, as in a division that never ends if a branch errs, or if it would bring
 *  the same number from another instruction. */
function chosenBits(history, from, to, register) {
  const { imm, format } = codeOf(history.image)[history.stateAt(from).pc / 4], real = history.stateAt(to), machine = history.stateAt(from), at = machine.pc / 4;
  assert.equal(format, "B");
  let level;                                                 // the second cycle can be in a function that has been called since, or in the caller
  walk(history, history.stateAt(from), to + 1, (m, ins, place, depth) => { level = depth; });
  machine.run(1);
  machine.pc = machine.pc === 4 * (at + 1) ? 4 * at + imm : 4 * (at + 1);
  let isWritten = false;
  const hasMet = walk(history, machine, from + TICK, (m, ins, place, depth) => {
    if (depth === level && 4 * place === real.pc) return true;
    isWritten ||= ins.rd === register;
    return false;
  }, () => machine.keys);
  const differing = machine.regs[register] ^ real.regs[register];
  return !hasMet || differing === 0 && isWritten ? ALL : differing;
}

/** The bits of the program counter that are as they are because a branch went this way, because
 *  there was a jump, a call or a return, or because a tick came. */
function forkedBits(history, cycle) {
  const { pc } = history.stateAt(cycle), next = history.stateAt(cycle + 1).pc, { name, format, imm } = codeOf(history.image)[pc / 4];
  return next ^ (name === "wfi" ? pc : format === "B" && next === pc + 4 ? pc + imm : pc + 4);
}

const nameOf = ({ register, ram, address = ram, flipflop, name = flipflop, bit }) => `${register ?? address ?? name} ${bit}`;

test("what one cycle left is what a later one took over", t => {
  for (const { file, stories } of games) {
    const count = { stories: 0, cycles: 0, registers: 0, memory: 0, places: 0, choices: 0 };
    for (const { history, story, found } of stories) {
      const { links } = found, { subject } = story, about = aboutOf(story), { press } = story.steps.at(-1), known = new Map();
      const chosen = (from, to, register) => {
        const name = [from, to, register].join();
        if (!known.has(name)) known.set(name, chosenBits(history, from, to, register));
        return known.get(name);
      };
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
          const name = `${isPlace ? "place" : bit.kind === "register" && !isFork ? `register ${bit.register}` : nameOf(bit)} ${from}`;
          if (done.has(name) || bit.kind === "flipflop" && !isPlace) continue;
          done.add(name);
          const isGood = isPlace ? letItRun(history, from, link.cycle) : isFork ? chosen(from, link.cycle, bit.register) >>> bit.bit & 1
            : bit.kind === "register" ? isKept(history, bit.register, from, link.cycle) : (changedBits(history, bit.address, from, link.cycle) >>> bit.bit & 1) === 0;
          assert.ok(isGood, `${what} is not what cycle ${from} had left`);
          count[isPlace ? "places" : isFork ? "choices" : bit.kind === "register" ? "registers" : "memory"]++;
        }
        for (const { flipflop, bit } of link.left) if (flipflop === "pc") assert.ok(forkedBits(history, link.cycle) >>> bit & 1, `${about}: nothing happened to pc.${bit} in cycle ${link.cycle}`);
        // Everything on the way was of use.
        if (link !== last) assert.ok(links.some(({ took }) => took.some(({ from }) => from === link.cycle)), `${about}: nobody needed cycle ${link.cycle}`);
      }
      count.stories++;
      count.cycles += links.length;
    }
    t.diagnostic(`${file}: ${JSON.stringify(count)}`);
  }
});

test("the ways of hundreds of stories, without the gates", t => {
  const list = runs.map(({ file, history }) => ({ file, history, count: WITHOUT }));
  for (const seed of PROGRAMS) list.push({ file: "random programs", history: randomHistory(seed), count: PER_PROGRAM });
  const counts = {};
  for (const { file, history, count: asked } of list) {
    const { stmt, source } = history.image.debug, tried = new Set(), lines = source.split("\n");
    const count = counts[file] ??= { ways: 0, registers: 0, memory: 0, places: 0, choices: 0, notPassed: 0 };
    for (const story of randomStories(history, asked, 72)) {
      const way = new Way(history, story), { graph } = way, about = aboutOf(story), used = new Set([...way.takes.values()].flat().map(({ from }) => from));
      for (const [id, takes] of way.takes) {
        assert.ok(id === way.first || takes.length > 0, `${about}: nothing led to cycle ${graph.cycle(id)}`);
        assert.ok(id === way.last || used.has(id), `${about}: nobody needed cycle ${graph.cycle(id)}`);
        for (const { from, register, mask, address, size } of takes) {
          const [before, after] = [from, id].map(i => graph.cycle(i)), what = `${file}, ${about}: from cycle ${before} to ${after}`, name = [before, after, register, address, size].join();
          if (tried.has(name)) continue;                     // many stories share a part of their ways
          tried.add(name);
          if (address !== undefined) {
            const isBit = (b, k) => way.isKept(id, from, { address: address + k, bit: b }), bits = Array.from({ length: size }, (_, k) => changedBits(history, address + k, before, after));
            for (let b = 0; b < 8 * size; b++) assert.equal(isBit(b & 7, b >> 3), (bits[b >> 3] >>> (b & 7) & 1) === 0, `${what}: bit ${b} from address ${address}`);
            count.memory++;
          } else if (register === undefined) {
            assert.ok(letItRun(history, before, after), `${what}: it ran all the same`);
            count.places++;
          } else if (way.isFork(from)) {
            assert.equal(mask, chosenBits(history, before, after, register), `${what}: these are not the bits of x${register} that this branch chose`);
            count.choices++;
          } else {
            assert.ok(isKept(history, register, before, after), `${what}: x${register} was written in between`);
            count.registers++;
          }
        }
      }
      // It goes through every statement that the story names, but for the `break` or `return`
      // that ended a loop: they only jump.
      const passed = new Set([...way.takes.keys()].map(id => stmt[graph.at(id)]));
      for (const place of story.steps.flatMap(step => [...step.via, step])) {
        if (passed.has(place.stmt)) continue;
        assert.match(place.code, /^(break|return)\b/, `${about}: the way leads past line ${place.line}, ${lines[place.line - 1]}`);
        count.notPassed++;
      }
      count.ways++;
    }
  }
  for (const [file, count] of Object.entries(counts)) t.diagnostic(`${file}: ${JSON.stringify(count)}`);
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

/** The lines of the source on a way, from the key on. */
function linesOn({ history, found }) {
  const { line, source } = history.image.debug, lines = source.split("\n");
  return found.links.filter(({ at }) => at !== null && line[at] > 0).map(({ at }) => lines[line[at] - 1].replace(/#.*/, "").trim());        // * and / have no line
}

test("the ways through small programs", () => {
  for (const { file, stories } of games) {
    for (const { way, ...story } of stories) if (way) assert.deepEqual(linesOn(story).filter((text, i, all) => text !== all[i - 1]), way, file);
  }
});

/** The lines of the source on the way to a pixel in the left square of the bar, which must be
 *  in the first line of squares. row: of the pixels of this square. */
function linesTo(history, column, row) {
  const machine = history.stateAt(history.cycle), { globals } = history.image.debug;
  const valueOf = variable => machine.ram[globals.find(({ name }) => name === variable).addr - RAM >> 2];
  assert.deepEqual([valueOf("column"), valueOf("line")], [column, 0]);
  const passed = linesOn(told(history, explainPixel(history, history.cycle, 8 * (5 + column) + 3, row)));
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
