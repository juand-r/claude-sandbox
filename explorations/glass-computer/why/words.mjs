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

/** The first part of a comment, as it can stand in the middle of a sentence:
 *  "The points for 0, 1 and 2 rows, 4 numbers in all. ..." -> "the points for 0, 1 and 2 rows".
 *  It ends at the first comma or stop, but not at a comma between two numbers. */
const short = doc => small(/^(\d, (?=\d)|[,;:.](?=\S)|[^,;:.])*/.exec(doc.replace(/^(and|or) /, ""))[0].trim());
const small = text => text.replace(/^[A-Z](?![A-Z])/, letter => letter.toLowerCase());       // but KEYS stays KEYS

const isQuestion = doc => doc.trim().endsWith("?");
const nameOf = ({ name, index }) => index === null ? name : `${name}[${index}]`;
const picked = bits => bits === null ? "" : ` & ${bits}`;                  // some bits of a value, as the program would write it
const code = text => `\`${text}\``;
const own = ({ result, bits }) => code(nameOf(result) + picked(bits));    // what a step has changed
const capital = text => text[0].toUpperCase() + text.slice(1);

export class Words {
  /** cycle: when the question is asked. subject: what it is about, { x, y } or { name, index }.
   *  value: the colour or the value that this has then. who(press): who pressed a key: "you",
   *  or "the autopilot". */
  constructor(program, { cycle, subject, value, who }) {
    Object.assign(this, { program, cycle, value, who });
    this.isPixel = subject.name === undefined;
    this.it = this.isPixel ? "this pixel" : code(nameOf(subject));
    this.explained = new Set();                  // names whose comment has been told
  }

  // ---- parts of sentences

  /** A colour or a value. */
  as(value) {
    return this.isPixel ? COLOURS[value] : String(value);
  }

  ago(cycle) {
    return this.cycle - cycle < TICK_CYCLES ? "just now" : `${duration(this.cycle - cycle)} ago`;
  }

  pressed(press) {
    return `${this.who(press)} pressed the ${KEY_NAMES[press.key]} key ${this.ago(press.down)}`;
  }

  unpressed(press) {
    return `if ${this.who(press)} had not pressed the ${KEY_NAMES[press.key]} key ${this.ago(press.down)}`;
  }

  /** The comment on a name, in brackets, unless it has been told before. */
  explain(name, doc) {
    if (!doc || this.explained.has(name)) return "";
    this.explained.add(name);
    return ` (${isQuestion(doc) ? small(doc.trim()) : short(doc)})`;
  }

  functionNamed(name) {
    return this.program.functions.find(f => f.name === name);
  }

  /** What happened to a variable. isBefore: "had gone from 5 to 4", else "went from 5 to 4". */
  change(step, isBefore) {
    const { result, repeat, source, bits, isMove, comment, fn } = step;
    const { name, value, before } = bits === null ? result : { name: result.name, value: result.value & bits, before: result.before & bits };
    const it = own(step), variable = this.program.byName.get(name);
    const steps = repeat ? ` in ${repeat.count} steps` : "", note = comment ? ` (${short(comment)})` : "";
    const about = note ? "" : this.explain(name, variable?.doc), had = isBefore ? "had " : "", tense = (past, perfect) => had + (isBefore ? perfect : past);
    if (source) return `the ${value} in ${it}${about} ${isBefore ? "had come" : "came"} from ${code(nameOf(source))}${steps}${note}`;
    if (before === null) return `${it}${about} ${isBefore ? "had been" : "was"} set to ${value}${note}`;
    if (before === value) return `${it}${about} ${tense("went", "gone")} away from ${value} and ${isBefore ? "come" : "came"} back${steps}${note}`;
    const span = `from ${before} to ${value}${steps}${note}`, by = note || about ? "" : this.explain(fn, this.functionNamed(fn).doc);
    if (by) return `${code(fn)}${by} ${had}changed ${it} ${span}`;
    return `${it}${about} ${isMove ? tense("went", "gone") : `${had}changed`} ${span}`;
  }

  // ---- the steps

  /** Puts a sentence into every step, as its `text`, and into some a remark, as `note`. */
  tell(steps) {
    steps.forEach((step, i) => {
      step.text = i === 0 ? this.first(step) : this.because(steps[i - 1], step);
      step.note = this.repeats(step);
    });
    return steps;
  }

  first(step) {
    const { by, cycle, repeat } = step;
    if (this.isPixel) return `This pixel was painted ${this.as(this.value)} ${this.ago(cycle)}, by ${code(by)}${this.explain(by, this.functionNamed(by).doc)}.`;
    return `${capital(this.change(step, false))}, ${repeat ? "the last one " : ""}${this.ago(cycle)}.`;
  }

  /** Every step but the first: "<what the step above says> because <this step>". */
  because(above, step) {
    const last = above.source ?? above.result, next = step.source && step.isInitial ? step.source : step.result;
    if (last && next && step.kind !== "test" && nameOf(last) === nameOf(next)) return `Before that, ${this.event(above, step)}.`;
    return `${capital(this.consequence(above, step))} because ${this.event(above, step)}.`;
  }

  consequence(above, { relation, part }) {
    const { exit, repeat } = above;
    if (part !== null && this.isPixel) {
      return { column: "it was painted in this column", row: "it was painted in this row", place: "it was painted in this place",
        colour: `it was painted ${this.as(this.value)}`, time: "it was painted at that moment" }[part];
    }
    if (above.kind === "test") return "the answer was this";
    const it = own(above);
    if (repeat) {
      const back = above.cycle - (exit ?? above).cycle, when = back < TICK_CYCLES ? "" : `, ${duration(back)} before the last one,`;
      const which = `${!exit ? "the last" : exit.index === repeat.count - 1 ? "the first" : "one"} of these steps${when}`;
      return relation === "control" ? `${which} came` : `in ${which} ${it} got its value`;
    }
    if (relation === "place") return `${it} was the place`;
    if (relation === "index") return "this one was taken";
    return relation === "control" ? `${it} changed at that moment` : `${it} got this value`;
  }

  event(above, step) {
    const back = (above.exit ?? above).cycle - step.cycle, when = back < TICK_CYCLES ? "" : `, ${duration(back)} earlier`;
    switch (step.kind) {
      case "assign": case "store": return this.change(step, true) + (step.repeat && when ? `, the last one${when.slice(1)}` : when);
      case "test": return this.answered(step) + when;
      case "key": {
        const { press, seen } = step;
        return seen - press.down > HELD ? `${this.who(press)} still held the ${KEY_NAMES[press.key]} key, pressed ${this.ago(press.down)}` : this.pressed(press);
      }
      case "clock":
        if (!step.isTick) return `the clock stood at ${step.time.toLocaleString("en-US")} cycles`;
        if (step.isPause) return "the program had waited for this tick of the clock";
        return step.isGuarded ? `the clock ticked: at every tick, ${TICKS_PER_SECOND} times a second, the program looks whether to do this`
          : `the clock ticked: the program does this at every tick, ${TICKS_PER_SECOND} times a second`;
      case "program":
        if (step.loop) return `the loop ${code(step.code.replace(/:$/, ""))}${this.explain(step.code, step.comment || this.limitOf(step.code))} had come to ${step.loop.value}`;
        if (step.table) return `${code(nameOf(step.table))}${this.explain(step.table.name, this.program.byName.get(step.table.name).doc)} is ${step.table.value}: a number of the program that never changes`;
        if (step.isConstant) return `the program says so: ${code(step.code)}${this.explain(step.code, step.comment)}`;
        if (step.isInitial) {
          const { source, bits } = step, value = bits === null ? source.value : source.value & bits;
          return `${code(nameOf(source) + picked(bits))}${this.explain(source.name, this.program.byName.get(source.name).doc)} had been ${value} since the start`;
        }
        return "the program does this once, when it starts";
      default: throw new Error(`no words for a step of the kind ${step.kind}`);
    }
  }

  /** The comment on the constant that says how far a loop goes, as in `for i in 0..LINES:`. */
  limitOf(loop) {
    const name = /\.\.(\w+):$/.exec(loop)?.[1];
    return this.program.debug.constants.find(c => c.name === name)?.doc;
  }

  /** What a function had said when a test asked it. */
  answered({ values, code: text, result }) {
    const calls = values.filter(({ name }) => name.endsWith(")"));
    if (calls.length !== 1) return `the test ${code(text)} came out ${result.value === 0 ? "false" : "true"}`;
    const [{ name, value }] = calls, fn = name.replace(/\(.*/, ""), { doc } = this.functionNamed(fn), about = this.explain(fn, doc);
    return isQuestion(doc) ? `the answer of ${code(name)}${about} was ${value === 0 ? "no" : "yes"}` : `${code(name)}${about} gave ${value}`;
  }

  /** Later writes of the same value: they are not the reason, but someone who looks for them should know. */
  repeats(step) {
    const { kind, repeats } = step;
    if (repeats === 0) return "";
    const what = kind === "paint" ? "It was painted in the same colour" : `${own(step)} was set to the same value`;
    return `${what} ${repeats === 1 ? "once more" : `${repeats} more times`} after that. That changed nothing.`;
  }

  /** The only step if nothing has ever changed a pixel or a variable. */
  untouched(repeats) {
    const again = ` It was ${this.isPixel ? "painted in the same colour" : "set to the same value"} ${repeats === 1 ? "once" : `${repeats} times`}, which changed nothing.`;
    return `${capital(this.it)} has been ${this.as(this.value)} since the start.${repeats === 0 ? "" : again}`;
  }

  // ---- question and answer

  question() {
    return `Why is ${this.it} ${this.as(this.value)}?`;
  }

  /** The answer in one line, from the last step. isNeeded: would the pixel, or the variable, be
   *  different now without the press at the end? either: another press that would have been enough. */
  answer({ kind, press, isTick, table, isConstant, loop, cycle }, { isNeeded, either }) {
    switch (kind) {
      case "key":
        if (either) return `Because ${this.pressed(press)}, or because ${this.pressed(either)}: one of the two would have been enough.`;
        if (isNeeded !== false) return `Because ${this.pressed(press)}.`;
        return `The ${KEY_NAMES[press.key]} key that ${this.who(press)} pressed ${this.ago(press.down)} led to this. But without it ${this.it} would be ${this.as(this.value)} now too.`;
      case "clock": return isTick ? "Because time passed: the program did this by itself." : "Because of the time that the clock showed.";
      case "program":
        if (cycle === FIRST_CYCLE) return "Because nothing has changed it since the start.";
        if (loop) return "Because the program goes through all of them, one after the other.";
        return table || isConstant ? "Because of a number that stands in the program." : `Because the program does this when it starts, ${this.ago(cycle)}.`;
      default: throw new Error(`no answer for a ${kind}`);
    }
  }

  /** What would be without a press that the story does not tell about. */
  otherwise(press, value) {
    return `${capital(this.unpressed(press))}, ${this.it} would be ${this.as(value)}.`;
  }

  // ---- checks

  /** The result of a check. result: see check.mjs. */
  tested(step, result) {
    const isKey = step.kind === "key", without = isKey ? "without this key press" : step.repeat ? "without the last of these steps" : "without this step";
    switch (result.outcome) {
      case "confirmed": return `Tested: ${without} ${this.it} would be ${this.as(result.pixelAfter)} now.${isKey ? ` ${this.others(result.differing)}` : ""}`;
      case "not needed": return `Tested: ${this.it} would ${this.isPixel ? "look the same" : "have the same value"} ${without}.${this.instead(result)}`;
      case "no verdict": {
        const reasons = { fault: `${without} the program stops with an error`, unrest: `${without} the program does not come to rest`, work: `the program was still at work on ${this.it} at that moment` };
        return `No result: ${reasons[result.failure]}.`;
      }
      default: throw new Error(`no words for the outcome ${result.outcome}`);
    }
  }

  /** What else would be different on the screen. */
  others(differing) {
    if (!this.isPixel) return differing === 0 ? "Nothing on the screen would be different." : `${differing === 1 ? "One pixel" : `${differing} pixels`} on the screen would be different too.`;
    const others = differing - 1;
    return others === 0 ? "Nothing else on the screen would be different." : `${others === 1 ? "One other pixel" : `${others} other pixels`} would be different too.`;
  }

  /** What takes the place of a step that is not needed. */
  instead({ instead, pair }) {
    let store = "";
    if (instead !== null) {
      const { cycle, usual, isBefore, fn } = instead, by = Math.abs(cycle - usual), what = `${this.isPixel ? "painted it" : "set it to"} ${this.as(this.value)}`;
      const when = by < TICK_CYCLES ? (isBefore ? "just before" : "at the same moment") : `${duration(by)} ${cycle > usual ? "later" : "earlier"}`;
      store = isBefore ? ` ${code(fn)} had ${what} ${when}, and nothing would have changed that.` : ` ${code(fn)} would have ${what} ${when}.`;
    }
    if (pair === null) return store;
    return `${store} ${pair.press ? `But ${this.unpressed(pair.press)} either, it` : "Without that too it"} would be ${this.as(pair.value)}.`;
  }
}
