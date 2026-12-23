// The sentences of a story. They use the comments, names and values of the program and the
// time, and nothing else. What stands between ` and ` is a name or a line of the program.
//
// A name can be explained by its comment, but only once, and there is at most one such
// explanation in a sentence: that of the statement, else that of the variable, else that of
// the function.

import { TICK_CYCLES } from "../emu/machine.mjs";
import { CYCLES_PER_SECOND, FIRST_CYCLE, KEY_NAMES } from "./history.mjs";

const TICKS_PER_SECOND = CYCLES_PER_SECOND / TICK_CYCLES;
const HELD = 2 * TICK_CYCLES;                    // a key that is seen later than this after the press is being held
export const COLOURS = ["dark", "teal", "amber", "white"];

/** A length of time: "0.05 seconds", "3.2 seconds", "12 seconds", "3 minutes". */
export function duration(cycles) {
  const seconds = cycles / CYCLES_PER_SECOND;
  if (seconds >= 120) return `${Math.round(seconds / 60)} minutes`;
  const number = Number(seconds.toFixed(seconds < 0.095 ? 2 : seconds < 9.95 ? 1 : 0));
  return `${number} ${number === 1 ? "second" : "seconds"}`;
}

/** The first part of a comment: "colour of every settled square, 0 is empty" -> "colour of every settled square". */
const short = doc => doc.replace(/^(and|or) /, "").split(/[,;:.](?:\s|$)/)[0].trim();

const isQuestion = doc => doc.trim().endsWith("?");
const nameOf = ({ name, index }) => index === null ? name : `${name}[${index}]`;
const code = text => `\`${text}\``;
const capital = text => text[0].toUpperCase() + text.slice(1);

export class Words {
  /** cycle: when the question is asked. colour: what colour the pixel has then, null for a
   *  question about a variable. who(press): who pressed a key: "you", or "the autopilot". */
  constructor(program, { cycle, colour, who }) {
    Object.assign(this, { program, cycle, colour, who });
    this.explained = new Set();                  // names whose comment has been told
  }

  /** Puts a sentence into every step, as its `text`, and into some a remark, as `note`. */
  tell(steps) {
    steps.forEach((step, i) => {
      step.text = i === 0 ? this.first(step) : this.because(steps[i - 1], step);
      step.note = this.repeats(step);
    });
    return steps;
  }

  /** Later writes of the same value: they are not the reason, but someone who looks for them should know. */
  repeats({ kind, repeats, result }) {
    if (repeats === 0) return "";
    const often = repeats === 1 ? "once more" : `${repeats} more times`;
    const what = kind === "paint" ? "It was painted in the same colour" : `${code(nameOf(result))} was set to the same value`;
    return `${what} ${often} after that. That changed nothing.`;
  }

  // ---- parts of sentences

  ago(cycle) {
    return this.cycle - cycle < TICK_CYCLES ? "just now" : `${duration(this.cycle - cycle)} ago`;
  }

  /** The comment on a name, in brackets, unless it has been told before. */
  explain(name, doc) {
    if (!doc || this.explained.has(name)) return "";
    this.explained.add(name);
    return ` (${isQuestion(doc) ? doc.trim() : short(doc)})`;
  }

  functionNamed(name) {
    return this.program.functions.find(f => f.name === name);
  }

  /** What happened to a variable, with the tense: "had" gone from 5 to 4, or "" for: went. */
  change({ result, repeat, isMove, comment, fn }, isBefore) {
    const { name, value, before } = result, own = nameOf(result), variable = this.program.byName.get(name);
    const steps = repeat ? ` in ${repeat.count} steps` : "", note = comment ? ` (${short(comment)})` : "";
    const about = note ? "" : this.explain(name, variable?.doc);
    if (before === value && repeat) return `${code(own)}${about} ${isBefore ? "had gone away" : "went away"} from ${value} and ${isBefore ? "come" : "came"} back${steps}${note}`;
    if (before === null) return `${code(own)}${about} ${isBefore ? "had been" : "was"} set to ${value}${note}`;
    const span = `from ${before} to ${value}${steps}${note}`;
    const by = note || about ? "" : this.explain(fn, this.functionNamed(fn).doc);
    if (by) return `${code(fn)}${by} ${isBefore ? "had changed" : "changed"} ${code(own)} ${span}`;
    return `${code(own)}${about} ${isMove ? (isBefore ? "had gone" : "went") : (isBefore ? "had changed" : "changed")} ${span}`;
  }

  // ---- whole sentences

  question({ name, index }, value) {
    return this.colour === null ? `Why is ${code(nameOf({ name, index }))} ${value}?` : `Why is this pixel ${COLOURS[value]}?`;
  }

  first(step) {
    const { fn, cycle, repeat } = step;
    if (this.colour !== null) return `This pixel was painted ${COLOURS[this.colour]} ${this.ago(cycle)}, by ${code(fn)}${this.explain(fn, this.functionNamed(fn).doc)}.`;
    return `${capital(this.change(step, false))}, ${repeat ? "the last one " : ""}${this.ago(cycle)}.`;
  }

  /** Every step but the first: "<what the step above says> because <this step>". */
  because(above, step) {
    const isSame = above.result && step.result && nameOf(above.result) === nameOf(step.result) && step.kind !== "test";
    if (isSame) return `Before that, ${this.event(above, step)}.`;
    return `${capital(this.consequence(above, step))} because ${this.event(above, step)}.`;
  }

  consequence(above, { relation, part }) {
    const { exit, repeat, result } = above;
    if (part !== null && this.colour !== null) {
      return { column: "it was painted in this column", row: "it was painted in this row", place: "it was painted in this place",
        colour: `it was painted ${COLOURS[this.colour]}`, time: "it was painted at that moment" }[part];
    }
    if (above.kind === "test") return "the answer was this";
    if (repeat) {
      const back = above.cycle - (exit ?? above).cycle, when = back < TICK_CYCLES ? "" : `, ${duration(back)} before the last one,`;
      const which = `${!exit ? "the last" : exit.index === repeat.count - 1 ? "the first" : "one"} of these steps${when}`;
      return relation === "control" ? `${which} came` : `in ${which} ${code(nameOf(result))} got its value`;
    }
    if (relation === "place") return `${code(nameOf(result))} was the place`;
    if (relation === "control") return `${code(nameOf(result))} changed at that moment`;
    return `${code(nameOf(result))} got this value`;
  }

  event(above, step) {
    const back = (above.exit ?? above).cycle - step.cycle, when = back < TICK_CYCLES ? "" : `, ${duration(back)} earlier`;
    switch (step.kind) {
      case "assign": case "store": return this.change(step, true) + (step.repeat && when ? `, the last one${when.slice(1)}` : when);
      case "test": return this.answered(step) + when;
      case "key": {
        const { press, seen } = step, who = this.who(press), key = KEY_NAMES[press.key], ago = this.ago(press.down);
        return seen - press.down > HELD ? `${who} still held the ${key} key, pressed ${ago}` : `${who} pressed the ${key} key ${ago}`;
      }
      case "clock":
        if (!step.isTick) return `the clock stood at ${step.time.toLocaleString("en-US")} cycles`;
        return step.isGuarded ? `the clock ticked: at every tick, ${TICKS_PER_SECOND} times a second, the program looks whether to do this`
          : `the clock ticked: the program does this at every tick, ${TICKS_PER_SECOND} times a second`;
      case "program":
        if (step.loop) return `the loop ${code(step.code.replace(/:$/, ""))} had come to ${step.loop.value}`;
        if (step.table) return `${code(nameOf(step.table))} is ${step.table.value}: a number of the program that never changes`;
        return step.isInitial ? "the program begins with this value" : "the program does this once, when it starts";
      default: throw new Error(`no words for a step of the kind ${step.kind}`);
    }
  }

  /** What a function had said when a test asked it. */
  answered({ values, code: text, result }) {
    const calls = values.filter(({ name }) => name.endsWith(")"));
    if (calls.length !== 1) return `the test ${code(text)} came out ${result.value === 0 ? "false" : "true"}`;
    const [{ name, value }] = calls, fn = name.replace(/\(.*/, ""), { doc } = this.functionNamed(fn);
    const about = this.explain(fn, doc);
    return isQuestion(doc) ? `the answer of ${code(name)}${about} was ${value === 0 ? "no" : "yes"}` : `${code(name)}${about} gave ${value}`;
  }

  /** The answer in one line, from the last step. isNeeded: would the pixel, or the variable, be
   *  different now without the press at the end? either: another press that would have been enough. */
  answer({ kind, press, isTick, table, loop, cycle }, { isNeeded, either, value }) {
    const pressed = p => `${this.who(p)} pressed the ${KEY_NAMES[p.key]} key ${this.ago(p.down)}`;
    switch (kind) {
      case "key":
        if (either) return `Because ${pressed(press)}, or because ${pressed(either)}: one of the two would have been enough.`;
        if (isNeeded === false) return `The ${KEY_NAMES[press.key]} key that ${this.who(press)} pressed ${this.ago(press.down)} led to this. But without it this ${this.colour === null ? `value would be ${value}` : `pixel would be ${COLOURS[value]}`} now too.`;
        return `Because ${pressed(press)}.`;
      case "clock": return isTick ? "Because time passed: the program did this by itself." : "Because of the time that the clock showed.";
      case "program":
        if (cycle === FIRST_CYCLE) return "Because nothing has changed it since the start.";
        if (loop) return "Because the program goes through all of them, one after the other.";
        return table ? "Because of a number that stands in the program." : `Because the program does this when it starts, ${this.ago(cycle)}.`;
      default: throw new Error(`no answer for a ${kind}`);
    }
  }

  /** The only step if nothing has ever changed a pixel or a variable. */
  untouched({ name, index }, value, repeats) {
    const what = this.colour !== null ? `This pixel has been ${COLOURS[value]}` : `${code(nameOf({ name, index }))} has been ${value}`;
    const often = repeats === 1 ? "once" : `${repeats} times`;
    return `${what} since the start.${repeats === 0 ? "" : ` It was ${this.colour !== null ? "painted in the same colour" : "set to the same value"} ${often}, which changed nothing.`}`;
  }

  /** What would be without a press. */
  otherwise(press, value) {
    const what = this.colour !== null ? `this pixel would be ${COLOURS[value]}` : `it would be ${value}`;
    return `If ${this.who(press)} had not pressed the ${KEY_NAMES[press.key]} key ${this.ago(press.down)}, ${what}.`;
  }

  /** The result of a check in words. result: see check.mjs. */
  tested(step, { outcome, failure, pixelBefore, pixelAfter, differing, instead, pair }) {
    const isPixel = this.colour !== null, isKey = step.kind === "key", it = isPixel ? "this pixel" : `${code(nameOf(step.subject ?? {}))}`;
    const as = value => isPixel ? COLOURS[value] : String(value);
    return { it, as, isKey };
  }
}
