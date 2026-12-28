// Panels along lines: do they join, keep whole pitches, climb as steps do, and is what is solid where it is drawn?
// The last test reads the real data (DATA_DIR, or the main checkout) and is skipped with a message when there is none.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import { panels, place, solids, edges, WORDS, mitres, unmitre } from '../web/src/world/lines_build.js';
import { parse } from '../web/src/core/container.js';

const FENCE = { name: 'fence', length: 2.5, pitch: 0.125, most: 23, h: 1.6, post: 0.05, stretch: false, stepped: false, solid: [[0, null, 0, 1.6, -0.03, 0.03]], edges: [[1.6, 0, 'rail']] };
const STEP = { name: 'step', length: 24, pitch: 0.01, most: 2400, h: 1, post: 0, stretch: false, stepped: true, solid: [[0, null, -1.6, 0, -0.5, 0.5]], edges: [] };
const GATE = { ...FENCE, name: 'gate', length: 3.6, pitch: 3.6, most: 1, post: 0, stretch: true };

// points in metres -> the arrays of a near file with one line
const line = (pts, { kind = 0, h = 1.6, w = 1, flags = 0 } = {}) => ({ lh: Uint16Array.from([kind, pts.length, h * 1000, w * 1000, flags]), lp: Int16Array.from(pts.flatMap(([x, z, y]) => [x * 50, z * 50, Math.round(y * 100)])), lk: new Uint8Array(pts.length).fill(255) });
const build = (pts, o) => panels([FENCE, STEP, GATE], line(pts, o), 0, 1, 0);
const at = (k, D, i, x, y, z) => { const o = [0, 0, 0]; place(k, D, i * WORDS, x, y, z, o, 0); return o; };
const near = (a, b, e = 0.021) => assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) < e, `${a} is not at ${b}`);

test('panels follow each other and end with a post', () => {
  const { n, D } = build([[0, 0, 100], [20, 0, 101], [20, 7, 101]]);
  assert.equal(n, Math.ceil(20 / 2.5 - 0.15) + Math.ceil(7 / 2.5 - 0.15) + 1);
  for (let i = 1; i < n; i++) near(at(FENCE, D, i - 1, null, 0, 0), at(FENCE, D, i, 0, 0, 0), 0.03);
  near(at(FENCE, D, n - 1, 0, 0, 0), [20, 101, 7]);
  assert.ok(Math.abs(D[(n - 1) * WORDS + 3] - FENCE.post) < 1e-6);
});

test('bars are never cut and hardly stretched', () => {
  for (const len of [0.7, 1.9, 2.5, 2.86, 3.4, 11.3]) {
    const { n, D } = build([[0, 0, 100], [len, 0, 100]]);
    for (let i = 0; i < n - 1; i++) { const use = D[i * WORDS + 3], l = Math.hypot(D[i * WORDS + 4], D[i * WORDS + 6]); assert.ok(Math.abs(use / 0.125 - Math.round(use / 0.125)) < 1e-4); assert.ok(Math.abs(l / use - 1) < 0.1, `${len}: ${l} of ${use}`); }
  }
});

test('two walls meet in the same corner, on both sides, for left and right bends', () => {
  for (const [x, z] of [[14, 8], [14, -8], [8, 6]]) {
    const { D } = build([[0, 0, 100], [10, 0, 100], [x, z, 100]]), last = Math.ceil(10 / 2.5 - 0.15) - 1;
    for (const side of [-0.25, 0.25]) near(at(FENCE, D, last, null, 0, side), at(FENCE, D, last + 1, 0, 0, side));
  }
});

test('a closed line has no end', () => {
  const ring = [[0, 0, 100], [10, 0, 100], [10, 10, 100], [0, 10, 100], [0, 0, 100]], { n, D } = build(ring);
  assert.equal(n, 16); near(at(FENCE, D, n - 1, null, 0, 0.3), at(FENCE, D, 0, 0, 0, 0.3));
});

test('a line that goes on in the next piece has no post there', () => assert.equal(build([[0, 0, 100], [5, 0, 100]], { flags: 1 }).n, 2));

test('steps: level treads, risers without a gap', () => {
  const pts = [0, 1, 2, 3].map((i) => [i * 0.32, 0, 100.15 + 0.15 * i]); pts.push([1.6, 0, 100.6]);
  const { n, D } = build(pts, { kind: 1, h: 0.15, w: 2.4 }); assert.equal(n, 4);
  for (let i = 0; i < n; i++) {
    const front = at(STEP, D, i, 0, 0, 0.5), back = at(STEP, D, i, null, 0, 0.5); assert.ok(Math.abs(front[1] - back[1]) < 1e-9); assert.ok(Math.abs(front[2] - 1.2) < 1e-6);
    if (i) { const foot = at(STEP, D, i, 0, -1, 0), before = at(STEP, D, i - 1, null, 0, 0); assert.ok(foot[1] <= before[1] + 1e-3); assert.ok(before[0] >= foot[0] - 1e-3); }
  }
});

test('a gate fills its opening', () => { const { n, D } = build([[0, 0, 100], [0, 4.1, 100]], { kind: 2 }); assert.equal(n, 1); near(at(GATE, D, 0, 3.6, 0, 0), [0, 100, 4.1]); });

test('mitres survive their packing', () => { for (const [a, b] of [[0, 0], [-0.4, 0.7], [1.2, -1.2], [5, -5], [-5, 5]]) { const [x, y] = unmitre(Math.fround(mitres(a, b))); assert.ok(Math.abs(x - Math.max(-2, Math.min(2, a))) < 1e-3 && Math.abs(y - Math.max(-2, Math.min(2, b))) < 1e-3); } });

const roots = [process.env.DATA_DIR, '/home/user/budapest-build/web2', '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean), find = (f) => roots.map((r) => `${r}/${f}`).find((p) => fs.existsSync(p));
const lib = find('lines/library.bin'), dir = find('city'), read = (f) => { const b = zlib.gunzipSync(fs.readFileSync(f)); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };

test('real data: no handrail and no side wall runs across the foot of its stairs', (t) => {
  if (!lib || !dir) return t.skip('no data');
  const { kinds } = read(lib).meta, beside = new Set(['handrail', 'handrail_iron', 'cheek'].map((n) => { const k = kinds.findIndex((x) => x.name === n); assert.ok(k >= 0, n); return k; })); let all = 0, across = 0;
  for (const f of fs.readdirSync(dir).filter((x) => /^n_/.test(x))) {
    const { lh, lp } = read(`${dir}/${f}`).arrays; let p = 0;
    for (let i = 0; i < (lh?.length ?? 0); p += lh[i + 1], i += 5) {
      if (!beside.has(lh[i] & 255) || lh[i + 1] < 3) continue; all++;
      const [x0, z0, , x1, z1, , x2, z2] = lp.subarray(p * 3, p * 3 + 9), a = [x1 - x0, z1 - z0], b = [x2 - x1, z2 - z1];
      if ((a[0] * b[0] + a[1] * b[1]) < 0.5 * Math.hypot(...a) * Math.hypot(...b)) across++;       // the first piece turns by more than 60 degrees
    }
  }
  t.diagnostic(`${across} of ${all}`); assert.ok(across < all * 0.02 + 1, `${across} of ${all} begin with a piece across the stairs`);
});

test('real data: whole tiles', (t) => {
  if (!lib || !dir) return t.skip('no data');
  const { kinds } = read(lib).meta;
  let all = 0, seen = 0, worst = 0, slow = 0;
  for (const f of fs.readdirSync(dir).filter((x) => /^n_/.test(x)).slice(0, 40)) {
    const { meta, arrays: a } = read(`${dir}/${f}`); if (!a.lh) continue; seen++;
    for (const [l, n, p, points] of meta.lines) {
      const t0 = performance.now(), { n: m, D, K } = panels(kinds, a, l, n, p); slow = Math.max(slow, performance.now() - t0); all += m; worst = Math.max(worst, m);
      let sum = 0; for (let i = l; i < l + n; i++) sum += a.lh[i * 5 + 1]; assert.equal(sum, points);
      const tri = [], list = [];
      for (let i = 0; i < m; i++) {
        for (let j = 0; j < WORDS; j++) assert.ok(Number.isFinite(D[i * WORDS + j]), `${f} ${kinds[K[i]].name}`);
        assert.ok(D[i * WORDS + 1] > 80 && D[i * WORDS + 1] < 540, `${f} ${kinds[K[i]].name} at ${D[i * WORDS + 1]} m`); solids(kinds[K[i]], D, i * WORDS, 0, 0, tri); edges(kinds[K[i]], D, i * WORDS, 0, 0, list);
        if (kinds[K[i]].stepped) { const rise = D[i * WORDS + 7], tread = Math.hypot(D[i * WORDS + 4], D[i * WORDS + 6]); assert.ok(rise > 0.09 && rise < 0.25, `${f}: a step of ${rise} m`); assert.ok(tread > 0.09, `${f}: a tread of ${tread} m`); }
      }
      assert.ok(tri.every(Number.isFinite));
    }
  }
  if (!seen) return t.skip('no near file with lines');
  t.diagnostic(`${seen} regions, ${all} panels, at most ${worst} in a tile, slowest tile ${slow.toFixed(1)} ms`);
});
