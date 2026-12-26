// The groups in which props.js sorts the copies: a view never leaves out a group with something it can see.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mul, perspective, viewRotation, frustumPlanes, cross } from '../web/src/core/math.js';

globalThis.WebGL2RenderingContext ??= class {};
const { Props } = await import('../web/src/world/props.js');

const kind = { name: 'post', far: 600, near: [30, 90], size: 1, row: 0, unit: 0.01, levels: [[0, 36], [36, 12], [48, 6]] };

test('copies in the picture are drawn from any place and in any direction, and most of the others are not', () => {
  const n = 4000, W = new Uint16Array(n * 8), S = new Int16Array(W.buffer); let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < n; i++) { S[i * 8] = (rnd() - 0.5) * 51000; S[i * 8 + 1] = (rnd() - 0.5) * 51000; W[i * 8 + 2] = 10000 + rnd() * 3000; W[i * 8 + 7] = 128; }
  const p = Object.create(Props.prototype), gl = { TEXTURE0: 0, activeTexture() {}, bindTexture() {}, texSubImage2D() {} };
  Object.assign(p, { kinds: [kind], tints: [0], regions: new Map(), rows: 64, tex: {}, capacity: 32768, data: new Float32Array(1024 * 72 * 4), g: { gpu: { gl }, renderer: { q: { near: 170 } } } });
  p.regions.set('a', { rx: 0, rn: 0, cx: 512, cz: -512, W, S, runs: [[[0, 0, n * 8]], ...Array(15).fill([])] });
  let seen = 0, drawn = 0, all = 0, level = [0, 0];
  for (let k = 0; k < 60; k++) {
    const from = [300 + rnd() * 400, 101 + rnd() * 90, -700 + rnd() * 400]; p.fill(from);
    const eye = from.map((x) => x + (rnd() - 0.5) * 6), yaw = rnd() * 7, pitch = (rnd() - 0.6) * 1.4, back = [-Math.cos(pitch) * Math.cos(yaw), -Math.sin(pitch), -Math.cos(pitch) * Math.sin(yaw)], right = [-Math.sin(yaw), 0, Math.cos(yaw)];
    const vp = mul(perspective(60 * Math.PI / 180, 16 / 9, 0.1, true), viewRotation(right, cross(back, right), back)), view = { planes: frustumPlanes(vp), origin: eye };
    const lists = p.seen(view), has = new Set(); for (const [first, m] of lists) for (let i = first; i < first + m; i++) for (let c = 0; c < p.calls[2][i]; c++) has.add(p.data[i * 4] + c);
    for (let c = 0; c < p.total; c++) {
      const o = (8 * 1024 + c * 2) * 4, q = [0, 1, 2].map((j) => p.data[o + j] + p.origin[j] - eye[j]), inside = view.planes.every(([a, b, d, e]) => a * q[0] + b * q[1] + d * q[2] + e > -10); all++;
      if (inside) { seen++; assert.ok(has.has(c), `copy ${c} is missing from ${eye}`); } if (has.has(c)) drawn++;
    }
    if (Math.abs(pitch) < 0.2) { level[0] += [...has].length; level[1] += p.total; }
  }
  assert.ok(seen > 1000); assert.ok(level[0] < 0.55 * level[1], `level views: ${level[0]} of ${level[1]} drawn`); console.log(`${seen} in the picture, ${drawn} drawn, ${all} in reach; level views ${(level[0] / level[1]).toFixed(2)}`);
});
