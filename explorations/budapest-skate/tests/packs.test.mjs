// Packs of a release: tools/packs.mjs joins the files, web/src/core/net.js gives them back one by one.
import test from 'node:test';
import assert from 'node:assert/strict';
import { group } from '../tools/packs.mjs';
import { getFile } from '../web/src/core/net.js';

const KB = 1024, file = (rel, size) => ({ rel, bytes: Buffer.alloc(size, rel) });
const PLACES = { basilica: [1036, 326], parliament: [330, 700], citadella: [200, -1500] };
const FILES = [];
for (let x = -3; x < 5; x++) for (let y = -4; y < 4; y++) FILES.push(file(`data/city/r_${x}_${y}.bin`, x === 0 ? 900 * KB : 200 * KB), file(`data/city/n_${x}_${y}.bin`, 60 * KB), file(`data/far/g_${x}_${y}.webp`, 40 * KB));
for (const name of Object.keys(PLACES)) FILES.push(file(`data/sights/${name}.bin`, 90 * KB), file(`data/sights/${name}_0.bin`, 600 * KB));
for (let i = 0; i < 20; i++) FILES.push(file(`data/tex/m${i}_a.webp`, 50 * KB), file(`data/tex/m${i}_b.webp`, 30 * KB));
FILES.push(file('data/sights/far.bin', 800 * KB), file('data/far/far.bin', 3400 * KB), file('data/far/small.bin', 1350 * KB), file('data/far/ground.webp', 100 * KB), file('data/tex/water.webp', 10 * KB));

const { packs, alone } = group(FILES, PLACES), packOf = new Map(packs.flatMap((p) => p.files.map((f) => [f.rel, p.name])));

test('every file is in exactly one pack or stands alone', () => {
  assert.deepEqual([...packs.flatMap((p) => p.files), ...alone].map((f) => f.rel).sort(), FILES.map((f) => f.rel).sort());
  assert.ok(alone.every((f) => !f.rel.endsWith('.bin')), 'visitors get no .bin files');
});

test('neighbours lie together, and only a single file makes a pack larger than its limit', () => {
  assert.equal(packOf.get('data/city/r_2_0.bin'), packOf.get('data/city/r_3_1.bin'));
  assert.notEqual(packOf.get('data/city/r_-1_2.bin'), packOf.get('data/city/r_0_2.bin'));
  assert.notEqual(packOf.get('data/city/r_0_2.bin'), packOf.get('data/city/r_0_3.bin'), 'two regions of 900 KB and two of 200 KB are too much for one pack');
  const first = packs.filter((p) => p.name.startsWith('region_first')).map((p) => p.files.map((f) => f.rel)); assert.equal(first.flat().length, 4);
  for (const l of first) { const worker = new Set(l.map((r) => { const [x, y] = r.match(/-?\d+/g).map(Number); return (Math.floor(x / 2) + Math.floor(y / 2)) & 1; })); assert.equal(worker.size, 1, 'each of these packs is read by one worker'); }
  for (const p of packs) assert.ok(p.files.length === 1 || p.files.reduce((a, f) => a + f.bytes.length, 0) <= 2000 * KB, p.name);
});

test('a landmark without a place is an error', () => assert.throws(() => group([file('data/sights/nowhere.bin', 10)], PLACES), /No place is known for the landmark nowhere/));

const options = (log, answer = () => true) => ({
  packs: Object.fromEntries(packs.map((p) => [p.name, p.files.map((f) => f.rel).join(' ')])), wait: async () => {},
  get: async (url) => {
    log.push(url); if (!answer(log.length)) return new Response('', { status: 503 });
    const p = packs.find((q) => url.endsWith(`data/packs/${q.name}.json`)); if (!p) return new Response(FILES.find((f) => url.endsWith(f.rel)).bytes);
    return new Response(JSON.stringify({ files: Object.fromEntries(p.files.map((f) => [f.rel, f.bytes.toString('base64')])) }));
  },
});

test('getFile takes a file out of its pack; two files of one pack need one request', async () => {
  const log = [], o = options(log), root = 'https://a.test/x/';
  const [a, b] = await Promise.all(['data/city/r_2_0.bin', 'data/city/r_3_1.bin'].map((f) => getFile(root + f, null, o)));
  assert.deepEqual(Buffer.from(a), FILES.find((f) => f.rel === 'data/city/r_2_0.bin').bytes); assert.equal(b.byteLength, 200 * KB);
  assert.deepEqual(log, [root + `data/packs/${packOf.get('data/city/r_2_0.bin')}.json`]);
  const pic = await getFile('./data/tex/m3_a.webp', (r) => r.blob(), o); assert.equal(pic.type, 'image/webp'); assert.equal(pic.size, 50 * KB);
  const log2 = [], whole = await getFile('./data/far/ground.webp', null, options(log2)); assert.equal(whole.byteLength, 100 * KB); assert.deepEqual(log2, ['./data/far/ground.webp']);
});

test('a pack is asked for again when the line breaks, and once more later after it was lost', async () => {
  const log = [], o = options(log, (n) => n > 2), f = 'https://b.test/data/city/n_2_0.bin';
  assert.equal((await getFile(f, null, o)).byteLength, 60 * KB); assert.equal(log.length, 3);
  const dead = [], url = 'https://c.test/data/city/n_2_0.bin';
  await assert.rejects(getFile(url, null, options(dead, () => false)), /did not arrive: the server answers 503/); assert.equal(dead.length, 4);
  assert.equal((await getFile(url, null, options([]))).byteLength, 60 * KB);
});
