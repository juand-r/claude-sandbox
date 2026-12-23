// The sound in the running game: node tests/audio.page.mjs   (needs a city in web/data or the stand-in)
// Checks that nothing sounds before a click, that a refusal of the browser breaks nothing, the volumes, the keys' actions, another tab in front, and what it costs.
import assert from 'node:assert/strict';
import { open } from '../tools/shot.mjs';

const g = await open({ size: '160x90', tier: 'low', quiet: true, query: 'parts=City,Solid,Explore,Audio' });
try {
  await g.page.evaluate(() => {
    const G = window.game, A = G.audio; window.frames = (n, dt = 1 / 60, each = () => {}) => { const t = []; for (let i = 0; i < n; i++) { G.updateWorld(0); each(i); const a = performance.now(); A.update(G, dt); t.push(performance.now() - a); G.time += dt; } return t; };
    // the same at the pace of the sound clock, which on a busy machine runs slower than the wall clock
    window.live = async (n, each) => { const t = [], c = A.ctx, from = c.currentTime; for (let i = 0; i < n; i++) { while (c.currentTime < from + i / 60) await new Promise((r) => setTimeout(r, 1)); t.push(...window.frames(1, 1 / 60, () => each?.(i))); } return t; };
    window.until = async (what, f, ms = 90000) => { const t = performance.now(); while (!f()) { if (performance.now() - t > ms) throw new Error('Waited in vain for ' + what); await new Promise((r) => setTimeout(r, 50)); } };
  });
  await g.page.evaluate(() => window.game.pose({ at: [1090, '+1.7', -420], look: [60, 0], frames: 1 }));

  // a refusal
  const refused = await g.page.evaluate(async () => { const G = window.game, A = G.audio, old = window.AudioContext, was = A.state; window.AudioContext = class { constructor() { throw new DOMException('no sound here', 'NotAllowedError'); } }; A.wake(); window.frames(3); const r = { was, state: A.state, why: A.why, engine: !!A.engine }; window.AudioContext = old; return r; });
  assert.deepEqual(refused, { was: 'asleep', state: 'refused', why: 'no sound here', engine: false });

  // a click
  await g.page.mouse.click(80, 45); await g.page.evaluate(async () => { const A = window.game.audio; A.wake(); await window.until('the sound clock', () => A.state === 'on' && A.ctx.state === 'running'); window.frames(1); await window.until('the bank', () => A.bank.ready); });
  const r = await g.page.evaluate(async () => {
    const G = window.game, A = G.audio, out = { state: A.state, sounds: A.bank.buffers.size, seconds: A.bank.ms / 1000, megabytes: A.bank.bytes / 1e6 }, sorted = (t) => t.sort((a, b) => a - b), cost = (t) => ({ mean: t.reduce((a, b) => a + b, 0) / t.length, median: sorted(t)[t.length >> 1], p90: t[Math.floor(t.length * 0.9)], p99: t[Math.floor(t.length * 0.99)], worst: t.at(-1) });      // wall time: on a busy machine the mean and the worst also hold the time given to other programs
    G.mode = 'explore'; const c0 = A.ctx.currentTime; await window.live(60); out.explore = cost(await window.live(300)); out.liveExplore = A.engine.m.live;
    // skating through the real streets, with a tram beside
    G.mode = 'play'; const p = G.player = { pos: [...G.cam.pos], vel: [0, 0, -9], state: 'ride', surf: 0, spin: 0, flip: 0, stride: { phase: 0, strength: 0.6 } }, tram = A.source('tram');
    out.play = cost(await window.live(600, (i) => { p.stride.phase = (i / 55) % 1; tram.setPosition(G.cam.pos[0] + 8, G.cam.pos[1], G.cam.pos[2] - 60 + i * 0.13); if (i % 200 === 100) { G.emit('jump', { power: 0.8 }); G.emit('land', { speed: 9, impact: 8, clean: 1, surf: 0 }); G.emit('trick', { name: 'x', group: 'spin', base: 100 }); G.emit('combo', { points: 100, mult: 2, count: 2, name: 'x' }); } })); out.livePlay = A.engine.m.live; tram.stop(); out.sources = A.fleet.list.size;
    out.surface = A.engine.skate.deck?.name; out.street = A.engine.space.street; out.place = A.engine.city.now.noise;
    // behind a menu: the skates and the tram fall silent, the sound goes on by its own clock although dt is 0
    { const t2 = A.source('tram'); t2.setPosition(G.cam.pos[0] + 8, G.cam.pos[1], G.cam.pos[2]); window.frames(30); out.heard = !!t2.voice; G.paused = true; const swell = A.engine.city.gust; for (let i = 0; i < 20; i++) { window.frames(1, 0); await new Promise((r) => setTimeout(r, 30)); } await window.until('the skates to fall silent', () => A.engine.m.bus.effects.in.gain.value < 0.01, 20000);
      out.still = { effects: A.engine.m.bus.effects.in.gain.value, tram: !!t2.voice, goes: A.engine.city.gust !== swell }; G.paused = false; window.frames(30); await window.until('the skates to return', () => A.engine.m.bus.effects.in.gain.value > 0.95, 20000); out.again = { effects: A.engine.m.bus.effects.in.gain.value, tram: !!t2.voice }; t2.stop(); }
    // volumes and switches
    A.setVolume('music', 0.5); out.volume = A.volume.music; try { A.setVolume('kazoo', 1); } catch (e) { out.wrong = e.message; }
    A.setMute(true); await window.until('silence', () => A.engine.m.gate.gain.value < 0.01, 20000); out.muted = A.engine.m.gate.gain.value; A.setMute(false); await window.until('sound', () => A.engine.m.gate.gain.value > 0.99, 20000); out.open = A.engine.m.gate.gain.value;
    // another tab in front: the clock of the sound stands still, and goes on afterwards
    Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); A.shown(false); await window.until('the sound to rest', () => A.ctx.state === 'suspended', 5000); out.hidden = A.state; const c = A.ctx.currentTime; await new Promise((r) => setTimeout(r, 200)); out.stood = A.ctx.currentTime - c; window.frames(5);
    delete document.hidden; A.shown(true); await window.until('the sound to return', () => A.state === 'on' && A.ctx.state === 'running', 5000); window.frames(5); out.back = A.state; out.ran = A.ctx.currentTime - c0;
    G.player = null; G.mode = 'explore'; return out;
  });
  console.log(r);
  assert.equal(r.state, 'on'); assert.ok(r.sounds > 90, 'the first sounds are there'); assert.ok(r.megabytes < 60, 'memory'); assert.ok(r.ran > 0.3, 'the clock of the sound runs');
  assert.equal(r.surface !== undefined, true, 'the wheels roll'); assert.ok(r.street > 0.2, 'houses are felt around the listener'); assert.ok(r.place > 45, 'the middle of the city is not silent'); assert.equal(r.sources, 0);
  assert.equal(r.heard, true, 'a tram near by is heard'); assert.ok(r.still.effects < 0.01 && !r.still.tram && r.still.goes, 'menu'); assert.ok(r.again.effects > 0.9 && r.again.tram, 'after the menu');
  assert.equal(r.volume, 0.5); assert.match(r.wrong, /There is no volume called "kazoo"/); assert.ok(r.muted < 0.01 && r.open > 0.99, 'mute'); assert.equal(r.hidden, 'hidden'); assert.ok(r.stood < 0.01); assert.equal(r.back, 'on');
  assert.ok(r.livePlay < 60, 'few sounds at a time'); assert.deepEqual(g.errors, []); console.log('ok');
} finally { await g.close(); }
