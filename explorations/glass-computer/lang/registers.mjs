// Finds real registers for the virtual ones that generate.mjs uses.
//
// The method is graph colouring. Two values that are needed at the same time get an
// edge between them. Then every value gets a register that none of its neighbours has.
// A value that finds no register lives on the stack instead: it is fetched before every
// use and put back after every change, and everything starts again with that program.
//
// Moves between registers are what an unlucky choice costs. So a value prefers the
// register it is moved to or from, and leaves registers alone that a neighbour prefers.

import { FIRST_VIRTUAL } from "./generate.mjs";
import { A0, A1, A2, A3, A4, A5, isBranch, S0, S1, SP, T0, T1, T2 } from "./target.mjs";

// A function may change these. Its callers know exactly which ones it does change.
const FREE = [A0, A1, A2, A3, A4, A5, T0, T1, T2];
// These have the same value again when a function returns, so it has to save them first.
const KEPT = [S0, S1];
const REGISTERS = [...FREE, ...KEPT];

/** What a call of a function that calls itself may change. */
export const CLOBBERED_BY_ANY_CALL = FREE;

const bit = r => 1 << r;
const TRACKED = REGISTERS.reduce((mask, r) => mask | bit(r), 0);
const isTracked = r => r >= FIRST_VIRTUAL || (TRACKED & bit(r)) !== 0;
const isVirtual = r => r >= FIRST_VIRTUAL;

const LOOP_WEIGHT = 10;                          // a guess: how often a loop runs
const ARRIVAL_WEIGHT = 1.1;                      // if all else is equal, an argument stays where it arrives
const SAVE_COST = 2;                             // instructions to save and restore a kept register

/** The registers an instruction reads. */
const usesOf = ins => ins.uses ?? [ins.rs1, ins.rs2].filter(r => r !== undefined);
/** The registers an instruction changes. */
const defsOf = ins => ins.clobbers ?? (ins.rd === undefined ? [] : [ins.rd]);

/** Does the program never go from this instruction to the one below it? (The compiler
 *  uses jalr only to return.) */
export const stops = ({ op }) => op === "j" || op === "ret" || op === "jalr" || op === "ecall" || op === "ebreak";

/** Cuts code into blocks { start, end, next } that are always run from the first
 *  instruction to the last. next: indices of the blocks that can come after it. */
function blocksOf(code) {
  const starts = code.flatMap((ins, i) => {
    const before = code[i - 1];
    return !before || ins.op === "label" || stops(before) || isBranch(before.op) ? [i] : [];
  });
  const blocks = starts.map((start, b) => ({ start, end: starts[b + 1] ?? code.length, next: [] }));
  const at = new Map();
  blocks.forEach(({ start }, b) => { if (code[start].op === "label") at.set(code[start].label, b); });
  blocks.forEach((block, b) => {
    const last = code[block.end - 1];
    if (last.op === "j" || isBranch(last.op)) block.next.push(at.get(last.label));
    if (!stops(last) && b + 1 < blocks.length) block.next.push(b + 1);
  });
  return blocks;
}

// ---- sets of registers, one bit each

const setBit = (set, r) => { set[r >>> 5] |= 1 << (r & 31); };
const clearBit = (set, r) => { set[r >>> 5] &= ~(1 << (r & 31)); };
const hasBit = (set, r) => (set[r >>> 5] >>> (r & 31) & 1) === 1;
function forEachBit(set, work) {
  for (let w = 0; w < set.length; w++) {
    for (let rest = set[w]; rest !== 0; rest &= rest - 1) work(32 * w + 31 - Math.clz32(rest & -rest));
  }
}

/** For every block, the registers whose value is still needed at its end. */
function liveAtEnds(code, blocks, registers) {
  const empty = () => new Uint32Array(Math.ceil(registers / 32));
  const facts = blocks.map(({ start, end }) => {
    const needs = empty(), makes = empty();      // read before written in this block; written
    for (let i = end - 1; i >= start; i--) {
      for (const r of defsOf(code[i])) if (isTracked(r)) { setBit(makes, r); clearBit(needs, r); }
      for (const r of usesOf(code[i])) if (isTracked(r)) setBit(needs, r);
    }
    return { needs, makes, atStart: needs.slice(), atEnd: empty() };
  });
  for (let changed = true; changed;) {
    changed = false;
    for (let b = blocks.length - 1; b >= 0; b--) {
      const { needs, makes, atStart, atEnd } = facts[b];
      for (let w = 0; w < atEnd.length; w++) {
        for (const n of blocks[b].next) atEnd[w] |= facts[n].atStart[w];
        const start = (needs[w] | atEnd[w] & ~makes[w]) >>> 0;
        if (start !== atStart[w]) {
          atStart[w] = start;
          changed = true;
        }
      }
    }
  }
  return facts.map(f => f.atEnd);
}

/** Everything the colouring needs to know about every virtual register. */
function analyse(code, count) {
  const nodes = Array.from({ length: count }, () => ({
    neighbours: new Set(),                       // virtual registers (numbered from 0) that need another register
    taken: 0,                                    // real registers it cannot have, as bits
    moves: [],                                   // { other, weight }: values it is moved to or from
    wishes: new Float64Array(FIRST_VIRTUAL),     // how much each real register would save
    cost: 0,                                     // extra instructions if it lives on the stack, weighted by loops
    defs: [], uses: [],                          // where it is written and read
  }));
  const node = r => nodes[r - FIRST_VIRTUAL];
  const connect = (a, b) => {
    if (isVirtual(a) && isVirtual(b)) {
      node(a).neighbours.add(b - FIRST_VIRTUAL);
      node(b).neighbours.add(a - FIRST_VIRTUAL);
    } else if (isVirtual(a)) node(a).taken |= bit(b);
    else if (isVirtual(b)) node(b).taken |= bit(a);
  };

  const blocks = blocksOf(code);
  const ends = liveAtEnds(code, blocks, FIRST_VIRTUAL + count);
  blocks.forEach(({ start, end }, b) => {
    const live = ends[b].slice();                // the registers needed after instruction i
    for (let i = end - 1; i >= start; i--) {
      const ins = code[i], weight = LOOP_WEIGHT ** (ins.depth ?? 0);
      const isMove = ins.op === "mv" && isTracked(ins.rs1);
      for (const d of defsOf(ins)) {
        if (!isTracked(d)) continue;
        // After a move both sides have the same value, so they may share a register.
        forEachBit(live, r => { if (r !== d && !(isMove && r === ins.rs1)) connect(d, r); });
      }
      if (isMove && ins.keep && ins.rd !== ins.rs1) connect(ins.rd, ins.rs1);
      if (isMove && !ins.keep) {
        for (const [a, b] of [[ins.rd, ins.rs1], [ins.rs1, ins.rd]]) {
          if (!isVirtual(a)) continue;
          if (isVirtual(b)) node(a).moves.push({ other: b - FIRST_VIRTUAL, weight });
          else node(a).wishes[b] += ins.role === "frame" ? ARRIVAL_WEIGHT : weight;
        }
      }
      for (const d of defsOf(ins)) {
        if (!isTracked(d)) continue;
        clearBit(live, d);
        if (isVirtual(d)) {
          node(d).defs.push(i);
          // An argument that arrives in a register is stored instead of moved, which costs nothing extra.
          if (!(ins.role === "frame" && ins.op === "mv")) node(d).cost += weight;
        }
      }
      for (const u of new Set(usesOf(ins))) {
        if (!isTracked(u)) continue;
        setBit(live, u);
        if (isVirtual(u)) {
          node(u).uses.push(i);
          node(u).cost += weight;
        }
      }
    }
  });

  // Wishes travel along moves: if x is moved to y, and y should be in a0, so should x.
  const STEPS = 3, FADING = 0.5;
  for (let step = 0; step < STEPS; step++) {
    for (const { moves, wishes } of nodes) {
      for (const { other } of moves) {
        for (const r of REGISTERS) wishes[r] = Math.max(wishes[r], FADING * nodes[other].wishes[r]);
      }
    }
  }
  return nodes;
}

/** Gives every virtual register a real one. Returns { colours, homeless }: homeless
 *  are the ones that have to live on the stack. */
function colour(nodes, code, symbols, pinned, keptCost) {
  // A value that is read right after it is written gains nothing from the stack.
  const mustStay = nodes.map((n, v) => pinned.has(v) || (n.defs.length === 1 && n.uses.every(i => i === n.defs[0] + 1)));
  // A constant needs no place on the stack, it can be made again before every use.
  const costs = nodes.map((n, v) => {
    const constant = constantOf(n, v, code, symbols);
    return constant === null ? n.cost : n.cost - 2 * LOOP_WEIGHT ** constant.depth;
  });

  // Take the values away one by one, first those with few neighbours: whatever the
  // others get, a register will be left. If there is none, take the one that is
  // cheapest on the stack and hope. Then give out registers in the opposite order.
  const count = bits => { let n = 0; for (; bits; bits &= bits - 1) n++; return n; };
  const waiting = nodes.flatMap((n, v) => n.defs.length + n.uses.length > 0 ? [v] : []).sort((a, b) => costs[a] - costs[b]);
  const degree = nodes.map(n => n.neighbours.size + count(n.taken));
  const price = v => mustStay[v] ? Infinity : costs[v] / degree[v];
  const order = [];
  while (waiting.length > 0) {
    let next = waiting.findIndex(v => degree[v] < REGISTERS.length);
    if (next < 0) next = waiting.reduce((best, v, i) => price(v) < price(waiting[best]) ? i : best, 0);
    const [v] = waiting.splice(next, 1);
    order.push(v);
    for (const n of nodes[v].neighbours) degree[n]--;
  }

  const colours = new Array(nodes.length).fill(null), homeless = [];
  let used = code.reduce((mask, ins) => (ins.clobbers ?? []).reduce((m, r) => m | bit(r), mask), 0);
  for (const v of order.reverse()) {
    const { neighbours, moves, wishes } = nodes[v];
    let taken = nodes[v].taken;
    for (const n of neighbours) if (colours[n] !== null) taken |= bit(colours[n]);
    const open = REGISTERS.filter(r => !(taken & bit(r)));
    // A kept register must be saved before its first use. The stack may be cheaper.
    const paid = open.filter(r => FREE.includes(r) || used & bit(r) || keptCost === 0);
    const choices = paid.length > 0 || (!mustStay[v] && costs[v] < keptCost) ? paid : open;
    if (choices.length === 0) {
      if (mustStay[v]) throw new Error("register allocation failed: a value that cannot live on the stack found no register");
      homeless.push(v);
      continue;
    }
    // What is won if v gets r. A neighbour loses its wish for r then, if it could still have r.
    const score = r => {
      let sum = wishes[r];
      for (const n of neighbours) if (colours[n] === null && !(nodes[n].taken & bit(r))) sum -= nodes[n].wishes[r];
      return sum;
    };
    // With equal scores a register that is in use already is better: callers can keep more in the others.
    const rank = r => (used & bit(r) ? 0 : REGISTERS.length) + REGISTERS.indexOf(r);
    const best = choices.map(r => ({ r, score: score(r), rank: rank(r) })).sort((a, b) => b.score - a.score || a.rank - b.rank)[0].r;
    colours[v] = best;
    used |= bit(best);
    for (const { other, weight } of moves) nodes[other].wishes[best] += weight;
  }
  return { colours, homeless };
}

/** The li instruction that makes this value, if it is always the same constant and no
 *  variable of the program; else null. */
function constantOf({ defs }, v, code, symbols) {
  return defs.length === 1 && symbols[v] === null && code[defs[0]].op === "li" ? code[defs[0]] : null;
}

/** Moves values to the stack. Returns the new code; new virtual registers are pinned. */
function moveToStack(code, homeless, nodes, symbols, pinned, slots) {
  const constants = new Map(), slotOf = new Map(), users = [];
  for (const v of homeless) {
    const constant = constantOf(nodes[v], v, code, symbols);
    if (constant) {
      constants.set(v, constant);
      continue;
    }
    let k = 0;                                   // values that are not needed at the same time can share a slot
    while (users[k]?.some(u => nodes[u].neighbours.has(v))) k++;
    (users[k] ??= []).push(v);
    slotOf.set(v, slots.count + k);
  }
  slots.count += users.length;

  const result = [];
  const fresh = () => {
    pinned.add(symbols.length);
    symbols.push(null);
    return FIRST_VIRTUAL + symbols.length - 1;
  };
  for (const ins of code) {
    const { line, stmt, role, depth } = ins, origin = { line, stmt, role, depth };
    if (ins.rd !== undefined && constants.has(ins.rd - FIRST_VIRTUAL)) continue;
    const moved = r => r !== undefined && (slotOf.has(r - FIRST_VIRTUAL) || constants.has(r - FIRST_VIRTUAL));
    const fetch = (rd, r) => {
      const constant = constants.get(r - FIRST_VIRTUAL);
      result.push(constant ? { ...origin, op: "li", rd, imm: constant.imm } : { ...origin, op: "lw", rd, rs1: SP, slot: slotOf.get(r - FIRST_VIRTUAL) });
      return rd;
    };
    const put = (rs2, r) => {
      const v = r - FIRST_VIRTUAL;
      result.push({ ...origin, op: "sw", rs2, rs1: SP, slot: slotOf.get(v), ...(symbols[v] && { sets: symbols[v] }) });
    };

    if (ins.op === "mv" && moved(ins.rd)) {
      const slot = slotOf.get(ins.rd - FIRST_VIRTUAL), symbol = symbols[ins.rd - FIRST_VIRTUAL];
      if (slot !== slotOf.get(ins.rs1 - FIRST_VIRTUAL)) put(moved(ins.rs1) ? fetch(fresh(), ins.rs1) : ins.rs1, ins.rd);
      else if (symbol) result.push({ op: "nothing", slot, sets: symbol });
    } else if (ins.op === "mv" && moved(ins.rs1)) {
      fetch(ins.rd, ins.rs1);
    } else {
      const changed = { ...ins };
      if (moved(ins.rs1)) changed.rs1 = fetch(fresh(), ins.rs1);
      if (moved(ins.rs2)) changed.rs2 = ins.rs2 === ins.rs1 ? changed.rs1 : fetch(fresh(), ins.rs2);
      if (moved(ins.rd)) changed.rd = fresh();
      result.push(changed);
      if (moved(ins.rd)) put(changed.rd, ins.rd);
    }
  }
  return result;
}

/** code, symbols: as generate.mjs returns them. keeps: must the function leave the kept
 *  registers as they are?
 *
 *  Returns { code, slots, saved, changed }: the code with real registers, the number of
 *  stack slots, the kept registers it uses, and all registers it changes. New in the
 *  code: loads and stores with a slot instead of imm, sets on every instruction that
 *  gives a local variable its value, and the op "nothing" (with rd or slot) where a move
 *  was not needed but a variable has its value from here on. */
export function allocate(code, symbols, { keeps }) {
  symbols = [...symbols];
  const pinned = new Set(), slots = { count: 0 };
  let nodes, colours, homeless;
  for (;;) {
    nodes = analyse(code, symbols.length);
    ({ colours, homeless } = colour(nodes, code, symbols, pinned, keeps ? SAVE_COST : 0));
    if (homeless.length === 0) break;
    code = moveToStack(code, homeless, nodes, symbols, pinned, slots);
  }

  const real = r => isVirtual(r ?? 0) ? colours[r - FIRST_VIRTUAL] : r;
  const result = [];
  for (const ins of code) {
    const { rd, rs1, rs2, ...rest } = ins;
    const symbol = isVirtual(rd ?? 0) ? symbols[rd - FIRST_VIRTUAL] : null;
    const done = { ...rest };
    if (rd !== undefined) done.rd = real(rd);
    if (rs1 !== undefined) done.rs1 = real(rs1);
    if (rs2 !== undefined) done.rs2 = real(rs2);
    if (symbol) done.sets = symbol;
    if (ins.op === "mv" && done.rd === done.rs1 && !ins.keep) {
      if (symbol) result.push({ op: "nothing", rd: done.rd, sets: symbol });
      continue;
    }
    result.push(done);
  }
  const changed = new Set(result.filter(ins => ins.op !== "nothing").flatMap(defsOf).filter(isTracked));
  return { code: result, slots: slots.count, saved: keeps ? KEPT.filter(r => changed.has(r)) : [], changed };
}

/** Where the local variables are. Returns for every instruction the list of variables
 *  that can be read when it is about to run: [{ symbol, reg } or { symbol, slot }].
 *
 *  A variable can be read from the instruction that sets it until something else is put
 *  into its place or its loop ends, and only if that is so on every way that leads here. */
export function findVariables(code) {
  const places = new Map();                      // variable -> { reg } or { slot }
  for (const ins of code) if (ins.sets) places.set(ins.sets, ins.rd === undefined ? { slot: ins.slot } : { reg: ins.rd });
  const available = code.map(() => []);
  if (places.size === 0) return available;

  const before = code.map(() => []);             // the instructions that can run directly before each one
  const labels = new Map(code.flatMap((ins, i) => ins.op === "label" ? [[ins.label, i]] : []));
  code.forEach((ins, i) => {
    if (ins.op === "j" || isBranch(ins.op)) before[labels.get(ins.label)].push(i);
    if (!stops(ins) && i + 1 < code.length) before[i + 1].push(i);
  });

  for (const [symbol, place] of places) {
    const overwrites = ins => {
      if (ins.op === "nothing") return ins.ends === symbol;       // the register keeps its value
      if (place.reg !== undefined) return defsOf(ins).includes(place.reg);
      return (ins.op === "sw" && ins.slot === place.slot) || (ins.rd === SP);
    };
    // Start by believing it is available everywhere except at the start, and correct that.
    const after = code.map(() => true);
    const isAvailable = i => i > 0 && before[i].length > 0 && before[i].every(p => after[p]);
    for (let changed = true; changed;) {
      changed = false;
      code.forEach((ins, i) => {
        const now = ins.sets === symbol || (isAvailable(i) && !overwrites(ins));
        if (now !== after[i]) {
          after[i] = now;
          changed = true;
        }
      });
    }
    code.forEach((_, i) => { if (isAvailable(i)) available[i].push({ symbol, ...place }); });
  }
  return available;
}
