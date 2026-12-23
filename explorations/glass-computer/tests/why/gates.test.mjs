// why/gates.mjs: is what it finds enough to decide the bit?
//
//     node --test tests/why/gates.test.mjs
//
// Two checks that have nothing in common. prove() goes through an answer net by net and
// knows only the rule of the transistors; what is not in the answer may have any value.
// scramble() and evaluate() let engine G work out the target again, with random values in
// all bits of the state that the answer does not name.
import assert from "node:assert/strict";
import { test } from "node:test";
import { reasons } from "../../why/gates.mjs";
import { makeCases } from "../hw/lockstep.mjs";
import { awake, chipWith, fuzzed } from "./chip.mjs";
import { GAMES, playedAtRandom, program, randomFrom } from "./play.mjs";
import { NotForced, prove } from "./prove.mjs";

const RAM = 0x20000, STATE = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];
const pick = (list, random) => list[Math.floor(random() * list.length)];
const upTo = n => Array.from({ length: n }, (_, i) => i);

/** Puts random values into all bits of the state that are not among the ends. */
function scramble(wires, ends, random) {
  const { state, regs, ram, circuit } = wires, word = () => Math.floor(random() * 2 ** 32);
  STATE.forEach((name, i) => {
    const width = 1 + Math.max(...circuit.states.filter(s => s.name === name).map(s => s.bit));
    state[i] = word() % 2 ** width;
  });
  state[0] &= ~3;                                            // pc has no bits 0 and 1
  for (let r = 1; r < regs.length; r++) regs[r] = word();
  for (let i = 0; i < ram.length; i++) ram[i] = word();
  let keys = word() & 63, reset = word() & 1;
  const set = (list, i, bit, value) => { list[i] = list[i] & ~(1 << bit) | value << bit; };
  for (const { kind, name, register, address, bit, holds } of ends) {
    if (kind === "register") set(regs, register, bit, holds);
    else if (kind === "ram") set(ram, address - RAM >>> 2, 8 * (address & 3) + bit, holds);
    else if (kind === "flipflop") set(state, STATE.indexOf(name), bit, holds);
    else if (name === "reset") reset = holds;
    else if (name !== "clk") keys = keys & ~(1 << Number(name[4])) | holds << Number(name[4]);
  }
  wires.g.g_set_reset(reset);
  wires.g.g_set_keys(keys);
}

/** The value of a target with the state that now stands in engine G. */
function evaluate(wires, { net, late, ram, register, flipflop, bit }) {
  const { g } = wires;
  if (net !== undefined) {
    wires.settle();
    return (late ? wires.edge() : wires.values)[net];
  }
  g.g_settle();
  g.g_step(1);
  if (ram !== undefined) return wires.ram[(ram - RAM >>> 2) + (bit >>> 5)] >>> (bit & 31) & 1;
  return (register !== undefined ? wires.regs[register] : wires.state[STATE.indexOf(flipflop)]) >>> bit & 1;
}

/** A bit of the RAM that the present cycle writes, or undefined. */
function storedBit(wires, random) {
  const { cols } = wires.circuit.ram, columns = upTo(cols).filter(c => wires.writes(c));
  if (columns.length === 0) return undefined;
  const at = wires.openRow * cols + pick(columns, random);
  return { ram: RAM + (at >>> 5) * 4, bit: at & 31 };
}

/** One target of every kind. */
function randomTargets(wires, random) {
  const { circuit, values } = wires, { registers, states, clocked } = circuit, stored = storedBit(wires, random);
  const written = registers.filter(r => wires.edge()[r.line] === 1), targets = stored ? [stored] : [];
  if (written.length > 0) targets.push((({ register, bit }) => ({ register, bit }))(pick(written, random)));
  targets.push((({ name, bit }) => ({ flipflop: name, bit }))(pick(states, random)));
  // A net between the gates, one inside a gate, one of a memory block (but not one of the
  // many cells), and one just after the edge. Nodes that are cut off have no reason.
  const FLOATING = 2, block = pick(circuit.blocks, random), lines = block.rows * block.row.nodes.length + block.cols * block.col.nodes.length;
  for (const [from, to] of [[2, circuit.cellNet[0]], [circuit.cellNet[0], circuit.cellNet.at(-1)], [block.net, block.net + lines]]) {
    let net;
    do net = from + Math.floor(random() * (to - from)); while (values[net] === FLOATING);
    targets.push({ net });
  }
  // A register bit that is not written is its own reason. This is not to be tested: with
  // another state it could be written.
  const isClosed = n => {
    const inside = /^regs\.x(\d+)\[/.exec(circuit.name(n));
    return inside !== null && !written.some(r => r.register === Number(inside[1]));
  };
  let net;
  do net = pick(clocked, random); while (wires.edge()[net] === FLOATING || isClosed(net));
  return [...targets, { net, late: true }];
}

const kindOf = t => t.net !== undefined ? (t.late ? "net after the edge" : "net") : t.ram !== undefined ? "RAM bit" : t.register !== undefined ? "register bit" : "flip-flop";

/** Asks for the reasons of these targets in the cycle that is loaded, and checks them. */
function check(wires, targets, random, count) {
  const answers = targets.map(target => reasons(wires, [target]));
  answers.forEach(answer => prove(wires, answer));
  targets.forEach((target, k) => {
    const { nets, ends } = answers[k], { value } = nets.at(-1);
    for (let i = 0; i < (target.net === undefined ? 10 : 2); i++) {
      scramble(wires, ends, random);
      assert.equal(evaluate(wires, target), value, `cycle ${wires.cycle}, ${JSON.stringify(target)} = ${value}, with random values in the rest`);
    }
    count[kindOf(target)] = (count[kindOf(target)] ?? 0) + 1;
  });
}

const games = GAMES.map((file, i) => {
  const history = playedAtRandom(program(file), 20, 4 + i);
  return { file, history, game: chipWith(history.image) };
});
const [{ history, game }] = games;                             // one is enough for the slow tests

/** A random cycle of a game in which something is written into the RAM. */
function atStore(random, played = history) {
  for (;;) {
    const machine = awake(played, random);
    for (let i = 0; i < 1000; i++, machine.step()) if (/^s[bhw]/.test(played.image.asm[machine.pc / 4])) return machine;
  }
}

test("the reasons are enough: bits that a game stores", { timeout: 300_000 }, t => {
  const random = randomFrom(10);
  for (const { file, history, game } of games) {
    const count = {};
    for (let i = 0; i < 1000 / games.length; i++) {
      game.load(atStore(random, history));
      const target = storedBit(game, random);
      if (target) check(game, [target], random, count);       // there is none if the store was to TONE
    }
    t.diagnostic(`${file}: ${JSON.stringify(count)}`);
  }
});

test("the reasons are enough: any bit and any net, in a game", { timeout: 300_000 }, t => {
  const random = randomFrom(11);
  for (const { file, history, game } of games) {
    const count = {};
    for (let i = 0; i < 120 / games.length; i++) check(game.load(awake(history, random)), randomTargets(game, random), random, count);
    t.diagnostic(`${file}: ${JSON.stringify(count)}`);
  }
});

test("the reasons are enough: any bit and any net, all kinds of instructions in random states", { timeout: 300_000 }, t => {
  const random = randomFrom(12), count = {}, c = makeCases(21, 0, 1, 1).at(-1), wires = chipWith(c);
  for (let i = 0; i < 150; i++) check(wires.load(fuzzed(c, Math.floor(random() * c.cycles))), randomTargets(wires, random), random, count);
  t.diagnostic(JSON.stringify(count));
});

test("no good reason is superfluous: without it the proof fails", t => {
  const random = randomFrom(13);
  let all = 0;
  for (let i = 0; i < 4; i++) {
    game.load(atStore(random));
    const { nets } = reasons(game, [storedBit(game, random)]);
    // Not the lines inside the memories: prove() can look through them to what lies behind.
    nets.forEach((net, n) => {
      if (net.quiet || game.circuit.inBlock(net.net) || n % 5 !== i) return;          // every fifth, to save time
      const without = nets.map((other, k) => k === n ? { ...other, missing: true } : other);
      assert.throws(() => prove(game, { nets: without }), NotForced, `${game.circuit.name(net.net)} was not needed`);
      all++;
    });
  }
  t.diagnostic(`${all} nets`);
  assert.ok(all > 500);
});

test("the ends matter: turning one round can change the bit", t => {
  const random = randomFrom(14);
  let changed = 0, all = 0;
  for (let i = 0; i < 20; i++) {
    const machine = atStore(random);
    game.load(machine);
    const target = storedBit(game, random), { nets, ends } = reasons(game, [target]), { value } = nets.at(-1);
    for (const end of ends.filter(e => e.name !== "clk" && e.places.some(i => !nets[i].quiet))) {
      all++;
      for (let tries = 0; tries < 12; tries++) {               // a store that goes elsewhere leaves the old bit, which is random
        scramble(game, ends.map(e => e === end ? { ...e, holds: 1 - e.holds } : e), random);
        if (evaluate(game, target) !== value) { changed++; break; }
      }
    }
  }
  // With 12 tries a store that goes elsewhere is missed once in 4096 ends.
  t.diagnostic(`${changed} of ${all} ends`);
  assert.ok(changed > 0.99 * all, `only ${changed} of ${all} ends could change the bit`);
});

test("the place alone decides which cell is written, the value alone what is written", () => {
  const random = randomFrom(15);
  for (let i = 0; i < 60; i++) {
    game.load(atStore(random));
    const target = storedBit(game, random), { nets, ends } = reasons(game, [target]), { value } = nets.at(-1);
    const { openRow } = game, column = target.bit + 8 * (target.ram - RAM) - openRow * 256, data = game.circuit.ram.pins[`d[${target.bit & 31}]`];
    const only = role => ends.filter(({ places }) => places.some(i => [role, "both"].includes(nets[i].role)));
    for (let k = 0; k < 5; k++) {
      scramble(game, only("place"), random);
      game.settle();
      assert.ok(game.openRow === openRow && game.writes(column), "with other data the same cell is written");
      scramble(game, only("value"), random);
      game.settle();
      assert.equal(game.values[data], value, "at another place the same bit would be written");
    }
  }
});

test("what is called fixed is the same every time the instruction runs", () => {
  const random = randomFrom(16);
  for (let i = 0; i < 15; i++) {
    const machine = atStore(random), { pc } = machine;
    game.load(machine);
    const { nets } = reasons(game, [storedBit(game, random)]), fixed = nets.filter(n => n.fixed);
    assert.ok(fixed.length > 100 && fixed.length < nets.length);
    let again = 0;
    for (let tries = 0; tries < 200 && again < 5; tries++) {
      const other = awake(history, random);
      for (let k = 0; k < 2000 && other.pc !== pc; k++) other.step();
      if (other.pc !== pc) continue;
      game.load(other);
      again++;
      for (const { net, late, value } of fixed) assert.equal((late ? game.edge() : game.values)[net], value, `${game.circuit.name(net)} in cycle ${other.cycle}`);
    }
    assert.ok(again > 0);
  }
});
