/* Runs the viewer page's counter simulation (web/counter.js) under node on the schedule that
   src/demo_export.py checked with the dense stepper, and compares the results cell for cell.

     node tests/demo_check.js
*/
'use strict';
const fs = require('fs'), path = require('path');
const web = path.join(__dirname, '..', 'web');
const LifeCounter = require(path.join(web, 'counter.js'));
const data = JSON.parse(fs.readFileSync(path.join(web, 'counter.json')));
const want = JSON.parse(fs.readFileSync(path.join(web, 'counter_check.json')));

const key = cells => cells.map(([x, y]) => x + ',' + y).sort().join(' ');
let failures = 0;

// settled values and cells, grouped by preset in the order demo_export.py ran them
const byPreset = new Map();
want.settled.forEach(r => { if (!byPreset.has(r.preset)) byPreset.set(r.preset, []); byPreset.get(r.preset).push(r); });
for (const [preset, rows] of byPreset) {
  const ns = new Map(rows.map(r => [r.n, r]));
  const c = LifeCounter(data);
  c.reset(preset);
  const last = Math.max(...ns.keys());
  for (let n = 1; n <= last; n++) {
    c.inject();
    if (ns.has(n)) {
      const f = c.clone();
      for (let t = 0; t < data.settle; t++) f.step();
      const r = ns.get(n), ok = f.value() === r.value && key(f.cells()) === key(r.cells);
      if (!ok) failures++;
      console.log('preset %d, %d gliders: value %s (want %d), cells %s', preset, n, f.value(), r.value,
                  key(f.cells()) === key(r.cells) ? 'identical' : 'DIFFERENT');
    }
    for (let t = 0; t < data.gap; t++) c.step();
  }
}

// overflows seen at the probe
for (const r of want.overflows) {
  const c = LifeCounter(data);
  c.reset(r.preset);
  for (let t = 0; t < r.n * data.gap + data.settle; t++) {
    if (t % data.gap === 0 && t / data.gap < r.n) c.inject();
    c.step();
  }
  if (c.overflows !== r.overflows) failures++;
  console.log('preset %d, %d gliders: %d overflow(s) (want %d)', r.preset, r.n, c.overflows, r.overflows);
}

console.log(failures ? 'FAILED: ' + failures : 'ALL OK');
process.exit(failures ? 1 : 0);
