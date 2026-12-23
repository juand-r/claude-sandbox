// why/graph.mjs and why/program.mjs: who depends on whom.
//
//   node --test tests/why/graph.test.mjs
//   PROGRAMS=40 FIRST=100 node --test tests/why/graph.test.mjs      more of them, others
//
// The graph is compared with reference.mjs, which steps through a whole run and writes
// everything down, and with an experiment: a written value is changed, and it is seen which
// statements come to another result. The material are random programs with random keys, and
// a stretch of every game.

import assert from "node:assert/strict";
import test from "node:test";
import { decode, KEYS, RAM_BASE, RAM_BYTES, TABLE_BASE, TABLE_BYTES, TIME, TONE } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { BEFORE, FROM_KEYS, FROM_TABLE, FROM_TIME, graphOf, NONE } from "../../why/graph.mjs";
import { History } from "../../why/history.mjs";
import { programOf } from "../../why/program.mjs";
import { randomProgram } from "../lang/programs.mjs";
import { eachStore } from "./plain.mjs";
import { again, GAMES, played, randomFrom, randomHistory } from "./play.mjs";
import { Reference } from "./reference.mjs";

const PROGRAMS = Number(process.env.PROGRAMS ?? 10), FIRST = Number(process.env.FIRST ?? 0);
const REGISTERS = 16, RAM_PLACES = REGISTERS + RAM_BYTES;           // places as in reference.mjs
const TESTS = new Set(["if", "elif", "while", "for"]);
const ALL = -1, NO_STATEMENT = -1;
const bitsOf = size => size === 4 ? ALL : 2 ** (8 * size) - 1;

/** The ids of all instructions of a history, in order, and the way back: id -> place in that list. */
function idsOf(graph, history) {
  const ids = [];
  for (let id = graph.lastBefore(history.cycle); id !== null; id = graph.previous(id)) ids.push(id);
  ids.reverse();
  return { ids, entryOf: new Map(ids.map((id, e) => [id, e])) };
}

const runs = [
  ...Array.from({ length: PROGRAMS }, (_, i) => [`random program ${FIRST + i}`, randomHistory(FIRST + i)]),
  ...GAMES.map(file => [file, again(played(file, 1.5, 5), 20011)]),        // a window ends in every tick or so, and in every part of the work
].map(([name, history]) => {
  const graph = graphOf(history);
  return { name, history, graph, ...idsOf(graph, history), reference: new Reference(history) };
});

/** Does an instruction belong to the block of a statement? */
function isInside(debug, at, s) {
  let i = debug.stmts[debug.stmt[at]]?.parent ?? -1;
  while (i !== -1 && i !== s) i = debug.stmts[i].parent;
  return i === s;
}

test("statements, calls, and the tests that let a statement run", () => {
  let instances = 0, open = 0;
  for (const { name, history, reference } of runs) {
    const { entries, debug, code, isStart } = reference;
    for (const h of [history, again(history, 2 ** 20)]) {
      const graph = graphOf(h), { ids, entryOf } = idsOf(graph, h);
      assert.equal(ids.length, entries.length, name);
      entries.forEach(({ cycle, at }, e) => assert.deepEqual([graph.cycle(ids[e]), graph.at(ids[e])], [cycle, at], name));
      for (const { first, last, stmt, call, entries: own } of reference.instances) {
        if (isStart[entries[first].at]) continue;
        const where = `${name}, statement in line ${debug.stmts[stmt]?.line}, entry ${first}`, id = ids[first];
        instances++;
        assert.equal(entryOf.get(graph.instanceOf(ids[own.at(-1)])), first, where);
        assert.equal(entryOf.get(graph.lastOf(id)), last, where);
        if (stmt !== NO_STATEMENT) assert.deepEqual(graph.instructionsOf(id).map(x => entryOf.get(x)), own, where);
        const caller = graph.callOf(id);
        if (caller !== null) assert.equal(entryOf.get(caller), call.by, where);
        else assert.equal(debug.functions[reference.fn[entries[first].at]].name, "main", where);

        const branches = graph.openBranches(id).map(b => entryOf.get(b)), around = [];
        for (let s = debug.stmts[stmt]?.parent ?? -1; s !== -1; s = debug.stmts[s].parent) around.push(s);
        open += branches.length;
        const next = (e, isIt) => {              // the first one of this call after entry e, up to this statement
          while (++e <= first) if (entries[e].call === call && isIt(entries[e])) return entries[e];
          return null;
        };
        for (const b of branches) {
          // It is a branch of the same call, and nothing has made it unimportant since then.
          const { at } = entries[b], tested = debug.stmt[at];
          assert.equal(entries[b].call, call, where);
          if (around.includes(tested) && debug.stmts[tested].kind !== "for") assert.equal(next(b, x => graph.program.decides[x.at] && debug.stmt[x.at] === tested), null, where);
          else assert.equal(next(b, x => x.at === graph.program.join[at]), null, `${where}: the ways of branch ${at} had met`);
        }
        for (const s of around) {
          // The last test of everything around it is among them. A for loop can begin without a
          // test. So its last one counts only if it had led into the block, and not out of it.
          if (!TESTS.has(debug.stmts[s].kind)) continue;
          const b = entries.findLastIndex((x, e) => e < first && x.call === call && debug.stmt[x.at] === s && code[x.at].format === "B" && !reference.isRuntime[x.at] && debug.role[x.at] !== "address");
          if (b < 0 || (debug.stmts[s].kind === "for" && !isInside(debug, next(b, x => debug.stmt[x.at] !== s).at, s))) continue;
          assert.ok(branches.includes(b), `${where}: the test in line ${debug.stmts[s].line} is missing`);
        }
      }
    }
  }
  console.log(`# ${instances} statement instances, ${open} open tests`);
});

test("it makes no difference to the open tests where the windows are cut", () => {
  // A loop in an endless loop: its two ways meet inside of its own block, and the block lasts over several ticks.
  const history = new History(compile(`
var mode
var count

fun step():
    sleep()
    count += 1
    if count % 5 == 0:
        mode = 0

fun main():
    while 1:
        mode = 1
        while mode == 1:
            step()
            screen[count & 15] = 1
`, { name: "rounds" }));
  history.advance(700000);
  const openIn = h => {                          // cycle in which a statement began -> cycles of the tests that are open then
    const graph = graphOf(h), { ids } = idsOf(graph, h), open = new Map();
    for (const id of ids) if (graph.instanceOf(id) === id && !graph.program.inStart(graph.at(id))) open.set(graph.cycle(id), graph.openBranches(id).map(b => graph.cycle(b)));
    return open;
  };
  const whole = openIn(history);
  assert.ok(whole.size > 200);
  for (const length of [997, 5003, 16384, 16397, 20011, 33333, 100003]) assert.deepEqual(openIn(again(history, length)), whole, `windows of ${length} cycles`);
});

/** The uses of every instance, as the graph sees them: [{ instance, uses }]. */
function claims(graph, reference, ids) {
  const { entries, debug, isStart } = reference;
  return reference.instances.filter(({ stmt, first }) => stmt !== NO_STATEMENT && !isStart[entries[first].at]).map(instance => {
    const roots = reference.results(instance).map(e => ({ id: ids[e], mask: ALL }));
    for (const e of reference.stores(instance)) roots.push({ id: ids[e], mask: bitsOf(graph.program.code[entries[e].at].size) }, { id: ids[e], place: true });
    const isTest = TESTS.has(debug.stmts[instance.stmt].kind) && instance.entries.some(e => graph.program.decides[entries[e].at]);
    if (isTest) roots.push(...graph.tests(ids[instance.first]));
    return { instance, uses: graph.reads(ids[instance.first], roots) };
  });
}

test("every use names the instruction that had written the value last", () => {
  let count = 0;
  for (const { name, graph, ids, entryOf, reference } of runs) {
    for (const { uses } of claims(graph, reference, ids)) {
      for (const { reader, from, address, name: variable, value } of uses) {
        const e = entryOf.get(reader), entry = reference.entries[e];
        count++;
        if (from < 0) {
          const isTable = address >= TABLE_BASE && address < TABLE_BASE + TABLE_BYTES;
          assert.equal(from, address === KEYS ? FROM_KEYS : address === TIME ? FROM_TIME : isTable ? FROM_TABLE : address === TONE ? NONE : BEFORE, `${name}: ${variable}`);
        } else {
          const isIt = (p, n) => (address === null) === p < REGISTERS && ids[reference.origin(e, n)] === from;
          assert.ok(entry.reads.some(isIt), `${name}: entry ${e} did not get ${variable} from entry ${entryOf.get(from)}`);
          if (address === null) assert.equal(value, reference.entries[entryOf.get(from)].result, `${name}: value of ${variable}`);
        }
      }
    }
  }
  console.log(`# ${count} uses`);
});

test("a changed value reaches exactly the statements that are said to use it", () => {
  const WRITERS = 40, SPAN = 3000;               // experiments for each run, entries that are watched after each of them
  const MASKED = 4;                              // tries to change something with bits that are said not to matter
  const count = { writers: 0, sure: 0, confirmed: 0, unsure: 0, confirmedUnsure: 0, masked: 0, unclear: 0 };
  const random = randomFrom(FIRST + 7), below = n => Math.floor(random() * n);
  for (const { name, graph, ids, entryOf, reference } of runs) {
    const { entries, visible, isHelper, isRuntime } = reference;
    const usersOf = new Map();                   // entry -> instance -> its uses of what the entry wrote
    for (const { instance, uses } of claims(graph, reference, ids)) {
      for (const use of uses.filter(u => u.from >= 0)) {
        const w = entryOf.get(use.from), users = usersOf.get(w) ?? new Map();
        usersOf.set(w, users.set(instance, [...users.get(instance) ?? [], use]));
      }
    }
    const isWriter = ({ writes, at, instance }, e) => visible[e] && writes[0] >= 5 && !isHelper[at] && !isRuntime[at] && instance.stmt !== NO_STATEMENT;
    const writers = entries.flatMap((entry, e) => isWriter(entry, e) ? [e] : []);
    for (let n = 0; n < WRITERS; n++) {
      const w = writers[below(writers.length)], { result, value, address, instance: own } = entries[w], old = result ?? value, users = usersOf.get(w) ?? new Map();
      count.writers++;
      const tries = [old + 1, old - 1, 0, 1, ~old, -old, old ^ 1 << below(32), old ^ 1 << below(8), below(2 ** 32), below(256), old ^ 1 << 31, 0x7FFFFFFF];
      const changed = new Set(), unclear = new Set();
      let stopped = Infinity;                    // where a changed run came to a fault
      for (const v of tries) {
        const seen = reference.change(w, v | 0, SPAN);
        for (const i of seen.changed) changed.add(i);
        for (const i of seen.unclear) unclear.add(i);
        stopped = Math.min(stopped, seen.stopped ?? Infinity);
      }
      // Who is not said to use the value does not notice.
      for (const i of changed) assert.ok(i === own || users.has(i) || unclear.has(i) || i.stmt === NO_STATEMENT, `${name}: entry ${w} matters to the statement at entry ${i.first}, and the graph does not know it`);
      for (const [i, uses] of users) {
        if (i === own || i.last >= Math.min(w + SPAN, stopped) || i.last === entries.length - 1) continue;
        if (unclear.has(i)) {
          count.unclear++;
          continue;
        }
        const isSure = uses.some(u => u.sure !== 0);
        count[isSure ? "sure" : "unsure"]++;
        if (changed.has(i)) count[isSure ? "confirmed" : "confirmedUnsure"]++;
        // Bits outside of the mask do not matter. A load may begin at another byte than the store.
        const mask = uses.reduce((m, u) => m | (u.address === null || u.address >= address ? u.mask << 8 * ((u.address ?? 0) - (u.address === null ? 0 : address)) : u.mask >>> 8 * (address - u.address)), 0);
        for (let k = 0; k < MASKED && mask !== ALL; k++) {
          count.masked++;
          assert.ok(!reference.change(w, old ^ below(2 ** 32) & ~mask, i.last - w + 3).changed.has(i), `${name}: entry ${w}, bits outside of ${mask} matter to the statement at entry ${i.first}`);
        }
      }
    }
  }
  console.log(`# ${JSON.stringify(count)}`);
  // Twelve values do not always hit one that makes a difference, as in `if x < 1000000`.
  assert.ok(count.confirmed > 0.8 * count.sure, `only ${count.confirmed} of ${count.sure} uses made a difference`);
});

test("the bits of an `and` and an `or`", () => {
  const image = compile("var a = 12\nvar b = 10\nvar both\nvar any\n\nfun main():\n    both = a & b\n    any = a | b\n", { name: "bits" }), history = new History(image);
  history.advance(20000);
  const graph = graphOf(history), usesOf = name => {
    const id = graph.lastStoreTo(image.debug.globals.find(g => g.name === name).addr, ALL, history.cycle);
    return Object.fromEntries(graph.reads(graph.instanceOf(id), [{ id, mask: ALL }]).map(({ name, mask, sure, isPart }) => [name, { mask, sure, isPart }]));
  };
  // 12 & 10: a bit of a does not matter where it is 1 and that of b is 0. The 0 comes from b
  // then. Where both are 0, both are named, and neither is sure.
  assert.deepEqual(usesOf("both"), { a: { mask: ~4, sure: 10, isPart: true }, b: { mask: ~2, sure: 12, isPart: true } });
  // 12 | 10: the other way round.
  assert.deepEqual(usesOf("any"), { a: { mask: ~2, sure: ~10, isPart: true }, b: { mask: ~4, sure: ~12, isPart: true } });
});

test("the bits that matter in a calculation, against the same one with one bit changed", () => {
  // Written as in the program, and in JavaScript.
  const formulas = {
    "a & b": (a, b) => a & b, "a | b": (a, b) => a | b, "a ^ b": (a, b) => a ^ b, "(a << 4) & 240": a => a << 4 & 240, "((a >> 3) & 31) | (b << 9)": (a, b) => a >> 3 & 31 | b << 9,
    "a << 28": a => a << 28, "(a + b) & 48": (a, b) => a + b & 48, "(a - b) & 7": (a, b) => a - b & 7, "(a & b) << 2": (a, b) => (a & b) << 2, "(a >> 28) & 9": a => a >> 28 & 9,
    "(a >> b) & 6": (a, b) => a >> (b & 31) & 6, "(a << b) & 0xFF00": (a, b) => a << (b & 31) & 0xFF00, "(a * 12) & 0x1F0": a => Math.imul(a, 12) & 0x1F0,
  };
  const names = Object.keys(formulas), random = randomFrom(31), count = { sure: 0, "does not matter": 0 };
  for (let round = 0; round < 20; round++) {
    const [a, b] = [random(), random()].map(x => Math.floor(x * 2 ** 32) | 0), source = names.map((text, i) => `    r[${i}] = ${text}\n`).join("");
    const image = compile(`var a = ${a}\nvar b = ${b}\nvar r words[${names.length}]\n\nfun main():\n${source}`, { name: "bits" }), history = new History(image);
    history.advance(20000);
    const graph = graphOf(history), { addr } = image.debug.globals.find(({ name }) => name === "r");
    names.forEach((text, i) => {
      const id = graph.lastStoreTo(addr + 4 * i, ALL, history.cycle), value = formulas[text](a, b), what = `${text} with a = ${a}, b = ${b}`;
      assert.equal(graph.written(id), value, what);
      const uses = graph.reads(graph.instanceOf(id), [{ id, mask: ALL }]);
      for (let bit = 0; bit < 32; bit++) {
        const flip = 1 << bit;
        for (const [name, other] of [["a", formulas[text](a ^ flip, b)], ["b", formulas[text](a, b ^ flip)]]) {
          const { mask, sure } = uses.find(use => use.name === name) ?? { mask: 0, sure: 0 };
          // How far to shift is a number and no set of bits. Another number can lead to the same result.
          const isDistance = name === "b" && />> b|<< b/.test(text);
          if (sure & flip && !isDistance) assert.notEqual(other, value, `${what}: bit ${bit} of ${name} is sure to matter`);
          if (!(mask & flip)) assert.equal(other, value, `${what}: bit ${bit} of ${name} does not matter`);
          if (sure & flip) count.sure++; else if (!(mask & flip)) count["does not matter"]++;
        }
      }
    });
  }
  console.log(`# ${JSON.stringify(count)}`);
  assert.ok(count.sure > 2000 && count["does not matter"] > 5000);
});

test("what decided a test with `and`, `or` and `not`, against the same one with one variable changed", () => {
  const formulas = {
    "a or b": (a, b) => a || b, "a and b": (a, b) => a && b, "a and (b or c)": (a, b, c) => a && (b || c), "(a and b) or c": (a, b, c) => (a && b) || c,
    "not a and b": (a, b) => !a && b, "not (a or b) or c": (a, b, c) => !(a || b) || c, "a or (not b and c)": (a, b, c) => a || (!b && c),
  };
  let alone = 0, together = 0;
  for (const [text, decide] of Object.entries(formulas)) {
    for (let n = 0; n < 8; n++) {
      const values = [n >> 2 & 1, n >> 1 & 1, n & 1], [a, b, c] = values, what = `${text} with ${values}`;
      const history = new History(compile(`var a = ${a}\nvar b = ${b}\nvar c = ${c}\nvar x\n\nfun main():\n    if ${text}:\n        x = 1\n    else:\n        x = 2\n`, { name: "decide" }));
      history.advance(20000);
      const graph = graphOf(history), { program } = graph, x = graph.lastStoreTo(history.image.debug.globals.find(({ name }) => name === "x").addr, ALL, history.cycle);
      assert.equal(graph.written(x) === 1, Boolean(decide(a, b, c)), what);
      const instance = graph.instanceOf(graph.openBranches(graph.instanceOf(x))[0]);
      assert.equal(program.statements[graph.statement(instance)].kind, "if");
      const uses = graph.reads(instance, graph.tests(instance)), sure = uses.filter(use => use.sure !== 0).map(({ name }) => name).sort();
      const decisive = ["a", "b", "c"].filter((_, i) => Boolean(decide(...values.map((v, k) => k === i ? 1 - v : v))) !== Boolean(decide(a, b, c)));
      assert.deepEqual(sure, decisive, what);
      // If none would have been enough alone, one of them is still named.
      if (decisive.length > 0) alone++; else together++;
      assert.ok(uses.length > 0, what);
    }
  }
  assert.ok(alone > 30 && together > 8, `${alone}, ${together}`);
});

test("a word whose bytes come from four stores", () => {
  // A compiled program never reads more at once than it has written at once. So one of its
  // instructions is changed by hand: the last lbu becomes a lw.
  const image = compile("var parts bytes[4]\nvar whole\n\nfun main():\n    for i in 0..4:\n        parts[i] = i + 1\n    whole = parts[0]\n", { name: "parts" }), LBU_TO_LW = (4 ^ 2) << 12;
  const at = image.rom.findLastIndex(word => decode(word)?.name === "lbu"), history = new History({ ...image, rom: image.rom.map((word, i) => i === at ? word ^ LBU_TO_LW : word) });
  history.advance(20000);
  const graph = graphOf(history), addressOf = name => image.debug.globals.find(g => g.name === name).addr, id = graph.lastStoreTo(addressOf("whole"), ALL, history.cycle);
  assert.equal(graph.written(id), 0x04030201);
  const uses = graph.reads(graph.instanceOf(id), [{ id, mask: ALL }]).filter(({ role }) => role === "value");
  assert.deepEqual(uses.map(({ from, mask }) => [graph.address(from) - addressOf("parts"), graph.written(from), mask]).sort(), [0, 1, 2, 3].map(b => [b, b + 1, 0xFF << 8 * b]));
});

test("the store that last changed a pixel or a variable, against a list of all stores", () => {
  let looked = 0, repeated = 0;
  for (const { name, history, graph } of runs) {
    const { image } = history, targets = [];     // { address, mask, last, repeats }
    for (let a = 0; a < 4608; a += 7) targets.push({ address: RAM_BASE + a, mask: 3 << 2 * (a % 4) });
    for (const { addr, elem, count } of image.debug.globals) for (let i = 0; i < Math.min(count, 40); i++) targets.push({ address: addr + elem * i, mask: bitsOf(elem) });
    for (const t of targets) Object.assign(t, { last: null, lastStore: null, repeats: 0 });
    const start = programOf(image).start.end, near = new Map();       // word of the RAM -> targets in it
    for (const t of targets) near.set(t.address >>> 2, [...near.get(t.address >>> 2) ?? [], t]);
    eachStore(history, ({ cycle, pc, address, size, before, after }) => {
      for (const t of near.get(address >>> 2) ?? []) {
        const at = t.address % 4, isHit = [0, 1, 2, 3].some(b => t.mask >>> 8 * b & 0xFF && t.address + b >= address && t.address + b < address + size);
        if (!isHit) continue;
        t.lastStore = cycle;
        // What the program does before main counts as a change in any case.
        if ((before ^ after) >>> 8 * at & t.mask || pc >>> 2 < start) Object.assign(t, { last: cycle, repeats: 0 }); else t.repeats++;
      }
    });
    for (const t of targets) {
      const store = graph.lastStoreTo(t.address, t.mask, history.cycle);
      assert.equal(store === BEFORE ? null : graph.cycle(store), t.lastStore, name);
      if (store === BEFORE) continue;
      const id = graph.lastChange(t.address, t.mask, store), repeats = graph.repeatsOf(id, t.address, t.mask, store);
      looked++;
      repeated += repeats > 0;
      assert.deepEqual([id === BEFORE ? null : graph.cycle(id), repeats], [t.last, t.repeats], `${name}: bits ${t.mask} at ${t.address}`);
    }
  }
  console.log(`# ${looked} places, ${repeated} of them were written again without a change`);
});

/** The places that an instruction of a function can lead to. */
function ways(image, i, end) {
  const { name, format, rd, imm } = decode(image.rom[i]);
  if (name === "jalr" || name === "ecall") return [end];
  if (format === "B") return [i + 1, i + imm / 4];
  return name === "jal" && rd === 0 ? [i + imm / 4] : [i + 1];
}

test("the two ways of a branch meet at the first instruction that is on both, whatever happens", () => {
  let branches = 0;
  for (let seed = FIRST; seed < FIRST + 3 * PROGRAMS; seed++) {
    const image = compile(randomProgram(seed).source, { name: "random" }), known = programOf(image);
    for (const { start, end } of image.debug.functions) {
      const inside = Array.from({ length: end - start }, (_, k) => start + k), before = new Map([...inside, end].map(i => [i, []]));
      for (const i of inside) for (const n of ways(image, i, end)) before.get(n)?.push(i);
      const reachEnd = closed => {               // from where can one come to the end, if one instruction is closed?
        const seen = new Set([end]);
        for (const i of seen) for (const b of before.get(i)) if (b !== closed) seen.add(b);
        return seen;
      };
      // An endless loop has no end where its ways could meet. The first test above looks at those.
      if (known.runtime[start] || reachEnd(null).size < inside.length + 1) continue;
      const open = new Map(inside.map(n => [n, reachEnd(n)])), isOnAllWays = (n, i) => n === end || !open.get(n).has(i);
      for (const i of inside.filter(i => known.decides[i])) {
        const all = [...inside.filter(n => n !== i && isOnAllWays(n, i)), end], first = all.find(n => all.every(m => m === n || isOnAllWays(m, n)));
        branches++;
        assert.equal(known.join[i], first === end ? -1 : first, `program ${seed}, branch ${i}`);
      }
    }
  }
  console.log(`# ${branches} branches`);
  assert.ok(branches > 100);
});

test("traces take no more memory than they need, and what was dropped is found again", () => {
  const WINDOW = 2 ** 16, WINDOWS = 40, KEPT = 2 ** 20 / WINDOW, ENTRY = 70, FIXED = 40000;       // the last two: bytes for each instruction, and for each window
  // This program never sleeps. One instruction runs in every cycle.
  const image = compile(`
var steps
var turns

fun main():
    while 1:
        steps += 1
        if steps % 1000 == 0:
            turns += 1
`, { name: "busy" });
  const history = new History(image, { snapshotEvery: WINDOW });
  history.advance(WINDOW * WINDOWS);
  const graph = graphOf(history), { addr } = image.debug.globals.find(({ name }) => name === "turns");
  const bytesOf = w => [...Object.values(w), ...Object.values(w.trace)].filter(ArrayBuffer.isView).reduce((sum, { buffer }) => sum + buffer.byteLength, 0);
  const stores = [], ends = Array.from({ length: WINDOWS }, (_, k) => WINDOW * (k + 1)), lastTurns = () => ends.map(end => graph.cycle(graph.lastStoreTo(addr, ALL, end)));
  eachStore(history, ({ cycle, address }) => { if (address === addr) stores.push(cycle); });
  const expected = ends.map(end => stores.findLast(cycle => cycle < end));
  assert.deepEqual(lastTurns(), expected);
  assert.equal(graph.windows.size, KEPT);
  for (const w of graph.windows.values()) assert.ok(bytesOf(w) <= ENTRY * w.count + FIXED, `${bytesOf(w)} bytes for ${w.count} instructions`);
  assert.deepEqual(lastTurns(), expected);       // the first windows had been dropped
});

test("the graph knows what happened after it was asked for the first time", () => {
  const whole = played(GAMES[0], 6, 8), { image } = whole, growing = new History(image);
  const mask = 3, address = RAM_BASE + 32 * 20 + 14, random = randomFrom(3);
  const last = (h, cycle) => {
    const graph = graphOf(h), store = graph.lastStoreTo(address, mask, cycle), id = graph.lastChange(address, mask, store), instance = graph.instanceOf(id);
    return [graph.cycle(id), graph.repeatsOf(id, address, mask, store), graph.openBranches(instance).map(b => graph.cycle(b)), graph.instructionsOf(graph.instanceOf(graph.lastBefore(cycle))).length];
  };
  while (growing.cycle < whole.cycle) {
    const next = Math.min(whole.cycle, whole.nextEvent(growing.cycle), growing.cycle + 1 + Math.floor(random() * 200000));
    growing.advance(next - growing.cycle);
    if (whole.keysAt(next) !== growing.keysAt(next)) growing.setKeys(whole.keysAt(next));
    const alone = new History(image);
    whole.follow(alone.machine, next, c => { alone.setKeys(whole.keysAt(c)); return whole.keysAt(c); }, n => alone.advance(n));
    assert.deepEqual(last(growing, next), last(alone, next), `cycle ${next}`);
  }
});
