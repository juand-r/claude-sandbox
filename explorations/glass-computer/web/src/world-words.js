// The words of two worlds: which moments have a name, and what is seen there.
//
// All of it comes from the two runs, from the program with its comments, and from the chip.
// Nothing about the game is written down here. What stands between ` and ` is a name or a line
// of the program. The words about a broken chip are in broken-words.js.
import { CLOCK, TICK } from "./engine.js";
import { brief } from "./growth.js";
import { KEY_NAMES, ago, capital, count, hex } from "./words.js";

const LISTED = 5;                                      // most names in one sentence
const LOOKS = CLOCK / TICK;                            // how often in a second the program wakes up
const LONG_WAIT = 16;                                  // cycles between the press and the look that are worth a word
const ROWS = 4096;                                     // of the program memory

const code = (text) => `\`${text}\``;
export const nameOf = ({ name, index }) => (index === null || index === undefined ? name : `${name}[${index}]`);
/** "a", "a and b", "a, b and c", "a, b and 7 more" */
export function listed(names, most = LISTED) {
  const shown = names.length > most ? [...names.slice(0, most - 1), `${names.length - most + 1} more`] : names;
  return shown.length < 2 ? shown.join("") : `${shown.slice(0, -1).join(", ")} and ${shown.at(-1)}`;
}
/** Comments of the program begin with a small letter and end anywhere: the first part of one. */
const short = (doc) => doc.split(/[,;:.](?:\s|$)/)[0].trim();

/** How a pixel looks in the two worlds. Its colours have no names here: in this lens amber and teal stand for the worlds. */
const lit = (pixel, a, b) => (pixel.a && pixel.b ? `of one colour ${a} and of another ${b}` : pixel.a ? `lit ${a} and dark ${b}` : `dark ${a} and lit ${b}`);

/** "1 wire of 3,372 differs", "14 wires of 3,372 differ" */
export const wiresDiffer = (n, all) => `${count(n)} ${n === 1 ? "wire" : "wires"} of ${count(all)} ${n === 1 ? "differs" : "differ"}`;

/** What the two worlds are called in the middle of a sentence. */
export function worldNames({ press, instead }) {
  return instead === null ? ["with the press", "without it"] : [`with the ${KEY_NAMES[press.key]} key`, `with the ${KEY_NAMES[instead]} key`];
}

/** The question that a pair of worlds answers. who: "you", or "the autopilot". now: the present cycle.
 *  short: for the opening, which shows the key meanwhile. */
export function question({ press, instead }, who, now) {
  return {
    what: `${capital(who)} pressed the ${KEY_NAMES[press.key]} key ${ago(now - press.down)}.`,
    if: instead === null ? `What if ${who === "you" ? "you" : "it"} had not?` : `What if it had been the ${KEY_NAMES[instead]} key?`,
    short: instead === null ? `What if ${who} had not pressed this key?` : `What if it had been the ${KEY_NAMES[instead]} key?`,
  };
}

/** The statement to which an instruction belongs: { line, text, doc }, or null. */
export function statement(program, at) {
  const { stmts, stmt } = program.debug, s = at === null || at === undefined ? null : stmts[stmt[at]];
  return s ?? null;
}
/** Where a program goes on. */
function whereTo(program, at, inLines) {
  if (at >= program.rom.length) return `at address ${hex(4 * at)}, where there is no program`;
  return inLines ? `in line ${statement(program, at).line}` : `at instruction ${at}`;
}

/** Which of the variables that differ first is told? The one through which the press gets into the
 *  picture. `story` is the answer to the question why a pixel is lit that only world a has
 *  (past.story). Its latest step about one of these variables names it. Without such a step it is the
 *  first one that differs after the ways have parted: before that there are only copies of the keys. */
export function decisive({ variables, instruction }, story = null) {
  const told = story?.steps.map(({ place }) => variables.find(({ name, index }) => name === place?.variable && (index ?? null) === (place.index ?? null))).find(Boolean);
  return told ?? variables.find(({ cycle }) => instruction && cycle > instruction.cycle) ?? variables[0] ?? null;
}

/** The moments that have a name, in the order in which they come:
 *  [{ id, lane, cycle, title, code, text, short, place }]
 *    cycle   what is on the wires and in the memory there shows it
 *    lane    of the strip, see growth.js
 *    short   the same in a few words, for the opening: it has to be read in two seconds
 *    place   for Places.resolve, or { places: [...] } for more than one
 *  found: { firsts, variable, wires }, from past.split and decisive(); wires: how many differ in the first cycle.
 *  As long as firsts is null only the first moment is known. */
export function momentsOf({ program, change, wireCount }, { firsts, variable, wires }) {
  const { press, instead } = change, [a, b] = worldNames(change), key = KEY_NAMES[press.key], out = [], wait = firsts?.read ? firsts.read.cycle - press.down : 0;
  const alone = instead === null ? [a, "without the press"] : [a, b];
  out.push({
    id: "wire", lane: "wires", cycle: press.down, title: "One pad", place: { pad: `key[${press.key}]` }, code: null,
    text: `${instead === null ? `The pad of the ${key} key is high ${a} and low ${b}.` : `The pad of the ${key} key is high in one world, that of the ${KEY_NAMES[instead]} key in the other.`} On the whole chip ${wiresDiffer(wires, wireCount)}.`
      + (wait > LONG_WAIT ? ` The program looks at the keys ${count(LOOKS)} times a second and sleeps in between. It saw this press ${brief(wait)} later.` : ""),
    short: `At first ${wiresDiffer(wires, wireCount)}.`,
  });
  if (firsts) out.push(...laterMoments({ program, names: [a, b], alone }, { ...firsts, variable }));
  return out.sort((x, y) => x.cycle - y.cycle);
}

/** Where the ways part, the first number and the first pixel, for any two worlds. names: what they are called in a
 *  sentence. alone: the same without the other world beside it. each: "world", or "chip". */
export function laterMoments({ program, names: [a, b], alone, each = "world" }, { instruction, variable, variables, pixel }) {
  const out = [];
  if (instruction) {
    const here = statement(program, instruction.at), goes = [instruction.a, instruction.b], lines = goes.map((at) => statement(program, at)?.line), byLines = lines.every(Boolean) && lines[0] !== lines[1], seen = goes.filter((at) => at !== null && at < ROWS);
    const way = goes.some((at) => at === null) ? `In one of the two ${each}s the program stops here.` : `${capital(a)} the program goes on ${whereTo(program, goes[0], byLines)}, ${b} ${whereTo(program, goes[1], byLines)}.`;
    out.push({
      id: "ways", lane: "wires", cycle: instruction.cycle + 1, title: "The ways part", code: here && { line: here.line, text: here.text }, text: `${way}${seen.length > 1 ? ` Now two rows of the program are lit, one for each ${each}.` : ""}`,
      short: seen.length > 1 ? "Here the ways part: two rows are lit, not one." : "Here the ways part.", place: { places: seen.map((at) => ({ instruction: at })) },
    });
  }
  if (variable) {
    const { doc = "", signed, elem } = program.debug.globals.find(({ name }) => name === variable.name), others = variables.filter((v) => v !== variable && v.cycle < variable.cycle).map((v) => code(nameOf(v))), wrote = statement(program, variable.by?.a ?? variable.by?.b);
    const unused = 32 - 8 * elem, value = (v) => (signed ? (v << unused) >> unused : v >>> 0);
    out.push({
      id: "number", lane: "memory", cycle: variable.cycle + 1, title: "A number", code: wrote && { line: wrote.line, text: wrote.text, doc: wrote.doc },
      text: `${code(nameOf(variable))}${doc ? ` (${short(doc)})` : ""} is ${value(variable.a)} ${a} and ${value(variable.b)} ${b}.${others.length ? ` Before it ${listed(others)} ${others.length > 1 ? "have" : "has"} begun to differ.` : ""}`,
      short: `Then a number: ${code(nameOf(variable))} is ${value(variable.a)} ${a}, ${value(variable.b)} ${b}.`, place: { variable: variable.name, index: variable.index },
    });
  }
  if (pixel) {
    out.push({
      id: "pixel", lane: "pixels", cycle: pixel.cycle + 1, title: "The first pixel", code: null, text: `The pixel in column ${pixel.x}, line ${pixel.y} of the screen is ${lit(pixel, a, b)}.`,
      short: `The first pixel: ${pixel.a && pixel.b ? `another colour ${each === "world" ? "in" : "on"} each ${each}` : `lit ${alone[pixel.a ? 0 : 1]}`}.`, place: { pixel: [pixel.x, pixel.y] },
    });
  }
  return out;
}

/** What is to be said about the end: { title, text, short }. counts: what differs now, see Twin.count().
 *  meet: the cycle from which on nothing differs, or null. */
export function endOf({ change, totals }, { firsts, meet, until, counts }) {
  const { press } = change, passed = until - press.down;
  if (meet !== null) {
    const unseen = !firsts.read;
    return {
      title: "The same again",
      text: `${unseen ? "The program never saw this press: it began and ended between two looks at the keys. " : ""}${brief(meet - press.down)} after the press both worlds are the same in every bit. From there on it has left no trace.`,
      short: `${brief(meet - press.down)} later both worlds are the same again. The press has left no trace.`,
    };
  }
  const { pixels, memory, registers, wires } = counts, quiet = memory && !registers && wires === 0;
  const state = memory === 0
    ? "The memory is the same in both worlds."
    : `${count(memory)} bits of memory of ${count(totals.memory)} and ${count(pixels)} pixels of ${count(totals.pixels)} differ.`;
  return {
    title: `Now, ${brief(passed)} after the press`,
    text: `${state}${quiet ? " At this moment no wire differs. Only the memory keeps the difference." : ""}`,
    short: `${brief(passed)} later ${count(pixels)} pixels and ${count(memory)} bits of memory differ.`,
  };
}
