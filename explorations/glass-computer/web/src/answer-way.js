// The way from the key to the pixel as a list of stations: what is shown at each of them, and
// which words stand beside it. Only words and numbers, no picture, so that it can be tested in
// node. The camera and the light are in answer-flight.js.
//
//   stationsOf({ steps, found, program, subject, who }) -> [{ kind, links, step, place, wait, text, small, sum }, ...]
//     steps   the steps of a story or of one of its branches, the latest first
//     found   what chain() of why/chain.mjs says about them; its links go forwards in time
//     who     who pressed the key: "you", or "the autopilot"
//   wait: the time since the station before, as "0.3 seconds later", or ""
//
// Every link of the way belongs to exactly one station, in the same order, so the light of all
// stations together is the whole way, once. kind: "pad", "clock", "program", "sync", "read",
// "ask", "call", "step", "sum", "paint". sum: the link in which the adder is shown at work.
import { COLOURS } from "../../why/words.mjs";
import { CLOCK } from "./engine.js";
import { decode, duration, KEY_NAMES, number, round } from "./words.js";

const FEW = 3;                                   // instructions; a shorter sum is not worth a station of its own
const NAMED = 3;                                 // functions that are named when the program goes from one to the next
const AT_ONCE = 0.001;                           // seconds; a shorter wait is not told

/** Where a story begins, by the kind of its last step. */
export const FROM = { key: "key", clock: "clock", program: "program" };
export const nameOf = ({ name, index = null }) => `\`${name}${index === null ? "" : `[${index}]`}\``;
const capital = (text) => text[0].toUpperCase() + text.slice(1);
const isQuestion = (doc) => doc.trim().endsWith("?");
const firstPart = (doc) => doc.split(/[,;:.](?:\s|$)/)[0].trim();
const list = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`);

/** What a variable goes through in a step, in a few words. */
export function change({ result, values, repeat }) {
  const from = repeat ? values.find((v) => v.name === result.name)?.value ?? null : result.before, name = nameOf(result), to = number(result.value);
  return from === null || from === result.value ? `${name} becomes ${to}.` : `${name} goes from ${number(from)} to ${to}.`;
}

/** The answer of the program at a step of the kind "test". */
export function verdict({ code, values }, { functions }) {
  const call = values.find(({ name }) => name.endsWith(")")), doc = call && functions.find((f) => call.name.startsWith(`${f.name}(`))?.doc;
  return doc && isQuestion(doc) ? `${capital(doc.trim())} ${call.value ? "Yes." : "No."}` : `The program looks at this: \`${code}\``;
}

/** A step at which a story ends, if it is no key press. */
function origin({ kind, isPause, isTick, time, loop, table, isInitial, source, code }) {
  if (kind === "clock") return isTick && isPause ? "The clock ticks. The program has slept until this moment." : isTick ? "The clock ticks, 64 times a second, and the program looks what there is to do." : `The clock says ${number(time)}.`;
  if (loop) return `The loop has come to ${loop.name} = ${number(loop.value)}.`;
  if (table) return `${nameOf(table)} is ${number(table.value)}: a number of the program that never changes.`;
  if (isInitial && source) return `${nameOf(source)} has been ${number(source.value)} since the start.`;
  return `The program says so: \`${code}\``;
}

export function stationsOf({ steps, found, program, subject, who }) {
  const { debug, rom } = program, { functions, constants, globals, line, stmt } = debug, { links } = found;
  const first = steps.at(-1), last = steps[0], press = first.press ?? null;
  const opOf = ({ at }) => decode(rom[at]), textOf = ({ at }) => debug.stmts[stmt[at]]?.text ?? "";
  const fnOf = (at) => functions.find((f) => at >= f.start && at < f.end);
  const later = (a, b) => { const s = (b.cycle - a.cycle) / CLOCK; return s < AT_ONCE ? "" : `${s < 0.1 ? duration(s) : `${round(s)} ${round(s) === "1" ? "second" : "seconds"}`} later`; };
  const stations = [];
  let next = 0;                                  // the first link that has no station yet
  /** Takes the links up to number `to`, that one included. */
  const station = (kind, to, more) => { stations.push({ kind, links: links.slice(next, to + 1), step: null, wait: "", small: "", sum: null, ...more }); next = to + 1; };
  const lastWhere = (test, until) => { for (let i = until; i >= next; i--) if (test(links[i])) return i; return -1; };

  if (press) {
    const it = `the ${KEY_NAMES[press.key]} key`, read = next + 2;
    station("pad", 0, { step: first, place: { pad: `key[${press.key}]` }, text: `${who === "you" ? "You press" : `${capital(who)} presses`} ${it}. This pad goes from 0 to 1.` });
    station("sync", 1, { step: first, text: "Two flip-flops take the 1 over, one clock cycle apart." });
    const wait = later(links[1], links[read]), line0 = line[links[read].at];
    let to = read;
    while (to + 1 < links.length && line[links[to + 1].at] === line0) to++;
    station("read", to, { step: first, wait, text: `The program looks at the keys and puts the 1 into ${/^ram\./.test(links[to].nets.at(-1)) ? "its memory" : "a register"}.` });
    // The first question that names this key.
    const bits = constants.filter(({ value }) => value === 1 << press.key).map(({ name }) => name);
    const isIt = (link) => opOf(link).kind === "branch" && bits.some((name) => new RegExp(`& ${name}\\b`).test(textOf(link)));
    const asked = links.findIndex((link, i) => i >= next && isIt(link)), until = steps.length > 1 ? links.findIndex(({ cycle }) => cycle === steps.at(-2).cycle) : links.length - 1;
    if (asked >= 0 && asked < until) station("ask", asked, { step: first, text: `Is it ${it}? Yes.` });
  } else station(first.kind, 0, { step: first, place: first.place, text: origin(first) });

  /** The calls that led from one step to the next, with the function that was reached. */
  const calls = (until) => {
    const jumps = links.slice(next, until).flatMap((link) => (opOf(link).kind === "jal" && opOf(link).rd ? [link.at + opOf(link).imm / 4] : []));
    if (!jumps.length) return;
    const to = lastWhere((link) => opOf(link).kind === "jal", until - 1), fns = jumps.map(fnOf), names = fns.map(({ name }) => `\`${name}\``), { doc } = fns.at(-1);
    station("call", to, { at: fns.at(-1).start, text: `So it goes on with ${names.length > NAMED ? `${names[0]}, and from there to ${names.at(-1)}` : list(names)}.`, small: doc });
  };
  for (const step of steps.slice(0, -1).toReversed()) {
    const to = links.findIndex(({ cycle }) => cycle === step.cycle);
    if (to < next) continue;                     // a statement that the way goes through together with the one before
    calls(to);
    if (step === last && step.kind === "paint") {
      // Numbers become the place or the pattern of a pixel in the adder. The last of these sums is shown.
      // In the statement that paints it is the first one, before the number becomes an address.
      const adds = (link) => { const op = opOf(link); return op.f3 === 0 && (op.kind === "op" ? !op.alt : op.kind === "opimm" && op.rs1 !== 0 && op.imm !== 0); };
      const before = lastWhere((link) => adds(link) && textOf(link) !== step.code, to - 1), sum = before >= 0 ? before : links.findIndex((link, i) => i >= next && i < to && adds(link));
      const from = links.findIndex((link, i) => i >= next && opOf(link).kind !== "jal");
      if (sum >= 0 && to - from > FEW) station("sum", to - 1, { sum: links[sum], text: { colour: "With this the program works out what to paint." }[steps[1].part] ?? "With this the program works out where to paint.", code: textOf(links[sum]) });
      station("paint", to, { step, place: step.place, text: subject.colour ? `This pixel turns ${COLOURS[subject.colour]}.` : "This pixel goes dark." });
    } else if (step.kind === "test") station("step", to, { step, place: step.place, text: verdict(step, debug) });
    else {
      const wait = later(links[Math.max(0, next - 1)], links[to]), what = change(step), doc = globals.find(({ name }) => name === step.result.name)?.doc ?? "";
      station("step", to, { step, place: step.place, wait, text: what, small: doc ? firstPart(doc) : "" });
    }
  }
  return stations;
}
