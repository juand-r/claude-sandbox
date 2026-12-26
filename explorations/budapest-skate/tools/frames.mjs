// Work of the main thread while one moves through the city: time of each frame and of each part, memory thrown away, long frames, what the regions cost.
//   node tools/frames.mjs [--from 1090,-420] [--to 2090,-1100] [--speed 100] [--height 60] [--seconds 20] [--tier high] [--size 320x180] [--functions 25] [--garbage 25] [--inside transit,people] [--drawn]
// The real page in even steps of 1/60 s.  All lists are made and all calls of WebGL happen, except the draws themselves, which do nothing (--drawn: they do): the software renderer would need
// seconds for each frame.  Nothing is hidden behind anything then, so the lists are as long as they can be.
// A frame never starts less than 1/60 s after the one before, so that the workers and the files have the time they would have.  Other programs disturb the times: look at the middle, and at what comes again.
import { createRequire } from 'node:module';
import { serve } from './serve.mjs';
import { slot, args, heldMouse } from './shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright'), a = args(process.argv.slice(2)), pair = (s) => s.split(',').map(Number), [width, height] = (a.size ?? '320x180').split('x').map(Number);
const plan = { from: pair(a.from ?? '1090,-420'), to: pair(a.to ?? '2090,-1100'), speed: +(a.speed ?? 100), height: +(a.height ?? 60), frames: Math.round(60 * (a.seconds ?? 20)), drawn: !!a.drawn, inside: a.inside?.split(',') ?? [] };
const release = await slot(), { server, port } = await serve(), browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--enable-precise-memory-info'] });

async function ride({ from, to, speed, height, frames, drawn, inside }) {
  const G = window.game, gl = G.gpu.gl, dt = 1 / 60, way = Math.hypot(to[0] - from[0], to[1] - from[1]), dir = [(to[0] - from[0]) / way, (to[1] - from[1]) / way], parts = new Map(), px = new Uint8Array(4), all = [], long = [];
  if (!drawn) for (const o of [gl, G.gpu.ext.multi, ...Object.values(G.gpu.ext)]) for (const k in o) if (/^(multiD|d)raw(Arrays|Elements|Range)/.test(k)) o[k] = () => {};
  let now = null, bytes = 0, files = 0; const wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), ground = (x, z) => { for (const f of G.features) { const h = f.heightAt?.(x, z); if (h !== undefined) return h; } return 110; };
  const watch = (name, f, key) => { const fn = f[key]; if (!fn) return; f[key] = function (...x) { const t = performance.now(), r = fn.apply(this, x), d = performance.now() - t; now.set(name, (now.get(name) ?? 0) + d); return r; }; };
  for (const f of G.features) { watch(f.name + '.update', f, 'update'); watch(f.name + '.draw', f, 'draw'); } watch('renderer (with all draws)', G.renderer, 'frame');
  for (const f of G.features.filter((f) => inside.includes(f.name))) for (const k of Object.getOwnPropertyNames(Object.getPrototypeOf(f))) if (!['constructor', 'update', 'draw'].includes(k) && typeof f[k] === 'function') watch(`${f.name}: ${k}`, f, k);      // --inside: the methods of these parts, one by one
  G.explore.update = () => {}; const seen = new PerformanceObserver((l) => { for (const e of l.getEntries()) { bytes += e.encodedBodySize; files++; } }); seen.observe({ type: 'resource' });
  let s = 0, turn = 1; const place = () => { s += speed * dt * turn; if (s > way || s < 0) turn = -turn; const x = from[0] + dir[0] * s, z = from[1] + dir[1] * s; G.cam.pos = [x, ground(x, z) + height, z]; G.cam.yaw = Math.atan2(dir[0] * turn, -dir[1] * turn); G.cam.pitch = height > 20 ? -0.25 : 0; };
  now = new Map(); for (let i = 0; i < 90; i++) { place(); s = 0; G.frame(dt); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); await wait(5); }               // the first frames start all programs
  const regions0 = G.city.regions.size; const m0 = performance.memory.usedJSHeapSize; let grown = 0, last = m0;
  for (let i = 0; i < frames; i++) {
    now = new Map(); place(); const t = performance.now(); G.frame(dt); const d = performance.now() - t, m = performance.memory.usedJSHeapSize; if (m > last) grown += m - last; last = m;
    all.push(d); for (const [k, v] of now) { const p = parts.get(k) ?? { sum: 0, most: 0 }; p.sum += v; p.most = Math.max(p.most, v); parts.set(k, p); }
    if (d > 8) long.push([i, +d.toFixed(1), [...now].filter(([k]) => !k.startsWith('renderer')).sort((x, y) => y[1] - x[1]).slice(0, 3).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(', ')]);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); await wait(Math.max(1, 1000 * dt - (performance.now() - t)));
  }
  const o = [...all].sort((x, y) => x - y), at = (q) => +o[Math.floor(q * (o.length - 1))].toFixed(2);
  return { metres: Math.round(speed * dt * frames), half: at(0.5), most90: at(0.9), most99: at(0.99), worst: at(1), over8: long.length, long: long.sort((x, y) => y[1] - x[1]).slice(0, 14), garbageKB: Math.round(grown / frames / 1000), mb: +(bytes / 1e6).toFixed(1), files, regions: [regions0, G.city.regions.size],
    parts: [...parts].map(([k, p]) => [k, +(p.sum / frames).toFixed(3), +p.most.toFixed(1)]).sort((x, y) => y[1] - x[1]).slice(0, 26) };
}

try {
  const page = await browser.newPage({ viewport: { width, height } }), cdp = await page.context().newCDPSession(page); page.setDefaultTimeout(900000); await page.addInitScript(heldMouse); page.on('pageerror', (e) => { throw e; });
  await page.goto(`http://127.0.0.1:${port}/index.html?tier=${a.tier ?? 'high'}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.gameError || document.getElementById('load').textContent === ''); const wrong = await page.evaluate(() => window.gameError); if (wrong) throw new Error(wrong);
  await page.click('#explore'); await page.waitForFunction(() => window.game.mode === 'explore' && window.game.whole && !window.game.ui.travels.busy); await page.evaluate(() => window.game.stop());
  if (a.functions) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 250 }); await cdp.send('Profiler.start'); }
  if (a.garbage) await cdp.send('HeapProfiler.startSampling', { samplingInterval: 4096, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true });
  await cdp.send('Performance.enable', { timeDomain: 'threadTicks' }); const busy = async () => (await cdp.send('Performance.getMetrics')).metrics.find((m) => m.name === 'ThreadTime').value, before = await busy();
  const r = await page.evaluate(`(${ride})(${JSON.stringify(plan)})`), script = (await busy() - before) * 1000 / plan.frames, short = (c, from) => (c.url || !from ? `${c.functionName || '(nameless)'} ${c.url.split('/').slice(-2).join('/')}:${c.lineNumber + 1}` : `${c.functionName} of the browser, for ${short(from)}`);
  console.log(`${r.metres} m in ${plan.frames} frames: half of them under ${r.half} ms, 90 % ${r.most90}, 99 % ${r.most99}, longest ${r.worst}; ${r.over8} over 8 ms; heap grows ${r.garbageKB} kB a frame; ${r.files} files with ${r.mb} MB`);
  console.log(`processor time of the main thread ${script.toFixed(2)} ms a frame, without the waiting for other threads and programs`);
  for (const [k, mean, most] of r.parts) console.log(`  ${k.padEnd(28)} ${mean.toFixed(3).padStart(7)} ms   most ${most}`); console.log('longest frames:'); for (const x of r.long) console.log('  ', ...x);
  if (a.functions) {
    const { profile } = await cdp.send('Profiler.stop'), self = new Map(), by = new Map(profile.nodes.map((n) => [n.id, n])); for (const n of profile.nodes) for (const c of n.children ?? []) by.get(c).from = n.callFrame;
    profile.samples.forEach((id, i) => { const n = by.get(id), k = short(n.callFrame, n.from); self.set(k, (self.get(k) ?? 0) + profile.timeDeltas[i]); });
    console.log('functions, own time in ms for each frame:'); for (const [k, v] of [...self].sort((x, y) => y[1] - x[1]).slice(0, +a.functions)) console.log('  ', (v / 1000 / plan.frames).toFixed(3).padStart(7), k);
  }
  if (a.garbage) {
    const { profile } = await cdp.send('HeapProfiler.stopSampling'), sum = new Map(), walk = (n, from) => { const k = short(n.callFrame, from); if (n.selfSize) sum.set(k, (sum.get(k) ?? 0) + n.selfSize); n.children.forEach((c) => walk(c, n.callFrame)); }; walk(profile.head);
    console.log('memory taken, kB for each frame:'); for (const [k, v] of [...sum].sort((x, y) => y[1] - x[1]).slice(0, +a.garbage)) console.log('  ', (v / 1000 / plan.frames).toFixed(2).padStart(8), k);
  }
} finally { await browser.close(); server.close(); release(); }
