// Prepares the game for publishing as a page on claude.ai.   node tools/release.mjs <folder> [data folder]
//
// That host serves text, pictures and sound, but gives no binary files to visitors.  Every .bin file (gzip inside) is therefore written as
// <name>.bin.json = {"what": "...", "base64": "..."}, and web/src/core/form.js tells the loader.  It promises to show fonts only from inside a
// page, so those of index.html are written into it.  Everything else is copied as it is.
// Prints the batches for uploading: at most 250 files and 60 MB in one call.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), WEB = path.resolve(HERE, '../web');
const [out, dataDir] = process.argv.slice(2);
if (!out) throw new Error('usage: node tools/release.mjs <folder> [data folder]');
if (fs.existsSync(out) && fs.readdirSync(out).length) throw new Error(`${out} is not empty`);
const DATA = dataDir ?? path.join(WEB, 'data');
const SERVED = new Set(['.html', '.js', '.mjs', '.css', '.json', '.webp', '.png', '.jpg', '.svg', '.mp3', '.wav', '.woff2', '.txt', '.csv']);
const MAX_FILE = 32 * 2 ** 20, BATCH_FILES = 250, BATCH_BYTES = 60 * 2 ** 20;

// The fonts of index.html as data: addresses.
function fonts(html) {
  let n = 0; const s = html.replace(/<link rel="preload"[^>]*as="font"[^>]*>\n/g, '').replace(/url\(\.\/data\/([^)]+\.woff2)\)/g, (_, f) => { n++; return `url(data:font/woff2;base64,${fs.readFileSync(path.join(DATA, f)).toString('base64')})`; });
  if (!n || s.includes('.woff2')) throw new Error('index.html: the fonts were not found where they were expected'); return s;
}

const files = [];
const put = (rel, bytes) => { const to = path.join(out, rel); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, bytes); if (bytes.length > MAX_FILE) throw new Error(`${rel} is too large: ${bytes.length}`); files.push({ rel, size: bytes.length }); };
const walk = (dir, rel, skip) => {
  for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
    const from = path.join(dir, e.name), to = rel ? `${rel}/${e.name}` : e.name;
    if (skip?.(to) || e.name.startsWith('.')) continue;
    if (e.isDirectory()) { walk(from, to, skip); continue; }
    const bytes = fs.readFileSync(from), ext = path.extname(e.name);
    if (ext === '.bin') put(to + '.json', Buffer.from(JSON.stringify({ what: `Data of the game: ${to}, a container as described in pipeline/container.py`, base64: bytes.toString('base64') }) + '\n'));
    else if (to === 'index.html') put(to, Buffer.from(fonts(bytes.toString())));
    else if (SERVED.has(ext)) put(to, to === 'src/core/form.js' ? Buffer.from(bytes.toString().replace('WRAPPED = false', 'WRAPPED = true')) : bytes);
    else throw new Error(`${to}: this type is not served`);
  }
};
walk(WEB, '', (p) => ['data', 'studio.html', 'src/studio.js'].includes(p) || p.startsWith('src/ui/demo'));        // the studio is a tool for the makers of models, the demo one for the interface
walk(DATA, 'data');
if (!fs.readFileSync(path.join(out, 'src/core/form.js'), 'utf8').includes('WRAPPED = true')) throw new Error('form.js was not changed');

const batches = [[]]; let bytes = 0;
for (const f of files) {
  if (batches.at(-1).length >= BATCH_FILES || bytes + f.size > BATCH_BYTES) { batches.push([]); bytes = 0; }
  batches.at(-1).push(f); bytes += f.size;
}
fs.writeFileSync(out + '.batches.json', JSON.stringify(batches.map((b) => b.map((f) => ({ as: f.rel, path: path.resolve(out, f.rel) })))));
console.log(`${files.length} files, ${(files.reduce((a, f) => a + f.size, 0) / 1e6).toFixed(1)} MB, in ${batches.length} batches (${out}.batches.json)`);
