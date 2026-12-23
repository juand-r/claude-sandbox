// The code is short and natural, because it is printed on the chip next to the source.
// Each row is a statement and the instructions that a person would write for it. (That
// they are right is checked elsewhere, by running them.) If the compiler finds something
// shorter, change the row.

import assert from "node:assert/strict";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";

const HEAD = `var g
var small bytes[10]
var list words[10]
table data halves = 1, 2, 3
fun two():
    g = 2
    return 2
fun main():
    g = f(1, 2)
fun f(x, y):
`;

/** The instructions of statements in f, where x is in a0 and y in a1. Jumps and branches
 *  are written with their distance in instructions. */
function codeOf(statements) {
  const lines = statements.split("\n"), first = HEAD.split("\n").length;
  const { asm, debug } = compile(`${HEAD}${lines.map(line => `    ${line}\n`).join("")}    return x\n`);
  return asm.flatMap((text, i) => {
    if (debug.stmt[i] < 0 || debug.line[i] < first || debug.line[i] >= first + lines.length) return [];
    return [/^(b\w+|j) /.test(text) ? text.replace(/0x([0-9a-f]+)$/, (_, to) => String(parseInt(to, 16) / 4 - i).replace(/^\d/, "+$&")) : text];
  }).join("; ");
}

function checkRows(rows) {
  for (const [statements, expected] of rows) assert.equal(codeOf(statements), expected, statements);
}

test("constants go into the instruction when they fit", () => {
  checkRows([
    ["x += 1", "addi a0, a0, 1"],
    ["x -= 1", "addi a0, a0, -1"],
    ["x = x + 3000", "addi a0, a0, 2047; addi a0, a0, 953"],
    ["x = y & 15", "andi a0, a1, 15"],
    ["x = y & 2047", "andi a0, a1, 2047"],
    ["x = y & -2048", "andi a0, a1, -2048"],                 // these are the largest and the smallest that fit
    ["x = y & 0xFFFF", "slli a0, a1, 16; srli a0, a0, 16"],
    ["x = 7", "li a0, 7"],
    ["x = 4096", "lui a0, 0x1"],
    ["x = 0x12345678", "lui a0, 0x12345; addi a0, a0, 1656"],
    ["x = y == 5", "addi a0, a1, -5; seqz a0, a0"],
    ["x = y < 5", "slti a0, a1, 5"],
    ["x = y <= 5", "slti a0, a1, 6"],
    ["x = y >= 5", "slti a0, a1, 5; xori a0, a0, 1"],
    ["x = y << 3 << 2", "slli a0, a1, 5"],
  ]);
});

test("one instruction for one operator", () => {
  checkRows([
    ["x = -y", "neg a0, a1"],
    ["x = ~y", "not a0, a1"],
    ["x = not y", "seqz a0, a1"],
    ["x = y != 0", "snez a0, a1"],
    ["x = x < y", "slt a0, a0, a1"],
    ["x = y >> 3", "srai a0, a1, 3"],
    ["x = y >>> 3", "srli a0, a1, 3"],
    ["x = y", "mv a0, a1"],
  ]);
});

test("multiplying and dividing by constants with shifts and adds", () => {
  checkRows([
    ["x = y * 8", "slli a0, a1, 3"],
    ["x = y * 10", "slli a0, a1, 2; add a0, a0, a1; slli a0, a0, 1"],
    ["x = y * 7", "slli a0, a1, 3; sub a0, a0, a1"],
    ["x = y * 180", "slli a0, a1, 4; sub a0, a0, a1; slli a1, a0, 1; add a0, a1, a0; slli a0, a0, 2"],
    ["x = small[y] / 8", "add a0, a1, gp; lbu a0, 4(a0); srli a0, a0, 3"],                  // a byte has no sign
    ["x = small[y] % 8", "add a0, a1, gp; lbu a0, 4(a0); andi a0, a0, 7"],
    ["x = y / 8", "srai a0, a1, 31; srli a0, a0, 29; add a0, a1, a0; srai a0, a0, 3"],      // rounds towards 0
    ["x = y % 2", "srli a0, a1, 31; add a1, a1, a0; andi a1, a1, 1; sub a0, a1, a0"],
    ["x = x * y", "jal t0, _multiply"],
    ["x = y / 7", "mv a0, a1; li a1, 7; jal t0, _divide"],
  ]);
});

test("multiplying by a constant below 1000 takes five or six instructions", () => {
  let count = 0;
  for (const first of [0, 250, 500, 750]) {                  // all at once do not fit into the program memory
    const statements = Array.from({ length: 250 }, (_, i) => `x = y * ${first + i}`);
    count += codeOf(statements.join("\n")).split("; ").length;
  }
  assert.ok(count <= 5529, `${count} instructions for 1000 constants`);
});

test("variables, arrays and the screen are one short offset away from gp and tp", () => {
  checkRows([
    ["x = g", "lw a0, 0(gp)"],
    ["g = x", "sw a0, 0(gp)"],
    ["g = 0", "sw zero, 0(gp)"],
    ["g += 1", "lw a1, 0(gp); addi a1, a1, 1; sw a1, 0(gp)"],
    ["x = list[3]", "lw a0, 28(gp)"],
    ["x = list[y]", "slli a0, a1, 2; add a0, a0, gp; lw a0, 16(a0)"],
    ["x = small[y + 1]", "add a0, a1, gp; lbu a0, 5(a0)"],
    ["x = small[y] + small[y + 1]", "add a0, a1, gp; lbu a1, 4(a0); lbu a0, 5(a0); add a0, a1, a0"],
    ["small[y] += 1", "add a1, a1, gp; lbu a2, 4(a1); addi a2, a2, 1; sb a2, 4(a1)"],
    ["screen[y] = 0", "slli a1, a1, 1; add a1, a1, tp; sh zero, 0(a1)"],
    ["x = data[2]", "lui a0, 0x10; lhu a0, 4(a0)"],
    ["x = KEYS & 4", "lui a0, 0x40; lw a0, 0(a0); andi a0, a0, 4"],
  ]);
});

test("conditions compare and branch at once", () => {
  checkRows([
    ["if x:\n    x = 1", "beqz a0, +2; li a0, 1"],
    ["if not x:\n    x = 1", "bnez a0, +2; li a0, 1"],
    ["if x != y:\n    x = 1", "beq a0, a1, +2; li a0, 1"],
    ["if x < 0:\n    x = 1", "bgez a0, +2; li a0, 1"],
    ["if x > 0:\n    x = 1", "blez a0, +2; li a0, 1"],
    ["if x < 10:\n    x = 1", "li a1, 10; bge a0, a1, +2; li a0, 1"],
    ["if x < 0 or x >= 10:\n    x = 1", "bltz a0, +3; li a1, 10; blt a0, a1, +2; li a0, 1"],
    ["if x:\n    x = 1\nelse:\n    x = 2", "beqz a0, +3; li a0, 1; j +2; li a0, 2"],
    ["if small[x] and 0 or y:\n    x = 1", "add a2, a0, gp; lbu a2, 4(a2); beqz a1, +2; li a0, 1"],          // small[x] could be outside
    ["if y or small[x] and 0:\n    x = 1", "bnez a1, +4; add a1, a0, gp; lbu a1, 4(a1); j +2; li a0, 1"],
    ["x = small[y] or 5", "add a0, a1, gp; lbu a0, 4(a0); li a0, 1"],
    ["while x > 0:\n    x -= 1", "blez a0, +3; addi a0, a0, -1; j -2"],
    ["for i in 0..4:\n    g += i", "li a1, 0; li a3, 4; lw a2, 0(gp); add a2, a2, a1; sw a2, 0(gp); addi a1, a1, 1; blt a1, a3, -4"],
    // A byte is always less than 256, so the first loop runs for certain.
    ["for i in small[y]..256:\n    g = i", "add a1, a1, gp; lbu a1, 4(a1); li a2, 256; sw a1, 0(gp); addi a1, a1, 1; blt a1, a2, -2"],
    ["for i in small[y]..255:\n    g = i", "add a1, a1, gp; lbu a1, 4(a1); li a2, 255; bge a1, a2, +4; sw a1, 0(gp); addi a1, a1, 1; blt a1, a2, -2"],
    ["for i in x..y:\n    g += i", "mv a2, a0; bge a2, a1, +6; lw a3, 0(gp); add a3, a3, a2; sw a3, 0(gp); addi a2, a2, 1; blt a2, a1, -4"],
  ]);
});

/** All instructions of one function. */
function functionOf(source, name) {
  const { asm, debug } = compile(source);
  const { start, end } = debug.functions.find(f => f.name === name);
  return asm.slice(start, end);
}

test("a function that calls nobody does not touch the stack", () => {
  const fits = `const COLS = 10
var board bytes[180]
fun fits(x, y):
    for i in 0..4:
        if board[y * COLS + x + i] != 0:
            return 0
    return 1
fun main():
    screen[0] = fits(1, 2)
`;
  const code = functionOf(fits, "fits");
  assert.deepEqual(code.slice(0, 2), ["li a2, 0", "li a4, 4"]);
  assert.equal(code.length, 16);
  assert.ok(!code.some(text => /\bsp\b/.test(text)));
});

test("arguments stay where they arrive, results go where they are needed", () => {
  const source = `fun add(x, y):\n    return x + y\nfun twice(x):\n    return add(x, x)\nfun main():\n    screen[0] = twice(3)\n`;
  assert.deepEqual(functionOf(source, "add"), ["add a0, a0, a1", "ret"]);
  assert.deepEqual(functionOf(source, "twice"), ["addi sp, sp, -4", "sw ra, 0(sp)", "mv a1, a0", "jal add", "lw ra, 0(sp)", "addi sp, sp, 4", "ret"]);
});

test("an argument that has to leave its register makes room for others", () => {
  const source = "var seed\nfun random(count):\n    seed = seed * 69069 + 1\n    return (seed >>> 16) * count >>> 16\nfun main():\n    screen[0] = random(6)\n";
  assert.deepEqual(functionOf(source, "random"), ["mv a4, a0",
    "lw a0, 0(gp)", "lui a1, 0x11", "addi a1, a1, -563", "jal t0, _multiply", "addi a0, a0, 1", "sw a0, 0(gp)",
    "lw a0, 0(gp)", "srli a0, a0, 16", "mv a1, a4", "jal t0, _multiply", "srli a0, a0, 16", "ret"]);
});

test("a variable stays in its register over a call that does not touch it", () => {
  const source = "fun add(x, y):\n    return x + y\nfun main():\n    for i in 0..9:\n        screen[i] = add(i, 1)\n";
  assert.deepEqual(functionOf(source, "main"), ["addi sp, sp, -4", "sw ra, 0(sp)", "li a2, 0", "li a3, 9", "mv a0, a2", "li a1, 1", "jal add",
    "slli a1, a2, 1", "add a1, a1, tp", "sh a0, 0(a1)", "addi a2, a2, 1", "blt a2, a3, 0x40", "lw ra, 0(sp)", "addi sp, sp, 4", "ret"]);
});
