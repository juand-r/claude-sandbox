// Prepares the game for publishing as a page on claude.ai, or on any static web server.   node tools/release.mjs <folder> [--plain]
//
// The host claude.ai serves text, pictures and sound, but gives no binary files to visitors, and one version of a page holds at most 512 files and 256 MiB.  Nearly all
// files of data/ are therefore joined in about 350 packs, data/packs/<name>.json = {"what": "...", "files": {"data/city/r_0_0.bin": "<base64>", ...}};
// packs.mjs decides what lies together, and web/src/core/form.js tells the loader.  The host promises to show fonts only from inside a page, so those of
// index.html are written into it.  Everything else is copied as it is.
// The data come from web/data and, as long as they are not in git, from the build folder (city/ and sights/).  --plain copies all files as they are, for a server of one's own.  DATA_DIR: another place of web/data, BUILD_DIR: another one of the build folder.
// Prints the batches for uploading: at most 250 files and 60 MB in one call.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { group } from './packs.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), WEB = path.resolve(HERE, '../web');
const DATA = process.env.DATA_DIR ?? path.join(WEB, 'data'), BUILD = process.env.BUILD_DIR ?? '/home/user/budapest-build/web2', plain = process.argv.includes('--plain'), [out] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
if (!out) throw new Error('usage: node tools/release.mjs <folder> [--plain]');
if (fs.existsSync(out) && fs.readdirSync(out).length) throw new Error(`${out} is not empty`);
// Not needed by the game: models one by one (it loads them joined, from sights/ and props/library.bin) and the cloud noise (it computes its own).
const PARTS = (p) => p === 'data/tex/clouds.bin.gz' || p === 'data/landmarks' || p === 'data/modules' || (p.startsWith('data/props/') && p !== 'data/props/library.bin');
const SERVED = new Set(['.html', '.js', '.mjs', '.css', '.json', '.webp', '.png', '.jpg', '.svg', '.mp3', '.wav', '.woff2', '.txt', '.csv']);
const MAX_FILES = 512, MAX_FILE = 32 * 2 ** 20, MAX_BYTES = 256 * 2 ** 20, BATCH_FILES = 250, BATCH_BYTES = 60 * 2 ** 20;

// The fonts of index.html as data: addresses.
function fonts(html) {
  let n = 0; const s = html.replace(/<link rel="preload"[^>]*as="font"[^>]*>\n/g, '').replace(/url\(\.\/data\/([^)]+\.woff2)\)/g, (_, f) => { n++; return `url(data:font/woff2;base64,${fs.readFileSync(path.join(DATA, f)).toString('base64')})`; });
  if (!n || s.includes('.woff2')) throw new Error('index.html: the fonts were not found where they were expected'); return s;
}

const FORM = 'src/core/form.js', files = [], loose = [], WRAP = new Set(['.bin', '.webp']);
const put = (rel, bytes) => { const to = path.join(out, rel); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, bytes); if (bytes.length > MAX_FILE) throw new Error(`${rel} is too large: ${bytes.length}`); files.push({ rel, size: bytes.length }); };
const walk = (dir, rel, skip) => {
  for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
    const from = path.join(dir, e.name), to = rel ? `${rel}/${e.name}` : e.name;
    if (skip?.(to) || e.name.startsWith('.')) continue;
    if (e.isDirectory()) { walk(from, to, skip); continue; }
    const bytes = fs.readFileSync(from), ext = path.extname(e.name);
    if (plain) put(to, bytes);
    else if (to.startsWith('data/') && (WRAP.has(ext) || to.startsWith('data/vehicles/'))) loose.push({ rel: to, bytes });
    else if (to === 'index.html') put(to, Buffer.from(fonts(bytes.toString())));
    else if (SERVED.has(ext)) { if (to !== FORM) put(to, bytes); }
    else throw new Error(`${to}: this type is not served`);
  }
};
walk(WEB, '', (p) => ['data', 'studio.html', 'sound_room.html', 'src/studio.js'].includes(p) || p.startsWith('src/ui/demo'));        // the studio is a tool for the makers of models, the demo one for the interface
const made = fs.readdirSync(BUILD).filter((d) => !fs.existsSync(path.join(DATA, d)));
walk(DATA, 'data', PARTS);
for (const d of made) walk(path.join(BUILD, d), 'data/' + d);
if (!plain) {
  const { list } = JSON.parse(fs.readFileSync(path.join(out, 'data/sights/index.json'), 'utf8'));
  const { packs, alone } = group(loose, Object.fromEntries(list.map((l) => [l.name, [l.place.x, -l.place.z]])));
  for (const f of alone) put(f.rel, f.bytes);
  for (const p of packs) put(`data/packs/${p.name}.json`, Buffer.from(JSON.stringify({ what: 'Files of the game in base64; each is a picture or a container as described in pipeline/container.py', files: Object.fromEntries(p.files.map((f) => [f.rel, f.bytes.toString('base64')])) }) + '\n'));
  const from = fs.readFileSync(path.join(WEB, FORM), 'utf8'), to = from.replace('PACKS = null', 'PACKS = {\n' + packs.map((p) => `  ${JSON.stringify(p.name)}: ${JSON.stringify(p.files.map((f) => f.rel).join(' '))},`).join('\n') + '\n}');
  if (to === from) throw new Error('form.js was not changed'); put(FORM, Buffer.from(to));
  const all = files.reduce((a, f) => a + f.size, 0); if (all > MAX_BYTES) throw new Error(`${(all / 2 ** 20).toFixed(1)} MiB; one version of a page holds at most ${MAX_BYTES / 2 ** 20}`);
  if (files.length > MAX_FILES) throw new Error(`${files.length} files; one version of a page holds at most ${MAX_FILES}`);
}
for (const must of ['data/city/index.json', 'data/sights/index.json', ...(plain ? ['data/far/far.bin'] : ['data/packs/far_far.json'])]) if (!files.some((f) => f.rel === must)) throw new Error(must + ' is missing');

const batches = [[]]; let bytes = 0;
for (const f of files) {
  if (batches.at(-1).length >= BATCH_FILES || bytes + f.size > BATCH_BYTES) { batches.push([]); bytes = 0; }
  batches.at(-1).push(f); bytes += f.size;
}
fs.writeFileSync(out + '.batches.json', JSON.stringify(batches.map((b) => b.map((f) => ({ as: f.rel, path: path.resolve(out, f.rel) })))));
console.log(`${files.length} files, ${(files.reduce((a, f) => a + f.size, 0) / 1e6).toFixed(1)} MB, in ${batches.length} batches (${out}.batches.json)`);
