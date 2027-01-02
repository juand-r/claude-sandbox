// Photographs of houses beside the same houses in the game, for whoever designs them (docs/handover/round6/design_houses.md).
//
//     node tools/house_beside.mjs <out folder> [ids ...] [--list f.json] [--from 0 --count 4] [--designed name] [--size 720] [--sheet 4] [--game] [--tier low]
//
// ids: of buildings in buildings.pkl; --designed: all houses of pipeline/facades_ref/designed/<name>.json; without both the houses --from .. --count of the first list.
// --list (may be given several times): lists of the designers (docs/handover/round6/scripts/designer_lists.py): photographs, their years and the place of the camera.  Without a list only the game is drawn.
// Writes <id>_beside.png (photograph left, game right, each --size pixels wide and high), <id>.png (game only) and sheet_<n>.png with --sheet houses each, and prints the sides of each house with their
// directions, lengths and axes, and the look it has now.
//
// The picture of the game is not taken from the game: pipeline/house_stage.py cuts the house out of the city, applies the designs as they are in this moment, lets layout.js and near_mesh.js of the game make
// its walls, and draws them with the small ray tracer of the landmark kit.  So it takes seconds, no packing and no browser.  Differences: surfaces have only their colour (no stains, no grain, no graffiti), rooms
// behind the windows are missing, shops are invented, trees and houses opposite are not there.  The camera stands where the photographer stood if the photograph says it, else before the front; "camera" in the
// design changes that.  BUDAPEST_BUILD and HOUSE_STAGE (default: BUILD/house_stage) say where the city and the cut-out houses are; a house that is not there yet is cut out first (half a minute for all that are missing).
//
// --game: the same cameras in the real renderer, for a last check.  Takes minutes, and the houses must be packed (BUDAPEST_REGIONS="1,0" python pack_buildings.py, pack_shops.py, pack_names.py, pack.py all $DATA_DIR/city).
// Only city, shops and sky are drawn; the sun stands beside the front if it ever does.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PYTHON = '/home/user/budapest-raw/venv/bin/python';               // as in facade.mjs
const all = process.argv.slice(2), game = all.includes('--game'), t = all.indexOf('--tier'), tier = t < 0 ? 'high' : all[t + 1], args = all.filter((v, i) => v !== '--game' && (t < 0 || (i !== t && i !== t + 1)));
if (!args.length) { console.error('node tools/house_beside.mjs <out folder> [ids ...] [--list f.json]'); process.exit(2); }
const python = (what) => { const r = spawnSync(PYTHON, ['house_stage.py', what, ...args], { cwd: fileURLToPath(new URL('../pipeline', import.meta.url)), stdio: game && what === 'beside' ? 'ignore' : 'inherit' }); if (r.status) process.exit(r.status); };

if (game) for (const f of fs.existsSync(args[0]) ? fs.readdirSync(args[0]) : []) if (f.endsWith('.json')) fs.rmSync(path.join(args[0], f));       // only the houses of this call are taken
python('beside');
if (game) {
  const { open, shoot } = await import('./shot.mjs'), size = args.includes('--size') ? args[args.indexOf('--size') + 1] : 720, g = await open({ size: `${size}x${size}`, tier, quiet: true, query: 'parts=City,RoomSheet,Solid,Nearby,Names,Probe' }), deg = 180 / Math.PI;
  try {
    for (const f of fs.readdirSync(args[0]).filter((n) => n.endsWith('.json'))) {
      const { camera: { eye: [e, n, up], at, fov, side } } = JSON.parse(fs.readFileSync(path.join(args[0], f), 'utf8')), d = [at[0] - e, at[1] - n, at[2] - up];
      const hour = Math.max(8, Math.min(17, 12 + ((side + 38) % 360 - 180) / 15));
      await shoot(g.page, { at: `${e},+${up},${-n}`, look: `${(Math.atan2(d[0], d[1]) * deg + 360) % 360},${Math.atan2(d[2], Math.hypot(d[0], d[1])) * deg}`, fov, hour, day: 172, frames: 6 }, path.join(args[0], f.replace('.json', '.png')));
    }
  } finally { await g.close(); }
  python('sheets'); if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page: ${g.errors[0].slice(0, 600)}`); process.exitCode = 1; }
}
