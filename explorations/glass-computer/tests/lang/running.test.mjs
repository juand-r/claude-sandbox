// What a program sees of the machine around it: how it starts and ends, keys, clock,
// sound, sleep, and what checked mode catches.

import assert from "node:assert/strict";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { boot, readGlobal } from "./compare.mjs";

const TICK = 16384;
const MORE_THAN_ENOUGH = 1_000_000;

function run(source, options = {}, cycles = MORE_THAN_ENOUGH) {
  const image = compile(source, options), machine = boot(image);
  machine.run(cycles);
  assert.equal(machine.fault, 0);
  const value = name => {
    const global = image.debug.globals.find(g => g.name === name), values = readGlobal(machine, global);
    return global.array ? values : values[0];
  };
  const at = machine.pc >> 2;
  return { image, machine, value, stopped: machine.halted ? [image.asm[at], image.debug.line[at]] : null };
}

test("all memory is 0 at the start, although the machine powers up with random bits", () => {
  const { machine, value } = run("var a\nvar b words[382]\nvar last = -7\nfun main():\n    sleep()\n", {}, 10_000);
  assert.equal(machine.halted, 0);
  assert.equal(value("last"), -7);
  assert.ok(machine.ram.subarray(0, 1535).every(word => word === 0));
});

test("the end of main and halt() stop the machine without a fault", () => {
  assert.deepEqual(run("fun main():\n    x = 1\n").stopped, ["ecall", 0]);
  assert.deepEqual(run("fun f():\n    halt()\nfun main():\n    f()\n    screen[0] = 1\n").stopped, ["ecall", 2]);
  assert.equal(run("fun f():\n    halt()\nfun main():\n    f()\n    screen[0] = 1\n").value("screen")[0], 0);
});

test("sleep() waits for the next tick, a multiple of 16384 cycles after the start", () => {
  const { value } = run("var times words[3]\nfun main():\n    for i in 0..3:\n        sleep()\n        times[i] = TIME\n");
  for (const [i, time] of value("times").entries()) {
    const late = time - (i + 1) * TICK;
    assert.ok(late >= 0 && late < 10, `wakes up ${late} cycles after tick ${i + 1}`);
  }
});

test("TIME counts cycles, and is read again every time", () => {
  const { value } = run("var difference\nfun main():\n    a = TIME\n    b = TIME\n    difference = b - a\n");
  assert.equal(value("difference"), 2, "each read takes two instructions");
});

test("KEYS shows the keys that are down now", () => {
  const image = compile("var seen words[8]\nfun main():\n    for i in 0..8:\n        seen[i] = KEYS\n        sleep()\n");
  const machine = boot(image);
  machine.run(TICK / 2);
  for (const keys of [1, 2, 4, 8, 16, 32, 63]) {
    machine.setKeys(keys);
    machine.run(TICK);
  }
  assert.deepEqual(readGlobal(machine, image.debug.globals.find(g => g.name === "seen")), [0, 1, 2, 4, 8, 16, 32, 63]);
});

test("TONE sets the length of the sound wave and can be read", () => {
  const { machine, value } = run("var a\nvar b\nfun main():\n    a = TONE\n    TONE = 70000\n    TONE += 1\n    b = TONE\n    sleep()\n    sleep()\n", {}, 20_000);
  assert.deepEqual([value("a"), value("b"), machine.toneP], [0, 70001 - 65536, 70001 - 65536]);
  let changes = 0, speaker = machine.spk;
  for (let i = 0; i < 10 * (70002 - 65536); i++) {
    machine.step();
    if (machine.spk !== speaker) changes++;
    speaker = machine.spk;
  }
  assert.equal(changes, 10, "the speaker moves once in TONE + 1 cycles");
});

const WRONG_INDEX = `var a words[3]
var b words[3]
fun put(i, value):
    a[i] = value
fun main():
    put(2, 5)
    put(INDEX, 9)
    b[1] = 7
`;

test("checked mode stops at a wrong index before anything is changed", () => {
  for (const index of [3, -1, 1000, 0x40000000, 0x80000000 | 0]) {
    const { stopped, value } = run(WRONG_INDEX.replace("INDEX", index), { checked: true });
    assert.deepEqual(stopped, ["ebreak", 4], `index ${index}`);
    assert.deepEqual([value("a"), value("b")], [[0, 0, 5], [0, 0, 0]]);
  }
  assert.deepEqual(run(WRONG_INDEX.replace("INDEX", 0), { checked: true }).stopped, ["ecall", 0]);
});

test("without checked mode a wrong index goes into other memory, as the manual says", () => {
  const { stopped, value } = run(WRONG_INDEX.replace("INDEX", 3));
  assert.deepEqual([stopped, value("b")], [["ecall", 0], [9, 7, 0]]);
});

test("checked mode tests reading, tables, the screen, and += once", () => {
  const program = line => `table t bytes = 1, 2, 3\nvar a halves[5]\nfun f():\n    return 5\nfun main():\n    x = f()\n    ${line}\n`;
  for (const line of ["y = a[x]", "y = t[x]", "y = screen[x * 1000]", "screen[-x] = 1", "a[x] += 1", "a[f()] = 1", "y = x and a[x]", "if a[x] == 1:\n        y = 1"]) {
    assert.deepEqual(run(program(line), { checked: true }).stopped, ["ebreak", 7], line);
  }
  for (const line of ["y = x < 5 and a[x]", "a[x - 1] += 1", "y = t[x - 3]"]) {
    assert.deepEqual(run(program(line), { checked: true }).stopped, ["ecall", 0], line);
  }
});

test("checked mode stops before the stack grows into the variables", () => {
  const source = "var a words[300]\nfun f(n):\n    if n == 0:\n        return 0\n    return f(n - 1) + n\nfun main():\n    a[299] = f(DEPTH)\n";
  const shallow = run(source.replace("DEPTH", 20), { checked: true });
  assert.deepEqual([shallow.stopped, shallow.value("a")[299]], [["ecall", 0], 210]);
  const deep = run(source.replace("DEPTH", 100), { checked: true });
  assert.deepEqual(deep.stopped, ["ebreak", 2]);
  assert.ok(deep.value("a").every(value => value === 0), "no variable was overwritten");
});
