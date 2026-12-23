// why/why.mjs and why/check.mjs: the stories, and what is said about them after testing.
//
//   node --test tests/why/why.test.mjs
//
// Everything that a story claims about another course of events is repeated here with a
// machine that starts at power-up (plain.mjs) and gets its keys and its change by hand:
// the outcome of every check, the whole screen of the changed world, which press was
// needed, and which one the story does not tell about. That the instructions between the
// steps really hand on a value is tested in chain.test.mjs and graph.test.mjs.

import assert from "node:assert/strict";
import test from "node:test";
import { decode, RAM_BASE, TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { graphOf } from "../../why/graph.mjs";
import { FIRST_CYCLE, History, presses } from "../../why/history.mjs";
import { PATIENCE, screenOf, targetOf, WIDTH } from "../../why/moment.mjs";
import { programOf } from "../../why/program.mjs";
import { causesOf, Search } from "../../why/search.mjs";
import { Steps } from "../../why/steps.mjs";
import { checkStep, explainPixel, explainVariable } from "../../why/why.mjs";
import { eachStore, goTo, padsWithout, plainRun, rest, writeOther } from "./plain.mjs";
import { GAMES, isInBlock, playedAtRandom, program, randomFrom, randomHistory } from "./play.mjs";

const PROGRAMS = Number(process.env.PROGRAMS ?? 12), FIRST = Number(process.env.FIRST ?? 0);
const MOST_PRESSES = 24;                         // as many as why.mjs tries out
const NOTHING = () => {};

/** Presses keys after a list: [ticks to wait, keys]. */
function scripted(image, list) {
  const history = new History(image);
  for (const [ticks, keys] of list) {
    history.advance(Math.floor(ticks * TICK_CYCLES));
    history.setKeys(keys);
  }
  return history;
}

const isSleeping = machine => machine.halted ? machine.fault === 0 : decode(machine.rom[machine.pc >>> 2]).name === "wfi";
const stepsOf = story => [...story.steps, ...story.branches.flatMap(b => b.steps.slice(1))];

/** The world at the moment of a story as it would be without some presses, or with a change
 *  by hand: { machine, isKnown }. */
function world(history, { moment }, gone = [], change = undefined) {
  const pads = gone.length > 0 ? padsWithout(presses(history), gone) : c => history.keysAt(c), machine = plainRun(history, moment, pads, change);
  if (isSleeping(plainRun(history, moment)) && !isSleeping(machine)) return { machine, isKnown: rest(machine, pads, PATIENCE + 1) };
  return { machine, isKnown: machine.fault === 0 };
}

/** The change of a step, done by hand. */
function byHand(history, story, { press, skipWriteAt, writeAt, value, flipAt, to }) {
  if (press) return world(history, story, [press]);
  return world(history, story, [], flipAt !== undefined ? goTo(flipAt, to) : writeOther(skipWriteAt ?? writeAt, value));
}

/** What a story must be like in any case. */
function assertGood(story, where) {
  assert.deepEqual(structuredClone(story), story, where);                       // it can be sent from a web worker
  for (const steps of [story.steps, ...story.branches.map(b => b.steps)]) {
    assert.ok(steps[0].cycle < story.cycle, where);
    steps.slice(1).forEach((step, i) => assert.ok(step.cycle <= (steps[i].exit ?? steps[i]).cycle, `${where}: step ${i + 1} comes after its effect`));
    assert.ok(["key", "clock", "program"].includes(steps.at(-1).kind), where);
    assert.ok(steps.slice(0, -1).every(({ kind }) => !["key", "clock", "program"].includes(kind)), where);
  }
  const sentences = [story.question, story.answer, story.also?.text ?? [], stepsOf(story).flatMap(({ text, note }) => note ? [text, note] : [text])].flat();
  for (const text of sentences) {
    assert.match(text, /^[A-Z`][^]*[.?]$/, where);
    assert.doesNotMatch(text.replace(/`[^`]*`/g, "x"), /undefined|null|NaN|Infinity|\[object| {2}|\.\.|`|\(\)/, `${where}: ${text}`);
  }
}

/** Compares everything that a story and its checks claim with runs by hand. count: how often what was seen. */
function assertTrue(history, story, where, count) {
  const { machine: real } = world(history, story), { look } = targetOf(programOf(history.image), story.subject), now = look(real), screen = screenOf(real);
  const tally = name => { count[name] = (count[name] ?? 0) + 1; };
  for (const step of stepsOf(story)) {
    const check = checkStep(history, story, step);
    if (step.change === null) {
      assert.equal(check, null);
      assert.ok(step.kind === "clock" || step.kind === "program", where);
      tally("nothing to take away");
      continue;
    }
    tally(check.outcome);
    if (story.isInWork) {
      assert.deepEqual([check.outcome, check.failure], ["no verdict", "work"], where);
      continue;
    }
    const { machine, isKnown } = byHand(history, story, step.change), what = `${where}: ${step.text}`;
    assert.equal(check.outcome, !isKnown ? "no verdict" : look(machine) === now ? "not needed" : "confirmed", what);
    if (!isKnown) continue;
    assert.deepEqual([check.pixelBefore, check.pixelAfter], [now, look(machine)], what);
    const changed = screenOf(machine);
    assert.deepEqual(check.screen, changed, what);
    assert.equal(check.differing, changed.reduce((n, colour, i) => n + (colour !== screen[i]), 0), what);
    if (check.pair?.press) {
      const values = [[check.pair.press], [check.pair.press, step.press]].map(list => look(world(history, story, list).machine));
      assert.deepEqual(values, [now, check.pair.value], what);
      tally("not needed, but one of two is");
    }
    assert.match(check.text, /^(Tested|No result): .*[^.]\.$/, what);
  }
  if (story.isInWork) return;
  // Which of the last presses were needed?
  const before = presses(history).filter(p => p.down < story.cycle).slice(-MOST_PRESSES);
  const needed = before.filter(press => { const { machine, isKnown } = world(history, story, [press]); return isKnown && look(machine) !== now; });
  const press = story.steps.at(-1).press ?? null, latest = needed.at(-1) ?? null, isIn = p => needed.some(q => q.index === p.index);
  if (press && before.some(p => p.index === press.index)) assert.equal(story.isNeeded, isIn(press), where);
  if (!press) assert.equal(story.isNeeded, null, where);
  const isTold = latest !== null && story.isNeeded === true && latest.index === press.index;
  assert.equal(story.also?.press.index ?? null, latest === null || isTold ? null : latest.index, where);
  if (story.also) assert.equal(story.also.value, look(world(history, story, [latest]).machine), where);
  if (story.either) {
    assert.ok(!isIn(press) && !isIn(story.either), where);
    assert.notEqual(look(world(history, story, [press, story.either]).machine), now, where);
  }
  tally(story.either ? "either of two" : story.isNeeded ? "the press at the end was needed" : story.isNeeded === false ? "the press at the end was not needed" : "no press at the end");
  if (story.also) tally("another press was needed");
}

/** Random questions about pixels and variables at some moments. */
function* questions(history, random, moments, each) {
  const below = n => Math.floor(random() * n), variables = history.image.debug.globals.filter(({ name }) => name !== "screen");
  for (let m = 0; m < moments; m++) {
    const cycle = Math.floor((0.2 + 0.8 * random()) * history.cycle), screen = screenOf(history.stateAt(cycle));
    for (let i = 0; i < each; i++) {
      if (i % 3 === 2 && variables.length > 0) {
        const { name, array, count } = variables[below(variables.length)], index = array ? below(count) : null;
        yield { where: `${name}[${index}], cycle ${cycle}`, cycle, story: explainVariable(history, cycle, name, index) };
        continue;
      }
      let p = below(screen.length);
      for (let tries = 0; i % 6 !== 0 && screen[p] === 0 && tries < 500; tries++) p = below(screen.length);           // most of them are lit
      yield { where: `pixel ${p % WIDTH}, ${Math.floor(p / WIDTH)}, cycle ${cycle}`, cycle, story: explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH)) };
    }
  }
}

for (const file of GAMES) {
  test(`stories about random pixels and variables of ${file} are true`, () => {
    const count = {}, history = playedAtRandom(program(file), 12, 21);
    for (const { story, where } of questions(history, randomFrom(77), 5, 9)) {
      assertGood(story, where);
      assertTrue(history, story, where, count);
    }
    console.log(`# ${file}: ${JSON.stringify(count)}`);
    assert.ok(count.confirmed > 5 && count["not needed"] > 5);
  });
}

test("stories about random programs are true", () => {
  const count = {};
  for (let seed = FIRST; seed < FIRST + PROGRAMS; seed++) {
    const history = randomHistory(seed);
    for (const { story, where } of questions(history, randomFrom(seed + 5), 2, 6)) {
      assertGood(story, `program ${seed}, ${where}`);
      assertTrue(history, story, `program ${seed}, ${where}`, count);
    }
  }
  console.log(`# ${JSON.stringify(count)}`);
});

test("the first step is the last store that changed the pixel", () => {
  const history = playedAtRandom(program(GAMES[0]), 6, 3), random = randomFrom(12), stores = [];
  eachStore(history, store => { if (store.before !== store.after && store.address < RAM_BASE + 4608) stores.push(store); });
  const start = 4 * programOf(history.image).start.end;
  let painted = 0;
  for (let i = 0; i < 60; i++) {
    const cycle = Math.floor((0.2 + 0.8 * random()) * history.cycle), earlier = stores.filter(s => s.cycle < cycle && s.pc >= start), { address, size } = earlier[Math.floor(random() * earlier.length)];
    const p = 4 * (address - RAM_BASE) + Math.floor(random() * 4 * size), word = RAM_BASE + (p >>> 4 << 2), shift = 2 * (p & 15);
    const last = stores.findLast(s => s.cycle < cycle && s.address >>> 2 === word >>> 2 && ((s.before ^ s.after) >>> shift & 3) !== 0);
    const { steps } = explainPixel(history, cycle, p % WIDTH, Math.floor(p / WIDTH));
    if (last && last.pc >= start) {
      painted++;
      assert.deepEqual([steps[0].kind, steps[0].cycle, steps[0].pc], ["paint", last.cycle, last.pc]);
    } else {
      assert.equal(steps.length, 1);
    }
  }
  console.log(`# ${painted} pixels`);
  assert.ok(painted > 40);
});

// ---- small programs with stories that are known

const SQUARES = program("tests/why/squares.pane");
/** The middle of a square of the board in squares.pane. */
const middle = (column, line) => [8 * (5 + column) + 3, 8 * line + 3];

test("a bar that was moved with the left key", () => {
  const history = scripted(SQUARES, [[10, 0], [0.5, 1], [3, 0], [9, 0]]), [press] = presses(history);
  const story = explainPixel(history, history.cycle, ...middle(1, 0));
  assert.equal(story.question, "Why is this pixel teal?");
  assert.equal(story.answer, "Because you pressed the left key 0.2 seconds ago.");
  assert.deepEqual(story.steps.map(({ kind, line }) => [kind, line]), [["paint", 29], ["assign", 60], ["key", 140]]);
  assert.equal(story.steps[1].text, "It was painted in this column because `column` (where the left square of the bar is) had gone from 2 to 1.");
  assert.deepEqual([story.steps[1].values, story.steps[1].sum], [[{ name: "column", value: 2 }, { name: "dx", value: -1 }], "1 = 2 - 1"]);
  assert.deepEqual([story.isNeeded, story.either, story.also, story.isInWork], [true, null, null, false]);
  // Nothing has written to `line` but the program that clears the memory, a word at a time.
  assert.deepEqual(story.branches.map(({ title }) => title), ["Why in this row?", "Why this colour?"]);
  const { text, source } = story.branches[0].steps.at(-1);
  assert.deepEqual([text, source], ["It was painted in this row because `line` (in which row) had been 0 since the start.", { name: "line", index: null, value: 0 }]);
  // Without the press the bar would be one square further to the right: 7 by 7 pixels here, and as many there.
  const check = checkStep(history, story, story.steps[2]);
  assert.deepEqual([check.outcome, check.pixelBefore, check.pixelAfter, check.differing], ["confirmed", 1, 0, 2 * 7 * 7]);
  assert.equal(check.text, "Tested: without this key press this pixel would be dark now. 97 other pixels would be different too.");
  // Dark, because the bar has gone.
  const dark = explainPixel(history, history.cycle, ...middle(3, 0));
  assert.deepEqual([dark.question, dark.answer, dark.steps.at(-1).press], ["Why is this pixel dark?", story.answer, press]);
  assert.equal(checkStep(history, dark, dark.steps.at(-1)).pixelAfter, 1);
  // Somebody else may have pressed the key.
  assert.equal(explainPixel(history, history.cycle, ...middle(1, 0), { who: () => "the autopilot" }).answer, "Because the autopilot pressed the left key 0.2 seconds ago.");
});

test("a program that waits for keys in loops and in a function", () => {
  // left, start, right, start, right
  const history = scripted(program("tests/why/title.pane"), [[5, 0], [10, 1], [3, 0], [20, 32], [4, 0], [17, 2], [5, 0], [9, 32], [2, 0], [31, 2], [2, 0], [20, 0]]);
  const ends = y => {
    const { steps, branches } = explainPixel(history, history.cycle, 9, y), endOf = list => list.at(-1).press?.index ?? list.at(-1).kind;
    return { main: endOf(steps), ...Object.fromEntries(branches.filter(({ part }) => part !== "column").map(b => [b.part, endOf(b.steps)])) };
  };
  assert.deepEqual(ends(1), { main: "program" });
  assert.deepEqual(ends(3), { main: 0 });
  // Line 6 was painted in round 1 and line 7 in round 2. If the first start key is left out, the
  // second one does the same as the first did. So line 6 is due to the left key.
  assert.deepEqual(ends(6), { main: 0, place: 1 });
  assert.deepEqual(ends(7), { main: 3 });
  // Lines 21 and 22 were painted when the right key had ended a round with a break.
  assert.deepEqual(ends(21), { main: 0, colour: 2 });
  assert.deepEqual(ends(22), { main: 4, place: 3 });
});

test("a value that was handed on from element to element", () => {
  const source = `
const LAST = 5                  # the last bead
var string bytes[LAST + 1]      # the beads on a string
var weight = 7                  # of the string
var total                       # what was lifted so far

fun main():
    while 1:
        sleep()
        for i in 0..LAST:       # all beads move on
            string[LAST - i] = string[LAST - i - 1]
        string[0] = KEYS & 1
        total = total + weight
`;
  const image = compile(source, { name: "beads" }), pushed = scripted(image, [[9.5, 1], [1, 0], [3, 0]]);
  const story = explainVariable(pushed, pushed.cycle, "string", 3);
  assert.deepEqual(story.steps.map(({ text }) => text), [
    "The 1 in `string[3]` (the beads on a string) came from `string[0]` in 3 steps, the last one just now.",
    "Before that, `string[0]` had changed from 0 to 1.",
    "`string[0]` got this value because you pressed the left key 0.06 seconds ago.",
  ]);
  const [{ repeat, source: from, result, chain }] = story.steps, graph = graphOf(pushed);
  assert.deepEqual([repeat.count, from, result], [3, { name: "string", index: 0 }, { name: "string", index: 3, value: 1, before: 0 }]);
  assert.deepEqual(chain.map(id => programOf(image).memoryAt(graph.address(id)).index), [3, 2, 1]);
  // What the clock alone does needs no second line that says the same.
  const lifted = explainVariable(pushed, pushed.cycle, "total");
  assert.deepEqual([lifted.steps.at(-1).isTick, lifted.branches], [true, []]);
});

const LAMP = `
var a                           # 1 after the left key
var b                           # 1 after the right key

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            a = 1
        if KEYS & 2:
            b = 1
        if (TIME >> 20) >= FROM:
            screen[0] = 3 * (a + b > 0)
`;

test("two keys of which one would have been enough", () => {
  // The lamp goes on after a second. Both keys were pressed before.
  const keys = [[5.5, 1], [3, 0], [20, 2], [3, 0], [60, 0]], history = scripted(compile(LAMP.replace("FROM", "1"), { name: "lamp" }), keys), [first, second] = presses(history);
  const story = explainPixel(history, history.cycle, 0, 0);
  assert.equal(story.isNeeded, false);
  assert.deepEqual([story.steps.at(-1).press, story.either].sort((a, b) => a.index - b.index), [first, second]);
  assert.match(story.answer, /^Because you pressed the (left|right) key .* ago, or because you pressed the (left|right) key .* ago: one of the two would have been enough\.$/);
  // The lamp goes on with the first key. The second one came later, so only the check can find it.
  const late = scripted(compile(LAMP.replace("FROM", "0"), { name: "lamp" }), keys), told = explainPixel(late, late.cycle, 0, 0), key = told.steps.at(-1);
  assert.deepEqual([key.press.key, told.isNeeded, told.either, told.also], [0, false, null, null]);
  assert.equal(told.answer, "The left key that you pressed 1.3 seconds ago led to this. But without it this pixel would be white now too.");
  const check = checkStep(late, told, key);
  assert.deepEqual([check.outcome, check.pair], ["not needed", { press: presses(late)[1], value: 0 }]);
  assert.equal(check.text, "Tested: this pixel would look the same without this key press. `main` would have painted it white 0.4 seconds later. But if you had not pressed the right key 1 second ago either, it would be dark.");
});

test("what nothing has changed since the start, and what was written again", () => {
  const history = scripted(compile("var a = 7\nvar b\n\nfun main():\n    while 1:\n        sleep()\n        a = 7\n        if KEYS & 1:\n            b = 5\n", { name: "again" }), [[10, 1], [6, 0], [10, 0]]);
  const { steps, answer, isNeeded, branches } = explainVariable(history, history.cycle, "a");
  let writes = 0;
  const { addr } = history.image.debug.globals.find(g => g.name === "a");
  eachStore(history, ({ address, pc }) => { writes += address === addr && pc >= 4 * programOf(history.image).start.end; });
  assert.deepEqual([steps.length, steps[0].repeats, isNeeded, branches], [1, writes, null, []]);
  assert.equal(steps[0].text, `\`a\` has been 7 since the start. It was set to the same value ${writes} times, which changed nothing.`);
  assert.equal(answer, "Because nothing has changed it since the start.");
  // b was set to 5 once, and at the next five ticks once more.
  const b = explainVariable(history, history.cycle, "b");
  assert.deepEqual([b.steps[0].repeats, b.steps[0].note], [5, "`b` was set to the same value 5 more times after that. That changed nothing."]);
});

test("a question in the middle of the work", () => {
  const history = scripted(SQUARES, [[10, 0], [0.5, 1], [3, 0], [9, 0]]), [{ down }] = presses(history), stores = [];
  // In the middle of the bar a pixel is wiped out and painted again in the same tick.
  const [x, y] = middle(2, 0), word = RAM_BASE + (32 * y + (x >>> 2) & ~3), shift = 2 * (x & 15);
  eachStore(history, s => { if (s.address >>> 2 === word >>> 2 && (s.before ^ s.after) >>> shift & 3) stores.push(s); }, down);
  assert.equal(stores.length, 2);
  const story = explainPixel(history, stores[0].cycle + 1, x, y);
  assert.deepEqual([story.isInWork, story.subject.colour, story.isNeeded, story.also], [true, 0, null, null]);
  const check = checkStep(history, story, story.steps.at(-1));
  assert.deepEqual([check.outcome, check.failure, check.screen], ["no verdict", "work", null]);
  assert.equal(check.text, "No result: the program was still at work on this pixel at that moment.");
  assert.equal(explainPixel(history, stores[1].cycle + 1, x, y).isInWork, false);
});

test("no verdict if the program breaks without the step", () => {
  const source = body => `var far = 0x10000000\n\nfun main():\n    while (TIME >> 20) < 1:\n        sleep()\n        if KEYS & 1:\n            far = 1\n${body}    screen[far] = 3\n    while 1:\n        sleep()\n`;
  for (const [body, failure, text] of [["", "fault", "the program stops with an error"], ["    while far > 1:\n        far = far | 2\n", "unrest", "the program does not come to rest"]]) {
    const history = scripted(compile(source(body), { name: "breaks" }), [[32, 1], [16, 0], [64, 0]]), story = explainPixel(history, history.cycle, 8, 0);
    assert.deepEqual([story.steps.at(-1).kind, story.isNeeded], ["key", false]);
    const check = checkStep(history, story, story.steps.at(-1));
    assert.deepEqual([check.outcome, check.failure, check.pixelAfter, check.screen], ["no verdict", failure, null, null]);
    assert.equal(check.text, `No result: without this key press ${text}.`);
  }
});

test("what is not there is refused", () => {
  const history = scripted(SQUARES, [[5, 0]]), { cycle } = history;
  for (const [x, y] of [[-1, 0], [128, 0], [0, 144], [1.5, 0]]) assert.throws(() => explainPixel(history, cycle, x, y), RangeError);
  for (const [name, index] of [["nothing", null], ["board", null], ["board", 54], ["column", 0]]) assert.throws(() => explainVariable(history, cycle, name, index), RangeError);
  for (const c of [0, cycle + 1]) assert.throws(() => explainPixel(history, c, 0, 0), RangeError);
});

// ---- the parts

test("a test that comes out the other way leads to the other place", () => {
  let count = 0;
  for (let seed = FIRST; seed < FIRST + PROGRAMS; seed++) {
    const history = randomHistory(seed), graph = graphOf(history), { program: known } = graph, steps = new Steps(history, causesOf(history)), { stmts } = history.image.debug;
    let id = graph.lastBefore(history.cycle);
    for (let n = 0; n < 20000 && id !== null; n++, id = graph.previous(id)) {
      const instance = graph.instanceOf(id), s = graph.statement(instance);
      if (id !== instance || !["if", "elif", "while"].includes(stmts[s]?.kind) || graph.branchesOf(instance).length === 0 || graph.lastOf(instance) === null) continue;
      const next = graph.next(graph.lastOf(instance));
      if (next === null) continue;
      const { id: branch, to } = steps.wayOut(instance);
      count++;
      assert.equal(known.code[graph.at(branch)].isBranch, true);
      assert.notEqual(isInBlock(known, to, s), isInBlock(known, graph.at(next), s), `program ${seed}, line ${stmts[s].line}`);
    }
  }
  console.log(`# ${count} tests`);
  assert.ok(count > 20 * PROGRAMS);
});

test("the search finds the cheapest way", () => {
  const random = randomFrom(99), below = n => Math.floor(random() * n), SIZE = 40, ENDS = 5;
  for (let round = 0; round < 50; round++) {
    const node = id => id < ENDS ? { kind: "program", id } : { kind: "write", id, mask: 1 };
    const links = Array.from({ length: SIZE }, () => Array.from({ length: below(5) }, () => ({ cost: 1 + below(9), node: node(below(SIZE)) }))), first = [{ cost: 2, node: node(SIZE - 1) }, { cost: 3, node: node(SIZE - 2) }];
    // By relaxing every link until nothing changes any more.
    const cost = Array(SIZE).fill(Infinity);
    for (const { cost: c, node: { id } } of first) cost[id] = Math.min(cost[id], c);
    for (let n = 0; n < SIZE; n++) links.forEach((list, from) => { if (from >= ENDS) for (const { cost: c, node: { id } } of list) cost[id] = Math.min(cost[id], cost[from] + c); });
    const search = () => new Search({ of: ({ id }) => links[id] }, first), ends = cost.slice(0, ENDS), most = 12;
    assert.equal(search().to(() => true)?.cost ?? Infinity, Math.min(...ends));
    for (let end = 0; end < ENDS; end++) {
      const way = search().to(({ id }) => id === end);
      assert.equal(way?.cost ?? Infinity, ends[end]);
      assert.equal(search().to(({ id }) => id === end, most) !== null, ends[end] <= most);
      // The way is made of real links, and they cost what it says.
      let sum = 0;
      for (let w = way; w; w = w.before) {
        sum += w.link.cost;
        assert.ok((w.before ? links[w.before.link.node.id] : first).includes(w.link));
      }
      if (way) assert.equal(sum, way.cost);
    }
    assert.deepEqual(search().all(() => true, most).map(way => way.link.node.id).sort(), ends.flatMap((c, i) => c <= most ? [i] : []));
  }
});
