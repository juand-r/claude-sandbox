// Renders the scenes of web/src/audio/scenes.js in headless Chromium, with the real audio graph, into WAV files for measuring.
//   node tools/sound.mjs outdir [scene ...] [--seconds 10] [--seed 3]
//   node tools/sound.mjs --list
// Then:  python tools/sound_report.py --png sheet.png outdir/*.wav
import fs from 'fs';
import path from 'path';
import { args, open } from './shot.mjs';

const RATE = 48000, o = args(process.argv.slice(2)), { SCENES } = await import('../web/src/audio/scenes.js');
if (o.list) { for (const [k, s] of Object.entries(SCENES)) console.log(k.padEnd(12), String(s.seconds).padStart(4), 's ', s.about); process.exit(); }
const [dir, ...want] = o._; if (!dir) throw new Error('Where to?  node tools/sound.mjs outdir [scene ...]');
fs.mkdirSync(dir, { recursive: true });

// Processor seconds that the audio thread of our browser has used.  Wall time says nothing on a machine that others use as well.
// The thread lives as long as one render, so it has to be asked while it works.
function audioSeconds() {
  const read = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch (e) { if (e.code === 'ENOENT' || e.code === 'ESRCH') return ''; throw e; } }, parent = new Map(), HZ = 100;       // a process may end while we look
  for (const pid of fs.readdirSync('/proc').filter((n) => /^\d+$/.test(n))) { const s = read(`/proc/${pid}/stat`); if (s) parent.set(+pid, +s.slice(s.lastIndexOf(')') + 2).split(' ')[1]); }
  const ours = (pid) => { for (let p = pid; p > 1; p = parent.get(p) ?? 0) if (p === process.pid) return true; return false; }; let sum = 0;
  for (const pid of parent.keys()) if (ours(pid) && pid !== process.pid) for (const t of read(`/proc/${pid}/stat`) ? fs.readdirSync(`/proc/${pid}/task`) : []) { const s = read(`/proc/${pid}/task/${t}/stat`); if (/Audio/.test(s.slice(0, s.lastIndexOf(')')))) { const f = s.slice(s.lastIndexOf(')') + 2).split(' '); sum += (+f[11] + +f[12]) / HZ; } }
  return sum;
}
const { page, errors, close } = await open({ page: 'sound_room.html', size: '640x360' });
try {
  console.log(await page.textContent('#state'));
  for (const name of want.length ? want : Object.keys(SCENES)) {
    if (!SCENES[name]) throw new Error(`There is no scene called ${name}`);
    let used = 0; const watch = setInterval(() => { used = Math.max(used, audioSeconds()); }, 100);
    const r = await page.evaluate(([n, q]) => window.render(n, q), [name, { ...(o.seconds && { seconds: +o.seconds }), ...(o.seed && { seed: +o.seed }) }]), pcm = Buffer.from(r.pcm, 'base64'), h = Buffer.alloc(44);
    clearInterval(watch); const audio = used / (pcm.length / RATE / 4) * 100;
    h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(RATE, 24); h.writeUInt32LE(RATE * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
    fs.writeFileSync(path.join(dir, name + '.wav'), Buffer.concat([h, pcm]));
    console.log(`${name.padEnd(12)} peak ${(20 * Math.log10(r.peak)).toFixed(1)} dBFS  main thread per frame: mean ${r.mean.toFixed(3)} ms, 99 % ${r.p99.toFixed(2)}, worst after 2 s ${r.worst.toFixed(2)}  audio thread ${audio.toFixed(1)} % of a core  playing at the end ${r.live}`);
  }
  if (errors.length) throw new Error('The page reported errors: ' + errors.join(' | '));
} finally { await close(); }
