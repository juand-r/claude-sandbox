// Runs a Pane program twice, compiled on engine E and in the interpreter, and compares.
//
// Always compared: how the run ends and all of the memory, that is every global variable,
// every array, the screen, and TONE.
//
// With trace: true also the way there, and whether the debug information tells the truth.
// The why engine relies on these promises (docs/LANGUAGE.md, section 9):
//   - both runs begin the same statements in the same order
//   - each time every local variable has its value at the place that locals names
//   - a statement gets values only from variables, arguments and calls, never from
//     something that another statement left in a register or on the stack
//   - a store writes the variable or array that is the target of its statement
//   - a call leaves the kept registers and the stack as they were
//   - the stack never needs more than memory.stack says

import { Machine, RAM_BASE } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { interpret } from "./interp.mjs";

const RAM_END = 0x21800, TONE = 0x40008;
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
      if ([SP, S0, S1].some((r, i) => regs[r] !== kept[i])) return `${where()}: sp, s0 or s1 is not as it was before the call`;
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

/** Runs source both ways. Options: checked (compile with tests), trace, keys (the keys
 *  that are down all the time), maxSteps (of the interpreter).
 *  Returns { difference, why, steps, cycles, image }. difference is null if all is equal,
 *  else a text; why says how the interpreter ended. If that was "steps", or "index" in a
 *  program without tests, there is nothing to compare, and cycles is 0. */
export function compareRuns(source, { checked = false, trace = false, keys = 0, maxSteps = 100_000 } = {}) {
  const image = compile(source, { name: "test", checked });
  const { debug } = image;
  const first = firstInstructions(image);
  const known = new Set(first.values());
  const events = [];
  const onStatement = trace ? (s, locals) => { if (known.has(s.id)) events.push({ id: s.id, locals: new Map(locals) }); } : undefined;
  const expected = interpret(source, { maxSteps, onStatement, keys: () => keys });
  const result = { why: expected.why, steps: expected.steps, cycles: 0, image, difference: null };
  if (expected.why === "steps" || (expected.why === "index" && !checked)) return result;

  const machine = boot(image, keys);
  const fail = text => ({ ...result, difference: text });
  const statement = id => `statement ${id} (line ${debug.stmts[id].line}: ${debug.stmts[id].text})`;

  if (trace) {
    const auditor = new Auditor(image);
    let done = 0;
    while (!machine.halted && machine.cycle < MAX_CYCLES) {
      const k = machine.pc >> 2;
      if (first.has(k)) {
        const id = first.get(k), event = events[done++];
        if (event?.id !== id) return fail(`step ${done}: the machine begins ${statement(id)}, the interpreter ${event ? statement(event.id) : "has ended"}`);
        for (const { name, reg, stack } of auditor.localsAt[k]) {
          const value = reg !== null ? machine.regs[reg] : machine.ramS32[machine.regs[SP] + stack - RAM_BASE >> 2];
          if (event.locals.get(name) !== value) {
            return fail(`step ${done}, before ${statement(id)}: ${name} should be ${event.locals.get(name)}, but ${reg !== null ? `register x${reg}` : `the stack at sp + ${stack}`} has ${value}`);
          }
        }
      }
      const broken = auditor.look(machine, k);
      if (broken) return fail(broken);
      do machine.step(); while (image.asm[k] === "wfi" && machine.pc >> 2 === k);            // asleep
      const deep = auditor.lookAtStack(machine);
      if (deep) return fail(deep);
    }
    if (machine.halted && !machine.fault && done !== events.length) return fail(`the machine stops after ${done} statements, the interpreter after ${events.length}`);
  } else {
    machine.run(MAX_CYCLES);
  }
  result.cycles = machine.cycle;

  const at = machine.pc >> 2;
  if (!machine.halted) return fail(`the machine is still running after ${MAX_CYCLES} cycles`);
  if (machine.fault) return fail(`fault at ${image.asm[at]}, line ${debug.line[at]}`);
  const stoppedBy = expected.why === "index" ? "ebreak" : "ecall";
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
