// Runs the game in WebKit, the engine of every browser on an iPad.  Chromium alone does not show what goes wrong there.
//   node tools/webkit.mjs out.png --at x,y,z --look yaw,pitch [the other switches of tools/shot.mjs]      a picture like that of shot.mjs
//   node tools/webkit.mjs --walk outdir [--size 1366x1024] [--query tier=low] [--scale 0.4]               title, free walk, map, walk: pictures and the memory of the processes
// Packages (Debian, Ubuntu): webkit2gtk-driver (brings WebKitGTK 4.1 with its MiniBrowser) and xvfb.
// What it is not: the driver of Apple's chip.  The picture comes from Mesa's software renderer, so times and the megabytes of the browser say little; order, errors and formats say a lot.
// A run takes a place in the queue of tools/shot.mjs, like every browser.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { serve } from './serve.mjs';
import { args, shoot, slot } from './shot.mjs';

const BIN = '/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser', HOST = '127.0.0.1', PATIENCE = 600000, sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// A browser with an empty profile, driven over W3C WebDriver.  -> { go(url), run(script, ...args), wait(script, ...args), shot(file), memory(), close() }
// run: the script returns its answer; wait: the script calls the function that comes as its last argument.  log: file for the console of the page and the messages of the driver
export async function webkit({ size = '1366x1024', env = {}, log = null } = {}) {
  if (!fs.existsSync(BIN)) throw new Error(`${BIN} is missing: apt-get install webkit2gtk-driver xvfb`);
  const release = await slot(), [width, height] = size.split('x').map(Number), chance = Math.floor(Math.random() * 400), port = 4500 + chance, display = `:${90 + chance}`;
  const screen = spawn('Xvfb', [display, '-screen', '0', `${size}x24`, '-nolisten', 'tcp'], { stdio: 'ignore' }), out = log ? fs.openSync(log, 'w') : 'ignore';
  const proxies = Object.fromEntries(['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY'].map((k) => [k, '']));      // the game comes from this machine
  await sleep(800);
  const driver = spawn('WebKitWebDriver', [`--port=${port}`, `--host=${HOST}`], { stdio: ['ignore', out, out], env: { ...process.env, ...proxies, no_proxy: HOST, NO_PROXY: HOST, DISPLAY: display, GDK_BACKEND: 'x11', LIBGL_ALWAYS_SOFTWARE: '1', WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS: '1', ...env } });       // the sandbox needs rights that a container does not have
  await sleep(800);
  const call = async (method, at, body) => {
    const r = await fetch(`http://${HOST}:${port}${at}`, { method, body: body ? JSON.stringify(body) : undefined, headers: { 'content-type': 'application/json' } }), { value } = await r.json();
    if (value?.error) throw new Error(`${value.error}: ${value.message}`);
    return value;
  };
  let end = () => { driver.kill(); screen.kill(); release(); };
  try {
    const s = await call('POST', '/session', { capabilities: { alwaysMatch: { 'webkitgtk:browserOptions': { binary: BIN, args: ['--automation', '--features=+WebGL', '--enable-write-console-messages-to-stdout=true'] } } } }), at = `/session/${s.sessionId}`, stop = end;
    end = async () => { await call('DELETE', at).finally(stop); };
    await call('POST', at + '/timeouts', { script: PATIENCE, pageLoad: PATIENCE });
    await call('POST', at + '/window/rect', { x: 0, y: 0, width, height });
    return {
      go: (url) => call('POST', at + '/url', { url }), run: (script, ...list) => call('POST', at + '/execute/sync', { script, args: list }), wait: (script, ...list) => call('POST', at + '/execute/async', { script, args: list }),
      shot: async (file) => fs.writeFileSync(file, Buffer.from(await call('GET', at + '/screenshot'), 'base64')), memory: () => family(driver.pid), close: () => end(),
    };
  } catch (e) { await end(); throw e; }
}

// Megabytes of the processes below one: memory of their own (Pss counts what several of them share by halves)
function family(root) {
  const all = fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d)).flatMap((d) => { try { const s = fs.readFileSync(`/proc/${d}/stat`, 'utf8'), rest = s.slice(s.lastIndexOf(')') + 2).split(' '); return [{ pid: +d, name: s.slice(s.indexOf('(') + 1, s.lastIndexOf(')')), up: +rest[1] }]; } catch (e) { if (e.code !== 'ENOENT' && e.code !== 'ESRCH') throw e; return []; } });      // a process may have ended meanwhile
  const below = (p) => all.filter((q) => q.up === p).flatMap((q) => [q, ...below(q.pid)]), out = {};
  for (const { pid, name } of below(root)) { const m = /^Pss:\s+(\d+)/m.exec(fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8')); if (m && +m[1] > 20000) out[name] = Math.round((out[name] ?? 0) + m[1] / 1024); }
  return out;
}

// The page of the game with what the tools need: errors stop the run.
export async function openWebkit({ size, tier = 'low', page: file = 'index.html', query = '', log = null, tool = true, before = null } = {}) {
  const b = await webkit({ size, log }), { server, port } = await serve(0, { before }), close = async () => { await b.close(); server.close(); };
  const until = async (expr, seconds = PATIENCE / 1000) => {       // waits for an expression of the page; a page of trouble or an error ends the wait
    for (const end = Date.now() + seconds * 1000; ; await sleep(300)) {
      const v = await b.run(`const t = document.getElementById('trouble'); if (t || window.gameError) return String(window.gameError ?? t.innerText); try { return !!(${expr}); } catch (e) { return false; }`);
      if (v === true) return; if (typeof v === 'string') throw new Error('The game stopped: ' + v); if (Date.now() > end) throw new Error('Waited in vain for ' + expr);
    }
  };
  const evaluate = async (f, arg) => {                             // like the function of a page of Playwright: a function with one argument, or an expression as text
    const r = await b.wait(`const [arg, done] = arguments; (async () => ${typeof f === 'string' ? `(0, eval)(${JSON.stringify(f)})` : `(${f})(arg)`})().then((v) => done({ v }), (e) => done({ error: e.message + '\\n' + e.stack }));`, arg ?? null);
    if (r.error) throw new Error(r.error); return r.v;
  };
  try { await b.go(`http://${HOST}:${port}/${file}?${tool ? 'tool=1&' : ''}tier=${tier}${query ? '&' + query : ''}`); if (tool) await until('window.game?.isReady'); } catch (e) { await close(); throw e; }
  return { ...b, page: { evaluate }, until, evaluate, close };
}

// What a player does first: title, free walk, map, back.  A picture and the memory after each step.
async function walk(dir, a) {
  fs.mkdirSync(dir, { recursive: true });
  const t0 = Date.now(), g = await openWebkit({ size: a.size, tier: a.tier ?? 'low', query: a.query, log: path.join(dir, 'console.txt'), tool: false }); let n = 0;
  const step = async (what) => { await g.shot(path.join(dir, `${++n}_${what.replaceAll(' ', '_')}.png`)); console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)} s  ${what.padEnd(12)} ${JSON.stringify(g.memory())} MB; ${await g.run(`const s = game.gpu.stats, r = game.renderer; return 'textures ' + Math.round(s.textures / 1e6) + ' MB, buffers ' + Math.round(s.buffers / 1e6) + ' MB, picture ' + r.w + 'x' + r.h + ' on ' + r.W + 'x' + r.H + (game.gpu.gl.isContextLost() ? ', THE PICTURE IS LOST' : '')`)}`); };
  try {
    await g.until('window.game?.settings'); if (a.scale) await g.run(`game.settings.set('resolution', ${+a.scale})`);
    await g.until(`document.documentElement.classList.contains('drawn')`); await step('title'); await g.run(`document.querySelector('#explore').click()`);
    await g.until(`game.ui.screen === 'play' && !game.ui.travels.busy`); await step('walk begins'); await g.until('game.whole'); await step('all parts');
    await g.run(`game.ui.open('map')`); await sleep(5000); await step('map'); await g.run(`game.ui.close()`); await sleep(3000); await step('walk again');
  } catch (e) { await g.shot(path.join(dir, 'stopped.png')); throw e; } finally { await g.close(); }
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === new URL(import.meta.url).pathname) {
  const a = args(process.argv.slice(2));
  if (a.walk) await walk(a.walk, a); else {
    const g = await openWebkit({ size: a.size ?? '960x540', tier: a.tier ?? 'low', page: a.page, query: a.query, log: a.log });
    try { console.log(a._[0], JSON.stringify(await shoot(g.page, a, a._[0]))); } finally { await g.close(); }
  }
}
