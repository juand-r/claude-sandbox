// Contact sheets of Pamacs on a bare stage; needs no data of the city.
//   node tests/pamacs_sheet.mjs out.png [scene:t[:view] ...] [--views near,behind,side,front] [--size 300x300] [--cols 8] [--hour 15] [--weather clear]
//                               [--heading 200] [--frames 4] [--tier high] [--paper] [--play]
// Without scenes: every scene in the four views, which takes some minutes.  Scenes and views: docs/PAMACS.md.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), PAGE_LIMIT = 1500000;              // ms: on a full machine one waits long for the page
process.env.DATA_DIR = path.join(HERE, 'pamacs_stage');            // before the server module is loaded
const { open, args } = await import('../tools/shot.mjs'), { SCENES } = await import('../web/src/game/pamacs_demo.js');
const { _: [out, ...asked], views = 'near,behind,side,front', size = '300x300', cols = 8, hour = 15, weather = 'clear', heading = 200, frames = 4, tier = 'high', paper = false, play = false } = args(process.argv.slice(2));
if (!out) throw new Error('usage: node tests/pamacs_sheet.mjs out.png [scene:t[:view] ...] [options], see the top of this file');
const MOMENT = { jump: 0.25, bail: 0.4, shoulder: 0.25, ledge: 0.15, climb: 0.3, look: 1.2, glide: 0, backwards: 0 };          // seconds; 0.5 for the others
const list = (asked.length ? asked : Object.keys(SCENES).map((s) => `${s}:${MOMENT[s] ?? 0.5}`)).flatMap((s) => { const [name, t, view] = s.split(':'); return (view ? [view] : views.split(',')).map((v) => ({ name, t: +t, view: v })); });

const g = await open({ size, tier, page: 'data/stage.html', timeout: PAGE_LIMIT, quiet: true });
try {
  const [w, h] = size.split('x').map(Number);
  await g.page.evaluate(([W, H, paper]) => { const c = document.createElement('canvas'); c.width = W; c.height = H; window.sheet = c.getContext('2d'); sheet.font = '12px sans-serif'; sheet.fillStyle = '#e33'; game.floor.paper = +paper; }, [w * cols, h * Math.ceil(list.length / cols), !!paper]);
  for (const [i, s] of list.entries()) await g.page.evaluate(async ({ s, x, y, hour, weather, frames, heading, play }) => {
    await game.pamacs.demo(s.name, s.t, { view: s.view, at: [0, 0], heading, play }); await game.pose({ hour, weather, frames });
    const m = new Image(); m.src = game.picture(); await m.decode(); sheet.drawImage(m, x, y); sheet.fillText(`${s.name} ${s.t} ${s.view}`, x + 5, y + 14);
  }, { s, x: i % cols * w, y: Math.floor(i / cols) * h, hour: +hour, weather, frames: +frames, heading: +heading, play: !!play });
  fs.writeFileSync(out, Buffer.from((await g.page.evaluate(() => sheet.canvas.toDataURL('image/png'))).split(',')[1], 'base64'));
  console.log(`${out}: ${list.length} pictures`);
} finally { await g.close(); }
if (g.errors.length) throw new Error(g.errors.join('\n'));
