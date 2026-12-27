// Films the shots of the trailer from the real game, frame by frame in even steps of time: the software renderer needs a second or two for a frame.
//   node tools/trailer.mjs <dir> [shot ...] [--size 1280x720] [--fps 30] [--tier high]        JPEG files in <dir>/<shot>/
//   node tools/trailer.mjs <dir> [shot ...] --stills 3                                        only so many pictures of each shot, to look at the story first; --at 2,3.5: at these seconds
// The shots are in tools/trailer_shots.mjs; sound, letters and cut are in tools/trailer_cut.py.
import fs from 'node:fs';
import path from 'node:path';
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), [dir, ...want] = a._, fps = +(a.fps ?? 30), stills = +(a.stills ?? 0), t0 = Date.now();
const { SHOTS } = await import(path.resolve(a.shots ?? new URL('trailer_shots.mjs', import.meta.url).pathname));

// Lives in the page: the camera of the film, the pilot of the skater, the clock.
function studio() {
  const G = window.game, R = G.renderer, draw = R.frame.bind(R), basis = G.basis.bind(G), wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), DEG = Math.PI / 180, F = window.film = { t: 0, shot: null };
  const fly = G.explore.update.bind(G.explore); G.explore.update = (...x) => { if (!F.shot) fly(...x); };
  const smooth = (u) => u * u * (3 - 2 * u), mix = (p, q, u) => p + (q - p) * u, ground = (x, z) => G.groundHeight(x, z);
  const tools = { DEG, smooth, mix, ground, mix3: (p, q, u) => p.map((v, i) => mix(v, q[i], u)), aim: (from, to) => { const x = to[0] - from[0], y = to[1] - from[1], z = to[2] - from[2]; G.cam.yaw = Math.atan2(x, -z); G.cam.pitch = Math.atan2(y, Math.hypot(x, z)); }, F };
  G.basis = () => { if (F.camera) F.camera(G, F.t, Math.min(1, F.t / F.shot.seconds), tools); basis(); };
  const loaded = async () => { for (let i = 0; i < 6000; i++) { G.materials.update(); if (G.materials.done && G.features.every((f) => f.done !== false)) return; for (const f of G.features) if (f.done === false && f.name !== 'skate') f.update?.(G, 1e-5); await wait(5); } throw new Error('Loading does not end: ' + G.features.filter((f) => f.done === false).map((f) => f.name)); };
  const picture = () => G.gpu.canvas.toDataURL('image/jpeg', 0.96);          // in the call that has drawn it: the browser empties the canvas afterwards
  F.begin = async (s) => {
    F.shot = s; F.t = 0; F.camera = null; F.log = []; R.frame = () => {}; G.cam.roll = 0; G.cam.fov = (s.fov ?? 60) * DEG; G.missions?.cancel?.(); if (G.enemy) { G.enemy.demonstration = null; if (G.enemy.active) G.enemy.dismiss(); } G.input.script(() => {});
    G.setMode(s.mode ?? "explore"); G.paint.reset(); G.paint.settle(); const [x, z] = s.place ?? s.at;
    if (s.mode === 'play') { G.skate.simple = s.simple ?? true; G.skate.place(...s.place); }
    await G.pose({ at: [x, '+3', z], look: [0, 0], hour: s.hour, day: s.day, weather: s.weather ?? 'clear', frames: 1 });
    if (s.mode === 'play') { G.skate.place(...s.place); for (let i = 0; i < 900 && G.skate.waiting; i++) { G.frame(1e-4); await wait(4); } }
    if (s.begin) await new Function('G', 'T', `return (${s.begin})(G, T)`)(G, tools);
    if (s.input) { const f = new Function(`return ${s.input}`)(); F.keys = {}; G.input.script((i) => f(i, F.t, G, tools)); }
    F.camera = s.camera ? new Function(`return ${s.camera}`)() : null; await loaded();
    for (let i = 0; i < (s.lead ?? 0) * 60; i++) { F.t = (i + 1) / 60 - s.lead; G.frame(1 / 60); if (i % 6 === 5) await wait(0); } F.t = 0; await loaded(); G.sky.trim = 1; R.reset = true; R.frame = draw; for (let i = 0; i < 14; i++) G.frame(1e-4);
  };
  const part = (dt, n) => { for (let i = 0; i < n; i++) { F.t += dt; const f = R.frame; R.frame = () => {}; G.frame(dt); R.frame = f; } };       // the game itself runs at 60 steps a second
  F.step = async (dt, seen, sharp, n = Math.round(dt * 60)) => { dt /= n; await loaded(); if (sharp) { R.frame = () => {}; part(dt, n - 1); F.t += dt; G.frame(dt); R.frame = draw; R.reset = true; for (let i = 0; i < 10; i++) G.frame(1e-4); return picture(); } R.frame = seen ? draw : () => {}; part(dt, n - 1); F.t += dt; G.frame(dt); return seen ? picture() : ''; };
  for (const n of ['jump', 'grindStart', 'wallStart', 'trick', 'bail', 'land', 'splash']) G.on(n, (e) => F.log?.push(`${F.t.toFixed(1)} ${n} ${e.name ?? e.kind ?? ''}`));
}

const g = await open({ size: a.size ?? '1280x720', tier: a.tier ?? 'high', quiet: true });
try {
  await g.page.evaluate(studio);
  for (const s of SHOTS.filter((s) => !want.length || want.includes(s.name))) {
    const out = path.join(dir, s.name), n = Math.round(s.seconds * fps), pick = a.at ? new Set(String(a.at).split(',').map((t) => Math.round(t * fps))) : stills ? new Set(Array.from({ length: stills }, (_, i) => Math.round((i + 0.5) / stills * n))) : null; fs.mkdirSync(out, { recursive: true });
    await g.page.evaluate((s) => window.film.begin(s), Object.fromEntries(Object.entries(s).map(([k, v]) => [k, typeof v === 'function' ? v.toString() : v])));
    const note = await g.page.evaluate(() => { const n = window.film.note; window.film.note = null; return n; }); if (note) console.log(note.slice(0, 1500));
    const t1 = Date.now();
    for (let i = 0; i < n; i++) {
      const url = await g.page.evaluate(([dt, seen, sharp]) => window.film.step(dt, seen, sharp), [1 / fps, !pick, !!pick?.has(i)]);
      if (url) fs.writeFileSync(path.join(out, String(i).padStart(4, '0') + '.jpg'), Buffer.from(url.split(',')[1], 'base64'));
    }
    console.log(`${s.name}: ${n} frames, ${((Date.now() - t1) / 1000).toFixed(0)} s, at ${((Date.now() - t0) / 1000).toFixed(0)} s | ${(await g.page.evaluate(() => window.film.log)).filter((l) => !a.only || a.only.split(',').some((w) => l.includes(w))).join(', ').slice(0, 700)}`);
  }
} finally { await g.close(); }
if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page: ${g.errors.slice(0, 3).join(' | ').slice(0, 600)}`); process.exitCode = 1; }
