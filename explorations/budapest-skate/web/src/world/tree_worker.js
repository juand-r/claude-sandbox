// Unpacks the tree models and the pictures of twigs and bark off the main thread (files written by pipeline/trees/build.py).
import { load } from '../core/container.js';
import { build, cut, mips, rgtc2, interleave } from './tree_unpack.js';

async function grey(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true }); c.drawImage(b, 0, 0);
  const d = c.getImageData(0, 0, b.width, b.height).data, out = new Uint8Array(b.width * b.height);
  for (let i = 0; i < out.length; i++) out[i] = d[i * 4];
  return { data: out, w: b.width, h: b.height };
}

async function run({ base, layers, size, packed, drop }) {
  const [{ arrays }, r, n, a] = await Promise.all([load(base + 'models.bin'), grey(base + 'layers_r.webp'), grey(base + 'layers_n.webp'), grey(base + 'layers_a.webp')]);
  return { arrays, r, n, a, layers, size, packed, drop };
}

onmessage = async ({ data }) => {
  try {
    const j = await run(data), move = [], models = data.models.map((m) => [0, 1].map((l) => { const x = build(j.arrays, m, l); move.push(x.vb, x.ib.buffer); return x; }));
    postMessage({ models }, move);
    const COLS = 8, half = j.size / 2, enc = j.packed ? rgtc2 : interleave;
    for (let i = 0; i < j.layers; i++) {
      const look = mips(cut(j.a, COLS, i, j.size, j.size), cut(j.r, COLS, i, j.size, j.size), j.size, true).slice(j.drop).map(([x, y, s]) => enc(x, y, s));
      const nor = mips(cut(j.n, COLS, i, half, half, 0, j.size), cut(j.n, COLS, i, half, half, half, j.size), half, false).slice(j.drop).map(([x, y, s]) => enc(x, y, s));
      postMessage({ layer: i, look, nor }, [...look, ...nor].map((x) => x.buffer));
    }
  } catch (e) { postMessage({ error: e.stack ?? String(e) }); }
};
