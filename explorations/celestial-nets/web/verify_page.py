"""Check that web/index.html computes what the trained machines compute in Python.

Loads the page in headless Chromium (Playwright, through node) and compares, for each machine,
the page's own functions with the reference outputs that experiments/export_machine.py computed
in float64: scores of the reader and the writer, photographs of the painter, heights of the XOR
moon. The page works in float64 on the exported float32 numbers, so the two must agree to
rounding error. It also runs the two sections that learn (XOR, small reader) for a short time,
presses the main buttons, and collects console errors. Exits non-zero if anything is off.

  python web/verify_page.py --reader reader_main --painter painter_main --writer writer_main
"""
import argparse
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TOLERANCE = 1e-5             # the exported unit kappa etc. are rounded to float32
JS = r"""
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [page_path, ref_path] = process.argv.slice(2);
  const ref = JSON.parse(fs.readFileSync(ref_path));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto('file://' + page_path);
  await page.waitForTimeout(500);
  const out = await page.evaluate(ref => {
    const worst = (a, b) => Math.max(...a.flat().map((x, i) => Math.abs(x - b.flat()[i])));
    const R = window.__reader, k = R.model.kappa;
    const xor_before = worst(window.__xor.flights(), ref.xor);
    const reader = worst(ref.reader.images.map(im => R.heights(im).map(z => k * z)), ref.reader.scores);
    const painter = worst(ref.painter.y.map((y, i) => window.__painter.photograph(y, ref.painter.z[i])), ref.painter.photographs);
    const writer = worst(ref.writer.texts.map(t => window.__writer.scores(t)), ref.writer.scores);
    const L = window.__learn, before = JSON.stringify([...L.state().q]);
    while (L.curve().length < 3) L.work();
    return { xor: xor_before, reader, painter, writer, learned: L.curve(), moved: before !== JSON.stringify([...L.state().q]) };
  }, ref);
  for (const id of ['r-replay', 'r-fine', 'p-again', 'p-ten', 'w-one', 't-show', 'x-left', 'x-learn']) await page.click('#' + id);
  await page.click('#w-go'); await page.waitForTimeout(3000);
  out.text = await page.evaluate(() => document.getElementById('w-text').value);
  out.speed = await page.evaluate(() => document.getElementById('w-speed').textContent);
  await browser.close();
  console.log(JSON.stringify({ ...out, errors }));
})();
"""


def main():
    p = argparse.ArgumentParser()
    for k in ("reader", "painter", "writer"):
        p.add_argument(f"--{k}", required=True)
    p.add_argument("--xor", default="xor")
    p.add_argument("--results", type=Path, default=ROOT / "results")
    p.add_argument("--page", type=Path, default=ROOT / "web" / "index.html")
    args = p.parse_args()
    ref = {k: json.loads((args.results / getattr(args, k) / "export.json").read_text())["reference"]
           for k in ("xor", "reader", "painter", "writer")}
    pixels = np.frombuffer(base64.b64decode(ref["reader"].pop("pixels")), dtype=np.uint8)
    ref["reader"]["images"] = (pixels.reshape(len(ref["reader"]["labels"]), -1) / 255).tolist()
    with tempfile.TemporaryDirectory() as d:
        js, data = Path(d) / "check.js", Path(d) / "ref.json"
        js.write_text(JS)
        data.write_text(json.dumps(ref))
        run = subprocess.run(["node", str(js), str(args.page.resolve()), str(data)], capture_output=True, text=True)
    if run.returncode:
        sys.exit(run.stderr)
    r = json.loads(run.stdout)
    for k in ("xor", "reader", "painter", "writer"):
        print(f"{k:8s} largest difference between page and Python: {r[k]:.1e}")
    print("small reader, accuracy after digits seen:", r["learned"], "| moved:", r["moved"])
    print("writer:", r["speed"], "|", repr(r["text"][:120]))
    print("console errors:", r["errors"] or "none")
    ok = all(r[k] < TOLERANCE for k in ("xor", "reader", "painter", "writer")) and r["moved"] and not r["errors"]
    sys.exit(0 if ok else "the page and the Python machines disagree, or the page has errors")


if __name__ == "__main__":
    main()
