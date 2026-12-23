// Opens the page in a browser without a window, for the tests and the pictures.
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { join } from "node:path";
import { serve } from "../serve.mjs";

const { chromium } = createRequire(join(execFileSync("npm", ["root", "-g"]).toString().trim(), "x"))("playwright");
const ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const QUIET = /GPU stall due to ReadPixels|GL Driver Message/;       // remarks of the software renderer, not of the page

/** which: "standin" or "build"; folder: serve this folder instead of web/ (a bundled page);
 *  query: "?still" leaves the loop to the caller, who calls glass.frame(seconds). */
export async function open({ which = "standin", folder, width = 1400, height = 900, ratio = 1, touch = false, query = "?still", headers = null, calm = false } = {}) {
  const server = await serve(0, which, folder), browser = await chromium.launch({ args: ARGS });
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: ratio, hasTouch: touch, isMobile: touch, reducedMotion: calm ? "reduce" : "no-preference" });
  const page = await context.newPage(), errors = [], requests = [];
  page.on("pageerror", (e) => errors.push(e.stack ?? e.message));
  page.on("console", (m) => { if (["error", "warning"].includes(m.type()) && !QUIET.test(m.text())) errors.push(m.text()); });
  page.on("request", (r) => { if (!r.url().startsWith("data:") && !r.url().startsWith("blob:")) requests.push(r.url()); });
  if (headers) await page.route("**/*", async (route) => { const reply = await route.fetch(); await route.fulfill({ response: reply, headers: { ...reply.headers(), ...headers } }); });
  await page.goto(`http://127.0.0.1:${server.address().port}/${query}`);
  await page.waitForFunction(() => document.body.dataset.ready || !document.getElementById("error").hidden, null, { timeout: 60000 });
  return { page, errors, requests, async close() { await browser.close(); server.close(); } };
}
