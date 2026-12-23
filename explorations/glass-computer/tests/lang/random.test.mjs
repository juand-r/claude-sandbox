// The compiler against the interpreter on 3100 random programs. Takes about a minute.
// For one program that differs: node tests/lang/random.mjs SEED

import assert from "node:assert/strict";
import test from "node:test";
import { parse } from "../../lang/syntax.mjs";
import { randomProgram } from "./programs.mjs";
import { runMany } from "./random.mjs";

const covered = new Map();

function compareMany(t, first, count, options) {
  const result = runMany(first, count, options);
  t.diagnostic(`${count} programs, ${result.cycles} cycles, ends: ${JSON.stringify(result.ends)}`);
  for (const [thing, n] of result.covered) covered.set(thing, (covered.get(thing) ?? 0) + n);
  assert.deepEqual(result.differences, []);
  return result;
}

test("the parser reads every program the way it was written", () => {
  const PLACES = new Set(["line", "id", "fn", "text", "doc", "parent"]);
  const meaning = x => Array.isArray(x) ? x.map(meaning) : x === null || typeof x !== "object" ? x
    : Object.fromEntries(Object.entries(x).filter(([key]) => !PLACES.has(key)).map(([key, value]) => [key, meaning(value)]));

  for (let seed = 0; seed < 1000; seed++) {
    const { source, tree } = randomProgram(seed);
    const { declarations, statements } = parse(source);
    assert.deepEqual(meaning(declarations), meaning(tree), `program ${seed}`);

    const lines = source.split("\n").map(line => line.replace(/#.*/, "").trim());
    statements.forEach((s, i) => {
      assert.equal(s.id, i);
      assert.equal(s.text, lines[s.line - 1], `program ${seed}, line ${s.line}`);
    });
    const checkParents = (body, parent) => {
      for (const s of body) {
        assert.equal(s.parent, parent, `program ${seed}, line ${s.line}`);
        for (let part = s, before = parent; part; before = part.id, part = part.next) {
          assert.equal(part.parent, before, `program ${seed}, line ${part.line}`);
          checkParents(part.body ?? [], part.id);
        }
      }
    };
    for (const { kind, name, body } of declarations) {
      if (kind !== "fun") continue;
      checkParents(body, -1);
      for (const s of body) assert.equal(s.fn, name);
    }
  }
});

test("1000 programs end like the interpreter and leave the same memory", t => {
  compareMany(t, 0, 1000);
});

test("1000 more programs run the same statements, and the debug information is true", t => {
  compareMany(t, 1000, 1000, { trace: true });
});

test("1000 programs with some wrong indices, in checked mode, stop in the same line", t => {
  const { ends } = compareMany(t, 2000, 1000, { trace: true, wild: true });
  assert.ok(ends.index > 100, "too few of them had a wrong index");
});

test("100 programs with very long functions, where branches do not reach far enough", t => {
  const { ends } = compareMany(t, 3000, 100, { trace: true, large: true });
  assert.ok(ends.main > 90, "too few of them ran to the end");
});

test("all of the language and of the compiler had its turn", t => {
  const instructions = ["add", "addi", "and", "andi", "beq", "beqz", "bge", "bgez", "bgtz", "blez", "blt", "bltu", "bltz", "bne",
    "bnez", "ebreak", "ecall", "j", "jal", "jr", "lbu", "lhu", "li", "lui", "lw", "mv", "neg", "not", "or", "ori", "ret", "sb",
    "seqz", "sgtz", "sh", "sll", "slli", "slt", "slti", "snez", "sra", "srai", "srl", "srli", "sub", "sw", "wfi", "xor", "xori"];
  const statements = ["assign", "store", "if", "elif", "else", "while", "for", "return", "call", "break", "continue", "init"];
  const situations = ["functions that call themselves", "a local variable on the stack", "intermediate results on the stack",
    "both kept registers", "a function with six parameters", "KEYS", "TIME", "TONE"];
  const wanted = [...instructions, ...statements.map(kind => `statement ${kind}`), ...situations];
  const counts = wanted.map(thing => [thing, covered.get(thing) ?? 0]).sort((a, b) => a[1] - b[1]);
  t.diagnostic(`rarest: ${counts.slice(0, 8).map(([thing, n]) => `${thing} in ${n}`).join(", ")} programs`);
  assert.deepEqual(counts.filter(([, n]) => n < 20), []);
});
