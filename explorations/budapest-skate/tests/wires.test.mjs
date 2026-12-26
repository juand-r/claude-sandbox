// Overhead wires: do the edges to slide on lie on the wires, and are the pieces in the near files where such wires hang?
// The last test reads the real data (DATA_DIR, or the usual places) and is skipped with a message when there is none.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';

globalThis.WebGL2RenderingContext = {};                            // gl.js reads the numbers of formats from it; nothing is drawn here
const { Wires, KINDS, WORDS, OVER } = await import('../web/src/world/wires.js');

const CX = 512, CZ = -512, CONTACT = 0, DROPPER = 2, ROPE = 3, TUBE = 16;
// one piece from metres in the world, as pack_wires.py writes it
const piece = ([x0, y0, z0], [x1, y1, z1], kind, sag = 0) => [(x0 - CX) * 50, (z0 - CZ) * 50, y0 * 100, (x1 - CX) * 50, (z1 - CZ) * 50, y1 * 100, kind | sag * 100 << 8, 255].map((v) => Math.round(v) & 65535);
const world = (sagging, straight) => {
  const w = new Wires({}), ww = Uint16Array.from([...sagging, ...straight].flat());
  w.regions.set('0,0', { cx: CX, cz: CZ, ww, tiles: [{ first: 0, sagging: sagging.length, straight: straight.length, bars: 0, box: [256, 90, -768, 768, 130, -256] }] });
  return w;
};

test('a straight contact wire becomes one edge on its upper side', () => {
  const [e, ...more] = world([], [piece([500, 105.5, -510], [525, 105.7, -512], CONTACT)]).edges([510, 100, -510]);
  assert.equal(more.length, 0); assert.equal(e.kind, 'wire');
  const r = KINDS[CONTACT][0] / 1000; for (const [p, q] of [[e.a, [500, 105.5 + r, -510]], [e.b, [525, 105.7 + r, -512]]]) p.forEach((v, i) => assert.ok(Math.abs(v - q[i]) < 0.011, `${p} is not ${q}`));
});

test('a sagging wire becomes a chain that hangs through in the middle', () => {
  const list = world([piece([490, 107, -500], [510, 107, -500], ROPE, 0.4)], []).edges([500, 100, -500]);
  assert.ok(list.length > 1); for (let i = 1; i < list.length; i++) assert.deepEqual(list[i].a, list[i - 1].b);
  assert.ok(Math.abs(Math.min(...list.map((e) => e.b[1])) - 106.6) < 0.02);
});

test('no edge from droppers, from bars, or from far away', () => {
  assert.equal(world([], [piece([500, 105, -510], [500, 107, -510], DROPPER), piece([500, 105, -510], [505, 105, -510], TUBE)]).edges([500, 100, -510]).length, 0);
  assert.equal(world([], [piece([270, 105, -510], [290, 105, -510], CONTACT)]).edges([500, 100, -510]).length, 0);
});

test('real data: whole tiles, wires at the height of wires', (t) => {
  const roots = [process.env.DATA_DIR, '/home/user/budapest-build/web', '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean), dir = roots.map((r) => `${r}/city`).find((p) => fs.existsSync(p)); if (!dir) return t.skip('no data');
  let seen = 0, all = 0, contact = 0, steep = 0;
  for (const f of fs.readdirSync(dir).filter((x) => /^n_/.test(x))) {
    const b = zlib.gunzipSync(fs.readFileSync(`${dir}/${f}`)), { meta, arrays: { ww } } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); if (!ww) continue; seen++;
    const S = new Int16Array(ww.buffer, ww.byteOffset, ww.length); let next = 0;
    meta.wires.forEach(([first, sagging, straight, bars, lo, hi], tile) => {
      if (sagging + straight + bars) assert.equal(first, next, `${f}: the tiles do not follow each other`); next += sagging + straight + bars;
      for (let i = first; i < next; i++) {
        const o = i * WORDS, kind = ww[o + 6] & 255, x0 = S[o] / 50 + 512, x1 = S[o + 3] / 50 + 512, z0 = 512 - S[o + 1] / 50, z1 = 512 - S[o + 4] / 50, y0 = ww[o + 2], y1 = ww[o + 5], sag = ww[o + 6] >> 8;
        assert.ok(KINDS[kind], `${f}: kind ${kind}`); assert.equal(kind >= 16, i >= first + sagging + straight, `${f}: a bar among the wires`); assert.equal(sag > 0, i < first + sagging, `${f}: order of sagging wires`);
        assert.ok(y0 >= lo && y1 >= lo - 1 && y0 <= hi && y1 <= hi, `${f}: ${y0} ${y1} outside ${lo} ${hi}`);
        const off = (v, k) => Math.max(k ? k * 256 - v : 0, k < 3 ? v - k * 256 - 256 : 0); assert.ok(Math.max(off((x0 + x1) / 2, tile % 4), off((z0 + z1) / 2, tile >> 2)) < 0.03, `${f}: piece ${i} lies in another tile`);
        assert.ok(Math.max(Math.abs(x1 - x0), Math.abs(z1 - z0)) / 2 <= OVER, `${f}: a piece longer than the box allows: ${x1 - x0} ${z1 - z0}`);
        if (kind === CONTACT) { const l = Math.hypot(x1 - x0, z1 - z0); contact += l; if (Math.abs(y1 - y0) / 100 > 0.12 * l + 0.05) steep++; }
      }
    });
    assert.equal(next * WORDS, ww.length, `${f}: pieces outside the tiles`); all += next;
  }
  if (!seen) return t.skip('no near file with wires');
  assert.ok(steep < 0.01 * all, `${steep} steep contact wires`);
  t.diagnostic(`${seen} regions, ${all} pieces, ${(contact / 1000).toFixed(1)} km of contact wire, ${steep} pieces of it steeper than 12 %`);
});
