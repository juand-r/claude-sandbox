// Makes random Pane programs. They are valid, they come to an end, and between them
// they use everything the language has, with a taste for awkward numbers.
//
// A line that never runs tests little, and zeros hide mistakes. So main goes through
// several rounds. Each begins with other numbers in all variables and arrays (stir), and
// ends with a call of every function.
//
//   randomProgram(seed, { wild, large }) -> { source, tree }
//
// The program is made as a syntax tree and then written down. tree has the form that
// syntax.mjs describes, without lines and ids, so that a test can see whether the parser
// understands the text as it was meant. This file knows the strength of the operators
// from docs/LANGUAGE.md, not from the parser.
//
// wild: some array indices are not kept inside the array. For checked mode.
// large: main is so long that branches cannot reach over all of it.

// ------------------------------------------------------------- chance

/** Random numbers that depend only on the seed (xorshift32). */
class Random {
  constructor(seed) {
    this.state = Math.imul(seed + 1, 0x9E3779B1) | 1;
    for (let i = 0; i < 8; i++) this.bits();
  }

  bits() {
    let x = this.state;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    return this.state = x;
  }

  /** 0 to n - 1 */
  below(n) { return (this.bits() >>> 0) % n; }
  between(low, high) { return low + this.below(high - low + 1); }
  chance(p) { return this.below(1000) < 1000 * p; }
  pick(list) { return list[this.below(list.length)]; }

  /** One of the keys of { key: weight }. */
  weighted(weights) {
    const entries = Object.entries(weights);
    let rest = this.below(entries.reduce((sum, [, w]) => sum + w, 0));
    for (const [key, w] of entries) if ((rest -= w) < 0) return key;
    throw new Error("weights must be whole numbers");
  }
}

const LOWEST = -2147483648;
// Around the limits of immediates, elements, shift distances and of the numbers themselves.
const AWKWARD = [
  0, 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 16, 17, 24, 31, 32, 33, 60, 63, 64, 100, 127, 128, 180, 255, 256, 257, 640, 1000,
  2046, 2047, 2048, 2049, 4094, 4095, 4096, 4097, 32767, 32768, 65535, 65536, 0xFFFFF, 0x100000, 0x7FFFF7FF, 0x7FFFF800,
  0x7FFFFFFE, 0x7FFFFFFF, -1, -1, -2, -3, -4, -5, -7, -8, -9, -16, -31, -32, -33, -100, -128, -256, -2046, -2047, -2048, -2049, -2050,
  -4095, -4096, -4097, -32768, -65536, -0x7FFFFFFF, LOWEST, LOWEST,
];

// ------------------------------------------------------------- writing

const STRENGTH = {
  or: 1, and: 2, not: 3, "==": 4, "!=": 4, "<": 4, "<=": 4, ">": 4, ">=": 4,
  "|": 5, "^": 6, "&": 7, "<<": 8, ">>": 8, ">>>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10,
};
const SIGN = 11, STRONGEST = 12;
const COMPARISONS = ["==", "!=", "<", "<=", ">", ">="];

const strengthOf = e => e.kind === "binary" ? STRENGTH[e.op] : e.kind !== "unary" ? STRONGEST : e.op === "not" ? STRENGTH.not : SIGN;

class Writer {
  constructor(random) {
    this.random = random;
    this.lines = [];
  }

  number(value) {
    const { random } = this;
    if (value === LOWEST && random.chance(0.5)) return "-2147483648";
    if (value < 0 || random.chance(0.15)) {
      const digits = (value >>> 0).toString(16);
      return "0x" + (random.chance(0.5) ? digits.toUpperCase() : digits);
    }
    if (random.chance(0.03)) return "0b" + value.toString(2);
    const digits = String(value);
    return digits.length > 3 && random.chance(0.3) ? `${digits.slice(0, -3)}_${digits.slice(-3)}` : digits;
  }

  /** e as text, in parentheses if it is weaker than least, and now and then without need. */
  expression(e, least = 0) {
    const text = this.bare(e);
    return strengthOf(e) < least || this.random.chance(0.03) ? `(${text})` : text;
  }

  bare(e) {
    switch (e.kind) {
      case "number": return this.number(e.value);
      case "name": return e.name;
      case "index": return `${e.name}[${this.expression(e.index)}]`;
      case "call": return `${e.name}(${e.args.map(arg => this.expression(arg)).join(", ")})`;
      case "unary": return e.op === "not" ? `not ${this.expression(e.arg, STRENGTH.not)}` : e.op + this.expression(e.arg, SIGN);
      case "binary": {
        const own = STRENGTH[e.op], comparison = COMPARISONS.includes(e.op);
        const space = !/[a-z]/.test(e.op) && this.random.chance(0.05) ? "" : " ";
        return this.expression(e.left, comparison ? own + 1 : own) + space + e.op + space + this.expression(e.right, own + 1);
      }
      default: throw new Error(`cannot write ${e.kind}`);
    }
  }

  line(depth, text) {
    const { random } = this;
    if (random.chance(0.04)) this.lines.push(random.pick(["", "# a line of its own", "      # indented as it likes"]));
    this.lines.push("    ".repeat(depth) + text + (random.chance(0.05) ? random.pick(["  # why not", " #", "   ## x = 1:"]) : random.chance(0.02) ? "   " : ""));
  }

  declaration(d) {
    switch (d.kind) {
      case "const": return this.line(0, `const ${d.name} = ${this.expression(d.value)}`);
      case "table": {
        const values = d.values.map(v => this.expression(v));
        const cut = values.length > 4 && this.random.chance(0.5) ? this.random.between(1, values.length - 1) : values.length;
        const first = `table ${d.name} ${d.elem} = ${values.slice(0, cut).join(", ")}`;
        if (cut === values.length) return this.line(0, first);
        this.line(0, first + ",");
        return this.line(this.random.below(3), values.slice(cut).join(", "));
      }
      case "var": return this.line(0, `var ${d.name}${d.elem ? ` ${d.elem}[${this.expression(d.count)}]` : ""}${d.value ? ` = ${this.expression(d.value)}` : ""}`);
      case "fun":
        this.line(0, `fun ${d.name}(${d.params.join(", ")}):`);
        return this.block(d.body, 1);
      default: throw new Error(`cannot write ${d.kind}`);
    }
  }

  block(body, depth) {
    for (const s of body) this.statement(s, depth);
  }

  statement(s, depth) {
    switch (s.kind) {
      case "assign": return this.line(depth, `${s.name} ${s.op} ${this.expression(s.value)}`);
      case "store": return this.line(depth, `${s.name}[${this.expression(s.index)}] ${s.op} ${this.expression(s.value)}`);
      case "call": return this.line(depth, this.bare(s.call));
      case "return": return this.line(depth, s.value ? `return ${this.expression(s.value)}` : "return");
      case "break": case "continue": return this.line(depth, s.kind);
      case "while":
        this.line(depth, `while ${this.expression(s.cond)}:`);
        return this.block(s.body, depth + 1);
      case "for":
        this.line(depth, `for ${s.name} in ${this.expression(s.from)}..${this.expression(s.to)}:`);
        return this.block(s.body, depth + 1);
      case "if":
        for (let part = s; part; part = part.next) {
          this.line(depth, part.kind === "else" ? "else:" : `${part.kind} ${this.expression(part.cond)}:`);
          this.block(part.body, depth + 1);
        }
        return undefined;
      default: throw new Error(`cannot write ${s.kind}`);
    }
  }
}

// ------------------------------------------------------------- inventing

const number = value => ({ kind: "number", value });
const name = text => ({ kind: "name", name: text });
const unary = (op, arg) => ({ kind: "unary", op, arg });
const binary = (op, left, right) => ({ kind: "binary", op, left, right });
const call = (fn, args) => ({ kind: "call", name: fn, args });
const assign = (target, value, op = "=") => ({ kind: "assign", name: target, op, value });

const SIZE = { bytes: 1, halves: 2, words: 4 };
const LOCAL_NAMES = ["a", "b", "c", "d", "e", "f", "g", "h", "p", "q", "r", "s", "t", "u", "v", "w"];
const LOOP_NAMES = ["i", "j", "k", "m"];
const ARRAY_BYTES = 400;                 // leaves enough of the memory for deep recursion
const STEPS = { function: 150, main: 6000 };       // so many statements run at most, usually far fewer
const ROUNDS = 4;
const LARGE = 12;                        // so many times longer is main in a large program
const HALT = 0.03;                       // chance that a halt() may stand at a place: they end the test early
const DEEPEST_CALL = 4;                  // how often a function may call itself inside itself
const NUMBERS = 32;                      // in the table from which the variables and arrays are filled
const FILLED = 32;                       // elements of the screen that are filled, too; most lines use these

class Inventor {
  constructor(random, { wild, large }) {
    this.random = random;
    this.wild = wild;
    this.large = large;
    this.constants = new Set();
    this.variables = [];
    this.arrays = [{ name: "screen", kind: "halves", count: 2304 }];
    this.tables = [];
    this.functions = [];                 // { name, params (their number), gives, cost, circular }
    this.declarations = [];
  }

  // ---- numbers

  literal() {
    const { random } = this;
    const value = random.chance(0.12) ? random.bits() | 0 : random.chance(0.3) ? random.below(12) : random.pick(AWKWARD);
    return value < 0 && value !== LOWEST && random.chance(0.7) ? unary("-", number(-value)) : number(value);
  }

  /** Does the compiler know the value of e? Then it refuses some of them. */
  isKnown(e) {
    switch (e.kind) {
      case "number": return true;
      case "name": return this.constants.has(e.name);
      case "unary": return this.isKnown(e.arg);
      case "binary": return this.isKnown(e.left) && this.isKnown(e.right);
      default: return false;
    }
  }

  // ---- expressions. here: what is known about the place in the program, see fun()

  expression(here, depth) {
    const { random } = this;
    if (depth <= 0) return this.leaf(here);
    const kind = random.weighted({ leaf: 3, arithmetic: 8, bits: 5, shift: 4, divide: 2, compare: 3, logic: 3, sign: 2, call: 4, tower: 1 });
    const part = () => this.expression(here, depth - 1 - random.below(2));
    switch (kind) {
      case "leaf": return this.leaf(here);
      case "arithmetic": return binary(random.pick(["+", "+", "-", "-", "*"]), part(), part());
      case "bits": return binary(random.pick(["&", "|", "^"]), part(), part());
      case "shift": {
        const right = random.chance(0.6) ? number(random.below(32)) : part();
        return binary(random.pick(["<<", ">>", ">>>"]), part(), this.isKnown(right) ? number(random.below(32)) : right);
      }
      case "divide": {
        let right = random.chance(0.6) ? this.literal() : part();
        if (this.isKnown(right)) right = number(random.pick(AWKWARD.filter(v => v !== 0)));
        return binary(random.pick(["/", "%"]), part(), right);
      }
      case "compare": return binary(random.pick(COMPARISONS), part(), random.chance(0.3) ? this.literal() : part());
      case "logic": return random.chance(0.25) ? unary("not", part()) : binary(random.pick(["and", "or"]), part(), part());
      case "sign": return unary(random.pick(["-", "~"]), part());
      case "call": return this.callFor(here, depth, true) ?? this.leaf(here);
      case "tower": return this.tower(here, random.between(3, 16));
      default: throw new Error(kind);
    }
  }

  /** An expression whose value is used for sure. Here and nowhere else TIME can stand: the
   *  compiler does not read the clock where the value cannot matter, as in TIME & 0, and
   *  a test could not tell which of several reads is missing. */
  needed(here, depth) {
    const { random } = this;
    if (random.chance(0.97)) return this.expression(here, depth);
    const op = () => random.pick(["+", "-", "^"]), part = () => random.chance(0.6) ? name("TIME") : this.leaf(here);
    return random.pick([
      () => name("TIME"),
      () => binary(op(), part(), name("TIME")),
      () => binary(op(), binary(op(), name("TIME"), part()), part()),
      () => binary(op(), part(), binary(op(), part(), name("TIME"))),
    ])();
  }

  /** a + (b - (c ^ (...))): every left side waits until the right side is done, so this
   *  needs many registers at the same time. */
  tower(here, height) {
    const { random } = this;
    let e = this.waiting(here);
    for (let i = 0; i < height; i++) {
      const inside = random.chance(0.06) ? this.callFor(here, 1, true) : null;
      e = binary(random.pick(["+", "-", "^", "&", "|", "<", "=="]), inside ?? this.waiting(here), e);
    }
    return e;
  }

  /** Something that has to be fetched or worked out. */
  waiting(here) {
    const { random } = this;
    if (random.chance(0.4)) return this.element(here, 1);
    if (random.chance(0.4)) return binary(random.pick(["+", "*", "^", ">>"]), this.leaf(here), number(random.between(1, 9)));
    return this.leaf(here);
  }

  leaf(here) {
    const { random } = this;
    const locals = [...here.sure];
    const kind = random.weighted({
      literal: 5, local: locals.length > 0 ? 12 : 0, variable: this.variables.length > 0 ? 5 : 0,
      constant: this.constants.size > 0 ? 2 : 0, element: 4, device: 1,
    });
    switch (kind) {
      case "literal": return this.literal();
      case "local": return name(random.pick(locals));
      case "variable": return name(random.pick(this.variables));
      case "constant": return name(random.pick([...this.constants]));
      case "element": return this.element(here, 0);
      case "device": return name(random.pick(["KEYS", "TONE"]));
      default: throw new Error(kind);
    }
  }

  element(here, depth) {
    const array = this.random.pick(this.random.chance(0.8) ? [...this.arrays, ...this.tables] : this.arrays);
    return { kind: "index", name: array.name, index: this.index(here, array, depth) };
  }

  /** An index that is inside the array, unless the program is wild. */
  index(here, { count }, depth) {
    const { random } = this;
    const counters = [...here.counters].filter(([, [low, high]]) => low >= 0 && high < count);
    const used = count > FILLED && random.chance(0.8) ? FILLED : count;
    const mask = 2 ** Math.floor(Math.log2(used)) - 1;       // the largest 0b1..1 that is an index
    if (this.wild && random.chance(0.03)) {
      const e = binary(random.pick(["-", "&", "+"]), this.leaf(here), number(random.pick([1, 2, 3, 7, 15])));
      if (!this.isKnown(e)) return e;
    }
    const inside = () => {
      const e = this.expression(here, depth);
      return this.isKnown(e) ? name(random.pick([...here.sure, "KEYS"])) : e;
    };
    switch (random.weighted({ literal: 3, counter: counters.length > 0 ? 12 : 0, mask: 5, shift: 1, truth: 1, remainder: 1 })) {
      case "literal": return number(random.below(count));
      case "counter": {
        const [counter, [low, high]] = random.pick(counters);
        const step = random.between(-Math.min(low, 3), Math.min(count - 1 - high, 3));       // as in a[i + 1]
        if (step === 0 || random.chance(0.4)) return name(counter);
        return step < 0 ? binary("-", name(counter), number(-step)) : binary("+", name(counter), number(step));
      }
      case "mask": return binary("&", inside(), number(mask));
      case "shift": return mask === 0 ? number(0) : binary(">>>", inside(), number(32 - Math.log2(mask + 1)));
      case "truth": return count > 1 ? binary(random.pick(COMPARISONS), inside(), this.leaf(here)) : number(0);
      case "remainder": {                // x % n can be negative, so: (x % n + n) % n
        const once = binary("%", inside(), number(count));
        return binary("%", binary("+", once, number(count)), number(count));
      }
      default: throw new Error("index");
    }
  }

  /** A call of some function that is allowed here, or null. */
  callFor(here, depth, needsValue) {
    const { random } = this;
    const allowed = this.functions.filter(f => (f.gives || !needsValue) && here.weight * f.cost <= here.limit - here.spent);
    const inner = here.recursion && here.recursion.calls > 0 && here.weight === 1
      ? here.recursion.group.filter(f => f.gives || !needsValue) : [];
    if (inner.length > 0 && random.chance(0.5)) {
      here.recursion.calls--;
      const f = random.pick(inner);
      const args = Array.from({ length: f.params - 1 }, () => this.needed(here, Math.min(depth - 1, 1)));
      return call(f.name, [binary("-", name(here.recursion.left), number(1)), ...args]);
    }
    return allowed.length === 0 ? null : this.callOf(random.pick(allowed), here, depth);
  }

  callOf(f, here, depth) {
    const { random } = this;
    here.spent += here.weight * f.cost;
    const args = Array.from({ length: f.params }, () => this.needed(here, Math.min(depth - 1, 2)));
    if (f.circular) args[0] = random.chance(0.5) ? number(random.between(0, DEEPEST_CALL)) : binary("&", args[0], number(3));
    return call(f.name, args);
  }

  /** What an if or a loop tests. Most of them should come out both ways in some rounds. */
  condition(here, depth) {
    const { random } = this;
    if (random.chance(0.3)) return this.expression(here, depth);
    const changing = () => random.chance(0.6) ? this.element(here, 1) : this.leaf(here);
    return random.pick([
      () => binary(random.pick(["<", "<=", ">", ">="]), changing(), changing()),
      () => binary("&", changing(), number(2 ** random.below(5))),
      () => unary("not", binary("&", changing(), number(2 ** random.below(5)))),
      () => binary(random.pick(["and", "or"]), this.condition(here, depth - 1), this.condition(here, depth - 1)),
    ])();
  }

  // ---- statements

  /** Fills body. Returns the local variables that surely have a value after it, or null
   *  if the program never gets there. */
  block(here, body, size) {
    let end = here;
    for (let i = 0; i < size; i++) {
      const sure = this.statement(end, body);
      if (sure === null) {
        if (this.random.chance(0.9)) return null;
        this.statement({ ...end, spent: end.limit }, body);  // a line that can never run
        return null;
      }
    }
    return end.sure;
  }

  /** Adds one statement, or two that belong together, and updates here.sure. Returns
   *  null if the program does not go on after it. */
  statement(here, body) {
    const { random } = this;
    here.spent += here.weight;
    const room = here.depth < 4 && here.spent < here.limit;
    const kind = random.weighted({
      local: 12, global: 6, store: 8, tone: 1, call: 5, if: room ? 8 : 0, for: room ? 5 : 0, while: room ? 3 : 0,
      leave: here.inLoop || (here.depth > 0 && !here.stays) ? 2 : 0, sleep: here.weight === 1 && here.sleeps.left > 0 ? 6 : 0, halt: here.depth > 1 && random.chance(this.large ? HALT / LARGE : HALT) ? 1 : 0,
    });
    const op = () => random.weighted({ "=": 4, "+=": 1, "-=": 1 });
    const size = () => random.between(0, 4);
    switch (kind) {
      case "local": {
        const target = random.pick(LOCAL_NAMES.filter(n => !here.fixed.has(n)));
        body.push(assign(target, this.needed(here, size()), here.sure.has(target) ? op() : "="));
        here.sure.add(target);
        return here.sure;
      }
      case "global":
        if (this.variables.length > 0) body.push(assign(random.pick(this.variables), this.needed(here, size()), op()));
        else body.push(assign("TONE", this.needed(here, size())));
        return here.sure;
      case "tone":
        body.push(assign("TONE", this.expression(here, size()), op()));
        return here.sure;
      case "store": {
        const array = random.pick(this.arrays);
        body.push({ kind: "store", name: array.name, index: this.index(here, array, random.between(0, 2)), op: op(), value: this.needed(here, size()) });
        return here.sure;
      }
      case "call": {
        const e = this.callFor(here, 3, false);
        body.push(e ? { kind: "call", call: e } : assign("TONE", this.expression(here, size())));
        return here.sure;
      }
      case "sleep":
        here.sleeps.left--;
        body.push({ kind: "call", call: call("sleep", []) });
        return here.sure;
      case "halt":
        body.push({ kind: "call", call: call("halt", []) });
        return null;
      case "leave": return this.leave(here, body);
      case "if": return this.branches(here, body);
      case "for": return this.forLoop(here, body);
      case "while": return this.whileLoop(here, body);
      default: throw new Error(kind);
    }
  }

  leave(here, body) {
    const { random } = this;
    const kind = here.inLoop && (here.stays || random.chance(0.7)) ? random.pick(["break", "continue"]) : "return";
    body.push(kind === "return" ? { kind, value: here.gives ? this.expression(here, random.between(0, 3)) : null } : { kind });
    return null;
  }

  /** Fills the block of an if or a loop. changes: what is different inside. */
  inner(here, body, changes = {}) {
    const place = { ...here, sure: new Set(here.sure), depth: here.depth + 1, ...changes };
    const sure = this.block(place, body, this.random.between(1, 4));
    here.spent = place.spent;
    return sure;
  }

  branches(here, body) {
    const { random } = this;
    const condition = () => this.condition(here, random.between(1, 3));
    const first = { kind: "if", cond: condition(), body: [], next: null };
    const ends = [this.inner(here, first.body)];
    let last = first;
    while (random.chance(0.25)) {
      last = last.next = { kind: "elif", cond: condition(), body: [], next: null };
      ends.push(this.inner(here, last.body));
    }
    const isComplete = random.chance(0.4);
    if (isComplete) {
      last.next = { kind: "else", body: [] };
      ends.push(this.inner(here, last.next.body));
    } else {
      ends.push(here.sure);
    }
    body.push(first);
    const open = ends.filter(sure => sure !== null);
    if (open.length === 0) return null;
    here.sure = new Set([...open[0]].filter(n => open.every(sure => sure.has(n))));
    return here.sure;
  }

  forLoop(here, body) {
    const { random } = this;
    const open = [...here.counters.keys()];
    const counter = random.pick(LOOP_NAMES.filter(n => !open.includes(n)));
    const most = Math.min(8, Math.floor((here.limit - here.spent) / here.weight / 3));
    if (most < 1) return this.whileLoop(here, body);
    const rounds = random.chance(0.1) ? 0 : random.between(1, most);
    let low = random.weighted({ zero: 5, one: 1, any: 1 });
    low = low === "zero" ? 0 : low === "one" ? 1 : random.pick([-3, 5, 100, LOWEST, 2147483647 - rounds]);
    const literal = value => value < 0 && value !== LOWEST ? unary("-", number(-value)) : number(value);
    let from = literal(low), to = literal(low + rounds), high = low + rounds - 1;
    if (random.chance(0.3)) {                                // the end is known only when the program runs
      const mask = 2 ** Math.floor(Math.log2(most + 1)) - 1;
      from = number(low = 0);
      to = binary("&", this.expression(here, 1), number(mask));
      high = mask - 1;
    } else if (random.chance(0.1)) {
      to = this.expression(here, 1);
      from = to;                                             // never runs
    }
    const loop = { kind: "for", name: counter, from, to, body: [] };
    this.inner(here, loop.body, {
      sure: new Set([...here.sure, counter]), counters: new Map([...here.counters, [counter, [low, Math.max(low, high)]]]),
      weight: here.weight * Math.max(1, high - low + 1), inLoop: true,
    });
    body.push(loop);
    return here.sure;
  }

  /** Every round takes one from a variable that nothing else changes. */
  whileLoop(here, body) {
    const { random } = this;
    const most = Math.max(1, Math.min(8, Math.floor((here.limit - here.spent) / here.weight / 3)));
    const fuel = LOCAL_NAMES.find(n => !here.fixed.has(n) && !here.sure.has(n));
    if (fuel === undefined || here.fixed.size > 6) {
      body.push(assign("TONE", this.expression(here, 1)));
      return here.sure;
    }
    const mask = 2 ** Math.floor(Math.log2(most + 1)) - 1;
    body.push(assign(fuel, random.chance(0.5) ? number(random.between(random.chance(0.1) ? 0 : 1, most)) : binary("&", this.expression(here, 1), number(mask))));
    here.sure.add(fuel);
    const loop = { kind: "while", cond: null, body: [] };
    const less = assign(fuel, number(1), "-=");
    const style = random.weighted({ plain: 3, extra: 3, forever: 2 });
    const running = binary(">", name(fuel), number(0));
    const changes = { fixed: new Set([...here.fixed, fuel]), weight: here.weight * most, inLoop: true };
    if (style === "forever") {
      loop.cond = number(1);
      loop.body.push({ kind: "if", cond: binary("<=", name(fuel), number(0)), body: [{ kind: "break" }], next: null }, less);
    } else {
      loop.cond = style === "plain" ? random.pick([running, name(fuel)]) : binary("and", running, this.condition(here, 2));
      loop.body.push(less);
    }
    this.inner(here, loop.body, changes);
    body.push(loop);
    return here.sure;
  }

  // ---- declarations

  /** A value that is known when the program is compiled. */
  constant(depth) {
    const { random } = this;
    if (depth === 0) return this.constants.size > 0 && random.chance(0.4) ? name(random.pick([...this.constants])) : this.literal();
    const op = random.pick(Object.keys(STRENGTH).filter(o => o !== "not"));
    if (random.chance(0.2)) return unary(random.pick(["-", "~", "not"]), this.constant(depth - 1));
    if (op === "/" || op === "%") return binary(op, this.constant(depth - 1), number(random.pick(AWKWARD.filter(v => v !== 0))));
    if (op === "<<" || op === ">>" || op === ">>>") return binary(op, this.constant(depth - 1), number(random.below(32)));
    return binary(op, this.constant(depth - 1), this.constant(depth - 1));
  }

  globals() {
    const { random } = this;
    for (let i = random.below(4); i > 0; i--) {
      const n = `C${i}`;
      this.declarations.push({ kind: "const", name: n, value: this.constant(random.below(4)) });
      this.constants.add(n);
    }
    for (let i = random.between(0, 5); i > 0; i--) {
      this.declarations.push({ kind: "var", name: `x${i}`, elem: null, count: null, value: random.chance(0.4) ? this.constant(random.below(2)) : null });
      this.variables.push(`x${i}`);
    }
    let bytes = ARRAY_BYTES;
    for (let i = random.between(1, 4); i > 0; i--) {
      const kind = random.pick(["bytes", "halves", "words"]);
      const count = random.between(1, Math.min(60, Math.floor(bytes / SIZE[kind])));
      bytes -= SIZE[kind] * count + 3;
      if (bytes < 8) break;
      this.declarations.push({ kind: "var", name: `list${i}`, elem: kind, count: number(count), value: null });
      this.arrays.push({ name: `list${i}`, kind, count });
    }
    for (let i = random.below(3); i > 0; i--) {
      const kind = random.pick(["bytes", "halves", "words"]), count = random.between(1, 12);
      const value = () => {
        const e = this.constant(random.below(2));
        return kind === "words" ? e : binary("&", e, number(kind === "bytes" ? 255 : 65535));
      };
      this.declarations.push({ kind: "table", name: `data${i}`, elem: kind, values: Array.from({ length: count }, value) });
      this.tables.push({ name: `data${i}`, kind, count });
    }
  }

  /** Puts other numbers into all variables and arrays in every round. */
  stir(round) {
    const { random } = this;
    const some = (...parts) => {                             // numbers[i * 5 + round * 3 & 31], for example
      const place = parts.map(([variable, step]) => binary("*", name(variable), number(step))).reduce((a, b) => binary("+", a, b));
      return { kind: "index", name: "numbers", index: binary("&", place, number(NUMBERS - 1)) };
    };
    const step = () => 2 * random.between(0, 6) + 1;
    return [
      ...this.variables.map(variable => assign(variable, some([round, step()]))),
      ...this.arrays.map(({ name: array, count }) => ({
        kind: "for", name: "i", from: number(0), to: number(Math.min(count, FILLED)),
        body: [{ kind: "store", name: array, index: name("i"), op: "=", value: some(["i", step()], [round, step()]) }],
      })),
    ];
  }

  /** Calls every function, so that something in the memory depends on it. */
  callAll(here, body) {
    this.functions.forEach((f, i) => {
      const e = this.callOf(f, here, 2);
      body.push(f.gives ? { kind: "store", name: "screen", index: number(FILLED + i), op: "+=", value: e } : { kind: "call", call: e });
    });
  }

  /** The body of a function. */
  fun(fn, limit, sleeps, recursion = null) {
    const { random } = this;
    const params = LOCAL_NAMES.slice(0, fn.params);
    const here = {
      sure: new Set(params),             // local variables that surely have a value
      fixed: new Set(recursion ? [params[0]] : []),          // and those that must not be changed
      counters: new Map(),               // open for loops: variable -> [lowest, highest value]
      depth: 0, inLoop: false, stays: false,                 // stays: nothing may leave the function here
      weight: 1, spent: 0, limit,        // how often this place runs; statements run so far; the most that may
      gives: fn.gives, sleeps,
      recursion: recursion && { group: recursion, calls: 2, left: params[0] },
    };
    const body = [];
    if (recursion) {
      const last = fn.gives ? this.expression({ ...here, recursion: null }, 1) : null;       // here it must not call itself
      body.push({ kind: "if", cond: binary("<=", name(params[0]), number(0)), body: [{ kind: "return", value: last }], next: null });
    }
    if (fn.name === "main") {
      const round = "n", loop = { kind: "for", name: round, from: number(0), to: number(ROUNDS), body: this.stir(round) };
      const place = { ...here, sure: new Set([round]), counters: new Map([[round, [0, ROUNDS - 1]]]), stays: true, depth: 1, weight: ROUNDS };
      // In a large program this is so long that branches do not reach over it, and the way back neither.
      for (let k = 0; k < (this.large ? LARGE : 1); k++) {
        place.spent = 0;
        this.branches(place, loop.body);
      }
      this.callAll(place, loop.body);
      body.push(loop);
    }
    const sure = this.block(here, body, random.between(1, fn.name === "main" ? 9 : 5));
    if (fn.gives && sure !== null) body.push({ kind: "return", value: this.expression(here, random.between(1, 4)) });
    this.declarations.push({ kind: "fun", name: fn.name, params, body });
    return here.spent;
  }

  program() {
    const { random } = this;
    this.globals();
    for (let i = random.between(0, 5); i > 0; i--) {
      const isCircular = random.chance(0.25);
      const group = Array.from({ length: isCircular && random.chance(0.4) ? 2 : 1 }, (_, k) => ({
        name: `f${i}${"ab"[k]}`, params: random.between(isCircular ? 1 : 0, 6), gives: random.chance(0.7), circular: isCircular, cost: 1,
      }));
      const spent = group.map(fn => this.fun(fn, STEPS.function / (isCircular ? 10 : 1), { left: 0 }, isCircular ? group : null));
      for (const fn of group) fn.cost = Math.max(...spent) * (isCircular ? 2 ** (DEEPEST_CALL + 1) : 1);
      this.functions.push(...group);
    }
    this.declarations.push({ kind: "table", name: "numbers", elem: "words", values: Array.from({ length: NUMBERS }, () => this.constant(0)) });
    this.fun({ name: "main", params: 0, gives: false }, STEPS.main, { left: random.chance(0.15) ? 3 : 0 });
    // Functions may stand anywhere, constants only above their first use.
    const isFunction = d => d.kind === "fun";
    const order = this.declarations.filter(d => !isFunction(d));
    for (const fn of this.declarations.filter(isFunction)) {
      order.splice(random.chance(0.7) ? order.length : random.below(order.length + 1), 0, fn);
    }
    return order;
  }
}

export function randomProgram(seed, { wild = false, large = false } = {}) {
  const random = new Random(seed);
  const tree = new Inventor(random, { wild, large }).program();
  const writer = new Writer(random);
  for (const d of tree) writer.declaration(d);
  return { source: writer.lines.join("\n") + "\n", tree };
}
