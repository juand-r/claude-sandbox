// The modules that go down to the gates and into the two worlds, in a web worker of a real
// browser: they are loaded as they are, and must give the same answers as in node.
// Needs playwright with Chromium.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join } from "node:path";
import { test } from "node:test";
import { json, program, ROOT } from "./play.mjs";

const { chromium } = createRequire(import.meta.url)("playwright");
const TYPES = { ".mjs": "text/javascript", ".json": "application/json", ".wasm": "application/wasm" };
const MODULES = ["wires", "gates", "history", "why", "worlds"];

/** Runs in node and, sent as source text, in the worker. */
function work({ Circuit, Wires, reasons, History, presses, explainPixel, Worlds, chain }, parts, module, image) {
  const TICK = 16384, history = new History(image);
  for (const keys of [0, 1, 0, 8, 0, 2, 0, 16, 0]) {
    history.setKeys(keys);
    history.advance(6 * TICK + 1000);
  }
  const chip = { circuit: new Circuit(parts, image), module }, worlds = new Worlds(history, { press: presses(history)[0] }, chip), firsts = worlds.firsts();
  const story = explainPixel(history, history.cycle, firsts.pixel.x, firsts.pixel.y), start = performance.now(), way = chain(history, story, chip), time = performance.now() - start;
  const wires = new Wires(chip.circuit, module).load(history.stateAt(way.links.at(-1).cycle));
  const answers = [firsts, worlds.reunion(), worlds.curve(), worlds.tick(firsts.instruction.cycle), worlds.at(firsts.instruction.cycle + 1).nets(), story.answer, way, reasons(wires, way.links.at(-1).left), [...wires.edge()].join("")];
  return { answers: JSON.stringify(answers), instructions: way.instructions, time };
}

test("a web worker of the browser gives the same answers as node", async t => {
  const image = program("tests/why/squares.pane"), parts = Object.fromEntries(["netlist", "gates", "fets"].map(name => [name, json(`build/${name}.json`)]));
  const modules = Object.assign({}, ...await Promise.all(MODULES.map(name => import(`../../why/${name}.mjs`))));
  const here = work(modules, parts, new WebAssembly.Module(readFileSync(join(ROOT, "build/gates.wasm"))), image);

  const worker = `
    ${MODULES.map(name => `import * as ${name} from "/why/${name}.mjs";`).join("\n")}
    const work = ${work};
    const load = async name => (await fetch("/build/" + name + ".json")).json();
    const parts = { netlist: await load("netlist"), gates: await load("gates"), fets: await load("fets") };
    const module = await WebAssembly.compileStreaming(fetch("/build/gates.wasm"));
    postMessage(work({ ${MODULES.map(name => `...${name}`).join(", ")} }, parts, module, ${JSON.stringify(image)}));`;
  const server = createServer(({ url }, response) => {
    if (url === "/") return response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>test</title>");
    if (url === "/worker.mjs") return response.writeHead(200, { "content-type": TYPES[".mjs"] }).end(worker);
    if (!/^\/(why|emu|lang|build)\/\w+\.(mjs|json|wasm)$/.test(url)) return response.writeHead(404).end();
    return response.writeHead(200, { "content-type": TYPES[extname(url)] }).end(readFileSync(join(ROOT, url)));
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    const there = await page.evaluate(() => new Promise((resolve, reject) => {
      const w = new Worker("/worker.mjs", { type: "module" });
      w.onmessage = ({ data }) => resolve(data);
      w.onerror = ({ message, filename, lineno }) => reject(new Error(`${message ?? "the worker cannot be loaded"} ${filename ?? ""}:${lineno ?? ""}`));
    }));
    assert.equal(there.answers, here.answers);
    t.diagnostic(`${here.answers.length} characters of answers, the same in both. chain() with ${here.instructions} instructions took ${there.time.toFixed(0)} ms in ${browser.browserType().name()} ${browser.version()}, ${here.time.toFixed(0)} ms in node`);
  } finally {
    await browser.close();
    server.close();
  }
});
