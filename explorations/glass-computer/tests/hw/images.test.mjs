// Real programs on engine G: the official RISC-V tests, every compiled program in
// build/, and every recorded run (docs/ARCHITECTURE.md, sections 7.1 and 7.6).
//
//     node --test tests/hw/images.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { Machine } from "../../emu/machine.mjs";
import { check, play } from "../../emu/runs.mjs";
import { buildAll } from "../emu/riscv-tests/build.mjs";
import { Gates, ROOT } from "./gates.mjs";
import { compare, randomFrom } from "./lockstep.mjs";

const g = await Gates.open();

const LIMIT = 100000;                  // cycles; the longest test needs a few thousand
for (const image of buildAll()) {
  test(`rv32ui ${image.name}`, () => {
    // As in tests/emu/riscv-tests.test.mjs: a0 is 0 and gp 1 after success.
    const e = new Machine(image);
    g.load(image);
    g.powerUp();
    assert.equal(g.run(LIMIT), e.run(LIMIT));
    assert.deepEqual([g.halted, g.fault, g.regs[10], g.regs[3]], [1, 0, 0, 1]);
    compare(g, e, image.name);
  });
}

/** Two engines behind the interface of one, for play(): they run side by side and
 *  are compared again and again. */
class Pair {
  static STRETCH = 9973;               // cycles between comparisons; prime, so that it drifts through the ticks
  constructor(a, b, name) { Object.assign(this, { a, b, name }); }
  get cycle() { return this.b.cycle; }
  get reset() { return this.b.reset; }
  get pc() { return this.b.pc; }
  powerUp() { this.a.powerUp(); this.b.powerUp(); }
  setReset(on) { this.a.setReset(on); this.b.setReset(on); }
  setKeys(bits) { this.a.setKeys(bits); this.b.setKeys(bits); }
  run(n) {
    let done = 0, ran = 0;
    do {
      ran = this.a.run(Math.min(Pair.STRETCH, n - done));
      assert.equal(ran, this.b.run(Math.min(Pair.STRETCH, n - done)));
      compare(this.a, this.b, `${this.name} before cycle ${this.cycle}`);
      done += ran;
    } while (done < n && ran === Pair.STRETCH);
    return done;
  }
}

// Three seconds of every program, with keys that change eight times a second. A
// program may halt.
const SECOND = 1048576, KEYS_PER_SECOND = 8;
const images = readdirSync(join(ROOT, "build")).filter((n) => n.endsWith(".json"))
  .map((n) => JSON.parse(readFileSync(join(ROOT, "build", n), "utf8"))).filter((i) => i.rom && i.tables && i.asm);
test("compiled programs", { skip: images.length ? false : "there are none yet" }, async (t) => {
  for (const image of images) {
    await t.test(image.name, () => {
      const pair = new Pair(g, new Machine(image), image.name), random = randomFrom(1);
      g.load(image);
      pair.powerUp();
      pair.setReset(1); pair.run(2); pair.setReset(0);
      while (pair.cycle < 3 * SECOND && pair.run(SECOND / KEYS_PER_SECOND) === SECOND / KEYS_PER_SECOND) pair.setKeys(Math.floor(random() * 64));
      assert.equal(g.fault, 0, `fault at 0x${g.pc.toString(16)}`);
      t.diagnostic(`${image.name}: ${pair.cycle} cycles${g.halted ? ", then it halted" : ""}`);
    });
  }
});

const runs = join(ROOT, "tests", "runs");
const names = existsSync(runs) ? readdirSync(runs).filter((n) => n.endsWith(".json")) : [];
test("recorded runs", { skip: names.length ? false : "there are none yet" }, async (t) => {
  for (const name of names) {
    const run = JSON.parse(readFileSync(join(runs, name), "utf8"));
    const image = JSON.parse(readFileSync(join(ROOT, "build", `${run.program}.json`), "utf8"));
    await t.test(name, () => {
      g.load(image);
      check(g, run);
      const pair = new Pair(g, new Machine(image), name);
      play(pair, run);
      t.diagnostic(`${name}: ${pair.cycle} cycles`);
    });
  }
});
