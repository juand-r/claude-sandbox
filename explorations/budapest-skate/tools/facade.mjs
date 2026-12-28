// House fronts in the real renderer, on an invented street (pipeline/test_street.py).
//   node tools/facade.mjs out.png --pieces a,b,c [--look '{"wall":"#d9c49a"}']      one house for each piece
//   node tools/facade.mjs out.png --styles eclectic,secession [--count 5]           houses as the rules of facade_table.py make them
//   node tools/facade.mjs out.png --houses '[{"style":"eclectic","levels":4,"look":{...}}]'
//   options: --only 0,1,2,3,4 (views), --hour 10, --size 800x500, --levels 4, --keep folder, --trade old_restaurant,clothes (the shops take these in turn; names in facade/trades.js)
// Views: 0 along the street, 1 the first houses from the other pavement, 2 one window from 6 m, 3 the whole row from 60 m, 4 from 150 m, 5 along the street at night, 6 in the shade (other side).
import { execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

function parse(argv) { const o = { _: [] }; for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) o[argv[i].slice(2)] = argv[++i]; else o._.push(argv[i]); return o; }
const a = parse(process.argv.slice(2)), out = a._[0], root = path.resolve(import.meta.dirname, '..'), py = '/home/user/budapest-raw/venv/bin/python';
if (!out || !(a.pieces || a.styles || a.houses)) { console.error('usage: node tools/facade.mjs out.png --pieces a,b | --styles eclectic,villa | --houses json'); process.exit(2); }
const look = a.look ? JSON.parse(a.look) : {}, levels = +(a.levels ?? 4), count = +(a.count ?? 5); let houses;
if (a.houses) houses = JSON.parse(a.houses.startsWith('[') ? a.houses : fs.readFileSync(a.houses, 'utf8'));
else if (a.styles) houses = a.styles.split(',').flatMap((style) => Array.from({ length: count }, (_, i) => ({ id: `${style}${i}`, style, levels: Math.max(1, levels + (i % 3) - 1), width: 14 + (i * 7) % 11, year: null })));
else {
  const role = JSON.parse(execFileSync(py, ['-c', 'import json; from modules import base; print(json.dumps({m.name: m.role for m in base.load()}))'], { cwd: path.join(root, 'pipeline'), encoding: 'utf8' }));
  houses = a.pieces.split(',').map((p, i) => {
    const r = role[p]; if (!r) throw new Error(`no piece called ${p}`);
    const own = { upper: { mod1: p, mod2: p, modTop: p }, attic: { modTop: p }, ground: { modGround: p, flags: 0 }, gate: { door: p }, shop: { shop: p, flags: 1, shopShare: 255 }, balcony: { balcony: p, balconyShare: 255 }, blind: { mod2: p }, stair: { modYard: p } }[r];
    return { id: `p${i}`, style: 'eclectic', levels, width: 13, look: { ...own, ...look } };
  });
}
const dir = a.keep ? path.resolve(a.keep) : fs.mkdtempSync(path.join(os.tmpdir(), 'street-'));
process.stdout.write(execFileSync(py, ['test_street.py', dir, JSON.stringify(houses)], { cwd: path.join(root, 'pipeline'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] }).split('\n').filter((l) => /^(buildings|not made)/.test(l)).join('\n') + '\n');
process.env.DATA_DIR = path.join(dir, 'data');                     // before the server module is loaded
const { open, shoot } = await import('./shot.mjs');
const total = houses.filter((h) => !h.side).reduce((s, h) => s + (h.width ?? 18), 0), west = 512 - total / 2, hour = +(a.hour ?? 10), x = (d) => (west + d).toFixed(1);
const views = [
  { at: `${x(-2)},+1.7,-506.5`, look: '72,9', fov: 65 }, { at: `${x(13)},+1.7,-505`, look: '0,24', fov: 75 }, { at: `${x(6)},+3.2,-513.5`, look: '12,20', fov: 60 }, { at: `${x(-58)},+1.7,-509`, look: '83,4', fov: 30 },
  { at: `${x(-150)},+4,-509`, look: '87,2', fov: 16 }, { at: `${x(-2)},+1.7,-506.5`, look: '72,9', fov: 65, hour: 21.8 }, { at: `${x(-2)},+1.7,-517.5`, look: '108,9', fov: 65 }];
const g = await open({ size: a.size ?? '800x500', quiet: true, query: `parts=City,RoomSheet,Solid,Probe${a.trade ? `&trade=${a.trade}` : ''}` }), files = [];
try {
  for (const i of a.only !== undefined ? String(a.only).split(',') : [0, 1, 2, 3]) {
    const f = path.join(dir, `v${i}.png`), st = await shoot(g.page, { hour, day: 172, frames: 6, ...views[+i] }, f); files.push(f);
    console.log(`view ${i}: ${st.draws} draws, ${st.tris} triangles`);
  }
} finally { await g.close(); }
execFileSync('montage', [...files, '-tile', `${Math.min(2, files.length)}x`, '-geometry', '+3+3', out]);
if (!a.keep) fs.rmSync(dir, { recursive: true });
if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page: ${g.errors[0].slice(0, 300)}`); process.exitCode = 1; }
