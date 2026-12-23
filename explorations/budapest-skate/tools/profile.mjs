// Time of each pass of a frame, in the software renderer.   node tools/profile.mjs --at "1940.8,+1.7,-1009.9" --look 225,3 [--hour 14] [--size 960x540] [--frames 6] [--query ...]
// After every change of the target the page waits until everything drawn before is finished, so the sum is a little larger than the real frame.
// The numbers say which pass is dear in comparison with the others.  They are not those of a graphics card.
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), g = await open({ size: a.size, tier: a.tier, query: a.query, quiet: true });
try {
  const rows = await g.page.evaluate(async ({ v, frames }) => {
    const game = window.game, { gpu, renderer: r } = game, gl = gpu.gl;
    await game.pose({ ...v, frames: 2 });
    const names = new Map([[null, 'final, bloom end']]);
    const walk = (o, name, depth) => { if (!o || depth > 3) return; for (const [k, x] of Object.entries(o)) { if (x instanceof WebGLFramebuffer) names.set(x, names.get(x) ?? `${name}.${k}`); else if (x && typeof x === 'object' && (Array.isArray(x) || k === 'fb' || k === 'kinds' || k === 'maps' || k === 'ms')) walk(x, `${name}.${k}`, depth + 1); } };
    walk(r.fb, 'frame', 0); walk(r.shadows, 'shadows', 0); walk(game.sky, 'sky', 0); for (const f of game.features) walk(f, f.name, 0);
    const sum = new Map(), count = new Map(), tris = new Map(), draws = new Map(); let now = 'start of the frame', t = 0, d0 = 0, t0 = 0;
    const px = new Uint8Array(4), next = (name) => {
      gl.finish(); const s = gpu.stats, x = performance.now(), dt = Math.max(0, s.tris - t0), dd = Math.max(0, s.draws - d0);
      sum.set(now, (sum.get(now) ?? 0) + x - t); count.set(now, (count.get(now) ?? 0) + 1); tris.set(now, (tris.get(now) ?? 0) + dt); draws.set(now, (draws.get(now) ?? 0) + dd);
      now = name; t = performance.now(); t0 = s.tris; d0 = s.draws;
    };
    const bind = gpu.bindTarget;
    gpu.bindTarget = function (fb, w, h) { next(`${names.get(fb) ?? '?'} ${w}x${h}`); return bind.call(this, fb, w, h); };
    const from = performance.now(); t = from;
    for (let i = 0; i < frames; i++) { game.frame(1 / 60); next('start of the frame'); }
    const all = performance.now() - from; delete gpu.bindTarget;
    return { all: all / frames, rows: [...sum].map(([k, x]) => ({ pass: k, ms: x / frames, times: count.get(k) / frames, tris: tris.get(k) / frames, draws: draws.get(k) / frames })).sort((p, q) => q.ms - p.ms) };
  }, { v: { at: a.at, look: a.look, hour: a.hour && +a.hour, day: a.day && +a.day, weather: a.weather }, frames: +(a.frames ?? 6) });
  console.log(`one frame ${rows.all.toFixed(0)} ms (wall clock, other programs run at the same time)`);
  for (const x of rows.rows) console.log(`${(100 * x.ms / rows.all).toFixed(1).padStart(5)} %  ${x.ms.toFixed(0).padStart(6)} ms  ${x.times.toFixed(1).padStart(4)} x  ${Math.round(x.draws).toString().padStart(4)} draws ${Math.round(x.tris / 1000).toString().padStart(6)} k triangles  ${x.pass}`);
} finally { await g.close(); }
