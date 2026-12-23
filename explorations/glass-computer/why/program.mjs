// What can be known about a compiled program without running it: which instruction
// belongs to what, where the two ways of a branch meet again, what the names mean.
//
//   const program = programOf(image);        image: docs/ARCHITECTURE.md, section 7.1
//
// Instructions are numbered by their place in the program memory, address / 4.

import { decode, RAM_BASE, RAM_BYTES, TABLE_BASE, TABLE_BYTES, KEYS, TIME, TONE } from "../emu/machine.mjs";
import { parse } from "../lang/syntax.mjs";

export const NO_STATEMENT = -1;
const NOWHERE = -1;
const START = "_start";                          // the part of the runtime that runs first
const MAIN = "main";                             // what it calls: the whole program
const SCREEN = "screen";                         // the array that the program paints into
const WORD = 4;
const A0 = 10;                                   // the register of the first argument
const FIXED_REGISTERS = 5;                       // zero, ra, sp, gp, tp never hold a value of the program
const ACCESS = { lb: 1, lbu: 1, sb: 1, lh: 2, lhu: 2, sh: 2, lw: 4, sw: 4 };

const programs = new WeakMap();

export function programOf(image) {
  if (!programs.has(image)) programs.set(image, new Program(image));
  return programs.get(image);
}

class Program {
  constructor({ rom, debug }) {
    this.debug = debug;
    this.lines = debug.source.split(/\r?\n/);
    this.statements = debug.stmts;
    this.stmt = debug.stmt;                      // statement of every instruction, or NO_STATEMENT
    this.role = debug.role;
    this.functions = debug.functions;
    this.code = rom.map(word => {
      const d = decode(word);
      return { ...d, size: ACCESS[d.name] ?? 0, isLoad: d.name in ACCESS && d.format === "I", isStore: d.format === "S", isBranch: d.format === "B" };
    });
    this.count = this.code.length;

    this.fn = new Array(this.count);             // index of the function of every instruction
    debug.functions.forEach((f, k) => this.fn.fill(k, f.start, f.end));
    const isRuntime = f => f.line === 0 && f.name !== START;
    // Multiplying and dividing belong to the statement that needs them.
    this.runtime = this.fn.map(k => isRuntime(debug.functions[k]));
    this.start = debug.functions.find(f => f.name === START);
    // Instructions that only hand values on: saving registers, putting arguments in place.
    this.handsOn = this.code.map((_, i) => !this.runtime[i] && !this.inStart(i) && (this.role[i] === "frame" || this.stmt[i] === NO_STATEMENT));
    // Branches that decide about statements. In checked mode a branch may also guard an index.
    this.decides = this.code.map(({ isBranch }, i) => isBranch && !this.runtime[i] && this.role[i] !== "address");

    this.enters = this.code.map((_, i) => {                 // the function that a call leads to; null in all other instructions
      const f = this.callee(i);
      return f === null || isRuntime(debug.functions[f]) ? null : f;
    });

    this.outside = [];                           // see around() and deciders()
    this.allDeciders = [];
    this.join = new Int32Array(this.count).fill(NOWHERE);   // of a deciding branch: where its two ways meet. NOWHERE: only when the function has ended
    this.controllers = Array.from({ length: this.count }, () => []);      // the branches that decide whether an instruction is reached
    for (const f of debug.functions) if (!isRuntime(f)) this.findControl(f);
    this.ways = this.statements.map(() => []);   // the branches of a statement that lead out of it in both directions
    this.decides.forEach((decides, i) => { if (decides && this.stmt[i] !== NO_STATEMENT && !this.isInner(i)) this.ways[this.stmt[i]].push(i); });

    this.tree = parse(debug.source);             // for the words; its statements have the same numbers
    this.children = this.statements.map(() => []);
    for (const s of this.statements) if (s.parent !== -1) this.children[s.parent].push(s.id);
    this.findRounds();
    this.findSleep();
    this.findNames();
    this.findPainters();
  }

  inStart(i) {
    return i < this.start.end;                   // it stands first in the program memory
  }

  /** The function that a call instruction calls, or null for other instructions. */
  callee(i) {
    const { name, rd, imm } = this.code[i];
    return name === "jal" && rd > 0 ? this.fn[i + imm / WORD] : null;
  }

  // ---- control

  /** For every branch of a function where its ways meet again, and from that for every
   *  instruction the branches that decide whether it is reached. */
  findControl({ start, end }) {
    const { code, decides, join, controllers } = this;
    const next = [];                             // where each instruction can lead to; `end` stands for the end of the function
    for (let i = start; i < end; i++) {
      const { name, rd, imm } = code[i], there = i + imm / WORD;
      if (decides[i]) next[i] = [i + 1, there];
      else if (code[i].isBranch) next[i] = [there];                      // the guard of an index: if it fails, the machine stops
      else if (name === "jal" && rd === 0) next[i] = [there];
      else if (name === "jalr" || name === "ecall") next[i] = [end];
      else next[i] = [i + 1];
    }
    const tops = closeEndlessLoops(next, start, end);
    const after = postdominators(next, start, end);
    for (let i = start; i < end; i++) {
      if (!decides[i]) continue;
      join[i] = after[i] === end ? tops[i] ?? NOWHERE : after[i];
      for (const way of next[i]) for (let j = way; j !== after[i]; j = after[j]) if (!controllers[j].includes(i)) controllers[j].push(i);
    }
  }

  /** Does a branch decide something inside its statement, like the `and` in x = a and b? The
   *  others lead out of the statement in both directions. */
  isInner(branch) {
    const join = this.join[branch];
    return join > branch && this.stmt[join] === this.stmt[branch];
  }

  /** The places in the program to which the test of a statement can lead: its block, and
   *  where it goes on if the block does not run. */
  exits(s) {
    const isOutside = at => this.stmt[at] !== s || this.role[at] === "jump";
    return [...new Set(this.ways[s].flatMap(i => [i + 1, i + this.code[i].imm / WORD].filter(isOutside)))];
  }

  /** The instruction that a place leads to, behind any number of plain jumps. */
  behindJumps(i) {
    while (this.code[i]?.name === "jal" && this.code[i].rd === 0) i += this.code[i].imm / WORD;
    return i;
  }

  /** All branches that can have had a say in whether instruction i is reached: those that
   *  decide it, those of the tests around it, and those that decide whether these are
   *  reached, and so on. */
  deciders(i) {
    if (this.allDeciders[i]) return this.allDeciders[i];
    const all = new Set(this.controllers[i]);
    this.decides.forEach((decides, b) => { if (decides && this.isInBlock(i, b)) all.add(b); });
    for (const b of all) for (const c of this.controllers[b]) all.add(c);          // a Set also visits what is added on the way
    return this.allDeciders[i] = [...all];
  }

  /** Does instruction i belong to the block of an if or while that a branch is part of? Such
   *  a block can only be entered through its test. That of a `for` can also begin without
   *  one, if it is certain that it runs. */
  isInBlock(i, branch) {
    const [s, tested] = [this.stmt[i], this.stmt[branch]];
    return s !== NO_STATEMENT && tested !== NO_STATEMENT && this.statements[tested].kind !== "for" && this.around(s).includes(tested);
  }

  /** Where the rounds of loops begin: at the branches of its test, or at the first
   *  instruction inside if it has none, like while 1. */
  findRounds() {
    this.round = new Int32Array(this.count).fill(NO_STATEMENT);         // the loop that begins a round with this instruction
    this.roundsAround = this.statements.map(() => []);                  // for a statement: these instructions of all loops around it, and its own
    for (const { id, kind } of this.statements) {
      if (kind !== "while" && kind !== "for") continue;
      let begins = [...this.decides.keys()].filter(i => this.decides[i] && this.stmt[i] === id);
      if (begins.length === 0) begins = [this.stmt.findIndex(s => s !== NO_STATEMENT && this.isWithin(s, id))];
      if (begins[0] === -1) continue;                                   // the compiler has dropped the loop
      for (const i of begins) this.round[i] = id;
      for (const s of this.statements) if (this.isWithin(s.id, id)) this.roundsAround[s.id].push(...begins);
    }
  }

  /** Is s the statement `outer`, or inside it? */
  isWithin(s, outer) {
    return s === outer || this.around(s).includes(outer);
  }

  /** Numbers of the if, elif, else, while and for statements around a statement, from the inside out. */
  around(s) {
    if (this.outside[s]) return this.outside[s];
    const list = [];
    for (let p = this.statements[s].parent; p !== -1; p = this.statements[p].parent) list.push(p);
    return this.outside[s] = list;
  }

  /** Which functions can sleep, and which loops do so in every round or so. */
  findSleep() {
    const sleeps = new Set(), callsOf = this.functions.map(() => new Set());
    this.code.forEach(({ name }, i) => {
      if (name === "wfi") sleeps.add(this.fn[i]);
      if (this.enters[i] !== null) callsOf[this.fn[i]].add(this.enters[i]);
    });
    for (let size = -1; size !== sleeps.size;) {
      size = sleeps.size;
      callsOf.forEach((callees, f) => { if ([...callees].some(c => sleeps.has(c))) sleeps.add(f); });
    }
    const sleepingStatements = new Set();
    this.code.forEach(({ name }, i) => { if (name === "wfi" || sleeps.has(this.enters[i])) sleepingStatements.add(this.stmt[i]); });
    this.isClock = this.statements.map(({ id, kind }) => (kind === "while" || kind === "for") && this.anyInside(id, s => sleepingStatements.has(s)));
    // main runs once. Nothing has to be found out about who called it.
    const main = this.functions.findIndex(f => f.name === "main");
    this.runsOnce = this.functions.map((_, f) => f === main && !callsOf.some((callees, g) => callees.has(f) && this.functions[g].name !== START));
  }

  anyInside(statement, test) {
    return this.children[statement].some(s => test(s) || this.anyInside(s, test));
  }

  /** The innermost loop around a statement that sleeps in its rounds, or null. */
  clockAround(s) {
    return this.around(s).find(p => this.isClock[p]) ?? null;
  }

  // ---- names

  findNames() {
    const { globals, tables, constants, locals } = this.debug;
    this.globals = globals;
    this.byName = new Map([...globals, ...tables].map(g => [g.name, g]));
    this.constants = new Map(constants.map(c => [c.name, c]));
    this.atWord = new Array(RAM_BYTES / WORD).fill(null);              // the global variable or array in every word of the RAM
    for (const g of globals) {
      const first = (g.addr - RAM_BASE) / WORD, words = Math.ceil(g.elem * g.count / WORD);
      this.atWord.fill(g, first, first + words);
    }
    this.tables = tables;
    this.localsOf = this.functions.map(() => []);
    for (const l of locals) this.localsOf[this.functions.findIndex(f => f.name === l.fn)].push(l);
  }

  /** Which functions change nothing but the screen, neither they nor those that they call? */
  findPainters() {
    const changes = this.functions.map(() => new Set()), callsOf = this.functions.map(() => new Set());
    this.code.forEach((_, i) => {
      const { kind, name } = this.tree.statements[this.stmt[i]] ?? {};
      if ((kind === "assign" || kind === "store") && this.isShared(name)) changes[this.fn[i]].add(name);
      if (this.enters[i] !== null) callsOf[this.fn[i]].add(this.enters[i]);
    });
    this.paints = changes.map((names, f) => this.functions[f].name !== MAIN && [...names].every(name => name === SCREEN));
    for (let isDone = false; !isDone;) {
      isDone = true;
      callsOf.forEach((callees, f) => {
        if (this.paints[f] && [...callees].some(c => !this.paints[c])) isDone = this.paints[f] = false;
      });
    }
  }

  isTable(name) {
    return this.tables.some(t => t.name === name);
  }

  /** The variable that a statement only copies to another one, or null. */
  copied(s) {
    const { kind, op, value } = this.tree.statements[s];
    return kind === "assign" && op === "=" && value.kind === "name" && !this.constants.has(value.name) ? value.name : null;
  }

  /** Is this the name of something that all functions share, and not of a local variable? */
  isShared(name) {
    return this.byName.has(name) || name === "KEYS" || name === "TIME" || name === "TONE";
  }

  isTableAt(address) {
    return address >= TABLE_BASE && address < TABLE_BASE + TABLE_BYTES;
  }

  /** What lies at a memory address: { name, index, symbol }, or null for the stack. index is
   *  null for a single variable. */
  memoryAt(address) {
    if (address === KEYS) return { name: "KEYS", index: null, symbol: null };
    if (address === TIME) return { name: "TIME", index: null, symbol: null };
    if (address === TONE) return { name: "TONE", index: null, symbol: null };
    const inTable = this.isTableAt(address);
    const symbol = inTable
      ? this.tables.find(t => address >= t.addr && address < t.addr + t.elem * t.count)
      : this.atWord[(address - RAM_BASE) >>> 2];
    if (!symbol || address >= symbol.addr + symbol.elem * symbol.count) return null;
    return { name: symbol.name, index: inTable || symbol.array ? Math.floor((address - symbol.addr) / symbol.elem) : null, symbol };
  }

  /** The local variable that lives in a register when instruction i is about to run, or null. */
  localInRegister(i, register) {
    return this.localsOf[this.fn[i]].find(l => l.reg === register && l.from <= i && i < l.to) ?? null;
  }

  /** The local variable that lives on the stack at sp + offset when instruction i is about to run, or null. */
  localOnStack(i, offset) {
    return this.localsOf[this.fn[i]].find(l => l.stack === offset && l.from <= i && i < l.to) ?? null;
  }

  /** The local variables that have a value when instruction i is about to run. */
  localsAt(i) {
    return this.localsOf[this.fn[i]].filter(l => l.from <= i && i < l.to);
  }

  /** The name of the parameter that arrives in a register, or null. */
  parameter(f, register) {
    return this.functions[f].params[register - A0] ?? null;
  }
}

/** Can a register hold a value of the program? */
export const holdsValues = register => register >= FIXED_REGISTERS;

/** An endless loop never leads to the end of its function. Then the start of its next
 *  round takes the place of the end: that comes whatever the program does in this round.
 *  Returns this start for the instructions of such loops. */
function closeEndlessLoops(next, start, end) {
  const tops = [];
  for (;;) {
    const leads = new Set([end]);                // instructions from which the end can be reached
    for (let size = 0; size !== leads.size;) {
      size = leads.size;
      for (let i = end - 1; i >= start; i--) if (!leads.has(i) && next[i].some(n => leads.has(n))) leads.add(i);
    }
    let last = end - 1;                          // the last instruction of an endless loop jumps back to its start
    while (last >= start && (leads.has(last) || !next[last].some(n => n <= last))) last--;
    if (last < start) return tops;
    const top = Math.min(...next[last]);
    for (let i = top; i < end; i++) {
      if (leads.has(i)) continue;
      next[i] = next[i].map(n => n === top ? end : n);
      tops[i] = top;
    }
  }
}

/** For every instruction the first one that is passed on every way from it to the end.
 *  (Cooper, Harvey and Kennedy, "A Simple, Fast Dominance Algorithm", 2001, applied to the
 *  program with all arrows turned round. tests/why/ compares it with the definition.) */
function postdominators(next, start, end) {
  const before = new Map([[end, []]]);
  for (let i = start; i < end; i++) before.set(i, []);
  for (let i = start; i < end; i++) for (const n of next[i]) before.get(n).push(i);
  const order = [], seen = new Set([end]), open = [[end, 0]];          // depth first from the end; order: children before parents
  while (open.length > 0) {
    const top = open.at(-1), into = before.get(top[0]);
    if (top[1] === into.length) {
      order.push(top[0]);
      open.pop();
    } else {
      const n = into[top[1]++];
      if (!seen.has(n)) {
        seen.add(n);
        open.push([n, 0]);
      }
    }
  }
  const rank = new Map(order.map((i, k) => [i, k]));
  const result = [];
  result[end] = end;
  const meet = (a, b) => {
    while (a !== b) {
      while (rank.get(a) < rank.get(b)) a = result[a];
      while (rank.get(b) < rank.get(a)) b = result[b];
    }
    return a;
  };
  for (let changed = true; changed;) {
    changed = false;
    for (let k = order.length - 2; k >= 0; k--) {
      const i = order[k], known = next[i].filter(n => result[n] !== undefined);
      const found = known.reduce(meet);
      if (result[i] !== found) {
        result[i] = found;
        changed = true;
      }
    }
  }
  return result;
}
