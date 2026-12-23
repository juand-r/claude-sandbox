// Headless check of the page, served from web/:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory web &   then   node web/test_page.js [screenshot.png]
// Loads the brain, writes a few characters of a story, answers one held-out sum, and checks that
// the results, samples and verdict render without errors.
const { chromium } = require("playwright");
const shot = process.argv[2];
const fail = (msg) => { console.error("FAIL: " + msg); process.exit(1); };
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1100, height: 1400 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(e.message));
  p.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
  await p.goto("http://127.0.0.1:8765/index.html");
  await p.waitForFunction(() => !document.getElementById("go").disabled, null, { timeout: 180000 });
  console.log("loaded:", await p.textContent("#status"));
  console.log("trained:", await p.textContent("#trained"));

  await p.click("#go");                                   // a story continuation
  await p.waitForTimeout(3000);
  const next = await p.textContent("#next");
  if (!/Next character/.test(next)) fail("no next-character line");
  console.log(next);
  await p.click("#stop");

  await p.click("#k-math");                               // one held-out sum, greedy
  await p.click("#another");
  await p.waitForFunction(() => /=$/.test(document.getElementById("prompt").value), null, { timeout: 30000 });
  const sum = await p.inputValue("#prompt");
  await p.click("#go");
  if (!(await p.$eval("#another", (e) => e.disabled))) fail("'Another one' stays active while the brain writes");
  await p.waitForFunction(() => document.getElementById("verdict").textContent.length > 0, null, { timeout: 120000 });
  const verdict = await p.textContent("#verdict");
  console.log(`sum ${sum} -> ${await p.textContent("#out")} | ${verdict}`);
  if (!/held out/.test(verdict)) fail("a problem from 'Another one' should be held out");
  if (/swapped/.test(verdict)) fail("'Another one' should pick sums whose swapped twin is held out too");

  const bars = await p.$$eval("#bits .r", (r) => r.map((x) => x.textContent.replace(/\s+/g, " ").trim()));
  const samples = await p.$$eval("#samples .samp", (s) => s.length);
  console.log("bits rows:", bars.length, "| first:", bars[0], "| samples:", samples);
  console.log("note:", await p.textContent("#bits-note"));
  if (!bars.length || !samples) fail("results or samples did not render");
  if (shot) await p.screenshot({ path: shot, fullPage: true });
  if (errs.length) fail(errs.join("\n"));
  console.log("ok: no page errors");
  await b.close();
})();
