// What the answers say on their way from the key to the pixel, without a browser: every sentence
// and number of the flight against a machine that is taken to that moment, for stories of a
// recorded game.
//     node --test web/tests/answer-way.test.mjs
import assert from "node:assert/strict";
import { before, test } from "node:test";
import { chain } from "../../why/chain.mjs";
import { explainPixel, explainVariable, History, screenOf } from "../../why/why.mjs";
import { Circuit } from "../../why/wires.mjs";
import { collect } from "../files.mjs";
import { instructionsOf } from "../src/answer-code.js";
import { stationsOf } from "../src/answer-way.js";
import { boot, dice, which } from "./node.mjs";

const CLOCK = 2 ** 20, RAM_BASE = 0x20000, W = 128, H = 144;
const MOMENTS = [1.2, 6.5, 13.7, 22.4, 31.9, 38.6, 47.3, 55.8], EACH = 2;      // seconds of the game; pixels that are asked about at each of them
let history, program, chip, page, asked;

before(async () => {
  const files = collect(which), json = (name) => JSON.parse(files[name].toString()), run = json("demo.json"), roll = dice(19);
  program = json("program.json");
  history = new History(program);
  chip = { circuit: new Circuit({ netlist: json("netlist.json"), gates: json("gates.json"), fets: json("fets.json") }, program), module: new WebAssembly.Module(files["gates.wasm"]) };
  asked = [];
  const goTo = (cycle) => { for (const [at, bits] of run.keys) if (at >= history.cycle && at < cycle && history.keysAt(at) !== bits) { history.advance(at - history.cycle); history.setKeys(bits); } history.advance(cycle - history.cycle); };
  for (const second of MOMENTS) {
    const cycle = Math.round(second * CLOCK);
    goTo(cycle);
    const screen = screenOf(history.machine), lit = [...screen.keys()].filter((i) => screen[i]);
    for (let i = 0; i < EACH; i++) { const p = lit[roll(lit.length)]; asked.push(explainPixel(history, cycle, p % W, p >> 7)); }
  }
  for (const name of ["row", "column", "score", "next_kind"]) asked.push(explainVariable(history, history.cycle, name));
  asked = asked.flatMap((story) => [story, ...story.branches.map(({ steps }) => ({ ...story, steps }))]).map((story) => ({ story, found: chain(history, story, chip) }));
  page = await boot();
  page.past = { first: history.first, keysAt: (cycle) => history.keysAt(cycle), state: async (cycle) => history.stateAt(cycle).snapshot() };
});

const stations = ({ story, found }) => stationsOf({ steps: story.steps, found, program, subject: story.subject, who: story.steps.at(-1).press ? "you" : null });
const value = (machine, { name, index = null }) => {
  const { addr, elem, signed } = program.debug.globals.find((g) => g.name === name), at = addr + (index ?? 0) * elem - RAM_BASE, bits = 8 * elem;
  const word = machine.ram[at >> 2] >>> 8 * (at & 3);
  return signed ? (word << (32 - bits)) >> (32 - bits) : bits === 32 ? word >>> 0 : word & (2 ** bits - 1);
};
const readable = (text) => +text.replace(/,/g, "").replace("−", "-");

test("every link of the way belongs to exactly one station, in the order of time", (t) => {
  let ways = 0, longest = 0;
  for (const one of asked) {
    if (!one.found) continue;
    const list = stations(one), links = list.flatMap(({ links }) => links);
    assert.deepEqual(links, one.found.links);
    for (let i = 1; i < links.length; i++) assert.ok(links[i].cycle >= links[i - 1].cycle, "a step back in time");
    assert.ok(list.every(({ links, text }) => links.length > 0 && text), "a station without light or without words");
    if (one.story.steps.at(-1).press) assert.deepEqual(list.slice(0, 3).map(({ kind }) => kind), ["pad", "sync", "read"]);
    ways++;
    longest = Math.max(longest, list.length);
  }
  t.diagnostic(`${asked.length} lines of stories, ${ways} ways, at most ${longest} stations`);
  assert.ok(ways > MOMENTS.length, "hardly a story had a way");
});

test("the sentences of the stations are true in the machine", (t) => {
  const seen = {};
  for (const one of asked) {
    if (!one.found) continue;
    const { steps, subject } = one.story;
    for (const { kind, text, step, links, at } of stations(one)) {
      const last = links.at(-1).cycle, said = /goes from (\S+) to (\S+)\.$/.exec(text) ?? /()becomes (\S+)\.$/.exec(text);
      if (kind === "pad") {
        const { key, down } = steps.at(-1).press, pad = 1 << key;
        assert.equal(history.keysAt(down - 1) & pad, 0);
        assert.equal(history.keysAt(down) & pad, pad);
        assert.ok(text.includes(["left", "right", "down", "turn", "drop", "start"][key]));
      } else if (kind === "sync") {
        const bit = steps.at(-1).press.key, is = (cycle) => { const { k1, k2 } = history.stateAt(cycle); return [(k1 >> bit) & 1, (k2 >> bit) & 1]; };
        assert.deepEqual([is(last - 1), is(last), is(last + 1)], [[0, 0], [1, 0], [1, 1]]);
      } else if (kind === "call") {
        assert.equal(history.stateAt(last + 1).pc >>> 2, at, text);
        assert.ok(text.includes(`\`${program.debug.functions.find(({ start }) => start === at).name}\``));
      } else if (kind === "paint") {
        const colour = screenOf(history.stateAt(step.cycle + 1))[subject.y * W + subject.x];
        assert.equal(colour, subject.colour);
        assert.ok(text.includes(["dark", "teal", "amber", "white"][colour]));
      } else if (kind === "step" && said) {
        const [before, after] = [step.cycle, step.cycle + 1].map((cycle) => value(history.stateAt(cycle), step.result));
        assert.equal(after, readable(said[2]), text);
        if (said[1]) assert.equal(before, readable(said[1]), text);
      } else continue;
      seen[kind] = (seen[kind] ?? 0) + 1;
    }
  }
  t.diagnostic(JSON.stringify(seen));
  for (const kind of ["pad", "sync", "call", "paint", "step"]) assert.ok(seen[kind], `no station "${kind}" was tested`);
});

test("the instructions of a step stand with the numbers that were on the wires, and the machine is put back", async (t) => {
  const { engine } = page.machine, before = [...engine.take()].join();
  let lists = 0, rows = 0;
  for (const { story } of asked) for (const step of story.steps) {
    const list = await instructionsOf(page, step);
    if (step.pc === null) { assert.deepEqual(list, []); continue; }
    const last = list.at(-1);
    assert.equal(last.cycle, step.kind === "key" ? step.seen : step.cycle);
    for (const { cycle, asm } of list) assert.equal(program.asm[history.stateAt(cycle).pc >>> 2], asm);
    if (step.kind === "assign") assert.equal(readable(/^\S+/.exec(last.text)[0]), step.result.value, `${last.asm}: ${last.text}`);
    lists++; rows += list.length;
  }
  assert.equal([...engine.take()].join(), before);
  t.diagnostic(`${lists} steps, ${rows} instructions`);
});
