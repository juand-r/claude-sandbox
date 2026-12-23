// The last step for the code of a function, when it has its registers: room on the
// stack, saved registers, and constants, jumps and branches as the machine wants them.

import { findVariables, stops } from "./registers.mjs";
import { branchReaches, GP, isBranch, loadConstant, RA, SP, T0, ZERO } from "./target.mjs";

const WORD = 4;
const NO_STATEMENT = -1;
const OPPOSITE = { beq: "bne", bne: "beq", blt: "bge", bge: "blt", bltu: "bgeu", bgeu: "bltu" };

/** Completes a function. The first argument is what registers.mjs returns, the options are
 *    line          the line of the function
 *    params        the number of parameters; so many instructions at the start put them in place
 *    stackLimit    checked mode: how close the stack may come to gp, in bytes; else null
 *    isStatement   tells for a jump whether it is a statement of its own, like break
 *  Returns { code, frame }. In the code every instruction has available, the list of local
 *  variables that findVariables made. frame: the bytes that a call takes on the stack. */
export function completeFunction({ code, slots, saved }, { line, params, stackLimit, isStatement }) {
  const returns = code.filter(ins => ins.op === "ret");
  const calls = code.some(ins => ins.op === "call" && ins.link === RA);
  const kept = returns.length === 0 ? [] : [...(calls ? [RA] : []), ...saved];
  const frame = WORD * (kept.length + slots);
  const own = { line, stmt: NO_STATEMENT, role: "frame" };
  const placeOf = i => frame - WORD * (i + 1);                // ra at the top, the slots at the bottom

  const prologue = frame === 0 ? [] : [
    { ...own, op: "addi", rd: SP, rs1: SP, imm: -frame },
    ...(stackLimit === null ? [] : stackTest(own, stackLimit)),
    ...kept.map((r, i) => ({ ...own, op: "sw", rs2: r, rs1: SP, imm: placeOf(i) })),
  ];
  const epilogue = origin => [
    ...kept.map((r, i) => ({ ...origin, role: "frame", op: "lw", rd: r, rs1: SP, imm: placeOf(i) })),
    ...(frame === 0 ? [] : [{ ...origin, role: "frame", op: "addi", rd: SP, rs1: SP, imm: frame }]),
    { ...origin, op: "jalr", rd: ZERO, rs1: RA, imm: 0 },
  ];

  // If registers have to be restored, several returns share one end of the function.
  // It stands at the last of them and belongs to no statement.
  const shared = kept.length > 0 && returns.length > 1;
  const exit = { used: true }, last = returns.at(-1);
  const body = code.flatMap((ins, i) => {
    if (ins.slot !== undefined) return [{ ...ins, imm: WORD * ins.slot }];
    if (ins.op !== "ret") return [ins];
    const origin = { line: ins.line, stmt: ins.stmt, role: ins.role };
    if (!shared) return epilogue(origin);
    const jump = { ...origin, op: "j", label: exit };
    if (ins !== last) return [jump];
    const isFirst = ins.stmt !== NO_STATEMENT && code[i - 1]?.stmt !== ins.stmt;
    return [...(isFirst ? [jump] : []), { op: "label", label: exit }, ...epilogue(own)];      // a statement needs an instruction
  });

  // Arguments that stay in their registers are there from the first instruction on.
  const arrivals = body.slice(0, params);
  const complete = expand([
    ...arrivals.filter(ins => ins.op === "nothing"),
    ...prologue,
    ...arrivals.filter(ins => ins.op !== "nothing"),
    ...body.slice(params),
  ]);
  // This has to be done before jumps get shorter and miss the places marked "nothing".
  const variables = findVariables(complete);
  const located = complete.map((ins, i) => ({ ...ins, available: variables[i] }));
  return { code: reachFar(withoutDeadCode(shortenJumps(located, isStatement))), frame };
}

/** Checked mode, for functions that can call themselves: stops the machine before the
 *  stack grows into the variables. No argument arrives in t0, so it is free here. */
function stackTest(own, limit) {
  const good = { used: true };
  return [
    { ...own, op: "addi", rd: T0, rs1: GP, imm: limit },
    { ...own, op: "bgeu", rs1: SP, rs2: T0, label: good },
    { ...own, op: "ebreak" },
    { op: "label", label: good },
  ];
}

/** Turns li and mv into machine instructions. */
export function expand(code) {
  return code.flatMap(ins => {
    if (ins.op === "mv") return [{ ...ins, op: "addi", imm: 0 }];
    if (ins.op !== "li") return [ins];
    const { sets, ...rest } = ins;
    const parts = loadConstant(ins.rd, ins.imm).map(part => ({ ...rest, ...part }));
    if (sets) parts.at(-1).sets = sets;                       // the variable has its value after the second one
    return parts;
  });
}

/** A jump that leads to another jump goes to the end of the chain at once. Two kinds of
 *  jumps are never left out: one that is a statement of its own, and one directly behind
 *  a test. There all ways into the block of the test meet, even if the block is empty. */
function shortenJumps(code, isStatement) {
  const passedBefore = instructions => {                      // label -> the last instruction seen before it
    const passed = new Map();
    let last;
    for (const ins of instructions) {
      if (ins.op === "label") passed.set(ins.label, last);
      else if (ins.op !== "nothing") last = ins;
    }
    return passed;
  };
  const lastBefore = passedBefore(code), firstBehind = passedBefore([...code].reverse());
  const goesBehindItsTest = ({ role, stmt, label }) => {
    const last = lastBefore.get(label);
    return role === "test" && last?.role === "test" && last.stmt === stmt;
  };
  return code.map(ins => {
    if ((ins.op !== "j" && !isBranch(ins.op)) || goesBehindItsTest(ins)) return ins;
    let label = ins.label;
    const seen = new Set([label]);
    for (;;) {
      const next = firstBehind.get(label);
      if (next?.op !== "j" || isStatement(next) || seen.has(next.label)) return { ...ins, label };
      label = next.label;
      seen.add(label);
    }
  });
}

/** Leaves out what cannot be reached any more, now that jumps are shorter. */
function withoutDeadCode(code) {
  const places = new Map(code.flatMap((ins, i) => ins.op === "label" ? [[ins.label, i]] : []));
  const reached = new Set(), open = [0];
  while (open.length > 0) {
    let i = open.pop();
    while (i < code.length && !reached.has(i)) {
      reached.add(i);
      const ins = code[i];
      if (ins.op === "j" || isBranch(ins.op)) open.push(places.get(ins.label));
      if (stops(ins)) break;
      i++;
    }
  }
  return code.filter((_, i) => reached.has(i));
}

/** Branches reach about 1000 instructions far. One that leads further becomes the
 *  opposite branch around a jump. */
function reachFar(code) {
  for (;;) {
    const places = new Map();
    let at = 0;
    const position = code.map(ins => {
      if (ins.op === "label") places.set(ins.label, at);
      return ins.op === "label" || ins.op === "nothing" ? at : at++;
    });
    const tooFar = code.findIndex((ins, i) => isBranch(ins.op) && !branchReaches(WORD * (places.get(ins.label) - position[i])));
    if (tooFar < 0) return code;
    const { label, ...branch } = code[tooFar], around = { used: true };
    const { line, stmt, role, available } = branch;
    code = [
      ...code.slice(0, tooFar),
      { ...branch, op: OPPOSITE[branch.op], label: around },
      { op: "j", label, line, stmt, role, available },
      { op: "label", label: around },
      ...code.slice(tooFar + 1),
    ];
  }
}
