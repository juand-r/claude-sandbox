// Asks a recorded game about random pixels: what the stories say, how their checks come
// out, how long it takes, and how much memory.
//
//   node tests/why/stories.mjs read long 10 7 [lit|dark|variables]     ten stories, with what the checks found
//   node tests/why/stories.mjs count long 100 7 [lit|dark|variables]   how the checks of a hundred stories come out
//   node tests/why/stories.mjs speed long 100 7                        how long a hundred answers and their checks take
//   node --expose-gc tests/why/stories.mjs size long 10                how large the history of ten minutes is
//
// long: the name of a run in tests/runs/. 7: where the random numbers start. The runs belong
// to one version of the game. With another one the script stops.
import { check, play } from "../../emu/runs.mjs";
import { Machine } from "../../emu/machine.mjs";
import { causeMap, NOBODY } from "../../why/causemap.mjs";
import { CYCLES_PER_SECOND, History, presses } from "../../why/history.mjs";
import { screenOf, WIDTH } from "../../why/moment.mjs";
import { checkStep, explainPixel, explainVariable } from "../../why/why.mjs";
import { json, program, randomFrom, recorded } from "./play.mjs";

const [, , what, name = "long", count = "10", seed = "1", subject = "lit"] = process.argv;
const N = Number(count), random = randomFrom(Number(seed)), below = n => Math.floor(random() * n);
const EARLIEST = 0.1;                            // the first part of a run, with the title, is left out
const TRIES = 1000;                              // to hit a lit or a dark pixel

const image = program("game/blocks.pane"), run = json(`tests/runs/${name}.json`);
check(new Machine(image), run);                  // throws if the run was recorded with another program
const history = recorded(image, run);

/** A random question about a moment: { where, story }. */
function ask(h, cycle) {
  if (subject === "variables") {
    const variables = image.debug.globals.filter(g => g.name !== "screen"), v = variables[below(variables.length)], index = v.array ? below(v.count) : null;
    return { where: index === null ? v.name : `${v.name}[${index}]`, story: explainVariable(h, cycle, v.name, index) };
  }
  if (subject !== "lit" && subject !== "dark") throw new Error(`what is "${subject}"? One of lit, dark, variables`);
  const screen = screenOf(h.stateAt(cycle));
  let p = below(screen.length);
  for (let i = 0; i < TRIES && (screen[p] !== 0) !== (subject === "lit"); i++) p = below(screen.length);
  const [x, y] = [p % WIDTH, Math.floor(p / WIDTH)];
  return { where: `pixel ${x}, ${y}`, story: explainPixel(h, cycle, x, y) };
}

const someTime = (first = EARLIEST * history.cycle) => Math.floor(first + random() * (history.cycle - first));
const seconds = cycle => (cycle / CYCLES_PER_SECOND).toFixed(1);
const add = (counts, key) => { counts[key] = (counts[key] ?? 0) + 1; };

/** Prints numbers with their median and their largest. */
function table(title, rows) {
  console.log(`\n${title}`);
  console.table(Object.fromEntries(Object.entries(rows).map(([row, values]) => {
    const list = values.toSorted((a, b) => a - b), at = share => Number(list[Math.round(share * (list.length - 1))].toFixed(1));
    return [row, { times: list.length, median: at(0.5), "9 of 10": at(0.9), most: at(1) }];
  })));
}

const commands = {
  read() {
    for (let i = 1; i <= N; i++) {
      const cycle = someTime(), { where, story } = ask(history, cycle);
      const line = step => {
        const result = checkStep(history, story, step);
        return `${step.text}${step.note ? ` ${step.note}` : ""} [${result === null ? "nothing to test" : result.outcome}]`;
      };
      console.log(`\n### ${i}. ${where}, ${seconds(cycle)} seconds after the power came on\n\n${story.question} ${story.answer}\n`);
      story.steps.forEach((step, k) => console.log(`${k + 1}. ${line(step)}`));
      // A branch begins with the same store as the main line. It is told again only if other words are needed.
      for (const { title, steps } of story.branches) {
        console.log(`\n${title}\n`);
        for (const step of steps[0].text === story.steps[0].text ? steps.slice(1) : steps) console.log(`- ${line(step)}`);
      }
      if (story.also) console.log(`\n${story.also.text}`);
    }
  },

  count() {
    const kinds = {}, ends = {}, lengths = {}, others = {}, screens = [];
    for (let i = 0; i < N; i++) {
      const { story } = ask(history, someTime()), { kind, press } = story.steps.at(-1);
      add(ends, !press ? kind : story.either ? "one of two keys" : story.isNeeded ? "key, needed" : story.isNeeded === null ? "key, not tried" : "key, not needed");
      add(lengths, story.steps.length);
      if (story.also) add(others, "another press was needed, too");
      if (story.isInWork) add(others, "asked in the middle of the work");
      const branches = story.branches.flatMap(b => b.steps.slice(1));
      for (const [part, steps] of [["main line", story.steps], ["branches", branches]]) for (const step of steps) {
        const result = checkStep(history, story, step), row = kinds[`${part}: ${step.kind}`] ??= { confirmed: 0, "not needed": 0, "of these one of two": 0, "no verdict": 0, "nothing to test": 0 };
        row[result?.outcome ?? "nothing to test"]++;
        if (result?.pair) row["of these one of two"]++;
        if (result?.outcome === "confirmed" && step.kind === "key") screens.push(result.differing);
      }
    }
    console.log(`${name}, ${N} questions (${subject}), seed ${seed}`);
    console.table(kinds);
    console.log("the main line ends with", ends, "\nsteps on the main line", lengths, "\nand", others);
    if (screens.length > 0) table("pixels that are different without a press that was needed", { pixels: screens });
  },

  speed() {
    const wall = {}, work = {};
    const time = (row, doIt) => {
      const start = performance.now(), before = process.cpuUsage(), result = doIt(), { user, system } = process.cpuUsage(before);
      (wall[row] ??= []).push(performance.now() - start);
      (work[row] ??= []).push((user + system) / 1000);
      return result;
    };
    for (let i = 0; i < 20; i++) {
      time("the whole run with engine E alone", () => play(new Machine(image), run));
      time("the same with a history", () => recorded(image, run));
    }
    for (let i = 0; i < N; i++) {
      // A new history knows nothing yet, as on a page that has not been asked before.
      const h = recorded(image, run), cycle = someTime(h.cycle - 30 * CYCLES_PER_SECOND), { story } = time("the first answer, for a moment in the last 30 seconds", () => ask(h, cycle));
      time("a second answer about the same moment", () => ask(h, cycle));
      for (const step of story.steps) if (step.change) time(step.kind === "key" ? "check of a key press" : "check of another step", () => checkStep(h, story, step));
    }
    for (let i = 0; i < 10; i++) {
      const h = recorded(image, run), start = performance.now();
      let first = null;
      const map = time("the screen by cause, at the end of the run", () => causeMap(h, h.cycle, () => { first ??= performance.now() - start; }));
      (wall["until the first press of it is done"] ??= []).push(first);
      if (i === 0) console.log(`${map.presses.length} presses, ${new Set(map.owner.filter(o => o !== NOBODY)).size} of them own something`);
    }
    console.log(`${name}: ${seconds(run.cycles)} seconds of play with ${presses(history).length} presses. node ${process.version}`);
    table("milliseconds on the clock", wall);
    table("milliseconds of work", work);
  },

  size() {
    const { gc } = globalThis;
    if (!gc) throw new Error("start node with --expose-gc");
    const used = () => { gc(); const { heapUsed, arrayBuffers } = process.memoryUsage(); return heapUsed + arrayBuffers; };
    const before = used(), long = new History(image);
    // The run again and again, with the keys as they come. The game goes on from where it is.
    while (long.cycle < N * 60 * CYCLES_PER_SECOND) {
      const start = long.cycle;
      for (const [cycle, bits] of run.keys) { long.advance(start + cycle - long.cycle); long.setKeys(bits); }
      long.advance(start + run.cycles - long.cycle);
    }
    const played = used();
    for (let k = 0; k < long.snapshots.length; k++) long.record(k);
    const megabytes = bytes => (bytes / 1e6).toFixed(2);
    console.log(`${seconds(long.cycle)} seconds of play: ${long.snapshots.length} snapshots and ${long.keyEvents.length} key changes take ${megabytes(played - before)} MB, with all records of what was written ${megabytes(used() - before)} MB`);
  },
};

if (!commands[what]) throw new Error(`what to do? One of ${Object.keys(commands).join(", ")}`);
commands[what]();
