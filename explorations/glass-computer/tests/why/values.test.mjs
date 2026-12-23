// why/values.mjs: a statement worked out on paper, against what the machine did.
//
//   node --test tests/why/values.test.mjs
//
// The result must be the number that the machine stored, or the way that it went. The line
// that is shown, like 4 = 5 - 1, is worked out once more by the interpreter of tests/lang,
// which knows the language on its own. So a missing bracket or a wrong sign is found.

import assert from "node:assert/strict";
import test from "node:test";
import { RAM_BASE } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { graphOf } from "../../why/graph.mjs";
import { FIRST_CYCLE, History } from "../../why/history.mjs";
import { workOut } from "../../why/values.mjs";
import { interpret } from "../lang/interp.mjs";
import { GAMES, isInBlock, playedAtRandom, program, randomFrom, randomHistory } from "./play.mjs";

const PROGRAMS = Number(process.env.PROGRAMS ?? 25), FIRST = Number(process.env.FIRST ?? 0);
const PER_STATEMENT = 4;                         // executions of every statement that are looked at
const KINDS = ["assign", "store", "if", "elif", "while"], SP = 2;

/** Some finished executions of every statement in a stretch of a history. */
function* executions(history, random, from = FIRST_CYCLE, until = history.cycle) {
  const graph = graphOf(history), { program } = graph, of = new Map();
  for (let id = graph.lastBefore(until); id !== null && graph.cycle(id) >= from; id = graph.previous(graph.instanceOf(id))) {
    const instance = graph.instanceOf(id), s = graph.statement(instance);
    if (KINDS.includes(program.statements[s]?.kind) && !program.inStart(graph.at(instance)) && graph.next(graph.lastOf(instance)) !== null) of.set(s, [...of.get(s) ?? [], instance]);
  }
  for (const [s, list] of of) for (let n = 0; n < PER_STATEMENT; n++) yield { graph, program, statement: program.statements[s], instance: list[Math.floor(random() * list.length)] };
}

/** What the machine made of a statement: what it stored, or whether it went into the block. */
function whatItDid(history, { graph, program, statement, instance }) {
  const last = graph.lastOf(instance), machine = history.stateAt(graph.cycle(last) + 1), { ram8, ram16, ramS32, regs } = machine;
  const word = address => ramS32[(address - RAM_BASE) / 4];
  if (statement.kind === "assign") {
    const { name } = program.tree.statements[statement.id], symbol = program.byName.get(name);
    if (name === "TONE") return machine.toneP;
    if (symbol) return word(symbol.addr);
    const { reg, stack } = program.localsOf[program.fn[graph.at(instance)]].find(l => l.name === name) ?? {};
    return reg === undefined ? null : reg === null ? word(regs[SP] + stack) : regs[reg];         // null: nobody needs the variable, so it has no place
  }
  if (statement.kind === "store") {
    const store = graph.instructionsOf(instance).findLast(id => program.code[graph.at(id)].isStore && program.memoryAt(graph.address(id))?.symbol);
    const offset = graph.address(store) - RAM_BASE, { size } = program.code[graph.at(store)];
    return size === 1 ? ram8[offset] : size === 2 ? ram16[offset / 2] : ramS32[offset / 4];
  }
  return Number(isInBlock(program, graph.at(graph.next(last)), statement.id));
}

/** Works out many expressions with the interpreter. 2 ** 31 can only be written as 0x80000000. */
function evaluate(expressions) {
  const lines = expressions.map((e, i) => `    r[${i}] = ${e.replace(/\b2147483648\b/g, "0x80000000")}\n`).join("");
  const { why, arrays } = interpret(`var r words[${expressions.length}]\n\nfun main():\n${lines}`);
  assert.equal(why, "main");
  return arrays.get("r");
}

const histories = [
  ...Array.from({ length: PROGRAMS }, (_, i) => [`random program ${FIRST + i}`, randomHistory(FIRST + i)]),
  ...GAMES.map(file => [file, playedAtRandom(program(file), 8, 5)]),
];

test("the result on paper is what the machine stored, and the way that it went", () => {
  const random = randomFrom(31), count = Object.fromEntries([...KINDS, "sum"].map(kind => [kind, 0]));
  for (const [name, history] of histories) {
    const sums = [];
    for (const execution of executions(history, random, history.cycle - 2 ** 20)) {
      const { statement, instance, program } = execution, paper = workOut(history, instance), where = `${name}, line ${statement.line}: ${statement.text}`;
      if (paper === null) continue;              // tested below
      const did = whatItDid(history, execution);
      if (did === null) continue;
      count[statement.kind]++;
      assert.equal(paper.result, did, where);
      if (paper.sum === null) continue;
      count.sum++;
      const isStored = statement.kind === "assign" || statement.kind === "store", [shown, sum] = isStored ? paper.sum.split(/ = (.*)/) : [null, paper.sum];
      const { name: variable } = program.tree.statements[statement.id], size = variable === "TONE" ? 2 : statement.kind === "store" ? program.byName.get(variable).elem : 4;
      if (isStored) assert.equal(Number(shown) | 0, paper.result, `${where}, shown as ${paper.sum}`);
      sums.push({ where: `${where}, shown as ${paper.sum}`, sum, result: paper.result, size, isStored });
    }
    // The right side of an `and` or `or` that was not looked at is shown as three dots. It can be anything.
    for (const unknown of ["0", "1"]) {
      evaluate(sums.map(({ sum }) => sum.replaceAll("...", unknown))).forEach((value, i) => {
        const { where, result, size, isStored } = sums[i];
        assert.equal(isStored ? (size === 4 ? value : value & 2 ** (8 * size) - 1) : Number(value !== 0), result, where);
      });
    }
  }
  console.log(`# ${JSON.stringify(count)}`);
  for (const kind of KINDS) assert.ok(count[kind] > 50, `only ${count[kind]} of the kind ${kind}`);
});

/** The last finished execution of the statement in a line, and its paper. */
function lastOf(source, line, keys = 0) {
  const history = new History(compile(source, { name: "small" }));
  history.setKeys(keys);
  history.advance(5 * 16384);
  const graph = graphOf(history);
  let instance = graph.instanceOf(graph.lastBefore(history.cycle));
  while (graph.program.statements[graph.statement(instance)]?.line !== line || graph.lastOf(instance) === null) instance = graph.instanceOf(graph.previous(instance));
  return workOut(history, instance);
}

test("what the page shows of a few statements", () => {
  const small = (line, keys, head = "var a = 5\nvar b = -3\nvar c bytes[4]\n") => lastOf(`${head}\nfun main():\n    while 1:\n        sleep()\n        ${line}\n${line.endsWith(":") ? "            b = -3\n" : ""}`, head.split("\n").length + 4, keys);
  assert.deepEqual(small("a = a + b", 0, "var a = 5\nvar b = 0\n"), { values: [{ name: "a", value: 5 }, { name: "b", value: 0 }], result: 5, sum: "5 = 5 + 0" });
  assert.equal(small("if a + b == 2:").sum, "5 - 3 == 2");
  assert.equal(small("if (a - 1) * (b - 1) < 0 and a > 0:").sum, "(5 - 1) * (-3 - 1) < 0 and 5 > 0");
  assert.equal(small("if a > 9 and b > 0:").sum, "5 > 9 and ...");
  assert.equal(small("if not a:").sum, "not 5");
  assert.equal(small("if KEYS & 0b11:", 0b110).sum, "6 & 3");
  assert.equal(small("c[a - 4] = 300 + b").sum, "41 = 300 - 3");                  // a byte keeps 297 & 255
  // The compiler leaves out the load, because the result is always 0. The keys can be told all the same.
  assert.deepEqual(small("a = KEYS & 0", 0b110), { values: [{ name: "KEYS", value: 6 }], result: 0, sum: "0 = 6 & 0" });
});

test("no paper for what is not one piece, or not finished", () => {
  const history = playedAtRandom(program("tests/why/squares.pane"), 2, 3), graph = graphOf(history), { program: known } = graph;
  const kinds = new Map();
  for (let id = graph.lastBefore(history.cycle); id !== null; id = graph.previous(graph.instanceOf(id))) {
    const instance = graph.instanceOf(id), statement = known.statements[graph.statement(instance)];
    if (!statement || known.inStart(graph.at(instance)) || KINDS.includes(statement.kind)) continue;
    kinds.set(statement.kind, (kinds.get(statement.kind) ?? 0) + 1);
    if (kinds.get(statement.kind) < 20) assert.equal(workOut(history, instance), null, statement.text);
  }
  assert.ok(kinds.has("for") && kinds.has("return"), [...kinds.keys()].join());
  // In the middle of a function that a statement called, the statement is not finished.
  const waiting = [];
  for (let id = graph.lastBefore(history.cycle); id !== null && waiting.length < 20; id = graph.previous(id)) {
    if (known.enters[graph.at(id)] === null || !KINDS.includes(known.statements[graph.statement(id)]?.kind)) continue;
    const inside = new History(history.image);
    history.follow(inside.machine, graph.cycle(id) + 3, c => { inside.setKeys(history.keysAt(c)); return history.keysAt(c); }, n => inside.advance(n));
    const g = graphOf(inside);
    assert.equal(workOut(inside, g.instanceOf(g.callOf(g.lastBefore(inside.cycle)))), null);
    waiting.push(id);
  }
  assert.equal(waiting.length, 20);
});
