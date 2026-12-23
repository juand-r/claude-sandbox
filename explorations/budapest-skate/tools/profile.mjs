// Time of each pass of a frame, in the software renderer.   node tools/profile.mjs --at "1940.8,+1.7,-1009.9" --look 225,3 [--hour 14] [--size 960x540] [--frames 6] [--split] [--query ...]
// After every change of the target the page waits until everything drawn before is finished, so the sum is a little larger than the real frame.
// The numbers say which pass is dear in comparison with the others.  They are not those of a graphics card.
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), g = await open({ size: a.size, tier: a.tier, query: a.query, quiet: true });
try {
  const rows = await g.page.evaluate(async ({ v, frames, split }) => {
    const game = window.game, { gpu, renderer: r } = game, gl = gpu.gl;
    await game.pose({ ...v, frames: 2 });
    const names = new Map([[null, 'final, bloom end']]);
    const walk = (o, name, depth) => { if (!o || depth > 3) return; for (const [k, x] of Object.entries(o)) { if (x instanceof WebGLFramebuffer) names.set(x, names.get(x) ?? `${name}.${k}`); else if (x && typeof x === 'object' && (Array.isArray(x) || k === 'fb' || k === 'kinds' || k === 'maps' || k === 'ms')) walk(x, `${name}.${k}`, depth + 1); } };
    walk(r.fb, 'frame', 0); walk(r.shadows, 'shadows', 0); walk(game.sky, 'sky', 0); for (const f of game.features) walk(f, f.name, 0);
    const sum = new Map(), count = new Map(), tris = new Map(), draws = new Map(); let now = 'start of the frame', t = 0, d0 = 0, t0 = 0;
    // gl.finish() does not wait in Chrome.  Reading back a pixel that was just drawn does.
    const px = new Uint8Array(4), tiny = gpu.texture({ format: gl.RGBA8, w: 1, h: 1 }), tinyFb = gpu.target([tiny]);
    const wait = () => { const scissor = gl.isEnabled(gl.SCISSOR_TEST); gl.disable(gl.SCISSOR_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, tinyFb); gl.clearBufferfv(gl.COLOR, 0, [1, 0, 0, 1]); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); if (scissor) gl.enable(gl.SCISSOR_TEST); };
    const next = (name) => {
      wait(); const s = gpu.stats, x = performance.now(), dt = Math.max(0, s.tris - t0), dd = Math.max(0, s.draws - d0);
      sum.set(now, (sum.get(now) ?? 0) + x - t); count.set(now, (count.get(now) ?? 0) + 1); tris.set(now, (tris.get(now) ?? 0) + dt); draws.set(now, (draws.get(now) ?? 0) + dd);
      now = name; t = performance.now(); t0 = s.tris; d0 = s.draws;
    };
    const bind = gpu.bindTarget; wait();
    gpu.bindTarget = function (fb, w, h) { next(`${names.get(fb) ?? '?'} ${w}x${h}`); return bind.call(this, fb, w, h); };
    if (split) for (const f of game.features) if (f.draw) {               // the main picture feature by feature; the city by its parts
      const draw = f.draw; f.draw = function (g, view) { if (view.kind !== 'main') return draw.call(this, g, view); next(`main: ${f.name}`); draw.call(this, g, view); next('main: rest'); };
    }
    if (split) { const use = gpu.use; let inMain = false; const c = game.city, d = c?.draw; if (c) c.draw = function (g, view) { inMain = view.kind === 'main'; d.call(this, g, view); inMain = false; };
      gpu.use = function (p) { if (inMain) next('main: city ' + (p.name ?? [...Object.entries(c.prog), ['cut', c.cut]].find(([, q]) => q.full === p)?.[0] ?? 'near')); return use.call(this, p); }; }
    const from = performance.now(); t = from;
    for (let i = 0; i < frames; i++) { game.frame(1 / 60); next('start of the frame'); }
    const all = performance.now() - from; delete gpu.bindTarget;
    return { all: all / frames, rows: [...sum].map(([k, x]) => ({ pass: k, ms: x / frames, times: count.get(k) / frames, tris: tris.get(k) / frames, draws: draws.get(k) / frames })).sort((p, q) => q.ms - p.ms) };
  }, { v: { at: a.at, look: a.look, hour: a.hour && +a.hour, day: a.day && +a.day, weather: a.weather }, frames: +(a.frames ?? 6), split: !!a.split });
  console.log(`one frame ${rows.all.toFixed(0)} ms (wall clock, other programs run at the same time)`);
  for (const x of rows.rows) console.log(`${(100 * x.ms / rows.all).toFixed(1).padStart(5)} %  ${x.ms.toFixed(0).padStart(6)} ms  ${x.times.toFixed(1).padStart(4)} x  ${Math.round(x.draws).toString().padStart(4)} draws ${Math.round(x.tris / 1000).toString().padStart(6)} k triangles  ${x.pass}`);
} finally { await g.close(); }
