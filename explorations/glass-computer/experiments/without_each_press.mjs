// What becomes of one key press? Every press of a recorded run is taken out in turn, all
// others stay, and the two worlds are compared from the press to the end of the run.
//
//   node experiments/without_each_press.mjs RUN PART PARTS     one part of the presses
//   node experiments/without_each_press.mjs RUN --summary      joins the parts and prints the counts
//
// RUN is a name in tests/runs/. Results: build/presses/RUN.PART.json, then build/presses/RUN.json:
//   { program, image_crc32, cycles, after: [cycles], presses: [{ index, key, down, up,
//     reunion, pixels: [...], memory: [...] }] }
// after[i] are moments after the press, evenly spaced on a logarithmic axis. pixels[i] and
// memory[i] say how many pixels and how many bits of the RAM differ then (shorter lists if the
// run ends before). reunion: the first cycle from which on nothing differs any more, or null.
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { CYCLES_PER_SECOND, History, presses } from "../why/history.mjs";
import { Worlds } from "../why/worlds.mjs";

const ROOT = new URL("..", import.meta.url).pathname, OUT = `${ROOT}build/presses/`;
const POINTS_PER_DECADE = 10, LAST_DECADE = 8;       // from 1 cycle to 100 million cycles
const AFTER = Array.from({ length: LAST_DECADE * POINTS_PER_DECADE + 1 }, (_, i) => Math.round(10 ** (i / POINTS_PER_DECADE))).filter((c, i, all) => c !== all[i - 1]);

const [, , name, part, parts] = process.argv;
if (!name || !part) throw new Error("usage: without_each_press.mjs RUN PART PARTS | RUN --summary");
mkdirSync(OUT, { recursive: true });
if (part === "--summary") summary(name); else measure(name, Number(part), Number(parts));

/** The recorded run as a History. */
function play(run) {
  const history = new History(JSON.parse(readFileSync(`${ROOT}build/${run.program}.json`)));
  for (const [cycle, bits] of run.keys) {
    history.advance(cycle - history.cycle);
    history.setKeys(bits);
  }
  history.advance(run.cycles - history.cycle);
  return history;
}

function measure(name, part, parts) {
  const run = JSON.parse(readFileSync(`${ROOT}tests/runs/${name}.json`)), history = play(run), start = performance.now();
  const results = presses(history).filter(({ index }) => index % parts === part).map((press) => {
    const worlds = new Worlds(history, { press, instead: null }), both = worlds.at(press.down), pixels = [], memory = [];
    for (const after of AFTER) {
      if (press.down + after > history.cycle) break;
      both.advanceTo(press.down + after);
      const amounts = both.amounts();
      pixels.push(amounts.pixels);
      memory.push(amounts.memory);
    }
    return { ...press, reunion: worlds.reunion(), pixels, memory };
  });
  const { program, image_crc32, cycles } = run;
  writeFileSync(`${OUT}${name}.${part}.json`, JSON.stringify({ program, image_crc32, cycles, after: AFTER, presses: results }));
  console.log(`${name}, part ${part} of ${parts}: ${results.length} presses in ${((performance.now() - start) / 1000).toFixed(0)} s`);
}

function summary(name) {
  const parts = readdirSync(OUT).filter((f) => new RegExp(`^${name}\\.\\d+\\.json$`).test(f)).map((f) => JSON.parse(readFileSync(OUT + f)));
  if (new Set(parts.map((p) => p.image_crc32)).size !== 1) throw new Error("the parts were made with different programs");
  const all = { ...parts[0], presses: parts.flatMap((p) => p.presses).sort((a, b) => a.index - b.index) };
  if (all.presses.some((p, i) => p.index !== i)) throw new Error("some presses are missing");
  writeFileSync(`${OUT}${name}.json`, JSON.stringify(all));
  const gone = all.presses.filter((p) => p.reunion !== null), median = (list) => list.sort((a, b) => a - b)[list.length >> 1];
  console.log(`${name}: ${all.presses.length} presses. ${gone.length} leave no trace in the end, half of them after ${(median(gone.map((p) => p.reunion - p.down)) / CYCLES_PER_SECOND).toFixed(2)} s or less`);
  for (const seconds of [0.1, 1, 5, 10, 20]) {
    const i = AFTER.findLastIndex((c) => c <= seconds * CYCLES_PER_SECOND), there = all.presses.filter((p) => p.pixels.length > i), some = there.filter((p) => p.pixels[i] > 0);
    if (there.length > 0) console.log(`  after ${seconds} s: ${some.length} of ${there.length} pictures differ, half of these in ${median(some.map((p) => p.pixels[i]))} pixels or more`);
  }
}
