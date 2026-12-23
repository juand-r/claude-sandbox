// The Pane compiler. docs/LANGUAGE.md describes the language.
//
//   compile(source, { name, checked }) -> image     docs/ARCHITECTURE.md, section 7.1
//
// source is the text of the program. With checked: true the program tests every array
// index and the stack while it runs, and stops at an ebreak if something is wrong. If
// the program has a mistake, compile throws a PaneError with
//   line      where the mistake is, from 1
//   message   what is wrong and what to do, one line, starting with "line 3: "
//   text      the message without the line
//
// The way from text to image:
//   syntax.mjs      text -> tree
//   check.mjs       meaning of the names, addresses, error messages
//   generate.mjs    tree -> instructions with as many registers as they like
//   registers.mjs   finds real registers and stack slots
//   frames.mjs      room on the stack, shorter jumps, branches that go far
//   this file       puts the parts together: addresses, words, debug information
// Plain modules without dependencies, for node and for browsers.

import { check } from "./check.mjs";
import { completeFunction, expand } from "./frames.mjs";
import { generate } from "./generate.mjs";
import { allocate, CLOBBERED_BY_ANY_CALL } from "./registers.mjs";
import { RUNTIME } from "./runtime.mjs";
import { PaneError, parse } from "./syntax.mjs";
import {
  A0, encode, GP, isBranch, PROGRAM_WORDS, RA, SCREEN, SP, TABLES, text, TP, VARIABLE_BYTES, VARIABLES, ZERO,
} from "./target.mjs";

export { PaneError };

const WORD = 4;
const NO_STATEMENT = -1;

export function compile(source, { name = "program", checked = false } = {}) {
  const program = check(parse(source));
  const last = program.variables.at(-1);
  const variableBytes = last ? last.addr + sizeOf(last) - VARIABLES : 0;

  for (const group of callGroups(program.functions)) compileGroup(group, program, { checked, variableBytes });
  const main = program.functions.find(fn => fn.name === "main");
  const stackBytes = stackNeeded(main);
  if (stackBytes !== null && variableBytes + stackBytes > VARIABLE_BYTES) {
    const advice = variableBytes > stackBytes ? "make an array smaller" : "use fewer local variables";
    throw new PaneError(main.line, `the variables take ${variableBytes} bytes and the deepest chain of calls needs ${stackBytes} more, but there are only ${VARIABLE_BYTES}; ${advice}`);
  }

  const called = new Set(program.functions.flatMap(fn => fn.code).flatMap(ins => ins.op === "call" ? [ins.name] : []));
  const parts = [
    startUp(program),
    ...program.functions.map(fn => ({ name: fn.name, line: fn.line, doc: fn.doc, params: fn.params.map(p => p.name), code: fn.code })),
    ...Object.entries(RUNTIME).filter(([part]) => called.has(part))
      .map(([part, { params, doc, code }]) => ({ name: part, line: 0, doc, params, code: expand(code) })),
  ];
  const { rom, asm } = link(parts);
  const debug = { source, ...debugInfo(program, parts), memory: { variables: variableBytes, stack: stackBytes } };
  return { name, rom, tables: tableWords(program.tables), asm, debug };
}

const sizeOf = ({ kind, elem, count }) => kind === "array" || kind === "table" ? Math.ceil(elem * count / WORD) * WORD : WORD;

// ------------------------------------------------------ functions

/** Groups of functions that call each other in a circle, most groups being a single
 *  function. A group comes after all groups that it calls. (Tarjan's algorithm.) */
function callGroups(functions) {
  const groups = [], open = [], number = new Map(), lowest = new Map();
  const visit = fn => {
    number.set(fn, number.size);
    lowest.set(fn, number.get(fn));
    open.push(fn);
    for (const callee of fn.calls) {
      if (!number.has(callee)) visit(callee);
      if (open.includes(callee)) lowest.set(fn, Math.min(lowest.get(fn), lowest.get(callee)));
    }
    if (lowest.get(fn) === number.get(fn)) groups.push(open.splice(open.indexOf(fn)));
  };
  for (const fn of functions) if (!number.has(fn)) visit(fn);
  return groups;
}

/** Compiles functions that call each other. Sets for each of them
 *    code       its instructions, complete except for the addresses of jumps and calls
 *    frame      the bytes that a call takes on the stack
 *    changed    the registers that a call may change
 *    circular   it can call itself, directly or not */
function compileGroup(group, { statements }, { checked, variableBytes }) {
  const circular = group.length > 1 || group[0].calls.has(group[0]);
  const clobbersOf = callee => group.includes(callee) ? CLOBBERED_BY_ANY_CALL : callee.changed;
  for (const fn of group) {
    const { code, symbols } = generate(fn, { checked, clobbersOf });
    // Nobody needs the kept registers after main, or after a function that never returns.
    const keeps = code.some(ins => ins.op === "ret") && (fn.name !== "main" || circular);
    const allocated = allocate(code, symbols, { keeps });
    fn.circular = circular;
    fn.changed = CLOBBERED_BY_ANY_CALL.filter(r => circular || allocated.changed.has(r) || (r === A0 && fn.gives));
    Object.assign(fn, completeFunction(allocated, {
      line: fn.line,
      params: fn.params.length,
      stackLimit: checked && circular ? variableBytes : null,
      isStatement: ins => ins.stmt !== NO_STATEMENT && ["break", "continue", "return"].includes(statements[ins.stmt].kind),
    }));
  }
}

/** The most bytes of stack that a call of fn can take, or null if nobody can know
 *  because functions call themselves. */
function stackNeeded(fn, known = new Map()) {
  if (fn.circular) return null;
  if (!known.has(fn)) {
    const callees = [...fn.calls].map(callee => stackNeeded(callee, known));
    known.set(fn, callees.includes(null) ? null : fn.frame + Math.max(0, ...callees));
  }
  return known.get(fn);
}

/** _start, where the machine begins: sets the registers with fixed jobs, clears the
 *  memory, gives variables their start values, calls main. */
function startUp({ variables, statements }) {
  const ins = (role, op, fields) => ({ op, ...fields, role, line: 0, stmt: NO_STATEMENT });
  const again = { used: true };
  const code = [
    ins("frame", "li", { rd: GP, imm: VARIABLES }),
    ins("frame", "addi", { rd: SP, rs1: GP, imm: VARIABLE_BYTES }),        // the stack grows down from the end of the memory
    ins("frame", "li", { rd: TP, imm: SCREEN }),
    ins("loop", "mv", { rd: A0, rs1: TP }),                                // from the first word of the screen
    { op: "label", label: again },
    ins("value", "sw", { rs2: ZERO, rs1: A0, imm: 0 }),
    ins("loop", "addi", { rd: A0, rs1: A0, imm: WORD }),
    ins("loop", "bne", { rs1: A0, rs2: SP, label: again }),                // to the end of the memory
    ...variables.filter(v => v.kind === "var" && v.start !== null).flatMap(v => {
      const { id: stmt, line } = statements.find(s => s.symbol === v && s.kind === "init");
      const store = { op: "sw", rs2: v.start === 0 ? ZERO : A0, rs1: GP, imm: v.addr - VARIABLES, role: "value", line, stmt };
      return v.start === 0 ? [store] : [{ op: "li", rd: A0, imm: v.start, role: "value", line, stmt }, store];
    }),
    ins("call", "call", { name: "main", link: RA }),
    ins("jump", "ecall", {}),
  ];
  const doc = "runs first: points gp at the variables, sp at the end of the memory and tp at the screen, sets all memory to 0, calls main";
  return { name: "_start", line: 0, doc, params: [], code: expand(code) };
}

// ---------------------------------------------------------- image

const isInstruction = ins => ins.op !== "label" && ins.op !== "nothing";

/** Gives every part its place in the program memory (start and end, end exclusive) and
 *  turns the instructions into words and texts. */
function link(parts) {
  let size = 0;
  for (const part of parts) {
    part.start = size;
    size += part.code.filter(isInstruction).length;
    part.end = size;
    if (size > PROGRAM_WORDS) {
      throw new PaneError(Math.max(part.line, 1), `the program is too long: up to ${part.name} it has ${size} instructions, and the program memory holds ${PROGRAM_WORDS}`);
    }
  }
  const startOf = new Map(parts.map(part => [part.name, part.start]));
  const rom = [], asm = [];
  for (const { start, code } of parts) {
    const labels = new Map();
    let at = start;
    for (const ins of code) {
      if (ins.op === "label") labels.set(ins.label, at);
      else if (isInstruction(ins)) at++;
    }
    for (const ins of code.filter(isInstruction)) {
      const here = rom.length;
      const distanceTo = there => WORD * (there - here);
      if (ins.op === "call") {
        const jal = { op: "jal", rd: ins.link, imm: distanceTo(startOf.get(ins.name)) };
        rom.push(encode(jal));
        asm.push(text(jal, ins.name));
      } else if (ins.op === "j" || isBranch(ins.op)) {
        const there = labels.get(ins.label), imm = distanceTo(there);
        const jump = ins.op === "j" ? { op: "jal", rd: ZERO, imm } : { ...ins, imm };
        rom.push(encode(jump));
        asm.push(text(jump, WORD * there));
      } else {
        rom.push(encode(ins));
        asm.push(text(ins));
      }
    }
  }
  return { rom, asm };
}

/** The tables as words, lowest byte first. */
function tableWords(tables) {
  const last = tables.at(-1);
  const bytes = new Uint8Array(last ? last.addr + sizeOf(last) - TABLES : 0);
  for (const { addr, elem, values } of tables) {
    values.forEach((value, i) => {
      for (let b = 0; b < elem; b++) bytes[addr - TABLES + i * elem + b] = value >> 8 * b;
    });
  }
  const words = [];
  for (let i = 0; i < bytes.length; i += WORD) words.push((bytes[i] | bytes[i + 1] << 8 | bytes[i + 2] << 16 | bytes[i + 3] << 24) >>> 0);
  return words;
}

// ---------------------------------------------- debug information

function debugInfo({ constants, variables, tables, functions, statements }, parts) {
  const all = parts.flatMap(part => part.code.filter(isInstruction));
  const memory = ({ kind, name, addr, elem = WORD, signed = true, count = 1, line, doc }) => ({ name, addr, elem, signed, count, array: kind !== "var", line, doc });
  const screen = { kind: "array", name: "screen", addr: SCREEN, elem: 2, signed: false, count: (VARIABLES - SCREEN) / 2, line: 0, doc: "the picture, 8 pixels in every element" };
  const targetOf = s => ["assign", "store", "for", "init"].includes(s.kind) ? s.name : null;
  return {
    line: all.map(ins => ins.line),
    stmt: all.map(ins => ins.stmt),
    role: all.map(ins => ins.role),
    functions: parts.map(({ name, start, end, line, params, doc }) => ({ name, start, end, line, params, doc })),
    globals: [screen, ...variables].map(memory),
    tables: tables.map(memory).map(({ name, addr, elem, signed, count, line, doc }) => ({ name, addr, elem, signed, count, line, doc })),
    constants: constants.map(({ name, value, line, doc }) => ({ name, value, line, doc })),
    locals: functions.flatMap(fn => localRanges(fn, parts.find(part => part.name === fn.name).start)),
    stmts: statements.map(s => ({ id: s.id, fn: s.fn, kind: s.kind, line: s.line, text: s.text, doc: s.doc, target: targetOf(s), parent: s.parent })),
  };
}

/** For every local variable of a function the ranges of instructions where it can be
 *  found in a register or on the stack. start: index of the first instruction. */
function localRanges(fn, start) {
  const entries = [], open = new Map();                       // variable -> its latest entry
  fn.code.filter(isInstruction).forEach((ins, i) => {
    const at = start + i;
    for (const { symbol, reg = null, slot } of ins.available) {
      const entry = open.get(symbol);
      if (entry?.to === at) {
        entry.to++;
      } else {
        const { name, line, doc } = symbol;
        open.set(symbol, { fn: fn.name, name, line, doc, reg, stack: slot === undefined ? null : WORD * slot, from: at, to: at + 1 });
        entries.push(open.get(symbol));
      }
    }
  });
  return entries;
}
