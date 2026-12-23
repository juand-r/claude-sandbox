// The listening room (web/sound_room.html): every scene and every single sound at a click.  tools/sound.mjs renders scenes through it.
import { Bank, RECIPES } from './bank.js';
import { SCENES, perform } from './scenes.js';

const bank = new Bank(), say = (t) => { document.getElementById('state').textContent = t; }, RATE = 48000, FRAME = 1 / 60;
let ctx = null, stop = () => {};

function button(parent, text, start) {
  const b = document.createElement('button'); b.textContent = text; parent.append(b);
  b.onclick = async () => { const again = b.classList.contains('on'); stop(); if (again) return; ctx ??= new AudioContext(); await ctx.resume(); const end = start(ctx); b.classList.add('on'); stop = () => { end(); b.classList.remove('on'); stop = () => {}; }; };
}
for (const [name, S] of Object.entries(SCENES)) {
  const li = document.createElement('li'); document.getElementById('scenes').append(li);
  button(li, name, (c) => { const p = perform(S, c, bank), t0 = c.currentTime; let last = 0, id = 0; const tick = () => { const t = c.currentTime - t0; if (t > S.seconds) { stop(); return; } if (t > last) { p.step(t, Math.min(0.05, t - last)); last = t; } id = requestAnimationFrame(tick); }; tick(); return () => { cancelAnimationFrame(id); p.engine.m.open(false, 0.03); setTimeout(() => p.engine.m.clip.disconnect(), 300); }; });
  li.append(S.about);
}
for (const name of Object.keys(RECIPES)) button(document.getElementById('sounds'), name, (c) => { const s = c.createBufferSource(), g = c.createGain(); s.buffer = bank.get(name); s.loop = !!bank.loops.has(name); g.gain.value = 0.6; s.connect(g).connect(c.destination); s.start(); s.onended = () => stop(); return () => { s.onended = null; g.gain.setTargetAtTime(0, c.currentTime, 0.02); s.stop(c.currentTime + 0.15); }; });

bank.start(Object.keys(RECIPES));
const wait = setInterval(() => { say(`Computing the sounds ... ${bank.buffers.size} of ${Object.keys(RECIPES).length}`); if (bank.ready) { clearInterval(wait); say(`${bank.buffers.size} sounds, ${(bank.bytes / 1e6).toFixed(1)} MB, computed in ${(bank.ms / 1000).toFixed(1)} s.`); window.game = { isReady: true }; } }, 100);

// ---- for tools/sound.mjs ----
// Renders a scene offline, sixty steps a second as in the game.  Returns 16-bit stereo as base64 and the time spent on the main thread.
window.render = async (name, { seconds = SCENES[name].seconds, seed = 3 } = {}) => {
  const c = new OfflineAudioContext(2, Math.round(RATE * seconds), RATE), p = perform(SCENES[name], c, bank, seed), times = [], step = (i) => { const t = performance.now(); p.step(i * FRAME, FRAME); times.push(performance.now() - t); };
  step(0); for (let i = 1; i < seconds / FRAME - 1; i++) c.suspend(i * FRAME).then(() => { step(i); c.resume(); });
  const t = performance.now(), b = await c.startRendering(), total = performance.now() - t, pcm = new Int16Array(b.length * 2), l = b.getChannelData(0), r = b.getChannelData(1); let over = 0;
  for (let i = 0; i < b.length; i++) { over = Math.max(over, Math.abs(l[i]), Math.abs(r[i])); pcm[2 * i] = Math.round(l[i] * 32767); pcm[2 * i + 1] = Math.round(r[i] * 32767); }
  const bytes = new Uint8Array(pcm.buffer); let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  const main = times.reduce((a, x) => a + x, 0), late = times.slice(120).sort((a, x) => x - a);
  return { pcm: btoa(s), peak: over, mean: main / times.length, worst: late[0], p99: late[Math.floor(late.length / 100)], audio: (total - main) / seconds / 10, live: p.engine.m.live };        // audio: per cent of one core for the audio thread
};
