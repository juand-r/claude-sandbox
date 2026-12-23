// why/gates.mjs: is what it finds enough to decide the bit?
//
//     node --test tests/why/gates.test.mjs
//
// Two checks that have nothing in common. prove() goes through an answer net by net and
// knows only the rule of the transistors; what is not in the answer may have any value.
// scrambled() lets engine G work out the target again, with random values in all bits of
// the state that the answer does not name.
import assert from "node:assert/strict";
import { test } from "node:test";
import { GND, VDD } from "../../why/wires.mjs";
import { reasons } from "../../why/gates.mjs";
import { makeCases } from "../hw/lockstep.mjs";
import { awake, chipWith, fuzzed } from "./chip.mjs";
import { playedAtRandom, program, randomFrom } from "./play.mjs";

const pick = (list, random) => list[Math.floor(random() * list.length)];

/** Shows for every net of an answer, from the ends on, that it must have its value because
 *  of the nets before it. Throws if one of them could be different. */
export function prove(wires, { nets, ends }) {
  const { circuit } = wires, known = new Map();                                   // "net" or "net'" -> { value, strength }
  const key = (net, late) => late && wires.moves(net) ? `${net}'` : `${net}`;
  const { touchFrom, touch, gate, source, drain, isP, strength } = circuit;
  nets.forEach(({ net, late, value, depth, needs }, i) => {
    const name = `${circuit.name(net)}${late ? " after the edge" : ""}`;
    if (depth === 0) {
      assert.ok(circuit.bitAt(net), `${name} is an end, but holds no bit of the state`);
      known.set(key(net, late), { value, strength: 3 });
      return;
    }
    assert.ok(needs.every(n => n < i && nets[n].depth < depth), `${name} needs something that comes later`);
    // Is a transistor on? null if that is not known.
    const isOn = t => {
      const v = gate[t] <= VDD ? gate[t] : known.get(key(gate[t], late))?.value;
      return v === undefined ? null : v !== isP[t];
    };
    // The hardest pull towards a supply: isSure counts only transistors that are on for
    // certain, otherwise all that could be on.
    const pull = (at, side, isSure, path) => {
      let best = 0;
      for (let k = touchFrom[at]; k < touchFrom[at + 1]; k++) {
        const t = touch[k], on = isOn(t), other = source[t] === at ? drain[t] : source[t];
        if (on === false || on === null && isSure || path.includes(other)) continue;
        const line = known.get(key(other, late));
        const there = other === GND || other === VDD ? (other === side ? 3 : 0) : line ? (line.value === side ? line.strength : 0) : pull(other, side, isSure, [...path, other]);
        best = Math.max(best, Math.min(strength[t], there));
      }
      return best;
    };
    const sure = pull(net, value, true, [net]), against = pull(net, 1 - value, false, [net]);
    if (sure <= against) throw new NotForced(`${name} = ${value} does not follow: pulled ${sure}, against it up to ${against}`);
    known.set(key(net, late), { value, strength: sure });
  });
  assert.equal(ends.length, nets.filter(n => n.depth === 0).length);
}
class NotForced extends Error {}

/** Puts random values into all bits of the state that are not among the ends. */
function scramble(wires, ends, random) {
  const { state, regs, ram, circuit } = wires, word = () => Math.floor(random() * 2 ** 32), names = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];
  const widths = names.map(n => 1 + Math.max(...circuit.states.filter(s => s.name === n).map(s => s.bit)));
  for (let i = 0; i < state.length; i++) state[i] = word() % 2 ** widths[i];
  state[0] &= ~3;                                            // pc has no bits 0 and 1
  for (let r = 1; r < regs.length; r++) regs[r] = word();
  for (let i = 0; i < ram.length; i++) ram[i] = word();
  let keys = word() & 63, reset = word() & 1;
  const set = (list, i, bit, value) => { list[i] = list[i] & ~(1 << bit) | value << bit; };
  for (const { kind, name, register, address, bit, holds } of ends) {
    if (kind === "register") set(regs, register, bit, holds);
    else if (kind === "ram") set(ram, address - 0x20000 >>> 2, 8 * (address & 3) + bit, holds);
    else if (kind === "flipflop") set(state, names.indexOf(name), bit, holds);
    else if (name === "reset") reset = holds;
    else if (name !== "clk") keys = keys & ~(1 << Number(name[4])) | holds << Number(name[4]);
  }
  wires.g.g_set_reset(reset);
  wires.g.g_set_keys(keys);
}

/** The value of a target with the state that now stands in engine G. */
function evaluate(wires, { net, late, ram, register, flipflop, bit }) {
  const names = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"], { g, circuit } = wires;
  if (net !== undefined) {
    wires.settle();
    return (late ? wires.edge() : wires.values)[net];
  }
  g.g_settle();
  g.g_step(1);
  if (ram !== undefined) return wires.ram[(ram - 0x20000 >>> 2) + (bit >>> 5)] >>> (bit & 31) & 1;
  return (register !== undefined ? wires.regs[register] : wires.state[names.indexOf(flipflop)]) >>> bit & 1;
}

/** Bits that the present cycle writes, and nets of the chip. */
function randomTargets(wires, random) {
  const { circuit, values } = wires, { ram, registers, states, clocked } = circuit, targets = [];
  const columns = Array.from({ length: ram.cols }, (_, c) => c).filter(c => wires.writes(c));
  if (columns.length > 0) {
    const at = wires.openRow * ram.cols + pick(columns, random);
    targets.push({ ram: 0x20000 + (at >>> 5) * 4, bit: at & 31 });
  }
  const written = registers.filter(r => wires.edge()[r.line] === 1);
  if (written.length > 0) targets.push((({ register, bit }) => ({ register, bit }))(pick(written, random)));
  const { name, bit } = pick(states, random);
  targets.push({ flipflop: name, bit });
  // A net between the gates, one inside a gate, one of a memory block (but not one of the
  // many cells), and one just after the edge. Nodes that are cut off have no reason.
  const net = (from, to, list = values) => { for (;;) { const n = from + Math.floor(random() * (to - from)); if (list[n] !== 2) return n; } };
  targets.push({ net: net(2, circuit.netlist.nets.length) }, { net: net(circuit.netlist.nets.length, circuit.cellNet.at(-1)) });
  const block = pick(circuit.blocks, random);
  targets.push({ net: net(block.net, block.net + block.rows * block.row.nodes.length + block.cols * block.col.nodes.length) });
  // A register bit that is not written is its own reason. This is not to be tested: with
  // another state it could be written.
  const closed = n => {
    const inside = /^regs\.x(\d+)\[/.exec(circuit.name(n));
    return inside !== null && !written.some(r => r.register === Number(inside[1]));
  };
  for (;;) {
    const n = pick(clocked, random);
    if (wires.edge()[n] !== 2 && !closed(n)) return [...targets, { net: n, late: true }];
  }
}

const kindOf = t => t.net !== undefined ? (t.late ? "net after the edge" : "net") : t.ram !== undefined ? "RAM bit" : t.register !== undefined ? "register bit" : "flip-flop";

/** Asks for the reasons of random targets in these machines and checks the answers. */
function check(wires, machines, random, count) {
  for (const machine of machines) {
    wires.load(machine);
    for (const target of randomTargets(wires, random)) {
      wires.load(machine);
      const answer = reasons(wires, [target]), { value } = answer.nets.at(-1);
      const where = `cycle ${machine.cycle}, ${JSON.stringify(target)} = ${value}`;
      assert.doesNotThrow(() => prove(wires, answer), where);
      for (let i = 0; i < (target.net === undefined ? 10 : 2); i++) {
        scramble(wires, answer.ends, random);
        assert.equal(evaluate(wires, target), value, `${where} with random values in the rest`);
      }
      const kind = kindOf(target);
      count[kind] = (count[kind] ?? 0) + 1;
    }
  }
}

test("the reasons are enough, in a game", { timeout: 300_000 }, t => {
  const history = playedAtRandom(program("tests/why/squares.pane"), 20, 4), random = randomFrom(11), count = {};
  check(chipWith(history.image), Array.from({ length: 100 }, () => awake(history, random)), random, count);
  t.diagnostic(JSON.stringify(count));
});

test("the reasons are enough, for all kinds of instructions in random states", { timeout: 300_000 }, t => {
  const random = randomFrom(12), count = {};
  for (const c of makeCases(21, 0, 1, 1).slice(-1)) {
    const cycles = Array.from({ length: 150 }, () => Math.floor(random() * c.cycles));
    check(chipWith(c), cycles.map(k => fuzzed(c, k)), random, count);
  }
  t.diagnostic(JSON.stringify(count));
});
