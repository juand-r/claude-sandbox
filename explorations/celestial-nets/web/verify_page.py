"""Check that web/index.html reproduces the PyTorch model it was built from.

Computes the PyTorch class probabilities for the ten example digits, then loads the page in
headless Chromium (Playwright, via node), clicks each example and reads the probabilities the
page displays (rounded to 0.1%). If the page has a generator, it re-generates the exported
reference sample; if it has a language model, it recomputes the exported float64 reference
(next-character log-probabilities after the prompt, and a greedy continuation). Prints the
differences and any console errors, and saves a screenshot. Exits non-zero on a mismatch.

  python web/verify_page.py --model nc_mnist_h64_free
"""
import argparse
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from plot_newtonian import load_model

JS = r"""
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [page_path, ref_path, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto('file://' + page_path);
  await page.waitForTimeout(2000);
  const js = await page.evaluate(() => [...document.querySelectorAll('#examples button')].map(b => {
    b.click();
    return [...document.querySelectorAll('#bars .bar span:last-child')].map(s => parseFloat(s.textContent) / 100);
  }));
  const gen = await page.evaluate(() => {
    if (!window.__stars) return null;
    const r = window.__stars.reference;
    const img = window.__stars.sampleWith(r.noise, r.class);
    return Math.max(...img.map((v, i) => Math.abs(v - r.image[i])));
  });
  const lm = await page.evaluate(() => {
    if (!window.__lm) return null;
    const L = window.__lm, r = L.reference;
    const logp = L.flight(L.context(L.encode(r.prompt))).logp;
    const greedy = L.greedy(r.prompt, r.greedy.length);
    return { logp_diff: Math.max(...logp.map((v, i) => Math.abs(v - r.logp_next[i]))), greedy, greedy_ref: r.greedy };
  });
  await page.locator('[data-i="3"]').click();
  await page.waitForTimeout(2600);
  await page.screenshot({ path: shot });
  await browser.close();
  console.log(JSON.stringify({ js, errors, gen, lm }));
})();
"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    args = p.parse_args()
    model, _ = load_model(args.model)
    ex = json.loads((ROOT / "web" / "examples.json").read_text())
    x = torch.tensor(np.stack([np.frombuffer(base64.b64decode(e["b64"]), dtype=np.uint8) for e in ex]),
                     dtype=torch.float32).view(-1, 28, 28) / 255
    with torch.no_grad():
        ref = model(x).softmax(-1).numpy()
    with tempfile.TemporaryDirectory() as d:
        js_file, ref_file = Path(d) / "check.js", Path(d) / "ref.json"
        js_file.write_text(JS)
        ref_file.write_text(json.dumps(ref.tolist()))
        shot = ROOT / "web" / "screenshot.png"
        out = subprocess.run(["node", str(js_file), str(ROOT / "web" / "index.html"), str(ref_file), str(shot)],
                             capture_output=True, text=True, check=True)
    res = json.loads(out.stdout.strip().splitlines()[-1])
    js = np.array(res["js"])
    diff = np.abs(js - ref).max()
    print("PyTorch predictions:", ref.argmax(1).tolist())
    print("page predictions:   ", js.argmax(1).tolist())
    print(f"max |p_page - p_torch| = {diff:.4f} (page shows 0.1% steps)")
    print("console errors:", res["errors"] or "none")
    if res["gen"] is not None:
        print(f"generator: max |x_page - x_torch| over 784 pixels of the reference sample = {res['gen']:.2e}")
        if res["gen"] > 1e-3:
            sys.exit("page generator does not match the model")
    if res["lm"] is not None:
        lm = res["lm"]
        print(f"language model: max |logp_page - logp_torch64| after the prompt = {lm['logp_diff']:.2e}; "
              f"greedy continuation identical: {lm['greedy'] == lm['greedy_ref']}")
        if lm["logp_diff"] > 1e-9 or lm["greedy"] != lm["greedy_ref"]:
            sys.exit(f"page language model does not match the model: {lm}")
    if diff > 0.0006 or res["errors"] or (js.argmax(1) != ref.argmax(1)).any():
        sys.exit("page does not match the model")


if __name__ == "__main__":
    main()
