// The logarithmic clock of two worlds, and its sentences: every number and name in them is
// compared with the two runs themselves, for presses of the recorded games in tests/runs/.
//
//   node --test web/tests/world-words.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { History, KEY_DELAY, KEY_NAMES, presses } from "../../why/history.mjs";
import { Circuit } from "../../why/wires.mjs";
import { Worlds } from "../../why/worlds.mjs";
import { amounts } from "../src/bits.js";
import { LogClock, brief } from "../src/growth.js";
import { decisive, endOf, momentsOf, question } from "../src/world-words.js";

const json = (name) => JSON.parse(readFileSync(new URL(`../../${name}`, import.meta.url))), CLOCK = 2 ** 20, SCREEN_W = 128;
// Recorded games, the seconds of them that are used, and the presses to be taken out: some of them change the
// whole game, some leave no trace. A number after a plus: another key is pressed instead, so many places further on.
const GAMES = { nudge: [null, "0 5 11 17 23 29 36 44 52 60 68 5+1 17+4 40+3"], over: [30, "1 2 7 19 33 48+5"], short: [null, "1 2 4 6"] };
const TOTALS = { wires: 3372, memory: 49152, pixels: 18432 };

const parts = { netlist: json("build/netlist.json"), gates: json("build/gates.json"), fets: json("build/fets.json") }, module = new WebAssembly.Module(readFileSync(new URL("../../build/gates.wasm", import.meta.url)));
function game(name) {
  const run = json(`tests/runs/${name}.json`), program = json(`build/${run.program}.json`), history = new History(program), end = Math.min(run.cycles, (GAMES[name][0] ?? Infinity) * CLOCK);
  for (const [cycle, bits] of run.keys) { if (cycle >= end) break; history.advance(cycle - history.cycle); history.setKeys(bits); }
  history.advance(end - history.cycle);
  return { program, history, chip: { circuit: new Circuit(parts, program), module } };
}
const number = (text) => Number(text.replaceAll(",", ""));
const pixelOf = (ram, x, y) => { const i = SCREEN_W * y + x; return (ram[i >> 4] >>> (2 * (i & 15))) & 3; };
/** What a global variable has in a memory. */
const valueOf = (program, ram, { variable, index }) => {
  const { addr, elem, signed } = program.debug.globals.find(({ name }) => name === variable), at = addr - 0x20000 + (index ?? 0) * elem, bits = 8 * elem;
  const value = Number(BigInt.asUintN(bits, BigInt(ram[at >> 2] >>> (8 * (at & 3)))));
  return signed && value >= 2 ** (bits - 1) ? value - 2 ** bits : value;
};
const lineOf = (program, at) => program.debug.stmts[program.debug.stmt[at]]?.line;

test("every sentence about a press says what the two runs show", (t) => {
  const told = { presses: 0, "no trace": 0, wire: 0, ways: 0, number: 0, pixel: 0, unseen: 0 };
  for (const name of Object.keys(GAMES)) {
    const { program, history, chip } = game(name), list = presses(history);
    for (const which of GAMES[name][1].split(" ")) {
      const [n, further] = which.split("+").map(Number), press = list[n], instead = further ? (press.key + further) % KEY_NAMES.length : null, change = { press, instead }, about = `${name}, press ${which}`;
      const worlds = new Worlds(history, change, chip), firsts = worlds.firsts(), meet = worlds.reunion(), at = (cycle) => { const { a, b } = worlds.at(cycle); return [a.snapshot(), b.snapshot()]; };
      const moments = momentsOf({ program, change, wireCount: TOTALS.wires }, { firsts, variable: decisive(firsts), wires: worlds.at(press.down).countWires() });
      told.presses++;
      assert.ok(moments.every(({ cycle }, i) => i === 0 || cycle >= moments[i - 1].cycle), `${about}: the moments come in order`);
      for (const m of moments) {
        const [a, b] = at(m.cycle), [a0, b0] = at(m.cycle - 1), text = m.text.replaceAll("`", "");
        told[m.id]++;
        if (m.id === "wire") {
          assert.equal(a.keys ^ b.keys, (1 << press.key) | (instead === null ? 0 : 1 << instead), `${about}: the pads that differ`);
          assert.equal(number(/whole chip ([\d,]+) wires/.exec(text)[1]), worlds.at(m.cycle).countWires());
          assert.match(text, new RegExp(`The pad of the ${KEY_NAMES[press.key]} key`));
        }
        if (m.id === "ways") {
          assert.equal(a0.pc, b0.pc, `${about}: one cycle before, both are at the same instruction`);
          assert.deepEqual(m.place.places, [{ instruction: a.pc >>> 2 }, { instruction: b.pc >>> 2 }]);
          assert.equal(m.code.line, lineOf(program, a0.pc >>> 2));
          const lines = [...text.matchAll(/in line (\d+)/g)].map((v) => Number(v[1]));
          if (lines.length) assert.deepEqual(lines, [lineOf(program, a.pc >>> 2), lineOf(program, b.pc >>> 2)], text);
        }
        if (m.id === "number") {
          const values = /is (-?\d+) with .* and (-?\d+) with/.exec(text);
          assert.deepEqual([valueOf(program, a.ram, m.place), valueOf(program, b.ram, m.place)], [Number(values[1]), Number(values[2])], `${about}: ${text}`);
          assert.equal(valueOf(program, a0.ram, m.place), valueOf(program, b0.ram, m.place), `${about}: ${m.place.variable} was the same before`);
          assert.ok(m.short.includes(`${values[1]} with`) && m.short.includes(`, ${values[2]} with`));
        }
        if (m.id === "pixel") {
          const [x, y] = m.place.pixel, [p, q] = [a, b].map(({ ram }) => pixelOf(ram, x, y));
          assert.notEqual(p, q);
          assert.equal(pixelOf(a0.ram, x, y), pixelOf(b0.ram, x, y), `${about}: the pixel was the same before`);
          assert.match(text, p && q ? /of one colour with .* and of another with/ : p ? /lit with .* and dark with/ : /dark with .* and lit with/);
        }
      }
      const until = history.cycle, [a, b] = at(until), counts = { ...amounts(a, b), wires: worlds.at(until).countWires() }, end = endOf({ change, totals: TOTALS }, { firsts, meet, until, counts });
      if (!firsts.read) told.unseen++;
      if (meet !== null) {
        told["no trace"]++;
        assert.equal(worlds.at(meet).bits().length, 0, about);
        assert.notEqual(worlds.at(meet - 1).bits().length, 0, about);
        assert.ok(end.text.includes(`${brief(meet - press.down)} after the press both worlds are the same in every bit.`), end.text);
      } else if (counts.memory) {
        const [, bits, , pixels] = /^([\d,]+) bits of memory of ([\d,]+) and ([\d,]+) pixels/.exec(end.text);
        let different = 0, inMemory = 0;
        a.ram.forEach((v, i) => { for (let x = v ^ b.ram[i]; x; x &= x - 1) inMemory++; });
        for (let i = 0; i < TOTALS.pixels; i++) different += pixelOf(a.ram, i % SCREEN_W, Math.floor(i / SCREEN_W)) !== pixelOf(b.ram, i % SCREEN_W, Math.floor(i / SCREEN_W));
        assert.equal(number(pixels), different, about);
        assert.equal(number(bits), inMemory, about);
      }
      assert.match(question(change, "the autopilot", until).if, instead === null ? /^What if it had not\?$/ : new RegExp(`^What if it had been the ${KEY_NAMES[instead]} key\\?$`));
    }
  }
  t.diagnostic(Object.entries(told).map(([what, n]) => `${what} ${n}`).join(", "));
  assert.ok(told.presses >= 20 && told["no trace"] >= 3, "there are enough presses, and some that leave no trace");
});

test("a press that begins and ends between two looks at the keys has never been seen", () => {
  const TICK = 16384, program = json("build/blocks.json"), history = new History(program);
  history.advance(20 * TICK + 5000);
  history.setKeys(1);
  history.advance(3000);
  history.setKeys(0);
  history.advance(4 * TICK);
  const [press] = presses(history), change = { press, instead: null }, worlds = new Worlds(history, change, { circuit: new Circuit(parts, program), module }), firsts = worlds.firsts(), meet = worlds.reunion(), until = history.cycle;
  const moments = momentsOf({ program, change, wireCount: TOTALS.wires }, { firsts, variable: decisive(firsts), wires: worlds.at(press.down).countWires() });
  assert.deepEqual(moments.map(({ id }) => id), ["wire"]);
  const end = endOf({ change, totals: TOTALS }, { firsts, meet, until, counts: { registers: 0, memory: 0, pixels: 0, wires: 0 } });
  assert.match(end.text, /^The program never saw this press: it began and ended between two looks at the keys\. 2\.86 ms after the press both worlds are the same in every bit\./);
});

test("the logarithmic clock goes both ways and knows the short piece before the look", () => {
  const down = 1000, WIDTH = 1100;
  for (const [look, before, delay] of [[down + 2, 44, KEY_DELAY], [down + 15000, 150, KEY_DELAY], [null, 150, KEY_DELAY], [down + 1, 44, 0], [down + 600000, 150, 0]]) for (const after of [50, 5000, 3e6, 60 * CLOCK]) {
    const zero = look ?? down, until = zero + after, clock = new LogClock({ down, look, until, width: WIDTH, before, delay });
    assert.equal(clock.x(down), 0);
    assert.ok(Math.abs(clock.x(until) - WIDTH) < 1e-6);
    assert.equal(clock.cycleAt(clock.x(until)), until);
    let last = -1;
    for (let x = 0; x <= WIDTH; x += 7) {
      const cycle = clock.cycleAt(x);
      assert.ok(cycle >= down && cycle <= until && cycle >= last, `${x}: ${cycle}`);
      // One clock cycle can be wider than a step of the slider. Then the place may be off by half a cycle.
      assert.ok(Math.abs(clock.x(cycle) - x) <= Math.max(1e-6, clock.x(cycle + 1) - clock.x(cycle - 1)), `x ${x} is cycle ${cycle} at ${clock.x(cycle)}`);
      last = cycle;
    }
    // A power of ten of a microsecond stands where it belongs.
    for (const { x, label } of clock.ticks().filter(({ label }) => label)) {
      const [, n, unit] = /^([\d.]+)\s(\D+)$/.exec(label), cycles = Number(n) * { "\u00b5s": 1e-6, ms: 1e-3, s: 1 }[unit] * CLOCK;
      assert.ok(Math.abs(clock.x(zero + cycles) - x) < 1e-6, label);
    }
  }
});
