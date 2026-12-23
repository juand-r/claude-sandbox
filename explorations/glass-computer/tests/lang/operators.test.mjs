// Every operator with awkward numbers on both sides, in every form the compiler has a
// special way for: two variables, a constant on one side, both constant, as a value and
// as a condition. The interpreter works with exact numbers (BigInt) and gives the
// expected values; what it does with division and shifts is checked first against the
// RISC-V manual.

import assert from "node:assert/strict";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { boot, compareRuns } from "./compare.mjs";
import { interpret } from "./interp.mjs";

const LOWEST = -(2 ** 31), HIGHEST = 2 ** 31 - 1;
const AWKWARD = [0, 1, 2, 3, 5, 7, 8, 10, 16, 31, 32, 33, 100, 255, 256, 2047, 2048, 4096, 65535, 0x7FFFF800, HIGHEST - 1, HIGHEST,
  -1, -2, -3, -7, -8, -32, -100, -2047, -2048, -2049, -65536, LOWEST + 1, LOWEST];
const OPERATORS = ["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", ">>>", "==", "!=", "<", "<=", ">", ">=", "and", "or"];

/** Would the compiler refuse x op c with this constant? */
const isRefused = (op, c) => c === 0 && "/%".includes(op) || (c < 0 || c > 31) && ["<<", ">>", ">>>"].includes(op);
const write = c => c < 0 ? `(${c})` : `${c}`;

function agree(source) {
  const { difference, why } = compareRuns(source, { trace: true, maxSteps: 1e6 });
  assert.equal(difference, null);
  assert.equal(why, "main");
}

test("the interpreter follows the RISC-V manual where division and shifts are awkward", () => {
  // Volume I, chapter "M" extension, table "Semantics for division by zero and division
  // overflow", and chapter RV32I: shifts by the lowest 5 bits of the register.
  const value = text => interpret(`var x\nfun main():\n    zero = 0\n    x = ${text}\n`).variables.get("x");
  const cases = {
    "7 / zero": -1, "-7 / zero": -1, "7 % zero": 7, "-7 % zero": -7,
    "-2147483648 / -1": LOWEST, "-2147483648 % -1": 0,
    "-7 / 2": -3, "-7 % 2": -1, "7 / -2": -3, "7 % -2": 1,                   // towards zero; the sign of the dividend
    "1 << zero + 33": 2, "-8 >> zero + 33": -4, "-8 >>> zero + 33": 0x7FFFFFFC, "1 << zero - 1": LOWEST,
  };
  for (const [text, expected] of Object.entries(cases)) assert.equal(value(text), expected, text);
});

test("the ways to write a number", () => {
  const cases = {
    "180": 180, "007": 7, "1_000": 1000, "12_34_56": 123456, "2147483647": HIGHEST, "-2147483648": LOWEST,
    "0x0F00": 3840, "0xfF_Ff": 65535, "0x7FFFFFFF": HIGHEST, "0x80000000": LOWEST, "0xFFFFFFFF": -1,
    "0b0110": 6, "0b1111_0000": 240, ["0b" + "1".repeat(32)]: -1,
  };
  for (const [text, expected] of Object.entries(cases)) {
    const { constants } = compile(`const N = ${text}\nfun main():\n    halt()\n`).debug;
    assert.equal(constants[0].value, expected, text);
  }
});

test("two variables", () => {
  for (const op of OPERATORS) {
    agree(`table numbers words = ${AWKWARD.join(", ")}
var sum
fun main():
    for i in 0..${AWKWARD.length}:
        a = numbers[i]
        for j in 0..${AWKWARD.length}:
            b = numbers[j]
            value = a ${op} b
            opposite = not (a ${op} b)
            if a ${op} b:
                sum += 1
            while not (a ${op} b):
                sum += 2
                break
`);
  }
});

test("a variable and a constant", () => {
  for (const op of OPERATORS) {
    const lines = AWKWARD.flatMap(c => [
      ...(isRefused(op, c) ? [] : [`value = a ${op} ${write(c)}`, `if a ${op} ${write(c)}:\n            sum += 1`]),
      `value = ${write(c)} ${op} a`, `if not (${write(c)} ${op} a):\n            sum += 2`,
    ]);
    agree(`table numbers words = ${AWKWARD.join(", ")}
var sum
fun main():
    for i in 0..${AWKWARD.length}:
        a = numbers[i]
        ${lines.join("\n        ")}
`);
  }
});

test("conditions whose branch does not reach far enough", () => {
  // A branch reaches about 1000 instructions far. Around a longer block goes the opposite
  // branch and a jump. The two loops have to go back even further.
  const long = "                n += 1\n".repeat(400);
  for (const conditions of [["a == b", "a != b", "a < b"], ["a <= b", "a > b", "a >= b"], ["a", "not a", "a < b and b < 5"]]) {
    const source = `table numbers words = 0, 1, -1, 5, ${HIGHEST}, ${LOWEST}
var n
fun main():
    for i in 0..6:
        for j in 0..6:
            a = numbers[i]
            b = numbers[j]
${conditions.map(condition => `            if ${condition}:\n${long}`).join("")}`;
    assert.ok(compile(source).rom.length > 3600);
    agree(source);
  }
});

test("two operators, one inside the other, which the compiler may put together", t => {
  const values = [0, 1, -1, 2, 7, 1000, HIGHEST, LOWEST], constants = [1, -1, 2, 3, 0, 5, 8, 31, 4095, -4096, LOWEST];
  let turn = 0, count = 0;
  const next = op => {                                       // takes turns, so that every pair of operators sees several
    do turn++; while (isRefused(op, constants[turn % constants.length]));
    return write(constants[turn % constants.length]);
  };
  const insides = () => OPERATORS.flatMap(op => [`(a ${op} b)`, `(a ${op} ${next(op)})`, `(a ${op} ${next(op)})`, `(${next()} ${op} a)`])
    .concat("(-a)", "(~a)", "(not a)");
  const outsides = [...OPERATORS.map(op => inside => [`${inside} ${op} ${next(op)}`, `${inside} ${op} ${next(op)}`, `${next()} ${op} ${inside}`, `${inside} ${op} b`]),
    inside => [`-${inside}`, `~${inside}`, `not ${inside}`]];
  for (const outside of outsides) {
    const lines = insides().flatMap(outside);
    count += lines.length;
    for (let k = 0; k < lines.length; k += 160) {
      agree(`table numbers words = ${values.join(", ")}
fun main():
    for i in 0..${values.length}:
        a = numbers[i]
        for j in 0..${values.length}:
            b = numbers[j]
            ${lines.slice(k, k + 160).map(text => `value = ${text}`).join("\n            ")}
`);
    }
  }
  t.diagnostic(`${count} expressions, each with ${values.length ** 2} pairs of values`);
});

test("two constants, worked out by the compiler", () => {
  for (const op of OPERATORS) {
    const pairs = AWKWARD.flatMap(a => AWKWARD.filter(b => !isRefused(op, b)).map(b => [a, b]));
    for (let k = 0; k < pairs.length; k += 400) {
      const values = pairs.slice(k, k + 400).map(([a, b]) => `${write(a)} ${op} ${write(b)}`);
      const source = `table results words = ${values.join(", ")}\nfun main():\n    halt()\n`;
      const { tables } = compile(source);
      const expected = values.map(text => interpret(`const C = ${text}\nvar x\nfun main():\n    x = C\n`).variables.get("x"));
      assert.deepEqual(tables.map(word => word | 0), expected);
    }
  }
});

test("times and divided by many constants", t => {
  const constants = new Set();
  for (let c = -260; c <= 260; c++) constants.add(c);
  for (let k = 0; k < 32; k++) for (const near of [-1, 0, 1]) for (const sign of [1, -1]) constants.add(sign * 2 ** k + near | 0);
  for (let x = 1, n = 0; n < 200; n++) constants.add(x = Math.imul(x, 48271) + n | 0);
  const list = [...constants], values = [0, 1, -1, 2, 7, -13, 1000, 0x12345678, -0x12345678, HIGHEST, LOWEST];
  let calls = 0;
  for (let k = 0; k < list.length; k += 40) {
    const lines = list.slice(k, k + 40).flatMap(c => [`value = a * ${write(c)}`, `value = ${write(c)} * a + 1`,
      ...(c === 0 ? [] : [`value = a / ${write(c)}`, `value = a % ${write(c)}`, `value = low / ${write(c)}`, `value = low % ${write(c)}`])]);
    const source = `table numbers words = ${values.join(", ")}
fun main():
    for i in 0..${values.length}:
        a = numbers[i]
        low = a & 0x7FFFFFFF
        ${lines.join("\n        ")}
`;
    agree(source);
    calls += compile(source).asm.filter(text => text.includes("_multiply")).length;
  }
  t.diagnostic(`${list.length} constants, ${calls} of ${2 * list.length} multiplications are too long for shifts and call _multiply`);
});

test("nothing in the routines for multiplying and dividing is useless", () => {
  const { asm, debug, ...image } = compile(`table numbers words = ${AWKWARD.join(", ")}
var sum
fun main():
    for i in 0..${AWKWARD.length}:
        for j in 0..${AWKWARD.length}:
            sum += numbers[i] * numbers[j] + numbers[i] / numbers[j]
`);
  const machine = boot(image), goesOn = new Set(), jumps = new Set();
  while (!machine.halted) {
    const at = machine.pc >> 2;
    machine.step();
    (machine.pc >> 2 === at + 1 ? goesOn : jumps).add(at);
  }
  for (const { name, start, end } of debug.functions.filter(f => f.name === "_multiply" || f.name === "_divide")) {
    for (let i = start; i < end; i++) {
      const isUseful = /^b/.test(asm[i]) ? goesOn.has(i) && jumps.has(i) : goesOn.has(i) || jumps.has(i);
      assert.ok(isUseful, `${name}: ${asm[i]} at ${i - start} ${/^b/.test(asm[i]) ? "always goes the same way" : "never runs"}`);
    }
  }
});

test("what the compiler knows about the size of a number is true", t => {
  // It leaves out the test before a for loop that is certain to run, and divides in a
  // shorter way if a number cannot be negative. The interpreter finds the smallest and the
  // largest value that an expression has. A loop from it to its largest value, or from its
  // smallest value to it, must not run in the round where they are equal.
  const declarations = `table any words = ${AWKWARD.slice(-32).join(", ")}
table few bytes = 0, 1, 254, 255
table more halves = 0, 1, 65534, 65535
var low = ${HIGHEST}
var high = ${LOWEST}
`;
  const sizes = ["i", "few[i & 3]", "more[i & 3]", "any[i & 31]", "(any[i & 31] < i)"];
  const constants = [1, -1, 2, 3, 7, 8, 31, 100, 255, 65535, 100000000, -100000000, HIGHEST, LOWEST];
  const expressions = sizes.flatMap(size => [size, `-${size}`, `~${size}`, `not ${size}`,
    ...["+", "-", "*", "&", "|", "/", "%", "<<", ">>", ">>>"].flatMap(op => constants.filter(c => !isRefused(op, c)).map(c => `${size} ${op} ${write(c)}`)),
    ...["-", "/", "%", ">>"].map(op => `100 ${op} ${size}`)]);
  let count = 0;
  for (const [first, end] of [[0, 40], [-3, 5], [HIGHEST - 4, HIGHEST], [LOWEST, LOWEST + 4]]) {
    const loop = `for i in ${first}..${end}:`;
    const lines = expressions.flatMap(text => {
      const { variables } = interpret(`${declarations}fun main():
    ${loop}
        value = ${text}
        if value < low:
            low = value
        if value > high:
            high = value
`);
      const low = variables.get("low"), high = variables.get("high");
      return [`value = (${text}) / 8`, `value = (${text}) % 8`,
        `for j in ${text}..${write(high)}:\n            break`, `for j in ${write(low)}..${text}:\n            break`];
    });
    count += lines.length;
    for (let k = 0; k < lines.length; k += 300) agree(`${declarations}fun main():\n    ${loop}\n        ${lines.slice(k, k + 300).join("\n        ")}\n`);
  }
  t.diagnostic(`${expressions.length} expressions, ${count} loops and divisions`);
});
