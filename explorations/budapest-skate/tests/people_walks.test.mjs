// The walking lines as they are packed: read from the near files of the whole city.  Fails while those files hold lines made before 26 December 2026.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { parse } from '../web/src/core/container.js';
import { KIND, Path, Walks } from '../web/src/world/people_walks.js';

const DIR = [process.env.DATA_DIR && path.join(process.env.DATA_DIR, 'city'), '/home/user/budapest-build/web2/city'].find((d) => d && fs.existsSync(d)), files = DIR ? fs.readdirSync(DIR).filter((f) => /^n_-?\d+_-?\d+\.bin$/.test(f)) : [];
const UNIT = 0.02, LONGEST = 15, STEEPEST = 1.6, STEP = 0.5;       // metres for a step of the numbers; metres between two points; height by length, for differences above STEP
const signed = (v) => (v << 16) >> 16;

test('no walking line jumps, climbs a wall or points to nothing', { skip: !files.length && 'no city' }, () => {
  const bad = []; let lines = 0, decks = 0;
  for (const f of files) {
    const b = zlib.gunzipSync(fs.readFileSync(path.join(DIR, f))), { wp, we } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), f).arrays; if (!we) continue;
    for (let i = 0; i < we.length; i += 6) {
      lines++; assert.ok(we[i + 1] > 1 && (we[i] + we[i + 1]) * 5 <= wp.length, `${f}: line ${i / 6}`); if (wp[we[i] * 5 + 4] === KIND.deck) decks++;
      for (let k = we[i]; k < we[i] + we[i + 1] - 1; k++) {
        const a = k * 5, l = Math.hypot(signed(wp[a + 5]) - signed(wp[a]), signed(wp[a + 6]) - signed(wp[a + 1])) * UNIT, up = Math.abs(wp[a + 7] - wp[a + 2]) / 100;
        if (l > LONGEST || up > STEP && up > l * STEEPEST) bad.push(`${f} ${l.toFixed(1)} m long, ${up.toFixed(2)} m up`);
      }
    }
  }
  console.log(`# ${files.length} regions, ${lines} lines, ${decks} on bridges, ${bad.length} bad legs`); assert.equal(bad.length, 0, bad.slice(0, 8).join('\n')); assert.ok(decks > 1000, `${decks} lines on bridges`);
});

test('somebody can stand at the far end of every line, also of those with more than a hundred points', { skip: !files.length && 'no city' }, () => {
  let most = 0;
  for (const f of files) {
    const b = zlib.gunzipSync(fs.readFileSync(path.join(DIR, f))), { arrays } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), f), [rx, rn] = f.match(/-?\d+/g).map(Number), walks = new Walks(); if (!arrays.we) continue;
    walks.add(f, { rx, rn, cx: (rx + 0.5) * 1024, cz: -(rn + 0.5) * 1024 }, null, arrays); const region = walks.regions.get(f);
    for (let i = 0; i < region.lines; i++) { const n = region.we[i * 6 + 1]; if (n > 50) { most = Math.max(most, n); new Path(walks, region, i, 0, region.long(i) * 0.999); } }
  }
  assert.ok(most > 100, `the longest line has ${most} points`);
});
