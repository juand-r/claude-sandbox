// Runs a Pane program twice, compiled on engine E and in the interpreter, and compares.
//
// Always compared: how the run ends and all of the memory, that is every global variable,
// every array, the screen, and TONE.
//
// With trace: true also the way there, and whether the debug information tells the truth.
// The why engine relies on these promises (lang/README.md):
//   - both runs begin the same statements in the same order
//   - each time every local variable has its value at the place that locals names
//   - a statement gets values only from variables, arguments and calls, never from
//     something that another statement left in a register or on the stack
//   - a store writes the variable or array that is the target of its statement
//   - the instructions of a test stand together, its block begins directly behind them, and
//     its branches lead to that place or to one other, where the program goes on if it is false
//   - a call leaves the kept registers and the stack as they were
//   - the stack never needs more than memory.stack says

import { Machine, RAM_BASE } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { interpret } from "./interp.mjs";

const RAM_END = 0x21800, TIME = 0x40004, TONE = 0x40008;
const MAX_CYCLES = 20_000_000;
const NO_STATEMENT = -1;
const [SP, GP, TP, T0, S0, S1, A0, A1] = [2, 3, 4, 5, 8, 9, 10, 11];

/** A machine with the program, just out of reset. keys: the keys that are down. */
export function boot(image, keys = 0) {
  const machine = new Machine(image);
  machine.setKeys(keys);
  machine.setReset(true);
  machine.run(2);
  machine.setReset(false);
  return machine;
}

/** Runs the machine until it stops, or until the program wants to sleep once more than
 *  ticks. The keys change while it sleeps. before(k) is called before instruction k is
 *  carried out, after() after it. If one of them returns a text, that ends the run and
 *  is the result; else the result is null. */
function drive(machine, image, { keys, ticks, maxCycles }, before, after = () => null) {
  let sleeps = 0;
  while (!machine.halted && machine.cycle < maxCycles) {
    const k = machine.pc >> 2;
    const broken = before(k);
    if (broken) return broken;
    if (image.asm[k] === "wfi") {
      if (sleeps === ticks) break;
      machine.setKeys(keys(++sleeps));                       // the program sees them when it wakes up
      do machine.step(); while (machine.pc >> 2 === k);
    } else {
      machine.step();
    }
    const late = after();
    if (late) return late;
  }
  return null;
}

/** All values that the program reads from TIME, in this order. The interpreter has no
 *  clock, so it gets them from here. It gives up after maxSteps statements. */
function readClock(image, options, maxSteps) {
  const values = [], decoded = image.rom.map(decode), first = firstInstructions(image), machine = boot(image, options.keys(0));
  let steps = 0;
  drive(machine, image, options, k => {
    const { isLoad, base, offset } = decoded[k];
    if (isLoad && machine.regs[base] + offset === TIME) values.push(machine.time | 0);
    if (first.has(k)) steps++;
    return steps > maxSteps ? "that is enough" : null;
  });
  return values;
}

/** The elements of a global variable or array, read from the RAM. */
export function readGlobal(machine, { addr, elem, count }) {
  const memory = { 1: machine.ram8, 2: machine.ram16, 4: machine.ramS32 }[elem];
  const start = (addr - RAM_BASE) / elem;
  return Array.from(memory.subarray(start, start + count));
}

/** For every statement the index of the first instruction it runs, as a map from index
 *  to statement. Statements without a test or an action of their own have none: else,
 *  and what has a constant condition or can never be reached. */
export function firstInstructions(image) {
  const { stmt, role, stmts } = image.debug;
  const first = new Map();
  for (const { id, kind } of stmts) {
    if (kind === "else" || kind === "init") continue;
    let k = stmt.indexOf(id);
    if (k < 0) continue;
    const jumps = role[k] === "jump" && image.asm[k].startsWith("j ");
    if (jumps && kind === "while") continue;                 // while 1: only the jump back
    if (jumps && kind === "elif") {                          // the way around it, for the block above
      k++;
      if (stmt[k] !== id) continue;
    }
    first.set(k, id);
  }
  return first;
}

/** What an instruction does with registers and memory. */
function decode(word) {
  const opcode = word & 0x7F, rd = word >>> 7 & 31, rs1 = word >>> 15 & 31, rs2 = word >>> 20 & 31;
  const isStore = opcode === 0x23, isLoad = opcode === 0x03, isBranch = opcode === 0x63;
  const readsFirst = [0x13, 0x33, 0x03, 0x23, 0x63, 0x67].includes(opcode), readsSecond = opcode === 0x33 || isStore || isBranch;
  return {
    reads: [...(readsFirst ? [rs1] : []), ...(readsSecond ? [rs2] : [])],
    writes: isStore || isBranch || opcode === 0x73 ? 0 : rd,
    base: rs1, isStore, isLoad,
    offset: isStore ? (word >> 25) * 32 + rd : word >> 20,
    isCall: opcode === 0x6F && rd !== 0, isReturn: opcode === 0x67,
  };
}

/** Checks the promise about tests for all if, elif and while. Returns what is wrong, or null. */
export function lookAtTests({ asm, debug: { stmt, role, stmts } }) {
  // An elif or else has the if before it as parent, but does not stand in its block.
  const goesOn = id => stmts[id].kind === "elif" || stmts[id].kind === "else";
  const isInBlock = (id, owner) => id >= 0 && ((stmts[id].parent === owner && !goesOn(id)) || isInBlock(stmts[id].parent, owner));
  for (const { id, kind, line } of stmts) {
    if (!["if", "elif", "while"].includes(kind)) continue;
    const test = stmt.flatMap((s, k) => s === id && role[k] !== "jump" ? [k] : []);        // not the jump back, nor the way around an elif
    if (test.length === 0) continue;
    const start = test[0], behind = test.at(-1) + 1;
    if (behind - start !== test.length) return `the test in line ${line} is in several pieces`;
    const hasBlock = stmt.some(s => isInBlock(s, id));
    if (hasBlock && !isInBlock(stmt[behind], id)) return `the block of line ${line} does not begin behind its test`;
    const targets = test.flatMap(k => /^(b\w+|j) /.test(asm[k]) ? [Number(asm[k].split(" ").at(-1)) / 4] : []);
    const ways = new Set(targets.filter(k => k < start || k > behind));
    if (ways.size > 1) return `the test in line ${line} leads to ${ways.size} places besides the one directly behind it`;
  }
  return null;
}

const hex = v => "0x" + v.toString(16);

/** Follows a machine and checks the promises above. */
class Auditor {
  constructor(image) {
    this.image = image;
    this.decoded = image.rom.map(decode);
    this.localsAt = Array.from(image.rom, () => []);
    for (const local of image.debug.locals) for (let k = local.from; k < local.to; k++) this.localsAt[k].push(local);
    this.leftBy = new Array(16).fill("the power-up");        // which statement wrote a register last
    this.slots = new Map();                                  // address on the stack -> statement that wrote it last
    this.calls = [];                                         // open calls, innermost last
    this.lowest = RAM_END;                                   // of the stack
  }

  /** Before the machine carries out instruction k. Returns what is wrong, or null. */
  look(machine, k) {
    const { image, leftBy, slots } = this, { debug } = image;
    const { reads, writes, base, isStore, isLoad, offset, isCall, isReturn } = this.decoded[k];
    const stmt = debug.stmt[k], { regs } = machine;
    const where = () => `${image.asm[k]} at ${hex(4 * k)}, line ${debug.line[k]}`;
    const address = base === SP ? regs[SP] + offset : null;

    if (stmt !== NO_STATEMENT) {
      const isNamed = place => this.localsAt[k].some(place);
      for (const r of reads) {
        if (r >= T0 && leftBy[r] !== stmt && !isNamed(l => l.reg === r)) return `${where()} reads x${r}, which ${leftBy[r]} left there`;
      }
      if (isLoad && address !== null && debug.role[k] !== "frame" && slots.get(address) !== stmt && !isNamed(l => l.stack === offset)) {
        return `${where()} reads the stack at ${hex(address)}, where ${slots.get(address)} left something`;
      }
      if (isStore && address === null) {
        const to = regs[base] + offset;
        const written = to === TONE ? "TONE" : debug.globals.find(g => to >= g.addr && to < g.addr + g.elem * g.count)?.name;
        const { target } = debug.stmts[stmt];
        if (written !== target) return `${where()} writes ${written}, but the target of its statement is ${target}`;
      }
    }

    if (isStore && address !== null) slots.set(address, stmt);
    if (writes) {
      leftBy[writes] = stmt;
      if (this.calls.length > 0) this.calls.at(-1).changed.add(writes);
      if ((writes === GP || writes === TP) && this.calls.length > 0) return `${where()} changes gp or tp`;
    }
    if (isCall) {
      this.calls.push({ stmt, changed: new Set(), leftBy: [...leftBy], kept: [SP, S0, S1].map(r => regs[r]), isDivision: image.asm[k].endsWith("_divide") });
    } else if (isReturn) {
      const { stmt: caller, changed, leftBy: before, kept, isDivision } = this.calls.pop();
      for (const r of changed) {
        const isResult = r === A0 || (r === A1 && isDivision);
        leftBy[r] = isResult ? caller : r === S0 || r === S1 ? before[r] : "a function that was called";
        this.calls.at(-1)?.changed.add(r);
      }
      const isMain = this.calls.length === 0;                // after main nobody needs s0 and s1
      if (regs[SP] !== kept[0] || (!isMain && (regs[S0] !== kept[1] || regs[S1] !== kept[2]))) return `${where()}: sp, s0 or s1 is not as it was before the call`;
    }
    return null;
  }

  /** After the instruction: how far down is the stack? */
  lookAtStack(machine) {
    if (this.calls.length === 0) return null;
    this.lowest = Math.min(this.lowest, machine.regs[SP]);
    const { variables, stack } = this.image.debug.memory;
    const used = RAM_END - this.lowest;
    if (stack !== null && used > stack) return `the stack has ${used} bytes, but memory.stack promises ${stack}`;
    if (used + variables > RAM_END - 0x21200) return `the stack has grown into the variables`;
    return null;
  }
}

/** Runs source both ways. Options:
 *    checked    compile with tests of every index
 *    trace      compare also the way, see above
 *    keys       the keys that are down, as a function of the number of sleeps so far
 *    ticks      for programs without an end: compare when they want to sleep once more
 *               than this
 *    maxSteps   the interpreter gives up after so many statements
 *    maxCycles  a machine that still runs after so many clock cycles counts as a difference
 *  Returns { difference, why, steps, cycles, image, machine }. difference is null if all
 *  is equal, else a text; why says how the interpreter ended. If that was "steps" or
 *  "depth", or "index" in a program without tests, there is nothing to compare, and cycles
 *  is 0. If the machine has run out of stack, but not the interpreter, why is "stack". */
export function compareRuns(source, { checked = false, trace = false, keys = () => 0, ticks = Infinity, maxSteps = 100_000, maxCycles = MAX_CYCLES } = {}) {
  const image = compile(source, { name: "test", checked });
  const { debug } = image;
  const first = firstInstructions(image);
  const known = new Set(first.values());
  const events = [];
  const onStatement = trace ? (s, locals) => { if (known.has(s.id)) events.push({ id: s.id, locals: new Map(locals) }); } : undefined;
  const clock = /\bTIME\b/.test(source) ? readClock(image, { keys, ticks, maxCycles }, maxSteps) : [];
  let reads = 0;
  const time = () => clock[reads++] ?? 0;                    // if there are too few, that is reported below
  const expected = interpret(source, { maxSteps, ticks, keys, time, onStatement });
  const result = { why: expected.why, steps: expected.steps, cycles: 0, image, machine: null, difference: null };
  if (["steps", "depth"].includes(expected.why) || (expected.why === "index" && !checked)) return result;

  const machine = result.machine = boot(image, keys(0));
  const fail = text => ({ ...result, difference: text });
  const statement = id => `statement ${id} (line ${debug.stmts[id].line}: ${debug.stmts[id].text})`;

  if (trace) {
    const broken = lookAtTests(image);
    if (broken) return fail(broken);
  }
  const auditor = trace ? new Auditor(image) : null;
  let done = 0;
  const compareStatement = k => {
    const id = first.get(k), event = events[done++];
    if (event?.id !== id) return `step ${done}: the machine begins ${statement(id)}, the interpreter ${event ? statement(event.id) : "has ended"}`;
    for (const { name, reg, stack } of auditor.localsAt[k]) {
      const value = reg !== null ? machine.regs[reg] : machine.ramS32[machine.regs[SP] + stack - RAM_BASE >> 2];
      if (event.locals.get(name) !== value) {
        return `step ${done}, before ${statement(id)}: ${name} should be ${event.locals.get(name)}, but ${reg !== null ? `register x${reg}` : `the stack at sp + ${stack}`} has ${value}`;
      }
    }
    return null;
  };
  if (!trace && !image.asm.includes("wfi")) {
    machine.run(maxCycles);                                  // much faster than one by one
  } else {
    const broken = drive(machine, image, { keys, ticks, maxCycles },
      k => (trace && first.has(k) ? compareStatement(k) : null) ?? auditor?.look(machine, k), () => auditor?.lookAtStack(machine));
    if (broken) return fail(broken);
  }
  result.cycles = machine.cycle;

  const at = machine.pc >> 2;
  if (machine.fault) return fail(`fault at ${image.asm[at]}, line ${debug.line[at]}`);
  if (!machine.halted && machine.cycle >= maxCycles) return fail(`the machine is still running after ${maxCycles} cycles`);
  if (checked && image.asm[at] === "ebreak" && debug.role[at] === "frame") return { ...result, why: "stack" };
  if (trace && done !== events.length) return fail(`the machine stops after ${done} statements, the interpreter after ${events.length}`);
  if (reads !== clock.length) return fail(`the machine reads TIME ${clock.length} times, the interpreter ${reads} times`);
  const stoppedBy = { index: "ebreak", ticks: "wfi" }[expected.why] ?? "ecall";
  if (image.asm[at] !== stoppedBy) return fail(`the machine stops at ${image.asm[at]} in line ${debug.line[at]}, but the interpreter ends with "${expected.why}" in line ${expected.line}`);
  if (debug.line[at] !== expected.line) return fail(`the machine stops in line ${debug.line[at]}, the interpreter in line ${expected.line}`);

  for (const global of debug.globals) {
    const is = readGlobal(machine, global);
    const shouldBe = global.array ? expected.arrays.get(global.name) : [expected.variables.get(global.name)];
    const i = shouldBe.findIndex((value, k) => value !== is[k]);
    if (i >= 0 || is.length !== shouldBe.length) return fail(`${global.name}${global.array ? `[${i}]` : ""} should be ${shouldBe[i]}, but the machine has ${is[i]}`);
  }
  if (machine.toneP !== expected.tone) return fail(`TONE should be ${expected.tone}, but is ${machine.toneP}`);
  return result;
}
