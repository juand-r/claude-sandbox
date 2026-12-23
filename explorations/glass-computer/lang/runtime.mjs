// Code that is in a program without being written in Pane: multiplying and
// dividing. The machine has no instructions for that.
//
// Both routines take their values in a0 and a1 and return through t0, not ra.
// So a function that uses nothing else than these need not save ra.

import { A0, A1, A2, A3, A4, A5, isBranch, T0, ZERO } from "./target.mjs";

/** Turns a list of lines into instructions as in generate.mjs. A string is a label. */
export function routine(lines) {
  const labels = {};
  const label = name => labels[name] ??= { used: true };
  return lines.map(line => {
    if (typeof line === "string") return { op: "label", label: label(line) };
    const [op, x, y, z] = line;
    const place = { line: 0, stmt: -1, depth: 0 };
    if (isBranch(op)) return { ...place, role: "test", op, rs1: x, rs2: y, label: label(z) };
    if (op === "j") return { ...place, role: "jump", op, label: label(x) };
    if (op === "jr") return { ...place, role: "jump", op: "jalr", rd: ZERO, rs1: x, imm: 0 };
    if (op === "li") return { ...place, role: "value", op, rd: x, imm: y };
    if (op === "mv") return { ...place, role: "value", op, rd: x, rs1: y };
    if (op.endsWith("i")) return { ...place, role: "value", op, rd: x, rs1: y, imm: z };
    return { ...place, role: "value", op, rd: x, rs1: y, rs2: z };
  });
}

// a0 = a0 * a1. The way it is done on paper, with binary digits: for every 1 in the
// second number add the first one, shifted to that place.
const multiply = [
  ["mv", A2, A0],                    // a2: the first number, doubled in every round
  ["li", A0, 0],                     // a0: the sum so far
  "round",
  ["andi", A3, A1, 1],               // the lowest digit of the second number
  ["beq", A3, ZERO, "zero"],
  ["add", A0, A0, A2],
  "zero",
  ["slli", A2, A2, 1],
  ["srli", A1, A1, 1],               // on to the next digit
  ["bne", A1, ZERO, "round"],        // until only zeros are left
  ["jr", T0],
];

// a0 = a0 / a1 and a1 = a0 % a1. Long division with binary digits. It works with the
// numbers without their signs; -2147483648 stays the same bits and is then read as
// +2147483648, so that all comparisons are without sign.
const divide = [
  ["beq", A1, ZERO, "by zero"],
  ["mv", A4, A0],                    // a4: negative if the remainder will be
  ["xor", A5, A0, A1],               // a5: negative if the quotient will be
  ["bge", A0, ZERO, "first positive"],
  ["sub", A0, ZERO, A0],
  "first positive",
  ["bge", A1, ZERO, "second positive"],
  ["sub", A1, ZERO, A1],
  "second positive",
  ["li", A2, 1],                     // a2: what the shifted divisor counts for
  "shift up",                        // shift the divisor left until it is as large as a0
  ["bgeu", A1, A0, "shifted"],
  ["blt", A1, ZERO, "shifted"],      // or until it cannot go further
  ["slli", A1, A1, 1],
  ["slli", A2, A2, 1],
  ["j", "shift up"],
  "shifted",
  ["li", A3, 0],                     // a3: the quotient so far
  "round",
  ["bltu", A0, A1, "too large"],     // does the divisor fit into what is left?
  ["sub", A0, A0, A1],
  ["add", A3, A3, A2],
  "too large",
  ["srli", A1, A1, 1],
  ["srli", A2, A2, 1],
  ["bne", A2, ZERO, "round"],
  ["mv", A1, A0],                    // what is left is the remainder
  ["bge", A4, ZERO, "remainder done"],
  ["sub", A1, ZERO, A1],
  "remainder done",
  ["mv", A0, A3],
  ["bge", A5, ZERO, "quotient done"],
  ["sub", A0, ZERO, A0],
  "quotient done",
  ["jr", T0],
  "by zero",                         // the results that RISC-V processors give
  ["mv", A1, A0],
  ["li", A0, -1],
  ["jr", T0],
];

const entry = (lines, doc) => {
  const code = routine(lines);
  return { code, doc, params: ["a", "b"], clobbers: [...new Set([T0, ...code.flatMap(ins => ins.rd ?? [])])].filter(r => r !== ZERO) };
};

export const RUNTIME = {
  _multiply: entry(multiply, "multiplies two numbers by shifting and adding, digit by digit"),
  _divide: entry(divide, "divides two numbers by shifting and subtracting, digit by digit; also gives the remainder"),
};
