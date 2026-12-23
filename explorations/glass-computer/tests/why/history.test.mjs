// why/history.mjs against a plain machine that starts at power-up and gets the same keys.
//
//   node --test tests/why/history.test.mjs
//
// Checked are the states of the past, the list of key presses, the runs with one thing
// changed, the record of written bytes, and the changed world as a history of its own.

import assert from "node:assert/strict";
import test from "node:test";
import { decode, Machine, RAM_BASE, RAM_BYTES } from "../../emu/machine.mjs";
import { FIRST_CYCLE, fork, hasByte, History, KEY_NAMES, presses, replay } from "../../why/history.mjs";
import { compile } from "../../lang/pane.mjs";
import { playedAtRandom, program, randomFrom } from "./play.mjs";

const image = program("tests/why/squares.pane"), SECOND = 2 ** 20;
const history = playedAtRandom(image, 12, 4), random = randomFrom(9), below = n => Math.floor(random() * n);

/** A machine that ran from power-up to a cycle. pads(cycle): the keys. at: what to do in some
 *  cycle in place of a normal step. */
function plainRun(cycle, pads = c => history.keysAt(c), at = null) {
  const machine = new Machine(history.image), changes = history.keyEvents.map(([c]) => c);
  machine.setReset(1);
  machine.run(2);
  machine.setReset(0);
  const stops = [...changes, ...(at ? [at.cycle] : []), cycle].filter(c => c <= cycle).sort((a, b) => a - b);
  for (const stop of stops) {
    machine.setKeys(pads(machine.cycle));
    machine.run(stop - machine.cycle);
    if (stop === at?.cycle) {
      machine.setKeys(pads(machine.cycle));
      at.step(machine);
    }
  }
  machine.setKeys(pads(machine.cycle));
  return machine;
}
const assertSame = (a, b, what) => assert.deepEqual([a.cycle, a.keys, a.stateHash()], [b.cycle, b.keys, b.stateHash()], what);

test("a state of the past is the state that a plain run has there", () => {
  const borders = history.snapshots.flatMap(s => [s.cycle - 1, s.cycle, s.cycle + 1]), events = history.keyEvents.flatMap(([c]) => [c - 1, c, c + 1]);
  const cycles = [FIRST_CYCLE, history.cycle, ...borders, ...events.slice(0, 60), ...Array.from({ length: 60 }, () => FIRST_CYCLE + below(history.cycle))];
  for (const cycle of cycles.filter(c => c >= FIRST_CYCLE && c <= history.cycle)) assertSame(history.stateAt(cycle), plainRun(cycle), `cycle ${cycle}`);
  assert.throws(() => history.stateAt(1), RangeError);
  assert.throws(() => history.stateAt(history.cycle + 1), RangeError);
});

test("it does not matter in which pieces the history is run, and how often there are snapshots", () => {
  const other = new History(image, { snapshotEvery: 77777 });
  for (const [cycle, bits] of history.keyEvents) {
    while (other.cycle < cycle) other.advance(Math.min(cycle - other.cycle, 1 + below(100000)));
    other.setKeys(bits);
  }
  other.advance(history.cycle - other.cycle);
  assertSame(other.machine, history.machine);
  assert.deepEqual(other.keyEvents, history.keyEvents);
  const cycle = 5 * SECOND + 12345;
  assertSame(other.stateAt(cycle), history.stateAt(cycle));
});

test("setting the keys twice in a cycle, or to what they are, leaves one event or none", () => {
  const h = new History(image);
  h.setKeys(0);
  assert.deepEqual(h.keyEvents, []);
  h.advance(10);
  h.setKeys(1);
  h.setKeys(3);
  h.advance(5);
  h.setKeys(3);
  assert.deepEqual(h.keyEvents, [[12, 3]]);
  h.setKeys(1);
  h.setKeys(3);
  assert.deepEqual(h.keyEvents, [[12, 3]]);
});

/** Keys that overlap in all ways, several at once. */
function tangled(seed) {
  const r = randomFrom(seed), h = new History(image, { snapshotEvery: 50000 });
  for (let i = 0; i < 60; i++) {
    h.advance(1 + Math.floor(r() * 9000));
    h.setKeys(Math.floor(r() * 64) & Math.floor(r() * 64));
  }
  h.advance(3000);
  return h;
}

test("a key is down exactly while one of its presses lasts", () => {
  for (let seed = 1; seed <= 20; seed++) {
    const h = tangled(seed), list = presses(h);
    const cycles = h.keyEvents.flatMap(([c]) => [c - 1, c]).concat(h.cycle);
    for (const cycle of cycles) {
      KEY_NAMES.forEach((_, key) => {
        const now = list.filter(p => p.key === key && p.down <= cycle && cycle < p.up);
        assert.equal(now.length, h.keysAt(cycle) >> key & 1);
      });
    }
    list.forEach((p, i) => {
      assert.equal(p.index, i);
      assert.ok(p.down < p.up && (i === 0 || list[i - 1].down <= p.down));
      // It begins and ends with an event of its key.
      assert.equal(h.keysAt(p.down - 1) >> p.key & 1, 0);
      if (p.up !== Infinity) assert.equal(h.keysAt(p.up) >> p.key & 1, 0);
    });
  }
});

/** The key pads of a world without some presses, straight from the definition. */
const padsWithout = (h, list, instead = null) => cycle => KEY_NAMES.reduce((bits, _, key) => {
  const held = presses(h).some(p => p.key === key && p.down <= cycle && cycle < p.up && !list.some(q => q.index === p.index));
  const taken = key === instead && list.some(p => p.down <= cycle && cycle < p.up);
  return bits | (held || taken) << key;
}, 0);

test("a run without a press, or with another key in its place", () => {
  const list = presses(history), { cycle } = history;
  for (let i = 0; i < 12; i++) {
    const press = list[below(list.length)], other = list[below(list.length)], instead = below(6);
    const alone = replay(history, { press }, press.down);
    alone.advanceTo(press.down + below(cycle - press.down));
    alone.advanceTo(cycle);
    assertSame(alone.machine, plainRun(cycle, padsWithout(history, [press])), "without");
    const swapped = replay(history, { press, instead }, press.down);
    swapped.advanceTo(cycle);
    assertSame(swapped.machine, plainRun(cycle, padsWithout(history, [press], instead)), "instead");
    const both = replay(history, [{ press }, { press: other }], Math.min(press.down, other.down));
    both.advanceTo(cycle);
    assertSame(both.machine, plainRun(cycle, padsWithout(history, [press, other])), "two");
  }
  const none = replay(history, null, 3 * SECOND);
  none.advanceTo(cycle);
  assertSame(none.machine, history.machine, "no change");
});

test("a press that was still held when it was listed ends when the key is released", () => {
  const h = new History(image);
  h.advance(SECOND);
  h.setKeys(1);
  h.advance(SECOND / 4);
  const [press] = presses(h);
  assert.equal(press.up, Infinity);
  h.setKeys(0);
  h.advance(SECOND / 4);
  h.setKeys(1);
  h.advance(SECOND);
  const run = replay(h, { press }, press.down);
  run.advanceTo(h.cycle);
  const list = presses(h);
  assert.equal(list.length, 2);
  const expected = new Machine(image);
  expected.setReset(1); expected.run(2); expected.setReset(0);
  expected.run(list[1].down - 2);
  expected.setKeys(1);
  expected.run(h.cycle - expected.cycle);
  assertSame(run.machine, expected);
});

/** The machine just before an instruction of a kind runs, at a random time. */
function before(isIt) {
  for (;;) {
    const machine = history.stateAt(SECOND + below(history.cycle - 2 * SECOND));
    for (let i = 0; i < 40000; i++) {
      const d = decode(machine.rom[machine.pc >>> 2]);
      if (d.name === "wfi") history.follow(machine, machine.cycle + 16383 - machine.time % 16384);           // sleeps until the tick
      if (isIt(d)) return { cycle: machine.cycle, d };
      machine.run(1);
      machine.setKeys(history.keysAt(machine.cycle));
    }
  }
}

test("one write is left out, or is another one", () => {
  const kinds = [d => d.format === "S", d => d.rd > 0 && d.name === "lw", d => d.rd > 0 && d.name === "add", d => d.rd > 0];
  for (let i = 0; i < 40; i++) {
    const { cycle, d } = before(kinds[i % kinds.length]), end = cycle + below(SECOND), value = d.rd > 0 ? below(100) - 50 : null;
    const without = v => plainRun(end, undefined, { cycle, step(machine) {
      const { regs, ram, toneP } = machine.snapshot();
      machine.run(1);
      machine.regs.set(regs);
      machine.ram.set(ram);
      machine.toneP = toneP;
      if (v !== null) machine.regs[d.rd] = v;
    } });
    const run = replay(history, { skipWriteAt: cycle }, Math.max(FIRST_CYCLE, cycle - below(20000)));
    run.advanceTo(end);
    assertSame(run.machine, without(null), `skip ${d.name} in cycle ${cycle}`);
    if (value === null) continue;
    const other = replay(history, { writeAt: cycle, value }, cycle);
    other.advanceTo(end);
    assertSame(other.machine, without(value), `write in cycle ${cycle}`);
  }
});

test("a branch goes the other way, or to a given place", () => {
  for (let i = 0; i < 30; i++) {
    const { cycle, d } = before(d => d.format === "B"), end = cycle + 1 + below(SECOND), { pc } = history.stateAt(cycle);
    const taken = history.stateAt(cycle + 1).pc, ways = [pc + 4, pc + d.imm];
    assert.ok(ways.includes(taken));
    const run = replay(history, { flipAt: cycle, pc }, cycle);
    run.advanceTo(cycle + 1);
    assert.equal(run.machine.pc, ways.find(w => w !== taken) ?? taken);
    run.advanceTo(end);
    assertSame(run.machine, plainRun(end, undefined, { cycle, step(m) { m.run(1); m.pc = ways.find(w => w !== taken) ?? taken; } }), `flip in cycle ${cycle}`);
    const led = replay(history, { flipAt: cycle, to: pc }, cycle);
    led.advanceTo(cycle + 1);
    assert.equal(led.machine.pc, pc);
    assert.equal(run.missed, 0);
  }
});

test("a change that finds another instruction in its cycle is not made, and counted", () => {
  const { cycle } = before(d => d.format === "S"), { pc } = history.stateAt(cycle);
  const run = replay(history, [{ skipWriteAt: cycle, pc: pc + 4 }], cycle);
  run.advanceTo(cycle + 100);
  assert.equal(run.missed, 1);
  assertSame(run.machine, history.stateAt(cycle + 100));
});

test("what cannot be changed is refused", () => {
  const { cycle } = before(d => d.format === "B"), store = before(d => d.format === "S");
  assert.throws(() => replay(history, { skipWriteAt: cycle }, cycle).advanceTo(cycle + 1), /no write/);
  assert.throws(() => replay(history, { flipAt: store.cycle }, store.cycle).advanceTo(store.cycle + 1), /no conditional branch/);
  assert.throws(() => replay(history, { skipWriteAt: cycle }, cycle + 1), RangeError);
  assert.throws(() => replay(history, { nonsense: 1 }, cycle), /unknown change/);
});

test("a run that ends with a fault says so", () => {
  // Without the press the index stays far outside of the memory.
  const broken = compile("var a words[4]\nvar far = 0x10000000\n\nfun main():\n    while not TIME >> 20:\n        sleep()\n        if KEYS & 1:\n            far = 1\n    a[far] = 1\n    while 1:\n        sleep()\n", { name: "broken" });
  const h = new History(broken);
  h.advance(SECOND / 2);
  h.setKeys(1);
  h.advance(SECOND);
  const [press] = presses(h), run = replay(h, { press }, press.down);
  assert.equal(h.machine.fault, 0);
  assert.equal(run.advanceTo(h.cycle), false);
  assert.equal(run.faulted, true);
});

test("the record knows which bytes were written, and which of them changed", () => {
  const h = new History(image, { snapshotEvery: 200000 });
  for (const [cycle, bits] of history.keyEvents.filter(([c]) => c < 2 * SECOND)) {
    h.advance(cycle - h.cycle);
    h.setKeys(bits);
  }
  h.advance(2 * SECOND - h.cycle);
  for (const [k, snapshot] of h.snapshots.entries()) {
    const machine = h.stateAt(snapshot.cycle), end = h.windowEnd(k), written = new Set(), changed = new Set();
    while (machine.cycle < end) {
      const d = decode(machine.rom[machine.pc >>> 2]), size = { sb: 1, sh: 2, sw: 4 }[d.name];
      if (d.name === "wfi") {
        h.follow(machine, Math.min(end, machine.cycle + 16384 - machine.time % 16384));
        continue;
      }
      const offset = size ? machine.regs[d.rs1] + d.imm - RAM_BASE : -1, old = machine.ram8.slice();
      machine.run(1);
      machine.setKeys(h.keysAt(machine.cycle));
      for (let b = 0; b < size && offset >= 0 && offset < RAM_BYTES; b++) {
        written.add(offset + b);
        if (old[offset + b] !== machine.ram8[offset + b]) changed.add(offset + b);
      }
    }
    const record = h.record(k);
    for (let b = 0; b < RAM_BYTES; b++) assert.deepEqual([hasByte(record.written, b), hasByte(record.changed, b)], [written.has(b), changed.has(b)], `window ${k}, byte ${b}`);
  }
});

test("a changed world as a history of its own", () => {
  const list = presses(history), { cycle } = history;
  for (let i = 0; i < 12; i++) {
    const press = list[below(list.length)], store = before(d => d.format === "S"), branch = before(d => d.format === "B");
    for (const change of [{ press }, { press, instead: below(6) }, { skipWriteAt: store.cycle }, { flipAt: branch.cycle }]) {
      const world = fork(history, change, cycle), from = press === change.press ? press.down : change.skipWriteAt ?? change.flipAt;
      for (const c of [cycle, from + 1 + below(cycle - from - 1)]) {
        const run = replay(history, change, from);
        run.advanceTo(c);
        assertSame(world.stateAt(c), run.machine, `${JSON.stringify(change)}, cycle ${c}`);
      }
    }
    // The key list of the new world has all presses that are over after the change, but not this one.
    const world = fork(history, { press }, cycle), left = presses(world);
    assert.ok(!left.some(p => p.key === press.key && p.down === press.down));
    assert.equal(left.filter(p => p.down > press.down).length, list.filter(p => p.down > press.down).length);
  }
});
