// The debug information of one small program, compared with what a reader would expect.
// (random.test.mjs checks on many programs that it is true while they run.)

import assert from "node:assert/strict";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { compareRuns, lookAtTests } from "./compare.mjs";

const SOURCE = `# Width of the board.
const COLS = 10
const CELLS = COLS * 3      # all squares

var score = 5               # points so far
var lives
var board bytes[CELLS]      # colour of each square
var last words[2]
# Numbers that never change,
# in two lines.
table sizes halves = 1, 2,
    3
table signs words = -1, 1

fun fits(x, y):             # is there room?
    for i in 0..4:          # four squares
        if board[y * COLS + x + i] != 0:
            return 0
    return 1

fun main():
    place = 3               # where the piece is
    while fits(place, 1):
        place += 1
        if place > 6:
            break
        elif place == 2:
            continue
        else:
            # mark the square
            board[place] = sizes[place & 1]
    last[1] -= score * lives
    if last[0]:
        halt()
    TONE = 0
`;
const image = compile(SOURCE, { name: "small" });
const { rom, asm, tables, debug } = image;

test("the image has the parts of the contract", () => {
  assert.deepEqual(Object.keys(image), ["name", "rom", "tables", "asm", "debug"]);
  assert.equal(image.name, "small");
  assert.equal(debug.source, SOURCE);
  for (const list of [asm, debug.line, debug.stmt, debug.role]) assert.equal(list.length, rom.length);
  assert.ok(rom.every(word => Number.isInteger(word) && word >= 0 && word < 2 ** 32));
  assert.deepEqual(tables, [0x00020001, 0x00000003, 0xFFFFFFFF, 1]);
  assert.deepEqual(JSON.parse(JSON.stringify(image)), image, "it can be written to a file");
  assert.equal(compile(SOURCE).name, "program");
});

test("constants, variables and tables", () => {
  assert.deepEqual(debug.constants, [
    { name: "COLS", value: 10, line: 2, doc: "Width of the board." },
    { name: "CELLS", value: 30, line: 3, doc: "all squares" },
  ]);
  assert.deepEqual(debug.globals, [
    { name: "screen", addr: 0x20000, elem: 2, signed: false, count: 2304, array: true, line: 0, doc: "the picture, 8 pixels in every element" },
    { name: "score", addr: 0x21200, elem: 4, signed: true, count: 1, array: false, line: 5, doc: "points so far" },
    { name: "lives", addr: 0x21204, elem: 4, signed: true, count: 1, array: false, line: 6, doc: "" },
    { name: "board", addr: 0x21208, elem: 1, signed: false, count: 30, array: true, line: 7, doc: "colour of each square" },
    { name: "last", addr: 0x21228, elem: 4, signed: true, count: 2, array: true, line: 8, doc: "" },
  ]);
  assert.deepEqual(debug.tables, [
    { name: "sizes", addr: 0x10000, elem: 2, signed: false, count: 3, line: 11, doc: "Numbers that never change, in two lines." },
    { name: "signs", addr: 0x10008, elem: 4, signed: true, count: 2, line: 13, doc: "" },
  ]);
  assert.deepEqual(debug.memory, { variables: 48, stack: 4 });
});

test("functions cover the program memory without gaps", () => {
  assert.deepEqual(debug.functions.map(({ name, line, params, doc }) => [name, line, params.join(" "), doc]), [
    ["_start", 0, "", "runs first: points gp at the variables, sp at the end of the memory and tp at the screen, sets all memory to 0, calls main"],
    ["fits", 15, "x y", "is there room?"],
    ["main", 21, "", ""],
    ["_multiply", 0, "a b", "multiplies two numbers by shifting and adding, digit by digit"],
  ]);
  let at = 0;
  for (const { start, end } of debug.functions) {
    assert.equal(start, at);
    assert.ok(end > start);
    at = end;
  }
  assert.equal(at, rom.length);
});

test("statements", () => {
  const rows = debug.stmts.map(s => [s.id, s.fn, s.kind, s.line, s.text, s.doc, s.target, s.parent]);
  assert.deepEqual(rows, [
    [0, "_start", "init", 5, "var score = 5", "points so far", "score", -1],
    [1, "fits", "for", 16, "for i in 0..4:", "four squares", "i", -1],
    [2, "fits", "if", 17, "if board[y * COLS + x + i] != 0:", "", null, 1],
    [3, "fits", "return", 18, "return 0", "", null, 2],
    [4, "fits", "return", 19, "return 1", "", null, -1],
    [5, "main", "assign", 22, "place = 3", "where the piece is", "place", -1],
    [6, "main", "while", 23, "while fits(place, 1):", "", null, -1],
    [7, "main", "assign", 24, "place += 1", "", "place", 6],
    [8, "main", "if", 25, "if place > 6:", "", null, 6],
    [9, "main", "break", 26, "break", "", null, 8],
    [10, "main", "elif", 27, "elif place == 2:", "", null, 8],
    [11, "main", "continue", 28, "continue", "", null, 10],
    [12, "main", "else", 29, "else:", "", null, 10],
    [13, "main", "store", 31, "board[place] = sizes[place & 1]", "mark the square", "board", 12],
    [14, "main", "store", 32, "last[1] -= score * lives", "", "last", -1],
    [15, "main", "if", 33, "if last[0]:", "", null, -1],
    [16, "main", "call", 34, "halt()", "", null, 15],
    [17, "main", "assign", 35, "TONE = 0", "", "TONE", -1],
  ]);
});

/** Text and role of the instructions of a statement. */
const instructionsOf = id => asm.flatMap((text, i) => debug.stmt[i] === id ? [`${text} (${debug.role[i]})`] : []);

test("every instruction knows its line, its statement and its role", () => {
  debug.stmt.forEach((id, i) => {
    if (id >= 0) assert.equal(debug.line[i], debug.stmts[id].line);
    const { name, line } = debug.functions.find(f => f.start <= i && i < f.end);
    if (id === -1) assert.equal(debug.line[i], name.startsWith("_") ? 0 : line);
    else assert.equal(debug.stmts[id].fn, name);
  });
  assert.deepEqual(instructionsOf(0), ["li a0, 5 (value)", "sw a0, 0(gp) (value)"]);
  assert.deepEqual(instructionsOf(1), ["li a2, 0 (loop)", "li a4, 4 (loop)", "addi a2, a2, 1 (loop)", "blt a2, a4, 0x38 (loop)"]);
  assert.deepEqual(instructionsOf(2), ["slli a3, a1, 2 (address)", "add a3, a3, a1 (address)", "slli a3, a3, 1 (address)", "add a3, a3, a0 (address)",
    "add a3, a3, a2 (address)", "add a3, a3, gp (address)", "lbu a3, 8(a3) (test)", "beqz a3, 0x60 (test)"]);
  assert.deepEqual(instructionsOf(3), ["li a0, 0 (value)", "ret (jump)"]);
  const [move, one, jump, test_] = instructionsOf(6);
  assert.match(move, /^mv a0, .. \(call\)$/);
  assert.deepEqual([one, jump], ["li a1, 1 (call)", "jal fits (call)"]);
  assert.match(test_, /^beqz a0, 0x[0-9a-f]+ \(test\)$/);
  assert.match(instructionsOf(15).join("; "), /^lw a., 40\(gp\) \(test\); beqz a., 0x[0-9a-f]+ \(test\)$/);
  for (const breakOrContinue of [9, 11]) assert.match(instructionsOf(breakOrContinue).join("; "), /^j 0x[0-9a-f]+ \(jump\)$/);
  assert.deepEqual(instructionsOf(12), [], "nothing has to jump over the last else here");
  assert.match(instructionsOf(13).at(-1), /^sb .* \(value\)$/);
  assert.deepEqual(instructionsOf(16), ["ecall (call)"]);
  const { start, end } = debug.functions.find(f => f.name === "main");
  const frame = [0, 1, end - start - 3, end - start - 2, end - start - 1].map(i => start + i);
  assert.deepEqual(frame.map(i => asm[i]), ["addi sp, sp, -4", "sw ra, 0(sp)", "lw ra, 0(sp)", "addi sp, sp, 4", "ret"]);
  assert.ok(frame.every(i => debug.role[i] === "frame" && debug.stmt[i] === -1));
});

test("adding to an array element: finding its place is one role, reading and storing it another", () => {
  const image = compile("var a bytes[4]\nvar i\nfun main():\n    a[i] += 1\n");
  assert.deepEqual(image.asm.flatMap((text, k) => image.debug.line[k] === 4 ? [`${text} (${image.debug.role[k]})`] : []), [
    "lw a0, 4(gp) (address)", "add a0, a0, gp (address)", "lbu a1, 0(a0) (value)", "addi a1, a1, 1 (value)", "sb a1, 0(a0) (value)",
  ]);
});

test("the start and the routines for multiplying and dividing belong to no line, and their roles fit", () => {
  const { asm, debug } = compile("var a\nvar b\nfun main():\n    a = a * b + a / b\n");
  assert.deepEqual(asm.slice(0, 10).map((text, i) => `${text} (${debug.role[i]})`), [
    "lui gp, 0x21 (frame)", "addi gp, gp, 512 (frame)", "addi sp, gp, 1536 (frame)", "lui tp, 0x20 (frame)",
    "mv a0, tp (loop)", "sw zero, 0(a0) (value)", "addi a0, a0, 4 (loop)", "bne a0, sp, 0x14 (loop)",
    "jal main (call)", "ecall (jump)",
  ]);
  const routines = debug.functions.filter(f => f.name === "_multiply" || f.name === "_divide");
  assert.equal(routines.length, 2);
  for (const { line, start, end } of routines) {
    assert.equal(line, 0);
    for (let i = start; i < end; i++) {
      const role = /^b/.test(asm[i]) ? "test" : /^(j|jr) /.test(asm[i]) ? "jump" : "value";
      assert.deepEqual([debug.line[i], debug.stmt[i], debug.role[i]], [0, -1, role], asm[i]);
    }
  }
});

test("a test has only two ways out, even if its block has no instructions", () => {
  const image = compile(`const SOUND = 0
var a
var b
var c
fun main():
    if a or b:
        if SOUND:
            TONE = 1000
    elif c:
        c = 2
`);
  const rows = image.asm.flatMap((text, i) => image.debug.stmt[i] >= 0 ? [`${image.debug.line[i]} ${text} (${image.debug.role[i]})`] : []);
  assert.deepEqual(rows, [
    "6 lw a0, 0(gp) (test)", "6 bnez a0, 0x38 (test)", "6 lw a0, 4(gp) (test)", "6 beqz a0, 0x3c (test)",
    "9 j 0x4c (jump)", "9 lw a0, 8(gp) (test)", "9 beqz a0, 0x4c (test)", "10 li a0, 2 (value)", "10 sw a0, 8(gp) (value)",
  ]);
  assert.equal(lookAtTests(image), null);
});

test("local variables", () => {
  const { start, end } = debug.functions.find(f => f.name === "fits");
  const entries = name => debug.locals.filter(l => l.fn === "fits" && l.name === name);
  assert.deepEqual(entries("y"), [{ fn: "fits", name: "y", line: 15, doc: "", reg: 11, stack: null, from: start, to: end }]);
  // x is lost when a0 gets the result, one instruction before each ret.
  assert.deepEqual(entries("x").map(({ reg, from, to }) => [reg, from, to]), [[10, start, end - 5], [10, end - 4, end - 1]]);
  assert.deepEqual(entries("i").map(({ line, doc, reg, from }) => [line, doc, reg, from]), [[16, "four squares", 12, start + 1]]);
  for (const { from, to, reg, stack, fn } of debug.locals) {
    const range = debug.functions.find(f => f.name === fn);
    assert.ok(range.start <= from && from < to && to <= range.end);
    assert.ok((reg === null) !== (stack === null), "in a register or on the stack, not both");
  }
});

/** A program with more variables than registers. The function same calls itself, so a call
 *  of it may change all registers but two. */
const crowded = inside => {
  const names = [..."abcdefghijklmnop"];
  return `fun same(x):\n    if x > 99:\n        return same(x - 1)\n    return x\nfun main():\n${names.map((n, i) => `    ${n} = same(${i + 3})\n`).join("")}${inside}    screen[0] = ${names.join(" + ")}\n`;
};

test("a local variable that is on the stack", () => {
  const source = crowded("");
  const { asm: code, debug: { locals, functions } } = compile(source);
  const onStack = locals.filter(l => l.fn === "main" && l.stack !== null);
  assert.ok(onStack.length >= 10, "sixteen variables that live through calls do not fit into two registers");
  const frame = -Number(code[functions.find(f => f.name === "main").start].match(/^addi sp, sp, (-\d+)$/)[1]);
  for (const { stack, reg } of onStack) {
    assert.equal(reg, null);
    assert.ok(stack >= 0 && stack < frame && stack % 4 === 0);
  }
});

test("a variable is not forgotten when a loop counts to it", () => {
  // The loop keeps a copy of a, because a line inside changes a. That line never runs, so
  // the copy can stay in the same place as a, here on the stack: z and b need the registers.
  const source = crowded("    for z in 0..a:\n        if z > 100:\n            continue\n            a = 0\n        screen[z + b] = same(z + b)\n");
  assert.equal(compareRuns(source, { trace: true }).difference, null);
  const { asm, debug: { locals, functions } } = compile(source);
  const { start, end } = functions.find(f => f.name === "main");
  const entries = locals.filter(l => l.fn === "main" && l.name === "a");
  assert.equal(entries.length, 1);
  const [{ stack, to }] = entries;
  assert.ok(stack !== null && to === asm.indexOf("ret", start), "a is on the stack from its first line to the end");
  assert.equal(asm.slice(start, end).filter(text => new RegExp(`^sw .*, ${stack}\\(sp\\)$`).test(text)).length, 1, "nobody stores it twice");
});
