// why/why.mjs and why/check.mjs: the stories, and what is said about them after testing.
//
//   node --test tests/why/why.test.mjs
//
// Everything that a story claims about another course of events is repeated here with a
// machine that starts at power-up (plain.mjs) and gets its keys and its change by hand:
// the outcome of every check, the whole screen of the changed world, which press was
// needed, and which one the story does not tell about. What it claims about the run itself,
// "`row` had gone from 0 to 14 in 14 steps", is looked up in a list of everything that the
// run did. That the instructions between the steps really hand on a value is tested in
// chain.test.mjs and graph.test.mjs.

import assert from "node:assert/strict";
import test from "node:test";
import { decode, RAM_BASE, TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { graphOf } from "../../why/graph.mjs";
import { FIRST_CYCLE, History, KEY_DELAY, presses } from "../../why/history.mjs";
import { PATIENCE, screenOf, targetOf, WIDTH } from "../../why/moment.mjs";
import { programOf } from "../../why/program.mjs";
import { causesOf, Search } from "../../why/search.mjs";
import { Steps, tickOf } from "../../why/steps.mjs";
import { checkStep, explainPixel, explainVariable } from "../../why/why.mjs";
import { duration } from "../../why/words.mjs";
import { eachInstruction, eachStore, goTo, padsWithout, plainRun, rest, writeOther } from "./plain.mjs";
import { GAMES, isInBlock, played, program, randomFrom, randomHistory } from "./play.mjs";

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

const padsOf = (history, gone) => gone.length > 0 ? padsWithout(presses(history), gone) : c => history.keysAt(c);

/** The state before a cycle as it would be without some presses, or with a change by hand. */
const stateIn = (history, cycle, gone = [], change = undefined) => plainRun(history, cycle, padsOf(history, gone), change);

/** The same at the moment of a story, or when the program rests for the next time: { machine, isKnown }. */
function world(history, { moment }, gone = [], change = undefined) {
  const machine = stateIn(history, moment, gone, change);
  if (isSleeping(plainRun(history, moment)) && !isSleeping(machine)) return { machine, isKnown: rest(machine, padsOf(history, gone), PATIENCE + 1) };
  return { machine, isKnown: machine.fault === 0 };
}

/** The change of a step, done by hand: what world() and stateIn() need for it. */
const byHand = ({ press, skipWriteAt, writeAt, value, flipAt, to }) =>
  press ? [[press]] : [[], flipAt !== undefined ? goTo(flipAt, to) : writeOther(skipWriteAt ?? writeAt, value)];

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
  if (isSleeping(real) && !real.halted) assert.equal(real.time % TICK_CYCLES, TICK_CYCLES - 1, `${where}: compared too early`);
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
    const { machine, isKnown } = world(history, story, ...byHand(step.change)), what = `${where}: ${step.text}`;
    assert.equal(check.outcome, !isKnown ? "no verdict" : look(machine) === now ? "not needed" : "confirmed", what);
    if (!isKnown) continue;
    assert.deepEqual([check.pixelBefore, check.pixelAfter], [now, look(machine)], what);
    const changed = screenOf(machine);
    assert.deepEqual(check.screen, changed, what);
    assert.equal(check.differing, changed.reduce((n, colour, i) => n + (colour !== screen[i]), 0), what);
    if (check.outcome === "not needed") {
      // What gives the pixel its colour then? The state before and after that instruction tells.
      const { cycle, pc, isBefore } = check.instead ?? { ...story.steps[0], isBefore: false };
      const other = isBefore ? [] : byHand(step.change), [then, after] = [cycle, cycle + 1].map(c => stateIn(history, c, ...other));
      const isIt = then.pc === pc && look(then) !== now && look(after) === now;
      // If it is not another store, it is the same one, or none at all.
      if (check.instead) assert.ok(isIt && cycle !== story.steps[0].cycle, `${what} ${check.text}`); else assert.ok(isIt || look(then) === now, `${what} ${check.text}`);
      if (check.instead) tally(isBefore ? "it had been so before" : "something else would have done it");
    }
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

/** What happened in a run, written down one instruction after the other:
 *    changes(place, bits)  every change of a variable, or of an element { name, index }, after
 *                          the start of the program: [{ cycle, stmt, before, after }]. bits:
 *                          only those of these bits, null for all of them
 *    ranIn(tick)           the statements that ran in a tick */
function diaryOf(history) {
  const known = programOf(history.image), start = 4 * known.start.end, changes = new Map(), ticks = [], keyOf = ({ name, index }) => `${name} ${index}`;
  eachInstruction(history, ({ cycle, pc, address, size, before, after }) => {
    const stmt = known.stmt[pc >>> 2];
    (ticks[tickOf(cycle)] ??= new Set()).add(stmt);
    if (pc < start || before === null) return;
    for (let b = 0; b < size; b++) {
      const place = known.memoryAt(address + b);
      if (place === null) continue;              // the stack
      const { addr, elem } = place.symbol, shift = 8 * (addr + elem * (place.index ?? 0) & 3), key = keyOf(place);
      const [old, now] = [before, after].map(word => elem === 4 ? word | 0 : word >>> shift & 2 ** (8 * elem) - 1), list = changes.get(key) ?? [];
      if (old !== now && list.at(-1)?.cycle !== cycle) changes.set(key, [...list, { cycle, stmt, before: old, after: now }]);
    }
  });
  return {
    ranIn: tick => ticks[tick] ?? new Set(),
    changes: (place, bits) => (changes.get(keyOf(place)) ?? []).filter(({ before, after }) => bits === null || (before ^ after) & bits),
  };
}

/** Compares what a story says about the values of variables, about keys and about the clock
 *  with what happened. told: how many claims of each kind. */
function assertTold(history, diary, story, where, told) {
  const known = programOf(history.image), tally = name => { told[name] = (told[name] ?? 0) + 1; };
  const valueOf = (place, cycle) => targetOf(known, place).look(history.stateAt(cycle));
  for (const steps of [story.steps, ...story.branches.map(b => b.steps)]) steps.forEach((step, i) => {
    const above = steps[i - 1], what = `${where}: ${step.text}`;
    // When was the value read? The last entry of `via` before a value from the start is the instruction that wrote it.
    const used = i === 0 ? story.cycle : (step.via.at(step.isInitial ? -2 : -1) ?? above.exit ?? above).cycle;
    if (step.place.variable !== undefined && step.kind !== "program") {
      // The last change of these bits before the reader, and what had been there before.
      const { result, repeat, source, bits } = step, list = diary.changes(result, bits), last = list.findLastIndex(({ cycle }) => cycle < used), { cycle, after, before } = list[last];
      assert.deepEqual([cycle, after], [step.cycle, result.value], what);
      if (repeat && !source) {
        const all = list.slice(last - repeat.count + 1, last + 1);
        assert.deepEqual([all[0].cycle, all[0].before, all.length], [repeat.firstCycle, result.before, repeat.count], what);
        assert.ok(all.every(({ stmt }) => stmt === step.stmt), what);
        tally("in several steps");
      } else {
        assert.equal(result.before, before, what);
        tally("change");
      }
      if (source) {
        assert.equal(valueOf(source, repeat?.firstCycle ?? cycle), after, what);
        tally("handed on");
      }
    }
    if (step.isInitial) {
      const { source, bits } = step;
      assert.deepEqual(diary.changes(source, bits).filter(({ cycle }) => cycle < used), [], what);
      assert.equal(valueOf(source, used), source.value, what);
      tally("since the start");
    }
    if (step.isTick && !step.isPause) {
      // "At every tick": at least in the one before, too. If there are tests on the way to the
      // statement, one of them was asked.
      const before = diary.ranIn(tickOf((above.exit ?? above).cycle) - 1);
      assert.ok(step.isGuarded ? [...testsAbove(known, above.stmt)].some(s => before.has(s)) : before.has(above.stmt), what);
      tally(step.isGuarded ? "looks at every tick" : "at every tick");
    }
    if (step.kind === "key") {
      const { press: { down, up }, seen } = step;
      assert.ok(down + KEY_DELAY <= seen && seen < up + KEY_DELAY, what);
      tally("key");
    }
  });
}

/** The tests that can decide whether a statement runs: those around it, those around the
 *  calls of its function, and so on. */
function testsAbove(known, s) {
  const { stmts } = known.debug, open = new Set([s]), tests = new Set();
  for (const s of open) {
    for (let at = s; at !== -1; at = stmts[at].parent) {
      if (["if", "elif", "while"].includes(stmts[at].kind)) tests.add(at);
      // An else has no statement of its own. What follows an if in the same block may depend on it, too.
      for (const { id, parent, kind, fn } of stmts) if (id < at && parent === stmts[at].parent && fn === stmts[at].fn && (kind === "if" || kind === "elif")) tests.add(id);
    }
    // The instruction that calls main has no statement.
    known.enters.forEach((f, i) => { if (f !== null && known.stmt[i] !== -1 && known.functions[f].name === stmts[s].fn) open.add(known.stmt[i]); });
  }
  return tests;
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
    const count = {}, told = {}, history = played(file, 12, 21), diary = diaryOf(history);
    for (const { story, where } of questions(history, randomFrom(77), 5, 9)) {
      assertGood(story, where);
      assertTold(history, diary, story, where, told);
      assertTrue(history, story, where, count);
    }
    // To look things up is faster than to test them.
    for (const { story, where } of questions(history, randomFrom(78), 8, 20)) assertTold(history, diary, story, where, told);
    console.log(`# ${file}: ${JSON.stringify(count)} ${JSON.stringify(told)}`);
    assert.ok(count.confirmed > 5 && count["not needed"] > 5);
  });
}

test("stories about random programs are true", () => {
  const count = {}, told = {};
  for (let seed = FIRST; seed < FIRST + PROGRAMS; seed++) {
    const history = randomHistory(seed), diary = diaryOf(history);
    for (const { story, where } of questions(history, randomFrom(seed + 5), 2, 6)) {
      assertGood(story, `program ${seed}, ${where}`);
      assertTold(history, diary, story, `program ${seed}, ${where}`, told);
      assertTrue(history, story, `program ${seed}, ${where}`, count);
    }
  }
  console.log(`# ${JSON.stringify(count)} ${JSON.stringify(told)}`);
});

test("the first step is the last store that changed the pixel", () => {
  const history = played(GAMES[0], 6, 3), random = randomFrom(12), stores = [];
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

test("a bar that was moved and then turned", () => {
  // A loop paints a square line by line and works out the next place each time. That is one
  // and the same reason for all lines. And that it was painted again for the turn key is no
  // reason for its place.
  const history = scripted(SQUARES, [[3, 0], [0.5, 1], [3, 0], [5, 8], [2, 0], [5, 0]]), [x] = middle(1, 0);
  for (let y = 0; y < 7; y++) {
    const { answer, branches } = explainPixel(history, history.cycle, x, y);
    assert.equal(answer, "Because you pressed the left key 0.2 seconds ago.");
    assert.deepEqual(branches.map(({ title }) => title), ["Why in this row?", "Why this colour?"], `line ${y}`);
  }
});

test("a program that waits for keys in loops and in a function", () => {
  // left, start, right, start, right
  const history = scripted(program("tests/why/title.pane"), [[5, 0], [10, 1], [3, 0], [20, 32], [4, 0], [17, 2], [5, 0], [9, 32], [2, 0], [31, 2], [2, 0], [20, 0]]);
  // Where do the main line and the branches end? In the number of a press, or in a number of the program.
  const endOf = ({ press, isConstant, loop, kind }) => press?.index ?? (isConstant ? "number" : loop ? "loop" : kind), NUMBER = { colour: "number" };
  const ends = y => {
    const { steps, branches } = explainPixel(history, history.cycle, 9, y);
    return { main: endOf(steps.at(-1)), ...Object.fromEntries(branches.map(b => [b.part, endOf(b.steps.at(-1))])) };
  };
  assert.deepEqual(ends(1), { main: "program", column: "loop", row: "number", ...NUMBER });
  assert.deepEqual(ends(3), { main: 0, column: "loop", row: "number", ...NUMBER });
  // Line 6 was painted in round 1 and line 7 in round 2. If the first start key is left out, the
  // second one does the same as the first did. So line 6 is due to the left key.
  assert.deepEqual(ends(6), { main: 0, column: "loop", ...NUMBER });
  assert.deepEqual(ends(7), { main: 3, column: "loop", ...NUMBER });
  // Lines 21 and 22 were painted when the right key had ended a round with a break. The first
  // of the two presses is not needed, because the second one would have done the same.
  assert.deepEqual(ends(21), { main: 0, column: "loop", ...NUMBER });
  assert.deepEqual(ends(22), { main: 4, column: "loop", place: 3, ...NUMBER });
});

// Small programs, each with one habit, and what is told about them: the answer, the main
// line, the branches, and the press that the story does not lead to.
const WALK = `
var column                      # where it stands
var stopped                     # 1 when it stands at the wall

fun is_open(x):                 # is there room?
    if x >= 5:
        return 0
    return 1

fun main():
    while 1:
        sleep()
        if KEYS & 2:
            if is_open(column + 1):
                column += 1
            else:
                stopped = 1
`;
const HABITS = [
  {
    // The column and the row stand in the same statement. main paints, too, but it is the whole program.
    habit: "numbers of the program, after a pause", keys: [[40, 0]], subject: [24, 4], source: `
fun dot(x, y, colour):          # paints one dot
    screen[y * 16 + x] = colour

fun main():
    for i in 0..20:             # it stays dark for a while
        sleep()
    dot(3, 4, 0x5555)
    while 1:
        sleep()
`,
    told: ["Because time passed: the program did this by itself.", [
      "This pixel was painted teal 0.3 seconds ago, by `dot` (paints one dot).",
      "It was painted at that moment because the program had waited for this tick of the clock.",
    ], {
      "Why in this place?": ["It was painted in this place because the program says so: `dot(3, 4, 0x5555)`."],
      "Why this colour?": ["It was painted teal because the program says so: `dot(3, 4, 0x5555)`."],
    }],
  }, {
    // It is no answer that the pixel was dark before.
    habit: "something that is added to the picture", keys: [[10, 0]], subject: [1, 0], source: `
fun main():
    screen[0] += 3              # a white dot
    screen[0] += 4              # a teal one beside it
    while 1:
        sleep()
`,
    told: ["Because the program does this when it starts, 0.2 seconds ago.", [
      "This pixel was painted teal 0.2 seconds ago, by `main`.",
      "It was painted at that moment because the program does this once, when it starts.",
    ], {}],
  }, {
    // It is no answer that gaps began with 0. That the key mattered is not in the way back from
    // the pixel, because it kept a statement from being run. It is found by leaving it out.
    habit: "a number that was counted up, and a statement that did not run", keys: [[9.5, 1], [3, 0], [10, 0]], subject: [0, 3], source: `
var row words[4]

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            row[2] = 1          # a stone
        gaps = 0
        for i in 0..4:
            if row[i] == 0:
                gaps += 1
        screen[gaps * 16] = 3
`,
    told: ["Because time passed: the program did this by itself.", [
      "This pixel was painted white 0.2 seconds ago, by `main`.",
      "It was painted at that moment because the clock ticked: the program does this at every tick, 64 times a second.",
    ], {}, "If you had not pressed the left key 0.2 seconds ago, this pixel would be dark."],
  }, {
    // Both the copy and what was copied are told, if the copy was made later.
    habit: "a value that was kept for later", keys: [[9.5, 1], [3, 0], [20, 2], [1, 0], [10, 0]], subject: "look", source: `
var next_look = 1               # the colour that comes next
var look                        # the colour now

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            next_look = 3
        if KEYS & 2:
            look = next_look    # a new one
`,
    told: ["Because you pressed the right key 0.2 seconds ago.", [
      "`look` changed from 0 to 3 (a new one), 0.2 seconds ago.",
      "`look` changed at that moment because you pressed the right key 0.2 seconds ago.",
    ], {
      "Why this value?": [
        "`look` got this value because `next_look` (the colour that comes next) had changed from 1 to 3, 0.4 seconds earlier.",
        "`next_look` changed at that moment because you pressed the left key 0.5 seconds ago.",
      ],
    }],
  }, {
    // There was room. But that is not why the function was asked.
    habit: "a question that is asked before every step", keys: [[9.5, 2], [2, 0], [20, 0]], subject: "column", source: WALK,
    told: ["Because you pressed the right key 0.3 seconds ago.", [
      "`column` (where it stands) went from 0 to 2 in 2 steps, the last one 0.3 seconds ago.",
      "The last of these steps came because you pressed the right key 0.3 seconds ago.",
    ], {}],
  }, {
    habit: "a key that is still held when it has an effect", keys: [[9.5, 2], [6, 0], [20, 0]], subject: "stopped", source: WALK,
    told: ["Because you pressed the right key 0.4 seconds ago.", [
      "`stopped` (1 when it stands at the wall) changed from 0 to 1, 0.3 seconds ago.",
      "`stopped` changed at that moment because you still held the right key, pressed 0.4 seconds ago.",
    ], {}],
  }, {
    // The same statement moves it to both sides. Only steps to the same side are told as one.
    habit: "steps forth and back", keys: [[9.5, 2], [3, 0], [9, 1], [1, 0], [20, 0]], subject: "x", source: `
var x                           # where it stands

fun walk(dx):
    x += dx                     # one step

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            walk(-1)
        if KEYS & 2:
            walk(1)
`,
    told: ["Because you pressed the left key 0.3 seconds ago.", [
      "`x` went from 3 to 2 (one step), 0.3 seconds ago.",
      "`x` changed at that moment because you pressed the left key 0.3 seconds ago.",
    ], {}],
  }, {
    // new_game waits for a tick, but it does not run at every tick.
    habit: "a single tick on the way", keys: [[9.5, 32], [2, 0], [20, 0]], subject: "level", source: `
var level                       # how fast it goes

fun new_game():
    screen[0] = 0
    sleep()
    level = 1                   # slow

fun main():
    while 1:
        sleep()
        if KEYS & 32 and level == 0:
            new_game()
`,
    told: ["Because you pressed the start key 0.3 seconds ago.", [
      "`level` changed from 0 to 1 (slow), 0.3 seconds ago.",
      "`level` changed at that moment because you pressed the start key 0.3 seconds ago.",
    ], {}],
  }, {
    // The last key that was needed kept the lamp from going out: no way leads there. So the
    // story goes to an earlier one, although the clock is nearer.
    habit: "a key further back than the clock", keys: [[9.5, 1], [3, 0], [9, 2], [3, 0], [50, 0]], subject: [0, 0], source: `
var next_look = 1               # the colour that comes next
var look = 1                    # the colour of the lamp
var held                        # 1 when it must not go out

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            next_look = 3
        if KEYS & 2:
            held = 1
        if (TIME >> 19) >= 1:
            look = next_look
        if (TIME >> 19) >= 2 and held == 0:
            look = 0
        screen[0] = look
`,
    told: ["Because you pressed the left key 1 second ago.", [
      "This pixel was painted white 0.7 seconds ago, by `main`.",
      "It was painted white because `look` (the colour of the lamp) had changed from 1 to 3.",
      "`look` got this value because `next_look` (the colour that comes next) had changed from 1 to 3, 0.3 seconds earlier.",
      "`next_look` changed at that moment because you pressed the left key 1 second ago.",
    ], {
      "Why at that moment?": ["It was painted at that moment because the clock ticked: the program does this at every tick, 64 times a second."],
    }, "If you had not pressed the right key 0.8 seconds ago, this pixel would be dark."],
  }, {
    // A pause ends with a tick, but why was there a pause? The row is another matter: there
    // the ticks were counted, and the clock is the answer.
    habit: "a pause, and a wait that is counted", keys: [[3.5, 2], [2, 0], [15, 1], [3, 0], [20, 0]], subject: [16, 1], source: `
var column                      # where the stone is
var line                        # how far down it is
var waited                      # how many ticks it has been there
var look = 1                    # its colour
var held                        # the keys that were down in the last tick
var pressed                     # the keys that went down in this tick

fun next_stone():
    for i in 0..9:              # a pause
        sleep()
    look = 3                    # the next stone is white

fun drop():
    next_stone()

fun main():
    while 1:
        sleep()
        pressed = KEYS & ~held
        held = KEYS
        if pressed & 2:
            drop()
        if pressed & 1:
            column = 2          # to the side
        waited += 1
        if waited == 20:
            waited = 0
            line += 1           # one line down
        screen[line * 16 + column] = look * 0x5555
`,
    told: ["Because you pressed the left key 0.4 seconds ago.", [
      "This pixel was painted white 0.2 seconds ago, by `main`.",
      "It was painted in this column because `column` had changed from 0 to 2 (to the side), 0.1 seconds earlier.",
      "`column` changed at that moment because you pressed the left key 0.4 seconds ago.",
    ], {
      "Why in this row?": [
        "It was painted in this row because `line` had gone from 0 to 1 (one line down).",
        "`line` changed at that moment because `waited` (how many ticks it has been there) had gone from 0 to 20 in 20 steps.",
        "The last of these steps came because the clock ticked: the program does this at every tick, 64 times a second.",
      ],
      "Why this colour?": [
        "It was painted white because `look` had changed from 1 to 3 (the next stone is white), 0.3 seconds earlier.",
        "`look` changed at that moment because you pressed the right key 0.6 seconds ago.",
      ],
    }],
  }, {
    // What the function looked at says more about its answer than why it was asked.
    habit: "the answer of a function", keys: [[3.5, 4], [2, 0], [20, 1], [2, 0], [10, 0]], subject: "light", source: `
var door                        # 1 when it is open
var light                       # 1 when one can see something

fun is_open():                  # is the door open?
    return door

fun main():
    while 1:
        sleep()
        if KEYS & 4:
            door = 1            # somebody opens it
        if KEYS & 1:
            light = is_open()   # somebody looks
`,
    told: ["Because you pressed the left key 0.2 seconds ago.", [
      "`light` changed from 0 to 1 (somebody looks), 0.2 seconds ago.",
      "`light` changed at that moment because you pressed the left key 0.2 seconds ago.",
    ], {
      "Why this value?": [
        "`light` got this value because `door` had changed from 0 to 1 (somebody opens it), 0.3 seconds earlier.",
        "`door` changed at that moment because you pressed the down key 0.5 seconds ago.",
      ],
    }],
  }, {
    // The program asks at every tick whether there is room. That is not why the leaf moves.
    habit: "a question that is asked at every tick", keys: [[3.5, 2], [2, 0], [15, 4], [3, 0], [1, 0]], subject: [32, 0], source: `
var column                      # where the leaf is
var look = 1                    # its colour
var wind                        # 1 when it blows
var waited                      # how many ticks the leaf has been there

fun is_free(x):                 # is there room for the leaf?
    return x < 8

fun main():
    while 1:
        sleep()
        if KEYS & 2:
            wind = 1
        if KEYS & 4:
            look = 3
        waited += is_free(column)
        if waited >= 5:
            waited = 0
            if wind == 1 and is_free(column + 1):
                column += 1     # one step to the right
        screen[column] = look * 0x5555
`,
    told: ["Because you pressed the down key 0.06 seconds ago.", [
      "This pixel was painted white 0.05 seconds ago, by `main`.",
      "It was painted white because `look` (its colour) had changed from 1 to 3.",
      "`look` changed at that moment because you pressed the down key 0.06 seconds ago.",
    ], {
      "Why in this column?": [
        "It was painted in this column because `column` had gone from 0 to 4 in 4 steps (one step to the right), the last one 0.02 seconds earlier.",
        "The last of these steps came because `wind` (1 when it blows) had changed from 0 to 1, 0.3 seconds earlier.",
        "`wind` changed at that moment because you pressed the right key 0.3 seconds ago.",
      ],
    }],
  },
];

for (const { habit, source, keys, subject, told } of HABITS) {
  test(`a story about ${habit}`, () => {
    const history = scripted(compile(source, { name: "habit" }), keys), { cycle } = history, textsOf = steps => steps.map(({ text }) => text);
    const story = typeof subject === "string" ? explainVariable(history, cycle, subject) : explainPixel(history, cycle, ...subject);
    const branches = Object.fromEntries(story.branches.map(({ title, steps }) => [title, textsOf(steps.slice(1))]));
    assert.deepEqual([story.answer, textsOf(story.steps), branches, ...story.also ? [story.also.text] : []], told);
    assertTold(history, diaryOf(history), story, habit, {});
  });
}

test("what the program says about its loops and numbers", () => {
  const history = new History(compile(`
const LINES = 2                 # lines of a dot, there is one more that stays dark

# The pictures of the dots, 2 lines for each. The first one is empty.
table dots halves = 0, 0, 1, 2, 3, 0x33

# The colours for 0, 1 and 2 dots, 3 in all. They are not mixed.
table colours bytes = 0, 0b01, 0b11

fun paint_dot(x, kind):         # paints one dot
    for i in 0..LINES:
        screen[i * 16 + x] = dots[kind * LINES + i]
    screen[80 + x] = colours[kind]

fun mark(place):
    screen[place] = 0x5555

fun main():
    for x in 0..3:              # one dot after the other, from the left
        paint_dot(x, x)
    mark(40)                    # KEYS do not matter here
    while 1:
        sleep()
`, { name: "dots" }));
  history.advance(4 * TICK_CYCLES);
  const told = (x, y) => stepsOf(explainPixel(history, history.cycle, x, y)).slice(1).map(({ text }) => text).sort();
  // Every question has its own answer. That the program does it once says nothing about the column.
  assert.deepEqual(told(16, 1), [
    "It was painted at that moment because the program does this once, when it starts.",
    "It was painted in this column because the loop `for x in 0..3` (one dot after the other) had come to 2.",
    "It was painted in this row because the loop `for i in 0..LINES` (lines of a dot) had come to 1.",
    "It was painted white because `dots[5]` (the pictures of the dots) is 51: a number of the program that never changes.",
  ]);
  assert.ok(told(16, 5).includes("It was painted white because `colours[2]` (the colours for 0, 1 and 2 dots) is 3: a number of the program that never changes."));
  assert.ok(told(64, 2).includes("It was painted in this place because the program says so: `mark(40)` (KEYS do not matter here)."));
});

test("single bits of a variable", () => {
  const history = scripted(compile(`
var lamps                       # one bit for every lamp that is on

fun main():
    while 1:
        sleep()
        if KEYS & 1:
            lamps = lamps | 1   # the first one goes on
        if KEYS & 2:
            lamps = lamps | 2   # the second one goes on
        if KEYS & 4:
            screen[0] = (lamps & 1) * 3
`, { name: "lamps" }), [[3.5, 1], [2, 0], [10, 2], [2, 0], [10, 4], [2, 0], [10, 0]]);
  const { branches: [{ steps: [, lamp, key] }] } = explainPixel(history, history.cycle, 0, 0);
  assert.equal(lamp.bits, 1);
  assert.equal(lamp.text, "It was painted white because `lamps & 1` had changed from 0 to 1 (the first one goes on), 0.4 seconds earlier.");
  // As a whole it was changed once more, by the second key.
  assert.equal(lamp.note, "`lamps & 1` was set to the same value 3 more times after that. That changed nothing.");
  assert.equal(key.text, "`lamps & 1` changed at that moment because you pressed the left key 0.6 seconds ago.");
});

test("a key that is down for a single cycle", () => {
  // The program sees the pads as they were two cycles before it reads them.
  const image = compile("var seen\n\nfun main():\n    while 1:\n        sleep()\n        if KEYS & 1:\n            seen += 1\n", { name: "short" });
  const nobody = scripted(image, [[4, 0]]), reads = [];
  eachInstruction(nobody, ({ cycle, pc }) => { if (decode(image.rom[pc >>> 2]).name === "lw" && cycle > 2 * TICK_CYCLES) reads.push(cycle); });
  for (const [before, seen] of [[KEY_DELAY + 1, 0], [KEY_DELAY, 1], [KEY_DELAY - 1, 0]]) {
    const history = new History(image), down = reads[0] - before;
    history.advance(down - history.cycle);
    history.setKeys(1);
    history.advance(1);
    history.setKeys(0);
    history.advance(TICK_CYCLES);
    const { subject, steps } = explainVariable(history, history.cycle, "seen");
    assert.deepEqual([subject.value, steps.at(-1).press?.down], [seen, seen ? down : undefined], `down ${before} cycles before the program looks`);
  }
});

test("lengths of time", () => {
  const seconds = [0.0156, 0.0943, 0.096, 0.96, 1.02, 3.249, 9.94, 9.96, 59.6, 119.4, 121, 600];
  assert.deepEqual(seconds.map(s => duration(s * 2 ** 20)), ["0.02 seconds", "0.09 seconds", "0.1 seconds", "1 second", "1 second", "3.2 seconds", "9.9 seconds", "10 seconds", "60 seconds", "119 seconds", "2 minutes", "10 minutes"]);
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

test("a key press whose work the next one would have done", () => {
  const image = compile(`
var place                       # where the pair stands

fun dot(x):                     # paints one dot
    screen[x] = 0xFFFF

fun pair(x):                    # paints two dots
    dot(x)
    dot(x + 1)

fun main():
    while 1:
        sleep()
        if KEYS & 2:
            place += 1
            pair(place)
`, { name: "pair" });
  // The third dot is painted with the first press, and with the second one again.
  const history = scripted(image, [[9.5, 2], [1, 0], [12, 2], [1, 0], [10, 0]]), [, second] = presses(history), story = explainPixel(history, history.cycle, 2 * 8, 0);
  assert.equal(story.steps[0].text, "This pixel was painted white 0.4 seconds ago, by `pair` (paints two dots).");
  const { instead, pair, text } = checkStep(history, story, story.steps.at(-1));
  assert.deepEqual([instead.fn, instead.code, instead.isBefore, pair], ["pair", "screen[x] = 0xFFFF", false, { press: second, value: 0 }]);
  assert.equal(text, "Tested: this pixel would look the same without this key press. `pair` would have painted it white 0.2 seconds later. But if you had not pressed the right key 0.2 seconds ago either, it would be dark.");
});

test("the key that starts a game, pressed again", () => {
  const image = compile("fun main():\n    while 1:\n        sleep()\n        if KEYS & 32:\n            screen[0] = 0\n            screen[0] = 3\n", { name: "start" });
  // Between the two there are more presses than those that are tried out around every press.
  const others = Array.from({ length: 10 }, () => [[2, 1], [2, 0]]).flat(), history = scripted(image, [[9.5, 32], [2, 0], ...others, [9, 32], [1, 0], [9, 0]]);
  const story = explainPixel(history, history.cycle, 0, 0), all = presses(history), key = story.steps.at(-1);
  assert.deepEqual([key.press, story.isNeeded, story.either, story.also], [all.at(-1), false, null, null]);
  const { outcome, instead, pair, text } = checkStep(history, story, key);
  assert.deepEqual([outcome, instead.isBefore, pair], ["not needed", true, { press: all[0], value: 0 }]);
  assert.equal(text, "Tested: this pixel would look the same without this key press. `main` had painted it white 0.8 seconds earlier, and nothing would have changed that. But if you had not pressed the start key 1 second ago either, it would be dark.");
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
    const further = search();
    further.to(() => false);                     // it has been everywhere, and still gives only what was asked for
    ends.forEach((c, end) => assert.equal(further.to(({ id }) => id === end, most) !== null, c <= most));
    for (const s of [search(), further]) assert.deepEqual(s.all(() => true, most).map(way => way.link.node.id).sort(), ends.flatMap((c, i) => c <= most ? [i] : []));
  }
});
