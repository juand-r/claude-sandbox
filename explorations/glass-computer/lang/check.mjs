// Finds out what every name in a program means, works out the constants, gives
// every variable, array and table its address, and refuses programs that cannot
// be right. The rules are in docs/LANGUAGE.md.
//
// check(tree) returns { constants, variables, tables, functions, statements },
// lists of symbols in the order of the text, and writes its results into the tree:
//   expression.constant   the value if it is known now, else null
//   expression.symbol, statement.symbol   what the name stands for
//
// Symbols, all with name, line and doc:
//   const     value
//   var       addr, start (start value or null)     a single number in RAM
//   array     addr, elem (1, 2 or 4), signed, count     also the built-in screen
//   table     the same, and values
//   io        addr, writable                        KEYS, TIME, TONE
//   fun       params, body, gives (has a value), locals (parameters included), calls (a set of fun)
//   builtin                                         sleep, halt
//   local     loop (true for a loop variable)

import { PaneError } from "./syntax.mjs";
import { KEYS, RAM_END, SCREEN, SCREEN_HALVES, TABLES, TABLE_BYTES, TIME, TONE, VARIABLES, VARIABLE_BYTES } from "./target.mjs";

const ELEMENTS = {
  bytes: { elem: 1, signed: false, largest: 255 },
  halves: { elem: 2, signed: false, largest: 65535 },
  words: { elem: 4, signed: true },
};
const WORD = 4;

const BUILT_IN = [
  { kind: "array", name: "screen", addr: SCREEN, elem: 2, signed: false, count: SCREEN_HALVES, doc: "the picture, 8 pixels in every element" },
  { kind: "io", name: "KEYS", addr: KEYS, writable: false, doc: "the keys that are down now" },
  { kind: "io", name: "TIME", addr: TIME, writable: false, doc: "clock cycles since the start" },
  { kind: "io", name: "TONE", addr: TONE, writable: true, doc: "half the length of a sound wave in cycles, minus one" },
  { kind: "builtin", name: "sleep", doc: "waits for the next tick" },
  { kind: "builtin", name: "halt", doc: "stops the machine" },
];

const WHAT = {
  const: "a constant", var: "a global variable", array: "an array", table: "a table", io: "built in",
  fun: "a function", builtin: "built in", local: "a local variable",
};

/** The result of an operator, as the machine would work it out. */
export function compute(op, a, b) {
  switch (op) {
    case "+": return a + b | 0;
    case "-": return a - b | 0;
    case "*": return Math.imul(a, b);
    case "/": return b === 0 ? -1 : a / b | 0;
    case "%": return b === 0 ? a : a % b | 0;
    case "&": return a & b;
    case "|": return a | b;
    case "^": return a ^ b;
    case "<<": return a << b;                    // JavaScript, too, uses the lowest five bits of b
    case ">>": return a >> b;
    case ">>>": return a >>> b | 0;
    case "==": return a === b ? 1 : 0;
    case "!=": return a !== b ? 1 : 0;
    case "<": return a < b ? 1 : 0;
    case "<=": return a <= b ? 1 : 0;
    case ">": return a > b ? 1 : 0;
    case ">=": return a >= b ? 1 : 0;
    case "and": return a !== 0 && b !== 0 ? 1 : 0;
    case "or": return a !== 0 || b !== 0 ? 1 : 0;
    default: throw new Error(`no operator ${op}`);
  }
}

// While the checker walks through a function it keeps the set of local variables
// that surely have a value at this point. NOWHERE stands for a point that is
// never reached, such as the one behind a return.
const NOWHERE = null;

/** What is sure after two ways have come together. */
function meet(a, b) {
  if (a === NOWHERE) return b;
  if (b === NOWHERE) return a;
  return new Set([...a].filter(symbol => b.has(symbol)));
}

class Checker {
  constructor(tree) {
    this.tree = tree;
    this.globals = new Map(BUILT_IN.map(symbol => [symbol.name, { ...symbol, line: 0 }]));
    this.declaredAt = new Map(tree.declarations.map(d => [d.name, d.line]));
    this.fn = null;                              // the function being checked, null in declarations
    this.sure = NOWHERE;                         // the set described above
    this.seen = new Set();                       // local variables that got a value in some line above
    this.loops = [];                             // open loops, innermost last: { symbol, breaks }
  }

  fail(line, text) {
    throw new PaneError(line, text);
  }

  run() {
    const result = { constants: [], variables: [], tables: [], functions: [], statements: this.tree.statements };
    this.free = { ram: VARIABLES, table: TABLES };
    for (const d of this.tree.declarations) {
      const symbol = this.declare(d);
      const list = { const: "constants", var: "variables", array: "variables", table: "tables", fun: "functions" }[symbol.kind];
      result[list].push(symbol);
      this.globals.set(symbol.name, symbol);
    }
    this.functions = result.functions;
    for (const fn of result.functions) this.collectLocals(fn);
    for (const fn of result.functions) this.checkFunction(fn);

    const main = this.globals.get("main");
    const lastLine = this.tree.declarations.at(-1)?.line ?? 1;
    if (main?.kind !== "fun") this.fail(main?.line ?? lastLine, "the program needs a function called main, where it starts: fun main():");
    if (main.params.length > 0) this.fail(main.line, "main cannot have parameters, because nothing calls it with values");
    return result;
  }

  // ---- declarations

  declare(d) {
    const known = this.globals.get(d.name);
    if (known) {
      this.fail(d.line, known.line === 0
        ? `"${d.name}" is built in; choose another name`
        : `"${d.name}" is already declared in line ${known.line}; choose another name`);
    }
    const { name, line, doc } = d;
    switch (d.kind) {
      case "const": return { kind: "const", name, line, doc, value: this.expression(d.value) };
      case "table": return this.declareTable(d);
      case "fun": return { kind: "fun", name, line, doc, params: d.params, body: d.body, gives: false, locals: [], calls: new Set() };
      case "var": break;
      default: throw new Error(`unknown declaration ${d.kind}`);
    }
    if (d.elem === null) {
      const start = d.value === null ? null : this.expression(d.value);
      const symbol = { kind: "var", name, line, doc, addr: this.place(d, "ram", WORD), start };
      if (d.id !== null) this.tree.statements[d.id].symbol = symbol;
      return symbol;
    }
    const count = this.expression(d.count);
    if (count < 1) this.fail(line, `${name} would have ${count} elements; an array needs at least one`);
    const { elem, signed } = ELEMENTS[d.elem];
    return { kind: "array", name, line, doc, addr: this.place(d, "ram", elem * count), elem, signed, count };
  }

  declareTable({ name, line, doc, elem: kind, values: list }) {
    const { elem, signed, largest } = ELEMENTS[kind];
    const values = list.map(e => {
      const value = this.expression(e);
      if (largest && (value < 0 || value > largest)) this.fail(e.line, `${value} does not fit into ${kind}, which hold 0 to ${largest}`);
      return value;
    });
    const addr = this.place({ name, line }, "table", elem * values.length);
    return { kind: "table", name, line, doc, addr, elem, signed, count: values.length, values };
  }

  /** Finds room for a variable, an array or a table. Everything starts at a word. */
  place({ name, line }, memory, bytes) {
    const [end, total, what] = memory === "ram"
      ? [RAM_END, VARIABLE_BYTES, "variables and arrays"]
      : [TABLES + TABLE_BYTES, TABLE_BYTES, "tables"];
    const addr = this.free[memory];
    this.free[memory] += Math.ceil(bytes / WORD) * WORD;
    if (this.free[memory] > end) {
      this.fail(line, `there is no room for ${name}: ${what} together can have ${total} bytes, and with ${name} they need ${total + this.free[memory] - end}`);
    }
    return addr;
  }

  // ---- functions

  /** Finds the local variables of a function, and whether it gives a value back. */
  collectLocals(fn) {
    fn.names = new Map();
    fn.loopNames = new Map();
    const newLocal = (name, line, doc, loop) => {
      const symbol = { kind: "local", name, line, doc, loop };
      fn.locals.push(symbol);
      return symbol;
    };
    fn.params = fn.params.map(name => {
      const known = this.globals.get(name);
      if (known) this.fail(fn.line, `the parameter "${name}" has the name of ${known.line ? `${WHAT[known.kind]} (line ${known.line})` : "something built in"}; choose another name`);
      if (fn.names.has(name)) this.fail(fn.line, `there are two parameters called "${name}"`);
      const symbol = newLocal(name, fn.line, "", false);
      fn.names.set(name, symbol);
      return symbol;
    });

    const walk = (body, loops) => {
      for (const s of body) {
        if (s.kind === "assign" && !this.globals.has(s.name)) {
          const loop = loops.find(l => l.name === s.name);
          if (loop) this.fail(s.line, `"${s.name}" is the loop variable of line ${loop.line} and cannot be changed inside the loop; use while if you need that`);
          if (!fn.names.has(s.name)) fn.names.set(s.name, newLocal(s.name, s.line, s.doc, false));
        } else if (s.kind === "return" && s.value) {
          fn.gives = true;
          fn.givesAt ??= s.line;
        } else if (s.kind === "for") {
          const known = this.globals.get(s.name);
          if (known) this.fail(s.line, `"${s.name}" is ${WHAT[known.kind]}; choose another name for the loop variable`);
          const outer = loops.find(l => l.name === s.name);
          if (outer) this.fail(s.line, `"${s.name}" is already the loop variable of line ${outer.line}, which is still running; choose another name`);
          s.symbol = newLocal(s.name, s.line, s.doc, true);
          if (!fn.loopNames.has(s.name)) fn.loopNames.set(s.name, s.symbol);
          walk(s.body, [...loops, s.symbol]);
        } else if (s.kind === "while") {
          walk(s.body, loops);
        } else if (s.kind === "if") {
          for (let part = s; part; part = part.next ?? null) walk(part.body, loops);
        }
      }
    };
    walk(fn.body, []);

    for (const [name, loop] of fn.loopNames) {
      const other = fn.names.get(name);
      if (other) {
        this.fail(Math.max(loop.line, other.line),
          `"${name}" is a loop variable in line ${loop.line} and another variable in line ${other.line}; use two different names`);
      }
    }
  }

  checkFunction(fn) {
    this.fn = fn;
    this.sure = new Set(fn.params);
    this.block(fn.body);
    if (fn.gives && this.sure !== NOWHERE) {
      this.fail(fn.line, `${fn.name} gives a value back in line ${fn.givesAt}, but it can also reach its end without one; add a return with a value there`);
    }
    this.fn = null;
  }

  // ---- statements

  block(body) {
    for (const s of body) this.statement(s);
  }

  statement(s) {
    switch (s.kind) {
      case "assign": {
        s.symbol = this.target(s);
        if (s.op !== "=" && s.symbol.kind === "local") this.mustHaveValue(s.symbol, s.line);
        this.expression(s.value);
        if (s.symbol.kind === "local") {
          this.sure?.add(s.symbol);
          this.seen.add(s.symbol);
        }
        break;
      }
      case "store":
        s.symbol = this.arrayOf(s);
        if (s.symbol.kind === "table") this.fail(s.line, `${s.name} is a table, and tables cannot be changed; make it a var if it has to change`);
        this.index(s.symbol, s.index);
        this.expression(s.value);
        break;
      case "call":
        this.call(s.call, false);
        s.call.constant = null;
        if (s.call.name === "halt") this.sure = NOWHERE;
        break;
      case "if": this.branches(s); break;
      case "while": {
        const always = this.expression(s.cond);
        const before = this.sure;
        const breaks = this.loop(null, always === 0 ? NOWHERE : before, s.body);
        this.sure = meet(always ? NOWHERE : before, breaks);
        break;
      }
      case "for": {
        const from = this.expression(s.from), to = this.expression(s.to);
        // With constants an empty loop can make sense, as in 0..LIVES - 1. With plain numbers it cannot.
        if (s.from.kind === "number" && s.to.kind === "number" && from > to) {
          this.fail(s.line, "a for loop counts up, so this one never runs; to count down use while");
        }
        const before = this.sure;
        const breaks = this.loop(s.symbol, before, s.body);
        this.sure = meet(before, breaks);
        break;
      }
      case "return":
        if (s.value) this.expression(s.value);
        else if (this.fn.gives) this.fail(s.line, `${this.fn.name} gives a value back in line ${this.fn.givesAt}, so this return needs a value too`);
        this.sure = NOWHERE;
        break;
      case "break": case "continue":
        if (this.loops.length === 0) this.fail(s.line, `"${s.kind}" can stand only inside a while or for loop`);
        if (s.kind === "break") this.loops.at(-1).breaks = meet(this.loops.at(-1).breaks, this.sure);
        this.sure = NOWHERE;
        break;
      default: throw new Error(`unknown statement ${s.kind}`);
    }
  }

  branches(first) {
    let after = NOWHERE;
    let part = first;
    while (part) {
      const condition = part.kind === "else" ? 1 : this.expression(part.cond);
      const before = this.sure;
      this.sure = condition === 0 || before === NOWHERE ? NOWHERE : new Set(before);
      this.block(part.body);
      after = meet(after, this.sure);
      this.sure = condition ? NOWHERE : before;            // what is known when the test says no
      part = part.next ?? null;
    }
    this.sure = meet(after, this.sure);
  }

  /** Checks the body of a loop. Returns what is sure at all its breaks together. */
  loop(symbol, sure, body) {
    this.loops.push({ symbol, breaks: NOWHERE });
    this.sure = sure === NOWHERE ? NOWHERE : new Set(sure);
    if (symbol) this.sure?.add(symbol);
    this.block(body);
    return this.loops.pop().breaks;
  }

  // ---- names

  /** The symbol of a name, or null. */
  lookUp(name) {
    return this.globals.get(name)
      ?? this.loops.findLast(l => l.symbol?.name === name)?.symbol
      ?? this.fn?.names.get(name)
      ?? null;
  }

  unknown(name, line, advice) {
    if (this.fn === null && this.declaredAt.has(name)) {
      this.fail(line, `"${name}" is declared only further down, in line ${this.declaredAt.get(name)}; move that line up`);
    }
    if (name.toLowerCase() === "true") this.fail(line, "Pane has no true; write 1");
    if (name.toLowerCase() === "false") this.fail(line, "Pane has no false; write 0");
    const loop = this.fn?.loopNames.get(name);
    if (loop) this.fail(line, `"${name}" exists only inside its loop (line ${loop.line}); keep the value in another variable if you need it later`);
    const owner = this.fn && this.functions.find(fn => fn.names.has(name));
    if (owner) this.fail(line, `"${name}" is a local variable of ${owner.name}; to use it in several functions, declare it at the left margin: var ${name}`);
    const near = closest(name, [...this.globals.keys(), ...(this.fn?.names.keys() ?? []), ...this.loops.flatMap(l => l.symbol?.name ?? [])]);
    this.fail(line, `"${name}" is not known here; ${near ? `did you mean "${near}"?` : advice}`);
  }

  mustHaveValue(symbol, line) {
    if (this.sure === NOWHERE || this.sure.has(symbol)) return;
    this.fail(line, this.seen.has(symbol)
      ? `"${symbol.name}" may not have a value here; give it one before, on every way that leads to this line`
      : `"${symbol.name}" has no value yet; give it one first: ${symbol.name} = 0`);
  }

  /** The variable that an assignment changes. */
  target({ name, line }) {
    const symbol = this.lookUp(name);
    switch (symbol.kind) {
      case "var": case "local": return symbol;
      case "io":
        if (!symbol.writable) this.fail(line, `${name} can only be read`);
        return symbol;
      case "const": return this.fail(line, `${name} is a constant and cannot be changed; declare it with var if it has to change`);
      case "array": return this.fail(line, `${name} is an array; say which element, for example ${name}[0]`);
      case "table": return this.fail(line, `${name} is a table, and tables cannot be changed`);
      default: return this.fail(line, `"${name}" is ${WHAT[symbol.kind]}; choose another name for the variable`);
    }
  }

  /** The array or table in name[...]. */
  arrayOf({ name, line }) {
    const symbol = this.lookUp(name) ?? this.unknown(name, line, `declare it at the left margin, for example: var ${name} bytes[10]`);
    if (symbol.kind === "array" || symbol.kind === "table") return symbol;
    if (symbol.kind === "fun" || symbol.kind === "builtin") this.fail(line, `${name} is a function; call it with ( ), not with [ ]`);
    return this.fail(line, `${name} is a single number and has no elements`);
  }

  // ---- expressions

  /** Checks an expression. Returns its value if that is known now, else null. */
  expression(e) {
    return e.constant = this.valueOf(e);
  }

  valueOf(e) {
    switch (e.kind) {
      case "number": return e.value;
      case "name": return this.nameValue(e);
      case "index":
        if (this.fn === null) this.fail(e.line, "only numbers and constants can stand here, no elements of arrays or tables");
        e.symbol = this.arrayOf(e);
        this.index(e.symbol, e.index);
        return null;
      case "call":
        if (this.fn === null) this.fail(e.line, "only numbers and constants can stand here, no function calls");
        this.call(e, true);
        return null;
      case "unary": {
        const a = this.expression(e.arg);
        if (a === null) return null;
        return e.op === "-" ? -a | 0 : e.op === "~" ? ~a : a === 0 ? 1 : 0;
      }
      case "binary": return this.binaryValue(e);
      default: throw new Error(`unknown expression ${e.kind}`);
    }
  }

  nameValue(e) {
    const symbol = e.symbol = this.lookUp(e.name)
      ?? this.unknown(e.name, e.line, this.fn ? `give it a value first: ${e.name} = 0` : `declare it above: const ${e.name} = 1`);
    if (symbol.kind === "const") return symbol.value;
    if (this.fn === null) this.fail(e.line, `only numbers and constants can stand here, and "${e.name}" is ${WHAT[symbol.kind]}`);
    switch (symbol.kind) {
      case "local": this.mustHaveValue(symbol, e.line); return null;
      case "var": case "io": return null;
      case "fun": case "builtin": return this.fail(e.line, `${e.name} is a function; to call it write ${e.name}(${(symbol.params ?? []).map(p => p.name).join(", ")})`);
      default: return this.fail(e.line, `${e.name} is ${WHAT[symbol.kind]}; say which element, for example ${e.name}[0]`);
    }
  }

  binaryValue(e) {
    const a = this.expression(e.left), b = this.expression(e.right);
    if ((e.op === "/" || e.op === "%") && b === 0) this.fail(e.line, "this divides by 0");
    if ((e.op === "<<" || e.op === ">>" || e.op === ">>>") && b !== null && (b < 0 || b > 31)) {
      this.fail(e.line, `a number has 32 bits, so the distance of a shift must be 0 to 31, not ${b}`);
    }
    return a === null || b === null ? null : compute(e.op, a, b);
  }

  index(symbol, e) {
    const value = this.expression(e);
    if (value !== null && (value < 0 || value >= symbol.count)) {
      this.fail(e.line, `${symbol.name} has ${symbol.count === 1 ? "one element, number 0" : `${symbol.count} elements, numbered 0 to ${symbol.count - 1}`}; there is no ${symbol.name}[${value}]`);
    }
  }

  call(e, needsValue) {
    const symbol = this.lookUp(e.name);
    if (symbol === null) {
      const isCallable = ({ kind, name }) => (kind === "fun" && name !== "main") || kind === "builtin";
      const near = closest(e.name, [...this.globals.values()].filter(isCallable).map(s => s.name));
      this.fail(e.line, `there is no function "${e.name}"; ${near ? `did you mean "${near}"?` : `write one: fun ${e.name}(...):`}`);
    }
    if (symbol.kind !== "fun" && symbol.kind !== "builtin") {
      this.fail(e.line, `${e.name} is ${WHAT[symbol.kind]}, not a function${symbol.kind === "array" || symbol.kind === "table" ? `; its elements are written ${e.name}[0]` : ""}`);
    }
    const params = symbol.params ?? [];
    if (e.args.length !== params.length) {
      const needs = params.length === 0 ? "takes no values" : `needs ${params.length} value${params.length === 1 ? "" : "s"} (${params.map(p => p.name).join(", ")})`;
      this.fail(e.line, `${e.name} ${needs}, but gets ${e.args.length}`);
    }
    if (needsValue && !symbol.gives) this.fail(e.line, `${e.name} gives no value back, so it can only be called on a line of its own`);
    e.symbol = symbol;
    e.args.forEach(arg => this.expression(arg));
    if (symbol.kind === "fun") this.fn.calls.add(symbol);
  }
}

/** The candidate that looks most like a mistyped name, or null. Capitals do not count. */
function closest(name, candidates) {
  const allowed = name.length < 3 ? 0 : name.length < 5 ? 1 : 2;       // wrong letters
  let best = null, bestDistance = allowed + 1;
  for (const candidate of candidates) {
    const distance = editDistance(name.toLowerCase(), candidate.toLowerCase());
    if (distance < bestDistance) [best, bestDistance] = [candidate, distance];
  }
  return best;
}

/** How many mistakes turn a into b: a letter too many, missing or wrong, or two
 *  neighbours in the wrong order. */
function editDistance(a, b) {
  const rows = [Array.from({ length: b.length + 1 }, (_, j) => j)];         // rows[i][j]: for the first i and j letters
  for (let i = 1; i <= a.length; i++) {
    const row = rows[i] = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(rows[i - 1][j] + 1, row[j - 1] + 1, rows[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], rows[i - 2][j - 2] + 1);
    }
  }
  return rows[a.length][b.length];
}

export function check(tree) {
  return new Checker(tree).run();
}
