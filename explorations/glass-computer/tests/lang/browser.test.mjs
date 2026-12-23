// The page runs the compiler, too. This loads it into Chromium as it is, without any
// build step, and compares its images and error messages with those from node. Then the
// same after the page's bundler has joined its modules into one script.
// Needs playwright with Chromium.

import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { compile } from "../../lang/pane.mjs";
import { bundle } from "../../web/build.mjs";
import { randomProgram } from "./programs.mjs";

const { chromium } = createRequire(import.meta.url)("playwright");
const LANG = new URL("../../lang/", import.meta.url), EXAMPLES = new URL("examples/", LANG);

// As deep as the limits of the compiler allow. A browser may have less room for recursion than node.
const count = (n, line) => Array.from({ length: n }, (_, i) => line(i));
const deepest = [
  ["fun main():", ...count(99, i => `${" ".repeat(i + 1)}if KEYS:`), `${" ".repeat(100)}sleep()`].join("\n"),
  `fun main():\n    x = ${"(".repeat(99)}1${")".repeat(99)}\n`,
  `fun main():\n    x = 1${" + TIME".repeat(300)}\n`,
  `fun main():\n    f1()\n${count(499, i => `fun f${i + 1}():\n    ${i < 498 ? `f${i + 2}()` : "sleep()"}\n`).join("")}`,
];

const sources = [
  ...deepest,
  ...readdirSync(EXAMPLES).map(file => readFileSync(new URL(file, EXAMPLES), "utf8")),
  ...Array.from({ length: 60 }, (_, seed) => randomProgram(30_000 + seed).source),
  "fun main():\n    x = y\n", "fun main():\n    x = = 1\n", "",
];

/** What compile gives, as a text: the image or the message. */
const outcome = (compileIt, source) => {
  try {
    return JSON.stringify(compileIt(source, { name: "same" }));
  } catch (error) {
    if (error.name !== "PaneError") throw error;
    return JSON.stringify([error.line, error.message]);
  }
};

test("the compiler gives the same images and messages in the browser", async t => {
  const server = createServer((request, response) => {
    if (request.url === "/") return response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>test</title>");
    const name = /^\/lang\/(\w+\.mjs)$/.exec(request.url)?.[1];
    if (!name) return response.writeHead(404).end();
    return response.writeHead(200, { "content-type": "text/javascript" }).end(readFileSync(fileURLToPath(new URL(name, LANG))));
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    const { results, milliseconds } = await page.evaluate(async ([list, code]) => {
      const { compile: compileIt } = await import("/lang/pane.mjs");
      const run = new Function(`return ${code}`)();
      const start = performance.now();
      return { results: list.map(source => run(compileIt, source)), milliseconds: performance.now() - start };
    }, [sources, outcome.toString()]);
    results.forEach((result, i) => assert.equal(result, outcome(compile, sources[i]), sources[i]));
    t.diagnostic(`${sources.length} programs, ${(milliseconds / sources.length).toFixed(1)} ms for each in ${browser.browserType().name()} ${browser.version()}`);
  } finally {
    await browser.close();
    server.close();
  }
});

test("the compiler gives the same after the page's bundler has joined its modules", () => {
  const script = bundle(fileURLToPath(new URL("pane.mjs", LANG)));
  const bundled = new Function(`${script}\nreturn compile;`)();
  for (const source of sources) assert.equal(outcome(bundled, source), outcome(compile, source), source);
});
