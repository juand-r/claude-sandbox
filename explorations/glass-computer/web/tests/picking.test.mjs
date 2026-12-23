// What is under the pointer:   node --test web/tests/picking.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { LAYERS } from "../src/look.js";
import { CLOCK } from "../src/engine.js";
import { NEAR } from "../src/places.js";
import { boot, dice } from "./node.mjs";

const { chip, program, machine, demo, places, camera, inspector } = await boot(), random = dice(11);
demo.begin(8 * CLOCK);
machine.advance(0.05);
const middle = ([x0, y0, x1, y1]) => [(x0 + x1) / 2, (y0 + y1) / 2];
/** The thing at a point of the chip, seen with zoom z somewhere near the middle of the window. */
function pick([x, y], z, reach = 0) {
  Object.assign(camera, { x: x + (random(200) - 100) / z, y: y + (random(200) - 100) / z, z });
  return inspector.at(...camera.toScreen(x, y), reach);
}
/** Memory blocks and bond pads answer for themselves, not for a single wire. */
const special = (x, y) => [...chip.macros, ...chip.pads].some((m) => x >= m.x && x <= m.x + m.w && y >= m.y && y <= m.y + m.h);

test("a wire is found by its uppermost visible layer", () => {
  const { rects, layerNames } = chip, seen = (z) => layerNames.map((n) => /^(poly|m\d)$/.test(n) && LAYERS[n].alpha(z) > 0.1);
  let tried = 0;
  while (tried < 400) {
    const i = random(rects.total), [x, y] = middle([rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]]), z = 3, visible = seen(z);
    if (!visible[rects.layerOf[i]] || rects.net[i] === 0xFFFF || special(x, y)) continue;
    // All pieces at this point, by hand.
    const here = [];
    for (let k = 0; k < rects.total; k++) if (visible[rects.layerOf[k]] && rects.net[k] !== 0xFFFF && rects.x0[k] <= x && rects.x1[k] >= x && rects.y0[k] <= y && rects.y1[k] >= y) here.push(k);
    const signals = here.filter((k) => rects.net[k] > 1), from = signals.length ? signals : here, top = Math.max(...from.map((k) => rects.layerOf[k]));
    const found = pick([x, y], z), expected = new Set(from.filter((k) => rects.layerOf[k] === top).map((k) => `net ${rects.net[k]}`));
    // Supply wires lose against a signal only when that lies less than three layers below.
    if (signals.length && signals.length < here.length) assert.match(found.key, /^net /); else assert.ok(expected.has(found.key), `${found.key} instead of ${[...expected]} at ${x}, ${y}`);
    tried++;
  }
});

test("a finger may miss a wire by a few pixels, a mouse may not", () => {
  const { rects, layerNames } = chip, z = 4, miss = 4 / z, clear = 9 / z;       // pixels divided by zoom
  const wire = layerNames.map((n) => /^(poly|m\d)$/.test(n));
  let tried = 0;
  for (let k = 0; k < 40000 && tried < 100; k++) {
    const i = random(rects.total);
    if (!/^m[345]$/.test(layerNames[rects.layerOf[i]]) || rects.net[i] < 2 || rects.net[i] === 0xFFFF) continue;
    const x = (rects.x0[i] + rects.x1[i]) / 2, y = rects.y1[i] + miss;
    if (special(x, y)) continue;
    // Nothing else may lie nearly as close to the finger.
    let alone = true;
    chip.pickGrid.near(x - clear, y - clear, x + clear, y + clear, (o) => {
      if (wire[rects.layerOf[o]] && rects.net[o] !== rects.net[i] && rects.net[o] !== 0xFFFF && rects.x1[o] >= x - clear && rects.x0[o] <= x + clear && rects.y1[o] >= y - clear && rects.y0[o] <= y + clear) alone = false;
      if (rects.net[o] === rects.net[i] && wire[rects.layerOf[o]] && rects.x1[o] >= x && rects.x0[o] <= x && rects.y1[o] >= y && rects.y0[o] <= y) alone = false;
    });
    if (!alone) continue;
    tried++;
    assert.equal(pick([x, y], z, 14)?.key, `net ${rects.net[i]}`);
    assert.notEqual(pick([x, y], z, 0)?.key, `net ${rects.net[i]}`);
  }
  console.log(`  ${tried} wires that stand alone`);
  assert.ok(tried > 30, "too few wires stand alone, so the test says little");
});

test("every transistor is found, with its kind and the wire on its gate", () => {
  const { transistors: t } = chip;
  for (let k = 0; k < 400; k++) {
    const i = random(t.count), thing = pick(middle([t.x0[i], t.y0[i], t.x1[i], t.y1[i]]), 25);
    assert.equal(thing.title, t.kind[i] === 1 ? "P transistor" : "N transistor");
    assert.deepEqual(thing.actions[0][1], { net: chip.nets[t.net[i]] });
  }
});

test("gates are found between their wires", () => {
  let gates = 0;
  for (let k = 0; k < 300; k++) {
    const c = random(chip.cells.count), thing = pick(middle(places.cellRect(c)), 0.7);       // wires are offered from 0.9 on
    assert.equal(thing.key, `gate ${c}`);
    gates++;
  }
  assert.equal(gates, 300);
});

test("pixels and memory cells show their bits", () => {
  const { ram } = machine.engine, bit = (row, column) => (ram[row * 8 + (column >> 5)] >>> (column & 31)) & 1;
  for (let k = 0; k < 400; k++) {
    const x = random(128), y = random(144), far = pick(middle(places.pixel(x, y)), camera.fit);
    assert.equal(far.key, `pixel ${x} ${y}`);
    assert.equal(far.value(), ["dark", "teal", "amber", "white"][bit(y, 2 * x) + 2 * bit(y, 2 * x + 1)]);
    const column = random(256), row = random(192), near = pick(middle(places.ramBits(0x20000 + 32 * row + (column >> 3), column & 7, 1)), 2);
    assert.equal(near.key, `cell ${column} ${row}`);
    assert.equal(near.value(), `bit = ${bit(row, column)}`);
  }
});

test("inside a memory cell the two storage nodes are opposite, also in turned cells", () => {
  const cell = chip.templates.ram_cell, node = (role) => cell.rects.find((r) => r[0] === "m1" && r[5] === role);
  for (let k = 0; k < 200; k++) {
    const column = random(256), row = random(192), of = (role) => pick(middle(inspector.placed(places.ram, node(role), column, row)), 20);
    const q = of("q"), qb = of("qb");
    assert.equal(q.key, `node q ${column} ${row}`);
    assert.equal(qb.key, `node qb ${column} ${row}`);
    assert.notEqual(q.value(), qb.value());
  }
});

test("rows and bits of the program are the right ones", () => {
  const { rom, asm, debug } = program;
  for (let k = 0; k < 400; k++) {
    const i = random(rom.length), b = random(32);
    assert.equal(pick(middle(places.instruction(i)), 1).title, asm[i]);
    assert.match(pick(middle(places.romBit(i, b)), 8).title, new RegExp(`^Bit ${b} of instruction ${i}: a ${(rom[i] >>> b) & 1 ? "one" : "zero"}$`));
    const f = debug.functions.find((v) => i >= v.start && i < v.end);
    assert.equal(pick(middle(places.instruction(i)), 0.2).key, `function ${f.name}`);
  }
});

test("variables have their name and value", () => {
  const view = new DataView(machine.engine.ram.buffer, machine.engine.ram.byteOffset, 6144);
  for (const g of program.debug.globals) {
    if (g.addr < 0x20000 + 4608) continue;                      // the screen
    const k = random(g.count), at = g.addr - 0x20000 + k * g.elem, thing = pick(middle(places.variable(g.name, k)[0]), 1);
    assert.equal(thing.title, g.count > 1 ? `${g.name}[${k}]` : g.name);
    const v = g.elem === 4 ? view.getInt32(at, true) : g.elem === 2 ? view.getUint16(at, true) : view.getUint8(at);
    assert.equal(thing.value(), `= ${String(v).replace("-", "\u2212")}`);
  }
});

test("the path at any point leads to places that exist", () => {
  const { w, h } = chip.die;
  for (let k = 0; k < 3000; k++) {
    Object.assign(camera, { x: random(w), y: random(h), z: camera.fit * 1.2 ** random(50) });
    for (const [name, place] of inspector.path()) {
      const [x0, y0, x1, y1] = places.resolve(place);
      assert.ok(name && x1 > x0 && y1 > y0, `${name}: ${JSON.stringify(place)}`);
    }
  }
});

test("the path names the unit of the gate in the middle", () => {
  const { cells } = chip;
  for (let k = 0; k < 400; k++) {
    const c = random(cells.count), [x, y] = middle(places.cellRect(c)), unit = chip.units.find((u) => u.id === cells.unit[c]);
    Object.assign(camera, { x, y, z: 1.5 });
    const names = inspector.path().map(([name]) => name), expected = /^(rom|tab)sel$/.test(unit.id) ? "Choice of the block" : unit.title;
    assert.ok(names.includes(expected), `${names.join(" > ")} over a gate of ${unit.id}`);
  }
});

test("the path ends with an area that is wholly in view", () => {
  for (const [area, name] of [["programMemory", "Program"], ["processor", "Processor"], ["screen", "Screen"]]) {
    Object.assign(camera, camera.viewOf(places.resolve({ area }), 0.05));
    assert.deepEqual(inspector.path().map(([n]) => n), ["Chip", name]);
  }
  // A dive names what it frames, which is not in the middle of the window.
  const [x, y] = middle(places.unit("adder"));
  Object.assign(camera, { x: x + 100, y: y - 300, z: 1 });
  assert.equal(inspector.path({ x, y }).map(([n]) => n)[2], chip.units.find((u) => u.id === "adder").title);
});

test("the card of an instruction quotes its source line and the comment beside it", () => {
  const { rom, debug } = program, lines = debug.source.split("\n");
  let notes = 0;
  for (let i = 0; i < rom.length; i++) {
    const { text } = pick(middle(places.instruction(i)), 1.5), line = debug.line[i], { doc } = debug.stmts.find((s) => s.id === debug.stmt[i]) ?? {};
    if (line) assert.ok(text.includes(`line ${line}: \u201c${lines[line - 1].split("#")[0].trim()}\u201d`), text); else assert.doesNotMatch(text, /Made from/);
    if (doc) { notes++; assert.ok(text.toLowerCase().includes(doc.toLowerCase()), `${text} does not say: ${doc}`); }
  }
  console.log(`  ${rom.length} instructions, ${notes} with a comment`);
});

test("anything that can be pointed at has a name, a sentence and a value that can be asked", () => {
  const { w, h } = chip.die, kinds = new Map();
  let lit = 0;
  for (let k = 0; k < 6000; k++) {
    const at = [random(w) + 0.5, random(h) + 0.5], z = camera.fit * 1.2 ** random(45), thing = pick(at, z);
    if (!thing) continue;
    assert.ok(thing.title && /[.!?]$/.test(thing.text), JSON.stringify(thing));
    assert.equal(typeof thing.value(), "string");
    assert.doesNotMatch(thing.title + thing.text + thing.value(), /undefined|NaN|null|\[object/);
    for (const [label, place] of thing.actions) { assert.ok(label); places.resolve(place); }
    // What lights up must include the piece that was pointed at; double click must lead there.
    const shapes = thing.shapes(), holds = ([x0, y0, x1, y1]) => x0 <= at[0] + 0.3 && x1 >= at[0] - 0.3 && y0 <= at[1] && y1 >= at[1];
    if (shapes.length && !/^(pad|rom) /.test(thing.key)) { lit++; assert.ok(shapes.some(holds), `${thing.key} lights up elsewhere`); }
    // The rectangle of a unit leaves out its few strays, so there the outline has to come near.
    const kind = thing.key.split(" ")[0], [px, py] = at, near = ([x0, y0, x1, y1]) => Math.max(x0 - px, px - x1, y0 - py, py - y1) <= NEAR;
    if (kind === "unit") assert.ok(thing.outline.some(near), `${thing.key} is far away`);
    else if (thing.place && !thing.place.function) assert.ok(holds(places.resolve(thing.place)), `${thing.key} is not at ${JSON.stringify(thing.place)}`);
    kinds.set(kind, (kinds.get(kind) ?? 0) + 1);
  }
  console.log(`  ${lit} things with shapes; ${[...kinds].map(([k, n]) => `${k} ${n}`).join(", ")}`);
  assert.ok(lit > 500);
});
