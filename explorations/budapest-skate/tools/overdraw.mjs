// How often each pixel of the main picture is shaded.   node tools/overdraw.mjs --list shots.json [--tier high] [--size 960x540]
// While the surfaces are drawn, the blending takes the place of the colours: every fragment that passes the depth test multiplies what stands in the first target by SHARE, so that the
// number of fragments of a pixel can be read from it.  Fragments behind something that is drawn already are thrown away before their shader runs, on every graphics chip, and do not count.
// What a shader itself throws away (gaps between leaves, holes in walls) is not seen here, although it costs.
import fs from 'node:fs';
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), views = JSON.parse(fs.readFileSync(a.list, 'utf8')), g = await open({ size: a.size, tier: a.tier, query: a.query, quiet: true });
async function look(v) {
  const G = window.game, { gpu, renderer: r } = G, gl = gpu.gl, SHARE = 0.75, own = ['enable', 'disable', 'blendFunc', 'blendFuncSeparate', 'blendEquation'], rows = []; let from = 1;
  await G.pose({ ...v, frames: 3 });
  const read = () => {                                             // fragments for each pixel of the picture, all together, and the pixels that nothing covers
    const px = new Uint8Array(r.w * r.h * 4); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.readPixels(0, 0, r.w, r.h, gl.RGBA, gl.UNSIGNED_BYTE, px); let n = 0, sky = 0;
    for (let i = 0; i < px.length; i += 4) { const k = Math.round(Math.log(Math.max(px[i], 1) / 255) / Math.log(SHARE)); n += k; if (!k) sky++; } return [n / (r.w * r.h), sky / (r.w * r.h)];
  };
  const start = () => { gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.ZERO, gl.CONSTANT_COLOR); gl.blendColor(SHARE, SHARE, SHARE, SHARE); gl.clearBufferfv(gl.COLOR, 0, [1, 1, 1, 1]); for (const k of own) gl[k] = (...x) => { if (x[0] !== gl.BLEND && k.endsWith('able')) WebGL2RenderingContext.prototype[k].apply(gl, x); }; };
  let first = true, last = 0, sky = 0; const undo = [];
  for (const f of G.features) for (const k of ['draw', 'drawMoving']) if (f[k]) {
    const fn = f[k], had = Object.hasOwn(f, k); undo.push(() => { if (had) f[k] = fn; else delete f[k]; });
    f[k] = function (g, view) { if (view.kind !== 'main') return fn.call(this, g, view); if (first) { first = false; start(); } fn.call(this, g, view); const [n, open] = read(); if (n - last > 0.0005) rows.push([f.name + (k === 'draw' ? '' : ' (moving)'), n - last]); last = n; sky = open; };
  }
  G.frame(1 / 60); for (const k of own) delete gl[k]; gl.disable(gl.BLEND); for (const f of undo) f();
  return { all: last, sky, rows };
}
try {
  for (const v of views) {
    const { all, sky, rows } = await g.page.evaluate(look, { at: v.at, look: v.look, hour: +v.hour, day: +v.day, weather: v.weather });
    console.log(`${v.name.padEnd(14)} ${all.toFixed(2)} for each pixel, ${(all / (1 - sky)).toFixed(2)} where something stands, sky ${(sky * 100).toFixed(0)} %:  ${rows.sort((p, q) => q[1] - p[1]).slice(0, 8).map(([k, n]) => `${k} ${n.toFixed(2)}`).join('  ')}`);
  }
} finally { await g.close(); }
