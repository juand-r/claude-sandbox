// why/causemap.mjs against its definition, by brute force: for every press a whole run from
// power-up with the keys of this press left out. A pixel belongs to the most recent press
// without which it has another colour.
//
//   node --test tests/why/causemap.test.mjs

import assert from "node:assert/strict";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { causeMap, NOBODY } from "../../why/causemap.mjs";
import { History, presses } from "../../why/history.mjs";
import { screenOf } from "../../why/moment.mjs";
import { padsWithout, plainRun, rest } from "./plain.mjs";
import { GAMES, played, program, randomFrom } from "./play.mjs";

const SECOND = 2 ** 20, SECONDS = 8, MOMENTS = 3;

/** The map from its definition: { owner, unknown }. */
function byBruteForce(history, cycle) {
  const list = presses(history).filter(p => p.down < cycle), real = plainRun(history, cycle), unknown = [];
  assert.ok(rest(real, c => history.keysAt(c)));
  const screen = screenOf(real), owner = Array(screen.length).fill(NOBODY);
  for (const press of list.toReversed()) {
    const pads = padsWithout(presses(history), [press]), machine = plainRun(history, real.cycle, pads);
    if (!rest(machine, pads)) {
      unknown.push(press.index);
      continue;
    }
    screenOf(machine).forEach((colour, i) => { if (owner[i] === NOBODY && colour !== screen[i]) owner[i] = press.index; });
  }
  return { owner, unknown };
}

for (const file of GAMES) {
  test(`the owner of every pixel in ${file}`, () => {
    const random = randomFrom(8), history = played(file, SECONDS, 6);
    for (let i = 0; i < MOMENTS; i++) {
      // The last moment is the present one, in which a key may still be down.
      const cycle = i === 0 ? history.cycle : Math.floor((0.3 + 0.7 * random()) * history.cycle), { owner, unknown } = byBruteForce(history, cycle);
      const map = causeMap(history, cycle);
      assert.deepEqual(map.presses, presses(history).filter(p => p.down < cycle));
      assert.deepEqual(map.unknown, unknown);
      assert.deepEqual([...map.owner], owner, `cycle ${cycle}`);
      const owners = new Set(owner);
      console.log(`# ${file}: ${map.presses.length} presses, ${owners.size - owners.has(NOBODY)} of them own ${owner.filter(p => p !== NOBODY).length} pixels`);
    }
  });
}

test("a key that goes down in the very cycle of a snapshot", () => {
  const history = new History(program(GAMES[0]));
  for (const [cycles, keys] of [[SECOND, 1], [SECOND / 8, 0], [SECOND, 0]]) {
    history.advance(cycles);
    history.setKeys(keys);
  }
  assert.ok(history.snapshots.some(({ cycle }) => cycle === presses(history)[0].down));
  const { owner } = causeMap(history, history.cycle);
  assert.deepEqual([...owner], byBruteForce(history, history.cycle).owner);
  assert.ok(owner.includes(0));
});

test("only the presses since a moment, step by step, and a stop on the way", () => {
  const history = played(GAMES[0], SECONDS, 6), { owner, presses: all } = causeMap(history, history.cycle);
  const since = all[Math.floor(all.length / 2)].down, late = causeMap(history, history.cycle, undefined, { since });
  assert.deepEqual([...late.owner], [...owner].map(p => p !== NOBODY && all[p].down >= since ? p : NOBODY));
  const calls = [];
  causeMap(history, history.cycle, ({ done, total, press, owner: now }) => {
    calls.push([done, total, press.index]);
    // So far the map knows the owners among the presses that it has been through.
    assert.deepEqual([...now], [...owner].map(p => p >= press.index ? p : NOBODY));
  });
  assert.deepEqual(calls, all.map((_, i) => [i + 1, all.length, all.length - 1 - i]));
  let count = 0;
  const stopped = causeMap(history, history.cycle, () => ++count < 3);
  assert.equal(count, 3);
  assert.deepEqual([...stopped.owner], [...owner].map(p => p >= all.length - 3 ? p : NOBODY));
});

test("a press without which the program breaks owns nothing, and is named", () => {
  const source = body => `var a words[4]\nvar far = 0x10000000\n\nfun main():\n    while (TIME >> 20) < 1:\n        sleep()\n        if KEYS & 1:\n            far = 1\n${body}    screen[0] = 3\n    while 1:\n        sleep()\n`;
  for (const body of ["    a[far] = 1\n", "    while far > 1:\n        far = far | 2\n"]) {
    const history = new History(compile(source(body), { name: "breaks" }));
    history.advance(SECOND / 2);
    history.setKeys(1);
    history.advance(SECOND / 4);
    history.setKeys(0);
    history.advance(SECOND);
    const { owner, unknown } = causeMap(history, history.cycle);
    assert.deepEqual(unknown, [0]);
    assert.ok(owner.every(p => p === NOBODY));
  }
});
