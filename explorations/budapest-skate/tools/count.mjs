// Counts the work of a frame: draws and triangles of every part in every view, for one place or many.
//   node tools/count.mjs --at "1940.8,+1.7,-1009.9" --look 225,3 [--hour 14] [--tier high] [--size 1920x1080] [--query parts=...]
//   node tools/count.mjs --list views.json [--json out.json] [--brief] [--programs]       views.json as for tools/shot.mjs; --programs: for each program of a part
// The far shadow maps and the map of the whole city are not drawn in every frame.  The table holds a frame in which nothing jumps (`usual`: the mean of 30 frames with the camera
// at rest) and the frame in which everything is new (`jump`).  Two frames are really drawn, because what is hidden behind houses is found in the picture; then the pixels are switched off
// (RASTERIZER_DISCARD) and only corners are computed, so that 30 frames take a few seconds.  Trees and models choose their level by pixels: count at the size you want to know about.
import fs from 'node:fs';
import { args, open } from './shot.mjs';

const FRAMES = 30;                                                 // the slowest shadow map is drawn anew every 30 frames (EVERY in render/shadows.js)
const a = args(process.argv.slice(2)), list = a.list ? JSON.parse(fs.readFileSync(a.list, 'utf8')) : [{ name: 'view', ...a }];
const g = await open({ size: a.size ?? '1920x1080', tier: a.tier, query: a.query, quiet: true }), k = (n) => (n / 1000).toFixed(0).padStart(6), result = {};

function setup(programs) {                                                 // in the page: every part tells what it adds to the counters
  const G = window.game, S = G.gpu.stats; let table = null, view = 'other', part = '', from = [0, 0];
  const add = (part, draws, tris) => { if (!table || !draws && !tris) return; const c = ((table[view] ??= {})[part] ??= [0, 0]); c[0] += draws; c[1] += tris; };
  const flush = () => { if (part) add(part, S.draws - from[0], S.tris - from[1]); from = [S.draws, S.tris]; }, enter = (name) => { flush(); part = name; };       // what was drawn since the last change belongs to the part before
  for (const f of G.features) for (const m of ['draw', 'drawMoving', 'drawAfter', 'prepare', 'drawOver']) {
    const run = f[m]; if (!run) continue;
    f[m] = function (g, v) { const was = part, before = view; enter(f.name); if (v?.kind) view = v.kind === 'shadow' ? 'shadow' + v.cascade : v.kind; run.call(this, g, v); enter(was); view = before; };
  }
  if (programs) { const use = G.gpu.use; G.gpu.use = function (p) { if (part) enter(part.split(' ')[0] + ' ' + p.name); return use.call(this, p); }; }
  window.countFrames = (n) => { const gl = G.gpu.gl; gl.finish(); gl.enable(gl.RASTERIZER_DISCARD); table = {}; let d = 0, t = 0; for (let i = 0; i < n; i++) { part = ''; G.frame(1 / 60); d += S.draws; t += S.tris; } gl.disable(gl.RASTERIZER_DISCARD); const out = table; table = null; for (const v of Object.values(out)) for (const c of Object.values(v)) { c[0] /= n; c[1] /= n; } return { draws: d / n, tris: t / n, views: out }; };
}

const print = (name, r) => {
  console.log(`\n== ${name}: usual ${r.usual.draws.toFixed(0)} draws ${k(r.usual.tris)} k triangles | jump ${r.jump.draws} draws ${k(r.jump.tris)} k | textures ${r.stats.textures} MB, buffers ${r.stats.buffers} MB`);
  const views = Object.keys(r.jump.views), sum = (v) => Object.values(v ?? {}).reduce((s, c) => [s[0] + c[0], s[1] + c[1]], [0, 0]);
  for (const v of views) { const u = sum(r.usual.views[v]), j = sum(r.jump.views[v]); console.log(`  ${v.padEnd(8)} usual ${u[0].toFixed(0).padStart(4)} draws ${k(u[1])} k   jump ${j[0].toFixed(0).padStart(4)} draws ${k(j[1])} k   ${a.brief ? '' : Object.entries(r.jump.views[v]).filter(([, c]) => c[1] > 3000 || c[0] > 9).sort((p, q) => q[1][1] - p[1][1]).map(([f, c]) => `${f} ${c[0]}/${(c[1] / 1000).toFixed(0)}k`).join(a.programs ? '\n             ' : '  ')}`); }
};

try {
  await g.page.evaluate(setup, !!a.programs);
  for (const v of list) {
    if (v.js) await g.page.evaluate(v.js);
    const stats = await g.page.evaluate((p) => window.game.pose(p), { at: v.at, look: v.look, hour: v.hour && +v.hour, day: v.day && +v.day, weather: v.weather, fov: v.fov && +v.fov, frames: 2 });
    const usual = await g.page.evaluate((n) => window.countFrames(n), FRAMES), jump = await g.page.evaluate(() => { window.game.renderer.reset = true; return window.countFrames(1); });
    result[v.name] = { usual, jump, stats }; print(v.name, result[v.name]);
  }
} finally { await g.close(); }
if (a.json) fs.writeFileSync(a.json, JSON.stringify(result));
if (g.errors.length) { console.error(g.errors.join('\n')); process.exitCode = 1; }
