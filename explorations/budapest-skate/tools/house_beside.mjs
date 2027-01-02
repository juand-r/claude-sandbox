// Photographs of houses beside the same houses in the game, for whoever designs them (docs/handover/round6/design_houses.md).
//
//     node tools/house_beside.mjs <out folder> [ids ...] [--list f.json ...] [--from 0 --count 4] [--designed name] [--size 720] [--sheet 4]
//
// ids: of buildings in buildings.pkl; --designed: all houses of pipeline/facades_ref/designed/<name>.json; without both the houses --from .. --count of the first list.
// --list: lists of the designers (docs/handover/round6/scripts/designer_lists.py): photographs, their years and the place of the camera.  Without a list only the game is drawn.
// Writes <id>_beside.png (photograph left, game right, each --size pixels wide and high), <id>.png (game only) and sheet_<n>.png with --sheet houses each, and prints the sides of each house with their
// directions, lengths and axes, and the look it has now.
//
// The picture of the game is not taken from the game: pipeline/house_stage.py cuts the house out of the city, applies the designs as they are in this moment, lets layout.js and near_mesh.js of the game make
// its walls, and draws them with the small ray tracer of the landmark kit.  So it takes seconds, no packing and no browser.  Differences: surfaces have only their colour (no stains, no grain, no graffiti), rooms
// behind the windows are missing, shops are invented, trees and houses opposite are not there.  The camera stands where the photographer stood if the photograph says it, else before the front; "camera" in the
// design changes that.  BUDAPEST_BUILD and HOUSE_STAGE (default: BUILD/house_stage) say where the city and the cut-out houses are; a house that is not there yet is cut out first (half a minute for all that are missing).
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const PYTHON = '/home/user/budapest-raw/venv/bin/python';               // as in facade.mjs

const args = process.argv.slice(2); if (!args.length) { console.error('node tools/house_beside.mjs <out folder> [ids ...] [--list f.json ...]'); process.exit(2); }
const r = spawnSync(PYTHON, ['house_stage.py', 'beside', ...args], { cwd: fileURLToPath(new URL('../pipeline', import.meta.url)), stdio: 'inherit' });
process.exit(r.status ?? 1);
