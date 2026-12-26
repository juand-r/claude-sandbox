// Pictures of the trees on the graphics chip: the compressed blocks give the views back, and crowns keep their coverage in the smaller versions.
//   node tests/trees.page.mjs
import assert from 'node:assert/strict';
import { open } from '../tools/shot.mjs';

const STEP = 255 / 14 + 1.5;                                       // largest error of a block whose values reach from 0 to 255: half of a seventh, and rounding
// A sheet holds 4 views side by side: at 32 texels a tree is 8 wide, two blocks, and most of them are grey (mean error 3.2 to 4.1, at 64 texels 2.2 to 2.9).
const MEAN = 4, SMALL = 64, MEAN_SMALL = 9;                        // a large picture is mostly 0 and 255, which a block keeps exactly; one of a few blocks is all grey: half a step of 36, half of that on average
const g = await open({ size: '320x180', tier: 'low', quiet: true });
try {
  const got = await g.page.evaluate(async () => {
    const { FULLSCREEN_VS } = await import('./src/core/gl.js'), { gpu, trees } = window.game, gl = gpu.gl, p = trees.pictures, n = p.view.w, out = [];
    if (!p.pack) return out;
    const show = gpu.program('testShow', FULLSCREEN_VS, 'uniform sampler2DArray tIn; uniform ivec2 uAt; layout(location = 0) out vec4 o; void main() { o = vec4(texelFetch(tIn, ivec3(ivec2(gl_FragCoord.xy), uAt.x), uAt.y).rg, 0.0, 1.0); }');
    await gpu.allReady(); const fb = gpu.target([gpu.texture({ format: gl.RGBA8, w: n, h: n, filter: gl.NEAREST })]), read = (s) => { const a = new Uint8Array(s * s * 4); gl.readPixels(0, 0, s, s, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; };
    for (const set of [0, 5, 12]) {
      p.open(); p.takeViews(set);
      for (let level = 0; level < p.view.levels; level++) {
        const s = n >> level, u = gpu.use(show); gpu.bindTarget(fb, s, s); gpu.depthTest(false); gpu.bind(0, p.view); gl.uniform1i(u.tIn, 0); gl.uniform2i(u.uAt, set, level); gpu.fullscreen(); const a = read(s);
        gpu.target([{ tex: p.temp.sheet, level }]); const b = read(s); let worst = 0, sum = 0, cover = 0;
        for (let i = 0; i < s * s; i++) { for (const c of [0, 1]) { const d = Math.abs(a[i * 4 + c] - b[i * 4 + c]); worst = Math.max(worst, d); sum += d; } cover += a[i * 4]; }
        out.push({ set, level, size: s, worst, mean: sum / s / s / 2, cover: cover / s / s / 255 });
      }
    }
    return out;
  });
  if (!got.length) console.log('SKIPPED: this browser has no texture blocks of the format RGTC');
  for (const x of got) {
    assert.ok(x.worst <= STEP && x.mean < (x.size >= SMALL ? MEAN : MEAN_SMALL), 'compressed picture differs: ' + JSON.stringify(x)); const first = got.find((y) => y.set === x.set && y.level === 0).cover;
    assert.ok(first > 0.05 && first < 0.8, `coverage of set ${x.set}: ${first}`); assert.ok(Math.abs(x.cover - first) < 0.015, `coverage changes from ${first} to ${x.cover} at level ${x.level}`);
  }
  assert.deepEqual(g.errors, []);
  if (got.length) console.log(`PASS: ${got.length} pictures, largest error ${Math.max(...got.map((x) => x.worst))} of 255`);
} finally { await g.close(); }
