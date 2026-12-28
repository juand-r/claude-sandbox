// Lettering in the streets: does every word fit on its board, does the typeface have every letter, is the text in the right order?
// node --test tests/names_text.test.mjs    The words and letters come from web/data/names; the last test also reads the near files of DATA_DIR (or of the main checkout).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import { COLUMNS, FONT, FORM, Letters, lettering, split, wrap } from '../web/src/world/names_text.js';
import { parse } from '../web/src/core/container.js';

const DIRS = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/budapest-build/web2', '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean);
const find = (rel) => DIRS.map((d) => `${d}/${rel}`).find((f) => fs.existsSync(f));
const read = (file) => { const b = zlib.gunzipSync(fs.readFileSync(file)); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), file); };
const missing = !find('names/words.bin') && 'names/words.bin is not packed (python pack_names.py words)';
const WORDS = missing ? [] : read(find('names/words.bin')).meta.words, glyphs = missing ? null : read(find('names/glyphs.bin')), L = missing ? null : new Letters(glyphs.meta, glyphs.arrays.glyph);

// The box around the ink of a sign, in metres from the middle of its board; the picture of a glyph has a border without ink.
function ink(words, r, o = 0) {
  const { em, pad: PAD } = glyphs.meta, rec = glyphs.arrays.glyph, box = [Infinity, Infinity, -Infinity, -Infinity]; const pens = [];
  const sq = lettering(L, words, r, o, (k, x, y, size) => {
    const g = k * 7, left = x + (rec[g + 4] / 1000 + PAD / em) * size, top = y + (rec[g + 5] / 1000 - PAD / em) * size, w = (rec[g + 2] - 2 * PAD) / em * size, h = (rec[g + 3] - 2 * PAD) / em * size; pens.push([k, x, y, size]);
    box[0] = Math.min(box[0], left); box[1] = Math.min(box[1], top - h); box[2] = Math.max(box[2], left + w); box[3] = Math.max(box[3], top);
  });
  return { box, pens, sq };
}
const sign = (form, face, w, h, words, flags = 0, seed = 90) => { const r = new Uint16Array(COLUMNS); r[5] = w * 100; r[6] = h * 100; r[7] = form | face << 4 | flags << 8; r[8] = 0; r[9] = 1; r[10] = 2; r[11] = seed << 8; return ink([...words, '', '', ''].slice(0, 3), r); };
// squeezed letters are narrower than their box says, therefore the sideways test takes the pen of the last letter
const inside = ({ box }, w, h, what, slack = 0.01) => assert.ok(box[0] > -w / 2 - slack && box[2] < w / 2 + slack && box[1] > -h / 2 - slack && box[3] < h / 2 + slack, `${what}: ink ${box.map((v) => v.toFixed(2))} on a board of ${w} x ${h}`);

test('text is broken where the halves are most alike', () => {
  assert.deepEqual(split('Kis Pipa Étterem'), ['Kis Pipa', 'Étterem']); assert.equal(split('Pékség'), null); assert.deepEqual(split('Óra – Ékszer'), ['Óra', 'Ékszer']);
  assert.deepEqual(wrap('a bb ccc dddd', 5), ['a bb', 'ccc', 'dddd']);
});

test('long and short names stay on boards of all shapes', { skip: missing }, () => {
  for (const form of [FORM.panel, FORM.lightbox, FORM.letters, FORM.wood]) for (const face of [FONT.plain, FONT.narrow, FONT.serif, FONT.script, FONT.heavy, FONT.deco]) for (const [w, h] of [[1.2, 0.4], [3, 0.5], [7, 0.6], [1.6, 0.9]])
    for (const words of [['Ő'], ['Kávézó', 'KÁVÉZÓ'], ['Szűcs Őrség Gyógyszertár és Illatszer', 'GYÓGYSZERTÁR'], ['Magyarországi Németek Könyvesboltja']]) for (const caps of face === FONT.script ? [0] : [0, 1]) inside(sign(form, face, w, h, words, caps), w, h, `form ${form}, face ${face}, ${words[0]}`, 0.03);
});

test('an accent does not touch the line above it', { skip: missing }, () => {
  const { em, pad } = glyphs.meta, rec = glyphs.arrays.glyph, top = ([k, , y, size]) => y + (rec[k * 7 + 5] / 1000 - pad / em) * size, low = (p) => top(p) - (rec[p[0] * 7 + 3] - 2 * pad) / em * p[3];
  for (const form of [FORM.panel, FORM.wood]) for (const face of [FONT.plain, FONT.serif, FONT.deco]) for (const [w, h] of [[1.8, 0.4], [2.2, 0.5]]) {
    const { pens } = sign(form, face, w, h, ['Komédiás Kávéház'], 1), rows = [...new Set(pens.map((p) => p[2]))].sort((a, b) => b - a); if (rows.length < 2) continue;
    const above = Math.min(...pens.filter((p) => p[2] === rows[0]).map(low)), below = Math.max(...pens.filter((p) => p[2] === rows[1]).map(top)); assert.ok(above > below, `${above} above ${below} on a board of ${w} x ${h}`);
  }
});

test('street name plate: district above, name in the middle, numbers below, arrow the way the numbers rise', { skip: missing }, () => {
  const icon = L.faces[FONT.icon].at, name = (i) => L.faces[FONT.plate].chars[i - L.faces[FONT.plate].first];
  const { pens, sq } = sign(FORM.street, FONT.plate, 0.7, 0.4, ['Bajcsy-Zsilinszky út', 'V. kerület, Belváros-Lipótváros', '2>16']), rows = [...new Set(pens.filter((p) => p[0] < L.faces[FONT.icon].first).map((p) => p[2].toFixed(4)))].map(Number);
  assert.equal(rows.length, 3); assert.ok(sq < 1 && sq > 0.6, `squeezed to ${sq}`);
  const low = pens.filter((p) => Math.abs(p[2] - Math.min(...rows)) < 0.01).sort((a, b) => a[1] - b[1]); assert.deepEqual(low.map((p) => (p[0] === icon.get('arrow') ? '>' : name(p[0]))), ['2', '>', '1', '6']);
  assert.ok(sign(FORM.street, FONT.plate, 0.7, 0.4, ['Fő utca', 'I. kerület', '16<2']).pens.some((p) => p[0] === icon.get('back'))); assert.ok(sign(FORM.street, FONT.plate, 0.7, 0.4, ['Fő utca', 'I. kerület']).pens.some((p) => p[0] === icon.get('ornament')));
});

test('a letter that no typeface has is an error', { skip: missing }, () => assert.throws(() => sign(FORM.panel, FONT.plain, 3, 0.5, ['Ж']), /has no glyph/));

// Two signs with their faces in the same plane flicker where they cover each other.
test('signs of the packed regions do not lie in each other', { skip: missing }, (t) => {
  const CELL = 8, seen = new Set(), found = []; let n = 0;
  for (const d of DIRS.filter((f) => fs.existsSync(`${f}/city`))) for (const f of fs.readdirSync(`${d}/city`).filter((q) => q.startsWith('n_'))) {
    if (seen.has(f)) continue; seen.add(f); const nm = read(`${d}/city/${f}`).arrays.nm; if (!nm) continue; const r = new Uint16Array(nm.buffer, nm.byteOffset, nm.length), cells = new Map();
    for (let o = 0; o < nm.length; o += COLUMNS, n++) {
      const form = r[o + 7] & 15; if ([FORM.letters, FORM.valance, FORM.awning, FORM.stop].includes(form)) continue;           // no board, or cloth
      const a = r[o + 3] / 65536 * 2 * Math.PI, s = { x: (nm[o] + (r[o + 4] & 255) / 256) * 0.02, z: (nm[o + 1] + (r[o + 4] >> 8) / 256) * 0.02, y: r[o + 2] / 100, nx: Math.sin(a), nz: -Math.cos(a), w: r[o + 5] / 100, h: r[o + 6] / 100, out: (r[o + 12] & 255) / 100, text: WORDS[r[o + 8]] };
      const cx = Math.floor(s.x / CELL), cz = Math.floor(s.z / CELL);
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const q of cells.get(`${cx + i},${cz + j}`) ?? []) {
        const dx = q.x - s.x, dz = q.z - s.z; if (s.nx * q.nx + s.nz * q.nz < 0.999 || Math.abs(dx * s.nx + dz * s.nz + q.out - s.out) > 0.004) continue;
        if ((s.w + q.w) / 2 - Math.abs(dz * s.nx - dx * s.nz) > 0.03 && (s.h + q.h) / 2 - Math.abs(s.y - q.y) > 0.03) found.push(`${f}: "${s.text}" and "${q.text}" at ${s.x.toFixed(1)}, ${s.z.toFixed(1)}`);
      }
      const k = `${cx},${cz}`; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(s);
    }
  }
  if (!n) return t.skip('no near file with the array nm'); t.diagnostic(`${n} signs, ${found.length} pairs in one plane${found.length ? ': ' + found.slice(0, 5).join('; ') : ''}`);
  assert.ok(found.length <= n / 2000, `${found.length} of ${n} signs lie in another one: ${found.slice(0, 8).join('; ')}`);       // a few houses of the map stand in each other
});

test('all signs of the packed regions: every word has its letters and stays on its board', { skip: missing }, (t) => {
  const files = DIRS.filter((d) => fs.existsSync(`${d}/city`)).flatMap((d) => fs.readdirSync(`${d}/city`).filter((f) => f.startsWith('n_')).map((f) => `${d}/city/${f}`)); const seen = new Set(); let n = 0, most = 0;
  for (const f of files) {
    const key = f.split('/').pop(); if (seen.has(key)) continue; seen.add(key); const nm = read(f).arrays.nm; if (!nm) continue; const r = new Uint16Array(nm.buffer, nm.byteOffset, nm.length);
    for (let o = 0; o < r.length; o += COLUMNS, n++) {
      const form = r[o + 7] & 15; if (!WORDS[r[o + 8]]) continue; const { box, pens, sq } = ink(WORDS, r, o), w = r[o + 5] / 100, h = r[o + 6] / 100, wide = form === FORM.street ? Math.max(...pens.map((p) => Math.abs(p[1]))) : Math.max(-box[0], box[2]);
      const over = Math.max(wide - w / 2, box[3] - h / 2, form === FORM.cross ? 0 : -h / 2 - box[1]); most = Math.max(most, over); assert.ok(sq > 0.3, `"${WORDS[r[o + 8]]}" is pressed together to ${sq}`);
      assert.ok(over < 0.035, `${key}: "${WORDS[r[o + 8]]}" form ${form} is ${(over * 100).toFixed(1)} cm beyond its board of ${w} x ${h}`);
    }
  }
  if (!n) return t.skip('no near file with the array nm'); t.diagnostic(`${n} signs, at most ${(most * 100).toFixed(1)} cm of ink beyond a board`);
});
