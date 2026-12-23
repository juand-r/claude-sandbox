// why/worlds.mjs: is world b really the run without the press, and do the two worlds part
// and meet where it says?
//
//     node --test tests/why/worlds.test.mjs
//
// The reference is as plain as it can be. Both worlds are run from power-up, and everything
// is compared after every cycle, without any knowledge of which instruction does what.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { Machine, RAM_BASE as RAM, RAM_BYTES, Trace } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";
import { FIRST_CYCLE, fork, History, presses, replay } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { Worlds } from "../../why/worlds.mjs";
import { chipWith } from "./chip.mjs";
import { GAMES, playedAtRandom, program, randomFrom, ROOT } from "./play.mjs";

const TICK = 16384, SECOND = 64 * TICK;
const module = new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm")));
const upTo = n => Array.from({ length: n }, (_, i) => i);
const play = (file, i) => {
  const history = playedAtRandom(program(file), 30, 1 + i), { circuit } = chipWith(history.image);
  return { name: file, history, chip: { circuit, module }, list: presses(history) };
};
const games = GAMES.map(play), squares = games.find(g => g.name.endsWith("squares.pane")) ?? play("tests/why/squares.pane", 0);

/** A run from power-up with the pads that keysAt(cycle) gives. They change only at `events`. */
class Plain {
  constructor(image, events, keysAt) {
    Object.assign(this, { events, keysAt, machine: new Machine(image) });
    this.machine.setReset(1);
    this.machine.run(FIRST_CYCLE);
    this.machine.setReset(0);
  }

  to(cycle) {
    const { machine } = this;
    for (const event of [...this.events.filter(e => e >= machine.cycle && e < cycle), cycle]) {
      while (machine.halted && machine.cycle < event) machine.step();
      const left = event - machine.cycle - machine.run(event - machine.cycle);
      for (let i = 0; i < left; i++) machine.step();                  // it has just stopped
      machine.setKeys(this.keysAt(event));
    }
    return machine;
  }
}

/** Both worlds in the plain way. */
function plainWorlds({ image, keyEvents }, press, instead = null) {
  const pads = cycle => keyEvents.findLast(([c]) => c <= cycle)?.[1] ?? 0, events = keyEvents.map(([cycle]) => cycle);
  const changed = cycle => cycle < press.down || cycle >= press.up ? pads(cycle) : pads(cycle) & ~(1 << press.key) | (instead === null ? 0 : 1 << instead);
  return { a: new Plain(image, events, pads), b: new Plain(image, events, changed) };
}

const stateOf = machine => [machine.cycle, machine.stateHash(), machine.keys].join();
const shuffled = (list, random) => list.map(x => [random(), x]).sort((x, y) => x[0] - y[0]).map(x => x[1]);
const some = (list, n, random) => shuffled(list, random).slice(0, n);

test("at any moment the worlds are the run with the press and the run without it", t => {
  const random = randomFrom(31);
  let compared = 0;
  for (const { history, list } of games) {
    for (const press of [list[0], list.at(-1), ...some(list, 10, random)]) {
      const instead = random() < 0.5 ? null : Math.floor(random() * 6), worlds = new Worlds(history, { press, instead });
      const { down, up } = press, { cycle: now } = history, plain = plainWorlds(history, press, instead);
      const later = upTo(20).map(() => Math.floor(down + random() ** 3 * (now - down)));
      const cycles = [...new Set([FIRST_CYCLE, down - 1, down, down + 1, down + 2, down + SECOND, up - 1, up, up + 1, now, ...later])].filter(c => c <= now).sort((x, y) => x - y);
      const expected = new Map(cycles.map(c => [c, { a: stateOf(plain.a.to(c)), b: stateOf(plain.b.to(c)) }]));
      const check = (both, c) => { for (const world of ["a", "b"]) assert.equal(stateOf(both[world]), expected.get(c)[world], `world ${world}, cycle ${c}, press ${press.index}`); };
      for (const c of shuffled(cycles, random)) check(worlds.at(c), c);
      const both = worlds.at(cycles[0]);
      for (const c of cycles) {
        both.advanceTo(c);
        check(both, c);
        compared++;
      }
    }
  }
  t.diagnostic(`${compared} moments`);
});

// ------------------------------------------------------------- firsts

/** What firsts() has to find within some ticks, by comparing all registers and all memory
 *  after every cycle in which one of the programs does not sleep. */
function plainFirsts({ image, keyEvents }, press, instead, ticks) {
  const { a, b } = plainWorlds({ image, keyEvents }, press, instead), sleeps = machine => image.asm[machine.pc / 4] === "wfi";
  // Everything that can differ in the memory, sorted by the byte in which it begins.
  const numberIn = ({ ram8 }, { at, size, signed }) => new DataView(ram8.slice(at, at + size).buffer)[`get${signed ? "Int" : "Uint"}${8 * size}`](0, true);
  const variables = image.debug.globals.filter(g => g.name !== "screen").flatMap(({ name, addr, elem, signed, count, array }) =>
    upTo(count).map(k => ({ at: addr - RAM + k * elem, size: elem, signed, is: { name, index: array ? k : null }, look: numberIn })));
  const pixels = upTo(128 * 144).map(p => ({ at: p >> 2, size: 1, is: { x: p % 128, y: Math.floor(p / 128) }, look: ({ ram8 }) => ram8[p >> 2] >> 2 * (p & 3) & 3 }));
  const atByte = upTo(RAM_BYTES).map(() => []);
  for (const place of [...variables, ...pixels]) for (let k = 0; k < place.size; k++) atByte[place.at + k].push(place);

  const found = { read: null, instruction: null, variables: null, pixel: null }, since = new Map(), differed = new Uint8Array(RAM_BYTES);
  const differing = list => list.filter(place => since.has(place)).map(place => ({ ...since.get(place), ...place.is })).sort((p, q) => p.cycle - q.cycle);
  const [x, y] = [a.to(press.down), b.to(press.down)];
  for (const end = press.down + ticks * TICK; x.cycle < end && !(found.read && found.instruction && found.variables && found.pixel);) {
    const { cycle } = x, at = x.pc / 4, isTickEnd = x.time % TICK === TICK - 1, wereAsleep = sleeps(x) && sleeps(y);
    if (wereAsleep && isTickEnd && since.size > 0) {
      const list = differing(variables);
      if (list.length > 0) found.variables ??= list;
      found.pixel ??= differing(pixels)[0] ?? null;
    }
    const next = wereAsleep && !isTickEnd ? cycle + TICK - 1 - x.time % TICK : cycle + 1;
    a.to(next);
    b.to(next);
    if (next !== cycle + 1) continue;
    if (!found.read && (x.regs.some((v, r) => v !== y.regs[r]) || x.ram.some((v, i) => v !== y.ram[i]) || x.toneP !== y.toneP)) found.read = { cycle, at };
    if (!found.instruction && x.pc !== y.pc) found.instruction = { cycle, at, a: x.pc / 4, b: y.pc / 4 };
    for (let i = 0; i < RAM_BYTES; i++) {
      const different = x.ram8[i] ^ y.ram8[i];
      if (different === differed[i]) continue;
      differed[i] = different;
      for (const place of atByte[i]) {
        const [inA, inB] = [place.look(x, place), place.look(y, place)];
        if (inA === inB) since.delete(place);
        else if (!since.has(place)) since.set(place, { cycle, a: inA, b: inB });
      }
    }
  }
  return found;
}

test("the first wire, instruction, variable and pixel that differ", { timeout: 300_000 }, t => {
  const TICKS = 40, random = randomFrom(32);
  for (const { name, history, list } of games) {
    const { asm } = history.image, count = { presses: 0, read: 0, instruction: 0, variables: 0, pixel: 0, later: 0 };
    for (const press of some(list.filter(p => p.down < history.cycle - TICKS * TICK), 30, random)) {
      const instead = random() < 0.7 ? null : (press.key + 1) % 6, expected = plainFirsts(history, press, instead, TICKS);
      const worlds = new Worlds(history, { press, instead }), found = worlds.firsts(), until = press.down + TICKS * TICK;
      const changed = [press.key, ...instead === null ? [] : [instead]].sort();
      assert.deepEqual(found.wire, { cycle: press.down, bits: changed.map(k => ({ kind: "pad", name: `key[${k}]` })) });
      const plain = place => { if (place) { const { by, address, ...rest } = place; return rest; } return place; };
      const early = x => x !== null && (x[0] ?? x).cycle < until ? x : null;
      for (const what of ["read", "instruction"]) assert.deepEqual(early(found[what]), expected[what], `${what}, press ${press.index}`);
      const variables = early(found.variables.length > 0 ? found.variables : null)?.map(plain) ?? null;
      assert.deepEqual(variables, expected.variables, `press ${press.index}`);
      assert.deepEqual(plain(early(found.pixel)), expected.pixel, `press ${press.index}`);
      assert.deepEqual(found.variable, found.variables[0] ?? null);

      // Who wrote it? In the world that is named the instruction is a store to this place, and
      // in a world that is not named the number stays.
      for (const place of [...found.variables, found.pixel].filter(p => p !== null)) {
        const before = worlds.at(place.cycle), after = worlds.at(place.cycle + 1);
        assert.ok(place.by.a !== null || place.by.b !== null);
        for (const world of ["a", "b"]) {
          if (place.by[world] === null) assert.equal(before.look(before[world], place), after.look(after[world], place));
          else assert.ok(before[world].pc / 4 === place.by[world] && /^s[bhw] /.test(asm[place.by[world]]));
          assert.equal(after.look(after[world], place), place[world]);
        }
      }
      count.presses++;
      for (const what of ["read", "instruction", "variables", "pixel"]) {
        if (expected[what]) count[what]++;
        else if (early(found[what]) === null && found[what] !== null && found[what].length !== 0) count.later++;
      }
    }
    t.diagnostic(`${name}: found in ${count.presses} presses ${JSON.stringify(count)}`);
    // Many keys do nothing on the title or in a pause, but some of each kind must have been compared.
    for (const what of ["read", "instruction", "variables", "pixel"]) assert.ok(count[what] >= 5, `only ${count[what]} of ${what}`);
  }
});

// ------------------------------------------------------------- one tick

/** Length of the longest list that is contained in both, with gaps. */
function longestCommon(a, b) {
  let row = new Uint16Array(b.length + 1);
  for (const x of a) {
    const next = new Uint16Array(b.length + 1);
    b.forEach((y, k) => { next[k + 1] = x === y ? row[k] + 1 : Math.max(next[k], row[k + 1]); });
    row = next;
  }
  return row[b.length];
}

test("one tick side by side", t => {
  const random = randomFrom(33);
  for (const { name, history, list } of games) {
    const { debug, asm } = history.image, traces = { a: new Trace(TICK), b: new Trace(TICK) };
    const runtime = debug.functions.filter(f => f.name === "_multiply" || f.name === "_divide");
    const count = { ticks: 0, parted: 0, instructions: 0, together: 0, possible: 0 };
    for (const press of some(list, 25, random)) {
      const worlds = new Worlds(history, { press });
      for (const cycle of [press.down, press.down + TICK, ...upTo(4).map(() => press.down + Math.floor(random() ** 2 * 200 * TICK))].filter(c => c < history.cycle)) {
        const { from, to, stretches, ...did } = worlds.tick(cycle), plain = plainWorlds(history, press);
        assert.ok(from <= cycle && cycle < to && (from - FIRST_CYCLE) % TICK === 0 && to === Math.min(from + TICK, history.cycle));
        for (const world of ["a", "b"]) {
          const trace = traces[world], machine = plain[world].to(from), list = did[world];
          trace.clear();
          // The keys change in the middle of the tick, so it is traced in pieces.
          for (const event of [...history.keyEvents.map(([c]) => c).filter(c => c > from && c < to), to]) {
            machine.runTraced(event - machine.cycle, trace);
            machine.setKeys(plain[world].keysAt(event));
          }
          assert.equal(list.length, trace.count);
          let line = null;
          list.forEach((d, i) => {
            const isStore = /^s[bhw] /.test(asm[d.at]);
            if (!runtime.some(f => d.at >= f.start && d.at < f.end)) line = debug.line[d.at];
            assert.deepEqual([d.cycle, d.at, d.line], [trace.cycle[i], trace.pc[i] / 4, line]);
            assert.equal(d.address, isStore ? trace.address[i] : 0);
            assert.equal(d.value >>> 0, (isStore ? trace.value[i] : trace.result[i]) >>> 0);
          });
        }

        // The stretches cover both runs, one after the other.
        const ends = { a: 0, b: 0 };
        stretches.forEach((s, i) => {
          for (const world of ["a", "b"]) {
            assert.ok(s[world][0] === ends[world] && s[world][1] >= s[world][0]);
            ends[world] = s[world][1];
          }
          assert.ok(i === 0 || s.together !== stretches[i - 1].together, "stretches take turns");
          const [x, y] = [did.a.slice(...s.a), did.b.slice(...s.b)];
          if (s.together) {
            assert.deepEqual(x.map(d => d.at), y.map(d => d.at));
            x.forEach((d, k) => {
              const isSame = d.value === y[k].value && d.address === y[k].address;
              assert.ok(d.differs === !isSame && y[k].differs === !isSame);
            });
            count.together += x.length;
          } else {
            assert.ok([...x, ...y].every(d => d.differs));
          }
        });
        assert.deepEqual(ends, { a: did.a.length, b: did.b.length });
        const possible = longestCommon(did.a.map(d => d.at), did.b.map(d => d.at));
        count.ticks++;
        count.parted += stretches.some(s => !s.together);
        count.instructions += Math.min(did.a.length, did.b.length);
        count.possible += possible;
      }
    }
    t.diagnostic(`${name}: ${JSON.stringify(count)}`);
    assert.ok(count.parted > 20);
  }
});

test("the ways part at the test of the key and meet behind it", () => {
  const { history, list } = squares, { source } = history.image.debug, lines = source.split("\n").map(l => l.replace(/ *#.*/, "").trim());
  // A press to the left that moves the bar: the first after which the variable `column` differs.
  const press = list.find(p => p.key === 0 && new Worlds(history, { press: p }).firsts().variables.some(v => v.name === "column"));
  const worlds = new Worlds(history, { press }), { read, instruction, variables, pixel } = worlds.firsts(), { stretches, a, b } = worlds.tick(read.cycle);
  assert.equal(lines[history.image.debug.line[read.at] - 1], "keys = KEYS");
  assert.equal(lines[history.image.debug.line[instruction.at] - 1], "if keys & 3:");
  assert.deepEqual(variables.map(v => v.name), ["held", "column", "old_keys"]);
  assert.equal(lines[history.image.debug.line[pixel.by.a] - 1], "screen[place] = colour");
  const text = (list, i) => lines[list[i].line - 1];
  const parts = stretches.flatMap((s, i) => s.together ? [] : [[text(a, s.a[0] - 1), text(a, s.a[1]), s.a[1] > s.a[0], s.b[1] > s.b[0]]]);
  assert.deepEqual(parts, [
    ["if keys & 3:", "again = held > FIRST_REPEAT and (held & 3) == 0", true, true],
    ["if pressed & 1 or (again and keys & 1):", "if pressed & 2 or (again and keys & 2):", true, true],
  ]);
  assert.equal(text(a, a.length - 1), "sleep()");
  assert.equal(text(b, b.length - 1), "sleep()");
  // Right after `keys = KEYS` the local variable is the only one that differs.
  const both = worlds.at(read.cycle + 1);
  assert.deepEqual(both.locals(), [{ fn: "main", name: "keys", a: 1, b: 0 }]);
  assert.deepEqual(both.variables(), []);
});

// ------------------------------------------------------------- how much differs

const onesIn = x => (x >>> 0).toString(2).replaceAll("0", "").length;

/** How much differs at one moment, counted net by net and byte by byte. */
function plainCount(both, wires) {
  const { a, b } = both, { netWord, netBit, circuit } = wires.a, sum = list => list.reduce((x, y) => x + y, 0);
  wires.a.loadOutside(a);
  wires.b.loadOutside(b);
  const value = ({ words }, n) => words[netWord[n]] >>> netBit[n] & 1, [inA, inB] = [screenOf(a), screenOf(b)];
  return {
    wires: circuit.netlist.nets.filter((name, n) => name !== "gnd" && name !== "vdd" && value(wires.a, n) !== value(wires.b, n)).length,
    registers: sum([...a.regs].map((v, r) => onesIn(v ^ b.regs[r]))),
    memory: sum([...a.ram8].map((v, i) => onesIn(v ^ b.ram8[i]))),
    pixels: inA.filter((colour, i) => colour !== inB[i]).length,
  };
}

test("the curve counts what differs", t => {
  const random = randomFrom(34);
  for (const { name, history, chip, list } of games) {
    const { asm } = history.image, wires = { a: chipWith(history.image), b: chipWith(history.image) };
    for (const press of some(list.filter(p => p.down < history.cycle - 5 * SECOND), 3, random)) {
      const worlds = new Worlds(history, { press }, chip), { read } = worlds.firsts();
      for (const origin of [press.down, read.cycle]) {
        const points = worlds.curve(origin), span = history.cycle - origin;
        assert.ok(points.length > 60 && points.length <= 80 && points[0].after === 1 && points.at(-1).cycle === history.cycle);
        points.forEach(({ cycle, after, peak, ...counted }, i) => {
          assert.equal(cycle, origin + after);
          assert.ok(Math.abs(Math.log(after / span ** (i / points.length))) < 2, "evenly spaced on a logarithmic axis");
          const both = worlds.at(cycle), start = Math.max(origin, cycle - (cycle - FIRST_CYCLE) % TICK), before = worlds.at(start);
          assert.deepEqual(counted, plainCount(both, wires), `press ${press.index}, cycle ${cycle}`);
          if (i % 10 !== 5) return;                             // the peak takes the test a long time
          const sleeps = machine => asm[machine.pc / 4] === "wfi" && machine.time % TICK !== TICK - 1;
          let most = counted.wires;
          while (before.cycle < cycle) {
            if (!sleeps(before.a) || !sleeps(before.b)) most = Math.max(most, plainCount(before, wires).wires);
            before.advanceTo(before.cycle + 1);
          }
          assert.equal(peak, most, `peak, press ${press.index}, cycle ${cycle}`);
        });
      }
    }
  }
});

test("the nets that differ", () => {
  const random = randomFrom(35);
  for (const { history, chip, list } of games) {
    const wires = { a: chipWith(history.image), b: chipWith(history.image) }, { circuit } = chip;
    for (const press of some(list, 5, random)) {
      const worlds = new Worlds(history, { press }, chip), { read, instruction } = worlds.firsts();
      // When the key goes down, and before anything else has happened, it is one pad and its copies.
      const outside = net => net < circuit.netlist.nets.length;
      const { a, b } = worlds.at(press.down).nets();
      assert.ok(a.includes(circuit.net(`key[${press.key}]`)) && [...a, ...b].filter(outside).length < 5);
      for (const cycle of [read.cycle, (instruction ?? read).cycle + 1, press.down + Math.floor(random() * SECOND)].filter(c => c < history.cycle)) {
        for (const late of [false, true]) {
          const both = worlds.at(cycle), nets = both.nets({ late });
          for (const world of ["a", "b"]) wires[world].load(both[world]);
          const [x, y] = ["a", "b"].map(world => late ? wires[world].edge() : wires[world].values);
          const expected = { a: [], b: [] };
          for (let n = 0; n < circuit.nets; n++) {
            if (x[n] === 1 && y[n] === 0) expected.a.push(n);
            if (x[n] === 0 && y[n] === 1) expected.b.push(n);
          }
          assert.deepEqual(nets, expected);
          if (!late) assert.equal([...nets.a, ...nets.b].filter(outside).length, both.countWires());
        }
      }
    }
  }
  assert.throws(() => new Worlds(squares.history, { press: squares.list[0] }).at(1000).nets(), /did not get the chip/);
});

test("when the worlds became the same again", t => {
  for (const { name, history, list } of games) {
    const after = [];
    for (const press of list) {
      const worlds = new Worlds(history, { press }), cycle = worlds.reunion(), { cycle: now } = history;
      const areEqual = c => { const { a, b } = worlds.at(c); return stateOf(a) === stateOf(b); };
      if (cycle === null) {
        assert.ok(!areEqual(now) || press.up > now, `press ${press.index}`);
        continue;
      }
      // Equal state and equal keys from here on: then all that follows is equal as well.
      assert.ok(cycle >= press.up && areEqual(cycle) && !(cycle > press.up && areEqual(cycle - 1)), `press ${press.index}`);
      assert.ok(areEqual(now));
      assert.deepEqual(worlds.at(cycle).bits(), []);
      if (cycle > press.up) assert.ok(worlds.at(cycle - 1).bits().length > 0);
      after.push((cycle - press.down) / SECOND);
    }
    t.diagnostic(`${name}: ${after.length} of ${list.length} presses left no trace; the last of it was gone after ${after.sort((x, y) => x - y).map(s => s.toFixed(2)).join(", ")} seconds`);
  }
});

// ------------------------------------------------------------- other worlds

test("world b can go on as a history of its own", () => {
  const random = randomFrom(36);
  for (const { history, list } of games) {
    for (const press of some(list, 5, random)) {
      for (const instead of [null, (press.key + 1) % 6]) {
        const worlds = new Worlds(history, { press, instead }), cycle = Math.floor(press.down + random() * (history.cycle - press.down));
        const other = worlds.historyOfB(cycle);
        assert.equal(other.cycle, cycle);
        for (const c of [press.down, ...upTo(5).map(() => FIRST_CYCLE + Math.floor(random() * (cycle - FIRST_CYCLE))), cycle]) {
          assert.equal(stateOf(other.stateAt(c)), stateOf(worlds.at(c).b));
        }
        assert.ok(!presses(other).some(p => p.key === press.key && p.down === press.down));
        // It is alive: it takes keys and runs on.
        other.setKeys(1);
        other.advance(10 * TICK);
        assert.ok(other.cycle === cycle + 10 * TICK && presses(other).at(-1).key === 0);
      }
    }
  }
  // A history can also begin in the middle of a run.
  const { history, list } = squares, late = fork(history, { press: list[3] }, history.cycle), press = presses(late).find(({ down }) => down > late.first);
  const worlds = new Worlds(late, { press }), other = worlds.historyOfB(late.cycle);
  assert.ok(late.first > FIRST_CYCLE);
  for (const c of [late.first, press.down + TICK, late.cycle]) assert.equal(stateOf(other.stateAt(c)), stateOf(worlds.at(c).b));
});

test("other changes than keys", t => {
  const random = randomFrom(37), { history } = squares, { asm } = history.image;
  let differed = 0, stopped = 0;
  for (let i = 0; i < 80; i++) {
    const machine = history.stateAt(FIRST_CYCLE + TICK * Math.floor(20 + random() * 500));
    machine.run(Math.floor(random() * 45));
    while (!/^(sw|sh|sb|lw|add|addi) /.test(asm[machine.pc / 4])) machine.run(1);
    const { cycle, pc } = machine, change = { skipWriteAt: cycle, pc }, worlds = new Worlds(history, change), { wire, read, instruction } = worlds.firsts();
    for (const c of [cycle - 5, cycle, cycle + 1, cycle + 2, cycle + 1000, cycle + SECOND]) {
      const { a, b } = worlds.at(c), run = replay(history, change, Math.min(c, cycle));
      run.advanceTo(c);
      while (run.machine.cycle < c) {                            // it has stopped with a fault, but time goes on
        run.machine.setKeys(history.keysAt(run.machine.cycle));
        run.machine.step();
        run.machine.setKeys(history.keysAt(run.machine.cycle));
      }
      assert.ok(stateOf(b) === stateOf(run.machine) && stateOf(a) === stateOf(history.stateAt(c)));
      stopped += c > cycle + 1000 && b.halted;
    }
    if (worlds.at(cycle + 1).bits().length === 0) {              // it wrote what was there before
      assert.deepEqual([wire, read, instruction, worlds.reunion()], [null, null, null, cycle + 1]);
      continue;
    }
    differed++;
    assert.ok(wire.cycle === cycle + 1 && read.cycle === cycle && read.at === pc / 4);
    assert.ok(worlds.reunion() === null || worlds.reunion() > cycle + 1);
    assert.throws(() => worlds.historyOfB(cycle), /only a change of keys/);
  }
  t.diagnostic(`80 writes skipped: ${differed} made a difference, ${stopped} stopped the program`);
  assert.ok(differed > 20 && stopped > 0);
  // A branch that goes the other way: there the ways part.
  const machine = history.stateAt(FIRST_CYCLE + 100 * TICK);
  while (!/^b\w+ /.test(asm[machine.pc / 4])) machine.run(1);
  const worlds = new Worlds(history, { flipAt: machine.cycle }), { read, instruction } = worlds.firsts();
  assert.equal(read, null);
  assert.deepEqual([instruction.cycle, instruction.at], [machine.cycle, machine.pc / 4]);
});

test("a world whose program has stopped", () => {
  const image = compile(`
var n
fun main():
    TONE = 1000
    while 1:
        sleep()
        n += 1
        if KEYS & 2:
            halt()
`, { name: "stops" });
  const history = new History(image);
  for (const [cycle, bits] of [[100_000, 1], [150_000, 0], [300_000, 4], [350_001, 0], [400_000, 0]]) {
    history.advance(cycle - history.cycle);
    history.setKeys(bits);
  }
  const [press] = presses(history), worlds = new Worlds(history, { press, instead: 1 }), plain = plainWorlds(history, press, 1);
  const cycles = [100_000, 114_690, 114_700, 114_710, 200_000, 300_000, 300_001, 300_002, 350_001, 350_003, 399_999, 400_000];
  for (const c of cycles) assert.equal(stateOf(worlds.at(c).b), stateOf(plain.b.to(c)), `cycle ${c}`);
  assert.equal(worlds.at(400_000).b.halted, 1);
  const { instruction, variable, pixel } = worlds.firsts();
  assert.ok(variable.name === "n" && variable.a === variable.b + 1 && variable.by.b === null && pixel === null);
  assert.match(image.asm[instruction.at], /^b/);
  assert.equal(worlds.reunion(), null);
  const { stretches, a, b } = worlds.tick(200_000);
  assert.ok(stretches.length === 1 && !stretches[0].together && a.length > 0 && b.length === 0);
});

test("what cannot be asked", () => {
  const { history, list } = squares, worlds = new Worlds(history, { press: list[0] });
  assert.throws(() => worlds.at(history.cycle + 1), RangeError);
  assert.throws(() => worlds.at(1), RangeError);
  assert.throws(() => new Worlds(history, { skipWriteAt: FIRST_CYCLE + 100.5 * TICK }).at(200 * TICK), /no write to change, only wfi/);
});
