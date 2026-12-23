// A statement worked out once more on paper, with the numbers that were in play.
//
//   const paper = workOut(history, instance);        instance: see graph.mjs
//   paper.values      [{ name: "column", value: 5 }, { name: "dx", value: -1 }]
//   paper.sum         "4 = 5 - 1" for column = column + dx, or "0 <= 0" for a test
//   paper.result      4, or 1 or 0 for a test
//
// It follows the syntax tree of the program and takes the values from the memory and the
// registers as they were when the statement began. steps.mjs compares the result with
// what the machine stored, and so do the tests for all kinds of statements.

import { KEYS, RAM_BASE, TABLE_BASE, TIME } from "../emu/machine.mjs";
import { graphOf } from "./graph.mjs";

const SP = 2, A0 = 10, WORD = 4, TONE_BYTES = 2;
const NOT_NEEDED = "...";                        // the right side of an `and` or `or` that was not looked at

// Strength of the operators (docs/LANGUAGE.md, section 6), the strongest last.
const STRENGTH = new Map([
  ["or"], ["and"], ["not"], ["==", "!=", "<", "<=", ">", ">="], ["|"], ["^"], ["&"], ["<<", ">>", ">>>"], ["+", "-"], ["*", "/", "%"],
].flatMap((operators, strength) => operators.map(op => [op, strength])));
const SIGN = 10, WHOLE = 11;                     // -x and ~x; a number or something in brackets

const OPERATE = {
  "+": (a, b) => a + b, "-": (a, b) => a - b, "*": (a, b) => Math.imul(a, b),
  "/": (a, b) => b === 0 ? -1 : a / b, "%": (a, b) => b === 0 ? a : a % b,
  "<<": (a, b) => a << b, ">>": (a, b) => a >> b, ">>>": (a, b) => a >>> b,
  "&": (a, b) => a & b, "^": (a, b) => a ^ b, "|": (a, b) => a | b,
  "==": (a, b) => a === b, "!=": (a, b) => a !== b, "<": (a, b) => a < b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, ">=": (a, b) => a >= b,
};

/** null for a statement that is not worked out in one piece, like a for loop, or that is
 *  not finished. */
export function workOut(history, instance) {
  const graph = graphOf(history), { program } = graph, s = graph.statement(instance);
  const { kind } = program.tree.statements[s] ?? {};
  if (!["assign", "store", "if", "elif", "while"].includes(kind)) return null;
  const last = graph.lastOf(instance), isTest = kind !== "assign" && kind !== "store";
  if (program.enters[graph.at(last)] !== null) return null;                 // a function that it called is still at work
  if (isTest && graph.branchesOf(instance).length === 0) return null;       // only the jump around the block, or back
  return new Paper(history, graph, instance).statement();
}

class Paper {
  constructor(history, graph, instance) {
    const { program } = graph;
    Object.assign(this, { history, graph, program });
    this.instructions = graph.instructionsOf(instance);
    this.tree = program.tree.statements[graph.statement(instance)];
    this.inBits = /\b0[xb]/i.test(program.statements[this.tree.id].text) && !hasArithmetic(this.tree.value ?? this.tree.cond);     // then the numbers are shown as hexadecimal too
    this.values = new Map();                     // name -> value, in the order in which they were needed
    this.machine = history.stateAt(graph.cycle(instance));
    const { regs, ramS32 } = this.machine;
    this.locals = new Map(program.localsAt(graph.at(instance)).map(l => [l.name, l.reg === null ? ramS32[(regs[SP] + l.stack - RAM_BASE) / WORD] : regs[l.reg]]));
    // Where calls came back, and what was read from the clock and the keys, in this order.
    this.returns = this.instructions.filter((_, i) => i > 0 && program.enters[graph.at(this.instructions[i - 1])] !== null);
    const loads = this.instructions.filter(id => program.code[graph.at(id)].isLoad);
    this.read = { KEYS: loads.filter(id => graph.address(id) === KEYS), TIME: loads.filter(id => graph.address(id) === TIME) };
  }

  /** { values, result, sum }. sum is null if there is nothing to work out. */
  statement() {
    const { kind, op, name, value, index, cond } = this.tree;
    if (cond) {
      const { value: result, text } = this.work(cond);
      return this.answer({ value: result === 0 ? 0 : 1, sum: text });
    }
    if (kind === "assign") {
      const old = op === "=" ? null : this.name(name), right = this.work(value);
      return this.stored(old ? this.binary(op[0], old, right) : right, name === "TONE" ? TONE_BYTES : WORD);
    }
    // First the value, then the place. But with += first the place and the old value.
    let right = op === "=" ? this.work(value) : null;
    const place = this.work(index).value;
    if (op !== "=") right = this.binary(op[0], this.element(name, place), this.work(value));
    return this.stored(right, this.program.byName.get(name).elem);
  }

  stored({ value, text, plain }, size) {
    const result = size === WORD ? value : value & 2 ** (8 * size) - 1;
    return this.answer({ value: result, sum: plain ? null : `${this.show(result)} = ${text}` });
  }

  answer({ value, sum }) {
    return { values: [...this.values].map(([name, v]) => ({ name, value: v })), result: value, sum };
  }

  show(value) {
    return this.inBits && Math.abs(value) > 9 ? `0x${(value >>> 0).toString(16).toUpperCase()}` : String(value);
  }

  // ---- expressions: { value, text, strength, plain }. plain: the text is just the value

  number(value) {
    const text = this.show(value);
    return { value, text, strength: text.startsWith("-") ? SIGN : WHOLE, plain: true };
  }

  known(name, value) {
    this.values.set(name, value);
    return this.number(value);
  }

  work(e) {
    switch (e.kind) {
      case "number": return this.number(e.value);
      case "name": return this.name(e.name);
      case "index": return this.element(e.name, this.work(e.index).value);
      case "call": return this.call(e);
      case "unary": return this.unary(e.op, this.work(e.arg));
      case "binary": {
        const left = this.work(e.left);
        if (e.op !== "and" && e.op !== "or") return this.binary(e.op, left, this.work(e.right));
        const isSettled = (left.value !== 0) === (e.op === "or"), strength = STRENGTH.get(e.op);
        const right = isSettled ? { value: left.value, text: NOT_NEEDED, strength: WHOLE } : this.work(e.right);
        return { value: right.value === 0 ? 0 : 1, text: `${inside(left, strength)} ${e.op} ${inside(right, strength + 1)}`, strength, plain: false };
      }
      default: throw new Error(`unknown expression ${e.kind}`);
    }
  }

  unary(op, arg) {
    if (op === "not") return { value: arg.value === 0 ? 1 : 0, text: `not ${inside(arg, STRENGTH.get("not"))}`, strength: STRENGTH.get("not"), plain: false };
    const value = (op === "-" ? -arg.value : ~arg.value) | 0;
    if (op === "-" && arg.plain) return this.number(value);
    return { value, text: `${op}${inside(arg, WHOLE)}`, strength: SIGN, plain: false };
  }

  binary(op, left, right) {
    const strength = STRENGTH.get(op), value = Number(OPERATE[op](left.value, right.value)) | 0;
    // 5 + -1 is written as 5 - 1.
    if ((op === "+" || op === "-") && right.plain && right.strength === SIGN) [op, right] = [op === "+" ? "-" : "+", { ...right, text: right.text.slice(1), strength: WHOLE }];
    const isComparison = strength === STRENGTH.get("==");                 // a < b < c does not exist
    return { value, text: `${inside(left, isComparison ? strength + 1 : strength)} ${op} ${inside(right, strength + 1)}`, strength, plain: false };
  }

  name(name) {
    const { program, machine } = this;
    if (program.constants.has(name)) return this.number(program.constants.get(name).value);
    if (name === "KEYS" || name === "TIME") {
      const load = this.read[name].shift();      // none: the compiler leaves out what cannot matter, as in KEYS & 0
      return this.known(name, load !== undefined ? this.graph.written(load) : name === "KEYS" ? machine.k2 : machine.time);
    }
    if (name === "TONE") return this.known(name, machine.toneP);
    if (this.locals.has(name)) return this.known(name, this.locals.get(name));
    const symbol = program.byName.get(name);
    if (!symbol) throw new Error(`${name} has no value in line ${this.tree.line}`);
    return this.known(name, machine.ramS32[(symbol.addr - RAM_BASE) / WORD]);
  }

  element(name, index) {
    const { program, machine } = this, { addr, elem } = program.byName.get(name), isTable = program.isTable(name);
    const [bytes, halves, words] = isTable ? [machine.tables8, machine.tables16, machine.tables] : [machine.ram8, machine.ram16, machine.ram];
    const at = addr + elem * index - (isTable ? TABLE_BASE : RAM_BASE);
    const value = elem === 1 ? bytes[at] : elem === 2 ? halves[at >>> 1] : words[at >>> 2] | 0;
    if (value === undefined) throw new Error(`${name}[${index}] lies outside the memory`);
    return this.known(`${name}[${index}]`, value);
  }

  /** The function runs, and what it gave back is in a0. */
  call({ name, args }) {
    const values = args.map(arg => this.work(arg).value), end = this.returns.shift();
    if (end === undefined) throw new Error(`${name} has not come back yet`);
    this.history.follow(this.machine, this.graph.cycle(end));
    return this.known(`${name}(${values.join(", ")})`, this.machine.regs[A0]);
  }
}

/** Is there a + - * / % in an expression, outside of indices and arguments? */
const hasArithmetic = e => (e.kind === "binary" && ("+-*/%".includes(e.op) || hasArithmetic(e.left) || hasArithmetic(e.right))) || (e.kind === "unary" && hasArithmetic(e.arg));

/** The text of a part of an expression, in brackets if it is weaker than its surroundings. */
const inside = ({ text, strength }, least) => strength < least ? `(${text})` : text;
