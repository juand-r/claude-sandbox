// Turns one checked function into RV32E instructions that use as many registers
// as they like. registers.mjs then finds real registers for them.
//
// An instruction is an object { op, rd, rs1, rs2, imm, ... } as in target.mjs, plus
//   line, stmt, role   where it comes from, for the debug information
//   depth              how many loops it stands in
// Registers from FIRST_VIRTUAL on are virtual. Some ops are not machine instructions:
//   li     rd = imm, any 32 bit constant
//   mv     rd = rs1. keep: a statement may have nothing else that shows, so it must stay
//   j      jump to label
//   call   calls function name; link: register for the return address,
//          uses: registers with arguments, clobbers: registers it may change
//   ret    return; uses: [A0] if the function gives a value
//   label  a place that branches (which have a label, too) can lead to
//   nothing   no instruction. ends: the local variable that does not exist from here on
//
// Two rules keep the listing readable and the why engine simple. The code stands in
// the order of the text. And nothing is carried from one statement to the next in a
// register, except named local variables.

import { compute } from "./check.mjs";
import { fits12, GP, RA, SCREEN, T0, TABLES, TP, VARIABLES, ZERO, A0, A1 } from "./target.mjs";
import { RUNTIME } from "./runtime.mjs";

export const FIRST_VIRTUAL = 16;

// ------------------------------------------------ simpler expressions
//
// Before instructions are chosen, an expression becomes a tree of nodes that says
// the same with less work. Every rule is exact for all 32 bit values.
//   { op, a, b }        operators as in the language, with a constant always on the
//                       right where the order does not matter, and neg, inv, not
//   { op: "num", value }, { op: "local" | "var" | "io", symbol },
//   { op: "load", symbol, a }  (a: index),  { op: "call", symbol, args }
//   { op: "reg", register }     something that has been worked out already
// and for every node
//   key     equal for two nodes only if they have the same value, as long as nothing
//           is stored or called in between; null if there is no such promise
//   truth   the value is always 0 or 1
//   plain   working it out does nothing else, so it can be left out
//   calls   a function is called on the way

const COMPARISONS = new Set(["==", "!=", "<", "<=", ">", ">="]);
const TRUTHS = new Set([...COMPARISONS, "not", "and", "or"]);
const MIRROR = { "+": "+", "*": "*", "&": "&", "|": "|", "^": "^", "==": "==", "!=": "!=", "<": ">", ">": "<", "<=": ">=", ">=": "<=" };
const OPPOSITE = { "==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">" };

const num = value => ({ op: "num", value, key: String(value), truth: value === 0 || value === 1, plain: true, calls: false });
const variable = symbol => ({
  op: symbol.kind, symbol, truth: false, plain: true, calls: false,
  key: symbol.kind === "io" ? null : symbol.name,            // KEYS and TIME change by themselves
});
const inRegister = (register, key) => ({ op: "reg", register, key, truth: false, plain: true, calls: false });

function make(op, a, b) {
  const parts = b ? [a, b] : [a];
  return {
    op, a, b,
    key: parts.some(p => p.key === null) ? null : `(${op} ${parts.map(p => p.key).join(" ")})`,
    truth: TRUTHS.has(op),
    plain: parts.every(p => p.plain),
    calls: parts.some(p => p.calls),
  };
}

/** k if c is 2 to the power of k (as a pattern of 32 bits), else null. */
function exponent(c) {
  return c !== 0 && (c & c - 1) === 0 ? 31 - Math.clz32(c) : null;
}

function negative(a) {
  return a.op === "num" ? num(-a.value | 0) : a.op === "neg" ? a.a : make("neg", a);
}

function flipped(a) {
  return a.op === "num" ? num(~a.value) : a.op === "inv" ? a.a : make("inv", a);
}

/** 1 if a is not 0, else 0. */
function truth(a) {
  return a.truth ? a : withConstant("!=", a, 0);
}

/** 1 if a is 0, else 0. */
function opposite(a) {
  if (!a.truth) return withConstant("==", a, 0);
  if (a.op === "num") return num(1 - a.value);
  if (a.op === "not") return a.a;                            // it is always a truth, see the next line
  return a.op in OPPOSITE ? make(OPPOSITE[a.op], a.a, a.b) : make("not", a);
}

function binary(op, a, b) {
  if (a.op === "num" && b.op === "num") return num(compute(op, a.value, b.value));
  if (op === "and" || op === "or") return logical(op, a, b);
  if (a.op === "num" && op in MIRROR) return withConstant(MIRROR[op], b, a.value);
  if (a.op === "num" && a.value === 0 && op === "-") return negative(b);
  return b.op === "num" ? withConstant(op, a, b.value) : make(op, a, b);
}

function logical(op, a, b) {
  const settles = op === "or";                               // this truth of the left side settles the result
  if (a.op === "num") return (a.value !== 0) === settles ? num(settles ? 1 : 0) : truth(b);
  if (b.op === "num" && (b.value !== 0) !== settles) return truth(a);
  if (b.op === "num" && a.plain) return num(settles ? 1 : 0);
  return make(op, a, truth(b));                              // if b is a constant here, it is the result, whatever a is
}

/** a op c with a constant c. */
function withConstant(op, a, c) {
  if (a.op === "num") return num(compute(op, a.value, c));
  const inner = a.b?.op === "num" ? a.b.value : null;        // a itself may be something a.op inner
  switch (op) {
    case "-": return withConstant("+", a, -c | 0);
    case "+":
      if (c === 0) return a;
      if (a.op === "+" && inner !== null) return withConstant("+", a.a, inner + c | 0);
      break;
    case "*":
      if (c === 0 && a.plain) return num(0);
      if (c === 1) return a;
      if (c === -1) return negative(a);
      if (a.op === "*" && inner !== null) return withConstant("*", a.a, Math.imul(inner, c));
      if (a.op === "<<" && inner !== null) return withConstant("*", a.a, c << inner);
      if (exponent(c) !== null) return withConstant("<<", a, exponent(c));
      break;
    case "<<": case ">>": case ">>>": {
      c &= 31;
      if (c === 0) return a;
      if (op === "<<" && a.op === "*" && inner !== null) return withConstant("*", a.a, inner << c);
      if (a.op === op && inner !== null) {
        if (inner + c < 32) return withConstant(op, a.a, inner + c);
        if (op === ">>") return withConstant(op, a.a, 31);
        if (a.plain) return num(0);
      }
      break;
    }
    case "/":
      if (c === 0 && a.plain) return num(-1);
      if (c === 1) return a;
      if (c === -1) return negative(a);
      break;
    case "%":
      if (c === 0) return a;
      if ((c === 1 || c === -1) && a.plain) return num(0);
      break;
    case "&":
      if (c === 0 && a.plain) return num(0);
      if (c === -1) return a;
      if (a.op === op && inner !== null) return withConstant(op, a.a, inner & c);
      break;
    case "|":
      if (c === 0) return a;
      if (a.op === op && inner !== null) return withConstant(op, a.a, inner | c);
      break;
    case "^":
      if (c === 0) return a;
      if (c === -1) return flipped(a);
      if (a.op === op && inner !== null) return withConstant(op, a.a, inner ^ c);
      break;
    case "==":
      if (a.truth && c === 0) return opposite(a);
      if (a.truth && c === 1) return a;
      break;
    case "!=":
      if (a.truth && c === 0) return a;
      if (a.truth && c === 1) return opposite(a);
      break;
    // Comparing with 0 needs no register for the constant.
    case "<": if (c === 1) return withConstant("<=", a, 0); break;
    case ">=": if (c === 1) return withConstant(">", a, 0); break;
    case ">": if (c === -1) return withConstant(">=", a, 0); break;
    case "<=": if (c === -1) return withConstant("<", a, 0); break;
  }
  return make(op, a, num(c));
}

function simplify(e) {
  if (e.constant !== null) return num(e.constant);
  switch (e.kind) {
    case "name": return variable(e.symbol);
    case "index": {
      const a = simplify(e.index);
      const key = a.key === null ? null : `${e.symbol.name}[${a.key}]`;
      return { op: "load", symbol: e.symbol, a, key, truth: false, plain: false, calls: a.calls };
    }
    case "call": return { op: "call", symbol: e.symbol, args: e.args.map(simplify), key: null, truth: false, plain: false, calls: true };
    case "unary": {
      const a = simplify(e.arg);
      return e.op === "-" ? negative(a) : e.op === "~" ? flipped(a) : opposite(a);
    }
    case "binary": return binary(e.op, simplify(e.left), simplify(e.right));
    default: throw new Error(`unknown expression ${e.kind}`);
  }
}

const LOWEST = -(2 ** 31), HIGHEST = 2 ** 31 - 1;
const ANY = [LOWEST, HIGHEST];

/** The smallest and the largest value a node can have, as far as that is easy
 *  to see. Division and remainder are shorter if a number cannot be negative. */
function range(e) {
  const within = (low, high) => low >= LOWEST && high <= HIGHEST ? [low, high] : ANY;
  const constant = e.b?.op === "num" ? e.b.value : null;
  switch (e.op) {
    case "num": return [e.value, e.value];
    case "local": return e.symbol.range ?? ANY;
    case "load": return e.symbol.elem === 4 ? ANY : [0, 2 ** (8 * e.symbol.elem) - 1];
    case "+": case "-": {
      const [al, ah] = range(e.a), [bl, bh] = range(e.b);
      return e.op === "+" ? within(al + bl, ah + bh) : within(al - bh, ah - bl);
    }
    case "&": {
      const highs = [range(e.a), range(e.b)].filter(([low]) => low >= 0).map(([, high]) => high);
      return highs.length > 0 ? [0, Math.min(...highs)] : ANY;
    }
    case "*": case "<<": {
      if (constant === null) return ANY;
      const [low, high] = range(e.a), factor = e.op === "*" ? constant : 2 ** constant;
      return within(Math.min(low * factor, high * factor), Math.max(low * factor, high * factor));
    }
    case ">>": case ">>>": {
      const [low, high] = range(e.a);
      if (low < 0) return e.op === ">>>" && constant ? [0, 2 ** (32 - constant) - 1] : ANY;
      return [0, constant === null ? high : high >> constant];
    }
    case "/": {
      const [low, high] = range(e.a);
      return low >= 0 && constant > 0 ? [Math.trunc(low / constant), Math.trunc(high / constant)] : ANY;
    }
    case "%": {
      const [low, high] = range(e.a);
      return low >= 0 && constant > 0 ? [0, Math.min(high, constant - 1)] : ANY;
    }
    default: return e.truth ? [0, 1] : ANY;
  }
}

// ------------------------------------------------- multiplying by constants

const LONGEST_MULTIPLY = 8;            // instructions; for more, _multiply is called
const plans = new Map();               // constant -> plan, so that nothing is searched twice

/** A short way to multiply x by c, as steps on a running value t that starts as x:
 *  t is shifted left, and then x or t is added or subtracted. null if there is
 *  no way with at most LONGEST_MULTIPLY instructions. */
function multiplyPlan(c) {
  if (!plans.has(c)) plans.set(c, search(c, LONGEST_MULTIPLY));
  return plans.get(c);
}

const cost = steps => steps.reduce((sum, step) => sum + (step.then ? 2 : 1), 0);

/** Goes backwards from c to 1 by undoing a last step in every possible way. */
function search(c, budget) {
  if (c === 1) return [];
  let best = null;
  const attempt = (before, step) => {
    const allowed = Math.min(budget, best ? cost(best) - 1 : budget) - cost([step]);
    const steps = allowed >= 0 ? search(before, allowed) : null;
    if (steps) best = [...steps, step];
  };
  // d << shift loses the highest bits of d, so d can have copies of the sign there or zeros.
  const undoShift = (value, then) => {
    const shift = 31 - Math.clz32(value & -value);
    if (value === 0 || (shift === 0 && then === undefined)) return;
    attempt(value >> shift, { shift, then });
    if (value < 0 && shift > 0) attempt(value >>> shift, { shift, then });
  };
  if ((c & 1) === 0) {
    undoShift(c);
  } else {
    undoShift(c - 1 | 0, "+x");
    undoShift(c + 1 | 0, "-x");
    undoShift(1 - c | 0, "x-");
    for (let shift = 1; shift < 31; shift++) {
      if (c % (2 ** shift + 1) === 0) attempt(c / (2 ** shift + 1), { shift, then: "+t" });
      if (shift > 1 && c % (2 ** shift - 1) === 0) attempt(c / (2 ** shift - 1), { shift, then: "-t" });
    }
  }
  return best;
}

// --------------------------------------------------------- instructions

const REGISTER_OP = { "+": "add", "-": "sub", "&": "and", "|": "or", "^": "xor", "<<": "sll", ">>": "sra", ">>>": "srl" };
const CONSTANT_OP = { "&": "andi", "|": "ori", "^": "xori", "<<": "slli", ">>": "srai", ">>>": "srli" };
const LOAD = { 1: "lbu", 2: "lhu", 4: "lw" };                // bytes and halves have no sign
const STORE = { 1: "sb", 2: "sh", 4: "sw" };

class Generator {
  /** clobbersOf(fn): the registers that a call of fn may change. */
  constructor(fn, { checked, clobbersOf }) {
    this.fn = fn;
    this.checked = checked;
    this.clobbersOf = clobbersOf;
    this.code = [];
    this.symbols = [];                 // for every virtual register the local variable it holds, or null
    this.homes = new Map();            // local variable -> its virtual register
    this.known = new Map();            // key -> register with that value, within one statement
    this.loops = [];                   // open loops, innermost last: { exit, next } (labels)
    this.reachable = true;             // can the program get to this point?
    this.depth = 0;
  }

  run() {
    const { fn } = this;
    this.between(fn.line);
    fn.params.forEach((symbol, i) => this.emit("frame", "mv", { rd: this.home(symbol), rs1: A0 + i }));
    this.block(fn.body);
    this.between(fn.line);
    this.emit("frame", "ret", { uses: [] });
    return { code: this.code, symbols: this.symbols };
  }

  // ---- small helpers

  /** The following instructions belong to statement s. */
  begin(s) {
    this.line = s.line;
    this.stmt = s.id;
    this.known.clear();
  }

  /** The following instructions belong to no statement. */
  between(line) {
    this.begin({ line, id: -1 });
  }

  virtual(symbol = null) {
    this.symbols.push(symbol);
    return FIRST_VIRTUAL + this.symbols.length - 1;
  }

  home(symbol) {
    if (!this.homes.has(symbol)) this.homes.set(symbol, this.virtual(symbol));
    return this.homes.get(symbol);
  }

  emit(role, op, fields = {}) {
    if (!this.reachable) return;
    this.code.push({ op, ...fields, role, line: this.line, stmt: this.stmt, depth: this.depth });
    if (fields.label) fields.label.used = true;
    if (op === "j" || op === "ret" || op === "ecall" || op === "ebreak") this.reachable = false;
  }

  label() {
    return { used: false };
  }

  /** Puts a label here. */
  mark(label) {
    if (label.used) this.reachable = true;
    if (this.reachable) this.code.push({ op: "label", label });
  }

  // ---- values

  /** Works out e and returns the register that has it. That can be the home of a
   *  local variable, so nobody may write to it. */
  value(e, role) {
    if (e.op === "num" && e.value === 0) return ZERO;
    if (e.op === "local") return this.home(e.symbol);
    if (e.op === "reg") return e.register;
    if (e.key !== null && this.known.has(e.key)) return this.known.get(e.key);
    const rd = this.virtual();
    this.compute(e, role, rd, true);
    if (e.key !== null) this.known.set(e.key, rd);
    return rd;
  }

  /** Works out e and leaves it in rd. fresh: e does not depend on what is in rd now. */
  into(rd, e, role, fresh = false) {
    const known = e.op === "local" || e.op === "reg" || (e.key !== null && this.known.has(e.key));
    if (known) this.emit(role, "mv", { rd, rs1: this.value(e, role) });
    else this.compute(e, role, rd, fresh);
  }

  /** The instructions for one node. Unless rd is fresh, it must be written last, when
   *  everything has been read: in x = x * 5 the register rd is the home of x. */
  compute(e, role, rd, fresh) {
    const { op, a, b } = e;
    switch (op) {
      case "num": return this.emit(role, "li", { rd, imm: e.value });
      case "var": case "io": return this.load(this.fixedPlace(e.symbol.addr), 4, role, rd);
      case "load": return this.load(this.place(e.symbol, a), e.symbol.elem, role, rd);
      case "call": return this.call(e, role, rd);
      case "neg": return this.emit(role, "sub", { rd, rs1: ZERO, rs2: this.value(a, role) });
      case "inv": return this.emit(role, "xori", { rd, rs1: this.value(a, role), imm: -1 });
      case "not": return this.emit(role, "sltiu", { rd, rs1: this.value(a, role), imm: 1 });
      case "and": case "or":
        if (b.op !== "num") return this.logicalValue(e, role, rd, fresh);
        this.value(a, role);                                 // only for what it does, see logical
        return this.emit(role, "li", { rd, imm: b.value });
      case "*": return b.op === "num" ? this.multiplyBy(a, b.value, role, rd) : this.runtime("_multiply", A0, a, b, role, rd);
      case "/": case "%": return this.divide(e, role, rd);
    }
    if (COMPARISONS.has(op)) return this.compareValue(e, role, rd);

    const rs1 = this.value(a, role);
    if (b.op === "num") {
      const c = b.value;
      if (op === "+") return this.addConstant(rs1, b, role, rd);
      if (op === "&" && !fits12(c) && exponent(c + 1) !== null) {             // the lowest k bits: push the others out
        const shifted = this.virtual(), others = 32 - exponent(c + 1);
        this.emit(role, "slli", { rd: shifted, rs1, imm: others });
        return this.emit(role, "srli", { rd, rs1: shifted, imm: others });
      }
      if (op in CONSTANT_OP && fits12(c)) return this.emit(role, CONSTANT_OP[op], { rd, rs1, imm: c });
    }
    return this.emit(role, REGISTER_OP[op], { rd, rs1, rs2: this.value(b, role) });
  }

  addConstant(rs1, b, role, rd) {
    const c = b.value, half = c < 0 ? -2048 : 2047;
    if (fits12(c)) {
      this.emit(role, "addi", { rd, rs1, imm: c });
    } else if (fits12(c - half)) {                           // two short additions need no register for c
      const between = this.virtual();
      this.emit(role, "addi", { rd: between, rs1, imm: half });
      this.emit(role, "addi", { rd, rs1: between, imm: c - half });
    } else {
      this.emit(role, "add", { rd, rs1, rs2: this.value(b, role) });
    }
  }

  multiplyBy(a, c, role, rd) {
    const x = this.value(a, role);
    if (c === 0) return this.emit(role, "li", { rd, imm: 0 });                // a was worked out only for what it does
    const plan = multiplyPlan(c);
    if (plan === null) return this.runtime("_multiply", A0, inRegister(x, null), num(c), role, rd);
    let t = x;
    plan.forEach(({ shift, then }, i) => {
      const result = i === plan.length - 1 ? rd : this.virtual();
      const shifted = then ? this.virtual() : result;
      this.emit(role, "slli", { rd: shifted, rs1: t, imm: shift });
      if (then === "+x") this.emit(role, "add", { rd: result, rs1: shifted, rs2: x });
      if (then === "-x") this.emit(role, "sub", { rd: result, rs1: shifted, rs2: x });
      if (then === "x-") this.emit(role, "sub", { rd: result, rs1: x, rs2: shifted });
      if (then === "+t") this.emit(role, "add", { rd: result, rs1: shifted, rs2: t });
      if (then === "-t") this.emit(role, "sub", { rd: result, rs1: shifted, rs2: t });
      t = result;
    });
  }

  /** a / b and a % b. */
  divide({ op, a, b }, role, rd) {
    const size = b.op === "num" ? Math.abs(b.value) : 0;
    const k = size === 0 ? null : exponent(size | 0);
    if (k === null) return this.runtime("_divide", op === "/" ? A0 : A1, a, b, role, rd);

    const x = this.value(a, role);
    if (k === 0) return this.emit(role, "li", { rd, imm: 0 });                // only % gets here, see withConstant
    const mask = num(size - 1);
    if (range(a)[0] >= 0) {
      if (op === "%") return this.compute(make("&", inRegister(x, null), mask), role, rd, false);
      const shifted = b.value < 0 ? this.virtual() : rd;
      this.emit(role, "srli", { rd: shifted, rs1: x, imm: k });
      if (b.value < 0) this.emit(role, "sub", { rd, rs1: ZERO, rs2: shifted });
      return;
    }
    // A shift rounds down, but a division rounds towards 0. So size - 1 is added first
    // if x is negative; the bits for that come from the sign.
    let sign = x;
    if (k > 1) {
      sign = this.virtual();
      this.emit(role, "srai", { rd: sign, rs1: x, imm: 31 });
    }
    const extra = this.virtual(), sum = this.virtual();
    this.emit(role, "srli", { rd: extra, rs1: sign, imm: 32 - k });
    this.emit(role, "add", { rd: sum, rs1: x, rs2: extra });
    if (op === "%") {
      const low = this.virtual();
      this.compute(make("&", inRegister(sum, null), mask), role, low, true);
      this.emit(role, "sub", { rd, rs1: low, rs2: extra });
    } else {
      const shifted = b.value < 0 ? this.virtual() : rd;
      this.emit(role, "srai", { rd: shifted, rs1: sum, imm: k });
      if (b.value < 0) this.emit(role, "sub", { rd, rs1: ZERO, rs2: shifted });
    }
  }

  /** A comparison as a value, 1 or 0. */
  compareValue({ op, a, b }, role, rd) {
    const rs1 = this.value(a, role);
    const c = b.op === "num" ? b.value : null;
    if (op === "==" || op === "!=") {
      let difference = rs1;                                  // 0 exactly if they are equal
      if (c !== 0) {
        difference = this.virtual();
        if (c !== null && fits12(-c)) this.emit(role, "addi", { rd: difference, rs1, imm: -c });
        else this.emit(role, "sub", { rd: difference, rs1, rs2: this.value(b, role) });
      }
      if (op === "==") this.emit(role, "sltiu", { rd, rs1: difference, imm: 1 });
      else this.emit(role, "sltu", { rd, rs1: ZERO, rs2: difference });
      return;
    }
    const less = (to, x, y) => this.emit(role, "slt", { rd: to, rs1: x, rs2: y });
    const not = work => {                                    // there is no instruction for <= and >=
      const wrong = this.virtual();
      work(wrong);
      this.emit(role, "xori", { rd, rs1: wrong, imm: 1 });
    };
    if (op === "<" && c !== null && fits12(c)) this.emit(role, "slti", { rd, rs1, imm: c });
    else if (op === "<=" && c !== null && fits12(c + 1)) this.emit(role, "slti", { rd, rs1, imm: c + 1 });
    else if (op === ">=" && c !== null && fits12(c)) not(to => this.emit(role, "slti", { rd: to, rs1, imm: c }));
    else {
      const rs2 = this.value(b, role);
      if (op === "<") less(rd, rs1, rs2);
      if (op === ">") less(rd, rs2, rs1);
      if (op === "<=") not(to => less(to, rs2, rs1));
      if (op === ">=") not(to => less(to, rs1, rs2));
    }
  }

  /** a and b, a or b as a value: the left side may settle it, else it is the right side. */
  logicalValue({ op, a, b }, role, rd, fresh) {
    const settles = op === "or", end = this.label();
    const result = fresh ? rd : this.virtual();
    this.emit(role, "li", { rd: result, imm: settles ? 1 : 0 });
    this.jumpIf(a, settles, end);
    this.maybe(b, () => this.into(result, b, role, true));
    this.mark(end);
    if (!fresh) this.emit(role, "mv", { rd, rs1: result });
  }

  /** Emits code for e that is skipped in some runs. What it works out is not known
   *  afterwards; and if e calls a function, what was known before may have changed. */
  maybe(e, work) {
    const before = new Map(this.known);
    work();
    this.known = e.calls ? new Map() : before;
  }

  // ---- conditions

  /** Jumps to label if e is true (sense = true) or false (sense = false). */
  jumpIf(e, sense, label) {
    const { op, a, b } = e;
    if (op === "num") {
      if ((e.value !== 0) === sense) this.emit("test", "j", { label });
    } else if (op === "not") {
      this.jumpIf(a, !sense, label);
    } else if ((op === "and" || op === "or") && b.op === "num") {
      this.value(a, "test");                                 // only for what it does, see logical
      this.jumpIf(b, sense, label);
    } else if (op === "and" || op === "or") {
      const settles = op === "or";
      const past = settles === sense ? label : this.label();     // where to go when the left side settles it
      this.jumpIf(a, settles, past);
      this.maybe(b, () => this.jumpIf(b, sense, label));
      if (past !== label) this.mark(past);
    } else if (COMPARISONS.has(op)) {
      const x = this.value(a, "test"), y = this.value(b, "test");
      const [branch, rs1, rs2] = {
        "==": ["beq", x, y], "!=": ["bne", x, y], "<": ["blt", x, y], ">=": ["bge", x, y], ">": ["blt", y, x], "<=": ["bge", y, x],
      }[sense ? op : OPPOSITE[op]];
      this.emit("test", branch, { rs1, rs2, label });
    } else {
      this.emit("test", sense ? "bne" : "beq", { rs1: this.value(e, "test"), rs2: ZERO, label });
    }
  }

  // ---- memory

  load({ base, offset }, size, role, rd) {
    this.emit(role, LOAD[size], { rd, rs1: base, imm: offset });
  }

  store({ base, offset }, size, register) {
    this.emit("value", STORE[size], { rs2: register, rs1: base, imm: offset });
  }

  /** How to reach an address that is known now: { base, offset }. */
  fixedPlace(address) {
    if (fits12(address - VARIABLES)) return { base: GP, offset: address - VARIABLES };
    if (fits12(address - SCREEN)) return { base: TP, offset: address - SCREEN };
    const offset = address << 20 >> 20;                      // the lowest 12 bits, with sign
    return { base: this.value(num(address - offset | 0), "address"), offset };
  }

  /** How to reach an element of an array or table. */
  place(symbol, index) {
    const { addr, elem, count } = symbol;
    if (index.op === "num") {
      if (this.checked && (index.value < 0 || index.value >= count)) this.emit("address", "ebreak");
      return this.fixedPlace(addr + index.value * elem | 0);
    }
    const [start, startsAt] = addr >= VARIABLES ? [GP, VARIABLES] : addr === SCREEN ? [TP, SCREEN] : [null, TABLES];
    let offset = addr - startsAt, rest = index;
    if (this.checked) {
      rest = this.testIndex(index, symbol);
    } else if (index.op === "+" && index.b.op === "num" && fits12(offset + index.b.value * elem)) {
      offset += index.b.value * elem;                        // a[i + 1]: the 1 costs nothing here
      rest = index.a;
    }
    // a[i], a[i + 1] and b[i] differ only in the offset, so one base will do for all.
    const scaled = withConstant("<<", rest, Math.log2(elem));
    const key = scaled.key === null ? null : `${startsAt} + ${scaled.key}`;
    if (key !== null && this.known.has(key)) return { base: this.known.get(key), offset };
    const rs1 = this.value(scaled, "address"), rs2 = start ?? this.value(num(startsAt), "address");
    const base = this.virtual();
    this.emit("address", "add", { rd: base, rs1, rs2 });
    if (key !== null) this.known.set(key, base);
    return { base, offset };
  }

  /** Checked mode: stops the machine if the index is not in 0 to count - 1. In a
   *  comparison without sign, negative numbers are larger than every count. */
  testIndex(index, { name, count }) {
    const register = this.value(index, "address"), tested = inRegister(register, index.key);
    const key = index.key === null ? null : `${name}[${index.key}] is tested`;
    if (key !== null && this.known.has(key)) return tested;
    const limit = this.value(num(count), "address"), good = this.label();
    this.emit("address", "bltu", { rs1: register, rs2: limit, label: good });
    this.emit("address", "ebreak");
    this.mark(good);
    if (key !== null) this.known.set(key, register);
    return tested;
  }

  // ---- calls

  /** Calls a function; rd gets the value, or null if nobody wants it. */
  call({ symbol, args }, role, rd) {
    // Constants and local variables can be fetched last, because no call changes them.
    const ready = args.map(arg => arg.op === "num" || arg.op === "local" ? null : this.value(arg, "value"));
    args.forEach((arg, i) => {
      if (arg.op === "num") this.emit("call", "li", { rd: A0 + i, imm: arg.value });
      else this.emit("call", "mv", { rd: A0 + i, rs1: ready[i] ?? this.home(arg.symbol) });
    });
    this.emit("call", "call", { name: symbol.name, link: RA, uses: args.map((_, i) => A0 + i), clobbers: this.clobbersOf(symbol) });
    this.known.clear();                                      // the function may have changed any global variable
    if (rd !== null) this.emit(role, "mv", { rd, rs1: A0 });
  }

  /** Calls a routine of the runtime with two values. It returns through t0, so that
   *  a function that calls nothing else need not save ra. */
  runtime(name, resultIn, a, b, role, rd) {
    const x = this.value(a, role), y = b.op === "num" ? null : this.value(b, role);
    this.emit("call", "mv", { rd: A0, rs1: x });
    if (y === null) this.emit("call", "li", { rd: A1, imm: b.value });
    else this.emit("call", "mv", { rd: A1, rs1: y });
    this.emit("call", "call", { name, link: T0, uses: [A0, A1], clobbers: RUNTIME[name].clobbers });
    this.emit(role, "mv", { rd, rs1: resultIn });
  }

  // ---- statements

  block(body) {
    for (const s of body) if (this.reachable) this.statement(s);
  }

  statement(s) {
    this.begin(s);
    switch (s.kind) {
      case "assign": return this.assign(s);
      case "store": return this.storeElement(s);
      case "call": return this.callStatement(s);
      case "if": return this.branches(s);
      case "while": return this.whileLoop(s);
      case "for": return this.forLoop(s);
      case "return": return this.returnStatement(s);
      case "break": return this.emit("jump", "j", { label: this.loops.at(-1).exit });
      case "continue": return this.emit("jump", "j", { label: this.loops.at(-1).next });
      default: throw new Error(`unknown statement ${s.kind}`);
    }
  }

  assign(s) {
    let e = simplify(s.value);
    if (s.op !== "=") e = binary(s.op[0], variable(s.symbol), e);
    if (s.symbol.kind !== "local") {
      const register = this.value(e, "value");
      this.store(this.fixedPlace(s.symbol.addr), 4, register);
    } else if (e.op === "local") {
      this.emit("value", "mv", { rd: this.home(s.symbol), rs1: this.home(e.symbol), keep: true });
    } else {
      this.into(this.home(s.symbol), e, "value");
    }
  }

  storeElement(s) {
    const { elem } = s.symbol, index = simplify(s.index), e = simplify(s.value);
    if (s.op === "=") {
      const register = this.value(e, "value");
      this.store(this.place(s.symbol, index), elem, register);
    } else {
      const place = this.place(s.symbol, index), old = this.virtual();
      this.load(place, elem, "value", old);
      this.store(place, elem, this.value(binary(s.op[0], inRegister(old, null), e), "value"));
    }
  }

  callStatement(s) {
    const { name } = s.call;
    if (name === "sleep") this.emit("call", "wfi");
    else if (name === "halt") this.emit("call", "ecall");
    else this.call(simplify(s.call), "value", null);
  }

  branches(first) {
    const end = this.label();
    for (let part = first; part; part = part.next) {
      const test = part.kind === "else" ? num(1) : simplify(part.cond);
      if (test.op === "num" && test.value === 0) continue;   // its block can never run
      const no = this.label();
      this.begin(part);
      this.jumpIf(test, false, no);
      this.block(part.body);
      if (!no.used) break;                                   // what follows can never run
      if (part.next) {
        this.begin(part.next);                               // elif or else: skip it after the block above it
        this.emit("jump", "j", { label: end });
      }
      this.mark(no);
    }
    this.mark(end);
  }

  whileLoop(s) {
    const next = this.label(), exit = this.label();
    const test = simplify(s.cond);
    if (test.op === "num" && test.value === 0) return;       // its block can never run
    this.depth++;
    this.mark(next);
    this.jumpIf(test, false, exit);
    this.loops.push({ exit, next });
    this.block(s.body);
    this.loops.pop();
    this.begin(s);
    this.emit("jump", "j", { label: next });
    this.depth--;
    this.mark(exit);
  }

  forLoop(s) {
    const i = this.home(s.symbol), from = simplify(s.from), to = simplify(s.to);
    const top = this.label(), next = this.label(), exit = this.label();
    if (from.op === "local") this.emit("loop", "mv", { rd: i, rs1: this.home(from.symbol), keep: true });
    else this.into(i, from, "loop");
    let limit;
    if (to.op === "local" && changes(s.body, to.symbol)) {   // the loop counts to the value it has now
      limit = this.virtual();
      this.into(limit, to, "loop");
    } else {
      limit = this.value(to, "loop");
    }
    const [fromLow, fromHigh] = range(from), [toLow, toHigh] = range(to);
    if (fromHigh >= toLow) this.emit("loop", "bge", { rs1: i, rs2: limit, label: exit });
    s.symbol.range = [fromLow, Math.max(fromLow, toHigh - 1)];

    this.depth++;
    this.mark(top);
    this.loops.push({ exit, next });
    this.block(s.body);
    this.loops.pop();
    this.mark(next);
    this.begin(s);
    this.emit("loop", "addi", { rd: i, rs1: i, imm: 1 });
    this.emit("loop", "blt", { rs1: i, rs2: limit, label: top });
    this.depth--;
    this.mark(exit);
    this.emit("loop", "nothing", { ends: s.symbol });
  }

  returnStatement(s) {
    if (s.value) this.into(A0, simplify(s.value), "value");
    this.emit("jump", "ret", { uses: s.value ? [A0] : [] });
  }
}

/** Does a block give a new value to this local variable? */
function changes(body, symbol) {
  return body.some(s => {
    if (s.kind === "assign") return s.symbol === symbol;
    if (s.kind === "while" || s.kind === "for") return changes(s.body, symbol);
    for (let part = s.kind === "if" ? s : null; part; part = part.next) if (changes(part.body, symbol)) return true;
    return false;
  });
}

/** { code, symbols }: the instructions of a function, and for every virtual register
 *  the local variable that lives in it, or null. */
export function generate(fn, options) {
  return new Generator(fn, options).run();
}
