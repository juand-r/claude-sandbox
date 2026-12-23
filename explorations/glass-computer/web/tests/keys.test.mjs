// The keys of the visitor:   node --test web/tests/keys.test.mjs
//
// Fingers press at any moment, at any speed of the machine. Every press must reach the pads
// once, in the right order, and the program must see it. In node, without a browser.
import assert from "node:assert/strict";
import { test } from "node:test";
import { compile } from "../../lang/pane.mjs";
import { CLOCK, TICK } from "../src/engine.js";
import { Hand } from "../src/hand.js";
import { boot, dice } from "./node.mjs";

const KEYS = 6, FRAME = 1 / 60;

// This program counts for every key how often it has gone down since it looked last.
const COUNTS = `
var counts words[6]
var before

fun main():
    while 1:
        now = KEYS
        for i in 0..6:
            counts[i] += (now & ~before) >> i & 1
        before = now
        sleep()
`;

/** The machine with the counting program, and a record of what came to the pads. */
async function start() {
  const { machine } = await boot(), record = [];
  machine.recorded = null;
  machine.past = { keys: (cycle, bits) => record.push([cycle, bits]), follow() {}, powerUp() {} };
  machine.restart(compile(COUNTS));
  const hand = machine.hand = new Hand(machine, () => true), at = (machine.program.debug.globals.find(({ name }) => name === "counts").addr - 0x20000) / 4;
  record.length = 0;
  return { machine, hand, record, counts: () => [...machine.engine.ram.subarray(at, at + KEYS)] };
}
/** How often each key goes down in a list of [when, bits]. */
function downs(changes) {
  const out = new Array(KEYS).fill(0);
  let before = 0;
  for (const [, bits] of changes) { for (let k = 0; k < KEYS; k++) out[k] += ((bits & ~before) >> k) & 1; before = bits; }
  return out;
}

for (const rate of [16 * CLOCK, CLOCK, CLOCK / 8, 65536, 2000]) test(`no press is lost or doubled at ${rate} cycles per second`, async (t) => {
  const { machine, hand, record, counts } = await start(), random = dice(rate + 1), fingers = [];
  machine.rate = rate;
  let bits = 0;
  // Two seconds of nervous fingers, then time for the machine to come to an end with them.
  for (let frame = 0; frame < 120; frame++) {
    for (let n = random(3); n > 0; n--) { hand.hold(bits ^= 1 << random(KEYS)); fingers.push([frame, bits]); }
    machine.advance(FRAME);
  }
  hand.hold(bits = 0);
  fingers.push([120, 0]);
  for (let k = 0; k < 1e5 && hand.count; k++) machine.advance(FRAME);
  for (let k = 0; k < 40; k++) machine.go(TICK / 8);
  const wanted = downs(fingers);
  t.diagnostic(`${wanted} presses, ${record.length} changes at the pads`);
  assert.ok(wanted.every((n) => n > 3));
  assert.deepEqual(downs(record), wanted, "on the pads");
  assert.deepEqual(counts(), wanted, "in the program");
  assert.equal(machine.keys, 0);
});

test("at real time a key comes to its pad at once", async () => {
  const { machine, hand, record } = await start(), random = dice(3);
  machine.rate = CLOCK;
  for (let press = 0; press < 40; press++) {
    for (const bits of [1 << (press % KEYS), 0]) {
      const { cycle } = machine.engine;
      hand.hold(bits);
      assert.deepEqual(record.at(-1), [cycle, bits], `press ${press}`);
      for (let k = 3 + random(5); k > 0; k--) machine.advance(FRAME);        // three pictures or more, as a hand does it
    }
  }
});

test("keys that are down for long stay down, together", async () => {
  const { machine, hand, record } = await start();
  machine.rate = CLOCK;
  hand.hold(0b000101);
  for (let k = 0; k < 60; k++) { machine.advance(FRAME); hand.hold(0b000101); }
  hand.hold(0b000100);
  machine.advance(FRAME);
  assert.deepEqual(record.map(([, bits]) => bits), [0b000101, 0b000100]);
  assert.equal(machine.keys, 0b000100);
});
