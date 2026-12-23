// Contact sheet of one model of the kit in the real renderer.
//   node tools/model.mjs landmarks/basilica sheet.png [--size 640x400] [--hour 15] [--only 0,1,5] [--views views.json]
// The file is looked up like all game data (tools/serve.mjs): DATA_DIR, then web/data.
// Standard views: 0 front from the street, 1 front left from above, 2 right side, 3 back from above, 4 close to the front, 5 front at night,
// 6 level 1 from its own distance, 7 level 2 from its own distance.
// views.json: [{"eye": [x, y, z], "at": [x, y, z], "fov": 55, "hour": 15, "level": 0}, ...] in the frame of the kit (x right, y into the depth, z up).
import { execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), [model, out] = a._;
if (!model || !out) { console.error('usage: node tools/model.mjs landmarks/name sheet.png [options]'); process.exit(2); }
const g = await open({ size: a.size ?? '640x400', page: 'studio.html', query: 'model=' + model, quiet: true });
try {
  const { min, max, levels } = await g.page.evaluate(() => { const m = window.game.studio.model; return { min: m.min, max: m.max, levels: m.meta.lods }; });
  const x0 = min[0], x1 = max[0], z0 = min[1], z1 = max[1], y0 = -max[2], y1 = -min[2], cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, w = x1 - x0, d = y1 - y0, h = z1 - z0, hour = +(a.hour ?? 15), mid = z0 + h * 0.45, r = Math.hypot(w, d, h) / 2;
  const far = Math.max(w * 0.95, h * 1.7, 3), std = [
    { eye: [cx, y0 - far, Math.min(1.7, z1)], at: [cx, y0, h * 0.42], fov: 62 }, { eye: [cx - r * 1.5, cy - r * 1.7, z0 + h * 0.9 + r * 0.5], at: [cx, cy, mid], fov: 45 },
    { eye: [x1 + Math.max(d * 0.95, h * 1.7, 3), cy, Math.min(1.7, z1)], at: [x1, cy, h * 0.42], fov: 62 }, { eye: [cx + r * 1.5, cy + r * 1.7, z0 + h * 0.9 + r * 0.9], at: [cx, cy, mid], fov: 45 },
    { eye: [cx - Math.min(w * 0.2, 6), y0 - Math.max(2, Math.min(9, h * 0.6)), Math.min(1.7, h * 0.6)], at: [cx, y0, Math.min(h * 0.45, 5)], fov: 75 }, { eye: [cx, y0 - far, Math.min(1.7, z1)], at: [cx, y0, h * 0.42], fov: 62, hour: 22 },
    { eye: [cx - 170, y0 - 200, 20], at: [cx, cy, mid], fov: Math.min(60, r / 260 * 130), level: 1 }, { eye: [cx - 600, y0 - 700, 60], at: [cx, cy, mid], fov: Math.min(60, r / 920 * 130), level: 2 }];
  const views = a.views ? JSON.parse(fs.readFileSync(a.views, 'utf8')) : a.only !== undefined ? String(a.only).split(',').map((i) => std[+i]) : std, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'model-')), files = [];
  for (const [i, v] of views.entries()) {
    const s = await g.page.evaluate((v) => window.game.studio.view(v.eye, v.at, v.fov ?? 60, v.hour, v.level), { ...v, hour: v.hour ?? hour });
    const url = await g.page.evaluate(() => window.game.picture()), f = path.join(dir, i + '.png'); fs.writeFileSync(f, Buffer.from(url.split(',')[1], 'base64')); files.push(f);
    if (i === 0) console.log(`${model}: ${s.tris} triangles with shadows, ${s.draws} draws`);
  }
  execFileSync('montage', [...files, '-tile', `${Math.min(3, files.length)}x`, '-geometry', '+3+3', out]); fs.rmSync(dir, { recursive: true });
  console.log(`${out}: box x ${x0}..${x1}, y ${y0}..${y1}, z ${z0}..${z1}; triangles ${levels.map((l) => l.triangles).join(' / ')}`);
} finally { await g.close(); }
if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page:\n${g.errors.join('\n')}`); process.exitCode = 1; }
