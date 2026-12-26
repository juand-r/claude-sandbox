// The groups in which props.js sorts the copies: a view never leaves out a group with something it can see.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { mul, perspective, viewRotation, frustumPlanes, cross } from '../web/src/core/math.js';

globalThis.WebGL2RenderingContext ??= class {};
const { Props } = await import('../web/src/world/props.js'), { PLATE_GLSL } = await import('../web/src/world/plates.js');

const kind = { name: 'post', far: 600, near: [30, 90], size: 1, row: 0, unit: 0.01, levels: [[0, 36], [36, 12], [48, 6]] };

test('copies in the picture are drawn from any place and in any direction, and most of the others are not', () => {
  const n = 4000, W = new Uint16Array(n * 8), S = new Int16Array(W.buffer); let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < n; i++) { S[i * 8] = (rnd() - 0.5) * 51000; S[i * 8 + 1] = (rnd() - 0.5) * 51000; W[i * 8 + 2] = 10000 + rnd() * 3000; W[i * 8 + 7] = 128; }
  const p = new Props({}), gl = { TEXTURE0: 0, activeTexture() {}, bindTexture() {}, texSubImage2D() {} };
  Object.assign(p, { kinds: [kind], tints: [0], regions: new Map(), rows: 64, tex: {}, capacity: 32768, data: new Float32Array(1024 * 72 * 4), g: { gpu: { gl }, renderer: { q: { near: 170 } } } });
  p.regions.set('a', { rx: 0, rn: 0, cx: 512, cz: -512, W, S, runs: [[[0, 0, n * 8]], ...Array(15).fill([])] });
  let seen = 0, drawn = 0, all = 0, level = [0, 0];
  for (let k = 0; k < 60; k++) {
    const from = [300 + rnd() * 400, 101 + rnd() * 90, -700 + rnd() * 400]; p.fill(from);
    const eye = from.map((x) => x + (rnd() - 0.5) * 6), yaw = rnd() * 7, pitch = (rnd() - 0.6) * 1.4, back = [-Math.cos(pitch) * Math.cos(yaw), -Math.sin(pitch), -Math.cos(pitch) * Math.sin(yaw)], right = [-Math.sin(yaw), 0, Math.cos(yaw)];
    const vp = mul(perspective(60 * Math.PI / 180, 16 / 9, 0.1, true), viewRotation(right, cross(back, right), back)), view = { planes: frustumPlanes(vp), origin: eye };
    const lists = p.seen(view, p.groups), has = new Set(); for (const [first, m] of lists) for (let i = first; i < first + m; i++) for (let c = 0; c < p.calls[2][i]; c++) has.add(p.data[i * 4] + c);
    for (let c = 0; c < p.total; c++) {
      const o = (8 * 1024 + c * 2) * 4, q = [0, 1, 2].map((j) => p.data[o + j] + p.origin[j] - eye[j]), inside = view.planes.every(([a, b, d, e]) => a * q[0] + b * q[1] + d * q[2] + e > -0.9); all++;
      if (inside) { seen++; assert.ok(has.has(c), `copy ${c} is missing from ${eye}`); } if (has.has(c)) drawn++;
    }
    if (Math.abs(pitch) < 0.2) { level[0] += [...has].length; level[1] += p.total; }
  }
  // a group behind houses is left out, and the box that is tested holds all of its copies
  const all0 = { planes: [], origin: p.centre }, boxes = []; p.seen({ ...all0, hidden: (...b) => { boxes.push(b); return false; } }, p.groups); assert.ok(boxes.length > 20);
  for (let c = 0; c < p.total; c++) { const o = (8 * 1024 + c * 2) * 4, q = [0, 1, 2].map((j) => p.data[o + j] + p.origin[j]); if (Math.hypot(q[0] - p.centre[0], q[2] - p.centre[2]) > 25) assert.ok(boxes.some((b) => q.every((v, j) => v >= b[j] && v <= b[j + 3])), `copy ${c} is in no box`); }
  assert.ok(p.seen({ ...all0, hidden: () => true }, p.groups).length <= 1);
  // in pieces, over several frames: the same lists as at once, and the old ones stay until the end
  const at = [500, 120, -500]; p.fill(at); const once = p.data.slice(), calls = JSON.stringify(p.calls), step = p.sort([420, 120, -420]); step.next(); assert.equal(JSON.stringify(p.calls), calls); assert.deepEqual(p.centre, at);
  let pieces = 0; for (const q of [p.sort(at)]) while (!q.next().done) pieces++; assert.ok(pieces > 1); assert.equal(JSON.stringify(p.calls), calls); assert.deepEqual(p.data, once);
  assert.ok(seen > 1000); assert.ok(level[0] < 0.55 * level[1], `level views: ${level[0]} of ${level[1]} drawn`); console.log(`${seen} in the picture, ${drawn} drawn, ${all} in reach; level views ${(level[0] / level[1]).toFixed(2)}`);
});

test('solid things: the triangles built in pieces are those near the player, turned and scaled', () => {
  const W = new Uint16Array(16), S = new Int16Array(W.buffer), box = { ...kind, edges: [[[0, 1, 0], [1, 1, 0], 'bench']], solid: { v: new Int16Array([0, 0, 0, 100, 0, 0, 0, 100, 0]), i: new Uint16Array([0, 1, 2]) } }, added = new Map();
  W[2] = 10000; W[4] = 16384; W[7] = 128; S[8] = 100 * 50; W[10] = 10000; W[15] = 128;                                        // the first copy looks a quarter turn away, the second stands 100 m farther
  const p = new Props({}); Object.assign(p, { kinds: [box] }); p.regions.set('a', { rx: 0, rn: 0, cx: 512, cz: -512, W, S, tiles: Array.from({ length: 16 }, (_, t) => (t === 10 ? [0, 2] : [0, 0])) });
  const g = { player: { pos: [512, 100, -512] }, solid: { world: { add: (k, c) => added.set(k, c), remove: (k) => added.delete(k) } }, edges: null };
  for (let f = 0; f < 50; f++) p.collide(g);
  assert.equal(p.building, null); const c = added.get('props'); assert.equal(c.n, 1); [512, 100, -512, 512, 100, -513, 512, 101, -512].forEach((x, i) => assert.ok(Math.abs(c.tri[i] - x) < 0.02, `${i}: ${c.tri[i]}`));
  g.player.pos = [900, 100, -512]; for (let f = 0; f < 50; f++) p.collide(g); assert.equal(added.has('props'), false);
});

test('number plates: the pattern has the same number in the shader and in the model kit, and every sign looks different', () => {
  const root = new URL('..', import.meta.url).pathname, kit = fs.readFileSync(root + 'pipeline/kit/kit.py', 'utf8'), names = JSON.parse(/^PATTERNS = (\[.*\])$/m.exec(kit)[1]);
  assert.match(fs.readFileSync(root + 'web/src/world/models.js', 'utf8'), new RegExp(`m\\.pattern == ${names.indexOf('number')}\\) s\\.albedo = mix\\(s\\.albedo, m\\.c2, plateInk`));
  const glyphs = /const int GLYPHS\[27\] = int\[\]\(([^)]*)\)/.exec(PLATE_GLSL)[1].split(', ').map(Number); assert.equal(new Set(glyphs).size, 26, 'only 5 and S are the same');
});
