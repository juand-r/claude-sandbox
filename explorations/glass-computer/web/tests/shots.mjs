// Takes pictures of the page at fixed places, from the whole chip to one transistor:
//
//   node web/tests/shots.mjs FOLDER [desk|phone|all] [standin|build|folder with data] [name ...]
//
// The recorded game starts at the same moment in every run, so two sets can be compared.
// Every line printed is: file, zoom, draw calls, rectangles. At the end the pictures are
// reduced to 256 colours, which makes the files four times smaller.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { open } from "./browser.mjs";

const PYTHON = join(dirname(fileURLToPath(import.meta.url)), "../../.venv/bin/python");
const SMALLER = "import sys\nfrom PIL import Image\nfor name in sys.argv[1:]: Image.open(name).convert('RGB').quantize(256).save(name, optimize=True)";
const SIZES = { desk: { width: 1400, height: 900 }, phone: { width: 390, height: 844, ratio: 2, touch: true } };

// place: a name of a place (docs/DIVE.md) or { at: [x, y] } in chip units with a zoom z in
// pixels per lambda. margin: free share of the window around it. seconds: how long the
// machine runs there. point: put the pointer on this place. pin: click it.
const SHOTS = [
  { name: "01-whole-chip", place: { whole: true }, margin: 0.015, seconds: 1.2 },
  { name: "02-screen", place: { pixelBox: [20, 84, 112, 143] }, margin: 0, seconds: 0.5 },
  { name: "03-pixels", place: { pixel: [60, 133] }, z: 1.0, seconds: 0.4 },
  { name: "04-memory-cells", place: { pixel: [60, 133] }, z: 5.5, seconds: 1.5 },
  { name: "05-inside-one-cell", place: { litBit: true }, margin: 0.06, seconds: 1.5 },
  { name: "06-working-memory", place: { variable: "column" }, z: 0.8, seconds: 0.5 },
  { name: "07-program", place: { area: "programMemory" }, margin: 0.02, seconds: 0.5 },
  { name: "08-functions", place: { function: "move_left" }, z: 0.42, seconds: 0.5 },
  { name: "09-source-lines", place: { function: "move_left" }, z: 1.5, seconds: 1.0 },
  { name: "10-instructions", place: { running: true }, z: 5, seconds: 2.5 },
  { name: "11-one-bit", place: { runningBit: 9 }, z: 34, seconds: 2.5 },
  { name: "12-processor", place: { area: "processor" }, margin: 0.02, seconds: 0.6 },
  { name: "13-adder", place: { unit: "adder", bit: 4 }, z: 0.95, seconds: 1.5 },
  { name: "14-gates", place: { unit: "adder", bit: 4 }, z: 3.3, seconds: 3 },
  { name: "15-one-gate", place: { gate: "adder", type: "XOR2" }, margin: 0.1, seconds: 3 },
  { name: "16-one-transistor", place: { transistorOf: "adder", type: "XOR2" }, z: 48, seconds: 3 },
  { name: "17-a-wire", place: { unit: "adder", bit: 4 }, z: 1.6, seconds: 2, pin: { bus: "sum", bit: 4 } },
];

/** Runs in the page: goes to a place, lets the machine run there, returns what was drawn. */
function visit({ place, z, margin = 0.15, seconds }) {
  const { camera, places, machine, chip = places.chip, renderer } = glass;
  const own = (unit, type) => { const { cells } = chip; for (let i = 0; i < cells.count; i++) if (cells.unit[i] === unit && cells.types[cells.type[i]] === type && cells.bit[i] === 4) return places.cellRect(i); throw new Error(`no ${type} in ${unit}`); };
  // The instruction shown must be one that is really carried out, and awake.
  const awake = () => { machine.rate = 1048576; for (let k = 0; k < 400 && machine.asleep; k++) machine.advance(0.0002); return machine.engine.words[machine.engine.busWord.pc] >>> 2; };
  const rect = place.pixelBox ? (([a, b, c, d]) => { const p = places.pixel(a, b), q = places.pixel(c, d); return [p[0], q[1], q[2], p[3]]; })(place.pixelBox)
    : place.litBit ? (() => { const { ram } = machine.engine; for (let w = 1151; w >= 0; w--) if (ram[w]) for (let k = 0; k < 32; k++) if ((ram[w] >>> k) & 1) return places.ramBits(0x20000 + 4 * w + (k >> 3), k & 7, 1); throw new Error("the screen is dark"); })()
    : place.running ? places.instruction(awake()) : place.runningBit !== undefined ? places.romBit(awake(), place.runningBit)
    : place.gate ? own(place.gate, place.type)
    : place.transistorOf ? (() => { const t = chip.transistors, i = places.transistorsIn(own(place.transistorOf, place.type))[2]; return [t.x0[i], t.y0[i], t.x1[i], t.y1[i]]; })()
    : places.resolve(place);
  camera.stop();
  Object.assign(camera, camera.viewOf(rect, margin), z ? { z } : {});
  camera.keepInside();
  for (let t = 0; t < seconds; t += 0.05) glass.frame(0.05);
  return [camera.z.toFixed(3), renderer.stats.draws, renderer.stats.instances];
}

const [folder, sizes = "all", which = "standin", ...only] = process.argv.slice(2);
if (!folder) throw new Error("Give the folder for the pictures");
mkdirSync(folder, { recursive: true });
const files = [];
for (const size of sizes === "all" ? Object.keys(SIZES) : [sizes]) {
  const { page, errors, close } = await open({ which: which === "standin" || which === "build" ? which : resolve(which), ...SIZES[size] });
  await page.waitForFunction(() => document.body.dataset.slow || !document.getElementById("error").hidden, null, { timeout: 120000 });
  for (const shot of SHOTS) {
    if (only.length && !only.some((n) => shot.name.includes(n))) continue;
    const stats = await page.evaluate(`(${visit})(${JSON.stringify(shot)})`);
    if (shot.pin) {
      const at = await page.evaluate(({ bus, bit }) => {                // a point of this wire that is in the window
        const { chip } = glass.data, { rects } = chip, net = chip.buses.get(bus).nets[bit], { width, height } = glass.camera;
        for (const i of chip.netRects(net)) {
          if (!/^m[2345]$/.test(chip.layerNames[rects.layerOf[i]])) continue;
          for (let k = 1; k < 20; k++) {
            const [x, y] = glass.camera.toScreen(rects.x0[i] + ((rects.x1[i] - rects.x0[i]) * k) / 20, rects.y0[i] + ((rects.y1[i] - rects.y0[i]) * k) / 20);
            if (x > width * 0.15 && x < width * 0.6 && y > height * 0.2 && y < height * 0.6 && glass.inspector.at(x, y, 0)?.key === `net ${net}`) return [x, y];
          }
        }
        throw new Error("this wire is nowhere in the window");
      }, shot.pin);
      await page.mouse.click(...at);
      await page.evaluate(() => { for (let i = 0; i < 4; i++) glass.frame(0.05); });
    }
    await page.evaluate(() => document.getAnimations().forEach((a) => a.finish()));
    const file = join(folder, `${size}-${shot.name}.png`);
    await page.screenshot({ path: file });
    files.push(file);
    console.log(file, ...stats);
    if (shot.pin) await page.evaluate(() => glass.pin(null));
  }
  await close();
  if (errors.length) throw new Error(errors.join("\n"));
}
execFileSync(PYTHON, ["-c", SMALLER, ...files]);
