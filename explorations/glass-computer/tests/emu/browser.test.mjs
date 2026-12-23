// The modules of emu/ in a real browser: headless Chrome must reach the same
// states as node. Needs google-chrome.

import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import * as machineModule from "../../emu/machine.mjs";
import { disassemble } from "../../emu/disasm.mjs";
import { record } from "../../emu/runs.mjs";
import { Random, wildProgram } from "./random.mjs";

/** Runs in node and, sent as source text, in the page. */
function work({ Machine, Trace }, disassemble, record, programs) {
  return programs.map(program => {
    const machine = new Machine(program), trace = new Trace(1000);
    machine.setKeys(5);
    machine.runTraced(3000, trace);
    if (!machine.halted) machine.run(100000);
    return [machine.stateHash(), trace.count, [...trace.from1].join(), disassemble(program.rom[0], 0)];
  }).concat([record(new Machine(programs[0]), { program: "wild", cycles: 3, keys: [[1, 7]] }).final]);
}

test("Chrome gives the same results as node", () => {
  const programs = Array.from({ length: 50 }, (_, i) => wildProgram(new Random(i + 1), 200));
  const here = JSON.stringify(work(machineModule, disassemble, record, programs));
  const url = name => JSON.stringify(new URL(`../../emu/${name}.mjs`, import.meta.url));
  const folder = mkdtempSync(join(tmpdir(), "glass-browser-")), page = join(folder, "page.html");
  writeFileSync(page, `<pre id="out">nothing</pre><script type="module">
    import * as machineModule from ${url("machine")};
    import { disassemble } from ${url("disasm")};
    import { record } from ${url("runs")};
    const work = ${work};
    document.getElementById("out").textContent = JSON.stringify(work(machineModule, disassemble, record, ${JSON.stringify(programs)}));
  </script>`);
  const dom = execFileSync("google-chrome", [
    "--headless=new", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",     // file access: modules from file: URLs
    `--user-data-dir=${folder}/profile`, "--virtual-time-budget=20000", "--dump-dom", `file://${page}`,
  ], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], maxBuffer: 1e8 });
  rmSync(folder, { recursive: true });
  assert.equal(dom.match(/<pre id="out">([^]*?)<\/pre>/)[1], here);
  console.log(`${programs.length} programs, ${here.length} characters of results, the same in both`);
});
