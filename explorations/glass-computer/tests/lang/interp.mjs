// An interpreter for Pane: runs a program directly from its syntax tree.
//
// It is a plain reading of docs/LANGUAGE.md; the section signs below point there. It
// shares only the parser with the compiler, so that a mistake in the meaning of the
// language would have to be made twice to go unnoticed. That is also why arithmetic is
// done with BigInt here: exact numbers, cut to 32 bits at the end.
//
// It expects a program that the compiler accepts. Names, constants and assignments are
// not checked again, but an internal error is thrown if something does not fit.

import { parse } from "../../lang/syntax.mjs";

/** The program cannot go on: why is "halt", "index" (an index outside an array), "depth"
 *  (more calls inside calls than the memory of the machine can hold), "steps" (more than
 *  maxSteps) or "ticks" (one more sleep than ticks). */
class Stop {
  constructor(why, line) {
    this.why = why;
    this.line = line;
  }
}

/** §2: every value has 32 bits with a sign, and results wrap around. */
const wrap = big => Number(BigInt.asIntN(32, big));

/** §6, for all operators but `and` and `or`. */
function operate(op, left, right) {
  const a = BigInt(left), b = BigInt(right);
  const distance = BigInt.asUintN(5, b);                     // shifts use the lowest five bits
  switch (op) {
    case "+": return wrap(a + b);
    case "-": return wrap(a - b);
    case "*": return wrap(a * b);
    case "/": return b === 0n ? -1 : wrap(a / b);            // BigInt drops the fraction, too
    case "%": return b === 0n ? left : wrap(a % b);
    case "<<": return wrap(a << distance);
    case ">>": return wrap(a >> distance);
    case ">>>": return wrap(BigInt.asUintN(32, a) >> distance);
    case "&": return wrap(a & b);
    case "^": return wrap(a ^ b);
    case "|": return wrap(a | b);
    case "==": return a === b ? 1 : 0;
    case "!=": return a !== b ? 1 : 0;
    case "<": return a < b ? 1 : 0;
    case "<=": return a <= b ? 1 : 0;
    case ">": return a > b ? 1 : 0;
    case ">=": return a >= b ? 1 : 0;
    default: throw new Error(`the language has no operator ${op}`);
  }
}

/** §3: what an element keeps of a value. */
const KEEP = {
  bytes: value => value & 0xFF,
  halves: value => value & 0xFFFF,
  words: value => value,
};

const SCREEN_ELEMENTS = 2304;                                // §7
const DEEPEST_CALL = 1536 / 4;                               // §8: a call that waits for another one needs 4 bytes or more

class Interpreter {
  constructor(source, { keys = () => 0, time = () => 0, maxSteps = Infinity, ticks = Infinity, onStatement = () => {} }) {
    Object.assign(this, { keys, time, maxSteps, ticks, onStatement });
    this.steps = 0;
    this.sleeps = 0;                                         // how often sleep() has been called
    this.depth = 0;                                          // how many calls are open
    this.tone = 0;
    this.constants = new Map();
    this.variables = new Map();
    this.arrays = new Map([["screen", { kind: "halves", elements: new Array(SCREEN_ELEMENTS).fill(0) }]]);
    this.tables = new Map();
    this.functions = new Map();

    for (const d of parse(source).declarations) {
      if (d.kind === "const") this.constants.set(d.name, this.value(d.value, null));
      if (d.kind === "table") this.tables.set(d.name, { elements: d.values.map(e => this.value(e, null)) });
      if (d.kind === "fun") this.functions.set(d.name, d);
      if (d.kind === "var" && d.elem) this.arrays.set(d.name, { kind: d.elem, elements: new Array(this.value(d.count, null)).fill(0) });
      if (d.kind === "var" && !d.elem) {
        this.variables.set(d.name, 0);                       // §8: all memory starts at 0
        if (d.value) this.variables.set(d.name, this.value(d.value, null));
      }
    }
  }

  // ---- expressions. locals: a Map from name to value

  value(e, locals) {
    switch (e.kind) {
      case "number": return e.value;
      case "name": return this.read(e.name, locals);
      case "index": return this.element(e.name, this.value(e.index, locals));
      case "call": return this.call(e, locals);
      case "unary": {
        const a = this.value(e.arg, locals);
        if (e.op === "-") return wrap(-BigInt(a));
        if (e.op === "~") return wrap(~BigInt(a));
        return a === 0 ? 1 : 0;
      }
      case "binary": {
        const a = this.value(e.left, locals);
        if (e.op === "and" && a === 0) return 0;             // the right side is not worked out
        if (e.op === "or" && a !== 0) return 1;
        const b = this.value(e.right, locals);
        if (e.op === "and" || e.op === "or") return b !== 0 ? 1 : 0;
        return operate(e.op, a, b);
      }
      default: throw new Error(`unknown expression ${e.kind}`);
    }
  }

  read(name, locals) {
    if (this.constants.has(name)) return this.constants.get(name);
    if (this.variables.has(name)) return this.variables.get(name);
    if (name === "KEYS") return this.keys(this.sleeps);
    if (name === "TIME") return this.time(this.sleeps);
    if (name === "TONE") return this.tone;
    if (!locals?.has(name)) throw new Error(`${name} is read, but has no value`);
    return locals.get(name);
  }

  /** The array or table, after a test of the index. */
  indexed(name, index) {
    const array = this.arrays.get(name) ?? this.tables.get(name);
    if (index < 0 || index >= array.elements.length) throw new Stop("index", this.line);
    return array;
  }

  element(name, index) {
    return this.indexed(name, index).elements[index];
  }

  call({ name, args }, locals) {
    const { params, body } = this.functions.get(name);
    const own = new Map();
    const values = args.map(arg => this.value(arg, locals));  // from left to right
    params.forEach((param, i) => own.set(param, values[i]));
    const { line } = this;
    if (++this.depth > DEEPEST_CALL) throw new Stop("depth", line);
    const result = this.block(body, own);
    this.depth--;
    this.line = line;                                        // back in the statement with the call
    return result?.value;
  }

  // ---- statements. They return undefined, or { leave: "break" | "continue" | "return", value }

  block(body, locals) {
    for (const s of body) {
      const result = this.statement(s, locals);
      if (result) return result;
    }
    return undefined;
  }

  begin(s, locals) {
    this.line = s.line;
    if (++this.steps > this.maxSteps) throw new Stop("steps", s.line);
    this.onStatement(s, locals);
  }

  statement(s, locals) {
    this.begin(s, locals);
    switch (s.kind) {
      case "assign": {
        const value = s.op === "=" ? this.value(s.value, locals) : operate(s.op[0], this.read(s.name, locals), this.value(s.value, locals));
        if (this.variables.has(s.name)) this.variables.set(s.name, value);
        else if (s.name === "TONE") this.tone = value & 0xFFFF;
        else locals.set(s.name, value);
        return undefined;
      }
      case "store": {
        if (s.op === "=") {                                  // §5: the right side first, then the index
          const value = this.value(s.value, locals);
          this.store(s.name, this.value(s.index, locals), value);
        } else {                                             // the index once, the old value, the right side
          const index = this.value(s.index, locals);
          const old = this.element(s.name, index);
          this.store(s.name, index, operate(s.op[0], old, this.value(s.value, locals)));
        }
        return undefined;
      }
      case "call":
        if (s.call.name === "halt") throw new Stop("halt", s.line);
        if (s.call.name === "sleep") {
          if (this.sleeps === this.ticks) throw new Stop("ticks", s.line);
          this.sleeps++;
        } else {
          this.call(s.call, locals);
        }
        return undefined;
      case "if": return this.branches(s, locals);
      case "while": return this.whileLoop(s, locals);
      case "for": return this.forLoop(s, locals);
      case "return": return { leave: "return", value: s.value ? this.value(s.value, locals) : undefined };
      case "break": case "continue": return { leave: s.kind };
      default: throw new Error(`unknown statement ${s.kind}`);
    }
  }

  store(name, index, value) {
    const { kind, elements } = this.indexed(name, index);
    elements[index] = KEEP[kind](value);
  }

  branches(first, locals) {
    for (let part = first; part; part = part.next) {
      if (part.kind === "elif") this.begin(part, locals);
      if (part.kind === "else" || this.value(part.cond, locals) !== 0) return this.block(part.body, locals);
    }
    return undefined;
  }

  whileLoop(s, locals) {
    while (this.value(s.cond, locals) !== 0) {
      const result = this.block(s.body, locals);
      if (result?.leave === "break") break;
      if (result?.leave === "return") return result;
      this.begin(s, locals);                                 // tests again
    }
    return undefined;
  }

  forLoop(s, locals) {
    const from = this.value(s.from, locals), to = this.value(s.to, locals);
    let result;
    for (let i = from; i < to; i++) {
      if (++this.steps > this.maxSteps) throw new Stop("steps", s.line);
      locals.set(s.name, i);
      result = this.block(s.body, locals);
      if (result?.leave === "break" || result?.leave === "return") break;
    }
    locals.delete(s.name);                                   // it exists only inside the loop
    return result?.leave === "return" ? result : undefined;
  }

  run() {
    let end = { why: "main", line: 0 };                      // §8: when main ends, the machine stops
    try {
      this.block(this.functions.get("main").body, new Map());
    } catch (stop) {
      if (!(stop instanceof Stop)) throw stop;
      end = stop;
    }
    return end;
  }
}

/** Runs a program. Options:
 *    keys, time    functions of the number of sleeps so far that give KEYS and TIME; time
 *                  is called once for every TIME that the program reads
 *    ticks         stop where the program wants to sleep once more than this
 *    maxSteps      stop after so many statements
 *    onStatement   called with (statement, locals) before every statement, before every
 *                  test of a while loop and before the test of an elif
 *  Returns { why, line, variables, arrays, tone, sleeps, steps }. why is "main" (main has
 *  ended) or one of the reasons listed at Stop; line is the statement that was running. */
export function interpret(source, options = {}) {
  const run = new Interpreter(source, options);
  const { why, line } = run.run();
  const arrays = new Map([...run.arrays].map(([name, { elements }]) => [name, elements]));
  return { why, line, variables: run.variables, arrays, tone: run.tone, sleeps: run.sleeps, steps: run.steps };
}
